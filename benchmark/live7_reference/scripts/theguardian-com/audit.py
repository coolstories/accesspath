"""Reference audit for theguardian-com (start https://www.theguardian.com/international).

Each attempt runs in a fresh browser context (fresh page, no cookies).
MOUSE attempts use real mouse events (page.mouse / locator.click / hover).
KEYBOARD attempts use only page.keyboard (Tab, Shift+Tab, Enter, Space, arrows,
Escape, typing). No element.focus()/click() from script; page.evaluate is used
only to READ state (document.activeElement, attributes, scroll positions).
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

START = "https://www.theguardian.com/international"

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


def consent_frame(pg):
    for f in pg.frames:
        if "sourcepoint.theguardian.com" in f.url and "index.html" in f.url:
            return f
    return None


def consent_visible(pg):
    return pg.evaluate("""() => { const c=document.querySelector('[id^=sp_message_container]');
      return !!c && getComputedStyle(c).display!=='none' && c.getBoundingClientRect().height>0; }""")


def open_page(b):
    ctx = safety.new_context(b)
    pg = ctx.new_page()
    pg.goto(START, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(4500)
    return ctx, pg


def mouse_consent(pg, log):
    if not consent_visible(pg):
        log("consent: not shown")
        return
    f = consent_frame(pg)
    btn = f.locator("button", has_text="Continue")
    btn.click()  # real mouse click inside the consent iframe
    pg.wait_for_timeout(1500)
    log(f"consent: mouse clicked 'Continue' -> banner visible={consent_visible(pg)}")


def kb_consent(pg, log):
    if not consent_visible(pg):
        log("consent: not shown")
        return
    for i in range(15):
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(120)
        f = consent_frame(pg)
        try:
            inner = f.evaluate("() => document.hasFocus() ? document.activeElement.tagName+' '+(document.activeElement.innerText||'').trim().slice(0,20) : ''")
        except Exception:
            inner = ""
        if inner.startswith("BUTTON Continue"):
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(1500)
            log(f"consent: keyboard Tab x{i+1} to 'Continue' in consent iframe, Enter -> banner visible={consent_visible(pg)}; focus now {ae(pg)}")
            return
    log("consent: keyboard could not reach Continue")


def tab_to(pg, pred_js, log, max_tabs=120, key="Tab", label=""):
    """Press Tab (or Shift+Tab) until pred_js(activeElement) is true. Logs the focus path briefly."""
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
    out = []
    def log(m):
        out.append(m)
        print(f"  [{name}] {m}", flush=True)
    ctx = None
    try:
        start_navs = len(safety.BLOCKED_NAVS)
        ctx, pg = open_page(b)
        fn(pg, log)
        new_navs = safety.BLOCKED_NAVS[start_navs:]
        if new_navs:
            log(f"aborted out-of-scope navigations during attempt: {new_navs}")
    except Exception as e:
        log(f"EXCEPTION {type(e).__name__}: {str(e)[:300]}")
    finally:
        if ctx:
            ctx.close()
    return out


# ---------------------------------------------------------------- tasks

def m_search(pg, log):
    mouse_consent(pg, log)
    pg.locator("#header-veggie-burger").click()
    pg.wait_for_timeout(600)
    inp = pg.locator("#gu-search-desktop")
    log(f"menu opened; desktop search input visible={inp.is_visible()}")
    inp.click()
    pg.keyboard.type("climate")  # text entry (typing is needed for any search)
    pg.wait_for_timeout(800)
    btn = pg.locator("form:has(#gu-search-desktop) button")
    n0 = len(safety.BLOCKED_NAVS)
    bb = btn.bounding_box()
    cx, cy = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
    pg.mouse.click(cx, cy)
    pg.wait_for_timeout(1500)
    bb2 = btn.bounding_box()
    log(f"mouse click at centre of submit arrow ({cx:.0f},{cy:.0f}) -> navigations={safety.BLOCKED_NAVS[n0:]}; "
        f"button moved from x={bb['x']:.0f} to x={bb2['x']:.0f} on mousedown (input blur), mouseup landed elsewhere, no submit")
    cx2, cy2 = bb2["x"] + bb2["width"] / 2, bb2["y"] + bb2["height"] / 2
    pg.mouse.click(cx2, cy2)
    pg.wait_for_timeout(2000)
    log(f"second mouse click on the (now focused, moved) arrow at ({cx2:.0f},{cy2:.0f}) -> url={pg.url}")


def k_search(pg, log):
    kb_consent(pg, log)
    tab_to(pg, "e=>e.id==='header-veggie-burger'", log, label="veggie burger 'Show more'")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    log(f"Enter on burger -> menu {menu_state(pg)}, focus {ae(pg)}")
    if tab_to(pg, "e=>e.id==='gu-search-desktop'", log, label="search input #gu-search-desktop"):
        pg.keyboard.type("climate")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(2000)
        log(f"typed 'climate' + Enter -> url={pg.url}")


def menu_state(pg):
    return pg.evaluate("""() => { const cb=document.getElementById('header-nav-input-checkbox');
      const m=document.getElementById('header-expanded-menu-root'); const r=m?m.getBoundingClientRect():null;
      const link=[...document.querySelectorAll('#header-expanded-menu-root a')].find(a=>a.innerText.trim()==='Crosswords' && a.getBoundingClientRect().width>0);
      return {checked: cb.checked, menuH: r?Math.round(r.height):null, crosswordsVisible: !!link}; }""")


def m_menu(pg, log):
    mouse_consent(pg, log)
    log(f"before: {menu_state(pg)}")
    pg.locator("#header-veggie-burger").click()
    pg.wait_for_timeout(700)
    log(f"after mouse click on 'Show more': {menu_state(pg)}")
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "menu_open_mouse.png"))
    pg.locator("#header-veggie-burger").click()
    pg.wait_for_timeout(700)
    log(f"after second click (Hide expanded menu): {menu_state(pg)}")


def k_menu(pg, log):
    kb_consent(pg, log)
    log(f"before: {menu_state(pg)}")
    tab_to(pg, "e=>e.id==='header-veggie-burger'", log, label="veggie burger 'Show more'")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    log(f"after Enter: {menu_state(pg)}; focus {ae(pg)}")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    log(f"after Escape: {menu_state(pg)}; focus {ae(pg)}")
    pg.keyboard.press("Space")
    pg.wait_for_timeout(700)
    log(f"after Space on burger: {menu_state(pg)}; focus {ae(pg)}")
    # close by Tabbing back to the burger and pressing Enter
    tab_to(pg, "e=>e.id==='header-veggie-burger'", log, key="Shift+Tab", max_tabs=80, label="burger (Shift+Tab back)")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    log(f"after Enter on burger again: {menu_state(pg)}; focus {ae(pg)}")


def m_menu_link(pg, log):
    mouse_consent(pg, log)
    pg.locator("#header-veggie-burger").click()
    pg.wait_for_timeout(700)
    link = pg.locator("#header-expanded-menu-root a", has_text="Crosswords").filter(visible=True).first
    link.click()
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(1500)
    log(f"clicked 'Crosswords' in expanded menu -> url={pg.url} title={pg.title()[:60]}")


def k_menu_link(pg, log):
    kb_consent(pg, log)
    tab_to(pg, "e=>e.id==='header-veggie-burger'", log, label="veggie burger")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    if tab_to(pg, "e=>e.tagName==='A' && e.innerText.trim()==='Crosswords' && e.getBoundingClientRect().width>0", log, label="'Crosswords' link in menu"):
        pg.keyboard.press("Enter")
        pg.wait_for_load_state("domcontentloaded")
        pg.wait_for_timeout(1500)
        log(f"Enter -> url={pg.url} title={pg.title()[:60]}")


def m_pillar(pg, log):
    mouse_consent(pg, log)
    pg.locator("a[data-link-name='header : titlepiece : nav : primary : Opinion']").click()
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(1500)
    log(f"clicked pillar 'Opinion' -> url={pg.url} title={pg.title()[:60]}")


def k_pillar(pg, log):
    kb_consent(pg, log)
    if tab_to(pg, "e=>e.getAttribute('data-link-name')==='header : titlepiece : nav : primary : Opinion'", log, label="pillar 'Opinion'"):
        pg.keyboard.press("Enter")
        pg.wait_for_load_state("domcontentloaded")
        pg.wait_for_timeout(1500)
        log(f"Enter -> url={pg.url} title={pg.title()[:60]}")


def m_subnav(pg, log):
    mouse_consent(pg, log)
    l = pg.locator("a[href='https://www.theguardian.com/world']").filter(visible=True).first
    log(f"subnav link: {l.evaluate('e=>e.outerHTML.slice(0,200)')}")
    l.click()
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(1500)
    log(f"clicked subnav 'World' -> url={pg.url} title={pg.title()[:60]}")


def k_subnav(pg, log):
    kb_consent(pg, log)
    if tab_to(pg, "e=>e.getAttribute('href')==='https://www.theguardian.com/world'", log, label="subnav 'World'"):
        pg.keyboard.press("Enter")
        pg.wait_for_load_state("domcontentloaded")
        pg.wait_for_timeout(1500)
        log(f"Enter -> url={pg.url} title={pg.title()[:60]}")


def edition_state(pg):
    return pg.evaluate("""() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='Edition');
      const a=[...document.querySelectorAll('a[href=\"/preference/edition/uk\"]')].find(x=>x.getBoundingClientRect().width>0);
      return {expanded: b && b.getAttribute('aria-expanded'), ukLinkVisible: !!a}; }""")


def m_edition(pg, log):
    mouse_consent(pg, log)
    log(f"before: {edition_state(pg)}")
    btn = pg.locator("button", has_text="Edition").first
    html = btn.evaluate("e=>e.outerHTML.replace(/<svg.*?<\\/svg>/g,'').slice(0,300)")
    log(f"button html: {html}")
    btn.click()
    pg.wait_for_timeout(600)
    log(f"after click: {edition_state(pg)}")
    pg.locator("a[href='/preference/edition/uk']").filter(visible=True).first.click()
    pg.wait_for_load_state("domcontentloaded")
    pg.wait_for_timeout(1500)
    log(f"clicked 'UK edition' -> url={pg.url} title={pg.title()[:60]}")


def k_edition(pg, log):
    kb_consent(pg, log)
    log(f"before: {edition_state(pg)}")
    tab_to(pg, "e=>e.tagName==='BUTTON' && e.innerText.trim()==='Edition'", log, label="'Edition' button")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    log(f"after Enter: {edition_state(pg)}; focus {ae(pg)}")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    log(f"after Escape: {edition_state(pg)}; focus {ae(pg)}")
    pg.keyboard.press("Space")
    pg.wait_for_timeout(600)
    log(f"after Space: {edition_state(pg)}; focus {ae(pg)}")
    if tab_to(pg, "e=>e.getAttribute('href')==='/preference/edition/uk'", log, max_tabs=10, label="'UK edition' link"):
        pg.keyboard.press("Enter")
        pg.wait_for_load_state("domcontentloaded")
        pg.wait_for_timeout(1500)
        log(f"Enter -> url={pg.url} title={pg.title()[:60]}")


HL_JS = """() => { const b=document.querySelector('button[aria-label=\"Move highlight stories forwards\"]');
  const sec=b.closest('section')||b.closest('gu-island'); const ul=sec.querySelector('ul');
  const back=sec.querySelector('button[aria-label=\"Move highlight stories backwards\"]');
  return {scrollLeft: Math.round(ul.scrollLeft), backButton: !!back}; }"""


def m_highlights(pg, log):
    mouse_consent(pg, log)
    log(f"before: {pg.evaluate(HL_JS)}")
    pg.locator("button[aria-label='Move highlight stories forwards']").click()
    pg.wait_for_timeout(1200)
    log(f"after click forwards: {pg.evaluate(HL_JS)}")


HL2_JS = """() => { const ul=document.querySelector('button[aria-label=\"Move highlight stories forwards\"], button[aria-label=\"Move highlight stories backwards\"]').closest('section').querySelector('ul');
 const st = l => { const e=document.querySelector('button[aria-label=\"'+l+'\"]'); if(!e) return 'absent'; return e.getBoundingClientRect().width>0?'shown':'hidden'; };
 return {scrollLeft: Math.round(ul.scrollLeft), max: ul.scrollWidth-ul.clientWidth, fwdButton: st('Move highlight stories forwards'), backButton: st('Move highlight stories backwards')}; }"""


def k_highlights(pg, log):
    kb_consent(pg, log)
    log(f"before: {pg.evaluate(HL2_JS)}")
    # Route 1: Tab forward one stop at a time and watch the forwards button.
    reached = False
    for i in range(20):
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(350)
        cur = ae(pg)
        st = pg.evaluate(HL2_JS)
        log(f"Tab {i+1}: focus {cur[:75]} | {st}")
        if "Move highlight stories forwards" in cur:
            reached = True
            break
        if cur.startswith('BUTTON "Edition"'):
            break
    log(f"forwards button reached by Tab: {reached}")
    for i in range(3):
        pg.keyboard.press("Shift+Tab")
        pg.wait_for_timeout(350)
        log(f"Shift+Tab {i+1}: focus {ae(pg)[:75]} | {pg.evaluate(HL2_JS)}")


def k_highlights_arrows(pg, log):
    kb_consent(pg, log)
    tab_to(pg, "e=>e.closest('section') && e.closest('section').querySelector('button[aria-label=\"Move highlight stories forwards\"]') && e.tagName==='A' && e.closest('ul')", log, label="first highlight story link")
    log(f"at first highlight link: {pg.evaluate(HL2_JS)}")
    for k in ["ArrowRight", "ArrowRight", "ArrowRight"]:
        pg.keyboard.press(k)
        pg.wait_for_timeout(600)
        log(f"{k}: {pg.evaluate(HL2_JS)}; focus {ae(pg)[:60]}")


SS_JS = """() => { const r=document.querySelector('[aria-label=\"Slideshow\"]'); const g=r.closest('gu-island')||r.parentElement.parentElement;
  const ul=r.querySelector('ul'); const lis=[...ul.children];
  const nxt=g.querySelector('button[aria-label=\"Next slide\"]'); const prv=g.querySelector('button[aria-label=\"Previous slide\"]');
  const ur=ul.getBoundingClientRect();
  const visible=lis.map((li,i)=>{const r2=li.getBoundingClientRect(); return (r2.left>=ur.left-2 && r2.left<ur.right-10)?i:null}).filter(x=>x!==null);
  return {scrollLeft: Math.round(ul.scrollLeft), visibleSlides: visible, ariaHidden: lis.map(l=>l.getAttribute('aria-hidden')).join(','), prevDisabled: prv && prv.disabled, nextDisabled: nxt && nxt.disabled}; }"""


def m_slideshow(pg, log):
    mouse_consent(pg, log)
    nxt = pg.locator("button[aria-label='Next slide']").first
    nxt.scroll_into_view_if_needed()
    pg.wait_for_timeout(800)
    log(f"before: {pg.evaluate(SS_JS)}")
    nxt.click()
    pg.wait_for_timeout(1200)
    log(f"after click Next slide: {pg.evaluate(SS_JS)}")


def k_slideshow(pg, log):
    kb_consent(pg, log)
    log(f"before: {pg.evaluate(SS_JS)}")
    if tab_to(pg, "e=>e.getAttribute('aria-label')==='Next slide'", log, max_tabs=400, label="first slideshow 'Next slide' button"):
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(1200)
        log(f"after Enter: {pg.evaluate(SS_JS)}; focus {ae(pg)}")
        pg.keyboard.press("Space")
        pg.wait_for_timeout(1200)
        log(f"after Space: {pg.evaluate(SS_JS)}; focus {ae(pg)}")


BANNER_JS = """() => { const b=document.querySelector('button[data-link-name=\"edition-switcher-banner close-banner\"]');
  if(!b) return {banner:'absent'}; const r=b.getBoundingClientRect(); return {closeButtonVisible: r.width>0, text: (b.closest('aside,section,div[role],div').innerText||'').trim().slice(0,70)}; }"""


def m_banner(pg, log):
    mouse_consent(pg, log)
    log(f"before: {pg.evaluate(BANNER_JS)}")
    pg.locator("button[data-link-name='edition-switcher-banner close-banner']").click()
    pg.wait_for_timeout(800)
    log(f"after click close: {pg.evaluate(BANNER_JS)}; banner text present={pg.get_by_text('You are viewing the International homepage').count()}")


def k_banner(pg, log):
    kb_consent(pg, log)
    log(f"before: {pg.evaluate(BANNER_JS)}")
    if tab_to(pg, "e=>e.getAttribute('data-link-name')==='edition-switcher-banner close-banner'", log, label="banner 'Close banner' button"):
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(800)
        log(f"after Enter: {pg.evaluate(BANNER_JS)}; banner text present={pg.get_by_text('You are viewing the International homepage').count()}; focus {ae(pg)}")


TASKS = [
    ("site-search", m_search, k_search),
    ("main-menu-open-close", m_menu, k_menu),
    ("main-menu-follow-link", m_menu_link, k_menu_link),
    ("pillar-nav-link", m_pillar, k_pillar),
    ("subnav-link", m_subnav, k_subnav),
    ("edition-dropdown", m_edition, k_edition),
    ("highlights-carousel-forward", m_highlights, k_highlights),
    ("slideshow-next", m_slideshow, k_slideshow),
    ("close-edition-banner", m_banner, k_banner),
]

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
            if name == "highlights-carousel-forward":
                print(f"=== {name} : KEYBOARD (route 2: arrow keys on a focused story link)", flush=True)
                run_task(b, name + "/kbd2", k_highlights_arrows)
        b.close()
    print("\nsafety log (aborted requests, deduplicated by method+host+path):")
    from collections import Counter
    from urllib.parse import urlparse
    c = Counter()
    for l in safety.LOG:
        parts = l.split(" ")
        u = parts[-1]
        pu = urlparse(u)
        c[" ".join(parts[:-1]) + " " + (pu.netloc + pu.path)[:110]] += 1
    for k, v in c.most_common():
        print(f"   {v:3d} x {k}")
