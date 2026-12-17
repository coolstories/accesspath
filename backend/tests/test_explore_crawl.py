"""Crawler and accessibility graph on the development portals (real browser, no AI)."""

from __future__ import annotations

import httpx
import pytest

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore.crawler import CrawlLimits, Crawler
from accesspath.explore.snapshot import compact_observation, take_snapshot

pytestmark = pytest.mark.browser


async def _crawl(bench_server, path: str, **limits) -> Crawler:
    c = Crawler(get_settings().bench_origin + path, authorized_origins(), "/sites/", CrawlLimits(**limits))
    await c.run()
    return c


async def test_school_portal_graph_marks_keyboard_unreachable_states(bench_server, browser_manager) -> None:
    c = await _crawl(bench_server, "/sites/portal-school/home")
    g = c.graph
    paths = {s.path: s for s in g.states if s.reveal_fp is None}
    for p in ("/sites/portal-school/home", "/sites/portal-school/calendar", "/sites/portal-school/enroll-assisted",
              "/sites/form-datepicker-readonly-enrollment/broken", "/sites/portal-school/transport"):
        assert p in paths, p
    # The mouse-only "More links" toggle: pointer reveals the panel, keyboard never reaches it.
    reveal = next(e for e in g.edges if e.kind == "reveal" and e.label == "More links")
    assert reveal.pointer_ok and reveal.keyboard_reachable is False and reveal.keyboard_ok is False
    assert paths["/sites/portal-school/transport"].keyboard_reached is False
    assert paths["/sites/portal-school/calendar"].keyboard_reached is True
    assert all(e.keyboard_ok for e in g.edges if e.kind == "navigate" and e.source == "S0")
    assert set(g.stats["keyboard_unreachable_states"]) == {s.id for s in g.states if s.keyboard_reached is False}
    # The rich-text trap page is recorded as confining focus during the Tab sweep.
    assert paths["/sites/trap-rich-text-notes/broken"].tab_outcome == "confined"


async def test_crawl_respects_bounds(bench_server, browser_manager) -> None:
    c = await _crawl(bench_server, "/sites/portal-clinic/home", max_states=3, max_depth=1)
    assert len(c.graph.states) <= 3
    assert all(s.depth <= 1 for s in c.graph.states)
    assert c.graph.truncated


async def test_read_only_context_blocks_submissions(bench_server, browser_manager) -> None:
    s = get_settings()
    run = "readonly-check-1"
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, log):
        await page.goto(f"{s.bench_origin}/sites/portal-clinic/request?run={run}")
        await page.fill("#patient", "Test Person")
        await page.select_option("#tod", "Morning")
        await page.click("button[type=submit]")
        await page.wait_for_timeout(400)
        assert any(b.startswith("write:POST") for b in log.blocked)
        assert log.submissions == []
    subs = httpx.get(f"{s.bench_origin}/sites/api/state/{run}").json()["submissions"]
    assert subs == []


async def test_submission_observed_when_not_read_only(bench_server, browser_manager) -> None:
    s = get_settings()
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, log):
        await page.goto(f"{s.bench_origin}/sites/portal-clinic/request?run=submit-check-1")
        await page.fill("#patient", "Test Person")
        await page.select_option("#tod", "Morning")
        await page.click("button[type=submit]")
        await page.wait_for_selector("text=Request sent")
        assert log.submissions and log.submissions[-1]["body"]["fields"] == {"patient": "Test Person", "time_of_day": "Morning"}


async def test_observation_is_compact_and_has_no_script(bench_server, browser_manager) -> None:
    s = get_settings()
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(f"{s.bench_origin}/sites/trap-rich-text-notes/broken")
        snap = await take_snapshot(page)
    obs = compact_observation(snap, "S0")
    assert len(obs) <= 2500
    for needle in ("addEventListener", "Bench.wire", "function", "<script"):
        assert needle not in obs
    assert "Notes for staff" in obs and "Register child" in obs


async def test_editable_combobox_options_are_discovered(bench_server, browser_manager) -> None:
    c = await _crawl(bench_server, "/sites/ok-apg-combobox-course/accessible", max_states=1)
    obs = c.graph.states[0].observation
    assert "suggestions=" in obs and "Introduction to Statistics" in obs


async def test_tab_moving_within_a_multi_part_field_is_not_focus_confinement(bench_server, browser_manager) -> None:
    # A date or time field takes one Tab per part (day, month, year) and stays the same element: the sweep goes on.
    # A real trap (focus cycling between two fields) still stops it.
    c = await _crawl(bench_server, "/sites/t6-tabsweep/home")
    paths = {s.path: s for s in c.graph.states if s.reveal_fp is None}
    assert paths["/sites/t6-tabsweep/call-me"].keyboard_reached is True
    assert paths["/sites/t6-tabsweep/collect"].keyboard_reached is True  # through the time page's link
    done = next(e for e in c.graph.edges if e.label == "Done")
    assert done.keyboard_reachable is False


def _coverage(c: Crawler) -> tuple[list[tuple[str, str | None]], int, bool]:
    return ([(s.path, s.reveal_label) for s in c.graph.states],
            len([e for e in c.graph.edges if e.target]), c.graph.truncated)


async def test_a_probe_made_in_the_callers_task_does_not_cut_the_next_crawl(bench_server, browser_manager) -> None:
    # Regression: scan/fixes.verify probes a control in the exploration's own task. The control it tracked (for
    # relocation) stayed set in that task's context, and the next exploration in the same task reloaded every page
    # without that control as "state not reproduced": a second audit in one process crawled 2 states instead of 8.
    from accesspath.explore import crawler as crawler_mod

    limits = dict(max_states=4, max_depth=1)
    first = await _crawl(bench_server, "/sites/portal-school/home", **limits)
    s0 = first.graph.state("S0")
    more = next(c for c in first.snapshots["S0"].controls if c.label() == "More links")
    await first._probe_once(s0, "click", more)  # as fixes.verify does: awaited here, not in a task of its own
    assert crawler_mod._TRACKED.get() == ()
    second = await _crawl(bench_server, "/sites/portal-school/home", **limits)
    assert _coverage(second) == _coverage(first)
    assert len(first.graph.states) == 4 and "/sites/portal-school/calendar" in {s.path for s in second.graph.states}


async def test_a_crawl_ignores_a_control_its_caller_tracks(bench_server, browser_manager) -> None:
    # A crawl's own state loads test no control: one tracked in the caller's context (a probe elsewhere) must not make
    # pages without it look unreproducible, and the caller's value is left as it was.
    from accesspath.explore import crawler as crawler_mod

    limits = dict(max_states=4, max_depth=1)
    first = await _crawl(bench_server, "/sites/portal-school/home", **limits)
    more = next(c for c in first.snapshots["S0"].controls if c.label() == "More links")
    stale = ((more.fp, (more.tag or "").lower(), (more.name or more.text or "").strip()),)
    token = crawler_mod._TRACKED.set(stale)
    try:
        second = await _crawl(bench_server, "/sites/portal-school/home", **limits)
        assert crawler_mod._TRACKED.get() == stale
    finally:
        crawler_mod._TRACKED.reset(token)
    assert _coverage(second) == _coverage(first)
