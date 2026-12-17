"""Recon 4: BMI adult calculator structure."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/health-assessment-tools/calculate-your-body-mass-index/calculate-bmi-for-adults/")
    time.sleep(4)
    out(page.evaluate("()=>[...document.querySelectorAll('iframe')].map(f=>f.src).join('\\n')"))
    out(page.evaluate("()=>[...document.querySelectorAll('main form')].map(f=>f.method+' '+f.action).join('\\n')"))
    out(page.evaluate("()=>[...document.querySelectorAll('main button, main input, main select, main [role], main label')].slice(0,60).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,220)).join('\\n')"))
    out(page.evaluate("()=>document.querySelector('main').innerText.slice(0,1200)"))
    dump_log()
    b.close()
