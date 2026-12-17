"""Shared target matching.

Both agents and the evaluator use this exact function to decide whether an element is the
one a step refers to, so differences between modes come from interaction modality and not
from different matching logic. Matching uses only perceivable text (accessible name, visible
label, text, placeholder, title, group legend) — never ids, classes or ground truth.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from accesspath.models import ElementDescriptor

MATCH = 0.6
EXACT = 0.95

_STRIP = re.compile(r"[^a-z0-9@.' ]+")
_REQUIRED = re.compile(r"\b(required|optional)\b")


def norm(text: str | None) -> str:
    if not text:
        return ""
    t = text.lower().replace("’", "'").replace("‘", "'")
    t = _STRIP.sub(" ", t)
    t = _REQUIRED.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip(" .'")
    return t


# Controls labelled only with a symbol ("+", "−", "×", "▲", "›") are named by what a person reads them as. Applied to
# both sides of a comparison, and only when a label has no letters or digits at all.
SYMBOL_WORDS = {
    "+": "plus", "＋": "plus", "−": "minus", "-": "minus", "–": "minus", "—": "minus", "×": "close", "✕": "close",
    "✖": "close", "▲": "up", "△": "up", "↑": "up", "⏶": "up", "▼": "down", "▽": "down", "↓": "down", "⏷": "down",
    "‹": "previous", "«": "previous", "<": "previous", "←": "previous", "◀": "previous", "›": "next", "»": "next",
    ">": "next", "→": "next", "▶": "next", "☰": "menu", "≡": "menu", "✓": "check", "✔": "check", "★": "star",
    "☆": "star", "♥": "heart", "❤": "heart", "⋮": "more", "⋯": "more", "…": "more", "⚙": "settings", "?": "help",
}


def label_norm(text: str | None) -> str:
    """norm(), except that a symbol-only label becomes words ("+" -> "plus", "▲" -> "up")."""
    t = norm(text)
    if t or not text:
        return t
    words: list[str] = []
    for ch in text:
        w = SYMBOL_WORDS.get(ch)
        if w and (not words or words[-1] != w):
            words.append(w)
    return " ".join(words)


def _contains_words(hay: str, needle: str) -> bool:
    return re.search(r"(^| )" + re.escape(needle) + r"($| )", hay) is not None


def similarity(target: str, field: str) -> float:
    t, f = label_norm(target), label_norm(field)
    if not t or not f:
        return 0.0
    if t == f:
        return 1.0
    if _contains_words(f, t):
        return 0.6 + 0.35 * (len(t) / len(f))
    if len(f) >= 3 and _contains_words(t, f):
        return 0.4 + 0.3 * (len(f) / len(t))
    tt, ft = set(t.split()), set(f.split())
    if not tt or not ft:
        return 0.0
    jac = len(tt & ft) / len(tt | ft)
    return 0.55 * jac


FIELD_WEIGHTS = (
    ("name", 1.0),
    ("text", 0.97),
    ("placeholder", 0.9),
    ("title", 0.9),
    ("visual_label", 1.0),  # only set when there is no accessible name or text; ties go to the interactive element
    ("label_text", 0.85),
    ("group_label", 0.75),
)


_NUMBER = re.compile(r"[$£€]?\d[\d,.]*%?")
LIVE_VALUE_ROLES = {"slider", "spinbutton", "progressbar", "meter", "scrollbar"}


def _unvalued(text: str) -> str:
    return " ".join(_NUMBER.sub(" # ", text).split())


_ROLE_NAME = re.compile(r'^\s*([a-z][a-z-]{1,20})\s+["\u201c\'](.+?)["\u201d\']\s*$', re.I)


def score(target: str, desc: ElementDescriptor) -> float:
    """How well `target` names this control. A target written as the observation renders controls, role then quoted
    name ('video "Settings screen"', 'button "Play"'), is matched on the name; a role word that is not the control's
    own counts a little less (Phase 8c: a plan step 'video "Settings screen"' found nothing)."""
    m = _ROLE_NAME.match(target or "")
    if m:
        kind = m.group(1).lower()
        inner = _score(m.group(2), desc) * (1.0 if kind in {desc.role or "", desc.tag or ""} else 0.9)
        return max(inner, _score(target, desc))
    return _score(target, desc)


def _score(target: str, desc: ElementDescriptor) -> float:
    best = 0.0
    live = desc.role in LIVE_VALUE_ROLES or (desc.tag == "input" and desc.type in {"range", "number"})
    for field, weight in FIELD_WEIGHTS:
        val = getattr(desc, field, "") or ""
        if not val:
            continue
        s = similarity(target, val) * weight
        if live and s < EXACT and _NUMBER.search(val):
            # A range control's name can carry its current value ("Loan amount $13,000"), which changes as it is
            # used: the name is compared with the numbers masked (slightly below an exact match).
            s = max(s, similarity(_unvalued(target), _unvalued(val)) * weight * 0.97)
        if s > best:
            best = s
    return round(best, 4)


def group_score(target: str, desc: ElementDescriptor) -> float:
    """How well `target` names the SET this control belongs to (fieldset legend / ARIA group / caption)."""
    best = similarity(target, desc.group_label) if desc.group_label else 0.0
    for part in (desc.group_context or "").split(" | "):
        if part:
            best = max(best, similarity(target, part))
    return round(best, 4)


def option_score(value: str, desc: ElementDescriptor) -> float:
    """How well an option's visible text matches a requested value (name, text or visual label)."""
    return max(similarity(value, desc.name or ""), similarity(value, desc.text or ""), similarity(value, desc.visual_label or ""))


def context_score(context: str | None, desc: ElementDescriptor) -> float:
    """How well `context` names the perceivable surroundings of a control (its set, legend or caption)."""
    if not context:
        return 0.0
    best = similarity(context, desc.group_label) if desc.group_label else 0.0
    for part in (desc.group_context or "").split(" | "):
        if part:
            best = max(best, similarity(context, part))
    if desc.label_text:
        best = max(best, 0.9 * similarity(context, desc.label_text))
    return round(best, 4)


def rank(target: str, items: list[ElementDescriptor], context: str | None = None) -> list[tuple[float, ElementDescriptor]]:
    """Rank controls by how well their perceivable name matches `target`.

    `context` (optional) disambiguates controls with the same name by the text around them, as a sighted person
    would ("the Select button in the Wheels tile"). It only orders candidates whose names match equally well."""
    scored = [(score(target, d), d) for d in items]
    scored = [(s, d) for s, d in scored if s >= MATCH]

    def area(d: ElementDescriptor) -> float:
        return (d.rect.w * d.rect.h) if d.rect else 1e9

    def ctx(d: ElementDescriptor) -> float:
        c = context_score(context, d)
        return round(c, 1) if c >= MATCH else 0.0

    scored.sort(key=lambda sd: (-round(sd[0], 2), -ctx(sd[1]), not sd[1].interactive, sd[1].tag == "label", area(sd[1])))
    return scored


def value_matches(expected: str, actual: str | None) -> bool:
    """Compare a requested value with an observed one (dates normalised, case/space-insensitive)."""
    if actual is None:
        return False
    e_date, a_date = parse_date(expected), parse_date(actual)
    if e_date and a_date:
        return e_date == a_date
    e, a = norm(expected), norm(actual)
    if not e:
        return not a
    return e == a


def typed_value_matches(expected: str, actual: str | None) -> bool:
    """A typed value as an input shows it. Input masks reformat what is typed (555-014-2678 for 5550142678, a card
    number in groups of four), so the field holds the same letters and digits in the same order with separators
    added. Anything dropped, added or reordered is still a mismatch."""
    if value_matches(expected, actual):
        return True
    if actual is None:
        return False
    e = re.sub(r"[^0-9a-z]", "", expected.lower())
    a = re.sub(r"[^0-9a-z]", "", actual.lower())
    return len(e) >= 3 and e == a


def value_contains(expected: str, actual: str | None) -> bool:
    if actual is None:
        return False
    if value_matches(expected, actual):
        return True
    e, a = norm(expected), norm(actual)
    return bool(e) and _contains_words(a, e)


_DATE_FORMATS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%d %B %Y",
    "%d %b %Y",
    "%A, %B %d, %Y",
    "%Y/%m/%d",
)


def parse_date(text: str | None) -> date | None:
    if not text:
        return None
    t = re.sub(r"\s+", " ", text.strip())
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    return None


# Short numeric date order per browser locale (the contexts run as en-US): what a person types into a free-text date
# field that shows no format hint.
LOCALE_DATE = {"en-US": "%m/%d/%Y", "en-GB": "%d/%m/%Y", "de-DE": "%d.%m.%Y", "fr-FR": "%d/%m/%Y"}
BROWSER_LOCALE = "en-US"


def format_date_like(target: date, hint: str, locale: str = BROWSER_LOCALE) -> str:
    """Format a date using a placeholder/hint the page shows (e.g. 'MM/DD/YYYY'), else the locale's short format."""
    h = (hint or "").upper()
    if "MM/DD/YYYY" in h or "MM / DD / YYYY" in h:
        return target.strftime("%m/%d/%Y")
    if "DD/MM/YYYY" in h:
        return target.strftime("%d/%m/%Y")
    if "YYYY-MM-DD" in h:
        return target.isoformat()
    return target.strftime(LOCALE_DATE[locale]) if locale in LOCALE_DATE else target.isoformat()
