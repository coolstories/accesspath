"""Phase 3: multimodal candidates, dynamic exploration, interaction capabilities, coverage, source repair,
API protection. Browser tests run on the development portals (dev2 = former Phase 2 held-out, dev3)."""

from __future__ import annotations

import httpx
import pytest

from accesspath.bench.explore_harness import ABLATIONS, ablation_options
from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, PolicyViolation
from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore.coverage import assess, workflow_status
from accesspath.explore.crawler import CrawlLimits, Crawler
from accesspath.explore.discover import validate_workflow
from accesspath.explore.graph import StateNode
from accesspath.explore.snapshot import SnapControl, compact_observation, take_snapshot
from accesspath.models import ElementDescriptor, MouseMove
from accesspath.repair.source import SourceEditError, map_source, validate_edits

# ------------------------------------------------------------------ pure units


def test_keyboard_policy_rejects_mouse_move() -> None:
    with pytest.raises(PolicyViolation):
        KEYBOARD_ONLY_POLICY.check(MouseMove(x=10, y=10))


def test_choose_on_custom_set_becomes_activate_option() -> None:
    tiles = [SnapControl(fp=f"#t{i}", tag="div", role="", text=f"Zone {i}", pointer_only=True, group_context="Fare zone | Buy a pass")
             for i in (1, 2)]
    ctrls = [SnapControl(fp="#n", tag="input", role="textbox", name="Name"), *tiles,
             SnapControl(fp="#go", tag="button", role="button", name="Buy pass", submit=True)]
    perceivable = [ElementDescriptor.model_validate(c.model_dump()) for c in ctrls]
    state = StateNode(id="S1", url="http://127.0.0.1:1/sites/x/y", path="/sites/x/y")
    wf, why = validate_workflow({"name": "Buy", "goal": "Buy a pass", "steps": [
        {"action": "fill", "target": "Name", "value": "Jo"},
        {"action": "choose", "target": "Fare zone", "value": "Zone 2"},
        {"action": "activate", "target": "Buy pass"}]}, state, perceivable, "w-1")
    assert wf is not None, why
    assert (wf.steps[1].action, wf.steps[1].target) == ("activate", "Zone 2")


def test_source_edit_validation() -> None:
    ok = validate_edits({"edits": [{"op": "retag", "selector": "#confirm", "to": "button"},
                                   {"op": "set_attribute", "selector": "ul.slots > li", "name": "tabindex", "value": "0"},
                                   {"op": "hover_on_focus", "container": ".menu", "trigger": ".menu > span"}]})
    assert [e["op"] for e in ok] == ["retag", "set_attribute", "hover_on_focus"]
    for bad in ({"edits": [{"op": "set_attribute", "selector": "#a", "name": "onclick", "value": "x()"}]},
                {"edits": [{"op": "retag", "selector": "#a", "to": "script"}]},
                {"edits": [{"op": "set_attribute", "selector": "#a", "name": "title", "value": "<img src=x>"}]},
                {"edits": [{"op": "eval", "selector": "#a"}]},
                {"edits": [{"op": "retag", "selector": "</script><script>alert(1)", "to": "button"}]},
                {"edits": []}):
        with pytest.raises(SourceEditError):
            validate_edits(bad)


def test_source_mapping_is_confined_to_source_roots() -> None:
    o = get_settings().bench_origin
    assert map_source(o + "/sites/portal-utility/pay") is not None
    assert map_source(o + "/sites/../../backend/pyproject") is None
    assert map_source(o + "/sites/%2e%2e/%2e%2e/README") is None
    assert map_source("http://127.0.0.1:1/sites/portal-utility/pay") is None  # other origin: no source access


def test_coverage_separates_confirmed_from_unknown() -> None:
    graph = {"states": [{"id": "S0", "path": "/a", "forms": 0}, {"id": "S1", "path": "/b", "forms": 1},
                        {"id": "S2", "path": "/c", "forms": 1}, {"id": "S3", "path": "/a", "reveal_fp": "#m", "reveal_label": "Menu"}],
             "edges": [{"source": "S0", "target": "S3", "kind": "reveal", "how": "hover", "label": "Menu", "keyboard_ok": False,
                        "note": "never focused"}],
             "unexplored": [{"reason": "state budget or depth limit reached"}],
             "stats": {"keyboard_unreachable_states": ["S3"], "coverage": {"candidates": 4, "probed": 2, "probed_ratio": 0.5}}}
    results = [{"workflow": {"id": "w1", "name": "B", "state": "S1"}, "verdict": "barrier_confirmed", "confirmed": True,
                "attempts": [{"kind": "initial"}, {"kind": "repeat"}]}]
    c = assess(graph, results)
    assert c["workflow_status_counts"] == {"confirmed_barrier": 1}
    assert [u["state"] for u in c["untested_task_states"]] == ["S2"]
    assert c["keyboard_unreachable"][0]["state"] == "S3" and c["crawl"] == "partial"
    assert workflow_status({"verdict": "inconclusive", "attempts": []})[0] == "inconclusive"
    assert workflow_status({"verdict": "barrier_confirmed", "attempts": [{"kind": "repeat"}]})[0] == "inconclusive"


def test_ablation_ladder_is_cumulative() -> None:
    order = ["semantic", "events", "dynamic", "multimodal", "full-no-operator", "full"]
    # `full-phase4` (Phase 5) is Phase 4's fixed ceilings on today's engine, a comparison point outside the ladder.
    assert [a for a in ABLATIONS if a != "full-phase4"] == order
    for a, b in zip(order, order[1:]):
        on_a = {k for k, v in ABLATIONS[a].items() if v}
        on_b = {k for k, v in ABLATIONS[b].items() if v}
        assert on_a < on_b, (a, b)
    assert ablation_options("semantic").pointer_evidence is False
    with pytest.raises(ValueError):
        ablation_options("magic")


# ------------------------------------------------------------------ browser


@pytest.mark.browser
async def test_delegated_items_are_candidates_and_container_is_not(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/portal-market/delivery", wait_until="load")
        snap = await take_snapshot(page)
    items = [c for c in snap.controls if c.tag == "li"]
    assert len(items) == 6 and all(c.pointer_only for c in items)
    assert all("Available slots" in c.group_context for c in items)
    assert not any(c.tag == "ul" for c in snap.controls)


@pytest.mark.browser
async def test_accessible_negative_controls_are_not_pointer_only(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        for path in ("/sites/portal-market/loyalty", "/sites/portal-market/catering", "/sites/portal-housing/parking"):
            await page.goto(get_settings().bench_origin + path, wait_until="load")
            snap = await take_snapshot(page)
            assert not [c.fp for c in snap.controls if c.pointer_only], path


@pytest.mark.browser
async def test_image_tiles_get_visual_labels_from_alt(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/portal-housing/repair", wait_until="load")
        snap = await take_snapshot(page)
    spans = [c for c in snap.controls if c.tag == "span" and c.pointer_only]
    assert {c.label() for c in spans} == {"Plumbing", "Electrical", "Heating"}


@pytest.mark.browser
async def test_custom_dropdown_options_are_revealed_in_parent_observation(bench_server, browser_manager) -> None:
    c = Crawler(get_settings().bench_origin + "/sites/portal-market/pickup", authorized_origins(), "/sites/",
                CrawlLimits(max_states=4, max_depth=0))
    g = await c.run()
    s0 = g.state("S0")
    assert 'REVEALED after activating "Select a store"' in s0.observation
    names = {x.label() for x in c.perceivable("S0")}
    assert {"Elm Street", "Harbour Road", "Station Square"} <= names
    reveal = next(e for e in g.edges if e.kind == "reveal" and e.label == "Select a store")
    assert reveal.keyboard_ok is False


@pytest.mark.browser
async def test_hover_menu_page_is_keyboard_unreachable(bench_server, browser_manager) -> None:
    c = Crawler(get_settings().bench_origin + "/sites/portal-market/home", authorized_origins(), "/sites/",
                CrawlLimits(max_states=12, max_depth=1))
    g = await c.run()
    hover = next(e for e in g.edges if e.how == "hover" and e.label.startswith("Account"))
    assert hover.kind == "reveal" and hover.keyboard_ok is False
    prefs = [s for s in g.states if s.path == "/sites/portal-market/preferences"]
    nav = [e for e in g.edges if e.label == "Preferences"]
    assert nav and all(e.keyboard_ok is False for e in nav)
    assert all(s.keyboard_reached is False for s in prefs)
    # The accessible disclosure on the same page is a negative control.
    more = next(e for e in g.edges if e.label == "More services")
    assert more.keyboard_ok is True


@pytest.mark.browser
async def test_semantic_only_ablation_drops_pointer_candidates(bench_server, browser_manager) -> None:
    c = Crawler(get_settings().bench_origin + "/sites/portal-housing/repair", authorized_origins(), "/sites/",
                CrawlLimits(max_states=1, max_depth=0, pointer_evidence=False))
    await c.run()
    assert not [x for x in c.snapshots["S0"].controls if x.pointer_only or x.candidate_kind]
    assert "pointer-only" not in compact_observation(c.snapshots["S0"], "S0")


@pytest.mark.browser
async def test_source_patch_verified_on_temporary_copy(bench_server, browser_manager) -> None:
    """A source edit is verified by serving a patched COPY and re-running both agents; the original stays blocked."""
    import shutil
    import tempfile
    from pathlib import Path

    from accesspath.bench.server import BenchServer
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential
    from accesspath.repair.source import _free_port, apply_edits

    o = get_settings().bench_origin
    root, file, _o, _p = map_source(o + "/sites/portal-utility/pay")
    before = file.read_text()
    original, patched, log = await apply_edits(before, validate_edits({"edits": [{"op": "retag", "selector": "#confirm", "to": "button"}]}))
    assert log[0]["matched"] == 1 and '<button id="confirm"' in patched and file.read_text() == before

    steps = [TaskStep(action="fill", target="Account number", value="TEST-1"), TaskStep(action="fill", target="Amount (USD)", value="25"),
             TaskStep(action="activate", target="Review payment"), TaskStep(action="activate", target="Confirm payment")]

    def task(url: str) -> TaskDefinition:
        return TaskDefinition(id="src-test", title="Pay", objective="Pay", start_url=url, steps=steps, allowed_path_prefix="/sites/",
                              completion=CompletionCondition(submission=True), planner="ai")

    tmp = Path(tempfile.mkdtemp())
    try:
        shutil.copytree(root, tmp / "root")
        (tmp / "root" / file.relative_to(root.resolve())).write_text(patched)
        port = _free_port()
        server = BenchServer("127.0.0.1", port, sites_dir=tmp / "root").start()
        try:
            fixed = await run_differential(task(f"http://127.0.0.1:{port}/sites/portal-utility/pay"), run_id=new_run_id(),
                                           screenshots="none", execution_mode="ai")
        finally:
            server.stop()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    broken = await run_differential(task(o + "/sites/portal-utility/pay"), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert broken.verdict == "barrier_confirmed", broken.verdict_reason


# ------------------------------------------------------------------ API protection


@pytest.mark.browser
async def test_api_requires_token_and_known_host() -> None:
    from accesspath.api.app import create_app

    app = create_app()
    t = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=t, base_url="http://testserver") as c:
        assert (await c.get("/api/health")).status_code == 200
        assert (await c.get("/api/runs")).status_code == 401
        assert (await c.get("/api/runs", headers={"X-AccessPath-Token": "wrong"})).status_code == 401
        assert (await c.get("/api/runs", headers={"X-AccessPath-Token": app.state.api_token})).status_code == 200
        assert (await c.get("/api/runs", headers={"Authorization": f"Bearer {app.state.api_token}"})).status_code == 200
    async with httpx.AsyncClient(transport=t, base_url="http://evil.example") as c:
        assert (await c.get("/api/health")).status_code == 421


@pytest.mark.browser
async def test_crawl_deny_list_blocks_destructive_navigation(bench_server, browser_manager) -> None:
    o = get_settings().bench_origin
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, log):
        with pytest.raises(Exception):
            await page.goto(o + "/sites/portal-utility/logout", wait_until="load", timeout=5000)
        with pytest.raises(Exception):
            await page.goto(o + "/sites/x/delete-account?id=1", wait_until="load", timeout=5000)
    assert sum(1 for x in log.blocked if x.startswith("deny:")) == 2


def test_radio_targets_are_chosen_by_their_own_label() -> None:
    from accesspath.explore.discover import normalize_action
    from accesspath.models import TaskStep

    radio = ElementDescriptor(fp="#r", tag="input", role="radio", type="radio", name="Saturday morning", group_label="Session")
    for action in ("activate", "choose", "check"):
        st = normalize_action(TaskStep(action=action, target="Saturday morning"), radio)
        assert (st.action, st.value) == ("choose", "Saturday morning"), action
    st = normalize_action(TaskStep(action="choose", target="Session", value="Sunday"), radio)
    assert (st.action, st.value) == ("choose", "Sunday")  # target names the group: the value says which option
    st = normalize_action(TaskStep(action="choose", target="Saturday morning", value="Saturday"), radio)
    assert st.value == "Saturday morning"  # target names the option itself: its full label wins


@pytest.mark.browser
async def test_source_edits_resolve_positional_selectors_before_editing(browser_manager) -> None:
    from accesspath.config import BENCHMARK_DIR
    from accesspath.repair.source import apply_edits

    html = (BENCHMARK_DIR / "sites" / "portal-housing" / "repair.html").read_text()
    edits = validate_edits({"edits": [{"op": "retag", "selector": f"#rp > div.types > span.type:nth-of-type({i})", "to": "button"}
                                      for i in (1, 2, 3)]})
    _orig, patched, log = await apply_edits(html, edits)
    assert [x["matched"] for x in log] == [1, 1, 1]
    assert patched.count('<button class="type"') == 3
    # Behavioural templates may target elements that scripts create (verified by the retest, not statically).
    _o, p2, _l = await apply_edits(html, validate_edits({"edits": [{"op": "add_key_activation", "selector": "li.generated", "role": "option"}]}))
    assert 'data-accesspath-repair="key-activation"' in p2
    with pytest.raises(SourceEditError):
        await apply_edits(html, validate_edits({"edits": [{"op": "retag", "selector": "li.generated", "to": "button"}]}))


@pytest.mark.browser
async def test_overlay_activation_reaches_svg_and_mousedown_widgets(bench_server, browser_manager) -> None:
    from accesspath.repair.transforms import overlay_script, validate_spec

    ov = overlay_script([validate_spec({"transform": "make_button", "selector": ".dd-trigger"}),
                         validate_spec({"transform": "make_button", "selector": "#cs circle.site"})])
    o = get_settings().bench_origin
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True, init_scripts=[ov]) as (_c, page, _l):
        await page.goto(o + "/sites/portal-market/pickup", wait_until="load")
        await page.focus(".dd-trigger")
        await page.keyboard.press("Enter")
        assert await page.is_visible(".dd-list")  # the page listens to mousedown only
        await page.goto(o + "/sites/portal-parks/campsite", wait_until="load")
        await page.focus("#cs circle.site")
        await page.keyboard.press("Enter")
        assert await page.text_content("#site-out") not in ("", "none")  # SVG elements have no .click()


def test_choosing_an_option_item_activates_it() -> None:
    from accesspath.explore.discover import normalize_action
    from accesspath.models import TaskStep

    opt = ElementDescriptor(fp="#o4", tag="li", role="option", name="Line 4", group_label="Lines")
    st = normalize_action(TaskStep(action="choose", target="Line 4"), opt)
    assert (st.action, st.value) == ("activate", None)
    st = normalize_action(TaskStep(action="choose", target="Lines", value="Line 4"), opt)
    assert st.action == "choose" and st.value == "Line 4"  # target names the list: unchanged


# ------------------------------------------------------------------ shadow DOM, iframes, composite widgets (dev3 gym)


async def _diff(path: str, steps: list[tuple[str, str, str | None]], init_scripts: list[str] | None = None):
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    task = TaskDefinition(id="p3", title="t", objective="t", start_url=get_settings().bench_origin + path,
                          steps=[TaskStep(action=a, target=t, value=v) for a, t, v in steps], allowed_path_prefix="/sites/",
                          completion=CompletionCondition(submission=True), planner="ai", max_duration_s=90)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai", init_scripts=init_scripts)


@pytest.mark.browser
async def test_shadow_dom_controls_are_perceived_and_resolvable(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/portal-gym/book", wait_until="load")
        snap = await take_snapshot(page)
        items = [c for c in snap.controls if " >>> " in c.fp]
        assert {c.label() for c in items} == {"Spin 7:00", "Yoga 12:30", "Circuits 18:00", "Aqua 19:30"}
        assert all(c.pointer_only and "Class" in c.group_context for c in items)
        from accesspath.browser.scripts import wrap
        names = await page.evaluate(wrap("return arg.map((f) => { const e = __AP.byFp(f); return e ? e.textContent : null; });"),
                                    [c.fp for c in items])
        assert sorted(names) == sorted(c.label() for c in items)


@pytest.mark.browser
async def test_shadow_dom_barrier_and_accessible_shadow_negative_control(bench_server, browser_manager) -> None:
    bad = await _diff("/sites/portal-gym/book", [("fill", "Member name", "Jo"), ("activate", "Yoga 12:30", None), ("activate", "Book class", None)])
    good = await _diff("/sites/portal-gym/locker", [("fill", "Member name", "Jo"), ("activate", "Medium", None), ("fill", "Until", "18:00"),
                                                    ("activate", "Rent locker", None)])
    assert bad.verdict == "barrier_confirmed", bad.verdict_reason
    assert good.verdict == "no_barrier", good.verdict_reason


@pytest.mark.browser
async def test_roving_tabs_and_same_origin_iframe_are_not_barriers(bench_server, browser_manager) -> None:
    tabs = await _diff("/sites/portal-gym/membership", [("fill", "Full name", "Jo Test"), ("fill", "Email", "jo@example.test"),
                                                        ("activate", "Plan", None), ("select", "Plan", "Anytime"),
                                                        ("activate", "Send application", None)])
    frame = await _diff("/sites/portal-gym/guest", [("fill", "Guest name", "Jo"), ("select", "Visit day", "Sunday"),
                                                    ("activate", "Request guest pass", None)])
    assert tabs.verdict == "no_barrier", tabs.verdict_reason
    assert frame.verdict == "no_barrier", frame.verdict_reason


@pytest.mark.browser
async def test_native_radios_are_not_false_barriers(bench_server, browser_manager) -> None:
    r = await _diff("/sites/portal-transit/lost", [("choose", "Phone", "Phone"), ("select", "Line", "Line 9"), ("fill", "Description", "Phone"),
                                                   ("fill", "Contact email", "s@example.test"), ("activate", "Send report", None)])
    assert r.verdict == "no_barrier", r.verdict_reason


@pytest.mark.browser
async def test_drag_only_is_a_barrier_and_accessible_drag_and_drop_is_not(bench_server, browser_manager) -> None:
    bad = await _diff("/sites/portal-gym/session", [("fill", "Member name", "Jo"), ("drag", "Rowing", "My session"), ("activate", "Save session", None)])
    good = await _diff("/sites/portal-gym/trainer", [("fill", "Member name", "Jo"), ("drag", "Core work", "Trainer plan (drop here)"),
                                                     ("activate", "Send plan", None)])
    assert bad.verdict == "barrier_confirmed", bad.verdict_reason
    assert good.verdict == "no_barrier", good.verdict_reason


def test_plan_validation_prefers_the_control_that_takes_the_action() -> None:
    from accesspath.explore.discover import validate_workflow
    from accesspath.explore.graph import StateNode

    tab = ElementDescriptor(fp="#t2", tag="button", role="tab", name="Plan", visible=True)
    sel = ElementDescriptor(fp="#plan", tag="select", role="combobox", name="Plan", visible=True)
    go = ElementDescriptor(fp="#go", tag="button", role="button", name="Send", visible=True)
    st = StateNode(id="S0", url="http://127.0.0.1/x", path="/x", observation="")
    wf, why = validate_workflow({"name": "n", "steps": [{"action": "activate", "target": "Plan"},
                                                        {"action": "select", "target": "Plan", "value": "Anytime"},
                                                        {"action": "activate", "target": "Send"}]}, st, [tab, sel, go], "w")
    assert wf is not None, why
    assert [(s.action, s.value) for s in wf.steps] == [("activate", None), ("select", "Anytime"), ("activate", None)]


@pytest.mark.browser
async def test_drag_affordance_is_observed(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/portal-gym/session", wait_until="load")
        snap = await take_snapshot(page)
        obs = compact_observation(snap, "S0")
        assert 'div "Rowing" (pointer-only drag target)' in obs, obs
        await page.goto(get_settings().bench_origin + "/sites/portal-gym/trainer", wait_until="load")
        obs = compact_observation(await take_snapshot(page), "S0")
        assert 'button "Core work" (draggable)' in obs, obs


@pytest.mark.browser
async def test_hrefless_links_and_negative_tabindex_handlers_are_pointer_only(browser_manager) -> None:
    html = """<main><a onclick="this.textContent='done'">Open account</a>
      <span role="button" tabindex="-1" id="x">Continue</span>
      <a href="/next">Next</a><button>Go</button></main>
      <script>document.getElementById('x').addEventListener('click', () => {});</script>"""
    async with browser_manager.isolated_context(authorized_origins(), "/", read_only=True) as (_c, page, _l):
        await page.set_content(html)
        snap = await take_snapshot(page)
        po = {c.label(): c.pointer_only for c in snap.controls}
        assert po["Open account"] and po["Continue"], po
        assert not po["Next"] and not po["Go"], po



# ------------------------------------------------------------------ repairs on dynamic, shadow and drag widgets


@pytest.mark.browser
@pytest.mark.parametrize("path,spec,steps", [
    ("/sites/portal-gym/book", {"transform": "roving_group", "selector": "#cls", "params": {"item_selector": ".it"}},
     [("fill", "Member name", "Jo"), ("activate", "Yoga 12:30", None), ("activate", "Book class", None)]),
    ("/sites/portal-market/delivery", {"transform": "roving_group", "selector": "#dv > ul", "params": {"item_selector": "li"}},
     [("fill", "Name", "Jo"), ("fill", "Delivery address", "1 Test St"), ("activate", "Tue 18-20", None), ("activate", "Book delivery", None)]),
    ("/sites/portal-market/pickup", {"transform": "listbox_keys", "selector": ".dd-trigger", "params": {"option_selector": ".dd-opt"}},
     [("fill", "Name", "Jo"), ("activate", "Select a store", None), ("activate", "Elm Street", None), ("activate", "Confirm pickup", None)]),
    ("/sites/portal-gym/session", {"transform": "keyboard_drag", "selector": ".act", "params": {"target_selector": "#box"}},
     [("fill", "Member name", "Jo"), ("drag", "Rowing", "My session"), ("activate", "Save session", None)]),
    # second drag: the drop button's name now includes the first item; its caption is reached through the button
    ("/sites/portal-gym/session", {"transform": "keyboard_drag", "selector": ".act", "params": {"target_selector": "#box"}},
     [("fill", "Member name", "Jo"), ("drag", "Rowing", "My session"), ("drag", "Treadmill", "My session"),
      ("activate", "Save session", None)]),
    # a listbox whose options take focus, selected with the trap released
    ("/sites/portal-transit/alerts", {"transform": "release_focus_trap", "selector": "#lines", "params": {}},
     [("select", "Lines (press Space to select)", "Line 1"), ("fill", "Email address", "j@example.test"), ("activate", "Subscribe", None)]),
    ("/sites/form-datepicker-readonly-enrollment/broken", {"transform": "editable_date", "selector": "#start", "params": {}},
     [("fill", "Student first name", "Jo"), ("fill", "Student last name", "Test"), ("select", "Grade", "Grade 3"),
      ("set_date", "Start date", "2026-09-01"), ("fill", "Guardian email", "g@example.test"), ("activate", "Submit enrollment", None)]),
])
async def test_overlay_repairs_on_shadow_dynamic_drag_and_picker_widgets(bench_server, browser_manager, path, spec, steps) -> None:
    from accesspath.repair.transforms import overlay_script

    from accesspath.analysis.retest import outcome_preserved

    r = await _diff(path, steps, init_scripts=[overlay_script([spec])])
    assert r.verdict == "no_barrier", r.verdict_reason
    # Both users end with the same result (a mouse-agent mis-click in an open list once made these differ).
    assert outcome_preserved(r) is True, (r.standard.submissions[-1:], r.keyboard.submissions[-1:])


def test_keyboard_drag_is_in_the_catalog_and_validated() -> None:
    from accesspath.repair.transforms import RepairSpecError, catalog_text, validate_spec

    assert "keyboard_drag" in catalog_text()
    ok = validate_spec({"transform": "keyboard_drag", "selector": ".item", "params": {"target_selector": "#drop", "x": "y"}})
    assert ok["params"] == {"target_selector": "#drop"}
    with pytest.raises(RepairSpecError):
        validate_spec({"transform": "keyboard_drag", "selector": ".item", "params": {"target_selector": "</script>"}})


def test_free_text_dates_use_the_hint_else_the_browser_locale() -> None:
    from datetime import date

    from accesspath.targeting import format_date_like

    d = date(2026, 9, 1)
    assert format_date_like(d, "YYYY-MM-DD") == "2026-09-01"
    assert format_date_like(d, "DD/MM/YYYY") == "01/09/2026"
    assert format_date_like(d, "Select a date") == "09/01/2026"  # en-US contexts
    assert format_date_like(d, "", locale="de-DE") == "01.09.2026"


def test_option_variant_swaps_in_another_member_of_the_same_set() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow, option_variant
    from accesspath.models import TaskStep

    radios = [ElementDescriptor(fp=f"#r{i}", tag="div", role="radio", name=t, group_label="Appointment time", visible=True)
              for i, t in enumerate(["9:00 AM", "9:45 AM", "11:15 AM"])]
    other = ElementDescriptor(fp="#go", tag="button", role="button", name="Book", visible=True)
    wf = DiscoveredWorkflow(id="w1", name="Book", goal="g", state="S0", start_url="http://x/a",
                            steps=[TaskStep(action="choose", target="Appointment time", value="9:00 AM"),
                                   TaskStep(action="activate", target="Book")])
    v = option_variant(wf, radios + [other])
    assert v is not None and v.steps[0].value == "11:15 AM" and v.steps[1].target == "Book" and v.id != wf.id

    tiles = [ElementDescriptor(fp=f"#t{i}", tag="div", name=t, pointer_only=True, group_context="Class", visible=True)
             for i, t in enumerate(["Spin", "Yoga", "Aqua"])]
    wf2 = wf.model_copy(update={"steps": [TaskStep(action="activate", target="Yoga"), TaskStep(action="activate", target="Book")]})
    v2 = option_variant(wf2, tiles + [other])
    assert v2 is not None and v2.steps[0].target == "Aqua"
    # nothing to vary: a plain form
    wf3 = wf.model_copy(update={"steps": [TaskStep(action="fill", target="Name", value="Jo"), TaskStep(action="activate", target="Book")]})
    assert option_variant(wf3, [other]) is None


@pytest.mark.browser
async def test_a_nav_whose_click_listener_serves_its_links_is_not_a_control(bench_server, browser_manager) -> None:
    # c4at.org (2026-12-16, false positive): <nav aria-label="Primary"><ul><li><a>… with a click listener that only acts
    # on clicks on its links was taken for a pointer-only control ("Primary" never receives Tab focus). Its links do. A
    # clickable card whose title sits outside its two buttons is still a candidate.
    html = """<nav aria-label="Primary" id="site-nav"><ul>
      <li><a href="#a">Home</a></li><li><a href="#b">About</a></li><li><a href="#c">Policy</a></li></ul></nav>
      <div id="card" style="cursor:pointer"><h3>Solar grant</h3><p>Apply before March</p>
        <div class="actions"><button>Save</button><button>Share</button></div></div>
      <script>
        document.getElementById('site-nav').addEventListener('click', (e) => { if (e.target.tagName === 'A') e.preventDefault(); });
        document.getElementById('card').addEventListener('click', () => { document.body.dataset.open = '1'; });
      </script>"""
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/portal-market/loyalty", wait_until="load")
        await page.set_content(html)
        snap = await take_snapshot(page)
    fps = {c.fp: c for c in snap.controls}
    assert "#site-nav" not in fps
    assert sum(1 for c in snap.controls if c.tag == "a") == 3
    assert "#card" in fps and fps["#card"].pointer_only
