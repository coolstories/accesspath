"""Phase 6: a filter is a task whose outcome is the narrowed list (no submission). The operator records a line that
holds what the person typed and stays shown, and a line the filter hid; both agents must end with the first shown and
the second gone. Found on dev6 (heldout5 university course filter). Fixtures: benchmark/sites/t6-filter/ (test-only)."""

from __future__ import annotations

import pytest

from accesspath.config import get_settings
from accesspath.explore.discover import DiscoveredWorkflow
from accesspath.explore.operator import filter_outcome
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential
from accesspath.verify.verifier import verify


def test_a_filter_outcome_is_a_matching_line_kept_and_another_gone() -> None:
    start = {"Courses", "Marine Ecology BSc Faculty of Science", "Modern History BA Faculty of Humanities", "3 courses"}
    now = ["Courses", "Modern History BA Faculty of Humanities", "1 course"]
    assert filter_outcome(["history"], start, now) == ("Modern History BA Faculty of Humanities", "3 courses")
    # Nothing hidden (the typed text was only echoed somewhere): not a filter.
    assert filter_outcome(["history"], start, list(start)) is None
    # Nothing matching kept: not a filter result either.
    assert filter_outcome(["geology"], start, ["Courses", "0 courses"]) is None


async def test_text_absent_must_be_gone_from_the_final_page() -> None:
    cond = CompletionCondition(text_present="Modern History", text_absent="Marine Ecology")
    ok = await verify(cond, page_text="Courses Modern History BA", final_url="http://x/", state_url=None, submissions=[])
    bad = await verify(cond, page_text="Courses Modern History BA Marine Ecology BSc", final_url="http://x/", state_url=None, submissions=[])
    assert ok.verified and not bad.verified


def test_a_rehearsed_filter_task_carries_both_lines_into_its_completion() -> None:
    wf = DiscoveredWorkflow(id="w1", name="f", goal="g", state="S", start_url="http://x/a", steps=[],
                            completion_text="Modern History BA", completion_gone="3 courses")
    assert wf.completion() == CompletionCondition(text_present="Modern History BA", text_absent="3 courses")


def _task(page: str, steps: list[TaskStep], keep: str, gone: str) -> TaskDefinition:
    return TaskDefinition(id="p6f", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-filter/" + page,
                          steps=steps, allowed_path_prefix="/sites/", planner="ai", max_duration_s=90,
                          completion=CompletionCondition(text_present=keep, text_absent=gone))


@pytest.mark.browser
@pytest.mark.parametrize("page,steps,keep,gone", [
    ("live", [TaskStep(action="fill", target="Filter recipes", value="barley")], "Barley risotto", "Lentil soup"),
    ("enter-to-apply", [TaskStep(action="fill", target="Town", value="bramley"), TaskStep(action="activate", target="Show branches")],
     "Bramley High Street", "Ashford Road"),
])
async def test_a_filter_a_keyboard_user_can_apply_passes(bench_server, browser_manager, page, steps, keep, gone) -> None:
    rep = await run_differential(_task(page, steps, keep, gone), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason


@pytest.mark.browser
async def test_a_filter_applied_only_by_a_click_only_control_is_a_barrier(bench_server, browser_manager) -> None:
    steps = [TaskStep(action="fill", target="Town", value="bramley"), TaskStep(action="activate", target="Show branches")]
    rep = await run_differential(_task("pointer-apply", steps, "Bramley High Street", "Ashford Road"), run_id=new_run_id(),
                                 screenshots="none", execution_mode="ai")
    assert rep.standard.verification.verified
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
