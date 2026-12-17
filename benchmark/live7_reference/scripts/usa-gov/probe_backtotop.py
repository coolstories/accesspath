import sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
M = """() => { const a=document.getElementById('back-to-top'); const r=a.getBoundingClientRect(); const cs=getComputedStyle(a); return {focused: document.activeElement===a, cls:a.className, x:Math.round(r.x), right:Math.round(r.right), innerWidth: innerWidth, transition: cs.transition.slice(0,80), scrollY: Math.round(scrollY)}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b); page = ctx.new_page()
    page.goto("https://www.usa.gov/", wait_until="load", timeout=60000); page.wait_for_timeout(2500)
    for n in range(1, 120):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.id==='back-to-top'"): break
    print("Tab x", n, "immediately", page.evaluate(M))
    page.wait_for_timeout(1500)
    print("after 1.5s", page.evaluate(M))
    page.screenshot(path="/private/tmp/claude-501/s/661368763829/scratchpad/usa_btt_focus.png")
    b.close()
