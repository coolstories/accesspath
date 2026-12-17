"""Probe: 'See all results' mouse click and search-results page response (exploration only)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety as S
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport=S.VIEWPORT)
    S.install(ctx)
    pg = ctx.new_page()
    pg.on("framenavigated", lambda f: f == pg.main_frame and S.log(f"framenavigated {f.url}"))
    pg.on("response", lambda r: r.request.is_navigation_request() and S.log(f"nav response {r.status} {r.url[:120]}"))
    pg.on("requestfailed", lambda r: S.log(f"requestfailed {r.url[:120]} {r.failure}"))
    S.goto(pg, "https://www.irs.gov/")
    pg.locator("#omni").click()
    pg.keyboard.type("1040", delay=60)
    pg.wait_for_timeout(2200)
    link = pg.locator("#quick-search-see-all")
    S.log(f"see-all href={link.get_attribute('href')} box={link.bounding_box()}")
    el_at = pg.evaluate("""() => { const r = document.getElementById('quick-search-see-all').getBoundingClientRect();
        const e = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2); return e ? e.outerHTML.slice(0,200) : null; }""")
    S.log(f"element at centre: {el_at}")
    link.click()
    pg.wait_for_timeout(8000)
    S.log(f"url after click {pg.url} title={pg.title()}")
    S.log("body: " + pg.evaluate("() => document.body.innerText.slice(0,300)").replace("\n", " "))
    pg.screenshot(path=os.path.join(os.path.dirname(__file__), "source", "probe_seeall.png"))
    b.close()
