import json, sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
import safety

START = "https://www.ttu.edu/accessibility/digital-accessibility/accessibility-topics/keyboard-accessibility.php"
DESC = """() => { const e = document.activeElement; if (!e) return null; const r = e.getBoundingClientRect();
  return `${e.tagName}${e.id?'#'+e.id:''}.${String(e.className).slice(0,40)} "${(e.innerText||e.getAttribute('aria-label')||'').trim().slice(0,40)}" href=${e.getAttribute('href')} rect=${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)}x${Math.round(r.height)}`; }"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2500)
    print("initial focus:", page.evaluate(DESC))
    for i in range(1, 6):
        page.keyboard.press("Tab")
        print("banner tab", i, page.evaluate(DESC))
    # skip link geometry
    print("skip link style:", page.evaluate("""() => { const a=document.querySelector('a.skip-btn'); const r=a.getBoundingClientRect(); const cs=getComputedStyle(a); return [r.x,r.y,r.width,r.height,cs.position,cs.left,cs.top,cs.opacity,cs.clip, cs.transform].join(' | '); }"""))
    print("LOG", safety.LOG)
    b.close()
