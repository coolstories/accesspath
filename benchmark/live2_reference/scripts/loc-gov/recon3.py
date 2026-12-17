"""Recon 3: Global Menu contents, search results page structure (pagination), carousel state, gallery."""
import json
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr

log = make_logger("recon3.log")
with sync_playwright() as pw:
    s = Session(pw, log)
    p = s.page
    s.goto("https://www.loc.gov/")
    time.sleep(2)
    p.keyboard.press("Escape"); time.sleep(0.5)
    p.click("#header-dropdown-toggle"); time.sleep(1)
    menu = p.evaluate("""() => { const b = document.getElementById('header-dropdown-toggle');
       const t = document.getElementById(b.getAttribute('aria-controls')) || b.nextElementSibling;
       return {controls: b.getAttribute('aria-controls'), expanded: b.getAttribute('aria-expanded'), html: t ? t.outerHTML.slice(0,3000) : null}; }""")
    log(json.dumps(menu, indent=1))
    p.screenshot(path="recon3_menu.png")
    car = p.evaluate("""() => { const c = document.getElementById('rotating-featured-banner');
       return {html: c.outerHTML.slice(0, 2500), counter: (c.querySelector('[class*=count], [class*=pagination]')||{}).outerHTML}; }""")
    log(json.dumps(car, indent=1))
    gal = p.evaluate("""() => { const b = document.querySelector('.masonry-gallery-show-more-button');
       const g = b.closest('section') || b.parentElement.parentElement;
       return {n_links: g.querySelectorAll('a').length, n_vis: [...g.querySelectorAll('a')].filter(a=>a.getBoundingClientRect().height>0).length, html: g.outerHTML.slice(0,1500)}; }""")
    log(json.dumps(gal, indent=1))
    s.goto("https://www.loc.gov/search/?in=&q=abraham+lincoln")
    time.sleep(2)
    log(f"search title {p.title()} url {p.url}")
    res = p.evaluate("""() => ({
       h1: (document.querySelector('h1')||{}).innerText,
       count: [...document.querySelectorAll('[class*=result], [class*=count]')].slice(0,5).map(e=>e.className+': '+e.innerText.slice(0,100)),
       pag: [...document.querySelectorAll('[class*=pagination] a, [class*=pagination] button, a.next, [rel=next]')].map(e => e.tagName+' '+e.className+' '+(e.getAttribute('aria-label')||'')+' '+e.innerText.trim()+' '+e.getAttribute('href')).slice(0,20),
       first: [...document.querySelectorAll('ul.results li, .item-description-title, .item-description a, [class*=item-title] a')].slice(0,3).map(e=>e.innerText.trim().slice(0,100))
    })""")
    log(json.dumps(res, indent=1))
    p.screenshot(path="recon3_search.png")
    log(f"aborted {s.aborted} nav_aborted {s.nav_aborted}")
    s.close()
