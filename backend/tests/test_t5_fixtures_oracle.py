"""Oracle for the Phase 5 regression fixtures (benchmark/sites/t5-fixtures/), independent of AccessPath's agents.

Hand-written Playwright scripts prove each fixture's label: the pointer completes every fixture with the expected
fields; Tab / arrows / Space / Enter / typing alone complete every passable fixture; on every blocked fixture the
required control is never a Tab stop and a keyboard run records nothing. The sticky fixture also proves that its
obstruction is real (the field is covered by the header after the pointer's scroll).
"""

from __future__ import annotations

import httpx
import pytest
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings

pytestmark = pytest.mark.browser
BASE = "/sites/t5-fixtures/"

FOCUS_JS = """() => { const e = document.activeElement; if (!e || e === document.body) return null;
  return {tag: e.tagName.toLowerCase(), id: e.id, cls: typeof e.className === 'string' ? e.className : '',
          text: (e.textContent || '').trim().slice(0, 40), role: e.getAttribute('role') || '', value: e.value || ''}; }"""


async def focused(page: Page) -> dict | None:
    return await page.evaluate(FOCUS_JS)


async def tab_sequence(page: Page, limit: int = 30) -> list[dict]:
    seq: list[dict] = []
    for _ in range(limit):
        await page.keyboard.press("Tab")
        c = await focused(page)
        if c is None or (seq and c == seq[0]):
            break
        seq.append(c)
    return seq


async def tab_to(page: Page, pred, limit: int = 30) -> None:
    for _ in range(limit):
        await page.keyboard.press("Tab")
        c = await focused(page)
        if c and pred(c):
            return
    raise AssertionError("not reachable with Tab")


def submissions(run: str) -> list[dict]:
    return httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run}").json()["submissions"]


async def run_on(browser_manager, name: str, run: str, script) -> list[dict]:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}{name}?run={run}")
        await script(page)
        await page.wait_for_timeout(300)
    return [s["fields"] for s in submissions(run)]


# ---------------------------------------------------------------- pointer: every fixture, expected fields

async def p_radio_cards(p):
    await p.fill("#name", "A Test"); await p.click("text=Express"); await p.click("button[type=submit]")

async def p_radio_svg(p):
    await p.click("label[for=sz-m]"); await p.click("button[type=submit]")

async def p_aria_radios(p):
    await p.fill("#ref", "R-1"); await p.click("#cont")
    await p.click("text=Post to me"); await p.click("button[type=submit]")

async def p_div_cards(p):
    await p.click(".plan[data-v=Plus]"); await p.click("button[type=submit]")

async def p_pins(p):
    await p.click(".pin[data-v='Old Mill']"); await p.click("button[type=submit]")

async def p_sticky(p):
    await p.click("#street"); await p.keyboard.type("1 Test Row")
    await p.click("#town"); await p.keyboard.type("Testford"); await p.click("button[type=submit]")

async def p_accordion(p):
    await p.click("text=1. General health"); await p.fill("#gp", "Hill Surgery"); await p.click("button[type=submit]")

async def p_drag(p):
    await p.fill("#job", "J-1")
    k = await p.locator("#knob").bounding_box(); t = await p.locator("#track").bounding_box()
    await p.mouse.move(k["x"] + 15, k["y"] + 15); await p.mouse.down()
    await p.mouse.move(t["x"] + t["width"] - 5, k["y"] + 15, steps=12); await p.mouse.up()
    await p.click("button[type=submit]")

async def p_showtimes(p):
    await p.click("#next"); await p.click("button.t:has-text('20:00')"); await p.fill("#email", "a@example.test")
    await p.click("button[type=submit]")

async def p_consent(p):
    await p.fill("#ph", "Hill Pharmacy"); await p.click("label[for=ok]"); await p.click("button[type=submit]")

async def p_grid(p):
    await p.click(".cell[data-v='Tue 10:30']"); await p.click("button[type=submit]")


POINTER = {
    "radio-cards": (p_radio_cards, {"name": "A Test", "speed": "Express"}),
    "radio-svg": (p_radio_svg, {"size": "Medium"}),
    "aria-radios": (p_aria_radios, {"ref": "R-1", "how": "Post"}),
    "div-cards": (p_div_cards, {"plan": "Plus"}),
    "pins-select": (p_pins, {"station": "Old Mill"}),
    "pins-partial": (p_pins, {"station": "Old Mill"}),
    "sticky": (p_sticky, {"town": "Testford", "street": "1 Test Row"}),
    "accordion": (p_accordion, {"gp": "Hill Surgery", "meds": ""}),
    "drag-decision": (p_drag, {"job": "J-1", "decision": "Approve for print"}),
    "showtimes": (p_showtimes, {"day": "Tuesday 8 June", "time": "20:00", "email": "a@example.test"}),
    "consent": (p_consent, {"pharmacy": "Hill Pharmacy", "consent": "yes"}),
    "day-grid": (p_grid, {"slot": "Tue 10:30"}),
}


@pytest.mark.parametrize("name", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, name) -> None:
    script, want = POINTER[name]
    assert await run_on(browser_manager, name, f"t5-ptr-{name}", script) == [want]


# ---------------------------------------------------------------- keyboard: passable fixtures

async def k_radio_cards(p):
    await tab_to(p, lambda c: c["id"] == "name"); await p.keyboard.type("A Test")
    await p.keyboard.press("Tab"); await p.keyboard.press("ArrowRight")   # into the group, then the next option
    await tab_to(p, lambda c: c["tag"] == "button"); await p.keyboard.press("Enter")

async def k_radio_svg(p):
    await tab_to(p, lambda c: c["id"] == "sz-s"); await p.keyboard.press("ArrowRight")
    await tab_to(p, lambda c: c["tag"] == "button"); await p.keyboard.press("Enter")

async def k_aria_radios(p):
    await tab_to(p, lambda c: c["id"] == "ref"); await p.keyboard.type("R-1")
    await tab_to(p, lambda c: c["id"] == "cont"); await p.keyboard.press("Enter")
    assert (await focused(p))["id"] == "how-h"   # focus moved to the heading, as the page intends
    await tab_to(p, lambda c: c["role"] == "radio"); await p.keyboard.press("ArrowDown")
    await tab_to(p, lambda c: c["tag"] == "button"); await p.keyboard.press("Enter")

async def k_pins_select(p):
    await tab_to(p, lambda c: c["id"] == "st"); await p.keyboard.type("Old")
    await tab_to(p, lambda c: c["tag"] == "button"); await p.keyboard.press("Enter")

async def k_sticky(p):
    await tab_to(p, lambda c: c["id"] == "town"); await p.keyboard.type("Testford")
    await tab_to(p, lambda c: c["id"] == "street"); await p.keyboard.type("1 Test Row")
    await tab_to(p, lambda c: c["tag"] == "button" and "Save" in c["text"]); await p.keyboard.press("Enter")

async def k_accordion(p):
    await tab_to(p, lambda c: c["text"].startswith("1. General")); await p.keyboard.press("Enter")
    await tab_to(p, lambda c: c["id"] == "gp"); await p.keyboard.type("Hill Surgery")
    await tab_to(p, lambda c: c["text"].startswith("Send")); await p.keyboard.press("Enter")

async def k_consent(p):
    await tab_to(p, lambda c: c["id"] == "ph"); await p.keyboard.type("Hill Pharmacy")
    await tab_to(p, lambda c: c["id"] == "ok"); await p.keyboard.press("Space")
    await tab_to(p, lambda c: c["tag"] == "button"); await p.keyboard.press("Enter")


KEYBOARD = {
    "radio-cards": (k_radio_cards, {"name": "A Test", "speed": "Express"}),
    "radio-svg": (k_radio_svg, {"size": "Medium"}),
    "aria-radios": (k_aria_radios, {"ref": "R-1", "how": "Post"}),
    "pins-select": (k_pins_select, {"station": "Old Mill"}),
    "sticky": (k_sticky, {"town": "Testford", "street": "1 Test Row"}),
    "accordion": (k_accordion, {"gp": "Hill Surgery", "meds": ""}),
    "consent": (k_consent, {"pharmacy": "Hill Pharmacy", "consent": "yes"}),
}


@pytest.mark.parametrize("name", sorted(KEYBOARD))
async def test_keyboard_completes_passable(bench_server, browser_manager, name) -> None:
    script, want = KEYBOARD[name]
    assert await run_on(browser_manager, name, f"t5-kb-{name}", script) == [want]


# ---------------------------------------------------------------- blocked: the needed control is never a Tab stop

BLOCKED = {
    "div-cards": lambda c: "plan" in c["cls"],
    "pins-partial": lambda c: c["tag"] == "circle",
    "drag-decision": lambda c: c["id"] in {"knob", "track"},
    "showtimes": lambda c: c["id"] in {"next", "prev"},
    "day-grid": lambda c: "cell" in c["cls"],
}


@pytest.mark.parametrize("name", sorted(BLOCKED))
async def test_blocked_control_is_never_a_tab_stop(bench_server, browser_manager, name) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}{name}?run=t5-blk-{name}")
        seq = await tab_sequence(page)
        assert seq and not any(BLOCKED[name](c) for c in seq)
        # Activating whatever IS reachable and submitting records nothing for the blocked outcome.
        await tab_to(page, lambda c: c["tag"] == "button" and c["text"][:4] in {"Subs", "Rese", "Send", "Book"})
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(200)
    assert submissions(f"t5-blk-{name}") == []


async def test_partial_select_does_not_offer_the_pinned_only_stations(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}pins-partial")
        opts = await page.eval_on_selector_all("#st option", "os => os.map(o => o.text)")
        assert "Old Mill" not in opts and "North Gate" in opts


async def test_showtimes_today_is_keyboard_operable_but_other_days_are_not(bench_server, browser_manager) -> None:
    async def today(p):
        await tab_to(p, lambda c: c["text"] == "19:30"); await p.keyboard.press("Enter")
        await tab_to(p, lambda c: c["id"] == "email"); await p.keyboard.type("a@example.test")
        await tab_to(p, lambda c: c["tag"] == "button" and c["text"].startswith("Book")); await p.keyboard.press("Enter")
    assert await run_on(browser_manager, "showtimes", "t5-kb-today", today) == [
        {"day": "Monday 7 June", "time": "19:30", "email": "a@example.test"}]


async def test_sticky_header_covers_town_after_the_pointer_scroll(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}sticky")
        # Scroll the way a wheel would to put Street a third of the way down the viewport.
        top = await page.evaluate("() => document.getElementById('street').getBoundingClientRect().top")
        vh = await page.evaluate("() => window.innerHeight")
        await page.mouse.wheel(0, top - vh / 3)
        await page.wait_for_timeout(200)
        hit = await page.evaluate("""() => { const r = document.getElementById('town').getBoundingClientRect();
          const x = r.left + r.width / 2, y = r.top + r.height / 2; const e = document.elementFromPoint(x, y);
          return {y, inview: y > 0 && y < innerHeight, top: e ? e.closest('header') !== null : false}; }""")
    assert hit["inview"] and hit["top"], hit


async def test_twin_reserve_row_a_is_keyboard_operable_and_row_b_is_not(bench_server, browser_manager) -> None:
    async def ptr_b(p):
        await p.click("div.res"); await p.click("button[type=submit]")
    assert await run_on(browser_manager, "twin-reserve", "t5-ptr-twin", ptr_b) == [{"plot": "B"}]

    async def kb_a(p):
        await tab_to(p, lambda c: c["tag"] == "button" and c["text"] == "Reserve"); await p.keyboard.press("Enter")
        await tab_to(p, lambda c: c["tag"] == "button" and c["text"].startswith("Confirm")); await p.keyboard.press("Enter")
    assert await run_on(browser_manager, "twin-reserve", "t5-kb-twin", kb_a) == [{"plot": "A"}]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}twin-reserve")
        assert not any(c["tag"] == "div" for c in await tab_sequence(page))


async def test_hold_drag_needs_a_held_pointer_and_has_no_keyboard_route(bench_server, browser_manager) -> None:
    async def slow(p):
        v = await p.locator(".venue").first.bounding_box(); b = await p.locator("#box").bounding_box()
        await p.mouse.move(v["x"] + 5, v["y"] + 5); await p.mouse.down(); await p.wait_for_timeout(400)
        await p.mouse.move(b["x"] + 20, b["y"] + 20, steps=8); await p.mouse.up(); await p.click("button[type=submit]")
    assert await run_on(browser_manager, "hold-drag", "t5-ptr-hold", slow) == [{"venue": "Riverside Hall"}]

    async def quick(p):
        v = await p.locator(".venue").first.bounding_box(); b = await p.locator("#box").bounding_box()
        await p.mouse.move(v["x"] + 5, v["y"] + 5); await p.mouse.down()
        await p.mouse.move(b["x"] + 20, b["y"] + 20, steps=8); await p.mouse.up(); await p.click("button[type=submit]")
    assert await run_on(browser_manager, "hold-drag", "t5-ptr-quick", quick) == []
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}hold-drag")
        assert [c["tag"] for c in await tab_sequence(page)] == ["button"]


async def test_refocus_lookup_pulls_focus_back_and_its_suggestions_are_click_only(bench_server, browser_manager) -> None:
    async def ptr(p):
        await p.fill("#pc", "FB1 2A"); await p.click("text=240 litre"); await p.click("text=FB1 2AB"); await p.click("button[type=submit]")
    assert await run_on(browser_manager, "refocus-lookup", "t5-ptr-refocus", ptr) == [{"postcode": "FB1 2AB", "size": "240 litre"}]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}refocus-lookup")
        await page.focus("#pc"); await page.keyboard.type("FB1 2A")
        for _ in range(3):
            await page.keyboard.press("Tab"); await page.wait_for_timeout(50)
            assert await page.evaluate("document.activeElement.id") == "pc"


async def test_snap_slider_moves_only_by_pointer_on_its_track(bench_server, browser_manager) -> None:
    async def ptr(p):
        b = await p.locator("#track").bounding_box()
        await p.mouse.click(b["x"] + b["width"] - 1, b["y"] + b["height"] / 2); await p.click("button[type=submit]")
    assert await run_on(browser_manager, "snap-slider", "t5-ptr-snap", ptr) == [{"amount": "50"}]

    async def kb(p):
        await p.focus("#thumb")
        for _ in range(12):
            await p.keyboard.press("ArrowRight")
        await p.focus("button[type=submit]"); await p.keyboard.press("Enter")
    assert await run_on(browser_manager, "snap-slider", "t5-kb-snap", kb) == []


@pytest.mark.parametrize("name,click,expected,focus_sel", [
    ("dead-listbox", "text=Tuesday", {"days": "Tuesday"}, "#days"),
    ("dead-grid", "#c9", {"date": "9 March"}, "#c1"),
    ("dead-combo", "text=Mill Quay", {"station": "Mill Quay"}, "#flt"),
])
async def test_dead_key_composites_work_by_pointer_and_ignore_every_key(bench_server, browser_manager, name, click, expected, focus_sel) -> None:
    async def ptr(p):
        await p.click(click); await p.click("button[type=submit]")
    assert await run_on(browser_manager, name, f"t5-ptr-{name}", ptr) == [expected]

    async def kb(p):
        await p.focus(focus_sel)
        for k in ("ArrowDown", "ArrowRight", "ArrowDown", "Space", "Enter", "ArrowRight", "Enter"):
            await p.keyboard.press(k)
        await p.focus("button[type=submit]"); await p.keyboard.press("Enter")
    assert await run_on(browser_manager, name, f"t5-kb-{name}", kb) == []
