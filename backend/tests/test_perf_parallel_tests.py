"""Perf P-WS2: the test phase runs tasks (and a barrier's repeat beside its AI keyboard second opinion) concurrently.

What must not change: verdicts, their reasons, the order of results and events, the budget checks, cancellation. What is
bounded: workers (test_parallel) and, on live sites, browser contexts per host (browser/pacing.py, shared process-wide).
No paid calls: scripted model, stubbed runs, and the local benchmark portal.
"""

from __future__ import annotations

import asyncio
import random
import time
from types import SimpleNamespace
from typing import Any

import pytest

from accesspath.browser import pacing
from accesspath.browser.pacing import HostSlots, MAX_CONTEXTS_PER_HOST
from accesspath.config import Settings, get_settings, set_settings
from accesspath.explore.discover import DiscoveredWorkflow
from accesspath.explore.pipeline import KEYBOARD_RESERVE, ExplorationPipeline, ExploreOptions, run_exploration
from accesspath.llm.client import CostLedger, LLMCall, LLMClient
from accesspath.llm.mock import MockProvider


# ----------------------------------------------------------------------------------------------------- host slots
async def test_host_slots_never_exceed_the_limit_and_serve_in_order() -> None:
    slots = HostSlots(limit=3)
    held = [0]
    peak = [0]
    order: list[int] = []

    async def user(i: int, n: int) -> None:
        async with slots.hold("https://site.example/a", n):
            order.append(i)
            held[0] += n
            peak[0] = max(peak[0], held[0])
            await asyncio.sleep(random.uniform(0.005, 0.03))
            held[0] -= n

    random.seed(7)
    await asyncio.gather(*(user(i, 2 if i % 3 == 0 else 1) for i in range(30)))
    assert peak[0] <= 3 and slots.peak["site.example"] <= 3 and slots.used("site.example") == 0
    # First come, first served: a two-context request is never overtaken by later single ones.
    assert order == sorted(order)
    # Other hosts have their own count.
    async with slots.hold("https://other.example/", 3):
        async with slots.hold("https://site.example/", 3):
            assert slots.used("other.example") == 3 and slots.used("site.example") == 3


async def test_a_cancelled_waiter_leaves_the_queue_and_never_leaks_a_slot() -> None:
    slots = HostSlots(limit=3)
    async with slots.hold("https://h.example/", 2):
        waiter = asyncio.ensure_future(slots.acquire("h.example", 2))  # cannot fit while 2 are held
        await asyncio.sleep(0.01)
        later = asyncio.ensure_future(slots.acquire("h.example", 1))  # queued behind it (first come, first served)
        await asyncio.sleep(0.01)
        assert not later.done()
        waiter.cancel()
        await asyncio.gather(waiter, return_exceptions=True)
        await asyncio.wait_for(later, 1)  # the head left: the single request is served at once
        slots._release("h.example", 1)
    assert slots.used("h.example") == 0


async def test_slots_apply_only_on_live_sites() -> None:
    old = get_settings()
    before = pacing.host_slots().used("127.0.0.1")
    async with pacing.context_slots("http://127.0.0.1:1/x", 3):
        assert pacing.host_slots().used("127.0.0.1") == before  # local benchmark: no limit
    set_settings(Settings(live=True))
    try:
        async with pacing.context_slots("http://127.0.0.1:1/x", 2):
            assert pacing.host_slots().used("127.0.0.1") == before + 2
    finally:
        set_settings(old)
    assert pacing.host_slots().used("127.0.0.1") == before


# ------------------------------------------------------------------------------------------- stubbed test phase
def _report(verdict: str, failed: int | None = None, run_id: str = "r") -> SimpleNamespace:
    steps = [SimpleNamespace(status="failed", index=failed)] if failed is not None else []
    status = SimpleNamespace(value="completed")
    return SimpleNamespace(run_id=run_id, verdict=verdict, verdict_reason=f"{verdict} reason", equivalent=None,
                           keyboard=SimpleNamespace(steps=steps, status=SimpleNamespace(value="failed" if failed is not None else "completed")),
                           standard=SimpleNamespace(status=status), metrics={}, findings=[])


class Probe:
    """Counts the browser contexts the stubbed runs hold (2 per differential, 1 per AI keyboard or outcome run)."""

    def __init__(self) -> None:
        self.contexts = 0
        self.peak = 0
        self.tasks = 0
        self.peak_tasks = 0
        self.log: list[tuple[str, str, float]] = []
        self.kb_started = 0
        self.kb_stopped_early = 0

    def hold(self, n: int) -> None:
        self.contexts += n
        self.peak = max(self.peak, self.contexts)


def _pipeline(parallel: int, plan: dict[str, dict[str, Any]], probe: Probe, *, ceiling: float = 4.0,
              delay: float = 0.03) -> ExplorationPipeline:
    """plan[wf.id] = {"initial": verdict, "repeat": verdict, "repeat_step": int, "kb_same": bool}."""
    client = LLMClient(MockProvider([]), ledger=CostLedger())
    pipe = ExplorationPipeline("x", "http://127.0.0.1/", client,
                               ExploreOptions(test_parallel=parallel, cost_ceiling_usd=ceiling, investigate=False))
    pipe.crawler = SimpleNamespace(graph=SimpleNamespace(state=lambda s: None))
    rnd = random.Random(sum(map(ord, "".join(plan))))
    jitter = {k: rnd.uniform(0.5, 1.5) for k in plan}

    async def learn(wf):
        probe.hold(1)
        try:
            await asyncio.sleep(delay / 3)
        finally:
            probe.contexts -= 1
        return wf

    async def differential(wf, kind, init_scripts=None, screenshots=None):
        p = plan[wf.id]
        probe.hold(2)
        probe.log.append((wf.id, f"{kind}+", time.monotonic()))
        try:
            await asyncio.sleep(delay * jitter[wf.id])
        finally:
            probe.contexts -= 2
        probe.log.append((wf.id, f"{kind}-", time.monotonic()))
        if kind == "initial":
            return _report(p["initial"], 1 if p["initial"] == "barrier_confirmed" else None, run_id=f"{wf.id}-1")
        return _report(p["repeat"], p.get("repeat_step", 1) if p["repeat"] == "barrier_confirmed" else None, run_id=f"{wf.id}-2")

    async def ai_keyboard(wf, report, init_scripts=None, cancel=None):
        stop = cancel or pipe.cancel
        probe.hold(1)
        probe.kb_started += 1
        probe.log.append((wf.id, "kb+", time.monotonic()))
        try:
            for _ in range(6):  # turns: the stop is checked between them, as the keyboard operator does
                if stop.cancelled:
                    probe.kb_stopped_early += 1
                    return {"completed": False, "same_outcome": False, "reason": "stopped", "run_id": f"{wf.id}-kb"}
                await asyncio.sleep(delay * 2.5 / 6)
                pipe.client.ledger.record(LLMCall("keyboard_operate", "m", 1, 1, 0.001, False, 0.0, True))
        finally:
            probe.contexts -= 1
            probe.log.append((wf.id, "kb-", time.monotonic()))
        same = plan[wf.id].get("kb_same", False)
        return {"completed": same, "same_outcome": same, "reason": "done", "run_id": f"{wf.id}-kb", "key_presses": 9}

    pipe.learn_outcome = learn
    pipe._differential = differential
    pipe._ai_keyboard = ai_keyboard
    real = pipe.test_workflow

    async def counted(wf):
        probe.tasks += 1
        probe.peak_tasks = max(probe.peak_tasks, probe.tasks)
        try:
            return await real(wf)
        finally:
            probe.tasks -= 1

    pipe.test_workflow = counted
    return pipe


def _wfs(plan: dict[str, Any]) -> list[DiscoveredWorkflow]:
    return [DiscoveredWorkflow(id=k, name=f"task {k}", goal="g", state="S0", start_url="http://127.0.0.1/sites/x/", steps=[],
                               completion_text="done") for k in plan]


PLAN = {
    "a": {"initial": "barrier_confirmed", "repeat": "barrier_confirmed"},                     # confirmed
    "b": {"initial": "no_barrier", "repeat": "no_barrier"},                                   # passes
    "c": {"initial": "barrier_confirmed", "repeat": "no_barrier"},                            # not reproduced
    "d": {"initial": "barrier_confirmed", "repeat": "barrier_confirmed", "kb_same": True},    # AI keyboard user succeeds
    "e": {"initial": "barrier_confirmed", "repeat": "barrier_confirmed", "repeat_step": 2},   # other step failed
    "f": {"initial": "inconclusive", "repeat": "inconclusive"},
    "g": {"initial": "no_barrier", "repeat": "no_barrier"},
    "h": {"initial": "barrier_confirmed", "repeat": "barrier_confirmed"},
}


def _summary(results: list[dict[str, Any]]) -> list[tuple]:
    return [(r["workflow"]["id"], r["verdict"], r["verdict_reason"], r["confirmed"], [a["kind"] for a in r["attempts"]],
             bool(r["keyboard_ai"]), (r["keyboard_ai"] or {}).get("same_outcome")) for r in results]


async def _phase(pipe: ExplorationPipeline, workflows: list[DiscoveredWorkflow]) -> tuple[list[dict[str, Any]], list[str]]:
    results: list[dict[str, Any]] = []
    emitted: list[str] = []

    async def emit(kind, data):
        if kind == "workflow_result":
            emitted.append(data["workflow"]["id"])

    pipe._emit_fn = emit

    async def deliver(i, r):
        results.append(r)
        await pipe.emit("workflow_result", {k: v for k, v in r.items() if not k.startswith("_")})

    await pipe.in_order(workflows, pipe.test_workflow, deliver)
    return results, emitted


async def test_verdicts_reasons_and_order_are_the_same_with_one_or_three_workers() -> None:
    p1, p3 = Probe(), Probe()
    seq, seq_events = await _phase(_pipeline(1, PLAN, p1), _wfs(PLAN))
    par, par_events = await _phase(_pipeline(3, PLAN, p3), _wfs(PLAN))
    assert _summary(seq) == _summary(par)
    assert [r["workflow"]["id"] for r in par] == list(PLAN) == par_events == seq_events
    by = {r["workflow"]["id"]: r for r in par}
    assert by["a"]["confirmed"] and by["h"]["confirmed"] and by["d"]["verdict"] == "no_barrier"
    assert by["c"]["verdict"] == "inconclusive" and by["e"]["verdict"] == "inconclusive"
    # One worker is the old sequence: one task at a time, the second opinion after the repeat.
    assert p1.peak_tasks == 1 and p1.peak <= 2 and not any("keyboard_ai_unused" in r for r in seq)
    assert p3.peak_tasks == 3
    # The repeat and the AI keyboard check overlap with three workers.
    t = {(w, k): at for w, k, at in p3.log}
    assert t[("a", "kb+")] < t[("a", "repeat-")]
    # A repeat that did not reproduce: the early second opinion is stopped and recorded as not used.
    for wid in ("c", "e"):
        assert by[wid]["keyboard_ai"] is None
        assert by[wid]["keyboard_ai_unused"]["not_used"] == "repeat did not reproduce the barrier"
    assert p3.kb_stopped_early >= 1 and p1.kb_started == 3


async def test_live_sites_hold_at_most_three_contexts_per_host_local_sites_use_the_option() -> None:
    plan = {f"t{i}": PLAN["a"] if i % 2 else PLAN["b"] for i in range(10)}
    old = get_settings()
    set_settings(Settings(live=True))
    try:
        live = Probe()
        pipe = _pipeline(6, plan, live)
        assert pipe.test_workers() == MAX_CONTEXTS_PER_HOST
        results, _ = await _phase(pipe, _wfs(plan))
    finally:
        set_settings(old)
    assert live.peak <= MAX_CONTEXTS_PER_HOST and pacing.host_slots().peak.get("127.0.0.1", 0) <= MAX_CONTEXTS_PER_HOST
    assert pacing.host_slots().used("127.0.0.1") == 0
    assert [r["workflow"]["id"] for r in results] == list(plan)
    local = Probe()
    pipe = _pipeline(6, plan, local)
    assert pipe.test_workers() == 6
    results2, _ = await _phase(pipe, _wfs(plan))
    assert local.peak_tasks <= 6 and local.peak > MAX_CONTEXTS_PER_HOST  # local benchmark: the option's value
    assert _summary(results) == _summary(results2)


async def test_cancelling_stops_new_tasks_and_keeps_the_order() -> None:
    plan = {f"t{i}": PLAN["b"] for i in range(12)}
    probe = Probe()
    pipe = _pipeline(3, plan, probe, delay=0.05)
    started: list[str] = []
    real = pipe.test_workflow

    async def watched(wf):
        started.append(wf.id)
        if len(started) == 4:
            pipe.cancel.cancel()
        return await real(wf)

    pipe.test_workflow = watched
    results, emitted = await _phase(pipe, _wfs(plan))
    assert len(started) == 4  # nothing starts after the cancel
    assert emitted == [r["workflow"]["id"] for r in results] == started[: len(results)]


async def test_a_cancel_during_the_repeat_discards_the_early_second_opinion_as_the_sequence_would() -> None:
    plan = {"a": PLAN["a"]}
    seq_probe, par_probe = Probe(), Probe()
    out = []
    for parallel, probe in ((1, seq_probe), (3, par_probe)):
        pipe = _pipeline(parallel, plan, probe)
        diff = pipe._differential

        async def cancel_in_repeat(wf, kind, init_scripts=None, screenshots=None, _d=diff, _p=pipe):
            rep = await _d(wf, kind)
            if kind == "repeat":
                _p.cancel.cancel()
            return rep

        pipe._differential = cancel_in_repeat
        out.append(await pipe.test_workflow(_wfs(plan)[0]))
    seq, par = out
    assert (seq["verdict"], seq["confirmed"], seq["keyboard_ai"]) == (par["verdict"], par["confirmed"], par["keyboard_ai"])
    assert par["keyboard_ai_unused"]["not_used"] == "exploration cancelled"


async def test_the_budget_check_before_the_second_opinion_holds_with_any_worker_count() -> None:
    for parallel in (1, 3):
        probe = Probe()
        pipe = _pipeline(parallel, PLAN, probe, ceiling=0.5)
        # Spent up to the hard cap: the keyboard check cannot run, the barrier is not reported as confirmed.
        pipe.client.ledger.record(LLMCall("x", "m", 1, 1, pipe.hard_cap(), False, 0.0, True))
        assert pipe.over_cost(reserve=False)
        results, _ = await _phase(pipe, _wfs(PLAN))
        by = {r["workflow"]["id"]: r for r in results}
        assert probe.kb_started == 0
        assert not any(r["confirmed"] for r in results)
        assert "could not run (budget" in by["a"]["verdict_reason"] and "could not run (budget" in by["h"]["verdict_reason"]
        assert by["c"]["verdict"] == "inconclusive" and "not reproduced" in by["c"]["verdict_reason"]


async def test_spend_in_the_keyboard_reserve_still_lets_the_second_opinion_run_but_stops_new_exploration() -> None:
    probe = Probe()
    pipe = _pipeline(3, PLAN, probe, ceiling=0.5)
    pipe.client.ledger.record(LLMCall("x", "m", 1, 1, pipe.hard_cap() * (1 - KEYBOARD_RESERVE) + 0.001, False, 0.0, True))
    assert pipe.over_cost() and not pipe.over_cost(reserve=False)
    results, _ = await _phase(pipe, _wfs(PLAN))
    assert {r["workflow"]["id"] for r in results if r["confirmed"]} == {"a", "h"} and probe.kb_started >= 3


def test_the_hard_cap_keeps_one_calls_headroom_per_test_worker() -> None:
    client = LLMClient(MockProvider([]), ledger=CostLedger())
    p = ExplorationPipeline("x", "http://127.0.0.1/", client, ExploreOptions(cost_ceiling_usd=1.0, operator_parallel=2,
                                                                            test_parallel=5))
    assert p.hard_cap() == pytest.approx(1.0 - 5 * 0.04)
    p.opt.test_parallel = 1
    assert p.hard_cap() == pytest.approx(1.0 - 2 * 0.04)


# --------------------------------------------------------------------------------- local benchmark portal (browser)
def _local(wid: str) -> str:
    return wid.split("-", 1)[1] if "perfp2" in wid else wid  # without the exploration's id prefix


def _sig(res: dict[str, Any]) -> list[tuple]:
    return [(_local(w["workflow"]["id"]), w["verdict"], w["confirmed"], [a["kind"] for a in w.get("attempts") or []],
             w.get("variant_of")) for w in res["workflows"]]


@pytest.mark.browser
async def test_portal_verdicts_and_order_match_with_one_and_three_workers(bench_server, browser_manager) -> None:
    from test_explore_pipeline import respond

    out: dict[int, dict[str, Any]] = {}
    for parallel in (1, 3):
        events: list[str] = []

        async def emit(kind, data, _e=events):
            if kind == "workflow_result":
                _e.append(_local(data["workflow"]["id"]))

        client = LLMClient(MockProvider(respond), ledger=CostLedger())
        res = await run_exploration(f"20261214-00000{parallel}-perfp2", get_settings().bench_origin + "/sites/portal-school/home",
                                    client, ExploreOptions(screenshots="none", test_parallel=parallel, repair=False,
                                                           source_repair=False, fixes=False), emit=emit)
        tm = res["timings"]
        after = min(v for k, v in tm.items() if v > tm["test"] and k != "test")
        res["_test_s"] = after - tm["test"]
        res["_events"] = events
        out[parallel] = res
        print(f"test phase with {parallel} worker(s): {res['_test_s']:.1f} s; total {res.get('duration_s')}; results {_sig(res)}")
    seq, par = out[1], out[3]
    assert _sig(seq) == _sig(par)
    assert [_local(w["workflow"]["id"]) for w in par["workflows"]] == [_local(w["workflow"]["id"]) for w in seq["workflows"]]
    assert seq["_events"] == par["_events"]
    assert any(w["confirmed"] for w in par["workflows"])
    assert seq["summary"]["barriers_confirmed"] == par["summary"]["barriers_confirmed"]
