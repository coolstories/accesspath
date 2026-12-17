import sys, time
SITE = "/Users/nirvaangoel/Desktop/Hackathons/GenHacks/benchmark/live4_reference/scripts/archive-org"
sys.path.insert(0, SITE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

def fresh(b, url="https://archive.org/"):
    ctx = new_context(b, ["archive.org"])
    pg = ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=15000)
    except Exception: pass
    time.sleep(2)
    return ctx, pg

DD = """() => { const h = document.querySelector('app-root').shadowRoot.querySelector('home-page').shadowRoot.querySelector('home-page-hero-block').shadowRoot.querySelector('ia-dropdown-search-bar');
 const dd = h.shadowRoot.querySelector('ia-dropdown'); return dd.shadowRoot.innerHTML.replace(/<!--.*?-->/g,'').replace(/\\s+/g,' ').slice(0,3500); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg = fresh(b)
    print(pg.evaluate(DD))
    # mouse
    pg.get_by_role("button", name="Toggle search category").click(); time.sleep(1)
    print("MOUSE open:", pg.evaluate(DD)[:1500])
    pg.screenshot(path="/private/tmp/claude-501/s/661368763829/ao_dd.png")
    ctx.close()
    ctx, pg = fresh(b)
    for i in range(34): pg.keyboard.press("Tab")
    print("focus", active(pg))
    for k in ["Enter", "Tab", "Tab", "Tab", "ArrowDown", "ArrowDown", "Escape"]:
        pg.keyboard.press(k); time.sleep(0.4); print(k, active(pg))
    ctx.close()
    b.close()
