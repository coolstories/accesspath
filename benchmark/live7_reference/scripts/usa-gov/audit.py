"""usa-gov reference audit (start page https://www.usa.gov/ plus pages one link away, host www.usa.gov).

Every attempt runs in a fresh browser context. No cookie/consent banner is shown on this site.
Keyboard runs use only page.keyboard (no mouse, no element.focus()/click() from script);
page.evaluate is used only to READ state.
"""
import sys, os, datetime
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety

START = "https://www.usa.gov/"

DESC = """() => { const e = document.activeElement; if (!e || e === document.body) return 'BODY'; const r = e.getBoundingClientRect();
  return `${e.tagName}${e.id?'#'+e.id:''}.${String(e.className).slice(0,30)} "${(e.innerText||e.getAttribute('aria-label')||e.value||'').trim().replace(/\\s+/g,' ').slice(0,40)}" href=${e.getAttribute('href')} rect=${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)}x${Math.round(r.height)}`; }"""

BANNER = """() => { const b=document.querySelector('button.usa-banner__button'); const c=document.getElementById('gov-banner-default'); const r=c.getBoundingClientRect();
  return {ariaExpanded: b.getAttribute('aria-expanded'), hiddenAttr: c.getAttribute('hidden'), contentHeight: Math.round(r.height), contentVisible: r.height>0 && getComputedStyle(c).display!=='none'}; }"""

PAGEINFO = """() => ({url: location.href, h1: (document.querySelector('h1')||{}).innerText, scrollY: Math.round(scrollY)})"""

OUT = []
def log(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s); print(s, flush=True)


def fresh(browser):
    ctx = safety.new_context(browser)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2500)
    overlays = page.evaluate("""() => [...document.querySelectorAll('[role=dialog],[aria-modal=true],[class*=QSI]')].filter(e=>e.getBoundingClientRect().height>0).map(e=>e.tagName+'.'+e.className).slice(0,5)""")
    if overlays:
        log("  [note] visible overlay/dialog elements on load:", overlays)
    return ctx, page


def tab_until(page, js_pred, maxn=80, key="Tab"):
    for n in range(1, maxn + 1):
        page.keyboard.press(key)
        if page.evaluate(f"() => {{ const e=document.activeElement; return !!(e && ({js_pred})); }}"):
            return n
    return None


def nav_entries(mark):
    return [l for l in safety.LOG[mark:] if "POST" not in l]


def task(tid):
    log(""); log("=" * 70); log("TASK", tid)


def follow_link(browser, tid, locator_css, pred, expect_path):
    task(tid)
    ctx, page = fresh(browser)
    loc = page.locator(locator_css).first
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    log("  [mouse] target box", box)
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    log("  [mouse] ->", page.evaluate(PAGEINFO))
    ctx.close()
    ctx, page = fresh(browser)
    n = tab_until(page, pred)
    log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}")
    page.keyboard.press("Enter")
    page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    info = page.evaluate(PAGEINFO)
    log("  [kbd] Enter ->", info, "path ok:", urlparse(info["url"]).path == expect_path)
    ctx.close()


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        log("browser", browser.version, "viewport 1280x860 headless chromium; started", datetime.datetime.utcnow().isoformat() + "Z")

        # ---------------- site search ----------------
        task("site-search")
        ctx, page = fresh(browser)
        page.locator("#search-field-small").click()
        page.keyboard.type("passport", delay=50)
        page.wait_for_timeout(1500)
        log("  [mouse] typed; suggestion list present:", page.evaluate("() => [...document.querySelectorAll('ul.ui-autocomplete,[role=listbox]')].filter(e=>e.getBoundingClientRect().height>0).length"))
        mark = len(safety.LOG)
        page.locator("#usagov_all_gov-desktop button[type=submit]").click()
        page.wait_for_timeout(2500)
        m = nav_entries(mark)
        log("  [mouse] click search button -> safety log", m)
        ctx.close()
        ctx, page = fresh(browser)
        n = tab_until(page, "e.id === 'search-field-small'")
        log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}")
        page.keyboard.type("passport", delay=50); page.wait_for_timeout(1000)
        mark = len(safety.LOG)
        page.keyboard.press("Enter"); page.wait_for_timeout(2500)
        k = nav_entries(mark)
        log("  [kbd] type 'passport', Enter -> safety log", k)
        ctx.close()
        ctx, page = fresh(browser)
        n = tab_until(page, "e.id === 'search-field-small'")
        page.keyboard.type("passport", delay=50); page.wait_for_timeout(800)
        page.keyboard.press("Tab")
        log(f"  [kbd alt] Tab x{n}, type, Tab -> {page.evaluate(DESC)}")
        mark = len(safety.LOG)
        page.keyboard.press("Enter"); page.wait_for_timeout(2500)
        k2 = nav_entries(mark)
        log("  [kbd alt] Enter on search button -> safety log", k2)
        ctx.close()
        def params(entries):
            for l in entries:
                if "search.usa.gov" in l:
                    u = l.split("navigation ", 1)[1]
                    return parse_qs(urlparse(u).query)
            return None
        log("  params mouse:", params(m), "| kbd Enter:", params(k), "| kbd button:", params(k2),
            "| identical:", params(m) == params(k) == params(k2))

        # ---------------- gov banner expand / collapse ----------------
        task("expand-gov-banner")
        ctx, page = fresh(browser)
        log("  [mouse] before", page.evaluate(BANNER))
        page.locator("button.usa-banner__button").click(); page.wait_for_timeout(600)
        log("  [mouse] click 'Here's how you know' ->", page.evaluate(BANNER))
        ctx.close()
        ctx, page = fresh(browser)
        n = tab_until(page, "e.matches('button.usa-banner__button')")
        log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}")
        page.keyboard.press("Enter"); page.wait_for_timeout(600)
        log("  [kbd] Enter ->", page.evaluate(BANNER))
        ctx.close()
        ctx, page = fresh(browser)
        n = tab_until(page, "e.matches('button.usa-banner__button')")
        page.keyboard.press("Space"); page.wait_for_timeout(600)
        log(f"  [kbd alt] Tab x{n}, Space ->", page.evaluate(BANNER))
        ctx.close()

        task("collapse-gov-banner")
        ctx, page = fresh(browser)
        btn = page.locator("button.usa-banner__button")
        btn.click(); page.wait_for_timeout(600)
        log("  [mouse] open ->", page.evaluate(BANNER))
        btn.click(); page.wait_for_timeout(600)
        log("  [mouse] click again ->", page.evaluate(BANNER))
        ctx.close()
        ctx, page = fresh(browser)
        n = tab_until(page, "e.matches('button.usa-banner__button')")
        page.keyboard.press("Enter"); page.wait_for_timeout(600)
        log(f"  [kbd] Tab x{n}, Enter ->", page.evaluate(BANNER))
        page.keyboard.press("Enter"); page.wait_for_timeout(600)
        log("  [kbd] Enter again ->", page.evaluate(BANNER), "focus", page.evaluate(DESC))
        page.keyboard.press("Space"); page.wait_for_timeout(600)
        log("  [kbd] Space ->", page.evaluate(BANNER))
        page.keyboard.press("Escape"); page.wait_for_timeout(600)
        log("  [kbd] Escape (while open) ->", page.evaluate(BANNER))
        ctx.close()

        # ---------------- links ----------------
        follow_link(browser, "main-nav-government-benefits", "nav.usa-nav a.usa-nav__link[href='/benefits']",
                    "e.matches('nav.usa-nav a.usa-nav__link') && e.getAttribute('href')==='/benefits'", "/benefits")
        follow_link(browser, "how-do-i-renew-passport", ".how-box a[href='/passport']",
                    "e.closest('.how-box') && e.getAttribute('href')==='/passport'", "/passport")
        follow_link(browser, "find-benefits-button", "a.benefits-link[href='/benefit-finder']",
                    "e.matches('a.benefits-link')", "/benefit-finder")
        follow_link(browser, "topic-card-disability-services", "main a[href='/disability-services']",
                    "e.closest('main') && e.getAttribute('href')==='/disability-services'", "/disability-services")

        # ---------------- in-page jump ----------------
        task("jump-to-all-topics")
        ctx, page = fresh(browser)
        loc = page.locator("main a[href='#all-topics-header']").first
        box = loc.bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2); page.wait_for_timeout(1500)
        log("  [mouse] click ->", page.evaluate(PAGEINFO), "target top",
            page.evaluate("Math.round(document.getElementById('all-topics-header').getBoundingClientRect().top)"))
        ctx.close()
        ctx, page = fresh(browser)
        n = tab_until(page, "e.closest('main') && e.getAttribute('href')==='#all-topics-header'")
        log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)}")
        page.keyboard.press("Enter"); page.wait_for_timeout(1500)
        log("  [kbd] Enter ->", page.evaluate(PAGEINFO), "target top",
            page.evaluate("Math.round(document.getElementById('all-topics-header').getBoundingClientRect().top)"))
        page.keyboard.press("Tab")
        log("  [kbd] next Tab ->", page.evaluate(DESC))
        ctx.close()

        # ---------------- back to top ----------------
        task("back-to-top")
        ctx, page = fresh(browser)
        page.mouse.move(640, 500)
        page.mouse.wheel(0, 2200); page.wait_for_timeout(1200)
        st = page.evaluate("""() => { const a=document.getElementById('back-to-top'); const r=a.getBoundingClientRect(); return {cls:a.className, x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height), scrollY: Math.round(scrollY)}; }""")
        log("  [mouse] scrolled ->", st)
        page.mouse.click(st["x"] + st["w"] / 2, st["y"] + st["h"] / 2); page.wait_for_timeout(1500)
        log("  [mouse] click Top ->", page.evaluate(PAGEINFO), "focus", page.evaluate(DESC))
        ctx.close()
        ctx, page = fresh(browser)
        n = tab_until(page, "e.id === 'back-to-top'", 120)
        st = page.evaluate("""() => { const a=document.getElementById('back-to-top'); const r=a.getBoundingClientRect(); return {cls:a.className, x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height), inViewport: r.x < innerWidth && r.right > 0, scrollY: Math.round(scrollY)}; }""")
        log(f"  [kbd] Tab x{n} -> {page.evaluate(DESC)} state {st}")
        page.keyboard.press("Enter"); page.wait_for_timeout(1500)
        log("  [kbd] Enter ->", page.evaluate(PAGEINFO))
        page.keyboard.press("Tab")
        log("  [kbd] next Tab ->", page.evaluate(DESC))
        ctx.close()
        ctx, page = fresh(browser)
        page.keyboard.press("End"); page.wait_for_timeout(1200)
        log("  [kbd alt] End ->", page.evaluate(PAGEINFO))
        page.keyboard.press("Home"); page.wait_for_timeout(1200)
        log("  [kbd alt] Home ->", page.evaluate(PAGEINFO))
        ctx.close()

        browser.close()
    log("")
    log("SAFETY LOG (non-analytics entries):")
    for l in safety.LOG:
        if "POST" not in l:
            log("  ", l)
    posts = [l for l in safety.LOG if "POST" in l]
    log(f"  aborted POST requests (analytics beacons) total: {len(posts)}; hosts:",
        sorted(set(l.split('/')[2] for l in posts)))


if __name__ == "__main__":
    run()
