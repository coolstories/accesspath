"""Check whether Escape closes the initialised Canada.ca main menu (keys only)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import safety
import audit

with sync_playwright() as p:
    b = p.chromium.launch()
    for scenario in ["escape-from-first-item", "escape-from-submenu-item", "escape-from-button-after-shift-tab"]:
        ctx, page = audit.fresh(b, True)
        log = []
        audit.to_menu_button(page, log)
        audit.press(page, "Enter", log, 800)
        if scenario == "escape-from-submenu-item":
            audit.press(page, "ArrowRight", log, 500)
            audit.press(page, "ArrowDown", log, 500)
        for k in range(3):
            audit.press(page, "Escape", log, 500)
            log.append(f"   state: {audit.menu_state(page)}")
        log.append("   events check: " + str(page.evaluate("""() => { const b = document.querySelector('#mainMenuBtn'); const ul = b.nextElementSibling; return {cls: ul.className, disp: getComputedStyle(ul).display}; }""")))
        audit.press(page, "Enter", log, 600)
        log.append(f"   after Enter on button: {audit.menu_state(page)}")
        print("=== " + scenario)
        for l in log:
            print("  ", l)
        ctx.close()
    b.close()
