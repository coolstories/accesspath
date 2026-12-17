"""Recon 2: menus, consent banner visibility, VPN FAQ, careers listings filters."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.mozilla.org/en-US/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.mozilla.org/en-US/")
    out("consent banner:", visible_text(page, "#moz-consent-banner"))
    out("pencil banner:", page.evaluate("()=>{const b=document.querySelector('.m24-pencil-banner'); return b? b.innerText.slice(0,200):'none'}"))
    out("about panel:", page.evaluate("()=>document.querySelector('#m24-c-menu-panel-about').innerText.replace(/\\s+/g,' ').slice(0,600)"))
    out("about panel links:", page.evaluate("()=>[...document.querySelectorAll('#m24-c-menu-panel-about a')].map(a=>a.innerText.trim().slice(0,30)+'->'+a.getAttribute('href')).join(' | ')"))
    out("products panel links:", page.evaluate("()=>[...document.querySelectorAll('#m24-c-menu-panel-products a')].map(a=>a.innerText.trim().slice(0,30)+'->'+a.getAttribute('href').slice(0,60)).join(' | ')"))
    for url in ["https://www.mozilla.org/en-US/products/vpn/", "https://www.mozilla.org/en-US/careers/listings/"]:
        safe_goto(page, url)
        out(page.evaluate("()=>[...document.querySelectorAll('main details, main summary, main [aria-expanded], main select, main [role=tab], main input, main button')].slice(0,40).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,260)).join('\\n')"))
    dump_log()
    b.close()
