# Results

Every number below was measured by the harnesses described in BENCHMARK.md: Phase 2 numbers on 2026-12-05, Phase 3
numbers on 2026-12-06. Raw outputs (per run and per page) are committed under `reports/`. Nothing is excluded: errors,
inconclusive verdicts and failed repairs are all counted. Model costs are those reported by OpenRouter in each
response (`usage.cost`). Model for every AI run: `deepseek/deepseek-v4.1-flash-1017`, temperature 0, no response cache.

## Phase 9: live10, first run on fresh audited sites

Measured 2026-12-13 on 6 sites (`benchmark/live10_sites.yaml`), engine `phase9-freeze` (935b544), run once in
live-site mode with a $0.30 AI ceiling per site; total cost $0.432. Scored against independent audits
(`benchmark/live10_reference/`) by the rules pre-registered in `reports/phase9/PHASE9.md`.

| Measure | Result |
|---|---|
| Root causes found | **2 / 6** (codepo8 amounts, codepo8 Donate) |
| False positives | **4** (tpgarcdemo: cart icon reachable by 14 Tabs; a pixel-only hover; 2 clicks credited with a slideshow's own rotation) |
| Coverage | 5 / 6 sites (innorater: engine crash `KeyError: 'kfg-E4'`) |
| Clean sites (ssa.gov, mass.gov) | 0 findings |

**FAIL.** Misses by stage: one crash (innorater, 2 root causes); one mouse baseline blocked by the site's
`pointer-events:none` on hover (overlaysdontwork); one hover-only menu never probed (tpgarcdemo "More"). Details:
`reports/live/live10-first/SCORE.md`. live10 is development data from now on.

## Phase 9: dev benchmark on real sites (development data)

Measured 2026-12-12/13 with `accesspath/bench/dev_real.py`, which runs the crawl and graph verdicts with no AI. The
key is `benchmark/dev_real_key.yaml`: 60 keyed barriers on 18 sites from the live1-live9 reference audits, plus 10
sites with no known barrier. **These sites were used for development**, so none of this measures real-world
reliability. Each run happened once, on the code at that point. Recall counts keyed barriers found as confirmed
barriers (or as dependents, for keyed dependent tasks).

| Run | Recall | Confirmed outside the key | Notes |
|---|---|---|---|
| 9 | 59/60 | 7 (5 false: Deque styled checkbox x2, Deque "Instructions" scroll, UIC links to the current page x2; 2 real) | clean sites: 0 findings |
| 10 | 59/60 | 18 (16 false: Deque trash buttons with drawn ids x15, bstackdemo banner from head scripts; 2 real: deque-mars MarsElite click and hover) | clean sites: 0 |
| 11 | 59/60 | 0 | the real deque-mars MarsElite tooltip was lost to a turning carousel |
| 12 | 59/60 | 1 (deque-mars MarsElite hover tooltip: a link with no href; hand-checked on the live site as a real barrier) | clean sites: 0 |

In every run, wai-bad-tickets was **not covered**: HTTP 403 "Just a moment...", an automated-visitor check, which is
not evaded. The one miss is the same in every run: bstackdemo's cart "Continue shopping" / Checkout `div`. It is
reported only as a dependent of "Add to cart", because the crawl does not test it inside the cart within its budget.
That is a coverage miss, not tuned away.

## Phase 7: the three known real barriers (development data)

Measured 2026-12-09/10 on the three barriers found by live1's reference audits (Deque Mars add-a-traveler and
add-another-trip, UW AccessComputing slideshow). These tasks were used for development, so **none of this is a
measure of real-world reliability**. Full report and every round, failed rounds included: `reports/phase7/PHASE7.md`.
Phase 7 AI spend: $2.153 of the $3.00 allowed (key balance).

| Level | What the engine is given | Barriers found (final round) | First round |
|---|---|---|---|
| L1 | steps and completion conditions written by a person, no AI | 3/3, for the reference's reason | 3/3, 3 for the wrong reason (a "trap" in an iframe or video player) |
| L2 | a one-line objective | 3/3 | 1/3 (the operator listed 70 of Deque's 200+ controls) |
| L3 | the URL only | 3/3 (Deque round 3; UW round 2 and the freeze confirmation) | 0/3 (discovery proposed only fill-and-submit tasks) |

live1's two false positives (BBC Weather, Wikipedia) are now inconclusive in 2 of 2 reruns each. That means
"not tested", not "accessible". Every L3 failure before the fixes was in discovery.

## Real websites (live1, first run)

Measured 2026-12-09 on 13 real public sites in live-site mode, engine `live1-freeze` (27a7413), run once on local
Playwright Chromium with a $0.75 AI budget per site. Full analysis: `reports/live/LIVE1.md`. Raw output:
`reports/live/live1-first/`. Sites and independent keyboard-only reference audits were committed before the run.

| Measure | Result |
|---|---|
| Task verdicts | 40: 21 no barrier · 2 barrier confirmed · 15 inconclusive · 2 application failure (HTTP 429) |
| Confirmed barriers, hand-verified | **0 true · 2 false positive** (BBC Weather, Wikipedia) |
| Reference barriers (3) | **0 found**. All 3 missed through coverage (the tasks were never tested), none judged passable |
| "No barrier" verdicts contradicted by the references | 0 of 21 |
| Sites blocked | 1 rate limited (recreation.gov, HTTP 429), 1 connection refused (Open Library). 0 bot interstitials |
| AI cost | $5.440 total (matches the key's balance change). 4 of 13 sites over the $0.75 cap, by $0.09 to $0.26 |

The two false positives came from a consent click counted as the task's submission (BBC), and from the keyboard
agent typing into a button that shares the field's name (Wikipedia). The Wikipedia barrier was also confirmed without
the AI keyboard check, because the budget was spent. These causes and the cost overrun were fixed after the results
were preserved. live1 is now development data, and the fixes are unmeasured until a new set of real sites is run.

## Phase 6 held-out measurement (heldout6, independently authored)

Measured 2026-12-09. 12 portals, 116 workflow pages (53 blocked, 63 passable), 12 keyboard-unreachable pages. Authored
after `phase6-freeze` by four fresh agents, each working alone from `BENCHMARK_AUTHORING.md`, the shared page helpers
and the oracle-test style only (no engine code, reports or existing portals). The set was committed (49fc089) before
any run, and its oracle tests pass (265). The engine (`backend/accesspath`) is identical to `phase6-freeze` and was not
changed after this run. Each set is run once to stay within the AI budget, so there are no repeats. Model:
`deepseek/deepseek-v4.1-flash-1017`, escalating to `anthropic/claude-sonnet-5.5` on hard cases, as in every Phase 6 run.
Raw outputs: `reports/explore/heldout6-first/`, `reports/explore/heldout6-axe/`.

| Run (engine) | TP / FP / FN / TN | Precision | Recall | F1 | Repairs verified | Alternatives correct | Unreachable pages | AI cost per portal |
|---|---|---|---|---|---|---|---|---|
| **First run (`phase6-freeze`)** | 49 / 0 / 4 / 62 | **1.000** | **0.925** | **0.961** | 45/49 (0.92) | 45/49 (0.92) | 12/12 | $0.157 (max $0.575) |
| axe-core, lenient (any violation on the page) | 13 / 10 / 40 / 53 | 0.565 | 0.245 | 0.342 | – | – | – | $0 |
| axe-core, keyboard rules only | 1 / 0 / 52 / 63 | 1.000 | 0.019 | 0.037 | – | – | – | $0 |

One passable page (ski resort lift status, a lookup in a tree view) was not discovered. It counts neither as a true nor
as a false negative (TN 62 + 1 = 63). For comparison, the Phase 5 engine's first run on heldout5 had precision 0.977 and
recall 0.750.

Coverage failures, reported apart from detection: 7 workflows ended inconclusive and 1 page was not discovered. All four
false negatives are inconclusive workflows, not barriers judged passable. No false positive was reported.

Every miss, diagnosed from the run's own records. None was fixed: a fix can only be measured on a later, new held-out
set.

| Page | Outcome | Stage | Root cause |
|---|---|---|---|
| aquarium group-booking | FN (inconclusive) | reasoning (plan revision) | The rehearsal completed by clicking the broken time picker's hour and minute cells. The investigator wrongly diagnosed a plan error and revised the plan to type "10:30" into the picker's field, which does not keep typed text. The mouse user then failed and the verdict became inconclusive; the working plan's result was not kept. |
| car hire return-time | FN (inconclusive) | reasoning (plan revision) | Same as group-booking: the time field was revised to "type 17:30" and the field stays empty. |
| farm shop delivery-slot | FN (inconclusive) | outcome verification | The keyboard user could not find the picker's hour "10". The evaluator could not inspect the element, so it treated the failure as a possible navigation failure rather than a barrier. The investigator's revision (again on a time picker) did not settle it. |
| choir fundraiser | FN (inconclusive) | action execution | The task opens a song's actions menu and sponsors it with an amount. The rehearsal went back and forth on the menu; the discovery plan's select step did not set the amount, so the mouse user did not complete it. |
| salon my-bookings (cancel) | coverage (inconclusive) | discovery / targeting | Three identical "Cancel appointment" buttons; the plan never scoped the action to one appointment. |
| ski private lesson, 14:30 variant | coverage (inconclusive) | outcome verification | The keyboard user failed on a time slot that the evaluator could not inspect. |
| choir fundraiser, form route | coverage (inconclusive) | action execution | As above. |
| ski lift-status | not discovered | discovery | A passable lookup in a tree view; no task was proposed for it. |
| driving intensive-course, gift-voucher | false alternative | reasoning (alternative judge) | A general callback-request form was accepted as an alternative; the label says these pages have none. |
| marina antifoul | missed alternative | reasoning (alternative judge) | The haul-out booking, labelled as an alternative that does not keep every choice, was not accepted. |
| farm shop hamper | wrong alternative | reasoning (alternative judge) | The judge picked the general shop; the label is the Christmas order page. |
| lettings contract-sign | repair not verified | repair | A signature canvas: no candidate repair made the drawing keyboard-operable. |
| car hire damage-report | repair not verified | repair validation | The first repair passed the differential but was not verified; later candidates broke the mouse route. |
| ski snow-alerts | repair not verified | repair | A custom "Choose how often" dropdown: the repairs did not make it respond to the keyboard. |
| salon nails | repair not verified | repair | A custom time-slot control: the repairs did not make it respond to the keyboard. |

The weakness the set exposed most is custom time pickers, a heldout6 widget the development sets barely covered. They
account for 3 of the 4 false negatives, one inconclusive variant and one unverified repair. The second is plan revision:
when the investigator replaced a plan that had worked for the mouse user with one that did not, the run kept the
failed result instead of the working one.

## Phase 6 development runs (dev1–6; not held-out)

Measured 2026-12-08 and 2026-12-09 on branch `phase6-brain`. All six sets were used during development: dev1–3 (`explore_truth`),
dev4 (heldout3), dev5 (heldout4) and dev6 (heldout5, development data since the user asked for its misses to be fixed).
These numbers show the engine is correct on every case it was developed on; they are **not** a generalisation
measure. That will be the first run on heldout6, authored after the Phase 6 freeze. Raw outputs:
`reports/explore/phase6-dev/run*/`; every run, including the regressed run 6, is listed in `DEVELOPMENT_LOG.md`.

The last three complete runs (one run each, all shards finished; run 9 was void, see `DEVELOPMENT_LOG.md`). Each
cell is dev1–3 · dev4 · dev5 · dev6.

| Run (engine) | TP / FP / FN / TN, every set | Alternatives correct | Repairs verified | Unreachable pages | Coverage failures | AI cost |
|---|---|---|---|---|---|---|
| 7 (`3d17c6f`) | 15/0/0/25 · 9/0/0/13 · 54/0/0/61 · 56/0/0/65 | 15/15 · 9/9 · 54/54 · 56/56 | 15/15 · 9/9 · 53/54 · 56/56 | 35/35 | none | $4.92 |
| 8 (`4a8ed8c`) | 15/0/0/25 · 9/0/0/13 · 54/0/0/61 · 56/0/0/65 | 15/15 · 9/9 · 54/54 · 55/56 | 15/15 · 9/9 · 54/54 · 52/56 | 35/35 | none | $4.49 |
| **10 (`8600e85`)** | 15/0/0/25 · 9/0/0/13 · 54/0/0/61 · 56/0/0/65 | 15/15 · 9/9 · 54/54 · 55/56 | **15/15 · 9/9 · 54/54 · 56/56** | 35/35 | 1 unexplored workflow | $4.58 |

Detection has been 134/134 with no false positive in each of these runs. Run 10 is the first with every repair verified
(134/134; 10 verified by outcome by the AI keyboard user, see LIMITATIONS). Coverage failures are reported apart from
detection failures: run 10 left one workflow `unexplored` (the insurer help search, a list that narrows as you type,
which is not a labelled page): the operator was refused when it said the shown result was the outcome and spent its
budget looking for a submit button. That was fixed after the run (plan row S1) and is covered by tests, but not
measured in a full run, because each set is run once to stay within the AI budget. Disputed label: donor platelets
(alternative); run 7 agreed with the label, runs 8 and 10 did not; reported here and never tuned. Run-by-run
diagnoses of every miss are in `DEVELOPMENT_LOG.md` and the plan's ledger.

## Phase 5 held-out measurements (heldout5, independently authored)

Measured 2026-12-07. 12 portals, 121 workflow pages (56 blocked, 65 passable), 11 keyboard-unreachable pages. Authored
after `phase5-freeze` by four fresh agents from `BENCHMARK_AUTHORING.md` only, and committed (c28c37c) before any run.
The engine (`backend/accesspath`) is identical to `phase5-freeze` in every run below. No engine change was made in
response to these results. Raw outputs: `reports/explore/heldout5-*`.

| Run (engine) | TP / FP / FN / TN | Precision | Recall | F1 | Repairs verified | Alternatives correct | AI cost per portal |
|---|---|---|---|---|---|---|---|
| **First run (`phase5-freeze`)** | 42 / 1 / 14 / 64 | **0.977** | **0.750** | **0.848** | 30/42 (0.71) | 39/42 (0.93) | $0.0285 (max $0.0395) |
| Repeat rep0 (`phase5-freeze`) | 42 / 1 / 14 / 63 | 0.977 | 0.750 | 0.848 | 32/42 (0.76) | 39/42 (0.93) | $0.0278 (max $0.0458) |
| Repeat rep1 (`phase5-freeze`) | 41 / 1 / 15 / 64 | 0.976 | 0.732 | 0.837 | 30/41 (0.73) | 36/41 (0.88) | $0.0295 (max $0.0431) |
| axe-core, lenient (any violation on the page) | 12 / 9 / 44 / 56 | 0.571 | 0.214 | 0.300 | – | – | $0 |
| axe-core, keyboard rules only | 0 / 0 / 56 / 65 | – | 0.000 | – | – | – | $0 |

Earlier engines on the same heldout5 pages (measured 2026-12-07 after the Phase 5 first run, one run each, engines at
their freeze tags and never changed for heldout5; raw outputs `reports/explore/heldout5-phase4-engine/` and
`heldout5-phase3-engine/`):

| Engine | TP / FP / FN / TN | Precision | Recall | F1 | Discovery recall | Repairs verified | Alternatives correct | AI cost per portal |
|---|---|---|---|---|---|---|---|---|
| `phase4-freeze` | 30 / 8 / 26 / 53 | 0.789 | 0.536 | 0.638 | 0.916 | 14/30 | 25/30 | $0.0299 |
| `phase3-freeze` | 20 / 11 / 36 / 49 | 0.645 | 0.357 | 0.460 | 0.889 | 7/20 | 19/20 | $0.0056 |

First run, other measures: 0 errors; discovery recall and precision 1.0 (every workflow page found, none invented);
keyboard-unreachable pages 11/1/0 (TP/FP/FN), of which confirmed 8/0/3; 598 s per portal; 21.8 states per portal;
no ceiling reached. Evidence categories over 231 tasks: 61 confirmed barrier, 131 accessible, 6 accessible via
equivalent, 3 partially accessible, 27 inconclusive, 3 unexplored.

Repeats (run after the first run, same engine, committed separately): 0 errors. In rep0 one passable page (removals
storage) was not discovered, and the insurer exploration crossed the $0.045 AI-cost ceiling ($0.0458; the ceiling is
checked before each rehearsal and investigation, so the last one can overshoot); all 23 of its tasks had been tested,
none was left unexplored, and the coverage report records the ceiling. The
misses are largely the same pages in all three runs: 13 FNs and the campsite FP recur in every run; donor travel (rep0),
venue corporate booking (first run and rep1) and zoo encounter (rep1, called accessible) vary between runs.

First run against the Phase 5 targets: **precision (≥ 0.95), alternatives (≥ 0.90) and cost (< $0.05) met; recall
(≥ 0.85), F1 (≥ 0.90) and repairs (≥ 0.80) not met.** In the repeats the same holds, except that alternatives in rep1
(36/41, 0.88) also fall below the target. The last development run on dev5 (heldout4) reached F1 0.952 with the same
engine; the drop to 0.848 on unseen portals is the generalisation gap, and it is the number that counts.

Where the 15 errors came from (first run, read from the per-task records after the run; not used to change anything):

- **10 FNs: the mouse user did not finish either, so the engine abstained (`inconclusive`).** Without a completed
  mouse run a keyboard failure cannot be attributed to accessibility. Causes: a file drop zone or upload area the
  agent could not operate (courier claim, university transcript); a date-picker day named only by its number
  (hotel booking); a masked phone field that reformats what is typed (credit-union alerts); labels the plan named
  differently from the page (credit-union travel notice, an insurer checkbox); a submit button or spin button covered
  by an overlay (insurer theft claim, venue corporate booking); a select left on "Choose" (zoo school trip); and all
  steps done but no submission observed (insurer quote, venue availability).
- **3 FNs: the keyboard user finished every step but no submission was observed.** The engine does not count an
  unobserved submission as a barrier (botanic workshop waitlist, courier drop-off return, zoo camp).
- **1 FN called accessible:** removals moving day. Every tested date was in the first week, and the barrier (click-only
  week arrows) only stops a user who needs a later week. The date variants did not go past the first week.
- **1 FP:** campsite review. A WAI-ARIA star radiogroup that works with arrow keys; the keyboard agent did not set
  4 stars, twice (first attempt and repeat), so the barrier was confirmed.

## Phase 4 held-out measurements (heldout4, independently authored)

12 portals, 115 workflow pages (54 blocked, 61 passable). Each run as produced; the first run is reported separately
from the repeats. Detail: `accesspath-phase4-plan.md` §8 (T22, T23).

| Run (engine) | TP / FP / FN / TN | Precision | Recall | F1 | Repairs verified | Alternatives correct | AI cost per portal |
|---|---|---|---|---|---|---|---|
| First run (`phase4-freeze`) | 38 / 6 / 16 / 49 | 0.864 | 0.704 | 0.776 | 28/38 | 35/38 | $0.0247 |
| Repeat rep0 (`phase4-freeze`) | 35 / 9 / 19 / 47 | 0.795 | 0.648 | 0.714 | 27/35 | 33/35 | $0.0262 |
| Repeat rep1 (`phase4-freeze`) | 38 / 9 / 16 / 47 | 0.809 | 0.704 | 0.752 | 27/38 | 35/38 | $0.0248 |
| Same pages, `phase3-freeze` engine | 22 / 4 / 32 / 46 | 0.846 | 0.407 | 0.550 | 19/22 | 21/22 | $0.0049 |

Against the Phase 4 stop criteria (P ≥ 0.95, R ≥ 0.85, F1 ≥ 0.90, repairs ≥ 80%, alternatives ≥ 90%, cost < $0.05),
only alternatives and cost were met. heldout4 became development data when Phase 5 engine work began.

## Summary (Phase 3)

**Held-out (heldout3, written after the freeze by an independent author session, frozen engine `phase3-freeze`):**

| | First run (1 repetition, reported as produced) | Repeats (2 more repetitions) |
|---|---|---|
| Barrier TP / FP / FN / TN | 5 / 0 / 4 / 13 | 10 / 2 / 8 / 24 |
| Barrier precision / **recall** | 1.00 / **0.556** | 0.833 / 0.556 |
| Keyboard-unreachable pages | 2 / 4 | 4 / 8 |
| Alternatives correct / repairs verified (overlay) | 5/5 / 4/5 | 10/10 / 8/10 |
| Cost / mean time per exploration | $0.0074 total / 101.8 s | $0.0174 total / 113.4 s |

**The Phase 3 targets were not met on unseen portals.** Recall rose from 0.20 (Phase 2 held-out) to 0.556, but is
far from the 0.85 goal. Precision on the first run was 1.00. In the repeats, one correctly built page
(`permits/inspection`) was flagged in both repetitions, so repeat precision is 0.833, below the 0.95 goal.

**Same held-out set, frozen Phase 2 engine (1 repetition):** TP 2 / FP 2 / FN 7 / TN 11, precision 0.50, recall
0.222. **axe-core 4.10.3 on the same pages:** 0 of 9 blocked pages flagged by keyboard rules.

**Development data (dev+dev2+dev3, 9 portals, 40 workflow pages, 15 blocked):** the frozen engine scores
15/0/0/25 (precision and recall 1.00) on its last development run. These are numbers on data the engine was
developed against and do not predict held-out performance (see the gap above).

## 0. Phase 3 measurements

### 0.1 Denominators

| Set | Unique workflow pages (blocked) | Explorations | Page executions scored |
|---|---|---|---|
| dev+dev2+dev3 | 40 (15) | 9 per run | 40 per run |
| heldout3 first run | 22 (9) | 4 | 22 |
| heldout3 repeats | 22 (9) | 8 | 44 (each page counted once per repetition) |

Recall on repeats is per execution: 10 TP of 18 blocked-page executions. Per unique page, the same 5 of 9 blocked
pages were found in every repetition, and the same 4 were missed in every repetition. Model variance did not change
any heldout3 page outcome across the three runs, apart from the `inspection` FP.

### 0.2 Held-out per page (first run)

| Page | Label | Outcome | First failing stage and cause |
|---|---|---|---|
| cowork/room (shadow-DOM click-only cards) | blocked | TP | alternative correct, repair verified |
| cowork/event (focus trap inside a same-origin iframe) | blocked | TP | alternative correct (none); repair **not** verified: the trap is inside the frame; the first selector named the iframe element and was rejected, and the trap-release transform applied inside the frame did not release it |
| pantry/pickup (role=radio, delegated mouseup only) | blocked | TP | repair verified |
| pantry/register (click-only accordion hiding required fields) | blocked | TP | repair verified |
| permits/dumpster (pointer-event drag) | blocked | TP | repair verified |
| cowork/locker (stepper made of two `<span>`s labelled "+"/"−") | blocked | missed | targeting: symbol-only names normalise to empty, so every proposal targeting "+" was rejected as non-existent, in both passes |
| permits/fence (choice made by clicking a `<canvas>` edge) | blocked | FN (inconclusive) | capability: no coordinate-level step exists; investigation diagnosed it but could not express a plan |
| repair/tuneup (focusable slider that ignores keys) | blocked | FN (inconclusive) | planning: the plan activated a non-existent "Service depth slider" instead of using `set_range`/`drag`; the investigation repeated the mistake |
| repair/warranty ("Select" buttons visible only on hover) | blocked | FN (inconclusive) | perception: the plan omitted the required choice; the investigation proposed the tile caption, which is not a control; all buttons share the name "Select" |
| 13 passable pages | passable | 13 TN | 3 of them are inconclusive, not verified passable: `pantry/volunteer` (client-routed 4-step wizard not completed), `permits/inspection` (spinbutton step buttons), `repair/trade-in` (keyboard agent could not reach a tabbable option, so the analyzer refused to attribute it) |
| cowork/tour, permits/fee-schedule (hover-only links) | unreachable | FN | `tour`: hover state revealed and marked unreachable, but links inside revealed states are not followed; `fee-schedule`: CSS `:hover` menu without a JS listener, so no hover evidence |
| pantry/annual-report, repair/loyalty | unreachable | TP | |

**Repeat FP (`permits/inspection`, both repeats):** the APG spinbutton time picker is operable with arrow keys on
the spinbutton itself. Its ▲/▼ buttons are mouse-only (`tabindex=-1`), which the APG pattern permits. In the repeats
the plan targeted "Later hour" (the button) instead of the spinbutton. The keyboard agent could not reach that button,
the evaluator confirmed it is not focusable, and the analyzer reported a barrier. The engine has no notion of "an
equivalent keyboard control for the same value exists". This is a real false positive, and it is reported.

None of the misses were fixed: the engine stays frozen, and any fix needs a new held-out set to be evaluated.

### 0.3 Ablations (dev+dev2+dev3, 1 repetition each, frozen engine)

| Ablation | Discovery recall | TP / FP / FN / TN | Recall | Unreachable | Inconclusive workflows | Alternatives | Overlay repairs | Source patches verified | LLM calls | Cost | Time / exploration |
|---|---|---|---|---|---|---|---|---|---|---|---|
| semantic | 0.885 | 6 / 0 / 9 / 25 | 0.40 | 2/6 | 11 of 42 | 6/6 | 6/6 | 2/6 | 62 | $0.0068 | 47.8 s |
| + events | 1.00 | 12 / 0 / 3 / 25 | 0.80 | 6/6 | 8 of 50 | 12/12 | 12/12 | 8/16 | 99 | $0.0113 | 80.8 s |
| + dynamic | 1.00 | 15 / 0 / 0 / 25 | 1.00 | 6/6 | 9 of 59 | 14/15 | 15/15 | 13/22 | 121 | $0.0140 | 103.8 s |
| + multimodal | 1.00 | 15 / 0 / 0 / 25 | 1.00 | 6/6 | 7 of 57 | 15/15 | 14/15 | 13/22 | 123 | $0.0141 | 111.1 s |
| full (dev run 5) | 1.00 | 15 / 0 / 0 / 25 | 1.00 | 6/6 | 5 of 59 | 12/15 | 15/15 | 13/21 | 123 | $0.0151 | 111.4 s |

Read with care:
- On development data, event evidence (pointer-only candidates) and dynamic exploration (hover/reveal probes and
  option-coverage variants) account for all of the recall gain.
- Vision, the AI second pass and investigation did not change barrier detection on this data. They reduced
  inconclusive workflows (9 → 7 → 5) for +8% cost.
- The differences in alternatives and repairs between dynamic, multimodal and full are within the run-to-run
  variance seen in dev runs 3–5 (alternatives 12–14/15).
- Each row is one run. The ablations were not repeated on heldout3; the held-out numbers above are for `full` only.
- The semantic run overlapped with the held-out authoring session (browser oracle tests on other ports), so its
  wall time may be slightly inflated. The other ablations ran alone.

### 0.4 Comparison with the frozen Phase 2 engine and axe-core

| Engine | Data | TP / FP / FN / TN | Precision / recall | Unreachable | Cost |
|---|---|---|---|---|---|
| Phase 2 (`phase2-freeze`) | dev+dev2+dev3 | 5 / 0 / 10 / 24 (1 passable page not discovered, not scored) | 1.00 / 0.333 | 4/6 | $0.0079 |
| Phase 3 (`phase3-freeze`) | dev+dev2+dev3 | 15 / 0 / 0 / 25 | 1.00 / 1.00 | 6/6 | $0.0151 |
| Phase 2 (`phase2-freeze`) | heldout3 | 2 / 2 / 7 / 11 | 0.50 / 0.222 | 2/4 | $0.0067 |
| Phase 3 (`phase3-freeze`), first run | heldout3 | 5 / 0 / 4 / 13 | 1.00 / 0.556 | 2/4 | $0.0074 |
| axe-core 4.10.3, keyboard rules | dev+dev2+dev3 | 0 / 0 / 15 / 25 | — / 0.00 | | free |
| axe-core 4.10.3, keyboard rules | heldout3 | 0 / 0 / 9 / 13 | — / 0.00 | | free |
| axe-core 4.10.3, any rule | heldout3 | 0 / 1 / 9 / 12 | 0.00 / 0.00 | | free |

The Phase 2 engine's two heldout3 FPs were `permits/inspection` and `permits/records` (ARIA tabs operated with the
arrow keys). The Phase 2 dev number includes dev2, which was Phase 2's own held-out set.

### 0.5 Source-level repair

Each confirmed barrier gets an overlay repair (runtime transform, verified in the sandbox) and, when the page source is
available, a source patch: structured edits applied to a temporary copy of the HTML, verified by re-running both agents
and the regression sweep. Overlay verification is never presented as proof that a source patch works; the UI shows the
two separately.

| Run | Source patches attempted | Verified on a patched copy |
|---|---|---|
| dev run 5 | 21 confirmed-barrier workflows | 13 |
| heldout3 first run | 6 | 2 |
| heldout3 repeats | 16 | 6 |

A verified source patch covers the tested plan, not every option (see LIMITATIONS: `market/delivery`).

### 0.6 Development runs

See DEVELOPMENT_LOG.md §Phase 3 for runs 1–5 and the fixes between them. Run 5 is the frozen engine's last
development run (`reports/explore/phase3-dev/20261206-010815-full-dev+dev2+dev3.json`).

### 0.7 Cost

Phase 3 evaluation spend for this report, provider-reported:
- dev run 5: $0.0151;
- four ablations: $0.0461;
- heldout3 first run and repeats: $0.0248;
- Phase 2 comparisons: $0.0146.

The total is about $0.10 ($0.1006). Cost per exploration on heldout3 was $0.0019–0.0022.

### 0.8 Prioritised improvements (not implemented; the engine is frozen)

Ordered by the held-out misses each would address:
1. Follow links inside revealed hover states, and probe CSS `:hover` menus (cowork/tour, permits/fee-schedule).
2. Keep controls with symbol-only names ("+", "−") targetable (cowork/locker).
3. Tell same-name controls apart by the text of their container (repair/warranty).
4. Steer custom sliders to `set_range`/`drag` in discovery and investigation (repair/tuneup).
5. Before confirming a barrier on a mouse-only shortcut, check for an equivalent keyboard control for the same value
   (the permits/inspection FP).
6. Model client-routed multi-step wizards (pantry/volunteer inconclusive).
7. Coordinate-level steps for canvas widgets, with a safety review (permits/fence).

Any of these must be measured on a new held-out set; heldout3 has been used.

---

# Phase 2 results (kept unchanged for reference)

## Phase 2 summary

| | Development data | Held-out data |
|---|---|---|
| **Exploration benchmark** (AI-first, 3 portals each, 3 repetitions) | Barriers 15 TP / 0 FP / 0 FN; precision 1.00, recall 1.00; unreachable pages 3/3; alternatives 14/15 correct; repairs verified 12/15 | Barriers **3 TP / 0 FP / 12 FN**; precision 1.00, **recall 0.20**; unreachable pages 3/6; alternatives 3/3; repairs verified 1/3 |
| **Scenario benchmark** (deterministic plans, 3 repetitions) | Dev split: 18 TP / 0 FP / 0 FN | Phase 1 frozen, first held-out run: 24 TP / 0 FP / 15 FN; precision 1.00, recall 0.615 |
| **axe-core** (same scenario runs) | 0 task blockers detected (element-mapped and page-level) | 0 task blockers detected; 6 element-mapped FPs on passable pages |
| **AI cost** | $0.0092 for 9 explorations (69 calls) | $0.0075 for 9 explorations (59 calls) |

On the held-out portals AccessPath never reported a false barrier. But it found only 3 of 15
blocked-workflow instances, and its development-set results do not carry over. The main cause is
generic, not page-specific, and is analysed below.

## 1. Exploration benchmark (Phase 2, AI-first)

Model: `deepseek/deepseek-v4.1-flash-1017` via OpenRouter, temperature 0, response cache off,
hidden reasoning off. Each portal was explored 3 times (`--repeat 3`).

### 1.1 Development portals (clinic, school, library)

These were used while building Phase 2, so the numbers are optimistic.
Source: `reports/explore/phase2-dev/dev-frozen.{md,json}`, recorded at the freeze.

| Metric | Value |
|---|---|
| Explorations (errors) | 9 (0) |
| Workflow-page discovery recall / precision | 1.00 / 1.00 |
| Barrier TP / FP / FN / TN | 15 / 0 / 0 / 18 |
| Keyboard-unreachable pages TP / FP / FN | 3 / 0 / 0 |
| Alternatives correct | 14 / 15 |
| Repairs verified | 12 / 15 |
| Barriers not reproduced on repeat (downgraded) | 0 |
| Model calls / tokens in / tokens out | 69 / 51,082 / 8,321 |
| Cost: total / per exploration | $0.00922 / $0.00103 |
| Mean wall time per exploration | 52.1 s |

- The one wrong alternative (school, repetition 3): the model matched "after-school program
  registration" to "assisted student enrollment". The keyboard agent completed it, so it was
  counted as an alternative even though the goal differs.
- The 3 unverified repairs are all the school read-only date picker. `editable_date` made the
  field typable, but the calendar popup opened by a click then covered the next field for the
  pointer agent. The standard path regressed, so the repair was correctly **not** counted as
  verified. The follow-up attempts (`make_button`, `listbox_keys`, `escape_closes`) also failed.
  The repeated identical spec was rejected without a re-run.
- Verified repairs:
  - clinic roving radio group: `roving_group`;
  - library span checkbox: `make_checkbox`;
  - library cookie banner: `release_focus_trap` + `make_button` together;
  - school notes trap: `release_focus_trap`.
  Each verification included a regression sweep over the other passing workflows, with 0 regressions.

### 1.2 Held-out portals (transit, utility, parks)

These were authored after `phase2-freeze` and run once with the frozen engine.
Source: `reports/explore/heldout/latest.{md,json}`.

| Metric | Value |
|---|---|
| Explorations (errors) | 9 (0) |
| Workflow-page discovery recall / precision | 0.83 / 1.00 |
| Barrier TP / FP / FN / TN | 3 / 0 / 12 / 21 |
| Barrier precision / recall / F1 | 1.00 / 0.20 / 0.33 |
| Keyboard-unreachable pages TP / FP / FN | 3 / 0 / 3 |
| Alternatives correct | 3 / 3 |
| Repairs verified | 1 / 3 |
| AI plan revisions after investigation (resolved to a conclusive verdict) | 3 (1) |
| Model calls / tokens in / tokens out | 59 / 41,155 / 8,639 |
| Cost: total / per exploration | $0.00746 / $0.00083 |
| Mean wall time per exploration | 40.6 s |

Per blocked page, across all 3 repetitions:

| Page | Barrier | Result | Why |
|---|---|---|---|
| transit / alerts | Tab-swallowing listbox (trap) | **TP ×3** | Trap confirmed and reproduced. In repetition 1 the first plan was inconclusive; the AI investigation corrected it, and the re-run confirmed the barrier. |
| transit / pass | Fare-zone tiles are `div`s with click handlers only | missed ×3 | The tiles are not in the control snapshot, so the model's workflow referenced "Fare zone", which does not exist as a control, and validation rejected it. |
| parks / campsite | Campsites are SVG circles with click handlers only | missed ×3 | Same perception gap ("Choose a site on the map" rejected). |
| parks / shelter | Time menu opens only on mouse hover | FN ×3 (inconclusive) | The model planned without the time choice (not perceivable). The pointer agent could not complete it either. The investigation diagnosed the missing step correctly, but its corrected plan was rejected for the same reason. |
| utility / pay | Dialog's "Confirm payment" is a `div` with a click handler only | FN ×3 (inconclusive) | The plan stopped at "Review payment" (the confirm control is not perceivable). No submission happened, so the verdict was inconclusive. |

Other observations:
- **No false positives.** Every passable page, including the correctly built APG radio group,
  native `<dialog>`, disclosure and native selects, was either `no_barrier` or `inconclusive`.
- **Native date input.** `utility/start` (passable) was inconclusive in all repetitions. Neither
  agent can fill a native `<input type=date>` with the step kinds produced (`fill` leaves it empty;
  `set_date` finds no entry method). The AI investigation proposed a revision twice; it did not
  help. Scored as TN, but it means a passable workflow went untested. The same limitation shows up
  in the scenario benchmark (`form-native-date-booking`).
- **Unreachable pages.** The transit accessibility statement (a pointer-only `<span>` link) was
  found 3/3. The parks rules page sits behind a hover-only menu; the crawler does not hover, so it
  never discovered that page at all (0/3).
- **Repairs.** The alerts trap repair (`release_focus_trap #lines`) was verified in repetition 1,
  with a clean regression sweep. In repetitions 2 and 3 the model's workflow drove the listbox with
  `select` instead of `choose`, so the keyboard failure was first "not reachable". None of the 3
  attempts per repetition (combinations of `release_focus_trap`, `roving_group`, `listbox_keys`)
  produced a verified fix. Repair outcomes therefore depend on the model's plan as well as on the transform.

**Main finding.** The perception gap explains all 12 false negatives (4 of the 5 blocked pages). Discovery and the standard agent both work from the controls a page
exposes as interactive (role, focusability, native semantics). A control that only works by mouse
and exposes nothing (no role, no tabindex, not a native control) is invisible to the whole pipeline.
That is exactly the kind of control that blocks keyboard users. The fix is generic: add
pointer-only clickable elements (click listeners, `cursor:pointer`, hover handlers) to the
standard agent's candidates and the discovery snapshot. It is listed as future work and was
**not** applied to the held-out set (see LIMITATIONS.md).

### 1.3 Cost and AI usage

| Purpose | Dev calls / cost | Held-out calls / cost |
|---|---|---|
| discover (one call per page state with form fields) | 33 / $0.00507 | 36 / $0.00453 |
| investigate (inconclusive runs) | 0 / $0 | 13 / $0.00158 |
| route (alternative matching) | 15 / $0.00083 | 3 / $0.00016 |
| repair | 21 / $0.00332 | 7 / $0.00119 |
| **Total** | **69 / $0.00922** | **59 / $0.00746** |

Average input per call is about 700–740 tokens. Observations are capped at 2,500 characters, and the
crawl, Tab sweeps, both agents, verification and verdicts make no model calls. With the response
cache enabled (the default outside benchmarks), re-exploring an unchanged site re-uses earlier answers.

## 2. Scenario benchmark (deterministic plans, no AI)

54 cases × 3 repetitions = 162 differential runs per benchmark run; 0 model calls.

### 2.1 Phase 1, frozen code, first held-out run

Commit `d3e1fa3`. Source: `reports/benchmark/phase1/deterministic-frozen.{md,json}`.

| System | Split | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| AccessPath | all | 42 | 0 | 15 | 105 | 1.000 | 0.737 | 0.848 |
| AccessPath | dev | 18 | 0 | 0 | 33 | 1.000 | 1.000 | 1.000 |
| AccessPath | **heldout** | **24** | **0** | **15** | **72** | **1.000** | **0.615** | **0.762** |
| axe-core, element-mapped | all | 0 | 6 | 57 | 81 | 0.000 | 0.000 | 0.000 |
| axe-core, any serious/critical | all | 0 | 3 | 57 | 102 | 0.000 | 0.000 | 0.000 |

Further results from this run:
- Verdict consistency across repetitions was 54/54 cases.
- Blocking findings pointed at the labelled culprit in 42/42 confirmed runs.
- Broken → fixed repair verification passed for 42/42 eligible pairs.
- Average run time was 3.1 s.
- axe-core's flags on passable pages are real but non-blocking issues (positive tabindex,
  off-screen focusable menu items). For the blocker question they count as false positives.

### 2.2 Current code

This is development data. The Phase 1 held-out set is contaminated by the failure analysis.
Source: `reports/benchmark/phase2/deterministic-current.{md,json}`.

| System | Split | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|---|
| AccessPath | all | 45 | 0 | 12 | 105 | 1.000 | 0.789 |
| AccessPath | former held-out | 27 | 0 | 12 | 72 | 1.000 | 0.692 |

Exactly one case changed: `ctrl-link-no-href-newsletter/broken` went from inconclusive to
`barrier_confirmed`. The cause is a generic Phase 2 fix: `<a>` without `href` is not tabbable (T7
in the Phase 2 plan). The remaining 4 missed blockers, each inconclusive in all 3 repetitions:

| Case | Reason |
|---|---|
| focus-popover-closes-on-blur / broken | The keyboard agent cannot find the option ("not_found"), and the analyzer treats this as a possible agent failure, not a barrier |
| form-drag-slider-verify / broken | The standard agent itself did not complete the task (verification failed), so nothing can be attributed |
| form-hidden-radio-cards / broken | The standard agent's click did not select the visually hidden radio card |
| modal-focus-trap-wrong-selector / broken | The trap is not consistent across sweeps, so the evidence is insufficient |

These are the conservative design working as intended: no false positives, at the cost of recall.
Two passable cases are also inconclusive and therefore untested: `form-native-date-booking`
(native date input; see above) and `ok-apg-menu-button-export` (the keyboard agent did not find the
menu item).

## 3. Tests

Final run on 2026-12-06, after the freeze, with the documented commands:

| Suite | Command | Result |
|---|---|---|
| Backend: unit, browser, oracles for every portal set (incl. heldout3, 75 checks), e2e UI (axe on every view, keyboard-only UI flows) | `cd backend && uv run pytest -q` | **340 passed**, 0 failed (1 live test deselected by default) |
| Frontend (Vitest + Testing Library) | `cd frontend && npm test` | **17 passed**, 0 failed |
| Frontend typecheck | `cd frontend && npx tsc -b` | clean |

The tests mock the model where they test pipeline logic (`MockProvider`). Every benchmark number
in this file comes from real model calls and real browser runs. (The Phase 2 test run on 2026-12-05 had 192 backend
and 16 frontend tests.)
