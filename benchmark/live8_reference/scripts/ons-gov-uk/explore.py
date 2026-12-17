"""Exploration: load start page, save served HTML, inventory interactive controls."""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety as S
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
START = "https://www.ons.gov.uk/"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport=S.VIEWPORT)
    S.install(ctx)
    pg = ctx.new_page()
    st = S.goto(pg, START)
    S.log(f"status {st} url {pg.url} title {pg.title()}")
    resp_html = pg.content()
    open(os.path.join(HERE, "source", "home_rendered.html"), "w").write(resp_html)
    inv = pg.evaluate("""() => {
      const out = [];
      const sel = 'a,button,input,select,textarea,summary,[role=button],[role=tab],[role=menuitem],[tabindex],[aria-expanded],[aria-controls],[onclick]';
      document.querySelectorAll(sel).forEach(e => {
        const r = e.getBoundingClientRect();
        const vis = r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden';
        if (!vis) return;
        out.push({tag: e.tagName.toLowerCase(), id: e.id, cls: (typeof e.className==='string'?e.className:'').slice(0,60),
          role: e.getAttribute('role'), ae: e.getAttribute('aria-expanded'), ac: e.getAttribute('aria-controls'),
          ti: e.getAttribute('tabindex'), href: (e.getAttribute('href')||'').slice(0,70),
          txt: (e.innerText||e.value||e.getAttribute('aria-label')||e.getAttribute('placeholder')||'').trim().replace(/\\s+/g,' ').slice(0,50),
          y: Math.round(r.y), x: Math.round(r.x)});
      });
      return out;
    }""")
    for i in inv:
        print(json.dumps(i))
    pg.screenshot(path=os.path.join(HERE, "source", "home.png"))
    b.close()
