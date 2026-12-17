"""Safety helper for the census-gov reference audit (own copy, not shared).

Aborts POST/PUT/PATCH/DELETE, aborts top-level navigations that leave scope,
blocks WebSockets, and logs every aborted attempt.
"""
from urllib.parse import urlparse

SCOPE_HOSTS = {"www.census.gov"}
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}

LOG = []


def log(kind, detail):
    LOG.append((kind, detail))


def in_scope(url):
    try:
        return urlparse(url).hostname in SCOPE_HOSTS
    except Exception:
        return False


def install(context):
    def route(r):
        req = r.request
        if req.method.upper() in UNSAFE:
            log("ABORT_METHOD", f"{req.method} {req.url[:200]}")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None:
            if req.url.startswith(("about:", "data:", "blob:")):
                return r.continue_()
            if not in_scope(req.url):
                log("ABORT_OFFSCOPE_NAV", req.url[:200])
                return r.abort()
        return r.continue_()

    context.route("**/*", route)
    try:
        context.route_web_socket("**/*", lambda ws: (log("ABORT_WEBSOCKET", ws.url[:200]), ws.close()))
    except Exception as e:  # older playwright
        log("WS_ROUTE_UNAVAILABLE", str(e))


def new_context(browser, **kw):
    ctx = browser.new_context(viewport={"width": 1366, "height": 900},
                              locale="en-US", **kw)
    install(ctx)
    return ctx


def dump():
    for k, d in LOG:
        print(f"  [safety] {k}: {d}")
