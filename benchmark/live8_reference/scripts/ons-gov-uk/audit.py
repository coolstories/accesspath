"""ons-gov-uk keyboard-only reference audit (hand-written Playwright).

Every attempt runs in a fresh browser context with safety routing (safety.py):
non-GET requests, websockets and out-of-scope top-level navigations are aborted
and logged. Page loads to www.ons.gov.uk are spaced >= 2.5 s apart.

Cookie banner: in every attempt "Reject additional cookies" is chosen first, with
the same modality as the attempt (mouse click for mouse attempts, Tab+Enter for
keyboard attempts). That choice is recorded but is not a task.

Mouse attempts use real pointer actions (locator.click / hover / page.mouse).
Keyboard attempts use only page.keyboard; state is only *read* with page.evaluate.
"""
import sys, os, json, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety as S
from playwright.sync_api import sync_playwright

START = "https://www.ons.gov.uk/"
RESULTS = {}


def rec(task, part, msg):
    RESULTS.setdefault(task, {}).setdefault(part, []).append(msg)
    S.log(f"{task} [{part}] {msg}")


class Fresh:
    def __init__(self, browser, task, mode):
        self.browser, self.task, self.mode = browser, task, mode

    def __enter__(self):
        self.ctx = self.browser.new_context(viewport=S.VIEWPORT)
        S.install(self.ctx)
        self.pg = pg = self.ctx.new_page()
        pg.on("response", lambda r: (r.request.is_navigation_request() and r.frame == pg.main_frame and r.url != START)
              and S.log(f"  main-frame navigation response {r.status} {r.url[:120]}"))
        st = S.goto(pg, START)
        S.log(f"loaded {START} status={st} title={pg.title()!r}")
        reject_cookies(pg, self.task, self.mode)
        return pg

    def __exit__(self, *a):
        self.ctx.close()


def banner(pg):
    return pg.evaluate("""() => { const f = document.querySelector('.js-cookies-banner-form');
        const inf = document.querySelector('.js-cookies-banner-inform'); const conf = document.querySelector('.js-cookies-banner-confirmation');
        return {inform_hidden: inf ? inf.classList.contains('hidden') : null, confirmation_shown: conf ? !conf.classList.contains('hidden') : null,
                cookie: document.cookie.includes("ons_cookie_policy") ? document.cookie.split('; ').filter(c => c.startsWith('ons_cookie_policy'))[0] : ''}; }""")


def reject_cookies(pg, task, mode):
    if mode == "mouse":
        pg.locator("button[data-action=reject]").click()
    else:
        tab_to(pg, "el => el.getAttribute('data-action') === 'reject'", task, mode + "-cookie", max_tabs=6)
        pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    rec(task, mode + "-cookie", f"cookie banner choice 'Reject additional cookies' -> {banner(pg)}")
    if mode != "mouse":
        # start the task from the top of the document: Shift+Tab back is not needed; record focus
        rec(task, mode + "-cookie", f"focus after cookie choice: {S.active(pg)}")


def tab_to(pg, js_pred, task, part, max_tabs=90, key="Tab"):
    for i in range(max_tabs):
        pg.keyboard.press(key)
        pg.wait_for_timeout(80)
        if pg.evaluate(f"() => {{ const el = document.activeElement; return !!el && ({js_pred})(el); }}"):
            rec(task, part, f"{key} x{i+1} -> focus {S.active(pg)}")
            return True
    rec(task, part, f"{key} x{max_tabs}: target never received focus (last: {S.active(pg)})")
    return False


def press(pg, key, task, part, wait=700):
    pg.keyboard.press(key)
    pg.wait_for_timeout(wait)
    try:
        foc = S.active(pg)
    except Exception:
        foc = "<page navigating>"
    rec(task, part, f"press {key} -> focus {foc} url {pg.url}")


def wait_url(pg, pred, timeout=12000):
    t0 = time.time()
    while time.time() - t0 < timeout / 1000:
        if pred(pg.url):
            try:
                pg.wait_for_load_state("domcontentloaded", timeout=10000)
            except Exception:
                pass
            pg.wait_for_timeout(800)
            return True
        pg.wait_for_timeout(250)
    return False


def h1(pg):
    try:
        return pg.evaluate("() => (document.querySelector('h1')||{}).innerText || ''").strip()[:80]
    except Exception as e:
        return f"<h1 read failed {e}>"


# ---------------------------------------------------------------- tasks
def search_results(pg):
    return pg.evaluate("""() => ({title: document.title, q: (document.querySelector('input[name=q]')||{}).value,
        results: document.querySelectorAll('.search__results__item, ul.search__results li, [class*=search-results] li, .ons-document-list__item').length})""")


def t_site_search(b):
    T = "site-search"
    with Fresh(b, T, "mouse") as pg:
        pg.locator("#nav-search").click()
        pg.keyboard.type("inflation", delay=50)
        pg.locator("#nav-search-submit").click()
        ok = wait_url(pg, lambda u: "/search" in u)
        rec(T, "mouse", f"typed 'inflation', clicked Search button -> url {pg.url} ok={ok} {search_results(pg)} h1='{h1(pg)}'")
    with Fresh(b, T, "keyboard") as pg:
        tab_to(pg, "el => el.id === 'nav-search'", T, "keyboard")
        pg.keyboard.type("inflation", delay=50)
        press(pg, "Enter", T, "keyboard", wait=300)
        ok = wait_url(pg, lambda u: "/search" in u)
        rec(T, "keyboard", f"after Enter in field -> url {pg.url} ok={ok} {search_results(pg)} h1='{h1(pg)}'")
    with Fresh(b, T, "keyboard-button") as pg:
        tab_to(pg, "el => el.id === 'nav-search'", T, "keyboard-button")
        pg.keyboard.type("inflation", delay=50)
        tab_to(pg, "el => el.id === 'nav-search-submit'", T, "keyboard-button", max_tabs=2)
        press(pg, "Enter", T, "keyboard-button", wait=300)
        ok = wait_url(pg, lambda u: "/search" in u)
        rec(T, "keyboard-button", f"after Enter on Search button -> url {pg.url} ok={ok} {search_results(pg)}")


NAV = "#nav-primary > li.js-expandable:nth-of-type(3)"  # Economy (Home, Business, Economy)


def nav_state(pg):
    return pg.evaluate(f"""() => {{ const li = document.querySelector('{NAV}'); const a = li.querySelector('a.primary-nav__link');
        const ul = li.querySelector('.primary-nav__child-list'); const r = ul.getBoundingClientRect(); const cs = getComputedStyle(ul);
        const gdp = li.querySelector('a[href="/economy/grossdomesticproductgdp"]'); const gr = gdp.getBoundingClientRect();
        return {{label: a.innerText.trim(), expanded: a.getAttribute('aria-expanded'), li_class: li.className.trim(),
                 submenu_visible: r.height > 0 && r.width > 0 && cs.display !== 'none' && cs.visibility !== 'hidden' && cs.opacity !== '0',
                 gdp_link_visible: gr.height > 0 && gr.width > 0 && getComputedStyle(gdp).visibility !== 'hidden'}}; }}""")


def t_nav_submenu(b):
    T = "primary-nav-submenu"
    with Fresh(b, T, "mouse") as pg:
        rec(T, "mouse", f"initial {nav_state(pg)}")
        pg.locator(NAV + " > a.primary-nav__link").hover()
        pg.wait_for_timeout(800)
        rec(T, "mouse", f"after hover on Economy {nav_state(pg)}")
        pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "nav_hover.png"))
        pg.locator(NAV + " a[href='/economy/grossdomesticproductgdp']").click()
        ok = wait_url(pg, lambda u: u.endswith("/economy/grossdomesticproductgdp"))
        rec(T, "mouse", f"clicked 'Gross Domestic Product (GDP)' -> url {pg.url} ok={ok} h1='{h1(pg)}'")
    with Fresh(b, T, "keyboard") as pg:
        tab_to(pg, "el => el.matches('" + NAV + " > a.primary-nav__link')", T, "keyboard")
        pg.wait_for_timeout(400)
        rec(T, "keyboard", f"on focus {nav_state(pg)}")
        pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "nav_focus.png"))
        press(pg, "Tab", T, "keyboard", wait=300)
        rec(T, "keyboard", f"Tab from Economy goes to the next top-level item (child links have tabindex=-1): {nav_state(pg)}")
        press(pg, "Shift+Tab", T, "keyboard", wait=300)
        press(pg, "ArrowDown", T, "keyboard", wait=400)
        rec(T, "keyboard", f"after ArrowDown {nav_state(pg)}")
        for i in range(3):
            press(pg, "ArrowDown", T, "keyboard", wait=250)
        rec(T, "keyboard", f"after 3 more ArrowDown {nav_state(pg)}")
        pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "nav_arrow.png"))
        if pg.evaluate("() => document.activeElement.getAttribute('href') === '/economy/grossdomesticproductgdp'"):
            press(pg, "Enter", T, "keyboard", wait=300)
            ok = wait_url(pg, lambda u: u.endswith("/economy/grossdomesticproductgdp"))
            rec(T, "keyboard", f"after Enter -> url {pg.url} ok={ok} h1='{h1(pg)}'")
    with Fresh(b, T, "keyboard-escape") as pg:
        tab_to(pg, "el => el.matches('" + NAV + " > a.primary-nav__link')", T, "keyboard-escape")
        press(pg, "ArrowDown", T, "keyboard-escape", wait=400)
        press(pg, "Escape", T, "keyboard-escape", wait=400)
        rec(T, "keyboard-escape", f"after Escape {nav_state(pg)}")
        press(pg, "ArrowUp", T, "keyboard-escape", wait=300)
        press(pg, "ArrowRight", T, "keyboard-escape", wait=300)


def t_nav_link(b):
    T = "primary-nav-top-link"
    with Fresh(b, T, "mouse") as pg:
        pg.locator("#nav-primary a.primary-nav__link[href='/surveys']").click()
        ok = wait_url(pg, lambda u: u.rstrip('/').endswith("/surveys"))
        rec(T, "mouse", f"clicked 'Taking part in a survey?' -> url {pg.url} ok={ok} h1='{h1(pg)}'")
    with Fresh(b, T, "keyboard") as pg:
        tab_to(pg, "el => el.getAttribute('href') === '/surveys' && el.classList.contains('primary-nav__link')", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=300)
        ok = wait_url(pg, lambda u: u.rstrip('/').endswith("/surveys"))
        rec(T, "keyboard", f"after Enter -> url {pg.url} ok={ok} h1='{h1(pg)}'")


def t_secondary_nav(b):
    T = "secondary-nav-link"
    with Fresh(b, T, "mouse") as pg:
        pg.locator("a.secondary-nav__link[href='/releasecalendar']").click()
        ok = wait_url(pg, lambda u: "/releasecalendar" in u)
        rec(T, "mouse", f"clicked 'Release calendar' -> url {pg.url} ok={ok} h1='{h1(pg)}'")
    with Fresh(b, T, "keyboard") as pg:
        tab_to(pg, "el => el.getAttribute('href') === '/releasecalendar' && el.classList.contains('secondary-nav__link')", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=300)
        ok = wait_url(pg, lambda u: "/releasecalendar" in u)
        rec(T, "keyboard", f"after Enter -> url {pg.url} ok={ok} h1='{h1(pg)}'")


def fb_state(pg):
    return pg.evaluate("""() => { const f = document.getElementById('feedback-form'); const h = document.getElementById('feedback-form-header');
        return {form_shown: !f.classList.contains('js-hidden') && f.getBoundingClientRect().height > 0,
                header_shown: !h.classList.contains('js-hidden') && h.getBoundingClientRect().height > 0}; }""")


def t_feedback(b):
    T = "feedback-form-open-close"
    with Fresh(b, T, "mouse") as pg:
        rec(T, "mouse", f"initial {fb_state(pg)}")
        pg.locator("#feedback-form-no").click()
        pg.wait_for_timeout(600)
        rec(T, "mouse", f"after click 'No' {fb_state(pg)} url {pg.url} focus {S.active(pg)}")
        pg.locator("#feedback-form-close").click()
        pg.wait_for_timeout(600)
        rec(T, "mouse", f"after click \"I don't want to provide feedback\" {fb_state(pg)} url {pg.url}")
        pg.locator("#feedback-form-anything-wrong").click()
        pg.wait_for_timeout(600)
        rec(T, "mouse", f"after click 'Report a problem with this page' {fb_state(pg)} url {pg.url}")
    with Fresh(b, T, "keyboard") as pg:
        tab_to(pg, "el => el.id === 'feedback-form-no'", T, "keyboard", max_tabs=120)
        press(pg, "Enter", T, "keyboard", wait=600)
        rec(T, "keyboard", f"after Enter on 'No' {fb_state(pg)}")
        tab_to(pg, "el => el.id === 'feedback-form-close'", T, "keyboard", max_tabs=8)
        press(pg, "Enter", T, "keyboard", wait=600)
        rec(T, "keyboard", f"after Enter on close {fb_state(pg)}")
        press(pg, "Tab", T, "keyboard", wait=200)
        press(pg, "Shift+Tab", T, "keyboard", wait=200)
    with Fresh(b, T, "keyboard-report") as pg:
        ok = tab_to(pg, "el => el.id === 'feedback-form-anything-wrong'", T, "keyboard-report", max_tabs=120)
        if ok:
            press(pg, "Enter", T, "keyboard-report", wait=600)
            rec(T, "keyboard-report", f"after Enter on 'Report a problem' {fb_state(pg)}")
            ok2 = tab_to(pg, "el => el.id === 'feedback-form-close'", T, "keyboard-report", max_tabs=8)
            if ok2:
                press(pg, " ", T, "keyboard-report", wait=600)
                rec(T, "keyboard-report", f"after Space on close link {fb_state(pg)}")
                press(pg, "Enter", T, "keyboard-report", wait=600)
                rec(T, "keyboard-report", f"after Enter on close link {fb_state(pg)}")


TASKS = [t_site_search, t_nav_submenu, t_nav_link, t_secondary_nav, t_feedback]

if __name__ == "__main__":
    only = sys.argv[1:]
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        S.log(f"chromium {b.version}")
        for t in TASKS:
            if only and t.__name__ not in only:
                continue
            try:
                t(b)
            except Exception as e:
                S.log(f"EXCEPTION in {t.__name__}: {e!r}")
                traceback.print_exc()
        b.close()
    print("\n===== RESULTS JSON =====")
    print(json.dumps(RESULTS, indent=1, ensure_ascii=False))
