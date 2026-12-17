"""Fixes from the live1 first run's hand verification (made after the raw results were committed, tag live1-first).

* The keyboard agent never accepts, for a step that types, a same-named element that cannot take text, even when the
  field itself has no exact name (live1: Wikipedia's Special:Search, where it typed into the button "Search").
* The declared AI cost ceiling is a hard limit, and a barrier is never confirmed when the AI keyboard check that a
  barrier needs could not run or was cut short by the budget (live1: four sites over $0.75; Wikipedia's barrier was
  confirmed after the ceiling had skipped that check).
* The third-party-write rule is tested in test_live_mode.py (live1: BBC's consent click taken for a task)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from accesspath.explore.pipeline import CALL_HEADROOM_USD, KEYBOARD_RESERVE, ExplorationPipeline, check_cut_short
from accesspath.llm.client import BudgetExceeded, CostLedger, LLMCall
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep


def _pipe(spent: float, ceiling: float, parallel: int) -> SimpleNamespace:
    ledger = CostLedger()
    ledger.record(LLMCall("x", "m", 1, 1, spent, False, 0.0, True))
    p = SimpleNamespace(client=SimpleNamespace(ledger=ledger), opt=SimpleNamespace(cost_ceiling_usd=ceiling,
                                                                                   operator_parallel=parallel))
    p.hard_cap = lambda: ExplorationPipeline.hard_cap(p)
    return p


def test_the_ceiling_is_a_hard_cap_with_headroom_and_a_reserve_for_the_keyboard_check() -> None:
    p = _pipe(0.0, 0.75, 2)
    hard = 0.75 - 2 * CALL_HEADROOM_USD
    assert abs(ExplorationPipeline.hard_cap(p) - hard) < 1e-9
    below_reserve = _pipe(hard * (1 - KEYBOARD_RESERVE) - 0.01, 0.75, 2)
    assert not ExplorationPipeline.over_cost(below_reserve)
    in_reserve = _pipe(hard * (1 - KEYBOARD_RESERVE) + 0.01, 0.75, 2)
    assert ExplorationPipeline.over_cost(in_reserve)                    # exploration stops
    assert not ExplorationPipeline.over_cost(in_reserve, reserve=False)  # the keyboard check may still run
    assert ExplorationPipeline.over_cost(_pipe(hard, 0.75, 2), reserve=False)
    # The ledger refuses any call at the cap; in-flight calls (one per worker, each under the headroom) end below 0.75.
    led = CostLedger(max_usd=hard)
    led.record(LLMCall("x", "m", 1, 1, hard, False, 0.0, True))
    with pytest.raises(BudgetExceeded):
        led.check()


def test_a_keyboard_check_cut_short_by_the_budget_or_an_error_says_nothing() -> None:
    assert check_cut_short({"reason": "AI call failed (local LLM spending cap of $0.6700 reached (spent $0.6712))"})
    assert check_cut_short({"reason": "error: TimeoutError: x"})
    assert not check_cut_short({"reason": "keyboard attempt budget reached"})  # its own verdict: keys did not get there
    assert not check_cut_short({"reason": "gave up: no keyboard way"})


@pytest.mark.browser
async def test_a_fill_never_lands_on_a_same_named_button(bench_server, browser_manager) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.config import get_settings
    from accesspath.orchestrator import new_run_id, run_differential

    url = get_settings().bench_origin + "/sites/t7-live/search-field"

    def task(anchor: str | None) -> TaskDefinition:
        return TaskDefinition(id="search-field", title="t", objective="search for an article", start_url=url,
                              steps=[TaskStep(action="fill", target="Search", value="Louis Slotin", anchor=anchor),
                                     TaskStep(action="activate", target="Search")],
                              allowed_path_prefix="/sites/",
                              completion=CompletionCondition(text_present="Results for Louis Slotin"), max_duration_s=60)

    # Without an anchor the field's name ("Search articles") is not the step's: never a barrier (it was one before).
    rep = await run_differential(task(None), run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict != "barrier_confirmed", rep.verdict_reason
    # With the element the operator acted on (as in every explored workflow): both agents complete.
    rep = await run_differential(task("#q"), run_id=new_run_id(), cancel=CancelToken(), screenshots="none")
    assert rep.verdict == "no_barrier", (rep.verdict, rep.verdict_reason)
    assert rep.keyboard.steps[0].target is not None and rep.keyboard.steps[0].target.tag == "input"
