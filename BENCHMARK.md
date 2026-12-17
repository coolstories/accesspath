# Benchmark methodology

AccessPath has two benchmarks. Both run only against synthetic local pages served by
`accesspath/bench/server.py`, and both score against ground truth that the system under test never
reads. `tests/test_ground_truth_isolation.py` checks that no module on the decision path (agents,
browser, planner, analysis, verify, llm, explore, repair) references the label files.

## 1. Scenario benchmark (deterministic plans, no AI)

**Question:** given a task with explicit semantic steps, does AccessPath correctly decide whether a
keyboard-only user can complete it? How does that compare with axe-core?

**Construction.** 30 scenarios in 6 categories, 5 each:
- inaccessible control
- focus management
- form / date picker
- modal dialog
- keyboard trap
- accessible control (custom widgets built correctly)

Most scenarios have a `broken` and a `fixed` variant; accessible-control scenarios have one
`accessible` variant. That gives 54 cases: 19 keyboard blockers and 35 passable. Each scenario has:
- a task file in `benchmark/scenarios/<id>.yaml` (steps targeted by visible labels; no labels about barriers);
- pages in `benchmark/sites/<id>/<variant>.html` (shared CSS/JS in `sites/_shared/`, synthetic data only);
- a label in `benchmark/ground_truth.yaml`: `keyboard_blocker`, the `culprit` selector, expected
  non-blocking issues, and the split.

**Splits.**
- *dev* (10 scenarios, 17 cases) was used while building the agents and analyzer.
- *heldout* (20 scenarios, 37 cases) was authored after the Phase 1 freeze commit `5a559d3` (added in `a425e2d`).

The held-out set was evaluated once with the frozen code (`d3e1fa3`). It then underwent failure
analysis, so **it is no longer an unbiased held-out set.** Later scenario-benchmark numbers are
development data (see DEVELOPMENT_LOG.md).

**Page oracle.** `benchmark/oracle/validate_pages.py` is a scripted, hand-written Playwright check,
independent of AccessPath. It confirms that every page can be completed with the mouse, and that
every passable page can be completed with the keyboard while every blocker page cannot.

**Systems compared.**
- *AccessPath*: positive iff the verdict is `barrier_confirmed`. Every other verdict, including
  `inconclusive` and errors, counts as negative.
- *axe-core 4.10.3, element-mapped*: positive iff axe reports a violation (any impact) whose node is
  the labelled culprit element, an ancestor of it or a descendant of it, in any state the standard
  session visited. To compute this, the harness passes the culprit selector to the evaluator's axe
  probe (never to the agents or the analyzer); it is also used for localization scoring.
- *axe-core, any serious/critical*: positive iff axe reports any serious or critical violation on the page.

**Scoring unit.** One differential run. Every case is run 3 times, so there are 162 runs. The
harness reports:
- TP/FP/FN/TN, precision, recall and F1, plus the false-positive rate on accessible custom controls;
- completion rates per agent, inconclusive counts and verdict consistency across repetitions;
- localization: whether the blocking finding's element overlaps the culprit;
- non-blocking issue detection;
- repair verification: for each broken/fixed pair, `compare(broken, broken-repro, fixed)` must
  report `verified_fix`;
- run time and model usage (0 calls in this benchmark).

**Reproduce.** `cd backend && uv run python -m accesspath.cli bench --repeat 3` writes `reports/benchmark/latest.{json,md}`,
`runs.csv` and `cases.csv`.

## 2. Exploration benchmark (AI-first, Phase 2)

**Question:** starting only from a portal's home page, does AccessPath find the workflows,
detect which ones are blocked for keyboard users, find keyboard-unreachable pages, pick the right
accessible alternative, and verify a repair? What does that cost?

**Construction.** Multi-page synthetic portals. Each home page links to workflow pages, to
informational pages and, for some blocked workflows, to an accessible *alternative* with a
documented trade-off (fewer choices, a fee or a delay). Some portals contain pages that can only be
reached with a pointer.

| Split | Portals | Workflow pages (blocked) | Keyboard-unreachable pages | Authored |
|---|---|---|---|---|
| dev | clinic, school, library | 11 (5) | 1 | During Phase 2 development (`benchmark/tools/portal_pages.py`); several workflow pages reuse Phase 1 scenario pages |
| heldout | transit, utility, parks | 12 (5) | 2 | After the Phase 2 freeze (tag `phase2-freeze`, commit `e1bf8c3`), in commit `2700568`; every page is new (`benchmark/tools/heldout_portals.py`) |

The held-out portals deliberately use patterns that the development data did not contain, as well
as correctly built custom widgets that should not be flagged:
- **Barriers:** div tiles without a role, clickable SVG map markers, a hover-only menu, a dialog
  whose confirm control is a plain div, a Tab-swallowing listbox, a pointer-only `<span>` link.
- **Correct widgets:** an APG radio group, a native `<dialog>`, a disclosure, a native date input.

**Ground truth.** `benchmark/explore_truth.yaml` lists, per portal:
- the workflow pages, each with `blocked`, the expected `alternative` (or null) and `preserves_outcome`;
- `cost_usd` where an alternative adds a fee;
- the keyboard-unreachable pages.

Labels come from how the pages are built. For the held-out set they are validated by an
independent oracle (`backend/tests/test_heldout_oracle.py`):
- every workflow page can be completed with scripted pointer actions;
- every passable page can be completed with scripted Tab/typing/arrow/Space/Enter;
- every blocked page has its required control outside the Tab order (or a Tab trap);
- every unreachable page is absent from the start page's Tab stops.

**Scoring** (`accesspath/bench/explore_harness.py`, after the explorations finish):
- *Discovery recall*: labelled workflow pages on which at least one workflow was discovered and tested.
- *Discovery precision*: tested workflows that start on a labelled workflow page.
- *Barrier detection*, per labelled workflow page per exploration:
  - TP: blocked, and a workflow on it was `barrier_confirmed` and reproduced on repeat.
  - FN: blocked, but never confirmed. This includes "missed", where no workflow on the page was ever tested.
  - FP: passable, but confirmed.
  - TN: passable, and not confirmed.
  - An `inconclusive` verdict is therefore an FN on a blocked page and a TN on a passable page.
- *Keyboard-unreachable pages*: graph states (not revealed panels) with `keyboard_reached = false`,
  compared with the labels.
- *Alternatives*: for each confirmed barrier, correct if the alternative that the keyboard agent
  completed is the labelled one, or if none was found where none exists.
- *Repairs*: confirmed barriers whose sandboxed AI repair was verified.
- *Cost*: provider-reported USD, tokens, calls, cache hits; wall time.

Every exploration that was started is scored and reported, including errors. Model responses are
**not** cached in benchmark runs unless `--cache` is given, so each repetition measures fresh model behaviour.

**Reproduce.** This needs `OPENROUTER_API_KEY` and makes paid calls, about $0.001 per exploration:

```bash
cd backend
uv run python -m accesspath.cli explore-bench --split dev --repeat 3
uv run python -m accesspath.cli explore-bench --split heldout --repeat 3 --out ../reports/explore/heldout
```

## 3. Exploration benchmark, Phase 3

Same construction, ground-truth format and scoring as §2. Phase 3 changed the splits:

| Split | Portals | Workflow pages (blocked) | Keyboard-unreachable pages | Status |
|---|---|---|---|---|
| dev | clinic, school, library | 11 (5) | 1 | development |
| dev2 | transit, utility, parks | 12 (5) | 2 | Phase 2 held-out; **development data since T16** (failures analysed page by page) |
| dev3 | market, housing, gym | 17 (5) | 3 | written during Phase 3 development (`benchmark/tools/phase3_dev_portals.py`) |
| **heldout3** | permits, cowork, pantry, repair | 22 (9) | 4 | written after `phase3-freeze` by a separate agent session from `BENCHMARK_AUTHORING.md` only; committed (d1b0cd5) before any run; truth in `benchmark/heldout3_truth.yaml`, oracle `backend/tests/test_heldout3_oracle.py` (75 checks) |

dev3 and heldout3 add patterns the Phase 2 sets lacked: shadow DOM, same-origin iframes, drag and drop, delegated and
`pointerdown`/`mouseup` handlers, canvas, custom sliders and steppers, spinbutton time pickers, virtual scrolling, client-side
wizards, toasts, CSS-only hover menus. Each has accessible negative controls.

**Ablations** (`--ablation`, `accesspath/bench/explore_harness.py` `ABLATIONS`), on dev+dev2+dev3, one repetition each:

| Ablation | What is on |
|---|---|
| `semantic` | DOM and accessibility-tree candidates only; no event-listener evidence, no dynamic probes, no vision, no second pass or investigation; no option variants |
| `events` | + listener, delegated-handler and cursor evidence, pointer-only candidates |
| `dynamic` | + hover/focus/menu reveal probes, revealed states, option-coverage variants |
| `multimodal` | + set-of-marks vision labels for unnamed controls |
| `full-no-operator` | + AI second pass on rejected proposals and AI failure investigation (the Phase 3 shipped configuration) |
| `full` | + Phase 4 AI operator rehearsal: the AI performs each task live and the plan comes from what worked (the shipped configuration since Phase 4) |

**Phase 4 data.** heldout3 was used for development in Phase 4 (as dev4), so Phase 4 numbers on it are development
numbers. The Phase 4 claim uses heldout4, written by a fresh agent after `phase4-freeze` and committed before any run.
The first run is reported separately from the repeats. Test-only fixtures for the new step kinds are in
`benchmark/sites/t4-fixtures/`; they belong to no benchmark split.

**Journey-map metric (Phase 4).** "Unreachable pages confirmed (journey map, red)" scores the same labelled
keyboard-unreachable pages as "Keyboard-unreachable pages", against a stricter prediction. A page counts only if its
journey node is `blocked` (its navigation task was confirmed on a repeat run) or `blocked_upstream`. A page the crawl
merely did not reach with the keyboard does not count. Navigation tasks are excluded from workflow-page scoring.

**Comparisons.** The frozen Phase 2 engine (`phase2-freeze`, run from a separate worktree) on the same dev splits and on
heldout3; axe-core 4.10.3 on every labelled workflow page (`axe-portals`).

**Held-out protocol.** The first heldout3 run (1 repetition) is reported as produced and kept separate from the 2 later
repetitions. Failures were analysed afterwards; the engine was not changed.

**Reproduce:**

```bash
cd backend
uv run python -m accesspath.cli explore-bench --split dev,dev2,dev3 --ablation full --out ../reports/explore/phase3-dev
uv run python -m accesspath.cli explore-bench --split heldout3 --truth ../benchmark/heldout3_truth.yaml --ablation full --out ../reports/explore/heldout3
uv run python -m accesspath.cli axe-portals --split heldout3 --truth ../benchmark/heldout3_truth.yaml --out ../reports/explore/axe-heldout3
```

## Threats to validity

- Both benchmarks are self-authored by the same team that built the tool, and they are small: 30
  scenarios, and 6 portals with 23 workflow pages. They show that the method works on these
  patterns. They do not show how it performs on the web at large.
- The Phase 1 held-out scenarios were analysed after their first run, so later numbers on them are
  development numbers. The Phase 2 held-out portals were run once, at 3 repetitions in one
  invocation, with the frozen engine. A failure analysis followed, and no fixes were made.
- The heldout3 author was a separate session of the same model family as the developer, with no access to the engine,
  plans or results. That removes direct tuning but not shared blind spots in what "unfamiliar" patterns look like.
- heldout3 is small (22 workflow pages, 9 blocked); one page changes recall by 11 points.
- The model is non-deterministic even at temperature 0. Repetitions show the variance; see RESULTS.md.
- Additional cost is a heuristic: dollar amounts stated only on the alternative route.
