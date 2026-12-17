"""Reference audit: govuk-lightbox-close (mouse vs keyboard-only, fresh page per run)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from safety import SafetyLog, new_session, active, press, now

URL = "https://alphagov.github.io/accessibility-tool-audit/tests/keyboard-access-lightbox-close-button-doesnt-receive-focus.html"
LOG = SafetyLog()
BOX = ".lightbox.close-button"


def box_visible(page):
    return page.locator(BOX).is_visible()


def main():
    print("audit start", now())
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        print("browser", b.version)

        # ---------- inventory ----------
        ctx, page = new_session(b, URL, LOG)
        print("\n== inventory of focusable / interactive elements")
        print(page.evaluate("""() => [...document.querySelectorAll('a,button,input,select,textarea,[tabindex],[onclick],span.close-button,.lightbox')].map(e =>
            `${e.tagName} class="${e.className}" href=${e.getAttribute('href')} tabindex=${e.getAttribute('tabindex')} tabIndexProp=${e.tabIndex} role=${e.getAttribute('role')} visible=${!!(e.offsetWidth||e.offsetHeight)}`).join('\\n')"""))
        ctx.close()

        # ---------- open-lightbox ----------
        print("\n== open-lightbox / MOUSE")
        ctx, page = new_session(b, URL, LOG)
        print("  visible before:", box_visible(page))
        page.locator("a.open-lightbox-close-button").click()
        page.wait_for_timeout(200)
        print("  visible after mouse click on 'Open lightbox':", box_visible(page), "| url:", page.url)
        ctx.close()

        print("\n== open-lightbox / KEYBOARD (Tab, Enter)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        print("  initial focus:", active(page))
        press(page, "Tab", t)
        press(page, "Enter", t)
        print("  lightbox visible:", box_visible(page), "| url:", page.url)
        print("  note: script calls $lClose.focus() on the div; activeElement is now:", active(page))
        ctx.close()

        print("\n== open-lightbox / KEYBOARD alt (Tab, Space)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        press(page, "Tab", t)
        press(page, "Space", t)
        print("  lightbox visible after Space on link:", box_visible(page))
        ctx.close()

        # ---------- close-lightbox ----------
        print("\n== close-lightbox / MOUSE")
        ctx, page = new_session(b, URL, LOG)
        page.locator("a.open-lightbox-close-button").click()
        page.wait_for_timeout(200)
        print("  visible after open:", box_visible(page))
        bb = page.locator(".lightbox.close-button span.close-button").bounding_box()
        print("  X span bounding box:", bb)
        page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
        page.wait_for_timeout(200)
        print("  visible after mouse click on X:", box_visible(page))
        ctx.close()

        print("\n== close-lightbox / KEYBOARD: open, then full Tab cycle looking for the X")
        ctx, page = new_session(b, URL, LOG)
        t = []
        press(page, "Tab", t)
        press(page, "Enter", t)
        print("  visible:", box_visible(page))
        seen = []
        for i in range(6):
            seen.append(press(page, "Tab", t))
        print("  X span ever focused via Tab:", any("span" in s for s in seen))
        print("  Shift+Tab cycle:")
        for i in range(6):
            press(page, "Shift+Tab", t)
        print("  visible after Tab cycles:", box_visible(page))
        # try Enter / Space on the in-lightbox link?  Enter would open the external link; skip here.
        # Put focus back on 'Open lightbox' (focus position known from cycle) and try Space/Enter: no close.
        ctx.close()

        print("\n== close-lightbox / KEYBOARD: Enter/Space/arrows on reachable elements do not close; Escape does")
        ctx, page = new_session(b, URL, LOG)
        t = []
        press(page, "Tab", t)
        press(page, "Enter", t)
        print("  visible after open:", box_visible(page))
        press(page, "Enter", t)  # Enter again on 'Open lightbox'
        print("  visible after Enter again on Open link:", box_visible(page))
        press(page, "Space", t)
        for k in ["ArrowDown", "ArrowRight", "Home", "End"]:
            press(page, k, t)
        print("  visible after Space/arrows/Home/End:", box_visible(page))
        press(page, "Escape", t)
        print("  visible after Escape:", box_visible(page))
        ctx.close()

        print("\n== close-lightbox / KEYBOARD: Escape while focus is on the in-lightbox link")
        ctx, page = new_session(b, URL, LOG)
        t = []
        press(page, "Tab", t)
        press(page, "Enter", t)
        press(page, "Tab", t)
        print("  visible:", box_visible(page))
        press(page, "Escape", t)
        print("  visible after Escape:", box_visible(page))
        print("  focus after close:", active(page))
        ctx.close()

        # ---------- follow-mental-capacity-link ----------
        print("\n== follow-mental-capacity-link / MOUSE")
        ctx, page = new_session(b, URL, LOG)
        page.locator("a.open-lightbox-close-button").click()
        page.wait_for_timeout(200)
        n0 = len(LOG.events)
        page.locator(".lightbox.close-button a").click()
        page.wait_for_timeout(1500)
        print("  safety events from this click:", LOG.events[n0:])
        print("  pages in context:", [pg.url for pg in ctx.pages])
        ctx.close()

        print("\n== follow-mental-capacity-link / KEYBOARD (Tab, Enter, Tab, Enter)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        press(page, "Tab", t)
        press(page, "Enter", t)
        press(page, "Tab", t)
        n0 = len(LOG.events)
        press(page, "Enter", t, wait=1500)
        print("  safety events from this key:", LOG.events[n0:])
        print("  pages in context:", [pg.url for pg in ctx.pages])
        ctx.close()

        b.close()
    print("\n== safety log (all)")
    for e in LOG.events:
        print("  ", e)
    print("audit end", now())


if __name__ == "__main__":
    main()
