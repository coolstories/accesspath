import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety, audit

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx, pg = audit.open_page(b)
    audit.mouse_consent(pg, print)
    pg.locator("#header-veggie-burger").click()
    pg.wait_for_timeout(700)
    print(pg.evaluate("""() => { const f=document.getElementById('gu-search-desktop').form; return [...f.querySelectorAll('input,label,button,span')].map(e=>{const r=e.getBoundingClientRect(); return [e.tagName,e.className,e.innerText&&e.innerText.trim().slice(0,20),Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]}) }"""))
    btn = pg.locator("form:has(#gu-search-desktop) button")
    bb = btn.bounding_box()
    print("button box", bb)
    if bb:
        cx, cy = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
        print("element at button centre:", pg.evaluate(f"() => {{const e=document.elementFromPoint({cx},{cy}); return e && (e.tagName+' '+e.className+' '+(e.closest('button')?'in-button':''))}}"))
    pg.screenshot(path="explore_search.png", clip={"x": 0, "y": 400, "width": 1280, "height": 460})
    ctx.close(); b.close()
