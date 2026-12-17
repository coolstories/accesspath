# AccessPath: Implementation Plan
> Status: approved (non-interactive run — see Assumptions & Checkpoint Decisions)

> Grounding: this is a greenfield build. The working directory held only `build.txt`, so there is no
> existing code to research; the repository-intelligence server failed to connect (HTTP 500) and was not
> needed. Grounding comes from the requirements file and from environment probes recorded in Appendix A.

## 1. Work item summary

Build AccessPath (spec: `build.txt`), an open-source developer tool that runs the same semantic task in two
isolated browser sessions — a standard agent (mouse + keyboard) and a keyboard-only agent whose constraint is
enforced mechanically at the executor — then compares the traces to decide whether a keyboard user can
actually complete the task. Deliverables: engine, differential analysis, verifier, 30+ scenario local
benchmark with broken/repaired variants, axe-core baseline and evaluation harness, FastAPI + SSE backend,
React/TS UI, tests, and documentation (README, ARCHITECTURE, BENCHMARK, RESULTS, LIMITATIONS,
DEVELOPMENT_LOG, AI_USAGE).

## 2. Context summary (ceremony: Large)

| Item | Finding |
|---|---|
| Repos affected | One new repo at `GenHacks/` (A1). No existing code (A1). |
| Closest existing analogue | None in this workspace (A1). External analogues: axe-core (rule scanner, per page state), Playwright (automation), WAI-ARIA APG keyboard patterns (expected widget behaviour). |
| Toolchain | Python 3.11 via uv (A2), Node 22 / npm 10 (A2), Playwright 1.58.0 whose Chromium revision 1208 is already cached (A3), Ollama present locally with llama2 models (A4). |
| Browser facts the design depends on | Tab past the last element lands on `BODY`, the next Tab wraps (A5). A native `input[type=date]` holds focus across 3 Tab presses (segments) (A6). Native `<select>` changes value via typeahead but not ArrowUp on macOS headless (A7). |
| Adjacent areas | None (greenfield). |
| Ceremony | Large: new multi-component system, 8 separated components (`build.txt:124-133`), frontend + backend + benchmark. |

### Domain constraints & invariants
- ✅ Keyboard agent may only use Tab, Shift+Tab, Enter, Space, Escape, arrows, and typing into focused elements; no mouse, JS activation, programmatic focus, DOM edits, `locator.fill/click`, direct API calls (`build.txt:54-64`).
- ✅ Policy must be enforced at the executor, not via a prompt (`build.txt:135`).
- ✅ Success must be verified independently, never by an agent's claim (`build.txt:155-165`).
- ✅ Ground-truth labels never reach agents; dev and held-out cases separated (`build.txt:259-263`).
- ✅ Only measured numbers are reported (`build.txt:296`).
- ⚠️ "Confirmed barrier" requires supporting evidence plus bounded recovery (`build.txt:79`); the evidence rules below are our own definition.

## 3. Approaches considered

| # | Approach | Trade-off | Decision |
|---|---|---|---|
| A | **Semantic step plan + modality-specific deterministic executors.** Tasks are a list of semantic steps (fill / select / choose / check / set_date / set_range / activate) targeted by visible label text. Each agent realises each step with its own modality; a shared target matcher keeps them comparable. LLM is optional and only produces the step plan. | Generic across sites without scenario-specific code; reproducible; LLM failure cannot fake a result. Ceiling: tasks need explicit steps (or an LLM/parser to produce them); widgets outside the supported step kinds are unsupported. | **Chosen.** |
| B | LLM-in-the-loop agent choosing each action from observations. | Most flexible, but non-reproducible, needs a paid model to demo, and a model failure is indistinguishable from a barrier. Violates "runs without a paid API". | Rejected for phase 1; the provider interface leaves room for it. |
| C | Record the standard agent's actions and replay them with keyboard equivalents. | Simple, but compares action sequences, not milestones (`build.txt:184` forbids assuming identical sequences); mouse coordinates have no keyboard equivalent. | Rejected. |
| D | Static analysis only (tabbable inventory + listener inspection). | Cheap, but it is exactly a scanner; cannot show task completion. | Used as evaluator-side evidence inside A, not as the detector. |

Extension approach: not applicable (no existing flow to extend; A1).

## 4. Target architecture

```
           TaskDefinition (no ground truth)
                     |
        +------------+-------------+
        |                          |
 StandardAgent               KeyboardAgent          <- task planner output (steps)
   | observe() via Observer (read-only, fixed JS)   <- agent-visible observations
   | act(Action) via ActionGateway
   v                          v
 ActionExecutor[StandardPolicy]  ActionExecutor[KeyboardOnlyPolicy]   <- policy enforced here
   |                          |
 BrowserContext A          BrowserContext B   (isolated, network guard: allowlisted origins only)
        \                       /
     Evaluator instrumentation (evaluator-only: axe-core, CDP listener inspection,
     tabbable inventory, DOM evidence) -- never handed to agents
        \                       /
        OutcomeVerifier (benchmark server state / text / URL assertions)
                     |
          DifferentialAnalyzer -> Findings (+ rule-based remediation, optional AI text)
                     |
       SQLite + artifact store -> FastAPI (REST + SSE) -> React UI / CLI harness
```

Benchmark sites are served by a separate local server (own port) holding per-run submission state that only
the verifier may read; agent browsers are blocked from the state endpoint.

## 5. Workstreams

### WS1 Engine (`backend/accesspath/browser/`, `agents/`)
- Pydantic action schema (`PressKey`, `TypeText`, `MouseClick`, `MouseDrag`, `Wait`); `ActionExecutor` is the only holder of the Playwright page for input; policy validates every action and logs denials.
- `Observer`: fixed read-only JS snippets (focused element descriptor, visible text, candidates, dialogs, page signature), screenshots.
- Agents: target matching (shared scoring), Tab sweeps forward/backward with cycle + stuck detection (tolerating multi-segment inputs, A6), activation with effect detection, APG-style composite-widget strategies, overlay/interruption handling with a shared vocabulary, bounded retries, timeouts, cancellation, loop detection.
### WS2 Verification & analysis (`verify/`, `evaluator/`, `analysis/`)
- Verifier: server-state, text, URL assertions; no conditions => `unverified`.
- Evaluator: axe-core per state (standard session), CDP `DOMDebugger.getEventListeners`, tabbable inventory.
- Differential analyzer: milestone comparison, first divergence, findings with severity/confidence/evidence/WCAG (only SC we can justify: 2.1.1, 2.1.2, 2.4.3, 2.4.7, 4.1.2), rule-based remediation.
### WS3 Benchmark (`benchmark/`)
- 30 scenarios (5 per category), broken + repaired variants, YAML task files, separate ground-truth file, shared widget CSS/JS, synthetic data. Dev set fixed before held-out authoring.
### WS4 Harness (`bench/harness.py`, CLI)
- Repeats, AccessPath vs axe-core (strict element-mapped and lenient page-level mappings), JSON/CSV/Markdown.
### WS5 API + storage (`api/`, `storage.py`, `events.py`)
- REST + SSE, background runs, cancellation, retest, artifacts with path-traversal protection, URL allowlist.
### WS6 Frontend (`frontend/`)
- Configure, Live execution (two panels, recorded frames labelled as such), Findings, Retest, Benchmark. Keyboard operable; axe-checked in e2e.
### WS7 LLM planner (`llm/`, `planner/`)
- Provider protocol; mock, OpenAI-compatible (Ollama), Anthropic (not called without approval). Planner output validated against the step schema; page text wrapped as untrusted data.

## 6. Task breakdown, estimates, sequencing

| # | Task | Acceptance criteria | Trad. | Agentic |
|---|---|---|---|---|
| T1 | Scaffold, deps, lockfiles | `uv sync`, `npm ci` succeed from lockfiles | 0.5d | 0.2h |
| T2 | Executor + policies + observer | Adversarial tests: every forbidden action rejected, DOM unchanged | 2d | 1h |
| T3 | 3 dev scenarios + bench server | Pages load, submissions stored per run token | 1d | 0.5h |
| T4 | Agents + verifier | Accessible scenario completes in both modes; broken date picker fails keyboard only | 4d | 2h |
| T5 | Differential analysis + evidence | Findings with evidence/WCAG; trap and unreachable detection tests | 3d | 1.5h |
| T6 | API + SSE + storage | API tests green | 2d | 1h |
| T7 | Frontend | Vitest render + keyboard tests green; manual run works | 3d | 1.5h |
| T8 | Broken -> repaired retest | Retest shows barrier resolved, no regression | 1d | 0.5h |
| T9 | Expand to 30 scenarios (held-out after code freeze) | 30 scenarios, ground truth file | 3d | 2h |
| T10 | axe baseline + harness + reports | JSON/CSV/MD produced from real runs | 2d | 1h |
| T11 | LLM planner | Mock-provider tests incl. prompt injection | 1d | 0.5h |
| T12 | Full tests, benchmark, docs, final report | All docs present, numbers from real runs | 2d | 1h |

Critical path: T2 -> T4 -> T5 -> T9 -> T10 -> T12. T6/T7 run after T5; T11 is independent.

## 7. Cross-cutting concerns
- Security: origin allowlist for agent browsers (route interception), URL validation for user input (scheme, host allowlist), no model-generated code execution, keys only from env and never logged, artifact path traversal checks, website text treated as data.
- Testing: real Chromium in tests; LLM mocked; benchmark results never mocked.
- Observability: structured trace per run (timestamped actions, focus states, denials, errors) stored as JSON.
- Performance: headless Chromium, both agents concurrently in separate contexts of one browser.
- Data migration / backward compat / rollback / feature flags: not affected (greenfield, local tool).
- Docs: required files from `build.txt:427-448`.

## 8. Risks & mitigations
| Risk | Mitigation |
|---|---|
| Agent overfits to benchmark pages | Agents only consume step kinds + visible labels; held-out scenarios authored after a recorded freeze; changes after freeze logged. |
| Keyboard agent's own weakness reported as a barrier | Barrier requires evaluator evidence (element visible but not tabbable, trap cycle, no effect from Enter/Space while mouse click worked); otherwise `inconclusive`. |
| axe injection perturbs pages | axe only runs in the standard session after each step; documented. |
| Benchmark is self-authored | Stated plainly in LIMITATIONS and RESULTS; no claim of generality beyond it. |

## 9. Scope boundary
MVP: everything in §5. Follow-on: screen-reader modality, switch/voice modalities, LLM per-action agent, multi-page crawling, CI integration, Firefox/WebKit.

## 10. Open questions
- Whether an LLM planner should be demoed with a paid model (needs approval; not done).
- ❓ Focus-visibility (2.4.7) detection needs style diffs that require focusing/blurring; only computed-style heuristics are attempted.

## Assumptions & Checkpoint Decisions
- Checkpoints 1–3 not held: the user asked for the plan and then the full build in one go ("create a build plan. Then build it"). Approach A chosen as the simplest that meets the spec.
- Repo root is `GenHacks/`; git initialised locally, nothing pushed.

## Context Handoff (for downstream skills)
| Item | Value |
|---|---|
| Repos | `GenHacks/` (new, local) |
| Closest analogue | none (greenfield) |
| Invariants | §2 constraints |
| Deferred decisions | paid-model demo; extra modalities |

## Appendix A: Evidence Ledger
| Fact established | Source (`path:line` + exact text, or question asked + excerpt returned) | Confirmed by (files / research answer / both) |
|---|---|---|
| A1 Workspace contains only the spec | `ls -la GenHacks` -> only `build.txt` (16620 bytes) | files |
| A2 Toolchain | `python3 --version` -> `Python 3.11.11`; `uv 0.11.19`; `node v22.22.1`; `npm 10.9.4` | files (commands) |
| A3 Playwright browser match | playwright 1.58.0 `browsers.json`: `"name": "chromium", "revision": "1208"`; cache has `chromium-1208` | files |
| A4 Local LLM runtime | `ollama list` -> `llama2:latest 3.8 GB` | files (command) |
| A5 Tab wrap | probe: forward Tab sequence `['A','t','s','d','d','d','d','b','BODY']` | probe |
| A6 Date input segments | same probe: `'d'` repeated across consecutive Tab presses | probe |
| A7 Native select keyboard | probe: `select after type: Grade 3`; `ArrowUp` left value unchanged | probe |
| A8 Spec requirements | `build.txt:54-64` keyboard rules; `:124-133` components; `:155-165` verification; `:259-263` ground truth | files |
