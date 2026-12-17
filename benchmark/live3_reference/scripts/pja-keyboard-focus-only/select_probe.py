"""Probe: how a native <select> responds to keyboard and mouse in this headless Chromium on macOS.
Run: cd scripts/pja-keyboard-focus-only && <venv python> select_probe.py > select_probe_output.txt
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from pja4_helpers import make_context, active, tab_to

URL = "https://pauljadam.com/demos/keyboard-focus-only.html"
SEQS = {
    "typeahead 'Option 2'": [("type", "Option 2")],
    "typeahead 'o' 'o'": [("press", "o"), ("wait", 1200), ("press", "o")],
    "ArrowDown, ArrowDown, Enter": [("press", "ArrowDown"), ("press", "ArrowDown"), ("press", "Enter")],
    "Alt+ArrowDown, ArrowDown, Enter": [("press", "Alt+ArrowDown"), ("press", "ArrowDown"), ("press", "Enter")],
    "Space, ArrowDown, Space": [("press", "Space"), ("press", "ArrowDown"), ("press", "Space")],
    "ArrowRight": [("press", "ArrowRight")],
    "PageDown": [("press", "PageDown")],
}

with sync_playwright() as p:
    for mode, kw in [("headless-shell (default)", {"headless": True}),
                     ("new headless (channel=chromium)", {"headless": True, "channel": "chromium"})]:
        try:
            browser = p.chromium.launch(**kw)
        except Exception as e:
            print(f"[{mode}] launch failed: {str(e)[:200]}")
            continue
        print(f"\n##### {mode}  version={browser.version}")
        for name, seq in SEQS.items():
            log = []
            ctx = make_context(browser, URL, log)
            page = ctx.new_page()
            page.goto(URL, wait_until="load")
            page.wait_for_timeout(400)
            page.evaluate("() => { window.__chg = 0; document.getElementById('select').addEventListener('change', () => window.__chg++); }")
            n = tab_to(page, "() => document.activeElement.id==='select'", [], max_tabs=20)
            for op, arg in seq:
                if op == "type":
                    page.keyboard.type(arg, delay=60)
                elif op == "press":
                    page.keyboard.press(arg)
                else:
                    page.wait_for_timeout(arg)
                page.wait_for_timeout(250)
            v = page.evaluate("() => [document.getElementById('select').value, window.__chg]")
            print(f"  Tab x{n} then {name:<34} -> value={v[0]!r} change events={v[1]} active={active(page)}")
            ctx.close()
        # mouse: click select, then click where Option 2 renders
        log = []
        ctx = make_context(browser, URL, log)
        page = ctx.new_page()
        page.goto(URL, wait_until="load"); page.wait_for_timeout(400)
        b = page.locator("#select").bounding_box()
        page.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
        page.wait_for_timeout(400)
        for dy in (1.5, 2.0, 2.5, 3.0):
            page.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] * dy)
            page.wait_for_timeout(300)
            print(f"  mouse: click select then click at y+{dy}h -> value={page.evaluate('document.getElementById(`select`).value')!r}")
            if page.evaluate("document.getElementById('select').value") == "Option 2":
                break
            page.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
            page.wait_for_timeout(300)
        # mouse open + keyboard pick
        page.goto(URL, wait_until="load"); page.wait_for_timeout(400)
        page.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
        page.wait_for_timeout(300)
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(200)
        page.keyboard.press("Enter"); page.wait_for_timeout(200)
        print(f"  mouse click to open, then ArrowDown+Enter -> value={page.evaluate('document.getElementById(`select`).value')!r}")
        ctx.close()
        browser.close()
