"""Probe: mouse behaviour of megamenu and search suggestions (exploration only)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety as S
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport=S.VIEWPORT)
    S.install(ctx)
    pg = ctx.new_page()
    S.goto(pg, "https://www.irs.gov/")
    # megamenu hover
    f = pg.locator("#accessible-megamenu-nav-item-0")
    bb = f.bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(1200)
    print("after hover aria-expanded", f.get_attribute("aria-expanded"),
          "submenu visible", pg.locator("#accessible-megamenu-file-submenu").is_visible())
    links = pg.evaluate("""() => [...document.querySelectorAll('#accessible-megamenu-file-submenu a')].map(a => {
        const r=a.getBoundingClientRect(); return a.innerText.trim()+' | '+a.getAttribute('href')+' | vis='+(r.width>0)})""")
    print("\n".join(links))
    pg.screenshot(path=os.path.join(os.path.dirname(__file__), "source", "probe_megamenu_hover.png"))
    pg.mouse.move(640, 600)
    pg.wait_for_timeout(800)
    print("after move away", f.get_attribute("aria-expanded"))
    # search suggestions
    pg.mouse.click(*[v for v in (lambda r: (r["x"] + 50, r["y"] + r["height"] / 2))(pg.locator("#omni").bounding_box())])
    pg.keyboard.type("1040", delay=80)
    pg.wait_for_timeout(2500)
    print("omni expanded", pg.locator("#omni").get_attribute("aria-expanded"))
    print(pg.evaluate("""() => document.getElementById('quick-search-results').outerHTML.slice(0,4000)"""))
    pg.screenshot(path=os.path.join(os.path.dirname(__file__), "source", "probe_search.png"))
    b.close()
