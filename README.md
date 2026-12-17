# AccessPath

**Can a keyboard-only user actually complete the task?** AccessPath answers that by doing it. It
explores a site on its own, finds the workflows people come to complete (book, pay, register,
subscribe), and runs each one twice in isolated browsers: once with an ordinary mouse-and-keyboard
agent, and once with an agent that is mechanically limited to the keyboard. If the first succeeds
and the second cannot, and a repeat run reproduces it, that is a confirmed barrier, with evidence,
WCAG references, the user impact, an accessible alternative route (if one exists), an AI-proposed
repair that was verified in a sandbox, and a generated regression test.

Rule scanners such as axe-core check markup. AccessPath checks outcomes. On our benchmark portals,
axe-core's keyboard rules flagged 0 of 24 blocked workflow pages. On an independently written held-out set,
run once on the frozen engine, AccessPath found 5 of 9 blocked pages (recall 0.556) with no false positives.
The frozen previous version found 2 of 9 with 2 false positives. In two repeat runs AccessPath flagged one
correctly built widget. It still misses real barriers. All numbers, including failures, are in
[RESULTS.md](RESULTS.md).

> Hackathon project (GenHacks 2026). Every benchmark page is a synthetic local test site. AccessPath
> is restricted to the local benchmark and to origins you explicitly authorize.

## How AI is used (and where it is not)

AI proposes; a deterministic engine decides.

| Step | Who does it |
|---|---|
| Crawl from the start URL, build the accessibility graph (pages, revealed panels, pointer vs keyboard reachability, Tab sweeps) | Deterministic crawler (read-only: form submissions are blocked) |
| Discover workflows: name, goal, steps, synthetic values | **AI** (one cheap call per page state with form fields; output validated against the controls that actually exist) |
| Execute each workflow with a mouse agent and a keyboard-only agent | Deterministic agents behind a policy-enforcing executor |
| Decide whether there is a barrier | Deterministic analyzer + independent outcome verifier; a repeat run must reproduce it |
| Investigate inconclusive runs (wrong plan vs page or agent limitation) and propose a corrected plan | **AI**, then both agents re-run the corrected plan; the verdict is still deterministic |
| Find an accessible alternative workflow with the same goal | **AI** proposes a match; the outcome comparison (what was preserved, lost, extra cost) is deterministic |
| Repair: choose a transform from a vetted catalog and a selector | **AI** (data only, never code); applied in isolated contexts, verified by re-running, plus a regression sweep |
| Source repair: structured edits to the page source (closed set of operations) | **AI** proposes; applied to a temporary copy and verified the same way; reported separately from the overlay |
| Label unnamed controls from a screenshot | **AI** vision (labels used only for targeting, never as accessible names) |
| Impact (lost workflows, unavailable choices, extra cost, extra effort) and regression tests | Deterministic |

A model failure (bad JSON, hallucinated control, wrong plan) can make a workflow go untested or
inconclusive. It can never create a barrier finding. Typical cost on the benchmark portals is about
$0.002 per site exploration (DeepSeek V4.1 Flash via OpenRouter, provider-reported). See
[AI_USAGE.md](AI_USAGE.md).

## Quick start

Requirements: Python 3.11+ with [uv](https://docs.astral.sh/uv/), Node 20+ and npm.

```bash
# backend + browser
cd backend
uv sync
uv run playwright install chromium

# app (served at /) and the original lab (served at /lab/)
cd ../web && npm ci && npm run build
cd ../frontend && npm ci && npm run build

# model access (needed for site exploration; the single-scenario test works without it)
cd ..
cp .env.example .env        # then set OPENROUTER_API_KEY in .env (never commit it)

# run: API + UI on http://127.0.0.1:8765, benchmark sites on http://127.0.0.1:8766
cd backend && uv run python -m accesspath.cli serve
```

Open http://127.0.0.1:8765. The app has a sidebar (Overview, New audit, Audit history, Accessibility graph,
Findings, Repairs, Benchmarks, Demo, Settings) and a command palette (⌘K / Ctrl+K).

- **New audit.** A website address, a repository (GitHub link or .zip, served on this computer) or both.
  *Explore the whole site* or *Test one task*. Depth: **Quick** (no AI, $0: every link and control is tried
  with a mouse and then with the keyboard), **Standard** or **Deep** (AI finds what people come to do and
  runs each task with a mouse agent and a keyboard-only agent; Deep also writes and checks repairs).
  You must confirm you may test the site unless its origin is pre-authorised.
- **Live workspace.** Pages tree, the two browsers side by side (real screenshots captured at each step,
  not video), the investigation timeline, and a drawer (`\`) with actions, focus history, model calls,
  errors and raw events.
- **Accessibility graph.** Three views (site structure, keyboard access by control, journey comparison),
  laid out top-down. Colour always comes with an icon and a word. Search, zoom, minimap, “barriers only”,
  mouse/keyboard filter, route-from-start highlight, “what this blocks”, and a table view with the same data.
- **Report tabs.** Summary (separate counts, no overall score; coverage and why the audit stopped),
  Workflows, Graph, Findings (filters, similar-control grouping, evidence, reproduction steps, copy as issue,
  re-test), Repairs (before/after, diff, verification table: nothing is called verified unless the browser
  checked it), Impact, Logs. Export JSON, CSV or print to PDF.
- **Benchmarks** shows only the measured results in `reports/`, development and held-out splits apart,
  including the failed live10 run.
- **Demo** starts a real audit of the synthetic clinic portal, or replays a stored one (labelled as a replay).

The original lab UI (single scenario tests, the earlier journey map) is still at http://127.0.0.1:8765/lab/.

`make help` lists shortcuts (`make setup`, `make serve`, `make test`, `make bench`, `make explore-bench`).

> **Troubleshooting (macOS).** If `uv run accesspath …` fails with `No module named 'accesspath'`,
> macOS has flagged the virtualenv's `.pth` files as hidden, and Python ≥3.11.8 skips hidden `.pth`
> files. We saw this with the repository in an iCloud-synced Desktop folder. The documented
> `uv run python -m accesspath.cli …` form, run from `backend/`, does not depend on `.pth` files.
> Alternatively, remove the flag with `chflags nohidden backend/.venv/lib/python*/site-packages/*.pth`.

## Command line

```bash
cd backend
uv run python -m accesspath.cli list                                   # benchmark scenarios
uv run python -m accesspath.cli run ctrl-div-button-registration       # one differential run (no AI)
uv run python -m accesspath.cli bench --repeat 3                       # scenario benchmark vs axe-core (no AI, free)
uv run python -m accesspath.cli explore-bench --split dev,dev2,dev3   # autonomous exploration benchmark (paid model calls)
uv run python -m accesspath.cli explore-bench --split heldout3 --truth ../benchmark/heldout3_truth.yaml
uv run python -m accesspath.cli explore-bench --split dev --ablation semantic   # ablations: semantic, events, dynamic, multimodal, full
uv run python -m accesspath.cli axe-portals --split heldout3 --truth ../benchmark/heldout3_truth.yaml   # axe-core baseline
```

## Safety

- Agent browsers can reach only allowlisted origins: the local benchmark server plus any origin in
  `ACCESSPATH_AUTHORIZED_ORIGINS`. User-supplied URLs must be http(s), carry no credentials and use an
  authorized origin. Hosts that are, or resolve to, link-local, metadata, multicast or unspecified
  addresses are always rejected. The benchmark's state endpoint is blocked for agents.
- Every browser input goes through one executor that validates a typed action schema against the
  mode's policy. The keyboard agent cannot click, scroll, run scripts, focus programmatically or touch the DOM.
- GET is not assumed safe: crawl navigation and fetches to URLs matching a denylist (logout, delete, remove,
  unsubscribe, cancel, pay, …; `ACCESSPATH_CRAWL_DENY`) are aborted, and navigation is confined to the authorized
  origin and path prefix.
- The local API requires a random per-installation token on every `/api/*` route except health. The UI gets it in an
  HttpOnly SameSite=Strict cookie. Set `ACCESSPATH_API_AUTH=0` to turn this off for local scripting.
- Crawls run in read-only contexts that abort every POST/PUT/PATCH/DELETE. Values typed by agents
  are synthetic; emails outside the reserved `.test` domain are rewritten to `example.test`, and
  card-like numbers, URLs and markup are rejected.
- Model output is parsed as JSON and validated. Repairs are chosen from a fixed catalog of reviewed
  JavaScript transforms, and the model supplies only selectors and labels, which are embedded as
  JSON data. Page text sent to the model is delimited as untrusted.
- The API key is read from the environment at call time. It is not stored in settings, logs,
  errors, results or the UI, and `.env` is git-ignored. `/api/config` reports only whether AI is configured.
- Spending limits: every exploration has a cap (the request's, or `ACCESSPATH_DEFAULT_EXPLORATION_USD`, default
  $0.25); `ACCESSPATH_LLM_MAX_USD` caps the whole process. The account limit itself is set at the provider.
- Source repairs are applied only to a temporary copy of the page source, never to the original files.

## Documentation

| File | Contents |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Components, data flow, the AI/deterministic boundary, security controls |
| [BENCHMARK.md](BENCHMARK.md) | Both benchmarks: construction, splits, ground truth, scoring, how to reproduce |
| [RESULTS.md](RESULTS.md) | All measured numbers, including failures and held-out results |
| [LIMITATIONS.md](LIMITATIONS.md) | What AccessPath cannot do and where it is known to fail |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Chronology, freezes, decisions, which cases were seen during development |
| [AI_USAGE.md](AI_USAGE.md) | AI inside the product, cost controls, and AI used to build it |
| [BENCHMARK_AUTHORING.md](BENCHMARK_AUTHORING.md) | The interface for writing independent held-out portals |
| `accesspath-plan.md`, `accesspath-phase2-ai-plan.md`, `accesspath-phase3-plan.md` | The build plans that were followed, with execution logs |
| `docs/screenshots/` | UI screenshots from a development-data exploration |

## Licence

MIT ([LICENSE](LICENSE)). Bundled axe-core is MPL-2.0; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
