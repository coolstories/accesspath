"""Safety helper for the fakewinebarrel audit (own copy, not shared).

Aborts and logs: POST/PUT/PATCH/DELETE, WebSocket, top-level navigation out of scope.
Paces page loads to the host at >= 2 s apart.
"""
import time
from urllib.parse import urlparse

SCOPE_HOST = "fakewinebarrel.com"
SCOPE_PREFIX = "/"
VIEWPORT = {"width": 1280, "height": 860}

LOG = []
_last_load = [0.0]


def log(msg):
    LOG.append(msg)
    print("[safety] " + msg, flush=True)


def in_scope(url):
    u = urlparse(url)
    if u.scheme in ("about", "data", "blob", "javascript"):
        return True
    return u.hostname == SCOPE_HOST and (u.path or "/").startswith(SCOPE_PREFIX)


def pace():
    dt = time.time() - _last_load[0]
    if dt < 2.2:
        time.sleep(2.2 - dt)
    _last_load[0] = time.time()


def install(context):
    def route_handler(route, request):
        m = request.method.upper()
        if m in ("POST", "PUT", "PATCH", "DELETE"):
            log(f"ABORTED {m} {request.url} postData={request.post_data!r}")
            route.abort()
            return
        if request.is_navigation_request() and request.frame.parent_frame is None:
            if not in_scope(request.url):
                log(f"ABORTED out-of-scope navigation {request.url}")
                route.abort()
                return
            if "?" in request.url:
                # GET form submission (e.g. the newsletter form, action="#"): never submit; record it.
                log(f"ABORTED form-submission navigation {request.method} {request.url}")
                route.abort()
                return
        route.continue_()

    context.route("**/*", route_handler)

    def ws_handler(ws):
        log(f"ABORTED WebSocket {ws.url}")
        ws.close()

    context.route_web_socket("**/*", ws_handler)

    def on_page(page):
        page.on("response", lambda r: r.status == 429 and log(f"HTTP 429 {r.url} retry-after={r.headers.get('retry-after')}"))

    context.on("page", on_page)
    for p in context.pages:
        on_page(p)


def goto(page, url):
    pace()
    return page.goto(url, wait_until="load", timeout=45000)
