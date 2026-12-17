"""The profiler on a real local exploration (bench site, mock model, no paid calls): categories present, the profile
reconciles with the phase wall time, and the verdicts are the same with profiling off and on."""

from __future__ import annotations

import asyncio

import pytest

from accesspath import profiling
from accesspath.config import get_settings
from accesspath.explore.pipeline import ExploreOptions, run_exploration
from accesspath.llm.client import CostLedger, LLMClient
from accesspath.llm.mock import MockProvider

pytestmark = pytest.mark.browser


def _verdicts(res: dict) -> list[tuple[str, str, bool]]:
    return sorted((w["workflow"]["id"], w["verdict"], bool(w["confirmed"])) for w in res["workflows"])


async def _explore(eid: str, profile: bool) -> dict:
    client = LLMClient(MockProvider(lambda s, u: "{}"), ledger=CostLedger())
    return await run_exploration(eid, get_settings().bench_origin + "/sites/portal-school/home", client,
                                 ExploreOptions(screenshots="none", quick=True, profile=profile))


async def test_quick_explore_profile_reconciles_and_changes_no_verdict(bench_server, browser_manager) -> None:
    sleep = asyncio.sleep
    on = await _explore("20261214-000000-prof01", profile=True)
    assert asyncio.sleep is sleep and not profiling.installed()  # restored after the run
    off = await _explore("20261214-000000-prof02", profile=False)
    assert "profile" not in off
    # Same verdicts. (States and edges are compared across separate processes in the P-WS1 report: a second
    # exploration of this site in one process crawls fewer states with or without the profiler, a pre-existing effect.)
    assert _verdicts(on) == _verdicts(off) and on["summary"]["barriers_confirmed"] == off["summary"]["barriers_confirmed"]

    p = on["profile"]
    cats = p["categories"]
    for cat in (profiling.NAV, profiling.DOM, profiling.KEYBOARD, profiling.POINTER, profiling.SETTLE, profiling.SETUP):
        assert cats[cat]["count"] > 0 and cats[cat]["busy_s"] > 0, cat
        assert cats[cat]["union_s"] <= cats[cat]["busy_s"] + 1e-6, cat
    # the profile covers the run, and its phases and shares add up to the wall time (within 5 %)
    wall = p["wall_s"]
    assert wall == pytest.approx(on["duration_s"], rel=0.05)
    assert p["reconcile"]["phase_wall_sum_s"] == pytest.approx(wall, rel=0.05)
    assert p["reconcile"]["share_sum_s"] == pytest.approx(wall, rel=0.05)
    names = [ph["phase"] for ph in p["phases"]]
    assert names[:2] == ["crawl", "graph verdicts"] or names[:3] == ["start", "crawl", "graph verdicts"], names
    crawl = next(ph for ph in p["phases"] if ph["phase"] == "crawl")
    assert crawl["wall_s"] == pytest.approx(on["graph"]["stats"]["crawl_s"], rel=0.05, abs=0.5)
    assert sum(v["share_s"] for v in crawl["categories"].values()) == pytest.approx(crawl["wall_s"], rel=0.05)
    # activities: the crawl's probes and Tab work, and the graph verdicts' re-tests
    for kind in ("crawl probe", "crawl state snapshot", "crawl Tab sweep", "graph verdicts (kfg re-tests)"):
        assert p["activities"].get(kind, {}).get("count", 0) > 0, (kind, sorted(p["activities"]))
    # repeated state exploration: every probe restores its state by reloading the page
    rse = p[profiling.REPEATED]
    assert rse["by_kind"]["state restore (reload + replay)"]["revisits"] > 0 and 0 < rse["union_s"] <= wall
    assert p["top_repeated_by_family"]["url_loads"] and p["top_repeated_by_family"]["evaluate_scripts"]
    assert p["top_repeated"] and p["overhead"]["estimated_pct"] < 2.0
    assert "navigation + page load" in profiling.format_profile(p)
