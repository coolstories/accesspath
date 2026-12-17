"""Recon 5: BMI consent step form method; search results page structure; A-Z letter M."""
import time
from playwright.sync_api import sync_playwright
from kb import *

SCOPE = ["https://www.nhs.uk/"]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/health-assessment-tools/calculate-your-body-mass-index/calculate-bmi-for-adults/confirm-consent")
    out(page.evaluate("()=>[...document.querySelectorAll('form')].map(f=>f.method+' '+f.action+' :: '+f.innerText.replace(/\\s+/g,' ').slice(0,300)).join('\\n')"))
    out(page.evaluate("()=>[...document.querySelectorAll('main input, main button, main a.nhsuk-button')].map(e=>e.outerHTML.replace(/\\s+/g,' ').slice(0,200)).join('\\n')"))
    safe_goto(page, "https://www.nhs.uk/search/results?q=asthma")
    out(page.url)
    out(page.evaluate("()=>[...document.querySelectorAll('main a')].slice(0,12).map(a=>a.innerText.trim().slice(0,40)+'->'+a.getAttribute('href')).join(' | ')"))
    safe_goto(page, "https://www.nhs.uk/conditions/")
    out(page.evaluate("()=>{const s=document.querySelector('#m'); return s? s.outerHTML.slice(0,200) + ' links: ' + [...(s.closest('.nhsuk-card, div, section')||s).querySelectorAll('a')].slice(0,8).map(a=>a.innerText.trim()+'->'+a.getAttribute('href')).join(' | '):'no #m'}"))
    out(page.evaluate("()=>{const a=[...document.querySelectorAll('main a')].find(x=>x.innerText.trim()=='Migraine'); return a? a.outerHTML:'no Migraine link'}"))
    dump_log()
    b.close()
