"""Polite page loads on live sites (Phase 8g).

live7: after the crawl, every task run on docs.acquia.com was answered HTTP 429 ("Access denied", rate limited) and
every one on www.abs.gov.au HTTP 403: the engine's own burst of fresh page loads (parallel task runs each loading the
start page) set off the sites' rate limits. A person loads a page at a time. So, on live sites:

- page loads (top-level navigations) to one host are spaced at least MIN_INTERVAL_S apart, across the whole engine
  (crawler, agents, outcome learning, the AI operators);
- a host that answers 429 or 503 gets the pause it asks for (Retry-After, capped at MAX_PAUSE_S; else
  DEFAULT_PAUSE_S) before the next load from anywhere in the engine, and from then on loads to it are spaced wider;
- the caller retries such a load at most twice.

This is waiting, not evasion: nothing about the browser is disguised, and a bot-protection challenge is never retried
(it is reported as coverage, as before). Subresources are not paced (they are the page's own).

Parallel runs (perf P-WS2): on live sites, at most MAX_CONTEXTS_PER_HOST browser contexts per host are open at once
for the runs that take a slot (`context_slots`), across the whole process (every audit shares one count). A
differential run takes two (its mouse and keyboard users run side by side), a single-agent run one. Slots are granted
first come, first served, and a caller never asks for more while holding some (so they cannot deadlock).
"""

from __future__ import annotations

import asyncio
import time
from collections import deque
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator
from urllib.parse import urlsplit

from accesspath.profiling import PACING, op as _prof_op

MIN_INTERVAL_S = 1.0
SLOW_INTERVAL_S = 4.0  # after a host has rate-limited this run
DEFAULT_PAUSE_S = 20.0
MAX_PAUSE_S = 60.0
THROTTLE_STATUSES = (429, 503)
# Four: two differentials (two contexts each) side by side. With three, a second differential always waited for the
# first to end, so the tests ran one at a time (wmata.com 2026-12-17: 8 keyboard runs back to back, 380 s). Page loads
# stay spaced as above, whatever the number of contexts.
MAX_CONTEXTS_PER_HOST = 4


class HostPacer:
    def __init__(self) -> None:
        self._locks: dict[str, asyncio.Lock] = {}
        self._next: dict[str, float] = {}
        self._slow: set[str] = set()

    @staticmethod
    def host(url: str) -> str:
        return (urlsplit(url).hostname or "").lower()

    async def wait(self, url: str) -> None:
        """Wait for this host's turn, then take it."""
        host = self.host(url)
        if not host:
            return
        with _prof_op(PACING, f"pacer {host}"):  # the profile reports pacing apart from page loads
            lock = self._locks.setdefault(host, asyncio.Lock())
            async with lock:
                now = time.monotonic()
                at = self._next.get(host, 0.0)
                if at > now:
                    await asyncio.sleep(at - now)
                gap = SLOW_INTERVAL_S if host in self._slow else MIN_INTERVAL_S
                self._next[host] = time.monotonic() + gap

    def throttled(self, url: str, retry_after: str | None) -> float:
        """The host asked us to slow down: pause it, and space its loads wider from now on. Returns the pause."""
        host = self.host(url)
        pause = DEFAULT_PAUSE_S
        try:
            if retry_after is not None and retry_after.strip().isdigit():
                pause = float(retry_after.strip())
        except ValueError:
            pass
        pause = max(2.0, min(MAX_PAUSE_S, pause))
        self._slow.add(host)
        self._next[host] = max(self._next.get(host, 0.0), time.monotonic() + pause)
        return pause


_PACER = HostPacer()


def pacer() -> HostPacer:
    return _PACER


class HostSlots:
    """Concurrent browser contexts per host (weighted, first come first served).

    A request for n slots waits until n are free AND every earlier request has been served (a two-context differential
    is never overtaken for ever by single runs). A waiter that is cancelled leaves the queue; slots granted to a waiter
    cancelled before it resumed are given back."""

    def __init__(self, limit: int = MAX_CONTEXTS_PER_HOST) -> None:
        self.limit = limit
        self._used: dict[str, int] = {}
        self._queues: dict[str, deque[tuple[int, asyncio.Future[None]]]] = {}
        self.peak: dict[str, int] = {}  # the most contexts held at once per host (tests and the profile read it)

    def used(self, host: str) -> int:
        return self._used.get(host, 0)

    def _take(self, host: str, n: int) -> None:
        self._used[host] = self._used.get(host, 0) + n
        self.peak[host] = max(self.peak.get(host, 0), self._used[host])

    def _wake(self, host: str) -> None:
        q = self._queues.get(host)
        while q:
            n, fut = q[0]
            if fut.done():  # cancelled while waiting
                q.popleft()
                continue
            if self._used.get(host, 0) + n > self.limit:
                break
            q.popleft()
            self._take(host, n)
            fut.set_result(None)

    def _release(self, host: str, n: int) -> None:
        self._used[host] = max(0, self._used.get(host, 0) - n)
        self._wake(host)

    async def acquire(self, host: str, n: int) -> int:
        n = max(1, min(n, self.limit))
        q = self._queues.setdefault(host, deque())
        if not any(not f.done() for _, f in q) and self._used.get(host, 0) + n <= self.limit:
            self._take(host, n)
            return n
        fut: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        entry = (n, fut)
        q.append(entry)
        try:
            await fut
        except BaseException:
            if fut.done() and not fut.cancelled():
                self._release(host, n)  # granted, but the waiter was cancelled before it resumed
            else:
                fut.cancel()
                try:
                    q.remove(entry)
                except ValueError:
                    pass
                self._wake(host)  # it may have been the head holding others back
            raise
        return n

    @asynccontextmanager
    async def hold(self, url: str, n: int = 1) -> AsyncIterator[None]:
        host = HostPacer.host(url)
        if not host:
            yield
            return
        got = await self.acquire(host, n)
        try:
            yield
        finally:
            self._release(host, got)


_SLOTS = HostSlots()


def host_slots() -> HostSlots:
    return _SLOTS


@asynccontextmanager
async def context_slots(url: str, n: int = 1) -> AsyncIterator[None]:
    """Hold n of the host's browser-context slots on live sites for the duration of the block (off live sites: no
    limit). Never nest: take what a step needs at once, release it, then ask again."""
    from accesspath.config import get_settings

    if not get_settings().live:
        yield
        return
    async with _SLOTS.hold(url, n):
        yield


async def paced_goto(page: Any, url: str, **kwargs: Any) -> Any:
    """page.goto, after this host's turn on live sites; a 429/503 answer pauses the host (see HostPacer), is retried
    at most twice, and is returned as is when the host still refuses. Off live sites: page.goto."""
    from accesspath.config import get_settings

    if not get_settings().live:
        return await page.goto(url, **kwargs)
    resp = None
    for attempt in range(3):
        await _PACER.wait(url)
        resp = await page.goto(url, **kwargs)
        if resp is None or resp.status not in THROTTLE_STATUSES:
            return resp
        try:
            retry_after = (await resp.all_headers()).get("retry-after")
        except Exception:
            retry_after = None
        _PACER.throttled(url, retry_after)
        if attempt == 2:
            break
    return resp
