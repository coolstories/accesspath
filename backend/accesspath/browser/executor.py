"""The action executor: the single choke point between agents and browser input.

Agents never receive a Playwright Page. They receive an ActionGateway whose only
capability is `act(action)`, which forwards to ActionExecutor.execute(). Every action is

1. parsed against the Action schema (unknown kinds and extra fields are rejected),
2. checked against the session's InteractionPolicy,
3. checked against cancellation, the run deadline and the loop guard,
4. only then dispatched to page.keyboard / page.mouse.

Denied actions are recorded in the trace and raise; they never reach the browser.
"""

from __future__ import annotations

import asyncio
import time
from collections import Counter
from typing import Any, Awaitable, Callable

from pydantic import TypeAdapter, ValidationError

from accesspath.deadline import bounded
from accesspath.browser.policy import InteractionPolicy, PolicyViolation
from accesspath.models import (
    Action,
    ActionRecord,
    MouseClick,
    MouseMove,
    MouseDrag,
    PressKey,
    RunTrace,
    Scroll,
    TypeText,
    Wait,
)

_ACTION_ADAPTER: TypeAdapter[Any] = TypeAdapter(Action)



CONTEXT_MENU_KEYS = frozenset({"Shift+F10", "ContextMenu"})

# Desktop browsers answer Shift+F10 and the ContextMenu key with a `contextmenu` event on the focused element (unless the
# page cancelled the keydown); headless Chromium sends only the key events. This restores the browser's own behaviour,
# for the keyboard user only through this key, never as a page-specific action.
_CONTEXT_MENU_JS = """(phase) => {
  if (phase === 'arm') {
    window.__apCtx = { prevented: false };
    addEventListener('keydown', (e) => { if (window.__apCtx) window.__apCtx.prevented = e.defaultPrevented; },
                     { once: true });
    return null;
  }
  const st = window.__apCtx; window.__apCtx = null;
  if (st && st.prevented) return 'prevented';
  const el = document.activeElement && document.activeElement !== document.body ? document.activeElement : document.body;
  const r = el.getBoundingClientRect();
  el.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, composed: true, button: 0,
    clientX: r.left + Math.min(r.width / 2, 20), clientY: r.top + Math.min(r.height / 2, 12) }));
  return 'dispatched';
}"""


async def _context_menu_key(page: Any, key: str) -> None:
    await page.evaluate(_CONTEXT_MENU_JS, "arm")
    await page.keyboard.press(key)
    await page.evaluate(_CONTEXT_MENU_JS, "fire")


FOCUS_PROBE_S = 5.0  # how long reading where focus went may take before focus counts as unknown

class InvalidAction(Exception):
    pass


class RunCancelled(Exception):
    pass


class DeadlineExceeded(Exception):
    pass


class LoopDetected(Exception):
    pass


class CancelToken:
    def __init__(self) -> None:
        self._event = asyncio.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()


EventSink = Callable[[str, dict[str, Any]], Awaitable[None] | None]


class ActionExecutor:
    # A (action, focus, url) triple repeated this many times inside one step is treated as a loop.
    LOOP_LIMIT = 40

    def __init__(
        self,
        page: Any,
        policy: InteractionPolicy,
        trace: RunTrace,
        *,
        cancel: CancelToken | None = None,
        deadline: float | None = None,
        t0: float | None = None,
        on_action: Callable[[ActionRecord], Awaitable[None]] | None = None,
        focus_probe: Callable[[], Awaitable[tuple[str, str]]] | None = None,
        on_input: Callable[[Any], None] | None = None,
    ) -> None:
        self._page = page
        # Called with each validated action just before it is dispatched (live-site mode marks activations with it:
        # only a request sent right after a click or Enter/Space is taken as a submission the person made).
        self._on_input = on_input
        self.policy = policy
        self.trace = trace
        self.cancel = cancel or CancelToken()
        self.deadline = deadline
        self.t0 = t0 or time.monotonic()
        self._seq = 0
        self._on_action = on_action
        self._focus_probe = focus_probe
        self.step_index: int | None = None
        self._loop_counter: Counter[tuple[str, str, str]] = Counter()

    def begin_step(self, index: int | None) -> None:
        self.step_index = index
        self._loop_counter.clear()

    def now(self) -> float:
        return round(time.monotonic() - self.t0, 4)

    def _record(self, action: dict[str, Any], allowed: bool, reason: str | None, duration_ms: float = 0.0,
                focus_after: str | None = None, url_after: str | None = None,
                focus_label: str | None = None) -> ActionRecord:
        self._seq += 1
        rec = ActionRecord(
            seq=self._seq,
            t=self.now(),
            action=action,
            allowed=allowed,
            denied_reason=reason,
            duration_ms=round(duration_ms, 2),
            step_index=self.step_index,
            focus_after=focus_after,
            focus_label=focus_label,
            url_after=url_after,
        )
        if allowed:
            self.trace.actions.append(rec)
        else:
            self.trace.denials.append(rec)
        return rec

    def parse(self, action: Any) -> Any:
        if isinstance(action, (PressKey, TypeText, MouseClick, MouseMove, MouseDrag, Scroll, Wait)):
            return action
        try:
            return _ACTION_ADAPTER.validate_python(action)
        except ValidationError as exc:
            raw = action if isinstance(action, dict) else {"repr": repr(action)[:200]}
            self._record(dict(raw), False, f"invalid action schema: {exc.errors()[0].get('msg', 'invalid')}")
            raise InvalidAction(str(exc)) from exc

    async def execute(self, action: Any) -> ActionRecord:
        parsed = self.parse(action)
        payload = parsed.model_dump()
        if self.cancel.cancelled:
            self._record(payload, False, "run cancelled")
            raise RunCancelled()
        if self.deadline is not None and time.monotonic() > self.deadline:
            self._record(payload, False, "run deadline exceeded")
            raise DeadlineExceeded()
        try:
            self.policy.check(parsed)
        except PolicyViolation as exc:
            self._record(payload, False, exc.reason)
            raise

        started = time.monotonic()
        page = self._page
        if self._on_input is not None:
            self._on_input(parsed)
        if isinstance(parsed, PressKey):
            if parsed.key in CONTEXT_MENU_KEYS:
                await _context_menu_key(page, parsed.key)
            else:
                await page.keyboard.press(" " if parsed.key == "Space" else parsed.key)
        elif isinstance(parsed, TypeText):
            await page.keyboard.type(parsed.text, delay=5)
        elif isinstance(parsed, MouseClick):
            await page.mouse.click(parsed.x, parsed.y, button=parsed.button, click_count=parsed.click_count)
        elif isinstance(parsed, MouseMove):
            await page.mouse.move(parsed.x, parsed.y, steps=parsed.steps)
        elif isinstance(parsed, MouseDrag):
            await page.mouse.move(parsed.x1, parsed.y1)
            await page.mouse.down()
            if parsed.hold_ms:
                await asyncio.sleep(parsed.hold_ms / 1000)
            steps = parsed.steps
            for i in range(1, steps + 1):
                await page.mouse.move(
                    parsed.x1 + (parsed.x2 - parsed.x1) * i / steps,
                    parsed.y1 + (parsed.y2 - parsed.y1) * i / steps,
                )
                if parsed.hold_ms:
                    await asyncio.sleep(0.02)
            if parsed.hold_ms:
                await asyncio.sleep(0.1)
            await page.mouse.up()
        elif isinstance(parsed, Scroll):
            await page.mouse.wheel(0, parsed.dy)
        elif isinstance(parsed, Wait):
            await asyncio.sleep(parsed.ms / 1000)
        duration = (time.monotonic() - started) * 1000

        focus_after = focus_label = None
        if self._focus_probe is not None and not isinstance(parsed, Wait):
            try:
                # Bounded: a page script call made while a click turns into a download never returns (Phase 8: the
                # live2 crawl of gutenberg.org hung seven hours here). Focus is then unknown, as while navigating.
                focus_after, focus_label = await bounded(self._focus_probe(), FOCUS_PROBE_S)
            except Exception:  # page navigating or stuck; focus unknown
                focus_after = None
        url_after = page.url
        rec = self._record(payload, True, None, duration, focus_after, url_after, focus_label)

        if not isinstance(parsed, Wait):
            key = (repr(sorted(payload.items())), focus_after or "", url_after)
            self._loop_counter[key] += 1
            if self._loop_counter[key] > self.LOOP_LIMIT:
                raise LoopDetected(f"action {payload} repeated {self.LOOP_LIMIT} times with no state change")
        if self._on_action is not None:
            await self._on_action(rec)
        return rec


class ActionGateway:
    """The only input capability handed to an agent."""

    __slots__ = ("_execute", "policy_name")

    def __init__(self, executor: ActionExecutor) -> None:
        self._execute = executor.execute
        self.policy_name = executor.policy.name

    async def act(self, action: Any) -> ActionRecord:
        return await self._execute(action)
