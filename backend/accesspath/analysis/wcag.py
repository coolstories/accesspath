"""WCAG 2.2 success criteria referenced by AccessPath findings.

Only criteria whose relevance follows directly from an observed behaviour are listed; names,
levels and URLs are copied from the W3C "Understanding WCAG 2.2" documents.
"""

from accesspath.models import WcagRef

WCAG = {
    "2.1.1": WcagRef(sc="2.1.1", name="Keyboard", level="A", url="https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html"),
    "2.1.2": WcagRef(
        sc="2.1.2", name="No Keyboard Trap", level="A", url="https://www.w3.org/WAI/WCAG22/Understanding/no-keyboard-trap.html"
    ),
    "2.4.3": WcagRef(sc="2.4.3", name="Focus Order", level="A", url="https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html"),
    "2.4.7": WcagRef(sc="2.4.7", name="Focus Visible", level="AA", url="https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html"),
    "4.1.2": WcagRef(
        sc="4.1.2", name="Name, Role, Value", level="A", url="https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html"
    ),
}


def refs(*codes: str) -> list[WcagRef]:
    return [WCAG[c] for c in codes if c in WCAG]
