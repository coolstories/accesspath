"""Independent keyboard-accessibility reference audit: www.rnib.org.uk

Every task runs on a fresh browser context (no cookies) for the mouse path
and again for the keyboard path. Keyboard paths use only page.keyboard
(Tab, Shift+Tab, Enter, Space, Escape, typing); no mouse, no element.focus(),
no element.click() via script. Script-side page.evaluate is used only to
READ state (activeElement, visibility, URL).
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HOME = "https://www.rnib.org.uk/"
VIEWPORT = {"width": 1366, "height": 900}

AE_JS = """() => { const e=document.activeElement; if(!e || e===document.body) return {tag: e?e.tagName:null};
 const r=e.getBoundingClientRect();
 return {tag:e.tagName, text:(e.innerText||e.value||'').trim().replace(/\\s+/g,' ').slice(0,50),
   label:e.getAttribute('aria-label'), href:e.getAttribute('href'), id:e.id||undefined,
   exp:e.getAttribute('aria-expanded')||undefined, pressed:e.getAttribute('aria-pressed')||undefined,
   onscreen: r.width>0 && r.height>0}; }"""

BANNER_VISIBLE_JS = """() => { const b=document.querySelector('.cassie-pre-banner');
  if(!b) return false; const s=getComputedStyle(b); const r=b.getBoundingClientRect();
  return s.display!=='none' && s.visibility!=='hidden' && r.height>0; }"""

RESULTS = {}


def out(*a):
    print(*a, flush=True)


def ae(page):
    return page.evaluate(AE_JS)


def short(d):
    if not d:
        return "None"
    bits = [d.get("tag") or "?"]
    for k in ("label", "text", "href", "id", "exp", "pressed"):
        if d.get(k):
            bits.append(f"{k}={d[k]!r}")
    if d.get("onscreen") is False:
        bits.append("OFFSCREEN/0-size")
    return " ".join(bits)


def fresh(p):
    b = p.chromium.launch()
    ctx = b.new_context(viewport=VIEWPORT)
    safety.install(ctx)
    page = ctx.new_page()
    page.goto(HOME, wait_until="load", timeout=60000)
    page.wait_for_timeout(3500)
    return b, page


def tab_until(page, pred, maxn=60, key="Tab", log=True):
    """Press key repeatedly until pred(activeElementDict) is True. Returns (ok, n)."""
    for i in range(1, maxn + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(120)
        d = ae(page)
        if log:
            out(f"    {key} #{i}: {short(d)}")
        if pred(d):
            return True, i
    return False, maxn


def kb_dismiss_banner(page):
    out("  [kb] dismiss cookie pre-banner with keys")
    if not page.evaluate(BANNER_VISIBLE_JS):
        out("    banner not visible")
        return True
    ok, n = tab_until(page, lambda d: d.get("id") == "cassie_reject_all_pre_banner", 10)
    if not ok:
        out("    could not reach Reject all cookies")
        return False
    page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    vis = page.evaluate(BANNER_VISIBLE_JS)
    out(f"    Enter on 'Reject all cookies' -> banner visible={vis}; focus now {short(ae(page))}")
    return not vis


def mouse_dismiss_banner(page):
    if page.evaluate(BANNER_VISIBLE_JS):
        page.locator("#cassie_reject_all_pre_banner").click()
        page.wait_for_timeout(1500)
        out(f"  [mouse] clicked 'Reject all cookies' -> banner visible={page.evaluate(BANNER_VISIBLE_JS)}")


def run_task(name, fn, p):
    out("\n" + "=" * 70 + f"\nTASK {name}\n" + "=" * 70)
    try:
        fn(p)
    except Exception as e:
        out(f"  EXCEPTION in {name}: {type(e).__name__}: {e}")
        RESULTS.setdefault(name, {})["exception"] = str(e)


# --------------------------------------------------------------------------
def t_cookie(p):
    r = RESULTS.setdefault("cookie-banner-reject", {})
    # mouse
    b, page = fresh(p)
    out(f"  [mouse] banner visible at load: {page.evaluate(BANNER_VISIBLE_JS)}")
    out("  [mouse] banner attrs: " + json.dumps(page.evaluate("""() => {const b=document.querySelector('.cassie-pre-banner'); return {role:b.getAttribute('role'), modal:b.getAttribute('aria-modal'), label:b.getAttribute('aria-label')||b.getAttribute('aria-labelledby')}}""")))
    page.locator("#cassie_reject_all_pre_banner").click()
    page.wait_for_timeout(1500)
    vis = page.evaluate(BANNER_VISIBLE_JS)
    cookies = [c["name"] for c in page.context.cookies()]
    out(f"  [mouse] clicked Reject all cookies -> banner visible={vis}; cookies={cookies}")
    r["mouse"] = "completed" if not vis else "failed"
    b.close()
    # keyboard
    b, page = fresh(p)
    out("  [kb] focus trap check: 8 Tabs from page start")
    for i in range(8):
        page.keyboard.press("Tab"); page.wait_for_timeout(100)
        out(f"    Tab #{i+1}: {short(ae(page))}")
    out("  [kb] Shift+Tab x2")
    for i in range(2):
        page.keyboard.press("Shift+Tab"); page.wait_for_timeout(100)
        out(f"    Shift+Tab #{i+1}: {short(ae(page))}")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    out(f"  [kb] Escape -> banner visible={page.evaluate(BANNER_VISIBLE_JS)}")
    # now reach Reject and activate
    ok, n = tab_until(page, lambda d: d.get("id") == "cassie_reject_all_pre_banner", 6)
    page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    vis = page.evaluate(BANNER_VISIBLE_JS)
    cookies = [c["name"] for c in page.context.cookies()]
    out(f"  [kb] Enter on Reject all cookies -> banner visible={vis}; focus={short(ae(page))}; cookies={cookies}")
    for i in range(3):
        page.keyboard.press("Tab"); page.wait_for_timeout(100)
        out(f"    after dismiss Tab #{i+1}: {short(ae(page))}")
    r["keyboard"] = "passable" if not vis else "blocked"
    b.close()


# --------------------------------------------------------------------------
SEARCH_VIS_JS = """() => { const s=document.querySelector('[data-search-dropdown]'); const i=document.querySelector('#search-site-query');
  const r=i.getBoundingClientRect(); const cs=getComputedStyle(i);
  return {dropdownActive: s.classList.contains('is-active'), inputVisible: r.width>0 && r.height>0 && cs.visibility!=='hidden'}; }"""

RESULTS_JS = """() => { const t=document.querySelector('#search-results-title');
  const h=[...document.querySelectorAll('h1,h2')].map(e=>e.innerText.trim()).filter(Boolean).slice(0,4);
  const n=document.querySelectorAll('main a[href]').length;
  return {title: t? t.innerText.trim(): null, headings: h, mainLinks: n}; }"""


def t_search(p):
    r = RESULTS.setdefault("site-search", {})
    term = "glaucoma"
    # mouse
    b, page = fresh(p)
    mouse_dismiss_banner(page)
    toggle = page.locator("button[data-toggle-search].header__search-toggle--desktop")
    toggle.hover(); page.wait_for_timeout(500)
    out(f"  [mouse] hover Search toggle -> {page.evaluate(SEARCH_VIS_JS)}")
    toggle.click(); page.wait_for_timeout(800)
    out(f"  [mouse] click Search toggle -> {page.evaluate(SEARCH_VIS_JS)}; focus={short(ae(page))}")
    page.locator("#search-site-query").click()
    page.keyboard.type(term)
    with page.expect_navigation(timeout=30000):
        page.locator("[data-search-dropdown] button.search__button").click()
    page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    out(f"  [mouse] clicked Submit search -> URL {page.url}")
    out(f"  [mouse] results page: {json.dumps(page.evaluate(RESULTS_JS))}")
    murl = page.url
    r["mouse"] = "completed" if "query=" + term in murl else "failed"
    b.close()
    # keyboard
    b, page = fresh(p)
    kb_dismiss_banner(page)
    ok, n = tab_until(page, lambda d: d.get("label") == "Search this website", 40)
    out(f"  [kb] reached Search toggle: {ok} after {n} Tabs")
    page.keyboard.press("Enter"); page.wait_for_timeout(800)
    out(f"  [kb] Enter -> {page.evaluate(SEARCH_VIS_JS)}; focus={short(ae(page))}")
    d = ae(page)
    if d.get("id") != "search-site-query":
        ok2, n2 = tab_until(page, lambda d: d.get("id") == "search-site-query", 10)
        out(f"  [kb] tabbed to search input: {ok2}")
    page.keyboard.type(term)
    try:
        with page.expect_navigation(timeout=30000):
            page.keyboard.press("Enter")
        page.wait_for_load_state("load"); page.wait_for_timeout(1500)
    except Exception as e:
        out(f"  [kb] no navigation after Enter: {e}")
    out(f"  [kb] typed '{term}' + Enter -> URL {page.url}")
    out(f"  [kb] results page: {json.dumps(page.evaluate(RESULTS_JS))}")
    r["keyboard"] = "passable" if "query=" + term in page.url else "blocked"
    r["params_equal"] = page.url == murl
    out(f"  mouse URL == keyboard URL: {page.url == murl}")
    b.close()
    # Escape behaviour of the search dropdown (fresh page)
    b, page = fresh(p)
    kb_dismiss_banner(page)
    tab_until(page, lambda d: d.get("label") == "Search this website", 40, log=False)
    page.keyboard.press("Enter"); page.wait_for_timeout(600)
    out(f"  [kb-escape] search open: {page.evaluate(SEARCH_VIS_JS)}; focus={short(ae(page))}")
    page.keyboard.press("Escape"); page.wait_for_timeout(500)
    out(f"  [kb-escape] Escape -> {page.evaluate(SEARCH_VIS_JS)}; focus={short(ae(page))}")
    b.close()


# --------------------------------------------------------------------------
MENU_STATE_JS = """(top) => { const links=[...document.querySelectorAll('[data-desktop-menu] [data-open-subnav]')];
  const a=links.find(l=>l.innerText.trim()===top); const li=a.closest('[data-has-subnav]');
  const dd=li.querySelector('.dropdown'); const cs=getComputedStyle(dd);
  return {expanded:a.getAttribute('aria-expanded'), liActive: li.classList.contains('is-active'), ddVisible: cs.visibility==='visible' && cs.opacity!=='0'}; }"""


def menu_task(key, top, target_text, target_path):
    def fn(p):
        r = RESULTS.setdefault(key, {})
        # mouse
        b, page = fresh(p)
        mouse_dismiss_banner(page)
        link = page.locator("[data-desktop-menu] a.primary-nav__link", has_text=top)
        link.hover(); page.wait_for_timeout(700)
        out(f"  [mouse] hover '{top}' -> {page.evaluate(MENU_STATE_JS, top)}")
        link.click(); page.wait_for_timeout(700)
        out(f"  [mouse] click '{top}' -> {page.evaluate(MENU_STATE_JS, top)}")
        tgt = page.locator(f"[data-desktop-menu] .dropdown a[href$='{target_path}']").filter(has_text=target_text).first
        with page.expect_navigation(timeout=30000):
            tgt.click()
        page.wait_for_load_state("load"); page.wait_for_timeout(800)
        h1 = page.evaluate("() => (document.querySelector('h1')||{}).innerText")
        out(f"  [mouse] click '{target_text}' -> URL {page.url}; h1={h1!r}")
        r["mouse"] = "completed" if page.url.rstrip("/").endswith(target_path.rstrip("/")) else "failed"
        b.close()
        # keyboard
        b, page = fresh(p)
        kb_dismiss_banner(page)
        ok, n = tab_until(page, lambda d: d.get("tag") == "A" and d.get("text") == top and d.get("exp") is not None, 40)
        out(f"  [kb] reached top item '{top}': {ok} after {n} Tabs; state {page.evaluate(MENU_STATE_JS, top)}")
        page.keyboard.press("Enter"); page.wait_for_timeout(700)
        st = page.evaluate(MENU_STATE_JS, top)
        out(f"  [kb] Enter -> {st}; focus={short(ae(page))}")
        if not st["ddVisible"]:
            page.keyboard.press("Space"); page.wait_for_timeout(700)
            out(f"  [kb] Space -> {page.evaluate(MENU_STATE_JS, top)}")
        ok, n = tab_until(page, lambda d: (d.get("href") or "").rstrip("/").endswith(target_path.rstrip("/")) and (d.get("text") or "").lower() == target_text.lower(), 60)
        out(f"  [kb] reached '{target_text}' in dropdown: {ok} after {n} Tabs; menu {page.evaluate(MENU_STATE_JS, top)}")
        if ok:
            try:
                with page.expect_navigation(timeout=30000):
                    page.keyboard.press("Enter")
                page.wait_for_load_state("load"); page.wait_for_timeout(800)
            except Exception as e:
                out(f"  [kb] no navigation: {e}")
        h1 = page.evaluate("() => (document.querySelector('h1')||{}).innerText")
        out(f"  [kb] Enter -> URL {page.url}; h1={h1!r}")
        r["keyboard"] = "passable" if page.url.rstrip("/").endswith(target_path.rstrip("/")) else "blocked"
        b.close()
        # keyboard: Escape behaviour (fresh page)
        b, page = fresh(p)
        kb_dismiss_banner(page)
        tab_until(page, lambda d: d.get("tag") == "A" and d.get("text") == top and d.get("exp") is not None, 40, log=False)
        page.keyboard.press("Enter"); page.wait_for_timeout(500)
        page.keyboard.press("Tab"); page.keyboard.press("Tab"); page.wait_for_timeout(300)
        out(f"  [kb-escape] open + 2 Tabs: focus={short(ae(page))}; {page.evaluate(MENU_STATE_JS, top)}")
        page.keyboard.press("Escape"); page.wait_for_timeout(500)
        out(f"  [kb-escape] Escape -> focus={short(ae(page))}; {page.evaluate(MENU_STATE_JS, top)}")
        b.close()
    return fn


# --------------------------------------------------------------------------
THEME_JS = """() => { const t=[...document.querySelectorAll('[data-theme-switch-toggle]')].find(e=>e.offsetWidth>0);
  const dd=t.closest('[data-theme-switcher]').querySelector('[data-theme-switch-dropdown]');
  const cs=getComputedStyle(dd);
  return {toggleExpanded:t.getAttribute('aria-expanded'), ddOpen: dd.classList.contains('is-open'), ddVisible: cs.visibility!=='hidden' && cs.display!=='none' && dd.getBoundingClientRect().height>0,
          bodyTheme: document.body.dataset.theme, bodyClass: [...document.body.classList].filter(c=>c.startsWith('theme-')).join(' ')}; }"""


def t_theme(p):
    r = RESULTS.setdefault("colour-mode-yellow", {})
    b, page = fresh(p)
    mouse_dismiss_banner(page)
    out(f"  [mouse] initial: {page.evaluate(THEME_JS)}")
    tog = page.locator("[data-theme-switch-toggle]:visible").first
    tog.hover(); page.wait_for_timeout(500)
    out(f"  [mouse] hover toggle -> {page.evaluate(THEME_JS)}")
    tog.click(); page.wait_for_timeout(600)
    out(f"  [mouse] click 'Switch colour mode' -> {page.evaluate(THEME_JS)}")
    page.locator("[data-theme-switch-dropdown] button[data-theme='yellow']:visible").first.click()
    page.wait_for_timeout(800)
    st = page.evaluate(THEME_JS)
    out(f"  [mouse] click 'Yellow theme' -> {st}; URL {page.url}")
    r["mouse"] = "completed" if st["bodyTheme"] == "yellow" else "failed"
    b.close()
    b, page = fresh(p)
    kb_dismiss_banner(page)
    out(f"  [kb] initial: {page.evaluate(THEME_JS)}")
    ok, n = tab_until(page, lambda d: d.get("text") == "Switch colour mode" and d.get("onscreen"), 30)
    out(f"  [kb] reached toggle: {ok} after {n}")
    page.keyboard.press("Enter"); page.wait_for_timeout(600)
    out(f"  [kb] Enter -> {page.evaluate(THEME_JS)}; focus={short(ae(page))}")
    ok, n = tab_until(page, lambda d: d.get("label") == "Yellow theme", 6)
    out(f"  [kb] reached Yellow theme button: {ok}")
    page.keyboard.press("Enter"); page.wait_for_timeout(800)
    st = page.evaluate(THEME_JS)
    out(f"  [kb] Enter on Yellow -> {st}; URL {page.url}")
    r["keyboard"] = "passable" if st["bodyTheme"] == "yellow" else "blocked"
    # Escape / tab-out behaviour
    page.keyboard.press("Shift+Tab"); page.keyboard.press("Shift+Tab"); page.wait_for_timeout(200)
    out(f"  [kb] Shift+Tab x2 -> focus={short(ae(page))}; {page.evaluate(THEME_JS)}")
    page.keyboard.press("Escape"); page.wait_for_timeout(300)
    out(f"  [kb] Escape -> {page.evaluate(THEME_JS)}; focus={short(ae(page))}")
    for i in range(4):
        page.keyboard.press("Tab"); page.wait_for_timeout(150)
        out(f"  [kb] Tab #{i+1} -> focus={short(ae(page))}; {page.evaluate(THEME_JS)}")
    b.close()


# --------------------------------------------------------------------------
DONATE_JS = """() => { const w=document.querySelector('[data-donate]');
  const tg=[...w.querySelectorAll('[data-toggle]')].map(t=>t.innerText.trim()+':exp='+t.getAttribute('aria-expanded'));
  const panels=[...w.querySelectorAll('[data-panel]')].map(f=>f.id+(f.classList.contains('is-hidden')?':hidden':':shown'));
  const shown=[...w.querySelectorAll('[data-panel]')].find(f=>!f.classList.contains('is-hidden'));
  const pressed=shown?[...shown.querySelectorAll('[data-amount]')].filter(b=>b.getAttribute('aria-pressed')==='true').map(b=>b.innerText.trim()):[];
  const sub=shown?shown.querySelector('[data-submit]').innerText.trim().replace(/\\s+/g,' '):null;
  const summ=shown?[...shown.querySelectorAll('[data-donation-summary].is-active')].map(s=>s.innerText.trim().slice(0,40)):[];
  return {toggles:tg, panels, pressed, submit:sub, summary:summ}; }"""


def donate_aborted():
    return [l for l in safety.LOG if "donation widget" in l]


def t_donate(p):
    r = RESULTS.setdefault("donate-widget-monthly", {})
    b, page = fresh(p)
    mouse_dismiss_banner(page)
    out(f"  [mouse] initial: {page.evaluate(DONATE_JS)}")
    page.locator("[data-donate] button[data-toggle]", has_text="Monthly").click(); page.wait_for_timeout(400)
    out(f"  [mouse] click Monthly -> {page.evaluate(DONATE_JS)}")
    page.locator("[data-donate] form[data-panel$='monthly'] button[data-value='20']").click(); page.wait_for_timeout(400)
    out(f"  [mouse] click £20 -> {page.evaluate(DONATE_JS)}")
    before = len(donate_aborted())
    page.locator("[data-donate] form[data-panel$='monthly'] button[data-submit]").click(); page.wait_for_timeout(2000)
    new = donate_aborted()[before:]
    out(f"  [mouse] click Donate (submission) -> aborted: {new}; URL still {page.url}")
    murl = new[0].split("widget) ", 1)[-1] if new else None
    r["mouse"] = "completed" if new and "donation_amount=20" in new[0] else "failed"
    b.close()

    b, page = fresh(p)
    kb_dismiss_banner(page)
    ok, n = tab_until(page, lambda d: d.get("text") == "Monthly", 120, log=False)
    out(f"  [kb] reached Monthly toggle: {ok} after {n} Tabs; focus={short(ae(page))}")
    page.keyboard.press("Enter"); page.wait_for_timeout(400)
    out(f"  [kb] Enter on Monthly -> {page.evaluate(DONATE_JS)}; focus={short(ae(page))}")
    ok, n = tab_until(page, lambda d: d.get("text") == "£20", 8)
    page.keyboard.press("Space"); page.wait_for_timeout(400)
    out(f"  [kb] Space on £20 -> {page.evaluate(DONATE_JS)}; focus={short(ae(page))}")
    ok, n = tab_until(page, lambda d: (d.get("text") or "").startswith("Donate"), 8)
    out(f"  [kb] reached Donate submit: {ok}")
    before = len(donate_aborted())
    page.keyboard.press("Enter"); page.wait_for_timeout(2000)
    new = donate_aborted()[before:]
    out(f"  [kb] Enter on Donate (submission) -> aborted: {new}; URL still {page.url}")
    r["keyboard"] = "passable" if new and "donation_amount=20" in new[0] else "blocked"
    kurl = new[0].split("widget) ", 1)[-1] if new else None
    out(f"  submitted URL mouse == keyboard: {murl == kurl}\n    mouse: {murl}\n    kb:    {kurl}")
    b.close()


MOB_JS = """() => { const t=document.querySelector('[data-mobile-menu-toggle]'); const m=document.querySelector('[data-mobile-menu]');
  const cs=getComputedStyle(m); const r=m.getBoundingClientRect();
  const ye=document.querySelector('[data-mobile-menu] a[data-open-subnav]');
  return {toggleVisible: t.offsetWidth>0, toggleExpanded:t.getAttribute('aria-expanded'), menuVisible: cs.display!=='none' && cs.visibility!=='hidden' && r.height>0,
          yourEyesExpanded: ye.getAttribute('aria-expanded'), drawerActive: ye.nextElementSibling.classList.contains('is-active')}; }"""


def t_mobile_menu_supplementary(p):
    """Supplementary (not one of the 8 tasks): the hamburger menu only renders at narrow widths."""
    r = RESULTS.setdefault("supplementary-mobile-menu-390px", {})
    target = "/your-eyes/"  # drawer's parent-page link (a.mobile-nav__link--parent)

    def fresh_m():
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        safety.install(ctx)
        page = ctx.new_page()
        page.goto(HOME, wait_until="load", timeout=60000)
        page.wait_for_timeout(3500)
        return b, page

    b, page = fresh_m()
    mouse_dismiss_banner(page)
    out(f"  [mouse] initial {page.evaluate(MOB_JS)}")
    page.locator("[data-mobile-menu-toggle]").click(); page.wait_for_timeout(700)
    out(f"  [mouse] click Menu -> {page.evaluate(MOB_JS)}")
    page.locator("[data-mobile-menu] a[data-open-subnav]", has_text="Your eyes").first.click(); page.wait_for_timeout(800)
    out(f"  [mouse] click 'Your eyes' -> {page.evaluate(MOB_JS)}")
    with page.expect_navigation(timeout=30000):
        page.locator("[data-mobile-menu] a.mobile-nav__link--parent[href='/your-eyes/']").click()
    page.wait_for_load_state("load")
    out(f"  [mouse] click drawer link 'Your eyes' (parent page) -> URL {page.url}")
    r["mouse"] = "completed" if page.url.endswith(target) else "failed"
    b.close()

    b, page = fresh_m()
    kb_dismiss_banner(page)
    ok, n = tab_until(page, lambda d: d.get("label") == "Menu toggle", 15)
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    out(f"  [kb] Enter on Menu toggle -> {page.evaluate(MOB_JS)}; focus={short(ae(page))}")
    ok, n = tab_until(page, lambda d: d.get("text") == "Your eyes" and d.get("exp") is not None, 10)
    page.keyboard.press("Enter"); page.wait_for_timeout(800)
    out(f"  [kb] Enter on 'Your eyes' -> {page.evaluate(MOB_JS)}; focus={short(ae(page))}; URL {page.url}")
    ok, n = tab_until(page, lambda d: d.get("href") == "/your-eyes/" and d.get("exp") is None, 15)
    if ok:
        try:
            with page.expect_navigation(timeout=30000):
                page.keyboard.press("Enter")
            page.wait_for_load_state("load")
        except Exception as e:
            out(f"  [kb] no navigation: {e}")
    out(f"  [kb] Enter -> URL {page.url}")
    r["keyboard"] = "passable" if page.url.endswith(target) else "blocked"
    b.close()


def main():
    with sync_playwright() as p:
        bb = p.chromium.launch(); out(f"Chromium {bb.version}"); bb.close()
        out(f"Start {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} viewport {VIEWPORT}")
        run_task("cookie-banner-reject", t_cookie, p)
        run_task("site-search", t_search, p)
        run_task("menu-your-eyes", menu_task("menu-your-eyes", "Your eyes", "Eye conditions A-Z", "/your-eyes/eye-conditions-az/"), p)
        run_task("menu-practical-support", menu_task("menu-practical-support", "Practical and emotional support", "Money and benefits", "/living-with-sight-loss/money-and-benefits/"), p)
        run_task("menu-get-involved", menu_task("menu-get-involved", "Get involved", "Volunteer", "/get-involved/volunteer/"), p)
        run_task("menu-campaign-with-us", menu_task("menu-campaign-with-us", "Campaign with us", "Accessible voting", "/campaign-with-us/support-a-campaign/accessible-voting/"), p)
        run_task("colour-mode-yellow", t_theme, p)
        run_task("donate-widget-monthly", t_donate, p)
        run_task("supplementary-mobile-menu-390px", t_mobile_menu_supplementary, p)
    out("\nRESULTS " + json.dumps(RESULTS, indent=1))
    out("\nSAFETY LOG (non-analytics):")
    for l in safety.LOG:
        if not safety.is_analytics(l):
            out("  " + l)
    from urllib.parse import urlparse
    hosts = {}
    for l in safety.LOG:
        if safety.is_analytics(l):
            h = urlparse(l.split(" ", 2)[2]).hostname
            hosts[h] = hosts.get(h, 0) + 1
    out(f"  (+ aborted analytics/telemetry POSTs by host: {hosts})")


if __name__ == "__main__":
    main()
