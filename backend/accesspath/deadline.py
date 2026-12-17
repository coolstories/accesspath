"""Hard deadlines that a stuck page call cannot hold open.

asyncio.wait_for cancels its task at the deadline and then waits for the cancellation to finish. A coroutine that
does not finish cancelling (a browser call that never returns, cleanup that awaits a dead page) therefore holds
wait_for, and everything above it, forever. Live2 (Phase 8) hung for seven hours that way. `bounded` stops waiting
at the deadline whatever the task does: it requests cancellation and returns without waiting for it."""

from __future__ import annotations

import asyncio
import io
from typing import Any, Awaitable, TypeVar

T = TypeVar("T")


_ABANDONED: set[asyncio.Future[Any]] = set()


def abandoned() -> int:
    """How many stopped tasks never finished (asyncio.run's shutdown would wait for them forever)."""
    return sum(1 for t in _ABANDONED if not t.done())


class Stalled(Exception):
    """The awaited work did not finish by its deadline (it was asked to stop and was not waited for)."""

    def __init__(self, message: str, where: str = "") -> None:
        super().__init__(message)
        self.where = where  # the stuck work's stack at the deadline


def _stack(task: asyncio.Future[Any]) -> str:
    """The task's await chain, innermost last: every coroutine it is suspended in, down to the call that waits
    (Task.print_stack shows only the outermost frame of a suspended task)."""
    out = io.StringIO()
    coro: Any = getattr(task, "get_coro", lambda: None)()
    for _ in range(60):
        if coro is None:
            break
        frame = getattr(coro, "cr_frame", None) or getattr(coro, "gi_frame", None) or getattr(coro, "ag_frame", None)
        name = getattr(coro, "__qualname__", type(coro).__name__)
        if frame is not None:
            out.write(f"  {frame.f_code.co_filename}:{frame.f_lineno} in {name}\n")
        else:
            out.write(f"  {name!r}\n")
        coro = getattr(coro, "cr_await", None) or getattr(coro, "gi_yieldfrom", None) or getattr(coro, "ag_await", None)
    return out.getvalue()


async def bounded(aw: Awaitable[T], timeout: float, *, grace: float = 2.0) -> T:
    """Await `aw` for at most `timeout` seconds; raise Stalled after it (plus a short grace for a clean cancel).

    Exceptions from `aw` (including CancelledError of the caller) propagate as usual."""
    task = asyncio.ensure_future(aw)
    try:
        done, _ = await asyncio.wait({task}, timeout=max(0.0, timeout))
    except asyncio.CancelledError:
        task.cancel()
        raise
    if task in done:
        return task.result()
    where = _stack(task) + "\n" + pending_stacks()  # where the work is stuck, before the cancel unwinds it
    task.cancel()
    # A task that honours the cancel gets a moment to finish its cleanup; one that does not is left behind.
    await asyncio.wait({task}, timeout=grace)
    if not task.done():
        _ABANDONED.add(task)
        task.add_done_callback(_ABANDONED.discard)
        task.add_done_callback(_consume)
    elif not task.cancelled() and task.exception() is None:
        return task.result()  # it finished in the grace period after all
    raise Stalled(f"did not finish in {timeout:.0f} s", where)


def _consume(task: asyncio.Future[Any]) -> None:
    if not task.cancelled():
        task.exception()  # retrieve it, so a late failure of an abandoned task is not reported as unhandled


def pending_stacks(limit: int = 40) -> str:
    """Where every pending task of the running loop is waiting (for a stall report)."""
    out = io.StringIO()
    tasks = [t for t in asyncio.all_tasks() if not t.done() and t is not asyncio.current_task()]
    for t in tasks[:limit]:
        out.write(f"--- {t.get_name()} {getattr(t.get_coro(), '__qualname__', '')}\n")
        out.write(_stack(t))
    return out.getvalue()


__all__ = ["bounded", "Stalled", "pending_stacks", "abandoned"]
