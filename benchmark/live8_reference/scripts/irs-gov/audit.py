"""irs-gov keyboard-only reference audit (hand-written Playwright).

Every attempt runs in a fresh browser context with safety routing (safety.py):
non-GET requests, websockets and out-of-scope top-level navigations are aborted
and logged. Page loads to www.irs.gov are spaced >= 2.5 s apart.

Mouse attempts use real pointer actions (locator.click / hover / page.mouse).
Keyboard attempts use only page.keyboard (Tab, Shift+Tab, Enter, Space, arrows,
Escape, typing); state is only *read* with page.evaluate.
"""
import sys, os, json, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety as S
from playwright.sync_api import sync_playwright

START = "https://www.irs.gov/"
RESULTS = {}


def rec(task, part, msg):
    RESULTS.setdefault(task, {}).setdefault(part, []).append(msg)
    S.log(f"{task} [{part}] {msg}")


class Fresh:
    def __init__(self, browser):
        self.browser = browser

    def __enter__(self):
        self.ctx = self.browser.new_context(viewport=S.VIEWPORT)
        S.install(self.ctx)
        self.pg = self.ctx.new_page()
        pg = self.pg
        pg.on("response", lambda r: (r.request.is_navigation_request() and r.frame == pg.main_frame and r.url != START)
              and S.log(f"  main-frame navigation response {r.status} {r.url[:120]}"))
        st = S.goto(self.pg, START)
        S.log(f"loaded {START} status={st}")
        return self.pg

    def __exit__(self, *a):
        self.ctx.close()


def tab_to(pg, js_pred, task, part, max_tabs=90, key="Tab"):
    """Press Tab until document.activeElement satisfies js_pred (a JS arrow fn of el)."""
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
    rec(task, part, f"press {key} -> focus {S.active(pg)} url {pg.url}")


def wait_url(pg, pred, timeout=12000):
    t0 = time.time()
    while time.time() - t0 < timeout / 1000:
        if pred(pg.url):
            try:
                pg.wait_for_load_state("domcontentloaded", timeout=10000)
            except Exception:
                pass
            return True
        pg.wait_for_timeout(250)
    return False


def h1(pg):
    try:
        return pg.evaluate("() => (document.querySelector('h1')||{}).innerText || ''").strip()[:80]
    except Exception as e:
        return f"<h1 read failed {e}>"


# ---------------------------------------------------------------- tasks
def t_site_search(b):
    T = "site-search"
    with Fresh(b) as pg:
        pg.locator("#omni").click()
        pg.keyboard.type("1040", delay=60)
        pg.wait_for_timeout(2200)
        link = pg.locator("#quick-search-results a", has_text="See all results")
        rec(T, "mouse", f"typed 1040; 'See all results' visible={link.is_visible()}")
        rec(T, "mouse", f"'See all results' href={link.get_attribute('href')}")
        link.click()
        ok = wait_url(pg, lambda u: "site-index-search" in u, timeout=8000)
        rec(T, "mouse", f"clicked 'See all results' -> url {pg.url} navigated={ok} title='{pg.title()}'")
        rec(T, "mouse", "no search/submit button exists in the header omnibar (#goBtn absent): " +
            str(pg.evaluate("() => !document.getElementById('goBtn')")))
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'omni'", T, "keyboard")
        pg.keyboard.type("1040", delay=60)
        pg.wait_for_timeout(2200)
        rec(T, "keyboard", f"typed 1040; omni aria-expanded={pg.get_attribute('#omni','aria-expanded')}")
        press(pg, "Enter", T, "keyboard", wait=500)
        ok = wait_url(pg, lambda u: "site-index-search" in u)
        rec(T, "keyboard", f"after Enter url {pg.url} navigated={ok} title='{pg.title()}' h1='{h1(pg)}'")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'omni'", T, "keyboard-seeall")
        pg.keyboard.type("1040", delay=60)
        pg.wait_for_timeout(2200)
        n = pg.evaluate("() => document.querySelectorAll('#listbox .quick-search-result').length")
        for i in range(n + 1):
            pg.keyboard.press("ArrowDown")
            pg.wait_for_timeout(150)
        rec(T, "keyboard-seeall", f"ArrowDown x{n+1}: aria-activedescendant={pg.get_attribute('#omni','aria-activedescendant')}")
        press(pg, "Enter", T, "keyboard-seeall", wait=500)
        ok = wait_url(pg, lambda u: "site-index-search" in u)
        rec(T, "keyboard-seeall", f"after Enter url {pg.url} navigated={ok} title='{pg.title()}'")


def t_search_suggestion(b):
    T = "search-suggestion"
    with Fresh(b) as pg:
        pg.locator("#omni").click()
        pg.keyboard.type("1040", delay=60)
        pg.wait_for_timeout(2200)
        first = pg.locator("#listbox a.quick-search-result").first
        rec(T, "mouse", f"first suggestion '{first.inner_text().split(chr(10))[0][:60]}' href={first.get_attribute('href')}")
        first.click()
        ok = wait_url(pg, lambda u: "about-form-1040" in u)
        rec(T, "mouse", f"clicked suggestion -> url {pg.url} ok={ok} h1='{h1(pg)}'")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'omni'", T, "keyboard")
        pg.keyboard.type("1040", delay=60)
        pg.wait_for_timeout(2200)
        press(pg, "ArrowDown", T, "keyboard", wait=400)
        st = pg.evaluate("""() => ({ad: document.getElementById('omni').getAttribute('aria-activedescendant'),
            sel: [...document.querySelectorAll('#listbox [aria-selected=true]')].map(e=>e.getAttribute('href'))})""")
        rec(T, "keyboard", f"after ArrowDown: aria-activedescendant={st['ad']} selected={st['sel']}")
        press(pg, "Enter", T, "keyboard", wait=500)
        ok = wait_url(pg, lambda u: "about-form-1040" in u)
        rec(T, "keyboard", f"after Enter url {pg.url} ok={ok} h1='{h1(pg)}'")


def t_megamenu(b):
    T = "main-nav-megamenu"
    with Fresh(b) as pg:
        pg.locator("#accessible-megamenu-nav-item-0").hover()
        pg.wait_for_timeout(1000)
        vis = pg.locator("#accessible-megamenu-file-submenu").is_visible()
        rec(T, "mouse", f"hover File -> aria-expanded={pg.get_attribute('#accessible-megamenu-nav-item-0','aria-expanded')} submenu visible={vis}")
        link = pg.locator("#accessible-megamenu-file-submenu a[href='/filing/individuals/how-to-file']")
        link.click()
        ok = wait_url(pg, lambda u: u.endswith("/filing/individuals/how-to-file"))
        rec(T, "mouse", f"clicked 'How to file' -> url {pg.url} ok={ok} h1='{h1(pg)}'")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'accessible-megamenu-nav-item-0'", T, "keyboard")
        rec(T, "keyboard", f"on focus: aria-expanded={pg.get_attribute('#accessible-megamenu-nav-item-0','aria-expanded')} submenu visible={pg.locator('#accessible-megamenu-file-submenu').is_visible()}")
        press(pg, " ", T, "keyboard", wait=700)
        rec(T, "keyboard", f"after Space: url {pg.url} aria-expanded={pg.get_attribute('#accessible-megamenu-nav-item-0','aria-expanded')} submenu visible={pg.locator('#accessible-megamenu-file-submenu').is_visible()}")
        ok = tab_to(pg, "el => el.getAttribute('href') === '/filing/individuals/how-to-file'", T, "keyboard", max_tabs=20)
        if ok:
            rec(T, "keyboard", f"submenu still visible={pg.locator('#accessible-megamenu-file-submenu').is_visible()}")
            press(pg, "Enter", T, "keyboard", wait=500)
            ok2 = wait_url(pg, lambda u: u.endswith("/filing/individuals/how-to-file"))
            rec(T, "keyboard", f"after Enter url {pg.url} ok={ok2} h1='{h1(pg)}'")
    # Escape closes
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'accessible-megamenu-nav-item-0'", T, "keyboard-escape")
        press(pg, " ", T, "keyboard-escape", wait=600)
        press(pg, "Tab", T, "keyboard-escape", wait=300)
        press(pg, "Escape", T, "keyboard-escape", wait=600)
        rec(T, "keyboard-escape", f"after Escape submenu visible={pg.locator('#accessible-megamenu-file-submenu').is_visible()} expanded={pg.get_attribute('#accessible-megamenu-nav-item-0','aria-expanded')}")


SIGNIN = "#block-pup-irs-barrio-informationmenu-2 .dropdown-toggle"
SIGNIN_MENU = "#block-pup-irs-barrio-informationmenu-2 .dropdown-menu"


def signin_state(pg):
    return pg.evaluate(f"""() => {{ const m = document.querySelector('{SIGNIN_MENU}'); const t = document.querySelector('{SIGNIN}');
        const r = m.getBoundingClientRect();
        return {{menu_show: m.classList.contains('show'), menu_visible: r.width>0 && r.height>0 && getComputedStyle(m).display!=='none',
                 toggle_expanded: t.getAttribute('aria-expanded'), links: [...m.querySelectorAll('a')].map(a=>a.innerText.trim()+'->'+a.getAttribute('href'))}}; }}""")


def t_signin_menu(b):
    T = "sign-in-menu"
    with Fresh(b) as pg:
        rec(T, "mouse", f"initial {signin_state(pg)}")
        pg.locator(SIGNIN).click()
        pg.wait_for_timeout(700)
        rec(T, "mouse", f"after click {signin_state(pg)}")
        pg.mouse.click(640, 500)
        pg.wait_for_timeout(700)
        rec(T, "mouse", f"after click outside menu_show={signin_state(pg)['menu_show']}")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.matches('" + SIGNIN + "')", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=600)
        s_ = signin_state(pg)
        rec(T, "keyboard", f"after Enter: menu_show={s_['menu_show']} visible={s_['menu_visible']}")
        press(pg, "ArrowDown", T, "keyboard", wait=600)
        s_ = signin_state(pg)
        rec(T, "keyboard", f"after ArrowDown: menu_show={s_['menu_show']} visible={s_['menu_visible']} expanded={s_['toggle_expanded']}")
        for i in range(4):
            press(pg, "Tab", T, "keyboard", wait=150)
        press(pg, "Escape", T, "keyboard", wait=500)
        rec(T, "keyboard", f"after Escape menu_show={signin_state(pg)['menu_show']}")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.matches('" + SIGNIN + "')", T, "keyboard-space")
        press(pg, " ", T, "keyboard-space", wait=600)
        s_ = signin_state(pg)
        rec(T, "keyboard-space", f"after Space: menu_show={s_['menu_show']} visible={s_['menu_visible']} scrollY={pg.evaluate('scrollY')}")


def lang_state(pg):
    return pg.evaluate("""() => { const b = document.getElementById('languageSwitcher'); const m = b.parentElement.querySelector('.dropdown-menu');
        const r = m.getBoundingClientRect(); return {expanded: b.getAttribute('aria-expanded'), show: m.classList.contains('show'),
        visible: r.width>0 && r.height>0 && getComputedStyle(m).display!=='none'}; }""")


def t_language(b):
    T = "language-switcher"
    with Fresh(b) as pg:
        pg.locator("#languageSwitcher").click()
        pg.wait_for_timeout(700)
        rec(T, "mouse", f"after click {lang_state(pg)}")
        pg.locator("#languageSwitcher").locator("xpath=..").locator("a[hreflang=es]").click()
        ok = wait_url(pg, lambda u: u.rstrip('/').endswith("/es"))
        rec(T, "mouse", f"clicked Español -> url {pg.url} ok={ok} lang={pg.evaluate('document.documentElement.lang')}")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'languageSwitcher'", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=600)
        rec(T, "keyboard", f"after Enter {lang_state(pg)}")
        if not lang_state(pg)["show"]:
            press(pg, " ", T, "keyboard", wait=600)
            rec(T, "keyboard", f"after Space {lang_state(pg)}")
        ok = tab_to(pg, "el => el.getAttribute('hreflang') === 'es' && el.tagName === 'A'", T, "keyboard", max_tabs=3)
        if not ok:
            # retry with arrows from the toggle
            tab_to(pg, "el => el.id === 'languageSwitcher'", T, "keyboard", max_tabs=4, key="Shift+Tab")
            press(pg, "ArrowDown", T, "keyboard", wait=500)
            ok = pg.evaluate("() => document.activeElement.getAttribute('hreflang') === 'es'")
        if ok:
            press(pg, "Enter", T, "keyboard", wait=500)
            ok2 = wait_url(pg, lambda u: u.rstrip('/').endswith("/es"))
            rec(T, "keyboard", f"after Enter url {pg.url} ok={ok2} lang={pg.evaluate('document.documentElement.lang')}")


def banner_state(pg):
    return pg.evaluate("""() => ({expanded: document.querySelector('.usa-banner__button').getAttribute('aria-expanded'),
        content_hidden: document.getElementById('gov-info').hidden,
        content_visible: document.getElementById('gov-info').getBoundingClientRect().height > 0})""")


def t_gov_banner(b):
    T = "gov-banner-toggle"
    with Fresh(b) as pg:
        rec(T, "mouse", f"initial {banner_state(pg)}")
        pg.locator(".usa-banner__button").first.click()
        pg.wait_for_timeout(600)
        rec(T, "mouse", f"after click {banner_state(pg)}")
        pg.locator(".usa-banner__button").first.click()
        pg.wait_for_timeout(600)
        rec(T, "mouse", f"after 2nd click {banner_state(pg)}")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.classList.contains('usa-banner__button')", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=600)
        rec(T, "keyboard", f"after Enter {banner_state(pg)}")
        press(pg, " ", T, "keyboard", wait=600)
        rec(T, "keyboard", f"after Space {banner_state(pg)}")


def promo_state(pg):
    return pg.evaluate("""() => { const b = document.querySelector('.trump-accounts-close');
        const box = b ? b.closest('section,div[class*=trump],div.block') : null;
        const link = document.querySelector('a[href="https://trumpaccounts.gov/"]');
        return {close_present: !!b, link_visible: !!link && link.getBoundingClientRect().height > 0 && getComputedStyle(link).visibility !== 'hidden'}; }""")


def t_promo_dismiss(b):
    T = "dismiss-promo-banner"
    with Fresh(b) as pg:
        rec(T, "mouse", f"initial {promo_state(pg)}")
        pg.locator(".trump-accounts-close").click()
        pg.wait_for_timeout(800)
        rec(T, "mouse", f"after click {promo_state(pg)}")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.classList.contains('trump-accounts-close')", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=800)
        rec(T, "keyboard", f"after Enter {promo_state(pg)}")
        press(pg, "Tab", T, "keyboard", wait=200)


def tabs_state(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('[role=tab][aria-controls$="-pane"]')].map(t => {
        const p = document.getElementById(t.getAttribute('aria-controls'));
        return t.id + ':sel=' + t.getAttribute('aria-selected') + ',paneVisible=' + (p && p.getBoundingClientRect().height > 0); }).join(' | ')""")


def t_tabs(b):
    T = "audience-tabs"
    with Fresh(b) as pg:
        rec(T, "mouse", f"initial {tabs_state(pg)}")
        pg.locator("#businesses-tab").click()
        pg.wait_for_timeout(700)
        rec(T, "mouse", f"after click Businesses {tabs_state(pg)}")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'individuals-tab'", T, "keyboard")
        press(pg, "ArrowRight", T, "keyboard", wait=700)
        rec(T, "keyboard", f"after ArrowRight {tabs_state(pg)}")
        press(pg, "Enter", T, "keyboard", wait=700)
        rec(T, "keyboard", f"after Enter on focused tab {tabs_state(pg)}")
        press(pg, "Tab", T, "keyboard", wait=200)
        press(pg, "Tab", T, "keyboard", wait=200)
    with Fresh(b) as pg:
        tab_to(pg, "el => el.id === 'tax-professionals-tab'", T, "keyboard-tab-space")
        press(pg, " ", T, "keyboard-tab-space", wait=700)
        rec(T, "keyboard-tab-space", f"after Space on Tax professionals {tabs_state(pg)}")


ACC = "#individuals-pane .accordion-trigger"


def acc_state(pg, idx=1):
    return pg.evaluate(f"""() => {{ const b = document.querySelectorAll('{ACC}')[{idx}]; const h = b.closest('h3');
        const p = h.nextElementSibling;
        return {{label: b.innerText.trim(), expanded: b.getAttribute('aria-expanded'),
                 panel_hidden_attr: p.getAttribute('hidden'), panel_height: Math.round(p.getBoundingClientRect().height),
                 panel_text: (p.innerText || '').trim().slice(0, 40)}}; }}""")


def t_accordion(b):
    T = "accordion-expand-collapse"
    with Fresh(b) as pg:
        rec(T, "mouse", f"initial {acc_state(pg)}")
        pg.locator(ACC).nth(1).click()
        pg.wait_for_timeout(800)
        rec(T, "mouse", f"after click {acc_state(pg)}")
        pg.locator(ACC).nth(1).click()
        pg.wait_for_timeout(800)
        rec(T, "mouse", f"after 2nd click {acc_state(pg)}")
    with Fresh(b) as pg:
        tab_to(pg, "el => el.matches('" + ACC + "') && el.innerText.trim() === 'Amended return'", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=800)
        rec(T, "keyboard", f"after Enter {acc_state(pg)}")
        press(pg, " ", T, "keyboard", wait=800)
        rec(T, "keyboard", f"after Space {acc_state(pg)}")
        press(pg, " ", T, "keyboard", wait=800)
        rec(T, "keyboard", f"after Space again {acc_state(pg)}")
        ok = tab_to(pg, "el => el.getAttribute('href') === '/filing/file-an-amended-return' && !!el.closest('#individuals-pane')", T, "keyboard", max_tabs=3)
        rec(T, "keyboard", f"link inside expanded panel reachable by Tab: {ok}")


def car_state(pg):
    return pg.evaluate("""() => { const c = document.getElementById('pup-homepage-news');
        const act = [...c.querySelectorAll('.slick-slide.slick-active:not(.slick-cloned)')].map(s => s.getAttribute('data-slick-index'));
        const cur = c.querySelector('.slick-current'); const dot = c.querySelector('.slick-dots li.slick-active');
        return {current: cur && cur.getAttribute('data-slick-index'), active: act.join(','),
                dot: dot ? [...dot.parentElement.children].indexOf(dot) + 1 : null}; }""")


def t_carousel(b):
    T = "news-carousel"
    with Fresh(b) as pg:
        rec(T, "mouse", f"initial {car_state(pg)}")
        pg.locator("#pup-homepage-news .slick-next").click()
        pg.wait_for_timeout(1000)
        rec(T, "mouse", f"after Next {car_state(pg)}")
        pg.locator("#pup-homepage-news .slick-prev").click()
        pg.wait_for_timeout(1000)
        rec(T, "mouse", f"after Previous {car_state(pg)}")
        pg.locator("#pup-homepage-news .slick-dots li").nth(2).locator("button").click()
        pg.wait_for_timeout(1000)
        rec(T, "mouse", f"after dot 3 {car_state(pg)}")
    with Fresh(b) as pg:
        rec(T, "keyboard", f"initial {car_state(pg)}")
        tab_to(pg, "el => el.classList.contains('slick-next')", T, "keyboard")
        press(pg, "Enter", T, "keyboard", wait=1000)
        rec(T, "keyboard", f"after Enter on Next {car_state(pg)}")
        press(pg, " ", T, "keyboard", wait=1000)
        rec(T, "keyboard", f"after Space on Next {car_state(pg)}")
        tab_to(pg, "el => el.classList.contains('slick-prev')", T, "keyboard", max_tabs=12, key="Shift+Tab")
        press(pg, "Enter", T, "keyboard", wait=1000)
        rec(T, "keyboard", f"after Enter on Previous {car_state(pg)}")
        tab_to(pg, "el => (el.innerText||'').startsWith('Go to slide 3')", T, "keyboard", max_tabs=15)
        press(pg, "Enter", T, "keyboard", wait=1000)
        rec(T, "keyboard", f"after Enter on dot 3 {car_state(pg)}")


TASKS = [t_site_search, t_search_suggestion, t_megamenu, t_signin_menu, t_language,
         t_gov_banner, t_promo_dismiss, t_tabs, t_accordion, t_carousel]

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
