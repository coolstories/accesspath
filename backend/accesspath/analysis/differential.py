"""Differential analysis of a standard-agent trace against a keyboard-only trace.

Compares semantic milestones (not action sequences), finds the first meaningful divergence,
and turns keyboard failures into findings only when evidence supports them. Every rule
here is deterministic; no model output is consulted.

Confirmation rules (a keyboard failure becomes a confirmed barrier only if ALL hold):
1. The standard agent completed the same milestone (so the step is achievable at all).
2. The keyboard failure kind is a barrier kind: unreachable, trap, no_effect, value_not_set, obstructed.
3. The kind-specific corroboration holds:
   - unreachable: the evaluator finds the target visible and not focusable by Tab, and at least
     one Tab sweep closed a full cycle through the document;
   - trap: focus stayed inside a region in every sweep (including after Escape) and the
     evaluator finds tabbable elements outside that region;
   - no_effect / value_not_set: the standard agent's interaction with the milestone succeeded, and
     positive evidence ties the keyboard failure to the control the standard agent used: (a) the
     keyboard trace shows focus on that control (the same element, focus inside it, or it inside
     the focused control; one group for radios) while keys were pressed, and they produced no
     change; or (b) the evaluator finds pointer-only listeners on the element; or (c) the evaluator
     finds the standard agent's control visible and not focusable by Tab (and not an item reached
     with arrow keys inside a composite). A keyboard agent that never reached that control is a
     coverage failure, not a barrier;
   - obstructed: the overlay's control could not be reached/operated, while the standard
     agent dismissed the same overlay.
Otherwise the result is "inconclusive" (possible agent navigation failure).
"""

from __future__ import annotations

import re

from typing import Any

from accesspath.analysis.remediation import remediation_for
from accesspath.analysis.wcag import refs
from accesspath.models import (
    Finding,
    MilestoneRow,
    RunStatus,
    RunTrace,
    StepResult,
    TaskDefinition,
    Verdict,
)

BARRIER_KINDS = {"unreachable", "trap", "no_effect", "value_not_set", "obstructed"}
NATIVE_INTERACTIVE_TAGS = {"a", "button", "input", "select", "textarea", "summary"}
# Items a keyboard user reaches with the arrow keys inside their composite (one Tab stop for the whole widget): not
# being focusable by Tab is how they are built, not a barrier.
ARROW_ITEM_ROLES = {"tab", "menuitem", "menuitemradio", "menuitemcheckbox", "option", "treeitem", "gridcell", "radio"}
# Keys that move focus or close something; every other key (Enter, Space, arrows, typing) operates the focused control.
_NON_OPERATING_KEYS = {"Tab", "Shift+Tab", "Escape"}


def _milestones(task: TaskDefinition, std: RunTrace, kb: RunTrace) -> list[MilestoneRow]:
    rows = []
    for i, step in enumerate(task.steps):
        s = std.steps[i] if i < len(std.steps) else None
        k = kb.steps[i] if i < len(kb.steps) else None
        rows.append(
            MilestoneRow(
                index=i,
                label=step.label(),
                standard=s.status if s else "not_run",
                keyboard=k.status if k else "not_run",
                standard_verified=s.milestone_verified if s else None,
                keyboard_verified=k.milestone_verified if k else None,
            )
        )
    return rows


def _first_failed(trace: RunTrace) -> StepResult | None:
    for s in trace.steps:
        if s.status == "failed":
            return s
    return None


def _reproduction(task: TaskDefinition, kb: RunTrace, upto_step: int | None) -> list[str]:
    lines = [f"Open {task.start_url} in a browser and use only the keyboard."]
    run_key: str | None = None
    run_n = 0
    run_focus: str | None = None

    def flush() -> None:
        nonlocal run_key, run_n, run_focus
        if run_key:
            times = f" x{run_n}" if run_n > 1 else ""
            focus = f" (focus: {run_focus})" if run_focus else ""
            lines.append(f"Press {run_key}{times}{focus}")
        run_key, run_n, run_focus = None, 0, None

    labels = _focus_labels(kb)
    for rec in kb.actions:
        if upto_step is not None and rec.step_index is not None and rec.step_index > upto_step:
            break
        kind = rec.action.get("kind")
        if kind == "wait":
            continue
        if kind == "press":
            key = rec.action["key"]
            if key == run_key:
                run_n += 1
            else:
                flush()
                run_key, run_n = key, 1
            run_focus = rec.focus_label or labels.get(rec.focus_after or "", rec.focus_after)
        elif kind == "type":
            flush()
            lines.append(f"Type \"{rec.action['text']}\"")
    flush()
    if len(lines) > 40:
        lines = lines[:20] + [f"... ({len(lines) - 39} more actions in the trace) ..."] + lines[-19:]
    return lines


def _focus_labels(kb: RunTrace) -> dict[str, str]:
    labels: dict[str, str] = {"BODY": "document body"}
    for step in kb.steps:
        for sw in step.sweeps:
            for fp, lbl in zip(sw.stops, sw.stop_labels):
                labels.setdefault(fp, lbl)
    return labels


def _related_axe(std: RunTrace, element: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not element:
        return []
    html = (element.get("outer_html") or "").strip()
    opening = html.split(">", 1)[0] if html else ""
    out = []
    seen = set()
    for state in std.axe_states:
        for v in state.get("violations", []):
            for node in v.get("nodes", []):
                nh = (node.get("html") or "").split(">", 1)[0]
                if opening and nh and (nh == opening) and v["id"] not in seen:
                    seen.add(v["id"])
                    out.append({"rule": v["id"], "impact": v.get("impact"), "help": v.get("help"), "helpUrl": v.get("helpUrl")})
    return out


def _state_divergence(std: RunTrace, kb: RunTrace) -> StepResult | None:
    """The keyboard user finished every step, the mouse user completed the task, and the keyboard user's outcome was
    not verified. Find the first step after which a form holder the MOUSE user's step changed holds a different value
    for the keyboard user (a hidden id the click on a suggestion set; an option highlighted but not selected). That step
    did not have the same effect by keyboard: it is reported as a failed step ("value_not_set"), and goes through the
    same confirmation, equivalence search and repeat as any other. Values that differ from page load (tokens) are never
    compared: only holders the mouse step itself changed."""
    if kb.status == RunStatus.COMPLETED:
        return None
    for s_std, s_kb in zip(std.steps, kb.steps):
        if s_std.status != "ok" or s_kb.status != "ok":
            return None
        mouse = s_std.evidence.get("state_change")
        keys = s_kb.evidence.get("state_change")
        if not isinstance(mouse, dict) or not isinstance(keys, dict):
            return None
        if "url" in (s_std.evidence.get("page_change") or []):
            # The mouse user's step opened another page: its holders (a sign-in form's "next" field set to the new
            # address) belong to that page, not to anything the step set (Phase 8e: live5 rnib "Reach 'Your eyes'").
            return None
        if not mouse:
            continue
        cumulative_kb = _state_after(kb, s_kb.index)
        diffs = {k: (v, cumulative_kb.get(k)) for k, v in mouse.items() if v not in ("", None) and cumulative_kb.get(k) != v}
        if diffs:
            k, (want, got) = next(iter(diffs.items()))
            label = k.partition(":")[2] or k
            failed = s_kb.model_copy(deep=True)
            failed.status = "failed"
            failed.failure_kind = "value_not_set"
            failed.message = (f"The keyboard user's step finished but did not have the mouse user's effect: '{label}' became "
                              f"'{want}' for the mouse user and is '{got or ''}' for the keyboard user")
            failed.evidence["state_divergence"] = {kk: {"mouse": a, "keyboard": b} for kk, (a, b) in list(diffs.items())[:6]}
            kb.steps[s_kb.index] = failed
            return failed
    return None


_STOP = {"the", "and", "for", "your", "you", "with", "from", "this", "that", "please", "choose", "select", "enter",
         "field", "required", "must", "least", "one", "a", "an", "of", "to", "in", "on", "or", "is", "are"}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) >= 3 and w not in _STOP}


def _refusal_divergence(task: TaskDefinition, std: RunTrace, kb: RunTrace, upto: int | None = None) -> StepResult | None:
    """The keyboard user finished every step and was refused; the mouse user completed. If the page answered the
    keyboard user with a message it never showed the mouse user, and that message names the control of one of the
    task's steps (all of that control's significant words appear in it), that step did not take effect by keyboard. It
    is reported as failed ("value_not_set") and goes through the usual confirmation, equivalence search and repeat."""
    if kb.status == RunStatus.COMPLETED or len(kb.steps) != len(std.steps):
        return None
    end = len(kb.steps) if upto is None else upto  # steps [0, end) all finished for the keyboard user
    if end < 2 or any(s.status != "ok" for s in kb.steps[:end]) or any(s.status != "ok" for s in std.steps):
        return None
    std_lines = {x for s in std.steps for x in (s.evidence.get("new_text") or [])}
    refusals = [x for s in kb.steps[max(0, end - 2):end] for x in (s.evidence.get("new_text") or []) if x not in std_lines]
    if not refusals:
        return None
    for line in refusals:
        lw = _words(line)
        # The LAST step that touched the named control is the one whose effect the page refused: its own target, or a
        # control the mouse user's same step set (a suggestion that fills the address field).
        for s_kb in reversed(kb.steps[:end - 1]):
            s_std = std.steps[s_kb.index] if s_kb.index < len(std.steps) else None
            set_by_mouse = [d.get("label") for d in ((s_std.evidence.get("delta") or []) if s_std else []) if d.get("label")]
            names = [n for n in (s_kb.step.target, s_kb.target.name if s_kb.target else None, *set_by_mouse) if n]
            for name in names:
                nw = _words(name)
                if nw and nw <= lw:
                    failed = s_kb.model_copy(deep=True)
                    failed.status = "failed"
                    failed.failure_kind = "value_not_set"
                    failed.message = (f"The keyboard user's step finished, but the page then refused the submission with "
                                      f"'{line[:160]}', which names this step's control ('{name[:60]}'); the mouse user "
                                      "was not refused")
                    failed.evidence["refusal"] = line[:200]
                    kb.steps[s_kb.index] = failed
                    return failed
    # No message names a control in full ("Choose the shop from the suggestions." for "Which shop is it going back
    # to?"): the step whose control shares the most words with the message, where the keyboard user took a substitute
    # route (typed instead of picking a suggestion) or the shared words are at least two, is the one refused.
    best: tuple[int, StepResult, str, str] | None = None
    for line in refusals:
        lw = _words(line)
        for s_kb in kb.steps[:end - 1]:
            s_std = std.steps[s_kb.index] if s_kb.index < len(std.steps) else None
            set_by_mouse = [d.get("label") for d in ((s_std.evidence.get("delta") or []) if s_std else []) if d.get("label")]
            substitute = any("equivalent keyboard route" in n for n in s_kb.notes)
            for name in [n for n in (s_kb.step.target, s_kb.target.name if s_kb.target else None, *set_by_mouse) if n]:
                shared = len(_words(name) & lw)
                if shared and (substitute or shared >= 2):
                    score = shared + (2 if substitute else 0)
                    if best is None or score > best[0]:
                        best = (score, s_kb, line, name)
    if best is None:
        # The message shares no words with any control, but exactly one step was done by a substitute route: that
        # step is the only one whose method differed from the mouse user's.
        subs = [x for x in kb.steps[:end - 1] if any("equivalent keyboard route" in n for n in x.notes)]
        if len(subs) == 1:
            x = subs[0]
            best = (0, x, refusals[0], x.target.name if x.target and x.target.name else x.step.target)
    if best is not None:
        _, s_kb, line, name = best
        failed = s_kb.model_copy(deep=True)
        failed.status = "failed"
        failed.failure_kind = "value_not_set"
        failed.message = (f"The keyboard user's step finished, but the page then refused the submission with '{line[:160]}', "
                          f"which refers to this step's control ('{name[:60]}')"
                          + (" after the keyboard user had to take a substitute route for it" if any(
                              "equivalent keyboard route" in n for n in s_kb.notes) else "")
                          + "; the mouse user was not refused")
        failed.evidence["refusal"] = line[:200]
        kb.steps[s_kb.index] = failed
        return failed
    return None


def _same_page(std: RunTrace) -> bool:
    """The mouse user's run ended on the page it began on (path compared): its steps were in-page."""
    from urllib.parse import urlsplit

    a, b = urlsplit(std.start_url or "").path.rstrip("/"), urlsplit(std.final_url or std.start_url or "").path.rstrip("/")
    return a == b


def _hover_failed(kb: RunTrace, s_kb: StepResult, shown: str) -> StepResult:
    failed = s_kb.model_copy(deep=True)
    failed.status = "failed"
    failed.failure_kind = "no_effect"
    failed.message = (f"Keyboard focus on '{s_kb.step.target}' did not show {shown}, which the mouse user's hover on it "
                      "showed")
    failed.evidence["hover_divergence"] = True
    kb.steps[s_kb.index] = failed
    return failed


def _hover_divergence(std: RunTrace, kb: RunTrace, kb_step: StepResult | None = None) -> StepResult | None:
    """A hover's effect not reproduced by the keyboard (Phase 8d: a menu shown only on :hover). Two forms, both for
    in-page tasks only (a menu of links to other pages is judged by the navigation tasks and their alternatives):
    the keyboard user finished every step (the hover's keyboard form is focus on the trigger) but not the outcome, and
    the last step was a hover that both completed; or the keyboard user could not find, right after such a hover,
    the control the mouse user then used. The hover step is reported as failed ("no_effect") and goes through the
    same confirmation, AI keyboard user and repeat as any other."""
    if not _same_page(std):
        return None
    if kb_step is None:
        if kb.status == RunStatus.COMPLETED or not std.steps or len(kb.steps) != len(std.steps):
            return None
        s_std, s_kb = std.steps[-1], kb.steps[-1]
        if s_std.step.action == "hover" and s_std.status == "ok" and s_kb.status == "ok" \
                and all(x.status == "ok" for x in kb.steps):
            return _hover_failed(kb, s_kb, "what the task needed")
        return None
    i = kb_step.index
    if kb_step.failure_kind not in {"not_found", "trap"} or i < 1 or i >= len(std.steps) or i - 1 >= len(kb.steps):
        return None
    if kb_step.failure_kind == "trap":
        # A tiny tab order (the menu's trigger alone) looks like a trap; it is this case only when the control the
        # mouse user then used was not shown to the keyboard user.
        el = (kb_step.evidence.get("evaluator") or {}).get("element") or {}
        if el.get("visible") is True:
            return None
    s_std, s_kb = std.steps[i - 1], kb.steps[i - 1]
    if s_std.step.action == "hover" and s_std.status == "ok" and s_kb.status == "ok" and std.steps[i].status == "ok":
        return _hover_failed(kb, s_kb, f"'{kb_step.step.target}'")
    return None


def _state_after(trace: RunTrace, index: int) -> dict[str, str]:
    """The holders' values after step `index`, accumulated from the per-step changes."""
    out: dict[str, str] = {}
    for st in trace.steps[: index + 1]:
        ch = st.evidence.get("state_change")
        if isinstance(ch, dict):
            out.update(ch)
    return out


def _in_page_target(el: dict[str, Any]) -> bool:
    """The element is not a link to another page (no href, a fragment, an empty or a script href)."""
    m = re.search(r'\shref\s*=\s*"([^"]*)"', str(el.get("outer_html") or "")[:300])
    if m is None:
        return True
    href = m.group(1).strip()
    return href == "" or href.startswith("#") or href.lower().startswith("javascript:")


def _norm(text: Any) -> str:
    return " ".join(str(text or "").split()).casefold()


def _inside(inner: str, outer: str) -> bool:
    """Fingerprint `inner` is a descendant of `outer` (a light-DOM child path, or a path into its shadow root/frame).
    A descendant with an id of its own has a path that does not start with its ancestor's: then this says False."""
    return inner.startswith(outer + " > ") or inner.startswith(outer + " >>> ")


def _mouse_control(std_step: StepResult) -> tuple[set[str], list[dict[str, Any]]]:
    """The control the standard agent operated at this step: its fingerprints (the element, the form control it stands
    for, the focusable container holding it, the element its click landed on) and its descriptors."""
    descs: list[dict[str, Any]] = []
    if std_step.target is not None:
        descs.append(std_step.target.model_dump())
    landed = std_step.evidence.get("landed_on")
    if isinstance(landed, dict) and landed.get("fp"):
        descs.append(landed)
    fps = {d.get(k) for d in descs for k in ("fp", "owner_fp", "focus_owner_fp")}
    return {f for f in fps if f and f != "BODY"}, descs


def _keyboard_operated(kb_step: StepResult, kb_actions: list[Any] | None) -> tuple[set[str], list[dict[str, Any]]]:
    """Where keyboard focus was while the keyboard agent pressed keys that operate a control at this step (Enter,
    Space, arrows, typing; not Tab, Shift+Tab or Escape), read from the trace's per-action focus record: the focus
    before and after each such key. For a hover step focus itself is the operation (its keyboard form), so every focus
    position of the step counts. Also the agent's own record of the element it reached and operated (the step's
    `target` when it finished; the failure's `element`, which the keyboard handlers record after reaching it)."""
    fps: set[str] = set()
    hover = kb_step.step.action == "hover"
    before: str | None = None
    for rec in kb_actions or []:
        kind = rec.action.get("kind")
        if kind == "wait":
            continue
        if rec.step_index == kb_step.index:
            key = rec.action.get("key")
            if kind == "type" or (kind == "press" and (hover or key not in _NON_OPERATING_KEYS)):
                fps.update(f for f in (before, rec.focus_after) if f)
        before = rec.focus_after
    descs: list[dict[str, Any]] = []
    if kb_step.target is not None:
        descs.append(kb_step.target.model_dump())
    el = kb_step.evidence.get("element")
    if isinstance(el, dict) and el.get("fp"):
        descs.append(el)
    fps.update(d["fp"] for d in descs if d.get("fp"))
    fps.discard("BODY")
    return fps, descs


def _reached_mouse_control(kb_step: StepResult, std_step: StepResult, kb_actions: list[Any] | None) -> str | None:
    """Positive evidence that the keyboard agent's keys were pressed on the control the standard agent used at this
    step; a short description of it, or None. The same element, focus inside it, or it inside the control the keyboard
    agent operated (an option inside the listbox it focused); one radio group (one Tab stop, the arrow keys move
    within it); or, when the two sessions gave the element different paths, the same tag, role and accessible name."""
    m_fps, m_descs = _mouse_control(std_step)
    if not m_fps:
        return None
    k_fps, k_descs = _keyboard_operated(kb_step, kb_actions)
    chosen = {d["fp"] for d in k_descs if d.get("fp")}
    for f in k_fps:
        for m in m_fps:
            if f == m:
                return "keyboard focus was on the control the mouse user used while its keys were pressed"
            if _inside(f, m):
                return "keyboard focus was inside the control the mouse user used while its keys were pressed"
            if f in chosen and _inside(m, f):
                return "the control the mouse user used is inside the one the keyboard user focused and operated"
    for k in k_descs:
        for m in m_descs:
            if k.get("radio_group") and k.get("radio_group") == m.get("radio_group"):
                return "keyboard focus was in the radio group the mouse user chose from while its keys were pressed"
            name = _norm(m.get("name"))
            if name and _norm(k.get("name")) == name and k.get("tag") == m.get("tag") and (k.get("role") or "") == (m.get("role") or ""):
                return "the keyboard user focused and operated a control with the same tag, role and name as the mouse user's"
    holder = kb_step.evidence.get("equivalent_holder")
    if holder and kb_step.evidence.get("target_never_appeared") and (kb_actions is None or holder in k_fps):
        # The control the mouse user clicked never appeared for the keyboard user; the field its click set (the step's
        # recorded effect) was focused and its keys could not set the value: that field is the step's control by keyboard.
        return "the control the mouse user clicked never appeared by keyboard; the field it sets was focused and keys could not set it"
    return None


def _not_tabbable_mouse_control(std_step: StepResult, kb_ev: dict[str, Any]) -> dict[str, Any] | None:
    """Evaluator evidence that the control the standard agent used exists, is visible and is not focusable by Tab: the
    `unreachable` rule's evidence. Items reached with arrow keys inside a composite (options, radios, tabs...), labels,
    and parts of a focusable owner are excluded: not being Tab stops is how they are built."""
    _, m_descs = _mouse_control(std_step)
    std_el = (std_step.evidence.get("evaluator") or {}).get("element") or {}
    kb_el = kb_ev.get("element") or {}
    for el in (std_el, kb_el):
        if not (el.get("exists") and el.get("fp") and el["fp"] == (std_step.target.fp if std_step.target else None)):
            continue
        if el.get("focusable_by_tab") is not False or el.get("visible") is False:
            continue
        parts = [el, *m_descs]
        if any(d.get("role") in ARROW_ITEM_ROLES or d.get("tag") in {"label", "option"} or d.get("owner_fp")
               or d.get("focus_owner_fp") for d in parts):
            continue
        return el
    return None


def _confirm(kb_step: StepResult, std_step: StepResult | None, std_prev: StepResult | None = None,
             kb_prev: StepResult | None = None, kb_actions: list[Any] | None = None) -> tuple[bool, str, str]:
    """Return (confirmed, confidence, rationale). `kb_actions` is the keyboard trace's action record (with the focus
    after each action): where focus was while keys were pressed. The keyboard agent's own record of the element it
    reached and operated (the step's target, the failure's element) is focus evidence with or without it."""
    if std_step is None or std_step.status != "ok":
        return False, "low", "the standard agent did not complete this milestone, so the failure cannot be attributed to keyboard access"
    kind = kb_step.failure_kind
    ev = kb_step.evidence.get("evaluator", {})
    el = ev.get("element") or {}
    sweeps = kb_step.sweeps
    if (kind in {"unreachable", "trap"} and el.get("exists") and el.get("visible") is False and _in_page_target(el)
            and std_prev is not None and std_prev.status == "ok" and std_prev.step.action == "hover"
            and kb_prev is not None and kb_prev.status == "ok" and kb_prev.step.action == "hover"):
        # The mouse user's hover showed it; the keyboard user's equivalent (focus on the same trigger) did not, and it
        # is still hidden: a control shown only on mouse hover (Phase 8d: a dropdown's in-page items). Links to other
        # pages are left to the navigation tasks, where another route to the page clears them.
        return True, "medium", (f"the control is shown only while the mouse hovers '{std_prev.step.target}'; keyboard focus "
                                "on it did not show the control, which stayed hidden")
    if kind == "unreachable":
        full_cycle = any(s.outcome == "cycle" and s.includes_body for s in sweeps)
        if el.get("exists") and el.get("focusable_by_tab") is False and el.get("visible", True):
            return True, "high" if full_cycle else "medium", (
                "evaluator: target is visible but not focusable by Tab"
                + ("; a Tab sweep cycled through the whole document without reaching it" if full_cycle else "")
            )
        if el.get("exists") and el.get("focusable_by_tab"):
            return False, "low", "evaluator reports the target IS tabbable; the keyboard agent's failure to reach it is unexplained"
        return False, "low", "evaluator could not inspect the target element"
    if kind == "trap":
        outside = ev.get("trap_outside_tabbables")
        all_trapped = bool(sweeps) and all(s.outcome == "stuck" or (s.outcome == "cycle" and not s.includes_body) for s in sweeps)
        if all_trapped and outside == 0 and el.get("exists") and el.get("focusable_by_tab") is False and el.get("visible", True):
            # The "region" was the page's whole tab order (nothing tabbable outside it): not a trap, a full cycle that
            # never reached a target which cannot take focus.
            return True, "high", ("evaluator: target is visible but not focusable by Tab; the sweeps cycled through the "
                                  f"page's whole tab order ({ev.get('tabbable_count', '?')} element(s)) without reaching it")
        if all_trapped and outside and outside > 0:
            if ev.get("trap_in_modal"):
                return True, "medium", f"focus confined to an open modal dialog that offers no keyboard exit; {outside} tabbable elements outside"
            return True, "high", f"focus confined to {len(kb_step.evidence.get('trap_region', []))} element(s) in every sweep and after Escape; {outside} tabbable elements exist outside"
        if el.get("exists") and el.get("focusable_by_tab") is False and el.get("visible", True):
            # Whether or not focus is held (a field that takes focus back on a timer is not consistent from sweep to
            # sweep), the target itself cannot take keyboard focus: the same evidence as an unreachable target.
            return True, "medium", ("evaluator: target is visible but not focusable by Tab (focus was also held near it, "
                                    "but not consistently across sweeps)")
        return False, "low", "trap pattern not consistent across sweeps or no tabbable elements outside the region"
    if (kind == "no_effect" and std_step.evidence.get("native_tooltip") and kb_step.step.action == "hover"
            and std_step.step.action == "hover"):
        # The mouse user's hover showed the element's title as the browser's tooltip; a browser never shows a title for
        # keyboard focus, and focus on the element showed nothing in the page either (Phase 8f).
        return True, "medium", (f"words only in the title of '{std_step.step.target}' (\"{std_step.evidence['native_tooltip'][:60]}\"): "
                                "the browser shows them as a tooltip on mouse hover; keyboard focus on it showed nothing")
    if kind == "no_effect" and std_step.evidence.get("page_change") == [] and not std_step.evidence.get("delta"):
        return False, "low", ("the mouse user's same step changed nothing on the page either (only focus moved): no "
                              "difference in effect to attribute")
    if kind in {"no_effect", "value_not_set"}:
        listeners = ev.get("listeners") or {}
        if listeners.get("pointer_only"):
            return True, "high", f"keys had no effect; evaluator: element has pointer listeners only ({', '.join(listeners.get('element', []))})"
        reached = _reached_mouse_control(kb_step, std_step, kb_actions)
        if reached:
            return True, "medium", (f"{reached}, and they did not have the effect the mouse user's interaction had "
                                    "while the standard agent completed the same milestone")
        if _not_tabbable_mouse_control(std_step, ev) is not None:
            return True, "medium", (f"evaluator: the control the mouse user used ({std_step.target.short() if std_step.target else 'its target'}) "
                                    "is visible but not focusable by Tab")
        used = std_step.target.short() if std_step.target else "the control the mouse user used"
        return False, "low", (f"the keyboard agent never reached the control the mouse user used ({used}), so this is a "
                              "coverage failure of the keyboard agent, not evidence of a barrier")
    if kind == "obstructed":
        return True, "high" if kb_step.sweeps else "medium", "the overlay was dismissed with the mouse but its controls could not be operated by keyboard"
    return False, "low", f"failure kind '{kind}' is not a barrier kind"


TITLES = {
    "unreachable": "Control cannot be reached with the keyboard",
    "trap": "Keyboard trap",
    "no_effect": "Control does not respond to keyboard activation",
    "value_not_set": "Value cannot be set with the keyboard",
    "obstructed": "Blocking overlay cannot be dismissed with the keyboard",
}


def _barrier_finding(task: TaskDefinition, std: RunTrace, kb: RunTrace, kb_step: StepResult,
                     std_step: StepResult | None, confidence: str, rationale: str) -> Finding:
    kind = kb_step.failure_kind or "error"
    if kind == "trap" and rationale.startswith("evaluator: target is visible but not focusable by Tab"):
        # The agent saw focus confined, but the evaluator found the target cannot take focus at all (a page with no
        # other tab stops): the barrier is an unreachable control, not a trap (Phase 8d: concertina "Keyboard trap").
        kind = "unreachable"
    ev = kb_step.evidence.get("evaluator", {})
    el_ev = ev.get("element") or {}
    element = dict(el_ev) if el_ev.get("exists") else (kb_step.evidence.get("element") or kb_step.evidence.get("visible_candidate"))
    wcag_codes = ["2.1.1"]
    if kind == "trap":
        wcag_codes = ["2.1.2"]
    if kind == "obstructed" and any(s.outcome != "found" and not s.includes_body for s in kb_step.sweeps):
        wcag_codes = ["2.1.1", "2.1.2"]
    if element and element.get("tag") not in NATIVE_INTERACTIVE_TAGS and not element.get("role") and kind in {"unreachable", "no_effect"}:
        wcag_codes.append("4.1.2")
    std_desc = std_step.target.short() if std_step and std_step.target else "the same control"
    evidence: list[dict[str, Any]] = [
        {"type": "keyboard_failure", "source": "keyboard agent trace", "detail": kb_step.message},
        {"type": "standard_success", "source": "standard agent trace", "detail": f"standard agent completed '{kb_step.step.label()}' using {std_desc}"},
        {"type": "corroboration", "source": "independent evaluator", "detail": rationale},
    ]
    for sw in kb_step.sweeps:
        evidence.append({
            "type": "tab_sweep", "source": "keyboard agent trace",
            "detail": f"{sw.direction} sweep: {sw.outcome} after {sw.presses} presses, {len(sw.stops)} distinct stops"
                      + (", includes document body (full cycle)" if sw.includes_body else ""),
            "stops": sw.stop_labels[:40],
        })
    if ev.get("listeners", {}).get("exists"):
        evidence.append({"type": "event_listeners", "source": "independent evaluator (CDP)", "detail": ev["listeners"]})
    if el_ev.get("exists"):
        evidence.append({"type": "dom", "source": "independent evaluator", "detail": el_ev.get("outer_html", "")})
    kb_frames = [f.file for f in kb.frames if f.step_index == kb_step.index]
    std_frames = [f.file for f in std.frames if f.step_index == kb_step.index]
    if kb_frames or std_frames:
        evidence.append({"type": "screenshots", "source": "recorded frames", "keyboard": kb_frames, "standard": std_frames})
    expected = {
        "unreachable": "Every control needed to complete the task can be reached with Tab/Shift+Tab.",
        "trap": "Focus can always move away from a component using Tab, Shift+Tab or a documented key such as Escape.",
        "no_effect": "A focused control can be activated with Enter or Space.",
        "value_not_set": "The value can be entered or chosen with the keyboard alone.",
        "obstructed": "An overlay that blocks the page can be dismissed with the keyboard.",
    }.get(kind, "The milestone can be completed with the keyboard.")
    return Finding(
        id=f"F-{kb_step.index + 1}-{kind}",
        kind=kind,
        title=("Content shown only on mouse hover" if kb_step.evidence.get("hover_divergence")
               else TITLES.get(kind, "Keyboard barrier")),
        severity="critical",
        confidence=confidence,  # type: ignore[arg-type]
        blocking=True,
        task_id=task.id,
        step_index=kb_step.index,
        milestone=kb_step.step.label(),
        element=element,
        expected=expected,
        observed=kb_step.message + _focus_returned_note(kb_step),
        reproduction=_reproduction(task, kb, kb_step.index),
        evidence=evidence,
        wcag=refs(*wcag_codes),
        remediation=remediation_for(kind, element, ev.get("listeners")),
        related_axe=_related_axe(std, element),
    )


def _focus_returned_note(kb_step: Any) -> str:
    """Phase 5: where focus went by itself after the failure, when it is an earlier control (it takes focus back)."""
    back = kb_step.evidence.get("focus_returned_to") or {}
    if not back.get("fp"):
        return ""
    return (f". Afterwards keyboard focus was back on {back.get('name')} (used at step {int(back.get('step', 0)) + 1}) "
            "without the user moving it there: that earlier control takes focus back, which is what blocks this step")


def _focus_findings(task: TaskDefinition, kb: RunTrace) -> list[Finding]:
    out: list[Finding] = []
    by_kind: dict[str, list[Any]] = {}
    for e in kb.focus_events:
        by_kind.setdefault(e.kind, []).append(e)
    meta = {
        "dialog_opened_focus_outside": ("Focus not moved into a newly opened dialog", "moderate", "2.4.3",
                                        "Focus moves into a dialog when it opens."),
        "focus_lost": ("Focus lost to the document body", "moderate", "2.4.3",
                       "Focus remains on, or moves to, a logical element after an interaction."),
        "invisible_focus_stop": ("Focus moves to invisible elements", "moderate", "2.4.7",
                                 "Every focus stop is visible on screen."),
    }
    for kind, events in by_kind.items():
        title, severity, sc, expected = meta[kind]
        first = events[0]
        out.append(
            Finding(
                id=f"F-{kind}",
                kind=kind,
                title=title + (f" ({len(events)} occurrences)" if len(events) > 1 else ""),
                severity=severity,  # type: ignore[arg-type]
                confidence="medium",
                blocking=False,
                task_id=task.id,
                step_index=first.step_index,
                milestone=task.steps[first.step_index].label() if first.step_index is not None and first.step_index < len(task.steps) else None,
                element=first.element.model_dump() if first.element else None,
                expected=expected,
                observed="; ".join(e.detail for e in events[:5]),
                reproduction=_reproduction(task, kb, first.step_index),
                evidence=[{"type": "focus_event", "source": "keyboard agent trace", "t": e.t, "detail": e.detail} for e in events[:10]],
                wcag=refs(sc),
                remediation=remediation_for(kind, first.element.model_dump() if first.element else None),
            )
        )
    return out


def _positive_tabindex_finding(task: TaskDefinition, kb: RunTrace) -> Finding | None:
    items: list[dict[str, Any]] = []
    for s in kb.steps:
        items.extend(s.evidence.get("evaluator", {}).get("positive_tabindex", []))
    if not items:
        return None
    uniq = {i.get("fp"): i for i in items}
    return Finding(
        id="F-positive-tabindex",
        kind="positive_tabindex",
        title=f"Positive tabindex overrides the focus order ({len(uniq)} elements)",
        severity="moderate",
        confidence="medium",
        blocking=False,
        task_id=task.id,
        element=next(iter(uniq.values())),
        expected="Focus order follows the reading/visual order of the page.",
        observed="Elements with tabindex > 0 are visited before all other elements regardless of their position.",
        evidence=[{"type": "dom", "source": "independent evaluator", "detail": [f"{v.get('tag')} '{v.get('name', '')}' tabindex={v.get('tabindex')}" for v in uniq.values()]}],
        wcag=refs("2.4.3"),
        remediation=remediation_for("positive_tabindex", None),
    )


def analyze(task: TaskDefinition, std: RunTrace, kb: RunTrace) -> tuple[Verdict, str, list[MilestoneRow], dict[str, Any] | None, list[Finding]]:
    milestones = _milestones(task, std, kb)
    findings: list[Finding] = []
    first_div: dict[str, Any] | None = None

    for row in milestones:
        if row.standard == "ok" and row.keyboard != "ok":
            kb_step = kb.steps[row.index]
            first_div = {
                "index": row.index,
                "milestone": row.label,
                "standard": "completed",
                "keyboard": kb_step.failure_kind or kb_step.status,
                "message": kb_step.message,
                "standard_element": std.steps[row.index].target.short() if std.steps[row.index].target else None,
            }
            break
        if row.standard != "ok" and row.keyboard == "ok":
            first_div = {"index": row.index, "milestone": row.label, "standard": std.steps[row.index].failure_kind or row.standard,
                         "keyboard": "completed", "message": std.steps[row.index].message}
            break

    findings.extend(_focus_findings(task, kb))
    pt = _positive_tabindex_finding(task, kb)
    if pt:
        findings.append(pt)

    if std.status == RunStatus.CANCELLED or kb.status == RunStatus.CANCELLED:
        return "cancelled", "Run was cancelled", milestones, first_div, findings
    if std.status == RunStatus.APP_FAILURE or kb.status == RunStatus.APP_FAILURE:
        return "app_failure", f"Application failure: {std.status_reason or kb.status_reason}", milestones, first_div, findings

    std_ok = std.status == RunStatus.COMPLETED
    std_unverified = std.status == RunStatus.UNVERIFIED
    kb_ok = kb.status == RunStatus.COMPLETED

    if std.status == RunStatus.TIMEOUT:
        return "timeout", "The standard agent timed out; no comparison possible", milestones, first_div, findings
    if not (std_ok or std_unverified):
        return ("inconclusive", f"The standard agent did not complete the task ({std.status.value}: {std.status_reason}); "
                "a keyboard result cannot be attributed to accessibility", milestones, first_div, findings)

    if std_ok and kb_ok:
        if held_only(std) or held_only(kb):
            # Item 6: on a live site the guard holds the request, so the site's answer is never seen. Both agents
            # reached the submission with the typed data; that is what was verified, and the reason says so.
            return ("no_barrier", "Both agents reached the task's submission carrying the typed data (held by the live-site "
                    "guard, never sent); the site's response was not observed", milestones, first_div, findings)
        return "no_barrier", "Both agents completed the task and the outcome was independently verified", milestones, first_div, findings
    if std_unverified and kb.status == RunStatus.UNVERIFIED:
        return "unverified", "Both agents finished every step, but there is no independent completion check for this target", milestones, first_div, findings

    kb_step = _first_failed(kb)
    if kb_step is None and std_ok:
        kb_step = _state_divergence(std, kb) or _refusal_divergence(task, std, kb) or _hover_divergence(std, kb)
    if kb_step is None:
        return ("inconclusive", f"Keyboard agent finished all steps but the outcome check failed ({kb.status.value}: "
                f"{kb.verification.message if kb.verification else ''})", milestones, first_div, findings)
    if kb_step.failure_kind == "timeout" or kb.status == RunStatus.TIMEOUT:
        return "timeout", f"Keyboard agent timed out at '{kb_step.step.label()}'", milestones, first_div, findings
    std_step = std.steps[kb_step.index] if kb_step.index < len(std.steps) else None
    if kb_step.failure_kind in {"not_found", "trap"} and std_ok:
        # The step's control never appeared for the keyboard user. If the page had refused an earlier step's input
        # (a message naming that control), the failure belongs to that earlier step; if an earlier hover showed it to
        # the mouse user, to that hover.
        earlier = (_refusal_divergence(task, std, kb, upto=kb_step.index) if kb_step.failure_kind == "not_found"
                   else None) or _hover_divergence(std, kb, kb_step)
        if earlier is not None:
            kb_step, std_step = earlier, std.steps[earlier.index]
    if kb_step.failure_kind not in BARRIER_KINDS:
        return ("inconclusive", f"Keyboard agent failed at '{kb_step.step.label()}' ({kb_step.failure_kind}: {kb_step.message}); "
                "treated as a possible agent navigation failure", milestones, first_div, findings)
    std_prev = std.steps[kb_step.index - 1] if 0 < kb_step.index <= len(std.steps) else None
    kb_prev = kb.steps[kb_step.index - 1] if 0 < kb_step.index <= len(kb.steps) else None
    confirmed, confidence, rationale = _confirm(kb_step, std_step, std_prev, kb_prev, kb.actions)
    if not confirmed:
        return ("inconclusive", f"Keyboard agent failed at '{kb_step.step.label()}' but evidence is insufficient: {rationale}",
                milestones, first_div, findings)
    finding = _barrier_finding(task, std, kb, kb_step, std_step, confidence, rationale)
    findings.insert(0, finding)
    note = "" if std_ok else " (task completion itself is unverified for this target)"
    return ("barrier_confirmed", f"{finding.title} at milestone '{kb_step.step.label()}' — {rationale}{note}",
            milestones, first_div, findings)


def held_only(run: Any) -> bool:
    """The run's verification rests only on a request the live-site guard held (no visible text or page check):
    the person's data reached the submission, but what the site would have answered was never observed."""
    v = getattr(run, "verification", None)
    checks = list(getattr(v, "checks", None) or [])
    if not checks or any(c.get("kind") != "submission" for c in checks):
        return False
    last = (checks[0] or {}).get("last") or {}
    return bool(last.get("intercepted"))
