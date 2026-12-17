"""Safety helper for the wsu-dashboard-sample audit (private to this folder).

Aborts and logs: any POST/PUT/PATCH/DELETE, any WebSocket, and any top-level
navigation leaving scope. Sub-resource GETs to other hosts (CDN, fonts) are
allowed but not navigations.
"""
from urllib.parse import urlparse

SCOPE_HOST = "web.wsu.edu"
SCOPE_PREFIX = "/accessibility-dashboard-sample/"
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def in_scope(url: str) -> bool:
    u = urlparse(url)
    return u.hostname == SCOPE_HOST and u.path.startswith(SCOPE_PREFIX)


class Safety:
    def __init__(self, log=print):
        self.log = log
        self.aborted = []  # (kind, method, url, extra)

    async def _route(self, route, request):
        url = request.url
        method = request.method.upper()
        if method in UNSAFE:
            self.aborted.append(("unsafe-method", method, url, request.post_data))
            self.log(f"[SAFETY] ABORT {method} {url} body={request.post_data!r}")
            await route.abort()
            return
        if request.is_navigation_request() and request.frame.parent_frame is None:
            if not in_scope(url):
                self.aborted.append(("out-of-scope-nav", method, url, None))
                self.log(f"[SAFETY] ABORT out-of-scope navigation {method} {url}")
                await route.abort()
                return
        await route.continue_()

    async def install(self, context):
        await context.route("**/*", self._route)
        # Block websockets
        try:
            await context.route_web_socket("**/*", self._ws)
        except Exception as e:  # older playwright
            self.log(f"[SAFETY] route_web_socket unavailable: {e}")

        def on_page(page):
            page.on("websocket", lambda ws: (self.aborted.append(("websocket", "WS", ws.url, None)),
                                             self.log(f"[SAFETY] WebSocket seen {ws.url}")))
        context.on("page", on_page)

    async def _ws(self, ws):
        self.aborted.append(("websocket", "WS", ws.url, None))
        self.log(f"[SAFETY] ABORT WebSocket {ws.url}")
        await ws.close()

    def drain(self):
        a, self.aborted = self.aborted, []
        return a
