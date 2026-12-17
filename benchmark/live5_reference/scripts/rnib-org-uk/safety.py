"""Safety helper for the rnib-org-uk reference audit (private to this folder).

Aborts and logs: any POST/PUT/PATCH/DELETE, any WebSocket, any top-level
navigation leaving www.rnib.org.uk.
"""
from urllib.parse import urlparse

SCOPE_HOST = "www.rnib.org.uk"
LOG = []
# Donation-widget form actions: GET navigations, but they are a donation
# submission, so they are aborted and recorded.
BLOCKED_SUBMIT_PATHS = (
    "/get-involved/making-christmas-magic-for-everyone/monthly",
    "/get-involved/making-christmas-magic-for-everyone/one-off",
)


def log(msg):
    LOG.append(msg)
    if not is_analytics(msg):  # analytics POSTs: recorded, summarised at end
        print("[SAFETY]", msg, flush=True)


ANALYTICS = ("mida.so", "google-analytics.com", "googlesyndication.com", "www.google.com/g/collect",
             "doubleclick.net", "google.co.uk/", "facebook.com/tr", "clarity.ms")


def is_analytics(msg):
    return msg.startswith("ABORTED POST") and any(a in msg for a in ANALYTICS)


def install(context):
    def route_handler(route, request):
        method = request.method.upper()
        url = request.url
        host = urlparse(url).hostname or ""
        if method in ("POST", "PUT", "PATCH", "DELETE"):
            log(f"ABORTED {method} {url[:160]}")
            return route.abort()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            path = urlparse(url).path
            if any(path.startswith(p) for p in BLOCKED_SUBMIT_PATHS) or "donation_amount=" in url:
                log(f"ABORTED form-submission navigation (donation widget) {url[:300]}")
                return route.abort()
            if host != SCOPE_HOST and url.split(":")[0] in ("http", "https"):
                log(f"ABORTED out-of-scope top-level navigation {url[:160]}")
                return route.abort()
        return route.continue_()

    context.route("**/*", route_handler)

    def on_ws(ws):
        log(f"WEBSOCKET observed (blocked by route-level abort where possible) {ws.url[:160]}")

    def on_page(page):
        page.on("websocket", on_ws)

    context.on("page", on_page)
    # Block websockets at the route level too (Playwright >=1.48)
    try:
        context.route_web_socket("**/*", lambda ws: (log(f"ABORTED WebSocket {ws.url[:160]}"), ws.close()))
    except Exception as e:  # pragma: no cover
        log(f"route_web_socket unavailable: {e}")
