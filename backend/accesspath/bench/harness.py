"""Benchmark harness: runs every scenario variant N times and scores AccessPath and an axe-core baseline.

Ground truth is read here (and only here, plus the results UI). It is never passed to the
orchestrator; the only ground-truth-derived input to a run is the culprit selector handed to the
*evaluator* as a probe, which is used solely to score the element-mapped axe baseline and finding
localization after the fact (tests/test_ground_truth_isolation.py checks the decision path).

Scoring unit: one differential run. All runs are scored, including errors, timeouts and
inconclusive results (a non-"barrier_confirmed" verdict is a negative prediction). Nothing is
excluded. Case-level majority results are reported alongside.
"""

from __future__ import annotations

import asyncio
import csv
import json
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from accesspath import __version__
from accesspath.analysis.retest import compare
from accesspath.bench.scenarios import GroundTruth, load_ground_truth, load_scenarios
from accesspath.config import ROOT_DIR, get_settings
from accesspath.models import DifferentialReport
from accesspath.orchestrator import run_differential

AXE_VERSION = "4.10.3"
SERIOUS = {"serious", "critical"}
SYSTEMS = ("accesspath", "baseline_strict", "baseline_lenient")


def _axe_flags(report: DifferentialReport, culprit: str | None) -> dict[str, Any]:
    rules_any, rules_serious, rules_culprit = set(), set(), set()
    for state in report.standard.axe_states:
        for v in state.get("violations", []):
            rules_any.add(v["id"])
            if v.get("impact") in SERIOUS:
                rules_serious.add(v["id"])
        if culprit:
            rules_culprit.update(state.get("probe_hits", {}).get(culprit, []))
    return {
        "axe_rules": sorted(rules_any),
        "axe_serious_rules": sorted(rules_serious),
        "axe_culprit_rules": sorted(rules_culprit),
        "baseline_lenient": bool(rules_serious),
        "baseline_strict": bool(rules_culprit) if culprit else None,
        "axe_states": len(report.standard.axe_states),
    }


def _localized(report: DifferentialReport, culprit: str | None) -> bool | None:
    """Did the blocking finding point at (or inside/around) the ground-truth culprit element?"""
    if not culprit:
        return None
    blocking = [f for f in report.findings if f.blocking]
    if not blocking:
        return None
    idx = blocking[0].step_index
    for s in report.keyboard.steps:
        if s.index == idx:
            overlap = s.evidence.get("evaluator", {}).get("probe_overlap", {})
            if culprit in overlap:
                return bool(overlap[culprit])
    return None


def _run_row(sid: str, variant: str, rep: int, gt: GroundTruth, report: DifferentialReport | None, error: str | None,
             elapsed: float) -> dict[str, Any]:
    truth = gt.variants[variant]
    row: dict[str, Any] = {
        "scenario_id": sid, "variant": variant, "rep": rep, "category": gt.category, "split": gt.split,
        "ground_truth_blocker": truth.keyboard_blocker, "expected_issues": list(truth.issues), "wall_time_s": round(elapsed, 2),
        "error": error,
    }
    if report is None:
        row.update({"verdict": "error", "accesspath": False, "baseline_lenient": False, "baseline_strict": None if not truth.culprit else False,
                    "standard_status": "error", "keyboard_status": "error", "standard_verified": None, "keyboard_verified": None,
                    "finding_kinds": [], "blocking_kinds": [], "nonblocking_kinds": [], "localized": None, "axe_rules": [],
                    "axe_serious_rules": [], "axe_culprit_rules": [], "axe_states": 0, "verdict_reason": error or ""})
        return row
    row.update({
        "run_id": report.run_id,
        "verdict": report.verdict,
        "verdict_reason": report.verdict_reason[:300],
        "accesspath": report.verdict == "barrier_confirmed",
        "standard_status": report.standard.status.value,
        "keyboard_status": report.keyboard.status.value,
        "standard_verified": report.standard.verification.verified if report.standard.verification else None,
        "keyboard_verified": report.keyboard.verification.verified if report.keyboard.verification else None,
        "finding_kinds": sorted({f.kind for f in report.findings}),
        "blocking_kinds": sorted({f.kind for f in report.findings if f.blocking}),
        "nonblocking_kinds": sorted({f.kind for f in report.findings if not f.blocking}),
        "localized": _localized(report, truth.culprit),
        "keyboard_key_presses": report.keyboard.key_presses,
        "policy_denials": len(report.keyboard.denials) + len(report.standard.denials),
        "llm_calls": report.metrics.get("llm_calls", 0),
        "llm_cost_usd": report.metrics.get("llm_cost_usd", 0.0),
        **_axe_flags(report, truth.culprit),
    })
    return row


def _confusion(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    scored = [r for r in rows if r.get(key) is not None]
    tp = sum(1 for r in scored if r[key] and r["ground_truth_blocker"])
    fp = sum(1 for r in scored if r[key] and not r["ground_truth_blocker"])
    fn = sum(1 for r in scored if not r[key] and r["ground_truth_blocker"])
    tn = sum(1 for r in scored if not r[key] and not r["ground_truth_blocker"])
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    f1 = 2 * prec * rec / (prec + rec) if prec and rec else (0.0 if prec is not None and rec is not None else None)
    acc_ctrl = [r for r in scored if r["category"] == "accessible_control"]
    fpr_acc = (sum(1 for r in acc_ctrl if r[key]) / len(acc_ctrl)) if acc_ctrl else None
    negatives = [r for r in scored if not r["ground_truth_blocker"]]
    fpr = (fp / len(negatives)) if negatives else None
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "scored_runs": len(scored), "precision": prec, "recall": rec, "f1": f1,
            "fpr_all_negatives": fpr, "fpr_accessible_controls": fpr_acc, "accessible_control_runs": len(acc_ctrl)}


def _metrics(rows: list[dict[str, Any]], repairs: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {"runs": len(rows)}
    for system in SYSTEMS:
        out[system] = _confusion(rows, system)
    verdicts = Counter(r["verdict"] for r in rows)
    out["verdicts"] = dict(verdicts)
    out["accesspath"]["inconclusive"] = sum(v for k, v in verdicts.items() if k not in {"barrier_confirmed", "no_barrier"})
    out["completion"] = {
        "standard_rate": _rate(rows, lambda r: r["standard_status"] == "completed"),
        "keyboard_rate": _rate(rows, lambda r: r["keyboard_status"] == "completed"),
        "keyboard_rate_on_passable": _rate([r for r in rows if not r["ground_truth_blocker"]], lambda r: r["keyboard_status"] == "completed"),
        "keyboard_rate_on_blockers": _rate([r for r in rows if r["ground_truth_blocker"]], lambda r: r["keyboard_status"] == "completed"),
    }
    times = [r["wall_time_s"] for r in rows]
    out["avg_run_time_s"] = statistics.mean(times) if times else None
    out["median_run_time_s"] = statistics.median(times) if times else None
    by_case: dict[tuple[str, str], list[str]] = defaultdict(list)
    for r in rows:
        by_case[(r["scenario_id"], r["variant"])].append(r["verdict"])
    consistent = [len(set(v)) == 1 for v in by_case.values()]
    out["reliability"] = {"cases": len(by_case), "consistent_cases": sum(consistent),
                          "consistent_rate": (sum(consistent) / len(consistent)) if consistent else None}
    loc = [r["localized"] for r in rows if r["accesspath"] and r["ground_truth_blocker"] and r["localized"] is not None]
    out["localization"] = {"evaluated": len(loc), "correct": sum(loc), "rate": (sum(loc) / len(loc)) if loc else None}
    issue_rows = [r for r in rows if r["expected_issues"]]
    hits = sum(1 for r in issue_rows if set(r["expected_issues"]) <= set(r["nonblocking_kinds"]))
    clean = [r for r in rows if not r["expected_issues"] and not r["ground_truth_blocker"]]
    spurious = sum(1 for r in clean if r["nonblocking_kinds"])
    out["non_blocking"] = {"expected_runs": len(issue_rows), "detected_runs": hits,
                           "recall": (hits / len(issue_rows)) if issue_rows else None,
                           "clean_runs": len(clean), "runs_with_spurious_issue": spurious,
                           "spurious_rate": (spurious / len(clean)) if clean else None}
    eligible = [p for p in repairs if p["original_verdict"] == "barrier_confirmed"]
    out["repair"] = {"pairs": len(repairs), "eligible": len(eligible), "verified": sum(1 for p in eligible if p["verified_fix"]),
                     "rate": (sum(1 for p in eligible if p["verified_fix"]) / len(eligible)) if eligible else None}
    out["llm"] = {"calls": sum(r.get("llm_calls", 0) for r in rows), "cost_usd": sum(r.get("llm_cost_usd", 0.0) for r in rows)}
    return out


def _rate(rows: list[dict[str, Any]], pred: Any) -> float | None:
    return (sum(1 for r in rows if pred(r)) / len(rows)) if rows else None


def _case_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        grouped[(r["scenario_id"], r["variant"])].append(r)
    out = []
    for (sid, variant), rs in sorted(grouped.items()):
        verdicts = Counter(r["verdict"] for r in rs)
        majority = verdicts.most_common(1)[0][0]
        gt_blocker = rs[0]["ground_truth_blocker"]
        predicted = majority == "barrier_confirmed"
        out.append({
            "scenario_id": sid, "variant": variant, "category": rs[0]["category"], "split": rs[0]["split"],
            "ground_truth_blocker": gt_blocker, "expected_issues": rs[0]["expected_issues"],
            "verdicts": dict(verdicts), "majority_verdict": majority, "consistent": len(verdicts) == 1,
            "correct": predicted == gt_blocker,
            "issues_detected": sorted(set().union(*[set(r["nonblocking_kinds"]) for r in rs])),
            "baseline_strict": None if rs[0]["baseline_strict"] is None else sum(bool(r["baseline_strict"]) for r in rs) * 2 > len(rs),
            "baseline_lenient": sum(bool(r["baseline_lenient"]) for r in rs) * 2 > len(rs),
            "axe_rules": sorted(set().union(*[set(r["axe_rules"]) for r in rs])),
            "standard_status": Counter(r["standard_status"] for r in rs).most_common(1)[0][0],
            "keyboard_status": Counter(r["keyboard_status"] for r in rs).most_common(1)[0][0],
            "reason": rs[0].get("verdict_reason", ""),
            "avg_time_s": round(statistics.mean(r["wall_time_s"] for r in rs), 2),
        })
    return out


def _fmt(v: Any) -> str:
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return f"{v * 100:.1f}%" if v <= 1.0 else f"{v:.2f}"
    return str(v)


def _markdown(result: dict[str, Any]) -> str:
    m = result["metrics"]
    lines = [
        "# AccessPath benchmark results",
        "",
        f"Generated {time.strftime('%Y-%m-%d %H:%M:%S %Z', time.localtime(result['generated_at']))} by `accesspath bench` "
        f"(AccessPath {result['accesspath_version']}, axe-core {result['axe_version']}).",
        f"{result['scenario_count']} scenarios, {result['case_count']} cases, {result['repeat']} repetitions, "
        f"{m['runs']} differential runs. Split filter: `{result['split']}`. Total wall time {result['total_wall_time_s']:.0f} s.",
        "",
        "Unit of scoring: one differential run. Positive = ground truth says a keyboard-only user cannot complete the task.",
        "AccessPath predicts positive only for `barrier_confirmed`; every other verdict (including errors) counts as negative.",
        "",
    ]
    for scope, mm in [("All cases", m)] + [(f"Split: {k}", v) for k, v in m.get("by_split", {}).items()]:
        lines += [f"## {scope}", "", "| System | TP | FP | FN | TN | Precision | Recall | F1 | FPR (all negatives) | FPR (accessible controls) |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for key, label in [("accesspath", "AccessPath (differential)"), ("baseline_strict", "axe-core, element-mapped"),
                           ("baseline_lenient", "axe-core, any serious/critical")]:
            s = mm[key]
            lines.append(f"| {label} | {s['tp']} | {s['fp']} | {s['fn']} | {s['tn']} | {_fmt(s['precision'])} | {_fmt(s['recall'])} | "
                         f"{_fmt(s['f1'])} | {_fmt(s['fpr_all_negatives'])} | {_fmt(s['fpr_accessible_controls'])} |")
        c = mm["completion"]
        lines += ["", f"- Standard agent completion: {_fmt(c['standard_rate'])}; keyboard agent completion: {_fmt(c['keyboard_rate'])} "
                  f"(on passable cases {_fmt(c['keyboard_rate_on_passable'])}, on blocker cases {_fmt(c['keyboard_rate_on_blockers'])})",
                  f"- Verdicts: {', '.join(f'{k}={v}' for k, v in sorted(mm['verdicts'].items()))}; inconclusive or other non-decisive: {mm['accesspath']['inconclusive']}",
                  f"- Verdict consistency across repetitions: {mm['reliability']['consistent_cases']}/{mm['reliability']['cases']} cases",
                  f"- Blocking-finding localization (finding element overlaps the labelled culprit): {mm['localization']['correct']}/{mm['localization']['evaluated']}",
                  f"- Non-blocking issues: detected in {mm['non_blocking']['detected_runs']}/{mm['non_blocking']['expected_runs']} expected runs; "
                  f"spurious non-blocking findings in {mm['non_blocking']['runs_with_spurious_issue']}/{mm['non_blocking']['clean_runs']} clean runs",
                  f"- Repair verification: {mm['repair']['verified']}/{mm['repair']['eligible']} eligible broken/fixed pairs verified",
                  f"- Average run time: {_fmt(mm['avg_run_time_s'])} s (median {_fmt(mm['median_run_time_s'])} s)",
                  f"- LLM calls: {mm['llm']['calls']}, cost ${mm['llm']['cost_usd']:.2f}", ""]
    lines += ["## Per case (majority verdict over repetitions)", "",
              "| Scenario | Variant | Category | Split | Truth | Verdicts | Correct | axe mapped / any | Std / Kb status |", "|---|---|---|---|---|---|---|---|---|"]
    for c in result["cases"]:
        v = ", ".join(f"{k}x{n}" for k, n in c["verdicts"].items())
        lines.append(f"| {c['scenario_id']} | {c['variant']} | {c['category']} | {c['split']} | {'blocker' if c['ground_truth_blocker'] else 'passable'} | "
                     f"{v} | {'yes' if c['correct'] else '**no**'} | {_fmt(c['baseline_strict'])} / {c['baseline_lenient']} | {c['standard_status']} / {c['keyboard_status']} |")
    wrong = [c for c in result["cases"] if not c["correct"] or not c["consistent"]]
    if wrong:
        lines += ["", "## Incorrect or unstable cases", ""]
        for c in wrong:
            lines.append(f"- `{c['scenario_id']}` / {c['variant']}: verdicts {c['verdicts']}. Reason (first run): {c['reason']}")
    return "\n".join(lines) + "\n"


async def run_benchmark(*, repeat: int = 3, split: str = "all", only: list[str] | None = None, concurrency: int = 3,
                        out_dir: Path | None = None, progress: Any = print) -> dict[str, Any]:
    scenarios, truth = load_scenarios(), load_ground_truth()
    cases = [(sid, v) for sid, gt in sorted(truth.items()) if (split == "all" or gt.split == split) and (not only or sid in only)
             for v in gt.variants]
    sem = asyncio.Semaphore(max(1, concurrency))
    reports: dict[tuple[str, str, int], DifferentialReport] = {}
    rows: list[dict[str, Any]] = []
    runs_dir = ROOT_DIR / "reports" / "runs"
    started = time.time()
    done = 0

    async def one(sid: str, variant: str, rep: int) -> None:
        nonlocal done
        async with sem:
            gt = truth[sid]
            culprit = gt.variants[variant].culprit
            t0 = time.monotonic()
            report, error = None, None
            try:
                report = await run_differential(scenarios[sid].task(variant), variant=variant, scenario_id=sid, screenshots="failures",
                                                axe=True, evaluator_probes=[culprit] if culprit else None, artifacts_root=runs_dir)
                reports[(sid, variant, rep)] = report
            except Exception as exc:  # recorded, never dropped
                error = f"{exc.__class__.__name__}: {str(exc)[:200]}"
            row = _run_row(sid, variant, rep, gt, report, error, time.monotonic() - t0)
            rows.append(row)
            done += 1
            progress(f"[{done}/{len(cases) * repeat}] {sid}:{variant} rep{rep} -> {row['verdict']} "
                     f"(truth: {'blocker' if row['ground_truth_blocker'] else 'passable'}) {row['wall_time_s']}s")

    await asyncio.gather(*(one(sid, v, r) for r in range(repeat) for sid, v in cases))
    rows.sort(key=lambda r: (r["scenario_id"], r["variant"], r["rep"]))

    repairs: list[dict[str, Any]] = []
    for sid, gt in sorted(truth.items()):
        if (sid, "broken") not in cases or (sid, "fixed") not in cases or not gt.variants["broken"].keyboard_blocker:
            continue
        for rep in range(repeat):
            orig, fixed = reports.get((sid, "broken", rep)), reports.get((sid, "fixed", rep))
            repro = reports.get((sid, "broken", (rep + 1) % repeat)) if repeat > 1 else None
            if orig is None or fixed is None:
                repairs.append({"scenario_id": sid, "rep": rep, "original_verdict": orig.verdict if orig else "error",
                                "verified_fix": False, "summary": "missing run"})
                continue
            cmp = compare(orig, repro, fixed)
            repairs.append({"scenario_id": sid, "rep": rep, "split": gt.split, "original_verdict": orig.verdict,
                            "verified_fix": cmp["verified_fix"], "barrier_reproduced": cmp["barrier_reproduced"],
                            "barrier_resolved": cmp["barrier_resolved"], "regressions": len(cmp["regressions"]), "summary": cmp["summary"]})

    metrics = _metrics(rows, repairs)
    metrics["by_split"] = {}
    for sp in ("dev", "heldout"):
        sub_rows = [r for r in rows if r["split"] == sp]
        if sub_rows:
            metrics["by_split"][sp] = _metrics(sub_rows, [p for p in repairs if p.get("split") == sp])
    metrics["by_category"] = {cat: _metrics([r for r in rows if r["category"] == cat], [])
                              for cat in sorted({r["category"] for r in rows})}
    result = {
        "generated_at": time.time(),
        "accesspath_version": __version__,
        "axe_version": AXE_VERSION,
        "repeat": repeat,
        "split": split,
        "scenario_count": len({sid for sid, _ in cases}),
        "case_count": len(cases),
        "total_wall_time_s": time.time() - started,
        "concurrency": concurrency,
        "metrics": metrics,
        "cases": _case_table(rows),
        "repairs": repairs,
        "runs": rows,
    }
    if out_dir is not None:
        write_outputs(result, out_dir)
    return result


def write_outputs(result: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(result["generated_at"]))
    for name in ("latest", stamp):
        (out_dir / f"{name}.json").write_text(json.dumps(result, indent=1, default=str))
    md = _markdown(result)
    (out_dir / "latest.md").write_text(md)
    (out_dir / f"{stamp}.md").write_text(md)
    run_fields = ["scenario_id", "variant", "rep", "category", "split", "ground_truth_blocker", "verdict", "accesspath",
                  "baseline_strict", "baseline_lenient", "standard_status", "keyboard_status", "standard_verified",
                  "keyboard_verified", "blocking_kinds", "nonblocking_kinds", "localized", "axe_serious_rules",
                  "axe_culprit_rules", "wall_time_s", "llm_calls", "llm_cost_usd", "error", "verdict_reason"]
    with (out_dir / "runs.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=run_fields, extrasaction="ignore")
        w.writeheader()
        for r in result["runs"]:
            w.writerow({k: (";".join(v) if isinstance(v, list) else v) for k, v in r.items()})
    case_fields = ["scenario_id", "variant", "category", "split", "ground_truth_blocker", "majority_verdict", "correct",
                   "consistent", "baseline_strict", "baseline_lenient", "standard_status", "keyboard_status", "avg_time_s"]
    with (out_dir / "cases.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=case_fields, extrasaction="ignore")
        w.writeheader()
        for c in result["cases"]:
            w.writerow(c)


async def main(args: Any) -> int:
    from accesspath.bench.server import BenchServer
    from accesspath.browser.session import get_browser_manager

    settings = get_settings()
    server = BenchServer(settings.bench_host, settings.bench_port).start()
    try:
        result = await run_benchmark(repeat=args.repeat, split=args.split, only=args.only, concurrency=args.concurrency,
                                     out_dir=Path(args.out))
    finally:
        await get_browser_manager().close()
        server.stop()
    print()
    print(_markdown(result).split("## Per case")[0])
    print(f"Reports written to {args.out}")
    return 0
