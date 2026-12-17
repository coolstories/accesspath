"""Independent keyboard/mouse audit of https://www.canada.ca/en.html (scope: www.canada.ca, prefix /).

Each task runs twice on a fresh browser context: once with real mouse actions, once with
keys only (no mouse, no element.focus()/click() via script). document.activeElement is
read (read-only) after key presses to record where focus is.
"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HOST, PREFIX, START = "www.canada.ca", "/", "https://www.canada.ca/en.html"
OUT = {}


def P(*a):
    print(*a, flush=True)


def fresh(browser, wait_menu=True):
    ctx = safety.new_context(browser, HOST, PREFIX)
    page = ctx.new_page()
    page.goto(START, wait_until="load", timeout=60000)
    if wait_menu:
        try:
            page.wait_for_selector("#mainMenuBtn", state="attached", timeout=20000)
        except Exception:
            print("   (menu did not finish initialising within 20s)")
    page.wait_for_timeout(1500)
    return ctx, page


def tab_until(page, js_pred, maxn=60, key="Tab"):
    """Press Tab until js_pred(document.activeElement) is true. Returns number of presses or None."""
    for i in range(1, maxn + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(80)
        if page.evaluate(f"(() => {{ const a = document.activeElement; return !!({js_pred}); }})()"):
            return i
    return None


def press(page, key, log, wait=400):
    page.keyboard.press(key)
    page.wait_for_timeout(wait)
    a = safety.active(page)
    log.append(f"{key} -> focus {a}")
    return a


def menu_state(page):
    return page.evaluate("""() => {
      const b = document.querySelector('nav.gcweb-menu > button');
      const ul = b.nextElementSibling;
      const r = ul.getBoundingClientRect();
      const ben = [...document.querySelectorAll('nav.gcweb-menu a[aria-haspopup]')].find(a => a.textContent.trim() === 'Benefits');
      let sub = null;
      if (ben) { const s = document.getElementById(ben.getAttribute('aria-controls')); const sr = s.getBoundingClientRect();
        sub = {expanded: ben.getAttribute('aria-expanded'), visible: sr.width > 0 && sr.height > 0 && getComputedStyle(s).visibility !== 'hidden' && getComputedStyle(s).display !== 'none'}; }
      return {button_expanded: b.getAttribute('aria-expanded'), menu_visible: r.width > 0 && r.height > 0 && getComputedStyle(ul).display !== 'none' && getComputedStyle(ul).visibility !== 'hidden', benefits_submenu: sub};
    }""")


def run(browser, name, fn, wait_menu=True):
    P(f"\n===== {name} =====")
    ctx, page = fresh(browser, wait_menu)
    log = []
    try:
        res = fn(page, log)
    except Exception as e:
        res = {"error": repr(e)[:400]}
    for l in log:
        P("  ", l)
    P("  RESULT:", json.dumps(res))
    OUT[name] = {"log": log, "result": res}
    ctx.close()


# ---------------- site search ----------------
def results_info(page, resp):
    body = page.evaluate("document.body ? document.body.innerText.trim().replace(/\\s+/g,' ').slice(0,200) : ''")
    return {"url": page.url, "status": resp.status if resp else None, "title": page.title(), "body_start": body}

def search_mouse(page, log):
    page.locator("#wb-srch-q").click()
    page.keyboard.type("passport", delay=60)
    page.wait_for_timeout(800)
    with page.expect_navigation(timeout=30000) as nav:
        page.locator("#wb-srch-sub").click()
    page.wait_for_timeout(1500)
    log.append(f"clicked search box, typed 'passport', clicked Search button -> {page.url}")
    return results_info(page, nav.value)


def search_kb(page, log):
    n = tab_until(page, "a.id === 'wb-srch-q'")
    log.append(f"Tab x{n} -> focus {safety.active(page)}")
    page.keyboard.type("passport", delay=60)
    page.wait_for_timeout(800)
    with page.expect_navigation(timeout=30000) as nav:
        page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    log.append(f"typed 'passport', Enter -> {page.url}")
    return results_info(page, nav.value)


def search_kb_button(page, log):
    n = tab_until(page, "a.id === 'wb-srch-q'")
    page.keyboard.type("passport", delay=60)
    page.wait_for_timeout(800)
    press(page, "Tab", log, 200)
    with page.expect_navigation(timeout=30000):
        page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    log.append(f"Tab x{n} to search box, typed 'passport', Tab to Search button, Enter -> {page.url}")
    return {"url": page.url}


# ---------------- search suggestions ----------------
def sugg_mouse(page, log):
    page.locator("#wb-srch-q").click()
    page.keyboard.type("passport", delay=120)
    page.wait_for_timeout(3000)
    st = page.evaluate("""() => { const l = document.getElementById('suggestions'); return {hidden: l.hidden, items: l.children.length, expanded: document.getElementById('wb-srch-q').getAttribute('aria-expanded')}; }""")
    log.append(f"clicked search box, typed 'passport', waited 3s -> listbox {st}")
    return st


def sugg_kb(page, log):
    n = tab_until(page, "a.id === 'wb-srch-q'")
    page.keyboard.type("passport", delay=120)
    page.wait_for_timeout(3000)
    press(page, "ArrowDown", log)
    st = page.evaluate("""() => { const l = document.getElementById('suggestions'); return {hidden: l.hidden, items: l.children.length, expanded: document.getElementById('wb-srch-q').getAttribute('aria-expanded'), activedesc: document.getElementById('wb-srch-q').getAttribute('aria-activedescendant')}; }""")
    log.append(f"Tab x{n} to search box, typed 'passport', waited 3s, ArrowDown -> listbox {st}")
    return st


# ---------------- main menu ----------------
def menu_open_mouse(page, log):
    page.locator("nav.gcweb-menu > button").click()
    page.wait_for_timeout(2500)
    st = menu_state(page)
    log.append(f"clicked MENU button -> {st}")
    return st


def to_menu_button(page, log):
    n = tab_until(page, "a.tagName === 'BUTTON' && a.parentElement.classList.contains('gcweb-menu')")
    log.append(f"Tab x{n} -> focus {safety.active(page)}")
    return n


def menu_open_kb(page, log):
    to_menu_button(page, log)
    press(page, "Enter", log, 2500)
    st = menu_state(page)
    log.append(f"after Enter: {st}")
    return st


def menu_open_kb_space(page, log):
    to_menu_button(page, log)
    press(page, "Space", log, 2500)
    st = menu_state(page)
    log.append(f"after Space: {st}")
    return st


def menu_sub_mouse(page, log):
    page.locator("nav.gcweb-menu > button").click()
    page.wait_for_timeout(2500)
    page.locator("nav.gcweb-menu a[aria-haspopup]", has_text="Benefits").first.hover()
    page.wait_for_timeout(1200)
    st = menu_state(page)
    log.append(f"clicked MENU, hovered 'Benefits' -> {st}")
    return st


def menu_sub_kb(page, log):
    to_menu_button(page, log)
    press(page, "Enter", log, 2500)
    for _ in range(6):
        a = press(page, "ArrowDown", log, 500)
        if '"Benefits"' in a:
            break
    st = menu_state(page)
    log.append(f"focus on Benefits: {st}")
    press(page, "ArrowRight", log, 500)
    st2 = menu_state(page)
    log.append(f"after ArrowRight: {st2}")
    return {"on_benefits": st, "after_right": st2, "focus": safety.active(page)}


def menu_link_mouse(page, log):
    page.locator("nav.gcweb-menu > button").click()
    page.wait_for_timeout(2500)
    page.locator("nav.gcweb-menu a[aria-haspopup]", has_text="Benefits").first.hover()
    page.wait_for_timeout(1200)
    link = page.locator("#gc-mnu-benny a[role=menuitem]", has_text="Canadian Dental Care Plan (CDCP)")
    with page.expect_navigation(timeout=30000):
        link.click()
    page.wait_for_timeout(1000)
    log.append(f"MENU click, hover Benefits, click 'Canadian Dental Care Plan (CDCP)' -> {page.url} ({page.title()})")
    return {"url": page.url, "title": page.title()}


def menu_link_kb(page, log):
    to_menu_button(page, log)
    press(page, "Enter", log, 2500)
    for _ in range(6):
        a = press(page, "ArrowDown", log, 500)
        if '"Benefits"' in a:
            break
    press(page, "ArrowRight", log, 500)
    for _ in range(8):
        a = press(page, "ArrowDown", log, 300)
        if "Dental Care Plan (CDCP)" in a:
            break
    try:
        with page.expect_navigation(timeout=15000):
            page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        log.append(f"Enter -> {page.url} ({page.title()})")
    except Exception as e:
        log.append(f"Enter -> no navigation ({e.__class__.__name__}); url {page.url}")
    return {"url": page.url, "title": page.title()}


def menu_close_mouse(page, log):
    btn = page.locator("nav.gcweb-menu > button")
    btn.click()
    page.wait_for_timeout(2500)
    log.append(f"click MENU -> {menu_state(page)}")
    btn.click()
    page.wait_for_timeout(800)
    st = menu_state(page)
    log.append(f"click MENU again -> {st}")
    # also clicking elsewhere on the page
    btn.click(); page.wait_for_timeout(1500)
    page.mouse.click(1000, 700); page.wait_for_timeout(800)
    st2 = menu_state(page)
    log.append(f"reopen, then click empty page area (1000,700) -> {st2}")
    return {"after_button": st, "after_outside": st2}


def menu_close_kb(page, log):
    to_menu_button(page, log)
    press(page, "Enter", log, 2500)
    press(page, "ArrowDown", log, 500)
    a1 = press(page, "Escape", log, 500)
    s1 = menu_state(page)
    log.append(f"after 1st Escape: {s1}")
    a2 = press(page, "Escape", log, 500)
    s2 = menu_state(page)
    log.append(f"after 2nd Escape: {s2}")
    return {"after_esc1": s1, "after_esc2": s2, "focus": a2}


def menu_close_kb_toggle(page, log):
    to_menu_button(page, log)
    press(page, "Enter", log, 2500)
    press(page, "Shift+Tab", log, 400)
    s = menu_state(page)
    log.append(f"(alt) Shift+Tab out of menu: {s}")
    return s


def menu_early_kb(page, log):
    """Keyboard user who opens MENU immediately after the load event, before the lazily
    fetched site menu (sitemenu-v2-en.html) has replaced the fallback list."""
    inited = page.evaluate("!!document.getElementById('mainMenuBtn')")
    log.append(f"menu initialised at start: {inited}")
    to_menu_button(page, log)
    press(page, "Enter", log, 300)
    for k in range(10):
        page.wait_for_timeout(500)
        a = safety.active(page)
        if a.startswith("body"):
            log.append(f"+{(k+1)*0.5:.1f}s focus dropped to {a} (menu list replaced by ajax); menu {menu_state(page)}")
            break
    press(page, "ArrowDown", log, 300)
    press(page, "Shift+Tab", log, 300)
    press(page, "Enter", log, 500)
    press(page, "Enter", log, 800)
    press(page, "ArrowDown", log, 300)
    return {"final_focus": safety.active(page), "menu": menu_state(page)}


# ---------------- plain links ----------------
def link_mouse_factory(selector, desc):
    def f(page, log):
        loc = page.locator(selector).first
        loc.scroll_into_view_if_needed()
        with page.expect_navigation(timeout=30000):
            loc.click()
        page.wait_for_timeout(800)
        log.append(f"clicked {desc} -> {page.url} ({page.title()})")
        return {"url": page.url, "title": page.title()}
    return f


def link_kb_factory(js_pred, desc):
    def f(page, log):
        n = tab_until(page, js_pred, maxn=80)
        log.append(f"Tab x{n} -> focus {safety.active(page)}")
        if n is None:
            return {"reached": False}
        with page.expect_navigation(timeout=30000):
            page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        log.append(f"Enter on {desc} -> {page.url} ({page.title()})")
        return {"url": page.url, "title": page.title(), "tabs": n}
    return f


def main():
    P("audit start", datetime.datetime.utcnow().isoformat() + "Z")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        P("chromium", browser.version)
        run(browser, "search/mouse", search_mouse)
        run(browser, "search/keyboard", search_kb)
        run(browser, "search/keyboard-button", search_kb_button)
        run(browser, "suggestions/mouse", sugg_mouse)
        run(browser, "suggestions/keyboard", sugg_kb)
        run(browser, "menu-open/mouse", menu_open_mouse)
        run(browser, "menu-open/keyboard-enter", menu_open_kb)
        run(browser, "menu-open/keyboard-space", menu_open_kb_space)
        run(browser, "menu-open/keyboard-early-race", menu_early_kb, wait_menu=False)
        run(browser, "menu-submenu/mouse", menu_sub_mouse)
        run(browser, "menu-submenu/keyboard", menu_sub_kb)
        run(browser, "menu-link/mouse", menu_link_mouse)
        run(browser, "menu-link/keyboard", menu_link_kb)
        run(browser, "menu-close/mouse", menu_close_mouse)
        run(browser, "menu-close/keyboard-escape", menu_close_kb)
        run(browser, "menu-close/keyboard-shifttab", menu_close_kb_toggle)
        run(browser, "language/mouse", link_mouse_factory("a[href='/fr.html']", "'Français'"))
        run(browser, "language/keyboard", link_kb_factory("a.getAttribute('href') === '/fr.html'", "'Français'"))
        run(browser, "signin/mouse", link_mouse_factory("#wb-so a", "'Sign in' button"))
        run(browser, "signin/keyboard", link_kb_factory("a.closest('#wb-so') !== null", "'Sign in' button"))
        run(browser, "most-requested/mouse", link_mouse_factory("main a:text-is('Get a passport')", "'Get a passport'"))
        run(browser, "most-requested/keyboard", link_kb_factory("a.tagName === 'A' && a.textContent.trim() === 'Get a passport'", "'Get a passport'"))
        browser.close()
    P("\nSAFETY LOG:")
    for l in safety.LOG:
        P("  ", l)
    P("audit end", datetime.datetime.utcnow().isoformat() + "Z")


if __name__ == "__main__":
    main()
