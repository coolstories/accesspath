"""Oracle for the Phase 6 regression fixtures (benchmark/sites/t6-fixtures/), independent of AccessPath's agents.

Hand-written Playwright scripts prove each fixture's label: the pointer completes every fixture with the expected fields;
Tab / arrows / Space / Enter / typing complete every passable fixture; on every blocked fixture the keyboard either
cannot reach the needed control or the keys it has do not record the choice, and a keyboard run records nothing. The
file chooser is answered by the browser session's synthetic file (the same for every user), not by the agents.
"""

from __future__ import annotations

import httpx
import pytest
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings

pytestmark = pytest.mark.browser
BASE = "/sites/t6-fixtures/"

FOCUS_JS = """() => { const e = document.activeElement; if (!e || e === document.body) return null;
  return {tag: e.tagName.toLowerCase(), id: e.id, cls: typeof e.className === 'string' ? e.className : '',
          text: (e.textContent || '').trim().slice(0, 40), role: e.getAttribute('role') || '',
          label: e.getAttribute('aria-label') || '', value: e.value || ''}; }"""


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


def submit_btn(text: str):
    return lambda c: c["tag"] == "button" and c["text"].startswith(text)


async def drag_x(p: Page, sel: str, x: float | None) -> None:
    """Press on the element's centre, move to x (or stay put), release."""
    b = await p.locator(sel).bounding_box()
    cx, cy = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    await p.mouse.move(cx, cy); await p.mouse.down()
    await p.mouse.move(cx if x is None else x, cy, steps=8); await p.mouse.up()


async def slider_x(p: Page, track: str, lo: int, hi: int, v: int, thumb_w: float = 24) -> float:
    t = await p.locator(track).bounding_box()
    return t["x"] + thumb_w / 2 + (v - lo) / (hi - lo) * (t["width"] - thumb_w)


# ---------------------------------------------------------------- pointer: every fixture, expected fields

async def p_toppings(p):
    await p.click("li:has-text('Olives')"); await p.click("button[type=submit]")

async def p_seats(p):
    await p.click("[aria-label='Seat B2']"); await p.click("button[type=submit]")

async def p_slots(p):
    await p.click("li:has-text('Evening')"); await p.click("button[type=submit]")

async def p_sizes(p):
    await p.click("[role=option]:has-text('Large')"); await p.click("button[type=submit]")

async def p_freq(p):
    await p.click("[role=radio]:has-text('Weekly')"); await p.click("button[type=submit]")

async def p_contact(p):
    await p.click("[role=radio]:has-text('Email')"); await p.click("button[type=submit]")

async def p_branch(p):
    await p.click("[role=radio]:has-text('Hill Street')"); await p.click("button[type=submit]")

async def p_phone(p):
    await p.fill("#nm", "Sam Test"); await p.click("#mob"); await p.keyboard.type("5550142678"); await p.click("button[type=submit]")

async def p_voucher(p):
    await p.click("#code"); await p.keyboard.type("ab12cd34ef56")
    await p.click("#exp"); await p.keyboard.type("1229"); await p.click("button[type=submit]")

def p_upload(sel: str):
    async def run(p):
        await p.click(sel); await p.wait_for_function("document.getElementById('att').textContent.length > 0")
        await p.click("button[type=submit]")
    return run

async def p_dialog(p):
    await p.click("#add"); await p.select_option("#tt", "Child"); await p.click("#savep"); await p.click("button[type=submit]")

async def p_popover(p):
    await p.fill("#nm", "Sam Test"); await p.click("text=More options"); await p.select_option("#seat", "Aisle")
    await p.click("button[type=submit]")

async def p_street(p):
    await p.fill("#st", "Lan"); await p.click("li:has-text('12 Lantern Row')"); await p.click("button[type=submit]")

async def p_station(p):
    await p.fill("#from", "Sta"); await p.click("[role=option]:has-text('Stanton Road')"); await p.click("button[type=submit]")

async def p_colour(p):
    await p.click("#col"); await p.click("button:has-text('Teal')"); await p.click("button[type=submit]")

async def p_size(p):
    await p.click("#sizeb"); await p.click("text=Large print"); await p.click("button[type=submit]")

async def p_styled(p):
    await p.click(".tile[data-v=Sage]"); await p.click(".chip"); await p.click("button[type=submit]")

async def p_school(p):
    await p.fill("#sch", "Hill"); await p.click("li:has-text('Hillside Academy')"); await p.click("button[type=submit]")

async def p_ward(p):
    await p.click("#ward"); await p.click("[role=option]:has-text('Elm Ward')"); await p.click("button[type=submit]")

async def p_guests_default(p):
    await drag_x(p, "#guests", None); await p.click("button[type=submit]")

async def p_guests_4(p):
    await drag_x(p, "#guests", await slider_x(p, "#guests-track", 1, 10, 4)); await p.click("button[type=submit]")

async def p_tickets(p):
    await p.fill("#nm", "Sam Test"); await drag_x(p, "#tk", None); await p.click("button[type=submit]")

async def p_terms(p):
    await p.fill("#nm", "Sam Test"); await p.click("#terms"); await p.click("button[type=submit]")


POINTER = {
    "d1-toppings-click": (p_toppings, {"toppings": "Olives"}),
    "d1-toppings-space": (p_toppings, {"toppings": "Olives"}),
    "d1-seats-click": (p_seats, {"seats": "B2"}),
    "d1-seats-space": (p_seats, {"seats": "B2"}),
    "d2-slots-click": (p_slots, {"slot": "Evening"}),
    "d2-slots-enter": (p_slots, {"slot": "Evening"}),
    "d2-sizes-click": (p_sizes, {"size": "Large"}),
    "d2-sizes-enter": (p_sizes, {"size": "Large"}),
    "d3-frequency-horizontal": (p_freq, {"frequency": "Weekly"}),
    "d3-contact-vertical": (p_contact, {"contact": "Email"}),
    "d3-branch-dead": (p_branch, {"branch": "Hill Street"}),
    "d4-phone-mask": (p_phone, {"name": "Sam Test", "mobile": "555-014-2678"}),
    "d4-voucher-expiry": (p_voucher, {"code": "AB12 CD34 EF56", "until": "12 / 29"}),
    "d5-dropzone": (p_upload("#zone"), {"file": "sample-photo.png"}),
    "d5-file-input": (p_upload("#file"), {"file": "sample-photo.png"}),
    "d5-label-hidden": (p_upload("label[for=file]"), {"file": "sample-document.pdf"}),
    "d5-label-sronly": (p_upload("label[for=file]"), {"file": "sample-document.pdf"}),
    "d6-dialog-select": (p_dialog, {"ticket": "Child"}),
    "d6-popover-select": (p_popover, {"name": "Sam Test", "seat": "Aisle"}),
    "d7-street-lookup": (p_street, {"address": "12 Lantern Row"}),
    "d7-station-lookup": (p_station, {"from": "Stanton Road"}),
    "d8-colour-swatches": (p_colour, {"colour": "Teal"}),
    "d8-size-menu": (p_size, {"size": "Large print"}),
    "d9-styled-choice": (p_styled, {"colour": "Sage", "extra": "Swatch card"}),
    "d10-school-lookup": (p_school, {"school": "Hillside Academy", "school_id": "S-104"}),
    "d10-school-lookup-ok": (p_school, {"school": "Hillside Academy", "school_id": "S-104"}),
    "d10-ward-picker": (p_ward, {"ward": "Elm Ward", "ward_id": "W-12"}),
    "d10-ward-picker-ok": (p_ward, {"ward": "Elm Ward", "ward_id": "W-12"}),
    "d11-guests-thumb": (p_guests_default, {"guests": "2"}),
    "d11-guests-thumb-keys": (p_guests_default, {"guests": "2"}),
    "d11-tickets-svg": (p_tickets, {"visitor": "Sam Test", "tickets": "1"}),
    "d12-guests-slider": (p_guests_4, {"guests": "4"}),
    "d12-guests-slider-ok": (p_guests_4, {"guests": "4"}),
    "d12-guests-valuelabel-ok": (p_guests_4, {"guests": "4"}),
    "d12-terms-checkbox": (p_terms, {"name": "Sam Test", "terms": "agreed"}),
    "d12-terms-checkbox-ok": (p_terms, {"name": "Sam Test", "terms": "agreed"}),
}


def test_every_fixture_has_a_pointer_proof() -> None:
    from pathlib import Path
    pages = {p.stem for p in (Path(__file__).resolve().parents[2] / "benchmark" / "sites" / "t6-fixtures").glob("*.html")}
    assert pages == set(POINTER)


@pytest.mark.parametrize("name", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, name) -> None:
    script, want = POINTER[name]
    assert await run_on(browser_manager, name, f"t6-ptr-{name}", script) == [want]


# ---------------------------------------------------------------- keyboard: one script per page; blocked pages record nothing

async def k_toppings(p):
    await tab_to(p, lambda c: c["role"] == "option"); await p.keyboard.press("ArrowDown"); await p.keyboard.press("Space")
    await tab_to(p, submit_btn("Add")); await p.keyboard.press("Enter")

async def k_seats(p):
    await tab_to(p, lambda c: c["role"] == "gridcell"); await p.keyboard.press("ArrowDown"); await p.keyboard.press("ArrowRight")
    assert (await focused(p))["label"] == "Seat B2"
    await p.keyboard.press("Space"); await tab_to(p, submit_btn("Reserve")); await p.keyboard.press("Enter")

async def k_slots(p):
    await tab_to(p, lambda c: c["role"] == "option"); await p.keyboard.press("ArrowDown"); await p.keyboard.press("ArrowDown")
    await p.keyboard.press("Enter"); await tab_to(p, submit_btn("Book")); await p.keyboard.press("Enter")

async def k_sizes(p):
    await tab_to(p, lambda c: c["role"] == "listbox")
    for _ in range(3):
        await p.keyboard.press("ArrowDown")
    await p.keyboard.press("Enter"); await tab_to(p, submit_btn("Add")); await p.keyboard.press("Enter")

async def k_freq(p):
    await tab_to(p, lambda c: c["role"] == "radio"); assert (await focused(p))["text"] == "Fortnightly"
    await p.keyboard.press("ArrowDown")  # this group only answers Left/Right
    assert (await focused(p))["text"] == "Fortnightly"
    await p.keyboard.press("ArrowLeft"); await p.keyboard.press("ArrowLeft")  # clamps at Weekly
    assert (await focused(p))["text"] == "Weekly"
    await tab_to(p, submit_btn("Start")); await p.keyboard.press("Enter")

async def k_contact(p):
    await tab_to(p, lambda c: c["role"] == "radio"); assert (await focused(p))["text"] == "Phone"
    for _ in range(3):
        await p.keyboard.press("ArrowDown")  # Post, Text message, then wraps to Email
    assert (await focused(p))["text"] == "Email"
    await tab_to(p, submit_btn("Save")); await p.keyboard.press("Enter")

async def k_branch(p):
    await tab_to(p, lambda c: c["role"] == "radio")
    for key in ("ArrowDown", "ArrowRight", "ArrowUp", "ArrowLeft"):
        await p.keyboard.press(key)
        assert (await focused(p))["text"] == "Market Square"
    await p.keyboard.press("Space"); await tab_to(p, submit_btn("Save")); await p.keyboard.press("Enter")

async def k_phone(p):
    await tab_to(p, lambda c: c["id"] == "nm"); await p.keyboard.type("Sam Test")
    await tab_to(p, lambda c: c["id"] == "mob"); await p.keyboard.type("5550142678")
    await tab_to(p, submit_btn("Save")); await p.keyboard.press("Enter")

async def k_voucher(p):
    await tab_to(p, lambda c: c["id"] == "code"); await p.keyboard.type("ab12cd34ef56")
    await tab_to(p, lambda c: c["id"] == "exp"); await p.keyboard.type("1229")
    await tab_to(p, submit_btn("Redeem")); await p.keyboard.press("Enter")

async def k_file(p):
    await tab_to(p, lambda c: c["id"] == "file"); await p.keyboard.press("Space")
    await p.wait_for_function("document.getElementById('att').textContent.length > 0")
    await tab_to(p, lambda c: c["tag"] == "button" and c["text"].startswith(("Send", "Submit"))); await p.keyboard.press("Enter")

async def k_dialog(p):
    await tab_to(p, lambda c: c["id"] == "add"); await p.keyboard.press("Enter")
    assert (await focused(p))["id"] == "tt"
    await p.keyboard.type("Child"); await tab_to(p, lambda c: c["id"] == "savep"); await p.keyboard.press("Enter")
    await tab_to(p, submit_btn("Save booking")); await p.keyboard.press("Enter")

async def k_popover(p):
    await tab_to(p, lambda c: c["id"] == "nm"); await p.keyboard.type("Sam Test")
    await tab_to(p, lambda c: c["text"] == "More options"); await p.keyboard.press("Enter")
    await tab_to(p, lambda c: c["id"] == "seat"); await p.keyboard.type("Aisle")
    await tab_to(p, lambda c: c["text"] == "Done"); await p.keyboard.press("Enter")
    await tab_to(p, submit_btn("Book")); await p.keyboard.press("Enter")

async def k_school(p):
    await tab_to(p, lambda c: c["id"] == "sch"); await p.keyboard.type("Hillside")
    await p.keyboard.press("ArrowDown"); await p.keyboard.press("Enter")
    assert await p.input_value("#sch") == "Hillside Academy"
    await tab_to(p, submit_btn("Register")); await p.keyboard.press("Enter")

async def k_ward(p):
    await tab_to(p, lambda c: c["id"] == "ward"); await p.keyboard.press("ArrowDown"); await p.keyboard.press("ArrowDown")
    await p.keyboard.press("Enter"); assert (await focused(p))["text"] == "Elm Ward"
    await tab_to(p, submit_btn("Request")); await p.keyboard.press("Enter")

async def k_guests_nudge(p):
    await tab_to(p, lambda c: c["id"] == "guests"); await p.keyboard.press("ArrowRight"); await p.keyboard.press("ArrowLeft")
    await tab_to(p, submit_btn("Hold")); await p.keyboard.press("Enter")

async def k_guests_4(p):
    await tab_to(p, lambda c: c["id"] == "guests"); await p.keyboard.press("ArrowRight"); await p.keyboard.press("ArrowRight")
    assert await p.get_attribute("#guests", "aria-valuenow") == "4"
    await tab_to(p, submit_btn("Hold")); await p.keyboard.press("Enter")

async def k_terms(p):
    await tab_to(p, lambda c: c["id"] == "nm"); await p.keyboard.type("Sam Test")
    await tab_to(p, lambda c: c["id"] == "terms"); await p.keyboard.press("Space")
    assert await p.get_attribute("#terms", "aria-checked") == "true"
    await tab_to(p, submit_btn("Send")); await p.keyboard.press("Enter")


KEYBOARD = {  # name: (script, fields recorded: None for a blocked page)
    "d1-toppings-click": (k_toppings, None),
    "d1-toppings-space": (k_toppings, {"toppings": "Olives"}),
    "d1-seats-click": (k_seats, None),
    "d1-seats-space": (k_seats, {"seats": "B2"}),
    "d2-slots-click": (k_slots, None),
    "d2-slots-enter": (k_slots, {"slot": "Evening"}),
    "d2-sizes-click": (k_sizes, None),
    "d2-sizes-enter": (k_sizes, {"size": "Large"}),
    "d3-frequency-horizontal": (k_freq, {"frequency": "Weekly"}),
    "d3-contact-vertical": (k_contact, {"contact": "Email"}),
    "d3-branch-dead": (k_branch, None),
    "d4-phone-mask": (k_phone, {"name": "Sam Test", "mobile": "555-014-2678"}),
    "d4-voucher-expiry": (k_voucher, {"code": "AB12 CD34 EF56", "until": "12 / 29"}),
    "d5-file-input": (k_file, {"file": "sample-photo.png"}),
    "d5-label-sronly": (k_file, {"file": "sample-document.pdf"}),
    "d6-dialog-select": (k_dialog, {"ticket": "Child"}),
    "d6-popover-select": (k_popover, {"name": "Sam Test", "seat": "Aisle"}),
    "d10-school-lookup": (k_school, None),
    "d10-school-lookup-ok": (k_school, {"school": "Hillside Academy", "school_id": "S-104"}),
    "d10-ward-picker": (k_ward, None),
    "d10-ward-picker-ok": (k_ward, {"ward": "Elm Ward", "ward_id": "W-12"}),
    "d11-guests-thumb-keys": (k_guests_nudge, {"guests": "2"}),
    "d12-guests-slider": (k_guests_4, None),
    "d12-guests-slider-ok": (k_guests_4, {"guests": "4"}),
    "d12-guests-valuelabel-ok": (k_guests_4, {"guests": "4"}),
    "d12-terms-checkbox": (k_terms, None),
    "d12-terms-checkbox-ok": (k_terms, {"name": "Sam Test", "terms": "agreed"}),
}


@pytest.mark.parametrize("name", sorted(KEYBOARD))
async def test_keyboard_script(bench_server, browser_manager, name) -> None:
    script, want = KEYBOARD[name]
    assert await run_on(browser_manager, name, f"t6-kb-{name}", script) == ([want] if want else [])


# ---------------------------------------------------------------- blocked by reach: the needed control is never a Tab stop

UNREACHABLE = {
    "d5-dropzone": lambda c: c["id"] in {"zone", "file"},
    "d5-label-hidden": lambda c: c["id"] == "file" or c["tag"] == "label",
    "d11-guests-thumb": lambda c: c["id"] == "guests",
    "d11-tickets-svg": lambda c: c["id"] == "tk",
}


@pytest.mark.parametrize("name", sorted(UNREACHABLE))
async def test_blocked_control_is_never_a_tab_stop(bench_server, browser_manager, name) -> None:
    run = f"t6-blk-{name}"
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}{name}?run={run}")
        seq = await tab_sequence(page)
        assert seq and not any(UNREACHABLE[name](c) for c in seq), seq
        if any(c["id"] == "nm" for c in seq):
            await tab_to(page, lambda c: c["id"] == "nm"); await page.keyboard.type("Sam Test")
        await tab_to(page, lambda c: c["tag"] == "button" and c["text"][:4] in {"Send", "Subm", "Hold", "Rese"})
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(200)
    assert submissions(run) == []


async def test_d11_keyboard_user_at_the_default_value_is_refused_until_the_slider_is_moved(bench_server, browser_manager) -> None:
    """The passable twin needs a key press even at the default (a refusal, not a barrier): Right then Left records 2."""
    async def no_keys(p):
        await tab_to(p, submit_btn("Hold")); await p.keyboard.press("Enter"); await p.wait_for_timeout(200)
        assert "Move the guests slider" in await p.inner_text("main")
    assert await run_on(browser_manager, "d11-guests-thumb-keys", "t6-kb-d11-nokeys", no_keys) == []


@pytest.mark.parametrize("name,text", [("d10-school-lookup", "We could not find that record"),
                                       ("d12-guests-slider", "Move the guests slider"),
                                       ("d12-terms-checkbox", "You must agree to the terms")])
async def test_blocked_keyboard_runs_are_refused_with_the_pages_message(bench_server, browser_manager, name, text) -> None:
    script = KEYBOARD[name][0]

    async def run(p):
        await script(p); await p.wait_for_timeout(200)
        assert text in await p.inner_text("main")
    assert await run_on(browser_manager, name, f"t6-ref-{name}", run) == []


async def test_d6_select_survives_its_container_only_if_escape_is_not_pressed(bench_server, browser_manager) -> None:
    """Escape closes the dialog (and the popover): the reason the pointer user must not press it after the select."""
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}d6-dialog-select")
        await page.click("#add"); assert await page.evaluate("document.getElementById('dlg').open")
        await page.keyboard.press("Escape"); assert not await page.evaluate("document.getElementById('dlg').open")
        await page.goto(f"{get_settings().bench_origin}{BASE}d6-popover-select")
        await page.click("text=More options"); assert await page.is_visible("#seat")
        await page.keyboard.press("Escape"); assert not await page.is_visible("#seat")


async def test_d7_suggestions_appear_only_after_typing(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}d7-street-lookup")
        assert "Lantern" not in await page.inner_text("main")
        await page.goto(f"{get_settings().bench_origin}{BASE}d7-station-lookup")
        assert "Stanton" not in await page.inner_text("main")
        await page.fill("#from", "an"); await page.wait_for_timeout(100)
        assert not await page.is_visible("#lst")  # prefix lookup: "an" begins no word


async def test_d9_clicks_change_only_the_look_and_hidden_inputs(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await page.goto(f"{get_settings().bench_origin}{BASE}d9-styled-choice")
        t0 = await page.inner_text("main")
        await page.click(".tile[data-v=Sage]"); await page.click(".chip")
        assert await page.inner_text("main") == t0
        assert await page.eval_on_selector_all(".on", "xs => xs.length") == 2
