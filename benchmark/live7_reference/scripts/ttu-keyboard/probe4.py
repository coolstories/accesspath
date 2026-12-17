import sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
import safety

START = "https://www.ttu.edu/accessibility/digital-accessibility/accessibility-topics/keyboard-accessibility.php"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2500)
    page.click("button.stcm-reject-all")
    page.wait_for_timeout(500)
    page.locator("a.ttu-search-trigger").first.click(); page.wait_for_timeout(800)
    page.locator("#ttu-search input.gsc-input").click()
    page.keyboard.type("library", delay=60); page.wait_for_timeout(1500)
    page.screenshot(path="/private/tmp/claude-501/s/661368763829/scratchpad/ttu_search.png")
    print(page.evaluate("""() => { const out=[]; let e=document.querySelector('#ttu-search button.gsc-search-button');
      while (e && e!==document.body) { const cs=getComputedStyle(e); const r=e.getBoundingClientRect(); out.push(`${e.tagName}.${String(e.className).slice(0,40)} disp=${cs.display} vis=${cs.visibility} op=${cs.opacity} rect=${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)}x${Math.round(r.height)}`); e=e.parentElement; }
      return out.join('\\n'); }"""))
    print(page.evaluate("document.querySelector('#ttu-search').outerHTML.slice(0,3000)"))
    print("LOG", [l for l in safety.LOG if 'POST' not in l])
    b.close()
