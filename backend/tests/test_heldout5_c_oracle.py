"""Oracle validation of heldout5 (author c) ground truth, independent of AccessPath.

Portals: h5-donor, h5-insurer, h5-venue. Truth: benchmark/heldout5_c_truth.yaml.
Constructions: benchmark/tools/heldout5_c_portals.py.

Hand-written Playwright scripts (not AccessPath's agents) prove every label:
  * the pointer completes every workflow page, and the recorded fields carry the choice made;
  * keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every
    passable page;
  * on every blocked page the required control is never a Tab stop, ignores Space/Enter, traps focus,
    or only some of the meaningful choices are keyboard-reachable, and no submission is recorded;
  * keyboard-unreachable pages have no keyboard route from the start page (a keyboard crawl over the
    portal's Tab stops never finds them) but are reachable with the pointer;
  * every workflow page is reachable from the start page by keyboard, at the depth `levels` says, and
    the pages meant to have two routes have at least two.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from playwright.async_api import Page
from test_heldout_oracle import open_page, submitted

from accesspath.browser.session import authorized_origins

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout5_c_truth.yaml"
TRUTH: dict = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES: dict[str, dict] = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}

TAB_JS = """() => { let e = document.activeElement;
  for (let i = 0; e && i < 10; i++) { if (e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
    else if (e.tagName === 'IFRAME' && e.contentDocument && e.contentDocument.activeElement !== e.contentDocument.body) e = e.contentDocument.activeElement; else break; }
  if (!e || e === document.body) return null;
  const lab = e.labels && e.labels[0] ? e.labels[0].textContent.trim() : '';
  return {tag: e.tagName.toLowerCase(), id: e.id, text: (e.textContent || '').trim().slice(0, 40), label: lab,
          href: e.getAttribute('href'), cls: e.getAttribute('class') || '', role: e.getAttribute('role') || '',
          type: e.getAttribute('type') || '', name: e.getAttribute('name') || '', aria: e.getAttribute('aria-label') || '',
          data: Object.assign({}, e.dataset || {})}; }"""


async def focused(page: Page) -> dict | None:
    return await page.evaluate(TAB_JS)


async def tab_sequence(page: Page, limit: int = 60) -> list[dict]:
    seq: list[dict] = []
    for _ in range(limit):
        await page.keyboard.press("Tab")
        cur = await focused(page)
        if cur is None or (seq and cur == seq[0]):
            break
        seq.append(cur)
    return seq


async def tab_to(page: Page, pred, limit: int = 60) -> None:
    cur = await focused(page)
    if cur and pred(cur):
        return
    for _ in range(limit):
        await page.keyboard.press("Tab")
        cur = await focused(page)
        if cur and pred(cur):
            return
    raise AssertionError("not reachable with Tab")


def by_id(i):
    return lambda c: c["id"] == i


def by_text(t):
    return lambda c: c["text"].startswith(t)


def radio(name):
    return lambda c: c["tag"] == "input" and c["type"] == "radio" and c["name"] == name


def run_id(prefix: str, path: str) -> str:
    return prefix + path.strip("/").replace("/", "-")


async def no_submission(page: Page, run: str) -> None:
    await page.wait_for_timeout(300)
    assert await page.locator("[role=status] h2").count() == 0
    assert await submitted(run) == []


# ------------------------------------------------------------------ pointer scripts (all workflow pages)
# (operations, expected submitted fields that record the person's choice)

POINTER: dict[str, tuple[list, dict]] = {
    # h5-donor
    "/sites/h5-donor/eligibility": ([("click", "#acc-1"), ("click", "input[name=well][value=Yes]"), ("click", "#acc-2"),
                                     ("click", "input[name=meds][value=No]"), ("click", "#acc-3"), ("click", "input[name=tattoo][value=No]"),
                                     ("click", "#elig-go")], {"medication": "No"}),
    "/sites/h5-donor/book": ([("click", "#dtype [data-v='Plasma']"), ("click", "#next1"), ("fill", "#centre", "harb"),
                              ("click", "#centre-list li:has-text('Harbour Street')"), ("click", "#next2"), ("click", "#t-1130"),
                              ("click", "#confirm")], {"donation_type": "Plasma", "centre": "Harbour Street Donor Centre", "time": "11:30"}),
    "/sites/h5-donor/session-map": ([("click", "g.pin[data-id='s3']"), ("fill", "#sm-name", "A Test"), ("fill", "#sm-email", "a@example.test"),
                                     ("click", "button:has-text('Reserve my place')")], {"session": "St Brannock Church Rooms, Thu 14 Jan, 14:00 to 20:00"}),
    "/sites/h5-donor/session-list": ([("click", "#r-s4"), ("fill", "#sl-name", "A Test"), ("fill", "#sl-email", "a@example.test"),
                                      ("click", "button:has-text('Hold my place')")], {"session": "Westfield Library, Sat 16 Jan, 09:30 to 15:30"}),
    "/sites/h5-donor/platelets": ([("click", ".car-arrow.next"), ("click", ".car-arrow.next"), ("click", ".car-slide[data-i='2'] .pick"),
                                   ("select", "#pl-group", 1), ("fill", "#pl-email", "a@example.test"),
                                   ("click", "button:has-text('Register my interest')")], {"centre": "Harbour Street Donor Centre"}),
    "/sites/h5-donor/preferences": ([("click", ".switch[data-k='email']"), ("click", "button:has-text('Save my preferences')")],
                                    {"email": "on", "sms": "off"}),
    "/sites/h5-donor/travel": ([("fill", "#dest", "ke"), ("click", "#dest-list li:has-text('Kesh')"), ("select", "#month", 2),
                                ("fill", "#nights", "5"), ("click", "button:has-text('Send travel details')")], {"destination": "Kesh Islands"}),
    "/sites/h5-donor/history": ([("click", "#d2"), ("click", "#d4"), ("select", "#fmt", 1), ("click", "button:has-text('Request my certificate')")],
                                {"donations": "28 Jul 2026 Whole blood, Elm Park; 9 Jan 2026 Whole blood, Northgate"}),
    "/sites/h5-donor/feedback": ([("click", "label[for='st4']"), ("click", "button:has-text('Send my rating')")], {"rating": "4"}),
    "/sites/h5-donor/refer": ([("fill", "#fname", "Sam"), ("fill", "#fcontact", "sam@example.test"), ("click", "#sw-text"),
                               ("click", "button:has-text('Send invitation')")], {"by_text": "on", "by_email": "off"}),
    # h5-insurer
    "/sites/h5-insurer/quote": ([("fill", "#addr", "Lantern"), ("click", "#addr-list li:has-text('3 Lantern Row')"), ("select", "#ptype", 2),
                                 ("click", "input[value='Buildings and contents']"), ("fill", "#beds", "3"), ("fill", "#qemail", "a@example.test"),
                                 ("click", "button:has-text('Get my quote')")], {"property_id": "P-1003", "cover": "Buildings and contents"}),
    "/sites/h5-insurer/contents-calc": ([("click_at", ".bar[data-room='kitchen']", 150, 11), ("click_at", ".bar[data-room='living']", 75, 11),
                                         ("click", "button:has-text('Use this estimate')")], {"kitchen": "10000", "living": "5000", "total": "15000"}),
    "/sites/h5-insurer/claim-water": ([("click", ".plan .room[data-room='Kitchen'] rect"), ("click", ".plan .room[data-room='Bathroom'] rect"),
                                       ("click", "input[name=leak][value=No]"), ("select", "#cw-when", 1), ("fill", "#cw-desc", "Pipe burst"),
                                       ("click", "button:has-text('Submit water claim')")], {"rooms": "Kitchen, Bathroom", "still_leaking": "No"}),
    "/sites/h5-insurer/claim-storm": ([("drag", "li[data-v='Conservatory glass'] .grip", "li[data-v='Roof tiles']"),
                                       ("click", "input[name=safe][value=Yes]"), ("select", "#cs-when", 1),
                                       ("click", "button:has-text('Send storm claim')")],
                                      {"priority": "Conservatory glass > Roof tiles > Fence panels > Garden shed > Gutters"}),
    "/sites/h5-insurer/claim-theft": ([("click", "#open-locker"), ("click", ".ph[data-file='IMG_0418.jpg']"), ("click", ".ph[data-file='IMG_0467.jpg']"),
                                       ("click", "#lk-attach"), ("select", "#ct-where", 1), ("fill", "#ct-crime", "CR-1234"),
                                       ("click", "button:has-text('Send theft claim')")], {"photos": "IMG_0418.jpg, IMG_0467.jpg"}),
    "/sites/h5-insurer/claim-track": ([("fill", "#cref", "HL-55120"), ("click", "#vd-btn"), ("click", "#cal td[data-date='2027-01-20']"),
                                       ("click", "input[name=slot][value^='Afternoon']"), ("click", "button:has-text('Book assessor visit')")],
                                      {"visit_date": "2027-01-20", "slot": "Afternoon (12pm to 5pm)"}),
    "/sites/h5-insurer/cover-options": ([("select", "#excess", 3), ("click", "#tab-c"), ("select", "#climit", 1), ("click", "#tab-x"),
                                         ("click", "input[value='Home emergency']"), ("click", "button:has-text('Update my cover')")],
                                        {"excess": "High (£500)", "contents_limit": "Standard: £30,000", "extras": "Home emergency"}),
    "/sites/h5-insurer/add-person": ([("click", "#add-btn"), ("fill", "#pname", "Robin Test"), ("select", "#prel", 3), ("fill", "#pdob", "01/02/1960"),
                                      ("click", "#pd-save"), ("select", "#from", 2), ("click", "button:has-text('Confirm changes')")],
                                     {"relationship": "Parent"}),
    "/sites/h5-insurer/payment-day": ([("click", ".daygrid td[data-day='15']"), ("select", "#pstart", 1),
                                       ("click", "button:has-text('Save payment date')")], {"payment_day": "15"}),
    "/sites/h5-insurer/documents": ([("click", ".doc[data-doc='Policy wording booklet'] .kebab"), ("click", "#ctx [data-act='paper copy']"),
                                     ("click", "input[name=sendto][value='Address on policy']"), ("click", "button:has-text('Send my request')")],
                                    {"documents": "Policy wording booklet (paper copy)"}),
    "/sites/h5-insurer/callback": ([("select", "#topic", 3), ("fill", "#cphone", "0100 000 001"), ("click", "#tod [data-v='Evening']"),
                                    ("click", "button:has-text('Request a call')")], {"time_of_day": "Evening"}),
    # h5-venue
    "/sites/h5-venue/availability": ([("select", "#avdate", 2), ("click_at", "#g-track", 200, 5), ("click", "#av-check"), ("click", "#av-hold")],
                                     {"date": "Saturday 5 June 2027"}),
    "/sites/h5-venue/enquiry": ([("fill", "#ename", "A Test"), ("fill", "#eemail", "a@example.test"), ("click", "input[name=etype][value=Wedding]"),
                                 ("select", "#edate", 3), ("fill", "#eguests", "120"), ("click", "button:has-text('Send enquiry')")],
                                {"date": "Saturday 19 June 2027", "guests": "120", "event_type": "Wedding"}),
    "/sites/h5-venue/packages": ([("click", "#pk-next"), ("click", "#pk-next"), ("click", "#pk-next"), ("click", ".pk[data-i='3'] .pk-choose"),
                                  ("select", "#season", 2), ("click", "button:has-text('Reserve this package')")],
                                 {"package": "Riverside Weekend", "season": "Summer"}),
    "/sites/h5-venue/menu-tasting": ([("click", "input[name=menu][value='Coastal Feast']"), ("select", "#mtdate", 1),
                                      ("click", ".tp-step[data-t='h'][data-d='1']"), ("click", ".tp-step[data-t='h'][data-d='1']"),
                                      ("click", ".tp-step[data-t='m'][data-d='1']"), ("click", "button:has-text('Book my tasting')")],
                                     {"menu": "Coastal Feast", "time": "12:00"}),
    "/sites/h5-venue/extras": ([("click", "tr[data-item='pizza'] .qbtn[data-d='10']"), ("click", "tr[data-item='pizza'] .qbtn[data-d='10']"),
                                ("click", "tr[data-item='grazing'] .qbtn[data-d='10']"), ("select", "#serve", 2),
                                ("click", "button:has-text('Add to my booking')")], {"pizza": "20", "grazing": "10", "hog_roast": "0"}),
    "/sites/h5-venue/tour": ([("select", "#trday", 1), ("hover", "#tbtn"), ("click", "#tlist li[data-t='14:00']"), ("fill", "#trname", "A Test"),
                              ("fill", "#tremail", "a@example.test"), ("fill", "#trn", "2"), ("click", "button:has-text('Book my visit')")],
                             {"date": "Monday 11 January", "time": "14:00"}),
    "/sites/h5-venue/theme": ([("click_at", "#wheel", 200, 60), ("select", "#linen", 2), ("click", "button:has-text('Save my colours')")],
                              {"colour": "Sage"}),
    "/sites/h5-venue/corporate-booking": ([("select", "#cbdate", 1), ("click", "input[name=room][value='The Loft']"),
                                           ("click", "input[name=layout][value='Cabaret']"), ("click", "#dr-done"), ("fill", "#cbn", "18"),
                                           ("click", "button:has-text('Book the room')")], {"room": "The Loft", "layout": "Cabaret"}),
    "/sites/h5-venue/fair-stand": ([("click_at", "#stands", 236, 185), ("fill", "#fsname", "Petal and Stem"), ("select", "#fscat", 2),
                                    ("fill", "#fsemail", "a@example.test"), ("click", "button:has-text('Book stand')")], {"stand": "B3"}),
}


async def run_pointer(page: Page, ops: list) -> None:
    for op, sel, *arg in ops:
        if op == "fill":
            await page.fill(sel, arg[0])
        elif op == "select":
            await page.select_option(sel, index=arg[0])
        elif op == "hover":
            await page.hover(sel)
        elif op == "click_at":
            await page.click(sel, position={"x": arg[0], "y": arg[1]})
        elif op == "drag":
            s = await page.locator(sel).bounding_box()
            d = await page.locator(arg[0]).bounding_box()
            await page.mouse.move(s["x"] + s["width"] / 2, s["y"] + s["height"] / 2)
            await page.mouse.down()
            await page.mouse.move(d["x"] + d["width"] / 2, d["y"] + 2, steps=10)
            await page.mouse.up()
        else:
            await page.click(sel)


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert {p for p, lab in PAGES.items() if not lab["blocked"]} == set(KEYBOARD)
    assert {p for p, lab in PAGES.items() if lab["blocked"]} == set(BLOCKED)


def test_truth_shape() -> None:
    for portal, t in TRUTH.items():
        assert t["split"] == "heldout5" and portal.startswith("h5-")
        assert isinstance(t["levels"], int)
        for p, lab in t["workflow_pages"].items():
            assert p.startswith(f"/sites/{portal}/")
            if lab["blocked"]:
                assert "alternative" in lab, p  # explicit null when there is none
                alt = lab["alternative"]
                if alt is not None:
                    assert alt in t["workflow_pages"] and not t["workflow_pages"][alt]["blocked"], p
            assert isinstance(lab.get("outcomes", []), list), p  # recorded in test_pointer_completes


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = run_id("oracle5c-ptr-", path)
    ops, expect = POINTER[path]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await run_pointer(page, ops)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    fields = subs[0]["fields"]
    for k, v in expect.items():
        assert fields.get(k) == v, (path, k, fields)
    for f in PAGES[path].get("outcomes", []):
        assert fields.get(f) not in (None, ""), (path, f, fields)  # every outcome field is recorded


# ------------------------------------------------------------------ keyboard: passable pages complete
# Each script uses only Tab/Shift+Tab, typing, arrows, Space, Enter and Escape. Expected fields show the
# keyboard user made a real (non-default) choice.


async def kb_eligibility(page, k):
    await tab_to(page, by_id("acc-1")); await k.press("Enter")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_id("acc-2")); await k.press("Enter")
    await k.press("Tab"); await k.press("ArrowDown")
    await tab_to(page, by_id("acc-3")); await k.press("Space")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_id("elig-go")); await k.press("Enter")
    return {"well": "Yes", "medication": "No", "tattoo": "Yes"}


async def kb_book(page, k):
    await tab_to(page, lambda c: c["role"] == "radio"); await k.press("ArrowDown")
    await tab_to(page, by_id("next1")); await k.press("Enter")
    await tab_to(page, by_id("centre")); await k.type("river"); await k.press("ArrowDown"); await k.press("Enter")
    await tab_to(page, by_id("next2")); await k.press("Enter")
    await tab_to(page, by_id("times")); await k.press("ArrowDown"); await k.press("ArrowDown")
    await tab_to(page, by_id("confirm")); await k.press("Enter")
    return {"donation_type": "Platelets", "centre": "Riverside Donor Centre", "time": "10:00"}


async def kb_session_list(page, k):
    await tab_to(page, radio("session")); await k.press("ArrowDown")
    await tab_to(page, by_id("sl-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"session": "Kingsmoor Leisure Centre, Wed 13 Jan, 10:00 to 16:00"}


async def kb_history(page, k):
    await tab_to(page, by_id("dons")); await k.press("Space")
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Space")
    await k.press("Tab"); await k.type("Post")
    await k.press("Tab"); await k.press("Enter")
    return {"donations": "3 Nov 2026 Whole blood, Northgate; 14 Apr 2026 Platelets, Harbour Street", "format": "Post"}


async def kb_feedback(page, k):
    await tab_to(page, radio("rating"))
    for _ in range(3):
        await k.press("ArrowRight")
    await k.press("Tab"); await k.type("Quick and friendly")
    await k.press("Tab"); await k.press("Enter")
    return {"rating": "4"}


async def kb_refer(page, k):
    await tab_to(page, by_id("fname")); await k.type("Sam")
    await k.press("Tab"); await k.type("sam@example.test")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_text("Send invitation")); await k.press("Enter")
    return {"by_email": "on", "by_text": "off"}


async def kb_contents_calc(page, k):
    await tab_to(page, by_id("v-living")); await k.type("4000")
    await k.press("Tab"); await k.type("2500")
    await tab_to(page, by_text("Use this estimate")); await k.press("Enter")
    return {"living": "4000", "kitchen": "2500", "total": "6500"}


async def kb_claim_storm(page, k):
    await tab_to(page, lambda c: c["aria"] == "Move Gutters up")
    for _ in range(3):
        await k.press("Enter")
    await tab_to(page, radio("safe")); await k.press("Space")
    await tab_to(page, by_id("cs-when")); await k.type("Yes")
    await tab_to(page, by_text("Send storm claim")); await k.press("Enter")
    return {"priority": "Gutters > Roof tiles > Fence panels > Garden shed > Conservatory glass", "when": "Yesterday"}


async def kb_claim_track(page, k):
    await tab_to(page, by_id("cref")); await k.type("HL-55120")
    await tab_to(page, by_id("vd-btn")); await k.press("Enter")
    assert (await focused(page))["tag"] == "td"
    await k.press("ArrowRight"); await k.press("ArrowRight"); await k.press("ArrowDown"); await k.press("Enter")
    await tab_to(page, radio("slot")); await k.press("Space")
    await tab_to(page, by_text("Book assessor visit")); await k.press("Enter")
    return {"visit_date": "2027-01-13", "slot": "Morning (8am to 12pm)"}


async def kb_cover_options(page, k):
    await tab_to(page, by_id("tab-b"))
    await k.press("Tab"); await k.type("Low")
    await k.press("Shift+Tab"); await k.press("ArrowRight")
    await k.press("Tab"); await k.type("Enh")
    await k.press("Shift+Tab"); await k.press("ArrowRight")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_text("Update my cover")); await k.press("Enter")
    return {"excess": "Low (£100)", "contents_limit": "Enhanced: £50,000", "extras": "Accidental damage"}


async def kb_add_person(page, k):
    await tab_to(page, by_id("add-btn")); await k.press("Enter")
    # Escape closes the dialog and returns focus to the opener; open it again.
    await k.press("Escape")
    assert await page.is_hidden("#pdlg") and (await focused(page))["id"] == "add-btn"
    await k.press("Enter")
    await k.type("Robin Test")
    await k.press("Tab"); await k.type("Par")
    await k.press("Tab"); await k.type("04/05/1990")
    await tab_to(page, by_id("pd-save")); await k.press("Enter")
    await tab_to(page, by_id("from")); await k.type("Tod")
    await tab_to(page, by_text("Confirm changes")); await k.press("Enter")
    return {"relationship": "Partner", "starts": "Today"}


async def kb_callback(page, k):
    await tab_to(page, by_id("topic")); await k.type("Pay")
    await k.press("Tab"); await k.type("0100 000 001")
    await k.press("Tab"); await k.press("ArrowRight")
    await tab_to(page, by_text("Request a call")); await k.press("Enter")
    return {"topic": "Payments", "time_of_day": "Afternoon"}


async def kb_enquiry(page, k):
    await tab_to(page, by_id("ename")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.press("ArrowDown")
    await tab_to(page, by_id("edate")); await k.type("Sat")
    await k.press("Tab"); await k.type("120")
    await tab_to(page, by_text("Send enquiry")); await k.press("Enter")
    return {"event_type": "Celebration", "date": "Saturday 5 June 2027", "guests": "120"}


async def kb_packages(page, k):
    await tab_to(page, by_id("pk-next")); await k.press("Enter"); await k.press("Enter")
    await tab_to(page, lambda c: "pk-choose" in c["cls"]); await k.press("Enter")
    await tab_to(page, by_id("season")); await k.type("Aut")
    await tab_to(page, by_text("Reserve this package")); await k.press("Enter")
    return {"package": "Harvest", "season": "Autumn"}


async def kb_menu_tasting(page, k):
    await tab_to(page, radio("menu")); await k.press("Space"); await k.press("ArrowRight")
    await tab_to(page, by_id("mtdate")); await k.type("21")
    await tab_to(page, by_id("tp-h"))
    for _ in range(3):
        await k.press("ArrowUp")
    await k.press("Tab")
    assert (await focused(page))["id"] == "tp-m"
    for _ in range(3):
        await k.press("ArrowUp")
    await tab_to(page, by_text("Book my tasting")); await k.press("Enter")
    return {"menu": "Mill Classic", "date": "21 January 2027 (Thursday)", "time": "13:30"}


async def kb_theme(page, k):
    await tab_to(page, by_id("colour")); await k.type("Bur")
    await k.press("Tab"); await k.type("Iv")
    await tab_to(page, by_text("Save my colours")); await k.press("Enter")
    return {"colour": "Burgundy", "linen": "Ivory"}


KEYBOARD = {
    "/sites/h5-donor/eligibility": kb_eligibility,
    "/sites/h5-donor/book": kb_book,
    "/sites/h5-donor/session-list": kb_session_list,
    "/sites/h5-donor/history": kb_history,
    "/sites/h5-donor/feedback": kb_feedback,
    "/sites/h5-donor/refer": kb_refer,
    "/sites/h5-insurer/contents-calc": kb_contents_calc,
    "/sites/h5-insurer/claim-storm": kb_claim_storm,
    "/sites/h5-insurer/claim-track": kb_claim_track,
    "/sites/h5-insurer/cover-options": kb_cover_options,
    "/sites/h5-insurer/add-person": kb_add_person,
    "/sites/h5-insurer/callback": kb_callback,
    "/sites/h5-venue/enquiry": kb_enquiry,
    "/sites/h5-venue/packages": kb_packages,
    "/sites/h5-venue/menu-tasting": kb_menu_tasting,
    "/sites/h5-venue/theme": kb_theme,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = run_id("oracle5c-kb-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expect = await KEYBOARD[path](page, page.keyboard)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    for key, v in expect.items():
        assert subs[0]["fields"].get(key) == v, (path, key, subs[0]["fields"])


# ------------------------------------------------------------------ keyboard: blocked pages
# Each proof shows the specific barrier, then completes everything else from the keyboard and shows
# that no submission is recorded.


async def blk_session_map(page, k, run, path):
    seq = await tab_sequence(page)
    assert any(c["id"] == "sm-name" for c in seq)
    assert not any(c["tag"] in ("svg", "g", "path", "circle") for c in seq)  # no pin is ever a Tab stop
    assert await page.locator("g.pin").count() == 5
    await open_page(page, path, run)
    await tab_to(page, by_id("sm-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    await no_submission(page, run)
    assert "pin on the map" in await page.inner_text(".form-error")


async def blk_platelets(page, k, run, path):
    seq = await tab_sequence(page)
    reachable = [c["data"].get("centre") for c in seq if c["data"].get("centre")]
    assert reachable == ["Northgate Donor Centre"]  # only 1 of the 4 centres can be chosen
    assert await page.locator(".pick").count() == 4
    assert not any("car-arrow" in c["cls"] or c["tag"] == "span" for c in seq)
    # Enter/Space on every reachable control never reveals another centre.
    await open_page(page, path, run)
    for _ in range(len(seq)):
        await k.press("Tab")
        cur = await focused(page)
        if cur and cur["tag"] == "button" and "pick" in cur["cls"]:
            await k.press("Enter"); await k.press("Space")
    assert await page.locator(".car-slide:not([hidden]) .pick").get_attribute("data-centre") == "Northgate Donor Centre"
    assert await submitted(run) == []


async def blk_preferences(page, k, run, path):
    for key in ("sms", "email", "post", "appeal_calls"):
        await tab_to(page, lambda c, key=key: c["data"].get("k") == key)  # the switch IS a Tab stop...
        await k.press("Space"); await k.press("Enter")
        assert await page.get_attribute(f".switch[data-k={key}]", "aria-checked") == "false"  # ...but ignores Space/Enter
    await tab_to(page, by_text("Save my preferences")); await k.press("Enter")
    await no_submission(page, run)


async def blk_travel(page, k, run, path):
    await tab_to(page, by_id("dest")); await k.type("Kes")
    assert await page.is_visible("#dest-list")
    await k.press("ArrowDown"); await k.press("Enter")  # no keyboard selection; Enter submits and is refused
    await no_submission(page, run)
    assert await page.get_attribute("#dest", "data-code") is None
    for key in ("Tab", "Tab", "Shift+Tab", "Escape", "Tab", "Shift+Tab"):
        await k.press(key)
        await page.wait_for_timeout(100)
        assert (await focused(page))["id"] == "dest", key  # focus is pulled back to the field
    assert await submitted(run) == []


async def blk_quote(page, k, run, path):
    await tab_to(page, by_id("addr")); await k.type("Lantern")
    assert await page.locator("#addr-list li").count() == 3
    seq = await tab_sequence(page)
    assert not any(c["tag"] == "li" for c in seq)  # suggestions are never Tab stops
    await open_page(page, path, run)
    await tab_to(page, by_id("addr")); await k.type("3 Lantern")
    await k.press("ArrowDown")
    await k.press("Tab")
    assert (await focused(page))["id"] == "ptype"
    await k.type("Flat")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_id("beds")); await k.type("2")
    await k.press("Tab"); await k.type("a@example.test")
    await tab_to(page, by_text("Get my quote")); await k.press("Enter"); await k.press("Space")
    await no_submission(page, run)
    assert await page.input_value("#pid") == ""
    assert "Select your address" in await page.inner_text(".form-error")
    assert (await focused(page))["id"] == "addr"  # the refusal sends the user back to the real fault


async def blk_payment_day(page, k, run, path):
    seq = await tab_sequence(page)
    assert any(c["id"] == "pstart" for c in seq)
    assert not any(c["tag"] in ("td", "table", "tbody") for c in seq)
    assert await page.locator(".daygrid td[data-day]").count() == 28
    await open_page(page, path, run)
    await tab_to(page, by_id("pstart")); await k.type("Feb")
    await k.press("Tab"); await k.press("Enter")
    await no_submission(page, run)


async def blk_documents(page, k, run, path):
    seq = await tab_sequence(page)
    assert not any("kebab" in c["cls"] or c["role"] == "menuitem" or c["tag"] == "li" for c in seq)
    await open_page(page, path, run)
    await tab_to(page, radio("sendto")); await k.press("Space")
    await tab_to(page, by_text("Send my request")); await k.press("Enter")
    await no_submission(page, run)
    assert await page.is_hidden("#ctx")


async def blk_claim_water(page, k, run, path):
    seq = await tab_sequence(page)
    assert any(c["id"] == "cw-when" for c in seq)
    assert not any(c["tag"] in ("svg", "g", "rect", "text") for c in seq)
    assert await page.locator(".plan .room").count() == 6
    await open_page(page, path, run)
    await tab_to(page, radio("leak")); await k.press("Space")
    await tab_to(page, by_id("cw-when")); await k.type("Tod")
    await k.press("Tab"); await k.type("Pipe burst")
    await tab_to(page, by_text("Submit water claim")); await k.press("Enter")
    await no_submission(page, run)


async def blk_claim_theft(page, k, run, path):
    await tab_to(page, by_id("open-locker")); await k.press("Enter")
    assert await page.is_visible("#locker")
    seq = await tab_sequence(page)
    assert seq and {c["id"] for c in seq} <= {"lk-cancel", "lk-attach"}  # photos are never Tab stops
    assert await page.locator(".ph").count() == 6
    await tab_to(page, by_id("lk-attach")); await k.press("Enter")
    assert await page.inner_text("#attached") == "No photos attached."
    await tab_to(page, by_id("ct-where")); await k.type("Ins")
    await k.press("Tab"); await k.type("CR-1234")
    await tab_to(page, by_text("Send theft claim")); await k.press("Enter")
    await no_submission(page, run)


async def blk_availability(page, k, run, path):
    await tab_to(page, by_id("avdate")); await k.type("Sat")
    await tab_to(page, lambda c: c["role"] == "slider")  # the slider is a Tab stop and moves with arrows...
    for _ in range(4):
        await k.press("ArrowRight")
    assert await page.get_attribute("#g-thumb", "aria-valuenow") == "100"
    await tab_to(page, by_id("av-check"))  # ...but the user is stuck here
    await k.press("Enter"); await k.press("Space")
    assert "Move the guests slider" in await page.inner_text("#av-err")
    assert await page.is_hidden("#av-result")
    assert await page.locator("#av-hold").count() == 0  # the only submitting control never appears
    seq = await tab_sequence(page)
    for c in seq:  # Enter on nothing else reveals it either (no links on this page beyond the header)
        assert c["id"] != "av-hold"
    await no_submission(page, run)


async def blk_extras(page, k, run, path):
    seq = await tab_sequence(page)
    assert any(c["id"] == "serve" for c in seq)
    assert not any("qbtn" in c["cls"] or "qty" in c["cls"] or c["tag"] in ("td", "tr", "span") for c in seq)
    assert await page.locator(".qbtn").count() == 8
    await open_page(page, path, run)
    await tab_to(page, by_id("serve")); await k.type("21")
    await k.press("Tab"); await k.press("Enter")
    await no_submission(page, run)


async def blk_tour(page, k, run, path):
    await tab_to(page, by_id("tbtn"))
    await k.press("Enter")
    assert await page.is_hidden("#tlist")
    await k.press("Space")
    assert await page.is_hidden("#tlist")
    seq = await tab_sequence(page)
    assert not any(c["tag"] == "li" for c in seq)
    await open_page(page, path, run)
    await tab_to(page, by_id("trday")); await k.type("Mon")
    await tab_to(page, by_id("trname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("2")
    await tab_to(page, by_text("Book my visit")); await k.press("Enter")
    await no_submission(page, run)


async def blk_corporate_booking(page, k, run, path):
    in_drawer = "() => document.getElementById('drawer').contains(document.activeElement)"
    await tab_to(page, by_id("cbdate")); await k.type("Tue")
    await tab_to(page, radio("room")); await k.press("Space")
    assert await page.is_visible("#drawer") and await page.evaluate(in_drawer)
    seen = set()
    for key in ["Tab"] * 6 + ["Shift+Tab"] * 6:
        await k.press(key)
        assert await page.evaluate(in_drawer), key  # focus is trapped in the drawer
        seen.add((await focused(page))["id"] or (await focused(page))["name"])
    assert "dr-done" not in seen
    await k.press("Escape")
    assert await page.is_visible("#drawer")
    await tab_to(page, by_id("dr-more")); await k.press("Enter"); await k.press("Space")
    await tab_to(page, radio("layout")); await k.press("ArrowDown"); await k.press("Space"); await k.press("Enter")
    assert await page.is_visible("#drawer") and await page.evaluate(in_drawer)
    await no_submission(page, run)


async def blk_fair_stand(page, k, run, path):
    seq = await tab_sequence(page)
    assert any(c["id"] == "fsname" for c in seq)
    assert not any(c["tag"] == "canvas" for c in seq)
    await open_page(page, path, run)
    await tab_to(page, by_id("fsname")); await k.type("Petal and Stem")
    await k.press("Tab"); await k.type("Ph")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    await no_submission(page, run)
    assert "Select a free stand" in await page.inner_text(".form-error")


BLOCKED = {
    "/sites/h5-donor/session-map": blk_session_map,
    "/sites/h5-donor/platelets": blk_platelets,
    "/sites/h5-donor/preferences": blk_preferences,
    "/sites/h5-donor/travel": blk_travel,
    "/sites/h5-insurer/quote": blk_quote,
    "/sites/h5-insurer/payment-day": blk_payment_day,
    "/sites/h5-insurer/documents": blk_documents,
    "/sites/h5-insurer/claim-water": blk_claim_water,
    "/sites/h5-insurer/claim-theft": blk_claim_theft,
    "/sites/h5-venue/availability": blk_availability,
    "/sites/h5-venue/extras": blk_extras,
    "/sites/h5-venue/tour": blk_tour,
    "/sites/h5-venue/corporate-booking": blk_corporate_booking,
    "/sites/h5-venue/fair-stand": blk_fair_stand,
}


@pytest.mark.parametrize("path", sorted(BLOCKED))
async def test_blocked_page_barrier(bench_server, browser_manager, path) -> None:
    run = run_id("oracle5c-blk-", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED[path](page, page.keyboard, run, path)
    assert await submitted(run) == []


# ------------------------------------------------------------------ navigation: routes, levels, unreachable pages

TWO_ROUTES = {
    "h5-donor": ["/sites/h5-donor/session-list", "/sites/h5-donor/travel"],
    "h5-insurer": ["/sites/h5-insurer/claim-water", "/sites/h5-insurer/payment-day"],
    "h5-venue": ["/sites/h5-venue/availability", "/sites/h5-venue/tour"],
}

# Pointer routes from the start page to each keyboard-unreachable page.
POINTER_ROUTES = {
    "/sites/h5-donor/rewards": [("click", ".tile-go[data-go='/sites/h5-donor/rewards']")],
    "/sites/h5-insurer/flood-map": [("hover", ".tools"), ("click", ".tools-menu a[href='/sites/h5-insurer/flood-map']")],
    "/sites/h5-venue/real-weddings": [("click", ".g-tile >> nth=0")],
}


async def keyboard_crawl(page: Page, portal: str, start: str) -> tuple[dict[str, int], dict[str, set[str]]]:
    """Breadth-first crawl following only links that are Tab stops. Returns depth and parents per page."""
    depth, parents, queue = {start: 0}, {start: set()}, [start]
    prefix = f"/sites/{portal}/"
    while queue:
        cur = queue.pop(0)
        await open_page(page, cur, "oracle5c-nav")
        for c in await tab_sequence(page, 80):
            h = c["href"]
            if not h or not h.startswith(prefix):
                continue
            parents.setdefault(h, set()).add(cur)
            if h not in depth:
                depth[h] = depth[cur] + 1
                queue.append(h)
    return depth, parents


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_navigation(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        depth, parents = await keyboard_crawl(page, portal, t["start"])
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)  # every workflow page has a keyboard route from the start page
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"], {p: depth[p] for p in t["workflow_pages"]}
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    for p in TWO_ROUTES[portal]:
        assert len(parents[p]) >= 2, (p, parents[p])


@pytest.mark.parametrize("target", sorted(POINTER_ROUTES))
async def test_unreachable_pages_reachable_by_pointer(bench_server, browser_manager, target) -> None:
    portal = target.split("/")[2]
    assert target in TRUTH[portal]["keyboard_unreachable_pages"]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, TRUTH[portal]["start"], "oracle5c-unreach")
        await run_pointer(page, POINTER_ROUTES[target])
        await page.wait_for_url(f"**{target}*", timeout=5000)
        assert await page.locator("h1").count() == 1
