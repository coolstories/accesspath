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
-- and small key/value state (the artifact upload manifest, the moments daily limits were reached). The person columns
-- (vid: visitor id; iph: keyed hash of the client address, never the address; owner: 1 for the owner's audits) are
-- added by _migrate; rows from before them count only toward the global total.
CREATE TABLE IF NOT EXISTS usage (
    eid TEXT PRIMARY KEY,
    day TEXT NOT NULL,
    llm_usd REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS usage_day ON usage(day);
-- Cloud deployment: who asked for each audit (for per-person limits and who may cancel it) and, for an audit waiting
-- for the next day's budget (explorations.status = 'scheduled'), when it may start.
CREATE TABLE IF NOT EXISTS audit_person (
    eid TEXT PRIMARY KEY,
    vid TEXT,
    iph TEXT,
    owner INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    run_after REAL
);
CREATE INDEX IF NOT EXISTS audit_person_vid ON audit_person(vid);
CREATE INDEX IF NOT EXISTS audit_person_iph ON audit_person(iph);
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
            self._migrate(c)

    @staticmethod
    def _migrate(c: sqlite3.Connection) -> None:
        """Columns added after a database may already exist (a restored snapshot): added once, checked first."""
        have = {r[1] for r in c.execute("PRAGMA table_info(usage)").fetchall()}
        for col, decl in (("vid", "TEXT"), ("iph", "TEXT"), ("owner", "INTEGER NOT NULL DEFAULT 0")):
            if col not in have:
                c.execute(f"ALTER TABLE usage ADD COLUMN {col} {decl}")
        c.execute("CREATE INDEX IF NOT EXISTS usage_day_vid ON usage(day, vid)")
        c.execute("CREATE INDEX IF NOT EXISTS usage_day_iph ON usage(day, iph)")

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

    def create_exploration(self, eid: str, start_url: str, options: dict[str, Any], status: str = "queued") -> None:
        with self._conn() as c:
            c.execute("INSERT INTO explorations (id, start_url, status, phase, options_json, created_at) VALUES (?,?,?,?,?,?)",
                      (eid, start_url, status, status, json.dumps(options), time.time()))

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

    def record_usage(self, eid: str, day: str, llm_usd: float, vid: str | None = None, iph: str | None = None,
                     owner: bool = False) -> None:
        """An audit's spend so far (only ever raised). Its person is set when the row is first written."""
        with self._conn() as c:
            c.execute("INSERT INTO usage (eid, day, llm_usd, vid, iph, owner) VALUES (?,?,?,?,?,?) ON CONFLICT(eid) DO"
                      " UPDATE SET llm_usd = MAX(llm_usd, excluded.llm_usd)",
                      (eid, day, float(llm_usd), vid, iph, 1 if owner else 0))

    def usage_on(self, day: str) -> dict[str, Any]:
        """Audits and AI spend on a UTC day, everyone but the owner (the global limits)."""
        with self._conn() as c:
            row = c.execute("SELECT COUNT(*) AS audits, COALESCE(SUM(llm_usd), 0) AS llm_usd FROM usage WHERE day = ?"
                            " AND owner = 0", (day,)).fetchone()
        return {"audits": int(row["audits"]), "llm_usd": float(row["llm_usd"])}

    def person_spend(self, day: str, vid: str, iph: str) -> dict[str, float]:
        """AI spend on a UTC day recorded under this visitor id, and under this network (owner audits excluded)."""
        with self._conn() as c:
            a = c.execute("SELECT COALESCE(SUM(llm_usd), 0) FROM usage WHERE day = ? AND owner = 0 AND vid = ?",
                          (day, vid)).fetchone()[0]
            b = c.execute("SELECT COALESCE(SUM(llm_usd), 0) FROM usage WHERE day = ? AND owner = 0 AND iph = ?",
                          (day, iph)).fetchone()[0]
        return {"vid": float(a), "iph": float(b)}

    # ------------------------------------------------------------------ cloud: who asked for each audit

    def set_person(self, eid: str, vid: str, iph: str, owner: bool, run_after: float | None = None,
                   created_at: float | None = None) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO audit_person (eid, vid, iph, owner, created_at, run_after) VALUES (?,?,?,?,?,?)"
                      " ON CONFLICT(eid) DO UPDATE SET run_after = excluded.run_after",
                      (eid, vid, iph, 1 if owner else 0, created_at if created_at is not None else time.time(),
                       run_after))

    def get_person(self, eid: str) -> dict[str, Any] | None:
        with self._conn() as c:
            row = c.execute("SELECT * FROM audit_person WHERE eid = ?", (eid,)).fetchone()
        return dict(row) if row else None

    def people_of(self, eids: list[str]) -> dict[str, dict[str, Any]]:
        if not eids:
            return {}
        with self._conn() as c:
            rows = c.execute(f"SELECT * FROM audit_person WHERE eid IN ({','.join('?' * len(eids))})", eids).fetchall()
        return {r["eid"]: dict(r) for r in rows}

    def set_run_after(self, eid: str, run_after: float | None) -> None:
        with self._conn() as c:
            c.execute("UPDATE audit_person SET run_after = ? WHERE eid = ?", (run_after, eid))

    def person_counts(self, vid: str, iph: str, since: float) -> dict[str, dict[str, int]]:
        """For one visitor id and one network: audits queued or running now, waiting for a later day, and asked for
        since `since` (owner audits excluded). A person's count is the larger of the two."""
        out: dict[str, dict[str, int]] = {}
        with self._conn() as c:
            for key, col, val in (("vid", "p.vid", vid), ("iph", "p.iph", iph)):
                row = c.execute(
                    "SELECT SUM(e.status IN ('queued','running')), SUM(e.status = 'scheduled'), SUM(p.created_at >= ?)"
                    f" FROM audit_person p JOIN explorations e ON e.id = p.eid WHERE p.owner = 0 AND {col} = ?",
                    (since, val)).fetchone()
                out[key] = {"active": int(row[0] or 0), "scheduled": int(row[1] or 0), "recent": int(row[2] or 0)}
        return out

    def active_audits(self) -> list[dict[str, Any]]:
        """Audits queued or running now, with their person (None for audits from before persons were kept) and what
        each has spent so far: what they may still spend is reserved in the daily budgets."""
        with self._conn() as c:
            rows = c.execute("SELECT e.id AS eid, p.vid, p.iph, COALESCE(p.owner, u.owner, 0) AS owner,"
                             " COALESCE(u.llm_usd, 0) AS llm_usd FROM explorations e"
                             " LEFT JOIN audit_person p ON p.eid = e.id LEFT JOIN usage u ON u.eid = e.id"
                             " WHERE e.status IN ('queued','running')").fetchall()
        return [dict(r) for r in rows]

    def scheduled_due(self, now: float) -> list[dict[str, Any]]:
        """Audits waiting for a later day's budget whose start time has come, oldest first."""
        with self._conn() as c:
            rows = c.execute("SELECT e.id AS eid, e.start_url, e.options_json, p.vid, p.iph, p.owner, p.run_after FROM"
                             " explorations e JOIN audit_person p ON p.eid = e.id WHERE e.status = 'scheduled' AND"
                             " COALESCE(p.run_after, 0) <= ? ORDER BY e.created_at ASC", (now,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["options"] = json.loads(d.pop("options_json") or "{}")
            out.append(d)
        return out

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
