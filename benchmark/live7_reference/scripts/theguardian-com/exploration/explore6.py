import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety, audit
safety.QUIET["on"]=True
def setup(b):
    ctx, pg = audit.open_page(b)
    audit.mouse_consent(pg, print)
    pg.locator("#header-veggie-burger").click()
    pg.wait_for_timeout(700)
    pg.locator("#gu-search-desktop").click()
    pg.keyboard.type("climate")
    pg.wait_for_timeout(800)
    return ctx, pg
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    # A: click left part of arrow button
    ctx, pg = setup(b)
    bb = pg.locator("form:has(#gu-search-desktop) button").bounding_box()
    x, y = bb["x"] + 10, bb["y"] + bb["height"]/2
    print("A elementAt", pg.evaluate(f"() => {{const e=document.elementFromPoint({x},{y}); return e.tagName+(e.closest('button')?' in-button':'')}}"))
    n0=len(safety.BLOCKED_NAVS); pg.mouse.click(x, y); pg.wait_for_timeout(2000)
    print("A navs", safety.BLOCKED_NAVS[n0:], pg.url[:60])
    ctx.close()
    # B: click centre twice
    ctx, pg = setup(b)
    bb = pg.locator("form:has(#gu-search-desktop) button").bounding_box()
    cx, cy = bb["x"] + bb["width"]/2, bb["y"] + bb["height"]/2
    n0=len(safety.BLOCKED_NAVS); pg.mouse.click(cx, cy); pg.wait_for_timeout(800)
    bb2 = pg.locator("form:has(#gu-search-desktop) button").bounding_box()
    print("B after first click box", bb2, "navs", safety.BLOCKED_NAVS[n0:])
    cx2, cy2 = bb2["x"] + bb2["width"]/2, bb2["y"] + bb2["height"]/2
    print("B elementAt", pg.evaluate(f"() => {{const e=document.elementFromPoint({cx2},{cy2}); return e.tagName+(e.closest('button')?' in-button':'')}}"))
    pg.mouse.click(cx2, cy2); pg.wait_for_timeout(2000)
    print("B navs after second click", safety.BLOCKED_NAVS[n0:])
    ctx.close()
    b.close()
