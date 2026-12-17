"""Workstream E2 on a real crawl (real browser, no AI): every keyboard verdict says what it rests on, and the new
reach statistics partition the states without changing the existing ones."""

from __future__ import annotations

import pytest

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore.coverage import function_status
from accesspath.explore.crawler import CrawlLimits, Crawler

pytestmark = pytest.mark.browser


async def test_school_portal_edges_carry_keyboard_evidence(bench_server, browser_manager) -> None:
    c = Crawler(get_settings().bench_origin + "/sites/portal-school/home", authorized_origins(), "/sites/", CrawlLimits())
    await c.run()
    g = c.graph
    for e in g.edges:
        if e.keyboard_ok is None:
            assert e.kb_evidence is None, e
        elif "(not probed)" in e.note:
            # A native link in the Tab order: Enter was never pressed.
            assert e.keyboard_ok is True and e.kb_evidence in ("tab_order", "inferred"), e
        else:
            assert e.kb_evidence in ("activated", "inferred"), e
    assert any(e.kb_evidence == "tab_order" for e in g.edges)
    # The mouse-only "More links" toggle: keys were pressed and failed (an observed verdict).
    reveal = next(e for e in g.edges if e.kind == "reveal" and e.label == "More links")
    assert reveal.keyboard_ok is False and reveal.kb_evidence == "activated"
    st = g.stats
    rc = st["kb_reach_counts"]
    assert sum(rc.values()) == st["states"]
    assert rc["activated"] + rc["tab_order"] + rc["inferred"] == st["keyboard_reachable_states"]
    assert rc["unreachable"] == len(st["keyboard_unreachable_states"])
    pages = [s for s in g.states if s.reveal_fp is None]
    assert st["pages_reached_by_activation"] + st["pages_reached_by_tab_order_only"] == \
        len([s for s in pages if s.keyboard_reached])
    transport = next(s for s in pages if s.path == "/sites/portal-school/transport")
    assert transport.kb_reach == "unreachable"
    # With no verdicts, a reachable page is usable and the unreachable one stays unreachable; a confirmed barrier on
    # the start page makes it has_barriers.
    start = g.states[0].id
    fs = function_status(g, [{"workflow": {"id": "w", "name": "w", "state": start, "steps": []},
                              "verdict": "barrier_confirmed", "confirmed": True}])
    assert fs["states"][start]["function_status"] == "has_barriers"
    assert fs["states"][transport.id]["function_status"] == "unreachable"
