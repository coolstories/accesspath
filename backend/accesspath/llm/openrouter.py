"""OpenRouter provider (OpenAI-compatible chat completions) with real usage and cost accounting.

* The API key is read from OPENROUTER_API_KEY at construction and kept in a private attribute;
  it is never included in exceptions, logs, repr() or any API response.
* Cost comes from OpenRouter's own `usage.cost` field (USD), not from a local price table.
* Temperature 0 and JSON mode keep outputs as stable and parseable as the model allows.
"""

from __future__ import annotations

import asyncio
import base64
import os
import time
from typing import Any

import httpx

from accesspath.llm.base import LLMError, LLMResult

URL = "https://openrouter.ai/api/v1/chat/completions"


# Room added to max_tokens for a model that must reason; the spending reservation counts it too (client.worst_case_cost).
REASONING_TOKENS = 2048


class OpenRouterProvider:
    name = "openrouter"

    # Waits after a failed attempt (connection error, 429 or 5xx): about a minute in all, so a short outage does not
    # silently cost the exploration its findings. Connection failures are not billed.
    RETRY_DELAYS: tuple[float, ...] = (1.0, 2.0, 4.0, 8.0, 16.0, 30.0)

    def __init__(self, model: str, api_key: str | None = None, transport: httpx.AsyncBaseTransport | None = None,
                 timeout_s: float = 90.0, reasoning: bool | None = None) -> None:
        key = api_key if api_key is not None else os.environ.get("OPENROUTER_API_KEY", "")
        if not key.strip():
            raise LLMError("OPENROUTER_API_KEY is not set (put it in .env or the environment)")
        self.__key = key.strip()
        self.model = model
        self._transport = transport
        self._timeout = timeout_s
        # Hidden reasoning tokens are billed and can exhaust max_tokens before any JSON is produced;
        # the tasks here are short structured extractions, so reasoning is off unless enabled.
        self.reasoning = reasoning if reasoning is not None else os.environ.get("ACCESSPATH_LLM_REASONING", "0") == "1"
        self._reasoning_required = False

    def __repr__(self) -> str:
        return f"OpenRouterProvider(model={self.model!r})"

    @staticmethod
    def _require_reasoning(payload: dict[str, Any], max_tokens: int) -> None:
        payload["reasoning"] = {"effort": "low"}
        payload["max_tokens"] = max_tokens + REASONING_TOKENS  # reasoning tokens count against max_tokens
        payload.pop("temperature", None)  # reasoning modes take the default temperature

    async def complete(self, system: str, user: str, max_tokens: int = 1500, json_mode: bool = False,
                       images: list[bytes] | None = None) -> LLMResult:
        content: Any = user
        if images:
            # Screenshots of authorised (local, synthetic) pages only; sent as data URLs.
            content = [{"type": "text", "text": user}] + [
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(img).decode()}}
                for img in images]
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
            "max_tokens": max_tokens,
            "temperature": 0,
            "usage": {"include": True},
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        if self._reasoning_required:
            self._require_reasoning(payload, max_tokens)
        elif not self.reasoning:
            payload["reasoning"] = {"enabled": False}
        headers = {"Authorization": f"Bearer {self.__key}", "Content-Type": "application/json"}
        t0 = time.monotonic()
        data: dict[str, Any] | None = None
        last_error = "no response"
        for attempt, delay in enumerate(self.RETRY_DELAYS):
            try:
                async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                    resp = await client.post(URL, json=payload, headers=headers)
            except httpx.HTTPError as exc:
                last_error = f"request failed ({exc.__class__.__name__})"
                if attempt + 1 < len(self.RETRY_DELAYS):
                    await asyncio.sleep(delay)
                continue
            if resp.status_code in (429, 500, 502, 503, 504):
                last_error = f"HTTP {resp.status_code}"
                if attempt + 1 < len(self.RETRY_DELAYS):
                    await asyncio.sleep(delay)
                continue
            if resp.status_code == 401:
                raise LLMError("OpenRouter rejected the API key (HTTP 401)")
            if resp.status_code == 402:
                raise LLMError("OpenRouter reports insufficient credits or a spending limit was reached (HTTP 402)")
            if resp.status_code == 400 and not self._reasoning_required and "reasoning is mandatory" in _safe_error(resp).lower():
                # Some models (e.g. the escalation model) cannot run without reasoning: use the lowest effort, with
                # room for it in the token budget, from now on for this provider.
                self._reasoning_required = True
                self._require_reasoning(payload, max_tokens)
                continue
            if resp.status_code >= 400:
                raise LLMError(f"OpenRouter error HTTP {resp.status_code}: {_safe_error(resp)}")
            try:
                data = resp.json()
            except ValueError as exc:
                raise LLMError("OpenRouter returned a non-JSON response") from exc
            break
        if data is None:
            raise LLMError(f"OpenRouter request failed after retries: {last_error}")
        if isinstance(data.get("error"), dict):
            raise LLMError(f"OpenRouter error: {str(data['error'].get('message', ''))[:200]}")
        try:
            choice = data["choices"][0]
            text = choice["message"].get("content") or ""
            finish = choice.get("finish_reason") or ""
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise LLMError("unexpected response shape from OpenRouter") from exc
        usage = data.get("usage") or {}
        cost = usage.get("cost")
        notes = []
        if finish == "length":
            notes.append("response truncated at max_tokens")
        refused = finish == "content_filter" or (not text and bool(choice["message"].get("refusal")))
        return LLMResult(
            text=text, provider=self.name, model=str(data.get("model") or self.model),
            input_tokens=int(usage.get("prompt_tokens") or 0), output_tokens=int(usage.get("completion_tokens") or 0),
            cost_usd=float(cost) if cost is not None else None, refused=refused, notes=notes,
            latency_s=round(time.monotonic() - t0, 3),
        )


def _safe_error(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        msg = body.get("error", {}).get("message") if isinstance(body, dict) else None
        return str(msg or "")[:200]
    except ValueError:
        return ""
