"""Oracle validation of heldout6 author c's portals (h6-marina, h6-allotments, h6-salon), independent of AccessPath.

Hand-written Playwright scripts, in the style of test_heldout_oracle.py:
- the pointer completes every workflow page (a submission is recorded, and the chosen outcome is in it);
- keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every passable page;
- on every blocked page the required control is never a Tab stop, ignores Space/Enter/arrows, traps Tab, or only some
  of the meaningful choices are keyboard-reachable;
- keyboard-unreachable pages have no keyboard route from the start page, but the pointer reaches them;
- every workflow page is reachable by keyboard from the start page, at the depth given by `levels`.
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

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout6_c_truth.yaml"
TRUTH = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
PORTAL_OF = {p: pid for pid, t in TRUTH.items() for p in t["workflow_pages"]}

# Same as test_heldout_oracle.TAB_SEQ_JS: follows focus into open shadow roots and same-origin iframes.
TAB_SEQ_JS = """() => { let e = document.activeElement;
  for (let i = 0; e && i < 10; i++) { if (e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
    else if (e.tagName === 'IFRAME' && e.contentDocument && e.contentDocument.activeElement !== e.contentDocument.body) e = e.contentDocument.activeElement; else break; }
  if (!e || e === document.body) return null;
  const lab = e.labels && e.labels[0] ? e.labels[0].textContent.trim() : '';
  return {tag: e.tagName.toLowerCase(), id: e.id, text: (e.textContent || '').trim().slice(0, 40), label: lab,
          href: e.getAttribute('href'), cls: e.className && e.className.baseVal === undefined ? e.className : ''}; }"""


async def tab_sequence(page: Page, limit: int = 40) -> list[dict]:
    seq: list[dict] = []
    for _ in range(limit):
        await page.keyboard.press("Tab")
        cur = await page.evaluate(TAB_SEQ_JS)
        if cur is None or (seq and cur == seq[0]):
            break
        seq.append(cur)
    return seq


async def tab_to(page: Page, pred, limit: int = 40) -> None:
    cur = await page.evaluate(TAB_SEQ_JS)
    if cur and pred(cur):
        return
    for _ in range(limit):
        await page.keyboard.press("Tab")
        cur = await page.evaluate(TAB_SEQ_JS)
        if cur and pred(cur):
            return
    raise AssertionError("not reachable with Tab")


async def focused(page: Page) -> dict | None:
    return await page.evaluate(TAB_SEQ_JS)


def by_id(i):
    return lambda c: c["id"] == i


async def submitted(run: str) -> list[dict]:
    return httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run}").json()["submissions"]


def fields_of(sub: dict) -> dict:
    return sub.get("fields", sub)


async def open_page(ctx_page: Page, path: str, run: str) -> Page:
    await ctx_page.goto(f"{get_settings().bench_origin}{path}?run={run}")
    return ctx_page


def run_id(prefix: str, path: str) -> str:
    return f"h6c-{prefix}-" + path.strip("/").replace("/", "-")


# ------------------------------------------------------------------ truth sanity


def test_truth_shape() -> None:
    blocked = [p for p, lab in PAGES.items() if lab["blocked"]]
    passable = [p for p, lab in PAGES.items() if not lab["blocked"]]
    assert len(blocked) >= 13 and len(passable) >= 13
    assert sum(len(t["keyboard_unreachable_pages"]) for t in TRUTH.values()) >= 2
    with_alt = 0
    for p in blocked:
        lab = PAGES[p]
        assert "alternative" in lab, p  # explicit null when there is none
        if lab["alternative"]:
            with_alt += 1
            alt = lab["alternative"]
            assert alt in PAGES and not PAGES[alt]["blocked"] and PORTAL_OF[alt] == PORTAL_OF[p], p
            assert "preserves_outcome" in lab, p
    assert with_alt >= 2
    for t in TRUTH.values():
        assert t["split"] == "heldout6" and isinstance(t["levels"], int)
        for p in t["workflow_pages"]:
            assert (Path(__file__).resolve().parents[2] / "benchmark" / (p.lstrip("/") + ".html")).exists(), p


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

# ops: fill, select (index), click, hover, drag (track, from-fraction, to-fraction), drag_to (src, dst),
#      clickat (sel, fx, fy), eval (js), fclick (frame, sel), ffill (frame, sel, text), expect ({field: value})
POINTER = {
    "/sites/h6-marina/berth-visitor": [("fill", "#vname", "Kittiwake"), ("fill", "#vloa", "9.5"), ("click", ".berth[data-berth='B9']"),
                                        ("select", "#vnights", 2), ("fill", "#vemail", "a@example.test"), ("click", "#vsubmit"),
                                        ("expect", {"berth": "B9", "nights": "2"})],
    "/sites/h6-marina/berth-annual": [("fill", "#aname", "A Test"), ("fill", "#aboat", "Tern, sloop"), ("drag", "#len-track", 0.1, 0.75),
                                       ("click", "input[name=pontoon][value=C]"), ("click", "#asubmit"), ("expect", {"pontoon": "C"})],
    "/sites/h6-marina/fuel": [("fill", "#fboat", "Kittiwake"), ("click", "text=Diesel + AdBlue"), ("click", "#lit-inc"), ("click", "#lit-inc"),
                               ("select", "#fwhen", 2), ("click", "#fsubmit"), ("expect", {"fuel": "Diesel and AdBlue", "litres": "40"})],
    "/sites/h6-marina/tides": [("select", "#tday", 3), ("click", "#tsubmit"), ("expect", {"day": "Wed 13 Jan"})],
    "/sites/h6-marina/haul-out": [("fill", "#hboat", "Kittiwake"), ("select", "#hwork", 1), ("click", "#d-17"), ("click", "#hh-up"),
                                   ("click", "#hh-up"), ("click", "#hh-up"), ("click", "#mm-up"), ("click", "#hsubmit"),
                                   ("expect", {"date": "2027-03-17", "time": "09:00"})],
    "/sites/h6-marina/antifoul": [("fill", "#fboat2", "Kittiwake"), ("select", "#fband", 2), ("click", "#sw-green"),
                                   ("click", "input[name=coats][value='2']"), ("click", "#afsubmit"), ("expect", {"colour": "Racing green", "coats": "2"})],
    "/sites/h6-marina/crane": [("fill", "#cboat", "Kittiwake"), ("click", "#job-trigger"), ("click", "li[data-job='Step mast']"),
                                ("fill", "#cmast", "11.2"), ("select", "#cdate", 2), ("click", "#csubmit"), ("expect", {"job": "Step mast"})],
    "/sites/h6-marina/office": [("fill", "#oname", "A Test"), ("fill", "#oemail", "a@example.test"), ("select", "#otopic", 1),
                                 ("fill", "#omsg", "Berth for a 9 m sloop"), ("click", "#osubmit")],
    "/sites/h6-marina/launch": [("fill", "#lreg", "TR4 1LR"), ("select", "#lcraft", 2), ("click", "#ld-20"), ("click", "#lsubmit"),
                                 ("expect", {"date": "2027-02-20"})],
    "/sites/h6-allotments/apply": [("fill", "#pname", "A Test"), ("fill", "#pemail", "a@example.test"), ("click", "#t-hl > .row"),
                                    ("click", "#t-hl-terrace > .row"), ("click", "#t-hl-terrace-half > .row"), ("click", "#psubmit"),
                                    ("expect", {"preference": "Hollins Lane site / Top terrace / Half plot"})],
    "/sites/h6-allotments/waitlist-check": [("fill", "#wref", "FB-1042"), ("fill", "#wsurname", "Test"), ("click", "#wsubmit")],
    "/sites/h6-allotments/seed-swap": [("fill", "#svariety", "Crimson Flowered"), ("select", "#scat", 1), ("fill", "#sdesc", "Heritage broad bean"),
                                        ("click", "#ssubmit")],
    "/sites/h6-allotments/tool-shed": [("fill", "#tname", "A Test"), ("eval", "document.getElementById('vlist').scrollTop = 1300"),
                                        ("click", ".vrow[data-tool='Shredder #2']"), ("select", "#tweekend", 1), ("click", "#tsubmit"),
                                        ("expect", {"tool": "Shredder #2"})],
    "/sites/h6-allotments/plot-swap": [("fill", "#scurrent", "14"), ("drag_to", "#token", ".tile[data-plot='19']"), ("select", "#sreason", 1),
                                        ("click", "#swsubmit"), ("expect", {"target_plot": "19"})],
    "/sites/h6-allotments/water-rota": [("fill", "#rplot", "14"), ("click", "#wk-4"), ("select", "#rduty", 2), ("click", "#rsubmit"),
                                         ("expect", {"week": "25 to 31 May"})],
    "/sites/h6-allotments/committee-vote": [("fill", "#vmember", "M-220"), ("click", "label:has(#m1-against)"), ("click", "label:has(#m2-abstain)"),
                                             ("click", "#vsubmit"), ("expect", {"motion1": "Against", "motion2": "Abstain"})],
    "/sites/h6-allotments/ballot-text": [("fill", "#bmember", "M-220"), ("select", "#bm1", 2), ("select", "#bm2", 3), ("click", "#bsubmit"),
                                          ("expect", {"motion1": "Against", "motion2": "Abstain"})],
    "/sites/h6-allotments/shop-order": [("fill", "#oname", "A Test"), ("click", ".q-btn[data-for='q-compost'][data-d='1']"),
                                         ("click", ".q-btn[data-for='q-compost'][data-d='1']"), ("click", "#deliver"), ("fill", "#dplot", "14"),
                                         ("click", "#osubmit"), ("expect", {"compost": "2", "delivery": "yes"})],
    "/sites/h6-allotments/inspection": [("clickat", "#iplan", 80 / 420, 205 / 240), ("click", "input[value='Water leak']"),
                                         ("fill", "#idesc", "Trough overflowing"), ("click", "#isubmit"), ("expect", {"location": "Water trough"})],
    "/sites/h6-allotments/volunteer": [("fill", "#hname", "A Test"), ("fill", "#hemail", "a@example.test"), ("click", ".acc-head[data-panel='p-tours']"),
                                        ("click", "#sh-tours-2"), ("click", "#hsubmit"), ("expect", {"shifts": "Plot tours, 12:00 to 14:00"})],
    "/sites/h6-salon/book": [("click", "input[value='Balayage']"), ("click", "#to-stylist"), ("click", "#st-idris"), ("click", "#to-when"),
                              ("select", "#bday", 2), ("fill", "#btime", "10:3"), ("click", "#bt-1030"), ("click", "#to-details"),
                              ("fill", "#bname", "A Test"), ("fill", "#bphone", "07700 900000"), ("click", "#confirm"),
                              ("expect", {"service": "Balayage", "stylist": "Idris", "day": "Wed 20 Jan", "time": "10:30"})],
    "/sites/h6-salon/colour-consult": [("fill", "#cname", "A Test"), ("fill", "#cphone", "07700 900000"), ("click", "#sh-chestnut"),
                                        ("click", "input[value='Saturday morning']"), ("click", "#csubmit"), ("expect", {"shade": "Chestnut"})],
    "/sites/h6-salon/nails": [("select", "#ntreat", 1), ("click", ".design[data-v='Chrome']"), ("hover", "#ntime"), ("click", "#ns-1530"),
                               ("fill", "#nname", "A Test"), ("click", "#nsubmit"), ("expect", {"time": "15:30", "design": "Chrome"})],
    "/sites/h6-salon/gift-voucher": [("fill", "#grecip", "A Friend"), ("click", ".preset[data-v='100']"), ("fill", "cf-message textarea", "Happy birthday"),
                                      ("click", "input[value='Collect from the salon']"), ("click", "#gsubmit"),
                                      ("expect", {"amount": "100", "message": "Happy birthday"})],
    "/sites/h6-salon/my-bookings": [("select", "#creason", 1), ("click", "#cancel-3"),
                                     ("expect", {"appointment": "Blow-dry with Idris, Sat 13 Feb at 09:15"})],
    "/sites/h6-salon/shop": [("click", "cf-product[name='Curl cream'] .add"), ("click", "cf-product[name='Argan repair oil'] .add"),
                              ("fill", "#sname", "A Test"), ("fill", "#sphone", "07700 900000"), ("click", "#ssubmit"),
                              ("expect", {"items": "Curl cream, Argan repair oil"})],
    "/sites/h6-salon/loyalty": [("fill", "#lname", "A Test"), ("fill", "#lemail", "a@example.test"), ("click", "#sw-terms"), ("click", "#lsubmit")],
    "/sites/h6-salon/stylists": [("click", "#chip-bridal"), ("click", "#fshow"), ("expect", {"specialisms": "Bridal", "matches": "Rowan, Mirela"})],
    "/sites/h6-salon/patch-test": [("fclick", "#pt-frame", "#pd-thu"), ("fclick", "#pt-frame", "#pt-1415"), ("ffill", "#pt-frame", "#pname", "A Test"),
                                    ("fclick", "#pt-frame", "#pbook"), ("expect", {"day": "Thu 21 Jan", "time": "14:15"})],
}


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert {p for p, lab in PAGES.items() if not lab["blocked"]} == set(KEYBOARD)
    assert {p for p, lab in PAGES.items() if lab["blocked"]} == set(BLOCKED)


async def _center(page: Page, sel: str) -> tuple[float, float]:
    box = await page.locator(sel).first.bounding_box()
    assert box, sel
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = run_id("ptr", path)
    expect: dict = {}
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        for op, *a in POINTER[path]:
            if op == "fill":
                await page.fill(a[0], a[1])
            elif op == "select":
                await page.select_option(a[0], index=a[1])
            elif op == "hover":
                await page.hover(a[0])
            elif op == "click":
                await page.click(a[0])
            elif op == "eval":
                await page.evaluate(a[0])
            elif op == "drag":
                box = await page.locator(a[0]).bounding_box()
                y = box["y"] + box["height"] / 2
                await page.mouse.move(box["x"] + box["width"] * a[1], y)
                await page.mouse.down()
                await page.mouse.move(box["x"] + box["width"] * a[2], y, steps=8)
                await page.mouse.up()
            elif op == "drag_to":
                x0, y0 = await _center(page, a[0])
                x1, y1 = await _center(page, a[1])
                await page.mouse.move(x0, y0)
                await page.mouse.down()
                await page.mouse.move(x1, y1, steps=10)
                await page.mouse.up()
            elif op == "clickat":
                box = await page.locator(a[0]).bounding_box()
                await page.mouse.click(box["x"] + box["width"] * a[1], box["y"] + box["height"] * a[2])
            elif op == "fclick":
                await page.frame_locator(a[0]).locator(a[1]).click()
            elif op == "ffill":
                await page.frame_locator(a[0]).locator(a[1]).fill(a[2])
            elif op == "expect":
                expect = a[0]
            else:
                raise AssertionError(op)
        await page.wait_for_selector("[role=status] h2", timeout=6000)
    subs = await submitted(run)
    assert len(subs) == 1
    got = fields_of(subs[0])
    for k, v in expect.items():
        assert got.get(k) == v, (k, got)


# ------------------------------------------------------------------ keyboard: passable pages complete


async def kb_berth_visitor(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("vname")); await k.type("Kittiwake")
    await k.press("Tab"); await k.type("9.5")
    await k.press("Tab")
    assert (await focused(page))["id"] == "vberth"  # the SVG plan is skipped; the list is the next stop
    await k.type("C14")
    await k.press("Tab"); await k.type("3")
    await k.press("Tab"); await k.type("crew@example.test")
    await k.press("Tab"); await k.press("Enter")
    return {"berth": "C14", "nights": "3"}


async def kb_fuel(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("fboat")); await k.type("Kittiwake")
    await k.press("Tab"); await k.press("ArrowRight")  # first segment focused, arrow checks the next
    await tab_to(page, by_id("lit-inc")); await k.press("Enter"); await k.press("Space")
    await k.press("Tab"); await k.type("Aft")
    await k.press("Tab"); await k.press("Enter")
    return {"fuel": "Petrol (unleaded)", "litres": "40", "arriving": "Afternoon (12:00 to 17:00)"}


async def kb_tides(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("tday")); await k.type("Thu")
    await k.press("Tab"); await k.type("Inner")
    await k.press("Tab"); await k.press("Enter")
    return {"day": "Thu 14 Jan", "station": "Inner lock gate"}


async def kb_haul_out(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("hboat")); await k.type("Kittiwake")
    await k.press("Tab"); await k.type("Store")
    await k.press("Tab")
    assert (await focused(page))["id"] == "d-1"
    await k.press("ArrowDown"); await k.press("ArrowRight"); await k.press("ArrowRight"); await k.press("ArrowRight"); await k.press("ArrowRight")
    await k.press("Enter")  # 12 March
    await k.press("Tab")
    assert (await focused(page))["id"] == "hh"
    await k.press("ArrowUp"); await k.press("ArrowUp")  # 07 -> 08
    await k.press("Tab")
    assert (await focused(page))["id"] == "mm"
    await k.press("ArrowUp"); await k.press("ArrowUp")  # 00 -> 15
    await k.press("Tab"); await k.type("Navy")
    await k.press("Tab"); await k.press("Enter")
    return {"date": "2027-03-12", "time": "08:15", "antifoul": "Navy", "work": "Store ashore"}


async def kb_office(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("oname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Annual")
    await k.press("Tab"); await k.type("Annual berth for a 9.5 m sloop, pontoon C please")
    await k.press("Tab"); await k.press("Enter")
    return {"topic": "Annual berth application"}


async def kb_apply(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("pname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab")
    assert (await focused(page))["id"] == "t-fr"
    await k.press("ArrowDown")  # Hollins Lane site
    await k.press("ArrowRight"); await k.press("ArrowRight")  # expand, first child: Brook side
    await k.press("ArrowDown")  # Top terrace
    await k.press("ArrowRight"); await k.press("ArrowRight")  # expand, first child: Half plot
    await k.press("ArrowDown")  # Full plot
    await k.press("Enter")
    await k.press("Tab"); await k.press("Enter")
    return {"preference": "Hollins Lane site / Top terrace / Full plot"}


async def kb_waitlist(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("wref")); await k.type("HL-2210")
    await k.press("Tab"); await k.type("Test")
    await k.press("Tab"); await k.press("Enter")
    return {"reference": "HL-2210"}


async def kb_seed_swap(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("svariety")); await k.type("Crimson Flowered")
    await k.press("Tab"); await k.type("Bro")
    await k.press("Tab"); await k.type("3")
    await tab_to(page, by_id("sdesc")); await k.type("Heritage broad bean with red flowers")
    await k.press("Tab"); await k.press("Enter")
    return {"crop": "Broad beans", "packets": "3", "description": "Heritage broad bean with red flowers"}


async def kb_ballot_text(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("bmember")); await k.type("M-220")
    await k.press("Tab"); await k.type("Ag")
    await k.press("Tab"); await k.type("For")
    await k.press("Tab"); await k.press("Enter")
    return {"motion1": "Against", "motion2": "For"}


async def kb_shop_order(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("oname")); await k.type("A Test")
    await k.press("Tab")
    assert (await focused(page))["id"] == "q-manure"
    for _ in range(3):
        await k.press("ArrowUp")
    await k.press("Tab"); await k.press("PageUp"); await k.press("ArrowDown")  # compost 4
    await k.press("Tab")  # potatoes stay 0
    await k.press("Tab")
    assert (await focused(page))["id"] == "deliver"
    await k.press("Space")
    await k.press("Tab"); await k.type("14")
    await k.press("Tab"); await k.press("Enter")
    return {"manure": "3", "compost": "4", "potatoes": "0", "delivery": "yes", "plot": "14"}


async def kb_inspection(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("iloc")); await k.type("Comp")
    await k.press("Tab"); await k.press("ArrowDown")  # first radio focused, arrow checks the second
    await k.press("Tab"); await k.type("Gate off its hinge")
    await k.press("Tab"); await k.press("Enter")
    return {"location": "Compost bays", "problem": "Broken fence or gate"}


async def kb_book(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, lambda c: c["tag"] == "input" and c["label"].startswith("Cut"))
    await k.press("ArrowDown"); await k.press("ArrowDown")  # Balayage
    await k.press("Tab"); await k.press("Enter")
    assert "step=stylist" in page.url
    await k.press("Tab")
    assert (await focused(page))["id"] == "stylist"
    await k.press("ArrowDown"); await k.press("ArrowDown")  # Any -> Rowan -> Tamsin
    await tab_to(page, by_id("to-when")); await k.press("Enter")
    assert "step=when" in page.url
    await k.press("Tab"); await k.type("Fri")
    await k.press("Tab"); await k.type("14:")
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Enter")  # 14:00 -> 14:15
    assert await page.input_value("#btime") == "14:15"
    await tab_to(page, by_id("to-details")); await k.press("Enter")
    assert "step=details" in page.url
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("07700 900000")
    await tab_to(page, by_id("confirm")); await k.press("Enter")
    return {"service": "Balayage", "stylist": "Tamsin", "day": "Fri 22 Jan", "time": "14:15"}


async def kb_colour(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("cname")); await k.type("A Test")
    await k.press("Tab"); await k.type("07700 900000")
    await k.press("Tab")
    assert (await focused(page))["id"] == "sh-copper"
    for _ in range(3):
        await k.press("ArrowRight")  # copper -> ash -> chestnut -> rose gold
    await k.press("Tab"); await k.press("Space")  # Weekday evening
    await tab_to(page, by_id("csubmit")); await k.press("Enter")
    return {"shade": "Rose gold", "when": "Weekday evening"}


async def kb_gift(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("grecip")); await k.type("A Friend")
    await tab_to(page, by_id("gv-amount")); await k.press("End")
    for _ in range(4):
        await k.press("ArrowLeft")  # 200 -> 180
    await k.press("Tab")
    assert (await focused(page))["tag"] == "textarea"  # inside the cf-message shadow root
    await k.type("Treat yourself")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_id("gsubmit")); await k.press("Enter")
    return {"amount": "180", "message": "Treat yourself", "delivery": "Collect from the salon"}


async def kb_my_bookings(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("creason")); await k.type("Tra")
    await tab_to(page, by_id("cancel-2")); await k.press("Enter")
    return {"appointment": "Full head colour with Tamsin, Fri 5 Feb at 13:30", "reason": "Travel problems"}


async def kb_stylists(page: Page) -> dict:
    k = page.keyboard
    await tab_to(page, by_id("chip-curly")); await k.press("Enter")
    await tab_to(page, by_id("fday")); await k.type("Sat")
    await k.press("Tab"); await k.press("Enter")
    return {"specialisms": "Curly hair", "day": "Sat", "matches": "Rowan, Idris"}


KEYBOARD = {
    "/sites/h6-marina/berth-visitor": kb_berth_visitor,
    "/sites/h6-marina/fuel": kb_fuel,
    "/sites/h6-marina/tides": kb_tides,
    "/sites/h6-marina/haul-out": kb_haul_out,
    "/sites/h6-marina/office": kb_office,
    "/sites/h6-allotments/apply": kb_apply,
    "/sites/h6-allotments/waitlist-check": kb_waitlist,
    "/sites/h6-allotments/seed-swap": kb_seed_swap,
    "/sites/h6-allotments/ballot-text": kb_ballot_text,
    "/sites/h6-allotments/shop-order": kb_shop_order,
    "/sites/h6-allotments/inspection": kb_inspection,
    "/sites/h6-salon/book": kb_book,
    "/sites/h6-salon/colour-consult": kb_colour,
    "/sites/h6-salon/gift-voucher": kb_gift,
    "/sites/h6-salon/my-bookings": kb_my_bookings,
    "/sites/h6-salon/stylists": kb_stylists,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = run_id("kb", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expect = await KEYBOARD[path](page)
        await page.wait_for_selector("[role=status] h2", timeout=6000)
    subs = await submitted(run)
    assert len(subs) == 1
    got = fields_of(subs[0])
    for k, v in expect.items():
        assert got.get(k) == v, (k, got)


async def test_toast_undo_by_keyboard(bench_server, browser_manager) -> None:
    """my-bookings: the toast's Undo is a real Tab stop and restores the appointment without sending anything."""
    run = "h6c-undo"
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, "/sites/h6-salon/my-bookings", run)
        k = page.keyboard
        await tab_to(page, by_id("creason")); await k.type("Ill")
        await tab_to(page, by_id("cancel-1")); await k.press("Enter")
        await tab_to(page, by_id("undo")); await k.press("Enter")
        assert (await focused(page))["id"] == "cancel-1"
        await page.wait_for_timeout(3200)
        assert await page.is_visible("#cancel-1")
    assert await submitted(run) == []


# ------------------------------------------------------------------ keyboard: blocked pages


async def _no_submission_by_keyboard(page: Page, run: str, submit_id: str) -> None:
    await tab_to(page, by_id(submit_id), limit=60)
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(400)
    assert not await page.locator("[role=status] h2").count()
    assert await submitted(run) == []


async def bl_berth_annual(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("aname")); await k.type("A Test")
    await k.press("Tab"); await k.type("Tern")
    await k.press("Tab")
    assert (await focused(page))["id"] == "len"  # the slider is a Tab stop ...
    for key in ["ArrowRight", "ArrowUp", "PageUp", "End", "Home", "ArrowLeft", "Space", "Enter"]:
        await k.press(key)
    assert await page.get_attribute("#len", "aria-valuenow") == "10"  # ... but ignores every key
    await k.press("Tab"); await k.press("ArrowDown")  # a pontoon is chosen
    await _no_submission_by_keyboard(page, run, "asubmit")
    assert "slider" in (await page.text_content(".form-error"))


async def bl_antifoul(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "afsubmit" for c in seq)
    assert not any(c["id"].startswith("sw-") for c in seq)


async def bl_crane(page: Page, run: str) -> None:
    k = page.keyboard
    seq = await tab_sequence(page, 60)
    assert not any(c["id"] == "job-trigger" or c["tag"] == "li" for c in seq)  # the control at fault
    await page.reload()
    await tab_to(page, by_id("cboat")); await k.type("Kittiwake")
    await k.press("Tab")
    assert (await focused(page))["id"] == "cmast"
    await k.type("11.2")
    for _ in range(6):
        await k.press("Tab")
        assert (await focused(page))["id"] == "cmast"  # where the keyboard user gets stuck
    assert await page.is_visible("#cmast-err")
    assert await submitted(run) == []


async def bl_launch(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "lsubmit" for c in seq)
    assert not any(c["tag"] == "td" for c in seq)


async def bl_tool_shed(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "tsubmit" for c in seq)
    assert not any("vrow" in (c["cls"] or "") for c in seq)
    # the scroll container may take focus; arrow keys only scroll it and never choose a tool
    if any(c["id"] == "vlist" for c in seq):
        await page.reload()
        await tab_to(page, by_id("vlist"))
        for key in ["ArrowDown", "ArrowDown", "Space", "Enter"]:
            await page.keyboard.press(key)
        assert (await page.text_content("#tout")) == "No tool chosen."


async def bl_plot_swap(page: Page, run: str) -> None:
    k = page.keyboard
    seq = await tab_sequence(page, 60)
    assert not any("tile" in (c["cls"] or "") for c in seq)
    await page.reload()
    await tab_to(page, by_id("scurrent")); await k.type("14")
    await k.press("Tab")
    assert (await focused(page))["id"] == "token"  # the marker takes focus ...
    for key in ["Space", "Enter", "ArrowRight", "ArrowDown", "Enter"]:
        await k.press(key)
    assert "Swap to plot" not in await page.text_content("#swap-out")  # ... but keys never drop it
    await k.press("Tab"); await k.type("Less")
    await _no_submission_by_keyboard(page, run, "swsubmit")


async def bl_water_rota(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "rsubmit" for c in seq)
    assert [c["id"] for c in seq if c["id"].startswith("wk-")] == ["wk-1"]  # only the first week is a Tab stop
    await page.reload()
    await tab_to(page, by_id("wk-1"))
    for key in ["ArrowRight", "ArrowDown", "End", "ArrowRight"]:
        await page.keyboard.press(key)
        assert (await focused(page))["id"] == "wk-1"  # arrows do not move to the other weeks
    await page.keyboard.press("Space")
    checked = await page.eval_on_selector_all("[role=radio][aria-checked=true]", "els => els.map(e => e.id)")
    assert checked == ["wk-1"]


async def bl_committee_vote(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "vsubmit" for c in seq)
    assert not any(c["id"].startswith(("m1-", "m2-")) for c in seq)


async def bl_volunteer(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "hsubmit" for c in seq)
    assert not any(c["id"].startswith("sh-") or "acc-head" in (c["cls"] or "") for c in seq)


async def bl_nails(page: Page, run: str) -> None:
    k = page.keyboard
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "nsubmit" for c in seq)
    assert not any(c["id"].startswith("ns-") for c in seq)
    await page.reload()
    await tab_to(page, by_id("ntime"))
    for key in ["Enter", "Space", "ArrowDown"]:
        await k.press(key)
    assert not await page.is_visible("#nt-pop")
    await k.press("Tab")
    assert not (await focused(page))["id"].startswith("ns-")


async def bl_shop(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "ssubmit" for c in seq)
    assert not any(c["text"].startswith("Add to bag") for c in seq)


async def bl_loyalty(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("lname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await tab_to(page, by_id("sw-terms"))
    for key in ["Space", "Enter"]:
        await k.press(key)
    assert await page.get_attribute("#sw-terms", "aria-checked") == "false"
    await _no_submission_by_keyboard(page, run, "lsubmit")


async def bl_patch_test(page: Page, run: str) -> None:
    seq = await tab_sequence(page, 60)
    assert any(c["id"] == "pbook" for c in seq)  # the sequence does enter the iframe
    assert not any(c["id"].startswith(("pd-", "pt-")) for c in seq)


BLOCKED = {
    "/sites/h6-marina/berth-annual": bl_berth_annual,
    "/sites/h6-marina/antifoul": bl_antifoul,
    "/sites/h6-marina/crane": bl_crane,
    "/sites/h6-marina/launch": bl_launch,
    "/sites/h6-allotments/tool-shed": bl_tool_shed,
    "/sites/h6-allotments/plot-swap": bl_plot_swap,
    "/sites/h6-allotments/water-rota": bl_water_rota,
    "/sites/h6-allotments/committee-vote": bl_committee_vote,
    "/sites/h6-allotments/volunteer": bl_volunteer,
    "/sites/h6-salon/nails": bl_nails,
    "/sites/h6-salon/shop": bl_shop,
    "/sites/h6-salon/loyalty": bl_loyalty,
    "/sites/h6-salon/patch-test": bl_patch_test,
}


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if lab["blocked"]))
async def test_blocked_page_keyboard_barrier(bench_server, browser_manager, path) -> None:
    run = run_id("bl", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED[path](page, run)
    assert await submitted(run) == []


# ------------------------------------------------------------------ reachability


async def _keyboard_crawl(page: Page, portal: str, start: str) -> tuple[dict[str, int], dict[str, set[str]]]:
    """Breadth-first over the links that are Tab stops, page by page. Returns depth and linking pages per path."""
    prefix = f"/sites/{portal}/"
    depth, parents, queue = {start: 0}, {start: set()}, [start]
    while queue:
        cur = queue.pop(0)
        await open_page(page, cur, "h6c-crawl")
        for c in await tab_sequence(page, 90):
            h = (c["href"] or "").split("?")[0].split("#")[0]
            if not h.startswith(prefix):
                continue
            parents.setdefault(h, set()).add(cur)
            if h not in depth:
                depth[h] = depth[cur] + 1
                queue.append(h)
    return depth, parents


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_reachability(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        depth, parents = await _keyboard_crawl(page, portal, t["start"])
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"]
    if t["levels"] >= 2:
        deep = [p for p in t["workflow_pages"] if depth[p] >= 2]
        assert any(len(parents[p]) >= 2 for p in deep), "some deep page should have two routes"


UNREACHABLE_POINTER = {
    "/sites/h6-marina/yard-prices": [("click", "main a[href='/sites/h6-marina/boatyard']"), ("click", ".m-card-link")],
    "/sites/h6-allotments/site-map": [("hover", ".sites-menu"), ("click", ".sites-list a")],
    "/sites/h6-salon/careers": [("click", "#careers-banner")],
}


@pytest.mark.parametrize("path", sorted(UNREACHABLE_POINTER))
async def test_unreachable_pages_reached_by_pointer(bench_server, browser_manager, path) -> None:
    portal = path.split("/")[2]
    assert path in TRUTH[portal]["keyboard_unreachable_pages"]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, TRUTH[portal]["start"], "h6c-unreach")
        for op, sel in UNREACHABLE_POINTER[path]:
            if op == "hover":
                await page.hover(sel)
            else:
                await page.click(sel)
        await page.wait_for_url(f"**{path}*")
