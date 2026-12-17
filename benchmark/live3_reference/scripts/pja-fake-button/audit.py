"""Reference audit: https://pauljadam.com/demos/fake-button.html

Three div role=button tabindex=0 controls, each with a jQuery click handler
(alert "...clicked...") and a keyup handler that alerts only for keyCode 13.
Mouse: page.mouse.click on element centre. Keyboard: page.keyboard only,
from a freshly loaded page, reading document.activeElement after each key.
"""
import os, sys
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import make_context, active

URL = "https://pauljadam.com/demos/fake-button.html"
TARGETS = [("faux-button", "Fake btn"), ("alt-button", "DIV element with alt"), ("title-button", "div element with title")]
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

P("audit started", datetime.now(timezone.utc).isoformat())
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    log = []
    ctx = make_context(b, URL, log)
    dialogs = []

    def fresh():
        page = ctx.new_page()
        page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
        page.goto(URL, wait_until="networkidle")
        return page

    # ---- full Tab cycle ----
    page = fresh()
    P("\n== Full Tab cycle from fresh load ==")
    for i in range(1, 8):
        page.keyboard.press("Tab"); P(f"Tab x{i}: {active(page)}")
    P("Shift+Tab:", (page.keyboard.press("Shift+Tab"), active(page))[1])
    focus_info = page.evaluate("""() => [...document.querySelectorAll('[role=button], a')].map(e => {
        const r = e.getBoundingClientRect();
        return {id: e.id || e.outerHTML.slice(0,60), w: r.width, h: r.height};})""")
    P("geometry:", focus_info)
    page.close()

    for tid, label in TARGETS:
        P(f"\n== Task: activate #{tid} ({label}) ==")
        # Mouse
        page = fresh(); dialogs.clear()
        box = page.locator(f"#{tid}").bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.click(cx, cy); page.wait_for_timeout(300)
        P(f"MOUSE click at ({cx:.0f},{cy:.0f}) -> dialogs: {dialogs}")
        page.close()
        # Keyboard: Tab to target from fresh load
        for key in ["Enter", "Space"]:
            page = fresh(); dialogs.clear()
            n = 0
            while n < 10:
                page.keyboard.press("Tab"); n += 1
                a = page.evaluate("() => document.activeElement.id")
                if a == tid:
                    break
            P(f"KEYBOARD: Tab x{n} -> {active(page)}")
            page.keyboard.press(key); page.wait_for_timeout(300)
            P(f"  press {key} -> dialogs: {dialogs}; active now {active(page)}")
            page.close()
    P("\nSafety log:", log if log else "no POST/PUT/PATCH/DELETE, WebSocket or out-of-scope navigation attempted")
    ctx.close(); b.close()
P("audit finished", datetime.now(timezone.utc).isoformat())
open(os.path.join(HERE, "audit_output.txt"), "w").write("\n".join(out) + "\n")
