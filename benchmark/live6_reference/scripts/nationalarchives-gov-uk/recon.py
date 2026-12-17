import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HERE = os.path.dirname(os.path.abspath(__file__))
HOST, PREFIX, START = "www.nationalarchives.gov.uk", "/", "https://www.nationalarchives.gov.uk/"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = safety.new_context(b, HOST, PREFIX)
    page = ctx.new_page()
    resp = page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(3000)
    print("status", resp.status, page.url, page.title())
    open(os.path.join(HERE, "source", "index.html.served"), "w").write(resp.text())
    open(os.path.join(HERE, "source", "index.html.rendered"), "w").write(page.content())
    page.screenshot(path=os.path.join(HERE, "source", "start.png"))
    scripts = page.evaluate("[...document.scripts].map(s=>s.src).filter(Boolean)")
    print("scripts", json.dumps(scripts, indent=1))
    items = page.evaluate("""() => [...document.querySelectorAll('a,button,input,select,textarea,summary,[role=button],[tabindex],[aria-expanded],[aria-controls],details')].map(e => {
        const r = e.getBoundingClientRect();
        return [e.tagName, e.id, (e.className||'').toString().slice(0,40), e.getAttribute('role'), e.getAttribute('aria-expanded'), e.getAttribute('aria-controls'), e.getAttribute('tabindex'), (e.innerText||e.value||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,50), (e.getAttribute('href')||'').slice(0,60), Math.round(r.x)+','+Math.round(r.y)+' '+Math.round(r.width)+'x'+Math.round(r.height)];
    })""")
    for it in items[:400]:
        print(it)
    print("total", len(items))
    b.close()
