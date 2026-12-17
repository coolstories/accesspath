"""Exploration (pre-audit): menus and hero slideshow structure on www.nasa.gov."""
import sys, time, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import new_context, active
from playwright.sync_api import sync_playwright


def fresh(b, url="https://www.nasa.gov/"):
    ctx = new_context(b, ["www.nasa.gov"])
    pg = ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    return ctx, pg

VIS = """(sel) => [...document.querySelectorAll(sel)].filter(e=>{const r=e.getBoundingClientRect(); const s=getComputedStyle(e); return r.width>0&&r.height>0&&s.visibility!=='hidden'}).map(e=>(e.innerText||e.getAttribute('aria-label')||'').trim().replace(/\\s+/g,' ').slice(0,40)+' -> '+(e.getAttribute('href')||''))"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg = fresh(b)
    print("== Explore button HTML")
    print(pg.evaluate("() => document.querySelector('#global-navigation-trigger').outerHTML"))
    print(pg.evaluate("() => { const id=document.querySelector('#global-navigation-trigger').getAttribute('aria-controls'); const e=id&&document.getElementById(id); return id+' '+(e?e.outerHTML.slice(0,1500):'none'); }"))
    print("== News & Events button")
    print(pg.evaluate("() => [...document.querySelectorAll('button.usa-nav__link')].map(b=>b.outerHTML).join('\\n')"))
    print("== hero mag wrapper")
    print(pg.evaluate("() => { const w=document.querySelector('.hds-nasa-mag-wrapper'); return w.outerHTML.replace(/\\s+/g,' ').slice(0,600) + ' ... slides=' + w.querySelectorAll('.hds-nasa-mag, [class*=slide]').length; }"))
    print(pg.evaluate("() => [...document.querySelectorAll('.hds-mag-progress')].map(b=>b.outerHTML.replace(/\\s+/g,' ').slice(0,300)).join('\\n')"))
    # mouse open Explore
    pg.locator("#global-navigation-trigger").click(); time.sleep(1)
    print("explore after click:", pg.locator("#global-navigation-trigger").get_attribute("aria-expanded"))
    print("\n".join(pg.evaluate(VIS, "a")[:45]))
    pg.screenshot(path=HERE + "/source/explore_open.png")
    ctx.close()
    # keyboard Explore
    ctx, pg = fresh(b)
    pg.keyboard.press("Tab"); print("focus", active(pg))
    pg.keyboard.press("Enter"); time.sleep(1)
    print("after Enter", pg.locator("#global-navigation-trigger").get_attribute("aria-expanded"), active(pg))
    for i in range(12):
        pg.keyboard.press("Tab"); time.sleep(0.12); print(" tab", active(pg))
    ctx.close()
    # keyboard News & Events
    ctx, pg = fresh(b)
    for i in range(4): pg.keyboard.press("Tab")
    print("focus", active(pg))
    pg.keyboard.press("Enter"); time.sleep(1)
    print("after Enter", active(pg))
    for i in range(10):
        pg.keyboard.press("Tab"); time.sleep(0.12); print(" tab", active(pg))
    pg.screenshot(path=HERE + "/source/news_open_kb.png")
    ctx.close()
    b.close()
