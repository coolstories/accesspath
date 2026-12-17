"""Safety helper for the theguardian-com audit (private to this folder).

Aborts and logs: any POST/PUT/PATCH/DELETE request, any WebSocket,
and any top-level navigation leaving scope (host www.theguardian.com, prefix /).
"""
from urllib.parse import urlparse

SCOPE_HOST = "www.theguardian.com"
SCOPE_PREFIX = "/"
LOG = []
BLOCKED_NAVS = []  # full URLs of aborted out-of-scope top-level navigations
QUIET = {"on": False}


def log(msg):
    LOG.append(msg)
    if not QUIET["on"]:
        print("[safety]", msg, flush=True)


def in_scope(url):
    p = urlparse(url)
    if p.scheme in ("about", "data", "blob"):
        return True
    return p.hostname == SCOPE_HOST and p.path.startswith(SCOPE_PREFIX)


def install(context):
    def handle(route, request):
        m = request.method.upper()
        if m in ("POST", "PUT", "PATCH", "DELETE"):
            log(f"ABORT {m} {request.url[:160]}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            if not in_scope(request.url):
                BLOCKED_NAVS.append(request.url)
                log(f"ABORT out-of-scope navigation {request.url[:160]}")
                return route.abort()
        return route.continue_()

    context.route("**/*", handle)

    def ws_route(ws):
        log(f"ABORT websocket {ws.url[:160]}")
        ws.close()

    try:
        context.route_web_socket("**/*", ws_route)
    except Exception as e:  # older playwright
        log(f"route_web_socket unavailable: {e}")


def new_context(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860}, locale="en-GB")
    install(ctx)
    return ctx
