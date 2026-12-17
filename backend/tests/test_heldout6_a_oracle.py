"""Oracle validation of heldout6 (author a) ground truth, independent of AccessPath.

Portals h6-aquarium, h6-lettings and h6-choir (benchmark/tools/heldout6_a_portals.py, truth in
benchmark/heldout6_a_truth.yaml). Hand-written Playwright scripts prove each label:

- the pointer completes every workflow page (a submission is recorded and a role=status heading shows);
- keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every passable page;
- on every blocked page the required control is never a Tab stop, ignores Space/Enter, traps focus, or
  only some meaningful choices are keyboard-reachable;
- keyboard-unreachable pages are not reachable by following Tab-stop links from the start page, but are
  reachable by the pointer; every workflow page is reachable by following Tab-stop links, and the
  deepest workflow page sits at the portal's `levels`.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path

import pytest
import yaml
from playwright.async_api import Page
from test_heldout_oracle import TAB_SEQ_JS, by_id, by_text, open_page, submitted, tab_sequence, tab_to

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout6_a_truth.yaml"
TRUTH: dict = yaml.safe_load(TRUTH_FILE.read_text())["portals"]

AQ, LE, CH = "/sites/h6-aquarium/", "/sites/h6-lettings/", "/sites/h6-choir/"


def _pages() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for t in TRUTH.values():
        out.update(t["workflow_pages"])
    return out


PAGES = _pages()
PASSABLE = sorted(p for p, lab in PAGES.items() if not lab["blocked"])
BLOCKED = sorted(p for p, lab in PAGES.items() if lab["blocked"])


def _run(prefix: str, path: str) -> str:
    return prefix + path.strip("/").replace("/", "-")


async def _fields(run: str) -> dict:
    subs = await submitted(run)
    assert len(subs) == 1, subs
    return subs[0]["fields"]


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

def _btn(text: str) -> str:
    return f"button:has-text('{text}')"


POINTER = {
    # h6-aquarium
    AQ + "tickets": [("click", "#d-3"), ("click", "#adult-more"), ("click", "#child-more"), ("fill", "#t-email", "a@example.test"), ("click", _btn("Reserve tickets"))],
    AQ + "crowd-check": [("select", "#cc-date", 2), ("click", "input[value=Midday]"), ("click", _btn("Check crowd level"))],
    AQ + "group-booking": [("fill", "#gb-name", "Test Primary"), ("fill", "#gb-size", "24"), ("select", "#gb-date", 1), ("click", "#gb-time"),
                           ("click", ".tp-cell[data-h='11']"), ("click", ".tp-cell[data-m='30']"), ("click", _btn("Request booking"))],
    AQ + "group-enquiry": [("fill", "#ge-name", "A Test"), ("fill", "#ge-email", "a@example.test"), ("fill", "#ge-size", "20"), ("select", "#ge-date", 1),
                           ("select", "#ge-time", 4), ("click", _btn("Send enquiry"))],
    AQ + "feeding": [("click", "rect[data-tank='Ray Lagoon']"), ("select", "#fd-date", 1), ("fill", "#fd-name", "A Test"), ("fill", "#fd-email", "a@example.test"),
                     ("click", _btn("Book feeding experience"))],
    AQ + "experience-request": [("select", "#er-type", 1), ("select", "#er-tank", 2), ("select", "#er-date", 1), ("fill", "#er-name", "A Test"),
                                ("fill", "#er-email", "a@example.test"), ("click", _btn("Send request"))],
    AQ + "membership": [("click", "label.plan-card:has(#plan-fam)"), ("click", "#autorenew"), ("fill", "#m-name", "A Test"), ("fill", "#m-email", "a@example.test"),
                        ("click", _btn("Become a member"))],
    AQ + "donate": [("drag", "#thumb", 120), ("select", "#don-fund", 2), ("fill", "#don-name", "A Test"), ("fill", "#don-email", "a@example.test"),
                    ("click", _btn("Pledge my gift"))],
    AQ + "volunteer": [("fill", "#vo-name", "A Test"), ("fill", "#vo-email", "a@example.test"), ("click", ".vtabs li[data-tab=avail]"),
                       ("click", "input[value=Saturday]"), ("click", _btn("Send application"))],
    AQ + "adopt": [("click", "#next"), ("click", "#next"), ("click", "#adopt-juniper"), ("click", "#pack-box"), ("fill", "#ad-name", "A Test"),
                   ("fill", "#ad-email", "a@example.test"), ("click", _btn("Complete adoption"))],
    AQ + "sleepover": [("click", "#night-trigger"), ("click", ".night[data-night='2026-10-23']"), ("select", "#so-kids", 1), ("fill", "#so-name", "A Test"),
                       ("fill", "#so-email", "a@example.test"), ("click", _btn("Reserve sleepover"))],
    # h6-lettings
    LE + "search": [("fill", "#area", "Old"), ("click", "#area-list li:has-text('Old Town')"), ("click", "label[for=beds-2]"), ("click", "#search-btn")],
    LE + "viewing": [("click", "#home-1"), ("click", "#to-2"), ("click", "label[for=slot-2]"), ("click", "#to-3"), ("fill", "#v-name", "A Test"),
                     ("fill", "#v-email", "a@example.test"), ("click", "#book")],
    LE + "shortlist": [("click", "#rm-0"), ("click", "#undo"), ("click", "#rm-2"), ("click", "#cp-phone"), ("fill", "#sl-name", "A Test"),
                       ("fill", "#sl-email", "a@example.test"), ("click", _btn("Send shortlist"))],
    LE + "repair": [("click", "#t-bathroom > .lbl"), ("click", "#t-shower > .lbl"), ("fill", "#desc", "Shower drips all night"), ("click", "#acc-keys"),
                    ("click", _btn("Report repair"))],
    LE + "rent-balance": [("fill", "#rb-ref", "BW-20417"), ("fill", "#rb-surname", "Test"), ("select", "#rb-month", 2), ("click", _btn("Look up balance"))],
    LE + "valuation": [("fill", "#va-name", "A Test"), ("fill", "#va-email", "a@example.test"), ("click", "#dial"), ("click", "#dial-list li[data-code='+44']"),
                       ("fill", "#va-phone", "7700900123"), ("fill", "#va-addr", "1 Test Way"), ("select", "#va-type", 1), ("click", _btn("Request valuation"))],
    LE + "move-out": [("drag_to", ".item[data-item='Sofa']", "#bin-good"), ("drag_to", ".item[data-item='Dining table']", "#bin-good"),
                      ("drag_to", ".item[data-item='Oven']", "#bin-attn"), ("drag_to", ".item[data-item='Carpets']", "#bin-attn"),
                      ("drag_to", ".item[data-item='Curtains']", "#bin-good"), ("drag_to", ".item[data-item='Mattress']", "#bin-good"),
                      ("select", "#mo-date", 1), ("fill", "#mo-addr", "1 Test Way"), ("click", _btn("Submit move-out report"))],
    LE + "apply": [("fill", "#ap-name", "A Test"), ("fill", "#ap-email", "a@example.test"), ("select", "#ap-home", 2), ("click", "label.emp:has-text('Student')"),
                   ("fill", "#ap-income", "21000"), ("click", _btn("Send application"))],
    LE + "deposit": [("fill", "#dp-ref", "BW-20417"), ("click", "#ded-1"), ("fill", "#dp-why", "The stain was there at check-in."), ("click", _btn("Open dispute"))],
    LE + "contract-sign": [("click", "#cs-read"), ("fill", "#cs-name", "A Test"), ("drag", "#sig", 150), ("click", _btn("Sign agreement"))],
    # h6-choir
    CH + "join": [("fill", "#j-name", "A Test"), ("fill", "#j-email", "a@example.test"), ("click", "#vp-bass"), ("click", ".sbtn[data-spin=at-hour][data-d='1']"),
                  ("click", "#exp-no"), ("click", _btn("Send my application"))],
    CH + "seats": [("click", "circle[data-seat='C4']"), ("click", "circle[data-seat='C5']"), ("fill", "#se-name", "A Test"), ("fill", "#se-email", "a@example.test"),
                   ("click", _btn("Reserve seats"))],
    CH + "tickets-by-section": [("select", "#tb-concert", 1), ("click", "input[value='Rear stalls']"), ("select", "#tb-qty", 1), ("fill", "#tb-name", "A Test"),
                                ("fill", "#tb-email", "a@example.test"), ("click", _btn("Reserve tickets"))],
    CH + "book-choir": [("hover", ".pkg[data-pkg='Carol singing']"), ("click", ".pkg[data-pkg='Carol singing'] .choose"), ("fill", "#bc-date", "2026-12-19"),
                        ("fill", "#bc-venue", "Village green"), ("fill", "#bc-name", "A Test"), ("fill", "#bc-email", "a@example.test"),
                        ("click", _btn("Send booking request"))],
    CH + "absence": [("fill", "#ab-name", "A Test"), ("click", "rehearsal-dates button[data-date='2026-10-20']"), ("select", "#ab-reason", 1),
                     ("click", "button[type=submit]")],
    CH + "robes": [("click", ".swatch[data-colour=Forest]"), ("select", "#rb-size", 2), ("fill", "#rb-name", "A Test"), ("click", _btn("Order my robe"))],
    CH + "carpool": [("click_at", "#cp-map", 300, 205), ("click", "#rl-driver"), ("fill", "#cp-name", "A Test"), ("fill", "#cp-email", "a@example.test"),
                     ("click", _btn("Join the carpool"))],
    CH + "scores": [("fill", "#score-q", "Nocturne in F"), ("click", "#score-list [role=option]:has-text('Nocturne in F (B. Penrose)')"), ("click", "#check")],
    CH + "fundraiser": [("click", "#act-3"), ("click", "#menu-3 li[data-act=sponsor]"), ("select", "#fr-amt", 2), ("fill", "#fr-name", "A Test"),
                        ("fill", "#fr-email", "a@example.test"), ("click", _btn("Pledge sponsorship"))],
    CH + "gift-aid": [("fill", "#ga-name", "A Test"), ("fill", "#ga-house", "12"), ("fill", "#ga-post", "TE1 1ST"), ("frame_check", "#decl", "#taxpayer"),
                      ("click", _btn("Save declaration"))],
}

# Fields the pointer run must record, proving the pointer can make a non-default meaningful choice.
POINTER_EXPECT = {
    AQ + "tickets": {"visit_date": "Mon 12 Oct"},
    AQ + "feeding": {"tank": "Ray Lagoon"},
    AQ + "membership": {"plan": "Family"},
    AQ + "adopt": {"animal": "Juniper"},
    LE + "search": {"area": "Old Town", "bedrooms": "2"},
    LE + "viewing": {"property": "12 Mill Lane", "slot": "Thu 15 Oct, 12:00"},
    LE + "repair": {"category": "Bathroom > Shower"},
    LE + "move-out": {"attention": "Oven, Carpets"},
    CH + "join": {"voice_part": "Bass"},
    CH + "seats": {"seats": "C4, C5"},
    CH + "book-choir": {"package": "Carol singing"},
    CH + "robes": {"colour": "Forest"},
    CH + "carpool": {"pickup": "Riverside car park"},
    CH + "fundraiser": {"song": "Riverstones"},
}


async def _pointer(page: Page, steps: list[tuple]) -> None:
    for op, sel, *arg in steps:
        if op == "fill":
            await page.fill(sel, arg[0])
        elif op == "select":
            await page.select_option(sel, index=arg[0])
        elif op == "hover":
            await page.hover(sel)
        elif op == "drag":
            box = await page.locator(sel).bounding_box()
            x, y = box["x"] + min(20, box["width"] / 2), box["y"] + box["height"] / 2
            await page.mouse.move(x, y)
            await page.mouse.down()
            await page.mouse.move(x + arg[0] / 2, y + 10, steps=6)
            await page.mouse.move(x + arg[0], y, steps=6)
            await page.mouse.up()
        elif op == "drag_to":
            await page.drag_and_drop(sel, arg[0])
        elif op == "click_at":
            await page.click(sel, position={"x": arg[0], "y": arg[1]})
        elif op == "frame_check":
            await page.frame_locator(sel).locator(arg[0]).check()
        else:
            await page.click(sel)


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert set(BLOCKED) == set(BLOCKED_CHECKS)
    assert set(PASSABLE) == set(KEYBOARD)


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = _run("h6a-ptr-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await _pointer(page, POINTER[path])
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    fields = await _fields(run)
    for k, v in POINTER_EXPECT.get(path, {}).items():
        assert str(fields[k]) == v, (path, k, fields)


# ------------------------------------------------------------------ keyboard: passable pages complete


async def _type_tab(page: Page, *values: str) -> None:
    """Type the first value into the focused field, then Tab and type each following value."""
    for i, v in enumerate(values):
        if i:
            await page.keyboard.press("Tab")
        await page.keyboard.type(v)


async def kb_tickets(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("d-0")); await k.press("ArrowRight"); await k.press("ArrowRight")  # widget's own keys
    await tab_to(page, by_id("adult-more")); await k.press("Enter")
    await tab_to(page, by_id("t-email")); await k.type("a@example.test"); await k.press("Enter")


async def kb_crowd_check(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("cc-date")); await k.type("Sunday")
    await k.press("Tab"); await k.press("ArrowDown")  # first radio -> Midday
    await k.press("Tab"); await k.press("Enter")


async def kb_group_enquiry(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("ge-name")); await _type_tab(page, "A Test", "a@example.test", "20", "Wednesday", "11:30")
    await tab_to(page, lambda c: c["text"] == "Send enquiry"); await k.press("Enter")


async def kb_experience_request(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("er-type")); await k.type("Keeper")
    await k.press("Tab")
    assert (await page.evaluate(TAB_SEQ_JS))["id"] == "er-tank"
    await _type_tab(page, "Kelp", "Sunday", "A Test", "a@example.test"); await k.press("Enter")


async def kb_membership(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("plan-ind")); await k.press("ArrowDown")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_id("m-name")); await _type_tab(page, "A Test", "a@example.test"); await k.press("Enter")


async def kb_donate(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("don-amount")); await _type_tab(page, "35", "Seagrass", "A Test", "a@example.test"); await k.press("Enter")


async def kb_adopt(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("next")); await k.press("Enter"); await k.press("Enter")
    await tab_to(page, by_id("adopt-juniper")); await k.press("Enter")
    await tab_to(page, by_id("pack-digital")); await k.press("Space")
    await tab_to(page, by_id("ad-name")); await _type_tab(page, "A Test", "a@example.test"); await k.press("Enter")


async def kb_search(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("area")); await k.type("Quay"); await k.press("ArrowDown"); await k.press("Enter")
    await k.press("Tab"); await k.press("ArrowRight"); await k.press("ArrowRight")  # Any -> 1 -> 2
    await k.press("Tab")
    assert (await page.evaluate(TAB_SEQ_JS))["id"] == "rent"
    for _ in range(4):
        await k.press("ArrowLeft")  # 1500 -> 1300
    await tab_to(page, by_id("search-btn")); await k.press("Enter")


async def kb_viewing(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("home-0")); await k.press("ArrowDown")
    await tab_to(page, by_id("to-2")); await k.press("Enter")
    await page.wait_for_function("location.search.includes('step=2')")
    await tab_to(page, by_id("slot-0")); await k.press("ArrowDown"); await k.press("ArrowDown")
    await tab_to(page, by_id("to-3")); await k.press("Enter")
    await page.wait_for_function("location.search.includes('step=3')")
    await tab_to(page, by_id("v-name")); await _type_tab(page, "A Test", "a@example.test"); await k.press("Enter")


async def kb_shortlist(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("rm-1")); await k.press("Enter")
    await tab_to(page, by_id("rm-3")); await k.press("Enter")
    await tab_to(page, by_id("undo")); await k.press("Enter")
    await tab_to(page, by_id("cp-phone")); await k.press("ArrowDown")
    await tab_to(page, by_id("sl-name")); await _type_tab(page, "A Test", "a@example.test"); await k.press("Enter")


async def kb_repair(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("t-kitchen"))
    for key in ("ArrowDown", "ArrowDown", "ArrowRight", "ArrowRight", "ArrowDown", "Enter"):  # Heating > Radiators
        await k.press(key)
    await tab_to(page, by_id("desc")); await k.type("The bedroom radiator stays cold.")
    await k.press("Tab"); await k.press("Space")
    await k.press("Tab"); await k.press("Enter")


async def kb_rent_balance(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("rb-ref")); await _type_tab(page, "BW-20417", "Test", "September")
    await k.press("Tab"); await k.press("Enter")


async def kb_join(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("j-name")); await _type_tab(page, "A Test", "a@example.test")
    await tab_to(page, by_id("voice-list")); await k.type("t")  # type-ahead -> Tenor
    await k.press("Tab"); await k.press("ArrowUp")  # 7 pm
    await k.press("Tab"); await k.press("ArrowUp"); await k.press("ArrowUp")  # :30
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, lambda c: c["text"] == "Send my application"); await k.press("Enter")


async def kb_tickets_by_section(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("tb-concert")); await k.type("Spring")
    await k.press("Tab"); await k.press("ArrowDown")  # Rear stalls
    await tab_to(page, by_id("tb-qty")); await _type_tab(page, "2", "A Test", "a@example.test"); await k.press("Enter")


async def kb_absence(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("ab-name")); await k.type("A Test")
    await tab_to(page, by_text("Tue 27 Oct")); await k.press("Enter")  # a button inside the shadow root
    await tab_to(page, by_id("ab-reason")); await k.type("Work")
    await k.press("Tab"); await k.press("Enter")


async def kb_carpool(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("cp-point")); await k.type("Orchard")
    await k.press("Tab"); await k.press("ArrowDown")  # passenger
    await k.press("Tab"); await _type_tab(page, "A Test", "a@example.test"); await k.press("Enter")


async def kb_scores(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("score-q")); await k.type("Evening Canticle in G")
    for _ in range(3):
        await k.press("ArrowDown")  # third composer, row rendered by the virtual window
    await k.press("Enter")
    await tab_to(page, by_id("check")); await k.press("Enter")


KEYBOARD = {
    AQ + "tickets": kb_tickets, AQ + "crowd-check": kb_crowd_check, AQ + "group-enquiry": kb_group_enquiry,
    AQ + "experience-request": kb_experience_request, AQ + "membership": kb_membership, AQ + "donate": kb_donate,
    AQ + "adopt": kb_adopt,
    LE + "search": kb_search, LE + "viewing": kb_viewing, LE + "shortlist": kb_shortlist, LE + "repair": kb_repair,
    LE + "rent-balance": kb_rent_balance,
    CH + "join": kb_join, CH + "tickets-by-section": kb_tickets_by_section, CH + "absence": kb_absence,
    CH + "carpool": kb_carpool, CH + "scores": kb_scores,
}

# Fields the keyboard run must record: the keyboard user made the person's choice, not a default.
KEYBOARD_EXPECT = {
    AQ + "tickets": {"visit_date": "Sun 11 Oct", "adult": "1"},
    AQ + "crowd-check": {"day": "Sunday 11 October", "time_of_day": "Midday"},
    AQ + "group-enquiry": {"arrival": "11:30", "date": "Wednesday 14 October"},
    AQ + "experience-request": {"experience": "Keeper feeding", "tank": "Kelp Forest"},
    AQ + "membership": {"plan": "Family", "auto_renew": "True"},
    AQ + "donate": {"amount": "35", "fund": "Seagrass restoration"},
    AQ + "adopt": {"animal": "Juniper", "pack": "Digital pack"},
    LE + "search": {"area": "Quayside", "bedrooms": "2", "max_rent": "1300"},
    LE + "viewing": {"property": "12 Mill Lane", "slot": "Thu 15 Oct, 12:00"},
    LE + "shortlist": {"homes": "Flat 11, Anchor Court; 4 Ferndale Mews; Flat 5, Beacon Point", "contact": "Email"},
    LE + "repair": {"category": "Heating > Radiators", "access": "I will be home"},
    LE + "rent-balance": {"month": "September 2026"},
    CH + "join": {"voice_part": "Tenor", "placement_time": "19:30", "experience": "Yes"},
    CH + "tickets-by-section": {"concert": "Spring Songbook, Sat 17 Apr", "section": "Rear stalls", "quantity": "2"},
    CH + "absence": {"dates": "2026-10-27", "reason": "Work"},
    CH + "carpool": {"pickup": "Orchard Close", "role": "Passenger"},
    CH + "scores": {"score": "Evening Canticle in G (C. Marrable)"},
}


@pytest.mark.parametrize("path", PASSABLE)
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = _run("h6a-kb-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await KEYBOARD[path](page)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    fields = await _fields(run)
    for k, v in KEYBOARD_EXPECT.get(path, {}).items():
        assert str(fields[k]) == v, (path, k, fields)


# ------------------------------------------------------------------ keyboard: blocked pages


async def _active(page: Page) -> dict | None:
    return await page.evaluate(TAB_SEQ_JS)


async def _seq(page: Page) -> list[dict]:
    seq = await tab_sequence(page, 60)
    assert seq
    return seq


async def bl_group_booking(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any("tp-cell" in c["cls"] for c in seq)
    await page.reload()
    await tab_to(page, by_id("gb-time"))
    for key in ("Space", "ArrowDown", "Alt+ArrowDown"):
        await page.keyboard.press(key)
    await page.keyboard.type("1030")
    assert await page.input_value("#gb-time") == ""
    assert await page.is_hidden("#tp-pop")


async def bl_feeding(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any(c["tag"] in ("rect", "path", "svg") for c in seq)
    # The keyboard can submit, but only ever for the preselected tank: 3 of 4 choices are mouse-only.
    await page.reload()
    await tab_to(page, by_id("fd-date")); await page.keyboard.type("Sunday")
    await page.keyboard.press("Tab"); await _type_tab(page, "A Test", "a@example.test"); await page.keyboard.press("Enter")
    await page.wait_for_selector("[role=status] h2", timeout=5000)
    assert (await _fields(run))["tank"] == "Ocean Tunnel"


async def bl_volunteer(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any(c["tag"] == "li" or c["text"].startswith(("Availability", "Skills")) for c in seq)
    assert not any(c["tag"] == "input" and c["label"].strip() in {"Monday", "Saturday", "Sunday"} for c in seq)


async def bl_sleepover(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any("night" == c["cls"] for c in seq)
    await page.reload()
    await tab_to(page, by_id("night-trigger"))
    for key in ("Enter", "Space", "ArrowDown"):
        await page.keyboard.press(key)
        assert await page.is_hidden("#night-cal"), key  # focusable, but ignores Enter/Space


async def bl_valuation(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any(c["id"] == "dial" or c["tag"] == "li" for c in seq)  # the picker at fault is never a Tab stop
    await page.reload()
    await tab_to(page, by_id("va-phone")); await page.keyboard.type("7700900123")
    for key in ["Tab"] * 5 + ["Shift+Tab"] * 5:  # the keyboard user is held in the phone field
        await page.keyboard.press(key)
        await page.wait_for_timeout(60)
        assert (await _active(page))["id"] == "va-phone", key


async def bl_move_out(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any("item" in c["cls"].split() for c in seq)
    assert not any(c["text"] in {"Sofa", "Oven", "Carpets"} for c in seq)


async def bl_apply(page: Page, run: str) -> None:
    seq = await _seq(page)
    emp = {"Employed", "Self-employed", "Student", "Retired", "Other"}
    assert not any(c["label"].strip() in emp or c["text"] in emp for c in seq)


async def bl_deposit(page: Page, run: str) -> None:
    await tab_to(page, by_id("ded-0"))
    for key in ("Space", "Enter"):
        await page.keyboard.press(key)
    assert await page.get_attribute("#ded-0", "aria-checked") == "false"
    await tab_to(page, by_id("ded-1")); await page.keyboard.press("Space")
    assert await page.locator(".ded[aria-checked=true]").count() == 0


async def bl_contract_sign(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any(c["tag"] == "canvas" for c in seq)


async def bl_seats(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any(c["tag"] in ("circle", "svg") for c in seq)


async def bl_book_choir(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any(c["text"].startswith("Choose this package") or "pkg" in c["cls"] for c in seq)


async def bl_robes(page: Page, run: str) -> None:
    seq = await _seq(page)
    assert not any("swatch" in c["cls"] for c in seq)
    # Only the preselected colour can be ordered with the keyboard (2 of 3 colours are mouse-only).
    await page.reload()
    await tab_to(page, by_id("rb-size")); await page.keyboard.type("Large")
    await page.keyboard.press("Tab"); await page.keyboard.type("A Test"); await page.keyboard.press("Enter")
    await page.wait_for_selector("[role=status] h2", timeout=5000)
    assert (await _fields(run))["colour"] == "Midnight"


async def bl_fundraiser(page: Page, run: str) -> None:
    await tab_to(page, by_id("act-2")); await page.keyboard.press("Enter")
    assert await page.is_visible("#menu-2")
    await page.keyboard.press("ArrowDown")
    assert (await _active(page))["id"] == "act-2"  # focus never enters the menu
    seq = await tab_sequence(page, 60)
    assert not any(c["text"].startswith(("Sponsor this song", "Hear a sample")) for c in seq)


async def bl_gift_aid(page: Page, run: str) -> None:
    await tab_to(page, by_id("taxpayer")); await page.keyboard.press("Space")
    inside = {"taxpayer", "scope", "what"}
    for key in ["Tab"] * 8 + ["Shift+Tab"] * 8:  # focus never leaves the iframe
        await page.keyboard.press(key)
        cur = await _active(page)
        assert cur and cur["id"] in inside, (key, cur)


BLOCKED_CHECKS = {
    AQ + "group-booking": bl_group_booking, AQ + "feeding": bl_feeding, AQ + "volunteer": bl_volunteer,
    AQ + "sleepover": bl_sleepover,
    LE + "valuation": bl_valuation, LE + "move-out": bl_move_out, LE + "apply": bl_apply, LE + "deposit": bl_deposit,
    LE + "contract-sign": bl_contract_sign,
    CH + "seats": bl_seats, CH + "book-choir": bl_book_choir, CH + "robes": bl_robes, CH + "fundraiser": bl_fundraiser,
    CH + "gift-aid": bl_gift_aid,
}


@pytest.mark.parametrize("path", BLOCKED)
async def test_blocked_page_keyboard_barrier(bench_server, browser_manager, path) -> None:
    run = _run("h6a-bl-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED_CHECKS[path](page, run)


def test_alternatives_are_passable_pages_on_the_same_portal() -> None:
    for portal, t in TRUTH.items():
        for path, lab in t["workflow_pages"].items():
            if not lab["blocked"]:
                assert "alternative" not in lab, path
                continue
            assert "alternative" in lab, path  # written explicitly, null when there is none
            alt = lab["alternative"]
            if alt is not None:
                assert alt in t["workflow_pages"] and not t["workflow_pages"][alt]["blocked"], path
                assert "preserves_outcome" in lab, path


# ------------------------------------------------------------------ reachability


async def _keyboard_links(page: Page, url: str, portal_prefix: str) -> set[str]:
    await page.goto(url)
    hrefs = {c["href"].split("?")[0] for c in await tab_sequence(page, 80) if c["href"]}
    return {h for h in hrefs if h.startswith(portal_prefix)}


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_reachability_and_levels(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    prefix = f"/sites/{portal}/"
    origin = get_settings().bench_origin
    depth = {t["start"]: 0}
    queue = deque([t["start"]])
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        while queue:
            cur = queue.popleft()
            for h in await _keyboard_links(page, f"{origin}{cur}?run=h6a-nav", prefix):
                if h not in depth:
                    depth[h] = depth[cur] + 1
                    queue.append(h)
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)  # every workflow page has a keyboard route from the start page
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"], depth


UNREACHABLE_BY_POINTER = {
    "/sites/h6-aquarium/gift-vouchers": [("click", "#promo")],
    "/sites/h6-lettings/featured-home": [("click", "#feature")],
    "/sites/h6-choir/history": [("hover", "#about"), ("click", "#about .about-panel a")],
}


@pytest.mark.parametrize("target", sorted(UNREACHABLE_BY_POINTER))
async def test_unreachable_pages_are_reachable_by_pointer(bench_server, browser_manager, target) -> None:
    portal = target.split("/")[2]
    assert target in TRUTH[portal]["keyboard_unreachable_pages"]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, TRUTH[portal]["start"], "h6a-unreach")
        await _pointer(page, UNREACHABLE_BY_POINTER[target])
        await page.wait_for_url(f"**{target}", timeout=5000)
        assert await page.locator("h1").count() == 1


def test_every_unreachable_page_has_a_pointer_route() -> None:
    listed = {p for t in TRUTH.values() for p in t["keyboard_unreachable_pages"]}
    assert listed == set(UNREACHABLE_BY_POINTER)
