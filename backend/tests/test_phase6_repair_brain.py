"""Phase 6, run 6 residue: the repair loop reasons about what failed (repair/sandbox.py), a repaired page is tested by
its outcome (the AI keyboard user, keys only), and a
click that lands on the control beside its target is recorded as operating that control (agents/standard.py,
explore/operator.py), and click-only items of a scrolling list get a keyboard-group candidate. Unit tests use scripted
stand-ins for the sandbox runs and the model; browser tests use benchmark/sites/t6-repair-fixtures/ (meter-log,
order-table, live-board) and t6-nearmiss/room-counts."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from accesspath.browser.executor import CancelToken
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential
from accesspath.repair import sandbox
from accesspath.repair.transforms import overlay_script

KNOB_DRAG = {"transform": "keyboard_drag", "selector": "#knob", "params": {"target_selector": "#decide > span"}}
KNOB_SLIDER = {"transform": "slider_keys", "selector": "#knob", "params": {}}
FIELD = {"transform": "release_refocus", "selector": "#desc", "params": {}}


def _trace(fail_at: int | None, n: int = 5):
    steps = [SimpleNamespace(index=i, status="failed" if i == fail_at else ("ok" if fail_at is None or i < fail_at else "skipped"),
                             step=TaskStep(action="activate", target=f"step {i}"), evidence={}) for i in range(n)]
    return SimpleNamespace(steps=steps)


class Script:
    def __init__(self, answers):
        self.answers, self.prompts = list(answers), []

    async def ask_json(self, kind, system, prompt, **kw):
        self.prompts.append(prompt)
        if not self.answers:
            from accesspath.llm.base import LLMError
            raise LLMError("no more answers")
        return self.answers.pop(0), None


def _setup(monkeypatch, verify):
    monkeypatch.setattr(sandbox, "_verify_specs", verify)
    monkeypatch.setattr(sandbox, "_evidence_prompt", lambda r, feedback: ("evidence\n" + "\n".join(feedback), []))

    async def none_list(*a):
        return []

    async def none(*a):
        return None

    async def rel(url, selector, anchors, allowed, prefix, params=None):
        return {"count": 1, "anchors": 0, "related": False, "params": {k: 1 for k in (params or {})}}

    async def probe(*a):
        return []

    monkeypatch.setattr(sandbox, "_candidates", none_list)
    monkeypatch.setattr(sandbox, "_twin_candidate", none)
    monkeypatch.setattr(sandbox, "_relation", rel)
    monkeypatch.setattr(sandbox, "_probe_after_steps", probe)


def _r():
    return {"workflow": {"id": "w", "name": "Approve", "start_url": "http://127.0.0.1/x"}, "verdict": "barrier_confirmed",
            "run_id": "r0", "_report": SimpleNamespace(keyboard=_trace(1), standard=_trace(None), findings=[])}


def _verifier(runs: list, works):
    async def verify(pipe, r, wf, specs, label, passing, workflows, entry):
        runs.append(specs)
        ok = works(specs)
        rep = SimpleNamespace(run_id=f"run{len(runs)}", verdict="no_barrier" if ok else "barrier_confirmed",
                              verdict_reason="the knob does not respond to keys", keyboard=_trace(None if ok else 1))
        entry.update({"run_id": rep.run_id, "verdict": rep.verdict, "comparison": {}, "regression_sweep": [], "verified": ok})
        return ok, rep
    return verify


def _pipe(model, strong=None):
    return SimpleNamespace(cancel=CancelToken(), prefix="/sites/", client=model, strong_client=lambda: strong)


async def test_a_transform_that_changed_nothing_is_left_out_when_the_model_brings_it_back(monkeypatch) -> None:
    runs: list = []
    _setup(monkeypatch, _verifier(runs, lambda specs: specs == [KNOB_SLIDER]))
    model = Script([KNOB_DRAG, {**KNOB_DRAG, "also": [KNOB_SLIDER]}])
    rec = await sandbox.repair_workflow(_pipe(model), _r(), [], {"w": SimpleNamespace(start_url="http://127.0.0.1/x")})
    # The drag did nothing (same failing step); the slider is tried WITHOUT it, and verifies alone.
    assert runs == [[KNOB_DRAG], [KNOB_SLIDER]], runs
    assert rec["verified"] and rec["attempts"][1]["isolated_from"] == [KNOB_DRAG]
    assert "NO PROGRESS" in model.prompts[1] and "do not include these again" in model.prompts[1]


async def test_the_combination_is_still_tried_when_the_new_transform_alone_fails(monkeypatch) -> None:
    runs: list = []
    _setup(monkeypatch, _verifier(runs, lambda specs: specs == [KNOB_DRAG, KNOB_SLIDER]))
    model = Script([KNOB_DRAG, {**KNOB_DRAG, "also": [KNOB_SLIDER]}])
    rec = await sandbox.repair_workflow(_pipe(model), _r(), [], {"w": SimpleNamespace(start_url="http://127.0.0.1/x")})
    assert runs == [[KNOB_DRAG], [KNOB_SLIDER], [KNOB_DRAG, KNOB_SLIDER]], runs
    assert rec["verified"] and rec["attempts"][2]["origin"] == "model:combined"


async def test_a_proposal_of_only_failed_transforms_is_not_run_and_the_model_is_told_what_happened(monkeypatch) -> None:
    runs: list = []
    _setup(monkeypatch, _verifier(runs, lambda specs: specs == [KNOB_SLIDER]))
    model = Script([KNOB_DRAG, KNOB_DRAG, KNOB_SLIDER])
    rec = await sandbox.repair_workflow(_pipe(model), _r(), [], {"w": SimpleNamespace(start_url="http://127.0.0.1/x")})
    assert runs == [[KNOB_DRAG], [KNOB_SLIDER]], runs
    assert rec["verified"] and "already ran without effect" in rec["attempts"][1]["error"]
    assert "keyboard user still failed at step 2" in model.prompts[2] and "Do not propose them again" in model.prompts[2]


async def test_after_any_failed_proposal_the_stronger_model_proposes(monkeypatch) -> None:
    runs: list = []
    _setup(monkeypatch, _verifier(runs, lambda specs: specs == [KNOB_SLIDER]))
    weak = Script([KNOB_DRAG, KNOB_DRAG, KNOB_DRAG])  # would repeat itself forever
    strong = Script([KNOB_DRAG, KNOB_SLIDER])
    rec = await sandbox.repair_workflow(_pipe(weak, strong), _r(), [], {"w": SimpleNamespace(start_url="http://127.0.0.1/x")})
    # One call to the default model; its proposal failed, so every later proposal comes from the stronger model, which
    # sees why its own repeat was not run.
    assert len(weak.prompts) == 1 and len(strong.prompts) == 2
    assert [a.get("model") for a in rec["attempts"]] == ["default", "escalation", "escalation"]
    assert rec["verified"] and runs == [[KNOB_DRAG], [KNOB_SLIDER]]
    assert "changed nothing" in strong.prompts[1]


# ================================================================= the outcome test of a repair (AI keyboard user)

def _std(fields, completed=True):
    return SimpleNamespace(status=SimpleNamespace(value="completed" if completed else "failed"),
                           submissions=[{"body": {"fields": fields}}] if fields else [])


def _ai_pipe(result, called: list):
    async def ai(wf, report, init_scripts=None):
        called.append(init_scripts)
        return result
    return SimpleNamespace(cancel=CancelToken(), opt=SimpleNamespace(ai_keyboard=True), over_cost=lambda: False, _ai_keyboard=ai)


@pytest.mark.parametrize("before,std_after,ai_result,expect", [
    # The AI keyboard user failed on the page without the repair and reaches the mouse user's outcome with it: verified.
    ({"same_outcome": False, "reason": "gave up"}, {"band": "20k-35k"}, {"same_outcome": True}, True),
    # It succeeds with the repair but never tried without it: no comparison, not verified this way.
    (None, {"band": "20k-35k"}, {"same_outcome": True}, False),
    # It already succeeded WITHOUT the repair: the repair is not what made the difference.
    ({"same_outcome": True}, {"band": "20k-35k"}, {"same_outcome": True}, False),
    # The repair changed what the mouse user ends with: not the same task.
    ({"same_outcome": False, "reason": "gave up"}, {"band": "35k-50k"}, {"same_outcome": True}, False),
    # It tries and fails with the repair too.
    ({"same_outcome": False, "reason": "gave up"}, {"band": "20k-35k"}, {"same_outcome": False}, False),
])
async def test_a_repair_is_verified_by_its_outcome_only_with_a_before_and_after_comparison(before, std_after, ai_result, expect) -> None:
    called: list = []
    r = {"keyboard_ai": before, "_report": SimpleNamespace(standard=_std({"band": "20k-35k"}))}
    entry: dict = {}
    got = await sandbox._ai_verifies(_ai_pipe(ai_result, called), r, None, SimpleNamespace(standard=_std(std_after)), "OVERLAY", entry)
    assert got is expect
    if called:
        assert called == [["OVERLAY"]]  # the AI keyboard user works the REPAIRED page
    assert (entry.get("verified_by") == "ai_keyboard_user") is expect


# ================================================================= a scrolling list of click-only items: one keyboard group

def _task(path: str, steps: list[TaskStep]) -> TaskDefinition:
    return TaskDefinition(id="p6b", title="t", objective="t", start_url=get_settings().bench_origin + path, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)


A = lambda t, **kw: TaskStep(action="activate", target=t, **kw)  # noqa: E731
F = lambda t, v: TaskStep(action="fill", target=t, value=v)  # noqa: E731


@pytest.mark.browser
@pytest.mark.parametrize("path,steps,want_spec,want", [
    # A long virtual list of rows (divs with a class) redrawn on every scroll and pick.
    ("/sites/t6-repair-fixtures/meter-log", [A("M-89991"), TaskStep(action="select", target="Why is it wrong?", value="Too high"),
                                             A("Send query")],
     {"transform": "roving_group", "selector": "#vp", "params": {"item_selector": "div.rd"}}, {"reading": "M-89991", "why": "Too high"}),
    # A table body (rows told apart by a data attribute) rebuilt from scratch whenever its wrapper scrolls.
    ("/sites/t6-repair-fixtures/order-table", [A("OR-7002 Rug"), F("Reason for return", "Too big"), A("Start return")],
     {"transform": "roving_group", "selector": "#tb", "params": {"item_selector": "tr[data-o]"}}, {"order": "OR-7002", "reason": "Too big"}),
])
async def test_click_only_items_of_a_scrolling_list_get_a_keyboard_group_candidate_that_verifies(
        bench_server, browser_manager, path, steps, want_spec, want) -> None:
    from accesspath.analysis.retest import _outcome

    task = _task(path, steps)
    before = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert before.verdict == "barrier_confirmed", before.verdict_reason
    wf = SimpleNamespace(start_url=task.start_url, to_task=lambda prefix, **kw: task)
    pipe = SimpleNamespace(cancel=CancelToken(), prefix="/sites/")
    cands = await sandbox._candidates(pipe, {"_report": before}, wf)
    got = next(c for c in cands if c["origin"] == "candidate:list-group")
    assert got["specs"] == [want_spec], got
    after = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script(got["specs"])])
    assert after.verdict == "no_barrier", after.verdict_reason
    assert _outcome(after.keyboard) == {k: v.casefold() for k, v in want.items()}


@pytest.mark.browser
async def test_a_short_list_that_does_not_scroll_gets_no_group_candidate(bench_server, browser_manager) -> None:
    task = _task("/sites/t6-repair-fixtures/live-board", [A("08:25 to Brook End"), F("Passenger name", "Kim Test"), A("Reserve seat")])
    before = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert before.verdict == "barrier_confirmed", before.verdict_reason
    wf = SimpleNamespace(start_url=task.start_url, to_task=lambda prefix, **kw: task)
    cands = await sandbox._candidates(SimpleNamespace(cancel=CancelToken(), prefix="/sites/"), {"_report": before}, wf)
    assert not any(c["origin"] == "candidate:list-group" for c in cands)


# ================================================================= a click that lands on the control beside its target

@pytest.mark.browser
async def test_a_click_on_the_edge_of_a_number_is_recorded_as_operating_the_control_beside_it(bench_server, browser_manager) -> None:
    from accesspath.explore.operator import landed_step

    pt = TaskStep(action="point", target="0", value="1.000,0.500", anchor="#c-twin > b")
    task = _task("/sites/t6-nearmiss/room-counts", [pt, A("Hold rooms")])
    rep = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    std = rep.standard.steps[0]
    land = std.evidence.get("landed_on")
    assert std.status == "ok" and land and land["fp"] == "#c-twin > i:nth-of-type(2)" and land["text"] == "+", std.evidence
    # The repair sees the control the mouse user really operated, among the route's controls.
    path = sandbox._mouse_path(rep)
    assert any(c["fp"] == land["fp"] and c.get("landed") and c["pointer_only"] for c in path), path
    # The plan names that control, anchored to it: both agents then aim at the "+" itself.
    step = landed_step(pt, std, "b")
    assert step == TaskStep(action="activate", target="+", anchor="#c-twin > i:nth-of-type(2)")
    assert landed_step(pt, std, "canvas") is None  # a picture keeps its point
    fixed = _task("/sites/t6-nearmiss/room-counts", [step, A("Hold rooms")])
    blocked = await run_differential(fixed, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert blocked.verdict == "barrier_confirmed"
    repaired = await run_differential(fixed, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                      init_scripts=[overlay_script([{"transform": "make_button", "selector": ".ctr > i", "params": {}}])])
    assert repaired.verdict == "no_barrier", repaired.verdict_reason


# ================================================================= a morning time in a 12-hour time field

@pytest.mark.browser
@pytest.mark.parametrize("path,steps,want", [
    ("/sites/t6-time/pickup", [F("Pickup time", "09:30"), A("Confirm pickup")], {"time": "09:30"}),
    ("/sites/t6-time/shift", [F("Start", "07:45"), F("End", "16:15"), A("Log shift")], {"start": "07:45", "end": "16:15"}),
])
async def test_both_agents_set_a_morning_time_in_a_native_time_field(bench_server, browser_manager, path, steps, want) -> None:
    from accesspath.analysis.retest import _outcome

    rep = await run_differential(_task(path, steps), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.standard) == want and _outcome(rep.keyboard) == want


# ---------------------------------------------------------- a range dragged from the middle of the whole control

SPANS = {
    # A horizontal band of unnamed half-hour cells read on mouse events (as on dev5 h4-council hall-hire, run 7): the
    # mouse user pressed at the middle of the band and released at the left edge of its 3rd cell.
    "span-hours": (TaskStep(action="drag", target="Hours", value="drop area @ 0.000,0.500", anchor="#band",
                            value_anchor="#band > div:nth-of-type(3)"), "Book studio", {"#band": "Hours"},
                   {"transform": "range_drag", "selector": "#band .q", "params": {}}),
    # A vertical list of unnamed hour slots (times in a separate column) read on pointer events: pressed at the middle,
    # released at the top of the 3rd slot.
    "span-column": (TaskStep(action="drag", target="Desk day plan", value="drop area @ 0.500,0.000", anchor="#day",
                             value_anchor="#day > li:nth-of-type(3)"), "Reserve desk", {"#day": "Desk day plan"},
                    {"transform": "range_drag", "selector": "#day li", "params": {}}),
}


@pytest.mark.parametrize("name", sorted(SPANS))
async def test_a_range_dragged_from_the_middle_of_the_control_is_replayed_between_the_same_parts(bench_server, browser_manager, name) -> None:
    """The keyboard user marks the range on the parts under the mouse user's press (the control's middle) and release
    (the drop point in a part): with the range repair the outcome is the mouse user's own, not another range."""
    from accesspath.analysis.retest import outcome_preserved

    drag, submit, labels, spec = SPANS[name]
    task = TaskDefinition(id="p6s", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-repair-fixtures/" + name,
                          steps=[drag, TaskStep(action="activate", target=submit)], visual_labels=labels,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=120)
    base = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert base.verdict == "barrier_confirmed", base.verdict_reason
    fixed = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script([spec])])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True


# ================================================================= the regression sweep judges a workflow as it passed

@pytest.mark.parametrize("before,mouse_done,ai_result,regressed,asked", [
    # Passed only through the AI keyboard user; the scripted agent fails again, the AI user still reaches the outcome.
    ({"same_outcome": True}, True, {"same_outcome": True, "run_id": "k1"}, False, True),
    # Same, but with the repair the AI user no longer reaches the outcome: a real regression.
    ({"same_outcome": True}, True, {"same_outcome": False, "reason": "gave up"}, True, True),
    # Passed with the scripted keyboard agent: its failure now is a regression; nobody else is asked.
    (None, True, {"same_outcome": True}, True, False),
    ({"same_outcome": False}, True, {"same_outcome": True}, True, False),
    # The mouse user's own run broke with the repair: a regression whoever judges the keyboard side.
    ({"same_outcome": True}, False, {"same_outcome": True}, True, False),
])
async def test_a_swept_workflow_is_judged_as_it_was_when_it_passed(before, mouse_done, ai_result, regressed, asked) -> None:
    called: list = []
    item = {"workflow": "spa", "verdict": "barrier_confirmed", "regressed": True}
    rep = SimpleNamespace(standard=_std({"t": "wrap"}, completed=mouse_done))
    await sandbox._sweep_as_judged(_ai_pipe(ai_result, called), {"keyboard_ai": before}, None, rep, "OVERLAY", item)
    assert item["regressed"] is regressed
    assert called == ([["OVERLAY"]] if asked else [])  # the AI keyboard user works the page WITH the repair
    assert (item.get("verified_by") == "ai_keyboard_user") is (not regressed)


async def test_the_sweep_does_not_count_an_ai_passed_workflow_as_broken_by_an_unrelated_repair(monkeypatch) -> None:
    """dev6 run 8 (hotel): five repairs verified for their own task were refused because the sweep re-ran a spa variant
    that had passed only through the AI keyboard user, with the scripted agent alone."""
    called: list = []
    pipe = _ai_pipe({"same_outcome": True, "run_id": "k2"}, called)
    fixed = SimpleNamespace(run_id="fix", verdict="no_barrier", verdict_reason="ok", standard=_std({"x": "1"}))
    swept = SimpleNamespace(run_id="sw", verdict="barrier_confirmed", verdict_reason="arrow", standard=_std({"t": "wrap"}))

    async def differential(wf, label, init_scripts=None, screenshots=None):
        return fixed if label.startswith("repair") else swept

    pipe._differential = differential
    monkeypatch.setattr(sandbox, "compare", lambda *a: {"verified_fix": True})
    wf = SimpleNamespace(visual_labels={}, name="Search rooms")
    other = {"workflow": {"id": "o"}, "keyboard_ai": {"same_outcome": True}}
    entry: dict = {}
    ok, _ = await sandbox._verify_specs(pipe, {"_report": None}, wf, [KNOB_SLIDER], "1", [other],
                                        {"o": SimpleNamespace(name="Spa (another kind)")}, entry)
    assert ok and entry["regression_sweep"][0]["regressed"] is False
    assert len(called) == 1 and called[0] and "OVERLAY" not in called[0]  # the real overlay of this repair
