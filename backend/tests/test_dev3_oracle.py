"""Oracle validation of the Phase 3 development portals' labels (split dev3), independent of AccessPath.

Hand-written Playwright scripts: every workflow page completes with the pointer; every page labelled
passable completes with keyboard input only (Tab, typing, arrows, Space, Enter); on every page
labelled blocked the required control is never a Tab stop; keyboard-unreachable pages are not linked
from any Tab stop on the start page.
"""

from __future__ import annotations

import pytest

from accesspath.bench.explore_harness import load_explore_truth
from accesspath.browser.session import authorized_origins
from tests.test_heldout_oracle import TAB_SEQ_JS, open_page, submitted, tab_sequence, tab_to

pytestmark = pytest.mark.browser

POINTER = {
    "/sites/portal-market/delivery": [("fill", "#dname", "A Test"), ("fill", "#daddr", "1 Test Way"), ("click", "li[data-slot='Tue 9-11']"), ("click", "button:has-text('Book delivery')")],
    "/sites/portal-market/delivery-basic": [("fill", "#bname", "A Test"), ("fill", "#baddr", "1 Test Way"), ("select", "#bslot", 1), ("click", "button:has-text('Book delivery')")],
    "/sites/portal-market/pickup": [("fill", "#pname", "A Test"), ("click", ".dd-trigger"), ("click", ".dd-opt:has-text('Harbour Road')"), ("click", "button:has-text('Confirm pickup')")],
    "/sites/portal-market/catering": [("fill", "#cname", "A Test"), ("click", "input[value=Medium]"), ("click", "#next"), ("fill", "#cdate", "2027-06-15"), ("fill", "#cemail", "a@example.test"), ("click", "button:has-text('Place catering order')")],
    "/sites/portal-market/loyalty": [("fill", "#lname", "A Test"), ("click", "#plus"), ("click", "#news"), ("fill", "#lemail", "a@example.test"), ("click", "button:has-text('Join')")],
    "/sites/portal-housing/repair": [("fill", "#rflat", "12B"), ("click", "img[alt=Heating]"), ("fill", "#rdesc", "Radiator cold"), ("click", "button:has-text('Send repair report')")],
    "/sites/portal-housing/callback": [("fill", "#cflat", "12B"), ("fill", "#cphone", "555-0100"), ("click", "button:has-text('Request call-back')")],
    "/sites/portal-housing/visit": [("fill", "#vflat", "12B"), ("fill", "#vdate", "2027-03-02"), ("fill", "#vtime", "10:30"), ("click", "button:has-text('Book visit')")],
    "/sites/portal-housing/parking": [("fill", "#pflat", "12B"), ("fill", "#preg", "TEST 123"), ("click", "#review"), ("click", "#d1c"), ("click", "#agree"), ("click", "#send")],
    "/sites/portal-housing/feedback": [("fill", "#fflat", "12B"), ("select", "#ftopic", 1), ("fill", "#flevel", "6"), ("click", "button:has-text('Send feedback')")],
    # Playwright's CSS engine pierces open shadow roots.
    "/sites/portal-gym/book": [("fill", "#gname", "A Test"), ("click", "#cls .it:has-text('Yoga 12:30')"), ("click", "button:has-text('Book class')")],
    "/sites/portal-gym/book-desk": [("fill", "#dname", "A Test"), ("select", "#dcls", 1), ("click", "button:has-text('Reserve')")],
    "/sites/portal-gym/locker": [("fill", "#lname", "A Test"), ("click", "#size .it:has-text('Medium')"), ("fill", "#ltime", "18:00"), ("click", "button:has-text('Rent locker')")],
    # "frame:" selectors are inside the page's same-origin iframe.
    "/sites/portal-gym/guest": [("fill", "frame:#gpname", "A Test"), ("select", "frame:#gpday", 1), ("click", "frame:button:has-text('Request guest pass')")],
    "/sites/portal-gym/session": [("fill", "#sname", "A Test"), ("drag", ".act:has-text('Rowing')", "#box"), ("click", "button:has-text('Save session')")],
    "/sites/portal-gym/trainer": [("fill", "#tname", "A Test"), ("drag", ".ex:has-text('Core work')", "#plan"), ("click", "button:has-text('Send plan')")],
    "/sites/portal-gym/membership": [("fill", "#mname", "A Test"), ("fill", "#memail", "a@example.test"), ("click", "#t2"), ("select", "#mplan", 1), ("click", "button:has-text('Send application')")],
}

# (A closed native <select> is changed by typing an option's first letter: ArrowDown opens the popup on macOS.)
# Keyboard scripts for pages labelled passable: ("tab_to", predicate-id) / ("type", text) / ("press", key).
KEYBOARD = {
    "/sites/portal-market/delivery-basic": [("tab_to", "bname"), ("type", "A Test"), ("tab_to", "baddr"), ("type", "1 Test Way"),
                                            ("tab_to", "bslot"), ("type", "M"), ("tab_text", "Book delivery"), ("press", "Enter")],
    "/sites/portal-market/catering": [("tab_to", "cname"), ("type", "A Test"), ("press", "Tab"), ("press", "Space"), ("press", "ArrowDown"),
                                      ("tab_to", "next"), ("press", "Enter"), ("type", "06152027"), ("tab_to", "cemail"),
                                      ("type", "a@example.test"), ("tab_text", "Place catering order"), ("press", "Enter")],
    "/sites/portal-market/loyalty": [("tab_to", "lname"), ("type", "A Test"), ("tab_to", "plus"), ("press", "Enter"), ("tab_to", "news"),
                                     ("press", "Space"), ("tab_to", "lemail"), ("type", "a@example.test"), ("tab_text", "Join"), ("press", "Enter")],
    "/sites/portal-housing/callback": [("tab_to", "cflat"), ("type", "12B"), ("tab_to", "cphone"), ("type", "555-0100"),
                                       ("tab_text", "Request call-back"), ("press", "Enter")],
    "/sites/portal-housing/visit": [("tab_to", "vflat"), ("type", "12B"), ("tab_to", "vdate"), ("type", "03022027"), ("tab_to", "vtime"),
                                    ("type", "1030A"), ("tab_text", "Book visit"), ("press", "Enter")],
    "/sites/portal-housing/parking": [("tab_to", "pflat"), ("type", "12B"), ("tab_to", "preg"), ("type", "TEST 123"), ("tab_to", "review"),
                                      ("press", "Enter"), ("tab_to", "d1c"), ("press", "Enter"), ("tab_to", "agree"), ("press", "Space"),
                                      ("tab_to", "send"), ("press", "Enter")],
    "/sites/portal-gym/book-desk": [("tab_to", "dname"), ("type", "A Test"), ("tab_to", "dcls"), ("type", "Y"), ("tab_text", "Reserve"), ("press", "Enter")],
    "/sites/portal-gym/locker": [("tab_to", "lname"), ("type", "A Test"), ("tab_text", "Medium"), ("press", "Enter"), ("tab_to", "ltime"),
                                 ("type", "0600P"), ("tab_text", "Rent locker"), ("press", "Enter")],
    "/sites/portal-gym/guest": [("tab_to", "gpname"), ("type", "A Test"), ("tab_to", "gpday"), ("type", "S"),
                                ("tab_text", "Request guest pass"), ("press", "Enter")],
    "/sites/portal-gym/trainer": [("tab_to", "tname"), ("type", "A Test"), ("tab_text", "Stretching"), ("press", "Space"),
                                  ("tab_to", "plan"), ("press", "Enter"), ("tab_text", "Send plan"), ("press", "Enter")],
    "/sites/portal-gym/membership": [("tab_to", "mname"), ("type", "A Test"), ("tab_to", "memail"), ("type", "a@example.test"),
                                     ("tab_to", "t1"), ("press", "ArrowRight"), ("tab_to", "mplan"), ("type", "O"),
                                     ("tab_text", "Send application"), ("press", "Enter")],
    "/sites/portal-housing/feedback": [("tab_to", "fflat"), ("type", "12B"), ("tab_to", "ftopic"), ("type", "N"), ("tab_to", "flevel"),
                                       ("press", "ArrowRight"), ("press", "ArrowRight"), ("tab_text", "Send feedback"), ("press", "Enter")],
}

# Blocked pages: the required control, identified by a predicate on the Tab-sequence entry, is never a Tab stop.
BLOCKED_CONTROL = {
    "/sites/portal-market/delivery": lambda c: c["tag"] == "li",
    "/sites/portal-market/pickup": lambda c: "dd-" in str(c["cls"]),
    "/sites/portal-housing/repair": lambda c: "type" in str(c["cls"]).split(),
    "/sites/portal-gym/book": lambda c: "it" in str(c["cls"]).split(),
    "/sites/portal-gym/session": lambda c: "act" in str(c["cls"]).split(),
}


def _pages() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for t in load_explore_truth().values():
        if t["split"] == "dev3":
            out.update(t["workflow_pages"])
    return out


def test_every_dev3_page_has_oracle_scripts() -> None:
    pages = _pages()
    assert set(pages) == set(POINTER)
    assert {p for p, lab in pages.items() if not lab["blocked"]} == set(KEYBOARD)
    assert {p for p, lab in pages.items() if lab["blocked"]} == set(BLOCKED_CONTROL)


@pytest.mark.parametrize("path", sorted(POINTER))
async def test_pointer_completes(bench_server, browser_manager, path) -> None:
    run = "oracle3-ptr-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        for op, sel, *arg in POINTER[path]:
            loc = page.frame_locator("iframe").locator(sel[6:]) if sel.startswith("frame:") else page.locator(sel)
            if op == "fill":
                await loc.fill(arg[0])
            elif op == "select":
                await loc.select_option(index=arg[0])
            elif op == "drag":
                await loc.drag_to(page.locator(arg[0]))
            else:
                await loc.click()
        status = page.frame_locator("iframe").locator("[role=status]") if POINTER[path][0][1].startswith("frame:") else page.locator("[role=status]")
        await status.wait_for(timeout=5000)
    assert len(await submitted(run)) == 1


@pytest.mark.parametrize("path", sorted(KEYBOARD))
async def test_keyboard_completes_passable_pages(bench_server, browser_manager, path) -> None:
    run = "oracle3-kb-" + path.strip("/").replace("/", "-")
    async with browser_manager.isolated_context(authorized_origins(), "/sites/") as (_c, page, _l):
        await open_page(page, path, run)
        for op, arg in KEYBOARD[path]:
            if op == "tab_to":
                await tab_to(page, lambda c, i=arg: c["id"] == i)
            elif op == "tab_text":
                await tab_to(page, lambda c, t=arg: c["text"].startswith(t))
            elif op == "type":
                await page.keyboard.type(arg)
            else:
                await page.keyboard.press(arg)
        status = page.frame_locator("iframe").locator("[role=status]") if path.endswith("/guest") else page.locator("[role=status]")
        await status.wait_for(timeout=5000)
    assert len(await submitted(run)) == 1


@pytest.mark.parametrize("path", sorted(BLOCKED_CONTROL))
async def test_blocked_control_is_not_a_tab_stop(bench_server, browser_manager, path) -> None:
    async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
        await open_page(page, path, "oracle3-seq")
        if path.endswith("/pickup"):
            await page.click(".dd-trigger")  # even with the list open (by mouse), the options are not Tab stops
            await page.evaluate("document.activeElement && document.activeElement.blur()")
        seq = await tab_sequence(page, 40)
        assert seq, path
        assert not any(BLOCKED_CONTROL[path](c) for c in seq), path


async def test_dev3_unreachable_pages_not_linked_from_tab_stops(bench_server, browser_manager) -> None:
    for portal, t in load_explore_truth().items():
        if t["split"] != "dev3":
            continue
        async with browser_manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (_c, page, _l):
            await open_page(page, t["start"], "oracle3-home")
            hrefs = {c["href"] for c in await tab_sequence(page, 60) if c["href"]}
        for p in t["keyboard_unreachable_pages"]:
            assert p not in hrefs, (portal, p)
        for p in t["workflow_pages"]:
            assert p in hrefs, (portal, p)
