import json, os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://www.cdc.gov/"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    page = ctx.new_page()
    res = []
    page.on("response", lambda r: res.append((r.status, r.request.resource_type, r.url[:150])))
    resp = safety.goto(page, URL, wait_until="load")
    print("status", resp.status, page.url, page.title())
    page.wait_for_timeout(4000)
    open(os.path.join(HERE, "source", "home_rendered.html"), "w").write(page.content())
    page.screenshot(path=os.path.join(HERE, "source", "home.png"))
    for s in res:
        if s[1] in ("script", "document", "xhr", "fetch"):
            print(s)
    info = page.evaluate("""() => {
      const sel = 'a,button,input,select,textarea,summary,[tabindex],[onclick],[role],[aria-expanded],[aria-haspopup],[data-bs-toggle]';
      return [...document.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect(); return !(e.tagName==='A' && r.width===0); }).map(e => {
        const r = e.getBoundingClientRect();
        return {tag: e.tagName, id: e.id, cls: (e.className||'').toString().slice(0,50), role: e.getAttribute('role'),
          tabindex: e.getAttribute('tabindex'), href: (e.getAttribute('href')||'').slice(0,70), exp: e.getAttribute('aria-expanded'),
          ctrl: e.getAttribute('aria-controls'), label: e.getAttribute('aria-label'), text: (e.innerText||e.value||'').trim().slice(0,50).replace(/\\s+/g,' '),
          x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
      });
    }""")
    for i in info:
        print(json.dumps(i))
    b.close()
print("\n".join(safety.LOG))
