# AccessPath Product UI: Implementation Plan
> Status: in progress (Checkpoint 1: context summary, waiting for confirmation)

## Work item
Build a full, usable AccessPath UI:
- **Input:** a local repo, a website URL, or both.
- **Scan:** the existing keyboard-accessibility engine runs on it. Local Playwright is the default; Notte is an optional engine with its CAPTCHA solver, proxies, ad blocking, recording and logging off.
- **Bot checks:** when one appears, the scan pauses for a human hand-off in a visible browser window. Nothing is solved automatically.
- **Results:** findings stream in as they are found, and the app produces fixes: source diffs when a repo is given, snippets otherwise.
- **Feel:** smooth, easy, with good animations, and not generic "AI-looking".

User decisions (2026-12-13):
- bot checks are handled by hand-off only;
- Notte is added as an option;
- input can be a repo, a URL, or both;
- stop chasing 100% and drop live11.

## Context Summary (Checkpoint 1)

### 1. Repos & services affected
One repo, `GenHacks` (local, owner: the user). The BitoAIArchitect index failed to connect (HTTP 500), so everything below comes from reading files.

| Area | Path | Degree of change |
|---|---|---|
| API (FastAPI, SSE) | `backend/accesspath/api/app.py` | extend: a scan endpoint, a hand-off endpoint, an origin-authorization endpoint (L1–L5) |
| Exploration pipeline | `backend/accesspath/explore/pipeline.py` | extend: a "quick scan" mode (crawl and keyboard flow graph, no LLM) and fixes for graph findings (L6–L8) |
| Repairs | `backend/accesspath/repair/{sandbox,source,transforms}.py` | reuse: the transform catalog and source edits; extend source mapping to a repo the user gives (L9–L11) |
| Browser session | `backend/accesspath/browser/session.py`, `browser/botwall.py` | extend: a per-scan provider, a headed hand-off, carrying cookies into the later contexts (L12–L16) |
| Notte adapter | branch `notte-adapter` (commit 924cd4c) | port onto `phase9`, made per scan instead of process-wide (L17) |
| Frontend | `frontend/src/**` (React 18, Vite, no UI or animation library) | rebuild as the product UI; the old pages stay as "Lab" (L18–L20) |

### 2. Key dependencies
- Playwright/Chromium.
- OpenRouter: used only by the deep scan; the quick scan uses no LLM.
- SQLite store (`backend/accesspath/storage.py`).
- `sse_starlette` for the event stream.
- The Notte SDK, on the branch only.

### 3. Closest existing analogue
The **exploration flow**:
- `POST /api/explorations` starts it;
- `ExplorationPipeline.run()` runs it;
- `GET /api/explorations/{eid}/events` streams it as SSE;
- the `ExplorePage`/`ExplorationPage` pages show it.

It already gives:
- progress by phase;
- results for each workflow;
- an overlay repair verified by a retest;
- source repair for mapped local static sites;
- regression tests.

The new product UI extends this flow rather than building a new one (L1–L4, L6, L18).

### 4. Adjacent areas potentially affected (default: follow-on)
- `Configure` / `Run` / `Runs` / `Benchmark` pages (the single differential test and benchmark views): **kept as-is, moved under a "Lab" menu.** In scope: only the menu move.
- `bench/dev_real.py`, `bench/live_harness.py`: not touched.
- The CLI (`accesspath.cli serve`): only gains new optional flags, if any.

### 5. Domain constraints & invariants
- ✅ Only authorized origins can be scanned: `validate_target_url` rejects any origin not in `ACCESSPATH_AUTHORIZED_ORIGINS` (L12). The UI must keep this, as an explicit "I own or am authorized to test this site" step, not bypass it.
- ✅ The crawl is read-only: state-changing requests are blocked (`isolated_context(read_only=...)`, L14).
- ✅ Bot challenges are never solved or bypassed by the tool (`botwall.py` docstring, L15). The hand-off keeps this: a person solves the challenge.
- ✅ Notte sessions always run with proxies, solve_captchas, block_ads, recording and logging off (commit 924cd4c message, L17).
- ✅ Model output never becomes code. Repairs are structured edits from a closed set and reviewed script templates (`source.py` docstring, L9).
- ✅ API auth uses a token (header or cookie) on `/api/*`, plus a DNS-rebinding host guard (L5).
- ⚠️ Graph-verdict findings (the "kfg" results that make up the 65/69) are **never repaired**: the pipeline skips them (L7). Fixes for them are new work.
- ⚠️ Source repair only maps `.html` files under configured roots (L10). A React/Vue/Svelte repo cannot be patched this way; fixes for those must be advisory diffs or located by search.
- ❓ A cleared bot check may not carry into the scan's later contexts. Every run opens a fresh browser context (L14). Cloudflare ties clearance to the visitor or device, and community sources add the IP and user agent (E1). The headless and headed Chromium user agents differ, so the hand-off may need the whole scan to run headed. This needs a dry run.

### 6. External insights
- **Cloudflare clearance (E1):** tied to the visitor/device; reported as tied to IP and user agent; expires after 30 minutes of inactivity. Reuse only works from the same browser identity. Design consequence: after a hand-off, run the rest of that scan in the same headed browser identity, and re-prompt if the challenge returns.
- **Motion for React (E2):** `MotionConfig reducedMotion="user"` turns off transform and layout animations for people who prefer reduced motion, and keeps opacity fades. This gives "good animations" without failing the product's own accessibility standard. Bundle size was not established (search gave nothing). Alternative: CSS transitions and the View Transitions API with no dependency.

### 7. Landmines
- **iCloud eviction:** the Desktop repo is evicted, so reads and git commands stall. Builds and runs use the mirror `/Users/nirvaangoel/accesspath-run`, and the frontend build must run where `node_modules` is materialized.
- **Uncommitted engine work** on `phase9`: the it15 fixes (crawler.py, kfg.py, dev_real.py, test_phase9.py, clickaway.html). Commit these before any UI work.
- **One exploration at a time** (`explore_sem = asyncio.Semaphore(1)`, L4). A hand-off that waits on a person blocks the queue, so it needs a timeout.
- **Notte provider is process-wide** (`get_settings().browser_provider`, L17). A per-scan toggle needs the provider passed down or held in a contextvar.

### 8. Ceremony level
**Medium.** One repo and one team, but four workstreams (API/scan modes, hand-off and providers, fixes for graph findings, frontend) and one security-sensitive surface (scanning arbitrary authorized URLs, a headed browser).

### Questions for you (Checkpoint 1)
1. **"Repo only" with no URL:** scanning needs a running page. Proposal:
   - a repo with static HTML (an `index.html` or a built `dist/`/`build/` folder) is served locally and scanned;
   - otherwise the app asks for the URL where the repo runs (e.g. `localhost:3000`) and doesn't try to install or start the project.

   OK?
2. **Scan depth:** a free **Quick scan** (crawl and keyboard graph, deterministic, the 65/69 engine) as the default, plus an optional **Deep scan** (AI workflows, repairs verified by retest, costs OpenRouter credit up to a cap you set). OK?

## Checkpoint 1 decisions (user, 2026-12-13)
- **Any site** can go in, "like Amazon".
  - The app **maps the site as a graph that keeps growing as the scan goes** (live, not a static picture at the end).
  - The authorization step stays, as an "I'm allowed to test this site" confirmation in the UI (L12).
  - The scan stays read-only and respects robots.txt.
- **Repos in any language:** "It should work for HTML, JavaScript, CSS, whatever, because AI should be able to read anything."
  - Fixes are proposed for any file type.
  - A fix is labelled *verified* only when a retest proves it (static HTML today). Everything else is labelled *suggested*.
- **Not a shipped product.** Make it as good as possible. Quick scan and Deep scan are both in.
- **Notte:** not on in this branch today (L25). It becomes a per-scan toggle.
- **Benchmark against other tools:** axe-core (the Lighthouse engine), IBM Equal Access and HTML_CodeSniffer (the Pa11y engine), on the same 22 barrier and 13 clean dev sites and the same key. Harness: `backend/accesspath/bench/compare_tools.py`. The result goes in the plan's results section once the run finishes.

## Phase 3: Implementation approaches

### A. Extend the exploration flow into the product (recommended)
- **Philosophy:** one engine, one event stream. The new UI is a new set of pages on the same React app and the same `/api/explorations` flow (L1–L3, L18, L19).
- **Sketch:**
  ```
  [Scan page] --POST /api/explorations {url?, repo?, mode, provider}--> [ExplorationPipeline]
       ^                                                                 | crawl_state / crawl_edge (L22, L23)
       |<--------------- SSE /events (graph grows, findings, fixes) -----| bot wall -> "handoff" event
  [Hand-off banner] --POST /api/explorations/{id}/handoff/done-->  resume in the same headed browser
  ```
- **Key changes:**
  - API: `mode` (quick or deep), `provider` (local or notte), `repo` (local path), and the origin-authorization step on `ExploreRequest`.
  - A hand-off endpoint and event.
  - Pipeline: a quick mode (crawl and graph verdicts only, as `bench/dev_real.py` runs it, L21), fixes for graph findings (closing the gap at L7), and a repo locator for any file type.
  - Port the Notte adapter (L17) as per-scan.
  - Frontend: a new shell, a scan page with a live graph, findings and a fix viewer. The old pages move under "Lab".
- **Strengths:** reuses the guarded browser, SSE, store, cost ledger, repairs and regression tests. The quick scan is exactly the engine that scored 65/69.
- **Risks:** the exploration code is large (pipeline.py is 1,319 lines) and holds one global semaphore (L4). The hand-off has to work inside it.
- **Effort:** Traditional 8–10 dev-days; Agentic 2–3 days.

### B. A separate new front end and a thin new scan service
- **Philosophy:** a clean-slate app (its own Vite project) and a new `/api/scans` service that calls the crawler directly.
- **Strengths:** no legacy pages or types to work around. The design has full freedom.
- **Risks:** it duplicates the run manager, events, store and cost ledger, and two scan paths drift apart. No benefit the user asked for.
- **Effort:** Traditional 12–15 dev-days; Agentic 3–4 days.
- **Not chosen:** everything it would rebuild already exists (L1–L5).

### C. Always-headed scans (a variant of A, considered for the hand-off)
- **Philosophy:** every scan runs in a visible browser window, so a bot check can always be solved on the spot.
- **Trade-off:** the simplest hand-off, but every scan opens windows and is slower. Mouse or focus changes in the window could disturb the keyboard checks.
- **Not chosen as the default.** Used instead *after* a hand-off: once a person clears a check, the rest of that scan stays in the headed identity they cleared (E1).

### Sub-decisions inside A
| Decision | Options | Recommendation |
|---|---|---|
| Live graph rendering | (1) extend `AccessGraph` (static column layout, L24); (2) d3-force on SVG; (3) React Flow | **(2) d3-force on SVG.** Nodes fade and settle in as `crawl_state` and `crawl_edge` arrive, with a cap of about 400 drawn nodes (beyond that, cluster by page). Small dependency, full control of the look. React Flow is heavier and looks generic. |
| Animation | Motion (E2) vs CSS and View Transitions | **Motion** with `reducedMotion="user"` for layout and presence animation. CSS for small hover and press states. |
| Fixes for graph findings | (1) deterministic from the transform catalog (L11); (2) AI-written | **(1) first:** retag to `<button>`, add a key handler, open-on-focus, verified by rerunning the keyboard check with the overlay. **(2)** only in Deep scan, for what the catalog can't express. |
| Repo fixes, any language | (1) structured edits on HTML only (today, L10); (2) AI-located diffs for any file | **Both.** HTML keeps structured edits verified by retest (L9). Other files get diffs from search-located source (by id, class and text), shown as *suggested*, never executed. |

## Appendix A: Evidence Ledger
| # | Fact established | Source (`path:line` + exact text, or question asked + excerpt returned) | Confirmed by |
|---|---|---|---|
| L1 | Explorations are started over REST | `backend/accesspath/api/app.py:326` `@app.post("/api/explorations", status_code=201)` | files |
| L2 | Progress streams as SSE | `app.py:361` `@app.get("/api/explorations/{eid}/events")`, `app.py:375` `return EventSourceResponse(gen(), ping=15)` | files |
| L3 | Exploration request fields | `app.py:67-73` `class ExploreRequest ... start_url ... max_states ... repair: bool = True ... max_usd` | files |
| L4 | One exploration runs at a time | `app.py:225` `explore_sem = asyncio.Semaphore(1)` | files |
| L5 | API token auth and host guard | `app.py:146` `if settings.api_auth and path.startswith("/api/") and path != "/api/health":`; `app.py:143` `if hostname not in allowed_hosts:` | files |
| L6 | The pipeline adds graph verdicts as results | `backend/accesspath/explore/pipeline.py:1214` `for r in await kfg.graph_verdicts(self.crawler):` | files |
| L7 | Graph-verdict findings are skipped by repair | `pipeline.py:1245` `if not r["confirmed"] or "kfg" in r or self.cancel.cancelled:` | files |
| L8 | Workflow discovery calls the LLM client | `pipeline.py:1124` `workflows, rejected = await discover_workflows(self.client, graph, ...` | files |
| L9 | Source repairs are structured edits on a temporary copy, served and retested | `backend/accesspath/repair/source.py:1-20` docstring: "The model proposes STRUCTURED edits from a closed set ... applied to an ISOLATED TEMPORARY COPY ... served by a temporary local server" | files |
| L10 | Source mapping covers configured roots and `.html` files only | `source.py:145` `for item in os.environ.get("ACCESSPATH_SOURCE_ROOTS", "").split(";"):`; `source.py:166` `... and resolved.suffix == ".html":` | files |
| L11 | Overlay repairs are injected into fresh contexts; the site is never modified | `backend/accesspath/repair/sandbox.py` docstring: "The overlay is injected only into fresh isolated contexts; the site is never modified." | files |
| L12 | Targets must be authorized origins | `backend/accesspath/browser/session.py:89-92` `if origin not in authorized_origins(): raise UnsafeURL(... "add it to ACCESSPATH_AUTHORIZED_ORIGINS only if you own or are authorised to test it")` | files |
| L13 | Headless comes from config | `session.py:424` `headless=get_settings().headless,`; `backend/accesspath/config.py:75` `headless: bool = field(default_factory=lambda: _env_bool("ACCESSPATH_HEADLESS", True))` | files |
| L14 | Each run opens a fresh context with a network guard; read-only mode exists | `session.py:439-447` `async def isolated_context(self, allowed_origins, allowed_path_prefix=None, *, read_only=False, init_scripts=None)` "Fresh context with the network guard. read_only: every state-changing request ... is aborted" | files |
| L15 | Bot challenges are detected and never solved | `backend/accesspath/browser/botwall.py:1-8` "The challenge is never solved or bypassed."; `botwall.py:27` `def bot_challenge(title, text, status=None)` | files |
| L16 | Where bot_challenge is called | `grep -rn bot_challenge backend/accesspath` → `orchestrator.py:142,145,380,386`, `bench/live_harness.py:161,168`; not found in `explore/crawler.py` (searched under the same name the grep found elsewhere) | files |
| L17 | The Notte adapter is on a branch and process-wide | commit `924cd4c` adds `backend/accesspath/browser/notte.py` and changes `session.py`: `if get_settings().browser_provider != "local":`; message: "proxies, CAPTCHA solving, ad blocking, recording and logging off" | files (git) |
| L18 | Frontend routes and pages | `frontend/src/App.tsx` `parseHash`: routes `explore`, `exploration`, `configure`, `runs`, `run`, `benchmark` | files |
| L19 | The API client already wraps explorations | `frontend/src/api.ts` `startExploration: (body: { start_url ... repair ... max_usd })` and `cancelExploration` | files |
| L20 | Frontend dependencies: React only; plain CSS tokens | `frontend/package.json` `"dependencies": {"react": "18.3.1", "react-dom": "18.3.1"}`; `frontend/src/styles.css:1-16` `:root { --bg: #f7f7f5; ...` | files |
| L21 | The dev benchmark (crawl and graph verdicts) scores 65/69 with 13 clean sites at 0 | `/private/tmp/claude-501/s/661368763829/scratchpad/p17/it15/SCORE.txt` "TOTAL recall 65/69"; after this session's fixes, bstackdemo is 6/6 (`p18/q1/SCORE.txt`) | files |
| L22 | The crawler streams each new state | `backend/accesspath/explore/crawler.py:1437` `await self._emit("crawl_state", {"id": sid, "url": node.url, "title": node.title, "depth": depth,` | files |
| L23 | The crawler streams each new edge | `crawler.py:2402` `await self._emit("crawl_edge", edge.model_dump())` | files |
| L24 | Today's graph is a static layout by column | `frontend/src/components/AccessGraph.tsx` `/** Column = crawl depth, row = discovery order within that depth. Deterministic, no layout library. */ export function layoutGraph(graph: Graph)` | files |
| L25 | Notte is not on in the working branch | `ls backend/accesspath/browser/notte.py` → "No such file or directory" on `phase9`; `.env` holds a `NOTTE_API_KEY=` line and no `ACCESSPATH_BROWSER_PROVIDER=` line (values not read) | files |
| E1 | Cloudflare clearance is tied to the visitor/device; reported as tied to IP and UA; 30-minute inactivity expiry | web: developers.cloudflare.com/cloudflare-challenges/concepts/clearance; developers.cloudflare.com/fundamentals/reference/policies-compliances/cloudflare-cookies; pypi.org/project/cf_clearance | research answer |
| E2 | Motion's `MotionConfig reducedMotion="user"` turns off transform/layout animation for reduced-motion users | web: motion.dev/docs/react-accessibility; motion.dev/docs/react-motion-config | research answer |
