# AccessPath UX Redesign: Implementation Plan
> Status: done; built and QA'd 2026-12-13 (plan approved by "go with it"; this plan is the build contract: deviations are recorded in §14)

> Grounding: the repository-intelligence server failed to connect this session (HTTP 500), so every fact below
> comes from files read directly in this repository (`/Users/nirvaangoel/Desktop/Hackathons/GenHacks`) and its run
> mirror (`/Users/nirvaangoel/accesspath-run`). Ledger rows are in Appendix A. 14 codebase questions answered against a
> Large floor of 8.

---

## 0. The work item

The user's 16-section brief ("AccessPath — Complete UI/UX Design and Implementation") plus three reference mock-ups
(a live audit with side-by-side Standard / Keyboard browsers and an investigation timeline; a hierarchical
accessibility graph with green/red/grey nodes, a selected node in indigo and dashed alternative routes; a repair
verification page with Before/After, a source diff and a before/after test table). The mock-ups are *a floor*:
"super basic … it should be really improved, a lot better, and a lot easier to understand."

The direct complaint that triggered this plan: the current graph (a d3-force cloud of dots, `web/src/components/LiveGraph.tsx`)
is hard to read and confusing. The brief forbids "a randomly scattered network of circles".

Non-negotiable rules carried over from the project (unchanged by this redesign):
- Every number shown has a real source. Nothing fabricated, failures shown as prominently as successes.
- Benchmark splits (development / held-out / real-site) are never merged into one aggregate.
- "Verified" only when a deterministic browser check passed, never because a model said so.
- No API keys in frontend code, logs or screenshots. Website content is untrusted data.
- Bot checks are handed to a person (never solved automatically). Notte sessions keep proxies, CAPTCHA solving,
  ad-blocking, recording and logging off.
- The existing lab UI (`frontend/`) and the backend test suite keep working.

---

## 1. Context summary (Checkpoint 1)

### 1.1 What exists today

| Area | What is there | Ledger |
|---|---|---|
| Backend | FastAPI app, one module: `backend/accesspath/api/app.py` (31 routes). SSE event bus with full history replay to late subscribers. SQLite store. | A1, A2, A3 |
| Audits ("explorations") | `ExplorationPipeline.run()`: crawl → discover (AI) → rehearse → test → graph verdicts → alternatives → impact → repair → fixes → summary/journey/coverage. New quick mode (crawl → graph verdicts → impact → fixes, no AI). | A4, A5 |
| Live events | `status, phase, crawl_state, crawl_edge, workflows, workflow_run, workflow_result, llm_call, note, repair, source_repair, fix, handoff`. Agent-level events (`frame, action, step_started, agent_started, agent_finished, run_started, run_finished`) exist but are **not** forwarded into the audit stream: `_differential` calls `run_differential` without `emit`. | A6, A7 |
| Screenshots | Agents capture `Frame{t, step_index, file, caption, focus_rect, focus_label, url}` per step when `screenshots="steps"`; served by `GET /api/artifacts/{run_id}/{name}`. Audits default to `screenshots="failures"`. The crawler takes **no** screenshots. | A8, A9 |
| Result data | `graph{states, edges, stats}`, `workflows[]` (verdict, verdict_reason, confirmed, failed_step, findings[{severity, wcag, element}], alternative{route, outcome{preserved, lost}}, repair{attempts[{comparison, regression_sweep, verified}], verified}, regression_test), `impact{lost_workflows, degraded_workflows, unavailable_choices, keyboard_unreachable_states, …}`, `journey{nodes, edges}`, `coverage`, `cost`, `llm_calls`, `summary`, `fixes[]`. | A10, A11, A12 |
| Specific-task testing | `POST /api/plan` and `POST /api/runs` (custom objective, AI planner) run one differential task; `POST /api/runs/{id}/retest` re-runs it. | A13 |
| Benchmarks on disk | `reports/benchmark/latest.json` (162 scenario runs: P 1.00, R 0.79, 21 inconclusive), `reports/explore/latest.json` (dev), `reports/explore/heldout/latest.json`, `reports/compare-tools/COMPARE.md` (65/69 vs axe 0/69, IBM 11/69, HTMLCS 2/69, dev data), `reports/live/live10-first/SCORE.md` (first run failed). The mirror has no `reports/` copy. | A14, A15, A16 |
| Lab UI | `frontend/` React 18 + Vite, 2,632 lines, vitest suite (3 test files). Now served at `/lab/`. | A17 |
| New app (to be replaced in place) | `web/` React 18 + Vite + motion + d3-force: home, scan page, force graph. Served at `/`. | A18 |

### 1.2 Adjacent areas (in/out decisions)

| Area | Decision |
|---|---|
| `frontend/` lab (runs, scenarios, old exploration view) | **Out**, kept as is at `/lab/`; linked from Settings → "Lab (legacy views)". Its tests must still pass. |
| Benchmark harnesses (`bench/*.py`) | **Out**: read their reports only; no re-scoring. |
| Crawler internals | **In, minimal**: add a per-state screenshot and two fields on `crawl_state`. No change to verdict logic. |
| Pipeline | **In, minimal**: forward agent events; persist the event log; screenshots on steps for product audits. |

### 1.3 Domain constraints & invariants

- ✅ A barrier is "confirmed" only after a second, from-scratch reproduction (`graph_verdicts` re-check / `repeat_confirm`). The UI must not show a one-time failure as a barrier: it is "Failed once (unconfirmed)" (A4).
- ✅ A quick-mode fix is verified by re-running the same keyboard probe with the fix applied as a browser overlay (`scan/fixes.py`), so it is a **browser-local** verification, never a source-code verification (A19).
- ✅ A repository diff from the AI is labelled `status: "suggested"` and is never applied or executed (A19).
- ✅ Deep-mode repairs carry `comparison.verified_fix` and a `regression_sweep` (A12).
- ⚠️ Severity exists only on deep-mode findings (`findings[].severity`); graph findings have none. The UI derives a
  severity with a published rule (§5.8), shown in a tooltip, never presented as WCAG severity.
- ✅ Only one testing profile exists: keyboard-only versus standard pointer. No screen-reader, switch or voice profile (searched `policies` in `/api/config`: `standard`, `keyboard`) (A20).

### 1.4 External research (Phase 2)

- **React Flow (`@xyflow/react` 13.1.0)**: nodes and edges are keyboard-focusable by default (`nodesFocusable`,
  `edgesFocusable`), focusing a node pans to it (`autoPanOnNodeFocus`), and `ariaLabelConfig` customises the
  announcements ([accessibility guide](https://reactflow.dev/learn/advanced-use/accessibility),
  [ariaLabelConfig](https://reactflow.dev/api-reference/types/aria-label-config)). It ships MiniMap, Controls and Background.
- **ELK layered (`elkjs` 0.12.2)**: the documented React Flow pairing for hierarchical layouts, with ports for
  ordered handles and fewer crossings ([elkjs example](https://reactflow.dev/examples/layout/elkjs),
  [multiple handles](https://reactflow.dev/examples/layout/elkjs-multiple-handles)). It is async and wait-for-measure
  matters ([Stately pipeline note](https://prod.stately.ai/docs/packages/graph/react-flow-elk-pipeline)).
  Dagre was considered: it is simpler but has no compound nodes for collapsible page groups.
- **cmdk 1.1.1**: an accessible combobox-based command menu on Radix Dialog, React 18 ([npm](https://www.npmjs.com/package/cmdk)).
- **Fonts**: `@fontsource-variable/geist` and `geist-mono` 5.3.1 (self-hosted, no CDN request).
- **Panels**: `react-resizable-panels` 4.x (keyboard-resizable separators).
- **Icons**: `lucide-react` (one consistent stroke set).
- **Self-audit**: axe-core is already vendored at `backend/accesspath/vendor/axe.min.js` (A21). Python Playwright is installed.
- Pitfalls to avoid: re-running ELK on every event (layout thrash) → debounce and keep positions stable;
  1,000+ React Flow nodes get slow → collapse controls under their page by default; React Flow's default node `role="group"`
  needs our own `aria-label` per node.

### 1.5 Ceremony level

**Large.** Ten screens, a new graph engine, five backend touch points, a demo mode and a full QA pass.

---

## 2. Approaches (Checkpoint 2)

| | Approach | Trade-off | Decision |
|---|---|---|---|
| A | **Extend `web/`** (the separate product app the user already approved) into the full workspace; replace d3-force with React Flow + ELK; keep `frontend/` at `/lab/` untouched. | New code for each screen, but nothing in the lab breaks and its tests stay green. Reuses `web/`'s API client, SSE hook and tokens. | **Chosen** |
| B | Redesign `frontend/` in place (the "existing frontend"). | Reuses 2,632 lines of views but they are built around the lab's information architecture; every view and its tests would be rewritten anyway, and the lab's benchmark/run tools would be lost or tangled. | Rejected |
| C | Keep the d3-force graph and restyle it. | Least work, but a force layout is exactly the "scattered network" the brief forbids, and the user called it confusing. | Rejected |

Extension check: the closest existing flow is `web/` itself (api.ts, useScan.ts) and the lab's `JourneyMap.tsx`/`AccessGraph.tsx`. Approach A
extends `web/`; the lab graph components are SVG trees bound to the lab's types and are not reused (they would need the
same rewrite as C).

---

## 3. Target architecture

```
Browser (web/, React 18 + TS + Vite)
 ├─ AppShell: Sidebar (220px, collapsible to 56px) · TopBar (breadcrumbs, status, actions) · CommandPalette (⌘K)
 ├─ Routes (hash):  #/  #/new  #/audits  #/audits/:id/{live|summary|workflows|graph|findings|repairs|impact|logs}
 │                  #/graph  #/findings  #/repairs  #/benchmarks  #/settings  #/demo
 ├─ Data layer
 │   api.ts ── REST
 │   useAudit(id) ── record + SSE (history replay) ──► normalize() ──► AuditModel (single source for every view)
 │   graphModel(AuditModel, view, filters) ──► nodes/edges ──► ELK (debounced, cached) ──► React Flow
 └─ Design system: tokens.css (light/dark semantic tokens) · primitives (Button, Badge, Tabs, Table, Tooltip, Kbd, Panel)

Backend (FastAPI)                                   new or changed
 ├─ /api/explorations  (+ crawl_time_s, profile)     ◄ changed
 ├─ /api/explorations/{id}/events  (SSE)             (agent events now forwarded)   ◄ changed in pipeline
 ├─ /api/explorations/{id}/shots/{name}              ◄ new: crawler state screenshots + barrier evidence
 ├─ /api/explorations/{id}/export.{json,csv}         ◄ new
 ├─ /api/explorations/{id}/replay                    ◄ new: stored event log for recorded playback
 ├─ /api/benchmarks/overview                         ◄ new: every real report, split-labelled
 └─ existing: /api/runs (specific task), /retest, /api/artifacts, /api/repos/*, /api/config, /api/llm/usage
```

---

## 4. Design system (§1 of the brief)

Tokens (CSS custom properties, `web/src/styles/tokens.css`), light / dark:

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | #FAFAFA | #0B0B0C | app background |
| `--surface` | #FFFFFF | #131316 | panels, tables |
| `--surface-2` | #F4F4F5 | #1A1A1E | hover, sunken |
| `--text` | #18181B | #EDEDEF | primary |
| `--text-2` | #71717A | #A1A1AA | secondary (≥4.5:1 on both surfaces) |
| `--text-3` | #A1A1AA | #71717A | tertiary, never for essential text |
| `--border` | #E4E4E7 | #27272A | 1px rules |
| `--accent` | #4F46E5 | #818CF8 | primary action, selection, highlighted route |
| `--success` | #15803D | #4ADE80 | verified reachable / verified fix |
| `--danger` | #DC2626 | #F87171 | confirmed barrier |
| `--warning` | #B45309 | #FBBF24 | suspected / failed once / inconclusive |
| `--neutral` | #A1A1AA | #52525B | unexplored / unknown |
| `*-soft` | 8% tints of each | 14% tints | badges, row highlight |

- Type: Geist Variable 13/14px UI, 12px meta, 20px page title (600), 24px only on Overview; Geist Mono for URLs, selectors, code, numbers in tables (tabular-nums).
- Spacing: 4/8/12/16/24/32/48 (8px grid; 4 only inside dense controls). Radii: 6px controls, 8px panels. Borders over shadows; one shadow token for popovers/dialogs only.
- Icons: lucide-react at 16px, stroke 1.75. No emoji, no sparkle icons.
- Status language is always **icon + word + colour** (`CircleCheck` Reachable, `OctagonX` Barrier, `TriangleAlert` Suspected, `CircleDashed` Not checked, `Route` Alternative).
- Motion: 120–180ms ease-out for hover/press/panel/drawer; graph node enter 150ms fade; no motion under `prefers-reduced-motion`.
- Removed from `web/`: `motion` (Framer Motion) and `d3-force` (CSS transitions cover the remaining motion; fewer bytes).

---

## 5. Screen specifications (each mapped to real data)

### 5.1 App shell (§2)
- Sidebar 220px: logo mark + "AccessPath"; nav: Overview, New audit, Audit history, Accessibility graph, Findings, Repairs, Benchmarks; footer: Settings, collapse toggle. Collapsed: 56px icon rail with tooltips. State persisted in localStorage. No project selector (projects are not a backend concept: omitted, §13).
- Top bar 48px: breadcrumbs (`Audits / example.com / Findings`), current audit status chip when inside an audit, contextual actions (Stop, Export, Re-run), ⌘K hint button.
- Command palette (cmdk): go to any page, open any of the last 30 audits, "New audit", "Run demo audit", "Toggle theme", "Show keyboard shortcuts". Opens with ⌘K / Ctrl+K and `/` focuses page search where present.
- Tablet (<1100px): sidebar collapses to rail; workspace panels stack. Mobile (<700px): sidebar becomes a dialog drawer.

### 5.2 Overview (§3)
- Header "Overview" + primary "New audit".
- Compact URL row: input + "Start audit" (opens New audit prefilled, because consent must be explicit).
- Recent audits table: site, URL (mono), date, scope (Quick/Standard/Deep · pages), status, findings (confirmed count).
- Summary strip with denominators, all from stored audits: "Confirmed barriers N (in M audits)", "Fixes verified X of Y fixes", "Workflows tested W, keyboard-completed K of W".
- Unresolved barriers: top 5 confirmed findings without a verified fix, ordered by derived severity.
- Empty state: two actions: "Run the demo audit" (real audit of the bundled synthetic clinic portal, labelled synthetic) and "Audit a website".

### 5.3 New audit (§4)
- Required: URL (or repository: GitHub / zip, as now).
- Goal: **Explore the whole site** (exploration) | **Test one task** (objective text → `POST /api/runs` custom, AI planner).
- Profile: one option, "Keyboard only vs. mouse", with a plain-language explanation of what is and is not tested (no screen reader, no zoom, no colour contrast simulation).
- Depth: Quick (map + keyboard check of every control + fixes; no AI cost), Standard (adds AI-discovered workflows, ≤20 pages, ≤8 workflows, repairs off), Deep (≤40 pages, ≤20 workflows, repairs + verification).
- Authorization: checkbox naming the origin + "Scope: only pages on <origin>".
- Advanced (collapsed): Max pages, Max workflows, Crawl time limit, AI spend limit, Browser engine (This computer / Notte), Repository for fixes; read-only: model in use, allowed domains.
- Estimates: none computed (no defensible basis); the configured maxima are shown instead ("At most 40 pages · 7 min crawl · $4.00 AI").

### 5.4 Live audit workspace (§5) — `#/audits/:id/live`
- Header metrics: status (with live dot), elapsed, pages found, controls checked, workflows tested (deep), barriers confirmed, AI spend / limit, Stop. Indeterminate progress bar while total unknown.
- Left 240px: **Pages** tree (states nested by `parent`, status icon per node: checking / reachable / barrier / blocked by bot check); **Workflows** list (deep: from `workflows` + `workflow_result`); counts.
- Center: segmented tabs **Browsers | Graph**.
  - Browsers: two panels "Mouse" and "Keyboard only". Deep: frames from forwarded agent events per run, stepper (◀ ▶, step n of m), Follow live toggle (pausing stops auto-advance; events keep arriving), focus rectangle overlay from `focus_rect`, caption, URL, focused element, latest verdict. Quick: the state screenshot of the page being checked; under it the control tried and each mode's outcome from `crawl_edge` (`pointer_ok`, `keyboard_ok`, note). Label: "Screenshots captured at each step — not live video".
  - Graph: the same component as §5.5, functional view, live.
- Right 320px: Investigation timeline — events mapped to evidence sentences with icons (new page, new view, workflow found, keyboard attempt, failed once, confirmed, alternative found, repair verified, bot check). Filters: All / Barriers / Pages / AI.
- Bottom drawer (collapsed; `\` toggles): tabs Actions, Focus history, Model calls (model, tokens, cost, cached), Errors, Raw events (JSON, copy).
- Bot-check hand-off banner (existing behaviour, restyled).

### 5.5 Accessibility graph (§6) — signature feature
- Engine: React Flow + ELK layered. Layout recomputed (debounced 500ms during a live audit) only when the node set changes; existing node positions are kept as ELK `position` hints so the graph does not jump.
- **Views**
  1. *Site structure*: pages and in-page views (menus, dialogs, hover panels) as nodes; navigate/reveal edges. In-page views collapse into their page ("+3 views").
  2. *Keyboard access* (functional): pages + the controls checked on them, each control coloured by result; barrier edges red dashed with "mouse only" label; alternatives dashed green; pages unreachable by keyboard outlined red with "Not reachable by keyboard".
  3. *Journey comparison*: the `journey` (pages + tasks) left-to-right; each node shows two chips: Mouse ✓/✕ and Keyboard ✓/✕.
- Node anatomy: 240×64 card: status icon, title (1 line), path (mono, 1 line), right-side counts (controls checked · barriers). Controls: 200×40 pill: role icon, label, result word.
- Edge styles: solid grey = navigation; thin grey = opens view; red dashed + `OctagonX` label = barrier; green dashed = verified alternative; dotted grey = not explored; indigo = highlighted route.
- Toolbar: view switch, search (combobox; Enter focuses + centres node), Mode filter (Both / Mouse / Keyboard), Workflow filter, "Barriers only", Fit, Tree/Table toggle, Legend.
- Interactions: click/Enter selects node → inspector (320px): screenshot, URL, how it is reached (path from start), controls checked with results, related findings, alternatives, "Show path from start" (indigo), "Show what this blocks" (downstream states reachable by mouse but not keyboard through this edge), "Open finding".
- MiniMap, zoom controls, keyboard: arrows move focus between nodes (React Flow default), `F` fit, `/` search.
- Accessible alternative: Table view (Page, Reached by, Mouse, Keyboard, Barriers, Findings) with the same filters.

### 5.6 Completed report (§7) — `#/audits/:id/{summary…}`
Tabs: Summary · Workflows · Graph · Findings · Repairs · Impact · Logs (Live tab while running).
- Summary sections: *What was tested* (URL, scope, depth, profile, engine, limits, duration, model, cost); *Results* as five distinct counts with icons: Confirmed barriers, Passed, Failed once (unconfirmed), Inconclusive/not tested, Unexplored (from `coverage`); *Consequences* (impact); *Alternatives*; *Coverage* with denominators (probed / candidates, pages reached by keyboard / by mouse); *Why it stopped* (ceilings hit / complete). No score.
- Export: JSON (full record), CSV (findings), PDF via a print stylesheet (browser "Save as PDF") — labelled "Print / PDF".

### 5.7 Workflows tab
Table: workflow, page, mouse result, keyboard result, verdict, alternative, repair; row opens evidence (frames for each mode when captured).

### 5.8 Findings (§8) — global `#/findings` and per audit
- Dense table: Finding, Severity, Status, Page, Workflow, Impact, Repair. Search, filter chips (Status, Severity, Audit), sort by any column, group by (none / page / status / audit). Filters persisted (localStorage).
- Status taxonomy (from data): Confirmed barrier (`confirmed`), Potential barrier (failed once, not reproduced), Inconclusive (`inconclusive`), Agent failure (agent error verdict), Website error (HTTP/blocked/bot check from coverage skips), Resolved (repair verified *and* a retest passed — only deep repairs with `verified_fix`).
- Derived severity rule (tooltip): Critical = a task or page becomes unusable by keyboard with no verified alternative; Serious = unusable but an alternative exists; Moderate = information shown only on hover. Deep findings keep their engine severity.
- Detail side panel (resizable): explanation, task affected, exact failure point (control, step), evidence side-by-side (frames / state shot with the control outlined), reproduction steps (route from start + action), DOM snippet (`outer`), WCAG (2.1.1 / 2.1.2 / 1.4.13 where the engine tags it), consequence, alternatives, fix + its verification state. Actions: Copy reproduction, Re-test (deep: `POST /api/runs/{run_id}/retest`; quick: "Re-run audit" with same options).

### 5.9 Repairs (§9)
- List of every fix/repair with status: AI suggestion (diff, unverified) · Repair candidate (pattern, not checked) · Browser-local fix verified · Source repair verified (deep `source_repair` on a temp copy) · Failed · Unverified.
- Detail: Before / After cards (keyboard outcome before = failed; after = the overlay re-probe's result), screenshots before / after when captured, GitHub-style diff (line numbers, +/- gutters, hunk headers) for source diffs, code before/after for pattern fixes, explanation, verification table (Mouse before/after, Keyboard before/after, Task completion, Alternative, Regression sweep) with "Not measured" where the engine did not measure it.
- Banner when no source was given: "AccessPath cannot change the live site. These are tested patterns; add a repository to get file-level edits."
- Export: `.patch` for diffs, regression test download (existing endpoint) where present.

### 5.10 Impact (§10)
Cards fed by `impact` + graph: Tasks that cannot be completed by keyboard; Tasks completed only by another route (with what is lost: e.g. "choose 9:45 AM → only 'Morning'"); Choices unavailable ("4 of 4 appointment times"); Pages unreachable by keyboard (n of m); extra key presses; extra cost. Each line marks Observed / Confirmed / Unknown. "One fix restores": for each barrier edge, the number of states reachable by mouse only through it (graph computation).

### 5.11 Benchmarks (§11)
New endpoint gathers every report with its split label. Sections (never merged): *Scenario benchmark* (162 runs: confusion matrix, P/R/F1, inconclusive, localisation, reliability, baselines); *Exploration — development* and *held-out*; *Real sites (development data)*: 65/69 with per-site table and the three-tool comparison with a bar chart; *Real sites — first runs that failed* (live10: shown). Each card: dataset description, date, model, cost, run time, reproduce command. Failure cases listed (FN/FP rows).

### 5.12 Demo (§12) — `#/demo`
- "Run the demo audit": starts a real Deep audit of the synthetic clinic portal on the bundled benchmark server, then guides the 11 steps with a small step list on the side (each step links to the live view part that shows it).
- "Watch a recorded run": replays a stored event log (persisted at the end of every audit) at 4× speed, banner "Recorded run from <date> — replay, not live".

### 5.13 AI transparency (§13)
Live header shows model, calls, spend vs limit, cached calls; Logs tab lists every call (purpose, model, tokens, cost, cached); summary states why exploration stopped (`coverage`/`ceilings_hit`).

### 5.14 Settings
Theme (System / Light / Dark), AI provider (configured yes/no, model, spend so far from `/api/llm/usage`), Notte (configured yes/no), authorised origins, keyboard shortcuts, link to the legacy Lab.

---

## 6. Backend workstream (WS-B)

| Ticket | Change | Files | Acceptance |
|---|---|---|---|
| B1 | Forward agent events into the audit stream: pass `emit` to `run_differential` wrapped to tag `{workflow_id, run_id, attempt}`; product audits use `screenshots="steps"`. | `explore/pipeline.py` | SSE for a deep audit contains `frame` events with `mode` and `run_id`; existing tests pass. |
| B2 | Crawler state screenshot: on each new state save `artifacts/<eid>/S<n>.jpg` (JPEG q55, viewport), `crawl_state` gains `parent`, `shot`. | `explore/crawler.py`, `pipeline.py` (artifact dir) | Each state has a shot; crawl time increases <10%. |
| B3 | Barrier evidence: in `fixes.element_info`, screenshot with the control outlined (`before`); in `verify`, screenshot after the keyboard probe with the fix applied (`after`). | `scan/fixes.py` | Fix records carry `shots.before/after`. |
| B4 | `GET /api/explorations/{id}/shots/{name}` (strict name regex, path containment). | `api/app.py` | 404 on traversal; serves jpg/png. |
| B5 | Persist event history to `artifacts/<eid>/events.json` at the end; `GET /api/explorations/{id}/replay`. | `api/app.py` | Finished audit replays. |
| B6 | `GET /api/explorations/{id}/export.json` / `.csv`. | `api/app.py` | CSV opens with one row per finding. |
| B7 | `GET /api/benchmarks/overview`: reads `reports/benchmark/latest.json`, `reports/explore/latest.json`, `reports/explore/heldout/latest.json`, parses `reports/compare-tools/COMPARE.md` tables and `reports/live/live10-first/SCORE.md` text; each block labelled with its split. | `api/app.py` (or `api/benchmarks.py`) | No number appears that is not in a file. |
| B8 | `ExploreRequest`: `crawl_time_s`, `depth: quick|standard|deep`; Standard maps to limits in §5.3. | `api/app.py` | Validation bounds enforced. |
| B9 | Mirror sync of `reports/` (read-only copy) so the API can serve benchmarks during testing. | ops | Benchmarks page shows data. |

## 7. Frontend workstreams

| WS | Tickets | Acceptance |
|---|---|---|
| F0 Foundations | tokens.css, fonts, primitives (Button, IconButton, Badge/Status, Tabs, Segmented, Table, Tooltip, Kbd, Panel, EmptyState, Spinner, Code/Diff), AppShell (Sidebar, TopBar, breadcrumbs), router, theme, CommandPalette, live-region announcer | Keyboard: every control reachable; ⌘K opens palette; theme persists. |
| F1 Data | `api.ts` extended; `useAudit` (record + SSE + replay) → `normalize()` → `AuditModel` {pages, views, controls, edges, findings, fixes, repairs, workflows, frames by run/mode, timeline, llm calls, errors, stats}; unit tests | vitest: normalize on a stored fixture and on an event stream yields the same model. |
| F2 Graph | `graphModel()` per view + filters; ELK layout hook (debounce, position hints, cache); node/edge components; toolbar; inspector; path + downstream highlight; table view | Structure view of a 20-state audit has no overlapping nodes; Tab/arrow keys reach every node; table view lists the same nodes. |
| F3 Live workspace | three resizable panels, browser panels (deep frames / quick shots), timeline, drawer, header metrics | Works during a live quick and deep audit; Follow live/pause works. |
| F4 Report | Summary, Workflows, Findings (table + panel), Repairs (list + diff + table), Impact, Logs, export | Every tab renders real data or a specific empty state. |
| F5 Entry | Overview, New audit (both goals), History | Starting an audit from each input works. |
| F6 Benchmarks | page from B7 | Splits separate; failures visible. |
| F7 Demo | demo runner + recorded replay | Labelled; replay uses stored log. |
| F8 Settings | page | Values from `/api/config`, `/api/llm/usage`. |

## 8. Testing & QA plan (§14, §16)
1. `pytest` (backend suite) after B1–B8.
2. `vitest` for web: normalize, graphModel (status mapping, downstream computation), diff parser, timeline mapper, findings status/severity.
3. Lab `vitest` still green.
4. E2E (Python Playwright, real server): Overview → New audit (Quick, synthetic portal) → Live → Report tabs → Findings detail → Repairs → Graph (search, select, highlight, table view) → Benchmarks → Settings → ⌘K. Also GitHub repo and zip upload paths; Specific-task path.
5. Keyboard-only E2E: the same main flow with only Tab/Shift+Tab/Enter/Space/Arrows/Escape.
6. axe-core on every route, light and dark; zero serious/critical violations.
7. Screenshots at 1440, 1280, 1024, 390 widths, light and dark; inspect and fix.
8. Real-user runs within the $15 authorisation (OpenRouter + Notte): demo deep audit (synthetic, ~$0.01), one deep audit on a small real site, Amazon quick (free, local; hand-off if a bot check appears), one Notte quick audit. Spend reported from the ledger.

### 8.1 QA results (2026-12-13, measured)
| Check | Result |
|---|---|
| Web unit tests (vitest, `web/src/__tests__/model.test.ts`) | 22/22 pass: model from events = model from record, status taxonomy, reachability, downstream impact, graph views/filters/route highlight/fold, re-test override, repair verification labels, diff order |
| Lab unit tests (`frontend`) | 23/23 pass |
| Backend suite (1835 tests) | 1830 pass, 5 failed in the full run. 3 = lab E2E tests still opening `/` (the lab moved to `/lab/`): fixed, now pass. `test_browser_provider` 8/8 pass once the staged service-worker pages are present. `test_phase3::test_hover_menu_page_is_keyboard_unreachable` and `test_journey::…multi_level…` also fail on the previous commit (checked in a clean worktree of HEAD), so they predate this work; left as known engine failures, not changed here |
| axe-core on every route, light + dark | 0 violations after fixes, re-run after the last change (also fixed: grey text on the graph's "more pages" node; found and fixed: invalid ARIA grid on Benchmarks, `aria-checked` on a note, contrast of "no screenshot" text, missing h1 on three pages, heading order on Impact, an unfocusable scroll region) |
| Keyboard-only E2E (skip link, ⌘K, `/`, rows, Escape, tab arrows, graph nodes by Tab + Enter, table view, search, radio groups, checkbox, sidebar, `\` drawer, focus ring) | 20/20 |
| Screenshots 1440 / 1280 / 1024 / 390, light + dark | reviewed; fixed: phone workspace (D9), clipped Status column at 1280, wrapped graph toolbar, raw JSON in Impact, lowercase repair titles, 114% tasks ratio (D15), wide Amazon fan-out (D14) |
| Real UI runs | Quick, synthetic clinic (118 s, 0 barriers: its barriers are in forms). Zip upload of a synthetic registration site (81 s, the `div` button confirmed, fix verified). GitHub `mdn/beginner-html-site` (1 page, its only control an external link). Task "Request a vaccination appointment" (unverified: no completion check for that target). Deep, synthetic clinic (5 m 52 s, $0.0109, 7 tasks + 1 variant, roving radiogroup barrier confirmed, keyboard alternative found, repair verified, source patch failed). Amazon Quick, local (15 m 20 s, 40 pages, no bot check; exposed D13). Notte Quick, W3C BAD demo (8 m 44 s, 26 pages, 0 keyboard barriers) |
| OpenRouter spend for these runs | $0.011 measured from the run records (Notte bills session time separately: about 9 minutes, not measured locally) |

## 9. Sequencing & critical path
B1–B8 ∥ F0 → F1 → F2 (critical) → F3 → F4 → F5 → F6/F7/F8 → QA (8.1–8.8) → fixes → commit.
F2 is the critical path (the signature feature and the user's main complaint).

## 10. Effort estimates

| WS | Traditional | Agentic | Basis |
|---|---|---|---|
| Backend B1–B9 | 2 d | 2 h | 5 small, isolated additions |
| F0 Foundations | 3 d | 2 h | design system + shell + palette |
| F1 Data | 2 d | 1.5 h | normalizer + tests |
| F2 Graph | 5 d | 4 h | layout, 3 views, inspector, table |
| F3 Live | 4 d | 3 h | panels, frames, timeline, drawer |
| F4 Report | 4 d | 3 h | 7 tabs |
| F5–F8 | 3 d | 2.5 h | entry, benchmarks, demo, settings |
| QA | 3 d | 3 h | e2e, axe, screenshots, fixes |
| **Total** | **26 d** | **~21 h** | |

## 11. Cross-cutting concerns
- Security: new file routes use strict name regexes and containment checks; screenshots of untrusted sites are images only (never HTML); the event log never contains keys (the ledger records model/tokens/cost only); exports contain site content as data.
- Performance: graph collapses controls by default above 300 nodes; ELK layout debounced; SSE reducer batched per animation frame.
- Backward compatibility: lab at `/lab/` unchanged; existing endpoints unchanged (only additions; `ExploreRequest` new fields have defaults).
- Observability: Logs tab and drawer expose errors and raw events.
- Data migration / rollback: not affected (no schema change; screenshots and event logs are new files under `data/artifacts`).
- Docs: README section for the new app (routes, data sources, limitations).

## 12. Risks & mitigations
| Risk | Mitigation |
|---|---|
| Quick audits on large sites are slow (first UI test: 16 pages took >10 min including re-confirmation) | Show honest progress counts; crawl time limit in New audit; Standard/Quick defaults of 20 pages. |
| ELK on 500+ nodes is slow | Controls collapsed by default; layout in an async call; cache by node-set key. |
| Real sites block automation | Existing bot-check hand-off; report coverage failures separately. |
| Frames bloat disk | JPEG for state shots; agent frames only for product audits. |

## 13. Scope boundary
MVP = everything in §5 except: project selector (no backend concept), per-scan model selection (model comes from the server environment: shown read-only), profiles other than keyboard-vs-mouse (not supported by the engine: explained, not offered), "Resolved" status for quick findings (needs a site re-deploy and re-audit: shown as "Re-run audit"). Follow-on: per-probe screenshots for every control in quick mode.

## 14. Assumptions & checkpoint decisions
- Checkpoints 1–3 were not held interactively: the user said "Just go with it" / "You got this" and asked for the plan to be written and then followed. Approach A chosen (simplest that meets the brief, extends the approved `web/` app).
- "Accessibility testing profile" = keyboard-only vs standard pointer only (A20).
- Standard depth = deep pipeline with smaller ceilings and repairs off (the API has no separate "standard" pipeline).
- PDF export = print stylesheet (no PDF library added).
- Deviations during the build:
  - D1 Security: the new screenshot route answers a bad name with 400 (invalid request) rather than 403; containment checks unchanged.
  - D2 Status taxonomy: the engine's `dependent` verdict (a control behind another barrier, so it was never tested) gets its own status, "Not tested", instead of being folded into Inconclusive.
  - D3 ELK is lazy-loaded as its own chunk (main bundle 2.2 MB → 0.73 MB).
  - D4 The graph's Fit button moved into the canvas controls (the toolbar wrapped at 1440 px). The first view of a wide graph opens at a readable zoom on the start page instead of fitting everything at unreadable size; the minimap and Fit show the whole.
  - D5 A specific-task audit opens a run page `#/runs/:id` (the backend returns a run, not an exploration), showing both browsers' real step screenshots.
  - D6 The recorded demo is a replay of a stored event log at `?replay=4`, with a banner saying it is a replay, not a live audit.
  - D7 Demo steps depend on depth: a Quick audit shows "try every control by mouse then keyboard" and "write a fix and check it", not the AI steps it never runs. The demo page says a Quick audit of the clinic portal may report no barriers, because that portal's barriers are inside its forms.
  - D8 Global Findings/Repairs/Graph pages got visible h1 titles; the Benchmarks confusion matrix became a real `<table>` (axe found the ARIA grid invalid).
  - D9 Below 900 px the live workspace shows one pane at a time (Browsers / Graph / Pages / Timeline) instead of three resizable columns, which were unusable on a phone.
  - D10 The task run page labels each agent's own status (`unverified` = "Finished its steps, not verified", amber), not a binary completed / did-not-complete, which had shown unverified runs as red failures.
  - D11 Quick audits are described as "no AI, except to suggest edits to a repository's files" (pipeline.py: quick makes AI calls only for source edits when a repository is given).
  - D12 `web/package-lock.json` is committed (the mirror sync had been deleting it, so `npm ci` would have failed).
  - D13 Correctness fix found by the Amazon run: the crawl's first keyboard try failed on 21 carousel controls, all re-tested from a fresh page (20 passed, 2 inconclusive), but the report still listed 4 pages as "Confirmed" unreachable from the crawl's first-pass list. Now a passed re-test outranks the first try: in the UI model (`settleEdge`, `unreachablePages`) and in the engine's report layer (`impact.py`, `coverage.py`, which also fed `confirmed_barriers`). The crawl statistic `graph.stats` and the benchmark harness, which scores the crawl, are unchanged. Tests: `backend/tests/test_impact_retest.py`, web `model.test.ts`.
  - D14 Wide fan-outs fold: a page with more than 8 leaf child pages shows 5 (barriers, failures and the selected route first) and a "N more pages" node that expands in place. Graph fitting uses the laid-out positions (React Flow had not measured new nodes yet).
  - D15 Deep audits run variants (the same task with another option); the header shows "7 + 1" and coverage says "plus 1 variant", instead of "8 of 7 (114%)".

## 15. Open questions
- Should the lab (`/lab/`) eventually be removed? (Default: keep.)
- Real-site benchmark numbers are development data; a fresh held-out real-site run (live11) was dropped by the user. The Benchmarks page says so.

---

## Appendix A: Evidence Ledger
| # | Fact established | Source | Confirmed by |
|---|---|---|---|
| A1 | 31 routes in one FastAPI module | `grep @app.get/post backend/accesspath/api/app.py` → lines 312–689 (`/api/health` … `/{path:path}`) | files |
| A2 | Late SSE subscribers get full history | `backend/accesspath/events.py` `subscribe`: "for ev in list(self.history): if ev["seq"] > after: yield ev" | files |
| A3 | SQLite store at `data/accesspath.db`, table `explorations` | `sqlite3 data/accesspath.db` query returned rows; `storage.py:115` "INSERT INTO explorations (id, start_url, status, phase, options_json, created_at)" | files |
| A4 | Pipeline phases incl. graph verdicts, alternatives, impact, repair; quick mode `_run_quick` | `explore/pipeline.py` `_phase(...)` calls; `if self.opt.quick: return await self._run_quick(graph, t0)` | files |
| A5 | ExploreOptions ceilings | `explore/pipeline.py:195` "max_states: int = 40", `:198` "max_workflows: int = 20", `:209` "crawl_time_budget_s: float = 300.0", `:212` "cost_ceiling_usd: float = 4.00" | files |
| A6 | Emitted event kinds | grep of `emit("…")`: action, agent_finished, agent_started, crawl_edge, crawl_state, fix, frame, handoff, llm_call, note, phase, rehearsal_step, repair, run_finished, run_started, source_repair, status, step_started, workflow_result, workflow_run, workflows | files |
| A7 | Agent events not forwarded | `explore/pipeline.py:367` "report = await run_differential(task, run_id=run_id, cancel=self.cancel, screenshots=…" (no `emit=`); `orchestrator.py:679` "emit: Emit \| None = None" | files |
| A8 | Frame model | `models.py:318` "class Frame(BaseModel): t, step_index, file, caption, focus_rect, focus_label, url" | files |
| A9 | Audits default to failure-only screenshots; crawler takes none | `explore/pipeline.py:208` "screenshots: str = "failures""; grep "screenshot" finds none in `explore/crawler.py` | files |
| A10 | Result keys | `pipeline.py` `res["…"] =`: control_tasks, cost, coverage, duration_s, fixes, graph, impact, journey, llm_calls, navigation_tasks, outcome_variants, rehearsals, rejected_proposals, repair_stopped, summary, untested, vision, workflows_discovered, workflows | files |
| A11 | Workflow result fields | `reports/explore/latest.json` workflow keys: workflow, original_workflow, run_id, attempts, verdict, verdict_reason, confirmed, investigation, standard_completed, keyboard_completed, failed_step, findings, metrics, alternative_search, alternative, repair, regression_test | files |
| A12 | Repair record | same file: repair keys attempts, verified, before_run_id, method, after_run_id, spec, specs, transform_description, source_patch; attempt.comparison {"barrier_resolved", "regressions", "new_barriers", "verified_fix", "barrier_reproduced"}, regression_sweep | files |
| A13 | Specific-task runs | `api/app.py:508` "@app.post("/api/plan")", `:514` "@app.post("/api/runs")" with `custom` objective; `:582` retest | files |
| A14 | Scenario benchmark metrics | `reports/benchmark/latest.json` metrics.accesspath {"tp": 45, "fp": 0, "fn": 12, "tn": 105, "precision": 1.0, "recall": 0.789…, "inconclusive": 21} | files |
| A15 | Tool comparison | `reports/compare-tools/COMPARE.md`: "axe-core 4.10 … 0/69", "IBM Equal Access 11/69", "HTML_CodeSniffer 2/69", "AccessPath keyboard scan … 65/69"; "Development data" | files |
| A16 | Mirror has no reports | `ls /Users/nirvaangoel/accesspath-run/reports` → only `live` | files |
| A17 | Lab frontend | `frontend/src` 2,632 lines; package.json react 18.3.1, vitest 3.2.4 | files |
| A18 | Current `web/` uses d3-force + motion | `web/package.json` dependencies "d3-force", "motion" | files |
| A19 | Quick fix verification is an overlay re-probe; AI diffs "suggested" | `backend/accesspath/scan/fixes.py` docstring and `out.update({… "status": "suggested"})` | files |
| A20 | Only two interaction policies | `api/app.py:322` policies "standard" and "keyboard" | files |
| A21 | axe vendored | summary of earlier session: `backend/accesspath/vendor/axe.min.js` (config `AXE_PATH`) — re-check at QA | ⚠️ earlier session |
| A22 | Journey node shape | `explore/journey.py:470` node {"id", "kind": "page", "name", "path", "state", "parent", "status", "reason", "fix"}; `:563` edges {"source","target","tree","keyboard"} | files |
| A23 | crawl_state payload | `explore/crawler.py:1450` {"id","url","title","depth","controls","tab_stops","reveal","how","pointer_only"} | files |
| A24 | Library versions | `npm view`: @xyflow/react 13.1.0, elkjs 0.12.2, cmdk 1.1.1, @fontsource-variable/geist 5.3.1, react-resizable-panels 4.27.3 | npm registry |

## Context Handoff (for downstream skills)
- Repos: this monorepo only (`backend/`, `frontend/` lab, `web/` product app). Repository intelligence unavailable (HTTP 500).
- Closest analogues: `web/src/lib/useScan.ts` (SSE reducer), `web/src/lib/api.ts`, `frontend/src/components/JourneyMap.tsx` (journey semantics).
- Run mirror: build and serve from `/Users/nirvaangoel/accesspath-run` after `rsync` (Desktop copy is iCloud-evicted).
- Deferred decisions: lab removal; per-probe screenshots in quick mode.
