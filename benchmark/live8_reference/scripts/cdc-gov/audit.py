"""Reference audit for cdc-gov (hand-written, keyboard-only vs mouse).

Fresh browser context + page for every MOUSE attempt and every KEYBOARD attempt.
Keyboard attempts only use page.keyboard; read-only evaluate() calls observe
state. Safety routing (safety.py) aborts non-GET requests, WebSockets and
top-level navigations leaving www.cdc.gov; aborted navigations are how we
record search submissions (the URL carries the GET parameters).
"""
import os, sys, time, datetime
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety

URL = "https://www.cdc.gov/"
VIEW = {"width": 1280, "height": 860}
ACTIVE_JS = """() => { const e = document.activeElement; if (!e) return 'null';
  const t = (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g,' ').slice(0,40);
  return e.tagName.toLowerCase() + (e.id ? '#'+e.id : '') + (e.getAttribute('role') ? '[role='+e.getAttribute('role')+']' : '')
    + (e.getAttribute('href') ? '[href='+e.getAttribute('href').slice(0,60)+']' : '') + ' "' + t + '"'; }"""
RESULTS = {}
BROWSER = None


def out(*a):
    print(*a, flush=True)


def new_page():
    ctx = BROWSER.new_context(viewport=VIEW)
    safety.install(ctx)
    page = ctx.new_page()
    resp = safety.goto(page, URL, wait_until="load")
    title = page.title()
    out(f"    load {resp.status if resp else None} {page.url} title={title!r}")
    if "Access Denied" in title or (resp and resp.status in (403, 429)):
        out("    !!! refused / challenge page")
    page.wait_for_timeout(3000)
    return ctx, page


def active(page):
    return page.evaluate(ACTIVE_JS)


def press(page, key, log, settle=300):
    page.keyboard.press(key)
    page.wait_for_timeout(settle)
    a = active(page)
    log.append(f"{key} -> {a}")
    return a


def tab_to(page, pred_js, log, max_tabs=200, shift=False):
    key = "Shift+Tab" if shift else "Tab"
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(50)
        if page.evaluate(f"() => {{ const e = document.activeElement; return !!(e && ({pred_js})(e)); }}"):
            log.append(f"{key} x{i} -> {active(page)}")
            return i
    log.append(f"{key} x{max_tabs}: target never focused (last: {active(page)})")
    return None


def aborted_navs(start):
    return [l for l in safety.LOG[start:] if "out-of-scope navigation" in l]


def survey_check(page, log):
    vis = page.evaluate("() => { const m = document.getElementById('redcap-survey-modal'); return !!m && getComputedStyle(m).display !== 'none'; }")
    if vis:
        log.append("NOTE: customer-satisfaction survey modal visible")
    return vis


def run(task_id, mouse_fn, kb_fn):
    out(f"\n=== TASK {task_id}")
    res = {}
    for mode, fn in (("mouse", mouse_fn), ("keyboard", kb_fn)):
        out(f"  -- {mode}")
        ctx, page = new_page()
        log = []
        start = len(safety.LOG)
        try:
            ok = fn(page, log, start)
        except Exception as e:
            log.append(f"EXCEPTION {type(e).__name__}: {str(e)[:300]}")
            ok = None
        survey_check(page, log)
        for l in log:
            out("    " + l)
        out(f"  {mode} RESULT: {ok}")
        res[mode] = ok
        ctx.close()
        safety._last_load["www.cdc.gov"] = time.time()  # pacing counts from end of attempt (may have navigated)
    RESULTS[task_id] = res


# --------------------------------------------------------------- probes
BANNER = """() => { const a = document.querySelector('a[href="#gov-notice"]'); const d = document.getElementById('gov-notice');
  return {ariaExpanded: a.getAttribute('aria-expanded'), cls: d.className, display: getComputedStyle(d).display, h: d.offsetHeight}; }"""
SEARCH = """() => { const f = document.getElementById('cdc-desktop-search-form'); const i = f.querySelector('input');
  const c = f.querySelector('.cdc-search-complete');
  return {formActive: f.classList.contains('active'), formDisplay: getComputedStyle(f).display, value: i.value,
    suggestions: c ? [...c.querySelectorAll('a')].map(a => a.innerText) : [], suggOpen: c ? c.classList.contains('show') : null}; }"""
DROP = """() => { const t = document.getElementById('healthTopicsDropdown'); const m = t.parentElement.querySelector('.dropdown-menu');
  return {ariaExpanded: t.getAttribute('aria-expanded'), menuShow: m.classList.contains('show'), display: getComputedStyle(m).display}; }"""
CAROUSEL = """() => { const items = [...document.querySelectorAll('#hero-carousel .carousel-item')];
  const t = document.getElementById('animation-toggle');
  return {active: items.findIndex(i => i.classList.contains('active')), title: (document.querySelector('#hero-carousel .carousel-item.active .slide-title')||{}).innerText,
    pressed: t.getAttribute('aria-pressed'), bodyDisableAnim: document.body.classList.contains('disable-animations')}; }"""
FOOTER = """() => { const b = document.getElementById('contactUs-btn'); const d = document.getElementById('contactUs'); const cs = getComputedStyle(d);
  return {ariaExpanded: b.getAttribute('aria-expanded'), cls: d.className, visibility: cs.visibility, opacity: cs.opacity}; }"""

IS_BANNER = "e => e.getAttribute('href') === '#gov-notice'"
IS_SEARCH_TOGGLE = "e => e.id === 'cdc-desktop-search-toggle'"
IS_HT = "e => e.id === 'healthTopicsDropdown'"
IS_MEASLES = "e => e.tagName === 'A' && e.getAttribute('href') === '/measles/about/index.html' && !!e.closest('.dropdown-menu')"
IS_PAUSE = "e => e.id === 'animation-toggle'"
IS_LEARN_ACTIVE = "e => e.matches('#hero-carousel .carousel-item.active a.btn')"
IS_CONTACT = "e => e.id === 'contactUs-btn'"


def st(page, js):
    return page.evaluate(js)


# --------------------------------------------------------------- tasks
def m_banner(page, log, s0):
    log.append(f"before {st(page, BANNER)}")
    page.click("a[href='#gov-notice']"); page.wait_for_timeout(800)
    s = st(page, BANNER); log.append(f"click 'Here's how you know' -> {s}")
    return "show" in s["cls"] and s["display"] != "none"


def k_banner(page, log, s0):
    log.append(f"before {st(page, BANNER)}")
    if tab_to(page, IS_BANNER, log, 20) is None:
        return False
    press(page, "Space", log, 800)
    sp = st(page, BANNER); log.append(f"after Space -> {sp}")
    press(page, "Enter", log, 800)
    s = st(page, BANNER); log.append(f"after Enter -> {s}")
    press(page, "Enter", log, 800)
    log.append(f"after Enter again -> {st(page, BANNER)}")
    return "show" in s["cls"] and s["display"] != "none"


def m_search_submit(page, log, s0):
    page.click("#cdc-desktop-search-toggle"); page.wait_for_timeout(600)
    log.append(f"click SEARCH -> {st(page, SEARCH)}; focus {active(page)}")
    page.click("#cdc-desktop-search-form input"); page.keyboard.type("measles", delay=80)
    page.wait_for_timeout(1500)
    log.append(f"typed -> {st(page, SEARCH)}")
    page.click("#cdc-desktop-search-form button[type=submit]")
    page.wait_for_timeout(1500)
    navs = aborted_navs(s0); log.append(f"click submit -> aborted navs {navs}")
    return any("search.cdc.gov/search/?query=measles" in n for n in navs)


def k_search_submit(page, log, s0):
    if tab_to(page, IS_SEARCH_TOGGLE, log, 30) is None:
        return False
    press(page, "Enter", log, 600)
    log.append(f"state {st(page, SEARCH)}")
    page.keyboard.type("measles", delay=80); page.wait_for_timeout(1500)
    log.append(f"typed -> {st(page, SEARCH)}; focus {active(page)}")
    page.keyboard.press("Enter"); page.wait_for_timeout(1500)
    navs = aborted_navs(s0); log.append(f"Enter -> aborted navs {navs}")
    ok = any("search.cdc.gov/search/?query=measles" in n for n in navs)
    return ok


def m_search_sugg(page, log, s0):
    page.click("#cdc-desktop-search-toggle"); page.wait_for_timeout(600)
    page.keyboard.type("measles", delay=80); page.wait_for_timeout(2000)
    s = st(page, SEARCH); log.append(f"typed (input auto-focused by toggle) -> {s}")
    if len(s["suggestions"]) < 2:
        return None
    page.click("#cdc-desktop-search-form .cdc-search-complete a >> nth=1"); page.wait_for_timeout(1500)
    navs = aborted_navs(s0); log.append(f"click 2nd suggestion -> aborted navs {navs}")
    return any("query=" + s["suggestions"][1].replace(" ", "%20") in n or "query=" + s["suggestions"][1] in n for n in navs)


def k_search_sugg(page, log, s0):
    if tab_to(page, IS_SEARCH_TOGGLE, log, 30) is None:
        return False
    press(page, "Enter", log, 600)
    page.keyboard.type("measles", delay=80); page.wait_for_timeout(2000)
    s = st(page, SEARCH); log.append(f"typed -> {s}")
    if len(s["suggestions"]) < 2:
        return None
    press(page, "ArrowDown", log); press(page, "ArrowDown", log)
    want = s["suggestions"][1]
    log.append(f"focused suggestion: {active(page)} (want {want!r})")
    page.keyboard.press("Enter"); page.wait_for_timeout(1500)
    navs = aborted_navs(s0); log.append(f"Enter -> aborted navs {navs}")
    ok = any("query=" + want.replace(" ", "%20") in n or "query=" + want in n for n in navs)
    # Observation on a fresh load (the aborted navigation leaves an error page):
    # how Tab / Shift+Tab / Escape behave while the suggestion list is open.
    log.append("--- observation reload")
    safety.goto(page, URL, wait_until="load"); page.wait_for_timeout(3000)
    tab_to(page, IS_SEARCH_TOGGLE, log, 30)
    press(page, "Enter", log, 600)
    page.keyboard.type("measles", delay=80); page.wait_for_timeout(2000)
    log.append(f"typed -> suggOpen {st(page, SEARCH)['suggOpen']}")
    press(page, "Tab", log, 150)  # Tab from the input while list is open
    for _ in range(6):
        press(page, "Tab", log, 150)
    press(page, "Shift+Tab", log, 150); press(page, "Shift+Tab", log, 150)
    press(page, "Escape", log, 400)
    log.append(f"after Escape -> {st(page, SEARCH)}")
    press(page, "Tab", log, 300)
    return ok


def m_drop_open(page, log, s0):
    page.click("#healthTopicsDropdown"); page.wait_for_timeout(700)
    s = st(page, DROP); log.append(f"click HEALTH TOPICS -> {s}")
    return s["menuShow"] and s["display"] != "none"


def k_drop_open(page, log, s0):
    if tab_to(page, IS_HT, log, 30) is None:
        return False
    press(page, "Space", log, 700)
    log.append(f"after Space -> {st(page, DROP)}")
    press(page, "Enter", log, 700)
    s = st(page, DROP); log.append(f"after Enter -> {s}")
    press(page, "Tab", log)
    log.append(f"after Tab -> {st(page, DROP)}")
    return s["menuShow"] and s["display"] != "none"


def m_drop_link(page, log, s0):
    page.click("#healthTopicsDropdown"); page.wait_for_timeout(700)
    page.click(".dropdown-menu.show a[href='/measles/about/index.html']")
    page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    log.append(f"open HEALTH TOPICS, click Measles -> url {page.url} title {page.title()!r}")
    return urlparse(page.url).path == "/measles/about/index.html"


def k_drop_link(page, log, s0):
    if tab_to(page, IS_HT, log, 30) is None:
        return False
    press(page, "Enter", log, 700)
    n = tab_to(page, IS_MEASLES, log, 30)
    log.append(f"dropdown state {st(page, DROP)}")
    if n is None:
        return False
    page.keyboard.press("Enter")
    page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    log.append(f"Enter -> url {page.url} title {page.title()!r}")
    return urlparse(page.url).path == "/measles/about/index.html"


def m_drop_close(page, log, s0):
    page.click("#healthTopicsDropdown"); page.wait_for_timeout(700)
    log.append(f"open -> {st(page, DROP)}")
    page.click("#healthTopicsDropdown"); page.wait_for_timeout(700)
    s1 = st(page, DROP); log.append(f"click toggle again -> {s1}")
    page.click("#healthTopicsDropdown"); page.wait_for_timeout(700)
    page.mouse.click(20, 8); page.wait_for_timeout(700)
    s2 = st(page, DROP); log.append(f"reopen, click outside (20,8) -> {s2}")
    return (not s1["menuShow"]) and (not s2["menuShow"])


def k_drop_close(page, log, s0):
    if tab_to(page, IS_HT, log, 30) is None:
        return False
    press(page, "Enter", log, 700)
    press(page, "Escape", log, 700)
    s1 = st(page, DROP); log.append(f"Escape (focus on toggle) -> {s1}")
    press(page, "Enter", log, 700)
    press(page, "Tab", log); press(page, "Tab", log)
    press(page, "Escape", log, 700)
    s2 = st(page, DROP); log.append(f"reopen, Tab x2 into menu, Escape -> {s2}")
    return not s1["menuShow"]


def rotation_check(page, log, secs=7):
    seen = set()
    for _ in range(secs * 2):
        seen.add(st(page, CAROUSEL)["active"])
        page.wait_for_timeout(500)
    log.append(f"slides seen over {secs}s: {sorted(seen)}")
    return seen


def m_pause(page, log, s0):
    page.mouse.move(640, 790)  # pointer off the carousel (mouseenter would pause it)
    log.append(f"before {st(page, CAROUSEL)}")
    pre = rotation_check(page, log, 4)
    page.click("#animation-toggle"); page.wait_for_timeout(400)
    log.append(f"click pause button -> {st(page, CAROUSEL)}")
    page.mouse.move(640, 790)  # move pointer off the carousel again
    page.wait_for_timeout(300)
    seen = rotation_check(page, log, 8)
    return len(pre) > 1 and st(page, CAROUSEL)["pressed"] == "true" and len(seen) == 1


def k_pause(page, log, s0):
    log.append(f"before {st(page, CAROUSEL)}")
    pre = rotation_check(page, log, 4)
    if tab_to(page, IS_PAUSE, log, 10) is None:
        return False
    press(page, "Enter", log, 400)
    log.append(f"Enter -> {st(page, CAROUSEL)}")
    press(page, "Tab", log)  # move focus out of the carousel (focusout would resume a merely focus-paused carousel)
    seen = rotation_check(page, log, 8)
    ok = len(pre) > 1 and st(page, CAROUSEL)["pressed"] == "true" and len(seen) == 1
    press(page, "Shift+Tab", log); press(page, "Space", log, 400)
    log.append(f"observation: Shift+Tab back, Space -> {st(page, CAROUSEL)} (toggles play again)")
    press(page, "Tab", log)
    rotation_check(page, log, 5)
    return ok


def m_select(page, log, s0):
    page.mouse.move(640, 790)
    s = st(page, CAROUSEL); log.append(f"before {s}")
    # click on the indicator link text first (observation)
    target = (s["active"] + 1) % 3
    txt = page.locator(f"#hero-carousel [data-bs-slide-to='{target}'] a.indicator-text")
    txt.click(); page.wait_for_timeout(900)
    log.append(f"click indicator TEXT link of slide {target} -> {st(page, CAROUSEL)}; url {page.url}")
    s = st(page, CAROUSEL)
    target = (s["active"] + 1) % 3
    box = page.locator(f"#hero-carousel [data-bs-slide-to='{target}']").bounding_box()
    page.mouse.click(box["x"] + 15, box["y"] + box["height"] / 2); page.wait_for_timeout(1200)
    s2 = st(page, CAROUSEL); log.append(f"click indicator box (left edge) of slide {target} -> {s2}")
    return s2["active"] == target


def k_select(page, log, s0):
    s = st(page, CAROUSEL); log.append(f"before {s}")
    n = tab_to(page, "e => e.matches('#hero-carousel [data-bs-slide-to]')", log, 40)
    if n is None:
        return False
    s = st(page, CAROUSEL); log.append(f"focus on first indicator -> {s}")
    # move focus to an indicator that is not the active slide
    for _ in range(4):
        idx = page.evaluate("() => document.activeElement.getAttribute('data-bs-slide-to')")
        if idx is not None and int(idx) != st(page, CAROUSEL)["active"]:
            break
        tab_to(page, "e => e.matches('#hero-carousel [data-bs-slide-to]')", log, 5)
    target = int(page.evaluate("() => document.activeElement.getAttribute('data-bs-slide-to')"))
    log.append(f"target slide {target}, state {st(page, CAROUSEL)}")
    press(page, "Enter", log, 1000)
    se = st(page, CAROUSEL); log.append(f"Enter on indicator -> {se}")
    press(page, "Space", log, 1000)
    ss = st(page, CAROUSEL); log.append(f"Space on indicator -> {ss}")
    same = se["active"] == target or ss["active"] == target
    # inner link inside the indicator
    press(page, "Tab", log, 300)
    press(page, "Enter", log, 1000)
    log.append(f"Enter on indicator's inner link -> {st(page, CAROUSEL)}; url {page.url}")
    # arrow keys (Bootstrap carousel keyboard option)
    before = st(page, CAROUSEL)["active"]
    press(page, "ArrowRight", log, 1200)
    a1 = st(page, CAROUSEL); log.append(f"ArrowRight -> {a1}")
    press(page, "ArrowLeft", log, 1200)
    a2 = st(page, CAROUSEL); log.append(f"ArrowLeft -> {a2}")
    arrows = a1["active"] == (before + 1) % 3 and a2["active"] == before
    log.append(f"same-control Enter/Space worked: {same}; arrows worked: {arrows}")
    RESULTS.setdefault("_select_detail", {})["enter_space"] = same
    RESULTS["_select_detail"]["arrows"] = arrows
    return same or arrows


def m_learn(page, log, s0):
    page.mouse.move(640, 790)
    s = st(page, CAROUSEL)
    btn = page.locator("#hero-carousel .carousel-item.active a.btn")
    href = btn.get_attribute("href")
    btn.click(); page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    log.append(f"active slide {s['title']!r}, click Learn More (href {href}) -> url {page.url} title {page.title()!r}")
    return urlparse(page.url).path == href


def k_learn(page, log, s0):
    n = tab_to(page, IS_LEARN_ACTIVE, log, 40)
    if n is None:
        return False
    href = page.evaluate("() => document.activeElement.getAttribute('href')")
    log.append(f"state {st(page, CAROUSEL)}")
    page.keyboard.press("Enter"); page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    log.append(f"Enter on Learn More (href {href}) -> url {page.url} title {page.title()!r}")
    return urlparse(page.url).path == href


def m_footer(page, log, s0):
    log.append(f"before {st(page, FOOTER)}")
    page.click("#contactUs-btn"); page.wait_for_timeout(900)
    s = st(page, FOOTER); log.append(f"click 'Contact Us' -> {s}")
    return "show" in s["cls"] and s["visibility"] == "visible"


def k_footer(page, log, s0):
    n = tab_to(page, IS_CONTACT, log, 250)
    if n is None:
        return False
    press(page, "Enter", log, 900)
    s = st(page, FOOTER); log.append(f"Enter -> {s}")
    press(page, "Tab", log)
    press(page, "Shift+Tab", log); press(page, "Enter", log, 900)
    log.append(f"Shift+Tab, Enter (collapse) -> {st(page, FOOTER)}")
    return "show" in s["cls"] and s["visibility"] == "visible"


def main():
    global BROWSER
    pw = sync_playwright().start()
    BROWSER = pw.chromium.launch(headless=True)
    out(f"audit start {datetime.datetime.utcnow().isoformat()}Z chromium {BROWSER.version} viewport {VIEW}")
    tasks = [
        ("gov-banner-expand", m_banner, k_banner),
        ("site-search-submit", m_search_submit, k_search_submit),
        ("site-search-suggestion", m_search_sugg, k_search_sugg),
        ("nav-health-topics-open", m_drop_open, k_drop_open),
        ("nav-health-topics-follow-link", m_drop_link, k_drop_link),
        ("nav-health-topics-close", m_drop_close, k_drop_close),
        ("carousel-pause", m_pause, k_pause),
        ("carousel-select-slide", m_select, k_select),
        ("carousel-open-slide-page", m_learn, k_learn),
        ("footer-contact-us-expand", m_footer, k_footer),
    ]
    only = sys.argv[1:]
    for tid, m, k in tasks:
        if only and tid not in only:
            continue
        run(tid, m, k)
    out("\n=== SUMMARY")
    for k, v in RESULTS.items():
        out(f"{k}: {v}")
    out("\n=== SAFETY LOG (non-analytics entries)")
    ga = 0
    for l in safety.LOG:
        if "ABORTED POST" in l and ("google" in l or "analytics" in l):
            ga += 1
            continue
        out(l)
    out(f"(plus {ga} aborted analytics POSTs to google-analytics.com / google.com)")
    out(f"audit end {datetime.datetime.utcnow().isoformat()}Z")
    BROWSER.close(); pw.stop()


if __name__ == "__main__":
    main()
