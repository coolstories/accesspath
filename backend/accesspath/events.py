"""In-process event bus for live run updates (consumed over Server-Sent Events)."""

from __future__ import annotations

import asyncio
import time
from typing import Any, AsyncIterator

MAX_HISTORY = 20000


class RunEvents:
    def __init__(self) -> None:
        self.history: list[dict[str, Any]] = []
        self._subscribers: set[asyncio.Queue[dict[str, Any] | None]] = set()
        self.closed = False
        self._seq = 0

    async def publish(self, kind: str, data: dict[str, Any]) -> None:
        self._seq += 1
        event = {"seq": self._seq, "t": time.time(), "kind": kind, "data": data}
        if len(self.history) < MAX_HISTORY:
            self.history.append(event)
        for q in list(self._subscribers):
            q.put_nowait(event)

    def close(self) -> None:
        self.closed = True
        for q in list(self._subscribers):
            q.put_nowait(None)

    async def subscribe(self, after: int = 0) -> AsyncIterator[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        self._subscribers.add(q)
        try:
            for ev in list(self.history):
                if ev["seq"] > after:
                    yield ev
            if self.closed:
                return
            while True:
                ev = await q.get()
                if ev is None:
                    return
                if ev["seq"] > after:
                    yield ev
        finally:
            self._subscribers.discard(q)
