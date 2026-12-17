"""Phase 6 watchdog (orchestrator.run_agent): a page call that never returns stops the run a grace period after its own
deadline, as a timeout (inconclusive, never a barrier), instead of holding the whole exploration (run 4: one shard ran
for four hours and was killed). Fixtures: benchmark/sites/t6-watchdog/ (pages whose scripts never yield)."""

from __future__ import annotations

import time

import pytest

from accesspath import orchestrator
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential


def _task(page: str, steps: list[TaskStep]) -> TaskDefinition:
    return TaskDefinition(id="wd", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-watchdog/" + page,
                          steps=steps, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                          planner="ai", max_duration_s=15)


@pytest.mark.browser
@pytest.mark.parametrize("page,steps", [
    ("busy-page", [TaskStep(action="activate", target="Build report"), TaskStep(action="fill", target="Report name", value="Q3"),
                   TaskStep(action="activate", target="Send")]),
    ("never-settles", [TaskStep(action="fill", target="Your name", value="Ada"), TaskStep(action="activate", target="Join")]),
])
async def test_a_page_that_never_yields_ends_as_a_timeout_not_a_hang(bench_server, browser_manager, monkeypatch, page, steps) -> None:
    monkeypatch.setattr(orchestrator, "RUN_GRACE_S", 5.0)
    monkeypatch.setattr(orchestrator, "POST_RUN_READ_S", 3.0)
    t0 = time.monotonic()
    rep = await run_differential(_task(page, steps), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    took = time.monotonic() - t0
    assert took < 2 * (15 + 5 + 3 * 2) + 30, took
    assert rep.verdict != "barrier_confirmed", rep.verdict_reason
    statuses = {rep.standard.status.value, rep.keyboard.status.value}
    assert statuses & {"timeout", "agent_failure", "ambiguous", "app_failure"}, statuses
