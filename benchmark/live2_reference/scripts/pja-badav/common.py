"""Shared helpers for the reference audit scripts (Playwright, Chromium, headless, 1280x900).

Every context aborts POST/PUT/PATCH/DELETE and WebSocket connections. After the first load, any top-level
navigation that leaves the page's path is aborted and recorded.
"""
import json
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ACTIVE_JS = """() => {
  const e = document.activeElement;
  if (!e) return 'null';
  let s = e.tagName;
  if (e.id) s += '#' + e.id;
  if (e.getAttribute('role')) s += '[role=' + e.getAttribute('role') + ']';
  if (e.getAttribute('tabindex') !== null) s += '[tabindex=' + e.getAttribute('tabindex') + ']';
  const t = (e.getAttribute('aria-label') || e.innerText || e.value || e.getAttribute('name') || '').trim().replace(/\\s+/g, ' ').slice(0, 50);
  if (t && e.tagName !== 'BODY') s += ' "' + t + '"';
  return s;
}"""


class Session:
    def __init__(self, url, path_prefix, launch_args=None):
        self.launch_args = launch_args or []
        self.url = url
        self.path_prefix = path_prefix
        self.aborted = []
        self.navs = []
        self.loaded = False

    def __enter__(self):
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=True, args=self.launch_args)
        self.ctx = self.browser.new_context(viewport={"width": 1280, "height": 900})
        self.ctx.route("**/*", self._route)
        try:
            self.ctx.route_web_socket("**/*", lambda ws: self.aborted.append(("websocket", ws.url)) or ws.close())
        except Exception:
            pass
        self.page = self.ctx.new_page()
        self.page.on("dialog", lambda d: (self.aborted.append(("dialog", d.type + ": " + d.message)), d.dismiss()))
        self.page.goto(self.url, wait_until="load")
        self.page.wait_for_timeout(1000)
        self.loaded = True
        return self

    def _route(self, route):
        req = route.request
        if req.method in ("POST", "PUT", "PATCH", "DELETE"):
            self.aborted.append((req.method, req.url))
            return route.abort()
        if self.loaded and req.is_navigation_request() and req.frame == self.page.main_frame:
            p = urlparse(req.url)
            if not p.path.startswith(self.path_prefix):
                self.navs.append(req.url)
                return route.abort()
        return route.continue_()

    def __exit__(self, *a):
        self.browser.close()
        self.pw.stop()

    def active(self):
        return self.page.evaluate(ACTIVE_JS)

    def key(self, k, log, wait=150):
        self.page.keyboard.press(k)
        self.page.wait_for_timeout(wait)
        a = self.active()
        log.append(f"{k} -> {a}")
        return a

    def click_center(self, selector, wait=300):
        loc = self.page.locator(selector).first
        loc.scroll_into_view_if_needed()  # stands in for the mouse user scrolling the element into view
        box = loc.bounding_box()
        if box is None:
            raise RuntimeError("no box for " + selector)
        self.page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.wait_for_timeout(wait)


def dump(obj):
    print(json.dumps(obj, indent=1, default=str))
