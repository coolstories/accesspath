"""Shared safety helpers for the live3 reference audit.

Every context aborts POST/PUT/PATCH/DELETE, WebSocket connections and any
top-level navigation that leaves the page under audit. All aborted
attempts are logged to the given list.
"""
from urllib.parse import urlparse

BLOCK_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def make_context(browser, scope_url, log):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    scope = urlparse(scope_url)

    def route(r):
        req = r.request
        if req.method in BLOCK_METHODS:
            log.append(f"ABORTED {req.method} {req.url} (attempted and aborted)")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None:
            u = urlparse(req.url)
            if (u.netloc, u.path) != (scope.netloc, scope.path):
                log.append(f"ABORTED top-level navigation to {req.url} (out of scope)")
                return r.abort()
        return r.continue_()

    ctx.route("**/*", route)
    try:
        ctx.route_web_socket("**/*", lambda ws: (log.append(f"ABORTED WebSocket {ws.url} (attempted and aborted)"), ws.close()))
    except Exception as e:  # older playwright
        log.append(f"note: route_web_socket unavailable: {e}")
    return ctx


ACTIVE_JS = """() => {
  const a = document.activeElement;
  if (!a) return 'null';
  let s = a.tagName.toLowerCase();
  if (a.id) s += '#' + a.id;
  const role = a.getAttribute('role'); if (role) s += '[role=' + role + ']';
  const ti = a.getAttribute('tabindex'); if (ti !== null) s += '[tabindex=' + ti + ']';
  const t = (a.getAttribute('aria-label') || a.innerText || a.value || '').trim().replace(/\\s+/g,' ').slice(0,50);
  if (t) s += ' "' + t + '"';
  return s;
}"""


def active(page):
    return page.evaluate(ACTIVE_JS)
