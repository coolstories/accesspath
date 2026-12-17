"""Task read-long-range: expand 'Tuesday 15 Dec - Thursday 24 Dec' in the UK long range weather forecast."""
from playwright.sync_api import sync_playwright
from common import Run

START = "https://www.metoffice.gov.uk/"
STATE_JS = """() => { const b = document.querySelector('#uk-long-range-forecast .accordion-header button');
  const p = b.closest('.accordion').querySelector('.accordion-panel');
  return {label: b.innerText.trim(), expanded: b.getAttribute('aria-expanded'), panelHeight: Math.round(p.getBoundingClientRect().height), ariaHidden: p.getAttribute('aria-hidden'), text: p.innerText.trim().slice(0,90)}; }"""


def mouse_run(pw):
    r = Run(pw, "mouse")
    r.goto(START)
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    r.p("before:", pg.evaluate(STATE_JS))
    btn = pg.locator("#uk-long-range-forecast .accordion-header button").first
    xy = r.click_center(btn)
    pg.wait_for_timeout(1000)
    r.p("clicked at", xy, "after:", pg.evaluate(STATE_JS))
    r.close()


def keyboard_run(pw):
    r = Run(pw, "keyboard")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: "ccc-reject-settings" in a, 60)
    r.key("Enter", 1000)
    r.p(f"banner: Tab x{n} -> Reject All, Enter")
    r.log.clear()
    n = r.tab_until(lambda a: "longRangeForecast_2026-12-15" in a or "Tuesday 15 Dec" in a, 150, wait=80)
    r.p(f"Tab x{n} -> {r.active()}")
    r.p("path:", [a for _, a in r.log])
    r.p("before:", pg.evaluate(STATE_JS))
    a = r.key("Enter", 1000)
    r.p("Enter ->", a, pg.evaluate(STATE_JS))
    a = r.key("Space", 1000)
    r.p("Space ->", a, pg.evaluate(STATE_JS))
    a = r.key("Space", 1000)
    r.p("Space again ->", a, pg.evaluate(STATE_JS))
    r.close()


with sync_playwright() as pw:
    mouse_run(pw)
    keyboard_run(pw)
