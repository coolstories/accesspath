"""Recon: tab order and structure of the python.org home page."""
import sys, time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.python.org/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.python.org/")
    out("--- tab order (first 80) ---")
    for i in range(80):
        page.keyboard.press("Tab")
        time.sleep(0.05)
        out(f"{i+1}: {active(page)}")
    out("--- nav structure ---")
    out(page.evaluate("""()=>{
      const n=document.querySelector('#mainnav'); if(!n) return 'no #mainnav';
      return [...n.querySelectorAll(':scope > ul > li')].map(li=>{
        const a=li.querySelector('a'); const sub=li.querySelector('ul');
        return (a?a.outerHTML.slice(0,160):'') + ' | sub links: ' + (sub?sub.querySelectorAll('a').length:0) + ' | class=' + li.className;
      }).join('\\n');
    }"""))
    out("--- search form ---")
    out(page.evaluate("()=>{const f=document.querySelector('form.search-the-site, #search, form[action*=search]'); return f?f.outerHTML.slice(0,900):'none'}"))
    out("--- tabbed widgets on home ---")
    out(page.evaluate("()=>[...document.querySelectorAll('[role=tab], .tab, .js-tabs, .menu-tabs')].slice(0,10).map(e=>e.outerHTML.slice(0,200)).join('\\n')"))
    out("--- stylesheet rules that open subnav ---")
    out(page.evaluate("""()=>{const r=[];for(const s of document.styleSheets){try{for(const x of s.cssRules){const t=x.cssText; if(/subnav/.test(t)&&/(hover|focus)/.test(t)) r.push(t.slice(0,220));}}catch(e){}} return r.slice(0,30).join('\\n')}"""))
    dump_log()
    b.close()
