"""Recon 3: VPN page expanders, menu keyboard behaviour, language select behaviour."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.mozilla.org/en-US/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.mozilla.org/en-US/products/vpn/")
    out(page.evaluate("()=>[...document.querySelectorAll('details, summary, [aria-expanded], [role=tab], .mzp-c-details, [class*=faq i]')].slice(0,30).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,260)).join('\\n')"))
    safe_goto(page, "https://www.mozilla.org/en-US/")
    page.focus("a[aria-controls=m24-c-menu-panel-products]")
    out("focus:", active(page), visible_text(page, "#m24-c-menu-panel-products"))
    for k in ["ArrowDown", "Space"]:
        page.keyboard.press(k); time.sleep(0.5)
        out(k, active(page), visible_text(page, "#m24-c-menu-panel-products"), page.url)
    out("lang select onchange code?", page.evaluate("()=>{const s=document.querySelector('#page-language-select'); return s.outerHTML.slice(0,200)+' form='+(s.form? s.form.outerHTML.replace(/\\s+/g,' ').slice(0,300):'none')}"))
    dump_log()
    b.close()
