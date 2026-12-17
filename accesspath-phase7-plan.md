# Phase 7 (Real-World Generalization): Implementation Plan
> Status: final (diagnostic round; results are recorded in reports/phase7/PHASE7.md as the work proceeds)

> Grounding: one repository (this one). Its files were read directly. The organization's repository-intelligence
> server failed to connect in this session, so there is no cross-repo check; none is needed, because AccessPath is
> self-contained. No external web research: the plan introduces no new third-party technology (decision recorded
> under Assumptions).

## 1. Work item

Phase 7 brief (user, 2026-12-09): live1 showed that synthetic precision 1.000 and recall 0.925 did not carry over to
real sites (0 true and 2 false barriers; 3 real barriers missed). This is a **diagnostic development round**, capped at
**$3 of AI calls**. live1 is development data. Do not commission a large held-out evaluation yet. Freeze and propose a
small independent live evaluation only once the engine reliably handles the known real workflows.

## 2. Context summary (Medium ceremony)

- **Repo and key files.** All under `backend/accesspath/`:
  - explore: `pipeline.py`, `operator.py`, `discover.py`, `kb_operator.py`
  - `orchestrator.py`
  - agents: `keyboard.py`, `standard.py`
  - `browser/session.py`, `verify/verifier.py`, `llm/client.py`
- **The layers a real task passes through:**
  1. **Discovery.** Crawl, then the AI proposes tasks (`discover.py`).
  2. **Planning.** The AI operator rehearses a task from its natural-language goal and compiles a step plan
     (`operator.rehearse`, A3).
  3. **Execution.** The scripted mouse and keyboard agents run the plan (`orchestrator.run_differential`).
  4. **Verification.** Completion condition, repeat run, AI keyboard second opinion (`pipeline.test_workflow`).
- **Closest existing analogue for each new capability.**
  - Layer-1 tests: `run_differential` on a hand-written `TaskDefinition`. Used this session in
    `reports/live/live1-verification/wiki_repro.py` (A6).
  - Layer-2 tests: `operator.rehearse`, then `adopt_plan` (A3, A4).
  - "State outcome" completion: the existing information outcome (`shown_result`, `completion_text`) (A2, A5).
- **Adjacent areas** (default: follow-on). Repair generation and the alternative judge also consume workflow
  completions. They are out of scope unless a layer test shows they mislead a verdict.
- **Domain invariants.**
  - ✅ An AI failure alone never makes a barrier (`pipeline.py` comments, A7).
  - ✅ A barrier needs the scripted differential, a repeat run and the AI keyboard check (A7).
  - ⚠️ An intercepted submission establishes completion on its own in live mode (A8). Phase 7 item 6 forbids this
    unless the outcome is independently verified.
- **Landmines.**
  - Live pages vary between runs (A6: the Wikipedia rerun gave 2 of 3 no barrier).
  - Sites rate-limit repeated loads (live1: recreation.gov 429; Open Library refused connections). Keep page loads
    per site low and never retry in loops.

## 3. Approaches

| Approach | Philosophy | Trade-off | Chosen? |
|---|---|---|---|
| **A. Extend the existing layers** (recommended) | Add what each layer lacks, measured layer by layer: a verified state outcome for the operator and differential, stricter outcome rules, a reservation-based hard cap. Reuse `run_differential`, `rehearse` and `run_exploration` as the three test layers | Smallest new surface; every change is general and testable on synthetic fixtures. Ceiling: discovery quality still depends on a cheap model, with the stronger one used only where justified | **Yes** |
| B. A diagnostic harness only, with no engine change | Measure the layers and report | Does not meet items 4–6 or 8 | No |
| C. Replace discovery with a strong-model site planner | Ask the stronger model for the site's tasks up front | Probably better discovery, but about 10× the cost per site; the $3 cap allows about 2 sites. A rewrite, not an extension | No (kept as an option if A's discovery stays weak) |

## 4. Workstreams (approach A)

**W0. Preservation.** Tags `live1-freeze` and `live1-first` and the raw output stay as they are (already committed).
Phase 7 output goes to `reports/phase7/`.

**W1. Layered diagnosis of the three reference barriers** (items 2 and 3):
- **L1, explicit objective.** Hand-written `TaskDefinition`s (steps and completion conditions written from the
  reference audits, not from engine output), run through `run_differential`. No AI cost.
- **L2, natural-language objective.** A `DiscoveredWorkflow` with only the reference's task sentence and no steps,
  run through `rehearse`, then `adopt_plan`, then `run_differential` (with repeat and the AI keyboard check where a
  barrier appears). AI cost.
- **L3, URL only.** `run_exploration` on the two sites, after W2/W3. AI cost.
- **Attribution.** Each miss is pinned to the first layer that fails it: discovery (L3 only), planning (L2),
  execution (L1) or verification.

**W2. Verified state outcomes** (items 4–6):
- **Operator.** It may finish a task with no submission and no typed value when its last action produced a **new
  visible state the goal names**: new controls or new text that was not on the page before. It must name that
  evidence, and the evidence is checked against the page (lines that are new since the start of the task).
- **Plan and differential.** The plan carries the outcome as `text_present` (and `text_absent` when the old state
  disappears), so both agents are judged on it.
- **Live-mode verification** (item 6). An intercepted request alone never completes a task:
  - it must be same-site or carry the person's values (already enforced since live1);
  - the activation must be the plan's final step;
  - telemetry, consent frames and third-party bursts are excluded.
  Network requests, analytics events, cookie consent and unrelated page changes never count as outcomes on their own.

**W3. Inconclusive workflows** (item 7). Triage all 15 from the run records, and rerun their plans without AI where a
plan exists. Each gets a root cause and the stage it belongs to. Only general mechanisms are fixed.

**W4. False positives and hard spending limit** (item 8):
- Rerun the BBC and Wikipedia workflows without AI on the current engine.
- Make the cap a **reservation ledger**: each call reserves a worst-case cost before it starts. A call is refused when
  spent + reserved + its reservation exceeds the cap.
- Adversarial tests:
  - concurrent calls racing the cap;
  - escalation to the stronger model;
  - a provider that reports a higher cost than reserved;
  - cache hits;
  - errors that leave reservations behind.

**W5. Notte** (item 9). Stays optional on its branch, with no change in this round. Comparisons only on authorized
demo pages and never mixed with engine changes.

## 5. Tasks

| # | Task | Acceptance | Cost |
|---|---|---|---|
| T1 | L1 tasks for the 3 barriers (`reports/phase7/l1_tasks.py`) | Each runs end to end. Verdict recorded with its stage | $0 |
| T2 | Reservation ledger and adversarial tests | Tests show total spend ≤ cap under 20 concurrent calls, escalation and errors. An under-estimate is recorded as "over reservation" | $0 |
| T3 | Item-6 outcome rules in live mode, with tests | An intercepted submission not caused by the plan's final step, or carrying none of the task's values, never completes a task. Unit and fixture tests | $0 |
| T4 | Inconclusive triage (15) | Table with stage and root cause for each. Reruns without AI where a plan exists | $0 |
| T5 | FP remeasure (BBC, Wikipedia) without AI | Verdicts recorded; neither confirmed as a barrier | $0 |
| T6 | L2 runs for the 3 barriers on the current engine | Each pinned to a stage | ≤ $0.60 |
| T7 | State-outcome support (operator, plan, differential), with synthetic fixtures (slideshow, add-a-row) | Fixtures: the operator completes, the differential detects the mouse-only control, a passable variant is no barrier. Full suite green | $0 (mock) |
| T8 | General fixes found by T4 and T6 | Each with a fixture test; no site selectors | $0 |
| T9 | L2 rerun after T7/T8 | Stage outcomes compared with T6 | ≤ $0.60 |
| T10 | L3 URL-only on deque-mars and uw-au-before after the fixes, cap $0.45 each | Discovery found / not found, per barrier | ≤ $0.90 |
| T11 | Report by stage; freeze if the known workflows are handled reliably; propose a small live2 | `reports/phase7/PHASE7.md`; docs updated | $0 |

Spending plan: about $2.10 planned, $0.90 held in reserve. The key balance is checked before and after every paid
step, and the work stops at $3.00.

**Effort.**

| Part | Traditional | Agentic |
|---|---|---|
| T1–T5 | 2–3 days | 3–5 h |
| T7–T8 | 3–4 days | 4–6 h |
| Runs and report | 1 day | 2–3 h |

Basis: similar changes made in Phase 6 (A7).

**Sequencing.** T1, T2, T3, T4 and T5 can run in any order and need no AI. Then T6, then T7 and T8, then T9, then
T10, then T11. **Critical path:** T6 → T7 → T9 → T10.

## 6. Cross-cutting concerns

- **Safety.** The live guard is unchanged except where it is made stricter (T3). Keyboard restrictions are untouched.
- **Testing.** Every change gets a synthetic fixture test, and the full suite runs before each commit.
- **Docs.** RESULTS, LIMITATIONS and DEVELOPMENT_LOG get a Phase 7 section; `reports/phase7/PHASE7.md` holds the
  results.
- **Data migration, backward compatibility, rollback:** not affected (no stored schema changes; tags mark every
  state).
- **Observability:** not affected beyond the existing run records.
- **Performance:** not affected (no new browser work per step).

## 7. Risks

- **Live variance.** Pages change and widgets load late. Mitigation: record run-to-run variance and never count a
  single success as "reliable".
- **The budget runs out before T10.** Mitigation: T10 runs last, with its own cap, and stops at $3.00 total.
- **State outcomes cause false completions** (an unrelated banner changes). Mitigation: the evidence must be new
  since the task started, named by the operator, tied to the goal's words, and verified by both agents' runs.
  Unrelated changes are refused.
- **Overfitting to the 3 known barriers.** Mitigation: fixtures are written from generic patterns (a slideshow, an
  "add another" link), and every live result is called development data.

## 8. Open questions

- ❓ The reference marks "add another trip" as blocked, but the auditor also found a keyboard route to the same
  result (the Multi-Planet trip type). This plan treats it as **blocked control with an alternative**. The engine is
  right if it reports the barrier and finds the alternative; it is wrong if it reports "no barrier" with no
  alternative found.

## 9. Scope boundary

- **MVP:** T1–T11.
- **Follow-on:** the strong-model site planner (approach C), Notte at scale, a larger held-out live set.

## Assumptions & Checkpoint Decisions

- **Checkpoints 1–3 were not held.** The user gave a complete instruction set and, in earlier sessions, said to
  proceed on Claude's decisions. The run is treated as non-interactive.
- **Approach A was chosen** as the simplest one that meets items 2–8.
- **No web research.** No new third-party technology is introduced.

## Context Handoff (for downstream skills)

| Item | Value |
|---|---|
| Repo | this repo only (`backend/accesspath`) |
| Closest analogues | `run_differential` (L1); `operator.rehearse` + `adopt_plan` (L2); `run_exploration` (L3); information outcome (`shown_result`) for state outcomes |
| Invariants | An AI failure never makes a barrier. A barrier needs differential + repeat + AI keyboard check. Live mode never sends a person's action |
| Deferred | Strong-model planner, Notte at scale |

## Appendix A: Evidence Ledger
| # | Fact established | Source | Confirmed by |
|---|---|---|---|
| A1 | The operator refuses `done` without a submission and stalls after 3 claims | `backend/accesspath/explore/operator.py:663` ("stalled: claimed the task was done 3 times without any submission") | files |
| A2 | The only no-submission completion is a shown result for what was typed | `operator.py:632` (`shown = shown_result(executed, start_lines, text.split("\n"))`); `operator.py:880` (`def shown_result(executed, start_lines, now_lines)`) | files |
| A3 | Rehearsal runs from the goal alone with completion `submission=True` | `operator.py:928` (`async def rehearse(client, wf, prefix, ...)`); its task uses `completion=CompletionCondition(submission=True)` | files |
| A4 | A completed rehearsal replaces the sketch with the rehearsed plan; an incomplete one with no sketch is untested | `pipeline.py`, `rehearse_all` docstring ("A task the operator could not complete keeps its validated sketch if it has one; otherwise it is recorded as untested") | files |
| A5 | A workflow's completion is text, a path, or a submission | `backend/accesspath/explore/discover.py:86-93` (`def completion(self)` → `text_present` / `url_pattern` / `submission=True`) | files |
| A6 | `run_differential` on a hand-written task works on live sites; live results vary | `reports/live/live1-verification/wiki_repro.py`; reruns this session: no barrier, no barrier, inconclusive | files + run output |
| A7 | A barrier needs a repeat run and the AI keyboard check; an AI failure is never a barrier | `pipeline.py` `test_workflow` (repeat_confirm; "an AI's failure alone never makes a barrier") | files |
| A8 | In live mode, an intercepted request after an activation is recorded as a submission, and that satisfies `submission=True` | `backend/accesspath/browser/session.py` `live_decision` ("intercept", "submission (not sent)"); `orchestrator.py` `observer.outcome_count` | files |
| A9 | The 3 reference barriers and their evidence | `benchmark/live1_reference/deque-mars.yaml` (add-traveler, add-another-trip: `<a>` without href); `uw-au-before.yaml` (browse-slideshow: divs and dots with tabIndex -1) | files |
| A10 | The cost ceiling is a check between steps plus a ledger `max_usd` check before each call; no reservation for calls in flight | `backend/accesspath/llm/client.py:55` (`def check(self)`), `client.py:153` (`self.ledger.check()`); `pipeline.py` `hard_cap`, `CALL_HEADROOM_USD` | files |
| A11 | live1's 15 inconclusive workflows: 11 mouse user did not complete, 3 not reproduced on repeat, 1 outcome check failed | `reports/live/live1-first/*/latest.json` (analysis this session, `reports/live/LIVE1.md`) | files |
