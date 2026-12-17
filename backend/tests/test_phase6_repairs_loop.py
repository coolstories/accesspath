"""Phase 6 repair loop (repair/sandbox.py): selector checks after the mouse user's steps, ARIA-related selectors,
parameter selectors that match nothing, multi-control carry-forward with structural twins, and deterministic
candidates from the evidence. Unit tests use scripted stand-ins for the sandbox runs; the browser tests use the fixtures
in benchmark/sites/t6-repair-fixtures/ (labels proven by test_phase6_repairs.py)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from accesspath.analysis.retest import _outcome, outcome_preserved
from accesspath.browser.executor import CancelToken
from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential
from accesspath.repair import sandbox

B = "/sites/t6-repair-fixtures/"


def A(target: str, **kw) -> TaskStep:
    return TaskStep(action="activate", target=target, **kw)


def task_for(name: str, steps: list[TaskStep]) -> TaskDefinition:
    return TaskDefinition(id="p6l", title="t", objective="t", start_url=get_settings().bench_origin + B + name, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)


def wf_for(name: str, steps: list[TaskStep]):
    t = task_for(name, steps)
    return SimpleNamespace(id="w", name=name, start_url=t.start_url, to_task=lambda prefix, **kw: t)


def pipe_stub(client=None):
    return SimpleNamespace(cancel=CancelToken(), prefix="/sites/", client=client)


# ================================================================= unit: the loop, with scripted runs

def _trace(fail_at: int | None, n: int = 5):
    steps = [SimpleNamespace(index=i, status="failed" if i == fail_at else ("ok" if fail_at is None or i < fail_at else "skipped"),
                             step=TaskStep(action="activate", target=f"step {i}")) for i in range(n)]
    return SimpleNamespace(steps=steps)


class Script:
    """A model that answers from a list, and records the prompts it was given."""

    def __init__(self, answers):
        self.answers, self.prompts = list(answers), []

    async def ask_json(self, kind, system, prompt, **kw):
        self.prompts.append(prompt)
        if not self.answers:
            from accesspath.llm.base import LLMError
            raise LLMError("no more answers")
        return self.answers.pop(0), None


def _setup(monkeypatch, verify, relation=None, later=None):
    monkeypatch.setattr(sandbox, "_verify_specs", verify)
    monkeypatch.setattr(sandbox, "_evidence_prompt", lambda r, feedback: ("evidence\n" + "\n".join(feedback), []))
    monkeypatch.setattr(sandbox, "_candidates", lambda *a: _none_list())
    monkeypatch.setattr(sandbox, "_twin_candidate", lambda *a: _none())

    async def rel(url, selector, anchors, allowed, prefix, params=None):
        return (relation or (lambda s, p: {"count": 1, "anchors": 0, "related": False, "params": {k: 1 for k in (p or {})}}))(selector, params)

    async def probe(pipe, wf, upto, js, arg):
        return (later or (lambda a: []))(arg)

    monkeypatch.setattr(sandbox, "_relation", rel)
    monkeypatch.setattr(sandbox, "_probe_after_steps", probe)


async def _none_list():
    return []


async def _none():
    return None


def _r():
    return {"workflow": {"id": "w", "name": "Renew", "start_url": "http://127.0.0.1/x"}, "verdict": "barrier_confirmed",
            "run_id": "r0", "_report": SimpleNamespace(keyboard=_trace(1), standard=_trace(None), findings=[])}


SPEC_A = {"transform": "listbox_keys", "selector": "#day", "params": {"option_selector": "#days li"}}
SPEC_B = {"transform": "listbox_keys", "selector": "#month", "params": {"option_selector": "#months li"}}


async def test_progress_is_carried_forward_and_an_exact_repeat_does_not_use_a_run(monkeypatch) -> None:
    runs: list[list[dict]] = []

    async def verify(pipe, r, wf, specs, label, passing, workflows, entry):
        runs.append(specs)
        ok = specs == [SPEC_A, SPEC_B]
        rep = SimpleNamespace(run_id=f"run{len(runs)}", verdict="no_barrier" if ok else "barrier_confirmed",
                              verdict_reason="Month cannot be opened by keyboard", keyboard=_trace(None if ok else 3))
        entry.update({"run_id": rep.run_id, "verdict": rep.verdict, "comparison": {}, "regression_sweep": [], "verified": ok})
        return ok, rep

    _setup(monkeypatch, verify)
    model = Script([SPEC_A, SPEC_A, SPEC_B])  # the second answer repeats the first: no run, and the loop asks again
    rec = await sandbox.repair_workflow(pipe_stub(model), _r(), [], {"w": SimpleNamespace(start_url="http://127.0.0.1/x")})
    assert runs == [[SPEC_A], [SPEC_A, SPEC_B]], runs           # the Day fix is kept when Month is added
    assert rec["verified"] and rec["specs"] == [SPEC_A, SPEC_B]
    assert rec["attempts"][0]["progress"] == {"cleared_through_step": 3, "now_fails_at": 4}
    assert "PROGRESS" in model.prompts[1] and "kept" in model.prompts[1]
    assert any("identical to an attempt" in (a.get("error") or "") for a in rec["attempts"])
    assert rec["attempts"][-1]["carried"] == [SPEC_A]


async def test_a_parameter_selector_that_matches_nothing_anywhere_is_rejected_before_any_run(monkeypatch) -> None:
    runs: list = []

    async def verify(pipe, r, wf, specs, label, passing, workflows, entry):
        runs.append(specs)
        entry.update({"run_id": "x", "verdict": "barrier_confirmed", "comparison": {}, "regression_sweep": [], "verified": False})
        return False, SimpleNamespace(run_id="x", verdict="barrier_confirmed", verdict_reason="r", keyboard=_trace(1))

    # At load the guessed option class matches nothing, and neither does any state after the mouse steps.
    _setup(monkeypatch, verify,
           relation=lambda s, p: {"count": 1, "anchors": 1, "related": True, "params": {k: 0 for k in (p or {})}},
           later=lambda a: [{"count": 1, "anchors": 1, "related": True, "params": {"option_selector": 0}}])
    guessed = {"transform": "listbox_keys", "selector": "#day", "params": {"option_selector": ".menu-item"}}
    model = Script([guessed])
    rec = await sandbox.repair_workflow(pipe_stub(model), _r(), [], {"w": SimpleNamespace(start_url="http://127.0.0.1/x")})
    assert runs == []
    assert rec["attempts"][0]["error"] == "a parameter selector matches no element"
    assert len(model.prompts) == 2 and "matched NO element" in model.prompts[1], model.prompts


async def test_a_selector_that_exists_only_after_the_mouse_steps_is_accepted(monkeypatch) -> None:
    runs: list = []

    async def verify(pipe, r, wf, specs, label, passing, workflows, entry):
        runs.append(specs)
        entry.update({"run_id": "x", "verdict": "no_barrier", "comparison": {}, "regression_sweep": [], "verified": True})
        return True, SimpleNamespace(run_id="x", verdict="no_barrier", verdict_reason="", keyboard=_trace(None))

    _setup(monkeypatch, verify,
           relation=lambda s, p: {"count": 0, "anchors": 1, "related": False, "params": {}},
           later=lambda a: [{"count": 0, "anchors": 1, "related": False, "params": {}},
                            {"count": 4, "anchors": 2, "related": True, "params": {}, "context": "<ul>..."}])
    spec = {"transform": "make_button", "selector": "#results li", "params": {}}
    rec = await sandbox.repair_workflow(pipe_stub(Script([spec])), _r(), [], {"w": SimpleNamespace(start_url="http://127.0.0.1/x")})
    assert runs == [[spec]] and rec["verified"]
    assert rec["attempts"][0]["selector_check"]["after_mouse_steps"] is True


def test_an_option_path_is_generalised_to_its_siblings() -> None:
    assert sandbox.generalise("#tlist > li:nth-of-type(3)") == "#tlist > li"
    assert sandbox.generalise("#ctx > li") == "#ctx > li"
    assert sandbox.generalise("div:nth-of-type(2)") == "div"


# ================================================================= browser: the checks and candidates in real pages

@pytest.mark.browser
async def test_an_aria_linked_group_counts_as_related_to_its_failing_label(bench_server, browser_manager) -> None:
    url = get_settings().bench_origin + B + "tabindex-reset"
    rel = await sandbox._relation(url, "#tier", ["#tier-l"], authorized_origins(), "/sites/", {"item_selector": "[role=radio]"})
    assert rel["related"] and rel["params"] == {"item_selector": 3}, rel
    rel = await sandbox._relation(url, "#mname", ["#tier-l"], authorized_origins(), "/sites/")
    assert not rel["related"], rel


@pytest.mark.browser
async def test_the_selector_check_sees_suggestions_that_exist_only_after_typing(bench_server, browser_manager) -> None:
    steps = [TaskStep(action="fill", target="Destination town", value="Fern"), A("Fern Hollow")]
    wf = wf_for("suggest-city", steps)
    at_load = await sandbox._relation(wf.start_url, "#sugg div", ["#city"], authorized_origins(), "/sites/")
    assert at_load["count"] == 0
    # The anchors are the mouse user's path, as the repair prompt gives them: the field and the suggestion clicked.
    later = await sandbox._probe_after_steps(pipe_stub(), wf, 0, sandbox.RELATION_JS, ["#sugg div", ["#city", "#sugg > div:nth-of-type(2)"], {}])
    folded = sandbox._fold([at_load] + later)
    assert folded["count"] >= 2 and folded["related"], (folded, later)


async def _diff(name: str, steps: list[TaskStep], specs: list[dict] | None = None):
    from accesspath.repair.transforms import overlay_script

    return await run_differential(task_for(name, steps), run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                  init_scripts=[overlay_script(specs)] if specs else None)


@pytest.mark.browser
async def test_a_hover_barrier_gets_an_open_on_focus_candidate_that_verifies(bench_server, browser_manager) -> None:
    steps = [TaskStep(action="hover", target="Tour time"), A("12:00"), A("Book tour")]
    rep = await _diff("hover-list", steps)
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    r = {"_report": rep, "workflow": {"id": "w", "name": "Book", "steps": [s.model_dump() for s in steps]}}
    cands = await sandbox._candidates(pipe_stub(), r, wf_for("hover-list", steps))
    hover = next(c for c in cands if c["origin"] == "candidate:hover")
    assert hover["specs"][0] == {"transform": "open_on_focus", "selector": ".tp", "params": {}}, hover
    assert {"transform": "make_button", "selector": "#times > li", "params": {}} in hover["specs"], hover
    fixed = await _diff("hover-list", steps, hover["specs"])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True and _outcome(fixed.keyboard) == {"time": "12:00"}


@pytest.mark.browser
async def test_a_second_control_with_the_same_barrier_is_found_as_the_first_ones_twin(bench_server, browser_manager) -> None:
    steps = [A("Day"), A("14"), A("Month"), A("March"), TaskStep(action="fill", target="Card number", value="LC-9"), A("Renew card")]
    first = [{"transform": "listbox_keys", "selector": "#day-btn", "params": {"option_selector": "#day-list > li"}}]
    rep = await _diff("twin-dropdowns", steps, first)
    fail = sandbox._first_failed(rep.keyboard)
    assert rep.verdict != "no_barrier" and fail is not None and fail >= 2, (rep.verdict, fail, rep.verdict_reason)
    base = await _diff("twin-dropdowns", steps)
    twin = await sandbox._twin_candidate(pipe_stub(), wf_for("twin-dropdowns", steps), base, first, fail)
    assert twin is not None
    extra = twin["specs"][-1]
    assert extra["selector"] == "#month-btn" and "#month-list > li" in extra["params"]["option_selector"], twin
    fixed = await _diff("twin-dropdowns", steps, twin["specs"])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True


@pytest.mark.browser
async def test_the_other_half_of_the_same_widget_is_kin_but_a_neighbouring_widget_is_not(bench_server, browser_manager) -> None:
    """A stepper's "−" beside the "+" that has the barrier may be fixed in the same proposal; the next stepper's
    buttons and unrelated text are neither related nor kin."""
    url = get_settings().bench_origin + "/sites/t6-gestures/stepper-kin"
    plus = "#nights > span:nth-of-type(2)"
    rel = await sandbox._relation(url, plus, [plus], authorized_origins(), "/sites/")
    assert rel["related"], rel
    minus = await sandbox._relation(url, "#nights > span:nth-of-type(1)", [plus], authorized_origins(), "/sites/")
    assert not minus["related"] and minus["kin"], minus
    other = await sandbox._relation(url, "#rooms > span:nth-of-type(2)", [plus], authorized_origins(), "/sites/")
    assert not other["related"] and not other["kin"], other
    note = await sandbox._relation(url, ".note", [plus], authorized_origins(), "/sites/")
    assert not note["kin"], note


def test_folding_page_states_keeps_kin() -> None:
    folded = sandbox._fold([{"count": 1, "anchors": 2, "related": False, "kin": True, "params": {}},
                            {"count": 1, "anchors": 2, "related": False, "kin": False, "params": {}}])
    assert folded["kin"] and not folded["related"]


def test_a_make_button_is_dropped_where_a_keyboard_pattern_already_handles_the_element() -> None:
    from accesspath.repair.transforms import resolve_conflicts

    specs = [{"transform": "make_button", "selector": "#finder", "params": {}},
             {"transform": "listbox_keys", "selector": "#finder", "params": {"option_selector": "#pop > div"}},
             {"transform": "make_button", "selector": "#pop > div", "params": {}},
             {"transform": "release_refocus", "selector": "#tariff", "params": {}}]
    out = resolve_conflicts(specs)
    assert [s["transform"] + s["selector"] for s in out] == ["listbox_keys#finder", "make_button#pop > div", "release_refocus#tariff"]


def test_a_repair_names_an_unnamed_surface_by_what_a_sighted_person_reads_on_it() -> None:
    from accesspath.repair.transforms import name_from_sight, overlay_script

    specs = [{"transform": "pointer_grid", "selector": "#chart", "params": {"steps": "10"}},
             {"transform": "make_button", "selector": "#other", "params": {}},
             {"transform": "draw_on_activate", "selector": "#pad", "params": {"label": "Sign here"}}]
    out = name_from_sight(specs, {"#chart": "Tooth selection chart", "#pad": "Signature drawing area"})
    assert out[0]["params"] == {"steps": "10", "label": "Tooth selection chart"}
    assert out[1]["params"] == {} and out[2]["params"] == {"label": "Sign here"}
    assert "Tooth selection chart" in overlay_script(out)


# ================================================================= run-2: deterministic candidates

def _failed(step: TaskStep, evidence: dict, std_target=None):
    kb = SimpleNamespace(steps=[SimpleNamespace(index=0, status="failed", step=step, evidence=evidence)])
    std = SimpleNamespace(steps=[SimpleNamespace(index=0, status="ok", step=step, target=std_target)])
    return SimpleNamespace(keyboard=kb, standard=std, findings=[])


def _sweep(cycle, body=False):
    return {"direction": "forward", "outcome": "cycle", "cycle": cycle, "includes_body": body}


def test_a_target_a_dialogs_tab_cycle_skips_gets_the_dialog_trap_widened() -> None:
    """creditunion travel notice (run 2): make_button made "Save trip" tabbable, but the dialog's own Tab handler cycled
    through inputs and selects only."""
    tgt = {"fp": "#save", "in_dialog": "#dlg > div", "tabindex": 0, "pointer_only": True}
    rep = _failed(A("Save trip"), {"visible_candidate": tgt, "sweeps": [_sweep(["#a", "#b"]), _sweep(["#b", "#a"])]})
    c = sandbox._trap_candidate(rep, [{"transform": "make_button", "selector": "#save", "params": {}}])
    assert c["specs"] == [{"transform": "make_button", "selector": "#save", "params": {}},
                          {"transform": "release_focus_trap", "selector": "#dlg > div", "params": {}}], c
    # Not a dialog trap: a sweep that passes through the page, or a target outside any dialog.
    assert sandbox._trap_candidate(_failed(A("x"), {"visible_candidate": tgt, "sweeps": [_sweep(["#a"], True), _sweep(["#a"])]}), []) is None
    assert sandbox._trap_candidate(_failed(A("x"), {"visible_candidate": {**tgt, "in_dialog": None},
                                                    "sweeps": [_sweep(["#a"]), _sweep(["#a"])]}), []) is None
    # Run 3: a retry after Escape closed the dialog swept through the page as well; the two sweeps made while it was
    # open are still the evidence.
    c3 = sandbox._trap_candidate(_failed(A("x"), {"visible_candidate": tgt, "sweeps": [_sweep(["#a", "#b"]), _sweep(["#b", "#a"]),
                                                                                         _sweep(["#a", "#nav", "#c"], True)]}), [])
    assert c3 is not None and c3["specs"][-1]["transform"] == "release_focus_trap"
    # The skipped target is not a keyboard control yet (no tabindex): it is made a button too.
    c2 = sandbox._trap_candidate(_failed(A("x"), {"visible_candidate": {**tgt, "tabindex": None},
                                                  "sweeps": [_sweep(["#a"]), _sweep(["#a"])]}), [])
    assert [x["transform"] for x in c2["specs"]] == ["make_button", "release_focus_trap"], c2


async def test_a_drag_onto_one_of_a_set_of_spots_gets_a_keyboard_drag_candidate() -> None:
    """bikeshare suggest (run 2): the model's drop targets ("#map, .drop-area, body") matched nothing like the square the
    mouse user dropped on; the candidate takes every element like that square."""
    step = TaskStep(action="drag", target="Tent marker", value="pitch @ 0.5,0.5", anchor="#tok", value_anchor="#field > div:nth-of-type(8)")
    src = SimpleNamespace(fp="#tok", role="", tag="div", tabindex=None, pointer_only=True, disabled=False)
    r = {"_report": _failed(step, {}, src)}
    cands = await sandbox._candidates(pipe_stub(), r, SimpleNamespace(start_url="about:blank"))
    drag = next(c for c in cands if c["origin"] == "candidate:drag")
    assert drag["specs"] == [{"transform": "keyboard_drag", "selector": "#tok", "params": {"target_selector": "#field > div"}}], drag
    # A slider's handle dragged along its own track is not a drag-and-drop.
    r2 = {"_report": _failed(step.model_copy(update={"value_anchor": "#bar"}), {},
                             SimpleNamespace(fp="#bar > #lev", role="slider", tag="div", tabindex=0, pointer_only=False, disabled=False))}
    assert not [c for c in await sandbox._candidates(pipe_stub(), r2, SimpleNamespace(start_url="about:blank")) if c["origin"] == "candidate:drag"]


@pytest.mark.browser
async def test_a_clicked_svg_shape_gets_a_group_candidate_that_verifies(bench_server, browser_manager) -> None:
    """bikeshare report / sportsclub locker (run 2): the model proposed a pointer grid or buttons on single shapes; the
    candidate makes the repeated shapes of the picture one keyboard group."""
    steps = [A("Mast", anchor="#boat > g:nth-of-type(2) > rect"), A("Start claim")]
    t = task_for("svg-parts", steps).model_copy(update={"visual_labels": {"#boat > g:nth-of-type(2) > rect": "Mast"}})
    rep = await run_differential(t, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    wf = SimpleNamespace(id="w", name="svg-parts", start_url=t.start_url, to_task=lambda prefix, **kw: t)
    cands = await sandbox._candidates(pipe_stub(), {"_report": rep}, wf)
    grp = next(c for c in cands if c["origin"] == "candidate:svg-group")
    assert grp["specs"] == [{"transform": "roving_group", "selector": "#boat", "params": {"item_selector": "#boat > g"}}], grp
    from accesspath.repair.transforms import overlay_script

    fixed = await run_differential(t, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script(grp["specs"])])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True and _outcome(fixed.keyboard) == {"part": "mast"}


@pytest.mark.browser
async def test_a_dialog_that_skips_its_action_is_repaired_by_the_trap_candidate(bench_server, browser_manager) -> None:
    steps = [A("Add a guest"), TaskStep(action="fill", target="Guest name", value="Ada Test"), A("Add to list"), A("Confirm guests")]
    first = [{"transform": "make_button", "selector": "#g-ok", "params": {}}]
    rep = await _diff("modal-skip", steps, first)
    assert rep.verdict != "no_barrier", rep.verdict_reason
    trap = sandbox._trap_candidate(rep, first)
    assert trap is not None and trap["specs"][-1]["transform"] == "release_focus_trap", trap
    fixed = await _diff("modal-skip", steps, trap["specs"])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True


@pytest.mark.browser
@pytest.mark.parametrize("name,steps,want", [
    ("refocus-finder", [TaskStep(action="fill", target="Order number", value="R-5"), TaskStep(action="fill", target="Product code", value="T"),
                        A("Look up a code"), A("TS-40 Toaster"), A("Start return")], {"order": "r-5", "code": "ts-40"}),
    ("refocus-lookup", [TaskStep(action="fill", target="Postcode", value="MI1 2LN"), A("Find address"), A("2 Mill Lane"),
                        TaskStep(action="fill", target="Name", value="Ada Test"), A("Save address")], {"address": "2 mill lane", "name": "ada test"}),
])
async def test_a_field_that_takes_focus_back_until_a_finder_is_used_gets_a_trap_refocus_candidate(bench_server, browser_manager, name, steps, want) -> None:
    """courier customs (run 3): the tariff field took focus back until a code was picked with a click-only finder that
    no step names as the field's; the model proposed only a button for the finder."""
    rep = await _diff(name, steps)
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    r = {"_report": rep, "workflow": {"id": "w", "name": "x", "steps": [s.model_dump() for s in steps]}}
    cands = await sandbox._candidates(pipe_stub(), r, wf_for(name, steps))
    c = next(c for c in cands if c["origin"] == "candidate:trap-refocus")
    assert c["specs"][0]["transform"] == "release_refocus", c
    fixed = await _diff(name, steps, c["specs"])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True and _outcome(fixed.keyboard) == want
