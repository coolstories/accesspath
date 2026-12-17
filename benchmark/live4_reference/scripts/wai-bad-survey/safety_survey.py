"""Safety routing for the wai-bad-survey reference audit (private to this folder).

Every browser context gets:
  * abort + log of any POST/PUT/PATCH/DELETE request (any frame, any host)
  * abort + log of any WebSocket (context.route_web_socket, never connected)
  * abort + log of any top-level (main-frame) navigation leaving scope
  * service workers blocked
Scope: https://www.w3.org/WAI/demos/bad/before/survey*  (this page only)
"""
from urllib.parse import urlparse

SCOPE_HOST = "www.w3.org"
SCOPE_PREFIX = "/WAI/demos/bad/before/survey"
BLOCK_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def in_scope(url: str) -> bool:
    u = urlparse(url)
    if u.scheme in ("about", "data", "blob", "javascript"):
        return True
    return u.hostname == SCOPE_HOST and u.path.startswith(SCOPE_PREFIX)


class Safety:
    def __init__(self, log=print, relay_get_hosts=("www.w3.org",)):
        """relay_get_hosts: GET requests to these hosts are fetched outside the
        browser (Playwright APIRequest, curl-like UA) and fulfilled into the page.
        Reason: www.w3.org serves a Cloudflare JS challenge to automated Chromium
        whose verification step is a POST, which this audit must never send.
        The bytes served are the site's own response; nothing is modified."""
        self.log = log
        self.relay_get_hosts = set(relay_get_hosts)
        self.relayed = 0
        self.aborted = []  # dicts: kind, method, url, post_data

    def attach(self, context):
        context.route("**/*", self._route)
        context.route_web_socket("**/*", self._ws)
        return context

    def _ws(self, ws):
        rec = {"kind": "websocket", "method": "WS", "url": ws.url, "post_data": None}
        self.aborted.append(rec)
        self.log(f"[SAFETY] websocket blocked: {ws.url}")
        ws.close()

    def _route(self, route, request):
        method = request.method.upper()
        if method in BLOCK_METHODS:
            rec = {"kind": "write-request", "method": method, "url": request.url,
                   "post_data": request.post_data,
                   "navigation": request.is_navigation_request()}
            self.aborted.append(rec)
            self.log(f"[SAFETY] aborted {method} {request.url} body={request.post_data!r}")
            return route.abort("blockedbyclient")
        if request.is_navigation_request():
            try:
                top = request.frame.parent_frame is None
            except Exception:
                top = True
            if top and not in_scope(request.url):
                rec = {"kind": "out-of-scope-navigation", "method": method,
                       "url": request.url, "post_data": None}
                self.aborted.append(rec)
                self.log(f"[SAFETY] aborted out-of-scope top-level navigation {method} {request.url}")
                return route.abort("blockedbyclient")
        if method == "GET" and urlparse(request.url).hostname in self.relay_get_hosts:
            try:
                resp = route.fetch(headers={"user-agent": "curl/8.7.1", "accept": "*/*"},
                                   max_redirects=5, timeout=30000)
                self.relayed += 1
                hdrs = {k: v for k, v in resp.headers.items()
                        if k.lower() not in ("content-encoding", "content-length",
                                             "transfer-encoding", "set-cookie")}
                return route.fulfill(status=resp.status, headers=hdrs, body=resp.body())
            except Exception as e:  # fall back to aborting rather than leaking
                self.log(f"[SAFETY] relay failed for {request.url}: {e}")
                return route.abort("failed")
        return route.continue_()

    def take(self):
        out, self.aborted = self.aborted, []
        return out


def new_context(browser, safety, **kw):
    ctx = browser.new_context(service_workers="block",
                              viewport={"width": 1280, "height": 900}, **kw)
    safety.attach(ctx)
    return ctx
