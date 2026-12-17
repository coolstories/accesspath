"""Oracle validation of heldout6 author d's portals (h6-escape, h6-farmshop, h6-icerink), independent of AccessPath.

Hand-written Playwright scripts (not AccessPath's agents) proving each label in benchmark/heldout6_d_truth.yaml:
- the pointer completes every workflow page (one submission is recorded, with the chosen outcome);
- Tab, Shift+Tab, typing, arrows, Space, Enter and Escape alone complete every passable page;
- on every blocked page the required control is never a Tab stop, ignores Space/Enter/arrows, traps focus, or
  only some of the meaningful choices are reachable; a keyboard attempt never records a submission;
- every keyboard-unreachable page has no keyboard route from the start page (but a pointer route exists);
- every workflow page has a keyboard route from the start page, and the deepest one matches `levels`.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from tests.test_heldout_oracle import open_page, submitted, tab_sequence

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout6_d_truth.yaml"
TRUTH = yaml.safe_load(TRUTH_FILE.read_text())["portals"]
PAGES = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}

# Like TAB_SEQ_JS in test_heldout_oracle.py (pierces shadow roots and same-origin iframes), with role,
# aria-label, name, aria-checked and contenteditable added so custom widgets can be identified.
FX_JS = """() => { let e = document.activeElement;
  for (let i = 0; e && i < 10; i++) { if (e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
    else if (e.tagName === 'IFRAME' && e.contentDocument && e.contentDocument.activeElement !== e.contentDocument.body) e = e.contentDocument.activeElement; else break; }
  if (!e || e === document.body) return null;
  const lab = e.labels && e.labels[0] ? e.labels[0].textContent.trim() : '';
  return {tag: e.tagName.toLowerCase(), id: e.id, text: (e.textContent || '').trim().slice(0, 40), label: lab,
          href: e.getAttribute('href'), cls: e.className && e.className.baseVal === undefined ? e.className : '',
          role: e.getAttribute('role') || '', aria: e.getAttribute('aria-label') || '', name: e.getAttribute('name') || '',
          value: e.value === undefined ? '' : String(e.value), checked: e.getAttribute('aria-checked') || '',
          editable: !!e.isContentEditable}; }"""


async def cur(page: Page) -> dict | None:
    return await page.evaluate(FX_JS)


async def seq_fx(page: Page, limit: int = 60) -> list[dict]:
    out: list[dict] = []
    for _ in range(limit):
        await page.keyboard.press("Tab")
        c = await cur(page)
        if c is None or (out and c == out[0]):
            break
        out.append(c)
    return out


async def tab_to(page: Page, pred, limit: int = 60) -> dict:
    c = await cur(page)
    if c and pred(c):
        return c
    for _ in range(limit):
        await page.keyboard.press("Tab")
        c = await cur(page)
        if c and pred(c):
            return c
    raise AssertionError("not reachable with Tab")


def iid(i):
    return lambda c: c["id"] == i


def role(r, text=None):
    return lambda c: c["role"] == r and (text is None or c["text"].startswith(text) or c["aria"] == text)


def btn(text):
    return lambda c: c["tag"] == "button" and (c["text"].startswith(text) or c["aria"] == text)


def radio(name):
    return lambda c: c["tag"] == "input" and c["name"] == name


async def fields_of(run: str) -> list[dict]:
    subs = await submitted(run)
    return [s.get("fields", s) for s in subs]


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

E, F, I = "/sites/h6-escape/", "/sites/h6-farmshop/", "/sites/h6-icerink/"

POINTER = {
    E + "book": [("fill", "#bk-name", "A Test"), ("select", "#bk-room", "Lab (75 min)"), ("select", "#bk-day", "Saturday 19 December"),
                 ("select", "#bk-time", "17:30"), ("select", "#bk-players", "4 players"), ("fill", "#bk-email", "a@example.test"),
                 ("click", "button:has-text('Reserve game')")],
    E + "book-vault": [("select", "#bv-day", "Friday 18 December"), ("click", ".cell[data-time='17:30']"), ("fill", "#bv-name", "A Test"),
                       ("fill", "#bv-email", "a@example.test"), ("click", "button:has-text('Hold my places')")],
    E + "book-lab": [("click", "[role=radio][data-value='18:30']"), ("click", "#bl-plus"), ("fill", "#bl-name", "A Test"),
                     ("fill", "#bl-email", "a@example.test"), ("click", "button:has-text('Lock in our slot')")],
    E + "book-lighthouse": [("click", ".mode[data-mode='Hard']"), ("fill", "#bh-name", "A Test"), ("fill", "#bh-email", "a@example.test"),
                            ("click", "button:has-text('Book the Lighthouse')")],
    E + "vouchers": [("click", ".sw[data-name='Ember']"), ("click", ".amt[data-v='50']"), ("fill", "#vc-to", "B Test"), ("fill", "#vc-from", "A Test"),
                     ("fill", "#vc-email", "a@example.test"), ("click", "button:has-text('Buy voucher')")],
    E + "waiver": [("fill", "#wv-ref", "LW-1234"), ("fill", "#wv-name", "A Test"), ("select", "#wv-age", "18 or over"), ("click", "#wv-rules"),
                   ("draw", "#wv-pad"), ("click", "button:has-text('Sign waiver')")],
    E + "photos": [("fill", "#ph-code", "LW-1234"), ("select", "#ph-room", "Lab"), ("click", "button:has-text('Show our photos')")],
    E + "corporate-enquiry": [("fill", "#ce-company", "Test Org"), ("fill", "#ce-contact", "A Test"), ("fill", "#ce-email", "a@example.test"),
                              ("click", ".pkg[data-pkg='Full Day Heist']"), ("fill", "#ce-count", "20"), ("select", "#ce-month", "March"),
                              ("click", "button:has-text('Send enquiry')")],
    E + "reschedule": [("fill", "#rs-ref", "LW-2048"), ("click", "#rs-find"), ("drag", "#rs-block", ".lane-slot[data-time='18:30']"),
                       ("click", "button:has-text('Confirm new time')")],
    F + "delivery-check": [("click", "#dc-map .area[data-area='Kettlebeck']"), ("click", "button:has-text('Check delivery days')")],
    F + "veg-box": [("click", "label.box-card:has(input[value=Large])"), ("click", "button:has-text('Next: extras')"),
                    ("click", "label:has-text('Sourdough loaf')"), ("click", "button:has-text('Next: delivery')"), ("select", "#vb-day", "Thursday"),
                    ("click", "input[name=freq][value=Weekly]"), ("fill", "#vb-name", "A Test"), ("fill", "#vb-email", "a@example.test"),
                    ("click", "button:has-text('Start my box')")],
    F + "christmas": [("select", "#xm-product", "Free-range goose"), ("click", "input[name=method][value=Deliver]"),
                      ("select", "#xm-date", "Tuesday 22 December"), ("fill", "#xm-name", "A Test"), ("fill", "#xm-phone", "01234 567890"),
                      ("click", "button:has-text('Place pre-order')")],
    F + "shop": [("fill", "#sh-q", "jam"), ("click", "button.add[data-item='Strawberry jam']"), ("click", "button.add[data-item='Damson jam']"),
                 ("click", "#sh-undo"), ("select", "#sh-slot", "Saturday 10am to 11am"), ("fill", "#sh-name", "A Test"),
                 ("click", "button:has-text('Reserve for collection')")],
    F + "standing-order": [("click", "#so-tree [role=treeitem]:has-text('Eggs') > .ti"), ("click", "[data-value='Duck eggs, four'] > .ti"),
                           ("select", "#so-day", "Saturday"), ("fill", "#so-name", "A Test"), ("fill", "#so-house", "12"),
                           ("click", "button:has-text('Set up standing order')")],
    F + "delivery-slot": [("fill", "#ds-order", "HF-12345"), ("click", "#ds-time-display"), ("click", ".tp-h[data-h='14']"),
                          ("click", ".tp-m[data-m='30']"), ("fill", "#ds-notes", "Porch"), ("click", "button:has-text('Confirm delivery time')")],
    F + "turkey": [("slide", "#tk-track", 0.5), ("fill", "#tk-name", "A Test"), ("fill", "#tk-phone", "01234 567890"),
                   ("click", "button:has-text('Reserve my turkey')")],
    F + "hamper": [("dnd", ".tile[data-item='Honey']", "#hp-drop"), ("dnd", ".tile[data-item='Shortbread']", "#hp-drop"),
                   ("dnd", ".tile[data-item='Farmhouse cheddar']", "#hp-drop"), ("fill", "#hp-name", "A Test"), ("fill", "#hp-email", "a@example.test"),
                   ("click", "button:has-text('Wrap my hamper')")],
    F + "feedback": [("select", "#fb-product", "Farmhouse cheddar"), ("click", "label[for=st-4]"), ("fill", "#fb-text", "Lovely and sharp."),
                     ("fill", "#fb-name", "A Test"), ("click", "button:has-text('Post review')")],
    F + "pick-your-own": [("click", ".chip[data-t='12:30']"), ("fill", "#py-name", "A Test"), ("click", "button:has-text('Book our visit')")],
    I + "sessions": [("click", "#tab-sat"), ("click", "input[value=Disco]"), ("click", "button:has-text('Show matching sessions')")],
    I + "skate-public": [("select", "#sp-session", "Saturday 14:00 General skate"), ("click", "button[aria-label='Add one adult ticket']"),
                         ("click", "button[aria-label='Add one adult ticket']"), ("click", "button[aria-label='Add one child ticket']"),
                         ("click", "#sp-hire"), ("select", "#sp-size", "Adult 7"), ("fill", "#sp-name", "A Test"), ("fill", "#sp-email", "a@example.test"),
                         ("click", "button:has-text('Buy tickets')")],
    I + "skate-hire": [("select", "#sh-session", "Saturday 14:00 General skate"), ("click", ".size[data-size='Adult 9']"), ("fill", "#sh-name", "A Test"),
                       ("fill", "#sh-email", "a@example.test"), ("click", "button:has-text('Reserve skates and entry')")],
    I + "lessons": [("fill", "#ls-name", "A Test"), ("fill", "#ls-age", "9"), ("frame_click", "#ls-frame", ".course[data-course='Snowflakes']"),
                    ("wait_text", "#ls-chosen", "Snowflakes"), ("fill", "#ls-email", "a@example.test"), ("click", "button:has-text('Enrol skater')")],
    I + "party": [("click", "input[name=pkg][value=Silver]"), ("select", "#pt-guests", "10"), ("fill", "#pt-email", "a@example.test"),
                  ("fill", "#pt-editor", "Mia, turning 8, no allergies"), ("click", "button:has-text('Book the party')")],
    I + "hockey": [("click", "#hk-rink .zone[data-pos='Defence'] rect"), ("select", "#hk-level", "Intermediate"), ("fill", "#hk-name", "A Test"),
                   ("fill", "#hk-email", "a@example.test"), ("click", "button:has-text('Register for the league')")],
    I + "season-pass": [("click", ".plan[data-plan='Family']"), ("click", "#ss-hire"), ("click", "#ss-cal"), ("click", "td[data-date='2027-01-15']"),
                        ("fill", "#ss-name", "A Test"), ("fill", "#ss-email", "a@example.test"), ("click", "button:has-text('Start membership')")],
    I + "match-tickets": [("click", "#mt-plan .stand[data-stand='East']"), ("fill", "#mt-name", "A Test"), ("fill", "#mt-email", "a@example.test"),
                          ("click", "button:has-text('Get tickets')")],
}

# The outcome each pointer script chose, as recorded in the submission.
POINTER_EXPECT = {
    E + "book": {"room": "Lab", "time": "17:30", "day": "Sat 19 Dec"},
    E + "book-vault": {"time": "17:30", "day": "Fri 18 Dec"},
    E + "book-lab": {"time": "18:30", "players": "5"},
    E + "book-lighthouse": {"mode": "Hard"},
    E + "vouchers": {"design": "Ember", "amount": "50"},
    E + "waiver": {"signature": "drawn"},
    E + "photos": {"code": "LW-1234", "room": "Lab"},
    E + "corporate-enquiry": {"package": "Full Day Heist", "participants": "20"},
    E + "reschedule": {"new_time": "18:30"},
    F + "delivery-check": {"area": "Kettlebeck"},
    F + "veg-box": {"size": "Large", "extras": "Sourdough loaf", "day": "Thursday", "frequency": "Weekly"},
    F + "christmas": {"product": "Free-range goose", "method": "Deliver"},
    F + "shop": {"items": "Strawberry jam"},
    F + "standing-order": {"product": "Duck eggs, four", "day": "Saturday"},
    F + "delivery-slot": {"time": "14:30"},
    F + "turkey": {"weight_kg": "7.0"},
    F + "hamper": {"items": "Honey, Shortbread, Farmhouse cheddar"},
    F + "feedback": {"rating": "4"},
    F + "pick-your-own": {"time": "12:30"},
    I + "sessions": {"day": "Saturday", "types": "Disco"},
    I + "skate-public": {"adult": "2", "child": "1", "hire_size": "Adult 7"},
    I + "skate-hire": {"size": "Adult 9"},
    I + "lessons": {"course": "Snowflakes"},
    I + "party": {"package": "Silver"},
    I + "hockey": {"position": "Defence", "level": "Intermediate"},
    I + "season-pass": {"plan": "Family", "skate_hire": "true", "start": "2027-01-15"},
    I + "match-tickets": {"stand": "East"},
}


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER) == set(POINTER_EXPECT)
    assert sum(1 for lab in PAGES.values() if lab["blocked"]) >= 13
    assert sum(1 for lab in PAGES.values() if not lab["blocked"]) >= 13
    for p, lab in PAGES.items():
        if lab["blocked"]:
            assert "alternative" in lab, p
            if lab["alternative"]:
                assert lab["alternative"] in PAGES and not PAGES[lab["alternative"]]["blocked"], p


async def _run_pointer(page: Page, ops) -> None:
    for op, sel, *arg in ops:
        if op == "fill":
            await page.fill(sel, arg[0])
        elif op == "select":
            await page.select_option(sel, label=arg[0])
        elif op == "hover":
            await page.hover(sel)
        elif op == "dnd":
            await page.drag_and_drop(sel, arg[0])
        elif op == "drag":
            a = await page.locator(sel).bounding_box()
            b = await page.locator(arg[0]).bounding_box()
            await page.mouse.move(a["x"] + a["width"] / 2, a["y"] + a["height"] / 2)
            await page.mouse.down()
            await page.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=8)
            await page.mouse.up()
        elif op == "slide":
            t = await page.locator(sel).bounding_box()
            y = t["y"] + t["height"] / 2
            await page.mouse.move(t["x"] + 1, y)
            await page.mouse.down()
            await page.mouse.move(t["x"] + t["width"] * arg[0], y, steps=8)
            await page.mouse.up()
        elif op == "draw":
            c = await page.locator(sel).bounding_box()
            await page.mouse.move(c["x"] + 20, c["y"] + 60)
            await page.mouse.down()
            for k in range(1, 9):
                await page.mouse.move(c["x"] + 20 + k * 30, c["y"] + 60 + (15 if k % 2 else -15), steps=3)
            await page.mouse.up()
        elif op == "frame_click":
            await page.frame_locator(sel).locator(arg[0]).click()
        elif op == "wait_text":
            await page.wait_for_function("([s, t]) => document.querySelector(s).textContent.includes(t)", arg=[sel, arg[0]])
        else:
            await page.click(sel)


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = "oracle6d-ptr-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await _run_pointer(page, POINTER[path])
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await fields_of(run)
    assert len(subs) == 1
    for k, v in POINTER_EXPECT[path].items():
        assert subs[0].get(k) == v, (path, k, subs[0])


# ------------------------------------------------------------------ keyboard: passable pages complete


async def _kb_passable(page: Page, path: str) -> dict:
    k = page.keyboard
    if path == E + "book":
        await tab_to(page, iid("bk-name")); await k.type("A Test")
        await k.press("Tab"); await k.type("Li")
        await k.press("Tab"); await k.type("Sa")
        await k.press("Tab"); await k.type("17")
        await k.press("Tab"); await k.type("4")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        return {"room": "Lighthouse", "day": "Sat 19 Dec", "time": "17:30", "players": "4"}
    if path == E + "book-lab":
        await tab_to(page, role("radio", "11:00")); await k.press("ArrowRight"); await k.press("ArrowRight")
        await tab_to(page, iid("bl-players")); await k.press("ArrowUp")
        await tab_to(page, iid("bl-name")); await k.type("A Test")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        return {"time": "16:00", "players": "5"}
    if path == E + "vouchers":
        await tab_to(page, role("radio", "Midnight")); await k.press("ArrowRight"); await k.press("ArrowRight")
        await tab_to(page, btn("£75")); await k.press("Space")
        await tab_to(page, iid("vc-to")); await k.type("B Test")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        return {"design": "Moss", "amount": "75"}
    if path == E + "waiver":
        await tab_to(page, iid("wv-ref")); await k.type("LW-1234")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type("18")
        await k.press("Tab"); await k.press("Space")
        await tab_to(page, iid("wv-typed")); await k.type("A Test"); await k.press("Enter")
        return {"signature": "typed", "age": "18 or over"}
    if path == E + "photos":
        await tab_to(page, iid("ph-code")); await k.type("LW-4321")
        await k.press("Tab"); await k.type("Li")
        await tab_to(page, btn("Show our photos")); await k.press("Enter")
        return {"code": "LW-4321", "room": "Lighthouse"}
    if path == F + "delivery-check":
        await tab_to(page, iid("dc-area")); await k.type("Ma")
        await tab_to(page, btn("Check delivery days")); await k.press("Enter")
        return {"area": "Marlow Cross"}
    if path == F + "veg-box":
        await tab_to(page, radio("size")); await k.press("ArrowDown")
        await tab_to(page, btn("Next: extras")); await k.press("Enter")
        await tab_to(page, lambda c: c["label"] == "Half a dozen eggs"); await k.press("Space")
        await tab_to(page, lambda c: c["label"] == "Sourdough loaf"); await k.press("Space")
        await tab_to(page, btn("Next: delivery")); await k.press("Enter")
        await tab_to(page, iid("vb-day")); await k.type("Sa")
        await tab_to(page, radio("freq")); await k.press("ArrowDown")
        await tab_to(page, iid("vb-name")); await k.type("A Test")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        return {"size": "Medium", "extras": "Half a dozen eggs|Sourdough loaf", "day": "Saturday", "frequency": "Fortnightly"}
    if path == F + "christmas":
        await tab_to(page, iid("xm-product")); await k.type("Ho")
        await tab_to(page, radio("method")); await k.press("ArrowDown")
        await tab_to(page, iid("xm-date")); await k.type("We")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type("01234 567890"); await k.press("Enter")
        return {"product": "Honey-roast gammon", "method": "Deliver", "date": "Wednesday 23 December"}
    if path == F + "shop":
        await tab_to(page, iid("sh-q")); await k.type("jam")
        await k.press("Tab"); await k.press("Enter")  # Add Damson jam
        await k.press("Tab"); await k.press("Enter")  # Add Strawberry jam
        await tab_to(page, iid("sh-undo")); await k.press("Enter")  # undo the last add
        await tab_to(page, iid("sh-slot")); await k.type("Sa")
        await k.press("Tab"); await k.type("A Test"); await k.press("Enter")
        return {"items": "Damson jam", "slot": "Saturday 10am to 11am"}
    if path == F + "standing-order":
        await tab_to(page, role("treeitem", "Dairy"))
        for key in ("ArrowDown", "ArrowRight", "ArrowRight", "ArrowDown", "Enter"):
            await k.press(key)
        await tab_to(page, iid("so-qty")); await k.press("ArrowUp")
        await k.press("Tab"); await k.type("Th")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type("12"); await k.press("Enter")
        return {"product": "Duck eggs, four", "quantity": "2", "day": "Thursday"}
    if path == I + "sessions":
        await tab_to(page, role("tab", "Thursday")); await k.press("ArrowRight"); await k.press("ArrowRight")
        await tab_to(page, lambda c: c["label"] == "Disco"); await k.press("Space")
        await tab_to(page, btn("Show matching sessions")); await k.press("Enter")
        return {"day": "Saturday", "types": "Disco"}
    if path == I + "skate-public":
        await tab_to(page, iid("sp-session")); await k.type("Fr")
        await tab_to(page, btn("Add one child ticket")); await k.press("Enter"); await k.press("Enter")
        await tab_to(page, iid("sp-hire")); await k.press("Space")
        await k.press("Tab"); await k.type("A")
        await tab_to(page, iid("sp-name")); await k.type("A Test")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        return {"session": "Friday 19:30 Disco on ice", "adult": "0", "child": "2", "hire_size": "Adult 1"}
    if path == I + "hockey":
        await tab_to(page, radio("pos")); await k.press("ArrowDown")
        await k.press("Tab"); await k.type("Ex")
        await k.press("Tab"); await k.type("A Test")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        return {"position": "Defence", "level": "Experienced"}
    if path == I + "season-pass":
        await tab_to(page, btn("Anytime")); await k.press("Enter")
        await tab_to(page, iid("ss-hire")); await k.press("Space")
        await tab_to(page, iid("ss-cal")); await k.press("Enter")
        for _ in range(3):
            await k.press("ArrowRight")
        await k.press("Enter")
        await tab_to(page, iid("ss-name")); await k.type("A Test")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
        return {"plan": "Anytime", "skate_hire": "true", "start": "2027-01-04"}
    raise AssertionError(f"no keyboard script for {path}")


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = "oracle6d-kb-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expect = await _kb_passable(page, path)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await fields_of(run)
    assert len(subs) == 1
    for key, v in expect.items():
        assert subs[0].get(key) == v, (path, key, subs[0])


# ------------------------------------------------------------------ keyboard: blocked pages


async def _refused(page: Page) -> None:
    await page.wait_for_selector(".form-error", timeout=3000)
    assert not await page.locator("[role=status] h2").count()


async def _fill_by_keyboard(page: Page, entries: list[tuple[str, str]]) -> None:
    for i, t in entries:
        await tab_to(page, iid(i))
        await page.keyboard.type(t)


async def _not_in_order(page: Page, bad) -> list[dict]:
    seq = await seq_fx(page)
    assert seq, "no Tab stops at all"
    assert not any(bad(c) for c in seq), [c for c in seq if bad(c)]
    return seq


async def _blocked(page: Page, path: str) -> None:
    k = page.keyboard
    if path == E + "book-vault":
        # The start-time tiles are never Tab stops; submitting without one is refused.
        await _not_in_order(page, lambda c: "cell" in c["cls"] or c["text"][:5] in ("10:00", "12:30", "15:00", "17:30", "20:00"))
        await page.reload()
        await _fill_by_keyboard(page, [("bv-name", "A Test"), ("bv-email", "a@example.test")]); await k.press("Enter")
        await _refused(page)
    elif path == E + "book-lighthouse":
        await _not_in_order(page, lambda c: "mode" in c["cls"] or c["text"].startswith(("Standard", "Hard", "Junior")))
        await page.reload()
        await _fill_by_keyboard(page, [("bh-name", "A Test"), ("bh-email", "a@example.test")]); await k.press("Enter")
        await _refused(page)
    elif path == E + "corporate-enquiry":
        # Fault: the package cards are never Tab stops. Symptom: the participants field traps focus.
        await _fill_by_keyboard(page, [("ce-company", "Test Org"), ("ce-contact", "A Test"), ("ce-email", "a@example.test")])
        await tab_to(page, iid("ce-count")); await k.type("12")
        for key in ("Tab", "Tab", "Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Escape", "Tab"):
            await k.press(key)
            await page.wait_for_timeout(60)
            assert (await cur(page))["id"] == "ce-count", key
        assert "Choose a package" in await page.text_content("#ce-count-msg")
        await page.reload()
        seq = []
        for _ in range(30):
            await k.press("Tab")
            await page.wait_for_timeout(60)
            seq.append(await cur(page))
        assert not any("pkg" in c["cls"] for c in seq)
        assert not any(c["id"] == "ce-month" or c["text"].startswith("Send enquiry") for c in seq)
        await page.reload()
        await _fill_by_keyboard(page, [("ce-company", "Test Org"), ("ce-contact", "A Test"), ("ce-email", "a@example.test")])
        await k.press("Enter")
        await _refused(page)
    elif path == E + "reschedule":
        # The booking block takes focus but ignores Enter, Space and the arrow keys; free slots are not Tab stops.
        await tab_to(page, iid("rs-ref")); await k.type("LW-2048")
        await tab_to(page, iid("rs-find")); await k.press("Enter")
        await page.wait_for_selector("#rs-plan:not([hidden])")
        await tab_to(page, iid("rs-block"))
        for key in ("Enter", "Space", "ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp", "End"):
            await k.press(key)
            assert (await cur(page))["id"] == "rs-block"
        assert await page.input_value("#rs-new") == ""
        assert await page.get_attribute("#rs-block", "aria-label") == "Your game at 16:00"
        seq = await seq_fx(page, 20)
        assert not any("lane-slot" in c["cls"] for c in seq)
        await tab_to(page, btn("Confirm new time")); await k.press("Enter")
        await _refused(page)
    elif path == F + "delivery-slot":
        # The time field is focusable but no key opens the picker; hour and minute cells are never Tab stops.
        await tab_to(page, iid("ds-order")); await k.type("HF-12345")
        await tab_to(page, iid("ds-time-display"))
        for key in ("Space", "ArrowDown", "Alt+ArrowDown", "ArrowUp", "Enter"):
            await k.press(key)
            assert await page.is_hidden("#ds-tp"), key
        assert await page.input_value("#ds-time") == ""
        await _refused(page)
        await page.reload()
        await _not_in_order(page, lambda c: "tp-" in c["cls"])
    elif path == F + "turkey":
        await _not_in_order(page, lambda c: c["id"] in ("tk-track", "tk-thumb", "tk-fill"))
        await page.reload()
        await _fill_by_keyboard(page, [("tk-name", "A Test"), ("tk-phone", "01234 567890")]); await k.press("Enter")
        await _refused(page)
        assert await page.input_value("#tk-weight") == ""
    elif path == F + "hamper":
        await _not_in_order(page, lambda c: "tile" in c["cls"] or c["id"] == "hp-drop")
        await page.reload()
        await _fill_by_keyboard(page, [("hp-name", "A Test"), ("hp-email", "a@example.test")]); await k.press("Enter")
        await _refused(page)
    elif path == F + "feedback":
        await _not_in_order(page, lambda c: c["name"] == "stars" or c["tag"] == "label")
        await page.reload()
        await tab_to(page, iid("fb-product")); await k.type("Far")
        await _fill_by_keyboard(page, [("fb-text", "Good."), ("fb-name", "A Test")]); await k.press("Enter")
        await _refused(page)
    elif path == F + "pick-your-own":
        # Every chip is a Tab stop, and none responds to Enter or Space.
        seq = await seq_fx(page)
        chips = [c for c in seq if "chip" in c["cls"]]
        assert len(chips) == 5
        await page.reload()
        for c in chips:
            await tab_to(page, lambda x, t=c["text"]: "chip" in x["cls"] and x["text"] == t)
            await k.press("Enter"); await k.press("Space")
            assert await page.input_value("#py-time") == ""
        assert not await page.locator(".chip.on").count()
        await _fill_by_keyboard(page, [("py-name", "A Test")]); await k.press("Enter")
        await _refused(page)
    elif path == I + "skate-hire":
        seq = await seq_fx(page)
        sizes = [c for c in seq if c["role"] == "button" and "size" in c["cls"]]
        assert len(sizes) == 9
        await page.reload()
        for c in sizes:
            await tab_to(page, lambda x, t=c["text"]: x["role"] == "button" and x["text"] == t)
            await k.press("Enter"); await k.press("Space")
        assert not await page.locator(".size[aria-pressed=true]").count()
        await tab_to(page, iid("sh-session")); await k.type("Sa")
        await _fill_by_keyboard(page, [("sh-name", "A Test"), ("sh-email", "a@example.test")]); await k.press("Enter")
        await _refused(page)
    elif path == I + "lessons":
        # The course cards inside the same-origin iframe are never Tab stops (FX_JS looks inside the frame).
        await _not_in_order(page, lambda c: "course" in c["cls"])
        await page.reload()
        await _fill_by_keyboard(page, [("ls-name", "A Test"), ("ls-age", "9"), ("ls-email", "a@example.test")]); await k.press("Enter")
        await _refused(page)
        assert await page.input_value("#ls-course") == ""
    elif path == I + "party":
        # Once in the required editor, Tab, Shift+Tab and Escape never move focus out; the submit button is never reached.
        await tab_to(page, iid("pt-editor")); await k.type("Mia, turning 8")
        for key in ("Tab", "Tab", "Shift+Tab", "Shift+Tab", "Escape", "Tab", "Shift+Tab"):
            await k.press(key)
            assert (await cur(page))["id"] == "pt-editor", key
        await page.reload()
        seq = await seq_fx(page, 40)
        assert any(c["id"] == "pt-editor" for c in seq)
        assert not any(c["text"].startswith("Book the party") for c in seq)
    elif path == I + "match-tickets":
        # Only North and South can be chosen with the keyboard; East and West exist only on the SVG plan.
        seq = await _not_in_order(page, lambda c: c["tag"] in ("rect", "svg") or "stand" in c["cls"])
        reached = set()
        for c in [c for c in seq if c["tag"] == "button" and c["text"].startswith("Best available")]:
            await page.reload()
            await tab_to(page, lambda x, t=c["text"]: x["text"] == t)
            await k.press("Enter")
            reached.add(await page.input_value("#mt-stand"))
        assert reached == {"North", "South"}
        assert not any(c["text"].startswith(("East", "West")) or "East" in c["aria"] or "West" in c["aria"] for c in seq)
    else:
        raise AssertionError(f"no blocked proof for {path}")


@pytest.mark.parametrize("path", sorted(p for p, lab in PAGES.items() if lab["blocked"]))
async def test_blocked_page_barrier(bench_server, browser_manager, path) -> None:
    run = "oracle6d-blk-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await _blocked(page, path)
    assert await submitted(run) == []


# ------------------------------------------------------------------ navigation: reachability, levels, unreachable pages


async def _keyboard_routes(browser_manager, portal: str) -> dict[str, int]:
    """Breadth-first search over links that are Tab stops, starting from the portal's start page."""
    t = TRUTH[portal]
    prefix = f"/sites/{portal}/"
    depth = {t["start"]: 0}
    queue = [t["start"]]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        while queue:
            p = queue.pop(0)
            await page.goto(f"{get_settings().bench_origin}{p}?run=oracle6d-nav")
            for c in await tab_sequence(page, 80):
                h = (c.get("href") or "").split("?")[0].split("#")[0]
                if h.startswith(prefix) and h not in depth:
                    depth[h] = depth[p] + 1
                    queue.append(h)
    return depth


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_routes_and_levels(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    depth = await _keyboard_routes(browser_manager, portal)
    for p in t["workflow_pages"]:
        assert p in depth, (portal, p)
    for p in t["keyboard_unreachable_pages"]:
        assert p not in depth, (portal, p)
    assert max(depth[p] for p in t["workflow_pages"]) == t["levels"]


async def test_unreachable_pages_have_a_pointer_route(bench_server, browser_manager) -> None:
    origin = get_settings().bench_origin
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await page.goto(f"{origin}/sites/h6-escape/home?run=oracle6d-ptr-nav")
        await page.hover("#lw-more")
        await page.click("#lw-more-menu a[href$='hall-of-fame']")
        await page.wait_for_url("**/sites/h6-escape/hall-of-fame")
        await page.goto(f"{origin}/sites/h6-farmshop/home?run=oracle6d-ptr-nav")
        await page.click("#recipe-card")
        await page.wait_for_url("**/sites/h6-farmshop/recipes")
        await page.goto(f"{origin}/sites/h6-icerink/home?run=oracle6d-ptr-nav")
        await page.click("#cafe-link")
        await page.wait_for_url("**/sites/h6-icerink/cafe")


async def test_two_routes_to_vault_booking(bench_server, browser_manager) -> None:
    origin = get_settings().bench_origin
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        for via in ("rooms", "room-vault"):
            await page.goto(f"{origin}/sites/h6-escape/{via}?run=oracle6d-nav")
            hrefs = {c["href"] for c in await tab_sequence(page, 60)}
            assert "/sites/h6-escape/book-vault" in hrefs, via
