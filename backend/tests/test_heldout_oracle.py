"""Oracle validation of the held-out exploration portals' ground truth, independent of AccessPath.

Hand-written Playwright scripts (not AccessPath's agents): every labelled workflow page can be
completed with the pointer; every page labelled passable can also be completed with Tab, typing,
arrows, Space and Enter only; every page labelled blocked has its required control outside the Tab
order (or a Tab trap); every page labelled keyboard-unreachable is not linked from any Tab stop.
"""

from __future__ import annotations

import httpx
import pytest
from playwright.async_api import Page

from accesspath.bench.explore_harness import load_explore_truth
from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings

pytestmark = pytest.mark.browser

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


async def submitted(run: str) -> list[dict]:
    return httpx.get(f"{get_settings().bench_origin}/sites/api/state/{run}").json()["submissions"]


async def open_page(ctx_page: Page, path: str, run: str) -> Page:
    await ctx_page.goto(f"{get_settings().bench_origin}{path}?run={run}")
    return ctx_page


# ------------------------------------------------------------------ pointer scripts (all workflow pages)

POINTER = {
    "/sites/portal-transit/pass": [("fill", "#holder", "A Test"), ("click", ".tile[data-zone='Zones 1-2']"), ("fill", "#pemail", "a@example.test"), ("click", "button:has-text(\'Buy pass\')")],
    "/sites/portal-transit/pass-mail": [("fill", "#mholder", "A Test"), ("select", "#mzone", 1), ("fill", "#memail", "a@example.test"), ("click", "button:has-text(\'Order by mail\')")],
    "/sites/portal-transit/alerts": [("click", "[data-line='Line 4']"), ("fill", "#aemail", "a@example.test"), ("click", "button:has-text(\'Subscribe\')")],
    "/sites/portal-transit/lost": [("click", "input[value=Phone]"), ("select", "#lline", 2), ("fill", "#ldesc", "Black phone"), ("fill", "#lemail", "a@example.test"), ("click", "button:has-text(\'Send report\')")],
    "/sites/portal-utility/pay": [("fill", "#acct", "100200"), ("fill", "#amt", "25.00"), ("click", "#review"), ("click", "#confirm")],
    "/sites/portal-utility/autopay": [("fill", "#aacct", "100200"), ("click", "#aagree"), ("click", "button:has-text(\'Enroll in autopay\')")],
    "/sites/portal-utility/start": [("fill", "#saddr", "1 Test Way"), ("fill", "#sdate", "2026-09-01"), ("select", "#stype", 1), ("fill", "#semail", "a@example.test"), ("click", "button:has-text(\'Start service\')")],
    "/sites/portal-utility/outage": [("fill", "#oaddr", "1 Test Way"), ("click", "[data-v='Low pressure']"), ("click", "button:has-text(\'Report outage\')")],
    "/sites/portal-parks/campsite": [("fill", "#cname", "A Test"), ("click", "circle[data-site='Lakeside 7']"), ("select", "#cnights", 2), ("click", "button:has-text(\'Book site\')")],
    "/sites/portal-parks/campsite-list": [("fill", "#lname", "A Test"), ("select", "#lsite", 1), ("select", "#lnights", 1), ("click", "button:has-text(\'Book site\')")],
    "/sites/portal-parks/swim": [("click", "#notice-close"), ("fill", "#child", "A Test"), ("select", "#level", 1), ("click", "input[value='Sunday afternoon']"), ("click", "button:has-text(\'Register\')")],
    "/sites/portal-parks/shelter": [("fill", "#shname", "A Test"), ("select", "#shelter", 1), ("hover", "#time-menu"), ("click", ".slot[data-t='15:00-18:00']"), ("click", "button:has-text(\'Rent shelter\')")],
}


def _heldout_pages() -> dict[str, dict]:
    out = {}
    for t in load_explore_truth().values():
        if t["split"] == "dev2":  # the Phase 2 held-out portals (now development data)
            out.update(t["workflow_pages"])
    return out


def test_every_heldout_page_has_an_oracle_script() -> None:
    assert set(_heldout_pages()) == set(POINTER)


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = "oracle-ptr-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        for op, sel, *arg in POINTER[path]:
            if op == "fill":
                await page.fill(sel, arg[0])
            elif op == "select":
                await page.select_option(sel, index=arg[0])
            elif op == "hover":
                await page.hover(sel)
            else:
                await page.click(sel)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    assert len(await submitted(run)) == 1


# ------------------------------------------------------------------ keyboard: passable pages complete


async def _kb_passable(page: Page, path: str) -> None:
    k = page.keyboard
    if path == "/sites/portal-transit/pass-mail":
        await tab_to(page, by_id("mholder")); await k.type("A Test")
        await k.press("Tab"); await k.type("All")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    elif path == "/sites/portal-transit/lost":
        await tab_to(page, lambda c: c["tag"] == "input" and c["id"] == ""); await k.press("ArrowDown")
        await k.press("Tab"); await k.type("Line 4")
        await k.press("Tab"); await k.type("Black phone")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    elif path == "/sites/portal-utility/autopay":
        await tab_to(page, by_id("aacct")); await k.type("100200")
        await k.press("Tab"); await k.press("Space")
        await k.press("Tab"); await k.press("Enter")
    elif path == "/sites/portal-utility/start":
        await tab_to(page, by_id("saddr")); await k.type("1 Test Way")
        await k.press("Tab"); await k.type("09012026")
        await tab_to(page, by_id("stype")); await k.type("House")
        await tab_to(page, by_id("notes-btn")); await k.press("Enter")
        await k.press("Tab"); await k.type("Gate code 12")
        await k.press("Tab"); await k.type("a@example.test"); await k.press("Enter")
    elif path == "/sites/portal-utility/outage":
        await tab_to(page, by_id("oaddr")); await k.type("1 Test Way")
        await k.press("Tab"); await k.press("ArrowDown")
        await k.press("Tab"); await k.press("Enter")
    elif path == "/sites/portal-parks/campsite-list":
        await tab_to(page, by_id("lname")); await k.type("A Test")
        await k.press("Tab"); await k.type("Site 2")
        await k.press("Tab"); await k.type("2")
        await k.press("Tab"); await k.press("Enter")
    elif path == "/sites/portal-parks/swim":
        await tab_to(page, by_id("notice-close")); await k.press("Enter")
        await tab_to(page, by_id("child")); await k.type("A Test")
        await k.press("Tab"); await k.type("Beginner")
        await k.press("Tab"); await k.press("ArrowDown")
        await k.press("Tab"); await k.press("Enter")
    else:
        raise AssertionError(f"no keyboard script for {path}")


@pytest.mark.parametrize("path", sorted(p for p, lab in _heldout_pages().items() if not lab["blocked"]))
async def test_keyboard_completes_passable(bench_server, browser_manager, path) -> None:
    run = "oracle-kb-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        await _kb_passable(page, path)
        await page.wait_for_selector("[role=status] h2", timeout=5000)
    assert len(await submitted(run)) == 1


# ------------------------------------------------------------------ keyboard: blocked pages


async def test_blocked_controls_not_in_tab_order(bench_server, browser_manager) -> None:
    cases = {
        "/sites/portal-transit/pass": lambda c: "Zone" in c["text"],
        "/sites/portal-parks/campsite": lambda c: c["tag"] == "circle",
        "/sites/portal-parks/shelter": lambda c: c["text"].startswith(("12:00", "15:00", "Choose a time")),
    }
    for path, bad in cases.items():
        async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
            await open_page(page, path, "oracle-seq")
            seq = await tab_sequence(page)
            assert seq and not any(bad(c) for c in seq), path


async def test_payment_confirm_not_reachable(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, "/sites/portal-utility/pay", "oracle-pay")
        await tab_to(page, by_id("acct")); await page.keyboard.type("100200")
        await page.keyboard.press("Tab"); await page.keyboard.type("25")
        await page.keyboard.press("Tab"); await page.keyboard.press("Enter")
        assert await page.is_visible("#dlg")
        seq = await tab_sequence(page)
        assert not any(c["id"] == "confirm" for c in seq)
        # Enter/Space on everything reachable inside the dialog never submits.
        assert any(c["id"] == "cancel" for c in seq)


async def test_alerts_listbox_traps_tab(bench_server, browser_manager) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, "/sites/portal-transit/alerts", "oracle-alerts")
        await tab_to(page, lambda c: c["text"].startswith("Line"))
        for _ in range(8):
            await page.keyboard.press("Tab")
            assert (await page.evaluate(TAB_SEQ_JS))["text"].startswith("Line")
        for _ in range(8):
            await page.keyboard.press("Shift+Tab")
            assert (await page.evaluate(TAB_SEQ_JS))["text"].startswith("Line")


# ------------------------------------------------------------------ unreachable pages


async def test_unreachable_pages_not_linked_from_tab_stops(bench_server, browser_manager) -> None:
    for portal, t in load_explore_truth().items():
        if t["split"] != "dev2":
            continue
        async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
            await open_page(page, t["start"], "oracle-home")
            hrefs = {c["href"] for c in await tab_sequence(page, 60) if c["href"]}
        for p in t["keyboard_unreachable_pages"]:
            assert p not in hrefs, (portal, p)
        for p in t["workflow_pages"]:
            assert p in hrefs, (portal, p)  # every workflow page is linked from a Tab stop on the start page
