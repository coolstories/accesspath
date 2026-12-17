"""Exploration (pre-audit): why does 'Humans in Space' in the Explore menu not navigate quickly?"""
import sys, time, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = new_context(b, ["www.nasa.gov"])
    pg = ctx.new_page()
    pg.on("framenavigated", lambda f: print("  framenavigated", f.url[:100]) if f == pg.main_frame else None)
    pg.on("request", lambda r: print("  navreq", r.url[:100]) if r.is_navigation_request() else None)
    pg.goto("https://www.nasa.gov/", wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    pg.locator("#global-navigation-trigger").click(); time.sleep(1)
    links = pg.locator("a[href='https://www.nasa.gov/humans-in-space/']")
    print("count", links.count())
    for i in range(links.count()):
        l = links.nth(i)
        print(i, l.is_visible(), l.evaluate("e => e.closest('nav,div[id],section') ? (e.closest('nav,div[id],section').id + ' ' + e.closest('nav,div[id],section').className).slice(0,120) : ''"))
    l = links.locator("visible=true").first
    print("listeners/onclick:", l.evaluate("e => e.getAttribute('onclick')"), l.evaluate("e=>e.outerHTML.slice(0,300)"))
    t0 = time.time()
    l.click()
    for i in range(20):
        time.sleep(1)
        print(round(time.time()-t0), pg.url)
        if "humans" in pg.url: break
    print(pg.title())
    b.close()
