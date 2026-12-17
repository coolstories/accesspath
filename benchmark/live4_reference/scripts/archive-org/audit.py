"""Independent keyboard-accessibility reference audit: archive.org

Run: /Users/nirvaangoel/Desktop/Hackathons/GenHacks/backend/.venv/bin/python audit.py | tee audit_output.txt
Every task runs (a) with the mouse and (b) with the keyboard only, each on a
fresh browser context created through safety.new_context (POST/PUT/PATCH/DELETE,
WebSockets and off-host top-level navigations are aborted and logged).
Keyboard runs never call element.focus()/click() from script; the only script
evaluation is read-only inspection of document.activeElement / DOM state.
"""
import sys, time, os, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import new_context, active, LOG
from playwright.sync_api import sync_playwright

HOST = "archive.org"
HOME = "https://archive.org/"
SEARCH = "https://archive.org/search?query=moon+landing"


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
        pg.wait_for_load_state("domcontentloaded", timeout=20000)
    except Exception:
        pass
    time.sleep(t)


def press(pg, key, note=""):
    pg.keyboard.press(key)
    time.sleep(0.35)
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


# deep (shadow-piercing) helpers for read-only inspection
DEEP = """
window.__deepAll = (sel) => { const res=[]; const walk=(r)=>{ r.querySelectorAll(sel).forEach(e=>res.push(e)); r.querySelectorAll('*').forEach(e=>{ if(e.shadowRoot) walk(e.shadowRoot); }); }; walk(document); return res; };
"""


def deep_count(pg, sel):
    pg.evaluate(DEEP)
    return pg.evaluate("(s) => window.__deepAll(s).length", sel)


def carousel_state(pg):
    pg.evaluate(DEEP)
    return pg.evaluate("""() => { const c = window.__deepAll('basic-carousel')[0]; if(!c) return null;
      const ul = c.shadowRoot.querySelector('.carousel-content');
      const btns = [...c.shadowRoot.querySelectorAll('button.carousel__btn')].map(b=>b.getAttribute('aria-label')+':'+(b.classList.contains('disabled')?'disabled':'enabled'));
      const slides=[...ul.querySelectorAll('li')].map(li=>{const r=li.getBoundingClientRect(); const u=ul.getBoundingClientRect(); return (r.left>=u.left-2 && r.right<=u.right+2)?1:0;});
      return {scrollLeft: Math.round(ul.scrollLeft), clientWidth: ul.clientWidth, scrollWidth: ul.scrollWidth, buttons: btns, fully_visible_slides: slides.map((v,i)=>v?i+1:null).filter(Boolean)}; }""")


def results_summary(pg, wait=20):
    n = 0
    for _ in range(wait):
        try:
            n = deep_count(pg, "tile-dispatcher")
        except Exception as e:
            n = f"err {e}"
        if isinstance(n, int) and n > 0:
            break
        time.sleep(1)
    return f"url={pg.url} title={pg.title()!r} result_tiles={n}"


# ---------------------------------------------------------------- tasks
def t1_search(b):
    out("\n=== T1 search-site: search the archive from the home-page search bar ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b)
    inp = pg.locator("home-page-hero-block ia-dropdown-search-bar input#text-input")
    inp.click()
    pg.keyboard.type("moon landing", delay=40)  # typing text is part of the task for both modalities
    pg.locator("home-page-hero-block ia-dropdown-search-bar button#search-button").click()
    settle(pg, 5)
    out("   outcome:", results_summary(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    tab_until(pg, "input#text-input")
    pg.keyboard.type("moon landing", delay=40)
    out("   typed 'moon landing'")
    press(pg, "Enter")
    settle(pg, 5)
    out("   outcome:", results_summary(pg))
    out("   variant: Tab to search button + Enter (fresh page)")
    ctx.close()
    ctx, pg = fresh(b)
    tab_until(pg, "input#text-input")
    pg.keyboard.type("moon landing", delay=40)
    press(pg, "Tab")
    if "clear-button" in active(pg):
        press(pg, "Tab")
    press(pg, "Enter")
    settle(pg, 5)
    out("   outcome:", results_summary(pg))
    ctx.close()


def dd_label(pg):
    pg.evaluate(DEEP)
    return pg.evaluate("""() => { const d = window.__deepAll('home-page-hero-block')[0].shadowRoot.querySelector('ia-dropdown-search-bar').shadowRoot.querySelector('ia-dropdown'); const sel = d.shadowRoot.querySelector('li.selected');
      const lab = d.querySelector('[slot=dropdown-label]'); return {selected: sel ? sel.innerText.trim() : null, label: lab ? lab.textContent.trim().replace(/\\s+/g,' ') : null, expanded: d.shadowRoot.querySelector('button.click-main').getAttribute('aria-expanded')}; }""")


def t2_category(b):
    out("\n=== T2 search-category: set the search category dropdown to 'Text Contents' and search ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b)
    pg.locator("home-page-hero-block ia-dropdown button.click-main").click()
    time.sleep(0.8)
    pg.locator("home-page-hero-block ia-dropdown li[role=menuitem] button", has_text="Text Contents").click()
    time.sleep(0.8)
    out("   dropdown state:", dd_label(pg))
    pg.locator("home-page-hero-block ia-dropdown-search-bar input#text-input").click()
    pg.keyboard.type("moon landing", delay=40)
    pg.locator("home-page-hero-block ia-dropdown-search-bar button#search-button").click()
    settle(pg, 5)
    out("   outcome:", results_summary(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    tab_until(pg, "Toggle search category")
    press(pg, "Enter", "(open)")
    out("   dropdown state:", dd_label(pg))
    out("   try arrow keys first:")
    press(pg, "ArrowDown")
    press(pg, "ArrowDown")
    out("   arrows did not move focus into the list if focus still on toggle; use Tab:")
    n = tab_until(pg, '"Text Contents"', maxn=6)
    press(pg, "Enter", "(choose)")
    out("   dropdown state:", dd_label(pg))
    # get to the search input
    if "input#text-input" not in active(pg):
        tab_until(pg, "input#text-input", maxn=20)
    pg.keyboard.type("moon landing", delay=40)
    out("   typed 'moon landing'")
    press(pg, "Enter")
    settle(pg, 5)
    out("   outcome:", results_summary(pg))
    ctx.close()
    out(" (b2) KEYBOARD: Escape behaviour check (fresh page)")
    ctx, pg = fresh(b)
    tab_until(pg, "Toggle search category")
    press(pg, "Space", "(open with Space)")
    out("   dropdown state:", dd_label(pg))
    press(pg, "Escape")
    out("   dropdown state:", dd_label(pg))
    ctx.close()


def t3_texts_menu(b):
    out("\n=== T3 texts-menu: open the TEXTS media menu in the top nav and go to 'American Libraries' ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b)
    pg.get_by_title("Expand texts menu").click()
    time.sleep(1.2)
    link = pg.locator("ia-topnav-media-subnav a[href='/details/americana']").locator("visible=true").first
    out("   visible 'American Libraries' links:", pg.locator("ia-topnav-media-subnav a[href='/details/americana']").locator("visible=true").count())
    link.click()
    settle(pg, 4)
    out("   outcome: url=", pg.url, "title=", pg.title())
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    tab_until(pg, "Expand texts menu")
    press(pg, "Enter", "(open menu)")
    out("   menu open?", pg.evaluate("() => document.querySelector('app-root').shadowRoot.querySelector('ia-topnav').shadowRoot.querySelector('ia-topnav-media-slider').getAttribute('tabindex')"), "(slider tabindex 1 = open)")
    out("   Tab from inside the open menu (documented behaviour check):")
    press(pg, "Tab")
    press(pg, "Shift+Tab")
    ctx.close()
    out("   fresh page, arrow keys inside the open menu:")
    ctx, pg = fresh(b)
    tab_until(pg, "Expand texts menu")
    press(pg, "Enter", "(open menu)")
    reached = False
    for i in range(12):
        press(pg, "ArrowDown")
        if "/details/americana" in active(pg):
            reached = True
            break
    press(pg, "Enter", "(follow link)")
    settle(pg, 4)
    out("   outcome: url=", pg.url, "title=", pg.title())
    ctx.close()


def t4_carousel(b):
    out("\n=== T4 onboarding-carousel: advance the 'New to the Archive?' carousel to see more cards ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b)
    out("   before:", carousel_state(pg))
    pg.locator("basic-carousel button[aria-label=Next]").click()
    time.sleep(1.5)
    out("   after Next click:", carousel_state(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b)
    out("   before:", carousel_state(pg))
    tab_until(pg, "[aria-label=Previous]")
    out("   state:", carousel_state(pg))
    press(pg, "Enter", "(Previous at start: expected no-op)")
    for i in range(5):
        press(pg, "Tab")
        out("     carousel:", carousel_state(pg))
    tab_until(pg, "[aria-label=Next]", maxn=10)
    out("   state at Next button:", carousel_state(pg))
    press(pg, "Enter", "(Next)")
    time.sleep(1)
    out("   state:", carousel_state(pg))
    out("   go back to Previous button by Shift+Tab and press Enter:")
    tab_until(pg, "[aria-label=Previous]", maxn=12, key="Shift+Tab")
    out("   state:", carousel_state(pg))
    press(pg, "Enter", "(Previous)")
    time.sleep(1.2)
    out("   state:", carousel_state(pg))
    press(pg, "Space", "(Previous again)")
    time.sleep(1.2)
    out("   state:", carousel_state(pg))
    ctx.close()
    out(" (b2) KEYBOARD: reach Next by Shift+Tab from the first Top Collections tile? (fresh page)")
    ctx, pg = fresh(b)
    tab_until(pg, "a.tile-link", maxn=80)
    out("   state:", carousel_state(pg))
    press(pg, "Shift+Tab")
    out("   state:", carousel_state(pg))
    ctx.close()


def facet_state(pg):
    pg.evaluate(DEEP)
    return pg.evaluate("""() => { const c = window.__deepAll('input[id="mediatype:texts-show-only"]')[0]; return c ? {checked: c.checked} : null; }""")


def t5_filter(b):
    out("\n=== T5 filter-results: on search results, filter to Media Type 'texts' ===")
    out(" (a) MOUSE")
    ctx, pg = fresh(b, SEARCH)
    out("   start:", results_summary(pg))
    pg.locator("input[id='mediatype:texts-show-only']").click()
    settle(pg, 5)
    out("   facet:", facet_state(pg))
    out("   outcome:", results_summary(pg))
    ctx.close()
    out(" (b) KEYBOARD")
    ctx, pg = fresh(b, SEARCH)
    tab_until(pg, "mediatype:texts-show-only", maxn=120)
    press(pg, "Space", "(toggle checkbox)")
    settle(pg, 5)
    out("   facet:", facet_state(pg))
    out("   outcome:", results_summary(pg))
    out("   focus after filter:", active(pg))
    ctx.close()


if __name__ == "__main__":
    out("archive.org keyboard reference audit, started", datetime.datetime.now(datetime.timezone.utc).isoformat())
    with sync_playwright() as p:
        b = p.chromium.launch()
        out("chromium", b.version, "viewport 1366x900, headless")
        for t in (t1_search, t2_category, t3_texts_menu, t4_carousel, t5_filter):
            try:
                t(b)
            except Exception as e:
                out(f"   !! task error: {type(e).__name__}: {e}")
        b.close()
    out("\nSAFETY LOG entries:", len(LOG))
    off = [l for l in LOG if "off-host" in l]
    out("off-host navigation attempts:", off if off else "none")
    out("finished", datetime.datetime.now(datetime.timezone.utc).isoformat())
