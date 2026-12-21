"""SQLite persistence for runs and reports (stdlib sqlite3, one connection per call)."""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,                -- differential | retest
    parent_id TEXT,                    -- for retests: the original run
    scenario_id TEXT,
    variant TEXT,
    task_json TEXT NOT NULL,
    execution_mode TEXT NOT NULL,
    status TEXT NOT NULL,              -- queued | running | finished | error | cancelled
    verdict TEXT,
    error TEXT,
    created_at REAL NOT NULL,
    finished_at REAL,
    report_json TEXT,
    extra_json TEXT
);
CREATE INDEX IF NOT EXISTS runs_created ON runs(created_at DESC);
CREATE INDEX IF NOT EXISTS runs_parent ON runs(parent_id);
CREATE TABLE IF NOT EXISTS explorations (
    id TEXT PRIMARY KEY,
    start_url TEXT NOT NULL,
    status TEXT NOT NULL,              -- queued | running | finished | error | cancelled
    phase TEXT,
    options_json TEXT,
    result_json TEXT,                  -- graph, workflows, impact, cost (see explore/pipeline.py)
    error TEXT,
    created_at REAL NOT NULL,
    finished_at REAL
);
-- Cloud deployment: what each audit spent, by UTC day (daily limits survive restarts with the database snapshot),
-- and small key/value state (the artifact upload manifest).
CREATE TABLE IF NOT EXISTS usage (
    eid TEXT PRIMARY KEY,
    day TEXT NOT NULL,
    llm_usd REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS usage_day ON usage(day);
CREATE TABLE IF NOT EXISTS kv (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def create_run(self, run_id: str, *, kind: str, task: dict[str, Any], execution_mode: str,
                   scenario_id: str | None, variant: str | None, parent_id: str | None = None,
                   extra: dict[str, Any] | None = None) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO runs (id, kind, parent_id, scenario_id, variant, task_json, execution_mode, status, created_at, extra_json)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (run_id, kind, parent_id, scenario_id, variant, json.dumps(task), execution_mode, "queued", time.time(),
                 json.dumps(extra or {})),
            )

    def update(self, run_id: str, **fields: Any) -> None:
        if not fields:
            return
        cols = ", ".join(f"{k} = ?" for k in fields)
        with self._conn() as c:
            c.execute(f"UPDATE runs SET {cols} WHERE id = ?", (*fields.values(), run_id))

    def get(self, run_id: str) -> dict[str, Any] | None:
        with self._conn() as c:
            row = c.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        return self._row(row) if row else None

    def list(self, limit: int = 100, parent_id: str | None = None) -> list[dict[str, Any]]:
        cols = "id, kind, parent_id, scenario_id, variant, execution_mode, status, verdict, error, created_at, finished_at, task_json"
        with self._conn() as c:
            if parent_id is None:
                rows = c.execute(f"SELECT {cols} FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
            else:
                rows = c.execute(f"SELECT {cols} FROM runs WHERE parent_id = ? ORDER BY created_at ASC LIMIT ?",
                                 (parent_id, limit)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            task = json.loads(d.pop("task_json"))
            d["title"] = task.get("title")
            d["task_id"] = task.get("id")
            out.append(d)
        return out

    @staticmethod
    def _row(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["task"] = json.loads(d.pop("task_json"))
        d["report"] = json.loads(d["report_json"]) if d.get("report_json") else None
        d.pop("report_json", None)
        d["extra"] = json.loads(d.pop("extra_json") or "{}")
        return d

    # ------------------------------------------------------------------ explorations

    def create_exploration(self, eid: str, start_url: str, options: dict[str, Any]) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO explorations (id, start_url, status, phase, options_json, created_at) VALUES (?,?,?,?,?,?)",
                      (eid, start_url, "queued", "queued", json.dumps(options), time.time()))

    def update_exploration(self, eid: str, **fields: Any) -> None:
        if "result" in fields:
            fields["result_json"] = json.dumps(fields.pop("result"))
        if not fields:
            return
        cols = ", ".join(f"{k} = ?" for k in fields)
        with self._conn() as c:
            c.execute(f"UPDATE explorations SET {cols} WHERE id = ?", (*fields.values(), eid))

    def get_exploration(self, eid: str) -> dict[str, Any] | None:
        with self._conn() as c:
            row = c.execute("SELECT * FROM explorations WHERE id = ?", (eid,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["options"] = json.loads(d.pop("options_json") or "{}")
        d["result"] = json.loads(d.pop("result_json")) if d.get("result_json") else None
        return d

    # ------------------------------------------------------------------ cloud: usage, state, restarts

    def record_usage(self, eid: str, day: str, llm_usd: float) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO usage (eid, day, llm_usd) VALUES (?,?,?) ON CONFLICT(eid) DO UPDATE SET"
                      " llm_usd = MAX(llm_usd, excluded.llm_usd)", (eid, day, float(llm_usd)))

    def usage_on(self, day: str) -> dict[str, Any]:
        with self._conn() as c:
            row = c.execute("SELECT COUNT(*) AS audits, COALESCE(SUM(llm_usd), 0) AS llm_usd FROM usage WHERE day = ?",
                            (day,)).fetchone()
        return {"audits": int(row["audits"]), "llm_usd": float(row["llm_usd"])}

    def active_explorations(self) -> int:
        with self._conn() as c:
            return int(c.execute("SELECT COUNT(*) FROM explorations WHERE status IN ('queued','running')").fetchone()[0])

    def mark_interrupted(self, message: str) -> list[str]:
        """Audits a restart cut short: recorded as errors with their partial results kept (never left 'running')."""
        with self._conn() as c:
            ids = [r[0] for r in c.execute("SELECT id FROM explorations WHERE status IN ('queued','running')").fetchall()]
            if ids:
                c.execute("UPDATE explorations SET status = 'error', phase = 'done', error = ?, finished_at = ?"
                          " WHERE status IN ('queued','running')", (message, time.time()))
                c.execute("UPDATE runs SET status = 'error', error = ?, finished_at = ? WHERE status IN ('queued','running')",
                          (message, time.time()))
        return ids

    def kv_get(self, key: str) -> str | None:
        with self._conn() as c:
            row = c.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def kv_set(self, key: str, value: str) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO kv (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                      (key, value))

    def axe_states_of(self, parent_id: str) -> list[list[dict[str, Any]]]:
        """The axe-core results the mouse agent recorded in each run of an exploration (report.standard.axe_states),
        read without loading the rest of each report."""
        with self._conn() as c:
            rows = c.execute("SELECT json_extract(report_json, '$.standard.axe_states') FROM runs WHERE parent_id = ? "
                             "AND report_json IS NOT NULL", (parent_id,)).fetchall()
        out: list[list[dict[str, Any]]] = []
        for (raw,) in rows:
            try:
                states = json.loads(raw) if raw else []
            except (TypeError, ValueError):
                continue
            if isinstance(states, list):
                out.append([x for x in states if isinstance(x, dict)])
        return out

    def child_run_ids(self, parent_id: str) -> list[str]:
        with self._conn() as c:
            return [r[0] for r in c.execute("SELECT id FROM runs WHERE parent_id = ?", (parent_id,)).fetchall()]

    def list_explorations(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute("SELECT id, start_url, status, phase, error, created_at, finished_at, result_json, options_json"
                             " FROM explorations ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            res = json.loads(d.pop("result_json")) if d.get("result_json") else {}
            opts = json.loads(d.pop("options_json")) if d.get("options_json") else {}
            d["summary"] = (res or {}).get("summary")
            # The list shows the depth and browser the person chose (only these two: options can hold a repository path).
            d["depth"] = (opts or {}).get("depth") or ("quick" if (opts or {}).get("mode") == "quick" else None)
            d["provider"] = (opts or {}).get("provider") or "local"
            out.append(d)
        return out
