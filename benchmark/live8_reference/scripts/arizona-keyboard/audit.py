"""Independent keyboard-vs-mouse audit of accessibility.arizona.edu/web-apps/keyboard-accessibility.
Each task: (a) mouse on a fresh page, (b) keyboard only on a fresh page.
No element.focus()/click() via script in keyboard runs; JS is used only to READ state.
"""
import sys, os, json, datetime, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from safety import log, active
from playwright.sync_api import sync_playwright


def rec(task, part, **kw):
    log(f"RESULT {task} {part} {json.dumps(kw)}")


def tab_until(page, pred_js, max_tabs=200, key="Tab"):
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(40)
        if page.evaluate(f"() => {{ const a = document.activeElement; return !!(a && a !== document.body && ({pred_js})); }}"):
            return i
    return None


def fresh(b):
    ctx, page = safety.new_page(b)
    safety.goto(page)
    page.wait_for_timeout(700)
    return ctx, page


def since(mark, word="SAFETY"):
    return [l[:700] for l in safety.LOG[mark:] if word in l]


MENUS = """() => Object.fromEntries([...document.querySelectorAll('nav#block-az-barrio-main-menu li.dropdown')]
   .filter(li => li.querySelector(':scope > .dropdown-menu'))
   .map(li => { const m = li.querySelector(':scope > .dropdown-menu'); const r = m.getBoundingClientRect();
     return [li.querySelector('a').textContent.trim(), {show: m.classList.contains('show'), visible: r.height > 0 && getComputedStyle(m).visibility !== 'hidden', expanded: li.querySelector(':scope > button').getAttribute('aria-expanded')}]; }))"""
WEB_TOGGLE = "nav#block-az-barrio-main-menu a[href='/web-apps'] + button"
TOOLS_TOGGLE = "nav#block-az-barrio-main-menu a[href='/tools-checklists'] + button"
TERT = "() => { const u = document.getElementById('tertiary-interactive-tools'); return {show: u.classList.contains('show'), height: Math.round(u.getBoundingClientRect().height), expanded: document.querySelector('[aria-controls=tertiary-interactive-tools]').getAttribute('aria-expanded')}; }"



SAFE_POINT = """() => { const m = document.querySelector("nav#block-az-barrio-main-menu a[href='/web-apps'] ~ .dropdown-menu").getBoundingClientRect();
  for (const [x, y] of [[1150, 380], [1000, 420], [1200, 600], [950, 650], [1100, 800]]) {
    if (x >= m.left && x <= m.right && y >= m.top && y <= m.bottom) continue;
    const el = document.elementFromPoint(x, y);
    if (el && !el.closest('a,button,input,select,textarea,label,summary,.dropdown-menu')) return [x, y, el.tagName];
  } return null; }"""

def web(page):
    return page.evaluate(MENUS)["Web & Apps"]


# ------------------------------------------------------------------ tasks
def t_search(b):
    ctx, page = fresh(b)
    mark = len(safety.LOG)
    page.click("#edit-keys"); page.keyboard.type("focus order")
    page.click("#edit-submit"); page.wait_for_timeout(1500)
    rec("site-search", "mouse", attempts=since(mark))
    ctx.close()
    ctx, page = fresh(b)
    mark = len(safety.LOG)
    n = tab_until(page, "a.id==='edit-keys'")
    page.keyboard.type("focus order"); page.keyboard.press("Enter"); page.wait_for_timeout(1500)
    rec("site-search", "keyboard", tabs=n, key="Enter in field", attempts=since(mark))
    ctx.close()
    ctx, page = fresh(b)
    mark = len(safety.LOG)
    n = tab_until(page, "a.id==='edit-keys'")
    page.keyboard.type("focus order"); page.keyboard.press("Tab"); f = active(page)
    page.keyboard.press("Space"); page.wait_for_timeout(1500)
    rec("site-search", "keyboard_button", tabs=n, focus=f, key="Space on Search button", attempts=since(mark))
    ctx.close()


PERSONA = "() => ({value: document.getElementById('az-persona-menu-select').value, btn_disabled_class: document.getElementById('az-persona-menu-button').classList.contains('disabled'), aria_disabled: document.getElementById('az-persona-menu-button').getAttribute('aria-disabled')})"


def t_persona(b):
    ctx, page = fresh(b)
    mark = len(safety.LOG)
    page.click("#az-persona-menu-select"); page.wait_for_timeout(300)
    # native <select> popup is not part of the DOM; choose the option the way the popup would
    # Playwright's select_option refuses here because the site sets aria-disabled="true" on the <select>
    # itself; emulate what the native popup does when the user clicks an option: set value, fire input+change.
    page.evaluate("""() => { const s = document.getElementById('az-persona-menu-select');
        s.value = [...s.options].find(o => o.textContent.trim() === 'Developer').value;
        s.dispatchEvent(new Event('input', {bubbles: true})); s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(300)
    st = page.evaluate(PERSONA)
    page.click("#az-persona-menu-button"); page.wait_for_timeout(1500)
    rec("audience-select-go", "mouse", state_after_select=st, attempts=since(mark))
    ctx.close()

    ctx, page = fresh(b)
    mark = len(safety.LOG)
    n = tab_until(page, "a.id==='az-persona-menu-select'")
    page.keyboard.type("Dev"); page.wait_for_timeout(400)
    st = page.evaluate(PERSONA)
    page.keyboard.press("Tab"); page.wait_for_timeout(100); f = active(page)
    page.keyboard.press("Enter"); page.wait_for_timeout(1500)
    rec("audience-select-go", "keyboard", tabs=n, typed="Dev (type-ahead on closed select)", state_after_select=st,
        focus_after_tab=f, key="Enter on Go", attempts=since(mark))
    ctx.close()

    ctx, page = fresh(b)
    mark = len(safety.LOG)
    n = tab_until(page, "a.id==='az-persona-menu-select'")
    for _ in range(4):
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(150)
    st = page.evaluate(PERSONA)
    page.keyboard.press("Escape"); page.wait_for_timeout(200)
    st2 = page.evaluate(PERSONA)
    page.keyboard.press("Tab"); page.wait_for_timeout(100); f = active(page)
    page.keyboard.press("Space"); page.wait_for_timeout(1500)
    rec("audience-select-go", "keyboard_arrows", tabs=n, after_4_arrowdown=st, after_escape=st2, focus_after_tab=f,
        key="Space on Go", attempts=since(mark))
    ctx.close()


def t_submenu(b):
    # mouse: click toggle opens, click again closes, click outside closes, hover opens
    ctx, page = fresh(b)
    s0 = web(page)
    page.click(WEB_TOGGLE); page.wait_for_timeout(500); s1 = web(page)
    page.click(WEB_TOGGLE); page.wait_for_timeout(500); s2 = web(page)
    page.click(WEB_TOGGLE); page.wait_for_timeout(500); s3 = web(page)
    pt = page.evaluate(SAFE_POINT)
    page.mouse.click(pt[0], pt[1]); page.wait_for_timeout(500); s4 = web(page)
    rec("open-web-apps-submenu", "mouse", initial=s0, after_click=s1)
    rec("close-web-apps-submenu", "mouse", after_second_click_on_toggle=s2, reopened=s3, outside_point=pt, after_click_outside=s4)
    page.hover(WEB_TOGGLE); page.wait_for_timeout(600); h1 = web(page)
    page.mouse.move(pt[0], pt[1]); page.wait_for_timeout(800); h2 = web(page)
    page.hover("nav#block-az-barrio-main-menu a[href='/web-apps']"); page.wait_for_timeout(600); h3 = web(page)
    rec("open-web-apps-submenu", "mouse_hover", after_hover_on_toggle=h1, after_mouse_leaves=h2, after_hover_on_parent_link=h3)
    ctx.close()

    # keyboard
    ctx, page = fresh(b)
    n = tab_until(page, "a.matches(\"nav#block-az-barrio-main-menu a[href='/web-apps'] + button\")")
    f0 = active(page)
    page.keyboard.press("Enter"); page.wait_for_timeout(500); s1 = web(page); f1 = active(page)
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(200); f2 = active(page)
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(200); f3 = active(page)
    rec("open-web-apps-submenu", "keyboard", tabs=n, focus=f0, key="Enter", state=s1, focus_after=f1,
        arrowdown1=f2, arrowdown2=f3)
    page.keyboard.press("Escape"); page.wait_for_timeout(500); s2 = web(page); f4 = active(page)
    page.keyboard.press("Space"); page.wait_for_timeout(500); s3 = web(page)
    page.keyboard.press("Space"); page.wait_for_timeout(500); s4 = web(page)
    rec("close-web-apps-submenu", "keyboard", key="Escape", state=s2, focus_after_escape=f4,
        reopen_with_space=s3, close_with_space_on_toggle=s4)
    # does Tab out of the open menu close it?
    page.keyboard.press("Enter"); page.wait_for_timeout(400)
    seq = []
    for i in range(12):
        page.keyboard.press("Tab"); page.wait_for_timeout(120)
        seq.append((active(page), web(page)["show"]))
    rec("close-web-apps-submenu", "keyboard_tab_through", sequence=seq)
    ctx.close()


def t_submenu_link(b):
    ctx, page = fresh(b)
    mark = len(safety.LOG)
    page.click(WEB_TOGGLE); page.wait_for_timeout(500)
    safety.pace()
    with page.expect_navigation(timeout=15000) as nav:
        page.click("nav#block-az-barrio-main-menu a.dropdown-item[href='/web-apps/keyboard-accessibility']")
    resp = nav.value
    page.wait_for_timeout(500)
    rec("follow-submenu-link", "mouse", url=page.url, status=resp.status if resp else None, attempts=since(mark))
    ctx.close()

    ctx, page = fresh(b)
    mark = len(safety.LOG)
    n = tab_until(page, "a.matches(\"nav#block-az-barrio-main-menu a[href='/web-apps'] + button\")")
    page.keyboard.press("Enter"); page.wait_for_timeout(400)
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(200)
    f = active(page)
    safety.pace()
    with page.expect_navigation(timeout=15000) as nav:
        page.keyboard.press("Enter")
    resp = nav.value
    page.wait_for_timeout(500)
    rec("follow-submenu-link", "keyboard", tabs=n, keys="Enter on toggle, ArrowDown, Enter", focus_before_enter=f,
        url=page.url, status=resp.status if resp else None, attempts=since(mark))
    ctx.close()


def t_tertiary(b):
    ctx, page = fresh(b)
    page.click(TOOLS_TOGGLE); page.wait_for_timeout(500)
    t0 = page.evaluate(TERT)
    page.click("[aria-controls=tertiary-interactive-tools]"); page.wait_for_timeout(700)
    t1 = page.evaluate(TERT); m1 = page.evaluate(MENUS)["Tools & Checklists"]
    page.click("[aria-controls=tertiary-interactive-tools]"); page.wait_for_timeout(700)
    t2 = page.evaluate(TERT); m2 = page.evaluate(MENUS)["Tools & Checklists"]
    rec("expand-interactive-tools-submenu", "mouse", before=t0, after_click=t1, parent_menu=m1)
    rec("collapse-interactive-tools-submenu", "mouse", after_second_click=t2, parent_menu=m2)
    ctx.close()

    ctx, page = fresh(b)
    n = tab_until(page, "a.matches(\"nav#block-az-barrio-main-menu a[href='/tools-checklists'] + button\")")
    page.keyboard.press("Enter"); page.wait_for_timeout(500)
    m = page.evaluate(MENUS)["Tools & Checklists"]
    # try ArrowDown first (Bootstrap menu keys), then Tab
    trail = []
    for i in range(8):
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(120); trail.append(active(page))
        if page.evaluate("() => document.activeElement.getAttribute('href') === '/tools-checklists/interactive-tools'"):
            break
    on_toggle_by_arrows = page.evaluate("() => document.activeElement.getAttribute('aria-controls') === 'tertiary-interactive-tools'")
    n2 = tab_until(page, "a.getAttribute('aria-controls')==='tertiary-interactive-tools'", max_tabs=2)
    f = active(page)
    if n2 is None:
        rec("expand-interactive-tools-submenu", "keyboard_abort", trail=trail, focus=f)
        ctx.close(); return
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    t1 = page.evaluate(TERT); m1 = page.evaluate(MENUS)["Tools & Checklists"]
    page.keyboard.press("Tab"); page.wait_for_timeout(150); f_next = active(page)
    rec("expand-interactive-tools-submenu", "keyboard", tabs=n, parent_after_enter=m, arrowdown_trail=trail,
        arrows_reached_toggle=on_toggle_by_arrows, tabs_from_last_arrow_item=n2, focus=f, key="Enter", after=t1,
        parent_menu=m1, next_tab=f_next)
    page.keyboard.press("Shift+Tab"); page.wait_for_timeout(150); fb = active(page)
    page.keyboard.press("Enter"); page.wait_for_timeout(700)
    t2 = page.evaluate(TERT); m2 = page.evaluate(MENUS)["Tools & Checklists"]
    page.keyboard.press("Space"); page.wait_for_timeout(700); t3 = page.evaluate(TERT)
    page.keyboard.press("Space"); page.wait_for_timeout(700); t4 = page.evaluate(TERT)
    rec("collapse-interactive-tools-submenu", "keyboard", focus=fb, key="Enter", after=t2, parent_menu=m2,
        space_reopen=t3, space_close=t4)
    ctx.close()


RAD = "() => ({yes: document.getElementById('edit-helpful-yes').checked, no: document.getElementById('edit-helpful-no').checked})"


def t_radio(b):
    ctx, page = fresh(b)
    page.click("label[for=edit-helpful-yes]"); page.wait_for_timeout(200); r1 = page.evaluate(RAD)
    page.click("#edit-helpful-no"); page.wait_for_timeout(200); r2 = page.evaluate(RAD)
    rec("answer-was-this-helpful", "mouse", after_click_yes_label=r1, after_click_no_radio=r2)
    ctx.close()
    ctx, page = fresh(b)
    n = tab_until(page, "a.id==='edit-helpful-yes' || a.id==='edit-helpful-no'")
    f = active(page)
    page.keyboard.press("Space"); page.wait_for_timeout(200); r1 = page.evaluate(RAD)
    page.keyboard.press("ArrowRight"); page.wait_for_timeout(200); r2 = page.evaluate(RAD); f2 = active(page)
    page.keyboard.press("ArrowLeft"); page.wait_for_timeout(200); r3 = page.evaluate(RAD)
    rec("answer-was-this-helpful", "keyboard", tabs=n, focus=f, space=r1, arrowright=r2, focus_after_arrow=f2, arrowleft=r3)
    ctx.close()


def t_feedback_submit(b):
    ctx, page = fresh(b)
    mark = len(safety.LOG)
    a0 = page.evaluate("() => document.querySelector('form.webform-submission-form').getAttribute('action')")
    page.click("label[for=edit-helpful-no]")
    page.click("#edit-comments"); page.keyboard.type("Synthetic audit text")
    page.click("#edit-actions-submit"); page.wait_for_timeout(2500)
    a1 = page.evaluate("() => document.querySelector('form.webform-submission-form').getAttribute('action')")
    msgs = page.evaluate("() => [...document.querySelectorAll('[role=alert], .messages, .alert, .form-item--error-message, .invalid-feedback')].map(e => e.textContent.trim().slice(0,150)).filter(Boolean)")
    rec("send-page-feedback", "mouse", action_before_interaction=a0, action_at_end=a1, attempts=since(mark), messages=msgs)
    ctx.close()

    ctx, page = fresh(b)
    mark = len(safety.LOG)
    n = tab_until(page, "a.id==='edit-helpful-yes' || a.id==='edit-helpful-no'")
    page.keyboard.press("ArrowRight"); page.wait_for_timeout(150)  # selects "No"
    r = page.evaluate(RAD)
    page.keyboard.press("Tab"); f1 = active(page)
    page.keyboard.type("Synthetic audit text")
    trail = []
    for i in range(6):
        page.keyboard.press("Tab"); page.wait_for_timeout(80)
        trail.append(active(page))
        if page.evaluate("() => document.activeElement.id === 'edit-actions-submit'"):
            break
    a1 = page.evaluate("() => document.querySelector('form.webform-submission-form').getAttribute('action')")
    page.keyboard.press("Enter"); page.wait_for_timeout(2500)
    msgs = page.evaluate("() => [...document.querySelectorAll('[role=alert], .messages, .alert, .form-item--error-message, .invalid-feedback')].map(e => e.textContent.trim().slice(0,150)).filter(Boolean)")
    rec("send-page-feedback", "keyboard", tabs=n, radios=r, focus_after_tab=f1, tab_trail_to_submit=trail,
        action_before_submit=a1, key="Enter on Send feedback", attempts=since(mark), messages=msgs)
    ctx.close()


BTT = "() => { const bt = document.getElementById('az-js-back-to-top'); return {y: Math.round(scrollY), invisible: bt.classList.contains('invisible'), visibility: getComputedStyle(bt).visibility}; }"


def t_back_to_top(b):
    ctx, page = fresh(b)
    s0 = page.evaluate(BTT)
    page.mouse.move(640, 500); page.mouse.wheel(0, 3000); page.wait_for_timeout(1000)
    s1 = page.evaluate(BTT)
    page.click("#az-js-back-to-top"); page.wait_for_timeout(1500)
    rec("back-to-top", "mouse", initial=s0, after_scroll=s1, after_click=page.evaluate(BTT))
    ctx.close()

    ctx, page = fresh(b)
    n = tab_until(page, "a.id==='az-js-back-to-top'", max_tabs=250)
    s1 = page.evaluate(BTT)
    page.keyboard.press("Enter"); page.wait_for_timeout(1500)
    s2 = page.evaluate(BTT); f = active(page)
    page.keyboard.press("Tab"); page.wait_for_timeout(150)
    rec("back-to-top", "keyboard", tabs=n, before=s1, key="Enter", after=s2, focus_after=f, next_tab=active(page))
    ctx.close()
    # second keyboard route: End key / Home key scrolling (not the button) for comparison
    ctx, page = fresh(b)
    page.keyboard.press("End"); page.wait_for_timeout(1000); e = page.evaluate(BTT)
    page.keyboard.press("Home"); page.wait_for_timeout(1000); h = page.evaluate(BTT)
    rec("back-to-top", "keyboard_home_key", after_end=e, after_home=h)
    ctx.close()


def t_focus_order(b):
    # record the full forward tab order once (for notes: skip link, hidden honeypot field, etc.)
    ctx, page = fresh(b)
    order = []
    for i in range(1, 140):
        page.keyboard.press("Tab"); page.wait_for_timeout(25)
        a = active(page)
        order.append(a)
        if a and a.startswith("body"):
            break
    rec("tab-order", "keyboard", count=len(order), order=order)
    ctx.close()


def t_tab_into_closed_menu(b):
    # Are closed submenu items in the Tab order, and are they visible when focused?
    ctx, page = fresh(b)
    n0 = tab_until(page, "a.matches(\"nav#block-az-barrio-main-menu a[href='/web-apps']\")")
    st_link = web(page)
    n = tab_until(page, "a.matches(\"nav#block-az-barrio-main-menu a[href='/web-apps'] + button\")")
    st0 = web(page)
    rows = []
    for i in range(6):
        page.keyboard.press("Tab"); page.wait_for_timeout(150)
        info = page.evaluate("""() => { const a = document.activeElement; const r = a.getBoundingClientRect();
            const vis = r.width > 0 && r.height > 0 && getComputedStyle(a).visibility !== 'hidden';
            const el = vis ? document.elementFromPoint(r.left + r.width/2, r.top + r.height/2) : null;
            return {text: a.textContent.trim().slice(0,40), rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)], visible: vis, on_top: !!el && (el === a || a.contains(el))}; }""")
        info["web_menu"] = web(page)
        rows.append(info)
    rec("tab-into-closed-menu", "keyboard", tabs_to_web_link=n0, menu_when_parent_link_focused=st_link, then_tabs_to_toggle=n, menu_when_toggle_focused=st0, rows=rows)
    ctx.close()


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        log(f"START {datetime.datetime.utcnow().isoformat()}Z chromium {b.version} viewport 1280x860")
        for fn in [t_focus_order, t_tab_into_closed_menu, t_search, t_persona, t_submenu, t_submenu_link, t_tertiary, t_radio,
                   t_feedback_submit, t_back_to_top]:
            log(f"== {fn.__name__}")
            try:
                fn(b)
            except Exception as e:
                log(f"ERROR in {fn.__name__}: {type(e).__name__}: {str(e)[:400]}")
        b.close()
        c = collections.Counter(safety.QUIET)
        log(f"third-party non-GET requests aborted (not printed individually): {dict(c)}")
        log(f"END {datetime.datetime.utcnow().isoformat()}Z")


if __name__ == "__main__":
    main()
