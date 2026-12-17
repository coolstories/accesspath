"""Probe: list filter sections; Data Access and Organization Type markup."""
from playwright.sync_api import sync_playwright
from common import Run
with sync_playwright() as pw:
    r = Run(pw, "probe3")
    r.goto("https://catalog.data.gov/dataset")
    pg = r.page
    print(pg.evaluate("() => Array.from(document.querySelectorAll('[data-filter-section]')).map(e=>e.getAttribute('data-filter-section'))"))
    for s in ["filter-data-access", "filter-org-type", "filter-organization-type", "filter-access"]:
        pass
    print(pg.evaluate("""() => Array.from(document.querySelectorAll('[data-filter-section]')).filter(e=>/has-download|filter-organization$/i.test(e.getAttribute('data-filter-section'))).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,1600))"""))
    r.close()
