"""Safety helper for the archive-org reference audit (owned by this auditor only).

Every browser context created via new_context() routes all requests through a
guard that aborts and logs:
  - any POST/PUT/PATCH/DELETE request
  - any top-level (main frame) navigation leaving the allowed host
and blocks WebSockets (logged via routeWebSocket where available, plus an
init script that replaces window.WebSocket with a throwing stub).
"""
from urllib.parse import urlparse

LOG = []

WS_STUB = """
(() => {
  const Orig = window.WebSocket;
  function Blocked(url) {
    try { window.__blockedWS = (window.__blockedWS||[]); window.__blockedWS.push(String(url)); } catch(e) {}
    throw new Error('WebSocket blocked by audit safety helper');
  }
  try { Object.defineProperty(window, 'WebSocket', {value: Blocked, configurable: true, writable: true}); } catch(e) { window.WebSocket = Blocked; }
})();
"""


def log(msg):
    LOG.append(msg)
    print("[SAFETY] " + msg, flush=True)


def new_context(browser, allowed_hosts, viewport=(1366, 900)):
    allowed_hosts = set(allowed_hosts)
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]},
                              locale="en-US", service_workers="block")
    def handler(route, request):
        method = request.method.upper()
        url = request.url
        if method in ("POST", "PUT", "PATCH", "DELETE"):
            log(f"ABORTED {method} {url[:160]}")
            return route.abort()
        try:
            is_nav = request.is_navigation_request() and request.frame == request.frame.page.main_frame
        except Exception:
            is_nav = False
        if is_nav:
            host = urlparse(url).hostname or ""
            if host not in allowed_hosts and not url.startswith(("about:", "data:")):
                log(f"ABORTED off-host top-level navigation -> {url[:160]}")
                return route.abort()
        return route.continue_()

    ctx.route("**/*", handler)
    try:
        def ws_handler(ws):
            log(f"ABORTED WebSocket {ws.url[:160]}")
            ws.close()
        ctx.route_web_socket("**/*", ws_handler)
    except Exception as e:  # older playwright: fall back to a throwing stub
        log(f"route_web_socket unavailable ({e}); using init-script stub")
        ctx.add_init_script(WS_STUB)
    return ctx


ACTIVE_JS = """
() => {
  let el = document.activeElement; const path = [];
  while (el && el.shadowRoot && el.shadowRoot.activeElement) { path.push(el.tagName.toLowerCase()); el = el.shadowRoot.activeElement; }
  if (!el) return 'null';
  const a = (n) => el.getAttribute(n);
  let d = el.tagName.toLowerCase();
  if (el.id) d += '#' + el.id;
  const cls = (typeof el.className === 'string') ? el.className.trim().split(/\\s+/).slice(0,2).join('.') : '';
  if (cls) d += '.' + cls;
  for (const n of ['role','aria-label','aria-expanded','href','type','name','title']) { const v = a(n); if (v !== null) d += ` [${n}=${String(v).slice(0,70)}]`; }
  const t = (el.innerText || el.value || '').trim().replace(/\\s+/g,' ').slice(0,50);
  if (t) d += ` "${t}"`;
  if (path.length) d = path.join('>') + ' >> ' + d;
  return d;
}
"""


def active(page):
    try:
        return page.evaluate(ACTIVE_JS)
    except Exception as e:
        return f"<err {e}>"
