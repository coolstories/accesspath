# Keyboard Flow Graph Upgrade (Phase 9): Implementation Plan
> Status: approved (autonomous run; see Assumptions & Checkpoint Decisions)
> Grounding: the repository-intelligence server failed to connect this session, so every repository fact was read from
> the local files (single repository, `backend/accesspath`). There are 14 ledger rows; the Large floor is 8.

## 1. Problem

AccessPath fails its live evaluations for structural reasons, not one-off bugs (rows A1–A6):

- **Coverage is lost in the crawl.** Each state probes at most 24 actions, and the crawl has a 240 s budget. On live8/live9
  that skipped 126 controls on who.int, 70 on irs.gov, 46 on stats.govt.nz and 42 on cdc.gov, plus 10–23 whole states
  per site. A barrier on a control that is never probed cannot be found. Part of the budget goes to full pointer and
  keyboard probes of ordinary links to other pages (A4).
- **Verdicts depend on AI-made tasks whose own checks fail.** Almost every inconclusive result is "the standard agent
  did not complete the task (ambiguous: all steps finished but Failed checks)": up to 7 of 15 tasks on a site (A3).
  Even crawl-found control failures are replayed through the agent pipeline as tasks, capped at 16 (A5).
- **False positives come from a keyboard side that tries one route.** It Tabs to that control and presses Enter or
  Space. A keyboard user also uses arrow keys, inner links, the section page, and the destination page. Each
  false-positive fix so far (Phases 8f–8i) patched one of these routes.

## 2. Context Summary (Checkpoint 1)

- **Repository:** this one; the engine lives in `backend/accesspath`. No other repository is involved (A1).
- **Closest existing analogue:** the crawler's per-control probe `Crawler._probe`. It clicks or hovers a control in a
  fresh context and records the effect; then, in a keyboard context, it Tabs to the same control, presses Enter/Space
  and compares. The result is an `Edge` with `keyboard_reachable` / `keyboard_ok` (A2, A7). That is already a
  point-click vs keyboard comparison, but control-local.
- **Pointer evidence:** a listener registry hooks `addEventListener` before page scripts and records each
  element's event types (A8). CDP `DOMDebugger.getEventListeners` is used in `evaluator/instrument.py` (A9).
- **Dev data available, never used as a benchmark:** live1–live9 references hold 522 independently audited tasks, 65
  of them blocked, on 79 real sites (A10). All 65 blocked tasks fall into four classes (A11):
  - a control with a mouse handler that never takes focus (about 45);
  - a control that takes focus but responds to no key (4 root causes);
  - content shown only on hover (9);
  - functions inside a state only the mouse can open (dependents).
- **External research (A12, A13):**
  - KAFE (Chiou, Alotaibi, Halfond, FSE 2021; patent US11886648B2) builds a keyboard navigation flow graph by applying
    {Tab, Shift+Tab, arrows, Enter, Space, Esc} to nodes until a fixed point. It also builds a point-click graph from
    nodes that have mouse handlers.
  - KAFE reports inaccessible functionality when a mouse-operable node is unreachable from the keyboard entry point,
    or reachable but with no keyboard action that changes the DOM. Reachability over the whole keyboard graph is what
    keeps false positives out. It takes about 20 min per page.
  - A11yLTLNav: the action repertoire depends on the focused element's role; properties are checked on settled
    states. Precision 88.7%.
- **Adjacent areas (follow-on, not in scope):**
  - the AI task layer stays for multi-step forms;
  - repair and source repair are unchanged;
  - the frontend shows the same result shape.
- **Invariants:**
  - ✅ The live guard and robots.txt policy apply to every page load (A14).
  - ✅ The keyboard policy allows only key presses in keyboard contexts.
  - ✅ Ground truth is never visible to the engine.

## 3. Approaches (Checkpoint 2)

| | Approach | Philosophy | Trade-off | Decision |
|---|---|---|---|---|
| A | **Extend the crawl's edges into a keyboard flow graph that gives the verdicts** | Make the closest existing flow the detector: classify every pointer-operable node statically, probe every suspect, try the full key repertoire, then check goal-level reachability over the whole graph | Reuses `_probe`, `Edge`, sweeps and listeners; deterministic and free of AI cost. The ceiling is that a barrier needing a multi-step form still goes through the AI layer | **Chosen** |
| B | Full KAFE fixed point: every key on every node in every state | Faithful to the paper | About 20 min per page (A12), against a 45 min budget per multi-page site; most of it spent on links the browser already makes operable | Rejected: too slow |
| C | AI-first: a stronger LLM agent explores with the keyboard (InterA11y / Flow-A11y style) | Generality | Research reports weak keyboard recall (0–4 of 8 true positives) and high false-discovery rates (A13); costs money per run; not deterministic | Rejected |

## 4. Target architecture (Approach A)

```
page state ──► [W1 static classifier] every node with pointer evidence
                 ├─ native link/button/field, in the Tab sweep, activated by click/href ─► PROVEN (no probe)
                 ├─ pointer handler, never in the Tab sweep ───────────────────────────► SUSPECT unreachable
                 ├─ in the Tab sweep, non-native, click only, no key handler ──────────► SUSPECT inert
                 └─ revealed only on :hover / mouseenter, no focus counterpart ───────► SUSPECT hover-only
                                 │
               [W2 scheduler] every suspect is probed (2 per same-kind set, the rest recorded);
                              in-scope links are enqueued from their href, not probed
                                 │
               [existing _probe] pointer outcome: navigate / reveal / effect / event / nothing (= not a function)
                                 │
               [W3 key repertoire] handles = the node, its focusable inner element, its owner, its label;
                                   keys = Enter, Space, then ArrowDown/Right from the opener or inside a composite,
                                   focus alone, Escape
                                 │ failed
               [W4 goal reachability] over the keyboard graph of the whole crawl:
                                   - navigate goal: target URL reached by keyboard-ok edges from the start
                                   - information goal (hover, tooltip, hint text): the lines are visible in a
                                     keyboard-reachable state or on the link's destination
                                   - action goal: the same outcome by another control in the same state
                                 │ none
               [W5 graph verdict] repeat the pointer outcome and the keyboard failure in fresh contexts → CONFIRMED
                                  controls only inside pointer-only states → DEPENDENT on the root barrier
```

## 5. Workstreams

**W1: static pointer/keyboard classifier.** Adds `CLASSIFY_JS` to `browser/scripts.py` and a new
`explore/kfg.py`.

- **Pointer evidence:**
  - listener types on the node, or on an ancestor up to a delegation root (registry, A8);
  - `cursor:pointer` that the parent does not have;
  - role or onclick;
  - CSS `:hover` rules that change `display` / `visibility` / `opacity` of descendants with no `:focus` or
    `:focus-within` counterpart (read from `document.styleSheets`, same-origin; cross-origin sheets are unreadable and
    recorded).
- **Keyboard evidence:**
  - in the crawl's Tab sweep (exists, A7);
  - native activation semantics;
  - key listeners (keydown/keyup/keypress) on the node or an ancestor.
- **Output:** a class per node and a reason.

**W2: probe scheduler.** Changes `Crawler._probe_candidates`.

- Suspects come first and are never cut by the per-state cap. Same-kind sets keep 2 representatives.
- PROVEN links are not probed. Their `href` is enqueued as a state with a keyboard-proven navigate edge, which records
  the Tab stop count.
- The live time budget is raised by the time saved.

**W3: key repertoire.** A new `keyboard_repertoire()` in `explore/kfg.py`, called from `_probe` when Enter/Space
fails. Handles and keys are as in §4. Each attempt runs in a fresh keyboard context, at most 6 per edge.

**W4: goal reachability.** A new `kfg.reachable(goal)` over the `AccessibilityGraph`:

- **Keyboard-reachable pages:** BFS from the start over navigate edges with `keyboard_ok`, plus PROVEN links.
- **Information goals:** the edge's `effect_lines` / `effect_text` shown in a keyboard-reachable state.
- **Navigate goals:** the target URL is a keyboard-reachable page.
- **Action goals:** the same signature from another keyboard-ok edge in the same state.

**W5: graph verdicts.** In `pipeline.py`, edges with `keyboard_ok=False` and no route become verdicts directly:

- `barrier_confirmed` after a fresh repeat;
- `inconclusive` only when the pointer outcome does not repeat.

They are reported as `kind: "control"` results with evidence. This replaces `control_tasks()`, which went through the
agent replay. Controls found only inside pointer-only states are reported as dependents of the root edge.

**W6: dev benchmark on real sites ($0).** New `bench/dev_real.py`:

- Runs crawl + graph verdicts (no AI) on the live1–9 sites.
- Scores against their references through a dev scoring key (`benchmark/dev_real_key.yaml`: for each blocked
  reference task, a CSS selector or name taken from its `controls`). The key is written once and never read by the
  engine.
- Reports recall, false positives (engine barriers on controls the reference marks passable) and unmatched findings,
  which are hand-checked.

**W7: integration and reporting.** Wires the classifier into the crawl, the verdicts into the result and summary,
`live_harness` options and `latest.md`, plus tests with synthetic fixtures for each class.

## 6. Tasks

| # | Task | Acceptance criteria | Trad. | Agentic |
|---|---|---|---|---|
| T1 | CLASSIFY_JS + kfg.classify | Fixtures: a never-focusable click div is SUSPECT unreachable; a tabindex=0 div with click only is SUSPECT inert; a CSS-hover-only submenu is SUSPECT hover-only; a native link/button is PROVEN; delegated listeners count | 3d | 3h |
| T2 | Scheduler: suspects first and uncapped, links not probed | On a page with 60 links and 5 suspects, all 5 are probed and every link enqueued; unit test on probe order | 2d | 2h |
| T3 | Key repertoire | ArrowDown menu, inner-link tab, focus-revealed and label-handle fixtures pass by keyboard; a click-only div still fails | 3d | 3h |
| T4 | Goal reachability | A submenu link reached via the section page is not a barrier; a tooltip shown on the destination is not a barrier; add to cart has no route | 3d | 3h |
| T5 | Graph verdicts + dependents + repeat | Barrier fixtures confirmed without AI; a flaky effect gives inconclusive; a dialog function under a pointer-only opener is reported as a dependent | 3d | 3h |
| T6 | Dev real-site benchmark + key | Runs all live1–9 sites crawl-only and prints recall/FP per site and in total | 3d | 4h |
| T7 | Integration, tests, full suite | Full suite passes; PHASE9.md written | 2d | 2h |

## 7. Sequencing

T1 → T2 → T3 → T4 → T5 → T6, then iterate on dev data until it stops improving → T7 → freeze (`phase9-freeze`) →
re-commission the live10 audits on the already chosen, unseen live10 sites → pre-register → run once.

The critical path is T6's dev loop.

## 8. Cross-cutting concerns

- **Security and network safety:**
  - every load still goes through `isolated_context` (live guard, robots.txt, scope, paced loads);
  - reading stylesheets is read-only;
  - no model-generated code.
- **Cost:** graph verdicts use no AI. The AI layer keeps its ceiling.
- **Performance:** fewer probes on links and more on suspects. The per-site time budget is unchanged (45 min).
- **Backward compatibility:** results keep their shape. Control verdicts get `kind: "control"`.
- **Observability:** each verdict carries its evidence chain (class, probe, repertoire tried, routes searched).
- **Not affected:** data migration, rollback (git tags), docs beyond PHASE9.md.

## 9. Risks and mitigations

- **Static classification is wrong.** Mitigation: it only decides what to probe. Verdicts always come from dynamic
  probes.
- **Goal reachability over-credits** (text shown elsewhere is not the same function). Mitigation: only information
  goals use text, and action goals must stay in the same state.
- **Overfitting to dev data.** Mitigation: general mechanisms only (no site names or selectors in the engine); the dev
  key stays outside the engine; the honest measure is live10, run once after the freeze.

## 10. Open questions

- Cross-origin stylesheets can't be read, so a CSS-hover-only menu there is found only by the hover probe, which
  already exists.

## 11. Scope

- **MVP:** T1–T7.
- **Follow-on:**
  - keyboard trap detection (Tab cycle without the wrap edge, per KAFE);
  - focus-order failures;
  - dialog focus management.

## 12. Assumptions & Checkpoint Decisions

The user directed "a major upgrade… do research" and earlier said to proceed on my own decisions. The checkpoints were
therefore decided here:

- **Checkpoint 1:** the context above.
- **Checkpoint 2:** approach A. It is the simplest that extends the closest existing flow, and B and C were rejected
  for cost and recall.
- **Checkpoint 3:** this plan.

The live10 audits that were running were stopped before any output was read, because the engine is changing. They
will be re-commissioned after the freeze.

## Appendix A: Evidence Ledger
| Fact established | Source (`path:line` + exact text, or question asked + excerpt returned) | Confirmed by (files / research answer / both) |
|---|---|---|
| A1 Engine in this repository only; pipeline phases crawl→discover→rehearse→test→alternatives→impact→repair | `backend/accesspath/explore/pipeline.py:1102 ("await self._phase(\"crawl\")")`, `:1161 ("await self._phase(\"test\")")` | files |
| A2 Crawler probes each control with the pointer, then the keyboard | `backend/accesspath/explore/crawler.py:892 ("Pointer, then keyboard, for one control.")` | files |
| A3 Inconclusive results are mostly AI-task check failures | live8/live9 `latest.json` tally: "The standard agent did not complete the task (ambiguous: all steps finished but" ×5–7 per site | files |
| A4 Per-state action budget and links take probe budget | `crawler.py` `_probe_candidates`: "per-state action budget ({self.limits.max_actions_per_state}) reached"; links `out.append((0, "click", c))` | files |
| A5 Crawl control failures are replayed as agent tasks, max 16 | `pipeline.py:235 ("control_tasks: int = 16")`; `journey.py:113 def control_tasks(...)`, docstring "Each is tested like any task (both agents, a repeat, and an AI keyboard user…)" | files |
| A6 Live options cap 25 states, 8 workflows, 240 s crawl | `bench/live_harness.py` `ExploreOptions(max_states=25, max_workflows=8, crawl_time_budget_s=240.0, …)` | files |
| A7 Edge records keyboard_reachable / keyboard_ok / effect lines | `explore/graph.py:58-84 ("keyboard_reachable: bool \| None = None", "keyboard_ok: bool \| None = None", "effect_lines: list[str]")` | files |
| A8 Listener registry hooks addEventListener before page scripts | `browser/scripts.py:1084 ("LISTENER_PROBE_JS")`, `:1098 ("EventTarget.prototype.addEventListener = function")` | files |
| A9 CDP getEventListeners already used | `evaluator/instrument.py:84 ("DOMDebugger.getEventListeners")` | files |
| A10 Dev references: 522 tasks, 65 blocked, 79 sites (live1–9) | inventory script over `benchmark/live[1-9]_reference/*.yaml`: "total 522 blocked 65" | files |
| A11 The 65 blocked fall into four classes | per-task `blocked_at` listing (e.g. "hint icon img tabindex=-1, never focusable"; "Pencil wrapper div receives focus … Enter, Space … do nothing"; "submenu shown only on :hover") | files |
| A12 KAFE: KNFG with {Tab, Shift+Tab, arrows, Enter, Space, Esc}; IAF = not reachable or no δ edge; ~20 min/page | patents.google.com/patent/US11886648B2 (via research agent): "a node is only in the PCNFG if it has an associated mouse event handler"; evaluation "Average runtime was about 20 minutes" | research answer |
| A13 LLM-agent auditors weak on keyboard; A11yLTLNav precision 88.7% | arxiv 2609.09379 ("Keyboard true positives range from zero to four of eight"); arxiv 2609.17959 ("274 confirmed … 88.7% precision") | research answer |
| A14 Every crawl load goes through isolated_context with the live guard and robots.txt | `browser/session.py:486 ("if action == \"continue\" and main_nav and read_only and not await ROBOTS.allowed(url):")`; `crawler.py` `_open` uses `manager.isolated_context(self.allowed, self.prefix, read_only=True)` | files |

## Context Handoff (for downstream skills)
| Item | Value |
|---|---|
| Repos | this repository; `backend/accesspath` (no index available) |
| Closest analogue | `explore/crawler.py` `Crawler._probe`, `explore/graph.py` `Edge`, `explore/journey.py` `control_tasks` |
| Constraints | live guard + robots.txt on every load; key presses only in keyboard contexts; no site-specific code; truth not visible to the engine |
| Deferred | keyboard traps, focus order, dialog focus management |
