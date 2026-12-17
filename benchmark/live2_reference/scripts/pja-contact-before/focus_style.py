"""Record focus-indicator styles and accessible names along the Tab path (keyboard only)."""
from harness import *

with sync_playwright() as p:
    b, ctx, page = open_page(p)
    for i in range(24):
        page.keyboard.press("Tab")
        page.wait_for_timeout(80)
        info = page.evaluate("""() => { const e = document.activeElement; const s = getComputedStyle(e);
            return {tag: e.tagName, name: e.getAttribute('name') || e.value || e.innerText.slice(0,30),
                    outline: s.outlineStyle + ' ' + s.outlineWidth + ' ' + s.outlineColor,
                    boxShadow: s.boxShadow.slice(0, 60), border: s.borderColor,
                    labels: e.labels ? e.labels.length : null, placeholder: e.getAttribute('placeholder')}; }""")
        print(i + 1, info)
    b.close()
