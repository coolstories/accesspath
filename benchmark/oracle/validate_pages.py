"""Scripted oracle that validates benchmark pages independently of AccessPath's agents.

For every scenario variant it checks:
1. the page loads without script errors;
2. a scripted mouse user (Playwright locators + real mouse clicks/drags) completes the task,
   confirmed by the benchmark server's submission record;
3. a scenario-specific keyboard probe shows the labelled defect is present in `broken`
   and absent in `fixed` (so ground truth matches page behaviour).

This is a benchmark-authoring check, not part of AccessPath. Run:
  cd backend && PYTHONPATH=. .venv/bin/python ../benchmark/oracle/validate_pages.py [scenario-substring ...]
"""

from __future__ import annotations

import asyncio
import sys
import uuid

import httpx
from playwright.async_api import Page, async_playwright

from accesspath.bench.scenarios import load_ground_truth, load_scenarios
from accesspath.bench.server import BenchServer
from accesspath.config import get_settings
from accesspath.targeting import parse_date

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


async def dismiss_overlays(page: Page) -> None:
    for sel in ("#accept", "#close"):
        loc = page.locator(f".backdrop {sel}")
        if await loc.count() and await loc.is_visible():
            await loc.click()


async def mouse_complete(page: Page, steps) -> None:
    await dismiss_overlays(page)
    for st in steps:
        t, v = st.target, st.value
        if st.action == "fill":
            loc = page.get_by_label(t, exact=True)
            await loc.click()
            await loc.fill(v)
        elif st.action == "select":
            native = page.locator("select").filter(has=page.locator("option")).and_(page.get_by_label(t, exact=True))
            if await native.count():
                await native.select_option(label=v)
            else:
                await page.get_by_role("combobox", name=t).click()
                await page.get_by_role("option", name=v).click()
        elif st.action == "choose":
            box = page.get_by_role("combobox", name=t)
            if await box.count() and await box.evaluate("e => e.tagName") == "INPUT":
                await box.click()
                await box.press_sequentially(v[:6])
                await page.get_by_text(v, exact=True).first.click()
            else:
                await page.get_by_text(v, exact=True).first.click()
        elif st.action == "check":
            await page.get_by_text(t).first.click()
        elif st.action == "set_date":
            d = parse_date(v)
            inp = page.get_by_label(t, exact=True)
            if await inp.get_attribute("type") == "date":
                await inp.fill(v)
                continue
            btn = page.get_by_role("button", name=f"Choose {t.lower()}")
            await (btn.click() if await btn.count() else inp.click())
            target = f"{MONTHS[d.month - 1]} {d.year}"
            for _ in range(24):
                head = await page.locator(".calendar").inner_text()
                if target in head:
                    break
                nxt = page.locator(".calendar [aria-label='Next month'], .calendar .cal-nav:has-text('›')").last
                await nxt.click()
            await page.locator(".calendar").get_by_text(str(d.day), exact=True).first.click()
        elif st.action == "set_range":
            thumb, track = page.locator("#thumb"), page.locator("#track")
            tb, kb = await thumb.bounding_box(), await track.bounding_box()
            await page.mouse.move(tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2)
            await page.mouse.down()
            await page.mouse.move(kb["x"] + kb["width"] + 20, tb["y"] + tb["height"] / 2, steps=15)
            await page.mouse.up()
        elif st.action == "activate":
            for role in ("button", "link", "menuitem"):
                loc = page.get_by_role(role, name=t, exact=True)
                if await loc.count() and await loc.first.is_visible():
                    await loc.first.click()
                    break
            else:
                await page.get_by_text(t, exact=True).first.click()
        await page.wait_for_timeout(150)


async def active(page: Page) -> str:
    return await page.evaluate("(() => { const e = document.activeElement; return e ? (e.id || e.getAttribute('aria-label') || e.tagName) : '' })()")


async def tab(page: Page, n: int = 1, shift: bool = False) -> None:
    for _ in range(n):
        await page.keyboard.press("Shift+Tab" if shift else "Tab")


async def focus_by_tab(page: Page, sel: str, limit: int = 40) -> bool:
    """Reach `sel` from the top of the page with Tab only (keyboard oracle never calls .focus())."""
    for _ in range(limit):
        await page.keyboard.press("Tab")
        if await page.evaluate(f"document.activeElement && document.activeElement.matches({sel!r})"):
            return True
    return False


# Each probe returns True when the labelled defect is present.
async def p_trap_after(page: Page, start: str, culprit: str, prep=None) -> bool:
    assert await focus_by_tab(page, start), f"oracle could not reach {start}"
    if prep:
        await prep(page)
    await tab(page, 8)
    return await page.evaluate(f"!!document.activeElement.closest({culprit!r})")


async def p_not_tabbable(page: Page, sel: str) -> bool:
    return not await focus_by_tab(page, sel, 30)


async def p_slots(page: Page) -> bool:
    assert await focus_by_tab(page, ".slot")
    await page.keyboard.press("Tab"); await page.keyboard.press("Tab"); await page.keyboard.press("Tab")
    await page.keyboard.press("Enter")
    return await page.evaluate("document.querySelectorAll('.slot[aria-pressed=true]').length") == 0


async def p_custom_select(page: Page) -> bool:
    assert await focus_by_tab(page, "#ship")
    for k in ("Enter", " ", "ArrowDown", "Alt+ArrowDown"):
        await page.keyboard.press(k)
    return await page.evaluate("document.getElementById('ship-list').hidden")


async def p_promo(page: Page) -> bool:
    await page.keyboard.press("Escape")
    await tab(page, 6)
    return await page.evaluate("!!document.getElementById('promo-backdrop')")


async def p_wrong_selector(page: Page) -> bool:
    assert await focus_by_tab(page, "#edit")
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(100)
    for _ in range(6):
        if await page.evaluate("document.activeElement.id") == "street":
            return False
        await page.keyboard.press("Tab")
    return True


async def p_focus_lost_cart(page: Page) -> bool:
    assert await focus_by_tab(page, "#cart button")
    await page.keyboard.press("Enter"); await page.wait_for_timeout(100)
    await page.keyboard.press("Enter"); await page.wait_for_timeout(100)
    return await page.evaluate("document.activeElement === document.body")


async def p_popover(page: Page) -> bool:
    assert await focus_by_tab(page, "#filters")
    await page.keyboard.press("Enter")
    await page.keyboard.press("Tab")
    return await page.evaluate("document.activeElement.id") != "open"


async def p_wizard(page: Page) -> bool:
    assert await focus_by_tab(page, "[data-next=s2]")
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(100)
    return await page.evaluate("document.activeElement === document.body")


async def p_posidx(page: Page) -> bool:
    return await page.evaluate("document.querySelectorAll('[tabindex]:not([tabindex=\"-1\"]):not([tabindex=\"0\"])').length") > 0


async def p_offscreen(page: Page) -> bool:
    await tab(page, 5)
    return await page.evaluate("(() => { const r = document.activeElement.getBoundingClientRect(); return r.right <= 0; })()")


async def p_revert(page: Page) -> bool:
    assert await focus_by_tab(page, "#dep")
    await page.keyboard.type("10/03/2026")
    await page.keyboard.press("Tab")
    return await page.evaluate("document.getElementById('dep').value") != "10/03/2026"


async def p_cards(page: Page) -> bool:
    return not await focus_by_tab(page, "input[name=plan]", 25)


async def p_drag(page: Page) -> bool:
    if not await focus_by_tab(page, "#thumb", 25):
        return True
    await page.keyboard.press("End")
    return await page.evaluate("document.getElementById('ver-status').textContent") != "Verified."


async def _type_city(page: Page) -> None:
    await page.keyboard.type("Spr")


PROBES = {
    "trap-autocomplete-city-shipping": lambda p: p_trap_after(p, "#city", "#city", _type_city),
    "trap-map-store-pickup": lambda p: p_trap_after(p, "#zip", "#map"),
    "trap-video-player-orientation": lambda p: p_trap_after(p, "#sname", "#player"),
    "trap-grid-timesheet": lambda p: p_trap_after(p, "#emp", "#grid"),
    "ctrl-link-no-href-newsletter": lambda p: p_not_tabbable(p, "#sub"),
    "ctrl-mousedown-pickup-slots": p_slots,
    "ctrl-custom-select-shipping": p_custom_select,
    "modal-promo-close-span": p_promo,
    "modal-focus-trap-wrong-selector": p_wrong_selector,
    "modal-focus-return-lost-cart": p_focus_lost_cart,
    "focus-popover-closes-on-blur": p_popover,
    "focus-wizard-step-lost": p_wizard,
    "focus-positive-tabindex-donation": p_posidx,
    "focus-offscreen-menu-stops": p_offscreen,
    "form-datepicker-reverts-typed": p_revert,
    "form-hidden-radio-cards": p_cards,
    "form-drag-slider-verify": p_drag,
}


async def main(filters: list[str]) -> int:
    settings = get_settings()
    server = BenchServer(settings.bench_host, settings.bench_port).start()
    scenarios, truth = load_scenarios(), load_ground_truth()
    failures = 0
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            for sid, sc in scenarios.items():
                if filters and not any(f in sid for f in filters):
                    continue
                for variant in sc.variants:
                    run = "oracle-" + uuid.uuid4().hex[:12]
                    msgs: list[str] = []
                    for phase in ("mouse", "probe"):
                        ctx = await browser.new_context(viewport={"width": 1280, "height": 860})
                        page = await ctx.new_page()
                        errors: list[str] = []
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        url = f"{settings.bench_origin}{sc.path(variant)}?run={run}-{phase}"
                        await page.goto(url)
                        if phase == "mouse":
                            try:
                                await mouse_complete(page, sc.steps)
                                await page.wait_for_timeout(300)
                                async with httpx.AsyncClient() as c:
                                    subs = (await c.get(f"{settings.bench_origin}/sites/api/state/{run}-mouse")).json()["submissions"]
                                want = sc.completion.server_state or {}
                                got = subs[-1]["fields"] if subs else {}
                                ok = bool(subs) and all(str(got.get(k)) == str(want[k]) for k in want)
                                if not ok:
                                    msgs.append(f"mouse oracle did not complete: {got}")
                            except Exception as exc:  # noqa: BLE001
                                msgs.append(f"mouse oracle error: {str(exc)[:200]}")
                        elif sid in PROBES:
                            expected = variant == "broken"
                            try:
                                present = await PROBES[sid](page)
                                if present != expected:
                                    msgs.append(f"defect probe: present={present}, expected {expected}")
                            except Exception as exc:  # noqa: BLE001
                                msgs.append(f"probe error: {str(exc)[:200]}")
                        if errors:
                            msgs.append(f"page errors: {errors[:2]}")
                        await ctx.close()
                    status = "OK  " if not msgs else "FAIL"
                    failures += bool(msgs)
                    print(f"{status} {truth[sid].split:7s} {sid:38s} {variant:10s} {'; '.join(msgs)}")
            await browser.close()
    finally:
        server.stop()
    print(f"\n{failures} failing case(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
