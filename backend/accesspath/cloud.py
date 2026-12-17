"""Cloud deployment guards (ACCESSPATH_CLOUD=1): invite-only sessions, the public-URL policy and the routes a public
server does not offer. Nothing here runs when the setting is off.

* Invite codes come from ACCESSPATH_INVITE_CODES (server environment only). A correct code gives a signed, expiring
  session cookie (HttpOnly, Secure, SameSite=Strict); the API token cookie the app uses is then handed out only to
  that session. Failed attempts are rate-limited per client address.
* A start URL must be public: http(s) on the default ports, a host name (not an IP literal) that resolves only to
  global addresses. The "I am allowed to test it" confirmation cannot widen this.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import html
import ipaddress
import json
import re
import secrets
import socket
import time
from typing import Any
from urllib.parse import urlsplit

SESSION_COOKIE = "accesspath_session"
LOGIN_WINDOW_S = 600.0
LOGIN_MAX_FAILS = 5

# Routes a public server does not offer (benchmark lab, ground-truth labels, repository upload/clone, the scenario
# runner and the person's CAPTCHA hand-off, which need this machine's own browser or files).
_DENIED = [
    re.compile(p) for p in (
        r"^/lab(/|$)",
        r"^/api/benchmark/",
        r"^/api/scenarios$",
        r"^/api/plan$",
        r"^/api/repos(/|$)",
        r"^/api/explorations/[^/]+/handoff/",
        r"^/api/runs/[^/]+/(retest|cancel)$",
    )
]
_DENIED_POST = re.compile(r"^/api/runs/?$")


def route_denied(method: str, path: str) -> bool:
    if any(p.search(path) for p in _DENIED):
        return True
    return method.upper() == "POST" and bool(_DENIED_POST.search(path))


# ---------------------------------------------------------------------- sessions


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def code_id(code: str) -> str:
    """A short, non-reversible id of an invite code (so a session names which invite it came from without holding it)."""
    return hashlib.sha256(code.encode()).hexdigest()[:12]


def make_session(secret: str, code: str, days: float, now: float | None = None) -> str:
    payload = _b64(json.dumps({"c": code_id(code), "exp": int((now or time.time()) + days * 86400)},
                              separators=(",", ":")).encode())
    sig = _b64(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())
    return f"{payload}.{sig}"


def check_session(secret: str, token: str, codes: list[str], now: float | None = None) -> bool:
    """Valid signature, not expired, and its invite code is still listed (removing a code revokes its sessions)."""
    if not secret or not token or token.count(".") != 1:
        return False
    payload, sig = token.split(".")
    want = _b64(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, want):
        return False
    try:
        data = json.loads(_unb64(payload))
    except (ValueError, TypeError):
        return False
    if not isinstance(data, dict) or float(data.get("exp") or 0) < (now or time.time()):
        return False
    return any(hmac.compare_digest(str(data.get("c") or ""), code_id(c)) for c in codes)


def _norm(code: str) -> bytes:
    """Invite codes are shared by word of mouth: capitals and spaces do not matter ("Access Path 234!" = "accesspath234!")."""
    return "".join((code or "").split()).casefold().encode()


def code_matches(supplied: str, codes: list[str]) -> str | None:
    want = _norm(supplied)
    hit = None
    for c in codes:  # every code compared, constant time each
        if want and hmac.compare_digest(want, _norm(c)):
            hit = c
    return hit


class LoginLimiter:
    """At most LOGIN_MAX_FAILS failed codes per client address per LOGIN_WINDOW_S."""

    def __init__(self) -> None:
        self._fails: dict[str, list[float]] = {}

    def blocked(self, who: str, now: float | None = None) -> bool:
        now = now or time.time()
        recent = [t for t in self._fails.get(who, []) if now - t < LOGIN_WINDOW_S]
        self._fails[who] = recent
        if len(self._fails) > 5000:  # bounded memory
            self._fails = {k: v for k, v in self._fails.items() if v}
        return len(recent) >= LOGIN_MAX_FAILS

    def fail(self, who: str, now: float | None = None) -> None:
        self._fails.setdefault(who, []).append(now or time.time())

    def clear(self, who: str) -> None:
        self._fails.pop(who, None)


def client_address(headers: Any, peer: str | None) -> str:
    # Behind Render's proxy the peer is the proxy. The visitor's address comes from the edge's header, else the first
    # X-Forwarded-For entry. A spoofed header only lets someone choose their own bucket: the codes themselves are long
    # random strings (brute force is not the threat this limits), and nobody can lock a real visitor out.
    for h in ("cf-connecting-ip", "true-client-ip"):
        if headers.get(h):
            return str(headers.get(h)).strip()[:64]
    first = (headers.get("x-forwarded-for") or "").split(",")[0].strip()
    return first[:64] or peer or "unknown"


LOGIN_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AccessPath: sign in</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<style>
 body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f6f7f9;color:#1b1f24;margin:0;
   display:grid;min-height:100vh;place-items:center}}
 main{{background:#fff;border:1px solid #d6dae0;border-radius:12px;padding:32px;width:min(380px,90vw);box-sizing:border-box}}
 h1{{font-size:22px;margin:0 0 6px}} p{{margin:0 0 18px;color:#4a525c;line-height:1.45}}
 label{{display:block;font-weight:600;margin-bottom:6px}}
 input{{width:100%;box-sizing:border-box;font:inherit;padding:10px 12px;border:1px solid #8a929c;border-radius:8px}}
 button{{margin-top:14px;width:100%;font:inherit;font-weight:600;padding:10px;border:0;border-radius:8px;
   background:#1f5fd6;color:#fff;cursor:pointer}}
 input:focus-visible,button:focus-visible{{outline:3px solid #f5a623;outline-offset:2px}}
 .err{{color:#b3261e;font-weight:600}}
</style></head>
<body><main>
<h1>AccessPath</h1>
<p>This demo is invite-only. Enter the invite code you were given.</p>
{error}
<form method="post" action="/auth/login">
<label for="code">Invite code</label>
<input id="code" name="code" type="password" autocomplete="off" required autofocus {invalid}>
<button type="submit">Sign in</button>
</form>
</main></body></html>"""


def login_page(error: str = "") -> str:
    err = f'<p class="err" id="err" role="alert">{html.escape(error)}</p>' if error else ""
    return LOGIN_PAGE.format(error=err, invalid='aria-invalid="true" aria-describedby="err"' if error else "")


def new_secret() -> str:
    return secrets.token_urlsafe(32)


# ---------------------------------------------------------------------- public-URL policy


def _ip_public(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped is not None:
        a = a.ipv4_mapped
    return a.is_global and not a.is_multicast


async def resolves_public(host: str) -> bool:
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        return False
    return bool(infos) and all(_ip_public(str(i[4][0])) for i in infos)


def url_refusal(url: str, own_hosts: set[str] | None = None) -> str | None:
    """Why a public server will not open this URL (None: acceptable before DNS)."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return "That is not a valid web address."
    host = (parts.hostname or "").lower().rstrip(".")
    if parts.scheme not in {"http", "https"} or not host:
        return "Only http(s) web addresses can be tested."
    if parts.username or parts.password:
        return "Web addresses with a user name or password cannot be tested."
    if port not in (None, 80, 443):
        return "Only websites on the standard ports (80, 443) can be tested on this server."
    try:
        ipaddress.ip_address(host.strip("[]"))
        return "Give the website's name, not an IP address."
    except ValueError:
        pass
    if "." not in host or host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home",
                                                                  ".corp", ".intranet", ".arpa")):
        return "Only public websites can be tested on this server."
    if own_hosts and (host in own_hosts or host.endswith(".onrender.com") and host.split(".", 1)[0] in
                      {h.split(".", 1)[0] for h in own_hosts}):
        return "This server cannot test itself."
    return None


async def check_public_url(url: str, own_hosts: set[str] | None = None) -> str | None:
    why = url_refusal(url, own_hosts)
    if why:
        return why
    host = (urlsplit(url).hostname or "").lower()
    if not await resolves_public(host):
        return "This website's name does not resolve to a public internet address."
    return None


__all__ = ["route_denied", "make_session", "check_session", "code_matches", "LoginLimiter", "login_page",
           "url_refusal", "check_public_url", "resolves_public", "SESSION_COOKIE", "client_address", "new_secret"]
