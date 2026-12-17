"""Recon 3: a multi-page search ("Charles Dickens") to see the paging links; book page; Top 100 page; about-toggle checkbox."""
import json
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr

log = make_logger("recon3.log")
with sync_playwright() as pw:
    s = Session(pw, log)
    p = s.page
    s.goto("https://www.gutenberg.org/")
    tog = p.evaluate("""() => { const t = document.getElementById('about-toggle'); if (!t) return null;
        const cs = getComputedStyle(t); return {tag: t.tagName, type: t.type, display: cs.display, vis: cs.visibility, opacity: cs.opacity, pos: cs.position, ti: t.tabIndex, box: JSON.stringify(t.getBoundingClientRect())}; }""")
    log(f"about-toggle: {tog}")
    time.sleep(1)
    p.goto("https://www.gutenberg.org/ebooks/search/?query=Charles+Dickens", wait_until="domcontentloaded")
    time.sleep(1)
    res = p.evaluate("""() => ({
       title: document.title, h1: (document.querySelector('h1')||{}).innerText,
       nbooks: document.querySelectorAll('li.booklink').length,
       statusline: [...document.querySelectorAll('.statusline')].map(e => e.innerText.trim().replace(/\\s+/g,' ').slice(0,200)),
       links: [...document.querySelectorAll('.statusline a, .paginator a, a[rel=next], a[title]')].map(e => e.outerHTML.slice(0,200)).slice(0,20)
    })""")
    log(json.dumps(res, indent=1, ensure_ascii=False))
    log("--- Tab sequence on results ---")
    for i in range(1, 30):
        p.keyboard.press("Tab"); time.sleep(0.06)
        log(f"Tab {i}: {fstr(focus(p))}")
    time.sleep(1)
    p.goto("https://www.gutenberg.org/browse/scores/top", wait_until="domcontentloaded")
    time.sleep(1)
    top = p.evaluate("""() => ({title: document.title, h1: (document.querySelector('h1')||{}).innerText,
        h2: [...document.querySelectorAll('h2')].map(e=>e.innerText.trim()).slice(0,8),
        first: [...document.querySelectorAll('ol li a')].slice(0,3).map(a=>a.innerText.trim())})""")
    log(json.dumps(top, indent=1, ensure_ascii=False))
    log(f"aborted {s.aborted} nav_aborted {s.nav_aborted}")
    s.close()
