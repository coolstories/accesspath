"""Explore: nav row structure, settings panel, search button, rest of home page; /search?query=Exeter."""
from playwright.sync_api import sync_playwright
from common import Run

with sync_playwright() as pw:
    r = Run(pw, "explore3")
    r.goto("https://www.metoffice.gov.uk/")
    r.click_center(r.page.locator("#ccc-reject-settings"))
    r.page.wait_for_timeout(800)
    r.page.screenshot(path="explore3_full.png", full_page=True)
    print(r.page.evaluate("""() => { const h = document.querySelector('header') || document.body; return h.outerHTML.replace(/\\s+/g,' ').slice(0, 9000); }"""))
    r.close()
