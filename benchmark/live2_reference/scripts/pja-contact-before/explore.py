"""Explore: dump HTML, scripts, focusable elements, full Tab cycle."""
from harness import *

with sync_playwright() as p:
    b, ctx, page = open_page(p)
    html = page.content()
    open("page.html", "w").write(html)
    scripts = page.evaluate("() => [...document.scripts].map(s => s.src || ('INLINE:' + s.text.slice(0, 3000)))")
    dump(scripts)
    els = page.evaluate("""() => [...document.querySelectorAll('a,button,input,select,textarea,[tabindex],[onclick],[role]')].map(e => ({
        tag: e.tagName, id: e.id, name: e.getAttribute('name'), type: e.getAttribute('type'), role: e.getAttribute('role'),
        tabIndex: e.tabIndex, onclick: e.getAttribute('onclick'), text: (e.innerText||e.value||'').trim().slice(0,50),
        label: e.labels ? [...e.labels].map(l=>l.innerText).join('|') : null,
        aria: e.getAttribute('aria-label'), visible: !!(e.offsetWidth||e.offsetHeight)}))""")
    dump(els)
    log = []
    for i in range(60):
        a = press(page, "Tab", log)
    print("\n".join(f"{i+1}: {l}" for i, l in enumerate(log)))
    dump(LOG)
    b.close()
