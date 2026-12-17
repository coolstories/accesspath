"""Task: open the "Hamburger" menu (a <nav role=dialog aria-modal=true> whose links are in a display:none div), choose a
menu item, close it. Mouse run and keyboard-only run. The page has no scripts; a click listener and a MutationObserver
are attached only to observe whether anything happens."""
from common import Session, dump

URL = "https://pauljadam.com/demos/aria-modal-bad.html"
PREFIX = "/demos/aria-modal-bad"
OBSERVE = """() => { window.__clicks = []; window.__mutations = 0;
  document.addEventListener('click', e => window.__clicks.push(e.target.tagName + ':' + e.target.textContent.trim()), true);
  new MutationObserver(m => window.__mutations += m.length).observe(document.body, {subtree: true, childList: true, attributes: true}); }"""
STATE = """() => { const d = document.querySelector('nav[role=dialog] > div'); return {
  menu_display: getComputedStyle(d).display, menu_links_visible: [...d.querySelectorAll('a')].filter(a => a.offsetHeight > 0).length,
  clicks: window.__clicks, mutations: window.__mutations, scripts: document.scripts.length, url: location.href }; }"""
res = {"menu_markup": None}

with Session(URL, PREFIX) as s:
    p = s.page
    res["menu_markup"] = p.evaluate("() => document.querySelector('nav').outerHTML")
    res["nav_box"] = p.locator("nav").bounding_box()
    p.evaluate(OBSERVE)
    m = {"initial": p.evaluate(STATE)}
    b = p.locator("button", has_text="Hamburger").bounding_box()
    p.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    p.wait_for_timeout(500)
    m["after_hover"] = p.evaluate(STATE)
    s.click_center("button:has-text('Hamburger')", wait=800)
    m["after_click"] = p.evaluate(STATE)
    s.click_center("button:has-text('Hamburger')", wait=800)
    m["after_second_click"] = p.evaluate(STATE)
    m["aborted"], m["navs"] = s.aborted, s.navs
    res["mouse"] = m

with Session(URL, PREFIX) as s:
    p = s.page
    p.evaluate(OBSERVE)
    log = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    for i in range(7):
        a = s.key("Tab", log)
        if a.startswith("BODY"):
            break
    k = {"tab_cycle": log}
    log = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    for i in range(3):
        s.key("Tab", log)  # Back to Demos, Learn more, Hamburger
    for key in ["Enter", "Space", "ArrowDown", "Tab", "Shift+Tab", "Escape"]:
        s.key(key, log)
        log.append(f"   {p.evaluate(STATE)}")
    k["on_hamburger"] = log
    k["aborted"], k["navs"] = s.aborted, s.navs
    res["keyboard"] = k

dump(res)
