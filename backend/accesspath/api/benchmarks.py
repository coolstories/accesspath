"""Every measured benchmark result on disk, each labelled with its split. Never merged into one aggregate.

Only numbers that are in the report files are returned; a report that is missing is listed as missing.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def _load(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _md_tables(text: str) -> list[list[list[str]]]:
    """Markdown tables as rows of cells (header row first, separator dropped)."""
    tables, cur = [], []
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
                continue
            cur.append(cells)
        elif cur:
            tables.append(cur)
            cur = []
    if cur:
        tables.append(cur)
    return tables


def _scenario(root: Path) -> dict[str, Any] | None:
    d = _load(root / "benchmark" / "latest.json")
    if not d:
        return None
    m = d.get("metrics") or {}
    cases = d.get("cases") or []
    failures = [{"scenario": c.get("scenario_id"), "variant": c.get("variant"), "split": c.get("split"),
                 "expected_blocker": c.get("ground_truth_blocker"), "verdict": c.get("majority_verdict"),
                 "reason": (c.get("reason") or "")[:300]}
                for c in cases if not c.get("correct")]
    return {
        "id": "scenarios", "title": "Scenario benchmark", "split": "Synthetic scenarios (development and held-out variants)",
        "description": f"{d.get('scenario_count')} synthetic single-task scenarios, {d.get('case_count')} cases, each run "
                       f"{d.get('repeat')}×: a mouse agent and a keyboard-only agent perform the same task; the verdict is "
                       "compared with the scenario's ground truth.",
        "generated_at": d.get("generated_at"), "axe_version": d.get("axe_version"),
        "runs": m.get("runs"), "accesspath": m.get("accesspath"), "baseline_strict": m.get("baseline_strict"),
        "baseline_lenient": m.get("baseline_lenient"), "verdicts": m.get("verdicts"), "completion": m.get("completion"),
        "avg_run_time_s": m.get("avg_run_time_s"), "reliability": m.get("reliability"), "localization": m.get("localization"),
        "repair": m.get("repair"), "llm": m.get("llm"), "by_split": m.get("by_split"),
        "failures": failures, "wall_time_s": d.get("total_wall_time_s"),
        "reproduce": "uv run python -m accesspath.cli bench --repeat 3",
    }


def _explore(path: Path, eid: str, title: str, split: str, description: str) -> dict[str, Any] | None:
    d = _load(path)
    if not d:
        return None
    m = (d.get("metrics") or {}).get("all") or {}
    rows = []
    for e in d.get("explorations") or []:
        sc = e.get("score") or {}
        for det in sc.get("detection") or []:
            rows.append({"portal": e.get("portal"), "rep": e.get("rep"), "page": det.get("page"), "outcome": det.get("outcome"),
                         "expected_blocked": det.get("blocked"), "predicted_blocked": det.get("predicted_blocked"),
                         "verdicts": det.get("verdicts")})
    return {"id": eid, "title": title, "split": split, "description": description, "started_at": d.get("started_at"),
            "metrics": m, "rows": rows, "failures": [r for r in rows if r["outcome"] in ("fn", "fp")],
            "reproduce": "uv run python -m accesspath.cli explore-bench"}


def _heldout6(root: Path) -> dict[str, Any] | None:
    """The Phase 6 held-out portals: three groups (a, b, c), each run once by the frozen engine."""
    parts = [_explore(root / "explore" / "heldout6-first" / g / "latest.json", f"h6-{g}", g, "", "") for g in "abc"]
    parts = [p for p in parts if p]
    if not parts:
        return None
    tot = {k: sum(int(((p["metrics"].get("barrier") or {}).get(k) or 0)) for p in parts) for k in ("tp", "fp", "fn", "tn")}
    prec = tot["tp"] / (tot["tp"] + tot["fp"]) if tot["tp"] + tot["fp"] else None
    rec = tot["tp"] / (tot["tp"] + tot["fn"]) if tot["tp"] + tot["fn"] else None
    f1 = 2 * prec * rec / (prec + rec) if prec and rec else None
    rows = [r | {"group": p["title"]} for p in parts for r in p["rows"]]
    metrics = {"explorations": sum(p["metrics"].get("explorations") or 0 for p in parts),
               "errors": sum(p["metrics"].get("errors") or 0 for p in parts),
               "barrier": {**tot, "precision": prec, "recall": rec, "f1": f1},
               "llm_cost_usd": round(sum(p["metrics"].get("llm_cost_usd") or 0 for p in parts), 6),
               "mean_duration_s": round(sum(p["metrics"].get("mean_duration_s") or 0 for p in parts) / len(parts), 1),
               "models": sorted({m for p in parts for m in p["metrics"].get("models") or []})}
    return {"id": "explore-heldout6", "title": "Site exploration: held-out portals (Phase 6 engine, first run)",
            "split": "Synthetic multi-page portals, held-out split",
            "description": "The honest measure of the Phase 6 engine: its first and only run on portals it had never seen, "
                           f"in {len(parts)} groups (each group's portals counted once; the confusion matrix sums the groups).",
            "metrics": metrics, "groups": [{"group": p["title"], "metrics": p["metrics"]} for p in parts], "rows": rows,
            "failures": [r for r in rows if r["outcome"] in ("fn", "fp")], "started_at": parts[0].get("started_at"),
            "reproduce": "uv run python -m accesspath.cli explore-bench --split heldout"}


def _compare(root: Path) -> dict[str, Any] | None:
    p = root / "compare-tools" / "COMPARE.md"
    try:
        text = p.read_text()
    except OSError:
        return None
    tables = _md_tables(text)
    found = tables[0] if tables else []
    clean = tables[1] if len(tables) > 1 else []
    sites = tables[2] if len(tables) > 2 else []
    head = next((ln for ln in text.splitlines() if ln.startswith("Barrier tasks scored")), "")
    return {"id": "real-sites", "title": "Real websites: keyboard barriers found, AccessPath vs automated checkers",
            "split": "Real sites, development data",
            "description": "Development data: these sites were used while building AccessPath, so its number is not a "
                           "held-out measure. The other tools never saw the answer key and were not tuned. " + head,
            "found": found, "clean_sites": clean, "sites": sites, "source": "reports/compare-tools/COMPARE.md",
            "reproduce": "uv run python -m accesspath.bench.compare_tools --score"}


def _live10(root: Path) -> dict[str, Any] | None:
    p = root / "live" / "live10-first" / "SCORE.md"
    try:
        text = p.read_text()
    except OSError:
        return None
    para = text.split("**Result", 1)[1].split("\n\n", 1)[0] if "**Result" in text else ""
    result = ("Result" + para).replace("\n", " ")
    tables = _md_tables(text)
    return {"id": "live10", "title": "Real websites, first run on unseen sites (live10)", "split": "Real sites, first run",
            "description": "One run of the frozen engine on six sites not used while building it, scored by rules written "
                           "before the run. It failed; the sites are development data since.",
            "result": result.replace("*", ""), "detection": tables[0] if tables else [],
            "false_positives": tables[1] if len(tables) > 1 else [], "source": "reports/live/live10-first/SCORE.md"}


def overview(root: Path) -> dict[str, Any]:
    blocks: list[dict[str, Any]] = []
    missing: list[str] = []
    for name, block in (
        ("scenario benchmark", _scenario(root)),
        ("exploration development", _explore(root / "explore" / "latest.json", "explore-dev", "Site exploration: development portals",
                                              "Synthetic multi-page portals, development split",
                                              "Synthetic portals used while building the engine (optimistic).")),
        ("exploration held-out (first engine)", _explore(root / "explore" / "heldout" / "latest.json", "explore-heldout",
                                                         "Site exploration: held-out portals (early engine)",
                                                         "Synthetic multi-page portals, held-out split",
                                                         "Portals authored after that engine was frozen, run once.")),
        ("exploration held-out 6", _heldout6(root)),
        ("real-site comparison", _compare(root)),
        ("live10", _live10(root)),
    ):
        if block is None:
            missing.append(name)
        else:
            blocks.append(block)
    return {"available": bool(blocks), "blocks": blocks, "missing": missing}
