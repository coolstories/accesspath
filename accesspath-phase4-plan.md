# AccessPath Phase 4, task understanding: Implementation Plan
> Status: plan complete; implementation in progress (see §8)

> Grounding: one repository, read directly from local files (the repository-intelligence server failed to connect in this
> session; nothing here depends on it). Every claim about existing code has a ledger row in Appendix A.

## Assumptions & Checkpoint Decisions

- **The user's standing instruction is to plan, then implement without stopping** ("Do not stop at planning. Implement, test,
  investigate failures, and iterate"). The three checkpoints were therefore recorded here, not held.
- **Checkpoint 1, context.** The user confirmed the diagnosis: discovery is good enough, but the AI does not understand
  how a person accomplishes the task. On 2026-12-06 the user then set the requirements (verbatim, §1).
- **Checkpoint 2, approach.** C, a closed-loop AI operator, was chosen and combined with the targeting and agent parts
  of A (§3). Its trade-offs are in §3.
- **Checkpoint 3, plan review.** Not held. The plan is followed as written, and any deviation is logged in §8.
- **Data split.** heldout3 was run and analysed in Phase 3, so it becomes **development data (dev4)** from now on. The
  Phase 4 claim is measured on a new set, **heldout4**. A fresh agent session writes it from `BENCHMARK_AUTHORING.md`
  only, after the tag `phase4-freeze`. The set is committed before any run, and the first run is reported separately.
- **Not changed.** The Phase 3 tag `phase3-freeze`, every Phase 3 report, and the principle that the AI proposes and
  deterministic code decides. The verdict still comes only from the differential analyzer, followed by a repeat run.

## 1. Requirements (user, 2026-12-06)

> "Phase 3 is much better at discovering controls, but it still isn't sufficiently intelligent at understanding how a
> person would accomplish a task."

The user's eight capabilities, which the AI must have **without being told in advance which ones a website requires**,
with **all actions still subject to the existing interaction restrictions**:

| # | Capability | What it means here |
|---|---|---|
| R1 | Coordinate clicking | Click a position inside a visual control (canvas, image map, custom drawing) |
| R2 | Dragging | Operate sliders and drag-and-drop by pointer drag |
| R3 | Visual reasoning | Recognise controls without useful markup (screenshot, set-of-marks) |
| R4 | Hover exploration | Reveal hidden menus and content by hovering |
| R5 | Keyboard alternatives | Find shortcuts and other ways to activate: arrows, Home/End, documented single-key shortcuts, an equivalent focusable control |
| R6 | Contextual targeting | Tell apart controls with the same name ("Select" in the *Wheels* tile versus the *Frame* tile) |
| R7 | State observation | Understand what changed after each interaction |
| R8 | Adaptive recovery | Change strategy when an action fails |

## 2. Context summary

### 2.1 Where task understanding happens today

- **Discovery is open-loop.** One model call per page state returns complete plans. They are based on a static text
  observation of at most 3,200 characters with only 400 characters of page text (L1, L2). The model never sees the
  result of an action while it plans.
- **Validation is by name only.** A step is rejected when its target's normalised label matches no control (L3). The
  normaliser strips every non-alphanumeric character, so "+" and "−" become empty strings and can never match (L4).
  That is the root cause of the `cowork/locker` miss.
- **Targets are a label string.** `TaskStep` has only `action`, `target`, `value` and `milestone` (L5). Both agents
  resolve the target by perceivable text (L6), so two controls named "Select" cannot be told apart. That is the root
  cause of `repair/warranty`.
- **The action vocabulary is closed.** It has fill, select, choose, check, set_date, set_range, activate and drag (L7).
  There is no hover step, no click at a position and no key press. Canvas (`permits/fence`) cannot be expressed.
- **Investigation is the only feedback loop.** It fires once, after a differential run is inconclusive (L8). Its prompt
  tells the model that pointer-only controls are operated with `activate` (L9), which caused `repair/tuneup`: the model
  activated a slider instead of dragging it.
- **Keyboard activation tries only Enter and Space** (L10). If the target cannot be reached, the step fails; no
  equivalent focusable control is tried. That caused the `permits/inspection` false positive: the ▲ step button is
  mouse-only, but the spinbutton is operable with the keyboard.

### 2.2 What already exists to build on

| Existing piece | Reused for |
|---|---|
| Low-level action schemas: `MouseClick`, `MouseMove`, `MouseDrag`, `PressKey`, `TypeText`, `Scroll`, `Wait` (L11), checked by `InteractionPolicy.check` (L12) | Every operator action. No new low-level action and no policy change, so the "existing restrictions" requirement holds by construction |
| Standard policy (any key except browser chords) and keyboard-only policy (navigation keys plus single printable keys) (L12) | Unchanged |
| `run_agent` and isolated contexts restricted to allowed origins and a path prefix (L13, L14) | The rehearsal context |
| Verifier: a submission counts only if the benchmark server recorded it for this run token (L15) | A rehearsal submission is checked deterministically and cannot leak into the differential runs |
| Differential `analyze(task, std, kb)` (L16) | Still the only source of verdicts |
| `describe()` already computes `group_context` (L17) | Contextual targeting |
| Vision `perceive` call, set-of-marks (Phase 3) | Visual reasoning inside the operator loop |
| Crawler hover probes (L18) | Hover exploration; extended to links inside revealed states and to CSS `:hover` menus |

### 2.3 Domain invariants (must hold after Phase 4)

| Invariant | Tag |
|---|---|
| A model output can never create a finding; verdicts come from `analyze()` on two deterministic agent runs plus a repeat (L16) | ✅ |
| Every browser input passes `InteractionPolicy.check` (L12) | ✅ |
| Both agents and the evaluator use the same target-matching function, on perceivable text only (L6) | ✅ |
| A submission counts only for its own run token (L15) | ✅ |
| Website content is untrusted and delimited in every prompt | ✅ (L1, L9) |
| The keyboard agent never uses the mouse, scripts or programmatic focus (L12) | ✅ |

### 2.4 External patterns

No new third-party technology is introduced, so no web research was run (the skill only requires it for new
technology). The design follows familiar web-agent patterns: an observe → act → observe loop over a numbered list of
controls, set-of-marks screenshots for visual grounding, and explicit feedback from each action. These were not
re-verified by search in this session.

### 2.5 Adjacent areas

| Area | Decision |
|---|---|
| Scenario benchmark (Phase 1, deterministic plans) | Not touched. It runs through the same agents, so its tests act as a regression check |
| Repair pipeline (overlay and source) | Not changed. It consumes the final plan, which is now the rehearsed plan |
| UI | In scope, small change: show the rehearsal trace ("how the AI did the task") |
| Phase 2 and Phase 3 reports and tags | Frozen, not edited |

## 3. Approaches

| | A. Better prompts and observation | B. AI drives both agents live | **C. Closed-loop operator rehearsal (chosen)** |
|---|---|---|---|
| Idea | Keep one-shot planning; enlarge the observation, fix the prompts, add step kinds | A model chooses every action for both the mouse agent and the keyboard agent at run time | The model performs the task once, live, like a sighted mouse user: observe, act, see what changed, adapt. The successful trace becomes the plan, and both deterministic agents then replay it |
| R7, R8 | No (still open-loop) | Yes | Yes |
| Verdict integrity | Unchanged | **Weak**: a keyboard failure could be the model's planning failure, so the barrier cannot be attributed | Unchanged: the plan is fixed before the differential run, and both agents replay it deterministically |
| Cost and time | About the same | About 2× C, and non-repeatable | About 6–12 more model calls per workflow (≈ $0.002), plus one browser rehearsal |
| Reuse | Highest | Low (replaces the agents) | High: the executor, policies, verifier, `run_agent`, the targeting function and vision are all reused |
| Why not chosen | Does not address "how a person accomplishes a task": the model never sees feedback | Breaks "the AI proposes, the code verifies" | Chosen |

A's targeting and agent fixes (symbol names, context targets, new step kinds, keyboard alternatives, prompt fix) are
needed by C anyway, so they are included in C.

## 4. Selected approach: architecture and workstreams

```
crawl (graph, states) ──> discover: task intents per state (goal, information needed, success signal, plan sketch)
                                  │
                                  ▼
                 ┌──────── OPERATOR REHEARSAL (new; isolated standard-mode context, own run token) ────────┐
                 │ observe: numbered controls + context + values + hover/drag/pointer evidence + messages  │
                 │      ▲                    │ one JSON action from the tool vocabulary (R1–R6)            │
                 │      │                    ▼                                                              │
                 │ state diff (R7) <── execute via ActionExecutor ── InteractionPolicy (standard)          │
                 │ failure feedback, strategy change (R8); "look" = screenshot + set-of-marks (R3)          │
                 │ success = verifier saw a submission for the rehearsal token (deterministic)             │
                 └──────────────────────── trace ──> semantic plan (TaskSteps with context and effect) ─────┘
                                  │
                                  ▼
          differential (unchanged): StandardAgent ∥ KeyboardAgent (+ R5 keyboard alternatives) ──> analyze()
                                  │ inconclusive → investigation (gets the rehearsal trace) → re-run
                                  ▼ barrier → repeat → alternatives → repairs (unchanged)
```

### WS1: operator rehearsal (`explore/operator.py`, new)

- Runs one task intent in a new isolated context with the standard policy, through the same browser manager and
  allowed-origin and path-prefix rules as `run_agent`. Run token `{run_id}-rehearsal`.
- **Observation per turn:**
  - numbered controls: role, label, `in set` context, value, checked/expanded state, pointer, hover and drag evidence,
    disabled, in-dialog;
  - visible status, alert and error messages;
  - the URL path and the focused control;
  - the goal and the steps taken so far;
  - the last action's **effect** (R7): controls added and removed, value changes, dialog opened or closed, URL change,
    new messages, "no observable change".
  The text is capped and delimited as untrusted.
- **Tool vocabulary.** The model picks exactly one per turn, as JSON. Each maps onto existing low-level actions:

  | Tool | Low-level actions | Requirement |
  |---|---|---|
  | `click(id)` | MouseClick at the control's centre (after the hit test) | — |
  | `click_point(id, fx, fy)` | MouseClick at a fraction of the control's box, with `0 ≤ fx, fy ≤ 1` validated | R1 |
  | `drag(id, to_id)` / `drag_by(id, dx_fraction)` | MouseDrag | R2 |
  | `set_slider(id, value)` | MouseDrag on the track, value read back | R2 |
  | `hover(id)` | MouseMove | R4 |
  | `fill(id, text)` | click, select all, TypeText (synthetic values only) | — |
  | `select(id, option)` | the existing standard-agent select path | — |
  | `press(key)` | PressKey under the standard policy (browser chords still blocked) | R5 |
  | `scroll(id)` | Scroll | — |
  | `look()` | screenshot with set-of-marks → vision labels for unnamed controls on the next turn | R3 |
  | `done()` / `give_up(reason)` | end | — |

- **Recovery (R8).**
  - A failed action, or one with no observable effect, is reported back with its kind.
  - The prompt asks for a different strategy: another tool, another control, `look`, `hover`, or a check for a
    required choice the page reports missing.
  - Deterministic guard: the same tool on the same control with no effect is refused a third time.
- **Budgets:** at most 24 actions and 30 model calls per rehearsal, a 90 s rehearsal deadline, and the exploration's
  spending cap.
- **Success** is decided by code, not by the model: the verifier must observe a submission for the rehearsal token.
  `done` without a submission counts as "not completed".
- **Output:** the action trace, compiled into `TaskStep`s.
  - Each step's target is the control's perceivable label (or vision label), plus `context` when the label is ambiguous
    in that state.
  - Each step also records its `effect`: the perceivable control whose value changed, and the value it ended with.
- **No completion means no barrier.** If the rehearsal fails, the workflow is recorded as "a mouse user could not
  complete it in rehearsal". It falls back to the discovery plan, or is reported as untested. It is never a barrier.

### WS2: contextual and symbol-aware targeting (`targeting.py`, `models.py`, agents)

- `TaskStep` gains `context: str | None` (perceivable text of the control's set or container) and
  `effect: dict | None` (`{"target": label, "value": text}`), both optional and backward compatible.
- `norm()` maps symbol-only labels to words, applied to both sides of a comparison: + plus, − and - minus, × and ✕ close,
  ▲ and ↑ up, ▼ and ↓ down, ‹ and « previous, › and » next, ☰ menu, ✓ check. Labels that contain letters are unchanged.
- New shared function `rank_in_context(target, context, candidates)`: rank by name, then break ties by context
  similarity against `group_context`, `group_label` or the container text. Both agents and the evaluator use it (R6).

### WS3: new step kinds and agent behaviour (`agents/standard.py`, `agents/keyboard.py`, `models.py`)

New `StepKind` values: `hover`, `point` (value `"fx,fy"`) and `press` (value = key name).

| Step | Standard agent | Keyboard agent |
|---|---|---|
| `hover` | MouseMove to the centre; succeeds when the signature changes | Reach (focus) the control; succeeds when focus produced the same reveal (signature change). Otherwise `no_effect` (a hover-only barrier) |
| `point` | MouseClick at the fraction inside the box | Reach the control, then try Enter, Space and the arrow keys until something changes |
| `press` | Press the key on the focused control | Press it if the keyboard policy allows that key; otherwise an inconclusive "not a keyboard key" |

**R5, keyboard alternatives** (deterministic, keyboard agent only, within the existing key policy):
- `activate_focused` tries, in order:
  - Enter and Space (as now);
  - documented single-key shortcuts of the target (`aria-keyshortcuts`, or a shortcut the page text states for it);
  - for value-holding roles (spinbutton, slider, scrollbar), ArrowUp, ArrowRight, Home and End.
- **Equivalent control.** When the target cannot be reached but the step's `effect` names another perceivable control
  that **can** be reached and holds a value (spinbutton, slider, textbox, combobox):
  - the agent sets that control with keys (arrows, Home/End or typing) until its value equals the recorded effect value;
  - the step then counts as done, with a note "equivalent keyboard route";
  - this is how the keyboard agent avoids the `inspection` false positive. It is generic: nothing names spinbuttons
    specifically, only "a reachable control that holds the same value".

The investigation prompt drops "pointer-only → activate". It gets the rehearsal trace and is told to match the action
to the control (slider → set_range, drag → drag, visual position → point, hover → hover).

### WS4: discovery becomes task intents (`explore/discover.py`, `explore/pipeline.py`)

- Discovery output gains `information` (what the person must provide) and `success` (what confirms it). The step list
  becomes a sketch that seeds the operator; it no longer has to pass validation (the operator grounds it).
- The observation's text excerpt grows from 400 to 1,200 characters, so instructions such as "drag the token onto the
  pad" are kept.
- Pipeline:
  1. discover intents;
  2. rehearse each with the operator (in parallel, at most 3 at a time);
  3. compile the plan;
  4. run the differential.
  Option-coverage variants (Phase 3) still apply to the compiled plan.
- New option `operator: bool` (default on), and an ablation `full-no-operator` (the Phase 3 behaviour) for comparison.

### WS5: hover coverage in the crawler (`explore/crawler.py`, `browser/scripts.py`)

- Links inside revealed hover states are followed, so their pages become graph states (`cowork/tour` pattern).
- **CSS hover menus.** Read the same-origin stylesheets for rules whose selector has a `:hover` compound followed by a
  descendant or sibling. The elements that match the part before `:hover` become hover candidates, without needing a JS
  listener (`permits/fee-schedule` pattern). Read-only; cross-origin sheets are skipped.

### WS6: UI

- The workflow detail gets a **"How the AI did the task"** panel: the rehearsal turns (action, control, effect, any
  recovery) and the compiled plan.
- It is labelled clearly as the AI's rehearsal, not evidence of a barrier.

### WS7: evaluation (T25–T27 protocol, repeated)

- **Development data:** dev, dev2, dev3 and **dev4 (= heldout3)**.
- **Freeze:** tag `phase4-freeze`.
- **heldout4:** written by a fresh agent from `BENCHMARK_AUTHORING.md` only, committed before any run. First run (1
  repetition) reported as produced, then 2 repeats reported separately.
- **Comparisons:**
  - the frozen Phase 3 engine (`phase3-freeze`) on heldout4;
  - ablation `full-no-operator` versus `full` on development data;
  - axe-core.
- **Metrics:** recall, precision, false positives, inconclusives, rehearsal completion rate, model calls, cost, time.

## 5. Tasks

Effort: Traditional means hand-written; Agentic means steered on Claude Code. The basis is the size of comparable
Phase 3 changes.

| # | Task | Acceptance criteria | Trad. | Agentic |
|---|---|---|---|---|
| T1 | `norm` symbol words; `TaskStep.context` and `TaskStep.effect`; `rank_in_context` used by both agents and the evaluator | Unit: "+" matches a control labelled "+", and "Select" with context "Wheels" picks the Wheels button; existing targeting tests pass | 1 d | 2 h |
| T2 | Step kinds hover, point, press in both agents and the planner validator | Unit and browser tests on fixture pages: hover reveal, point on canvas, press; keyboard hover fails on a mouse-only reveal and passes on a focus reveal | 2 d | 3 h |
| T3 | Keyboard alternatives: shortcuts, value keys, equivalent control | Browser test: an APG spinbutton with mouse-only ▲ buttons passes for the keyboard agent; a slider that ignores keys still fails | 1.5 d | 2 h |
| T4 | Operator loop: observation, state diff, tools, guard, budget, compile to steps | Mock-LLM tests: scripted rehearsals complete on fixture pages; an invalid tool or out-of-range point is rejected; the policy blocks browser chords; a no-effect repeat is refused; an injection in page text yields no new action types | 3 d | 5 h |
| T5 | Discovery intents and pipeline integration; option and ablation | Pipeline test with MockProvider; `--ablation full-no-operator` reproduces the Phase 3 path | 1.5 d | 2 h |
| T6 | Investigation prompt and rehearsal trace | Prompt test: no "pointer-only → activate" rule; the trace is included and delimited | 0.5 d | 0.5 h |
| T7 | Crawler: follow links in revealed states; CSS hover candidates | Browser test: a link inside a hover popover becomes a state; a CSS-only hover menu link is found and marked keyboard-unreachable | 1.5 d | 2 h |
| T8 | UI rehearsal panel, vitest, e2e axe | Panel renders a trace; the axe e2e test stays clean | 1 d | 1.5 h |
| T9 | Development runs on dev to dev4 and failure iteration (generic fixes only) | Recall and precision recorded per run in §8; no portal-specific logic (isolation test) | 3 d | 4 h |
| T10 | Freeze; heldout4 authoring; first run; repeats; comparisons; reports | Committed in order; RESULTS updated with first run and repeats apart | 2 d | 3 h |

**Totals:** about 17 days traditional, about 25 hours agentic.

## 6. Sequencing and critical path

1. T1 → T2 → T3: the agents and targeting must exist before a rehearsed plan can be replayed.
2. T4, which depends on T1 and T2 for compiling to steps.
3. T5, then T6.
4. T7 can run in parallel with T4 and T5.
5. T8 after T5.
6. T9, the iteration loop.
7. T10.

Critical path: T1 → T2 → T4 → T5 → T9 → T10.

## 7. Cross-cutting concerns, risks, open questions, scope

**Security (touched).**
- The operator's actions use the existing executor and the standard policy: no new low-level action, browser chords
  blocked, origins and path prefix enforced by the isolated context.
- `click_point` fractions are validated to [0, 1] and clamped to the control's box.
- Values pass `synthetic_value`.
- Page text stays delimited, the tool JSON is validated, and no model code is executed.
- A rehearsal submits to the same authorized origin the standard agent already submits to. For the benchmark that is
  the local server.

**Cost and performance (touched).**
- About 6–12 extra model calls per workflow, plus one browser rehearsal.
- Rehearsals run 3 at a time.
- The default spending cap ($0.25 per exploration) still applies. Measured in T9.

**Testing (touched).** Covered by each task's tests; the full suites must stay green.

**Backward compatibility (touched).**
- The new `TaskStep` fields are optional.
- Stored Phase 3 results still render; the UI panel hides when no trace exists.

**Observability (touched).** Rehearsal turns are stored in the workflow result and emitted as SSE `rehearsal_step`
events. The rehearsal's model calls appear in the cost ledger under purpose `operate`.

**Not affected:** data migration (results are JSON blobs; the new fields are optional), rollback (the `operator=false`
option restores Phase 3 behaviour), feature flags (the option is the flag).

**Docs (touched):** ARCHITECTURE, AI_USAGE (new `operate` purpose), BENCHMARK, RESULTS, LIMITATIONS, DEVELOPMENT_LOG.

**Risks.**

| Risk | Mitigation |
|---|---|
| The rehearsal finds a mouse-only route (step buttons, a canvas) when an accessible route exists | The equivalent-control route (R5) in the keyboard agent; the verdict needs the whole task to fail for the keyboard agent |
| The operator loops or wanders | Action and call budgets, the deterministic no-effect guard, deadline |
| Higher cost and time | Measured; ablation `full-no-operator` keeps the cheaper path available |
| The rehearsal succeeds by luck and the replay fails | Replay uses the deterministic agents; a standard-agent failure on replay makes the result inconclusive, never a barrier |
| Model variance | Repetitions and the first-run-versus-repeats split |

**Open questions.**
- ❓ Whether the cheap model handles the step-by-step tool loop reliably; T9 measures it.
- ❓ Whether documented single-key shortcuts appear on the benchmark at all; if not, R5's shortcut path is exercised
  only by its unit test.

**Scope.**
- **In this phase:** WS1–WS7.
- **Follow-on:** coordinate steps the keyboard agent could map to a keyboard-operable canvas widget, beyond Enter,
  Space and the arrow keys; cross-origin iframes; closed shadow roots.

## 7b. Addendum: autonomous journey map with verified fixes (user, 2026-12-06)

> "They should be able to give the website, and then this app takes it, uses AI to navigate it, find accessibility
> errors that are big and almost never fail (or actually never fail), and then report to the user with the verified
> proposed fix. … It should then create a graph of everything" (homepage green, search green, special offers red and
> what it leads to red, "discounted cart doesn't even work anyway with a normal person": dashed).

| # | Requirement | Design |
|---|---|---|
| R9 | One input: the website. Everything else is autonomous | Already the case for the exploration pipeline (start URL only; crawl, discover, rehearse, test, repair). The start URL must be on an authorized origin (`ACCESSPATH_AUTHORIZED_ORIGINS`): **unchanged**. That is the build.txt restriction to local and explicitly authorized test environments |
| R10 | Report only big errors that (almost) never fail | Red means **confirmed**: a reproduced differential barrier with the analyzer's corroboration. A crawl observation alone is never red; it is a *candidate* that is either confirmed or cleared by a navigation task (R11) |
| R11 | Pages a keyboard user cannot reach are findings with verified fixes | **Navigation tasks**: for each page the crawl found pointer-reachable but not keyboard-reachable, and whose parent on the pointer path *is* keyboard-reachable (the frontier), build a task from the crawl path (`hover`/`activate` on the triggers, `activate` on the link). Its completion is `url_pattern` for the target page, not a submission. It goes through the same differential run, repeat, investigation and repair loop as any task. At most 6 per exploration |
| R12 | Journey map | `explore/journey.py`, deterministic, no AI. Nodes: page-level states plus tested tasks, each task under its page. Edges: navigation between pages, and page → task. Status: `works` (keyboard reached the page, or the task passed for both agents); `blocked` (confirmed barrier on this node); `blocked_upstream` (only reachable through a blocked page); `broken` (the task was not completed with the mouse either: neither the deterministic standard agent nor the AI rehearsal finished it, so this is not an accessibility finding); `unknown` (not established). Each node carries the reason in plain language, the run ids, and the verified fix (overlay and/or source repair) |
| R13 | Show it like the sketch | A top-down layered view as the first tab of an exploration: home at the top, green / red / dashed grey / grey with text labels as well as colour. Selecting a node shows its reason and verified fix. A text list carries the same content |

Tasks: **T11** navigation tasks (`discover.DiscoveredWorkflow.completion_path`, pipeline phase after the crawl);
**T12** `journey.py` + tests; **T13** UI journey view + vitest; **T14** a dev run (dev data) and docs. Then T9's
remaining dev runs, then T10 (freeze, heldout4).

Risks: a navigation task whose trigger is a CSS-only hover menu depends on the keyboard agent's `hover` handling (focus
or Enter/Space must reveal). If the agent cannot reproduce the source state, the result is inconclusive and the node is
`unknown`, never red. The "broken" status depends on our standard agent and rehearsal; it is labelled "not completed with
the mouse either", not "the site is broken".

## 7c. Addendum: pre-freeze review (user, 2026-12-06)

The review asked for three fixes before freezing, graph tests on harder site structure, and a larger independent
benchmark with stop criteria.

| # | Requirement | Design |
|---|---|---|
| R14 | Re-test every affected workflow after a shared page-level repair; never mark related tasks repaired automatically | **Finding:** the medium-locker task was not marked from a shared repair. Its own repair call failed on a network error (OpenRouter `ConnectError`), and it was correctly shown without a fix. **Design:** before asking the AI, a spec verified for another task on the same page is tried for this task, in its own sandbox run (differential, comparison, regression sweep). It counts only if that run verifies; the record names `reused_from`. Otherwise the AI attempts follow as before |
| R15 | Distinguish pages blocked through every tested route from pages blocked through one route | Each page lists every known route in (link label, source page) and whether the keyboard can follow it. `blocked_upstream` is computed cycle-safe: the confirmed-blocked pages are removed from the pointer route graph, and a page that is then unreachable from the start is blocked on every known route (the reason names the count and the blocking pages). A page that works but has mouse-only routes says which ones, and those edges are drawn as "route needs a mouse" |
| R16 | Verify preservation of meaningful choices, not just completion | `retest.compare` adds `outcome_preserved`: on the repaired page, the keyboard user's submitted values must equal the mouse user's. Per-session values (tokens, nonces, timestamps, opaque ids) are ignored. A repair that completes the task with a different choice is NOT verified. Test: a canvas made Enter-clickable completes the task with "East" when the user chose "West", and is rejected |
| R17 | Graph tests: multiple routes, cycles, nested dialogs, several levels | Fixture shop (`t4-fixtures/shop-*`, no split): Home → Categories/Search → Product → Cart → Checkout (→ Home), a hover-only Deals menu → Special offers → Apply discount / Product filters, Gift cards by menu and footer, Delivery information behind nested dialogs. One end-to-end test asserts the statuses, routes, depth and cycle handling. Found and fixed on the way: (a) crawl depth 3 cut off level 4, so the default is now 5 (the state cap of 18 is unchanged); (b) a site-wide hover menu was re-explored on every page and used up the state budget, so a links-only menu already explored on another page is recorded but not explored again; (c) a page with no focusable element crashed the crawl (loop detector in the Tab sweep), so it is now recorded as `tab_outcome = "none"` |
| R18 | Independent benchmark (heldout4) | Written by a fresh agent after `phase4-freeze`, from `BENCHMARK_AUTHORING.md` and the request only, without knowledge of what AccessPath handles: at least 10 portals, at least 50 genuine functional barriers, at least 50 accessible negative controls; multi-level navigation with alternative routes; dynamic applications whose browser state changes; several meaningful outcomes on one page; complex controls with valid keyboard alternatives; pages where a superficial repair could pass a test while removing functionality. Committed before any run; the first run is reported separately from repeats |
| R19 | Stop criteria (on heldout4) | Recall ≥ 85%, precision ≥ 95%, F1 ≥ 0.90, verified repairs ≥ 80% of detected barriers, correct alternatives ≥ 90%, AI cost < $0.05 per small portal. If met, no more major architectural changes |

Tasks: **T17** R14 · **T18** R15 + UI · **T19** R16 · **T20** R17 · **T21** dev run 10 on all dev splits, docs, commit,
tag `phase4-freeze` · **T22** heldout4 (fresh agent) committed · **T23** first run, repeats, report against R19.

## 8. Execution log

| Step | What happened | Evidence |
|---|---|---|
| T1 targeting | `label_norm` (symbol-only labels: "+" → plus), `context_score`, context-aware `rank` for both agents | `tests/test_phase4.py` unit tests |
| T2 step kinds | `hover`, `point`, `press` steps, plus `context` and `effect` on `TaskStep`; standard and keyboard agents implement all three. The keyboard agent uses an equivalent route through `step.effect` when a mouse-only shortcut cannot be reached | browser tests: spin, canvas, stepper |
| T3/T4 operator | `explore/operator.py`: numbered controls, effect diff, failure feedback, screenshots on unnamed controls or after a failure, budgets, minimise, then a standard-only re-check | 2 scripted-model tests |
| Fix (generic) | The standard agent clicked where a control *was* before moving the pointer, but a hover-revealed button moves once the pointer leaves the tile. Agent and crawler now move onto the target first, then click where it is now | hover-select test went from ambiguous to completed |
| Fix (generic) | `minimise` kept a failed early submit because its target was "needed" later. It now keeps an activation only if it changed a value or the page without revealing anything, or if it revealed something used later | operator learning test |
| T7 crawler | (a) Links inside a hover popover were not followed, because the centre of a wrapped inline link falls between its line boxes. `hitTest` now also tries each line box. (b) `CENTER_JS` no longer scrolls an element that is already in view, since scrolling under a resting pointer ends the hover. (c) CSS-only hover menus (`A:hover B {visibility…}`, same-origin sheets) count as hover evidence | dev4 crawls: cowork reaches `/tour` and permits reaches `/fee-schedule`. Both are keyboard-unreachable, and both were Phase 3 false negatives |
| Trials (dev4, real model) | Operator rehearsals on dev4 pages. Warranty (hover, then the same-named "Select"), tune-up (slider), locker (symbol stepper ×3), fence (canvas, after looking at the page), inspection (spinbutton typing failed, so it switched to "Later hour" ×3), volunteer (4-step wizard): all completed with a verified submission, at $0.0004–0.0010 each | scratch trial script |
| Trial finding | Inspection: the operator said "09:30" while minutes was 00. The submission was still accepted, so it counts as completed. Completion depends only on the verifier, not on the model's claim | trace |
| Fix (generic) | Operator steps go through `normalize_action` (a click on a radio becomes `choose`). Labels and plain text are not counted as rivals of a control. A canvas point that changed nothing is dropped by minimise | — |
| T8 UI | The "How the AI did the task" panel per workflow states that the rehearsal is not evidence. Plan steps show their context. vitest 18/18, and the build passes | `frontend/src/pages/Exploration.tsx` |
| T6 (optional) | Investigation receives the rehearsal trace, wrapped as untrusted | `explore/investigate.py` |
| Commit | a83bc5b. Full backend suite: 352 passed | — |
| Dev run 1 (dev4, `full`, 1 rep) | Barrier P/R 1.0 / 0.889 (Phase 3 first run on the same set: 1.0 / 0.556). Keyboard-unreachable pages 4/4 (was 2/4). Alternatives 7/8. Cost $0.0071 per exploration (was $0.0019); wall time 158 s (was 102 s). **Development data: not a claim** | `reports/explore/phase4-dev/` |
| Dev run 1 FN: `permits/fence` | The canvas clicks missed (coordinates read from a full-page screenshot), so the operator followed the "standard fence form" link and completed the task **there**. The workflow then tested the alternative route instead of the canvas page. Generic fixes: (a) `look {"id": n}` returns a close-up of the control with a labelled 0.1 grid, and a failed `click_point` attaches it automatically; (b) once data has been entered on the page, a link to a different path is refused as another route, tested separately; (c) if the task is finished on another path after starting here (for example through a scripted button), the rehearsal is recorded as `rerouted` and not used as this page's plan | trials: the canvas works on the first click; test `test_operator_does_not_turn_an_alternative_route...` |
| Dev run 2 (same engine; `full` vs `full-no-operator`, 1 rep each) | dev4: `full` TP/FP/FN 9/0/0, alternatives 9/9; `full-no-operator` 7/0/2. dev+dev2+dev3: `full` 13/0/2, alternatives 10/13, repairs 13/13; `full-no-operator` 15/0/0, alternatives 13/15. Cost per exploration: dev4 $0.0079 vs $0.0024; dev1–3 $0.0052 vs $0.0018. **On dev1–3 the operator was worse: 2 FNs** | `reports/explore/phase4-dev/run2-*` |
| Run 2 FN: roving radiogroup (clinic) | The rehearsal clicked the first slot, the only keyboard-operable one, and compiled it as `choose '9:00 AM' = '9:00 AM'`. Option coverage looks for members of the group named by the target, found none, and never ran. Generic fix: a clicked radio compiles to `choose <its group label> = <option>`, discovery's form | unit test `test_a_clicked_radio...` |
| Run 2 FN: read-only datepicker (school) | The rehearsal plan was "activate Start date, activate '24'". For the keyboard user '24' never appears, and `not_found` is inconclusive by design. Generic fixes: (a) a day-cell click whose effect sets a date-valued field compiles to `set_date <field> = <date>`, and the click that only opened the calendar is dropped, so both agents use their tested date handling; (b) on `not_found` with a recorded effect, the keyboard agent tries the equivalent route. If it reaches the value-holding control but cannot set it, **and the target never appeared in any attempt of the step**, the failure is `value_not_set`. The analyzer's existing rule then applies: the standard agent completed the same step. The "never appeared" condition was added after the APG datepicker (accessible) produced a false positive: an earlier attempt had seen the day cell, and a recovery then closed the dialog | `test_operator_compiles_a_calendar_pick...` (APG: no_barrier; read-only: barrier); `test_value_set_only_through_a_pointer_revealed_picker...` |
| Known limitation found | The keyboard agent cannot step through an APG date grid when its cells are `td`s named "August 24, 2026" and the plan says "24". With a hand-written plan the result is inconclusive, never a barrier. The compiled `set_date` plan avoids it | — |
| Dev run 3 (5d5c32f, `full`, 1 rep) | dev+dev2+dev3: TP/FP/FN/TN 15/0/0/25, unreachable pages 6/0/0, alternatives 11/15, repairs 14/15, $0.0055 per exploration, 150 s. dev4: 9/0/0/13, unreachable 4/0/0, alternatives 9/9, repairs 5/9, $0.0071, 168 s. **Development data.** The alternative errors are all over-matches ("wrong ([])": an alternative claimed where the truth has none). This is the Phase 3 route-model variance noted in LIMITATIONS, not changed here | `reports/explore/phase4-dev/run3-*` |
| T11 navigation tasks | `journey.navigation_tasks`: each frontier keyboard-unreachable page (its route's last hop starts on a keyboard-reachable page) becomes a task built from the crawl route (hover/activate triggers, activate link), with completion `url_pattern`. It is tested by the normal loop, so it gets a repeat and a repair. Excluded from alternatives. The harness scores these tasks only through the new "Unreachable pages confirmed" metric, never as barriers of the page they start from | `tests/test_journey.py`: a CSS hover-only menu link is confirmed as a barrier |
| Fix (generic, keyboard agent) | While writing the negative control (a menu that also opens on `:focus-within`), the keyboard agent failed to reach "Deals ▾": once focused, the trigger's text included its opened panel ("Deals ▾ Special offers"). The sweep now also accepts the element that matched the target exactly before focus, by fingerprint, subject to the same demotion rules | negative control is no longer inconclusive |
| T12 journey | `journey.build_journey`. Statuses come only from evidence: crawl keyboard reach or a passing navigation task gives `works`; a confirmed barrier gives `blocked`; behind a blocked page gives `blocked_upstream`; standard agent and rehearsal both failed gives `broken`; otherwise `unknown`. A crawl observation alone is `unknown`, never red | unit tests on a shop-shaped graph |
| T13 UI | "Journey map" is now the first and default tab. Top-down layered layout with a text status on every node (not colour alone), a roving-tabindex keyboard model, a details panel with the verified fix (suggested change, source diff) and run links, and a text list (blocked first). vitest 22/22 | `components/JourneyMap.tsx`, `__tests__/journey.test.tsx` |
| T14 Journey trial (dev4 cowork, permits) | Run 4: page barriers 5/0/0/6 and unreachable pages confirmed 2/0/0, but both navigation-task overlay repairs failed. (a) `open_on_focus` picked the first child element, which for an "i" tip is the hidden popup, not the visible trigger. (b) CSS-only `:hover` menus cannot be opened by dispatched mouse events. (c) The standard agent's pre-click move used 4 interpolated steps, which crossed the gap between the tip and its popup and closed it. Fixes are generic: pick the container itself when it shows its own text; mirror the container's same-origin `:hover` rules as `:focus-within`; make the pre-click move a single step. Run 5 (`reports/explore/phase4-dev/run5-journey`): barriers 5/0/0/6, unreachable pages confirmed 2/0/0, both navigation overlays verified (repairs 3/5), $0.0073 per exploration, 201 s. Navigation tasks are excluded from `impact` lost workflows and from `summary.workflows` (new `navigation_tasks` and `pages_blocked`). Backend 363 passed | `repair/transforms.py`, `agents/standard.py`, `explore/impact.py`, `tests/test_journey.py`, `t4-fixtures/nav-tip.html` |
| Dev run 6 (0d36228, `full`, 1 rep) | dev1–3: barriers 15/0/0/25, unreachable pages 6/0/0, **unreachable pages confirmed (journey, red) 6/0/0**, alternatives 11/15, repairs 13/15, $0.0049 per exploration, 155 s. dev4: 9/0/0/13, 4/0/0, **4/0/0**, alternatives 8/9, repairs 5/9, $0.0088, 243 s. All 10 navigation tasks confirmed, with overlay repairs verified (source 7/10). Journey: 2 tasks "not established", both on the accessible APG course combobox, also inconclusive in run 3. **Development data** | `reports/explore/phase4-dev/run6-*` |
| T15 Combobox options | Cause: the plan "activate '<option>'" after a fill. The keyboard agent Tab-swept for the option, which is never a Tab stop (focus stays in the input, `aria-activedescendant`). Generic fix: when focus is on a combobox and the target is an option, press ArrowDown until the active descendant or focused option matches, then press Enter only (Space would type). Also, `_reach_in_composite` now stops after one full Tab cycle, instead of running into the loop detector, which gave an inconclusive result in place of a barrier. Tests: APG combobox gives no_barrier; a mouse-only option fixture gives barrier_confirmed | `agents/keyboard.py`, `t4-fixtures/combo-mouse.html`, `tests/test_phase4.py` |
| Dev run 7 (T15 engine, 1 rep) | dev1–3: 15/0/0/25, unreachable 6/0/0, journey red 6/0/0, alternatives 11/15, **repairs 15/15**, $0.0049, 152 s. dev4: 9/0/0/13, 4/0/0, 4/0/0, alternatives 9/9, repairs 5/9, $0.0078, 212 s. Every journey node is now works or blocked (no "not established"). Navigation overlays 10/10. Backend 366 passed. **Development data** | `reports/explore/phase4-dev/run7-*` |
| T16 Repairs without a verified fix (dev4) | Four patterns. (1) A trap inside a same-origin iframe: selectors could not cross into the frame, and listeners were on the top window. Now `>>>` crosses into same-origin iframes and listeners use the element's own window. (2) A slider set only by pressing its track: new `slider_keys` transform. (3) Hover-revealed buttons in cards (CSS `:hover`): the keyboard agent now counts a CSS-hover ancestor as a hover trigger. `open_on_focus` reveals only for keyboard modality, because with plain `:focus-within` the repaired page shifted under a mouse user's pointer: the fixture's standard run failed, which verification correctly rejected. (4) A canvas point (fence): no generic keyboard equivalent in the catalog; left unverified. Fixtures `rail-slider`, `iframe-trap`, `hover-select` tests | `repair/transforms.py`, `browser/scripts.py`, `tests/test_phase4.py` |
| Dev run 8 / 9 | Run 8 (dev1–3): 15/0/0/25, journey red 6/0/0, alternatives 14/15, repairs 14/15. Run 9 (dev4): 9/0/0/13, journey red 4/0/0, alternatives 9/9, **repairs 8/9** (the canvas point is the miss, by design), $0.0081, 255 s. **Development data** | `reports/explore/phase4-dev/run8-*`, `run9-dev4` |
| T17–T20 | Implemented as in §7c. Tests: `test_a_fix_verified_for_another_task_on_the_page_counts_only_after_this_tasks_own_run` (verified only by this task's own run, else the AI is asked); `test_a_repair_that_completes_the_task_with_a_different_choice_is_not_verified`; `test_journey_map_of_a_multi_level_site_with_alternative_routes_cycles_and_nested_dialogs`; vitest for the routes list | `repair/sandbox.py`, `analysis/retest.py`, `explore/journey.py`, `explore/crawler.py`, `components/JourneyMap.tsx` |
| Dev run 10 | dev1–3: 15/0/0/25, journey red 6/0/0, alternatives 12/15, repairs 14/15 (one same-page reuse). dev4: 9/0/0/13, 4/0/0, alternatives 9/9, repairs 8/9. Backend 372 passed. New: the transit alerts repair was rejected by the R16 outcome check. **Cause: a standard-agent bug, not the repair.** To choose in an always-open multi-select listbox, the mouse agent first clicked the list's centre, which toggled the middle option ("Line 4"), so the mouse outcome was "Line 1, Line 4" against the plan's "Line 1". Fix: when a matching option is already visible inside the control, the standard agent clicks it directly. The Phase 3 repair tests now also require `outcome_preserved`. This mis-click also affected earlier runs' mouse outcomes on that page, which is why outcome checks matter. **Development data** | `reports/explore/phase4-dev/run10-*`, `agents/standard.py` |
| Dev run 11 | dev1–3: 15/0/0/25, journey red 6/0/0, alternatives 13/15, **repairs 15/15**, $0.0047, 158 s. dev4: 9/0/0/13, 4/0/0, alternatives 9/9, repairs 7/9, $0.0074, 221 s. Backend 374 passed. The two misses were the warranty cards: the repair model chose `make_button` on the card heading every time. Its evidence did not say that the card reveals content on hover, nor what the mouse user did next. Generic fix: the repair evidence now states the pointer evidence (hover on the element or an ancestor, including CSS `:hover`) and the mouse user's steps in order. Test `test_repair_prompt_states_hover_evidence_and_the_mouse_users_steps`. **Development data** | `reports/explore/phase4-dev/run11-*`, `repair/sandbox.py` |
| Dev run 12 | dev4: 9/0/0/13, journey red 4/0/0, alternatives 7/9, repairs 8/9 (canvas only), $0.0078, 239 s. dev1–3: 14/0/1/22, crawl-unreachable 6/2/0, **journey red 6/0/0**, repairs 13/14. **The dev1–3 losses are an OpenRouter outage, not the engine.** For about 4 minutes, every call failed with `ConnectError`: 4 discovery calls on utility (4 pages never discovered, including 1 blocked page, so 1 FN), and 4 repair calls on transit. The client retried for only about 6 s. The 2 crawl "unreachable" FPs were cleared by their navigation tasks (journey red has no FP). Fix: transient failures (connection, 429, 5xx) now back off exponentially for about a minute (`RETRY_DELAYS`, test `test_openrouter_rides_out_a_short_connection_outage`). Backend 375 passed. dev1–3 re-run as run 13. **Development data** | `reports/explore/phase4-dev/run12-*`, `llm/openrouter.py` |
| Dev run 13 (freeze engine, dev1–3) | 15/0/0/25, crawl-unreachable 6/0/0, journey red 6/0/0, alternatives 11/15, **repairs 15/15**, 0 model-call errors, $0.0051 per exploration, 165 s. With run 12 dev4 (same engine except the retry change): 9/0/0/13, 4/0/0, alternatives 7/9, repairs 8/9. Backend 376 passed, vitest 23/23. **Development data. Frozen as `phase4-freeze`** | `reports/explore/phase4-dev/run13-dev123` |
| T22 heldout4 authored | Four fresh general-purpose agents were started after `phase4-freeze`, one per author (a: pharmacy, museum, council; b: bike-share, dental, cinema; c: recycling, sports club, print shop; d: vet, tool library, ferry). Each received only `BENCHMARK_AUTHORING.md`, `benchmark/sites/_shared/` and the example oracle tests. They were told not to open the engine, plans, reports, existing portals, fixtures or truth files, and not to run the tool. **12 portals, 115 workflow pages: 54 blocked, 61 passable (42 custom-widget negative controls by the authors' count), 14 keyboard-unreachable pages.** The four truth files were merged verbatim into `benchmark/heldout4_truth.yaml`. The 4 oracle files and the isolation test together give 278 passed; the generators reproduce the pages byte for byte; the served pages contain no label words and no external resources. Before the commit I checked format, counts and leakage only; I did not tune the engine on these pages. **Threat to validity:** the authors are the same model family as the developer agent. Committed before any AccessPath run | `benchmark/heldout4_truth.yaml`, `benchmark/tools/heldout4_*_portals.py`, `backend/tests/test_heldout4_*_oracle.py` |
| T23 heldout4 **first run** (frozen engine, 1 repetition, as produced) | 12 portals, 0 exploration errors. Workflow-page discovery recall 0.865, precision 1.0. **Barriers TP/FP/FN/TN 38/6/16/49: precision 0.864, recall 0.704, F1 0.776.** Keyboard-unreachable pages: crawl 11/0/3, journey red 10/0/4. Alternatives correct 35/38 (0.92). Repairs verified 28/38 (0.74). $0.296 total, **$0.0247 per portal**, 448 s per portal. axe-core on the same pages: lenient recall 4/54 (P 0.80), keyboard rules 1/54 (P 1.0). **Against R19, three targets are met (alternatives, cost, and the zero-error crawl) and four are not (precision, recall, F1, repairs).** Diagnosis was done after the run, by reading the traces and pages; the engine was not changed. **6 FP:** 4 are one engine defect: choosing in a correctly built radio group when the plan step names the visible card text (native radios with visually hidden inputs: vet appointment, museum tickets ×2, ferry vehicle), or the group's heading (ARIA radiogroup: pharmacy refill). The keyboard agent never maps the step to the radio or its arrow keys. 2 are mouse-first widgets with a keyboard equivalent on the same page (bike-share map pins with a station list, vet floor plan with a select): the discovered task names the pointer widget, and the differential does not look for the same-page equivalent before confirming. **16 FN:** 6 from crawl and workflow budgets (state cap 18 reached on every portal, workflow cap 12 on two), 3 from task proposals rejected by grounding (target names that do not exist verbatim, e.g. "⇆" or merged card text), 1 visited but not proposed, 5 inconclusive because the mouse agent could not complete (drag handle, unnamed pointer area, element covered by a sticky header, collapsed accordion field, submission not observed). Those 5 were withheld rather than guessed. 1 real detection miss: cinema showtimes, where only today's times are keyboard-reachable and the engine tested two of today's times. Repairs: 10 of 38 unverified. **heldout4 is now development data for any engine change** | `reports/explore/heldout4-first-run/` |
| T23 heldout4 **repeats** (same frozen engine, 2 repetitions, run before any Phase 5 engine change was tested on heldout4) | Reported separately from the first run, each as produced. **rep0: TP/FP/FN/TN 35/9/19/47, P 0.795, R 0.648, F1 0.714**, repairs 27/35, alternatives 33/35, $0.0262 per portal (max $0.0392), 450 s. **rep1: 38/9/16/47, P 0.809, R 0.704, F1 0.752**, repairs 27/38, alternatives 35/38, $0.0248 per portal (max $0.0323), 453 s. 0 exploration errors, 0 barriers unconfirmed on repeat. Repeats pooled: P 0.802, R 0.676, F1 0.734, repairs 54/73 (0.74), alternatives 68/73 (0.93). **Stability:** 12 of 115 pages changed outcome between the three runs; 34 of 54 blocked pages were found in all three and 40 in at least one. **Precision was lower in both repeats than in the first run:** the 6 first-run FP pages recurred (bike-share reserve is FP in all three), and 4 more appeared: pharmacy flu-jab (rep0), print shop business cards, tool library donate and volunteer (rep0 and rep1). All 4 are the same defect class as the first-run radio-card FPs: a plan step names the visible text of a styled native radio or checkbox. **Comparison, same pages:** the `phase3-freeze` engine gave TP/FP/FN/TN 22/4/32/46, P 0.846, R 0.407, F1 0.55, $0.0049 per portal (1 exploration error, cinema `LoopDetected`). Phase 4's gain is recall (+0.30 in the first run) at about 5x the AI cost | `reports/explore/heldout4-repeats/`, `reports/explore/heldout4-phase3-engine/` |
| Dev run 1 alt error: `repair/tuneup` | The right alternative was chosen, but `carry_values` copied the rehearsal's slider instruction "max" onto the alternative's "Service depth" dropdown, so the keyboard run failed. Generic fix: a `set_range` step records the value it reached ("Complete") as its effect, `carry_values` uses that value, and it never copies "max"/"min" | test `test_alternative_gets_the_value...` |

## Context Handoff (for downstream skills)

## Appendix A: Evidence Ledger
| Fact established | Source (`path:line` + exact text, or question asked + excerpt returned) | Confirmed by (files / research answer / both) |
|---|---|---|
| L1 Discovery is one call per state with a static observation | `backend/accesspath/explore/discover.py:276` `user = f"<untrusted_page_observation>\n{state.observation}\n</untrusted_page_observation>\nReturn the JSON now."` and `:279` `client.ask_json("discover", SYSTEM, user, max_tokens=900)` | files |
| L2 Observation text excerpt is 400 chars, observation capped | `backend/accesspath/explore/snapshot.py:194` `text = _clean(snap.text, 400)`; `:146` `max_chars: int = 3200` | files |
| L3 Validation rejects unmatched targets | `backend/accesspath/explore/discover.py:200-201` `if best is None or best_score < MATCH: return None, f"'{name}': target '{step.target}' does not exist in {state.id}"` | files |
| L4 norm strips symbols | `backend/accesspath/targeting.py:17` `_STRIP = re.compile(r"[^a-z0-9@.' ]+")`; `:26` `t = _STRIP.sub(" ", t)` | files |
| L5 TaskStep fields | `backend/accesspath/models.py:30-33` `action: StepKind`, `target: str`, `value: str \| None`, `milestone: str \| None` | files |
| L6 Shared perceivable-text matching | `backend/accesspath/targeting.py:3-6` "Both agents and the evaluator use this exact function … Matching uses only perceivable text … never ids, classes or ground truth." | files |
| L7 Closed step vocabulary | `backend/accesspath/models.py:22` `StepKind = Literal["fill", "select", "choose", "check", "set_date", "set_range", "activate", "drag"]` | files |
| L8 Investigation only after inconclusive | `backend/accesspath/explore/pipeline.py` `if self.opt.investigate and needs_investigation(report) and state is not None` ; `investigate.py` `return report.verdict == "inconclusive"` | files |
| L9 Investigation prompt biases pointer-only to activate | `backend/accesspath/explore/investigate.py` SYSTEM: "Custom controls marked pointer-only are operated with activate on their own label, except drag targets" | files |
| L10 Keyboard activation tries Enter, Space | `backend/accesspath/agents/keyboard.py` `activate_focused`: `keys: tuple[str, ...] = ("Enter", "Space")` | files |
| L11 Low-level action schemas | `backend/accesspath/models.py` `class MouseClick`, `class MouseMove` ("Move the pointer (hover)"), `class MouseDrag`, `class PressKey`, `class TypeText`, `class Scroll`, `class Wait` | files |
| L12 Policies | `backend/accesspath/browser/policy.py` `STANDARD_POLICY … allowed_keys=None` ("Browser-level chords are blocked"); `KEYBOARD_ONLY_POLICY … allow_mouse=False, allowed_keys=KEYBOARD_NAV_KEYS`; single printable keys allowed: `if not (len(key) == 1 and key.isprintable())` | files |
| L13 run_agent creates isolated contexts with run tokens | `backend/accesspath/orchestrator.py:80` `token = f"{run_id}-{mode.value}"`; `:91` `async with manager.isolated_context(allowed, task.allowed_path_prefix, init_scripts=init_scripts)` | files |
| L14 isolated_context signature | `backend/accesspath/browser/session.py:163-165` `async def isolated_context(self, allowed_origins: set[str], allowed_path_prefix: str \| None = None, *, read_only: bool = False, init_scripts…)` | files |
| L15 Verifier scoped to run token | `backend/accesspath/verify/verifier.py:4` "server_state: the benchmark application's own record of submissions for this run token" | files |
| L16 Verdict from analyze | `backend/accesspath/orchestrator.py:342` `verdict, reason, milestones, first_div, findings = analyze(task, std, kb)` | files |
| L17 group_context computed in describe | `backend/accesspath/browser/scripts.py:455` `group_context: groupContext(el),` | files |
| L18 Crawler hover probes | `backend/accesspath/explore/crawler.py:91` `hover: bool = True        # hover probes (dynamic exploration)`; `:225` `async def _hover(self, page: Any, ex: ActionExecutor, fp: str) -> bool:` | files |
| L19 Standard agent resolves by label rank | `backend/accesspath/agents/standard.py:38` `async def resolve(self, target: str, prefer: str \| None = None, group_ok: bool = False)`; `ranked = rank(target, cands)` | files |
| L20 Phase 3 held-out root causes | `RESULTS.md` §0.2 (locker: symbol names; fence: canvas; tuneup: slider planned as activate; warranty: same-name hover buttons; tour/fee-schedule: hover links; inspection FP: mouse-only step button) | files |
