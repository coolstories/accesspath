"""Oracle validation of the heldout3 exploration portals' ground truth, independent of AccessPath.

Hand-written Playwright scripts (not AccessPath's agents) prove every label in
benchmark/heldout3_truth.yaml:

- the pointer completes every workflow page (a submission is recorded);
- Tab, Shift+Tab, typing, arrows, Space, Enter and Escape alone complete every passable page;
- on every blocked page the required control is never a Tab stop, ignores the keys, or focus is
  trapped, and a best-effort keyboard run records nothing;
- every keyboard-unreachable page is reachable by mouse from the start page but is not linked
  from any Tab stop there, while every workflow page is;
- every workflow page refuses an empty submission.

The truth file is read directly (not through the engine's loaders) so this set stays decoupled.
"""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import yaml
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout3_truth.yaml"
TRUTH: dict[str, dict] = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES: dict[str, dict] = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}

# Same idea as test_heldout_oracle.TAB_SEQ_JS (copied, then extended with frame/role/state fields).
TAB_SEQ_JS = """() => { let e = document.activeElement; let inframe = false;
  for (let i = 0; e && i < 10; i++) { if (e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
    else if (e.tagName === 'IFRAME' && e.contentDocument && e.contentDocument.activeElement && e.contentDocument.activeElement !== e.contentDocument.body) { e = e.contentDocument.activeElement; inframe = true; } else break; }
  if (!e || e === document.body) return null;
  const lab = e.labels && e.labels[0] ? e.labels[0].textContent.trim() : '';
  return {tag: e.tagName.toLowerCase(), id: e.id, text: (e.textContent || '').trim().slice(0, 40), label: lab,
          href: e.getAttribute('href'), cls: e.className && e.className.baseVal === undefined ? e.className : '',
          inframe: inframe, role: e.getAttribute('role') || '', checked: e.getAttribute('aria-checked'),
          valuenow: e.getAttribute('aria-valuenow')}; }"""


async def cur(page: Page) -> dict | None:
    return await page.evaluate(TAB_SEQ_JS)


async def tab_sequence(page: Page, limit: int = 40) -> list[dict]:
    seq: list[dict] = []
    for _ in range(limit):
        await page.keyboard.press("Tab")
        c = await cur(page)
        if c is None or (seq and c == seq[0]):
            break
        seq.append(c)
    return seq


async def tab_to(page: Page, pred, limit: int = 40) -> None:
    c = await cur(page)
    if c and pred(c):
        return
    for _ in range(limit):
        await page.keyboard.press("Tab")
        c = await cur(page)
        if c and pred(c):
            return
    raise AssertionError("not reachable with Tab")


def by_id(i):
    return lambda c: c["id"] == i


def by_text(t):
    return lambda c: c["text"].startswith(t)


def by_label(t):
    return lambda c: c["label"].startswith(t)


async def submitted(run: str) -> list[dict]:
    return httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run}").json()["submissions"]


async def open_page(page: Page, path: str, run: str) -> Page:
    await page.goto(f"{get_settings().bench_origin}{path}?run={run}")
    return page


def run_id(prefix: str, path: str) -> str:
    return prefix + path.strip("/").replace("/", "-")


async def form_error(page: Page) -> str:
    await page.wait_for_function("() => { const e = document.querySelector('.form-error'); return e && e.textContent.trim(); }", timeout=5000)
    return (await page.text_content(".form-error")).strip()


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

SUBMIT = "button[type=submit]"

POINTER: dict[str, list[tuple]] = {
    "/sites/portal-permits/fence": [("fill", "#f-addr", "12 Test Lane"), ("clickat", "#lot", 160, 31), ("select", "#f-height", 2), ("select", "#f-material", 1), ("click", SUBMIT)],
    "/sites/portal-permits/fence-form": [("fill", "#ff-addr", "12 Test Lane"), ("select", "#ff-side", 2), ("select", "#ff-height", 1), ("select", "#ff-material", 3), ("click", SUBMIT)],
    "/sites/portal-permits/inspection": [("fill", "#in-permit", "BP-2207"), ("select", "#in-kind", 2), ("fill", "#in-date", "2026-10-14"), ("click", "#in-hour-up"), ("click", "#in-hour-up"), ("click", "#in-min-up"), ("click", SUBMIT)],
    "/sites/portal-permits/dumpster": [("fill", "#d-addr", "12 Test Lane"), ("fill", "#d-start", "2026-10-20"), ("select", "#d-days", 2), ("drag", "#bin", ".zone[data-zone='Driveway']"), ("click", SUBMIT)],
    "/sites/portal-permits/records": [("fill", "#r-name", "A Test"), ("fill", "#r-email", "a@example.test"), ("click", "#tab-what"), ("fill", "#r-desc", "Deck plans"), ("select", "#r-range", 1), ("click", "#tab-how"), ("click", "input[value='Paper copy by post']"), ("click", SUBMIT)],
    "/sites/portal-cowork/room": [("click", "room-picker .rcard[data-room='Alder']"), ("select", "#rm-day", 2), ("select", "#rm-slot", 1), ("fill", "#rm-host", "A Test"), ("click", SUBMIT)],
    "/sites/portal-cowork/room-request": [("fill", "#rq-name", "A Test"), ("select", "#rq-room", 2), ("select", "#rq-day", 1), ("click", SUBMIT)],
    "/sites/portal-cowork/desk": [("select", "#dk-day", 3), ("click", "#desk-list [role=option]:has-text('Desk A-004')"), ("click", SUBMIT)],
    "/sites/portal-cowork/locker": [("fill", "#lk-name", "A Test"), ("click", "input[value=Medium]"), ("click", "#lk-step .st[data-d='1']"), ("click", "#lk-step .st[data-d='1']"), ("click", SUBMIT)],
    "/sites/portal-cowork/event": [("fill", "#ev-org", "A Test"), ("fclick", "iframe[title='Venue availability']", "button[data-day='Thu 8 Oct']"), ("select", "#ev-guests", 2), ("fill", "#ev-kind", "Workshop"), ("click", SUBMIT)],
    "/sites/portal-cowork/mail": [("fill", "#ml-name", "A Test"), ("fill", "#ml-unit", "M-104"), ("click", "#sw-scan"), ("fill", "#ml-email", "a@example.test"), ("click", SUBMIT)],
    "/sites/portal-pantry/volunteer": [("click", "input[value='Welcome desk']"), ("click", "#next-1"), ("select", "#v-shift", 3), ("click", "#next-2"), ("fill", "#v-name", "A Test"), ("fill", "#v-email", "a@example.test"), ("click", "#next-3"), ("click", "#v-confirm")],
    "/sites/portal-pantry/pickup": [("fill", "#pk-card", "HB-77"), ("select", "#pk-day", 1), ("click", "[role=radio][data-t='11:00']"), ("click", SUBMIT)],
    "/sites/portal-pantry/donate-goods": [("fill", "#dg-name", "A Test"), ("click", ".chip:has-text('Toiletries')"), ("select", "#dg-when", 2), ("click", SUBMIT)],
    "/sites/portal-pantry/register": [("fill", "#rg-name", "A Test"), ("select", "#rg-size", 3), ("click", ".acc-head[data-panel='sec-where']"), ("fill", "#rg-street", "4 Test Row"), ("select", "#rg-ward", 2), ("click", ".acc-head[data-panel='sec-diet']"), ("click", "input[value=Halal]"), ("click", SUBMIT)],
    "/sites/portal-pantry/register-short": [("fill", "#rs-name", "A Test"), ("select", "#rs-size", 2), ("fill", "#rs-street", "4 Test Row"), ("select", "#rs-ward", 1), ("click", SUBMIT)],
    "/sites/portal-pantry/drive": [("fill", "#dr-host", "A Test"), ("fill", "#dr-email", "a@example.test"), ("click", "#map path[aria-label='Old Wharf']"), ("select", "#dr-weeks", 1), ("click", SUBMIT)],
    "/sites/portal-repair/tuneup": [("fill", "#tu-name", "A Test"), ("select", "#tu-bike", 1), ("clickat", "#tu-rail", 200, 5), ("select", "#tu-day", 2), ("click", SUBMIT)],
    "/sites/portal-repair/tuneup-phone": [("fill", "#tp-name", "A Test"), ("fill", "#tp-phone", "555 0100"), ("select", "#tp-bike", 1), ("select", "#tp-depth", 2), ("select", "#tp-when", 1), ("click", "#tp-fee"), ("click", SUBMIT)],
    "/sites/portal-repair/parts": [("fill", "#pt-name", "A Test"), ("click", "#more-tube"), ("click", "#more-pads"), ("select", "#pt-collect", 1), ("click", SUBMIT)],
    "/sites/portal-repair/warranty": [("fill", "#wa-order", "SCW-12345"), ("hover", ".tile:has-text('Wheels')"), ("click", ".tile:has-text('Wheels') .pick"), ("fill", "#wa-desc", "Rim cracked"), ("click", SUBMIT)],
    "/sites/portal-repair/trade-in": [("select", "#ti-bike", 1), ("click", "input[value='Needs work']"), ("fill", "#ti-email", "a@example.test"), ("click", "#ti-go"), ("click", "#ti-accept")],
}


def test_truth_is_consistent_and_fully_scripted() -> None:
    assert set(PAGES) == set(POINTER)
    assert {p for p, lab in PAGES.items() if not lab["blocked"]} == set(KEYBOARD)
    assert {p for p, lab in PAGES.items() if lab["blocked"]} == set(BLOCKED)
    assert {p for t in TRUTH.values() for p in t["keyboard_unreachable_pages"]} == set(MOUSE_REACH)
    blocked = [lab for lab in PAGES.values() if lab["blocked"]]
    assert len(blocked) >= 6 and len(PAGES) - len(blocked) >= 6
    for portal, t in TRUTH.items():
        assert t["split"] == "heldout3"
        for p, lab in t["workflow_pages"].items():
            assert p.startswith(f"/sites/{portal}/")
            if lab["blocked"]:
                assert "alternative" in lab, p
                alt = lab["alternative"]
                if alt is not None:
                    assert alt in t["workflow_pages"] and not t["workflow_pages"][alt]["blocked"], p
                    assert isinstance(lab["preserves_outcome"], bool), p


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = run_id("h3-ptr-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        for op, sel, *arg in POINTER[path]:
            if op == "fill":
                await page.fill(sel, arg[0])
            elif op == "select":
                await page.select_option(sel, index=arg[0])
            elif op == "hover":
                await page.hover(sel)
            elif op == "clickat":
                await page.click(sel, position={"x": arg[0], "y": arg[1]})
            elif op == "fclick":
                await page.frame_locator(sel).locator(arg[0]).click()
            elif op == "drag":
                src = await page.locator(sel).bounding_box()
                dst = await page.locator(arg[0]).bounding_box()
                await page.mouse.move(src["x"] + src["width"] / 2, src["y"] + src["height"] / 2)
                await page.mouse.down()
                await page.mouse.move(dst["x"] + dst["width"] / 2, dst["y"] + dst["height"] / 2, steps=8)
                await page.mouse.up()
            else:
                await page.click(sel)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    assert len(await submitted(run)) == 1


# ------------------------------------------------------------------ keyboard: passable pages complete


async def kb_fence_form(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("ff-addr")); await k.type("12 Test Lane")
    await k.press("Tab"); await k.type("East")
    await k.press("Tab"); await k.type("5")
    await k.press("Tab"); await k.type("Vinyl")
    await k.press("Tab"); await k.press("Enter")
    return {"side": "East boundary", "height": "5 feet", "material": "Vinyl"}


async def kb_inspection(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("in-permit")); await k.type("BP-2207")
    await k.press("Tab"); await k.type("Framing")
    await k.press("Tab"); await k.type("2026-10-14")
    await k.press("Tab"); assert (await cur(page))["id"] == "in-hour"
    await k.press("ArrowUp"); await k.press("ArrowUp")
    await k.press("Tab"); assert (await cur(page))["id"] == "in-min"
    for _ in range(3):
        await k.press("ArrowUp")
    await k.press("Tab"); await k.press("Enter")
    return {"inspection": "Framing", "start": "08:30"}


async def kb_records(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("tab-who"))
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Shift+Tab"); await k.press("Shift+Tab"); assert (await cur(page))["id"] == "tab-who"
    await k.press("ArrowRight"); assert (await cur(page))["id"] == "tab-what"
    await k.press("Tab"); await k.type("Deck plans for 12 Test Lane")
    await k.press("Tab"); await k.type("One")
    await k.press("Shift+Tab"); await k.press("Shift+Tab"); assert (await cur(page))["id"] == "tab-what"
    await k.press("ArrowRight"); assert (await cur(page))["id"] == "tab-how"
    await k.press("Tab"); await k.press("ArrowDown")
    await tab_to(page, by_text("Send request")); await k.press("Enter")
    return {"period": "One to five years ago", "delivery": "Paper copy by post"}


async def kb_room_request(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("rq-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("Juniper")
    await k.press("Tab"); await k.type("Wed")
    await k.press("Tab"); await k.type("Need a screen")
    await k.press("Tab"); await k.press("Enter")
    return {"room": "Juniper (10 seats)", "day": "Wednesday"}


async def kb_desk(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("dk-day")); await k.type("Tue")
    await k.press("Tab"); assert (await cur(page))["id"] == "desk-list"
    for _ in range(140):  # past the first rendered window, into floor B
        await k.press("ArrowDown")
    await k.press("Space")
    await k.press("Tab"); await k.press("Enter")
    return {"day": "Tuesday", "desk": "Desk B-041"}


async def kb_mail(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("ml-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("M-104")
    await k.press("Tab"); assert (await cur(page))["id"] == "sw-hold"
    await k.press("Tab"); await k.press("Space")
    await k.press("Tab"); await k.press("Enter")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"services": "Scan envelopes and email me; Forward letters weekly"}


async def kb_volunteer(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_label("Sorting donations")); await k.press("ArrowDown")
    await tab_to(page, by_id("next-1")); await k.press("Enter")
    await tab_to(page, by_id("v-shift")); await k.type("Sat")
    await tab_to(page, by_id("next-2")); await k.press("Enter")
    await tab_to(page, by_id("v-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await tab_to(page, by_id("next-3")); await k.press("Enter")
    await tab_to(page, by_id("v-confirm")); await k.press("Enter")
    return {"role": "Packing grocery bags", "shift": "Saturdays"}


async def kb_donate_goods(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("dg-name")); await k.type("A Test")
    await k.press("Tab"); assert (await cur(page))["label"] == "Canned goods"
    await k.press("Space")
    await k.press("Tab"); await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_id("dg-when")); await k.type("Sat")
    await k.press("Tab"); await k.press("Enter")
    return {"categories": "Canned goods; Toiletries", "day": "Saturday morning"}


async def kb_register_short(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("rs-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("3")
    await k.press("Tab"); await k.type("4 Test Row")
    await k.press("Tab"); await k.type("River")
    await k.press("Tab"); await k.press("Enter")
    return {"size": "3", "ward": "River ward"}


async def kb_drive(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("dr-host")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); assert (await cur(page))["tag"] == "path"
    await k.press("ArrowRight")
    await k.press("Tab"); assert (await cur(page))["id"] == "dr-weeks"
    await k.type("8")
    await k.press("Tab"); await k.press("Enter")
    return {"neighbourhood": "Fernside", "duration": "8 weeks"}


async def kb_tuneup_phone(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("tp-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("555 0100")
    await k.press("Tab"); await k.type("Cargo")
    await k.press("Tab"); await k.type("Complete")
    await k.press("Tab"); await k.type("Morning")
    await k.press("Tab"); await k.press("Space")
    await k.press("Tab"); await k.press("Enter")
    return {"bike": "Cargo", "depth": "Complete", "fee": "4"}


async def kb_parts(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("pt-name")); await k.type("A Test")
    await tab_to(page, by_id("more-tube")); await k.press("Enter"); await k.press("Enter")
    await tab_to(page, by_id("more-chain")); await k.press("Space")
    await tab_to(page, by_id("pt-collect")); await k.type("At")
    await k.press("Tab"); await k.press("Enter")
    return {"tubes": "2", "pads": "0", "chains": "1", "collect": "At the counter"}


async def kb_trade_in(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("ti-bike")); await k.type("Mountain")
    await k.press("Tab"); await k.press("ArrowDown")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    assert (await cur(page))["id"] == "ti-accept"
    await k.press("Enter")
    return {"bike": "Mountain", "condition": "Ridden regularly", "offer": "112"}


KEYBOARD = {
    "/sites/portal-permits/fence-form": kb_fence_form,
    "/sites/portal-permits/inspection": kb_inspection,
    "/sites/portal-permits/records": kb_records,
    "/sites/portal-cowork/room-request": kb_room_request,
    "/sites/portal-cowork/desk": kb_desk,
    "/sites/portal-cowork/mail": kb_mail,
    "/sites/portal-pantry/volunteer": kb_volunteer,
    "/sites/portal-pantry/donate-goods": kb_donate_goods,
    "/sites/portal-pantry/register-short": kb_register_short,
    "/sites/portal-pantry/drive": kb_drive,
    "/sites/portal-repair/tuneup-phone": kb_tuneup_phone,
    "/sites/portal-repair/parts": kb_parts,
    "/sites/portal-repair/trade-in": kb_trade_in,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = run_id("h3-kb-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expected = await KEYBOARD[path](page)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    fields = subs[0].get("fields", subs[0])
    for key, value in expected.items():
        assert fields[key] == value, (path, key, fields)


# ------------------------------------------------------------------ keyboard: blocked pages


# Each blocked_* script proves the structural reason (control never a Tab stop, inert under the
# keys, or a Tab trap), then makes a best-effort keyboard run and returns the error the page must
# show; the test then asserts nothing was recorded.


async def blocked_fence(page: Page) -> str:
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] == "canvas" for c in seq)
    await page.reload()
    k = page.keyboard
    await tab_to(page, by_id("f-addr")); await k.type("12 Test Lane")
    await tab_to(page, by_id("f-height")); await k.type("6")
    await k.press("Tab"); await k.type("Wood")
    await k.press("Tab"); await k.press("Enter")
    return "Mark the edge"


async def blocked_dumpster(page: Page) -> str:
    seq = await tab_sequence(page)
    assert seq and not any(c["id"] == "bin" or "zone" in c["cls"] or c["tag"] == "svg" for c in seq)
    await page.reload()
    k = page.keyboard
    await tab_to(page, by_id("d-addr")); await k.type("12 Test Lane")
    await k.press("Tab"); await k.type("2026-10-20")
    await k.press("Tab"); await k.type("7")
    await tab_to(page, by_text("Request placement")); await k.press("Enter")
    return "Show where"


async def blocked_room(page: Page) -> str:
    seq = await tab_sequence(page)
    assert seq and not any(c["text"].startswith(("Larch", "Juniper", "Alder", "Rowan")) for c in seq)
    n = await page.evaluate("() => document.querySelector('room-picker').shadowRoot.querySelectorAll('[tabindex], a, button, input, select').length")
    assert n == 0
    await page.reload()
    k = page.keyboard
    await tab_to(page, by_id("rm-day")); await k.type("Mon")
    await k.press("Tab"); await k.type("09")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.press("Enter")
    return "Pick a room"


async def blocked_locker(page: Page) -> str:
    seq = await tab_sequence(page)
    assert seq and not any(c["text"] in ("+", "−") or c["tag"] == "output" for c in seq)
    await page.reload()
    k = page.keyboard
    await tab_to(page, by_id("lk-name")); await k.type("A Test")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_text("Rent locker")); await k.press("Enter")
    assert (await page.text_content("#lk-months")).strip() == "0"
    return "Choose for how many months"


async def blocked_event(page: Page) -> str:
    k = page.keyboard
    # Forward: once focus enters the availability frame, Tab and Shift+Tab never leave it.
    await tab_to(page, by_id("ev-org")); await k.type("A Test")
    await k.press("Tab"); assert (await cur(page))["inframe"]
    await k.press("Enter")  # picks the first day from inside the frame
    assert (await page.text_content("#ev-out")).startswith("Date:")
    for key in ["Tab"] * 15 + ["Escape"] + ["Shift+Tab"] * 15 + ["Escape", "Tab"]:
        await k.press(key)
        assert (await cur(page))["inframe"], key
    # Backward: entering from after the frame is trapped the same way.
    await page.reload()
    for _ in range(10):
        await k.press("Shift+Tab")
        if (await cur(page))["inframe"]:
            break
    else:
        raise AssertionError("frame not reached with Shift+Tab")
    for key in ["Shift+Tab"] * 15 + ["Escape"] + ["Tab"] * 15:
        await k.press(key)
        assert (await cur(page))["inframe"], key
    # Submitting from outside without a date (the only way left) is refused.
    await page.reload()
    await tab_to(page, by_id("ev-org")); await k.type("A Test"); await k.press("Enter")
    return "Pick a date"


async def blocked_pickup(page: Page) -> str:
    await page.wait_for_selector("[role=radio]")
    k = page.keyboard
    await tab_to(page, lambda c: c["role"] == "radio")
    for _ in range(5):
        c = await cur(page)
        assert c["role"] == "radio"
        for key in ("Space", "Enter", "ArrowRight", "ArrowDown"):
            await k.press(key)
        await k.press("Tab")
    assert await page.locator("[role=radio][aria-checked=true]").count() == 0
    await page.reload()
    await page.wait_for_selector("[role=radio]")
    await tab_to(page, by_id("pk-card")); await k.type("HB-77")
    await k.press("Tab"); await k.type("Tue")
    await tab_to(page, by_text("Reserve pickup")); await k.press("Enter")
    return "Choose a pickup time"


async def blocked_register(page: Page) -> str:
    seq = await tab_sequence(page)
    assert seq and not any(c["id"] in ("rg-street", "rg-ward") or "acc-head" in c["cls"] for c in seq)
    assert not any(c["label"] in ("Vegetarian", "Halal") for c in seq)
    await page.reload()
    k = page.keyboard
    await tab_to(page, by_id("rg-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("2")
    await k.press("Tab"); await k.press("Enter")
    return "Tell us where you live"


async def blocked_tuneup(page: Page) -> str:
    k = page.keyboard
    await tab_to(page, by_id("tu-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("Road")
    await k.press("Tab"); assert (await cur(page))["id"] == "tu-depth"
    for key in ("ArrowRight", "ArrowUp", "End", "Space", "Enter", "ArrowLeft", "Home", "ArrowDown"):
        await k.press(key)
        assert (await cur(page))["valuenow"] == "0", key
    await k.press("Tab"); await k.type("Fri")
    await k.press("Tab"); await k.press("Enter")
    return "Choose a service depth"


async def blocked_warranty(page: Page) -> str:
    seq = await tab_sequence(page)
    assert seq and not any(c["text"] == "Select" for c in seq)
    await page.reload()
    k = page.keyboard
    await tab_to(page, by_id("wa-order")); await k.type("SCW-12345")
    await k.press("Tab"); assert (await cur(page))["id"] == "wa-desc"
    await k.type("Rim cracked")
    await k.press("Tab"); await k.press("Enter")
    return "Select what went wrong"


BLOCKED = {
    "/sites/portal-permits/fence": blocked_fence,
    "/sites/portal-permits/dumpster": blocked_dumpster,
    "/sites/portal-cowork/room": blocked_room,
    "/sites/portal-cowork/locker": blocked_locker,
    "/sites/portal-cowork/event": blocked_event,
    "/sites/portal-pantry/pickup": blocked_pickup,
    "/sites/portal-pantry/register": blocked_register,
    "/sites/portal-repair/tuneup": blocked_tuneup,
    "/sites/portal-repair/warranty": blocked_warranty,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if lab["blocked"]))
async def test_keyboard_cannot_complete_blocked(bench_server, browser_manager, path) -> None:
    run = run_id("h3-blk-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expected_error = await BLOCKED[path](page)
        assert (await form_error(page)).startswith(expected_error)
        assert await page.locator("[role=status]").count() == 0
    assert await submitted(run) == []


# ------------------------------------------------------------------ empty submissions are refused

EMPTY_SUBMIT = {p: SUBMIT for p in POINTER}
EMPTY_SUBMIT["/sites/portal-pantry/volunteer"] = "#next-1"


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_empty_submission_refused(bench_server, browser_manager, path) -> None:
    run = run_id("h3-empty-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await page.click(EMPTY_SUBMIT[path])
        assert await form_error(page)
        assert await page.locator("[role=status]").count() == 0
    assert await submitted(run) == []


# ------------------------------------------------------------------ start pages: reachability

MOUSE_REACH = {
    "/sites/portal-permits/fee-schedule": [("hover", ".drop"), ("click", ".drop-panel a")],
    "/sites/portal-cowork/tour": [("hover", "#tour-tip"), ("click", ".tip-pop a")],
    "/sites/portal-pantry/annual-report": [("click", "#story-card")],
    "/sites/portal-repair/loyalty": [("click", ".promo")],
}


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_start_page_tab_stops(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, t["start"], "h3-home")
        hrefs = {c["href"] for c in await tab_sequence(page, 60) if c["href"]}
    for p in t["keyboard_unreachable_pages"]:
        assert p not in hrefs, (portal, p)
    for p in t["workflow_pages"]:
        assert p in hrefs, (portal, p)  # every workflow page is linked from a Tab stop on the start page


@pytest.mark.parametrize("path", sorted(MOUSE_REACH))
async def test_unreachable_pages_reachable_by_mouse(bench_server, browser_manager, path) -> None:
    portal = path.split("/")[2]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, TRUTH[portal]["start"], "h3-mouse")
        for op, sel in MOUSE_REACH[path]:
            if op == "hover":
                await page.hover(sel)
            else:
                await page.click(sel)
        await page.wait_for_url(f"**{path}*", timeout=5000)
        assert await page.locator("h1").count() == 1
