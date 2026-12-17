"""Tasks show-more-results (htmx 'Show more results' button, the list's paging) and open-dataset (open the first
result's dataset page, which is inside /dataset). Mouse and keyboard-only runs, with pauses (site returns 429)."""
import sys
import time
from playwright.sync_api import sync_playwright
from common import Run

START = "https://catalog.data.gov/dataset"
PAUSE = int(sys.argv[1]) if len(sys.argv) > 1 else 30
COUNT_JS = "() => { const s = new Set(Array.from(document.querySelectorAll('main h3 a[href^=\"/dataset/\"], main a[href^=\"/dataset/\"]')).filter(a => /^#?\\d+$/.test((a.closest('[class*=card], li, article, div')||a).innerText.match(/#\\d+/)?.[0]?.slice(1) || '') || true).map(a => a.getAttribute('href'))); const nums = (document.querySelector('main')||document.body).innerText.match(/#\\d+\\n/g) || []; return {distinctDatasetLinks: s.size, lastRank: nums.length ? nums[nums.length-1].trim() : ''}; }"


def more_mouse(pw):
    r = Run(pw, "more-mouse")
    r.goto(START)
    pg = r.page
    r.p("before:", pg.evaluate(COUNT_JS))
    xy = r.click_center(pg.locator("button", has_text="Show more results"))
    pg.wait_for_timeout(3500)
    r.p("clicked Show more results at", xy, "after:", pg.evaluate(COUNT_JS), "url", pg.url, "navs", r.blocked_navs)
    r.close()


def more_keyboard(pw):
    r = Run(pw, "more-keyboard")
    r.goto(START)
    pg = r.page
    r.p("initial active:", r.active(), "before:", pg.evaluate(COUNT_JS))
    n = r.tab_until(lambda a: "Show more results" in a, 300, wait=40)
    r.p(f"Tab x{n} -> {r.active()}")
    a = r.key("Enter", 3500)
    r.p("Enter -> active", a, "after:", pg.evaluate(COUNT_JS), "url", pg.url, "navs", r.blocked_navs)
    r.log.clear()
    for i in range(3):
        r.key("Tab", 150)
    r.p("next 3 Tabs:", [a for _, a in r.log])
    r.close()


def open_mouse(pw):
    r = Run(pw, "open-mouse")
    r.goto(START)
    pg = r.page
    link = pg.locator("a[href^='/dataset/']").first
    title = link.inner_text().strip()
    xy = r.click_center(link)
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(2500)
    r.p(f"clicked first result '{title}' at", xy, "url", pg.url, "h1:", pg.locator("h1").first.inner_text().strip()[:90] if pg.locator("h1").count() else "", "navs", r.blocked_navs)
    r.close()


def open_keyboard(pw):
    r = Run(pw, "open-keyboard")
    r.goto(START)
    pg = r.page
    r.p("initial active:", r.active())
    n = r.tab_until(lambda a: "href=/dataset/" in a, 30)
    r.p(f"Tab x{n} -> {r.active()} path {[a for _, a in r.log]}")
    a = r.key("Enter", 3000)
    pg.wait_for_timeout(1000)
    r.p("Enter -> url", pg.url, "h1:", pg.locator("h1").first.inner_text().strip()[:90] if pg.locator("h1").count() else "", "navs", r.blocked_navs)
    r.close()


with sync_playwright() as pw:
    which = sys.argv[2] if len(sys.argv) > 2 else "all"
    for name, fn in [("more_mouse", more_mouse), ("more_keyboard", more_keyboard), ("open_mouse", open_mouse), ("open_keyboard", open_keyboard)]:
        if which not in ("all", name):
            continue
        time.sleep(PAUSE)
        fn(pw)
