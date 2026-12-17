"""Safety helper for the acquia-keyboard audit (own copy, not shared).

Aborts and logs: POST/PUT/PATCH/DELETE, WebSockets, and top-level
navigations leaving the scope (host + path prefix).
"""
from urllib.parse import urlparse

HOST = "docs.acquia.com"
PREFIX = "/web-governance/can-all-functionality-be-operated-keyboard"

LOG = []


def in_scope(url):
    u = urlparse(url)
    if u.scheme in ("about", "data", "blob", "javascript"):
        return True
    return u.hostname == HOST and u.path.startswith(PREFIX)


def install(context, tag=""):
    def route_handler(route, request):
        m = request.method.upper()
        if m in ("POST", "PUT", "PATCH", "DELETE"):
            LOG.append(f"[{tag}] ABORTED {m} {request.url}")
            post = request.post_data
            if post:
                LOG.append(f"[{tag}]   body: {post[:500]}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            if not in_scope(request.url):
                LOG.append(f"[{tag}] ABORTED out-of-scope navigation {request.url}")
                return route.abort()
        return route.continue_()

    context.route("**/*", route_handler)

    def ws_handler(ws_route):
        LOG.append(f"[{tag}] ABORTED websocket {ws_route.url}")
        ws_route.close()

    try:
        context.route_web_socket("**/*", ws_handler)
    except Exception as e:  # older playwright
        LOG.append(f"[{tag}] websocket routing unavailable: {e}")
