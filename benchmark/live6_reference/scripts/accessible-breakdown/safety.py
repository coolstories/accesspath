"""Safety helper for the accessible-breakdown audit (own copy, not shared).

Aborts and logs: any non-GET/HEAD/OPTIONS request, any WebSocket, and any
top-level navigation leaving https://practice.accessible.org/keyboard-breakdown*.
"""
from urllib.parse import urlparse

HOST = "practice.accessible.org"
PREFIX = "/keyboard-breakdown"
LOG = []


def in_scope(url: str) -> bool:
    u = urlparse(url)
    return u.scheme in ("https", "http") and u.netloc == HOST and u.path.startswith(PREFIX)


def _is_top(request):
    """True for a main-frame navigation; popups whose frame does not exist yet count as top-level."""
    try:
        return request.frame.parent_frame is None
    except Exception:
        return True


async def _route(route, request):
    method = request.method.upper()
    if method not in ("GET", "HEAD", "OPTIONS"):
        try:
            body = request.post_data_buffer or b""
        except Exception:
            body = b""
        LOG.append(f"ABORTED {method} {request.url[:150]} body_bytes={len(body)} body_head={body[:60]!r}")
        await route.abort()
        return
    if request.is_navigation_request() and _is_top(request):
        if not in_scope(request.url):
            LOG.append(f"ABORTED out-of-scope top-level navigation {request.url}")
            await route.abort()
            return
    await route.continue_()


async def _ws(ws):
    LOG.append(f"ABORTED WEBSOCKET {ws.url}")
    await ws.close()


async def setup(context):
    await context.route("**/*", _route)
    await context.route_web_socket("**", _ws)
