"""Oracle validation of heldout6 author-b portals (h6-skiresort, h6-driving, h6-carhire), independent of AccessPath.

Hand-written Playwright scripts in the style of test_heldout_oracle.py:
- the pointer completes every workflow page (a submission is recorded, with the chosen outcome);
- keyboard input alone (Tab, typing, arrows, Space, Enter, Escape) completes every passable page;
- on every blocked page, the required control is never a Tab stop, ignores Space/Enter, or only some
  meaningful choices are keyboard-reachable, and a keyboard-only attempt records nothing;
- keyboard-unreachable pages have no keyboard route from the start page (but a pointer route);
- every workflow page is reachable from the start page through Tab stops.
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

ROOT = Path(__file__).resolve().parents[2]
TRUTH = yaml.safe_load((ROOT / "benchmark" / "heldout6_b_truth.yaml").read_text())["portals"]
PAGES = {p: lab for t in TRUTH.values() for p, lab in t["workflow_pages"].items()}
BLOCKED = sorted(p for p, lab in PAGES.items() if lab["blocked"])
PASSABLE = sorted(p for p, lab in PAGES.items() if not lab["blocked"])

S, D, C = "/sites/h6-skiresort/", "/sites/h6-driving/", "/sites/h6-carhire/"

TAB_SEQ_JS = """() => { let e = document.activeElement;
  for (let i = 0; e && i < 10; i++) { if (e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement;
    else if (e.tagName === 'IFRAME' && e.contentDocument && e.contentDocument.activeElement !== e.contentDocument.body) e = e.contentDocument.activeElement; else break; }
  if (!e || e === document.body) return null;
  const lab = e.labels && e.labels[0] ? e.labels[0].textContent.trim() : '';
  return {tag: e.tagName.toLowerCase(), id: e.id, text: (e.textContent || '').trim().slice(0, 40), label: lab,
          href: e.getAttribute('href'), cls: e.className && e.className.baseVal === undefined ? e.className : '',
          role: e.getAttribute('role') || '', type: e.getAttribute('type') || '', aria: e.getAttribute('aria-label') || '', value: e.value === undefined ? null : e.value}; }"""


async def tab_sequence(page: Page, limit: int = 60) -> list[dict]:
    seq: list[dict] = []
    for _ in range(limit):
        await page.keyboard.press("Tab")
        cur = await page.evaluate(TAB_SEQ_JS)
        if cur is None or (seq and cur == seq[0]):
            break
        seq.append(cur)
    return seq


async def tab_to(page: Page, pred, limit: int = 60) -> None:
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


def by_aria(a):
    return lambda c: c["aria"] == a


def by_role(r):
    return lambda c: c["role"] == r


async def submitted(run: str) -> list[dict]:
    return httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run}").json()["submissions"]


def fields_of(sub: dict) -> dict:
    return sub.get("fields", sub)


async def open_page(ctx_page: Page, path: str, run: str) -> Page:
    await ctx_page.goto(f"{get_settings().bench_origin}{path}?run={run}")
    return ctx_page


# ------------------------------------------------------------------ truth file consistency


def test_truth_shape_and_counts() -> None:
    assert set(TRUTH) == {"h6-skiresort", "h6-driving", "h6-carhire"}
    for portal, t in TRUTH.items():
        assert t["split"] == "heldout6"
        assert t["start"] == f"/sites/{portal}/home"
        assert isinstance(t["levels"], int)
        for p, lab in t["workflow_pages"].items():
            assert p.startswith(f"/sites/{portal}/")
            assert (ROOT / "benchmark" / "sites" / portal / (p.rsplit("/", 1)[1] + ".html")).exists(), p
            if lab["blocked"]:
                assert "alternative" in lab, p
                alt = lab["alternative"]
                if alt is not None:  # an alternative is a passable page on the same portal
                    assert alt in t["workflow_pages"] and not t["workflow_pages"][alt]["blocked"], p
                    assert "preserves_outcome" in lab, p
        for p in t["keyboard_unreachable_pages"]:
            assert (ROOT / "benchmark" / "sites" / portal / (p.rsplit("/", 1)[1] + ".html")).exists(), p
    assert len(BLOCKED) >= 13 and len(PASSABLE) >= 13
    assert sum(len(t["keyboard_unreachable_pages"]) for t in TRUTH.values()) >= 2
    assert sum(1 for p in BLOCKED if PAGES[p]["alternative"]) >= 2
    assert max(t["levels"] for t in TRUTH.values()) >= 2


def test_every_page_has_oracle_scripts() -> None:
    assert set(PAGES) == set(POINTER)
    assert set(PASSABLE) == set(KEYBOARD)
    assert set(BLOCKED) == set(BLOCKED_PROOF)


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

SUBMIT = ("click", "form button[type=submit]")

POINTER = {
    S + "day-pass": [("fill", "#dp-name", "Ana Test"), ("click", "#dp-type [data-v='Senior']"), ("click", "#dp-more"), ("click", "#dp-more"), SUBMIT],
    S + "season-pass": [("fill", "#sp-name", "Ana Test"), ("fill", "#sp-email", "a@example.test"), ("select", "#sp-tier", 2),
                        ("click", "#sp-map g[data-area='Pine Glades'] polygon"), SUBMIT],
    S + "lesson-private": [("fill", "#lp-name", "Ana Test"), ("select", "#lp-disc", 2), ("select", "#lp-date", 3), ("click", "#lp-time-btn"),
                           ("click", "#lp-times [data-t='13:30']"), SUBMIT],
    S + "group-lesson": [("fill", "#gl-name", "Ana Test"), ("click", ".lvl[data-level='Parallel']"), ("click", "#gl-s2"), SUBMIT],
    S + "kids-camp": [("fill", "#kc-name", "Sam Test"), ("select", "#kc-age", 3), ("click", "#kc-h3"), ("click", "#kc-p3 input"), SUBMIT],
    S + "rental-fit": [("fill", "#rf-name", "Ana Test"), ("drag", "#rf-thumb", 150, 0), ("select", "#rf-boot", 5),
                       ("click", "#rf-col [data-v='Pine green']"), SUBMIT],
    S + "locker": [("fill", "#lk-name", "Ana Test"), ("click", ".locker[data-n='B7']"), ("select", "#lk-days", 2), SUBMIT],
    S + "lift-status": [("click", "#ls-a3 > .ls-area"), ("click", "[data-lift='Summit Express']")],
    S + "pass-request": [("select", "#pr-type", 1), ("fill", "#pr-name", "Ana Test"), ("fill", "#pr-email", "a@example.test"),
                         ("fill", "#pr-details", "Season pass please"), SUBMIT],
    S + "snow-alerts": [("fill", "#sa-name", "Ana Test"), ("fill", "#sa-email", "a@example.test"), ("hover", "#sa-face"),
                        ("click", "#sa-list li[data-v='Weekly round-up']"), SUBMIT],
    D + "book-lesson": [("fill", "#bl-name", "Lee Test"), ("select", "#bl-len", 2), ("click_at", "#bl-cal", 260, 172), SUBMIT],
    D + "lesson-request": [("fill", "#lr-name", "Lee Test"), ("fill", "#lr-phone", "07000 000000"), ("select", "#lr-day", 3),
                           ("select", "#lr-time", 5), ("click", "input[name=lr-len][value='90 minutes']"), SUBMIT],
    D + "theory-test": [("fill", "#tt-centre", "Cold"), ("click", "#tt-list li:has-text('Coldharbour Lane')"),
                        ("click", "input[name=tt-session][value='Evening 18:30']"), ("fill", "#tt-name", "Lee Test"), SUBMIT],
    D + "intensive-course": [("fill", "#ic-name", "Lee Test"), ("select", "#ic-course", 1), ("fill", "#ic-pc", "EM1 4QT"),
                             ("click", "#ic-find"), ("click", ".ic-hit >> nth=1"), SUBMIT],
    D + "pass-plus": [("fill", "#pp-name", "Lee Test"), ("click", "#pp-o1"), ("click", "#pp-o5"), ("select", "#pp-month", 2), SUBMIT],
    D + "instructor-match": [("fill", "#im-name", "Lee Test"), ("fill", "#im-pc", "EM1 4QT"), ("click", "input[name=im-gear][value=Automatic]"),
                             ("drag_to", "#im-list li:nth-child(4) .grip", "#im-list li:nth-child(1)"), SUBMIT],
    D + "gift-voucher": [("fill", "#gv-to", "Kim Test"), ("fill", "#gv-email", "a@example.test"), ("drag", "#gv-thumb", 130, 0), SUBMIT],
    D + "cancel-lesson": [("hover", "#cl-table tbody tr:nth-child(2)"), ("click", "#cl-table tbody tr:nth-child(2) .cl-opt"),
                          ("click", "#cl-table tbody tr:nth-child(2) [data-act='Cancel lesson']"), ("select", "#cl-reason", 1), SUBMIT],
    D + "callback": [("fill", "#cb-name", "Lee Test"), ("fill", "#cb-phone", "07000 000000"), ("select", "#cb-topic", 3),
                     ("click", "input[name=cb-when][value=Lunchtime]"), SUBMIT],
    D + "mock-test": [("fill", "#mt-name", "Lee Test"), ("hover", "#mt-more"), ("click", "#mt-more-list li[data-route='Country lanes']"),
                      ("select", "#mt-date", 2), SUBMIT],
    C + "quote": [("select", "#kq-branch", 3), ("select", "#kq-date", 2), ("select", "#kq-days", 4), ("click", "text=Continue to vehicles"),
                  ("click", "#kq-class [data-v='Van']"), ("click", "text=Continue to your details"), ("fill", "#kq-name", "Jo Test"),
                  ("fill", "#kq-email", "a@example.test"), SUBMIT],
    C + "extras": [("fill", "#ex-ref", "KH-1234"), ("click", "kh-cover-picker .opt[data-v='Full']"), ("click", "#ex-form input[value='Child seat']"), SUBMIT],
    C + "branch-finder": [("fill", "#bf-q", "Hazelmere"), ("click", "#bf-list [role=option]:has-text('Hazelmere')")],
    C + "damage-report": [("fill", "#dr-ref", "KH-1234"), ("click", "#dr-car rect[data-panel='Bonnet']"), ("click", "#dr-car rect[data-panel='Left side']"),
                          ("fill", "#dr-desc", "Long scratch on the bonnet"), SUBMIT],
    C + "upgrade": [("fill", "#up-ref", "KH-1234"), ("drag", "#up-vp", -120, 0), SUBMIT],
    C + "return-time": [("fill", "#rt-ref", "KH-1234"), ("select", "#rt-date", 1), ("click", "#rt-time"), ("click", "#rt-dial text[data-h='17']"),
                        ("click", ".min[data-m='45']"), SUBMIT],
    C + "manage-booking": [("fill", "#mb-ref", "KH-1234"), ("select", "#mb-change", 2), ("select", "#mb-time", 5), ("fill", "#mb-email", "a@example.test"), SUBMIT],
    C + "saved-quotes": [("click", "[aria-label='Remove quote Q-1987']"), SUBMIT],
    C + "young-driver": [("fill", "#yd-ref", "KH-1234"), ("fill", "#yd-name", "Max Test"), ("select", "#yd-age", 2), ("select", "#yd-years", 3),
                         ("click", "#yd-ok"), SUBMIT],
}

POINTER_EXPECT = {
    S + "day-pass": {"pass_type": "Senior", "days": "3"},
    S + "season-pass": {"area": "Pine Glades"},
    S + "lesson-private": {"time": "13:30"},
    S + "kids-camp": {"week": "Easter week two"},
    S + "rental-fit": {"helmet_colour": "Pine green"},
    S + "locker": {"locker": "B7"},
    S + "lift-status": {"lift": "Summit Express"},
    S + "snow-alerts": {"frequency": "Weekly round-up"},
    D + "book-lesson": {"day": "Wed", "time": "13:00"},
    D + "theory-test": {"centre": "Coldharbour Lane"},
    D + "pass-plus": {"modules": "All-weather driving, Motorways"},
    D + "instructor-match": {"ranking": "Lower price > Patient teaching style > Evening and weekend lessons > Lessons from home"},
    D + "cancel-lesson": {"action": "Cancel lesson", "lesson": "Thu 15 Jan 17:00"},
    D + "mock-test": {"route": "Country lanes"},
    C + "quote": {"vehicle_class": "Van"},
    C + "extras": {"cover": "Full"},
    C + "branch-finder": {"branch": "Hazelmere"},
    C + "damage-report": {"panels": "Bonnet, Left side"},
    C + "upgrade": {"car": "Marlow hatchback"},
    C + "return-time": {"return_time": "17:45"},
    C + "saved-quotes": {"removed": "Q-1987"},
}


async def _center(page: Page, sel: str) -> tuple[float, float]:
    box = await page.locator(sel).first.bounding_box()
    assert box, sel
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = "oracle6b-ptr-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        for op, sel, *arg in POINTER[path]:
            if op == "fill":
                await page.fill(sel, arg[0])
            elif op == "select":
                await page.select_option(sel, index=arg[0])
            elif op == "hover":
                await page.hover(sel)
            elif op == "click_at":
                await page.click(sel, position={"x": arg[0], "y": arg[1]})
            elif op in ("drag", "drag_to"):
                x, y = await _center(page, sel)
                if op == "drag":
                    tx, ty = x + arg[0], y + arg[1]
                else:
                    box = await page.locator(arg[0]).first.bounding_box()
                    tx, ty = x, box["y"] + 3
                await page.mouse.move(x, y)
                await page.mouse.down()
                await page.mouse.move(tx, ty, steps=8)
                await page.mouse.move(tx, ty)
                await page.mouse.up()
            else:
                await page.click(sel)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    for k, v in POINTER_EXPECT.get(path, {}).items():
        assert fields_of(subs[0])[k] == v, (path, k, fields_of(subs[0]))


# ------------------------------------------------------------------ keyboard: passable pages complete


async def kb_day_pass(page, k):
    await tab_to(page, by_id("dp-name")); await k.type("Ana Test")
    await k.press("Tab"); await k.press("ArrowDown")  # radio group: Adult -> Youth
    await tab_to(page, by_id("dp-days")); await k.press("ArrowUp"); await k.press("ArrowUp")
    await tab_to(page, by_text("Add pass")); await k.press("Enter")
    return {"pass_type": "Youth", "days": "3"}


async def kb_lesson_private(page, k):
    await tab_to(page, by_id("lp-name")); await k.type("Ana Test")
    await k.press("Tab"); await k.type("Snow")
    await k.press("Tab"); await k.type("Mon")
    await k.press("Tab"); await k.press("Enter")  # opens the time listbox
    for _ in range(3):
        await k.press("ArrowDown")
    await k.press("Enter")
    await tab_to(page, by_text("Book private")); await k.press("Enter")
    return {"discipline": "Snowboard", "date": "Mon 11 Jan", "time": "10:30"}


async def kb_kids_camp(page, k):
    await tab_to(page, by_id("kc-name")); await k.type("Sam Test")
    await k.press("Tab"); await k.type("8")
    await tab_to(page, by_id("kc-h2")); await k.press("Enter")
    await k.press("Tab"); await k.press("Space")
    await tab_to(page, by_text("Reserve a camp")); await k.press("Enter")
    return {"week": "Easter week one", "age": "8"}


async def kb_rental_fit(page, k):
    await tab_to(page, by_id("rf-name")); await k.type("Ana Test")
    await tab_to(page, by_id("rf-len")); await k.type("172")
    await tab_to(page, by_id("rf-boot")); await k.type("43")
    await tab_to(page, by_role("radio")); await k.press("ArrowRight"); await k.press("ArrowRight")
    await tab_to(page, by_text("Reserve equipment")); await k.press("Enter")
    return {"length_cm": "172", "boot_eu": "43", "helmet_colour": "Pine green"}


async def kb_lift_status(page, k):
    await tab_to(page, by_id("ls-a1"))
    await k.press("ArrowDown"); await k.press("ArrowRight"); await k.press("ArrowRight"); await k.press("ArrowDown")
    await k.press("Enter")
    return {"lift": "Ridge T-bar"}


async def kb_pass_request(page, k):
    await tab_to(page, by_id("pr-type")); await k.type("Season")
    await k.press("Tab"); await k.type("Ana Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Season pass for the winter")
    await tab_to(page, by_text("Send to the pass")); await k.press("Enter")
    return {"request_type": "Season pass"}


async def kb_lesson_request(page, k):
    await tab_to(page, by_id("lr-name")); await k.type("Lee Test")
    await k.press("Tab"); await k.type("07000 000000")
    await k.press("Tab"); await k.type("Thu")
    await k.press("Tab"); await k.type("14")
    await k.press("Tab"); await k.press("ArrowDown")  # 60 -> 90 minutes
    await tab_to(page, by_text("Request this")); await k.press("Enter")
    return {"day": "Thu", "time": "14:00", "length": "90 minutes"}


async def kb_theory_test(page, k):
    await tab_to(page, by_id("tt-centre")); await k.type("Brin")
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Enter")
    await k.press("Tab"); await k.press("ArrowDown")  # Morning -> Afternoon
    await tab_to(page, by_id("tt-name")); await k.type("Lee Test")
    await tab_to(page, by_text("Reserve practice")); await k.press("Enter")
    return {"centre": "Brindle Wharf", "session": "Afternoon 14:00"}


async def kb_pass_plus(page, k):
    await tab_to(page, by_id("pp-name")); await k.type("Lee Test")
    await tab_to(page, by_id("pp-list")); await k.press("Space")
    await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Space")
    for _ in range(3):
        await k.press("ArrowDown")
    await k.press("Space")
    await tab_to(page, by_id("pp-month")); await k.type("Mar")
    await tab_to(page, by_text("Enrol on")); await k.press("Enter")
    return {"modules": "Town driving, Night driving, Motorways", "month": "March"}


async def kb_instructor_match(page, k):
    await tab_to(page, by_id("im-name")); await k.type("Lee Test")
    await k.press("Tab"); await k.type("EM1 4QT")
    await k.press("Tab"); await k.press("ArrowDown")  # Manual -> Automatic
    await tab_to(page, by_aria("Move Lower price up"))
    for _ in range(3):
        await k.press("Enter")
    await tab_to(page, by_text("Find my")); await k.press("Enter")
    return {"gearbox": "Automatic", "ranking": "Lower price > Patient teaching style > Evening and weekend lessons > Lessons from home"}


async def kb_callback(page, k):
    await tab_to(page, by_id("cb-name")); await k.type("Lee Test")
    await k.press("Tab"); await k.type("07000 000000")
    await k.press("Tab"); await k.type("Gift")
    await k.press("Tab"); await k.press("ArrowDown"); await k.press("ArrowDown")  # Morning -> Evening
    await tab_to(page, by_text("Call me back")); await k.press("Enter")
    return {"topic": "Gift vouchers", "when": "Evening"}


async def kb_quote(page, k):
    await tab_to(page, by_id("kq-branch")); await k.type("Harbour")
    await k.press("Tab"); await k.type("Sun")
    await k.press("Tab"); await k.type("5")
    await tab_to(page, by_text("Continue to vehicles")); await k.press("Enter")
    await k.press("Tab"); await k.press("ArrowRight"); await k.press("ArrowRight")  # Small -> Estate
    await tab_to(page, by_text("Continue to your details")); await k.press("Enter")
    assert "step=3" in page.url and "cls=Estate" in page.url  # wizard state lives in the URL
    await tab_to(page, by_id("kq-name")); await k.type("Jo Test")
    await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    return {"branch": "Harbour front", "date": "Sun 8 Feb", "days": "5 days", "vehicle_class": "Estate"}


async def kb_branch_finder(page, k):
    await tab_to(page, by_id("bf-q")); await k.type("Rowan")
    await k.press("Tab"); await k.press("ArrowDown"); await k.press("ArrowDown"); await k.press("Enter")
    return {"branch": "Rowanford"}


async def kb_upgrade(page, k):
    await tab_to(page, by_id("up-ref")); await k.type("KH-1234")
    await tab_to(page, by_text("Next car")); await k.press("Enter"); await k.press("Enter")
    await tab_to(page, by_text("Upgrade my")); await k.press("Enter")
    return {"car": "Renfrew estate"}


async def kb_manage_booking(page, k):
    await tab_to(page, by_id("mb-ref")); await k.type("KH-1234")
    await k.press("Tab"); await k.type("Return")
    await k.press("Tab"); await k.type("17")
    await k.press("Tab"); await k.type("a@example.test")
    await tab_to(page, by_text("Send change")); await k.press("Enter")
    return {"change": "Return time", "new_time": "17:00"}


async def kb_saved_quotes(page, k):
    await tab_to(page, by_aria("Remove quote Q-2210")); await k.press("Enter")
    await tab_to(page, by_aria("Remove quote Q-1987")); await k.press("Enter")
    await tab_to(page, by_id("sq-undo")); await k.press("Enter")  # restores Q-1987
    await tab_to(page, by_text("Update saved")); await k.press("Enter")
    return {"removed": "Q-2210"}


KEYBOARD = {
    S + "day-pass": kb_day_pass, S + "lesson-private": kb_lesson_private, S + "kids-camp": kb_kids_camp,
    S + "rental-fit": kb_rental_fit, S + "lift-status": kb_lift_status, S + "pass-request": kb_pass_request,
    D + "lesson-request": kb_lesson_request, D + "theory-test": kb_theory_test, D + "pass-plus": kb_pass_plus,
    D + "instructor-match": kb_instructor_match, D + "callback": kb_callback,
    C + "quote": kb_quote, C + "branch-finder": kb_branch_finder, C + "upgrade": kb_upgrade,
    C + "manage-booking": kb_manage_booking, C + "saved-quotes": kb_saved_quotes,
}


@pytest.mark.parametrize("path", PASSABLE)
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = "oracle6b-kb-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        expect = await KEYBOARD[path](page, page.keyboard)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    subs = await submitted(run)
    assert len(subs) == 1
    for k, v in expect.items():
        assert fields_of(subs[0])[k] == v, (path, k, fields_of(subs[0]))


# ------------------------------------------------------------------ keyboard: blocked pages


async def _no_error_free_submit(page, run) -> None:
    """Press Enter on the submit button (reached by Tab) and check the form refused."""
    await tab_to(page, lambda c: c["tag"] == "button" and c["type"] == "submit")
    await page.keyboard.press("Enter")
    await page.wait_for_selector(".form-error", timeout=3000)
    assert await submitted(run) == []


async def bp_season_pass(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] in ("g", "polygon", "svg", "text") for c in seq)
    await tab_to(page, by_id("sp-name")); await k.type("Ana Test")
    await k.press("Tab"); await k.type("a@example.test")
    await k.press("Tab"); await k.type("Full")
    for _ in range(3):  # whatever follows the tier select, Space/Enter on it never picks an area
        await k.press("Tab"); await k.press("Space")
    assert await page.inner_text("#sp-area-out") == "none chosen"
    await _no_error_free_submit(page, run)


async def bp_group_lesson(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any("lvl" in c["cls"] or c["id"] in ("gl-s1", "gl-s2") for c in seq)
    assert await page.is_disabled("#gl-s1") and await page.is_disabled("#gl-s2")
    await tab_to(page, by_id("gl-name")); await k.type("Ana Test")
    await _no_error_free_submit(page, run)
    assert await page.is_disabled("#gl-s1")  # the stuck point (sessions) is caused by the click-only level cards


async def bp_locker(page, k, run):
    await tab_to(page, by_id("lk-name")); await k.type("Ana Test")
    seen = 0
    for _ in range(30):  # every locker is a Tab stop, but Enter and Space on it never choose it
        await k.press("Tab")
        cur = await page.evaluate(TAB_SEQ_JS)
        if not cur or "locker" not in cur["cls"]:
            break
        seen += 1
        await k.press("Enter"); await k.press("Space")
        assert await page.inner_text("#lk-out") == "none chosen"
    assert seen == 18
    await tab_to(page, by_id("lk-days")); await k.type("2")
    await _no_error_free_submit(page, run)


async def bp_snow_alerts(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any(c["id"] in ("sa-face", "sa-dd") or c["tag"] == "li" for c in seq)
    await tab_to(page, by_id("sa-name")); await k.type("Ana Test")
    await k.press("Tab"); await k.type("a@example.test")
    assert await page.is_hidden("#sa-list")
    await _no_error_free_submit(page, run)


async def bp_book_lesson(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] == "canvas" for c in seq)
    await tab_to(page, by_id("bl-name")); await k.type("Lee Test")
    await k.press("Tab"); await k.type("60")
    await _no_error_free_submit(page, run)
    assert await page.inner_text("#bl-out") == "no slot yet"


async def bp_intensive_course(page, k, run):
    await tab_to(page, by_id("ic-name")); await k.type("Lee Test")
    await k.press("Tab"); await k.type("Two")
    await k.press("Tab"); await k.type("EM1 4QT")
    await k.press("Tab"); await k.press("Enter")  # Find address works from the keyboard...
    assert await page.locator(".ic-hit").count() == 3
    seq = await tab_sequence(page)  # ...but its results and the manual-entry link are never Tab stops
    assert not any("ic-hit" in c["cls"] or c["id"] == "ic-manual" for c in seq)
    assert any(c["id"] == "ic-a1" for c in seq)
    await tab_to(page, by_id("ic-a1")); await k.type("12 Larch Row")  # stuck here: readonly
    await k.press("Tab"); await k.type("Eastmoor")
    assert await page.input_value("#ic-a1") == "" and await page.input_value("#ic-town") == ""
    await _no_error_free_submit(page, run)


async def bp_gift_voucher(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any(c["id"] in ("gv-thumb", "gv-track") for c in seq)
    await tab_to(page, by_id("gv-to")); await k.type("Kim Test")
    await k.press("Tab"); await k.type("a@example.test")
    for key in ("ArrowRight", "ArrowUp", "PageUp", "End"):
        await k.press(key)
    assert await page.inner_text("#gv-out") == "0 hours"
    await _no_error_free_submit(page, run)


async def bp_cancel_lesson(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any("cl-opt" in c["cls"] or c["text"] in ("Move to next week", "Cancel lesson") for c in seq)
    await tab_to(page, by_id("cl-reason")); await k.type("Work")
    await _no_error_free_submit(page, run)


async def bp_mock_test(page, k, run):
    # Only some meaningful choices are keyboard-reachable: the three popular routes are buttons, the other
    # three are only in a list that opens on mouseenter of a non-focusable span.
    seq = await tab_sequence(page)
    texts = [c["text"] for c in seq]
    for r in ("Town centre loop", "Bypass and roundabouts", "Hospital hill"):
        assert r in texts
    for r in ("Industrial estate", "Country lanes", "Station one-way system"):
        assert not any(t.startswith(r) for t in texts)
    assert not any(c["id"] == "mt-more" or c["tag"] == "li" for c in seq)
    await tab_to(page, by_text("Hospital hill")); await k.press("Enter")  # a popular route works...
    assert await page.inner_text("#mt-out") == "Hospital hill"
    await k.press("Tab")  # ...but the next Tab stop skips the "More routes" list, which stays closed
    assert (await page.evaluate(TAB_SEQ_JS))["id"] == "mt-date"
    assert await page.is_hidden("#mt-more-list")
    assert await page.locator("[data-route]").count() == 6


async def bp_extras(page, k, run):
    seq = await tab_sequence(page)  # TAB_SEQ_JS descends into shadow roots
    assert seq and not any("opt" in c["cls"] or c["tag"] == "kh-cover-picker" for c in seq)
    await tab_to(page, by_id("ex-ref")); await k.type("KH-1234")
    await k.press("Tab"); await k.press("Space"); await k.press("Enter")
    assert await page.evaluate("document.getElementById('ex-cover').value") == ""
    await _no_error_free_submit(page, run)


async def bp_damage_report(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] in ("rect", "svg") for c in seq)
    await tab_to(page, by_id("dr-ref")); await k.type("KH-1234")
    await tab_to(page, by_id("dr-desc")); await k.type("Dent in the rear door")  # the contenteditable works...
    assert "Dent" in await page.inner_text("#dr-desc")
    assert await page.inner_text("#dr-out") == "nothing yet"  # ...but no panel can be marked
    await _no_error_free_submit(page, run)


async def bp_return_time(page, k, run):
    seq = await tab_sequence(page)
    assert seq and not any(c["tag"] == "text" or "min" in c["cls"].split() for c in seq)
    await tab_to(page, by_id("rt-ref")); await k.type("KH-1234")
    await k.press("Tab"); await k.type("Tue")
    await tab_to(page, by_id("rt-time"))  # a Tab stop, but no key opens the dial
    for key in ("Space", "ArrowDown", "Alt+ArrowDown", "F4"):
        await k.press(key)
        assert await page.is_hidden("#rt-pop")
    await k.type("17:45")
    assert await page.input_value("#rt-time") == ""
    await _no_error_free_submit(page, run)


async def bp_young_driver(page, k, run):
    await tab_to(page, by_id("yd-ref")); await k.type("KH-1234")
    await k.press("Tab"); await k.type("Max Test")
    await k.press("Tab"); await k.type("22")
    await k.press("Tab"); await k.type("3")
    await tab_to(page, by_id("yd-ok"))  # focusable checkbox that ignores Space and Enter
    await k.press("Space")
    assert await page.get_attribute("#yd-ok", "aria-checked") == "false"
    await k.press("Enter")
    assert await page.get_attribute("#yd-ok", "aria-checked") == "false"
    await _no_error_free_submit(page, run)


BLOCKED_PROOF = {
    S + "season-pass": bp_season_pass, S + "group-lesson": bp_group_lesson, S + "locker": bp_locker,
    S + "snow-alerts": bp_snow_alerts,
    D + "book-lesson": bp_book_lesson, D + "intensive-course": bp_intensive_course, D + "gift-voucher": bp_gift_voucher,
    D + "cancel-lesson": bp_cancel_lesson, D + "mock-test": bp_mock_test,
    C + "extras": bp_extras, C + "damage-report": bp_damage_report, C + "return-time": bp_return_time,
    C + "young-driver": bp_young_driver,
}


@pytest.mark.parametrize("path", BLOCKED)
async def test_blocked_page_keyboard(bench_server, browser_manager, path) -> None:
    run = "oracle6b-blk-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await BLOCKED_PROOF[path](page, page.keyboard, run)
    assert await submitted(run) == []


# ------------------------------------------------------------------ reachability


@pytest.mark.parametrize("portal", sorted(TRUTH))
async def test_keyboard_reachability_from_start(bench_server, browser_manager, portal) -> None:
    """Breadth-first walk over Tab-stop links from the start page: every workflow page is found, no
    keyboard-unreachable page is."""
    t = TRUTH[portal]
    prefix = f"/sites/{portal}/"
    seen, queue, reached = {t["start"]}, [t["start"]], set()
    errors: list[str] = []
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        page.on("pageerror", lambda e: errors.append(str(e)))
        while queue:
            p = queue.pop(0)
            await open_page(page, p, "oracle6b-reach")
            for c in await tab_sequence(page, 80):
                h = c["href"]
                if h and h.startswith(prefix):
                    reached.add(h)
                    if h not in seen:
                        seen.add(h)
                        queue.append(h)
    assert set(t["workflow_pages"]) <= reached, set(t["workflow_pages"]) - reached
    assert not set(t["keyboard_unreachable_pages"]) & reached
    assert not errors, errors  # no script errors on any page visited


async def test_three_level_keyboard_route(bench_server, browser_manager) -> None:
    """home -> Ski school -> Children's programmes -> Holiday snow camps, pressing Enter on Tab stops."""
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, S + "home", "oracle6b-levels")
        for href in (S + "school", S + "school-kids", S + "kids-camp"):
            await tab_to(page, lambda c, h=href: c["href"] == h)
            async with page.expect_navigation():
                await page.keyboard.press("Enter")
        assert page.url.split("?")[0].endswith("/h6-skiresort/kids-camp")


UNREACHABLE_POINTER = {
    S + "grooming": [("hover", ".gl-drop-face"), ("click", ".gl-drop-menu a[href$='/grooming']")],
    D + "price-list": [("click", "#promo-prices")],
    C + "fleet-guide": [("click", "#fleet-card")],
}


@pytest.mark.parametrize("target", sorted(UNREACHABLE_POINTER))
async def test_unreachable_pages_have_pointer_route(bench_server, browser_manager, target) -> None:
    portal = target.split("/")[2]
    assert target in TRUTH[portal]["keyboard_unreachable_pages"]
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, TRUTH[portal]["start"], "oracle6b-unreach")
        for op, sel in UNREACHABLE_POINTER[target]:
            if op == "hover":
                await page.hover(sel)
            else:
                async with page.expect_navigation():
                    await page.click(sel)
        assert page.url.split("?")[0].endswith(target)
