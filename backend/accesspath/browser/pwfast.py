"""Cheaper bookkeeping in Playwright's Python client: the same call information, without reading source files.

Every Playwright call records where it was made (playwright/_impl/_connection.py): `inspect.stack(0)` per API call,
which resolves each frame's source file (an os.stat per frame) all the way down the asyncio stack, and
`traceback.extract_stack(limit=10)` per protocol message, which reads source lines. A CPU profile of a wmata.com crawl
(2026-12-17) found ~25 % of the server's Python CPU there; on a 0.1-CPU host (Render's free plan) that is minutes of
an audit.

Here the connection module gets the same frames, built from the frame objects directly: file name, line number,
function and frame, as `inspect.FrameInfo`; and stack summaries whose source lines are read only if an error is ever
formatted. Playwright derives the same API names and locations from them; nothing it sends or does changes.
"""

from __future__ import annotations

import inspect as _inspect
import sys
import traceback as _traceback
import types
from typing import Any


def _stack(context: int = 1) -> list[_inspect.FrameInfo]:
    out = []
    f = sys._getframe(1)
    while f is not None:
        code = f.f_code
        out.append(_inspect.FrameInfo(f, code.co_filename, f.f_lineno, code.co_name, None, None))
        f = f.f_back
    return out


def _extract_stack(f: Any = None, limit: int | None = None) -> _traceback.StackSummary:
    if f is None:
        f = sys._getframe(1)
    stack = _traceback.StackSummary.extract(_traceback.walk_stack(f), limit=limit, lookup_lines=False)
    stack.reverse()  # oldest first, as traceback.extract_stack returns it
    return stack


def _shim(real: types.ModuleType, **overrides: Any) -> types.ModuleType:
    mod = types.ModuleType(real.__name__)
    mod.__dict__.update(real.__dict__)
    mod.__dict__.update(overrides)
    return mod


def install() -> None:
    from playwright._impl import _connection

    if getattr(_connection, "_ap_pwfast", False):
        return
    _connection.inspect = _shim(_inspect, stack=_stack)  # type: ignore[attr-defined]
    _connection.traceback = _shim(_traceback, extract_stack=_extract_stack)  # type: ignore[attr-defined]
    _connection._ap_pwfast = True  # type: ignore[attr-defined]
