"""Recon 3: focus on tier-1 nav shows subnav?, success stories, events, search results."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.python.org/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.python.org/")
    page.focus("#mainnav li.tier-1.element-2 > a")
    time.sleep(0.5)
    out("downloads subnav after focus:", visible_text(page, "#mainnav li.tier-1.element-2 > .subnav"))
    page.keyboard.press("ArrowDown"); time.sleep(0.3)
    out("after ArrowDown:", active(page), visible_text(page, "#mainnav li.tier-1.element-2 > .subnav"))
    page.hover("#mainnav li.tier-1.element-2 > a"); time.sleep(0.5)
    out("after hover:", visible_text(page, "#mainnav li.tier-1.element-2 > .subnav"))
    out(page.evaluate("()=>document.querySelector('#mainnav li.tier-1.element-2 > .subnav').outerHTML.slice(0,1500)"))
    out("supernav:", page.evaluate("()=>{const s=document.querySelector('.download-for-current-os, .supernav, #mainnav li.tier-1.element-2 > .subnav'); return s?s.innerText.slice(0,300):'none'}"))
    for url in ["https://www.python.org/success-stories/", "https://www.python.org/events/"]:
        safe_goto(page, url)
        out(page.evaluate("()=>[...document.querySelectorAll('select, [role=tab], [aria-expanded], button')].map(e=>e.outerHTML.slice(0,300)).join('\\n')"))
        out(page.evaluate("()=>[...document.querySelectorAll('#content a')].slice(0,40).map(a=>a.innerText.trim().slice(0,40)+'->'+a.getAttribute('href')).join(' | ')"))
    safe_goto(page, "https://www.python.org/search/?q=decorators&submit=")
    out(page.evaluate("()=>document.querySelector('#content').innerText.slice(0,800)"))
    out(page.evaluate("()=>[...document.querySelectorAll('#content a')].slice(0,15).map(a=>a.innerText.trim().slice(0,50)+'->'+a.getAttribute('href')).join(' | ')"))
    dump_log()
    b.close()
