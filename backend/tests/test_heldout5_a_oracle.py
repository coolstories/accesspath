"""Oracle validation of heldout5 author a's portals (h5-zoo, h5-creditunion, h5-observatory).

Hand-written Playwright scripts, independent of AccessPath's engine, proving every label in
benchmark/heldout5_a_truth.yaml:

* the pointer completes every workflow page (a submission is recorded, with the chosen outcome);
* keyboard input alone (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) completes every passable
  page, and records the choice the script made;
* on every blocked page the required control is never a Tab stop, ignores Space/Enter, traps focus,
  or only some of the meaningful choices are keyboard-reachable;
* keyboard-unreachable pages have no keyboard route from the start page but can be reached by mouse;
* every workflow page has a keyboard route from the start page, and the portal's depth matches `levels`.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from tests.test_heldout_oracle import open_page, submitted

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout5_a_truth.yaml"
TRUTH: dict = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES: dict[str, dict] = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
PASSABLE = sorted(p for p, lab in PAGES.items() if not lab["blocked"])
BLOCKED = sorted(p for p, lab in PAGES.items() if lab["blocked"])

# Describes the focused element, descending into shadow roots and same-origin iframes.
FOCUS_JS = """() => { let e = document.activeElement;
  for (let i = 0; e && i < 10; i++) { if (e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
    else if (e.tagName === 'IFRAME' && e.contentDocument && e.contentDocument.activeElement !== e.contentDocument.body) e = e.contentDocument.activeElement; else break; }
  if (!e || e === document.body) return null;
  const anc = []; for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) anc.push(typeof p.className === 'string' ? p.className : '');
  return {tag: e.tagName.toLowerCase(), id: e.id, role: e.getAttribute('role') || '', type: e.getAttribute('type') || '',
          name: e.getAttribute('name') || '', label: e.getAttribute('aria-label') || '',
          cls: typeof e.className === 'string' ? e.className : '', text: (e.textContent || '').trim().slice(0, 50),
          href: e.getAttribute('href'), data: Object.assign({}, e.dataset), anc: anc.join(' | ')}; }"""


async def focused(page: Page) -> dict | None:
    return await page.evaluate(FOCUS_JS)


async def stops(page: Page, limit: int = 120) -> list[dict]:
    """Press Tab repeatedly and return each focused element, stopping at a wrap-around, at the end of
    the document, or when focus stops moving (a trap)."""
    seq: list[dict] = []
    for _ in range(limit):
        await page.keyboard.press("Tab")
        cur = await focused(page)
        if cur is None or (seq and (cur == seq[0] or cur == seq[-1])):
            break
        seq.append(cur)
    return seq


async def tab_to(page: Page, pred, limit: int = 80) -> None:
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


def by_label(t):
    return lambda c: c["label"] == t


def by_name(n):
    return lambda c: c["name"] == n


def ctx(browser_manager, read_only: bool = False):
    if read_only:
        return browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True)
    return browser_manager.isolated_context(authorized_origins(), "/sites/")


async def fields_of(run: str) -> dict:
    subs = await submitted(run)
    assert len(subs) == 1, subs
    s = subs[0]
    return s.get("fields", s) if isinstance(s, dict) else {}


def run_id(kind: str, path: str) -> str:
    return f"h5a-{kind}-" + path.strip("/").replace("/", "-")


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

Z, C, O = "/sites/h5-zoo", "/sites/h5-creditunion", "/sites/h5-observatory"
SUBMIT = "button[type=submit]"

POINTER: dict[str, list[tuple]] = {
    f"{Z}/tickets": [("select", "#tday", "Saturday 12 September 2026"), ("click", "#sess [data-v=Twilight]"),
                     ("click", "[data-for=adults][data-step='1']"), ("click", "[data-for=adults][data-step='1']"),
                     ("click", "[data-for=children][data-step='1']"), ("click", SUBMIT)],
    f"{Z}/encounter": [("click", ".car-arrow.next"), ("click", ".car-slide:not([hidden]) .pick"), ("select", "#edate", "Sunday 20 September 2026"),
                       ("fill", "#ename", "A Test"), ("fill", "#eemail", "a@example.test"), ("click", SUBMIT)],
    f"{Z}/encounter-list": [("click", "input[value='Red panda meet-and-greet']"), ("select", "#ldate", "Saturday 26 September 2026"),
                            ("fill", "#lname", "A Test"), ("fill", "#lemail", "a@example.test"), ("click", SUBMIT)],
    f"{Z}/adopt": [("click", "#an-4"), ("click", "label.tier:has-text('Keeper')"), ("fill", "#arecip", "Sam"),
                   ("fill", "#aemail", "a@example.test"), ("click", SUBMIT)],
    f"{Z}/membership": [("click", ".plan-card[data-plan='Family Plus']"), ("fill", "#mname", "A Test"), ("fill", "#memail", "a@example.test"), ("click", SUBMIT)],
    f"{Z}/volunteer": [("fill", "#vname", "A Test"), ("fill", "#vemail", "a@example.test"), ("click", "#tab-avail"),
                       ("click", "input[value=Sundays]"), ("click", "#tab-int"), ("select", "#vrole", "Gardens and grounds"), ("click", SUBMIT)],
    f"{Z}/school-trip": [("fill", "#teacher", "A Test"), ("fill", "#school", "Birch"), ("click", "#suggest li:has-text('Birchfield Primary')"),
                         ("fill", "#pupils", "28"), ("select", "#yeargroup", "Years 3 and 4"), ("select", "#tripdate", "Wednesday 7 October 2026"),
                         ("fill", "#temail", "a@example.test"), ("click", SUBMIT)],
    f"{Z}/camp": [("fill", "#cname", "A Test"), ("select", "#cage", "9"), ("click", "#wk-1"), ("click", "#wk-3"),
                  ("fill", "#gemail", "a@example.test"), ("click", SUBMIT)],
    f"{Z}/feedback": [("click", "label[for=star2]"), ("select", "#fav", "Giraffe house"), ("click", SUBMIT)],
    f"{Z}/picnic": [("click", ".shelter[data-shelter='Oak Grove shelter']"), ("select", "#pdate", "Sunday 4 October 2026"),
                    ("fill", "#psize", "12"), ("fill", "#pname", "A Test"), ("click", SUBMIT)],
    f"{C}/open-account": [("click", "#atype [data-v='Youth saver']"), ("fill", "#guardian", "B Test"), ("fill", "#oname", "A Test"),
                          ("fill", "#odob", "04/12/2012"), ("fill", "#oemail", "a@example.test"), ("click", SUBMIT)],
    f"{C}/open-account-form": [("select", "#ftype", "Everyday checking"), ("fill", "#fname", "A Test"), ("fill", "#fdob", "04/12/1990"),
                               ("fill", "#femail", "a@example.test"), ("click", "#felig"), ("click", SUBMIT)],
    f"{C}/loan-apply": [("click_at", "#amt-slider", 90, 14), ("select", "#purpose", "Car or vehicle"), ("click", "#to2"),
                        ("click", "label:has-text('60 months')"), ("click", "#to3"), ("fill", "#lname", "A Test"),
                        ("fill", "#lemail", "a@example.test"), ("click", "#lconsent"), ("click", SUBMIT)],
    f"{C}/transfer": [("select", "#from", "Everyday checking ..3384"), ("select", "#to", "Share savings ..1021"), ("fill", "#tamt", "75"),
                      ("click", "#review"), ("click", "#confirm")],
    f"{C}/card-lock": [("click", "#next-card"), ("click", "#next-card"), ("click", "input[value='Report stolen']"), ("click", "#sms"), ("click", SUBMIT)],
    f"{C}/skip-payment": [("click", "input[value='Auto loan ..1182']"), ("click", "td[data-m='2027-05']"), ("click", SUBMIT)],
    f"{C}/goals": [("drag", "li[data-goal='New car'] .grip", "li[data-goal='Emergency fund']"), ("select", "#monthly", "$250"), ("click", SUBMIT)],
    f"{C}/branch-appt": [("click", "button.branch-btn:has-text('Harbour Street')"), ("select", "#breason", "Mortgage"), ("wait", ".slot"),
                         ("click", ".slot >> nth=2"), ("fill", "#bname", "A Test"), ("fill", "#bemail", "a@example.test"), ("click", SUBMIT)],
    f"{C}/dispute": [("click", "tr[data-txn='TX-30874'] .kebab"), ("click", "#ctx [data-act=dispute]"), ("click", "input[value='Charged twice']"),
                     ("fill", "#details", "Two charges on one day"), ("click", SUBMIT)],
    f"{C}/alerts": [("click", "#sw-dep"), ("fill", "#mobile", "5550102233"), ("click", "input[value=Both]"), ("click", SUBMIT)],
    f"{C}/travel-notice": [("click", "#add-trip"), ("select", "#region", "Europe"), ("fill", "#depart", "10/01/2026"), ("fill", "#ret", "10/15/2026"),
                           ("click", "#trip-save"), ("fill", "#away-phone", "555-010-2233"), ("click", SUBMIT)],
    f"{O}/planetarium-seats": [("select", "#show", "Northern Lights"), ("click", "input[name=time][value='15:00']"), ("click", "circle[data-seat='C5']"),
                               ("fill", "#semail", "a@example.test"), ("click", SUBMIT)],
    f"{O}/telescope-night": [("fill", "#session", "Jup"), ("click", "#session-list li"), ("fill", "#tname", "A Test"),
                             ("fill", "#temail", "a@example.test"), ("click", SUBMIT)],
    f"{O}/workshop": [("select", "#wdate", "Saturday 7 November 2026"), ("click", "input[value=Advanced]"), ("click", "#acc2-btn"),
                      ("click", "input[value=Tripod]"), ("click", "#acc3-btn"), ("fill", "#wname", "A Test"), ("fill", "#wemail", "a@example.test"), ("click", SUBMIT)],
    f"{O}/scope-time": [("select", "#target", "Orion Nebula (M42)"), ("select", "#night", "Tue 15 Sep"),
                        ("click", ".wheel[data-unit=h] .item[data-v='23']"), ("click", ".wheel[data-unit=m] .item[data-v='30']"),
                        ("fill", "#memno", "40213"), ("click", SUBMIT)],
    f"{O}/observing-log": [("click_at", "#sky", 230, 130), ("click_at", "#mag-track", 10, 5), ("fill", "#seen", "09/12/2026 21:40"),
                           ("fill", "#oemail", "a@example.test"), ("click", SUBMIT)],
    f"{O}/dome-rental": [("click", ".ical-nav[data-d='1']"), ("click", ".cal-cell[data-date='2026-11-20']"), ("click", "input[value='Corporate evening']"),
                         ("fill", "#hguests", "40"), ("fill", "#hname", "A Test"), ("fill", "#hemail", "a@example.test"), ("click", SUBMIT)],
    f"{O}/sky-alerts": [("click", ".switch[data-v=Aurora]"), ("click", ".switch[data-v='Meteor shower']"), ("select", "#aregion", "Coast"),
                        ("fill", "#aemail", "a@example.test"), ("click", SUBMIT)],
    f"{O}/school-visit": [("hover", ".dd-label"), ("click", "button[data-prog='Journey to Mars (ages 8-11)']"), ("fill", "#sclass", "28"),
                          ("select", "#sdate", "Week of 12 October"), ("fill", "#steach", "a@example.test"), ("click", SUBMIT)],
    f"{O}/lecture": [("click", "#lec-1"), ("click", "#lec-3"), ("click", "input[value='In the dome']"), ("fill", "#lname", "A Test"),
                     ("fill", "#lemail", "a@example.test"), ("click", SUBMIT)],
    f"{O}/gift-voucher": [("click", ".vals label:has(input[value='100'])"), ("click", "#delivery-btn"), ("click", "#delivery-menu [data-v='Posted card']"),
                          ("fill", "#vto", "B Test"), ("fill", "#vemail", "a@example.test"), ("click", SUBMIT)],
}

# The outcome each pointer script chose, as recorded in the submission.
POINTER_EXPECT: dict[str, dict] = {
    f"{Z}/tickets": {"session": "Twilight", "adults": 2, "children": 1},
    f"{Z}/encounter": {"encounter": "Giraffe feeding platform"},
    f"{Z}/encounter-list": {"encounter": "Red panda meet-and-greet"},
    f"{Z}/adopt": {"animal": "Komodo dragon (Ember)", "pack": "Keeper pack"},
    f"{Z}/membership": {"plan": "Family Plus"},
    f"{Z}/school-trip": {"school": "Birchfield Primary"},
    f"{Z}/camp": {"weeks": "Week 2: 27-31 July; Week 4: 10-14 August"},
    f"{Z}/feedback": {"stars": 2},
    f"{Z}/picnic": {"shelter": "Oak Grove shelter"},
    f"{C}/open-account": {"account_type": "Youth saver"},
    f"{C}/loan-apply": {"term_months": 60, "purpose": "Car or vehicle"},
    f"{C}/transfer": {"from": "Everyday checking ..3384", "to": "Share savings ..1021", "amount": "75.00"},
    f"{C}/card-lock": {"card": "Holiday club debit card ending 0926", "action": "Report stolen", "text_confirmation": True},
    f"{C}/skip-payment": {"month": "2027-05", "loan": "Auto loan ..1182"},
    f"{C}/goals": {"order": "New car > Emergency fund > Holiday > Home deposit"},
    f"{C}/dispute": {"transaction": "TX-30874", "reason": "Charged twice"},
    f"{C}/travel-notice": {"region": "Europe"},
    f"{O}/planetarium-seats": {"seat": "C5", "time": "15:00", "show": "Northern Lights"},
    f"{O}/telescope-night": {"session": "Sat 26 Sep: Jupiter's cloud belts"},
    f"{O}/scope-time": {"start_time": "23:30"},
    f"{O}/observing-log": {"magnitude": -8},
    f"{O}/dome-rental": {"date": "2026-11-20", "package": "Corporate evening"},
    f"{O}/sky-alerts": {"alerts": "Aurora, Meteor shower"},
    f"{O}/school-visit": {"programme": "Journey to Mars (ages 8-11)"},
    f"{O}/lecture": {"lectures": "21 Oct: Hunting exoplanets; 18 Nov: Dark skies and light pollution"},
    f"{O}/gift-voucher": {"value": 100, "delivery": "Posted card"},
}


async def _drag(page: Page, src: str, dst: str) -> None:
    a = await page.locator(src).bounding_box()
    b = await page.locator(dst).bounding_box()
    await page.mouse.move(a["x"] + a["width"] / 2, a["y"] + a["height"] / 2)
    await page.mouse.down()
    for i in range(1, 9):
        await page.mouse.move(a["x"] + a["width"] / 2, a["y"] + (b["y"] + 4 - a["y"]) * i / 8)
    await page.mouse.up()


def test_every_page_has_oracle_scripts() -> None:
    assert set(POINTER) == set(PAGES)
    assert set(KEYBOARD) == set(PASSABLE)
    assert set(BLOCKED_PROOFS) == set(BLOCKED)
    for p in BLOCKED:
        assert "alternative" in PAGES[p], p


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = run_id("ptr", path)
    async with ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        for op, sel, *arg in POINTER[path]:
            if op == "fill":
                await page.fill(sel, arg[0])
            elif op == "select":
                await page.select_option(sel, label=arg[0])
            elif op == "hover":
                await page.hover(sel)
            elif op == "wait":
                await page.wait_for_selector(sel)
            elif op == "click_at":
                await page.click(sel, position={"x": arg[0], "y": arg[1]})
            elif op == "drag":
                await _drag(page, sel, arg[0])
            else:
                await page.click(sel)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    fields = await fields_of(run)
    for k, v in POINTER_EXPECT.get(path, {}).items():
        assert str(fields.get(k)) == str(v), (path, k, fields)  # the server stores values as text


# ------------------------------------------------------------------ keyboard: passable pages complete


async def kb_tickets(page: Page, k) -> dict:
    await tab_to(page, by_id("tday")); await k.type("Sat")
    await k.press("Tab"); assert (await focused(page))["data"].get("v") == "Morning"
    await k.press("ArrowRight")
    await k.press("Tab"); assert (await focused(page))["id"] == "adults"
    await k.press("ArrowUp"); await k.press("ArrowUp")
    await k.press("Tab"); await k.press("ArrowUp")
    await k.press("Tab"); await k.press("Enter")
    return {"session": "Afternoon", "adults": 2, "children": 1, "day": "Saturday 12 September 2026"}


async def kb_encounter_list(page: Page, k) -> dict:
    await tab_to(page, by_name("enc")); await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("ArrowDown")
    await k.press("Tab"); await k.type("Sun")
    await k.press("Tab"); await k.type("2")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"encounter": "Reptile house keeper talk", "guests": "2"}


async def kb_adopt(page: Page, k) -> dict:
    await tab_to(page, by_id("animals")); await k.press("ArrowDown"); await k.press("ArrowDown")
    await k.press("Tab"); await k.press("ArrowRight")
    await k.press("Tab"); await k.type("Sam")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"animal": "Rockhopper penguin (Pebble)", "pack": "Plush pack"}


async def kb_volunteer(page: Page, k) -> dict:
    await tab_to(page, by_id("vname")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Shift+Tab"); await k.press("Shift+Tab")
    assert (await focused(page))["id"] == "tab-about"
    await k.press("ArrowRight")
    await k.press("Tab"); await k.press("Tab"); await k.press("Tab"); await k.press("Space")  # Saturdays
    for _ in range(3):
        await k.press("Shift+Tab")
    assert (await focused(page))["id"] == "tab-avail"
    await k.press("ArrowRight")
    await k.press("Tab"); assert (await focused(page))["id"] == "vrole"
    await k.type("Gard")
    await k.press("Tab"); await k.press("Enter")
    return {"availability": "Saturdays", "role": "Gardens and grounds"}


async def kb_feedback(page: Page, k) -> dict:
    await tab_to(page, by_id("star1"))
    for _ in range(3):
        await k.press("ArrowRight")
    await k.press("Tab"); await k.type("Pen")
    await k.press("Tab"); await k.type("More benches please")
    await k.press("Tab"); await k.press("Enter")
    return {"stars": 4, "highlight": "Penguins at Rocky Shore"}


async def kb_picnic(page: Page, k) -> dict:
    await tab_to(page, by_id("shelter-list")); await k.type("Sav")
    await k.press("Tab"); await k.type("Sun")
    await k.press("Tab"); await k.type("12")
    await k.press("Tab"); await k.type("A Test"); await k.press("Enter")
    return {"shelter": "Savannah View shelter", "date": "Sunday 4 October 2026"}


async def kb_open_account_form(page: Page, k) -> dict:
    await tab_to(page, by_id("ftype")); await k.type("Every")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("04/12/1990")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.press("Space")
    await k.press("Tab"); await k.press("Enter")
    return {"account_type": "Everyday checking"}


async def kb_loan_apply(page: Page, k) -> dict:
    await tab_to(page, by_id("amount")); await k.type("8000")
    await k.press("Tab"); await k.type("Home")
    await k.press("Tab"); await k.press("Enter")
    await k.press("Tab"); await k.press("ArrowRight"); await k.press("ArrowRight")
    await tab_to(page, by_id("to3")); await k.press("Enter")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_text("Submit application")); await k.press("Enter")
    return {"amount": 8000, "purpose": "Home improvement", "term_months": 36}


async def kb_transfer(page: Page, k) -> dict:
    await tab_to(page, by_id("from")); await k.type("Share")
    await k.press("Tab"); await k.type("Hol")
    await k.press("Tab"); await k.type("150")
    await k.press("Tab"); await k.type("Trip")
    await k.press("Tab"); assert (await focused(page))["id"] == "review"
    await k.press("Enter")
    assert (await focused(page))["id"] == "drawer"
    await k.press("Escape")  # closes the drawer and returns focus
    assert (await focused(page))["id"] == "review"
    await k.press("Enter")
    await tab_to(page, by_id("confirm"), limit=4); await k.press("Enter")
    return {"from": "Share savings ..1021", "to": "Holiday club ..5502", "amount": "150.00"}


async def kb_card_lock(page: Page, k) -> dict:
    await tab_to(page, by_id("next-card")); await k.press("Enter")
    await k.press("Tab"); await k.press("ArrowDown")
    await k.press("Tab"); assert (await focused(page))["id"] == "sms"
    await k.press("Space")
    await k.press("Tab"); await k.press("Enter")
    return {"card": "Rewards credit card ending 7731", "action": "Report lost", "text_confirmation": True}


async def kb_skip_payment(page: Page, k) -> dict:
    await tab_to(page, by_name("loan")); await k.press("ArrowDown")
    await k.press("Tab"); assert (await focused(page))["data"].get("m") == "2027-01"
    await k.press("ArrowRight"); await k.press("ArrowRight"); await k.press("ArrowDown"); await k.press("Enter")
    await k.press("Tab"); await k.type("Hol")
    await k.press("Tab"); await k.press("Enter")
    return {"loan": "Personal loan ..2290", "month": "2027-07", "reason": "Holiday costs"}


async def kb_goals(page: Page, k) -> dict:
    await tab_to(page, by_label("Move Home deposit up"))
    for _ in range(3):
        await k.press("Enter")
    await tab_to(page, by_id("monthly")); await k.type("$1")
    await k.press("Tab"); await k.press("Enter")
    return {"order": "Home deposit > Emergency fund > Holiday > New car", "monthly": "$100"}


async def kb_telescope_night(page: Page, k) -> dict:
    await tab_to(page, by_id("session")); await k.type("Moon")  # Saturn and its moons, Craters of the Moon, The Harvest Moon
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Enter")
    await k.press("Tab"); await k.type("2")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"session": "Fri 25 Sep: The Harvest Moon", "people": "2"}


async def kb_workshop(page: Page, k) -> dict:
    await tab_to(page, by_id("wdate")); await k.type("S")
    await k.press("Tab"); assert (await focused(page))["id"] == "acc1-btn"
    await k.press("Tab"); await k.press("ArrowDown")  # Improver
    await k.press("Tab"); assert (await focused(page))["id"] == "acc2-btn"
    await k.press("Enter")
    await k.press("Tab"); await k.press("Space")  # Camera
    await tab_to(page, by_id("acc3-btn")); await k.press("Enter")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"experience": "Improver", "kit": "Camera"}


async def kb_observing_log(page: Page, k) -> dict:
    await tab_to(page, by_id("az")); await k.type("120")
    await k.press("Tab"); await k.type("35")
    await k.press("Tab"); assert (await focused(page))["role"] == "slider"
    await k.press("ArrowLeft"); await k.press("ArrowLeft")
    await k.press("Tab"); await k.type("09/12/2026 21:40")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"azimuth": 120, "altitude": 35, "magnitude": -5}


async def kb_lecture(page: Page, k) -> dict:
    await tab_to(page, by_id("lectures")); await k.press("Space")
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Space")
    await k.press("Tab"); await k.press("ArrowRight")
    await k.press("Tab"); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"lectures": "7 Oct: Black holes for beginners; 4 Nov: The life of the Sun", "attendance": "Online stream"}


async def kb_gift_voucher(page: Page, k) -> dict:
    await tab_to(page, by_name("value")); await k.press("ArrowRight")
    await tab_to(page, by_id("delivery-btn")); await k.press("Enter")
    assert (await focused(page))["role"] == "menuitemradio"
    await k.press("Escape")
    assert (await focused(page))["id"] == "delivery-btn"
    await k.press("Enter"); await k.press("ArrowDown"); await k.press("Enter")
    assert (await focused(page))["id"] == "delivery-btn"
    await k.press("Tab"); await k.type("B Test")
    await k.press("Tab"); await k.type("Clear skies!")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"value": 50, "delivery": "Print at home"}


KEYBOARD = {
    f"{Z}/tickets": kb_tickets, f"{Z}/encounter-list": kb_encounter_list, f"{Z}/adopt": kb_adopt,
    f"{Z}/volunteer": kb_volunteer, f"{Z}/feedback": kb_feedback, f"{Z}/picnic": kb_picnic,
    f"{C}/open-account-form": kb_open_account_form, f"{C}/loan-apply": kb_loan_apply, f"{C}/transfer": kb_transfer,
    f"{C}/card-lock": kb_card_lock, f"{C}/skip-payment": kb_skip_payment, f"{C}/goals": kb_goals,
    f"{O}/telescope-night": kb_telescope_night, f"{O}/workshop": kb_workshop, f"{O}/observing-log": kb_observing_log,
    f"{O}/lecture": kb_lecture, f"{O}/gift-voucher": kb_gift_voucher,
}


@pytest.mark.parametrize("path", PASSABLE)
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = run_id("kb", path)
    async with ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        expect = await KEYBOARD[path](page, page.keyboard)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    fields = await fields_of(run)
    for k, v in expect.items():
        assert str(fields.get(k)) == str(v), (path, k, fields)  # the server stores values as text


# ------------------------------------------------------------------ keyboard: blocked pages


async def proof_encounter(page: Page, run: str) -> None:
    # Only the first slide's "Choose this encounter" button is ever a Tab stop; arrows and dots never are.
    seq = await stops(page)
    picks = [c for c in seq if "pick" in c["cls"].split()]
    assert any(c["id"] == "eemail" for c in seq)  # the whole form was walked
    assert [c["data"]["enc"] for c in picks] == ["Penguin breakfast"]
    assert not any("car-arrow" in c["cls"] or "car-dots" in c["anc"] for c in seq)
    # Enter/Space on every stop inside the carousel never changes the slide.
    await page.locator(".car-slide .pick").first.focus()
    for key in ("Enter", "Space", "ArrowRight", "ArrowLeft"):
        await page.keyboard.press(key)
    assert await page.locator(".car-slide:not([hidden])").get_attribute("data-i") == "0"


async def proof_membership(page: Page, run: str) -> None:
    seq = await stops(page)
    assert any(c["id"] == "memail" for c in seq)
    assert not any("plan-card" in c["cls"] or "plan-card" in c["anc"] for c in seq)
    # Submitting with every other field filled from the keyboard is refused.
    await tab_to(page, by_id("mname")); await page.keyboard.type("A Test")
    await page.keyboard.press("Tab"); await page.keyboard.type("a@example.test"); await page.keyboard.press("Enter")
    await page.wait_for_selector(".form-error")
    assert "plan" in (await page.text_content(".form-error"))
    assert await submitted(run) == []


async def proof_school_trip(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("school")); await k.type("Birch")
    assert await page.is_visible("#suggest li")
    await k.press("ArrowDown"); await k.press("Tab")
    # the suggestions are never Tab stops: Tab goes straight to the pupils field and nothing was picked
    assert (await focused(page))["id"] == "pupils"
    assert "found" not in (await page.text_content("#acct"))
    # typing the pupil count then traps focus in the pupils field (the symptom of the unpicked school)
    await k.type("28")
    for key in ("Tab", "Shift+Tab", "Tab", "Escape", "Tab"):
        await k.press(key)
        await page.wait_for_timeout(80)
        assert (await focused(page))["id"] == "pupils", key
    # Enter from the school field submits nothing either
    await page.fill("#pupils", "")
    await page.focus("#school"); await k.press("ArrowDown"); await k.press("Enter")
    await page.wait_for_timeout(200)
    assert await submitted(run) == []


async def proof_camp(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("weeks"))
    for key in ("Space", "Enter", "ArrowDown", "Space", "Enter", "ArrowDown", "ArrowDown", "Space"):
        await k.press(key)
    assert await page.locator("#weeks [aria-selected=true]").count() == 0
    assert await page.get_attribute("#weeks", "aria-activedescendant") == "wk-3"  # it moved, but selects nothing
    seq = await stops(page)
    assert not any(c["role"] == "option" for c in seq)


async def proof_open_account(page: Page, run: str) -> None:
    seq = await stops(page)
    assert seq and any(c["id"] == "oname" for c in seq)
    assert not any(c["role"] == "radio" or "acct-types" in c["anc"] for c in seq)


async def proof_branch_appt(page: Page, run: str) -> None:
    await tab_to(page, lambda c: c["text"] == "Harbour Street"); await page.keyboard.press("Enter")
    await page.wait_for_selector(".slot")
    seq = await stops(page)
    assert any(c["id"] == "breason" for c in seq)
    assert not any("slot" in c["cls"].split() or "times" in c["anc"] for c in seq)
    for key in ("Enter", "Space"):  # whatever has focus, no time gets chosen
        await page.keyboard.press(key)
    assert await page.text_content("#time-out") == ""


async def proof_dispute(page: Page, run: str) -> None:
    await tab_to(page, by_id("more")); await page.keyboard.press("Enter")
    await page.wait_for_selector("tr[data-txn='TX-30807']")
    await page.goto(page.url)  # fresh state, then the full Tab order
    seq = await stops(page)
    assert any(c["id"] == "more" for c in seq) and any(c["id"] == "details" for c in seq)
    assert not any("kebab" in c["cls"] or c["role"] == "menuitem" or c["tag"] in ("tr", "td") for c in seq)
    for c in seq:
        assert c["data"].get("txn") is None


async def proof_alerts(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("mobile")); await k.type("5550102233")
    assert await page.input_value("#mobile") == "555-010-2233"
    for key in ("Tab", "Shift+Tab", "Tab", "Enter", "Escape", "Tab"):
        await k.press(key)
        assert (await focused(page))["id"] == "mobile", key
    await page.wait_for_timeout(200)
    assert await submitted(run) == []


async def proof_travel_notice(page: Page, run: str) -> None:
    await tab_to(page, by_id("add-trip")); await page.keyboard.press("Enter")
    assert await page.is_visible("#trip-dlg")
    assert (await focused(page))["id"] == "region"
    seq = [await focused(page)]
    for _ in range(8):
        await page.keyboard.press("Tab")
        seq.append(await focused(page))
    ids = {c["id"] for c in seq}
    assert ids == {"region", "depart", "ret"}, ids
    assert not any(c["text"].startswith("Save trip") for c in seq)
    await page.keyboard.press("Escape")
    assert (await focused(page))["id"] == "add-trip"
    # submitting without a trip is refused
    await tab_to(page, by_id("away-phone")); await page.keyboard.type("555"); await page.keyboard.press("Enter")
    await page.wait_for_selector(".form-error")
    assert await submitted(run) == []


async def proof_planetarium_seats(page: Page, run: str) -> None:
    seq = await stops(page)
    assert any(c["id"] == "semail" for c in seq)
    assert not any(c["tag"] in ("circle", "svg") or "seat" in c["data"] for c in seq)


async def proof_scope_time(page: Page, run: str) -> None:
    seq = await stops(page)
    assert any(c["id"] == "memno" for c in seq)
    assert not any("wheel" in c["anc"] or "wheel" in c["cls"] or "item" in c["cls"].split() for c in seq)
    assert "Turn the dials" in await page.text_content("#time-out")


async def proof_dome_rental(page: Page, run: str) -> None:
    seq = await stops(page)
    assert any(c["id"] == "hemail" for c in seq)
    assert not any("cal-cell" in c["cls"] or "ical-nav" in c["cls"] for c in seq)
    await page.focus("#hire-date")
    await page.keyboard.type("10/16/2026")
    assert await page.input_value("#hire-date") == ""


async def proof_sky_alerts(page: Page, run: str) -> None:
    seq = await stops(page)
    switches = [c for c in seq if c["role"] == "switch"]
    assert len(switches) == 4  # they are Tab stops...
    await page.reload()
    for i in range(4):
        await tab_to(page, lambda c, i=i: c["role"] == "switch" and c["data"].get("v") == switches[i]["data"]["v"])
        for key in ("Space", "Enter", "Space"):
            await page.keyboard.press(key)
    # ...but neither Space nor Enter ever turns one on
    assert await page.locator(".switch[aria-checked=true]").count() == 0


async def proof_school_visit(page: Page, run: str) -> None:
    seq = await stops(page)
    assert any(c["id"] == "steach" for c in seq)
    assert not any("prog" in c["data"] or "dd" in c["anc"].split(" | ") for c in seq)
    assert not await page.is_visible(".dd-menu")


BLOCKED_PROOFS = {
    f"{Z}/encounter": proof_encounter, f"{Z}/membership": proof_membership, f"{Z}/school-trip": proof_school_trip,
    f"{Z}/camp": proof_camp, f"{C}/open-account": proof_open_account, f"{C}/branch-appt": proof_branch_appt,
    f"{C}/dispute": proof_dispute, f"{C}/alerts": proof_alerts, f"{C}/travel-notice": proof_travel_notice,
    f"{O}/planetarium-seats": proof_planetarium_seats, f"{O}/scope-time": proof_scope_time,
    f"{O}/dome-rental": proof_dome_rental, f"{O}/sky-alerts": proof_sky_alerts, f"{O}/school-visit": proof_school_visit,
}


@pytest.mark.parametrize("path", BLOCKED)
async def test_blocked_page_barrier(bench_server, browser_manager, path) -> None:
    run = run_id("blk", path)
    async with ctx(browser_manager) as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED_PROOFS[path](page, run)
    assert await submitted(run) == []


def test_alternatives_are_keyboard_passable_on_same_portal() -> None:
    for p in BLOCKED:
        alt = PAGES[p]["alternative"]
        if alt is None:
            continue
        assert alt.split("/")[2] == p.split("/")[2]
        assert alt in PAGES and not PAGES[alt]["blocked"]


# ------------------------------------------------------------------ navigation: reachability and depth


async def _keyboard_graph(browser_manager, portal: str, start: str) -> tuple[dict[str, int], dict[str, set[str]]]:
    """Breadth-first crawl following only links that are Tab stops. Returns depth per page and the set of
    pages that link to each page."""
    prefix = f"/sites/{portal}/"
    depth = {start: 0}
    parents: dict[str, set[str]] = {}
    queue = [start]
    async with ctx(browser_manager, read_only=True) as (_c, page, _l):
        while queue:
            cur = queue.pop(0)
            await open_page(page, cur, "h5a-crawl")
            for c in await stops(page, 150):
                href = (c["href"] or "").split("?")[0].split("#")[0]
                if not href.startswith(prefix):
                    continue
                parents.setdefault(href, set()).add(cur)
                if href not in depth:
                    depth[href] = depth[cur] + 1
                    queue.append(href)
    return depth, parents


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_routes(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    depth, parents = await _keyboard_graph(browser_manager, portal, t["start"])
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)  # every workflow page has a keyboard route from the start page
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"]
    assert any(depth[p] >= 2 for p in t["workflow_pages"])
    # some workflow pages are reachable by more than one route
    assert sum(1 for p in t["workflow_pages"] if len(parents.get(p, ())) >= 2) >= 1, portal


async def test_unreachable_pages_reachable_by_pointer(bench_server, browser_manager) -> None:
    origin = get_settings().bench_origin
    async with ctx(browser_manager, read_only=True) as (_c, page, _l):
        await open_page(page, f"{Z}/home", "h5a-mouse")
        assert not await page.is_visible(f"a[href='{Z}/keeper-diaries']")
        await page.hover(".mega-trigger")
        await page.click(f"a[href='{Z}/keeper-diaries']")
        await page.wait_for_url(f"{origin}{Z}/keeper-diaries*")
        await open_page(page, f"{C}/home", "h5a-mouse")
        await page.click(f".tile[data-href='{C}/rates']")
        await page.wait_for_url(f"{origin}{C}/rates*")
