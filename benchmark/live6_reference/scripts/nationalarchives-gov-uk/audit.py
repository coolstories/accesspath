"""Independent keyboard/mouse audit of https://www.nationalarchives.gov.uk/ (scope: same host, prefix /).

Each task runs twice on a fresh browser context: once with real mouse actions, once with
keys only (no mouse, no element.focus()/click() via script). The cookie banner is answered
"Reject cookies" in every run using the same modality as the run (mouse click / keyboard).
document.activeElement is read (read-only) after key presses to record focus.
"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HOST, PREFIX, START = "www.nationalarchives.gov.uk", "/", "https://www.nationalarchives.gov.uk/"
OUT = {}


def P(*a):
    print(*a, flush=True)


def fresh(browser, mode, log):
    ctx = safety.new_context(browser, HOST, PREFIX)
    page = ctx.new_page()
    try:
        resp = page.goto(START, wait_until="load", timeout=60000)
    except Exception as e:  # transient network error: retry once
        log.append(f"goto failed ({str(e)[:80]}), retrying once")
        resp = page.goto(START, wait_until="load", timeout=60000)
    page.wait_for_timeout(2000)
    log.append(f"loaded {START} status {resp.status}")
    if mode == "mouse":
        page.get_by_role("button", name="Reject cookies").click()
        page.wait_for_timeout(600)
        log.append("cookie banner: clicked 'Reject cookies'")
    else:
        n = tab_until(page, "a.tagName === 'BUTTON' && a.textContent.trim() === 'Reject cookies'", 10)
        page.keyboard.press("Enter")
        page.wait_for_timeout(600)
        log.append(f"cookie banner: Tab x{n} to 'Reject cookies', Enter -> focus {safety.active(page)}")
    return ctx, page


def tab_until(page, js_pred, maxn=80, key="Tab"):
    for i in range(1, maxn + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(60)
        if page.evaluate(f"(() => {{ const a = document.activeElement; return !!({js_pred}); }})()"):
            return i
    return None


def state(page, ctx):
    s = page.evaluate("""() => {
      const d = document.querySelector('.etna-global-alert__dismiss');
      const notice = document.querySelector('.tna-footer__theme-selector-notice');
      const cur = document.querySelector('.tna-footer__theme-selector-button[aria-current=true]');
      return {html_class: document.documentElement.className,
              alert_present: !!document.querySelector('.etna-global-alert'),
              dismiss_visible: !!d && !d.hidden && d.getBoundingClientRect().width > 0,
              theme_notice_hidden: notice ? notice.hidden : null,
              theme_aria_current: cur ? cur.value : null};
    }""")
    ck = {c["name"]: c["value"] for c in ctx.cookies()}
    s["cookie_preferences"] = ck.get("cookie_preferences")
    s["theme_cookie"] = ck.get("theme")
    s["dismissed_notifications"] = ck.get("dismissed_notifications")
    return s


def run(browser, name, mode, fn):
    P(f"\n===== {name} =====")
    log = []
    ctx, page = fresh(browser, mode, log)
    try:
        res = fn(page, ctx, log)
    except Exception as e:
        res = {"error": repr(e)[:400]}
    for l in log:
        P("  ", l)
    P("  RESULT:", json.dumps(res))
    OUT[name] = {"log": log, "result": res}
    ctx.close()


def nav_result(page, resp):
    body = page.evaluate("document.body ? document.body.innerText.trim().slice(0,120) : ''")
    return {"url": page.url, "status": resp.status if resp else None, "title": page.title(), "body_start": body}


# ---------------- site search ----------------
def search_mouse(page, ctx, log):
    with page.expect_navigation(timeout=30000) as nav:
        page.locator("a.tna-global-header__top-navigation-link[href='/search/']").click()
    page.wait_for_timeout(4000)
    r = nav_result(page, nav.value)
    r["forms"] = page.evaluate("document.querySelectorAll('form').length")
    log.append(f"clicked header 'Search' link -> {r}")
    return r


def search_kb(page, ctx, log):
    n = tab_until(page, "a.getAttribute('href') === '/search/'")
    log.append(f"Tab x{n} -> focus {safety.active(page)}")
    with page.expect_navigation(timeout=30000) as nav:
        page.keyboard.press("Enter")
    page.wait_for_timeout(4000)
    r = nav_result(page, nav.value)
    r["forms"] = page.evaluate("document.querySelectorAll('form').length")
    log.append(f"Enter -> {r}")
    return r


# ---------------- links ----------------
def link_mouse(selector, desc, pos=None):
    def f(page, ctx, log):
        loc = page.locator(selector).first
        loc.scroll_into_view_if_needed()
        with page.expect_navigation(timeout=30000) as nav:
            if pos:
                loc.click(position=pos)
            else:
                loc.click()
        page.wait_for_timeout(1000)
        r = nav_result(page, nav.value)
        log.append(f"clicked {desc} -> {r}")
        return r
    return f


def link_kb(js_pred, desc):
    def f(page, ctx, log):
        n = tab_until(page, js_pred)
        log.append(f"Tab x{n} -> focus {safety.active(page)}")
        if n is None:
            return {"reached": False}
        with page.expect_navigation(timeout=30000) as nav:
            page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        r = nav_result(page, nav.value)
        log.append(f"Enter on {desc} -> {r}")
        r["tabs"] = n
        return r
    return f



# ---------------- full-click card ----------------
def card_mouse(page, ctx, log):
    pic = page.locator("article.tna-card--full-click:has(a[href$='/whats-on/events/']) .tna-card__image")
    pic.scroll_into_view_if_needed()
    bb = pic.bounding_box()
    x, y = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
    hit = page.evaluate(f"(() => {{ const e = document.elementFromPoint({x}, {y}); return e.tagName + '.' + e.className; }})()")
    log.append(f"element under mouse at card image centre ({x:.0f},{y:.0f}): {hit}")
    with page.expect_navigation(timeout=30000) as nav:
        page.mouse.click(x, y)
    page.wait_for_timeout(1000)
    r = nav_result(page, nav.value)
    log.append(f"page.mouse.click on image of full-click card 'Events' -> {r}")
    return r

# ---------------- theme selector ----------------
def theme_mouse(page, ctx, log):
    log.append(f"before: {state(page, ctx)}")
    b = page.locator("button.tna-footer__theme-selector-button[value=dark]")
    b.scroll_into_view_if_needed()
    b.click()
    page.wait_for_timeout(600)
    s = state(page, ctx)
    log.append(f"clicked 'Dark theme' button (centre) -> {s}")
    return s


def theme_mouse_icon(page, ctx, log):
    b = page.locator("button.tna-footer__theme-selector-button[value=dark]")
    b.scroll_into_view_if_needed()
    page.locator("button.tna-footer__theme-selector-button[value=dark] svg").click()
    page.wait_for_timeout(600)
    s = state(page, ctx)
    log.append(f"(variant) clicked on the moon icon inside 'Dark theme' -> {s}")
    return s


def theme_kb(page, ctx, log):
    n = tab_until(page, "a.tagName === 'BUTTON' && a.value === 'dark'", 120)
    log.append(f"Tab x{n} -> focus {safety.active(page)}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(600)
    s = state(page, ctx)
    log.append(f"Enter -> {s}")
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Space")
    page.wait_for_timeout(600)
    s2 = state(page, ctx)
    log.append(f"Shift+Tab -> {safety.active(page)}, Space -> {s2}")
    return {"after_enter_on_dark": s, "after_space_on_light": s2}


# ---------------- enable settings cookies ----------------
def settings_mouse(page, ctx, log):
    log.append(f"before: {state(page, ctx)}")
    b = page.locator("button.tna-footer__theme-selector-enable-settings-cookies")
    b.scroll_into_view_if_needed()
    b.click()
    page.wait_for_timeout(800)
    s = state(page, ctx)
    log.append(f"clicked 'enable settings cookies' -> {s}")
    return s


def settings_kb(page, ctx, log):
    log.append(f"before: {state(page, ctx)}")
    n = tab_until(page, "a.classList.contains('tna-footer__theme-selector-enable-settings-cookies')", 120)
    log.append(f"Tab x{n} -> focus {safety.active(page)}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    s = state(page, ctx)
    log.append(f"Enter -> {s}; focus {safety.active(page)}")
    return s


# ---------------- dismiss notification ----------------
def dismiss_mouse(page, ctx, log):
    log.append(f"before: dismiss_visible {state(page, ctx)['dismiss_visible']}")
    b = page.locator("button.tna-footer__theme-selector-enable-settings-cookies")
    b.scroll_into_view_if_needed()
    b.click()
    page.wait_for_timeout(800)
    s0 = state(page, ctx)
    log.append(f"clicked 'enable settings cookies' -> dismiss_visible {s0['dismiss_visible']}, settings cookie {s0['cookie_preferences']}")
    page.mouse.wheel(0, -20000); page.wait_for_timeout(400)
    logo = page.locator("a.tna-global-header__logo")
    with page.expect_navigation(timeout=30000):
        logo.click()
    page.wait_for_timeout(1500)
    s1 = state(page, ctx)
    log.append(f"clicked header logo (home page reload) -> dismiss_visible {s1['dismiss_visible']}")
    page.locator(".etna-global-alert__dismiss").click()
    page.wait_for_timeout(800)
    s = state(page, ctx)
    log.append(f"clicked 'Dismiss notification' -> alert_present {s['alert_present']}, dismissed_notifications {s['dismissed_notifications']}")
    page.reload(wait_until="load"); page.wait_for_timeout(1500)
    s2 = state(page, ctx)
    log.append(f"after reload -> alert_present {s2['alert_present']}")
    return {"dismiss_visible_same_page": s0["dismiss_visible"], "dismiss_visible_after_reload": s1["dismiss_visible"],
            "after_dismiss": s, "after_reload_alert_present": s2["alert_present"]}


def dismiss_kb(page, ctx, log):
    n0 = tab_until(page, "a.tagName === 'BUTTON' && a.textContent.trim() === 'Dismiss notification'", 40)
    log.append(f"(initial check) tabbing 40x for 'Dismiss notification' before enabling settings: {'found at Tab x' + str(n0) if n0 else 'not reachable (button hidden)'}")
    n = tab_until(page, "a.classList.contains('tna-footer__theme-selector-enable-settings-cookies')", 120)
    log.append(f"Tab x{n} more -> focus {safety.active(page)}")
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    s0 = state(page, ctx)
    log.append(f"Enter on 'enable settings cookies' -> dismiss_visible {s0['dismiss_visible']}, settings cookie {s0['cookie_preferences']}; focus {safety.active(page)}")
    m0 = tab_until(page, "a.tagName === 'BUTTON' && a.textContent.trim() === 'Dismiss notification'", 120, key="Shift+Tab")
    log.append(f"Shift+Tab towards top looking for 'Dismiss notification' on the same page: {'found' if m0 else 'not found'}; focus now {safety.active(page)}")
    # other route: reload the home page via the header logo link, keyboard only
    k = tab_until(page, "a.classList.contains('tna-global-header__logo')", 120)
    log.append(f"Tab x{k} -> focus {safety.active(page)}")
    with page.expect_navigation(timeout=30000):
        page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    log.append(f"Enter on logo -> {page.url}; dismiss_visible {state(page, ctx)['dismiss_visible']}")
    m = tab_until(page, "a.tagName === 'BUTTON' && a.textContent.trim() === 'Dismiss notification'", 60)
    log.append(f"Tab x{m} -> focus {safety.active(page)}")
    if m is None:
        return {"reached": False, "state": state(page, ctx)}
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    s = state(page, ctx)
    log.append(f"Enter on 'Dismiss notification' -> alert_present {s['alert_present']}, dismissed_notifications {s['dismissed_notifications']}; focus {safety.active(page)}")
    page.keyboard.press("Tab"); page.wait_for_timeout(200)
    log.append(f"next Tab -> focus {safety.active(page)}")
    return {"dismiss_visible_same_page": s0["dismiss_visible"], "after_dismiss": s}


def main():
    P("audit start", datetime.datetime.utcnow().isoformat() + "Z")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        P("chromium", browser.version)
        run(browser, "search/mouse", "mouse", search_mouse)
        run(browser, "search/keyboard", "kb", search_kb)
        run(browser, "nav-visit/mouse", "mouse", link_mouse("a.tna-global-header__navigation-item-link[href='/visit/']", "primary nav 'Visit'"))
        run(browser, "nav-visit/keyboard", "kb", link_kb("a.classList.contains('tna-global-header__navigation-item-link') && a.getAttribute('href') === '/visit/'", "primary nav 'Visit'"))
        run(browser, "hero-cta/mouse", "mouse", link_mouse("a.tna-button[href='/help-with-your-research/']", "hero button 'Help with your research'"))
        run(browser, "hero-cta/keyboard", "kb", link_kb("a.classList.contains('tna-button') && a.getAttribute('href') === '/help-with-your-research/'", "hero button 'Help with your research'"))
        run(browser, "card/mouse", "mouse", card_mouse)
        run(browser, "card/keyboard", "kb", link_kb("a.classList.contains('tna-card__heading-link') && a.getAttribute('href').endsWith('/whats-on/events/')", "card heading link 'Events'"))
        run(browser, "theme/mouse", "mouse", theme_mouse)
        run(browser, "theme/mouse-icon", "mouse", theme_mouse_icon)
        run(browser, "theme/keyboard", "kb", theme_kb)
        run(browser, "settings/mouse", "mouse", settings_mouse)
        run(browser, "settings/keyboard", "kb", settings_kb)
        run(browser, "dismiss/mouse", "mouse", dismiss_mouse)
        run(browser, "dismiss/keyboard", "kb", dismiss_kb)
        browser.close()
    P("\nSAFETY LOG:")
    for l in safety.LOG:
        P("  ", l)
    P("audit end", datetime.datetime.utcnow().isoformat() + "Z")


if __name__ == "__main__":
    main()
