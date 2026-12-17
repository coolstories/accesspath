"""Shared helpers for the reference audit (gutenberg).

Every context aborts POST/PUT/PATCH/DELETE and WebSocket connections. After the first page
load, top-level navigations to another host are aborted and recorded (the whole site is in
scope, path prefix /).
"""
import json
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

SITE_HOST = "www.gutenberg.org"
UA_NOTE = None


class Session:
    def __init__(self, pw, log):
        self.log = log
        self.browser = pw.chromium.launch(headless=True)
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 900})
        self.aborted = []
        self.nav_aborted = []
        self.started = False
        self.context.route("**/*", self._route)
        try:
            self.context.route_web_socket("**/*", self._ws)
        except Exception as e:  # older playwright
            log(f"route_web_socket unavailable: {e}")
        self.page = self.context.new_page()

    def _ws(self, ws):
        self.aborted.append(("WS", ws.url))
        ws.close()

    def _route(self, route):
        req = route.request
        if req.method in ("POST", "PUT", "PATCH", "DELETE"):
            self.aborted.append((req.method, req.url))
            return route.abort()
        if self.started and req.is_navigation_request() and req.frame == self.page.main_frame:
            host = urlparse(req.url).hostname or ""
            if host != SITE_HOST:
                self.nav_aborted.append(req.url)
                return route.abort()
        return route.continue_()

    def goto(self, url):
        r = self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
        try:
            self.page.wait_for_load_state("load", timeout=20000)
        except Exception:
            pass
        self.started = True
        return r

    def close(self):
        self.browser.close()


FOCUS_JS = """() => {
  const e = document.activeElement;
  if (!e) return null;
  const r = e.getBoundingClientRect();
  let name = (e.getAttribute('aria-label') || e.innerText || e.value || e.getAttribute('title') || e.getAttribute('alt') || '').trim().replace(/\\s+/g,' ').slice(0,80);
  return {tag: e.tagName, id: e.id, cls: (e.className && e.className.baseVal === undefined ? e.className : '').toString().slice(0,60),
          name, href: e.getAttribute('href'), role: e.getAttribute('role'), type: e.getAttribute('type'),
          expanded: e.getAttribute('aria-expanded'), visible: !!(r.width || r.height),
          box: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]};
}"""


def focus(page):
    try:
        return page.evaluate(FOCUS_JS)
    except Exception as e:
        return {"error": str(e)[:100]}


def fstr(f):
    if not f:
        return "None"
    if "error" in f:
        return f"<err {f['error']}>"
    s = f"{f['tag']}"
    if f.get("id"):
        s += f"#{f['id']}"
    if f.get("role"):
        s += f"[role={f['role']}]"
    if f.get("type"):
        s += f"[type={f['type']}]"
    s += f" '{f['name']}'"
    if f.get("href"):
        s += f" href={f['href'][:70]}"
    if f.get("expanded") is not None:
        s += f" aria-expanded={f['expanded']}"
    if not f.get("visible"):
        s += " (INVISIBLE)"
    return s


def tab_until(page, pred, log, max_tabs=150, key="Tab", label=""):
    """Press key until pred(focus) is true. Returns count or None."""
    for i in range(1, max_tabs + 1):
        page.keyboard.press(key)
        time.sleep(0.12)
        f = focus(page)
        log(f"  {key} {i}: {fstr(f)}")
        if f and "error" not in f and pred(f):
            return i
    return None


def center(page, locator):
    locator.scroll_into_view_if_needed(timeout=5000)
    b = locator.bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def make_logger(path):
    fh = open(path, "w")

    def log(msg):
        print(msg, flush=True)
        fh.write(str(msg) + "\n")
        fh.flush()

    return log
