"""Remediation verification: compare an original run with a reproduction run and a repaired run.

A repair is reported as verified only when (a) the original barrier reproduced on a fresh run of
the unrepaired target, (b) the repaired target's run reaches a verified "no_barrier" verdict
with the original barrier absent, (c) no milestone that passed before fails after the repair, and
(d) on the repaired target the keyboard user submitted the same result as the mouse user.
"""

from __future__ import annotations

import re
from typing import Any

from accesspath.models import DifferentialReport


_META = {"run", "scenario", "variant"}
# Per-session values differ between any two sessions and say nothing about the user's choice.
# A field named "session" is usually the user's CHOICE (a class, a showing, a trail session); only a session identifier
# is per-session noise.
_SESSION_KEY = re.compile(r"csrf|xsrf|token|nonce|session[_-]?(id|key)|sessid|^sid$|timestamp|^_?ts$|request_?id|captcha", re.I)
_OPAQUE = re.compile(r"^[A-Za-z0-9+/=_\-]{24,}$")
# A clock reading the page stamps into a hidden field when it loads (live: a form's "time started", in Unix seconds or
# milliseconds): it differs between any two page loads. Only a time-named field holding a raw clock value is dropped;
# a date or time the person chose ("2026-12-14", "09:30") is kept.
_CLOCK_KEY = re.compile(r"time|stamp|started|loaded|(^|[_\-])ts$", re.I)
_CLOCK_VALUE = re.compile(r"^\d{10}(\d{3})?(\.\d+)?$")


def _outcome(trace: Any) -> dict[str, str] | None:
    """Leaf values of the last observed submission (bench: its 'fields' object); None when nothing was submitted."""
    subs = getattr(trace, "submissions", None) or []
    if not subs:
        return None
    body = subs[-1].get("body") or {}
    if isinstance(body.get("fields"), dict):
        body = body["fields"]
    if not isinstance(body, dict):
        return {}
    return {str(k): " ".join(str(v).split()).casefold() for k, v in body.items()
            if k not in _META and not isinstance(v, (dict, list)) and not _SESSION_KEY.search(str(k))
            and not _OPAQUE.match(str(v)) and not (_CLOCK_KEY.search(str(k)) and _CLOCK_VALUE.match(str(v).strip()))}


def outcome_preserved(repaired: DifferentialReport) -> bool | None:
    """Did the keyboard user end up with the SAME result as the mouse user on the repaired page? A repair that lets the
    task complete only with a different choice (a fixed point on a canvas, a default option) removed the user's choice
    and is not a fix. None when the task submits nothing (navigation, URL-only completion)."""
    std, kb = _outcome(repaired.standard), _outcome(repaired.keyboard)
    if std is None and kb is None:
        return None
    return std == kb


def _barrier_keys(report: DifferentialReport) -> set[tuple[str, int | None]]:
    return {(f.kind, f.step_index) for f in report.findings if f.blocking}


def compare(original: DifferentialReport, reproduction: DifferentialReport | None,
            repaired: DifferentialReport) -> dict[str, Any]:
    orig_barriers = _barrier_keys(original)
    repro_barriers = _barrier_keys(reproduction) if reproduction else set()
    rep_barriers = _barrier_keys(repaired)

    reproduced: bool | None
    if not orig_barriers:
        reproduced = None
    elif reproduction is None:
        reproduced = None
    else:
        reproduced = bool(orig_barriers & repro_barriers)

    resolved = bool(orig_barriers) and not (orig_barriers & rep_barriers) and repaired.verdict == "no_barrier"

    regressions: list[dict[str, Any]] = []
    for mode in ("standard", "keyboard"):
        before = {s.index: s.status for s in getattr(original, mode).steps}
        after = {s.index: s for s in getattr(repaired, mode).steps}
        for idx, status in before.items():
            if status == "ok" and idx in after and after[idx].status != "ok":
                regressions.append({
                    "mode": mode,
                    "milestone": after[idx].step.label(),
                    "before": "ok",
                    "after": after[idx].failure_kind or after[idx].status,
                    "message": after[idx].message,
                })
    if original.standard.status.value == "completed" and repaired.standard.status.value != "completed":
        regressions.append({"mode": "standard", "milestone": "task completion", "before": "completed",
                            "after": repaired.standard.status.value, "message": repaired.standard.status_reason})
    new_barriers = [
        {"kind": f.kind, "milestone": f.milestone, "title": f.title}
        for f in repaired.findings if f.blocking and (f.kind, f.step_index) not in orig_barriers
    ]
    orig_nb = {f.kind for f in original.findings if not f.blocking}
    new_issues = [{"kind": f.kind, "title": f.title} for f in repaired.findings if not f.blocking and f.kind not in orig_nb]
    resolved_issues = sorted(orig_nb - {f.kind for f in repaired.findings if not f.blocking})

    preserved = outcome_preserved(repaired)
    verified_fix = bool(resolved and not regressions and not new_barriers and reproduced is not False and preserved is not False)
    if not orig_barriers:
        summary = "The original run had no confirmed barrier; there is nothing to verify."
    elif verified_fix:
        summary = "Repair verified: the barrier reproduced on the original target and is absent on the repaired target, with no regressions."
    elif reproduced is False:
        summary = "The original barrier did not reproduce on a fresh run; the original result may be unstable."
    elif not resolved:
        summary = f"Repair NOT verified: repaired run verdict is '{repaired.verdict}'."
    elif preserved is False:
        summary = ("Repair NOT verified: the keyboard user completed the task but ended with a different result than the "
                   "mouse user, so the repair does not let them make the same choice.")
    else:
        summary = "Barrier resolved, but other tested behaviour regressed."
    return {
        "original": {"run_id": original.run_id, "verdict": original.verdict, "variant": original.variant,
                     "standard": original.standard.status.value, "keyboard": original.keyboard.status.value,
                     "barriers": [{"kind": k, "step_index": i} for k, i in sorted(orig_barriers, key=str)]},
        "reproduction": None if reproduction is None else {
            "run_id": reproduction.run_id, "verdict": reproduction.verdict, "variant": reproduction.variant,
            "standard": reproduction.standard.status.value, "keyboard": reproduction.keyboard.status.value},
        "repaired": {"run_id": repaired.run_id, "verdict": repaired.verdict, "variant": repaired.variant,
                     "standard": repaired.standard.status.value, "keyboard": repaired.keyboard.status.value},
        "barrier_reproduced": reproduced,
        "barrier_resolved": resolved,
        "regressions": regressions,
        "new_barriers": new_barriers,
        "new_non_blocking_issues": new_issues,
        "resolved_non_blocking_issues": resolved_issues,
        "outcome_preserved": preserved,
        "verified_fix": verified_fix,
        "summary": summary,
    }
