"""Task: open the "Shipping & Returns" accordion section, read its content, close it again. Mouse run and keyboard-only run."""
from common import Session, dump

URL = "https://pauljadam.com/csunmobile/accordion-bad.html"
PREFIX = "/csunmobile/accordion-bad"
VIS = "() => { const p = document.querySelector('#shipping-panel'); return getComputedStyle(p).display !== 'none' && p.offsetHeight > 0; }"
ICON = "() => document.querySelector('#shipping-toggle i').className"
res = {}

# Mouse run
with Session(URL, PREFIX) as s:
    p = s.page
    m = {"before_visible": p.evaluate(VIS), "icon_before": p.evaluate(ICON)}
    s.click_center("#shipping-toggle", wait=1200)
    m["after_click1_visible"] = p.evaluate(VIS)
    m["icon_after1"] = p.evaluate(ICON)
    m["panel_text_start"] = p.locator("#shipping-panel").inner_text()[:60]
    s.click_center("#shipping-toggle", wait=1200)
    m["after_click2_visible"] = p.evaluate(VIS)
    m["aborted"], m["navs"] = s.aborted, s.navs
    res["mouse"] = m

# Keyboard run 1: full Tab cycle, noting whether the toggle is ever focused
with Session(URL, PREFIX) as s:
    p = s.page
    log = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    first = None
    toggle_focused = False
    for i in range(1, 30):
        a = s.key("Tab", log)
        if "shipping-toggle" in a:
            toggle_focused = True
        if first is None:
            first = a
        elif a == first or a.startswith("BODY"):
            break
    k = {"tab_cycle": log, "toggle_ever_focused": toggle_focused}
    # Shift+Tab cycle as well
    log2 = []
    p.evaluate("() => document.activeElement && document.activeElement.blur()")
    for i in range(1, 30):
        a = s.key("Shift+Tab", log2)
        if "shipping-toggle" in a:
            toggle_focused = True
        if a.startswith("BODY") and i > 1:
            break
    k["shift_tab_cycle"] = log2
    k["toggle_ever_focused_incl_shift_tab"] = toggle_focused
    k["toggle_tabIndex_prop"] = p.evaluate("() => document.querySelector('#shipping-toggle').tabIndex")
    k["toggle_has_href"] = p.evaluate("() => document.querySelector('#shipping-toggle').hasAttribute('href')")
    k["toggle_focus_call_works"] = p.evaluate(
        "() => { const t = document.querySelector('#shipping-toggle'); t.focus(); return document.activeElement === t; }")
    p.evaluate("() => document.activeElement && document.activeElement.blur()")

    # Keyboard run 2: from the last nav link ("Accordion ARIA"), try Enter, Space, arrows; from body try Enter/Space
    log3 = []
    for i in range(6):
        s.key("Tab", log3)  # Workshop .. Accordion ARIA
    for k_ in ["Tab", "Enter", " ", "ArrowDown", "ArrowRight"]:
        pass
    # After the last nav link, Tab once more (leaves the page), then try Enter/Space/arrows on whatever has focus
    s.key("Tab", log3)
    for key in ["Enter", "Space", "ArrowDown", "ArrowRight", "End"]:
        s.key(key, log3)
        log3.append(f"   panel visible: {p.evaluate(VIS)}")
    k["after_nav_keys"] = log3
    k["panel_visible_end"] = p.evaluate(VIS)
    k["aborted"], k["navs"] = s.aborted, s.navs
    res["keyboard"] = k

    # Hidden content check: is the panel content exposed while closed?
    res["panel_hidden_from_at_when_closed"] = p.evaluate(
        "() => getComputedStyle(document.querySelector('#shipping-panel')).display")

dump(res)
