"""Phase 6: required fields spread over the panels of a WAI-ARIA tab set whose inactive tabs are out of the Tab order
(roving tabindex). A keyboard user Tabs to the selected tab and moves with the arrow keys (APG); with automatic
activation the panel opens as focus arrives, with manual activation Enter or Space opens it. Tabs that answer only
clicks stay a barrier. Fixtures: benchmark/sites/t6-tabs/ (test-only). Found on dev5 (heldout4 dental update)."""

from __future__ import annotations

import pytest

from accesspath.analysis.retest import _outcome
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential

pytestmark = pytest.mark.browser
WANT = {"name": "robin ashby", "day": "saturday", "skill": "first aid"}


def _task(name: str) -> TaskDefinition:
    steps = [TaskStep(action="fill", target="Full name", value="Robin Ashby"),
             TaskStep(action="select", target="Preferred day", value="Saturday"),
             TaskStep(action="fill", target="Main skill", value="First aid"),
             TaskStep(action="activate", target="Save profile")]
    return TaskDefinition(id="p6t", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-tabs/" + name,
                          steps=steps, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                          planner="ai", max_duration_s=90)


@pytest.mark.parametrize("name", ["vertical-auto", "horizontal-manual"])
async def test_fields_in_other_tab_panels_are_reached_with_the_arrow_keys(bench_server, browser_manager, name) -> None:
    rep = await run_differential(_task(name), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.standard) == WANT and _outcome(rep.keyboard) == WANT


async def test_tabs_that_answer_only_clicks_stay_a_barrier(bench_server, browser_manager) -> None:
    rep = await run_differential(_task("click-only"), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert _outcome(rep.standard) == WANT
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
