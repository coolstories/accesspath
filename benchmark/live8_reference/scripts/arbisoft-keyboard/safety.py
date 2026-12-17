"""Safety helper for the arbisoft-keyboard audit (private to this folder).

Every browser context gets a route handler that:
- aborts and logs any POST/PUT/PATCH/DELETE request,
- aborts and logs top-level navigations that leave scope,
- logs and closes any WebSocket.
Also provides pacing: page loads to one host are spaced >= 2.5 s apart.
"""
import time
from urllib.parse import urlparse

HOST = "dev-accessibility.arbisoft.com"
PREFIX = "/developers-guidelines/operable/keyboard-accessible/"
LOG = []
_last_load = {}


def log(msg):
    line = f"[safety] {msg}"
    LOG.append(line)
    print(line, flush=True)


def in_scope(url):
    u = urlparse(url)
    return u.hostname == HOST and u.path.startswith(PREFIX)


def pace(url, gap=2.5):
    host = urlparse(url).hostname
    t = _last_load.get(host)
    if t is not None:
        wait = gap - (time.time() - t)
        if wait > 0:
            time.sleep(wait)
    _last_load[host] = time.time()


def install(context):
    def handler(route, request):
        if request.method.upper() in ("POST", "PUT", "PATCH", "DELETE"):
            log(f"ABORTED {request.method} {request.url[:200]}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            if not in_scope(request.url):
                log(f"ABORTED out-of-scope navigation {request.url[:200]}")
                return route.abort()
        return route.continue_()

    context.route("**/*", handler)

    def ws_handler(ws):
        log(f"ABORTED WebSocket {ws.url[:200]}")
        ws.close()

    context.route_web_socket("**", ws_handler)


def goto(page, url, **kw):
    pace(url)
    resp = page.goto(url, wait_until=kw.pop("wait_until", "domcontentloaded"), **kw)
    if resp is not None and resp.status == 429:
        ra = resp.headers.get("retry-after")
        log(f"HTTP 429 on {url} Retry-After={ra}")
    return resp
