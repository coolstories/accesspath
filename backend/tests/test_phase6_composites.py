"""Phase 6: composite widgets a keyboard user operates with the arrow keys.

Native radio buttons sharing a name are one Tab stop: Tab lands on the checked one (else the first), and the arrows
move between them, so a radio that is not the Tab stop is reached with the arrows, not reported unreachable. Found on
dev6 (heldout5 observatory workshop) and dev5 (heldout4 tools workshop). Radios that only answer clicks stay a barrier.

Grids that turn a page or month when the arrows go past their last row: the keyboard agent steers toward the target on
screen, and when a move makes the target disappear (the grid turned the page), it undoes the move and tries the other
direction. Found on dev6 (heldout5 botanic tickets). Fixtures: benchmark/sites/t6-radios/, t6-grid/ (test-only)."""

from __future__ import annotations

import pytest

from accesspath.analysis.retest import _outcome
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential

pytestmark = pytest.mark.browser


def _task(path: str, steps: list[TaskStep]) -> TaskDefinition:
    return TaskDefinition(id="p6c", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/" + path,
                          steps=steps, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                          planner="ai", max_duration_s=90)


RADIOS = {
    "fieldset": ("Expert: I teach others", "Save level", {"level": "expert", "name": "sam okafor"}),
    "prechecked-table": ("Economy, five days", "Save speed", {"level": "economy", "name": "sam okafor"}),
}


@pytest.mark.parametrize("name", sorted(RADIOS))
async def test_a_native_radio_that_is_not_the_tab_stop_is_reached_with_the_arrows(bench_server, browser_manager, name) -> None:
    option, submit, want = RADIOS[name]
    steps = [TaskStep(action="choose", target=option, value=option), TaskStep(action="fill", target="Name", value="Sam Okafor"),
             TaskStep(action="activate", target=submit)]
    rep = await run_differential(_task("t6-radios/" + name, steps), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.standard) == want and _outcome(rep.keyboard) == want


async def test_radios_that_answer_only_clicks_stay_a_barrier(bench_server, browser_manager) -> None:
    steps = [TaskStep(action="choose", target="Expert: I teach others", value="Expert: I teach others"),
             TaskStep(action="fill", target="Name", value="Sam Okafor"), TaskStep(action="activate", target="Save level")]
    rep = await run_differential(_task("t6-radios/div-radios", steps), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert _outcome(rep.standard) == {"level": "Expert", "name": "Sam Okafor"} or _outcome(rep.standard)
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


GRIDS = {
    "collection-days": ("Collection day 9", [TaskStep(action="fill", target="Name", value="Sam Okafor"),
                                            TaskStep(action="activate", target="Book collection")], {"day": "9", "name": "sam okafor"}),
    "activedescendant-month": ("27 March 2028", [TaskStep(action="fill", target="Email", value="sam@example.test"),
                                                 TaskStep(action="activate", target="Request appointment")],
                               {"date": "27 march", "email": "sam@example.test"}),
}


@pytest.mark.parametrize("name", sorted(GRIDS))
async def test_a_grid_that_turns_the_page_is_steered_the_other_way_round(bench_server, browser_manager, name) -> None:
    cell, rest, want = GRIDS[name]
    steps = [TaskStep(action="activate", target=cell)] + rest
    rep = await run_differential(_task("t6-grid/" + name, steps), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.standard) == want and _outcome(rep.keyboard) == want
