"""Safety helper for the mass-gov reference audit (own copy, not shared).

- aborts and logs every POST/PUT/PATCH/DELETE request (any host)
- closes and logs every WebSocket
- aborts and logs any top-level (main-frame) navigation that leaves scope
  (scope = SCOPE_HOST, path under PREFIX) or that robots.txt (user agent "*") disallows
- paces main-frame document loads to the scope host >= 2 s apart
- records HTTP 429 answers with Retry-After
"""
import asyncio
import time
import urllib.parse
import urllib.robotparser

from playwright.async_api import async_playwright

BLOCK_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

import re as _re
_REDACT = [(_re.compile(r"G-[A-Z0-9]{6,12}"), "G-REDACTED"), (_re.compile(r"GTM-[A-Z0-9]{4,10}"), "GTM-REDACTED"),
           (_re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "AIza-REDACTED"), (_re.compile(r"UA-\d{4,10}-\d{1,4}"), "UA-REDACTED"),
           (_re.compile(r"NRJS-[0-9a-f]{10,}"), "NRJS-REDACTED"),
           (_re.compile(r"_ga_[A-Z0-9]{6,12}"), "_ga_REDACTED")]


def redact(s):
    s = str(s)
    for r, t in _REDACT:
        s = r.sub(t, s)
    return s


class Safety:
    def __init__(self, scope_host, prefix="/", log=print):
        self.scope_host = scope_host
        self.prefix = prefix
        self.log = log
        self.events = []  # (kind, detail)
        self.robots = None
        self.last_doc_load = 0.0
        self.saw_429 = []
        self._lock = asyncio.Lock()

    def note(self, kind, detail):
        detail = redact(detail)
        self.events.append((kind, detail))
        self.log(f"[safety] {kind}: {detail}")

    def in_scope(self, url):
        p = urllib.parse.urlsplit(url)
        return p.scheme in ("http", "https") and p.hostname == self.scope_host and (p.path or "/").startswith(self.prefix)

    def robots_allowed(self, url):
        if self.robots is None:
            return True
        return self.robots.can_fetch("*", url)

    async def pace(self):
        async with self._lock:
            gap = time.monotonic() - self.last_doc_load
            if gap < 2.2:
                await asyncio.sleep(2.2 - gap)
            self.last_doc_load = time.monotonic()

    async def _route(self, route, request):
        method = request.method.upper()
        if method in BLOCK_METHODS:
            body = request.post_data
            self.note("ABORTED_NON_GET", f"{method} {request.url[:200]} body={str(body)[:300] if body else ''}")
            await route.abort()
            return
        is_main_nav = request.is_navigation_request() and request.frame.parent_frame is None
        if is_main_nav:
            if not self.in_scope(request.url):
                self.note("ABORTED_OUT_OF_SCOPE_NAV", request.url[:300])
                await route.abort()
                return
            if not request.url.endswith("/robots.txt") and not self.robots_allowed(request.url):
                self.note("ABORTED_ROBOTS_DISALLOWED_NAV", request.url[:300])
                await route.abort()
                return
            await self.pace()
            self.note("NAV", request.url[:300])
        await route.continue_()

    async def _ws(self, ws):
        self.note("WEBSOCKET_CLOSED", ws.url[:200])
        await ws.close()

    def _on_response(self, resp):
        if resp.status == 429:
            ra = resp.headers.get("retry-after", "")
            self.saw_429.append((resp.url, ra))
            self.note("HTTP_429", f"{resp.url[:200]} retry-after={ra}")

    async def attach(self, context):
        await context.route("**/*", self._route)
        await context.route_web_socket("**/*", self._ws)
        context.on("response", self._on_response)

    async def load_robots(self, page):
        url = f"https://{self.scope_host}/robots.txt"
        resp = await page.goto(url, wait_until="domcontentloaded")
        text = await page.evaluate("document.body ? document.body.innerText : ''")
        status = resp.status if resp else None
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(text.splitlines())
        self.robots = rp
        self.note("ROBOTS", f"status={status} lines={len(text.splitlines())}")
        return status, text


async def new_context(pw, safety, viewport=(1280, 900)):
    browser = await pw.chromium.launch(headless=True)
    context = await browser.new_context(viewport={"width": viewport[0], "height": viewport[1]}, locale="en-US")
    await safety.attach(context)
    return browser, context
