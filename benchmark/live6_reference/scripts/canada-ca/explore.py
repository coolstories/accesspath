import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(os.path.abspath(__file__))
HOST, PREFIX, START = "www.canada.ca", "/", "https://www.canada.ca/en.html"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = safety.new_context(b, HOST, PREFIX)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2000)
    btn = page.locator("nav.gcweb-menu > button")
    btn.click()
    page.wait_for_timeout(2500)
    print("expanded", btn.get_attribute("aria-expanded"))
    html = page.evaluate("document.querySelector('nav.gcweb-menu').outerHTML")
    open(os.path.join(HERE, "source", "menu_after_open.html"), "w").write(html)
    print(html[:3000])
    page.screenshot(path=os.path.join(HERE, "source", "menu_open.png"))
    page.locator("nav.gcweb-menu a[role=menuitem]", has_text="Benefits").first.hover()
    page.wait_for_timeout(1000)
    page.screenshot(path=os.path.join(HERE, "source", "menu_benefits_hover.png"))
    print(page.evaluate("""() => [...document.querySelectorAll('nav.gcweb-menu [aria-expanded]')].map(e=>e.tagName+' '+(e.innerText||'').trim().slice(0,30)+' '+e.getAttribute('aria-expanded'))"""))
    # search suggestions
    page2 = ctx.new_page()
    page2.goto(START, wait_until="load", timeout=60000)
    page2.wait_for_timeout(1500)
    page2.locator("#wb-srch-q").click()
    page2.keyboard.type("passport", delay=120)
    page2.wait_for_timeout(2500)
    print("combobox", page2.evaluate("""() => { const i=document.querySelector('#wb-srch-q'); const l=document.getElementById(i.getAttribute('aria-controls')||'x'); return [i.outerHTML, l? l.outerHTML.slice(0,2500):'none']; }"""))
    page2.screenshot(path=os.path.join(HERE, "source", "search_suggest.png"))
    b.close()
