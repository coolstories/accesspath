"""Task find-forecast: look up the forecast for Exeter via the 'Search for a place' box and its suggestion list.

Mouse run and keyboard-only run. Also records the Search-button (submit) route to /search?query=Exeter.
"""
from playwright.sync_api import sync_playwright
from common import Run

START = "https://www.metoffice.gov.uk/"


def suggestions(pg):
    return pg.evaluate("() => Array.from(document.querySelectorAll('#suggested-results li')).filter(l=>l.getBoundingClientRect().height>0).map(l=>l.innerText.trim())")


def mouse_run(pw):
    r = Run(pw, "mouse")
    r.goto(START)
    pg = r.page
    xy = r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    r.p("cookie banner: clicked Reject All at", xy, "banner still visible:", pg.locator("#ccc-module").is_visible() if pg.locator("#ccc-module").count() else False)
    xy = r.click_center(pg.locator("#location-search-input"))
    r.p("clicked place box at", xy, "active:", r.active())
    pg.keyboard.type("Exeter", delay=120)
    pg.wait_for_timeout(2500)
    r.p("suggestions:", suggestions(pg))
    r.p("live region:", pg.locator("#aria-live-notification").inner_text())
    item = pg.locator("#suggested-results li a", has_text="Exeter (Devon)")
    xy = r.click_center(item)
    pg.wait_for_timeout(2000)
    r.p("clicked 'Exeter (Devon)' at", xy, "url now", pg.url)
    r.close()


def keyboard_run(pw):
    r = Run(pw, "keyboard")
    r.goto(START)
    pg = r.page
    r.p("initial active:", r.active())
    n = r.tab_until(lambda a: "ccc-reject-settings" in a, 60)
    r.p(f"Tab x{n} -> Reject All; path:", [a for _, a in r.log[:n]])
    a = r.key("Enter", 1000)
    r.p("Enter on Reject All -> active:", a, "banner visible:", pg.locator("#ccc-module").is_visible() if pg.locator("#ccc-module").count() else False)
    r.log.clear()
    n = r.tab_until(lambda a: "location-search-input" in a, 80)
    r.p(f"Tab x{n} -> place box; path:", [a for _, a in r.log])
    pg.keyboard.type("Exeter", delay=120)
    pg.wait_for_timeout(2500)
    r.p("typed Exeter; suggestions:", suggestions(pg), "active:", r.active())
    seq = []
    for i in range(1, 4):
        a = r.key("ArrowDown", 400)
        hl = pg.evaluate("() => Array.from(document.querySelectorAll('#suggested-results li')).map(l=>[l.innerText.trim(), l.className, l.getAttribute('aria-selected')]).filter(x=>x[1]||x[2])")
        seq.append((f"ArrowDown {i}", a, hl))
        if "Exeter (Devon)" in a:
            break
    for s in seq:
        r.p(*s)
    a = r.active()
    if "Exeter (Devon)" not in a:
        r.p("ArrowDown did not reach Exeter (Devon); trying Tab from input")
    a = r.key("Enter", 2000)
    r.p("Enter -> active", a, "url", pg.url)
    r.close()


def keyboard_submit_run(pw):
    """Keyboard alternative: type Exeter and press Enter in the box without choosing a suggestion."""
    r = Run(pw, "keyboard-submit")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: "ccc-reject-settings" in a, 60)
    r.key("Enter", 1000)
    r.log.clear()
    n = r.tab_until(lambda a: "location-search-input" in a, 80)
    pg.keyboard.type("Exeter", delay=120)
    pg.wait_for_timeout(2500)
    a = r.key("Enter", 5000)
    r.p(f"Tab x{n} to box, typed Exeter, Enter -> url", pg.url, "active", a)
    r.p("page text:", pg.evaluate("() => (document.querySelector('main')||document.body).innerText.slice(0,400)"))
    # keyboard reach of a place link on the results page
    r.log.clear()
    n = r.tab_until(lambda a: "Exeter (Devon)" in a, 80)
    r.p(f"Tab x{n} -> {r.active()}")
    if n:
        a = r.key("Enter", 2000)
        r.p("Enter ->", a)
    r.close()


with sync_playwright() as pw:
    mouse_run(pw)
    keyboard_run(pw)
    keyboard_submit_run(pw)
