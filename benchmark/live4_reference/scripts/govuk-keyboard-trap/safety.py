"""Safety + utility helper for this site's reference audit (private copy; not shared).

Every browser context created through new_session():
  * aborts and logs POST/PUT/PATCH/DELETE requests
  * aborts and logs WebSocket connections (route_web_socket with no server connection)
  * aborts and logs any top-level (main-frame) navigation request, in the page or in any
    popup it opens, whose URL (fragment stripped) differs from the audited page URL
"""
import datetime
from urllib.parse import urldefrag

VIEWPORT = {"width": 1280, "height": 800}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


class SafetyLog:
    def __init__(self):
        self.events = []

    def add(self, kind, detail):
        self.events.append((now(), kind, detail))
        print(f"    [safety] {kind}: {detail}")


def _is_top_level(req):
    # A popup's first navigation is issued before its frame exists: treat it as top-level.
    try:
        return req.frame.parent_frame is None
    except Exception:
        return True


def new_session(browser, page_url, log):
    allowed = urldefrag(page_url)[0]
    ctx = browser.new_context(viewport=VIEWPORT)

    def route(r):
        req = r.request
        if req.method in ("POST", "PUT", "PATCH", "DELETE"):
            log.add("ABORTED-METHOD", f"{req.method} {req.url}")
            return r.abort()
        if req.is_navigation_request() and _is_top_level(req):
            if urldefrag(req.url)[0] != allowed:
                log.add("ABORTED-NAVIGATION", req.url)
                return r.abort()
        return r.continue_()

    ctx.route("**/*", route)

    def ws(w):
        log.add("ABORTED-WEBSOCKET", w.url)
        w.close()

    ctx.route_web_socket("**", ws)
    page = ctx.new_page()
    ctx.on("page", lambda p: log.add("POPUP-OPENED", "new page/window created by the site"))
    page.goto(page_url, wait_until="load")
    page.wait_for_timeout(300)
    return ctx, page


ACTIVE_JS = """() => {
  const e = document.activeElement;
  if (!e) return 'null';
  let s = e.tagName.toLowerCase();
  if (e.id) s += '#' + e.id;
  if (e.className && typeof e.className === 'string') s += '.' + e.className.trim().split(/\\s+/).join('.');
  const h = e.getAttribute && e.getAttribute('href');
  if (h !== null && h !== undefined) s += `[href="${h}"]`;
  const t = (e === document.body) ? '' : (e.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 40);
  if (t) s += ` "${t}"`;
  return s;
}"""


def active(page):
    return page.evaluate(ACTIVE_JS)


def press(page, key, trail, wait=150):
    page.keyboard.press(key)
    page.wait_for_timeout(wait)
    a = active(page)
    trail.append(f"{key} -> {a}")
    print(f"    key {key:10s} -> focus: {a}")
    return a
