"""Safety routing for the weather-gov reference audit (private to this folder).

Every browser context gets:
  * abort + log of any POST/PUT/PATCH/DELETE request (any frame, any host)
  * abort + log of any WebSocket (context.route_web_socket, never connected)
  * abort + log of any top-level (main-frame, incl. popup) navigation leaving scope
  * service workers blocked
Scope: host www.weather.gov, any path. (Bare weather.gov is treated as the same
site because it only redirects to www.weather.gov.) Sub-resource GETs (XHR/JSONP
to geocode.arcgis.com, forecast.weather.gov JSON, images) are allowed: they are
reads, not navigations.
"""
from urllib.parse import urlparse

SCOPE_HOSTS = {"www.weather.gov", "weather.gov"}
BLOCK_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def in_scope(url: str) -> bool:
    u = urlparse(url)
    if u.scheme in ("about", "data", "blob", "javascript"):
        return True
    return u.hostname in SCOPE_HOSTS


class Safety:
    def __init__(self, log=print):
        self.log = log
        self.aborted = []  # dicts: kind, method, url, post_data
        self.navigations = []  # in-scope main-frame navigations allowed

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
            self.log(f"[SAFETY] aborted {method} {request.url[:200]} body={str(request.post_data)[:200]!r}")
            return route.abort("blockedbyclient")
        if request.is_navigation_request():
            try:
                top = request.frame.parent_frame is None
            except Exception:
                top = True
            if top:
                if not in_scope(request.url):
                    rec = {"kind": "out-of-scope-navigation", "method": method,
                           "url": request.url, "post_data": None}
                    self.aborted.append(rec)
                    self.log(f"[SAFETY] aborted out-of-scope top-level navigation {method} {request.url}")
                    return route.abort("blockedbyclient")
                self.navigations.append(request.url)
        return route.continue_()

    def take(self):
        out, self.aborted = self.aborted, []
        self.navigations = []
        return out


def new_context(browser, safety, **kw):
    ctx = browser.new_context(service_workers="block",
                              viewport={"width": 1280, "height": 900}, **kw)
    safety.attach(ctx)
    return ctx
