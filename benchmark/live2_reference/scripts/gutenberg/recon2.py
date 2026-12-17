"""Recon 2: About dropdown markup/CSS behaviour; search results page structure and paging links."""
import json
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr

log = make_logger("recon2.log")
with sync_playwright() as pw:
    s = Session(pw, log)
    p = s.page
    s.goto("https://www.gutenberg.org/")
    time.sleep(1)
    dd = p.evaluate("""() => { const d = document.querySelector('.dropdown');
       const c = d.querySelector('.dropdown-content');
       const rules = [];
       for (const sh of document.styleSheets) { try { for (const r of sh.cssRules) { if (r.cssText && r.cssText.includes('dropdown')) rules.push(r.cssText.slice(0,200)); } } catch(e) {} }
       return {html: d.outerHTML.slice(0,1500), contentDisplay: getComputedStyle(c).display, contentVis: getComputedStyle(c).visibility,
               contentBox: JSON.stringify(c.getBoundingClientRect()), rules: rules.slice(0,25)}; }""")
    log(json.dumps(dd, indent=1))
    s.goto("https://www.gutenberg.org/ebooks/search/?query=Pride+and+Prejudice")
    time.sleep(1)
    log(f"search title {p.title()!r} url {p.url}")
    res = p.evaluate("""() => ({
       h1: (document.querySelector('h1')||{}).innerText,
       header: [...document.querySelectorAll('.header h1, .header span, .results-header, #content h1, #content h2')].map(e=>e.innerText.trim()).slice(0,5),
       books: [...document.querySelectorAll('li.booklink a.link')].slice(0,6).map(a => a.innerText.trim().replace(/\\s+/g,' ').slice(0,80) + ' -> ' + a.getAttribute('href')),
       nbooks: document.querySelectorAll('li.booklink').length,
       paging: [...document.querySelectorAll('.paginator a, a[accesskey], a[title*=Next], a[title*=next], .statusline a')].map(e => e.innerText.trim()+' | title='+e.getAttribute('title')+' | accesskey='+e.getAttribute('accesskey')+' | '+e.getAttribute('href')).slice(0,20),
       statusline: [...document.querySelectorAll('.statusline, .paginator')].map(e => e.innerText.trim().replace(/\\s+/g,' ').slice(0,200))
    })""")
    log(json.dumps(res, indent=1, ensure_ascii=False))
    p.screenshot(path="recon2_search.png", full_page=False)
    log(f"aborted {s.aborted} nav_aborted {s.nav_aborted}")
    s.close()
