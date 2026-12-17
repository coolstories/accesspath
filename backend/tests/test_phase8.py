"""Phase 8: general mechanisms found on development data before the independent live2 evaluation."""

from __future__ import annotations

import json as _json

import pytest

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore.crawler import CrawlLimits, Crawler


# ------------------------------------------------------------------ panels a radio group switches (Deque tab panels)
@pytest.mark.browser
async def test_a_radio_choice_that_shows_a_panel_is_crawled_and_its_fields_are_listed(bench_server, browser_manager) -> None:
    c = Crawler(get_settings().bench_origin + "/sites/t8-live/radio-panels", authorized_origins(), "/sites/",
                CrawlLimits(max_states=4, max_depth=0, time_budget_s=90))
    g = await c.run()
    obs = g.states[0].observation
    assert 'REVEALED after activating "Season passes"' in obs and "Zone" in obs
    assert 'REVEALED after activating "Book a cabin"' in obs and "Nights" in obs and "Berth" in obs
    radio = [e for e in g.edges if e.role == "radio"]
    assert radio and all(e.keyboard_ok is True for e in radio), [(e.label, e.keyboard_ok, e.note) for e in radio]
    assert g.stats["keyboard_unreachable_states"] == []
    # The panels are discovery's to use: they are perceivable from the page state.
    labels = {x.label() for x in c.perceivable("S0")}
    assert {"Zone", "Nights"} <= labels


def test_a_state_reached_only_through_an_untested_edge_is_unknown_not_unreachable() -> None:
    from accesspath.explore.graph import AccessibilityGraph, Edge, StateNode

    def graph(ok: bool | None) -> AccessibilityGraph:
        g = AccessibilityGraph(start_url="http://x/", states=[StateNode(id="S0", url="http://x/", path="/"),
                                                              StateNode(id="S1", url="http://x/", path="/", parent="S0",
                                                                        reveal_fp="#r")])
        g.edges = [Edge(id="E1", source="S0", target="S1", kind="reveal", how="click", control_fp="#r", label="r",
                        role="radio", keyboard_ok=ok)]
        g.finalize()
        return g

    assert graph(None).stats["keyboard_unreachable_states"] == []
    assert graph(False).stats["keyboard_unreachable_states"] == ["S1"]
    assert graph(True).stats["keyboard_unreachable_states"] == []


# ------------------------------------------------------------------ revealed panels are not cut off by a long page
def test_revealed_sections_keep_their_room_in_a_long_observation() -> None:
    from accesspath.explore.snapshot import PageSnapshot, compact_observation

    links = [{"fp": f"#l{i}", "tag": "a", "role": "link", "name": f"Section {i} of the site", "href": f"https://x.test/s{i}",
              "visible": True} for i in range(300)]
    snap = PageSnapshot.model_validate({"url": "https://x.test/", "title": "t", "controls": links, "forms": 1})
    extra = ['REVEALED after activating "Book a cabin":'] + [f'    [{400 + i}] combobox "Cabin field {i}"' for i in range(30)]
    obs = compact_observation(snap, "S0", extra_lines=extra)
    assert len(obs) <= 9000
    assert "Cabin field 29" in obs and "controls not listed" in obs


# ------------------------------------------------------------------ a page whose only function is a widget
async def test_a_page_with_no_form_but_a_working_widget_gets_a_discovery_question() -> None:
    from accesspath.explore.discover import discover_workflows, has_widgets
    from accesspath.explore.graph import AccessibilityGraph, StateNode
    from accesspath.explore.snapshot import PageSnapshot, SnapControl
    from accesspath.llm.client import LLMClient
    from accesspath.llm.mock import MockProvider

    widget = PageSnapshot(url="http://x/hours", controls=[
        SnapControl(fp="#more", tag="button", role="button", name="Show the whole week", verified_effect="changes page content"),
        SnapControl(fp="#news", tag="a", role="link", name="News", href="http://x/news", verified_effect="navigates")])
    menu_only = PageSnapshot(url="http://x/about", controls=[
        SnapControl(fp="#menu", tag="button", role="button", name="Menu", verified_effect="opens 4 more control(s) on hover"),
        SnapControl(fp="#home", tag="a", role="link", name="Home", href="http://x/", verified_effect="navigates")])
    assert has_widgets(widget) and not has_widgets(menu_only)
    asked: list[str] = []

    def respond(system: str, user: str) -> str:
        asked.append(user)
        return _json.dumps({"workflows": [{"name": "See the week's hours", "goal": "Show the opening hours for the week",
                                           "steps": [{"action": "activate", "target": "Show the whole week"}]}]})

    graph = AccessibilityGraph(start_url="http://x/hours", states=[
        StateNode(id="S0", url="http://x/hours", path="/hours", observation="obs-hours"),
        StateNode(id="S1", url="http://x/about", path="/about", observation="obs-about")])
    wfs, _ = await discover_workflows(LLMClient(MockProvider(respond)), graph, {"S0": widget, "S1": menu_only}, "t",
                                      keep_intents=True)
    assert [w.name for w in wfs] == ["See the week's hours"]
    assert len(asked) == 1 and "obs-hours" in asked[0]  # the menu-only page was not asked about


# ------------------------------------------------------------------ a task stopped by budget or network gets a second try
async def test_a_rehearsal_stopped_by_its_budget_share_is_tried_again_with_what_is_left() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import Rehearsal
    from accesspath.explore.pipeline import ExploreOptions, ExplorationPipeline, stopped_by_resources
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider

    assert stopped_by_resources({"reason": "AI call failed (local LLM spending cap of $0.07 reached)"})
    assert stopped_by_resources({"reason": "navigation failed: Page.goto: net::ERR_TIMED_OUT"})
    assert not stopped_by_resources({"reason": "gave up: the page asks for a CAPTCHA"})

    client = LLMClient(MockProvider([]), ledger=CostLedger())
    pipe = ExplorationPipeline("x", "http://127.0.0.1/", client, ExploreOptions(cost_ceiling_usd=0.45, operator_parallel=1))
    calls: list[tuple[str, float]] = []

    async def fake(wf, budget=None):
        calls.append((wf.id, budget))
        if wf.id == "w0" and sum(1 for c in calls if c[0] == "w0") == 1:
            return Rehearsal(completed=False, reason="AI call failed (local LLM spending cap of $0.0700 reached)")
        if wf.id == "w1":
            return Rehearsal(completed=False, reason="gave up: the form needs a CAPTCHA")
        return Rehearsal(completed=True, reason="completed: submission",
                         steps=[_step()])

    pipe._rehearse = fake
    wfs = [DiscoveredWorkflow(id=f"w{i}", name=f"t{i}", goal="g", state="S0", start_url="http://127.0.0.1/", steps=[])
           for i in range(3)]
    out, records, untested = await pipe.rehearse_all(wfs)
    assert [c[0] for c in calls] == ["w0", "w1", "w2", "w0"]  # only the budget-stopped task is tried again
    assert calls[-1][1] == pytest.approx(pipe.hard_cap() * 0.8)  # with everything left (nothing was spent here)
    assert {w.id for w in out} == {"w0", "w2"} and [u["workflow"]["id"] for u in untested] == ["w1"]
    assert "second_chance_after" in records["w0"]


def _step():
    from accesspath.models import TaskStep

    return TaskStep(action="activate", target="Search")


# ------------------------------------------------------------------ the page's own control is tested, not only the route found
def test_a_task_completed_another_way_also_tests_the_control_it_was_proposed_around() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import own_control_route
    from accesspath.models import TaskStep

    sketch = DiscoveredWorkflow(id="w5", name="Add another trip leg", goal="add a leg", state="S0", start_url="http://x/",
                                steps=[TaskStep(action="activate", target="Add Another Trip")])
    adopted = sketch.model_copy(update={"steps": [TaskStep(action="choose", target="Route", value="Multi-Planet"),
                                                  TaskStep(action="fill", target="From:", value="Earth")],
                                        "completion_more": "From:"})
    own = own_control_route(sketch, adopted)
    assert own is not None and own.id == "w5-own" and [s.target for s in own.steps] == ["Add Another Trip"]
    assert own.completion().text_more == "From:"
    # The plan used the control: nothing more to test. No checkable outcome: nothing carried.
    assert own_control_route(sketch, adopted.model_copy(update={"steps": sketch.steps})) is None
    assert own_control_route(sketch, adopted.model_copy(update={"completion_more": None})) is None


async def test_a_share_too_small_to_escalate_gets_a_cheap_retry_with_the_diagnosis(monkeypatch) -> None:
    import accesspath.explore.operator as op
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import Rehearsal
    from accesspath.explore.pipeline import ExploreOptions, ExplorationPipeline
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider

    client = LLMClient(MockProvider([]), ledger=CostLedger())
    pipe = ExplorationPipeline("x", "http://127.0.0.1/", client, ExploreOptions(cost_ceiling_usd=0.45, operator_parallel=1))
    cheap, strong = object(), object()
    monkeypatch.setattr(pipe, "task_clients", lambda budget: (cheap, strong))
    seen: list[tuple[object, bool]] = []

    async def fake(cl, wf, prefix, **kw):
        seen.append((cl, kw.get("prior") is not None))
        return Rehearsal(completed=len(seen) == 2, reason="gave up: x" if len(seen) == 1 else "completed: submission",
                         steps=[_step()] if len(seen) == 2 else [])

    monkeypatch.setattr(op, "rehearse", fake)
    wf = DiscoveredWorkflow(id="w", name="t", goal="g", state="S0", start_url="http://127.0.0.1/", steps=[])
    reh = await pipe._rehearse(wf, budget=0.07)
    assert seen == [(cheap, False), (cheap, True)] and reh.completed and reh.escalated_from is not None
    seen.clear()
    await pipe._rehearse(wf, budget=0.3)
    assert seen[1][0] is strong  # a share that can pay for it escalates as before


# ------------------------------------------------------------------ control tasks: crawl evidence, no AI needed
def test_the_line_a_click_shows_is_its_effect() -> None:
    from accesspath.explore.crawler import effect_line

    assert effect_line(["Town photos", "Harbour at dawn"], ["Town photos", "Market street"]) == ("Market street", False, 0)
    assert effect_line(["Traveler", "Add"], ["Traveler", "Traveler", "Add"]) == ("Traveler", True, 1)
    assert effect_line(["a"], ["a", "42"]) == (None, False, 0)  # no letters: not a describable outcome


@pytest.mark.browser
async def test_a_mouse_only_slideshow_arrow_becomes_a_control_task_and_a_confirmed_barrier(bench_server, browser_manager) -> None:
    from accesspath.explore.pipeline import ExploreOptions, run_exploration
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider

    def respond(system: str, user: str) -> str:
        return _json.dumps({"workflows": []}) if system.startswith("You analyse one state") else "{}"

    client = LLMClient(MockProvider(respond), ledger=CostLedger())
    res = await run_exploration("20261210-000000-ctl001", get_settings().bench_origin + "/sites/t7-live/slideshow", client,
                                ExploreOptions(screenshots="none", repair=False, max_states=3))
    # Phase 9: the keyboard flow graph's verdicts on controls replace AI-run control tasks.
    ctl = [w for w in res["workflows"] if "kfg" in w]
    conf = [w for w in ctl if w["verdict"] == "barrier_confirmed"]
    assert conf and all(w["kfg"]["kind"] == "effect" for w in conf), [(w["workflow"]["name"], w["verdict"]) for w in ctl]
    # The page's keyboard-operable button ("Print page") works by keyboard: never a finding.
    assert all("Print" not in w["workflow"]["name"] for w in ctl)


@pytest.mark.browser
async def test_a_keyboard_operable_disclosure_gives_no_control_task(bench_server, browser_manager) -> None:
    c = Crawler(get_settings().bench_origin + "/sites/t8-live/widget-only", authorized_origins(), "/sites/",
                CrawlLimits(max_states=3, max_depth=0, time_budget_s=60))
    g = await c.run()
    e = next(e for e in g.edges if "whole week" in e.label)
    assert e.keyboard_ok is True and e.effect_text  # works by keyboard: never a control task
    from accesspath.explore.journey import control_tasks

    assert control_tasks(g, "t", []) == []


def test_a_name_a_step_uses_is_never_cut_from_the_tasks_labels() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.models import TaskStep

    labels = {f"#c{i}": f"Control {i}" for i in range(100)}
    labels["#dot2"] = "Slide 2 indicator"
    wf = DiscoveredWorkflow(id="wslides", name="slides", goal="g", state="S0", start_url="http://x/",
                            steps=[TaskStep(action="activate", target="Slide 2 indicator")], visual_labels=labels)
    task = wf.to_task("/")
    assert len(task.visual_labels) == 60 and task.visual_labels.get("#dot2") == "Slide 2 indicator"


# ------------------------------------------------------------------ the AI keyboard user's budget (Deque video arrows)
@pytest.mark.browser
async def test_a_failed_tab_search_does_not_use_up_the_keyboard_users_budget(bench_server, browser_manager) -> None:
    import re as _re

    from accesspath.explore import kb_operator
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep

    turns: list[str] = []

    def respond(system: str, user: str) -> str:
        ctl = user.split("<untrusted_controls>")[-1]
        def find(pat: str) -> int:
            m = _re.search(r"\[(\d+)\] " + pat, ctl)
            return int(m.group(1)) if m else 1
        n = len(turns)
        turns.append(user)

        if n == 0:  # first: the mouse-only arrow (never focusable): a full search round the 170-link page
            return _json.dumps({"thought": "", "action": {"tool": "tab_to", "id": find(r'div')}})
        if n == 1:
            return _json.dumps({"thought": "", "action": {"tool": "tab_to", "id": find(r'link "Video 2"')}})
        if n == 2:
            return _json.dumps({"thought": "", "action": {"tool": "press", "key": "Enter"}})
        return _json.dumps({"thought": "", "action": {"tool": "done"}})

    task = TaskDefinition(id="video-dots", title="t", objective="show the next video", allowed_path_prefix="/sites/",
                          start_url=get_settings().bench_origin + "/sites/t8-live/video-dots",
                          steps=[TaskStep(action="activate", target="›")],
                          completion=CompletionCondition(text_present="Why Mars died"), max_duration_s=120)
    att = await kb_operator.attempt(LLMClient(MockProvider(respond), ledger=CostLedger()), task, task.steps, {},
                                    vision=False, shown=("Why Mars died", ""))
    rec = att.record()
    assert att.same_outcome, (rec["reason"], [t["effect"] for t in rec["turns"]])
    # Reaching a control 170+ Tabs deep is effort the result reports, not a budget the page's length can exhaust.
    assert rec["key_presses"] >= 170


# ------------------------------------------------------------------ hard deadlines (live2 first run hung 7 h)
async def test_bounded_returns_at_its_deadline_even_when_the_work_will_not_stop() -> None:
    import asyncio
    import time as _t

    from accesspath.deadline import Stalled, bounded, pending_stacks

    release = asyncio.Event()

    async def stubborn() -> None:  # a page call that never returns and swallows the cancel
        while not release.is_set():
            try:
                await release.wait()
            except asyncio.CancelledError:
                continue

    t0 = _t.monotonic()
    with pytest.raises(Stalled):
        await bounded(stubborn(), 0.3, grace=0.2)
    assert _t.monotonic() - t0 < 2.0
    assert "stubborn" in pending_stacks()  # the stall report names where it waits
    from accesspath.deadline import abandoned

    assert abandoned() == 1
    release.set()
    await asyncio.sleep(0.05)
    assert abandoned() == 0
    assert await bounded(asyncio.sleep(0.01, result=7), 5) == 7
    with pytest.raises(ValueError):
        async def bad() -> None:
            raise ValueError("x")
        await bounded(bad(), 5)


# ------------------------------------------------------------------ unlabelled controls get the words a sighted user reads
@pytest.mark.browser
async def test_unlabelled_select_and_checkboxes_get_the_words_beside_them(bench_server, browser_manager) -> None:
    from accesspath.explore.snapshot import take_snapshot

    async with browser_manager.isolated_context({get_settings().bench_origin}, "/sites/") as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/t8-live/unlabelled-form")
        snap = await take_snapshot(page)
    by = {c.fp: c for c in snap.controls}
    boxes = [c for c in snap.controls if c.role == "checkbox"]
    assert [c.label() for c in boxes] == ["Email", "Phone", "Mail"]
    assert all(not c.name for c in boxes)  # the accessible name stays empty (reported as it is)
    sel = next(c for c in snap.controls if c.role == "combobox")
    assert sel.label() == "State *" and not sel.name
    assert any(c.label() == "First Name *" for c in by.values())


# ------------------------------------------------------------------ menus shown by focus are keyboard-reachable
@pytest.mark.browser
async def test_a_menu_shown_by_focus_is_reachable_and_a_click_only_menu_is_not(bench_server, browser_manager) -> None:
    from accesspath.explore.crawler import CrawlLimits, Crawler

    origin = get_settings().bench_origin
    c = Crawler(origin + "/sites/t8-live/focus-menu", {origin}, "/sites/t8-live/",
                CrawlLimits(max_states=6, max_depth=1, time_budget_s=120))
    g = await c.run()
    reveals = {(e.label or "").strip(): e for e in g.edges if e.kind == "reveal"}
    about = next(e for k, e in reveals.items() if k.startswith("About"))
    tools = next(e for k, e in reveals.items() if k.startswith("Tools"))
    assert about.keyboard_ok is True, about.note
    assert tools.keyboard_ok is False, tools.note
    # The menu's links are tested from the menu-open state replayed by keyboard focus, and reached.
    links = [e for e in g.edges if e.kind == "navigate" and (e.label or "").strip() in ("Help pages", "Contact us")]
    assert links and all(e.keyboard_ok for e in links), [(e.label, e.note) for e in links]
    # Unreachable by keyboard: exactly the click-only Tools menu and the page only it leads to.
    tools_state = {st.id for st in g.states if (st.reveal_label or "").startswith("Tools")}
    video = {st.id for st in g.states if st.url.endswith("/video-dots")}
    assert set(g.stats["keyboard_unreachable_states"]) == tools_state | video and tools_state and video


# ------------------------------------------------------------------ outcome learned from the mouse run (live sites)
@pytest.mark.browser
async def test_a_task_with_no_outcome_learns_it_from_the_mouse_run_never_from_a_clock(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.config import Settings, set_settings
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import learn_outcome, new_run_id

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        url = get_settings().bench_origin + "/sites/t8-live/tabs-clock"
        def task(steps: list[TaskStep]) -> TaskDefinition:
            return TaskDefinition(id="learn", title="t", objective="o", start_url=url, steps=steps,
                                  allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                                  max_duration_s=60)
        got, why = await learn_outcome(task([TaskStep(action="activate", target="Opening hours")]),
                                       run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken())
        anchors = got.pop("anchors", None)
        assert got == {"text": "Open Monday to Saturday, 9 to 5"}, why  # not 'Local time 10:00:NN'
        assert anchors == {0: "#t2"}  # the plan is pinned to the tab the mouse run used
        got, why = await learn_outcome(task([TaskStep(action="fill", target="Search the catalogue", value="maps"),
                                             TaskStep(action="activate", target="Search")]),
                                       run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken())
        got.pop("anchors", None)
        assert got == {"path": "/sites/t8-live/widget-only?q=maps"}, why
        got, why = await learn_outcome(task([TaskStep(action="activate", target="Address")]),
                                       run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken())
        assert got is None, got  # the tab already shown: nothing changed but the clock
    finally:
        set_settings(old)


def test_a_forms_submit_button_is_not_a_choice_but_a_tab_is() -> None:
    from accesspath.explore.pipeline import choice_targets
    from accesspath.models import TaskStep

    search = [TaskStep(action="fill", target="Search books", value="x"), TaskStep(action="activate", target="Go!")]
    assert choice_targets(search) == []
    order = [TaskStep(action="choose", target="Large"), TaskStep(action="fill", target="Name", value="Sam"),
             TaskStep(action="activate", target="Order")]
    assert choice_targets(order) == ["Large"]
    assert choice_targets([TaskStep(action="activate", target="Example 2")]) == ["Example 2"]


# ------------------------------------------------------------------ Phase 8c: found on live3 (development data now)
@pytest.mark.browser
async def test_an_svg_link_does_not_break_the_snapshot(bench_server, browser_manager) -> None:
    from accesspath.explore.snapshot import SnapControl, take_snapshot

    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/t8-live/same-message")
        snap = await take_snapshot(page)
    svg_links = [c for c in snap.controls if c.href and c.href.endswith("widget-only")]
    assert svg_links and all(isinstance(c.href, str) for c in snap.controls if c.href is not None)
    # A page script that replaces a property with an object gives no value, never a crash.
    assert SnapControl(fp="x", tag="a", href={}).href is None


@pytest.mark.browser
async def test_controls_sharing_a_name_are_tested_apart_and_a_shared_line_counts_only_from_its_own_control(
        bench_server, browser_manager) -> None:
    from accesspath.explore.journey import control_tasks

    c = Crawler(get_settings().bench_origin + "/sites/t8-live/same-message", authorized_origins(), "/sites/",
                CrawlLimits(max_states=3, max_depth=0, time_budget_s=90))
    g = await c.run()
    ctl = control_tasks(g, "t", [], c.visual_labels, limit=6)
    anchors = {w.steps[0].anchor for w in ctl}
    # The click-only div, and BOTH images named "Brass bell" (one never focusable, one focusable but click-only).
    assert {"#div-focus", "#img-none", "#img-focus"} <= anchors, [(w.name, w.steps[0].anchor) for w in ctl]
    assert "#native" not in anchors  # works by keyboard
    bells = [w for w in ctl if w.steps[0].anchor in {"#img-none", "#img-focus"}]
    assert len({w.name for w in bells}) == 2 and all("of 2 so named" in w.name for w in bells)
    # Every one of them shows the same line as the working native button: only its own control showing it counts.
    assert all(w.own_control == w.steps[0].anchor for w in ctl), [(w.name, w.own_control) for w in ctl]


@pytest.mark.browser
async def test_the_same_line_from_another_control_is_an_equivalent_message_not_the_controls_function(
        bench_server, browser_manager) -> None:
    from accesspath.explore import kb_operator
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep

    from tests.test_phase6_kb_operator import Scripted, _to

    task = TaskDefinition(id="bell", title="Use 'Ring bell'", objective="use 'Ring bell' to show 'The bell rang'",
                          start_url=get_settings().bench_origin + "/sites/t8-live/same-message",
                          steps=[TaskStep(action="activate", target="Ring bell", anchor="#div-focus")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(text_present="The bell rang"),
                          max_duration_s=60)
    # The keyboard user goes to the native button of the same name; Enter shows the same line.
    def native(prompt: str) -> dict:
        import re

        m = re.search(r"^\[(\d+)\] button \"Ring bell\"", prompt, re.M)
        return {"tool": "tab_to", "id": int(m.group(1))}

    steps = [native, {"tool": "press", "key": "Enter"}, {"tool": "done"}]
    att = await kb_operator.attempt(Scripted(steps), task, task.steps, {}, vision=False, shown=("The bell rang", ""),
                                    own="#div-focus")
    assert not att.same_outcome and not att.completed and att.equivalent_from, att.record()
    # Without the rule (a user goal, not one control's function) the same route is the mouse user's outcome.
    att2 = await kb_operator.attempt(Scripted([native, {"tool": "press", "key": "Enter"}, {"tool": "done"}]), task,
                                     task.steps, {}, vision=False, shown=("The bell rang", ""))
    assert att2.same_outcome, att2.record()


def test_a_sole_button_has_no_other_kind_but_a_sole_tab_or_link_does() -> None:
    from accesspath.explore.pipeline import sole_action
    from accesspath.explore.snapshot import SnapControl
    from accesspath.models import TaskStep

    ctls = [SnapControl(fp="a", tag="button", role="button", name="Reset"),
            SnapControl(fp="b", tag="button", role="tab", name="Example 2"),
            SnapControl(fp="c", tag="a", role="link", name="Machine Learning")]
    assert sole_action([TaskStep(action="activate", target="Reset")], ctls)
    assert not sole_action([TaskStep(action="activate", target="Example 2")], ctls)
    assert not sole_action([TaskStep(action="activate", target="Machine Learning")], ctls)
    assert not sole_action([TaskStep(action="activate", target="Nowhere")], ctls)
    assert not sole_action([TaskStep(action="activate", target="Example 2"), TaskStep(action="activate", target="Reset")], ctls)


def test_a_target_written_as_role_and_quoted_name_matches_the_named_control() -> None:
    from accesspath.models import ElementDescriptor
    from accesspath.targeting import score

    video = ElementDescriptor(fp="v", tag="video", role="", name="Settings screen")
    play = ElementDescriptor(fp="p", tag="button", role="button", name="Play")
    assert score('video "Settings screen"', video) >= 0.95
    assert score('button "Play"', play) >= 0.95
    assert score('video "Settings screen"', play) < 0.5


@pytest.mark.browser
async def test_a_tooltip_worded_differently_for_focus_is_the_same_outcome(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.config import Settings, set_settings
    from accesspath.explore import kb_operator
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import learn_outcome, new_run_id

    from tests.test_phase6_kb_operator import Scripted, _to

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        url = get_settings().bench_origin + "/sites/t8-live/tip-words"
        task = TaskDefinition(id="tip", title="Read the letter help", objective="show what counts as a letter",
                              start_url=url, steps=[TaskStep(action="hover", target="What counts as a letter?")],
                              allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                              max_duration_s=60)
        got, why = await learn_outcome(task, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken())
        assert got is not None and got.get("shown_in") == "#tip" and "Pointing at this" in got["text"], (got, why)
        # The keyboard user focuses the button: the tooltip shows in its focus wording, which is the same outcome.
        cond = CompletionCondition(text_present=got["text"], shown_in=got["shown_in"])
        t2 = task.model_copy(update={"completion": cond})
        att = await kb_operator.attempt(Scripted([_to("What counts as a letter?"), {"tool": "done"}]), t2, t2.steps, {},
                                        vision=False, shown=(got["text"], ""))
        assert att.same_outcome, att.record()
        # Without the tooltip rule the different words are not the mouse user's result.
        t3 = task.model_copy(update={"completion": CompletionCondition(text_present=got["text"])})
        att3 = await kb_operator.attempt(Scripted([_to("What counts as a letter?"), {"tool": "done"}]), t3, t3.steps, {},
                                         vision=False, shown=(got["text"], ""))
        assert not att3.same_outcome
    finally:
        set_settings(old)


# ------------------------------------------------------------------ Phase 8d: found on live4 (development data now)
async def _crawl(path: str, states: int = 3):
    c = Crawler(get_settings().bench_origin + path, authorized_origins(), "/sites/",
                CrawlLimits(max_states=states, max_depth=0, time_budget_s=90))
    return c, await c.run()


@pytest.mark.browser
async def test_a_same_page_link_is_probed_and_a_small_set_is_probed_in_full(bench_server, browser_manager) -> None:
    from accesspath.explore.journey import control_tasks

    c, g = await _crawl("/sites/t8-live/lightbox-concertina")
    by_label = {e.label: e for e in g.edges}
    # The "map" link points at its own page: probed for what it shows (and it works by keyboard: no task).
    assert "See the picnic map" in by_label and by_label["See the picnic map"].keyboard_ok is True, list(by_label)
    # All three click-only headings are probed (none inferred), and each is a task.
    assert {"What to bring", "Where to park", "When it opens"} <= set(by_label)
    names = {w.name for w in control_tasks(g, "t", [], c.visual_labels, limit=6)}
    assert {"Use 'What to bring'", "Use 'Where to park'", "Use 'When it opens'"} <= names, names


@pytest.mark.browser
async def test_a_hover_only_menu_of_in_page_items_becomes_tasks(bench_server, browser_manager) -> None:
    from accesspath.explore.journey import control_tasks

    c, g = await _crawl("/sites/t8-live/hover-menu")
    ctl = control_tasks(g, "t", [], c.visual_labels, limit=6)
    names = [w.name for w in ctl]
    assert names[0].startswith("Show what") and ctl[0].steps[0].action == "hover" and ctl[0].completion_text == "Lawn care", names
    assert {"Use 'Lawn care' in the 'Services' menu", "Use 'Hedge trimming' in the 'Services' menu",
            "Use 'Tree surgery' in the 'Services' menu"} <= set(names)
    # A hover menu of links to other sites: showing it is a task (its first line the outcome); its links are not used.
    follow = [w for w in ctl if w.name == "Show what 'Follow us' reveals"]
    assert follow and follow[0].completion_text == "Garden feed" and follow[0].steps[0].action == "hover", names
    assert not any("Garden feed" in n or "Garden photos" in n for n in names), names


@pytest.mark.browser
async def test_a_window_or_a_dialog_is_an_observed_effect_and_outcome(bench_server, browser_manager) -> None:
    from accesspath.explore.journey import control_tasks
    from accesspath.verify.verifier import event_seen

    c, g = await _crawl("/sites/t8-live/window-alert")
    by_label = {e.label: e for e in g.edges}
    assert by_label["Start a chat"].effect_event == "window:/sites/t8-live/widget-only", by_label["Start a chat"]
    assert by_label["Say hello"].effect_event == "dialog" and by_label["Say hello"].keyboard_ok is False
    assert by_label["Say hi"].keyboard_ok is True  # the native button shows its dialog on Enter
    ctl = {w.name: w for w in control_tasks(g, "t", [], c.visual_labels, limit=6)}
    # Phase 9b: a control that opens a page of the site in a new window leads to that page (a navigation goal, judged by
    # the keyboard flow graph, not a control task).
    chat = by_label["Start a chat"]
    assert chat.kind == "navigate" and (chat.target_url or "").endswith("/sites/t8-live/widget-only"), chat
    assert chat.keyboard_ok is False
    hello = ctl["Use 'Say hello'"]
    assert hello.completion().event == "dialog" and hello.own_control == hello.steps[0].anchor  # the button shows one too
    assert event_seen("dialog", ["dialog: Hi"]) and not event_seen("window", ["dialog: Hi"])
    assert event_seen("window:/a", ["window: https://x.test/a?q=1"]) and not event_seen("window:/b", ["window: https://x.test/a"])


@pytest.mark.browser
@pytest.mark.parametrize("path,expect", [
    ("/sites/t8-live/hover-menu", {"Show what 'Services' reveals"}),
    ("/sites/t8-live/window-alert", {"Follow 'Start a chat'", "Use 'Say hello'"}),  # Phase 9b: a window to a page
])
async def test_hover_only_items_and_click_only_windows_and_dialogs_are_confirmed_barriers(bench_server, browser_manager,
                                                                                           path, expect) -> None:
    from accesspath.explore.pipeline import ExploreOptions, run_exploration
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider

    def respond(system: str, user: str) -> str:
        return _json.dumps({"workflows": []}) if system.startswith("You analyse one state") else "{}"

    client = LLMClient(MockProvider(respond), ledger=CostLedger())
    res = await run_exploration("20261211-000000-p8d" + path[-6:].replace("-", ""), get_settings().bench_origin + path,
                                client, ExploreOptions(screenshots="none", repair=False, max_states=3))
    got = {w["workflow"]["name"]: w for w in res["workflows"]}
    for name in expect:
        assert got.get(name, {}).get("verdict") == "barrier_confirmed", (name, {k: (v["verdict"], v.get("verdict_reason"))
                                                                                for k, v in got.items()})
    if "hover-menu" in path:  # the menu's items are blocked behind it (Phase 9: dependents of the hover-only menu)
        assert got.get("Use 'Lawn care' in the 'Services' menu", {}).get("verdict") == "dependent", sorted(got)
    assert "Use 'Say hi'" not in got  # the native button works by keyboard: no task


@pytest.mark.browser
async def test_a_rehearsal_that_opens_a_message_dialog_finishes_on_it_and_the_plan_checks_the_event(bench_server,
                                                                                                   browser_manager) -> None:
    from accesspath.explore.pipeline import adopt_plan
    from tests.test_phase7 import _diff, _ids_sync, _rehearse

    ids = await _ids_sync("/sites/t8-live/window-alert")
    hello = ids["Say hello"]
    wf, reh = await _rehearse("/sites/t8-live/window-alert", "Say hello", [
        {"thought": "click it", "action": {"tool": "click", "id": hello, "name": "Say hello"}},
        {"thought": "the greeting was shown", "action": {"tool": "done"}},
    ])
    assert reh.completed and reh.reason.startswith("completed: event outcome"), reh.reason
    assert reh.event == "dialog" and "message dialog" in (reh.turns[0].effect or "")
    adopted = adopt_plan(wf, reh).model_copy(update={"completion_event": reh.event})
    assert adopted.completion().event == "dialog"
    rep = await _diff(adopted)
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
async def test_an_unclaimed_window_does_not_complete_a_rehearsal(bench_server, browser_manager) -> None:
    from tests.test_phase7 import _ids_sync, _rehearse

    ids = await _ids_sync("/sites/t8-live/window-alert")
    wf, reh = await _rehearse("/sites/t8-live/window-alert", "Say hello", [
        {"thought": "click it", "action": {"tool": "click", "id": ids["Say hello"], "name": "Say hello"}},
        {"thought": "stuck", "action": {"tool": "give_up", "reason": "not sure"}},
    ])
    assert not reh.completed, reh.reason


# ------------------------------------------------------------------ Phase 8e (live5 development data)
def test_no_state_divergence_when_the_mouse_step_opened_another_page() -> None:
    from accesspath.analysis.differential import _state_divergence
    from accesspath.models import AgentMode, RunStatus, RunTrace, StepResult, TaskStep

    step = TaskStep(action="activate", target="Your eyes")

    def trace(mode, change, page_change, status):
        return RunTrace(run_id="r", mode=mode, task_id="t", start_url="https://example.org/", status=status,
                        steps=[StepResult(index=0, step=step, status="ok",
                                          evidence={"state_change": change, "page_change": page_change})])

    kb = trace(AgentMode.KEYBOARD, {}, ["text_hash", "nodes"], RunStatus.AMBIGUOUS)
    # live5 rnib: the mouse user's page is another page; its sign-in form's "next" holder names that page.
    std = trace(AgentMode.STANDARD, {"form:next": "/your-eyes/"}, ["url", "text_hash"], RunStatus.COMPLETED)
    assert _state_divergence(std, kb) is None
    # In-page: a holder the mouse step set and the keyboard step did not is still a divergence.
    std_in_page = trace(AgentMode.STANDARD, {"form:school_id": "17"}, ["text_hash"], RunStatus.COMPLETED)
    kb2 = trace(AgentMode.KEYBOARD, {}, ["text_hash"], RunStatus.AMBIGUOUS)
    got = _state_divergence(std_in_page, kb2)
    assert got is not None and got.failure_kind == "value_not_set"


@pytest.mark.browser
async def test_a_link_that_opens_its_page_in_a_new_window_is_followed(bench_server, browser_manager) -> None:
    c = Crawler(get_settings().bench_origin + "/sites/t8-live/window-link", authorized_origins(), "/sites/",
                CrawlLimits(max_states=4, max_depth=1, time_budget_s=90))
    g = await c.run()
    nav = [e for e in g.edges if e.kind == "navigate" and e.label == "Open the garden club demo"]
    assert nav and nav[0].target_url.endswith("/sites/t8-live/window-alert"), [(e.kind, e.label, e.target_url) for e in g.edges]
    # Phase 9: a native link in the Tab order is followed from its address without a probe (no window event recorded).
    assert nav[0].keyboard_ok is True and (nav[0].effect_event == "window:/sites/t8-live/window-alert"
                                           or "not probed" in (nav[0].note or "")), nav[0]
    assert any(s.path.endswith("/sites/t8-live/window-alert") for s in g.states), [s.path for s in g.states]


@pytest.mark.browser
async def test_a_click_handler_on_a_real_link_is_not_pointer_only(bench_server, browser_manager) -> None:
    from accesspath.evaluator.instrument import Evaluator

    async with browser_manager.isolated_context(authorized_origins()) as (context, page, _log):
        await page.goto(get_settings().bench_origin + "/sites/t8-live/window-link")
        await page.set_content('<a id="t" href="#">Your eyes</a><div id="d">Start</div>'
                               '<script>for (const i of ["t","d"]) document.getElementById(i).addEventListener("click", () => {});</script>')
        ev = Evaluator(page, context)
        link, div = await ev.listeners("#t"), await ev.listeners("#d")
    assert link["exists"] and link["native_activation"] and not link["pointer_only"], link
    assert div["exists"] and not div["native_activation"] and div["pointer_only"], div


@pytest.mark.browser
@pytest.mark.parametrize("caption,shown,verdict", [
    ("Search the garden club", "Search form open", "barrier_confirmed"),
    ("Show the allotment map", "Allotment map shown", "no_barrier"),
])
async def test_a_caption_inside_a_focusable_container_is_operated_through_the_container(bench_server, browser_manager,
                                                                                        caption, shown, verdict) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    span = "#search-caption" if caption.startswith("Search") else "#map-caption"
    task = TaskDefinition(id="p8e-focus-" + span[1:], title=caption, workflow=caption, objective=caption,
                          start_url=get_settings().bench_origin + "/sites/t8-live/focus-container",
                          steps=[TaskStep(action="activate", target=caption, anchor=span)], allowed_path_prefix="/sites/",
                          completion=CompletionCondition(text_present=shown), max_duration_s=60, planner="ai")
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == verdict, (rep.verdict, rep.verdict_reason)
    if verdict == "barrier_confirmed":
        # The container takes focus; keys do nothing there: not "cannot be reached".
        assert "does not respond to keyboard activation" in rep.verdict_reason, rep.verdict_reason


async def test_the_same_form_on_every_page_does_not_crowd_out_a_distinct_function() -> None:
    from accesspath.explore.discover import discover_workflows
    from accesspath.explore.graph import AccessibilityGraph, StateNode
    from accesspath.explore.snapshot import PageSnapshot, SnapControl
    from accesspath.llm.client import LLMClient
    from accesspath.llm.mock import MockProvider

    def snap(path: str, extra: list) -> PageSnapshot:
        return PageSnapshot(url=f"http://x{path}", forms=1, controls=[
            SnapControl(fp="#email", tag="input", role="textbox", name="Your email address"),
            SnapControl(fp="#sub", tag="button", role="button", name="Subscribe", in_form=True, submit=True)] + extra)

    pages = {"S0": snap("/", [SnapControl(fp="#find", tag="input", role="searchbox", name="Search the site"),
                              SnapControl(fp="#go", tag="button", role="button", name="Search")])}
    pages.update({f"S{i}": snap(f"/p{i}", []) for i in range(1, 6)})
    subscribe = {"name": "Subscribe to updates", "goal": "Subscribe with an email",
                 "steps": [{"action": "fill", "target": "Your email address", "value": "a@example.com"},
                           {"action": "activate", "target": "Subscribe"}]}
    search = {"name": "Search the site", "goal": "Search for a topic",
              "steps": [{"action": "fill", "target": "Search the site", "value": "population"},
                        {"action": "activate", "target": "Search"}]}

    def respond(system: str, user: str) -> str:
        # The newsletter form comes first on every page (as on census.gov); the search only on the home page, second.
        return _json.dumps({"workflows": [subscribe] + ([search] if "obs-S0" in user else [])})

    graph = AccessibilityGraph(start_url="http://x/", states=[
        StateNode(id=sid, url=f"http://x{p.url[8:]}", path=p.url[8:] or "/", observation=f"obs-{sid}") for sid, p in pages.items()])
    wfs, rejected = await discover_workflows(LLMClient(MockProvider(respond)), graph, pages, "t", max_workflows=3)
    names = [w.name for w in wfs]
    assert "Search the site" in names, (names, rejected)
    assert names.count("Subscribe to updates") == 2, names  # the repeat fills the remaining place
    assert any("the same controls were tested on another page" in r for r in rejected), rejected


@pytest.mark.browser
async def test_a_field_opener_that_works_by_keyboard_is_no_barrier(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    task = TaskDefinition(id="p8e-open-field-ok", title="Find a plot", workflow="Find", objective="Find a plot",
                          start_url=get_settings().bench_origin + "/sites/t8-live/focus-container",
                          steps=[TaskStep(action="fill", target="Find a plot", value="12")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(text_present="Plot finder open"),
                          max_duration_s=60, planner="ai")
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
async def test_a_field_opened_only_by_a_click_is_a_barrier_at_its_opener(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    # The mouse user clicks the visible "Search the garden club" box, which shows the real search field, and types.
    task = TaskDefinition(id="p8e-open-field", title="Search the garden club", workflow="Search", objective="Search",
                          start_url=get_settings().bench_origin + "/sites/t8-live/focus-container",
                          steps=[TaskStep(action="fill", target="Search the garden club", value="roses")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(text_present="Search form open"),
                          max_duration_s=60, planner="ai")
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)
    assert "did not open the field" in rep.keyboard.steps[0].message, rep.keyboard.steps[0].message


# --- Phase 8e: what the hand checks found, the engine finds (closing a lightbox, collapsing a section) ---

@pytest.mark.browser
async def test_a_close_control_inside_a_lightbox_is_a_task_that_opens_it_first(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.explore.journey import control_tasks
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    c, g = await _crawl("/sites/t8-live/lightbox-x")
    x = [w for w in control_tasks(g, "t", [], c.visual_labels, limit=6) if w.name == "Use 'X'"]
    assert x, [w.name for w in control_tasks(g, "t", [], c.visual_labels, limit=6)]
    wf = x[0]
    assert [s.target for s in wf.steps] == ["Read the club notice", "X"], wf.steps
    assert wf.completion_gone and wf.completion_gone.startswith("The garden club now meets"), wf.completion_gone
    assert wf.completion().text_absent == wf.completion_gone and not wf.completion().text_present
    task = TaskDefinition(id="p8e-lightbox", title=wf.name, workflow="Close", objective=wf.goal, start_url=wf.start_url,
                          steps=wf.steps, allowed_path_prefix="/sites/", completion=wf.completion(), max_duration_s=60,
                          planner="ai")
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
@pytest.mark.parametrize("page,closes", [("lightbox-esc", True), ("lightbox-x", False)])
async def test_the_ai_keyboard_user_may_close_a_lightbox_another_way(bench_server, browser_manager, page, closes) -> None:
    from accesspath.explore import kb_operator
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from tests.test_phase6_kb_operator import Scripted, _id_of

    gone = "The garden club now meets on Tuesday evenings in the community hall"
    task = TaskDefinition(id="p8e-close", title="Use 'X'", objective="Close the notice",
                          start_url=get_settings().bench_origin + f"/sites/t8-live/{page}",
                          steps=[TaskStep(action="activate", target="X")], allowed_path_prefix="/sites/",
                          completion=CompletionCondition(text_absent=gone), planner="ai", max_duration_s=60)
    client = Scripted([{"tool": "done"},  # nothing shown yet: refused
                       lambda p: {"tool": "tab_to", "id": _id_of(p, "Read the club notice")}, {"tool": "press", "key": "Enter"},
                       {"tool": "press", "key": "Escape"}, {"tool": "done"}, {"tool": "give_up", "reason": "cannot"}])
    att = await kb_operator.attempt(client, task, [TaskStep(action="activate", target="X")], {}, vision=False, gone=gone)
    assert att.turns[0].status == "refused" and "not been shown yet" in att.turns[0].effect, att.record()
    assert "THEN MADE IT GO AWAY" in client.prompts[0]
    assert bool(att.same_outcome) is closes, att.record()


def wf_url(ctl):
    return ctl[0].start_url


@pytest.mark.browser
async def test_a_section_heading_used_again_to_collapse_it_is_a_task(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.explore.journey import control_tasks
    from accesspath.models import TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    c, g = await _crawl("/sites/t8-live/lightbox-concertina")
    ctl = control_tasks(g, "t", [], c.visual_labels, limit=12)
    close = {w.name: w for w in ctl if w.name.endswith("again to close it")}
    assert {"Use 'What to bring' again to close it", "Use 'Where to park' again to close it",
            "Use 'When it opens' again to close it"} <= set(close), [w.name for w in ctl]
    # A discovered task that already opens a section with its heading leaves the "close" task in place.
    from accesspath.explore.discover import DiscoveredWorkflow

    opened = DiscoveredWorkflow(id="d1", name="Expand 'Where to park'", goal="g", state="S0", start_url=wf_url(ctl),
                                steps=[TaskStep(action="activate", target="Where to park")], completion_text="x")
    again = [w.name for w in control_tasks(g, "t", [opened], c.visual_labels, limit=12)]
    assert "Use 'Where to park'" not in again and "Use 'Where to park' again to close it" in again, again
    wf = close["Use 'Where to park' again to close it"]
    assert [s.target for s in wf.steps] == ["Where to park", "Where to park"] and wf.completion_gone == "Use the car park on Lake Road."
    task = TaskDefinition(id="p8e-collapse", title=wf.name, workflow="Collapse", objective=wf.goal, start_url=wf.start_url,
                          steps=wf.steps, allowed_path_prefix="/sites/", completion=wf.completion(), max_duration_s=60,
                          planner="ai")
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
async def test_a_hover_menu_of_links_to_other_sites_is_a_barrier_when_it_never_shows_by_keyboard(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    # The pointer crosses "Services" on its way to "Follow us": that menu opens and pushes "Follow us" down. The mouse
    # user moves onto it again; the keyboard user can never show it ("Follow us" takes no focus).
    task = TaskDefinition(id="p8e-follow", title="Show what 'Follow us' reveals", workflow="Menu", objective="Show the menu",
                          start_url=get_settings().bench_origin + "/sites/t8-live/hover-menu",
                          steps=[TaskStep(action="hover", target="Follow us")], allowed_path_prefix="/sites/",
                          completion=CompletionCondition(text_present="Garden feed"), max_duration_s=60, planner="ai")
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.standard.status == "completed" and rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)


# --- Phase 8f: found on live6 (development data now) ---

@pytest.mark.browser
async def test_a_radio_of_a_named_group_without_a_fieldset_is_chosen_with_the_arrow_keys(bench_server, browser_manager) -> None:
    """live6 TNA: native radios sharing a name in a plain div. The unchecked one is never a Tab stop; a keyboard user
    Tabs to the group (the checked radio) and arrows to it. The engine had confirmed a barrier there (false positive)."""
    from accesspath.browser.executor import CancelToken
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    task = TaskDefinition(id="p8f-radio-name", title="Remember my theme", workflow="Settings", objective="Remember my theme",
                          start_url=get_settings().bench_origin + "/sites/t8-live/radio-name-group",
                          steps=[TaskStep(action="choose", target="Remember the colour theme I pick",
                                          value="Remember the colour theme I pick", anchor="#remember-yes"),
                                 TaskStep(action="activate", target="Save settings")],
                          allowed_path_prefix="/sites/",
                          completion=CompletionCondition(text_present="Your theme will be remembered"),
                          max_duration_s=60, planner="ai")
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
async def test_words_only_in_a_native_title_are_a_hover_task_and_a_barrier(bench_server, browser_manager) -> None:
    """live6 Loyola: a link whose title holds words the page shows nowhere else. The browser shows a title only while
    the pointer rests on the element; a keyboard user never sees it. A title repeating the element's own words is no
    task, and a scripted tooltip that also shows on focus is no barrier."""
    from accesspath.browser.executor import CancelToken
    from accesspath.explore.journey import control_tasks
    from accesspath.orchestrator import new_run_id, run_differential

    c, g = await _crawl("/sites/t8-live/title-tip", states=1)
    tips = {t["title"]: t for t in g.states[0].title_tips}
    assert set(tips) == {"Closes on the last Friday of April", "One entry per household"}, tips
    tasks = {w.name: w for w in control_tasks(g, "t", [], c.visual_labels)}
    draw = tasks["See the hover text of 'enter the draw'"]
    rules = tasks["See the hover text of 'Draw rules'"]
    assert draw.completion().native_title and draw.completion().text_present == "Closes on the last Friday of April"

    rep = await run_differential(draw.to_task("/sites/"), run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)
    rep = await run_differential(rules.to_task("/sites/"), run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
async def test_hints_under_a_consent_modal_are_each_probed_and_tasked(bench_server, browser_manager) -> None:
    """live6 UIC: a consent modal over the page took every probe's click, and five of seven same-named hint icons were
    inferred from two siblings. The crawler dismisses an interruption first (pointer and keyboard), never clicks a
    covered control, and probes the rest of a set once a member shows something only the pointer can reach."""
    from accesspath.explore.journey import control_tasks

    c = Crawler(get_settings().bench_origin + "/sites/t8-live/hints-consent", authorized_origins(), "/sites/",
                CrawlLimits(max_states=12, max_depth=0, time_budget_s=150))
    g = await c.run()
    assert g.stats.get("interruptions") == {"Close cookie notice": {"layer": "Cookie notice", "pointer": True, "keyboard": True}}
    hints = [e for e in g.edges if e.label == "question mark icon for hint" and e.how == "click"]
    assert len(hints) == 6 and all(e.keyboard_ok is False and e.effect_text for e in hints), [(e.effect_text, e.note) for e in hints]
    assert len({e.effect_text for e in hints}) == 6
    names = [w.name for w in control_tasks(g, "t", [], c.visual_labels)]
    opens = [n for n in names if n.startswith("Use 'question mark icon for hint'") and not n.endswith("again to close it")]
    closes = [n for n in names if n.endswith("again to close it")]
    assert len(opens) == 6 and len(closes) == 1, names
    assert not any("inferred" in u["reason"] for u in g.unexplored), g.unexplored


@pytest.mark.browser
async def test_a_hover_menu_the_keyboard_opens_with_its_button_is_no_task(bench_server, browser_manager) -> None:
    """live6 UIC: header menus that open on hover and on their button took the task budget from in-page menus shown
    only on hover. A menu whose content a keyboard click on the same page shows is reached by the keyboard."""
    from accesspath.explore.journey import control_tasks

    c, g = await _crawl("/sites/t8-live/two-menus", states=6)
    tasks = {w.name: w for w in control_tasks(g, "t", [], c.visual_labels)}
    assert "Show what 'Tools' reveals" in tasks, list(tasks)
    assert tasks["Show what 'Tools' reveals"].completion_text == "Spade reviews"
    assert not any("Plants" in n for n in tasks), list(tasks)


# ------------------------------------------------------------------ Phase 8g: what a person sees (live7 TTU)
@pytest.mark.browser
async def test_text_clipped_shut_is_not_seen_and_a_panel_that_opens_is_an_outcome(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.browser.observer import Observer
    from accesspath.config import Settings, set_settings
    from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import learn_outcome, new_run_id

    url = get_settings().bench_origin + "/sites/t8-live/clip-panels"
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(url, wait_until="load")
        text = await Observer(page).visible_text(20000)
        assert "Allotment guide" in text and "Watering times" in text
        assert "Water early" not in text  # in a panel clipped shut (max-height 0, overflow hidden)
        assert "Screen reader note" not in text  # visually hidden (1px, clip)
        assert "(text field)" not in text  # the search field is not shown yet
        await page.click("#h1")
        await page.wait_for_timeout(400)
        assert "Water early in the morning before the sun is high" in await Observer(page).visible_text(20000)
        await page.click("#search-toggle")
        assert "Search the allotment guide (text field)" in await Observer(page).visible_lines(20000)

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        def task(steps: list[TaskStep]) -> TaskDefinition:
            return TaskDefinition(id="learn", title="t", objective="o", start_url=url, steps=steps,
                                  allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                                  max_duration_s=60)
        got, why = await learn_outcome(task([TaskStep(action="activate", target="Shared tools")]),
                                       run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken())
        assert got and got.get("text") == "Borrow wheelbarrows from the shed by the north gate", (got, why)
        got, why = await learn_outcome(task([TaskStep(action="activate", target="Open search")]),
                                       run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken())
        assert got and got.get("text") == "Search the allotment guide (text field)", (got, why)
    finally:
        set_settings(old)


# ------------------------------------------------------------------ Phase 8g: a consent layer in a cross-origin frame
@pytest.mark.browser
async def test_a_consent_layer_in_a_cross_origin_frame_is_dismissed_by_pointer_and_keyboard(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import AgentMode, CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_agent

    url = get_settings().bench_origin + "/sites/t8-live/frame-consent"
    c = Crawler(url, authorized_origins(), "/sites/", CrawlLimits(max_states=3, max_depth=0, time_budget_s=90))
    g = await c.run()
    assert g.stats["interruptions"] == {"Continue": {"layer": "Consent message", "pointer": True, "keyboard": True}}
    tip = [e for e in g.edges if e.label == "Show swap tip"]
    assert tip and tip[0].keyboard_ok is True, [(e.label, e.keyboard_ok, e.note) for e in g.edges]

    task = TaskDefinition(id="tip", title="t", objective="o", start_url=url, allowed_path_prefix="/sites/",
                          steps=[TaskStep(action="activate", target="Show swap tip")],
                          completion=CompletionCondition(text_present="Label every packet with the year it was saved"),
                          max_duration_s=60)
    for mode in (AgentMode.STANDARD, AgentMode.KEYBOARD):
        tr = await run_agent(task, mode, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken(),
                             screenshots="none", axe=False)
        assert tr.status.value == "completed", (mode, tr.status_reason)


# ------------------------------------------------------------------ Phase 8g: polite page loads (live7 Acquia 429, ABS)
async def test_live_page_loads_are_paced_per_host_and_a_429_pauses_the_host(monkeypatch) -> None:
    import time
    from types import SimpleNamespace

    from accesspath.browser import pacing
    from accesspath.config import Settings, set_settings

    monkeypatch.setattr(pacing, "MIN_INTERVAL_S", 0.2)
    monkeypatch.setattr(pacing, "SLOW_INTERVAL_S", 0.4)
    monkeypatch.setattr(pacing, "_PACER", pacing.HostPacer())

    class Page:
        def __init__(self, statuses):
            self.statuses, self.at = list(statuses), []

        async def goto(self, url, **_kw):
            self.at.append(time.monotonic())
            status = self.statuses.pop(0)

            async def headers():
                return {"retry-after": "1"} if status == 429 else {}
            return SimpleNamespace(status=status, all_headers=headers)

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        p = Page([200, 200, 429, 200])
        for _ in range(2):
            assert (await pacing.paced_goto(p, "https://a.example/x")).status == 200
        assert p.at[1] - p.at[0] >= 0.19  # spaced on one host
        assert (await pacing.paced_goto(p, "https://a.example/y")).status == 200  # 429, paused 1 s (Retry-After), retried
        assert p.at[3] - p.at[2] >= 0.95
        q = Page([200])
        t0 = time.monotonic()
        await pacing.paced_goto(q, "https://b.example/")  # another host is not held up
        assert time.monotonic() - t0 < 0.1
        refused = Page([429, 429, 429])
        assert (await pacing.paced_goto(refused, "https://c.example/")).status == 429  # retried twice, then returned
        assert len(refused.at) == 3
    finally:
        set_settings(old)
    p = Page([200, 200])
    await pacing.paced_goto(p, "https://d.example/")
    await pacing.paced_goto(p, "https://d.example/")
    assert p.at[1] - p.at[0] < 0.1  # not paced off live sites


# ------------------------------------------------------------------ Phase 8g: modal banner, declared div trigger (Acquia)
@pytest.mark.browser
async def test_a_modal_banner_is_cleared_and_a_declared_div_trigger_is_a_pointer_only_task(bench_server, browser_manager) -> None:
    from accesspath.explore.journey import control_tasks

    c = Crawler(get_settings().bench_origin + "/sites/t8-live/modal-banner-launcher", authorized_origins(), "/sites/",
                CrawlLimits(max_states=4, max_depth=0, time_budget_s=120))
    g = await c.run()
    assert g.stats["interruptions"] == {"Accept all": {"layer": "Cookie choices", "pointer": True, "keyboard": True}}
    rules = [e for e in g.edges if e.label == "Show loan rules"]
    assert rules and rules[0].keyboard_ok is True, [(e.label, e.keyboard_ok, e.note) for e in g.edges]
    apps = [e for e in g.edges if e.label == "Library apps"]
    assert apps and apps[0].keyboard_ok is False, [(e.label, e.keyboard_ok, e.note) for e in g.edges]
    names = [w.name for w in control_tasks(g, "t", [], c.visual_labels, limit=16)]
    assert any("Library apps" in n for n in names), names


# ------------------------------------------------------------------ Phase 8h: a link's title that names its destination
@pytest.mark.browser
async def test_a_link_title_the_destination_shows_is_no_tooltip_task(bench_server, browser_manager) -> None:
    from accesspath.explore.journey import tooltip_tasks

    c = Crawler(get_settings().bench_origin + "/sites/t8-live/title-links", authorized_origins(), "/sites/",
                CrawlLimits(max_states=3, max_depth=0, time_budget_s=90))
    g = await c.run()
    tips = {t["label"]: t["title"] for t in g.states[0].title_tips}
    assert tips == {"Work days": "Opens the shared calendar for spring"}, tips
    reasons = {u["label"]: u["reason"] for u in g.unexplored}
    assert "destination shows the same words" in reasons.get("About fees", ""), reasons
    assert "out of scope" in reasons.get("Seed library", ""), reasons
    assert [w.name for w in tooltip_tasks(g, "t", 5)] == ["See the hover text of 'Work days'"]


# ------------------------------------------------------------------ Phase 8h: a submenu entered with the arrow keys
@pytest.mark.browser
async def test_a_submenu_out_of_the_tab_order_is_reached_with_arrowdown_from_its_trigger(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import AgentMode, CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_agent

    task = TaskDefinition(id="menu", title="t", objective="o", start_url=get_settings().bench_origin + "/sites/t8-live/arrow-menu",
                          allowed_path_prefix="/sites/", steps=[TaskStep(action="hover", target="Growing"),
                                                                TaskStep(action="activate", target="Seed calendar")],
                          completion=CompletionCondition(url_pattern=r"topic=seeds"), max_duration_s=60)
    for mode in (AgentMode.STANDARD, AgentMode.KEYBOARD):
        tr = await run_agent(task, mode, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken(),
                             screenshots="none", axe=False)
        assert tr.status.value == "completed", (mode, tr.status_reason, [(s.status, s.message[:120]) for s in tr.steps])


# ------------------------------------------------------------------ Phase 8i: the live9 coverage failures and false positive
@pytest.mark.browser
async def test_a_tab_whose_inner_link_takes_focus_is_reached_through_the_anchored_tab(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import AgentMode, CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_agent

    # The operator acted on the role=tab list item (the anchor); the same-named link inside it is what takes focus.
    task = TaskDefinition(id="tabs", title="t", objective="o", start_url=get_settings().bench_origin + "/sites/t8-live/tab-links",
                          allowed_path_prefix="/sites/",
                          steps=[TaskStep(action="activate", target="TABLE", anchor="body > main > ul > li:nth-of-type(2)")],
                          completion=CompletionCondition(text_present="Rainfall (mm)"), max_duration_s=60)
    for mode in (AgentMode.STANDARD, AgentMode.KEYBOARD):
        tr = await run_agent(task, mode, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken(),
                             screenshots="none", axe=False)
        assert tr.status.value == "completed", (mode, tr.status_reason, [(s.status, s.message[:120]) for s in tr.steps])


@pytest.mark.browser
async def test_a_repair_that_never_returns_costs_the_repair_not_the_verdicts(bench_server, browser_manager, monkeypatch) -> None:
    import asyncio

    import accesspath.repair.sandbox as sandbox
    from accesspath.explore.pipeline import ExploreOptions, run_exploration
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider

    async def hangs(*_a, **_k):
        await asyncio.Event().wait()  # a browser call that never returns

    monkeypatch.setattr(sandbox, "repair_workflow", hangs)

    def respond(system: str, user: str) -> str:
        return _json.dumps({"workflows": []}) if system.startswith("You analyse one state") else "{}"

    client = LLMClient(MockProvider(respond), ledger=CostLedger())
    res = await run_exploration("20261212-000000-rep001", get_settings().bench_origin + "/sites/t7-live/slideshow", client,
                                ExploreOptions(screenshots="none", repair=True, source_repair=False, max_states=3,
                                               repair_deadline_s=21, graph_verdicts=False))  # an AI-run barrier to repair
    confirmed = [w for w in res["workflows"] if w["verdict"] == "barrier_confirmed"]
    assert confirmed, [(w["workflow"]["name"], w["verdict"]) for w in res["workflows"]]
    assert "repairs stopped" in res.get("repair_stopped", ""), res.get("repair_stopped")
    assert all("skipped" in (w.get("repair") or {}) for w in confirmed)


@pytest.mark.browser
async def test_a_start_page_robots_txt_refuses_is_reported_with_that_reason(bench_server, browser_manager, monkeypatch) -> None:
    import accesspath.browser.session as session

    async def deny(_url: str) -> bool:
        return False

    s = get_settings()
    monkeypatch.setattr(s, "live", True)
    monkeypatch.setattr(session.ROBOTS, "allowed", deny)
    c = Crawler(s.bench_origin + "/sites/t8-live/title-dest", authorized_origins(), "/sites/",
                CrawlLimits(max_states=1, max_depth=0, time_budget_s=30))
    g = await c.run()
    assert "robots.txt" in (g.stats or {}).get("error", ""), g.stats
