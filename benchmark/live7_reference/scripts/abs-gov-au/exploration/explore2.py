import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety, audit
safety.QUIET["on"]=True
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx, pg = audit.open_page(b)
    reqs=[]
    pg.on("request", lambda r: reqs.append((r.method, r.url[:150])) if ('suggest' in r.url or 'search.abs' in r.url or 'funnelback' in r.url) else None)
    pg.on("response", lambda r: print("RESP", r.status, r.url[:150]) if ('suggest' in r.url) else None)
    pg.on("console", lambda m: print("CONSOLE", m.type, m.text[:200]))
    pg.locator("#search-placeholder-icon").click()
    pg.wait_for_timeout(700)
    pg.locator("#funnelback-search-query").click()
    pg.keyboard.type("popul", delay=80)
    pg.wait_for_timeout(3000)
    print("reqs", reqs)
    pg.screenshot(path="explore_search_open.png")
    print(pg.evaluate("""() => { const f=document.getElementById('funnelback-search-form'); return [...f.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().width>0).map(e=>{const r=e.getBoundingClientRect(); return [e.tagName,e.className.baseVal!==undefined?e.className.baseVal:e.className,(e.getAttribute('aria-label')||e.value||'').slice(0,20),Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]}) }"""))
    print(pg.evaluate("() => document.getElementById('funnelback-search-form').outerHTML.replace(/<svg.*?<\\/svg>/gs,'<svg/>').slice(0,3000)"))
    ctx.close(); b.close()
