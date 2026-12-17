"""Safety routing for this auditor's browser contexts (own copy, not shared).

- Aborts and logs any POST/PUT/PATCH/DELETE request.
- Intercepts every WebSocket (never connected to a server), logs and closes it.
- Aborts and logs every top-level (main-frame) navigation request other than the
  initial load of the audited page URL, in the audited page and in any popup.
  GET form submissions are therefore aborted too; the attempted URL is the evidence.
"""
from urllib.parse import urldefrag

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


class Safety:
    def __init__(self, page_url):
        self.page_url = urldefrag(page_url)[0]
        self.initial_done = False
        self.log = []  # list of dicts

    def _route(self, route, request):
        url = request.url
        if request.method.upper() in UNSAFE:
            self.log.append({"kind": "aborted-unsafe-method", "method": request.method,
                             "url": url, "post_data": request.post_data})
            return route.abort()
        if request.is_navigation_request():
            try:
                frame = request.frame
                top = frame.parent_frame is None
            except Exception:
                # Frame not yet created: a navigation that creates a new top-level
                # browsing context (window.open popup / new tab). Treat as top-level.
                frame, top = None, True
            if not top:
                return route.continue_()
            if (not self.initial_done) and urldefrag(url)[0] == self.page_url:
                return route.continue_()
            try:
                popup = True if frame is None else (frame.page.opener() is not None)
            except Exception:
                popup = None
            self.log.append({"kind": "aborted-navigation", "method": request.method, "url": url,
                             "in_popup": popup})
            return route.abort()
        return route.continue_()

    def _ws(self, ws):
        self.log.append({"kind": "intercepted-websocket", "url": ws.url})
        ws.close()

    def install(self, context):
        context.route("**/*", self._route)
        context.route_web_socket("**/*", self._ws)

    def mark_loaded(self):
        self.initial_done = True

    def take(self):
        out, self.log = self.log, []
        return out
