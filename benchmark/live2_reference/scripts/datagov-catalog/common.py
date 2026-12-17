"""Shared harness for the datagov-catalog reference audit.

Every context aborts POST/PUT/PATCH/DELETE and WebSocket connections. After the first page load, top-level
navigations that leave the allowed path prefix are aborted and recorded. Keyboard runs use only page.keyboard.
"""
import json
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

HOST = "catalog.data.gov"
PREFIX = "/dataset"
UA = None  # Playwright default headless Chromium UA

ACTIVE_JS = """() => {
  const e = document.activeElement;
  if (!e) return 'null';
  const t = e.tagName.toLowerCase();
  const id = e.id ? '#' + e.id : '';
  const role = e.getAttribute('role') ? '[role=' + e.getAttribute('role') + ']' : '';
  const name = (e.getAttribute('aria-label') || e.innerText || e.value || e.getAttribute('title') || e.getAttribute('placeholder') || '').trim().replace(/\\s+/g, ' ').slice(0, 70);
  const href = e.getAttribute('href') ? ' href=' + e.getAttribute('href').slice(0, 90) : '';
  return t + id + role + ' "' + name + '"' + href;
}"""


class Run:
    def __init__(self, pw, label, host=HOST, prefix=PREFIX):
        self.label = label
        self.host = host
        self.prefix = prefix
        self.browser = pw.chromium.launch(headless=True)
        self.ctx = self.browser.new_context(viewport={"width": 1280, "height": 900}, locale="en-US")
        self.blocked_writes = []
        self.blocked_navs = []
        self.armed = False
        self.ctx.route("**/*", self._route)
        self.ws_blocked = []
        self.ctx.route_web_socket("**/*", self._ws)
        self.page = self.ctx.new_page()
        self.log = []

    def _ws(self, ws):
        self.ws_blocked.append(ws.url)
        ws.close()

    def _route(self, route):
        req = route.request
        if req.method in ("POST", "PUT", "PATCH", "DELETE"):
            self.blocked_writes.append(f"{req.method} {req.url[:150]}")
            return route.abort()
        if self.armed and req.is_navigation_request() and req.frame == self.page.main_frame:
            if not self._in_scope(req.url):
                self.blocked_navs.append(req.url)
                return route.abort()
            # In-scope navigation: follow redirects by hand so an in-scope URL that redirects off-site is caught too.
            try:
                resp = route.fetch(max_redirects=0)
            except Exception as ex:
                self.p("fetch error", ex)
                return route.abort()
            if 300 <= resp.status < 400:
                loc = resp.headers.get("location", "")
                from urllib.parse import urljoin
                target = urljoin(req.url, loc)
                if not self._in_scope(target):
                    self.blocked_navs.append(f"{req.url} -> redirect {resp.status} -> {target}")
                    return route.abort()
            return route.fulfill(response=resp)
        return route.continue_()

    def _in_scope(self, url):
        u = urlparse(url)
        return u.hostname == self.host and u.path.startswith(self.prefix)

    def goto(self, url, wait="domcontentloaded"):
        self.page.goto(url, wait_until=wait, timeout=60000)
        self.page.wait_for_timeout(2500)
        self.armed = True

    def active(self):
        try:
            return self.page.evaluate(ACTIVE_JS)
        except Exception as ex:
            return f"<eval error {ex}>"

    def key(self, k, wait=250):
        self.page.keyboard.press(k)
        self.page.wait_for_timeout(wait)
        a = self.active()
        self.log.append((k, a))
        return a

    def tab_until(self, pred, max_tabs=200, key="Tab", wait=120):
        """Press Tab until pred(active_string) is true. Returns count or None."""
        for i in range(1, max_tabs + 1):
            a = self.key(key, wait)
            if pred(a):
                return i
        return None

    def click_center(self, locator):
        locator.scroll_into_view_if_needed()
        box = locator.bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.page.mouse.move(x, y)
        self.page.wait_for_timeout(150)
        self.page.mouse.click(x, y)
        return (round(x), round(y))

    def p(self, *a):
        print(f"[{self.label}]", *a, flush=True)

    def close(self):
        self.p("blocked writes:", self.blocked_writes[:10], "count", len(self.blocked_writes))
        self.p("blocked navs:", self.blocked_navs)
        self.browser.close()


SUMMARY_JS = """() => { const m = document.querySelector('main') || document.body;
  const t = m.innerText; const line = t.split('\\n').find(l => /datasets? (available|found|matching)|Found .* datasets|No datasets/i.test(l)) || '';
  const first = document.querySelector('h3 a[href^="/dataset/"], .dataset-heading a, main a[href^="/dataset/"]');
  const lines = t.split('\\n');
  const org = (lines.find(l => /^Organization:/.test(l.trim())) || '').trim();
  const upd = (lines.find(l => /^Dataset Last Updated:/.test(l.trim())) || '').trim();
  return {summary: line.trim().slice(0, 160), first: first ? first.innerText.trim().slice(0, 80) : '', firstOrg: org.slice(0, 80), firstUpdated: upd.slice(0, 60)}; }"""


def verify_url(pw, url):
    """Load a captured (aborted) out-of-prefix URL as a fresh first page load, only to record what it shows."""
    r = Run(pw, "verify")
    resp = r.page.goto(url, wait_until="domcontentloaded", timeout=60000)
    r.page.wait_for_timeout(3000)
    out = r.page.evaluate(SUMMARY_JS)
    r.p("verify", url, "status", resp.status, out)
    r.browser.close()
    return out
