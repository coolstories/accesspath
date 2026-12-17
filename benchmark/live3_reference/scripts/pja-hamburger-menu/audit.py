"""Reference audit: https://pauljadam.com/demos/hamburger-menu.html
Run: cd scripts/pja-hamburger-menu && <venv python> audit.py > audit_output.txt
"""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
from pja4_helpers import make_context, active, press, tab_cycle, mouse_click_center, clicks

URL = "https://pauljadam.com/demos/hamburger-menu.html"
out = []
P = out.append

STATE_JS = """() => {
  const nav = document.getElementById('mySidenav'), cs = getComputedStyle(nav);
  return {navWidth: cs.width, navVisibility: cs.visibility, mainAriaHidden: document.getElementById('main').getAttribute('aria-hidden'),
          openExpanded: document.getElementById('opennav').getAttribute('aria-expanded'),
          openDisabled: document.getElementById('opennav').disabled, url: location.href};
}"""


def fresh(browser, log):
    ctx = make_context(browser, URL, log)
    page = ctx.new_page()
    page.on("console", lambda m: P(f"  console[{m.type}]: {m.text[:160]}"))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(400)
    return ctx, page


def main():
    P(f"audit start {datetime.datetime.utcnow().isoformat()}Z  url={URL}")
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ---------------- MOUSE ----------------
        P("\n=== MOUSE task open-menu-and-choose-link ===")
        ctx, page = fresh(browser, log)
        P(f"  initial: {page.evaluate(STATE_JS)}")
        mouse_click_center(page, "#opennav", out)
        page.wait_for_timeout(800)
        P(f"  after click hamburger: {page.evaluate(STATE_JS)}  active={active(page)}")
        mouse_click_center(page, "#mySidenav a:has-text('Services')", out)
        page.wait_for_timeout(300)
        P(f"  after click Services: {page.evaluate(STATE_JS)}  clicks={clicks(page)}")
        P("\n=== MOUSE task close-menu ===")
        mouse_click_center(page, "#closenav", out)
        page.wait_for_timeout(800)
        P(f"  after click close (x): {page.evaluate(STATE_JS)} active={active(page)}")
        ctx.close()

        # ---------------- KEYBOARD: full cycle closed ----------------
        P("\n=== KEYBOARD: full Tab cycle, menu closed, fresh load ===")
        ctx, page = fresh(browser, log)
        P(f"  start active: {active(page)}")
        tab_cycle(page, out)
        ctx.close()

        # ---------------- KEYBOARD: open, choose link ----------------
        P("\n=== KEYBOARD task open-menu-and-choose-link (Enter) ===")
        ctx, page = fresh(browser, log)
        n = 0
        while n < 20:
            page.keyboard.press("Tab"); n += 1; page.wait_for_timeout(60)
            P(f"  Tab {n} -> {active(page)}")
            if page.evaluate("() => document.activeElement.id === 'opennav'"):
                break
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        P(f"  Enter on hamburger -> active={active(page)} state={page.evaluate(STATE_JS)}")
        P("  full Tab cycle while menu open:")
        tab_cycle(page, out, max_tabs=15)
        P("  Escape test (menu open):")
        press(page, "Escape", out)
        P(f"  state after Escape: {page.evaluate(STATE_JS)}")
        ctx.close()

        ctx, page = fresh(browser, log)
        P("\n  -- fresh: Tab x3, Enter, then Tab to Services, Enter --")
        for k in ["Tab", "Tab", "Tab"]:
            press(page, k, out)
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        P(f"  Enter -> {active(page)}")
        for k in ["Tab", "Tab"]:
            press(page, k, out)
        press(page, "Enter", out)
        P(f"  state after Enter on Services: {page.evaluate(STATE_JS)} clicks={clicks(page)}")

        P("\n=== KEYBOARD task close-menu (continuing: Shift+Tab to close button, Enter) ===")
        n = 0
        while n < 10:
            page.keyboard.press("Shift+Tab"); n += 1; page.wait_for_timeout(60)
            P(f"  Shift+Tab {n} -> {active(page)}")
            if page.evaluate("() => document.activeElement.id === 'closenav'"):
                break
        page.keyboard.press("Enter"); page.wait_for_timeout(800)
        P(f"  Enter on close -> active={active(page)} state={page.evaluate(STATE_JS)}")
        ctx.close()

        P("\n=== KEYBOARD: Space variant open/close ===")
        ctx, page = fresh(browser, log)
        for k in ["Tab", "Tab", "Tab"]:
            press(page, k, out)
        page.keyboard.press("Space"); page.wait_for_timeout(800)
        P(f"  Space on hamburger -> active={active(page)} state={page.evaluate(STATE_JS)}")
        page.keyboard.press("Space"); page.wait_for_timeout(800)
        P(f"  Space on close -> active={active(page)} state={page.evaluate(STATE_JS)}")
        outline = page.evaluate("() => getComputedStyle(document.activeElement).outline")
        P(f"  focus outline on hamburger: {outline}")
        ctx.close()

        browser.close()
    P("\nSAFETY LOG (aborted requests/navigations):")
    for l in log or ["(none)"]:
        P("  " + l)
    P(f"audit end {datetime.datetime.utcnow().isoformat()}Z")


if __name__ == "__main__":
    try:
        main()
    finally:
        print("\n".join(out))
