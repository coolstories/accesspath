"""Phase 4: task understanding (operator rehearsal, contextual targeting, new step kinds, keyboard alternatives).

Fixture pages live in benchmark/sites/t4-fixtures/ (test-only; not part of any benchmark split)."""

from __future__ import annotations

import json

import pytest

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore.discover import DiscoveredWorkflow
from accesspath.explore.operator import Executed, Operator, rehearse
from accesspath.llm.client import LLMClient
from accesspath.llm.mock import MockProvider
from accesspath.models import ElementDescriptor, TaskStep
from accesspath.targeting import EXACT, context_score, label_norm, rank, score


def D(fp: str, **kw) -> ElementDescriptor:
    return ElementDescriptor(fp=fp, tag=kw.pop("tag", "button"), interactive=True, **kw)


# ------------------------------------------------------------------ unit: targeting


def test_symbol_only_labels_are_named_by_what_they_show() -> None:
    assert label_norm("+") == "plus" and label_norm("−") == "minus" and label_norm("▲") == "up"
    assert label_norm("Add 1") == "add 1"  # labels with letters are unchanged
    assert score("+", D("a", text="+")) >= EXACT
    assert score("+", D("b", text="−")) == 0.0


def test_context_breaks_ties_between_same_named_controls() -> None:
    a = D("a", name="Select", group_context="Frame")
    b = D("b", name="Select", group_context="Wheels")
    assert rank("Select", [a, b], "Wheels")[0][1].fp == "b"
    assert rank("Select", [a, b], "Frame")[0][1].fp == "a"
    assert context_score("Wheels", b) >= EXACT and context_score("Wheels", a) == 0.0
    assert Operator.describe_target(b, [a, b]) == ("Select", "Wheels")
    assert Operator.describe_target(a, [a, b]) == ("Select", "Frame")
    twin = D("c", name="Select", group_context="Frame")
    assert Operator.describe_target(a, [a, twin]) is None  # cannot be told apart: refused, never guessed


def test_task_step_new_fields_are_optional_and_labelled() -> None:
    s = TaskStep(action="activate", target="Select", context="Wheels")
    assert s.label() == "activate 'Select' in 'Wheels'"
    assert TaskStep(action="point", target="Lot", value="0.1,0.5").effect is None


def test_minimise_drops_unused_hovers_and_keeps_what_the_outcome_needs() -> None:
    def E(kind, fp, revealed=(), changed=True, submitted=False):
        return Executed(step=TaskStep(action=kind, target=fp), target_fp=fp, kind=kind, revealed=set(revealed),
                        changed=changed, submitted=submitted)

    steps = Operator.minimise([
        E("hover", "deco", revealed={"tip"}),            # revealed a tooltip nothing used: dropped
        E("hover", "tile", revealed={"sel"}),            # revealed the button used next: kept
        E("activate", "sel", changed=True),               # chose something: kept
        E("fill", "name"),                                # data: kept
        E("activate", "submit", submitted=True),          # submission: kept
        E("activate", "after"),                           # after the submission: dropped
    ])
    assert [s.target for s in steps] == ["tile", "sel", "name", "submit"]


def test_operator_tool_arguments_are_validated() -> None:
    op = Operator(LLMClient(MockProvider([])), DiscoveredWorkflow(id="w", name="n", goal="g", state="S", start_url="http://x/", steps=[]), "/sites/")
    canvas = D("cv", tag="canvas", name="Lot drawing")
    step, why = op._to_step("click_point", {"id": 1, "x": 1.5, "y": 0.2}, canvas, [canvas], [canvas])
    assert step is None and "between 0 and 1" in why
    step, _ = op._to_step("click_point", {"id": 1, "x": 0.1, "y": 0.5}, canvas, [canvas], [canvas])
    assert step is not None and step.action == "point" and step.value == "0.100,0.500"
    field = D("f", tag="input", name="Card", editable=True)
    step, why = op._to_step("fill", {"id": 1, "text": "4111 1111 1111 1111"}, field, [field], [field])
    assert step is None and "card" in why
    unnamed = D("u", tag="div")
    step, why = op._to_step("click", {"id": 1}, unnamed, [unnamed], [unnamed])
    assert step is None and "no name" in why
    step, _ = op._to_step("click", {"id": 1, "name": "Blue tile"}, unnamed, [unnamed], [unnamed])
    assert step is not None and step.target == "Blue tile" and op.out.visual_labels["u"] == "Blue tile"


# ------------------------------------------------------------------ browser: differential with the new steps


async def _diff(path: str, steps: list[TaskStep]):
    from accesspath.models import CompletionCondition, TaskDefinition
    from accesspath.orchestrator import new_run_id, run_differential

    task = TaskDefinition(id="p4", title="t", objective="t", start_url=get_settings().bench_origin + path, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")


@pytest.mark.browser
async def test_hover_revealed_same_named_buttons_are_a_keyboard_barrier(bench_server, browser_manager) -> None:
    rep = await _diff("/sites/t4-fixtures/hover-select", [
        TaskStep(action="hover", target="Wheels"),
        TaskStep(action="activate", target="Select", context="Wheels"),
        TaskStep(action="activate", target="Submit claim"),
    ])
    assert rep.standard.status.value == "completed"
    assert rep.standard.submissions[0]["body"]["fields"]["category"] == "Wheels"
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


@pytest.mark.browser
async def test_context_targets_the_right_same_named_button_for_both_agents(bench_server, browser_manager) -> None:
    rep = await _diff("/sites/t4-fixtures/same-names", [
        TaskStep(action="activate", target="Select", context="Premium"),
        TaskStep(action="activate", target="Confirm plan"),
    ])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert rep.standard.submissions[0]["body"]["fields"]["plan"] == "Premium"
    assert rep.keyboard.submissions[0]["body"]["fields"]["plan"] == "Premium"


@pytest.mark.browser
async def test_equivalent_keyboard_control_is_used_instead_of_a_mouse_only_shortcut(bench_server, browser_manager) -> None:
    rep = await _diff("/sites/t4-fixtures/spin", [
        TaskStep(action="activate", target="Later hour", effect={"target": "Hour", "value": "07"}),
        TaskStep(action="activate", target="Book time"),
    ])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert rep.keyboard.submissions[0]["body"]["fields"]["hour"] == 7
    # Without the recorded effect there is no equivalent route: the mouse-only button is unreachable.
    rep2 = await _diff("/sites/t4-fixtures/spin", [TaskStep(action="activate", target="Later hour"),
                                              TaskStep(action="activate", target="Book time")])
    assert rep2.verdict == "barrier_confirmed"


@pytest.mark.browser
async def test_point_inside_a_canvas(bench_server, browser_manager) -> None:
    # The canvas has no name: a visual label (what a sighted user calls it) is supplied, as the operator would.
    from accesspath.models import CompletionCondition, TaskDefinition
    from accesspath.orchestrator import new_run_id, run_differential

    task = TaskDefinition(id="p4", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t4-fixtures/canvas",
                          steps=[TaskStep(action="point", target="Lot drawing", value="0.15,0.5"),
                                 TaskStep(action="activate", target="File request")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90, visual_labels={"#c": "Lot drawing"})
    rep = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.standard.submissions[0]["body"]["fields"]["side"] == "West"
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


@pytest.mark.browser
async def test_symbol_stepper_spans_vs_buttons(bench_server, browser_manager) -> None:
    steps = [TaskStep(action="activate", target="+"), TaskStep(action="activate", target="Rent locker")]
    bad = await _diff("/sites/t4-fixtures/stepper", steps)
    assert bad.standard.status.value == "completed" and bad.verdict == "barrier_confirmed", bad.verdict_reason
    ok = await _diff("/sites/t4-fixtures/stepper-ok", steps)
    assert ok.verdict == "no_barrier", ok.verdict_reason


# ------------------------------------------------------------------ browser: the operator loop (scripted model)


async def _ids(path: str) -> dict[str, int]:
    from accesspath.browser.observer import Observer
    from accesspath.browser.session import get_browser_manager

    async with get_browser_manager().isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(get_settings().bench_origin + path, wait_until="load")
        items = Operator.numbered(await Observer(page).candidates())
        return {(c.name or c.text or c.label_text or c.fp): i for i, c in enumerate(items, 1)}


@pytest.mark.browser
async def test_operator_learns_the_task_from_feedback_and_compiles_a_replayable_plan(bench_server, browser_manager) -> None:
    ids = await _ids("/sites/t4-fixtures/same-names")
    replies = iter([
        # Submit first (wrong): the page reports what is missing, the operator sees it and adapts.
        {"thought": "submit", "action": {"tool": "click", "id": ids["Confirm plan"]}},
        {"thought": "choose premium", "action": {"tool": "click", "id": max(i for k, i in ids.items() if k == "Select")}},
        {"thought": "submit", "action": {"tool": "click", "id": ids["Confirm plan"]}},
        {"thought": "done", "action": {"tool": "done"}},
    ])
    prompts: list[str] = []

    def respond(system: str, user: str) -> str:
        prompts.append(user)
        return json.dumps(next(replies))

    wf = DiscoveredWorkflow(id="w1", name="Choose a plan", goal="Confirm the premium plan", state="S1",
                            start_url=get_settings().bench_origin + "/sites/t4-fixtures/same-names", steps=[])
    reh = await rehearse(LLMClient(MockProvider(respond)), wf, "/sites/", vision=False)
    assert reh.completed, reh.reason
    assert "Choose a plan." in prompts[1]  # the effect of the failed submission (the error text) was shown
    assert [(s.action, s.target, s.context) for s in reh.steps] == [("activate", "Select", "Premium"),
                                                                     ("activate", "Confirm plan", None)]
    rep = await _diff("/sites/t4-fixtures/same-names", reh.steps)
    assert rep.verdict == "no_barrier" and rep.keyboard.submissions[0]["body"]["fields"]["plan"] == "Premium"


@pytest.mark.browser
async def test_operator_refuses_invalid_actions_and_never_claims_completion_without_a_submission(bench_server, browser_manager) -> None:
    replies = iter([
        {"action": {"tool": "navigate", "url": "http://evil.example"}},
        {"action": {"tool": "click", "id": 999}},
        {"action": {"tool": "done"}},
        {"action": {"tool": "give_up", "reason": "test"}},
    ])
    wf = DiscoveredWorkflow(id="w2", name="Months", goal="Rent a locker", state="S1",
                            start_url=get_settings().bench_origin + "/sites/t4-fixtures/stepper", steps=[])
    reh = await rehearse(LLMClient(MockProvider(lambda s, u: json.dumps(next(replies)))), wf, "/sites/", vision=False)
    assert not reh.completed and reh.steps == []
    assert [t.status for t in reh.turns] == ["refused", "refused", "refused", "info"]


@pytest.mark.browser
async def test_operator_does_not_turn_an_alternative_route_into_this_pages_plan(bench_server, browser_manager) -> None:
    ids = await _ids("/sites/t4-fixtures/reroute")
    # After entering data here, a link to another page is refused (it is another route, tested separately).
    replies = iter([
        {"action": {"tool": "fill", "id": ids["Name"], "text": "Ada Test"}},
        {"action": {"tool": "click", "id": ids["Use the plain form instead"]}},
        {"action": {"tool": "give_up", "reason": "drawing unusable"}},
    ])
    wf = DiscoveredWorkflow(id="w3", name="Request", goal="Send a request", state="S1",
                            start_url=get_settings().bench_origin + "/sites/t4-fixtures/reroute", steps=[])
    reh = await rehearse(LLMClient(MockProvider(lambda s, u: json.dumps(next(replies)))), wf, "/sites/", vision=False)
    assert [t.status for t in reh.turns] == ["ok", "refused", "info"] and "another route" in reh.turns[1].message
    assert not reh.completed
    # A button that navigates away is not a link, so it runs; finishing over there is recorded as a reroute and is not
    # used as this page's plan.
    replies2 = iter([
        {"action": {"tool": "fill", "id": ids["Name"], "text": "Ada Test"}},
        {"action": {"tool": "click", "id": ids["Switch to the plain form"]}},
        {"action": {"tool": "click", "id": 3}},  # "Send plain request" on the other page (name, side, submit)
        {"action": {"tool": "done"}},
    ])
    reh2 = await rehearse(LLMClient(MockProvider(lambda s, u: json.dumps(next(replies2)))), wf, "/sites/", vision=False)
    assert reh2.rerouted == "/sites/t4-fixtures/reroute-alt" and not reh2.completed, reh2.reason


def test_alternative_gets_the_value_a_slider_reached_not_the_instruction() -> None:
    from accesspath.explore.alternatives import carry_values

    blocked = DiscoveredWorkflow(id="b", name="n", goal="g", state="S", start_url="http://x/", steps=[
        TaskStep(action="set_range", target="Service depth", value="max", effect={"target": "Service depth", "value": "Complete"}),
        TaskStep(action="set_range", target="Speed", value="max")])
    alt = DiscoveredWorkflow(id="a", name="n", goal="g", state="S", start_url="http://x/", steps=[
        TaskStep(action="select", target="Service depth", value="Standard"), TaskStep(action="select", target="Speed", value="Fast")])
    out = carry_values(blocked, alt)
    assert [s.value for s in out.steps] == ["Complete", "Fast"]


@pytest.mark.browser
async def test_value_set_only_through_a_pointer_revealed_picker_is_a_barrier(bench_server, browser_manager) -> None:
    # A rehearsal-style plan: open the picker, click a day (the step records which field it set). On the read-only
    # field whose calendar opens only on click, the day never appears for the keyboard user and the field cannot be
    # typed into: a barrier. Where the picker is keyboard-operable, the same kind of plan passes.
    def plan(opener: str, field: str) -> list[TaskStep]:
        return [TaskStep(action="fill", target="Student first name", value="Avery"),
                TaskStep(action="fill", target="Student last name", value="Test"),
                TaskStep(action="select", target="Grade", value="Grade 3"),
                TaskStep(action="activate", target=opener),
                TaskStep(action="activate", target="24", effect={"target": field, "value": "08/24/2026"}),
                TaskStep(action="fill", target="Guardian email", value="g@example.test"),
                TaskStep(action="activate", target="Submit enrollment")]

    bad = await _diff("/sites/form-datepicker-readonly-enrollment/broken", plan("Start date", "Start date"))
    assert bad.standard.status.value == "completed", bad.standard.status_reason
    assert bad.verdict == "barrier_confirmed", bad.verdict_reason
    apg = await _diff("/sites/ok-apg-datepicker-appointment/accessible", [
        TaskStep(action="fill", target="Patient name", value="Avery Test"),
        TaskStep(action="select", target="Visit type", value="Vaccination"),
        TaskStep(action="activate", target="Choose appointment date"),
        TaskStep(action="activate", target="24", effect={"target": "Appointment date", "value": "08/24/2026"}),
        TaskStep(action="activate", target="Request appointment")])
    # The APG grid's day cells are not reached by this hand-written plan (inconclusive), but it is never a barrier.
    assert apg.standard.status.value == "completed" and apg.verdict != "barrier_confirmed", apg.verdict_reason


def _id_of(prompt: str, label: str) -> int:
    import re as _re

    m = _re.search(r"^\[(\d+)\] [^\n]*\"" + _re.escape(label) + r"[\"\s]", prompt, _re.M)
    assert m, f"{label!r} not in the control list"
    return int(m.group(1))


@pytest.mark.browser
async def test_operator_compiles_a_calendar_pick_into_a_date_step(bench_server, browser_manager) -> None:
    async def run(path: str, script: list[tuple[str, str, str | None]]):
        it = iter(script)

        def respond(system: str, user: str) -> str:
            tool, label, text = next(it, ("done", "", None))
            if tool == "done":
                return json.dumps({"action": {"tool": "done"}})
            act = {"tool": tool, "id": _id_of(user, label)}
            if tool == "fill":
                act["text"] = text
            if tool == "select":
                act["option"] = text
            return json.dumps({"action": act})

        wf = DiscoveredWorkflow(id="w4", name="Date", goal="g", state="S1", start_url=get_settings().bench_origin + path, steps=[])
        return await rehearse(LLMClient(MockProvider(respond)), wf, "/sites/", vision=False)

    apg = await run("/sites/ok-apg-datepicker-appointment/accessible", [
        ("fill", "Patient name", "Avery Test"), ("select", "Visit type", "Vaccination"),
        ("click", "Choose appointment date", None), ("click", "August 24, 2026", None), ("click", "Request appointment", None)])
    assert apg.completed, apg.reason
    assert ("set_date", "Appointment date") in [(st.action, st.target) for st in apg.steps]
    assert "Choose appointment date" not in [st.target for st in apg.steps]
    rep = await _diff("/sites/ok-apg-datepicker-appointment/accessible", apg.steps)
    assert rep.verdict == "no_barrier", rep.verdict_reason
    bad = await run("/sites/form-datepicker-readonly-enrollment/broken", [
        ("fill", "Student first name", "Avery"), ("fill", "Student last name", "Test"), ("select", "Grade", "Grade 3"),
        ("click", "Start date", None), ("click", "24", None), ("fill", "Guardian email", "g@example.test"),
        ("click", "Submit enrollment", None)])
    assert bad.completed, bad.reason
    rep = await _diff("/sites/form-datepicker-readonly-enrollment/broken", bad.steps)
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


def test_a_clicked_radio_compiles_to_a_choice_in_its_group() -> None:
    op = Operator(LLMClient(MockProvider([])), DiscoveredWorkflow(id="w", name="n", goal="g", state="S", start_url="http://x/", steps=[]), "/sites/")
    a = D("a", tag="div", role="radio", name="9:00 AM", group_label="Appointment time")
    b = D("b", tag="div", role="radio", name="9:45 AM", group_label="Appointment time")
    step, _ = op._to_step("click", {"id": 1}, a, [a, b], [a, b])
    assert step is not None and (step.action, step.target, step.value) == ("choose", "Appointment time", "9:00 AM")


@pytest.mark.browser
@pytest.mark.parametrize("path,verdict", [
    # APG combobox: focus stays in the input; ArrowDown moves aria-activedescendant, Enter selects.
    ("/sites/ok-apg-combobox-course/accessible", "no_barrier"),
    # Options respond only to a mouse click; ArrowDown does nothing.
    ("/sites/t4-fixtures/combo-mouse", "barrier_confirmed"),
])
async def test_option_in_a_combobox_popup_is_reached_with_arrow_keys(bench_server, browser_manager, path, verdict) -> None:
    steps = [TaskStep(action="fill", target="Course", value="Introduction to Statistics"),
             TaskStep(action="activate", target="Introduction to Statistics")]
    if "apg" in path:
        steps.append(TaskStep(action="select", target="Term", value="Fall 2026"))
    steps.append(TaskStep(action="activate", target="Register for course"))
    rep = await _diff(path, steps)
    assert rep.standard.status.value == "completed"
    assert rep.verdict == verdict, rep.verdict_reason
    if verdict == "no_barrier":
        assert rep.keyboard.submissions[0]["body"]["fields"]["course"] == "Introduction to Statistics"


@pytest.mark.browser
@pytest.mark.parametrize("path,steps,spec", [
    # Select buttons shown only by ".tile:hover button": the tile opens when focus enters it.
    ("/sites/t4-fixtures/hover-select",
     [TaskStep(action="activate", target="Wheels"), TaskStep(action="activate", target="Select", context="Wheels"),
      TaskStep(action="activate", target="Submit claim")],
     {"transform": "open_on_focus", "selector": ".tile", "params": {"trigger_selector": "strong"}}),
    # A slider set only by pressing on its track.
    ("/sites/t4-fixtures/rail-slider",
     [TaskStep(action="set_range", target="Brightness", value="max"), TaskStep(action="activate", target="Save")],
     {"transform": "slider_keys", "selector": "#thumb", "params": {}}),
    # The model sometimes names the handle as the track: the handle's parent is used instead.
    ("/sites/t4-fixtures/rail-slider",
     [TaskStep(action="set_range", target="Brightness", value="max"), TaskStep(action="activate", target="Save")],
     {"transform": "slider_keys", "selector": "#thumb", "params": {"track_selector": "#thumb", "steps": "4"}}),
    # A Tab trap inside a same-origin iframe, addressed through the frame.
    ("/sites/t4-fixtures/iframe-trap",
     [TaskStep(action="fill", target="Name", value="Jo"), TaskStep(action="activate", target="Tue"),
      TaskStep(action="fill", target="Note", value="none"), TaskStep(action="activate", target="Book day")],
     {"transform": "release_focus_trap", "selector": "#days >>> .days", "params": {}}),
])
async def test_overlay_repairs_hover_tiles_track_sliders_and_framed_traps(bench_server, browser_manager, path, steps, spec) -> None:
    from accesspath.repair.transforms import overlay_script

    before = await _diff(path, steps)
    assert before.verdict == "barrier_confirmed", before.verdict_reason
    from accesspath.models import CompletionCondition, TaskDefinition
    from accesspath.orchestrator import new_run_id, run_differential

    task = TaskDefinition(id="p4", title="t", objective="t", start_url=get_settings().bench_origin + path, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    after = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script([spec])])
    assert after.verdict == "no_barrier", after.verdict_reason
    assert after.keyboard.submissions[0]["body"]["fields"] == after.standard.submissions[0]["body"]["fields"]


@pytest.mark.browser
async def test_a_repair_that_completes_the_task_with_a_different_choice_is_not_verified(bench_server, browser_manager) -> None:
    # Enter on the "repaired" canvas clicks its centre (East); the user chose West. Both agents complete the task, but
    # the keyboard user cannot make the same choice: the repair made the test pass and removed the functionality.
    from accesspath.analysis.retest import compare
    from accesspath.models import CompletionCondition, TaskDefinition
    from accesspath.orchestrator import new_run_id, run_differential
    from accesspath.repair.transforms import overlay_script

    def task() -> TaskDefinition:
        return TaskDefinition(id="p4", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t4-fixtures/canvas",
                              steps=[TaskStep(action="point", target="Lot drawing", value="0.15,0.5"),
                                     TaskStep(action="activate", target="File request")],
                              allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                              max_duration_s=90, visual_labels={"#c": "Lot drawing"})

    before = await run_differential(task(), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    repeat = await run_differential(task(), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert before.verdict == repeat.verdict == "barrier_confirmed"
    repaired = await run_differential(task(), run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                      init_scripts=[overlay_script([{"transform": "make_button", "selector": "#c", "params": {"label": "Lot drawing"}}])])
    assert repaired.verdict == "no_barrier"  # the superficial pass
    assert repaired.standard.submissions[-1]["body"]["fields"]["side"] == "West"
    assert repaired.keyboard.submissions[-1]["body"]["fields"]["side"] == "East"
    comp = compare(before, repeat, repaired)
    assert comp["outcome_preserved"] is False and comp["verified_fix"] is False
    assert "different result" in comp["summary"]


@pytest.mark.parametrize("own_run_verifies", [True, False])
async def test_a_fix_verified_for_another_task_on_the_page_counts_only_after_this_tasks_own_run(monkeypatch, own_run_verifies) -> None:
    from types import SimpleNamespace

    from accesspath.repair import sandbox

    calls: list[str] = []

    async def fake_verify(pipe, r, wf, specs, label, passing, workflows, entry):
        calls.append(label)
        entry.update({"run_id": f"run-{label}", "verdict": "no_barrier" if own_run_verifies else "barrier_confirmed",
                      "comparison": {}, "regression_sweep": [], "verified": own_run_verifies})
        return own_run_verifies, SimpleNamespace(run_id=f"run-{label}", verdict=entry["verdict"], verdict_reason="r")

    class NoAI:
        async def ask_json(self, *a, **k):
            from accesspath.llm.client import LLMError
            calls.append("ai")
            raise LLMError("no model in this test")

    monkeypatch.setattr(sandbox, "_verify_specs", fake_verify)
    monkeypatch.setattr(sandbox, "_evidence_prompt", lambda r, feedback: ("evidence", []))
    spec = {"transform": "make_button", "selector": "#plus", "params": {}}
    page = "http://127.0.0.1/sites/x/lockers"
    tall = {"workflow": {"id": "w1", "name": "Rent a tall locker", "start_url": page}, "verdict": "barrier_confirmed",
            "repair": {"verified": True, "spec": spec, "specs": [spec], "source_patch": "use a button"}}
    medium = {"workflow": {"id": "w2", "name": "Rent a medium locker", "start_url": page}, "verdict": "barrier_confirmed",
              "run_id": "r2", "_report": None}
    pipe = SimpleNamespace(cancel=SimpleNamespace(cancelled=False), client=NoAI())
    rec = await sandbox.repair_workflow(pipe, medium, [tall, medium], {"w2": SimpleNamespace(name="Rent a medium locker")})
    assert calls[0].startswith("reuse")              # tried first, as this task's own sandbox run
    assert rec["attempts"][0]["reused_from"] == "Rent a tall locker"
    if own_run_verifies:
        assert rec["verified"] and rec["reused_from"] == "Rent a tall locker" and "ai" not in calls
        assert rec["after_run_id"] == rec["attempts"][0]["run_id"]
    else:
        assert not rec["verified"] and "ai" in calls      # not marked repaired; the AI is asked next


@pytest.mark.browser
async def test_repair_prompt_states_hover_evidence_and_the_mouse_users_steps(bench_server, browser_manager) -> None:
    from accesspath.repair.sandbox import _evidence_prompt

    steps = [TaskStep(action="activate", target="Wheels"), TaskStep(action="activate", target="Select", context="Wheels"),
             TaskStep(action="activate", target="Submit claim")]
    rep = await _diff("/sites/t4-fixtures/hover-select", steps)
    assert rep.verdict == "barrier_confirmed"
    prompt, _ = _evidence_prompt({"_report": rep, "workflow": {"name": "Claim", "steps": [s.model_dump() for s in steps]}}, [])
    assert "ancestor shows or hides content on mouse hover" in prompt
    assert "1. activate 'Wheels'; 2. activate 'Select'" in prompt
