"""D-A (barrier confirmation accuracy, WS1): a keyboard "no_effect"/"value_not_set" is a confirmed barrier only with
positive evidence tying it to the control the mouse user used: keyboard focus on that control while keys were pressed,
pointer-only listeners, or the evaluator finding that control visible and not focusable by Tab. A keyboard agent that
never reached the control is a coverage failure (inconclusive), never a barrier. Pure: synthetic traces only."""

from __future__ import annotations

from typing import Any

from accesspath.analysis.differential import _confirm, analyze
from accesspath.models import (
    ActionRecord,
    AgentMode,
    ElementDescriptor,
    RunStatus,
    RunTrace,
    StepResult,
    TaskDefinition,
    TaskStep,
)

STEP = TaskStep(action="select", target="Shipping method", value="Express")


def _el(fp: str, *, tag: str = "div", role: str = "combobox", name: str = "Shipping method", **kw: Any) -> dict[str, Any]:
    return {"fp": fp, "tag": tag, "role": role, "name": name, **kw}


def _std(target: dict[str, Any], evaluator_el: dict[str, Any] | None = None) -> StepResult:
    ev: dict[str, Any] = {"page_change": ["state_hash"], "delta": [{"label": "Shipping method", "value": "Express"}]}
    if evaluator_el is not None:
        ev["evaluator"] = {"element": evaluator_el, "listeners": {"exists": True, "pointer_only": False}}
    return StepResult(index=0, step=STEP, status="ok", target=ElementDescriptor.model_validate(target), evidence=ev)


def _kb(element: dict[str, Any] | None, *, kind: str = "value_not_set", listeners: dict[str, Any] | None = None,
        evaluator_el: dict[str, Any] | None = None) -> StepResult:
    ev: dict[str, Any] = {}
    if element is not None:
        ev["element"] = element
    ev["evaluator"] = {"element": evaluator_el or {**(element or {}), "exists": True, "visible": True, "focusable_by_tab": True},
                       "listeners": listeners or {"exists": True, "pointer_only": False, "element": ["keydown"]}}
    return StepResult(index=0, step=STEP, status="failed", failure_kind=kind,  # type: ignore[arg-type]
                      message="Could not select 'Express' with the keyboard", evidence=ev)


def _actions(*moves: tuple[str, str | None]) -> list[ActionRecord]:
    """(key, focus after) pairs, all in step 0; a key of 'type:...' is typed text."""
    out = []
    for i, (key, focus) in enumerate(moves):
        action = {"kind": "type", "text": key[5:]} if key.startswith("type:") else {"kind": "press", "key": key}
        out.append(ActionRecord(seq=i + 1, t=float(i), action=action, allowed=True, step_index=0, focus_after=focus))
    return out


MOUSE_TARGET = _el("#shipping")
TABBABLE = {**MOUSE_TARGET, "exists": True, "visible": True, "focusable_by_tab": True}


def test_value_not_set_where_the_keyboard_never_focused_the_mouse_users_control_is_not_confirmed() -> None:
    std = _std(MOUSE_TARGET, TABBABLE)
    kb = _kb(_el("#country", name="Country"))
    acts = _actions(("Tab", "#name"), ("Tab", "#country"), ("ArrowDown", "#country"), ("Enter", "#country"))
    ok, conf, why = _confirm(kb, std, kb_actions=acts)
    assert not ok and conf == "low"
    assert "never reached the control the mouse user used" in why and "coverage failure" in why


def test_tabbing_past_the_mouse_users_control_without_operating_it_is_not_focus_evidence() -> None:
    std = _std(MOUSE_TARGET, TABBABLE)
    kb = _kb(_el("#country", name="Country"))
    # Focus passed over #shipping during a Tab sweep, but no key that operates a control was pressed there.
    acts = _actions(("Tab", "#shipping"), ("Tab", "#country"), ("Enter", "#country"))
    assert not _confirm(kb, std, kb_actions=acts)[0]


def test_value_not_set_with_focus_on_the_mouse_users_control_and_no_change_is_confirmed() -> None:
    std = _std(MOUSE_TARGET, TABBABLE)
    kb = _kb(_el("#shipping"))
    acts = _actions(("Tab", "#name"), ("Tab", "#shipping"), ("ArrowDown", "#shipping"), ("Enter", "#shipping"))
    ok, conf, why = _confirm(kb, std, kb_actions=acts)
    assert ok and conf == "medium" and "keyboard focus was on the control the mouse user used" in why
    # Without the trace's action record, the keyboard agent's own record of the element it reached is the evidence.
    assert _confirm(kb, std)[0]


def test_focus_inside_the_mouse_users_control_or_its_option_inside_the_focused_list_is_the_same_control() -> None:
    # The mouse clicked a card; the keyboard's Enter went to the button inside it (trace only, no element record).
    card = _std(_el("#card", role="", name="Express card"), {**_el("#card", role=""), "exists": True, "visible": True,
                                                             "focusable_by_tab": True})
    kb = _kb(None, kind="no_effect")
    assert _confirm(kb, card, kb_actions=_actions(("Tab", "#card > button"), ("Enter", "#card > button")))[0]
    # The mouse clicked an option inside the listbox the keyboard focused and pressed keys on.
    opt = _std(_el("#list > li:nth-of-type(2)", tag="li", role="option", name="Express"))
    kb2 = _kb(_el("#list", role="listbox"))
    ok, _, why = _confirm(kb2, opt, kb_actions=_actions(("Tab", "#list"), ("ArrowDown", "#list")))
    assert ok and "inside the one the keyboard user focused" in why


def test_a_radio_group_is_one_control() -> None:
    std = _std(_el("#r-express", tag="input", role="radio", name="Express", radio_group="native::ship"))
    kb = _kb(_el("#r-standard", tag="input", role="radio", name="Standard", radio_group="native::ship"))
    assert _confirm(kb, std, kb_actions=_actions(("Tab", "#r-standard"), ("ArrowDown", "#r-standard")))[0]


def test_a_mouse_users_control_that_is_not_focusable_by_tab_is_confirmed_although_the_keyboard_never_reached_it() -> None:
    not_tabbable = {**MOUSE_TARGET, "role": "", "exists": True, "visible": True, "focusable_by_tab": False}
    std = _std(_el("#shipping", role=""), not_tabbable)
    kb = _kb(_el("#country", name="Country"))
    ok, conf, why = _confirm(kb, std, kb_actions=_actions(("Enter", "#country")))
    assert ok and conf == "medium" and "not focusable by Tab" in why
    # Hidden, or an item reached with arrow keys inside its composite (an option): not that evidence.
    hidden = _std(_el("#shipping", role=""), {**not_tabbable, "visible": False})
    assert not _confirm(kb, hidden, kb_actions=_actions(("Enter", "#country")))[0]
    option = _std(_el("#opt", tag="li", role="option", name="Express"),
                  {**_el("#opt", tag="li", role="option", name="Express"), "exists": True, "visible": True,
                   "focusable_by_tab": False})
    assert not _confirm(kb, option, kb_actions=_actions(("Enter", "#country")))[0]


def test_pointer_only_listeners_confirm() -> None:
    std = _std(MOUSE_TARGET, TABBABLE)
    kb = _kb(_el("#shipping"), kind="no_effect",
             listeners={"exists": True, "pointer_only": True, "element": ["click", "mousedown"]})
    ok, conf, why = _confirm(kb, std, kb_actions=_actions(("Enter", "#elsewhere")))
    assert ok and conf == "high" and "pointer listeners only" in why


# ---- through analyze(): the verdict ------------------------------------------------------------------------------

def _task() -> TaskDefinition:
    return TaskDefinition(id="da-test", title="t", objective="t", start_url="http://x/", steps=[STEP])


def _traces(kb_element: dict[str, Any], acts: list[ActionRecord]) -> tuple[RunTrace, RunTrace]:
    std = RunTrace(run_id="s", mode=AgentMode.STANDARD, task_id="da-test", start_url="http://x/", status=RunStatus.COMPLETED,
                   steps=[_std(MOUSE_TARGET, TABBABLE)])
    kb = RunTrace(run_id="k", mode=AgentMode.KEYBOARD, task_id="da-test", start_url="http://x/", status=RunStatus.BLOCKED,
                  steps=[_kb(kb_element)], actions=acts)
    return std, kb


def test_analyze_reports_a_coverage_failure_as_inconclusive_and_a_focused_failure_as_a_barrier() -> None:
    std, kb = _traces(_el("#country", name="Country"), _actions(("Tab", "#country"), ("ArrowDown", "#country")))
    verdict, reason, *_ = analyze(_task(), std, kb)
    assert verdict == "inconclusive" and "never reached the control the mouse user used" in reason
    std, kb = _traces(_el("#shipping"), _actions(("Tab", "#shipping"), ("ArrowDown", "#shipping")))
    verdict, reason, *_ = analyze(_task(), std, kb)
    assert verdict == "barrier_confirmed", reason


def test_a_state_divergence_on_another_control_is_inconclusive_and_on_the_same_control_a_barrier() -> None:
    """The keyboard user finished every step but a holder the mouse user's step set differs: confirmed only when the
    keyboard user operated the same control."""
    def traces(kb_fp: str) -> tuple[RunTrace, RunTrace]:
        s = StepResult(index=0, step=STEP, status="ok", target=ElementDescriptor.model_validate(MOUSE_TARGET),
                       evidence={"state_change": {"form:ship": "express"}, "page_change": ["state_hash"],
                                 "evaluator": {"element": TABBABLE}})
        k = StepResult(index=0, step=STEP, status="ok", target=ElementDescriptor.model_validate(_el(kb_fp, name="x")),
                       evidence={"state_change": {}, "page_change": ["state_hash"]})
        std = RunTrace(run_id="s", mode=AgentMode.STANDARD, task_id="da-test", start_url="http://x/",
                       status=RunStatus.COMPLETED, steps=[s])
        kb = RunTrace(run_id="k", mode=AgentMode.KEYBOARD, task_id="da-test", start_url="http://x/",
                      status=RunStatus.AMBIGUOUS, steps=[k], actions=_actions(("Tab", kb_fp), ("Enter", kb_fp)))
        return std, kb

    verdict, reason, *_ = analyze(_task(), *traces("#country"))
    assert verdict == "inconclusive" and "coverage failure" in reason
    verdict, reason, *_ = analyze(_task(), *traces("#shipping"))
    assert verdict == "barrier_confirmed", reason
