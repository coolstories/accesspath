"""Phase 6: the full gesture vocabulary. A mouse user's right-click (context menu) and double-click are plan steps
(`activate` with value "context menu" / "double click"); the keyboard user opens the same context menu with Shift+F10
or the ContextMenu key on the focused element (desktop browser behaviour, restored for headless Chromium by the
executor). Fixtures: benchmark/sites/t6-gestures/ (test-only)."""

from __future__ import annotations

import pytest

from accesspath.agents.base import gesture_of
from accesspath.analysis.retest import _outcome
from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, PolicyViolation
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, MouseClick, PressKey, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential

B = "/sites/t6-gestures/"


def A(target: str, value: str | None = None) -> TaskStep:
    return TaskStep(action="activate", target=target, value=value)


async def diff(name: str, steps: list[TaskStep]):
    task = TaskDefinition(id="p6g", title="t", objective="t", start_url=get_settings().bench_origin + B + name, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")


def test_gesture_is_read_from_activate_values_only() -> None:
    assert gesture_of(A("Row", "context menu")) == "context"
    assert gesture_of(A("Row", "Right-click")) == "context"
    assert gesture_of(A("Row", "double click")) == "double"
    assert gesture_of(A("Row")) is None
    assert gesture_of(TaskStep(action="fill", target="Row", value="context menu")) is None


def test_keyboard_policy_allows_context_menu_keys_but_never_the_mouse() -> None:
    KEYBOARD_ONLY_POLICY.check(PressKey(key="Shift+F10"))
    KEYBOARD_ONLY_POLICY.check(PressKey(key="ContextMenu"))
    with pytest.raises(PolicyViolation):
        KEYBOARD_ONLY_POLICY.check(MouseClick(x=1, y=1, button="right"))


@pytest.mark.browser
async def test_context_menu_on_focusable_rows_is_keyboard_operable(bench_server, browser_manager) -> None:
    rep = await diff("ctx-rows-focusable", [A("photo.png", "context menu"), A("Archive")])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.standard) == _outcome(rep.keyboard) == {"file": "photo.png", "action": "archive"}


@pytest.mark.browser
async def test_context_menu_with_an_arrow_key_menu_is_keyboard_operable(bench_server, browser_manager) -> None:
    rep = await diff("ctx-cards-menu", [A("Yoga, Wednesday", "context menu"), A("Cancel booking")])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.keyboard) == {"booking": "yoga", "action": "cancel"}


@pytest.mark.browser
async def test_context_menu_on_rows_that_cannot_take_focus_is_a_barrier(bench_server, browser_manager) -> None:
    rep = await diff("ctx-table-rows", [A("Work", "context menu"), A("Remove")])
    assert _outcome(rep.standard) == {"address": "work", "action": "remove"}
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    assert rep.keyboard.steps[0].status == "failed"


# ---------------------------------------------------------------- drops whose position is the choice (a pin on a map)

def test_drop_point_is_read_from_the_drag_value() -> None:
    from accesspath.agents.base import drop_point

    assert drop_point("Park map @ 0.375,0.500") == ("Park map", 0.375, 0.5)
    assert drop_point("Bin") == ("Bin", None, None)
    assert drop_point("Grid @ 1.5,0.2") == ("Grid @ 1.5,0.2", None, None)  # outside the destination: not a position


@pytest.mark.browser
@pytest.mark.parametrize("spot,square", [("0.375,0.500", "B2"), ("0.875,0.167", "D1")])
async def test_the_drop_position_decides_the_outcome_and_a_pin_only_map_is_a_barrier(bench_server, browser_manager, spot, square) -> None:
    rep = await diff("pin-grid-blocked", [TaskStep(action="drag", target="Pin", value=f"Park map @ {spot}"), A("Send suggestion")])
    assert _outcome(rep.standard) == {"square": square.lower()}
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    assert rep.keyboard.steps[0].status == "failed" and rep.keyboard.steps[0].failure_kind == "unreachable"


@pytest.mark.browser
async def test_a_map_with_a_square_list_is_keyboard_operable(bench_server, browser_manager) -> None:
    rep = await diff("pin-grid-passable", [TaskStep(action="select", target="Or choose a square", value="B2"), A("Send suggestion")])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.keyboard) == {"square": "b2"}


# ---------------------------------------------------------------- the keyboard user steers to the mouse user's point
# A repaired visual control announces its value range (slider_keys, pointer_grid): the keyboard user reaches the SAME
# position the mouse user clicked, so the outcome check compares like with like. Fixtures: t6-repair-fixtures/.

POINT_CASES = {
    "timeline-slot": ("0.580,0.500", "Confirm slot", {"slot": "14:00"}),
    "canvas-zones": ("0.750,0.750", "Book area", {"area": "woodland"}),
    "svg-floor": ("0.500,0.500", "Reserve desk", {"desk": "desk 2"}),
}


@pytest.mark.browser
@pytest.mark.parametrize("name", sorted(POINT_CASES))
async def test_the_keyboard_reaches_the_mouse_users_point_after_repair(bench_server, browser_manager, name) -> None:
    from accesspath.analysis.retest import outcome_preserved
    from accesspath.repair.transforms import overlay_script

    from tests.test_phase6_repairs import CASES

    spot, submit, expected = POINT_CASES[name]
    labels = {"#tl": "Timeline", "#map": "Park plan", "#floor": "Floor plan"}
    anchor = {"timeline-slot": "#tl", "canvas-zones": "#map", "svg-floor": "#floor"}[name]
    steps = [TaskStep(action="point", target=labels[anchor], value=spot, anchor=anchor), A(submit)]
    task = TaskDefinition(id="p6p", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-repair-fixtures/" + name,
                          steps=steps, visual_labels={anchor: labels[anchor]}, allowed_path_prefix="/sites/",
                          completion=CompletionCondition(submission=True), planner="ai", max_duration_s=120)
    fixed = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script(CASES[name][3])])
    assert {k: str(v).lower() for k, v in (_outcome(fixed.standard) or {}).items()} == {k: v.lower() for k, v in expected.items()}
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True
    assert any("steered" in n for n in fixed.keyboard.steps[0].notes), fixed.keyboard.steps[0].notes


@pytest.mark.browser
async def test_a_point_on_a_signature_pad_draws_a_stroke_and_the_pad_is_a_barrier_until_repaired(bench_server, browser_manager) -> None:
    from accesspath.analysis.retest import outcome_preserved
    from accesspath.repair.transforms import overlay_script

    from tests.test_phase6_repairs import CASES

    steps = [TaskStep(action="fill", target="Tenant name", value="T Test"),
             TaskStep(action="point", target="Signature pad", value="0.500,0.500", anchor="#pad"), A("Accept terms")]
    task = TaskDefinition(id="p6s", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-repair-fixtures/sign-pad",
                          steps=steps, visual_labels={"#pad": "Signature pad"}, allowed_path_prefix="/sites/",
                          completion=CompletionCondition(submission=True), planner="ai", max_duration_s=120)
    base = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert _outcome(base.standard) == {"tenant": "t test", "signed": "yes"}, [(s.status, s.message, s.notes) for s in base.standard.steps]
    assert base.verdict == "barrier_confirmed", base.verdict_reason
    fixed = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script(CASES["sign-pad"][3])])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True
