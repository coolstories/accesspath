"""Phase 6: a part of a button or link (a shape in its picture, a caption) that the mouse user clicked is operated, for
the keyboard user, through that control (insurer theft claim, run 4: the 'Laptop checkbox' shape inside a photo tile
that the repair made a button). A part of a plain clickable div stays a barrier. Fixtures: benchmark/sites/t6-owner/."""

from __future__ import annotations

import pytest

from accesspath.analysis.retest import _outcome
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential

SHAPE = "#tiles > div:nth-of-type(2) > svg > rect"


def _task(page: str, steps: list[TaskStep], labels: dict | None = None) -> TaskDefinition:
    return TaskDefinition(id="own", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-owner/" + page,
                          steps=steps, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                          planner="ai", max_duration_s=90, visual_labels=labels or {})


@pytest.mark.browser
@pytest.mark.parametrize("page,steps,labels,want", [
    ("icon-tiles", [TaskStep(action="activate", target="Clay swatch", anchor=SHAPE), TaskStep(action="activate", target="Order sample")],
     {SHAPE: "Clay swatch"}, {"colour": "clay"}),
    ("card-link", [TaskStep(action="activate", target="9 a month"), TaskStep(action="activate", target="Continue")], None, {"plan": "plus"}),
])
async def test_a_part_of_a_keyboard_control_is_operated_through_it(bench_server, browser_manager, page, steps, labels, want) -> None:
    rep = await run_differential(_task(page, steps, labels), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.keyboard) == want


@pytest.mark.browser
async def test_a_part_of_a_plain_clickable_div_is_still_a_barrier(bench_server, browser_manager) -> None:
    steps = [TaskStep(action="activate", target="Clay swatch", anchor=SHAPE), TaskStep(action="activate", target="Order sample")]
    rep = await run_differential(_task("icon-div-only", steps, {SHAPE: "Clay swatch"}), run_id=new_run_id(), screenshots="none",
                                 execution_mode="ai")
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


def test_no_effect_steps_are_the_mouse_clicks_that_changed_nothing() -> None:
    from types import SimpleNamespace

    from accesspath.explore.operator import no_effect_steps

    def st(i, action, ev):
        return SimpleNamespace(index=i, status="ok", step=SimpleNamespace(action=action), evidence=ev)

    tr = SimpleNamespace(steps=[st(0, "activate", {"page_change": ["state_hash"]}), st(1, "activate", {"page_change": []}),
                                st(2, "fill", {"page_change": []}), st(3, "activate", {"page_change": [], "state_change": {"x": "1"}}),
                                st(4, "activate", {"page_change": []})])
    assert no_effect_steps(tr) == {1}  # a fill, a value change and the last step are never idle
