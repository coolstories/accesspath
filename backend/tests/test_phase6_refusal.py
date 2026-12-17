"""Phase 6: a page that refuses the keyboard user's submission with a message that names the control only in part, or
not at all, after the keyboard user typed a suggestion's text instead of picking it. The refusal is attributed to
that step, and the barrier is confirmed; a twin page that accepts the typed name passes. Fixtures:
benchmark/sites/t6-refusal/ (test-only)."""

from __future__ import annotations

import pytest

from accesspath.analysis.retest import _outcome
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential


def _task(name: str) -> TaskDefinition:
    steps = [TaskStep(action="fill", target="Where should your records be sent to?", value="River"),
             TaskStep(action="activate", target="Riverside Health Centre"),
             TaskStep(action="fill", target="Date of birth", value="1990-03-27"),
             TaskStep(action="activate", target="Send records")]
    return TaskDefinition(id="p6r", title="t", objective="t", start_url=get_settings().bench_origin + "/sites/t6-refusal/" + name,
                          steps=steps, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                          planner="ai", max_duration_s=90)


@pytest.mark.browser
async def test_a_click_only_suggestion_with_a_refusal_is_a_barrier_at_the_suggestion(bench_server, browser_manager) -> None:
    rep = await run_differential(_task("clinic-blocked"), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert _outcome(rep.standard) == {"clinic": "riverside health centre", "clinic_id": "c-11", "dob": "1990-03-27"}
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    failed = next(s for s in rep.keyboard.steps if s.status == "failed")
    assert failed.index == 1, (failed.failure_kind, failed.message, failed.notes)


@pytest.mark.browser
async def test_the_same_substitution_on_a_page_that_accepts_typed_names_passes(bench_server, browser_manager) -> None:
    rep = await run_differential(_task("clinic-passable"), run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.keyboard) == {"clinic": "riverside health centre", "clinic_id": "c-11", "dob": "1990-03-27"}



# ---- the refusal localisation itself, on synthetic traces ------------------------------------------------------

from accesspath.analysis.differential import _refusal_divergence  # noqa: E402
from accesspath.models import AgentMode, RunStatus, RunTrace, StepResult  # noqa: E402


def _traces(refusal: str, field_label: str, substitute_at: int | None):
    steps = [TaskStep(action="fill", target=field_label, value="River"), TaskStep(action="activate", target="Riverside Health Centre"),
             TaskStep(action="fill", target="Date of birth", value="1990-03-27"), TaskStep(action="activate", target="Send records")]
    std = RunTrace(run_id="s", mode=AgentMode.STANDARD, task_id="t", start_url="http://x/", status=RunStatus.COMPLETED,
                   steps=[StepResult(index=i, step=st, status="ok",
                                     evidence={"delta": [{"label": field_label}]} if i == 1 else {}) for i, st in enumerate(steps)])
    kb_steps = []
    for i, st in enumerate(steps):
        r = StepResult(index=i, step=st, status="ok", evidence={"new_text": [refusal]} if i == 3 else {})
        if i == substitute_at:
            r.notes.append("equivalent keyboard route: typed 'Riverside Health Centre' into textbox instead of 'Riverside Health Centre'")
        kb_steps.append(r)
    kb = RunTrace(run_id="k", mode=AgentMode.KEYBOARD, task_id="t", start_url="http://x/", status=RunStatus.AMBIGUOUS, steps=kb_steps)
    return std, kb


def test_a_refusal_naming_part_of_the_field_goes_to_the_substituted_step() -> None:
    std, kb = _traces("Choose the shop from the suggestions.", "Which shop is it going back to?", 1)
    got = _refusal_divergence(_task("clinic-blocked"), std, kb)
    assert got is not None and got.index == 1 and got.evidence["refusal"].startswith("Choose the shop")


def test_a_refusal_sharing_no_words_goes_to_the_only_substituted_step() -> None:
    std, kb = _traces("Pick a clinic from the list of matches.", "Where should your records be sent to?", 1)
    got = _refusal_divergence(_task("clinic-blocked"), std, kb)
    assert got is not None and got.index == 1


def test_without_a_substitute_route_an_unrelated_refusal_is_not_attributed() -> None:
    std, kb = _traces("Pick a clinic from the list of matches.", "Where should your records be sent to?", None)
    assert _refusal_divergence(_task("clinic-blocked"), std, kb) is None


def test_inconsistent_trap_evidence_still_confirms_a_target_that_cannot_take_focus() -> None:
    from accesspath.analysis.differential import _confirm
    from accesspath.models import StepResult

    def kb(el):
        return StepResult(index=2, step=TaskStep(action="activate", target="1 Quarry Lane"), status="failed", failure_kind="trap",
                          evidence={"evaluator": {"element": el, "trap_outside_tabbables": 8}})

    std = StepResult(index=2, step=TaskStep(action="activate", target="1 Quarry Lane"), status="ok")
    ok, conf, why = _confirm(kb({"exists": True, "focusable_by_tab": False, "visible": True}), std)
    assert ok and conf == "medium" and "not focusable by Tab" in why
    # A target that CAN take focus, with inconsistent trap evidence, stays unconfirmed.
    assert not _confirm(kb({"exists": True, "focusable_by_tab": True, "visible": True}), std)[0]


async def test_a_plans_earlier_abandoned_tries_are_pruned_when_the_outcome_holds() -> None:
    """dental register / insurer theft claim / venue tour (run 4): the rehearsed plans kept the operator's retries (a
    list opened four times, an attach sequence done twice) and the repaired keyboard runs failed replaying them."""
    from accesspath.explore.operator import has_earlier_repeats, prune_repeats
    from accesspath.models import TaskStep

    def A(t):
        return TaskStep(action="activate", target=t)

    # An attach sequence tried, then done again in full: the first try goes as one stretch.
    plan = [A("Choose from inventory"), A("Laptop photo"), A("Laptop checkbox"), A("Attach selected"),
            A("Choose from inventory"), A("Laptop checkbox"), A("Attach selected"), A("Send claim")]
    needed = {"Laptop checkbox", "Attach selected", "Send claim", "Choose from inventory"}
    checks = []

    async def ok(cand):
        checks.append(len(cand))
        names = [s.target for s in cand]
        # The page needs the inventory opened, then the box ticked, then attached, then sent, in that order.
        try:
            i = names.index("Choose from inventory"); j = names.index("Laptop checkbox", i); k = names.index("Attach selected", j)
            return names.index("Send claim", k) == len(names) - 1
        except ValueError:
            return False

    got = await prune_repeats(plan, ok)
    assert [s.target for s in got] == ["Choose from inventory", "Laptop checkbox", "Attach selected", "Send claim"], got
    # A toggle activated twice on purpose (opened, then closed to reveal the next field) stays when dropping it fails.
    plan2 = [A("Year"), A("2023"), A("Year"), A("Register")]

    async def toggle(cand):
        return [s.target for s in cand].count("Year") == 2
    assert [s.target for s in await prune_repeats(plan2, toggle)] == ["Year", "2023", "Year", "Register"]
    # The final step is never removed, and a plan without repeats is left alone.
    assert not has_earlier_repeats([A("a"), A("b")])
    calls = []

    async def never(cand):
        calls.append(1)
        return False
    assert len(await prune_repeats([A("x")] * 30 + [A("go")], never, budget=5)) == 31 and len(calls) == 5


async def test_a_completed_but_messy_plan_is_performed_again_and_the_cleaner_one_kept(monkeypatch) -> None:
    """dental register (run 4): the plan completed but was 21 steps of retries (a year list opened four times), and the
    repaired keyboard run could not follow it."""
    from types import SimpleNamespace

    from accesspath.explore import operator as op_mod
    from accesspath.explore import pipeline as pl
    from accesspath.models import TaskStep

    def A(t):
        return TaskStep(action="activate", target=t)

    messy = [A("Year"), A("2023"), A("Year"), A("2023"), A("Year"), A("2023"), A("Register")]
    clean = [A("Year"), A("2023"), A("Register")]

    def reh(steps, ok=True):
        return SimpleNamespace(completed=ok, steps=steps, record=lambda: {"plan": len(steps)}, cleaner_than=None, info_line="",
                               reason="completed" if ok else "not completed")

    priors = []
    outs = [reh(messy), reh(clean)]

    async def fake_rehearse(client, wf, prefix, **kw):
        priors.append(kw.get("prior", ""))
        return outs.pop(0)

    monkeypatch.setattr(op_mod, "rehearse", fake_rehearse)
    stub = SimpleNamespace(client=None, prefix="/sites/", cancel=SimpleNamespace(cancelled=False), emit=None,
                           opt=SimpleNamespace(vision=False), over_cost=lambda: False, strong_client=lambda: None,
                           _information_outcome=pl.ExplorationPipeline._information_outcome)
    got = await pl.ExplorationPipeline._rehearse(stub, SimpleNamespace(name="w"))
    assert got.steps == clean and got.cleaner_than == {"plan": 7}
    assert priors[1].startswith("An earlier attempt completed") and "x3" in priors[1]
    assert pl.repeated_steps(messy) == 4 and pl.repeated_steps(clean) == 0
    # A retry that is not cleaner leaves the first plan in place, with the retry recorded.
    outs[:] = [reh(messy), reh(messy, ok=False)]
    got = await pl.ExplorationPipeline._rehearse(stub, SimpleNamespace(name="w"))
    assert got.steps == messy and "retry" in got.cleaner_than


def test_a_name_given_to_an_unnamed_control_during_the_run_reaches_the_matcher() -> None:
    """venue menu tasting (run 4): the operator named the bare arrow buttons ("Hour up"), but the run's observer had a
    copy of the label map made when the run started, so every step naming them found nothing."""
    from accesspath.browser.observer import Observer
    from accesspath.models import ElementDescriptor

    live: dict[str, str] = {}
    obs = Observer(page=None)
    obs.use_visual_labels(live)
    live["#tp-h-up"] = "Hour up"  # added by the operator after the run started
    d = obs._apply(ElementDescriptor(fp="#tp-h-up", tag="button", role="button", name="▲"))
    assert d.visual_label == "Hour up"
    # An empty map given at construction is used as given (shared), not replaced by a fresh one.
    shared: dict[str, str] = {}
    obs2 = Observer(page=None, visual_labels=shared)
    shared["#x"] = "Year list"
    assert obs2._apply(ElementDescriptor(fp="#x", tag="div", name="")).visual_label == "Year list"


def test_the_operator_sees_a_spin_buttons_range() -> None:
    """venue menu tasting (run 4): both models aimed for hour 18 on a spin button that goes from 11 to 16."""
    from accesspath.explore.operator import Operator
    from accesspath.models import ElementDescriptor

    line = Operator.render_controls([ElementDescriptor(fp="#h", tag="div", role="spinbutton", name="Hour", interactive=True,
                                                       valuemin="11", valuemax="16")])
    assert "range=11..16" in line
    plain = Operator.render_controls([ElementDescriptor(fp="#b", tag="button", role="button", name="Go", interactive=True)])
    assert "range=" not in plain
