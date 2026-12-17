"""Journey map and navigation tasks (Phase 4 addendum): deterministic, evidence-only statuses."""

from __future__ import annotations

import pytest

from accesspath.config import get_settings
from accesspath.explore.graph import AccessibilityGraph, Edge, StateNode
from accesspath.explore.journey import build_journey, navigation_tasks


def S(id, path, kb, reveal=None, parent=None, heading=""):
    return StateNode(id=id, url=f"http://h{path}", path=path, title=heading, reveal_fp=reveal, parent=parent,
                     keyboard_reached=kb, headings=[heading] if heading else [])


def E(id, src, dst, label, kind="navigate", how="click", kb=True):
    return Edge(id=id, source=src, target=dst, kind=kind, how=how, control_fp="#" + id, label=label, role="link",
                keyboard_ok=kb, keyboard_reachable=kb)


def shop() -> AccessibilityGraph:
    # Home -> Search, Categories (keyboard ok); Home -> (hover "Deals" menu) -> Special offers (pointer only);
    # Special offers -> Apply discount page.
    g = AccessibilityGraph(start_url="http://h/home", states=[
        S("S0", "/home", True, heading="Shop"), S("S1", "/search", True, heading="Search"),
        S("S2", "/categories", True, heading="Categories"), S("S3", "/home", True, reveal="#deals", parent="S0"),
        S("S4", "/offers", False, heading="Special offers"), S("S5", "/discount", False, heading="Apply discount")],
        edges=[E("E1", "S0", "S1", "Search"), E("E2", "S0", "S2", "Categories"),
               E("E3", "S0", "S3", "Deals", kind="reveal", how="hover", kb=False),
               E("E4", "S3", "S4", "Special offers", kb=False), E("E5", "S4", "S5", "Apply discount")])
    g.finalize()
    return g


def R(wid, state, verdict, confirmed=False, kind="task", path=None, std=True, name="t"):
    return {"workflow": {"id": wid, "name": name, "state": state, "kind": kind, "completion_path": path,
                         "start_url": "http://h/x", "steps": []},
            "verdict": verdict, "confirmed": confirmed, "standard_completed": std, "attempts": [{"run_id": wid + "-r"}],
            "verdict_reason": verdict, "findings": [{"title": "f"}] if confirmed else []}


def test_navigation_tasks_are_built_only_for_the_frontier_from_the_crawl_route() -> None:
    nav = navigation_tasks(shop(), "x")
    assert len(nav) == 1  # /discount is behind /offers: inferred, not tested
    wf = nav[0]
    assert wf.kind == "navigation" and wf.completion_path == "/offers" and wf.state == "S0"
    assert [(s.action, s.target) for s in wf.steps] == [("hover", "Deals"), ("activate", "Special offers")]
    cond = wf.to_task("/").completion
    assert cond.submission is None and cond.url_pattern and "offers" in cond.url_pattern


def test_journey_statuses_come_only_from_confirmed_evidence() -> None:
    g = shop()
    results = [R("search", "S1", "no_barrier", name="Search products"),
               R("nav", "S0", "barrier_confirmed", confirmed=True, kind="navigation", path="/offers"),
               R("disc", "S5", "no_barrier", name="Apply a code"),
               R("broke", "S2", "inconclusive", std=False, name="Discounted cart")]
    j = build_journey(g, results, {"broke": {"completed": False, "reason": "gave up: nothing happens"}})
    st = {n["name"]: n["status"] for n in j["nodes"]}
    assert st["Home page"] == "works" and st["Search"] == "works" and st["Categories"] == "works"
    assert st["Special offers"] == "blocked"
    assert st["Apply discount"] == "blocked_upstream"
    assert st["Apply a code"] == "blocked_upstream"  # passed for both agents, but keyboard users cannot reach its page
    assert st["Search products"] == "works"
    assert st["Discounted cart"] == "broken"
    # Without a confirmed navigation task the crawl's observation is not a finding.
    j2 = build_journey(g, [R("nav", "S0", "inconclusive", kind="navigation", path="/offers")])
    st2 = {n["name"]: n["status"] for n in j2["nodes"]}
    assert st2["Special offers"] == "unknown" and st2["Apply discount"] == "unknown"
    j3 = build_journey(g, [R("nav", "S0", "no_barrier", kind="navigation", path="/offers")])
    assert {n["name"]: n["status"] for n in j3["nodes"]}["Special offers"] == "works"
    # Tree: Special offers hangs under Home (its route starts there), Apply discount under Special offers.
    parents = {n["name"]: n["parent"] for n in j["nodes"]}
    assert parents["Special offers"] == "S0" and parents["Apply discount"] == "S4"


@pytest.mark.browser
async def test_hover_only_link_becomes_a_confirmed_navigation_barrier(bench_server, browser_manager) -> None:
    from accesspath.browser.session import authorized_origins
    from accesspath.explore.crawler import Crawler, CrawlLimits
    from accesspath.orchestrator import new_run_id, run_differential

    base = get_settings().bench_origin
    crawler = Crawler(base + "/sites/t4-fixtures/nav-home", authorized_origins(), "/sites/", CrawlLimits(time_budget_s=60))
    g = await crawler.run()
    nav = navigation_tasks(g, "t")
    assert [w.completion_path for w in nav] == ["/sites/t4-fixtures/nav-offers"] and nav[0].name == "Reach 'Test fixture: special offers'", [(s.path, s.keyboard_reached) for s in g.states]
    rep = await run_differential(nav[0].to_task("/sites/"), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


@pytest.mark.browser
async def test_menu_that_opens_on_focus_yields_no_navigation_task(bench_server, browser_manager) -> None:
    from accesspath.browser.session import authorized_origins
    from accesspath.explore.crawler import Crawler, CrawlLimits

    crawler = Crawler(get_settings().bench_origin + "/sites/t4-fixtures/nav-home-ok", authorized_origins(), "/sites/",
                      CrawlLimits(time_budget_s=60))
    g = await crawler.run()
    nav = navigation_tasks(g, "t")
    if nav:  # the crawl's quick probe missed it: the navigation task must clear it
        from accesspath.orchestrator import new_run_id, run_differential

        rep = await run_differential(nav[0].to_task("/sites/"), run_id=new_run_id(), screenshots="none", execution_mode="ai")
        assert rep.verdict == "no_barrier", rep.verdict_reason
    else:
        j = build_journey(g, [])
        assert {n["path"]: n["status"] for n in j["nodes"]}.get("/sites/t4-fixtures/nav-offers-ok") == "works"


@pytest.mark.browser
@pytest.mark.parametrize("page,trigger,steps,spec", [
    # CSS-only hover menu: the :hover rule is mirrored as :focus-within.
    ("nav-home", "Deals", [("hover", "Deals ▾"), ("activate", "Special offers")],
     {"transform": "open_on_focus", "selector": "span.menu", "params": {}}),
    # Script hover tip whose trigger is the container's own text "i" (its first child element is the hidden popup).
    ("nav-tip", "i", [("hover", "i"), ("activate", "Book a tour")],
     {"transform": "open_on_focus", "selector": "#tip", "params": {"trigger_selector": "#tip"}}),
])
async def test_open_on_focus_repairs_hover_only_navigation(bench_server, browser_manager, page, trigger, steps, spec) -> None:
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential
    from accesspath.repair.transforms import overlay_script

    task = TaskDefinition(id="navfix", title="t", objective="t", start_url=get_settings().bench_origin + f"/sites/t4-fixtures/{page}",
                          steps=[TaskStep(action=a, target=t) for a, t in steps], allowed_path_prefix="/sites/",
                          completion=CompletionCondition(url_pattern="/sites/t4-fixtures/nav-offers"), planner="ai", max_duration_s=60)
    before = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert before.verdict == "barrier_confirmed", before.verdict_reason
    after = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script([spec])])
    assert after.verdict == "no_barrier", after.verdict_reason


@pytest.mark.browser
async def test_journey_map_of_a_multi_level_site_with_alternative_routes_cycles_and_nested_dialogs(bench_server, browser_manager) -> None:
    """Home -> Categories | Search -> Product -> Cart -> Checkout (-> Home: a cycle). A hover-only Deals menu leads to
    Special offers, the only way to Apply discount and Product filters. Gift cards: in the hover menu AND in a footer
    link (two routes, one keyboard). Delivery information: only inside a dialog opened from another dialog."""
    from accesspath.explore.pipeline import ExploreOptions, run_exploration
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider

    client = LLMClient(MockProvider(lambda system, user: '{"workflows": []}' if system.startswith("You analyse one state") else "{}"),
                       ledger=CostLedger())
    res = await run_exploration("20261206-000000-5b0b0a", get_settings().bench_origin + "/sites/t4-fixtures/shop-home", client,
                                ExploreOptions(screenshots="none"))
    j = res["journey"]
    pages = {n["path"].rsplit("/", 1)[-1]: n for n in j["nodes"] if n["kind"] == "page"}
    status = {k: n["status"] for k, n in pages.items()}
    for p in ("shop-home", "shop-search", "shop-categories", "shop-product", "shop-cart", "shop-checkout", "shop-gifts", "shop-delivery"):
        assert status.get(p) == "works", (p, status)
    assert status["shop-offers"] == "blocked"
    assert status["shop-discount"] == status["shop-filters"] == "blocked_upstream"
    assert "every known route" in pages["shop-discount"]["reason"] and "Special offers" in pages["shop-discount"]["reason"]
    # Blocked on one route only: works, and says which route needs a mouse.
    gifts = pages["shop-gifts"]
    assert {r["keyboard"] for r in gifts["routes"]} == {True, False} and "need a mouse" in gifts["reason"]
    # Two routes into the product page, both by keyboard.
    assert len(pages["shop-product"]["routes"]) >= 2 and all(r["keyboard"] for r in pages["shop-product"]["routes"])
    # Several levels: Checkout sits four levels below Home in the tree.
    by_id = {n["id"]: n for n in j["nodes"]}
    depth, n = 0, pages["shop-checkout"]
    while n["parent"]:
        n, depth = by_id[n["parent"]], depth + 1
    assert n["path"].endswith("shop-home") and depth == 4
    # The cycle back to Home adds no edge into the start page, and every edge joins two known nodes.
    home = pages["shop-home"]["id"]
    assert not any(e["target"] == home for e in j["edges"])
    assert all(e["source"] in by_id and e["target"] in by_id for e in j["edges"])
    # The mouse-only routes are marked on the map's edges.
    assert any(e["keyboard"] is False for e in j["edges"])
