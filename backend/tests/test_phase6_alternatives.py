"""Phase 6, alternatives: structural route evidence for the judge (G1) and value carry-over (G2).

Every case is synthetic. The fixture site `t6-alt-fixtures` has a blocked booking page that itself offers a call-back
in its own content, a general contact page linked only from the site-wide footer, and a hub page listing the online
booking next to a paper form.
"""

from __future__ import annotations

import json

import httpx
import pytest

from accesspath.explore.alternatives import (
    SYSTEM,
    carry_values,
    choose_alternative,
    control_options,
    route_evidence,
)
from accesspath.explore.discover import DiscoveredWorkflow
from accesspath.explore.graph import AccessibilityGraph, Edge, GraphControl, StateNode
from accesspath.explore.snapshot import PageSnapshot, SnapControl
from accesspath.llm.client import LLMClient
from accesspath.llm.mock import MockProvider
from accesspath.models import TaskStep

B = "http://x"


def wf(id_: str, path: str, steps: list[TaskStep] | None = None, name: str = "n", goal: str = "g") -> DiscoveredWorkflow:
    return DiscoveredWorkflow(id=id_, name=name, goal=goal, state="S", start_url=B + path, steps=steps or [])


# ---- G2: carry-over -----------------------------------------------------------------------------

def test_a_drag_steps_own_label_is_not_carried_but_its_effect_is() -> None:
    # The blocked plan dragged a handle; its "value" names the handle itself (a self-drag), which is not data.
    blocked = wf("b", "/b", [TaskStep(action="drag", target="Paper weight", value="Paper weight slider handle"),
                             TaskStep(action="drag", target="Finish", value="Finish slider handle",
                                      effect={"target": "Finish", "value": "Gloss"})])
    alt = wf("a", "/a", [TaskStep(action="choose", target="Paper weight", value="130gsm"),
                         TaskStep(action="choose", target="Finish", value="Matt")])
    out = carry_values(blocked, alt)
    assert [s.value for s in out.steps] == ["130gsm", "Gloss"]


def test_a_point_step_position_is_never_carried() -> None:
    blocked = wf("b", "/b", [TaskStep(action="point", target="Table plan", value="0.400,0.350")])
    alt = wf("a", "/a", [TaskStep(action="select", target="Table plan", value="Table 4")])
    assert carry_values(blocked, alt).steps[0].value == "Table 4"


def test_a_radio_card_caption_is_carried_as_the_option_it_names() -> None:
    # A radio card's caption includes its description; the alternative's select offers the bare option text.
    blocked = wf("b", "/b", [TaskStep(action="choose", target="Account type",
                                      value="Share savings Your $5 membership share plus savings.")])
    alt = wf("a", "/a", [TaskStep(action="select", target="Account type", value="Everyday checking")])
    opts = {"Account type": ["Choose", "Share savings", "Everyday checking", "Youth saver"]}
    assert carry_values(blocked, alt, opts).steps[0].value == "Share savings"


def test_a_value_the_alternative_does_not_offer_is_dropped() -> None:
    # The alternative's list lacks the blocked choice: keep the alternative's own plan value rather than fail.
    blocked = wf("b", "/b", [TaskStep(action="select", target="Paper weight", value="350gsm")])
    alt = wf("a", "/a", [TaskStep(action="select", target="Paper weight", value="130gsm"),
                         TaskStep(action="fill", target="Paper weight note", value="x")])
    out = carry_values(blocked, alt, {"Paper weight": ["130gsm", "170gsm"]})
    assert out.steps[0].value == "130gsm"


def test_free_text_and_unknown_controls_still_carry() -> None:
    # Options are only checked for choice steps whose control is known; text fields keep the blocked value.
    blocked = wf("b", "/b", [TaskStep(action="fill", target="Your name", value="Robin Test"),
                             TaskStep(action="select", target="Appliance", value="Oven")])
    alt = wf("a", "/a", [TaskStep(action="fill", target="Your name", value="A"),
                         TaskStep(action="select", target="Appliance", value="Fridge")])
    out = carry_values(blocked, alt, {"Something else": ["x"]})
    assert [s.value for s in out.steps] == ["Robin Test", "Oven"]


def test_control_options_reads_selects_and_radio_groups() -> None:
    snap = PageSnapshot(url=B + "/a", controls=[
        SnapControl(fp="1", tag="select", name="Account type", options=["Share savings", "Everyday checking"]),
        SnapControl(fp="2", tag="input", type="radio", role="radio", name="Weekly", group_label="Frequency"),
        SnapControl(fp="3", tag="input", type="radio", role="radio", name="Monthly", group_label="Frequency")])
    assert control_options(snap) == {"Account type": ["Share savings", "Everyday checking"],
                                     "Frequency": ["Weekly", "Monthly"]}


# ---- G1: structural evidence --------------------------------------------------------------------

def _graph() -> AccessibilityGraph:
    """Six pages share a header and footer (home, services, contact); the blocked page links a call-back in its
    content; a hub lists the blocked page and a paper form; a seventh page is linked from nowhere but the footer."""
    def links(*paths: str) -> list[GraphControl]:
        return [GraphControl(fp=p, role="link", label=label, href=p) for p, label in paths]

    site = [("/home", "Home"), ("/services", "Services"), ("/contact", "Contact us")]
    pages = {
        "/home": site + [("/book", "Book a repair online"), ("/ways", "Ways to book")],
        "/book": site + [("/callback", "Ask our repair team to call you")],
        "/callback": site,
        "/contact": site,
        "/services": site,
        "/ways": site + [("/book", "Book a repair online"), ("/paper", "Request a paper booking form")],
        "/paper": site,
        "/feedback": site,
    }
    states = [StateNode(id=f"S{i}", url=B + p, path=p, controls=links(*ls), headings=[p.strip("/").title()])
              for i, (p, ls) in enumerate(pages.items())]
    return AccessibilityGraph(start_url=B + "/home", states=states,
                              edges=[Edge(id="e1", source="S0", target="S1", target_url=B + "/book", kind="navigate",
                                          control_fp="x", label="Book a repair online", role="link")])


def test_route_evidence_tells_an_offered_route_from_a_sitewide_contact_form() -> None:
    g = _graph()
    blocked = wf("b", "/book")
    cands = [wf("cb", "/callback"), wf("ct", "/contact"), wf("pf", "/paper"), wf("fb", "/feedback")]
    ev = route_evidence(g, blocked, cands, {"/book": "Book a repair\nPrefer to talk it through? Ask our repair team to "
                                                     "call you and we will book the visit for you."})
    assert ev["cb"]["offered_on_blocked_page"] == ["Ask our repair team to call you"]
    assert ev["cb"]["offer_context"][0].startswith("Prefer to talk it through?")
    assert not ev["cb"]["sitewide_only"]
    # The footer link on every page is not an offer from the blocked page.
    assert ev["ct"]["offered_on_blocked_page"] == [] and ev["ct"]["sitewide_only"] is True
    assert ev["pf"]["hubs"] == ["/ways"] and ev["pf"]["offered_on_blocked_page"] == []
    # A page with no link to it at all is neither offered nor site-wide.
    assert ev["fb"] == {"offered_on_blocked_page": [], "offer_context": [], "hubs": [], "hub_context": [], "sitewide_only": False,
                        "headings": ["Feedback"]}


async def test_the_judge_sees_fields_and_evidence_and_the_prompt_has_no_contradiction() -> None:
    seen: list[str] = []

    def respond(system: str, user: str) -> str:
        seen.append(user)
        return json.dumps({"match": "cb", "rationale": "the page offers a call-back for the same repair"})

    blocked = wf("b", "/book", [TaskStep(action="select", target="Appliance", value="Oven"),
                                TaskStep(action="fill", target="What is wrong?", value="no heat")],
                 name="Book a repair", goal="Book an engineer visit")
    cands = [wf("cb", "/callback", [TaskStep(action="fill", target="Phone", value="1")], name="Request a call-back"),
             wf("ct", "/contact", [TaskStep(action="fill", target="Message", value="1")], name="Send a message")]
    ev = route_evidence(_graph(), blocked, cands)
    chosen, rec = await choose_alternative(LLMClient(MockProvider(respond)), blocked, cands, ev)
    assert chosen is not None and chosen.id == "cb" and rec["evidence"]["ct"]["sitewide_only"]
    prompt = seen[0]
    assert "fields: Appliance, What is wrong?" in prompt
    assert 'the blocked page links to it in its own content: "Ask our repair team to call you"' in prompt
    assert "linked only from the site-wide header/footer" in prompt
    # The old rule rejected anything described with "rather than", which contradicted call-back routes.
    assert "rather than" not in SYSTEM and "SITE ITSELF OFFERS FOR THIS NEED" in SYSTEM


async def test_without_evidence_the_judge_still_works() -> None:
    client = LLMClient(MockProvider(lambda s, u: json.dumps({"match": None, "rationale": "different service"})))
    chosen, rec = await choose_alternative(client, wf("b", "/b"), [wf("c", "/c")])
    assert chosen is None and "evidence" not in rec and rec["match"] is None


async def test_the_judge_sees_what_the_blocked_run_completed_not_only_its_name() -> None:
    # A workflow named at discovery for its first stage ("Search available rooms") whose run went on to a booking.
    seen: list[str] = []
    client = LLMClient(MockProvider(lambda s, u: (seen.append(u), json.dumps({"match": None, "rationale": "x"}))[1]))
    blocked = wf("b", "/book", [TaskStep(action="select", target="Hotel", value="Harbour House")],
                 name="Search available rooms", goal="Check room availability")
    await choose_alternative(client, blocked, [wf("e", "/enquiry", name="Send a reservation request")],
                             completed={"submitted": ["check_in", "check_out", "hotel", "room"], "last": "Confirm reservation"})
    assert 'ended with "Confirm reservation"' in seen[0] and "check_in, check_out, hotel, room" in seen[0]
    assert "not only by its name" in SYSTEM


@pytest.mark.parametrize("value,example,expected", [
    ("08/17/2026", "2026-09-01", "2026-08-17"),   # US order into an ISO field
    ("17/08/2026", "2026-01-01", "2026-08-17"),   # day-first into ISO
    ("12 Aug 2026", "2026-09-01", "2026-08-12"),  # words into ISO
    ("2026-08-17", "25/12/2026", "17/08/2026"),   # ISO into a day-first field
    ("2026-08-17", "12/25/2026", "08/17/2026"),   # ISO into a month-first field
    ("03/04/2026", "2026-01-01", "03/04/2026"),   # day and month order unknown: never guessed
    ("2026-08-17", "09/01/2026", "2026-08-17"),   # target order unknown: kept
    ("Avery", "Jordan", "Avery"),                 # not a date
])
def test_a_carried_date_is_written_the_way_the_alternative_field_takes_dates(value, example, expected) -> None:
    from accesspath.explore.alternatives import fit_format

    assert fit_format(value, example) == expected


def test_carry_values_reformats_dates_for_the_alternative() -> None:
    blocked = wf("b", "/enrol", [TaskStep(action="set_date", target="Start date", value="08/17/2026")])
    alt = wf("a", "/enrol-assisted", [TaskStep(action="fill", target="Start date", value="2026-09-01")])
    assert carry_values(blocked, alt).steps[0].value == "2026-08-17"


async def test_the_judge_sees_what_a_candidate_page_lets_the_person_choose() -> None:
    seen: list[str] = []
    client = LLMClient(MockProvider(lambda s, u: (seen.append(u), json.dumps({"match": None, "rationale": "x"}))[1]))
    await choose_alternative(client, wf("b", "/event", name="Event space enquiry"), [wf("r", "/room-request", name="Ask for a room")],
                             {"r": {"hubs": ["/home"], "hub_context": ["Meeting rooms Pick a room and a time slot Ask the front desk"],
                                    "options": {"Preferred room": ["Larch (4 seats)", "Juniper (10 seats)"]}}})
    assert 'its choices: Preferred room: "Larch (4 seats)", "Juniper (10 seats)"' in seen[0]
    assert 'where the page says: "Meeting rooms Pick a room' in seen[0]


# ---- the fixture site, crawled for real -----------------------------------------------------------

def test_fixture_site_oracle(bench_server) -> None:
    from accesspath.config import get_settings

    base = get_settings().bench_origin + "/sites/t6-alt-fixtures/"
    pages = ["home", "services", "repair-book", "repair-callback", "contact", "ways", "paper-form"]
    for p in pages:
        html = httpx.get(base + p).text
        assert 'href="/sites/t6-alt-fixtures/contact"' in html, p  # the general contact form is site-wide
    assert 'href="/sites/t6-alt-fixtures/repair-callback"' in httpx.get(base + "repair-book").text
    ways = httpx.get(base + "ways").text
    assert "/sites/t6-alt-fixtures/repair-book" in ways and "/sites/t6-alt-fixtures/paper-form" in ways
    for p in pages:
        if p not in {"repair-book", "ways"}:
            assert "repair-callback" not in httpx.get(base + p).text or p == "repair-callback", p


@pytest.mark.browser
async def test_route_evidence_on_a_crawled_site(bench_server, browser_manager) -> None:
    from accesspath.browser.session import authorized_origins
    from accesspath.config import get_settings
    from accesspath.explore.crawler import Crawler, CrawlLimits

    origin = get_settings().bench_origin
    c = Crawler(origin + "/sites/t6-alt-fixtures/home", authorized_origins(), "/sites/", CrawlLimits(time_budget_s=60))
    await c.run()

    def w(id_: str, page: str) -> DiscoveredWorkflow:
        return DiscoveredWorkflow(id=id_, name="n", goal="g", state="S", start_url=origin + "/sites/t6-alt-fixtures/" + page,
                                  steps=[])

    text = {s.path: c.snapshots[s.id].text for s in c.graph.states if s.id in c.snapshots}
    ev = route_evidence(c.graph, w("b", "repair-book"), [w("cb", "repair-callback"), w("ct", "contact"), w("pf", "paper-form")],
                        text)
    assert ev["cb"]["offered_on_blocked_page"] == ["Ask our repair team to call you"], ev["cb"]
    assert any("Prefer to talk it through" in x for x in ev["cb"]["offer_context"]), ev["cb"]
    assert ev["ct"]["sitewide_only"] and not ev["ct"]["offered_on_blocked_page"], ev["ct"]
    assert ev["pf"]["hubs"] == ["/sites/t6-alt-fixtures/ways"], ev["pf"]


def test_a_page_that_cannot_hold_the_chosen_value_is_not_an_alternative_for_it() -> None:
    from types import SimpleNamespace as NS

    from accesspath.explore.alternatives import offers_value

    def ctl(**kw):
        base = dict(name="", label_text="", text="", options=[], type="", role="", placeholder="", group_label="")
        base.update(kw)
        return NS(**base)

    fixed = NS(controls=[ctl(name="Email", type="text", role="textbox")])
    assert not offers_value("Sat 9 Jan", "date", "Tidewater, Fri 8 Jan 19:30. Choose your seats.", fixed)
    assert offers_value("Sat 9 Jan", "date", "Showings on Saturday 9 January", fixed)
    picker = NS(controls=[ctl(name="Day", options=["Fri 8 Jan", "Sat 9 Jan"], role="combobox")])
    assert offers_value("Sat 9 Jan", "date", "Book a showing", picker)
    free = NS(controls=[ctl(label_text="Preferred date", type="text", role="textbox")])
    assert offers_value("Sat 9 Jan", "date", "Request a call back", free)
    assert not offers_value("14:30", "time", "Open 09:00", fixed)


def test_an_ambiguous_date_is_resolved_only_by_what_the_site_recorded() -> None:
    from accesspath.explore.alternatives import fit_format, resolve_order

    assert resolve_order("08/01/2026", ["Ava", "2026-08-01", "Grade 3"]) == "2026-08-01"
    assert resolve_order("08/01/2026", ["1 August 2026"]) == "2026-08-01"
    assert resolve_order("08/01/2026", ["08/01/2026"]) == "08/01/2026"  # the same ambiguity: not resolved
    assert resolve_order("08/01/2026", None) == "08/01/2026"
    assert resolve_order("17/08/2026", ["2026-01-01"]) == "17/08/2026"  # already unambiguous: unchanged
    assert fit_format(resolve_order("08/01/2026", ["2026-01-08"]), "2026-09-01") == "2026-01-08"


async def test_judge_votes_count_by_page_not_by_variant() -> None:
    from accesspath.explore.alternatives import choose_alternative
    from accesspath.explore.discover import DiscoveredWorkflow

    def wf(i, path):
        return DiscoveredWorkflow(id=i, name=i, goal="g", state="S", start_url=f"http://x/sites/p/{path}", steps=[])

    class Judge:
        def __init__(self, answers):
            self.answers = list(answers)

        async def ask_json(self, *_a, **_k):
            return {"match": self.answers.pop(0), "rationale": "r"}, None

    blocked = wf("b", "encounter")
    cands = [wf("w3", "encounter-list"), wf("w3-k2", "encounter-list"), wf("w3-k9", "encounter-list"), wf("w5", "picnic")]
    chosen, rec = await choose_alternative(Judge(["w3", "w3-k9", "w3-k2"]), blocked, cands)
    assert chosen is not None and chosen.start_url.endswith("/encounter-list") and len(rec["votes"]) == 2
    chosen, rec = await choose_alternative(Judge(["w3", "w5", None]), blocked, cands)
    assert chosen is None and rec["votes"] == ["w3", "w5", None]


async def test_a_vote_resting_on_a_link_the_blocked_page_does_not_have_is_not_counted() -> None:
    """insurer payment date (run 4): two of three judgements named the general call-back form, one saying 'the blocked
    page links to it'; the crawl found no such link (the two pages are siblings on a hub)."""
    from accesspath.explore.alternatives import choose_alternative, ungrounded_basis
    from accesspath.explore.discover import DiscoveredWorkflow

    def wf(i, path):
        return DiscoveredWorkflow(id=i, name=i, goal="g", state="S", start_url=f"http://x/sites/p/{path}", steps=[])

    class Judge:
        def __init__(self, answers):
            self.answers = list(answers)

        async def ask_json(self, *_a, **_k):
            m, b = self.answers.pop(0)
            return {"match": m, "basis": b, "rationale": "r"}, None

    blocked = wf("b", "payment-day")
    cands = [wf("cb", "callback"), wf("dd", "direct-debit")]
    no_link = {"cb": {"offered_on_blocked_page": [], "hub_context": [], "hubs": ["/policy"]}, "dd": {}}
    chosen, rec = await choose_alternative(Judge([("cb", "blocked_page_link"), (None, ""), ("cb", "blocked_page_link")]),
                                           blocked, cands, no_link)
    assert chosen is None and rec["ungrounded"][0]["match"] == "cb", rec  # two votes for no route end the vote
    # The same judgements stand when the link exists (a lodge page linking "Not sure yet? Send us an enquiry").
    linked = {"cb": {"offered_on_blocked_page": ["Ask us to call you"], "hub_context": []}, "dd": {}}
    chosen, rec = await choose_alternative(Judge([("cb", "blocked_page_link"), ("cb", "blocked_page_link")]), blocked, cands, linked)
    assert chosen is not None and chosen.id == "cb" and "ungrounded" not in rec
    # A hub-text basis needs a page whose text is around both links; other bases are not checked against the crawl.
    assert ungrounded_basis("hub_text", {"hub_context": []}) and not ungrounded_basis("hub_text", {"hub_context": ["x"]})
    assert ungrounded_basis("own_choices", {}) is None and ungrounded_basis("same_service", {"offered_on_blocked_page": []}) is None


@pytest.mark.parametrize("chosen,blocked_opts,cand_opts,dropped", [
    # A hold on a ladder; the reservation form's Tool list has garden and power tools only (tool library, run 4).
    ({"tool": "Step ladder (6 tread)", "branch": "Central"}, {}, {"Tool": ["Hedge trimmer", "Lawn aerator", "Tile saw"]}, True),
    # A table booking for the terrace; the other form's Area list is indoor rooms only.
    ({"area": "Roof terrace"}, {"Area": ["Roof terrace", "Garden"]}, {"Areas": ["Main hall", "Library room"]}, True),
    # The same items in both lists, fewer of them: an alternative with fewer choices, not a different service.
    ({"tool": "Step ladder"}, {}, {"Tool": ["Step ladder", "Tile saw"]}, False),
    # The person's own choice is missing but the lists share items: still the same kind of service.
    ({"room": "Fern room"}, {"Room": ["Fern room", "Oak room"]}, {"Room": ["Oak room", "Pine room"]}, False),
    # Dates and times differ between routes to one service; a "day" is not a "Time of day".
    ({"day": "Mon 11 Jan"}, {}, {"Day": ["Saturday 16 January", "Tuesday 19 January"]}, False),
    ({"day": "Tuesday"}, {}, {"Time of day": ["Morning", "Afternoon"]}, False),
    # A list named differently is not compared, and a one-item list is not a choice.
    ({"lodge": "Birch"}, {}, {"Accommodation": ["Tent pitch", "Lodge"]}, False),
    ({"tool": "Step ladder"}, {}, {"Tool": ["Tile saw"]}, False),
])
def test_a_candidate_whose_list_of_the_same_thing_shares_no_item_is_not_judged(chosen, blocked_opts, cand_opts, dropped) -> None:
    from accesspath.explore.alternatives import disjoint_choice

    assert (disjoint_choice(chosen, blocked_opts, cand_opts) is not None) is dropped


async def test_a_failed_alternative_run_is_repeated_before_it_counts() -> None:
    """creditunion open account (run 4 rerun): the judge chose the simple application form, its one keyboard run
    failed, and the alternative was lost; the same carried steps pass on their own."""
    from types import SimpleNamespace

    from accesspath.explore.pipeline import ExplorationPipeline

    def rep(ok, rid):
        return SimpleNamespace(keyboard=SimpleNamespace(status=SimpleNamespace(value="completed" if ok else "failed")),
                               run_id=rid, verdict="no_barrier" if ok else "inconclusive", verdict_reason="r")

    class Stub:
        cancel = SimpleNamespace(cancelled=False)
        _alternative_run = ExplorationPipeline._alternative_run

        def __init__(self, oks):
            self.oks, self.calls = list(oks), 0

        async def _differential(self, wf, kind):
            self.calls += 1
            return rep(self.oks.pop(0), f"r{self.calls}")

    s = Stub([False, True])
    got, first = await s._alternative_run(None)
    assert got.run_id == "r2" and first["run_id"] == "r1" and s.calls == 2
    s = Stub([True])
    got, first = await s._alternative_run(None)
    assert first is None and s.calls == 1
    s = Stub([False, False])  # a route that fails twice stays failed
    got, first = await s._alternative_run(None)
    assert got.keyboard.status.value == "failed" and s.calls == 2


def test_a_choice_written_into_a_text_box_is_not_a_reproduced_choice() -> None:
    from accesspath.explore.alternatives import typed_in
    from accesspath.models import TaskStep

    plan = [TaskStep(action="fill", target="Your name", value="Alex Tester"),
            TaskStep(action="fill", target="Message", value="Please book Rowing, Treadmill, Weights"),
            TaskStep(action="activate", target="Send")]
    got = typed_in(plan, ["Alex Tester", "Rowing, Treadmill, Weights"], ["Alex Tester"])
    assert got == ["Rowing, Treadmill, Weights"]
    chosen = [TaskStep(action="fill", target="Your name", value="Alex Tester"), TaskStep(action="activate", target="Rowing"),
              TaskStep(action="activate", target="Treadmill"), TaskStep(action="activate", target="Weights")]
    assert typed_in(chosen, ["Alex Tester", "Rowing, Treadmill, Weights"], ["Alex Tester"]) == []


async def test_an_alternative_that_gave_another_result_is_re_planned_for_the_users_outcome() -> None:
    from types import SimpleNamespace as NS

    from accesspath.explore.discover import DiscoveredWorkflow
    from accesspath.explore.pipeline import ExplorationPipeline, ExploreOptions
    from accesspath.models import TaskStep

    chosen = DiscoveredWorkflow(id="w7", name="Build and send a trainer plan", goal="Send a plan", state="S8",
                                start_url="http://x/sites/g/trainer", steps=[TaskStep(action="activate", target="Stretching")])
    intents, runs = [], []

    class Fake:
        opt = ExploreOptions()
        cancel = NS(cancelled=False)
        over_cost = staticmethod(lambda: False)

        async def emit(self, *a):
            pass

        async def _rehearse(self, intent):
            intents.append(intent)
            return NS(completed=True, steps=[TaskStep(action="activate", target="Rowing")], reason="completed", visual_labels={},
                      record=lambda: {})

        async def _alternative_run(self, wf):
            runs.append(wf)
            return "report", None

    rep = NS(standard=NS(submissions=[{"body": {"fields": {"activities": "Rowing, Treadmill"}}}]))
    got = await ExplorationPipeline._alternative_for_outcome(Fake(), chosen, rep, {})
    assert got is not None and got[0] == "report" and runs[0].steps[0].target == "Rowing"
    assert "Rowing, Treadmill" in intents[0].goal and intents[0].goal.startswith("Send a plan")
    # Nothing the mouse user submitted: no re-plan.
    assert await ExplorationPipeline._alternative_for_outcome(Fake(), chosen, NS(standard=NS(submissions=[])), {}) is None


def test_a_page_offering_none_of_the_items_the_person_chose_by_dragging_is_not_an_alternative() -> None:
    from accesspath.explore.alternatives import chosen_items, disjoint_items
    from accesspath.models import TaskStep

    steps = [TaskStep(action="fill", target="Member name", value="Alex Tester"), TaskStep(action="drag", target="Rowing", value="My session"),
             TaskStep(action="drag", target="Treadmill", value="My session"), TaskStep(action="drag", target="Weights", value="My session"),
             TaskStep(action="activate", target="Save session")]
    items = chosen_items(steps, {"name": "Alex Tester", "activities": "Rowing, Treadmill, Weights"})
    assert items == ["Rowing", "Treadmill", "Weights"]  # not "Save session", which is not in the record
    trainer = {"buttons in its form": ["Stretching", "Core work", "Trainer plan (drop here)"]}
    assert disjoint_items(items, trainer, "Plan with a trainer Stretching Core work Send plan")["chosen_items"] == items
    # A page that offers the person's items (in another arrangement) is not disjoint, nor is one that names them.
    assert disjoint_items(items, {"buttons in its form": ["Rowing", "Yoga"]}, "Rowing Yoga") is None
    assert disjoint_items(items, {"Activity": ["Pilates", "Spin"]}, "Also available on request: weights and rowing") is None


def test_tiles_clicked_into_an_order_are_items_but_one_item_decides_nothing() -> None:
    from accesspath.explore.alternatives import chosen_items, disjoint_items
    from accesspath.models import TaskStep

    steps = [TaskStep(action="activate", target="Sourdough loaf"), TaskStep(action="activate", target="Rye roll"),
             TaskStep(action="activate", target="Place order")]
    items = chosen_items(steps, {"basket": "Sourdough loaf x1; Rye roll x1"})
    assert items == ["Sourdough loaf", "Rye roll"]
    assert disjoint_items(items, {"Cake": ["Lemon drizzle", "Carrot cake"]}, "Cakes: Lemon drizzle, Carrot cake")
    # A date chosen from a list, or a button that submits, is never an item.
    one = chosen_items([TaskStep(action="choose", target="Session", value="Friday"), TaskStep(action="activate", target="Book")],
                       {"session": "Friday"})
    assert one == [] and disjoint_items(["Sourdough loaf"], {"Cake": ["A", "B"]}, "") is None
