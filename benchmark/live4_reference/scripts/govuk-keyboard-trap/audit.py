"""Reference audit: govuk-keyboard-trap test page (mouse vs keyboard-only, fresh page per run).

Scope is the test page itself. Its only control is a link to ../example-pages/keyboardtrap.html,
which is a different page (out of scope); the safety router aborts that navigation and logs it,
so the observable outcome recorded is the navigation attempt to the example page.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from safety import SafetyLog, new_session, active, press, now

URL = "https://alphagov.github.io/accessibility-tool-audit/tests/keyboard-access-keyboard-trap.html"
LOG = SafetyLog()


def main():
    print("audit start", now())
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        print("browser", b.version)

        ctx, page = new_session(b, URL, LOG)
        print("\n== inventory")
        print(page.evaluate("""() => [...document.querySelectorAll('a,button,input,select,textarea,[tabindex],[role]')].map(e =>
            `${e.tagName} "${(e.innerText||'').trim().slice(0,60)}" href=${e.getAttribute('href')} resolved=${e.href} class="${e.className}" tabIndexProp=${e.tabIndex}`).join('\\n')"""))
        print("  jQuery handlers bound to page elements:", page.evaluate("""() => {
            const out = [];
            for (const el of [window, document, ...document.querySelectorAll('*')]) {
              const ev = window.jQuery && jQuery._data(el, 'events');
              if (ev) out.push((el.tagName || (el === window ? 'window' : 'document')) + ': ' + Object.keys(ev).join(','));
            }
            return out;
        }"""))
        ctx.close()

        print("\n== follow-example-link / MOUSE")
        ctx, page = new_session(b, URL, LOG)
        n0 = len(LOG.events)
        page.get_by_role("link", name="Example page that contains a keyboard trap").click(no_wait_after=True)
        page.wait_for_timeout(1500)
        print("  safety events from click:", LOG.events[n0:])
        print("  pages:", [pg.url for pg in ctx.pages])
        ctx.close()

        print("\n== follow-example-link / KEYBOARD (Tab, Enter)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        print("  initial focus:", active(page))
        press(page, "Tab", t)
        n0 = len(LOG.events)
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        print("  safety events from Enter:", LOG.events[n0:])
        print("  pages:", [pg.url for pg in ctx.pages])
        ctx.close()

        print("\n== KEYBOARD: can focus move freely on this page? (Tab/Shift+Tab cycle, no navigation expected)")
        ctx, page = new_session(b, URL, LOG)
        t = []
        n0 = len(LOG.events)
        for _ in range(4):
            press(page, "Tab", t, wait=100)
        for _ in range(4):
            press(page, "Shift+Tab", t, wait=100)
        print("  safety events during cycle:", LOG.events[n0:], "| pages:", [pg.url for pg in ctx.pages])
        ctx.close()

        b.close()
    print("\n== safety log (all)")
    for e in LOG.events:
        print("  ", e)
    print("audit end", now())


if __name__ == "__main__":
    main()
