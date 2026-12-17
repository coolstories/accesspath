"""Shared harness: Chromium headless 1280x900, aborts POST/PUT/PATCH/DELETE and WebSockets,
aborts + records top-level navigations leaving the allowed path after the first load."""
import json
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

START = "https://wet-boew.github.io/v4.0-ci/demos/tabs/tabs-en.html"
PREFIX = "/v4.0-ci/demos/tabs/"
LOG = {"aborted_requests": [], "aborted_navigations": [], "ws_blocked": []}


def open_page(p, start=START, prefix=PREFIX):
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    state = {"loaded": False}

    def route(r):
        req = r.request
        if req.method in ("POST", "PUT", "PATCH", "DELETE"):
            LOG["aborted_requests"].append({"method": req.method, "url": req.url,
                                             "post": (req.post_data or "")[:300]})
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None and state["loaded"]:
            u = urlparse(req.url)
            # in-scope navigation stays allowed; everything else is aborted and recorded
            if not (u.netloc == urlparse(start).netloc and u.path.startswith(prefix)):
                LOG["aborted_navigations"].append(req.url)
                return r.abort()
        return r.continue_()

    ctx.route("**/*", route)
    try:
        ctx.route_web_socket("**/*", lambda ws: (LOG["ws_blocked"].append(ws.url), ws.close()))
    except Exception:
        pass
    page = ctx.new_page()
    page.on("dialog", lambda d: (LOG.setdefault("dialogs", []).append(d.message), d.dismiss()))
    page.goto(start, wait_until="load")
    page.wait_for_timeout(800)
    state["loaded"] = True
    return browser, ctx, page


ACTIVE_JS = """() => { const e = document.activeElement; if (!e) return null;
  const r = e.getBoundingClientRect();
  return {tag: e.tagName, id: e.id, name: e.getAttribute('name'), type: e.getAttribute('type'), role: e.getAttribute('role'),
          text: (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().slice(0, 60),
          cls: (e.className && e.className.baseVal === undefined ? e.className : '').slice(0, 60),
          href: e.getAttribute('href'), x: Math.round(r.x), y: Math.round(r.y)}; }"""


def active(page):
    try:
        return page.evaluate(ACTIVE_JS)
    except Exception as e:  # page navigated (e.g. to the error page after an aborted navigation)
        page.wait_for_timeout(500)
        try:
            return page.evaluate(ACTIVE_JS)
        except Exception:
            return None


def fmt(a):
    if not a:
        return "None"
    return f"{a['tag']}#{a['id']} name={a['name']} type={a['type']} role={a['role']} text={a['text']!r} href={a['href']}"


def press(page, key, log=None):
    page.keyboard.press(key)
    page.wait_for_timeout(120)
    a = active(page)
    if log is not None:
        log.append(f"{key} -> {fmt(a)}")
    return a


def tab_until(page, pred, max_tabs=120, key="Tab", log=None):
    for i in range(1, max_tabs + 1):
        a = press(page, key, log)
        if a and pred(a):
            return i, a
    return None, None


def click_center(page, locator):
    locator.scroll_into_view_if_needed()
    b = locator.bounding_box()
    page.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    page.mouse.click(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
    page.wait_for_timeout(250)


def dump(o):
    print(json.dumps(o, indent=1, default=str))
