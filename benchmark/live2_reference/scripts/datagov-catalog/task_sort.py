"""Task sort-results: change 'Sort by' to 'Last Published Date' (native <select id=sort-select>, applied on change)."""
import sys
import time
from playwright.sync_api import sync_playwright
from common import Run

START = "https://catalog.data.gov/dataset"
PAUSE = int(sys.argv[1]) if len(sys.argv) > 1 else 20  # seconds between runs (the site rate-limits: HTTP 429)


def mouse_run(pw):
    r = Run(pw, "sort-mouse")
    r.goto(START)
    pg = r.page
    sel = pg.locator("#sort-select")
    xy = r.click_center(sel)
    pg.wait_for_timeout(800)
    r.p("clicked select at", xy, "active", r.active())
    # The native popup cannot be clicked by page.mouse in headless Chromium; a mouse user picks the option in the
    # open popup. Choose it the way the popup does (one selection, one change event):
    sel.select_option("last_harvested_date")
    pg.wait_for_timeout(2500)
    r.p("picked 'Last Published Date' -> url", pg.url)
    r.close()
    return r.blocked_navs


def kb_arrow(pw):
    """Keyboard user focuses the closed select and presses ArrowDown (the most common way to change a select)."""
    r = Run(pw, "sort-kb-arrow")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: "sort-select" in a, 20)
    r.p(f"Tab x{n} -> {r.active()} path {[a for _, a in r.log]}")
    a = r.key("ArrowDown", 2500)
    r.p("ArrowDown on closed select -> url", pg.url, "navs", r.blocked_navs)
    r.close()
    return r.blocked_navs


def kb_open_popup(pw, opener):
    """Keyboard user opens the select's list first (Alt+ArrowDown or Space), arrows to the option, presses Enter."""
    r = Run(pw, f"sort-kb-{opener}")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: "sort-select" in a, 20)
    a = r.key(opener, 800)
    r.p(f"Tab x{n}, {opener} -> url", pg.url, "navs", r.blocked_navs, "value", pg.locator('#sort-select').input_value() if not r.blocked_navs else '-')
    if not r.blocked_navs:
        for i in range(3):
            r.key("ArrowDown", 300)
            if r.blocked_navs:
                r.p(f"navigation fired on ArrowDown {i + 1}")
                break
        if not r.blocked_navs:
            r.p("after 3 ArrowDown value", pg.locator('#sort-select').input_value())
            r.key("Enter", 2500)
    r.p("result navs", r.blocked_navs)
    r.close()
    return r.blocked_navs


def kb_typeahead(pw):
    """Type-ahead: focus the closed select and type 'L' (first letter of 'Last Published Date')."""
    r = Run(pw, "sort-kb-typeahead")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: "sort-select" in a, 20)
    a = r.key("l", 2500)
    r.p(f"Tab x{n}, typed 'l' -> navs", r.blocked_navs)
    r.close()
    return r.blocked_navs


with sync_playwright() as pw:
    which = sys.argv[2] if len(sys.argv) > 2 else "all"
    steps = {
        "mouse": lambda: mouse_run(pw),
        "arrow": lambda: kb_arrow(pw),
        "altdown": lambda: kb_open_popup(pw, "Alt+ArrowDown"),
        "space": lambda: kb_open_popup(pw, "Space"),
        "typeahead": lambda: kb_typeahead(pw),
    }
    for name, fn in steps.items():
        if which not in ("all", name):
            continue
        time.sleep(PAUSE)
        fn()
