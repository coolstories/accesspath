"""Reference audit: W3C WAI BAD demo, inaccessible Tickets page (before/tickets.html).

www.w3.org serves a Cloudflare JS challenge to Playwright-driven browsers for HTML
documents; completing it requires POSTs, which the safety policy forbids. So the main
document is the served HTML fetched with curl (curl is served the real page, HTTP 200):
curl is retried at audit time and, if Cloudflare challenges/rate-limits curl too, the copy
in source/page.html (curl, 2026-12-11T11:13Z; re-fetched byte-identical at 11:18Z) is used.
It is handed to the browser with route.fulfill() for the initial navigation of the page URL
only. ../css/meta.css and ../js/onload.js are served from source/ (curl, HTTP 200, 11:14Z).
Images come from a disk cache (HTTP 200 responses only) or a live fetch; once www.w3.org
answers 429 (it rate-limited this machine after an earlier run of ~70 fresh loads), the
remaining images are 1x1 GIF placeholders. Piwik analytics (piwik.js/piwik.php) is aborted
and logged. Everything else goes
through the safety router (./safety.py), which aborts POST/PUT/PATCH/DELETE, WebSockets and
any top-level navigation after the initial load (recording the attempted URL).

Keyboard runs: only page.keyboard.*. Reading document.activeElement and a passive
focus-event log (add_init_script) is observation only. Mouse runs: page.mouse.* (and
for the native <select> popup, see QUICKMENU notes).
"""
import json, sys, os, subprocess, hashlib
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from safety import Safety

URL = "https://www.w3.org/WAI/demos/bad/before/tickets.html"
BASE = "https://www.w3.org/WAI/demos/bad/before/"

ACTIVE_JS = """() => { const e = document.activeElement; if (!e) return null;
  const links = Array.from(document.querySelectorAll('a[href]'));
  return {tag: e.tagName, href: e.getAttribute('href'), linkIndex: links.indexOf(e),
          text: (e.innerText || (e.querySelector && e.querySelector('img') ? 'img:' + (e.querySelector('img').getAttribute('alt')||e.querySelector('img').getAttribute('src')) : '')).trim().slice(0,50),
          value: e.tagName === 'SELECT' ? e.value : undefined,
          selectedText: e.tagName === 'SELECT' ? e.options[e.selectedIndex].text.trim() : undefined}; }"""

FOCUS_LOG_INIT = """
window.__focusLog = [];
document.addEventListener('focusin', ev => { const t = ev.target;
  window.__focusLog.push({ev:'focusin', tag:t.tagName, href:t.getAttribute && t.getAttribute('href')}); }, true);
document.addEventListener('focus', ev => { const t = ev.target;
  window.__focusLog.push({ev:'focus', tag:t.tagName, href:t.getAttribute && t.getAttribute('href')}); }, true);
document.addEventListener('focusout', ev => { const t = ev.target;
  window.__focusLog.push({ev:'focusout', tag:t.tagName, href:t.getAttribute && t.getAttribute('href')}); }, true);
"""


CACHE_DIR = "/private/tmp/claude-501/s/661368763829/scratchpad/w3cache"


def curl_page():
    html = subprocess.run(["curl", "-sL", "--max-time", "30", URL], capture_output=True).stdout
    saved = open(os.path.join(HERE, "source", "page.html"), "rb").read()
    if b"CityLights" in html:
        with open(os.path.join(HERE, "source", "page_served_at_audit.html"), "wb") as f:
            f.write(html)
        return html, "curl at audit time", html == saved
    return saved, f"source/page.html (audit-time curl got a {len(html)}-byte Cloudflare challenge page)", None


GIF_1X1 = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")
LOCAL = {  # served files saved with curl (HTTP 200) at 2026-12-11T11:14Z, read in full
    "https://www.w3.org/WAI/demos/bad/css/meta.css": ("meta.css", "text/css"),
    "https://www.w3.org/WAI/demos/bad/js/onload.js": ("onload.js", "application/javascript"),
}
STATE = {"rate_limited": False, "placeholders": set()}


def cache_route_factory(safety):
    """No live w3.org traffic beyond what is strictly needed: CSS/JS from source/, images from the
    disk cache (HTTP 200 only) or, once www.w3.org has answered 429, a 1x1 GIF placeholder
    (every <img> that matters for interaction has explicit width/height attributes)."""
    os.makedirs(CACHE_DIR, exist_ok=True)

    def handler(route, request):
        if request.method != "GET" or request.is_navigation_request():
            return route.fallback()
        url = request.url
        if url in LOCAL:
            fn, ct = LOCAL[url]
            return route.fulfill(status=200, headers={"content-type": ct},
                                 body=open(os.path.join(HERE, "source", fn), "rb").read())
        if "/analytics/piwik/" in url:
            safety.log.append({"kind": "aborted-analytics", "method": "GET", "url": url[:100]})
            return route.abort()
        key = hashlib.sha256(url.encode()).hexdigest()
        body_p, meta_p = os.path.join(CACHE_DIR, key), os.path.join(CACHE_DIR, key + ".json")
        if os.path.exists(body_p) and os.path.exists(meta_p):
            meta = json.load(open(meta_p))
            return route.fulfill(status=200, headers={"content-type": meta["ct"]}, body=open(body_p, "rb").read())
        if not STATE["rate_limited"]:
            try:
                resp = route.fetch()
                if resp.status == 200:
                    open(body_p, "wb").write(resp.body())
                    json.dump({"ct": resp.headers.get("content-type", ""), "url": url}, open(meta_p, "w"))
                    return route.fulfill(response=resp)
                if resp.status == 429:
                    STATE["rate_limited"] = True
                    print(f"NOTE: www.w3.org answered 429 for {url}; images now served as placeholders")
            except Exception as e:
                STATE["rate_limited"] = True
                print(f"NOTE: subresource fetch failed ({str(e)[:60]}); images now served as placeholders")
        STATE["placeholders"].add(url)
        return route.fulfill(status=200, headers={"content-type": "image/gif"}, body=GIF_1X1)
    return handler


def out(label, obj):
    print(f"{label}: {json.dumps(obj, default=str)}")


class Runner:
    def __init__(self, browser, html):
        self.browser, self.html = browser, html

    def fresh(self):
        s = Safety(URL)
        ctx = self.browser.new_context(viewport={"width": 1280, "height": 800})
        s.install(ctx)
        html = self.html

        def serve_doc(route, request):
            if request.is_navigation_request() and request.url == URL and not s.initial_done:
                return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            return route.fallback()
        ctx.route("https://www.w3.org/**", cache_route_factory(s))  # later routes run first; non-GET/navigation fall back to Safety
        ctx.route(URL, serve_doc)  # registered after Safety -> evaluated first; falls back to Safety
        ctx.add_init_script(FOCUS_LOG_INIT)
        page = ctx.new_page()
        popups = []
        page.on("popup", lambda p: popups.append(p.url))
        page.goto(URL, wait_until="load")
        page.wait_for_timeout(300)
        s.mark_loaded()
        self.last_load_log = s.take()  # load-time log; printed in inventory, and any non-empty one is printed
        if self.last_load_log and getattr(self, "_printed_load", False):
            out("load-time safety log (this fresh page)", self.last_load_log)
        return ctx, page, s, popups

    def tab_to(self, page, pred_js, max_tabs=90, key="Tab"):
        """Press Tab (keys only) until pred(activeElement) is true. Returns #presses or None."""
        for i in range(1, max_tabs + 1):
            page.keyboard.press(key)
            if page.evaluate(f"() => {{ const e = document.activeElement; return ({pred_js})(e); }}"):
                return i
        return None


def mouse_click_box(page, box):
    # bring into view with the mouse wheel (as a mouse user scrolls)
    for _ in range(40):
        vh = page.viewport_size["height"]
        if box["y"] >= 0 and box["y"] + box["height"] <= vh:
            break
        page.mouse.move(640, 400)
        page.mouse.wheel(0, box["y"] - vh / 2)
        page.wait_for_timeout(150)
        return None  # caller re-reads the box
    page.mouse.click(box["x"] + min(box["width"] / 2, 20), box["y"] + box["height"] / 2)
    return True


def mouse_click_locator(page, loc):
    for _ in range(10):
        box = loc.bounding_box()
        if box is None or box["width"] == 0:
            return "no-box"
        if mouse_click_box(page, box):
            return "clicked"
    return "could-not-scroll-into-view"


def main():
    print("audit run at", datetime.now(timezone.utc).isoformat())
    html, origin, same = curl_page()
    out("main document origin / bytes / sha256 / audit-time curl identical to source/page.html",
        [origin, len(html), hashlib.sha256(html).hexdigest()[:16], same])
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        print("browser", browser.version)
        R = Runner(browser, html)

        # ---------------- Inventory ----------------
        s0 = Safety(URL)
        ctx, page, s, _ = R.fresh()
        out("load-time safety log (first fresh page)", R.last_load_log)
        R._printed_load = True
        out("title", page.title())
        out("forms / inputs / buttons / selects", page.evaluate(
            "[document.forms.length, document.querySelectorAll('input,textarea').length, document.querySelectorAll('button').length, document.querySelectorAll('select').length]"))
        links = page.evaluate("""() => Array.from(document.querySelectorAll('a[href]')).map((e,i) => {
            const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
            return {i, href: e.getAttribute('href'), text: (e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,50),
                    img: e.querySelector('img') ? (e.querySelector('img').getAttribute('alt')||e.querySelector('img').getAttribute('src')) : null,
                    onfocus: e.getAttribute('onfocus'), tabIndex: e.tabIndex,
                    rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
                    inHeader: !!e.closest('#meta-header'), inFooter: !!e.closest('#meta-footer')}; })""")
        out("links", links)
        out("other handlers", page.evaluate("""() => Array.from(document.querySelectorAll('[onmouseover],[onmouseout],[onclick],[onchange],[onfocus],[onkeydown],[onkeypress],[tabindex]')).map(e => ({tag:e.tagName, id:e.id,
             attrs: Array.from(e.attributes).filter(a => /^on|tabindex/i.test(a.name)).map(a => a.name + '=' + a.value)}))"""))
        out("select options", page.evaluate("() => Array.from(document.querySelector('select').options).map(o => [o.text.trim(), o.getAttribute('value')])"))
        ctx.close()

        # Full keyboard tab order (one cycle)
        ctx, page, s, _ = R.fresh()
        order = []
        for i in range(1, 70):
            page.keyboard.press("Tab")
            a = page.evaluate(ACTIVE_JS)
            order.append((i, a["tag"], a["linkIndex"], a["href"], a["text"]))
        fl = page.evaluate("window.__focusLog")
        out("KB tab order (press#, activeTag, linkIndex, href, text)", order)
        out("KB focus/focusin/focusout events on javascript: links during the Tab cycle",
            [x for x in fl if x["href"] and x["href"].startswith("javascript:")])
        out("safety during tab cycle", s.take())
        ctx.close()

        # Skip link (keyboard-only feature; noted, not a mouse task)
        ctx, page, s, _ = R.fresh()
        page.keyboard.press("Tab")
        a = page.evaluate(ACTIVE_JS)
        r = page.evaluate("() => { const r = document.activeElement.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }")
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        out("KB skip link: first Tab active / rect / hash after Enter", [a, r, page.evaluate("location.hash")])
        page.keyboard.press("Tab")
        out("KB skip link: next Tab after skip lands on", page.evaluate(ACTIVE_JS))
        out("safety", s.take())
        ctx.close()

        # ---------------- QUICKMENU select ----------------
        SEL_PRED = "e => e && e.tagName === 'SELECT'"
        # Mouse
        ctx, page, s, _ = R.fresh()
        sel = page.locator("select")
        box = sel.bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(300)
        out("MOUSE click select -> active, safety", [page.evaluate(ACTIVE_JS), s.take()])
        # The native popup list is not part of the DOM and cannot be clicked by page.mouse in
        # headless Chromium; select_option() emulates the user picking an option (fires input+change).
        sel.select_option(label="Education")
        page.wait_for_timeout(800)
        out("MOUSE(emulated pick 'Education') -> safety log", s.take())
        ctx.close()

        def kb_select(seq_label, keys):
            ctx, page, s, _ = R.fresh()
            n = R.tab_to(page, SEL_PRED)
            steps = []
            for k in keys:
                if k.startswith("type:"):
                    page.keyboard.type(k[5:])
                else:
                    page.keyboard.press(k)
                page.wait_for_timeout(400)
                a = page.evaluate(ACTIVE_JS) if not page.url.startswith("chrome-error") else {"tag": "(page navigated away/aborted)"}
                steps.append({"key": k, "active": a.get("tag"), "selected": a.get("selectedText"),
                              "nav": [x["url"] for x in s.take() if x["kind"] == "aborted-navigation"]})
            out(f"KB QUICKMENU [{seq_label}] tabs-to-select={n}", steps)
            ctx.close()

        kb_select("ArrowDown on closed select", ["ArrowDown"])
        kb_select("ArrowDown x3 on closed select", ["ArrowDown", "ArrowDown", "ArrowDown"])
        kb_select("Alt+ArrowDown open, ArrowDown x2, Enter", ["Alt+ArrowDown", "ArrowDown", "ArrowDown", "Enter"])
        kb_select("Space open, ArrowDown x2, Enter", ["Space", "ArrowDown", "ArrowDown", "Enter"])
        kb_select("Enter open, ArrowDown, Enter", ["Enter", "ArrowDown", "Enter"])
        kb_select("type-ahead 'E'", ["type:E"])
        kb_select("type-ahead 'W'", ["type:W"])
        kb_select("type-ahead 'Tr' (Transportation)", ["type:Tr"])
        print("NOTE: host is macOS; Chromium's <select> popup here is the platform-native menu, which headless "
              "Chromium on macOS does not drive from synthetic keys (Space/Alt+Down/Enter/arrows leave the value unchanged "
              "even on a bare test page). Type-ahead characters act on the closed select and do fire change.")
        kb_select("End on closed select", ["End"])
        kb_select("Space open, Escape", ["Space", "Escape"])

        # ---------------- Left image navigation (javascript: links with onFocus=blur()) -------------
        left = [l for l in links if l["href"].startswith("javascript:")]
        for l in left:
            idx = l["i"]
            dest = l["href"].split("'")[1]
            # Mouse: hover rollover then click
            ctx, page, s, _ = R.fresh()
            loc = page.locator("a[href]").nth(idx)
            cell = loc.locator("xpath=ancestor::td[1]")
            before = page.evaluate("([i]) => { const a = document.querySelectorAll('a[href]')[i]; return [a.querySelector('img').getAttribute('src'), a.closest('td').style.backgroundColor]; }", [idx])
            b = loc.bounding_box()
            page.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
            page.wait_for_timeout(200)
            after = page.evaluate("([i]) => { const a = document.querySelectorAll('a[href]')[i]; return [a.querySelector('img').getAttribute('src'), a.closest('td').style.backgroundColor]; }", [idx])
            page.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
            page.wait_for_timeout(800)
            out(f"MOUSE left-nav[{dest}] hover before/after (img src, td bg)", [before, after])
            out(f"MOUSE left-nav[{dest}] click -> safety log", s.take())
            ctx.close()

            # Keyboard: Tab until the focus log shows this link received focus, then try Enter/Space
            ctx, page, s, _ = R.fresh()
            reached, act, n = False, None, 0
            for n in range(1, 70):
                page.keyboard.press("Tab")
                fl = page.evaluate("window.__focusLog")
                if any(x["ev"] in ("focus", "focusin") and x["href"] == l["href"] for x in fl):
                    reached = True
                    act = page.evaluate(ACTIVE_JS)
                    break
            res = {"tabs": n, "link_received_focus_event": reached, "activeElement_right_after": act,
                   "focus_events_tail": page.evaluate("window.__focusLog.slice(-4)")}
            page.keyboard.press("Enter")
            page.wait_for_timeout(600)
            res["Enter_nav"] = s.take()
            page.keyboard.press("Space")
            page.wait_for_timeout(600)
            res["Space_nav"] = s.take()
            page.keyboard.press("Tab")
            res["next_Tab_active"] = page.evaluate(ACTIVE_JS)
            out(f"KB left-nav[{dest}] same control", res)
            ctx.close()
            # Keyboard Shift+Tab approach from the end
            ctx, page, s, _ = R.fresh()
            got = None
            for n in range(1, 70):
                page.keyboard.press("Shift+Tab")
                if any(x["ev"] in ("focus", "focusin") and x["href"] == l["href"] for x in page.evaluate("window.__focusLog")):
                    got = n
                    break
            a2 = page.evaluate(ACTIVE_JS)
            page.keyboard.press("Enter")
            page.wait_for_timeout(600)
            out(f"KB left-nav[{dest}] via Shift+Tab: presses / active after / Enter nav", [got, a2, s.take()])
            ctx.close()

        # ---------------- Every other link: mouse click vs keyboard Tab+Enter ----------------
        for l in links:
            if l["href"].startswith("javascript:") or l["href"].startswith("mailto:"):
                continue
            idx = l["i"]
            ctx, page, s, _ = R.fresh()
            loc = page.locator("a[href]").nth(idx)
            m = mouse_click_locator(page, loc)
            page.wait_for_timeout(700)
            mnav = [x["url"] for x in s.take() if x["kind"] == "aborted-navigation"]
            mhash = None if page.url.startswith("chrome-error") else page.evaluate("location.hash")
            ctx.close()
            ctx, page, s, _ = R.fresh()
            n = R.tab_to(page, f"e => Array.from(document.querySelectorAll('a[href]')).indexOf(e) === {idx}")
            page.keyboard.press("Enter")
            page.wait_for_timeout(700)
            knav = [x["url"] for x in s.take() if x["kind"] == "aborted-navigation"]
            khash = None if page.url.startswith("chrome-error") else page.evaluate("location.hash")
            ctx.close()
            out(f"LINK[{idx}] {l['href']} '{l['text'] or l['img']}'",
                {"mouse": m, "mouse_nav": mnav, "mouse_hash": mhash, "kb_tabs": n, "kb_nav": knav, "kb_hash": khash})

        # mailto links: keyboard focusability only (never activated: no emails)
        ctx, page, s, _ = R.fresh()
        for l in links:
            if l["href"].startswith("mailto:"):
                n = R.tab_to(page, f"e => Array.from(document.querySelectorAll('a[href]')).indexOf(e) === {l['i']}")
                out(f"MAILTO[{l['i']}] {l['href']} reachable by Tab (presses from previous stop, not activated)", n)
        ctx.close()
        out("image URLs served as 1x1 placeholders (www.w3.org rate-limited)", sorted(STATE["placeholders"]))
        browser.close()


if __name__ == "__main__":
    main()
