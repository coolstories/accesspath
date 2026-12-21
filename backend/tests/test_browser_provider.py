"""Optional remote browser provider (browser/notte.py): settings, refusal, and the remote-context path.

The remote path is exercised without renting a browser: provider "cdp" connects over CDP to a Chromium started here
with remote debugging, which is how a Notte session is reached (one pre-made context; new_context not available)."""

from __future__ import annotations

import json
import os

import httpx
import pytest

from accesspath.browser import notte
from accesspath.browser.notte import SAFE_OPTIONS, NotteSession, ProviderRefused, check_settings
from accesspath.config import Settings, get_settings, set_settings

OFF = {"proxies": False, "solve_captchas": False, "record_session": False, "log_session": False,
       "secret_proxy": None, "started_without_proxy": False}


def test_every_session_asks_for_proxies_captcha_solving_ads_recording_and_logging_off() -> None:
    for k in ("proxies", "solve_captchas", "block_ads", "record_session", "log_session"):
        assert SAFE_OPTIONS[k] is False, k
    assert SAFE_OPTIONS["dialog_policy"] == "client"


def test_a_session_counts_as_safe_only_when_it_reports_each_setting_explicitly_off() -> None:
    assert check_settings(OFF) == []
    assert set(check_settings({})) == set(notte.VERIFIED_OFF)  # missing is not "off" (the API's defaults are on)
    assert check_settings({**OFF, "record_session": True}) == ["record_session"]
    assert check_settings({**OFF, "secret_proxy": {"id": "x"}}) == ["secret_proxy"]


def _transport(status: dict, calls: list) -> httpx.MockTransport:
    def handler(req: httpx.Request) -> httpx.Response:
        calls.append((req.method, req.url.path, req.headers.get("authorization", ""), req.content))
        if req.method == "POST" and req.url.path == "/sessions/start":
            return httpx.Response(200, json={"session_id": "s1", "cdp_url": "wss://cdp.example/s1", "status": "active"})
        if req.method == "GET" and req.url.path == "/sessions/s1":
            return httpx.Response(200, json=status)
        if req.method == "DELETE" and req.url.path == "/sessions/s1/stop":
            return httpx.Response(200, json={"session_id": "s1", "status": "closed"})
        return httpx.Response(404)
    return httpx.MockTransport(handler)


async def test_a_session_reporting_any_setting_on_is_stopped_and_refused(monkeypatch) -> None:
    monkeypatch.setenv("NOTTE_API_KEY", "test-key-not-real")
    calls: list = []
    async with httpx.AsyncClient(transport=_transport({**OFF, "log_session": True}, calls)) as client:
        with pytest.raises(ProviderRefused) as exc:
            await NotteSession.start(client)
    assert "log_session" in str(exc.value) and "test-key-not-real" not in str(exc.value)
    assert [c[:2] for c in calls] == [("POST", "/sessions/start"), ("GET", "/sessions/s1"), ("DELETE", "/sessions/s1/stop")]
    assert json.loads(calls[0][3]) == SAFE_OPTIONS
    assert calls[0][2] == "Bearer test-key-not-real"


async def test_a_session_reporting_everything_off_is_used(monkeypatch) -> None:
    monkeypatch.setenv("NOTTE_API_KEY", "test-key-not-real")
    calls: list = []
    async with httpx.AsyncClient(transport=_transport(OFF, calls)) as client:
        s = await NotteSession.start(client)
        assert (s.session_id, s.cdp_url) == ("s1", "wss://cdp.example/s1")
        await s.stop(client)
    assert calls[-1][:2] == ("DELETE", "/sessions/s1/stop")


async def test_no_key_no_session_and_cdp_only_on_this_machine(monkeypatch) -> None:
    monkeypatch.delenv("NOTTE_API_KEY", raising=False)
    with pytest.raises(ProviderRefused):
        await NotteSession.start()
    old = get_settings()
    set_settings(Settings(browser_provider="cdp"))
    try:
        monkeypatch.setenv("ACCESSPATH_CDP_URL", "http://203.0.113.5:9222")
        with pytest.raises(ProviderRefused):
            await notte.open_remote()
    finally:
        set_settings(old)


@pytest.fixture
async def remote_browser(monkeypatch):
    """A Chromium with remote debugging, standing in for a remote provider; the engine reaches it over CDP."""
    from playwright.async_api import async_playwright

    port = int(os.environ.get("ACCESSPATH_TEST_CDP_PORT", "9398"))
    async with async_playwright() as pw:
        host = await pw.chromium.launch(args=[f"--remote-debugging-port={port}"])
        monkeypatch.setenv("ACCESSPATH_CDP_URL", f"http://127.0.0.1:{port}")
        old = get_settings()
        set_settings(Settings(browser_provider="cdp", live=True))
        try:
            yield
        finally:
            set_settings(old)
            await host.close()


@pytest.mark.browser
async def test_over_a_remote_context_no_request_leaves_through_a_service_worker(bench_server, remote_browser) -> None:
    from accesspath.browser.session import BrowserManager

    origin = get_settings().bench_origin
    run = "swremote1"
    mgr = BrowserManager()
    try:
        async with mgr.isolated_context({origin}, "/sites/") as (_ctx, page, log):
            await page.goto(f"{origin}/sites/t7-live/sw?run={run}")
            state = await page.evaluate("window.swProbe")
            await page.wait_for_timeout(800)
        assert state.startswith("refused"), state  # no worker is ever registered, as locally
        assert mgr._browser is None  # the run used the remote browser; no local one was launched
        assert httpx.get(f"{origin}/sites/api/state/{run}").json()["submissions"] == []
    finally:
        await mgr.close()


@pytest.mark.browser
async def test_over_a_remote_context_keyboard_only_is_enforced_before_the_page(bench_server, remote_browser) -> None:
    from accesspath.browser.executor import ActionExecutor
    from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, PolicyViolation
    from accesspath.browser.session import BrowserManager
    from accesspath.models import AgentMode, RunTrace

    origin = get_settings().bench_origin
    mgr = BrowserManager()
    try:
        async with mgr.isolated_context({origin}, "/sites/") as (_ctx, page, log):
            await page.goto(f"{origin}/sites/t7-live/search-field")
            await page.evaluate("window.__ptr = 0; addEventListener('pointerdown', () => window.__ptr++, true)")
            trace = RunTrace(run_id="t", mode=AgentMode.KEYBOARD, task_id="t", start_url=origin)
            ex = ActionExecutor(page=page, policy=KEYBOARD_ONLY_POLICY, trace=trace, on_input=log.mark_input)
            with pytest.raises(PolicyViolation):
                await ex.execute({"kind": "click", "x": 200, "y": 200})
            await ex.execute({"kind": "press", "key": "Tab"})
            assert trace.denials[0].denied_reason.startswith("keyboard-only: mouse input")
            assert await page.evaluate("window.__ptr") == 0  # the page never saw a pointer
            assert await page.evaluate("document.activeElement.tagName") in {"INPUT", "BUTTON"}
        assert mgr._browser is None
    finally:
        await mgr.close()


@pytest.mark.browser
async def test_over_a_remote_context_the_submission_is_intercepted_and_never_received(bench_server, remote_browser) -> None:
    from accesspath.browser.executor import CancelToken
    from accesspath.models import AgentMode, CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_agent

    url = get_settings().bench_origin + "/sites/t6-shown/badge-preview"
    task = TaskDefinition(id="remote-badge", title="t", objective="order a badge", start_url=url,
                          steps=[TaskStep(action="fill", target="Name on badge", value="Sam Example"),
                                 TaskStep(action="activate", target="Order badge")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), max_duration_s=60)
    run_id = new_run_id()
    for mode in (AgentMode.STANDARD, AgentMode.KEYBOARD):
        tr = await run_agent(task, mode, run_id=run_id, artifacts_dir=None, cancel=CancelToken(), screenshots="none", axe=False)
        assert tr.status.value == "completed", (mode, tr.status_reason)
        assert tr.submissions[-1]["intercepted"] is True
        state = httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run_id}-{mode.value}").json()
        assert state["submissions"] == []


@pytest.mark.browser
async def test_over_a_remote_context_the_run_limits_are_scaled_and_recorded(bench_server, remote_browser, monkeypatch) -> None:
    from accesspath import orchestrator
    from accesspath.browser.executor import CancelToken
    from accesspath.models import AgentMode, CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_agent

    seen: list = []

    async def fake_scale(page):
        seen.append(page)
        return 2.5, 40.0

    monkeypatch.setattr(orchestrator, "remote_time_scale", fake_scale)
    url = get_settings().bench_origin + "/sites/t6-shown/badge-preview"
    task = TaskDefinition(id="remote-scale", title="t", objective="order a badge", start_url=url,
                          steps=[TaskStep(action="fill", target="Name on badge", value="Sam Example"),
                                 TaskStep(action="activate", target="Order badge")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), max_duration_s=60)
    tr = await run_agent(task, AgentMode.KEYBOARD, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken(),
                         screenshots="none", axe=False)
    assert tr.status.value == "completed", tr.status_reason
    assert seen and tr.time_scale == 2.5


@pytest.mark.browser
async def test_a_local_run_keeps_its_limits(bench_server, monkeypatch) -> None:
    from accesspath import orchestrator
    from accesspath.browser.executor import CancelToken
    from accesspath.models import AgentMode, CompletionCondition, TaskDefinition, TaskStep
    from accesspath.orchestrator import new_run_id, run_agent

    async def never(page):
        raise AssertionError("a local browser is not measured")

    monkeypatch.setattr(orchestrator, "remote_time_scale", never)
    assert orchestrator.current_provider() == "local"
    url = get_settings().bench_origin + "/sites/t6-shown/badge-preview"
    task = TaskDefinition(id="local-scale", title="t", objective="order a badge", start_url=url,
                          steps=[TaskStep(action="fill", target="Name on badge", value="Sam Example"),
                                 TaskStep(action="activate", target="Order badge")],
                          allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True), max_duration_s=60)
    tr = await run_agent(task, AgentMode.KEYBOARD, run_id=new_run_id(), artifacts_dir=None, cancel=CancelToken(),
                         screenshots="none", axe=False)
    assert tr.status.value == "completed", tr.status_reason
    assert tr.time_scale == 1.0
