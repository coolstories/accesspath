"""Local benchmark application server.

Serves the synthetic benchmark sites and records their form submissions per run token.
The `/sites/api/state/{run}` endpoint is for the evaluator only; agent browser contexts are
blocked from it by the network guard. All data is synthetic.
"""

from __future__ import annotations

import asyncio
import re
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.routing import Route

from accesspath.config import BENCHMARK_DIR

_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
_TOKEN = re.compile(r"^[A-Za-z0-9_-]{1,100}$")
MAX_RUNS = 5000
# A transparent 1x1 GIF (a tracking pixel's answer).
_PIXEL = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")


class SubmissionStore:
    def __init__(self) -> None:
        self._data: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
        self._flaky: set[str] = set()
        self._lock = threading.Lock()

    def add(self, run: str, record: dict[str, Any]) -> None:
        with self._lock:
            self._data.setdefault(run, []).append(record)
            self._data.move_to_end(run)
            while len(self._data) > MAX_RUNS:
                self._data.popitem(last=False)

    def get(self, run: str) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._data.get(run, []))

    def first_hit(self, run: str) -> bool:
        with self._lock:
            if run in self._flaky:
                return False
            self._flaky.add(run)
            return True


def create_bench_app(sites_dir: Path | None = None) -> Starlette:
    sites = (sites_dir or BENCHMARK_DIR / "sites").resolve()
    store = SubmissionStore()

    def _safe_file(*parts: str) -> Path | None:
        path = sites.joinpath(*parts).resolve()
        if not str(path).startswith(str(sites) + "/") or not path.is_file():
            return None
        return path

    async def index(request: Request) -> Response:
        items = sorted(p.name for p in sites.iterdir() if p.is_dir() and not p.name.startswith("_"))
        links = "".join(f"<li>{name}: " + " ".join(
            f'<a href="/sites/{name}/{v.stem}">{v.stem}</a>' for v in sorted((sites / name).glob("*.html"))
        ) + "</li>" for name in items)
        return HTMLResponse(
            f"<!doctype html><html lang=en><head><meta charset=utf-8><title>AccessPath benchmark sites</title></head>"
            f"<body><main><h1>AccessPath benchmark sites (synthetic)</h1><ul>{links}</ul></main></body></html>"
        )

    async def shared(request: Request) -> Response:
        name = request.path_params["name"]
        if not re.match(r"^[a-z0-9-]+\.(css|js)$", name):
            return Response(status_code=404)
        path = _safe_file("_shared", name)
        if path is None:
            return Response(status_code=404)
        return FileResponse(path, headers={"Cache-Control": "no-store"})

    async def slow(request: Request) -> Response:
        """A shared script or style answered late (`ms`, at most 5 s), or a 1x1 tracking pixel ("beacon.gif"): what a
        page fetches when it wakes, and a tracker's slow beacon (served on another host name: another site)."""
        name = request.path_params["name"]
        try:
            ms = max(0, min(5000, int(request.query_params.get("ms", "0"))))
        except ValueError:
            ms = 0
        if name == "beacon.gif":
            await asyncio.sleep(ms / 1000)
            return Response(_PIXEL, media_type="image/gif", headers={"Cache-Control": "no-store",
                                                                    "Access-Control-Allow-Origin": "*"})
        if not re.match(r"^[a-z0-9-]+\.(css|js)$", name):
            return Response(status_code=404)
        path = _safe_file("_shared", name)
        if path is None:
            return Response(status_code=404)
        await asyncio.sleep(ms / 1000)
        return FileResponse(path, headers={"Cache-Control": "no-store"})

    async def page(request: Request) -> Response:
        scenario, variant = request.path_params["scenario"], request.path_params["variant"]
        if not (_NAME.match(scenario) and _NAME.match(variant)):
            return Response(status_code=404)
        path = _safe_file(scenario, f"{variant}.html")
        if path is None:
            return Response("Not found", status_code=404)
        run = request.query_params.get("run", "")
        if request.query_params.get("fail_first") == "1" and _TOKEN.match(run) and store.first_hit(run):
            return Response("Service temporarily unavailable (synthetic failure for recovery testing)", status_code=503)
        if request.query_params.get("fail_always") == "1":
            return Response("Internal error (synthetic failure)", status_code=500)
        return FileResponse(path, media_type="text/html", headers={"Cache-Control": "no-store"})

    async def submit(request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"ok": False, "error": "invalid json"}, status_code=400)
        run = str(body.get("run", ""))
        if not _TOKEN.match(run):
            return JSONResponse({"ok": False, "error": "missing run token"}, status_code=400)
        fields = body.get("fields")
        if not isinstance(fields, dict) or len(fields) > 50:
            return JSONResponse({"ok": False, "error": "invalid fields"}, status_code=400)
        clean = {str(k)[:60]: str(v)[:300] for k, v in fields.items()}
        ref = f"AP-{abs(hash((run, time.time()))) % 1_000_000:06d}"
        store.add(run, {"scenario": str(body.get("scenario", ""))[:80], "variant": str(body.get("variant", ""))[:40],
                        "fields": clean, "t": time.time(), "reference": ref})
        return JSONResponse({"ok": True, "reference": ref})

    async def state(request: Request) -> Response:
        run = request.path_params["run"]
        if not _TOKEN.match(run):
            return JSONResponse({"submissions": []}, status_code=400)
        return JSONResponse({"run": run, "submissions": store.get(run)})

    app = Starlette(
        routes=[
            Route("/", index),
            Route("/sites/", index),
            Route("/sites/_shared/{name}", shared),
            Route("/sites/_slow/{name}", slow),
            Route("/sites/api/submit", submit, methods=["POST"]),
            Route("/sites/api/state/{run}", state),
            Route("/sites/{scenario}/{variant}", page),
        ]
    )
    app.state.store = store
    return app


class BenchServer:
    """Runs the benchmark app with uvicorn in a background thread."""

    def __init__(self, host: str, port: int, sites_dir: Path | None = None) -> None:
        self.host, self.port = host, port
        config = uvicorn.Config(create_bench_app(sites_dir), host=host, port=port, log_level="warning", lifespan="off")
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, name="accesspath-bench", daemon=True)

    @property
    def origin(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self, timeout: float = 10.0) -> "BenchServer":
        self._thread.start()
        deadline = time.time() + timeout
        while not self._server.started:
            if time.time() > deadline or not self._thread.is_alive():
                raise RuntimeError(f"benchmark server failed to start on {self.origin}")
            time.sleep(0.05)
        return self

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5)
