"""Reference audit: govuk-dropdown-nav (mouse vs keyboard-only, fresh page per run)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from safety import SafetyLog, new_session, active, press, now

URL = "https://alphagov.github.io/accessibility-tool-audit/tests/keyboard-access-dropdown-navigation-only-the-top-level-items-receive-focus.html"
LOG = SafetyLog()
SUB = ["Benefits entitlement", "Benefits for families", "Carers and disability benefits"]


def submenu_visible(page):
    return page.locator("ul.submenu").is_visible()


def main():
    print("audit start", now())
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        print("browser", b.version)

        ctx, page = new_session(b, URL, LOG)
        print("\n== inventory")
        print(page.evaluate("""() => [...document.querySelectorAll('a,button,input,[tabindex],[role],ul.submenu')].map(e =>
            `${e.tagName} "${(e.innerText||'').trim().split('\\n')[0].slice(0,40)}" href=${e.getAttribute('href')} tabIndexProp=${e.tabIndex} role=${e.getAttribute('role')} aria-haspopup=${e.getAttribute('aria-haspopup')} aria-expanded=${e.getAttribute('aria-expanded')} display=${getComputedStyle(e).display} visible=${!!(e.offsetWidth||e.offsetHeight)}`).join('\\n')"""))
        ctx.close()

        # ---------- reveal-submenu ----------
        print("\n== reveal-submenu / MOUSE (hover top-level item)")
        ctx, page = new_session(b, URL, LOG)
        print("  submenu visible before:", submenu_visible(page))
        bb = page.locator("nav.dropdown-nav > ul > li > a").bounding_box()
        page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
        page.wait_for_timeout(200)
        print("  submenu visible while hovering 'Benefits':", submenu_visible(page))
        page.mouse.move(900, 700)
        page.wait_for_timeout(200)
        print("  submenu visible after mouse moves away:", submenu_visible(page))
        ctx.close()

        print("\n== reveal-submenu / KEYBOARD")
        ctx, page = new_session(b, URL, LOG)
        t = []
        print("  initial focus:", active(page))
        press(page, "Tab", t)
        print("  submenu visible with focus on 'Benefits':", submenu_visible(page))
        for k in ["ArrowDown", "ArrowRight", "Space", "Escape", "Home", "End", "ArrowUp", "ArrowLeft"]:
            press(page, k, t, wait=100)
            print("     submenu visible:", submenu_visible(page))
        ctx.close()

        print("\n== KEYBOARD: full Tab / Shift+Tab cycle (which elements are focus stops?)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        for _ in range(6):
            press(page, "Tab", t, wait=80)
            print("     submenu visible:", submenu_visible(page))
        for _ in range(4):
            press(page, "Shift+Tab", t, wait=80)
        ctx.close()

        # ---------- follow-benefits-link ----------
        print("\n== follow-benefits-link / MOUSE")
        ctx, page = new_session(b, URL, LOG)
        n0 = len(LOG.events)
        page.locator("nav.dropdown-nav > ul > li > a").click(no_wait_after=True)
        page.wait_for_timeout(1500)
        print("  safety events from click:", LOG.events[n0:])
        print("  page url:", page.url)
        ctx.close()

        print("\n== follow-benefits-link / KEYBOARD (Tab, Enter)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        press(page, "Tab", t)
        n0 = len(LOG.events)
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        print("  safety events from Enter:", LOG.events[n0:])
        print("  page url:", page.url)
        ctx.close()

        # ---------- follow each submenu link ----------
        for name in SUB:
            print(f"\n== follow submenu link '{name}' / MOUSE (hover Benefits, move into submenu, click)")
            ctx, page = new_session(b, URL, LOG)
            bb = page.locator("nav.dropdown-nav > ul > li > a").bounding_box()
            page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
            page.wait_for_timeout(150)
            link = page.get_by_role("link", name=name, exact=True)
            lb = link.bounding_box()
            print("  submenu link box while hovering:", lb)
            page.mouse.move(lb["x"] + 5, lb["y"] + lb["height"] / 2, steps=5)
            page.wait_for_timeout(100)
            print("  submenu still visible with pointer on link:", submenu_visible(page))
            page.mouse.click(lb["x"] + 5, lb["y"] + lb["height"] / 2)
            page.wait_for_timeout(300)
            print("  page url after click:", page.url)
            ctx.close()

            print(f"== follow submenu link '{name}' / KEYBOARD")
            ctx, page = new_session(b, URL, LOG)
            t = []
            focused = []
            for _ in range(5):
                focused.append(press(page, "Tab", t, wait=80))
            print(f"  '{name}' ever focused by Tab:", any(name in f for f in focused))
            press(page, "Tab", t)  # land on Benefits again if wrapped
            for k in ["ArrowDown", "Tab"]:
                press(page, k, t, wait=80)
            print("  page url:", page.url, "| submenu visible:", submenu_visible(page))
            ctx.close()

        b.close()
    print("\n== safety log (all)")
    for e in LOG.events:
        print("  ", e)
    print("audit end", now())


if __name__ == "__main__":
    main()
