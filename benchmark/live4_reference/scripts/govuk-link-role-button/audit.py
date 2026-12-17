"""Reference audit: GOV.UK 'Link with a role=button does not work with space bar'.

Keyboard runs use only page.keyboard.press(); mouse runs use only page.mouse.
No element.focus()/click() via script. Safety routing in ./safety.py.
"""
import json, sys, os
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safety import Safety

URL = ("https://alphagov.github.io/accessibility-tool-audit/tests/"
       "keyboard-access-link-with-a-rolebutton-does-not-work-with-space-bar.html")

ACTIVE_JS = """() => { const e = document.activeElement; if (!e) return null;
  return {tag: e.tagName, id: e.id, cls: e.className, role: e.getAttribute('role'),
          href: e.getAttribute('href'), text: (e.innerText||'').trim().slice(0,60)}; }"""


def fresh(browser):
    s = Safety(URL)
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    s.install(ctx)
    page = ctx.new_page()
    popups = []
    page.on("popup", lambda p: popups.append(p.url))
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

        # Inventory
        ctx, page, s, _ = fresh(browser)
        inv = page.evaluate("""() => Array.from(document.querySelectorAll('a,button,input,select,textarea,[tabindex],[onclick],[role]'))
            .map(e => ({tag:e.tagName, role:e.getAttribute('role'), href:e.getAttribute('href'), cls:e.className, text:e.innerText.trim(), tabIndex:e.tabIndex}))""")
        out("inventory", inv)
        out("forms", page.evaluate("document.forms.length"))
        out("safety-log-after-load", s.take())
        ctx.close()

        # MOUSE
        ctx, page, s, popups = fresh(browser)
        box = page.locator("a.button").bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(1000)
        out("MOUSE click Continue -> safety log", s.take())
        out("MOUSE url after", page.url)
        ctx.close()

        # KEYBOARD: Tab then Enter
        ctx, page, s, popups = fresh(browser)
        page.keyboard.press("Tab")
        out("KB Tab x1 active", page.evaluate(ACTIVE_JS))
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        out("KB Enter -> safety log", s.take())
        ctx.close()

        # KEYBOARD: Tab then Space
        ctx, page, s, popups = fresh(browser)
        page.keyboard.press("Tab")
        out("KB Tab x1 active", page.evaluate(ACTIVE_JS))
        y0 = page.evaluate("window.scrollY")
        page.keyboard.press("Space")
        page.wait_for_timeout(1000)
        out("KB Space -> safety log", s.take())
        out("KB Space scrollY before/after", [y0, page.evaluate("window.scrollY")])
        out("KB Space active after", page.evaluate(ACTIVE_JS))
        ctx.close()

        # KEYBOARD: Shift+Tab from start (reverse order) then Enter
        ctx, page, s, popups = fresh(browser)
        page.keyboard.press("Shift+Tab")
        out("KB Shift+Tab x1 active", page.evaluate(ACTIVE_JS))
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        out("KB Shift+Tab Enter -> safety log", s.take())
        ctx.close()

        # Focus order: how many tab stops
        ctx, page, s, popups = fresh(browser)
        seq = []
        for i in range(4):
            page.keyboard.press("Tab")
            seq.append(page.evaluate(ACTIVE_JS))
        out("KB tab sequence x4", seq)
        ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
