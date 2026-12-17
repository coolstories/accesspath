"""Recon: nhs.uk home tab order and structure."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/")
    out("--- cookie banner? ---")
    out(page.evaluate("()=>{const c=document.querySelector('#nhsuk-cookie-banner, [id*=cookie], [class*=cookie]'); return c? c.outerHTML.slice(0,1500):'none'}"))
    out("--- tab order (first 70) ---")
    for i in range(70):
        page.keyboard.press("Tab"); time.sleep(0.05)
        out(f"{i+1}: {active(page)}")
    out("--- header nav ---")
    out(page.evaluate("()=>{const h=document.querySelector('header'); return h? h.outerHTML.replace(/\\s+/g,' ').slice(0,4000):'none'}"))
    out("--- buttons / expanders on home ---")
    out(page.evaluate("()=>[...document.querySelectorAll('button, details, [aria-expanded], select')].map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,200)).join('\\n')"))
    dump_log()
    b.close()
