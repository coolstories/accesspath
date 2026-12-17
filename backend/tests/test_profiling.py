"""The audit profiler (performance plan P-WS1): span recorder, attribution under concurrency, union vs sum, report."""

from __future__ import annotations

import asyncio

import pytest

from accesspath import profiling
from accesspath.llm.client import CostLedger, LLMClient, ResponseCache
from accesspath.llm.mock import MockProvider


def _ops(prof, cat=None):
    return [o for o in prof.ops if cat is None or o[2] == cat]


async def test_nothing_is_recorded_or_patched_without_a_profile() -> None:
    orig = asyncio.sleep
    with profiling.op(profiling.DOM, "x"):
        await asyncio.sleep(0.01)
    with profiling.activity("a"):
        pass
    assert profiling.current() is None and asyncio.sleep is orig and not profiling.installed()
    with profiling.session(enabled=False) as prof:
        assert prof is None and asyncio.sleep is orig


async def test_session_installs_and_restores_instrumentation() -> None:
    from playwright.async_api import Keyboard, Page

    goto, press, sleep = Page.goto, Keyboard.press, asyncio.sleep
    with profiling.session() as prof:
        assert prof is not None and profiling.installed()
        assert Page.goto is not goto and Keyboard.press is not press and asyncio.sleep is not sleep
        with profiling.session() as inner:  # nested sessions share one installation
            assert inner is not None and Page.goto is not goto
        assert Page.goto is not goto  # still installed for the outer one
    assert Page.goto is goto and Keyboard.press is press and asyncio.sleep is sleep and not profiling.installed()


async def test_nested_operations_count_once_and_activities_nest() -> None:
    with profiling.session() as prof:
        with profiling.activity("outer"):
            with profiling.op(profiling.SETTLE, "settle"):
                await asyncio.sleep(0.05)  # inside the settle: part of it, not a second operation
                with profiling.op(profiling.DOM, "read"):
                    pass
            with profiling.activity("inner"):
                await asyncio.sleep(0.03)
    assert [o[3].split(" @ ")[0] for o in prof.ops] == ["settle", "asyncio.sleep 0.03 s"]
    assert prof.ops[1][3].endswith(f"tests/test_profiling.py:test_nested_operations_count_once_and_activities_nest:"
                                   f"{prof.ops[1][3].rsplit(':', 1)[1]}")  # the wait's call site
    assert prof.ops[0][4] == ("outer",) and prof.ops[1][4] == ("outer", "inner")
    rep = prof.report()
    acts = rep["activities"]
    assert acts["outer"]["count"] == 1 and acts["inner"]["count"] == 1
    # the outer activity's breakdown includes what ran inside the inner one
    assert acts["outer"]["ops"][profiling.SETTLE] == pytest.approx(0.08, abs=0.03)
    assert acts["inner"]["ops"] == {profiling.SETTLE: pytest.approx(0.03, abs=0.02)}
    assert rep["categories"][profiling.DOM]["count"] == 0


async def test_concurrent_tasks_attribute_to_their_own_context_and_union_differs_from_sum() -> None:
    async def worker(name: str, d: float) -> None:
        with profiling.activity(name):
            with profiling.op(profiling.NAV, f"load {name}"):
                await asyncio.sleep(d)

    with profiling.session() as prof:
        profiling.phase("parallel")
        await asyncio.gather(worker("a", 0.2), worker("b", 0.2), worker("c", 0.1))
        profiling.phase("serial")
        await worker("d", 0.1)
    by_key = {o[3]: o[4] for o in prof.ops}
    assert by_key == {"load a": ("a",), "load b": ("b",), "load c": ("c",), "load d": ("d",)}
    rep = prof.report()
    nav = rep["categories"][profiling.NAV]
    assert nav["count"] == 4
    assert nav["busy_s"] == pytest.approx(0.6, abs=0.06)   # summed: 0.2 + 0.2 + 0.1 + 0.1
    assert nav["union_s"] == pytest.approx(0.3, abs=0.06)  # wall clock: 0.2 in parallel, then 0.1
    phases = {p["phase"]: p for p in rep["phases"]}
    assert phases["parallel"]["categories"][profiling.NAV]["busy_s"] == pytest.approx(0.5, abs=0.05)
    assert phases["parallel"]["categories"][profiling.NAV]["union_s"] == pytest.approx(0.2, abs=0.05)
    assert phases["serial"]["categories"][profiling.NAV]["count"] == 1
    # shares and "other" add up to the wall time, overall and in every phase
    rc = rep["reconcile"]
    assert rc["share_sum_s"] == pytest.approx(rc["wall_s"], abs=0.01)
    assert rc["phase_wall_sum_s"] == pytest.approx(rc["wall_s"], abs=0.01)
    for p in rep["phases"]:
        assert sum(v["share_s"] for v in p["categories"].values()) == pytest.approx(p["wall_s"], abs=0.01)


async def test_share_splits_overlapping_categories() -> None:
    async def one(cat: str, d: float) -> None:
        with profiling.op(cat, cat):
            await asyncio.sleep(d)

    with profiling.session() as prof:
        await asyncio.gather(one(profiling.NAV, 0.2), one(profiling.DOM, 0.2))
    cats = prof.report()["categories"]
    assert cats[profiling.NAV]["union_s"] == pytest.approx(0.2, abs=0.04)
    assert cats[profiling.NAV]["share_s"] == pytest.approx(0.1, abs=0.03)
    assert cats[profiling.DOM]["share_s"] == pytest.approx(0.1, abs=0.03)


async def test_exceptions_propagate_and_the_span_is_still_recorded() -> None:
    class Fake:
        async def goto(self, url: str) -> None:
            await asyncio.sleep(0)
            raise RuntimeError("boom")

    wrapped = profiling._wrap(Fake.goto, profiling.NAV, "Fake.goto", profiling._detail_fn("Page", "goto"))
    with profiling.session() as prof:
        with pytest.raises(RuntimeError, match="boom"):
            await wrapped(Fake(), "http://x.test/a?run=abc-standard&q=1")
        with pytest.raises(ValueError):
            with profiling.op(profiling.DOM, "bad"):
                raise ValueError("bad")
    assert [(o[2], o[3]) for o in prof.ops] == [(profiling.NAV, "Fake.goto http://x.test/a?q=1"), (profiling.DOM, "bad")]


async def test_timed_decorator_names_activities_from_arguments() -> None:
    @profiling.timed(lambda x, *, tag="": f"job {tag or x}")
    async def job(x: int, *, tag: str = "") -> int:
        await asyncio.sleep(0.01)
        return x * 2

    assert await job(2) == 4  # no profile: plain call
    with profiling.session() as prof:
        assert await job(3) == 6 and await job(4, tag="t") == 8
    assert sorted(k for _s, _e, k in prof.acts) == ["job 3", "job t"]


async def test_llm_calls_split_cached_and_uncached_with_repeat_keys(tmp_path) -> None:
    async def slow_provider_complete(system: str, user: str, **_k):
        await asyncio.sleep(0.02)
        return await base(system, user, **_k)

    provider = MockProvider(lambda s, u: '{"ok": true}')
    base = provider.complete
    provider.complete = slow_provider_complete  # type: ignore[method-assign]
    client = LLMClient(provider, ledger=CostLedger(), cache=ResponseCache(tmp_path / "c.db"))
    with profiling.session() as prof:
        for _ in range(3):
            await client.complete("discover", "sys", "same prompt")
        await client.complete("discover", "sys", "another prompt")
    rep = prof.report()
    cats = rep["categories"]
    assert cats[profiling.AI_CACHED]["count"] == 2
    # two uncached calls, each a cache lookup (miss) plus the provider call
    assert cats[profiling.AI]["count"] == 4 and cats[profiling.AI]["busy_s"] >= 0.04
    same = profiling.prompt_key("discover", "sys", "same prompt")
    reps = {(r["category"], r["action"]): r["count"] for r in rep["top_repeated"]}
    assert reps[(profiling.AI_CACHED, same)] == 2
    assert reps[(profiling.AI, "LLM response cache lookup (miss)")] == 2
    assert (profiling.AI, same) not in reps  # paid for once


async def test_report_and_table_carry_every_category() -> None:
    with profiling.session() as prof:
        profiling.phase("crawl")
        with profiling.activity("crawl probe"):
            for _ in range(2):
                await asyncio.sleep(0.02)  # one call site, twice
    rep = prof.report()
    assert set(rep["categories"]) == set(profiling.CATEGORIES) | {profiling.OTHER}
    assert rep["overhead"]["bookkeeping_per_op_us"] > 0
    assert rep["top_repeated"][0]["action"].startswith("asyncio.sleep 0.02 s @ tests/test_profiling.py:")
    text = profiling.format_profile(rep)
    for needle in ("fixed waits (timeouts/settles/sleeps)", "other (no operation running)", "crawl probe", "per phase",
                   "top 10 repeated fixed waits"):
        assert needle in text, needle


def test_categories_keep_navigation_fixed_and_condition_waits_keyboard_and_dom_apart() -> None:
    c = profiling._category
    assert c("Page", "goto") == c("Page", "reload") == c("Page", "go_back") == c("Page", "wait_for_load_state") == profiling.NAV
    assert c("Page", "wait_for_timeout") == c("Frame", "wait_for_timeout") == profiling.SETTLE
    assert c("Page", "wait_for_selector") == c("Locator", "wait_for") == c("Page", "wait_for_function") == profiling.CONDITION
    assert c("Keyboard", "press") == c("Keyboard", "down") == c("Locator", "press") == profiling.KEYBOARD
    assert c("Mouse", "down") == c("Locator", "click") == c("Locator", "hover") == profiling.POINTER
    assert c("Page", "evaluate") == c("Locator", "count") == c("Locator", "aria_snapshot") == profiling.DOM
    assert c("Page", "screenshot") == profiling.SCREENSHOT and c("Browser", "new_context") == profiling.SETUP
    assert profiling.PACING != profiling.NAV and profiling.PACING in profiling.CATEGORIES


async def test_pacer_waits_are_reported_apart_from_navigation() -> None:
    from accesspath.browser.pacing import HostPacer

    p = HostPacer()
    with profiling.session() as prof:
        await p.wait("http://a.test/x")
        await p.wait("http://a.test/y")  # waits ~1 s for the host's turn
    cats = prof.report()["categories"]
    assert cats[profiling.PACING]["count"] == 2 and cats[profiling.PACING]["busy_s"] >= 0.9
    assert cats[profiling.NAV]["count"] == 0 and cats[profiling.SETTLE]["count"] == 0  # the sleep is part of the wait


async def test_repeated_state_exploration_counts_revisits_by_key() -> None:
    async def probe(key: str, d: float) -> None:
        with profiling.activity("crawl probe"):
            profiling.visit("control re-probed", key)
            t = profiling.now()
            await asyncio.sleep(d)
            profiling.visit("state restore (reload + replay)", "http://x.test/home", t)

    assert profiling.visit("control re-probed", "k") is False and profiling.now() is None  # inactive: nothing
    with profiling.session() as prof:
        profiling.phase("crawl")
        await probe("click a.menu href=/about name='About'", 0.05)   # first: not repeated
        await asyncio.gather(probe("click a.menu href=/about name='About'", 0.05),  # menu link again, other view
                             probe("click a.menu href=/about name='About'", 0.05),
                             probe("click a.foot href=/help name='Help'", 0.05))
    r = prof.report()[profiling.REPEATED]
    probes = r["by_kind"]["control re-probed"]
    assert probes["visits"] == 4 and probes["revisits"] == 2 and probes["keys"] == 1
    assert probes["busy_s"] == pytest.approx(0.1, abs=0.04) and probes["union_s"] == pytest.approx(0.05, abs=0.03)
    restores = r["by_kind"]["state restore (reload + replay)"]
    assert restores["visits"] == 4 and restores["revisits"] == 3
    top = {(x["kind"], x["key"]): x for x in r["top"]}
    assert top[("control re-probed", "click a.menu href=/about name='About'")]["visits"] == 3
    assert ("control re-probed", "click a.foot href=/help name='Help'") not in top
    assert r["union_s"] <= r["busy_s"] and r["phases"][-1]["phase"] == "crawl" and r["phases"][-1]["union_s"] > 0
    assert "repeated state exploration (overlaps above)" in profiling.format_profile(prof.report())
