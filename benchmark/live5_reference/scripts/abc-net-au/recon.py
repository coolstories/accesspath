import sys, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import safety
from playwright.sync_api import sync_playwright

D = __file__.rsplit("/", 1)[0]
URL = "https://www.abc.net.au/"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = safety.new_context(b)
    pg = ctx.new_page()
    scripts = []
    pg.on("response", lambda r: scripts.append(r.url) if r.request.resource_type == "script" else None)
    r = pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(5000)
    print("status", r.status if r else None, "title", pg.title(), "url", pg.url)
    open(D + "/source/home.html", "w").write(pg.content())
    open(D + "/source/home_served.html", "w").write(r.text() if r else "")
    print("scripts:")
    for s in scripts:
        print("  ", s)
    info = pg.evaluate("""() => {
      const out=[];
      const els=[...document.querySelectorAll('a,button,input,select,textarea,[tabindex],[role=button],[role=tab],[role=menuitem],[aria-expanded],[aria-haspopup]')];
      for (const e of els) {
        const r=e.getBoundingClientRect();
        const vis = r.width>0 && r.height>0 && getComputedStyle(e).visibility!=='hidden';
        if(!vis) continue;
        out.push([e.tagName, e.id, (e.className||'').toString().slice(0,50), e.getAttribute('role'), e.getAttribute('tabindex'), e.getAttribute('aria-expanded'), e.getAttribute('aria-controls'), e.getAttribute('href'), (e.innerText||e.value||e.getAttribute('aria-label')||'').trim().slice(0,40), Math.round(r.y)]);
      }
      return out;}""")
    for i in info[:250]:
        print(i)
    print("total", len(info))
    safety.dump()
    b.close()
