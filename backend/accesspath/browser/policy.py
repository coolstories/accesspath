"""Interaction policies, enforced by the ActionExecutor before any browser input is sent.

A policy sees a schema-validated Action and either allows it or raises PolicyViolation.
Nothing an agent (or a model, or a web page) says can change a policy at runtime.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from accesspath.models import MouseClick, MouseDrag, MouseMove, PressKey, Scroll, TypeText, Wait


class PolicyViolation(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


# Keys a keyboard-only user legitimately uses to operate web content (APG keyboard conventions).
KEYBOARD_NAV_KEYS = frozenset(
    {
        "Tab",
        "Shift+Tab",
        "Enter",
        "Space",
        " ",
        "Escape",
        "ArrowUp",
        "ArrowDown",
        "ArrowLeft",
        "ArrowRight",
        "Home",
        "End",
        "PageUp",
        "PageDown",
        "Shift+PageUp",
        "Shift+PageDown",
        "Backspace",
        "Delete",
        "Alt+ArrowDown",
        "Alt+ArrowUp",
        "ControlOrMeta+a",
        "Shift+ArrowUp",
        "Shift+ArrowDown",
        "Shift+ArrowLeft",
        "Shift+ArrowRight",
        "Shift+F10",    # open the context menu of the focused element (as the ContextMenu key does)
        "ContextMenu",
    }
)

# Chords that act on the browser rather than the page (reload, devtools, navigation, new window)
# are rejected for every mode: they would let an agent escape the task boundary.
_BROWSER_CHORD = re.compile(
    r"^(?:(?:Control|Meta|ControlOrMeta|Alt)\+)+(?:r|R|t|T|n|N|w|W|l|L|j|J|u|U|ArrowLeft|ArrowRight|F5|BracketLeft|BracketRight)$"
    r"|^F(?:5|11|12)$|^(?:Control|Meta|ControlOrMeta)\+Shift\+(?:i|I|j|J|c|C|r|R|t|T|n|N)$"
)


def _printable(text: str) -> bool:
    for ch in text:
        cat = unicodedata.category(ch)
        if cat.startswith("C"):  # control, format, surrogate, private-use, unassigned
            return False
    return True


@dataclass(frozen=True)
class InteractionPolicy:
    name: str
    allow_mouse: bool
    allowed_keys: frozenset[str] | None  # None => any key except browser chords
    allow_typing: bool = True
    allow_scroll: bool = True
    description: str = ""
    forbidden: tuple[str, ...] = field(default_factory=tuple)

    def check(self, action: object) -> None:
        if isinstance(action, (MouseClick, MouseMove, MouseDrag)):
            if not self.allow_mouse:
                raise PolicyViolation(f"{self.name}: mouse input ({action.kind}) is not permitted")
            return
        if isinstance(action, Scroll):
            if not self.allow_scroll:
                raise PolicyViolation(f"{self.name}: wheel scrolling is not permitted")
            return
        if isinstance(action, PressKey):
            key = action.key
            if _BROWSER_CHORD.match(key):
                raise PolicyViolation(f"{self.name}: browser-level chord '{key}' is not permitted")
            if self.allowed_keys is not None and key not in self.allowed_keys:
                if not (len(key) == 1 and key.isprintable()):
                    raise PolicyViolation(f"{self.name}: key '{key}' is not in the permitted key set")
            return
        if isinstance(action, TypeText):
            if not self.allow_typing:
                raise PolicyViolation(f"{self.name}: typing is not permitted")
            if not _printable(action.text):
                raise PolicyViolation(f"{self.name}: typed text contains control characters")
            return
        if isinstance(action, Wait):
            return
        raise PolicyViolation(f"{self.name}: unsupported action type {type(action).__name__}")


STANDARD_POLICY = InteractionPolicy(
    name="standard",
    allow_mouse=True,
    allowed_keys=None,
    description="Ordinary mouse and keyboard input. Browser-level chords are blocked.",
)

KEYBOARD_ONLY_POLICY = InteractionPolicy(
    name="keyboard-only",
    allow_mouse=False,
    allowed_keys=KEYBOARD_NAV_KEYS,
    allow_scroll=False,
    description=(
        "Only Tab/Shift+Tab, Enter, Space, Escape, arrow keys, Home/End, PageUp/PageDown, editing keys and "
        "printable typing into the focused element. No mouse, wheel, script, programmatic focus or DOM access."
    ),
    forbidden=(
        "mouse clicks and drags",
        "wheel scrolling",
        "JavaScript activation",
        "programmatic focus",
        "DOM modification",
        "locator.fill()/locator.click()",
        "direct API requests",
        "browser chords (reload, devtools, address bar)",
    ),
)
