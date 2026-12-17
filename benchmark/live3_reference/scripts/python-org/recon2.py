"""Recon 2: slideshow, socialize menu, downloads/about subpages."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.python.org/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.python.org/")
    out("html class:", page.evaluate("document.documentElement.className"))
    out("--- slideshow ---")
    out(page.evaluate("""()=>{const s=document.querySelector('.flex-slideshow, .slideshow, #dive-into-python');
      if(!s) return 'none'; const nav=s.querySelector('.flex-control-nav');
      return 'slides='+s.querySelectorAll('.slides > li').length+'\\nNAV: '+(nav?nav.outerHTML.slice(0,800):'none')+'\\nDIRNAV: '+((s.querySelector('.flex-direction-nav')||{}).outerHTML||'none').slice(0,400)}"""))
    out(page.evaluate("()=>[...document.querySelectorAll('.slides > li')].map((li,i)=>i+': '+li.className+' | '+(li.querySelector('h1')||{}).innerText+' | aria-hidden='+li.getAttribute('aria-hidden')+' vis='+getComputedStyle(li).display+'/'+getComputedStyle(li).opacity).join('\\n')"))
    time.sleep(8)
    out("after 8s:")
    out(page.evaluate("()=>[...document.querySelectorAll('.slides > li')].map((li,i)=>i+': '+li.className+' op='+getComputedStyle(li).opacity).join('\\n')"))
    out("--- socialize ---")
    out(page.evaluate("()=>{const a=[...document.querySelectorAll('a')].find(x=>x.innerText.trim()=='Socialize'); return a? a.closest('li').outerHTML.slice(0,1200):'none'}"))
    out("--- other hidden header menus ---")
    out(page.evaluate("()=>[...document.querySelectorAll('.winkwink-nudgenudge, .adjust-font-size, .account-signin')].map(e=>e.outerHTML.slice(0,300)).join('\\n---\\n')"))
    out("--- downloads subnav html ---")
    out(page.evaluate("()=>document.querySelector('#mainnav .element-2').outerHTML.slice(0,2500)"))
    out("--- footer sitemap ---")
    out(page.evaluate("()=>{const f=document.querySelector('.main-footer, footer'); return f? [...f.querySelectorAll('a')].map(a=>a.innerText.trim()+'->'+a.getAttribute('href')).join(' | ').slice(0,3000):'none'}"))
    for url in ["https://www.python.org/downloads/", "https://www.python.org/about/"]:
        safe_goto(page, url)
        out(page.evaluate("()=>[...document.querySelectorAll('main a, #content a')].slice(0,60).map(a=>a.innerText.trim().slice(0,40)+'->'+a.getAttribute('href')).join(' | ')"))
    dump_log()
    b.close()
