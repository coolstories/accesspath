"""Probe mechanics: /dataset redirect, sort select, organization facet, show-more button (requests logged)."""
from playwright.sync_api import sync_playwright
from common import Run


def reqlog(r):
    r.page.on("request", lambda q: print("   REQ", q.resource_type, q.method, q.url[:170]) if q.resource_type in ("document", "xhr", "fetch") and "catalog.data.gov" in q.url else None)


with sync_playwright() as pw:
    r = Run(pw, "probe-redirect")
    resp = r.page.goto("https://catalog.data.gov/dataset", wait_until="domcontentloaded")
    chain = []
    q = resp.request
    while q.redirected_from:
        q = q.redirected_from
        chain.append(q.url)
    r.p("final", r.page.url, "status", resp.status, "redirected from", chain)
    r.close()

with sync_playwright() as pw:
    r = Run(pw, "probe-sort")
    r.goto("https://catalog.data.gov/dataset")
    reqlog(r)
    r.p("sort select html:", r.page.evaluate("() => document.getElementById('sort-select').closest('div,form').outerHTML.replace(/\\s+/g,' ').slice(0,1200)"))
    r.page.select_option("#sort-select", index=3)  # probe only (mechanism), not the audited run
    r.page.wait_for_timeout(3000)
    r.p("url", r.page.url, "navs", r.blocked_navs)
    r.close()

with sync_playwright() as pw:
    r = Run(pw, "probe-org")
    r.goto("https://catalog.data.gov/dataset")
    reqlog(r)
    pg = r.page
    b = pg.locator("button.usa-accordion__button", has_text="Organization").first
    r.click_center(b)
    pg.wait_for_timeout(1000)
    r.p("org section:", pg.evaluate("() => document.querySelector('[data-filter-section*=organization]').outerHTML.replace(/\\s+/g,' ').slice(0,2500)"))
    item = pg.locator("button", has_text="National Aeronautics and Space Administration").first
    r.click_center(item)
    pg.wait_for_timeout(3000)
    r.p("url", pg.url, "navs", r.blocked_navs)
    r.close()

with sync_playwright() as pw:
    r = Run(pw, "probe-more")
    r.goto("https://catalog.data.gov/dataset")
    reqlog(r)
    pg = r.page
    r.p("count before", pg.evaluate("() => document.querySelectorAll('a[href^=\"/dataset/\"].usa-link, h3 a[href^=\"/dataset/\"]').length"))
    r.p("show more html", pg.locator("button", has_text="Show more results").evaluate("e => e.outerHTML"))
    r.click_center(pg.locator("button", has_text="Show more results"))
    pg.wait_for_timeout(3000)
    r.p("url", pg.url, "navs", r.blocked_navs, "count after", pg.evaluate("() => document.querySelectorAll('h3 a[href^=\"/dataset/\"]').length"))
    r.close()
