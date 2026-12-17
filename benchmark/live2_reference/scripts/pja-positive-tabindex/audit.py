"""Tasks: press the two call-to-action buttons ("Buy our product!" with tabindex=1, "Try a demo!" without tabindex).
The page has no scripts (the buttons are labelled "Fake" by the page); completion = the button receives the click /
activation event (a capturing listener is attached only to observe it). Mouse run and keyboard-only run."""
from common import Session, dump

URL = "https://pauljadam.com/demos/positivetabindexfail.html"
PREFIX = "/demos/positivetabindexfail"
OBSERVE = """() => { window.__clicks = [];
  document.addEventListener('click', e => window.__clicks.push(e.target.tagName + ':' + e.target.textContent.trim()), true); }"""
CLICKS = "() => ({clicks: window.__clicks, scripts: document.scripts.length, url: location.href})"
res = {}

with Session(URL, PREFIX) as s:
    p = s.page
    p.evaluate(OBSERVE)
    m = {}
    s.click_center("button:has-text('Buy our product!')")
    m["after_buy_click"] = p.evaluate(CLICKS)
    s.click_center("button:has-text('Try a demo!')")
    m["after_demo_click"] = p.evaluate(CLICKS)
    m["aborted"], m["navs"] = s.aborted, s.navs
    res["mouse"] = m

with Session(URL, PREFIX) as s:
    p = s.page
    p.evaluate(OBSERVE)
    k = {}
    log = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    for i in range(10):
        a = s.key("Tab", log)
        if a.startswith("BODY"):
            break
    k["tab_cycle_from_top"] = log
    log = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    for i in range(10):
        a = s.key("Shift+Tab", log)
        if a.startswith("BODY"):
            break
    k["shift_tab_cycle_from_top"] = log
    # Task run: from page load, Tab to "Buy our product!" and press Enter; then Tab on to "Try a demo!" and press Space
    log = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    n_buy = n_demo = 0
    while True:
        n_buy += 1
        if "Buy our product" in s.key("Tab", log) or n_buy > 10:
            break
    s.key("Enter", log)
    log.append(f"   {p.evaluate(CLICKS)}")
    while True:
        n_demo += 1
        if "Try a demo" in s.key("Tab", log) or n_demo > 10:
            break
    s.key("Space", log)
    log.append(f"   {p.evaluate(CLICKS)}")
    k["task_run"] = log
    k["tabs_to_buy"], k["tabs_from_buy_to_demo"] = n_buy, n_demo
    k["aborted"], k["navs"] = s.aborted, s.navs
    res["keyboard"] = k

dump(res)
