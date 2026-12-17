"""Safety helper for the bbc-co-uk audit (own copy; not shared)."""
from urllib.parse import urlparse

HOST = "www.bbc.co.uk"
PREFIX = "/"
LOG = []


def in_scope(url):
    u = urlparse(url)
    return u.scheme in ("http", "https") and u.hostname == HOST and u.path.startswith(PREFIX)


def install(context, label=""):
    def route(r):
        req = r.request
        if req.method.upper() in ("POST", "PUT", "PATCH", "DELETE"):
            LOG.append(f"[{label}] ABORT {req.method} {req.url[:160]} post_data={(req.post_data or '')[:200]!r}")
            return r.abort()
        if req.url.split("?")[0] == "https://www.bbc.co.uk/userinfo":
            # Geo lookup (returns X-Country us -> client JS redirects to www.bbc.com, out of scope).
            # Aborting this GET makes the site's own fallback (skipLocationCheck = lookup error) keep the UK page.
            LOG.append(f"[{label}] blocked geo lookup GET {req.url[:120]} (prevents international redirect)")
            return r.abort()
        if req.is_navigation_request() and req.frame.parent_frame is None and not in_scope(req.url):
            LOG.append(f"[{label}] ABORT out-of-scope top-level nav {req.url[:200]}")
            return r.abort()
        return r.continue_()
    context.route("**/*", route)

    def on_ws(ws):
        LOG.append(f"[{label}] WEBSOCKET seen {ws.url[:160]} (closing page)")
        try:
            ws.page if hasattr(ws, 'page') else None
        except Exception:
            pass
    context.on("page", lambda p: p.on("websocket", lambda ws: (LOG.append(f"[{label}] WEBSOCKET {ws.url[:160]} -> page closed"), p.close())))
    return context


def new_page(browser, label=""):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860}, locale="en-GB")
    install(ctx, label)
    page = ctx.new_page()
    page.on("websocket", lambda ws: (LOG.append(f"[{label}] WEBSOCKET {ws.url[:160]} -> page closed"), page.close()))
    return ctx, page
