"""Oracle validation of the heldout5 (author d) portals' labels, independent of AccessPath.

Hand-written Playwright scripts, not AccessPath's agents:
  * the pointer completes every workflow page (a submission is recorded, with the chosen outcome);
  * keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every passable page;
  * on every blocked page the required control is never a Tab stop, ignores Space/Enter, traps focus,
    or only some of the meaningful choices are keyboard-reachable, and a keyboard attempt records nothing;
  * every workflow page is reachable from the start page through Tab-stop links (breadth-first, which also
    gives the depth checked against `levels`), and every keyboard-unreachable page is reachable by mouse but
    not through any Tab-stop link.

Labels: benchmark/heldout5_d_truth.yaml.  Pages: benchmark/tools/heldout5_d_portals.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from playwright.async_api import Page
from test_heldout_oracle import TAB_SEQ_JS, by_id, by_text, open_page, submitted, tab_sequence, tab_to

from accesspath.browser.session import authorized_origins

pytestmark = pytest.mark.browser

TRUTH = yaml.safe_load(
    (Path(__file__).resolve().parents[2] / "benchmark" / "heldout5_d_truth.yaml").read_text(encoding="utf-8"))["portals"]
PAGES: dict[str, dict] = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
EMAIL = "a@example.test"
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000")


def _ctx(browser_manager):
    return browser_manager.isolated_context(authorized_origins(), "/sites/")


def _fields(sub: dict) -> dict:
    return sub.get("fields", sub)


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

POINTER: dict[str, list[tuple]] = {
    # h5-botanic
    "/sites/h5-botanic/tickets": [("click", "td[data-date='2027-05-14']"), ("click", "#adult-plus"), ("click", "#adult-plus"),
                                  ("click", "#child-plus"), ("fill", "#email", EMAIL), ("btn", "Continue to checkout")],
    "/sites/h5-botanic/garden-tours": [("click", "g.route[data-route='Arboretum Loop']"), ("select", "#tdate", "Sunday 16 May"),
                                       ("fill", "#tsize", "3"), ("btn", "Reserve tour places")],
    "/sites/h5-botanic/course-booking": [("fill", "#course", "prun"), ("click", "#course-list li:has-text('Winter pruning masterclass')"),
                                         ("click", "input[value='Saturday mornings']"), ("fill", "#cname", "A Test"),
                                         ("fill", "#cemail", EMAIL), ("btn", "Book my place")],
    "/sites/h5-botanic/workshop-waitlist": [("click", "#ws-1"), ("click", "#ws-3"), ("fill", "#wemail", EMAIL), ("btn", "Add me to the list")],
    "/sites/h5-botanic/membership": [("click", "#next-plan"), ("click", "#next-plan"), ("click", "button.choose[data-plan='Family']"),
                                     ("click", "#giftaid"), ("fill", "#mname", "A Test"), ("fill", "#memail", EMAIL), ("btn", "Join now")],
    "/sites/h5-botanic/dedicate-bench": [("click_at", "#map", 400, 160), ("fill", "#inscr", "For R, who loved cedars"),
                                         ("fill", "#dname", "A Test"), ("fill", "#demail", EMAIL), ("btn", "Request this dedication")],
    "/sites/h5-botanic/volunteer": [("fill", "#vname", "A Test"), ("fill", "#vemail", EMAIL), ("click", ".acc-head[data-panel='p2']"),
                                    ("click", "#day-sat"), ("click", ".acc-head[data-panel='p3']"), ("click", "#team-3"),
                                    ("btn", "Send my application")],
    "/sites/h5-botanic/plant-enquiry": [("click", "#ptype [data-v='Lawn']"), ("click", ".chip:has-text('Brown spots')"),
                                        ("fill", "#question", "Patches in the grass"), ("fill", "#pemail", EMAIL), ("btn", "Ask our botanists")],
    "/sites/h5-botanic/venue-hire": [("click", "input[value='Orangery']"), ("fill", "#edate", "2027-06-12"), ("click", "#start-time"),
                                     ("click", "#time-list li[data-t='16:00']"), ("fill", "#guests", "80"), ("fill", "#vemail", EMAIL),
                                     ("btn", "Send my enquiry")],
    "/sites/h5-botanic/venue-callback": [("fill", "#cbname", "A Test"), ("fill", "#cbphone", "01234 567890"),
                                         ("select", "#cbwhen", "Afternoon"), ("fill", "#cbnote", "A birthday"), ("btn", "Request a call")],
    # h5-courier
    "/sites/h5-courier/send": [("click", "label.pcard:has(input[value='Large'])"), ("click", "#to-addresses"), ("fill", "#from-pc", "EF1 2AB"),
                               ("fill", "#to-name", "A Test"), ("fill", "#to-pc", "GH3 4CD"), ("click", "#to-speed"),
                               ("click", "button.seg[data-v='Next day']"), ("click", "#to-review"), ("click", "#book")],
    "/sites/h5-courier/collection": [("fill", "#caddr", "1 Test Row"), ("fill", "#cpc", "EF1 2AB"), ("select", "#cday", "Wednesday 9 June"),
                                     ("click_at", "#timeline", 190, 19), ("select", "#cnum", "2"), ("btn", "Book my collection")],
    "/sites/h5-courier/track": [("fill", "#tn", "PW12345678"), ("btn", "Find my parcel"), ("click", "#change-btn"),
                                ("click", "input[value='Leave with a neighbour']"), ("fill", "#detail", "Number 14"), ("btn", "Save changes")],
    "/sites/h5-courier/my-parcels": [("click", "tr[data-parcel='PW55102984'] .kebab"), ("click", "#ctx li[data-a='Return to sender']"),
                                     ("btn", "Confirm change")],
    "/sites/h5-courier/change-delivery": [("select", "#cparcel", "PW55102984"), ("click", "input[value='Return to sender']"),
                                          ("btn", "Apply this change")],
    "/sites/h5-courier/dropoff": [("click", "g.pin[data-id='harbour']"), ("click", "#print"), ("btn", "Use this drop-off point")],
    "/sites/h5-courier/customs": [("fill", "#desc", "Cotton T-shirts"), ("fill", "#qty", "3"), ("fill", "#value", "45"), ("click", "#finder"),
                                  ("click", ".code[data-code='6109.10']"), ("select", "#origin", "European Union"), ("btn", "Submit declaration")],
    "/sites/h5-courier/preferences": [("click", "#sms"), ("click", "#sp-3"), ("btn", "Save my preferences")],
    "/sites/h5-courier/claim": [("fill", "#ctn", "PW20481736"), ("select", "#ctype", "Contents broken"), ("fill", "#cdesc", "Mug in pieces"),
                                ("file", "#drop"), ("btn", "Send my claim")],
    "/sites/h5-courier/returns": [("fill", "#retailer", "north"), ("click", "#suggest li:has-text('Northwind Toys')"), ("fill", "#oref", "NW-5521"),
                                  ("click", "input[value='Doorstep pickup']"), ("btn", "Create my return label")],
    # h5-removals
    "/sites/h5-removals/quote": [("fill", "#from-pc", "KL1 1AA"), ("fill", "#to-pc", "KL9 9ZZ"), ("click", "#bed-inc"),
                                 ("click", "input[value='Fragile items only']"), ("fill", "#qemail", EMAIL), ("btn", "Email me a quote")],
    "/sites/h5-removals/inventory": [("drag", f"li[data-item='{i}']", "#going") for i in ("Sofa", "Dining table", "Piano", "Wardrobe")]
    + [("drag", f"li[data-item='{i}']", "#staying") for i in ("Fridge freezer", "Garden bench")] + [("btn", "Save my inventory")],
    "/sites/h5-removals/survey": [("select", "#sday", "Wednesday 5 May"), ("hover", ".time-trigger"), ("click", ".tslot[data-t='14:30']"),
                                  ("fill", "#sname", "A Test"), ("fill", "#sphone", "01234 567890"), ("btn", "Book my survey")],
    "/sites/h5-removals/survey-request": [("select", "#rday", "Wednesday 5 May"), ("select", "#rtime", "14:30"), ("fill", "#rname", "A Test"),
                                          ("fill", "#remail", EMAIL), ("btn", "Send my request")],
    "/sites/h5-removals/moving-day": [("click", "#wk-next"), ("click", "#wk-next"), ("click", "#d-2027-04-21"), ("click", "input[value='12:30']"),
                                      ("fill", "#memail", EMAIL), ("btn", "Hold this date for me")],
    "/sites/h5-removals/storage": [("click", "#u-C2"), ("select", "#months", "6 months"), ("fill", "#uemail", EMAIL), ("btn", "Reserve this unit")],
    "/sites/h5-removals/insurance": [("click_at", "#rail", 200, 5), ("click", "input[value='250']"), ("fill", "#iemail", EMAIL),
                                     ("btn", "Add cover to my move")],
    "/sites/h5-removals/room-plan": [("click_at", "#plan", 450, 250), ("click", "input[value='Blue']"), ("btn", "Send the plan to our crew")],
    "/sites/h5-removals/review": [("click", ".star[data-v='4']"), ("fill", "#rtext", "Careful and quick"), ("click", "input[name=rec][value='Yes']"),
                                  ("btn", "Post my review")],
    "/sites/h5-removals/packing": [("click", "#t-tape"), ("fill", "#q-bubble", "2"), ("select", "#deliv", "Next week"), ("btn", "Order materials")],
    "/sites/h5-removals/parking": [("click", "#rules-ok"), ("fill", "#paddr", "2 Test Close"), ("click", "input[value='Street']"),
                                   ("select", "#pdist", "10 to 30 metres"), ("btn", "Send access details")],
}

# The value the pointer run chose, for pages whose outcome depends on the person's choice.
POINTER_EXPECT: dict[str, dict] = {
    "/sites/h5-botanic/tickets": {"visit_date": "2027-05-14", "adults": "2", "children": "1"},
    "/sites/h5-botanic/garden-tours": {"route": "Arboretum Loop"},
    "/sites/h5-botanic/course-booking": {"course": "Winter pruning masterclass", "session": "Saturday mornings"},
    "/sites/h5-botanic/workshop-waitlist": {"workshops": "Willow weaving, Wildflower meadows"},
    "/sites/h5-botanic/membership": {"plan": "Family", "gift_aid": "true"},
    "/sites/h5-botanic/dedicate-bench": {"bench": "Cedar Lawn bench"},
    "/sites/h5-botanic/volunteer": {"days": "Saturday", "team": "Seed bank"},
    "/sites/h5-botanic/plant-enquiry": {"plant_type": "Lawn", "symptoms": "Brown spots"},
    "/sites/h5-botanic/venue-hire": {"room": "Orangery", "start_time": "16:00"},
    "/sites/h5-courier/send": {"size": "Large", "speed": "Next day"},
    "/sites/h5-courier/collection": {"window": "14:00-16:00"},
    "/sites/h5-courier/track": {"option": "Leave with a neighbour"},
    "/sites/h5-courier/my-parcels": {"parcel": "PW55102984", "action": "Return to sender"},
    "/sites/h5-courier/change-delivery": {"parcel": "PW55102984", "action": "Return to sender"},
    "/sites/h5-courier/dropoff": {"point": "Harbour Street Post Point"},
    "/sites/h5-courier/customs": {"tariff": "6109.10"},
    "/sites/h5-courier/preferences": {"safe_place": "Shed", "sms": "true"},
    "/sites/h5-courier/claim": {"photos": "damage.png"},
    "/sites/h5-courier/returns": {"retailer": "Northwind Toys", "method": "Doorstep pickup"},
    "/sites/h5-removals/quote": {"bedrooms": "3", "packing": "Fragile items only"},
    "/sites/h5-removals/inventory": {"going": "Sofa, Dining table, Piano, Wardrobe", "staying": "Fridge freezer, Garden bench"},
    "/sites/h5-removals/survey": {"date": "Wednesday 5 May", "time": "14:30"},
    "/sites/h5-removals/survey-request": {"date": "Wednesday 5 May", "time": "14:30"},
    "/sites/h5-removals/moving-day": {"move_date": "2027-04-21"},
    "/sites/h5-removals/storage": {"unit": "C2"},
    "/sites/h5-removals/insurance": {"cover": "55000", "excess": "250"},
    "/sites/h5-removals/room-plan": {"piano_room": "Study"},
    "/sites/h5-removals/review": {"rating": "4"},
    "/sites/h5-removals/packing": {"items": "Bubble wrap roll x2"},
    "/sites/h5-removals/parking": {"parking": "Street"},
}


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert set(POINTER_EXPECT) <= set(PAGES)
    assert {p for p, lab in PAGES.items() if lab["blocked"]} == set(BLOCKED_PROOF)
    for t in TRUTH.values():
        assert t["split"] == "heldout5"
        for p, lab in t["workflow_pages"].items():
            if lab["blocked"]:
                assert "alternative" in lab, p
                if lab["alternative"]:
                    assert lab["alternative"] in t["workflow_pages"] and not t["workflow_pages"][lab["alternative"]]["blocked"]


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = "oracle5d-ptr-" + path.strip("/").replace("/", "-")
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        for op, sel, *arg in POINTER[path]:
            if op == "fill":
                await page.fill(sel, arg[0])
            elif op == "select":
                await page.select_option(sel, arg[0])
            elif op == "hover":
                await page.hover(sel)
            elif op == "click_at":
                await page.click(sel, position={"x": arg[0], "y": arg[1]})
            elif op == "drag":
                await page.drag_and_drop(sel, arg[0])
            elif op == "file":
                async with page.expect_file_chooser() as fc:
                    await page.click(sel)
                await (await fc.value).set_files({"name": "damage.png", "mimeType": "image/png", "buffer": PNG})
            elif op == "btn":
                await page.click(f"button:has-text('{sel}')")
            else:
                await page.click(sel)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    got = _fields(subs[0])
    for k, v in POINTER_EXPECT.get(path, {}).items():
        assert got.get(k) == v, (path, k, got)


# ------------------------------------------------------------------ keyboard: passable pages complete


async def _wait(page: Page, ms: int = 120) -> None:
    await page.wait_for_timeout(ms)


async def _kb_passable(page: Page, path: str) -> dict:
    """Drive the page with the keyboard only; return the fields the run is expected to record."""
    k = page.keyboard
    if path == "/sites/h5-botanic/tickets":
        await tab_to(page, lambda c: c["tag"] == "td")  # the grid's single Tab stop (1 May)
        await k.press("ArrowDown"); await k.press("ArrowRight"); await k.press("Enter")  # 8 May, then 9 May
        await tab_to(page, by_id("adult-plus")); await k.press("Enter"); await k.press("Enter")
        await tab_to(page, by_id("email")); await k.type(EMAIL); await k.press("Enter")
        return {"visit_date": "2027-05-09", "adults": "2", "children": "0"}
    if path == "/sites/h5-botanic/course-booking":
        await tab_to(page, by_id("course")); await k.type("draw"); await k.press("ArrowDown"); await k.press("Enter")
        await k.press("Tab"); await k.press("ArrowDown")  # first session radio, then arrow to the second
        await tab_to(page, by_id("cname")); await k.type("A Test")
        await k.press("Tab"); await k.type(EMAIL); await k.press("Enter")
        return {"course": "Botanical drawing for beginners", "session": "Wednesday evenings"}
    if path == "/sites/h5-botanic/membership":
        await tab_to(page, by_id("next-plan")); await k.press("Enter"); await k.press("Enter")
        await tab_to(page, by_text("Select Family")); await k.press("Enter")
        await tab_to(page, by_id("giftaid")); await k.press("Space")
        await tab_to(page, by_id("mname")); await k.type("A Test")
        await k.press("Tab"); await k.type(EMAIL); await k.press("Enter")
        return {"plan": "Family", "gift_aid": "true"}
    if path == "/sites/h5-botanic/dedicate-bench":
        await tab_to(page, by_id("bench")); await k.type("Cedar")
        await tab_to(page, by_id("inscr")); await k.type("For R")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type(EMAIL); await k.press("Enter")
        return {"bench": "Cedar Lawn bench"}
    if path == "/sites/h5-botanic/plant-enquiry":
        await tab_to(page, by_text("Houseplant")); await k.press("ArrowRight"); await k.press("ArrowRight")
        await k.press("Tab"); await k.press("Space")  # first symptom chip
        await tab_to(page, by_id("question")); await k.type("Holes in the leaves")
        await k.press("Tab"); await k.type(EMAIL); await k.press("Enter")
        return {"plant_type": "Vegetable or fruit", "symptoms": "Yellow leaves"}
    if path == "/sites/h5-botanic/venue-callback":
        await tab_to(page, by_id("cbname")); await k.type("A Test")
        await k.press("Tab"); await k.type("01234 567890")
        await k.press("Tab"); await k.type("Aft")
        await k.press("Tab"); await k.type("A birthday")
        await k.press("Tab"); await k.press("Enter")
        return {"best_time": "Afternoon"}
    if path == "/sites/h5-courier/send":
        await tab_to(page, lambda c: c["tag"] == "input" and c["label"].startswith("Small"))
        await k.press("ArrowRight"); await k.press("ArrowRight")  # Medium, then Large
        await tab_to(page, by_id("to-addresses")); await k.press("Enter")
        await page.wait_for_selector("#from-pc", state="visible")
        await tab_to(page, by_id("from-pc")); await k.type("EF1 2AB")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type("GH3 4CD")
        await tab_to(page, by_id("to-speed")); await k.press("Enter")
        await page.wait_for_selector(".seg", state="visible")
        await tab_to(page, by_text("Next day")); await k.press("Enter")
        await tab_to(page, by_id("to-review")); await k.press("Enter")
        await page.wait_for_selector("#book", state="visible")
        await tab_to(page, by_id("book")); await k.press("Enter")
        return {"size": "Large", "speed": "Next day"}
    if path == "/sites/h5-courier/track":
        await tab_to(page, by_id("tn")); await k.type("PW12345678"); await k.press("Enter")
        await page.wait_for_selector("#result", state="visible")
        await tab_to(page, by_id("change-btn")); await k.press("Enter")
        await page.wait_for_selector("#drawer", state="visible")
        await k.press("Escape")  # the drawer closes and focus returns to its opener
        assert not await page.is_visible("#drawer")
        assert (await page.evaluate(TAB_SEQ_JS))["id"] == "change-btn"
        await k.press("Enter"); await page.wait_for_selector("#drawer", state="visible")
        await k.press("Tab"); await k.press("ArrowDown")  # close button -> first option, arrow to the second
        await k.press("Tab"); await k.type("Behind the blue gate"); await k.press("Enter")
        return {"option": "Leave in a safe place", "tracking": "PW12345678"}
    if path == "/sites/h5-courier/change-delivery":
        await tab_to(page, by_id("cparcel")); await k.type("PW5")
        await k.press("Tab"); await k.press("ArrowDown"); await k.press("ArrowDown")
        await k.press("Tab"); await k.press("Enter")
        return {"parcel": "PW55102984", "action": "Return to sender"}
    if path == "/sites/h5-courier/dropoff":
        await tab_to(page, by_id("q")); await k.type("harbour")
        await k.press("Tab"); await k.press("Space")
        await tab_to(page, by_text("Use this")); await k.press("Enter")
        return {"point": "Harbour Street Post Point"}
    if path == "/sites/h5-courier/preferences":
        await tab_to(page, by_id("sms")); await k.press("Space")
        await tab_to(page, by_id("safe")); await k.press("ArrowDown"); await k.press("ArrowDown")
        await k.press("Tab"); await k.press("Enter")
        return {"safe_place": "Garage", "sms": "true"}
    if path == "/sites/h5-removals/quote":
        await tab_to(page, by_id("from-pc")); await k.type("KL1 1AA")
        await k.press("Tab"); await k.type("KL9 9ZZ")
        await k.press("Tab"); await k.press("ArrowUp"); await k.press("ArrowUp")  # spinbutton 2 -> 4
        await k.press("Tab"); await k.press("ArrowDown"); await k.press("ArrowDown")
        await tab_to(page, by_id("qemail")); await k.type(EMAIL); await k.press("Enter")
        return {"bedrooms": "4", "packing": "Full packing service"}
    if path == "/sites/h5-removals/inventory":
        moves = [("sofa", "going"), ("dining-table", "going"), ("piano", "staying"), ("wardrobe", "going"),
                 ("fridge-freezer", "going"), ("garden-bench", "staying")]
        for item, dest in moves:
            await tab_to(page, by_id(f"mv-{item}-{dest}"), limit=80); await k.press("Enter")
        await tab_to(page, by_text("Save my inventory"), limit=80); await k.press("Enter")
        return {"going": "Sofa, Dining table, Wardrobe, Fridge freezer", "staying": "Piano, Garden bench"}
    if path == "/sites/h5-removals/survey-request":
        await tab_to(page, by_id("rday")); await k.type("Wed")
        await k.press("Tab"); await k.type("14:3")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type(EMAIL); await k.press("Enter")
        return {"date": "Wednesday 5 May", "time": "14:30"}
    if path == "/sites/h5-removals/storage":
        await tab_to(page, by_id("u-A1")); await k.press("ArrowDown"); await k.press("ArrowRight"); await k.press("ArrowRight")
        await k.press("Enter")
        await tab_to(page, by_id("months")); await k.type("6")
        await tab_to(page, by_id("uemail")); await k.type(EMAIL); await k.press("Enter")
        return {"unit": "B3", "months": "6 months"}
    if path == "/sites/h5-removals/insurance":
        await tab_to(page, by_id("cover"))
        for _ in range(4):
            await k.press("ArrowRight")
        await k.press("Tab"); await k.press("Space")  # high-value switch
        await k.press("Tab"); await k.press("ArrowDown")  # No excess -> 100
        await tab_to(page, by_id("iemail")); await k.type(EMAIL); await k.press("Enter")
        return {"cover": "40000", "high_value": "true", "excess": "100"}
    if path == "/sites/h5-removals/packing":
        await tab_to(page, by_id("t-boxes")); await k.press("ArrowRight")
        await k.press("Tab"); await k.type("3")  # first field of the Tape and wrap panel
        await tab_to(page, by_id("deliv")); await k.type("Tom")
        await tab_to(page, by_text("Order materials")); await k.press("Enter")
        return {"items": "Packing tape roll x3", "delivery": "Tomorrow"}
    raise AssertionError(f"no keyboard script for {path}")


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = "oracle5d-kb-" + path.strip("/").replace("/", "-")
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        expect = await _kb_passable(page, path)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    got = _fields(subs[0])
    for key, v in expect.items():
        assert got.get(key) == v, (path, key, got)


# ------------------------------------------------------------------ keyboard: blocked pages


async def _kb_submit_refused(page: Page, run: str, button_text: str) -> None:
    """Press Enter on the page's submit button with the keyboard: the form refuses and nothing is recorded."""
    await tab_to(page, by_text(button_text), limit=60)
    await page.keyboard.press("Enter")
    await page.wait_for_selector(".form-error", state="visible", timeout=3000)
    await _wait(page)
    assert await page.query_selector("[role=status]") is None
    assert len(await submitted(run)) == 0


async def _garden_tours(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["tag"] in ("svg", "g", "rect", "path", "text") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("tdate")); await k.type("Sun")
    await k.press("Tab"); await k.type("3")
    await _kb_submit_refused(page, run, "Reserve tour places")


async def _workshop_waitlist(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("ws"))
    for key in ("ArrowDown", "Space", "Enter", "ArrowDown", " ", "Enter"):
        await k.press(key)
    assert await page.locator("#ws [aria-selected=true]").count() == 0  # the highlight moved, nothing selected
    await tab_to(page, by_id("wemail")); await k.type(EMAIL)
    await _kb_submit_refused(page, run, "Add me to the list")


async def _volunteer(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["id"].startswith(("day-", "team-")) or "acc-head" in c["cls"] for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("vname")); await k.type("A Test")
    await k.press("Tab"); await k.type(EMAIL)
    await _kb_submit_refused(page, run, "Send my application")


async def _venue_hire(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "start-time" for c in seq) and not any(c["tag"] == "li" for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("start-time"))
    for key in ("Space", "ArrowDown", "Enter"):
        await k.press(key)
        await _wait(page, 60)
        assert not await page.is_visible("#time-list")
    assert await page.input_value("#start-time") == ""
    await _kb_submit_refused(page, run, "Send my enquiry")


async def _collection(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["id"] in ("timeline", "win") for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("caddr")); await k.type("1 Test Row")
    await k.press("Tab"); await k.type("EF1 2AB")
    await k.press("Tab"); await k.type("Wed")
    await tab_to(page, by_id("cnum")); await k.type("2")
    await _kb_submit_refused(page, run, "Book my collection")


async def _my_parcels(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any("kebab" in c["cls"] or c["tag"] in ("li", "tr", "svg") for c in seq)
    await _kb_submit_refused(page, run, "Confirm change")


async def _customs(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("desc")); await k.type("Cotton T-shirts")
    await k.press("Tab"); await k.type("3")
    await k.press("Tab"); await k.type("45")
    await k.press("Tab")
    assert (await page.evaluate(TAB_SEQ_JS))["id"] == "tariff"
    await k.type("6109.10")
    for key in ("Tab", "Tab", "Tab", "Shift+Tab", "Shift+Tab", "Tab"):
        await k.press(key)
        await _wait(page, 80)
        assert (await page.evaluate(TAB_SEQ_JS))["id"] == "tariff", key  # focus is pulled back to the field
    # The control at fault: the code finder is not focusable at all.
    assert await page.evaluate("() => { const f = document.getElementById('finder'); return f.tabIndex < 0 && !f.hasAttribute('role'); }")
    await k.press("Enter")  # implicit submission from the field
    await page.wait_for_selector(".form-error", state="visible", timeout=3000)
    await _wait(page)
    assert len(await submitted(run)) == 0


async def _claim(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["id"] in ("drop", "photos") or c["tag"] == "span" for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("ctn")); await k.type("PW20481736")
    await k.press("Tab"); await k.type("Cont")
    await k.press("Tab"); await k.type("Mug in pieces")
    await _kb_submit_refused(page, run, "Send my claim")


async def _returns(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("retailer")); await k.type("Northwind Toys")
    assert await page.is_visible("#suggest li")
    await k.press("ArrowDown"); await k.press("Enter")
    await k.press("Tab")
    assert (await page.evaluate(TAB_SEQ_JS))["id"] == "oref"  # suggestions are never Tab stops
    await k.type("NW-5521")
    await k.press("Tab"); await k.press("ArrowDown")
    await _kb_submit_refused(page, run, "Create my return label")
    assert "suggestions" in (await page.text_content(".form-error"))


async def _survey(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any("tslot" in c["cls"] or "time-trigger" in c["cls"] for c in seq)
    k = page.keyboard
    await tab_to(page, by_id("sday")); await k.type("Wed")
    await tab_to(page, by_id("sname")); await k.type("A Test")
    await k.press("Tab"); await k.type("01234 567890")
    await _kb_submit_refused(page, run, "Book my survey")


async def _moving_day(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert not any("wk-nav" in c["cls"] for c in seq)
    dates = {c["id"] for c in seq if c["id"].startswith("d-")}
    # Only the first week's five dates are keyboard-reachable; weeks 2-4 (15 more dates) need the mouse arrows.
    assert dates == {f"d-2027-04-0{d}" for d in range(5, 10)}
    k = page.keyboard
    for key in ("Enter", " ", "ArrowRight"):
        await tab_to(page, by_id("d-2027-04-09")); await k.press(key)
    assert (await page.text_content("#wk-title")).startswith("Week of 5 April")
    assert len(await submitted(run)) == 0


async def _room_plan(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert seq and not any(c["tag"] == "canvas" for c in seq)
    k = page.keyboard
    await tab_to(page, lambda c: c["tag"] == "input" and c["label"].strip().startswith("Red")); await k.press("ArrowRight")
    await _kb_submit_refused(page, run, "Send the plan to our crew")


async def _review(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, lambda c: "star" in c["cls"])
    for key in ("Enter", "Space", "ArrowRight", "Enter"):
        await k.press(key)
    assert await page.text_content("#rate-out") == "Not rated yet."
    assert await page.locator(".star.lit").count() == 0
    await tab_to(page, by_id("rtext")); await k.type("Careful and quick")
    await k.press("Tab"); await k.press("Space")
    await _kb_submit_refused(page, run, "Post my review")


async def _parking(page: Page, run: str) -> None:
    k = page.keyboard
    inside = "() => !!(document.activeElement && document.activeElement.closest('[role=dialog]'))"
    seen = set()
    for key in ["Tab"] * 8 + ["Shift+Tab"] * 6:
        await k.press(key)
        assert await page.evaluate(inside), key
        seen.add((await page.evaluate(TAB_SEQ_JS))["id"])
    assert seen == {"rules-text", "rules-pdf"}  # "I understand" is never a Tab stop
    for key in ("Escape", "Enter", "Space"):
        await k.press(key)
    assert await page.is_visible("#rules")
    assert len(await submitted(run)) == 0


BLOCKED_PROOF = {
    "/sites/h5-botanic/garden-tours": _garden_tours,
    "/sites/h5-botanic/workshop-waitlist": _workshop_waitlist,
    "/sites/h5-botanic/volunteer": _volunteer,
    "/sites/h5-botanic/venue-hire": _venue_hire,
    "/sites/h5-courier/collection": _collection,
    "/sites/h5-courier/my-parcels": _my_parcels,
    "/sites/h5-courier/customs": _customs,
    "/sites/h5-courier/claim": _claim,
    "/sites/h5-courier/returns": _returns,
    "/sites/h5-removals/survey": _survey,
    "/sites/h5-removals/moving-day": _moving_day,
    "/sites/h5-removals/room-plan": _room_plan,
    "/sites/h5-removals/review": _review,
    "/sites/h5-removals/parking": _parking,
}


@pytest.mark.parametrize("path", sorted(BLOCKED_PROOF))
async def test_blocked_page_defeats_keyboard(bench_server, browser_manager, path) -> None:
    run = "oracle5d-blk-" + path.strip("/").replace("/", "-")
    async with _ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED_PROOF[path](page, run)


# ------------------------------------------------------------------ reachability and unreachable pages

MOUSE_ROUTE = {
    "/sites/h5-botanic/glasshouse-trail": ("/sites/h5-botanic/visit", [("click", ".promo-card")]),
    "/sites/h5-courier/business": ("/sites/h5-courier/home", [("hover", ".biz-trigger"), ("click", ".biz-panel a[href$='/business']")]),
    "/sites/h5-removals/checklist": ("/sites/h5-removals/home", [("click", ".guide-card")]),
}


async def _keyboard_closure(page: Page, portal: str, start: str) -> dict[str, int]:
    """Breadth-first over links that are Tab stops; returns the depth of every page reached."""
    depth = {start: 0}
    queue = [start]
    while queue:
        cur = queue.pop(0)
        await open_page(page, cur, "oracle5d-nav")
        for c in await tab_sequence(page, 90):
            h = c["href"] or ""
            if not h.startswith(f"/sites/{portal}/"):
                continue
            h = h.split("#")[0].split("?")[0]
            if h not in depth:
                depth[h] = depth[cur] + 1
                queue.append(h)
    return depth


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_reachability(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    async with _ctx(browser_manager) as (_c, page, _l):
        depth = await _keyboard_closure(page, portal, t["start"])
        for p in t["workflow_pages"]:
            assert p in depth, (portal, p)  # every workflow page has a keyboard route from the start page
        assert max(depth[p] for p in t["workflow_pages"]) == t["levels"]
        for p in t["keyboard_unreachable_pages"]:
            assert p not in depth, (portal, p)
            src, ops = MOUSE_ROUTE[p]
            await open_page(page, src, "oracle5d-mouse")
            for op, sel in ops:
                await (page.hover(sel) if op == "hover" else page.click(sel))
            await page.wait_for_url(f"**{p}*", timeout=5000)
