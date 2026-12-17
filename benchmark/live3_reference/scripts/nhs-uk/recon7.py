"""Recon 7: what is on the BMI height step."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    page.on("framenavigated", lambda f: out("   framenavigated", f.url[:150], "main" if f.parent_frame is None else "child"))
    safe_goto(page, "https://www.nhs.uk/health-assessment-tools/calculate-your-body-mass-index/calculate-bmi-for-adults/confirm-consent")
    page.click("#nhsuk-cookie-banner__link_accept")
    page.click("#nhsuk-bmit_consent_submit")
    time.sleep(10)
    out("url", page.url, "title", title(page))
    html = ev(page, "()=>document.documentElement.outerHTML")
    out("html len", len(html))
    out(html[:3000])
    page.screenshot(path="recon7.png")
    dump_log()
    b.close()
