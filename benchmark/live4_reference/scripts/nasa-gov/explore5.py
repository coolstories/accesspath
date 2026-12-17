"""Exploration (pre-audit): Explore megamenu second level (Humans in Space)."""
import sys, time, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

VIS = """() => [...document.querySelectorAll('#global-navigation .global-nav__secondary a, #global-navigation .global-nav__tertiary a')].filter(e=>{const r=e.getBoundingClientRect(); return r.width>0&&r.height>0}).map(e=>(e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,50)+' -> '+e.getAttribute('href'))"""


def fresh(b):
    ctx = new_context(b, ["www.nasa.gov"])
    pg = ctx.new_page()
    pg.goto("https://www.nasa.gov/", wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    return ctx, pg

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg = fresh(b)
    pg.locator("#global-navigation-trigger").click(); time.sleep(1)
    print("before second-level:", pg.evaluate(VIS))
    pg.locator("#global-navigation a[href='https://www.nasa.gov/humans-in-space/']").first.click(); time.sleep(1)
    print("after Humans in Space click:")
    print("\n".join(pg.evaluate(VIS)))
    pg.screenshot(path=HERE + "/source/explore_humans_open.png")
    ctx.close()
    ctx, pg = fresh(b)
    pg.keyboard.press("Tab"); pg.keyboard.press("Enter"); time.sleep(1)
    for i in range(6): pg.keyboard.press("Tab"); time.sleep(0.1)
    print("focus", active(pg))
    pg.keyboard.press("Enter"); time.sleep(1)
    print("after Enter:", active(pg), pg.url)
    print("visible second-level:", len(pg.evaluate(VIS)))
    for i in range(25):
        pg.keyboard.press("Tab"); time.sleep(0.12); print(" tab", active(pg))
    b.close()
