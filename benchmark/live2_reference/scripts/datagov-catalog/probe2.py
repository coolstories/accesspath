"""Probe: Organization Type / Data Access / Keywords facet markup; org autocomplete suggestions by mouse."""
from playwright.sync_api import sync_playwright
from common import Run

with sync_playwright() as pw:
    r = Run(pw, "probe2")
    r.goto("https://catalog.data.gov/dataset")
    pg = r.page
    for sec in ["organization-type", "access", "keyword", "publisher", "spatial"]:
        print(sec, pg.evaluate("(s) => { const e = document.querySelector('[data-filter-section*=\"'+s+'\"]'); return e ? e.outerHTML.replace(/\\s+/g,' ').replace(/data-contextual-counts=\"[^\"]*\"/,'').slice(0,1800) : 'none'; }", sec))
        print()
    r.click_center(pg.locator("button.usa-accordion__button", has_text="Organization").first)
    pg.wait_for_timeout(600)
    r.click_center(pg.locator("#organization-input"))
    pg.keyboard.type("Environmental Protection", delay=80)
    pg.wait_for_timeout(2000)
    print("suggestions:", pg.evaluate("() => document.getElementById('organization-suggestions').outerHTML.replace(/\\s+/g,' ').slice(0,2000)"))
    print("input aria-expanded", pg.locator("#organization-input").get_attribute("aria-expanded"))
    r.close()
