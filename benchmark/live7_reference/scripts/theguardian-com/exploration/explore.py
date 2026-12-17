import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(__file__)
START = "https://www.theguardian.com/international"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    print("browser", b.version)
    ctx = safety.new_context(b)
    pg = ctx.new_page()
    r = pg.goto(START, wait_until="domcontentloaded", timeout=60000)
    print("status", r.status if r else None, pg.url)
    pg.wait_for_timeout(5000)
    open(os.path.join(HERE, "source", "international.html"), "w").write(pg.content())
    pg.screenshot(path=os.path.join(HERE, "explore_top.png"))
    print("title", pg.title())
    frames = [f.url[:120] for f in pg.frames]
    print("frames", json.dumps(frames, indent=0))
    # Header region summary
    info = pg.evaluate("""() => {
      const out = [];
      const els = document.querySelectorAll('header a, header button, header input, header summary, header [tabindex], nav a, nav button, nav input, nav summary, nav label, [role=dialog]');
      for (const e of els) {
        const r = e.getBoundingClientRect();
        out.push([e.tagName, e.id, (e.getAttribute('class')||'').slice(0,40), e.getAttribute('aria-expanded'), e.getAttribute('aria-controls'), e.getAttribute('tabindex'), e.getAttribute('href') && e.getAttribute('href').slice(0,60), (e.innerText||e.getAttribute('aria-label')||e.value||'').trim().slice(0,40), Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]);
      }
      return out;
    }""")
    for row in info[:200]:
        print(row)
    browser_end = True
    b.close()
