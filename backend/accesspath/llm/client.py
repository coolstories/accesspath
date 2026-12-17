"""LLM client used by the AI pipeline: response cache, cost ledger, spending cap, JSON parsing.

Every call is recorded with its purpose, model, real token counts and the provider-reported
cost. Cache hits are recorded with zero cost and flagged as cached, so reports separate what
was spent from what was reused.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

from accesspath import profiling
from accesspath.llm.base import LLMError, LLMProvider, LLMResult


class BudgetExceeded(LLMError):
    pass


@dataclass
class LLMCall:
    purpose: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    cached: bool
    latency_s: float
    ok: bool
    error: str = ""
    t: float = field(default_factory=time.time)


class CostLedger:
    """Thread-safe record of LLM calls. `parent` ledgers (e.g. the process total) receive every call too."""

    def __init__(self, max_usd: float | None = None, parent: "CostLedger | None" = None) -> None:
        self.max_usd = max_usd
        self.parent = parent
        self.calls: list[LLMCall] = []
        self._lock = threading.Lock()
        # Hard cap (Phase 7): a call reserves its worst-case cost before it starts and releases it when it ends, so
        # calls running at the same time can never together pass max_usd. A call that cost more than it reserved is
        # recorded in `overruns` (the estimate was wrong), never hidden.
        self.reserved = 0.0
        self.overruns: list[dict[str, Any]] = []

    @property
    def spent_usd(self) -> float:
        with self._lock:
            return sum(c.cost_usd for c in self.calls)

    def check(self) -> None:
        if self.max_usd is not None and self.spent_usd >= self.max_usd:
            raise BudgetExceeded(f"local LLM spending cap of ${self.max_usd:.4f} reached (spent ${self.spent_usd:.4f})")
        if self.parent is not None:
            self.parent.check()

    def reserve(self, usd: float) -> None:
        """Reserve `usd` for a call about to start, or raise BudgetExceeded (here or in a parent ledger)."""
        with self._lock:
            spent = sum(c.cost_usd for c in self.calls)
            if self.max_usd is not None and spent + self.reserved + usd > self.max_usd:
                raise BudgetExceeded(f"local LLM spending cap of ${self.max_usd:.4f}: spent ${spent:.4f}, ${self.reserved:.4f} "
                                     f"reserved by calls in flight, this call may cost up to ${usd:.4f}")
            self.reserved += usd
        if self.parent is not None:
            try:
                self.parent.reserve(usd)
            except BudgetExceeded:
                with self._lock:
                    self.reserved -= usd
                raise

    def release(self, usd: float, actual: float | None = None, purpose: str = "") -> None:
        with self._lock:
            self.reserved = max(0.0, self.reserved - usd)
            if actual is not None and actual > usd:
                self.overruns.append({"purpose": purpose, "reserved": round(usd, 6), "actual": round(actual, 6)})
        if self.parent is not None:
            self.parent.release(usd, actual, purpose)

    def record(self, call: LLMCall) -> None:
        with self._lock:
            self.calls.append(call)
        if self.parent is not None:
            self.parent.record(call)

    def summary(self) -> dict[str, Any]:
        with self._lock:
            calls = list(self.calls)
        by_purpose: dict[str, dict[str, Any]] = {}
        for c in calls:
            p = by_purpose.setdefault(c.purpose, {"calls": 0, "cached": 0, "input_tokens": 0, "output_tokens": 0,
                                                  "cost_usd": 0.0, "failed": 0})
            p["calls"] += 1
            p["cached"] += int(c.cached)
            p["failed"] += int(not c.ok)
            p["input_tokens"] += c.input_tokens
            p["output_tokens"] += c.output_tokens
            p["cost_usd"] = round(p["cost_usd"] + c.cost_usd, 8)
        return {
            "calls": len(calls),
            "cached_calls": sum(c.cached for c in calls),
            "failed_calls": sum(not c.ok for c in calls),
            "input_tokens": sum(c.input_tokens for c in calls),
            "output_tokens": sum(c.output_tokens for c in calls),
            "cost_usd": round(sum(c.cost_usd for c in calls), 8),
            "models": sorted({c.model for c in calls}),
            "by_purpose": by_purpose,
            "max_usd": self.max_usd,
            "estimate_overruns": list(self.overruns),
        }

    def call_log(self) -> list[dict[str, Any]]:
        with self._lock:
            return [asdict(c) for c in self.calls]


class ResponseCache:
    """SQLite cache of model responses keyed by (model, system, user, max_tokens, json_mode)."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._path = path
        self._lock = threading.Lock()
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS llm_cache (key TEXT PRIMARY KEY, model TEXT, text TEXT, "
                      "input_tokens INTEGER, output_tokens INTEGER, created_at REAL)")

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path, timeout=10)

    @staticmethod
    def key(model: str, system: str, user: str, max_tokens: int, json_mode: bool) -> str:
        raw = json.dumps([model, system, user, max_tokens, json_mode], ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, key: str) -> tuple[str, int, int] | None:
        with self._lock, self._conn() as c:
            row = c.execute("SELECT text, input_tokens, output_tokens FROM llm_cache WHERE key = ?", (key,)).fetchone()
        return (row[0], row[1], row[2]) if row else None

    def put(self, key: str, model: str, result: LLMResult) -> None:
        with self._lock, self._conn() as c:
            c.execute("INSERT OR REPLACE INTO llm_cache VALUES (?, ?, ?, ?, ?, ?)",
                      (key, model, result.text, result.input_tokens, result.output_tokens, time.time()))


OnCall = Callable[[LLMCall], Awaitable[None]]


# Worst-case prices per token for the reservation. Fitted on live1's real calls (Phase 7): the escalation model billed
# exactly $2/M input and $10/M output, the cheap model at most ~$0.3/M and ~$1.9/M; the reservation uses 1.5x the
# strong model's and over 2x the cheap model's. Stronger models (Claude, GPT-class, Gemini Pro) get the strong rate;
# anything else the cheap one. Images are counted as 2,000 input tokens each.
_STRONG = ("anthropic/", "claude", "openai/gpt", "gpt-", "gemini-2.5-pro", "gemini-3")
RATES = {"strong": (3e-6, 15e-6), "cheap": (1e-6, 4e-6)}
_RATES = RATES


def worst_case_cost(model: str, system: str, user: str, max_tokens: int, images: int = 0) -> float:
    """An upper estimate of one call's cost: every 3 input characters as a token, plus images, plus the whole output
    allowance the provider may send (max_tokens and the reasoning room a reasoning model is given), at the worst-case
    rate of the model's class. Calibrated on live1's 1,005 real calls: none cost more than its estimate."""
    from accesspath.llm.openrouter import REASONING_TOKENS

    tier = "strong" if any(k in (model or "").lower() for k in _STRONG) else "cheap"
    rate_in, rate_out = _RATES[tier]
    tokens_in = (len(system) + len(user)) / 3.0 + 2000 * images
    tokens_out = max_tokens + REASONING_TOKENS
    return round(tokens_in * rate_in + tokens_out * rate_out + (0.001 if tier == "strong" else 0.0002), 6)


class LLMClient:
    def __init__(self, provider: LLMProvider, ledger: CostLedger | None = None, cache: ResponseCache | None = None,
                 on_call: OnCall | None = None) -> None:
        self.provider = provider
        self.ledger = ledger or CostLedger()
        self.cache = cache
        self.on_call = on_call

    @property
    def model(self) -> str:
        return self.provider.model

    async def complete(self, purpose: str, system: str, user: str, max_tokens: int = 1500,
                       json_mode: bool = True, images: list[bytes] | None = None) -> LLMResult:
        cache_user = user if not images else user + "|images:" + "|".join(hashlib.sha256(i).hexdigest() for i in images)
        key = ResponseCache.key(self.provider.model, system, cache_user, max_tokens, json_mode) if self.cache else ""
        pkey = profiling.prompt_key(purpose, system, cache_user) if profiling.current() is not None else purpose
        if self.cache is not None:
            with profiling.op(profiling.AI, pkey) as span:  # the lookup; a hit is reported as cached inference
                hit = self.cache.get(key)
                if hit is not None:
                    span.cat = profiling.AI_CACHED
                else:
                    span.key = "LLM response cache lookup (miss)"
            if hit is not None:
                result = LLMResult(text=hit[0], provider=self.provider.name, model=self.provider.model,
                                   input_tokens=hit[1], output_tokens=hit[2], cost_usd=0.0, cached=True)
                await self._record(LLMCall(purpose, self.provider.model, hit[1], hit[2], 0.0, True, 0.0, True))
                return result
        self.ledger.check()
        est = worst_case_cost(self.provider.model, system, user, max_tokens, len(images or []))
        self.ledger.reserve(est)
        t0 = time.monotonic()
        actual: float | None = None
        try:
            try:
                extra = {"images": images} if images else {}
                try:
                    with profiling.op(profiling.AI, pkey):
                        result = await self.provider.complete(system, user, max_tokens=max_tokens, json_mode=json_mode,
                                                              **extra)
                except TypeError as exc:
                    if images:
                        raise LLMError(f"provider {self.provider.name} does not accept images") from exc
                    raise
            except LLMError as exc:
                await self._record(LLMCall(purpose, self.provider.model, 0, 0, 0.0, False,
                                           round(time.monotonic() - t0, 3), False, str(exc)[:200]))
                raise
            actual = float(result.cost_usd or 0.0)
        finally:
            self.ledger.release(est, actual, purpose)
        await self._record(LLMCall(purpose, result.model, result.input_tokens, result.output_tokens,
                                   float(result.cost_usd or 0.0), False, round(time.monotonic() - t0, 3),
                                   not result.refused, "refused" if result.refused else ""))
        if self.cache is not None and result.text and not result.refused and "response truncated at max_tokens" not in result.notes:
            self.cache.put(key, self.provider.model, result)
        return result

    async def ask_json(self, purpose: str, system: str, user: str, max_tokens: int = 1500,
                       images: list[bytes] | None = None) -> tuple[dict[str, Any] | None, LLMResult]:
        """Return (parsed JSON object or None if unparseable/refused, raw result)."""
        result = await self.complete(purpose, system, user, max_tokens=max_tokens, json_mode=True, images=images)
        if result.refused:
            return None, result
        data = parse_json_object(result.text)
        if data is None:  # one corrective retry (a different prompt, so it is cached separately)
            retry_user = user + "\n\nYour previous reply was not a complete JSON object. Reply with the JSON object only."
            result = await self.complete(purpose, system, retry_user, max_tokens=max_tokens * 2, json_mode=True, images=images)
            data = None if result.refused else parse_json_object(result.text)
        return data, result

    async def _record(self, call: LLMCall) -> None:
        self.ledger.record(call)
        if self.on_call is not None:
            await self.on_call(call)


def parse_json_object(text: str) -> dict[str, Any] | None:
    text = (text or "").strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        value = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


_PROCESS_LEDGER: CostLedger | None = None


def process_ledger() -> CostLedger:
    """Totals for this server process; carries the optional ACCESSPATH_LLM_MAX_USD cap."""
    global _PROCESS_LEDGER
    if _PROCESS_LEDGER is None:
        from accesspath.config import get_settings

        _PROCESS_LEDGER = CostLedger(max_usd=get_settings().llm_max_usd)
    return _PROCESS_LEDGER


def make_client(on_call: OnCall | None = None, max_usd: float | None = None, provider: LLMProvider | None = None) -> LLMClient:
    """Build the configured client. Raises LLMError when no provider is configured: AI is required."""
    from accesspath.config import get_settings
    from accesspath.llm.base import get_provider

    settings = get_settings()
    provider = provider or get_provider()
    if provider is None:
        raise LLMError("AI exploration requires an LLM provider. Set OPENROUTER_API_KEY in .env "
                       "(or ACCESSPATH_LLM_PROVIDER/ACCESSPATH_LLM_MODEL).")
    cache = ResponseCache(settings.data_dir / "llm_cache.db") if settings.llm_cache else None
    ledger = CostLedger(max_usd=max_usd, parent=process_ledger())
    return LLMClient(provider, ledger=ledger, cache=cache, on_call=on_call)
