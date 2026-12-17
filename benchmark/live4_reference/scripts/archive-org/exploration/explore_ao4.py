import sys, time
SITE = "/Users/nirvaangoel/Desktop/Hackathons/GenHacks/benchmark/live4_reference/scripts/archive-org"
sys.path.insert(0, SITE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

def fresh(b, url):
    ctx = new_context(b, ["archive.org"])
    pg = ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    try: pg.wait_for_load_state("networkidle", timeout=20000)
    except Exception: pass
    time.sleep(3)
    return ctx, pg

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg = fresh(b, "https://archive.org/search?query=moon+landing")
    print(pg.url, pg.title())
    open(SITE + "/source/search_rendered.html", "w").write(pg.content())
    pg.screenshot(path="/private/tmp/claude-501/s/661368763829/ao_search.png", full_page=False)
    for i in range(70):
        pg.keyboard.press("Tab"); time.sleep(0.1)
        print(i+1, active(pg))
    ctx.close()
    b.close()
