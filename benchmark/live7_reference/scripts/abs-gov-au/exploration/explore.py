import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(os.path.abspath(__file__))
START = "https://www.abs.gov.au/"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    pg = ctx.new_page()
    r = pg.goto(START, wait_until="domcontentloaded", timeout=60000)
    print("status", r.status if r else None, pg.url)
    pg.wait_for_timeout(5000)
    open(os.path.join(HERE, "source", "home.html"), "w").write(pg.content())
    pg.screenshot(path=os.path.join(HERE, "explore_top.png"))
    pg.screenshot(path=os.path.join(HERE, "explore_full.png"), full_page=True)
    print("title", pg.title())
    print("frames", [f.url[:100] for f in pg.frames])
    info = pg.evaluate("""() => {
      const out = [];
      const els = document.querySelectorAll('a, button, input:not([type=hidden]), select, textarea, summary, [tabindex], [role=button], [role=tab], [aria-expanded], form');
      for (const e of els) {
        const r = e.getBoundingClientRect();
        out.push([e.tagName, e.id, (e.getAttribute('class')||'').slice(0,40), e.getAttribute('aria-expanded'), e.getAttribute('aria-controls'), e.getAttribute('tabindex'), e.getAttribute('role'), e.getAttribute('href') && e.getAttribute('href').slice(0,60), (e.innerText||e.getAttribute('aria-label')||e.value||'').trim().replace(/\\s+/g,' ').slice(0,40), Math.round(r.x), Math.round(r.y+scrollY), Math.round(r.width), Math.round(r.height)]);
      }
      return out;
    }""")
    for row in info:
        print(row)
    forms = pg.evaluate("() => [...document.querySelectorAll('form')].map(f=>[f.id,f.action,f.method])")
    print("FORMS", forms)
    scripts = pg.evaluate("() => [...document.scripts].map(s=>s.src).filter(Boolean)")
    print("SCRIPTS", scripts)
    b.close()
