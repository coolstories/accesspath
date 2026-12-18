"""Send the observation library to a page once per document, not with every call.

Every observation script is `wrap(body)`: the whole 60 KB library (scripts.LIB) followed by a few lines that use it.
Sent whole with each `evaluate`, an audit uploads it some 12,000 times; on a remote browser (Notte, over CDP) each of
those calls paid ~50-100 ms for the upload and the compile (profile of a wmata.com audit, 2026-12-17: DOM extraction
48 % of the wall time).

Here the library is evaluated once per frame document into a handle that only this process holds (it is not put on
`window`, so the page cannot reach or alter it, as before), and each call sends only its body, run as
`(__AP, arg) => { __AP._reset(); body }`. `_reset` clears the library's one cache (the CSS hover rules) first, so every
call starts from the same state as a freshly evaluated library: results are the same as the whole-script call.

A handle never outlives its document: it is dropped at every navigation of its frame, and each call also returns the
address of the document it ran in; when that is not the frame's current address (a navigation still on its way), or
the handle's document is gone, the call runs the original whole script, exactly as before, and the next call makes a
new handle. Any other error (the script's own) is raised unchanged.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from accesspath.browser.scripts import LIB

_PREFIX = "(arg) => { " + LIB + "\n "
_SUFFIX = " }"
_FACTORY = "() => { " + LIB + "\n return __AP; }"
_ATTR = "_ap_lib_handle"
# The handle's document is gone (navigation, frame detached, context closed): fall back to the whole script.
_GONE = ("context was destroyed", "jshandle is disposed", "cannot find context", "execution context",
         "target closed", "has been closed", "frame was detached", "object reference chain", "no object with given id",
         "could not find object")


def _numbers(d: dict[str, Any]) -> Any:
    if len(d) == 1 and "__apNum" in d:
        return float(d["__apNum"])  # "NaN", "Infinity", "-Infinity"
    return d


def is_library_script(expression: Any) -> bool:
    return isinstance(expression, str) and expression.startswith(_PREFIX) and expression.endswith(_SUFFIX)


def _gone(exc: BaseException) -> bool:
    msg = str(exc).lower()
    return any(m in msg for m in _GONE)


async def _handle(frame: Any, original_handle: Any) -> Any:
    fut = getattr(frame, _ATTR, None)
    if fut is None:
        fut = asyncio.ensure_future(original_handle(frame, _FACTORY))
        # Read its outcome even when every caller has moved on (a navigation): no "exception never retrieved".
        fut.add_done_callback(lambda f: f.cancelled() or f.exception())
        setattr(frame, _ATTR, fut)
    try:
        return await asyncio.shield(fut)
    except BaseException:
        if getattr(frame, _ATTR, None) is fut:
            setattr(frame, _ATTR, None)
        raise


def install() -> None:
    """Patch Playwright's Frame.evaluate (Page.evaluate goes through it) once per process."""
    from playwright._impl._frame import Frame

    if getattr(Frame.evaluate, "_ap_evalcache", False):
        return
    original = Frame.evaluate
    original_handle = Frame.evaluate_handle

    async def evaluate(self: Any, expression: str, arg: Any = None) -> Any:
        if not is_library_script(expression):
            return await original(self, expression, arg)
        body = expression[len(_PREFIX):-len(_SUFFIX)]
        try:
            lib = await _handle(self, original_handle)
            # The result comes back as one JSON string (parsed in C here), not as Playwright's typed value tree that
            # its client walks value by value: a page's controls are ~125 KB of it. undefined is kept as null and
            # NaN / Infinity as numbers, as Playwright returns them.
            href, text = await lib.evaluate(
                "async (__AP, arg) => { __AP._reset(); const v = await (() => { " + body + " })(); return [location.href, "
                "JSON.stringify({v}, (k, x) => x === undefined ? null : (typeof x === 'number' && !Number.isFinite(x)"
                " ? {__apNum: String(x)} : x))]; }", arg)
            if href == self.url:
                return json.loads(text, object_hook=_numbers)["v"]
            setattr(self, _ATTR, None)  # not the frame's current document: run as before
        except Exception as exc:
            if not _gone(exc):
                raise
            setattr(self, _ATTR, None)
        return await original(self, expression, arg)

    original_navigated = Frame._on_frame_navigated

    def on_navigated(self: Any, event: Any) -> None:
        setattr(self, _ATTR, None)  # a handle belongs to the document it was made in
        original_navigated(self, event)

    evaluate._ap_evalcache = True  # type: ignore[attr-defined]
    Frame.evaluate = evaluate  # type: ignore[method-assign]
    Frame._on_frame_navigated = on_navigated  # type: ignore[method-assign]
