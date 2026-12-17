import sys, time
SITE = "/Users/nirvaangoel/Desktop/Hackathons/GenHacks/benchmark/live4_reference/scripts/archive-org"
sys.path.insert(0, SITE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

def fresh(b):
    ctx = new_context(b, ["archive.org"])
    pg = ctx.new_page()
    pg.goto("https://archive.org/", wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    return ctx, pg

SUB = """() => { const sl = document.querySelector('app-root').shadowRoot.querySelector('ia-topnav').shadowRoot.querySelector('ia-topnav-media-slider');
 const sub = sl.shadowRoot.querySelector('ia-topnav-media-subnav');
 return {slider: sl.outerHTML.slice(0,300), open: sl.getAttribute('class'), subHTML: sub ? sub.shadowRoot.innerHTML.replace(/<!--.*?-->/g,'').slice(0,3000) : null}; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg = fresh(b)
    scripts = pg.evaluate("() => [...document.scripts].map(s=>s.src).filter(Boolean)")
    print("\n".join(scripts))
    for i in range(4): pg.keyboard.press("Tab")
    pg.keyboard.press("Enter"); time.sleep(1.5)
    print(pg.evaluate(SUB))
    print("A", active(pg))
    for k in ["Tab","Shift+Tab","Shift+Tab","ArrowDown","ArrowDown","ArrowRight","ArrowDown"]:
        pg.keyboard.press(k); time.sleep(0.3); print(k, active(pg))
    ctx.close()
    b.close()
