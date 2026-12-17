"""Explore: dismiss cookie banner by mouse, type Exeter into place search, inspect suggestions and outcome."""
from playwright.sync_api import sync_playwright
from common import Run

with sync_playwright() as pw:
    r = Run(pw, "explore2")
    r.goto("https://www.metoffice.gov.uk/")
    r.page.on("request", lambda q: print("REQ", q.method, q.url[:160]) if ("search" in q.url or "location" in q.url.lower()) and q.resource_type in ("xhr", "fetch", "document") else None)
    xy = r.click_center(r.page.locator("#ccc-reject-settings"))
    r.page.wait_for_timeout(1000)
    r.p("clicked reject at", xy, "banner visible:", r.page.locator("#ccc-module").is_visible() if r.page.locator("#ccc-module").count() else None)
    inp = r.page.locator("#location-search-input")
    r.click_center(inp)
    r.page.keyboard.type("Exeter", delay=120)
    r.page.wait_for_timeout(2500)
    r.p("active", r.active())
    html = r.page.evaluate("() => { const f = document.getElementById('location-search-form'); return f.parentElement.outerHTML.slice(0, 5000); }")
    print(html)
    r.page.screenshot(path="explore2_suggest.png")
    r.close()
