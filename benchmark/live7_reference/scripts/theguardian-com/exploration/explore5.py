import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety, audit
safety.QUIET["on"]=True
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx, pg = audit.open_page(b)
    audit.mouse_consent(pg, print)
    pg.locator("#header-veggie-burger").click()
    pg.wait_for_timeout(700)
    pg.locator("#gu-search-desktop").click()
    pg.keyboard.type("climate")
    pg.wait_for_timeout(800)
    btn = pg.locator("form:has(#gu-search-desktop) button")
    pg.evaluate("""() => { window.__ev=[]; const b=document.getElementById('gu-search-desktop').form.querySelector('button');
      for (const t of ['mousedown','mouseup','click']) document.addEventListener(t, e => window.__ev.push(t+':'+e.target.tagName+':'+(e.target.closest('button')?'btn':'')+':'+e.defaultPrevented), true);
      document.getElementById('gu-search-desktop').form.addEventListener('submit', e => window.__ev.push('submit'), true); }""")
    bb = btn.bounding_box(); print("box before", bb)
    cx, cy = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
    pg.mouse.move(cx, cy); pg.mouse.down()
    pg.wait_for_timeout(100)
    print("box after mousedown", btn.bounding_box(), "focus", audit.ae(pg))
    pg.mouse.up()
    pg.wait_for_timeout(2500)
    try: print("events", pg.evaluate("window.__ev"))
    except Exception as e: print("err", e)
    print("url", pg.url, safety.BLOCKED_NAVS)
    ctx.close(); b.close()
