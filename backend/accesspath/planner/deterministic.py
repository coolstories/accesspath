"""Deterministic planner: parses a small, documented instruction language into TaskSteps.

One instruction per line (or separated by ';' or ' then '). Quoted strings are required for
targets and values. Examples:

    fill "Full name" with "Jordan Lee"
    type "jordan@example.test" into "Email address"
    select "Grade 3" from "Grade"
    choose "10:30 AM" in "Appointment time"
    check "I accept the terms"
    set "Start date" to "2026-09-14"        (dates become set_date; max/min/numbers become set_range)
    slide "Verify" to "max"
    click "Create account"                  (also: press, activate, submit, open)
"""

from __future__ import annotations

import re

from accesspath.models import TaskStep
from accesspath.targeting import parse_date

Q = r"[\"“”']([^\"“”']+)[\"“”']"
PATTERNS: list[tuple[re.Pattern[str], str, tuple[str, str | None]]] = [
    (re.compile(rf"^(?:fill(?: in)?|enter)\s+{Q}\s+(?:with|as)\s+{Q}$", re.I), "fill", ("1", "2")),
    (re.compile(rf"^(?:type|enter|write)\s+{Q}\s+(?:into|in)\s+{Q}$", re.I), "fill", ("2", "1")),
    (re.compile(rf"^select\s+{Q}\s+(?:from|in|for)\s+{Q}$", re.I), "select", ("2", "1")),
    (re.compile(rf"^(?:choose|pick)\s+{Q}\s+(?:from|in|for)\s+{Q}$", re.I), "choose", ("2", "1")),
    (re.compile(rf"^(?:check|tick|agree to)\s+{Q}$", re.I), "check", ("1", None)),
    (re.compile(rf"^uncheck\s+{Q}$", re.I), "uncheck", ("1", None)),
    (re.compile(rf"^(?:set|slide|drag)\s+{Q}\s+to\s+{Q}$", re.I), "set", ("1", "2")),
    (re.compile(rf"^(?:click|press|activate|submit|open|tap)\s+(?:on\s+)?{Q}$", re.I), "activate", ("1", None)),
]


class PlanError(ValueError):
    pass


def split_instructions(text: str) -> list[str]:
    parts = re.split(r"\n|;|\bthen\b", text)
    return [p.strip(" .,\t") for p in parts if p.strip(" .,\t")]


def parse_plan(text: str) -> list[TaskStep]:
    steps: list[TaskStep] = []
    errors: list[str] = []
    for line in split_instructions(text):
        line = re.sub(r"^\d+[.)]\s*", "", line)
        for pattern, kind, (ti, vi) in PATTERNS:
            m = pattern.match(line)
            if not m:
                continue
            target = m.group(int(ti))
            value = m.group(int(vi)) if vi else None
            if kind == "uncheck":
                steps.append(TaskStep(action="check", target=target, value="false"))
            elif kind == "set":
                v = (value or "").strip()
                if parse_date(v):
                    steps.append(TaskStep(action="set_date", target=target, value=parse_date(v).isoformat()))  # type: ignore[union-attr]
                elif v.lower() in {"max", "min"} or re.fullmatch(r"-?\d+(\.\d+)?", v):
                    steps.append(TaskStep(action="set_range", target=target, value=v.lower()))
                else:
                    steps.append(TaskStep(action="fill", target=target, value=v))
            else:
                steps.append(TaskStep(action=kind, target=target, value=value))  # type: ignore[arg-type]
            break
        else:
            errors.append(line)
    if errors:
        raise PlanError("Could not parse: " + " | ".join(f'"{e[:80]}"' for e in errors[:5]))
    if not steps:
        raise PlanError("No instructions found")
    return steps
