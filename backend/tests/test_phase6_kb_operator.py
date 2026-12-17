"""Phase 6: the AI keyboard user (explore/kb_operator.py), a second opinion on a confirmed barrier from a model that
works the page with keys only. Scripted stand-ins replace the model (no paid calls). Fixtures: benchmark/sites/t6-kbai/
(pages operable with keys the scripted agent was not taught: + and - on a counter, a slot picked by typing its number)
and t6-owner/icon-div-only (a true barrier)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from accesspath.config import get_settings
from accesspath.explore import kb_operator
from accesspath.models import CompletionCondition, TaskDefinition, TaskStep


class Scripted:
    """Answers with the given actions in order (then give_up). An action may be a function of the prompt."""

    def __init__(self, actions):
        self.actions = list(actions)
        self.prompts = []
        self.provider = SimpleNamespace(model="scripted")

    async def ask_json(self, _kind, _system, prompt, **_kw):
        self.prompts.append(prompt)
        act = self.actions.pop(0) if self.actions else {"tool": "give_up", "reason": "script ended"}
        act = act(prompt) if callable(act) else act
        return {"thought": "t", "action": act}, None


def _task(path: str) -> TaskDefinition:
    return TaskDefinition(id="kbai", title="Buy tickets", objective="Buy three tickets", start_url=get_settings().bench_origin + path,
                          steps=[TaskStep(action="activate", target="x")], allowed_path_prefix="/sites/",
                          completion=CompletionCondition(submission=True), planner="ai", max_duration_s=60)


@pytest.mark.browser
async def test_the_ai_keyboard_user_reaches_the_mouse_users_outcome_with_the_pages_own_keys(bench_server, browser_manager) -> None:
    client = Scripted([{"tool": "tab_to", "id": 2}, {"tool": "press", "key": "+", "times": 2}, {"tool": "tab_to", "id": 4},
                       {"tool": "press", "key": "Enter"}, {"tool": "done"}])
    att = await kb_operator.attempt(client, _task("/sites/t6-kbai/plus-minus"), [TaskStep(action="activate", target="Add a ticket")],
                                    {"tickets": "3"}, vision=False)
    assert att.completed and att.same_outcome, att.record()
    # The model saw the page's own instructions and which control had focus.
    assert "press + or - to change it" in client.prompts[1] and "FOCUS: [2]" in client.prompts[1]


@pytest.mark.browser
async def test_a_different_outcome_does_not_overturn_the_barrier(bench_server, browser_manager) -> None:
    client = Scripted([{"tool": "tab_to", "id": 2}, {"tool": "press", "key": "+"}, {"tool": "tab_to", "id": 4},
                       {"tool": "press", "key": "Enter"}, {"tool": "done"}])
    att = await kb_operator.attempt(client, _task("/sites/t6-kbai/plus-minus"), [], {"tickets": "3"}, vision=False)
    assert att.completed and not att.same_outcome  # two tickets bought, the mouse user bought three


@pytest.mark.browser
async def test_mouse_tools_are_refused_and_keys_go_through_the_keyboard_policy(bench_server, browser_manager) -> None:
    client = Scripted([{"tool": "click", "id": 1}, {"tool": "press", "key": "F12"}, {"tool": "press", "key": "Control+a"},
                       {"tool": "give_up", "reason": "no way"}])
    att = await kb_operator.attempt(client, _task("/sites/t6-owner/icon-div-only"), [], {"colour": "Clay"}, vision=False)
    assert not att.completed and att.reason.startswith("gave up")
    statuses = [(t.tool, t.status) for t in att.turns]
    assert statuses[0] == ("click", "refused") and statuses[1][1] in {"failed", "refused"} and statuses[2][1] in {"failed", "refused"}


async def test_a_barrier_is_overturned_only_by_the_mouse_users_outcome(monkeypatch) -> None:
    from accesspath.explore.pipeline import ExplorationPipeline

    async def fake_attempt(client, task, mouse, want, **kw):
        return SimpleNamespace(same_outcome=client == "good", record=lambda: {"same_outcome": client == "good", "reason": "r"})

    monkeypatch.setattr(kb_operator, "attempt", fake_attempt)
    rep = SimpleNamespace(standard=SimpleNamespace(submissions=[{"body": {"fields": {"tickets": "3"}}}], steps=[]))
    wf = SimpleNamespace(to_task=lambda prefix: _task("/x"))

    def stub(client, escalate=False, strong=None):
        return SimpleNamespace(client=client, prefix="/sites/", cancel=SimpleNamespace(cancelled=False), over_cost=lambda: False,
                               opt=SimpleNamespace(vision=False, ai_keyboard_escalate=escalate), strong_client=lambda: strong)

    assert (await ExplorationPipeline._ai_keyboard(stub("good"), wf, rep))["same_outcome"] is True
    assert (await ExplorationPipeline._ai_keyboard(stub("bad"), wf, rep))["same_outcome"] is False
    # Escalation (when enabled) runs the stronger model with the first attempt kept inside the record.
    got = await ExplorationPipeline._ai_keyboard(stub("bad", True, "good"), wf, rep)
    assert got["same_outcome"] is True and got["escalated_from"]["same_outcome"] is False
    # Nothing recorded to match (an information outcome): no second opinion.
    rep2 = SimpleNamespace(standard=SimpleNamespace(submissions=[], steps=[]))
    assert await ExplorationPipeline._ai_keyboard(stub("good"), wf, rep2) is None


def _to(name: str):
    """tab_to the numbered control whose rendered line names `name` (numbers depend on the page's controls)."""
    import re

    def pick(prompt: str) -> dict:
        m = re.search(r"^\[(\d+)\] [^\n]*\"" + re.escape(name), prompt, re.M)
        assert m, f"no control named {name!r} in the prompt"
        return {"tool": "tab_to", "id": int(m.group(1))}
    return pick


@pytest.mark.browser
@pytest.mark.parametrize("path,steps", [
    # A link to a list version of the page.
    ("/sites/t6-kbai/depot-map", [_to("Choose from a list instead"), {"tool": "press", "key": "Enter"},
                                  _to("Depot"), {"tool": "press", "key": "H"}, _to("Collect from this depot"),
                                  {"tool": "press", "key": "Enter"}, {"tool": "done"}]),
    # A script-driven button that switches to a simple mode on another page.
    ("/sites/t6-kbai/locker-grid", [_to("Switch to simple mode"), {"tool": "press", "key": "Enter"},
                                    _to("Locker number"), {"tool": "type", "text": "L2"}, _to("Rent locker"),
                                    {"tool": "press", "key": "Enter"}, {"tool": "done"}]),
])
async def test_reaching_the_outcome_on_another_page_does_not_overturn_the_barrier(bench_server, browser_manager, path, steps) -> None:
    want = {"depot": "Harbour depot"} if "depot" in path else {"locker": "L2"}
    client = Scripted(steps)
    att = await kb_operator.attempt(client, _task(path), [TaskStep(action="activate", target="x")], want, vision=False,
                                    pages={get_settings().bench_origin + path})
    rec = att.record()
    # The attempt ends the moment it leaves the mouse user's route: another page is an alternative, judged separately.
    assert not att.same_outcome and not att.completed and rec["left_for"].endswith(("depot-list", "locker-simple")), rec
    assert "another page" in att.reason and len(client.prompts) == 2


@pytest.mark.browser
async def test_a_page_the_mouse_user_also_went_to_stays_in_the_route(bench_server, browser_manager) -> None:
    origin = get_settings().bench_origin
    client = Scripted([_to("Your name"), {"tool": "type", "text": "Sam Park"}, _to("Next"), {"tool": "press", "key": "Enter"},
                       _to("Plan"), {"tool": "press", "key": "F"}, _to("Register"), {"tool": "press", "key": "Enter"},
                       {"tool": "done"}])
    att = await kb_operator.attempt(client, _task("/sites/t6-kbai/wizard-one"), [], {"name": "Sam Park", "plan": "Family"},
                                    vision=False, pages={origin + "/sites/t6-kbai/wizard-one?run=x", origin + "/sites/t6-kbai/wizard-two/"})
    assert att.completed and att.same_outcome and not att.left_for, att.record()


def test_route_pages_are_the_runs_start_its_actions_pages_and_its_end() -> None:
    tr = SimpleNamespace(start_url="http://h/sites/a/one?run=1", final_url="http://h/sites/a/three#done",
                         actions=[SimpleNamespace(url_after="http://h/sites/a/two/"), SimpleNamespace(url_after=None)])
    assert kb_operator.route_pages(tr) == {"/sites/a/one", "/sites/a/two", "/sites/a/three"}


# ---- live sites: information outcomes ------------------------------------------------------------------------------
# A lookup, filter or calculation records nothing: its outcome is what the page shows. On real sites such tasks are
# common, and a mouse-only widget on their route (a calendar's day cells) is a barrier only if no keyboard route reaches
# the same result. The AI keyboard user is now held to the shown result (the task's text_present / text_absent), as the
# scripted keyboard agent is. Fixture: benchmark/sites/t7-live/day-lookup (mouse-only day cells, and a Day select).

def _id_of(prompt: str, name: str) -> int:
    import re

    m = re.search(r"\[(\d+)\] [a-z]+ \"" + re.escape(name) + "\"", prompt)
    assert m, prompt[-1500:]
    return int(m.group(1))


def _info_task() -> TaskDefinition:
    return TaskDefinition(id="kbai-info", title="Opening hours", objective="See the opening hours on 14 June",
                          start_url=get_settings().bench_origin + "/sites/t7-live/day-lookup",
                          steps=[TaskStep(action="activate", target="x")], allowed_path_prefix="/sites/",
                          completion=CompletionCondition(text_present="Hours on 14 June: 10:00 to 16:00"), planner="ai",
                          max_duration_s=60)


@pytest.mark.browser
async def test_an_information_outcome_is_matched_by_the_result_the_page_shows(bench_server, browser_manager) -> None:
    shown = ("Hours on 14 June: 10:00 to 16:00", "")
    client = Scripted([lambda p: {"tool": "done"},  # nothing shown yet: refused
                       lambda p: {"tool": "tab_to", "id": _id_of(p, "Day")}, {"tool": "press", "key": "1"},
                       {"tool": "press", "key": "4"},
                       lambda p: {"tool": "tab_to", "id": _id_of(p, "Show hours")}, {"tool": "press", "key": "Enter"},
                       {"tool": "done"}])
    att = await kb_operator.attempt(client, _info_task(), [TaskStep(action="activate", target="14")], {}, vision=False,
                                    shown=shown)
    assert att.turns[0].status == "refused" and "does not show" in att.turns[0].effect
    assert att.completed and att.same_outcome, att.record()
    assert "THE PAGE SHOWED THEM" in client.prompts[0] and "Hours on 14 June" in client.prompts[0]


@pytest.mark.browser
async def test_another_shown_result_is_not_the_mouse_users_outcome(bench_server, browser_manager) -> None:
    client = Scripted([lambda p: {"tool": "tab_to", "id": _id_of(p, "Day")}, {"tool": "press", "key": "1"},
                       {"tool": "press", "key": "3"},
                       lambda p: {"tool": "tab_to", "id": _id_of(p, "Show hours")}, {"tool": "press", "key": "Enter"},
                       {"tool": "done"}, {"tool": "give_up", "reason": "cannot"}])
    att = await kb_operator.attempt(client, _info_task(), [], {}, vision=False, shown=("Hours on 14 June: 10:00 to 16:00", ""))
    assert not att.same_outcome  # 13 June shown, the mouse user saw 14 June: done was refused, the barrier stands


def test_shows_checks_the_result_line_and_the_line_that_went_away() -> None:
    assert kb_operator.shows("Help\nCan I pause? Yes.", ("can i pause? yes.", "guest pass"))
    assert not kb_operator.shows("Can I pause? Yes.\nWhat is a guest pass?", ("Can I pause? Yes.", "guest pass"))


@pytest.mark.browser
async def test_the_ai_keyboard_user_reaches_a_styled_checkbox_through_its_label(bench_server, browser_manager) -> None:
    """Phase 8g (live7 usa.gov): the listed control is the <label> that draws the box; the native checkbox is off-screen.
    Focus lands on the checkbox, which the label stands for: that is reaching it."""
    client = Scripted([_to("Compost bin"), {"tool": "press", "key": "Space"}, _to("Reserve"),
                       {"tool": "press", "key": "Enter"}, {"tool": "done"}])
    att = await kb_operator.attempt(client, _task("/sites/t8-live/styled-checkbox"),
                                    [TaskStep(action="check", target="Compost bin")], {"bin": "compost"}, vision=False)
    assert att.completed and att.same_outcome, (att.record(), client.prompts[:1])
