"""FastAPI application: REST + Server-Sent Events, and the built frontend."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sse_starlette.sse import EventSourceResponse

from accesspath import __version__
from accesspath import live as live_view
from accesspath.analysis.retest import compare
from accesspath.bench.scenarios import load_ground_truth, load_scenarios
from accesspath.browser.executor import CancelToken
from accesspath.browser.policy import KEYBOARD_ONLY_POLICY, STANDARD_POLICY
from urllib.parse import urlsplit

from accesspath.browser.session import UnsafeURL, get_browser_manager, origin_of, resolve_is_safe, validate_target_url
from accesspath.config import FRONTEND_DIST, ROOT_DIR, WEB_DIST, get_settings
from accesspath.events import RunEvents
from accesspath.models import CompletionCondition, DifferentialReport, TaskDefinition, TaskStep
from accesspath.orchestrator import new_run_id, run_differential
from accesspath.planner.deterministic import PlanError, parse_plan
from accesspath.storage import Store

_RUN_ID = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9a-f]{6}$")
_FILE = re.compile(r"^(standard|keyboard)-\d{3}\.png$")


class CustomTarget(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_url: str = Field(max_length=2000)
    objective: str = Field(min_length=1, max_length=1000)
    instructions: str | None = Field(default=None, max_length=5000)
    steps: list[TaskStep] | None = None
    text_present: str | None = Field(default=None, max_length=300)
    url_pattern: str | None = Field(default=None, max_length=300)
    planner: Literal["deterministic", "ai"] = "deterministic"


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: str | None = None
    variant: str | None = None
    custom: CustomTarget | None = None
    screenshots: Literal["steps", "failures", "none"] = "steps"


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_url: str = Field(max_length=2000)
    objective: str = Field(min_length=1, max_length=1000)
    instructions: str | None = Field(default=None, max_length=5000)
    planner: Literal["deterministic", "ai"] = "deterministic"


class ReviewRequest(BaseModel):
    """A person's check of one review item (a faint focus indicator, an inconclusive result, a focus-order flag, a part
    of keyboard access AccessPath does not test). It never changes the engine's results."""
    model_config = ConfigDict(extra="forbid")
    verdict: Literal["passes", "fails", "skip"] | None = None
    note: str = Field(default="", max_length=1000)
    label: str = Field(default="", max_length=300)


class ExploreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_url: str = Field(default="", max_length=2000)
    max_states: int = Field(default=40, ge=1, le=40)
    max_workflows: int = Field(default=20, ge=1, le=20)
    repair: bool = True
    max_usd: float | None = Field(default=None, ge=0, le=50)
    # Product scan: quick (crawl + keyboard graph, deterministic) or deep (+ AI workflows and repairs); the browser
    # engine; a repository (GitHub clone or upload) to scan and/or locate fixes in; and the person's confirmation that
    # they own the site or are allowed to test it (adds its origin to the authorised list).
    mode: Literal["quick", "deep"] = "deep"
    # Standard = the deep pipeline with smaller ceilings and no repairs (the product UI's middle depth).
    depth: Literal["quick", "standard", "deep"] | None = None
    crawl_time_s: float | None = Field(default=None, ge=30, le=1800)
    provider: Literal["local", "notte"] = "local"
    repo_id: str | None = Field(default=None, max_length=40)
    authorized: bool = False


class PinRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    page: str | None = Field(default=None, max_length=20)


class GithubRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(max_length=300)


class RunManager:
    def __init__(self, store: Store, max_concurrent: int = 2) -> None:
        self.store = store
        self.events: dict[str, RunEvents] = {}
        self.cancels: dict[str, CancelToken] = {}
        self.tasks: dict[str, asyncio.Task[Any]] = {}
        self._sem = asyncio.Semaphore(max_concurrent)

    def start(self, run_id: str, coro_factory: Any) -> None:
        events = self.events.setdefault(run_id, RunEvents())
        cancel = self.cancels.setdefault(run_id, CancelToken())

        async def runner() -> None:
            async with self._sem:
                if cancel.cancelled:
                    self.store.update(run_id, status="cancelled", finished_at=time.time())
                    events.close()
                    return
                self.store.update(run_id, status="running")
                await events.publish("status", {"status": "running"})
                try:
                    result = await coro_factory(events.publish, cancel)
                    self.store.update(run_id, **result, finished_at=time.time())
                    await events.publish("status", {"status": result.get("status", "finished"), "verdict": result.get("verdict")})
                except Exception as exc:  # report, never hide
                    self.store.update(run_id, status="error", error=f"{exc.__class__.__name__}: {str(exc)[:300]}",
                                      finished_at=time.time())
                    await events.publish("status", {"status": "error", "error": str(exc)[:300]})
                finally:
                    events.close()

        self.tasks[run_id] = asyncio.create_task(runner())


def _report_fields(report: DifferentialReport) -> dict[str, Any]:
    status = "cancelled" if report.verdict == "cancelled" else "finished"
    return {"status": status, "verdict": report.verdict, "report_json": report.model_dump_json()}


KEEP_AWAKE_S = 300


async def _keep_awake() -> None:
    """While an audit runs on a free Render instance, request this service's own public health URL every 5 minutes.
    Render spins a free web service down after 15 minutes without inbound traffic, and running work does not count:
    an audit nobody is watching was cut off mid-test (mars, 2026-12-21). Only the public /api/health URL Render sets in
    RENDER_EXTERNAL_URL is requested (no credentials); elsewhere this does nothing."""
    base = (os.environ.get("RENDER_EXTERNAL_URL") or "").rstrip("/")
    if not base.startswith("https://"):
        return
    import httpx

    async with httpx.AsyncClient(timeout=30) as client:
        while True:
            await asyncio.sleep(KEEP_AWAKE_S)
            try:
                await client.get(f"{base}/api/health")
            except httpx.HTTPError as exc:
                logging.getLogger("accesspath").warning("keep-awake request failed: %s", exc.__class__.__name__)


SCHEDULER_S = 60.0


def create_app(start_bench: bool = False, store: Store | None = None, cloud_sync: Any = None,
               clock: Any = None) -> FastAPI:
    """`clock` (seconds since the epoch, default time.time) dates the cloud deployment's daily limits and its queue of
    audits waiting for the next day; tests pass their own."""
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        server = None
        if start_bench:
            from accesspath.bench.server import BenchServer

            server = BenchServer(settings.bench_host, settings.bench_port).start()
        if sync is not None:
            sync.start()
        scheduler = asyncio.create_task(_scheduler_loop()) if settings.cloud else None
        try:
            yield
        finally:
            if scheduler is not None:
                scheduler.cancel()
            if sync is not None:
                await sync.stop()
            await get_browser_manager().close()
            if server is not None:
                server.stop()

    app = FastAPI(title="AccessPath", version=__version__, lifespan=lifespan)
    app.state.clock = clock or time.time
    sync = None
    if settings.cloud:
        # Public deployment: the free host's disk starts empty, so the stored results are read back before the
        # database opens (cloudsync.py); an audit a restart cut short is then recorded as interrupted.
        from accesspath import cloud as cloud_guard
        from accesspath.cloudsync import CloudSync

        import logging

        lg = logging.getLogger("accesspath")
        if not lg.handlers:  # the deployment's log shows storage activity and refusals (never secrets or page text)
            h = logging.StreamHandler()
            h.setFormatter(logging.Formatter("%(levelname)s:     %(message)s"))
            lg.addHandler(h)
            lg.setLevel(logging.INFO)
        sync = cloud_sync or CloudSync(settings.data_dir, storage_mb=settings.cloud_storage_mb)
        if not sync.restored:
            sync.restore()
        if not settings.session_secret:
            settings.session_secret = cloud_guard.new_secret()  # sessions then last until the next restart
    app.state.sync = sync
    app.state.store = store or Store(settings.db_path)
    interrupted_msg = ("Interrupted: the server restarted (free cloud instances restart and sleep). The results "
                       "gathered before that are kept.")
    if sync is not None:
        sync.store = app.state.store
        if app.state.store.mark_interrupted(interrupted_msg):
            sync.request()

        def _late_restore() -> None:
            app.state.store.mark_interrupted(interrupted_msg)

        sync.on_restored = _late_restore
    app.state.api_token = api_token(settings)
    allowed_hosts = {"127.0.0.1", "localhost", "[::1]", settings.api_host.lower()} | {
        h.strip().lower() for h in os.environ.get("ACCESSPATH_ALLOWED_HOSTS", "").split(",") if h.strip()}
    own_hosts: set[str] = set()
    if settings.cloud and os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
        own_hosts.add(os.environ["RENDER_EXTERNAL_HOSTNAME"].strip().lower())
    allowed_hosts |= own_hosts
    own_hosts |= {h for h in allowed_hosts if "." in h and not h.startswith(("127.", "["))}
    login_limiter = None
    if settings.cloud:
        from accesspath import cloud as cloud_guard

        login_limiter = cloud_guard.LoginLimiter()

    def _visitor(request: Request) -> dict[str, Any]:
        """The cloud visitor this request comes from (set by the middleware): {"vid", "owner", "iph"}."""
        return getattr(request.state, "visitor", None) or {"vid": "", "owner": False, "iph": ""}

    def _session_cookie(resp: Any, vid: str, owner_code: str | None = None) -> None:
        from accesspath import cloud as cloud_guard

        # Lax, not Strict: the start-up page on another onrender.com site opens the app with a cross-site navigation,
        # which must carry the cookie (Strict would hand that visit a new visitor id). Cross-site POSTs never carry it.
        resp.set_cookie(cloud_guard.SESSION_COOKIE,
                        cloud_guard.make_session(settings.session_secret, vid, settings.session_days, owner_code),
                        max_age=int(settings.session_days * 86400), httponly=True, secure=True, samesite="lax", path="/")

    def _boot_cors(resp: Any) -> Any:
        # The boot page (another origin) polls /api/health while the server wakes. The answer holds nothing private,
        # so any origin may read it unless one is configured.
        resp.headers["Access-Control-Allow-Origin"] = settings.boot_origin or "*"
        if settings.boot_origin:
            resp.headers["Vary"] = "Origin"
        return resp

    @app.middleware("http")
    async def local_guard(request: Request, call_next: Any) -> Any:
        # DNS-rebinding guard: only requests addressed to this machine by a known host name.
        host = (request.headers.get("host") or "").lower()
        hostname = host.rsplit(":", 1)[0] if not host.endswith("]") else host
        if hostname not in allowed_hosts:
            return JSONResponse({"detail": "unknown host"}, status_code=421)
        path = request.url.path
        if settings.cloud:
            from accesspath import cloud as cloud_guard

            if cloud_guard.route_denied(request.method, path):
                return JSONResponse({"detail": "not available on this server"}, status_code=404)
            # Open access: every visitor has a signed session naming a random visitor id (a new one is handed out
            # here when the cookie is missing, expired or forged). With a keyed hash of the client address it is the
            # "person" the daily limits count (cloud.py); the address itself is never stored.
            sess = cloud_guard.read_session(settings.session_secret,
                                            request.cookies.get(cloud_guard.SESSION_COOKIE) or "", settings.owner_codes)
            fresh = sess is None
            if sess is None:
                sess = {"vid": cloud_guard.new_visitor_id(), "owner": False, "owner_code": ""}
            who = cloud_guard.client_address(request.headers, request.client.host if request.client else None)
            request.state.visitor = {"vid": sess["vid"], "owner": sess["owner"],
                                     "iph": cloud_guard.ip_hash(settings.session_secret, who)}
            resp = await call_next(request)
            if fresh and path != "/api/health" and not any(
                    c.startswith(cloud_guard.SESSION_COOKIE + "=") for c in resp.headers.getlist("set-cookie")):
                _session_cookie(resp, sess["vid"])
            # A public page: no framing by other sites, no MIME sniffing, no referrer leaking audit ids.
            resp.headers.setdefault("X-Frame-Options", "DENY")
            resp.headers.setdefault("X-Content-Type-Options", "nosniff")
            resp.headers.setdefault("Referrer-Policy", "same-origin")
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
            return resp
        if settings.api_auth and path.startswith("/api/") and path != "/api/health":
            supplied = request.headers.get("x-accesspath-token") or request.cookies.get(TOKEN_COOKIE) or ""
            auth = request.headers.get("authorization") or ""
            if auth.lower().startswith("bearer "):
                supplied = supplied or auth[7:].strip()
            if not supplied or not hmac.compare_digest(supplied, app.state.api_token):
                return JSONResponse({"detail": "authentication required"}, status_code=401)
        return await call_next(request)
    manager = RunManager(app.state.store)
    app.state.manager = manager

    # ------------------------------------------------------------------ helpers

    async def _check_url(url: str) -> None:
        try:
            validate_target_url(url)
        except UnsafeURL as exc:
            raise HTTPException(400, str(exc)) from exc
        host = urlsplit(url).hostname or ""
        if not await resolve_is_safe(host):
            raise HTTPException(400, f"host {host!r} does not resolve, or resolves to a forbidden address")

    def _get_run(run_id: str) -> dict[str, Any]:
        if not _RUN_ID.match(run_id):
            raise HTTPException(404, "run not found")
        run = app.state.store.get(run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        return run

    async def _perceivable(url: str) -> list[Any]:
        from accesspath.browser.observer import Observer

        async with get_browser_manager().isolated_context({origin_of(url)}) as (_, page, __):
            await page.goto(url, wait_until="load", timeout=15000)
            return await Observer(page).candidates()

    async def _plan(start_url: str, objective: str, instructions: str | None, planner: str) -> tuple[list[TaskStep], dict[str, Any]]:
        meta: dict[str, Any] = {"planner": planner}
        if planner == "deterministic":
            try:
                return parse_plan(instructions or objective), meta
            except PlanError as exc:
                raise HTTPException(422, f"{exc}. Write one instruction per line, e.g. fill \"Email\" with \"a@example.test\".") from exc
        from accesspath.llm.base import LLMError, get_provider
        from accesspath.planner.llm_planner import PlannerError, plan_with_llm

        try:
            provider = get_provider()
        except LLMError as exc:
            raise HTTPException(400, str(exc)) from exc
        if provider is None:
            raise HTTPException(400, "No LLM provider configured (ACCESSPATH_LLM_PROVIDER). Use the deterministic planner.")
        perceivable = await _perceivable(start_url)
        try:
            steps, rejected, result = await plan_with_llm(provider, instructions or objective, perceivable)
        except (PlannerError, LLMError) as exc:
            raise HTTPException(422, f"AI planner failed: {exc}") from exc
        meta.update({"provider": result.provider, "model": result.model, "input_tokens": result.input_tokens,
                     "output_tokens": result.output_tokens, "cost_usd": result.cost_usd, "rejected_steps": rejected})
        return steps, meta

    def _launch(run_id: str, task: TaskDefinition, *, variant: str | None, scenario_id: str | None,
                screenshots: str, execution_mode: str, extra_metrics: dict[str, Any] | None = None) -> None:
        async def go(publish: Any, cancel: CancelToken) -> dict[str, Any]:
            report = await run_differential(task, run_id=run_id, variant=variant, scenario_id=scenario_id,
                                            emit=publish, cancel=cancel, screenshots=screenshots,
                                            execution_mode=execution_mode)
            if extra_metrics:
                report.metrics.update(extra_metrics)
            return _report_fields(report)

        manager.start(run_id, go)

    # ------------------------------------------------------------------ explorations

    explore_events: dict[str, RunEvents] = {}
    explore_cancels: dict[str, CancelToken] = {}
    explore_tasks: dict[str, asyncio.Task[Any]] = {}
    explore_sem = asyncio.Semaphore(1)

    def _get_exploration(eid: str) -> dict[str, Any]:
        if not _RUN_ID.match(eid):
            raise HTTPException(404, "exploration not found")
        exp = app.state.store.get_exploration(eid)
        if exp is None:
            raise HTTPException(404, "exploration not found")
        return exp

    def _start_exploration(eid: str, req: ExploreRequest, client: Any, start_url: str, repo: Any = None) -> None:
        from accesspath.explore.pipeline import ExplorationPipeline, ExploreOptions

        store = app.state.store
        events = explore_events.setdefault(eid, RunEvents())
        cancel = explore_cancels.setdefault(eid, CancelToken())
        quick = req.mode == "quick" or req.depth == "quick"
        options = ExploreOptions(max_states=req.max_states, max_workflows=req.max_workflows, repair=req.repair,
                                 quick=quick)
        if quick:
            options.crawl_time_budget_s = 420.0
        else:
            options.screenshots = "steps"  # the product UI shows each agent's steps side by side
        if req.depth == "standard":
            options.max_states = min(options.max_states, 20)
            options.max_workflows = min(options.max_workflows, 8)
            # A confirmed barrier gets a repair verified on the live page (overlay + re-run), as in Deep; only the
            # repository source repair is left to Deep.
            options.source_repair = False
        if req.crawl_time_s is not None:
            options.crawl_time_budget_s = float(req.crawl_time_s)
        if settings.cloud:
            # Public server: no paid stronger-model fallback, no repository repair, a wall-clock limit (repairs never
            # start after it; the watchdog below stops the audit at it).
            options.escalation_model = ""
            options.source_repair = False
            options.finish_by = time.monotonic() + settings.cloud_audit_minutes * 60 - 60
        day = time.strftime("%Y-%m-%d", time.gmtime())

        def _cloud_progress(final: bool = False) -> None:
            if settings.cloud:
                store.record_usage(eid, day, client.ledger.spent_usd)
                if sync is not None:
                    sync.request(eid, urgent=final)

        async def save_run(report: DifferentialReport, parent: str, extra: dict[str, Any]) -> None:
            store.create_run(report.run_id, kind="workflow", task=report.task.model_dump(), execution_mode="ai",
                             scenario_id=None, variant=None, parent_id=parent, extra=extra)
            store.update(report.run_id, **_report_fields(report), finished_at=time.time())
            if sync is not None:
                sync.request(parent)  # a task's result and screenshots are kept as soon as it ends

        async def runner() -> None:
            live_view.LIVE_HUB.set(live_view.open_hub(eid))  # its live view (idle until someone watches)
            try:
                await run()
            finally:
                live_view.close_hub(eid)  # viewers get "end"; also when the audit is removed from the queue
                from accesspath.browser.session import close_remote_sessions

                await close_remote_sessions()  # reused remote browsers are billed until stopped

        async def run() -> None:
            from accesspath.browser.session import SCAN_PROVIDER
            from accesspath.scan.handoff import run_handoff

            SCAN_PROVIDER.set(req.provider)  # this scan's browser engine (every context it opens inherits it)
            pipeline = ExplorationPipeline(eid, start_url, client, options, cancel=cancel, save_run=save_run)
            pipeline.repo = repo
            pipeline.shots_dir = settings.artifacts_dir / f"x-{eid}"
            pipeline.forward_agent_events = True

            async def emit(kind: str, data: dict[str, Any]) -> None:
                await events.publish(kind, data)
                if kind == "phase":
                    partial = {k: v for k, v in pipeline.result.items()}
                    partial["cost"] = client.ledger.summary()
                    store.update_exploration(eid, phase=data["phase"], result=partial)
                    _cloud_progress()

            async def on_blocked(url: str, reason: str) -> bool:
                return await run_handoff(eid, url, reason, emit)

            pipeline._emit_fn = emit
            if not settings.cloud and settings.handoff:  # the hand-off needs a browser window on this machine
                pipeline.on_blocked = on_blocked
            client.on_call = pipeline.on_llm_call
            async with explore_sem:
                # A site on the internet is tested in live mode (robots.txt, the live network guard); the local
                # benchmark sites keep the closed guard.
                settings.live = origin_of(start_url) != origin_of(settings.bench_origin)
                if cancel.cancelled:
                    store.update_exploration(eid, status="cancelled", finished_at=time.time())
                    events.close()
                    return
                store.update_exploration(eid, status="running", phase="crawl")
                await events.publish("status", {"status": "running"})
                watchdog: asyncio.Task[Any] | None = None
                limit_hit = []
                if settings.cloud:
                    if options.finish_by is not None:
                        options.finish_by = time.monotonic() + settings.cloud_audit_minutes * 60 - 60

                    async def _limit() -> None:
                        await asyncio.sleep(settings.cloud_audit_minutes * 60)
                        limit_hit.append(True)
                        await events.publish("note", {"text": f"Stopping: this server's {settings.cloud_audit_minutes:g}"
                                                              "-minute limit per audit is reached."})
                        cancel.cancel()

                    watchdog = asyncio.create_task(_limit())
                    awake = asyncio.create_task(_keep_awake())
                try:
                    result = await pipeline.run()
                    status = "cancelled" if cancel.cancelled else "finished"
                    store.update_exploration(eid, status=status, phase="done", result=result, finished_at=time.time(),
                                             **({"error": _LIMIT_MSG} if limit_hit else {}))
                    await events.publish("status", {"status": status, "summary": result.get("summary")})
                except Exception as exc:  # report, never hide
                    partial = dict(pipeline.result)
                    partial["cost"] = client.ledger.summary()
                    if cancel.cancelled:  # stopped by the user (RunCancelled from a browser step): not an error
                        store.update_exploration(eid, status="cancelled", phase="done", result=partial,
                                                 finished_at=time.time(), **({"error": _LIMIT_MSG} if limit_hit else {}))
                        await events.publish("status", {"status": "cancelled"})
                        return
                    import traceback as _tb
                    logging.getLogger("accesspath").error("exploration %s failed", eid, exc_info=exc)
                    frames = _tb.extract_tb(exc.__traceback__)
                    where = next((f"{f.filename.rsplit('accesspath/', 1)[-1]}:{f.lineno}" for f in reversed(frames)
                                  if "accesspath/" in f.filename), "")
                    store.update_exploration(eid, status="error", error=f"{exc.__class__.__name__}: {str(exc)[:300]}"
                                             + (f" (at {where})" if where else ""), result=partial, finished_at=time.time())
                    await events.publish("status", {"status": "error", "error": str(exc)[:300]})
                finally:
                    if watchdog is not None:
                        watchdog.cancel()
                        awake.cancel()
                    events.close()
                    # The audit's event log, kept for recorded playback (website text inside is data).
                    try:
                        d = settings.artifacts_dir / f"x-{eid}"
                        d.mkdir(parents=True, exist_ok=True)
                        (d / "events.json").write_text(json.dumps(events.history, default=str))
                    except OSError:
                        pass
                    _cloud_progress(final=True)

        explore_tasks[eid] = asyncio.create_task(runner())

    app.state.start_exploration = _start_exploration  # tests put a stand-in runner here

    # ------------------------------------------------------------------ routes

    @app.get("/api/health")
    async def health() -> Any:
        if not settings.cloud:
            return {"ok": True, "version": __version__, "bench_origin": settings.bench_origin}
        # Public: says only whether the server is up (the boot page polls it) and whether stored results were read.
        body = {"ok": True, "version": __version__, "storage": bool(sync and sync.restored)}
        return _boot_cors(JSONResponse(body, headers={"Cache-Control": "no-store"}))

    # ------------------------------------------------------------------ cloud: daily limits and the next-day queue

    def _now() -> float:
        return float(app.state.clock())

    def _day(t: float | None = None) -> str:
        return time.strftime("%Y-%m-%d", time.gmtime(_now() if t is None else t))

    def _next_midnight(t: float | None = None) -> float:
        return (int(_now() if t is None else t) // 86400 + 1) * 86400.0  # Unix time: days are 86400 s, UTC

    def _hit_keys(day: str, vid: str, iph: str) -> tuple[str, str]:
        return f"caphit:person:{day}:v:{vid}", f"caphit:person:{day}:i:{iph}"

    def _hit_at(*keys: str) -> float | None:
        vals = []
        for k in keys:
            try:
                vals.append(float(app.state.store.kv_get(k) or ""))
            except ValueError:
                pass
        return min(vals) if vals else None

    def _budget(vid: str, iph: str, owner: bool, t: float | None = None) -> dict[str, Any]:
        """Today's (UTC) spend plus what running audits may still spend, for this person and for everyone but the
        owner. A person's figure is the larger of what their visitor id and their network have used: clearing cookies
        on the same network does not reset it, and two visitors on one network are not added together."""
        t = _now() if t is None else t
        store = app.state.store
        day = _day(t)
        per = settings.cloud_audit_usd
        active = store.active_audits()

        def held(rows: list[dict[str, Any]]) -> float:  # an admitted audit may spend its whole cap
            return sum(max(0.0, per - float(r["llm_usd"] or 0)) for r in rows)

        used = store.usage_on(day)
        g_total = used["llm_usd"] + held([r for r in active if not r["owner"]])
        spend = store.person_spend(day, vid, iph)
        mine = [r for r in active if not r["owner"]]
        by_vid = spend["vid"] + held([r for r in mine if r["vid"] == vid])
        by_iph = spend["iph"] + held([r for r in mine if r["iph"] == iph])
        counts = store.person_counts(vid, iph, t - 3600)
        eps = 1e-9
        person_ok = owner or max(by_vid, by_iph) + per <= settings.cloud_person_daily_usd + eps
        global_ok = owner or (g_total + per <= settings.cloud_daily_usd + eps
                              and used["audits"] < settings.cloud_daily_audits)
        return {"day": day, "owner": owner, "person_used": max(spend["vid"], spend["iph"]),
                "person_total": max(by_vid, by_iph), "person_ok": person_ok,
                "global_used": used["llm_usd"], "global_total": g_total, "global_audits": used["audits"],
                "global_ok": global_ok,
                "scheduled": max(counts["vid"]["scheduled"], counts["iph"]["scheduled"]),
                "recent": max(counts["vid"]["recent"], counts["iph"]["recent"])}

    def _note_hits(vid: str, iph: str, b: dict[str, Any], t: float | None = None) -> None:
        """The first moment today a person (and everyone together) could not start another audit: their spend plus
        what their admitted audits may still spend left less than one audit's cap. Kept in kv, so it survives restarts
        with the database snapshot."""
        if b["owner"]:
            return
        t = _now() if t is None else t
        store = app.state.store
        stamp = f"{t:.3f}"
        if not b["person_ok"]:
            for k in _hit_keys(b["day"], vid, iph):
                if store.kv_get(k) is None:
                    store.kv_set(k, stamp)
        if not b["global_ok"] and store.kv_get(f"caphit:global:{b['day']}") is None:
            store.kv_set(f"caphit:global:{b['day']}", stamp)

    def _limits_view(vis: dict[str, Any]) -> dict[str, Any]:
        t = _now()
        b = _budget(vis["vid"], vis["iph"], vis["owner"], t)
        _note_hits(vis["vid"], vis["iph"], b, t)
        you: dict[str, Any] = {"owner": vis["owner"]}
        if not vis["owner"]:
            you.update({"used_usd": round(b["person_used"], 4), "reserved_usd": round(b["person_total"], 4),
                        "limit_usd": settings.cloud_person_daily_usd, "can_start": b["person_ok"],
                        "hit_at": None if b["person_ok"] else _hit_at(*_hit_keys(b["day"], vis["vid"], vis["iph"])),
                        "scheduled": b["scheduled"], "scheduled_limit": settings.cloud_person_queued,
                        "recent": b["recent"], "hourly_limit": settings.cloud_person_hourly_audits})
        return {"now": t, "day": b["day"], "reset_at": _next_midnight(t), "you": you,
                "everyone": {"used_usd": round(b["global_used"], 4), "reserved_usd": round(b["global_total"], 4),
                             "limit_usd": settings.cloud_daily_usd, "audits": b["global_audits"],
                             "audit_limit": settings.cloud_daily_audits,
                             "can_start": vis["owner"] or b["global_ok"],
                             "hit_at": None if b["global_ok"] else _hit_at(f"caphit:global:{b['day']}")}}

    def _person_fields(rows: list[dict[str, Any]], vis: dict[str, Any]) -> list[dict[str, Any]]:
        """Audits are listed for everyone (as before); each says whether it is this visitor's, whether they may
        cancel it and, while it waits for the next day's budget, when it may start. Never who asked for it."""
        people = app.state.store.people_of([r["id"] for r in rows])
        for r in rows:
            p = people.get(r["id"])
            r["mine"] = bool(p and p["vid"] == vis["vid"])
            r["can_cancel"] = p is None or r["mine"] or bool(vis["owner"])
            if r.get("status") == "scheduled":
                r["run_after"] = p["run_after"] if p else None
        return rows

    if settings.cloud:
        from fastapi.responses import HTMLResponse, RedirectResponse

        from accesspath import cloud as cloud_guard

        @app.get("/login", include_in_schema=False)
        async def login_form() -> Any:
            return RedirectResponse("/", status_code=303)  # open access: old sign-in links open the app

        @app.get("/owner", include_in_schema=False)
        async def owner_form(request: Request) -> Any:
            return HTMLResponse(cloud_guard.owner_page(signed_in=_visitor(request)["owner"]),
                                headers={"Cache-Control": "no-store"})

        @app.post("/auth/owner", include_in_schema=False)
        async def owner_login(request: Request) -> Any:
            from urllib.parse import parse_qs

            assert login_limiter is not None
            who = cloud_guard.client_address(request.headers, request.client.host if request.client else None)
            if login_limiter.blocked(who):
                return HTMLResponse(cloud_guard.owner_page("Too many attempts. Wait 10 minutes and try again."),
                                    status_code=429)
            raw = (await request.body())[:2000].decode("utf-8", "replace")
            supplied = (parse_qs(raw).get("code") or [""])[0]
            code = cloud_guard.code_matches(supplied, settings.owner_codes)
            if code is None:
                login_limiter.fail(who)
                return HTMLResponse(cloud_guard.owner_page("That owner code is not valid."), status_code=401)
            login_limiter.clear(who)
            resp = RedirectResponse("/", status_code=303)
            _session_cookie(resp, _visitor(request)["vid"], code)  # the same visitor, now the owner
            return resp

        @app.post("/auth/logout", include_in_schema=False)
        async def logout(request: Request) -> Any:
            resp = RedirectResponse("/", status_code=303)
            _session_cookie(resp, _visitor(request)["vid"])  # the owner's exemption ends; the visitor stays
            return resp

        @app.get("/api/cloud/status")
        async def cloud_status(request: Request) -> dict[str, Any]:
            day = _day()
            used = app.state.store.usage_on(day)
            return {"storage": sync.status() if sync else None,
                    "limits": {"audit_usd": settings.cloud_audit_usd, "daily_usd": settings.cloud_daily_usd,
                               "daily_audits": settings.cloud_daily_audits, "audit_minutes": settings.cloud_audit_minutes,
                               "person_daily_usd": settings.cloud_person_daily_usd,
                               "person_queued": settings.cloud_person_queued,
                               "person_hourly_audits": settings.cloud_person_hourly_audits},
                    "today": {"day": day, **used},
                    **_limits_view(_visitor(request))}

    @app.get("/api/config")
    async def config() -> dict[str, Any]:
        from accesspath.browser.session import authorized_origins

        return {
            "version": __version__,
            "policies": {
                "standard": {"name": STANDARD_POLICY.name, "description": STANDARD_POLICY.description},
                "keyboard": {"name": KEYBOARD_ONLY_POLICY.name, "description": KEYBOARD_ONLY_POLICY.description,
                             "allowed_keys": sorted(KEYBOARD_ONLY_POLICY.allowed_keys or []),
                             "forbidden": list(KEYBOARD_ONLY_POLICY.forbidden)},
            },
            "authorized_origins": sorted(authorized_origins()),
            "bench_origin": settings.bench_origin,
            "llm": _llm_info(),
            "notte_configured": bool(os.environ.get("NOTTE_API_KEY")),
            # The public deployment: no local browser, repositories, single-task runs, demo sites or lab (cloud.py).
            "cloud": bool(settings.cloud),
        }

    def _llm_info() -> dict[str, Any]:
        from accesspath.config import DEFAULT_OPENROUTER_MODEL
        from accesspath.llm.base import LLMError, get_provider

        try:
            provider = get_provider()
        except LLMError as exc:
            return {"provider": settings.llm_provider, "model": None, "ai_ready": False, "error": str(exc)}
        if provider is None:
            return {"provider": "none", "model": None, "ai_ready": False}
        model = provider.model or (DEFAULT_OPENROUTER_MODEL if provider.name == "openrouter" else None)
        return {"provider": provider.name, "model": model, "ai_ready": True, "max_usd": settings.llm_max_usd,
                "reasoning": bool(getattr(provider, "reasoning", False))}

    @app.get("/api/llm/usage")
    async def llm_usage() -> dict[str, Any]:
        from accesspath.llm.client import process_ledger

        return {"llm": _llm_info(), "process_totals": process_ledger().summary()}

    @app.post("/api/repos/github", status_code=201)
    async def repo_github(req: GithubRequest) -> dict[str, Any]:
        from accesspath.scan.repo import RepoError, clone_github

        try:
            return (await clone_github(req.url)).public()
        except RepoError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/api/repos/upload", status_code=201)
    async def repo_upload(request: Request) -> dict[str, Any]:
        from accesspath.scan.repo import MAX_UPLOAD, RepoError, extract_zip

        if int(request.headers.get("content-length") or 0) > MAX_UPLOAD:
            raise HTTPException(413, f"upload too large (limit {MAX_UPLOAD // 2**20} MB)")
        body = await request.body()
        name = re.sub(r"[^\w.\- ]", "", request.headers.get("x-filename") or "upload.zip")[:100] or "upload.zip"
        try:
            return (await asyncio.to_thread(extract_zip, body, name)).public()
        except RepoError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.get("/api/repos/{rid}")
    async def repo_info(rid: str) -> dict[str, Any]:
        from accesspath.scan.repo import RepoError, load

        try:
            return load(rid).public()
        except RepoError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.post("/api/explorations/{eid}/handoff/done")
    async def handoff_done(eid: str) -> dict[str, Any]:
        from accesspath.scan.handoff import mark_done

        _get_exploration(eid)
        if not mark_done(eid):
            raise HTTPException(409, "no hand-off is waiting for this scan")
        return {"ok": True}

    def _cloud_ready() -> None:
        if sync is None or not sync.restored:
            raise HTTPException(503, "Stored results are not reachable right now, so new audits are paused. "
                                     "Try again in a minute.")
        if sync.over_quota():
            raise HTTPException(507, "This server's storage for audit results is full. No new audits can be stored.")

    async def _cloud_admit(req: ExploreRequest, vis: dict[str, Any]) -> ExploreRequest:
        """The public server's checks, applied before anything starts (HTTP 4xx with the reason otherwise). The daily
        budgets are checked later (_cloud_decide): a request over them waits for the next day instead."""
        from accesspath import cloud as cloud_guard

        _cloud_ready()
        if req.repo_id:
            raise HTTPException(400, "Repositories cannot be scanned on this server.")
        url = req.start_url.strip()
        if url and not re.match(r"^https?://", url, re.I):
            url = "https://" + url
        why = await cloud_guard.check_public_url(url, own_hosts)
        if why:
            raise HTTPException(400, why)
        if not vis["owner"]:
            b = _budget(vis["vid"], vis["iph"], False)
            if b["recent"] >= settings.cloud_person_hourly_audits:
                raise HTTPException(429, f"You have asked for {settings.cloud_person_hourly_audits} audits in the last "
                                         "hour, the most this server allows per person. Try again later.")
        per_audit = min(req.max_usd if req.max_usd is not None else settings.cloud_audit_usd, settings.cloud_audit_usd)
        depth = "standard" if req.depth == "deep" or (req.depth is None and req.mode == "deep") else req.depth
        return req.model_copy(update={"start_url": url, "provider": "notte", "repo_id": None, "max_usd": per_audit,
                                      "depth": depth, "mode": "quick" if depth == "quick" else "deep"})

    def _cloud_decide(vis: dict[str, Any]) -> dict[str, Any] | None:
        """None: start now. Otherwise why it waits for the next UTC day ({"reason": "person" | "everyone"}). Called with
        no await between it and recording the audit, so two requests cannot both take the last of a budget. Every
        admitted audit may spend its whole cap: neither daily total can pass its limit, and a running audit is never
        cut off by a daily limit."""
        if vis["owner"]:
            return None  # the owner is exempt from the daily limits (not from the per-audit limit)
        t = _now()
        b = _budget(vis["vid"], vis["iph"], False, t)
        if b["person_ok"] and b["global_ok"]:
            return None
        _note_hits(vis["vid"], vis["iph"], b, t)
        if b["scheduled"] >= settings.cloud_person_queued:
            raise HTTPException(429, f"You already have {settings.cloud_person_queued} audits waiting for the next "
                                     "day's budget, the most this server allows per person. Cancel one, or wait until "
                                     "they start after 00:00 UTC.")
        return {"reason": "person" if not b["person_ok"] else "everyone", "run_after": _next_midnight(t)}

    @app.post("/api/explorations", status_code=201)
    async def create_exploration(req: ExploreRequest, request: Request) -> dict[str, Any]:
        from accesspath.browser.session import authorized_origins
        from accesspath.llm.base import LLMError
        from accesspath.llm.client import make_client
        from accesspath.scan.repo import RepoError, load, serve

        vis = _visitor(request)
        if settings.cloud:
            req = await _cloud_admit(req, vis)
        repo = None
        if req.repo_id:
            try:
                repo = load(req.repo_id)
            except RepoError as exc:
                raise HTTPException(400, str(exc)) from exc
        start_url = req.start_url.strip()
        if not start_url:
            if repo is None:
                raise HTTPException(400, "Give a website URL, a GitHub repository or an uploaded repository.")
            if not repo.static_entry:
                raise HTTPException(400, "This repository has no static page to scan (no index.html or built dist/ "
                                         "folder). Start it on your machine and give its URL, e.g. http://localhost:3000; "
                                         "the repository is still used to locate fixes.")
            origin = serve(repo)  # our own read-only server on 127.0.0.1
            if origin not in settings.authorized_origins:
                settings.authorized_origins.append(origin)
            start_url = f"{origin}/{repo.static_entry}"
        else:
            if not re.match(r"^https?://", start_url, re.I):
                start_url = "https://" + start_url
            try:
                o = origin_of(start_url)
            except UnsafeURL as exc:
                raise HTTPException(400, str(exc)) from exc
            from accesspath.browser.session import _is_forbidden_ip

            host = urlsplit(start_url).hostname or ""
            if _is_forbidden_ip(host) or host.startswith("169.254.") or host in {"0.0.0.0", "metadata.google.internal"}:
                # Never testable, with or without the person's confirmation (cloud metadata, link-local, unspecified).
                raise HTTPException(400, "This address cannot be tested.")
            if o not in authorized_origins():
                if not req.authorized:
                    raise HTTPException(400, f"Confirm that you own {o} or are allowed to test it.")
                settings.authorized_origins.append(o.rsplit(":", 1)[0] if o.endswith(":443") else o)
        if settings.cloud:
            req.provider = "notte"  # a cloud host has no local browser: its audits always run in Notte
        if req.provider == "notte":
            if not os.environ.get("NOTTE_API_KEY"):
                raise HTTPException(400, "The Notte engine needs NOTTE_API_KEY in .env.")
            from accesspath.browser.session import _is_private_host

            if _is_private_host(urlsplit(start_url).hostname or ""):
                raise HTTPException(400, "A cloud browser cannot reach this computer: scan local addresses and "
                                         "repositories with the Local engine.")
        await _check_url(start_url)
        try:
            # A spending limit always applies: the request's, or the configured default per exploration.
            client = make_client(max_usd=req.max_usd if req.max_usd is not None else settings.default_exploration_usd)
        except LLMError as exc:
            raise HTTPException(400, str(exc)) from exc
        options = {**req.model_dump(), "start_url": start_url, "repo": repo.public() if repo else None}
        store = app.state.store
        if settings.cloud:
            wait = _cloud_decide(vis)
            if wait is not None:
                # Over today's budget: kept, and started by the scheduler after the next UTC midnight (it lives in
                # the database, so it survives restarts with the snapshot).
                eid = new_run_id()
                store.create_exploration(eid, start_url, options, status="scheduled")
                store.set_person(eid, vis["vid"], vis["iph"], False, run_after=wait["run_after"], created_at=_now())
                if sync is not None:
                    sync.request(eid, urgent=True)
                return {"exploration_id": eid, "start_url": start_url, "status": "scheduled", **wait}
            if store.active_explorations() >= 2:
                raise HTTPException(429, "An audit is running and another is waiting. Try again when one finishes.")
        eid = new_run_id()
        store.create_exploration(eid, start_url, options)
        if settings.cloud:
            store.set_person(eid, vis["vid"], vis["iph"], vis["owner"], created_at=_now())
            store.record_usage(eid, _day(), 0.0, vis["vid"], vis["iph"], vis["owner"])
            _note_hits(vis["vid"], vis["iph"], _budget(vis["vid"], vis["iph"], vis["owner"]))
            if sync is not None:
                sync.request(eid)
        app.state.start_exploration(eid, req, client, start_url, repo)
        return {"exploration_id": eid, "start_url": start_url, "status": "queued"}

    async def _scheduler_tick() -> list[str]:
        """Start the audits that waited for a new day's budget, oldest first, once their time has come and the budgets
        and the one-running-plus-one-waiting rule allow. One that still does not fit waits for the next midnight.
        Returns the ids started."""
        from accesspath import cloud as cloud_guard
        from accesspath.browser.session import authorized_origins
        from accesspath.llm.base import LLMError
        from accesspath.llm.client import make_client

        if not settings.cloud or sync is None or not sync.restored or sync.over_quota():
            return []
        store = app.state.store
        started: list[str] = []
        for row in store.scheduled_due(_now()):
            if store.active_explorations() >= 2:
                break
            eid, url = row["eid"], row["start_url"]
            opts = {k: v for k, v in row["options"].items() if k in ExploreRequest.model_fields}
            error: str | None = None
            try:
                req = ExploreRequest(**{**opts, "start_url": url})
                o = origin_of(url)
            except (ValueError, UnsafeURL) as exc:  # a stored request that no longer validates
                error = f"{exc.__class__.__name__}: {str(exc)[:200]}"
            if error is None:
                error = await cloud_guard.check_public_url(url, own_hosts)  # the public-URL policy, again
            if error is None:
                if o not in authorized_origins():  # the person confirmed it when they asked (req.authorized)
                    settings.authorized_origins.append(o.rsplit(":", 1)[0] if o.endswith(":443") else o)
                try:
                    await _check_url(url)
                    client = make_client(max_usd=req.max_usd if req.max_usd is not None else settings.cloud_audit_usd)
                except HTTPException as exc:
                    error = str(exc.detail)
                except LLMError as exc:
                    error = str(exc)
            if error is not None:
                store.update_exploration(eid, status="error", phase="done", finished_at=_now(),
                                         error=f"Could not start after the daily reset: {error}")
                if sync is not None:
                    sync.request(eid)
                continue
            # No await from here to the start: the budget check and the reservation happen together.
            vid, iph, t = row["vid"] or "", row["iph"] or "", _now()
            b = _budget(vid, iph, bool(row["owner"]), t)
            if not (b["person_ok"] and b["global_ok"]):
                _note_hits(vid, iph, b, t)
                store.set_run_after(eid, _next_midnight(t))
                if sync is not None:
                    sync.request(eid)
                continue
            if store.get_exploration(eid)["status"] != "scheduled":  # cancelled while its address was checked
                continue
            store.update_exploration(eid, status="queued", phase="queued")
            store.record_usage(eid, _day(t), 0.0, vid, iph, bool(row["owner"]))
            _note_hits(vid, iph, _budget(vid, iph, bool(row["owner"]), t), t)
            if sync is not None:
                sync.request(eid, urgent=True)
            app.state.start_exploration(eid, req, client, url, None)
            started.append(eid)
        return started

    async def _scheduler_loop() -> None:
        await asyncio.sleep(5)  # soon after a wake-up: audits whose day has come start without waiting a minute
        while True:
            try:
                started = await _scheduler_tick()
                if started:
                    logging.getLogger("accesspath").info("started %d audit(s) that waited for the daily reset",
                                                         len(started))
            except Exception as exc:  # never stop the loop
                logging.getLogger("accesspath").error("scheduler: %s", exc.__class__.__name__, exc_info=exc)
            await asyncio.sleep(SCHEDULER_S)

    app.state.scheduler_tick = _scheduler_tick

    @app.get("/api/explorations")
    async def list_explorations(request: Request, limit: int = 50) -> list[dict[str, Any]]:
        rows = app.state.store.list_explorations(min(max(limit, 1), 200))
        return _person_fields(rows, _visitor(request)) if settings.cloud else rows

    @app.get("/api/explorations/{eid}")
    async def get_exploration(eid: str, request: Request) -> dict[str, Any]:
        exp = _get_exploration(eid)
        exp["runs"] = app.state.store.list(500, parent_id=eid)
        return _person_fields([exp], _visitor(request))[0] if settings.cloud else exp

    @app.post("/api/explorations/{eid}/cancel")
    async def cancel_exploration(eid: str, request: Request) -> dict[str, Any]:
        exp = _get_exploration(eid)
        if settings.cloud:
            # Everyone sees every audit (as before), but only the visitor who asked for one (or the owner) may stop
            # it or take it out of the queue. Audits from before visitors were kept stay open to anyone.
            vis = _visitor(request)
            person = app.state.store.get_person(eid)
            if person is not None and not vis["owner"] and person["vid"] != vis["vid"]:
                raise HTTPException(403, "Only the person who started this audit can stop it.")
            if exp["status"] == "scheduled":
                app.state.store.update_exploration(eid, status="cancelled", phase="done", finished_at=time.time())
                if sync is not None:
                    sync.request(eid)
                return {"ok": True}
        token = explore_cancels.get(eid)
        if token is None or exp["status"] not in {"queued", "running"}:
            raise HTTPException(409, "exploration is not active")
        token.cancel()
        if exp["status"] == "queued":
            # Still waiting for the one audit slot: it has opened no browser and made no model call, so it ends now
            # instead of when the running audit finishes. (The runner sets "running" with no await after it takes the
            # slot, so a record that still reads "queued" here has not started.)
            task = explore_tasks.get(eid)
            if task is not None and not task.done():
                task.cancel()
            app.state.store.update_exploration(eid, status="cancelled", phase="done", finished_at=time.time())
            events = explore_events.get(eid)
            if events is not None:
                await events.publish("status", {"status": "cancelled"})
                events.close()
        return {"ok": True}

    @app.get("/api/explorations/{eid}/events")
    async def exploration_events(eid: str, request: Request) -> Any:
        exp = _get_exploration(eid)
        events = explore_events.get(eid)

        async def gen() -> AsyncIterator[dict[str, Any]]:
            if events is None:
                yield {"event": "status", "data": json.dumps({"kind": "status", "data": {"status": exp["status"]}})}
                return
            async for ev in events.subscribe():
                if await request.is_disconnected():
                    return
                yield {"event": ev["kind"], "id": str(ev["seq"]), "data": json.dumps(ev, default=str)}

        return EventSourceResponse(gen(), ping=15)

    @app.get("/api/explorations/{eid}/live")
    async def exploration_live(eid: str, request: Request) -> Any:
        """The live view of a running audit (SSE): "pages" (the browser pages open, which one is shown), "events" (what
        the engine does: pointer, keys and focus, navigations, waits, DOM reads, model calls) and "frame" (a JPEG
        screencast frame of the page shown). Kept apart from /events (that log is stored and replayed; frames are
        not). The engine observes the browser only while at least one client is connected here."""
        exp = _get_exploration(eid)
        hub = live_view.get_hub(eid)

        async def gen() -> AsyncIterator[dict[str, Any]]:
            if hub is None or hub.closed:
                yield {"event": "end", "data": json.dumps({"status": exp["status"]})}
                return
            sub = hub.subscribe()
            try:
                yield {"event": "hello", "data": json.dumps(hub.hello())}
                while not hub.closed:
                    try:
                        await asyncio.wait_for(sub.wake.wait(), 15)
                    except asyncio.TimeoutError:
                        if await request.is_disconnected():
                            return
                        continue
                    sub.wake.clear()
                    await asyncio.sleep(0.1)  # batch what arrives together
                    for kind, data in hub.drain(sub):
                        yield {"event": kind, "data": json.dumps(data, default=str)}
                yield {"event": "end", "data": json.dumps({"status": "done"})}
            finally:
                hub.unsubscribe(sub)

        return EventSourceResponse(gen(), ping=15)

    @app.post("/api/explorations/{eid}/live/pin")
    async def exploration_live_pin(eid: str, req: PinRequest) -> dict[str, Any]:
        _get_exploration(eid)
        hub = live_view.get_hub(eid)
        if hub is None or hub.closed:
            raise HTTPException(409, "this audit is not running")
        if not hub.pin(req.page):
            raise HTTPException(404, "that page is closed")
        return {"ok": True, "pinned": req.page}

    _SHOT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,80}\.(jpg|png)$")

    @app.get("/api/explorations/{eid}/shots/{name}")
    async def exploration_shot(eid: str, name: str) -> FileResponse:
        if not _RUN_ID.match(eid) or not _SHOT.match(name):
            raise HTTPException(404, "not found")
        root = settings.artifacts_dir.resolve()
        path = (root / f"x-{eid}" / name).resolve()
        if sync is not None and str(path).startswith(str(root) + "/") and not path.is_file():
            await sync.fetch(f"x-{eid}/{name}")  # after a restart: read back from the stored results
        if not str(path).startswith(str(root) + "/") or not path.is_file():
            raise HTTPException(404, "not found")
        return FileResponse(path, media_type="image/jpeg" if name.endswith(".jpg") else "image/png",
                            headers={"Cache-Control": "private, max-age=86400"})

    @app.get("/api/explorations/{eid}/replay")
    async def exploration_replay(eid: str) -> Any:
        _get_exploration(eid)
        path = settings.artifacts_dir / f"x-{eid}" / "events.json"
        if sync is not None and not path.is_file():
            await sync.fetch(f"x-{eid}/events.json")
        if not path.is_file():
            raise HTTPException(404, "no recorded event log for this audit (audits before the log was kept)")
        return JSONResponse(json.loads(path.read_text()))

    automated_cache: dict[str, dict[str, Any]] = {}

    @app.get("/api/explorations/{eid}/automated-checks")
    async def exploration_automated_checks(eid: str) -> dict[str, Any]:
        """axe-core WCAG detections recorded during the audit's task runs, grouped by rule (read only; a finished
        audit's answer is kept in memory)."""
        from accesspath.scan.automated import summarize

        exp = _get_exploration(eid)
        if eid in automated_cache:
            return automated_cache[eid]
        out = await asyncio.to_thread(lambda: summarize(app.state.store.axe_states_of(eid)))
        if exp.get("status") not in ("queued", "running"):
            automated_cache[eid] = out
        return out

    _REVIEW_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:_.-]{0,79}$")
    _REVIEW_MAX = 500

    def _reviews(eid: str) -> dict[str, Any]:
        try:
            raw = json.loads(app.state.store.kv_get(f"review:{eid}") or "{}")
        except ValueError:
            raw = {}
        return raw if isinstance(raw, dict) else {}

    @app.get("/api/explorations/{eid}/reviews")
    async def exploration_reviews(eid: str) -> dict[str, Any]:
        """A person's checks of the audit's review items (stored next to the audit; never part of its results)."""
        _get_exploration(eid)
        return {"reviews": _reviews(eid)}

    @app.put("/api/explorations/{eid}/reviews/{item_id}")
    async def exploration_review_set(eid: str, item_id: str, req: ReviewRequest) -> dict[str, Any]:
        _get_exploration(eid)
        if not _REVIEW_ID.match(item_id):
            raise HTTPException(400, "invalid review item")
        rv = _reviews(eid)
        if req.verdict is None and not req.note.strip():
            rv.pop(item_id, None)
        else:
            if item_id not in rv and len(rv) >= _REVIEW_MAX:
                raise HTTPException(400, "too many review items")
            rv[item_id] = {"verdict": req.verdict, "note": req.note.strip(), "label": req.label.strip(),
                           "at": round(time.time(), 1)}
        app.state.store.kv_set(f"review:{eid}", json.dumps(rv, separators=(",", ":")))
        if sync is not None:
            sync.request(eid)
        return {"ok": True, "review": rv.get(item_id)}

    @app.get("/api/explorations/{eid}/export.json")
    async def exploration_export_json(eid: str) -> Any:
        exp = _get_exploration(eid)
        out = {**exp, "reviews": _reviews(eid)}  # a person's checks, kept apart from the engine's results
        return JSONResponse(out, headers={"Content-Disposition": f'attachment; filename="accesspath-{eid}.json"'})

    @app.get("/api/explorations/{eid}/export.csv")
    async def exploration_export_csv(eid: str) -> Any:
        import csv
        import io

        from fastapi.responses import PlainTextResponse

        exp = _get_exploration(eid)
        res = exp.get("result") or {}
        fixes = {f.get("finding_id"): f for f in res.get("fixes") or []}
        states = {st["id"]: st for st in (res.get("graph") or {}).get("states") or []}
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["finding", "status", "verdict", "page", "page_url", "how", "reason", "fix", "fix_verified", "wcag"])
        for r in res.get("workflows") or []:
            wf = r.get("workflow") or {}
            st = states.get(wf.get("state") or "", {})
            fx = fixes.get(wf.get("id")) or {}
            wcag = sorted({c for f in r.get("findings") or [] for c in f.get("wcag") or []})
            w.writerow([wf.get("name"), "confirmed" if r.get("confirmed") else r.get("verdict"), r.get("verdict"),
                        st.get("title"), st.get("url"), (r.get("kfg") or {}).get("how") or "", r.get("verdict_reason"),
                        fx.get("title") or "", fx.get("verified") if fx else "", " ".join(wcag)])
        # Visible-focus findings (result.focus), one row each; how = "focus visibility".
        focus = res.get("focus") if isinstance(res.get("focus"), dict) else {}
        for f in focus.get("findings") or []:
            rep = f.get("repair") or {}
            st = states.get(f.get("state") or "", {})
            w.writerow([f.get("title"), f.get("status"), f.get("result"), st.get("title"), f.get("url") or st.get("url"),
                        "focus visibility", f.get("reason"), rep.get("why") or rep.get("reason") or "",
                        {"verified": True, "failed": False}.get(rep.get("status"), ""),
                        " ".join(w_.get("sc", "") for w_ in f.get("wcag") or [])])
        # Focus-order flags (review items, never failures); how = "focus order".
        for f in (focus.get("order") or {}).get("flags") or []:
            st = states.get(f.get("state") or "", {})
            w.writerow([f"Focus order: Tab press {f.get('n')}", "review", f.get("kind"), st.get("title"),
                        f.get("url") or st.get("url"), "focus order", f.get("text"), "", "", "2.4.3"])
        # A person's checks (how = "person review"); they never change the rows above.
        for item, r in sorted(_reviews(eid).items()):
            w.writerow([r.get("label") or item, "reviewed by a person", r.get("verdict") or "", "", "", "person review",
                        r.get("note") or "", "", "", ""])
        return PlainTextResponse(buf.getvalue(), media_type="text/csv",
                                 headers={"Content-Disposition": f'attachment; filename="accesspath-{eid}.csv"'})

    @app.get("/api/benchmarks/overview")
    async def benchmarks_overview() -> Any:
        from accesspath.api.benchmarks import overview

        return overview(ROOT_DIR / "reports")

    @app.get("/api/explorations/{eid}/regression-tests/{filename}")
    async def regression_test(eid: str, filename: str) -> Any:
        from fastapi.responses import PlainTextResponse

        exp = _get_exploration(eid)
        if not re.match(r"^test_[a-z0-9_]{1,100}\.py$", filename):
            raise HTTPException(404, "not found")
        for w in ((exp.get("result") or {}).get("workflows") or []):
            gen = w.get("regression_test") or {}
            if gen.get("filename") == filename:
                return PlainTextResponse(gen["code"], media_type="text/x-python",
                                         headers={"Content-Disposition": f'attachment; filename="{filename}"'})
        raise HTTPException(404, "not found")

    @app.get("/api/scenarios")
    async def scenarios() -> list[dict[str, Any]]:
        return [
            {"id": s.id, "title": s.title, "workflow": s.workflow, "objective": s.objective, "variants": s.variants,
             "steps": [st.model_dump() for st in s.steps], "completion": s.completion.model_dump(exclude_none=True),
             "url": {v: f"{settings.bench_origin}{s.path(v)}" for v in s.variants}}
            for s in load_scenarios().values()
        ]

    @app.post("/api/plan")
    async def plan(req: PlanRequest) -> dict[str, Any]:
        await _check_url(req.start_url)
        steps, meta = await _plan(req.start_url, req.objective, req.instructions, req.planner)
        return {"steps": [s.model_dump() for s in steps], "meta": meta}

    @app.post("/api/runs", status_code=201)
    async def create_run(req: RunRequest) -> dict[str, Any]:
        run_id = new_run_id()
        if req.scenario_id:
            sc = load_scenarios().get(req.scenario_id)
            if sc is None:
                raise HTTPException(404, "unknown scenario")
            variant = req.variant or sc.variants[0]
            if variant not in sc.variants:
                raise HTTPException(400, f"scenario has no variant {variant!r}")
            task = sc.task(variant)
            app.state.store.create_run(run_id, kind="differential", task=task.model_dump(), execution_mode="deterministic",
                                       scenario_id=sc.id, variant=variant)
            _launch(run_id, task, variant=variant, scenario_id=sc.id, screenshots=req.screenshots, execution_mode="deterministic")
            return {"run_id": run_id}
        if req.custom is None:
            raise HTTPException(400, "provide scenario_id or custom")
        c = req.custom
        await _check_url(c.start_url)
        plan_meta: dict[str, Any] = {"planner": "provided"}
        steps = c.steps
        if not steps:
            steps, plan_meta = await _plan(c.start_url, c.objective, c.instructions, c.planner)
        completion = CompletionCondition(text_present=c.text_present, url_pattern=c.url_pattern)
        mode = "ai" if plan_meta.get("planner") == "ai" else "deterministic"
        task = TaskDefinition(id="custom-task", title=c.objective[:120], workflow="custom", objective=c.objective,
                              start_url=c.start_url, steps=steps,
                              completion=None if completion.is_empty() else completion, planner=mode)
        app.state.store.create_run(run_id, kind="differential", task=task.model_dump(), execution_mode=mode,
                                   scenario_id=None, variant=None, extra={"plan": plan_meta})
        extra = {"llm_calls": 1, "llm_cost_usd": plan_meta.get("cost_usd") or 0.0} if mode == "ai" else None
        _launch(run_id, task, variant=None, scenario_id=None, screenshots=req.screenshots, execution_mode=mode,
                extra_metrics=extra)
        return {"run_id": run_id}

    @app.get("/api/runs")
    async def list_runs(limit: int = 100) -> list[dict[str, Any]]:
        return app.state.store.list(min(max(limit, 1), 500))

    @app.get("/api/runs/{run_id}")
    async def get_run(run_id: str) -> dict[str, Any]:
        return _get_run(run_id)

    @app.post("/api/runs/{run_id}/cancel")
    async def cancel_run(run_id: str) -> dict[str, Any]:
        run = _get_run(run_id)
        token = manager.cancels.get(run_id)
        if token is None or run["status"] not in {"queued", "running"}:
            raise HTTPException(409, "run is not active")
        token.cancel()
        return {"ok": True}

    @app.get("/api/runs/{run_id}/events")
    async def run_events(run_id: str, request: Request) -> Any:
        run = _get_run(run_id)
        events = manager.events.get(run_id)

        async def gen() -> AsyncIterator[dict[str, Any]]:
            if events is None:
                yield {"event": "status", "data": json.dumps({"status": run["status"], "verdict": run.get("verdict")})}
                return
            async for ev in events.subscribe():
                if await request.is_disconnected():
                    return
                yield {"event": ev["kind"], "id": str(ev["seq"]), "data": json.dumps(ev)}

        return EventSourceResponse(gen(), ping=15)

    @app.post("/api/runs/{run_id}/retest", status_code=201)
    async def retest(run_id: str) -> dict[str, Any]:
        """Re-run the original target (reproduction) and its repaired version, then compare.

        Benchmark scenarios use their 'fixed' variant as the repaired target. Custom targets are
        re-run at the same URL (after the operator has deployed a fix to their test environment).
        """
        run = _get_run(run_id)
        if run["status"] != "finished" or not run.get("report"):
            raise HTTPException(409, "the original run has not finished")
        original = DifferentialReport.model_validate(run["report"])
        task = TaskDefinition.model_validate(run["task"])
        repaired_task = task
        repaired_variant = run.get("variant")
        if run.get("scenario_id"):
            sc = load_scenarios()[run["scenario_id"]]
            if "fixed" not in sc.variants:
                raise HTTPException(400, "this scenario has no repaired variant")
            repaired_variant = "fixed"
            repaired_task = sc.task("fixed")
        new_id = new_run_id()
        app.state.store.create_run(new_id, kind="retest", task=repaired_task.model_dump(), execution_mode=run["execution_mode"],
                                   scenario_id=run.get("scenario_id"), variant=repaired_variant, parent_id=run_id)

        async def go(publish: Any, cancel: CancelToken) -> dict[str, Any]:
            await publish("note", {"text": "Reproducing the original barrier on the unrepaired target"})
            repro = await run_differential(task, run_id=new_id + "-r", variant=run.get("variant"), scenario_id=run.get("scenario_id"),
                                           emit=publish, cancel=cancel, screenshots="failures", execution_mode=run["execution_mode"])
            await publish("note", {"text": "Running the identical task against the repaired target"})
            repaired = await run_differential(repaired_task, run_id=new_id, variant=repaired_variant, scenario_id=run.get("scenario_id"),
                                              emit=publish, cancel=cancel, screenshots="steps", execution_mode=run["execution_mode"])
            comparison = compare(original, repro, repaired)
            fields = _report_fields(repaired)
            fields["extra_json"] = json.dumps({"comparison": comparison, "reproduction_verdict": repro.verdict})
            return fields

        manager.start(new_id, go)
        return {"run_id": new_id}

    @app.get("/api/runs/{run_id}/comparison")
    async def comparison(run_id: str) -> dict[str, Any]:
        run = _get_run(run_id)
        comp = run.get("extra", {}).get("comparison")
        if comp is None:
            raise HTTPException(404, "no comparison for this run")
        return comp

    @app.get("/api/artifacts/{run_id}/{name}")
    async def artifact(run_id: str, name: str) -> FileResponse:
        if not _RUN_ID.match(run_id.removesuffix("-r")) or not _FILE.match(name):
            raise HTTPException(404, "not found")
        root = settings.artifacts_dir.resolve()
        path = (root / run_id / name).resolve()
        if sync is not None and str(path).startswith(str(root) + "/") and not path.is_file():
            await sync.fetch(f"{run_id}/{name}")
        if not str(path).startswith(str(root) + "/") or not path.is_file():
            raise HTTPException(404, "not found")
        return FileResponse(path, media_type="image/png")

    @app.get("/api/benchmark/results")
    async def benchmark_results() -> Any:
        path = ROOT_DIR / "reports" / "benchmark" / "latest.json"
        if not path.is_file():
            return JSONResponse({"available": False}, status_code=200)
        data = json.loads(path.read_text())
        data["available"] = True
        return data

    @app.get("/api/benchmark/explore-results")
    async def explore_benchmark_results() -> Any:
        """Latest development and held-out exploration benchmark runs (slimmed: metrics and per-page scores)."""
        runs = []
        for label, path in (("Development portals (used while building; optimistic)", ROOT_DIR / "reports" / "explore" / "latest.json"),
                            ("Held-out portals (authored after the freeze, run once)", ROOT_DIR / "reports" / "explore" / "heldout" / "latest.json")):
            if not path.is_file():
                continue
            data = json.loads(path.read_text())
            slim = []
            for full in data.get("explorations", []):
                e = {k: full.get(k) for k in ("portal", "split", "rep", "exploration_id", "error", "score")}
                e["cost"] = (full.get("result") or {}).get("cost")
                e["duration_s"] = (full.get("result") or {}).get("duration_s")
                slim.append(e)
            runs.append({"label": label, **{k: v for k, v in data.items() if k != "explorations"}, "explorations": slim})
        return {"available": bool(runs), "runs": runs}

    @app.get("/api/benchmark/ground-truth")
    async def ground_truth() -> dict[str, Any]:
        """Evaluation labels for the results view. Never consumed by agents or the analyzer."""
        return {sid: gt.model_dump() for sid, gt in load_ground_truth().items()}

    # ------------------------------------------------------------------ frontend

    def _serve(dist: Path, path: str) -> FileResponse:
        candidate = (dist / path).resolve()
        if path and str(candidate).startswith(str(dist.resolve()) + "/") and candidate.is_file():
            return FileResponse(candidate)
        resp = FileResponse(dist / "index.html", headers={"Cache-Control": "no-store"})
        # The UI authenticates with an HttpOnly, same-site cookie; scripts never see the token.
        resp.set_cookie(TOKEN_COOKIE, app.state.api_token, httponly=True, samesite="strict", path="/",
                        secure=settings.cloud)
        return resp

    if FRONTEND_DIST.is_dir():
        @app.get("/lab", include_in_schema=False)
        @app.get("/lab/{path:path}", include_in_schema=False)
        async def lab(path: str = "") -> FileResponse:
            return _serve(FRONTEND_DIST, path)

    if WEB_DIST.is_dir() or FRONTEND_DIST.is_dir():
        @app.get("/{path:path}", include_in_schema=False)
        async def spa(path: str) -> FileResponse:
            if path.startswith("api/"):
                raise HTTPException(404)
            return _serve(WEB_DIST if WEB_DIST.is_dir() else FRONTEND_DIST, path)

    return app


TOKEN_COOKIE = "accesspath_token"
_LIMIT_MSG = "Stopped at this server's time limit per audit; the results gathered until then are kept."


def api_token(settings: Any) -> str:
    """Random per-installation API token, stored (mode 600) in the data directory."""
    path = Path(settings.data_dir) / "api_token"
    try:
        token = path.read_text(encoding="utf-8").strip()
        if len(token) >= 32:
            return token
    except OSError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    path.write_text(token, encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return token


def frontend_built() -> bool:
    return Path(FRONTEND_DIST / "index.html").is_file()
