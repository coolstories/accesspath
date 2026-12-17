"""End-to-end exploration pipeline on the school portal with a scripted (mock) model.

Checks the properties that matter regardless of model quality:
* an AI failure (unparseable discovery output) produces no workflow and no finding;
* a wrong AI plan leads to an inconclusive result, never a barrier; an AI plan correction is
  re-executed and the verdict comes from the deterministic analyzer;
* a real barrier is confirmed only after a repeat run, repaired in the sandbox, regression-swept,
  and gets a generated regression test;
* every model call is accounted for in the ledger.
"""

from __future__ import annotations

import json

import pytest

from accesspath.config import get_settings
from accesspath.explore.pipeline import ExploreOptions, run_exploration
from accesspath.llm.client import CostLedger, LLMClient
from accesspath.llm.mock import MockProvider

pytestmark = pytest.mark.browser

TRAP_WF = {"name": "After-school registration", "goal": "Register a child", "steps": [
    {"action": "fill", "target": "Child's name", "value": "Theo Test"},
    {"action": "fill", "target": "Notes for staff", "value": "No allergies"},
    {"action": "select", "target": "Program", "value": "Art studio"},
    {"action": "activate", "target": "Register child"}]}
ASSISTED_WF = {"name": "Assisted enrollment", "goal": "Enroll a student", "steps": [
    {"action": "fill", "target": "Student first name", "value": "Ada"},
    {"action": "fill", "target": "Student last name", "value": "Test"},
    {"action": "select", "target": "Grade", "value": "Grade 2"},
    {"action": "fill", "target": "Start date", "value": "2026-09-14"},
    {"action": "fill", "target": "Guardian email", "value": "guardian@example.test"},
    {"action": "activate", "target": "Submit enrollment"}]}
COURSE_BAD = {"name": "Course registration", "goal": "Add a course", "steps": [
    {"action": "choose", "target": "Course", "value": "Underwater Basket Weaving"},
    {"action": "select", "target": "Term", "value": "Fall 2026"},
    {"action": "activate", "target": "Register for course"}]}
COURSE_FIXED = [{"action": "choose", "target": "Course", "value": "Introduction to Statistics"},
                {"action": "select", "target": "Term", "value": "Fall 2026"},
                {"action": "activate", "target": "Register for course"}]


def respond(system: str, user: str) -> str:
    if system.startswith("You analyse one state"):
        if "/sites/trap-rich-text-notes/broken" in user:
            return json.dumps({"workflows": [TRAP_WF]})
        if "/sites/portal-school/enroll-assisted" in user:
            return json.dumps({"workflows": [ASSISTED_WF]})
        if "/sites/ok-apg-combobox-course/accessible" in user:
            return json.dumps({"workflows": [COURSE_BAD]})
        if "/sites/form-datepicker-readonly-enrollment/broken" in user:
            return "I'm sorry, something went wrong"  # simulated AI failure
        return json.dumps({"workflows": []})
    if "debug an automated" in system:
        return json.dumps({"diagnosis": "plan_error", "rationale": "the course does not exist", "steps": COURSE_FIXED})
    if system.startswith("You compare user workflows"):
        return json.dumps({"match": None, "rationale": "no workflow with the same goal"})
    if system.startswith("You repair keyboard"):
        return json.dumps({"transform": "release_focus_trap", "selector": "#notes", "params": {},
                           "rationale": "the editor swallows Tab", "source_patch": "Do not preventDefault on Tab in #notes"})
    return "{}"


async def test_pipeline_with_scripted_model(bench_server, browser_manager) -> None:
    events: list[tuple[str, dict]] = []

    async def emit(kind, data):
        events.append((kind, data))

    client = LLMClient(MockProvider(respond), ledger=CostLedger())
    res = await run_exploration("20261205-000000-abcdef", get_settings().bench_origin + "/sites/portal-school/home", client,
                                ExploreOptions(screenshots="none"), emit=emit)
    by_name = {w["workflow"]["name"]: w for w in res["workflows"]}
    tasks = {n for n, w in by_name.items() if w["workflow"].get("kind") != "navigation"}
    assert tasks == {"After-school registration", "Assisted enrollment", "Course registration",
                     "Show what 'More links' reveals", "Use 'More links' again to close it",
                     "Use 'School transport' in what 'More links' opens"}, sorted(tasks)
    # "More links" is a click-only <div> toggle (Phase 9: from the keyboard flow graph). Opening it is the root barrier:
    # the page its one link leads to has no other keyboard route. Closing it again, and its link, are blocked behind it.
    opened = by_name["Show what 'More links' reveals"]
    assert opened["confirmed"] and opened["verdict"] == "barrier_confirmed", opened["verdict_reason"]
    for name in ("Use 'More links' again to close it", "Use 'School transport' in what 'More links' opens"):
        assert by_name[name]["verdict"] == "dependent", (name, by_name[name]["verdict_reason"])
    # The keyboard-unreachable transport page (link only in a hover menu) is tested as a navigation task and confirmed;
    # the journey map shows it as blocked.
    nav = by_name["Reach 'School transport'"]
    assert nav["workflow"]["kind"] == "navigation" and nav["confirmed"]
    journey = {n["path"]: n["status"] for n in res["journey"]["nodes"] if n["kind"] == "page"}
    assert journey["/sites/portal-school/transport"] == "blocked" and journey["/sites/portal-school/home"] == "works"

    # AI failure on the date-picker page: no workflow, no finding, recorded as rejected.
    assert any("JSON" in r for r in res["rejected_proposals"])

    trap = by_name["After-school registration"]
    assert trap["confirmed"] and trap["verdict"] == "barrier_confirmed"
    assert [a["kind"] for a in trap["attempts"]] == ["initial", "repeat"]
    assert trap["repair"]["verified"] is True
    assert trap["repair"]["spec"] == {"transform": "release_focus_trap", "selector": "#notes", "params": {}}
    # Deterministic candidates (Phase 6) may be tried before the model; the VERIFIED attempt carries the sweep.
    verified = [a for a in trap["repair"]["attempts"] if a.get("verified")]
    assert len(verified) == 1 and verified[0]["regression_sweep"]  # other passing workflows were re-run with the overlay
    assert all(not s["regressed"] for s in verified[0]["regression_sweep"])
    assert trap["regression_test"]["kind"] == "trap"

    assert by_name["Assisted enrollment"]["verdict"] == "no_barrier"

    course = by_name["Course registration"]
    assert course["attempts"][0]["verdict"] == "inconclusive"   # wrong AI plan -> never a barrier
    assert course["investigation"]["revised"] is True
    assert course["verdict"] == "no_barrier" and not course["confirmed"]
    assert all(not f["blocking"] for f in course["findings"])

    impact = res["impact"]
    assert impact["barriers_confirmed"] == 2  # the trap, and the click-only "More links" panel (its root, Phase 9)
    assert {w["workflow"] for w in impact["lost_workflows"]} == {"After-school registration",
                                                                "Show what 'More links' reveals"}
    assert {c["control"] for c in impact["unavailable_choices"]} == {"Program"}
    assert {s["path"] for s in impact["keyboard_unreachable_states"]} >= {"/sites/portal-school/transport"}

    cost = res["cost"]
    assert cost["by_purpose"]["discover"]["calls"] >= 5 and cost["by_purpose"]["investigate"]["calls"] == 1
    assert cost["by_purpose"]["repair"]["calls"] >= 1 and cost["cost_usd"] == 0.0
    kinds = {k for k, _ in events}
    assert {"phase", "crawl_state", "workflows", "workflow_result", "llm_call", "repair"} <= kinds
    # The trap's overlay, and the click-only "More links" panel's: a keyboard-graph finding, repaired and verified by
    # the probe that found it (repair/graph.py).
    assert res["summary"]["repairs_verified"] == 2
    more = by_name["Show what 'More links' reveals"]["repair"]
    assert more["verified"] and more["check"] == "keyboard flow graph probe", more
    assert more["attempts"][-1]["probe"]["pointer_same"] and more["attempts"][-1]["probe"]["keyboard_ok"]
