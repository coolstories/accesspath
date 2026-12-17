"""Recon 3: BMI calculator, details expanders on a medicine page, autocomplete."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/health-assessment-tools/calculate-your-body-mass-index/")
    time.sleep(4)
    out(page.evaluate("()=>[...document.querySelectorAll('iframe')].map(f=>f.src).join('\\n')"))
    out(page.evaluate("()=>[...document.querySelectorAll('button, input, select, [role=button], [role=radio], a[href]')].filter(e=>e.closest('main')||1).slice(0,60).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,180)).join('\\n')"))
    out(page.evaluate("()=>document.body.innerText.slice(0,1500)"))
    safe_goto(page, "https://www.nhs.uk/medicines/paracetamol-for-adults/common-questions-about-paracetamol-for-adults/")
    out(page.evaluate("()=>[...document.querySelectorAll('details, [aria-expanded], [role=tab]')].slice(0,20).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,220)).join('\\n')"))
    safe_goto(page, "https://www.nhs.uk/")
    page.click("#nhsuk-cookie-banner__link_accept")
    page.fill("#search-field", "")
    page.type("#search-field", "asthma", delay=80)
    time.sleep(2)
    out(page.evaluate("()=>document.querySelector('#search-field__listbox').outerHTML.replace(/\\s+/g,' ').slice(0,1500)"))
    dump_log()
    b.close()
