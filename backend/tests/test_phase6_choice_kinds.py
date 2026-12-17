"""Phase 6: a passing task that chose one KIND of option (a standard seat) is re-run with each other kind in the same
choice set (recliner seats, wheelchair spaces), kinds the crawl found unreachable by Tab first."""

from __future__ import annotations

from accesspath.explore.graph import GraphControl
from accesspath.explore.pipeline import _kind_goal, _shape, choice_kinds
from accesspath.explore.snapshot import SnapControl


def G(fp: str, role: str, label: str, kb: bool) -> GraphControl:
    return GraphControl(fp=fp, role=role, label=label, keyboard_reachable=kb)


def S(fp: str, tag: str, pointer: bool) -> SnapControl:
    return SnapControl(fp=fp, tag=tag, pointer_only=pointer)


def _seat_map():
    ctrls, snaps = [], []
    for r, row in enumerate("AB", 1):  # recliners: click-only divs, with a row caption span
        ctrls.append(G(f"#map > div:nth-of-type({r}) > span", "span", row, False)); snaps.append(S(f"#map > div:nth-of-type({r}) > span", "span", False))
        for k in range(1, 4):
            fp = f"#map > div:nth-of-type({r}) > div:nth-of-type({k})"
            ctrls.append(G(fp, "div", f"{row}{k}", False)); snaps.append(S(fp, "div", True))
    for r, row in enumerate("CD", 3):
        for k in range(1, 4):
            fp = f"#map > div:nth-of-type({r}) > button:nth-of-type({k})"
            ctrls.append(G(fp, "button", f"Row {row} seat {k}, standard", True)); snaps.append(S(fp, "button", False))
    fp = "#map > div:nth-of-type(5) > div:nth-of-type(1)"
    ctrls.append(G(fp, "div", "Wheelchair space 1", False)); snaps.append(S(fp, "div", True))
    ctrls.append(G("#nav > a", "link", "Home", True)); snaps.append(S("#nav > a", "a", False))
    return ctrls, snaps


def test_label_shapes_mask_what_varies_within_a_set() -> None:
    assert _shape("Row C seat 1, standard") == _shape("Row D seat 10, standard") != _shape("Row C seat 1, recliner")
    assert _shape("A1") == _shape("B7") == "#"
    assert _shape("Wheelchair space 2") == "wheelchair space #"


def test_other_kinds_in_the_chosen_set_are_found_pointer_kinds_first_and_captions_ignored() -> None:
    ctrls, snaps = _seat_map()
    kinds = choice_kinds(ctrls, snaps, ["Row C seat 1, standard", "Row C seat 2, standard"])
    flat = [x for k in kinds for x in k]
    assert kinds[0] == ["A1", "A2", "A3"]  # the larger click-only kind first
    assert kinds[1] == ["Wheelchair space 1"]
    assert "A" not in flat and "Home" not in flat and not any("standard" in x for x in flat)


def test_a_set_of_one_kind_has_no_other_kinds() -> None:
    ctrls = [G(f"#sizes > div > button:nth-of-type({k})", "button", f"Size {k}", True) for k in range(1, 5)]
    assert choice_kinds(ctrls, [], ["Size 2"]) == []


def test_a_task_that_chose_nothing_from_a_set_gets_no_kinds() -> None:
    ctrls, snaps = _seat_map()
    assert choice_kinds(ctrls, snaps, ["Book these seats"]) == []


def test_the_kind_goal_names_examples_and_keeps_the_task() -> None:
    g = _kind_goal("Book two seats", ["A1", "A2"], ["Row C seat 1, standard"])
    assert g.startswith("Book two seats") and "'A1'" in g and "DIFFERENT KIND" in g and len(g) <= 300


def test_a_task_finished_on_another_tested_page_is_covered_not_unexplored() -> None:
    from accesspath.explore.coverage import assess

    results = [{"workflow": {"id": "w6", "name": "Change delivery", "state": "S10", "start_url": "http://x/sites/c/change-delivery"},
                "verdict": "no_barrier", "confirmed": False}]
    untested = [{"workflow": {"id": "w11", "name": "Change without tracking", "state": "S2"},
                 "reason": "finished only through another page (/sites/c/change-delivery) after starting here; not used"},
                {"workflow": {"id": "w12", "name": "Other", "state": "S3"},
                 "reason": "finished only through another page (/sites/c/elsewhere) after starting here; not used"}]
    cov = assess({"states": [], "edges": []}, results, untested)
    st = {w["id"]: w["status"] for w in cov["workflows"]}
    assert st["w11"] == "covered_on_other_page" and st["w12"] == "unexplored"


async def test_an_option_variant_that_changes_what_follows_is_re_planned() -> None:
    from types import SimpleNamespace as NS

    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import ExplorationPipeline
    from accesspath.models import TaskStep

    S = lambda a, t, v=None: TaskStep(action=a, target=t, value=v)  # noqa: E731
    base = DiscoveredWorkflow(id="w1", name="Check availability", goal="Find a free place", state="S1", start_url="http://x/a",
                              steps=[S("choose", "Type of stay", "Tent"), S("activate", "Show what's free"), S("activate", "Reserve Pitch C2")])
    var = base.model_copy(update={"id": "w1-alt", "steps": [S("choose", "Type of stay", "Shepherd's hut")] + base.steps[1:]})
    calls = []

    class Fake:
        cancel = NS(cancelled=False)
        over_cost = staticmethod(lambda: False)

        async def emit(self, *a):
            pass

        async def _rehearse(self, intent):
            calls.append(intent.goal)
            return NS(completed=True, steps=[S("choose", "Type of stay", "Shepherd's hut"), S("activate", "Reserve Hut 3")],
                      reason="completed", record=lambda: {"completed": True})

        async def test_workflow(self, wf):
            return {"verdict": "no_barrier", "run_id": "r2", "workflow": wf.model_dump()}

    def report(fail_at):
        return NS(standard=NS(steps=[NS(index=i, status="ok" if i != fail_at else "not_found") for i in range(3)]))

    got = await ExplorationPipeline._replan_option_variant(Fake(), base, var, {"verdict": "inconclusive", "run_id": "r1", "_report": report(2)}, {})
    assert got["verdict"] == "no_barrier" and got["replanned_from"]["run_id"] == "r1" and "Shepherd's hut" in calls[0]
    # A failure AT the swapped step is the finding to keep (the other option itself could not be operated).
    same = await ExplorationPipeline._replan_option_variant(Fake(), base, var, {"verdict": "inconclusive", "run_id": "r1", "_report": report(0)}, {})
    assert same["run_id"] == "r1" and len(calls) == 1


async def test_outcome_variants_go_round_robin_and_record_what_the_budget_leaves() -> None:
    from types import SimpleNamespace as NS

    from accesspath.explore.coverage import assess
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import ExplorationPipeline, ExploreOptions
    from accesspath.models import TaskStep

    def wf(i):
        return DiscoveredWorkflow(id=f"w{i}", name=f"Task {i}", goal="g", state=f"S{i}", start_url=f"http://x/p{i}",
                                  steps=[TaskStep(action="activate", target="Choose this item"), TaskStep(action="activate", target="Book")])

    def submission(v):
        return NS(standard=NS(submissions=[{"body": {"fields": {"item": v, "email": "a@b.test"}}}], steps=[]))

    by_id = {f"w{i}": wf(i) for i in (1, 2, 3)}
    results = [{"verdict": "no_barrier", "workflow": by_id[k].model_dump(), "_report": submission(f"Item {k}")} for k in by_id]
    seen = []

    class Fake:
        opt = ExploreOptions(outcome_variants=2)
        cancel = NS(cancelled=False)
        crawler = None
        over_cost = staticmethod(lambda: False)

        async def emit(self, *a):
            pass

        async def _rehearse(self, intent):
            seen.append(intent.id)
            return NS(completed=True, steps=intent.steps or [TaskStep(action="activate", target="Book")], reason="ok",
                      record=lambda: {})

        async def test_workflow(self, w):
            return {"verdict": "barrier_confirmed", "run_id": "r", "workflow": w.model_dump(), "_report": submission("Other")}

    recs = await ExplorationPipeline.outcome_variants(Fake(), results, by_id, {})
    assert [r["workflow_id"] for r in recs] == ["w1", "w2", "w3"] and seen == ["w1-ov", "w2-ov"]
    assert recs[2]["status"].startswith("unexplored: outcome-variant budget")
    cov = assess({"states": [], "edges": []}, [], [], outcome_variants=recs)
    assert cov["workflow_status_counts"].get("unexplored") == 1


def test_an_option_set_is_the_siblings_of_the_chosen_tile_not_every_pointer_control_in_the_form() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow, option_variants
    from accesspath.models import ElementDescriptor, TaskStep

    def el(fp, name):
        return ElementDescriptor(fp=fp, tag="div", name=name, pointer_only=True, group_context="Add a vehicle", visible=True)

    tiles = [el(f"#f > fieldset > div > label:nth-of-type({i + 1}) > div", t) for i, t in enumerate(["Car", "Van", "Motorbike"])]
    stepper = [el("#f > div:nth-of-type(2) > div > div:nth-of-type(1)", "Shorter"),
               el("#f > div:nth-of-type(2) > div > div:nth-of-type(2)", "Longer")]
    submit = el("#f > div:nth-of-type(4) > div", "Add vehicle to booking")
    wf = DiscoveredWorkflow(id="w1", name="Add a car", goal="g", state="S0", start_url="http://x/vehicle",
                            steps=[TaskStep(action="activate", target="Car"), TaskStep(action="activate", target="Longer"),
                                   TaskStep(action="activate", target="Add vehicle to booking")])
    got = option_variants(wf, tiles + stepper + [submit])
    swapped = [v.steps[0].target for v in got if v.steps[0].target != "Car"]
    assert swapped == ["Motorbike"]
    # The stepper's two buttons are a set of their own (sibling divs), so "Longer" may vary to "Shorter" - but the
    # submit, in another container, is never an option of either.
    assert all("Add vehicle" not in v.name for v in got)


def test_a_generic_intent_the_operator_finds_no_task_for_is_reported_as_no_task_not_dropped() -> None:
    from accesspath.explore.coverage import assess
    from accesspath.explore.discover import GENERIC_INTENT

    untested = [{"workflow": {"id": "w1", "name": GENERIC_INTENT + "Help", "state": "S4"},
                 "reason": "gave up: the page only has a search box that filters its answers; nothing to submit"},
                {"workflow": {"id": "w2", "name": "Book a tour", "state": "S5"}, "reason": "gave up: no slots"}]
    cov = assess({"states": [], "edges": []}, [], untested)
    got = {w["id"]: w["status"] for w in cov["workflows"]}
    assert got == {"w1": "no_task", "w2": "unexplored"}
    assert cov["workflow_status_counts"] == {"no_task": 1, "unexplored": 1}
