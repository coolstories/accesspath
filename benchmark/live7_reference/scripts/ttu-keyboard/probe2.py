import sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
import safety

START = "https://www.ttu.edu/accessibility/digital-accessibility/accessibility-topics/keyboard-accessibility.php"
DESC = """() => { const e = document.activeElement; if (!e) return null; const r = e.getBoundingClientRect();
  return `${e.tagName}${e.id?'#'+e.id:''}.${String(e.className).slice(0,30)} "${(e.innerText||e.getAttribute('aria-label')||'').trim().slice(0,30)}" href=${e.getAttribute('href')} rect=${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)}x${Math.round(r.height)}`; }"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2500)
    page.keyboard.press("Tab"); page.keyboard.press("Enter")  # Reject non-essential
    page.wait_for_timeout(800)
    print("after reject focus:", page.evaluate(DESC), "banner visible:", page.is_visible("#stcm-banner") if page.query_selector("#stcm-banner") else None)
    for i in range(1, 45):
        page.keyboard.press("Tab")
        print(i, page.evaluate(DESC))
    print("LOG", [l for l in safety.LOG if 'POST' not in l])
    b.close()
