import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, "source")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1366, "height": 900})
    safety.install(ctx)
    page = ctx.new_page()
    resp = page.goto("https://www.rnib.org.uk/", wait_until="domcontentloaded", timeout=60000)
    print("status", resp.status if resp else None)
    page.wait_for_timeout(5000)
    print("title", page.title())
    html = page.content()
    open(os.path.join(SRC, "home_rendered.html"), "w").write(html)
    if resp:
        open(os.path.join(SRC, "home_served.html"), "w").write(resp.text())
    page.screenshot(path=os.path.join(HERE, "explore_home.png"))
    info = page.evaluate("""() => {
      const out = {scripts: [...document.scripts].map(s=>s.src).filter(Boolean)};
      out.buttons = [...document.querySelectorAll('button,[role=button],[aria-expanded],[aria-controls]')].slice(0,80).map(e=>({tag:e.tagName, text:(e.innerText||'').trim().slice(0,50), id:e.id, cls:e.className.toString().slice(0,80), exp:e.getAttribute('aria-expanded'), ctl:e.getAttribute('aria-controls'), vis: !!(e.offsetWidth||e.offsetHeight)}));
      out.forms = [...document.forms].map(f=>({action:f.action, method:f.method, id:f.id, inputs:[...f.elements].map(i=>i.name+':'+i.type)}));
      out.navs = [...document.querySelectorAll('nav')].map(n=>({label:n.getAttribute('aria-label'), cls:n.className.toString().slice(0,80), links:n.querySelectorAll('a').length}));
      out.iframes = [...document.querySelectorAll('iframe')].map(f=>f.src);
      return out;}""")
    print(json.dumps(info, indent=1))
    b.close()
print("LOG", safety.LOG)
