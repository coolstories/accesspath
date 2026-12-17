"""Recon: load the home page, save served + rendered HTML, print the Tab order."""
import sys, time, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from safety import new_context, active
from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "https://archive.org/"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 70
name = sys.argv[3] if len(sys.argv) > 3 else "home"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = new_context(b, ["archive.org"])
    page = ctx.new_page()
    resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
    print("status", resp.status if resp else None, page.url, page.title())
    try:
        page.wait_for_load_state("networkidle", timeout=20000)
    except Exception:
        print("networkidle timeout")
    time.sleep(3)
    if resp:
        open(f"{HERE}/source/{name}_served.html", "w").write(resp.text())
    open(f"{HERE}/source/{name}_rendered.html", "w").write(page.content())
    page.screenshot(path=f"{HERE}/source/{name}_screenshot.png")
    for i in range(n):
        page.keyboard.press("Tab")
        time.sleep(0.15)
        print(i + 1, active(page), "| url:", page.url if page.url != url else "")
    b.close()
