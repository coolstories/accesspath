"""Phase 6 repair transforms, on the fixtures in benchmark/sites/t6-repair-fixtures/ (test-only, no split).

Each fixture stands for one repair failure class of the Phase 6 root-cause matrix (scratchpad matrix_repairs.md),
written from the class, not copied from a benchmark page. For every fixture, hand-written Playwright scripts (no
AccessPath agent) prove:
  * the label: the pointer completes it with the expected fields, and the keyboard alone cannot (the barrier is real);
  * the repair: with the catalog transform's overlay, the keyboard alone completes it with the SAME fields;
  * no pointer regression: with the overlay, the pointer still completes it with the same fields.
"""

from __future__ import annotations

import httpx
import pytest
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.repair.transforms import CATALOG, overlay_script, validate_spec

pytestmark = pytest.mark.browser
BASE = "/sites/t6-repair-fixtures/"

FOCUS_JS = """() => { let e = document.activeElement; if (!e || e === document.body) return null;
  return {tag: e.tagName.toLowerCase(), id: e.id, cls: typeof e.className === 'string' ? e.className : '',
          text: (e.textContent || '').trim().slice(0, 40), role: e.getAttribute('role') || '', value: e.value || '',
          label: e.getAttribute('aria-label') || '', valuetext: e.getAttribute('aria-valuetext') || '',
          ad: e.getAttribute('aria-activedescendant') || ''}; }"""


async def focused(page: Page) -> dict | None:
    return await page.evaluate(FOCUS_JS)


async def tab_to(page: Page, pred, limit: int = 30, back: bool = False) -> dict:
    for _ in range(limit):
        await page.keyboard.press("Shift+Tab" if back else "Tab")
        c = await focused(page)
        if c and pred(c):
            return c
    raise AssertionError("not reachable with Tab")


async def press(page: Page, *keys: str) -> None:
    for k in keys:
        await page.keyboard.press(k)
        await page.wait_for_timeout(60)


def submissions(run: str) -> list[dict]:
    return httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run}").json()["submissions"]


_n = 0


async def run_on(browser_manager, name: str, script, specs: list[dict] | None = None) -> list[dict]:
    global _n
    _n += 1
    run = f"t6-{name}-{_n}"
    inits = [overlay_script(specs)] if specs else None
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", init_scripts=inits) as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}{name}?run={run}")
        await page.wait_for_timeout(400)
        try:
            await script(page)
        except AssertionError:
            pass  # a keyboard script that cannot reach a control simply records nothing
        await page.wait_for_timeout(400)
    return [s["fields"] for s in submissions(run)]


def is_id(i):
    return lambda c: c["id"] == i


def text_is(t):
    return lambda c: c["text"] == t or c["label"] == t


# ================================================================= fixtures: expected fields, pointer, keyboard, repair

async def p_suggest(p):
    await p.click("#city"); await p.keyboard.type("Fern"); await p.click("#sugg div:has-text('Fern Hollow')")
    await p.fill("#notes", "Side gate"); await p.click("button[type=submit]")


async def k_suggest(p):
    await tab_to(p, is_id("city")); await p.keyboard.type("Fern")
    await press(p, "ArrowDown", "ArrowDown", "Enter")
    await tab_to(p, is_id("notes")); await p.keyboard.type("Side gate")
    await tab_to(p, lambda c: c["text"] == "Save route"); await press(p, "Enter")


async def k_suggest_bare(p):  # without a repair: Tab cannot leave the field while the list is open
    await tab_to(p, is_id("city")); await p.keyboard.type("Fern")
    await tab_to(p, lambda c: c["tag"] == "div" and "Fern" in c["text"], limit=8)
    await press(p, "Enter"); await tab_to(p, is_id("notes"), limit=4); await p.keyboard.type("Side gate")
    await tab_to(p, lambda c: c["text"] == "Save route", limit=4); await press(p, "Enter")


async def p_postcode(p):
    await p.click("#pc"); await p.keyboard.type("FB1"); await p.click("#addr li:has-text('3 Kiln Row')")
    await p.fill("#contact", "R Test"); await p.click("button[type=submit]")


async def k_postcode(p):
    await tab_to(p, is_id("pc")); await p.keyboard.type("FB1")
    await tab_to(p, lambda c: c["text"] == "3 Kiln Row", limit=6); await press(p, "Enter")
    await tab_to(p, is_id("contact")); await p.keyboard.type("R Test")
    await tab_to(p, lambda c: c["text"] == "Register pickup"); await press(p, "Enter")


async def p_virtual(p):
    await p.click("#list .row[data-ref='P-5021']"); await p.fill("#why", "Not delivered"); await p.click("button[type=submit]")


async def k_virtual(p):
    await tab_to(p, lambda c: c["cls"].startswith("row"))
    for _ in range(3):
        await press(p, "ArrowDown")
    c = await focused(p)
    assert c and c["text"].startswith("P-5021"), c
    await press(p, "Space")
    await tab_to(p, is_id("why")); await p.keyboard.type("Not delivered")
    await tab_to(p, lambda c: c["text"] == "Send report"); await press(p, "Enter")


async def k_virtual_far(p):  # a row past the first screen: the list scrolls and re-renders under the keyboard
    await tab_to(p, lambda c: c["cls"].startswith("row"))
    for _ in range(9):
        await press(p, "ArrowDown")
    c = await focused(p)
    assert c and c["text"].startswith("P-5063"), c
    await press(p, "Space")
    await tab_to(p, is_id("why")); await p.keyboard.type("Not delivered")
    await tab_to(p, lambda c: c["text"] == "Send report"); await press(p, "Enter")


async def p_virtual_far(p):
    await p.evaluate("document.getElementById('list').scrollTop = 200"); await p.wait_for_timeout(100)
    await p.click("#list .row[data-ref='P-5063']"); await p.fill("#why", "Not delivered"); await p.click("button[type=submit]")


async def p_tier(p):
    await p.click("[data-v=Family]"); await p.fill("#mname", "M Test"); await p.click("button[type=submit]")


async def k_tier(p):
    await tab_to(p, lambda c: c["role"] == "radio")
    await press(p, "ArrowRight")
    await tab_to(p, is_id("mname")); await p.keyboard.type("M Test")
    await tab_to(p, lambda c: c["text"] == "Join"); await press(p, "Enter")


async def p_plans(p):
    await p.click(".card[data-plan=Plus]"); await p.click("button[type=submit]")


async def k_plans(p):
    await tab_to(p, lambda c: "card" in c["cls"])
    await press(p, "ArrowRight")
    c = await focused(p)
    assert c and c["text"].startswith("Plus"), c  # focus stays on the re-rendered card
    await tab_to(p, lambda c: c["text"] == "Continue"); await press(p, "Enter")


async def p_nights(p):
    a = await p.locator(".night:has-text('Tue 5')").bounding_box(); b = await p.locator(".night:has-text('Thu 7')").bounding_box()
    await p.mouse.move(a["x"] + a["width"] / 2, a["y"] + a["height"] / 2); await p.mouse.down()
    await p.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=6); await p.mouse.up()
    await p.click("button[type=submit]")


async def k_nights(p):
    await tab_to(p, text_is("Tue 5")); await press(p, "Space")
    await tab_to(p, text_is("Thu 7")); await press(p, "Space")
    await tab_to(p, lambda c: c["text"] == "Reserve cabin"); await press(p, "Enter")


async def p_hours(p):
    a = await p.locator(".h[data-h='11:00']").bounding_box(); b = await p.locator(".h[data-h='13:00']").bounding_box()
    await p.mouse.move(a["x"] + 10, a["y"] + 10); await p.mouse.down()
    await p.mouse.move(b["x"] + 10, b["y"] + 10, steps=6); await p.mouse.up()
    await p.click("button[type=submit]")


async def k_hours(p):
    await tab_to(p, text_is("11:00")); await press(p, "Enter")
    await tab_to(p, text_is("13:00")); await press(p, "Enter")
    await tab_to(p, lambda c: c["text"] == "Request room"); await press(p, "Enter")


async def p_reorder(p):
    a = await p.locator("#prio li[data-k=Support]").bounding_box(); b = await p.locator("#prio li[data-k=Cost]").bounding_box()
    await p.mouse.move(a["x"] + 20, a["y"] + 10); await p.mouse.down()
    await p.mouse.move(b["x"] + 20, b["y"] + 10, steps=6); await p.mouse.up()
    await p.click("button[type=submit]")


async def k_reorder(p):
    await tab_to(p, text_is("Support")); await press(p, "Space")
    await tab_to(p, text_is("Cost"), back=True); await press(p, "Space")
    await tab_to(p, lambda c: c["text"] == "Save ranking"); await press(p, "Enter")


async def p_timeline(p):
    b = await p.locator("#tl").bounding_box()
    await p.mouse.click(b["x"] + b["width"] * (3.5 / 6), b["y"] + b["height"] / 2)
    await p.click("button[type=submit]")


async def k_timeline(p):
    c = await tab_to(p, is_id("tl"))
    for _ in range(12):
        c = await focused(p)
        if "Slot: 14:00" in c["valuetext"]:
            break
        await press(p, "ArrowRight")
    assert "Slot: 14:00" in (await focused(p))["valuetext"]
    await tab_to(p, lambda c: c["text"] == "Confirm slot"); await press(p, "Enter")


async def p_knob(p):
    k = await p.locator("#knob").bounding_box(); r = await p.locator("#rail").bounding_box()
    await p.mouse.move(k["x"] + k["width"] / 2, k["y"] + k["height"] / 2); await p.mouse.down()
    await p.mouse.move(r["x"] + r["width"] * 0.5, k["y"] + k["height"] / 2, steps=8); await p.mouse.up()
    await p.click("button[type=submit]")


async def k_knob(p):
    await tab_to(p, is_id("knob"))
    for _ in range(12):
        if "Tip: 10%" in (await focused(p))["valuetext"]:
            break
        await press(p, "ArrowRight")
    c = await focused(p)
    assert "Tip: 10%" in c["valuetext"], c
    await tab_to(p, lambda c: c["text"] == "Pay"); await press(p, "Enter")


async def p_zones(p):
    b = await p.locator("#map").bounding_box()
    await p.mouse.click(b["x"] + 300, b["y"] + 180); await p.click("button[type=submit]")


async def k_zones(p):
    await tab_to(p, is_id("map"))
    for _ in range(40):  # steer by what the page says after each move/click, as a keyboard user reading it would
        await press(p, "Enter")
        if "Woodland" in (await focused(p))["valuetext"]:
            break
        await press(p, "ArrowRight", "ArrowDown")
    assert "Woodland" in (await focused(p))["valuetext"]
    await tab_to(p, lambda c: c["text"] == "Book area"); await press(p, "Enter")


async def p_floor(p):
    b = await p.locator("#floor").bounding_box()
    await p.mouse.click(b["x"] + 180, b["y"] + 80); await p.click("button[type=submit]")


async def k_floor(p):
    await tab_to(p, is_id("floor"))
    await press(p, "Enter")
    assert "Desk 2" in (await focused(p))["valuetext"]
    await tab_to(p, lambda c: c["text"] == "Reserve desk"); await press(p, "Enter")


async def p_sign(p):
    await p.fill("#tname", "T Test"); b = await p.locator("#pad").bounding_box()
    await p.mouse.move(b["x"] + 30, b["y"] + 60); await p.mouse.down()
    await p.mouse.move(b["x"] + 250, b["y"] + 40, steps=12); await p.mouse.up(); await p.click("button[type=submit]")


async def k_sign(p):
    await tab_to(p, is_id("tname")); await p.keyboard.type("T Test")
    await tab_to(p, is_id("pad")); await press(p, "Enter")
    await tab_to(p, lambda c: c["text"] == "Accept terms"); await press(p, "Enter")


async def p_tick(p):
    await p.fill("#reading", "04512"); b = await p.locator("#area").bounding_box()
    await p.mouse.move(b["x"] + 20, b["y"] + 40); await p.mouse.down()
    await p.mouse.move(b["x"] + 200, b["y"] + 50, steps=12); await p.mouse.up(); await p.click("button[type=submit]")


async def k_tick(p):
    await tab_to(p, is_id("reading")); await p.keyboard.type("04512")
    await tab_to(p, is_id("area")); await press(p, "Space")
    await tab_to(p, lambda c: c["text"] == "Send reading"); await press(p, "Enter")


async def p_refund(p):
    await p.fill("#order", "OR-77"); await p.click("#agree-l"); await p.click("#go")


async def k_refund(p):
    await tab_to(p, is_id("order")); await p.keyboard.type("OR-77")
    await tab_to(p, is_id("agree")); await press(p, "Space")
    await tab_to(p, lambda c: c["text"] == "Request refund", limit=4); await press(p, "Enter")


async def p_frame(p):
    await p.click(".opt:has-text('A3')"); await p.click("button[type=submit]")


async def k_frame(p):
    await tab_to(p, lambda c: c["tag"] == "input" and c["value"] == "A4"); await press(p, "ArrowRight")
    await tab_to(p, lambda c: c["text"] == "Add to basket"); await press(p, "Enter")


async def p_menu(p):
    await p.click("#day-btn"); await p.click("#day-menu a:has-text('Wednesday')"); await p.click("button[type=submit]")


async def k_menu(p):
    await tab_to(p, is_id("day-btn")); await press(p, "Enter")
    await tab_to(p, lambda c: c["text"] == "Wednesday", limit=5); await press(p, "Enter")
    await tab_to(p, lambda c: c["text"] == "Save day"); await press(p, "Enter")


async def p_hover(p):
    await p.hover(".tp"); await p.click("#times li:has-text('12:00')"); await p.click("button[type=submit]")


async def k_hover(p):
    await tab_to(p, is_id("tbtn"))
    await tab_to(p, lambda c: c["text"] == "12:00", limit=4); await press(p, "Enter")
    await tab_to(p, lambda c: c["text"] == "Book tour"); await press(p, "Enter")


async def p_dob(p):
    await p.click("#day-btn"); await p.click("#day-list li:text-is('14')")
    await p.click("#month-btn"); await p.click("#month-list li:text-is('March')")
    await p.fill("#card", "LC-9"); await p.click("button[type=submit]")


async def k_dob(p):
    await tab_to(p, is_id("day-btn")); await press(p, "Enter")
    await tab_to(p, lambda c: c["text"] == "14", limit=20); await press(p, "Enter")
    await tab_to(p, is_id("month-btn")); await press(p, "Enter")
    await tab_to(p, lambda c: c["text"] == "March", limit=8); await press(p, "Enter")
    await tab_to(p, is_id("card")); await p.keyboard.type("LC-9")
    await tab_to(p, lambda c: c["text"] == "Renew card"); await press(p, "Enter")


async def p_alarm(p):
    await p.click("#w-hour li[data-v='07']"); await p.click("#w-min li[data-v='30']"); await p.click("button[type=submit]")


async def k_alarm(p):
    await tab_to(p, lambda c: c["tag"] == "li"); await press(p, "ArrowDown", "ArrowDown")
    await tab_to(p, lambda c: c["tag"] == "li" and c["text"] in {"00", "15", "30", "45"}); await press(p, "ArrowDown", "ArrowDown")
    await tab_to(p, lambda c: c["text"] == "Save alarm"); await press(p, "Enter")


async def p_slot(p):
    await p.click("#slot"); await p.click("#slots div:has-text('15:30')")
    await p.fill("#who", "R Test"); await p.click("button[type=submit]")


async def k_slot(p):  # a read-only field whose list only a pointer press opens: Enter opens it (repaired)
    await tab_to(p, is_id("slot")); await press(p, "Enter", "ArrowDown", "ArrowDown", "ArrowDown", "Enter")
    await tab_to(p, is_id("who")); await p.keyboard.type("R Test")
    await tab_to(p, lambda c: c["text"] == "Book fitting"); await press(p, "Enter")


async def p_size(p):
    await p.click("#size"); await p.click("#sizes li:has-text('Medium')"); await p.click("#buy")


async def k_size(p):  # a focusable trigger opened on pointerdown only: ArrowDown opens it (repaired)
    await tab_to(p, is_id("size")); await press(p, "ArrowDown", "ArrowDown", "ArrowDown", "Enter")
    await tab_to(p, is_id("buy")); await press(p, "Enter")


async def p_floor_pick(p):
    await p.click(".rm[data-room=Birch] text"); await p.click("button[type=submit]")


async def k_floor_pick(p):  # an SVG plan: arrows move between the rooms (repaired), the group itself is no Tab stop
    await tab_to(p, lambda c: c["tag"] in ("rect", "g"), limit=10); await press(p, "ArrowRight")
    await tab_to(p, lambda c: c["text"] == "Book room"); await press(p, "Enter")


async def p_dots(p):
    await p.click("#dots circle:nth-of-type(4)"); await p.click("#send")


async def k_dots(p):  # bare circles with no data, id or text: distinct items all the same
    await tab_to(p, lambda c: c["tag"] == "circle", limit=10); await press(p, "ArrowRight", "ArrowRight", "ArrowRight")
    await tab_to(p, is_id("send")); await press(p, "Enter")


# ---- run-2 repair failures (each fixture stands for one root cause found on a dev page, not a copy of it)

async def p_thermo(p):  # tap the scale a third of the way up: 16 + 4 = 20 degrees
    r = await p.evaluate("(() => { const b = document.getElementById('rail').getBoundingClientRect(); return [b.left + b.width / 2, b.bottom - b.height * 4 / 12]; })()")
    await p.mouse.click(r[0], r[1]); await p.click("#apply")


async def k_thermo(p):  # a page-stated range (16..28) with no current value: Home, then one degree per Up
    await tab_to(p, is_id("cap")); await press(p, "Home", "ArrowUp", "ArrowUp", "ArrowUp", "ArrowUp")
    await tab_to(p, is_id("apply")); await press(p, "Enter")


async def p_switch(p):
    b = await p.locator("#nub").bounding_box()
    await p.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2); await p.mouse.down()
    await p.mouse.move(b["x"] + b["width"] / 2 + 140, b["y"] + b["height"] / 2, steps=8); await p.mouse.up()
    await p.click("#keep")


async def k_switch(p):  # an unnamed knob (named from its track by the repair): End slides it to "Notify"
    await tab_to(p, is_id("nub")); await press(p, "End"); await tab_to(p, is_id("keep")); await press(p, "Enter")


async def p_modal(p):
    await p.click("#add"); await p.fill("#gname", "Ada Test"); await p.click("#g-ok"); await p.click("#done")


async def k_modal(p):  # the dialog's own Tab cycle skips its action: repaired, Tab reaches it inside the dialog
    await tab_to(p, is_id("add")); await press(p, "Enter"); await p.keyboard.type("Ada Test")
    await tab_to(p, is_id("g-ok"), limit=6); await press(p, "Enter")
    await tab_to(p, is_id("done")); await press(p, "Enter")


async def p_colour(p):
    await p.click("#c-c"); await p.click("#order")


async def k_colour(p):  # arrows move the active option (the page's own); Space chooses it (repaired)
    await tab_to(p, is_id("pal")); await press(p, "ArrowDown", "ArrowDown", "Space")
    await tab_to(p, is_id("order")); await press(p, "Enter")


async def p_initials(p):
    b = await p.locator("#ini").bounding_box()
    await p.mouse.move(b["x"] + 30, b["y"] + 40); await p.mouse.down()
    await p.mouse.move(b["x"] + 160, b["y"] + 50, steps=12); await p.mouse.up(); await p.click("#file")


async def k_initials(p):
    await tab_to(p, is_id("ini")); await press(p, "Enter"); await tab_to(p, is_id("file")); await press(p, "Enter")


async def p_boat(p):
    await p.click("#boat > g:nth-of-type(2) > rect"); await p.click("#claim")


async def k_boat(p):  # shapes of a picture: one group, arrows between the parts, Space marks one
    await tab_to(p, lambda c: c["tag"] == "g", limit=10); await press(p, "ArrowRight", "Space")
    await tab_to(p, is_id("claim")); await press(p, "Enter")


async def p_pitch(p):
    a = await p.locator("#tok").bounding_box(); b = await p.locator("#field > div:nth-of-type(8)").bounding_box()
    await p.mouse.move(a["x"] + 12, a["y"] + 12); await p.mouse.down()
    await p.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=10); await p.mouse.up(); await p.click("#hold")


async def k_pitch(p):  # pick the marker up, Tab to the square (named from its data), drop it there
    await tab_to(p, is_id("tok")); await press(p, "Space")
    await tab_to(p, lambda c: c["label"] == "P8", limit=25); await press(p, "Space")
    await tab_to(p, is_id("hold")); await press(p, "Enter")


async def p_rope(p):
    b = await p.locator("#bar").bounding_box()
    await p.mouse.click(b["x"] + b["width"] * 0.5, b["y"] + b["height"] / 2); await p.click("#buy")


async def k_rope(p):  # the named part is the fill bar: its far end is the value
    await tab_to(p, is_id("lev")); await press(p, "Home", "ArrowRight", "ArrowRight")
    await tab_to(p, is_id("buy")); await press(p, "Enter")


async def p_yard(p):  # the centre, as a mouse user aims at it (the box's centre point)
    b = await p.evaluate("(() => { const r = document.getElementById('yard').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    await p.mouse.click(b[0], b[1]); await p.click("#go")


async def k_yard(p):  # 9 whole cells and 2 quarter steps on a 20-point grid: exactly the centre
    await tab_to(p, is_id("yard")); await press(p, "Home", *["ArrowRight"] * 9, "Shift+ArrowRight", "Shift+ArrowRight",
                                                 *["ArrowDown"] * 9, "Shift+ArrowDown", "Shift+ArrowDown", "Enter")
    await tab_to(p, is_id("go")); await press(p, "Enter")


# name: (pointer, keyboard, expected fields, repair specs, matrix class)
async def p_nested_dd(p):
    await p.click("#month"); await p.click("#month li:has-text('March')"); await p.click("#save")


async def k_nested_dd(p):  # the list lives inside its trigger: arrows on an option are the option's, not the trigger's
    await tab_to(p, is_id("month")); await press(p, "Enter", "ArrowDown", "ArrowDown", "ArrowDown", "Enter")
    await tab_to(p, is_id("save")); await press(p, "Enter")


async def p_nested_day(p):
    await p.click("#day"); await p.click("#day .opts > div:has-text('Thursday')"); await p.click("#go")


async def k_nested_day(p):  # a picker box with no Tab stop whose options are its own children (repaired)
    await tab_to(p, is_id("day")); await press(p, "Enter", "ArrowDown", "ArrowDown", "ArrowDown", "ArrowDown", "Enter")
    await tab_to(p, is_id("go")); await press(p, "Enter")


CASES = {
    "thermostat-range": (p_thermo, k_thermo, {"temp": "20"},
                         [{"transform": "slider_keys", "selector": "#cap", "params": {"track_selector": "#rail"}}], "V"),
    "switch-knob": (p_switch, k_switch, {"alerts": "notify"},
                    [{"transform": "slider_keys", "selector": "#nub", "params": {"steps": "2"}}], "V"),
    "modal-skip": (p_modal, k_modal, {"guests": "Ada Test (Standard)"},
                   [{"transform": "make_button", "selector": "#g-ok", "params": {}},
                    {"transform": "release_focus_trap", "selector": "#veil > .box", "params": {}}], "T"),
    "active-pick": (p_colour, k_colour, {"colour": "Rust"},
                    [{"transform": "listbox_keys", "selector": "#pal", "params": {"option_selector": "#pal [role=option]"}}], "A"),
    "initials-pad": (p_initials, k_initials, {"initialled": "yes"},
                     [{"transform": "draw_on_activate", "selector": "#ini", "params": {"label": "Initials box"}}], "C"),
    "svg-parts": (p_boat, k_boat, {"part": "Mast"},
                  [{"transform": "roving_group", "selector": "#boat", "params": {"item_selector": "#boat > g"}}], "R"),
    "token-squares": (p_pitch, k_pitch, {"pitch": "P8"},
                      [{"transform": "keyboard_drag", "selector": "#tok", "params": {"target_selector": "#field > div"}}], "D"),
    "fill-stops": (p_rope, k_rope, {"length": "50 m"},
                   [{"transform": "slider_keys", "selector": "#lev", "params": {}}], "V"),
    "grid-exact": (p_yard, k_yard, {"spot": "260,150"},
                   [{"transform": "pointer_grid", "selector": "#yard", "params": {"label": "Yard plan"}}], "C"),
    "svg-floor-pick": (p_floor_pick, k_floor_pick, {"room": "Birch"},
                       [{"transform": "roving_group", "selector": "#plan", "params": {"item_selector": "g > rect"}}], "R"),
    "svg-dots": (p_dots, k_dots, {"score": "4"},
                 [{"transform": "roving_group", "selector": "#dots", "params": {"item_selector": "circle"}}], "R"),
    "readonly-slot": (p_slot, k_slot, {"slot": "15:30", "name": "R Test"},
                      [{"transform": "combobox_keys", "selector": "#slot", "params": {"option_selector": "#slots div"}}], "F"),
    "size-trigger": (p_size, k_size, {"size": "Medium"},
                     [{"transform": "combobox_keys", "selector": "#size", "params": {"option_selector": "#sizes li"}}], "F"),
    "suggest-city": (p_suggest, k_suggest, {"town": "Fern Hollow", "notes": "Side gate"},
                     [{"transform": "combobox_keys", "selector": "#city", "params": {"option_selector": "#sugg div"}}], "F"),
    "suggest-city/listbox": (p_suggest, k_suggest, {"town": "Fern Hollow", "notes": "Side gate"},
                             [{"transform": "listbox_keys", "selector": "#city", "params": {"option_selector": "#sugg div"}}], "F"),
    "lookup-postcode": (p_postcode, k_postcode, {"address": "3 Kiln Row", "contact": "R Test"},
                        [{"transform": "release_refocus", "selector": "#pc", "params": {}},
                         {"transform": "make_button", "selector": "#addr li", "params": {}}], "F"),
    "virtual-list": (p_virtual, k_virtual, {"parcel": "P-5021", "what": "Not delivered"},
                     [{"transform": "roving_group", "selector": "#list", "params": {"item_selector": ".row"}}], "R"),
    "virtual-list/far": (p_virtual_far, k_virtual_far, {"parcel": "P-5063", "what": "Not delivered"},
                         [{"transform": "roving_group", "selector": "#list", "params": {"item_selector": ".row"}}], "R"),
    "tabindex-reset": (p_tier, k_tier, {"tier": "Family", "name": "M Test"},
                       [{"transform": "roving_group", "selector": "#tier", "params": {"item_selector": "[role=radio]"}}], "R"),
    "rebuild-on-pick": (p_plans, k_plans, {"plan": "Plus"},
                        [{"transform": "roving_group", "selector": "#plans", "params": {"item_selector": ".card"}}], "R"),
    "range-nights": (p_nights, k_nights, {"first": "Tue 5", "nights": "3"},
                     [{"transform": "range_drag", "selector": "#strip .night", "params": {}}], "D"),
    "range-hours": (p_hours, k_hours, {"from": "11:00", "to": "14:00"},
                    [{"transform": "range_drag", "selector": "#hours .h", "params": {}}], "D"),
    "reorder-list": (p_reorder, k_reorder, {"order": "Support,Cost,Speed,Range"},
                     [{"transform": "keyboard_drag", "selector": "#prio li", "params": {"target_selector": "#prio li"}}], "D"),
    "timeline-slot": (p_timeline, k_timeline, {"slot": "14:00"},
                      [{"transform": "slider_keys", "selector": "#tl", "params": {"track_selector": "#tl"}}], "V"),
    "knob-percent": (p_knob, k_knob, {"tip": "10"},
                     [{"transform": "slider_keys", "selector": "#knob", "params": {"track_selector": "#rail"}}], "V"),
    "canvas-zones": (p_zones, k_zones, {"area": "Woodland"},
                     [{"transform": "pointer_grid", "selector": "#map", "params": {"steps": "5"}}], "C"),
    "svg-floor": (p_floor, k_floor, {"desk": "Desk 2"},
                  [{"transform": "pointer_grid", "selector": "#floor", "params": {}}], "C"),
    "sign-pad": (p_sign, k_sign, {"tenant": "T Test", "signed": "yes"},
                 [{"transform": "draw_on_activate", "selector": "#pad", "params": {"label": "Signature"}}], "C"),
    "tick-area": (p_tick, k_tick, {"reading": "04512", "marked": "yes"},
                  [{"transform": "draw_on_activate", "selector": "#area", "params": {}}], "C"),
    "label-enable": (p_refund, k_refund, {"order": "OR-77", "unused": "yes"},
                     [{"transform": "forward_label_click", "selector": "#agree", "params": {}}], "L"),
    "label-wrap-radio": (p_frame, k_frame, {"size": "A3", "price": "18"},
                         [{"transform": "forward_label_click", "selector": "input[name=size]", "params": {}}], "L"),
    "menu-inner-link": (p_menu, k_menu, {"day": "Wednesday"},
                        [{"transform": "listbox_keys", "selector": "#day-btn", "params": {"option_selector": "#day-menu li"}}], "A"),
    "hover-list": (p_hover, k_hover, {"time": "12:00"},
                   [{"transform": "open_on_focus", "selector": ".tp", "params": {}},
                    {"transform": "make_button", "selector": "#times li", "params": {}}], "A"),
    # Two controls with the same barrier: the repair must cover both (the second found as the first one's twin).
    "twin-dropdowns": (p_dob, k_dob, {"day": "14", "month": "March", "card": "LC-9"},
                       [{"transform": "listbox_keys", "selector": "#day-btn, #pk-month > div", "params": {"option_selector": "#day-list > li, #month-list > li"}}], "M"),
    # Options inside their own trigger (found on dev5, heldout4 dental register): the trigger's key handler must
    # leave the options' keys to them.
    "nested-dropdown": (p_nested_dd, k_nested_dd, {"month": "March"},
                        [{"transform": "listbox_keys", "selector": "#month", "params": {"option_selector": "#month li"}}], "F"),
    "nested-day-picker": (p_nested_day, k_nested_day, {"day": "Thursday"},
                          [{"transform": "listbox_keys", "selector": "#day", "params": {"option_selector": "#day .opts > div"}}], "F"),
    "twin-wheels": (p_alarm, k_alarm, {"time": "07:30"},
                    [{"transform": "roving_group", "selector": "#w-hour, #w-min", "params": {"item_selector": "li"}}], "M"),
}

# The bare keyboard attempt for the label check (a different script where the repaired one assumes repaired keys).
BARE_KEYBOARD = {"suggest-city": k_suggest_bare, "suggest-city/listbox": k_suggest_bare}


def page_of(case: str) -> str:
    return case.split("/")[0]


def test_every_spec_is_a_valid_catalog_spec() -> None:
    for name, (_p, _k, _exp, specs, _cls) in CASES.items():
        for s in specs:
            assert s["transform"] in CATALOG, name
            assert validate_spec(s) == {"transform": s["transform"], "selector": s["selector"], "params": s["params"]}, name


@pytest.mark.parametrize("case", sorted(CASES))
async def test_pointer_completes_the_fixture(bench_server, browser_manager, case) -> None:
    p, _k, exp, _s, _c = CASES[case]
    assert await run_on(browser_manager, page_of(case), p) == [exp]


@pytest.mark.parametrize("case", sorted(CASES))
async def test_keyboard_alone_cannot_complete_the_fixture(bench_server, browser_manager, case) -> None:
    _p, k, exp, _s, _c = CASES[case]
    got = await run_on(browser_manager, page_of(case), BARE_KEYBOARD.get(case, k))
    assert exp not in got, got


@pytest.mark.parametrize("case", sorted(CASES))
async def test_keyboard_completes_the_fixture_with_the_repair(bench_server, browser_manager, case) -> None:
    _p, k, exp, specs, _c = CASES[case]
    assert await run_on(browser_manager, page_of(case), k, specs) == [exp]


@pytest.mark.parametrize("case", sorted(CASES))
async def test_the_repair_does_not_change_what_the_pointer_does(bench_server, browser_manager, case) -> None:
    p, _k, exp, specs, _c = CASES[case]
    assert await run_on(browser_manager, page_of(case), p, specs) == [exp]


async def test_an_editable_trigger_never_swallows_typed_spaces(bench_server, browser_manager) -> None:
    """trade-permit regression (dev5): listbox_keys on a text field ate Space, so '14 Mill' became '14Mill'."""
    async def typed(p):
        await tab_to(p, is_id("city")); await p.keyboard.type("Brook N")
        assert await p.input_value("#city") == "Brook N"
        await press(p, "ArrowDown", "Enter")
        await tab_to(p, is_id("notes")); await p.keyboard.type("a b"); await tab_to(p, lambda c: c["text"] == "Save route"); await press(p, "Enter")

    for t in ("listbox_keys", "combobox_keys"):
        got = await run_on(browser_manager, "suggest-city", typed,
                           [{"transform": t, "selector": "#city", "params": {"option_selector": "#sugg div"}}])
        assert got == [{"town": "Brook Norton", "notes": "a b"}], (t, got)


async def test_a_combobox_repair_exposes_the_highlighted_option(bench_server, browser_manager) -> None:
    seen = {}

    async def script(p):
        await tab_to(p, is_id("city")); await p.keyboard.type("Ash"); await press(p, "ArrowDown")
        c = await focused(p)
        seen.update(c)
        seen["role_opt"] = await p.evaluate("document.getElementById(document.activeElement.getAttribute('aria-activedescendant')).getAttribute('role')")
        seen["expanded"] = await p.evaluate("document.activeElement.getAttribute('aria-expanded')")

    await run_on(browser_manager, "suggest-city", script,
                 [{"transform": "combobox_keys", "selector": "#city", "params": {"option_selector": "#sugg div"}}])
    assert seen["role"] == "combobox" and seen["ad"] and seen["role_opt"] == "option" and seen["expanded"] == "true", seen


async def test_a_slider_repair_states_its_value(bench_server, browser_manager) -> None:
    """printshop proof (dev5): the repaired knob exposed no aria-value*, so no key press could be judged."""
    seen = {}

    async def script(p):
        await tab_to(p, is_id("knob"))
        seen["before"] = await p.evaluate("[...['aria-valuemin','aria-valuemax','aria-valuenow']].map(a => document.activeElement.getAttribute(a))")
        await press(p, "End")
        seen["after"] = await p.evaluate("document.activeElement.getAttribute('aria-valuenow')")
        seen["text"] = (await focused(p))["valuetext"]

    await run_on(browser_manager, "knob-percent", script,
                 [{"transform": "slider_keys", "selector": "#knob", "params": {"track_selector": "#rail"}}])
    assert seen["before"] == ["0", "10", "0"], seen
    assert seen["after"] == "10" and "Tip: 20%" in seen["text"], seen


async def test_release_refocus_keeps_the_pages_refocus_for_pointer_users(bench_server, browser_manager) -> None:
    """The page's pull-back still happens for a pointer user who clicks away (nothing changes for mouse users)."""
    seen = {}

    async def script(p):
        await p.click("#pc"); await p.keyboard.type("FB1"); await p.click("#contact"); await p.wait_for_timeout(150)
        seen["active"] = await p.evaluate("document.activeElement.id")

    await run_on(browser_manager, "lookup-postcode", script, [{"transform": "release_refocus", "selector": "#pc", "params": {}}])
    assert seen["active"] == "pc", seen


async def test_a_roving_group_keeps_one_tab_stop_when_the_page_resets_tabindex(bench_server, browser_manager) -> None:
    """creditunion open account (dev6): the page set every radio to tabindex -1 while none was chosen."""
    seen = {}

    async def script(p):
        await p.wait_for_timeout(700)  # the page's sync() has run again
        seen["stops"] = await p.evaluate("[...document.querySelectorAll('#tier [role=radio]')].map(r => r.tabIndex)")

    await run_on(browser_manager, "tabindex-reset", script,
                 [{"transform": "roving_group", "selector": "#tier", "params": {"item_selector": "[role=radio]"}}])
    assert sorted(seen["stops"]) == [-1, -1, 0], seen


# ================================================================= the real agents: barrier before, verified repair after

def _engine_cases():
    from accesspath.models import TaskStep as S

    A_ = lambda t: S(action="activate", target=t)  # noqa: E731
    F_ = lambda t, v: S(action="fill", target=t, value=v)  # noqa: E731
    return {
        "suggest-city": ([F_("Destination town", "Fern"), A_("Fern Hollow"), F_("Delivery notes", "Side gate"), A_("Save route")], {}),
        "lookup-postcode": ([F_("Postcode", "FB1"), A_("3 Kiln Row"), F_("Contact name", "R Test"), A_("Register pickup")], {}),
        "virtual-list": ([A_("P-5021 - Kettle"), F_("What happened?", "Not delivered"), A_("Send report")], {}),
        "tabindex-reset": ([A_("Family"), F_("Member name", "M Test"), A_("Join")], {}),
        "rebuild-on-pick": ([A_("Plus"), A_("Continue")], {}),
        "range-nights": ([S(action="drag", target="Tue 5", value="Thu 7"), A_("Reserve cabin")], {}),
        "reorder-list": ([S(action="drag", target="Support", value="Cost"), A_("Save ranking")], {}),
        "label-enable": ([F_("Order number", "OR-77"), S(action="check", target="The item is unused and in its packaging"),
                          A_("Request refund")], {}),
        "label-wrap-radio": ([S(action="choose", target="Frame size", value="A3"), A_("Add to basket")], {}),
        "menu-inner-link": ([A_("Choose a day"), A_("Wednesday"), A_("Save day")], {}),
        "twin-wheels": ([A_("07"), A_("30"), A_("Save alarm")], {}),
        "knob-percent": ([S(action="set_range", target="Tip knob", value="max", anchor="#knob"), A_("Pay")], {"#knob": "Tip knob"}),
        "active-pick": ([S(action="select", target="Frame colour", value="Rust", anchor="#pal"), A_("Order frame")], {}),
        "modal-skip": ([A_("Add a guest"), F_("Guest name", "Ada Test"), A_("Add to list"), A_("Confirm guests")], {}),
        "initials-pad": ([S(action="drag", target="Initials box", value="Initials box @ 0.300,0.500", anchor="#ini", value_anchor="#ini"),
                          A_("File the form")], {"#ini": "Initials box"}),
        "grid-exact": ([S(action="point", target="Yard plan", value="0.500,0.500", anchor="#yard"), A_("Save spot")], {}),
        "svg-parts": ([S(action="activate", target="Mast", anchor="#boat > g:nth-of-type(2) > rect"), A_("Start claim")],
                      {"#boat > g:nth-of-type(2) > rect": "Mast"}),
    }


ENGINE = sorted(_engine_cases())


@pytest.mark.parametrize("name", ENGINE)
async def test_the_agents_confirm_the_barrier_and_verify_the_repair(bench_server, browser_manager, name) -> None:
    from accesspath.analysis.retest import outcome_preserved
    from accesspath.models import CompletionCondition, TaskDefinition
    from accesspath.orchestrator import new_run_id, run_differential

    steps, labels = _engine_cases()[name]
    specs = CASES[name][3]
    task = TaskDefinition(id="p6e", title="t", objective="t", start_url=get_settings().bench_origin + BASE + name, steps=steps,
                          visual_labels=labels, allowed_path_prefix="/sites/", completion=CompletionCondition(submission=True),
                          planner="ai", max_duration_s=120)
    base = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai")
    assert base.verdict == "barrier_confirmed", base.verdict_reason
    fixed = await run_differential(task, run_id=new_run_id(), screenshots="none", execution_mode="ai",
                                   init_scripts=[overlay_script(specs)])
    assert fixed.verdict == "no_barrier", fixed.verdict_reason
    assert outcome_preserved(fixed) is True


async def test_forwarding_label_clicks_never_runs_a_containing_labels_listener_twice(bench_server, browser_manager) -> None:
    """A label that contains its checkbox already receives the keyboard toggle's click: forwarding it again would undo
    a toggle-style listener. Keyboard and pointer give the same result with and without the repair."""
    async def kb(p):
        await tab_to(p, is_id("news")); await press(p, "Space")
        await tab_to(p, lambda c: c["text"] == "Save preferences"); await press(p, "Enter")

    async def ptr(p):
        await p.click("#news"); await p.click("button[type=submit]")

    exp = [{"newsletter": "on", "box": "yes"}]
    spec = [{"transform": "forward_label_click", "selector": "#news", "params": {}}]
    for script in (kb, ptr):
        assert await run_on(browser_manager, "label-contains-toggle", script) == exp
        assert await run_on(browser_manager, "label-contains-toggle", script, spec) == exp


async def test_an_unnamed_slider_is_named_from_the_text_on_its_track(bench_server, browser_manager) -> None:
    """printshop proof (run 2): the knob had no name, so the keyboard agent never accepted it as the target."""
    seen = {}

    async def script(p):
        seen.update(await tab_to(p, is_id("nub")))

    await run_on(browser_manager, "switch-knob", script, CASES["switch-knob"][3])
    assert seen["label"] == "Mute Notify" and seen["role"] == "slider", seen


async def test_a_page_stated_range_is_kept_and_the_value_stated_on_it(bench_server, browser_manager) -> None:
    """bikeshare top-up (run 2): the repair replaced the page's 5..50 with 0..10, so "set to 30" could not be judged."""
    seen = {}

    async def script(p):
        await tab_to(p, is_id("cap")); await press(p, "Home", "ArrowUp", "ArrowUp", "ArrowUp", "ArrowUp")
        seen["v"] = await p.evaluate("['aria-valuemin','aria-valuemax','aria-valuenow'].map(a => document.activeElement.getAttribute(a))")

    await run_on(browser_manager, "thermostat-range", script, CASES["thermostat-range"][3])
    assert seen["v"] == ["16", "28", "20"], seen


async def test_a_fill_bar_slider_moves_both_ways_one_stop_per_key(bench_server, browser_manager) -> None:
    """printshop flyers (run 2): a fill bar grew into a "bar" shape and became its own track, and a replayed drag that
    passed through other stops counted as movement: keys stuck. Every key now moves exactly one stop."""
    seen = []

    async def script(p):
        await tab_to(p, is_id("lev")); await press(p, "Home")
        for k in ["ArrowRight"] * 5 + ["ArrowLeft"] * 5:
            await press(p, k)
            seen.append(await p.inner_text("#len-out"))

    await run_on(browser_manager, "fill-stops", script, CASES["fill-stops"][3])
    assert [x.split()[0] for x in seen] == ["40", "50", "60", "70", "70", "60", "50", "40", "30", "30"], seen


async def test_a_drawing_surface_states_whether_something_is_drawn(bench_server, browser_manager) -> None:
    """vet surgery consent (run 2): a stroke on a canvas changed nothing in the DOM, so neither agent's step showed an
    effect. The repair states it, for keyboard and pointer strokes alike, and clears it when the page clears the pad."""
    seen = {}
    status = "document.querySelector('#ini + [role=status]').textContent"

    async def script(p):
        await tab_to(p, is_id("ini")); await press(p, "Enter"); seen["kb"] = await p.evaluate(status)
        await p.click("#wipe"); await p.wait_for_timeout(50); seen["cleared"] = await p.evaluate(status)
        b = await p.locator("#ini").bounding_box()
        await p.mouse.move(b["x"] + 20, b["y"] + 30); await p.mouse.down(); await p.mouse.move(b["x"] + 120, b["y"] + 40, steps=8)
        await p.mouse.up(); await p.wait_for_timeout(50); seen["pointer"] = await p.evaluate(status)

    await run_on(browser_manager, "initials-pad", script, CASES["initials-pad"][3])
    assert seen == {"kb": "Initials box: drawn", "cleared": "", "pointer": "Initials box: drawn"}, seen


async def test_a_repaired_modal_still_keeps_focus_inside_and_cycles_through_every_control(bench_server, browser_manager) -> None:
    """creditunion travel notice (run 2): inside a modal dialog the repair widens the page's Tab cycle to every control
    (the skipped action included) instead of letting focus leave the dialog."""
    seen = {}

    async def script(p):
        await tab_to(p, is_id("add")); await press(p, "Enter")
        fwd = []
        for _ in range(4):
            await press(p, "Tab"); fwd.append((await focused(p))["id"])
        await press(p, "Shift+Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab")
        seen["fwd"], seen["back_to"] = fwd, (await focused(p))["id"]

    await run_on(browser_manager, "modal-skip", script, CASES["modal-skip"][3])
    assert seen == {"fwd": ["meal", "g-ok", "gname", "meal"], "back_to": "gname"}, seen
