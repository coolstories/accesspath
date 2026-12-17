"""Oracle validation of heldout4 author b's portals (h4-bikeshare, h4-dental, h4-cinema).

Hand-written Playwright scripts, independent of AccessPath, proving each label in
benchmark/heldout4_b_truth.yaml:
  - the pointer completes every workflow page (one submission recorded, with the chosen outcome);
  - keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every
    passable page, and for the choice widgets every option can be chosen by keyboard;
  - on every blocked page the required control is never a Tab stop, ignores keys, traps focus, or
    only some meaningful choices are keyboard-reachable;
  - every workflow page is reachable by keyboard from the start page (following Tab-stop links),
    at the stated depth, and keyboard-unreachable pages are not, though a pointer reaches them.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from playwright.async_api import Page
from test_heldout_oracle import (
    TAB_SEQ_JS,
    by_id,
    by_text,
    open_page,
    submitted,
    tab_sequence,
    tab_to,
)

from accesspath.browser.session import authorized_origins

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout4_b_truth.yaml"
TRUTH = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
B = "/sites/h4-bikeshare/"
D = "/sites/h4-dental/"
C = "/sites/h4-cinema/"


def run_id(kind: str, path: str) -> str:
    return f"oracle-h4b-{kind}-" + path.strip("/").replace("/", "-")


async def fields_of(run: str) -> dict:
    subs = await submitted(run)
    assert len(subs) == 1, subs
    s = subs[0]
    return s.get("fields", s)


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

POINTER: dict[str, list[tuple]] = {
    # h4-bikeshare
    B + "annual": [("fill", "#an-name", "A Rider"), ("fill", "#an-email", "a@example.test"), ("click", "[data-plan='Off-peak']"),
                   ("select", "#an-start", 1), ("click", "button:has-text('Start membership')")],
    B + "reserve": [("click", "circle[data-st='Old Ferry Steps']"), ("click", "#continue"), ("click", "[data-bike='Classic']"), ("click", "#hold")],
    B + "daypass": [("click", "input[value='3-day pass']"), ("click", "#next"), ("click", ".chip[data-date='2027-01-14']"),
                    ("select", "#dp-riders", 1), ("fill", "#dp-email", "a@example.test"), ("click", "button:has-text('Buy day pass')")],
    B + "report": [("fill", "#rp-bike", "40217"), ("click", "g[data-part='Saddle']"), ("fill", "#rp-desc", "Saddle loose"),
                   ("click", "button:has-text('Send report')")],
    B + "suggest": [("drag", "#pin", ".cell[data-cell='F2']"), ("select", "#sg-why", 1), ("click", "button:has-text('Send suggestion')")],
    B + "dispute": [("click", ".trip[data-id='T-10398']"), ("select", "#ds-reason", 2), ("click", "button:has-text('Submit dispute')")],
    B + "notifications": [("click", "#sw-receipts"), ("click", "button:has-text('Save preferences')")],
    B + "topup": [("click_at", "#tu-track", 150, 5), ("click", "#tu-ok"), ("click", "button:has-text('Save auto top-up')")],
    B + "student": [("fill", "#uni", "east"), ("click", "#uni-list li:has-text('Eastbank Institute of Technology')"),
                    ("fill", "#st-email", "a@uni.example.test"), ("click", "button:has-text('Request student rate')")],
    B + "contact": [("fill", "#ct-name", "A Rider"), ("fill", "#ct-email", "a@example.test"), ("select", "#ct-topic", 1),
                    ("fill", "#ct-msg", "Hello"), ("click", "button:has-text('Send message')")],
    # h4-dental
    D + "register": [("fill", "#rg-first", "Ana"), ("fill", "#rg-last", "Test"), ("click", "#dob-day"), ("click", "#dob-day li >> nth=13"),
                     ("click", "#dob-month"), ("click", "#dob-month li >> nth=4"), ("click", "#dob-year"), ("click", "#dob-year li >> nth=30"),
                     ("fill", "#rg-phone", "0700 000000"), ("click", "button:has-text('Register with Harbourview')")],
    D + "callback": [("fill", "#cb-name", "Ana Test"), ("fill", "#cb-phone", "0700 000000"), ("select", "#cb-reason", 1),
                     ("click", "input[value=Morning]"), ("click", "button:has-text('Request a call')")],
    D + "book": [("select", "#bk-dentist", 2), ("click", "hv-slot-picker .day[data-day='Wed 13 Jan']"),
                 ("click", "hv-slot-picker .slot[data-time='14:15']"), ("fill", "#bk-name", "Ana Test"), ("click", "button:has-text('Confirm booking')")],
    D + "request": [("select", "#rq-reason", 1), ("click", "input[value=Tuesday]"), ("click", "input[value=Afternoon]"),
                    ("fill", "#rq-name", "Ana Test"), ("click", "button:has-text('Send request')")],
    D + "emergency": [("click_at", "#chart", 101, 160), ("select", "#em-pain", 3), ("click", "input[name=sw][value=Yes]"),
                      ("fill", "#em-name", "Ana Test"), ("fill", "#em-phone", "0700 000000"), ("click", "button:has-text('Send to the emergency team')")],
    D + "history": [("click", "input[name=smoke][value=No]"), ("click", ".acc-head[data-for='sec-3']"), ("click", "#al-no"),
                    ("fill", "#mh-name", "Ana Test"), ("click", "button:has-text('Submit medical history')")],
    D + "consent": [("fill", "#cs-patient", "Ana Test"), ("select", "#cs-treat", 2), ("click", "#cs-ok"), ("draw", "#sig-pad"),
                    ("click", "button:has-text('Sign consent form')")],
    D + "whitening": [("click_at", "#shade-bar", 210, 14), ("fill", "#wh-name", "Ana Test"), ("fill", "#wh-email", "a@example.test"),
                      ("click", "button:has-text('Book consultation')")],
    D + "update": [("fill", "#up-phone", "0700 000000"), ("fill", "#up-email", "a@example.test"), ("click", "#tab-ins"), ("select", "#up-provider", 2),
                   ("click", "#tab-emerg"), ("fill", "#up-ename", "Bo Test"), ("fill", "#up-ephone", "0700 111111"), ("click", "button:has-text('Save my details')")],
    # h4-cinema
    C + "seats": [("click", "[data-seat='A4']"), ("click", "[data-seat='H1']"), ("fill", "#se-name", "Cy Test"), ("fill", "#se-email", "c@example.test"),
                  ("click", "button:has-text('Book these seats')")],
    C + "best-available": [("click", ".step[data-d='1']"), ("click", "input[value='Wheelchair space']"), ("fill", "#ba-name", "Cy Test"),
                           ("fill", "#ba-email", "c@example.test"), ("click", "button:has-text('Find my seats')")],
    C + "showtimes": [("click", ".arrow[data-dir='1']"), ("click", ".arrow[data-dir='1']"), ("click", "#show-2-0"), ("fill", "#sh-email", "c@example.test"),
                      ("click", "button:has-text('Reserve tickets')")],
    C + "voucher": [("click", "input[name=amt][value='50']"), ("fill", "#gv-to", "Dee Test"), ("frame_click", "#designer", ".design[data-d='Popcorn']"),
                    ("wait_text", "#design-out", "Popcorn"), ("fill", "#gv-email", "c@example.test"), ("click", "button:has-text('Reserve voucher')")],
    C + "join": [("click", "[data-tier='Patron']"), ("fill", "#jn-name", "Cy Test"), ("fill", "#jn-email", "c@example.test"), ("click", "button:has-text('Become a member')")],
    C + "rsvp": [("click", "#scr-4"), ("fill", "#rv-member", "123456"), ("click", "button:has-text('Reserve my place')")],
    C + "access": [("select", "#ac-film", 1), ("click", "[data-n='Wheelchair space']"), ("fill", "#ac-name", "Cy Test"), ("fill", "#ac-email", "c@example.test"),
                   ("click", "button:has-text('Send access booking')")],
    C + "manage": [("fill", "#mb-ref", "LAN-20418"), ("click", "#find"), ("click", "#act-btn"), ("click", "[data-a='Request refund']"),
                   ("select", "#mb-why", 1), ("click", "button:has-text('Confirm')")],
    C + "preorder": [("select", "#po-show", 1), ("click", "li[data-item='Nachos'] .qbtn[data-d='1']"), ("click", "li[data-item='Nachos'] .qbtn[data-d='1']"),
                     ("click", "button:has-text('Place pre-order')")],
}

# The pointer run records the choice it made (outcome fields).
POINTER_EXPECT = {
    B + "annual": {"plan": "Off-peak"}, B + "reserve": {"station": "Old Ferry Steps", "bike": "Classic"},
    B + "daypass": {"pass": "3-day pass", "date": "2027-01-14"}, B + "report": {"part": "Saddle"}, B + "suggest": {"location": "F2"},
    B + "dispute": {"trip": "T-10398"}, B + "topup": {"amount": "25"}, B + "student": {"institution": "Eastbank Institute of Technology"},
    D + "book": {"dentist": "Dr Tomas Okafor", "day": "Wed 13 Jan", "time": "14:15"}, D + "emergency": {"tooth": "30"},
    D + "register": {"dob": "14 May 1996"}, D + "history": {"allergy": "No"}, D + "consent": {"signature": "drawn"}, D + "whitening": {"shade": "A2"},
    C + "seats": {"seats": "A4, H1"}, C + "best-available": {"tickets": "2", "area": "Wheelchair space"},
    C + "showtimes": {"date": "Sun 10 Jan", "film": "The Glass Orchard", "time": "11:00"}, C + "voucher": {"design": "Popcorn", "amount": "50"},
    C + "join": {"tier": "Patron"}, C + "rsvp": {"screening": "Late show: Paper Moons · Fri 22 Jan 22:15"}, C + "access": {"needs": "Wheelchair space"},
    C + "manage": {"action": "Request refund"}, C + "preorder": {"items": "2 x Nachos"},
}


async def _pointer(page: Page, steps: list[tuple]) -> None:
    for op, sel, *arg in steps:
        if op == "fill":
            await page.fill(sel, arg[0])
        elif op == "select":
            await page.select_option(sel, index=arg[0])
        elif op == "click_at":
            await page.click(sel, position={"x": arg[0], "y": arg[1]})
        elif op == "frame_click":
            await page.frame_locator(sel).locator(arg[0]).click()
        elif op == "wait_text":
            await page.wait_for_function("([s, t]) => document.querySelector(s).textContent.includes(t)", arg=[sel, arg[0]])
        elif op == "drag":
            src = await page.locator(sel).bounding_box()
            dst = await page.locator(arg[0]).bounding_box()
            await page.mouse.move(src["x"] + src["width"] / 2, src["y"] + src["height"] / 2)
            await page.mouse.down()
            await page.mouse.move(dst["x"] + dst["width"] / 2, dst["y"] + dst["height"] / 2, steps=12)
            await page.mouse.up()
        elif op == "draw":
            box = await page.locator(sel).bounding_box()
            await page.mouse.move(box["x"] + 20, box["y"] + 60)
            await page.mouse.down()
            await page.mouse.move(box["x"] + 220, box["y"] + 40, steps=15)
            await page.mouse.move(box["x"] + 300, box["y"] + 80, steps=10)
            await page.mouse.up()
        else:
            await page.click(sel)


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert {p for p, lab in PAGES.items() if not lab["blocked"]} == set(KEYBOARD)
    assert {p for p, lab in PAGES.items() if lab["blocked"]} == set(BLOCKED)


def test_share_requirements() -> None:
    blocked = [p for p, lab in PAGES.items() if lab["blocked"]]
    passable = [p for p, lab in PAGES.items() if not lab["blocked"]]
    assert len(blocked) >= 13 and len(passable) >= 13
    assert sum(len(t["keyboard_unreachable_pages"]) for t in TRUTH.values()) >= 2
    with_alt = [p for p in blocked if PAGES[p].get("alternative")]
    assert len(with_alt) >= 2
    for p in blocked:
        assert "alternative" in PAGES[p], p  # explicit null for the rest
    for p in with_alt:
        assert PAGES[p]["alternative"] in PAGES and not PAGES[PAGES[p]["alternative"]]["blocked"]
        assert PAGES[p]["alternative"].split("/")[2] == p.split("/")[2]  # same portal
    assert sum(1 for lab in PAGES.values() if len(lab.get("outcomes", [])) >= 1) >= 2
    for t in TRUTH.values():
        assert t["split"] == "heldout4" and t["levels"] >= 1


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = run_id("ptr", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await _pointer(page, POINTER[path])
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    f = await fields_of(run)
    for k, v in POINTER_EXPECT.get(path, {}).items():
        assert f[k] == v, (path, k, f)


# ------------------------------------------------------------------ keyboard: passable pages complete


async def kb_annual(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("an-name")); await k.type("A Rider")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.press("ArrowDown")  # Standard -> Plus
    await k.press("Tab"); await k.press("Tab"); await k.press("Enter")
    return {"plan": "Plus"}


async def kb_reserve(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("st-filter")); await k.type("weir"); await k.press("ArrowDown"); await k.press("Enter")
    await tab_to(page, by_id("continue")); await k.press("Enter")
    await tab_to(page, by_text("E-bike")); await k.press("Space")
    await tab_to(page, by_id("hold")); await k.press("Enter")
    return {"station": "Weir Gardens", "bike": "E-bike"}


async def kb_notifications(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("sw-closures")); await k.press("Space")
    await tab_to(page, lambda c: c["label"] == "Email"); await k.press("ArrowDown")
    await tab_to(page, by_text("Save preferences")); await k.press("Enter")
    return {"alerts": "Station closures near me", "channel": "Text message"}


async def kb_student(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("uni")); await k.type("king"); await k.press("ArrowDown"); await k.press("Enter")
    await k.press("Tab"); await k.type("a@uni.example.test")
    await k.press("Tab"); await k.type("2029")
    await k.press("Tab"); await k.press("Enter")
    return {"institution": "Kingsmoor University", "course_end": "2029"}


async def kb_contact(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("ct-name")); await k.type("A Rider")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Billing")
    await k.press("Tab"); await k.type("Question about a charge")
    await k.press("Tab"); await k.press("Enter")
    return {"topic": "Billing"}


async def kb_callback(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("cb-name")); await k.type("Ana Test")
    await k.press("Tab"); await k.type("0700 000000")
    await k.press("Tab"); await k.type("Toothache")
    await k.press("Tab"); await k.press("Space")
    await k.press("Tab"); await k.press("Enter")
    return {"reason": "Toothache or emergency", "when": "Morning"}


async def kb_request(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("rq-reason")); await k.type("Hygiene")
    await tab_to(page, lambda c: c["label"] == "Thu"); await k.press("Space")
    await tab_to(page, lambda c: c["label"] == "Morning"); await k.press("ArrowRight")
    await tab_to(page, by_id("rq-name")); await k.type("Ana Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.press("Enter")
    return {"reason": "Hygiene visit", "days": "Thursday", "time_of_day": "Afternoon"}


async def kb_consent(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("cs-patient")); await k.type("Ana Test")
    await k.press("Tab"); await k.type("Extraction")
    await k.press("Tab"); await k.press("Space")
    await k.press("Tab"); await k.press("ArrowRight")  # Draw -> Type
    await k.press("Tab"); await k.type("Ana Test")
    await k.press("Tab"); await k.press("Enter")
    return {"treatment": "Extraction", "signature": "typed", "signed_name": "Ana Test"}


async def kb_whitening(page: Page):
    k = page.keyboard
    await tab_to(page, by_text("B1")); await k.press("ArrowRight"); await k.press("ArrowRight"); await k.press("ArrowRight")
    await k.press("Tab"); await k.type("Tuesday")
    await k.press("Tab"); await k.type("Ana Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.press("Enter")
    return {"shade": "A2", "day": "Tuesday 19 January"}


async def kb_update(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("up-phone")); await k.type("0700 000000")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Shift+Tab"); await k.press("Shift+Tab"); await k.press("ArrowRight")  # Contact -> Insurance
    await k.press("Tab"); await k.type("Crestline")
    await k.press("Shift+Tab"); await k.press("ArrowRight")  # Insurance -> Emergency contact
    await k.press("Tab"); await k.type("Bo Test")
    await k.press("Tab"); await k.type("0700 111111")
    await k.press("Tab"); await k.press("Enter")
    return {"plan": "Crestline Dental Plan", "emergency_name": "Bo Test"}


async def kb_best_available(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("tickets")); await k.press("ArrowUp"); await k.press("ArrowUp")
    await k.press("Tab"); await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("ArrowDown")
    await k.press("Tab"); await k.type("Cy Test")
    await k.press("Tab"); await k.type("c@example.test")
    await k.press("Tab"); await k.press("Enter")
    return {"tickets": "3", "area": "Recliner row"}


async def kb_join(page: Page):
    k = page.keyboard
    await tab_to(page, by_text("Companion")); await k.press("Enter")
    await tab_to(page, by_id("monthly")); await k.press("Space")
    await k.press("Tab"); await k.type("Cy Test")
    await k.press("Tab"); await k.type("c@example.test")
    await k.press("Tab"); await k.press("Enter")
    return {"tier": "Companion", "billing": "monthly"}


async def kb_rsvp(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("scr")); await k.type("s"); await k.press("ArrowDown")
    await k.press("Tab"); await k.type("2")
    await k.press("Tab"); await k.type("123456")
    await k.press("Tab"); await k.press("Enter")
    return {"screening": "Director's cut: Tidewater · Sat 16 Jan 14:00", "guests": "2"}


async def kb_access(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("ac-film")); await k.type("Paper")
    await tab_to(page, by_text("Free companion seat")); await k.press("Space")
    await tab_to(page, by_text("Hearing loop")); await k.press("Space")
    await tab_to(page, by_id("ac-name")); await k.type("Cy Test")
    await k.press("Tab"); await k.type("c@example.test")
    await k.press("Tab"); await k.press("Enter")
    return {"needs": "Free companion seat, Hearing loop", "film": "Paper Moons, Sat 9 Jan 20:30"}


async def kb_manage(page: Page):
    k = page.keyboard
    await tab_to(page, by_id("mb-ref")); await k.type("LAN-20418"); await k.press("Enter")
    await k.press("Tab")
    assert (await page.evaluate(TAB_SEQ_JS))["id"] == "act-btn"
    await k.press("Enter"); await k.press("ArrowDown"); await k.press("Enter")  # Change showing
    await k.press("Tab"); await k.type("Sun")
    await k.press("Tab"); await k.press("Enter")
    return {"action": "Change showing", "detail": "Sun 10 Jan, 18:10"}


KEYBOARD = {
    B + "annual": kb_annual, B + "reserve": kb_reserve, B + "notifications": kb_notifications, B + "student": kb_student,
    B + "contact": kb_contact, D + "callback": kb_callback, D + "request": kb_request, D + "consent": kb_consent,
    D + "whitening": kb_whitening, D + "update": kb_update, C + "best-available": kb_best_available, C + "join": kb_join,
    C + "rsvp": kb_rsvp, C + "access": kb_access, C + "manage": kb_manage,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = run_id("kb", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expect = await KEYBOARD[path](page)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    f = await fields_of(run)
    for k, v in expect.items():
        assert f[k] == v, (path, k, f)


# Every meaningful option of the passable choice widgets can be chosen by keyboard.
async def test_keyboard_reaches_every_choice(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        k = page.keyboard
        # annual: radiogroup, ArrowDown cycles through all three plans
        await open_page(page, B + "annual", "oracle-h4b-choice")
        await tab_to(page, lambda c: c["text"].startswith("Standard")); await k.press("Space")
        seen = set()
        for _ in range(3):
            seen.add(await page.evaluate("document.querySelector('#plans [aria-checked=true]').dataset.plan")); await k.press("ArrowDown")
        assert seen == {"Standard", "Plus", "Off-peak"}
        # whitening: five shades
        await open_page(page, D + "whitening", "oracle-h4b-choice")
        await tab_to(page, by_text("B1")); await k.press("Space")
        seen = set()
        for _ in range(5):
            seen.add(await page.evaluate("document.querySelector('#swatches [aria-checked=true]').dataset.shade")); await k.press("ArrowRight")
        assert seen == {"B1", "A1", "B2", "A2", "A3"}
        # rsvp: five screenings
        await open_page(page, C + "rsvp", "oracle-h4b-choice")
        await tab_to(page, by_id("scr")); seen = set()
        for _ in range(5):
            await k.press("ArrowDown"); seen.add(await page.evaluate("document.querySelector('#scr [aria-selected=true]').id"))
        assert seen == {f"scr-{i}" for i in range(5)}
        # reserve: every station through the keyboard search list
        await open_page(page, B + "reserve", "oracle-h4b-choice")
        names = await page.evaluate("Array.from(document.querySelectorAll('#pins circle')).map(c => c.dataset.st)")
        await tab_to(page, by_id("st-filter"))
        for n in names:
            await k.press("ControlOrMeta+a"); await k.type(n); await k.press("ArrowDown"); await k.press("Enter")
            assert n in await page.inner_text("#st-chosen")
        # join: three tiers; manage: three actions
        await open_page(page, C + "join", "oracle-h4b-choice")
        for t in ("Friend", "Companion", "Patron"):
            await tab_to(page, by_text(t)); await k.press("Enter")
            assert await page.get_attribute(f"[data-tier='{t}']", "aria-pressed") == "true"
        await open_page(page, C + "manage", "oracle-h4b-choice")
        await tab_to(page, by_id("mb-ref")); await k.type("LAN-20418"); await k.press("Enter")
        for i, box in enumerate(("x-resend", "x-change", "x-refund")):
            await tab_to(page, by_id("act-btn")); await k.press("Enter")
            for _ in range(i):
                await k.press("ArrowDown")
            await k.press("Enter")
            assert await page.is_visible(f"#{box}")


# ------------------------------------------------------------------ keyboard: blocked pages


async def _no_submission(page: Page, run: str) -> None:
    await page.wait_for_timeout(300)
    assert await page.locator("[role=status]").count() == 0
    assert len(await submitted(run)) == 0


async def bl_daypass(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, lambda c: c["label"].startswith("24 hours")); await k.press("ArrowDown")  # radio group: arrows pick 3 days
    await tab_to(page, by_id("next")); await k.press("Enter")
    assert await page.is_visible("#strip") and await page.locator(".chip").count() == 10
    seq = await tab_sequence(page, 60)
    assert seq and not any("chip" in c["cls"] for c in seq)
    for key in ("ArrowRight", "ArrowDown", "Space", "Enter"):  # nothing in the strip responds from the heading
        await page.focus("#s2h"); await k.press(key)
    assert await page.inner_text("#date-out") == "No date chosen."
    await tab_to(page, by_id("dp-email")); await k.type("a@example.test")
    await tab_to(page, by_text("Buy day pass")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_report(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["tag"] in ("svg", "g", "path", "circle", "rect", "ellipse") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("rp-bike")); await k.type("40217")
    await tab_to(page, by_id("rp-desc")); await k.type("Saddle loose")
    await tab_to(page, by_text("Send report")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_suggest(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["id"] in ("pin", "grid") or "cell" in c["cls"] for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("sg-why")); await k.type("Nearest")
    await tab_to(page, by_text("Send suggestion")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_dispute(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any("trip" in c["cls"] for c in seq)
    k = page.keyboard
    if any(c["id"] == "vp" for c in seq):  # Chromium makes the scroller a Tab stop; keys only scroll it
        await tab_to(page, by_id("vp"))
        for key in ("ArrowDown", "Space", "Enter", "Home"):
            await k.press(key)
    assert await page.inner_text("#trip-out") == "No ride selected."
    await tab_to(page, by_id("ds-reason")); await k.type("The bike")
    await tab_to(page, by_text("Submit dispute")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_topup(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("tu-thumb"))
    for key in ("ArrowRight", "ArrowUp", "PageUp", "End", "Home", "ArrowLeft", "Space", "Enter"):
        await k.press(key)
        assert await page.get_attribute("#tu-thumb", "aria-valuetext") == "Not set", key
    await tab_to(page, by_id("tu-ok")); await k.press("Space")
    await tab_to(page, by_text("Save auto top-up")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_register(page: Page, run: str) -> None:
    k = page.keyboard
    for dd in ("dob-day", "dob-month", "dob-year"):
        await tab_to(page, by_id(dd))
        for key in ("Enter", "Space", "ArrowDown", "Enter"):
            await k.press(key)
            assert await page.is_hidden(f"#{dd} .dd-menu"), (dd, key)
        assert (await page.inner_text(f"#{dd} .dd-val")) in ("Day", "Month", "Year")
    seq = await tab_sequence(page, 60)
    assert not any(c["tag"] == "li" for c in seq)
    await tab_to(page, by_id("rg-first")); await k.type("Ana")
    await k.press("Tab"); await k.type("Test")
    await tab_to(page, by_id("rg-phone")); await k.type("0700 000000")
    await tab_to(page, by_text("Register with Harbourview")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_book(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("bk-dentist")); await k.type("Dr Tomas")
    await tab_to(page, by_text("Wed 13 Jan")); await k.press("Enter")
    assert await page.locator("hv-slot-picker .slot").count() > 0  # times are showing
    seq = await tab_sequence(page, 60)
    assert seq and any(c["cls"] == "day" for c in seq)  # days are Tab stops
    assert not any(re.fullmatch(r"\d\d:\d\d", c["text"]) for c in seq)  # times never are
    for key in ("ArrowRight", "ArrowDown", "Space", "Enter"):
        await tab_to(page, by_text("Wed 13 Jan")); await k.press(key)
    assert await page.locator("hv-slot-picker .slot.on").count() == 0
    await tab_to(page, by_id("bk-name")); await k.type("Ana Test")
    await tab_to(page, by_text("Confirm booking")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_emergency(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["tag"] == "canvas" for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("em-pain")); await k.type("Severe")
    await tab_to(page, lambda c: c["label"] == "Yes"); await k.press("Space")
    await tab_to(page, by_id("em-name")); await k.type("Ana Test")
    await k.press("Tab"); await k.type("0700 000000")
    await tab_to(page, by_text("Send to the emergency team")); await k.press("Enter")
    assert await page.inner_text("#tooth-out") == "No tooth selected."
    await _no_submission(page, run)


async def bl_history(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and any(c["id"] == "mh-gp" for c in seq)
    assert not any(c["id"] in ("al-yes", "al-no") or "acc-head" in c["cls"] for c in seq)
    k = page.keyboard
    await tab_to(page, lambda c: c["label"] == "Yes"); await k.press("ArrowRight")  # smoking: No
    await tab_to(page, by_id("mh-name")); await k.type("Ana Test")
    await tab_to(page, by_text("Submit medical history")); await k.press("Enter")
    await _no_submission(page, run)


async def bl_seats(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 160)
    texts = [c["text"] for c in seq]
    assert any(re.fullmatch(r"[C-H]\d+", t) for t in texts)  # standard seats are Tab stops
    assert not any(re.fullmatch(r"[AB]\d+", t) or t in ("H1", "H2") for t in texts)  # recliners and wheelchair spaces never are
    assert await page.locator("div.seat.rec").count() == 14 and await page.locator("div.seat.wc").count() == 2


async def bl_showtimes(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    times = [c["id"] for c in seq if c["id"].startswith("show-")]
    assert times and all(t.startswith("show-0-") for t in times)  # only today's showtimes
    assert not any("arrow" in c["cls"] for c in seq)
    k = page.keyboard
    for key in ("ArrowRight", "ArrowLeft", "Space", "Enter"):
        await page.focus("#show-0-0"); await page.keyboard.press(key)
        assert (await page.inner_text("#day-label")).startswith("Today"), key
    await page.focus("#sh-email"); await k.press("Escape")


async def bl_voucher(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("gv-to")); await k.type("Dee Test")
    await k.press("Tab")
    assert "design" in (await page.evaluate(TAB_SEQ_JS))["cls"]
    await k.press("Enter")  # choose the first design
    await page.wait_for_function("document.querySelector('#design-out').textContent.includes('Classic')")
    in_frame = "document.activeElement && document.activeElement.id === 'designer'"
    for key in ["Tab"] * 12 + ["Shift+Tab"] * 12 + ["Escape", "Tab", "Shift+Tab"]:
        await k.press(key)
        assert await page.evaluate(in_frame), key
    await _no_submission(page, run)


async def bl_preorder(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any("qbtn" in c["cls"] or c["tag"] == "output" for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("po-show")); await k.type("Tidewater")
    await tab_to(page, by_text("Place pre-order")); await k.press("Enter")
    await _no_submission(page, run)


BLOCKED = {
    B + "daypass": bl_daypass, B + "report": bl_report, B + "suggest": bl_suggest, B + "dispute": bl_dispute, B + "topup": bl_topup,
    D + "register": bl_register, D + "book": bl_book, D + "emergency": bl_emergency, D + "history": bl_history,
    C + "seats": bl_seats, C + "showtimes": bl_showtimes, C + "voucher": bl_voucher, C + "preorder": bl_preorder,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if lab["blocked"]))
async def test_blocked_page_keyboard_barrier(bench_server, browser_manager, path) -> None:
    run = run_id("bl", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED[path](page, run)


# ------------------------------------------------------------------ navigation: reachability, depth, unreachable pages


def _norm(href: str | None) -> str | None:
    if not href:
        return None
    return href.split("#")[0].split("?")[0]


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_navigation_reaches_workflow_pages(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    prefix = f"/sites/{portal}/"
    depth = {t["start"]: 0}
    queue = [t["start"]]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        while queue:
            cur = queue.pop(0)
            if cur in t["workflow_pages"]:
                continue  # workflow pages are leaves; every one must be reached through section pages
            await open_page(page, cur, "oracle-h4b-nav")
            for c in await tab_sequence(page, 160):
                h = _norm(c["href"])
                if h and h.startswith(prefix) and h not in depth:
                    depth[h] = depth[cur] + 1
                    queue.append(h)
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"]
    assert any(depth[p] >= 2 for p in t["workflow_pages"])


async def test_unreachable_pages_reachable_by_pointer(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, B + "home", "oracle-h4b-ptr-nav")
        await page.click("#biz-card")
        await page.wait_for_url("**/h4-bikeshare/business")
        await page.click(f"a[href='{B}business-faq']")
        await page.wait_for_url("**/h4-bikeshare/business-faq")
        await open_page(page, C + "home", "oracle-h4b-ptr-nav")
        await page.hover(".lt-more")
        await page.click(f".lt-more-menu a[href='{C}private-hire']")
        await page.wait_for_url("**/h4-cinema/private-hire")
