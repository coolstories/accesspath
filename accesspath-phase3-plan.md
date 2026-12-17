# AccessPath Phase 3 (discovery, generalization, reliability): Implementation Plan
> Status: complete (engine frozen at `phase3-freeze`; held-out evaluated; targets not met on held-out data, see RESULTS.md)

## Assumptions & Checkpoint Decisions

Non-interactive run: the user said "Do not stop at planning. Implement, test, investigate failures, and iterate", and
later "dont just stop after certain findings. Push all the way through". Checkpoints are recorded here, not held.

- **CP1 (context).** Context in §1 and §2. Ceremony: **Large** (12 tasks, every engine layer, benchmark, safety, UI).
- **CP2 (approach).** Approach B ("unified candidate layer shared by crawler, discovery and both agents") was chosen; A and C are in §3.
- **CP3 (plan review).** The plan is executed as written; deviations go in §8.
- **Assumption.** The Phase 2 held-out portals (transit, utility, parks) are development data from T16 on (user instruction).
  The new held-out set is authored after the Phase 3 freeze by an **independent fresh agent session** that receives only
  the authoring interface (T23), not the engine code.
- **Assumption.** Visual AI uses an OpenRouter vision-capable cheap model. It is only called when structure cannot name a
  verified interactive candidate. Paid calls are approved (memory: accesspath-ai-provider-decision).
- **Assumption.** "Source access" for T22 means the local benchmark apps, whose HTML sources are in `benchmark/sites/`.


## 1. Context summary

- **Repo.** A single repo, `GenHacks` (this one): backend `backend/accesspath`, frontend `frontend/src`, benchmark `benchmark/`.
  The repository-intelligence server failed to connect (HTTP 500), so every fact below comes from reading files (Appendix A).
- **Closest existing analogues (extended, not replaced):**
  - interactivity test: `__AP.isInteractive` (scripts.py:150);
  - page perception: `SNAPSHOT_JS` (snapshot.py:19);
  - agent perception: `__AP.candidates` (scripts.py:221);
  - target matching: `targeting.score` (targeting.py:64);
  - crawl probing: `Crawler._probe_candidates` and `_probe` (crawler.py:233, 309);
  - plan validation: `validate_workflow` (discover.py:119);
  - investigation: `investigate.build_prompt` (investigate.py:46).
- **Invariants to preserve:**
  - ✅ The AI never sets a verdict (pipeline.py docstring; analyzer only).
  - ✅ Both agents and discovery use one matcher (targeting.py docstring).
  - ✅ The keyboard agent only presses keys through `KEYBOARD_ONLY_POLICY`.
  - ✅ The crawl runs in read-only contexts.
  - ✅ No model-generated code is executed.


## 2. T16 failure matrix

The 12 missed barrier observations = 4 blocked pages × 3 repetitions. Every page failed the same way in all 3
repetitions, so this is a systematic gap, not variance. Reproduced from `reports/explore/heldout/latest.json`
(observations, rejected proposals, investigations) and from the page sources in `benchmark/tools/heldout_portals.py`.
The Phase 2 report blamed one cause, "pointer-only controls are invisible". **That was only partly right.**

| Page (reps) | Barrier as built | Crawl | Observation | Candidate generation | Planning | Execution | Verification / reporting | First failing stage |
|---|---|---|---|---|---|---|---|---|
| transit/pass (3) | 3 fare tiles: `div` with `cursor:pointer` and a click listener | ok | Tiles **present** as `div "Zone 1 — $40"`. No group: "Fare zone" is plain text, and kind `div` gives no hint that they are choices | tiles detected only by `cursor:pointer`; no listener evidence; no grouping | model targeted the group text `choose "Fare zone"`, which matches no control → **rejected** ×3 | not run | not run | **Observation/planning**: no group context for custom option sets |
| parks/campsite (3) | 4 SVG `circle`s with click listeners; labels are sibling SVG `<text>`; value in `data-site` | ok | Circles **present** as `circle "(no name)"` ×4 | no name derivation for nameless graphics | model targeted the heading text `"Choose a site on the map"` → **rejected** ×3 | the standard agent could not have targeted "Site 1" either (no name) | — | **Observation**: nameless graphics |
| utility/pay (3) | "Review payment" (`type=button` in a form) opens a dialog; its "Confirm payment" is a `div` with a click listener only | dialog state **never explored**: the crawler skips every non-link control inside a form (`c.in_form`, crawler.py:247) | dialog controls absent | — | plan ended at `activate "Review payment"` | both agents completed the plan; no submission → **inconclusive** | investigation saw only the crawl-time observation, not the page at failure, and said "page/agent limitation" | **Crawl**: in-form reveal not explored; **investigation**: no post-failure observation |
| parks/shelter (3) | time menu opens only on `mouseenter` of a wrapper; trigger is a `span` with `cursor:default`; slots hidden | **no hover** exploration | trigger and slots absent | listener on the wrapper, not the trigger; nothing marks it | plan omitted the time; investigation diagnosed the missing time but its fix was **rejected** ("Choose a time" not a control) | inconclusive (submission rejected by the page) | — | **Crawl**: no hover; **candidates**: no hover-listener evidence |

Related misses:
- **parks/rules** (unreachable page) sits behind a hover menu: same hover cause.
- **utility/start** (passable; native `<input type=date>`) was inconclusive ×3: an agent-capability issue that T19 investigates.
- Repair verification on transit/alerts (1/3) depended on the plan's action kind (`select` vs `choose`): a planning-variance issue for T20.

**Denominators (for T27).**
- 15 = 5 unique blocked pages × 3 repetitions.
- Unique-page recall was **1/5**: only transit/alerts was found, in all 3 repetitions.
- Negatives: 21 = 7 unique passable pages × 3.


## 3. Approaches

| | A. Observation text only | **B. Unified candidate layer + dynamic crawl (chosen)** | C. Vision-first pointer agent |
|---|---|---|---|
| Idea | Improve the model-facing text: groups, derived names | One in-browser candidate model shared by the snapshot, the agents' `candidates()` and validation. Evidence comes from semantics, CDP event listeners (own and delegated), cursor, SVG geometry and nearby text. The crawler verifies each candidate by its effect, and reveals hover and in-form states. Vision names only what structure cannot | Screenshot plus a model picks the coordinates to click; the model drives the pointer agent |
| Fixes (T16) | pass, campsite (partly) | pass, campsite, pay, shelter, rules, and the investigation context | potentially all |
| Breaks invariants? | no | no: extends `isInteractive`/`candidates`/`score`; the agents stay deterministic | **yes**: the standard agent's success would depend on model output, so verdicts become AI-dependent; high variance and cost |
| Effort (trad / agentic) | 2d / 3h | 8d / 1.5d | 10d / 2d |
| Decision | rejected: no hover or in-form states, and the agents still cannot target nameless graphics | **chosen**: the highest rung on the reuse ladder that fixes every T16 cause | rejected: violates "AI proposes, code verifies". Vision is kept only as a bounded namer inside B |


## 4. Selected approach: workstreams and tasks

Every task is generic. No page, portal or scenario name may appear in engine code, which is enforced by the existing isolation test.

**WS1, candidates (T17)**
- New `browser/scripts.py` functions:
  - `pointerEvidence` (cursor, `onclick`/inline handler properties, SVG shape);
  - `visualLabel` (aria/title/`<title>`, labelling `data-*` values, nearest SVG `<text>`, own text);
  - `groupContext` (nearest preceding heading/legend/strong/label text shared by sibling candidates).
- New module `explore/candidates.py`:
  - CDP `DOMDebugger.getEventListeners` on elements and ancestors (click/mousedown/mouseup/pointerdown/pointerup/
    mouseenter/mouseover/focus);
  - delegated listeners (on a non-root ancestor);
  - scoring by evidence, with no single signal sufficient: cursor alone = weak;
  - **effect verification**: in a fresh read-only context, click (or hover) and diff the page signature and visible controls;
  - a candidate is `verified` only if an effect is observed.
- **Visual naming fallback:** verified candidates without a derivable name → one vision call per state, set-of-marks screenshot. Cached.
- Snapshot and observation: candidates are listed as `pointer-only <kind> "<label>" (evidence; verified effect)` under
  `GROUP "<context>"`.
- Agents: `ElementDescriptor.visual_label` and `group_context` take part in `score()` (lower weight than the accessible name).
  `rank()` prefers listener-backed candidates over plain text.
- *AC:*
  - the tiles, circles and confirm div are listed with names and verified;
  - a decorative `cursor:pointer` element without an effect is not verified;
  - the agents resolve "Site 1" to the circle.

**WS2, dynamic exploration (T18)**
- Crawler:
  - **hover probes** for candidates with hover listeners and for menus/disclosures (bounded);
  - **in-form reveal probes** for non-submit, non-commit buttons (network writes are still blocked);
  - `Recipe.kind` ∈ {click, hover};
  - state fingerprint = (url, signature, visible-control set hash) for dedup;
  - cycle detection;
  - budgets: actions per state, total probes, time.
- Revealed controls are merged into the parent state's observation (`REVEALED by hovering "X": ...`) and its validation set.
- Keyboard equivalent of hover: focus (Tab) shows the same controls, or Enter/Space does.
- *AC:* the shelter time slots and the parks rules link are discovered; the pay dialog's Confirm is observed; the crawl stays within budget on a cyclic page.

**WS3, interaction capabilities (T19)**
- Native date/time/month/week/datetime-local inputs, typed per segment, and the locale order detected by reading back `.value`.
- `fill` on a date/time input is normalized to `set_date`.
- Slider keys and drag already exist; add `set_range` for native `input[type=range]` (keyboard: Home/End/Arrow; pointer: drag).
- Pointer-only option groups: `choose(group, value)` falls back to activating the matching option within the group context.
- No programmatic value setting for either agent.
- *AC:* a native date workflow passes in both modes; an inaccessible custom group is still a barrier.

**WS4, planning (T20)**
- Discovery prompt v2 (structured groups, pointer-only markers, revealed controls, step schema).
- Deterministic candidate ranking in observations (form fields → groups → actions).
- **Second discovery pass** only when the first pass's proposals were rejected for missing targets (a targeted retry
  that includes the rejection reason).
- The investigation prompt receives a **post-failure observation**: a snapshot of the live page at failure.
- **Plan cache** keyed on the state fingerprint, so repeated explorations of an unchanged state reuse the plan (also reduces variance).
- Ablation flags to compare with and without the extra calls.

**WS5, graph reasoning (T21)**
- Graph tracks:
  - candidates (verified/unverified, evidence);
  - hover/reveal edges;
  - unexplored branches (budget-skipped or commit-guarded, with reason);
  - per-workflow status `confirmed_barrier | no_barrier | untested(reason) | not_discovered`;
  - coverage (probed/total candidates, states, discovered pages) and a confidence label.
- UI: coverage panel, candidate evidence, legend for unexplored and uncertain branches.

**WS6, source repairs (T22)**
- For authorized local apps whose source root is known (benchmark `benchmark/sites/<site>/<variant>.html`):
  - the model proposes **structured source edits** (closed op set: set/remove attribute, change tag, add keyboard
    handler from a vetted template, wrap with a button). No free-form code.
  - they are applied with an HTML-aware patcher to an **isolated temp copy**;
  - the copy is served by a temporary static server on a separate authorized port;
  - the affected workflow and the regression sweep are re-run against the patched copy;
  - a unified diff is reported.
- Results are labelled `source_verified` and kept separate from `overlay_verified`.

**WS7, benchmark (T23)**
- New dev portals with unfamiliar patterns:
  - delegated handlers, generated layouts, hover nav, multi-page wizard, canvas-free SVG/icon buttons, custom dropdowns;
  - **accessible negative controls** (same widgets built correctly).
- `BENCHMARK_AUTHORING.md`: an interface for independent authors (portal format, label schema, oracle requirements, rules).

**WS8, safety (T24)**
- Scope:
  - authorized origins plus a path prefix;
  - a **URL denylist for GET navigation/fetch** in crawl contexts (logout, delete, remove, unsubscribe, cancel, pay, …);
  - configurable `ACCESSPATH_CRAWL_DENY`;
  - the agents' navigation is confined to scope.
- Agents: workflow submissions are allowed only to authorized origins (unchanged), and commit actions only within explored workflows.
- **API token**: random per data dir; required on every `/api/*` route except health. The UI receives it through an
  HttpOnly SameSite=Strict cookie set when `index.html` is served.
- **Default spending limit**: $0.25 per exploration when none is given.

**WS9, evaluation (T25/T26)**
- Ablation flags in `ExploreOptions`: `listeners`, `dynamic`, `vision`, `ai_second_pass`, `investigate`.
- `explore-bench --ablation`.
- Freeze tag `phase3-freeze` → independent held-out authoring → one first run, then repeats reported separately.


## 5. Sequencing, freeze and evaluation protocol

1. T16 matrix (done) → WS1 → WS2 → WS3 → WS4 → WS5 (engine) with unit and browser tests after each.
2. WS8 (safety) → WS6 (source repair) → WS7 (dev portals + authoring interface).
3. Iterate on **development data only**: dev portals, old held-out portals (now dev), and the scenarios.
4. Ablations on development data (T25).
5. **Freeze**: commit + tag `phase3-freeze`.
6. A fresh, independent agent authors `heldout3` portals from `BENCHMARK_AUTHORING.md` alone, plus labels and an
   oracle. They are committed before any run.
7. First run (1 rep, reported as first-run) → repeats (2 more reps, reported separately). No engine change after the
   freeze; analysis is documentation only.
8. Report (T27).


## 6. Cross-cutting concerns

- **Security:**
  - API token, GET denylist, default budget (WS8);
  - website content stays untrusted;
  - screenshots sent to the vision model contain only synthetic local pages;
  - no model code is executed;
  - source edits come from a closed op set.
- **Testing:** every WS adds unit and browser tests; the full suite runs before the freeze.
- **Backward compat:** stored Phase 2 explorations still render (new fields are optional).
- **Observability:** candidate evidence, probe budget use and coverage are recorded in the result and in SSE events.
- **Performance:** more probes per state. Budgets are kept, and a time budget is reported if hit.
- **Docs:** README, ARCHITECTURE, BENCHMARK, RESULTS, LIMITATIONS, DEVELOPMENT_LOG, AI_USAGE updated in T27.
- **Data migration:** not affected (JSON results; schemaless additions).


## 7. Risks, open questions, scope boundary

**Risks**
- **More false positives:** a pointer-only candidate that the standard agent clicks, but the keyboard user reaches
  another way. *Mitigation:* the barrier still needs the analyzer's evidence and a repeat, and the accessible
  negative controls measure precision.
- **The vision model may not exist or be cheap enough.** *Mitigation:* off when unavailable; structure-only path.
- **Hover probes on menus can explode the state count.** *Mitigation:* fingerprint dedup and budgets.

**Open question**
- ❓ Is the independent held-out author independent enough? It is a fresh model session with no engine access, but the same model family; this is disclosed.

**Scope**
- MVP: WS1–WS5, WS8, WS9.
- WS6 and WS7 are in scope.
- Follow-on: real-site evaluation, canvas-only widgets (vision-driven pointer), touch gestures.


## 8. Execution log

All dates 2026-12-05. "Dev" means data used during development: splits dev (Phase 2 dev), dev2 (Phase 2 held-out,
used for development from T16 on) and dev3 (new Phase 3 dev portals).

| Step | What was done | Verification |
|---|---|---|
| T16 | Failure matrix for the 12 held-out misses (§2), 3 reps each, by stage | crawl/plan/agent probes per page; findings consistent across reps |
| WS1 | Listener registry init script (records types only), `pointerEvidence`, `visualLabel`, `groupContext`, container demotion (delegation parents are not controls, their items are), `pointer_only` incl. delegated+cursor; vision set-of-marks naming (`explore/vision.py`) for verified controls without any derivable name | `tests/test_phase3.py` (delegated items, image tiles, negative controls not pointer-only) |
| WS2 | Crawler rewrite: effect/reveal/hover probes, in-form reveals with commit-word guard, nested reveals (depth 2), fingerprint dedup, per-state action budget, unexplored-branch log, REVEALED controls merged into parent observation and validation set | custom dropdown options, hover-menu page unreachable, accessible disclosure kb_ok (tests) |
| WS3 | `set_date` on native temporal inputs (segment click + typed digits), choose-on-custom-set → activate option, `MouseMove` action (pointer only; keyboard policy rejects it), keyboard agent accepts focus-reveal for hover triggers | differential probes: shelter/pass/pay/campsite barrier_confirmed with correct plans; utility/start no_barrier |
| WS4 | Discovery prompt v2, targeted second pass only when every proposal named a missing control, investigation sees controls visible at failure; plan cache = content-addressed LLM cache (key includes model, prompt with the state observation, image hashes) | unit tests; ablation "multimodal" vs "full" measures the extra calls |
| WS5 | `explore/coverage.py`: per-workflow status + confidence, keyboard-unreachable states with evidence edge, untested task states, unexplored branches by reason; UI "Coverage" tab | `test_coverage_separates_confirmed_from_unknown`, vitest coverage view |
| WS6 | `repair/source.py`: closed op set (set/remove allow-listed attribute, retag to button/a, add_key_activation and hover_on_focus from reviewed templates, selectors JSON-embedded), JS-disabled parse/serialize, temp copy served on a free local port, workflow + sweep re-run; `source_repair` reported separately; UI shows diff | manual probe: pay (retag), campsite (key activation), shelter (hover_on_focus) all no_barrier on the patched copy; original stays barrier_confirmed (test) |
| WS6 fix | Overlay regression sweep previously ran WITHOUT the overlay (it re-ran other workflows on the unmodified site). Fixed: the sweep now injects the same overlay | code review; Phase 2 "verified" repairs therefore had a weaker sweep than documented (noted in LIMITATIONS) |
| WS7 | Dev portals market + housing (`benchmark/tools/phase3_dev_portals.py`), labels split dev3, oracle `tests/test_dev3_oracle.py` (22 checks pass); `BENCHMARK_AUTHORING.md` | oracle |
| WS8 | Crawl deny regex for GET/navigation (read-only: any request; all contexts: navigations), API token (file in data dir, 0600; header, Bearer or HttpOnly SameSite=Strict cookie set on index), Host allowlist (421), default $0.25 spending limit per exploration, Vite dev proxy adds the token server-side | `test_api_requires_token_and_known_host`, `test_crawl_deny_list_blocks_destructive_navigation` |
| WS9 | `explore-bench --ablation semantic|events|dynamic|multimodal|full`, `--truth`, per-split metrics; `axe-portals` baseline | `test_ablation_ladder_is_cumulative` |
| axe | axe-core 4.10.3 on the labelled dev pages as loaded (sanity check on a broken fixture page finds 7). Rerun after the freeze on all 40 dev pages: 0/15 blocked pages flagged | `reports/explore/phase3-dev/axe-dev+dev2+dev3.json` |
| Dev run 1 | dev2+dev3 full: discovery 1.0, barriers TP8 FP2 FN0 TN12. FPs (transit/lost, parks/swim) = keyboard agent pressed Enter on a native radio (submits the form) | fixed: Space-only on checkable native inputs; radio steps normalised to `choose`; radio groups entered with Tab + arrows. Re-probes no_barrier |
| Dev run 2 | all 8 dev portals (before the items below): TP12 FP0 FN1 TN20. FN transit/alerts: the model planned `choose "Line 4"` on a listbox option; the standard agent could not choose it | `choose/select/check` on an item role (option, menuitem*, treeitem, gridcell, tab) whose target names the item → `activate`. Probe: barrier_confirmed (keyboard trap) |
| WS7b | Dev portal gym: shadow-DOM pointerdown picker (blocked), accessible shadow-DOM picker, APG tabs hiding a required select, same-origin iframe form, pointer-only drag (blocked), accessible drag and drop; oracle extended (frames, drag) | oracle 36 checks |
| WS1b/3b | Shadow DOM (open roots) and same-origin iframes: deep traversal, `host >>> inner` fingerprints, frame offsets, deep hit test and focus; signature adds shadow text + look hash; keyboard reach into composites (Tab in, arrows), automatic activation accepted; action-aware target preference (`want` predicate in keyboard reach; `takes_action` tie-break in plan validation); drag step (pointer: press-move-release; keyboard: grab/move/drop with Space/Enter); drag affordance evidence (`draggable`, `dragstart`, grab cursor + press listener) | `tests/test_phase3.py` shadow/iframe/tabs/drag tests; 252 backend tests pass |
| Dev run 3 | 9 dev portals, full (commit 799506c): TP15 FP0 FN0 TN25, unreachable 6/6, alternatives 12/15 (3 over-matches: a different end result accepted as a "trade-off"), repairs 10/15 | led to the four items below |
| WS6b | Overlay: shadow-aware queries/containment/focus; transforms retried until their items exist and refreshed for late items; `listbox_keys` makes open options focusable; new `keyboard_drag` transform; selector parameters counted at load and fed back with nearby markup when they match nothing. Pointer agent closes a covering popup (Escape, then a click on neutral text). Free-text dates without a hint typed in the browser locale's short format | overlay probes: gym/book, market/delivery, market/pickup, gym/session, school datepicker all no_barrier |
| WS4c | Alternative prompt: only the route may differ, never the end result (examples kept generic, not the dev pages) | run 4: alternatives 13/14 |
| Dev run 4 | commit 32fddd8: TP14 FP0 **FN1** TN25. FN = clinic roving radiogroup: the plan picked the first option, the only keyboard-operable one, so that workflow correctly passed and the page went untested | general fix: option-coverage variants (a passing workflow re-run with another member of its choice set; deterministic, max 4) |
| WS3c | Keyboard: select on a non-focusable listbox reaches the option itself; focus on a button/link that contains the visible target **text** reaches it (never when the target is itself a control); an already-grabbed item is not re-grabbed | transit/alerts trap repair and two-drag session repair verified; 263 backend tests |
| Dev run 5 | commit 838f64f (= frozen engine): TP15 FP0 FN0 TN25, unreachable 6/6, discovery 1.0, repairs 15/15, alternatives 12/15 (school over-match; clinic and utility missed), $0.0151, 111 s/exploration. Option variants: 4 run, 1 found the clinic barrier | `reports/explore/phase3-dev/20261206-010815-full-dev+dev2+dev3.json` |
| Freeze | Tag `phase3-freeze`. Alternative matching left as is (variance both ways; not tuned further on dev). Ablations and the Phase 2 comparison run on the frozen engine | — |
| WS4b | Workflow budget allocated round-robin (every task state gets one workflow before any gets a second); default budget 8 → 12 (gym has 9 task states) | gym live run: all 7 labelled pages discovered before the change except trainer (budget) |

| Post-freeze: UI | Repairs tab shows overlay and source patch separately; screenshots; e2e axe covers Coverage (00ecd7d). `git diff phase3-freeze -- backend/accesspath` empty | 17 vitest, e2e 2 passed |
| heldout3 authored | Fresh agent session given only BENCHMARK_AUTHORING.md, `_shared/`, oracle example, fixtures. 4 portals, 22 workflow pages (9 blocked), 4 unreachable; oracle 75 checks pass; committed d1b0cd5 before any run; labels unchanged | `benchmark/heldout3_truth.yaml` |
| **heldout3 first run** | Frozen engine, 1 rep: TP5 FP0 FN4 TN13 (P 1.00, R 0.556), unreachable 2/4, alternatives 5/5, overlay repairs 4/5, $0.0074 (b49a80f) | `reports/explore/heldout3-first-run/` |
| heldout3 repeats | 2 reps: TP10 FP2 FN8 TN24 (P 0.833, R 0.556); FP = permits/inspection both reps (plan targeted the spinbutton's mouse-only ▲ button) (099f868) | `reports/explore/heldout3-repeats/` |
| Failure analysis | locker (symbol-only "+" names rejected), fence (canvas), tuneup (custom slider not dragged), warranty (hover-only same-name buttons), tour (links in revealed hover state not followed), fee-schedule (CSS-only hover). Not fixed (frozen) | RESULTS.md §0.2 |
| Ablations | dev+dev2+dev3, 1 rep: semantic R 0.40 → events 0.80 → dynamic 1.00 → multimodal 1.00 → full 1.00; inconclusives 11/8/9/7/5; cost $0.0068→$0.0151 | `reports/explore/phase3-ablations/` |
| Comparisons | Phase 2 engine: dev R 0.333 (P 1.00), heldout3 R 0.222 (P 0.50). axe-core 4.10.3 keyboard rules: 0/15 dev, 0/9 heldout3 blocked pages | `reports/explore/phase2-engine/`, `phase3-ablations/axe-*` |

## Context Handoff (for downstream skills)

- Engine frozen at `phase3-freeze` (7b7ac8e). heldout3 is spent: it was run and analysed, so a fix for its failures
  must be evaluated on a new held-out set written through `BENCHMARK_AUTHORING.md`.
- Prioritised improvements (from the heldout3 failure analysis, in order of expected recall gain):
  1. follow links inside revealed hover states, and probe CSS `:hover` menus (2 unreachable-page misses);
  2. keep symbol-only control names targetable (e.g. by `visual_label`, ordinal or role + position) (locker);
  3. disambiguate same-name controls by their container text (warranty);
  4. steer custom sliders to `set_range`/`drag` in discovery and investigation (tuneup);
  5. an "equivalent keyboard control" check before confirming a barrier on a mouse-only shortcut (inspection FP);
  6. client-routed multi-step wizards (volunteer inconclusive);
  7. coordinate-level steps for canvas, with a safety review (fence).

## Appendix A: Evidence Ledger
| Fact established | Source (`path:line` + exact text, or question asked + excerpt returned) | Confirmed by (files / research answer / both) |
|---|---|---|
| Engine unchanged since freeze | `git diff phase3-freeze HEAD -- backend/accesspath` → empty | files |
| heldout3 committed before the first run | `git log`: d1b0cd5 (set) precedes b49a80f (first-run report) | files |
| heldout3 first-run numbers | `reports/explore/heldout3-first-run/run.log` "Barrier TP / FP / FN / TN \| 5 / 0 / 4 / 13" | files |
| heldout3 repeat numbers | `reports/explore/heldout3-repeats/run.log` "10 / 2 / 8 / 24" | files |
| Ablation numbers | `reports/explore/phase3-ablations/{semantic,events,dynamic,multimodal}.log` "## all" tables | files |
| Phase 2 engine numbers | `reports/explore/phase2-engine/{dev,heldout3}/run.log` "5 / 0 / 10 / 24", "2 / 2 / 7 / 11" | files |
| API token auth exists | `backend/accesspath/api/app.py:146` `if settings.api_auth and path.startswith("/api/") and path != "/api/health":` | files |
| Default per-exploration cap | `backend/accesspath/config.py:93` `_env_float("ACCESSPATH_DEFAULT_EXPLORATION_USD") or 0.25` | files |
| Crawl GET denylist | `backend/accesspath/config.py:90` `crawl_deny: str = ... "ACCESSPATH_CRAWL_DENY", DEFAULT_CRAWL_DENY` | files |
