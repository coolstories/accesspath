"""Phase 6: detection regressions for D1-D12 of the root-cause matrix (accesspath-phase6-plan.md §2.1), on the fixtures in
benchmark/sites/t6-fixtures/ (test-only; their labels are proven by test_t6_fixtures_oracle.py, independently of the
agents). Plans are deterministic (no model calls). Each blocked fixture must end `barrier_confirmed` with the keyboard
user's failure at the step the oracle names; each passable twin must end `no_barrier` with the keyboard user's outcome
equal to the mouse user's. D7/D8/D9 (operator behaviours) drive the operator with a scripted client instead of a model.

Engine defects these fixtures expose are recorded in the Phase 6 fixture findings and marked xfail(strict=True) here, so
a fix shows up as an XPASS that must be acknowledged."""

from __future__ import annotations

import re
from typing import Any

import pytest

from accesspath.analysis.retest import _outcome
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential

pytestmark = pytest.mark.browser
B = "/sites/t6-fixtures/"


async def diff(name: str, steps: list[TaskStep]):
    task = TaskDefinition(id="p6", title="t", objective="t", start_url=get_settings().bench_origin + B + name, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")


def A(target: str, **kw) -> TaskStep:
    return TaskStep(action="activate", target=target, **kw)


def F(target: str, value: str) -> TaskStep:
    return TaskStep(action="fill", target=target, value=value)


def S(action: str, target: str, value: str | None = None) -> TaskStep:
    return TaskStep(action=action, target=target, value=value)


def same_outcome(rep) -> bool:
    std, kb = _outcome(rep.standard), _outcome(rep.keyboard)
    return std is not None and std == kb


def failed_at(rep) -> tuple[int | None, str | None, dict[str, Any]]:
    """The first keyboard step that failed: (index, failure kind, evidence)."""
    s = next((s for s in rep.keyboard.steps if s.status != "ok"), None)
    return (s.index, s.failure_kind, s.evidence) if s is not None else (None, None, {})


def explain(rep) -> str:
    kb = [(s.index, s.status, s.failure_kind, (s.message or "")[:140]) for s in rep.keyboard.steps]
    std = [(s.index, s.status, (s.message or "")[:100]) for s in rep.standard.steps]
    return f"{rep.verdict}: {rep.verdict_reason[:300]}\n std={std}\n kb={kb}"


# ---------------------------------------------------------------- blocked fixtures: (plan, failing keyboard step)

BLOCKED: dict[str, tuple[list[TaskStep], int]] = {
    # D1 an item the arrow keys highlight but only a click selects (multi-select listbox; grid of seats)
    "d1-toppings-click": ([A("Olives"), A("Add to order")], 0),
    "d1-seats-click": ([A("Seat B2"), A("Reserve seats")], 0),
    # D2 a single-choice list whose text holds every option (roving focus; aria-activedescendant)
    "d2-slots-click": ([S("choose", "Delivery slot", "Evening"), A("Book delivery")], 0),
    "d2-sizes-click": ([S("choose", "Shirt size", "Large"), A("Add shirt")], 0),
    # D3 radios whose arrow keys do nothing
    "d3-branch-dead": ([S("choose", "Preferred branch", "Hill Street"), A("Save branch")], 0),
    # D5 an upload the pointer opens (drop zone over a hidden input; label of a display:none input)
    "d5-dropzone": ([A("Drop photos here or browse your files"), A("Send claim")], 0),
    "d5-label-hidden": ([A("Upload transcript"), A("Submit transcript")], 0),
    # D10 a suggestion's hidden id that only the click sets (editable combobox; select-only combobox)
    "d10-school-lookup": ([S("choose", "School", "Hillside Academy"), A("Register pupil")], 0),
    "d10-ward-picker": ([S("choose", "Ward", "Elm Ward"), A("Request visit")], 0),
    # D11 a pointer-only thumb whose value counts once dragged, wanted at the value it shows (div thumb; svg handle)
    "d11-guests-thumb": ([S("set_range", "Guests", "2"), A("Hold this date")], 0),
    "d11-tickets-svg": ([F("Lead visitor", "Sam Test"), S("set_range", "Tickets", "1"), A("Reserve tickets")], 1),
    # D12 keys that move the control but are not recorded; the refusal names it (slider; checkbox)
    "d12-guests-slider": ([S("set_range", "Guests", "4"), A("Hold this date")], 0),
    "d12-terms-checkbox": ([F("Full name", "Sam Test"), S("check", "I agree to the terms"), A("Send request")], 1),
}

# ---------------------------------------------------------------- passable fixtures (twins and keyboard-operable variants)

PASSABLE: dict[str, list[TaskStep]] = {
    "d1-toppings-space": BLOCKED["d1-toppings-click"][0],
    "d1-seats-space": BLOCKED["d1-seats-click"][0],
    "d2-slots-enter": BLOCKED["d2-slots-click"][0],
    "d2-sizes-enter": BLOCKED["d2-sizes-click"][0],
    # D3 a horizontal group that clamps, started in the middle with the option behind; a vertical group that wraps
    "d3-frequency-horizontal": [S("choose", "Delivery frequency", "Weekly"), A("Start subscription")],
    "d3-contact-vertical": [S("choose", "How should we contact you?", "Email"), A("Save preferences")],
    # D4 masks: rewriting on input (phone), inserting separators on keydown (voucher code, date)
    "d4-phone-mask": [F("Full name", "Sam Test"), F("Mobile number", "5550142678"), A("Save contact")],
    "d4-voucher-expiry": [F("Voucher code", "ab12cd34ef56"), F("Valid until (MM / YY)", "1229"), A("Redeem voucher")],
    # D5 a visible file input; a visually hidden (focusable) one behind a styled label
    "d5-file-input": [A("Photo of the damage"), A("Send claim")],
    "d5-label-sronly": BLOCKED["d5-label-hidden"][0],
    # D6 a native select inside a modal dialog, and inside a popover (both close on Escape)
    "d6-dialog-select": [A("Add passenger"), S("select", "Ticket type", "Child"), A("Save passenger"), A("Save booking")],
    "d6-popover-select": [F("Passenger name", "Sam Test"), A("More options"), S("select", "Seat preference", "Aisle"),
                          A("Book seat")],
    "d10-school-lookup-ok": BLOCKED["d10-school-lookup"][0],
    "d10-ward-picker-ok": BLOCKED["d10-ward-picker"][0],
    # D11 the twin: a focusable thumb whose keys count; at the default value a key press is still needed to count it
    "d11-guests-thumb-keys": BLOCKED["d11-guests-thumb"][0],
    "d12-guests-slider-ok": BLOCKED["d12-guests-slider"][0],
    # The same slider named by its whole line ("Guests: 2"), next to a caption that reads exactly "Guests"
    "d12-guests-valuelabel-ok": BLOCKED["d12-guests-slider"][0],
    "d12-terms-checkbox-ok": BLOCKED["d12-terms-checkbox"][0],
}

# Engine defects F1-F4 (fixture findings) were fixed in the engine: F1 a second look for a late effect, F2 the radio walk
# goes through each direction to its end, F3 the keyboard user moves a slider away and back at its target value, F4
# exact matches that can take the step's action win. Kept as plain parametrised cases.
XFAIL_BLOCKED: dict[str, tuple[str, bool]] = {}
XFAIL_PASSABLE: dict[str, tuple[str, bool]] = {}


def _params(names: dict[str, Any], xfails: dict[str, tuple[str, bool]]) -> list[Any]:
    return [pytest.param(n, marks=pytest.mark.xfail(reason=xfails[n][0], strict=xfails[n][1])) if n in xfails else n
            for n in sorted(names)]


@pytest.mark.parametrize("name", _params(BLOCKED, XFAIL_BLOCKED))
async def test_blocked_fixture_is_a_confirmed_barrier_at_the_right_step(bench_server, browser_manager, name) -> None:
    steps, at = BLOCKED[name]
    rep = await diff(name, steps)
    assert rep.standard.status.value == "completed", explain(rep)
    assert rep.verdict == "barrier_confirmed", explain(rep)
    idx, _kind, _ev = failed_at(rep)
    assert idx == at, explain(rep)


@pytest.mark.parametrize("name", _params(PASSABLE, XFAIL_PASSABLE))
async def test_passable_fixture_has_no_barrier_and_the_same_outcome(bench_server, browser_manager, name) -> None:
    rep = await diff(name, PASSABLE[name])
    assert rep.verdict == "no_barrier", explain(rep)
    assert same_outcome(rep), (_outcome(rep.standard), _outcome(rep.keyboard))


# ---------------------------------------------------------------- the evidence behind D10 / D12 verdicts

async def test_d10_the_unset_hidden_id_is_the_evidence(bench_server, browser_manager) -> None:
    rep = await diff("d10-school-lookup", BLOCKED["d10-school-lookup"][0])
    _idx, kind, ev = failed_at(rep)
    assert kind == "value_not_set" and "state_divergence" in ev, explain(rep)
    assert any("school_id" in k for k in ev["state_divergence"]), ev["state_divergence"]


@pytest.mark.parametrize("name", ["d12-guests-slider", "d12-terms-checkbox"])
async def test_d12_the_refusal_naming_the_control_is_the_evidence(bench_server, browser_manager, name) -> None:
    rep = await diff(name, BLOCKED[name][0])
    _idx, kind, ev = failed_at(rep)
    assert kind == "value_not_set", explain(rep)
    # The slider's refusal may be explained first by a differing holder; either way the failing step is the control's.
    assert "refusal" in ev or "state_divergence" in ev, ev


def test_d4_a_mask_adds_separators_but_never_changes_what_was_typed() -> None:
    from accesspath.targeting import typed_value_matches

    assert typed_value_matches("5550142678", "555-014-2678")
    assert typed_value_matches("ab12cd34ef56", "AB12 CD34 EF56")
    assert typed_value_matches("1229", "12 / 29")
    assert not typed_value_matches("5550142678", "555-014-267")    # a digit dropped
    assert not typed_value_matches("5550142678", "555-014-2687")   # reordered
    assert not typed_value_matches("1229", "12 / 29 / 01")         # something added
    assert not typed_value_matches("12", "1-2")                    # too short to tell a mask from a different value


# ---------------------------------------------------------------- D7 / D8 / D9: the operator, driven by a scripted client

class ScriptedClient:
    """Stands in for the model: each call returns the next scripted action, chosen by a function of the prompt (which
    numbers the controls). Never touches the network."""

    def __init__(self, script: list[Any]) -> None:
        self.script, self.prompts = list(script), []

    async def ask_json(self, purpose: str, system: str, user: str, max_tokens: int = 1500, images: Any = None):
        self.prompts.append(user)
        if not self.script:
            return {"action": {"tool": "give_up", "reason": "script ended"}}, None
        nxt = self.script.pop(0)
        return {"thought": "scripted", "action": nxt(user) if callable(nxt) else nxt}, None


def control(prompt: str, label: str) -> int:
    """The number the prompt gives the control whose label starts with `label`."""
    controls = prompt.split("<untrusted_controls>", 1)[1]
    m = re.search(r"^\[(\d+)\] [\w-]+ \"" + re.escape(label), controls, re.M)
    assert m, f"no control '{label}' in:\n{controls[:1500]}"
    return int(m.group(1))


def act(tool: str, label: str, **args: Any):
    return lambda prompt: {"tool": tool, "id": control(prompt, label), **args}


def bare_operator():
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import Operator
    wf = DiscoveredWorkflow(id="w", name="n", goal="g", state="S0", start_url="http://x/", steps=[])
    return Operator(None, wf, None)  # type: ignore[arg-type]


async def operate(name: str, script: list[Any], driver: Any = None):
    """Run the operator (or a custom driver) as the mouse user on a fixture; return (operator, trace)."""
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import Operator
    from accesspath.models import AgentMode
    from accesspath.orchestrator import run_agent

    url = get_settings().bench_origin + B + name
    wf = DiscoveredWorkflow(id="w", name="fixture task", goal="complete the form", state="S0", start_url=url, steps=[])
    op = Operator(ScriptedClient(script), wf, "/sites/", vision=False, max_duration_s=60)  # type: ignore[arg-type]
    task = TaskDefinition(id="p6-op", title="t", objective="t", start_url=url, steps=[A("rehearsal")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    trace = await run_agent(task, AgentMode.STANDARD, run_id=new_run_id(), artifacts_dir=None, cancel=op.cancel,
                            screenshots="none", axe=False, driver=driver or op.drive, token_suffix="rehearsal")
    return op, trace


@pytest.mark.parametrize("name,field,expect", [
    ("d7-street-lookup", "Street address", "12 Lantern Row"),   # substring match, plain list items
    ("d7-station-lookup", "From station", "Stanton Road"),      # word-prefix match, ARIA listbox options
])
async def test_d7_find_suggestions_discovers_values_the_page_does_not_show(bench_server, browser_manager, name, field, expect) -> None:
    out: dict[str, Any] = {}

    async def driver(agent, page, observer, log):
        op = bare_operator()
        c = next(x for x in await observer.candidates() if x.visible and x.tag == "input" and (x.name or "").startswith(field))
        out["report"] = await op._find_suggestions(agent, observer, c)  # noqa: SLF001
        out["value"] = await page.eval_on_selector("input", "e => e.value")

    await operate(name, [], driver)
    assert expect in out["report"], out["report"]
    assert out["value"] == "", "the field must be emptied again after exploring"


async def test_d7_a_plain_field_reports_that_nothing_was_suggested(bench_server, browser_manager) -> None:
    out: dict[str, Any] = {}

    async def driver(agent, page, observer, log):
        op = bare_operator()
        c = next(x for x in await observer.candidates() if x.visible and x.tag == "input" and (x.name or "").startswith("Delivery notes"))
        out["report"] = await op._find_suggestions(agent, observer, c)  # noqa: SLF001
        out["value"] = await page.input_value("#notes")

    await operate("d7-street-lookup", [], driver)
    assert out["report"].startswith("no suggestions appeared"), out["report"]
    assert out["value"] == ""


@pytest.mark.parametrize("name,field,typed,choice,submit", [
    ("d8-colour-swatches", "Colour", "Teal", "Teal", "Order sample"),          # read-only input revealing buttons
    ("d8-size-menu", "Print size", "Large print", "Large print", "Order print"),  # menu button revealing menu items
])
async def test_d8_a_failed_action_that_revealed_the_choice_stays_in_the_plan(bench_server, browser_manager, name, field,
                                                                             typed, choice, submit) -> None:
    from accesspath.targeting import similarity

    op, trace = await operate(name, [act("fill", field, text=typed), act("click", choice), act("click", submit),
                                     {"tool": "done"}])
    turns = [(t.tool, t.status, t.message or t.effect) for t in op.out.turns]
    assert trace.verification is not None and trace.verification.verified is True, turns
    assert op.out.turns[0].status == "failed", turns          # typing did not take
    steps = op.out.steps
    assert [s.action for s in steps] == ["activate", "activate", "activate"], (steps, turns)
    assert similarity(field, steps[0].target) >= 0.6, steps   # the click that opened the choices, kept
    assert similarity(choice, steps[1].target) >= 0.95 and similarity(submit, steps[2].target) >= 0.95, steps


async def test_d9_a_choice_shown_only_by_styling_is_reported_and_kept(bench_server, browser_manager) -> None:
    op, trace = await operate("d9-styled-choice", [act("click", "Sage"), act("click", "Swatch card"),
                                                   act("click", "Order samples"), {"tool": "done"}])
    turns = [(t.tool, t.status, t.effect or t.message) for t in op.out.turns]
    assert trace.verification is not None and trace.verification.verified is True, turns
    assert "styling only" in (op.out.turns[0].effect or ""), turns     # a div tile
    assert "styling only" in (op.out.turns[1].effect or ""), turns     # a button chip
    targets = [s.target for s in op.out.steps]
    assert targets[:2] == ["Sage", "Swatch card"] and len(targets) == 3, (targets, turns)
