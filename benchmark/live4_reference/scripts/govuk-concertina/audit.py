"""Reference audit: govuk-concertina (mouse vs keyboard-only, fresh page per run)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from safety import SafetyLog, new_session, active, press, now

URL = "https://alphagov.github.io/accessibility-tool-audit/tests/keyboard-access-concertina-items-dont-get-keyboard-focus.html"
LOG = SafetyLog()
HEADS = ["Understanding user research", "Preparing for user research", "Analysing and sharing findings"]


def state(page):
    return page.evaluate("""() => [...document.querySelectorAll('.concertina dt')].map(dt =>
        `${dt.innerText.trim()}: dt.expanded=${dt.classList.contains('expanded')} dd.visible=${!!(dt.nextElementSibling.offsetWidth||dt.nextElementSibling.offsetHeight)}`)""")


def show(page, label):
    print(f"  {label}:")
    for s in state(page):
        print("     ", s)


def main():
    print("audit start", now())
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        print("browser", b.version)

        ctx, page = new_session(b, URL, LOG)
        print("\n== inventory")
        print(page.evaluate("""() => [...document.querySelectorAll('a,button,input,select,textarea,summary,[tabindex],[role],dt,dd')].map(e =>
            `${e.tagName} "${(e.innerText||'').trim().split('\\n')[0].slice(0,40)}" tabindex=${e.getAttribute('tabindex')} tabIndexProp=${e.tabIndex} role=${e.getAttribute('role')} aria-expanded=${e.getAttribute('aria-expanded')} class="${e.className}"`).join('\\n')"""))
        print("  focusable count (a[href],button,input,select,textarea,[tabindex]):",
              page.evaluate("() => document.querySelectorAll('a[href],button,input,select,textarea,[tabindex],summary,[contenteditable]').length"))
        show(page, "initial state")
        ctx.close()

        # ---- MOUSE: expand each section, then collapse ----
        for i, h in enumerate(HEADS):
            print(f"\n== expand section {i+1} '{h}' / MOUSE")
            ctx, page = new_session(b, URL, LOG)
            dt = page.locator(".concertina dt").nth(i)
            dt.hover()
            print("  cursor style on hover:", dt.evaluate("e => getComputedStyle(e).cursor"))
            dt.click()
            page.wait_for_timeout(200)
            show(page, "after mouse click")
            ctx.close()

        print("\n== collapse an expanded section / MOUSE")
        ctx, page = new_session(b, URL, LOG)
        dt = page.locator(".concertina dt").nth(0)
        dt.click(); page.wait_for_timeout(200)
        show(page, "after 1st click")
        dt.click(); page.wait_for_timeout(200)
        show(page, "after 2nd click")
        ctx.close()

        # ---- KEYBOARD ----
        print("\n== KEYBOARD: Tab cycle from page load (12 presses)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        print("  initial focus:", active(page))
        for _ in range(12):
            press(page, "Tab", t, wait=80)
        print("  Shift+Tab cycle:")
        for _ in range(6):
            press(page, "Shift+Tab", t, wait=80)
        show(page, "state after Tab cycles")
        ctx.close()

        print("\n== KEYBOARD: activation keys / arrows / Home/End / PageDown with whatever has focus")
        ctx, page = new_session(b, URL, LOG)
        t = []
        press(page, "Tab", t)
        for k in ["Enter", "Space", "ArrowDown", "ArrowDown", "ArrowRight", "ArrowUp", "Home", "End",
                  "PageDown", "PageUp", "Escape", "Shift+Tab", "Enter", "Space"]:
            press(page, k, t, wait=80)
        show(page, "state after key presses")
        ctx.close()

        print("\n== KEYBOARD: type-ahead / find-style typing of a heading's text (no find bar in headless)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        page.keyboard.type("Preparing", delay=30)
        page.wait_for_timeout(150)
        print("  focus after typing:", active(page))
        press(page, "Enter", t)
        show(page, "state after typing + Enter")
        ctx.close()

        print("\n== KEYBOARD: caret-browsing toggle F7 then arrows + Enter (headless Chromium)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        for k in ["F7", "ArrowDown", "ArrowDown", "Enter", "Space"]:
            press(page, k, t, wait=100)
        show(page, "state after F7 route")
        ctx.close()

        b.close()
    print("\n== safety log (all)")
    for e in LOG.events:
        print("  ", e)
    if not LOG.events:
        print("   (no aborted requests, websockets, navigations or popups)")
    print("audit end", now())


if __name__ == "__main__":
    main()
