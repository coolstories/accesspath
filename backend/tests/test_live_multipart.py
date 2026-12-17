"""Live sites: a multipart form submission held by the guard, and the AI keyboard user's second opinion on it (D-C).

(i) The live guard records a held submission's body for outcome comparison. A form posted as multipart/form-data (a
fetch(FormData), as hosted form services do) is read with the standard library's MIME parser and the request's
Content-Type boundary: text fields by name, a file field by its file name, never the file's bytes.
(ii) A held submission counts only when the run's final step caused it. The AI keyboard user has no scripted steps: its
final step is its last Enter or Space before it reports done, up to the next key it presses. A submission held before
that key (a draft saved earlier) or after a later key (an autosave while it typed on) does not count.

Fixture: benchmark/sites/dev-live-multipart/sponsor (synthetic). Scripted mock models only (no paid calls)."""

from __future__ import annotations

import json
import re
from types import SimpleNamespace

import pytest

from accesspath.browser.session import parse_body, unreadable_body
from accesspath.config import Settings, get_settings, set_settings
from accesspath.models import AgentMode, CompletionCondition, TaskDefinition, TaskStep

BOUNDARY = "----WebKitFormBoundaryQ3x9ZpL0aTvYb7Kc"
CT = f"multipart/form-data; boundary={BOUNDARY}"


def _multipart(parts: list[tuple[str, bytes, str | None]], boundary: str = BOUNDARY) -> bytes:
    out = b""
    for name, value, filename in parts:
        out += f"--{boundary}\r\n".encode()
        if filename is None:
            out += f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8")
        else:
            out += (f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                    "Content-Type: application/octet-stream\r\n\r\n").encode("utf-8")
        out += value + b"\r\n"
    return out + f"--{boundary}--\r\n".encode()


# ---------------------------------------------------------------------------------------------------- (a) parse_body
def test_a_multipart_body_gives_its_text_fields_and_only_the_names_of_its_files() -> None:
    png = b"\x89PNG\r\n\x1a\n\x00\xff\xfe binary"
    body = _multipart([("name", "Sam Exémple".encode(), None), ("plaque", b"large", None),
                       ("photo", png, "sample-photo.png"), ("empty_upload", b"", ""),
                       ("topics", b"parks", None), ("topics", b"trees", None)])
    want = {"name": "Sam Exémple", "plaque": "large", "photo": "sample-photo.png", "empty_upload": "",
            "topics": "parks, trees"}
    assert parse_body(body, CT) == want
    # As text (Playwright's post_data for a body that decodes as UTF-8), and with the header's boundary quoted.
    text = _multipart([("name", "Sam Exémple".encode(), None), ("plaque", b"large", None)]).decode("utf-8")
    assert parse_body(text, CT) == {"name": "Sam Exémple", "plaque": "large"}
    assert parse_body(text, f'multipart/form-data; boundary="{BOUNDARY}"') == {"name": "Sam Exémple", "plaque": "large"}
    # The random boundary never becomes a key (the garbage key of the live run).
    assert not any("WebKitFormBoundary" in k for k in parse_body(body, CT))
    # No header: the body's own first line names the boundary.
    assert parse_body(text) == {"name": "Sam Exémple", "plaque": "large"}
    # File bytes are never kept.
    assert all("PNG" not in str(v) for v in parse_body(body, CT).values())


def test_a_large_multipart_body_is_read_up_to_its_own_cap() -> None:
    big = _multipart([("name", b"Sam", None), ("letter", b"x" * 20000, None), ("plaque", b"large", None)], "B")
    got = parse_body(big, "multipart/form-data; boundary=B")
    assert got["name"] == "Sam" and got["plaque"] == "large" and len(got["letter"]) == 20000  # past the 4000 of JSON
    huge = _multipart([("letter", b"x" * 200000, None), ("late", b"v", None)], "B")
    got = parse_body(huge, "multipart/form-data; boundary=B")
    assert len(got["letter"]) < 70000 and "late" not in got  # bounded


@pytest.mark.parametrize("raw,ct", [
    (_multipart([("name", b"Sam", None)]), "multipart/form-data; boundary=not-the-boundary"),  # wrong boundary
    (b"--x\r\ngarbage with no headers", "multipart/form-data; boundary=x"),
    (_multipart([("name", b"Sam", None)])[:50], CT),  # cut in its first part's header
    (b"\xff\xfe\x00\x89", CT),
    (b"no boundary line at all", "multipart/form-data"),
    ("\udcff\udcfe", CT),  # undecodable text
])
def test_a_malformed_multipart_body_is_recorded_as_unreadable_and_never_raises(raw, ct) -> None:
    got = parse_body(raw, ct)
    assert set(got) == {"_raw"} and unreadable_body(got), got
    assert "Sam" not in got["_raw"] and "\x89" not in got["_raw"]  # its size only, never its content


def test_json_and_form_encoded_bodies_are_parsed_as_before() -> None:
    assert parse_body('{"fields": {"name": "Sam"}, "run": "r1"}') == {"fields": {"name": "Sam"}, "run": "r1"}
    assert parse_body('{"a": 1}', "application/json") == {"a": 1}
    assert parse_body("[1, 2]") == {"_": [1, 2]}
    assert parse_body("name=Sam+Park&plaque=large") == {"name": "Sam Park", "plaque": "large"}
    assert parse_body("name=Sam", "application/x-www-form-urlencoded; charset=UTF-8") == {"name": "Sam"}
    assert parse_body("a=1&a=2") == {"a": "2"}  # last value wins, as before
    assert parse_body("just text") == {"just text": ""}
    assert parse_body("") == {} and parse_body(None) == {}
    long = "k=" + "v" * 5000
    assert parse_body(long) == {"k": "v" * 3998}  # the 4000-character cap still applies

    def before(raw):  # parse_body as it was (JSON or form-encoded only)
        from urllib.parse import parse_qsl

        if not raw:
            return {}
        raw = raw[:4000]
        try:
            value = json.loads(raw)
            return value if isinstance(value, dict) else {"_": value}
        except ValueError:
            pass
        pairs = parse_qsl(raw, keep_blank_values=True)
        return dict(pairs) if pairs else {"_raw": raw[:300]}

    for raw in ['{"q": "x"}', '"s"', "null", "a=1&b=&c", "&&", "x" * 5000, '{"bad json', "a%20b=c%26d", "é=ü", "  "]:
        assert parse_body(raw) == before(raw), raw
        assert parse_body(raw, "application/json") == before(raw), raw
    # A Content-Type that is not multipart is never read as multipart, whatever the body looks like.
    assert parse_body("--x\r\nfoo=bar", "application/x-www-form-urlencoded") == {"--x\r\nfoo": "bar"}


def test_per_page_load_hidden_fields_do_not_make_equal_outcomes_unequal() -> None:
    from accesspath.analysis.retest import _outcome

    def tr(fields: dict[str, str]):
        return SimpleNamespace(submissions=[{"body": fields}])

    mouse = {"form_id": "sponsor-1", "time_started": "1765700000", "control": "9f86d081884c7d659a2feaa0c55ad015",
             "name": "Sam Example", "plaque": "large", "attachment": "note.txt", "tfa_dbTimeStarted": "1765700000123"}
    keyboard = {**mouse, "time_started": "1765700042", "control": "0b5e4f1c8a3d9e2f7a6b1c0d5e4f3a2b",
                "tfa_dbTimeStarted": "1765700042999"}
    assert _outcome(tr(mouse)) == _outcome(tr(keyboard))
    # A different choice, or a time the person chose, still makes a different outcome.
    assert _outcome(tr(mouse)) != _outcome(tr({**keyboard, "plaque": "small"}))
    assert _outcome(tr({"start_time": "09:30"})) != _outcome(tr({"start_time": "10:30"}))
    assert _outcome(tr({"phone": "2025550143"})) != _outcome(tr({"phone": "2025550144"}))


# --------------------------------------------------------------------------------- (b) the live guard, in a browser
PAGE = "/sites/dev-live-multipart/sponsor"


def _task(steps: list[TaskStep]) -> TaskDefinition:
    return TaskDefinition(id="live-multipart", title="Sponsor a bench", objective="Sponsor a bench with a large plaque",
                          start_url=get_settings().bench_origin + PAGE, steps=steps, allowed_path_prefix="/sites/",
                          completion=CompletionCondition(submission=True), planner="ai", max_duration_s=60)


MOUSE_STEPS = [TaskStep(action="fill", target="Your name", value="Sam Example"),
               TaskStep(action="choose", target="Plaque size", value="Large plaque"),
               TaskStep(action="activate", target="Send sponsorship")]


@pytest.fixture
def live():
    old = get_settings()
    set_settings(Settings(live=True))
    try:
        yield
    finally:
        set_settings(old)


async def _mouse_run():
    from accesspath.browser.executor import CancelToken
    from accesspath.orchestrator import new_run_id, run_agent

    return await run_agent(_task(MOUSE_STEPS), AgentMode.STANDARD, run_id=new_run_id(), artifacts_dir=None,
                           cancel=CancelToken(), screenshots="none", axe=False)


@pytest.mark.browser
async def test_a_live_multipart_submission_is_held_and_its_fields_are_read(bench_server, browser_manager, live) -> None:
    tr = await _mouse_run()
    assert tr.status.value == "completed", (tr.status_reason, tr.submissions, tr.blocked_requests)
    sub = tr.submissions[-1]
    assert sub["intercepted"] is True and sub["path"] == "/sites/api/submit" and sub["after_final_step"] is True
    body = sub["body"]
    assert body["name"] == "Sam Example" and body["plaque"] == "large" and body["form_id"] == "sponsor-1"
    assert body["attachment"] == "note.txt" and body["notes"] == ""
    assert re.fullmatch(r"\d{10}", body["time_started"]) and re.fullmatch(r"[0-9a-f]{32}", body["control"])
    assert not any("Boundary" in k for k in body)
    assert any(b.startswith("submission (not sent):POST") for b in tr.blocked_requests)


# -------------------------------------------------------------------------- (c) the AI keyboard user's second opinion
def _client(script: list):
    """A scripted mock model: each entry is an action, or a function of the prompt's control list that returns one."""
    from accesspath.llm.client import CostLedger, LLMClient
    from accesspath.llm.mock import MockProvider

    it = iter(script)

    def respond(_system: str, user: str) -> str:
        act = next(it, {"tool": "give_up", "reason": "script ended"})
        if callable(act):
            act = act(user.split("<untrusted_controls>")[-1])
        return json.dumps({"thought": "", "action": act})

    return LLMClient(MockProvider(respond), ledger=CostLedger())


def _to(name: str):
    def pick(controls: str) -> dict:
        m = re.search(r"^\[(\d+)\] [^\n]*\"" + re.escape(name), controls, re.M)
        assert m, f"no control named {name!r}: {controls[-1500:]}"
        return {"tool": "tab_to", "id": int(m.group(1))}
    return pick


FILL = [_to("Your name"), {"tool": "type", "text": "Sam Example"}, _to("Small plaque"),
        {"tool": "press", "key": "ArrowDown"}]


@pytest.mark.browser
async def test_the_ai_keyboard_user_overturns_with_its_own_multipart_submission(bench_server, browser_manager, live) -> None:
    from accesspath.explore import kb_operator
    from accesspath.explore.alternatives import submitted_values

    mouse = await _mouse_run()
    want = submitted_values(mouse)
    assert want["name"] == "Sam Example" and want["plaque"] == "large", want
    script = FILL + [_to("Send sponsorship"), {"tool": "press", "key": "Enter"}, {"tool": "done"}]
    att = await kb_operator.attempt(_client(script), _task([MOUSE_STEPS[-1]]), MOUSE_STEPS, want, vision=False)
    rec = att.record()
    assert att.completed and att.same_outcome, (rec["reason"], rec["submitted"], [t["effect"] for t in rec["turns"]])
    assert att.submitted["name"] == "Sam Example" and att.submitted["plaque"] == "large"
    # Its own page load stamped other hidden values: equal outcomes all the same.
    assert att.submitted["control"] != want["control"]


@pytest.mark.browser
async def test_a_submission_held_before_the_final_activation_does_not_count(bench_server, browser_manager, live) -> None:
    """The draft save posts the very values the mouse user sent; then the AI user presses Enter on 'Show tips' and
    reports done. The draft was caused by an earlier key, not the final activation: no completion, no overturn."""
    from accesspath.explore import kb_operator
    from accesspath.explore.alternatives import submitted_values

    want = submitted_values(await _mouse_run())
    script = FILL + [_to("Save draft"), {"tool": "press", "key": "Enter"}, _to("Show tips"),
                     {"tool": "press", "key": "Enter"}, {"tool": "done"}]
    att = await kb_operator.attempt(_client(script), _task([MOUSE_STEPS[-1]]), MOUSE_STEPS, want, vision=False)
    rec = att.record()
    assert not att.completed and not att.same_outcome, rec
    # The draft was held (never sent), carried the same values, and was the reason done was accepted.
    assert rec["turns"][-1]["tool"] == "done" and rec["turns"][-1]["status"] == "ok", rec["turns"][-1]
    assert att.submitted.get("name") == "Sam Example" and att.submitted.get("plaque") == "large"
    assert "submission" in att.reason, att.reason


@pytest.mark.browser
async def test_a_submission_set_off_by_a_later_key_does_not_count(bench_server, browser_manager, live) -> None:
    """Enter on 'Show tips' (the last activation), then typing in Notes, whose autosave posts what was typed while the
    guard is still armed: held after the next key the AI user pressed, so not caused by the final activation."""
    from accesspath.explore import kb_operator
    from accesspath.explore.alternatives import submitted_values

    want = submitted_values(await _mouse_run())
    script = FILL + [_to("Show tips"), {"tool": "press", "key": "Enter"}, {"tool": "press", "key": "Tab"},
                     {"tool": "type", "text": "Bench by the pond"}, {"tool": "done"}]
    att = await kb_operator.attempt(_client(script), _task([MOUSE_STEPS[-1]]), MOUSE_STEPS, want, vision=False)
    rec = att.record()
    assert not att.completed and not att.same_outcome, rec
    # The autosave was held and carries what was typed (so done was accepted), but it is not the outcome.
    assert rec["turns"][-1]["tool"] == "done" and rec["turns"][-1]["status"] == "ok", rec["turns"]
    assert att.submitted.get("notes_autosave") == "Bench by the pond", att.submitted


def test_the_final_step_is_recorded_only_after_an_accepted_done_and_an_activation() -> None:
    from accesspath.explore.kb_operator import KeyboardOperator

    trace = SimpleNamespace(steps=[], actions=[])
    agent = SimpleNamespace(ctx=SimpleNamespace(trace=trace, now=lambda: 10.0))
    op = KeyboardOperator.__new__(KeyboardOperator)
    op.final_step, op.final_index = TaskStep(action="activate", target="keyboard attempt"), 0
    op._done, op._final_act, op._window_end = True, None, None
    op._record_final_step(agent)
    assert trace.steps == []  # no activation: nothing can count
    import time

    now = time.monotonic()
    op._done, op._final_act, op._window_end = False, now - 2.0, None
    op._record_final_step(agent)
    assert trace.steps == []  # done never accepted
    op._done, op._window_end = True, now - 1.0
    op._record_final_step(agent)
    (st,) = trace.steps
    assert st.index == 0 and st.status == "ok" and abs(st.started_t - 8.0) < 0.05
    assert abs(st.evidence["outcome_window_end"] - 9.0) < 0.05
