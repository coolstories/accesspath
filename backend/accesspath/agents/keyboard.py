"""Keyboard-only agent.

Perceives the page like a sighted keyboard user (visible text, the focused element and its
state) and acts only through keys the KEYBOARD_ONLY_POLICY permits. The executor rejects
anything else, so even a bug here cannot click, script or programmatically focus.

Widget strategies follow the WAI-ARIA Authoring Practices keyboard conventions
(https://www.w3.org/WAI/ARIA/apg/), not the implementation of any benchmark page.
"""

from __future__ import annotations

import asyncio
import time
from datetime import date
from typing import Any

from accesspath.agents.base import BaseAgent, StepFailure, drop_point, gesture_of
from accesspath.models import AgentMode, ElementDescriptor, SweepRecord, TaskStep
from accesspath.targeting import (
    EXACT,
    MATCH,
    context_score,
    rank,
    format_date_like,
    label_norm,
    parse_date,
    score,
    similarity,
    value_contains,
    typed_value_matches,
    value_matches,
)

MAX_SWEEP_PRESSES = 160
WRAPPER_ROLES = {"button", "link", "option", "menuitem", "tab", "treeitem", "gridcell"}
COMPOSITE_ITEM_ROLES = {"tab", "menuitem", "menuitemradio", "menuitemcheckbox", "option", "treeitem", "gridcell", "radio"}
STUCK_LIMIT = 6
# Focus inside an embedded frame (a video player, a map) or a native media element's built-in controls moves between
# controls the page cannot see, while the page still reports the frame or media element as focused: a keyboard user Tabs
# through them and out. Only this many presses on one such element count as stuck (Phase 7: Deque Mars' YouTube player
# and UW's <video controls> were taken for one-element traps).
FRAME_STUCK_LIMIT = 60
# Tab presses per direction to reach a frame layer's dismissal control (Phase 8g)
FRAME_TAB_LIMIT = 80
FRAME_TAGS = {"iframe", "frame", "video", "audio"}
OPTION_ROLES = {"option", "menuitem", "menuitemradio", "menuitemcheckbox", "treeitem", "gridcell"}
WIDGET_ROLES = {"button", "link", "checkbox", "radio", "switch", "tab", "menuitem", "menuitemradio", "menuitemcheckbox",
                "option", "combobox", "textbox", "searchbox", "slider", "spinbutton", "gridcell", "treeitem", "listbox"}
NATIVE_CONTROL_TAGS = {"a", "button", "input", "select", "textarea", "summary"}
TOGGLE_ROLES = {"radio", "checkbox", "switch"}


def _no_handler_of_its_own(c: ElementDescriptor) -> bool:
    """A part of a control (a shape, an icon, a caption) rather than a control: no activation or key handler of its own,
    no widget role, not a native control. (A pointer cursor is inherited from the control and says nothing.)"""
    ev = c.evidence or {}
    return not ev.get("activate") and not ev.get("keys") and (c.role or "") in {"", "img", "presentation", "none", "graphics-symbol",
                                                                                   "graphics-document", "generic"} \
        and c.tag not in {"a", "button", "input", "select", "textarea", "summary"}


def caption_only(d: ElementDescriptor) -> bool:
    """A heading or caption that holds focus only because the page moved it there (a `tabindex=-1` heading focused
    after "Continue"). It names a section; it is not a control, so it is never accepted as the element a step
    operates, even when its text matches the step's target exactly."""
    if d.tag in NATIVE_CONTROL_TAGS or d.role in WIDGET_ROLES or d.editable:
        return False
    ev = d.evidence or {}
    if ev.get("activate") or ev.get("keys"):
        return False
    return d.role == "heading" or (d.tabindex is not None and d.tabindex < 0)


class KeyboardAgent(BaseAgent):
    mode = AgentMode.KEYBOARD
    _equiv_holder: ElementDescriptor | None = None
    _exact_fps: list[str] = []  # elements that exactly match the current target before focus  # the value-holding control the last equivalent route reached

    # ------------------------------------------------------------------ locating targets

    def _score(self, target: str, d: ElementDescriptor, group_ok: bool) -> float:
        s = score(target, d)
        demote = getattr(self, "_demote", None)
        if demote is not None and demote(d):
            s = min(s, MATCH - 0.01)  # same name, but another element can take this action
        if group_ok and d.group_label and similarity(target, d.group_label) >= EXACT:
            s = max(s, 1.0)
        return s

    async def sweep(
        self, target: str, direction: str, best_visible: float, group_ok: bool, accept: Any = None
    ) -> tuple[SweepRecord, ElementDescriptor | None]:
        t0 = time.monotonic()
        rec, found = await self._sweep(target, direction, best_visible, group_ok, accept)
        if found is None and rec.presses:
            # A finished sweep that did not find the target: the step goes on to its next sweeps (backward, after
            # Escape), each about as long on this page. It asks for their time instead of being cut off mid-proof.
            self.request_time(2.0 * (time.monotonic() - t0) + 5.0)
        return rec, found

    async def _sweep(
        self, target: str, direction: str, best_visible: float, group_ok: bool, accept: Any = None
    ) -> tuple[SweepRecord, ElementDescriptor | None]:
        key = "Tab" if direction == "forward" else "Shift+Tab"
        rec = SweepRecord(direction=direction, outcome="limit")
        start = await self.obs.focused()
        prev = start.fp if start else "BODY"
        rec.stops.append(prev)
        rec.stop_labels.append(start.short() if start else "document")
        first_seen: dict[str, int] = {prev: 0}
        same = 0
        partial: tuple[float, ElementDescriptor] | None = None
        budget, extra = MAX_SWEEP_PRESSES, 0
        while budget > 0:
            budget -= 1
            await self.press(key)
            rec.presses += 1
            d = await self.obs.focused()
            fp = d.fp if d else "BODY"
            if d is not None and d.tag in FRAME_TAGS and fp == prev and extra < FRAME_STUCK_LIMIT:
                budget += 1  # a stop inside an embedded frame: not one of the page's own stops
                extra += 1
            if d is not None and d.tag in FRAME_TAGS:
                self._frame_fps = getattr(self, "_frame_fps", set()) | {fp}
            if fp == prev:
                same += 1
                if same >= (FRAME_STUCK_LIMIT if d is not None and d.tag in FRAME_TAGS else STUCK_LIMIT):
                    rec.outcome = "stuck"
                    rec.cycle = [fp]
                    rec.includes_body = fp == "BODY"
                    return rec, None
                continue
            same = 0
            self.observe_stop(d)
            if fp in first_seen:
                j = first_seen[fp]
                rec.cycle = rec.stops[j:]
                rec.includes_body = "BODY" in rec.cycle
                rec.outcome = "cycle"
                if partial is not None and partial[0] >= best_visible - 0.05:
                    found = await self._go_to(partial[1].fp, key, len(rec.cycle) + 3)
                    if found is not None:
                        rec.outcome = "found"
                        return rec, found
                return rec, None
            first_seen[fp] = len(rec.stops)
            rec.stops.append(fp)
            rec.stop_labels.append(d.short() if d else "document")
            prev = fp
            if d is None:
                continue
            if accept is not None:
                # A known control (a semantic owner, a member of a radio group): only that counts.
                if accept(d):
                    rec.outcome = "found"
                    return rec, d
                continue
            if caption_only(d):
                continue
            s = self._score(target, d, group_ok)
            if s >= EXACT:
                rec.outcome = "found"
                return rec, d
            if fp in getattr(self, "_exact_fps", ()) and not (self._demote is not None and self._demote(d)):
                # The very element the target names before it is focused: focusing it can change its own text (a menu
                # trigger whose panel opens inside it on focus reads "Deals Special offers").
                rec.outcome = "found"
                return rec, d
            if (getattr(self, "_visible_fps", None) and best_visible >= EXACT
                    and (d.tag in {"button", "a"} or d.role in WRAPPER_ROLES)
                    and await self.obs.contains(d.fp, self._visible_fps)):
                rec.outcome = "found"
                return rec, d
            if s >= MATCH and (partial is None or s > partial[0]):
                partial = (s, d)
        return rec, None

    async def _go_to(self, fp: str, key: str, limit: int) -> ElementDescriptor | None:
        for _ in range(limit):
            d = await self.obs.focused()
            if d is not None and d.fp == fp:
                return d
            await self.press(key)
        d = await self.obs.focused()
        return d if d is not None and d.fp == fp else None

    async def reach(self, target: str, group_ok: bool = False, want: Any = None, accept: Any = None) -> ElementDescriptor:
        try:
            return await self._reach_named(target, group_ok, want, accept)
        except StepFailure as exc:
            st = self._cur_step
            # A drop destination with no readable name (the planner's own description of a spot): the keyboard user
            # goes to the element the mouse user dropped on (the step's value_anchor), as the standard agent does.
            if (exc.kind == "not_found" and accept is None and st is not None and st.action == "drag"
                    and st.value_anchor and target != st.target):
                anc = st.value_anchor
                self.note(f"destination '{target}' has no readable name; going to the element the mouse user dropped on")
                return await self._reach_named(target, group_ok, None, lambda d: d.fp == anc)
            raise

    async def _reach_named(self, target: str, group_ok: bool = False, want: Any = None, accept: Any = None) -> ElementDescriptor:
        """Move keyboard focus to the element a sighted user would identify as `target`.

        `want` (optional predicate): when several visible elements share the name and one of them can take the
        step's action (a <select> named like a tab, say), the others are not accepted as the target."""
        await self.handle_interruptions(target)
        visible = await self.visible_matches(target)
        for _ in range(2):
            # Content that loads a moment after the previous step (slots fetched after a choice): the standard agent
            # waits for it the same way (three looks, 300 ms apart) before deciding the target is not there.
            if visible and visible[0][0] >= EXACT:
                break
            await self.settle(300)
            visible = await self.visible_matches(target)
        if (not visible or visible[0][0] < EXACT) and accept is None and self._may_reveal(target):
            if await self._reveal_keys(target, visible):
                visible = await self.visible_matches(target)
        self._demote = None
        if want is not None and any(sc >= EXACT and not want(c) for sc, c in visible):
            # A same-named element that cannot take the step's action is never accepted in place of the target, even
            # when the one that can has not been recognised yet (live1, Wikipedia: "Search" the button, before the
            # page's search field had loaded; typing into the button is not a keyboard barrier).
            self._demote = lambda d: not want(d)
            visible = [(sc, c) for sc, c in visible if want(c)] + [(sc, c) for sc, c in visible if not want(c)]
            anc = self.target_anchor(target) if accept is None else None
            if anc and not any(sc >= EXACT and want(c) for sc, c in visible) \
                    and any(c.fp == anc and want(c) for _, c in visible):
                # The name matches only elements that cannot take the action, and the element the operator acted on
                # (the step's anchor) can: that element is the target, reached with keys like any other.
                accept = lambda d, a=anc: d.fp == a
        anchor = self.target_anchor(target) if accept is None else None
        if anchor and visible and visible[0][1].fp == anchor and visible[0][0] >= EXACT \
                and any(sc >= EXACT and c.fp != anchor for sc, c in visible):
            # Same visible text on several elements: the one the operator acted on is the target. The others are not
            # accepted in its place (the keyboard user must reach THAT one).
            prev_a = self._demote
            keep = {anchor, visible[0][1].owner_fp}  # the anchored caption's own control is the same target
            # So is an option that holds the anchored link or text (a suggestion whose content is a link): fingerprints
            # are selector paths, so a containing element's is the anchor's prefix.
            holders = [(sc, c) for sc, c in visible[1:] if sc >= EXACT and c.role in OPTION_ROLES
                       and anchor.startswith(c.fp + " > ")]
            keep |= {c.fp for _, c in holders}
            # Phase 8i (live9 Stats NZ): a same-named element INSIDE the anchored one, or one the anchor owns, is its
            # keyboard handle (a role=tab list item whose link takes focus), the same target; it is not demoted either.
            inner = anchor + " > "
            self._demote = lambda d, prev=prev_a, k=keep, i=inner, a=anchor: (prev is not None and prev(d)) or (
                d.fp not in k and not d.fp.startswith(i) and d.owner_fp != a and score(target, d) >= EXACT)
            visible = [visible[0]] + holders + [(sc, c) for sc, c in visible[1:] if sc < EXACT]
        ctx = self.target_context(target)
        if ctx and any(sc >= EXACT and context_score(ctx, c) >= MATCH for sc, c in visible) \
                and any(sc >= EXACT and context_score(ctx, c) < MATCH for sc, c in visible):
            # Same name in several places: only the one in the named context is the target ("Select" in "Wheels").
            prev = self._demote
            self._demote = lambda d, prev=prev: (prev is not None and prev(d)) or context_score(ctx, d) < MATCH
        try:
            return await self._reach(target, group_ok, visible, accept)
        finally:
            self._demote = None

    async def _reach(self, target: str, group_ok: bool, visible: list[tuple[float, ElementDescriptor]],
                     accept: Any = None) -> ElementDescriptor:
        best_visible = visible[0][0] if visible else 0.0
        # The best visible matches: focus on an interactive element that CONTAINS one of them (a button wrapping a
        # caption, a card link around a heading) reaches the target.
        # Only plain text counts: if the target is a control itself (even a pointer-only one inside a link), focusing
        # its wrapper does not operate it.
        self._visible_fps = [c.fp for sc, c in visible if sc >= best_visible - 0.05
                             and not c.interactive and not c.pointer_only and c.tag != "label"][:4]
        self._exact_fps = [c.fp for sc, c in visible if sc >= EXACT and (c.interactive or c.pointer_only)][:4]
        current = await self.obs.focused()
        if current is not None and (accept(current) if accept is not None
                                    else not caption_only(current) and self._score(target, current, group_ok) >= EXACT):
            return current
        self._ad_option = None
        if accept is None and current is not None and current.role == "combobox" and visible and visible[0][0] >= EXACT \
                and any(sc >= EXACT and c.role in OPTION_ROLES for sc, c in visible[:6]):
            # The target is an option of the open popup, or a link or text inside one (an equally good match: a
            # suggestion whose content is a link; live1 Wikipedia). Only an option the combobox itself makes active is
            # returned, so nothing outside its popup is reached this way.
            found = await self._arrow_to_option(target, current, group_ok)
            if found is not None:
                return found
        if accept is None and current is not None and visible and visible[0][0] >= EXACT \
                and visible[0][1].role in COMPOSITE_ITEM_ROLES and current.role in COMPOSITE_ITEM_ROLES:
            # Focus is already inside the widget that holds the target (a menu that opened with its first item
            # focused): a keyboard user moves with the arrow keys there; a Tab would leave it.
            comp = await self.obs.composite_of(visible[0][1].fp)
            if comp and comp.get("focus_inside"):
                found = await self._steer_in_composite(target, visible[0][1], group_ok, comp,
                                                       min(60, int(comp.get("items") or 10) + 2))
                if found is not None:
                    return found
        sweeps: list[SweepRecord] = []
        for direction in ("forward", "backward"):
            rec, found = await self.sweep(target, direction, best_visible, group_ok, accept)
            sweeps.append(rec)
            if self._result is not None:
                self._result.sweeps.append(rec)
            if found is not None:
                return found
            if direction == "forward" and visible:
                # A specific element (the tab that opens a panel) inside a composite with one Tab stop is reached the
                # same way: Tab into the widget, then the arrow keys.
                item = visible[0][1] if accept is None else next((c for _, c in visible if accept(c)), None)
                if item is not None:
                    self._comp_accept = accept
                    try:
                        found = await self._reach_in_composite(target, item, group_ok)
                    finally:
                        self._comp_accept = None
                    if found is not None:
                        return found
        if visible and accept is None:
            found = await self._arrow_from_opener(target, visible[0][1], group_ok)
            if found is not None:
                return found
        # Bounded recovery: Escape closes most transient UI and is the conventional way out of
        # composite widgets; then one more forward sweep. Escape can also close what shows the target (a dialog), so
        # the evaluator records the target's evidence first.
        if visible and self.ctx.on_failure is not None:
            try:
                await self.ctx.on_failure(StepFailure("unreachable", "", {"visible_candidate": visible[0][1].model_dump()}))
            except Exception:
                pass
        await self.press("Escape")
        await self.settle(150)
        rec, found = await self.sweep(target, "forward", best_visible, group_ok, accept)
        sweeps.append(rec)
        if self._result is not None:
            self._result.sweeps.append(rec)
        if found is not None:
            self.note("target reached only after pressing Escape")
            return found
        raise self._reach_failure(target, sweeps, visible)

    async def _arrow_from_opener(self, target: str, item: ElementDescriptor, group_ok: bool) -> ElementDescriptor | None:
        """Phase 8h (live8 ONS): a menu whose items are out of the Tab order (tabindex=-1) and which the page enters
        with the arrow keys from its trigger. Tab to the trigger (the nearest tabbable element before the target in its
        container), then ArrowDown, then (from the trigger again) ArrowRight, as a keyboard user tries on a menu."""
        if item.interactive is False and item.pointer_only is False:
            return None
        opener = await self.obs.opener_of(item.fp)
        if not opener:
            return None
        ofp = opener["fp"]
        for key in ("ArrowDown", "ArrowRight"):
            now = await self.obs.focused()
            if now is None or now.fp != ofp:
                rec, at = await self.sweep(opener.get("name") or target, "forward", 0.0, False, lambda d, f=ofp: d.fp == f)
                if self._result is not None:
                    self._result.sweeps.append(rec)
                if at is None:
                    return None
            seen: set[str] = set()
            for _ in range(15):
                await self.press(key)
                await self.settle(80)
                cur = await self.obs.focused()
                if cur is None or cur.fp in seen:
                    break
                seen.add(cur.fp)
                if self._score(target, cur, group_ok) >= EXACT:
                    self.note(f"reached '{target}' with {key} from '{opener.get('name') or ofp}' (a menu the page "
                              "enters with the arrow keys; its items are out of the Tab order)")
                    return cur
        return None

    async def _arrow_to_option(self, target: str, combo: ElementDescriptor, group_ok: bool) -> ElementDescriptor | None:
        """A combobox keeps focus in its input while its popup is open; the options are reached with the arrow keys
        (aria-activedescendant, or focus moving into the listbox), never with Tab."""
        seen: set[str] = set()
        for _ in range(40):
            await self.press("ArrowDown")
            await self.settle(80)
            opt = await self._current_option(combo.fp)
            if opt is None or opt.fp in seen:
                return None
            seen.add(opt.fp)
            if self._score(target, opt, group_ok) >= EXACT:
                focus = await self.obs.focused()
                if focus is not None and focus.fp != opt.fp:
                    self._ad_option = opt.fp  # focus stays in the combobox: Enter selects (Space would type)
                    self._ad_in_text = True
                self.note(f"reached option '{target}' from {combo.short()} with ArrowDown")
                return opt
        return None

    def _is_item(self, target: str, cur: ElementDescriptor, group_ok: bool) -> bool:
        acc = getattr(self, "_comp_accept", None)
        return bool(acc(cur)) if acc is not None else self._score(target, cur, group_ok) >= EXACT

    async def _reach_in_composite(self, target: str, item: ElementDescriptor, group_ok: bool) -> ElementDescriptor | None:
        """Composite widgets (tabs, menus, listboxes, trees, grids, toolbars) keep ONE Tab stop (roving tabindex or
        aria-activedescendant); a keyboard user Tabs into the widget and moves with the arrow keys."""
        if item.role not in COMPOSITE_ITEM_ROLES:
            return None
        comp = await self.obs.composite_of(item.fp)
        if not comp:
            return None
        if comp.get("controller"):
            found = await self._via_controller(target, comp["controller"], group_ok)
            if found is not None:
                return found
            comp = await self.obs.composite_of(item.fp) or comp
        if not comp.get("focus_inside"):
            visited: set[str] = set()
            for _ in range(MAX_SWEEP_PRESSES // 2):
                await self.press("Tab")
                comp = await self.obs.composite_of(item.fp)
                if comp is None:
                    return None
                if comp.get("focus_inside"):
                    break
                cur = await self.obs.focused()
                key = cur.fp if cur is not None else "BODY"
                if key in visited:
                    return None  # a full Tab cycle without entering the widget
                visited.add(key)
            else:
                return None
        limit = min(60, int(comp.get("items") or 10) + 2)
        found = await self._steer_in_composite(target, item, group_ok, comp, limit)
        if found is not None:
            return found
        horizontal = comp.get("role") in {"tablist", "menubar", "toolbar"}
        for key in (("ArrowRight", "ArrowLeft") if horizontal else ("ArrowDown", "ArrowUp")) + \
                   (("ArrowDown", "ArrowUp") if horizontal else ("ArrowRight", "ArrowLeft")):
            seen: set[str] = set()
            for _ in range(limit):
                cur = await self._composite_current()
                if cur is not None and self._is_item(target, cur, group_ok):
                    self.note(f"reached '{target}' inside a {comp.get('role')} with Tab and {key}")
                    return cur
                if cur is None or cur.fp in seen:
                    break
                seen.add(cur.fp)
                await self.press(key)
                await self.settle(80)
        return None

    async def _via_controller(self, target: str, ctl_fp: str, group_ok: bool) -> ElementDescriptor | None:
        """The widget is operated from another element (a combobox input that controls an always-visible listbox):
        Tab to that element, then reach the option with the arrow keys from there."""
        visited: set[str] = set()
        for _ in range(MAX_SWEEP_PRESSES // 2):
            cur = await self.obs.focused()
            if cur is not None and cur.fp == ctl_fp:
                return await self._arrow_to_option(target, cur, group_ok)
            key = cur.fp if cur is not None else "BODY"
            if key in visited:
                return None
            visited.add(key)
            await self.press("Tab")
            await self.settle(60)
        return None

    async def _composite_current(self) -> ElementDescriptor | None:
        """The item a keyboard user is on inside a composite widget: the focused element, or, when focus stays on the
        widget and it names an active descendant (aria-activedescendant), that descendant."""
        f = await self.obs.focused()
        if f is not None and f.activedescendant:
            st = await self._state(f.activedescendant)
            if st.get("exists"):
                opt = ElementDescriptor.model_validate(st)
                self._ad_option = opt.fp
                self._ad_in_text = bool(f.editable or f.tag in {"input", "textarea"})
                return opt
        return f

    async def _steer_in_composite(self, target: str, item: ElementDescriptor, group_ok: bool, comp: dict[str, Any],
                                  limit: int) -> ElementDescriptor | None:
        """Move toward the target item with the arrow key pointing at it on screen, as a sighted keyboard user does in
        a grid (a date picker: down by weeks, across by days) or a list. Stops when the target is reached or no key moves
        the current item any more."""
        if item.rect is None:
            return None
        tx, ty = item.rect.x + item.rect.w / 2, item.rect.y + item.rect.h / 2
        seen: set[str] = set()
        for _ in range(limit * 2):
            cur = await self._composite_current()
            if cur is None:
                return None
            if self._is_item(target, cur, group_ok):
                self.note(f"reached '{target}' inside a {comp.get('role')} with the arrow keys")
                return cur
            if cur.rect is None or cur.fp in seen:
                return None
            seen.add(cur.fp)
            cx, cy = cur.rect.x + cur.rect.w / 2, cur.rect.y + cur.rect.h / 2
            keys: list[str] = []
            if abs(ty - cy) > max(cur.rect.h, 4) / 2:
                keys.append("ArrowDown" if ty > cy else "ArrowUp")
            if abs(tx - cx) > max(cur.rect.w, 4) / 2:
                keys.append("ArrowRight" if tx > cx else "ArrowLeft")
            if not keys:
                return None  # on top of the target's position without matching it
            moved = False
            undo = {"ArrowDown": "ArrowUp", "ArrowUp": "ArrowDown", "ArrowRight": "ArrowLeft", "ArrowLeft": "ArrowRight"}
            for i, key in enumerate(keys):
                await self.press(key)
                await self.settle(80)
                nxt = await self._composite_current()
                if nxt is None or nxt.fp == cur.fp:
                    continue
                gone = await self._state(item.fp)
                if i + 1 < len(keys) and (not gone.get("visible") or (item.name and gone.get("name") != item.name)):
                    # The move took the widget past the target (a date grid turned to the next month): it was the
                    # wrong way round; go back and try the other direction.
                    await self.press(undo[key])
                    await self.settle(80)
                    continue
                moved = True
                break
            if not moved:
                return None
        return None

    def _reach_failure(self, target: str, sweeps: list[SweepRecord], visible: list[tuple[float, ElementDescriptor]]) -> StepFailure:
        trapped = [s for s in sweeps if s.outcome == "stuck" or (s.outcome == "cycle" and not s.includes_body)]
        evidence: dict[str, Any] = {
            "target": target,
            "visible_candidate": visible[0][1].model_dump() if visible else None,
            "sweeps": [s.model_dump() for s in sweeps],
        }
        if len(trapped) == len(sweeps) and trapped:
            region = sorted({fp for s in trapped for fp in s.cycle})
            evidence["trap_region"] = region
            frames = set(getattr(self, "_frame_fps", set()))
            if region and set(region) <= frames:
                # Focus stayed in an embedded frame or media element whose controls the page cannot see: a trap there
                # cannot be told from a long run of its own controls. Not evidence of a barrier on the page under test.
                return StepFailure(
                    "error",
                    f"Keyboard focus stayed inside an embedded frame or media player ({len(region)}) for {FRAME_STUCK_LIMIT} presses; its "
                    f"content cannot be inspected, so neither a trap nor '{target}' could be established",
                    evidence,
                )
            return StepFailure(
                "trap",
                f"Keyboard focus could not leave a region of {len(region)} element(s) using Tab, Shift+Tab or Escape; "
                f"'{target}' was never reached",
                evidence,
            )
        if visible:
            return StepFailure(
                "unreachable",
                f"'{target}' is visible ({visible[0][1].short()}) but never received focus in forward and backward Tab sweeps",
                evidence,
            )
        return StepFailure("not_found", f"No visible element matching '{target}' was found", evidence)

    # ------------------------------------------------------------------ interruptions

    async def dismiss(self, dialog: dict[str, Any], target: str) -> None:
        sig0 = await self.obs.signature()
        await self.press("Escape")
        await self.settle(150)
        if (await self.obs.signature()).get("dialogs", 0) < sig0.get("dialogs", 0):
            self.note("dismissed an overlay with Escape")
            return
        controls = self.dismiss_controls(dialog)
        if not controls:
            return
        control = controls[0]
        label = control.name or control.text or control.title
        try:
            d = await self.reach_plain(label)
        except StepFailure as exc:
            raise StepFailure(
                "obstructed",
                f"An overlay ({dialog.get('name') or dialog.get('role')}) blocks the page and its '{label}' control "
                f"could not be reached by keyboard ({exc.kind})",
                {"dialog": {k: dialog.get(k) for k in ("fp", "role", "name", "modal", "text")}, "control": control.model_dump(), **exc.evidence},
            ) from exc
        await self.activate_focused(d)
        await self.settle(200)
        self.note(f"dismissed an overlay via '{label}'")

    async def dismiss_frame(self, layer: Any, control: dict[str, Any]) -> None:
        """Tab (then Shift+Tab) until focus inside the layer's frame is on its dismissal control, then Enter. A layer
        the keyboard cannot dismiss obstructs the task, as a dialog's would."""
        from accesspath.browser.frames import blocks, focused_name

        want = label_norm(control["name"])
        for key in ("Tab", "Shift+Tab"):
            for _ in range(FRAME_TAB_LIMIT):
                await self.press(key)
                if label_norm(await focused_name(layer) or "") == want:
                    await self.press("Enter")
                    await self.settle(400)
                    if not await blocks(self.obs._page, layer.fp):
                        self.note(f"dismissed a layer in a frame ({layer.title or 'untitled'}) via '{control['name']}'")
                        return
                    break
        raise StepFailure(
            "obstructed",
            f"A layer in a frame ({layer.title or 'untitled'}) covers the page and its '{control['name']}' control could "
            f"not be reached or used by keyboard",
            {"frame_layer": {"fp": layer.fp, "title": layer.title}, "control": control},
        )

    async def reach_plain(self, target: str) -> ElementDescriptor:
        visible = await self.visible_matches(target)
        best_visible = visible[0][0] if visible else 0.0
        sweeps = []
        for direction in ("forward", "backward"):
            rec, found = await self.sweep(target, direction, best_visible, False)
            sweeps.append(rec)
            if self._result is not None:
                self._result.sweeps.append(rec)
            if found is not None:
                return found
        raise self._reach_failure(target, sweeps, visible)

    # ------------------------------------------------------------------ step handlers

    async def perform(self, step: TaskStep) -> ElementDescriptor | None:
        handler = {
            "fill": self.do_fill,
            "select": self.do_select,
            "choose": self.do_choose,
            "check": self.do_check,
            "set_date": self.do_set_date,
            "set_range": self.do_set_range,
            "drag": self.do_drag,
            "activate": self.do_activate,
            "hover": self.do_hover,
            "point": self.do_point,
            "press": self.do_press,
        }[step.action]
        try:
            owned = await self._via_owner(step)
            if owned is not None:
                return owned
            return await handler(step)
        except StepFailure as exc:
            if self.ctx.extra.get("equivalence") and exc.kind in {"unreachable", "no_effect", "value_not_set", "not_found", "obstructed"}:
                if step.effect_set == [] and step.action in {"point", "drag", "hover"}:
                    # The mouse user's gesture changed no value on the page (a click on a taken slot, a drag that a later
                    # step overrode). Its result is reproduced by not making it. Provisional like every equivalent
                    # route: the barrier clears only if the whole run completes with the mouse user's exact submission.
                    self._record_equivalent(step, exc, ["the mouse user's gesture changed no value; not repeated"], None)
                    return None
                done = await self.equivalent_by_effect(step, exc)
                if done is not None:
                    return done
            if exc.kind not in {"unreachable", "no_effect", "value_not_set", "not_found"} or not step.effect:
                raise
            self._equiv_holder = None
            done = await self.equivalent_route(step)
            if done is not None:
                return done
            holder = self._equiv_holder
            # Only when the target never appeared in any attempt of this step: if an earlier attempt saw it (and then a
            # recovery closed what showed it), its absence now says nothing about keyboard access.
            if exc.kind == "not_found" and holder is not None and all(k == "not_found" for k in getattr(self, "step_failures", [])):
                # The control the standard agent used never appeared for the keyboard user (it is revealed only by a
                # pointer action), and the control that holds the value was focused but could not be set with keys.
                want = (step.effect or {}).get("value", "")
                raise StepFailure("value_not_set",
                                  f"'{step.target}' never appeared for the keyboard user, and {holder.short()} was focused "
                                  f"but could not be set to '{want}' with the keyboard",
                                  {**exc.evidence, "equivalent_holder": holder.fp, "target_never_appeared": True}) from exc
            raise

    # ---- collapsed sections (Phase 5) ------------------------------------------------------

    def _may_reveal(self, target: str) -> bool:
        st = getattr(self, "_cur_step", None)
        return st is not None and target in {st.target, st.value} and not getattr(self, "_revealing", False)

    async def _reveal_keys(self, target: str, visible: list[tuple[float, ElementDescriptor]]) -> bool:
        """The target is inside a collapsed section: a keyboard user opens it with the control that opens it (Tab to
        the summary or the aria-expanded header, Enter or Space). If that control cannot be reached or operated by
        keyboard, that is the barrier, reported on that control."""
        self._revealing = True
        try:
            ranked = [(sc, c) for sc, c in rank(target, await self.obs.candidates(), self.target_context(target))]
            if ranked and ranked[0][0] >= EXACT and not ranked[0][1].visible:
                hidden = ranked[0][1]
                for r in await self.obs.revealers(hidden.fp):
                    try:
                        d = await self.reach(r.name or r.text or target, accept=lambda c, f=r.fp: c.fp == f)
                        await self.settle(120)
                        # Tabs that follow focus (APG automatic activation) open their panel as the arrow keys reach
                        # them: nothing is left to press.
                        if not (await self._state(hidden.fp)).get("visible"):
                            await self.activate_focused(d)
                    except StepFailure as exc:
                        raise StepFailure(exc.kind, f"'{target}' is inside a collapsed section, and the control that opens it "
                                          f"({r.short()}) could not be operated by keyboard: {exc.message}",
                                          {**exc.evidence, "element": r.model_dump(), "collapsed_target": hidden.short()}) from exc
                    await self.settle(150)
                    if (await self._state(hidden.fp)).get("visible"):
                        self.note(f"opened the collapsed section {r.short()} with the keyboard to reach '{target}'")
                        return True
                return False
            if ranked or visible:
                return False
            for c in [c for c in await self.obs.collapsed() if c.tag != "a"][:4]:
                try:
                    d = await self.reach(c.name or c.text or target, accept=lambda x, f=c.fp: x.fp == f)
                    await self.activate_focused(d)
                except StepFailure:
                    continue
                await self.settle(150)
                if any(sc >= EXACT for sc, _ in await self.visible_matches(target)):
                    self.note(f"opened the collapsed section {c.short()} with the keyboard and found '{target}'")
                    return True
                st = await self._state(c.fp)
                if st.get("expanded") == "true" and (await self.obs.focused() or c).fp == c.fp:
                    await self.press("Enter")
                    await self.settle(120)
            return False
        finally:
            self._revealing = False

    # ---- semantic owner ------------------------------------------------------------------

    async def _via_owner(self, step: TaskStep) -> ElementDescriptor | None:
        """The step names a caption, card or icon that stands for a radio, checkbox or switch (a radio card whose input
        is visually hidden, an svg label, the text inside an ARIA radio). A mouse user clicks the visual; a keyboard user
        operates the control it stands for, the way that control is operated: Tab into the radio group and move with
        the arrow keys, or Tab to the checkbox and press Space. Returns None when the step's target is not such a
        visual (the normal handler then runs)."""
        if step.action not in {"activate", "point", "check"}:
            return None
        await self.handle_interruptions(step.target)
        visible = await self.visible_matches(step.target)
        if not visible or visible[0][0] < EXACT:
            return None
        top = visible[0][0]
        for sc, c in visible:
            if sc < top - 0.05:
                break
            if c.owner_fp and c.owner_role in TOGGLE_ROLES:
                return await self._operate_owner(step, c)
            if c.owner_fp and c.owner_role in {"button", "link"} and step.action != "check" and _no_handler_of_its_own(c):
                # A part of a button or link (a shape in its picture, an icon, a caption) that has no handler of its
                # own: the mouse user's click on it is the control's click, so the keyboard user operates that control.
                return await self._activate_owner(step, c)
            if c.focus_owner_fp and not c.owner_fp and step.action != "check" and _no_handler_of_its_own(c):
                # A part of a focusable container with no role (a div with tabindex=0): focus lands on the container,
                # and the keyboard user presses Enter or Space there (Phase 8e: live5 census.gov header search).
                return await self._activate_owner(step, c.model_copy(update={
                    "owner_fp": c.focus_owner_fp, "owner_role": "focusable container", "owner_name": c.focus_owner_name}))
            if c.role in TOGGLE_ROLES and c.radio_group and (c.role == "radio" or (c.tabindex is not None and c.tabindex < 0)):
                # A radio in a group (native or ARIA): the group has one Tab stop and the arrow keys move within it, so a
                # radio that is not the stop is reached through its group, like its caption.
                return await self._operate_owner(step, c.model_copy(update={"owner_fp": c.fp, "owner_role": c.role,
                                                                           "owner_name": c.name}))
            if c.interactive and not c.owner_fp and c.tag != "label":
                return None  # the match is a control in its own right
        return None

    async def _activate_owner(self, step: TaskStep, seen: ElementDescriptor) -> ElementDescriptor:
        owner_fp = seen.owner_fp or ""
        self.note(f"'{step.target}' is part of {seen.owner_role} '{(seen.owner_name or '')[:60]}': operating that control")
        d = await self.reach(step.target, accept=lambda c: c.fp == owner_fp)
        sig0 = await self.obs.signature()
        for key in ("Enter", "Space"):
            await self.press(key)
            await self.settle(150)
            if self.changed(sig0, await self.obs.signature(), include_focus=False):
                return d
        raise StepFailure("no_effect", f"{d.short()} (the control '{step.target}' is part of) received focus but Enter and "
                          f"Space changed nothing", {"element": d.model_dump(), "keys": ["Enter", "Space"]})

    async def _operate_owner(self, step: TaskStep, seen: ElementDescriptor) -> ElementDescriptor:
        owner_fp, role, group = seen.owner_fp or "", seen.owner_role, seen.radio_group
        st = await self._state(owner_fp)
        owner = ElementDescriptor.model_validate(st) if st.get("exists") and st.get("fp") else None
        label = seen.owner_name or step.target
        self.note(f"'{step.target}' stands for {role} '{label[:60]}': operating that control")
        if role == "radio" and group:
            d = await self.reach(step.target, accept=lambda c: c.role == "radio" and c.radio_group == group)
            return await self._arrow_to_radio(d, owner_fp, group, owner or seen)
        d = await self.reach(step.target, accept=lambda c: c.fp == owner_fp)
        desired = None if step.action != "check" else (step.value or "true").lower() not in {"false", "off", "unchecked", "no"}
        before = (await self._state(d.fp)).get("checked")
        if desired is not None and before == desired:
            return d
        for key in ("Space",) if d.tag == "input" else ("Space", "Enter"):
            await self.press(key)
            await self.settle(120)
            now = (await self._state(d.fp)).get("checked")
            if (desired is None and now is not None and now != before) or (desired is not None and now == desired):
                return d
        raise StepFailure("no_effect", f"{d.short()} (the {role} '{step.target}' stands for) received focus but Space did not "
                          f"change its state", {"element": d.model_dump(), "keys": ["Space"]})

    async def _arrow_to_radio(self, d: ElementDescriptor, owner_fp: str, group: str, owner: ElementDescriptor) -> ElementDescriptor:
        """Within a radio group the arrow keys move (and usually select); Space selects the focused radio."""
        cur, seen = d, set()
        arrived_from: dict[str, Any] | None = None  # page signature before the key press that moved onto `cur`
        for _ in range(40):
            if cur.fp == owner_fp:
                st = await self._state(cur.fp)
                if st.get("checked") is True:
                    return cur
                sig0 = await self.obs.signature()
                await self.press("Space")
                await self.settle(120)
                st = await self._state(cur.fp)
                if st.get("checked") is True:
                    return cur
                if st.get("checked") is None:
                    # The radio exposes no checked state: a visible selection (by Space, or by the arrow key that
                    # moved here, as selection follows focus in a radio group) is the keyboard user's result.
                    if self.changed(sig0, await self.obs.signature(), include_focus=False) or \
                            (arrived_from is not None and self.changed(arrived_from, sig0, include_focus=False)):
                        self.note(f"radio {cur.short()} exposes no checked state; accepted a visible selection")
                        return cur
                raise StepFailure("no_effect", f"Space did not select radio {cur.short()}", {"element": cur.model_dump()})
            seen.add(cur.fp)
            nxt = None
            arrived_from = await self.obs.signature()
            for key in ("ArrowDown", "ArrowRight"):
                await self.press(key)
                await self.settle(80)
                nxt = await self.obs.focused()
                if nxt is not None and nxt.fp != cur.fp:
                    break
            if nxt is None or nxt.fp == cur.fp or nxt.radio_group != group:
                raise StepFailure("no_effect", f"Arrow keys did not move focus within the radio group from {cur.short()}",
                                  {"element": owner.model_dump(), "group": d.group_label})
            if nxt.fp in seen:
                break
            cur = nxt
        raise StepFailure("unreachable", f"{owner.short()} was never reached with Tab and the arrow keys within its group",
                          {"element": owner.model_dump(), "visible_candidate": owner.model_dump()})

    # ---- functional equivalence (Phase 5) -----------------------------------------------

    def _effect_step(self, eff: dict[str, str], holder: ElementDescriptor | None) -> TaskStep | None:
        kind, label, value = eff.get("kind"), (eff.get("label") or "").strip()[:200], eff.get("value") or ""
        if not label:
            return None
        if kind == "radio":
            return TaskStep(action="choose", target=label, value=value[:500] or None)
        if kind == "check":
            return TaskStep(action="check", target=label, value=value)
        if kind == "range":
            return TaskStep(action="set_range", target=label, value=value)
        if kind == "field":
            if holder is not None and (holder.tag == "select" or holder.role in {"combobox", "listbox"}):
                return TaskStep(action="select", target=label, value=value)
            if holder is not None and holder.type in {"date", "datetime-local", "month", "week", "time"}:
                return TaskStep(action="set_date", target=label, value=value)
            return TaskStep(action="fill", target=label, value=value)
        return None

    async def equivalent_by_effect(self, step: TaskStep, exc: StepFailure) -> ElementDescriptor | None:
        """The step's own control failed for the keyboard user. Try to produce what the mouse user's step produced
        through other keyboard-operable controls on the current page: (a) every holder the step changed, set to the
        same value; else (b) a select, datalist or radio/checkbox that offers the step's target as a choice. Success
        here is provisional: the orchestrator clears the barrier only if the final submission equals the mouse user's."""
        handlers = {"fill": self.do_fill, "select": self.do_select, "choose": self.do_choose, "check": self.do_check,
                    "set_date": self.do_set_date, "set_range": self.do_set_range}
        tried: list[str] = []
        effects = [e for e in (step.effect_set or []) if e.get("label")]
        applied: list[str] = []
        last: ElementDescriptor | None = None
        for eff in effects:
            holder = next((c for sc, c in await self.visible_matches(eff["label"]) if sc >= EXACT), None)
            sub = self._effect_step(eff, holder)
            if sub is None:
                continue
            try:
                last = await handlers[sub.action](sub)
                applied.append(f"{sub.label()} via {last.short() if last else 'keyboard'}")
            except StepFailure as e2:
                tried.append(f"{sub.label()}: {e2.kind}")
                break
        if effects and len(applied) == len(effects):
            return self._record_equivalent(step, exc, applied, last)
        wants = [w for w in (step.value, step.target) if w and w.strip()]
        for h in await self.obs.choice_holders():
            opt = next((o for w in wants for o in h.get("options", []) if similarity(w, o) >= EXACT or value_matches(w, o)), None)
            if opt is None:
                continue
            try:
                d = await self.reach(h.get("name") or step.target, accept=lambda c, f=h["fp"]: c.fp == f)
                if h.get("kind") == "datalist":
                    await self.press("ControlOrMeta+a")
                    await self.type(opt)
                    await self.settle(120)
                    ok = value_matches(opt, (await self._state(d.fp)).get("value"))
                else:
                    ok = await self._select_native(d, opt)
                if ok:
                    return self._record_equivalent(step, exc, [f"select '{opt}' in {d.short()}"], d)
                tried.append(f"select '{opt}' in {d.short()}: value not set")
            except StepFailure as e2:
                tried.append(f"select '{opt}' in '{h.get('name')}': {e2.kind}")
        for w in wants:
            for sc, c in await self.visible_matches(w):
                if sc < EXACT:
                    break
                own = c if c.role in TOGGLE_ROLES and c.radio_group else None
                if c.owner_fp and c.owner_role in TOGGLE_ROLES:
                    own = c
                if own is None:
                    continue
                if own.role in TOGGLE_ROLES and not own.owner_fp:
                    own = own.model_copy(update={"owner_fp": own.fp, "owner_role": own.role, "owner_name": own.name})
                try:
                    d = await self._operate_owner(step.model_copy(update={"action": "activate", "target": w[:200]}), own)
                    return self._record_equivalent(step, exc, [f"{own.owner_role} {d.short()}"], d)
                except StepFailure as e2:
                    tried.append(f"{own.owner_role} '{w}': {e2.kind}")
                break
        if tried:
            self.note("equivalent controls tried without success: " + "; ".join(tried[:6]))
        return None

    def _record_equivalent(self, step: TaskStep, exc: StepFailure, applied: list[str], d: ElementDescriptor | None) -> ElementDescriptor | None:
        detail = f"'{step.target}' failed ({exc.kind}); " + "; ".join(applied)
        self.note("equivalent keyboard route: " + detail)
        if self._result is not None:
            self._result.evidence["equivalent"] = {"detail": detail, "original_failure": exc.kind,
                                                   "original_message": exc.message[:300], "controls": applied}
        return d

    # ---- keyboard alternatives ---------------------------------------------------------

    async def equivalent_route(self, step: TaskStep) -> ElementDescriptor | None:
        """Reach the same result through another control, as a keyboard user would.

        A mouse user may set a value with a pointer-only shortcut (an increment button, a handle) while the value
        itself lives in a control that is keyboard-operable (a spinbutton, a slider, a text field). `step.effect`
        records the perceivable control the step changed and the value it ended with in the standard run. If that
        control can be reached and set to the same value with permitted keys, the step's result is achieved."""
        eff = step.effect or {}
        holder, want = (eff.get("target") or "").strip(), (eff.get("value") or "").strip()
        if not holder or not want or similarity(holder, step.target) >= EXACT:
            return None
        try:
            d = await self.reach(holder)
        except StepFailure:
            return None
        self._equiv_holder = d
        if await self._holds(d, want):
            self.note(f"equivalent keyboard route: {d.short()} already holds '{want}'")
            return d
        if d.role in {"spinbutton", "slider", "scrollbar"}:
            for keys in (("ArrowUp",) * 80, ("ArrowDown",) * 80, ("Home",) + ("ArrowUp",) * 80):
                for k in keys:
                    before = await self._state(d.fp)
                    await self.press(k)
                    await self.settle(60)
                    if await self._holds(d, want):
                        self.note(f"equivalent keyboard route: set {d.short()} to '{want}' with the arrow keys instead of '{step.target}'")
                        return d
                    after = await self._state(d.fp)
                    if (after.get("valuenow"), after.get("valuetext"), after.get("value")) == \
                            (before.get("valuenow"), before.get("valuetext"), before.get("value")) and k != "Home":
                        break
            return None
        if d.editable or d.tag in {"input", "textarea"} and (d.type or "text") in {"text", "number", "search", "tel", ""}:
            await self.press("ControlOrMeta+a")
            await self.type(want)
            await self.settle(120)
            if await self._holds(d, want):
                self.note(f"equivalent keyboard route: typed '{want}' into {d.short()} instead of '{step.target}'")
                return d
        return None

    async def _holds(self, d: ElementDescriptor, want: str) -> bool:
        st = await self._state(d.fp)
        for key in ("valuetext", "valuenow", "value", "text"):
            v = st.get(key)
            if v is None or str(v).strip() == "":
                continue
            if value_matches(want, str(v)):
                return True
            try:
                if abs(float(str(v)) - float(want)) < 1e-9:
                    return True
            except ValueError:
                pass
        return False

    async def do_hover(self, step: TaskStep) -> ElementDescriptor:
        """What hovering reveals for a mouse user must be revealed for a keyboard user by focus (or Enter/Space)."""
        sig0 = await self.obs.signature()
        d = await self.reach(step.target)
        if self.changed(sig0, await self.obs.signature(), include_focus=False):
            return d
        await self.activate_focused(d)
        return d

    async def do_point(self, step: TaskStep) -> ElementDescriptor:
        """A position inside a visual control: the control must take focus and respond to its keys (Enter, Space, arrows)."""
        d = await self.reach(step.target)
        try:
            fx, fy = (min(1.0, max(0.0, float(v))) for v in (step.value or "").split(",", 1))
        except ValueError:
            fx = fy = None
        if fx is not None and fy is not None and await self._steer_to_point(d, fx, fy):
            return d
        await self.activate_focused(d, extra=("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp"))
        return d

    async def _steer_to_point(self, d: ElementDescriptor, fx: float, fy: float) -> bool:
        """Steer a focused visual control to the position the mouse user clicked, using the value it announces
        (aria-valuenow within aria-valuemin..max), as a screen-reader user does: a pointer grid (N x N cells, value
        row * N + col) by Home, ArrowRight and ArrowDown, then Enter; a one-dimensional slider by Home, then ArrowRight
        until its value reaches the same fraction of its range. A control that announces no range is not steered."""
        st = await self._state(d.fp)
        try:
            lo, hi = float(st.get("valuemin")), float(st.get("valuemax"))
            float(st.get("valuenow"))
        except (TypeError, ValueError):
            return False
        if hi <= lo:
            return False
        sig0 = await self.obs.signature()
        grid = "grid" in str(st.get("roledescription") or "").lower()
        if grid:
            n = round((hi - lo + 1) ** 0.5)
            if n < 2 or n * n != round(hi - lo + 1):
                return False
            # Whole cells first, then the finer step the grid offers (Shift+arrow, a quarter cell), so the cursor
            # lands where the mouse user clicked even between grid points (a boundary often runs along one).
            def split(f: float) -> tuple[int, int]:
                pos = max(0.0, min(1.0, f)) * (n - 1)
                whole = int(pos + 1e-9)
                fine = round((pos - whole) * 4)
                return (whole + 1, 0) if fine >= 4 else (whole, fine)

            (cx, fxs), (cy, fys) = split(fx), split(fy)
            await self.press("Home")
            for key, count in (("ArrowRight", cx), ("Shift+ArrowRight", fxs), ("ArrowDown", cy), ("Shift+ArrowDown", fys)):
                for _ in range(count):
                    await self.press(key)
            await self.press("Enter")
            await self.settle(250)
            self.note(f"steered the pointer grid to {(await self._state(d.fp)).get('valuetext') or f'column {cx + 1}, row {cy + 1}'} "
                      f"(where the mouse user clicked: {fx:.0%}, {fy:.0%})")
            return self.changed(sig0, await self.obs.signature(), include_focus=False)
        r = d.rect
        frac = fx if (r is None or r.w >= r.h) else 1.0 - fy
        want = lo + frac * (hi - lo)
        await self.press("Home")
        await self.settle(80)
        prev = None
        for _ in range(400):
            now = float((await self._state(d.fp)).get("valuenow") or lo)
            if now >= want - 1e-9 or now == prev:
                if prev is not None and abs(prev - want) < abs(now - want):
                    await self.press("ArrowLeft")  # one step back was closer
                break
            prev = now
            await self.press("ArrowRight")
            await self.settle(40)
        await self.settle(200)
        self.note(f"steered the slider to {(await self._state(d.fp)).get('valuetext') or (await self._state(d.fp)).get('valuenow')} "
                  f"({frac:.0%} of its range, where the mouse user clicked)")
        return self.changed(sig0, await self.obs.signature(), include_focus=False)

    async def do_press(self, step: TaskStep) -> ElementDescriptor:
        if not step.value:
            raise StepFailure("error", "press needs a key (value)")
        visible = await self.visible_matches(step.target)
        own = next((c for sc, c in visible if sc >= EXACT and c.owner_fp and c.owner_role in TOGGLE_ROLES), None)
        if own is not None:
            # The mouse user clicked a caption or icon (which operated the control it stands for and gave that control
            # focus), then pressed the key. The keyboard user operates that control with its own keys, then presses.
            d = await self._operate_owner(step.model_copy(update={"action": "activate"}), own)
        else:
            d = await self.reach(step.target)
        sig0 = await self.obs.signature()
        await self.press(step.value)  # the keyboard-only policy rejects keys outside its set (policy_denied)
        await self.settle(250)
        if not self.changed(sig0, await self.obs.signature()):
            raise StepFailure("no_effect", f"Pressing {step.value} on {d.short()} produced no observable change", {"element": d.model_dump()})
        return d

    async def _state(self, fp: str) -> dict[str, Any]:
        return await self.obs.state(fp)

    async def _open_field(self, step: TaskStep) -> None:
        """The field is not shown, but a visible control of the same name is (a header "Search" box that opens the real
        search field when clicked): the mouse user clicks it, so the keyboard user reaches it (or the focusable
        container it sits in) and presses Enter, then Space. If neither opens the field, the step fails there
        (Phase 8e: live5 census.gov header search)."""
        def is_field(c: ElementDescriptor) -> bool:
            return bool(c.editable) or c.tag in {"input", "textarea"}

        visible = await self.visible_matches(step.target)
        if not visible or visible[0][0] < EXACT:
            return
        top = min(visible[0][0], EXACT) - 0.02
        tops = [c for sc, c in visible if sc >= top]
        if any(is_field(c) for _, c in visible):
            return  # a field is shown (perhaps under a longer name, beside a "Search" button): it is the one filled
        opener = tops[0]
        if opener.tag in {"select", "label"} or opener.role in {"combobox", "listbox", "spinbutton", "slider"}:
            return
        ok = {opener.fp, opener.owner_fp, opener.focus_owner_fp} - {None, ""}
        self.note(f"'{step.target}' is not shown as a field; the visible '{(opener.name or opener.text or '')[:60]}' "
                  "is what opens it for the mouse user: Enter, then Space, on it")
        d = await self.reach(step.target, accept=lambda c: c.fp in ok)
        for key in ("Enter", "Space"):
            await self.press(key)
            await self.settle(250)
            again = await self.visible_matches(step.target)
            if any(is_field(c) for sc, c in again if sc >= top):
                return
            focused = await self.obs.focused()
            if focused is not None and is_field(focused) and focused.visible:
                return
        raise StepFailure("no_effect", f"{d.short()} received focus but Enter and Space did not open the field "
                          f"'{step.target}' (the mouse user's click on it does)",
                          {"element": d.model_dump(), "keys": ["Enter", "Space"]})

    async def do_fill(self, step: TaskStep) -> ElementDescriptor:
        await self._open_field(step)
        d = await self.reach(step.target, want=lambda c: c.editable or c.tag in {"input", "textarea"})
        value = step.value or ""
        await self.press("ControlOrMeta+a")
        if value:
            await self.type(value)
        else:
            await self.press("Backspace")
        await self.settle(80)
        st = await self.complete_time(d, value, await self._state(d.fp))
        if not typed_value_matches(value, st.get("value")):
            raise StepFailure(
                "value_not_set",
                f"Typed '{value}' into {d.short()} but the field shows '{st.get('value', '')}'",
                {"element": d.model_dump(), "observed_value": st.get("value")},
            )
        return d

    async def do_select(self, step: TaskStep) -> ElementDescriptor:
        # A listbox whose options take focus themselves (roving tabindex): the option is what a keyboard user moves
        # to (Tab, or Tab into the list and arrows), then Space/Enter selects it.
        if step.value:
            visible = await self.visible_matches(step.target)
            lb = next((c for sc, c in visible if sc >= EXACT and c.role == "listbox" and c.tag != "select"), None)
            if lb is not None and (lb.tabindex is None or lb.tabindex < 0):
                opts = [c for sc, c in await self.visible_matches(step.value)
                        if sc >= EXACT and c.role == "option" and similarity(step.target, c.group_label or "") >= EXACT]
                if opts:
                    d = await self.reach(step.value, want=lambda c: c.role == "option")
                    if (await self._state(d.fp)).get("selected") is not True:
                        await self.activate_focused(d)
                    return d
        d = await self.reach(step.target, want=lambda c: c.tag == "select" or c.role in {"combobox", "listbox"})
        if d.tag != "select":
            return await self._choose_from(d, step)
        value = step.value or ""
        if await self._select_native(d, value):
            return d
        raise StepFailure("value_not_set", f"Could not select '{value}' in {d.short()} with the keyboard", {"element": d.model_dump()})

    async def _select_native(self, d: ElementDescriptor, value: str) -> bool:
        """A focused native <select>: type the option's text (type-ahead), else Home and ArrowDown through the list."""
        # Type-ahead joins keys typed within about a second into one search ("11:00" then "14:00" is "11:0014:00",
        # which matches nothing): a person pauses before typing a new choice.
        wait = 1.1 - (time.monotonic() - getattr(self, "_typeahead_at", 0.0))
        if wait > 0:
            await asyncio.sleep(wait)
        await self.type(value)
        self._typeahead_at = time.monotonic()
        await self.settle(80)
        st = await self._state(d.fp)
        if value_contains(value, st.get("value")):
            return True
        await self.press("Home")
        for _ in range(60):
            st = await self._state(d.fp)
            if value_contains(value, st.get("value")):
                return True
            before = st.get("value")
            await self.press("ArrowDown")
            if (await self._state(d.fp)).get("value") == before:
                break
        return False

    async def do_check(self, step: TaskStep) -> ElementDescriptor:
        d = await self.reach(step.target)
        desired = (step.value or "true").lower() not in {"false", "off", "unchecked", "no"}
        if d.checked is not None and d.checked == desired:
            return d
        tried = []
        for key in ("Space", "Enter"):
            sig0 = await self.obs.signature()
            await self.press(key)
            tried.append(key)
            await self.settle(120)
            st = await self._state(d.fp)
            if st.get("checked") is not None:
                if st.get("checked") == desired:
                    return d
            elif self.changed(sig0, await self.obs.signature(), include_focus=False):
                self.note("checkbox state is not exposed (no checked/aria-checked); accepted a visible change")
                return d
        raise StepFailure(
            "no_effect",
            f"Pressing {' and '.join(tried)} on {d.short()} did not change its checked state",
            {"element": d.model_dump(), "keys": tried},
        )

    def alternative_keys(self, d: ElementDescriptor, extra: tuple[str, ...] = ()) -> tuple[str, ...]:
        """Keys a keyboard user would try on a focused control, in order: Enter and Space; the control's documented
        single-key shortcuts (aria-keyshortcuts); the value keys of controls that hold a value; then `extra`.
        Only keys the keyboard-only policy permits are ever pressed (the gateway enforces it)."""
        if d.fp == getattr(self, "_ad_option", None):
            # Focus stays in the widget. In a combobox's text input Space would type, so Enter; in a listbox, Space
            # toggles or selects the active option (APG) and Enter is the fallback.
            return ("Enter",) if getattr(self, "_ad_in_text", True) else ("Space", "Enter")
        keys: list[str] = ["Enter", "Space"]
        if d.role in {"radio", "checkbox", "switch", "menuitemradio", "menuitemcheckbox"}:
            # Space is the key for checkable controls. On a NATIVE radio/checkbox, Enter submits the enclosing form
            # (implicit submission) instead of checking it, so it is never used there.
            keys = ["Space"] if d.tag == "input" else ["Space", "Enter"]
        for k in (d.keyshortcuts or "").split():
            if len(k) == 1 and k.isprintable() and k not in keys:
                keys.append(k)
        if d.role in {"spinbutton", "slider", "scrollbar"}:
            keys += ["ArrowUp", "ArrowRight", "Home", "End"]
        keys += [k for k in extra if k not in keys]
        return tuple(keys)

    async def activate_focused(self, d: ElementDescriptor, extra: tuple[str, ...] = ()) -> list[str]:
        """Press the control's activation keys (see alternative_keys) until something observable changes."""
        tried: list[str] = []
        dialogs_before = await self.obs.dialogs()
        keys = self.alternative_keys(d, extra)
        for key in keys:
            sig0 = await self.obs.signature()
            await self.press(key)
            tried.append(key)
            await self.settle(250)
            sig1 = await self.obs.signature()
            if not self.changed(sig0, sig1):
                await self.settle(600)  # a late effect (a file chooser answered, a slow handler): one more look
                sig1 = await self.obs.signature()
            if self.changed(sig0, sig1):
                await self._check_focus_after(sig0, sig1, dialogs_before, d)
                return tried
        raise StepFailure(
            "no_effect",
            f"{d.short()} received focus but {', '.join(tried)} produced no observable change",
            {"element": d.model_dump(), "keys": tried},
        )

    async def _check_focus_after(
        self, sig0: dict[str, Any], sig1: dict[str, Any], dialogs_before: list[dict[str, Any]], d: ElementDescriptor
    ) -> None:
        if sig1.get("dialogs", 0) > sig0.get("dialogs", 0):
            await self.settle(150)
            before = {x["fp"] for x in dialogs_before}
            new = [x for x in await self.obs.dialogs() if x["fp"] not in before]
            focus = await self.obs.focused()
            if new and (focus is None or focus.in_dialog not in {x["fp"] for x in new}):
                self.focus_event(
                    "dialog_opened_focus_outside",
                    f"Activating {d.short()} opened a dialog ('{new[0].get('name') or new[0].get('text', '')[:40]}') "
                    f"but focus stayed on {focus.short() if focus else 'the document body'}",
                    focus,
                )
        elif sig0.get("focus") != "BODY" and sig1.get("focus") == "BODY" and sig0.get("url") == sig1.get("url"):
            self.focus_event("focus_lost", f"After activating {d.short()} focus was lost to the document body", d)

    async def do_activate(self, step: TaskStep) -> ElementDescriptor:
        sig_before_reach = await self.obs.signature()
        d = await self.reach(step.target)
        sig_after_reach = await self.obs.signature()
        if gesture_of(step) == "context":
            # The mouse user right-clicked: the keyboard user opens the same context menu on the focused element.
            for key in ("Shift+F10", "ContextMenu"):
                sig0 = await self.obs.signature()
                await self.press(key)
                await self.settle(250)
                if self.changed(sig0, await self.obs.signature()):
                    return d
            raise StepFailure("no_effect", f"{d.short()} received focus but Shift+F10 and the ContextMenu key opened no "
                                           "menu (the mouse user's right-click did)", {"element": d.model_dump()})
        try:
            await self.activate_focused(d)
        except StepFailure as exc:
            # A hover trigger (hover listeners on it or a close ancestor) whose content was already revealed by
            # receiving keyboard focus has done for the keyboard user what hovering does for the mouse user.
            ev = d.evidence or {}
            hover = bool(ev.get("hover") or ev.get("hover_ancestor"))
            if exc.kind == "no_effect" and (hover or d.role in COMPOSITE_ITEM_ROLES) and \
                    self.changed(sig_before_reach, sig_after_reach, include_focus=False) and \
                    (hover or await self._item_selected(d) is not False):
                # Focus revealed a hover trigger's content, or moving with the arrow keys already selected the item
                # (automatic activation in tabs, menus, radio groups): the keyboard user got the same result.
                self.note(f"reaching {d.short()} already produced its effect; no separate activation needed")
                return d
            raise
        return d

    async def _item_selected(self, d: ElementDescriptor) -> bool | None:
        """Whether a composite item (option, tab, radio, gridcell...) exposes itself as selected or checked. None when
        it exposes neither state, so nothing can be read from it. Moving the highlight onto an option of a
        multi-select listbox changes the page without selecting it; only the exposed state says which happened."""
        st = await self._state(d.fp)
        if not st.get("exists"):
            return None
        states = [st.get(k) for k in ("selected", "checked") if st.get(k) is not None]
        if not states:
            return None
        return any(s is True for s in states)

    async def do_drag(self, step: TaskStep) -> ElementDescriptor:
        # A drag within one control from one point to another (a range on a timeline): a sighted keyboard user
        # activates the control's parts at the start point and at the end point.
        # The mouse user pressed at the middle of the control and released at the drop point, which may lie in the
        # control itself or in one of its parts (a cell of the timeline): either way the range runs between the parts
        # under those two points.
        name, fx, fy = drop_point(step.value or "")
        dest_fp = step.value_anchor or step.anchor
        within = bool(step.anchor and dest_fp and (dest_fp == step.anchor or await self.obs.contains(step.anchor, [dest_fp])))
        if step.value and fx is not None and within:
            r = (await self._state(step.anchor)).get("rect") or {}
            rd = (await self._state(dest_fp)).get("rect") or {} if dest_fp != step.anchor else r
            if r and rd:
                pts = [(r["x"] + 0.5 * r["w"], r["y"] + 0.5 * r["h"]),
                       (rd["x"] + fx * rd["w"], rd["y"] + (fy if fy is not None else 0.5) * rd["h"])]
                fps = []
                for x, y in pts:
                    e = await self.obs.element_at(x, y) or {}
                    fps.append(e.get("fp"))
                if all(fps) and fps[0] != step.anchor:
                    sig0 = await self.obs.signature()
                    last = None
                    for fp in fps:
                        last = await self.reach(step.target, accept=lambda d, fp=fp: d.fp == fp)
                        await self.press("Enter")
                        await self.settle(150)
                    if self.changed(sig0, await self.obs.signature(), include_focus=False):
                        self.note("marked the range's start and end points with Enter on the parts there")
                        return last
        return await self._do_drag_moves(step)

    async def _do_drag_moves(self, step: TaskStep) -> ElementDescriptor:
        """Keyboard equivalent of drag and drop, as accessible implementations offer it: focus the item and grab it
        (Space, else Enter), move focus to the destination, drop (Space, else Enter). If the page offers no keyboard
        way, the item is unreachable or nothing changes, and the step fails."""
        if not step.value:
            raise StepFailure("error", "drag needs a destination (value)")
        # A drop position inside the destination is the mouse user's aim; the keyboard user's equivalent is the page's
        # own keyboard way to the same place (grab, move, drop), so only the destination's name is used here.
        step = step.model_copy(update={"value": drop_point(step.value)[0] or step.value})
        sig0 = await self.obs.signature()
        d = await self.reach(step.target)
        if d.role in {"slider", "spinbutton"} and await self._drag_by_value(d, step.value, sig0):
            return d
        st0 = await self._state(d.fp)
        # Already picked up (a retried step, or the page keeps the grab): aria-pressed / aria-grabbed say so.
        grabbed = st0.get("checked") is True or st0.get("grabbed") is True
        for key in (() if grabbed else ("Space", "Enter")):
            s1 = await self.obs.signature()
            await self.press(key)
            await self.settle(150)
            if self.changed(s1, await self.obs.signature(), include_focus=False):
                grabbed = True
                break
        if not grabbed:
            raise StepFailure("no_effect", f"{d.short()} received focus but Space and Enter did not pick it up",
                              {"element": d.model_dump(), "keys": ["Space", "Enter"]})
        # A drop destination's anchor (often the zone's inner label) breaks ties like any anchor; the control that
        # owns it (the zone itself) is the same target (see reach()).
        dest = await self.reach(step.value)
        for key in ("Space", "Enter"):
            s1 = await self.obs.signature()
            await self.press(key)
            await self.settle(200)
            if self.changed(s1, await self.obs.signature(), include_focus=False):
                break
        if not self.changed(sig0, await self.obs.signature(), include_focus=False):
            raise StepFailure("no_effect", f"Moving {d.short()} to {dest.short()} with the keyboard produced no change",
                              {"element": d.model_dump()})
        return d

    async def _drag_by_value(self, d: ElementDescriptor, dest_label: str, sig0: dict[str, Any]) -> bool:
        """A drag of a slider handle onto a point of its track: steer the stated value (aria-valuenow within
        valuemin..valuemax) to the drop point's proportion; else press toward the destination by its look."""
        st = self._cur_step
        _, fx, fy = drop_point(st.value) if st is not None and st.value else (None, None, None)

        def num(v: Any) -> float | None:
            try:
                return float(v) if v not in (None, "") else None
            except (TypeError, ValueError):
                return None

        s0 = await self._state(d.fp)
        lo, hi = num(s0.get("valuemin")), num(s0.get("valuemax"))
        if fx is None or lo is None or hi is None or hi <= lo or num(s0.get("valuenow")) is None:
            return await self._drag_by_look(d, dest_label, sig0)
        # The orientation is the destination's (the track's), not the handle's (a fill bar can be taller than wide).
        ds = await self._state(st.value_anchor) if st.value_anchor else {}
        r = ds.get("rect") or {}
        vertical = bool(r) and r.get("h", 0) > r.get("w", 0) * 1.5
        tgt = (1 - fy) if vertical and fy is not None else fx

        def frac(x: dict[str, Any]) -> float:
            return ((num(x.get("valuenow")) or lo) - lo) / (hi - lo)

        def look(x: dict[str, Any]) -> str:
            return repr(sorted((k, str(v)) for k, v in x.items() if k not in {"focused", "contains_focus"}))

        up, down = ("ArrowUp", "ArrowDown") if vertical else ("ArrowRight", "ArrowLeft")
        cur, prev_look = frac(s0), look(s0)
        for _ in range(80):
            if abs(cur - tgt) < 1e-6:
                break
            key = up if cur < tgt else down
            await self.press(key)
            await self.settle(120)
            s1 = await self._state(d.fp)
            nxt = frac(s1) if num(s1.get("valuenow")) is not None else cur
            if look(s1) == prev_look:
                break  # nothing changes any more (an end, or keys do nothing)
            prev_look = look(s1)
            if nxt == cur:
                continue  # the page changed (a first value set) but not the stated value: keep going
            if abs(nxt - tgt) > abs(cur - tgt):
                await self.press(down if key == up else up)
                await self.settle(120)
                break
            cur = nxt
        if self.changed(sig0, await self.obs.signature(), include_focus=False):
            self.note(f"steered slider {d.short()} to {round(tgt * 100)}% of its range, where the mouse user dropped it")
            return True
        return await self._drag_by_look(d, dest_label, sig0)

    async def _drag_by_look(self, d: ElementDescriptor, dest_label: str, sig0: dict[str, Any]) -> bool:
        """The drag source is a slider: a keyboard user moves it with the arrow keys toward the destination they see
        (the label at one end of the track), stopping where the handle is closest to it."""
        dest = next((c for sc, c in await self.visible_matches(dest_label) if sc >= EXACT and c.rect is not None), None)
        if dest is None or d.rect is None:
            return False
        dx = (dest.rect.x + dest.rect.w / 2) - (d.rect.x + d.rect.w / 2)
        dy = (dest.rect.y + dest.rect.h / 2) - (d.rect.y + d.rect.h / 2)
        horizontal = abs(dx) >= abs(dy)
        key = ("ArrowRight" if dx > 0 else "ArrowLeft") if horizontal else ("ArrowDown" if dy > 0 else "ArrowUp")
        back = {"ArrowRight": "ArrowLeft", "ArrowLeft": "ArrowRight", "ArrowDown": "ArrowUp", "ArrowUp": "ArrowDown"}[key]

        def gap(st: dict[str, Any]) -> float | None:
            r = st.get("rect") or {}
            if not r:
                return None
            if horizontal:
                return abs((dest.rect.x + dest.rect.w / 2) - (r["x"] + r["w"] / 2))
            return abs((dest.rect.y + dest.rect.h / 2) - (r["y"] + r["h"] / 2))

        def look(st: dict[str, Any]) -> str:
            # Everything the handle exposes except focus: a key press that changes its value but not (yet) its position,
            # e.g. "Not set" -> "$5" at the left end, is still progress.
            return repr(sorted((k, str(v)) for k, v in st.items() if k not in {"focused", "contains_focus"}))

        st = await self._state(d.fp)
        prev, prev_look = gap(st), look(st)
        for _ in range(60):
            await self.press(key)
            await self.settle(150)
            st = await self._state(d.fp)
            now, now_look = gap(st), look(st)
            if now is None or prev is None or now_look == prev_look:
                break  # the handle no longer changes (an end of the track, or keys do nothing)
            prev_look = now_look
            if now > prev + 0.5:
                await self.press(back)
                await self.settle(60)
                break
            prev = now
        if self.changed(sig0, await self.obs.signature(), include_focus=False):
            self.note(f"moved slider {d.short()} toward '{dest_label}' with {key}")
            return True
        return False

    # ---- composite widgets -------------------------------------------------------

    async def do_choose(self, step: TaskStep) -> ElementDescriptor:
        # Target names one radio of a group: only one radio of a native group is a Tab stop, so a keyboard user
        # Tabs into the group and moves to the option with the arrow keys.
        # A styled radio's native input may be transparent over a drawn circle (opacity 0): not "visible", but it has a
        # box and takes focus, and it is what the keyboard moves through (Phase 8f: live6 TNA).
        radios = [c for c in await self.obs.candidates()
                  if (c.visible or (c.rect is not None and c.rect.w > 0 and c.rect.h > 0))
                  and c.role == "radio" and c.group_label and score(step.target, c) >= EXACT
                  and similarity(step.target, c.group_label) < EXACT]
        if radios:
            r = radios[0]
            self.note(f"'{step.target}' is an option of radio group '{r.group_label}': entering the group with Tab")
            try:
                groups = await self._groups_holding(r.group_label, r.name or r.text or "")
                d = await self._reach_group(r.group_label, groups, r.name or r.text or "")
                return await self._choose_from(d, step.model_copy(update={"value": r.name or r.text or step.value}))
            except StepFailure as exc:
                # The group's name can match another control (a "Save level" button for the group "Level"): reach the
                # radio itself, whose own failure is then the finding.
                self.note(f"entering the group failed ({exc.kind}); reaching the option '{step.target}' itself")
                await self.recover(step, exc)
        # One caption over several radio groups (a "Gift details" section holding a gift level group and a payment
        # method group): the mouse user clicks the named option in whichever group holds it, so the keyboard user Tabs
        # to THAT group, not the first one under the caption (live: a payment method under a shared caption).
        groups = await self._groups_holding(step.target, step.value or "") if step.value else set()
        if groups:
            self.note(f"'{step.target}' captions several radio groups: moving with Tab to the one holding "
                      f"'{step.value}'")
        d = await self._reach_group(step.target, groups, step.value or "")
        return await self._choose_from(d, step)

    async def _label_groups(self, label: str) -> dict[str, list[ElementDescriptor]]:
        """The arrow-key radio groups shown under one visible group label, keyed by group. A form can put two native
        groups (different names) under one caption. Only real groups count: a native group (form + name), or a key
        several radios share; an ARIA radio wrapped alone in its own element gets a key of its own, which is no group."""
        label = (label or "").strip()
        if not label:
            return {}
        groups: dict[str, list[ElementDescriptor]] = {}
        for c in await self.obs.candidates():
            if c.role == "radio" and c.radio_group and c.group_label and (
                    c.group_label.strip() == label or similarity(label, c.group_label) >= EXACT):
                groups.setdefault(c.radio_group, []).append(c)
        return {k: v for k, v in groups.items() if k.startswith("native:") or len(v) > 1}

    async def _groups_holding(self, label: str, value: str, current: str | None = None) -> set[str]:
        """When several radio groups share the caption `label`: the groups that hold an option named `value`, to move
        to with Tab. Empty (stay where focus is) when one group has the caption, no group holds the option, or the
        group focus is in (`current`) holds it or is not one of the caption's groups."""
        if not value:
            return set()
        groups = await self._label_groups(label)
        if len(groups) < 2 or (current is not None and current not in groups):
            return set()
        holding = {k for k, v in groups.items() if any(self._option_matches(value, c) for c in v)}
        return set() if current in holding else holding

    @staticmethod
    def _in_groups(groups: set[str]) -> Any:
        """`reach` predicate: a radio of one of `groups` (its Tab stop), or None (the ordinary reach by name)."""
        if not groups:
            return None
        return lambda c, g=frozenset(groups): c.role == "radio" and c.radio_group in g

    async def _reach_group(self, label: str, groups: set[str], value: str) -> ElementDescriptor:
        """Tab (forward, then Shift+Tab) to the radio group(s) `groups` under the caption `label`; with no groups, the
        ordinary reach by name. A group none of whose radios ever takes focus (pointer-only radios) is unreachable, and
        the evidence names the option the mouse user clicked, not the caption, so the evaluator inspects that option."""
        try:
            return await self.reach(label, group_ok=True, accept=self._in_groups(groups))
        except StepFailure as exc:
            if not groups or exc.kind != "unreachable":
                raise
            opts = [c for k, v in (await self._label_groups(label)).items() if k in groups
                    for c in v if self._option_matches(value, c)]
            opt = next((c for c in opts if c.visible), opts[0] if opts else None)
            if opt is None:
                raise
            raise StepFailure(
                "unreachable",
                f"Option {opt.short()} under '{label}' is visible but no radio of its group received focus in forward "
                f"and backward Tab sweeps",
                {**exc.evidence, "visible_candidate": opt.model_dump(), "group": label},
            ) from exc

    async def _current_option(self, trigger_fp: str) -> ElementDescriptor | None:
        focus = await self.obs.focused()
        if focus is not None and (focus.role in OPTION_ROLES or focus.role == "radio"):
            return focus
        st = await self._state(trigger_fp)
        if st.get("activedescendant"):
            opt = await self._state(st["activedescendant"])
            if opt.get("exists"):
                return ElementDescriptor.model_validate(opt)
        if focus is not None and focus.activedescendant:
            opt = await self._state(focus.activedescendant)
            if opt.get("exists"):
                return ElementDescriptor.model_validate(opt)
        return None

    def _option_matches(self, value: str, opt: ElementDescriptor) -> bool:
        return similarity(value, opt.name or opt.text) >= EXACT or value_matches(value, opt.name or opt.text)

    async def _choose_from(self, d: ElementDescriptor, step: TaskStep) -> ElementDescriptor:
        value = step.value or ""
        if d.role == "radio":
            return await self._choose_radio(d, value)
        if d.tag == "select":
            return await self.do_select(TaskStep(action="select", target=step.target, value=value))
        if d.editable:
            await self.press("ControlOrMeta+a")
            await self.type(value)
            await self.settle(250)
        opened_with = None
        for key in (["ArrowDown"] if d.editable else ["Enter", "ArrowDown", "Space", "Alt+ArrowDown"]):
            cur = await self._current_option(d.fp)
            popup = await self.obs.popup_options()
            if cur is not None or popup:
                break
            sig0 = await self.obs.signature()
            await self.press(key)
            await self.settle(150)
            opened_with = key
            cur = await self._current_option(d.fp)
            if cur is not None:
                break
            if not self.changed(sig0, await self.obs.signature(), include_focus=False):
                continue
        cur = await self._current_option(d.fp)
        if cur is None and (d.editable or await self.obs.popup_options()):
            # Options are showing (an open popup, or an inline listbox whose options are always visible) but none is
            # active yet: ArrowDown moves to the first one, as in the WAI-ARIA listbox and combobox patterns.
            await self.press("ArrowDown")
            await self.settle(120)
            cur = await self._current_option(d.fp)
        if cur is None:
            popup = await self.obs.popup_options()
            raise StepFailure(
                "no_effect",
                f"{d.short()} received focus but no option could be made active with "
                f"{'typing and ArrowDown' if d.editable else 'Enter, ArrowDown, Space or Alt+ArrowDown'}",
                {"element": d.model_dump(), "visible_options": [o.short() for o in popup[:10]], "opened_with": opened_with},
            )
        stalls = 0
        for _ in range(60):
            if self._option_matches(value, cur):
                sig0 = await self.obs.signature()
                await self.press("Enter")
                await self.settle(200)
                if await self._chosen(d, value, cur):
                    return d
                await self.press("Space")
                await self.settle(150)
                if await self._chosen(d, value, cur) or (
                        await self._item_selected(cur) is None and
                        self.changed(sig0, await self.obs.signature(), include_focus=False)):
                    return d
                raise StepFailure("value_not_set", f"Option '{cur.short()}' was active but Enter/Space did not select it",
                                  {"element": d.model_dump(), "option": cur.model_dump()})
            before = cur.fp
            await self.press("ArrowDown")
            await self.settle(60)
            nxt = await self._current_option(d.fp)
            if nxt is None or nxt.fp == before:
                stalls += 1
                if stalls >= 2:
                    raise StepFailure(
                        "no_effect",
                        f"ArrowDown did not move the active option away from '{cur.short()}' in {d.short()}",
                        {"element": d.model_dump(), "option": cur.model_dump()},
                    )
                continue
            stalls = 0
            cur = nxt
        raise StepFailure("value_not_set", f"Option '{value}' was not found in {d.short()}", {"element": d.model_dump()})

    async def _chosen(self, trigger: ElementDescriptor, value: str, option: ElementDescriptor) -> bool:
        # An option that exposes its selected/checked state answers the question itself. The container's text is no
        # evidence: an inline listbox's text holds every option's text, chosen or not.
        exposed = await self._item_selected(option)
        if exposed is not None:
            return exposed
        st = await self._state(trigger.fp)
        if st.get("exists") and (value_contains(value, st.get("value")) or value_contains(value, st.get("text"))):
            return True
        opt = await self._state(option.fp)
        if opt.get("exists") and (opt.get("selected") is True or opt.get("checked") is True):
            return True
        # Pattern: selection is shown in a sibling element (e.g. "Selected: X"); check visible text near trigger.
        if st.get("exists") and value_contains(value, st.get("label_text")):
            return True
        return False

    async def _choose_radio(self, d: ElementDescriptor, value: str) -> ElementDescriptor:
        group = (d.group_label or "").strip()
        if group and d.radio_group:
            # The option is in another radio group under the same caption: a keyboard user Tabs (or Shift+Tabs) to
            # that group rather than arrowing through this one, which would change this group's choice on the way.
            # The group must be reachable by keys; if it is not, that failure is the finding.
            other = await self._groups_holding(group, value, d.radio_group)
            if other:
                self.note(f"'{group}' captions several radio groups: option '{value}' is in another one, moving there "
                          f"with Tab")
                d = await self._reach_group(group, other, value)
                group = (d.group_label or "").strip() or group
        cur = d
        seen: set[str] = set()
        keys = ["ArrowDown", "ArrowRight", "ArrowUp", "ArrowLeft"]
        wanted = [c for c in await self.obs.candidates()
                  if c.role == "radio" and (c.group_label or "").strip() == group and self._option_matches(value, c)] if group else []
        if group and d.radio_group and any(w.radio_group == d.radio_group for w in wanted) \
                and d.radio_group in await self._label_groups(group):
            # Several groups under one caption: only this group's option is the one its arrow keys can check (the same
            # option name may be checked already in a sibling group).
            wanted = [w for w in wanted if w.radio_group == d.radio_group]

        async def target_checked() -> ElementDescriptor | None:
            # Arrow keys in a radio group check the radio they land on; that may open a dialog or move focus
            # elsewhere (a drawer for the chosen room). The chosen radio's own state says whether the choice is made.
            for w in wanted:
                if (await self._state(w.fp)).get("checked") is True:
                    return w
            return None

        async def select(c: ElementDescriptor) -> ElementDescriptor:
            st = await self._state(c.fp)
            if st.get("checked") is not True:
                await self.press("Space")
                await self.settle(100)
                st = await self._state(c.fp)
            if st.get("checked") is True:
                return c
            raise StepFailure("no_effect", f"Space did not select radio {c.short()}", {"element": c.model_dump()})

        # Radio groups are laid out vertically or horizontally; some wrap at the ends, some stop. Walk one direction
        # until focus stops moving (an end) or comes back to an option already passed in that walk (it wrapped), then
        # the next direction. Each press may also check the option it lands on, as radio groups do.
        seen.add(cur.fp)
        for key in keys:
            walk: set[str] = {cur.fp}
            for _ in range(40):
                if self._option_matches(value, cur):
                    return await select(cur)
                await self.press(key)
                await self.settle(80)
                hit = await target_checked()
                if hit is not None:
                    self.note(f"the arrow key checked '{hit.short()}'")
                    return hit
                nxt = await self.obs.focused()
                if nxt is None or nxt.fp == cur.fp or nxt.fp in walk or nxt.role != "radio":
                    if nxt is not None and nxt.role == "radio":
                        cur = nxt
                    break
                walk.add(nxt.fp)
                seen.add(nxt.fp)
                cur = nxt
            if self._option_matches(value, cur):
                return await select(cur)
        if len(seen) == 1:
            raise StepFailure(
                "no_effect",
                f"Arrow keys did not move focus within the '{d.group_label or d.name}' group from {cur.short()}",
                {"element": cur.model_dump(), "group": d.group_label},
            )
        raise StepFailure("value_not_set", f"No option '{value}' in group '{d.group_label}'", {"element": d.model_dump()})

    # ---- dates ---------------------------------------------------------------------

    async def _value_holder(self, target: str) -> dict[str, Any] | None:
        for _, cand in await self.visible_matches(target):
            if cand.tag in {"input", "textarea"} or cand.role in {"textbox", "combobox"}:
                return await self._state(cand.fp)
        return None

    async def _date_set(self, target: str, want: date, field_fp: str | None) -> bool:
        if field_fp:
            st = await self._state(field_fp)
            if st.get("exists") and parse_date(st.get("value")) == want:
                return True
        holder = await self._value_holder(target)
        return bool(holder and parse_date(holder.get("value")) == want)

    async def do_set_date(self, step: TaskStep) -> ElementDescriptor:
        want = parse_date(step.value)
        if want is None:
            raise StepFailure("error", f"Unparseable date value '{step.value}'")
        d = await self.reach(step.target)
        attempts: list[str] = []
        if d.editable and not d.readonly:
            text = want.strftime("%m%d%Y") if d.type == "date" else format_date_like(
                want, " ".join([d.placeholder, d.label_text, d.name, d.title])
            )
            if d.type != "date":
                await self.press("ControlOrMeta+a")
            await self.type(text)
            await self.settle(100)
            await self.press("Tab")  # commit, as a user moving on would
            await self.settle(200)
            attempts.append(f"typed '{text}' and pressed Tab")
            if await self._date_set(step.target, want, d.fp):
                return d
            self.note("typed date did not persist after leaving the field; trying the date picker")
            d = await self.reach(step.target)

        cal = await self._open_calendar(d, attempts)
        if cal is None:
            raise StepFailure(
                "value_not_set",
                f"No keyboard-operable way to enter a date in {d.short()} ({'; '.join(attempts)})",
                {"element": d.model_dump(), "attempts": attempts},
            )
        # Move focus into the grid if the picker did not.
        fd = await self.obs.focused_date()
        for _ in range(8):
            if fd:
                break
            await self.press("Tab")
            await self.settle(60)
            fd = await self.obs.focused_date()
        if not fd:
            raise StepFailure(
                "value_not_set",
                "A calendar opened but no day in it could receive keyboard focus",
                {"element": d.model_dump(), "attempts": attempts, "calendar": {k: cal.get(k) for k in ("month", "year", "fp")}},
            )
        for _ in range(120):
            cur = parse_date(fd)
            if cur == want:
                await self.press("Enter")
                await self.settle(200)
                if await self._date_set(step.target, want, d.fp if d.editable else None):
                    return d
                raise StepFailure("value_not_set", "The requested day was focused and Enter pressed, but the field did not update",
                                  {"element": d.model_dump(), "attempts": attempts})
            delta = (want - cur).days if cur else 0
            if cur and (want.year, want.month) != (cur.year, cur.month) and abs(delta) > 27:
                key = "PageDown" if delta > 0 else "PageUp"
            elif delta >= 7:
                key = "ArrowDown"
            elif delta <= -7:
                key = "ArrowUp"
            elif delta > 0:
                key = "ArrowRight"
            else:
                key = "ArrowLeft"
            await self.press(key)
            await self.settle(40)
            nfd = await self.obs.focused_date()
            if nfd == fd:
                raise StepFailure(
                    "value_not_set",
                    f"{key} did not move focus within the calendar (stuck on {fd})",
                    {"element": d.model_dump(), "attempts": attempts},
                )
            fd = nfd
        raise StepFailure("value_not_set", "Calendar navigation did not reach the requested date", {"element": d.model_dump()})

    async def _open_calendar(self, d: ElementDescriptor, attempts: list[str]) -> dict[str, Any] | None:
        cal = await self.obs.calendar()
        if cal:
            return cal
        keys = ["Alt+ArrowDown", "ArrowDown"]
        if not d.editable or d.readonly:
            keys += ["Enter", "Space"]
        for key in keys:
            current = await self.obs.focused()
            if current is None or current.fp != d.fp:
                break
            await self.press(key)
            await self.settle(200)
            attempts.append(f"pressed {key} on {d.short()}")
            cal = await self.obs.calendar()
            if cal:
                return cal
        # Look for a calendar button immediately after the field (a common accessible pattern).
        await self.press("Tab")
        await self.settle(80)
        nxt = await self.obs.focused()
        if nxt is not None and any(w in (nxt.name or nxt.text or "").lower() for w in ("calendar", "date", "choose", "pick")):
            await self.press("Enter")
            await self.settle(250)
            attempts.append(f"pressed Enter on adjacent {nxt.short()}")
            cal = await self.obs.calendar()
            if cal:
                return cal
        else:
            attempts.append("no calendar button follows the field in Tab order")
            await self.press("Shift+Tab")
        return None

    # ---- ranges ---------------------------------------------------------------------

    async def do_set_range(self, step: TaskStep) -> ElementDescriptor:
        d = await self.reach(step.target)
        want = (step.value or "max").lower()
        st = await self._state(d.fp)
        start = st.get("valuenow")
        if want in {"max", "min"}:
            await self.press("End" if want == "max" else "Home")
            await self.settle(120)
            st = await self._state(d.fp)
            limit = st.get("valuemax" if want == "max" else "valuemin")
            if st.get("valuenow") is not None and (limit is None or str(st.get("valuenow")) == str(limit)):
                if st.get("valuenow") != start or (limit is not None and str(start) == str(limit)):
                    return d
            # Fall back to arrow keys.
            key = "ArrowRight" if want == "max" else "ArrowLeft"
            for _ in range(120):
                before = (await self._state(d.fp)).get("valuenow")
                await self.press(key)
                after = (await self._state(d.fp)).get("valuenow")
                if after == before:
                    break
            st = await self._state(d.fp)
            limit = st.get("valuemax" if want == "max" else "valuemin")
            if limit is not None and str(st.get("valuenow")) == str(limit):
                return d
            raise StepFailure("no_effect", f"End/Home and arrow keys did not move {d.short()} to its {want}",
                              {"element": d.model_dump(), "valuenow": st.get("valuenow")})
        try:
            target_val = float(want)
        except ValueError as exc:
            raise StepFailure("error", f"Unsupported range value '{step.value}'") from exc
        first = True
        for _ in range(200):
            now = (await self._state(d.fp)).get("valuenow")
            if now is None:
                break
            if abs(float(now) - target_val) < 1e-9:
                if first:
                    # Already showing the wanted value: a person still moves it (away and back), as the mouse user drags
                    # the thumb in place, so a page that records only a slider that was moved sees the choice.
                    for there, back in (("ArrowRight", "ArrowLeft"), ("ArrowLeft", "ArrowRight")):
                        await self.press(there)
                        await self.settle(60)
                        if (await self._state(d.fp)).get("valuenow") != now:
                            await self.press(back)
                            await self.settle(60)
                            break
                    if abs(float((await self._state(d.fp)).get("valuenow") or now) - target_val) >= 1e-9:
                        continue
                return d
            first = False
            await self.press("ArrowRight" if float(now) < target_val else "ArrowLeft")
            if (await self._state(d.fp)).get("valuenow") == now:
                break
        raise StepFailure("no_effect", f"Arrow keys did not set {d.short()} to {want}", {"element": d.model_dump()})
