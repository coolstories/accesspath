# Development log

All times are 2026-12-05, local (PST). Commits are in this repository's git history.

## Phase 1: differential engine (deterministic)

The plan is `accesspath-plan.md` (approach A: semantic step plans plus modality-specific
deterministic executors).

| Time | Commit | What happened |
|---|---|---|
| 19:17 | `f51a974` | Engine, policy-enforcing executor, agents, verifier, differential analyzer and the 10 **development** scenarios. |
| 19:37 | `5a559d3` | **Freeze.** API, UI, planners, LLM layer and tests are complete. No agent or analyzer behaviour changed after this commit until the held-out run was recorded. |
| 19:56 | `a425e2d` | 20 **held-out** scenarios authored after the freeze, with ground truth and the page oracle (`benchmark/oracle/validate_pages.py`). |
| 19:59 | `3920c41` | Benchmark harness: repetitions, two axe-core baselines, metrics, JSON/CSV/Markdown. |
| 20:13 | `d3e1fa3` | First held-out run with the frozen agents, recorded in `reports/benchmark/phase1/`. Held-out: 24 TP / 0 FP / 15 FN. |

**Cases used during Phase 1 development (dev split):**
- `ctrl-div-button-registration`
- `ctrl-span-checkbox-library`
- `focus-roving-radiogroup-appointment`
- `form-datepicker-readonly-enrollment`
- `modal-cookie-banner-div-accept`
- `modal-no-focus-move-checkout`
- `ok-apg-combobox-course`
- `ok-apg-datepicker-appointment`
- `ok-native-registration`
- `trap-rich-text-notes`

**After the Phase 1 held-out run.** The held-out failures were analysed, so from this point every
one of the 30 scenarios counts as development data. One generic change made later (T7, below)
affected a former held-out case, and it is reported as development data in RESULTS.md §2.2.

## Phase 2: AI-first exploration

The user asked for AI to be a mandatory core component: exploration, workflow discovery, navigation
decisions, failure investigation, repair generation, cost control and a real UI. They chose a cheap
OpenRouter model and set the spending limit on their account. The plan is
`accesspath-phase2-ai-plan.md` (approach A, "AI proposes, deterministic engine disposes"; tasks
T1–T15). The plan was followed in its stated order; deviations are recorded in its execution log
and summarized here.

| Time | Commit | What happened |
|---|---|---|
| 20:18 | `a8c8b0e` | Phase 2 build plan written before any Phase 2 code. |
| 20:47 | `8a828ab` | Engine: OpenRouter client with cost ledger, cache and cap (T1); snapshot and graph (T2); read-only crawler (T3); `isTabbable` (T7); AI discovery (T4); pipeline and storage (T5); investigation and repeat confirmation (T6); impact and alternatives (T8); regression-test generator (T9); sandboxed repairs (T10); dev portals. |
| 20:51 | `870a442` | Exploration API, exploration benchmark harness and `explore_truth.yaml` for the dev portals (T11, T13 part 1). |
| 21:00 | `ba3faa8` | Exploration UI (T12) and a fix to the `make_checkbox` overlay (it toggled `aria-checked` twice when the page already toggled it, found on the library dev portal). |
| 21:11 | `e1bf8c3`, tag `phase2-freeze` | **Freeze.** Dev exploration benchmark (3 repetitions) and the current scenario benchmark were recorded as development data. |
| 21:16 | `2700568` | Held-out portals (transit, utility, parks) authored after the freeze, labelled in `explore_truth.yaml`, and validated by an independent oracle (`tests/test_heldout_oracle.py`, 24 checks). Committed **before** they were run. |
| ~21:20 | (this commit series) | Held-out exploration benchmark run once (3 repetitions), recorded in `reports/explore/heldout/`. Failure analysis followed. **No engine change was made after the freeze.** Changes after the freeze: UI only (both benchmark runs on the Benchmark page), the ground-truth isolation test extended to Phase 2 modules, and documentation. |

### Development issues found and fixed during Phase 2 (all before the freeze)

- **Hidden reasoning.** With reasoning on, discovery responses came back empty or truncated:
  reasoning tokens used up `max_tokens` and cost about 4×. Reasoning is now off by default
  (`ACCESSPATH_LLM_REASONING=1` turns it on), and there is one corrective JSON retry with a larger budget.
- **Native select actions.** The model used `choose` on native selects. Fixed with a generic action
  normalizer based on the control's tag and role.
- **Course combobox values.** The model guessed course names that did not exist, so both course
  workflows were inconclusive. The crawler now opens editable comboboxes once in a read-only
  context and records the real suggestions.
- **`<a>` without `href`** was counted as tabbable (Chromium reports `tabIndex` 0). Fixed with
  `isTabbable()` (T7). This turned the former held-out case `ctrl-link-no-href-newsletter` from
  inconclusive to confirmed. It is a generic HTML rule, but the case had been seen, so it is reported as development data.
- **Unavailable choices** were empty because the option lookup matched the `<label>` element
  before the `<select>`. Fixed.
- **Effort ratio** compared key presses with actions. It now compares keyboard actions with pointer actions.
- **Repair loop** repeated an identical failed spec. Exact repeats are now rejected without a re-run,
  up to 3 attempts are allowed, and an attempt may combine 2 transforms.
- **Portal cards** first used a CSS class that set `cursor:pointer` on the whole card, which would
  have made the cards look clickable. Renamed.
- **Port 8799** was occupied by another local process during trials, so trials used 8811.

### Cases used during Phase 2 development

- Portals `portal-clinic`, `portal-school` and `portal-library` and every workflow page they link to.
  Several of those pages are Phase 1 scenario pages (dev and former held-out).
- All 30 scenarios, through test runs and the scenario benchmark re-run.
- The held-out portals (`portal-transit`, `portal-utility`, `portal-parks`) were **not** used for
  development. They were run once after the freeze; their failure analysis (RESULTS.md §1.2) led
  to documentation only.

### Deviations from the Phase 2 plan

- Discovery makes one call per state that has form fields, not one batched call per site. The
  answers are cacheable per page, and short prompts were more reliable for the cheap model.
- No agent-level "resolver" hook. Investigation produces a revised plan that both agents re-run,
  so the two modes always execute identical plans.
- Additions not in the plan: combobox option probing in the crawler; the regression sweep counts
  every previously passing workflow; the exploration benchmark has its own independent oracle.

### Final verification (after the held-out run)

- **Launch bug found and fixed.** The documented `uv run accesspath serve` failed with
  `No module named 'accesspath'`. macOS had flagged the virtualenv's `.pth` files hidden (the
  repository is in an iCloud-synced Desktop folder), and Python 3.11.11 skips hidden `.pth` files.
  The docs and Makefile now use `uv run python -m accesspath.cli …` from `backend/`, which does not
  rely on `.pth` files. This is a packaging/launch issue only; engine behaviour is unchanged.
- **Live product path.** One exploration of the library portal was run through the HTTP API with
  the real model (POST → SSE → stored result → regression-test download): 2 barriers confirmed,
  2 repairs verified, 8 model calls, $0.0011. No key in any response.
- **Tests.** `cd backend && uv run pytest -q` (all non-live tests, including browser and e2e UI)
  and `cd frontend && npm test`. Results are recorded in the final engineering report and in RESULTS.md §3.

## Phase 3: discovery, generalization, reliability

The plan, with the T16 failure matrix, approaches, workstreams and a step-by-step execution log, is in
`accesspath-phase3-plan.md`. Phase 2 results and the `phase2-freeze` tag were kept unchanged.

### Cases used during Phase 3 development

- **dev:** Phase 2 dev portals (clinic, school, library).
- **dev2:** the Phase 2 held-out portals (transit, utility, parks). They became development data at T16, when
  their 12 misses were analysed page by page. Every later number on them is development data.
- **dev3:** new Phase 3 dev portals (market, housing, gym), written during development
  (`benchmark/tools/phase3_dev_portals.py`) with accessible negative controls for each new pattern.
- The scenario suite (Phase 1) was kept as a regression check through the test suite.

### Development runs (all on development data, 1 repetition each)

| Run | Engine | Barriers TP/FP/FN/TN | Notes |
|---|---|---|---|
| 1 | early Phase 3, dev2+dev3 | 8/2/0/12 | 2 FPs: Enter on a native radio submitted the form |
| 2 | 8 portals | 12/0/1/20 | FN: `choose` on a listbox option |
| 3 | 799506c, 9 portals | 15/0/0/25 | alternatives 12/15, repairs 10/15 |
| 4 | 32fddd8 | 14/0/1/25 | FN: plan picked the only operable option → option-coverage variants |
| 5 | 838f64f (= frozen) | 15/0/0/25 | repairs 15/15, alternatives 12/15 |

Each fix was made generic: no portal, page or scenario name appears in engine code (enforced by the isolation test).
The fixes are listed in the plan's §8, each with the probe that showed it.

### Freeze and held-out protocol

- `phase3-freeze` (7b7ac8e) was tagged after dev run 5. After the tag only the UI display, documentation and tests
  changed (`git diff phase3-freeze -- backend/accesspath` is empty).
- The heldout3 set was then written by a separate, fresh agent session. It received only
  `BENCHMARK_AUTHORING.md`, `benchmark/sites/_shared/`, the oracle example and the test fixtures, and was told not
  to read the engine, plans, reports, existing portals or truth files. It is the same model family as the
  developer; this is disclosed as a threat to validity.
- The set and its oracle were committed before AccessPath was run on it. The first run is reported separately
  from the repeats.

### Issues found after the freeze (documented, not fixed)

- The Coverage tab over-reports states behind roving tabs as keyboard-unreachable (crawler keyboard probe).
- A source patch verified while fixing only the option the workflow used (`market/delivery`).

## Phase 4: an AI that does the task, and a journey map

The plan, the R1–R13 failure matrix and a step-by-step execution log are in `accesspath-phase4-plan.md`.
Phase 3 reports and the `phase3-freeze` tag were not changed.

### What changed

- **Operator rehearsal.** Before testing, the AI performs each discovered task once, live, in a standard-mode
  browser, through the same validated action gateway and policy. It can click by element or by coordinate, drag,
  hover, use the keyboard, look at a close-up of a control with a grid, and observe state changes. Completion
  requires a submission the verifier observed. The trace becomes the plan, unneeded steps are dropped, and a
  standard-only re-check follows. The verdict is still the deterministic differential analysis with a repeat run.
- **Route integrity.** After data has been entered, the operator may not move to a different route; another route is
  tested separately as an alternative.
- **Navigation tasks and the journey map.** A page reachable only with the pointer becomes a task with its own
  differential, repeat run and repair. The journey map is built from evidence only: red means confirmed, and a red
  page makes the pages behind it red.
- **Interaction fixes found during development** (all generic): a pointer-first click for hover-revealed controls;
  a line-box hit test for wrapped links; a scroll only when the element is out of view; CSS `:hover` reveal
  evidence; keyboard equivalence for targets that never appear; `open_on_focus` for CSS-only menus and for "i" tips.

### Cases used during Phase 4 development

- dev, dev2 and dev3 (as in Phase 3).
- **dev4 = heldout3.** It became development data at the start of Phase 4, when its Phase 3 misses were analysed.
  Phase 4 numbers on it are development numbers.
- Test-only fixtures in `benchmark/sites/t4-fixtures/` (no split).

### Development runs (development data, 1 repetition each)

| Run | Splits | Barriers TP/FP/FN/TN | Notes |
|---|---|---|---|
| 1 | dev4 | recall 0.889 | FN: the operator rerouted to the alternative form → route integrity, grid close-up |
| 2 | dev4 / dev1–3 | 9/0/0 · 13/0/2 | `full-no-operator` on the same engine: 7/0/2 · 15/0/0. FNs: roving radiogroup, read-only date picker |
| 3 | dev1–3 / dev4 | 15/0/0/25 · 9/0/0/13 | repairs 14/15 · 5/9 |
| 4 | dev4 (cowork, permits) | 5/0/0/6 | journey map: unreachable pages 2/0/0, navigation overlays not verified |
| 5 | dev4 (cowork, permits) | 5/0/0/6 | both navigation overlays verified after the `open_on_focus` and pointer-path fixes |

The full per-run detail is in the plan's §8 and in `reports/explore/phase4-dev/`.

## Phase 5: functional equivalence and reliability

The plan, the failure classes and the execution log are in `accesspath-phase5-plan.md` (§12). The heldout4 first run
and its repeats on `phase4-freeze` were finished and committed before any engine change was tested on heldout4.
Phase 3 and Phase 4 reports and tags were not changed.

### What changed

- **Semantic owners.** Every perceived element knows the form control it stands for (a radio card, an svg label, the
  text inside an ARIA radio). The keyboard agent operates that control with its own keys, and never accepts a focused
  caption or heading as the control a step names.
- **Functional equivalence, judged by outcome.** On a confirmed barrier the keyboard agent gets one more run in which
  it may reach the values the mouse user's step changed through any keyboard-operable control on the page. The barrier
  clears only if the submission is the same as the mouse user's; the original failure stays in the report.
- **Grounded anchors.** The operator's steps carry the element it acted on, as a tie-breaker among equally good text
  matches; the keyboard agent then refuses the other same-text elements, so an accessible twin can never stand in.
- **Recovery a person would do**: scrolling past sticky bars, opening collapsed sections, slow drags.
- **Explicit coverage**: ceilings (40 states, 20 workflows, 300 s, $0.045) instead of fixed caps, and six evidence
  categories (confirmed barrier, accessible, accessible via equivalent, partially accessible, unexplored,
  inconclusive). Outcome variants test a different choice on tasks that passed.
- **WAI-ARIA composites**: active-descendant listboxes, two-dimensional grids, listboxes driven by a combobox.
- **Repairs**: pointer-capture-aware replays, snapping sliders, every drop slot, the `:hover` container of a menu
  trigger, Tab leaving a roving group; the repair prompt names a control that takes focus back.
- **Fixed a verification gap** (negative finding): the outcome check ignored submitted fields named "session".

### Cases used during Phase 5 development

- dev, dev2, dev3 (as before) and dev4 (= heldout3).
- **dev5 = heldout4.** It became development data when Phase 5 engine work began (after its first run and repeats were
  committed). Phase 5 numbers on it are development numbers. Regression tests name the heldout4 pages they use.
- Test-only fixtures in `benchmark/sites/t5-fixtures/` (no split), written from failure classes, each blocked one
  paired with a passable one or a blocked twin, with oracle proofs in `test_t5_fixtures_oracle.py`.

### Development runs (development data, 1 repetition each)

| Run | Splits | Barriers TP/FP/FN/TN | Notes |
|---|---|---|---|
| 1 | dev1–3 | 15/0/0/25 | unreachable pages 6/0/0, repairs 14/15, alternatives 14/15, $0.0051 per portal, no ceiling reached |
| 1 | dev4 | 9/0/0/13 | unreachable 4/0/0, alternatives 9/9, repairs 7/9 (two drag repairs lost to a drop-anchor bug, fixed) |
| 1 | dev5 | 45/2/9/59 | P 0.957 R 0.833 F1 0.891 (phase4-freeze on the same pages: first run 0.776, repeats 0.714 and 0.752); $0.028 per portal; 7 of 9 FNs inconclusive from operator and replay faults, fixed |
| 2 | dev5 | 49/2/5/58 | P 0.961 R 0.907 F1 0.933; $0.029 per portal; FPs: dental consent (drawn vs typed signature, documented), tools donate (fixed) |
| 3 | dev1–3 / dev4 | 15/0/0/25 · 8/0/1/13 | repairs 15/15 · 7/8; the dev4 FN (a grouped native radio activated directly) fixed |
| 3 | dev5 | 50/2/4/59 | P 0.962 R 0.926 F1 0.943; bench booking FP (type-ahead buffer) and vet surgery consent FN (in-place canvas drag) fixed |
| 4 | dev1–3 / dev4 / dev5 | 15/0/0/25 · 9/0/0/13 · 48/1/6/60 | dev5 P 0.980 R 0.889; repairs 37/48 below target; travel clinic (late-loading slots) and roving_group aria-checked fixed |
| 5 | dev1–3 / dev4 / dev5 | 15/0/0/25 · 9/0/0/13 · 50/1/4/60 | dev5 P 0.980 R 0.926 F1 0.952; repairs 40/50; alternatives 43/50; then alternatives restricted to other pages (not measured on dev) |

The full per-run detail is in the plan's §12 and in `reports/explore/phase5-dev/`.

### Held-out evaluation (heldout5)

The engine was frozen at `phase5-freeze` after dev run 5. heldout5 (12 portals, 56 blocked and 65 passable workflow
pages) was then written by four fresh agents and committed before it was run. It is the only Phase 5 measure; none of
its cases were used in development. First run: **P 0.977, R 0.750, F1 0.848**, repairs 30/42, alternatives 39/42,
$0.0285 per portal (RESULTS.md). Precision, alternatives and cost met their targets; recall, F1 and repairs did not.
Most misses are abstentions where the mouse user also failed, which keeps precision high and costs recall. The
engine was not changed in response.

## Phase 6: toward full detection, with adaptive agents

The directive, the root-cause matrix (one row per failure, classified as discovery, observation, reasoning, action
execution, outcome verification, exploration limits or repair validation) and the ledger of changes are in
`accesspath-phase6-plan.md`. Phase 5 results stay frozen at `phase5-freeze`; the Phase 3, 4 and 5 reports were not
changed.

### Cases used during Phase 6 development

- dev1–3 (explore_truth), dev4 (heldout3), dev5 (heldout4) as before.
- **dev6 = heldout5.** Its Phase 5 first run and repeats were committed on `phase5-freeze` before any Phase 6 change.
  It became development data when the user asked for every existing set to reach 100%; Phase 6 numbers on it are
  development numbers, not held-out measures. Regression tests name the heldout5 pages they come from.
- Test-only synthetic fixtures (no split): `benchmark/sites/t6-*` (tabs, radios, grids, tab sweeps, repair fixtures),
  each failure class with structurally different examples and a blocked twin where one applies.
- An independent held-out set (heldout6) is to be commissioned only after the Phase 6 freeze.

### What changed (by failure class)

- **Action vocabulary (keyboard and operator).** Composite widgets reached by a specific item (tabs, native radio
  groups, grids with roving tabindex or aria-activedescendant); steering on screen that undoes a move hiding the
  target; sliders steered to the stated proportion; drags to the element the mouse user dropped on; range drags by
  their start and end parts; drawing, hovering and pointer grids in the repair overlays.
- **Adaptive reasoning.** A failed or rerouted rehearsal escalates to a stronger model with a diagnosis of the failed
  attempt; a refused "done" drops discovery's first-stage success guess; an option variant whose swapped plan fails
  later is re-planned; lookups that end in a result are information outcomes, and their continuations are tested.
- **Intended outcomes, not controls.** Alternatives are judged by the blocked page's context and the values the
  person needs; a candidate that cannot hold the value is dropped; ambiguous dates are resolved only by what the site
  recorded; the judge takes the majority of three orderings.
- **Coverage without silent cutoffs.** Variants are scheduled round robin and every one the budget does not reach is
  recorded; covered-on-other-page and no-task are explicit statuses with their evidence.
- **Repairs.** Deterministic candidates before the model, carry-forward of partial progress, a strong model after a
  failed proposal, and new transforms (combobox keys, focus release, range drag, pointer grid, label forwarding).

### Development runs (development data, 1 repetition each)

| Run | dev1–3 | dev4 | dev5 | dev6 | Notes |
|---|---|---|---|---|---|
| 2 | 15/0/0/25 | 9/0/0/13 | 54/1/0/60 | 54/0/2/65 | TP/FP/FN/TN. Alternatives 13/15 · 9/9 · 54/54 · 51/54; repairs 15/15 · 9/9 · 45/54 · 52/54; unreachable pages all found; $1.75 (dev5) and $2.85 (dev6) per set |
| 3 | 15/0/0/25 | 9/0/0/13 | 54/0/0/61 | 56/0/0/65 | Detection 100% on every set. Alternatives 15/15 · 9/9 · 54/54 · 54/56; repairs 15/15 · 9/9 · 53/54 · 54/56; unreachable pages all found (35/35); one unexplored task (a course filter) and one `no_task` (a help page's search box); $0.06 · $0.09 · $1.05 · $3.72 per set. The 3 unverified repairs, the zoo alternative and the filter were fixed after the run (plan rows R8–R10, A12, G23); donor platelets is a disputed label (see RESULTS) |
| 4 | 15/0/0/25 | 9/0/0/13 | 54/0/0/61 | 37/0/0/42 + shard hung | One dev6 shard (zoo, credit union, observatory, university) ran four hours and was killed with no report: counted as a coverage failure of run 4, not as results. Its four portals rerun separately (one process each, same commit): 19/0/0/23, alternatives 18/19, repairs 19/19. Elsewhere: alternatives 15/15 · 9/9 · 53/54 · 35/37; repairs 15/15 · 9/9 · 53/54 · 35/37; one inconclusive task (venue menu tasting); $0.11 · $0.05 · $0.91 · $2.30 (+$1.21 rerun). Fixed after the run: watchdog (X1), alternative evidence and voting (A13–A16), plan pruning and owner activation (P1, K3) |
| 5 | 15/0/0/25 | 9/0/0/13 | 54/0/0/61 | 56/0/0/65 | Engine `0d06c65`, all shards finished (watchdog in place). Alternatives 14/15 · 9/9 · 54/54 · 54/56; repairs 15/15 · 9/9 · 53/54 · 56/56; unreachable pages all found. Coverage: three inconclusive kind variants (printshop ▲/▼, venue ▲), one no_task (insurer help page). Misses: gym session false alternative (A17), venue availability missed alternative (A18), donor platelets (disputed label), dental emergency repair (R11), kind-variant inconclusives (O2). $0.06 · $0.13 · $0.80 · $2.58. Fixed after the run on branch phase6-brain, with the AI keyboard user (B1) |
| 6 | 15/0/0/25 | 8/0/1/13 | 52/0/2/61 | 55/0/1/65 | Engine `3aa34d3` (phase6-brain: run-5 fixes and the AI keyboard user). **Regressed**: four false negatives (permit fence, council parking permit, recycling bin order, donor session map), all from the AI keyboard user reaching the outcome on the site's accessible version of the page and overturning the barrier (B2). Alternatives 15/15 · 8/8 · 52/52 · 54/55 (miss: donor platelets, disputed label); repairs 15/15 · 7/8 · 42/52 · 50/55. Of the 16 unverified repairs on labelled pages, 12 (permit dumpster; council bin replacement, pothole, public speaking, complaint, hall hire; recycling bulky book, trade permit, fly-tipping; donor platelets, preferences, travel) verified for their own task but failed the regression sweep against a wrongly passing workflow (B2); 4 failed for their own reasons (bikeshare dispute R14, printshop proof R12, university scholarship R13, venue extras O3). Across all pages, labelled or not, 17 repairs failed only through B2. The run-5 residue was fixed: gym session and venue availability alternatives, dental emergency repair, printshop and venue kind variants. New: one inconclusive variant (gym small locker, K4). $0.19 · $0.22 · $1.95 · $2.58 |
| 7 | 15/0/0/25 | 9/0/0/13 | 54/0/0/61 | 56/0/0/65 | Engine `3d17c6f` (B2, R12–R14, O3, K4). Detection 100% on every set with no false positive; no workflow left inconclusive, unexplored or `no_task`; unreachable pages 35/35. Alternatives 15/15 · 9/9 · 54/54 · 56/56 (donor platelets, a disputed label, agreed with its label this run; still reported separately). Repairs 15/15 · 9/9 · 53/54 · 56/56; 8 of the verified repairs were verified by outcome by the AI keyboard user (R13) after the scripted keyboard agent stalled on the repaired page. The AI keyboard user overturned no barrier (160 attempts; 6 stopped at the route boundary). Miss: council hall hire repair (K5: a range dragged from the middle of the whole timeline to a point in one cell was replayed from another cell, so the outcome differed), fixed after the run. $0.16 · $0.12 · $1.33 · $3.31 |
| 8 | 15/0/0/25 | 9/0/0/13 | 54/0/0/61 | 56/0/0/65 | Engine `4a8ed8c` (K5). Detection 100% on every set with no false positive; no workflow inconclusive, unexplored or `no_task` (the insurer help page's form is recorded as covered on another page); unreachable pages 35/35. Alternatives 15/15 · 9/9 · 54/54 · 55/56 (miss: donor platelets, the disputed label, this time judged to have the booking wizard as alternative). Repairs 15/15 · 9/9 · 54/54 · 52/56: council hall hire now verifies (K5). The 4 unverified (hotel room search, transfer, invoice, vouchers) each verified for its own task but failed the regression sweep on the same workflow, a spa variant that had passed only because the AI keyboard user reached the mouse user's outcome; the sweep re-ran it with the scripted agent alone, which fails there as it did before any repair (R15). The AI keyboard user cleared two spa kind variants (‹ then › returns to the first treatment; › after choosing it), both reaching the first treatment, which the keyboard can reach: correct; the page stays detected through its other variant. Fixed after the run: R15. A rerun of the hotel portal alone verified 5/5 repairs, but the AI keyboard user did not clear the ‹ variant that time, so R15 was not exercised there. $0.15 · $0.21 · $1.40 · $2.73 |
| 10 | 15/0/0/25 | 9/0/0/13 | 54/0/0/61 | 56/0/0/65 | Engine `8600e85` (R15), all shards finished, run once (budget: no repeat). Detection 100% on every set with no false positive; unreachable pages 35/35. Alternatives 15/15 · 9/9 · 54/54 · 55/56 (miss: donor platelets, the disputed label, judged as in run 8). **Repairs 15/15 · 9/9 · 54/54 · 56/56** (all four hotel repairs verify); 10 of them verified by outcome by the AI keyboard user; 1,736 regression-sweep re-runs, none regressed, so the R15 path was not needed (still unexercised in a full run; covered by its tests). The AI keyboard user overturned no barrier (164 attempts). Coverage: one workflow `unexplored`, the insurer help search (a list that narrows as you type, nothing submitted): the operator claimed done once with the result on screen, was told no submission had been made and to find the final submit button, and spent its budget (45 calls) looking for one. Fixed after the run (S1), not rerun. $0.16 · $0.21 · $1.03 · $3.19 |

Run 9 (engine `6b809f1`, R15) is **void**: the OpenRouter key reached its total spend limit early in every shard (HTTP 403 "Key limit exceeded"), after about $1 of calls, so most workflows ended `unexplored` with the error recorded. It is a coverage failure caused by the budget, not a measurement; its partial output is kept in `reports/explore/phase6-dev/run9/` and is not reported as results. (On the pages it did test before the limit: no false positive, and no failed AI call was turned into a barrier.) R15 is therefore not yet measured in a full run.

After run 10 and plan row S1, the engine was frozen (`phase6-freeze`, 8c43f76) and heldout6 was authored by four
independent agents and committed (49fc089) before any run. Its first and only run is reported in RESULTS (precision
1.000, recall 0.925). heldout6 was not used for development: no engine change was made in response to it.

Run 1 of dev5/dev6 was stopped partway on purpose (the engine it ran had been superseded); its partial logs are kept
in `reports/explore/phase6-dev/run1-*` and are not reported as results.

## Real websites: live-site mode and live1

**Live-site mode** (`ACCESSPATH_LIVE`) runs the same engine on real sites, and nothing the person does is ever
recorded by the site:
- a write sent right after a click or Enter/Space is intercepted and becomes the task's outcome;
- nothing typed leaves except as a search;
- contact details in URLs, private addresses and off-site navigation are refused;
- the page's own background traffic, read-only POST queries and WebSockets go through. The guard was first too
  strict and was loosened at the user's request.

A run that ends on a bot interstitial is an application failure tagged "bot protection", never a barrier.

### Cases used during development
- **calculator.net**: the only real site used during development. It was excluded from live1 before live1's sites
  were chosen.
- **Synthetic fixtures** `benchmark/sites/t7-live/`: day-lookup, challenge, search-field.

### Development runs (development data, 1 repetition each)
| Run | Site | Result | Cost |
|---|---|---|---|
| 1 | calculator.net | "Save this calculation" barrier (an `<img onclick>` with tabIndex -1), hand-verified true. Repair generated | $0.129 |
| 2 | calculator.net | Revealed that information outcomes (a lookup that shows a result, no submission) skipped the AI keyboard check. Fixed, along with `shown` support in the AI keyboard user | $0.350 |

### live1 (13 real sites, first and only run)
- Sites and four independent reference audits were committed with the engine (`live1-freeze`) before the run.
- The run is reported in RESULTS and `reports/live/LIVE1.md`: 0 true and 2 false barriers, 3 reference barriers
  missed through coverage, $5.44.
- After the raw output was committed (`live1-first`), the causes found by hand verification were fixed as general
  rules: hard cost cap, no barrier when the budget skipped the AI keyboard check, third-party writes after a click no
  longer count as the outcome, and a typing step never lands on a same-named button.
- **live1 is development data from that point.** The fixes have not been measured on a new set.

## Phase 7: real-world generalization (diagnostic round)

- The three real barriers from live1's reference audits were tested at three levels, removing one layer at a time:
  - **L1**: explicit steps, no AI;
  - **L2**: an objective only;
  - **L3**: the URL only.
- Each paid run ran once, and every round is kept (`reports/phase7/`).
- Failing layer by level:
  - **L1**: execution (false "traps" in iframes and media players);
  - **L2**: planning perception (a 70-control cut-off on a 200-control page);
  - **L3**: discovery (task scope, the observation cut-off, then slot allocation).
- Fixes: frame-aware Tab sweeps; state outcomes checked against an idle copy of the page; `text_more`; dead-end undo;
  goal-ranked controls and a `find` tool; state-changing tasks in discovery; widget-first observations; a coverage
  question for unused in-page controls; per-task budget shares; a hard spending cap by reservation; item-6 outcome
  rules and honest wording for held requests.
- Each fix is in a general mechanism, with a synthetic fixture or unit test that reproduces the failure (`benchmark/sites/t7-live/`,
  `backend/tests/test_phase7.py`, `test_budget_hard_cap.py`).
- **Cases used during development:** all of live1 (its 15 inconclusive workflows triaged in `T4-triage.md`), and in
  particular deque-mars, uw-au-before and uw-au-after.
- Frozen as `phase7-freeze`. Next: live2, a new independent set (proposed, not run).

## Phase 9: keyboard flow graph (KAFE-style), developed on real sites

The plan is in `keyboard-flow-graph-upgrade-plan.md`, after KAFE (Chiou, Alotaibi, Halfond, FSE 2021). Verdicts on
in-page controls now come from a deterministic keyboard flow graph (`explore/kfg.py`), not from per-control AI tasks:

- The crawler records each control's pointer outcome (navigate, reveal, effect) and checks the same outcome by keyboard.
- When Tab plus Enter/Space fails, a key repertoire follows (the control's own handles: label, native input, owner,
  controller; arrow keys; focus alone). A barrier stands only if the pointer outcome repeats in a fresh context and the
  keyboard fails again.
- Goal reachability: a failing control is not a barrier when a keyboard route reaches the same page or the same words.
- Controls inside a state that only the pointer opens are set up with the pointer, then tested with the keyboard alone.
  When that keyboard test passes, the control is reported as a dependent of its opener.

**Development data.** `benchmark/dev_real_key.yaml` lists the blocked tasks from the live1-live9 reference audits as
selectors (60 keyed barriers on 18 sites) plus 10 sites with no known barrier, to measure false positives. These sites
were used throughout development. The benchmark (`accesspath/bench/dev_real.py`) uses no AI.

**Measurement fixes, each from a hand-checked dev failure, each with a synthetic fixture (`benchmark/sites/t9-kfg/`)
and a test (`backend/tests/test_phase9.py`):**
- a replayed state must show the controls it showed, so a key that "succeeds" on a pointer-only opener does not count;
- the keyboard must cause the same outcome, not just any change: the same text, the same text gone, the same checkboxes;
- a reload of the current page is not a reveal, and what only scrolled into view is not an outcome;
- a styled overlay for a native checkbox is tested through its input;
- a click whose effect arrives late (up to 2 s) is watched;
- ids with a number drawn at each page load are compared by shape, among newly shown controls only;
- elements that never render (script, style, link, meta) are not a change;
- regions that turn by themselves (a carousel) are learned once per address, by sampling the untouched page every
  second, and their changes are not an action's outcome. The region's own controls are exempt, and a layer that
  arrives during the watch is dismissed before the page is watched again;
- dependents are reported once per state.

**Configuration.** The live harness crawl now matches the dev benchmark: 25 states, depth 5, 14 actions per state,
420 s. The per-site deadline is 60 minutes.

**Selection correction for live10.** The live10 list wrongly said none of its sites was in live1-live9. nhs.uk
(live3) and canada.ca (live6) were replaced by an amended rule written before any load: www.ssa.gov and www.mass.gov.
See `benchmark/live10_amendment.md`. The partial live10 audits from 2026-12-12 were never read, and the audits are
commissioned again after `phase9-freeze`.

## Original contributions vs existing libraries

**Original to this project:**
- the differential method and analyzer (milestones, evidence-gated confirmation, inconclusive handling);
- the policy-enforcing action executor and the two agents, including the Tab-sweep, trap and effect detection;
- the verifier;
- the crawler and accessibility graph (pointer vs keyboard edges);
- the AI pipeline: prompts, validation, investigation, alternatives, impact metrics, the cost ledger and cache;
- the repair transform catalog and sandbox verification with a regression sweep;
- the regression-test generator;
- the benchmark scenarios, portals, ground truth and oracles;
- both harnesses, the API and the UI.

**Existing libraries used** (see THIRD_PARTY_NOTICES.md):
- Playwright: browser automation and Chromium;
- axe-core: rule baseline and evaluator evidence, bundled unmodified;
- FastAPI/Starlette/uvicorn and sse-starlette: HTTP and SSE;
- Pydantic: schemas;
- httpx: OpenRouter and tests;
- PyYAML;
- React, Vite and TypeScript;
- Vitest, Testing Library and jsdom;
- pytest.

The ARIA patterns that the "accessible" widgets follow are from the W3C WAI-ARIA Authoring
Practices Guide. They were re-implemented, not copied.
