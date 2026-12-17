"""Probe: where the Settings (gear) button leads, to decide whether a units task is in scope."""
from playwright.sync_api import sync_playwright
from common import Run
with sync_playwright() as pw:
    r = Run(pw, "settings-probe")
    r.goto("https://www.metoffice.gov.uk/")
    pg = r.page
    pg.on("framenavigated", lambda f: print("framenavigated", f.url) if f == pg.main_frame else None)
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    r.click_center(pg.locator("#large-screen-settings-button"))
    pg.wait_for_timeout(2500)
    r.p("url", pg.url)
    r.close()
