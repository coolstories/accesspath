"""Phase 5: functional equivalence and reliability. Regression tests for every Phase 4 failure class, on the fixtures
in benchmark/sites/t5-fixtures/ (test-only; their labels are proven by test_t5_fixtures_oracle.py).

Written before the fixes (accesspath-phase5-plan.md T1). Each passable fixture must end `no_barrier` with the keyboard
user's submission equal to the mouse user's; each blocked fixture must stay `barrier_confirmed`."""

from __future__ import annotations

import pytest

from accesspath.analysis.retest import _outcome
from accesspath.config import get_settings
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential

pytestmark = pytest.mark.browser
B = "/sites/t5-fixtures/"


async def diff(name: str, steps: list[TaskStep]):
    task = TaskDefinition(id="p5", title="t", objective="t", start_url=get_settings().bench_origin + B + name, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")


def A(target: str, **kw) -> TaskStep:
    return TaskStep(action="activate", target=target, **kw)


def same_outcome(rep) -> bool:
    std, kb = _outcome(rep.standard), _outcome(rep.keyboard)
    return std is not None and std == kb


# ---------------------------------------------------------------- WS1 semantic owner (radio cards, svg labels, headings)

PASSABLE_OWNER = {
    "radio-cards": [TaskStep(action="fill", target="Full name", value="A Test"), A("Express"), A("Place order")],
    "radio-svg": [A("Medium"), A("Rent locker")],
    "aria-radios": [TaskStep(action="fill", target="Order reference", value="R-1"), A("Continue"),
                    TaskStep(action="choose", target="How would you like to receive it?", value="Post to me 2 days"), A("Confirm")],
}


@pytest.mark.parametrize("name", sorted(PASSABLE_OWNER))
async def test_styled_controls_are_operated_through_the_form_control_they_stand_for(bench_server, browser_manager, name) -> None:
    rep = await diff(name, PASSABLE_OWNER[name])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert same_outcome(rep)


async def test_click_only_div_cards_have_no_owner_and_stay_a_barrier(bench_server, browser_manager) -> None:
    rep = await diff("div-cards", [A("Plus"), A("Subscribe")])
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


# ---------------------------------------------------------------- WS2 functional equivalence

async def test_a_keyboard_equivalent_with_the_same_outcome_clears_a_pointer_only_widget(bench_server, browser_manager) -> None:
    rep = await diff("pins-select", [A("Old Mill"), A("Reserve")])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert same_outcome(rep) and _outcome(rep.keyboard) == {"station": "old mill"}


async def test_an_equivalent_that_cannot_produce_the_same_outcome_does_not_clear_the_barrier(bench_server, browser_manager) -> None:
    rep = await diff("pins-partial", [A("Old Mill"), A("Reserve")])
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


# ---------------------------------------------------------------- WS5 standard-agent recovery

async def test_standard_agent_recovers_from_a_sticky_header_and_collapsed_sections(bench_server, browser_manager) -> None:
    rep = await diff("sticky", [TaskStep(action="fill", target="Street", value="1 Test Row"),
                                TaskStep(action="fill", target="Town", value="Testford"), A("Save address")])
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.verdict == "no_barrier", rep.verdict_reason
    rep = await diff("accordion", [TaskStep(action="fill", target="Your doctor's practice", value="Hill Surgery"),
                                   A("Send history")])
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.verdict == "no_barrier", rep.verdict_reason


async def test_standard_agent_completes_a_drag_only_decision_and_the_keyboard_barrier_is_confirmed(bench_server, browser_manager) -> None:
    rep = await diff("drag-decision", [TaskStep(action="fill", target="Job number", value="J-1"),
                                       TaskStep(action="drag", target="Decision", value="Approve for print"),
                                       A("Send decision")])
    assert rep.standard.status.value == "completed", rep.standard.status_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


# ---------------------------------------------------------------- WS6 another day is another outcome

async def test_another_day_of_showtimes_is_a_confirmed_barrier(bench_server, browser_manager) -> None:
    today = await diff("showtimes", [A("19:30"), TaskStep(action="fill", target="Email", value="a@example.test"), A("Book seats")])
    assert today.verdict == "no_barrier", today.verdict_reason
    other = await diff("showtimes", [A("Next day"), A("20:00"), TaskStep(action="fill", target="Email", value="a@example.test"),
                                     A("Book seats")])
    assert other.verdict == "barrier_confirmed", other.verdict_reason


# ---------------------------------------------------------------- WS8 repairs that must preserve the user's choice

async def diff_with(name: str, steps: list[TaskStep], specs: list[dict]):
    from accesspath.repair.transforms import overlay_script

    task = TaskDefinition(id="p5r", title="t", objective="t", start_url=get_settings().bench_origin + B + name, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=90)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                  init_scripts=[overlay_script(specs)])


@pytest.mark.parametrize("spec", [
    {"transform": "keyboard_drag", "selector": "#knob", "params": {"target_selector": ".ends span:last-child"}},
    {"transform": "slider_keys", "selector": "#knob", "params": {"track_selector": "#track"}},
])
async def test_a_drag_decision_repair_keeps_the_users_decision(bench_server, browser_manager, spec) -> None:
    from accesspath.analysis.retest import outcome_preserved

    rep = await diff_with("drag-decision", [TaskStep(action="fill", target="Job number", value="J-1"),
                                            TaskStep(action="drag", target="Decision", value="Approve for print"),
                                            A("Send decision")], [spec])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert outcome_preserved(rep) is True and _outcome(rep.keyboard) == {"job": "j-1", "decision": "approve for print"}


async def test_a_grid_of_click_only_cells_is_repaired_with_a_roving_group_and_keeps_the_chosen_cell(bench_server, browser_manager) -> None:
    from accesspath.analysis.retest import outcome_preserved

    rep = await diff_with("day-grid", [A("Tue 10:30"), A("Book visit")],
                          [{"transform": "roving_group", "selector": ".grid", "params": {"item_selector": ".cell"}}])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert outcome_preserved(rep) is True and _outcome(rep.keyboard) == {"slot": "tue 10:30"}


# ---------------------------------------------------------------- WS4 grounded anchors

async def _reserve_fps() -> dict[str, str]:
    from accesspath.browser.observer import Observer
    from accesspath.browser.session import authorized_origins, get_browser_manager

    async with get_browser_manager().isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(get_settings().bench_origin + B + "twin-reserve")
        cands = [c for c in await Observer(page).candidates() if c.visible and (c.name or c.text) == "Reserve"]
    return {c.tag: c.fp for c in cands}


async def test_an_anchor_decides_between_same_text_controls_and_never_lets_the_accessible_twin_stand_in(bench_server, browser_manager) -> None:
    fps = await _reserve_fps()
    assert set(fps) == {"button", "div"}
    # The mouse user reserved row B (the click-only div): the keyboard user must reach THAT control, not row A's button.
    rep_b = await diff("twin-reserve", [A("Reserve", anchor=fps["div"]), A("Confirm reservation")])
    assert rep_b.verdict == "barrier_confirmed", rep_b.verdict_reason
    assert _outcome(rep_b.standard) == {"plot": "b"}
    rep_a = await diff("twin-reserve", [A("Reserve", anchor=fps["button"]), A("Confirm reservation")])
    assert rep_a.verdict == "no_barrier", rep_a.verdict_reason
    assert same_outcome(rep_a) and _outcome(rep_a.keyboard) == {"plot": "a"}


def test_the_operator_grounds_a_same_text_control_with_an_anchor_instead_of_refusing() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.operator import Operator
    from accesspath.models import ElementDescriptor

    a = ElementDescriptor(fp="tr:nth-child(1) button", tag="button", role="button", name="Reserve", interactive=True)
    b = ElementDescriptor(fp="tr:nth-child(2) div", tag="div", name="Reserve", text="Reserve", interactive=True, pointer_only=True)
    assert Operator.describe_target(b, [a, b]) is None  # text alone cannot tell them apart
    op = Operator(None, DiscoveredWorkflow(id="w", name="n", goal="g", state="S0", start_url="http://x/", steps=[]), None)  # type: ignore[arg-type]
    step, why = op._to_step("click", {}, b, [a, b], [a, b])
    assert why == "" and step is not None and step.target == "Reserve" and step.anchor == b.fp


def test_evidence_categories_are_strict() -> None:
    from accesspath.explore.coverage import assess, workflow_status

    passed = {"workflow": {"id": "w1", "name": "Book", "state": "S1"}, "verdict": "no_barrier", "attempts": []}
    other_day = {"workflow": {"id": "w1-ov", "name": "Book (different day)", "state": "S1"}, "verdict": "barrier_confirmed",
                 "confirmed": True, "variant_of": "w1", "outcome_variant": {"field": "day", "new_value": "tuesday"},
                 "attempts": [{"kind": "initial"}, {"kind": "repeat"}]}
    assert workflow_status(passed, [other_day])[0] == "partially_accessible"
    assert workflow_status(passed)[0] == "accessible"
    assert workflow_status({**passed, "equivalent": {"routes": ["select 'Old Mill' in Station"]}})[0] == "accessible_via_equivalent"
    assert workflow_status({**passed, "verdict": "barrier_confirmed"})[0] == "inconclusive"  # one run, no repeat
    c = assess({"states": [], "edges": []}, [passed, other_day],
               untested=[{"workflow": {"id": "u1", "name": "Pay", "state": "S2"}, "reason": "budget: AI cost ceiling"}],
               budget={"cost_usd": 0.05, "cost_ceiling_usd": 0.045, "ceilings_hit": ["AI cost"]})
    assert c["workflow_status_counts"] == {"confirmed_barrier": 1, "partially_accessible": 1, "unexplored": 1}
    assert c["budget"]["ceilings_hit"] == ["AI cost"]
    assert not any(w["status"].startswith("accessible") for w in c["workflows"] if w["id"] in {"u1"})


def test_a_default_the_plan_never_chose_is_a_free_choice_but_personal_text_is_not() -> None:
    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import free_choice

    wf = DiscoveredWorkflow(id="w", name="n", goal="g", state="S0", start_url="http://x/",
                            steps=[A("19:30"), TaskStep(action="fill", target="Email", value="a@example.test"), A("Book seats")])
    assert free_choice(wf, {"time": "19:30", "email": "a@example.test", "day": "monday 7 june"}) == ("day", "monday 7 june")
    assert free_choice(wf, {"time": "19:30", "email": "a@example.test", "full_name": "jo test"}) is None


# ---------------------------------------------------------------- WS5 drag recovery

async def test_a_long_press_drag_onto_a_textless_box_is_completed_by_the_mouse_user_and_stays_a_keyboard_barrier(bench_server, browser_manager) -> None:
    rep = await diff("hold-drag", [TaskStep(action="drag", target="Riverside Hall", value="drop area", value_anchor="#box"),
                                   A("Save choice")])
    assert rep.standard.status.value == "completed", rep.verdict_reason
    assert _outcome(rep.standard) == {"venue": "riverside hall"}
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


async def test_a_snapping_slider_repair_moves_a_notch_per_key_and_reaches_the_users_value(bench_server, browser_manager) -> None:
    from accesspath.analysis.retest import outcome_preserved

    steps = [TaskStep(action="drag", target="Monthly limit", value="$50"), A("Save limit")]
    base = await diff("snap-slider", steps)
    assert base.verdict == "barrier_confirmed", base.verdict_reason
    assert _outcome(base.standard) == {"amount": "50"}
    rep = await diff_with("snap-slider", steps, [{"transform": "slider_keys", "selector": "#thumb", "params": {"track_selector": "#thumb", "steps": "10"}}])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert outcome_preserved(rep) is True, (_outcome(rep.standard), _outcome(rep.keyboard), [s.notes for s in rep.keyboard.steps])


def test_a_chosen_session_is_part_of_the_outcome_but_a_session_id_is_not() -> None:
    from types import SimpleNamespace

    t = SimpleNamespace(submissions=[{"body": {"fields": {"session": "Sun 18 Oct, 14:00", "session_id": "abc", "SESSIONID": "x",
                                                          "csrf_token": "y", "email": "a@example.test"}}}])
    assert _outcome(t) == {"session": "sun 18 oct, 14:00", "email": "a@example.test"}


# ---------------------------------------------------------------- WS8 transform robustness (dev5 = heldout4 pages,
# development data since Phase 5 engine work began; the classes are generic, the pages are where they were seen)

async def diff_url(path: str, steps: list[TaskStep], specs: list[dict]):
    from accesspath.repair.transforms import overlay_script

    task = TaskDefinition(id="p5d", title="t", objective="t", start_url=get_settings().bench_origin + path, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=120)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                  init_scripts=[overlay_script(specs)])


DEV5_REPAIRS = {
    # keyboard_drag: every element the destination selector names is a drop target (three ranking slots).
    "ranking-slots": ("/sites/h4-tools/wishlist",
                      [TaskStep(action="drag", target="Pressure washer", value="1. Drop a tool here"),
                       TaskStep(action="drag", target="Tile cutter", value="2. Drop a tool here"),
                       TaskStep(action="drag", target="Log splitter", value="3. Drop a tool here"),
                       TaskStep(action="fill", target="Member number", value="M-48213"), A("Send my vote")],
                      [{"transform": "keyboard_drag", "selector": "#pool > li", "params": {"target_selector": "#rank > li"}}]),
    # open_on_focus named on the trigger button: the CSS :hover rule is on its container.
    "hover-menu-trigger": ("/sites/h4-council/public-speaking",
                           [TaskStep(action="fill", target="Your name", value="Alex Hartley"),
                            TaskStep(action="fill", target="Email", value="alex.hartley@example.test"),
                            A("Choose an agenda item ▾"), A("Item 4: Market Square paving contract"),
                            TaskStep(action="choose", target="Will you be speaking", value="In support"), A("Register to speak")],
                           [{"transform": "open_on_focus", "selector": "#ps-toggle", "params": {}}]),
    # roving_group: one Tab stop, even when the page cycles Tab inside the list.
    "roving-tab-exit": ("/sites/h4-ferry/group",
                        [TaskStep(action="fill", target="Organiser's name", value="Alex Morgan"),
                         TaskStep(action="fill", target="Group size", value="12"),
                         TaskStep(action="select", target="Date", value="Saturday 19 September"), A("10:40"),
                         TaskStep(action="fill", target="Anything we should know?", value="Coach party"), A("SEND GROUP REQUEST")],
                        [{"transform": "roving_group", "selector": "#g-times", "params": {"item_selector": ".t"}}]),
    # slider_keys on a snapping slider whose track the model named as the handle itself.
    "snapping-slider": ("/sites/h4-bikeshare/topup",
                        [TaskStep(action="drag", target="Amount to add each time", value="$50"),
                         TaskStep(action="check", target="I authorise Riverline to charge my saved payment method"),
                         A("Save auto top-up")],
                        [{"transform": "slider_keys", "selector": "#tu-thumb", "params": {"track_selector": "#tu-thumb", "steps": "10"}}]),
}


@pytest.mark.parametrize("name", sorted(DEV5_REPAIRS))
async def test_dev5_repairs_verify_and_keep_the_users_choice(bench_server, browser_manager, name) -> None:
    from accesspath.analysis.retest import outcome_preserved

    path, steps, specs = DEV5_REPAIRS[name]
    rep = await diff_url(path, steps, specs)
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert outcome_preserved(rep) is True, (_outcome(rep.standard), _outcome(rep.keyboard))


async def test_a_control_that_takes_focus_back_is_named_in_the_finding(bench_server, browser_manager) -> None:
    # The page refocuses its lookup with setTimeout(0), which races the agent's next key. Either the keyboard user is
    # stuck at the radio because the lookup takes focus back (named in the finding), or the radio is chosen first and the
    # keyboard user is stopped at the lookup's click-only suggestion itself. Both are the lookup's barrier; never a pass.
    steps = [TaskStep(action="fill", target="Postcode", value="FB1 2A"), TaskStep(action="choose", target="Bin size", value="240 litre"),
             A("FB1 2AB"), A("Register bin")]
    rep = await diff("refocus-lookup", steps)
    if rep.verdict == "inconclusive":
        rep = await diff("refocus-lookup", steps)
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    failed = next(s for s in rep.keyboard.steps if s.status == "failed")
    if "focus_returned_to" in failed.evidence:
        assert failed.evidence["focus_returned_to"]["fp"] == "#pc"
        assert any("Postcode" in f.observed and "takes focus back" in f.observed for f in rep.findings if f.blocking)
    else:
        assert failed.step.target == "FB1 2AB" and failed.failure_kind == "unreachable", failed.message


# ---------------------------------------------------------------- APG composites (dev5 FPs) and their blocked twins

APG_PASSABLE = {
    "activedescendant-multiselect": ("/sites/h4-tools/volunteer",
                                     [TaskStep(action="fill", target="Name", value="Jordan Ellery"),
                                      TaskStep(action="fill", target="Email", value="jordan.ellery@example.test"),
                                      A("Tuesday"), A("Saturday"),
                                      TaskStep(action="select", target="What would you like to do?", value="Repair cafe"), A("Sign me up")]),
    "roving-date-grid": ("/sites/h4-pharmacy/flu-jab",
                         [TaskStep(action="fill", target="Patient name", value="Jordan Ellery"),
                          TaskStep(action="fill", target="Mobile number", value="07700900123"),
                          TaskStep(action="select", target="Why are you having the vaccine?", value="Aged 65 or over"),
                          A("Friday 2 October"), A("09:20"), A("Book my vaccination")]),
    "combobox-driven-listbox": ("/sites/h4-bikeshare/reserve",
                                [A("Mill Quay (7 bikes)"), A("Continue"), A("Classic bike"), A("Hold this bike")]),
}


@pytest.mark.parametrize("name", sorted(APG_PASSABLE))
async def test_apg_composites_are_operated_with_their_keys(bench_server, browser_manager, name) -> None:
    path, steps = APG_PASSABLE[name]
    task = TaskDefinition(id="p5a", title="t", objective="t", start_url=get_settings().bench_origin + path, steps=steps,
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), planner="ai",
                          max_duration_s=120)
    rep = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert same_outcome(rep)


@pytest.mark.parametrize("name,steps", [
    ("dead-listbox", [A("Tuesday"), A("Sign up")]),
    ("dead-grid", [A("9 March"), A("Book collection")]),
    ("dead-combo", [A("Mill Quay"), A("Continue")]),
])
async def test_the_same_composites_with_dead_keys_stay_barriers(bench_server, browser_manager, name, steps) -> None:
    rep = await diff(name, steps)
    assert rep.standard.status.value == "completed", rep.verdict_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


async def test_a_drop_anchor_on_the_zones_inner_label_still_accepts_the_zone_itself(bench_server, browser_manager) -> None:
    """dev4 (heldout3) permits dumpster, steps as the operator recorded them: the drop destination's anchor is the
    zone's inner <span> label; after the repair the zone (its parent) is the keyboard control. The anchor breaks ties;
    it must not demand the span itself (dev run 1: the verified-in-isolation repair was rejected in the run)."""
    from accesspath.analysis.retest import outcome_preserved

    steps = [TaskStep(action="fill", target="Address", value="142 Maple Grove Lane", anchor="#d-addr"),
             TaskStep(action="fill", target="Delivery date", value="2026-05-12", anchor="#d-start"),
             TaskStep(action="select", target="How long?", value="7 days", anchor="#d-days"),
             TaskStep(action="drag", target="Container", value="Driveway", anchor="#bin",
                      value_anchor="#dump > div:nth-of-type(3) > div > div:nth-of-type(2) > div:nth-of-type(1) > span"),
             TaskStep(action="activate", target="Request placement", anchor="#dump > button")]
    base = await diff_url("/sites/portal-permits/dumpster", steps, [])
    assert base.verdict == "barrier_confirmed", base.verdict_reason
    rep = await diff_url("/sites/portal-permits/dumpster", steps,
                         [{"transform": "keyboard_drag", "selector": "#bin", "params": {"target_selector": ".zone[data-zone=\"Driveway\"]"}}])
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert outcome_preserved(rep) is True


# ---- dev run 1 (dev5 = heldout4, development data) failure classes ------------------------------------------

async def eq_url(path: str, steps: list[TaskStep], visual_labels: dict[str, str] | None = None):
    """A differential with the equivalence pass, as the exploration pipeline runs it."""
    task = TaskDefinition(id="p5e", title="t", objective="t", start_url=get_settings().bench_origin + path, steps=steps,
                          allowed_path_prefix="/sites/", visual_labels=visual_labels or {},
                          completion=CompletionCondition(submission=True), planner="ai", max_duration_s=120)
    return await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai", equivalence=True)


async def test_an_inline_apg_listbox_is_operated_with_arrow_keys(bench_server, browser_manager) -> None:
    """dev5 cinema rsvp (dev run 1 FP): an always-visible listbox with aria-activedescendant has no active option until
    a key is pressed. Visible options are not an open popup that needs no key: ArrowDown makes the first one active."""
    steps = [TaskStep(action="select", target="Choose a screening", value="Preview: The Glass Orchard · Tue 12 Jan 18:30"),
             TaskStep(action="select", target="Guests", value="1"),
             TaskStep(action="fill", target="Member number", value="482913"), A("Reserve my place")]
    rep = await eq_url("/sites/h4-cinema/rsvp", steps)
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.keyboard) == _outcome(rep.standard)


async def test_a_pointer_gesture_that_changed_nothing_is_not_repeated_by_the_equivalent_route(bench_server, browser_manager) -> None:
    """dev5 tool-library bench booking (dev run 1 FP): the mouse user clicked a taken slot on a canvas timeline (no value
    changed), later chose with the native selects, then dragged a free range. The keyboard user, with the same selects,
    reaches exactly the mouse user's submission; the barrier clears only because the submissions are equal."""
    steps = [TaskStep(action="fill", target="Member number", value="M-73950", anchor="#bb-member"),
             TaskStep(action="select", target="Bench", value="Lathe bench", anchor="#bb-bench"),
             TaskStep(action="point", target="Booking timeline grid", value="0.350,0.500", anchor="#bench"),
             TaskStep(action="select", target="Start", value="10:00", anchor="#bb-start"),
             TaskStep(action="select", target="Length", value="2 hours", anchor="#bb-hours"),
             TaskStep(action="drag", target="Booking timeline grid", value="Booking timeline grid", anchor="#bench", value_anchor="#bench"),
             A("Book bench time")]
    rep = await eq_url("/sites/h4-tools/bench-booking", steps, {"#bench": "Booking timeline grid"})
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert rep.equivalent and rep.equivalent["original_failure"]["kind"] == "unreachable"
    assert _outcome(rep.keyboard) == _outcome(rep.standard)


async def test_a_signature_pad_drawing_is_an_effect_and_stays_a_barrier(bench_server, browser_manager) -> None:
    """dev5 vet surgery consent (dev run 1 FN, inconclusive): the operator's drag on the pad drew (its pointer moves), but
    a drawing changes nothing in the DOM, so it was judged to have no effect and dropped from the plan. A changed canvas
    now counts as an effect. The pad has no keyboard way to sign: a confirmed barrier (the no-op rule does not apply)."""
    steps = [TaskStep(action="fill", target="Owner's full name", value="Jordan Ellery"),
             TaskStep(action="choose", target="Estimate", value="I accept the estimate of 310.00"),
             TaskStep(action="check", target="Biscuit will have no food after 10 pm the night before"),
             TaskStep(action="drag", target="Signature", value="Signature", anchor="#sig", value_anchor="#sig"),
             A("Sign and send consent")]
    rep = await eq_url("/sites/h4-vet/surgery-consent", steps, {"#sig": "Signature"})
    assert rep.standard.status.value == "completed", rep.verdict_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


async def test_choose_under_a_question_caption_stays_in_that_question(bench_server, browser_manager) -> None:
    """dev5 dental history (dev run 1 FN, inconclusive): 'No' under the allergy question resolved to the caption, and the
    option search clicked the first 'No' on the page (another question's). Below the fold, the header whose top edge
    shows but whose middle does not must be scrolled to. The accordion headers are click-only: a confirmed barrier."""
    steps = [TaskStep(action="fill", target="Your doctor's practice", value="Riverside Medical Centre"),
             TaskStep(action="choose", target="Do you smoke or vape?", value="No"), A("2. Medicines"),
             TaskStep(action="fill", target="Medicines you take regularly", value="None"), A("3. Allergies"),
             TaskStep(action="choose", target="Are you allergic to penicillin, latex or local anaesthetic?", value="No"),
             A("4. Previous dental care"), TaskStep(action="select", target="Last visit to a dentist", value="Within a year"),
             TaskStep(action="fill", target="Patient name", value="Alex Morgan"), A("Submit medical history")]
    rep = await eq_url("/sites/h4-dental/history", steps)
    out = _outcome(rep.standard)
    assert out and out.get("allergy") == "no" and out.get("smoke") == "no", rep.verdict_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


async def test_a_ring_shaped_svg_part_is_clicked_on_its_rim(bench_server, browser_manager) -> None:
    """dev5 bike-share report: the rear wheel is a ring whose middle is empty (another part shows through). A person
    clicks the rim; the hit test finds a point where the shape itself is."""
    from accesspath.browser.observer import Observer
    from accesspath.browser.session import authorized_origins

    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(get_settings().bench_origin + "/sites/h4-bikeshare/report")
        hit = await Observer(page).hit_test("#bike > g:nth-of-type(1)")
    assert hit.get("ok") is True
    assert (hit.get("top") or {}).get("fp", "").startswith("#bike > g:nth-of-type(1)")


def test_a_symbol_only_name_takes_the_visual_label_the_operator_gave() -> None:
    """dev5 print-shop proof (dev run 1 FN, unexplored): a pointer knob named only '⇆'. The matcher cannot use a symbol,
    so every step aimed at it failed (not_found) and the rehearsal ran out of budget. A symbol-only name counts as no
    name: the operator must name it, and that name grounds the step for both agents."""
    from accesspath.browser.observer import Observer, readable
    from accesspath.explore.operator import _label
    from accesspath.models import ElementDescriptor

    assert not readable("⇆") and not readable("× ▶") and readable("Step 2") and readable("Ž")
    knob = ElementDescriptor(fp="#knob", tag="span", text="⇆")
    named = Observer(None, {"#knob": "Slide handle"})._apply(knob.model_copy())
    assert named.visual_label == "Slide handle" and _label(named) == "Slide handle"
    plain = ElementDescriptor(fp="#b", tag="button", text="Approve")
    assert Observer(None, {"#b": "Other"})._apply(plain.model_copy()).visual_label in (None, "")


def test_what_changed_is_the_lines_that_appeared_not_the_whole_page() -> None:
    """dev5 museum research room (dev run 1 FN): the page text was one collapsed line, so an error message was reported as
    the first 240 characters of the whole page and the operator never saw it."""
    from accesspath.explore.operator import Operator

    before = "Book a research room\nEnter your reader's ticket number, for example R-1234.\nDate"
    after = before + "\nPlease enter a ticket number in the form R-1234."
    summary, _, changed, _ = Operator.describe_change([], [], "u", "u", 0, 0, before, after)
    assert changed and "Please enter a ticket number in the form R-1234." in summary and "Book a research room" not in summary


# ---- dev run 2 (dev5, development data) ---------------------------------------------------------------------------

async def test_a_key_pressed_on_a_star_icon_goes_through_the_radio_it_stands_for(bench_server, browser_manager) -> None:
    """dev5 tools donate (dev run 2 FP): the mouse user clicked a star icon (checking its hidden native radio, which
    took focus) and pressed Enter. The keyboard user selects that radio with its own keys, then presses Enter."""
    steps = [TaskStep(action="fill", target="What are you donating?", value="Cordless drill"),
             TaskStep(action="select", target="Category", value="Power tools"), A("Choose a drop-off day"),
             TaskStep(action="choose", target="Drop-off day", value="Saturday morning"),
             TaskStep(action="press", target="4 star rating", value="Enter", context="Condition",
                      anchor="#stars > label:nth-of-type(4) > svg > path")]
    rep = await eq_url("/sites/h4-tools/donate", steps, {"#stars > label:nth-of-type(4) > svg > path": "4 star rating"})
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.keyboard) == _outcome(rep.standard)


async def test_an_option_scrolled_out_of_its_list_is_scrolled_to_not_closed(bench_server, browser_manager) -> None:
    """dev5 dental register (dev run 2 FN, inconclusive): '14' was below the visible part of the day list. A person
    turns the wheel over the list; pressing Escape (closing it) is not the recovery. The day pickers open on click
    only: a confirmed barrier."""
    steps = [TaskStep(action="fill", target="First name", value="Jordan"), TaskStep(action="fill", target="Last name", value="Ellery"),
             A("Day", context="Date of birth"), A("14"), A("Month", context="Date of birth"), A("March"),
             A("Year", context="Date of birth"), A("2026"), TaskStep(action="fill", target="Mobile number", value="07700900123"),
             TaskStep(action="fill", target="Email", value="jordan.ellery@example.test"),
             TaskStep(action="select", target="Preferred dentist", value="Dr Mara Lindqvist"), A("Register with Harbourview")]
    rep = await eq_url("/sites/h4-dental/register", steps)
    assert (_outcome(rep.standard) or {}).get("dob") == "14 march 2026", rep.verdict_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


def test_the_operator_is_told_when_its_name_belongs_to_another_control() -> None:
    """dev5 cinema preorder (dev run 2 FN): the operator clicked the '−' button 20 times calling it '+'."""
    from accesspath.explore.operator import Operator
    from accesspath.models import ElementDescriptor

    minus = ElementDescriptor(fp="#m", tag="span", text="−", visible=True)
    plus = ElementDescriptor(fp="#p", tag="span", text="+", visible=True)
    op = Operator.__new__(Operator)
    step, why = op._to_step("click", {"id": 1, "name": "+"}, minus, [minus, plus], [minus, plus])
    assert step is None and "[2]" in why and "'−'" in why


async def test_activating_a_native_radio_goes_through_its_group(bench_server, browser_manager) -> None:
    """dev4 cowork locker (dev run 3 FN, inconclusive): 'activate' on the middle radio of an unchecked native group. The
    group has one Tab stop; the keyboard user enters it and arrows to the radio. The '+' steppers are click-only spans:
    the barrier is confirmed there, not at the radio."""
    steps = [TaskStep(action="fill", target="Member name", value="Jordan Ellery"), A("Medium (backpack)"),
             TaskStep(action="point", target="+", value="0.5,0.5"), TaskStep(action="point", target="+", value="0.5,0.5"),
             A("Rent locker")]
    rep = await eq_url("/sites/portal-cowork/locker", steps)
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason
    failed = next(s for s in rep.keyboard.steps if s.status == "failed")
    assert failed.step.target == "+", failed.message


# ---- dev run 3 (dev5, development data) ---------------------------------------------------------------------------

async def test_a_second_choice_typed_into_a_list_waits_for_type_ahead_to_reset(bench_server, browser_manager) -> None:
    """dev5 tools bench booking (dev run 3 FP): the equivalent route typed '11:00' into Start and, under a second later,
    '14:00'. Type-ahead read '11:0014:00' and matched nothing. A person pauses; the keyboard agent now does too, and the
    timeline's equivalent controls give the mouse user's exact booking."""
    G = "Bench time booking grid"
    drag = dict(action="drag", target=G, value=G, anchor="#bench", value_anchor="#bench")
    steps = [TaskStep(action="select", target="Bench", value="Saw bench"), TaskStep(**drag),
             TaskStep(action="select", target="Start", value="13:00"), TaskStep(action="fill", target="Member number", value="M-4821"),
             TaskStep(**drag), TaskStep(action="select", target="Start", value="14:00"), A("Book bench time")]
    rep = await eq_url("/sites/h4-tools/bench-booking", steps, {"#bench": G})
    assert rep.verdict == "no_barrier", rep.verdict_reason
    assert _outcome(rep.keyboard) == _outcome(rep.standard)


async def test_a_signature_drawn_after_a_click_on_the_pad_still_draws(bench_server, browser_manager) -> None:
    """dev5 vet surgery consent (dev run 3 FN, inconclusive): a press and release in one spot on a canvas leaves no
    line, so the drag 'had no effect' and the minimiser dropped it. When the rehearsed in-place drag changes nothing,
    the standard agent draws a stroke across the pad."""
    steps = [TaskStep(action="fill", target="Owner's full name", value="Jordan Ellery"),
             TaskStep(action="choose", target="Estimate", value="I accept the estimate of 310.00"),
             TaskStep(action="check", target="Biscuit will have no food after 10 pm the night before"),
             TaskStep(action="point", target="Signature", value="0.500,0.500", anchor="#sig"),
             TaskStep(action="drag", target="Signature", value="Signature", anchor="#sig", value_anchor="#sig"),
             A("Sign and send consent")]
    rep = await eq_url("/sites/h4-vet/surgery-consent", steps, {"#sig": "Signature"})
    assert rep.standard.status.value == "completed", rep.verdict_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


# ---- dev run 4 (dev5, development data) ---------------------------------------------------------------------------

async def test_the_keyboard_agent_waits_for_content_that_loads_after_a_choice(bench_server, browser_manager) -> None:
    """dev5 pharmacy travel clinic (dev run 4 FN, inconclusive): appointment slots load 300 ms after the region is
    chosen. The keyboard agent looked once, too early, and called the slot 'not found'; the standard agent looks three
    times. Both now wait alike, and the click-only slot is a confirmed barrier."""
    steps = [TaskStep(action="fill", target="Traveller's name", value="Alex Morgan"),
             TaskStep(action="select", target="When do you leave?", value="In 1 to 3 months"),
             TaskStep(action="select", target="Where are you going?", value="South-east Asia"),
             TaskStep(action="point", target="Wed 14 Oct 10:00", value="0.5,0.5"), A("Book consultation")]
    rep = await eq_url("/sites/h4-pharmacy/travel-clinic", steps)
    assert (_outcome(rep.standard) or {}).get("slot") == "wed 14 oct, 10:00", rep.verdict_reason
    assert rep.verdict == "barrier_confirmed", rep.verdict_reason


async def test_a_roving_group_repair_states_which_item_is_chosen(bench_server, browser_manager) -> None:
    """dev5 council bin replacement and sports-club coaching (repair failed in dev runs 2-4): roving_group made the
    cards role=radio but never set aria-checked, so after the arrow key had chosen a card, pressing Enter on it changed
    nothing visible and the repair was judged to fail. A radio made by the repair now carries aria-checked."""
    from accesspath.repair.transforms import overlay_script

    steps = [A("Blue recycling", context="Which bin do you need?"),
             TaskStep(action="select", target="Why do you need a new one?", value="Damaged during collection"),
             TaskStep(action="fill", target="First line of your address", value="14 Sample Street"),
             TaskStep(action="fill", target="Email", value="alex.tester@example.test"), A("Order a replacement")]
    s = get_settings()
    task = TaskDefinition(id="bin-repair", title="t", objective="t", start_url=s.bench_origin + "/sites/h4-council/bin-replacement",
                          steps=steps, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                          planner="ai", max_duration_s=120)
    before = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert before.verdict == "barrier_confirmed", before.verdict_reason
    spec = [{"transform": "roving_group", "selector": "#br-form > div:nth-of-type(1)", "params": {"item_selector": ".br-card"}}]
    after = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai", init_scripts=[overlay_script(spec)])
    assert after.verdict == "no_barrier", after.verdict_reason
    assert _outcome(after.keyboard) == _outcome(before.standard)


def test_an_alternative_is_on_another_page() -> None:
    """dev5 cinema showtimes, museum lecture, sports-club kit order (dev run 5, wrong alternatives): a task on the
    blocked page itself that passes was offered as the alternative. It passes by making a different choice."""
    from accesspath.explore.pipeline import other_page

    assert not other_page("http://x/sites/a/seats", "http://x/sites/a/seats?show=2")
    assert not other_page("http://x/sites/a/seats/", "http://x/sites/a/seats#top")
    assert other_page("http://x/sites/a/seats", "http://x/sites/a/contact")
