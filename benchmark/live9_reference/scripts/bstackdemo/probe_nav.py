"""Probe: where do header links lead for mouse vs keyboard (navigation trace, 7 s)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safety
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for lid in ["offers", "favourites"]:
        for mode in ["mouse", "keyboard"]:
            ctx = b.new_context(viewport={"width": 1280, "height": 860}); safety.install(ctx)
            page = ctx.new_page(); safety.goto(page, "https://bstackdemo.com/")
            page.wait_for_selector(".shelf-item"); page.wait_for_timeout(800)
            navs = []
            page.on("framenavigated", lambda f: navs.append(f.url) if f == page.main_frame else None)
            urls = []
            if mode == "mouse":
                bb = page.locator(f"#{lid}").bounding_box()
                page.mouse.click(bb["x"]+bb["width"]/2, bb["y"]+bb["height"]/2)
            else:
                for i in range(6):
                    page.keyboard.press("Tab")
                    if page.evaluate("() => document.activeElement.id") == lid: break
                page.keyboard.press("Enter")
            for t in range(7):
                page.wait_for_timeout(1000); urls.append(page.url)
            print(lid, mode, "navs:", navs, "url per second:", urls, "h:", page.evaluate("() => (document.querySelector('h1,h2,h3,form')||{}).innerText"))
            ctx.close()
    b.close()
