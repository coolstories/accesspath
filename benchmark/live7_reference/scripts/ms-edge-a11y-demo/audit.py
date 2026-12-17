"""Independent keyboard-vs-mouse audit of
https://microsoftedge.github.io/Demos/devtools-a11y-testing/

Every task: (a) mouse attempt on a fresh page, (b) keyboard-only attempt on a
fresh page (Tab/Shift+Tab/Enter/Space/arrows/Escape/typing only; no mouse, no
element.focus()/click() from script). Script-side evaluate() is used only to
OBSERVE state (activeElement, classes, scroll position, URL).
Safety routing (safety.py): POST/PUT/PATCH/DELETE, WebSockets and out-of-scope
top-level navigations are aborted and logged.
"""
import importlib.util, os, datetime
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("safety_ms", os.path.join(HERE, "safety.py"))
safety = importlib.util.module_from_spec(spec); spec.loader.exec_module(safety)

URL = "https://microsoftedge.github.io/Demos/devtools-a11y-testing/"

AE = r"""() => { const e = document.activeElement; if (!e || e === document.body) return 'BODY';
 return e.tagName + (e.id ? '#' + e.id : '') + (e.className ? '.' + String(e.className).split(' ').join('.') : '')
   + ' "' + ((e.innerText || e.value || '').trim().slice(0, 30)) + '"' + (e.getAttribute('href') ? ' href=' + e.getAttribute('href') : ''); }"""

STATE = r"""() => ({
  url: location.href,
  scrollY: Math.round(scrollY),
  donationCurrent: [...document.querySelectorAll('.donationbutton')].filter(d => d.classList.contains('current')).map(d => d.innerText),
  navCurrent: [...document.querySelectorAll('#sitenavigation li.current a')].map(a => a.innerText),
  freedonation: document.querySelector('#freedonation') ? document.querySelector('#freedonation').value : null,
  searchValue: document.querySelector('header input[type=search]') ? document.querySelector('header input[type=search]').value : null,
})"""

def section_top(page, sid):
    return page.evaluate(f"() => Math.round(document.getElementById('{sid}').getBoundingClientRect().top)")

def log(*a):
    print(*a, flush=True)


class Run:
    def __init__(self, pw):
        self.b = pw.chromium.launch(headless=True)
        log("browser: chromium", self.b.version)

    def fresh(self, tag):
        ctx = self.b.new_context(viewport={"width": 1280, "height": 860})
        safety.install(ctx, tag)
        page = ctx.new_page()
        self.dialogs = []
        def on_dialog(d):
            self.dialogs.append(f"{d.type}: {d.message}")
            d.dismiss()
        page.on("dialog", on_dialog)
        self.requests = []
        page.on("request", lambda r: self.requests.append(f"{r.method} {r.url}"))
        page.on("framenavigated", lambda f: f == page.main_frame and log(f"    [{tag}] main frame now at {f.url}"))
        page.goto(URL, wait_until="load")
        page.wait_for_timeout(800)
        self.requests.clear()
        return ctx, page

    def key(self, page, k, n=1, show=True):
        for _ in range(n):
            page.keyboard.press(k)
            page.wait_for_timeout(120)
        a = page.evaluate(AE)
        if show:
            log(f"    key {k} x{n} -> focus: {a}")
        return a

    def tab_to(self, page, pred, limit=40, desc=""):
        """Press Tab until activeElement description satisfies pred."""
        seen = []
        for i in range(1, limit + 1):
            page.keyboard.press("Tab")
            page.wait_for_timeout(60)
            a = page.evaluate(AE)
            seen.append(a)
            if pred(a):
                log(f"    Tab x{i} -> focus: {a}")
                return True, seen
        log(f"    Tab x{limit}: target {desc} never received focus. Focus sequence: " + " | ".join(seen))
        return False, seen


def main():
    log("audit started", datetime.datetime.utcnow().isoformat() + "Z")
    with sync_playwright() as pw:
        R = Run(pw)

        # ------------------------------------------------------------------
        log("\n=== TAB ORDER (fresh page, Tab x20 from document start) ===")
        ctx, page = R.fresh("taborder")
        for i in range(20):
            page.keyboard.press("Tab"); page.wait_for_timeout(50)
            log(f"  {i+1:2d} {page.evaluate(AE)}")
        log("  elements with class donationbutton/submitbutton tabindex:",
            page.evaluate("() => [...document.querySelectorAll('.donationbutton,.submitbutton')].map(e => e.innerText + ' tabIndex=' + e.tabIndex + ' role=' + e.getAttribute('role'))"))
        ctx.close()

        # ------------------------------------------------------------------
        log("\n=== T1 search-site: type a term and submit with 'go' ===")
        ctx, page = R.fresh("T1-mouse")
        page.locator("header input[type=search]").click()
        page.keyboard.type("kitten")  # typing into the field the mouse focused
        with page.expect_navigation(timeout=8000):
            page.locator("header input[type=submit]").click()
        page.wait_for_timeout(500)
        log("  MOUSE: clicked field, typed 'kitten', clicked go ->", page.url, "| requests:", [r for r in R.requests if 'photos' not in r][:3])
        ctx.close()
        ctx, page = R.fresh("T1-kbd")
        ok, _ = R.tab_to(page, lambda a: a.startswith("INPUT") and "search" not in a and "freedonation" not in a and "go" not in a, desc="search input")
        page.keyboard.type("kitten")
        log("    typed 'kitten'; field value:", page.evaluate(STATE)["searchValue"])
        with page.expect_navigation(timeout=8000):
            R.key(page, "Enter")
        page.wait_for_timeout(500)
        log("  KEYBOARD (Enter in field): ->", page.url)
        ctx.close()
        ctx, page = R.fresh("T1-kbd2")
        R.tab_to(page, lambda a: a.startswith("INPUT") and '"go"' in a, desc="go button")
        with page.expect_navigation(timeout=8000):
            R.key(page, "Enter")
        page.wait_for_timeout(500)
        log("  KEYBOARD (Tab x2 to go, Enter): ->", page.url)
        ctx.close()
        log("  note: <input type=search> has no name attribute, so the submitted GET carries no parameter (URL ends with '?') for both mouse and keyboard.")

        # ------------------------------------------------------------------
        log("\n=== T2 sidebar-section-jump: sidebar link 'Horses' scrolls to #horses ===")
        ctx, page = R.fresh("T2-mouse")
        log("  before: #horses top =", section_top(page, "horses"))
        page.locator("#sidebar nav a[href='#horses']").click()
        page.wait_for_timeout(1500)
        log("  MOUSE: click 'Horses' ->", page.url, "| #horses top =", section_top(page, "horses"), "| scrollY", page.evaluate(STATE)["scrollY"])
        ctx.close()
        ctx, page = R.fresh("T2-kbd")
        R.tab_to(page, lambda a: "href=#horses" in a, desc="Horses sidebar link")
        R.key(page, "Enter")
        page.wait_for_timeout(1500)
        log("  KEYBOARD: ->", page.url, "| #horses top =", section_top(page, "horses"), "| scrollY", page.evaluate(STATE)["scrollY"])
        for sid in ["cats", "dogs", "sheep", "alpacas"]:
            ctx.close(); ctx, page = R.fresh("T2-kbd-" + sid)
            ok, _ = R.tab_to(page, lambda a, s=sid: f"href=#{s}" in a, desc=sid)
            R.key(page, "Enter", show=False); page.wait_for_timeout(1200)
            log(f"    keyboard check #{sid}: url={page.url} top={section_top(page, sid)}")
        ctx.close()

        # ------------------------------------------------------------------
        log("\n=== T3 site-nav-select: choose a top navigation item (e.g. 'Jobs') ===")
        ctx, page = R.fresh("T3-mouse")
        log("  before: current =", page.evaluate(STATE)["navCurrent"])
        page.locator("#sitenavigation a", has_text="Jobs").click()
        page.wait_for_timeout(500)
        log("  MOUSE: click 'Jobs' -> current =", page.evaluate(STATE)["navCurrent"], "| url", page.url)
        ctx.close()
        ctx, page = R.fresh("T3-kbd")
        R.tab_to(page, lambda a: '"Jobs"' in a, desc="Jobs link")
        R.key(page, "Enter")
        page.wait_for_timeout(500)
        log("  KEYBOARD: Enter on 'Jobs' -> current =", page.evaluate(STATE)["navCurrent"], "| url", page.url)
        ctx.close()

        # ------------------------------------------------------------------
        log("\n=== T4 donation-preset-amount: select a preset donation amount (50/100/200) ===")
        ctx, page = R.fresh("T4-mouse")
        page.locator(".donationbutton", has_text="100").click()
        page.wait_for_timeout(300)
        log("  MOUSE: click '100' -> selected =", page.evaluate(STATE)["donationCurrent"], "| requests:", R.requests)
        page.locator(".donationbutton", has_text="200").click()
        page.wait_for_timeout(300)
        log("  MOUSE: click '200' -> selected =", page.evaluate(STATE)["donationCurrent"])
        ctx.close()
        ctx, page = R.fresh("T4-kbd")
        ok, seen = R.tab_to(page, lambda a: "donationbutton" in a, limit=40, desc="donationbutton divs")
        log("  KEYBOARD: preset buttons reached by Tab?", ok, "| distinct stops in one full cycle:", len(set(seen)))
        # Shift+Tab sweep as well
        ctx.close(); ctx, page = R.fresh("T4-kbd-shift")
        ok2, seen2 = R.tab_to(page, lambda a: "donationbutton" in a, limit=1, desc="(warm-up)")
        found = False
        for i in range(40):
            a = R.key(page, "Shift+Tab", show=False)
            if "donationbutton" in a:
                found = True; break
        log("  KEYBOARD: Shift+Tab x40 reached donationbutton?", found)
        # From the Other field try arrows / Enter / Space (keys a user might try)
        ctx.close(); ctx, page = R.fresh("T4-kbd-arrows")
        R.tab_to(page, lambda a: "freedonation" in a, desc="Other field")
        for k in ["Shift+Tab", "Tab", "ArrowUp", "ArrowLeft", "Enter", "Space"]:
            R.key(page, k)
        log("  KEYBOARD: after arrows/Enter/Space -> selected =", page.evaluate(STATE)["donationCurrent"])
        ctx.close()

        # ------------------------------------------------------------------
        log("\n=== T5 donation-other-amount: enter a custom amount in 'Other' ===")
        ctx, page = R.fresh("T5-mouse")
        page.locator("#freedonation").click()
        page.keyboard.type("25")
        log("  MOUSE: click field, type 25 -> value =", page.evaluate(STATE)["freedonation"])
        ctx.close()
        ctx, page = R.fresh("T5-kbd")
        R.tab_to(page, lambda a: "freedonation" in a, desc="Other field")
        page.keyboard.type("25")
        log("  KEYBOARD: typed 25 -> value =", page.evaluate(STATE)["freedonation"])
        R.key(page, "Enter")
        page.wait_for_timeout(500)
        log("  KEYBOARD: Enter in field -> dialogs:", R.dialogs, "| url", page.url, "| requests:", R.requests)
        ctx.close()

        # ------------------------------------------------------------------
        log("\n=== T6 donate-button: activate 'Donate' (div.submitbutton) ===")
        ctx, page = R.fresh("T6-mouse")
        page.locator(".submitbutton").click()
        page.wait_for_timeout(800)
        log("  MOUSE: click 'Donate' -> dialogs:", R.dialogs, "| network requests during click:", R.requests, "| url", page.url)
        ctx.close()
        ctx, page = R.fresh("T6-kbd")
        ok, seen = R.tab_to(page, lambda a: "submitbutton" in a, limit=40, desc="div.submitbutton")
        ctx.close(); ctx, page = R.fresh("T6-kbd-b")
        R.tab_to(page, lambda a: "freedonation" in a, desc="Other field")
        page.keyboard.type("25")
        for k in ["Enter", "Tab", "Enter", "Space"]:
            R.key(page, k)
        page.wait_for_timeout(500)
        log("  KEYBOARD: dialogs after Enter in Other / Tab / Enter / Space:", R.dialogs, "| requests:", R.requests)
        ctx.close()

        # ------------------------------------------------------------------
        log("\n=== T7 more-link: follow an article 'More' link (href=/cats etc.) ===")
        ctx, page = R.fresh("T7-mouse")
        try:
            page.locator("a.more[href='/cats']").click(timeout=4000)
        except Exception as e:
            log("    click error", str(e)[:100])
        page.wait_for_timeout(1000)
        log("  MOUSE: click 'More' (cats) -> url", page.url)
        ctx.close()
        ctx, page = R.fresh("T7-kbd")
        R.tab_to(page, lambda a: "href=/cats" in a, desc="More /cats")
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        log("  KEYBOARD: Enter on 'More' (cats) -> url", page.url)
        ctx.close()
        log("  (navigation attempts to https://microsoftedge.github.io/cats are outside the prefix and were aborted by safety routing; see log)")

        R.b.close()

    log("\n=== SAFETY LOG (aborted requests / navigations) ===")
    for l in safety.LOG:
        log("  " + l)
    log("audit finished", datetime.datetime.utcnow().isoformat() + "Z")


if __name__ == "__main__":
    main()
