"""Reference audit for abs-gov-au (start https://www.abs.gov.au/).

Each attempt runs in a fresh browser context (fresh page, no cookies/localStorage).
MOUSE attempts use real mouse events (page.mouse / locator.click / hover / wheel).
KEYBOARD attempts use only page.keyboard (Tab, Shift+Tab, Enter, Space, arrows,
Escape, Home/End, typing). No element.focus()/click() from script; page.evaluate
is used only to READ state (document.activeElement, attributes, scroll positions).
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

START = "https://www.abs.gov.au/"
HERE = os.path.dirname(os.path.abspath(__file__))

AE_JS = """() => { let e=document.activeElement; if(!e) return 'null';
 if (e===document.body) return 'BODY';
 if (e.tagName==='IFRAME') return 'IFRAME#'+(e.id||'');
 const t=(e.getAttribute('aria-label')||e.innerText||e.value||e.getAttribute('placeholder')||'').trim().replace(/\\s+/g,' ').slice(0,45);
 return e.tagName+(e.id?('#'+e.id):'')+' "'+t+'"'+(e.getAttribute('href')?(' href='+e.getAttribute('href').slice(0,60)):''); }"""


def ae(pg):
    try:
        return pg.evaluate(AE_JS)
    except Exception as e:
        return f"<err {str(e)[:40]}>"


def open_page(b):
    ctx = safety.new_context(b)
    pg = ctx.new_page()
    pg.goto(START, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(3500)
    return ctx, pg


def tab_to(pg, pred_js, log, max_tabs=120, key="Tab", label=""):
    path = []
    for i in range(max_tabs):
        pg.keyboard.press(key)
        pg.wait_for_timeout(60)
        cur = ae(pg)
        path.append(cur)
        ok = pg.evaluate(f"() => {{ const e=document.activeElement; return !!e && ({pred_js})(e); }}")
        if ok:
            short = path if len(path) <= 6 else path[:3] + ["..."] + path[-3:]
            log(f"{key} x{i+1} to reach {label}: focus {cur}  (path: {short})")
            return True
    log(f"{key} x{max_tabs}: never reached {label}; last focus {path[-3:]}")
    return False


def run_task(b, name, fn):
    def log(m):
        print(f"  [{name}] {m}", flush=True)
    ctx = None
    try:
        n0 = len(safety.BLOCKED_NAVS)
        ctx, pg = open_page(b)
        fn(pg, log)
        new = safety.BLOCKED_NAVS[n0:]
        if new:
            log(f"aborted out-of-scope navigations during attempt: {new}")
    except Exception as e:
        log(f"EXCEPTION {type(e).__name__}: {str(e)[:300]}")
    finally:
        if ctx:
            ctx.close()


SEARCH_JS = """() => { const t=document.getElementById('search-placeholder-icon'); const c=document.getElementById('search-container');
  const i=document.getElementById('funnelback-search-query'); const r=c.getBoundingClientRect();
  return {toggleExpanded: t.getAttribute('aria-expanded'), regionDisplay: getComputedStyle(c).display, regionH: Math.round(r.height), inputVisible: i.getBoundingClientRect().width>0}; }"""

SUGG_JS = """() => { const i=document.getElementById('funnelback-search-query');
  const lb=document.getElementById(i.getAttribute('aria-controls'));
  const opts=[...document.querySelectorAll('.tt-suggestion, [role=option]')].filter(o=>o.getBoundingClientRect().width>0);
  return {value: i.value, ariaExpanded: i.getAttribute('aria-expanded'), activedescendant: i.getAttribute('aria-activedescendant'),
          listbox: lb ? lb.tagName+'.'+lb.className.slice(0,40) : null,
          options: opts.slice(0,6).map(o=>[o.tagName, o.id, (o.innerText||'').trim().slice(0,40), o.getAttribute('aria-selected'), o.className.slice(0,40)])}; }"""


# ---------------------------------------------------------------- tasks

def m_search_toggle(pg, log):
    log(f"before: {pg.evaluate(SEARCH_JS)}")
    pg.locator("#search-placeholder-icon").click()
    pg.wait_for_timeout(700)
    log(f"after mouse click on search icon: {pg.evaluate(SEARCH_JS)}; focus {ae(pg)}")
    pg.locator("#search-placeholder-icon").click()
    pg.wait_for_timeout(700)
    log(f"after second click (close icon): {pg.evaluate(SEARCH_JS)}")


def k_search_toggle(pg, log):
    log(f"before: {pg.evaluate(SEARCH_JS)}")
    tab_to(pg, "e=>e.id==='search-placeholder-icon'", log, label="search toggle")
    pg.keyboard.press("Space")
    pg.wait_for_timeout(700)
    log(f"after Space: {pg.evaluate(SEARCH_JS)}; focus {ae(pg)}; scrollY={pg.evaluate('scrollY')}")
    if pg.evaluate(SEARCH_JS)["toggleExpanded"] != "true":
        if not ae(pg).startswith("A#search-placeholder-icon"):
            tab_to(pg, "e=>e.id==='search-placeholder-icon'", log, key="Shift+Tab", label="search toggle again")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(700)
        log(f"after Enter: {pg.evaluate(SEARCH_JS)}; focus {ae(pg)}")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    log(f"after Escape: {pg.evaluate(SEARCH_JS)}; focus {ae(pg)}")
    if pg.evaluate(SEARCH_JS)["toggleExpanded"] == "true":
        tab_to(pg, "e=>e.id==='search-placeholder-icon'", log, key="Shift+Tab", label="search toggle (now 'Close')")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(700)
        log(f"after Enter on toggle: {pg.evaluate(SEARCH_JS)}; focus {ae(pg)}")


def m_search_submit(pg, log):
    pg.locator("#search-placeholder-icon").click()
    pg.wait_for_timeout(700)
    pg.locator("#funnelback-search-query").click()
    pg.keyboard.type("population", delay=40)
    pg.wait_for_timeout(1500)
    log(f"typed: {pg.evaluate(SUGG_JS)}")
    lbl = pg.locator("#funnelback-search-form label.form-submit")
    html = lbl.evaluate("e=>e.outerHTML.replace(/<svg.*?<\\/svg>/gs,'<svg/>').slice(0,300)")
    log(f"visible submit = magnifier icon inside {html}; box={lbl.bounding_box()}")
    lbl.click()
    pg.wait_for_timeout(2000)
    log(f"after mouse click on the magnifier submit icon: url={pg.url}")


def k_search_submit(pg, log):
    tab_to(pg, "e=>e.id==='search-placeholder-icon'", log, label="search toggle")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    log(f"after Enter: {pg.evaluate(SEARCH_JS)}; focus {ae(pg)}")
    if not ae(pg).startswith("INPUT#funnelback-search-query"):
        tab_to(pg, "e=>e.id==='funnelback-search-query'", log, label="search input")
    pg.keyboard.type("population", delay=40)
    pg.wait_for_timeout(1500)
    log(f"typed: {pg.evaluate(SUGG_JS)}")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(2000)
    log(f"Enter in search field -> url={pg.url}")


def k_search_submit_button(pg, log):
    tab_to(pg, "e=>e.id==='search-placeholder-icon'", log, label="search toggle")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    pg.keyboard.type("population", delay=40)
    pg.wait_for_timeout(1500)
    if tab_to(pg, "e=>e.form && e.form.id==='funnelback-search-form' && (e.type==='submit' || e.tagName==='BUTTON')", log, max_tabs=5, label="search submit control"):
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(2000)
        log(f"Enter on submit -> url={pg.url}")


def m_suggest(pg, log):
    sugg = []
    pg.on("response", lambda r: sugg.append((r.status, r.headers.get("cf-mitigated"), r.headers.get("access-control-allow-origin"), r.url[:110])) if "suggest.json" in r.url else None)
    pg.on("requestfailed", lambda r: sugg.append(("FAILED", r.failure, r.url[:110])) if "suggest.json" in r.url else None)
    pg.locator("#search-placeholder-icon").click()
    pg.wait_for_timeout(700)
    pg.locator("#funnelback-search-query").click()
    pg.keyboard.type("popul", delay=60)
    pg.wait_for_timeout(3000)
    st = pg.evaluate(SUGG_JS)
    log(f"typed 'popul': {st}")
    log(f"suggest.json traffic (GET to search.abs.gov.au): {sugg}")
    status_text = pg.evaluate("() => { const s=document.querySelector('.twitter-typeahead [role=status]'); return s && s.innerText; }")
    log(f"typeahead live-region text: {status_text!r}")
    pg.screenshot(path=os.path.join(HERE, "suggest_mouse.png"))
    if not st["options"]:
        log("no suggestion options rendered -> nothing for the mouse to pick")
        return
    opt = pg.locator(".tt-suggestion, [role=option]").filter(visible=True).first
    txt = opt.inner_text().strip()
    opt.hover()
    pg.wait_for_timeout(300)
    opt.click()
    pg.wait_for_timeout(2000)
    try:
        val = pg.evaluate("()=>{const i=document.getElementById('funnelback-search-query'); return i && i.value}")
    except Exception:
        val = "n/a"
    log(f"mouse clicked suggestion '{txt}' -> input value={val!r}; url={pg.url}")


def k_suggest(pg, log):
    tab_to(pg, "e=>e.id==='search-placeholder-icon'", log, label="search toggle")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    pg.keyboard.type("popul", delay=60)
    pg.wait_for_timeout(2500)
    log(f"typed 'popul': {pg.evaluate(SUGG_JS)}")
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(400)
    log(f"ArrowDown: {pg.evaluate(SUGG_JS)}; focus {ae(pg)}")
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(400)
    log(f"ArrowDown: {pg.evaluate(SUGG_JS)}; focus {ae(pg)}")
    pg.keyboard.press("ArrowUp")
    pg.wait_for_timeout(400)
    st = pg.evaluate(SUGG_JS)
    log(f"ArrowUp: {st}; focus {ae(pg)}")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(2000)
    log(f"Enter -> url={pg.url}")


def m_mainnav(pg, log):
    pg.locator("#main-menu a[href='/statistics']").click()
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(1000)
    log(f"clicked 'Statistics' -> url={pg.url} title={pg.title()[:60]}")


def k_mainnav(pg, log):
    if tab_to(pg, "e=>e.getAttribute('href')==='/statistics' && e.closest('#main-menu')", log, label="main nav 'Statistics'"):
        pg.keyboard.press("Enter")
        pg.wait_for_load_state("domcontentloaded")
        pg.wait_for_timeout(1000)
        log(f"Enter -> url={pg.url} title={pg.title()[:60]}")


def m_mainnav_hover(pg, log):
    """Check whether hovering a main-nav item opens any dropdown (it would be a menu task if so)."""
    before = pg.evaluate("() => [...document.querySelectorAll('header a')].filter(a=>a.getBoundingClientRect().width>0).length")
    for t in ["Statistics", "Census", "Participating in a survey", "About"]:
        pg.locator("#main-menu a", has_text=t).first.hover()
        pg.wait_for_timeout(600)
        after = pg.evaluate("() => [...document.querySelectorAll('header a')].filter(a=>a.getBoundingClientRect().width>0).length")
        log(f"hover '{t}': visible header links {before} -> {after}")


TABS_JS = """() => { const t=[...document.querySelectorAll('#quicktabs-homepage_release_calendar [role=tab], [id^=quicktabs-tab-homepage_release_calendar]')];
  const p1=document.getElementById('quicktabs-tabpage-homepage_release_calendar-1'), p0=document.getElementById('quicktabs-tabpage-homepage_release_calendar-0');
  return {tabs: t.map(x=>[x.innerText.trim(), x.getAttribute('aria-selected'), x.getAttribute('tabindex'), x.classList.contains('active')]),
          latestVisible: p0.getBoundingClientRect().height>0, futureVisible: p1.getBoundingClientRect().height>0, hash: location.hash}; }"""


def m_tabs(pg, log):
    log(f"before: {pg.evaluate(TABS_JS)}")
    pg.locator("#quicktabs-tab-homepage_release_calendar-1").click()
    pg.wait_for_timeout(1200)
    log(f"after clicking 'Future releases': {pg.evaluate(TABS_JS)}; url={pg.url}")
    pg.locator("#quicktabs-tab-homepage_release_calendar-0").click()
    pg.wait_for_timeout(800)
    log(f"after clicking 'Latest releases': {pg.evaluate(TABS_JS)}")


def k_tabs(pg, log):
    log(f"before: {pg.evaluate(TABS_JS)}")
    tab_to(pg, "e=>e.id==='quicktabs-tab-homepage_release_calendar-0'", log, label="'Latest releases' tab")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(200)
    log(f"one more Tab from the active tab goes to: {ae(pg)} (inactive tab has tabindex=-1)")
    pg.keyboard.press("Shift+Tab")
    pg.wait_for_timeout(200)
    log(f"Shift+Tab back: {ae(pg)}")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1200)
    log(f"ArrowRight: {pg.evaluate(TABS_JS)}; focus {ae(pg)}")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(800)
    log(f"ArrowLeft: {pg.evaluate(TABS_JS)}; focus {ae(pg)}")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(800)
    log(f"ArrowRight again: {pg.evaluate(TABS_JS)}; focus {ae(pg)}")
    if tab_to(pg, "e=>e.getAttribute('href')==='/release-calendar/future-releases'", log, max_tabs=15, label="'View more future releases' link inside Future panel"):
        log("Future releases panel content reachable by Tab")


def m_stat(pg, log):
    card = pg.locator("a.home-stat").first
    log(f"card: href={card.get_attribute('href')} text={card.inner_text().strip()[:60]!r}")
    card.click()
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(1000)
    log(f"clicked 'Population' stat card -> url={pg.url} title={pg.title()[:70]}")


def k_stat(pg, log):
    if tab_to(pg, "e=>e.classList.contains('home-stat')", log, label="first key-statistic card (Population)"):
        pg.keyboard.press("Enter")
        pg.wait_for_load_state("domcontentloaded")
        pg.wait_for_timeout(1000)
        log(f"Enter -> url={pg.url} title={pg.title()[:70]}")


BTT_JS = """() => { const b=document.getElementById('back-to-top'); const r=b.getBoundingClientRect();
  return {scrollY: Math.round(scrollY), display: getComputedStyle(b).display, box: [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)], html: b.outerHTML.replace(/<svg.*?<\\/svg>/gs,'').slice(0,200)}; }"""


def m_btt(pg, log):
    log(f"before: {pg.evaluate(BTT_JS)}")
    pg.mouse.move(640, 500)
    for _ in range(6):
        pg.mouse.wheel(0, 600)
        pg.wait_for_timeout(250)
    pg.wait_for_timeout(1000)
    log(f"after mouse-wheel scrolling: {pg.evaluate(BTT_JS)}")
    pg.locator("#back-to-top").click()
    pg.wait_for_timeout(1500)
    log(f"after clicking 'Back to top': {pg.evaluate(BTT_JS)}; url={pg.url}")


def k_btt(pg, log):
    log(f"before: {pg.evaluate(BTT_JS)}")
    for _ in range(3):
        pg.keyboard.press("PageDown")
        pg.wait_for_timeout(300)
    pg.wait_for_timeout(800)
    log(f"after PageDown x3: {pg.evaluate(BTT_JS)}; focus {ae(pg)}")
    if tab_to(pg, "e=>e.id==='back-to-top'", log, max_tabs=150, label="'Back to top' link"):
        st = pg.evaluate(BTT_JS)
        log(f"focused back-to-top: {st}")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(1500)
        log(f"Enter -> {pg.evaluate(BTT_JS)}; url={pg.url}; focus {ae(pg)}")


TASKS = [
    ("search-toggle-open-close", m_search_toggle, k_search_toggle),
    ("site-search-submit", m_search_submit, k_search_submit),
    ("search-suggestion-select", m_suggest, k_suggest),
    ("main-nav-link", m_mainnav, k_mainnav),
    ("release-calendar-tabs", m_tabs, k_tabs),
    ("key-statistic-card", m_stat, k_stat),
    ("back-to-top", m_btt, k_btt),
]
EXTRA = {
    "site-search-submit": [("kbd-route2-submit-button", k_search_submit_button)],
    "main-nav-link": [("mouse-hover-check", m_mainnav_hover)],
}

if __name__ == "__main__":
    only = sys.argv[1:]
    safety.QUIET["on"] = True
    print("run at", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        print("chromium", b.version)
        for name, mf, kf in TASKS:
            if only and name not in only:
                continue
            print(f"\n=== {name} : MOUSE", flush=True)
            run_task(b, name + "/mouse", mf)
            print(f"=== {name} : KEYBOARD", flush=True)
            run_task(b, name + "/kbd", kf)
            for sub, fn in EXTRA.get(name, []):
                print(f"=== {name} : {sub}", flush=True)
                run_task(b, name + "/" + sub, fn)
        b.close()
    print("\nsafety log (aborted requests, deduplicated by method+host+path):")
    from collections import Counter
    from urllib.parse import urlparse
    c = Counter()
    for l in safety.LOG:
        parts = l.split(" ")
        pu = urlparse(parts[-1])
        c[" ".join(parts[:-1]) + " " + (pu.netloc + pu.path)[:110]] += 1
    for k, v in c.most_common():
        print(f"   {v:3d} x {k}")
