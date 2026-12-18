"""Browser lifecycle and isolated, network-guarded contexts."""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
import struct
import time
import zlib
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, AsyncIterator
from urllib.parse import urlsplit

from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

from accesspath import live as live_view
from accesspath.browser.scripts import LISTENER_PROBE_JS
from accesspath.browser import evalcache, pwfast
from accesspath.config import get_settings

evalcache.install()  # the observation library goes to each document once, not with every call
pwfast.install()  # Playwright's per-call stack bookkeeping without reading source files

VIEWPORT = {"width": 1280, "height": 860}

# Paths on the benchmark origin that hold evaluator-only state. Agent browsers may never load them.
EVALUATOR_ONLY_PATHS = ("/sites/api/state",)


class UnsafeURL(ValueError):
    pass


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise UnsafeURL(f"unsupported URL: {url!r}")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    return f"{parts.scheme}://{host}:{port}"


def _path_and_query(url: str) -> str:
    parts = urlsplit(url)
    return parts.path + ("?" + parts.query if parts.query else "")


def normalize_origin(origin: str) -> str:
    return origin_of(origin.rstrip("/") + "/")


def authorized_origins() -> set[str]:
    settings = get_settings()
    allowed = {normalize_origin(settings.bench_origin)}
    for o in settings.authorized_origins:
        try:
            allowed.add(normalize_origin(o))
        except UnsafeURL:
            continue
    return allowed


def _is_forbidden_ip(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved


def validate_target_url(url: str) -> str:
    """Validate a user-supplied start URL against the operator's authorisation list.

    Only the local benchmark origin and origins listed in ACCESSPATH_AUTHORIZED_ORIGINS are
    accepted. Credentials in URLs, non-HTTP schemes and link-local/metadata addresses are
    rejected regardless of configuration.
    """
    if len(url) > 2000:
        raise UnsafeURL("URL too long")
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"}:
        raise UnsafeURL("only http(s) URLs are allowed")
    if parts.username or parts.password:
        raise UnsafeURL("URLs with embedded credentials are not allowed")
    host = parts.hostname or ""
    if _is_forbidden_ip(host):
        raise UnsafeURL("link-local, multicast, unspecified and metadata addresses are not allowed")
    origin = origin_of(url)
    if origin not in authorized_origins():
        raise UnsafeURL(
            f"origin {origin} is not authorised for testing; add it to ACCESSPATH_AUTHORIZED_ORIGINS "
            "only if you own or are authorised to test it"
        )
    return url


async def resolve_is_safe(host: str) -> bool:
    """Reject hostnames resolving to link-local / metadata addresses (DNS rebinding guard)."""
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        return False
    return bool(infos) and not any(_is_forbidden_ip(str(info[4][0])) for info in infos)


def outcome_bearing(sub: dict[str, Any]) -> bool:
    """Phase 7 (item 6): a request on its own never shows that the person's task was done. A submission the local
    application answered (the benchmark) is the application's own record. A live-site submission is intercepted, so the
    site never answered it: it counts only when it is the person's own data or form leaving: it carries what they
    typed, or it is the page's form submission (a document request). A same-site script call with none of that (a
    consent record, a cart or session ping, an analytics call on an unrecognised path) is held, but is not an outcome;
    nor is anything a page sent while loading after the person's action navigated to it (results-page analytics that
    echo the query)."""
    if not sub.get("intercepted"):
        return True
    if sub.get("after_navigation"):
        return False  # sent by a page that loaded after the person's action: that page's own traffic
    return bool(sub.get("carries_typed")) or sub.get("resource_type") == "document"


def _is_main_frame(request: Any, page: Any) -> bool:
    """Whether a request is for the page's own main frame. A pop-up window's first request has no frame yet (Playwright
    raises): it is not the page's (Phase 8d)."""
    try:
        return request.frame == page.main_frame
    except Exception:
        return False


@dataclass
class GuardLog:
    blocked: list[str] = field(default_factory=list)
    # What the page did outside its own document (Phase 8d): "window: <url>" for a window it opened (closed at once),
    # "dialog: <message>" for an alert/confirm/prompt (dismissed). An outcome a person sees, observed, never followed.
    events: list[str] = field(default_factory=list)
    console_errors: list[str] = field(default_factory=list)
    page_errors: list[str] = field(default_factory=list)
    http_errors: list[str] = field(default_factory=list)
    # Same-origin state-changing requests (POST/PUT/PATCH/DELETE) that the application answered with 2xx.
    submissions: list[dict[str, Any]] = field(default_factory=list)
    # Synthetic files attached when the page opened a file chooser (name only).
    files_attached: list[str] = field(default_factory=list)
    # Live-site mode: when the person last activated something (a click, Enter or Space), monotonic seconds.
    last_activation: float = 0.0
    # Live-site mode: what the agent typed (3+ characters): a request carrying it is the person's data leaving.
    typed: list[str] = field(default_factory=list)

    # Live-site mode (Phase 7): the page navigated after the last activation. What the new page sends while it loads
    # (search analytics that echo the query, a survey, a session ping) is still held if armed (never sent), but it is
    # that page's own traffic, not the person's action: never the task's outcome.
    navigated: bool = False
    # HTTP status of the main frame's current document (None until one loads).
    document_status: int | None = None

    def mark_input(self, action: Any) -> None:
        kind = getattr(action, "kind", "")
        if kind == "click" or (kind == "press" and getattr(action, "key", "") in ("Enter", "Space", " ", "NumpadEnter")):
            self.last_activation = time.monotonic()
            self.navigated = False
        if kind == "type":
            text = " ".join(str(getattr(action, "text", "")).split()).lower()
            if len(text) >= 3 and text not in self.typed:
                self.typed.append(text)

    def outcomes(self) -> list[dict[str, Any]]:
        """The submissions that can show the person's outcome (see outcome_bearing)."""
        return [sub for sub in self.submissions if outcome_bearing(sub)]

    def armed(self, window_s: float = 4.0) -> bool:
        return bool(self.last_activation) and time.monotonic() - self.last_activation <= window_s


# ---------------------------------------------------------------------------------------------------------- live sites
# Second-level labels under a two-letter country code that make a three-label registrable domain (example.co.uk).
_SLD = {"co", "com", "org", "gov", "ac", "net", "edu", "nhs", "police", "ltd", "plc", "sch", "mod", "gob", "govt", "nic"}
# State-changing requests to these paths or hosts are telemetry (analytics, monitoring, ads, consent records), not
# something the person did.
_TELEMETRY = re.compile(r"(?i)(^|[/_\-.])(collect|track(ing)?|analytics|beacon|telemetry|metrics|rum|pixel|gtm|ping|"
                        r"heartbeat|log|logs|logging|events?|consent|stats|insights|perf|vitals|csp-report|report-uri|"
                        r"envelope|cdn-cgi|challenge-platform)([/_\-.?]|$)")
_TELEMETRY_HOST = re.compile(r"(?i)(analytics|doubleclick|googletagmanager|googlesyndication|adservice|adsystem|"
                             r"sentry|hotjar|newrelic|nr-data|datadog|clarity\.ms|segment\.(io|com)|bat\.bing|"
                             r"facebook\.(com|net)|amplitude|mixpanel|optimizely|onetrust|cookielaw|trustarc|"
                             r"cookiebot|usercentrics|quantserve|scorecardresearch|chartbeat|demdex|omtrdc|"
                             r"prebid|btloader|id5-sync|criteo|taboola|outbrain|pubmatic|rubiconproject)")
# Keys of a request body that only asks for data (a search, a filter, a page of results): such a request is a read.
_QUERY_KEYS = {"q", "query", "search", "searchterm", "keyword", "keywords", "term", "terms", "text", "s", "filter",
               "filters", "facets", "facetfilters", "numericfilters", "page", "size", "limit", "offset", "sort", "order",
               "hitsperpage", "location", "lat", "lng", "lon", "long", "latitude", "longitude", "near", "radius",
               "distance", "from", "to", "start", "end", "date", "dates", "startdate", "enddate", "checkin", "checkout",
               "category", "categories", "type", "types", "lang", "language", "locale", "fields", "params", "variables",
               "operationname", "extensions", "indexname", "requests", "attributestoretrieve", "analytics",
               "clicktrackingtagsenabled", "clickanalytics", "clientid", "region", "country", "state", "postcode", "zip",
               "id", "ids", "slug", "include", "expand", "cursor", "after", "before", "first", "last", "count"}
_CONTACT_VALUE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
# Query parameter names that carry a person's contact details (a sign-up sent as a GET, e.g. a JSONP subscribe).
_CONTACT_PARAM = re.compile(r"(?i)^(e-?mail|email_?address|phone|tel|telephone|mobile|first_?name|last_?name|fname|lname|"
                            r"surname|full_?name|merge\d+|address\d?)$")


def site_of(host: str) -> str:
    """The registrable domain of a host, approximated without a public-suffix list (www.gov.uk -> gov.uk is avoided
    by the country-code rule: shop.example.co.uk -> example.co.uk)."""
    h = host.lower().strip("[]").rstrip(".")
    try:
        ipaddress.ip_address(h)
        return h
    except ValueError:
        pass
    labels = h.split(".")
    if len(labels) <= 2:
        return h
    if len(labels[-1]) == 2 and labels[-2] in _SLD:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _is_private_host(host: str) -> bool:
    h = host.lower().strip("[]")
    if h == "localhost" or h.endswith(".localhost") or h.endswith(".local") or h.endswith(".internal"):
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified or ip.is_multicast


def read_only_query(body: str | None) -> bool:
    """A state-changing method used only to ask for data: a GraphQL query (not a mutation), or a body whose keys are all
    search, filter and paging parameters (a search API that takes POST)."""
    import json
    from urllib.parse import parse_qsl

    if not body:
        return False
    raw = body[:20000]
    try:
        value = json.loads(raw)
    except ValueError:
        pairs = parse_qsl(raw, keep_blank_values=True)
        return bool(pairs) and all(k.lower() in _QUERY_KEYS for k, _ in pairs)
    items = value if isinstance(value, list) else [value]
    if not items or not all(isinstance(x, dict) for x in items):
        return False
    for x in items:
        q = x.get("query")
        if isinstance(q, str) and re.search(r"\bmutation\b", q):
            return False
        if isinstance(q, str) and re.match(r"\s*(query\b|\{)", q):
            continue  # a GraphQL query
        if not all(str(k).lower() in _QUERY_KEYS for k in x):
            return False
    return True


def carries_typed(url: str, body: str | None, typed: list[str]) -> bool:
    """The request carries something the agent typed (URL-decoded, case-folded)."""
    from urllib.parse import unquote_plus

    if not typed:
        return False
    hay = " ".join(unquote_plus((url or "") + " " + (body or "")[:20000]).lower().split())
    return any(t in hay for t in typed)


def live_decision(url: str, method: str, resource_type: str, *, main_navigation: bool, targets: set[str],
                  read_only: bool, armed: bool, deny: re.Pattern[str] | None = None, body: str | None = None,
                  typed: list[str] | None = None) -> tuple[str, str]:
    """What the live-site guard does with one request: ("continue" | "abort" | "intercept", reason).

    The line it holds: nothing the person does is ever recorded by the site (no submission, booking, sign-up or
    message is sent, and nothing the agent typed leaves except as a search), and the browser never reaches a private
    address or leaves the site. Everything else a page does by itself (analytics, bot checks, consent records, search
    APIs that use POST) goes through, so the site behaves as it does for a visitor.

    targets: the authorised origins (scheme://host:port). "intercept" means the request is a submission the person
    triggered: it is aborted, and recorded as the task's outcome."""
    try:
        origin = origin_of(url)
    except UnsafeURL:
        return "abort", "scheme"
    parts = urlsplit(url)
    host = parts.hostname or ""
    if _is_forbidden_ip(host):
        return "abort", "forbidden address"
    sites = {site_of(urlsplit(t).hostname or "") for t in targets}
    same_site = site_of(host) in sites
    if _is_private_host(host) and origin not in targets:
        return "abort", "private network"
    query = parts.query or ""
    if "@" in query or "%40" in query.lower():
        return "abort", "contact details in URL"
    from urllib.parse import parse_qsl

    if any(_CONTACT_PARAM.match(k) for k, _v in parse_qsl(query, keep_blank_values=True)):
        return "abort", "contact details in URL"
    m = method.upper()
    if deny is not None and same_site and deny.search(_path_and_query(url)) and (read_only or main_navigation
                                                                                  or m in WRITE_METHODS):
        return "abort", "deny-listed path"
    if m in WRITE_METHODS:
        telemetry = bool(_TELEMETRY.search(parts.path) or _TELEMETRY_HOST.search(host))
        if read_only_query(body) and not _CONTACT_VALUE.search(body or ""):
            return "continue", ""  # a search or data read that happens to use POST
        if armed and resource_type in ("document", "xhr", "fetch") and not telemetry:
            # Sent right after the person clicked or pressed Enter/Space: never sent. It is the person's submission (the
            # task's outcome) when it goes to the site itself, is a form post, or carries what they typed. A script call
            # to another site with none of that (the ad-tech burst a consent click sets off: bids, identity, segments)
            # is held too, but it is not the task's outcome (live1: BBC's consent click was counted as a task).
            if read_only:
                return "abort", "write after an activation (read-only context)"
            if same_site or resource_type == "document" or carries_typed(url, body, typed or []):
                return "intercept", "submission (not sent)"
            return "abort", "third-party write after an activation (held; not the task's outcome)"
        if carries_typed(url, body, typed or []):
            return "abort", "write carrying typed data"
        return "continue", ""  # the page's own background traffic (telemetry, bot check, consent, session)
    if m not in ("GET", "HEAD", "OPTIONS"):
        return "abort", f"method {m}"
    if main_navigation and not same_site:
        return "abort", "off-site navigation"
    return "continue", ""


async def _fetch_target_ok(url: str) -> bool:
    """A URL the backend itself may request: http(s), no credentials, not a link-local/metadata address; on a public
    deployment (ACCESSPATH_CLOUD) only host names resolving to public addresses."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme not in {"http", "https"} or not host or parts.username or parts.password or _is_forbidden_ip(host):
        return False
    if get_settings().cloud:
        from accesspath.cloud import check_public_url

        return await check_public_url(url) is None
    return await resolve_is_safe(host)


class RobotsCache:
    """robots.txt per origin, fetched once (the backend fetches only origins the operator authorised)."""

    def __init__(self) -> None:
        self._parsers: dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def allowed(self, url: str) -> bool:
        from urllib.robotparser import RobotFileParser

        import httpx

        origin = origin_of(url)
        async with self._lock:
            if origin not in self._parsers:
                base = origin.rsplit(":", 1)[0] if origin.endswith((":443", ":80")) else origin
                parser: Any = None
                try:
                    # Redirects are followed by hand (at most 3), each target checked first: this request leaves the
                    # server itself, so a redirect must never reach an internal or metadata address.
                    async with httpx.AsyncClient(timeout=8.0, follow_redirects=False,
                                                 headers={"User-Agent": "AccessPath accessibility test"}) as client:
                        target = base + "/robots.txt"
                        resp = await client.get(target)
                        for _ in range(3):
                            if resp.status_code not in (301, 302, 303, 307, 308) or "location" not in resp.headers:
                                break
                            target = str(httpx.URL(target).join(resp.headers["location"]))
                            if not await _fetch_target_ok(target):
                                raise UnsafeURL("robots.txt redirect to a refused address")
                            resp = await client.get(target)
                    if resp.status_code == 200:
                        parser = RobotFileParser()
                        parser.parse(resp.text.splitlines())
                    elif resp.status_code in (401, 403):
                        parser = "deny"
                except Exception:
                    parser = None  # unreachable robots.txt: treated as no restriction, like a 404
                self._parsers[origin] = parser
        p = self._parsers[origin]
        if p is None:
            return True
        if p == "deny":
            return False
        return bool(p.can_fetch("*", url))


ROBOTS = RobotsCache()


# Tiny synthetic files offered to a file chooser: generated here, never read from disk, no personal content.
def _png_1px() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\xff\xff")) + chunk(b"IEND", b""))


_PNG_1PX = _png_1px()
_PDF_MIN = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\n"
            b"trailer<</Root 1 0 R>>\n%%EOF\n")


def synthetic_file(accept: str | None) -> dict[str, Any]:
    """A harmless sample file of a type the input accepts (by its `accept` attribute)."""
    a = (accept or "").lower()
    if not a or "image" in a or any(x in a for x in (".png", ".jpg", ".jpeg", ".gif", ".webp")):
        return {"name": "sample-photo.png", "mimeType": "image/png", "buffer": _PNG_1PX}
    if "pdf" in a:
        return {"name": "sample-document.pdf", "mimeType": "application/pdf", "buffer": _PDF_MIN}
    return {"name": "sample.txt", "mimeType": "text/plain", "buffer": b"Synthetic test file.\n"}


WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


MULTIPART_CAP = 64 * 1024  # bytes of a multipart body read for outcome comparison (file parts are never kept)
_UNREADABLE = "multipart body not readable"
_BOUNDARY_LINE = re.compile(rb"\A\s*--([^\r\n]{1,200})\r?\n")


def _multipart_fields(raw: bytes, content_type: str | None) -> dict[str, Any] | None:
    """The fields of a multipart/form-data body (RFC 7578), by the standard library's MIME parser: a text field gives
    its value, a file field the file's name ("" when no file was chosen), never the file's bytes. Repeated names (a
    checkbox group) keep every value, joined with ", ". None when the body is not multipart; {"_raw": <its start>}
    (its size, never its content) when it is but cannot be read (a wrong boundary, a cut or malformed body)."""
    import email.parser
    import email.policy
    import email.utils

    ct = " ".join((content_type or "").split())
    declared = ct.lower().startswith("multipart/form-data")
    if not declared or "boundary=" not in ct.lower():
        if ct and not declared:
            return None  # the header names another type (JSON, form-encoded, text)
        # No usable header (a caller without one): the body's own first line names its boundary.
        m = _BOUNDARY_LINE.match(raw[:300])
        if m is None:
            return {"_raw": f"{_UNREADABLE} ({len(raw)} bytes)"} if declared else None
        ct = 'multipart/form-data; boundary="' + m.group(1).decode("latin-1").strip().replace('"', "") + '"'
    # Unreadable: its size only (its start could be a file's bytes).
    unread = {"_raw": f"{_UNREADABLE} ({len(raw)} bytes)"}
    try:
        head = ("Content-Type: " + ct + "\r\nMIME-Version: 1.0\r\n\r\n").encode("latin-1", "replace")
        msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(head + raw[:MULTIPART_CAP])
        parts = list(msg.iter_parts()) if msg.is_multipart() else []
    except Exception:  # noqa: BLE001
        return unread

    def text(s: Any) -> str:
        if isinstance(s, tuple):  # an RFC 2231 encoded parameter
            s = email.utils.collapse_rfc2231_value(s)
        # Header values arrive as raw UTF-8 (RFC 7578 section 5.1); the parser keeps undecodable bytes as surrogates.
        s = "" if s is None else str(s)
        return s.encode("utf-8", "surrogateescape").decode("utf-8", "replace")

    out: dict[str, Any] = {}
    for part in parts:
        try:
            name = part.get_param("name", header="content-disposition")
            if not name:
                continue
            key = text(name)
            filename = part.get_param("filename", None, header="content-disposition")
            if filename is not None:
                value = text(filename)  # a file: its name only
            else:
                payload = part.get_payload(decode=True) or b""
                try:
                    value = payload.decode(part.get_content_charset() or "utf-8", "replace")
                except LookupError:
                    value = payload.decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 - one unreadable part is skipped
            continue
        out[key] = f"{out[key]}, {value}" if key in out else value
    return out or unread


def unreadable_body(fields: dict[str, Any] | None) -> bool:
    """A parsed body that only says a multipart body could not be read: two of them are not the same outcome."""
    return str((fields or {}).get("_raw", "")).startswith(_UNREADABLE)


def request_fields(req: Any, text: str | None = None) -> dict[str, Any]:
    """parse_body for a Playwright request: its Content-Type header names a multipart boundary; a body that is not
    UTF-8 text (a multipart form with a file part) is read as bytes. Never raises."""
    try:
        ct = (req.headers or {}).get("content-type")
    except Exception:  # noqa: BLE001
        ct = None
    raw: str | bytes | None = text
    if raw is None:
        try:
            raw = req.post_data
        except Exception:  # noqa: BLE001 - binary body
            try:
                raw = req.post_data_buffer
            except Exception:  # noqa: BLE001
                raw = None
    try:
        return parse_body(raw, ct)
    except Exception:  # noqa: BLE001
        return {}


def parse_body(raw: str | bytes | None, content_type: str | None = None) -> dict[str, Any]:
    """Parse a request body (JSON, form-encoded or multipart/form-data) into a dict for outcome comparison.

    content_type: the request's Content-Type header (a multipart body's boundary is named there). Never raises: a body
    that cannot be parsed gives {"_raw": <its start>}."""
    import json
    from urllib.parse import parse_qsl

    if not raw:
        return {}
    try:
        data = raw if isinstance(raw, bytes) else raw.encode("utf-8", "surrogateescape")
        fields = _multipart_fields(data, content_type)
    except Exception:  # noqa: BLE001 - a malformed body is recorded as unparsed, never an error in the guard
        fields = None
    if fields is not None:
        return fields
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    raw = raw[:4000]
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {"_": value}
    except ValueError:
        pass
    pairs = parse_qsl(raw, keep_blank_values=True)
    return dict(pairs) if pairs else {"_raw": raw[:300]}


# Per scan (set inside the scan's task; every context it opens inherits them):
# - the browser provider ("local", "notte", "cdp"), else the configured default;
# - headed: the scan runs in a visible Chromium (after a person cleared a bot check in one, the rest of the scan keeps the
#   identity they cleared; a headless browser presents another);
# - storage state (cookies a person's hand-off produced), loaded into each fresh context;
# - extra init scripts (a fix's overlay, applied to every context while the fix is checked).
SCAN_PROVIDER: ContextVar[str | None] = ContextVar("SCAN_PROVIDER", default=None)
SCAN_HEADED: ContextVar[bool] = ContextVar("SCAN_HEADED", default=False)
SCAN_STORAGE_STATE: ContextVar[dict[str, Any] | None] = ContextVar("SCAN_STORAGE_STATE", default=None)
SCAN_INIT_SCRIPTS: ContextVar[tuple[str, ...]] = ContextVar("SCAN_INIT_SCRIPTS", default=())
# Remote sessions open at once (Notte's free plan allows 5 concurrent sessions; one is left for a person's viewer).
REMOTE_SLOTS_N = 4
_remote_slots: dict[int, asyncio.Semaphore] = {}


def remote_slots() -> asyncio.Semaphore:
    """The remote-session semaphore of the running event loop (a semaphore belongs to one loop)."""
    loop = asyncio.get_running_loop()
    sem = _remote_slots.get(id(loop))
    if sem is None:
        sem = _remote_slots[id(loop)] = asyncio.Semaphore(REMOTE_SLOTS_N)
    return sem


@dataclass
class _Leased:
    """A remote browser session lent to one isolated context at a time (see RemotePool)."""
    session: Any
    browser: Any
    started: float
    last_used: float
    # Shared mode (a provider that cannot create contexts over CDP, such as Notte): every run uses the session's one
    # pre-made context. The network guard, WebSocket guard and pop-up handler are installed on it once and pass each
    # request to the run that holds the session now (none between runs: then everything is refused); each run gets
    # its own new page with its own init scripts, and before a run the context is wiped (see _wipe_shared).
    shared: bool = False
    installed: bool = False
    runs: int = 0
    guard: Any = None
    ws_guard: Any = None
    on_page: Any = None
    origins: set[str] = field(default_factory=set)  # every origin a run's requests went to: its storage is cleared
    tops: set[str] = field(default_factory=set)  # the top-level sites it loaded (third-party storage is kept per site)


class RemotePool:
    """Reuse remote browser sessions between isolated contexts (Notte's free plan limits session STARTS to 200 per
    hour; an audit opens far more contexts than that allows when each gets its own session).

    Each context still gets a brand-new browser context (its own cookies, storage, cache: the isolation a fresh local
    context has) inside a session that is lent to one context at a time. A session is reused only while it is young
    enough to outlive the next context (the free plan ends sessions at 15 minutes) and still connected; otherwise it is
    stopped. Providers whose CDP endpoint cannot create contexts (Notte) share the session's pre-made context between
    runs instead, wiped before each run (cookies, permissions, HTTP cache, the storage of every origin the last run
    reached; a new page): a 30-minute wmata.com audit started ~185 sessions with one per run (2026-12-17), against
    Notte's 200 starts an hour and 600 a day. A session whose wipe fails is stopped, never lent again."""

    MAX_AGE_S = 9 * 60.0     # not lent out once older: a context must finish before the 15-minute session limit
    MAX_IDLE_S = 90.0        # an unused session is stopped (an open session is billed until its idle timeout)

    def __init__(self) -> None:
        self.idle: list[_Leased] = []
        self.new_context_ok: bool | None = None  # learned from the first session
        self.share_ok = True  # off after repeated wipe failures: then one session per run, as before
        self.wipe_failures = 0
        self.started = 0
        self.reused = 0

    def take(self) -> "_Leased | None":
        now = time.monotonic()
        while self.idle:
            e = self.idle.pop()
            if now - e.started < self.MAX_AGE_S and now - e.last_used < self.MAX_IDLE_S and e.browser.is_connected():
                self.reused += 1
                return e
            asyncio.ensure_future(_stop_leased(e))
        return None

    def give_back(self, e: "_Leased", healthy: bool) -> None:
        e.last_used = time.monotonic()
        if healthy and (self.new_context_ok or (e.shared and self.share_ok)) and e.browser.is_connected() and \
                e.last_used - e.started < self.MAX_AGE_S:
            self.idle.append(e)
        else:
            asyncio.ensure_future(_stop_leased(e))

    async def close_all(self) -> None:
        idle, self.idle = self.idle, []
        await asyncio.gather(*(_stop_leased(e) for e in idle), return_exceptions=True)


async def _open_shared(e: _Leased, context: Any) -> tuple[Any, bool]:
    """A run's page in a session's shared context, after wiping what earlier runs left: (page, reusable).

    The wipe, through the new page's CDP session: every cookie, the HTTP cache, the storage of every origin earlier runs
    reached (local storage, IndexedDB, Cache Storage, service workers...: per storage key, first-party and as a third
    party under each site the runs loaded; Notte refuses the wider Storage.clearDataForOrigin), permissions; earlier
    pages closed (session storage belongs to a page). A fresh local context starts with the same nothing. Raises when any of it fails (the caller then stops the
    session and starts another). A session that cannot open a page beside its first one is used once, as before."""
    from accesspath.deadline import bounded

    try:
        page = await context.new_page()
    except Exception:
        if e.runs or not context.pages:
            raise
        page = context.pages[0]  # the provider's own first page, for this run only
        await context.clear_cookies()
        await context.clear_permissions()
        return page, False
    try:
        for old in list(context.pages):
            if old is not page:
                await bounded(old.close(), 10)
        if e.runs:  # a fresh session has nothing of ours to wipe
            cdp = await context.new_cdp_session(page)
            try:
                await cdp.send("Network.clearBrowserCookies")
                await cdp.send("Network.clearBrowserCache")
                await asyncio.gather(*(cdp.send("Storage.clearDataForStorageKey", {"storageKey": f"{o}/",
                                                                                    "storageTypes": "all"})
                                       for o in sorted(e.origins)))

                async def third_party(key: str) -> None:
                    try:
                        await cdp.send("Storage.clearDataForStorageKey", {"storageKey": key, "storageTypes": "all"})
                    except Exception as exc:
                        # A browser without third-party storage partitioning has no such key (and cannot parse it).
                        if "deserialize storage key" not in str(exc):
                            raise

                await asyncio.gather(*(third_party(f"{o}/^0{t}") for o in sorted(e.origins) for t in sorted(e.tops)))
            finally:
                try:
                    await cdp.detach()
                except Exception:
                    pass
        await context.clear_cookies()
        await context.clear_permissions()
        if [p for p in context.pages if p is not page]:
            raise RuntimeError("an earlier page is still open")
    except Exception:
        if not e.runs:
            return page, False  # a fresh session: used for this run only, as before
        try:
            await page.close()
        except Exception:
            pass
        raise
    e.origins.clear()
    e.tops.clear()
    e.shared = True
    return page, True


def _install_shared(e: _Leased, context: Any) -> list[Any]:
    """The session-wide handlers of a shared context: each passes to the current run's (see _Leased)."""

    async def route(r: Any) -> None:
        guard = e.guard
        if guard is None:  # no run holds the session
            await r.abort("blockedbyclient")
            return
        parts = urlsplit(r.request.url)
        if parts.scheme in ("http", "https") and parts.netloc:
            e.origins.add(f"{parts.scheme}://{parts.netloc}".lower())
            try:
                if r.request.is_navigation_request() and r.request.frame.parent_frame is None:
                    host = (parts.hostname or "").lower()
                    e.tops.update({f"{parts.scheme}://{site_of(host)}", f"{parts.scheme}://{host}"})
            except Exception:
                pass
        await guard(r)

    def socket(ws: Any) -> None:
        if e.ws_guard is not None:
            e.ws_guard(ws)
        elif e.guard is not None:
            ws.connect_to_server()  # a run without a WebSocket guard (not a live site): as unrouted
        # else: no run holds the session: never connected

    def page(p: Any) -> None:
        if e.on_page is not None:
            e.on_page(p)

    return [route, socket, page]


async def _stop_leased(e: _Leased) -> None:
    try:
        await e.browser.close()  # disconnects the CDP client
    except Exception:
        pass
    if e.session is not None:
        try:
            await e.session.stop()
        except Exception:
            pass


_remote_pools: dict[int, RemotePool] = {}


def remote_pool() -> RemotePool:
    loop = asyncio.get_running_loop()
    pool = _remote_pools.get(id(loop))
    if pool is None:
        pool = _remote_pools[id(loop)] = RemotePool()
    return pool


async def close_remote_sessions() -> None:
    """Stop the pooled remote sessions of this event loop (at the end of an audit)."""
    pool = _remote_pools.get(id(asyncio.get_running_loop()))
    if pool is not None:
        await pool.close_all()


def current_provider() -> str:
    return (SCAN_PROVIDER.get() or get_settings().browser_provider or "local").strip().lower()


class BrowserManager:
    """One Chromium process; every agent run gets its own fresh BrowserContext."""

    def __init__(self) -> None:
        self._pw: Playwright | None = None
        self._browser: Browser | None = None
        self._headed: Browser | None = None
        self._lock = asyncio.Lock()

    async def headed_browser(self, offscreen: bool = True) -> Browser:
        """A visible Chromium: for a person's hand-off (on screen) and for the rest of a scan after it (off screen, the
        same browser identity the person cleared)."""
        async with self._lock:
            if self._headed is None or not self._headed.is_connected():
                if self._pw is None:
                    self._pw = await async_playwright().start()
                args = ["--disable-extensions", "--disable-background-networking", "--no-first-run"]
                if offscreen:
                    args.append("--window-position=-2400,-2400")
                self._headed = await self._pw.chromium.launch(headless=False, args=args)
            return self._headed

    async def browser(self) -> Browser:
        async with self._lock:
            if self._browser is None or not self._browser.is_connected():
                if self._pw is None:
                    self._pw = await async_playwright().start()
                self._browser = await self._pw.chromium.launch(
                    headless=get_settings().headless,
                    args=["--disable-extensions", "--disable-background-networking", "--no-first-run"],
                )
            return self._browser

    async def close(self) -> None:
        async with self._lock:
            if self._browser is not None:
                await self._browser.close()
                self._browser = None
            if self._headed is not None:
                try:
                    await self._headed.close()
                except Exception:
                    pass
                self._headed = None
            if self._pw is not None:
                await self._pw.stop()
                self._pw = None

    @asynccontextmanager
    async def isolated_context(
        self, allowed_origins: set[str], allowed_path_prefix: str | None = None, *, read_only: bool = False,
        init_scripts: list[str] | None = None, lane: str = "",
    ) -> AsyncIterator[tuple[BrowserContext, Page, GuardLog]]:
        """Fresh context with the network guard.

        read_only: every state-changing request (POST/PUT/PATCH/DELETE) is aborted. Used by the
          exploration crawler so that discovering a site can never submit a form or change data.
        init_scripts: vetted scripts added before any page script runs (sandboxed repair overlays).
        lane: what this context is for, shown by the live view (e.g. "crawl: keyboard copy").
        """
        remote = None  # (provider session or None, CDP-connected Browser) when a remote provider is configured
        provider = current_provider()
        init_scripts = list(init_scripts or []) + list(SCAN_INIT_SCRIPTS.get())
        slot: asyncio.Semaphore | None = None
        leased: _Leased | None = None
        own_context = False  # a context created for this run inside a (possibly reused) remote session
        shared_page: Any = None  # this run's page in a session's shared context (see _Leased)
        reusable = False
        if provider != "local":
            from accesspath.browser.notte import open_remote

            slot = remote_slots()
            await slot.acquire()
            pool = remote_pool()
            storage = SCAN_STORAGE_STATE.get()
            context = None
            # A reused session may have died while idle, or fail its wipe: then the next one, at last a fresh one.
            for _attempt in range(3 + len(pool.idle)):
                leased = pool.take()
                fresh = leased is None
                if fresh:
                    try:
                        session, cdp_url = await open_remote(provider)
                    except Exception:
                        slot.release()
                        raise
                    try:
                        if self._pw is None:
                            self._pw = await async_playwright().start()
                        rbrowser = await self._pw.chromium.connect_over_cdp(cdp_url)
                    except Exception:
                        if session is not None:
                            await session.stop()
                        slot.release()
                        raise
                    pool.started += 1
                    now = time.monotonic()
                    leased = _Leased(session, rbrowser, now, now)
                if pool.new_context_ok is False:
                    if fresh:
                        break  # its shared context is opened below
                    context = leased.browser.contexts[0] if leased.browser.contexts else None
                    if context is not None:
                        try:
                            from accesspath.deadline import bounded

                            shared_page, reusable = await bounded(_open_shared(leased, context), 30)
                            break
                        except Exception:
                            pool.wipe_failures += 1
                            if pool.wipe_failures >= 2:
                                pool.share_ok = False
                    asyncio.ensure_future(_stop_leased(leased))  # it could not be wiped: never lent again
                    leased, context = None, None
                    continue
                # A fresh context with the local options: its own cookies, storage and cache.
                try:
                    context = await leased.browser.new_context(
                        viewport=VIEWPORT, locale="en-US", timezone_id="UTC", reduced_motion="reduce",
                        service_workers="block", accept_downloads=False, java_script_enabled=True, bypass_csp=False,
                        **({"storage_state": storage} if storage else {}))
                    pool.new_context_ok = True
                    own_context = True
                    break
                except Exception:
                    if fresh:
                        pool.new_context_ok = False  # a live new session cannot: the provider does not offer it
                        break
                    asyncio.ensure_future(_stop_leased(leased))  # a dead reused session: try again
                    leased = None
            if leased is None:
                slot.release()
                raise RuntimeError("could not open a remote browser context")
            remote = (leased.session, leased.browser)
            if context is None:
                # The provider cannot create contexts over CDP: the session's pre-made context, shared by the runs that
                # hold the session one after another, wiped before each (_open_shared).
                try:
                    from accesspath.deadline import bounded

                    context = leased.browser.contexts[0] if leased.browser.contexts else await leased.browser.new_context()
                    shared_page, reusable = await bounded(_open_shared(leased, context), 30)
                except BaseException:
                    await _stop_leased(leased)
                    slot.release()
                    raise
        else:
            browser = await (self.headed_browser() if SCAN_HEADED.get() else self.browser())
            storage = SCAN_STORAGE_STATE.get()
            context = await browser.new_context(
                viewport=VIEWPORT,
                locale="en-US",
                timezone_id="UTC",
                reduced_motion="reduce",
                service_workers="block",
                accept_downloads=False,
                java_script_enabled=True,
                bypass_csp=False,
                **({"storage_state": storage} if storage else {}),
            )
        log = GuardLog()
        allowed = {normalize_origin(o) for o in allowed_origins}
        deny_src = get_settings().crawl_deny
        deny = re.compile(deny_src) if deny_src else None

        live = get_settings().live

        async def live_guard(route: Any) -> None:
            req = route.request
            url = req.url
            try:
                main_nav = req.is_navigation_request() and req.frame == context_pages[0].main_frame
            except Exception:
                main_nav = False
            try:
                body = req.post_data
            except Exception:  # binary body
                body = None
            action, reason = live_decision(url, req.method, req.resource_type, main_navigation=main_nav,
                                           targets=allowed, read_only=read_only, armed=log.armed(), deny=deny,
                                           body=body, typed=log.typed)
            if action == "continue" and main_nav and allowed_path_prefix and \
                    not urlsplit(url).path.startswith(allowed_path_prefix):
                action, reason = "abort", "outside the tested part of the site"
            # robots.txt governs automated crawling: the crawl (read-only contexts) honours it; a task the agent performs
            # as a person would (one search, one result page) does not consult it.
            if action == "continue" and main_nav and read_only and not await ROBOTS.allowed(url):
                action, reason = "abort", "robots.txt"
            if action == "continue":
                if main_nav and req.method.upper() in ("GET", "HEAD"):
                    log.navigated = True  # a new page loads: what it sends from now on is its own traffic
                await route.continue_()
                return
            if action == "intercept":
                log.submissions.append({"method": req.method.upper(), "path": urlsplit(url).path[:200], "status": None,
                                        "intercepted": True, "origin": origin_of(url), "body": request_fields(req, body),
                                        "resource_type": req.resource_type,
                                        "carries_typed": carries_typed(url, body, log.typed), "t": time.monotonic(),
                                        "after_navigation": log.navigated and not main_nav})
            log.blocked.append(f"{reason}:{req.method} {url[:260]}")
            await route.abort("blockedbyclient")

        async def guard(route: Any) -> None:
            url = route.request.url
            if url.startswith(("data:", "blob:", "about:")):
                await route.continue_()
                return
            if live:
                await live_guard(route)
                return
            try:
                origin = origin_of(url)
            except UnsafeURL:
                log.blocked.append(url[:300])
                await route.abort("blockedbyclient")
                return
            path = urlsplit(url).path
            if deny is not None and origin in allowed and deny.search(_path_and_query(url)) and (
                    read_only or route.request.is_navigation_request()):
                # GET is not assumed to be safe: links such as logout or unsubscribe change state.
                log.blocked.append(f"deny:{route.request.method} {url[:280]}")
                await route.abort("blockedbyclient")
                return
            if read_only and route.request.method.upper() in WRITE_METHODS:
                log.blocked.append(f"write:{route.request.method} {url[:280]}")
                await route.abort("blockedbyclient")
                return
            if origin not in allowed or any(path.startswith(p) for p in EVALUATOR_ONLY_PATHS):
                log.blocked.append(url[:300])
                await route.abort("blockedbyclient")
                return
            if (
                allowed_path_prefix
                and route.request.is_navigation_request()
                and _is_main_frame(route.request, context_pages[0])
                and not path.startswith(allowed_path_prefix)
            ):
                log.blocked.append(url[:300])
                await route.abort("blockedbyclient")
                return
            await route.continue_()

        context_pages: list[Page] = []
        shared = shared_page is not None
        if shared:
            assert leased is not None
            if not leased.installed:
                route, ws_route, on_page = _install_shared(leased, context)
                await context.route("**/*", route)
                await context.route_web_socket(re.compile(".*"), ws_route)
                context.on("page", on_page)
                from accesspath.browser.notte import NO_SERVICE_WORKER_JS

                await context.add_init_script(script=NO_SERVICE_WORKER_JS)
                await context.add_init_script(script=LISTENER_PROBE_JS)
                leased.installed = True
            leased.guard = guard
        else:
            await context.route("**/*", guard)
        if live:
            # WebSockets connect (live content keeps working), but a message from the page carrying what the agent typed
            # is dropped (a chat widget or live form can never send it); to a private address they never connect.
            def socket(ws: Any) -> None:
                host = urlsplit(ws.url).hostname or ""
                if _is_forbidden_ip(host) or (_is_private_host(host) and site_of(host) not in
                                              {site_of(urlsplit(t).hostname or "") for t in allowed}):
                    log.blocked.append(f"websocket private:{ws.url[:260]}")
                    return  # never connected
                server = ws.connect_to_server()

                def outgoing(message: Any) -> None:
                    text = message if isinstance(message, str) else ""
                    if carries_typed("", text, log.typed):
                        log.blocked.append(f"websocket message carrying typed data:{ws.url[:200]}")
                        return
                    server.send(message)

                ws.on_message(outgoing)

            if shared:
                leased.ws_guard = socket  # type: ignore[union-attr]
            else:
                await context.route_web_socket(re.compile(".*"), socket)
        if shared:
            # This run's own scripts on this run's own page: none of them stays for the next run.
            page = shared_page
            for script in init_scripts or []:
                await page.add_init_script(script=script)
            from accesspath.browser.notte import harden_page

            await harden_page(remote[1], context, page)  # type: ignore[index]
        else:
            if remote is not None:
                from accesspath.browser.notte import NO_SERVICE_WORKER_JS

                await context.add_init_script(script=NO_SERVICE_WORKER_JS)
            await context.add_init_script(script=LISTENER_PROBE_JS)
            for script in init_scripts or []:
                await context.add_init_script(script=script)
        if remote is not None and not shared:
            from accesspath.browser.notte import harden_page

            # Init scripts apply from the next navigation: a pre-existing blank page is fine (every run navigates).
            page = context.pages[0] if (context.pages and not own_context) else await context.new_page()
            await harden_page(remote[1], context, page)
        elif not shared:
            page = await context.new_page()
        context_pages.append(page)

        # Pop-ups and new windows are outside the task boundary.
        async def close_popup(p: Page) -> None:
            if p is not page:
                # Recorded at once (the step that opened it is still settling), its address filled in when known.
                i = len(log.events)
                log.events.append(f"window: {p.url}"[:300])
                try:
                    await p.wait_for_load_state("commit", timeout=3000)
                except Exception:
                    pass
                log.events[i] = f"window: {p.url}"[:300]
                log.blocked.append(f"popup:{p.url}"[:300])
                await p.close()

        if shared:
            leased.on_page = lambda p: asyncio.ensure_future(close_popup(p))  # type: ignore[union-attr]
        else:
            context.on("page", lambda p: asyncio.ensure_future(close_popup(p)))
        page.on("console", lambda m: log.console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: log.page_errors.append(str(e)[:300]))
        def on_response(r: Any) -> None:
            try:
                if r.request.resource_type == "document" and r.frame == page.main_frame:
                    log.document_status = r.status  # the page now shown (a dead end is an HTTP error page)
            except Exception:
                pass
            if r.status >= 500:
                log.http_errors.append(f"{r.status} {r.url[:200]}")
            try:
                method = r.request.method.upper()
                if not live and method in WRITE_METHODS and 200 <= r.status < 300 and origin_of(r.url) in allowed:
                    log.submissions.append({"method": method, "path": urlsplit(r.url).path[:200], "status": r.status,
                                            "body": request_fields(r.request)})
            except Exception:
                pass

        page.on("response", on_response)
        def on_dialog(d: Any) -> None:
            log.events.append(f"dialog: {' '.join((d.message or '').split())}"[:300])
            asyncio.ensure_future(d.dismiss())

        page.on("dialog", on_dialog)

        # A file chooser opened by the page (a file input, or a drop zone that clicks a hidden one) is answered with a
        # synthetic sample file, as a person would pick a file. Both agents get the same file, so it adds no
        # difference between them; whether the keyboard user can open the chooser at all is still tested.
        async def on_file_chooser(fc: Any) -> None:
            try:
                # Whoever opened the chooser may answer it themselves (a test harness choosing a specific file):
                # only an unanswered chooser gets the sample file.
                await asyncio.sleep(0.25)
                if await fc.element.evaluate("e => !!(e.files && e.files.length)"):
                    return
                accept = await fc.element.get_attribute("accept")
                f = synthetic_file(accept)
                await fc.set_files(f)
                log.files_attached.append(f["name"])
            except Exception:
                pass

        page.on("filechooser", lambda fc: asyncio.ensure_future(on_file_chooser(fc)))
        # The audit's live view (observation only): a dict insert; nothing is read from the page unless someone watches.
        live_entry = live_view.register(page, context, lane or ("read-only" if read_only else "browser"))
        try:
            yield context, page, log
        finally:
            live_view.unregister(live_entry)
            from accesspath.deadline import bounded

            if shared:
                # The shared context stays for the next run: this run's handlers are let go (nothing is let through
                # until the next run sets its own) and its page is emptied; the next run wipes the rest.
                leased.guard = leased.ws_guard = leased.on_page = None  # type: ignore[union-attr]
                leased.runs += 1  # type: ignore[union-attr]
                try:
                    await bounded(page.goto("about:blank"), 10)
                except Exception:
                    reusable = False
            else:
                try:
                    # Bounded: closing a context whose page is stuck must not hold the run (Phase 8 live2 hang).
                    await bounded(context.close(), 20)
                except Exception:
                    pass
            if leased is not None:
                # Back to the pool for the next context (its own context is closed above, or the shared one is wiped
                # by the next run), or stopped: a session that could not do either is never lent again.
                remote_pool().give_back(leased, healthy=own_context or (shared and reusable))
            if slot is not None:
                slot.release()


_manager: BrowserManager | None = None


def get_browser_manager() -> BrowserManager:
    global _manager
    if _manager is None:
        _manager = BrowserManager()
    return _manager
