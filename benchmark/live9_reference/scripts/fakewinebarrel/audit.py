"""Reference audit for https://fakewinebarrel.com/ (start page, demo kind).

For each task: (a) mouse attempt on a fresh context/page, (b) keyboard-only attempt on a fresh
context/page (keyboard.press / keyboard.type only; no element.focus()/click() by script).
document.querySelector is used only to *inspect* state, never to act.
The newsletter form is never submitted: safety.py aborts the GET form-submission navigation and logs it.
"""
import json
import os
import sys
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety  # noqa: E402

START = "https://fakewinebarrel.com/"
RESULTS = {}
SUBMITS = []
EMAIL = "test.user@example.com"  # synthetic

ACTIVE_JS = """() => {const e=document.activeElement; if(!e) return null;
 return {tag:e.tagName, id:e.id||'', cls:String(e.className||'').slice(0,40), href:e.getAttribute('href'),
   text:(e.innerText||e.value||e.getAttribute('aria-label')||e.getAttribute('placeholder')||'').trim().replace(/\\s+/g,' ').slice(0,50),
   html:e.outerHTML.slice(0,140)}}"""

# record submit events (not prevented) + their field values
INIT_JS = """
document.addEventListener('submit', e => {
  const f = e.target; window.__recordSubmit && window.__recordSubmit(JSON.stringify({action: f.getAttribute('action'), method: f.method,
    fields: [...f.elements].map(x => ({type: x.type, name: x.name||'', value: x.value, valid: x.checkValidity ? x.checkValidity() : null}))}));
}, true);
"""


def take_submits():
    r = list(SUBMITS)
    SUBMITS.clear()
    return r


def out(*a):
    print(*a, flush=True)


class Nav:
    """Records top-level navigation requests and committed main-frame navigations
    (committed ones also catch navigations served from a speculation-rules prefetch)."""
    def __init__(self, page):
        self.docs = []
        self.committed = []
        page.on("request", lambda r: r.is_navigation_request() and r.frame.parent_frame is None and self.docs.append(r.url))
        page.on("framenavigated", lambda f: f.parent_frame is None and self.committed.append(f.url))


def fresh(browser):
    ctx = browser.new_context(viewport=safety.VIEWPORT)
    safety.install(ctx)
    ctx.expose_function("__recordSubmit", lambda j: SUBMITS.append(json.loads(j)))
    ctx.add_init_script(INIT_JS)
    page = ctx.new_page()
    safety.goto(page, START)
    page.wait_for_timeout(800)
    nav = Nav(page)
    return ctx, page, nav


def active(page):
    return page.evaluate(ACTIVE_JS)


def is_active(page, sel):
    return page.evaluate("s => document.activeElement === document.querySelector(s)", sel)


def tab_to(page, sel, max_tabs=40, key="Tab"):
    for n in range(1, max_tabs + 1):
        page.keyboard.press(key)
        if is_active(page, sel):
            return n
    return None


def outcome(page, nav, prev_url=START):
    for _ in range(30):
        if nav.docs or nav.committed:
            break
        page.wait_for_timeout(200)
    for attempt in range(5):
        try:
            page.wait_for_load_state("load", timeout=20000)
            page.wait_for_timeout(400)
            h = page.evaluate("() => {const h=document.querySelector('h1'); return h? h.innerText.trim().slice(0,80):''}")
            return {"navigation_requests": list(nav.docs), "committed": list(nav.committed), "url": page.url, "title": page.title(), "h1": h}
        except Exception as e:
            err = str(e)[:80]
            page.wait_for_timeout(500)
    return {"navigation_requests": list(nav.docs), "url": page.url, "error": err}


def link_task(browser, tid, sel, desc):
    res = {"task": desc, "selector": sel}
    ctx, page, nav = fresh(browser)
    page.wait_for_timeout(1500)
    safety.pace()
    page.locator(sel).first.click()
    res["mouse"] = outcome(page, nav)
    ctx.close()
    ctx, page, nav = fresh(browser)
    n = tab_to(page, sel)
    res["kb_tabs"] = n
    res["kb_focused"] = active(page)
    if n:
        page.wait_for_timeout(1500)
        safety.pace()
        page.keyboard.press("Enter")
        res["kb"] = outcome(page, nav)
    else:
        res["kb"] = "never focused within 40 Tabs"
    ctx.close()
    RESULTS[tid] = res
    out(f"\n### {tid}: {desc}\n" + json.dumps(res, indent=1, ensure_ascii=False))


def newsletter_task(browser):
    tid = "newsletter-subscribe"
    res = {"task": "enter a (synthetic) email in the newsletter field and press Subscribe (submission aborted)"}
    inp, btn = ".newsletter form input[type=email]", ".newsletter form input[type=submit]"
    # mouse
    ctx, page, nav = fresh(browser)
    res["form"] = page.evaluate("() => document.querySelector('.newsletter form').outerHTML")
    page.locator(inp).click()
    page.keyboard.type(EMAIL)
    n_log = len(safety.LOG)
    page.locator(btn).click()
    page.wait_for_timeout(2500)
    res["mouse"] = {"submit_events": take_submits(), "navigation_requests": nav.docs,
                    "safety_log_new": safety.LOG[n_log:], "url": page.url}
    ctx.close()
    # keyboard: Tab to field, type, Enter
    ctx, page, nav = fresh(browser)
    n = tab_to(page, inp)
    res["kb_tabs_to_field"] = n
    page.keyboard.type(EMAIL)
    n_log = len(safety.LOG)
    page.keyboard.press("Enter")
    page.wait_for_timeout(2500)
    res["kb_enter"] = {"submit_events": take_submits(), "navigation_requests": nav.docs,
                       "safety_log_new": safety.LOG[n_log:], "url": page.url}
    ctx.close()
    # keyboard: Tab to field, type, Tab to Subscribe, Space
    ctx, page, nav = fresh(browser)
    tab_to(page, inp)
    page.keyboard.type(EMAIL)
    page.keyboard.press("Tab")
    res["kb_focused_after_tab"] = active(page)
    n_log = len(safety.LOG)
    page.keyboard.press("Space")
    page.wait_for_timeout(2500)
    res["kb_button_space"] = {"submit_events": take_submits(), "navigation_requests": nav.docs,
                              "safety_log_new": safety.LOG[n_log:], "url": page.url}
    ctx.close()
    RESULTS[tid] = res
    out(f"\n### {tid}\n" + json.dumps(res, indent=1, ensure_ascii=False))


SCROLL_JS = "() => Math.round(window.scrollY)"
RTT_STATE = """() => {const e=document.querySelector('#return-to-top'); const cs=getComputedStyle(e); const r=e.getBoundingClientRect();
  return {cls:e.className, visibility:cs.visibility, opacity:cs.opacity, display:cs.display, tabIndex:e.tabIndex, x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width)}}"""


def return_to_top_task(browser):
    tid = "return-to-top"
    sel = "#return-to-top"
    res = {"task": "CANDIDATE (task-selection check): after scrolling down, use the floating return-to-top button"}
    # mouse
    ctx, page, nav = fresh(browser)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.reload()  # reload once so the page error of the theme script is captured on this page
    page.wait_for_timeout(1500)
    res["page_errors_on_load"] = errs
    res["jquery_handlers"] = page.evaluate("""() => {const d=el=>{const ev=jQuery._data(el,'events'); return ev? Object.keys(ev):null};
        return {window:d(window), rtt:d(document.querySelector('#return-to-top'))}}""")
    res["state_at_load"] = page.evaluate(RTT_STATE)
    page.mouse.move(640, 430)
    page.mouse.wheel(0, 700)
    page.wait_for_timeout(1500)
    res["mouse_scrollY_after_wheel"] = page.evaluate(SCROLL_JS)
    res["state_after_scroll"] = page.evaluate(RTT_STATE)
    res["mouse_rtt_visible_to_playwright"] = page.locator(sel).is_visible()
    # hover where the button would be (bottom-right) and check what is under the pointer
    page.mouse.move(1185 + 22, 860 - 50 - 22)
    res["element_under_pointer_at_button_spot"] = page.evaluate("() => {const e=document.elementFromPoint(1207,788); return e? e.tagName+'#'+e.id+'.'+e.className:null}")
    res["state_on_hover"] = page.evaluate(RTT_STATE)
    if res["mouse_rtt_visible_to_playwright"]:
        page.locator(sel).click()
        page.wait_for_timeout(1500)
        res["mouse_scrollY_after_click"] = page.evaluate(SCROLL_JS)
    else:
        res["mouse_click"] = "not attempted: button stays visibility:hidden/opacity:0, nothing to click"
    ctx.close()
    # keyboard: End to scroll down, then Tab (focus starts at document start -> first focusable is #return-to-top)
    ctx, page, nav = fresh(browser)
    page.keyboard.press("End")
    page.wait_for_timeout(1200)
    res["kb_scrollY_after_End"] = page.evaluate(SCROLL_JS)
    res["kb_state_after_End"] = page.evaluate(RTT_STATE)
    page.keyboard.press("Tab")
    res["kb_focused_after_Tab"] = active(page)
    res["kb_rtt_focused"] = is_active(page, sel)
    res["kb_scrollY_after_Tab"] = page.evaluate(SCROLL_JS)
    if res["kb_rtt_focused"]:
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        res["kb_scrollY_after_Enter"] = page.evaluate(SCROLL_JS)
    res["kb_nav_requests"] = nav.docs
    ctx.close()
    # keyboard 2: Tab down through the page to the last footer link, then keep tabbing to wrap around
    ctx, page, nav = fresh(browser)
    stops = []
    found = None
    for n in range(1, 30):
        page.keyboard.press("Tab")
        a = active(page)
        stops.append(f"{n}:{a['tag']}:{a['id'] or a['text'] or a['href']}")
        if is_active(page, sel):
            found = n
            break
    res["kb2_stops"] = stops
    res["kb2_rtt_reached_at"] = found
    if found:
        res["kb2_scrollY_before_Enter"] = page.evaluate(SCROLL_JS)
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        res["kb2_scrollY_after_Enter"] = page.evaluate(SCROLL_JS)
    ctx.close()
    # keyboard 3 (plain alternative): Home key scrolls to top without the button
    ctx, page, nav = fresh(browser)
    page.keyboard.press("End")
    page.wait_for_timeout(800)
    a = page.evaluate(SCROLL_JS)
    page.keyboard.press("Home")
    page.wait_for_timeout(800)
    res["kb3_End_then_Home"] = [a, page.evaluate(SCROLL_JS)]
    ctx.close()
    RESULTS[tid] = res
    out(f"\n### {tid}\n" + json.dumps(res, indent=1, ensure_ascii=False))


def misc(browser):
    ctx, page, nav = fresh(browser)
    res = page.evaluate("""() => {
      const mt=document.querySelector('.menu-trigger'); const cs=getComputedStyle(mt);
      return {menu_trigger:{display:cs.display, visible: mt.getBoundingClientRect().width>0},
        lateral_nav_visible: document.querySelector('#lateral-nav').getBoundingClientRect().width>0 && getComputedStyle(document.querySelector('#lateral-nav')).visibility!=='hidden',
        page_height: document.documentElement.scrollHeight,
        all_links: [...document.querySelectorAll('a[href]')].map(a=>a.getAttribute('href'))}}""")
    RESULTS["misc"] = res
    out("\n### misc\n" + json.dumps(res, indent=1))
    ctx.close()


LINKS = [
    ("logo-home", "a.intro-homepage__logo", "activate the WB logo link to (re)load the home page"),
    ("nav-about", ".intro-homepage__navigation a[href$='/about/']", "open About from the main navigation"),
    ("nav-wines", ".intro-homepage__navigation a[href$='/wines/']", "open Wines from the main navigation"),
    ("nav-vineyards", ".intro-homepage__navigation a[href$='/vineyards/']", "open Vineyards from the main navigation"),
    ("nav-blog", ".intro-homepage__navigation a[href$='/blog/']", "open Blog from the main navigation"),
    ("nav-contact", ".intro-homepage__navigation a[href$='/contact-us/']", "open Contact from the main navigation"),
    ("hero-contact-us", "a.wine-barrel-button", "open the contact page via the hero 'Contact us' button"),
    ("footer-how-to-contact", "footer a[href$='/contact-us/']", "open the contact page via the footer 'How to contact us' heading link"),
]

if __name__ == "__main__":
    out("audit start", datetime.now(timezone.utc).isoformat())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        out("chromium", browser.version)
        misc(browser)
        for tid, sel, desc in LINKS:
            link_task(browser, tid, sel, desc)
        newsletter_task(browser)
        return_to_top_task(browser)
        browser.close()
    out("\nSAFETY LOG:", json.dumps(safety.LOG, indent=1))
    out("audit end", datetime.now(timezone.utc).isoformat())
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(RESULTS, f, indent=1, ensure_ascii=False)
