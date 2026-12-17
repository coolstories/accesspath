"""Reference audit of https://www.loc.gov/ : mouse and keyboard-only runs per task.

Each run uses a fresh browser context (common.Session): POST/PUT/PATCH/DELETE and WebSockets aborted,
top-level navigations to another host aborted and recorded. The year-end donation modal that opens on
load is dismissed the way the given user would: mouse clicks its Close (x) button, keyboard Tabs to Close
and presses Enter.
Usage: python audit.py [task ...]
"""
import sys
import time
from playwright.sync_api import sync_playwright
from common import Session, make_logger, focus, fstr, tab_until, center

HOME = "https://www.loc.gov/"
log = make_logger("audit.log" if len(sys.argv) < 2 else f"audit_{'_'.join(sys.argv[1:])}.log")


def modal_state(p):
    return p.evaluate("""() => { const m = document.getElementById('campaign-modal');
        if (!m) return 'absent'; const r = m.getBoundingClientRect();
        return (m.classList.contains('show') && r.width > 0) ? 'shown' : 'hidden'; }""")


def wait_modal(p):
    for _ in range(20):
        if modal_state(p) == 'shown':
            return True
        time.sleep(0.4)
    return False


def dismiss_mouse(s):
    p = s.page
    if wait_modal(p):
        x, y = center(p, p.locator("#campaign-modal-button-close"))
        p.mouse.move(x, y); p.mouse.click(x, y); time.sleep(0.8)
        log(f"  donation modal: clicked Close (x) at ({x:.0f},{y:.0f}) -> {modal_state(p)}")
    else:
        log(f"  donation modal not shown ({modal_state(p)})")


def dismiss_keyboard(s):
    p = s.page
    if wait_modal(p):
        log(f"  donation modal shown; initial focus: {fstr(focus(p))}")
        n = tab_until(p, lambda f: f.get('id') == 'campaign-modal-button-close', log, max_tabs=5)
        p.keyboard.press("Enter"); time.sleep(0.8)
        log(f"  Tab x{n} to Close, Enter -> modal {modal_state(p)}; focus now {fstr(focus(p))}")
        return n
    log(f"  donation modal not shown ({modal_state(p)})")
    return 0


def page_outcome(p):
    time.sleep(3)
    h1 = p.evaluate("(document.querySelector('h1')||{}).innerText")
    return f"url={p.url} title={p.title()!r} h1={h1!r}"


# ---------------------------------------------------------------- search tasks
def search_mouse(fmt_label, query):
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_mouse(s)
        if fmt_label != "Everything":
            x, y = center(p, p.locator("#searchFormat"))
            p.mouse.click(x, y); time.sleep(0.4)
            # the native <select> popup is not part of the page in headless Chromium; picking the option
            # from the popup is stood in for by select_option (the mouse click above opened/focused it).
            p.locator("#searchFormat").select_option(label=fmt_label)
            p.mouse.click(5, 5)  # close the popup by clicking elsewhere (top-left page edge)
        log(f"  format value: {p.eval_on_selector('#searchFormat', 'e => e.value')!r} ({p.eval_on_selector('#searchFormat', 'e => e.options[e.selectedIndex].text')})")
        x, y = center(p, p.locator("#search"))
        p.mouse.click(x, y); p.keyboard.type(query)
        log(f"  clicked search field, typed {query!r}; field value {p.input_value('#search')!r}")
        x, y = center(p, p.locator("button.header-search-button"))
        with p.expect_navigation(timeout=45000):
            p.mouse.click(x, y)
        log(f"  clicked Search button -> {page_outcome(p)}")
        log(f"  aborted={[(m, u[:90]) for m, u in s.aborted]} nav_aborted={s.nav_aborted}")
        s.close()


def search_keyboard(fmt_label, query):
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_keyboard(s)
        n = tab_until(p, lambda f: f.get('id') == 'searchFormat', log, max_tabs=20)
        log(f"  reached format select after {n} Tabs")
        if fmt_label != "Everything":
            p.keyboard.type(fmt_label[:3]); time.sleep(0.6)  # type-ahead on the focused, closed select
            log(f"  typed {fmt_label[:3]!r} -> value {p.eval_on_selector('#searchFormat', 'e => e.value')!r} ({p.eval_on_selector('#searchFormat', 'e => e.options[e.selectedIndex].text')}); focus {fstr(focus(p))}")
        p.keyboard.press("Tab"); time.sleep(0.2)
        log(f"  Tab: {fstr(focus(p))}")
        p.keyboard.type(query)
        log(f"  typed {query!r}; field value {p.input_value('#search')!r}; format {p.eval_on_selector('#searchFormat', 'e => e.value')!r}")
        try:
            with p.expect_navigation(timeout=45000):
                p.keyboard.press("Enter")
        except Exception as e:
            log(f"  no navigation after Enter: {e}")
        log(f"  Enter -> {page_outcome(p)}")
        log(f"  aborted={[(m, u[:90]) for m, u in s.aborted]} nav_aborted={s.nav_aborted}")
        s.close()


# ---------------------------------------------------------------- featured carousel
CAR_JS = """() => { const c = document.getElementById('rotating-featured-banner');
  const a = c.querySelector('.splide__slide.is-active');
  const t = a ? (a.querySelector('[data-title]')||{}).dataset : null;
  const cap = a ? (a.innerText||'').trim().replace(/\\s+/g,' ').slice(0,70) : null;
  const tog = c.querySelector('.splide__toggle');
  return (a ? a.getAttribute('aria-label') : '?') + ' | ' + (t && t.title ? t.title : cap) + ' | autoplay-toggle=' + tog.getAttribute('aria-label'); }"""


def carousel_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_mouse(s)
        log(f"  before: {p.evaluate(CAR_JS)}")
        nxt = p.locator("#rotating-featured-banner .splide__arrow--next")
        prv = p.locator("#rotating-featured-banner .splide__arrow--prev")
        for i in range(2):
            x, y = center(p, nxt); p.mouse.move(x, y); p.mouse.click(x, y); time.sleep(1.0)
            log(f"  click Next ({x:.0f},{y:.0f}) -> {p.evaluate(CAR_JS)}")
        x, y = center(p, prv); p.mouse.move(x, y); p.mouse.click(x, y); time.sleep(1.0)
        log(f"  click Previous ({x:.0f},{y:.0f}) [label {prv.get_attribute('aria-label')!r}] -> {p.evaluate(CAR_JS)}")
        log(f"  nav_aborted={s.nav_aborted}")
        s.close()


def carousel_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_keyboard(s)
        log(f"  before: {p.evaluate(CAR_JS)}")
        n = tab_until(p, lambda f: f.get('name') == 'Next slide', log, max_tabs=20)
        log(f"  reached Next after {n} Tabs; carousel: {p.evaluate(CAR_JS)}")
        for i in range(2):
            p.keyboard.press("Enter"); time.sleep(1.0)
            log(f"  Enter on Next -> {p.evaluate(CAR_JS)}; focus {fstr(focus(p))}")
        p.keyboard.press("Space"); time.sleep(1.0)
        log(f"  Space on Next -> {p.evaluate(CAR_JS)}")
        p.keyboard.press("Shift+Tab"); time.sleep(0.2)
        log(f"  Shift+Tab: {fstr(focus(p))}")
        p.keyboard.press("Enter"); time.sleep(1.0)
        log(f"  Enter on Previous -> {p.evaluate(CAR_JS)}")
        # the carousel's own arrow keys
        p.keyboard.press("ArrowRight"); time.sleep(1.0)
        log(f"  ArrowRight (focus on Previous button) -> {p.evaluate(CAR_JS)}")
        p.keyboard.press("ArrowLeft"); time.sleep(1.0)
        log(f"  ArrowLeft -> {p.evaluate(CAR_JS)}")
        # visible slide link is focusable?
        p.keyboard.press("Tab"); p.keyboard.press("Tab"); time.sleep(0.3)
        log(f"  Tab Tab: {fstr(focus(p))} | {p.evaluate(CAR_JS)}")
        # check focus visibility on the arrows
        log(f"  nav_aborted={s.nav_aborted}")
        s.close()


# ---------------------------------------------------------------- global menu
MENU_JS = """() => { const b = document.getElementById('header-dropdown-toggle'); const m = document.querySelector('.header-dropdown-menu');
   return 'aria-expanded=' + b.getAttribute('aria-expanded') + ' menu ' + (m.classList.contains('show') && m.getBoundingClientRect().height > 0 ? 'visible' : 'hidden'); }"""


def menu_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_mouse(s)
        x, y = center(p, p.locator("#header-dropdown-toggle"))
        p.mouse.move(x, y); p.mouse.click(x, y); time.sleep(0.8)
        log(f"  clicked Global Menu ({x:.0f},{y:.0f}) -> {p.evaluate(MENU_JS)}")
        link = p.locator(".header-dropdown-menu a.dropdown-item", has_text="Visit")
        x, y = center(p, link)
        with p.expect_navigation(timeout=45000):
            p.mouse.click(x, y)
        log(f"  clicked 'Visit' -> {page_outcome(p)}")
        log(f"  nav_aborted={s.nav_aborted}")
        s.close()


def menu_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_keyboard(s)
        n = tab_until(p, lambda f: f.get('id') == 'header-dropdown-toggle', log, max_tabs=20)
        log(f"  reached Global Menu after {n} Tabs: {p.evaluate(MENU_JS)}")
        p.keyboard.press("Enter"); time.sleep(0.6)
        log(f"  Enter -> {p.evaluate(MENU_JS)}; focus {fstr(focus(p))}")
        p.keyboard.press("Escape"); time.sleep(0.5)
        log(f"  Escape -> {p.evaluate(MENU_JS)}; focus {fstr(focus(p))}")
        p.keyboard.press("Space"); time.sleep(0.6)
        log(f"  Space -> {p.evaluate(MENU_JS)}; focus {fstr(focus(p))}")
        p.keyboard.press("ArrowDown"); time.sleep(0.3)
        log(f"  ArrowDown: {fstr(focus(p))}")
        p.keyboard.press("ArrowDown"); time.sleep(0.3)
        log(f"  ArrowDown: {fstr(focus(p))}")
        p.keyboard.press("ArrowDown"); time.sleep(0.3)
        log(f"  ArrowDown: {fstr(focus(p))}")
        if (focus(p) or {}).get('name') == 'Visit':
            with p.expect_navigation(timeout=45000):
                p.keyboard.press("Enter")
            log(f"  Enter on 'Visit' -> {page_outcome(p)}")
        log(f"  nav_aborted={s.nav_aborted}")
        s.close()


def menu_keyboard_tab():
    """Second keyboard path: Tab (not arrows) through the open menu."""
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_keyboard(s)
        n = tab_until(p, lambda f: f.get('id') == 'header-dropdown-toggle', log, max_tabs=20)
        p.keyboard.press("Enter"); time.sleep(0.6)
        log(f"  Tab x{n}, Enter -> {p.evaluate(MENU_JS)}")
        m = tab_until(p, lambda f: f.get('name') == 'Visit' or f.get('name') == 'Pause autoplay', log, max_tabs=6)
        log(f"  after {m} Tabs: {fstr(focus(p))}; {p.evaluate(MENU_JS)}")
        s.close()


# ---------------------------------------------------------------- free-to-use gallery: show more images
GAL_JS = """() => { const g = document.querySelector('.masonry-gallery-home');
  const items = [...g.querySelectorAll('.masonry-gallery-item')];
  const vis = items.filter(i => i.getBoundingClientRect().height > 0 && getComputedStyle(i).display !== 'none');
  const b = g.querySelector('.masonry-gallery-show-more-button');
  return {items: items.length, visible: vis.length, button: b ? (b.innerText.trim() + (b.getBoundingClientRect().height ? '' : ' (hidden)')) : null}; }"""


def gallery_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_mouse(s)
        log(f"  before: {p.evaluate(GAL_JS)}")
        b = p.locator(".masonry-gallery-show-more-button")
        x, y = center(p, b); p.mouse.click(x, y); time.sleep(1.5)
        log(f"  clicked 'Show More Images' -> {p.evaluate(GAL_JS)}; focus {fstr(focus(p))}")
        s.close()


def gallery_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_keyboard(s)
        log(f"  before: {p.evaluate(GAL_JS)}")
        n = tab_until(p, lambda f: f.get('name') == 'Show More Images', log, max_tabs=80)
        log(f"  reached 'Show More Images' after {n} Tabs")
        p.keyboard.press("Enter"); time.sleep(1.5)
        log(f"  Enter -> {p.evaluate(GAL_JS)}; focus {fstr(focus(p))}")
        p.keyboard.press("Tab"); time.sleep(0.2)
        log(f"  Tab: {fstr(focus(p))}")
        s.close()


# ---------------------------------------------------------------- featured video
VID_JS = """() => { const v = document.querySelector('video, audio'); if (!v) return 'no media element';
  return {tag: v.tagName, src: (v.currentSrc||v.src||'').slice(0,80), paused: v.paused, t: Math.round(v.currentTime*10)/10,
          mejs: !!document.querySelector('.mejs__container'), iframe: [...document.querySelectorAll('iframe')].map(f=>f.src.slice(0,60))}; }"""


def video_mouse():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_mouse(s)
        log(f"  before: {p.evaluate(VID_JS)}")
        b = p.locator(".mejs__overlay-button").first
        x, y = center(p, b); p.mouse.move(x, y); p.mouse.click(x, y); time.sleep(4)
        log(f"  clicked big Play overlay ({x:.0f},{y:.0f}) -> {p.evaluate(VID_JS)}")
        s.close()


def video_keyboard():
    with sync_playwright() as pw:
        s = Session(pw, log); p = s.page
        s.goto(HOME); dismiss_keyboard(s)
        log(f"  before: {p.evaluate(VID_JS)}")
        n = tab_until(p, lambda f: f.get('role') == 'application', log, max_tabs=40)
        log(f"  reached player container after {n} Tabs")
        p.keyboard.press("Tab"); time.sleep(0.2)
        log(f"  Tab: {fstr(focus(p))}")
        p.keyboard.press("Enter"); time.sleep(4)
        log(f"  Enter -> {p.evaluate(VID_JS)}; focus {fstr(focus(p))}")
        s.close()


TASKS = {
    "search-everything": [lambda: search_mouse("Everything", "Abraham Lincoln"), lambda: search_keyboard("Everything", "Abraham Lincoln")],
    "search-format": [lambda: search_mouse("Maps", "Chesapeake Bay"), lambda: search_keyboard("Maps", "Chesapeake Bay")],
    "carousel": [carousel_mouse, carousel_keyboard],
    "menu": [menu_mouse, menu_keyboard, menu_keyboard_tab],
    "gallery": [gallery_mouse, gallery_keyboard],
    "video": [video_mouse, video_keyboard],
}

if __name__ == "__main__":
    names = sys.argv[1:] or list(TASKS)
    for name in names:
        for fn in TASKS[name]:
            log(f"=== {name}: {getattr(fn, '__name__', '')} ===")
            try:
                fn()
            except Exception as e:
                log(f"  ERROR {type(e).__name__}: {str(e)[:300]}")
            time.sleep(2)
