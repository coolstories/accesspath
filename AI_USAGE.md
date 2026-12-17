# AI usage

This file covers two separate things: AI inside AccessPath (a product feature), and AI used to
build AccessPath.

## 1. AI inside AccessPath

### Model and provider

- Default: `deepseek/deepseek-v4.1-flash-1017` through OpenRouter ($0.02 / $0.20 per million
  input/output tokens at the time of the runs). The user chose a cheap OpenRouter model and set
  the spending limit on their OpenRouter account.
- Configurable: `ACCESSPATH_LLM_PROVIDER` (`openrouter`, `anthropic`, `ollama`,
  `openai-compatible`), `ACCESSPATH_LLM_MODEL`, `ACCESSPATH_LLM_BASE_URL`.
- Request settings: `temperature` 0, `response_format: json_object`, `usage.include` (so the
  provider reports the cost), and hidden reasoning **off** (`ACCESSPATH_LLM_REASONING=1` turns it on).
- Site exploration requires a configured provider. `POST /api/explorations` returns 400 without
  one, and the UI says so. The single-scenario test and both Phase 1 planners work without AI.

### What the model does

| Purpose | Input | Output (validated) | Can it create a finding? |
|---|---|---|---|
| `discover` | Compact observation of one page state: numbered controls, headings, 700 chars of text; ≤2,500 chars, delimited as untrusted | Up to 2 workflows: name, goal, steps (fixed action vocabulary), synthetic values | No. A workflow is only a test plan, and it is rejected unless every target exists and the action fits the control |
| `investigate` | Plan, failed step, failure kind, controls perceivable at the failure point | Diagnosis (`plan_error` / `agent_or_page_limitation` / `unclear`) and optionally a corrected plan | No. A corrected plan is re-run for both agents, and the deterministic analyzer decides |
| `route` | The blocked workflow and the other discovered workflows | The id of a workflow with the same goal, or null | No. The alternative is executed, and preserved/lost values and cost are computed deterministically |
| `repair` | Finding, element evidence (outer HTML, listeners, trap region), earlier failed attempts | A transform name from a fixed catalog, a selector, whitelisted labels, rationale, suggested source change | No. "Verified" requires a re-run with no barrier, `verified_fix`, and a clean regression sweep |
| `discover_retry` (Phase 3) | The same observation plus the reasons the first answer was rejected | Corrected workflows | No. Sent only when every proposal for a state named a missing control |
| `perceive` (Phase 3, vision) | A set-of-marks screenshot of one state (synthetic local page) and the marked controls that have no derivable name | A short visible label per mark | No. Used only as `visual_label` for targeting, never as an accessible name |
| `operate` (Phase 4) | One turn of a live rehearsal: the task goal, numbered controls with state, page text, what the last action changed, and the failure of the last action; a set-of-marks screenshot when there are unnamed controls, after a failure, or on request. All page-derived text is delimited as untrusted | One tool call from a fixed set (click, click_point, hover, fill, select, check, set_slider, drag, press, scroll, look, done, give_up) with a control number and arguments | No. Each call is validated and compiled to a `TaskStep`, then executed by the standard agent through the interaction policy. Completion needs a verifier-observed submission. The compiled plan is then run by both deterministic agents, and the analyzer decides |
| `source_repair` (Phase 3) | The repair evidence and the page's source file name | Structured edits from a closed set of operations (attribute set/remove from an allow-list, retag to `button`/`a`, key activation, open on focus) | No. The edits are applied to a temporary copy and verified by re-running both agents and a regression sweep; behavioural edits use reviewed templates |

The following never involve a model: crawling and effect probes, the Tab sweeps, both agents' actions, option-coverage
variants, outcome verification, the differential verdict, repeat confirmation, coverage and confidence, impact, effort,
cost extraction and regression-test generation.

### Guarantees and controls

- **No model-generated code is executed.** Repair transforms are reviewed JavaScript in
  `repair/transforms.py`. The model's selector and labels are validated and embedded as a JSON
  constant (`json.dumps`, ASCII-only). A test confirms that a quote-breaking selector cannot escape it.
- **Website content is untrusted.** Observations are wrapped in `<untrusted_page_observation>`
  delimiters, prompts tell the model to ignore instructions in them, and every reply is validated.
  A prompt-injection test (`tests/test_discover.py`) checks that an injected instruction yields only
  validated output.
- **Synthetic data only.** Values with URLs or markup, and card-like (Luhn-valid) numbers, are
  rejected. Emails outside `.test` are rewritten to `example.test`.
- **Cost tracking.** Every call records purpose, model, input/output tokens, provider-reported USD,
  latency, cache hit and error in a ledger. Totals are shown live in the UI, stored with each
  exploration and aggregated by the benchmark.
- **Cost limits.** `ACCESSPATH_LLM_MAX_USD` (process-wide) and a per-exploration limit in the UI/API
  (`max_usd`) stop model calls with `BudgetExceeded` once reached. The account limit is enforced
  by the provider.
- **Cost minimization.**
  - The crawl and traversal are deterministic.
  - Discovery runs only on states with form fields.
  - Each rehearsal is capped at 30 model calls, 24 actions and 150 s. Screenshots are sent only for unnamed controls,
    after a failure, or on request.
  - Observations are compact.
  - Responses are cached in SQLite, keyed on model and prompt.
  - Investigation runs only for inconclusive runs, alternatives and repairs only for confirmed barriers.
  - There is at most one JSON-repair retry.
- **The key** is read from the environment at call time. It is never stored in settings, never
  logged, and never included in error messages (tested with a fake key). The UI and `/api/config`
  only say whether AI is ready.

### Measured usage

From RESULTS.md, all provider-reported:

| Run | Explorations | Calls | Tokens in / out | Cost |
|---|---|---|---|---|
| Dev exploration benchmark | 9 | 69 | 51,082 / 8,321 | $0.00922 |
| Held-out exploration benchmark | 9 | 59 | 41,155 / 8,639 | $0.00746 |

Development trials (discovery probes, single explorations and the live client test) cost a few
more cents in total. The development process did not keep a ledger of them across processes, so
no exact figure is claimed.

## 2. AI used to build AccessPath

AccessPath was built with Claude Code (Anthropic's Claude Opus 5.5) acting as the engineer, from
the user's specification (`build.txt`) and their follow-up instructions. The user decided:
- the scope;
- the requirement that AI be a core component in Phase 2;
- the provider and model;
- that a written build plan be produced and followed for Phase 2.

Claude Code wrote the plans (`accesspath-plan.md`, `accesspath-phase2-ai-plan.md`), the code, the
benchmark pages and labels, the tests and these documents, and ran every benchmark reported here.

Steps taken to keep this honest:
- Labels for both held-out sets were written before those sets were run, from how the pages are
  built, and validated by independent scripted oracles.
- Code was frozen and committed before each held-out set was authored. Held-out results are
  reported as first measured, and later analysis is labelled as such.
- Failures, inconclusive runs and unverified repairs are reported, not filtered.
- Because the same AI system built both the tool and its benchmarks, the benchmarks can share
  blind spots with the tool. The held-out portals were written to include patterns not seen in
  development, and AccessPath did badly on several of them (RESULTS.md §1.2).
