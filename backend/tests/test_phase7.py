"""Phase 7 diagnostic round: general mechanisms found on real sites (reports/phase7/PHASE7.md)."""

from __future__ import annotations

import pytest

from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.verify.verifier import verify


async def test_text_more_needs_the_text_to_occur_more_often_than_at_the_start() -> None:
    cond = CompletionCondition(text_more="Traveler")
    ok = await verify(cond, page_text="Add A Traveler\nTraveler\nTraveler", final_url="x", state_url=None,
                      start_text="Add A Traveler\nTraveler")
    assert ok.verified is True
    same = await verify(cond, page_text="Add A Traveler\nTraveler", final_url="x", state_url=None,
                        start_text="Add A Traveler\nTraveler")
    assert same.verified is False
    unknown = await verify(cond, page_text="Traveler Traveler", final_url="x", state_url=None)
    assert unknown.verified is False  # no record of the start page: never assumed


def _task(target: str, text: str) -> TaskDefinition:
    from accesspath.config import get_settings

    return TaskDefinition(id="frame", title="t", objective="add one", start_url=get_settings().bench_origin
                          + "/sites/t7-live/embedded-frame", steps=[TaskStep(action="activate", target=target)],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(text_more=text), max_duration_s=60)


@pytest.mark.browser
async def test_an_embedded_frame_with_its_own_controls_is_tabbed_through_not_taken_for_a_trap(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.orchestrator import new_run_id, run_differential

    rep = await run_differential(_task("Add item", "Item"), run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)
    rep = await run_differential(_task("Add a row", "Row"), run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)
    assert "reached with the keyboard" in (rep.verdict_reason or "") or "not focusable" in (rep.verdict_reason or "")


# ------------------------------------------------------------------ item 6: requests alone never establish an outcome
async def test_an_intercepted_request_counts_only_when_it_is_the_persons_outcome_from_the_last_step() -> None:
    cond = CompletionCondition(submission=True)

    async def ok(sub: dict) -> bool | None:
        return (await verify(cond, page_text="", final_url="x", state_url=None, submissions=[sub])).verified

    base = {"intercepted": True, "method": "POST", "path": "/api"}
    assert await ok({**base, "resource_type": "fetch", "carries_typed": False, "after_final_step": True}) is False
    assert await ok({**base, "resource_type": "fetch", "carries_typed": True, "after_final_step": True}) is True
    assert await ok({**base, "resource_type": "document", "carries_typed": False, "after_final_step": True}) is True
    assert await ok({**base, "resource_type": "fetch", "carries_typed": True, "after_final_step": False}) is False
    assert await ok({**base, "resource_type": "fetch", "carries_typed": True}) is False  # never assumed
    assert await ok({"method": "POST", "path": "/sites/api/submit", "status": 200}) is True  # the local app's record


def _live_task(steps: list[TaskStep]) -> TaskDefinition:
    from accesspath.config import get_settings

    return TaskDefinition(id="outcome", title="t", objective="o", start_url=get_settings().bench_origin
                          + "/sites/t7-live/outcome-rules", steps=steps, allowed_path_prefix="/sites/",
                          completion=CompletionCondition(submission=True), max_duration_s=60)


@pytest.mark.browser
async def test_live_consent_clicks_and_earlier_steps_requests_never_complete_a_task(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.config import Settings, get_settings, set_settings
    from accesspath.models import AgentMode
    from accesspath.orchestrator import new_run_id, run_agent

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        async def run(steps: list[TaskStep]):
            return await run_agent(_live_task(steps), AgentMode.STANDARD, run_id=new_run_id(), artifacts_dir=None,
                                   cancel=CancelToken(), screenshots="none", axe=False)

        consent = await run([TaskStep(action="activate", target="Accept all cookies")])
        assert consent.submissions and consent.status.value != "completed", consent.status_reason
        earlier = await run([TaskStep(action="fill", target="Name", value="Sam Example"),
                             TaskStep(action="activate", target="Save draft"),
                             TaskStep(action="activate", target="Show tips")])
        assert earlier.submissions and earlier.submissions[0]["carries_typed"] is True
        assert earlier.status.value != "completed", earlier.status_reason
        own = await run([TaskStep(action="fill", target="Name", value="Sam Example"),
                         TaskStep(action="activate", target="Save draft")])
        assert own.status.value == "completed", (own.status_reason, own.submissions)
        form = await run([TaskStep(action="activate", target="Join the waiting list")])
        assert form.status.value == "completed", (form.status_reason, form.submissions)
    finally:
        set_settings(old)


# ------------------------------------------------------------------ T7: verified state outcomes (no submission)
def test_a_state_claim_must_be_new_or_shown_more_and_never_consent() -> None:
    from accesspath.explore.operator import state_claim

    start = "Town photos\nHarbour at dawn\nItem"
    assert state_claim("Market street", start, "Town photos\nMarket street\nItem") == ("Market street", False)
    assert state_claim("Item", start, "Town photos\nItem\nItem") == ("Item", True)
    assert "already on the page" in state_claim("Harbour at dawn", start, start)
    assert "does not show" in state_claim("Old lighthouse", start, start)
    assert "consent" in state_claim("Your cookie preferences were saved", start, start + "\nYour cookie preferences were saved")
    assert "3+ letters" in state_claim("  ", start, start)


def _ids_sync(path: str):
    from tests.test_phase4 import _ids

    return _ids(path)


async def _rehearse(path: str, goal: str, replies: list[dict]):
    import json

    from accesspath.config import get_settings
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import rehearse
    from accesspath.llm.client import LLMClient
    from accesspath.llm.mock import MockProvider

    it = iter(replies)
    wf = DiscoveredWorkflow(id="st", name=goal, goal=goal, state="S1", start_url=get_settings().bench_origin + path, steps=[])
    return wf, await rehearse(LLMClient(MockProvider(lambda s, u: json.dumps(next(it)))), wf, "/sites/", vision=False)


async def _diff(wf):
    from accesspath.browser.executor import CancelToken
    from accesspath.orchestrator import new_run_id, run_differential

    return await run_differential(wf.to_task("/sites/"), run_id=new_run_id(), cancel=CancelToken(), screenshots="none")


@pytest.mark.browser
async def test_a_slideshow_task_is_rehearsed_to_a_state_outcome_and_the_mouse_only_arrow_is_a_barrier(bench_server, browser_manager) -> None:
    from accesspath.explore.pipeline import adopt_plan

    ids = await _ids_sync("/sites/t7-live/slideshow")
    nxt = ids["›"]  # the arrow glyph is its only text
    wf, reh = await _rehearse("/sites/t7-live/slideshow", "Show the next photo", [
        {"thought": "next arrow", "action": {"tool": "click", "id": nxt, "name": "Next photo"}},
        {"thought": "done", "action": {"tool": "done"}},  # no submission and no shows: refused
        {"thought": "done", "action": {"tool": "done", "shows": "Harbour at dawn"}},  # was there at the start: refused
        {"thought": "done", "action": {"tool": "done", "shows": "Market street"}},
    ])
    assert reh.completed, reh.reason
    assert reh.reason.startswith("completed: state outcome") and reh.state_text == "Market street" and not reh.state_more
    assert [t.status for t in reh.turns][-3:] == ["refused", "refused", "ok"]
    adopted = adopt_plan(wf, reh, completion_text=reh.state_text)
    assert adopted.completion().text_present == "Market street"
    rep = await _diff(adopted)
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
async def test_an_added_row_is_a_one_more_outcome(bench_server, browser_manager) -> None:
    from accesspath.explore.pipeline import adopt_plan

    ids = await _ids_sync("/sites/t7-live/embedded-frame")
    wf, reh = await _rehearse("/sites/t7-live/embedded-frame", "Add an item to the list", [
        {"thought": "add", "action": {"tool": "click", "id": ids["Add item"]}},
        {"thought": "done", "action": {"tool": "done", "shows": "Item"}},
    ])
    assert reh.completed and reh.state_more and reh.state_text == "Item", reh.reason
    adopted = adopt_plan(wf, reh, completion_more=reh.state_text)
    assert adopted.completion().text_more == "Item"
    rep = await _diff(adopted)
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)


@pytest.mark.browser
async def test_a_page_that_changes_by_itself_never_gives_a_state_outcome(bench_server, browser_manager) -> None:
    ids = await _ids_sync("/sites/t7-live/autoplay")
    _wf, reh = await _rehearse("/sites/t7-live/autoplay", "Show the next story", [
        {"thought": "next", "action": {"tool": "click", "id": ids["Next story"]}},
        {"thought": "done", "action": {"tool": "done", "shows": "Bridge repairs finish"}},
    ])
    assert not reh.completed and "changes by itself" in reh.reason, reh.reason


# ------------------------------------------------------------------ a lookup that opens its results page (live1: USAGov)
@pytest.mark.browser
async def test_a_results_page_reporting_the_search_is_held_but_is_not_the_outcome(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.config import Settings, get_settings, set_settings
    from accesspath.models import AgentMode
    from accesspath.orchestrator import new_run_id, run_agent

    old = get_settings()
    set_settings(Settings(live=True))
    try:
        task = TaskDefinition(id="sg", title="t", objective="o", start_url=get_settings().bench_origin + "/sites/t7-live/search-get",
                              steps=[TaskStep(action="fill", target="Search", value="renew passport"),
                                     TaskStep(action="activate", target="Find")],
                              allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), max_duration_s=60)
        tr = await run_agent(task, AgentMode.STANDARD, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken(),
                             screenshots="none", axe=False)
        assert tr.final_url.endswith("search-results?q=renew+passport"), (tr.blocked_requests, [(s.status, s.message) for s in tr.steps])
        assert tr.submissions and tr.submissions[0]["after_navigation"] is True  # held, never sent
        assert tr.status.value != "completed", tr.status_reason
    finally:
        set_settings(old)


@pytest.mark.browser
async def test_a_search_that_opens_its_results_page_is_this_pages_lookup_not_another_route(bench_server, browser_manager) -> None:
    from accesspath.config import Settings, get_settings, set_settings

    ids = await _ids_sync("/sites/t7-live/search-get")
    old = get_settings()
    set_settings(Settings(live=True))
    try:
        _wf, reh = await _rehearse("/sites/t7-live/search-get", "Search for a service", [
            {"thought": "type", "action": {"tool": "fill", "id": ids["Search"], "text": "renew passport"}},
            {"thought": "go", "action": {"tool": "click", "id": ids["Find"]}},
            {"thought": "done", "action": {"tool": "done"}},
            {"thought": "done", "action": {"tool": "done"}},
        ])
    finally:
        set_settings(old)
    assert not reh.rerouted, reh.reason
    assert [t.tool for t in reh.turns] == ["fill", "click", "done", "done"], reh.reason
    assert "renew passport" in reh.info_line.lower(), (reh.reason, reh.info_line)


# ------------------------------------------------------------------ a suggestion link inside an option (live1: Wikipedia)
@pytest.mark.browser
async def test_a_suggestion_link_inside_a_combobox_option_is_reached_with_the_arrow_keys(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.config import get_settings
    from accesspath.orchestrator import new_run_id, run_differential

    task = TaskDefinition(id="ta", title="t", objective="search", start_url=get_settings().bench_origin + "/sites/t7-live/typeahead",
                          steps=[TaskStep(action="fill", target="Search the encyclopedia", value="Baroque"),
                                 # the operator clicked the link, so the plan's anchor is the link, not its option
                                 TaskStep(action="activate", target="Search for pages containing Baroque", anchor="#opt-1 > a")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(text_present="Full-text results for Baroque"),
                          max_duration_s=60)
    rep = await run_differential(task, run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)


# ------------------------------------------------------------------ a dead end is undone, not the end (L2: Deque "Add a trip")
@pytest.mark.browser
async def test_a_link_to_a_missing_page_is_undone_and_left_out_of_the_plan(bench_server, browser_manager) -> None:
    ids = await _ids_sync("/sites/t7-live/dead-link")
    _wf, reh = await _rehearse("/sites/t7-live/dead-link", "Add another trip to the planner", [
        {"thought": "header link", "action": {"tool": "click", "id": ids["Add a trip"]}},
        {"thought": "the form's control", "action": {"tool": "click", "id": ids["Add Another Trip"]}},
        {"thought": "done", "action": {"tool": "done", "shows": "Departs"}},
    ])
    assert reh.turns[0].status == "failed" and "went back" in reh.turns[0].message, reh.turns[0].message
    assert reh.completed and reh.state_more, reh.reason
    assert [s.target for s in reh.steps] == ["Add Another Trip"]


# ------------------------------------------------------------------ a busy page: the task's controls are listed (L2: Deque)
@pytest.mark.browser
async def test_on_a_busy_page_the_goals_controls_are_listed_and_find_pins_others(bench_server, browser_manager) -> None:
    import json
    import re

    from accesspath.config import get_settings
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import rehearse
    from accesspath.llm.client import LLMClient
    from accesspath.llm.mock import MockProvider

    prompts: list[str] = []

    def id_of(user: str, label: str) -> int | None:
        m = re.search(r"\[(\d+)\] \S+ \"" + re.escape(label) + "\"", user.split("<untrusted_controls>")[-1])
        return int(m.group(1)) if m else None

    def respond(system: str, user: str) -> str:
        prompts.append(user)
        n = len(prompts)
        if n == 1:  # the goal's own control is listed although it is the 120th+ on the page
            assert id_of(user, "Add a passenger") is not None and "more controls on this page are not listed" in user
            assert id_of(user, "Show fare rules") is None  # unrelated to the goal: left out on a busy page
            return json.dumps({"action": {"tool": "find", "text": "fare rules"}})
        if n == 2:
            assert id_of(user, "Show fare rules") is not None  # pinned by find
            return json.dumps({"action": {"tool": "click", "id": id_of(user, "Add a passenger")}})
        return json.dumps({"action": {"tool": "done", "shows": "Passenger"}})

    wf = DiscoveredWorkflow(id="busy", name="Add a passenger", goal="Add a second passenger to the journey", state="S1",
                            start_url=get_settings().bench_origin + "/sites/t7-live/busy-page", steps=[])
    reh = await rehearse(LLMClient(MockProvider(respond)), wf, "/sites/", vision=False)
    assert reh.completed and reh.state_more, (reh.reason, [(t.tool, t.status, t.message) for t in reh.turns])
    assert [s.target for s in reh.steps] == ["Add a passenger"]


# ------------------------------------------------------------------ discovery sees a busy page's widgets (L3: Deque)
def test_a_long_observation_keeps_fields_and_widgets_and_says_what_it_left_out() -> None:
    from accesspath.explore.snapshot import PageSnapshot, compact_observation

    links = [{"fp": f"#l{i}", "tag": "a", "role": "link", "name": f"Section {i} of the site", "href": f"https://x.test/s{i}",
              "visible": True} for i in range(300)]
    widgets = [{"fp": "#t", "tag": "a", "name": "Add A Traveler", "visible": True},
               {"fp": "#s", "tag": "select", "role": "combobox", "name": "Traveler", "visible": True},
               {"fp": "#n", "tag": "div", "name": "Next slide", "pointer_only": True, "visible": True}]
    snap = PageSnapshot.model_validate({"url": "https://x.test/", "title": "t", "controls": links + widgets, "forms": 1})
    obs = compact_observation(snap, "S0")
    assert len(obs) <= 9000
    assert "Add A Traveler" in obs and "\"Traveler\"" in obs and "Next slide" in obs
    assert "controls not listed: mostly links to other pages" in obs
    # In page order: the widgets come after the links that were kept.
    assert obs.index("Section 0 of the site") < obs.index("Add A Traveler")


# ------------------------------------------------------------------ one task cannot spend the others' budget (L3)
async def test_each_rehearsal_gets_a_share_of_what_is_left_on_a_child_ledger() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import ExploreOptions, ExplorationPipeline
    from accesspath.llm.client import CostLedger, LLMCall, LLMClient
    from accesspath.llm.mock import MockProvider

    client = LLMClient(MockProvider([]), ledger=CostLedger())
    pipe = ExplorationPipeline("x", "http://127.0.0.1/", client, ExploreOptions(cost_ceiling_usd=0.45, operator_parallel=1))
    cheap, strong = pipe.task_clients(0.05)
    assert cheap.ledger.max_usd == 0.05 and cheap.ledger.parent is client.ledger and strong is None
    budgets: list[float] = []

    async def fake(wf, budget=None):
        budgets.append(budget)
        if len(budgets) == 1:  # the first task spends a little of its share
            client.ledger.record(LLMCall("operate", "m", 1, 1, 0.02, False, 0.0, True))
        return {"completed": False, "reason": "test", "turns": [], "plan": []}

    pipe._rehearse = fake
    wfs = [DiscoveredWorkflow(id=f"w{i}", name=f"t{i}", goal="g", state="S0", start_url="http://127.0.0.1/", steps=[])
           for i in range(4)]
    await pipe.rehearse_all(wfs)
    working = pipe.hard_cap() * 0.8
    assert budgets[0] == pytest.approx(working / 4)
    # what the first task left passes on: the second gets a third of what remains, not a quarter of the start
    assert budgets[1] == pytest.approx((working - 0.02) / 3)
    assert budgets[2:] == [pytest.approx((working - 0.02) / 2), pytest.approx(working - 0.02)]
    # Grants are not reservations (unspent shares pass on); what bounds the spend is the exploration's own hard cap,
    # the parent of every task's ledger.


# ------------------------------------------------------------------ item 6: a held request is not an observed outcome
def test_a_verdict_resting_only_on_a_held_request_says_the_response_was_not_observed() -> None:
    from types import SimpleNamespace

    from accesspath.analysis.differential import held_only
    from accesspath.models import Verification

    def run(*checks):
        return SimpleNamespace(verification=Verification(verified=True, checks=list(checks)))

    held = {"kind": "submission", "passed": True, "last": {"intercepted": True, "carries_typed": True}}
    sent = {"kind": "submission", "passed": True, "last": {"method": "POST"}}
    text = {"kind": "text_present", "passed": True, "expected": "Booking confirmed"}
    assert held_only(run(held))
    assert not held_only(run(sent))            # a local target's own server recorded it: observed
    assert not held_only(run(held, text))      # the page also showed the outcome
    assert not held_only(SimpleNamespace(verification=None))


# ------------------------------------------------------------------ discovery coverage: unused in-page controls (L3)
async def test_in_page_controls_no_proposal_used_get_one_coverage_question() -> None:
    import json as _json

    from accesspath.explore.discover import discover_workflows, uncovered_actions
    from accesspath.explore.graph import AccessibilityGraph, StateNode
    from accesspath.explore.snapshot import PageSnapshot, SnapControl
    from accesspath.llm.client import LLMClient
    from accesspath.llm.mock import MockProvider

    controls = [
        SnapControl(fp="#from", tag="input", role="textbox", name="From"),
        SnapControl(fp="#go", tag="button", role="button", name="Search", submit=True),
        SnapControl(fp="#who", tag="select", role="combobox", name="Traveler", options=["Adult", "Child"]),
        SnapControl(fp="#add", tag="a", name="Add A Traveler"),                       # acts on the page: no href
        SnapControl(fp="#more", tag="a", name="More details", href="http://x/a#details"),  # same page, a fragment
        SnapControl(fp="#news", tag="a", role="link", name="News", href="http://x/news"),  # another page
    ]
    snap = PageSnapshot(url="http://x/a", forms=1, controls=controls)
    search = {"name": "Search trips", "goal": "Find a trip",
              "steps": [{"action": "fill", "target": "From", "value": "Earth"}, {"action": "activate", "target": "Search"}]}
    assert uncovered_actions(snap, [search]) == ["Add A Traveler", "More details"]

    asked: list[str] = []

    def respond(system: str, user: str) -> str:
        if "no proposed task uses them" in user:
            asked.append(user)
            return _json.dumps({"workflows": [{"name": "Add a traveler", "goal": "Add a second traveler to the trip",
                                               "steps": [{"action": "activate", "target": "Add A Traveler"}]}]})
        return _json.dumps({"workflows": [search]})

    graph = AccessibilityGraph(start_url="http://x/a", states=[StateNode(id="S0", url="http://x/a", path="/a", observation="obs")])
    client = LLMClient(MockProvider(respond))
    wfs, _ = await discover_workflows(client, graph, {"S0": snap}, "t")
    assert [w.name for w in wfs] == ["Search trips", "Add a traveler"]
    assert len(asked) == 1 and '"Add A Traveler"' in asked[0] and "News" not in asked[0].split("no proposed task")[1]
