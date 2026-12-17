"""Engine tests against a real Chromium and the local benchmark server."""

from __future__ import annotations

import httpx
import pytest

from accesspath.bench.scenarios import load_scenarios
from accesspath.browser.executor import ActionExecutor, CancelToken
from accesspath.browser.observer import Observer
from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, PolicyViolation
from accesspath.config import get_settings
from accesspath.models import AgentMode, RunTrace
from accesspath.orchestrator import new_run_id, run_differential, with_query

pytestmark = [pytest.mark.browser]


def _task(scenario: str, variant: str, **overrides):
    task = load_scenarios()[scenario].task(variant)
    return task.model_copy(update=overrides) if overrides else task


async def test_contexts_are_isolated(bench_server, browser_manager) -> None:
    origin = get_settings().bench_origin
    url = f"{origin}/sites/ok-native-registration/accessible"
    async with browser_manager.isolated_context({origin}) as (ctx_a, page_a, _):
        await page_a.goto(url)
        await page_a.evaluate("localStorage.setItem('secret', 'a'); document.cookie = 'sid=a; path=/'")
        async with browser_manager.isolated_context({origin}) as (ctx_b, page_b, _):
            await page_b.goto(url)
            assert await page_b.evaluate("localStorage.getItem('secret')") is None
            assert "sid=a" not in await page_b.evaluate("document.cookie")
            assert ctx_a is not ctx_b


async def test_network_guard_blocks_foreign_origins_and_evaluator_paths(bench_server, browser_manager) -> None:
    origin = get_settings().bench_origin
    async with browser_manager.isolated_context({origin}, "/sites/ok-native-registration/") as (_, page, log):
        await page.goto(f"{origin}/sites/ok-native-registration/accessible")
        ext = await page.evaluate("fetch('http://example.com/').then(() => 'ok', () => 'blocked')")
        state = await page.evaluate("fetch('/sites/api/state/x').then(r => 'ok:' + r.status, () => 'blocked')")
        meta = await page.evaluate("fetch('http://169.254.169.254/').then(() => 'ok', () => 'blocked')")
        assert (ext, state, meta) == ("blocked", "blocked", "blocked")
        assert any("example.com" in b for b in log.blocked)
        assert any("/sites/api/state" in b for b in log.blocked)
        # Navigation outside the task's path prefix is refused.
        with pytest.raises(Exception):
            await page.goto(f"{origin}/sites/ctrl-div-button-registration/broken")
        assert page.url.endswith("/sites/ok-native-registration/accessible")


async def test_observer_is_read_only(bench_server, browser_manager) -> None:
    origin = get_settings().bench_origin
    async with browser_manager.isolated_context({origin}) as (_, page, _):
        await page.goto(f"{origin}/sites/ok-apg-datepicker-appointment/accessible")
        await page.evaluate(
            "window.__mut = 0; new MutationObserver(m => { window.__mut += m.length })"
            ".observe(document, {subtree: true, childList: true, attributes: true, characterData: true});"
            "window.__focusChanges = 0; document.addEventListener('focusin', () => window.__focusChanges++, true);"
        )
        before = await page.evaluate("document.documentElement.outerHTML")
        obs = Observer(page)
        cands = await obs.candidates()
        assert cands, "observer should list perceivable controls"
        for d in cands[:20]:
            await obs.state(d.fp)
            await obs.hit_test(d.fp)
            await obs.label_for(d.fp)
        await obs.focused()
        await obs.focus_info()
        await obs.signature()
        await obs.dialogs()
        await obs.popup_options()
        await obs.calendar()
        await obs.focused_date()
        await obs.visible_text()
        assert await page.evaluate("window.__mut") == 0
        assert await page.evaluate("window.__focusChanges") == 0
        assert await page.evaluate("document.documentElement.outerHTML") == before


async def test_keyboard_policy_enforced_in_real_browser(bench_server, browser_manager) -> None:
    """A click on the div 'button' would submit the form; under the keyboard policy it must never reach the page."""
    origin = get_settings().bench_origin
    run = new_run_id()
    async with browser_manager.isolated_context({origin}) as (_, page, _):
        await page.goto(f"{origin}/sites/ctrl-div-button-registration/broken?run={run}")
        await page.evaluate("window.__clicks = 0; document.addEventListener('click', () => window.__clicks++, true)")
        box = await page.locator("#create").bounding_box()
        assert box
        trace = RunTrace(run_id=run, mode=AgentMode.KEYBOARD, task_id="t", start_url=page.url)
        ex = ActionExecutor(page, KEYBOARD_ONLY_POLICY, trace)
        for bad in ({"kind": "click", "x": box["x"] + 5, "y": box["y"] + 5},
                    {"kind": "drag", "x1": 1, "y1": 1, "x2": 9, "y2": 9},
                    {"kind": "scroll", "dy": 400},
                    {"kind": "press", "key": "F12"}):
            with pytest.raises(PolicyViolation):
                await ex.execute(bad)
        assert await page.evaluate("window.__clicks") == 0
        assert len(trace.denials) == 4 and not trace.actions
        await ex.execute({"kind": "press", "key": "Tab"})
        assert len(trace.actions) == 1
    async with httpx.AsyncClient() as client:
        state = (await client.get(f"{origin}/sites/api/state/{run}")).json()
    assert state["submissions"] == []


async def test_navigation_failure_is_retried_once(bench_server, browser_manager) -> None:
    task = _task("ok-native-registration", "accessible")
    task = task.model_copy(update={"start_url": with_query(task.start_url, fail_first="1")})
    report = await run_differential(task, screenshots="none", axe=False)
    assert report.verdict == "no_barrier"
    assert report.standard.verification and report.standard.verification.verified is True


async def test_persistent_server_failure_is_application_failure(bench_server, browser_manager) -> None:
    task = _task("ok-native-registration", "accessible")
    task = task.model_copy(update={"start_url": with_query(task.start_url, fail_always="1")})
    report = await run_differential(task, screenshots="none", axe=False)
    assert report.verdict == "app_failure"
    assert report.findings == []


async def test_run_deadline_produces_timeout_not_barrier(bench_server, browser_manager) -> None:
    task = _task("form-datepicker-readonly-enrollment", "fixed", max_duration_s=1.0)
    report = await run_differential(task, screenshots="none", axe=False)
    assert report.verdict == "timeout", report.verdict_reason
    assert not any(f.blocking for f in report.findings)


async def test_cancellation(bench_server, browser_manager) -> None:
    token = CancelToken()
    token.cancel()
    report = await run_differential(_task("ok-native-registration", "accessible"), cancel=token, screenshots="none", axe=False)
    assert report.verdict == "cancelled"
    assert report.findings == []


async def test_task_without_completion_condition_is_unverified(bench_server, browser_manager) -> None:
    task = _task("ok-native-registration", "accessible", completion=None)
    report = await run_differential(task, screenshots="none", axe=False)
    assert report.verdict == "unverified"
    assert report.standard.verification and report.standard.verification.verified is None


async def test_screenshots_and_replayable_trace(bench_server, browser_manager, tmp_artifacts) -> None:
    report = await run_differential(_task("ctrl-div-button-registration", "broken"), screenshots="steps",
                                    artifacts_root=tmp_artifacts, axe=False)
    run_dir = tmp_artifacts / report.run_id
    assert report.keyboard.frames and all((run_dir / f.file).is_file() for f in report.keyboard.frames)
    times = [a.t for a in report.keyboard.actions]
    assert times == sorted(times)
    assert all(a.step_index is not None for a in report.keyboard.actions)
    # Every recorded keyboard action is a schema-valid keyboard action.
    assert {a.action["kind"] for a in report.keyboard.actions} <= {"press", "type", "wait"}
