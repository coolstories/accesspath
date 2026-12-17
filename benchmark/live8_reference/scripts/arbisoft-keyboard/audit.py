"""Reference audit for arbisoft-keyboard (hand-written, keyboard-only vs mouse).

Each task gets a fresh browser context + page for the MOUSE attempt and another
fresh one for the KEYBOARD attempt. Keyboard attempts use only page.keyboard
(Tab, Shift+Tab, Enter, Space, arrows, Escape, typing); never mouse, never
element.focus()/click() from script. Read-only page.evaluate() is used only to
observe state (activeElement, attributes, text).
"""
import json, os, sys, time, datetime
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safety

URL = "https://dev-accessibility.arbisoft.com/developers-guidelines/operable/keyboard-accessible/keyboard"
VIEW = {"width": 1280, "height": 860}

ACTIVE_JS = """() => { const e = document.activeElement; if (!e) return 'null';
  const t = (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g,' ').slice(0,40);
  return e.tagName.toLowerCase() + (e.id ? '#'+e.id : '') + (e.getAttribute('role') ? '[role='+e.getAttribute('role')+']' : '') + ' "' + t + '"'; }"""

RESULTS = {}
PW = None
BROWSER = None


def out(*a):
    print(*a, flush=True)


def new_page():
    ctx = BROWSER.new_context(viewport=VIEW)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://dev-accessibility.arbisoft.com")
    safety.install(ctx)
    page = ctx.new_page()
    resp = safety.goto(page, URL, wait_until="load")
    out(f"    load {resp.status if resp else None} {page.url}")
    page.wait_for_timeout(2500)  # hydration
    return ctx, page


def active(page):
    return page.evaluate(ACTIVE_JS)


def press(page, key, log, settle=250):
    page.keyboard.press(key)
    page.wait_for_timeout(settle)
    a = active(page)
    log.append(f"{key} -> {a}")
    return a


def tab_to(page, pred_js, log, max_tabs=120, shift=False):
    """Press Tab (or Shift+Tab) until pred_js(activeElement) is true. Returns count or None."""
    key = "Shift+Tab" if shift else "Tab"
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(60)
        if page.evaluate(f"() => {{ const e = document.activeElement; return !!(e && ({pred_js})(e)); }}"):
            a = active(page)
            log.append(f"{key} x{i} -> {a}")
            return i
    log.append(f"{key} x{max_tabs}: target never focused (last: {active(page)})")
    return None


def state(page, js):
    return page.evaluate(js)


def run(task_id, mouse_fn, kb_fn):
    out(f"\n=== TASK {task_id}")
    res = {}
    for mode, fn in (("mouse", mouse_fn), ("keyboard", kb_fn)):
        out(f"  -- {mode}")
        ctx, page = new_page()
        log = []
        try:
            ok = fn(page, log)
        except Exception as e:
            log.append(f"EXCEPTION {type(e).__name__}: {str(e)[:300]}")
            ok = None
        for l in log:
            out("    " + l)
        out(f"  {mode} RESULT: {ok}")
        res[mode] = ok
        ctx.close()
    RESULTS[task_id] = res


# ---------------------------------------------------------------- state probes
MENU_OPEN = """() => { const m = document.getElementById('more-menu'); const b = document.getElementById('more-button');
  const cs = getComputedStyle(m); return {expanded: b.getAttribute('aria-expanded'), display: cs.display, visibility: cs.visibility, cls_visible: m.className.includes('scale-100 visible')}; }"""
SEARCH_STATE = """() => { const i = document.querySelector('header input[role=combobox]'); const lb = document.getElementById(i.getAttribute('aria-controls'));
  return {expanded: i.getAttribute('aria-expanded'), value: i.value, listbox: !!lb,
    options: lb ? [...lb.querySelectorAll('[role=option] a')].map(a => a.getAttribute('href')) : [],
    noResults: lb ? lb.innerText.includes('No results') : null,
    selectedCategory: [...document.querySelectorAll('[role=tablist][aria-label="Search categories"] [role=tab]')].filter(t => t.getAttribute('aria-selected') === 'true').map(t => t.innerText.trim())[0] || null,
    activedescendant: i.getAttribute('aria-activedescendant')}; }"""
TAB_STATE = """() => ({good: document.getElementById('good-example-tab').getAttribute('aria-selected'),
  bad: document.getElementById('bad-example-tab').getAttribute('aria-selected'),
  label: (document.querySelector('#example-panel #code-label')||{}).innerText,
  panelText: document.getElementById('example-panel').innerText.slice(0,160).replace(/\\s+/g,' ')})"""
COPY_STATE = """() => [...document.querySelectorAll('#example-panel button')].map(b => b.innerText.trim())"""
PROGRESS = """() => ({text: [...document.querySelectorAll('span[aria-live=polite]')].map(s => s.innerText).find(t => t.includes('completed')),
  checked: [0,1,2,3,4].map(i => document.getElementById('checklist-'+i).checked)})"""
QUIZ = """() => { const s = [...document.querySelectorAll('div[aria-live=polite]')].map(d => d.innerText).find(t => t.startsWith('Score'));
  const re = [...document.querySelectorAll('button')].some(b => b.innerText.trim() === 'Reattempt');
  return {score: s, reattempt: re}; }"""
PANEL = """() => { const p = document.getElementById('a11y-widget-panel'); const b = document.querySelector('button[aria-controls=a11y-widget-panel]');
  return {expanded: b.getAttribute('aria-expanded'), inert: p.hasAttribute('inert'), ariaHidden: p.getAttribute('aria-hidden'), opacity: getComputedStyle(p).opacity,
    dark: document.documentElement.dataset.a11yDarkContrast,
    darkPressed: ([...p.querySelectorAll('button')].find(x => x.innerText.trim() === 'Dark Contrast')||{getAttribute:()=>null}).getAttribute('aria-pressed')}; }"""

H1_JS = "() => (document.querySelector('h1')||{}).innerText"
IS_MORE = "e => e.id === 'more-button'"
IS_SEARCH = "e => e.matches('header input[role=combobox]') && e.offsetWidth > 0"
IS_GOOD_TAB = "e => e.id === 'good-example-tab'"
IS_COPY = "e => e.closest && e.closest('#example-panel') && e.tagName === 'BUTTON'"
IS_CB0 = "e => e.id === 'checklist-0'"
IS_RESET = "e => e.tagName === 'BUTTON' && e.innerText.trim() === 'Reset'"
IS_A11Y_TOGGLE = "e => e.getAttribute('aria-controls') === 'a11y-widget-panel'"
IS_DARK = "e => e.tagName === 'BUTTON' && e.innerText.trim() === 'Dark Contrast'"
IS_CLOSE_PANEL = "e => e.closest && e.closest('#a11y-widget-panel') && e.innerText.trim().startsWith('Close')"


def quiz_btn_js(q, label):
    return f"e => e.tagName === 'BUTTON' && e.innerText.trim() === '{label}' && [...document.querySelectorAll('button')].filter(b => b.innerText.trim() === '{label}').indexOf(e) === {q}"


# ---------------------------------------------------------------- tasks
def m_menu_open(page, log):
    page.click("#more-button")
    page.wait_for_timeout(400)
    s = state(page, MENU_OPEN); log.append(f"click About Us -> {s}")
    return s["expanded"] == "true" and s["display"] != "none" and s["visibility"] == "visible"


def k_menu_open(page, log):
    if tab_to(page, IS_MORE, log) is None:
        return False
    press(page, "Enter", log, 500)
    s = state(page, MENU_OPEN); log.append(f"state {s}")
    press(page, "ArrowDown", log)
    press(page, "ArrowDown", log)
    return s["expanded"] == "true" and s["display"] != "none" and s["visibility"] == "visible"


def m_menu_close(page, log):
    page.click("#more-button"); page.wait_for_timeout(400)
    log.append(f"click About Us -> {state(page, MENU_OPEN)}")
    page.click("#more-button"); page.wait_for_timeout(400)
    s1 = state(page, MENU_OPEN); log.append(f"click About Us again -> {s1}")
    page.click("#more-button"); page.wait_for_timeout(400)
    page.mouse.click(640, 600); page.wait_for_timeout(400)
    s2 = state(page, MENU_OPEN); log.append(f"reopen, click on page body (640,600) -> {s2}")
    return s1["display"] == "none" and s2["display"] == "none"


def k_menu_close(page, log):
    if tab_to(page, IS_MORE, log) is None:
        return False
    press(page, "Enter", log, 500)
    log.append(f"opened: {state(page, MENU_OPEN)}")
    press(page, "Escape", log, 400)
    s = state(page, MENU_OPEN); log.append(f"after Escape: {s}")
    ok = s["display"] == "none"
    # also observe Tab-out behaviour from last item
    press(page, "Enter", log, 500)
    press(page, "ArrowUp", log)
    press(page, "Tab", log, 400)
    log.append(f"Tab from last menu item -> menu {state(page, MENU_OPEN)}")
    press(page, "Tab", log, 300)
    return ok


def m_search_results(page, log):
    page.click("header input[role=combobox] >> visible=true")
    page.keyboard.type("keyboard", delay=60)
    page.wait_for_timeout(600)
    s = state(page, SEARCH_STATE); log.append(f"click input, type 'keyboard' -> {s}")
    return s["expanded"] == "true" and len(s["options"]) > 0


def k_search_results(page, log):
    if tab_to(page, IS_SEARCH, log) is None:
        return False
    page.keyboard.type("keyboard", delay=60); page.wait_for_timeout(600)
    s = state(page, SEARCH_STATE); log.append(f"type 'keyboard' -> {s}")
    return s["expanded"] == "true" and len(s["options"]) > 0


def m_search_category(page, log):
    page.click("header input[role=combobox] >> visible=true")
    page.keyboard.type("keyboard", delay=60); page.wait_for_timeout(600)
    before = state(page, SEARCH_STATE); log.append(f"type 'keyboard' -> category {before['selectedCategory']} options {len(before['options'])}")
    page.click("[aria-label='Search categories'] [role=tab]:has-text('PMs')"); page.wait_for_timeout(600)
    s = state(page, SEARCH_STATE); log.append(f"click 'PMs' tab -> {s}")
    return s["selectedCategory"] == "PMs" and s["options"] != before["options"]


def k_search_category(page, log):
    if tab_to(page, IS_SEARCH, log) is None:
        return False
    page.keyboard.type("keyboard", delay=60); page.wait_for_timeout(600)
    before = state(page, SEARCH_STATE); log.append(f"type 'keyboard' -> category {before['selectedCategory']} options {len(before['options'])}")
    press(page, "ArrowLeft", log, 600)  # All -> PMs (wraps)
    s = state(page, SEARCH_STATE); log.append(f"after ArrowLeft -> {s}")
    ok1 = s["selectedCategory"] == "PMs" and s["options"] != before["options"]
    # second route: Tab from input to the category tablist and use arrows there
    press(page, "ArrowRight", log, 500)  # back to All
    log.append(f"after ArrowRight -> category {state(page, SEARCH_STATE)['selectedCategory']}")
    return ok1


def m_search_open(page, log):
    page.click("header input[role=combobox] >> visible=true")
    page.keyboard.type("trap", delay=60); page.wait_for_timeout(600)
    s = state(page, SEARCH_STATE); log.append(f"type 'trap' -> {s}")
    target = "/developers-guidelines/operable/keyboard-accessible/no-keyboard-trap"
    page.click(f"[role=option] a[href='{target}']")
    page.wait_for_timeout(3000)
    log.append(f"click result -> url {page.url}; h1 {page.evaluate(H1_JS)}")
    return page.url.endswith(target)


def k_search_open(page, log):
    if tab_to(page, IS_SEARCH, log) is None:
        return False
    page.keyboard.type("trap", delay=60); page.wait_for_timeout(600)
    s = state(page, SEARCH_STATE); log.append(f"type 'trap' -> {s}")
    target = "/developers-guidelines/operable/keyboard-accessible/no-keyboard-trap"
    idx = s["options"].index(target) if target in s["options"] else -1
    log.append(f"target option index {idx}")
    if idx < 0:
        return False
    for _ in range(idx + 1):
        press(page, "ArrowDown", log, 300)
    log.append(f"activedescendant {state(page, SEARCH_STATE)['activedescendant']}")
    page.keyboard.press("Enter")
    try:
        page.wait_for_url("**" + target, timeout=8000)
    except Exception:
        pass
    page.wait_for_timeout(2000)
    log.append(f"Enter -> url {page.url}; h1 {page.evaluate(H1_JS)}")
    return page.url.endswith(target)


def m_tab_bad(page, log):
    page.click("#bad-example-tab"); page.wait_for_timeout(500)
    s = state(page, TAB_STATE); log.append(f"click Bad Example -> {s}")
    return s["bad"] == "true" and "Bad" in (s["label"] or "")


def k_tab_bad(page, log):
    if tab_to(page, IS_GOOD_TAB, log) is None:
        return False
    press(page, "ArrowRight", log, 500)
    s = state(page, TAB_STATE); log.append(f"state {s}")
    return s["bad"] == "true" and "Bad" in (s["label"] or "")


def m_tab_good(page, log):
    page.click("#bad-example-tab"); page.wait_for_timeout(500)
    log.append(f"click Bad Example -> {state(page, TAB_STATE)}")
    page.click("#good-example-tab"); page.wait_for_timeout(500)
    s = state(page, TAB_STATE); log.append(f"click Good Example -> {s}")
    return s["good"] == "true" and "Good" in (s["label"] or "")


def k_tab_good(page, log):
    if tab_to(page, IS_GOOD_TAB, log) is None:
        return False
    press(page, "End", log, 500)
    log.append(f"after End: {state(page, TAB_STATE)}")
    press(page, "Home", log, 500)
    s = state(page, TAB_STATE); log.append(f"after Home: {s}")
    press(page, "ArrowRight", log, 400); press(page, "ArrowLeft", log, 400)
    s2 = state(page, TAB_STATE); log.append(f"after ArrowRight, ArrowLeft: {s2}")
    return s["good"] == "true" and "Good" in (s["label"] or "") and s2["good"] == "true"


def m_copy(page, log):
    page.click("#example-panel button:has-text('Copy Code')"); page.wait_for_timeout(300)
    s = state(page, COPY_STATE)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    log.append(f"click Copy Code -> buttons {s}; clipboard {clip!r}")
    return "Copied!" in s and "button" in clip


def k_copy(page, log):
    if tab_to(page, IS_COPY, log) is None:
        return False
    press(page, "Enter", log, 300)
    s = state(page, COPY_STATE)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    log.append(f"Enter -> buttons {s}; clipboard {clip!r}")
    return "Copied!" in s and "button" in clip


def m_check(page, log):
    page.click("#checklist-0"); page.wait_for_timeout(300)
    s = state(page, PROGRESS); log.append(f"click checkbox 0 -> {s}")
    page.click("#checklist-1-label"); page.wait_for_timeout(300)
    s2 = state(page, PROGRESS); log.append(f"click label of item 1 -> {s2}")
    return s["checked"][0] and s["text"].startswith("1 / 5")


def k_check(page, log):
    if tab_to(page, IS_CB0, log) is None:
        return False
    press(page, "Space", log, 300)
    s = state(page, PROGRESS); log.append(f"Space -> {s}")
    press(page, "Tab", log); press(page, "Space", log, 300)
    log.append(f"Tab, Space -> {state(page, PROGRESS)}")
    return s["checked"][0] and s["text"].startswith("1 / 5")


def m_reset(page, log):
    page.click("#checklist-0"); page.click("#checklist-2"); page.wait_for_timeout(300)
    log.append(f"check items 0,2 -> {state(page, PROGRESS)}")
    page.click("button:has-text('Reset') >> nth=0"); page.wait_for_timeout(300)
    s = state(page, PROGRESS); log.append(f"click Reset -> {s}")
    return not any(s["checked"]) and s["text"].startswith("0 / 5")


def k_reset(page, log):
    if tab_to(page, IS_CB0, log) is None:
        return False
    press(page, "Space", log, 200); press(page, "Tab", log); press(page, "Tab", log); press(page, "Space", log, 200)
    log.append(f"checked items -> {state(page, PROGRESS)}")
    if tab_to(page, IS_RESET, log, max_tabs=10, shift=True) is None:
        return False
    press(page, "Enter", log, 300)
    s = state(page, PROGRESS); log.append(f"Enter on Reset -> {s}")
    return not any(s["checked"]) and s["text"].startswith("0 / 5")


def m_quiz(page, log):
    page.locator("button", has_text="Yes").nth(0).click(); page.wait_for_timeout(400)
    s = state(page, QUIZ)
    fb = page.evaluate("() => [...document.querySelectorAll('p')].map(p=>p.innerText).filter(t => /correct|good example|wrong|incorrect/i.test(t)).slice(0,3)")
    log.append(f"click Q1 Yes -> {s}; feedback {fb}")
    return "Answered: 1 / 3" in s["score"]


def k_quiz(page, log):
    if tab_to(page, quiz_btn_js(0, "Yes"), log) is None:
        return False
    press(page, "Enter", log, 400)
    s = state(page, QUIZ); log.append(f"Enter on Q1 Yes -> {s}")
    return "Answered: 1 / 3" in s["score"]


def m_reattempt(page, log):
    for q in range(3):
        page.locator("button", has_text="Yes").nth(q).click(); page.wait_for_timeout(300)
    s = state(page, QUIZ); log.append(f"click Yes on Q1,Q2,Q3 -> {s}")
    page.click("button:has-text('Reattempt')"); page.wait_for_timeout(400)
    s2 = state(page, QUIZ); log.append(f"click Reattempt -> {s2}")
    return s["reattempt"] and "Answered: 0 / 3" in s2["score"]


def k_reattempt(page, log):
    for q in range(3):
        if tab_to(page, quiz_btn_js(q, "Yes"), log, max_tabs=60) is None:
            return False
        press(page, "Enter", log, 400)
        log.append(f"after Enter on Q{q+1} Yes -> {state(page, QUIZ)}")
    s = state(page, QUIZ)
    if tab_to(page, "e => e.tagName === 'BUTTON' && e.innerText.trim() === 'Reattempt'", log, max_tabs=10) is None:
        tab_to(page, "e => e.tagName === 'BUTTON' && e.innerText.trim() === 'Reattempt'", log, max_tabs=10, shift=True)
    press(page, "Enter", log, 400)
    s2 = state(page, QUIZ); log.append(f"Enter on Reattempt -> {s2}")
    return s["reattempt"] and "Answered: 0 / 3" in s2["score"]


def m_panel_open(page, log):
    page.click("button[aria-controls=a11y-widget-panel]"); page.wait_for_timeout(500)
    s = state(page, PANEL); log.append(f"click floating a11y button -> {s}")
    return s["expanded"] == "true" and not s["inert"] and s["opacity"] == "1"


def k_panel_open(page, log):
    n = tab_to(page, IS_A11Y_TOGGLE, log, max_tabs=200)
    if n is None:
        return False
    press(page, "Enter", log, 500)
    s = state(page, PANEL); log.append(f"Enter -> {s}")
    press(page, "Tab", log)
    # second route: Shift+Tab from page start (fresh focus) is checked in panel-close
    return s["expanded"] == "true" and not s["inert"] and s["opacity"] == "1"


def m_panel_close(page, log):
    page.click("button[aria-controls=a11y-widget-panel]"); page.wait_for_timeout(500)
    log.append(f"open -> {state(page, PANEL)}")
    page.click("#a11y-widget-panel button:has-text('Close')"); page.wait_for_timeout(500)
    s = state(page, PANEL); log.append(f"click Close -> {s}")
    return s["expanded"] == "false" and s["inert"]


def k_panel_close(page, log):
    n = tab_to(page, IS_A11Y_TOGGLE, log, max_tabs=10, shift=True)
    if n is None:
        return False
    press(page, "Enter", log, 500)
    log.append(f"open -> {state(page, PANEL)}")
    press(page, "Tab", log)
    press(page, "Enter", log, 500)
    s = state(page, PANEL); log.append(f"Enter on Close -> {s}")
    ok1 = s["expanded"] == "false" and s["inert"]
    # second route: Escape
    if tab_to(page, IS_A11Y_TOGGLE, log, max_tabs=10, shift=True) is None:
        tab_to(page, IS_A11Y_TOGGLE, log, max_tabs=200)
    press(page, "Enter", log, 500)
    press(page, "Tab", log); press(page, "Tab", log)
    press(page, "Escape", log, 500)
    s2 = state(page, PANEL); log.append(f"reopen, Tab into panel, Escape -> {s2}")
    return ok1


def m_dark(page, log):
    page.click("button[aria-controls=a11y-widget-panel]"); page.wait_for_timeout(500)
    page.click("#a11y-widget-panel button:has-text('Dark Contrast')"); page.wait_for_timeout(500)
    s = state(page, PANEL); log.append(f"open panel, click Dark Contrast -> {s}")
    return s["dark"] == "on" and s["darkPressed"] == "true"


def k_dark(page, log):
    if tab_to(page, IS_A11Y_TOGGLE, log, max_tabs=10, shift=True) is None:
        return False
    press(page, "Enter", log, 500)
    if tab_to(page, IS_DARK, log, max_tabs=15) is None:
        return False
    press(page, "Enter", log, 500)
    s = state(page, PANEL); log.append(f"Enter on Dark Contrast -> {s}")
    return s["dark"] == "on" and s["darkPressed"] == "true"


def main():
    global PW, BROWSER
    PW = sync_playwright().start()
    BROWSER = PW.chromium.launch(headless=True)
    out(f"audit start {datetime.datetime.utcnow().isoformat()}Z chromium {BROWSER.version} viewport {VIEW}")
    tasks = [
        ("about-menu-open", m_menu_open, k_menu_open),
        ("about-menu-close", m_menu_close, k_menu_close),
        ("site-search-show-results", m_search_results, k_search_results),
        ("site-search-category-filter", m_search_category, k_search_category),
        ("site-search-open-in-scope-result", m_search_open, k_search_open),
        ("example-tab-show-bad", m_tab_bad, k_tab_bad),
        ("example-tab-back-to-good", m_tab_good, k_tab_good),
        ("copy-code", m_copy, k_copy),
        ("checklist-tick-item", m_check, k_check),
        ("checklist-reset", m_reset, k_reset),
        ("knowledge-check-answer", m_quiz, k_quiz),
        ("knowledge-check-reattempt", m_reattempt, k_reattempt),
        ("a11y-panel-open", m_panel_open, k_panel_open),
        ("a11y-panel-close", m_panel_close, k_panel_close),
        ("a11y-panel-dark-contrast", m_dark, k_dark),
    ]
    only = sys.argv[1:]
    for tid, m, k in tasks:
        if only and tid not in only:
            continue
        run(tid, m, k)
    out("\n=== SUMMARY")
    for k, v in RESULTS.items():
        out(f"{k}: mouse={v['mouse']} keyboard={v['keyboard']}")
    out("\n=== SAFETY LOG")
    for l in safety.LOG:
        out(l)
    out(f"audit end {datetime.datetime.utcnow().isoformat()}Z")
    BROWSER.close(); PW.stop()


if __name__ == "__main__":
    main()
