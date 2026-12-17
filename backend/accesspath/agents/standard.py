"""Standard agent: ordinary mouse plus keyboard, like a typical sighted mouse user.

It resolves targets among visible elements with the shared matcher, clicks at element
centres with real mouse events (so overlays genuinely intercept clicks), and types with the
keyboard after clicking into fields.
"""

from __future__ import annotations

import math
import re
from datetime import date
from typing import Any

from accesspath.agents.base import BaseAgent, StepFailure, drop_point, fits_action, gesture_of
from accesspath.models import AgentMode, ElementDescriptor, MouseDrag, TaskStep
from accesspath.targeting import (
    EXACT,
    format_date_like,
    norm,
    parse_date,
    rank,
    score,
    similarity,
    value_contains,
    typed_value_matches,
    value_matches,
)

VIEWPORT_W = 1280
VIEWPORT_H = 860


NATIVE_TEMPORAL = {"date", "datetime-local", "month", "week", "time"}



class StandardAgent(BaseAgent):
    mode = AgentMode.STANDARD

    async def resolve(self, target: str, prefer: str | None = None, group_ok: bool = False) -> ElementDescriptor:
        await self.handle_interruptions(target)
        revealed = False
        for attempt in range(3):
            cands = await self.obs.candidates()
            ranked = rank(target, cands, self.target_context(target))
            if group_ok:
                extra = [(1.0, c) for c in cands if c.group_label and similarity(target, c.group_label) >= EXACT]
                ranked = extra + ranked
            if prefer == "editable":
                ed = [(s, c) for s, c in ranked if c.editable or c.tag in {"input", "textarea", "select"}]
                ranked = ed or ranked
            st_cur = getattr(self, "_cur_step", None)
            if st_cur is not None and st_cur.target == target and ranked:
                # Among exact matches, the control that can take the step's action is the target: "Guests" names both
                # a caption and the slider labelled "Guests: 2".
                fit = [(s, c) for s, c in ranked if s >= EXACT and fits_action(st_cur.action, c)]
                if fit and not fits_action(st_cur.action, ranked[0][1]):
                    ranked = fit + [x for x in ranked if x not in fit]
            ranked = self.apply_anchor(target, ranked)
            if ranked:
                best = ranked[0][1]
                if not best.visible:
                    # A visible element that matches as well as the hidden one is what a person sees and clicks
                    # (a tab named "Plan" over the hidden "Plan" field in its panel): never reveal past it.
                    top = min(ranked[0][0], EXACT) - 0.02
                    seen = next((c for s, c in ranked if c.visible and s >= top), None)
                    if seen is not None:
                        return seen
                    label = await self.obs.label_for(best.fp)
                    if label is not None:
                        return label
                    if not revealed and self._may_reveal(target) and (await self._scroll_into_list(best) or await self._reveal(best)):
                        revealed = True
                        continue
                    visible = [(s, c) for s, c in ranked if c.visible]
                    if not visible:
                        break
                    best = visible[0][1]
                return best
            if not revealed and self._may_reveal(target) and await self._reveal_search(target):
                revealed = True
                continue
            await self.settle(300)
        raise StepFailure("not_found", f"No visible element matching '{target}'", {"target": target})

    # ---- recovery a mouse user performs (Phase 5) ---------------------------------------

    def _may_reveal(self, target: str) -> bool:
        st = getattr(self, "_cur_step", None)
        return st is not None and target in {st.target, st.value}

    async def _scroll_into_list(self, hidden: ElementDescriptor, force: bool = False) -> bool:
        """The target is in a scrollable box (a long dropdown list) but scrolled out of its view: put the pointer over
        the box and turn the wheel, as a person does."""
        from accesspath.models import MouseMove, Scroll

        for _ in range(3):
            host = await self.obs.scroll_host(hidden.fp)
            if not host:
                return False
            await self._gw.act(MouseMove(x=max(0.0, float(host["x"])), y=max(0.0, float(host["y"])), steps=1))
            await self._gw.act(Scroll(dy=max(-5000.0, min(5000.0, float(host["dy"])))))
            await self.settle(150)
            if force:
                if await self.obs.scroll_host(hidden.fp) is None:
                    self.note(f"scrolled the list that holds '{hidden.short()}' to show it")
                    return True
                continue
            if (await self.obs.state(hidden.fp)).get("visible"):
                self.note(f"scrolled the list that holds '{hidden.short()}' to show it")
                return True
        return False

    async def _reveal(self, hidden: ElementDescriptor) -> bool:
        """The target is on the page but inside a collapsed section: click the control that opens that section (the
        summary of a closed details, the button whose aria-controls names it, the aria-expanded=false header)."""
        for r in await self.obs.revealers(hidden.fp):
            await self.click_el(r)
            await self.settle(250)
            if (await self.obs.state(hidden.fp)).get("visible"):
                self.note(f"opened the collapsed section '{r.short()}' to reach the target")
                return True
        return False

    async def _reveal_search(self, target: str) -> bool:
        """The target is nowhere on the page: open collapsed sections one at a time, closing again each that does not
        show it (bounded: at most 4)."""
        for c in [c for c in await self.obs.collapsed() if c.tag != "a"][:4]:
            try:
                await self.click_el(c)
            except StepFailure:
                continue
            await self.settle(250)
            if any(sc >= EXACT for sc, _ in rank(target, [x for x in await self.obs.candidates() if x.visible])):
                self.note(f"opened the collapsed section '{c.short()}' and found '{target}'")
                return True
            st = await self.obs.state(c.fp)
            if st.get("exists") and st.get("expanded") == "true":
                await self.click_el(ElementDescriptor.model_validate(st))
                await self.settle(150)
        return False

    async def click_el(self, d: ElementDescriptor, button: str = "left", count: int = 1) -> None:
        hit = await self.obs.hit_test(d.fp)
        if hit.get("exists") and not hit.get("in_viewport"):
            # Scroll it into view with the wheel, the way a mouse user would.
            from accesspath.models import Scroll

            for _ in range(3):
                # Measure where it is now (the layout may have changed since it was found: a section opened above it).
                st = await self.obs.state(d.fp)
                rect = ElementDescriptor.model_validate(st).rect if st.get("exists") and st.get("fp") else d.rect
                if rect is None:
                    break
                await self._gw.act(Scroll(dy=max(-5000, min(5000, rect.y - VIEWPORT_H / 3))))
                await self.settle(150)
                hit = await self.obs.hit_test(d.fp)
                if not hit.get("exists") or hit.get("in_viewport"):
                    break
        if hit.get("exists") and not hit.get("ok"):
            # Scrolled out of sight inside a list box (a long dropdown list): scroll that box first, never close it.
            if await self._scroll_into_list(d, force=True):
                hit = await self.obs.hit_test(d.fp)
        if hit.get("exists") and not hit.get("ok") and hit.get("top_fixed"):
            # A sticky or fixed bar (header, footer, cookie strip) sits over the target: scroll the target to the middle
            # of the window, as a person scrolls a little further, and look again.
            from accesspath.models import Scroll

            await self._gw.act(Scroll(dy=max(-5000, min(5000, float(hit.get("y") or 0) - VIEWPORT_H / 2))))
            await self.settle(150)
            hit = await self.obs.hit_test(d.fp)
            if hit.get("exists") and hit.get("ok"):
                self.note(f"scrolled {d.short()} out from under a fixed or sticky bar")
        if hit.get("exists") and not hit.get("ok"):
            # A popup left open by an earlier step (picker, menu) covers the target: close it the way a mouse user
            # would, with Escape, or by clicking a blank, non-interactive part of the page outside it.
            await self.press("Escape")
            await self.settle(150)
            hit = await self.obs.hit_test(d.fp)
            if hit.get("exists") and not hit.get("ok"):
                spot = await self.obs.neutral_spot((hit.get("top") or {}).get("fp"))
                if spot:
                    await self.click(spot["x"], spot["y"])
                    await self.settle(150)
                    hit = await self.obs.hit_test(d.fp)
            if hit.get("exists") and hit.get("ok"):
                self.note(f"closed something covering {d.short()} before clicking it")
        if hit.get("exists") and not hit.get("ok"):
            top = hit.get("top") or {}
            raise StepFailure(
                "obstructed",
                f"{d.short()} is covered by another element ({top.get('tag', '?')} '{(top.get('name') or top.get('text') or '')[:40]}')",
                {"element": d.model_dump(), "covering": top},
            )
        if hit.get("exists"):
            # Like a person: move the pointer onto the target first, then click where it is now. Moving the pointer
            # can change the layout (a hover-revealed panel collapses when the pointer leaves it).
            from accesspath.models import MouseMove

            await self._gw.act(MouseMove(x=max(0.0, hit["x"]), y=max(0.0, hit["y"]), steps=1))
            await self.settle(60)
            again = await self.obs.hit_test(d.fp)
            if again.get("exists") and again.get("ok"):
                hit = again
            await self.click(hit["x"], hit["y"], button, count)
        elif d.rect is not None:
            await self.click(d.rect.x + d.rect.w / 2, d.rect.y + d.rect.h / 2, button, count)
        else:
            raise StepFailure("not_found", f"{d.short()} has no position")

    async def dismiss(self, dialog: dict[str, Any], target: str) -> None:
        controls = self.dismiss_controls(dialog)
        if not controls:
            return
        await self.click_el(controls[0])
        await self.settle(250)
        self.note(f"dismissed an overlay via '{controls[0].short()}'")

    async def dismiss_frame(self, layer: Any, control: dict[str, Any]) -> None:
        x, y = layer.point(control)
        await self.move(x, y)
        await self.click(x, y)
        await self.settle(400)
        self.note(f"dismissed a layer in a frame ({layer.title or 'untitled'}) via '{control['name']}'")

    async def perform(self, step: TaskStep) -> ElementDescriptor | None:
        handler = {
            "fill": self.do_fill,
            "select": self.do_select,
            "choose": self.do_choose,
            "check": self.do_check,
            "set_date": self.do_set_date,
            "set_range": self.do_set_range,
            "activate": self.do_activate,
            "drag": self.do_drag,
            "hover": self.do_hover,
            "point": self.do_point,
            "press": self.do_press,
        }[step.action]
        return await handler(step)

    async def in_view(self, d: ElementDescriptor) -> ElementDescriptor:
        """Scroll a control into view with the wheel (as a mouse user would) and return its fresh position."""
        hit = await self.obs.hit_test(d.fp)
        if hit.get("exists") and not hit.get("in_viewport") and d.rect is not None:
            from accesspath.models import Scroll

            await self._gw.act(Scroll(dy=max(-5000, min(5000, d.rect.y - VIEWPORT_H / 3))))
            await self.settle(150)
            for c in await self.obs.candidates():
                if c.fp == d.fp:
                    return c
        return d

    async def do_hover(self, step: TaskStep) -> ElementDescriptor:
        """Rest the pointer on a control and expect something to appear (menus, popovers, revealed buttons)."""
        d = await self.in_view(await self.resolve(step.target))
        sig0 = await self.obs.signature()
        hit = await self.obs.hit_test(d.fp)
        if hit.get("exists"):
            at = (hit["x"], hit["y"])
        elif d.rect is not None:
            at = (d.rect.x + d.rect.w / 2, d.rect.y + d.rect.h / 2)
        else:
            raise StepFailure("not_found", f"{d.short()} has no position")
        await self.move(*at)
        await self.settle(350)
        # What the pointer crossed on its way may have opened and moved the control from under it (a menu in the
        # page's flow pushing the next one down): move onto it again, straight (Phase 8e).
        for _ in range(3):
            if await self.obs.at_point(d.fp, at[0], at[1]) is None:
                break
            hit = await self.obs.hit_test(d.fp)
            if not hit.get("exists"):
                break
            at = (hit["x"], hit["y"])
            await self.move(*at, straight=True)
            await self.settle(300)
        if not self.changed(sig0, await self.obs.signature(), include_focus=False):
            if (d.title or "").strip() and await self.obs.at_point(d.fp, at[0], at[1]) is None:
                # The pointer rests on an element with a title: the browser shows the title as a tooltip (browser UI,
                # not in the page). That is what hovering it does (Phase 8f).
                self.note(f"the pointer rests on {d.short()}: the browser shows its title as a tooltip")
                res = getattr(self, "_result", None)
                if res is not None:
                    res.evidence["native_tooltip"] = (d.title or "")[:200]
                return d
            raise StepFailure("no_effect", f"Hovering {d.short()} revealed nothing", {"element": d.model_dump()})
        return d

    async def do_point(self, step: TaskStep) -> ElementDescriptor:
        """Click a position inside a visual control (canvas, drawing, image map): value = "fx,fy" in [0, 1]."""
        try:
            fx, fy = (min(1.0, max(0.0, float(v))) for v in (step.value or "").split(",", 1))
        except ValueError as exc:
            raise StepFailure("error", f"point needs a position 'fx,fy', got '{step.value}'") from exc
        d = await self.in_view(await self.resolve(step.target))
        if d.rect is None or d.rect.w < 1 or d.rect.h < 1:
            raise StepFailure("not_found", f"{d.short()} has no position")
        sig0 = await self.obs.signature()
        cd0 = await self.obs.canvas_digest(d.fp) if d.tag == "canvas" else None
        x0, y0 = d.rect.x + fx * d.rect.w, d.rect.y + fy * d.rect.h
        hit = await self._landing(d, x0, y0)
        await self.click(x0, y0)
        await self.settle(250)
        # On a drawing surface, focus leaving the previous field is not an effect of the click.
        if self.changed(sig0, await self.obs.signature(), include_focus=d.tag != "canvas") or await self._drew(d, cd0):
            self._record_landing(d, hit)
        else:
            # A click that lands between the small targets of a picture (the gap between two teeth on a chart) does
            # nothing: a person clicks again a little to the side. The nearest point that responds is the one used,
            # and it is reported so that the plan (and a keyboard user steering to it) aims there too.
            near = await self._near_point(d, fx, fy, sig0, cd0)
            if near is not None:
                return d
            if d.tag == "canvas":
                # A drawing surface (a signature pad) draws nothing for a click: a person draws a short stroke there.
                x, y = d.rect.x + fx * d.rect.w, d.rect.y + fy * d.rect.h
                w = min(d.rect.w * 0.2, 60.0)
                await self._gw.act(MouseDrag(x1=max(d.rect.x + 2, x - w), y1=y, x2=min(d.rect.x + d.rect.w - 2, x + w),
                                             y2=min(d.rect.y + d.rect.h - 2, y + 8), steps=12, hold_ms=0))
                await self.settle(250)
                if self.changed(sig0, await self.obs.signature(), include_focus=False) or await self._drew(d, cd0):
                    self.note("a click drew nothing on the drawing surface; a short stroke there did")
                    return d
            raise StepFailure("no_effect", f"Clicking inside {d.short()} at ({fx:.2f}, {fy:.2f}) produced no observable change",
                              {"element": d.model_dump()})
        return d

    async def _landing(self, d: ElementDescriptor, x: float, y: float) -> dict[str, Any] | None:
        try:
            return await self.obs.at_point(d.fp, x, y)
        except Exception:  # noqa: BLE001 - evidence only
            return None

    def _record_landing(self, d: ElementDescriptor, hit: dict[str, Any] | None) -> None:
        """A point that worked landed on ANOTHER element (the "+" at the edge of a number): that element is the control
        the mouse user operated, and evidence (a repair, a keyboard user) should look at it, not only at the target."""
        if hit and hit.get("fp") and self._result is not None:
            self._result.evidence["landed_on"] = hit
            self.note(f"the click on {d.short()} landed on <{hit.get('tag')}> \"{str(hit.get('text') or '')[:30]}\" beside it")

    NEAR_PX = ((6, 0), (-6, 0), (0, 6), (0, -6), (12, 0), (-12, 0), (0, 12), (0, -12), (9, 9), (-9, 9), (9, -9), (-9, -9))

    async def _near_point(self, d: ElementDescriptor, fx: float, fy: float, sig0: dict[str, Any], cd0: Any) -> tuple[float, float] | None:
        assert d.rect is not None
        for dx, dy in self.NEAR_PX:
            x, y = d.rect.x + fx * d.rect.w + dx, d.rect.y + fy * d.rect.h + dy
            if not (d.rect.x + 1 <= x <= d.rect.x + d.rect.w - 1 and d.rect.y + 1 <= y <= d.rect.y + d.rect.h - 1):
                continue
            hit = await self._landing(d, x, y)
            await self.click(x, y)
            await self.settle(150)
            if self.changed(sig0, await self.obs.signature(), include_focus=d.tag != "canvas") or await self._drew(d, cd0):
                self._record_landing(d, hit)
                nfx, nfy = (x - d.rect.x) / d.rect.w, (y - d.rect.y) / d.rect.h
                self.note(f"the click at ({fx:.3f}, {fy:.3f}) changed nothing; one {abs(dx) + abs(dy)} px away, at "
                          f"({nfx:.3f}, {nfy:.3f}), did")
                if self._result is not None:
                    self._result.evidence["effective_value"] = f"{nfx:.3f},{nfy:.3f}"
                return nfx, nfy
        return None

    async def do_press(self, step: TaskStep) -> ElementDescriptor:
        """Press a key while a control has focus (a page-documented shortcut, or a key the control asks for)."""
        if not step.value:
            raise StepFailure("error", "press needs a key (value)")
        d = await self.resolve(step.target)
        focused = await self.obs.focused()
        if focused is None or focused.fp != d.fp:
            await self.click_el(d)
            await self.settle(120)
            focused = await self.obs.focused()
        # A key goes to whatever has focus. If clicking the control did not give it (or its own input) focus, the key
        # would act on something else (Enter in a form field submits the form): that is not operating this control.
        if focused is None or not (focused.fp == d.fp or focused.fp == d.owner_fp or await self.obs.contains(d.fp, [focused.fp])
                                   or await self.obs.contains(focused.fp, [d.fp])):
            raise StepFailure("no_effect", f"{d.short()} does not take focus when clicked, so a key press cannot be aimed at it",
                              {"element": d.model_dump(), "focused": focused.short() if focused else None})
        sig0 = await self.obs.signature()
        await self.press(step.value)
        await self.settle(250)
        if not self.changed(sig0, await self.obs.signature()):
            raise StepFailure("no_effect", f"Pressing {step.value} on {d.short()} produced no observable change", {"element": d.model_dump()})
        return d

    async def do_fill(self, step: TaskStep) -> ElementDescriptor:
        d = await self.resolve(step.target, prefer="editable")
        await self.click_el(d)
        await self.press("ControlOrMeta+a")
        if step.value:
            await self.type(step.value)
        else:
            await self.press("Backspace")
        await self.settle(80)
        st = await self.complete_time(d, step.value or "", await self.obs.state(d.fp))
        if not typed_value_matches(step.value or "", st.get("value")):
            raise StepFailure("value_not_set", f"Field shows '{st.get('value', '')}' after typing", {"element": d.model_dump()})
        return d

    async def do_select(self, step: TaskStep) -> ElementDescriptor:
        d = await self.resolve(step.target, prefer="editable")
        if d.tag != "select":
            return await self._choose_from(d, step)
        await self.click_el(d)
        await self.settle(100)
        # Native pop-ups are not part of the page; pick the option by typing, as users also do. The pop-up is closed
        # with a second click on the select, not with Escape: a dialog around the select may close on Escape.
        await self.click_el(d)
        await self.settle(100)
        await self.type(step.value or "")
        await self.settle(80)
        st = await self.obs.state(d.fp)
        if not value_contains(step.value or "", st.get("value")) and not d.in_dialog:
            await self.press("Escape")
            await self.settle(1100)  # let the native type-ahead buffer lapse before typing again
            await self.type(step.value or "")
            await self.settle(80)
            st = await self.obs.state(d.fp)
        if not value_contains(step.value or "", st.get("value")):
            raise StepFailure("value_not_set", f"Select shows '{st.get('value')}'", {"element": d.model_dump()})
        return d

    async def do_check(self, step: TaskStep) -> ElementDescriptor:
        d = await self.resolve(step.target)
        desired = (step.value or "true").lower() not in {"false", "off", "unchecked", "no"}
        st = await self.obs.state(d.fp)
        if st.get("checked") is not None and st.get("checked") == desired:
            return d
        sig0 = await self.obs.signature()
        await self.click_el(d)
        await self.settle(150)
        st = await self.obs.state(d.fp)
        if st.get("checked") is not None:
            if st.get("checked") == desired:
                return d
            raise StepFailure("no_effect", f"Click did not set {d.short()} to {desired}", {"element": d.model_dump()})
        if self.changed(sig0, await self.obs.signature(), include_focus=False):
            return d
        raise StepFailure("no_effect", f"Click on {d.short()} produced no change", {"element": d.model_dump()})

    async def do_activate(self, step: TaskStep) -> ElementDescriptor:
        d = await self.resolve(step.target)
        sig0 = await self.obs.signature()
        how = gesture_of(step)
        await self.click_el(d, "right" if how == "context" else "left", 2 if how == "double" else 1)
        await self.settle(250)
        if not self.changed(sig0, await self.obs.signature()):
            await self.settle(600)  # a late effect (a file chooser answered, a slow handler): one more look
        if not self.changed(sig0, await self.obs.signature()):
            raise StepFailure("no_effect", f"Clicking {d.short()} produced no observable change", {"element": d.model_dump()})
        return d

    async def _drew(self, d: ElementDescriptor, before: Any) -> bool:
        """The gesture changed the pixels of the canvas it was made on (a drawing changes nothing in the DOM)."""
        if before is None:
            return False
        after = await self.obs.canvas_digest(d.fp)
        if after is not None and after != before:
            self.note(f"the drawing on {d.short()} changed")
            return True
        return False

    async def _drag_dest(self, step: TaskStep) -> ElementDescriptor:
        if step.value_anchor:
            st = await self.obs.state(step.value_anchor)
            if st.get("exists") and st.get("visible"):
                return ElementDescriptor.model_validate(st)
        name = drop_point(step.value)[0]
        try:
            return await self.resolve(name)
        except StepFailure as exc:
            # A drop area need not be a control: a labelled map or drawing region is found by its own label.
            if exc.kind != "not_found":
                raise
            fp = await self.obs.labelled_region(name)
            st = await self.obs.state(fp) if fp else {}
            if not st.get("exists"):
                raise
            return ElementDescriptor.model_validate(st)

    async def do_drag(self, step: TaskStep) -> ElementDescriptor:
        """Press on the item, move to the destination in small steps, release (also drives HTML5 drag and drop). Like a
        person: bring both into view first; if nothing happens, try again slowly (press, hold, move in small steps)."""
        if not step.value:
            raise StepFailure("error", "drag needs a destination (value)")
        d = await self.in_view(await self.resolve(step.target))
        dest = await self._drag_dest(step)
        if dest.rect is not None and d.rect is not None and not (0 <= dest.rect.y + dest.rect.h / 2 <= VIEWPORT_H):
            from accesspath.models import Scroll

            mid = (d.rect.y + d.rect.h / 2 + dest.rect.y + dest.rect.h / 2) / 2
            await self._gw.act(Scroll(dy=max(-5000, min(5000, mid - VIEWPORT_H / 2))))
            await self.settle(150)
            d = ElementDescriptor.model_validate(await self.obs.state(d.fp)) if (await self.obs.state(d.fp)).get("exists") else d
            dest = await self._drag_dest(step)
        if d.rect is None or dest.rect is None:
            raise StepFailure("not_found", f"{d.short()} or {dest.short()} has no position")
        sig0 = await self.obs.signature()
        cd0 = await self.obs.canvas_digest(d.fp) if d.tag == "canvas" else None
        # A drag onto the control itself is replayed exactly as rehearsed (press, move within, release in place): on a
        # timeline it selects one cell, on a signature pad its moves draw.
        _, fx, fy = drop_point(step.value)
        dx, dy = (dest.rect.x + (fx if fx is not None else 0.5) * dest.rect.w,
                  dest.rect.y + (fy if fy is not None else 0.5) * dest.rect.h)
        c = (d.rect.x + d.rect.w / 2, d.rect.y + d.rect.h / 2, dx, dy)
        tries = [(c, 12, 0)]
        if d.tag == "canvas" and dest.fp == d.fp:
            # Drawing on a canvas (a signature pad): a press and release in one spot leaves no line. When that changed
            # nothing, draw a stroke across its middle, as a person signing does.
            tries.append(((d.rect.x + d.rect.w * 0.3, d.rect.y + d.rect.h * 0.45,
                           d.rect.x + d.rect.w * 0.7, d.rect.y + d.rect.h * 0.55), 12, 0))
        tries.append((c, 30, 350))
        for (x1, y1, x2, y2), steps, hold in tries:
            await self._gw.act(MouseDrag(x1=x1, y1=y1, x2=x2, y2=y2, steps=steps, hold_ms=hold))
            if self._result is not None:
                self._result.actions += 1
            await self.settle(250)
            if self.changed(sig0, await self.obs.signature()) or await self._drew(d, cd0):
                if hold:
                    self.note("the drag took effect only when done slowly (press, hold, small moves)")
                return d
        raise StepFailure("no_effect", f"Dragging {d.short()} onto {dest.short()} produced no observable change", {"element": d.model_dump()})

    # ---- composite widgets ---------------------------------------------------------

    async def do_choose(self, step: TaskStep) -> ElementDescriptor:
        d = await self.resolve(step.target, group_ok=True)
        if d.role == "radio" and score(step.target, d) >= EXACT and not (d.group_label and similarity(step.target, d.group_label) >= EXACT):
            step = step.model_copy(update={"value": d.name or d.text or step.value})  # the target is the option itself
        elif d.role != "radio" and not (d.tag == "label" and d.group_label):
            # The target resolved to the group's caption (a legend, a heading): choose within THAT group, never an
            # option with the same text in another group ("No" under a different question).
            grp = [c for c in await self.obs.candidates()
                   if c.role == "radio" and c.group_label and similarity(step.target, c.group_label) >= EXACT]
            if grp:
                d = next((c for c in grp if c.visible), grp[0])
        return await self._choose_from(d, step)

    async def _choose_from(self, d: ElementDescriptor, step: TaskStep) -> ElementDescriptor:
        value = step.value or ""
        if d.tag == "select":
            return await self.do_select(TaskStep(action="select", target=step.target, value=value))
        # Radio-like groups: click the option in the same group.
        if d.role == "radio" or (d.tag == "label" and d.group_label):
            group = d.group_label
            cands = await self.obs.candidates()
            options = [c for c in cands if c.group_label == group and (c.role == "radio" or c.tag == "label")]
            for opt in options:
                if similarity(value, opt.name or opt.text) >= EXACT:
                    target_el = opt
                    if not opt.visible:
                        label = await self.obs.label_for(opt.fp)
                        if label is None:
                            continue
                        target_el = label
                    await self.click_el(target_el)
                    await self.settle(120)
                    st = await self.obs.state(opt.fp)
                    if st.get("checked") in (True, None):
                        return opt
            raise StepFailure("value_not_set", f"No option '{value}' could be clicked in group '{group}'", {"element": d.model_dump()})

        cands = await self.obs.candidates()
        before = {c.fp for c in cands if c.visible}
        if not d.editable:
            # A list that is already open (a listbox shown inline): click the option itself. Clicking the list to
            # "open" it would land on whichever option sits in its middle, and toggle it in a multi-select list.
            shown = [c for c in cands if c.visible and c.fp != d.fp and c.role in {"option", "menuitem", "menuitemradio",
                     "menuitemcheckbox", "treeitem", "gridcell"} and similarity(value, c.name or c.text) >= EXACT]
            for opt in shown:
                if await self.obs.contains(d.fp, [opt.fp]):
                    await self.click_el(opt)
                    await self.settle(200)
                    ost = await self.obs.state(opt.fp)
                    if ost.get("selected") is True or ost.get("checked") is True:
                        return opt
                    break  # not selected by a direct click: fall back to opening the control first
        await self.click_el(d)
        await self.settle(150)
        if d.editable:
            await self.press("ControlOrMeta+a")
            await self.type(value)
            await self.settle(300)
        option = await self._find_option(value, before, exclude=d.fp)
        if option is None:
            raise StepFailure("value_not_set", f"After opening {d.short()} no option '{value}' was visible", {"element": d.model_dump()})
        await self.click_el(option)
        await self.settle(200)
        st = await self.obs.state(d.fp)
        if st.get("exists") and (value_contains(value, st.get("value")) or value_contains(value, st.get("text"))
                                 or value_contains(value, st.get("label_text"))):
            return d
        opt_state = await self.obs.state(option.fp)
        if opt_state.get("exists") and (opt_state.get("selected") or opt_state.get("checked")):
            return d
        if not opt_state.get("exists") or not opt_state.get("visible"):
            # Pop-up closed after the click; accept if the selection is reflected anywhere visible.
            return d
        raise StepFailure("value_not_set", f"Clicking option '{value}' did not select it", {"element": d.model_dump()})

    async def _find_option(self, value: str, before: set[str], exclude: str) -> ElementDescriptor | None:
        popup = await self.obs.popup_options()
        for opt in popup:
            if similarity(value, opt.name or opt.text) >= EXACT:
                return opt
        cands = [c for c in await self.obs.candidates() if c.visible and c.fp != exclude]
        exact = [c for c in cands if similarity(value, c.name or c.text) >= EXACT]
        fresh = [c for c in exact if c.fp not in before]
        pool = fresh or exact
        if not pool:
            return None
        pool.sort(key=lambda c: (not c.interactive, (c.rect.w * c.rect.h) if c.rect else 1e9))
        return pool[0]

    # ---- dates -----------------------------------------------------------------------

    async def _date_ok(self, target: str, want: date, fp: str | None) -> bool:
        if fp:
            st = await self.obs.state(fp)
            if st.get("exists") and parse_date(st.get("value")) == want:
                return True
        for _, c in rank(target, [c for c in await self.obs.candidates() if c.visible]):
            if c.tag in {"input", "textarea"} or c.role in {"textbox", "combobox"}:
                st = await self.obs.state(c.fp)
                return parse_date(st.get("value")) == want
        return False

    async def do_set_date(self, step: TaskStep) -> ElementDescriptor:
        want = parse_date(step.value)
        if want is None:
            raise StepFailure("error", f"Unparseable date value '{step.value}'")
        d = await self.resolve(step.target, prefer="editable")
        if d.tag == "input" and d.type in NATIVE_TEMPORAL and d.rect is not None:
            # A native date field is a row of segments: click the first one (as a user does) and type the digits.
            await self.click_el(d)
            await self.click(d.rect.x + min(14.0, d.rect.w / 4), d.rect.y + d.rect.h / 2)
        else:
            await self.click_el(d)
        await self.settle(200)
        if d.editable and not d.readonly:
            text = want.strftime("%m%d%Y") if d.type == "date" else format_date_like(
                want, " ".join([d.placeholder, d.label_text, d.name, d.title])
            )
            if d.type != "date":
                await self.press("ControlOrMeta+a")
            await self.type(text)
            await self.settle(100)
            await self.press("Tab")
            await self.settle(200)
            if await self._date_ok(step.target, want, d.fp):
                return d
            self.note("typed date did not persist; using the calendar")
            await self.click_el(d)
            await self.settle(200)
        cal = await self.obs.calendar()
        if cal is None:
            # Try a nearby calendar button.
            for _, c in rank(step.target, [c for c in await self.obs.candidates() if c.visible and c.fp != d.fp]):
                if any(w in norm(c.name or c.text) for w in ("calendar", "choose", "pick")):
                    await self.click_el(c)
                    await self.settle(250)
                    cal = await self.obs.calendar()
                    if cal:
                        break
        if cal is None:
            raise StepFailure("value_not_set", f"No date entry method found for {d.short()}", {"element": d.model_dump()})
        for _ in range(36):
            if (cal["year"], cal["month"]) == (want.year, want.month):
                break
            forward = (want.year, want.month) > (cal["year"], cal["month"])
            btn = cal.get("next") if forward else cal.get("prev")
            if not btn:
                raise StepFailure("value_not_set", "Calendar has no month navigation control", {"element": d.model_dump()})
            await self.click_el(ElementDescriptor.model_validate(btn))
            await self.settle(120)
            cal = await self.obs.calendar()
            if cal is None:
                raise StepFailure("value_not_set", "Calendar closed while changing month", {"element": d.model_dump()})
        else:
            raise StepFailure("value_not_set", "Could not reach the requested month", {"element": d.model_dump()})
        cells = [c for c in cal["cells"] if c["day"] == want.day and not c.get("outside") and not c.get("disabled")]
        cells = [c for c in cells if not c.get("date") or c.get("date") == want.isoformat()] or cells
        if not cells:
            raise StepFailure("value_not_set", f"Day {want.day} not available in calendar", {"element": d.model_dump()})
        cell = cells[0]
        await self.click(cell["rect"]["x"] + cell["rect"]["w"] / 2, cell["rect"]["y"] + cell["rect"]["h"] / 2)
        await self.settle(200)
        if await self._date_ok(step.target, want, d.fp if d.tag in {"input", "textarea"} else None):
            return d
        raise StepFailure("value_not_set", "Clicked the day but the field did not update", {"element": d.model_dump()})

    # ---- ranges ------------------------------------------------------------------------

    _UP = re.compile(r"^\s*[+▲▴↑⌃›>]\s*$|\b(increase|increment|more|add one|plus|up)\b", re.I)
    _DOWN = re.compile(r"^\s*[-−–▼▾↓⌄‹<]\s*$|\b(decrease|decrement|less|fewer|remove one|minus|down)\b", re.I)

    async def _set_spin(self, d: ElementDescriptor, want: str) -> ElementDescriptor:
        """A spin button, as a mouse user sets it: type into it when it is editable, else click its own increase and
        decrease buttons (the nearest ones on the same row) until it shows the value."""
        def num(st: dict[str, Any]) -> float | None:
            for k in ("valuenow", "value"):
                try:
                    return float(str(st.get(k)).replace(",", ""))
                except (TypeError, ValueError):
                    continue
            return None
        st = await self.obs.state(d.fp)
        if want in {"max", "min"}:
            want = str(st.get("valuemax" if want == "max" else "valuemin") or "")
        try:
            target = float(want)
        except ValueError as exc:
            raise StepFailure("error", f"Unsupported spin button value '{want}'") from exc
        if st.get("editable"):
            await self.click_el(d)
            await self.press("ControlOrMeta+a")
            await self.type(want)
            await self.settle(120)
            if num(await self.obs.state(d.fp)) == target:
                return d
        r = d.rect
        assert r is not None
        near = [c for c in await self.obs.candidates() if c.visible and c.fp != d.fp and c.rect is not None
                and (c.interactive or c.pointer_only) and abs((c.rect.y + c.rect.h / 2) - (r.y + r.h / 2)) < max(24.0, r.h)
                and (c.rect.x + c.rect.w >= r.x - 90) and (c.rect.x <= r.x + r.w + 90)]
        def label(c: ElementDescriptor) -> str:
            return (c.name or c.text or c.title or "").strip()
        ups = sorted([c for c in near if self._UP.search(label(c))], key=lambda c: abs(c.rect.x - r.x))  # type: ignore[union-attr]
        downs = sorted([c for c in near if self._DOWN.search(label(c))], key=lambda c: abs(c.rect.x - r.x))  # type: ignore[union-attr]
        for _ in range(80):
            v = num(await self.obs.state(d.fp))
            if v is None:
                break
            if abs(v - target) < 1e-9:
                return d
            btn = (ups if target > v else downs)[:1]
            if not btn:
                break
            await self.click_el(btn[0])
            await self.settle(60)
            if num(await self.obs.state(d.fp)) == v:
                break  # the button did not move the value
        raise StepFailure("value_not_set", f"Could not set {d.short()} to {want} by typing or its +/- buttons",
                          {"element": d.model_dump()})

    async def do_set_range(self, step: TaskStep) -> ElementDescriptor:
        d = await self.resolve(step.target)
        want = (step.value or "max").lower()
        if d.rect is None:
            raise StepFailure("not_found", f"{d.short()} has no position")
        cx, cy = d.rect.x + d.rect.w / 2, d.rect.y + d.rect.h / 2
        if d.role == "spinbutton" or (d.tag == "input" and d.type == "number"):
            return await self._set_spin(d, want)
        if want in {"max", "min"}:
            x2 = VIEWPORT_W - 2 if want == "max" else 1
            await self._gw.act(MouseDrag(x1=cx, y1=cy, x2=x2, y2=cy))
            if self._result is not None:
                self._result.actions += 1
            await self.settle(200)
            st = await self.obs.state(d.fp)
            limit = st.get("valuemax" if want == "max" else "valuemin")
            if st.get("valuenow") is not None and limit is not None and str(st.get("valuenow")) != str(limit):
                raise StepFailure("value_not_set", f"Dragging left {d.short()} at {st.get('valuenow')}", {"element": d.model_dump()})
            return d
        try:
            target_val = float(want)
        except ValueError as exc:
            raise StepFailure("error", f"Unsupported range value '{step.value}'") from exc
        st = await self.obs.state(d.fp)
        lo, hi = float(st.get("valuemin") or 0), float(st.get("valuemax") or 100)
        if d.rect.w > 40:  # the element is the track
            x = d.rect.x + (target_val - lo) / (hi - lo) * d.rect.w
            await self._gw.act(MouseDrag(x1=cx, y1=cy, x2=x, y2=cy))
            await self.settle(150)
        else:
            # The element is the thumb. A mouse user always drags it, even to the value it already shows (pages may
            # count only a pointer gesture as a choice). Pixels per unit are learnt from the first move.
            ppu: float | None = None
            for i in range(10):
                st = await self.obs.state(d.fp)
                if st.get("valuenow") is None or not st.get("rect"):
                    break
                v = float(st["valuenow"])
                if i > 0 and abs(v - target_val) < 1e-9:
                    return d
                r = st["rect"]
                x1, y1 = r["x"] + r["w"] / 2, r["y"] + r["h"] / 2
                gap = target_val - v
                dx = 0.0 if abs(gap) < 1e-9 else (gap * ppu if ppu else math.copysign(30.0, gap))
                await self._gw.act(MouseDrag(x1=x1, y1=y1, x2=max(1.0, min(VIEWPORT_W - 2.0, x1 + dx)), y2=y1, steps=10))
                if self._result is not None:
                    self._result.actions += 1
                await self.settle(150)
                v2 = float((await self.obs.state(d.fp)).get("valuenow") or v)
                if dx and v2 != v:
                    ppu = abs(dx) / abs(v2 - v)
                if abs(gap) < 1e-9 and abs(v2 - target_val) < 1e-9:
                    return d
        st = await self.obs.state(d.fp)
        if st.get("valuenow") is not None and abs(float(st["valuenow"]) - target_val) < 1e-9:
            return d
        raise StepFailure("value_not_set", f"Could not drag {d.short()} to {want}", {"element": d.model_dump()})
