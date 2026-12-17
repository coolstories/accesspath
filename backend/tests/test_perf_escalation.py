"""Performance plan P-WS3: escalation to the stronger model only on evidence it could help, within a per-audit budget,
with every decision recorded and whether each escalation resolved the uncertainty. Mock models only (no paid calls)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import accesspath.explore.operator as op
from accesspath.explore import kb_operator
from accesspath.explore.discover import DiscoveredWorkflow
from accesspath.explore.operator import Rehearsal, escalation_evidence
from accesspath.explore.pipeline import (EscalationTracker, ExploreOptions, ExplorationPipeline, crawl_target_match,
                                         escalation_tracker)
from accesspath.explore.snapshot import PageSnapshot, SnapControl
from accesspath.llm.client import CostLedger, LLMCall, LLMClient
from accesspath.llm.mock import MockProvider
from accesspath.models import TaskStep

HOME = "https://site.test/"
# The cheap model's give-up in the profiled Peninsula Bridge audit (video task), verbatim.
ABSENT = "gave up: No embedded video or play control exists on the page; the media elements are static images."


def _turn(tool: str, status: str = "ok", effect: str = "", message: str = "") -> dict:
    return {"n": 0, "tool": tool, "status": status, "effect": effect, "message": message, "args": {}}


def _crawler(*controls: SnapControl, url: str = HOME) -> SimpleNamespace:
    return SimpleNamespace(snapshots={"S0": PageSnapshot(url=url, controls=list(controls))})


PLAY = SnapControl(fp="#play", tag="div", role="button", name="Play")
NAV = [SnapControl(fp="#about", tag="button", role="button", name="About Us"),
       SnapControl(fp="#donate", tag="a", role="link", name="Donate", href=HOME + "donate")]


def _video_task(steps: bool = True) -> DiscoveredWorkflow:
    return DiscoveredWorkflow(id="w6", name="Play the homepage video", goal="Start the embedded media on the page",
                              state="S0", start_url=HOME,
                              steps=[TaskStep(action="activate", target="Play")] if steps else [])


# ------------------------------------------------------------------ the rules (pure, over the record and the crawl)
def test_absent_target_with_no_matching_crawl_control_is_not_escalated() -> None:
    go, rule, why = escalation_evidence({"reason": ABSENT, "turns": []}, "")
    assert (go, rule) == (False, "target_absent")
    assert why == "not escalated: target not found on the page by the operator or the crawl"


def test_absent_target_that_the_crawl_did_record_is_escalated() -> None:
    go, rule, why = escalation_evidence({"reason": ABSENT, "turns": []}, "button 'Play'")
    assert (go, rule) == (True, "target_in_crawl") and "button 'Play'" in why
    # No crawl data for the page: the absence cannot be checked, so the stronger model still tries (recall first).
    assert escalation_evidence({"reason": ABSENT}, None)[:2] == (True, "absent_unchecked")


@pytest.mark.parametrize("reason", ["AI call failed (local LLM spending cap of $0.0700 reached)",
                                    "navigation failed: Page.goto: net::ERR_TIMED_OUT",
                                    "budget: the exploration's AI cost ceiling was reached before this task was rehearsed",
                                    "engine error: Target closed"])
def test_resource_stops_are_not_escalated(reason: str) -> None:
    assert escalation_evidence({"reason": reason}, "button 'Play'")[:2] == (False, "resource_stop")


def test_a_human_verification_give_up_is_not_escalated() -> None:
    assert escalation_evidence({"reason": "gave up: the form needs a CAPTCHA"}, "button 'Send'")[:2] == \
        (False, "human_verification")


def test_uncertain_endings_escalate() -> None:
    def rule(reason: str, turns: list | None = None) -> tuple[bool, str]:
        return escalation_evidence({"reason": reason, "turns": turns or []}, "")[:2]

    assert rule("gave up: x") == (True, "gave_up_other")  # Phase 8 test: a share that can pay for it escalates
    assert rule("gave up: the date field rejects every value typed") == (True, "gave_up_other")
    assert rule("stalled: 3 claims refused; last: ...") == (True, "contradiction")
    assert rule("stalled: claimed the task was done 3 times without any submission") == (True, "contradiction")
    assert rule("state outcome refused: 'x' also on a copy of the page left alone 9 s") == (True, "contradiction")
    assert rule("stalled: went back and forth between the same two page states for 6 actions") == (True, "action_loop")
    assert rule("finished only through another page (/contact) after starting here") == (True, "rerouted")
    assert rule("Failed checks: submission") == (True, "unverified")
    assert rule("AI call failed (provider error 502)") == (True, "cheap_model_error")


def test_a_step_limit_escalates_only_with_progress_or_an_action_loop() -> None:
    lim = "rehearsal budget reached"
    progress = [_turn("look"), _turn("click", effect="2 new controls appeared")]
    loop = [_turn("click", "refused"), _turn("click", "failed"), _turn("type", "refused"), _turn("look")]
    idle = [_turn("look"), _turn("find", effect="no control on the page has those words"), _turn("scroll", effect="scrolled"),
            _turn("click", effect="no observable change")]
    assert escalation_evidence({"reason": lim, "turns": progress}, "")[:2] == (True, "limit_with_progress")
    assert escalation_evidence({"reason": "rehearsal time limit reached", "turns": loop}, "")[:2] == \
        (True, "limit_with_action_loop")
    assert escalation_evidence({"reason": lim, "turns": idle}, "")[:2] == (False, "limit_without_progress")
    # Progress long ago (before the last 8 turns) is not progress now.
    assert escalation_evidence({"reason": lim, "turns": progress + idle * 2}, "")[:2] == (False, "limit_without_progress")


def test_crawl_target_match_reads_the_task_page_and_its_revealed_states() -> None:
    wf = _video_task()
    assert crawl_target_match(wf, _crawler(*NAV, PLAY)) == "button 'Play'"
    assert crawl_target_match(_video_task(steps=False), _crawler(*NAV, PLAY)) == "button 'Play'"  # by the name's words
    assert crawl_target_match(wf, _crawler(*NAV)) == ""
    assert crawl_target_match(wf, _crawler(SnapControl(fp="#v", tag="video", name=""), *NAV)) == "video 'video'"
    assert crawl_target_match(wf, _crawler(PLAY, url=HOME + "press")) is None  # the crawl never saw this page
    assert crawl_target_match(wf, None) is None


# ------------------------------------------------------------------ the gate inside the pipeline
def _pipe(monkeypatch, crawler=None, strong=None, **opts) -> tuple[ExplorationPipeline, object, object]:
    client = LLMClient(MockProvider([]), ledger=CostLedger())
    pipe = ExplorationPipeline("x", HOME, client, ExploreOptions(cost_ceiling_usd=4.0, operator_parallel=1, **opts))
    pipe.crawler = crawler
    cheap = object()
    strong = strong if strong is not None else object()
    monkeypatch.setattr(pipe, "task_clients", lambda budget: (cheap, strong))
    return pipe, cheap, strong


def _script(monkeypatch, cheap_reason: str, strong_result: Rehearsal | None = None, spend: float = 0.0) -> list:
    """The cheap attempt ends with `cheap_reason`; the escalated one (called with scale) returns `strong_result` after
    recording `spend` USD on its client's ledger."""
    seen: list = []

    async def fake(cl, wf, prefix, **kw):
        strong = kw.get("scale") is not None
        seen.append("strong" if strong else "cheap")
        if not strong:
            return Rehearsal(completed=False, reason=cheap_reason,
                             turns=[op.Turn(n=1, tool="click", status="ok", effect="the look of button \"Play\" changed")])
        if spend and isinstance(cl, LLMClient):
            cl.ledger.record(LLMCall(purpose="operate", model="strong", input_tokens=1, output_tokens=1, cost_usd=spend,
                                     cached=False, latency_s=1.0, ok=True))
        res = strong_result or Rehearsal(completed=False, reason="gave up: still nothing")
        res.calls = 3
        return res

    monkeypatch.setattr(op, "rehearse", fake)
    return seen


async def test_target_absent_and_not_in_the_crawl_skips_the_stronger_model(monkeypatch) -> None:
    pipe, _, _ = _pipe(monkeypatch, crawler=_crawler(*NAV))
    seen = _script(monkeypatch, ABSENT)
    reh = await pipe._rehearse(_video_task(), budget=0.5)
    assert seen == ["cheap"]
    assert reh.escalation["escalated"] is False and reh.escalation["rule"] == "target_absent"
    assert reh.record()["escalation"]["reason"] == "not escalated: target not found on the page by the operator or the crawl"


async def test_target_absent_but_in_the_crawl_escalates_and_tracks_an_unresolved_outcome(monkeypatch) -> None:
    # The Peninsula Bridge video case: the cheap model said no play control exists; the crawl recorded a "Play" button.
    strong = LLMClient(MockProvider([], model="anthropic/claude-sonnet-5.5"), ledger=CostLedger())
    pipe, _, _ = _pipe(monkeypatch, crawler=_crawler(*NAV, PLAY), strong=strong)
    seen = _script(monkeypatch, ABSENT, Rehearsal(completed=False, reason="gave up: The embedded video area shows 'We "
                                                  "couldn't verify the security of your connection' with no play control"),
                   spend=0.133)
    reh = await pipe._rehearse(_video_task(), budget=0.5)
    assert seen == ["cheap", "strong"]
    esc = reh.escalation
    assert esc["escalated"] is True and esc["rule"] == "target_in_crawl" and "Play" in esc["crawl_match"]
    assert esc["resolved"] is False and esc["outcome"] == "still uncertain"
    assert esc["calls"] == 3 and esc["cost_usd"] == pytest.approx(0.133) and esc["seconds"] >= 0
    assert strong.ledger.spent_usd == pytest.approx(0.133)  # the spend reached the task's (here: the client's) ledger
    s = escalation_tracker(pipe).summary()
    assert (s["considered"], s["escalated"], s["resolved"]) == (1, 1, 0) and s["cost_usd"] == pytest.approx(0.133)


async def test_resolved_when_the_stronger_attempt_completes_or_fails_clearly(monkeypatch) -> None:
    pipe, _, _ = _pipe(monkeypatch, crawler=_crawler(*NAV, PLAY))
    _script(monkeypatch, "rehearsal budget reached",
            Rehearsal(completed=True, reason="completed: the verifier observed the submission",
                      steps=[TaskStep(action="activate", target="Play")]))
    # (the cheap attempt's last turn changed the page: a step limit reached while making progress)
    reh = await pipe._rehearse(_video_task(), budget=0.5)
    assert reh.completed and reh.escalation["rule"] == "limit_with_progress"
    assert reh.escalation["resolved"] is True and reh.escalation["outcome"] == "verified"
    # A clear failure: the stronger model met a CAPTCHA. Resolved (no further attempt can change it), not completed.
    pipe2, _, _ = _pipe(monkeypatch, crawler=_crawler(*NAV, PLAY))
    _script(monkeypatch, "stalled: went back and forth between the same two page states for 6 actions",
            Rehearsal(completed=False, reason="gave up: the video asks for a CAPTCHA first"))
    reh2 = await pipe2._rehearse(_video_task(), budget=0.5)
    assert not reh2.completed and reh2.escalation["resolved"] is True and reh2.escalation["outcome"] == "clear failure"


async def test_a_resource_stop_is_not_escalated(monkeypatch) -> None:
    pipe, _, _ = _pipe(monkeypatch, crawler=_crawler(*NAV, PLAY))
    seen = _script(monkeypatch, "navigation failed: Page.goto: net::ERR_TIMED_OUT")
    reh = await pipe._rehearse(_video_task(), budget=0.5)
    assert seen == ["cheap"] and reh.escalation["rule"] == "resource_stop" and not reh.escalation["escalated"]


async def test_the_escalation_count_budget_is_per_audit(monkeypatch) -> None:
    pipe, _, _ = _pipe(monkeypatch, crawler=_crawler(*NAV, PLAY), escalation_max=1)
    seen = _script(monkeypatch, ABSENT)
    await pipe._rehearse(_video_task(), budget=0.5)
    reh = await pipe._rehearse(_video_task().model_copy(update={"id": "w7"}), budget=0.5)
    assert seen == ["cheap", "strong", "cheap"]
    assert reh.escalation["rule"] == "budget_spent" and reh.escalation["reason"].startswith(
        "not escalated: escalation budget spent")
    s = escalation_tracker(pipe).summary()
    assert (s["considered"], s["escalated"]) == (2, 1) and s["skipped_by_rule"] == {"budget_spent": 1}


async def test_the_escalation_usd_budget_caps_and_is_spent(monkeypatch) -> None:
    # 30 % of a $0.50 ceiling = $0.15 for at most 5 escalations: each may spend what is left over those still allowed,
    # but at least one call's worth ($0.04). Each spends its whole allotment; after three, $0.03 is left: spent.
    strong = LLMClient(MockProvider([], model="anthropic/claude-sonnet-5.5"), ledger=CostLedger())
    client = LLMClient(MockProvider([]), ledger=CostLedger())
    pipe = ExplorationPipeline("x", HOME, client, ExploreOptions(cost_ceiling_usd=0.50, operator_parallel=1,
                                                                escalation_max=5))
    pipe.crawler = _crawler(*NAV, PLAY)
    monkeypatch.setattr(pipe, "task_clients", lambda budget: (object(), strong))
    caps: list = []

    async def fake(cl, wf, prefix, **kw):
        if kw.get("scale") is None:
            return Rehearsal(completed=False, reason=ABSENT)
        caps.append(cl.ledger.max_usd)
        cl.ledger.record(LLMCall(purpose="operate", model="s", input_tokens=1, output_tokens=1, cost_usd=cl.ledger.max_usd,
                                 cached=False, latency_s=1.0, ok=True))
        return Rehearsal(completed=False, reason="gave up: still nothing")

    monkeypatch.setattr(op, "rehearse", fake)
    for i in range(4):
        last = await pipe._rehearse(_video_task().model_copy(update={"id": f"w{i}"}), budget=0.5)
    assert caps == [pytest.approx(0.04)] * 3
    assert last.escalation["reason"].startswith("not escalated: escalation budget spent ($0.120 of $0.150")
    s = escalation_tracker(pipe).summary()
    assert s["escalated"] == 3 and s["skipped_by_rule"] == {"budget_spent": 1}
    assert s["cost_usd"] == pytest.approx(0.12) and s["limits"] == {"max": 5, "cap_usd": pytest.approx(0.15)}
    assert strong.ledger.spent_usd == pytest.approx(0.12)  # each escalation's ledger reports to the task's ledger


def test_the_tracker_divides_what_is_left_over_the_escalations_still_allowed() -> None:
    tr = EscalationTracker(2, 1.2)
    usd, why = tr.allot()
    assert usd == pytest.approx(0.6) and why == ""
    tr.start(usd)
    usd2, _ = tr.allot()  # a concurrent escalation gets the other half
    assert usd2 == pytest.approx(0.6)
    tr.start(usd2)
    assert tr.allot()[0] == 0 and "2 of 2" in tr.allot()[1]
    tr.finish(0.6, 0.1)
    assert tr.spent == pytest.approx(0.1) and tr.in_flight == pytest.approx(0.6)


async def test_the_audit_summary_counts_every_decision(monkeypatch) -> None:
    pipe, _, _ = _pipe(monkeypatch, crawler=_crawler(*NAV))
    _script(monkeypatch, ABSENT)
    await pipe._rehearse(_video_task(), budget=0.5)  # skipped: target absent, crawl agrees
    _script(monkeypatch, "navigation failed: net::ERR")
    await pipe._rehearse(_video_task().model_copy(update={"id": "w8"}), budget=0.5)  # skipped: resource stop
    _script(monkeypatch, "stalled: 3 claims refused; last: x",
            Rehearsal(completed=True, reason="completed: the verifier observed the submission",
                      steps=[TaskStep(action="activate", target="Send")]))
    await pipe._rehearse(_video_task().model_copy(update={"id": "w9"}), budget=0.5)  # escalated, resolved
    s = escalation_tracker(pipe).summary()
    assert {k: s[k] for k in ("considered", "escalated", "resolved", "skipped_by_rule")} == {
        "considered": 3, "escalated": 1, "resolved": 1, "skipped_by_rule": {"target_absent": 1, "resource_stop": 1}}
    assert [d["workflow_id"] for d in s["decisions"]] == ["w6", "w8", "w9"]
    assert set(s) >= {"cost_usd", "seconds"}


# ------------------------------------------------------------------ the AI keyboard second opinion: same gate and budget
def _kb_stub(strong, reason: str = "gave up: no way to reach it", **opt):
    async def fake_attempt(client, task, mouse, want, **kw):
        ok = client == "good"
        return SimpleNamespace(same_outcome=ok, record=lambda: {"same_outcome": ok, "completed": ok, "calls": 2,
                                                                 "reason": "completed" if ok else reason})

    pipe = SimpleNamespace(client="bad", prefix="/sites/", cancel=SimpleNamespace(cancelled=False), over_cost=lambda: False,
                           opt=SimpleNamespace(vision=False, ai_keyboard_escalate=True, **opt), strong_client=lambda: strong)
    return pipe, fake_attempt


async def test_the_keyboard_second_opinion_uses_the_same_gate_and_budget(monkeypatch) -> None:
    from accesspath.explore.alternatives import submitted_values  # noqa: F401 - imported by _ai_keyboard

    rep = SimpleNamespace(standard=SimpleNamespace(submissions=[{"body": {"fields": {"tickets": "3"}}}], steps=[]))
    task = SimpleNamespace(completion=None)
    wf = SimpleNamespace(id="wk", to_task=lambda prefix: task)
    monkeypatch.setattr(kb_operator, "route_pages", lambda std: set())
    # Escalated and resolved (the stronger keyboard user reached the mouse user's outcome).
    pipe, fake = _kb_stub("good")
    monkeypatch.setattr(kb_operator, "attempt", fake)
    got = await ExplorationPipeline._ai_keyboard(pipe, wf, rep)
    assert got["same_outcome"] is True and got["escalation"]["escalated"] is True and got["escalation"]["resolved"] is True
    # A resource stop: not escalated.
    pipe, fake = _kb_stub("good", reason="AI call failed (local LLM spending cap of $0.01 reached)")
    monkeypatch.setattr(kb_operator, "attempt", fake)
    got = await ExplorationPipeline._ai_keyboard(pipe, wf, rep)
    assert got["same_outcome"] is False and got["escalation"]["rule"] == "resource_stop"
    # The audit's escalation budget is spent: not escalated.
    pipe, fake = _kb_stub("good", escalation_max=0)
    monkeypatch.setattr(kb_operator, "attempt", fake)
    got = await ExplorationPipeline._ai_keyboard(pipe, wf, rep)
    assert got["same_outcome"] is False and got["escalation"]["rule"] == "budget_spent"
    assert escalation_tracker(pipe).summary()["skipped_by_rule"] == {"budget_spent": 1}


def test_defaults() -> None:
    o = ExploreOptions()
    assert (o.escalation_max, o.escalation_share, o.ai_keyboard_escalate) == (2, 0.3, False)
