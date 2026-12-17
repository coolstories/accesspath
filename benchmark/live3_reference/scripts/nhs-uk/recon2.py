"""Recon 2: A-Z, condition page expanders, BMI calculator, find a GP form."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/health-a-to-z/")
    out(page.evaluate("()=>[...document.querySelectorAll('main a')].slice(0,40).map(a=>a.innerText.trim().slice(0,30)+'->'+a.getAttribute('href')).join(' | ')"))
    safe_goto(page, "https://www.nhs.uk/conditions/")
    out(page.evaluate("()=>{const n=document.querySelector('.nhsuk-az-nav, nav[aria-label*=\"A to Z\"], #nhsuk-nav-a-z'); return n? n.outerHTML.replace(/\\s+/g,' ').slice(0,800):'no az nav'}"))
    out(page.evaluate("()=>[...document.querySelectorAll('main button, main details, main [aria-expanded], main select')].map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,200)).join('\\n')"))
    safe_goto(page, "https://www.nhs.uk/conditions/migraine/")
    out(page.evaluate("()=>[...document.querySelectorAll('main button, main details summary, main [aria-expanded], main [role=tab]')].map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,250)).join('\\n')"))
    out(page.evaluate("()=>[...document.querySelectorAll('main a')].slice(0,25).map(a=>a.innerText.trim().slice(0,30)+'->'+a.getAttribute('href')).join(' | ')"))
    safe_goto(page, "https://www.nhs.uk/live-well/healthy-weight/bmi-calculator/")
    out(page.evaluate("()=>[...document.querySelectorAll('iframe')].map(f=>f.src).join('\\n')"))
    out(page.evaluate("()=>[...document.querySelectorAll('main button, main input, main select, main [role]')].slice(0,30).map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,200)).join('\\n')"))
    safe_goto(page, "https://www.nhs.uk/service-search/find-a-GP")
    out(page.evaluate("()=>[...document.querySelectorAll('form')].map(f=>f.method+' '+f.action+' :: '+f.outerHTML.replace(/\\s+/g,' ').slice(0,600)).join('\\n')"))
    dump_log()
    b.close()
