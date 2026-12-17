"""Independent keyboard-vs-mouse audit of https://broken-workshop.dequelabs.com/ (demo page).

Every attempt runs in a fresh browser context with the safety helper installed
(POST/PUT/PATCH/DELETE, WebSockets and out-of-scope top-level navigation aborted
and logged). Keyboard attempts use page.keyboard only. All recipe forms on this
page are client-side React state (no network request); every request made during
each attempt is logged to prove that.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright

START = "https://broken-workshop.dequelabs.com/"
DLG = ".dqpl-modal.dqpl-dialog-show"

DESC_JS = r"""
() => {
  const e = document.activeElement;
  if (!e || e === document.body) return 'BODY';
  let s = e.tagName.toLowerCase();
  if (e.id) s += '#' + e.id;
  const c = (e.getAttribute('class')||'').trim();
  if (c) s += '.' + c.split(/\s+/).slice(0,2).join('.');
  if (e.getAttribute('role')) s += '[role=' + e.getAttribute('role') + ']';
  if (e.getAttribute('aria-label')) s += '[aria-label=' + e.getAttribute('aria-label') + ']';
  const t = (e.innerText || e.value || '').trim().replace(/\s+/g,' ').slice(0,40);
  if (t) s += ' "' + t + '"';
  if (e.tagName === 'DIV' && e.querySelector('img.edit')) s += ' [pencil edit wrapper]';
  const card = e.closest('.Recipes__card'); if (card) s += ' [card ' + card.getAttribute('data-testid') + ']';
  if (e.closest('.dqpl-dialog-show')) s += ' [in open dialog]';
  return s;
}
"""

STATE_JS = r"""
() => {
  const d = document.querySelector('.dqpl-modal.dqpl-dialog-show');
  const stats = [...document.querySelectorAll('.Stat')].map(s => (s.querySelector('.Stat__label')||{}).innerText + '=' +
       ((s.querySelector('.Histogram__value')||s.querySelector('.Stat__value span')||{}).innerText||'').trim());
  let dlg = null;
  if (d) {
    dlg = {heading: (d.querySelector('.dqpl-modal-heading')||{}).innerText,
           ingredient_inputs: [...d.querySelectorAll('[data-testid=ingredients] input, [data-testid=ingredients] textarea')].map(i=>i.value),
           instruction_inputs: [...d.querySelectorAll('[data-testid=instructions] input, [data-testid=instructions] textarea')].length,
           ingredient_items: d.querySelectorAll('[data-testid=ingredients] li').length,
           yum: (d.querySelector('input[type=number]')||{}).value,
           grease: (d.querySelector('#grease-fire')||{}).checked};
  }
  return {dialog_open: !!d, dialog: dlg, stats};
}
"""


def new_ctx(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    safety.install(ctx)
    return ctx


def open_start(ctx):
    page = ctx.new_page()
    page._reqs = []
    page.on("request", lambda r: page._reqs.append(f"{r.method} {r.resource_type} {r.url}")
            if r.resource_type in ("xhr", "fetch", "document", "websocket") else None)
    safety.goto(page, START)
    page.wait_for_selector("[data-testid=view-button]", timeout=20000)
    page.wait_for_timeout(600)
    page._reqs.clear()
    return page


def active(page):
    return page.evaluate(DESC_JS)


def state(page):
    return page.evaluate(STATE_JS)


def tab_until(page, pred_js, max_tabs=60, key="Tab"):
    visited = []
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(60)
        visited.append(active(page))
        if page.evaluate(f"() => {{ const e = document.activeElement; return !!(e && ({pred_js})(e)); }}"):
            return True, i, visited
    return False, max_tabs, visited


def center(page, sel):
    loc = page.locator(sel).first
    loc.scroll_into_view_if_needed()
    bb = loc.bounding_box()
    return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2


def click(page, sel, wait=700):
    page.mouse.click(*center(page, sel))
    page.wait_for_timeout(wait)


def report(name, data):
    print(f"\n===== {name}")
    for k, v in data.items():
        print(f"  {k}: {v if isinstance(v, str) else json.dumps(v)}")


IS_COOK = "e => e.getAttribute('data-testid')==='view-button' && e.closest('[data-testid=chocolate-cake]')"
IS_PENCIL = "e => e.tagName==='DIV' && !!e.querySelector('img.edit') && !!e.closest('[data-testid=chocolate-cake]')"


def kb_open_cook(page):
    found, n, vis = tab_until(page, IS_COOK)
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    return found, n, vis


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        print("browser chromium", browser.version, "viewport 1280x860 headless")

        # ---------- Overview tab order ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        seq = []
        for i in range(40):
            page.keyboard.press("Tab"); page.wait_for_timeout(40)
            d = active(page); seq.append(d)
            if i > 3 and d == seq[0]:
                break
        report("TAB ORDER start page", {"stops": seq})
        props = page.evaluate("""() => { const pw = document.querySelector('[data-testid=chocolate-cake] .Recipes__card-head > div');
           const li = document.querySelector('[role=menuitem]');
           return {pencil_wrapper: {tag: pw.tagName, tabindex: pw.getAttribute('tabindex'), role: pw.getAttribute('role'), img_alt: pw.querySelector('img').alt},
                   menuitem: {tabindex: li.getAttribute('tabindex'), text: li.innerText, cursor: getComputedStyle(li).cursor}}; }""")
        report("CONTROL PROPERTIES", props)
        # menuitem: does mouse click do anything?
        s0 = state(page); u0 = page.url
        click(page, "[role=menuitem]")
        report("menuitem 'awesome recipes' MOUSE click (task-selection check)", {"url_before": u0, "url_after": page.url,
               "state_changed": state(page) != s0, "requests": page._reqs})
        ctx.close()

        # ---------- D1 open cook modal ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        report("D1 open-cook-modal MOUSE", {"state": state(page), "focus_after_open": active(page)})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = kb_open_cook(page)
        report("D1 open-cook-modal KEYBOARD", {"found": found, "tabs": n, "visited": vis, "key": "Enter",
                                               "state": state(page), "focus_after_open": active(page)})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, IS_COOK); page.keyboard.press("Space"); page.wait_for_timeout(800)
        report("D1 open-cook-modal KEYBOARD (Space)", {"found": found, "dialog_open": state(page)["dialog_open"]})
        ctx.close()

        # ---------- D2 close cook modal via Close button / D3 via X ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        click(page, f"{DLG} .dqpl-modal-footer .dqpl-button-secondary")
        m_close = state(page)["dialog_open"]
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        click(page, f"{DLG} .dqpl-close")
        m_x = state(page)["dialog_open"]
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        page.mouse.click(30, 840); page.wait_for_timeout(700)
        m_scrim = state(page)["dialog_open"]
        report("D2/D3 close-cook-modal MOUSE", {"open_after_Close_button": m_close, "open_after_X": m_x,
                                               "open_after_click_on_backdrop(30,840)": m_scrim})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        kb_open_cook(page)
        found, n, vis = tab_until(page, "e => e.classList.contains('dqpl-button-secondary') && !!e.closest('.dqpl-dialog-show')", max_tabs=20)
        page.keyboard.press("Enter"); page.wait_for_timeout(700)
        report("D2 close-cook-modal-button KEYBOARD", {"found_close": found, "tabs": n, "visited": vis,
                                                       "dialog_open_after_Enter": state(page)["dialog_open"],
                                                       "focus_after_close": active(page)})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        kb_open_cook(page)
        found, n, vis = tab_until(page, "e => e.classList.contains('dqpl-close') && !!e.closest('.dqpl-dialog-show')", max_tabs=20)
        page.keyboard.press("Enter"); page.wait_for_timeout(700)
        x_enter = state(page)["dialog_open"]; foc = active(page)
        kb_open_cook_again = None
        report("D3 close-cook-modal-x KEYBOARD", {"found_x": found, "tabs": n, "visited": vis,
                                                  "dialog_open_after_Enter": x_enter, "focus_after_close": foc})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        kb_open_cook(page)
        page.keyboard.press("Escape"); page.wait_for_timeout(700)
        report("D2/D3 alt: Escape closes cook modal?", {"dialog_open_after_Escape": state(page)["dialog_open"], "focus": active(page)})
        # focus trap check
        kb_open_cook(page)
        stops = []
        for i in range(12):
            page.keyboard.press("Tab"); page.wait_for_timeout(50); stops.append(active(page))
        report("Cook modal focus cycle (12 Tabs)", {"stops": stops})
        ctx.close()

        # ---------- D4 rate yumminess ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        page.mouse.click(*center(page, f"{DLG} input[type=number]"), click_count=3)
        page.keyboard.type("30")   # typing is the normal way to enter a number after clicking the field
        m_val = page.eval_on_selector(f"{DLG} input[type=number]", "e=>e.value")
        report("D4 rate-yumminess MOUSE(click field)+type", {"value": m_val})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        kb_open_cook(page)
        found, n, vis = tab_until(page, "e => e.type==='number'", max_tabs=20)
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(100)
        v_arrow = page.eval_on_selector(f"{DLG} input[type=number]", "e=>e.value")
        page.keyboard.press("Control+a"); page.keyboard.press("Meta+a"); page.keyboard.type("30")
        v_typed = page.eval_on_selector(f"{DLG} input[type=number]", "e=>e.value")
        report("D4 rate-yumminess KEYBOARD", {"found": found, "tabs": n, "after_ArrowDown": v_arrow, "after_select_all_type_30": v_typed})
        ctx.close()

        # ---------- D5 grease fire checkbox ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        click(page, f"{DLG} .dqpl-overlay-checkbox", 300)
        c1 = state(page)["dialog"]["grease"]
        click(page, f"{DLG} label[for=grease-fire]", 300)
        c2 = state(page)["dialog"]["grease"]
        report("D5 grease-fire MOUSE", {"after_click_icon": c1, "after_click_label": c2})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        kb_open_cook(page)
        found, n, vis = tab_until(page, "e => e.id==='grease-fire'", max_tabs=20)
        page.keyboard.press("Space"); page.wait_for_timeout(300)
        k1 = state(page)["dialog"]["grease"]
        icon = page.eval_on_selector(f"{DLG} .dqpl-overlay-checkbox", "e=>e.className")
        page.keyboard.press("Space"); page.wait_for_timeout(300)
        k2 = state(page)["dialog"]["grease"]
        report("D5 grease-fire KEYBOARD", {"found": found, "tabs": n, "after_Space": k1, "icon_class": icon, "after_second_Space": k2})
        ctx.close()

        # ---------- D6 submit 'I cooked it' (client-side only; requests logged) ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        s0 = state(page)["stats"]
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        page.mouse.click(*center(page, f"{DLG} input[type=number]"), click_count=3); page.keyboard.type("30")
        click(page, f"{DLG} .dqpl-overlay-checkbox", 300)
        click(page, f"{DLG} button[type=submit]", 1000)
        report("D6 submit-cooked MOUSE", {"stats_before": s0, "after": state(page), "requests_during": page._reqs})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        s0 = state(page)["stats"]
        kb_open_cook(page)
        tab_until(page, "e => e.type==='number'", max_tabs=20)
        page.keyboard.press("Control+a"); page.keyboard.press("Meta+a"); page.keyboard.type("30")
        tab_until(page, "e => e.id==='grease-fire'", max_tabs=5); page.keyboard.press("Space")
        found, n, vis = tab_until(page, "e => e.type==='submit' && !!e.closest('.dqpl-dialog-show')", max_tabs=10)
        page.keyboard.press("Enter"); page.wait_for_timeout(1000)
        report("D6 submit-cooked KEYBOARD", {"found_submit": found, "stats_before": s0, "after": state(page),
                                             "focus_after": active(page), "requests_during": page._reqs})
        ctx.close()

        # ---------- D7 open edit modal (pencil) ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        report("D7 open-edit-modal MOUSE", {"state": state(page), "focus_after_open": active(page)})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        found, n, vis = tab_until(page, IS_PENCIL)
        res = {"found_pencil_wrapper": found, "tabs": n, "visited": vis}
        for k in ["Enter", "Space", "NumpadEnter"]:
            page.keyboard.press(k); page.wait_for_timeout(700)
            res[f"dialog_open_after_{k}"] = state(page)["dialog_open"]
            res[f"focus_after_{k}"] = active(page)
        report("D7 open-edit-modal KEYBOARD", res)
        # Exhaustive: try Enter and Space on every focus stop of the page; does any open an Edit dialog?
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        opened = []
        n_stops = len(seq) if seq else 25
        for i in range(n_stops + 2):
            page.keyboard.press("Tab"); page.wait_for_timeout(40)
            d = active(page)
            for k in ["Enter", "Space"]:
                page.keyboard.press(k); page.wait_for_timeout(250)
                st = state(page)
                if st["dialog_open"]:
                    opened.append({"stop": d, "key": k, "heading": st["dialog"]["heading"]})
                    page.keyboard.press("Escape"); page.wait_for_timeout(300)
                    if state(page)["dialog_open"]:
                        # close via keyboard Close button if Escape did not
                        tab_until(page, "e => e.classList.contains('dqpl-close')", max_tabs=20)
                        page.keyboard.press("Enter"); page.wait_for_timeout(300)
                    # re-establish position: refocus by tabbing from start is complex; record and continue
        report("D7 exhaustive Enter/Space on every tab stop: dialogs opened", {"opened": opened})
        ctx.close()

        # ---------- D8..D14 edit modal functions: MOUSE ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        st0 = state(page)
        first_in = f"{DLG} [data-testid=ingredients] input"
        page.mouse.click(*center(page, first_in), click_count=3); page.keyboard.type("3 cups white sugar")
        d8 = page.eval_on_selector(first_in, "e=>e.value")
        click(page, f"{DLG} [data-testid=add-ingredient]")
        d9 = state(page)["dialog"]; d9_focus = active(page)
        page.keyboard.type("1 pinch synthetic spice")
        click(page, f"{DLG} [data-testid=add-instruction]")
        d10 = state(page)["dialog"]; d10_focus = active(page)
        page.keyboard.type("Serve.")
        n_before_del = len(state(page)["dialog"]["ingredient_inputs"])
        click(page, f"{DLG} .RecipeModal__ingredient-delete")
        d11 = state(page)["dialog"]
        click(page, f"{DLG} .dqpl-modal-footer button[type=submit]", 1000)
        after_save = state(page)
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        cook_view_after_save = page.eval_on_selector_all(f"{DLG} [data-testid=ingredients] li", "els=>els.map(e=>e.innerText)")
        report("D8-D12 edit modal MOUSE (combined sequence incl. delete after add; observation)", {"opened": st0["dialog"]["heading"] if st0["dialog"] else None,
               "D8_first_ingredient_after_edit": d8, "D9_after_add_ingredient_count": len(d9["ingredient_inputs"]), "D9_focus": d9_focus,
               "D10_after_add_instruction_count": d10["instruction_inputs"], "D10_focus": d10_focus,
               "D11_ingredients_before_delete": n_before_del, "D11_after_delete": len(d11["ingredient_inputs"]),
               "D12_after_save_dialog_open": after_save["dialog_open"], "D12_cook_view_ingredients": cook_view_after_save,
               "requests_during": page._reqs})
        ctx.close()
        # Clean MOUSE runs, one function each
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        page.mouse.click(*center(page, first_in), click_count=3); page.keyboard.type("3 cups white sugar")
        click(page, f"{DLG} [data-testid=add-ingredient]"); page.keyboard.type("1 pinch synthetic spice")
        click(page, f"{DLG} [data-testid=add-instruction]"); page.keyboard.type("Serve.")
        click(page, f"{DLG} .dqpl-modal-footer button[type=submit]", 1000)
        saved_open = state(page)["dialog_open"]
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        ing = page.eval_on_selector_all(f"{DLG} [data-testid=ingredients] li", "els=>els.map(e=>e.innerText)")
        ins = page.eval_on_selector_all(f"{DLG} [data-testid=instructions] li", "els=>els.map(e=>e.innerText.slice(0,30))")
        click(page, f"{DLG} .dqpl-modal-footer .dqpl-button-secondary")
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        reopened = state(page)["dialog"]
        report("D8+D9+D10+D12 MOUSE clean: edit first ingredient, add ingredient, add instruction, Save",
               {"dialog_open_after_save": saved_open, "cook_view_ingredients": ing, "cook_view_instructions": ins,
                "edit_view_reopened_ingredients": reopened["ingredient_inputs"],
                "edit_view_reopened_instruction_count": reopened["instruction_inputs"],
                "requests_during": page._reqs})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        c0 = len(state(page)["dialog"]["ingredient_inputs"])
        click(page, f"{DLG} .RecipeModal__ingredient-delete")
        c1 = state(page)["dialog"]["ingredient_inputs"]
        click(page, f"{DLG} .dqpl-modal-footer button[type=submit]", 1000)
        saved_open = state(page)["dialog_open"]
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        ing = page.eval_on_selector_all(f"{DLG} [data-testid=ingredients] li", "els=>els.map(e=>e.innerText)")
        click(page, f"{DLG} .dqpl-modal-footer .dqpl-button-secondary")
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        reopened11 = state(page)["dialog"]["ingredient_inputs"]
        report("D11 MOUSE clean: delete first ingredient, Save",
               {"count_before": c0, "count_after": len(c1), "first_after": c1[0], "dialog_open_after_save": saved_open,
                "cook_view_ingredients": ing, "edit_view_reopened_count": len(reopened11), "edit_view_reopened_first": reopened11[0]})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        page.mouse.click(*center(page, first_in), click_count=3); page.keyboard.type("CHANGED")
        click(page, f"{DLG} .dqpl-modal-footer .dqpl-button-secondary")
        d13 = state(page)["dialog_open"]
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        d13_val = page.eval_on_selector(first_in, "e=>e.value")
        click(page, f"{DLG} .dqpl-close")
        d14 = state(page)["dialog_open"]
        report("D13/D14 MOUSE: Cancel discards change, X closes", {"open_after_Cancel": d13,
               "first_ingredient_on_reopen_after_cancel": d13_val, "open_after_X": d14})
        ctx.close()
        # KEYBOARD diagnostic for save path once the modal is open (opened by mouse)
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        f1, _, _ = tab_until(page, "e => e.tagName==='INPUT' && !!e.closest('[data-testid=ingredients]')", max_tabs=10)
        page.keyboard.press("Meta+a"); page.keyboard.press("Control+a"); page.keyboard.type("3 cups white sugar")
        f2, _, _ = tab_until(page, "e => e.type==='submit' && !!e.closest('.dqpl-dialog-show')", max_tabs=60)
        page.keyboard.press("Enter"); page.wait_for_timeout(1000)
        k_open = state(page)["dialog_open"]; k_focus = active(page)
        click(page, "[data-testid=chocolate-cake] [data-testid=view-button]")
        ing = page.eval_on_selector_all(f"{DLG} [data-testid=ingredients] li", "els=>els.slice(0,2).map(e=>e.innerText)")
        click(page, f"{DLG} .dqpl-modal-footer .dqpl-button-secondary")
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        report("D8/D12 KEYBOARD diagnostic (edit modal opened by mouse): edit field + Save by keys",
               {"input_reached": f1, "save_reached": f2, "dialog_open_after_Enter_on_Save": k_open,
                "focus_after": k_focus, "cook_view_first_ingredients": ing,
                "edit_view_reopened_first": state(page)["dialog"]["ingredient_inputs"][0]})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        f, _, _ = tab_until(page, "e => e.classList.contains('dqpl-button-secondary') && !!e.closest('.dqpl-dialog-show')", max_tabs=60)
        page.keyboard.press("Enter"); page.wait_for_timeout(600)
        kc = state(page)["dialog_open"]
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        page.keyboard.press("Tab"); fx = active(page); page.keyboard.press("Enter"); page.wait_for_timeout(600)
        report("D13/D14 KEYBOARD diagnostic (edit modal opened by mouse)", {"cancel_reached": f, "open_after_Enter_on_Cancel": kc,
               "first_tab_stop": fx, "open_after_Enter_on_X": state(page)["dialog_open"]})
        ctx.close()
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        click(page, f"{DLG} .dqpl-modal-footer .dqpl-button-secondary")
        d13 = state(page)["dialog_open"]
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        click(page, f"{DLG} .dqpl-close")
        d14 = state(page)["dialog_open"]
        report("D13/D14 edit modal Cancel / X MOUSE", {"open_after_Cancel": d13, "open_after_X": d14})
        ctx.close()

        # ---------- D8..D14 KEYBOARD diagnostic: modal opened by MOUSE, then keys only ----------
        ctx = new_ctx(browser); page = open_start(ctx)
        click(page, "[data-testid=chocolate-cake] [data-testid=edit-button]")
        diag = {"focus_after_mouse_open": active(page)}
        stops = []
        for i in range(40):
            page.keyboard.press("Tab"); page.wait_for_timeout(30); stops.append(active(page))
        diag["tab_stops_in_edit_modal(40 Tabs)"] = stops
        f, n, _ = tab_until(page, "e => e.getAttribute('data-testid')==='add-ingredient'", max_tabs=60)
        c0 = len(state(page)["dialog"]["ingredient_inputs"])
        page.keyboard.press("Enter"); page.wait_for_timeout(500)
        diag["add_ingredient_by_Enter"] = [f, c0, len(state(page)["dialog"]["ingredient_inputs"]), active(page)]
        f, n, _ = tab_until(page, "e => e.classList.contains('RecipeModal__ingredient-delete')", max_tabs=60, key="Shift+Tab")
        c0 = len(state(page)["dialog"]["ingredient_inputs"])
        page.keyboard.press("Enter"); page.wait_for_timeout(500)
        diag["delete_ingredient_by_Enter"] = [f, c0, len(state(page)["dialog"]["ingredient_inputs"]), active(page)]
        page.keyboard.press("Escape"); page.wait_for_timeout(500)
        diag["Escape_closes_edit"] = not state(page)["dialog_open"]
        report("D8-D14 KEYBOARD diagnostic (edit modal opened by mouse first)", diag)
        ctx.close()

        print("\n===== SAFETY LOG")
        for l in safety.LOG:
            print("  ", l)
        if not safety.LOG:
            print("   (no aborted requests, no websockets, no out-of-scope navigation)")
        browser.close()


if __name__ == "__main__":
    main()
