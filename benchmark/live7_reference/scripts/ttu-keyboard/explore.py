import json, sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
import safety

START = "https://www.ttu.edu/accessibility/digital-accessibility/accessibility-topics/keyboard-accessibility.php"
SRC = os.path.join(os.path.dirname(__file__), "source")

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = safety.new_context(b)
    page = ctx.new_page()
    resp = page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2500)
    print("status", resp.status, "title", page.title(), "url", page.url)
    open(os.path.join(SRC, "page_served.html"), "w").write(resp.text())
    open(os.path.join(SRC, "page_rendered.html"), "w").write(page.content())
    scripts = page.eval_on_selector_all("script[src]", "els=>els.map(e=>e.src)")
    print("scripts", json.dumps(scripts, indent=1))
    css = page.eval_on_selector_all("link[rel=stylesheet]", "els=>els.map(e=>e.href)")
    print("css", json.dumps(css, indent=1))
    info = page.evaluate("""() => {
      const sel = 'a[href],button,input,select,textarea,summary,[tabindex],[onclick],[role=button],[role=tab],[role=menuitem],[aria-expanded],[aria-controls],details,[contenteditable]';
      return [...document.querySelectorAll(sel)].map(e => {
        const r = e.getBoundingClientRect();
        return {tag: e.tagName, id: e.id, cls: e.className && String(e.className).slice(0,60), text: (e.innerText||e.value||'').trim().slice(0,60).replace(/\\s+/g,' '),
          href: e.getAttribute('href'), tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'), ae: e.getAttribute('aria-expanded'),
          onclick: e.getAttribute('onclick'), vis: r.width>0 && r.height>0, y: Math.round(r.top + scrollY)};
      });
    }""")
    for i in info:
        print(json.dumps(i))
    print("LOG", safety.LOG)
    b.close()
