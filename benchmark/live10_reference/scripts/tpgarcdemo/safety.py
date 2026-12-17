"""Safety helper for the tpgarcdemo audit (own copy, not shared).

- aborts and logs POST/PUT/PATCH/DELETE requests
- aborts and logs WebSockets
- aborts and logs top-level navigations leaving the scope host
- paces page loads to the host (>= 2 s apart)
- redacts analytics identifiers in saved sources
"""
import re
import time
from urllib.parse import urlparse

SCOPE_HOSTS = {"www.tpgarcdemo.com", "tpgarcdemo.com"}
LOG = []
QUIET = [True]  # beacons are many; the log is printed at the end of each script
_last_load = [0.0]


NAV_LOG = []  # in-scope top-level navigations seen after the initial load
FORM_NAV_ABORT = [False]  # when True, abort in-scope navigations that carry a query string (form submissions)


def log(msg):
    msg = redact(msg)[:300]
    LOG.append(msg)
    if not QUIET[0]:
        print("[safety]", msg, flush=True)


def pace():
    dt = time.time() - _last_load[0]
    if dt < 2.2:
        time.sleep(2.2 - dt)
    _last_load[0] = time.time()


def in_scope(url):
    try:
        u = urlparse(url)
    except Exception:
        return False
    return u.scheme in ("http", "https") and u.hostname in SCOPE_HOSTS


def install(context):
    def route(r):
        req = r.request
        if req.method not in ("GET", "HEAD", "OPTIONS"):
            log(f"ABORTED {req.method} {req.url} post_data={(req.post_data or '')[:120]!r}")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None and not in_scope(req.url):
            log(f"ABORTED out-of-scope navigation {req.url}")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None:
            NAV_LOG.append(req.url)
            if FORM_NAV_ABORT[0] and "?" in req.url:
                log(f"ABORTED form-submission navigation (GET) {req.url}")
                return r.abort()
        return r.continue_()

    context.route("**/*", route)

    def ws(route):
        log(f"ABORTED websocket {route.url}")
        route.close()

    try:
        context.route_web_socket(re.compile(".*"), ws)
    except Exception as e:  # pragma: no cover
        log(f"route_web_socket unavailable: {e}")


def goto(page, url, **kw):
    pace()
    resp = page.goto(url, wait_until=kw.pop("wait_until", "load"), **kw)
    st = resp.status if resp else None
    if st == 429:
        log(f"HTTP 429 on {url} retry-after={resp.headers.get('retry-after')}")
    return resp


def redact(text):
    text = re.sub(r"G-[A-Z0-9]{6,12}", "G-REDACTED", text)
    text = re.sub(r"GTM-[A-Z0-9]{4,10}", "GTM-REDACTED", text)
    text = re.sub(r"UA-\d{4,10}-\d{1,4}", "UA-REDACTED", text)
    text = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "AIza-REDACTED", text)
    return text
