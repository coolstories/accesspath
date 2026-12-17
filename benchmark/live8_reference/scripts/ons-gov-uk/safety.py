"""Safety + pacing helper for the ons-gov-uk audit (own copy, not shared)."""
import time
from urllib.parse import urlparse

HOST = "www.ons.gov.uk"
PREFIX = "/"
VIEWPORT = {"width": 1280, "height": 860}
LOG = []
_last_load = [0.0]


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    LOG.append(line)
    print(line, flush=True)


def pace():
    """Keep top-level page loads to the host at least 2.5 s apart."""
    dt = time.time() - _last_load[0]
    if dt < 2.5:
        time.sleep(2.5 - dt)
    _last_load[0] = time.time()


def in_scope(url):
    u = urlparse(url)
    return u.scheme in ("http", "https") and u.hostname == HOST and u.path.startswith(PREFIX)


def install(context):
    def route(r):
        req = r.request
        if req.method not in ("GET", "HEAD", "OPTIONS"):
            log(f"ABORTED {req.method} {req.url[:160]}")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None and not in_scope(req.url):
            log(f"ABORTED out-of-scope navigation {req.url[:160]}")
            return r.abort()
        return r.continue_()

    context.route("**/*", route)
    context.route_web_socket("**/*", lambda ws: (log(f"ABORTED websocket {ws.url}"), ws.close()))

    def on_page(p):
        def on_resp(resp):
            if resp.status == 429:
                log(f"HTTP 429 {resp.url} Retry-After={resp.headers.get('retry-after')}")
        p.on("response", on_resp)
    context.on("page", on_page)


def goto(page, url):
    pace()
    resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
    st = resp.status if resp else None
    if st == 429:
        ra = resp.headers.get("retry-after")
        log(f"HTTP 429 on {url}; Retry-After={ra}; waiting")
        time.sleep(max(int(ra or 60), 60))
    try:
        page.wait_for_load_state("load", timeout=20000)
    except Exception:
        pass
    page.wait_for_timeout(1500)
    return st


def active(page):
    return page.evaluate("""() => {
      const e = document.activeElement;
      if (!e || e === document.body) return 'BODY';
      const t = (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g,' ').slice(0,60);
      return `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).slice(0,2).join('.') : ''} "${t}"`;
    }""")
