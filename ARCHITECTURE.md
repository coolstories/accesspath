# Architecture

AccessPath has two layers:

1. A **differential engine** (Phase 1). It takes one task, a list of semantic steps, and runs it
   with a standard agent and a keyboard-only agent in isolated browser contexts. It verifies the
   outcome independently and decides deterministically whether a keyboard barrier exists.
2. An **AI-first exploration pipeline** (Phase 2, extended in Phase 3). Starting from a URL, it maps the site, uses a
   model to find workflows, and feeds each one to the differential engine. For every confirmed
   barrier it then investigates, finds alternatives, quantifies impact, repairs and generates tests.

The key design rule: **the model proposes, the deterministic engine disposes.** Model output is
always validated data (workflow plans, a diagnosis, a match, a transform choice). It never reaches
the browser as code, and it never decides a verdict.

```
start URL ──► Crawler (read-only contexts) ──► AccessibilityGraph
                 │  pointer probe + keyboard probe per control,          states, edges (pointer_ok,
                 │  Tab sweep per state                                   keyboard_reachable, keyboard_ok)
                 ▼
            snapshots ──► compact observation (≤2.5k chars) ──► [AI] discover workflows
                                                                       │ validate: targets exist, actions fit
                                                                       ▼ the control, last step activates,
                                                                 TaskDefinition × N   synthetic values
                                                                       │
          ┌────────────────────────────────────────────────────────────┘
          ▼
   run_differential(task)  ── StandardAgent ─┐                     ┌─ KeyboardAgent
                                             ▼                     ▼
                          ActionExecutor[standard]     ActionExecutor[keyboard-only]   ◄── policy enforced here
                                             │                     │
                               isolated BrowserContext A   isolated BrowserContext B   (origin allowlist,
                                             └──────────┬──────────┘                    state endpoint blocked)
                                                        ▼
                          OutcomeVerifier (server state / text / URL / submission)  +  evaluator evidence
                                                        ▼                                (axe, listeners, tabbable
                                            DifferentialAnalyzer ──► verdict + findings   inventory: evaluator-only)
                                                        │
        inconclusive ──► [AI] investigate ──► corrected plan ──► re-run BOTH agents
        barrier_confirmed ──► repeat run (must reproduce)
                                                        ▼
              [AI] alternative match ──► run it ──► deterministic outcome comparison
              impact (deterministic)  ──► lost / degraded / unavailable choices / cost / effort
              [AI] repair spec ──► vetted overlay transform in isolated contexts ──► re-run + compare
                                   + regression sweep over other passing workflows ──► verified?
              regression test generator (template) ──► pytest + Playwright file
                                                        ▼
                         SQLite (runs, explorations) ──► FastAPI REST + SSE ──► React UI / CLI
```

## Phase 1: the differential engine (`backend/accesspath/`)

| Module | Responsibility |
|---|---|
| `browser/executor.py` | `ActionExecutor`: the only object that holds a Playwright page for input. Actions are a typed schema (`PressKey`, `TypeText`, `MouseClick`, `MouseMove`, `MouseDrag`, `Scroll`, `Wait`); the keyboard policy rejects every pointer action. Each action is checked against the policy before it runs; denials are logged in the trace. Agents receive an `ActionGateway`, not the page. |
| `browser/policy.py` | `STANDARD_POLICY` (mouse and keyboard; browser chords blocked) and `KEYBOARD_ONLY_POLICY` (Tab/Shift+Tab, Enter, Space, Escape, arrows, Home/End, PageUp/PageDown, editing keys, printable typing; no mouse, wheel, script, programmatic focus or DOM access). |
| `browser/observer.py`, `browser/scripts.py` | Fixed, read-only JavaScript that describes what an agent may perceive: the focused element, visible candidates (role, accessible name, value, state), dialogs, a page signature. `isTabbable()` follows HTML focusability rules (`<a>` without `href` is not tabbable). |
| `browser/session.py` | Browser manager and isolated contexts. A route guard allows only authorized origins, blocks the evaluator-only state endpoint, and records same-origin successful writes as `submissions`. Read-only mode aborts every write. URL validation lives here. |
| `agents/standard.py`, `agents/keyboard.py` | Realize each semantic step (`fill`, `select`, `choose`, `check`, `set_date`, `set_range`, `activate`, `drag`) in their modality. The keyboard agent uses forward/backward Tab sweeps with cycle and trap detection, activation with effect detection, APG-style composite-widget strategies (arrow keys in radio groups, listboxes, comboboxes, grids) and dialog/overlay handling. |
| `verify/verifier.py` | Independent outcome check: benchmark server state for the run token, required text, URL pattern, or an observed submission. No conditions means `unverified`, never `completed`. |
| `evaluator/instrument.py` | Evaluator-only evidence: axe-core per state (standard session), CDP event-listener inspection, tabbable inventory, element evidence. Never given to agents. |
| `analysis/differential.py` | Milestone comparison and first divergence. A barrier is **confirmed only if** the standard agent completed the step and verified the outcome, the keyboard agent failed there, **and** evaluator evidence corroborates the failure (not tabbable, a consistent trap, no effect from Enter/Space where a click worked, etc.). Otherwise the verdict is `inconclusive`. Findings carry severity, confidence, evidence, WCAG SC (2.1.1, 2.1.2, 2.4.3, 2.4.7, 4.1.2) and rule-based remediation. |
| `analysis/retest.py` | Compares before/repro/after reports: barrier resolved, regressions, new barriers, `verified_fix`. |
| `planner/` | Deterministic step parser; optional LLM planner for custom tasks (validated against the step schema). |
| `orchestrator.py` | `run_differential(task, …, init_scripts=None)`: runs both agents concurrently, verifies, analyzes, stores the trace and evidence. |

## Phase 2: AI-first exploration (`backend/accesspath/explore/`, `repair/`, `llm/`)

| Module | Responsibility |
|---|---|
| `llm/client.py`, `llm/openrouter.py` | `LLMClient.ask_json(purpose, …)`: JSON mode, temperature 0, one corrective retry, SQLite response cache keyed on (model, prompt), `CostLedger` with provider-reported cost (`usage.cost`), tokens and latency per call, per-purpose breakdown, and an optional USD cap (`BudgetExceeded`). OpenRouter's hidden reasoning is disabled by default (it cost about 4× and truncated JSON in a probe). The key is read at call time and never stored or printed. |
| `explore/crawler.py` | BFS from the start URL within the same origin and path prefix (bounded by states, depth, actions per state and a time budget). Each state gets a read-only snapshot and a keyboard Tab sweep. Each candidate control is probed twice: by pointer (did it navigate or reveal a new state?) and by keyboard (can Tab reach it, and does Enter/Space do the same thing?). Editable comboboxes are opened once to record their real suggestions. |
| `explore/graph.py` | `AccessibilityGraph`: states, edges (`pointer_ok`, `keyboard_reachable`, `keyboard_ok`), keyboard/pointer reachability by BFS, stats. |
| `explore/snapshot.py` | Read-only snapshot, compacted into a numbered list of controls (role, label, options, state) plus headings and 700 characters of text, at most 2,500 characters. Scripts and attributes are never included. |
| `explore/discover.py` | One model call per state that has form fields (concurrency 4, cached). Proposals are validated: every target must match a perceivable control, the action is normalized to the control kind (native select → `select`, radio → `choose`, checkbox → `check`), the last step must activate something, and values are made synthetic. Invalid workflows are rejected and listed, never repaired by guessing. |
| `explore/pipeline.py` | Orchestrates: crawl → discover → test (initial run; inconclusive → investigate and re-run both agents; confirmed → repeat run) → alternatives → impact → repair → regression tests. Emits SSE events and stores every differential run as a `workflow` run linked to the exploration. |
| `explore/investigate.py` | For inconclusive runs, the model sees the plan, the failed step, the controls the agent could perceive at the failure point and the observation. It returns `plan_error` / `agent_or_page_limitation` / `unclear` and optionally a corrected plan, which must validate and differ from the original. |
| `explore/alternatives.py` | The model picks another discovered workflow with the same goal, or none. AccessPath then runs it with the keyboard agent and compares the submitted values deterministically: preserved, lost, added. It also finds the keyboard route to the alternative in the graph and computes the effort ratio (keyboard actions ÷ pointer actions) and the extra cost (dollar amounts shown only on the alternative; a heuristic). |
| `explore/impact.py` | Lost workflows, degraded workflows, workflows available via an alternative, unavailable choices (options of the blocking control), additional cost, keyboard-unreachable states, mean effort ratio. |
| `repair/transforms.py` | A catalog of reviewed JavaScript transforms (Phase 2: `make_button`, `make_checkbox`, `make_link`, `roving_group`, `reveal_hidden_input`, `release_focus_trap`, `escape_closes`, `listbox_keys`, `editable_date`, `keep_open_on_focus`; Phase 3 adds `open_on_focus`, `keyboard_drag`). The model chooses a transform, a CSS selector and labels. Selectors are validated (no braces, angle brackets, backticks, backslashes, `javascript:`, `url(`, max 200 chars), and parameters are whitelisted per transform and embedded with `json.dumps` as a constant. No model text is ever evaluated. |
| `repair/sandbox.py` | Up to 3 attempts per confirmed barrier, at most 2 transforms per attempt; exact repeats are rejected. The selector must match the culprit or a related element. The overlay is injected with `add_init_script` into fresh isolated contexts only. **Verified** = the repaired differential run is `no_barrier`, `compare()` reports `verified_fix` (barrier gone, pointer path not regressed), and every other workflow that passed before still passes with the overlay (regression sweep). |
| `analysis/regression.py` | Template-generated pytest + Playwright test per confirmed barrier (unreachable, trap, operable, obstructed). It is syntax-checked with `compile()`, never executed by AccessPath. It was tested to fail on broken pages and pass on fixed ones. |

## Phase 3: discovery, generalization, reliability

Phase 3 extends the same pipeline. It adds no new decision-maker: verdicts still come only from the differential
analyzer.

| Area | What changed |
|---|---|
| Perception (`browser/scripts.py`) | **Candidates beyond semantics**, from listener types recorded by an init script (types only, never handler code), cursor, SVG shapes, delegation (a handler on a container makes its leaf items candidates, not the container), hover handlers and drag affordance (`draggable`, `dragstart`, a grab cursor with a press handler). A cursor or a listener alone never makes a control; the crawler verifies each candidate by its effect. Also: names a sighted user would use (`visualLabel`), set captions (`groupContext`), **open shadow roots and same-origin iframes** (deep traversal, `host >>> inner` fingerprints, frame offsets, deep hit testing and focus), and a page signature that includes shadow text and a look hash (classes and inline styles). |
| Vision (`explore/vision.py`) | Only for verified controls that have no derivable name: one set-of-marks screenshot per state goes to a vision-capable model, which returns short labels. The labels are used only as `visual_label`, never as accessible names in findings. |
| Crawl (`explore/crawler.py`) | Effect probes (click, hover, in-form reveal with a guard on commit words), nested reveals (depth 2), fingerprint dedup, per-state action budget, an unexplored-branch log with reasons, and REVEALED controls merged into the parent state's observation. A crawl deny list blocks destructive-looking GET URLs. |
| Planning (`explore/discover.py`) | Prompt v2. A targeted second pass runs only when every proposal named a missing control. Validation is action-aware: when several controls share a name, the one that can take the step's action is chosen. Actions are normalized (radio → `choose`; an option/tab/menu item that names itself → `activate`). The workflow budget (12) is allocated round-robin. New step kind: `drag`. |
| Option coverage (`explore/pipeline.py`) | A passing workflow that picks one member of a choice set is re-run with another member, at most 4 per exploration. This is deterministic, with no AI. It catches widgets where only the first or default option is keyboard-operable. |
| Agents | Keyboard: composite widgets (Tab in, then arrow keys), automatic activation (tabs), Space only on native checkable inputs (Enter submits the form), focus-moving listboxes, drag (grab, move focus, drop with Space/Enter), reaching a text target through the button or link that contains it, action-aware target preference. Standard: dates, `MouseMove` hover, drag, closing a covering popup (Escape, then a click on neutral text). Both: native date/time inputs; free-text dates typed in the browser locale's short format when the page gives no hint. |
| Coverage (`explore/coverage.py`) | Per-workflow status (`confirmed_inaccessible`, `barrier_not_reproduced`, `barrier_single_run`, `accessible`, `untested`) with confidence; keyboard-unreachable states with the evidence edge; untested task states; untested pointer-only controls; unexplored branches by reason. "Not discovered" and "untested" are kept apart from "accessible". Shown in the UI's Coverage tab. |
| Overlay repair (`repair/transforms.py`, `sandbox.py`) | 12 transforms (added `open_on_focus` and `keyboard_drag`). Activation dispatches the full pointer sequence. Queries, containment and focus cross shadow hosts. A transform whose items are not rendered yet is retried, and late items are refreshed. Selector parameters are counted at page load; one that matches nothing is fed back to the model with nearby markup. The regression sweep runs **with** the overlay (Phase 2 ran it without: a bug). |
| Source repair (`repair/source.py`) | Only for apps whose HTML source is local (benchmark sites, `ACCESSPATH_SOURCE_ROOTS`). The edit operations form a closed set: set or remove an allow-listed attribute, retag to `button`/`a`, add key activation, open on focus. The last two come from reviewed templates with JSON-embedded configuration. Edits are applied with a JavaScript-disabled parse to a temporary copy, which is served on a free local port; the workflow and a regression sweep are re-run there and a unified diff is reported. Results are reported separately from overlay repairs. |
| Safety (`api/app.py`, `config.py`) | API token (a file in the data dir, mode 0600; accepted as a header, Bearer token, or an HttpOnly SameSite=Strict cookie set when the UI page is served), Host allow-list (421), a default spending limit of $0.25 per exploration, and the crawl deny list. |
| Evaluation (`bench/explore_harness.py`, `bench/axe_portals.py`) | `explore-bench --ablation semantic\|events\|dynamic\|multimodal\|full --split a,b --truth file`, per-split metrics, and an axe-core baseline on the same pages. |

## Phase 4: task understanding (closed-loop operator rehearsal)

Phase 3 could find controls, but its plans came from one static look at each page, so the AI did not really know how a
person would get the task done. In Phase 4 the AI **does the task once, live**, before anything is tested. The plan for
the differential run comes from what actually worked. The decision-maker is unchanged: verdicts still come only from
the deterministic analyzer, followed by a repeat run. Plan: `accesspath-phase4-plan.md`.

| Area | What changed |
|---|---|
| Operator (`explore/operator.py`) | For each discovered task, an AI operator works in an isolated **standard-mode** context with its own verifier token (`{run_id}-rehearsal`). Each turn it sees numbered controls with their state, the page text, what the last action changed (R7: values, controls that appeared or disappeared, new text, URL, submission), and the failure kind of a failed action (R8). A screenshot is attached when there are unnamed controls, after a failure, or when the operator calls `look` (R3). Tools: `click`, `click_point` (R1), `hover` (R4), `fill`, `select`, `check`, `set_slider` and `drag` (R2), `press` (R5), `scroll`, `look`, `done`, `give_up`. Nothing tells it which tools a site needs. Every action is compiled into a validated `TaskStep` and executed by the standard agent through `InteractionPolicy` and the executor, so the Phase 1–3 restrictions apply unchanged. A rehearsal is **complete only when the verifier saw a submission**; the model's `done` is never enough. `look {"id": n}` returns a close-up of one control with a labelled 0.1 grid (for `click_point`); a failed `click_point` attaches one automatically. **Route integrity:** once data has been entered on the page, a link to another path is refused (it is another route, tested separately), and a task finished on another path after starting here is recorded as `rerouted` and not used as this page's plan. Budgets: 24 actions, 30 calls, 150 s. |
| Plan compilation | Successful actions become `TaskStep`s. Each records its `context` (which tile or section, R6) when the name alone is ambiguous, and its `effect` (which value it set). `minimise` drops hovers whose revealed content was never used, clicks that changed nothing, and an early submit that only produced an error. If anything was dropped, the minimised plan is re-checked with a standard-only run, and the full trace is used instead if that check fails. |
| Targeting (`targeting.py`) | Symbol-only labels are compared as words ("+" → plus, "▲" → up). `rank` takes a context: among same-named matches, the one whose group caption, visual label or surrounding text matches the context wins. When context cannot tell two controls apart, the operator is refused rather than guessing. |
| Step kinds (`models.py`, agents) | `hover` (move the pointer; the keyboard agent must reveal the same content by focus or Enter/Space), `point` (a fractional position inside a control; the keyboard agent reaches the control and tries activation and arrow keys), `press` (a key on a control). Both agents implement all three. |
| Keyboard alternatives (R5, `agents/keyboard.py`) | Besides Enter/Space, the keyboard agent tries single-key `aria-keyshortcuts` and value keys (arrows, Home/End) on spinbutton, slider and scrollbar. When a mouse-only shortcut ("Later hour", tabindex −1) cannot be reached and its step recorded an effect, it takes the **equivalent route**: it reaches the control that holds the value and sets it with keys or typing. A barrier is reported only if no route exists. |
| Pointer realism | The standard agent and the crawler move the pointer onto a target, then click where the target is *now*. Moving can collapse a hover-revealed panel. `hitTest` tries each line box of an element that wraps across lines (the middle of a wrapped inline link can fall between its lines). `CENTER_JS` scrolls only when an element is out of view, because scrolling under a resting pointer ends the hover. |
| Crawl (`explore/crawler.py`, `browser/scripts.py`) | Links inside hover-revealed content are followed. CSS-only hover menus (a same-origin `A:hover B {visibility/display/opacity…}` rule) count as hover evidence, so the crawler probes them. |
| Pipeline (`explore/pipeline.py`) | A new phase, `rehearse`, runs between discovery and testing (3 in parallel). A completed rehearsal replaces the discovery plan. An incomplete one keeps the discovery plan, or marks the task untested if there is none. Discovery may now return *intents* (name and goal without validated steps) that only the operator can turn into plans. Investigation receives the rehearsal trace. |
| Navigation tasks (`explore/journey.py`) | A page the crawl reached with the pointer but not the keyboard is a *candidate*, not a finding. Each frontier page (the last hop of its route starts on a keyboard-reachable page) becomes a task built from the crawl route: hover or open the trigger, then activate the link. Completion is `url_pattern` for that page. It goes through the normal loop (differential, repeat, investigation, overlay and source repair), so a confirmed unreachable page comes with a verified fix. At most 6 per exploration. They are not used as alternatives and not counted as lost workflows |
| Journey map (`explore/journey.py`) | Deterministic, no AI. Nodes: page-level states plus tested tasks, each task under its page; edges: the route tree, plus other navigation links. Status comes from evidence only. `works`: the keyboard reached the page, or the task passed for both agents. `blocked`: a confirmed barrier. `blocked_upstream`: only reachable through a blocked page. `broken`: the deterministic standard agent and the AI rehearsal both failed with the mouse, so it is not an accessibility finding. `unknown`: anything else. A crawl observation alone is never `blocked`. Each node carries its reason, run ids and verified fix |
| Hover repairs | `open_on_focus` picks the trigger the user sees: the container itself when it shows its own text, as with an "i" tip whose popup is its child. It mirrors same-origin `X:hover …` rules as `html[data-ap-keyboard] X:focus-within …`, because CSS-only menus cannot be opened by dispatched mouse events. The attribute is set by a key press and cleared by a pointer press, so mouse users see the original page. A version without it failed verification on a fixture: a clicked trigger kept its panel open, and the page shifted under the pointer. JS hover events are dispatched only for keyboard focus too |
| Repair verification (Phase 4) | A repair is verified only if, on the repaired page, the keyboard user submits the same result as the mouse user (`retest.outcome_preserved`, per-session tokens ignored). Completing the task with a different choice removes the user's choice. A fix verified for one task on a page is re-tested for each other task there in its own sandbox run, and counts only if that run verifies (`reused_from`). The repair model is told the pointer evidence (hover on the element or an ancestor) and the mouse user's steps in order |
| Journey routes (Phase 4) | Each page lists every known route in, and whether the keyboard can follow it. "Blocked upstream" means every known route passes through a confirmed-blocked page: the blocked pages are removed and the start is searched again, which is cycle-safe. A page that works but has a mouse-only route says so, and that edge is drawn as "route needs a mouse" |
| Crawl (Phase 4) | Depth limit 5 (state cap 18 unchanged). A links-only site-wide menu already explored on another page is recorded but not explored again. A page with no focusable element is `tab_outcome = "none"` |
| Model calls | Transient failures (connection, 429, 5xx) back off exponentially for about a minute before an exploration step is given up |
| More repairs (Phase 4) | `slider_keys`: a slider set only by pressing on its track gets Arrow keys, Page Up/Down, Home and End, which replay a press at the matching point of the track. Selectors may cross into same-origin iframes with `>>>`, as they already did into shadow roots. Focus tracking and trap release work inside the frame's own window. The keyboard agent counts a CSS `:hover` ancestor as a hover trigger, so focus revealing it counts as the effect. It reaches combobox options with ArrowDown (`aria-activedescendant`) and Enter |
| Pointer path | The move onto a target before a click is one step (no intermediate events), the way a person moves from a trigger into the menu it opened. Interpolated moves (4 steps) remain the default for hovers |
| UI | **Journey map** is the first and default tab of an exploration: a top-down layered map with a text status on every node, keyboard navigation (roving tabindex), a details panel with the verified fix, and a text list. Each workflow card has a "How the AI did the task" panel: every turn, its result, and the statement that a rehearsal is not evidence of a barrier. |
| Evaluation | `explore-bench --ablation full-no-operator` is the Phase 3 pipeline; `full` adds the operator. `full-phase4` is Phase 4's configuration (fixed ceilings 18 states / 12 workflows / 180 s, no equivalence search, no outcome variants) on today's engine. |
| Semantic owner (Phase 5) | Every perceived element carries its semantic owner (`owner_fp`, `owner_role`, `radio_group`): the form control a caption, card, svg label or the text inside an ARIA radio stands for (a `<label>`'s control, else the nearest ancestor that is a native control or has a widget role). The keyboard agent operates that control the way it is operated (Tab into the radio group and arrow to it, or Tab to the checkbox and press Space). A heading or `tabindex=-1` caption the page moved focus to is never accepted as the control a step names (`caption_only`) |
| Functional equivalence (Phase 5) | The standard agent records what each step changed (`form_delta`: field, radio, check and range holders with their values). When the analysis confirms a barrier, the orchestrator re-runs the keyboard agent once with those deltas (`effect_set`). The agent may reach the same values through any keyboard-operable control on the page (the holders themselves, a select or datalist offering the target, a radio or checkbox caption). The barrier clears only if the re-run completes AND its submission equals the mouse user's (normalised like `outcome_preserved`); the report keeps the original failure (`equivalent`). No model takes part. The pipeline repeats a clear like a barrier |
| Grounded anchors (Phase 5) | `TaskStep.anchor` / `value_anchor`: the element the operator acted on. Text and context stay primary; the anchor only breaks ties among equally good matches. The keyboard agent then refuses the other same-text elements, so an accessible twin never stands in for the control the mouse user used. The operator no longer refuses same-text targets |
| Recovery (Phase 5) | Mouse agent: a target under a sticky or fixed bar is scrolled to mid-viewport; a target in a collapsed section is revealed through its revealer (closed `<details>` summary, `aria-controls`, `aria-expanded=false` header), else a bounded search of 4 collapsed disclosures (each closed again if it did not help); a drag brings both ends into view and is retried slowly (press, hold 350 ms, 30 moves). Keyboard agent: the same revealer is reached by Tab and opened with Enter/Space, and a failure there is reported on that control; a slider-role drag source is moved with arrow keys toward the visible destination |
| Budgets and coverage (Phase 5) | Ceilings, not targets: 40 states, 300 s crawl, 20 workflows, $0.045 AI cost per exploration (checked before every rehearsal and investigation). Form pages are probed first at each depth. Everything a ceiling leaves out is an `unexplored` record with its reason; the coverage block reports pages, tasks, variants and the budget used against each ceiling (`ceilings_hit`) |
| Outcomes (Phase 5) | Option variants cover every choice set in a plan. Operator outcome variants: a passing task whose submission holds a value the plan never chose (a default day, time or quantity) is performed again with a different value; it counts only if the mouse user's submission really differs. A blocked variant makes the task `partially_accessible`, which counts as a barrier |
| Composite widgets (Phase 5) | Inside a tablist, listbox, grid, menu, tree or toolbar the keyboard agent tracks the current item as the focused element OR its `aria-activedescendant`, and moves with the arrow key pointing at the target on screen (two-dimensional, for date grids) before falling back to one-axis sweeps. A widget operated from outside (a combobox whose `aria-controls` names an always-visible listbox) is entered through that controller. An active-descendant option in a listbox is activated with Space, then Enter; in a combobox's text input with Enter only. A `td` in a `role=grid` table has the implicit `gridcell` role. A focused control used at an earlier step after a `no_effect` failure is reported as taking focus back |
| Evidence categories (Phase 5) | `confirmed_barrier`, `accessible`, `accessible_via_equivalent`, `partially_accessible`, `unexplored`, `inconclusive`. A barrier seen once or not reproduced is `inconclusive`. Nothing unexplored or inconclusive is shown as accessible |

## API and UI

- `backend/accesspath/api/app.py` (FastAPI):
  - Runs: `POST/GET /api/runs`, `/api/runs/{id}/events` (SSE), cancel, retest.
  - Explorations: `POST/GET /api/explorations` (POST returns 400 without a model provider and validates the URL), `/api/explorations/{id}/events` (SSE), cancel, `/regression-tests/{file}`.
  - Also: `/api/llm/usage`, `/api/config` (whether AI is ready, provider and model; never the key), benchmark results, and artifacts with path-traversal checks.
- `backend/accesspath/storage.py`: SQLite tables `runs` (with `parent_id`) and `explorations`.
- `frontend/` (React + TypeScript + Vite):
  - Explore (start, list); a live exploration view with phases, activity log and cost meter.
  - Tabs: Overview/Impact, Accessibility graph (SVG with roving-tabindex keyboard navigation plus a table equivalent), Workflows, Repairs (overlay and source, before/after, diff), Coverage, AI calls.
  - Also: single test, runs, run detail, benchmark.
  - The UI is itself tested with axe-core (0 violations) and driven keyboard-only in e2e tests.

## Benchmark infrastructure

- `benchmark/sites/` holds static synthetic pages, served by `bench/server.py` on its own port. It stores submissions per run token and exposes an evaluator-only state endpoint, which agents cannot reach.
- `benchmark/scenarios/*.yaml` are task definitions, with no labels.
- Ground-truth labels live only in `benchmark/ground_truth.yaml` (scenario benchmark) and `benchmark/explore_truth.yaml` (exploration benchmark). They are read only by the harnesses after the runs finish. A test (`tests/test_ground_truth_isolation.py`) checks that agents and the analyzer never load them.
- `bench/harness.py` runs the scenario benchmark vs axe-core. `bench/explore_harness.py` runs the exploration benchmark. Both write JSON + Markdown under `reports/`.
