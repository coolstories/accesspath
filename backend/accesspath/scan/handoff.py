"""A person's hand-off at a bot check. The tool never solves or bypasses one.

When the start page is refused by a bot check, the scan pauses and opens a visible Chromium window at that page. The
person clears the check themselves (or gives up). Done when the person says so in the UI, when the page in the window
is no longer a bot check, or after the time limit. The cookies the person's browser now holds are then loaded into
every fresh context of the scan, and the scan runs on in a headed Chromium (off screen): the same browser identity
the person cleared, since a headless one presents another.

Not offered with a remote provider: a check cleared on this machine does not carry to a remote browser.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from accesspath.browser.botwall import bot_challenge

HANDOFF_TIMEOUT_S = 300.0
_done: dict[str, asyncio.Event] = {}


def mark_done(eid: str) -> bool:
    ev = _done.get(eid)
    if ev is None:
        return False
    ev.set()
    return True


def pending(eid: str) -> bool:
    return eid in _done


async def run_handoff(eid: str, url: str, reason: str, emit: Any, timeout_s: float = HANDOFF_TIMEOUT_S) -> bool:
    from playwright.async_api import async_playwright

    from accesspath.browser.session import SCAN_HEADED, SCAN_STORAGE_STATE, current_provider

    if current_provider() != "local":
        await emit("handoff", {"status": "unavailable", "url": url, "reason": reason,
                               "note": "a bot check can be handed to you only with the Local engine"})
        return False
    ev = _done[eid] = asyncio.Event()
    await emit("handoff", {"status": "waiting", "url": url, "reason": reason, "timeout_s": timeout_s,
                           "note": "A browser window opened on this computer. Clear the check there, then press Continue."})
    pw = await async_playwright().start()
    browser = None
    cleared = False
    try:
        browser = await pw.chromium.launch(headless=False, args=["--no-first-run", "--disable-extensions"])
        ctx = await browser.new_context(viewport={"width": 1280, "height": 900}, locale="en-US")
        page = await ctx.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception:
            pass
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline and not ev.is_set():
            if page.is_closed():
                break
            try:
                title = await page.title()
                body = (await page.inner_text("body", timeout=2000))[:6000]
                if not bot_challenge(title, body) and len(body.strip()) > 200:
                    cleared = True
                    await asyncio.sleep(1.5)  # let the site set its cookies
                    break
            except Exception:
                pass
            try:
                await asyncio.wait_for(ev.wait(), 1.5)
            except asyncio.TimeoutError:
                pass
        if ev.is_set():
            cleared = True
        state = await ctx.storage_state() if cleared and not page.is_closed() else None
        if state:
            SCAN_STORAGE_STATE.set(state)
            SCAN_HEADED.set(True)
        await emit("handoff", {"status": "cleared" if state else "gave_up", "url": url,
                               "cookies": len((state or {}).get("cookies") or [])})
        return bool(state)
    finally:
        _done.pop(eid, None)
        if browser is not None:
            try:
                await browser.close()
            except Exception:
                pass
        await pw.stop()


__all__ = ["run_handoff", "mark_done", "pending"]
