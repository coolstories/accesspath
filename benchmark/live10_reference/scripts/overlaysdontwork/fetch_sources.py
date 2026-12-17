"""Recon: load start page once, save served HTML, robots.txt, same-site JS, list interactive elements."""
import json
import os
import sys
from urllib.parse import urljoin, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")
START = "https://overlaysdontwork.com/"
extra = sys.argv[1:]  # optional extra in-scope paths

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    safety.install(ctx)
    page = ctx.new_page()
    r = safety.goto(page, START + "robots.txt")
    print("robots status", r.status if r else None)
    with open(os.path.join(SRC, "robots.txt"), "w") as f:
        f.write(page.inner_text("body") if r and r.ok else f"status {r.status if r else None}")
    for path in [""] + extra:
        url = urljoin(START, path)
        resp = safety.goto(page, url)
        print("URL", url, "status", resp.status if resp else None, "final", page.url, "title", page.title())
        html = resp.text() if resp else page.content()
        name = (urlparse(url).path.strip("/").replace("/", "_") or "index") + ".html"
        with open(os.path.join(SRC, name), "w") as f:
            f.write(safety.redact(html))
        scripts = page.eval_on_selector_all("script[src]", "els=>els.map(e=>e.src)")
        links = page.eval_on_selector_all("link[rel=stylesheet]", "els=>els.map(e=>e.href)")
        print("scripts", scripts)
        print("css", links)
        for s in scripts:
            if safety.in_scope(s):
                fn = os.path.join(SRC, os.path.basename(urlparse(s).path) or "script.js")
                if not os.path.exists(fn):
                    rr = ctx.request.get(s)
                    with open(fn, "w") as f:
                        f.write(safety.redact(rr.text()))
                    print("saved", fn)
        info = page.evaluate("""() => {
          const out=[];
          for (const el of document.querySelectorAll('a,button,input,select,textarea,summary,details,[tabindex],[onclick],[role],[aria-expanded],[aria-haspopup],[contenteditable]')) {
            const r=el.getBoundingClientRect();
            out.push({tag:el.tagName, id:el.id, cls:el.className && el.className.toString().slice(0,60), role:el.getAttribute('role'),
              tabindex:el.getAttribute('tabindex'), href:el.getAttribute('href'), text:(el.innerText||el.value||'').trim().slice(0,50),
              aria:[...el.attributes].filter(a=>a.name.startsWith('aria-')).map(a=>a.name+'='+a.value).join(' '),
              onclick:!!el.onclick || el.hasAttribute('onclick'), vis: r.width>0&&r.height>0});
          }
          return out;}""")
        for i in info:
            print(json.dumps(i))
    b.close()
print("LOG", safety.LOG)
