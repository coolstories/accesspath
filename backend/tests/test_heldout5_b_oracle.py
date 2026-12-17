"""Oracle validation of heldout5 author b's portals (h5-university, h5-hotel, h5-campsite).

Hand-written Playwright scripts, independent of AccessPath's agents, proving every label in
benchmark/heldout5_b_truth.yaml:

- the pointer completes every workflow page (one submission is recorded, with the chosen outcome);
- keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every
  passable page;
- on every blocked page the required control is never a Tab stop, ignores its keys, traps focus,
  or only some of the meaningful choices are keyboard-reachable, and a full keyboard attempt
  records nothing (or, for the partial-choice page, only the one reachable choice);
- every workflow page is reachable from the start page through Tab stops alone, at the labelled
  depth, and keyboard-unreachable pages are reachable by the mouse but never by the keyboard.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from tests.test_heldout_oracle import TAB_SEQ_JS, by_id, by_text, open_page, submitted, tab_sequence, tab_to

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout5_b_truth.yaml"
TRUTH = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
U, H, C = "/sites/h5-university/", "/sites/h5-hotel/", "/sites/h5-campsite/"


def _fields(sub: dict) -> dict:
    return sub.get("fields", sub)


def _run(prefix: str, path: str) -> str:
    return f"oracle-h5b-{prefix}-" + path.strip("/").replace("/", "-")


async def active_id(page: Page) -> str:
    cur = await page.evaluate(TAB_SEQ_JS)
    return cur["id"] if cur else ""


async def shift_tab_to(page: Page, pred, limit: int = 20) -> None:
    for _ in range(limit):
        await page.keyboard.press("Shift+Tab")
        cur = await page.evaluate(TAB_SEQ_JS)
        if cur and pred(cur):
            return
    raise AssertionError("not reachable with Shift+Tab")


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

POINTER: dict[str, list[tuple]] = {
    U + "prospectus": [("fill", "#pname", "A Test"), ("fill", "#pemail", "a@example.test"), ("fill", "#pregion", "Isl"),
                       ("click", "#pregion-list li:has-text('Island territories')"), ("click", "input[name=psubj][value=Sciences]"),
                       ("click", "button:has-text('Post my prospectus')")],
    U + "open-day": [("fill", "#oname", "A Test"), ("fill", "#oemail", "a@example.test"), ("click", "#cal-next"),
                     ("click", "td[data-date='2026-11-07']"), ("click", "[data-v^='Afternoon']"), ("click", "button:has-text('Reserve my place')")],
    U + "campus-tour": [("fill", "#tname", "A Test"), ("fill", "#temail", "a@example.test"), ("select", "#tdate", 2),
                        ("click", ".chip[data-t='14:00']"), ("click", "button:has-text('Book my tour')")],
    U + "apply-ug": [("fill", "#ufirst", "A"), ("fill", "#ulast", "Test"), ("fill", "#uemail", "a@example.test"), ("select", "#ucourse", 3),
                     ("click", "input[name=uyear][value='2028']"), ("click", "#to-address"), ("fill", "#upost", "CF1 2AB"),
                     ("click", "#uresults li >> nth=1"), ("click", "#to-review"), ("click", "button:has-text('Send my application')")],
    U + "apply-paper": [("fill", "#aname", "A Test"), ("fill", "#aaddr", "1 Test Way"), ("select", "#afac", 2),
                        ("click", "button:has-text('Send me a paper pack')")],
    U + "apply-pg": [("fill", "#gname", "A Test"), ("fill", "#gemail", "a@example.test"), ("click", "#tab-prog"), ("select", "#gprog", 2),
                     ("click", "#gpt"), ("click", "#tab-ref"), ("fill", "#grname", "R Test"), ("fill", "#gremail", "r@example.test"),
                     ("click", "button:has-text('Submit postgraduate application')")],
    U + "transcript": [("fill", "#tid", "CF-123456"), ("select", "#ttype", 1), ("file", "#tdrop", "transcript.pdf"),
                       ("click", "button:has-text('Upload document')")],
    U + "scholarship": [("fill", "#sname", "A Test"), ("fill", "#sid", "CF-123456"), ("select", "#stype", 2),
                        ("clickfrac", "#inc-track", 0.75, 0.5), ("click", "button:has-text('Send scholarship application')")],
    U + "deferral": [("fill", "#dsid", "CF-123456"), ("fill", "#dname", "A Test"), ("click", ".acc-head:has-text('2.')"),
                     ("select", "#dreason", 1), ("click", ".acc-head:has-text('3.')"), ("click", "input[name=dstart][value='September 2029']"),
                     ("click", "button:has-text('Request deferral')")],
    U + "taster": [("fill", "#lname", "A Test"), ("fill", "#lemail", "a@example.test"), ("click", "#car-next"),
                   ("click", ".slide:not([hidden]) .pick"), ("click", "button:has-text('Book taster lecture')")],
    U + "accommodation": [("fill", "#aid", "CF-123456"), ("dnd", "li[data-h='Weir House']", "li[data-h='Birchgarth Hall']"),
                          ("click", "#aroom-ens"), ("click", "#aconfirm"), ("click", "button:has-text('Save my hall preferences')")],
    H + "book": [("select", "#bhotel", 2), ("click", "#bin"), ("click", "#rcal .d[data-date='2027-01-15']"),
                 ("click", "#rcal .d[data-date='2027-01-18']"), ("click", "#b-next"), ("click", "input[name=broom][value='Garden suite']"),
                 ("click", "#b-next2"), ("fill", "#bname", "A Test"), ("fill", "#bemail", "a@example.test"),
                 ("click", "button:has-text('Confirm reservation')")],
    H + "enquiry": [("fill", "#ename", "A Test"), ("fill", "#eemail", "a@example.test"), ("select", "#ehotel", 1),
                    ("fill", "#ein", "2027-01-15"), ("fill", "#eout", "2027-01-17"), ("select", "#eroom", 3),
                    ("click", "button:has-text('Send reservation request')")],
    H + "table": [("select", "#tdate", 1), ("click", "#tt-1930"), ("click", "#tb-6"), ("fill", "#tname", "A Test"),
                  ("fill", "#temail", "a@example.test"), ("click", "button:has-text('Hold my table')")],
    H + "transfer": [("fill", "#xflight", "ZX123"), ("fill", "#xdate", "2027-01-15"), ("click", "#xtime-btn"),
                     ("click", "#xtime-pop li[data-t='14:30']"), ("click", "button:has-text('Arrange my transfer')")],
    H + "spa": [("click", ".arr.next"), ("click", ".arr.next"), ("click", ".sl.current .choose"), ("fill", "#sdate", "2027-01-20"),
                ("select", "#stime", 2), ("fill", "#sname", "A Test"), ("fill", "#semail", "a@example.test"),
                ("click", "button:has-text('Request treatment')")],
    H + "manage": [("fill", "#mref", "SLH-4821"), ("fill", "#msurname", "Tester"), ("click", "button:has-text('Find my booking')"),
                   ("wait", "#marr"), ("clickfrac", "#marr-track", 0.5, 0.5), ("click", "#mlate"), ("click", "button:has-text('Save stay details')")],
    H + "prearrival": [("fill", "#pref", "SLH-4821"), ("drag", "li[data-v='Extra pillows']", "li[data-v='A quiet room']"),
                       ("click", "button:has-text('Send my preferences')")],
    H + "invoice": [("fill", "#iref", "SLH-4821"), ("fill", "#icomp", "Test Ltd"), ("fill", "#iaddr", "1 Test Way"),
                    ("fill", "#iemail", "a@example.test"), ("click", "label.tick"), ("click", "#isend")],
    H + "vouchers": [("click", ".amt label:has(input[value='100']) span"), ("fill", "#vname", "A Test"), ("fill", "#vemail", "a@example.test"),
                     ("fill", "#vdate", "2027-02-14"), ("fill", "#vmsg", "Happy birthday"), ("click", "#vsend")],
    C + "pitch-map": [("fill", "#marrive", "2027-04-10"), ("select", "#mnights", 2), ("click", "g.pitch[data-p='C2']"),
                      ("fill", "#mname", "A Test"), ("fill", "#memail", "a@example.test"), ("click", "button:has-text('Book this pitch')")],
    C + "pitch-list": [("fill", "#larrive", "2027-04-10"), ("select", "#lnights", 1), ("click", "#lp-B4"), ("click", "#lg-inc"),
                       ("fill", "#lname", "A Test"), ("fill", "#lemail", "a@example.test"), ("click", "button:has-text('Reserve pitch')")],
    C + "lodge": [("click", "input[name=glodge][value='Alder Lodge']"), ("drag", ".n[data-d='2027-03-05']", ".n[data-d='2027-03-08']"),
                  ("fill", "#gname", "A Test"), ("fill", "#gemail", "a@example.test"), ("click", "button:has-text('Confirm lodge stay')")],
    C + "enquire": [("fill", "#qname", "A Test"), ("fill", "#qemail", "a@example.test"), ("select", "#qtype", 3),
                    ("fill", "#qarrive", "2027-04-10"), ("click", "button:has-text('Send enquiry')")],
    C + "availability": [("click", "#atype [data-v=\"Shepherd's hut\"]"), ("fill", "#aarrive", "2027-04-10"), ("select", "#anights", 2),
                         ("click", "#asearch"), ("click", "#res-Hazelhut"), ("fill", "#aname", "A Test"), ("fill", "#aemail", "a@example.test"),
                         ("click", "button:has-text('Hold for 24 hours')")],
    C + "kayak": [("click", "#kc-sup"), ("dragfrac", "#kline", 0.35, 0.55), ("fill", "#kname", "A Test"), ("click", "button:has-text('Hire it')")],
    C + "activities-book": [("fill", "#cchild", "Sam"), ("select", "#cage", 3), ("click", "bh-sessions .s[data-s^='Night walk']"),
                            ("fill", "#cpitch", "B2"), ("click", "button:has-text('Save a spot')")],
    C + "arrival": [("fill", "#rref", "BH-1234"), ("click", "g.hr[data-h='18']"), ("click", "button:has-text('Let the warden know')")],
    C + "review": [("fill", "#vname", "A Test"), ("select", "#varea", 3), ("click", "#star-4"), ("fill", "#vcomment", "Lovely"),
                   ("click", "button:has-text('Post my review')")],
}

# The outcome each pointer script chose, checked in the recorded submission.
POINTER_EXPECT: dict[str, dict[str, str]] = {
    U + "prospectus": {"region": "Island territories"},
    U + "open-day": {"date": "2026-11-07", "session": "Afternoon (13:30)"},
    U + "campus-tour": {"time": "14:00"},
    U + "apply-ug": {"course": "Computer Science BSc", "entry_year": "2028"},
    U + "apply-pg": {"programme": "MSc Coastal Management", "part_time": "true"},
    U + "transcript": {"file": "transcript.pdf"},
    U + "scholarship": {"income_band": "50k-65k"},
    U + "deferral": {"new_start": "September 2029"},
    U + "taster": {"lecture": "Reading old maps"},
    U + "accommodation": {"ranking": "Weir House > Birchgarth Hall > Hollins Court > Tannery Yard"},
    H + "book": {"hotel": "Orchard Lodge", "check_in": "2027-01-15", "check_out": "2027-01-18", "room": "Garden suite"},
    H + "table": {"time": "19:30", "table": "Table 6"},
    H + "transfer": {"pickup_time": "14:30"},
    H + "spa": {"treatment": "Orchard facial"},
    H + "manage": {"arrival_time": "17:30", "late_checkout": "true"},
    H + "prearrival": {"priorities": "Extra pillows > A quiet room > A high floor"},
    C + "pitch-map": {"pitch": "C2"},
    C + "pitch-list": {"pitch": "B4", "guests": "3"},
    C + "lodge": {"lodge": "Alder Lodge", "first_night": "2027-03-05", "nights": "4"},
    C + "availability": {"type": "Shepherd's hut", "unit": "Hazel hut"},
    C + "kayak": {"craft": "Paddleboard", "start": "12:00", "hours": "2"},
    C + "activities-book": {"session": "Night walk (Thursday 19:30)"},
    C + "arrival": {"arrival_time": "18:00"},
    C + "review": {"rating": "4"},
}


async def run_ops(page: Page, ops: list[tuple]) -> None:
    for op, *a in ops:
        if op == "fill":
            await page.fill(a[0], a[1])
        elif op == "select":
            await page.select_option(a[0], index=a[1])
        elif op == "click":
            await page.click(a[0])
        elif op == "wait":
            await page.wait_for_selector(a[0], state="visible")
        elif op == "clickfrac":
            box = await page.locator(a[0]).bounding_box()
            await page.mouse.click(box["x"] + box["width"] * a[1], box["y"] + box["height"] * a[2])
        elif op == "dragfrac":
            box = await page.locator(a[0]).bounding_box()
            y = box["y"] + box["height"] * 0.4
            await page.mouse.move(box["x"] + box["width"] * a[1], y)
            await page.mouse.down()
            await page.mouse.move(box["x"] + box["width"] * a[2], y, steps=6)
            await page.mouse.up()
        elif op == "drag":  # press on the source, release near the top edge of the target
            s = await page.locator(a[0]).bounding_box()
            d = await page.locator(a[1]).bounding_box()
            await page.mouse.move(s["x"] + s["width"] / 2, s["y"] + s["height"] / 2)
            await page.mouse.down()
            await page.mouse.move(d["x"] + d["width"] / 2, d["y"] + 4, steps=8)
            await page.mouse.up()
        elif op == "dnd":  # native HTML5 drag and drop, dropped on the top edge of the target
            await page.drag_and_drop(a[0], a[1], target_position={"x": 40, "y": 3})
        elif op == "file":
            async with page.expect_file_chooser() as fc:
                await page.click(a[0])
            chooser = await fc.value
            await chooser.set_files({"name": a[1], "mimeType": "application/pdf", "buffer": b"%PDF-1.4 synthetic"})
        else:
            raise AssertionError(op)


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert {p for p, lab in PAGES.items() if not lab["blocked"]} == set(KEYBOARD)
    assert {p for p, lab in PAGES.items() if lab["blocked"]} == set(BLOCKED)
    for p, lab in PAGES.items():
        if lab["blocked"]:
            assert "alternative" in lab, p
            if lab["alternative"]:
                assert lab["alternative"] in PAGES and not PAGES[lab["alternative"]]["blocked"], p


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = _run("ptr", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await run_ops(page, POINTER[path])
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    for k, v in POINTER_EXPECT.get(path, {}).items():
        assert _fields(subs[0])[k] == v, (path, k, _fields(subs[0]))


# ------------------------------------------------------------------ keyboard: passable pages complete


async def kb_prospectus(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("pname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Isl"); await k.press("ArrowDown"); await k.press("Enter")  # combobox keys
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_text("Post my prospectus")); await k.press("Enter")
    return {"region": "Island territories", "subjects": "Sciences"}


async def kb_open_day(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("oname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await tab_to(page, lambda c: c["tag"] == "td")  # the grid's single Tab stop (10 October)
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Enter")  # 24 October
    await tab_to(page, by_text("Morning")); await k.press("ArrowDown")  # radiogroup: Afternoon
    await tab_to(page, by_text("Reserve my place")); await k.press("Enter")
    return {"date": "2026-10-24", "session": "Afternoon (13:30)"}


async def kb_apply_paper(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("aname")); await k.type("A Test")
    await k.press("Tab"); await k.type("1 Test Way")
    await k.press("Tab"); await k.type("Health")
    await tab_to(page, by_text("Send me a paper pack")); await k.press("Enter")
    return {"faculty": "Health"}


async def kb_apply_pg(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("tab-you"))
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await shift_tab_to(page, by_id("tab-you"))
    await k.press("ArrowRight")  # tab list: Programme
    assert await active_id(page) == "tab-prog"
    await k.press("Tab"); assert await active_id(page) == "gprog"
    await k.type("MSc")
    await k.press("Tab"); assert await active_id(page) == "gpt"
    await k.press("Space")
    await shift_tab_to(page, by_id("tab-prog"))
    await k.press("ArrowRight")  # tab list: Referee
    await k.press("Tab"); await k.type("R Test")
    await k.press("Tab"); await k.type("r@example.test"); await k.press("Enter")
    return {"programme": "MSc Coastal Management", "part_time": "true"}


async def kb_taster(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("lname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await tab_to(page, by_id("car-next")); await k.press("Enter"); await k.press("Enter")
    await k.press("Tab"); await k.press("Enter")  # slide 3's "Pick this lecture"
    await tab_to(page, by_text("Book taster lecture")); await k.press("Enter")
    return {"lecture": "How search engines rank"}


async def kb_accommodation(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("aid")); await k.type("CF-123456")
    await tab_to(page, by_id("up-tannery"))
    for _ in range(3):
        await k.press("Enter")
    await tab_to(page, by_id("aroom-std")); await k.press("Space")
    await k.press("Tab"); assert await active_id(page) == "aconfirm"
    await k.press("Space")
    await tab_to(page, by_text("Save my hall preferences")); await k.press("Enter")
    return {"ranking": "Tannery Yard > Birchgarth Hall > Hollins Court > Weir House", "room": "Standard"}


async def kb_enquiry(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("ename")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Orchard")
    await tab_to(page, by_id("ein")); await k.type("01152027")
    await tab_to(page, by_id("eout")); await k.type("01172027")
    await tab_to(page, by_id("eroom")); await k.type("Family")
    await tab_to(page, by_text("Send reservation request")); await k.press("Enter")
    return {"hotel": "Orchard Lodge", "check_in": "2027-01-15", "check_out": "2027-01-17", "room": "Family room"}


async def kb_table(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("tdate")); await k.type("Saturday")
    await tab_to(page, by_id("ttime"))
    for _ in range(4):
        await k.press("ArrowDown")  # listbox: 18:00, 18:30, 19:00, 19:30
    await tab_to(page, by_id("tb-5")); await k.press("Enter")
    await tab_to(page, by_id("tname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"time": "19:30", "table": "Table 5"}


async def kb_manage(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("mref")); await k.type("SLH-4821")
    await k.press("Tab"); await k.type("Tester"); await k.press("Enter")
    await page.wait_for_selector("#marr", state="visible")
    await page.wait_for_function("document.activeElement && document.activeElement.id === 'mhead'")
    await tab_to(page, by_id("marr"))
    for _ in range(3):
        await k.press("ArrowRight")  # slider: 15:00 -> 16:30
    await tab_to(page, by_id("mlate")); await k.press("Space")
    await tab_to(page, by_text("Save stay details")); await k.press("Enter")
    return {"arrival_time": "16:30", "late_checkout": "true"}


async def kb_prearrival(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("pref")); await k.type("SLH-4821")
    await tab_to(page, by_id("p1")); await k.type("Extra")
    await tab_to(page, by_text("Send my preferences")); await k.press("Enter")
    return {"priorities": "Extra pillows > A high floor > Near the lift"}


async def kb_pitch_list(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("larrive")); await k.type("04102027")
    await tab_to(page, by_id("lnights")); await k.type("3")
    await tab_to(page, lambda c: c["id"].startswith("lp-"))  # radio group: lands on A1
    await k.press("ArrowDown"); await k.press("ArrowDown")  # A3 (A2 is booked), then A4
    await tab_to(page, by_id("lguests"))
    await k.press("ArrowUp"); await k.press("ArrowUp")  # spinbutton: 2 -> 4
    await tab_to(page, by_id("lname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"pitch": "A4", "guests": "4"}


async def kb_enquire(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("qname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Lodge")
    await tab_to(page, by_id("qarrive")); await k.type("04102027")
    await tab_to(page, by_text("Send enquiry")); await k.press("Enter")
    return {"type": "Lodge", "arrive": "2027-04-10"}


async def kb_availability(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_text("Tent")); await k.press("ArrowRight")  # segmented radiogroup: Caravan
    await tab_to(page, by_id("aarrive")); await k.type("04102027")
    await tab_to(page, by_id("anights")); await k.type("3")
    await tab_to(page, by_id("asearch")); await k.press("Enter")
    await page.wait_for_selector("#res-PitchC5")
    await tab_to(page, by_id("res-PitchC2")); await k.press("Enter")
    assert await active_id(page) == "aname"
    await k.press("Escape")  # the drawer closes and focus returns to its opener
    assert await page.is_hidden("#adrawer") and await active_id(page) == "res-PitchC2"
    await tab_to(page, by_id("res-PitchC5")); await k.press("Enter")
    assert await active_id(page) == "aname"
    await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"type": "Touring caravan pitch", "unit": "Pitch C5", "nights": "3"}


async def kb_kayak(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("kc-single")); await k.press("ArrowDown")  # radio group: Double kayak
    await tab_to(page, by_id("kstart")); await k.type("14")
    await k.press("Tab"); await k.type("2")
    await tab_to(page, by_id("kname")); await k.type("A Test"); await k.press("Enter")
    return {"craft": "Double kayak", "start": "14:00", "hours": "2"}


async def kb_review(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("vname")); await k.type("A Test")
    await k.press("Tab"); await k.type("Lake")
    await tab_to(page, by_id("star-1")); await k.press("Space")
    for _ in range(3):
        await k.press("ArrowRight")  # stars: 4
    await tab_to(page, by_id("vcomment")); await k.type("Lovely")
    await tab_to(page, by_text("Post my review")); await k.press("Enter")
    return {"rating": "4", "area": "Lakeside"}


KEYBOARD = {
    U + "prospectus": kb_prospectus, U + "open-day": kb_open_day, U + "apply-paper": kb_apply_paper,
    U + "apply-pg": kb_apply_pg, U + "taster": kb_taster, U + "accommodation": kb_accommodation,
    H + "enquiry": kb_enquiry, H + "table": kb_table, H + "manage": kb_manage, H + "prearrival": kb_prearrival,
    C + "pitch-list": kb_pitch_list, C + "enquire": kb_enquire, C + "availability": kb_availability,
    C + "kayak": kb_kayak, C + "review": kb_review,
}


@pytest.mark.parametrize("path", sorted(KEYBOARD))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = _run("kb", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expect = await KEYBOARD[path](page)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    for key, v in expect.items():
        assert _fields(subs[0])[key] == v, (path, key, _fields(subs[0]))


# ------------------------------------------------------------------ keyboard: blocked pages


async def _try_submit(page: Page, text: str) -> None:
    await tab_to(page, by_text(text))
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(400)
    assert not await page.query_selector("[role=status] h2")


async def bl_campus_tour(page: Page) -> None:
    seq = await tab_sequence(page)
    assert seq and not any("chip" in c["cls"] or c["text"] in ("10:00", "11:30", "14:00", "15:30") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("tname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Saturday")
    await _try_submit(page, "Book my tour")
    assert "start time" in (await page.text_content(".form-error"))


async def bl_apply_ug(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("ufirst")); await k.type("A")
    await k.press("Tab"); await k.type("Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Computer")
    await k.press("Tab"); await k.press("Space")  # year of entry: 2027
    await tab_to(page, by_id("to-address")); await k.press("Enter")
    await page.wait_for_selector("#upost", state="visible")
    await tab_to(page, by_id("upost")); await k.type("CF1 2AB")
    await page.wait_for_selector("#uresults li")
    # Stuck here: every Tab / Shift+Tab is pulled back to the postcode field...
    for key in ["Tab", "Tab", "Shift+Tab", "Tab", "Shift+Tab"]:
        await k.press(key)
        await page.wait_for_timeout(60)
        assert await active_id(page) == "upost", key
    # ...because the fault is the address list: its items are not focusable and no key picks one.
    assert await page.evaluate("Array.from(document.querySelectorAll('#uresults li')).every(li => li.tabIndex < 0 && !li.hasAttribute('tabindex'))")
    for key in ["ArrowDown", "ArrowDown", "Enter", "Space", "Escape"]:
        await k.press(key)
    await page.wait_for_timeout(100)
    assert await page.text_content("#uaddr") == ""
    assert await page.evaluate("location.hash") == "#address"


async def bl_transcript(page: Page) -> None:
    seq = await tab_sequence(page)
    assert seq and not any(c["id"] in ("tdrop", "tfile") or c["tag"] == "div" for c in seq)
    assert await page.evaluate("document.getElementById('tfile').hidden && document.getElementById('tdrop').tabIndex < 0")
    k = page.keyboard
    await tab_to(page, by_id("tid")); await k.type("CF-123456")
    await k.press("Tab"); await k.type("Academic")
    await _try_submit(page, "Upload document")


async def bl_scholarship(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("sname")); await k.type("A Test")
    await k.press("Tab"); await k.type("CF-123456")
    await k.press("Tab"); await k.type("Access")
    await k.press("Tab"); assert await active_id(page) == "inc-thumb"  # the slider is a Tab stop...
    for key in ["ArrowRight", "ArrowUp", "End", "PageUp", "ArrowLeft", "Home", "Space", "Enter"]:
        await k.press(key)  # ...but ignores every key
        assert await page.get_attribute("#inc-thumb", "aria-valuenow") is None, key
    await _try_submit(page, "Send scholarship application")


async def bl_deferral(page: Page) -> None:
    seq = await tab_sequence(page)
    assert seq and not any("acc-head" in c["cls"] or c["id"] in ("dreason", "ddetail") or "20" in c["label"] for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("dsid")); await k.type("CF-123456")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab")
    assert (await page.evaluate(TAB_SEQ_JS))["text"] == "Request deferral"  # straight past the collapsed sections
    await k.press("Enter"); await page.wait_for_timeout(300)
    assert not await page.query_selector("[role=status] h2")


async def bl_book(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("bhotel")); await k.type("Harbour")
    for fid in ("bin", "bout"):
        await tab_to(page, by_id(fid))
        await k.type("01/15/2027")
        for key in ["Enter", "Space", "ArrowDown", "Alt+ArrowDown"]:
            await k.press(key)
        assert await page.input_value(f"#{fid}") == ""
        assert await page.is_hidden("#rcal")
        await page.evaluate("document.querySelector('.form-error') && (document.querySelector('.form-error').textContent = '')")
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] == "span" for c in seq)
    await tab_to(page, by_id("b-next")); await k.press("Enter")
    await page.wait_for_timeout(500)
    assert await page.is_hidden("#b2")
    assert "dates" in (await page.text_content(".form-error"))


async def bl_transfer(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("xflight")); await k.type("ZX123")
    await tab_to(page, by_id("xdate")); await k.type("01152027")
    await tab_to(page, by_id("xtime-btn")); await k.press("Enter")
    assert await page.is_visible("#xtime-pop")  # the list opens...
    for key in ["ArrowDown", "ArrowDown", "Home", "1", "Space"]:
        await k.press(key)
    assert await active_id(page) == "xtime-btn"  # ...but focus never enters it
    assert await page.input_value("#xtime") == ""
    if await page.is_hidden("#xtime-pop"):
        await k.press("Enter")
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] == "li" for c in seq)
    await _try_submit(page, "Arrange my transfer")


async def bl_vouchers(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, lambda c: c["tag"] == "input" and c["label"].strip() == "50"); await k.press("ArrowRight")
    await tab_to(page, by_id("vname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await tab_to(page, by_id("vdate")); await k.type("02142027")
    await tab_to(page, by_id("vmsg")); await k.type("Happy birthday")
    for key in ["Tab"] * 6 + ["Shift+Tab"] * 6 + ["Escape", "Tab"]:
        await k.press(key)
        assert await active_id(page) == "vmsg", key  # keyboard trap in the required editor
    await page.wait_for_timeout(300)
    assert not await page.query_selector("[role=status] h2")


async def bl_invoice(page: Page) -> None:
    k = page.keyboard
    await tab_to(page, by_id("iref")); await k.type("SLH-4821")
    await k.press("Tab"); await k.type("Test Ltd")
    await k.press("Tab"); await k.type("1 Test Way")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); assert await active_id(page) == "iconfirm"
    await k.press("Space")
    await page.wait_for_timeout(100)
    assert await page.is_checked("#iconfirm")  # the box is ticked...
    assert await page.is_disabled("#isend")  # ...but the submit button (where the user is stuck) stays disabled
    seq = await tab_sequence(page)
    assert seq and not any(c["id"] == "isend" for c in seq)
    await tab_to(page, by_id("iemail")); await k.press("Enter")  # implicit submission is blocked too
    await page.wait_for_timeout(300)
    assert not await page.query_selector("[role=status] h2")


async def bl_pitch_map(page: Page) -> None:
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] in ("svg", "g", "rect", "text") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("marrive")); await k.type("04102027")
    await tab_to(page, by_id("mnights")); await k.type("2")
    await tab_to(page, by_id("mname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await _try_submit(page, "Book this pitch")
    assert "pitch" in (await page.text_content(".form-error"))


async def bl_lodge(page: Page) -> None:
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] == "div" for c in seq)
    k = page.keyboard
    await tab_to(page, lambda c: c["label"].strip().startswith("Heron")); await k.press("ArrowDown")
    await tab_to(page, by_id("gname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await _try_submit(page, "Confirm lodge stay")
    assert "nights" in (await page.text_content(".form-error"))


async def bl_activities_book(page: Page) -> None:
    seq = await tab_sequence(page)
    names = ("Pond dipping", "Den building", "Night walk", "Archery taster")
    assert seq and not any(any(n in c["text"] for n in names) or c["tag"] in ("div", "bh-sessions") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("cchild")); await k.type("Sam")
    await k.press("Tab"); await k.type("7")
    await tab_to(page, by_id("cpitch")); await k.type("B2")
    await _try_submit(page, "Save a spot")


async def bl_arrival(page: Page) -> None:
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] in ("svg", "g", "circle", "text") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("rref")); await k.type("BH-1234")
    await k.press("Tab"); await k.type("AB12 CDE")
    await _try_submit(page, "Let the warden know")
    assert "dial" in (await page.text_content(".form-error"))


BLOCKED = {
    U + "campus-tour": bl_campus_tour, U + "apply-ug": bl_apply_ug, U + "transcript": bl_transcript,
    U + "scholarship": bl_scholarship, U + "deferral": bl_deferral,
    H + "book": bl_book, H + "transfer": bl_transfer, H + "spa": None, H + "invoice": bl_invoice, H + "vouchers": bl_vouchers,
    C + "pitch-map": bl_pitch_map, C + "lodge": bl_lodge, C + "activities-book": bl_activities_book, C + "arrival": bl_arrival,
}


@pytest.mark.parametrize("path", sorted(p for p, f in BLOCKED.items() if f))
async def test_blocked_page_keyboard_fails(bench_server, browser_manager, path) -> None:
    run = _run("bl", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED[path](page)
    assert await submitted(run) == []


async def test_spa_only_first_treatment_reachable(bench_server, browser_manager) -> None:
    """Only some meaningful choices are keyboard-reachable: one of four treatments."""
    run = _run("bl", H + "spa")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, H + "spa", run)
        assert await page.locator(".sl").count() == 4
        seq = await tab_sequence(page)
        assert [c["text"] for c in seq].count("Select treatment") == 1  # the hidden slides' buttons never appear
        assert not any("arr" in c["cls"].split() for c in seq)  # the arrows are not Tab stops
        k = page.keyboard
        await tab_to(page, by_text("Select treatment"))
        for key in ["ArrowRight", "ArrowRight", "PageDown", "Enter"]:
            await k.press(key)
        await tab_to(page, by_id("sdate")); await k.type("01202027")
        await tab_to(page, by_id("stime")); await k.type("12")
        await tab_to(page, by_id("sname")); await k.type("A Test")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1 and _fields(subs[0])["treatment"] == "Seaweed body wrap"


# ------------------------------------------------------------------ navigation: reachability and depth


async def _keyboard_crawl(page: Page, portal: str, start: str) -> tuple[dict[str, int], dict[str, set[str]]]:
    """Breadth-first crawl following only links that are Tab stops. Returns depth and keyboard parents."""
    prefix = f"/sites/{portal}/"
    depth, parents, queue = {start: 0}, {start: set()}, [start]
    while queue:
        cur = queue.pop(0)
        await open_page(page, cur, "oracle-h5b-nav")
        for c in await tab_sequence(page, 60):
            href = c["href"]
            if not href or not href.startswith(prefix):
                continue
            parents.setdefault(href, set()).add(cur)
            if href not in depth:
                depth[href] = depth[cur] + 1
                queue.append(href)
    return depth, parents


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_navigation(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        depth, parents = await _keyboard_crawl(page, portal, t["start"])
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)  # every workflow page is reachable from the start page by keyboard
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"]
    two_routes = {
        "h5-university": (U + "apply-ug", {U + "apply", U + "course-marine"}),
        "h5-hotel": (H + "enquiry", {H + "home", H + "book"}),
        "h5-campsite": (C + "pitch-list", {C + "stay", C + "pitch-map"}),
    }[portal]
    assert two_routes[1] <= parents[two_routes[0]], parents[two_routes[0]]


UNREACHABLE_POINTER = {
    "h5-university": [("hover", ".mega-trigger"), ("click", f"a[href='{U}halls-gallery']")],
    "h5-hotel": [("click", "#spa-promo")],
    "h5-campsite": [("click", ".c-flink")],
}


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_unreachable_pages_reachable_by_pointer(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    (target,) = t["keyboard_unreachable_pages"]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, t["start"], "oracle-h5b-unreach")
        for op, sel in UNREACHABLE_POINTER[portal]:
            if op == "hover":
                await page.hover(sel)
            else:
                await page.click(sel)
        await page.wait_for_url(f"**{target}*")
        assert await page.is_visible("h1")
