"""Agent-visible, read-only observation of the page.

The observer models what a sighted user can perceive: visible text, which element has
focus (the focus indicator), field values, open dialogs and pop-ups. It runs only the
constant snippets in `scripts.py`; none of them write to the DOM or move focus.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any

from accesspath.browser import scripts
from accesspath.models import ElementDescriptor


_READABLE = re.compile(r"[^\W_]", re.UNICODE)


def readable(text: str | None) -> bool:
    """The text has at least one letter or digit (in any script)."""
    return bool(text and _READABLE.search(text))


class Observer:
    def __init__(self, page: Any, visual_labels: dict[str, str] | None = None) -> None:
        self._page = page
        self._visual = visual_labels if visual_labels is not None else {}
        # Live-site mode: how many submissions the guard has intercepted. An intercepted submission is the effect of
        # the step that sent it, though the page (whose request never left) shows nothing new.
        self.outcome_count: Any = None
        # Windows and dialogs the page opened (GuardLog.events): an effect a person sees outside the document.
        self.event_count: Any = None

    def use_visual_labels(self, labels: dict[str, str]) -> None:
        """Read visual labels from `labels` (shared, kept up to date by its owner) from now on."""
        self._visual = labels

    def _apply(self, d: ElementDescriptor) -> ElementDescriptor:
        # A name made only of symbols ("⇆", "×", "▶") says nothing a person could type or a matcher could use: a
        # visual label given for the element applies as if it had no name.
        if self._visual and not d.visual_label and not readable(d.name) and not readable(d.text) and d.fp in self._visual:
            d.visual_label = self._visual[d.fp]
        return d

    async def _eval(self, script: str, arg: Any = None) -> Any:
        for attempt in range(3):
            try:
                return await self._page.evaluate(script, arg)
            except Exception as exc:  # execution context destroyed during navigation
                msg = str(exc)
                if attempt < 2 and ("context was destroyed" in msg or "navigation" in msg.lower()):
                    await asyncio.sleep(0.25)
                    try:
                        await self._page.wait_for_load_state("domcontentloaded", timeout=5000)
                    except Exception:
                        pass
                    continue
                raise
        return None

    @property
    def url(self) -> str:
        return self._page.url

    async def focused(self) -> ElementDescriptor | None:
        data = await self._eval(scripts.FOCUSED)
        return self._apply(ElementDescriptor.model_validate(data)) if data else None

    async def focus_fp(self) -> str:
        d = await self.focused()
        return d.fp if d else "BODY"

    async def focus_info(self) -> tuple[str, str]:
        d = await self.focused()
        return (d.fp, d.short()) if d else ("BODY", "document body")

    async def candidates(self) -> list[ElementDescriptor]:
        data = await self._eval(scripts.CANDIDATES, 600) or []
        return [self._apply(ElementDescriptor.model_validate(d)) for d in data]

    async def label_for(self, fp: str) -> ElementDescriptor | None:
        data = await self._eval(scripts.LABEL_FOR, fp)
        return ElementDescriptor.model_validate(data) if data else None

    async def signature(self) -> dict[str, Any]:
        sig = await self._eval(scripts.SIGNATURE) or {}
        if self.outcome_count is not None:
            sig["subs"] = self.outcome_count()
        if self.event_count is not None:
            sig["events"] = self.event_count()
        return sig

    async def dialogs(self) -> list[dict[str, Any]]:
        return await self._eval(scripts.DIALOGS) or []

    async def popup_options(self) -> list[ElementDescriptor]:
        data = await self._eval(scripts.POPUP_OPTIONS) or []
        return [ElementDescriptor.model_validate(d) for d in data]

    async def opener_of(self, fp: str) -> dict[str, Any] | None:
        return await self._eval(scripts.OPENER_OF, fp)

    async def composite_of(self, fp: str) -> dict[str, Any] | None:
        return await self._eval(scripts.COMPOSITE_OF, fp)

    async def contains(self, outer_fp: str, inner_fps: list[str]) -> bool:
        return bool(await self._eval(scripts.CONTAINS, [outer_fp, inner_fps]))

    async def labelled_region(self, name: str) -> str | None:
        return await self._eval(scripts.LABELLED_REGION, name)

    async def element_at(self, x: float, y: float) -> dict[str, Any] | None:
        return await self._eval(scripts.ELEMENT_AT, [x, y])

    async def neutral_spot(self, avoid_fp: str | None) -> dict[str, float] | None:
        return await self._eval(scripts.NEUTRAL_SPOT, avoid_fp)

    async def revealers(self, fp: str) -> list[ElementDescriptor]:
        """Visible controls that would reveal the hidden element `fp` (summary, aria-controls, aria-expanded=false)."""
        return [self._apply(ElementDescriptor.model_validate(d)) for d in (await self._eval(scripts.REVEALERS, fp) or [])]

    async def collapsed(self) -> list[ElementDescriptor]:
        """Visible collapsed disclosures (closed details, aria-expanded=false controls that are not popup triggers)."""
        return [self._apply(ElementDescriptor.model_validate(d)) for d in (await self._eval(scripts.COLLAPSED) or [])]

    async def form_state(self) -> dict[str, str]:
        """Value-holding controls and their values, keyed 'field:', 'radio:', 'check:', 'range:' or 'hidden:' + name."""
        return await self._eval(scripts.FORM_STATE) or {}

    async def choice_holders(self) -> list[dict[str, Any]]:
        """Visible native selects and datalist inputs with their option texts."""
        return await self._eval(scripts.CHOICE_HOLDERS) or []

    async def state(self, fp: str) -> dict[str, Any]:
        return await self._eval(scripts.STATE, fp) or {"exists": False}

    async def hit_test(self, fp: str) -> dict[str, Any]:
        return await self._eval(scripts.HIT_TEST, fp) or {"exists": False}

    async def at_point(self, fp: str, x: float, y: float) -> dict[str, Any] | None:
        """The element a click at (x, y) would land on, when it is not the element `fp` or inside it; else None."""
        return await self._eval(scripts.AT_POINT, {"fp": fp, "x": x, "y": y})

    async def calendar(self) -> dict[str, Any] | None:
        return await self._eval(scripts.CALENDAR)

    async def focused_date(self) -> str | None:
        return await self._eval(scripts.FOCUSED_DATE)

    async def visible_text(self, limit: int = 4000) -> str:
        return await self._eval(scripts.VISIBLE_TEXT, limit) or ""

    async def scroll_host(self, fp: str) -> dict[str, Any] | None:
        """The scrollable ancestor that clips the element out of sight, where to point and how far to scroll, or None."""
        return await self._eval(scripts.SCROLL_HOST, fp)

    async def canvas_digest(self, fp: str) -> Any:
        """A digest of a canvas element's pixels, or None (not a canvas, or unreadable)."""
        return await self._eval(scripts.CANVAS_DIGEST, fp)

    async def look_of(self, fp: str) -> Any:
        """A digest of how a control and its nearest ancestors look (classes, key colours), or None."""
        return await self._eval(scripts.LOOK_OF, fp)

    async def visible_lines(self, limit: int = 4000) -> str:
        """Visible text with its line breaks kept (for describing what a step changed)."""
        return await self._eval(scripts.VISIBLE_LINES, limit) or ""

    async def screenshot(self, path: Path) -> bool:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            await self._page.screenshot(path=str(path), type="png", animations="disabled", caret="initial")
            return True
        except Exception:
            return False
