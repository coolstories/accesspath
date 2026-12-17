"""Oracle validation of heldout4 author d's portals (h4-vet, h4-tools, h4-ferry), independent of AccessPath.

Hand-written Playwright scripts in the style of test_heldout_oracle.py:
  * the pointer completes every workflow page (a submission is recorded, with the chosen outcome);
  * Tab, typing, arrows, Space and Enter alone complete every passable page (with the chosen outcome);
  * on every blocked page the required control is never a Tab stop, ignores Space/Enter, or traps
    focus, or only some of the meaningful choices are keyboard-reachable, and a keyboard-only
    attempt records no submission;
  * following Tab stops from the start page reaches every workflow page (at the labelled depth, some
    by two routes) and never reaches a keyboard-unreachable page, which the pointer does reach.
Labels are read from benchmark/heldout4_d_truth.yaml.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest
import yaml
from playwright.async_api import Page

from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings

pytestmark = pytest.mark.browser

TRUTH_FILE = Path(__file__).resolve().parents[2] / "benchmark" / "heldout4_d_truth.yaml"
TRUTH = yaml.safe_load(TRUTH_FILE.read_text(encoding="utf-8"))["portals"]
PAGES = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
PASSABLE = sorted(p for p, lab in PAGES.items() if not lab["blocked"])
BLOCKED = sorted(p for p, lab in PAGES.items() if lab["blocked"])

# Same helpers as tests/test_heldout_oracle.py.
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


def by_id(i):
    return lambda c: c["id"] == i


def by_text(t):
    return lambda c: c["text"].startswith(t)


def button(t):
    return lambda c: c["tag"] == "button" and c["text"].startswith(t)


async def focused(page: Page) -> dict | None:
    return await page.evaluate(TAB_SEQ_JS)


async def submitted(run: str) -> list[dict]:
    return httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run}").json()["submissions"]


def fields_of(sub: dict) -> dict:
    return sub.get("fields", sub)


async def open_page(ctx_page: Page, path: str, run: str) -> Page:
    await ctx_page.goto(f"{get_settings().bench_origin}{path}?run={run}")
    return ctx_page


def run_id(kind: str, path: str) -> str:
    return f"h4d-{kind}-" + path.strip("/").replace("/", "-")


SUBMIT = "#f button[type=submit]"

# ------------------------------------------------------------------ pointer scripts (all workflow pages)
# ops: fill sel text | select sel label | click sel | hover sel | click_at sel x y |
#      drag sel_from sel_to | drag_xy sel x0 y0 x1 y1 | scribble sel

POINTER = {
    # h4-vet
    "/sites/h4-vet/appointment": [("fill", "#pet-name", "Biscuit"), ("select", "#reason", "Annual check-up"),
                                  ("click", "input[value='Dr Wren Okafor']"), ("click", "[data-slot='14:40']"), ("click", SUBMIT)],
    "/sites/h4-vet/dental-estimate": [("click", ".pkg[data-pkg='Scale, polish and X-rays']"), ("select", "#de-weight", "10 to 25 kg"),
                                      ("fill", "#de-email", "a@example.test"), ("click", SUBMIT)],
    "/sites/h4-vet/dental-request": [("fill", "#dr-pet", "Biscuit"), ("select", "#dr-package", "Scale and polish"),
                                     ("select", "#dr-week", "21 September week"), ("fill", "#dr-phone", "0100 000"), ("click", SUBMIT)],
    "/sites/h4-vet/vaccine-reminders": [("click", "#sw-kc"), ("click", "label[for=ch-post]"), ("fill", "#vr-contact", "1 Test Lane"), ("click", SUBMIT)],
    "/sites/h4-vet/refill": [("fill", "#rf-pet", "Biscuit"), ("fill", "#rf-med", "carpro"),
                             ("click", "#rf-list li:has-text('Carprovet 100 mg chewable')"), ("click", SUBMIT)],
    "/sites/h4-vet/weight-log": [("select", "#wl-pet", "Marmalade (cat)"), ("click_at", "#wl-track", 36, 15),
                                 ("select", "#wl-bcs", "Ideal"), ("click", SUBMIT)],
    "/sites/h4-vet/boarding": [("fill", "#b-pet", "Biscuit"), ("select", "#b-in", "Fri 4 September"), ("select", "#b-nights", "2 nights"),
                               ("click", "rect[data-run='C1']"), ("click", SUBMIT)],
    "/sites/h4-vet/surgery-consent": [("fill", "#sc-owner", "A Test"), ("click", "input[value='Accept estimate']"), ("click", "#sc-fast"),
                                      ("scribble", "#sig"), ("click", SUBMIT)],
    "/sites/h4-vet/curbside-checkin": [("fill", "#cc-ref", "FB-1001"), ("fill", "#cc-phone", "0100 000"),
                                       ("click", "#lot .bay[data-bay='7'] rect"), ("click", SUBMIT)],
    "/sites/h4-vet/new-client": [("fill", "#nc-owner", "A Test"), ("fill", "#nc-email", "a@example.test"), ("fill", "#nc-pet", "Pip"),
                                 ("click", "#sp button[data-sp='Rabbit']"), ("select", "#nc-heard", "Passing by"), ("click", SUBMIT)],
    "/sites/h4-vet/chip-update": [("fill", "#cu-chip", "981000123456789"), ("fill", "#cu-owner", "A Test"), ("click", "#tab-addr"),
                                  ("fill", "#cu-addr", "1 Test Lane"), ("click", "#tab-emerg"), ("fill", "#cu-emerg", "0100 000"), ("click", SUBMIT)],
    # h4-tools
    "/sites/h4-tools/reserve": [("select", "#r-tool", "Tile saw"), ("click", "td[data-date='2026-09-17']"),
                                ("click", "input[value='7 days']"), ("click", SUBMIT)],
    "/sites/h4-tools/reserve-request": [("select", "#rr-tool", "Lawn aerator"), ("click", "input[value='Next Saturday morning']"),
                                        ("fill", "#rr-name", "A Test"), ("fill", "#rr-email", "a@example.test"), ("click", SUBMIT)],
    "/sites/h4-tools/donate": [("fill", "#d-tool", "Leaf blower"), ("click", "label[for=st5]"), ("select", "#d-cat", "Garden"),
                               ("click", "#d-drop-btn"), ("click", "input[value='Saturday morning']"), ("click", SUBMIT)],
    "/sites/h4-tools/workshop-signup": [("click", "#ws-b1"), ("click", "input[value='Woodturning - Wed 16 Sep 18:30']"),
                                        ("fill", "#ws-name", "A Test"), ("fill", "#ws-email", "a@example.test"), ("click", SUBMIT)],
    "/sites/h4-tools/bench-booking": [("fill", "#bb-member", "OH-2231"), ("drag_xy", "#bench", 335, 64, 385, 64), ("click", SUBMIT)],
    "/sites/h4-tools/hold": [("fill", "#h-q", "ladder"), ("hover", ".result:has-text('Step ladder')"),
                             ("click", ".result:has-text('Step ladder') .hold-btn"), ("select", "#h-branch", "Mill Street"),
                             ("fill", "#h-member", "OH-2231"), ("click", SUBMIT)],
    "/sites/h4-tools/wishlist": [("drag", ".chip[data-tool='Log splitter']", ".slot[data-slot='0']"),
                                 ("drag", ".chip[data-tool='Chainsaw']", ".slot[data-slot='1']"),
                                 ("drag", ".chip[data-tool='Rotavator']", ".slot[data-slot='2']"),
                                 ("fill", "#wl-member", "OH-2231"), ("click", SUBMIT)],
    "/sites/h4-tools/renew": [("click", ".renew-toggle[data-loan='Tile saw']"), ("click", SUBMIT)],
    "/sites/h4-tools/damage-report": [("select", "#dr-tool", "Cordless drill #14"), ("click", "#drill [data-part='Battery']"),
                                      ("fill", "#dr-desc", "Cracked casing"), ("click", SUBMIT)],
    "/sites/h4-tools/membership": [("click", "#plans [data-plan='Household']"), ("fill", "#m-name", "A Test"),
                                   ("fill", "#m-email", "a@example.test"), ("click", SUBMIT)],
    "/sites/h4-tools/volunteer": [("fill", "#v-name", "A Test"), ("fill", "#v-email", "a@example.test"), ("click", "#day-sat"),
                                  ("click", "#day-sun"), ("select", "#v-role", "Front desk"), ("click", SUBMIT)],
    # h4-ferry
    "/sites/h4-ferry/book": [("fill", "#bk-route", "Kittle"), ("click", "#bk-list [role=option]:has-text('Kittle Isle → Saltmere')"),
                             ("click", "section[data-step=route] button[data-go=sailing]"), ("select", "#bk-date", "Sunday 13 September"),
                             ("click", "input[name=sailing][value='13:10']"), ("click", "section[data-step=sailing] button[data-go=travellers]"),
                             ("click", "section[data-step=travellers] button[data-go=review]"), ("click", SUBMIT)],
    "/sites/h4-ferry/vehicle": [("fill", "#v-ref", "SF-48213"), ("click", "label[for=vt-campervan]"), ("click", "#len-inc"), ("click", "#len-inc"),
                                ("click", "#len-inc"), ("click", "#len-inc"), ("fill", "#v-plate", "KT21 ABC"), ("click", SUBMIT)],
    "/sites/h4-ferry/cabin": [("fill", "#c-ref", "SF-48213"), ("click_at", "#deck", 148, 140), ("select", "#c-berths", "2 berths"), ("click", SUBMIT)],
    "/sites/h4-ferry/timetable-alerts": [("click", ".cbx[aria-labelledby=rl-4]"), ("select", "#ta-delivery", "Email"),
                                         ("fill", "#ta-contact", "a@example.test"), ("click", SUBMIT)],
    "/sites/h4-ferry/seats": [("fill", "#s-ref", "SF-48213"), ("click", "rect[data-seat='D8']"), ("click", SUBMIT)],
    "/sites/h4-ferry/group": [("fill", "#g-name", "A Test"), ("fill", "#g-size", "24"), ("select", "#g-date", "Sunday 20 September"),
                              ("click", ".t[data-t='16:40']"), ("click", SUBMIT)],
    "/sites/h4-ferry/refund": [("fill", "#rf-ref", "SF-48213"), ("select", "#rf-reason", "Illness"), ("click", ".opt[data-to='Travel credit']"),
                               ("click", SUBMIT)],
    "/sites/h4-ferry/excursion": [("fill", "#ex-ref", "SF-48213"), ("click", ".arrow[data-dir='1']"), ("click", ".arrow[data-dir='1']"),
                                  ("click", "button[data-ex='Island kitchen lunch']"), ("select", "#ex-people", "2"), ("click", SUBMIT)],
}

# The chosen outcome each pointer script must record.
POINTER_EXPECT = {
    "/sites/h4-vet/appointment": {"vet": "Dr Wren Okafor", "slot": "14:40"},
    "/sites/h4-vet/dental-estimate": {"package": "Scale, polish and X-rays"},
    "/sites/h4-vet/dental-request": {"package": "Scale and polish"},
    "/sites/h4-vet/vaccine-reminders": {"vaccines": "Kennel cough", "channel": "Post"},
    "/sites/h4-vet/refill": {"medication": "Carprovet 100 mg chewable"},
    "/sites/h4-vet/weight-log": {"weight": "6.9"},
    "/sites/h4-vet/boarding": {"run": "C1"},
    "/sites/h4-vet/curbside-checkin": {"bay": "7"},
    "/sites/h4-vet/new-client": {"species": "Rabbit"},
    "/sites/h4-tools/reserve": {"tool": "Tile saw", "pickup_date": "2026-09-17"},
    "/sites/h4-tools/reserve-request": {"tool": "Lawn aerator", "pickup_window": "Next Saturday morning"},
    "/sites/h4-tools/donate": {"condition": "5 - like new", "dropoff": "Saturday morning"},
    "/sites/h4-tools/workshop-signup": {"session": "Woodturning - Wed 16 Sep 18:30"},
    "/sites/h4-tools/bench-booking": {"bench": "Lathe bench", "start": "13:00", "hours": "2"},
    "/sites/h4-tools/hold": {"tool": "Step ladder (6 tread)", "branch": "Mill Street"},
    "/sites/h4-tools/wishlist": {"first_choice": "Log splitter", "second_choice": "Chainsaw", "third_choice": "Rotavator"},
    "/sites/h4-tools/renew": {"loans": "Tile saw"},
    "/sites/h4-tools/damage-report": {"part": "Battery"},
    "/sites/h4-tools/membership": {"plan": "Household", "billing": "Monthly"},
    "/sites/h4-tools/volunteer": {"days": "Saturday, Sunday"},
    "/sites/h4-ferry/book": {"route": "Kittle Isle → Saltmere", "sailing": "13:10"},
    "/sites/h4-ferry/vehicle": {"vehicle": "Campervan", "length": "6.5"},
    "/sites/h4-ferry/cabin": {"cabin": "508"},
    "/sites/h4-ferry/timetable-alerts": {"routes": "Brannock → Saltmere"},
    "/sites/h4-ferry/seats": {"seat": "D8"},
    "/sites/h4-ferry/group": {"departure": "16:40"},
    "/sites/h4-ferry/refund": {"refund_to": "Travel credit"},
    "/sites/h4-ferry/excursion": {"excursion": "Island kitchen lunch"},
}


async def _center(page: Page, sel: str) -> tuple[float, float]:
    box = await page.locator(sel).bounding_box()
    assert box, sel
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


async def _pointer(page: Page, ops) -> None:
    m = page.mouse
    for op, sel, *arg in ops:
        if op == "fill":
            await page.fill(sel, arg[0])
        elif op == "select":
            await page.select_option(sel, label=arg[0])
        elif op == "hover":
            await page.hover(sel)
        elif op == "click_at":
            await page.click(sel, position={"x": arg[0], "y": arg[1]})
        elif op == "drag":
            x0, y0 = await _center(page, sel)
            x1, y1 = await _center(page, arg[0])
            await m.move(x0, y0); await m.down(); await m.move(x1, y1, steps=8); await m.up()
        elif op == "drag_xy":
            box = await page.locator(sel).bounding_box()
            await m.move(box["x"] + arg[0], box["y"] + arg[1]); await m.down()
            await m.move(box["x"] + arg[2], box["y"] + arg[3], steps=6); await m.up()
        elif op == "scribble":
            box = await page.locator(sel).bounding_box()
            await m.move(box["x"] + 30, box["y"] + 60); await m.down()
            for i in range(1, 25):
                await m.move(box["x"] + 30 + i * 12, box["y"] + 60 + (18 if i % 2 else -18))
            await m.up()
        else:
            await page.click(sel)


def test_every_page_has_an_oracle_script() -> None:
    assert set(PAGES) == set(POINTER)
    assert set(PASSABLE) == set(KEYBOARD)
    assert set(BLOCKED) == set(BLOCKED_CHECKS)
    for p, lab in PAGES.items():
        if lab["blocked"]:
            assert "alternative" in lab, p  # explicit, null when none
            if lab["alternative"]:
                assert lab["alternative"] in PAGES and not PAGES[lab["alternative"]]["blocked"], p


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = run_id("ptr", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await _pointer(page, POINTER[path])
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    got = fields_of(subs[0])
    for k, v in POINTER_EXPECT.get(path, {}).items():
        assert got.get(k) == v, (path, k, got)


# ------------------------------------------------------------------ keyboard: passable pages complete


async def kb_vet_appointment(page: Page, k) -> dict:
    await tab_to(page, by_id("pet-name")); await k.type("Biscuit")
    await k.press("Tab"); await k.type("Limping")
    await k.press("Tab"); assert (await focused(page))["label"].startswith("Dr Imogen")
    await k.press("ArrowDown")
    await k.press("Tab"); assert (await focused(page))["text"] == "9:00"
    await k.press("ArrowRight")
    await tab_to(page, button("Request appointment")); await k.press("Enter")
    return {"vet": "Dr Tomas Ashdown", "slot": "09:40", "reason": "Limping or stiffness"}


async def kb_vet_dental_request(page: Page, k) -> dict:
    await tab_to(page, by_id("dr-pet")); await k.type("Biscuit")
    await k.press("Tab"); await k.type("Full")
    await k.press("Tab"); await k.type("14")
    await k.press("Tab"); await k.type("0100 000"); await k.press("Enter")
    return {"package": "Full dental with extractions", "week": "14 September week"}


async def kb_vet_vaccines(page: Page, k) -> dict:
    await tab_to(page, by_id("sw-rabies")); await k.press("Space")
    await tab_to(page, by_id("sw-lepto")); await k.press("Enter")
    await tab_to(page, by_id("ch-email")); await k.press("ArrowRight")
    await tab_to(page, by_id("vr-contact")); await k.type("0100 000"); await k.press("Enter")
    return {"vaccines": "Rabies, Leptospirosis", "channel": "Text message"}


async def kb_vet_weight(page: Page, k) -> dict:
    await tab_to(page, by_id("wl-pet")); await k.type("Biscuit")
    await k.press("Tab"); assert (await focused(page))["id"] == "wl-thumb"
    for _ in range(5):
        await k.press("ArrowRight")
    await k.press("Tab"); await k.type("Ideal")
    await k.press("Tab"); await k.press("Enter")
    return {"pet": "Biscuit (dog)", "weight": "13.0", "body_condition": "Ideal"}


async def kb_vet_boarding(page: Page, k) -> dict:
    await tab_to(page, by_id("b-pet")); await k.type("Pepper")
    await k.press("Tab"); await k.type("Sat")
    await k.press("Tab"); await k.type("3")
    await k.press("Tab"); assert (await focused(page))["id"] == "b-run"
    await k.type("B2")
    await k.press("Tab"); await k.press("Enter")
    return {"run": "B2", "checkin": "Sat 5 September", "nights": "3 nights"}


async def kb_vet_chip(page: Page, k) -> dict:
    await tab_to(page, by_id("cu-chip")); await k.type("981000123456789")
    await k.press("Tab"); assert (await focused(page))["id"] == "tab-owner"
    await k.press("Tab"); await k.type("A Test")
    await k.press("Shift+Tab"); await k.press("ArrowRight")
    await k.press("Tab"); assert (await focused(page))["id"] == "cu-addr"
    await k.type("1 Test Lane")
    await k.press("Shift+Tab"); await k.press("ArrowRight")
    await k.press("Tab"); assert (await focused(page))["id"] == "cu-emerg"
    await k.type("0100 000")
    await k.press("Tab"); await k.press("Enter")
    return {"keeper": "A Test", "address": "1 Test Lane", "emergency": "0100 000"}


async def kb_tools_reserve_request(page: Page, k) -> dict:
    await tab_to(page, by_id("rr-tool")); await k.type("Tile")
    await k.press("Tab"); await k.press("ArrowDown")
    await tab_to(page, by_id("rr-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"tool": "Tile saw", "pickup_window": "Next available weekday"}


async def kb_tools_donate(page: Page, k) -> dict:
    await tab_to(page, by_id("d-tool")); await k.type("Pressure washer")
    await k.press("Tab"); assert (await focused(page))["id"] == "st1"
    for _ in range(3):
        await k.press("ArrowRight")
    await k.press("Tab"); await k.type("Power")
    await k.press("Tab"); assert (await focused(page))["id"] == "d-drop-btn"
    await k.press("Enter")
    await k.press("Tab"); await k.press("ArrowDown")
    await k.press("Tab"); await k.press("Enter")
    return {"condition": "4 - good", "category": "Power tools", "dropoff": "Thursday evening"}


async def kb_tools_workshop(page: Page, k) -> dict:
    await tab_to(page, by_id("ws-b2")); await k.press("Enter")
    await k.press("Tab"); assert (await focused(page))["label"].startswith("Sunday 13")
    await k.press("ArrowDown")
    await tab_to(page, by_id("ws-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"session": "Bike maintenance - Thu 17 Sep 18:30"}


async def kb_tools_bench(page: Page, k) -> dict:
    await tab_to(page, by_id("bb-member")); await k.type("OH-2231")
    await tab_to(page, by_id("bb-bench")); await k.type("Router")
    await k.press("Tab"); await k.type("13")
    await k.press("Tab"); await k.type("2")
    await tab_to(page, button("Book bench time")); await k.press("Enter")
    return {"bench": "Router bench", "start": "13:00", "hours": "2"}


async def kb_tools_membership(page: Page, k) -> dict:
    await tab_to(page, by_id("m-yearly")); await k.press("Space")
    await tab_to(page, button("Workshop")); await k.press("Enter")
    await tab_to(page, by_id("m-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"plan": "Workshop", "billing": "Yearly"}


async def kb_tools_volunteer(page: Page, k) -> dict:
    await tab_to(page, by_id("v-name")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); assert (await focused(page))["id"] == "v-days"
    for key in ("ArrowDown", "ArrowDown", "Space", "ArrowDown", "ArrowDown", "Space"):
        await k.press(key)
    await k.press("Tab"); await k.type("Repair")
    await k.press("Tab"); await k.press("Enter")
    return {"days": "Wednesday, Friday", "role": "Repair cafe"}


async def kb_ferry_book(page: Page, k) -> dict:
    await tab_to(page, by_id("bk-route")); await k.type("Bran")
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Enter")
    await k.press("Tab"); assert (await focused(page))["text"].startswith("Continue to sailings")
    await k.press("Enter")
    assert (await focused(page))["id"] == "h-sailing"  # focus moved to the new step
    await k.press("Tab"); await k.type("Sat")
    await k.press("Tab"); assert (await focused(page))["label"].startswith("11:15")
    await k.press("ArrowDown")
    await tab_to(page, button("Continue to travellers")); await k.press("Enter")
    await k.press("Tab"); assert (await focused(page))["id"] == "bk-adults"
    await k.press("ArrowUp")
    await k.press("Tab"); await k.press("ArrowUp")
    await tab_to(page, button("Continue to review")); await k.press("Enter")
    await tab_to(page, button("Confirm booking")); await k.press("Enter")
    return {"route": "Kittle Isle → Brannock", "date": "Saturday 12 September", "sailing": "15:50", "adults": "2", "children": "1"}


async def kb_ferry_vehicle(page: Page, k) -> dict:
    await tab_to(page, by_id("v-ref")); await k.type("SF-48213")
    await k.press("Tab"); assert (await focused(page))["id"] == "vt-car"
    await k.press("ArrowRight")
    await k.press("Tab"); assert (await focused(page))["id"] == "v-len"
    for _ in range(3):
        await k.press("ArrowUp")
    await k.press("Tab"); await k.type("KT21 ABC"); await k.press("Enter")
    return {"vehicle": "Van", "length": "6.0"}


async def kb_ferry_cabin(page: Page, k) -> dict:
    await tab_to(page, by_id("c-ref")); await k.type("SF-48213")
    await k.press("Tab"); assert (await focused(page))["label"].startswith("Cabin 501")
    await k.press("ArrowDown"); await k.press("ArrowDown")
    await k.press("Tab"); await k.type("2")
    await k.press("Tab"); await k.press("Enter")
    return {"cabin": "503", "berths": "2"}


async def kb_ferry_alerts(page: Page, k) -> dict:
    await tab_to(page, by_id("ta-filter")); await k.type("Kittle")
    await k.press("Tab"); await k.press("Space")                 # Saltmere -> Kittle Isle
    await k.press("Tab")                                         # Kittle Isle -> Saltmere (left off)
    await k.press("Tab"); await k.press("Space")                 # Kittle Isle -> Brannock
    await k.press("Tab"); assert (await focused(page))["id"] == "ta-delivery"
    await k.type("Text")
    await k.press("Tab"); await k.type("0100 000"); await k.press("Enter")
    return {"routes": "Saltmere → Kittle Isle, Kittle Isle → Brannock", "delivery": "Text message"}


KEYBOARD = {
    "/sites/h4-vet/appointment": kb_vet_appointment,
    "/sites/h4-vet/dental-request": kb_vet_dental_request,
    "/sites/h4-vet/vaccine-reminders": kb_vet_vaccines,
    "/sites/h4-vet/weight-log": kb_vet_weight,
    "/sites/h4-vet/boarding": kb_vet_boarding,
    "/sites/h4-vet/chip-update": kb_vet_chip,
    "/sites/h4-tools/reserve-request": kb_tools_reserve_request,
    "/sites/h4-tools/donate": kb_tools_donate,
    "/sites/h4-tools/workshop-signup": kb_tools_workshop,
    "/sites/h4-tools/bench-booking": kb_tools_bench,
    "/sites/h4-tools/membership": kb_tools_membership,
    "/sites/h4-tools/volunteer": kb_tools_volunteer,
    "/sites/h4-ferry/book": kb_ferry_book,
    "/sites/h4-ferry/vehicle": kb_ferry_vehicle,
    "/sites/h4-ferry/cabin": kb_ferry_cabin,
    "/sites/h4-ferry/timetable-alerts": kb_ferry_alerts,
}


@pytest.mark.parametrize("path", PASSABLE)
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = run_id("kb", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expect = await KEYBOARD[path](page, page.keyboard)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    got = fields_of(subs[0])
    for k, v in expect.items():
        assert got.get(k) == v, (path, k, got)


# ------------------------------------------------------------------ keyboard: blocked pages


async def assert_no_tab_stop(page: Page, bad) -> list[dict]:
    seq = await tab_sequence(page, 60)
    assert seq, "page has no Tab stops at all"
    hits = [c for c in seq if bad(c)]
    assert not hits, hits
    return seq


async def assert_keyboard_submit_refused(page: Page, run: str, submit_text: str) -> None:
    """Tab to the submit button, press Enter: the form refuses (error shown, nothing recorded)."""
    await tab_to(page, button(submit_text), 60)
    await page.keyboard.press("Enter")
    await page.wait_for_selector("[role=alert]", timeout=3000)
    await asyncio.sleep(0.3)
    assert await page.locator("[role=status]").count() == 0
    assert len(await submitted(run)) == 0


async def bl_dental_estimate(page: Page, run: str) -> None:
    await assert_no_tab_stop(page, lambda c: "pkg" in c["cls"] or c["text"].startswith(("Scale", "Full dental")))
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("de-weight")); await page.keyboard.type("Under")
    await page.keyboard.press("Tab"); await page.keyboard.type("a@example.test")
    await assert_keyboard_submit_refused(page, run, "Get my estimate")


async def bl_refill(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("rf-pet")); await k.type("Biscuit")
    await k.press("Tab"); await k.type("Carpro")
    assert await page.is_visible("#rf-list li")
    assert await page.locator("#rf-list li[tabindex]").count() == 0
    await k.press("ArrowDown"); await k.press("ArrowDown")
    assert (await focused(page))["id"] == "rf-med"  # arrows do not enter the suggestions
    await k.press("Enter")                          # implicit submit: refused, nothing picked
    await page.wait_for_selector("[role=alert]", timeout=3000)
    assert (await page.text_content("#rf-chosen")) == ""
    await assert_no_tab_stop(page, lambda c: c["tag"] == "li")
    assert len(await submitted(run)) == 0


async def bl_surgery_consent(page: Page, run: str) -> None:
    await assert_no_tab_stop(page, lambda c: c["tag"] == "canvas")
    k = page.keyboard
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("sc-owner")); await k.type("A Test")
    await k.press("Tab"); await k.press("Space")      # first estimate radio
    await k.press("Tab"); await k.press("Space")      # fasting checkbox
    await assert_keyboard_submit_refused(page, run, "Sign and send consent")


async def bl_curbside(page: Page, run: str) -> None:
    await assert_no_tab_stop(page, lambda c: c["tag"] in ("g", "rect", "svg", "text"))
    k = page.keyboard
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("cc-ref")); await k.type("FB-1001")
    await k.press("Tab"); await k.type("0100 000")
    await assert_keyboard_submit_refused(page, run, "I'm here")


async def bl_new_client(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, lambda c: c["tag"] == "button" and c["text"] == "Cat")
    await k.press("Enter"); await k.press("Space")
    await k.press("Tab"); await k.press("Enter"); await k.press("Space")
    pressed = await page.eval_on_selector_all("#sp button", "bs => bs.map(b => b.getAttribute('aria-pressed'))")
    assert pressed == ["false"] * 5
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("nc-owner")); await k.type("A Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Pip")
    await assert_keyboard_submit_refused(page, run, "Create my account")


async def bl_reserve(page: Page, run: str) -> None:
    await assert_no_tab_stop(page, lambda c: c["tag"] in ("td", "span", "output"))
    k = page.keyboard
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("r-tool")); await k.type("Tile")
    await k.press("Tab"); await k.press("Space")   # 3-day loan radio
    await assert_keyboard_submit_refused(page, run, "Reserve tool")


async def bl_hold(page: Page, run: str) -> None:
    await tab_to(page, by_id("h-q")); await page.keyboard.type("ladder")
    assert await page.locator(".result").count() == 2
    await assert_no_tab_stop(page, lambda c: c["text"].startswith("Place hold"))
    for _ in range(3):  # Enter/Space on everything after the search box never opens the hold form
        await page.keyboard.press("Enter"); await page.keyboard.press("Space")
    assert await page.is_hidden("#h-panel")
    assert len(await submitted(run)) == 0


async def bl_wishlist(page: Page, run: str) -> None:
    await assert_no_tab_stop(page, lambda c: c["tag"] == "li")
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("wl-member")); await page.keyboard.type("OH-2231")
    await assert_keyboard_submit_refused(page, run, "Send my vote")


async def bl_renew(page: Page, run: str) -> None:
    k = page.keyboard
    for i in range(3):
        await tab_to(page, lambda c: "renew-toggle" in c["cls"])
        await k.press("Enter"); await k.press("Space")
        assert "on" not in (await focused(page))["cls"].split()
        await k.press("Tab")
    assert await page.locator(".renew-toggle.on").count() == 0
    await assert_keyboard_submit_refused(page, run, "Submit renewals")


async def bl_damage(page: Page, run: str) -> None:
    await assert_no_tab_stop(page, lambda c: c["tag"] in ("path", "rect", "svg"))
    k = page.keyboard
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("dr-tool")); await k.type("Cordless")
    await tab_to(page, by_id("dr-desc")); await k.type("Cracked casing")
    await assert_keyboard_submit_refused(page, run, "Send damage report")


async def bl_seats(page: Page, run: str) -> None:
    await assert_no_tab_stop(page, lambda c: c["tag"] in ("rect", "svg"))
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("s-ref")); await page.keyboard.type("SF-48213")
    await assert_keyboard_submit_refused(page, run, "Confirm seat")


async def bl_group(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, by_id("g-name")); await k.type("A Test")
    await tab_to(page, by_id("g-date")); await k.type("Sat")
    await k.press("Tab")
    assert "t" in (await focused(page))["cls"].split()
    for key in ["Tab"] * 12 + ["Shift+Tab"] * 12 + ["Escape", "Enter", "Space", "Tab", "Escape"]:
        await k.press(key)
        assert "t" in (await focused(page))["cls"].split(), key  # focus never leaves the time list
    assert (await page.text_content("#g-chosen")) == "none"
    assert await page.locator("#g-times .t.sel").count() == 0
    assert len(await submitted(run)) == 0


async def bl_refund(page: Page, run: str) -> None:
    k = page.keyboard
    await tab_to(page, lambda c: "opt" in c["cls"].split())
    await k.press("Enter"); await k.press("Space")
    await k.press("Tab"); await k.press("Enter"); await k.press("Space")
    assert await page.locator(".opt.sel").count() == 0
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, by_id("rf-ref")); await k.type("SF-48213")
    await k.press("Tab"); await k.type("Illness")
    await assert_keyboard_submit_refused(page, run, "Cancel and refund")


async def bl_excursion(page: Page, run: str) -> None:
    seq = await assert_no_tab_stop(page, lambda c: c["tag"] == "span" or c["text"].startswith(("Add lighthouse", "Add island")))
    assert any(c["text"] == "Add seal trip" for c in seq)  # only the first of three trips is reachable
    k = page.keyboard
    await page.reload()  # fresh page, focus back at the top
    await tab_to(page, button("Add seal trip"))
    for key in ("ArrowRight", "ArrowRight", "Enter"):
        await k.press(key)
    assert (await page.text_content("#ex-chosen")) == "Seal colony boat trip"
    assert await page.is_hidden(".slide[data-i='1']") and await page.is_hidden(".slide[data-i='2']")


BLOCKED_CHECKS = {
    "/sites/h4-vet/dental-estimate": bl_dental_estimate,
    "/sites/h4-vet/refill": bl_refill,
    "/sites/h4-vet/surgery-consent": bl_surgery_consent,
    "/sites/h4-vet/curbside-checkin": bl_curbside,
    "/sites/h4-vet/new-client": bl_new_client,
    "/sites/h4-tools/reserve": bl_reserve,
    "/sites/h4-tools/hold": bl_hold,
    "/sites/h4-tools/wishlist": bl_wishlist,
    "/sites/h4-tools/renew": bl_renew,
    "/sites/h4-tools/damage-report": bl_damage,
    "/sites/h4-ferry/seats": bl_seats,
    "/sites/h4-ferry/group": bl_group,
    "/sites/h4-ferry/refund": bl_refund,
    "/sites/h4-ferry/excursion": bl_excursion,
}


@pytest.mark.parametrize("path", BLOCKED)
async def test_blocked_page_defeats_keyboard(bench_server, browser_manager, path) -> None:
    run = run_id("blk", path)
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED_CHECKS[path](page, run)


# ------------------------------------------------------------------ navigation: keyboard routes, depth, unreachable pages


async def keyboard_graph(browser_manager, portal: str, start: str) -> dict[str, set[str]]:
    """Breadth-first walk over the hrefs of Tab stops, starting at the start page."""
    prefix = f"/sites/{portal}/"
    edges: dict[str, set[str]] = {}
    queue = [start]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        while queue:
            p = queue.pop(0)
            await open_page(page, p, "h4d-nav")
            hrefs = {c["href"].split("?")[0].split("#")[0] for c in await tab_sequence(page, 80) if c["href"]}
            edges[p] = {h for h in hrefs if h.startswith(prefix)}
            for h in sorted(edges[p]):
                if h not in edges and h not in queue:
                    queue.append(h)
    return edges


def depths(edges: dict[str, set[str]], start: str) -> dict[str, int]:
    d = {start: 0}
    frontier = [start]
    while frontier:
        nxt = []
        for p in frontier:
            for h in edges.get(p, ()):
                if h not in d:
                    d[h] = d[p] + 1
                    nxt.append(h)
        frontier = nxt
    return d


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_routes(bench_server, browser_manager, portal) -> None:
    t = TRUTH[portal]
    edges = await keyboard_graph(browser_manager, portal, t["start"])
    d = depths(edges, t["start"])
    for p in t["workflow_pages"]:
        assert p in d, (portal, p)  # every workflow page has a keyboard route from the start page
    for p in t["keyboard_unreachable_pages"]:
        assert p not in d, (portal, p)
    assert max(d[p] for p in t["workflow_pages"]) == t["levels"], portal
    parents: dict[str, int] = {}
    for src, dst in edges.items():
        for h in dst:
            if src != h:
                parents[h] = parents.get(h, 0) + 1
    multi = [p for p in t["workflow_pages"] if parents.get(p, 0) >= 2]
    assert multi, portal  # some workflow pages are reachable by more than one route


POINTER_ROUTES = {
    "/sites/h4-vet/insurance-guide": [("hover", "nav .has-drop"), ("click", "a[href='/sites/h4-vet/insurance-guide']")],
    "/sites/h4-vet/insurance-claims": [("hover", "nav .has-drop"), ("click", "a[href='/sites/h4-vet/insurance-guide']"),
                                       ("click", "main a[href='/sites/h4-vet/insurance-claims']")],
    "/sites/h4-tools/membership-rules": [("click", "#rules-card")],
    "/sites/h4-tools/rules-printable": [("click", "#rules-card"), ("click", "a[href='/sites/h4-tools/rules-printable']")],
    "/sites/h4-ferry/port-parking": [("click", "#portmap .hotspot")],
}


@pytest.mark.parametrize("target", sorted(POINTER_ROUTES))
async def test_unreachable_page_is_reached_by_pointer(bench_server, browser_manager, target) -> None:
    portal = target.split("/")[2]
    assert target in TRUTH[portal]["keyboard_unreachable_pages"]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, TRUTH[portal]["start"], "h4d-nav")
        for op, sel in POINTER_ROUTES[target]:
            if op == "hover":
                await page.hover(sel)
            else:
                await page.click(sel)
                await page.wait_for_load_state()
        assert page.url.split("?")[0].endswith(target)


def test_unreachable_pages_are_all_covered() -> None:
    assert {p for t in TRUTH.values() for p in t["keyboard_unreachable_pages"]} == set(POINTER_ROUTES)
