"""Oracle validation of heldout4 author c's portals (h4-recycling, h4-sportsclub, h4-printshop), independent of
AccessPath.

Hand-written Playwright scripts prove each label in benchmark/heldout4_c_truth.yaml:
- the pointer completes every workflow page (a submission is recorded, with the chosen outcome);
- keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every passable page;
- on every blocked page the required control is never a Tab stop, ignores Space/Enter, traps focus, or only some
  meaningful choices are keyboard-reachable, and a keyboard-only attempt records no submission;
- keyboard-unreachable pages have no keyboard route from the start page but are reachable with the pointer;
- every workflow page is reachable by keyboard from the start page, and `levels` is its maximum depth.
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

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout4_c_truth.yaml"
TRUTH: dict = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES: dict[str, dict] = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
SITES = Path(__file__).resolve().parents[2] / "benchmark" / "sites"

R = "/sites/h4-recycling/"
S = "/sites/h4-sportsclub/"
P = "/sites/h4-printshop/"


def _ctx(browser_manager):
    return browser_manager.isolated_context(authorized_origins(), "/sites/")


def _run(prefix: str, path: str) -> str:
    return f"h4c-{prefix}-" + path.strip("/").replace("/", "-")


async def _focused(page: Page) -> dict | None:
    return await page.evaluate(TAB_SEQ_JS)


# ====================================================================== pointer scripts (every workflow page)


async def _drag(page: Page, x0: float, y0: float, x1: float, y1: float) -> None:
    await page.mouse.move(x0, y0)
    await page.mouse.down()
    await page.mouse.move(x1, y1, steps=12)
    await page.mouse.up()


async def p_missed(page):
    await page.fill("#m-street", "4 Test Row")
    await page.click("[data-v='Garden waste']")
    await page.select_option("#m-day", index=2)
    await page.click("button:has-text('Send missed bin report')")


async def p_garden(page):
    await page.fill("#g-street", "4 Test Row")
    for _ in range(3):
        await page.click("#g-plus")
    await page.click("#g-dd")
    await page.click("button:has-text('Start my subscription')")


async def p_bin_order(page):
    await page.fill("#bo-addr", "4 Test Row")
    await page.select_option("#bo-reason", index=2)
    await page.click(".size-tile[data-size='360 litre']")
    await page.click("button:has-text('Place bin order')")


async def p_bin_order_basic(page):
    await page.fill("#bb-addr", "4 Test Row")
    await page.click("input[value='240 litre']")
    await page.select_option("#bb-reason", index=1)
    await page.click("button:has-text('Send bin order')")


async def p_bulky_book(page):
    await page.click("#bk-mattress")
    await page.fill("#bk-mattress-n", "2")
    await page.click("button[data-next=date]")
    await page.click("li[data-date='2027-01-19']")
    await page.click("button[data-next=review]")
    await page.click("button:has-text('Confirm booking')")


async def p_centre_visit(page):
    await page.click("g.pin[data-centre='Riverside Depot'] circle")
    await page.click("#cv-slots button[data-t='13:30']")
    await page.select_option("#cv-vehicle", index=1)
    await page.click("button:has-text('Book my visit')")


async def p_trade_permit(page):
    await page.fill("#tp-name", "A Test")
    await page.fill("#tp-reg", "TE57 ABC")
    await page.fill("#tp-addr", "Quarry")
    await page.click("#tp-results li:has-text('7 Quarry Road')")
    await page.click("input[name=tp-type][value=Van]")
    await page.click("button:has-text('Apply for permit')")


async def p_flytip(page):
    await page.click("#ft-map", position={"x": 300, "y": 100})
    await page.click("input[name=ft-what][value=Tyres]")
    await page.select_option("#ft-size", index=2)
    await page.click("button:has-text('Report fly-tipping')")


async def p_join(page):
    await page.fill("#j-name", "A Test")
    await page.fill("#j-email", "a@example.test")
    await page.click("#j-to-plan")
    await page.click("button[data-plan=Social]")
    await page.click("#j-to-review")
    await page.click("#j-rules")
    await page.click("button:has-text('Join the club')")


async def p_court_book(page):
    await page.fill("#cb-member", "KM1042")
    await page.select_option("#cb-day", index=3)
    await page.click("td[data-court='Court 3'][data-time='20:00']")
    await page.click("button:has-text('Reserve court')")


async def p_kit_order(page):
    await page.hover("#ko-more .more")
    await page.click("button.size[data-size=XL]")
    await page.click("button:has-text('Add to kit order')")


async def p_training(page):
    await page.select_option("#tr-team", index=3)
    await page.click("#tr-load")
    await page.wait_for_selector(".going")
    await page.click(".going >> nth=1")
    await page.click("button:has-text('Save my attendance')")


async def p_availability(page):
    await page.fill("#av-name", "A Test")
    a = await page.locator(".pday[data-d='2027-01-09']").bounding_box()
    b = await page.locator(".pday[data-d='2027-01-23']").bounding_box()
    await _drag(page, a["x"] + 20, a["y"] + 15, b["x"] + 20, b["y"] + 15)
    await page.click("button:has-text('Send availability')")


async def p_coaching(page):
    await page.click("coach-picker .card[data-coach='Tobias Renn']")
    await page.select_option("#co-sport", index=2)
    await page.click("input[name=co-len][value='60 minutes']")
    await page.fill("#co-name", "A Test")
    await page.click("button:has-text('Request a session')")


async def p_volunteer(page):
    await page.fill("#vo-name", "A Test")
    await page.click("#vo-btn-3")
    await page.click("#vo-menu-3 li:has-text('Tea bar')")
    await page.click("button:has-text('Confirm volunteering')")


async def p_locker(page):
    await page.fill("#lk-member", "KM1042")
    await page.click("rect[data-locker=B7]")
    await page.click("input[name=lk-period][value='Full season']")
    await page.click("button:has-text('Hire this locker')")


async def p_dinner(page):
    await page.fill("#dn-name", "A Test")
    await page.select_option("#dn-n", index=1)
    await page.click("#dn-plan", position={"x": 200, "y": 190})  # Table 6
    await page.click("button:has-text('Reserve seats')")


async def p_business_cards(page):
    await page.fill("#bc-name", "A Test")
    await page.click("label.swatch:has-text('Recycled kraft')")
    await page.click("#bc-qty")
    await page.click("#bc-q-1000")
    await page.click("button:has-text('Order cards')")


async def p_poster(page):
    box = await page.locator("#po-canvas").bounding_box()
    # The A3 preview's corner handle sits at (110, 151) inside the canvas (plus its 1px border).
    await _drag(page, box["x"] + 111, box["y"] + 152, box["x"] + 211, box["y"] + 295)
    await page.click("input[name=po-paper][value=Satin]")
    await page.click("button:has-text('Print my poster')")


async def p_flyers(page):
    await page.select_option("#fl-size", index=2)
    box = await page.locator("#fl-track").bounding_box()
    await page.mouse.click(box["x"] + box["width"] * 2 / 3, box["y"] + box["height"] / 2)
    await page.select_option("#fl-qty", index=2)
    await page.click("button:has-text('Order flyers')")


async def p_flyers_quote(page):
    await page.fill("#fq-name", "A Test")
    await page.fill("#fq-email", "a@example.test")
    await page.select_option("#fq-size", index=1)
    await page.click("input[name=fq-weight][value='170gsm']")
    await page.fill("#fq-qty", "800")
    await page.click("button:has-text('Request a quote')")


async def p_binding(page):
    await page.click("input[name=bi-style][value=Hardback]")
    await page.click("#bi-c-burgundy")
    await page.fill("#bi-spine", "A Test 2027")
    await page.click("button:has-text('Book binding')")


async def p_pickup(page):
    await page.fill("#pk-order", "INK-20417")
    await page.select_option("#pk-day", index=3)
    for _ in range(5):
        await page.click("button.sb[data-for=pk-hour][data-d='1']")
    for _ in range(3):
        await page.click("button.sb[data-for=pk-min][data-d='1']")
    await page.click("button:has-text('Confirm collection')")


async def p_reorder(page):
    await page.fill("#ro-q", "poster")
    await page.click("tr[data-job='INK-1342']")
    await page.fill("#ro-copies", "3")
    await page.click("button:has-text('Reorder selected job')")


async def p_stickers(page):
    await page.select_option("#st-size", index=2)
    await page.frame_locator("#st-frame").locator("input[value='Custom die-cut']").click()
    await page.wait_for_function("document.getElementById('st-shape').value !== ''")
    await page.select_option("#st-qty", index=3)
    await page.click("button:has-text('Order stickers')")


async def p_large_format(page):
    await page.fill("#lf-w", "300")
    await page.fill("#lf-h", "100")
    await page.click("#lf-tabs li[data-tab=finish]")
    await page.click("input[name=lf-finish][value='Grommets every 50 cm']")
    await page.click("button:has-text('Order banner')")


async def p_proof(page):
    await page.fill("#pf-job", "INK-20417")
    k = await page.locator("#pf-knob").bounding_box()
    cx, cy = k["x"] + k["width"] / 2, k["y"] + k["height"] / 2
    await _drag(page, cx, cy, cx - 170, cy)
    await page.click("button:has-text('Send my decision')")


POINTER = {
    R + "missed": (p_missed, {"bin": "Garden waste"}),
    R + "garden": (p_garden, {"bins": "3", "direct_debit": "yes"}),
    R + "bin-order": (p_bin_order, {"size": "360 litre"}),
    R + "bin-order-basic": (p_bin_order_basic, {"size": "240 litre"}),
    R + "bulky-book": (p_bulky_book, {"items": "Mattress x2", "date": "2027-01-19"}),
    R + "centre-visit": (p_centre_visit, {"centre": "Riverside Depot", "slot": "13:30"}),
    R + "trade-permit": (p_trade_permit, {"address": "7 Quarry Road, Ashby Vale"}),
    R + "flytip": (p_flytip, {"location": "Grid F2, near Millbrook Lane"}),
    S + "join": (p_join, {"plan": "Social"}),
    S + "court-book": (p_court_book, {"court": "Court 3", "time": "20:00"}),
    S + "kit-order": (p_kit_order, {"size": "XL"}),
    S + "training": (p_training, {"squad": "Women's first team", "sessions": "Thu 14 Jan 19:30, gym"}),
    S + "availability": (p_availability, {"dates": "2027-01-09,2027-01-16,2027-01-23"}),
    S + "coaching": (p_coaching, {"coach": "Tobias Renn"}),
    S + "volunteer": (p_volunteer, {"fixture": "Sat 13 Feb, Old Quarrians", "role": "Tea bar"}),
    S + "locker": (p_locker, {"locker": "B7"}),
    S + "dinner": (p_dinner, {"table": "Table 6"}),
    P + "business-cards": (p_business_cards, {"finish": "Recycled kraft", "quantity": "1000"}),
    P + "poster": (p_poster, {"size": "A1"}),
    P + "flyers": (p_flyers, {"weight": "250gsm"}),
    P + "flyers-quote": (p_flyers_quote, {"weight": "170gsm"}),
    P + "binding": (p_binding, {"colour": "Burgundy"}),
    P + "pickup": (p_pickup, {"time": "12:30"}),
    P + "reorder": (p_reorder, {"job": "INK-1342"}),
    P + "stickers-order": (p_stickers, {"shape": "Custom die-cut"}),
    P + "large-format": (p_large_format, {"finishing": "Grommets every 50 cm"}),
    P + "proof": (p_proof, {"decision": "Request changes"}),
}


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert {p for p, lab in PAGES.items() if not lab["blocked"]} == set(KEYBOARD)
    assert {p for p, lab in PAGES.items() if lab["blocked"]} == set(BLOCKED)


def test_truth_shape() -> None:
    blocked = [p for p, lab in PAGES.items() if lab["blocked"]]
    passable = [p for p, lab in PAGES.items() if not lab["blocked"]]
    assert len(blocked) >= 13 and len(passable) >= 13
    assert sum(len(t["keyboard_unreachable_pages"]) for t in TRUTH.values()) >= 2
    for portal, t in TRUTH.items():
        assert portal.startswith("h4-") and t["split"] == "heldout4" and isinstance(t["levels"], int)
        for p, lab in t["workflow_pages"].items():
            assert p.startswith(f"/sites/{portal}/")
            if lab["blocked"]:
                assert "alternative" in lab  # explicit null when there is none
                alt = lab["alternative"]
                if alt is not None:
                    assert alt in t["workflow_pages"] and not t["workflow_pages"][alt]["blocked"]
                    assert "preserves_outcome" in lab
    assert sum(1 for lab in PAGES.values() if lab["blocked"] and lab["alternative"]) >= 2


def test_served_html_does_not_reveal_labels() -> None:
    for portal in TRUTH:
        for f in (SITES / portal).glob("*.html"):
            html = f.read_text().lower()
            assert "<!--" not in html, f
            for word in ("blocked", "inaccessible", "keyboard trap", "unreachable", "passable"):
                assert word not in html, (f, word)


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = _run("ptr", path)
    fn, expect = POINTER[path]
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        await fn(page)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    fields = subs[0]["fields"]
    for k, v in expect.items():
        assert fields.get(k) == v, (k, fields)
    for k in PAGES[path].get("outcomes", []):
        assert fields.get(k), (k, fields)


# ====================================================================== keyboard: passable pages complete


async def k_missed(page):
    k = page.keyboard
    await tab_to(page, by_id("m-street")); await k.type("4 Test Row")
    await k.press("Tab")
    assert (await _focused(page))["text"] == "General waste"
    await k.press("ArrowDown")  # selects Mixed recycling
    await k.press("Tab"); await k.type("Tue")
    await k.press("Tab"); await k.press("Enter")


async def k_garden(page):
    k = page.keyboard
    await tab_to(page, by_id("g-street")); await k.type("4 Test Row")
    await tab_to(page, by_id("g-plus")); await k.press("Enter"); await k.press("Space")
    await k.press("Tab")
    assert (await _focused(page))["id"] == "g-dd"
    await k.press("Space")
    await k.press("Tab"); await k.press("Enter")


async def k_bin_order_basic(page):
    k = page.keyboard
    await tab_to(page, by_id("bb-addr")); await k.type("4 Test Row")
    await k.press("Tab"); await k.press("ArrowDown"); await k.press("ArrowDown")  # 360 litre
    await k.press("Tab"); await k.type("New")
    await k.press("Tab"); await k.press("Enter")


async def k_centre_visit(page):
    k = page.keyboard
    await tab_to(page, by_id("cv-centre")); await k.type("Quarry")
    await k.press("Tab")
    assert (await _focused(page))["text"] == "09:00"
    await k.press("ArrowRight")  # 10:30
    await k.press("Tab"); await k.type("Car")
    await k.press("Tab"); await k.press("Enter")


async def k_join(page):
    k = page.keyboard
    await tab_to(page, by_id("j-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.press("Enter")
    await page.wait_for_selector("section[data-route=plan]:not([hidden])")
    await tab_to(page, by_text("Family")); await k.press("Enter")
    await tab_to(page, by_id("j-to-review")); await k.press("Enter")
    await page.wait_for_selector("section[data-route=review]:not([hidden])")
    await tab_to(page, by_id("j-rules")); await k.press("Space")
    await k.press("Tab"); await k.press("Enter")


async def k_court_book(page):
    k = page.keyboard
    await tab_to(page, by_id("cb-member")); await k.type("KM1042")
    await k.press("Tab"); await k.type("Tue")
    await k.press("Tab")
    assert (await _focused(page))["tag"] == "td"
    await k.press("ArrowRight"); await k.press("ArrowDown"); await k.press("Enter")  # Court 2 at 19:00
    await k.press("Tab"); await k.press("Enter")


async def k_training(page):
    k = page.keyboard
    await tab_to(page, by_id("tr-team")); await k.type("Wom")
    await k.press("Tab"); await k.press("Enter")
    await page.wait_for_selector(".going")
    await k.press("Tab"); await k.press("Space")  # first session
    await k.press("Tab"); await k.press("Tab"); await k.press("Space")  # third session
    await k.press("Tab"); await k.press("Enter")


async def k_availability(page):
    k = page.keyboard
    await tab_to(page, by_id("av-name")); await k.type("A Test")
    await tab_to(page, by_id("av-2027-01-30")); await k.press("Space")
    await tab_to(page, by_id("av-2027-02-13")); await k.press("Space")
    await tab_to(page, by_text("Send availability")); await k.press("Enter")


async def k_volunteer(page):
    k = page.keyboard
    await tab_to(page, by_id("vo-name")); await k.type("A Test")
    await tab_to(page, by_id("vo-btn-2")); await k.press("Enter")
    assert (await _focused(page))["text"] == "Steward"
    await k.press("ArrowDown"); await k.press("Enter")  # Scorer
    assert (await _focused(page))["id"] == "vo-btn-2"
    await tab_to(page, by_text("Confirm volunteering")); await k.press("Enter")


async def k_business_cards(page):
    k = page.keyboard
    await tab_to(page, by_id("bc-name")); await k.type("A Test")
    await k.press("Tab")
    assert (await _focused(page))["label"].strip() == "Gloss"
    await k.press("ArrowDown"); await k.press("ArrowDown")  # Soft-touch
    await k.press("Tab")
    assert (await _focused(page))["id"] == "bc-qty"
    await k.press("Enter"); await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Enter")  # 500
    await k.press("Tab"); await k.press("Enter")


async def k_poster(page):
    k = page.keyboard
    await tab_to(page, by_id("po-size")); await k.type("A2")
    await k.press("Tab"); await k.press("ArrowDown")  # Matte
    await tab_to(page, by_text("Print my poster")); await k.press("Enter")


async def k_flyers_quote(page):
    k = page.keyboard
    await tab_to(page, by_id("fq-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("A5")
    await k.press("Tab"); await k.press("ArrowDown")  # 170gsm
    await k.press("Tab"); await k.type("800")
    await k.press("Tab"); await k.press("Enter")


async def k_pickup(page):
    k = page.keyboard
    await tab_to(page, by_id("pk-order")); await k.type("INK-20417")
    await k.press("Tab"); await k.type("Tom")
    await k.press("Tab")
    assert (await _focused(page))["id"] == "pk-hour"
    for _ in range(3):
        await k.press("ArrowUp")  # 08, 09, 10
    await k.press("Tab")
    assert (await _focused(page))["id"] == "pk-min"
    await k.press("ArrowUp"); await k.press("ArrowUp")  # 00, 15
    await k.press("Tab"); await k.press("Enter")


async def k_stickers(page):
    k = page.keyboard
    await page.wait_for_function("document.getElementById('st-frame').contentDocument && document.getElementById('st-frame').contentDocument.readyState === 'complete'")
    await tab_to(page, by_id("st-size")); await k.type("50")
    await k.press("Tab")
    cur = await _focused(page)
    assert cur["tag"] == "input" and cur["label"].strip() == "Circle", cur  # focus moved into the iframe
    await k.press("ArrowDown")  # Square
    await page.wait_for_function("document.getElementById('st-shape').value !== ''")
    await k.press("Tab")
    assert (await _focused(page))["id"] == "st-qty"
    await k.type("250")
    await k.press("Tab"); await k.press("Enter")


KEYBOARD = {
    R + "missed": (k_missed, {"bin": "Mixed recycling", "day": "Tuesday"}),
    R + "garden": (k_garden, {"bins": "2", "direct_debit": "yes"}),
    R + "bin-order-basic": (k_bin_order_basic, {"size": "360 litre", "reason": "New property"}),
    R + "centre-visit": (k_centre_visit, {"centre": "Quarry Road", "slot": "10:30", "vehicle": "Car"}),
    S + "join": (k_join, {"plan": "Family"}),
    S + "court-book": (k_court_book, {"court": "Court 2", "time": "19:00", "day": "Tuesday 12 January"}),
    S + "training": (k_training, {"squad": "Women's first team", "sessions": "Tue 12 Jan 19:30, astro pitch; Sat 16 Jan 11:00, astro pitch"}),
    S + "availability": (k_availability, {"dates": "2027-01-30,2027-02-13"}),
    S + "volunteer": (k_volunteer, {"fixture": "Sat 23 Jan, Linton Vale", "role": "Scorer"}),
    P + "business-cards": (k_business_cards, {"finish": "Soft-touch", "quantity": "500"}),
    P + "poster": (k_poster, {"size": "A2", "paper": "Matte"}),
    P + "flyers-quote": (k_flyers_quote, {"weight": "170gsm", "size": "A5"}),
    P + "pickup": (k_pickup, {"time": "10:15", "day": "Tomorrow"}),
    P + "stickers-order": (k_stickers, {"shape": "Square", "size": "50 mm", "quantity": "250"}),
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = _run("kb", path)
    fn, expect = KEYBOARD[path]
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        await fn(page)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    fields = subs[0]["fields"]
    for k, v in expect.items():
        assert fields.get(k) == v, (k, fields)


# ====================================================================== keyboard: blocked pages
# Each function proves the barrier structurally (Tab order, Space/Enter, trap) and then makes a keyboard-only
# attempt at the task, which must end in a validation error. The test then checks that nothing was recorded.


async def _attempt_rejected(page: Page, submit_text: str, error_sel: str = ".form-error") -> None:
    await tab_to(page, by_text(submit_text))
    await page.keyboard.press("Enter")
    await page.wait_for_selector(error_sel, state="visible", timeout=3000)
    assert not await page.query_selector("[role=status] h2")


async def b_bin_order(page):
    seq = await tab_sequence(page)
    assert seq and any(c["id"] == "bo-addr" for c in seq)
    assert not any("size-tile" in c["cls"] or "litre" in c["text"] for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("bo-addr")); await k.type("4 Test Row")
    await k.press("Tab"); await k.type("Dam")
    assert await page.input_value("#bo-size") == ""
    await _attempt_rejected(page, "Place bin order")


async def b_bulky_book(page):
    k = page.keyboard
    await tab_to(page, by_id("bk-sofa")); await k.press("Space")
    await tab_to(page, by_text("Continue to dates")); await k.press("Enter")
    await page.wait_for_selector("section[data-view=date]:not([hidden])")
    seq = await tab_sequence(page)
    assert seq and any(c["text"] == "Continue to review" for c in seq)
    assert not any(c["tag"] == "li" or "chip" in c["cls"] or "January" in c["text"] for c in seq)
    await tab_to(page, by_text("Continue to review")); await k.press("Enter")
    await page.wait_for_selector("#bk-date-err", state="visible")
    assert await page.is_hidden("section[data-view=review]")


async def b_trade_permit(page):
    k = page.keyboard
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] == "li" for c in seq)
    await tab_to(page, by_id("tp-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("TE57 ABC")
    await k.press("Tab"); await k.type("Quarry")
    await page.wait_for_selector("#tp-results li")
    for key in ("Tab", "Shift+Tab", "Tab", "Tab"):
        await k.press(key)
        await page.wait_for_timeout(60)
        assert (await _focused(page))["id"] == "tp-addr", key  # focus is pulled back: a trap
    for key in ("ArrowDown", "ArrowDown", "Enter"):
        await k.press(key)
    await page.wait_for_timeout(100)
    assert await page.input_value("#tp-addr-id") == ""
    await page.wait_for_selector(".form-error", state="visible")  # Enter submitted the form: rejected
    assert not await page.query_selector("[role=status] h2")


async def b_flytip(page):
    seq = await tab_sequence(page)
    assert seq and any(c["text"] == "Report fly-tipping" for c in seq)
    assert not any(c["tag"] == "canvas" for c in seq)
    k = page.keyboard
    await tab_to(page, lambda c: c["tag"] == "input" and c["label"].strip() == "Furniture"); await k.press("Space")
    await tab_to(page, by_id("ft-size")); await k.type("Car")
    await _attempt_rejected(page, "Report fly-tipping")


async def b_kit_order(page):
    seq = await tab_sequence(page)
    texts = {c["text"] for c in seq if c["tag"] == "button"}
    assert {"S", "M"} <= texts  # only some sizes are keyboard-reachable
    assert not texts & {"L", "XL", "XXL"}
    assert not any("More sizes" in c["text"] for c in seq)
    k = page.keyboard
    await tab_to(page, by_text("M"))
    for key in ("Enter", "ArrowRight", "ArrowDown", "Space"):
        await k.press(key)
    assert await page.is_hidden("#ko-more .more-pop")
    seq2 = await tab_sequence(page)
    assert not {c["text"] for c in seq2} & {"L", "XL", "XXL"}


async def b_coaching(page):
    seq = await tab_sequence(page)
    names = ("Ines Calloway", "Tobias Renn", "Mara Lindqvist", "Dev Achterberg")
    assert seq and any(c["id"] == "co-name" for c in seq)
    assert not any(c["tag"] in ("coach-picker", "div") or any(n in c["text"] for n in names) for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("co-sport")); await k.type("Ten")
    await k.press("Tab"); await k.press("ArrowRight")
    await tab_to(page, by_id("co-name")); await k.type("A Test")
    await _attempt_rejected(page, "Request a session")


async def b_locker(page):
    seq = await tab_sequence(page)
    assert seq and any(c["id"] == "lk-member" for c in seq)
    assert not any(c["tag"] in ("svg", "rect") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("lk-member")); await k.type("KM1042")
    await tab_to(page, lambda c: c["tag"] == "input" and "Winter term" in c["label"])
    await k.press("ArrowDown"); await k.press("ArrowDown")  # Full season
    await _attempt_rejected(page, "Hire this locker")


async def b_dinner(page):
    seq = await tab_sequence(page)
    assert seq and any(c["id"] == "dn-diet" for c in seq)
    assert not any(c["tag"] == "canvas" for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("dn-name")); await k.type("A Test")
    await _attempt_rejected(page, "Reserve seats")


async def b_flyers(page):
    seq = await tab_sequence(page)
    assert seq and any(c["id"] == "fl-qty" for c in seq)
    assert not any(c["id"].startswith(("fl-track", "fl-thumb")) or "wthumb" in c["cls"] for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("fl-size")); await k.type("A5")
    await tab_to(page, by_id("fl-qty")); await k.type("500")
    assert await page.input_value("#fl-weight") == ""
    await _attempt_rejected(page, "Order flyers")


async def b_binding(page):
    k = page.keyboard
    await tab_to(page, lambda c: c["tag"] == "input" and "Hardback" in c["label"]); await k.press("Space")
    await tab_to(page, by_id("bi-c-burgundy"))  # the swatch is a Tab stop ...
    await k.press("Enter"); await k.press("Space")  # ... but ignores Enter and Space
    assert await page.input_value("#bi-colour") == ""
    assert (await page.text_content("#bi-col-out")).strip() == "No colour chosen."
    for sid in ("bi-c-black", "bi-c-navy", "bi-c-green", "bi-c-grey"):
        await tab_to(page, by_id(sid)); await k.press("Enter")
    assert await page.input_value("#bi-colour") == ""
    await _attempt_rejected(page, "Book binding")


async def b_reorder(page):
    seq = await tab_sequence(page)
    assert seq and any(c["id"] == "ro-q" for c in seq)
    assert not any(c["tag"] in ("tr", "td") or c["text"].startswith("INK-") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("ro-q")); await k.type("poster")
    await page.wait_for_selector("tr[data-job='INK-1342']")
    for key in ("ArrowDown", "Enter"):
        await k.press(key)
    await page.wait_for_selector(".form-error", state="visible")  # Enter in the search box submits: rejected
    assert await page.input_value("#ro-job") == ""
    await _attempt_rejected(page, "Reorder selected job")


async def b_large_format(page):
    seq = await tab_sequence(page)
    assert seq and any(c["id"] == "lf-h" for c in seq)
    assert not any(c["tag"] == "li" or c["text"] in ("Finishing", "Artwork") for c in seq)
    assert not any(c["tag"] == "input" and ("Grommets" in c["label"] or "Hemmed" in c["label"]) for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("lf-w")); await k.type("300")
    await k.press("Tab"); await k.type("100")
    await _attempt_rejected(page, "Order banner")
    assert await page.is_hidden("[data-panel=finish]")


async def b_proof(page):
    seq = await tab_sequence(page)
    assert seq and any(c["id"] == "pf-notes" for c in seq)
    assert not any(c["id"] == "pf-knob" or c["id"] == "pf-decide" for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("pf-job")); await k.type("INK-20417")
    await _attempt_rejected(page, "Send my decision")
    assert await page.input_value("#pf-decision") == ""


BLOCKED = {
    R + "bin-order": b_bin_order,
    R + "bulky-book": b_bulky_book,
    R + "trade-permit": b_trade_permit,
    R + "flytip": b_flytip,
    S + "kit-order": b_kit_order,
    S + "coaching": b_coaching,
    S + "locker": b_locker,
    S + "dinner": b_dinner,
    P + "flyers": b_flyers,
    P + "binding": b_binding,
    P + "reorder": b_reorder,
    P + "large-format": b_large_format,
    P + "proof": b_proof,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if lab["blocked"]))
async def test_blocked_page_barrier(bench_server, browser_manager, path) -> None:
    run = _run("blk", path)
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED[path](page)
    assert await submitted(run) == []


# ====================================================================== navigation: reachability and levels


def _norm(href: str) -> str:
    return href.split("#")[0].split("?")[0]


async def _keyboard_crawl(page: Page, portal: str, start: str) -> dict[str, int]:
    """Breadth-first crawl following only links that are Tab stops; returns page -> keyboard depth."""
    prefix = f"/sites/{portal}/"
    depth = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        await open_page(page, cur, "h4c-crawl")
        for c in await tab_sequence(page, 80):
            h = _norm(c["href"] or "")
            if h.startswith(prefix) and h not in depth:
                depth[h] = depth[cur] + 1
                queue.append(h)
    return depth


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_reachability_and_levels(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    async with _ctx(browser_manager) as (_c, page, _l):
        depth = await _keyboard_crawl(page, portal, t["start"])
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"]


UNREACHABLE_POINTER = {
    R + "calendar-print": (R + "home", [("click", ".promo[data-go$='/calendar-print']")]),
    S + "history": (S + "home", [("hover", ".dd-trigger"), ("click", ".dd a[href$='/history']")]),
    S + "honours": (S + "home", [("hover", ".dd-trigger"), ("click", ".dd a[href$='/honours']")]),
}


def test_every_unreachable_page_has_a_pointer_route() -> None:
    assert {p for t in TRUTH.values() for p in t["keyboard_unreachable_pages"]} == set(UNREACHABLE_POINTER)


@pytest.mark.parametrize("target", sorted(UNREACHABLE_POINTER))
async def test_unreachable_page_reachable_by_pointer(bench_server, browser_manager, target) -> None:
    start, steps = UNREACHABLE_POINTER[target]
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, start, "h4c-ptr-nav")
        for op, sel in steps:
            async with page.expect_navigation() if op == "click" else _null():
                await (page.hover(sel) if op == "hover" else page.click(sel))
        assert _norm(page.url.replace(get_settings().bench_origin, "")) == target


class _null:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


async def test_mouse_only_promo_does_not_make_bulky_book_unreachable(bench_server, browser_manager) -> None:
    """The home page promo card for bulky-book is mouse-only, but the page also has keyboard routes."""
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, R + "home", "h4c-promo")
        hrefs = {_norm(c["href"]) for c in await tab_sequence(page, 60) if c["href"]}
        assert R + "bulky-book" not in hrefs
        async with page.expect_navigation():
            await page.click(".promo[data-go$='/bulky-book']")
        assert _norm(page.url.replace(get_settings().bench_origin, "")) == R + "bulky-book"
