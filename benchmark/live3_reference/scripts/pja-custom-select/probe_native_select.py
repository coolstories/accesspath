"""Probe: can the native <select> popup be operated in headless Chromium?"""
import os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import make_context, active

URL = "https://pauljadam.com/demos/custom-select.html"
NATIVE = "() => { const s = document.getElementById('select'); let o=null; try{o=s.matches(':open')}catch(e){o='n/a'}; return s.value + ' / open=' + o; }"
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    P("chromium version", b.version)
    log = []
    ctx = make_context(b, URL, log)
    page = ctx.new_page(); page.goto(URL, wait_until="networkidle")
    box = page.locator("#select").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.click(cx, cy); page.wait_for_timeout(400)
    P("after mouse click:", page.evaluate(NATIVE), active(page))
    page.mouse.click(cx, cy); page.wait_for_timeout(400)
    P("after second click:", page.evaluate(NATIVE))
    page.close()
    page = ctx.new_page(); page.goto(URL, wait_until="networkidle")
    page.mouse.move(cx, cy); page.mouse.down(); page.wait_for_timeout(300)
    page.mouse.move(cx, cy + 120, steps=10); page.mouse.up(); page.wait_for_timeout(300)
    P("mouse press-drag-release:", page.evaluate(NATIVE))
    page.close()
    for keys in [["Alt+ArrowDown", "ArrowDown", "ArrowDown", "Enter"], ["F4", "ArrowDown", "Enter"], ["ArrowRight"], ["End"], ["PageDown"]]:
        page = ctx.new_page(); page.goto(URL, wait_until="networkidle")
        for _ in range(3): page.keyboard.press("Tab")
        for k in keys:
            page.keyboard.press(k); page.wait_for_timeout(250)
            P(f"keys {keys}: after {k}: {page.evaluate(NATIVE)} active={active(page)}")
        page.close()
    P("safety:", log or "nothing aborted")
    ctx.close(); b.close()
open(os.path.join(HERE, "probe_native_select_output.txt"), "w").write("\n".join(out) + "\n")
