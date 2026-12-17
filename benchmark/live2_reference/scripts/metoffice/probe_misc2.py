"""Probe: settings markup (save button?), search expand, /search?query=Exeter page content."""
from playwright.sync_api import sync_playwright
from common import Run
with sync_playwright() as pw:
    r = Run(pw, "misc3")
    r.goto("https://www.metoffice.gov.uk/")
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    r.click_center(pg.locator("#large-screen-settings-button"))
    pg.wait_for_timeout(1000)
    print(pg.evaluate("() => { const e = document.getElementById('temp-f').closest('section,form,div[id],dialog'); return e.outerHTML.replace(/\\s+/g,' ').slice(0,5000); }"))
    r.click_center(pg.locator("label[for=temp-f]") if pg.locator("label[for=temp-f]").count() else pg.locator("#temp-f"))
    pg.wait_for_timeout(1000)
    print("temp-f checked", pg.locator("#temp-f").is_checked(), "url", pg.url, "navs", r.blocked_navs, "writes", r.blocked_writes)
    print("cookies", [c["name"] for c in r.ctx.cookies()], "ls", pg.evaluate("() => JSON.stringify(localStorage).slice(0,500)"))
    r.close()
with sync_playwright() as pw:
    r = Run(pw, "misc4")
    r.goto("https://www.metoffice.gov.uk/")
    pg = r.page
    r.click_center(pg.locator("#ccc-reject-settings"))
    pg.wait_for_timeout(800)
    r.click_center(pg.locator("#search-button"))
    pg.wait_for_timeout(1000)
    print("active after search click", r.active(), "input visible", pg.locator("#site-search-input-large-screen").is_visible())
    pg.keyboard.type("climate change", delay=60)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(5000)
    print("url", pg.url, "navs", r.blocked_navs)
    print(pg.evaluate("() => (document.querySelector('main')||document.body).innerText.slice(0,1500)"))
    pg.goto("https://www.metoffice.gov.uk/search?query=Exeter", wait_until="domcontentloaded"); pg.wait_for_timeout(4000)
    print("EXETER PAGE", pg.url)
    print(pg.evaluate("() => (document.querySelector('main')||document.body).innerText.slice(0,2000)"))
    pg.screenshot(path="probe_search_exeter.png")
    r.close()
