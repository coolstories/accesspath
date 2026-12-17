"""Perf P4: shorter focus waits after a key press, the keyboard-flow-graph repeats run side by side, and repairs of
different barriers verified side by side, all with the verdicts and records of the one-at-a-time loop."""

from __future__ import annotations

import asyncio
import random
import time
from types import SimpleNamespace
from typing import Any

import pytest

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore import kfg
from accesspath.explore.crawler import FOCUS_MARK_JS, CrawlLimits, Crawler, Recipe
from accesspath.explore.graph import AccessibilityGraph, Edge, StateNode
from accesspath.models import PressKey


def _crawler(path: str, **limits: Any) -> Crawler:
    return Crawler(get_settings().bench_origin + path, authorized_origins(), "/sites/", CrawlLimits(**limits))


# --------------------------------------------------------------------------------------------- focus waits


@pytest.mark.browser
async def test_focus_wait_ends_when_focus_lands_and_still_waits_for_a_late_move(bench_server, browser_manager) -> None:
    """Tabs whose arrow keys move focus 150 ms after the key: the wait goes on until focus has moved (late) and stays,
    returns at once on the target, and lasts the whole window when the key moves nothing."""
    c = _crawler("/sites/t9-kfg/late-tabs")
    async with c._open(Recipe(url=c.start_url), keyboard=True) as (page, ex, ok):
        assert ok
        await page.focus("#t-north")
        east = "#t-east"
        # North -> South (not the target): focus moves at ~150 ms; the wait ends soon after it has stayed there.
        await c._mark_focus(page)
        await ex.execute(PressKey(key="ArrowRight"))
        t = time.monotonic()
        got = await c._await_focus(page, kfg.FOCUS_IN_JS, east, 0.4)
        took = time.monotonic() - t
        assert got is False
        assert await page.evaluate("() => document.activeElement.id") == "t-south"  # it waited for the late move
        assert took < 0.38, took
        # South -> East (the target): True as soon as focus arrives.
        await c._mark_focus(page)
        await ex.execute(PressKey(key="ArrowRight"))
        assert await c._await_focus(page, kfg.FOCUS_IN_JS, east, 0.4) is True
        # A key that moves nothing: the whole window, as before.
        await page.evaluate(FOCUS_MARK_JS, None)
        await ex.execute(PressKey(key="ArrowDown"))
        t = time.monotonic()
        assert await c._await_focus(page, kfg.FOCUS_IN_JS, "#t-north", 0.4) is False
        assert time.monotonic() - t >= 0.38


@pytest.mark.browser
async def test_a_tab_reached_only_by_late_arrow_key_focus_is_keyboard_operable(bench_server, browser_manager) -> None:
    """The key repertoire reaches the last tab with the arrow keys although focus arrives late after each key: the tab
    is not reported as a barrier."""
    c = _crawler("/sites/t9-kfg/late-tabs", max_states=3, max_depth=0, time_budget_s=150)
    g = await c.run()
    east = [e for e in g.edges if e.control_fp.endswith("#t-east")]
    detail = [(e.label, e.kind, e.keyboard_ok, e.note) for e in g.edges]
    assert east and all(e.keyboard_ok for e in east), detail
    assert any("Arrow" in (e.note or "") for e in east), detail
    found = await kfg.graph_verdicts(c, parallel=3)
    assert not [f for f in found if f["verdict"] == "barrier_confirmed" and "East" in f["workflow"]["name"]], found


# --------------------------------------------------------------------------------------------- graph verdicts in order


def _graph(n: int) -> tuple[Crawler, list[Edge]]:
    """A start state with n pointer-only controls (each an effect edge whose keyboard check failed), plus a reveal pair:
    'Menu B' opens the state 'Menu A' opens, and is judged after A (its route depends on A's repeat)."""
    c = Crawler("http://127.0.0.1:1/sites/x/home", {"http://127.0.0.1:1"}, "/sites/", CrawlLimits())
    s0 = StateNode(id="S0", url=c.start_url, path="/sites/x/home")
    s1 = StateNode(id="S1", url=c.start_url, path="/sites/x/home", parent="S0", reveal_fp="#a", reveal_depth=1)
    edges = [Edge(id="EA", source="S0", target="S1", kind="reveal", control_fp="#a", label="Menu A", role="button",
                  keyboard_reachable=False, keyboard_ok=False, note="Enter/Space did not reveal the same controls")]
    # Each its own control template (no numbers in the path or name: numbered ones are one template, in order).
    names = "abcdefghijklmnop"
    edges += [Edge(id=f"E{i}", source="S0", kind="effect", control_fp=f"#c-{names[i]}", label=f"Control {names[i]}",
                   role="", keyboard_reachable=False, keyboard_ok=False, note="control never received focus with Tab")
              for i in range(n)]
    edges.append(Edge(id="EB", source="S0", target="S1", kind="reveal", control_fp="#b", label="Menu B", role="button",
                      keyboard_reachable=False, keyboard_ok=False, note="Enter/Space did not reveal the same controls"))
    c.graph = AccessibilityGraph(start_url=c.start_url, states=[s0, s1], edges=edges)
    ctl = lambda fp, name: SimpleNamespace(fp=fp, href=None, tag="div", role="", evidence={}, name=name, text=name,  # noqa: E731
                                           label=lambda name=name: name)
    c.snapshots = {"S0": SimpleNamespace(controls=[ctl(e.control_fp, e.label) for e in edges], url=c.start_url)}
    c.recipes = {"S0": Recipe(url=c.start_url), "S1": Recipe(url=c.start_url, steps=[("click", "#a", "button")])}
    return c, edges


_ACTIVE = {"now": 0, "peak": 0}


def _fake_probes(c: Crawler, works: set[str], seen_slow: list[float], seed: int) -> None:
    rnd = random.Random(seed)

    async def probe_once(st: Any, how: str, ctl: Any, pre_wait: float = 0.0):
        seen_slow.append(c.slow)
        _ACTIVE["now"] += 1
        _ACTIVE["peak"] = max(_ACTIVE["peak"], _ACTIVE["now"])
        await asyncio.sleep(rnd.uniform(0.0, 0.05))  # later ones often finish first
        _ACTIVE["now"] -= 1
        c._skip(st, ctl, f"note from the repeat of {ctl.fp}")
        if ctl.fp in ("#a", "#c-d"):
            loc = c._local()  # clicked through its own handler (as Crawler._click records it)
            (loc["dom"] if loc is not None else c._dom_clicked).add(ctl.fp)
        kind = "reveal" if ctl.fp in ("#a", "#b") else "effect"
        e = Edge(id="R" + ctl.fp, source=st.id, kind=kind, control_fp=ctl.fp, label=ctl.label(), role="",
                 keyboard_ok=ctl.fp in works, kb_evidence="activated",
                 note="reached on the repeat" if ctl.fp in works else "Enter/Space produced no change")
        return e, None, []

    async def repertoire(st: Any, how: str, ctl: Any, edge: Any, new_fps: list[str]) -> None:
        await asyncio.sleep(rnd.uniform(0.0, 0.02))

    c._probe_once = probe_once  # type: ignore[method-assign]
    c._kb_repertoire = repertoire  # type: ignore[method-assign]


async def _verdicts(parallel: int, seed: int) -> tuple[list[tuple[str, str, str]], list[str], list[Any], list[float], set[str]]:
    c, edges = _graph(8)
    slow: list[float] = []
    _fake_probes(c, works={"#a", "#c-c", "#c-f"}, seen_slow=slow, seed=seed)
    found = await kfg.graph_verdicts(c, parallel=parallel)
    assert c.slow == 1.0  # the repeats' slow waits never leaked to the caller
    return ([(f["workflow"]["id"], f["verdict"], f["verdict_reason"]) for f in found],
            [u["reason"] for u in c.graph.unexplored], [(e.id, e.keyboard_ok, e.note, e.kb_evidence) for e in edges],
            slow, set(c._dom_clicked))


async def test_graph_verdicts_side_by_side_give_the_sequential_records_in_order() -> None:
    _ACTIVE["peak"] = 0
    want = await _verdicts(1, seed=0)
    assert _ACTIVE["peak"] == 1
    for seed in range(4):
        got = await _verdicts(3, seed=seed)
        assert got[0] == want[0]
        assert got[1] == want[1]  # skip records in edge order
        assert got[2] == want[2]  # edges made keyboard-operable by their repeat, applied in order
        assert got[4] == want[4]
        assert set(got[3]) == {kfg.SLOW_REPEAT}  # every repeat ran slow
    assert _ACTIVE["peak"] == 3  # side by side, three at a time (CrawlLimits.concurrency 4, less one)
    ids = [x[0] for x in want[0]]
    assert ids == ["kfg-EA"] + [f"kfg-E{i}" for i in range(8)] + ["kfg-EB"]
    by = {x[0]: x for x in want[0]}
    assert by["kfg-EA"][1] == "no_barrier" and by["kfg-E2"][1] == "no_barrier"
    assert by["kfg-E0"][1] == "barrier_confirmed"
    # 'Menu B' opens what 'Menu A' opens; A worked by keyboard on its repeat: B's goal is reached (the route waited for
    # A's repeat), as in sequence.
    assert by["kfg-EB"][1] == "no_barrier" and "Menu A" in by["kfg-EB"][2]


async def test_repeats_of_one_template_run_in_order() -> None:
    """Controls made from one template: the third repeat sees the first two's failures (rep_fails), in order."""
    c, edges = _graph(0)
    for i in range(4):
        e = Edge(id=f"T{i}", source="S0", kind="effect", control_fp=f"#list > li:nth-of-type({i + 1}) > span",
                 label=f"Item {i}", role="", keyboard_reachable=False, keyboard_ok=False, note="no change")
        edges.insert(-1, e)
        c.snapshots["S0"].controls.append(SimpleNamespace(fp=e.control_fp, href=None, tag="span", role="", evidence={},
                                                          name="Item", text="Item", label=lambda i=i: f"Item {i}"))
    c.graph.edges = edges
    order: list[str] = []
    slow: list[float] = []
    _fake_probes(c, works=set(), seen_slow=slow, seed=7)

    async def repertoire(st: Any, how: str, ctl: Any, edge: Any, new_fps: list[str]) -> None:
        if ctl.fp.startswith("#list"):
            order.append(ctl.fp)
        await asyncio.sleep(0.01 * (5 - len(order)))

    c._kb_repertoire = repertoire  # type: ignore[method-assign]
    found = await kfg.graph_verdicts(c, parallel=3)
    items = [f for f in found if f["workflow"]["id"].startswith("kfg-T")]
    # Two failures of the template, then the others are not tried again (in edge order).
    assert order == ["#list > li:nth-of-type(1) > span", "#list > li:nth-of-type(2) > span"]
    assert ["not tried again" in (f["kfg"]["repeat"]["note"] or "") for f in items] == [False, False, True, True]


# --------------------------------------------------------------------------------------------- repairs in order


async def test_repairs_side_by_side_keep_order_page_lanes_and_records(monkeypatch) -> None:
    import accesspath.repair.sandbox as sandbox
    import accesspath.repair.source as source
    from accesspath.explore.pipeline import ExplorationPipeline

    running: list[str] = []
    peak = [0]
    log: list[tuple[str, str]] = []
    rnd = random.Random(3)

    async def repair(pipe: Any, r: dict[str, Any], results: list[dict[str, Any]], by_id: Any) -> dict[str, Any]:
        url = r["workflow"]["start_url"]
        # A repair verified earlier on the same page is visible to this one, as in sequence.
        earlier = [o["workflow"]["id"] for o in results if o is not r and o["workflow"]["start_url"] == url and "repair" in o]
        log.append((r["workflow"]["id"], ",".join(earlier)))
        running.append(r["workflow"]["id"])
        peak[0] = max(peak[0], len(running))
        await asyncio.sleep(rnd.uniform(0.01, 0.06))
        running.remove(r["workflow"]["id"])
        return {"verified": True, "attempts": []}

    async def src(pipe: Any, r: dict[str, Any], *_a: Any) -> dict[str, Any]:
        await asyncio.sleep(rnd.uniform(0.0, 0.03))
        return {"verified": False, "attempts": []}

    monkeypatch.setattr(sandbox, "repair_workflow", repair)
    monkeypatch.setattr(sandbox, "_evidence_prompt", lambda r, f: ("p", []))
    monkeypatch.setattr(source, "source_repair", src)
    monkeypatch.setattr(source, "map_source", lambda url: ("mapped",) if "/local/" in url else None)
    events: list[tuple[str, str]] = []

    async def emit(kind: str, data: dict[str, Any]) -> None:
        events.append((kind, data["workflow_id"]))

    pages = ["/p1", "/p2", "/p1", "/local/p3", "/p4", "/p2"]
    results = [{"workflow": {"id": f"w{i}", "start_url": "http://127.0.0.1:1" + p}, "confirmed": True}
               for i, p in enumerate(pages)]
    pipe = SimpleNamespace(test_workers=lambda: 3, cancel=SimpleNamespace(cancelled=False), result={}, emit=emit,
                           opt=SimpleNamespace(repair_deadline_s=60.0, finish_by=None, source_repair=True))
    await ExplorationPipeline._repairs(pipe, results, results, {})  # type: ignore[arg-type]
    assert 1 < peak[0] <= 3
    assert all(r["repair"]["verified"] for r in results)
    assert [w for k, w in events if k == "repair"] == [f"w{i}" for i in range(6)]
    assert [w for k, w in events if k == "source_repair"] == ["w3"]
    seen = dict(log)
    assert seen["w2"] == "w0" and seen["w5"] == "w1"  # the same page: after the earlier barrier, which it can reuse
    assert "w2" not in seen["w0"]


async def test_a_stalled_repair_stops_the_repairs_after_it(monkeypatch) -> None:
    import accesspath.repair.sandbox as sandbox
    from accesspath.explore.pipeline import ExplorationPipeline

    async def repair(pipe: Any, r: dict[str, Any], *_a: Any) -> dict[str, Any]:
        if r["workflow"]["id"] == "w1":
            await asyncio.Event().wait()  # never returns
        await asyncio.sleep(0.05 if r["workflow"]["id"] == "w0" else 30)
        return {"verified": True}

    monkeypatch.setattr(sandbox, "repair_workflow", repair)

    async def emit(kind: str, data: dict[str, Any]) -> None:
        pass

    results = [{"workflow": {"id": f"w{i}", "start_url": f"http://127.0.0.1:1/p{i}"}, "confirmed": True} for i in range(4)]
    pipe = SimpleNamespace(test_workers=lambda: 3, cancel=SimpleNamespace(cancelled=False), result={}, emit=emit,
                           opt=SimpleNamespace(repair_deadline_s=20.0, finish_by=time.monotonic() + 20.5,
                                               source_repair=False))
    t = time.monotonic()
    await ExplorationPipeline._repairs(pipe, results, results, {})  # type: ignore[arg-type]
    assert time.monotonic() - t < 26
    assert results[0]["repair"] == {"verified": True}
    assert all("repairs stopped" in r["repair"]["skipped"] for r in results[1:]), [r.get("repair") for r in results]
    assert "repairs stopped" in pipe.result["repair_stopped"]
