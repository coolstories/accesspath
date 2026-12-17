"""Safety helper for the codepo8-animal-shelter audit (own copy, not shared).

- aborts and logs any non-GET/HEAD request (POST/PUT/PATCH/DELETE/...)
- intercepts every WebSocket (never connected to a server) and logs it
- aborts and logs any top-level navigation leaving scope (host + path prefix)
- paces main-document loads to one host at least 2 s apart
- records HTTP 429 answers (with Retry-After) on document loads
"""
import time
from urllib.parse import urlparse

SCOPE_HOST = "codepo8.github.io"
SCOPE_PREFIX = "/a11y-demos/"

LOG = []          # safety events
_last_load = {}   # host -> monotonic time of last document load


def log(msg):
    LOG.append(msg)
    print("[safety] " + msg, flush=True)


def in_scope(url):
    u = urlparse(url)
    if u.scheme in ("about", "data", "blob", "javascript"):
        return True
    return u.scheme in ("http", "https") and u.hostname == SCOPE_HOST and (u.path or "/").startswith(SCOPE_PREFIX)


def install(context):
    def route_handler(route, request):
        if request.method not in ("GET", "HEAD"):
            log(f"ABORTED non-GET {request.method} {request.url} post_data={request.post_data!r}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None and not in_scope(request.url):
            log(f"ABORTED out-of-scope top-level navigation to {request.url}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            host = urlparse(request.url).hostname
            wait = 2.0 - (time.monotonic() - _last_load.get(host, 0))
            if wait > 0:
                time.sleep(wait)
            _last_load[host] = time.monotonic()
        return route.continue_()

    context.route("**/*", route_handler)

    def ws_handler(ws):
        log(f"WEBSOCKET intercepted (not connected): {ws.url}")
        # not calling ws.connect_to_server(): nothing reaches the server

    context.route_web_socket("**/*", ws_handler)

    def on_response(resp):
        if resp.status == 429:
            log(f"HTTP 429 from {resp.url} Retry-After={resp.headers.get('retry-after')}")
    context.on("response", on_response)


def pace(host=SCOPE_HOST):
    wait = 2.0 - (time.monotonic() - _last_load.get(host, 0))
    if wait > 0:
        time.sleep(wait)
