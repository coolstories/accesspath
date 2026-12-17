import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(__file__)
START = "https://www.theguardian.com/international"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    pg = ctx.new_page()
    pg.goto(START, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(5000)
    # consent frame
    for f in pg.frames:
        if "sourcepoint" in f.url:
            try:
                print("consent frame buttons", f.evaluate("() => [...document.querySelectorAll('button,a,[tabindex]')].map(e=>[e.tagName,e.innerText.trim().slice(0,40),e.getAttribute('title'),e.getAttribute('tabindex')])"))
            except Exception as e:
                print("frame err", e)
    # scroll through page to trigger lazy islands
    for y in range(0, 30000, 1500):
        pg.evaluate(f"window.scrollTo(0,{y})")
        pg.wait_for_timeout(300)
    pg.wait_for_timeout(2000)
    open(os.path.join(HERE, "source", "international_scrolled.html"), "w").write(pg.content())
    info = pg.evaluate("""() => {
      const out = [];
      const els = document.querySelectorAll('button, details, summary, [role=tab], [role=button], form, input:not([type=hidden]), select, [aria-expanded]');
      for (const e of els) {
        const r = e.getBoundingClientRect();
        if (e.closest('header')) continue;
        out.push([e.tagName, e.id, e.getAttribute('aria-expanded'), e.getAttribute('aria-controls'), e.getAttribute('aria-label'), e.getAttribute('tabindex'), e.getAttribute('data-link-name'), e.getAttribute('action'), (e.innerText||'').trim().slice(0,40), Math.round(r.x), Math.round(r.y+scrollY), Math.round(r.width), Math.round(r.height), e.disabled||false]);
      }
      return out;
    }""")
    for row in info:
        print(row)
    forms = pg.evaluate("() => [...document.querySelectorAll('form')].map(f=>[f.action,f.method,f.outerHTML.slice(0,600)])")
    for f in forms: print("FORM", f)
    b.close()
