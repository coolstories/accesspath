"""Reference audit: GOV.UK 'Fake button is not keyboard accessible'.

main.js: $('#webchat').click(() => window.open('../example-pages/demo.html','webchat','width=200, height=200')).
The popup's navigation to demo.html is aborted by ./safety.py and recorded; the
'popup' event plus that aborted URL are the observable outcome.
Keyboard runs use only page.keyboard.*; mouse runs use only page.mouse.*.
"""
import json, sys, os
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safety import Safety

URL = ("https://alphagov.github.io/accessibility-tool-audit/tests/"
       "keyboard-access-fake-button-is-not-keyboard-accessible.html")

ACTIVE_JS = """() => { const e = document.activeElement; if (!e) return null;
  return {tag: e.tagName, id: e.id, cls: e.className, text: (e.innerText||'').trim().slice(0,60)}; }"""


def fresh(browser):
    s = Safety(URL)
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    s.install(ctx)
    page = ctx.new_page()
    popups = []
    page.on("popup", lambda p: popups.append({"opened": True, "url_at_event": p.url}))
    page.goto(URL, wait_until="load")
    s.mark_loaded()
    return ctx, page, s, popups


def out(label, obj):
    print(f"{label}: {json.dumps(obj, default=str)}")


def main():
    print("audit run at", datetime.now(timezone.utc).isoformat())
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        print("browser", browser.version)

        ctx, page, s, popups = fresh(browser)
        out("inventory", page.evaluate("""() => Array.from(document.querySelectorAll('body *'))
            .map(e => ({tag:e.tagName, id:e.id, cls:e.className, tabIndex:e.tabIndex,
                        tabindexAttr:e.getAttribute('tabindex'), role:e.getAttribute('role'),
                        cursor:getComputedStyle(e).cursor, text:(e.innerText||'').trim().slice(0,60)}))"""))
        out("jQuery click handlers on #webchat", page.evaluate(
            "() => { const ev = jQuery._data(document.getElementById('webchat'), 'events') || {}; "
            "return Object.fromEntries(Object.entries(ev).map(([k,v]) => [k, v.length])); }"))
        out("safety-log-after-load", s.take())
        ctx.close()

        # MOUSE
        ctx, page, s, popups = fresh(browser)
        box = page.locator("#webchat").bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(1500)
        out("MOUSE click 'launch webchat' -> popups", popups)
        out("MOUSE -> safety log", s.take())
        ctx.close()

        # KEYBOARD: Tab cycle
        ctx, page, s, popups = fresh(browser)
        seq = []
        for i in range(4):
            page.keyboard.press("Tab")
            seq.append(page.evaluate(ACTIVE_JS))
        out("KB Tab x4 active sequence", seq)
        ctx.close()
        ctx, page, s, popups = fresh(browser)
        seq = []
        for i in range(3):
            page.keyboard.press("Shift+Tab")
            seq.append(page.evaluate(ACTIVE_JS))
        out("KB Shift+Tab x3 active sequence", seq)
        ctx.close()

        # KEYBOARD: every activation key from the start state and after a Tab
        ctx, page, s, popups = fresh(browser)
        for key in ["Enter", "Space", "ArrowDown", "ArrowRight", "Home", "End", "PageDown", "PageUp", "Escape"]:
            page.keyboard.press(key)
            page.wait_for_timeout(200)
        page.keyboard.press("Tab")
        for key in ["Enter", "Space"]:
            page.keyboard.press(key)
            page.wait_for_timeout(200)
        page.wait_for_timeout(1000)
        out("KB activation keys (Enter/Space/arrows/Home/End/PgUp/PgDn/Esc, then Tab+Enter/Space) -> popups", popups)
        out("KB -> safety log", s.take())
        out("KB active at end", page.evaluate(ACTIVE_JS))
        ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
