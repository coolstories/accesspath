"""Phase 7 item 8: the spending limit is a hard cap, attacked from every side (all offline, no real calls).

A call reserves its worst-case cost before it starts (client.worst_case_cost), so calls in flight at the same time,
escalation to a stronger model, retries, errors and a parent (process) ledger can never together pass the cap. A call
that costs more than its reservation is an estimate error: it is recorded in `ledger.overruns`, never hidden."""

from __future__ import annotations

import asyncio

import pytest

from accesspath.llm.base import LLMError, LLMResult
from accesspath.llm.client import BudgetExceeded, CostLedger, LLMClient, ResponseCache, worst_case_cost


class FakeProvider:
    """Answers after `delay` seconds and bills `cost` per call; `fail` raises instead."""

    name = "fake"

    def __init__(self, model: str = "cheap/model", cost: float = 0.01, delay: float = 0.05, fail: bool = False) -> None:
        self.model, self.cost, self.delay, self.fail = model, cost, delay, fail
        self.started = 0
        self.in_flight = 0
        self.peak = 0

    async def complete(self, system: str, user: str, max_tokens: int = 1500, json_mode: bool = False) -> LLMResult:
        self.started += 1
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        try:
            await asyncio.sleep(self.delay)
            if self.fail:
                raise LLMError("upstream failure")
            return LLMResult(text='{"ok": true}', provider=self.name, model=self.model, input_tokens=100,
                             output_tokens=50, cost_usd=self.cost)
        finally:
            self.in_flight -= 1


def _cheap_est() -> float:
    return worst_case_cost("cheap/model", "s", "u000", 300)


async def _gather(client: LLMClient, n: int, purpose: str = "operate") -> tuple[int, int]:
    async def one(i: int) -> bool:
        try:
            await client.complete(purpose, "s", f"u{i:03d}", max_tokens=300)
            return True
        except BudgetExceeded:
            return False

    done = await asyncio.gather(*(one(i) for i in range(n)))
    return sum(done), n - sum(done)


async def test_twenty_concurrent_calls_never_pass_the_cap() -> None:
    est = _cheap_est()
    cap = est * 5.5  # room for five worst-case calls at once
    ledger = CostLedger(max_usd=cap)
    provider = FakeProvider(cost=est * 0.9)
    ok, refused = await _gather(LLMClient(provider, ledger=ledger), 20)
    assert provider.started == ok and refused > 0
    assert ledger.spent_usd <= cap and ledger.reserved == pytest.approx(0.0)
    assert provider.peak <= 5  # never more calls in flight than the cap can pay for in the worst case
    # Without reservations, all 20 would have started together (each saw spend 0) and spent 4x the cap.
    assert ledger.overruns == []


async def test_escalation_to_a_stronger_model_reserves_at_its_rate_from_the_same_ledger() -> None:
    strong_est = worst_case_cost("anthropic/claude-sonnet-5.5", "s", "u000", 300)
    assert strong_est > 3 * _cheap_est()
    ledger = CostLedger(max_usd=strong_est * 2.5)
    cheap = FakeProvider(cost=_cheap_est() * 0.5)
    strong = FakeProvider(model="anthropic/claude-sonnet-5.5", cost=strong_est * 0.5)
    c1, c2 = LLMClient(cheap, ledger=ledger), LLMClient(strong, ledger=ledger)
    results = await asyncio.gather(_gather(c1, 10), _gather(c2, 10))
    assert strong.peak <= 2
    assert ledger.spent_usd <= ledger.max_usd and ledger.reserved == pytest.approx(0.0)
    assert sum(r[1] for r in results) > 0


async def test_a_call_that_costs_more_than_its_estimate_is_recorded_and_stops_further_calls() -> None:
    est = _cheap_est()
    ledger = CostLedger(max_usd=est * 3)
    client = LLMClient(FakeProvider(cost=est * 2.5), ledger=ledger)  # the estimate is wrong for this provider
    await client.complete("operate", "s", "u1", max_tokens=300)
    assert ledger.overruns and ledger.overruns[0]["actual"] > ledger.overruns[0]["reserved"]
    with pytest.raises(BudgetExceeded):  # spent 2.5 est + 1 est reservation > 3 est
        await client.complete("operate", "s", "u2", max_tokens=300)


async def test_cache_hits_are_free_and_reserve_nothing(tmp_path) -> None:
    est = _cheap_est()
    ledger = CostLedger(max_usd=est * 1.5)
    provider = FakeProvider(cost=est * 0.9)
    client = LLMClient(provider, ledger=ledger, cache=ResponseCache(tmp_path / "c.db"))
    await client.complete("operate", "s", "same", max_tokens=300)
    for _ in range(5):  # served from cache: no reservation, no spend, no call
        r = await client.complete("operate", "s", "same", max_tokens=300)
        assert r.cached and r.cost_usd == 0.0
    assert provider.started == 1 and ledger.spent_usd == pytest.approx(est * 0.9)
    with pytest.raises(BudgetExceeded):  # a new prompt is a paid call: 0.9 + 1 > 1.5
        await client.complete("operate", "s", "different", max_tokens=300)


async def test_a_failed_call_releases_its_reservation() -> None:
    est = _cheap_est()
    ledger = CostLedger(max_usd=est * 1.2)
    failing = LLMClient(FakeProvider(fail=True), ledger=ledger)
    for _ in range(5):
        with pytest.raises(LLMError):
            await failing.complete("operate", "s", "u", max_tokens=300)
    assert ledger.reserved == pytest.approx(0.0) and ledger.spent_usd == 0.0
    await LLMClient(FakeProvider(cost=est * 0.5), ledger=ledger).complete("operate", "s", "u", max_tokens=300)


async def test_a_parent_ledger_cap_holds_across_children_and_rolls_back_the_child() -> None:
    est = _cheap_est()
    parent = CostLedger(max_usd=est * 2.5)
    children = [CostLedger(max_usd=est * 10, parent=parent) for _ in range(4)]
    results = await asyncio.gather(*(_gather(LLMClient(FakeProvider(cost=est * 0.9), ledger=c), 5) for c in children))
    assert parent.spent_usd <= parent.max_usd
    assert sum(r[1] for r in results) > 0
    assert parent.reserved == pytest.approx(0.0) and all(c.reserved == pytest.approx(0.0) for c in children)


async def test_cancelled_calls_release_their_reservation() -> None:
    est = _cheap_est()
    ledger = CostLedger(max_usd=est * 1.5)
    client = LLMClient(FakeProvider(cost=est, delay=5.0), ledger=ledger)
    task = asyncio.create_task(client.complete("operate", "s", "u", max_tokens=300))
    await asyncio.sleep(0.05)
    assert ledger.reserved > 0
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert ledger.reserved == pytest.approx(0.0)


def test_the_estimate_covers_every_real_live1_call() -> None:
    """Calibration on the preserved live1 run (1,005 real calls, both models): no call cost more than its estimate."""
    import json
    from pathlib import Path

    from accesspath.llm.client import RATES
    from accesspath.llm.openrouter import REASONING_TOKENS

    root = Path(__file__).resolve().parents[2] / "reports" / "live" / "live1-first"
    files = sorted(root.glob("*/latest.json"))
    if not files:
        pytest.skip("live1 raw results not present")
    max_tokens = {"operate": 300, "keyboard_operate": 300, "route": 300, "perceive": 400, "repair": 900,
                  "discover": 900, "discover_retry": 1800, "investigate": 900}
    n = 0
    for f in files:
        for e in json.loads(f.read_text())["sites"]:
            for c in (e.get("result") or {}).get("llm_calls") or []:
                n += 1
                strong = "anthropic" in c["model"]
                rate_in, rate_out = RATES["strong" if strong else "cheap"]
                # input_tokens stands in for chars/3, which is at least the token count for English and HTML
                est = (c["input_tokens"] * rate_in + (max_tokens.get(c["purpose"], 900) + REASONING_TOKENS) * rate_out
                       + (0.001 if strong else 0.0002))
                assert c["cost_usd"] <= est, c
    assert n > 900
