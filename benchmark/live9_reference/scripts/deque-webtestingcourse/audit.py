"""Reference audit for http://webtestingcourse.dequecloud.com/ (start page, demo kind).

For each task: (a) mouse attempt on a fresh context/page, (b) keyboard-only attempt on a
fresh context/page (keyboard.press / keyboard.type only; no element.focus()/click() by script).
document.querySelector is used only to *inspect* state (e.g. compare activeElement), never to act.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety  # noqa: E402

START = "http://webtestingcourse.dequecloud.com/"
RESULTS = {}

ACTIVE_JS = """() => {const e=document.activeElement; if(!e) return null;
 return {tag:e.tagName, id:e.id||'', cls:String(e.className||'').slice(0,40), href:e.getAttribute('href'),
   text:(e.innerText||e.value||e.getAttribute('aria-label')||e.getAttribute('alt')||'').trim().replace(/\\s+/g,' ').slice(0,50),
   html:e.outerHTML.slice(0,120)}}"""


def out(*a):
    print(*a, flush=True)


def fresh(browser):
    ctx = browser.new_context(viewport=safety.VIEWPORT)
    safety.install(ctx)
    page = ctx.new_page()
    safety.goto(page, START)
    page.wait_for_timeout(800)
    return ctx, page


def active(page):
    return page.evaluate(ACTIVE_JS)


def is_active(page, sel):
    return page.evaluate("s => document.activeElement === document.querySelector(s)", sel)


def tab_to(page, sel, max_tabs=60, key="Tab"):
    """Press Tab until activeElement is the element matched by sel. Returns count or None."""
    for n in range(1, max_tabs + 1):
        page.keyboard.press(key)
        if is_active(page, sel):
            return n
    return None


def outcome(page, prev_url=START):
    # wait (up to 6 s) for a navigation away from prev_url, then for load
    for _ in range(30):
        if page.url != prev_url:
            break
        page.wait_for_timeout(200)
    for attempt in range(5):
        try:
            page.wait_for_load_state("load", timeout=15000)
            page.wait_for_timeout(300)
            h = page.evaluate("() => {const h=document.querySelector('#content h1')||document.querySelector('#content h2')||document.querySelector('#intro h3')||document.querySelector('h1'); return h? h.innerText.trim().slice(0,80):''}")
            return {"url": page.url, "title": page.title(), "first_heading": h}
        except Exception as e:
            err = str(e)[:80]
            page.wait_for_timeout(500)
    return {"url": page.url, "error": err}


def link_task(browser, tid, sel, desc):
    res = {"task": desc, "selector": sel}
    # mouse
    ctx, page = fresh(browser)
    page.wait_for_timeout(1500)
    safety.pace()
    page.locator(sel).first.click()
    res["mouse"] = outcome(page)
    ctx.close()
    # keyboard
    ctx, page = fresh(browser)
    n = tab_to(page, sel)
    res["kb_tabs"] = n
    res["kb_focused"] = active(page)
    if n:
        page.wait_for_timeout(1500)
        safety.pace()
        page.keyboard.press("Enter")
        res["kb"] = outcome(page)
    else:
        res["kb"] = "never focused within 60 Tabs"
    ctx.close()
    RESULTS[tid] = res
    out(f"\n### {tid}: {desc}\n" + json.dumps(res, indent=1, ensure_ascii=False))


def search_task(browser):
    tid = "site-search"
    res = {"task": "search the site for 'laptop'"}
    ctx, page = fresh(browser)
    inp = page.locator("#topbar input[name=q]")
    res["initial_value"] = inp.input_value()
    inp.click()
    res["mouse_value_after_click"] = inp.input_value()
    page.keyboard.type("laptop")  # typing text after a mouse click is the normal mouse-user flow
    page.wait_for_timeout(1200)
    safety.pace()
    page.locator("#go").click()
    res["mouse"] = outcome(page)
    res["mouse_results_snippet"] = page.evaluate("() => document.body.innerText.replace(/\\s+/g,' ').slice(0,600)")
    ctx.close()
    # keyboard: Tab to field, type, Enter
    ctx, page = fresh(browser)
    n = tab_to(page, "#topbar input[name=q]")
    res["kb_tabs_to_field"] = n
    res["kb_value_on_focus"] = page.locator("#topbar input[name=q]").input_value()
    page.keyboard.type("laptop")
    page.wait_for_timeout(1200)
    safety.pace()
    page.keyboard.press("Enter")
    res["kb_enter"] = outcome(page)
    ctx.close()
    # keyboard alt: Tab to field, type, Tab to GO, Space
    ctx, page = fresh(browser)
    tab_to(page, "#topbar input[name=q]")
    page.keyboard.type("laptop")
    page.keyboard.press("Tab")
    res["kb_alt_focused_after_tab"] = active(page)
    page.wait_for_timeout(1200)
    safety.pace()
    page.keyboard.press("Space")
    res["kb_go_space"] = outcome(page)
    ctx.close()
    RESULTS[tid] = res
    out(f"\n### {tid}\n" + json.dumps(res, indent=1, ensure_ascii=False))


def photo_credits_task(browser):
    tid = "photo-credits"
    sel = "span.pseudolink"
    res = {"task": "open Photo Credits page via footer item"}
    ctx, page = fresh(browser)
    res["element"] = page.evaluate("s => {const e=document.querySelector(s); return {html:e.outerHTML, tabIndex:e.tabIndex, role:e.getAttribute('role'), cursor:getComputedStyle(e).cursor}}", sel)
    page.wait_for_timeout(1500)
    safety.pace()
    page.locator(sel).click()
    res["mouse"] = outcome(page)
    # does the target page contain an accessible link to itself / is the footer the same?
    res["photocredits_page_links"] = page.evaluate("() => [...document.querySelectorAll('a[href*=photocredits]')].map(a=>a.outerHTML)")
    ctx.close()
    # keyboard: full Tab cycle forwards, record every focus stop; check span ever focused
    ctx, page = fresh(browser)
    stops = []
    hit = False
    for n in range(1, 50):
        page.keyboard.press("Tab")
        a = active(page)
        stops.append(f"{n}:{a['tag']}:{a['text'] or a['href']}")
        if is_active(page, sel):
            hit = True
            break
        if a["tag"] == "BODY" and n > 2:
            break
    res["kb_forward_stops"] = stops
    res["kb_span_focused_forward"] = hit
    # backward cycle
    stops_b = []
    hit_b = False
    for n in range(1, 50):
        page.keyboard.press("Shift+Tab")
        a = active(page)
        stops_b.append(f"{n}:{a['tag']}:{a['text'] or a['href']}")
        if is_active(page, sel):
            hit_b = True
            break
        if a["tag"] == "BODY" and n > 2:
            break
    res["kb_span_focused_backward"] = hit_b
    res["kb_backward_first_stops"] = stops_b[:6]
    # Focus the link right before it (Sample Issue Template), press Tab once: where does focus go?
    n = tab_to(page, "a[href='/sampleissuetemplate.php']")
    page.keyboard.press("Tab")
    res["kb_after_sample_issue_template_tab"] = active(page)
    # try Enter / Space with focus at that point (focus is on next link, so just observe no nav to photocredits)
    res["kb_url_now"] = page.url
    ctx.close()
    # keyboard other route: Desktops nav link -> desktops.php sidebar "Test Course Materials" <a href=/photocredits.php>
    ctx, page = fresh(browser)
    n1 = tab_to(page, "#topnav a[href='/desktops.php']")
    page.wait_for_timeout(1500)
    safety.pace()
    page.keyboard.press("Enter")
    res["kb_alt_step1"] = {"tabs": n1, "outcome": outcome(page)}
    sel2 = "#column a[href='/photocredits.php']"
    n2 = tab_to(page, sel2)
    res["kb_alt_step2"] = {"tabs": n2, "focused": active(page)}
    if n2:
        page.wait_for_timeout(1500)
        safety.pace()
        page.keyboard.press("Enter")
        res["kb_alt_outcome"] = outcome(page, prev_url=START + "desktops.php")
    ctx.close()
    RESULTS[tid] = res
    out(f"\n### {tid}\n" + json.dumps(res, indent=1, ensure_ascii=False))


def other_route_check(browser):
    """Look for an alternative focusable route to /photocredits.php on in-scope pages one link away
    and in the site search results."""
    res = {}
    ctx = browser.new_context(viewport=safety.VIEWPORT)
    safety.install(ctx)
    page = ctx.new_page()
    for path in ["support.php", "contact.php", "laptopsandnotebooks.php", "desktops.php", "cart.php",
                 "search.php?q=photo&go=GO", "search.php?q=credits&go=GO"]:
        safety.goto(page, START + path)
        res[path] = page.evaluate("""() => ({
          a_links: [...document.querySelectorAll('a[href*=photocredits]')].map(a=>a.outerHTML),
          pseudolink: [...document.querySelectorAll('.pseudolink')].map(e=>e.outerHTML.slice(0,120)),
          title: document.title})""")
    ctx.close()
    RESULTS["photo-credits-other-routes"] = res
    out("\n### other routes to photocredits\n" + json.dumps(res, indent=1, ensure_ascii=False))


def tab_coverage(browser):
    """All in-scope anchors on the start page: are they all in the Tab sequence?"""
    ctx, page = fresh(browser)
    n_links = page.evaluate("() => document.querySelectorAll('a[href]').length")
    seen = set()
    for n in range(1, 60):
        page.keyboard.press("Tab")
        idx = page.evaluate("() => [...document.querySelectorAll('a[href]')].indexOf(document.activeElement)")
        if idx >= 0:
            seen.add(idx)
        if page.evaluate("() => document.activeElement === document.body") and n > 2:
            break
    RESULTS["tab-coverage"] = {"anchors": n_links, "anchors_reached_by_tab": len(seen)}
    out("\n### tab coverage\n" + json.dumps(RESULTS["tab-coverage"]))
    ctx.close()


LINKS = [
    ("nav-home", "#topnav a[href='/index.php']", "open Home from the top navigation"),
    ("nav-laptops", "#topnav a[href='/laptopsandnotebooks.php']", "open Laptops & Notebooks from the top navigation"),
    ("nav-desktops", "#topnav a[href='/desktops.php']", "open Desktops from the top navigation"),
    ("nav-cart", "#topnav a[href='/cart.php']", "open Cart from the top navigation"),
    ("nav-support", "#topnav a[href='/support.php']", "open Support from the top navigation"),
    ("nav-contact", "#topnav a[href='/contact.php']", "open Contact from the top navigation"),
    ("image-link-desktops", "#imageline li:first-child a", "open Desktops via the first image link in the image strip"),
    ("footer-laptop1", "#footer a[href='laptop1.php']", "open the Fregatte 17 laptop page from the footer"),
    ("footer-desktop1", "#footer a[href='desktop1.php']", "open the Beschissen 750 desktop page from the footer"),
    ("footer-dragon", "#footer a[href='/dragoncheatsheet.php']", "open the Dragon Cheat Sheet from the footer"),
    ("footer-jaws", "#footer a[href='/jawscheatsheet.php']", "open the JAWS Cheat Sheet from the footer"),
    ("footer-testcase", "#footer a[href='/sampletestcasetemplate.php']", "open the Sample Test Case Template from the footer"),
    ("footer-issue", "#footer a[href='/sampleissuetemplate.php']", "open the Sample Issue Template from the footer"),
]

if __name__ == "__main__":
    out("audit start", datetime.now(timezone.utc).isoformat())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        out("chromium", browser.version)
        search_task(browser)
        for tid, sel, desc in LINKS:
            link_task(browser, tid, sel, desc)
        photo_credits_task(browser)
        other_route_check(browser)
        tab_coverage(browser)
        browser.close()
    out("\nSAFETY LOG:", json.dumps(safety.LOG, indent=1))
    out("audit end", datetime.now(timezone.utc).isoformat())
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(RESULTS, f, indent=1, ensure_ascii=False)
