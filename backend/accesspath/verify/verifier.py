"""Independent outcome verification.

The verifier never asks an agent whether it succeeded. It checks deterministic conditions:
* server_state: the benchmark application's own record of submissions for this run token
  (fetched over HTTP by the evaluator; agent browsers are blocked from this endpoint),
* text_present: text in the final page,
* text_absent: text that must not be in the final page (a filtered-out line),
* text_more: text that occurs more times on the final page than at the start (something added),
* url_pattern: the final URL,
* submission: a same-origin state-changing request answered with 2xx, observed by the
  session's network listener (used for autonomously discovered workflows, whose server-side
  schema is unknown).
A task without conditions is reported as unverified, never as a success.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

import httpx

from accesspath.models import CompletionCondition, TaskStep, Verification
from accesspath.targeting import norm, parse_date, value_contains


async def fetch_server_state(state_url: str, timeout_s: float = 3.0) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        resp = await client.get(state_url)
        resp.raise_for_status()
        return resp.json().get("submissions", [])


def _field_equal(expected: str, actual: Any) -> bool:
    if actual is None:
        return False
    a = str(actual)
    ed, ad = parse_date(expected), parse_date(a)
    if ed and ad:
        return ed == ad
    return norm(expected) == norm(a)


def event_condition(events: list[str]) -> str | None:
    """The completion for the first window or dialog in GuardLog events: "window:<path>" ("window" when the window's
    address is unknown) or "dialog"."""
    for ev in events:
        kind, _, rest = ev.partition(":")
        if kind == "dialog":
            return "dialog"
        if kind == "window":
            from urllib.parse import urlsplit

            path = urlsplit(rest.strip()).path if rest.strip().startswith(("http:", "https:")) else ""
            return f"window:{path}" if path else "window"
    return None


def event_seen(want: str, events: list[str]) -> bool:
    """`want` is "dialog", "window" or "window:<path>"; events are "dialog: <message>" / "window: <url>" (GuardLog)."""
    from urllib.parse import urlsplit

    kind, _, path = want.partition(":")
    for ev in events:
        k, _, rest = ev.partition(":")
        if k.strip() != kind.strip():
            continue
        if not path or (urlsplit(rest.strip()).path or "/") == path.strip():
            return True
    return False


async def verify(
    condition: CompletionCondition | None,
    *,
    page_text: str,
    final_url: str,
    state_url: str | None,
    poll_s: float = 3.0,
    submissions: list[dict[str, Any]] | None = None,
    start_text: str | None = None,
    events: list[str] | None = None,
) -> Verification:
    if condition is None or condition.is_empty():
        return Verification(verified=None, message="No independent completion condition; outcome unverified")
    checks: list[dict[str, Any]] = []
    ok = True
    if condition.server_state:
        submissions: list[dict[str, Any]] = []
        error = None
        if state_url is None:
            error = "no state endpoint for this target"
        else:
            deadline = asyncio.get_running_loop().time() + poll_s
            while True:
                try:
                    submissions = await fetch_server_state(state_url)
                except Exception as exc:  # network/application failure
                    error = f"state endpoint error: {exc.__class__.__name__}"
                    submissions = []
                if submissions or asyncio.get_running_loop().time() > deadline:
                    break
                await asyncio.sleep(0.25)
        matched = None
        mismatches: dict[str, Any] = {}
        for sub in submissions:
            fields = sub.get("fields", {})
            diff = {k: fields.get(k) for k, v in condition.server_state.items() if not _field_equal(v, fields.get(k))}
            if not diff:
                matched = sub
                break
            mismatches = diff
        passed = matched is not None
        ok &= passed
        checks.append(
            {
                "kind": "server_state",
                "passed": passed,
                "expected": condition.server_state,
                "submissions": len(submissions),
                "mismatched_fields": mismatches if not passed else {},
                "error": error,
            }
        )
    if condition.submission:
        from accesspath.browser.session import outcome_bearing

        subs = list(submissions or [])
        # Item 6: only a submission that is the person's own outcome, caused by the plan's last step, counts (live
        # sites: carries what they typed, or the page's form submission). Requests by themselves never do.
        counted = [x for x in subs if outcome_bearing(x) and (not x.get("intercepted") or x.get("after_final_step"))]
        passed = bool(counted)
        ok &= passed
        checks.append({"kind": "submission", "passed": passed, "submissions": len(subs),
                       "not_outcomes": len(subs) - len(counted), "last": counted[-1] if counted else (subs[-1] if subs else None)})
    if condition.event:
        passed = event_seen(condition.event, events or [])
        ok &= passed
        checks.append({"kind": "event", "passed": passed, "expected": condition.event, "events": (events or [])[-5:]})
    if condition.text_present:
        passed = norm(condition.text_present) in norm(page_text)
        ok &= passed
        checks.append({"kind": "text_present", "passed": passed, "expected": condition.text_present})
    if condition.text_more:
        want = norm(condition.text_more)
        before = norm(start_text or "").count(want) if start_text is not None else None
        after = norm(page_text).count(want)
        passed = before is not None and after > before
        ok &= passed
        checks.append({"kind": "text_more", "passed": passed, "expected": condition.text_more, "before": before,
                       "after": after, "error": None if start_text is not None else "no record of the start page"})
    if condition.text_absent:
        passed = norm(condition.text_absent) not in norm(page_text)
        ok &= passed
        checks.append({"kind": "text_absent", "passed": passed, "expected": condition.text_absent})
    if condition.url_pattern:
        passed = re.search(condition.url_pattern, final_url) is not None
        ok &= passed
        checks.append({"kind": "url_pattern", "passed": passed, "expected": condition.url_pattern, "actual": final_url})
    failed = [c["kind"] for c in checks if not c["passed"]]
    return Verification(
        verified=ok,
        checks=checks,
        message="All completion conditions satisfied" if ok else f"Failed checks: {', '.join(failed)}",
    )


def milestone_satisfied(step: TaskStep, element_state: dict[str, Any] | None) -> bool | None:
    """Evaluator-side check of a value milestone using the element the step resolved to.

    Returns None for steps without an inspectable value (activate), so they are not
    reported as verified or failed by this check.
    """
    if element_state is None or not element_state.get("exists"):
        return None
    if step.action in {"fill", "select"}:
        return value_contains(step.value or "", element_state.get("value"))
    if step.action == "set_date":
        want = parse_date(step.value)
        return want is not None and parse_date(element_state.get("value")) == want
    if step.action == "check":
        desired = (step.value or "true").lower() not in {"false", "off", "unchecked", "no"}
        checked = element_state.get("checked")
        return None if checked is None else checked == desired
    if step.action == "set_range":
        now = element_state.get("valuenow")
        if now is None:
            return None
        want = (step.value or "max").lower()
        if want == "max":
            return str(now) == str(element_state.get("valuemax"))
        if want == "min":
            return str(now) == str(element_state.get("valuemin"))
        try:
            return abs(float(now) - float(want)) < 1e-9
        except ValueError:
            return None
    return None
