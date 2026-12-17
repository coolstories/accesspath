"""Probe: which element sits in the visible second nav row and the gear/search icons."""
from playwright.sync_api import sync_playwright
from common import Run
with sync_playwright() as pw:
    r = Run(pw, "probe")
    r.goto("https://www.metoffice.gov.uk/")
    r.click_center(r.page.locator("#ccc-reject-settings"))
    r.page.wait_for_timeout(800)
    for xy in [(174,225),(536,225),(1205,225),(1256,225)]:
        print(xy, r.page.evaluate("([x,y]) => { let e = document.elementFromPoint(x,y); const path=[]; let n=e; for(let i=0;i<6&&n;i++){path.push(n.tagName+(n.id?'#'+n.id:'')+'.'+n.className.toString().slice(0,40)); n=n.parentElement;} return path.join(' < ') + ' || ' + (e.closest('a,button')||{outerHTML:''}).outerHTML.slice(0,300); }", list(xy)))
    print(r.page.evaluate("() => { const e = document.querySelector('.lower-container, #lower-container'); return e.getBoundingClientRect().toJSON(); }"))
    print(r.page.evaluate("() => { const n=document.querySelectorAll('nav'); return Array.from(n).map(x=>[x.className, x.getAttribute('aria-label'), JSON.stringify(x.getBoundingClientRect().toJSON())]); }"))
    r.close()
