"""Record the full Tab sequence from page load (keyboard only), with focus outline style."""
from harness import *

with sync_playwright() as p:
    b, ctx, page = open_page(p)
    page.wait_for_timeout(2000)
    seen = []
    for i in range(1, 140):
        page.keyboard.press("Tab")
        page.wait_for_timeout(60)
        a = page.evaluate("""() => { const e = document.activeElement; const s = getComputedStyle(e); const r = e.getBoundingClientRect();
            return {tag: e.tagName, id: e.id, role: e.getAttribute('role'), sel: e.getAttribute('aria-selected'),
              text: (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g,' ').slice(0,50),
              href: e.getAttribute('href'), outline: s.outlineStyle + ' ' + s.outlineWidth,
              vis: r.width > 0 && r.height > 0}; }""")
        print(i, a)
        if a["tag"] == "BODY" and i > 3:
            break
    print("visible header search:", page.evaluate("() => { const e = document.querySelector('#wb-srch'); return e ? !!(e.offsetWidth||e.offsetHeight) : null; }"))
    print("visible topics menu:", page.evaluate("() => { const e = document.querySelector('#wb-sm'); return e ? !!(e.offsetWidth||e.offsetHeight) : null; }"))
    dump(LOG)
    b.close()
