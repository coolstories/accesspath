"""Rule-based remediation guidance.

Text is produced from templates keyed on the finding kind and the observed element. It is
labelled "rule-based" and is never presented as a verified fix: verification only happens
when a retest of the same task passes (see orchestrator.retest).
"""

from __future__ import annotations

from typing import Any


def _el(element: dict[str, Any] | None) -> str:
    if not element:
        return "the control"
    tag = element.get("tag", "element")
    name = element.get("name") or element.get("text") or ""
    role = element.get("role") or ""
    bits = f"<{tag}{' role=' + role if role else ''}>"
    return f"{bits} '{name[:50]}'" if name else bits


def remediation_for(kind: str, element: dict[str, Any] | None, listeners: dict[str, Any] | None = None) -> str:
    el = _el(element)
    tag = (element or {}).get("tag", "")
    role = (element or {}).get("role", "")
    pointer = sorted(set((listeners or {}).get("element", [])) & {"click", "mousedown", "mouseup", "pointerdown", "pointerup"})
    if kind == "unreachable":
        if tag == "label":
            return (
                f"{el} is a visible label for a form control that cannot receive focus. Keep the native input in the "
                "accessibility tree and focus order (visually hide it with a clip/opacity technique instead of display:none "
                "or visibility:hidden) and style its :focus-visible state on the card."
            )
        base = (
            f"{el} is operable with a pointer but is not in the keyboard focus order. Prefer a native element "
            "(<button> for actions, <a href> for navigation, <input> for values) which is focusable and keyboard-operable "
            "by default."
        )
        if tag in {"div", "span", "li", "td", "svg", "img"} or not role:
            base += " If a custom element must be used, add tabindex=\"0\", an appropriate role, an accessible name, and Enter/Space key handling."
        return base
    if kind == "no_effect":
        detail = f" Its listeners are pointer-only ({', '.join(pointer)})." if pointer else ""
        return (
            f"{el} receives focus but ignores Enter and Space.{detail} Handle activation through the 'click' event on a "
            "native <button> (browsers fire click for Enter/Space), or add a keydown handler for Enter and Space on custom "
            "controls. Avoid binding actions only to mousedown/pointerdown."
        )
    if kind == "trap":
        return (
            "Focus cannot leave this region with Tab, Shift+Tab or Escape. Do not call preventDefault() on Tab/Shift+Tab "
            "keydown events unless focus is moved to the next/previous logical element, and do not re-focus an element "
            "from blur/focusout handlers. If a component must capture Tab (e.g. a code editor), document and support an "
            "exit key such as Escape."
        )
    if kind == "value_not_set":
        return (
            f"The value of {el} cannot be set with the keyboard. Allow typing a value directly in the text field and keep "
            "it on blur, or provide a keyboard-operable picker (e.g. the WAI-ARIA APG date picker dialog: a button opens a "
            "grid where arrow keys move by day, Page Up/Down by month and Enter selects)."
        )
    if kind == "obstructed":
        return (
            "An overlay blocks the page and cannot be dismissed with the keyboard. Make its dismiss/accept controls native "
            "<button> elements inside the dialog's focus order, move focus into the dialog when it opens, and close it on "
            "Escape when appropriate."
        )
    if kind == "dialog_opened_focus_outside":
        return (
            "When a dialog opens, move focus to the first focusable element inside it (or to the dialog itself with "
            "tabindex=\"-1\"), keep focus within it while it is modal, and return focus to the trigger when it closes."
        )
    if kind == "focus_lost":
        return (
            "After this interaction focus falls back to the document body, so keyboard and screen reader users lose their "
            "place. Move focus to a logical element (the next step's heading, the updated region, or the trigger) "
            "before removing or hiding the focused element."
        )
    if kind == "invisible_focus_stop":
        return (
            "Focus lands on elements that are not visible. Remove hidden or off-screen content from the focus order "
            "(hidden attribute, display:none, or inert) while it is not shown."
        )
    if kind == "positive_tabindex":
        return "Remove positive tabindex values; order the DOM so that the default focus order matches the visual order."
    return "Review this interaction against the WAI-ARIA Authoring Practices keyboard patterns."
