"""Safety helper (own copy for this site folder).
- aborts and logs any POST/PUT/PATCH/DELETE request
- logs any WebSocket and closes the page that opened it
- aborts and logs any top-level navigation leaving the in-scope prefix
- optional 'freeze_nav' mode: abort+log every further top-level navigation
  (used to capture a form submission without performing it)."""
from urllib.parse import urlparse

HOST = "a11y4developers.uic.edu"

class Safety:
    def __init__(self, prefix):
        self.prefix = prefix
        self.log = []
        self.freeze_nav = False
        self.nav_attempts = []

    def in_scope(self, url):
        u = urlparse(url)
        return u.netloc == HOST and u.path.startswith(self.prefix)

    def attach(self, context):
        def route(r):
            req = r.request
            if req.method not in ("GET", "HEAD", "OPTIONS"):
                self.log.append(f"ABORTED {req.method} {req.url[:160]}")
                return r.abort()
            try:
                top = req.is_navigation_request() and req.frame.parent_frame is None
            except Exception:
                top = False
            if top:
                if not self.in_scope(req.url):
                    self.log.append(f"ABORTED out-of-scope navigation {req.url}")
                    self.nav_attempts.append(("out-of-scope", req.url))
                    return r.abort()
                if self.freeze_nav:
                    self.log.append(f"ABORTED (recorded) in-scope navigation/submission {req.method} {req.url}")
                    self.nav_attempts.append(("in-scope", req.url))
                    return r.abort()
            return r.continue_()
        context.route("**/*", route)

        def on_page(p):
            def on_ws(ws):
                self.log.append(f"WEBSOCKET {ws.url} -> page closed")
                try:
                    p.close()
                except Exception:
                    pass
            p.on("websocket", on_ws)
        context.on("page", on_page)
