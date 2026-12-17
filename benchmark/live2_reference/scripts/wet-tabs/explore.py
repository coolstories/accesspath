"""Explore the WET tabs demo: save rendered HTML, list tab widgets, headings, controls."""
from harness import *

with sync_playwright() as p:
    b, ctx, page = open_page(p)
    page.wait_for_timeout(2500)
    open("page.html", "w").write(page.content())
    print("title:", page.title(), "url:", page.url)
    dump(page.evaluate("""() => [...document.querySelectorAll('h1,h2,h3')].map(h => h.tagName + ' ' + h.innerText.trim().slice(0,80))"""))
    dump(page.evaluate("""() => [...document.querySelectorAll('.wb-tabs')].map((w, i) => ({
        i, id: w.id, cls: w.className, data: Object.assign({}, w.dataset),
        prevHeading: (() => { let e = w; while (e && !/^H[1-4]$/.test(e.tagName)) { e = e.previousElementSibling || e.parentElement; } return e ? e.innerText.slice(0,60) : null; })(),
        tabs: [...w.querySelectorAll('[role=tab]')].map(t => ({text: t.innerText.trim().slice(0,40), sel: t.getAttribute('aria-selected'), ti: t.tabIndex, tag: t.tagName})),
        panels: w.querySelectorAll('[role=tabpanel]').length,
        controls: [...w.querySelectorAll('.tabs-ctrl a, .prv, .nxt, .plypause, button')].map(c => (c.className + ':' + (c.innerText||'').trim().slice(0,30) + ':ti' + c.tabIndex)),
        visible: !!(w.offsetWidth || w.offsetHeight)}))"""))
    dump(LOG)
    b.close()
