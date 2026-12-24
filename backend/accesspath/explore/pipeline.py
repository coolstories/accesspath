"""The autonomous exploration pipeline (AI-first; AI is required).

crawl (deterministic) -> discover workflows (AI) -> differential test per workflow (deterministic
agents, policies, verifier, analyzer) -> investigate inconclusive results (AI proposes a plan fix,
re-executed) -> repeat confirmed barriers (deterministic) -> accessible alternatives (AI matches
goals, outcome compared deterministically) -> consequences (deterministic) -> repairs (AI selects a
vetted transform; sandbox retest + regression sweep) -> regression tests (generated from evidence).

Every verdict comes from the deterministic analyzer. AI output only decides what to try next.
"""

from __future__ import annotations

import asyncio
import os
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Awaitable, Callable
from urllib.parse import urlsplit

from accesspath import live, profiling
from accesspath.browser.executor import CancelToken
from accesspath.browser.pacing import MAX_CONTEXTS_PER_HOST, context_slots
from accesspath.browser.session import authorized_origins
from accesspath.config import get_settings
from accesspath.explore import alternatives as alt_mod
from accesspath.explore.crawler import CrawlLimits, Crawler
from accesspath.explore.discover import DiscoveredWorkflow, discover_workflows
from accesspath.explore.graph import GraphWorkflow
from accesspath.explore.impact import compute_impact
from accesspath.explore.investigate import investigate, needs_investigation
from accesspath.targeting import norm
from accesspath.llm.client import CostLedger, LLMCall, LLMClient
from accesspath.models import DifferentialReport, ElementDescriptor
from accesspath.orchestrator import new_run_id, run_differential

Emit = Callable[[str, dict[str, Any]], Awaitable[None]]
SaveRun = Callable[[DifferentialReport, str, dict[str, Any]], Awaitable[None]]


def _variant_goal(goal: str, key: str, value: str) -> str:
    """The outcome-variant instruction (kept whole; the task's own goal is shortened to fit 300 characters)."""
    tail = (f" This time '{key[:30]}' must differ from '{value[:40]}': pick one NOT shown when the page opens if the page "
            f"can show more (next week/month/page, other slides, more options); else a different KIND; keep the rest.")
    return (goal[: max(0, 300 - len(tail))].rstrip() + tail)[:300]


# The declared AI cost ceiling is a hard limit. Calls already in flight when the cap is reached still finish (they
# are paid for), so the ledger refuses new calls one call's headroom per parallel worker below the ceiling. The largest
# single call measured on live1 was $0.036 (a stronger-model operator turn with a screenshot).
CALL_HEADROOM_USD = 0.04
# Share of the hard cap kept for the AI keyboard check that a barrier needs (exploration and rehearsals stop before it).
KEYBOARD_RESERVE = 0.2


def check_cut_short(kb_ai: dict[str, Any]) -> bool:
    """The AI keyboard check ended because its AI calls failed (budget cap, provider error), not on its own verdict."""
    reason = str(kb_ai.get("reason") or "")
    return reason.startswith(("AI call failed", "error:")) or "spending cap" in reason


_KIND_TOKEN = re.compile(r"\b(?:\d+|[A-Za-z])\b")


def _shape(label: str) -> str:
    """A label with what varies inside a set masked (numbers, single letters): 'Row C seat 1, standard' and
    'Row D seat 7, standard' share 'Row # seat #, standard'; 'A1' becomes '#'."""
    t = re.sub(r"\b([A-Za-z])(\d+)\b", "#", " ".join(label.split()))
    return _KIND_TOKEN.sub("#", t).strip().lower()


def _container(fp: str) -> str:
    parts = [p.strip() for p in fp.split(">")]
    return " > ".join(parts[:-2]) if len(parts) > 2 else parts[0] if parts else ""


def choice_kinds(controls: list[Any], snap_controls: list[Any], targets: list[str], limit: int = 2) -> list[list[str]]:
    """Other KINDS of option in the set a passing task chose from: members of the same container as the chosen
    controls, grouped by role and label shape, without the chosen kind. Only kinds with evidence that they respond
    to the pointer (or are interactive roles) count; kinds the crawl found unreachable by Tab come first, since a
    choice set whose members are not all equally operable is where a barrier can hide. Returns example labels per kind."""
    norm_t = {" ".join(t.lower().split()) for t in targets if t}
    chosen = [c for c in controls if " ".join((c.label or "").lower().split()) in norm_t]
    if not chosen:
        return []
    boxes = {_container(c.fp) for c in chosen if _container(c.fp)}
    used = {(c.role, _shape(c.label)) for c in chosen}
    ev = {c.fp: c for c in snap_controls}
    kinds: dict[tuple[str, str], list[Any]] = {}
    for c in controls:
        if not c.label or not any(c.fp.startswith(b + " >") for b in boxes) or (c.role, _shape(c.label)) in used:
            continue
        sc = ev.get(c.fp)
        acts = c.role in {"button", "radio", "checkbox", "option", "gridcell", "link", "menuitem", "switch", "tab"} or (
            sc is not None and (sc.pointer_only or sc.candidate_kind or (sc.evidence or {}).get("activate")))
        if acts:
            kinds.setdefault((c.role, _shape(c.label)), []).append(c)
    ranked = sorted(kinds.values(), key=lambda m: (all(x.keyboard_reachable for x in m), -len(m)))
    return [[x.label for x in m[:3]] for m in ranked[:limit]]


def choice_targets(steps: list[Any]) -> list[str]:
    """The options a plan chose. The last step after typed fields is the plan's submit, not a choice among options
    (Phase 8: a search's "Go!" got "Donate" as "another kind of option")."""
    typed = [i for i, st in enumerate(steps) if st.action in {"fill", "type"}]
    last = len(steps) - 1
    return [st.target for i, st in enumerate(steps) if st.action in {"activate", "choose", "select"}
            and not (i == last and st.action == "activate" and typed and typed[0] < i)]


# Roles whose activation picks one of several siblings: a sole activation of one of these is a choice.
CHOICE_ROLES = {"tab", "radio", "option", "menuitemradio", "menuitemcheckbox", "checkbox", "switch", "treeitem", "link",
                "menuitem", "gridcell"}


def snap_controls(crawler: Any, state: str) -> list[Any]:
    snap = crawler.snapshots.get(state)
    return list(snap.controls) if snap is not None else []


def sole_action(steps: list[Any], controls: list[Any]) -> bool:
    """A one-step task whose control is an action (a button), not one of several options (a tab, a link, a radio):
    activating it IS the task, so there is no other kind of option to try (Phase 8c: 'Reset' got 'Back to Demos' and a
    custom button got the page's other custom buttons as 'another kind'). A control not found is not an action."""
    if len(steps) != 1 or steps[0].action != "activate":
        return False
    key = norm(steps[0].target)
    hits = [c for c in controls if key and norm(c.label()) == key]
    return bool(hits) and all((c.role or c.tag) not in CHOICE_ROLES and c.tag != "a" for c in hits)


def _kind_goal(goal: str, examples: list[str], used: list[str]) -> str:
    tail = (" This time choose a DIFFERENT KIND of option from the one used before ("
            + ", ".join(f"'{u[:30]}'" for u in used[:2]) + "): one like " + ", ".join(f"'{e[:30]}'" for e in examples[:3])
            + "; keep the rest of the task the same.")
    return (goal[: max(0, 300 - len(tail))].rstrip() + tail)[:300]


def other_page(a: str, b: str) -> bool:
    """Whether two task start URLs are different pages (path compared; query and fragment ignored)."""
    from urllib.parse import urlsplit

    return urlsplit(a).path.rstrip("/") != urlsplit(b).path.rstrip("/")


_RESOURCE_STOP = ("AI call failed (local LLM spending cap", "navigation failed", "rehearsal budget reached",
                  "budget: the exploration")


def stopped_by_resources(reh: Any) -> bool:
    """Whether a rehearsal (or its escalation) ended for lack of budget or a network failure, not on the operator's
    judgement of the page."""
    reasons = [str(getattr(reh, "reason", "") or (reh.get("reason") if isinstance(reh, dict) else "") or "")]
    first = getattr(reh, "escalated_from", None)
    if isinstance(first, dict):
        reasons.append(str(first.get("reason") or ""))
    return any(r.startswith(_RESOURCE_STOP) or "; escalation failed" in r for r in reasons) and not any(
        r.startswith("gave up") for r in reasons[:1])


_TARGET_STOP = {
    "a", "an", "the", "to", "of", "and", "or", "for", "on", "in", "at", "by", "with", "from", "into", "this", "that", "it",
    "its", "their", "your", "our", "my", "us", "is", "are", "be", "as", "via", "then", "so", "up", "out", "all", "any",
    "some", "each", "one", "more", "new", "about", "page", "homepage", "home", "site", "website", "web", "section",
    "area", "main", "user", "person", "visitor", "use", "using", "click", "press", "tap", "select", "choose", "pick",
    "open", "go", "get", "find", "view", "see", "show", "make", "do", "try", "start", "button", "link", "control"}
_MEDIA_TAGS = {"video", "audio", "iframe", "canvas"}


def _target_words(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9]+", (text or "").lower()):
        w = w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        if w not in _TARGET_STOP and len(w) > 1:
            out.add(w)
    return out


def crawl_target_match(wf: Any, crawler: Any) -> str | None:
    """What the crawl recorded on the task's page (the page state and the states revealed on it: menus, dialogs, panels)
    whose name matches the task's target: a control named like a step the task was proposed with, or sharing a content
    word with the task's name, goal or step targets (a <video>/<audio>/<iframe>/<canvas> element counts by its tag).
    Returns e.g. "button 'Play'"; "" when the crawl holds the page and nothing on it matches; None when the crawl holds
    no data for the page."""
    snaps = getattr(crawler, "snapshots", None) or {}
    on_page = [s for s in snaps.values() if getattr(s, "url", None) and not other_page(s.url, wf.start_url)]
    if not on_page:
        return None
    steps = list(getattr(wf, "steps", None) or [])
    exact = {norm(st.target) for st in steps if getattr(st, "target", None)}
    words = _target_words(" ".join([wf.name or "", wf.goal or ""] + [st.target or "" for st in steps]))
    for snap in on_page:
        for c in snap.controls:
            label = c.label()
            have = _target_words(label) | ({c.tag} if c.tag in _MEDIA_TAGS else set())
            if (label and norm(label) in exact) or (have & words):
                return f"{c.role or c.tag} '{label[:60] or c.tag}'"
    return ""


ESCALATION_MIN_ALLOT_USD = CALL_HEADROOM_USD  # one stronger-model call's headroom: less pays for nothing


# Time kept for repairs before an audit's time limit, per confirmed barrier (graph verdicts stop earlier).
REPAIR_RESERVE_S = 240.0

class EscalationTracker:
    """The audit's escalation budget and record: at most `max_count` escalations, together spending at most `cap_usd`
    (each escalation's own ledger is capped at its allotment: what is left divided over the escalations still allowed,
    so concurrent rehearsals cannot together pass the cap). Every decision is kept for the audit summary."""

    def __init__(self, max_count: int, cap_usd: float) -> None:
        self.max_count, self.cap_usd = max(0, int(max_count)), max(0.0, float(cap_usd))
        self.started = 0
        self.spent = 0.0
        self.in_flight = 0.0
        self.decisions: list[dict[str, Any]] = []

    def allot(self) -> tuple[float, str]:
        """(USD this escalation may spend, "") or (0, why the budget is spent)."""
        if self.started >= self.max_count:
            return 0.0, f"{self.started} of {self.max_count} escalations used"
        left = self.cap_usd - self.spent - self.in_flight
        if left < ESCALATION_MIN_ALLOT_USD - 1e-9:
            return 0.0, f"${self.spent + self.in_flight:.3f} of ${self.cap_usd:.3f} used or reserved"
        # What is left, shared by the escalations still allowed, but never less than one call's worth.
        return min(left, max(left / max(1, self.max_count - self.started), ESCALATION_MIN_ALLOT_USD)), ""

    def start(self, usd: float) -> None:
        self.started += 1
        self.in_flight += usd

    def finish(self, usd: float, cost: float) -> None:
        self.in_flight = max(0.0, self.in_flight - usd)
        self.spent += cost

    def summary(self) -> dict[str, Any]:
        esc = [d for d in self.decisions if d.get("escalated")]
        skipped: dict[str, int] = {}
        for d in self.decisions:
            if not d.get("escalated"):
                skipped[d["rule"]] = skipped.get(d["rule"], 0) + 1
        return {"considered": len(self.decisions), "escalated": len(esc),
                "resolved": sum(1 for d in esc if d.get("resolved")),
                "cost_usd": round(sum(float(d.get("cost_usd") or 0.0) for d in esc), 6),
                "seconds": round(sum(float(d.get("seconds") or 0.0) for d in esc), 2),
                "skipped_by_rule": skipped,
                "limits": {"max": self.max_count, "cap_usd": round(self.cap_usd, 4)},
                "decisions": [{k: d.get(k) for k in ("kind", "workflow_id", "escalated", "rule", "resolved", "cost_usd",
                                                     "seconds")} for d in self.decisions]}


def escalation_tracker(pipe: Any) -> EscalationTracker:
    """The pipeline's tracker, made on first use from its options (defaults when a caller's options lack them)."""
    tr = getattr(pipe, "_escalations", None)
    if tr is None:
        opt = pipe.opt
        tr = EscalationTracker(getattr(opt, "escalation_max", 2),
                               getattr(opt, "escalation_share", 0.3) * getattr(opt, "cost_ceiling_usd", 4.0))
        pipe._escalations = tr
    return tr


def escalation_client(strong: Any, usd: float) -> tuple[Any, CostLedger | None]:
    """The stronger model's client for one escalation, on its own ledger capped at `usd` whose parent is the client's
    own ledger (the task's share, or the exploration's), so the per-task and per-audit caps both hold and the
    escalation's spend is measured exactly. A client without a ledger (a test double) is used as given."""
    led = getattr(strong, "ledger", None)
    if not isinstance(strong, LLMClient) or led is None:
        return strong, None
    own = CostLedger(max_usd=usd, parent=led)
    return LLMClient(strong.provider, ledger=own, cache=strong.cache, on_call=strong.on_call), own


MAX_OWN_ROUTES = 3


def own_control_route(sketch: Any, adopted: Any) -> Any:
    """Discovery proposed the task around a control of the page ("Add Another Trip"), but the operator completed it
    another way (a "Multi-Planet" option that shows more rows). The page's own control is then tested too, by the
    discovery sketch, with the outcome the rehearsal established: one passing route does not show the control the
    page offers for the task is operable (Phase 8, Deque). None when the plan used that control, or there is no sketch
    or no checkable outcome."""
    if not sketch.steps or sketch.steps[-1].action != "activate":
        return None
    if not (adopted.completion_text or adopted.completion_more or adopted.completion_event):
        return None  # a submission sketch is tested as the task itself; only state/information outcomes are carried
    key = norm(sketch.steps[-1].target)
    if any(norm(st.target) == key for st in adopted.steps):
        return None
    return sketch.model_copy(update={
        "id": f"{adopted.id}-own"[:90], "name": f"{adopted.name} (with '{sketch.steps[-1].target[:40]}')"[:120],
        "completion_text": adopted.completion_text, "completion_gone": adopted.completion_gone,
        "completion_more": adopted.completion_more, "completion_in": adopted.completion_in,
        "completion_event": adopted.completion_event,
        "notes": sketch.notes + [f"the page's own control '{sketch.steps[-1].target[:60]}' for this task, which the "
                                 "rehearsed plan did not use; tested with the same outcome"]})


def share_left(pipe: Any) -> float:
    spent = float(pipe.client.ledger.summary().get("cost_usd") or 0.0)
    return pipe.hard_cap() * (1.0 - KEYBOARD_RESERVE) - spent


_FORWARDED = {"frame", "action", "step_started", "agent_started", "agent_finished", "run_started", "run_finished"}


@dataclass
class ExploreOptions:
    # Phase 5 ceilings (not targets): the crawl stops when the in-scope frontier is empty or a ceiling is hit, and every
    # discovered task is tested while the exploration is under its AI cost ceiling. Whatever a ceiling leaves out is
    # recorded as unexplored with the reason.
    max_states: int = 40
    max_depth: int = 5
    max_actions_per_state: int = 24
    max_workflows: int = 20
    investigate: bool = True
    repeat_confirm: bool = True
    # Perf P-WS2: tasks of the test phase (and option / outcome variants) tested this many at a time, results kept in
    # task order; a barrier's repeat run and its AI keyboard second opinion run side by side. On live sites at most
    # MAX_CONTEXTS_PER_HOST browser contexts per host are open at once (browser/pacing.py). 1 = one at a time, in sequence.
    test_parallel: int = 3
    alternatives: bool = True
    repair: bool = True
    # Phase 8i (live9 bstackdemo): repairs run after every verdict is final. A browser call that never returns there
    # (a hung page load in a repair probe) must not cost the site's verdicts: each repair has its own deadline, and
    # none starts after `finish_by` (time.monotonic(); the caller's own deadline less a margin; None = no limit).
    repair_deadline_s: float = 240.0
    finish_by: float | None = None
    screenshots: str = "failures"
    crawl_time_budget_s: float = 300.0
    # AI spend per exploration; tasks left untested by it are recorded, never dropped. Phase 6 raised it from $0.045:
    # reliability over marginal cost (escalation to a stronger model spends from the same ceiling).
    cost_ceiling_usd: float = 4.00
    # Phase 6 "brain": a confirmed barrier gets a second opinion from an AI keyboard user (keys only); escalation to
    # the stronger model for that second opinion is off by default (it would run on every true barrier).
    ai_keyboard: bool = True
    ai_keyboard_escalate: bool = False
    # Discovery components (Phase 3); each can be switched off for ablation studies.
    pointer_evidence: bool = True  # listener/cursor/SVG candidates (off = semantic accessibility tree only)
    hover: bool = True            # hover probes in the crawler
    in_form_reveals: bool = True  # probe non-submit buttons inside forms (dialogs, review steps)
    ai_second_pass: bool = True   # targeted re-ask when every proposal for a state named a missing control
    vision: bool = True           # visual naming of verified controls that have no derivable name
    source_repair: bool = True    # structured source patches, verified on a temporary copy (local sources only)
    navigation_tasks: int = 6     # keyboard-unreachable pages tested as navigation tasks (0 = off)
    option_variants: int = 4      # passing workflows re-run with another member of their choice set (0 = off)
    # Phase 4: the AI operator performs each discovered task once, live (observe -> act -> see what changed -> adapt),
    # and the compiled trace becomes the plan both deterministic agents replay. Off = Phase 3 behaviour.
    operator: bool = True
    operator_parallel: int = 3
    # Phase 5: a confirmed barrier is re-tested once for a keyboard route to the SAME outcome through other controls.
    equivalence: bool = True
    # Phase 5: passing tasks performed again by the operator with a different value for a choice the plan never made
    # (another date, another time, another quantity): at most this many per exploration (0 = off).
    outcome_variants: int = 30   # tested variants per exploration; the rest are recorded as unexplored (round robin)
    control_tasks: int = 16  # Phase 8 (16 since 8f): pointer-working, keyboard-failing in-page controls tested as tasks (0 = off)
    # Phase 9: verdicts on in-page controls from the keyboard flow graph (kfg.graph_verdicts: deterministic, repeated,
    # with goal reachability and dependents) in place of AI-run control tasks.
    graph_verdicts: bool = True
    # Product scan: quick = the crawl and the keyboard graph's verdicts only (deterministic, no AI calls except
    # suggested source edits when a repository is given); fixes = a fix per confirmed graph finding, checked in the
    # browser with the fix applied (scan/fixes.py).
    quick: bool = False
    fixes: bool = True
    focus_visibility: bool = True  # explore/focus.py: is keyboard focus visible on every Tab stop the crawl reaches
    same_page_routes: bool = True  # Phase 6: a confirmed barrier is withdrawn if another task on the page reaches the same intent
    # Phase 6: a task the cheap operator model could not perform is attempted again by a stronger model, told what the
    # failed attempt did and asked for a different strategy ("" = off). Its spend counts towards the same ceiling.
    escalation_model: str = field(default_factory=lambda: os.environ.get("ACCESSPATH_ESCALATION_MODEL",
                                                                         "anthropic/claude-sonnet-5.5"))
    escalation_scale: float = 1.5  # budget multiplier for the escalated attempt
    escalation_min_share: float = 0.2  # below this per-task share the cheap model retries instead of escalating
    # Performance plan P-WS3: escalations happen only on evidence the stronger model could help (operator
    # .escalation_evidence) and within a per-audit budget: at most this many escalations (rehearsals and the AI keyboard
    # second opinion together), spending at most this share of the cost ceiling. Each decision is recorded.
    escalation_max: int = 2
    escalation_share: float = 0.3
    # The part of the site under test (a path prefix); None = /sites/ on the benchmark, the whole origin elsewhere.
    # A live site's demo or service often lives under one path of a large origin.
    path_prefix: str | None = None
    # Performance plan P-WS1: time where the audit's wall-clock goes, by category and phase (result["profile"]).
    # Measures only: verdicts are the same with it on or off. Also on with ACCESSPATH_PROFILE=1.
    profile: bool = False


def path_prefix_for(start_url: str) -> str:
    """Bench sites live under /sites/; elsewhere the whole origin is in scope."""
    path = urlsplit(start_url).path
    return "/sites/" if path.startswith("/sites/") else "/"


_PERSONAL = re.compile(r"mail|name|phone|tel|mobile|address|street|town|city|post|zip|card|cvv|message|comment|note|"
                       r"reason|detail|descr|ref|number|code|password|account|reg|licen|id$", re.I)


def free_choice(wf: DiscoveredWorkflow, outcome: dict[str, str]) -> tuple[str, str] | None:
    """A submitted field whose value the plan never set (a default the page chose: a day, a time, a quantity), and that
    is a choice rather than personal text. None when every submitted value came from the plan."""
    plan = [norm(x) for s in wf.steps for x in (s.value, s.target) if x]
    for key, value in outcome.items():
        v = norm(value)
        if not v or len(v) > 40 or "@" in v or _PERSONAL.search(key):
            continue
        if v in {"true", "false", "yes", "no", "on", "off"}:
            continue
        if any(v == p or (len(p) > 2 and (p in v or v in p)) for p in plan):
            continue
        return key, value
    return None


def plan_labels(base: dict[str, str], rehearsal: dict[str, str], steps: list[Any], cap: int = 60) -> dict[str, str]:
    """The names a rehearsed plan needs: the task's own visual labels with the rehearsal's added (the operator names
    an unnamed control as it uses it, e.g. a bare arrow button "Hour dropdown"). Labels the plan's anchors point at
    come first, so the cap never drops a name a step is looked up by."""
    merged = dict(base)
    merged.update(rehearsal)
    anchors = {a for s in steps for a in (getattr(s, "anchor", None), getattr(s, "value_anchor", None)) if a}
    named = {norm(x) for s in steps for x in (getattr(s, "target", None), getattr(s, "value", None)) if x}
    hit = lambda k, v: k in anchors or norm(v) in named  # noqa: E731
    first = [(k, v) for k, v in merged.items() if hit(k, v)]
    rest = [(k, v) for k, v in merged.items() if not hit(k, v)]
    return dict((first + rest)[:cap])


def adopt_plan(wf: Any, reh: Any, **update: Any) -> Any:
    """A workflow with a completed rehearsal's plan, and the names that plan was made with."""
    return wf.model_copy(update={"steps": reh.steps, "notes": wf.notes + ["plan rehearsed by the AI operator"],
                                 "visual_labels": plan_labels(wf.visual_labels, getattr(reh, "visual_labels", {}) or {}, reh.steps),
                                 **update})


def repeated_steps(steps: list[Any]) -> int:
    """How many steps of a plan repeat an earlier one exactly (same action, target and value)."""
    keys = [(s.action, " ".join((s.target or "").lower().split()), (s.value or "").strip().lower()) for s in steps]
    return len(keys) - len(set(keys))


def messy_digest(steps: list[Any]) -> str:
    seen: dict[str, int] = {}
    for s in steps:
        k = f"{s.action} '{(s.target or '')[:40]}'"
        seen[k] = seen.get(k, 0) + 1
    rep = ", ".join(f"{k} x{n}" for k, n in seen.items() if n > 1)[:300]
    return ("An earlier attempt completed this task, but its plan was mostly retries: " + str(len(steps)) + " steps, with "
            + rep + ". Perform the task again directly: open each control once, make each choice once, and confirm "
            "each choice took effect before moving on.")


def _failed_step(report: DifferentialReport) -> int | None:
    st = next((s for s in report.keyboard.steps if s.status == "failed"), None)
    return st.index if st else None


_GENERATED_NUMBER = re.compile(r"\d{6,}")  # a number a script generates per load (a clock, a random draw) in an id


def merge_same_findings(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Phase 9c (in place): task results confirmed as barriers at the same step, the same control (its anchor, numbers
    generated per load ignored) used the same way (hover, activate), for the same reason, are one finding: the first is
    kept and carries the others' evidence ("same_finding"); the others are taken out. Live bito.ai
    (20261215-002139-e9176c): "Open the Products menu" (home page) and "Open Products menu" (pricing page) both failed
    at the hover on the site-wide header's Products anchor, with the same reason. A barrier at another control, or for
    another reason, is never merged; graph (kfg) records are merged by kfg.graph_verdicts. Returns the results taken
    out."""
    def key(r: dict[str, Any]) -> tuple[str, str, str] | None:
        if not r.get("confirmed") or r.get("verdict") != "barrier_confirmed" or "kfg" in r:
            return None
        i = r.get("failed_step")
        steps = r["workflow"].get("steps") or []
        if not isinstance(i, int) or not 0 <= i < len(steps):
            return None
        anchor = (steps[i].get("anchor") or "").strip()
        if not anchor:
            return None
        return (_GENERATED_NUMBER.sub("#", anchor), steps[i].get("action") or "",
                _GENERATED_NUMBER.sub("#", " ".join(str(r.get("verdict_reason") or "").split())))

    first: dict[tuple[str, str, str], dict[str, Any]] = {}
    gone: list[dict[str, Any]] = []
    for r in results:
        k = key(r)
        if k is None:
            continue
        if k not in first:
            first[k] = r
            continue
        w = r["workflow"]
        first[k].setdefault("same_finding", []).append({
            "workflow": {x: w.get(x) for x in ("id", "name", "goal", "state", "start_url", "steps")},
            "run_id": r.get("run_id"), "attempts": r.get("attempts"), "verdict_reason": r.get("verdict_reason"),
            "failed_step": r.get("failed_step"), "findings": r.get("findings")})
        gone.append(r)
    if gone:
        ids = {id(r) for r in gone}
        results[:] = [r for r in results if id(r) not in ids]
    return gone


def _finding_summary(report: DifferentialReport) -> list[dict[str, Any]]:
    return [{"id": f.id, "kind": f.kind, "title": f.title, "blocking": f.blocking, "severity": f.severity,
             "element": (f.element or {}).get("fp"), "wcag": [w.sc for w in f.wcag]} for f in report.findings]


class StopToken(CancelToken):
    """Cancelled by its own cancel() or by the exploration's: a speculative run that can be stopped on its own."""

    def __init__(self, parent: CancelToken) -> None:
        super().__init__()
        self._parent = parent

    @property
    def cancelled(self) -> bool:
        return self._event.is_set() or self._parent.cancelled


_SKIPPED = object()  # a task not started because the exploration was cancelled


async def _settle(task: "asyncio.Future[Any]") -> Any:
    """The result of a speculative run that is discarded (its exception too: it decides nothing)."""
    try:
        return await task
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001 - recorded with the discarded run
        return {"reason": f"error: {exc.__class__.__name__}: {str(exc)[:160]}"}


class ExplorationPipeline:
    def __init__(self, exploration_id: str, start_url: str, client: LLMClient, options: ExploreOptions | None = None,
                 emit: Emit | None = None, cancel: CancelToken | None = None, save_run: SaveRun | None = None) -> None:
        self.id = exploration_id
        self.start_url = start_url
        self.client = client
        self.opt = options or ExploreOptions()
        self._rehearsals: dict[str, dict[str, Any]] = {}
        self._emit_fn = emit
        self.cancel = cancel or CancelToken()
        self.save_run = save_run
        self.prefix = self.opt.path_prefix or path_prefix_for(start_url)
        self.crawler: Crawler | None = None
        self.repo: Any = None  # scan/repo.RepoInfo when a repository was given (source locations and suggested edits)
        self.on_blocked: Any = None  # async (url, reason) -> bool: a person's hand-off at a bot check
        self.shots_dir: Any = None  # Path for state screenshots and barrier evidence (product audits), or None
        # Agent events (frames, actions, steps) of each differential run, forwarded into this audit's stream tagged
        # with the workflow and run (the product UI's side-by-side browsers). Off for benchmark runs.
        self.forward_agent_events = False
        self.result: dict[str, Any] = {"id": exploration_id, "start_url": start_url, "phase": "queued",
                                       "options": asdict(self.opt), "timings": {}}

    async def emit(self, kind: str, data: dict[str, Any]) -> None:
        if self._emit_fn is not None:
            await self._emit_fn(kind, data)

    async def on_llm_call(self, call: LLMCall) -> None:
        live.note("llm", {"purpose": live.clip(call.purpose, 80), "model": live.clip(call.model, 80),
                          "input_tokens": call.input_tokens, "output_tokens": call.output_tokens,
                          "cost_usd": call.cost_usd, "cached": call.cached, "ok": call.ok})
        await self.emit("llm_call", {"purpose": call.purpose, "model": call.model, "input_tokens": call.input_tokens,
                                     "output_tokens": call.output_tokens, "cost_usd": call.cost_usd, "cached": call.cached,
                                     "ok": call.ok, "totals": self.client.ledger.summary()})

    async def _phase(self, name: str) -> None:
        self.result["phase"] = name
        self.result["timings"][name] = time.time()
        profiling.phase(name)
        live.note("phase", {"phase": name})
        await self.emit("phase", {"phase": name})

    async def _differential(self, wf: DiscoveredWorkflow, kind: str, init_scripts: list[str] | None = None,
                            screenshots: str | None = None) -> DifferentialReport:
        task = wf.to_task(self.prefix)
        run_id = new_run_id()
        await self.emit("workflow_run", {"workflow_id": wf.id, "run_id": run_id, "kind": kind})
        fwd = None
        if self.forward_agent_events:
            async def fwd(k: str, data: dict[str, Any]) -> None:
                if k in _FORWARDED:
                    await self.emit(k, {**data, "workflow_id": wf.id, "run_id": run_id, "attempt": kind})
        with profiling.activity(f"differential: {kind}"):
            report = await run_differential(task, run_id=run_id, cancel=self.cancel,
                                            screenshots=screenshots or self.opt.screenshots, execution_mode="ai",
                                            init_scripts=init_scripts, equivalence=self.opt.equivalence, emit=fwd)
        report.metrics["exploration_id"] = self.id
        report.metrics["attempt_kind"] = kind
        if self.save_run is not None:
            await self.save_run(report, self.id, {"workflow_id": wf.id, "attempt": kind})
        return report

    def strong_client(self) -> LLMClient | None:
        """The escalation client (same ledger, cache and call log as the main client), or None when off or when the
        main provider is not OpenRouter (tests use scripted providers)."""
        if not self.opt.escalation_model or getattr(self.client.provider, "name", "") != "openrouter":
            return None
        if getattr(self, "_strong", None) is None:
            from accesspath.llm.openrouter import OpenRouterProvider

            self._strong = LLMClient(OpenRouterProvider(self.opt.escalation_model), ledger=self.client.ledger,
                                     cache=self.client.cache, on_call=self.client.on_call)
        return self._strong

    def task_clients(self, budget: float) -> tuple[LLMClient, LLMClient | None]:
        """Clients for one task's rehearsal (cheap and escalation) on a child ledger capped at `budget`, whose parent
        is the exploration's ledger: one hard task can no longer spend what the others need (Phase 7 L3: one
        escalated rehearsal took the whole $0.45 of a site)."""
        led = CostLedger(max_usd=budget, parent=self.client.ledger)
        cheap = LLMClient(self.client.provider, ledger=led, cache=self.client.cache, on_call=self.client.on_call)
        strong = None
        base = self.strong_client()
        if base is not None:
            strong = LLMClient(base.provider, ledger=led, cache=base.cache, on_call=base.on_call)
        return cheap, strong

    async def _rehearse(self, wf: DiscoveredWorkflow, budget: float | None = None) -> Any:
        """The operator performs the task; if it fails, a stronger model tries again with a diagnosis of the failure.
        The record keeps both attempts. `budget`: this task's share of the AI budget (both attempts together).
        Escalation needs evidence (operator.escalation_evidence) and the audit's escalation budget; the decision is
        recorded on the returned rehearsal (`escalation`) and in the audit's summary."""
        from accesspath.explore.operator import DEFINITIVE_FAILURES, escalation_evidence, failure_digest, rehearse

        cheap, strong_task = self.task_clients(budget) if budget is not None else (self.client, None)
        with profiling.activity("rehearsal"):
            reh = await rehearse(cheap, wf, self.prefix, cancel=self.cancel, emit=self.emit, vision=self.opt.vision)
        if reh.completed and repeated_steps(reh.steps) >= 3 and not self.cancel.cancelled and not self.over_cost():
            # Completed, but the plan is still mostly the operator's own retries after pruning (a list opened again and
            # again, options clicked on the way): another performance that does each choice once is a plan a keyboard
            # user, and a repaired page, can follow. The cleaner of the two is kept, the other recorded beside it.
            with profiling.activity("rehearsal retry (cleaner plan)"):
                again = await rehearse(cheap, wf, self.prefix, cancel=self.cancel, emit=self.emit, vision=self.opt.vision,
                                       prior=messy_digest(reh.steps))
            if again.completed and repeated_steps(again.steps) < repeated_steps(reh.steps):
                again.cleaner_than = reh.record()
                return again
            reh.cleaner_than = {"retry": again.record(), "kept": "the first plan (the retry was not cleaner)"}
        strong = strong_task if budget is not None else self.strong_client()
        if reh.completed or self.cancel.cancelled or self.over_cost():
            return self._information_outcome(reh, reh)
        if strong is None:
            return self._information_outcome(reh, reh)
        first = reh.record()
        tracker = escalation_tracker(self)
        match = crawl_target_match(wf, self.crawler) if reh.reason.startswith("gave up") else None
        go, rule, why = escalation_evidence(first, match)
        decision: dict[str, Any] = {"kind": "rehearsal", "workflow_id": wf.id, "escalated": False, "rule": rule,
                                    "reason": why, "after": reh.reason[:200], "crawl_match": match}
        if not go:
            # No evidence a stronger model could change the outcome: the cheap attempt stands (P-WS3).
            tracker.decisions.append(decision)
            await self.emit("note", {"text": f"'{wf.name}': {why}"})
            out = self._information_outcome(reh, reh)
            out.escalation = decision
            return out
        if budget is not None and budget < self.opt.escalation_min_share:
            # A share this small pays for about one call of the stronger model (Phase 8: escalations stopped at their
            # share after one call). The cheaper model tries once more instead, told how its first attempt failed.
            decision.update(rule="share_too_small", reason=f"not escalated: the task's share ${budget:.3f} is too small; "
                            f"the cheap model retried with a diagnosis ({why})")
            tracker.decisions.append(decision)
            await self.emit("note", {"text": f"'{wf.name}': trying again with a diagnosis (share ${budget:.3f} is too small "
                                             "to escalate)"})
            try:
                with profiling.activity("rehearsal retry (diagnosis)"):
                    reh2 = await rehearse(cheap, wf, self.prefix, cancel=self.cancel, emit=self.emit,
                                          vision=self.opt.vision, prior=failure_digest(first))
            except Exception as exc:  # noqa: BLE001 - recorded; the first attempt stands
                reh.reason = f"{reh.reason}; retry failed: {exc.__class__.__name__}: {str(exc)[:120]}"
                reh.escalation = decision
                return reh
            reh2.escalated_from = first
            decision["retry_completed"] = bool(reh2.completed)
            out = self._information_outcome(reh2, reh)
            out.escalation = decision
            return out
        usd, spent = tracker.allot()
        if spent:
            decision.update(rule="budget_spent", reason=f"not escalated: escalation budget spent ({spent}); evidence was: {why}")
            tracker.decisions.append(decision)
            await self.emit("note", {"text": f"'{wf.name}': {decision['reason']}"})
            out = self._information_outcome(reh, reh)
            out.escalation = decision
            return out
        rerouted = reh.reason.startswith("finished only")
        client, led = escalation_client(strong, usd)
        tracker.start(usd)
        decision["escalated"] = True
        tracker.decisions.append(decision)
        await self.emit("note", {"text": f"'{wf.name}': escalating to {self.opt.escalation_model} ({rule}) after: "
                                         f"{reh.reason[:100]}"})
        t0 = time.monotonic()
        reh2 = None
        try:
            with profiling.activity("rehearsal escalation (strong model)"):
                reh2 = await rehearse(client, wf, self.prefix, cancel=self.cancel, emit=self.emit, vision=self.opt.vision,
                                      prior=failure_digest(first), scale=self.opt.escalation_scale)
        except Exception as exc:  # noqa: BLE001 - recorded; the first attempt stands
            reh.reason = f"{reh.reason}; escalation failed: {exc.__class__.__name__}: {str(exc)[:120]}"
        finally:
            cost = led.spent_usd if led is not None else 0.0
            tracker.finish(usd, cost)
            decision.update(seconds=round(time.monotonic() - t0, 2), cost_usd=round(cost, 6),
                            calls=getattr(reh2, "calls", 0) if reh2 is not None else (len(led.calls) if led else 0),
                            allotted_usd=round(usd, 4), resolved=False)
        if reh2 is None:
            reh.escalation = decision
            return reh
        reh2.escalated_from = first
        if rerouted and not reh2.completed:
            # The stronger model found no way on this page either: the first attempt's route through another page is
            # the record (coverage reports the task as covered there), with the second attempt kept beside it.
            reh.escalated_to = reh2.record()
            decision["outcome"] = reh2.reason[:200]
            reh.escalation = decision
            return reh
        verified = bool(reh2.completed)
        out = self._information_outcome(reh2, reh)
        # Resolved: the stronger attempt itself reached a verified result (its completion check, or an information
        # outcome of its own), or a clear failure the escalation rules call definitive (human verification; the
        # target absent by the operator and the crawl). An outcome carried over from the cheap attempt is not.
        verified = verified or (out is reh2 and out.completed)
        definitive = False
        if not verified:
            later = reh2.record()
            m2 = crawl_target_match(wf, self.crawler) if reh2.reason.startswith("gave up") else None
            definitive = escalation_evidence(later, m2)[1] in DEFINITIVE_FAILURES
        decision.update(resolved=verified or definitive, outcome=("verified" if verified else
                                                                  "clear failure" if definitive else "still uncertain"),
                        after_escalation=reh2.reason[:200])
        out.escalation = decision
        return out

    @staticmethod
    def _information_outcome(reh: Any, first: Any) -> Any:
        """Neither attempt reached a submission, but one stopped at a result showing what the person typed: the task
        is a lookup, completed by that result (the differential checks that both users see it). The controls that
        appeared with the result are kept as a continuation, tested as a task of their own."""
        if reh.completed:
            return reh
        src = reh if reh.info_line else first if getattr(first, "info_line", "") else None
        if src is None or not src.full_steps:
            return reh
        src.completed = True
        src.steps = list(src.full_steps)
        src.reason = (f"completed: information outcome (a filter: '{src.info_line[:80]}' still shown, '{src.gone_line[:60]}' "
                      "gone; no submission)" if getattr(src, "gone_line", "") else
                      f"completed: information outcome ('{src.info_line[:80]}' appeared after the lookup; no submission)")
        if src is not reh:
            src.escalated_from = reh.record()
        return src

    def over_cost(self, reserve: bool = True) -> bool:
        """The exploration's AI spend has reached its working ceiling (checked before every AI-driven step).

        The declared ceiling is never exceeded: the ledger refuses any call once spend reaches the ceiling less one
        call's headroom per parallel worker (hard cap, set in run()). Steps stop earlier, at KEYBOARD_RESERVE of the
        hard cap, so that the AI keyboard check that a barrier needs can still run (reserve=False: that check)."""
        spent = float(self.client.ledger.summary().get("cost_usd") or 0.0)
        hard = self.hard_cap()
        return spent >= (hard * (1.0 - KEYBOARD_RESERVE) if reserve else hard)

    def hard_cap(self) -> float:
        workers = max(1, self.opt.operator_parallel, getattr(self.opt, "test_parallel", 1))  # rehearsal or test workers
        return max(0.0, self.opt.cost_ceiling_usd - CALL_HEADROOM_USD * workers)

    def _perceivable(self, state_id: str) -> list[ElementDescriptor]:
        assert self.crawler is not None
        return [ElementDescriptor.model_validate(c.model_dump()) for c in self.crawler.perceivable(state_id)]

    async def learn_outcome(self, wf: DiscoveredWorkflow) -> DiscoveredWorkflow:
        """Live sites: a task with no known outcome gets the one its mouse run shows (orchestrator.learn_outcome),
        instead of a form-submission check that a tab, a carousel or a search never meets (Phase 8 live2: 13 of 35
        inconclusive tasks). Without an observable outcome the task keeps its submission check and stays unverified."""
        if not get_settings().live or wf.completion_text or wf.completion_path or wf.completion_more \
                or wf.completion_event or not wf.steps:
            return wf
        from accesspath.orchestrator import learn_outcome

        try:
            got, why = await learn_outcome(wf.to_task(self.prefix), run_id=new_run_id(), artifacts_dir=None,
                                           cancel=self.cancel)
        except Exception as exc:  # noqa: BLE001 - recorded; the task keeps its own check
            got, why = None, f"engine error: {exc.__class__.__name__}"
        if got is None or got.get("submission"):
            return wf.model_copy(update={"notes": wf.notes + [f"outcome from the mouse run: none ({why})"[:300]]})
        upd: dict[str, Any] = {"notes": wf.notes + [f"outcome from the mouse run: {why}"[:300]]}
        if got.get("anchors"):
            upd["steps"] = [st.model_copy(update={"anchor": got["anchors"].get(i) or st.anchor}) for i, st in enumerate(wf.steps)]
        if "event" in got:
            upd["completion_event"] = got["event"]
        elif "path" in got:
            upd["completion_path"] = got["path"]
        elif "more" in got:
            upd["completion_more"] = got["more"]
        else:
            upd["completion_text"] = got["text"]
            upd["completion_in"] = got.get("shown_in")
        return wf.model_copy(update=upd)

    def test_workers(self) -> int:
        """Tasks tested at a time: the option's value; on live sites at most the per-host context limit. A remote
        browser provider has REMOTE_SLOTS_N (4) sessions, taken one context at a time. The host's slots (4) allow at
        most two differentials at once, so while each holds one of its two sessions, two more are free: one of them
        always finishes (no deadlock)."""
        from accesspath.browser.session import current_provider

        n = max(1, int(self.opt.test_parallel))
        return min(n, MAX_CONTEXTS_PER_HOST) if get_settings().live or current_provider() != "local" else n

    async def in_order(self, items: list[Any], work: Callable[[Any], Awaitable[Any]],
                       deliver: Callable[[int, Any], Awaitable[None]]) -> None:
        """work(item) for each item, test_workers() at a time; each result goes to deliver(index, result) in item order,
        as soon as every earlier one has been delivered (the report and the event stream keep the sequential order).
        After a cancel no item starts (the ones running stop at their own next check). One worker: exactly the
        sequential loop."""
        workers = self.test_workers()
        if workers <= 1 or len(items) <= 1:
            for i, item in enumerate(items):
                if self.cancel.cancelled:
                    break
                await deliver(i, await work(item))
            return
        sem = asyncio.Semaphore(workers)

        async def one(item: Any) -> Any:
            async with sem:
                if self.cancel.cancelled:
                    return _SKIPPED
                return await work(item)

        tasks = [asyncio.ensure_future(one(item)) for item in items]
        try:
            for i, task in enumerate(tasks):
                got = await task
                if got is not _SKIPPED:
                    await deliver(i, got)
        finally:
            # An error in one task ends the phase as it did in sequence: the others are stopped, never left running.
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _learn_slotted(self, wf: DiscoveredWorkflow) -> DiscoveredWorkflow:
        async with context_slots(wf.start_url, 1):  # one mouse run, then the idle control: one context at a time
            return await self.learn_outcome(wf)

    async def _differential_slotted(self, wf: DiscoveredWorkflow, kind: str, screenshots: str | None = None) -> DifferentialReport:
        async with context_slots(wf.start_url, 2):  # the mouse and the keyboard user side by side
            return await self._differential(wf, kind, screenshots=screenshots)

    async def _ai_keyboard_slotted(self, wf: DiscoveredWorkflow, report: DifferentialReport,
                                   cancel: CancelToken | None = None,
                                   activity: str = "AI keyboard second opinion") -> dict[str, Any] | None:
        with profiling.activity(activity):
            async with context_slots(wf.start_url, 1):  # one keyboard-only page at a time (its escalation follows it)
                return await self._ai_keyboard(wf, report, cancel=cancel)

    def _graph_stop_by(self, results: list[dict[str, Any]]) -> float | None:
        """When graph verdicts stop starting new checks (time.monotonic()), so that an audit with a time limit
        (`finish_by`) still repairs what it confirmed: REPAIR_RESERVE_S a confirmed task barrier (at least one, at
        most four), before the limit. None: no limit, or no repairs."""
        if self.opt.finish_by is None or not self.opt.repair:
            return None
        n = sum(1 for r in results if r.get("confirmed"))
        return self.opt.finish_by - REPAIR_RESERVE_S * min(4, max(1, n))

    async def _repairs(self, todo: list[dict[str, Any]], results: list[dict[str, Any]],
                       by_id: dict[str, DiscoveredWorkflow]) -> None:
        """Repair and source-repair verification of each confirmed barrier in `todo`. Perf P4: test_workers() barriers
        at a time, each verification in its own contexts (two context slots of the host on live sites: the mouse and the
        keyboard user side by side); barriers of one page one after another, in order (a repair verified for one task is
        tried first for the next on the same page); events and records in barrier order. A repair that does not finish
        in its time stops the repairs after it in order (running ones are stopped), as in sequence."""
        from accesspath.deadline import Stalled, bounded
        from accesspath.repair.sandbox import _evidence_prompt, repair_workflow
        from accesspath.repair.source import map_source, source_repair

        res = self.result
        stopped = [""]
        workers = self.test_workers()
        sem = asyncio.Semaphore(workers)
        lanes: dict[str, asyncio.Future[Any]] = {}
        tasks: list[asyncio.Future[Any]] = []

        async def one(i: int, r: dict[str, Any], after: asyncio.Future[Any] | None) -> str:
            if after is not None:
                await asyncio.wait({after})  # an earlier barrier of the same page first
            async with sem:
                if self.cancel.cancelled:
                    return "cancelled"
                left = self.opt.repair_deadline_s if self.opt.finish_by is None else \
                    min(self.opt.repair_deadline_s, self.opt.finish_by - time.monotonic())
                if stopped[0] or left < 20:
                    r["repair"] = {"verified": False, "skipped": stopped[0] or "no time left before the exploration's deadline"}
                    return "skipped"
                async with context_slots(r["workflow"]["start_url"], 2):  # a differential: two contexts side by side
                    try:
                        with profiling.activity("repair"):
                            r["repair"] = await bounded(repair_workflow(self, r, results, by_id), left)
                    except Stalled:
                        # The browser may be unresponsive: no further repair is attempted; verdicts are kept.
                        stopped[0] = f"a repair did not finish in {left:.0f} s; repairs stopped (verdicts unaffected)"
                        r["repair"] = {"verified": False, "skipped": stopped[0]}
                        res["repair_stopped"] = stopped[0]
                        for t in tasks[i + 1:]:  # the repairs after it, in order, as in sequence
                            if not t.done():
                                t.cancel()
                        return "stalled"
                    if self.opt.source_repair and "kfg" not in r and map_source(r["workflow"]["start_url"]) is not None \
                            and not self.cancel.cancelled:
                        prompt, _ = _evidence_prompt(r, [])
                        with profiling.activity("source repair"):
                            r["source_repair"] = await source_repair(self, r, results, by_id,
                                                                     prompt.replace("Return the JSON now.", ""))
                return "done"

        async def deliver(i: int, r: dict[str, Any]) -> None:
            t = tasks[i]
            await asyncio.wait({t})
            if t.cancelled():
                if stopped[0]:
                    r["repair"] = {"verified": False, "skipped": stopped[0]}
                return
            if t.result() != "done":
                return
            await self.emit("repair", {"workflow_id": r["workflow"]["id"], "repair": r["repair"]})
            if "source_repair" in r:
                await self.emit("source_repair", {"workflow_id": r["workflow"]["id"],
                                                  "verified": r["source_repair"].get("verified")})

        try:
            for i, r in enumerate(todo):
                if workers <= 1 and (self.cancel.cancelled or stopped[0]):
                    if not self.cancel.cancelled:
                        r["repair"] = {"verified": False, "skipped": stopped[0]}
                    continue
                url = r["workflow"].get("start_url") or ""
                task = asyncio.ensure_future(one(i, r, lanes.get(url)))
                tasks.append(task)
                lanes[url] = task
                if workers <= 1:
                    await deliver(i, r)  # one at a time: the sequential loop
            if workers > 1:
                for i, r in enumerate(todo):
                    await deliver(i, r)
        finally:
            for t in tasks:
                if not t.done():
                    t.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

    async def test_workflow(self, wf: DiscoveredWorkflow) -> dict[str, Any]:
        assert self.crawler is not None
        graph = self.crawler.graph
        state = graph.state(wf.state)
        attempts: list[dict[str, Any]] = []
        wf = await self._learn_slotted(wf)
        report = await self._differential_slotted(wf, "initial", screenshots="steps")
        attempts.append({"run_id": report.run_id, "kind": "initial", "verdict": report.verdict, "reason": report.verdict_reason})
        investigation = None
        final_wf = wf
        if self.opt.investigate and needs_investigation(report) and state is not None and not self.cancel.cancelled \
                and self.over_cost():
            investigation = {"skipped": "budget: the exploration's AI cost ceiling was reached"}
        elif self.opt.investigate and needs_investigation(report) and state is not None and not self.cancel.cancelled:
            with profiling.activity("investigate (AI plan check)"):
                investigation, revised = await investigate(self.client, wf, report, state, self._perceivable(wf.state),
                                                           self._rehearsals.get(wf.id))
            if revised is not None:
                await self.emit("note", {"text": f"AI proposed a corrected plan for '{wf.name}'; re-running both agents"})
                revised = await self._learn_slotted(revised)
                report = await self._differential_slotted(revised, "revised", screenshots="steps")
                attempts.append({"run_id": report.run_id, "kind": "revised", "verdict": report.verdict, "reason": report.verdict_reason})
                final_wf = revised
        if report.verdict == "timeout" and report.standard.status.value == "completed" and not self.cancel.cancelled:
            # The mouse user finished and the keyboard agent ran out of time mid-step: no evidence either way. Run it
            # once more (fresh contexts) instead of dropping the task; a barrier from the retry still needs the repeat
            # and the AI keyboard user's check below, like any other.
            retry = await self._differential_slotted(final_wf, "retry")
            attempts.append({"run_id": retry.run_id, "kind": "retry", "verdict": retry.verdict, "reason": retry.verdict_reason})
            report = retry
        confirmed = False
        repeat = None
        kb_ai: dict[str, Any] | None = None
        kb_unused: dict[str, Any] | None = None
        verdict, reason = report.verdict, report.verdict_reason
        if report.verdict == "barrier_confirmed":
            confirmed = True
            # Perf P-WS2: the AI keyboard second opinion starts beside the repeat (fresh contexts each; neither reads the
            # other). Its budget check is made as it starts, as before. It counts only where the sequence would have
            # run it: after a repeat that reproduced the barrier, exploration not cancelled. Otherwise it is stopped at
            # its next turn (cost bounded by the turns it took while the repeat ran) and recorded as not used.
            early: asyncio.Future[Any] | None = None
            stop: StopToken | None = None
            if self.opt.repeat_confirm and not self.cancel.cancelled:
                if self.opt.ai_keyboard and self.test_workers() > 1 and not self.over_cost(reserve=False):
                    stop = StopToken(self.cancel)
                    early = asyncio.ensure_future(self._ai_keyboard_slotted(final_wf, report, cancel=stop))
                try:
                    repeat = await self._differential_slotted(final_wf, "repeat")
                except BaseException:
                    if early is not None and stop is not None:
                        stop.cancel()
                        early.cancel()
                        await asyncio.gather(early, return_exceptions=True)
                    raise
                attempts.append({"run_id": repeat.run_id, "kind": "repeat", "verdict": repeat.verdict, "reason": repeat.verdict_reason})
                same = repeat.verdict == "barrier_confirmed" and _failed_step(repeat) == _failed_step(report)
                if not same:
                    confirmed = False
                    verdict = "inconclusive"
                    reason = (f"Barrier observed in run {report.run_id} was not reproduced on a repeat run "
                              f"({repeat.verdict}); not reported as confirmed.")
                if early is not None and stop is not None and (not confirmed or self.cancel.cancelled):
                    stop.cancel()
                    got = await _settle(early)
                    early = None
                    kb_unused = {"not_used": "repeat did not reproduce the barrier" if not confirmed else "exploration cancelled",
                                 **{k: (got or {}).get(k) for k in ("run_id", "completed", "same_outcome", "reason", "key_presses")}}
            if confirmed and self.opt.ai_keyboard and not self.cancel.cancelled and early is None and self.over_cost(reserve=False):
                # The second opinion is part of confirming a barrier: when the AI budget is spent it cannot run, and the
                # barrier is not reported as confirmed (a spent budget never shortens verification).
                confirmed = False
                verdict = "inconclusive"
                reason = (f"A barrier was observed (run {report.run_id}) and repeated, but the AI keyboard user's check could "
                          "not run (budget: the exploration's AI cost ceiling was reached); not reported as confirmed.")
            elif confirmed and self.opt.ai_keyboard and not self.cancel.cancelled:
                # A second opinion from a keyboard user who reasons: the scripted agent knows the patterns it was taught;
                # an AI keyboard user, keys only, tries what a real keyboard user would. The barrier stands unless it
                # reaches the mouse user's very outcome.
                kb_ai = await early if early is not None else await self._ai_keyboard_slotted(final_wf, report)
                if kb_ai is not None and not kb_ai.get("same_outcome") and check_cut_short(kb_ai):
                    # The second opinion stopped because its AI calls failed (the budget's hard cap, a provider error),
                    # not because keys could not do it: it said nothing, and the barrier is not confirmed.
                    confirmed = False
                    verdict = "inconclusive"
                    reason = (f"A barrier was observed (run {report.run_id}) and repeated, but the AI keyboard user's check "
                              f"was cut short ({str(kb_ai.get('reason') or '')[:120]}); not reported as confirmed.")
                elif kb_ai is not None and kb_ai.get("same_outcome"):
                    confirmed = False
                    verdict = "no_barrier"
                    reason = (f"The scripted keyboard agent failed at step {(_failed_step(report) or 0) + 1}, but an AI keyboard user "
                              f"completed the task with the mouse user's outcome using keys only ({kb_ai.get('key_presses')} "
                              f"key presses, run {kb_ai.get('run_id')}): not a barrier.")
        elif report.verdict == "inconclusive" and self.opt.ai_keyboard and report.standard.status.value == "completed" \
                and report.keyboard.status.value != "completed" and not self.cancel.cancelled and not self.over_cost(reserve=False):
            # The mouse user finished but the scripted keyboard agent got lost without barrier evidence: the AI keyboard
            # user tries. Reaching the mouse user's outcome is a measured "accessible"; failing leaves it inconclusive
            # (an AI's failure alone never makes a barrier).
            kb_ai = await self._ai_keyboard_slotted(final_wf, report, activity="AI keyboard (scripted agent lost)")
            if kb_ai is not None and kb_ai.get("same_outcome"):
                verdict = "no_barrier"
                reason = (f"The scripted keyboard agent did not finish ({(report.verdict_reason or '')[:120]}), but an AI "
                          f"keyboard user completed the task with the mouse user's outcome using keys only (run "
                          f"{kb_ai.get('run_id')}).")
        elif report.verdict == "no_barrier" and report.equivalent and self.opt.repeat_confirm and not self.cancel.cancelled:
            # A barrier cleared by an equivalent route goes through the repeat like a barrier does.
            repeat = await self._differential_slotted(final_wf, "repeat")
            attempts.append({"run_id": repeat.run_id, "kind": "repeat", "verdict": repeat.verdict, "reason": repeat.verdict_reason})
            if repeat.verdict != "no_barrier":
                verdict = "inconclusive"
                reason = (f"An equivalent keyboard route cleared the barrier in run {report.run_id} but not on a repeat run "
                          f"({repeat.verdict}); neither a barrier nor accessibility is reported.")
        std_actions = report.metrics.get("standard_actions") or 0
        kb_actions = report.metrics.get("keyboard_actions") or 0
        kb_presses = report.metrics.get("keyboard_key_presses") or 0
        return {
            "workflow": final_wf.model_dump(),
            "original_workflow": wf.model_dump() if final_wf is not wf else None,
            "run_id": report.run_id,
            "attempts": attempts,
            "verdict": verdict,
            "verdict_reason": reason,
            "confirmed": confirmed,
            "equivalent": report.equivalent if verdict == "no_barrier" else None,
            "investigation": investigation,
            "standard_completed": report.standard.status.value == "completed",
            # The AI keyboard user's completion counts: it reached the same outcome with keys only.
            "keyboard_completed": report.keyboard.status.value == "completed" or bool(kb_ai and kb_ai.get("same_outcome")),
            "failed_step": _failed_step(report) if confirmed else None,
            "findings": _finding_summary(report),
            "metrics": {"standard_actions": std_actions, "keyboard_actions": kb_actions, "keyboard_key_presses": kb_presses,
                        "effort_ratio": round(kb_actions / std_actions, 2) if std_actions and report.verdict == "no_barrier" else None},
            "keyboard_ai": kb_ai,
            **({"keyboard_ai_unused": kb_unused} if kb_unused is not None else {}),
            "_report": report,
            "_repeat": repeat,
        }

    async def outcome_variants(self, results: list[dict[str, Any]], by_id: dict[str, DiscoveredWorkflow],
                               rehearsals: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
        """For passing tasks whose submission holds a choice the plan never made (a default day, time or quantity), or
        whose choice set holds other KINDS of option (recliner seats beside standard ones), ask the operator to perform
        the task again with a different value. The new trace goes through the same differential, repeat and repair
        loop; a value variant counts only if the mouse user's submission really differs there.

        Coverage is managed, never cut off silently: every passing task gets its first variant before any task gets a
        second (round robin), and a variant the budget does not reach is recorded as unexplored with the reason."""
        from accesspath.analysis.retest import _outcome

        records: list[dict[str, Any]] = []
        if not self.opt.operator or not self.opt.outcome_variants:
            return records
        queues: list[list[dict[str, Any]]] = []
        done_pages: set[str] = set()
        for r in list(results):
            if r["verdict"] != "no_barrier" or r.get("variant_of") or r["workflow"].get("kind") == "navigation":
                continue
            base = by_id[r["workflow"]["id"]]
            field = free_choice(base, _outcome(r["_report"].standard) or {}) if base.start_url not in done_pages else None
            if field is not None:
                done_pages.add(base.start_url)
            targets = choice_targets(base.steps)
            kinds: list[list[str]] = []
            if self.crawler is not None and targets and "-ctl-" not in base.id \
                    and not sole_action(base.steps, snap_controls(self.crawler, base.state)):
                gst = self.crawler.graph.state(base.state)
                snap = self.crawler.snapshots.get(base.state)
                if gst is not None:
                    kinds = choice_kinds(gst.controls, snap.controls if snap is not None else [], targets)
            jobs = ([{"base": base, "field": field}] if field is not None else []) + \
                   [{"base": base, "kind": examples, "targets": targets} for examples in kinds]
            if jobs:
                queues.append(jobs)
        order = [q[i] for i in range(max((len(q) for q in queues), default=0)) for q in queues if i < len(q)]
        nkind = 0
        prepared: list[tuple[dict[str, Any], dict[str, Any], int]] = []  # (job, its record, its kind number)
        for job in order:
            base = job["base"]
            if "kind" in job:
                nkind += 1
                rec: dict[str, Any] = {"workflow_id": base.id, "field": "kind", "base_value": job["targets"][0] if job["targets"] else "",
                                       "kind_examples": job["kind"], "tested": False}
            else:
                rec = {"workflow_id": base.id, "field": job["field"][0], "base_value": job["field"][1], "tested": False}
            records.append(rec)
            prepared.append((job, rec, nkind))

        async def perform(item: tuple[dict[str, Any], dict[str, Any], int]) -> tuple[dict[str, Any], str] | None:
            """The variant performed by the operator and tested; None when it was not tested (status in its record)."""
            job, rec, nk = item
            base = job["base"]
            if self.cancel.cancelled:
                rec["status"] = "unexplored: exploration cancelled"
                return None
            if self.over_cost():
                rec["status"] = "unexplored: budget (AI cost ceiling)"
                return None
            if "kind" in job:
                examples, targets = job["kind"], job["targets"]
                intent = base.model_copy(update={
                    "id": f"{base.id}-k{nk}"[:90], "name": f"{base.name} (another kind: {examples[0][:30]})"[:120], "steps": [],
                    "goal": _kind_goal(base.goal, examples, targets),
                    "notes": base.notes + [f"choice-kind variant: another kind of option than '{(targets or [''])[0][:40]}'"]})
                await self.emit("note", {"text": f"'{base.name}' passed; trying another kind of option ({examples[0][:40]})"})
            else:
                key, value = job["field"]
                intent = base.model_copy(update={
                    "id": f"{base.id}-ov"[:90], "name": f"{base.name} (different {key})"[:120], "steps": [],
                    "goal": _variant_goal(base.goal, key, value),
                    "notes": base.notes + [f"outcome variant: a different '{key}' than '{value}'"]})
                await self.emit("note", {"text": f"'{base.name}' passed with {key} = {value}; trying another {key}"})
            async with context_slots(intent.start_url, 1):  # the operator's page (one at a time)
                reh = await self._rehearse(intent)
            rehearsals[intent.id] = reh.record()
            if not (reh.completed and reh.steps):
                rec["status"] = f"unexplored: the operator could not perform it ({reh.reason[:120]})"
                return None
            var = adopt_plan(intent, reh)
            if "kind" in job:
                fresh = {norm(t) for t in choice_targets(var.steps) if t} - {norm(t) for t in job["targets"] if t}
                if not fresh:
                    # The plan chose the same options as the task that passed (only extra steps around them): not
                    # another kind of option, and its extra steps are not part of the task (Phase 8c false positive).
                    rec["status"] = "not another kind of option (the plan chose the same options as the task); not tested"
                    return None
            return await self.test_workflow(var), intent.id

        async def counted(i: int, got: tuple[dict[str, Any], str] | None) -> None:
            if got is None:
                return
            job, rec, _nk = prepared[i]
            vr, intent_id = got
            if "kind" in job:
                rec.update({"tested": True, "verdict": vr["verdict"], "run_id": vr["run_id"], "status": "tested"})
                vr["outcome_variant"] = {"field": "kind", "base_value": rec["base_value"], "new_value": job["kind"][0]}
            else:
                key, value = job["field"]
                new = (_outcome(vr["_report"].standard) or {}).get(key)
                rec.update({"tested": True, "new_value": new, "verdict": vr["verdict"], "run_id": vr["run_id"]})
                if new is None or new == value:
                    rec["status"] = "not a different outcome (the mouse user's submission kept the same value); not counted"
                    return
                rec["status"] = "tested"
                vr["outcome_variant"] = {"field": key, "base_value": value, "new_value": new}
            vr["variant_of"] = job["base"].id
            vr["rehearsal"] = rehearsals[intent_id]
            by_id[vr["workflow"]["id"]] = DiscoveredWorkflow.model_validate(vr["workflow"])
            results.append(vr)
            await self.emit("workflow_result", {k: v for k, v in vr.items() if not k.startswith("_")})

        if len(prepared) <= self.opt.outcome_variants:
            # The variant limit cannot be reached (it counts tested variants), so no variant depends on another's
            # result: tested like the tasks, test_workers() at a time, in this order. A variant a cancel kept from
            # starting is recorded as such.
            await self.in_order(prepared, perform, counted)
            for rec in records:
                rec.setdefault("status", "unexplored: exploration cancelled")
            return records
        tested = 0
        for i, (job, rec, _nk) in enumerate(prepared):
            if self.cancel.cancelled:
                rec["status"] = "unexplored: exploration cancelled"
                continue
            if tested >= self.opt.outcome_variants:
                rec["status"] = f"unexplored: outcome-variant budget ({self.opt.outcome_variants}) reached"
                continue
            got = await perform(prepared[i])
            if got is not None:
                tested += 1
            await counted(i, got)
        return records

    async def same_page_route(self, r: dict[str, Any], results: list[dict[str, Any]], workflows: dict[str, DiscoveredWorkflow]) -> None:
        """Another task on the SAME page passed: re-run it with the blocked task's values. If the keyboard user then
        submits every value the person supplied on the blocked mouse run, unchanged (fields the page derives may differ
        only by naming the method each route used; a semantic doubt goes to a strict judge), the task's intended
        outcome is reachable by keyboard: the barrier is withdrawn as "accessible via an equivalent route" with the
        evidence. Any doubt keeps the barrier."""
        assert self.crawler is not None
        blocked = workflows[r["workflow"]["id"]]
        std = r["_report"].standard
        original = alt_mod.submitted_values(std)
        if not original:
            return
        snaps = self.crawler.snapshots
        tried: list[dict[str, Any]] = []
        for other in results:
            if other is r or other["verdict"] != "no_barrier" or other["workflow"].get("kind") == "navigation" \
                    or other["workflow"]["id"] not in workflows:  # keyboard-flow-graph records are not replayable tasks
                continue
            if other_page(blocked.start_url, other["workflow"]["start_url"]):
                continue
            cand = workflows[other["workflow"]["id"]]
            options = alt_mod.control_options(snaps[cand.state]) if cand.state in snaps else None
            carried = alt_mod.carry_values(blocked, cand, options)
            rep = await self._differential(carried, "same-page-route")
            entry: dict[str, Any] = {"workflow_id": cand.id, "workflow_name": cand.name, "run_id": rep.run_id,
                                     "verdict": rep.verdict}
            tried.append(entry)
            if rep.verdict != "no_barrier" or rep.keyboard.status.value != "completed":
                continue
            cmp = alt_mod.same_intended_outcome(std, original, alt_mod.submitted_values(rep.keyboard), carried.steps)
            entry["comparison"] = {k: cmp[k] for k in ("same", "supplied", "differs", "unexplained", "method_question")}
            same = bool(cmp["same"])
            if not same and cmp.get("method_question"):
                judged = await alt_mod.judge_method_fields(self.strong_client() or self.client, blocked.goal, cmp)
                entry["judge"] = judged
                same = bool(judged.get("same"))
            if same:
                r["confirmed"] = False
                r["equivalent"] = {"kind": "same_page_route", "routes": [f"the page's own task '{cand.name}'"],
                                   "workflow_id": cand.id, "run_id": rep.run_id, "comparison": cmp}
                r["notes"] = list(r.get("notes") or []) + [
                    f"The mouse user's route failed for the keyboard user, but '{cand.name}' on the same page submitted "
                    f"every value the person supplied ({', '.join(cmp['supplied'])}) by keyboard"]
                break
        r["same_page_routes"] = tried

    async def _replan_option_variant(self, base: DiscoveredWorkflow, var: DiscoveredWorkflow, vr: dict[str, Any],
                                     rehearsals: dict[str, Any]) -> dict[str, Any]:
        """An option variant swaps one choice into the passing plan. When the mouse user's own run then fails at a LATER
        step, the other option changed what follows (a shepherd's hut has no "Reserve Pitch C2"): the swapped plan is
        no longer this page's task. The operator performs the task again with that option, and its plan is tested;
        the first attempt is kept in the record."""
        rep = vr.get("_report")
        if vr.get("verdict") != "inconclusive" or rep is None or self.cancel.cancelled or self.over_cost():
            return vr
        swapped = next((i for i, (a, b) in enumerate(zip(base.steps, var.steps)) if a != b), None)
        failed = next((s.index for s in rep.standard.steps if s.status != "ok"), None)
        if swapped is None or failed is None or failed <= swapped:
            return vr
        new = var.steps[swapped]
        choice = f"'{new.value or new.target}'" + (f" for '{new.target}'" if new.value else "")
        intent = var.model_copy(update={
            "id": f"{var.id}-rp"[:90], "steps": [],
            "goal": f"{base.goal[:200]}; choose {choice[:80]} (not the option used before)"[:300],
            "notes": var.notes + [f"option variant re-planned: the swapped plan failed for the mouse user at step {failed + 1}"]})
        await self.emit("note", {"text": f"'{var.name}': the other option changes what follows; re-planning it"})
        async with context_slots(intent.start_url, 1):  # the operator's page (one at a time)
            reh = await self._rehearse(intent)
        rehearsals[intent.id] = reh.record()
        if not (reh.completed and reh.steps):
            vr["replan"] = {"completed": False, "reason": reh.reason[:200]}
            return vr
        planned = adopt_plan(intent, reh)
        vr2 = await self.test_workflow(planned)
        vr2["replanned_from"] = {"run_id": vr.get("run_id"), "verdict": vr.get("verdict"), "reason": (vr.get("verdict_reason") or "")[:200]}
        vr2["rehearsal"] = rehearsals[intent.id]
        return vr2

    async def _ai_keyboard(self, wf: DiscoveredWorkflow, report: DifferentialReport,
                           init_scripts: list[str] | None = None, cancel: CancelToken | None = None) -> dict[str, Any] | None:
        """The AI keyboard user's attempts at a confirmed barrier: the default model, then (when enabled) the stronger
        one with a digest of the first attempt. Returns the record of the last attempt, with the earlier one inside."""
        from accesspath.explore import kb_operator
        from accesspath.explore.alternatives import submitted_values

        want = submitted_values(report.standard)
        task = wf.to_task(self.prefix)
        cond = task.completion
        shown = (cond.text_present, cond.text_absent or "") if cond is not None and cond.text_present else None
        more = cond.text_more if cond is not None else None
        event = cond.event if cond is not None else None
        # A navigation task (Phase 8e, live5 rnib "Reach 'Your eyes'"): the page the mouse user reached is the outcome.
        url = None
        if cond is not None and cond.url_pattern and report.standard.final_url:
            from urllib.parse import urlsplit as _us

            url = (cond.url_pattern, _us(report.standard.final_url).path or "/")
        # A closing outcome (Phase 8e): text the mouse user made go away (a lightbox, a section).
        gone = cond.text_absent if cond is not None and cond.text_absent and not cond.text_present else None
        if not want and shown is None and not more and not event and url is None and gone is None:
            return None  # nothing recorded or shown to match: the differential's own verdict stands
        if want:
            shown = more = event = url = gone = None  # a submission is the outcome: matched by what the site records
        mouse = [s.step for s in report.standard.steps if s.status == "ok"]
        pages = kb_operator.route_pages(report.standard)
        stop = cancel or self.cancel  # a speculative second opinion has its own stop (the exploration's cancel included)
        try:
            first = await kb_operator.attempt(self.client, task, mouse, want, cancel=stop, vision=self.opt.vision,
                                              pages=pages, init_scripts=init_scripts, shown=shown, more=more,
                                              own=getattr(wf, "own_control", None), event=event, url=url, gone=gone)
        except Exception as exc:  # noqa: BLE001 - recorded; the barrier stands
            return {"completed": False, "same_outcome": False, "reason": f"error: {exc.__class__.__name__}: {str(exc)[:160]}"}
        rec = first.record()
        strong = self.strong_client() if self.opt.ai_keyboard_escalate else None
        if first.same_outcome or strong is None or stop.cancelled or self.over_cost():
            return rec
        # The same gate and budget as a rehearsal's escalation (P-WS3). The mouse user reached this outcome, so the
        # target exists: an "absent" claim is the barrier itself and is checked, not skipped; only a resource stop or
        # a spent escalation budget skip the stronger model.
        tracker = escalation_tracker(self)
        reason = str(rec.get("reason") or "")
        wid = getattr(wf, "id", "")
        decision: dict[str, Any] = {"kind": "keyboard", "workflow_id": wid, "escalated": False, "after": reason[:200]}
        if check_cut_short(rec) or reason.startswith(("navigation failed", "engine error")):
            decision.update(rule="resource_stop", reason="not escalated: stopped by resources (network, AI budget or "
                                                         "browser), not by the page")
            tracker.decisions.append(decision)
            rec["escalation"] = decision
            return rec
        usd, spent = tracker.allot()
        if spent:
            decision.update(rule="budget_spent", reason=f"not escalated: escalation budget spent ({spent})")
            tracker.decisions.append(decision)
            rec["escalation"] = decision
            return rec
        client, led = escalation_client(strong, usd)
        tracker.start(usd)
        decision.update(escalated=True, rule="barrier_second_opinion",
                        reason="escalated: the AI keyboard user did not reach the mouse user's outcome")
        tracker.decisions.append(decision)
        t0 = time.monotonic()
        out: dict[str, Any] | None = None
        try:
            second = await kb_operator.attempt(client, task, mouse, want, cancel=stop, vision=self.opt.vision,
                                               prior=kb_operator.digest(rec), pages=pages, init_scripts=init_scripts,
                                               shown=shown, more=more, own=getattr(wf, "own_control", None), event=event, url=url, gone=gone)
            out = second.record()
        except Exception as exc:  # noqa: BLE001
            rec["escalation_error"] = f"{exc.__class__.__name__}: {str(exc)[:160]}"
        finally:
            cost = led.spent_usd if led is not None else 0.0
            tracker.finish(usd, cost)
            # Resolved: the stronger attempt completed with its completion check (the verifier), whatever the outcome.
            done = out is not None and bool(out.get("completed") or out.get("same_outcome"))
            decision.update(seconds=round(time.monotonic() - t0, 2), cost_usd=round(cost, 6),
                            calls=(out or {}).get("calls", len(led.calls) if led is not None else 0),
                            allotted_usd=round(usd, 4), resolved=done,
                            outcome_changed=bool(out is not None and out.get("same_outcome")))
        if out is None:
            rec["escalation"] = decision
            return rec
        out["escalated_from"] = rec
        out["escalation"] = decision
        return out

    async def _alternative_run(self, carried: DiscoveredWorkflow) -> tuple[DifferentialReport, dict[str, Any] | None]:
        """The alternative route run by both agents. One failed keyboard run is not evidence that the route does not
        work (a slow page, a missed settle): like a barrier, it is repeated before it counts, and the first run is kept
        in the record."""
        rep = await self._differential(carried, "alternative")
        if rep.keyboard.status.value == "completed" or self.cancel.cancelled:
            return rep, None
        first = {"run_id": rep.run_id, "verdict": rep.verdict, "reason": (rep.verdict_reason or "")[:200]}
        return await self._differential(carried, "alternative"), first

    async def find_alternative(self, r: dict[str, Any], results: list[dict[str, Any]], workflows: dict[str, DiscoveredWorkflow]) -> None:
        assert self.crawler is not None
        graph = self.crawler.graph
        blocked = workflows[r["workflow"]["id"]]
        candidates = []
        for other in results:
            if other is r or other["verdict"] != "no_barrier" or other["workflow"].get("kind") == "navigation" \
                    or other["workflow"]["id"] not in workflows:  # keyboard-flow-graph records are not replayable tasks
                continue
            if not other_page(blocked.start_url, other["workflow"]["start_url"]):
                # A task on the blocked page itself that passes makes a different choice (another seat, another time):
                # the barrier was confirmed after equivalent controls were tried, so that is the barrier, not a way
                # around it.
                continue
            st = graph.state(other["workflow"]["state"])
            if st is not None and st.keyboard_reached:
                candidates.append(workflows[other["workflow"]["id"]])
        snaps = self.crawler.snapshots
        ov = r.get("outcome_variant") or {}
        dropped = []
        if ov.get("new_value") and ov.get("field") != "kind":
            # The blocked task is a specific choice (another date than the one that passed): a page that cannot hold
            # that value is not a way to get it, whatever else it books.
            keep = [c for c in candidates if c.state not in snaps
                    or alt_mod.offers_value(str(ov["new_value"]), str(ov.get("field") or ""), snaps[c.state].text, snaps[c.state])]
            dropped = [c.id for c in candidates if c not in keep]
            candidates = keep
        rep = r.get("_report")
        disjoint: dict[str, Any] = {}
        if rep is not None and candidates:
            # A candidate whose own list of the same kind of thing has none of the blocked page's items (or the one the
            # person chose) is a different service: not judged.
            chosen_vals = alt_mod.submitted_values(rep.standard)
            bopts = alt_mod.control_options(snaps[blocked.state]) if blocked.state in snaps else {}
            items = alt_mod.chosen_items(blocked.steps, chosen_vals)
            for c in list(candidates):
                if c.state in snaps:
                    copts = alt_mod.control_options(snaps[c.state])
                    hit = alt_mod.disjoint_choice(chosen_vals, bopts, copts) or \
                        alt_mod.disjoint_items(items, copts, snaps[c.state].text)
                    if hit:
                        disjoint[c.id] = hit
            candidates = [c for c in candidates if c.id not in disjoint]
        page_text = {s.path: snaps[s.id].text for s in graph.states if s.id in snaps and s.reveal_fp is None}
        evidence = alt_mod.route_evidence(graph, blocked, candidates, page_text)
        for c in candidates:
            # What each candidate page lets the person choose (a room list without the event hall is not the hall).
            if c.state in snaps and c.id in evidence:
                opts = {k: [o for o in v if not o.lower().startswith("choose")] for k, v in alt_mod.control_options(snaps[c.state]).items()}
                evidence[c.id]["options"] = {k: v for k, v in opts.items() if v}
        done = None
        if rep is not None:
            ok = [s for s in rep.standard.steps if s.status == "ok"]
            done = {"submitted": sorted(alt_mod.submitted_values(rep.standard))[:14],
                    "last": ok[-1].step.target[:60] if ok else None}
        bst = graph.state(blocked.state)
        if bst is not None:
            # The page the blocked task is on (its title and headings): a task name written from the page's own
            # labels ("Kingsmoor Leisure Centre session") can hide what kind of service the page is for.
            done = dict(done or {})
            done["page"] = " / ".join([bst.title] + [h for h in bst.headings[:3] if h])[:200]
        chosen, record = await alt_mod.choose_alternative(self.client, blocked, candidates, evidence, completed=done)
        if dropped:
            record["cannot_hold_value"] = {"value": ov["new_value"], "field": ov.get("field"), "candidates": dropped}
        if disjoint:
            record["offers_none_of_the_choice"] = disjoint
        r["alternative_search"] = record
        if chosen is None:
            return
        route = alt_mod.keyboard_route(graph, chosen.state)
        if route is None:
            record["rationale"] += " (but its page is not keyboard-reachable from the start)"
            return
        options = alt_mod.control_options(snaps[chosen.state]) if chosen.state in snaps else None
        recorded = list(alt_mod.submitted_values(rep.standard).values()) if rep is not None else None
        carried = alt_mod.carry_values(blocked, chosen, options, recorded)
        alt_report, first_failure = await self._alternative_run(carried)
        assessment = alt_mod.assess_alternative(
            r["_report"], alt_report, route[0], route[1],
            snaps[chosen.state].text if chosen.state in snaps else "",
            snaps[blocked.state].text if blocked.state in snaps else "")
        assessment.update({"workflow_id": chosen.id, "workflow_name": chosen.name, "start_url": chosen.start_url})
        if first_failure is not None:
            assessment["repeated_after"] = first_failure
        if assessment.get("keyboard_completed") and not (assessment.get("outcome") or {}).get("outcome_preserved"):
            again = await self._alternative_for_outcome(chosen, rep, assessment)
            if again is not None:
                alt2, plan = again
                a2 = alt_mod.assess_alternative(
                    r["_report"], alt2, route[0], route[1],
                    snaps[chosen.state].text if chosen.state in snaps else "",
                    snaps[blocked.state].text if blocked.state in snaps else "")
                a2.update({"workflow_id": chosen.id, "workflow_name": chosen.name, "start_url": chosen.start_url})
                typed = alt_mod.typed_in(plan.steps, (a2.get("outcome") or {}).get("preserved") or [],
                                         list((assessment.get("outcome") or {}).get("preserved") or [])
                                         + [st.value for st in blocked.steps if st.action in {"fill", "type"} and st.value])
                if typed:
                    # A choice the user made is not reproduced by writing it into a text box (a message field on a
                    # general form): that route does not offer the choice.
                    a2.setdefault("outcome", {})["outcome_preserved"] = False
                    a2["outcome"]["typed_not_chosen"] = typed
                if a2.get("keyboard_completed") and (a2.get("outcome") or {}).get("outcome_preserved"):
                    a2["replanned_for_outcome_from"] = {k: assessment.get(k) for k in ("run_id", "outcome")}
                    assessment = a2
                else:
                    assessment["replanned_for_outcome"] = {"run_id": a2.get("run_id"), "outcome": a2.get("outcome")}
        r["alternative"] = assessment

    async def _alternative_for_outcome(self, chosen: DiscoveredWorkflow, rep: DifferentialReport | None,
                                       first: dict[str, Any]) -> tuple[DifferentialReport, DiscoveredWorkflow] | None:
        """The alternative route worked with keys but its plan (rehearsed on its own) chose other values than the
        blocked task's user did (other exercises, another size). Test the intended outcome, not the first plan: the
        operator performs the alternative again aiming at the mouse user's recorded values, and that plan is run by
        both agents. Whether it really gives the same result is still decided by the outcome comparison."""
        want = alt_mod.submitted_values(rep.standard) if rep is not None else {}
        if not want or not self.opt.operator or self.cancel.cancelled or self.over_cost():
            return None
        values = "; ".join(f"{k[:30]}: {str(v)[:60]}" for k, v in list(want.items())[:8])
        tail = f" Reach this same result, choosing these values where the page offers them: {values}."
        intent = chosen.model_copy(update={
            "id": f"{chosen.id}-oc"[:90], "steps": [], "goal": (chosen.goal[: max(0, 300 - len(tail))].rstrip() + tail)[:300],
            "notes": chosen.notes + ["alternative re-planned for the blocked task's outcome"]})
        await self.emit("note", {"text": f"'{chosen.name}': the alternative gave another result; re-planning it for the same outcome"})
        try:
            reh = await self._rehearse(intent)
        except Exception as exc:  # recorded; the first assessment stands
            first["replanned_for_outcome"] = {"error": f"{exc.__class__.__name__}: {str(exc)[:160]}"}
            return None
        if not (reh.completed and reh.steps):
            first["replanned_for_outcome"] = {"completed": False, "reason": (reh.reason or "")[:200]}
            return None
        plan = adopt_plan(intent, reh)
        alt2, _ = await self._alternative_run(plan)
        return alt2, plan

    async def rehearse_all(self, workflows: list[DiscoveredWorkflow]) -> tuple[list[DiscoveredWorkflow], dict[str, dict[str, Any]], list[dict[str, Any]]]:
        """Rehearse every discovered task with the AI operator (a few at a time). A completed rehearsal replaces the
        discovery sketch with the rehearsed plan. A task the operator could not complete keeps its validated sketch
        if it has one; otherwise it is recorded as untested (never as a barrier)."""
        sem = asyncio.Semaphore(max(1, self.opt.operator_parallel))
        left = [len(workflows)]

        def share() -> float:
            """This task's part of what is left of the working budget (the keyboard reserve kept aside), split over the
            tasks not yet started; what a task does not use passes on to the later ones."""
            spent = float(self.client.ledger.summary().get("cost_usd") or 0.0)
            working = self.hard_cap() * (1.0 - KEYBOARD_RESERVE) - spent
            n = max(1, left[0])
            left[0] -= 1
            return max(0.0, working / n)

        async def one(wf: DiscoveredWorkflow) -> tuple[DiscoveredWorkflow, Any]:
            async with sem:
                if self.cancel.cancelled:
                    return wf, None
                if self.over_cost():
                    return wf, {"completed": False, "reason": "budget: the exploration's AI cost ceiling was reached before "
                                "this task was rehearsed", "turns": [], "plan": []}
                await self.emit("note", {"text": f"AI operator is performing '{wf.name}'"})
                try:
                    reh = await self._rehearse(wf, budget=share())
                except Exception as exc:  # an operator failure must not stop the exploration; it is recorded
                    return wf, {"completed": False, "reason": f"operator error: {exc.__class__.__name__}: {str(exc)[:200]}",
                                "turns": [], "plan": []}
                return wf, reh

        out: list[DiscoveredWorkflow] = []
        records: dict[str, dict[str, Any]] = {}
        untested: list[dict[str, Any]] = []
        continuations: list[DiscoveredWorkflow] = []
        firsts = list(await asyncio.gather(*(one(w) for w in workflows)))
        # Second chance (Phase 8): a task whose rehearsal stopped at its budget share or on a network error (not
        # because the operator judged it impossible) is performed once more with what the others left unspent.
        again = [i for i, (wf, reh) in enumerate(firsts) if reh is not None and not getattr(reh, "completed", False)
                 and stopped_by_resources(reh)]
        if again and not self.cancel.cancelled and not self.over_cost():
            left[0] = len(again)
            await self.emit("note", {"text": f"second rehearsal for {len(again)} task(s) stopped by budget or network"})

            async def retry(i: int) -> None:
                wf, first = firsts[i]
                if share_left(self) < 0.01:
                    return
                _, reh2 = await one(wf)
                if reh2 is not None and getattr(reh2, "completed", False):
                    reh2.second_chance_after = first.record() if hasattr(first, "record") else first
                    firsts[i] = (wf, reh2)

            # Side by side, operator_parallel at a time, as the first attempts: each gets the remainder divided by those
            # not yet started when it starts (share()). One at a time, they made the phase as long as all of them.
            await asyncio.gather(*(retry(i) for i in again))
        own_routes = [0]
        for wf, reh in firsts:
            sketch = wf
            rec = reh.record() if hasattr(reh, "record") else reh
            if rec is not None:
                records[wf.id] = rec
            if reh is not None and getattr(reh, "completed", False) and reh.steps:
                info = getattr(reh, "info_line", "") if (reh.reason or "").startswith("completed: information") else ""
                state = getattr(reh, "state_text", "") if (reh.reason or "").startswith("completed: state") else ""
                more = bool(state and getattr(reh, "state_more", False))
                event = getattr(reh, "event", "") if (reh.reason or "").startswith("completed: event") else ""
                wf = adopt_plan(wf, reh, completion_text=(info or (state if not more else "")) or None,
                                completion_gone=(getattr(reh, "gone_line", "") or None) if info else None,
                                completion_more=state if more else None)
                if event:
                    wf = wf.model_copy(update={"completion_event": event, "completion_text": None,
                                               "notes": wf.notes + [f"event outcome: {event}"]})
                if state:
                    wf = wf.model_copy(update={"notes": wf.notes + [f"state outcome: '{state[:80]}'" + (" (one more)" if more else "")]})
                if info:
                    wf = wf.model_copy(update={"notes": wf.notes + [f"information outcome: '{info[:80]}'"]})
                out.append(wf)
                own = own_control_route(sketch, wf)
                if own is not None and own_routes[0] < MAX_OWN_ROUTES:
                    own_routes[0] += 1
                    out.append(own)
                if info and getattr(reh, "continuation", None):
                    continuations.append(wf)
            elif wf.steps:
                wf = wf.model_copy(update={"notes": wf.notes + ["operator could not complete it; testing the discovery plan"]})
                out.append(wf)
            else:
                untested.append({"workflow": wf.model_dump(), "reason": (rec or {}).get("reason") or "not rehearsed"})
        # A lookup's result brought new controls ("Change delivery"): what they lead to is a task of its own, tracked
        # and rehearsed like any other (never dropped because the lookup itself was a complete task).
        for base in continuations:
            cont = records[base.id].get("continuation") or []
            intent = base.model_copy(update={
                "id": f"{base.id}-cont"[:90], "name": f"{base.name}, then {cont[0][:40]}"[:120], "steps": [], "completion_text": None,
                "goal": (f"{base.goal[:150]}; then, from the result, use " + ", ".join(f"'{c[:30]}'" for c in cont[:3])
                         + " and finish with the page's own final step (submit or confirm)")[:300],
                "notes": base.notes + ["continuation of a lookup: the controls that appeared with its result"]})
            wf2, reh = await one(intent)
            rec = reh.record() if hasattr(reh, "record") else reh
            if rec is not None:
                records[wf2.id] = rec
            if reh is not None and getattr(reh, "completed", False) and reh.steps \
                    and not (reh.reason or "").startswith("completed: information"):
                out.append(adopt_plan(wf2, reh))
            else:
                untested.append({"workflow": wf2.model_dump(), "reason": (rec or {}).get("reason") or "not rehearsed"})
        return out, records, untested

    async def run(self) -> dict[str, Any]:
        """The exploration; with `profile` on (or ACCESSPATH_PROFILE=1), result["profile"] says where its time went."""
        with profiling.session(self.opt.profile or profiling.enabled_by_env()) as prof:
            res = await self._run()
        if prof is not None:
            res["profile"] = prof.report()
        return res

    async def _run(self) -> dict[str, Any]:
        res = self.result
        t0 = time.monotonic()
        ledger = self.client.ledger
        if ledger is not None:  # the ceiling becomes a hard cap on calls (shared by the escalation client's ledger)
            cap = self.hard_cap()
            ledger.max_usd = cap if ledger.max_usd is None else min(ledger.max_usd, cap)
        # 1. crawl
        await self._phase("crawl")
        limits = CrawlLimits(max_states=self.opt.max_states, max_depth=self.opt.max_depth,
                             max_actions_per_state=self.opt.max_actions_per_state,
                             time_budget_s=self.opt.crawl_time_budget_s, hover=self.opt.hover,
                             in_form_reveals=self.opt.in_form_reveals, pointer_evidence=self.opt.pointer_evidence)
        self.crawler = Crawler(self.start_url, authorized_origins(), self.prefix, limits, emit=self.emit, cancel=self.cancel)
        self.crawler.on_blocked = self.on_blocked
        if self.shots_dir is not None:
            self.crawler.shots_dir = self.shots_dir
        if self.opt.focus_visibility:
            from accesspath.explore.focus import FocusAudit

            self.crawler.focus = FocusAudit()
        graph = await self.crawler.run()
        res["graph"] = graph.model_dump()
        if not graph.states:
            raise RuntimeError(graph.stats.get("error") or "nothing could be crawled")
        if self.crawler.focus is not None and not self.cancel.cancelled:
            # Visible focus: the records came with the crawl's Tab sweeps; the independent repeats run now.
            await self._phase("focus")
            from accesspath.explore.focus import finish as focus_finish

            with profiling.activity("focus visibility (independent repeats)"):
                try:
                    res["focus"] = await focus_finish(self.crawler, self.crawler.focus)
                except Exception as e:  # noqa: BLE001 - the focus check never fails the audit; it says it did not finish
                    res["focus"] = {"version": 1, "error": f"the focus check did not finish ({type(e).__name__})",
                                    "summary": None, "controls": [], "findings": []}
            await self.emit("focus", {"summary": res["focus"].get("summary")})
        if self.opt.quick:
            return await self._run_quick(graph, t0)
        # 2. discover
        await self._phase("discover")
        if self.opt.vision:
            from accesspath.explore.vision import name_unlabelled

            await self._phase("perceive")
            res["vision"] = await name_unlabelled(self.client, self.crawler)
        with profiling.activity("discover workflows"):
            workflows, rejected = await discover_workflows(self.client, graph, self.crawler.snapshots,
                                                           self.id.replace("-", "")[-10:], self.opt.max_workflows,
                                                           perceivable=self.crawler.perceivable,
                                                           second_pass=self.opt.ai_second_pass, keep_intents=self.opt.operator)
        for wf in workflows:
            wf.visual_labels = dict(self.crawler.visual_labels)  # capped per task in to_task, the steps' names first
        res["rejected_proposals"] = rejected
        # Tasks the workflow ceiling left out are recorded as unexplored, with the reason (never dropped silently).
        res["untested"] = [{"workflow": {"id": f"unexplored-{i + 1}", "name": m.group(2), "state": m.group(1)},
                            "reason": f"budget: workflow ceiling ({self.opt.max_workflows}) reached"}
                           for i, m in enumerate(mm for mm in (re.match(r"^(\S+): '(.*)' not tested \(workflow budget", x)
                                                               for x in rejected) if mm)]
        res["workflows_discovered"] = [w.model_dump() for w in workflows]
        await self.emit("workflows", {"count": len(workflows), "names": [w.name for w in workflows], "rejected": len(rejected)})
        # 2b. rehearse: the AI operator performs each task once, live, and its trace becomes the plan
        rehearsals: dict[str, dict[str, Any]] = {}
        if self.opt.operator and workflows and not self.cancel.cancelled:
            await self._phase("rehearse")
            workflows, rehearsals, untested = await self.rehearse_all(workflows)
            res["untested"] = res["untested"] + untested
            self._rehearsals = rehearsals
        res["rehearsals"] = rehearsals
        # 2c. navigation tasks: pages the crawl reached with the pointer but not the keyboard are candidates; each is
        # confirmed or cleared by the same differential + repeat (+ repair) loop as any task.
        if self.opt.navigation_tasks:
            from accesspath.explore.journey import navigation_tasks

            nav = navigation_tasks(graph, self.id.replace("-", "")[-10:], self.opt.navigation_tasks)
            for wf in nav:
                wf.visual_labels = dict(self.crawler.visual_labels)  # capped per task in to_task, the steps' names first
            workflows = workflows + nav
            res["navigation_tasks"] = [w.model_dump() for w in nav]
        # 2d. control tasks (Phase 8): in-page controls the crawl saw work with the pointer but not the keyboard
        if self.opt.control_tasks and not self.opt.graph_verdicts:
            from accesspath.explore.journey import control_tasks

            ctl = control_tasks(graph, self.id.replace("-", "")[-10:], workflows, self.crawler.visual_labels,
                                self.opt.control_tasks)
            for wf in ctl:
                wf.visual_labels = dict(self.crawler.visual_labels)  # capped per task in to_task, the steps' names first
            workflows = workflows + ctl
            res["control_tasks"] = [w.model_dump() for w in ctl]
        # 3. test (+ investigate, + repeat)
        await self._phase("test")
        results: list[dict[str, Any]] = []
        by_id = {w.id: w for w in workflows}

        async def tested(i: int, r: dict[str, Any]) -> None:
            wf = workflows[i]
            if wf.id in rehearsals:
                r["rehearsal"] = rehearsals[wf.id]
            by_id[r["workflow"]["id"]] = DiscoveredWorkflow.model_validate(r["workflow"])
            results.append(r)
            await self.emit("workflow_result", {k: v for k, v in r.items() if not k.startswith("_")})

        await self.in_order(workflows, self.test_workflow, tested)
        # 3b. option coverage: a pass with one option of a set does not show the other options are operable
        from accesspath.explore.discover import option_variants

        def _signature(w: DiscoveredWorkflow) -> tuple[str, tuple[tuple[str, str, str], ...]]:
            return w.start_url, tuple(sorted((s.action, norm(s.target), norm(s.value or "")) for s in w.steps))

        tested = {_signature(by_id[r["workflow"]["id"]]) for r in results}
        variants = 0
        # Which variants are tested depends only on the passing tasks (never on another variant's result): chosen
        # first, in the same order and up to the same limit, then tested like the tasks (results kept in this order).
        planned: list[tuple[DiscoveredWorkflow, DiscoveredWorkflow]] = []
        for r in list(results):
            if variants >= self.opt.option_variants or self.cancel.cancelled:
                break
            if r["verdict"] != "no_barrier":
                continue
            base = by_id[r["workflow"]["id"]]
            # Every choice set in the plan, one variant each (a page can make only some sets keyboard-operable).
            for var in option_variants(base, self._perceivable(base.state)):
                if variants >= self.opt.option_variants or self.cancel.cancelled:
                    break
                if _signature(var) in tested:
                    continue
                tested.add(_signature(var))
                variants += 1
                planned.append((base, var))

        async def test_variant(job: tuple[DiscoveredWorkflow, DiscoveredWorkflow]) -> dict[str, Any]:
            base, var = job
            await self.emit("note", {"text": f"'{base.name}' passed; testing another option of the same choice"})
            with profiling.activity("option variant"):
                vr = await self.test_workflow(var)
                return await self._replan_option_variant(base, var, vr, rehearsals)

        async def variant_tested(i: int, vr: dict[str, Any]) -> None:
            vr["variant_of"] = planned[i][0].id
            by_id[vr["workflow"]["id"]] = DiscoveredWorkflow.model_validate(vr["workflow"])
            results.append(vr)
            await self.emit("workflow_result", {k: v for k, v in vr.items() if not k.startswith("_")})

        await self.in_order(planned, test_variant, variant_tested)
        # 3c. other outcomes: one passing outcome does not show the others are reachable (another day, time, quantity)
        with profiling.activity("outcome variants"):
            res["outcome_variants"] = await self.outcome_variants(results, by_id, rehearsals)
        # 3d. the keyboard flow graph's verdicts on in-page controls (Phase 9)
        if self.opt.graph_verdicts and not self.cancel.cancelled:
            from accesspath.explore import kfg

            await self._phase("graph verdicts")
            with profiling.activity("graph verdicts (kfg re-tests)"):
                # Perf P4: the confirming repeats test_workers() at a time, verdicts as if in sequence.
                verdicts = await kfg.graph_verdicts(self.crawler, parallel=self.test_workers(),
                                                    stop_by=self._graph_stop_by(results))
            for r in verdicts:
                results.append(r)
                await self.emit("workflow_result", r)
        # 3e. one finding per failing control: tasks that failed at the same control, the same way, for the same reason
        for r in merge_same_findings(results):
            await self.emit("note", {"text": f"'{r['workflow']['name']}' failed at the same control for the same reason as "
                                             "another task: reported as one finding"})
        graph.workflows = [GraphWorkflow(id=r["workflow"]["id"], name=r["workflow"]["name"], state=r["workflow"]["state"],
                                         verdict=r["verdict"], run_id=r["run_id"]) for r in results]
        # 4a. the same intent by another route on the same page (draw OR type a signature): tested before a barrier
        # stands, since the person's goal, not one control, is what has to be reachable
        if self.opt.same_page_routes and not self.cancel.cancelled:
            for r in results:
                if r["confirmed"] and r["workflow"].get("kind") != "navigation" and "kfg" not in r and not self.cancel.cancelled:
                    with profiling.activity("same-page route"):
                        await self.same_page_route(r, results, by_id)
        # 4. alternatives for confirmed barriers
        if self.opt.alternatives and not self.cancel.cancelled:
            await self._phase("alternatives")
            for r in results:
                if r["confirmed"] and r["workflow"].get("kind") != "navigation" and "kfg" not in r and not self.cancel.cancelled:
                    with profiling.activity("alternative"):
                        await self.find_alternative(r, results, by_id)
        # 5. consequences
        await self._phase("impact")
        res["impact"] = compute_impact(graph, results, self.crawler.snapshots)
        # 6. repairs and regression tests
        if self.opt.repair and not self.cancel.cancelled:
            await self._phase("repair")
            # Tasks, and the keyboard graph's findings (verified by the probe that found them: repair/graph.py).
            await self._repairs([r for r in results if r["confirmed"]], results, by_id)
        if self.opt.fixes and not self.cancel.cancelled and any(r["confirmed"] and "kfg" in r for r in results):
            await self._phase("fixes")
            from accesspath.scan.fixes import fixes_for

            with profiling.activity("fixes"):
                res["fixes"] = await fixes_for(self.crawler, results, repo=self.repo, client=self.client, emit=self.emit,
                                               cancel=self.cancel)
        from accesspath.analysis.regression import generate_regression_test

        for r in results:
            if r["confirmed"] and "_report" in r:
                r["regression_test"] = generate_regression_test(r["_report"], r["workflow"]["name"])
        # finish
        res["graph"] = graph.model_dump()
        res["workflows"] = [{k: v for k, v in r.items() if not k.startswith("_")} for r in results]
        res["cost"] = self.client.ledger.summary()
        res["escalations"] = escalation_tracker(self).summary()  # P-WS3: decisions, resolved, cost, seconds
        res["llm_calls"] = self.client.ledger.call_log()
        res["duration_s"] = round(time.monotonic() - t0, 2)
        from accesspath.explore.coverage import assess, function_status

        from accesspath.explore.journey import build_journey

        res["journey"] = build_journey(graph, [{k: v for k, v in r.items() if not k.startswith("_")} for r in results],
                                       rehearsals, res.get("untested"))
        cost_now = float(res["cost"].get("cost_usd") or 0.0)
        hit = [name for name, on in (
            ("states", len(graph.states) >= self.opt.max_states),
            ("crawl time", float(graph.stats.get("crawl_s") or 0) >= self.opt.crawl_time_budget_s),
            ("workflows", any("workflow ceiling" in str(u.get("reason")) for u in res.get("untested") or [])),
            ("AI cost", cost_now >= self.opt.cost_ceiling_usd)) if on]
        budget = {"states": len(graph.states), "state_ceiling": self.opt.max_states,
                  "crawl_s": graph.stats.get("crawl_s"), "crawl_ceiling_s": self.opt.crawl_time_budget_s,
                  "workflow_ceiling": self.opt.max_workflows, "cost_usd": round(cost_now, 6),
                  "cost_ceiling_usd": self.opt.cost_ceiling_usd, "ceilings_hit": hit}
        # Reachability and function kept apart: a page the keyboard reaches that holds a confirmed barrier is
        # "has_barriers", never "usable" (annotates the serialised graph in place).
        res["page_status"] = function_status(res["graph"], [{k: v for k, v in r.items() if not k.startswith("_")}
                                                            for r in results], annotate=True)
        res["coverage"] = assess(res["graph"], [{k: v for k, v in r.items() if not k.startswith("_")} for r in results],
                                 untested=res.get("untested"), budget=budget,
                                 not_proposed=[x for x in rejected if "not proposed" in x],
                                 outcome_variants=res.get("outcome_variants"))
        res["summary"] = {
            "states": len(graph.states), "edges": len(graph.edges),
            "workflows": len([r for r in results if r["workflow"].get("kind") != "navigation"]),
            "navigation_tasks": len([r for r in results if r["workflow"].get("kind") == "navigation"]),
            "pages_blocked": len([n for n in res["journey"]["nodes"] if n["kind"] == "page" and n["status"] == "blocked"]),
            "barriers_confirmed": len([r for r in results if r["confirmed"]]),
            "repairs_verified": len([r for r in results if (r.get("repair") or {}).get("verified")]),
            "source_repairs_verified": len([r for r in results if (r.get("source_repair") or {}).get("verified")]),
            "cost_usd": res["cost"]["cost_usd"], "llm_calls": res["cost"]["calls"], "duration_s": res["duration_s"],
            "cancelled": self.cancel.cancelled,
        }
        await self._phase("done")
        return res


    async def _run_quick(self, graph: Any, t0: float) -> dict[str, Any]:
        """The quick scan: the keyboard graph's verdicts on what the crawl found, and their fixes. No AI calls apart
        from suggested source edits for a given repository."""
        from accesspath.explore import kfg

        res = self.result
        results: list[dict[str, Any]] = []
        if not self.cancel.cancelled:
            await self._phase("graph verdicts")
            with profiling.activity("graph verdicts (kfg re-tests)"):
                verdicts = await kfg.graph_verdicts(self.crawler, parallel=self.test_workers(),
                                                    stop_by=self._graph_stop_by(results))
            for r in verdicts:
                results.append(r)
                await self.emit("workflow_result", r)
        graph.workflows = [GraphWorkflow(id=r["workflow"]["id"], name=r["workflow"]["name"], state=r["workflow"]["state"],
                                         verdict=r["verdict"], run_id=r["run_id"]) for r in results]
        await self._phase("impact")
        res["impact"] = compute_impact(graph, results, self.crawler.snapshots)
        if self.opt.fixes and not self.cancel.cancelled and any(r["confirmed"] for r in results):
            await self._phase("fixes")
            from accesspath.scan.fixes import fixes_for

            with profiling.activity("fixes"):
                res["fixes"] = await fixes_for(self.crawler, results, repo=self.repo, client=self.client, emit=self.emit,
                                               cancel=self.cancel)
        from accesspath.explore.coverage import assess, function_status
        from accesspath.explore.journey import build_journey

        clean = [{k: v for k, v in r.items() if not k.startswith("_")} for r in results]
        res["graph"] = graph.model_dump()
        res["workflows"] = clean
        res["untested"] = []
        res["cost"] = self.client.ledger.summary()
        res["escalations"] = escalation_tracker(self).summary()
        res["llm_calls"] = self.client.ledger.call_log()
        res["duration_s"] = round(time.monotonic() - t0, 2)
        res["journey"] = build_journey(graph, clean, {}, [])
        budget = {"states": len(graph.states), "state_ceiling": self.opt.max_states,
                  "crawl_s": graph.stats.get("crawl_s"), "crawl_ceiling_s": self.opt.crawl_time_budget_s,
                  "workflow_ceiling": 0, "cost_usd": round(float(res["cost"].get("cost_usd") or 0.0), 6),
                  "cost_ceiling_usd": self.opt.cost_ceiling_usd,
                  "ceilings_hit": [n for n, on in (("states", len(graph.states) >= self.opt.max_states),
                                                   ("crawl time", float(graph.stats.get("crawl_s") or 0) >= self.opt.crawl_time_budget_s)) if on]}
        res["page_status"] = function_status(res["graph"], clean, annotate=True)
        res["coverage"] = assess(res["graph"], clean, untested=[], budget=budget, not_proposed=[], outcome_variants=None)
        res["summary"] = {
            "states": len(graph.states), "edges": len(graph.edges), "workflows": 0, "navigation_tasks": 0,
            "pages_blocked": len([n for n in res["journey"]["nodes"] if n["kind"] == "page" and n["status"] == "blocked"]),
            "barriers_confirmed": len([r for r in results if r["confirmed"]]),
            "controls_checked": len(results),
            "fixes_verified": len([f for f in res.get("fixes") or [] if f.get("verified")]),
            "repairs_verified": 0, "source_repairs_verified": 0,
            "cost_usd": res["cost"]["cost_usd"], "llm_calls": res["cost"]["calls"], "duration_s": res["duration_s"],
            "cancelled": self.cancel.cancelled, "mode": "quick",
        }
        await self._phase("done")
        return res


async def run_exploration(exploration_id: str, start_url: str, client: LLMClient, options: ExploreOptions | None = None,
                          emit: Emit | None = None, cancel: CancelToken | None = None, save_run: SaveRun | None = None) -> dict[str, Any]:
    pipeline = ExplorationPipeline(exploration_id, start_url, client, options, emit, cancel, save_run)
    client.on_call = pipeline.on_llm_call
    return await pipeline.run()


__all__ = ["ExploreOptions", "ExplorationPipeline", "run_exploration"]
