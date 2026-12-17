"""Explore the Met Office start page: status, cookie banner, focusable elements, key forms."""
import json
from playwright.sync_api import sync_playwright
from common import Run

with sync_playwright() as pw:
    r = Run(pw, "explore")
    resp = r.page.goto("https://www.metoffice.gov.uk/", wait_until="domcontentloaded", timeout=60000)
    r.page.wait_for_timeout(4000)
    r.armed = True
    r.p("status", resp.status, "title", r.page.title(), "url", r.page.url)
    info = r.page.evaluate("""() => {
      const vis = e => { const b = e.getBoundingClientRect(); const s = getComputedStyle(e); return b.width>0 && b.height>0 && s.visibility!=='hidden' && s.display!=='none'; };
      const out = [];
      document.querySelectorAll('a,button,input,select,textarea,[tabindex],[role=button],[role=tab],[role=combobox]').forEach(e => {
        out.push([e.tagName, e.id, e.getAttribute('role'), e.getAttribute('tabindex'), (e.getAttribute('aria-label')||e.innerText||e.value||e.placeholder||'').trim().replace(/\\s+/g,' ').slice(0,60), (e.getAttribute('href')||'').slice(0,80), vis(e)]);
      });
      return out;
    }""")
    for row in info[:150]:
        print(row)
    print("total", len(info))
    # dialogs / banners
    print(r.page.evaluate("""() => Array.from(document.querySelectorAll('[role=dialog],[aria-modal],#ccc,[id*=cookie],[class*=cookie]')).map(e=>[e.tagName,e.id,e.className.toString().slice(0,60),e.getBoundingClientRect().height, (e.innerText||'').slice(0,200)])"""))
    r.page.screenshot(path="explore_home.png")
    forms = r.page.evaluate("() => Array.from(document.forms).map(f=>[f.id,f.action,f.method,f.outerHTML.slice(0,600)])")
    for f in forms:
        print(f)
    r.close()
