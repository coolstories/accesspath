"""Phase 6: a mouse user who clicks in the gap between small targets on a picture (teeth on a chart, slot bars on a
timeline, seats on a plan) clicks again a little to the side; the point that worked is reported so the plan, and a
keyboard user steering a repaired picture, aim there. A repair's own cursor is never an effect of the page.
Fixtures: benchmark/sites/t6-nearmiss/ (test-only)."""

from __future__ import annotations

import pytest

from accesspath.analysis.retest import _outcome
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential
from accesspath.repair.transforms import overlay_script


async def diff(name: str, steps: list[TaskStep], specs=None):
    labels = {st.anchor: st.target for st in steps if st.anchor}
    task = TaskDefinition(visual_labels=labels, id="p6n", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-nearmiss/" + name,
                          steps=steps, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                  init_scripts=[overlay_script(specs)] if specs else None)


@pytest.mark.browser
@pytest.mark.parametrize("name,anchor,gap,submit,field,want", [
    ("timeline", "#tl", "0.290,0.500", "Book slot", "slot", "4"),
    ("seat-plan", "#plan", "0.0952,0.2917", "Reserve seat", "seat", "a1"),
])
async def test_a_click_in_a_gap_is_retried_beside_it_and_the_point_that_worked_is_reported(bench_server, browser_manager, name, anchor, gap,
                                                                                         submit, field, want) -> None:
    rep = await diff(name, [TaskStep(action="point", target="Picture", value=gap, anchor=anchor), TaskStep(action="activate", target=submit)])
    std = rep.standard.steps[0]
    assert rep.standard.status.value == "completed", rep.standard.steps
    assert (_outcome(rep.standard) or {}).get(field) == want
    eff = std.evidence.get("effective_value")
    assert eff and eff != gap and any("changed nothing; one" in n for n in std.notes)
    assert rep.verdict == "barrier_confirmed"  # the picture itself is still mouse-only


@pytest.mark.browser
async def test_a_repaired_picture_verifies_when_both_users_aim_at_the_point_that_worked(bench_server, browser_manager) -> None:
    specs = [{"transform": "pointer_grid", "selector": "#tl", "params": {"label": "Delivery slots"}}]
    first = await diff("timeline", [TaskStep(action="point", target="Delivery slots", value="0.290,0.500", anchor="#tl"),
                                    TaskStep(action="activate", target="Book slot")])
    eff = first.standard.steps[0].evidence["effective_value"]
    rep = await diff("timeline", [TaskStep(action="point", target="Delivery slots", value=eff, anchor="#tl"),
                                  TaskStep(action="activate", target="Book slot")], specs)
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.standard) == _outcome(rep.keyboard) and (_outcome(rep.keyboard) or {}).get("slot") == "4"


@pytest.mark.browser
async def test_the_repairs_own_cursor_is_not_a_page_effect(bench_server, browser_manager) -> None:
    from accesspath.browser.observer import Observer

    ctx = await (await browser_manager.browser()).new_context()
    page = await ctx.new_page()
    await page.goto(get_settings().bench_origin + "/sites/t6-nearmiss/timeline")
    obs = Observer(page)
    s0 = await obs.signature()
    await page.evaluate("""() => { const d = document.createElement('div'); d.setAttribute('data-ap-repair', 'pointer_grid');
        d.style.left = '5px'; document.body.appendChild(d);
        const c = document.getElementById('tl'); c.setAttribute('aria-roledescription', 'pointer grid'); c.setAttribute('aria-valuenow', '7'); }""")
    s1 = await obs.signature()
    assert {k: s0[k] for k in ("text_hash", "state_hash", "nodes", "look_hash")} == {k: s1[k] for k in ("text_hash", "state_hash", "nodes", "look_hash")}
    await page.evaluate("() => { document.getElementById('out').textContent = 'Slot 2 picked.'; }")
    assert (await obs.signature())["text_hash"] != s1["text_hash"]
    await ctx.close()
