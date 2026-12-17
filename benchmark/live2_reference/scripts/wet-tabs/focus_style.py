"""Focus-indicator style of the search box vs. unfocused (keyboard focus via Tab)."""
from harness import *

JS = """() => { const e = document.querySelector('#wb-srch-q'); const s = getComputedStyle(e);
  return {focused: document.activeElement === e, outline: s.outlineStyle + ' ' + s.outlineWidth, boxShadow: s.boxShadow, border: s.borderColor}; }"""
with sync_playwright() as p:
    b, ctx, page = open_page(p)
    page.wait_for_timeout(1500)
    print("unfocused", page.evaluate(JS))
    tab_until(page, lambda a: a["id"] == "wb-srch-q")
    print("focused  ", page.evaluate(JS))
    b.close()
