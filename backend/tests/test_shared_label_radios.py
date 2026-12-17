"""Barrier confirmation accuracy, D-B: one caption over several radio groups.

A form can put two native radio groups (different names) under one caption ("Gift Details": a gift level and a
payment method). The mouse agent clicks the named option in whichever group holds it; the keyboard agent must Tab to
that group too, as a keyboard user does, instead of reporting "No option 'Check' in group 'Gift Details'". A group that
only the pointer can operate (role=radio, not focusable, click handlers only) must still fail for the keyboard.
Synthetic page: benchmark/sites/dev-shared-label/gift.html."""

from __future__ import annotations

import pytest

from accesspath.config import get_settings

KINDS = {"unreachable", "no_effect", "value_not_set", "not_found"}


def _task(steps, completion=None):
    from accesspath.models import CompletionCondition, TaskDefinition

    return TaskDefinition(id="gift", title="t", objective="o",
                          start_url=get_settings().bench_origin + "/sites/dev-shared-label/gift",
                          allowed_path_prefix="/sites/", steps=steps,
                          completion=completion or CompletionCondition(text_present="Thank you for your gift"),
                          max_duration_s=90)


async def _run(task, mode):
    from accesspath.browser.executor import CancelToken
    from accesspath.orchestrator import new_run_id, run_agent

    return await run_agent(task, mode, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken(),
                           screenshots="none", axe=False)


def _gift_steps(first: tuple[str, str], second: tuple[str, str]):
    from accesspath.models import TaskStep

    return [TaskStep(action="choose", target="Gift Details", value=first[1]),
            TaskStep(action="choose", target="Gift Details", value=second[1]),
            TaskStep(action="fill", target="Name", value="Robin Example"),
            TaskStep(action="activate", target="Give now")]


@pytest.mark.browser
@pytest.mark.parametrize("order", ["level_first", "method_first"])
async def test_an_option_in_the_second_group_under_a_shared_caption_is_chosen_by_keyboard(
        bench_server, browser_manager, order) -> None:
    from accesspath.models import AgentMode, CompletionCondition

    level, method = ("level", "Friend: $500"), ("method", "Check")
    steps = _gift_steps(level, method) if order == "level_first" else _gift_steps(method, level)
    # The submission must carry both choices: moving to the payment group must not have changed the gift level.
    task = _task(steps, CompletionCondition(server_state={"level": "Friend", "method": "Check"}))
    for mode in (AgentMode.STANDARD, AgentMode.KEYBOARD):
        tr = await _run(task, mode)
        assert tr.status.value == "completed", (mode, tr.status_reason,
                                                [(s.status, s.failure_kind, s.message[:160]) for s in tr.steps])
        if mode == AgentMode.KEYBOARD:
            notes = [n for s in tr.steps for n in s.notes]
            assert any("captions several radio groups" in n for n in notes), notes
            assert not tr.denials, tr.denials  # only keys the keyboard-only policy allows


@pytest.mark.browser
async def test_a_click_only_radio_group_under_a_shared_caption_still_fails_by_keyboard(bench_server, browser_manager) -> None:
    from accesspath.models import AgentMode, TaskStep

    task = _task([TaskStep(action="choose", target="Gift Details", value="Reader: $100"),
                  TaskStep(action="choose", target="Gift Details", value="Card"),
                  TaskStep(action="choose", target="Thank-you Gift", value="Tote bag"),
                  TaskStep(action="activate", target="Give now")])
    std = await _run(task, AgentMode.STANDARD)
    assert std.status.value == "completed", (std.status_reason, [(s.status, s.message[:160]) for s in std.steps])
    kb = await _run(task, AgentMode.KEYBOARD)
    assert kb.status.value != "completed", kb.status_reason
    failed = [s for s in kb.steps if s.status == "failed"]
    assert failed and failed[0].index == 2, [(s.index, s.status, s.failure_kind, s.message[:160]) for s in kb.steps]
    assert failed[0].failure_kind in KINDS, (failed[0].failure_kind, failed[0].message)
    # The option the mouse user clicked is what is reported unreachable (not the caption), so the evaluator inspects it.
    assert failed[0].failure_kind == "unreachable", (failed[0].failure_kind, failed[0].message)
    assert "Tote bag" in failed[0].message, failed[0].message
    # Nothing was clicked or skipped to get there: the earlier keyboard steps all succeeded with keys.
    assert all(s.status == "ok" for s in kb.steps[:2]) and not kb.denials


@pytest.mark.browser
async def test_the_differential_finds_no_barrier_for_the_shared_caption_and_one_for_the_click_only_group(
        bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import TaskStep
    from accesspath.orchestrator import new_run_id, run_differential

    rep = await run_differential(_task(_gift_steps(("level", "Patron: $2,500"), ("method", "Check"))),
                                 run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)
    rep = await run_differential(_task([TaskStep(action="choose", target="Gift Details", value="Patron: $2,500"),
                                        TaskStep(action="choose", target="Gift Details", value="Check"),
                                        TaskStep(action="choose", target="Thank-you Gift", value="Mug"),
                                        TaskStep(action="activate", target="Give now")]),
                                 run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "barrier_confirmed", (rep.verdict, rep.verdict_reason)
    f = next(x for x in rep.findings if x.kind == "unreachable")
    assert f.step_index == 2 and "Mug" in str((f.element or {}).get("name") or (f.element or {}).get("text")), f.element
