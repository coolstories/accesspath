"""Safety helper for the deque-broken-workshop audit (own copy, not shared).

Aborts and logs: any POST/PUT/PATCH/DELETE request, any WebSocket, any top-level
navigation leaving scope (host broken-workshop.dequelabs.com, prefix /). Also paces page loads.
"""
import time
from urllib.parse import urlparse

SCOPE_HOST = "broken-workshop.dequelabs.com"
SCOPE_PREFIX = "/"
LOG = []
_last_load = [0.0]


def log(msg):
    LOG.append(msg)
    print("[safety]", msg, flush=True)


def in_scope(url):
    u = urlparse(url)
    return u.hostname == SCOPE_HOST and (u.path or "/").startswith(SCOPE_PREFIX)


def pace():
    dt = time.time() - _last_load[0]
    if dt < 2.5:
        time.sleep(2.5 - dt)
    _last_load[0] = time.time()


def install(context):
    def route_handler(route, request):
        m = request.method.upper()
        if m in ("POST", "PUT", "PATCH", "DELETE"):
            log(f"ABORTED {m} {request.url} post_data={request.post_data!r}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            if not in_scope(request.url):
                log(f"ABORTED out-of-scope top-level navigation -> {request.url}")
                return route.abort()
        return route.continue_()

    context.route("**/*", route_handler)

    def on_ws(ws):
        log(f"WEBSOCKET opened (will be closed) {ws.url}")

    def on_page(page):
        page.on("websocket", on_ws)

    context.on("page", on_page)
    # Block WebSockets at the JS level too.
    context.add_init_script(
        """
        (() => {
          const Orig = window.WebSocket;
          window.WebSocket = function(url) {
            console.log('SAFETY_WS_BLOCKED ' + url);
            throw new Error('WebSocket blocked by audit safety');
          };
        })();
        """
    )


def goto(page, url):
    pace()
    resp = page.goto(url, wait_until="domcontentloaded")
    status = resp.status if resp else None
    if status == 429:
        ra = resp.headers.get("retry-after")
        log(f"HTTP 429 on {url} retry-after={ra}")
    return resp
