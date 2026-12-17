"""Phase 6: a rehearsed plan keeps the names the operator gave unnamed controls while performing it (a bare arrow
button it called "Hour dropdown"). Run 5 lost them on outcome variants, so the mouse user could not find the step's
target and the variant ended inconclusive (printshop and venue time pickers)."""

from __future__ import annotations

from types import SimpleNamespace as NS

from accesspath.explore.discover import DiscoveredWorkflow
from accesspath.explore.pipeline import ExplorationPipeline, ExploreOptions, adopt_plan, plan_labels
from accesspath.models import TaskStep


def _wf(labels=None):
    return DiscoveredWorkflow(id="w1", name="Confirm a time", goal="g", state="S1", start_url="http://x/sites/p/pickup",
                              steps=[TaskStep(action="select", target="Day", value="Tomorrow"), TaskStep(action="activate", target="Confirm")],
                              visual_labels=labels or {"#up1": "Increase hour"})


def _reh(steps, labels):
    return NS(completed=True, steps=steps, reason="completed", visual_labels=labels, record=lambda: {"completed": True})


def test_adopting_a_plan_adds_the_rehearsals_names_to_the_tasks_own() -> None:
    steps = [TaskStep(action="activate", target="Hour dropdown", anchor="#dn1"), TaskStep(action="activate", target="Confirm")]
    got = adopt_plan(_wf(), _reh(steps, {"#dn1": "Hour dropdown"}))
    assert got.visual_labels == {"#dn1": "Hour dropdown", "#up1": "Increase hour"} and got.steps == steps
    assert got.to_task("/sites/").visual_labels["#dn1"] == "Hour dropdown"


def test_the_cap_keeps_every_name_a_step_is_looked_up_by() -> None:
    many = {f"#x{i}": f"Thing {i}" for i in range(80)}
    steps = [TaskStep(action="activate", target="Thing 79", anchor="#x79"), TaskStep(action="choose", target="Size", value="L", value_anchor="#x75")]
    got = plan_labels(many, {}, steps)
    assert len(got) == 60 and got["#x79"] == "Thing 79" and got["#x75"] == "Thing 75"
    wf = _wf(many).model_copy(update={"steps": steps})
    assert "#x79" in wf.to_task("/sites/").visual_labels


async def test_an_outcome_variant_is_tested_with_the_names_its_rehearsal_made() -> None:
    from accesspath.explore.pipeline import ExplorationPipeline

    base = _wf()
    tested = []

    class Fake:
        opt = ExploreOptions(outcome_variants=1)
        cancel = NS(cancelled=False)
        crawler = None
        over_cost = staticmethod(lambda: False)
        in_order = ExplorationPipeline.in_order  # variants are tested through the pipeline's ordered worker pool

        def test_workers(self):
            return 1

        async def emit(self, *a):
            pass

        async def _rehearse(self, intent):
            return _reh([TaskStep(action="activate", target="Minutes dropdown", anchor="#dn2"), TaskStep(action="activate", target="Confirm")],
                        {"#dn2": "Minutes dropdown"})

        async def test_workflow(self, w):
            tested.append(w)
            return {"verdict": "no_barrier", "run_id": "r", "workflow": w.model_dump(),
                    "_report": NS(standard=NS(submissions=[{"body": {"fields": {"time": "09:15"}}}], steps=[]))}

    results = [{"verdict": "no_barrier", "workflow": base.model_dump(),
                "_report": NS(standard=NS(submissions=[{"body": {"fields": {"time": "08:00", "order": "A1"}}}], steps=[]))}]
    await ExplorationPipeline.outcome_variants(Fake(), results, {"w1": base}, {})
    assert tested and tested[0].visual_labels.get("#dn2") == "Minutes dropdown"


async def test_a_replanned_option_variant_keeps_its_rehearsals_names() -> None:
    base = _wf()
    var = base.model_copy(update={"id": "w1-alt", "steps": [TaskStep(action="select", target="Day", value="Friday")] + base.steps[1:]})
    seen = []

    class Fake:
        cancel = NS(cancelled=False)
        over_cost = staticmethod(lambda: False)

        async def emit(self, *a):
            pass

        async def _rehearse(self, intent):
            return _reh([TaskStep(action="activate", target="Next month arrow", anchor="#nx")], {"#nx": "Next month arrow"})

        async def test_workflow(self, wf):
            seen.append(wf)
            return {"verdict": "no_barrier", "run_id": "r2", "workflow": wf.model_dump()}

    rep = NS(standard=NS(steps=[NS(index=i, status="ok" if i != 1 else "not_found") for i in range(2)]))
    await ExplorationPipeline._replan_option_variant(Fake(), base, var, {"verdict": "inconclusive", "run_id": "r1", "_report": rep}, {})
    assert seen and seen[0].visual_labels.get("#nx") == "Next month arrow"
