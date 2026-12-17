"""Phase 6: a task whose outcome is shown, not sent (a search that narrows a list, a lookup that shows an answer). The
operator's claim that such a task is done used to be refused as "no submission" until it had been made three times,
with a message sending it to look for a submit button; on dev6 run 10 (insurer help search) the operator believed the
message and spent its whole budget looking for one. Now every claim is checked against what the page shows for what
was typed: the refusal names that result and asks the operator to confirm it or carry on to a step that records the
task, and a second claim with the result still shown is kept as an information outcome (the differential then checks
that both users see it). Fixtures: benchmark/sites/t6-shown/ (test-only), three structurally different pages: a
filtered FAQ list, a lookup whose answer appears in an empty region with a follow-up button, and a form whose live
preview echoes the typed name but which is recorded only by its submit button."""

from __future__ import annotations

from typing import Any

import pytest

from accesspath.config import get_settings
from accesspath.explore.operator import shown_result
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_agent
from tests.test_phase6_detection import ScriptedClient, act

B = "/sites/t6-shown/"


class _Fill:
    def __init__(self, value: str) -> None:
        self.step = TaskStep(action="fill", target="x", value=value)


def test_a_shown_result_is_a_new_line_or_a_narrowed_list_holding_what_was_typed() -> None:
    start = {"Help", "Can I pause my plan? Yes.", "What is a guest pass? A day pass."}
    # A filter: the line holding the typed word stays, another goes.
    assert shown_result([_Fill("pause")], start, ["Help", "Can I pause my plan? Yes."]) == (
        "Can I pause my plan? Yes.", "What is a guest pass? A day pass.")
    # A lookup: a line that was not there holds the typed code.
    assert shown_result([_Fill("4471")], {"Stops"}, ["Stops", "Stop 4471 Harbour Gate"]) == ("Stop 4471 Harbour Gate", "")
    # Nothing changed on the page (a field's own value is not page text): no result.
    assert shown_result([_Fill("pause")], start, list(start)) is None
    # Too short to tell, or nothing typed: no result.
    assert shown_result([_Fill("ab")], {"x"}, ["x", "ab here"]) is None
    assert shown_result([], {"x"}, ["x", "new"]) is None


async def _operate(name: str, script: list[Any]):
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import Operator
    from accesspath.models import AgentMode

    url = get_settings().bench_origin + B + name
    wf = DiscoveredWorkflow(id="w", name="fixture task", goal="do what the page is for", state="S0", start_url=url, steps=[])
    op = Operator(ScriptedClient(script), wf, "/sites/", vision=False, max_duration_s=60)  # type: ignore[arg-type]
    task = TaskDefinition(id="p6-shown", title="t", objective="t", start_url=url, steps=[TaskStep(action="activate", target="rehearsal")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    trace = await run_agent(task, AgentMode.STANDARD, run_id=new_run_id(), artifacts_dir=None, cancel=op.cancel,
                            screenshots="none", axe=False, driver=op.drive, token_suffix="rehearsal")
    return op, trace


@pytest.mark.browser
async def test_a_filtered_list_confirmed_as_the_outcome_is_kept_as_an_information_outcome(bench_server, browser_manager) -> None:
    op, tr = await _operate("faq-filter", [act("fill", "Search help", text="pause"), {"tool": "done"}, {"tool": "done"}])
    turns = op.out.turns
    assert turns, (op.out.reason, tr.status, tr.status_reason)
    assert turns[1].status == "refused" and "call done again" in turns[1].message and "pause my plan" in turns[1].message
    assert turns[2].status == "ok" and op.out.reason.startswith("stalled: confirmed twice")
    assert "pause my plan" in op.out.info_line.lower() and op.out.gone_line and op.out.continuation == []


@pytest.mark.browser
async def test_a_lookup_answer_confirmed_as_the_outcome_keeps_its_follow_up_control_as_a_continuation(bench_server, browser_manager) -> None:
    op, _ = await _operate("stop-lookup", [act("fill", "Stop code", text="4471"), {"tool": "done"}, {"tool": "done"}])
    assert op.out.reason.startswith("stalled: confirmed twice")
    assert "4471" in op.out.info_line and op.out.gone_line == ""
    assert op.out.continuation == ["Set a departure alert"]


@pytest.mark.browser
async def test_a_live_preview_is_named_but_the_form_is_still_finished_by_its_submit_button(bench_server, browser_manager) -> None:
    op, trace = await _operate("badge-preview", [
        {"tool": "done"},                                  # nothing typed, nothing shown: the plain refusal
        act("fill", "Name on badge", text="Alex Rivera"),
        {"tool": "done"},                                  # the preview echoes the name: named, with "carry on" to a recording step
        act("click", "Order badge"),                       # the submission finishes the run
    ])
    turns = op.out.turns
    assert len(turns) == 4, [(t.tool, t.status, t.message or t.effect) for t in turns]
    assert turns[0].status == "refused" and turns[0].message.startswith("no submission has been made yet")
    assert turns[2].status == "refused" and "carry on to it instead" in turns[2].message and "Alex Rivera" in turns[2].message
    assert turns[3].status == "ok" and "submission was sent" in turns[3].effect
    assert op.out.info_line == "" and trace.verification is not None and trace.verification.verified is True
