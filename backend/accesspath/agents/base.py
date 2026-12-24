"""Shared agent machinery: step loop, bounded retries, timeouts, frames, interruption handling.

An agent holds an ActionGateway (input) and an Observer (read-only perception). It has no
reference to the Playwright page, the evaluator, the verifier, or ground truth.
"""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

from accesspath.browser.executor import (
    ActionGateway,
    DeadlineExceeded,
    InvalidAction,
    LoopDetected,
    RunCancelled,
)
from accesspath.browser.observer import Observer
from accesspath.browser.policy import PolicyViolation
from accesspath.models import (
    AgentMode,
    ElementDescriptor,
    FailureKind,
    FocusEvent,
    Frame,
    MouseClick,
    MouseMove,
    PressKey,
    RunTrace,
    StepResult,
    TaskDefinition,
    TaskStep,
    TypeText,
    Wait,
)
from accesspath.targeting import EXACT, MATCH, label_norm, rank

# Generic vocabulary for dismissing interruptions (cookie banners, promos). Used identically by
# both agents; it is not tuned to any benchmark page.
DISMISS_WORDS = (
    "accept all",
    "accept",
    "i agree",
    "agree",
    "allow all",
    "got it",
    "ok",
    "okay",
    "continue",
    "close",
    "dismiss",
    "no thanks",
)


def dismiss_controls(dialog: dict[str, Any]) -> list[ElementDescriptor]:
    """The controls of an interrupting dialog or overlay that dismiss it, best first (DISMISS_WORDS order). Shared by
    the agents and the crawler, so both clear the same interruptions the same way."""
    controls = [ElementDescriptor.model_validate(c) for c in dialog.get("controls", [])]
    out: list[tuple[int, ElementDescriptor]] = []
    for c in controls:
        i = dismiss_rank(c.name or c.text or c.title)
        if i is not None:
            out.append((i, c))
    out.sort(key=lambda t: t[0])
    return [c for _, c in out]


def dismiss_rank(name: str | None) -> int | None:
    """Where a control's name stands in DISMISS_WORDS (lower is better), or None when it is no dismissal."""
    label = label_norm(name)
    for i, word in enumerate(DISMISS_WORDS):
        if label == word or label.startswith(word + " ") or (word == "close" and "close" in label.split()):
            return i
    return None


def frame_dismissal(controls: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The best dismissal among a frame layer's controls ({name, x, y, w, h}), or None."""
    ranked = sorted(((dismiss_rank(c.get("name")), n, c) for n, c in enumerate(controls)), key=lambda t: (t[0] is None, t[0] or 0, t[1]))
    return ranked[0][2] if ranked and ranked[0][0] is not None else None


_FITS = {
    "set_range": lambda c: c.role in {"slider", "spinbutton", "scrollbar"} or (c.tag == "input" and c.type in {"range", "number"}),
    "fill": lambda c: bool(c.editable) or c.tag in {"input", "textarea"} or c.role in {"textbox", "searchbox", "combobox", "spinbutton"},
    "select": lambda c: c.tag == "select" or c.role in {"combobox", "listbox"},
    "check": lambda c: c.role in {"checkbox", "switch", "menuitemcheckbox"} or (c.tag == "input" and c.type == "checkbox"),
    "set_date": lambda c: c.tag == "input" or c.role in {"textbox", "combobox", "grid"},
}


def fits_action(action: str, c: Any) -> bool:
    """Whether control `c` can take a value-setting step of this kind (False for kinds with no constraint)."""
    f = _FITS.get(action)
    return bool(f and f(c))


_CLOCK = re.compile(r"^\s*(\d{1,2}):(\d{2})(?::\d{2})?\s*$")
_DROP_AT = re.compile(r"^(.*?)\s*@\s*(0(?:\.\d+)?|1(?:\.0+)?)\s*,\s*(0(?:\.\d+)?|1(?:\.0+)?)$")


def drop_point(value: str | None) -> tuple[str, float | None, float | None]:
    """A drag destination, optionally with a drop position inside it: "Map @ 0.400,0.300" (fractions of its width and
    height from the top-left), for drops whose position is the choice (a pin on a map, a cell of an unlabelled grid)."""
    m = _DROP_AT.match((value or "").strip())
    if not m:
        return (value or ""), None, None
    return m.group(1).strip(), float(m.group(2)), float(m.group(3))


GESTURES = {"context menu": "context", "right click": "context", "right-click": "context", "double click": "double",
            "double-click": "double"}


def gesture_of(step: TaskStep) -> str | None:
    """How an `activate` step is performed by a mouse user: "context" (right-click: the page's own context menu),
    "double" (double-click), or None (a plain click). Carried in the step's value so every plan format stays valid."""
    if step.action != "activate" or not step.value:
        return None
    return GESTURES.get(" ".join(step.value.lower().split()))


class StepFailure(Exception):
    def __init__(self, kind: FailureKind, message: str, evidence: dict[str, Any] | None = None):
        super().__init__(message)
        self.kind: FailureKind = kind
        self.message = message
        self.evidence = evidence or {}


StepHook = Callable[[int, TaskStep, StepResult], Awaitable[None]]
EventHook = Callable[[str, dict[str, Any]], Awaitable[None]]


@dataclass
class AgentContext:
    gateway: ActionGateway
    observer: Observer
    trace: RunTrace
    begin_step: Callable[[int | None], None]
    now: Callable[[], float]
    frames_dir: Path | None
    deadline: float
    screenshots: str = "steps"  # steps | failures | none
    post_step: StepHook | None = None
    # Called with the failure of an attempt before the agent recovers (recovery can close what showed the target):
    # the evaluator records the target's evidence while it is still there.
    on_failure: Callable[[StepFailure], Awaitable[None]] | None = None
    emit: EventHook | None = None
    step_timeout_s: float = 45.0
    # Seconds a run may add to its step and run limits, in total, while a step is measurably progressing (the keyboard
    # agent's Tab sweeps of a long page: each finished sweep asks for the time of two more). 0: fixed limits.
    extend_budget_s: float = 0.0
    max_attempts: int = 2
    extra: dict[str, Any] = field(default_factory=dict)


class BaseAgent:
    mode: AgentMode
    _extend_to: float = 0.0  # monotonic time the current step asked to run until (progress-based)
    _extended_s: float = 0.0  # seconds of the run's extend budget used

    def request_time(self, seconds: float) -> None:
        """The current step is making measurable progress and needs about `seconds` more: its limit (and the run's) may
        be extended up to the run's extend budget. A step that asks for nothing keeps its fixed limit."""
        self._extend_to = max(self._extend_to, time.monotonic() + max(0.0, seconds))

    async def _perform_bounded(self, step: TaskStep, limit: float) -> Any:
        """perform(step) within `limit` seconds, extended while the step asks for time (request_time) and the run's
        extend budget lasts; asyncio.TimeoutError when it runs out, as asyncio.wait_for."""
        task = asyncio.ensure_future(self.perform(step))
        end = time.monotonic() + limit
        self._extend_to = 0.0
        try:
            while True:
                done, _ = await asyncio.wait({task}, timeout=max(0.0, end - time.monotonic()))
                if done:
                    return task.result()
                room = self.ctx.extend_budget_s - self._extended_s
                want = self._extend_to - end
                if want > 0.5 and room > 0.5:
                    add = min(want, room)
                    self._extended_s += add
                    end += add
                    self.ctx.deadline += add
                    self.note(f"step limit extended by {add:.0f}s: its Tab sweeps were still progressing")
                    continue
                raise asyncio.TimeoutError
        finally:
            if not task.done():
                task.cancel()
                try:
                    await task
                except BaseException:  # noqa: BLE001  (the cancelled step's own exit)
                    pass

    def __init__(self, ctx: AgentContext) -> None:
        self.ctx = ctx
        self.obs = ctx.observer
        self._gw = ctx.gateway
        self._step_index: int | None = None
        self._result: StepResult | None = None
        self._seen_invisible: set[str] = set()

    # ---- primitive input (all through the gateway) -------------------------------------

    async def press(self, key: str) -> None:
        await self._gw.act(PressKey(key=key))
        if self._result is not None:
            self._result.actions += 1
            self._result.key_presses += 1

    async def type(self, text: str) -> None:
        await self._gw.act(TypeText(text=text))
        if self._result is not None:
            self._result.actions += 1

    async def complete_time(self, d: Any, value: str, st: dict[str, Any]) -> dict[str, Any]:
        """A time typed into a native time field stays empty in a 12-hour locale until its AM/PM part is set ("09:30" is
        ambiguous; "18:00" is not): a person then types A or P. Returns the field's state afterwards."""
        m = _CLOCK.match(value or "")
        if getattr(d, "tag", None) != "input" or getattr(d, "type", None) != "time" or not m or str(st.get("value") or ""):
            return st
        await self.type("A" if int(m.group(1)) < 12 else "P")
        await self.settle(60)
        return await self.obs.state(d.fp)

    async def click(self, x: float, y: float, button: str = "left", count: int = 1) -> None:
        await self._gw.act(MouseClick(x=max(0.0, x), y=max(0.0, y), button=button, click_count=count))  # type: ignore[arg-type]
        if self._result is not None:
            self._result.actions += 1

    async def move(self, x: float, y: float, straight: bool = False) -> None:
        """Move the pointer (hover) without pressing a button. straight: onto the point, no events on the way."""
        await self._gw.act(MouseMove(x=max(0.0, x), y=max(0.0, y), steps=1) if straight else MouseMove(x=max(0.0, x), y=max(0.0, y)))
        if self._result is not None:
            self._result.actions += 1

    async def settle(self, ms: int = 120) -> None:
        await self._gw.act(Wait(ms=ms))

    # ---- helpers ---------------------------------------------------------------------

    async def emit(self, kind: str, data: dict[str, Any]) -> None:
        if self.ctx.emit is not None:
            await self.ctx.emit(kind, {"mode": self.mode.value, **data})

    async def frame(self, caption: str, failure: bool = False) -> None:
        policy = self.ctx.screenshots
        if self.ctx.frames_dir is None or policy == "none" or (policy == "failures" and not failure):
            return
        n = len(self.ctx.trace.frames) + 1
        name = f"{self.ctx.extra.get('frame_prefix') or self.mode.value}-{n:03d}.png"
        path = self.ctx.frames_dir / name
        focus = None
        try:
            focus = await self.obs.focused()
        except Exception:
            focus = None
        if await self.obs.screenshot(path):
            fr = Frame(
                t=self.ctx.now(),
                step_index=self._step_index,
                file=name,
                caption=caption[:200],
                focus_rect=focus.rect if focus else None,
                focus_label=focus.short() if focus else None,
                url=self.obs.url,
            )
            self.ctx.trace.frames.append(fr)
            await self.emit("frame", fr.model_dump())

    def note(self, text: str) -> None:
        if self._result is not None:
            self._result.notes.append(text[:400])

    def focus_event(self, kind: str, detail: str, element: ElementDescriptor | None = None) -> None:
        self.ctx.trace.focus_events.append(
            FocusEvent(t=self.ctx.now(), step_index=self._step_index, kind=kind, detail=detail[:300], element=element)
        )

    def observe_stop(self, d: ElementDescriptor | None) -> None:
        if d is not None and not d.visible and not d.focus_shown_by and d.fp not in self._seen_invisible:
            self._seen_invisible.add(d.fp)
            self.focus_event("invisible_focus_stop", f"Focus moved to an element that is not visible: {d.short()}", d)

    @staticmethod
    def changed(a: dict[str, Any], b: dict[str, Any], include_focus: bool = True) -> bool:
        # look_hash: classes/inline styles (light and shadow DOM). A selection shown only by styling is a visible
        # result for a sighted keyboard user too.
        keys = ["url", "text_hash", "state_hash", "dialogs", "nodes", "look_hash", "subs", "events"] + (["focus"] if include_focus else [])
        return any(a.get(k) != b.get(k) for k in keys)

    def target_anchor(self, target: str) -> str | None:
        """The current step's anchor, when `target` is the step's own target; for a drag, the destination's anchor
        when `target` is the step's value (the drop destination)."""
        st = getattr(self, "_cur_step", None)
        if st is None:
            return None
        if st.anchor and target == st.target:
            return st.anchor
        if st.action == "drag" and st.value_anchor and target in {st.value, drop_point(st.value)[0]}:
            return st.value_anchor
        return None

    def apply_anchor(self, target: str, ranked: list[tuple[float, Any]]) -> list[tuple[float, Any]]:
        """Among matches of the step's target that score as well as the best, the anchored element comes first."""
        anchor = self.target_anchor(target)
        if not anchor or not ranked:
            return ranked
        top = ranked[0][0]
        hit = next(((sc, c) for sc, c in ranked if c.fp == anchor and sc >= min(top, EXACT) - 0.02), None)
        if hit is None:
            return ranked
        return [hit] + [(sc, c) for sc, c in ranked if c.fp != anchor]

    def target_context(self, target: str) -> str | None:
        """The current step's context, when `target` is the step's own target (not an option value)."""
        st = getattr(self, "_cur_step", None)
        return st.context if st is not None and st.context and target == st.target else None

    async def visible_matches(self, target: str) -> list[tuple[float, ElementDescriptor]]:
        cands = await self.obs.candidates()
        return self.apply_anchor(target, rank(target, [c for c in cands if c.visible], self.target_context(target)))

    def dismiss_controls(self, dialog: dict[str, Any]) -> list[ElementDescriptor]:
        return dismiss_controls(dialog)

    async def handle_interruptions(self, target: str) -> None:
        """Dismiss an overlay that blocks the target. Mode-specific dismissal in subclasses."""
        await self.handle_frame_layers()
        dialogs = await self.obs.dialogs()
        if not dialogs:
            return
        matches = await self.visible_matches(target)
        if matches and matches[0][1].in_dialog:
            return  # the target lives inside the dialog; nothing to dismiss
        for dlg in dialogs:
            if not (dlg.get("modal") or dlg.get("role") == "overlay"):
                continue
            await self.dismiss(dlg, target)

    async def dismiss(self, dialog: dict[str, Any], target: str) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    async def handle_frame_layers(self) -> None:
        """Phase 8g: a layer in a frame (often from another origin) fixed over the page, such as a consent message.
        Dismissed with its best dismissal control, by the mode's own means (dismiss_frame); a layer with no such
        control is left alone (the page is the layer's, not an interruption's)."""
        from accesspath.browser.frames import frame_layers

        page = getattr(self.obs, "_page", None)
        if page is None:
            return
        for layer in await frame_layers(page):
            control = frame_dismissal(layer.controls)
            if control is not None:
                await self.dismiss_frame(layer, control)

    async def dismiss_frame(self, layer: Any, control: dict[str, Any]) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    # ---- step loop -------------------------------------------------------------------

    async def perform(self, step: TaskStep) -> ElementDescriptor | None:  # pragma: no cover - abstract
        raise NotImplementedError

    async def recover(self, step: TaskStep, failure: StepFailure) -> None:
        """Bounded recovery between attempts: close transient UI and re-observe."""
        try:
            await self.press("Escape")
            await self.settle(150)
        except (PolicyViolation, InvalidAction):
            pass

    async def _note_focus_returned(self, result: StepResult) -> None:
        """A control the user already left that takes focus back by itself (e.g. an autocomplete whose suggestions are
        still open) makes the NEXT step fail. Record which earlier control holds focus after the failure, so the
        report and the repair point at the control that caused it, not only at the step where it showed."""
        try:
            f = await self.obs.focused()
        except Exception:  # page navigating
            return
        if f is None:
            return
        earlier = next((s for s in self.ctx.trace.steps[:-1] if s.status == "ok" and s.target is not None and s.target.fp == f.fp), None)
        if earlier is None:
            return
        result.evidence["focus_returned_to"] = {"fp": f.fp, "tag": f.tag, "role": f.role, "name": f.short(), "step": earlier.index}
        self.note(f"after the failure, focus was back on {f.short()} (used at step {earlier.index + 1}): that control may be "
                  "taking focus back")

    async def run(self, task: TaskDefinition) -> None:
        trace = self.ctx.trace
        for index, step in enumerate(task.steps):
            result = await self.run_step(index, step)
            if result.status != "ok":
                for rest in range(index + 1, len(task.steps)):
                    trace.steps.append(StepResult(index=rest, step=task.steps[rest], status="skipped"))
                return
        self._step_index = None
        self._result = None
        self._cur_step = None

    async def run_step(self, index: int, step: TaskStep) -> StepResult:
        """Perform one step with bounded retries; record it in the trace and return its result."""
        trace = self.ctx.trace
        self._step_index = index
        self._cur_step = step
        self.ctx.begin_step(index)
        result = StepResult(index=index, step=step, status="failed", started_t=self.ctx.now())
        self._result = result
        trace.steps.append(result)
        await self.emit("step_started", {"index": index, "label": step.label()})
        last: StepFailure | None = None
        self.step_failures: list[str] = []  # failure kinds of earlier attempts of this step
        for attempt in range(1, self.ctx.max_attempts + 1):
            result.attempts = attempt
            remaining = self.ctx.deadline - time.monotonic()
            if remaining <= 0:
                last = StepFailure("timeout", "run deadline exceeded before step completed")
                break
            try:
                limit = min(self.ctx.step_timeout_s, remaining)
                target = await self._perform_bounded(step, limit)
                result.status = "ok"
                result.target = target
                last = None
                break
            except StepFailure as exc:
                if exc.kind == "not_found" and last is not None and last.kind in {"unreachable", "no_effect", "value_not_set"} \
                        and last.evidence.get("visible_candidate", last.evidence.get("element")):
                    # The recovery (Escape) closed what showed the target, so this attempt could not even see it: the
                    # earlier attempt, which saw the target and could not operate it, is the finding.
                    self.note(f"attempt {attempt}: the target was no longer visible after recovering; keeping the "
                              f"earlier finding ({last.kind})")
                    break
                last = exc
                self.step_failures.append("not_found" if exc.evidence.get("target_never_appeared") else exc.kind)
                # Right after an attempt that reached and operated the target, before any recovery moves focus (a
                # failed Tab sweep says nothing about where focus went by itself, so other kinds are not used).
                if self.mode == AgentMode.KEYBOARD and exc.kind in {"no_effect", "value_not_set"} \
                        and "focus_returned_to" not in result.evidence:
                    await self._note_focus_returned(result)
                # A trap whose region holds a control an earlier step used: that control keeps taking focus back.
                if self.mode == AgentMode.KEYBOARD and exc.kind == "trap" and "focus_returned_to" not in result.evidence:
                    await self._note_focus_returned(result)
                    back = result.evidence.get("focus_returned_to")
                    if back and back["fp"] not in (exc.evidence.get("trap_region") or []):
                        result.evidence.pop("focus_returned_to", None)
                # Failures that are properties of the page, not of transient state, are not retried.
                if exc.kind in {"trap", "not_found"} or attempt == self.ctx.max_attempts:
                    break
                self.note(f"attempt {attempt} failed ({exc.kind}): {exc.message}; recovering")
                if self.ctx.on_failure is not None:
                    try:
                        await self.ctx.on_failure(exc)
                    except Exception as err:  # evidence only: never stops the run
                        self.note(f"failure evidence not recorded: {err!r}"[:200])
                await self.recover(step, exc)
            except asyncio.TimeoutError:
                last = StepFailure("timeout", f"step exceeded {self.ctx.step_timeout_s:.0f}s"
                                   if limit >= self.ctx.step_timeout_s else
                                   f"run deadline exceeded during the step (after {limit:.0f}s of it)")
                break
            except (DeadlineExceeded,):
                last = StepFailure("timeout", "run deadline exceeded")
                break
            except LoopDetected as exc:
                last = StepFailure("error", f"loop detected: {exc}")
                break
            except PolicyViolation as exc:
                last = StepFailure("policy_denied", exc.reason)
                break
        result.ended_t = self.ctx.now()
        if last is not None:
            result.status = "failed"
            result.failure_kind = last.kind
            result.message = last.message
            result.evidence.update(last.evidence)
        await self.frame(
            f"Step {index + 1} {'done' if result.status == 'ok' else 'failed'}: {step.label()}",
            failure=result.status != "ok",
        )
        if self.ctx.post_step is not None:
            await self.ctx.post_step(index, step, result)
        await self.emit(
            "step_finished",
            {"index": index, "status": result.status, "failure_kind": result.failure_kind, "message": result.message},
        )
        return result


__all__ = [
    "AgentContext",
    "BaseAgent",
    "StepFailure",
    "RunCancelled",
    "MATCH",
]
