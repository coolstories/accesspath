"""Task site-search: open the header site search, search 'climate change', then go to page 2 of the results."""
from playwright.sync_api import sync_playwright
from common import Run

START = "https://www.metoffice.gov.uk/"
SUMMARY_JS = "() => { const t = (document.querySelector('main')||document.body).innerText; const m = t.match(/Search results \\(\\d+\\)\\s+Page \\d+ of \\d+/); return m ? m[0].replace(/\\s+/g,' ') : t.slice(0,120); }"
PAGER_JS = """() => Array.from(document.querySelectorAll('a,button')).filter(e => /page=|next|Next|^\\d+$/.test((e.getAttribute('href')||'') + ' ' + e.innerText.trim()) && e.getBoundingClientRect().height>0).map(e=>[e.tagName, e.innerText.trim().slice(0,20), e.getAttribute('aria-label'), (e.getAttribute('href')||'').slice(0,90)]).slice(-15)"""


def mouse_run(pw):
    r = Run(pw, "mouse")
    r.goto(START)
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    xy = r.click_center(pg.locator("#search-button"))
    pg.wait_for_timeout(1000)
    r.p("clicked search icon at", xy, "input visible:", pg.locator("#site-search-input-large-screen").is_visible(), "active:", r.active())
    if "site-search-input-large-screen" not in r.active():
        r.click_center(pg.locator("#site-search-input-large-screen"))
    pg.keyboard.type("climate change", delay=60)
    # the submit button inside the field (tabindex -1): click it with the mouse
    sub = pg.locator(".lower-menu-container-large form.search-form button[type=submit]")
    r.p("submit button visible:", sub.is_visible())
    if sub.is_visible():
        xy = r.click_center(sub)
        r.p("clicked submit at", xy)
    else:
        pg.keyboard.press("Enter")
        r.p("submit not visible; pressed Enter")
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(3000)
    r.p("url", pg.url, "summary:", pg.evaluate(SUMMARY_JS))
    r.p("pager links:", pg.evaluate(PAGER_JS))
    nxt = pg.locator("a", has_text="Next").first
    if nxt.count() == 0:
        nxt = pg.locator("a[href*='page=2']").first
    xy = r.click_center(nxt)
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(3000)
    r.p("clicked next at", xy, "url", pg.url, "summary:", pg.evaluate(SUMMARY_JS))
    r.p("first result:", pg.evaluate("() => { const h = document.querySelector('main h3, main h2 + * a, .search-result a'); return h ? h.innerText.trim().slice(0,80) : ''; }"))
    r.close()


def keyboard_run(pw):
    r = Run(pw, "keyboard")
    r.goto(START)
    pg = r.page
    n = r.tab_until(lambda a: "ccc-reject-settings" in a, 60)
    r.key("Enter", 1000)
    r.p(f"banner: Tab x{n} -> Reject All, Enter")
    r.log.clear()
    n = r.tab_until(lambda a: "search-button" in a, 40)
    r.p(f"Tab x{n} -> {r.active()} (accessible name of icon button: aria-label on inner span 'Expand search')")
    a = r.key("Enter", 1000)
    r.p("Enter ->", a, "input visible:", pg.locator("#site-search-input-large-screen").is_visible())
    if "site-search-input" not in a:
        a = r.key("Tab", 300)
        r.p("Tab ->", a)
    pg.keyboard.type("climate change", delay=60)
    a = r.key("Enter", 4000)
    pg.wait_for_timeout(1000)
    r.p("typed, Enter ->", pg.url, "summary:", pg.evaluate(SUMMARY_JS), "active:", r.active())
    r.log.clear()
    n = r.tab_until(lambda a: ("Next" in a) or ("page=2" in a), 250, wait=60)
    r.p(f"Tab x{n} -> {r.active()}")
    if n:
        a = r.key("Enter", 4000)
        pg.wait_for_timeout(1000)
        r.p("Enter ->", pg.url, "summary:", pg.evaluate(SUMMARY_JS))
    else:
        r.p("last 15 tab stops:", [a for _, a in r.log[-15:]])
    r.close()


with sync_playwright() as pw:
    mouse_run(pw)
    keyboard_run(pw)
