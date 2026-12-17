"""Independent keyboard-vs-mouse audit of
https://docs.acquia.com/web-governance/can-all-functionality-be-operated-keyboard

Per task: (a) mouse attempt on a fresh page, (b) keyboard-only attempt on a
fresh page (Tab/Shift+Tab/Enter/Space/arrows/Escape/typing only; no mouse, no
element.focus()/click() from script). evaluate() is used only to OBSERVE state.
Safety routing (safety.py): POST/PUT/PATCH/DELETE, WebSockets and out-of-scope
top-level navigations are aborted and logged.

Cookie banner (TrustArc, aria-modal, traps focus): declined once, by keyboard
(Tab to "Decline All", Enter); the resulting cookie state is reused for every
fresh context so that each test page starts without the banner.
"""
import importlib.util, os, datetime, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("safety_acq", os.path.join(HERE, "safety.py"))
safety = importlib.util.module_from_spec(spec); spec.loader.exec_module(safety)

URL = "https://docs.acquia.com/web-governance/can-all-functionality-be-operated-keyboard"
STATE_FILE = os.path.join(HERE, "cookie_state.json")

AE = r"""() => { const e = document.activeElement; if (!e || e === document.body) return 'BODY';
 const lab = e.getAttribute('aria-label') || e.getAttribute('title') || (e.innerText || '').trim().slice(0, 45).replace(/\s+/g, ' ');
 return e.tagName + (e.id ? '#' + e.id : '') + ' [' + lab + ']' + (e.getAttribute('href') ? ' href=' + e.getAttribute('href') : '')
   + (e.getAttribute('aria-haspopup') ? ' haspopup=' + e.getAttribute('aria-haspopup') : '')
   + (e.getAttribute('aria-expanded') ? ' expanded=' + e.getAttribute('aria-expanded') : ''); }"""

OPEN = r"""() => { const vis = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
 return [...document.querySelectorAll('[role=dialog],[role=menu]')].filter(vis).map(d => d.getAttribute('role') + ': ' + (d.getAttribute('aria-label') || d.innerText || '').trim().slice(0, 70).replace(/\s+/g, ' ')); }"""


def log(*a):
    print(*a, flush=True)


class Run:
    def __init__(self, pw):
        self.b = pw.chromium.launch(headless=True)
        log("browser: chromium", self.b.version)

    def new_ctx(self, tag, state=True):
        kw = dict(viewport={"width": 1280, "height": 860})
        if state and os.path.exists(STATE_FILE):
            kw["storage_state"] = STATE_FILE
        ctx = self.b.new_context(**kw)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://docs.acquia.com")
        safety.install(ctx, tag)
        return ctx

    def fresh(self, tag):
        ctx = self.new_ctx(tag)
        page = ctx.new_page()
        page.goto(URL, wait_until="load", timeout=60000)
        page.wait_for_timeout(3500)
        banner = page.locator("#truste-consent-track").count()
        if banner:
            log(f"    [{tag}] WARNING cookie banner present")
        return ctx, page

    def ae(self, page):
        return page.evaluate(AE)

    def key(self, page, k, wait=400, show=True):
        page.keyboard.press(k)
        page.wait_for_timeout(wait)
        a = self.ae(page)
        if show:
            log(f"    key {k} -> focus: {a}")
        return a

    def tab_to(self, page, pred, limit=260, desc="", key="Tab"):
        seen = []
        for i in range(1, limit + 1):
            page.keyboard.press(key)
            page.wait_for_timeout(40)
            a = self.ae(page)
            seen.append(a)
            if pred(a):
                log(f"    {key} x{i} -> focus: {a}")
                return True, seen
        log(f"    {key} x{limit}: {desc} never received focus ({len(set(seen))} distinct focus stops seen)")
        return False, seen


def main():
    log("audit started", datetime.datetime.utcnow().isoformat() + "Z")
    with sync_playwright() as pw:
        R = Run(pw)

        # ---------------- cookie banner (choice recorded; not a task) -------------
        log("\n=== COOKIE BANNER: decline by keyboard ===")
        if os.path.exists(STATE_FILE):
            os.remove(STATE_FILE)
        ctx = R.new_ctx("cookie", state=False)
        page = ctx.new_page()
        page.goto(URL, wait_until="load", timeout=60000)
        page.wait_for_timeout(4000)
        log("  banner present:", page.locator("#truste-consent-track").count())
        ok, _ = R.tab_to(page, lambda a: "Decline All" in a, limit=10, desc="Decline All")
        page.keyboard.press("Enter")
        page.wait_for_timeout(6000); page.wait_for_load_state("load"); page.wait_for_timeout(2000)
        log("  after Enter on Decline All: banner present:", page.locator("#truste-consent-track").count(), "url", page.url)
        ctx.storage_state(path=STATE_FILE)
        ctx.close()

        # ---------------- full tab order ----------------
        log("\n=== FULL TAB ORDER (fresh page) ===")
        ctx, page = R.fresh("taborder")
        first = None
        for i in range(1, 320):
            page.keyboard.press("Tab"); page.wait_for_timeout(30)
            a = R.ae(page)
            if i == 1:
                first = a
            elif a == first:
                log(f"  {i:3d} {a}  <-- wrapped to first stop; cycle length {i-1} (plus browser UI)")
                break
            log(f"  {i:3d} {a}")
        log("  launcher/user-menu trigger elements:", page.evaluate(
            "() => [...document.querySelectorAll('div[aria-haspopup=menu]')].map(d => d.tagName + ' id=' + d.id + ' type=' + d.getAttribute('type') + ' tabIndex=' + d.tabIndex + ' role=' + d.getAttribute('role') + ' text=' + d.innerText.trim())"))
        ctx.close()

        # ---------------- A1 open header mega menu ----------------
        log("\n=== A1 header-menu-open: open 'Product Guides' menu in the top header ===")
        trig = "header button:has-text('Product Guides')"
        ctx, page = R.fresh("A1-mouse")
        box = page.locator(trig).bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(1200)
        exp = page.locator(trig).get_attribute("aria-expanded")
        links = page.evaluate("() => [...document.querySelectorAll('header a')].filter(a => {const r=a.getBoundingClientRect(); return r.width>0 && r.top>70}).map(a=>a.innerText.trim()).slice(0,6)")
        log("  MOUSE hover: aria-expanded =", exp, "| visible menu links sample:", links)
        ctx.close()
        ctx, page = R.fresh("A1-kbd")
        R.tab_to(page, lambda a: "Product Guides" in a, desc="Product Guides")
        R.key(page, "Enter", wait=900)
        exp = page.locator(trig).get_attribute("aria-expanded")
        links = page.evaluate("() => [...document.querySelectorAll('header a')].filter(a => {const r=a.getBoundingClientRect(); return r.width>0 && r.top>70}).map(a=>a.innerText.trim()).slice(0,6)")
        log("  KEYBOARD Enter: aria-expanded =", exp, "| visible menu links sample:", links)
        R.key(page, "Tab")
        R.key(page, "ArrowDown")
        ctx.close()

        # ---------------- A2 close header mega menu ----------------
        log("\n=== A2 header-menu-close: close the open 'Product Guides' menu ===")
        ctx, page = R.fresh("A2-mouse")
        page.locator(trig).click(); page.wait_for_timeout(800)
        log("  MOUSE click trigger: expanded =", page.locator(trig).get_attribute("aria-expanded"))
        page.locator(trig).click(); page.wait_for_timeout(800)
        log("  MOUSE click trigger again: expanded =", page.locator(trig).get_attribute("aria-expanded"))
        page.locator(trig).hover(); page.wait_for_timeout(1000)
        log("  MOUSE hover: expanded =", page.locator(trig).get_attribute("aria-expanded"))
        page.mouse.move(640, 600); page.wait_for_timeout(1500)
        log("  MOUSE move pointer away: expanded =", page.locator(trig).get_attribute("aria-expanded"))
        ctx.close()
        ctx, page = R.fresh("A2-kbd")
        R.tab_to(page, lambda a: "Product Guides" in a, desc="Product Guides")
        R.key(page, "Enter", wait=900)
        log("    expanded after Enter =", page.locator(trig).get_attribute("aria-expanded"))
        R.key(page, "Tab")
        R.key(page, "Escape", wait=900)
        log("  KEYBOARD Escape (focus inside menu): expanded =", page.locator(trig).get_attribute("aria-expanded"))
        R.key(page, "Enter", wait=900)
        log("    re-opened with Enter: expanded =", page.locator(trig).get_attribute("aria-expanded"))
        R.key(page, "Enter", wait=900)
        log("  KEYBOARD Enter on trigger again: expanded =", page.locator(trig).get_attribute("aria-expanded"))
        ctx.close()

        # ---------------- A3 notifications panel ----------------
        log("\n=== A3 notifications-open: open the Notifications panel (bell) ===")
        bell = "button[title='Notifications']"
        ctx, page = R.fresh("A3-mouse")
        page.locator(bell).click(); page.wait_for_timeout(1200)
        log("  MOUSE click bell: open =", page.evaluate(OPEN))
        page.keyboard.press("Escape"); page.wait_for_timeout(800)  # cleanup only
        ctx.close()
        ctx, page = R.fresh("A3-kbd")
        R.tab_to(page, lambda a: "[Notifications]" in a, desc="bell")
        R.key(page, "Enter", wait=1200)
        log("  KEYBOARD Enter: open =", page.evaluate(OPEN))
        R.key(page, "Escape", wait=900)
        log("  KEYBOARD Escape: open =", page.evaluate(OPEN))
        ctx.close()

        # ---------------- A4 search panel ----------------
        log("\n=== A4 search-panel-open: open the search panel and type a query ===")
        sbtn = "button[aria-label='Search documentation']"
        ctx, page = R.fresh("A4-mouse")
        page.locator(sbtn).click(); page.wait_for_timeout(1500)
        log("  MOUSE click search icon: open =", page.evaluate(OPEN), "| url", page.url)
        page.locator("input[placeholder^='Ask a question']").click()
        page.keyboard.type("keyboard trap", delay=60)
        page.wait_for_timeout(2500)
        log("  MOUSE typed query: url", page.url, "| open =", page.evaluate(OPEN))
        ctx.close()
        ctx, page = R.fresh("A4-kbd")
        R.tab_to(page, lambda a: "Search documentation" in a, desc="search icon")
        R.key(page, "Enter", wait=1500)
        log("  KEYBOARD Enter: open =", page.evaluate(OPEN), "| url", page.url)
        R.tab_to(page, lambda a: a.startswith("INPUT"), limit=8, desc="search input")
        page.keyboard.type("keyboard trap", delay=60)
        page.wait_for_timeout(2500)
        log("  KEYBOARD typed query: url", page.url, "| open =", page.evaluate(OPEN))
        R.key(page, "Escape", wait=900)
        log("  KEYBOARD Escape: open =", page.evaluate(OPEN))
        ctx.close()

        # ---------------- A5 / A6 Copilot dialog ----------------
        log("\n=== A5 copilot-dialog-open: open the 'Help' (Acquia Copilot) dialog ===")
        help_btn = "button:has-text('Help')"
        ctx, page = R.fresh("A5-mouse")
        page.locator(help_btn).first.click(); page.wait_for_timeout(1200)
        log("  MOUSE click Help: open =", page.evaluate(OPEN))
        ctx.close()
        ctx, page = R.fresh("A5-kbd")
        R.tab_to(page, lambda a: "[Help]" in a, desc="Help")
        R.key(page, "Enter", wait=1200)
        log("  KEYBOARD Enter on Help: open =", page.evaluate(OPEN))
        ctx.close()
        ctx, page = R.fresh("A5-kbd2")
        R.tab_to(page, lambda a: "Acquia Copilot - AI Assistant" in a, desc="header copilot icon")
        R.key(page, "Space", wait=1200)
        log("  KEYBOARD Space on header Copilot icon: open =", page.evaluate(OPEN))
        ctx.close()

        log("\n=== A6 copilot-dialog-close: close the Copilot dialog ===")
        ctx, page = R.fresh("A6-mouse")
        page.locator(help_btn).first.click(); page.wait_for_timeout(1200)
        log("  opened:", page.evaluate(OPEN))
        close = page.locator("[role=dialog] button:has(span.sr-only:text-is('Close')), [role=dialog] button[aria-label='Close'], [role=dialog] [data-slot=dialog-close]")
        log("    close buttons in dialog:", close.count())
        if close.count():
            close.first.click()
        page.wait_for_timeout(1000)
        log("  MOUSE click dialog close (X): open =", page.evaluate(OPEN))
        ctx.close()
        ctx, page = R.fresh("A6-kbd")
        R.tab_to(page, lambda a: "[Help]" in a, desc="Help")
        R.key(page, "Enter", wait=1200)
        log("    opened:", page.evaluate(OPEN))
        R.key(page, "Escape", wait=1000)
        log("  KEYBOARD Escape: open =", page.evaluate(OPEN))
        R.key(page, "Enter", wait=1200)
        ok, _ = R.tab_to(page, lambda a: "[Close]" in a, limit=10, desc="dialog Close button")
        if ok:
            R.key(page, "Enter", wait=1000)
            log("  KEYBOARD Tab to Close + Enter: open =", page.evaluate(OPEN))
        ctx.close()

        # ---------------- A7 product launcher ----------------
        for tid, label, idx in [("A7", "Open product launcher", 0), ("A8", "Open user menu", 1)]:
            log(f"\n=== {tid} {'product-launcher-open' if idx == 0 else 'user-menu-open'}: open the '{label}' menu (header icon) ===")
            loc = f"div[aria-haspopup=menu] >> nth={idx}"
            ctx, page = R.fresh(f"{tid}-mouse")
            page.locator(loc).click(); page.wait_for_timeout(1200)
            items = page.evaluate("() => [...document.querySelectorAll('[role=menu] [role=menuitem], [role=menu] a')].map(a => (a.innerText||'').trim().replace(/\\s+/g,' ') + ' -> ' + (a.getAttribute('href')||'')).slice(0,12)")
            log("  MOUSE click: open =", page.evaluate(OPEN))
            log("    menu items:", items)
            ctx.close()
            ctx, page = R.fresh(f"{tid}-kbd")
            ok, seen = R.tab_to(page, lambda a, l=label: l in a, limit=260, desc=label)
            log("    focus stops containing 'haspopup=menu':", [s for s in seen if 'haspopup=menu' in s])
            ctx.close()
            ctx, page = R.fresh(f"{tid}-kbd-b")
            ok, seen = R.tab_to(page, lambda a, l=label: l in a, limit=260, desc=label, key="Shift+Tab")
            ctx.close()
            ctx, page = R.fresh(f"{tid}-kbd-c")
            R.tab_to(page, lambda a: "Search documentation" in a, desc="search icon (neighbour)")
            for k in ["Tab", "Shift+Tab", "ArrowRight", "ArrowRight", "ArrowDown", "Enter"]:
                R.key(page, k, wait=500)
            log("  KEYBOARD neighbours/arrows: open =", page.evaluate(OPEN))
            ctx.close()

        # ---------------- A9 left sidebar collapse ----------------
        log("\n=== A9 left-sidebar-collapse: hide the left section navigation with 'Close sidebar' ===")
        navlink = "a[href='/web-governance/pdf-checks']"
        def nav_visible(page):
            # observe: x of the 'Introduction' content heading and what is painted at a point inside the left nav column
            return page.evaluate("""() => { const h = [...document.querySelectorAll('h2')].find(x => x.innerText.trim() === 'Introduction');
              const el = document.elementFromPoint(100, 555); const a = el && el.closest('a');
              return {contentHeadingX: h ? Math.round(h.getBoundingClientRect().x) : null, atLeftNavPoint: a ? 'link: ' + a.innerText.trim().slice(0, 30) : (el ? el.tagName : null)}; }""")
        ctx, page = R.fresh("A9-mouse")
        log("  before:", nav_visible(page))
        page.locator("button:has-text('Close sidebar')").first.click(); page.wait_for_timeout(1200)
        log("  MOUSE click Close sidebar:", nav_visible(page), "| toggle now labelled:", page.locator("button:has-text('Open sidebar')").count(), "button(s) now labelled 'Open sidebar'")
        page.locator("button:has-text('Open sidebar')").first.click(); page.wait_for_timeout(1200)
        log("  MOUSE click Open sidebar:", nav_visible(page))
        ctx.close()
        ctx, page = R.fresh("A9-kbd")
        R.tab_to(page, lambda a: "Close sidebar" in a, desc="Close sidebar")
        R.key(page, "Enter", wait=1200)
        log("  KEYBOARD Enter:", nav_visible(page))
        R.key(page, "Enter", wait=1200)
        log("  KEYBOARD Enter again:", nav_visible(page))
        ctx.close()

        # ---------------- A10 submenu toggle ----------------
        log("\n=== A10 nav-submenu-expand: expand '2.1.2 No keyboard trap' submenu in left nav ===")
        tog = "button[aria-label='Toggle 2.1.2 No keyboard trap submenu']"
        def sub(page):
            return page.evaluate(f"() => {{ const b = document.querySelector(\"{tog}\"); const c = document.getElementById(b.getAttribute('aria-controls')); return {{expanded: b.getAttribute('aria-expanded'), children: c ? [...c.querySelectorAll('a')].filter(a => a.getBoundingClientRect().height > 0).map(a => a.innerText.trim().slice(0,40)) : null}}; }}")
        ctx, page = R.fresh("A10-mouse")
        log("  before:", sub(page))
        page.locator(tog).click(); page.wait_for_timeout(800)
        log("  MOUSE click:", sub(page))
        page.locator(tog).click(); page.wait_for_timeout(800)
        log("  MOUSE click again (collapse):", sub(page))
        ctx.close()
        ctx, page = R.fresh("A10-kbd")
        R.tab_to(page, lambda a: "Toggle 2.1.2 No keyboard trap submenu" in a, desc="toggle")
        R.key(page, "Enter", wait=800)
        log("  KEYBOARD Enter:", sub(page))
        R.key(page, "Space", wait=800)
        log("  KEYBOARD Space (collapse):", sub(page))
        ctx.close()

        # ---------------- A11 TOC accordion ----------------
        log("\n=== A11 toc-collapse: collapse the 'Table of Contents' accordion ===")
        toc = "button:has-text('Table of Contents')"
        def tocst(page):
            return page.evaluate("() => { const b = [...document.querySelectorAll('button')].find(x => x.innerText.trim() === 'Table of Contents'); const r = document.getElementById(b.getAttribute('aria-controls')); return {expanded: b.getAttribute('aria-expanded'), regionHeight: r ? Math.round(r.getBoundingClientRect().height) : null}; }")
        ctx, page = R.fresh("A11-mouse")
        log("  before:", tocst(page))
        page.locator(toc).click(); page.wait_for_timeout(800)
        log("  MOUSE click:", tocst(page))
        page.locator(toc).click(); page.wait_for_timeout(800)
        log("  MOUSE click again (expand):", tocst(page))
        ctx.close()
        ctx, page = R.fresh("A11-kbd")
        R.tab_to(page, lambda a: "[Table of Contents]" in a, desc="TOC trigger")
        R.key(page, "Enter", wait=800)
        log("  KEYBOARD Enter:", tocst(page))
        R.key(page, "Space", wait=800)
        log("  KEYBOARD Space (expand):", tocst(page))
        ctx.close()

        # ---------------- A12 TOC jump ----------------
        log("\n=== A12 toc-jump: jump to 'How to review it' via a Table of Contents entry ===")
        def headtop(page):
            return page.evaluate("() => { const h = document.getElementById('section-how-to-review-it') || [...document.querySelectorAll('h2,h3,h4')].find(x => x.innerText.trim().startsWith('How to review it')); return {scrollY: Math.round(scrollY), headingTop: h ? Math.round(h.getBoundingClientRect().top) : null, url: location.href}; }")
        ctx, page = R.fresh("A12-mouse")
        log("  before:", headtop(page))
        page.locator("button:has-text('How to review it')").click(); page.wait_for_timeout(1800)
        log("  MOUSE click:", headtop(page))
        ctx.close()
        ctx, page = R.fresh("A12-kbd")
        R.tab_to(page, lambda a: a.startswith("BUTTON") and "[How to review it]" in a, desc="TOC entry")
        R.key(page, "Enter", wait=1800)
        log("  KEYBOARD Enter:", headtop(page))
        R.key(page, "Tab")
        ctx.close()

        # ---------------- A13 image lightbox ----------------
        log("\n=== A13 image-lightbox-open: open the user-story image in a lightbox (and close it) ===")
        img = "button:has(img[alt^='A lady'])"
        ctx, page = R.fresh("A13-mouse")
        page.locator(img).click(); page.wait_for_timeout(1200)
        log("  MOUSE click image: open =", page.evaluate(OPEN))
        page.mouse.click(30, 830); page.wait_for_timeout(1000)
        log("  MOUSE click on backdrop: open =", page.evaluate(OPEN))
        ctx.close()
        ctx, page = R.fresh("A13-kbd")
        R.tab_to(page, lambda a: a.startswith("BUTTON") and "haspopup=dialog" in a and "[]" in a, desc="image button")
        R.key(page, "Enter", wait=1200)
        log("  KEYBOARD Enter: open =", page.evaluate(OPEN))
        R.key(page, "Escape", wait=900)
        log("  KEYBOARD Escape: open =", page.evaluate(OPEN))
        ctx.close()

        # ---------------- A14 copy code ----------------
        log("\n=== A14 copy-code: copy the first code example to the clipboard ===")
        SENT = "() => navigator.clipboard.writeText('SENTINEL')"
        READ = "() => navigator.clipboard.readText()"
        ctx, page = R.fresh("A14-mouse")
        page.evaluate(SENT)
        page.locator("button:has-text('copy')").first.click(); page.wait_for_timeout(800)
        clip = page.evaluate(READ)
        log("  MOUSE click copy: clipboard =", json.dumps(clip[:90]))
        ctx.close()
        ctx, page = R.fresh("A14-kbd")
        page.evaluate(SENT)
        R.tab_to(page, lambda a: "[Copy to clipboard]" in a, desc="copy button")
        R.key(page, "Enter", wait=800)
        clip = page.evaluate(READ)
        log("  KEYBOARD Enter: clipboard =", json.dumps(clip[:90]))
        ctx.close()

        # ---------------- A15 dismiss toast ----------------
        log("\n=== A15 toast-dismiss: dismiss an incident notification toast (bottom right) ===")
        def toasts(page):
            return page.evaluate("() => [...document.querySelectorAll('[data-sonner-toast]')].filter(t => t.getAttribute('data-removed') !== 'true').map(t => t.innerText.trim().replace(/\\s+/g, ' ').slice(0, 45))")
        ctx, page = R.fresh("A15-mouse")
        log("  before:", toasts(page))
        if toasts(page):
            page.locator("[data-sonner-toast][data-front=true]").hover(); page.wait_for_timeout(600)
            page.locator("[data-sonner-toast][data-front=true] button[aria-label='Close toast']").click(); page.wait_for_timeout(1200)
            log("  MOUSE click toast close (x): remaining =", toasts(page))
        ctx.close()
        ctx, page = R.fresh("A15-kbd")
        before = toasts(page)
        log("  before:", before)
        if before:
            ok, seen = R.tab_to(page, lambda a: "Close toast" in a, limit=260, desc="Close toast button")
            if ok:
                R.key(page, "Enter", wait=1200)
                log("  KEYBOARD Enter on Close toast: remaining =", toasts(page))
            ctx.close(); ctx, page = R.fresh("A15-kbd-b")
            log("  before:", toasts(page))
            R.key(page, "Alt+t", wait=600)
            log("    after Alt+T (sonner hotkey advertised in region label 'Notifications alt+T')")
            R.key(page, "Tab", wait=400)
            a = R.ae(page)
            if "Close toast" in a:
                R.key(page, "Enter", wait=1200)
                log("  KEYBOARD Alt+T, Tab, Enter: remaining =", toasts(page))
            else:
                R.key(page, "Shift+Tab", wait=400)
        ctx.close()

        R.b.close()

    log("\n=== SAFETY LOG (aborted requests / navigations) ===")
    counts = {}
    for l in safety.LOG:
        if "body:" in l:
            continue
        k = l.split("] ", 1)[1].split("?")[0]
        counts[k] = counts.get(k, 0) + 1
    for k, v in sorted(counts.items()):
        log(f"  {v:3d} x {k}")
    log("  -- non-telemetry entries in full --")
    for l in safety.LOG:
        if not any(t in l for t in ("cdn-cgi/rum", "sentry.io", "widget-config", "body:")):
            log("  " + l)
    log("audit finished", datetime.datetime.utcnow().isoformat() + "Z")


if __name__ == "__main__":
    main()
