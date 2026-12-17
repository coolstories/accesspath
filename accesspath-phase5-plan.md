# AccessPath Phase 5 (Functional Equivalence and Reliability): Implementation Plan
> Status: final (approved by the non-interactive checkpoint rules; execution log in §12)

> Grounding: the repository-intelligence server failed to connect in this session. The repository is local, so every
> fact below was read directly from the files or from the Phase 4 run reports (Appendix A). Nothing here relies on
> the indexed codebase.

## 1. Work item

The user's Phase 5 brief (2026-12-06), in 10 points: (1) semantic mapping between styled controls, labels, radio
groups, native inputs and their keyboard mechanisms; (2) search the page state for an equivalent control or path that
achieves the same verified outcome before confirming a barrier; (3) adaptive exploration budgets, with coverage
reported explicitly; (4) replace brittle text-based task validation with grounded identifiers, contextual matching and
bounded plan correction, and never silently discard a workflow; (5) standard-agent recovery for drags, obstructed
elements, scrolling, collapsed sections and dynamic controls; (6) test several meaningful outcomes per workflow; (7)
keep strict evidence, and distinguish confirmed barriers, accessible outcomes, partially accessible functionality,
unexplored states and inconclusive results; (8) investigate the remaining repair failures and keep repairs
choice-preserving; (9) targeted regression tests on every Phase 4 failure, then freeze before a new, independent
held-out set; (10) report the first run and repeats separately, compare against frozen versions, measure cost and
coverage, and target precision ≥ 95%, recall ≥ 85%, F1 ≥ 0.90.

**Constraints, carried over unchanged:**
- Do not redesign the product or add unrelated features.
- Do not weaken verification to raise recall.
- Prefer generalizable fixes to benchmark-specific ones.
- Keep every negative result.
- Every Phase 1–4 security and integrity rule still applies: OpenRouter only within the user's limit, local
  authorized origins only, synthetic data, no model-generated code executed, labels never reach agents, key scan before
  every commit.

**Order:** finish the running heldout4 repeats and the `phase3-freeze` comparison, then change the engine (brief,
first paragraph).

## 2. Context summary (Checkpoint 1)

**Repository:** one local repository (`GenHacks`): backend `backend/accesspath` (Python 3.11, FastAPI, Playwright),
frontend `frontend/` (React/TS), benchmark `benchmark/`. No other repository is involved (A1).

**Where each failure comes from** (the first heldout4 run, `reports/explore/heldout4-first-run`, after which heldout4 is
development data). Every row cites Appendix A.

| Phase 4 failure (count) | Component | Mechanism today |
|---|---|---|
| 4 of 6 FP: radio cards (native radio, input visually hidden, step names the card text) and an ARIA radiogroup named by its heading | `TaskStep.target` is visible text (A2). The keyboard agent's `do_choose` maps a target to a radio group only when the target scores ≥ EXACT against a `role=radio` candidate (A3). `do_activate` on card text Tab-sweeps for the text itself. `labelFor` maps a control to its labels, but nothing maps a label's descendant (`strong`, `svg rect`) to the control it stands for (A4) | Text → element, never element → form control it operates |
| 2 of 6 FP: a pointer widget with a keyboard equivalent on the same page (map pins + station list, floor plan + select) | `equivalent_route` only covers a holder whose value is set by keys (spinbutton, slider, text field), from `step.effect` (A5). `effect` is recorded by the operator only when exactly one other value-holding control changed (A6) | No outcome-level equivalence search before confirming |
| 6 of 16 FN: budgets | `ExploreOptions.max_states=18`, `max_workflows=12`, `crawl_time_budget_s=180` (A7). Every heldout4 portal hit 18 states (A8) | Fixed caps |
| 3 of 16 FN + 22 of 133 rehearsals: "rehearsal budget reached" | Rejected sketches are kept as intents for the operator (A9), but the operator refused every click on a control whose text it could not tell apart, and repeated this until its 30 calls ran out (A10, A11). Those 22 rehearsals used about 660 of the run's 1,844 calls; rehearsal ("operate") is 74% of AI cost (A12) | Operator plans must be text-identifiable, or the action is refused |
| 1 FN: visited, no task proposed | Discovery proposes only for states with form fields (`has_fields`) (A9) | No "not proposed" coverage record |
| 5 FN inconclusive: mouse agent could not complete (drag handle, covered by sticky header, collapsed accordion field, unnamed pointer area, missing submission) | `click_el` scrolls only off-screen targets and clears popups with Escape or an outside click. A sticky header over an in-view target ends in `obstructed` (A13). `do_drag` drags centre to centre once (A14) | Narrow recovery |
| 1 FN real miss: only today's showtimes keyboard-reachable | `option_variant` swaps another member of the first choice set the plan uses (A15). The pipeline runs up to `option_variants=4` variants, only for passing workflows (A16). A dimension the plan never touched (the day carousel) is never varied | Variants limited to controls in the plan |
| 10 of 38 repairs unverified | Of the 16 unverified records, 5 are on the FP pages; 2 are `drag` steps where `slider_keys` was applied but the keyboard agent still performs `drag`; 2 are `point` steps (documented limit); `roving_group` and `listbox_keys` fail on grids and listboxes (A17) | Item 1 removes the FP records. Drag steps need a keyboard path that targets the same value |

**Closest existing analogues (to extend, not replace):** `TaskStep.effect` and `KeyboardAgent.equivalent_route` (A5)
for item 2; `option_variant` and the pipeline's option-coverage stage (A15, A16) for item 6; `explore/coverage.py`
statuses (A18) for items 3 and 7; `as_intent` and `keep_intents` (A9) for item 4; `retest.outcome_preserved` (A19) for
items 2 and 8.

**Adjacent areas (default: follow-on, not added):**
- `api/app.py` `max_states`/`max_workflows` bounds (A7). In scope only to accept the new caps.
- The frontend's coverage display: in scope only for the new status words (item 7).
- `browser/executor.py` action schemas: not touched (items 1, 2 and 5 reuse existing actions).

**Domain invariants:**
- ✅ The AI proposes; the deterministic differential decides; a repeat confirms (A20).
- ✅ The keyboard agent may use only permitted keys. A target's identity may be known, but the agent must still
  *reach* it by keyboard (A3).
- ✅ A repair or an equivalent route counts only if the keyboard user ends with the same submitted result as the mouse
  user (A19).
- ✅ Ground-truth labels never reach the decision path (`test_ground_truth_isolation.py`).
- ⚠️ Plans name targets by perceivable text so both agents act on what a person sees. Item 4 adds an identifier as a
  disambiguation hint only. Text stays the primary key, so the keyboard agent is never handed an element it could
  not find as a person would (decision D2).

**External research:** none needed. Every change uses technology the codebase already uses (Playwright, DOM APIs, the
existing LLM client). The keyboard conventions relied on (one Tab stop per radio group, arrow keys within; labels
activate their control) are standard HTML and ARIA APG behaviour and already encoded in `do_choose` (A3).

**Ceremony level:** Large. Ten requirements across the crawler, discovery, operator, both agents, the analyzer, the
pipeline, repair and reporting, plus a new benchmark.

## 3. Approaches (Checkpoint 2)

| | Approach | Trade-off | Decision |
|---|---|---|---|
| A | **Extend the existing flows.** Add semantic-owner resolution to the shared browser script and use it in both agents, discovery and the operator. Grow `effect`/`equivalent_route` into an outcome-level equivalence search before confirmation. Make budgets adaptive in the pipeline and crawler. Give the operator grounded ids as hints. Extend the standard agent's recovery. Have the operator produce outcome variants. Extend the coverage statuses | Many touch points, each small. Keeps every Phase 4 guarantee and test | **Chosen**: highest rung on the reuse ladder |
| B | Make plans element-id based (CSS paths as primary targets) | Removes text ambiguity, but ids differ between sessions in dynamic pages. It would also let the keyboard agent act on elements a person could not identify, which breaks the fairness of the mouse/keyboard comparison | Rejected |
| C | Let the AI judge equivalence ("is there another way to do this on the page?") and accept its answer | Cheap to build, but the AI would decide a verdict, against the core principle (A20) | Rejected. The AI may *propose* candidate controls; the deterministic run decides |
| D | Raise fixed budgets (e.g. 40 states, 30 workflows) | Simple, but cost scales with them. Rehearsal is 74% of cost and the most expensive portal was already $0.033 (A12), so the < $0.05 target would be at risk | Rejected as the mechanism. Ceilings remain as safety limits inside A |

## 4. Selected approach: design by requirement

### WS1 Semantic control mapping (item 1)

- **Browser script** (`browser/scripts.py`): new `semanticOwner(el)`. Rules, in order:
  1. the element itself if it is a native form control or has a widget role;
  2. the nearest ancestor with a widget role (`radio`, `checkbox`, `switch`, `option`, `tab`, `menuitem*`, `button`,
     `link`, `gridcell`, `treeitem`);
  3. the nearest ancestor `<label>`'s `.control`, including `for=`.

  Each candidate descriptor gets `owner_fp` and `owner_role` when the owner is a different element. `labelFor`
  already exists (A4); this is its inverse.
- **Plan normalization** (`targeting.normalize_action`, used by discovery and the operator, A9 and A6): an `activate`
  or `point` on an element whose owner is a radio becomes `choose <group> = <option>`; on a checkbox or switch it
  becomes `check <label>`. The step keeps the visible text it was clicked by.
- **Keyboard agent:**
  - `do_activate`, `do_point` and `do_check` resolve the visible match to its owner before reaching, so the agent
    reaches the radio or checkbox, not the `strong` inside its label.
  - `do_choose`: when the target names a group (fieldset legend, `aria-labelledby` heading, radiogroup name), it enters
    through any member of that group and never treats the caption element as the control (pharmacy case, A3).
- **Evaluator** (`analysis/differential.py`): the "target not focusable" check is made on the owner, so the evidence
  names the control that matters.

### WS2 Functional-equivalence search before confirmation (item 2)

`run_differential` runs the standard and keyboard agents in parallel (`orchestrator.py`, `asyncio.gather`, A22), so
the keyboard run cannot read the mouse run's results live. The search is therefore a **second, targeted keyboard run**
after the analysis:

1. **Record what each mouse step achieved.** The standard agent snapshots form state after every step: named
   controls, value, checked, selected, `aria-valuenow`/`aria-checked`/`aria-selected`. The step's delta (holder label
   → value) is stored on the step trace as `delta`.
2. **Retry on a barrier.** When `analyze` returns `barrier_confirmed`, the orchestrator re-runs the keyboard agent once
   (option `equivalence`, default on). Each step carries `effect_set`, the standard run's delta for that step.
3. **Look for an equivalent.** On a barrier-kind failure, the keyboard agent's `equivalent_route` (A5), now
   generalised to `effect_set`, looks for *any* keyboard-reachable control on the current page state that produces
   the same delta:
   - a native select or listbox option;
   - a radio or checkbox with the same label;
   - a text, number or date field;
   - a spinbutton or slider.

   If one is found, the agent continues the plan.
4. **The outcome decides.** The retry clears the barrier only if it completes and its final submission equals the
   standard run's, with the same normalisation as `outcome_preserved` (A19). The verdict is then `no_barrier`, with an
   `equivalent` record (controls, keys). Otherwise the original verdict and evidence stand, and the attempted
   equivalents are added to the evidence. A clear still goes through the repeat run.
5. **No AI in the decision.** It plays no part in choosing equivalents.

### WS3 Adaptive budgets and explicit coverage (item 3)

- **Crawl:** stop when the in-scope frontier is empty, not at a fixed count.
  - Order the frontier: pages with forms or pointer-only controls first, then by depth.
  - Hard ceilings, all reported when hit: states 40 (the API's existing upper bound, A7), crawl time 300 s, and the
    exploration's AI cost, checked by the existing ledger.
  - The menu dedupe (Phase 4) already prevents repeated menus.
- **Workflows:** test every discovered task while within the cost and time ceilings.
  - Ordering is the existing round-robin, so each page gets one task first, then by uncertainty: pages with
    pointer-only controls or open choices first.
  - Cost ceiling: $0.045 per exploration, under the $0.05 target. When it is reached, each remaining task is recorded
    as `unexplored: budget`, never dropped.
- **Freed budget:** WS4 removes the refusal loops, which used about a third of all calls in the first heldout4 run
  (A11).
- **Coverage report** (`explore/coverage.py`, A18): pages known / visited / unvisited (with reason), tasks proposed /
  tested / untested (with reason), outcome variants tested, and budget used against each ceiling. It is shown in the
  summary and the UI.

### WS4 Grounded identifiers and bounded plan correction (item 4)

- **`TaskStep.anchor`** (new, optional): the `fp` of the element the operator or discovery acted on, plus its
  role/tag.
  - Both agents use it only to break ties among text matches ("the one at this anchor if it is among the matches").
  - Text and context stay primary, so a stale anchor degrades to today's behaviour.
  - The keyboard agent still has to reach the element by keys (invariant, D2).
- **Operator:** an action whose text cannot be told apart is accepted with the anchor instead of refused (A10).
- **Discovery validation:**
  - Contextual matching: normalized text, stripped glyphs, token containment against name, label, group and caption.
  - One bounded correction call (the existing `discover_retry`, A9) that receives numbered controls and may answer with
    numbers.
  - Anything still unmatched stays an intent for the operator, as today.
- **Never discard silently:** every proposal ends as tested, untested (with reason), or duplicate (with the id of the
  task it duplicates). A state with fields or pointer controls but no proposal gets one targeted re-ask, then a
  coverage record `not proposed`.

### WS5 Standard-agent recovery (item 5)

- **Obstruction by a sticky or fixed header or footer:** scroll so the target sits mid-viewport, then hit-test again
  (A13).
- **Not found inside collapsed content:** expand the `aria-expanded=false` controls and closed `<details>` on the
  page that contain the target (pointer click on the disclosure), then retry.
- **Drag:** on no change, retry with a slow multi-step path (`MouseMove.steps`), with HTML5 drag events, and with the
  drop point at the destination's inner edge (A14).
- **Dynamic controls:** after any step that changes the DOM, wait for stability (signature unchanged for 2 polls)
  before resolving the next target.

All of this is mouse-only behaviour a person would perform. It changes nothing for the keyboard side.

### WS6 Multiple meaningful outcomes (item 6)

- **Deterministic variants (existing):** keep `option_variant`, but vary every choice set in the plan, not just the
  first, still within `option_variants`.
- **Operator variants (new):** for a passing workflow whose submission has fields the plan never set through a choice
  (dates, quantities, selections), ask the operator to perform the task again with a different value for one such
  field ("same task, a different date"). Its trace becomes a variant plan that goes through the normal differential
  and repeat. At most 2 per workflow, within the cost ceiling.
- **Partial accessibility:** if the base passes and a variant is confirmed blocked, the page is *partially accessible*.
  It counts as a barrier and is reported with the outcomes that work and those that do not.

### WS7 Evidence categories (item 7)

`coverage.workflow_status` and the journey use exactly these statuses:

| Status | Meaning |
|---|---|
| `confirmed_barrier` | Confirmed and repeated |
| `accessible` | Verified pass |
| `accessible_via_equivalent` | Verified pass through another control (WS2) |
| `partially_accessible` | Some outcomes blocked (WS6) |
| `unexplored` | Budget, not proposed, or rehearsal failed |
| `inconclusive` | Tested, no attributable verdict |

The definitions stay strict: nothing unexplored or inconclusive is ever shown as accessible.

### WS8 Repairs (item 8)

- **Drag steps after a slider-key repair:** the keyboard agent's `do_drag` tries the value route. When the drag
  source has (or gains) a slider or spinbutton role, it uses arrow keys towards the `effect_set` value, then the outcome
  check applies.
- **Grid and listbox repairs:**
  - Re-examine `roving_group` and `listbox_keys` against the failed patterns, using fresh synthetic fixtures with those
    structures (grid of day/time cells, listbox of options built from `div`s).
  - Fix the transform where the shape is generic.
  - Leave `point`-on-canvas as a documented limit.
- **Repair prompt:** includes the form-state delta (WS2), so the model knows what the step must produce.
- **Unchanged:** the R16 outcome check and per-task verification.

### WS9 Regression, freeze, heldout5 (items 9 and 10)

- **Regression fixtures** (`benchmark/sites/t5-fixtures/`, no split): one per failure class in §2, written fresh from
  the class description, not copied from heldout4. Each has an oracle test and an engine test.
- **Development data:** dev1–4 and **heldout4 (now dev5)**.
- **Freeze and evaluate:**
  1. Tag `phase5-freeze`.
  2. **heldout5:** fresh authoring agents with the same brief and restrictions as heldout4, ≥ 10 portals, ≥ 50
     blocked, ≥ 50 accessible negative controls (counted by the authors, and checked against the truth notes),
     committed before any run.
  3. First run, then 2 repeats, reported separately.
  4. Compare against `phase4-freeze`, `phase3-freeze` and axe.

## 5. Task breakdown

Estimates: *Traditional* means written by hand; *Agentic* means on Claude Code with steering. The basis is comparable
Phase 4 changes (combobox, slider, iframe support: about 1 day traditional, 2 h agentic each).

| ID | Task | Acceptance criteria | Trad. | Agentic |
|---|---|---|---|---|
| P0 | Finish heldout4 repeats and the `phase3-freeze` comparison; RESULTS section | Repeats reported apart from the first run; Phase 3 numbers on heldout4; committed | 0.5 d | 0.5 h |
| T1 | t5 regression fixtures + oracle tests for every §2 failure class (radio cards with hidden inputs, ARIA radiogroup named by heading, svg-in-label radios, pointer widget + same-page select/list, sticky header over a field, accordion-hidden field, slow drag handle, multi-day showtimes, checkbox whose name equals its label text, drag decision slider) | Oracle proves each label; engine tests written *before* the fixes, and they fail | 1.5 d | 2 h |
| T2 | WS1 semantic owner (script, normalize, keyboard, evaluator) | Radio-card, svg-label and heading-named-group fixtures: `no_barrier`; existing radio and checkbox barrier tests still confirmed | 1.5 d | 2 h |
| T3 | WS2 form-state delta + equivalence search + outcome decision | Map-pins + list and floor-plan + select fixtures: `accessible_via_equivalent` with an equal submission; an equivalent that yields a different value does not clear the barrier (test) | 2 d | 3 h |
| T4 | WS4 anchors, operator acceptance, contextual matching, re-ask, never-discard records | Ambiguous-checkbox fixture rehearses to completion; every proposal has a final status (test over a pipeline run) | 1.5 d | 2 h |
| T5 | WS5 standard recovery | Sticky-header, accordion and drag fixtures: standard completes; no change to keyboard results on the dev sets | 1 d | 1.5 h |
| T6 | WS3 adaptive budgets + coverage report | Shop fixture and a 30-page synthetic fixture fully crawled within ceilings; coverage block lists every unvisited page and untested task with a reason; cost ceiling enforced (test with a fake ledger) | 1.5 d | 2 h |
| T7 | WS6 every-choice-set variants + operator outcome variants + partial status | Multi-day fixture: today passes, another day is confirmed blocked, page `partially_accessible` | 1.5 d | 2 h |
| T8 | WS7 statuses in coverage, journey, summary, UI | vitest + e2e updated; no unexplored/inconclusive item shown as accessible | 1 d | 1.5 h |
| T9 | WS8 drag value route, grid/listbox transforms, prompt delta | Drag-slider and grid fixtures: repair verified with an equal outcome; canvas stays unverified | 1.5 d | 2 h |
| T10 | Dev runs on dev1–5, iterate; docs (ARCHITECTURE, LIMITATIONS, DEVELOPMENT_LOG, plan §8) | No regression against Phase 4 dev numbers; all suites pass; key scan; commit | 1 d | 3 h |
| T11 | Tag `phase5-freeze`; heldout5 authored by fresh agents; committed | 278-style oracle pass; isolation test; generators reproducible | 1 d | 1.5 h |
| T12 | heldout5 first run, repeats, comparisons, RESULTS | Reported against the targets, negative results kept | 0.5 d | 3 h |

## 6. Sequencing and critical path

P0 → T1 → {T2 → T3} → T4 → T5 → T6 → T7 → T8 → T9 → T10 → T11 → T12.

- T2 comes before T3: equivalence needs owners to map holders.
- T4 comes before T6: freed rehearsal budget makes adaptive budgets affordable.
- T5 and T9 are independent but share the drag work, so they run in this order.
- Critical path: T1 → T2 → T3 → T6 → T10 → T11 → T12.

## 7. Cross-cutting concerns

- **Verification integrity:**
  - Every new pass path (equivalent control, variant) requires a verified submission equal to the mouse user's.
  - Every new status is shown honestly.
  - Repeat confirmation is unchanged.
- **Cost:**
  - A hard per-exploration ceiling of $0.045, enforced by the existing ledger (`BudgetExceeded`, A21), with coverage
    reporting what was left.
  - The OpenRouter limit is set by the user.
- **Security:**
  - No new network access; same authorized origins.
  - Anchors are CSS paths read from the page and used only as selectors within it (same as Phase 4 `fp`).
  - No model-generated code is executed. Operator variants use the existing validated action schema.
- **Backward compatibility:**
  - `TaskStep.anchor` and `effect_set` are optional.
  - Stored Phase 4 results still load: the e2e fixtures are kept.
- **Observability:** coverage block + notes per equivalence, variant and recovery.
- **Data migration:** none.
- **Rollback:** each workstream is behind an `ExploreOptions` flag (`equivalence`, `adaptive_budget`,
  `outcome_variants`), so ablations stay possible.
- **Performance:** the time ceiling is reported; mean wall time per portal is a reported metric.
- **Docs:** ARCHITECTURE, LIMITATIONS, BENCHMARK_AUTHORING (heldout5), DEVELOPMENT_LOG, RESULTS.

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| The equivalence search clears real barriers (lower recall, or a false "accessible") | The outcome must equal the mouse submission. Negative-control test: an equivalent with a different value does not clear. Dev runs check that TP do not fall |
| Owner mapping hides a genuinely mouse-only card (a `div` styled as a card with no form control) | An owner exists only for native controls or widget roles. A plain `div` has no owner, so existing barrier tests must stay confirmed |
| Larger budgets raise cost above target | Hard cost ceiling; refusal loops removed first (T4); cost per portal reported |
| Tuning on heldout4 (now dev5) leaks into the heldout5 evaluation | heldout5 written after `phase5-freeze` by fresh agents that cannot read engine, plans, reports or existing portals; fixtures are generic classes, not copies |
| Operator variants pick an outcome the site does not offer | A variant is tested only if the operator completes it with a verified submission; otherwise it is recorded as `unexplored` |

## 9. Open questions

- ❓ Should `partially_accessible` count as one barrier page or weigh by outcomes? **Assumption:** one blocked page,
  consistent with the truth format ("only some meaningful choices are keyboard-reachable" is labelled blocked).
- ❓ Is $0.045 the right ceiling? **Assumption:** yes, leaving margin under the $0.05 target.

## 10. Scope boundary

- **MVP:** WS1–WS9 as above.
- **Follow-on (not in Phase 5):** screen-reader semantics beyond the keyboard; visual-only cues; mobile/touch;
  verified repairs for `point`-on-canvas.

## 11. Assumptions and checkpoint decisions

The run is non-interactive: the user said "Do not stop at planning. Implement…" and "push all the way through".

- **Checkpoint 1:** the context summary above is accepted as written.
- **Checkpoint 2:** approach A, extending the existing flows (§3), is chosen as the highest rung on the reuse ladder.
  - B and C are rejected for fairness and principle.
  - D is rejected for cost.
- **Checkpoint 3:** the plan proceeds as sequenced.
- **D1:** heldout4 becomes development data (dev5) once engine work begins. This is recorded in the execution log and
  in RESULTS.
- **D2:** anchors are tie-breakers, never primary targets.

## 12. Execution log

| Step | Result | Evidence |
|---|---|---|
| Plan written | Research from files and the Phase 4 reports (Appendix A); engine unchanged while P0 runs | this file |
| T1 fixtures (before any engine change) | `benchmark/tools/t5_fixtures.py` generates 12 fixtures in `benchmark/sites/t5-fixtures/`, written from the failure classes, not copied from heldout4: radio-cards, radio-svg, aria-radios (a Continue step moves focus to the group's `tabindex=-1` heading), div-cards (blocked control: no owner), pins-select / pins-partial (equivalent with the same / a different outcome), sticky, accordion, drag-decision, showtimes, consent, day-grid. Oracle `test_t5_fixtures_oracle.py`: **27 passed**. Engine tests `test_phase5.py` on the frozen engine: **5 failed, 4 passed**. The failures reproduce the Phase 4 classes: radio cards and svg radios "not focusable by Tab"; heading-named group "no effect"; pins-select "not focusable" (no equivalence search); sticky "covered by header". The 4 that pass already: div-cards and pins-partial stay confirmed; drag-decision (the standard agent drags; the barrier is confirmed); showtimes with an explicit other-day plan is confirmed (the gap is variant generation, WS6) | `test_phase5.py`, `test_t5_fixtures_oracle.py` |
| P0 | Committed the T1 material and the heldout4 run on the `phase3-freeze` engine (cdaf427) before any engine change. Engine work happens on branch `phase5` in a separate worktree, so the still-running heldout4 repeats (frozen Phase 4 engine, main tree) are untouched | `git log` |
| T2 WS1 semantic owner | `browser/scripts.py` `semanticOwner` / `radioGroupKey`: each descriptor carries `owner_fp`, `owner_role`, `owner_name`, `radio_group`. Keyboard agent: `caption_only` (a heading or `tabindex=-1` caption the page focused is never accepted as a step's control, even with an exact text match); `_via_owner` operates the radio or checkbox a caption or card stands for (Tab into the group, arrows to that radio, Space; or Tab to the checkbox, Space). Radio, svg-label and heading-named-group fixtures: `no_barrier` with equal outcomes; div cards stay confirmed. One regression in the full suite (a roving-group repair whose radios expose no checked state); fixed by accepting a visible selection when the radio has no checked state. Suite: 501 passed before the fix, then the repair tests 7/7 | `agents/keyboard.py`, `test_phase5.py` |
| T3 WS2 equivalence | Standard runs record a per-step form-state delta (`form_delta`, holders keyed field/radio/check/range; hidden inputs excluded). On `barrier_confirmed`, `run_differential` re-runs the keyboard agent once with `effect_set` per step and `equivalence` on. The keyboard agent then tries (a) every holder the mouse step changed, set to the same value, else (b) a select/datalist offering the step's target, or a radio/checkbox caption. The barrier clears only if the re-run reaches `no_barrier` AND its submission equals the mouse user's (normalised as `outcome_preserved`). The report keeps the original failure in `equivalent` / `metrics.equivalence_attempt`. A clear goes through the pipeline repeat like a barrier. pins-select: `no_barrier`, outcome `{"station": "old mill"}`; pins-partial (list lacks the station): stays confirmed | `orchestrator.py`, `agents/keyboard.py` |
| T5 WS5 recovery | Standard: a target covered by a sticky/fixed bar (`hit_test.top_fixed`) is scrolled to mid-viewport and hit-tested again; a target inside a collapsed section is revealed by its `revealers` (closed-details summary, `aria-controls`, `aria-expanded=false` header), else a bounded search of up to 4 collapsed disclosures, each closed again if it did not show the target. Keyboard (symmetric): the same revealer is reached by Tab and opened with Enter/Space; if it cannot be, the failure is reported on THAT control. Sticky and accordion fixtures: standard completes, `no_barrier` | `agents/standard.py`, `agents/keyboard.py` |
| T4 WS4 anchors | `TaskStep.anchor` (fp). The operator now accepts a same-text control with an anchor instead of refusing (heldout4 first run: **501 refusals** "cannot be told apart"). Both agents use the anchor only among matches scoring as well as the best; the keyboard agent demotes the other exact matches (except the anchor's own semantic owner), so an accessible twin can never stand in for the control the mouse user used. Discovery: a state with fields and no proposal gets one targeted re-ask, then a `not proposed` record. New fixture `twin-reserve` (a button and a click-only div both named "Reserve"): anchor on the div gives `barrier_confirmed`, on the button `no_barrier` | `explore/operator.py`, `agents/base.py`, `explore/discover.py` |
| T6 WS3 budgets | Ceilings, not targets: states 40, crawl 300 s, workflows 20 (the API's bounds), AI cost $0.045 per exploration (`over_cost`, checked before every rehearsal and investigation). Frontier: breadth first, form pages first within a depth. Workflow-ceiling and cost-ceiling leftovers are `unexplored` records with the reason. Coverage gains `pages`, `tasks`, `budget` (`ceilings_hit`), `not_proposed`, `outcome_variants`. API/UI defaults 40/20. Ablation `full-phase4` reproduces the Phase 4 configuration on this engine | `explore/pipeline.py`, `explore/crawler.py`, `explore/coverage.py` |
| T7 WS6 outcomes | `option_variants` varies every choice set (one variant each, within `option_variants`). New operator outcome variants: for a passing task whose submission holds a value the plan never set and that is a choice, not personal text (`free_choice`), the operator performs the task again with a different value; the trace is tested like any task and counts only if the mouse user's submission really differs. A confirmed variant makes the base task `partially_accessible` | `explore/pipeline.py` |
| T8 WS7 statuses | `coverage.workflow_status` returns exactly `confirmed_barrier`, `accessible`, `accessible_via_equivalent`, `partially_accessible`, `unexplored`, `inconclusive` (a barrier seen once or not reproduced is inconclusive). Journey wording covers partial and equivalent. UI coverage table and labels updated; vitest 23/23, tsc clean | `explore/coverage.py`, `explore/journey.py`, `frontend/src/pages/Exploration.tsx` |
| T9 WS8 repairs | The replayed drag in `keyboard_drag` and `slider_keys` now honours pointer capture (moves and release go to the element that captured the pointer, as with a real mouse); `slider_keys` falls back to dragging the handle when a press on the track does not move it. Keyboard `do_drag` on a slider-role source arrows the handle toward the visible destination. The repair prompt states the mouse step's form-state delta. drag-decision with `keyboard_drag` or `slider_keys`: `no_barrier` with the user's decision preserved; day-grid with `roving_group`: preserved | `repair/transforms.py`, `agents/keyboard.py`, `repair/sandbox.py` |
| T5 drag recovery, T4 drop anchors | The mouse agent brings both ends of a drag into view and, if a quick drag does nothing, retries slowly (press, hold 350 ms, 30 moves; `MouseDrag.steps` / `hold_ms`, validated like every action). A drop destination with no text, or the same text as another element, is grounded by `value_anchor` instead of being refused (first run: 12 "drop destination" refusals). New fixture `hold-drag` (long-press drag onto a textless box): mouse completes, keyboard barrier confirmed | `browser/executor.py`, `agents/standard.py`, `explore/operator.py` |
| Full suite on the T2–T8 code | 670 passed, 3 failed, 3 skipped. Two failures were expectations (the new `full-phase4` ablation; new `TaskStep` fields in a planner test). The model-output paths still whitelist `action`/`target`/`value`, so a model cannot supply an anchor (checked). **One real regression:** on a page whose hidden tab panel holds a field with the same name as the visible tab ("Plan"), the mouse agent revealed the panel by clicking the tab, then clicked the tab again with no effect. Fix: reveal only when no visible element matches as well as the hidden one | `agents/standard.py` |
| T10 dev5 repair replay (deterministic, no model calls) | Every unverified first-run repair spec re-applied on the new engine (`probes/replay_repairs.py`). Fixed without a model: dental time picker and coaching cards (`roving_group` now verifies); museum tickets, pharmacy refill, vet appointment and vet boarding are no longer barriers at all (WS1/WS2; vet boarding is passable by the page's own select). Four generic transform defects found and fixed: (1) `keyboard_drag` prepared only the FIRST element its destination selector named (a 3-slot ranking failed at slot 2); (2) `open_on_focus` named on a trigger button ignored the `:hover` rule on its container (now the nearest ancestor with one, up to 4 levels); (3) `roving_group` left page Tab handlers active inside the group, so a list that cycles Tab became a trap after the repair (a roving group is one Tab stop: Tab now leaves it); (4) `slider_keys` on a slider that snaps to coarser values than one step and exposes no `aria-valuenow` never left its notch (stride widens until the value changes; moves are checked a frame later for async renders). The keyboard agent's slider drag stops only when neither position nor exposed value changes. With these, tools wishlist, council speaking, ferry group and bikeshare top-up verify with the outcome preserved; family trail verifies with `make_button` on the accordion headers. Tests: `test_dev5_repairs_verify_and_keep_the_users_choice` (4 cases), snap-slider fixture | `repair/transforms.py`, `agents/keyboard.py` |
| **Negative finding: outcome check ignored "session" fields** | `retest._outcome` dropped every submitted key matching `session` (meant for session ids). A booking whose CHOICE is named `session` (museum family trail) was therefore compared without it, in Phase 4 as well, so a repair that booked a different session would have counted as preserving the outcome. Narrowed to `session_id`/`session_key`/`sessid`/`sid`; test `test_a_chosen_session_is_part_of_the_outcome_but_a_session_id_is_not`. Phase 4 repair figures are left as measured; this limitation applies to them | `analysis/retest.py` |
| P0 done: heldout4 repeats | Repeats on `phase4-freeze` finished and were committed on master before the engine branch was merged (11eac2c): rep0 P 0.795 / R 0.648 / F1 0.714, rep1 P 0.809 / R 0.704 / F1 0.752 (`accesspath-phase4-plan.md` §8 T23). Merge 7714054 | `reports/explore/heldout4-repeats/` |
| T10 dev5: repeat-run FPs | The repeats added 4 FP pages. On the new engine: print-shop business cards and tool-library donate now clear by the same-outcome equivalence route. Two needed new generic keyboard behaviour, both standard WAI-ARIA patterns: (1) a listbox using `aria-activedescendant` (focus stays on the listbox; arrow keys move the active option; Space toggles it): composite navigation now follows the active descendant, and its option is activated with Space then Enter (a combobox's text input keeps Enter only); (2) a date grid with roving tabindex: the observer now gives a `td` in a `role=grid` table its implicit `gridcell` role (an untabbable `td` can still be pointer-only), and the agent steers with the arrow key pointing at the target cell on screen (two-dimensional), before the one-axis sweeps. The bike-share reserve FP (present in all 3 runs) was a combobox input that drives an always-visible listbox: when a composite is controlled from outside (`aria-controls`/`aria-owns`), the agent Tabs to the controller and arrows from there. Blocked twins with the same markup and dead keys (`dead-listbox`, `dead-grid`, `dead-combo`) stay `barrier_confirmed`. Also corrected my own new evidence: "focus returned" is now recorded only after `no_effect`/`value_not_set` (the target was reached), never after a failed Tab sweep, where focus position means nothing | `agents/keyboard.py`, `browser/scripts.py`, `agents/base.py`, `test_phase5.py` |
| T10 dev run 1, dev1–3 and dev4 (engine eb9c1a0) | **dev1–3: TP/FP/FN/TN 15/0/0/25 (P = R = F1 = 1.0)**, keyboard-unreachable pages 6/0/0, alternatives 14/15, repairs 14/15, $0.0051 per portal (max $0.0111), 179 s, no ceiling reached. **dev4: 9/0/0/13 (1.0)**, unreachable 4/0/0, alternatives 9/9, repairs 7/9, $0.0097 per portal (max $0.0127), 294 s. Same detection as Phase 4's best runs (no regression from the larger budgets and new routes); cost per portal unchanged on dev1–3. Misses: school enrolment alternative not found (1); repairs: permits fence (a point on a canvas, rejected by the outcome check, documented limit), and two drag repairs (gym session, permits dumpster) whose right spec was rejected in the run although it verifies in isolation. **Cause found: my own WS4 change.** The keyboard agent accepted only the exact element of a drag's `value_anchor`, which is often the drop zone's inner label; after the repair the zone itself is the control. Fix: `value_anchor` now goes through the same tie-break as `anchor`, which keeps the anchor's semantic owner. Test `test_a_drop_anchor_on_the_zones_inner_label_still_accepts_the_zone_itself`. dev5 run 1 was stopped 4 minutes in (it started 81 s before this fix was written, so its engine version was ambiguous) and restarted on the fixed engine | `reports/explore/phase5-dev/run1-dev123`, `run1-dev4` |
| T10 dev run 1, dev5 (engine 9085ffd) | **dev5 (heldout4, development data): TP/FP/FN/TN 45/2/9/59, P 0.957, R 0.833, F1 0.891**; keyboard-unreachable pages 13/0/1; alternatives 39/45; repairs 39/45; $0.0279 per portal (max $0.0406); 587 s per portal; no ceiling reached; evidence 70 confirmed, 116 accessible, 4 accessible via equivalent, 3 partially accessible, 21 inconclusive, 2 unexplored. Same pages on `phase4-freeze`: first run P 0.864 R 0.704 F1 0.776; repeats F1 0.714 and 0.752 (these are development numbers now; they are not a held-out claim). **FPs (2), both engine bugs, fixed:** cinema rsvp, an inline APG listbox whose options are always visible: the agent took visible options for an open popup and never pressed ArrowDown; tools bench-booking: the equivalent route stalled on a canvas click that had changed nothing for the mouse user (a no-op pointer gesture is now not repeated; the barrier still clears only on an equal submission). **FNs (9):** 7 were `inconclusive` because the plan the operator produced did not replay: (a) the operator's change feedback was the first 240 characters of the whole page (page text collapsed into one line), so it never saw error messages; (b) it repeated identical no-change actions up to 15 times; (c) it typed real-world values that a synthetic autocomplete does not offer; (d) drawing on a canvas is invisible to the DOM, so a signature that worked was pruned from the plan; (e) `choose` under a question caption clicked another question's same-text option; (f) the hit test called an element in view when only its top edge was, so a below-the-fold header was never scrolled to; (g) a ring-shaped SVG part was clicked in its empty middle; (h) a symbol-only name ('⇆') could never be matched, nor replaced by the operator's name. All fixed generically, each with a test naming the dev5 page. Not fixed: bike-share suggest (an unlabelled grid map is not perceivable as a drop target), cinema seats (the operator chose standard seats; recliner and wheelchair spaces are click-only; the outcome variant now asks for a different KIND of choice). One test (focus taken back) had its expectation widened: when the page's race lets the radio be chosen first, the barrier is now confirmed at the lookup's click-only suggestion (the real cause) where it used to be inconclusive | `reports/explore/phase5-dev/run1-dev5` |
| T10 dev run 2, dev5 (engine 0f1d61d) | **dev5: TP/FP/FN/TN 49/2/5/58, P 0.961, R 0.907, F1 0.933** (run 1: 0.891); 1 page not discovered (museum image-request); alternatives 45/49; repairs 41/49; $0.0293 per portal (max $0.0383); 616 s; no ceiling reached; evidence 78 confirmed, 131 accessible, 6 accessible via equivalent, 2 partially accessible, 10 inconclusive (run 1: 21), 1 unexplored. Every run-1 target now right (bike-share report, dental history, museum research room, print-shop proof, recycling trade permit, vet surgery consent; cinema rsvp and tools bench booking no longer FPs). Flips the other way: **dental consent FP** (truth: passable, an APG tab switches between a canvas signature pad and a typed signature; now that drawing counts as an effect the canvas route is a confirmed barrier while the typed route passes; the submissions differ (`signature: drawn` vs `typed`), so equivalence by equal outcome cannot clear it; deciding that a different input METHOD is not a different CHOICE would need a judgement the engine does not make, so this is kept and documented, not tuned); **tools donate FP** (a key press on a star icon: the mouse user's click checked and focused its hidden radio; the keyboard agent now operates that radio with its own keys before pressing; fixed); **dental register FN** (inconclusive: '14' scrolled out of the day list, and the click recovery pressed Escape and closed the list; the standard agent now scrolls the list with the wheel first; fixed); **cinema preorder FN** (inconclusive: the operator clicked '−' 20 times calling it '+'; it is now told when the name it gives is another control's label; fixed). Not fixed: bike-share suggest, cinema seats, vet refill (operator still did not complete in this run) | `reports/explore/phase5-dev/run2-dev5` |
| T10 dev run 3, dev1–3 and dev4 (engine a92bbff) | **dev1–3: 15/0/0/25 (1.0)**, repairs 15/15, alternatives 15/15, unreachable 6/0/0, $0.0051 per portal. **dev4: 8/0/1/13 (P 1.0, R 0.889)**, repairs 7/8, alternatives 8/8, $0.0115. The dev4 FN (cowork locker, inconclusive) is deterministic: the plan activated the middle radio of an unchecked native group, which is never a Tab stop; the keyboard agent now operates any grouped radio through its group (one Tab stop, arrow keys), and the barrier is confirmed at the real cause, the click-only '+' stepper. Test `test_activating_a_native_radio_goes_through_its_group`. dev5 run 3 was stopped 1 minute in (the fix was written 33 s after it started) and restarted on the committed engine | `reports/explore/phase5-dev/run3-dev123`, `run3-dev4` |
| T10 dev run 3, dev5 (engine 6590877) | **dev5: 50/2/4/59, P 0.962, R 0.926, F1 0.943**; discovery 1.0; unreachable 13/0/1; alternatives 45/50; repairs 41/50; $0.0294 per portal (max $0.0399); no ceiling reached. Fixed since run 2 and right this run: dental register, cinema preorder, tools donate. FPs: **dental consent** (drawn vs typed signature; documented limitation, unchanged), **tools bench booking** (back: the equivalent route typed '11:00' into the Start list and '14:00' under a second later, and native type-ahead read one search '11:0014:00'; the keyboard agent now pauses before a new type-ahead choice, as a person does; fixed, deterministic replay). FNs: **vet surgery consent** (back: a press-and-release in one spot on a canvas leaves no line, so the rehearsed in-place drag was judged to have no effect and minimised away; when it changes nothing, a stroke is drawn across the pad; fixed, deterministic replay; the canvas timeline in bench booking keeps its in-place replay, which takes effect first), vet refill (operator did not complete in its budget), bike-share suggest and cinema seats (unchanged, see run 1) | `reports/explore/phase5-dev/run3-dev5` |
| T10 dev run 4, all dev splits (engine b869aee) | **dev1–3: 15/0/0/25** (repairs 15/15, alternatives 13/15); **dev4: 9/0/0/13** (repairs 8/9, alternatives 9/9; the run-3 FN fixed); **dev5: 48/1/6/60, P 0.980, R 0.889, F1 0.932**; unreachable 13/0/1; **repairs 37/48 (0.77, below the 0.80 target), alternatives 41/48 (0.85, below 0.90)**; $0.0282 per portal (max $0.0360); 622 s; no ceiling. Bench booking FP and vet surgery consent FN fixed as replayed. Remaining FP: dental consent (documented). FNs: bike-share top-up (operator ran out of rehearsal budget), museum research room (operator gave up on the wrong page), cinema seats, bike-share suggest, vet refill (operator), **pharmacy travel clinic** (deterministic: slots load 300 ms after the region is chosen; the keyboard agent looked once and called the slot not found, the standard agent looks three times 300 ms apart; both now wait alike, and the slot is a confirmed barrier). Repairs compared across runs 2–4: most failures repeat on the same pages. **Fixed: roving_group gave cards role=radio without aria-checked**, so after the arrow key chose a card, Enter changed nothing and verification failed (bin replacement and coaching now verify with the exact outcome). Not fixed, documented: controls inside a canvas or pixel region (tooth chart, table plan, signature pad) have no generic DOM repair; multi-control repairs where the AI fixes one picker of three (dental date of birth) and repeats itself | `reports/explore/phase5-dev/run4-*` |
| T10 dev run 5, all dev splits (engine ee48cac) — last development run | **dev1–3: 15/0/0/25 (1.0)**, repairs 15/15, alternatives 14/15, $0.0052; **dev4: 9/0/0/13 (1.0)**, repairs 8/9, alternatives 9/9, $0.0109; **dev5: 50/1/4/60, P 0.980, R 0.926, F1 0.952**, discovery 1.0, unreachable 13/0/1, **repairs 40/50 (0.80)**, alternatives 43/50 (0.86), $0.0260 per portal (max $0.0337), no ceiling, 0 errors. FP: dental consent (documented). FNs: bike-share suggest, cinema seats, vet refill (all documented as operator or perception limits), recycling bulky-book (rehearsal budget reached; caught in runs 2–4). Wrong alternatives: 3 of 7 offered the blocked page itself (a task on the same page that passes by choosing something else); alternatives are now searched on other pages only (no truth label in any set names its own page as the alternative). That change was made after this run and is **not measured on development data**; it cannot change a verdict (the search runs after the verdict). The other 4: a general contact page offered where the truth has none (bike-share ×2), and an alternative page not found (dental register, print-shop flyers) | `reports/explore/phase5-dev/run5-*` |
| Focus taken back | When a keyboard step fails and focus is afterwards on a control used at an EARLIER step, the step evidence records `focus_returned_to`, the finding says so ("that earlier control takes focus back"), and the repair prompt points the model at that control. Seen on recycling trade-permit (an address lookup that refocuses itself while its suggestions are open; the failure showed at the next step, and every first-run repair targeted the wrong control). Fixture `refocus-lookup` | `agents/base.py`, `analysis/differential.py`, `repair/sandbox.py` |
| T11 freeze and heldout5 | `phase5-freeze` = abe4703 (merge of `phase5`). Authoring rules for heldout5 added to `BENCHMARK_AUTHORING.md` after the freeze (a71e211). Four fresh agents, each given only that file, wrote 12 portals (zoo, credit union, observatory, university, hotel, campsite, donor, insurer, venue, botanic, courier, removals): 121 workflow pages (56 blocked, 65 passable) and 11 keyboard-unreachable pages, with generators and oracle tests. Checked before commit: oracle tests with the existing ones 291 passed; no served page names its label or loads anything external; author transcripts show no reads of engine code, plans, reports, earlier portals or truth files. Committed c28c37c before any run | `benchmark/heldout5_truth.yaml`, `benchmark/sites/h5-*` |
| T12 heldout5 first run (engine == `phase5-freeze`, run at c28c37c) | **TP/FP/FN/TN 42/1/14/64, P 0.977, R 0.750, F1 0.848**; repairs 30/42 (0.71); alternatives 39/42 (0.93); $0.0285 per portal (max $0.0395); 0 errors; discovery 1.0; unreachable 11/1/0 (confirmed 8/0/3); no ceiling. axe-core on the same pages: lenient P 0.571 R 0.214; keyboard rules 0/56. Targets met: precision, alternatives, cost. Not met: recall, F1, repairs. Of 14 FNs, 10 are abstentions because the mouse user did not finish (file drop zones, a day named only by its number, a masked field, overlays, plan labels not on the page, unobserved submissions), 3 because the keyboard user's submission was not observed, 1 called accessible (moving day: variants never left the first week). FP: campsite star radiogroup (keyboard agent did not set the value). Committed 6eee2de. No engine change follows | `reports/explore/heldout5-first-run/`, RESULTS.md |
| T12 heldout5 repeats (same engine, started after the first run was committed) | **rep0: 42/1/14/63, P 0.977, R 0.750, F1 0.848**, repairs 32/42, alternatives 39/42, $0.0278 per portal (insurer $0.0458 crossed the $0.045 ceiling after all its tasks were tested); 1 passable page not discovered. **rep1: 41/1/15/64, P 0.976, R 0.732, F1 0.837**, repairs 30/41, alternatives 36/41 (0.88), $0.0295. 0 errors. 13 FNs and the campsite FP recur in all three runs. Reported separately from the first run | `reports/explore/heldout5-repeats/`, RESULTS.md |

## Appendix A: Evidence Ledger
| # | Fact established | Source | Confirmed by |
|---|---|---|---|
| A1 | Single local repo: backend `backend/accesspath`, frontend, benchmark | directory listing; `wc -l` over `agents/`, `explore/`, `analysis/`, `browser/` | files |
| A2 | Plan targets are visible text | `models.py:26` ("One semantic milestone. Targets are described by the text a sighted user sees."); `models.py:31` (`target: str = Field(min_length=1, max_length=200)`) | files |
| A3 | Keyboard `do_choose` enters a radio group only when the target scores ≥ EXACT against a radio candidate whose group label differs; otherwise it reaches the target text itself | `agents/keyboard.py:626-638` ("radios = [c for c in await self.obs.candidates() if c.visible and c.role == \"radio\" and c.group_label and score(step.target, c) >= EXACT") | files |
| A4 | `labelFor` maps a control to its visible label (control → label only) | `browser/scripts.py:520-525` ("function labelFor(fpSel) { const el = byFp(fpSel); if (!el \|\| !el.labels) return null;") | files |
| A5 | `equivalent_route` handles holders set by arrow keys or typing, from `step.effect` | `agents/keyboard.py:353` `equivalent_route` ("if d.role in {\"spinbutton\", \"slider\", \"scrollbar\"}" … "if d.editable or d.tag in {\"input\", \"textarea\"}"); `models.py:36-38` (`effect: dict[str, str] \| None = None`) | files |
| A6 | Operator sets `effect` only when exactly one other value-holding control changed | `explore/operator.py:545` ("if step.action in {\"activate\", \"point\", \"press\", \"drag\"} and len(others) == 1") | files |
| A7 | Fixed caps: `max_states: int = 18`, `max_workflows: int = 12`, `crawl_time_budget_s: float = 180.0`; API bounds `le=40`, `le=20` | `explore/pipeline.py:39-48`; `api/app.py:70-71` | files |
| A8 | Every heldout4 portal crawled 17–18 states (cap reached) | first-run `latest.json` graph state counts (per-portal printout: "states 18") | reports |
| A9 | Discovery: one AI call per state `has_fields`; second pass only when all proposals named missing controls; rejected sketches kept as intents (`keep_intents`) | `explore/discover.py:311` ("targets = [s for s in graph.states if … has_fields(snapshots[s.id])]"); `:356` ("if missing and len(missing) == len(items):"); `:374` ("wf = as_intent(item, state, why) if keep_intents else None") | files |
| A10 | Operator refuses targets it cannot tell apart by text | `explore/operator.py:361` ("that control cannot be told apart from others with the same visible text; choose another control or approach") | files |
| A11 | 22 of 133 rehearsals ended "rehearsal budget reached" at 30 calls; the transfer and proof traces show repeated ambiguity refusals and a failed drag | first-run rehearsal records (Counter: `(False, 'rehearsal budget reached'): 22`; turns "The checkbox is ambiguous by name…") | reports |
| A12 | Cost by purpose: operate $0.2203 of $0.296; portal cost $0.0106–$0.0333 | first-run `cost.by_purpose` sum; per-portal `cost_usd` | reports |
| A13 | `click_el` scrolls only when not `in_viewport`; covering is handled by Escape / neutral click, else `obstructed` | `agents/standard.py:63-93` ("if hit.get(\"exists\") and not hit.get(\"in_viewport\"):" … "raise StepFailure(\"obstructed\"") | files |
| A14 | `do_drag` performs one centre-to-centre `MouseDrag` | `agents/standard.py:253-268` | files |
| A15 | `option_variant` swaps the first choice set of the plan for another member | `explore/discover.py:255` (`def option_variant`; docstring "The same workflow with a DIFFERENT member of the first choice set it uses") | files |
| A16 | Pipeline runs option variants only for passing workflows, up to `option_variants: int = 4` | `explore/pipeline.py:320` ("if r[\"verdict\"] != \"no_barrier\": continue"); `pipeline.py:57` (`option_variants: int = 4`) | files |
| A17 | Unverified repairs on heldout4: transforms tried and outcomes (slider_keys on drag steps, roving_group on grids, make_button on points) | first-run repair attempts printout | reports |
| A18 | `coverage.py` separates CONFIRMED / TESTED AND PASSED / NOT ESTABLISHED | `explore/coverage.py:1-14` | files |
| A19 | `outcome_preserved` compares normalised last submissions; `verified_fix` requires it | `analysis/retest.py:38-45`, `:93` | files |
| A20 | Verdict comes from the differential + repeat; AI investigation only proposes a revised plan | `explore/pipeline.py:127-160` (`test_workflow`: initial → optional revised → repeat must match) | files |
| A22 | Agents run in parallel in a differential | `orchestrator.py` `run_differential`: "std, kb = await asyncio.gather(run_agent(task, AgentMode.STANDARD, …), run_agent(task, AgentMode.KEYBOARD, …))" | files |
| A21 | Cost budget enforcement exists in the LLM client | `llm/client.py` imports `BudgetExceeded` (`tests/test_llm_client.py:13`: "from accesspath.llm.client import BudgetExceeded, CostLedger, …") | files |

## Context Handoff (for downstream skills)

| Item | Value |
|---|---|
| Repos | `GenHacks` (local; indexed research unavailable this session) |
| Closest analogues | `TaskStep.effect` + `KeyboardAgent.equivalent_route`; `option_variant`; `explore/coverage.py`; `as_intent`; `retest.outcome_preserved` |
| Invariants | AI proposes / differential decides / repeat confirms; keyboard reaches by permitted keys only; outcome equality for any pass or repair; labels never on the decision path |
| Adjacent decisions | API caps (accept new ceilings only); UI status words (in); executor schemas (out) |
| Deferred | canvas-point repairs; screen-reader semantics |
