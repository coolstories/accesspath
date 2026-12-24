"""Runs one differential test: the same task in two isolated sessions, then analysis.

The orchestrator wires components together and is the only place that holds both a page
and an agent. It hands the agent a gateway and an observer, and keeps the evaluator, the
verifier and any evaluator probes for itself.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from accesspath import profiling
from accesspath.targeting import norm
from accesspath.deadline import Stalled, bounded
from accesspath.agents.base import AgentContext, BaseAgent
from accesspath.agents.keyboard import KeyboardAgent
from accesspath.agents.standard import StandardAgent
from accesspath.analysis.differential import analyze
from accesspath.analysis.retest import _outcome
from accesspath.browser.executor import ActionExecutor, ActionGateway, CancelToken, RunCancelled
from accesspath.browser.observer import Observer
from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, STANDARD_POLICY
from accesspath.browser.session import current_provider, get_browser_manager, origin_of
from accesspath.config import get_settings
from accesspath.evaluator.instrument import Evaluator
from accesspath.models import (
    AgentMode,
    CompletionCondition,
    DifferentialReport,
    RunStatus,
    RunTrace,
    StepResult,
    TaskDefinition,
    TaskStep,
)
from accesspath.verify.verifier import event_condition, milestone_satisfied, verify
from accesspath.browser.pacing import paced_goto

Emit = Callable[[str, dict[str, Any]], Awaitable[None]]

BARRIER_KINDS = {"unreachable", "trap", "no_effect", "value_not_set", "obstructed"}


def new_run_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]


def with_query(url: str, **params: str) -> str:
    parts = urlsplit(url)
    q = dict(parse_qsl(parts.query))
    q.update(params)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(q), parts.fragment))


def state_url_for(task: TaskDefinition, token: str) -> str | None:
    """Server-state endpoint for local benchmark targets only."""
    settings = get_settings()
    try:
        if origin_of(task.start_url) == origin_of(settings.bench_origin + "/"):
            return f"{settings.bench_origin}/sites/api/state/{token}"
    except Exception:
        return None
    return None


def _agent_label(task: Any, mode: AgentMode, *_a: Any, token_suffix: str | None = None, **_k: Any) -> str:
    return f"agent run: {token_suffix or getattr(mode, 'value', mode)}"


@profiling.timed(_agent_label)
async def run_agent(
    task: TaskDefinition,
    mode: AgentMode,
    *,
    run_id: str,
    artifacts_dir: Path | None,
    cancel: CancelToken,
    emit: Emit | None = None,
    screenshots: str = "steps",
    axe: bool = True,
    evaluator_probes: list[str] | None = None,
    start_query: dict[str, str] | None = None,
    init_scripts: list[str] | None = None,
    driver: Callable[..., Awaitable[None]] | None = None,
    token_suffix: str | None = None,
    agent_extra: dict[str, Any] | None = None,
) -> RunTrace:
    """Run one agent on `task` in an isolated context and verify the outcome.

    `driver` (optional) replaces the fixed step list: it is awaited as driver(agent, page, observer, log) and decides
    the steps one at a time (the AI operator's rehearsal). Everything else, including policies and verification,
    is the same."""
    manager = get_browser_manager()
    token = f"{run_id}-{token_suffix or mode.value}"
    # A live site gets its own URL unchanged (the run token only identifies runs to the benchmark's state endpoint).
    url = task.start_url if get_settings().live and state_url_for(task, token) is None else \
        with_query(task.start_url, run=token, **(start_query or {}))
    trace = RunTrace(run_id=run_id, mode=mode, task_id=task.id, start_url=task.start_url)
    t0 = time.monotonic()
    deadline = t0 + task.max_duration_s
    allowed = {origin_of(task.start_url)} | {origin_of(o + "/") for o in task.allowed_origins}

    async def _emit(kind: str, data: dict[str, Any]) -> None:
        if emit is not None:
            await emit(kind, {"mode": mode.value, **data})

    from accesspath import live as live_view

    async with live_view.paired(run_id, manager.isolated_context(
            allowed, task.allowed_path_prefix, init_scripts=init_scripts,
            lane=f"task run: {'keyboard' if mode == AgentMode.KEYBOARD else 'mouse'} agent")) as (context, page, log):
        # Navigation with one bounded retry for transient server errors.
        nav_error = None
        resp = None
        for attempt in (1, 2):
            try:
                if attempt == 1:
                    resp = await paced_goto(page, url, wait_until="load", timeout=15000)
                else:
                    # A real page whose third-party assets (frames, trackers) never finish loading: the second try
                    # waits for the document itself, then gives the page a moment to run its scripts.
                    resp = await paced_goto(page, url, wait_until="domcontentloaded", timeout=30000)
                    await asyncio.sleep(1.5)
                if resp is not None and resp.status >= 500:
                    nav_error = f"HTTP {resp.status} loading start URL"
                    if attempt == 1:
                        await _emit("note", {"text": f"{nav_error}; retrying once"})
                        await asyncio.sleep(0.5)
                        continue
                elif resp is not None and resp.status >= 400:
                    nav_error = f"HTTP {resp.status} loading start URL"
                else:
                    nav_error = None
                break
            except Exception as exc:
                nav_error = f"navigation failed: {str(exc).splitlines()[0][:200]}"
                if attempt == 1:
                    await _emit("note", {"text": f"{nav_error}; retrying once (waiting for the document only)"})
                    await asyncio.sleep(1.0)
                    continue
        if nav_error:
            trace.status = RunStatus.APP_FAILURE
            trace.status_reason = nav_error
            if get_settings().live:
                # A bot-protection interstitial instead of the site: tagged, so it is never read as a site failure.
                try:
                    from accesspath.browser.botwall import bot_challenge

                    status = resp.status if resp is not None else None
                    marker = bot_challenge(await page.title(), await page.inner_text("body", timeout=3000), status)
                    if marker:
                        trace.status_reason = f"bot protection: {marker} ({nav_error})"
                except Exception:
                    pass
            trace.duration_s = round(time.monotonic() - t0, 3)
            trace.blocked_requests, trace.page_errors = log.blocked, log.page_errors
            await _emit("agent_finished", {"status": trace.status.value, "reason": trace.status_reason})
            return trace
        try:
            await page.wait_for_load_state("networkidle", timeout=3000)
        except Exception:
            pass

        observer = Observer(page, task.visual_labels)
        start_text: str | None = None
        learning = task.completion is None or task.completion.is_empty()
        loaded_url = page.url  # the start page as loaded (an outcome-learning run compares the final page with it)
        start_lines: str | None = None
        start_tips: list[dict[str, Any]] = []
        if learning:
            try:
                start_lines = await bounded(observer.visible_lines(20000), POST_RUN_READ_S)
                start_tips = await bounded(page.evaluate(TIPS_JS), POST_RUN_READ_S) or []
            except Exception:
                start_lines = None
        if task.completion is not None and task.completion.text_more:
            try:  # the page as the task found it: a state outcome is judged against it
                start_text = await bounded(observer.visible_text(20000), POST_RUN_READ_S)
            except Exception:
                start_text = None
        if get_settings().live:
            observer.outcome_count = lambda: len(log.outcomes())
        observer.event_count = lambda: len(log.events)
        evaluator = Evaluator(page, context)
        policy = STANDARD_POLICY if mode == AgentMode.STANDARD else KEYBOARD_ONLY_POLICY
        if current_provider() != "local":
            # A remote browser: every key press and every read is a network round trip (live audits on Notte: 137 ms
            # a Tab press and focus read, against 8 ms locally), so the limits set for a local browser cut the same
            # work short (a Tab sweep of a 157-stop page). The run's limits are scaled by the measured round trip,
            # and its clock starts once the remote page is loaded (not while it waited for a remote session).
            scale, rtt_ms = await remote_time_scale(page)
            trace.time_scale = scale
            deadline = time.monotonic() + task.max_duration_s * scale
            await _emit("note", {"text": f"remote browser: {rtt_ms:.0f} ms a round trip; time limits x{scale:.2f}"})
        else:
            scale = 1.0

        async def on_action(rec: Any) -> None:
            await _emit("action", {"seq": rec.seq, "t": rec.t, "action": rec.action, "focus": rec.focus_after, "focus_label": rec.focus_label,
                                   "step_index": rec.step_index})

        executor = ActionExecutor(page, policy, trace, cancel=cancel, deadline=deadline, t0=t0,
                                  on_action=on_action, focus_probe=observer.focus_info,
                                  on_input=log.mark_input)
        gateway = ActionGateway(executor)

        if mode == AgentMode.STANDARD and axe:
            trace.axe_states.append({"state": "initial", "step_index": None, **await _axe_with_probes(evaluator, evaluator_probes)})

        form_before: dict[str, dict[str, str]] = {}
        text_before: dict[str, Any] = {}
        try:
            form_before["state"] = await observer.form_state()
        except Exception:
            form_before["state"] = {}
        try:
            text_before["lines"] = _lines(await observer.visible_lines(6000))
            text_before["sig"] = await observer.signature()
        except Exception:
            text_before["lines"] = set()

        failure_snaps: dict[str, dict[str, Any]] = {}

        async def on_failure(exc: Any) -> None:
            ev = exc.evidence or {}
            el = ev.get("visible_candidate") or ev.get("element") or ev.get("control") or {}
            fp = el.get("fp") if isinstance(el, dict) else None
            if fp and fp not in failure_snaps:
                failure_snaps[fp] = {"element": await evaluator.element_evidence(fp), "listeners": await evaluator.listeners(fp)}

        async def post_step(index: int, step: TaskStep, result: StepResult) -> None:
            if failure_snaps:
                result.evidence["_at_failure"] = dict(failure_snaps)
                failure_snaps.clear()
            await _collect_evidence(evaluator, observer, mode, step, result, evaluator_probes)
            result.evidence.pop("_at_failure", None)
            try:
                now = await observer.form_state()
            except Exception:
                now = None
            if now is not None:
                if mode == AgentMode.STANDARD and result.status == "ok":
                    # What this step changed, as perceivable holders and values (the input of the equivalence search).
                    result.evidence["delta"] = form_delta(form_before.get("state") or {}, now)
                # Every holder this step changed, hidden ones included (both agents): where the two users' form states
                # first part ways localises a task that the keyboard user "finished" without the same outcome.
                result.evidence["state_change"] = state_change(form_before.get("state") or {}, now)
                form_before["state"] = now
            # Which parts of the page this step changed (focus excluded): a step that changed nothing but focus for
            # the mouse user cannot show that the keyboard user's "no effect" is a barrier.
            try:
                sig_now = await observer.signature()
                prev = text_before.get("sig") or {}
                if prev:
                    result.evidence["page_change"] = [k for k in ("url", "text_hash", "state_hash", "dialogs", "nodes", "look_hash")
                                                      if prev.get(k) != sig_now.get(k)]
                text_before["sig"] = sig_now
            except Exception:
                pass
            # Text the page showed after this step that it did not show before (a refusal names what is missing).
            try:
                lines = _lines(await observer.visible_lines(6000))
                result.evidence["new_text"] = [x for x in lines if x not in text_before.get("lines", set())][:8]
                text_before["lines"] = lines
            except Exception:
                pass
            if result.status != "ok":
                # What the agent could perceive when the step failed (input for AI failure investigation).
                try:
                    result.evidence["page_controls"] = _compact_controls(await observer.candidates())
                except Exception:
                    pass
            if mode == AgentMode.STANDARD and axe and result.status == "ok":
                trace.axe_states.append({"state": f"after step {index + 1}", "step_index": index,
                                         **await _axe_with_probes(evaluator, evaluator_probes)})

        frames_dir = artifacts_dir if artifacts_dir is not None else None
        ctx = AgentContext(
            gateway=gateway,
            observer=observer,
            trace=trace,
            begin_step=executor.begin_step,
            now=executor.now,
            frames_dir=frames_dir,
            deadline=deadline,
            screenshots=screenshots,
            post_step=post_step,
            on_failure=on_failure,
            emit=_emit,
            step_timeout_s=STEP_TIMEOUT_S * scale,
            extend_budget_s=(KB_EXTEND_BUDGET_S * scale) if mode == AgentMode.KEYBOARD else 0.0,
            extra=dict(agent_extra or {}),
        )
        agent: BaseAgent = StandardAgent(ctx) if mode == AgentMode.STANDARD else KeyboardAgent(ctx)
        await _emit("agent_started", {"url": url, "policy": policy.name})
        cancelled = False
        timed_out = False

        async def _body() -> None:
            await agent.frame("Initial state")
            if driver is not None:
                await driver(agent, page, observer, log)
            else:
                await agent.run(task)

        # Watchdog: the agents check the deadline between steps, but a page call that never returns (a script that
        # never settles, a busy page) would hold the run, and the whole exploration, forever. The run is stopped a
        # grace period after its own deadline and recorded as timed out (inconclusive, never a barrier).
        limit = max(30.0, deadline - time.monotonic()) + RUN_GRACE_S + ctx.extend_budget_s
        try:
            await bounded(_body(), limit)
        except RunCancelled:
            cancelled = True
        except Stalled:
            timed_out = True
            trace.status_reason = (f"watchdog: the run had not finished {round(limit)} s after the agent started (its "
                                   f"{task.max_duration_s} s limit plus {RUN_GRACE_S:.0f} s grace); a page call did not return")
        except Exception as exc:  # unexpected engine error: record, never hide
            trace.status_reason = f"engine error: {exc.__class__.__name__}: {str(exc)[:300]}"
            for s in trace.steps:
                if s.status == "failed" and not s.failure_kind:
                    s.failure_kind = "error"
        trace.final_url = page.url
        try:
            trace.final_controls = _compact_controls(await bounded(observer.candidates(), POST_RUN_READ_S))
        except Exception:
            pass
        try:
            text = await bounded(observer.visible_text(20000), POST_RUN_READ_S)
        except Exception:
            text = ""
        if task.completion is not None and task.completion.submission:
            await asyncio.sleep(0.3)  # let an in-flight submission response arrive
        # A live submission is the task's outcome only when the plan's last step caused it (not an earlier step's
        # side effect, a consent click or a background call before the task began).
        last = next((st for st in trace.steps if st.index == len(task.steps) - 1), None)
        # A driver that records its own final step (the AI keyboard user: its last Enter or Space) may also close it:
        # a request held after the next key it pressed was set off by that key, not by the final activation. Scripted
        # runs never set this, so their rule is unchanged.
        window_end = last.evidence.get("outcome_window_end") if last is not None and driver is not None else None
        for sub in log.submissions:
            t_sub = sub.pop("t", None)
            if sub.get("intercepted"):
                sub["after_final_step"] = bool(last is not None and t_sub is not None
                                               and t_sub - t0 >= last.started_t - 0.05
                                               and (window_end is None or t_sub - t0 <= window_end))
        if learning:
            # Read twice, a moment apart: a line still on its way out (a closing menu's links mid-transition) is not
            # what the steps left on the page (Phase 8c: "close the menu" learned the menu's own 'About' link).
            try:
                first = text_lines(await bounded(observer.visible_lines(20000), POST_RUN_READ_S))
                await asyncio.sleep(1.5)
                second = text_lines(await bounded(observer.visible_lines(20000), POST_RUN_READ_S))
                kept = set(first)
                final = [ln for ln in second if ln in kept]
            except Exception:
                final = []
            try:
                final_tips = await bounded(page.evaluate(TIPS_JS), POST_RUN_READ_S) or []
            except Exception:
                final_tips = []
            trace.observed = {"start_lines": text_lines(start_lines or ""), "final_lines": final,
                              "start_url": loaded_url, "start_tips": start_tips, "final_tips": final_tips,
                              "events": list(log.events)}
        completion = task.completion
        if completion is not None and completion.shown_in and completion.text_present:
            # The tooltip shown, in whatever words this input method gets, is the outcome.
            try:
                tip = await bounded(page.evaluate(TIP_TEXT_JS, completion.shown_in), POST_RUN_READ_S)
            except Exception:
                tip = None
            if tip and norm(tip) in norm(text):
                completion = completion.model_copy(update={"text_present": tip[:300]})
        native_tip = None
        if completion is not None and completion.native_title and completion.text_present:
            try:
                native_tip = await bounded(page.evaluate(NATIVE_TIP_JS, completion.native_title), POST_RUN_READ_S)
            except Exception:
                native_tip = None
            if native_tip and norm(completion.text_present) in norm(native_tip):
                text = text + "\n" + native_tip  # the browser's tooltip, shown while the pointer rests on the element
            else:
                native_tip = None
        trace.verification = await verify(completion, page_text=text, final_url=page.url,
                                          state_url=state_url_for(task, token), submissions=log.submissions,
                                          start_text=start_text, events=list(log.events))
        if completion is not None and completion.native_title:
            trace.verification.checks.append({
                "kind": "native_title", "passed": bool(native_tip), "element": completion.native_title,
                "note": ("the pointer rests on the element: the browser shows its title as a tooltip" if native_tip else
                         "the pointer is not on the element: a title tooltip is not shown (only the page's own rendering "
                         "of the text counts)")})
        trace.submissions = list(log.submissions)
        trace.blocked_requests = log.blocked
        trace.console_errors = log.console_errors
        trace.page_errors = log.page_errors
        trace.http_errors = log.http_errors
        trace.duration_s = round(time.monotonic() - t0, 3)
        _decide_status(trace, task, cancelled)
        if get_settings().live and not cancelled:
            # A run that ends on a bot-protection interstitial measured the protection, not the site: an application
            # failure tagged "bot protection" (the differential never reads it as a barrier).
            from accesspath.browser.botwall import bot_challenge

            try:
                title = await bounded(page.title(), 5)
            except Exception:
                title = ""
            marker = bot_challenge(title, text)
            if marker:
                trace.status = RunStatus.APP_FAILURE
                trace.status_reason = f"bot protection: {marker} at {page.url[:120]}"
        if timed_out and trace.status != RunStatus.COMPLETED:
            trace.status = RunStatus.TIMEOUT
            trace.status_reason = trace.status_reason if "watchdog" in (trace.status_reason or "") else \
                "watchdog: the run did not finish in time; " + (trace.status_reason or "")
        await _emit("agent_finished", {"status": trace.status.value, "reason": trace.status_reason,
                                       "duration_s": trace.duration_s})
    return trace


RUN_GRACE_S = 90.0  # how long past its own deadline a run may stay busy before the watchdog stops it
# Seconds a keyboard run may add to its limits while its Tab sweeps are still progressing (a 150-stop page needs about
# five sweeps to show a control is unreachable both ways and after Escape; a fixed step limit cut that proof short and the
# result was dropped as a timeout). The watchdog's limit grows by the same budget.
KB_EXTEND_BUDGET_S = 150.0
STEP_TIMEOUT_S = AgentContext.step_timeout_s  # one step's limit with a local browser
# Remote time scale: 1 + round trip / REMOTE_RTT_REF_MS, at most REMOTE_SCALE_MAX. A key press with its focus read is
# about three round trips; at the 30-45 ms measured from the cloud deployment to Notte this gives the cap.
REMOTE_RTT_REF_MS = 20.0
REMOTE_SCALE_MAX = 3.0


async def remote_time_scale(page: Any) -> tuple[float, float]:
    """(scale for the run's time limits, median round trip in ms) of a remote page: three trivial page calls."""
    samples: list[float] = []
    for _ in range(3):
        t = time.monotonic()
        try:
            await bounded(page.evaluate("0"), 10.0)
        except Exception:
            return REMOTE_SCALE_MAX, 10000.0  # a page that does not answer a trivial call: the slowest case
        samples.append((time.monotonic() - t) * 1000.0)
    rtt = sorted(samples)[1]
    return min(REMOTE_SCALE_MAX, 1.0 + rtt / REMOTE_RTT_REF_MS), rtt
POST_RUN_READ_S = 20.0  # bound on each read of the page after the run (final controls, final text)


def _lines(text: str) -> set[str]:
    return {x.strip()[:200] for x in (text or "").split("\n") if x.strip()}


def state_change(before: dict[str, str], after: dict[str, str], limit: int = 30) -> dict[str, str]:
    """Form holders (hidden inputs included) whose value differs after a step, with their new value."""
    keys = [k for k in dict.fromkeys(list(after) + list(before)) if before.get(k) != after.get(k)]
    return {k[:120]: str(after.get(k, ""))[:120] for k in keys[:limit]}


def form_delta(before: dict[str, str], after: dict[str, str]) -> list[dict[str, str]]:
    """Holders whose value a step changed (hidden inputs excluded: a keyboard user cannot set them directly)."""
    out = []
    for key, value in after.items():
        kind, _, label = key.partition(":")
        if kind == "hidden" or before.get(key) == value or not label:
            continue
        if kind == "check" and before.get(key) is None and value == "false":
            continue  # a checkbox that appeared unchecked: nothing was set
        out.append({"kind": kind, "label": label, "value": value})
    return out[:6]


def _compact_controls(cands: list[Any], limit: int = 80) -> list[dict[str, Any]]:
    out = []
    for c in cands:
        if not c.visible or not (c.interactive or c.tag == "label"):
            continue
        label = (c.name or c.label_text or c.text or c.visual_label or c.placeholder or "").strip()
        if not label:
            continue
        out.append({"role": c.role or c.tag, "label": label[:80], "value": (c.value or "")[:60],
                    "in_dialog": bool(c.in_dialog), "expanded": c.expanded, "pointer_only": bool(c.pointer_only),
                    "drag": bool((getattr(c, "evidence", None) or {}).get("drag"))})
        if len(out) >= limit:
            break
    return out


async def _axe_with_probes(evaluator: Evaluator, probes: list[str] | None) -> dict[str, Any]:
    res = await evaluator.run_axe()
    if probes:
        hits: dict[str, list[str]] = {}
        for probe in probes:
            rules = []
            for v in res.get("violations", []):
                selectors = [t for n in v.get("nodes", []) for t in n.get("target", []) if isinstance(t, str)]
                if selectors and await evaluator.axe_node_matches(selectors, probe):
                    rules.append(v["id"])
            hits[probe] = rules
        res["probe_hits"] = hits
    return res


async def _collect_evidence(evaluator: Evaluator, observer: Observer, mode: AgentMode, step: TaskStep,
                            result: StepResult, probes: list[str] | None) -> None:
    ev: dict[str, Any] = {}
    fp = None
    if result.target is not None:
        fp = result.target.fp
    elif result.evidence.get("element"):
        fp = result.evidence["element"].get("fp")
    elif result.evidence.get("control"):
        fp = result.evidence["control"].get("fp")
    elif result.evidence.get("visible_candidate"):
        fp = result.evidence["visible_candidate"].get("fp")
    if fp:
        state = await evaluator.element_state(fp)
        result.milestone_verified = milestone_satisfied(step, state) if result.status == "ok" else None
        if result.status != "ok" or mode == AgentMode.STANDARD or step.action in {"activate", "check", "choose"}:
            ev["element"] = await evaluator.element_evidence(fp)
            ev["listeners"] = await evaluator.listeners(fp)
            early = (result.evidence.get("_at_failure") or {}).get(fp)
            if early and (not ev["element"].get("exists") or (not ev["element"].get("visible", True)
                                                             and early["element"].get("visible", True))):
                # Gone by now (the agent's recovery closed what showed it): the evidence taken when it failed stands.
                ev["element"], ev["listeners"] = early["element"], early["listeners"]
                ev["element_taken_at_failure"] = True
        if probes:
            ev["probe_overlap"] = {p: await evaluator.axe_node_matches([fp], p) for p in probes}
    if mode == AgentMode.KEYBOARD:
        pt = await evaluator.positive_tabindex()
        if pt:
            ev["positive_tabindex"] = pt
        if result.failure_kind in {"trap", "obstructed"}:
            region = set(result.evidence.get("trap_region", []))
            if not region:
                for sw in result.sweeps:
                    if not sw.includes_body:
                        region.update(sw.cycle)
            inventory = await evaluator.tabbable_inventory()
            ev["tabbable_count"] = len(inventory)
            ev["trap_outside_tabbables"] = len([i for i in inventory if i.get("fp") not in region])
            dialogs = await observer.dialogs()
            in_dialog = [bool((await evaluator.element_state(fp_)).get("in_dialog")) for fp_ in region if fp_ != "BODY"]
            ev["trap_in_modal"] = any(d.get("modal") for d in dialogs) and bool(in_dialog) and all(in_dialog)
            if probes:
                # Scoring only (benchmark): for a trap the reported element is the region focus is confined to.
                # For an obstruction it is the overlay the confined region sits in.
                located = [fp_ for fp_ in region if fp_ != "BODY"]
                if result.failure_kind == "obstructed":
                    located += [d["fp"] for d in dialogs if d.get("fp")]
                ev["probe_overlap"] = {p: any([await evaluator.axe_node_matches([fp_], p) for fp_ in located]) for p in probes}
    if ev:
        result.evidence["evaluator"] = ev


def _decide_status(trace: RunTrace, task: TaskDefinition, cancelled: bool) -> None:
    if cancelled:
        trace.status = RunStatus.CANCELLED
        trace.status_reason = "cancelled by user"
        return
    failed = next((s for s in trace.steps if s.status == "failed"), None)
    ver = trace.verification
    server_errors = [e for e in trace.http_errors if e.startswith("5")]
    if failed is None and trace.steps and all(s.status == "ok" for s in trace.steps):
        if ver and ver.verified is True:
            trace.status, trace.status_reason = RunStatus.COMPLETED, ver.message
        elif ver is None or ver.verified is None:
            trace.status, trace.status_reason = RunStatus.UNVERIFIED, "steps finished; no independent completion check"
        elif server_errors:
            trace.status, trace.status_reason = RunStatus.APP_FAILURE, f"server errors: {server_errors[:3]}"
        else:
            trace.status, trace.status_reason = RunStatus.AMBIGUOUS, f"all steps finished but {ver.message}"
        return
    if failed is None:
        trace.status = RunStatus.AGENT_FAILURE
        trace.status_reason = trace.status_reason or "agent stopped before completing the steps"
        return
    if server_errors:
        trace.status, trace.status_reason = RunStatus.APP_FAILURE, f"server errors: {server_errors[:3]}"
    elif failed.failure_kind == "timeout":
        trace.status, trace.status_reason = RunStatus.TIMEOUT, failed.message
    elif failed.failure_kind in BARRIER_KINDS:
        trace.status, trace.status_reason = RunStatus.BLOCKED, f"step {failed.index + 1}: {failed.message}"
    else:
        trace.status = RunStatus.AGENT_FAILURE
        trace.status_reason = f"step {failed.index + 1}: {failed.failure_kind}: {failed.message}"


TIPS_JS = None  # set below (needs scripts.wrap)
TIP_TEXT_JS = None
NATIVE_TIP_JS = None


def _tip_scripts() -> None:
    global TIPS_JS, TIP_TEXT_JS, NATIVE_TIP_JS
    from accesspath.browser.scripts import wrap

    # Tooltip-like elements: role=tooltip, or an element a control names by id in aria-describedby/aria-labelledby
    # (not the control itself). Each with its fingerprint, whether it is shown, and its text.
    TIPS_JS = wrap("""
      const ids = new Set();
      for (const el of document.querySelectorAll('[aria-describedby],[aria-labelledby]')) {
        for (const a of ['aria-describedby', 'aria-labelledby'])
          for (const id of (el.getAttribute(a) || '').split(/\\s+/)) if (id && el.id !== id) ids.add(id);
      }
      const out = [], seen = new Set();
      const add = (el) => { if (!el || seen.has(el) || out.length >= 60) return; seen.add(el);
        out.push({fp: __AP.fp(el), visible: __AP.isVisible(el), text: (el.innerText || el.textContent || '').trim().slice(0, 300)}); };
      document.querySelectorAll('[role=tooltip]').forEach(add);
      ids.forEach((id) => add(document.getElementById(id)));
      return out;""")
    TIP_TEXT_JS = wrap("""
      const el = __AP.byFp(arg);
      if (!el || !__AP.isVisible(el)) return null;
      const t = (el.innerText || el.textContent || '').trim();
      return t ? t.slice(0, 300) : null;""")
    # A native title tooltip (Phase 8f): the element's title, when the pointer rests on it (:hover). The browser shows a
    # title as a tooltip on mouse hover only; it is browser UI, not in the page, so this is the evidence it is shown.
    NATIVE_TIP_JS = wrap("""
      const el = __AP.byFp(arg);
      if (!el || !__AP.isVisible(el)) return null;
      const t = (el.getAttribute('title') || '').trim();
      return t && el.matches(':hover') ? t.slice(0, 300) : null;""")


def text_lines(text: str) -> list[str]:
    """Visible text as lines a person reads (2-120 characters), at most 600."""
    out = [" ".join(ln.split()) for ln in (text or "").splitlines()]
    return [ln for ln in out if 2 <= len(ln) <= 120][:600]


def _page_key(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}{parts.path.rstrip('/') or '/'}" + (f"?{parts.query}" if parts.query else "")


@profiling.timed("learn outcome (mouse run + idle control)")
async def learn_outcome(task: TaskDefinition, *, run_id: str, artifacts_dir: Path | None, cancel: CancelToken,
                        emit: Emit | None = None, init_scripts: list[str] | None = None) -> tuple[dict[str, Any] | None, str]:
    """Phase 8: the outcome of a task that has none, taken from what the mouse user's steps did on the real page.

    One mouse-only run with no completion condition. Its outcome, in order: a write the page sent (held by the live
    guard) after the last step; a different page (path or query: a search); a new line of text (or a line now shown
    more often). A text line must not appear on the untouched page after the same time (idle control): banners,
    clocks and rotating content never become an outcome. Nothing observable: no outcome (the task stays unverified).
    The caller then runs the whole differential test against it, so the mouse side has to reproduce it."""
    probe = task.model_copy(update={"completion": CompletionCondition()})
    std = await run_agent(probe, AgentMode.STANDARD, run_id=run_id, artifacts_dir=artifacts_dir, cancel=cancel, emit=emit,
                          screenshots="none", axe=False, init_scripts=init_scripts, token_suffix="learn",
                          agent_extra={"frame_prefix": "learn"})
    done = [s for s in std.steps if s.status == "ok"]
    if len(done) < len(task.steps) or any(s.status == "failed" for s in std.steps):
        return None, f"the mouse run did not finish the steps ({std.status_reason or std.status.value})"
    if any(sub.get("after_final_step") or not sub.get("intercepted") for sub in std.submissions):
        return {"submission": True}, "the page sent its form after the last step"
    if _page_key(std.final_url) != _page_key((std.observed or {}).get("start_url") or task.start_url):
        parts = urlsplit(std.final_url)
        return {"path": parts.path + (f"?{parts.query}" if parts.query else "")}, f"the steps lead to {parts.path[:80]}"
    # The elements the mouse user's steps acted on: the plan is pinned to them (as anchors, which only break ties
    # between equally good matches), so the keyboard run works on the same control (Phase 8: WET's page has three
    # tab sets with an "Example 2" tab each; the mouse run used one and the keyboard run another).
    anchors = {s.index: s.target.fp for s in std.steps if s.target is not None and s.target.fp
               and s.index < len(task.steps) and not task.steps[s.index].anchor}
    got, why = await _learned(task, std, init_scripts)
    if got is not None and anchors:
        got["anchors"] = anchors
    return got, why


async def _learned(task: TaskDefinition, std: RunTrace, init_scripts: list[str] | None) -> tuple[dict[str, Any] | None, str]:
    obs = std.observed or {}
    before, after = obs.get("start_lines") or [], obs.get("final_lines") or []
    fresh = [ln for ln in dict.fromkeys(after) if ln not in before and _wordy(ln)]
    more = [ln for ln in dict.fromkeys(after) if ln in before and after.count(ln) > before.count(ln) and _wordy(ln)]
    if not fresh and not more:
        ev = event_condition(obs.get("events") or [])
        if ev:
            return {"event": ev}, f"the steps {'opened a window' if ev.startswith('window') else 'showed a message dialog'}"
        return None, "the mouse user's steps changed nothing observable on the page"
    # Idle control: the same page, untouched, read at load and again after as long as the run took. A line it shows
    # anyway, or one like a line that changes by itself (a clock, a rotating banner: compared without digits), is not
    # the task's outcome.
    manager = get_browser_manager()
    allowed = {origin_of(task.start_url)} | {origin_of(o + "/") for o in task.allowed_origins}
    try:
        async with manager.isolated_context(allowed, task.allowed_path_prefix, read_only=True,
                                            init_scripts=init_scripts, lane="task run: idle control") as (_c, page, _l):
            await paced_goto(page, task.start_url, wait_until="load", timeout=20000)
            obs_idle = Observer(page, {})
            idle0 = text_lines(await bounded(obs_idle.visible_lines(20000), POST_RUN_READ_S))
            await asyncio.sleep(min(15.0, max(2.0, std.duration_s)))
            idle1 = text_lines(await bounded(obs_idle.visible_lines(20000), POST_RUN_READ_S))
    except Exception as exc:  # noqa: BLE001 - no idle control, no outcome
        return None, f"idle control failed ({exc.__class__.__name__})"
    moving = {_digitless(ln) for ln in set(idle0) ^ set(idle1)}
    for ln in fresh:
        if ln not in idle1 and ln not in idle0 and _digitless(ln) not in moving:
            got: dict[str, Any] = {"text": ln}
            shown0 = {t.get("fp") for t in obs.get("start_tips") or [] if t.get("visible")}
            tip = next((t for t in obs.get("final_tips") or [] if t.get("visible") and t.get("fp") not in shown0
                        and norm(ln) in norm(t.get("text") or "")), None)
            if tip is not None:
                got["shown_in"] = tip["fp"]
                return got, f"the steps show '{ln[:60]}' (in a tooltip)"
            return got, f"the steps show '{ln[:60]}'"
    for ln in more:
        if idle1.count(ln) < after.count(ln) and _digitless(ln) not in moving:
            return {"more": ln}, f"the steps show '{ln[:60]}' once more"
    return None, "every change the steps made also happens without them (not the task's outcome)"


def _wordy(line: str) -> bool:
    return len(line) >= 4 and any(ch.isalpha() for ch in line)


def _digitless(line: str) -> str:
    return "".join(ch for ch in line if not ch.isdigit())


async def run_differential(
    task: TaskDefinition,
    *,
    run_id: str | None = None,
    variant: str | None = None,
    scenario_id: str | None = None,
    emit: Emit | None = None,
    cancel: CancelToken | None = None,
    screenshots: str = "steps",
    axe: bool = True,
    evaluator_probes: list[str] | None = None,
    artifacts_root: Path | None = None,
    execution_mode: str | None = None,
    init_scripts: list[str] | None = None,
    equivalence: bool = True,
) -> DifferentialReport:
    run_id = run_id or new_run_id()
    cancel = cancel or CancelToken()
    root = artifacts_root if artifacts_root is not None else get_settings().artifacts_dir
    artifacts_dir = root / run_id if screenshots != "none" else None
    started = time.monotonic()
    if emit:
        await emit("run_started", {"run_id": run_id, "task": task.id, "variant": variant})
    std, kb = await asyncio.gather(
        run_agent(task, AgentMode.STANDARD, run_id=run_id, artifacts_dir=artifacts_dir, cancel=cancel, emit=emit,
                  screenshots=screenshots, axe=axe, evaluator_probes=evaluator_probes, init_scripts=init_scripts),
        run_agent(task, AgentMode.KEYBOARD, run_id=run_id, artifacts_dir=artifacts_dir, cancel=cancel, emit=emit,
                  screenshots=screenshots, axe=False, evaluator_probes=evaluator_probes, init_scripts=init_scripts),
    )
    verdict, reason, milestones, first_div, findings = analyze(task, std, kb)
    equivalent: dict[str, Any] | None = None
    eq_attempt: dict[str, Any] | None = None
    if equivalence and verdict == "barrier_confirmed" and not cancel.cancelled:
        res = await _equivalence_rerun(task, std, kb, run_id=run_id, artifacts_dir=artifacts_dir, cancel=cancel, emit=emit,
                                       screenshots=screenshots, evaluator_probes=evaluator_probes, init_scripts=init_scripts)
        if res is not None:
            eq_attempt = res["attempt"]
            if res.get("cleared"):
                kb = res["keyboard"]
                verdict, reason, milestones, first_div, findings = res["analysis"]
                equivalent = res["attempt"]
                reason = (f"{reason}. The keyboard user reached the same outcome through equivalent controls "
                          f"({'; '.join(equivalent['routes'])}) after '{equivalent['original_failure']['milestone']}' "
                          f"failed: {equivalent['original_failure']['message']}")
    axe_rules: dict[str, dict[str, Any]] = {}
    for st in std.axe_states:
        for v in st.get("violations", []):
            entry = axe_rules.setdefault(v["id"], {"rule": v["id"], "impact": v.get("impact"), "help": v.get("help"),
                                                   "helpUrl": v.get("helpUrl"), "states": [], "nodes": 0})
            entry["states"].append(st.get("state"))
            entry["nodes"] = max(entry["nodes"], len(v.get("nodes", [])))
    report = DifferentialReport(
        run_id=run_id,
        task=task,
        variant=variant,
        scenario_id=scenario_id,
        verdict=verdict,
        verdict_reason=reason,
        execution_mode=execution_mode or task.planner,
        standard=std,
        keyboard=kb,
        milestones=milestones,
        first_divergence=first_div,
        findings=findings,
        equivalent=equivalent,
        axe_summary={"states_scanned": len(std.axe_states), "rules": list(axe_rules.values())},
        metrics={
            "wall_time_s": round(time.monotonic() - started, 3),
            "standard_actions": len([a for a in std.actions if a.action.get("kind") != "wait"]),
            "keyboard_actions": len([a for a in kb.actions if a.action.get("kind") != "wait"]),
            "keyboard_key_presses": kb.key_presses,
            "policy_denials": len(std.denials) + len(kb.denials),
            "llm_calls": 0,
            "llm_cost_usd": 0.0,
            **({"equivalence_attempt": eq_attempt} if eq_attempt is not None else {}),
        },
    )
    if emit:
        await emit("run_finished", {"run_id": run_id, "verdict": verdict, "reason": reason})
    return report


@profiling.timed("keyboard-equivalence re-run")
async def _equivalence_rerun(task: TaskDefinition, std: RunTrace, kb: RunTrace, **kw: Any) -> dict[str, Any] | None:
    """Phase 5 functional equivalence. A barrier is confirmed; before it stands, the keyboard user tries once more with
    the knowledge of what each mouse step changed (`effect_set`): any keyboard-operable control on the current page
    that produces the same change counts. The barrier is cleared only when this run completes AND its submission equals
    the mouse user's exactly (same normalisation as repair verification). No AI takes part in the decision."""
    std_out = _outcome(std)
    if std.status != RunStatus.COMPLETED or not std_out:
        return None
    failed = next((s for s in kb.steps if s.status == "failed"), None)
    if failed is None or failed.failure_kind not in BARRIER_KINDS:
        return None
    # Only observed deltas: [] means the mouse user's step changed no value; None means it was not observed.
    deltas = {s.index: s.evidence["delta"] for s in std.steps if isinstance(s.evidence.get("delta"), list)}
    steps = [st.model_copy(update={"effect_set": deltas.get(i)}) for i, st in enumerate(task.steps)]
    kb2 = await run_agent(task.model_copy(update={"steps": steps}), AgentMode.KEYBOARD, run_id=kw["run_id"],
                          artifacts_dir=kw["artifacts_dir"], cancel=kw["cancel"], emit=kw["emit"],
                          screenshots=kw["screenshots"], axe=False, evaluator_probes=kw["evaluator_probes"],
                          init_scripts=kw["init_scripts"], token_suffix="keyboard-eq",
                          agent_extra={"equivalence": True, "frame_prefix": "keyboard-eq"})
    routes = [s.evidence["equivalent"] for s in kb2.steps if isinstance(s.evidence.get("equivalent"), dict)]
    attempt: dict[str, Any] = {
        "original_failure": {"step_index": failed.index, "milestone": failed.step.label(), "kind": failed.failure_kind,
                             "message": failed.message},
        "routes": [r.get("detail", "") for r in routes],
        "keyboard_status": kb2.status.value,
        "same_outcome": _outcome(kb2) == std_out,
    }
    analysis = analyze(task, std, kb2)
    cleared = bool(routes) and analysis[0] == "no_barrier" and attempt["same_outcome"]
    attempt["cleared"] = cleared
    return {"attempt": attempt, "cleared": cleared, "keyboard": kb2, "analysis": analysis}


_tip_scripts()
