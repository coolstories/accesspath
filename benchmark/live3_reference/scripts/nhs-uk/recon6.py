"""Recon 6: walk the BMI adult calculator steps (mouse/programmatic), printing each step's fields."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]
FIELDS = "()=>[...document.querySelectorAll('form input:not([type=hidden]), form select, form button, form label, form legend, #maincontent button')].map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,230)).join('\\n')"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/health-assessment-tools/calculate-your-body-mass-index/calculate-bmi-for-adults/confirm-consent")
    page.click("#nhsuk-cookie-banner__link_accept")
    for step in range(7):
        time.sleep(2)
        try: page.wait_for_load_state("load", timeout=20000)
        except Exception: pass
        time.sleep(1)
        out(f"\n--- STEP {step}: {page.url} | {title(page)}")
        out(ev(page, FIELDS))
        out("H1:", ev(page, "()=>(document.querySelector('h1')||{}).innerText"))
        # fill generically
        for sel, val in [("input[name*=height i][name*=cm i], input[id*=height i][id*=cm i]", "170"),
                         ("input[name*=weight i][name*=kg i], input[id*=weight i][id*=kg i]", "70"),
                         ("input[name*=age i], input[id*=age i]", "40")]:
            loc = page.locator(sel)
            if loc.count() and loc.first.is_visible():
                loc.first.fill(val); out("filled", sel, val)
        radios = page.locator("input[type=radio]")
        if radios.count():
            radios.first.check(); out("checked first radio")
        btn = page.locator("#maincontent button[type=submit], #maincontent button.nhsuk-button, form:not(#search) button").first
        if btn.count() == 0:
            break
        out("click", btn.inner_text())
        u = page.url
        btn.click()
        t0 = time.time()
        settle(page, u)
    out(page.evaluate("()=>document.body.innerText.slice(0,1000)"))
    dump_log()
    b.close()
