import sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
import safety

START = "https://www.ttu.edu/accessibility/digital-accessibility/accessibility-topics/keyboard-accessibility.php"
STATE = """() => { const lis=[...document.querySelectorAll('.ttu-primary-nav li.has-children')];
 return lis.map(li => { const a=li.querySelector(':scope>a'); const ul=li.querySelector(':scope>ul'); const cs=ul?getComputedStyle(ul):null;
  return `${a.innerText.trim()}: ${ul?ul.className:''} vis=${cs?cs.visibility:''} op=${cs?cs.opacity:''} tf=${cs?cs.transform:''}`; }).join('\\n'); }"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2500)
    page.click("button.stcm-reject-all")
    page.wait_for_timeout(500)
    page.click(".ttu-primary-nav > li.has-children > a:text-is('Guides & Tools')")
    page.wait_for_timeout(700)
    print(page.evaluate(STATE))
    page.screenshot(path="/private/tmp/claude-501/s/661368763829/scratchpad/ttu_guides.png")
    page.click("a.c-sitemenu-nolink")
    page.wait_for_timeout(700)
    print("after Accessible Forms click url", page.url)
    print(page.evaluate(STATE))
    page.screenshot(path="/private/tmp/claude-501/s/661368763829/scratchpad/ttu_forms.png")
    print("LOG", [l for l in safety.LOG if 'POST' not in l])
    b.close()
