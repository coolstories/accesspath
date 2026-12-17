"""Independent keyboard-accessibility reference audit: www.nasa.gov

Run: /Users/nirvaangoel/Desktop/Hackathons/GenHacks/backend/.venv/bin/python audit.py > audit_output.txt 2>&1
Every task runs (a) with the mouse and (b) with the keyboard only, each on a
fresh browser context created through safety.new_context (POST/PUT/PATCH/DELETE,
WebSockets and off-host top-level navigations are aborted and logged).
Keyboard runs never call element.focus()/click() from script; page.evaluate is
used only for read-only inspection of document.activeElement / DOM state.
"""
import sys, time, os, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import new_context, active, LOG
from playwright.sync_api import sync_playwright

HOST = "www.nasa.gov"
HOME = "https://www.nasa.gov/"
SEARCH = "https://www.nasa.gov/?search=moon"


def out(*a):
    print(*a, flush=True)


def fresh(b, url=HOME):
    ctx = new_context(b, [HOST])
    pg = ctx.new_page()
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    try:
        pg.wait_for_load_state("networkidle", timeout=20000)
    except Exception:
        pass
    time.sleep(2.5)
    return ctx, pg


def settle(pg, t=3.0):
    try:
        pg.wait_for_load_state("domcontentloaded", timeout=30000)
    except Exception:
        pass
    time.sleep(t)


def press(pg, key, note=""):
    pg.keyboard.press(key)
    time.sleep(0.4)
    out(f"   key {key:<11} -> {active(pg)} {note}")


def tab_until(pg, needle, maxn=120, key="Tab"):
    for i in range(1, maxn + 1):
        pg.keyboard.press(key)
        time.sleep(0.12)
        a = active(pg)
        if needle in a:
            out(f"   {key} x{i} -> {a}")
            return i
    out(f"   {key} x{maxn}: '{needle}' NOT reached; last focus {active(pg)}")
    return None


def page_summary(pg):
    try:
        h1 = pg.evaluate("() => (document.querySelector('h1')||{}).innerText || ''")
    except Exception as e:
        h1 = f"<err {e}>"
    return f"url={pg.url} title={pg.title()!r} h1={h1.strip()[:80]!r}"


def results_state(pg):
    return pg.evaluate("""() => { const r=[...document.querySelectorAll('a.hds-search-result')];
      const checked=[...document.querySelectorAll('input[name=content-type]:checked')].map(i=>i.value);
      const count=[...document.querySelectorAll('h1,h2,p,span,div')].map(e=>e.childElementCount===0?e.innerText:'').find(t=>/results? for|Search Results/i.test(t||''));
      return {url: location.href, n_results: r.length, first3: r.slice(0,3).map(a=>a.getAttribute('href').replace('https://','')), checked, heading: (count||'').slice(0,80)}; }""")


def expanded(pg, sel):
    return pg.locator(sel).first.get_attribute("aria-expanded")


# ---------------------------------------------------------------- tasks
def t1_search(b):
    out("\n=== T1 search-site: search NASA.gov from the header search field ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b)
    inp = pg.locator("#search-field-en-small--desktop")
    inp.click()
    time.sleep(0.8)
    out("   visible submit buttons in header search form:",
        pg.evaluate("() => [...document.querySelector('#search-field-en-small--desktop').form.querySelectorAll('button,input[type=submit]')].map(b=>b.className+' visible='+(b.getBoundingClientRect().width>0))"))
    pg.keyboard.type("moon", delay=60)  # typing text is inherent to the task
    out("   no visible submit button; mouse user submits with Enter after typing")
    pg.keyboard.press("Enter")
    try:
        pg.wait_for_url("**search=moon**", timeout=30000)
    except Exception:
        pass
    settle(pg, 3)
    out("   outcome:", page_summary(pg), results_state(pg)["n_results"], "result links")
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    tab_until(pg, "search-field-en-small--desktop", maxn=10)
    pg.keyboard.type("moon", delay=60)
    out("   typed 'moon'")
    press(pg, "Enter")
    try:
        pg.wait_for_url("**search=moon**", timeout=30000)
    except Exception:
        pass
    settle(pg, 3)
    out("   outcome:", page_summary(pg), results_state(pg)["n_results"], "result links")
    ctx.close()


def t2_explore(b):
    out("\n=== T2 explore-menu: open the 'Explore' menu, open 'Humans in Space', go to 'Astronauts' ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b)
    pg.locator("#global-navigation-trigger").click()
    time.sleep(1)
    out("   Explore aria-expanded:", expanded(pg, "#global-navigation-trigger"))
    pg.locator("#global-navigation a[href='https://www.nasa.gov/humans-in-space/']").locator("visible=true").first.click()
    time.sleep(1.2)
    out("   after clicking primary 'Humans in Space': url=", pg.url, "(primary item is a disclosure: JS preventDefault opens 2nd/3rd columns)")
    pg.locator("#global-navigation a[href='https://www.nasa.gov/humans-in-space/astronauts/']").locator("visible=true").first.click()
    try:
        pg.wait_for_url("**/astronauts/**", timeout=30000)
    except Exception:
        pass
    settle(pg)
    out("   outcome:", page_summary(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    tab_until(pg, "global-navigation-trigger", maxn=5)
    press(pg, "Enter", "(open Explore)")
    out("   Explore aria-expanded:", expanded(pg, "#global-navigation-trigger"))
    tab_until(pg, '"Humans in Space"', maxn=20)
    press(pg, "Enter", "(open Humans in Space column)")
    out("   url still:", pg.url)
    tab_until(pg, '"Astronauts"', maxn=12)
    press(pg, "Enter", "(follow)")
    try:
        pg.wait_for_url("**/astronauts/**", timeout=30000)
    except Exception:
        pass
    settle(pg)
    out("   outcome:", page_summary(pg))
    ctx.close()
    out(" (b2) KEYBOARD: Escape closes the open Explore menu? (fresh page)")
    ctx, pg = fresh(b)
    tab_until(pg, "global-navigation-trigger", maxn=5)
    press(pg, "Space", "(open with Space)")
    out("   aria-expanded:", expanded(pg, "#global-navigation-trigger"))
    press(pg, "Tab")
    press(pg, "Escape")
    out("   aria-expanded after Escape:", expanded(pg, "#global-navigation-trigger"))
    ctx.close()


def t3_news(b):
    out("\n=== T3 news-events-menu: open 'News & Events' in the header and go to 'News Releases' ===")
    sel = "button[aria-controls='news-events-submenu']"
    out(" (a) MOUSE")
    ctx, pg = fresh(b)
    pg.locator(sel).click()
    time.sleep(1)
    out("   aria-expanded:", expanded(pg, sel))
    pg.locator("#news-events-submenu a", has_text="News Releases").first.click()
    settle(pg)
    out("   outcome:", page_summary(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    tab_until(pg, '"News & Events"', maxn=10)
    press(pg, "Enter", "(open)")
    out("   aria-expanded:", expanded(pg, sel))
    tab_until(pg, '"News Releases"', maxn=10)
    press(pg, "Enter", "(follow)")
    settle(pg)
    out("   outcome:", page_summary(pg))
    ctx.close()
    out(" (b2) KEYBOARD: Escape / Tab-out behaviour (fresh page)")
    ctx, pg = fresh(b)
    tab_until(pg, '"News & Events"', maxn=10)
    press(pg, "Enter", "(open)")
    press(pg, "Escape")
    out("   aria-expanded after Escape:", expanded(pg, sel))
    ctx.close()


def t4_featured(b):
    out("\n=== T4 open-featured-news: open the first www.nasa.gov story in the home-page 'Featured News' block ===")
    ctx, pg = fresh(b)
    target = pg.evaluate("() => [...document.querySelectorAll('a.latest-news-item')].map(a=>a.href).find(h=>h.startsWith('https://www.nasa.gov/'))")
    out("   target:", target)
    out(" (a) MOUSE")
    pg.locator(f"a.latest-news-item[href='{target}']").first.click()
    settle(pg)
    out("   outcome:", page_summary(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    tab_until(pg, target[:60], maxn=40)
    press(pg, "Enter", "(follow)")
    settle(pg)
    out("   outcome:", page_summary(pg))
    ctx.close()


def t5_filter(b):
    out("\n=== T5 filter-search: on search results for 'moon', filter by Content Type 'Press Release' ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b, SEARCH)
    out("   before:", results_state(pg))
    pg.locator("label", has=pg.locator("#content_typepress-release")).click()
    time.sleep(0.5)
    out("   checkbox checked:", pg.locator("#content_typepress-release").is_checked())
    pg.locator("button.hds-button.filter").locator("visible=true").first.click()
    settle(pg, 5)
    out("   after Apply Filters:", results_state(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b, SEARCH)
    out("   before:", results_state(pg))
    tab_until(pg, "content_typepress-release", maxn=20)
    press(pg, "Space", "(check)")
    out("   checkbox checked:", pg.locator("#content_typepress-release").is_checked())
    tab_until(pg, '"Apply Filters"', maxn=20)
    press(pg, "Enter", "(apply)")
    settle(pg, 5)
    out("   after Apply Filters:", results_state(pg))
    out("   focus after apply:", active(pg))
    ctx.close()


if __name__ == "__main__":
    out("www.nasa.gov keyboard reference audit, started", datetime.datetime.now(datetime.timezone.utc).isoformat())
    with sync_playwright() as p:
        b = p.chromium.launch()
        out("chromium", b.version, "viewport 1366x900, headless")
        for t in (t1_search, t2_explore, t3_news, t4_featured, t5_filter):
            try:
                t(b)
            except Exception as e:
                out(f"   !! task error: {type(e).__name__}: {e}")
        b.close()
    out("\nSAFETY LOG entries:", len(LOG))
    off = [l for l in LOG if "off-host" in l]
    out("off-host navigation attempts:", off if off else "none")
    out("finished", datetime.datetime.now(datetime.timezone.utc).isoformat())
