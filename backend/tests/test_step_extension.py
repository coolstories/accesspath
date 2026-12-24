"""A step's limit is extended only while it asks for time (measured progress), within the run's extend budget."""

from __future__ import annotations

import asyncio
import time
from types import SimpleNamespace

import pytest

from accesspath.agents.base import BaseAgent


class _Agent(BaseAgent):
    def __init__(self, budget: float, ask: bool, work_s: float) -> None:
        self.ctx = SimpleNamespace(extend_budget_s=budget, deadline=time.monotonic() + 100.0)
        self.ask, self.work_s, self.notes = ask, work_s, []

    def note(self, text: str) -> None:
        self.notes.append(text)

    async def perform(self, step):  # noqa: ANN001
        t0 = time.monotonic()
        while time.monotonic() - t0 < self.work_s:
            await asyncio.sleep(0.1)
            if self.ask:
                self.request_time(1.0)  # still progressing: wants a little more each time
        return "done"


async def test_a_progressing_step_gets_more_time_within_the_budget() -> None:
    a = _Agent(budget=5.0, ask=True, work_s=1.5)
    d0 = a.ctx.deadline
    assert await a._perform_bounded(None, 0.6) == "done"
    assert a._extended_s > 0 and a.ctx.deadline > d0 and "extended" in a.notes[0]


async def test_a_step_that_asks_for_nothing_keeps_its_fixed_limit() -> None:
    a = _Agent(budget=5.0, ask=False, work_s=1.5)
    with pytest.raises(asyncio.TimeoutError):
        await a._perform_bounded(None, 0.5)
    assert a._extended_s == 0


async def test_the_extension_never_exceeds_the_runs_budget() -> None:
    a = _Agent(budget=0.8, ask=True, work_s=5.0)
    t0 = time.monotonic()
    with pytest.raises(asyncio.TimeoutError):
        await a._perform_bounded(None, 0.5)
    assert a._extended_s <= 0.8 + 1e-6 and time.monotonic() - t0 < 2.5
