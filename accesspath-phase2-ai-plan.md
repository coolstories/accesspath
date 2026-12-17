# Implementation Plan: AccessPath Phase 2, AI-first autonomous differential exploration
> Status: complete. Approved by the user ("write a specific build plan and FOLLOW it"); execution log in §6

> **Initiative:** AccessPath Phase 2 | **Priority:** High | **Strategic theme:** AI as the core of autonomous accessibility testing
> **Team:** one engineer + agentic coding platform | **Created:** 2026-12-05 | **Version:** 1
> **Related:** `accesspath-plan.md` (Phase 1 plan); Phase 1 frozen benchmark at commit `d3e1fa3`

## Table of Contents
1. [Executive Summary](#1-executive-summary)
2. [Context Summary](#2-context-summary)
3. [Approach Selection](#3-approach-selection)
4. [Workstream Detail](#4-workstream-detail)
5. [Task Breakdown](#5-task-breakdown)
6. [Sequencing and Execution Log](#6-sequencing-and-execution-log)
7. [Cross-Cutting Concerns](#7-cross-cutting-concerns)
8. [Risks](#8-risks)
9. [Open Questions](#9-open-questions)
10. [Scope Boundary](#10-scope-boundary)
    - [Assumptions & Checkpoint Decisions](#assumptions--checkpoint-decisions)
11. Evidence Appendices: [A: Evidence Ledger](#appendix-a-evidence-ledger) · [B: External Research](#appendix-b-external-research-sources)

## 1. Executive Summary

**Problem**: Phase 1 AccessPath needs a hand-written task (semantic steps plus a completion condition) for every workflow it tests. Its AI planner is optional and off by default (A4). The agents are purely deterministic, and they fail on widgets they were not written for. Phase 1 held-out recall was 61.5%, with 5 blocker cases left inconclusive (A15). Nothing quantifies what a barrier costs a user. Repairs are rule-based text, never applied (A12).

**Solution**: Make an LLM, called through OpenRouter, a mandatory part of the product pipeline:
- **Explore:** a deterministic crawler builds an accessibility graph (states × interactions × which input modes reach them).
- **Discover:** the AI proposes user workflows from compact state observations.
- **Test:** each workflow runs through the existing differential engine (standard vs keyboard-only).
- **Investigate:** when an agent fails, the AI suggests alternative targets and routes. The deterministic engine executes them under the same keyboard policy and repeats the run before confirming anything.
- **Quantify:** lost workflows, unavailable choices, extra effort and alternative-route overhead are measured.
- **Repair:** the AI selects and parameterizes repairs from a vetted transform library. They are applied in a sandboxed browser context, then the affected workflow and all other workflows are retested.
- **Regression tests:** reproducible Playwright tests are generated from confirmed-barrier traces.

**Core requirement**: The AI decides what to try. Only deterministic, policy-enforced execution plus independent verification decides what is true. An AI or agent failure is never reported as an accessibility violation.

**User story**: As an accessibility engineer, I give AccessPath a start URL on a site I'm authorized to test. It finds the site's workflows on its own, shows me which ones keyboard users can't finish, what that costs them, and whether an accessible alternative exists. It proves a fix works before calling it verified.

**Key constraints**:
- Only local or authorized origins (A11).
- No model-generated code is ever executed (build.txt). Repairs are vetted transforms parameterized by the model.
- API key only from `.env`, never logged or sent to the frontend (A16).
- Real token and cost accounting from OpenRouter `usage` (A17), plus an optional local spend cap. The user enforces the account limit on OpenRouter.
- Results honest. Phase 1's held-out set is contaminated by Phase 2 work, so Phase 2 needs a new held-out set authored after a Phase 2 freeze.

**Ceremony level**: Medium. One repo and one engineer, but several genuinely different architectural choices.
**Selected approach**: A, "AI proposes, deterministic engine disposes", built as graph exploration over the existing differential engine.
**Effort (Traditional)**: 33.5 eng-days. **Effort (Agentic)**: 4.4 eng-days.
**Top risk**: Cheap-model output quality (hallucinated workflows or targets). Mitigation: schema plus perceivability validation, and execution-based verification. A bad suggestion can waste budget but cannot create a finding.

## 2. Context Summary

Single repository (`GenHacks`), read directly from files at commit `d3e1fa3`. The repository-intelligence server returned HTTP 500 during this session, so all grounding comes from files read here.

**Entities / services touched**

| Entity / service | Location | Role / change | Evidence |
|---|---|---|---|
| Differential engine | `backend/accesspath/orchestrator.py` | Reused as is: `run_agent` and `run_differential` execute each discovered workflow. Extended with optional AI investigation and a repair overlay | A1, A2 |
| Agents (`BaseAgent` step loop) | `backend/accesspath/agents/base.py` | Extended: an AI target-resolution hook on `not_found`/agent failures, and an alternative-target attempt | A2, A3 |
| LLM layer | `backend/accesspath/llm/` | New OpenRouter provider (key header, usage cost), cost ledger, response cache. Provider is mandatory for explorations | A4, A5, A17 |
| Analyzer | `backend/accesspath/analysis/differential.py` | Confirmation rules kept. Adds a repeated-execution requirement and alternative-route classification | A6 |
| Observation | `backend/accesspath/browser/observer.py`, `scripts.py` | Reused: `candidates()` / `ElementDescriptor` are the basis of compact observations | A7 |
| Storage | `backend/accesspath/storage.py` | Additive: `explorations` and `llm_cache` tables. Workflow runs reuse `runs` via `parent_id` and `kind` | A8 |
| API | `backend/accesspath/api/app.py` | Additive: exploration, graph, repair and regression-test endpoints | A9 |
| Benchmark server | `backend/accesspath/bench/server.py` | Additive: multi-page "portal" sites linking scenario pages. Static file serving unchanged | A10 |
| Browser session guard | `backend/accesspath/browser/session.py` | Exploration needs a site-wide path prefix (still a single origin) and a repair init-script overlay | A11 |
| Remediation | `backend/accesspath/analysis/remediation.py` | Kept as the fallback text. AI repairs are added alongside | A12 |
| LLM planner | `backend/accesspath/planner/llm_planner.py` | Its validation (schema plus perceivability via `targeting.score`) is reused for discovered workflows | A13 |
| Frontend | `frontend/src` | New Explore, Graph, Workflows, Impact and Repairs views. No graph library today (A14), so a dependency-free SVG layered layout is used | A14 |
| Harness | `backend/accesspath/bench/harness.py` | Extended with an exploration benchmark mode and discovery metrics | A20 |

**Closest existing analogue**: the Phase 1 pipeline of task → `run_differential` → `analyze` → `compare` (A1, A6, A9). Phase 2 generates the task from exploration instead of YAML and wraps the pipeline with investigation and repair. The LLM planner (A13) already turns an objective plus page labels into validated `TaskStep`s. Workflow discovery generalizes it from one objective to "find all objectives".

**Domain constraints and invariants**
- ✅ A barrier is confirmed only if the standard agent completed the same milestone and kind-specific deterministic corroboration holds (A6). Phase 2 keeps this unchanged and adds stricter conditions; it never loosens it.
- ✅ Keyboard mode can only act through `ActionGateway` and the keyboard policy. There is no programmatic focus or DOM mutation (Phase 1 tests `test_policy.py` and `test_engine_browser.py`). Any AI-chosen target in keyboard mode must still be reached by Tab or arrow keys.
- ✅ Without a completion condition, a run is `unverified`, never successful (A6 and the `verifier.py` docstring).
- ⚠️ Discovered workflows have no known server-state schema. Verification relies on (a) a same-origin form submission observed by the evaluator (new), (b) AI-proposed success text that is confirmed to appear in the standard run, and (c) bench `state` records when the target is the bench origin. A workflow whose success can't be verified this way is reported as `unverified`.
- ✅ Ground truth never reaches agents or the analyzer (Phase 1 test `test_ground_truth_isolation.py`). It extends to exploration ground truth.

**External insights** (Appendix B):
- Groundhog (ASE 2022, Android) re-runs the same action with and without assistive services from the same state. This is the closest prior art to differential testing, so AccessPath's originality must be claimed narrowly: web, keyboard-only, LLM-driven workflow discovery, executable repairs and consequence metrics.
- Crawljax's state-flow graph is the established model for crawling dynamic web UIs. The graph design follows it: state = DOM signature, edge = fired event.
- AXNav (Apple) uses an LLM planner plus an evaluation agent on iOS. The planner/verifier split here matches it.
- AccessGuru (2025) uses LLMs to detect and correct HTML accessibility violations. It is a static-HTML repair comparison point.

**Landmines**:
- Phase 1 evaluator bug: `<a>` without `href` is reported as tabbable, so a confirmed barrier became inconclusive (A19). Fixing it is legitimate, but Phase 1 held-out numbers must not be re-reported as held-out afterwards.
- The bench pages contain developer comments like `// Defect:` inside `<script>`. Agents read visible text only (A7), but compact observations must never include script text.

## 3. Approach Selection

### Selected: A. AI proposes, deterministic engine disposes (graph exploration over the existing differential engine)
- **Crawler:** a deterministic, bounded crawler (standard mode) explores one authorized origin. It activates links, buttons and disclosure controls but never submits forms. It records a state graph, and for each state it records which interactive elements a keyboard user can reach, by running a Tab sweep through the keyboard policy.
- **Observations:** each state becomes a compact text observation (numbered perceivable controls, headings, forms, dialogs; capped length; no script text).
- **Discovery:** the AI receives observations of the crawled states, in one batched call per site, and returns candidate workflows. Each workflow has a goal, a start state, semantic `TaskStep`s using synthetic data, and a success signal. These are validated by schema and perceivability exactly as the Phase 1 planner does.
- **Testing:** each valid workflow becomes a `TaskDefinition` and runs through the unchanged `run_differential`.
- **Investigation:** when a step fails because an agent couldn't find or operate a target, the AI is asked once, with a compact observation, for an alternative target or route. The keyboard agent retries under the same policy. A barrier is confirmed only after the deterministic corroboration passes and a fresh repeat run reproduces it.
- **Consequences:** computed deterministically from traces and the graph.
- **Repairs:** the AI chooses from a closed library of vetted repair transforms (JavaScript and HTML written by us, parameterized by selectors and labels). These are injected via `add_init_script` into a sandbox context. The workflow is then retested, plus a regression sweep over all workflows.

**Why this approach:**
- It is the highest rung on the reuse ladder: it extends the exact Phase 1 flow (A1, A6, A13).
- It keeps AI cost to a few calls per site, with deterministic traversal doing the volume.
- It is structurally incapable of turning AI failure into a finding, because findings still come only from the analyzer's deterministic rules.

### Architecture sketch
```
start URL (authorized) ──► Crawler (deterministic BFS, standard input, no submits)
                               │ states, edges, per-state keyboard reachability (Tab sweep under keyboard policy)
                               ▼
                       Accessibility Graph (JSON) ──► compact observations (cached)
                               │
                 AI: workflow discovery (1 batched call) ──► schema + perceivability validation
                               │ workflows = TaskDefinition[]
                               ▼
              run_differential per workflow (existing: standard vs keyboard-only, evaluator, verifier)
                               │ inconclusive / agent failure
                               ▼
         AI: investigation (alt target / alt route from graph) ──► same keyboard policy re-run
                               │ suspected barrier
                               ▼
         deterministic corroboration (existing analyzer) + repeat run ──► confirmed / inconclusive
                               │
             ┌─────────────────┼────────────────────────┐
             ▼                 ▼                        ▼
   Consequences (lost   Accessible alternative   AI repair selection ──► vetted transform overlay
   workflows, choices,  route search (graph BFS   in sandbox context ──► retest workflow + regression sweep
   effort, overhead)    over keyboard-reachable              ──► verified / not verified
                        edges to same outcome)   Regression test generator (from keyboard trace)
                               │
                 Cost ledger (tokens, $ from OpenRouter usage), cache, spend cap
```

### Alternatives considered
- **B. LLM drives every keystroke** (computer-use style agent in both modes). Rejected:
  - It costs hundreds of calls per workflow, against requirement 9.
  - It is non-deterministic, so repeated execution diverges.
  - A model navigation mistake looks exactly like a barrier, which works against requirement 5.
  - It discards the Phase 1 agents that already reach 100% precision on 162 runs (A15).
- **C. Vision-model exploration from screenshots.** Rejected: higher token cost per state, and it can't observe focus or listeners better than the DOM and CDP evaluator already do (A18).
- **D. AI-generated source patches applied to the page.** Rejected as the executed repair mechanism: it would execute model-written code, which build.txt forbids. Kept only as human-readable suggested source patches shown next to the verified transform (never executed).
- **E. Extend the existing flow only (AI planner per hand-entered objective).** Already exists (A13). It doesn't meet requirement 2, autonomous discovery without predefined tasks.

## 4. Workstream Detail

### WS1 LLM platform (OpenRouter, cost, cache, budget)
- **Code:**
  - New `llm/openrouter.py`: OpenAI-compatible chat completions with `Authorization: Bearer` from `OPENROUTER_API_KEY`, `response_format: json_object` and `usage: {include: true}`. It records `prompt_tokens`, `completion_tokens` and `cost` per call (A17).
  - New `llm/ledger.py` (`CostLedger`): per-exploration and global totals by purpose (discover / investigate / repair), plus an optional `ACCESSPATH_LLM_MAX_USD` cap that raises `BudgetExceeded` before a call when the cap would be exceeded.
  - New `llm/cache.py`: SQLite `llm_cache` keyed by sha256(model, system, user), storing the response text and usage. Cache hits are recorded with cost $0 and flagged `cached`.
  - `config.py` loads `.env` (minimal parser, no new dependency) and adds `llm_model_fast` and `llm_model_repair`.
  - `get_provider` adds `openrouter` and makes it the default when the key exists. Explorations refuse to start without a provider.
- **Models:** default `deepseek/deepseek-v4.1-flash-1017` ($0.02/$0.20 per M tokens). The repair model defaults to the same and is configurable (A17 shows 4 cheap models returning valid JSON).
- **Database:** additive `llm_cache` table.
- **Testing:**
  - Unit tests with a fake HTTP transport (usage parsing, cost, cache hit, budget refusal, key never appearing in logs or exceptions).
  - One opt-in live smoke test (`-m live`), skipped by default.

### WS2 Exploration engine (crawler + accessibility graph)
- **New code:**
  - `explore/graph.py`, pydantic models:
    - `StateNode`: id = hash(url path + DOM signature), url, title, compact observation, controls, keyboard-reachable control fps, dialogs.
    - `Edge`: from, to, control fp/label/role, `pointer_ok`, `keyboard_reachable`, kind = navigate | reveal | dialog.
    - `Workflow` and `AccessibilityGraph`, with BFS helpers.
  - `explore/crawler.py`, a bounded BFS:
    - Limits: `max_states` 25, `max_depth` 3, `max_actions_per_state` 12.
    - Scope: same origin only. Click targets are links, buttons, `[aria-haspopup]` and `[aria-expanded]`. It skips submit buttons and anything inside a `form` except disclosure toggles, and skips logout or destructive words (delete, remove, pay, purchase).
    - Each action runs in a fresh context replaying the path from the start, so states are reproducible.
    - For each state, the keyboard-reachable set comes from a Tab sweep through `ActionExecutor` with `KEYBOARD_ONLY_POLICY`.
  - `explore/observe.py`: compact observation built from `Observer.candidates()` + headings + dialog list, ≤ 2,500 characters, no script or style text.
- **Changes:** `session.isolated_context` accepts a site-wide `allowed_path_prefix` (e.g. `/sites/` on bench, `/` elsewhere) plus `init_scripts` for repairs.
- **Testing:** browser tests on a portal site: graph has the expected pages, crawl never submits, edges carry keyboard reachability, bounds hold.

### WS3 AI workflow discovery and investigation
- **New code:**
  - `explore/discover.py`:
    - One AI call per site, with observations of all states (deduplicated) as untrusted delimited data. The model returns JSON workflows: name, goal, start_state, steps[], success_text, expected_effect.
    - Validation reuses `TaskStep` schema and `targeting.score` perceivability against that state's candidates (A13). Workflows are de-duplicated and capped at 8 per site.
    - Synthetic values are enforced: emails end in `@example.test`; no real-looking card numbers (a Luhn check rejects them).
  - `explore/investigate.py`:
    - (a) `resolve_target`: when an agent step fails with `not_found`, or an agent failure that is not a barrier, one AI call with the step and the state's numbered controls returns an index. That element's label becomes the retry target. The keyboard agent must still reach it via Tab, and the policy is unchanged.
    - (b) Repeat confirmation: a suspected barrier is re-run once in fresh contexts and stays confirmed only if reproduced.
    - (c) Alternative routes: BFS over graph edges whose controls are keyboard-reachable, toward any state where the same workflow's first step target is perceivable. The AI ranks candidates only when more than three exist. The keyboard agent then executes the route and the workflow. Success means "barrier with accessible alternative" (the consequence is extra effort); failure means no alternative.
- **Agent change:** `BaseAgent.run` gains an optional `ctx.extra["resolver"]` hook, called once per failed step before giving up. It returns an alternative target label, and the step is retried through the normal handler. The analyzer is unchanged except that it records `ai_assisted` on steps.
- **Verification addition:** `verifier.py` gains `submission_observed`, a same-origin POST/PUT with a 2xx response recorded by the session's response listener. The bench `state` endpoint is used when the origin is the bench.
- **Testing:**
  - Mock-provider unit tests: malformed JSON, hallucinated targets, prompt injection in page text, non-synthetic data rejected.
  - Browser tests: the resolver can't bypass the keyboard policy; an AI failure yields inconclusive, never a barrier.

### WS4 Consequences, alternative routes, regression tests
- **New code:** `analysis/impact.py`, deterministic per exploration:
  - Lost workflows: count and names blocked for keyboard users.
  - Unavailable choices: options/radios/menu items the standard agent could perceive in a workflow's widgets but the keyboard agent could not reach or select, from graph reachability and the failed step's options.
  - Extra effort: keyboard key presses ÷ standard actions per completed workflow, and alternative-route extra steps.
  - Additional cost: only when a workflow's reachable alternative changes a priced choice, by parsing `$` amounts in option labels. Marked heuristic and shown only when a price is present.
- **Regression tests:** new `analysis/regression.py` emits a self-contained pytest + Playwright file per confirmed barrier. It replays the keyboard trace's key sequence from the start URL and asserts the milestone outcome (expected to FAIL while the barrier exists and PASS after the fix). It is generated from the trace with no AI. A test runs a generated file against broken (fails) and fixed (passes).

### WS5 Repairs in sandbox
- **New code:** `repair/transforms.js`, a vetted library. Each transform takes `{selector, label?, ...}`:
  - `make_button` (role=button, tabindex=0, Enter/Space → click)
  - `make_focusable_link` (href)
  - `keyboard_activate` (Enter/Space → `click()` on focus)
  - `release_tab_trap` (capture-phase Tab handler that stops page handlers inside the selector, so native focus moves)
  - `unhide_input` (display:none → visually-hidden)
  - `dialog_escape_close` (Escape → click close control) and `close_control_button`
  - `slider_keys` (role=slider + arrows/Home/End mapped to drag via value setter callbacks exposed by the page? ❓ see Open Questions; if not generic, it is excluded)
  - `select_keys` (APG keys for a custom listbox: open, arrows, Enter clicks option)
  - `keep_popover_open_on_focus` (focusout guard)
  - `restore_focus_after_remove` (MutationObserver → focus next logical control)
  - `move_focus_on_reveal`
- `repair/select.py`: one AI call per confirmed barrier with the finding, the culprit's outer HTML (truncated), listeners and the transform catalog. The model returns `{transform, params, rationale, source_patch_suggestion}`. Params are validated: the selector must be in the page and match the finding element or an ancestor/descendant; labels ≤ 80 characters.
- `repair/sandbox.py`: runs the workflow differential with `init_scripts=[transforms.js, apply(params)]` in isolated contexts. This is the "authorized sandbox environment". The live site is never modified. It then runs `compare(original, repro, repaired)` plus a regression sweep, re-running every other discovered workflow with the overlay. A fix is "verified" only if the barrier is resolved, there is no regression, and there is no new barrier.
- **Testing:** transform unit tests on the bench pages; AI selection with the mock provider; an end-to-end repair of at least 3 barrier kinds verified in browser tests.

### WS6 Persistence, API, events
- **Database:** additive table `explorations`:
  - Columns: id, start_url, status, created_at, finished_at, graph_json, workflows_json, impact_json, cost_json, error.
  - Workflow runs are stored in `runs` with `kind='workflow'` and `parent_id=<exploration id>`. Repairs are stored with `kind='repair'` and `parent_id=<workflow run id>`.
- **API:**
  - `POST /api/explorations` (start_url, limits) returns 400 if no provider is configured.
  - `GET /api/explorations` and `GET /api/explorations/{id}` (graph, workflows, impact, cost).
  - `GET /api/explorations/{id}/events` (SSE).
  - `POST /api/runs/{run_id}/repair` returns the repair run.
  - `GET /api/runs/{run_id}/regression-test` returns a text/x-python download.
  - `GET /api/llm/usage` returns totals.
- Existing endpoints are unchanged.

### WS7 Frontend
- New `Explore` page: URL, limits and an AI provider/model indicator. It refuses to run without a provider.
- Exploration view:
  - Live phase progress (crawl → discover → test → investigate → impact) with a cost meter (tokens, $, calls, cache hits).
  - **Accessibility graph:** SVG layered by BFS depth. Nodes are states, edges are colored by keyboard reachability. Nodes and edges are focusable buttons with arrow-key navigation, and an equivalent table view is provided.
  - Workflows table (verdict, AI-assisted flag, alternative route), impact panel, repairs with before/after outcome, regression-test download.
- Mode labels throughout: "AI-discovered", "AI-assisted target", "Deterministic verification".
- **Tests:** Vitest for graph keyboard navigation and rendering, and the e2e flow with axe = 0 violations.

### WS8 Benchmark and evaluation
- **Portal sites:** 3 multi-page synthetic portals under `benchmark/sites/portal-*` (dev): clinic, store and school. Each has a home page, nav, 2 to 4 workflow pages reused from existing scenarios, and distractor pages (about, help).
- **Exploration ground truth:** `benchmark/explore_truth.yaml` lists per portal the workflow pages that exist, which are keyboard-blocked, and the culprit selectors.
- **Harness `explore` mode, metrics:**
  - workflow discovery recall and precision (a discovered workflow maps to a truth workflow if its start page matches)
  - barrier precision/recall over discovered workflows
  - investigation effect (inconclusive cases resolved)
  - repair verified rate, regression rate
  - tokens, cost and calls per site, cache hit rate, time
- **Also re-run** the 54-case task benchmark with AI investigation enabled. This is reported as dev data, because Phase 1 held-out is contaminated.
- **Phase 2 held-out:** author 2 new portals and 8 new scenario pages after the Phase 2 freeze commit. Validate them with the page oracle, commit them, then run once.

## 5. Task Breakdown

### STORY: AccessPath Phase 2, AI-first exploration
| # | Task | Area | Traditional | Agentic | Blocked by | Acceptance criteria |
|---|---|---|---|---|---|---|
| T1 | OpenRouter provider, `.env` loading, cost ledger, cache, budget cap | WS1 | 2d | 0.25d | none | Mocked tests pass. Live smoke returns real usage cost. Key absent from logs, API and frontend bundle (grep test) |
| T2 | Graph models + compact observation | WS2 | 1.5d | 0.15d | none | Observation ≤ 2,500 chars, no script text (unit test on a bench page) |
| T3 | Crawler with keyboard reachability; session prefix and init-script support | WS2 | 3d | 0.4d | T2 | Portal crawl finds all linked pages within bounds. No submissions recorded during crawl. Edges carry `keyboard_reachable` |
| T4 | AI workflow discovery + validation + `submission_observed` verification | WS3 | 2.5d | 0.3d | T1, T3 | On dev portals, workflows validate. Injection page text is ignored. Hallucinated targets rejected |
| T5 | Exploration orchestrator, storage, SSE | WS6 | 2.5d | 0.3d | T4 | One exploration persists graph, workflows, runs and cost. Events stream. Cancel works |
| T6 | Investigation: AI target resolver hook, repeat confirmation, alternative routes | WS3 | 3d | 0.4d | T5 | The Phase 1 inconclusive dev cases are re-evaluated. The resolver can't bypass policy (test). AI failure yields inconclusive (test) |
| T7 | Evaluator fix: `<a>` without `href` is not tabbable | WS3 | 0.5d | 0.05d | none | Unit/browser test. Documented as made after the Phase 1 held-out run |
| T8 | Consequence metrics | WS4 | 1.5d | 0.2d | T5 | Impact JSON per exploration with lost workflows, unavailable choices, effort ratios. Unit tests |
| T9 | Regression test generator | WS4 | 1.5d | 0.2d | T5 | The generated test fails on broken and passes on fixed, for 3 barrier kinds |
| T10 | Repair transforms, AI selection, sandbox retest + regression sweep | WS5 | 4d | 0.5d | T5, T6 | At least 3 barrier kinds verified-fixed in sandbox. A wrong transform is reported not verified. No model code executed (test that params can't inject code) |
| T11 | API endpoints | WS6 | 1d | 0.15d | T5, T8, T9, T10 | API tests: 400 without provider, unsafe URL rejected, downloads work |
| T12 | Frontend: Explore, graph, workflows, impact, repairs, cost | WS7 | 4d | 0.5d | T11 | Vitest + e2e keyboard-only flow; axe 0 violations |
| T13 | Portal sites + exploration ground truth + harness explore mode | WS8 | 2.5d | 0.3d | T5 | Oracle validates portals. Harness writes JSON/CSV/MD with discovery and cost metrics |
| T14 | Phase 2 freeze, new held-out portals and scenarios (authored after the freeze), oracle validation, single benchmark run | WS8 | 2d | 0.3d | T1 to T13 | Held-out commit precedes any agent run on it. Results recorded verbatim |
| T15 | Full test run, docs (README, ARCHITECTURE, BENCHMARK, RESULTS, LIMITATIONS, DEVELOPMENT_LOG, AI_USAGE, .env.example, licences), final report | all | 2d | 0.3d | T14 | Every number in the docs comes from a generated report file |

**Total (Traditional)**: 33.5 eng-days. **Total (Agentic)**: 4.4 eng-days (basis: Phase 1 of comparable scope was built in one agentic session; the per-task basis is the file count and existing reuse noted in §4).

## 6. Sequencing and Execution Log
Order: T1 → T2 → T3 → T7 → T4 → T5 → T6 → T8 → T9 → T10 → T11 → T13 → T12 → T14 → T15. The critical path is T1–T5–T6–T10–T14. T7 is independent and goes early because it changes analyzer evidence. Status of each task is updated here as it completes.

| Task | Status | Notes / evidence |
|---|---|---|
| T1 | done | `llm/openrouter.py`, `llm/client.py` (ledger, cache, cap, one JSON retry). 8 tests in `tests/test_llm_client.py`; live smoke (`-m live`) passed. Deviation: hidden reasoning disabled by default after a probe showed it cost about 4x and truncated JSON (`ACCESSPATH_LLM_REASONING=1` re-enables it) |
| T2 | done | `explore/snapshot.py`, `explore/graph.py`; observation ≤2500 chars, no script text (test) |
| T3 | done | `explore/crawler.py`; read-only contexts block POST/PUT/PATCH/DELETE (test); school portal graph marks the mouse-only "More links" state and the transport page as keyboard-unreachable (test). Addition: editable comboboxes are opened to record their real suggestions (found necessary when the model guessed course names that did not exist) |
| T7 | done | `isTabbable()` in `browser/scripts.py`; probe confirmed Chromium reports tabIndex 0 for `<a>` without href |
| T4 | done | `explore/discover.py`. Deviation: one call per state with fields (not one batched call per site) because the answers are cacheable per page and short prompts are more reliable for a cheap model. Generic action normaliser (native select → select, radio → choose, checkbox → check) |
| T5 | done | `explore/pipeline.py`, `storage.py` explorations table |
| T6 | done | Deviation: no agent-level resolver. Investigation is a plan revision that is re-executed for BOTH agents, so the two modes always run identical plans. Repeat confirmation implemented. The agent-visible controls at failure time are captured in `orchestrator.post_step` |
| T8 | done | `explore/impact.py`, `explore/alternatives.py` (outcome comparison by submitted values; cost heuristic labelled) |
| T9 | done | `analysis/regression.py`; generated tests fail on broken and pass on fixed for unreachable / trap / no_effect (`tests/test_repair_and_regression.py`) |
| T10 | done | `repair/transforms.py` (10 vetted transforms; model supplies data only), `repair/sandbox.py` (up to 3 attempts, exact repeats rejected, at most 2 transforms per attempt, regression sweep). The date-picker repair on the school portal did NOT verify; this is reported, not hidden |
| T11 | done | `api/app.py`: explorations create/list/get/cancel/SSE, regression-test download, `/api/llm/usage`, `ai_ready` in `/api/config` (never the key). Workflow runs stored as `kind='workflow'` with `parent_id`. 6 tests in `tests/test_api_explore.py`; one live exploration through the API verified (library portal, 2 barriers, 2 verified repairs, $0.0011) |
| T13 | done | `bench/explore_harness.py`, `benchmark/explore_truth.yaml`, `accesspath explore-bench`. Dev: 15/0/0 TP/FP/FN, alternatives 14/15, repairs 12/15, $0.0092 for 9 explorations. Scenario benchmark re-run as development data (45 TP / 0 FP / 12 FN). `make_checkbox` double-toggle bug found and fixed here (before the freeze) |
| T12 | done | Explore page, live exploration view, keyboard-navigable SVG graph plus table, impact, workflows, repairs before/after, AI calls, both benchmark runs. 6 Vitest tests; e2e drives the graph by keyboard and runs axe on every tab (0 violations) |
| T14 | done | Freeze `e1bf8c3` (tag `phase2-freeze`), then held-out portals in `2700568` with oracle validation (24 checks), then one run (3 reps). Held-out: 3 TP / 0 FP / 12 FN (recall 0.20); the cause (perception gap for pointer-only controls) is documented and NOT fixed, so the held-out result stays clean |
| T15 | done | Full test run (backend 190 passed incl. e2e, frontend 16 passed); README, ARCHITECTURE, BENCHMARK, RESULTS, LIMITATIONS, DEVELOPMENT_LOG, AI_USAGE, .env.example, LICENSE, THIRD_PARTY_NOTICES, Makefile. Found and fixed: the documented `uv run accesspath` launch fails when macOS flags the venv `.pth` hidden; docs now use `uv run python -m accesspath.cli` |

## 7. Cross-Cutting Concerns
- **Security:**
  - The API key comes only from env/.env and is excluded from logs, errors, `/api/config` and the frontend. Page text sent to the model is delimited as untrusted.
  - Model output is JSON validated against closed schemas. Repairs are vetted transforms only. The crawler is same-origin and authorized-origin only, and never submits forms or clicks destructive controls.
  - Synthetic data enforcement applies to AI-chosen values.
- **Data migration:** additive tables only (`CREATE TABLE IF NOT EXISTS`). Existing DBs keep working.
- **Backward compatibility:** all Phase 1 endpoints, CLI commands and the task benchmark stay. Phase 1 tests must keep passing.
- **Observability:** each LLM call is recorded (purpose, model, tokens, cost, cached, latency) in the exploration's `cost_json` and the SSE stream.
- **Performance:** crawl bounds; one discovery call per site; investigation calls only on failure; cache. Target ≤ 3 minutes and ≤ $0.05 per dev portal (to be measured, not assumed).
- **Testing:** mock provider for all automated tests (no paid calls in CI); one opt-in live test; the benchmark makes live calls (user-approved OpenRouter use).
- **Rollback:** not affected (local tool, no deployment).
- **Documentation:** updated docs list AI usage, cost and limits honestly.

## 8. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Cheap model proposes poor or hallucinated workflows | M | M | Perceivability validation; discovery measured against ground truth; repair model configurable |
| AI-assisted resolution masks a real barrier, e.g. finds an alternative that is not equivalent | M | H | Alternative routes are reported as "barrier with alternative", never "no barrier"; outcome equivalence is required via the same success check |
| Crawler side effects on a real site | L | H | Authorized origins only; no submits; destructive-word blocklist; documented |
| Repair transform too generic and "fixes" by bypassing behaviour | M | M | Verified only by the full workflow outcome plus regression sweep; transforms listed with exact semantics |
| Cost overrun | L | M | Local cap option; OpenRouter account limit (user); cache; batched calls |
| Held-out contamination | H (if careless) | H | New held-out set authored after the Phase 2 freeze commit; git history proves order |

## 9. Open Questions
- Can a generic `slider_keys` transform make a pointer-only drag slider operable without page-specific knowledge? Suggested default: try it in development. If it isn't generic, drop it and report that slider repairs are unsupported.
- Should alternative-route discovery count a route through a different page that reaches the same form? Default: yes, if the same success check passes.

## 10. Scope Boundary
**In scope**: everything in §4 on authorized origins and the local benchmark.

**Out of scope** (follow-on):
- Screen-reader emulation
- Multi-origin sites
- Authenticated crawling
- Applying repairs to real repositories (suggested patches are shown, not applied)
- Visual or zoom testing
- CI integration

## Assumptions & Checkpoint Decisions
- **Checkpoint 1 (context):** the summary is in §2. The user's instruction was to write the plan and follow it, so the plan proceeds without waiting.
- **Checkpoint 2 (approach):** A, B, C, D and E were compared. A was chosen as the simplest extension of the existing flow that meets all 10 requirements while keeping verification deterministic.
- **Checkpoint 3 (plan review):** proceeding per the user's instruction; deviations are logged in §6.
- **Provider decision (asked and answered):** OpenRouter cheap model; key in `.env`; the user sets the spend limit on OpenRouter. A local optional cap is added anyway.
- **"AI mandatory"** is interpreted as follows:
  - The product's primary flow (exploration) cannot run without an AI provider.
  - The deterministic task-mode engine remains as the execution and verification layer and for the Phase 1 regression benchmark.
  - Automated tests use a mock provider.

## Appendix A: Evidence Ledger
| Fact established | Source (`path:line` + exact text, or question asked + excerpt returned) | Confirmed by (files / research answer / both) |
|---|---|---|
| A1: each agent run is one isolated context driven by a TaskDefinition | `backend/accesspath/orchestrator.py:65` ("async def run_agent(") and `:90` ("async with manager.isolated_context(allowed, task.allowed_path_prefix) as (context, page, log):") | files |
| A2: agents execute `task.steps` in order through `perform(step)` with retries | `backend/accesspath/agents/base.py:217` ("for index, step in enumerate(task.steps):") and `:232` ("target = await asyncio.wait_for(self.perform(step), ...") | files |
| A3: AgentContext carries an `extra` dict usable for hooks | `backend/accesspath/agents/base.py:85` ("extra: dict[str, Any] = field(default_factory=dict)") | files |
| A4: no LLM by default; providers anthropic/ollama/openai-compatible only | `backend/accesspath/llm/base.py:45` ("if name in {\"\", \"none\"}:") `:47` ("if name == \"anthropic\":") `:51` ("if name in {\"ollama\", \"openai-compatible\"}:") | files |
| A5: existing OpenAI-compatible provider sends no key and reports cost 0 | `backend/accesspath/llm/openai_compat.py:3` ("Intended for free, offline use with locally hosted models. No API key is sent.") and `:41` ("cost_usd=0.0)") | files |
| A6: barrier confirmation rules; otherwise inconclusive | `backend/accesspath/analysis/differential.py:7` ("Confirmation rules (a keyboard failure becomes a confirmed barrier only if ALL hold):"), `:19` ("Otherwise the result is \"inconclusive\""), `:38` ("BARRIER_KINDS = {\"unreachable\", \"trap\", \"no_effect\", \"value_not_set\", \"obstructed\"}") | files |
| A7: agent-visible element descriptor fields (no script content) | `backend/accesspath/models.py:158` ("class ElementDescriptor(BaseModel):") `:159` ("\"\"\"What can be perceived about an element (agent-visible).\"\"\"") | files |
| A8: runs table schema with parent_id and kind | `backend/accesspath/storage.py:15` ("kind TEXT NOT NULL,                -- differential \| retest") `:16` ("parent_id TEXT,") | files |
| A9: existing API routes | `backend/accesspath/api/app.py:225` ("@app.post(\"/api/runs\", status_code=201)") `:293` ("@app.post(\"/api/runs/{run_id}/retest\", status_code=201)") | files |
| A10: bench server serves static scenario files and records submissions per run token | `backend/accesspath/bench/server.py:128` ("Route(\"/sites/{scenario}/{variant}\", page),") `:96` ("return FileResponse(path, media_type=\"text/html\", ...") `:111` ("store.add(run, {...") | files |
| A11: navigation restricted to task path prefix | `backend/accesspath/browser/session.py:168` ("allowed_path_prefix") `:171` ("and not path.startswith(allowed_path_prefix)") | files |
| A12: remediation is rule-based text | `backend/accesspath/analysis/remediation.py:23` ("def remediation_for(kind: str, element: dict[str, Any] \| None, listeners: dict[str, Any] \| None = None) -> str:") | files |
| A13: LLM planner validates against perceivable elements via shared matcher | `backend/accesspath/planner/llm_planner.py:90` ("async def plan_with_llm(provider: LLMProvider, objective: str, perceivable: list[ElementDescriptor])") and `backend/accesspath/targeting.py:16` ("MATCH = 0.6") | files |
| A14: frontend has no graph/visualization dependency | `frontend/package.json:13` ("\"dependencies\": {") `:14` ("\"react\": \"18.3.1\",") `:15` ("\"react-dom\": \"18.3.1\"") | files |
| A15: Phase 1 frozen results: 162 runs, P 100%, R 73.7% overall, 61.5% held-out; 24 inconclusive | `reports/benchmark/phase1/deterministic-frozen.md` ("\| AccessPath (differential) \| 42 \| 0 \| 15 \| 105 \| 100.0% \| 73.7% \|") | files |
| A16: `.env` holds `OPENROUTER_API_KEY` and is gitignored | `grep -o '^[A-Z_]*=' .env` returned "OPENROUTER_API_KEY="; `git check-ignore .env` returned ".env" | files |
| A17: OpenRouter returns JSON and per-call usage cost for cheap models | Probe (synthetic prompt, no project data): deepseek/deepseek-v4.1-flash-1017 "json_ok=True in=56 out=30 cost=1.4308e-05"; qwen/qwen4-35b-a3b "cost=5.61e-05"; openai/gpt-6-luna "cost=6.53e-05"; anthropic/claude-haiku-5.5 "cost=7.39e-05" | probe |
| A18: evaluator already has CDP listeners and axe | `backend/accesspath/evaluator/instrument.py:62` ("async def listeners(self, fp: str, ancestors: int = 4)") `:105` ("async def run_axe(self)") | files |
| A19: Phase 1 evaluator wrongly treats `<a>` without href as tabbable | `reports/benchmark/phase1/deterministic-frozen.md` ("`ctrl-link-no-href-newsletter` / broken: verdicts {'inconclusive': 3}. ... evaluator reports the target IS tabbable") | files |
| A20: harness entry point for extension | `backend/accesspath/bench/harness.py` (`async def run_benchmark(*, repeat: int = 3, split: str = "all", ...`) | files |

## Appendix B: External Research Sources
- [Groundhog: An Automated Accessibility Crawler for Mobile Apps (ASE 2022)](https://seal.ics.uci.edu/publications/2022_ASE_Groundhog.pdf): differential with/without assistive service on Android; closest prior art.
- [Crawljax / state-flow graph (Mesbah et al.)](https://people.ece.ubc.ca/amesbah/resources/papers/tweb-final.pdf): crawl model for dynamic UIs; basis of the graph design.
- [AXNav (Apple research)](https://pr-mlr-shield-prod.apple.com/research/axnav): LLM planner + evaluation agent on iOS.
- [AccessGuru (arXiv 2507.19549)](https://arxiv.org/html/2507.19549v1): LLM detection and correction of HTML accessibility violations.
- [TaskAudit (arXiv 2510.12972)](https://arxiv.org/html/2510.12972v1): multi-agent functional accessibility testing on mobile.

## Context Handoff (for downstream skills)
- **Repos read from files**: `GenHacks` @ `d3e1fa3`
- **Closest analogues**: `backend/accesspath/orchestrator.py` (run_differential), `backend/accesspath/planner/llm_planner.py` (validated AI steps), `backend/accesspath/analysis/retest.py` (compare)
- **Domain invariants**: barrier requires standard completion + deterministic corroboration ✅; keyboard actions only via the policy gateway ✅; no completion condition → unverified ✅
- **Adjacent-area decisions**: Phase 1 task-mode benchmark kept (in scope as a regression check); screen-reader mode deferred
- **Open architectural decisions deferred**: generic slider transform feasibility

---
*Generated by Claude Code on 2026-12-05. Research sources: GenHacks files read at d3e1fa3; repository-intelligence server unreachable (HTTP 500); web search for prior art.*
