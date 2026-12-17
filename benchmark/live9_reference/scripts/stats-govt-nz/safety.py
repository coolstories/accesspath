"""Safety helper for the stats-govt-nz audit (private to this folder).

- aborts and logs every POST/PUT/PATCH/DELETE request
- closes and logs every WebSocket
- aborts and logs any top-level (main frame) navigation leaving scope
- paces top-level page loads to the scope host >= 2 s apart
- records any HTTP 429 (with Retry-After) on the scope host
"""
import re
import time
from urllib.parse import urlparse

SCOPE_HOST = "www.stats.govt.nz"
SCOPE_PREFIX = "/"
VIEWPORT = {"width": 1280, "height": 860}
LOG = []
_last_load = {"t": 0.0}
RATE_LIMITED = []


def log(msg):
    line = f"[safety] {msg}"
    LOG.append(line)
    print(line, flush=True)


def in_scope(url):
    u = urlparse(url)
    return u.scheme in ("http", "https") and u.hostname == SCOPE_HOST and u.path.startswith(SCOPE_PREFIX)


def pace():
    dt = time.time() - _last_load["t"]
    if dt < 2.5:
        time.sleep(2.5 - dt)
    _last_load["t"] = time.time()


def _route(route, request):
    m = request.method.upper()
    if m in ("POST", "PUT", "PATCH", "DELETE"):
        route.abort()
        host = urlparse(request.url).hostname
        if host == SCOPE_HOST:
            try:
                pd = (request.post_data_buffer or b"")[:300]
            except Exception:
                pd = b"?"
            log(f"ABORTED {m} {request.url[:200]} post_data={pd!r}")
        else:
            log(f"ABORTED {m} (third-party) {request.url[:90]}")
        return
    if request.is_navigation_request() and request.frame.parent_frame is None:
        if not in_scope(request.url):
            log(f"ABORTED out-of-scope top-level navigation -> {request.url[:200]}")
            return route.abort()
        log(f"top-level navigation (GET, in scope) -> {request.url[:200]}")
    return route.continue_()


_ws_seen = set()


def _ws(ws):
    # Never call ws.connect_to_server(): the socket is intercepted by Playwright and
    # no connection to the real server is ever made (frames sent by the page go nowhere).
    # (Calling ws.close() inside the handler hung the sync driver on stats.govt.nz.)
    if ws.url not in _ws_seen:
        _ws_seen.add(ws.url)
        log(f"BLOCKED WebSocket (not connected to server) {ws.url[:160]}")


def _resp(resp):
    try:
        if resp.status == 429 and urlparse(resp.url).hostname == SCOPE_HOST:
            ra = resp.headers.get("retry-after")
            RATE_LIMITED.append((resp.url, ra))
            log(f"HTTP 429 from {resp.url[:150]} retry-after={ra}")
    except Exception:
        pass


def new_context(browser):
    ctx = browser.new_context(viewport=VIEWPORT, locale="en-US")
    ctx.route(re.compile(".*"), _route)
    ctx.route_web_socket(re.compile(".*"), _ws)
    ctx.on("response", _resp)
    return ctx


def goto(page, url, wait="domcontentloaded"):
    if not in_scope(url):
        log(f"REFUSED goto out of scope {url}")
        return None
    pace()
    r = page.goto(url, wait_until=wait, timeout=60000)
    if r is not None and r.status == 429:
        ra = r.headers.get("retry-after")
        log(f"429 on goto {url} retry-after={ra}; waiting")
        time.sleep(max(int(ra) if (ra and ra.isdigit()) else 30, 2))
    return r
