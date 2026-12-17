"""Safety helper for the ttu-keyboard audit (private to this folder).

Every browser context created through new_context():
- aborts and logs any POST/PUT/PATCH/DELETE request
- blocks WebSockets (init script replaces window.WebSocket) and logs attempts
- aborts and logs any top-level (main-frame) navigation leaving scope
"""
from urllib.parse import urlparse

HOST = "www.ttu.edu"
PREFIX = "/accessibility/digital-accessibility/accessibility-topics/keyboard-accessibility.php"
LOG = []

WS_BLOCK = """
(() => {
  const Orig = window.WebSocket;
  window.__wsAttempts = [];
  window.WebSocket = function(url) { window.__wsAttempts.push(String(url)); throw new Error('WebSocket blocked by audit'); };
})();
"""


def in_scope(url):
    u = urlparse(url)
    return u.scheme in ("http", "https") and u.hostname == HOST and u.path.startswith(PREFIX)


def _route(route, request):
    method = request.method.upper()
    if method in ("POST", "PUT", "PATCH", "DELETE"):
        LOG.append(f"ABORTED {method} {request.url[:110]}")
        return route.abort()
    if request.is_navigation_request() and request.frame.parent_frame is None:
        if not in_scope(request.url):
            LOG.append(f"ABORTED out-of-scope navigation {request.url[:300]}")
            return route.abort()
    return route.continue_()


def new_context(browser, **kw):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860}, **kw)
    ctx.add_init_script(WS_BLOCK)
    ctx.route("**/*", _route)
    ctx.on("websocket", lambda ws: LOG.append(f"WEBSOCKET seen {ws.url}"))
    return ctx
