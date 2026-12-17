"""Safety helper for the nationalarchives-gov-uk audit (private to this folder).

Every browser context created through new_context():
- aborts and logs any POST/PUT/PATCH/DELETE request
- aborts and logs any WebSocket connection
- aborts and logs any top-level (main frame) navigation leaving scope
"""
from urllib.parse import urlparse

LOG = []


def log(msg):
    LOG.append(msg)
    print("[SAFETY]", msg)


def make_in_scope(host, prefix):
    def in_scope(url):
        u = urlparse(url)
        if u.scheme in ("about", "data", "blob", "javascript"):
            return True
        return u.hostname == host and (u.path or "/").startswith(prefix)
    return in_scope


def new_context(browser, host, prefix, viewport=(1280, 860)):
    in_scope = make_in_scope(host, prefix)
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]},
                              locale="en-GB")

    def handler(route, request):
        m = request.method.upper()
        if m in ("POST", "PUT", "PATCH", "DELETE"):
            log(f"ABORTED {m} {request.url[:160]}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            if not in_scope(request.url):
                log(f"ABORTED out-of-scope top-level navigation {request.url[:160]}")
                return route.abort()
        return route.continue_()

    ctx.route("**/*", handler)

    def ws_handler(ws):
        log(f"ABORTED WebSocket {ws.url[:160]}")
        ws.close()

    try:
        ctx.route_web_socket("**/*", ws_handler)
    except Exception as e:  # older playwright
        log(f"route_web_socket unavailable: {e}")
    return ctx


def active(page):
    return page.evaluate("""() => {
        const a = document.activeElement;
        if (!a) return 'null';
        let s = a.tagName.toLowerCase();
        if (a.id) s += '#' + a.id;
        const cls = (a.className && typeof a.className === 'string') ? a.className.trim().split(/\\s+/).slice(0,2).join('.') : '';
        if (cls) s += '.' + cls;
        const t = (a.getAttribute('aria-label') || a.innerText || a.value || '').trim().replace(/\\s+/g,' ').slice(0,50);
        const ex = a.getAttribute('aria-expanded');
        return s + ' "' + t + '"' + (ex !== null ? ' [aria-expanded=' + ex + ']' : '');
    }""")
