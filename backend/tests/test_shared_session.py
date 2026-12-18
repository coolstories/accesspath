"""A remote provider that cannot create contexts over CDP (Notte) shares a session's one context between runs, one run
at a time (browser/session.py, _Leased): nothing a run leaves reaches the next one, each run's guard and scripts are
its own, and the session is started once instead of once per run.

The provider is stood in for by a Chromium with remote debugging whose new_context is refused, as Notte refuses it."""

from __future__ import annotations

import os

import pytest

from accesspath.browser import session as S
from accesspath.config import Settings, get_settings, set_settings

pytestmark = pytest.mark.browser


@pytest.fixture
async def no_context_provider(monkeypatch):
    from playwright.async_api import Browser, async_playwright

    port = int(os.environ.get("ACCESSPATH_TEST_CDP_PORT2", "9399"))
    async with async_playwright() as pw:
        host = await pw.chromium.launch(args=[f"--remote-debugging-port={port}"])
        monkeypatch.setenv("ACCESSPATH_CDP_URL", f"http://127.0.0.1:{port}")

        async def refuse(self, **kw):
            raise RuntimeError("Target.createBrowserContext: not allowed")

        monkeypatch.setattr(Browser, "new_context", refuse)
        old = get_settings()
        set_settings(Settings(browser_provider="cdp", live=True))
        try:
            yield
        finally:
            set_settings(old)
            await S.close_remote_sessions()
            await host.close()


LEAVE = """() => {
  localStorage.setItem('k', 'run1'); sessionStorage.setItem('s', 'run1');
  document.cookie = 'c=run1; path=/; max-age=3600';
  return new Promise((ok) => { const r = indexedDB.open('leftover', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('x'); r.onsuccess = () => { r.result.close(); ok(true); }; });
}"""
LOOK = """async () => ({ ls: localStorage.getItem('k'), ss: sessionStorage.getItem('s'), cookie: document.cookie,
  idb: (await indexedDB.databases()).map((d) => d.name), overlay: window.__overlay || null,
  probe: typeof window.__apListenerProbe })"""


async def test_runs_share_one_session_and_nothing_crosses_from_one_run_to_the_next(bench_server, no_context_provider):
    origin = get_settings().bench_origin
    url = f"{origin}/sites/t7-live/search-field"
    mgr = S.BrowserManager()
    await S.close_remote_sessions()
    pool = S.remote_pool()
    base_started, base_reused = pool.started, pool.reused
    try:
        async with mgr.isolated_context({origin}, "/sites/", init_scripts=["window.__overlay = 'run1'"]) as (_c, page, log1):
            await page.goto(url)
            first = await page.evaluate(LOOK)
            assert first["overlay"] == "run1"
            assert await page.evaluate(LEAVE)
            # The guard is this run's: a request to a private address is refused and logged here.
            await page.evaluate("fetch('http://10.1.2.3/x').catch(() => 0)")
            await page.wait_for_timeout(300)
            assert any("10.1.2.3" in b for b in log1.blocked)
        assert pool.started == base_started + 1 and len(pool.idle) == 1 and pool.idle[0].shared
        e = pool.idle[0]
        assert e.guard is None and e.on_page is None  # no run holds it: nothing is let through

        async with mgr.isolated_context({origin}, "/sites/") as (ctx, page, log2):
            assert len(ctx.pages) == 1  # the earlier run's page is gone
            await page.goto(url)
            seen = await page.evaluate(LOOK)
            assert seen == {"ls": None, "ss": None, "cookie": "", "idb": [], "overlay": None,
                            "probe": first["probe"]}, seen
            assert log2.blocked == [] and log1.blocked  # each run keeps its own log
        assert pool.started == base_started + 1 and pool.reused == base_reused + 1

        # Each run's own scope: a page outside this run's part of the site is refused, though the run before
        # (same session) loaded it.
        async with mgr.isolated_context({origin}, "/sites/t6-shown/") as (_c, page, log3):
            try:
                await page.goto(url)
            except Exception:
                pass
        assert any("outside the tested part" in b for b in log3.blocked), log3.blocked
        assert pool.started == base_started + 1 and pool.reused == base_reused + 2
        assert mgr._browser is None  # every run used the remote browser
    finally:
        await mgr.close()


async def test_a_session_whose_wipe_fails_is_never_lent_again(bench_server, no_context_provider, monkeypatch):
    origin = get_settings().bench_origin
    mgr = S.BrowserManager()
    try:
        async with mgr.isolated_context({origin}, "/sites/") as (_c, page, _log):
            await page.goto(f"{origin}/sites/t7-live/search-field")
        pool = S.remote_pool()
        first = pool.idle[0]
        started = pool.started
        real = S._open_shared

        async def broken(e, context):
            if e is first:
                raise RuntimeError("Storage.clearDataForOrigin failed")
            return await real(e, context)

        monkeypatch.setattr(S, "_open_shared", broken)
        async with mgr.isolated_context({origin}, "/sites/") as (_c, page, _log):
            await page.goto(f"{origin}/sites/t7-live/search-field")
            assert await page.evaluate("localStorage.length") == 0
        assert pool.started == started + 1  # a new session, not the one that could not be wiped
        assert first not in pool.idle
    finally:
        await mgr.close()
