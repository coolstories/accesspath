"""Probe: lower menu markup; hover and click behaviour of 'Maps & charts'; settings and search buttons."""
from playwright.sync_api import sync_playwright
from common import Run
with sync_playwright() as pw:
    r = Run(pw, "probe2")
    r.goto("https://www.metoffice.gov.uk/")
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    print(pg.evaluate("() => document.querySelector('.lower-menu-container-large').outerHTML.replace(/\\s+/g,' ').slice(0,6000)"))
    pg.mouse.move(536, 225); pg.wait_for_timeout(1200)
    print("after hover: panels visible:", pg.evaluate("() => Array.from(document.querySelectorAll('[id^=menu-panel]')).map(p=>[p.id, p.getBoundingClientRect().height, getComputedStyle(p).display])"))
    pg.screenshot(path="probe2_hover.png")
    pg.mouse.click(536, 225); pg.wait_for_timeout(1500)
    print("after click url", pg.url, "navs", r.blocked_navs)
    print("panels:", pg.evaluate("() => Array.from(document.querySelectorAll('[id^=menu-panel]')).map(p=>[p.id, p.getBoundingClientRect().height, getComputedStyle(p).display])"))
    pg.screenshot(path="probe2_click.png")
    r.close()
