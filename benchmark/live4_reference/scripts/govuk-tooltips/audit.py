"""Reference audit: GOV.UK 'Tooltips don't receive keyboard focus'.

Keyboard runs use only page.keyboard.*; mouse runs use only page.mouse.* (plus
keyboard typing into a field the mouse focused, as a mouse user would type).
No element.focus()/click() via script. Safety routing in ./safety.py.
"""
import json, sys, os
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safety import Safety

URL = ("https://alphagov.github.io/accessibility-tool-audit/tests/"
       "keyboard-access-tooltips-dont-receive-keyboard-focus.html")

ACTIVE_JS = """() => { const e = document.activeElement; if (!e) return null;
  return {tag: e.tagName, id: e.id, cls: e.className, type: e.getAttribute('type'),
          text: (e.innerText||'').trim().slice(0,60)}; }"""

TIP_JS = """() => { const t = document.querySelector('.tooltip-information');
  const cs = getComputedStyle(t); const r = t.getBoundingClientRect();
  return {display: cs.display, visibility: cs.visibility,
          rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]}; }"""


def fresh(browser):
    s = Safety(URL)
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    s.install(ctx)
    page = ctx.new_page()
    page.goto(URL, wait_until="load")
    s.mark_loaded()
    return ctx, page, s


def out(label, obj):
    print(f"{label}: {json.dumps(obj, default=str)}")


def ax_name_of_input(page):
    cdp = page.context.new_cdp_session(page)
    tree = cdp.send("Accessibility.getFullAXTree")["nodes"]
    res = []
    for n in tree:
        role = n.get("role", {}).get("value")
        if role in ("textbox", "StaticText") or (n.get("name", {}).get("value") or "").startswith("Your"):
            res.append({"role": role, "name": n.get("name", {}).get("value"),
                        "ignored": n.get("ignored")})
    return res


def main():
    print("audit run at", datetime.now(timezone.utc).isoformat())
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        print("browser", browser.version)

        # Inventory
        ctx, page, s = fresh(browser)
        inv = page.evaluate("""() => Array.from(document.querySelectorAll('main *'))
            .map(e => ({tag:e.tagName, id:e.id, cls:e.className, tabIndex:e.tabIndex,
                        tabindexAttr:e.getAttribute('tabindex'), role:e.getAttribute('role'),
                        text:(e.innerText||'').trim().slice(0,90)}))""")
        out("inventory", inv)
        out("forms", page.evaluate("document.forms.length"))
        out("tooltip initial", page.evaluate(TIP_JS))
        out("AX (textbox/static text)", ax_name_of_input(page))
        out("safety-log-after-load", s.take())
        ctx.close()

        # MOUSE task 1: hover the '?' icon -> tooltip shown
        ctx, page, s = fresh(browser)
        box = page.locator(".tooltip-icon").bounding_box()
        out("icon box", box)
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(300)
        out("MOUSE hover icon -> tooltip", page.evaluate(TIP_JS))
        out("MOUSE hover icon -> tooltip text visible (playwright)", page.locator(".tooltip-information").is_visible())
        page.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "mouse_hover_tooltip.png"),
                        clip={"x": 0, "y": 0, "width": 600, "height": 200})
        out("MOUSE hover screenshot", "mouse_hover_tooltip.png (tooltip top is above document top, y<0)")
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(300)
        out("MOUSE click icon -> tooltip (still hovering)", page.evaluate(TIP_JS))
        out("MOUSE click icon -> active", page.evaluate(ACTIVE_JS))
        page.mouse.move(5, 5)
        page.wait_for_timeout(300)
        out("MOUSE move away -> tooltip", page.evaluate(TIP_JS))
        out("safety", s.take())
        ctx.close()

        # KEYBOARD task 1: try to reveal tooltip
        ctx, page, s = fresh(browser)
        seq = []
        for i in range(4):
            page.keyboard.press("Tab")
            seq.append({"active": page.evaluate(ACTIVE_JS), "tooltip": page.evaluate(TIP_JS)})
        out("KB Tab x4 (active, tooltip)", seq)
        ctx.close()
        ctx, page, s = fresh(browser)
        seq = []
        for i in range(3):
            page.keyboard.press("Shift+Tab")
            seq.append({"active": page.evaluate(ACTIVE_JS), "tooltip": page.evaluate(TIP_JS)})
        out("KB Shift+Tab x3 (active, tooltip)", seq)
        ctx.close()
        ctx, page, s = fresh(browser)
        page.keyboard.press("Tab")  # focus input
        tries = {}
        for key in ["Enter", "Space", "ArrowDown", "ArrowUp", "F1", "Escape", "Shift+Tab", "Tab",
                    "Home", "End", "PageDown", "PageUp", "Shift+Slash"]:
            page.keyboard.press(key)
            page.wait_for_timeout(100)
            tries[key] = {"active": page.evaluate(ACTIVE_JS)["tag"], "tooltip": page.evaluate(TIP_JS)["display"]}
        out("KB keys while on input / around (active tag, tooltip display)", tries)
        out("safety", s.take())
        ctx.close()
        # caret browsing (F7) is a browser setting toggle; check whether Ctrl+F style find could reach it is
        # not applicable (display:none text is not findable). Record the hidden text is not rendered:
        ctx, page, s = fresh(browser)
        out("rendered innerText of main contains tooltip text?",
            "section 5" in page.evaluate("document.querySelector('main').innerText"))
        ctx.close()

        # MOUSE task 2: enter driving licence number (click label text, then type)
        ctx, page, s = fresh(browser)
        box = page.locator("#drivers-licence-no").bounding_box()
        page.mouse.click(box["x"] + 10, box["y"] + box["height"] / 2)
        page.keyboard.type("TESTX123456AB9CD")
        out("MOUSE click input + type -> value", page.locator("#drivers-licence-no").input_value())
        out("MOUSE active", page.evaluate(ACTIVE_JS))
        ctx.close()
        ctx, page, s = fresh(browser)
        lb = page.locator("label").bounding_box()
        page.mouse.click(lb["x"] + 20, lb["y"] + 8)
        out("MOUSE click label text -> active", page.evaluate(ACTIVE_JS))
        ctx.close()

        # KEYBOARD task 2
        ctx, page, s = fresh(browser)
        page.keyboard.press("Tab")
        out("KB Tab x1 active", page.evaluate(ACTIVE_JS))
        page.keyboard.type("TESTX123456AB9CD")
        out("KB type -> value", page.locator("#drivers-licence-no").input_value())
        page.keyboard.press("Enter")
        page.wait_for_timeout(500)
        out("KB Enter in field -> safety (no form, expect nothing)", s.take())
        ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
