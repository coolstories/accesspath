"""Explore the catalog.data.gov /dataset start page: status, banners, focusable controls, forms."""
from playwright.sync_api import sync_playwright
from common import Run

with sync_playwright() as pw:
    r = Run(pw, "explore")
    resp = r.page.goto("https://catalog.data.gov/dataset", wait_until="domcontentloaded", timeout=60000)
    r.page.wait_for_timeout(4000)
    r.armed = True
    r.p("status", resp.status, "title", r.page.title(), "url", r.page.url)
    info = r.page.evaluate("""() => {
      const vis = e => { const b = e.getBoundingClientRect(); const s = getComputedStyle(e); return b.width>0 && b.height>0 && s.visibility!=='hidden' && s.display!=='none'; };
      return Array.from(document.querySelectorAll('a,button,input,select,textarea,[tabindex],[role=button],[role=tab],[role=combobox]')).map(e =>
        [e.tagName, e.id, e.getAttribute('role'), e.getAttribute('tabindex'), (e.getAttribute('aria-label')||e.innerText||e.value||e.placeholder||'').trim().replace(/\\s+/g,' ').slice(0,60), (e.getAttribute('href')||'').slice(0,90), vis(e)]);
    }""")
    for row in info[:160]:
        print(row)
    print("total", len(info))
    for f in r.page.evaluate("() => Array.from(document.forms).map(f=>[f.id,f.action,f.method,f.outerHTML.replace(/\\s+/g,' ').slice(0,1500)])"):
        print(f)
    r.page.screenshot(path="explore_full.png", full_page=True)
    r.close()
