"""Optional remote browser provider: Notte-hosted Chromium over CDP (ACCESSPATH_BROWSER_PROVIDER=notte).

Local Playwright Chromium stays the default. A Notte session replaces only where the browser runs: every guard, policy,
probe and check of the engine is applied to it exactly as to a local context (browser/session.py).

Fidelity and privacy settings (user's decision, 2026-12-09): each session is started with residential proxies, CAPTCHA
solving, ad blocking, session recording and session logging OFF, and JavaScript dialogs handed to our own handler, so
the mouse and keyboard runs see the same, unaltered page and no recording or log of the test is kept by the provider.
The settings Notte echoes back (proxies, solve_captchas, record_session, log_session) are verified after start; a
session that does not report each of them explicitly off is stopped and refused. block_ads and dialog_policy are sent
but not echoed by the API, so they cannot be verified.

The API key is read from the environment (NOTTE_API_KEY) at call time and is never logged or stored."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import httpx

from accesspath.browser.session import VIEWPORT

# Sent with every session start.
SAFE_OPTIONS: dict[str, Any] = {
    "proxies": False,           # no residential proxy (and no proxy charges)
    "solve_captchas": False,    # a bot challenge is never solved: it is recorded as bot protection
    "block_ads": False,         # the page as visitors get it
    "record_session": False,    # no replay video kept by the provider
    "log_session": False,       # no step / CDP / network logs kept by the provider
    "dialog_policy": "client",  # dialogs reach the engine's own handler
    "browser_type": "chromium",
    "viewport_width": VIEWPORT["width"],
    "viewport_height": VIEWPORT["height"],
    "max_duration_minutes": 15,  # the free plan's ceiling; a run never needs longer
    "idle_timeout_minutes": 5,
}
# Echoed back by GET /sessions/{id}: each must be explicitly false.
VERIFIED_OFF = ("proxies", "solve_captchas", "record_session", "log_session")


class ProviderRefused(RuntimeError):
    pass


def _base() -> str:
    url = os.environ.get("NOTTE_API_URL", "https://api.notte.cc").rstrip("/")
    if not url.startswith("https://"):
        raise ProviderRefused("NOTTE_API_URL must be an https URL")
    return url


def _headers() -> dict[str, str]:
    key = os.environ.get("NOTTE_API_KEY", "")
    if not key:
        raise ProviderRefused("NOTTE_API_KEY is not set")
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "x-notte-request-origin": os.environ.get("NOTTE_REQUEST_ORIGIN", "accesspath")}


def check_settings(status: dict[str, Any]) -> list[str]:
    """The fidelity/privacy settings a session reports as not off (empty: all verified off)."""
    bad = [k for k in VERIFIED_OFF if status.get(k) is not False]
    if status.get("secret_proxy"):
        bad.append("secret_proxy")
    if status.get("started_without_proxy"):
        bad.append("started_without_proxy")  # it had asked for a proxy
    return bad


@dataclass
class NotteSession:
    session_id: str = ""
    cdp_url: str = ""
    status: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    @classmethod
    async def start(cls, client: httpx.AsyncClient | None = None) -> "NotteSession":
        own = client is None
        client = client or httpx.AsyncClient(timeout=60.0)
        s = cls()
        try:
            r = await client.post(f"{_base()}/sessions/start", headers=_headers(), json=SAFE_OPTIONS)
            if r.status_code >= 400:
                raise ProviderRefused(f"session start refused: HTTP {r.status_code} {r.text[:200]}")
            data = r.json()
            s.session_id, s.cdp_url = str(data.get("session_id") or ""), str(data.get("cdp_url") or "")
            if not s.session_id or not s.cdp_url:
                raise ProviderRefused("session start returned no session id or CDP URL")
            st = await client.get(f"{_base()}/sessions/{s.session_id}", headers=_headers())
            s.status = st.json() if st.status_code < 400 else {}
            s.warnings = [str(w)[:200] for w in (s.status.get("warnings") or data.get("warnings") or [])]
            bad = check_settings(s.status)
            if bad:
                raise ProviderRefused("session does not report these settings off: " + ", ".join(bad))
            return s
        except Exception:
            if s.session_id:
                await s.stop(client)
            raise
        finally:
            if own:
                await client.aclose()

    async def stop(self, client: httpx.AsyncClient | None = None) -> None:
        if not self.session_id:
            return
        own = client is None
        client = client or httpx.AsyncClient(timeout=60.0)
        try:
            await client.delete(f"{_base()}/sessions/{self.session_id}/stop", headers=_headers(),
                                params={"close_reason": "manual"})
        except Exception:
            pass  # the session's own idle timeout (5 min) ends it
        finally:
            if own:
                await client.aclose()


# A pre-made remote context cannot be created with service_workers="block" (the local default). Measured with
# Playwright 1.58 over CDP (tests/test_browser_provider.py): the context-level route does see a service worker's own
# requests (request.service_worker set) and the guard decides them like any other. Two more layers make the remote
# page match the local one, both before any page script runs: (1) registration is refused in every frame, so no worker
# ever exists (as with service_workers="block"); (2) the page's requests bypass any worker (Network.setBypassServiceWorker).
NO_SERVICE_WORKER_JS = r"""
(() => {
  try {
    const sw = navigator.serviceWorker;
    if (!sw) return;
    const refuse = () => Promise.reject(new DOMException('service workers are disabled for this test', 'SecurityError'));
    Object.defineProperty(sw, 'register', {value: refuse, configurable: false, writable: false});
    if (sw.getRegistrations) sw.getRegistrations().then(rs => rs.forEach(r => r.unregister())).catch(() => {});
  } catch (e) {}
})();
"""


async def harden_page(browser: Any, context: Any, page: Any) -> None:
    """What new_context() options do locally, applied to a pre-made remote context through CDP."""
    cdp = await context.new_cdp_session(page)
    await cdp.send("Network.enable")
    await cdp.send("Network.setBypassServiceWorker", {"bypass": True})
    await cdp.send("Emulation.setTimezoneOverride", {"timezoneId": "UTC"})
    try:
        await cdp.send("Emulation.setLocaleOverride", {"locale": "en-US"})
    except Exception:
        pass  # not supported by every Chromium build; the locale then follows the remote browser
    await page.emulate_media(reduced_motion="reduce")
    await page.set_viewport_size(dict(VIEWPORT))
    try:
        bcdp = await browser.new_browser_cdp_session()
        await bcdp.send("Browser.setDownloadBehavior", {"behavior": "deny"})
    except Exception:
        pass


async def open_remote(provider: str | None = None) -> tuple["NotteSession | None", str]:
    """The CDP endpoint of the configured remote provider: (session to stop afterwards, or None; CDP URL).

    notte: a new Notte session with SAFE_OPTIONS, verified. cdp: ACCESSPATH_CDP_URL, a browser started with remote
    debugging on this machine (used to test the remote-context path without renting one); loopback only."""
    from urllib.parse import urlsplit

    from accesspath.config import get_settings

    import asyncio

    provider = (provider or get_settings().browser_provider).strip().lower()
    if provider == "notte":
        for attempt in range(6):
            try:
                s = await NotteSession.start()
                return s, s.cdp_url
            except ProviderRefused as exc:
                # HTTP 429: the plan's concurrent sessions are in use (or the start rate is exceeded): wait and retry.
                if "HTTP 429" not in str(exc) or attempt == 5:
                    raise
                await asyncio.sleep(2.0 * (attempt + 1))
    if provider == "cdp":
        url = os.environ.get("ACCESSPATH_CDP_URL", "")
        if (urlsplit(url).hostname or "") not in {"127.0.0.1", "localhost", "::1"}:
            raise ProviderRefused("ACCESSPATH_CDP_URL must point to a browser on this machine (loopback)")
        return None, url
    raise ProviderRefused(f"unknown browser provider {provider!r} (local, notte, cdp)")


__all__ = ["open_remote", "NotteSession", "SAFE_OPTIONS", "VERIFIED_OFF", "ProviderRefused", "check_settings", "harden_page",
           "NO_SERVICE_WORKER_JS"]
