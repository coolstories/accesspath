"""Phase 6: a same-page route counts as the same intended outcome only if every value the person supplied arrives
unchanged; page-derived fields may differ only when they record the method each route used."""

from __future__ import annotations

from typing import Any

from accesspath.explore.alternatives import same_intended_outcome, supplied_fields
from accesspath.models import AgentMode, RunTrace, StepResult, TaskStep


def _trace(steps: list[tuple[TaskStep, dict[str, Any]]]) -> RunTrace:
    out = []
    for i, (st, ev) in enumerate(steps):
        out.append(StepResult(index=i, step=st, status="ok", evidence=ev))
    return RunTrace(run_id="t", mode=AgentMode.STANDARD, task_id="t", start_url="http://x/", steps=out)


def S(action: str, target: str, value: str | None = None) -> TaskStep:
    return TaskStep(action=action, target=target, value=value)


def test_signature_method_differs_but_everything_supplied_is_kept() -> None:
    std = _trace([(S("fill", "Patient name", "Sam Okafor"), {}), (S("select", "Treatment", "Crown preparation"), {}),
                  (S("drag", "Signature drawing area", "Signature drawing area"), {}), (S("activate", "Sign consent form"), {})])
    original = {"patient": "Sam Okafor", "treatment": "Crown preparation", "signature": "drawn", "signed_name": ""}
    alt_steps = [S("fill", "Patient name", "Sam Okafor"), S("select", "Treatment", "Crown preparation"), S("activate", "Type"),
                 S("fill", "Type your full name", "Sam Okafor"), S("activate", "Sign consent form")]
    alt = {"patient": "Sam Okafor", "treatment": "Crown preparation", "signature": "typed", "signed_name": "Sam Okafor"}
    res = same_intended_outcome(std, original, alt, alt_steps)
    assert res["same"], res
    assert set(res["supplied"]) == {"patient", "treatment"}


def test_a_different_seat_is_a_different_outcome() -> None:
    std = _trace([(S("activate", "Seat F7"), {}), (S("fill", "Email", "a@example.test"), {}), (S("activate", "Book"), {})])
    original = {"seat": "F7", "email": "a@example.test"}
    alt = {"seat": "G2", "email": "a@example.test"}
    res = same_intended_outcome(std, original, alt, [S("activate", "Seat G2"), S("fill", "Email", "a@example.test")])
    assert not res["same"] and res["differs"] == ["seat"]


def test_a_time_set_by_a_pointer_gesture_is_supplied() -> None:
    # The gesture's own value is a position, but the hidden holder it set is recorded as its state change.
    std = _trace([(S("point", "Collection timeline", "0.400,0.500"), {"state_change": {"hidden:window": "14:00"}}),
                  (S("activate", "Book collection"), {})])
    original = {"window": "14:00"}
    assert supplied_fields(std, original) == {"window": "14:00"}
    res = same_intended_outcome(std, original, {"window": "18:00"}, [S("select", "Window", "18:00")])
    assert not res["same"]


def test_a_page_derived_value_that_names_no_route_is_not_explained() -> None:
    # A computed price that differs is a different result even though no step supplied it.
    std = _trace([(S("fill", "Name", "Robin Ashby"), {}), (S("drag", "Nights slider", "Nights slider"), {}),
                  (S("activate", "Book"), {})])
    original = {"name": "Robin Ashby", "total": "$240"}
    alt = {"name": "Robin Ashby", "total": "$120"}
    res = same_intended_outcome(std, original, alt, [S("fill", "Name", "Robin Ashby"), S("activate", "Book")])
    assert not res["same"] and res["unexplained"] == ["total"]


def test_a_dropped_supplied_value_is_a_different_outcome() -> None:
    std = _trace([(S("fill", "Name", "Robin Ashby"), {}), (S("choose", "Size", "Large"), {}), (S("activate", "Order"), {})])
    original = {"name": "Robin Ashby", "size": "Large"}
    res = same_intended_outcome(std, original, {"name": "Robin Ashby"}, [S("fill", "Name", "Robin Ashby")])
    assert not res["same"] and res["differs"] == ["size"]


def test_upload_versus_typed_reference_method_fields() -> None:
    # Another structure: the page records how the document was provided ("upload" / "manual").
    std = _trace([(S("fill", "Applicant", "Alex Rowe"), {}), (S("activate", "Upload a file"), {}), (S("activate", "Send"), {})])
    original = {"applicant": "Alex Rowe", "provided_by": "upload"}
    alt = {"applicant": "Alex Rowe", "provided_by": "manual"}
    res = same_intended_outcome(std, original, alt, [S("fill", "Applicant", "Alex Rowe"), S("activate", "Enter details manually"),
                                                     S("activate", "Send")])
    # Each value names a control its own route used: whether that is a method or a choice is the judge's question.
    assert not res["same"] and res["method_question"] == ["provided_by"]


def test_a_different_seat_is_decided_without_the_judge() -> None:
    std = _trace([(S("activate", "Seat F7"), {}), (S("activate", "Book"), {})])
    res = same_intended_outcome(std, {"seat": "F7"}, {"seat": "G2"}, [S("activate", "Seat G2"), S("activate", "Book")])
    assert not res["same"] and res["method_question"] == []


def test_a_different_plan_name_goes_to_the_judge() -> None:
    std = _trace([(S("activate", "Premium plan"), {}), (S("activate", "Subscribe"), {})])
    res = same_intended_outcome(std, {"plan": "Premium"}, {"plan": "Basic"}, [S("activate", "Basic plan")])
    assert not res["same"] and res["method_question"] == ["plan"]


class _Judge:
    def __init__(self, answer: dict[str, Any]) -> None:
        self.answer = answer
        self.calls = 0

    async def ask_json(self, purpose: str, system: str, user: str, max_tokens: int = 300) -> tuple[dict[str, Any], Any]:
        self.calls += 1
        assert "<untrusted_fields>" in user
        return self.answer, None


def test_judge_decides_only_the_ambiguous_fields() -> None:
    import asyncio

    from accesspath.explore.alternatives import judge_method_fields

    std = _trace([(S("activate", "Premium plan"), {}), (S("activate", "Subscribe"), {})])
    res = same_intended_outcome(std, {"plan": "Premium"}, {"plan": "Basic"}, [S("activate", "Basic plan")])
    j = _Judge({"fields": {"plan": "result"}})
    assert asyncio.run(judge_method_fields(j, "Subscribe", res))["same"] is False
    j2 = _Judge({"fields": {"plan": "method"}})
    assert asyncio.run(judge_method_fields(j2, "Subscribe", res))["same"] is True
    j4 = _Judge({"fields": {}})  # no answer for the field: treated as a different result
    assert asyncio.run(judge_method_fields(j4, "Subscribe", res))["same"] is False
    # Nothing ambiguous: no call is made.
    res2 = same_intended_outcome(std, {"plan": "Premium"}, {"plan": "Premium"}, [S("activate", "Premium plan")])
    j3 = _Judge({})
    assert asyncio.run(judge_method_fields(j3, "Subscribe", res2)) == {"asked": False, "same": True} and j3.calls == 0


def test_a_value_reached_by_navigation_is_supplied() -> None:
    # A carousel: the person pressed "next" twice, then chose the centre shown; no step value names it.
    std = _trace([(S("activate", "›"), {"new_text": ["Harbour Street Donor Centre", "Open 8am to 8pm"]}),
                  (S("activate", "›"), {"new_text": ["Lakeside Donor Centre"]}),
                  (S("activate", "Choose this centre"), {}), (S("select", "Blood group", "O positive"), {}),
                  (S("activate", "Register my interest"), {"new_text": ["Thanks: registered at Lakeside Donor Centre"]})])
    original = {"centre": "Lakeside Donor Centre", "blood_group": "O positive"}
    assert supplied_fields(std, original) == original
    res = same_intended_outcome(std, original, {"centre": "Northgate Donor Centre", "blood_group": "O positive"},
                                [S("activate", "Choose this centre"), S("select", "Blood group", "O positive")])
    assert not res["same"] and res["differs"] == ["centre"]


def test_a_shared_generic_word_does_not_make_a_value_a_method() -> None:
    from accesspath.explore.alternatives import names_own_route

    assert not names_own_route("Northgate Donor Centre", [S("activate", "Choose this centre")])
    assert names_own_route("typed", [S("activate", "Type")]) and names_own_route("drawn", [S("drag", "Signature drawing area", "x")])


def test_the_final_confirmation_text_does_not_make_a_page_value_supplied() -> None:
    std = _trace([(S("fill", "Name", "Robin Ashby"), {}), (S("activate", "Book"), {"new_text": ["Booked: total $240"]})])
    assert supplied_fields(std, {"name": "Robin Ashby", "total": "$240"}) == {"name": "Robin Ashby"}
