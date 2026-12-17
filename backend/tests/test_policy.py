"""Unit tests for action schemas and interaction policies (no browser)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from accesspath.browser.executor import ActionExecutor, ActionGateway, InvalidAction
from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, STANDARD_POLICY, PolicyViolation
from accesspath.models import AgentMode, MouseClick, MouseDrag, PressKey, RunTrace, Scroll, TaskStep, TypeText, Wait


# Phase 6: Shift+F10 and the ContextMenu key open a context menu on the focused element (the keyboard counterpart of a
# right-click), so they are navigation keys, not browser chords.
@pytest.mark.parametrize("key", ["Tab", "Shift+Tab", "Enter", "Space", "Escape", "ArrowDown", "Home", "PageUp", "a", "7",
                                 "Shift+F10", "ContextMenu"])
def test_keyboard_policy_allows_navigation_keys(key: str) -> None:
    KEYBOARD_ONLY_POLICY.check(PressKey(key=key))


@pytest.mark.parametrize(
    "action",
    [
        MouseClick(x=10, y=10),
        MouseDrag(x1=0, y1=0, x2=50, y2=0),
        Scroll(dy=300),
    ],
)
def test_keyboard_policy_denies_pointer_and_scroll(action: object) -> None:
    with pytest.raises(PolicyViolation):
        KEYBOARD_ONLY_POLICY.check(action)


@pytest.mark.parametrize("key", ["F12", "Control+l", "Meta+l", "Control+Shift+I", "Alt+F4", "Control+w", "F5", "Meta+r"])
def test_browser_chords_and_unlisted_keys_denied(key: str) -> None:
    with pytest.raises(PolicyViolation):
        KEYBOARD_ONLY_POLICY.check(PressKey(key=key))


@pytest.mark.parametrize("key", ["Control+l", "Meta+l", "F12", "Control+Shift+I"])
def test_standard_policy_also_blocks_browser_chords(key: str) -> None:
    with pytest.raises(PolicyViolation):
        STANDARD_POLICY.check(PressKey(key=key))


def test_typing_rejects_control_characters() -> None:
    KEYBOARD_ONLY_POLICY.check(TypeText(text="Jordan Lee"))
    with pytest.raises(PolicyViolation):
        KEYBOARD_ONLY_POLICY.check(TypeText(text="abc\x1b[2J"))


def test_wait_always_allowed() -> None:
    KEYBOARD_ONLY_POLICY.check(Wait(ms=100))


def _executor(policy=KEYBOARD_ONLY_POLICY) -> tuple[ActionExecutor, RunTrace]:
    trace = RunTrace(run_id="t", mode=AgentMode.KEYBOARD, task_id="t", start_url="http://x")
    return ActionExecutor(page=object(), policy=policy, trace=trace), trace


@pytest.mark.parametrize(
    "raw",
    [
        {"kind": "evaluate", "script": "document.querySelector('button').click()"},
        {"kind": "focus", "selector": "#submit"},
        {"kind": "fill", "selector": "#email", "value": "x"},
        {"kind": "goto", "url": "http://evil.example"},
        {"kind": "press", "key": "Tab", "selector": "#x"},  # extra field smuggling
        {"kind": "click", "x": -5, "y": 3},
        {"kind": "type", "text": ""},
        "document.body.click()",
    ],
)
async def test_executor_rejects_non_schema_actions_and_records_denial(raw: object) -> None:
    ex, trace = _executor()
    with pytest.raises(InvalidAction):
        await ex.execute(raw)
    assert trace.actions == []
    assert len(trace.denials) == 1
    assert "invalid action schema" in (trace.denials[0].denied_reason or "")


async def test_executor_denies_mouse_under_keyboard_policy_before_touching_page() -> None:
    # page is a bare object(): any attempt to dispatch would raise AttributeError, not PolicyViolation.
    ex, trace = _executor()
    with pytest.raises(PolicyViolation):
        await ex.execute({"kind": "click", "x": 100, "y": 100})
    assert trace.actions == [] and trace.denials[0].denied_reason.startswith("keyboard-only: mouse input")


def test_gateway_exposes_only_act() -> None:
    ex, _ = _executor()
    gw = ActionGateway(ex)
    public = [n for n in dir(gw) if not n.startswith("_")]
    assert sorted(public) == ["act", "policy_name"]
    assert not hasattr(gw, "page") and not hasattr(gw, "__dict__")
    with pytest.raises(AttributeError):
        gw.page = object()  # type: ignore[attr-defined]


def test_task_step_schema_is_closed() -> None:
    with pytest.raises(ValidationError):
        TaskStep.model_validate({"action": "navigate", "target": "x"})
    with pytest.raises(ValidationError):
        TaskStep.model_validate({"action": "fill", "target": "x", "selector": "#y"})
