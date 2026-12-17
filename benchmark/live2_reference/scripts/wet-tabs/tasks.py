"""Mouse and keyboard-only runs for wet-tabs tasks."""
import sys
from harness import *

W1, W2, W3 = "#wb-auto-2", "#wb-auto-6", "#wb-auto-10"


def wstate(page, wid):
    return page.evaluate("""(wid) => { const w = document.querySelector(wid);
      const sel = [...w.querySelectorAll('[role=tablist] [role=tab]')].filter(t => t.getAttribute('aria-selected') === 'true').map(t => t.innerText.trim().replace(/\\s+/g,' '));
      const vis = [...w.querySelectorAll('[role=tabpanel]')].filter(p => p.getAttribute('aria-hidden') === 'false' && p.offsetHeight > 0).map(p => p.id + ':' + p.innerText.trim().slice(0, 40).replace(/\\s+/g,' '));
      return {selected: sel, visible_panels: vis}; }""", wid)


def fresh(p):
    for k in list(LOG):
        LOG[k] = []
    b, ctx, page = open_page(p)
    page.wait_for_timeout(1500)
    return b, page


def keys(page, seq, log, wid=None):
    for k in seq:
        a = press(page, k, log)
        if wid:
            log.append(f"   state {wstate(page, wid)}")
    return a


def out(title, log, extra=None):
    print(f"--- {title}")
    print("\n".join(f"  {l}" for l in log))
    if extra is not None:
        dump(extra)
    dump(LOG)


# ---------- Task 1: Example 1 widget, select tab "Example 3 (line 2)" ----------
def t1(p):
    b, page = fresh(p)
    log = [f"initial {wstate(page, W1)}"]
    click_center(page, page.locator(f"{W1} [role=tablist] a").nth(2))
    page.wait_for_timeout(500)
    log.append(f"mouse click tab 3 -> {wstate(page, W1)} focus={fmt(active(page))}")
    click_center(page, page.locator(f"{W1} [role=tablist] a").nth(0))
    page.wait_for_timeout(500)
    log.append(f"mouse click tab 1 -> {wstate(page, W1)}")
    out("t1 MOUSE", log)
    b.close()

    b, page = fresh(p)
    log = [f"initial {wstate(page, W1)}"]
    n, a = tab_until(page, lambda a: a["id"] == "details-panel2-lnk", log=log)
    log.append(f"Tabs to selected tab: {n}")
    for k in ["ArrowRight", "ArrowRight", "ArrowLeft", "ArrowLeft", "End", "Home", "ArrowUp", "ArrowDown"]:
        press(page, k, log)
        page.wait_for_timeout(400)
        log.append(f"   state {wstate(page, W1)}")
    # land on tab 3 again and check where Tab goes next (into panel?)
    keys(page, ["ArrowRight", "ArrowRight"], log, W1)
    page.wait_for_timeout(400)
    log.append(f"   state {wstate(page, W1)}")
    press(page, "Enter", log); page.wait_for_timeout(400); log.append(f"   state {wstate(page, W1)}")
    press(page, "Tab", log)
    out("t1 KEYBOARD", log)
    b.close()


# ---------- Task 2: "Show the third panel" link (external tab trigger) ----------
def t2(p):
    b, page = fresh(p)
    log = [f"initial {wstate(page, W1)}"]
    click_center(page, page.locator("a.wb-tabs-ext"))
    page.wait_for_timeout(800)
    log.append(f"mouse click 'Show the third panel' -> {wstate(page, W1)} url={page.url} focus={fmt(active(page))}")
    out("t2 MOUSE", log)
    b.close()

    b, page = fresh(p)
    log = [f"initial {wstate(page, W1)}"]
    n, a = tab_until(page, lambda a: a["text"] == "Show the third panel", log=log)
    log.append(f"Tabs to link: {n}")
    press(page, "Enter", log)
    page.wait_for_timeout(800)
    log.append(f"   state {wstate(page, W1)} url={page.url}")
    press(page, "Tab", log)
    press(page, "Shift+Tab", log)
    out("t2 KEYBOARD", log)
    b.close()


# ---------- Task 3: Example 3 widget (14 tabs), select "Example 14" ----------
def t3(p):
    b, page = fresh(p)
    tl = page.locator(f"{W3} [role=tablist]")
    tl.scroll_into_view_if_needed()
    info = page.evaluate("""(wid) => { const tl = document.querySelector(wid + ' [role=tablist]');
        const last = tl.querySelectorAll('a')[13].getBoundingClientRect(); const r = tl.getBoundingClientRect();
        const s = getComputedStyle(tl);
        return {scrollWidth: tl.scrollWidth, clientWidth: tl.clientWidth, overflowX: s.overflowX, whiteSpace: s.whiteSpace,
                tl_right: Math.round(r.right), tab14_left: Math.round(last.left), tab14_right: Math.round(last.right), tab14_top: Math.round(last.top)}; }""", W3)
    log = [f"initial {wstate(page, W3)}", f"tablist geometry {info}"]
    t14 = page.locator(f"{W3} [role=tablist] a").nth(13)
    bb = t14.bounding_box()
    vis_now = bb["x"] + bb["width"] <= info["tl_right"] + 1
    log.append(f"tab 14 box {bb}, inside visible tablist area: {vis_now}")
    if not vis_now:
        # mouse user scrolls the tab strip horizontally (shift+wheel) with the pointer over it
        tb = tl.bounding_box()
        page.mouse.move(tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2)
        for _ in range(10):
            page.mouse.wheel(400, 0)
            page.wait_for_timeout(150)
        sl = page.evaluate("(w) => document.querySelector(w + ' [role=tablist]').scrollLeft", W3)
        log.append(f"after horizontal wheel scroll: scrollLeft={sl}")
    bb = t14.bounding_box()
    page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    page.wait_for_timeout(600)
    log.append(f"mouse click 'Example 14' -> {wstate(page, W3)}")
    out("t3 MOUSE", log)
    b.close()

    b, page = fresh(p)
    log = [f"initial {wstate(page, W3)}"]
    n, a = tab_until(page, lambda a: a["id"] == "details-panel100-lnk", log=log)
    log.append(f"Tabs to selected tab of Example 3 widget: {n}")
    press(page, "End", log); page.wait_for_timeout(500); log.append(f"   state {wstate(page, W3)}")
    press(page, "Home", log); page.wait_for_timeout(500); log.append(f"   state {wstate(page, W3)}")
    cnt = 0
    for i in range(13):
        press(page, "ArrowRight", log); cnt += 1
        page.wait_for_timeout(300)
    log.append(f"after {cnt} ArrowRight: {wstate(page, W3)}")
    vis = page.evaluate("""() => { const e = document.activeElement; const r = e.getBoundingClientRect();
        const tl = e.closest('[role=tablist]').getBoundingClientRect(); return {tab_left: Math.round(r.left), tab_right: Math.round(r.right), tl_left: Math.round(tl.left), tl_right: Math.round(tl.right)}; }""")
    log.append(f"focused tab geometry (scrolled into view?): {vis}")
    press(page, "ArrowRight", log); page.wait_for_timeout(300); log.append(f"   wrap? {wstate(page, W3)}")
    press(page, "ArrowLeft", log); page.wait_for_timeout(300); log.append(f"   back {wstate(page, W3)}")
    press(page, "Tab", log)
    out("t3 KEYBOARD", log)
    b.close()


# ---------- Task 4: Example 2 widget, tab "Example 3", open nested "Test 1" details ----------
def nested_state(page):
    return page.evaluate("""() => [...document.querySelectorAll('#details-panel30 .tgl-panel details')].map(d => d.querySelector('summary').innerText + ':open=' + d.open + ':shown=' + d.querySelector('p').checkVisibility())""")


def t4(p):
    b, page = fresh(p)
    log = []
    click_center(page, page.locator(f"{W2} [role=tablist] a").nth(2))
    page.wait_for_timeout(600)
    log.append(f"mouse click tab 'Example 3' -> {wstate(page, W2)}")
    click_center(page, page.locator("#details-panel30 summary", has_text="Test 1"))
    page.wait_for_timeout(400)
    log.append(f"mouse click 'Test 1' -> {nested_state(page)}")
    out("t4 MOUSE", log)
    b.close()

    b, page = fresh(p)
    log = []
    n, a = tab_until(page, lambda a: a["id"] == "details-panel10-lnk", log=log)
    log.append(f"Tabs to selected tab of Example 2 widget: {n}")
    keys(page, ["ArrowRight", "ArrowRight"], log)
    page.wait_for_timeout(500)
    log.append(f"   state {wstate(page, W2)}")
    n2, a = tab_until(page, lambda a: a["tag"] == "SUMMARY" and a["text"].startswith("Test 1"), max_tabs=5, log=log)
    log.append(f"Tabs from tab to 'Test 1' summary: {n2}")
    press(page, "Enter", log); page.wait_for_timeout(300)
    log.append(f"   after Enter {nested_state(page)}")
    press(page, "Space", log); page.wait_for_timeout(300)
    log.append(f"   after Space {nested_state(page)}")
    press(page, "Space", log); page.wait_for_timeout(300)
    log.append(f"   after Space {nested_state(page)}")
    out("t4 KEYBOARD", log)
    b.close()


# ---------- Task 5: header Topics menu ("WET project") ----------
def menu_state(page):
    return page.evaluate("""() => [...document.querySelectorAll('#wb-sm details')].map(d => d.querySelector('summary').innerText.trim() + ':open=' + d.open + ':firstLinkVisible=' + (d.querySelector('a') ? d.querySelector('a').checkVisibility() : null))""")


def t5(p):
    b, page = fresh(p)
    log = [f"initial {menu_state(page)}"]
    click_center(page, page.locator("#wb-sm summary", has_text="WET project"))
    page.wait_for_timeout(400)
    log.append(f"mouse click 'WET project' -> {menu_state(page)}")
    click_center(page, page.locator("#wb-sm a", has_text="Version history"))
    page.wait_for_timeout(600)
    log.append(f"mouse click 'Version history' -> url={page.url}")
    out("t5 MOUSE", log)
    b.close()

    b, page = fresh(p)
    log = [f"initial {menu_state(page)}"]
    n, a = tab_until(page, lambda a: a["tag"] == "SUMMARY" and a["text"].startswith("WET project"), log=log)
    log.append(f"Tabs to 'WET project': {n}")
    press(page, "Enter", log); page.wait_for_timeout(300)
    log.append(f"   {menu_state(page)}")
    press(page, "ArrowDown", log); page.wait_for_timeout(200)
    n2, a = tab_until(page, lambda a: a["text"] == "Version history", max_tabs=12, log=log)
    log.append(f"Tabs from 'WET project' (after ArrowDown) to 'Version history': {n2}")
    press(page, "Escape", log); page.wait_for_timeout(300)
    log.append(f"   after Escape {menu_state(page)}")
    if a and active(page)["text"] != "Version history":
        log.append("focus moved by Escape; re-locating link")
    n3 = None
    if active(page)["text"] != "Version history":
        press(page, "Enter", log)  # reopen if focus is on summary
        n3, a = tab_until(page, lambda a: a["text"] == "Version history", max_tabs=12, log=log)
    press(page, "Enter", log); page.wait_for_timeout(600)
    log.append(f"after Enter on link url={page.url}")
    out("t5 KEYBOARD", log)
    b.close()


# ---------- Task 6: site search ----------
def t6(p):
    b, page = fresh(p)
    click_center(page, page.locator("#wb-srch-q"))
    page.keyboard.type("tabs")
    click_center(page, page.locator("#wb-srch-sub"))
    page.wait_for_timeout(800)
    out("t6 MOUSE", [f"url={page.url}"])
    b.close()

    b, page = fresh(p)
    log = []
    n, a = tab_until(page, lambda a: a["id"] == "wb-srch-q", log=log)
    log.append(f"Tabs to search box: {n}")
    page.keyboard.type("tabs"); log.append("type 'tabs'")
    press(page, "Tab", log)
    press(page, "Enter", log); page.wait_for_timeout(800)
    log.append(f"url={page.url}")
    out("t6 KEYBOARD (Search button)", log)
    b.close()

    b, page = fresh(p)
    log = []
    n, a = tab_until(page, lambda a: a["id"] == "wb-srch-q", log=log)
    page.keyboard.type("tabs"); log.append("type 'tabs'")
    press(page, "Enter", log); page.wait_for_timeout(800)
    out("t6 KEYBOARD (Enter in box)", log)
    b.close()


# ---------- extra: View code details ----------
def t7(p):
    b, page = fresh(p)
    log = []
    n, a = tab_until(page, lambda a: a["tag"] == "SUMMARY" and a["text"] == "View code", log=log)
    log.append(f"Tabs to first 'View code': {n}")
    st = "() => { const d = document.querySelectorAll('main details.mrgn-bttm-md')[0]; return 'open=' + d.open + ' preShown=' + d.querySelector('pre').checkVisibility(); }"
    log.append(f"before {page.evaluate(st)}")
    press(page, "Enter", log); page.wait_for_timeout(300); log.append(f"after Enter {page.evaluate(st)}")
    out("t7 KEYBOARD view code", log)
    b.close()
    b, page = fresh(p)
    log = [f"before {page.evaluate(st)}"]
    click_center(page, page.locator("main details.mrgn-bttm-md summary").nth(0))
    page.wait_for_timeout(300)
    log.append(f"mouse click 'View code' -> {page.evaluate(st)}")
    out("t7 MOUSE view code", log)
    b.close()


with sync_playwright() as p:
    which = sys.argv[1:] or ["t1", "t2", "t3", "t4", "t5", "t6", "t7"]
    for t in which:
        globals()[t](p)
