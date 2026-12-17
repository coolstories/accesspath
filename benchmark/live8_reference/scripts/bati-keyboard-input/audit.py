"""Independent keyboard-vs-mouse audit of bati-itao module10 keyboard-input.html.
Each task: (a) mouse on a fresh page, (b) keyboard only on a fresh page.
No element.focus()/click() via script in keyboard runs; JS is used only to READ state.
"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from safety import log, active
from playwright.sync_api import sync_playwright

RESULTS = {}


def rec(task, part, **kw):
    RESULTS.setdefault(task, {})[part] = kw
    log(f"RESULT {task} {part} {json.dumps(kw)}")


def tab_until(page, pred_js, max_tabs=250, key="Tab", trail_every=0):
    """Press key repeatedly until pred_js(document.activeElement) is true. Returns count or None."""
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        page.wait_for_timeout(40)
        if trail_every and i % trail_every == 0:
            log(f"   tab {i}: {active(page)}")
        if page.evaluate(f"() => {{ const a = document.activeElement; return !!({pred_js}); }}"):
            return i
    return None


def fresh(b):
    ctx, page = safety.new_page(b)
    nav = []
    page.on("framenavigated", lambda f: nav.append(f.url) if f == page.main_frame else None)
    page.on("requestfailed", lambda r: log(f"   requestfailed {r.method} {r.url} {r.failure}") if r.is_navigation_request() else None)
    safety.goto(page)
    return ctx, page, nav


def scroll_y(page):
    return page.evaluate("() => Math.round(scrollY)")


# ---------------------------------------------------------------- tasks
def t_toc_toggle(b):
    q = "() => document.querySelector('details.mrgn-bttm-lg').open"
    ctx, page, _ = fresh(b)
    s0 = page.evaluate(q)
    page.click("details.mrgn-bttm-lg > summary")
    page.wait_for_timeout(300)
    s1 = page.evaluate(q)
    page.click("details.mrgn-bttm-lg > summary")
    page.wait_for_timeout(300)
    s2 = page.evaluate(q)
    rec("toc-collapse-expand", "mouse", initial_open=s0, after_click1=s1, after_click2=s2)
    ctx.close()

    ctx, page, _ = fresh(b)
    n = tab_until(page, "a.tagName==='SUMMARY' && a.textContent.includes('Table of contents')")
    st = [page.evaluate(q)]
    page.keyboard.press("Enter"); page.wait_for_timeout(300); st.append(page.evaluate(q))
    page.keyboard.press("Enter"); page.wait_for_timeout(300); st.append(page.evaluate(q))
    page.keyboard.press("Space"); page.wait_for_timeout(300); st.append(page.evaluate(q))
    page.keyboard.press("Space"); page.wait_for_timeout(300); st.append(page.evaluate(q))
    rec("toc-collapse-expand", "keyboard", tabs_to_summary=n, focus=active(page),
        open_states_initial_enter_enter_space_space=st)
    ctx.close()


def t_toc_link(b):
    tgt = "keyboard-trap"
    q = f"() => {{ const r = document.getElementById('{tgt}').getBoundingClientRect(); return {{top: Math.round(r.top), hash: location.hash, y: Math.round(scrollY)}}; }}"
    ctx, page, nav = fresh(b)
    page.click("details.mrgn-bttm-lg a[href='#keyboard-trap']")
    page.wait_for_timeout(600)
    rec("toc-link-jump", "mouse", after=page.evaluate(q), url=page.url)
    ctx.close()

    ctx, page, nav = fresh(b)
    n = tab_until(page, "a.getAttribute('href')==='#keyboard-trap'")
    page.keyboard.press("Enter"); page.wait_for_timeout(600)
    after = page.evaluate(q)
    page.keyboard.press("Tab"); page.wait_for_timeout(100)
    rec("toc-link-jump", "keyboard", tabs=n, after=after, url=page.url, next_tab_focus=active(page))
    ctx.close()


GROUPED = "() => [...document.querySelectorAll('details.grouped')].map(d => d.open)"
BTNS = "() => ({expand_disabled: document.getElementById('expandAllButton').disabled, collapse_disabled: document.getElementById('collapseAllButton').disabled})"


def t_expand_collapse_all(b):
    errs = []
    ctx, page, _ = fresh(b)
    page.on("pageerror", lambda e: errs.append(str(e)[:120]))
    s0 = page.evaluate(GROUPED); b0 = page.evaluate(BTNS)
    page.click("#expandAllButton"); page.wait_for_timeout(500)
    s1 = page.evaluate(GROUPED); b1 = page.evaluate(BTNS)
    rec("expand-all-details", "mouse", before=s0, after=s1, buttons_before=b0, buttons_after=b1, pageerrors=errs[:3])
    page.click("#collapseAllButton"); page.wait_for_timeout(500)
    s2 = page.evaluate(GROUPED); b2 = page.evaluate(BTNS)
    rec("collapse-all-details", "mouse", before=s1, after=s2, buttons_after=b2, note="after expand-all on the same page")
    ctx.close()

    errs = []
    ctx, page, _ = fresh(b)
    page.on("pageerror", lambda e: errs.append(str(e)[:120]))
    n = tab_until(page, "a.id==='expandAllButton'")
    page.keyboard.press("Enter"); page.wait_for_timeout(500)
    s1 = page.evaluate(GROUPED); b1 = page.evaluate(BTNS); f1 = active(page)
    rec("expand-all-details", "keyboard", tabs=n, key="Enter", after=s1, buttons_after=b1, focus_after=f1, pageerrors=errs[:3])
    # now the expand button is disabled; where is focus? try Tab / Shift+Tab to collapse
    n2 = tab_until(page, "a.id==='collapseAllButton'", max_tabs=5)
    if n2 is None:
        n2b = tab_until(page, "a.id==='collapseAllButton'", max_tabs=5, key="Shift+Tab")
    else:
        n2b = None
    page.keyboard.press("Space"); page.wait_for_timeout(500)
    s2 = page.evaluate(GROUPED); b2 = page.evaluate(BTNS)
    rec("collapse-all-details", "keyboard", tabs_from_expand=n2, shift_tabs=n2b, key="Space", after=s2, buttons_after=b2, focus_after=active(page))
    ctx.close()

    # keyboard with Space for expand as well, on fresh page
    ctx, page, _ = fresh(b)
    n = tab_until(page, "a.id==='expandAllButton'")
    page.keyboard.press("Space"); page.wait_for_timeout(500)
    rec("expand-all-details", "keyboard_space", tabs=n, after=page.evaluate(GROUPED), buttons_after=page.evaluate(BTNS))
    ctx.close()


def t_code_details(b):
    q = "() => document.getElementById('details-1').open"
    ctx, page, _ = fresh(b)
    s0 = page.evaluate(q)
    page.click("#details-1 > summary"); page.wait_for_timeout(300); s1 = page.evaluate(q)
    vis = page.evaluate("() => document.querySelector('#details-1 pre').getBoundingClientRect().height")
    page.click("#details-1 > summary"); page.wait_for_timeout(300); s2 = page.evaluate(q)
    rec("view-javascript-details", "mouse", initial=s0, after_click=s1, code_height=vis, after_second_click=s2)
    ctx.close()

    ctx, page, _ = fresh(b)
    n = tab_until(page, "a.tagName==='SUMMARY' && a.parentElement.id==='details-1'")
    page.keyboard.press("Enter"); page.wait_for_timeout(300); s1 = page.evaluate(q)
    vis = page.evaluate("() => document.querySelector('#details-1 pre').getBoundingClientRect().height")
    page.keyboard.press("Enter"); page.wait_for_timeout(300); s2 = page.evaluate(q)
    rec("view-javascript-details", "keyboard", tabs=n, after_enter=s1, code_height=vis, after_second_enter=s2, focus=active(page))
    ctx.close()


def t_wcag_details(b):
    q = "() => document.getElementById('details-6').open"
    ctx, page, _ = fresh(b)
    s0 = page.evaluate(q)
    page.click("#details-6 > summary"); page.wait_for_timeout(300); s1 = page.evaluate(q)
    rec("related-wcag-details", "mouse", initial=s0, after_click=s1)
    ctx.close()
    ctx, page, _ = fresh(b)
    n = tab_until(page, "a.tagName==='SUMMARY' && a.parentElement.id==='details-6'")
    page.keyboard.press("Space"); page.wait_for_timeout(300); s1 = page.evaluate(q)
    page.keyboard.press("Tab"); page.wait_for_timeout(100)
    rec("related-wcag-details", "keyboard", tabs=n, after_space=s1, next_tab=active(page))
    ctx.close()


IMG = "() => document.getElementById('menu').getAttribute('src')"


def t_menu_swap(b):
    ctx, page, nav = fresh(b)
    s0 = page.evaluate(IMG)
    page.hover("#menu"); page.wait_for_timeout(300); s1 = page.evaluate(IMG)
    page.mouse.move(5, 5); page.wait_for_timeout(300); s2 = page.evaluate(IMG)
    rec("menu-image-highlight", "mouse", initial=s0, on_hover=s1, after_mouse_out=s2)
    ctx.close()
    ctx, page, nav = fresh(b)
    n = tab_until(page, "a.contains(document.getElementById('menu'))")
    s1 = page.evaluate(IMG); f = active(page)
    page.keyboard.press("Tab"); page.wait_for_timeout(200); s2 = page.evaluate(IMG)
    rec("menu-image-highlight", "keyboard", tabs=n, focus=f, on_focus=s1, after_tab_away=s2)
    ctx.close()


def t_bad_image_link(b):
    ctx, page, nav = fresh(b)
    url0 = page.url
    safety.LOG_MARK = len(safety.LOG)
    page.click("img.img-link"); page.wait_for_timeout(1500)
    aborted = [l for l in safety.LOG[safety.LOG_MARK:] if "aborted" in l]
    rec("bad-image-link-next-page", "mouse", url_before=url0, url_after=page.url, safety=aborted)
    ctx.close()

    # keyboard: walk the full tab order forward and backward, see if the img (or a wrapper) ever gets focus
    ctx, page, nav = fresh(b)
    seen = []
    hit = None
    for i in range(1, 260):
        page.keyboard.press("Tab"); page.wait_for_timeout(25)
        info = page.evaluate("() => { const a=document.activeElement; const img=document.querySelector('img.img-link'); return {tag:a.tagName, img: a.classList.contains('img-link') || (a!==document.body && a!==document.documentElement && a.contains(img)), body: a===document.body}; }")
        if info["img"]:
            hit = i; break
        if info["body"] and i > 5:
            seen.append(i)
            break
    order_len = i
    rec("bad-image-link-next-page", "keyboard_tabwalk", img_focused_at=hit, tabs_walked=order_len, reached_body_at=seen,
        tabindex=page.evaluate("() => document.querySelector('img.img-link').tabIndex"))
    ctx.close()
    ctx, page, nav = fresh(b)
    hit = None
    for i in range(1, 260):
        page.keyboard.press("Shift+Tab"); page.wait_for_timeout(25)
        if page.evaluate("() => { const a=document.activeElement; const img=document.querySelector('img.img-link'); return a.classList.contains('img-link') || (a!==document.body && a!==document.documentElement && a.contains(img)); }"):
            hit = i; break
    rec("bad-image-link-next-page", "keyboard_shift_tabwalk", img_focused_at=hit, presses=i)
    ctx.close()

    # keyboard: tab to the preceding focusable (menu link) then Tab once, press Enter -> what happens?
    ctx, page, nav = fresh(b)
    n = tab_until(page, "a.contains(document.getElementById('menu'))")
    page.keyboard.press("Tab"); page.wait_for_timeout(100)
    nxt = active(page)
    mark = len(safety.LOG)
    page.keyboard.press("Shift+Tab"); page.wait_for_timeout(100)
    back = active(page)
    rec("bad-image-link-next-page", "keyboard_next_after_menu", tabs=n, next_focus=nxt, shift_tab_back_from_newName=back,
        note="the image sits between the menu link and #newName in the DOM; Tab goes straight from one to the other")
    ctx.close()

    # other route: breadcrumb link with same destination (module10/index.html)
    ctx, page, nav = fresh(b)
    bc = page.evaluate("() => [...document.querySelectorAll('a')].filter(a => a.href.endsWith('/module10/index.html')).map(a => ({text: a.textContent.trim(), href: a.href, inBreadcrumb: !!a.closest('#wb-bc, .breadcrumb')}))")
    n = tab_until(page, "a.tagName==='A' && a.href.endsWith('/module10/index.html')")
    f = active(page)
    mark = len(safety.LOG)
    page.keyboard.press("Enter"); page.wait_for_timeout(1500)
    aborted = [l for l in safety.LOG[mark:] if "aborted" in l]
    rec("bad-image-link-next-page", "keyboard_other_route", links_to_same_target=bc, tabs=n, focus=f, safety=aborted, url_after=page.url)
    ctx.close()


LIST = "() => [...document.querySelectorAll('#nameList li')].map(l => l.textContent)"


def t_add_name(b):
    ctx, page, _ = fresh(b)
    page.click("#newName"); page.keyboard.type("Alex Test")
    page.click("span[role=button][tabindex='0']"); page.wait_for_timeout(300)
    rec("add-name", "mouse", list_after=page.evaluate(LIST), field=page.evaluate("() => document.getElementById('newName').value"), focus=active(page))
    ctx.close()

    ctx, page, _ = fresh(b)
    n = tab_until(page, "a.id==='newName'")
    page.keyboard.type("Alex Test")
    page.keyboard.press("Tab"); f = active(page)
    page.keyboard.press("Enter"); page.wait_for_timeout(300)
    l1 = page.evaluate(LIST); f1 = active(page)
    page.keyboard.type("Sam Demo")
    page.keyboard.press("Tab"); page.keyboard.press("Space"); page.wait_for_timeout(300)
    l2 = page.evaluate(LIST); y_before = None
    rec("add-name", "keyboard", tabs_to_field=n, focus_on_tab=f, list_after_enter=l1, focus_after_enter=f1, list_after_space=l2, focus_after_space=active(page))
    ctx.close()


MODAL = "() => getComputedStyle(document.getElementById('myModal')).display"


def t_modal(b):
    ctx, page, _ = fresh(b)
    page.click("#myBtn"); page.wait_for_timeout(400)
    d1 = page.evaluate(MODAL); f1 = active(page)
    rec("open-dialog", "mouse", modal_display=d1, focus=f1)
    page.click("#myModal .btn-close"); page.wait_for_timeout(400)
    rec("close-dialog", "mouse", route="Close button", modal_display=page.evaluate(MODAL), focus=active(page))
    # reopen, close by clicking the backdrop
    page.click("#myBtn"); page.wait_for_timeout(400)
    page.mouse.click(30, 400); page.wait_for_timeout(400)
    rec("close-dialog", "mouse_backdrop", modal_display=page.evaluate(MODAL), focus=active(page))
    ctx.close()

    ctx, page, _ = fresh(b)
    n = tab_until(page, "a.id==='myBtn'")
    page.keyboard.press("Enter"); page.wait_for_timeout(400)
    d1 = page.evaluate(MODAL); f1 = active(page)
    # Tab / Shift+Tab inside the dialog
    page.keyboard.press("Tab"); page.wait_for_timeout(100); ft = active(page)
    page.keyboard.press("Shift+Tab"); page.wait_for_timeout(100); fst = active(page)
    rec("open-dialog", "keyboard", tabs=n, key="Enter", modal_display=d1, focus=f1, focus_after_tab=ft, focus_after_shift_tab=fst)
    page.keyboard.press("Enter"); page.wait_for_timeout(400)
    rec("close-dialog", "keyboard_enter_close", modal_display=page.evaluate(MODAL), focus=active(page))
    page.keyboard.press("Space"); page.wait_for_timeout(400)
    d2 = page.evaluate(MODAL); f2 = active(page)
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    rec("close-dialog", "keyboard_space_open_then_escape", reopened_with_space=d2, focus_when_open=f2, modal_display=page.evaluate(MODAL), focus=active(page))
    ctx.close()


def t_back_to_top(b):
    q = "() => ({y: Math.round(scrollY), btn: getComputedStyle(document.getElementById('topBtn')).display})"
    ctx, page, _ = fresh(b)
    page.mouse.move(640, 500)
    page.mouse.wheel(0, 6000); page.wait_for_timeout(800)
    s0 = page.evaluate(q)
    page.click("#topBtn"); page.wait_for_timeout(800)
    rec("back-to-top", "mouse", before=s0, after=page.evaluate(q), hash=page.evaluate("() => location.hash"))
    ctx.close()

    ctx, page, _ = fresh(b)
    n = tab_until(page, "a.id==='topBtn'")
    s0 = page.evaluate(q)
    page.keyboard.press("Enter"); page.wait_for_timeout(800)
    s1 = page.evaluate(q)
    page.keyboard.press("Tab"); page.wait_for_timeout(100)
    rec("back-to-top", "keyboard", tabs=n, before=s0, after=s1, focus_next_tab=active(page))
    ctx.close()


def t_search(b):
    ctx, page, _ = fresh(b)
    mark = len(safety.LOG)
    page.click("#search"); page.keyboard.type("focus")
    page.click("button.srchBtn"); page.wait_for_timeout(1500)
    rec("site-search", "mouse", attempts=[l for l in safety.LOG[mark:] if "aborted" in l])
    ctx.close()
    ctx, page, _ = fresh(b)
    mark = len(safety.LOG)
    n = tab_until(page, "a.id==='search'")
    page.keyboard.type("focus"); page.keyboard.press("Enter"); page.wait_for_timeout(1500)
    rec("site-search", "keyboard", tabs=n, key="Enter in field", attempts=[l for l in safety.LOG[mark:] if "aborted" in l])
    ctx.close()


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        log(f"START {datetime.datetime.utcnow().isoformat()}Z chromium {b.version} viewport 1280x860")
        for fn in [t_toc_toggle, t_toc_link, t_expand_collapse_all, t_code_details, t_wcag_details,
                   t_menu_swap, t_bad_image_link, t_add_name, t_modal, t_back_to_top, t_search]:
            log(f"== {fn.__name__}")
            try:
                fn(b)
            except Exception as e:
                log(f"ERROR in {fn.__name__}: {type(e).__name__}: {str(e)[:300]}")
        b.close()
        log(f"END {datetime.datetime.utcnow().isoformat()}Z")


if __name__ == "__main__":
    main()
