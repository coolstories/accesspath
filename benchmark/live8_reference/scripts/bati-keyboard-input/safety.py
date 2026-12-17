"""Safety helper for the bati-keyboard-input audit (own copy, not shared).

- aborts POST/PUT/PATCH/DELETE requests
- aborts WebSockets
- aborts top-level navigations leaving scope
- paces page loads to one host >= 2 s apart
"""
import time
from urllib.parse import urlparse

HOST = "bati-itao.github.io"
PREFIX = "/learning/esdc-self-paced-web-accessibility-course/module10/keyboard-input.html"
START = "https://" + HOST + PREFIX

LOG = []
_last_load = {"t": 0.0}


def log(msg):
    LOG.append(msg)
    print(msg, flush=True)


def in_scope(url):
    u = urlparse(url)
    return u.netloc == HOST and u.path.startswith(PREFIX)


def pace():
    dt = time.time() - _last_load["t"]
    if dt < 2.2:
        time.sleep(2.2 - dt)
    _last_load["t"] = time.time()


def install(context):
    def route(r):
        req = r.request
        if req.method not in ("GET", "HEAD", "OPTIONS"):
            log(f"SAFETY aborted {req.method} {req.url}")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None:
            if not in_scope(req.url):
                log(f"SAFETY aborted out-of-scope navigation {req.url}")
                return r.abort()
        return r.continue_()

    context.route("**/*", route)

    def on_ws(ws):
        log(f"SAFETY websocket seen (blocked by CSP-less route? closing) {ws.url}")

    try:
        context.route_web_socket("**/*", lambda ws: (log(f"SAFETY aborted websocket {ws.url}"), ws.close()))
    except Exception as e:  # older playwright
        log(f"route_web_socket unavailable: {e}")


def new_page(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860})
    install(ctx)
    page = ctx.new_page()
    return ctx, page


def goto(page, url=START):
    pace()
    resp = page.goto(url, wait_until="load")
    st = resp.status if resp else None
    if st == 429:
        log(f"HTTP 429 at {url} Retry-After={resp.headers.get('retry-after')}")
    page.wait_for_timeout(800)
    return st


def active(page):
    return page.evaluate(
        """() => { const a = document.activeElement; if (!a) return null;
        let s = a.tagName.toLowerCase();
        if (a.id) s += '#' + a.id;
        const cls = (a.className && typeof a.className === 'string') ? a.className.trim().split(/\\s+/).slice(0,2).join('.') : '';
        if (cls) s += '.' + cls;
        const t = (a.innerText || a.value || a.getAttribute('aria-label') || '').trim().replace(/\\s+/g,' ').slice(0,50);
        return s + (t ? ' "' + t + '"' : ''); }"""
    )
