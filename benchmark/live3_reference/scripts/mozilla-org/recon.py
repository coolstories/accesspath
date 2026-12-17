"""Recon: mozilla.org/en-US home tab order and structure."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.mozilla.org/en-US/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.mozilla.org/en-US/")
    out("--- cookie / consent ---")
    out(page.evaluate("()=>[...document.querySelectorAll('[id*=cookie i],[class*=cookie i],[id*=consent i],[class*=consent i]')].slice(0,5).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,500)).join('\\n')"))
    out("--- tab order (first 70) ---")
    for i in range(70):
        page.keyboard.press("Tab"); time.sleep(0.05)
        out(f"{i+1}: {active(page)}")
    out("--- nav ---")
    out(page.evaluate("()=>{const n=document.querySelector('nav, .m24-navigation, .c-navigation'); return n? n.outerHTML.replace(/\\s+/g,' ').slice(0,5000):'none'}"))
    out("--- interactive (buttons/selects/aria) ---")
    out(page.evaluate("()=>[...document.querySelectorAll('button, select, details, [aria-expanded], [role=tab]')].map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,220)).join('\\n')"))
    dump_log()
    b.close()
