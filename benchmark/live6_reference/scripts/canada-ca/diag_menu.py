"""Diagnose when the Canada.ca site menu (sitemenu-v2-en.html) is fetched and what happens to
keyboard focus when MENU is opened before/after it arrives. Keys only after page load."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety

HOST, PREFIX, START = "www.canada.ca", "/", "https://www.canada.ca/en.html"

with sync_playwright() as p:
    b = p.chromium.launch()
    for trial, wait_ms in enumerate([500, 2500, 8000]):
        ctx = safety.new_context(b, HOST, PREFIX)
        page = ctx.new_page()
        t0 = [None]
        ev = []
        page.on("request", lambda r: ev.append((round(time.time() - t0[0], 2), "REQ", r.url)) if "sitemenu" in r.url else None)
        page.on("requestfinished", lambda r: ev.append((round(time.time() - t0[0], 2), "DONE", r.url)) if "sitemenu" in r.url else None)
        t0[0] = time.time()
        page.goto(START, wait_until="load", timeout=60000)
        ev.append((round(time.time() - t0[0], 2), "LOAD", ""))
        page.wait_for_timeout(wait_ms)
        for i in range(12):
            page.keyboard.press("Tab")
            if page.evaluate("document.activeElement.tagName==='BUTTON' && document.activeElement.parentElement.classList.contains('gcweb-menu')"):
                break
        ev.append((round(time.time() - t0[0], 2), "FOCUS-BTN", safety.active(page)))
        page.keyboard.press("Enter")
        for k in range(8):
            page.wait_for_timeout(500)
            ev.append((round(time.time() - t0[0], 2), f"after Enter +{(k+1)*0.5}s", safety.active(page)))
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(300)
        ev.append((round(time.time() - t0[0], 2), "ArrowDown", safety.active(page)))
        page.keyboard.press("Shift+Tab"); page.wait_for_timeout(300)
        ev.append((round(time.time() - t0[0], 2), "Shift+Tab", safety.active(page)))
        page.keyboard.press("Enter"); page.wait_for_timeout(500)
        ev.append((round(time.time() - t0[0], 2), "Enter", safety.active(page)))
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        ev.append((round(time.time() - t0[0], 2), "Enter", safety.active(page)))
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(300)
        ev.append((round(time.time() - t0[0], 2), "ArrowDown", safety.active(page)))
        print(f"--- trial {trial} (wait {wait_ms} ms after load before tabbing)")
        for e in ev:
            print("  ", e)
        ctx.close()
    b.close()
