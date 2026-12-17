"""Safety helper for the friendpurr audit (own copy, not shared).

Aborts and logs any POST/PUT/PATCH/DELETE request, any WebSocket, and any
top-level navigation leaving scope (googlechromelabs.github.io/friendpurr/).
"""
from urllib.parse import urlparse

SCOPE_HOST = "googlechromelabs.github.io"
SCOPE_PREFIX = "/friendpurr/"
BLOCKED_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

LOG = []


def in_scope(url):
    u = urlparse(url)
    if u.scheme in ("about", "data", "blob", "javascript"):
        return True
    return u.netloc == SCOPE_HOST and (u.path == "/friendpurr" or u.path.startswith(SCOPE_PREFIX))


def install(context, tag=""):
    def handler(route, request):
        if request.method.upper() in BLOCKED_METHODS:
            LOG.append(f"[{tag}] ABORTED {request.method} {request.url} post_data={request.post_data!r}")
            return route.abort()
        top = False
        if request.is_navigation_request():
            try:
                top = request.frame.parent_frame is None
            except Exception:
                top = True  # popup/new window: frame not created yet -> treat as top-level
        if top:
            if not in_scope(request.url):
                LOG.append(f"[{tag}] ABORTED out-of-scope top-level navigation -> {request.url}")
                return route.abort()
            LOG.append(f"[{tag}] NAV {request.url}")
        return route.continue_()

    context.route("**/*", handler)

    def ws_handler(ws_route):
        # Never connect to the server; close immediately.
        LOG.append(f"[{tag}] ABORTED WEBSOCKET {ws_route.url}")
        ws_route.close(code=1008, reason="blocked by audit safety")

    context.route_web_socket("**/*", ws_handler)
    return LOG
