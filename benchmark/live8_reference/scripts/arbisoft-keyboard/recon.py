import json, os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
import safety

HERE = os.path.dirname(__file__)
URL = "https://dev-accessibility.arbisoft.com/developers-guidelines/operable/keyboard-accessible/keyboard"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    page = ctx.new_page()
    scripts = []
    page.on("response", lambda r: scripts.append((r.status, r.request.resource_type, r.url)))
    resp = safety.goto(page, URL, wait_until="networkidle")
    print("status", resp.status, page.url, page.title())
    page.wait_for_timeout(2000)
    open(os.path.join(HERE, "source", "keyboard_rendered.html"), "w").write(page.content())
    for s in scripts:
        if s[1] in ("script", "document", "xhr", "fetch"):
            print(s)
    info = page.evaluate("""() => {
      const sel = 'a,button,input,select,textarea,summary,details,[tabindex],[onclick],[role],[aria-expanded],[aria-haspopup]';
      return [...document.querySelectorAll(sel)].map(e => {
        const r = e.getBoundingClientRect();
        return {tag: e.tagName, id: e.id, cls: (e.className||'').toString().slice(0,60), role: e.getAttribute('role'),
          tabindex: e.getAttribute('tabindex'), href: e.getAttribute('href'), aria: e.getAttribute('aria-expanded'),
          label: e.getAttribute('aria-label'), text: (e.innerText||e.value||'').trim().slice(0,60).replace(/\\s+/g,' '),
          x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
      });
    }""")
    for i in info:
        print(json.dumps(i))
    print("\n--- main text ---")
    print(page.evaluate("() => (document.querySelector('main')||document.body).innerText")[:6000])
    b.close()
print("\n".join(safety.LOG))
