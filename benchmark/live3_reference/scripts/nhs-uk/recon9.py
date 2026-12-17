"""Recon 9: /health-a-to-z/conditions/ links; search result link structure."""
from playwright.sync_api import sync_playwright
from kb import *
SCOPE = ["https://www.nhs.uk/"]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = make_context(b, SCOPE)
    page = ctx.new_page()
    safe_goto(page, "https://www.nhs.uk/health-a-to-z/conditions/")
    out(ev(page, "()=>[...document.querySelectorAll('#maincontent a, main a')].slice(0,40).map(a=>a.innerText.trim().slice(0,40)+'->'+a.getAttribute('href')).join(' | ')"))
    safe_goto(page, "https://www.nhs.uk/search/results?q=asthma")
    out(ev(page, "()=>{const a=document.querySelector('a[href*=\"/search/click\"]'); if(!a) return 'none'; let p=a, chain=[]; while(p){chain.push(p.tagName+(p.id?'#'+p.id:'')); p=p.parentElement;} return a.outerHTML.slice(0,200)+' :: '+chain.join('<')}"))
    b.close()
