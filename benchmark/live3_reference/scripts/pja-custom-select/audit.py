"""Reference audit: https://pauljadam.com/demos/custom-select.html

Task 1: choose a state in the native <select id=select>.
Task 2: choose a state in the custom select (button#custom-select role=combobox
        + div#listbox-container role=listbox of <button role=option>).
Mouse: page.mouse only. Keyboard: page.keyboard only, from a fresh load,
reading document.activeElement after each key.
"""
import os, sys
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import make_context, active

URL = "https://pauljadam.com/demos/custom-select.html"
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

NATIVE = "() => { const s = document.getElementById('select'); return s.value + ' / ' + s.options[s.selectedIndex].text; }"
CUSTOM = """() => { const c = document.getElementById('custom-select'); const l = document.getElementById('listbox-container');
  const sel = document.querySelector('[role=option][aria-selected=true]');
  return {combobox_text: c.innerText.trim(), expanded: c.getAttribute('aria-expanded'), listbox_hidden: l.hidden,
          selected: sel ? sel.id + ' ' + sel.innerText.trim() : null,
          activeOption: (document.querySelector('.active-option')||{}).id || null}; }"""

P("audit started", datetime.now(timezone.utc).isoformat())
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    log = []
    ctx = make_context(b, URL, log)

    def fresh():
        page = ctx.new_page()
        page.on("dialog", lambda d: (P("  dialog:", d.message), d.accept()))
        page.goto(URL, wait_until="networkidle")
        return page

    def tab_to(page, pred_js, maxn=15):
        n = 0
        while n < maxn:
            page.keyboard.press("Tab"); n += 1
            if page.evaluate(pred_js):
                return n
        return None

    # ---- full Tab cycle ----
    page = fresh()
    P("\n== Full Tab cycle from fresh load ==")
    for i in range(1, 9):
        page.keyboard.press("Tab"); P(f"Tab x{i}: {active(page)}")
    page.close()

    # ================= Task 1: native select =================
    P("\n== Task 1: native select ==")
    page = fresh()
    box = page.locator("#select").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.click(cx, cy); page.wait_for_timeout(400)
    P(f"MOUSE click select at ({cx:.0f},{cy:.0f}); active={active(page)}; value={page.evaluate(NATIVE)}")
    # The native popup is rendered by the browser outside the page; try clicking where it would draw
    page.mouse.click(cx, cy + box["height"] * 6); page.wait_for_timeout(300)
    P(f"  MOUSE click ~6 rows below select; value={page.evaluate(NATIVE)}; active={active(page)}")
    page.close()

    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'select'")
    P(f"KEYBOARD: Tab x{n} -> {active(page)}")
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(200)
    P(f"  ArrowDown x1 -> value={page.evaluate(NATIVE)}")
    for i in range(4):
        page.keyboard.press("ArrowDown")
    page.wait_for_timeout(200)
    P(f"  ArrowDown x4 more -> value={page.evaluate(NATIVE)}")
    page.keyboard.press("Enter"); page.wait_for_timeout(200)
    P(f"  Enter -> value={page.evaluate(NATIVE)}; active={active(page)}")
    page.close()

    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'select'")
    P(f"KEYBOARD (type-ahead): Tab x{n} -> {active(page)}")
    page.keyboard.type("Cal"); page.wait_for_timeout(200)
    P(f"  type 'Cal' -> value={page.evaluate(NATIVE)}")
    page.keyboard.press("Tab"); page.wait_for_timeout(200)
    P(f"  Tab away -> value={page.evaluate(NATIVE)}; active={active(page)}")
    page.close()

    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'select'")
    P(f"KEYBOARD (Space/Alt+Down popup): Tab x{n} -> {active(page)}")
    page.keyboard.press("Space"); page.wait_for_timeout(300)
    for i in range(3):
        page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter"); page.wait_for_timeout(300)
    P(f"  Space, ArrowDown x3, Enter -> value={page.evaluate(NATIVE)}; active={active(page)}")
    page.close()

    # ================= Task 2: custom select =================
    P("\n== Task 2: custom select ==")
    page = fresh()
    P("initial:", page.evaluate(CUSTOM))
    box = page.locator("#custom-select").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.click(cx, cy); page.wait_for_timeout(400)
    P(f"MOUSE click combobox ({cx:.0f},{cy:.0f}) -> {page.evaluate(CUSTOM)}; active={active(page)}")
    ob = page.locator("#opt05").bounding_box()
    ox, oy = ob["x"] + ob["width"] / 2, ob["y"] + ob["height"] / 2
    P(f"  California option box: {ob}")
    page.mouse.click(ox, oy); page.wait_for_timeout(400)
    P(f"  MOUSE click 'California' ({ox:.0f},{oy:.0f}) -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.close()

    # keyboard: Enter / Space / ArrowDown on the combobox
    for opener in ["Enter", "Space", "ArrowDown", "ArrowUp"]:
        page = fresh()
        n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
        page.keyboard.press(opener); page.wait_for_timeout(400)
        P(f"KEYBOARD: Tab x{n} to combobox, press {opener} -> {page.evaluate(CUSTOM)}; active={active(page)}")
        page.close()

    # full keyboard selection via ArrowDown opener + arrows + Enter
    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
    P(f"\nKEYBOARD path A: Tab x{n} -> {active(page)}")
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(400)
    P(f"  ArrowDown (open) -> active={active(page)}")
    for i in range(1, 6):
        page.keyboard.press("ArrowDown"); P(f"  ArrowDown x{i} -> active={active(page)}")
    page.keyboard.press("Enter"); page.wait_for_timeout(400)
    P(f"  Enter -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.close()

    # path B: Space opener, arrows, Space to choose
    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
    page.keyboard.press("Space"); page.wait_for_timeout(400)
    P(f"\nKEYBOARD path B: Tab x{n}, Space -> active={active(page)}")
    for i in range(3):
        page.keyboard.press("ArrowDown")
    P(f"  ArrowDown x3 -> active={active(page)}")
    page.keyboard.press("Space"); page.wait_for_timeout(400)
    P(f"  Space -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.close()

    # path C: Home / End / Tab trap / Escape
    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(400)
    P(f"\nKEYBOARD path C: Tab x{n}, ArrowDown -> active={active(page)}")
    page.keyboard.press("End"); P(f"  End -> active={active(page)}")
    page.keyboard.press("Home"); P(f"  Home -> active={active(page)}")
    page.keyboard.press("Tab"); page.wait_for_timeout(300); P(f"  Tab -> active={active(page)} {page.evaluate(CUSTOM)}")
    page.keyboard.press("Shift+Tab"); page.wait_for_timeout(300); P(f"  Shift+Tab -> active={active(page)}")
    page.keyboard.type("new y"); page.wait_for_timeout(300); P(f"  type 'new y' -> active={active(page)}")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    P(f"  Escape -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.close()

    # path D: type-ahead on the closed combobox
    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
    page.keyboard.type("Te"); page.wait_for_timeout(700)
    P(f"\nKEYBOARD path D: Tab x{n}, type 'Te' on closed combobox -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.close()

    # path E: type-ahead inside open listbox then Enter
    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(400)
    page.keyboard.type("Ore"); page.wait_for_timeout(300)
    P(f"\nKEYBOARD path E: Tab x{n}, ArrowDown, type 'Ore' -> active={active(page)}")
    page.keyboard.press("Enter"); page.wait_for_timeout(400)
    P(f"  Enter -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.close()

    # path F: Escape without choosing
    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(400)
    page.keyboard.press("ArrowDown"); page.keyboard.press("ArrowDown")
    P(f"\nKEYBOARD path F: Tab x{n}, ArrowDown (open), ArrowDown x2 -> active={active(page)}")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    P(f"  Escape -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.keyboard.press("Tab"); P(f"  Tab -> active={active(page)}")
    page.close()

    # path G: type-ahead containing a space inside the listbox
    page = fresh()
    n = tab_to(page, "() => document.activeElement.id === 'custom-select'")
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(400)
    page.keyboard.type("new"); page.wait_for_timeout(100)
    P(f"\nKEYBOARD path G: Tab x{n}, ArrowDown, type 'new' -> active={active(page)} {page.evaluate(CUSTOM)}")
    page.keyboard.press("Space"); page.wait_for_timeout(400)
    P(f"  Space -> {page.evaluate(CUSTOM)}; active={active(page)}")
    page.close()

    P("\nSafety log:", log if log else "no POST/PUT/PATCH/DELETE, WebSocket or out-of-scope navigation attempted")
    ctx.close(); b.close()
P("audit finished", datetime.now(timezone.utc).isoformat())
open(os.path.join(HERE, "audit_output.txt"), "w").write("\n".join(out) + "\n")
