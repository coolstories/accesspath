"""Exploration benchmark: autonomous runs on the synthetic portals, scored against explore_truth.yaml.

Every exploration that was started is reported, including failed or cancelled ones. Metrics:
* discovery: workflow pages found (recall) and discovered workflows that map to a labelled page (precision);
* barrier detection per labelled workflow page (confirmed barrier on the page vs. label);
* graph: keyboard-unreachable pages found vs. labelled;
* alternatives: for blocked pages, whether the alternative found is the labelled one (or none when none exists);
* repairs: confirmed barriers whose AI repair verified in the sandbox;
* cost: real tokens, calls, cache hits and USD reported by the provider; wall time.
Ground truth is loaded only here, after the explorations have finished.
"""

from __future__ import annotations

import json
from collections import Counter
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from accesspath.config import BENCHMARK_DIR, ROOT_DIR, get_settings
from accesspath.orchestrator import new_run_id


def load_explore_truth(path: Path | None = None) -> dict[str, Any]:
    data = yaml.safe_load((path or BENCHMARK_DIR / "explore_truth.yaml").read_text())
    return data["portals"]


def _path(url: str) -> str:
    return urlsplit(url).path


def score_exploration(result: dict[str, Any], truth: dict[str, Any]) -> dict[str, Any]:
    pages = truth["workflow_pages"]
    # Navigation tasks (reach a page) are scored with the keyboard-unreachable pages, not as workflows of the page they
    # start from.
    workflows = [w for w in result.get("workflows") or [] if w["workflow"].get("kind") != "navigation"]
    by_page: dict[str, list[dict[str, Any]]] = {}
    for w in workflows:
        by_page.setdefault(_path(w["workflow"]["start_url"]), []).append(w)
    found = [p for p in pages if p in by_page]
    mapped = [w for w in workflows if _path(w["workflow"]["start_url"]) in pages]
    detection = []
    for page, label in pages.items():
        ws = by_page.get(page, [])
        predicted = any(w.get("confirmed") for w in ws)
        verdicts = sorted({w["verdict"] for w in ws})
        outcome = ("tp" if predicted else "fn") if label["blocked"] else ("fp" if predicted else "tn")
        entry: dict[str, Any] = {"page": page, "blocked": label["blocked"], "discovered": bool(ws), "verdicts": verdicts,
                                 "predicted_blocked": predicted, "outcome": outcome if ws else ("missed" if label["blocked"] else "not_discovered")}
        if label["blocked"]:
            confirmed = [w for w in ws if w.get("confirmed")]
            alts = [(w.get("alternative") or {}) for w in confirmed]
            alt_paths = {_path(a["start_url"]) for a in alts if a.get("start_url") and a.get("keyboard_completed")}
            expected = label.get("alternative")
            if confirmed:
                entry["alternative_expected"] = expected
                entry["alternative_found"] = sorted(alt_paths)
                entry["alternative_correct"] = (expected in alt_paths) if expected else not alt_paths
                preserved = [bool((a.get("outcome") or {}).get("outcome_preserved")) for a in alts if a.get("keyboard_completed")]
                if expected and preserved and "preserves_outcome" in label:
                    entry["outcome_label_match"] = any(p == label["preserves_outcome"] for p in preserved)
                costs = [a.get("extra_cost_usd") for a in alts if a.get("keyboard_completed")]
                if expected and costs:
                    entry["cost_found"] = max(c or 0.0 for c in costs)
                    entry["cost_expected"] = label.get("cost_usd", 0.0)
                repairs = [w.get("repair") or {} for w in confirmed]
                entry["repair_verified"] = any(r.get("verified") for r in repairs)
        detection.append(entry)
    graph = result.get("graph") or {}
    unreachable_pages = sorted({s["path"] for s in graph.get("states", []) if s.get("reveal_fp") is None and s.get("keyboard_reached") is False})
    truth_unreach = set(truth.get("keyboard_unreachable_pages") or [])
    journey = result.get("journey") or {}
    confirmed_unreach = sorted({n["path"] for n in journey.get("nodes", [])
                                if n.get("kind") == "page" and n.get("status") in {"blocked", "blocked_upstream"}})
    counts = {k: sum(1 for d in detection if d["outcome"] == k) for k in ("tp", "fp", "fn", "tn", "missed", "not_discovered")}
    return {
        "discovery_recall": round(len(found) / len(pages), 3) if pages else None,
        "discovery_precision": round(len(mapped) / len(workflows), 3) if workflows else None,
        "workflows_discovered": len(workflows),
        "workflow_pages": len(pages),
        "pages_found": found,
        "detection": detection,
        "counts": counts,
        "unreachable_found": unreachable_pages,
        "unreachable_expected": sorted(truth_unreach),
        "unreachable_tp": len(truth_unreach & set(unreachable_pages)),
        "unreachable_fp": len(set(unreachable_pages) - truth_unreach),
        "unreachable_fn": len(truth_unreach - set(unreachable_pages)),
        # Phase 4: pages the journey map reports as blocked (confirmed by a navigation task, or behind one).
        "unreachable_confirmed": confirmed_unreach,
        "unreachable_confirmed_tp": len(truth_unreach & set(confirmed_unreach)),
        "unreachable_confirmed_fp": len(set(confirmed_unreach) - truth_unreach),
        "unreachable_confirmed_fn": len(truth_unreach - set(confirmed_unreach)),
        "verdicts": {v: sum(1 for w in workflows if w["verdict"] == v) for v in sorted({w["verdict"] for w in workflows})},
        "investigations": sum(1 for w in workflows if w.get("investigation")),
        "investigation_revisions": sum(1 for w in workflows if (w.get("investigation") or {}).get("revised")),
        "revisions_resolved": sum(1 for w in workflows if (w.get("investigation") or {}).get("revised") and w["verdict"] != "inconclusive"),
        "unconfirmed_on_repeat": sum(1 for w in workflows if any(a["kind"] == "repeat" for a in w.get("attempts", [])) and not w.get("confirmed")),
    }


def _aggregate(scored: list[dict[str, Any]]) -> dict[str, Any]:
    if not scored:
        return {}
    tp = sum(s["score"]["counts"]["tp"] for s in scored)
    fp = sum(s["score"]["counts"]["fp"] for s in scored)
    fn = sum(s["score"]["counts"]["fn"] + s["score"]["counts"]["missed"] for s in scored)
    tn = sum(s["score"]["counts"]["tn"] for s in scored)
    det = [d for s in scored for d in s["score"]["detection"]]
    alt = [d for d in det if "alternative_correct" in d]
    rep = [d for d in det if "repair_verified" in d]
    cost = [s["result"].get("cost") or {} for s in scored]
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    return {
        "explorations": len(scored),
        "errors": sum(1 for s in scored if s.get("error")),
        "discovery_recall": round(sum(s["score"]["discovery_recall"] or 0 for s in scored) / len(scored), 3),
        "discovery_precision": round(sum(s["score"]["discovery_precision"] or 0 for s in scored) / len(scored), 3),
        "barrier": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 3) if prec is not None else None,
                    "recall": round(rec, 3) if rec is not None else None,
                    "f1": round(2 * prec * rec / (prec + rec), 3) if prec and rec else None},
        "unreachable": {"tp": sum(s["score"]["unreachable_tp"] for s in scored), "fp": sum(s["score"]["unreachable_fp"] for s in scored),
                        "fn": sum(s["score"]["unreachable_fn"] for s in scored)},
        "unreachable_confirmed": {k: sum(s["score"].get(f"unreachable_confirmed_{k}", 0) for s in scored) for k in ("tp", "fp", "fn")},
        "alternatives_correct": f"{sum(1 for d in alt if d['alternative_correct'])}/{len(alt)}",
        "repairs_verified": f"{sum(1 for d in rep if d['repair_verified'])}/{len(rep)}",
        "investigation_revisions": sum(s["score"]["investigation_revisions"] for s in scored),
        "revisions_resolved": sum(s["score"]["revisions_resolved"] for s in scored),
        "unconfirmed_on_repeat": sum(s["score"]["unconfirmed_on_repeat"] for s in scored),
        "llm_calls": sum(c.get("calls", 0) for c in cost),
        "llm_cached_calls": sum(c.get("cached_calls", 0) for c in cost),
        "llm_input_tokens": sum(c.get("input_tokens", 0) for c in cost),
        "llm_output_tokens": sum(c.get("output_tokens", 0) for c in cost),
        "llm_cost_usd": round(sum(c.get("cost_usd", 0.0) for c in cost), 6),
        "mean_cost_usd_per_exploration": round(sum(c.get("cost_usd", 0.0) for c in cost) / len(scored), 6),
        "mean_duration_s": round(sum(s["result"].get("duration_s") or 0 for s in scored) / len(scored), 1),
        "max_cost_usd_per_exploration": round(max((c.get("cost_usd", 0.0) for c in cost), default=0.0), 6),
        "models": sorted({m for c in cost for m in c.get("models", [])}),
        # Phase 5 coverage: evidence categories over all tested/unexplored tasks, and how often each ceiling was reached.
        "evidence_categories": dict(sum((Counter((s["result"].get("coverage") or {}).get("workflow_status_counts") or {})
                                         for s in scored), Counter())),
        "ceilings_hit": dict(Counter(h for s in scored for h in
                                     (((s["result"].get("coverage") or {}).get("budget") or {}).get("ceilings_hit") or []))),
        "mean_states": round(sum(len((s["result"].get("graph") or {}).get("states") or []) for s in scored) / len(scored), 1),
    }


def _coverage_line(cov: dict[str, Any]) -> str:
    """Evidence categories and budget ceilings reached, for the progress log (Phase 5 reports coverage explicitly)."""
    counts = cov.get("workflow_status_counts") or {}
    hit = (cov.get("budget") or {}).get("ceilings_hit")
    return (",".join(f"{k}:{v}" for k, v in sorted(counts.items())) or "-") + f" ceilings={'+'.join(hit) if hit else 'none'}"


ABLATIONS = {
    # T25 ablation ladder. Each level adds one family of mechanisms to the previous one.
    "semantic": dict(pointer_evidence=False, hover=False, in_form_reveals=False, vision=False, ai_second_pass=False,
                     investigate=False, option_variants=0, operator=False, equivalence=False, outcome_variants=0),
    "events": dict(pointer_evidence=True, hover=False, in_form_reveals=False, vision=False, ai_second_pass=False,
                   investigate=False, option_variants=0, operator=False, equivalence=False, outcome_variants=0),
    "dynamic": dict(pointer_evidence=True, hover=True, in_form_reveals=True, vision=False, ai_second_pass=False,
                    investigate=False, option_variants=4, operator=False, equivalence=False, outcome_variants=0),
    "multimodal": dict(pointer_evidence=True, hover=True, in_form_reveals=True, vision=True, ai_second_pass=False,
                       investigate=False, option_variants=4, operator=False, equivalence=False, outcome_variants=0),
    # Phase 3's full configuration (no operator), kept for the Phase 4 comparison.
    "full-no-operator": dict(pointer_evidence=True, hover=True, in_form_reveals=True, vision=True, ai_second_pass=True,
                             investigate=True, option_variants=4, operator=False, equivalence=False, outcome_variants=0),
    # Phase 4's full configuration on today's engine (fixed ceilings, no equivalence search, no outcome variants).
    "full-phase4": dict(pointer_evidence=True, hover=True, in_form_reveals=True, vision=True, ai_second_pass=True,
                        investigate=True, option_variants=4, operator=True, equivalence=False, outcome_variants=0,
                        max_states=18, max_workflows=12, crawl_time_budget_s=180.0),
    "full": dict(pointer_evidence=True, hover=True, in_form_reveals=True, vision=True, ai_second_pass=True,
                 investigate=True, option_variants=4, operator=True),
}


def ablation_options(name: str) -> Any:
    from accesspath.explore.pipeline import ExploreOptions

    if name not in ABLATIONS:
        raise ValueError(f"unknown ablation {name!r}; choose from {', '.join(ABLATIONS)}")
    return ExploreOptions(screenshots="failures", **ABLATIONS[name])


async def run_explore_benchmark(*, split: str = "all", repeat: int = 1, only: list[str] | None = None,
                                cache: bool = False, progress: Any = print, ablation: str = "full",
                                truth_path: Path | None = None, partial_path: Path | None = None) -> dict[str, Any]:
    from accesspath.explore.pipeline import ExploreOptions, run_exploration
    from accesspath.llm.client import make_client

    truth = load_explore_truth(truth_path)
    splits = set(split.split(","))
    portals = [p for p, t in sorted(truth.items()) if ("all" in splits or t["split"] in splits) and (not only or p in only)]
    options = ablation_options(ablation)
    settings = get_settings()
    settings.llm_cache = cache  # benchmark runs measure fresh model behaviour unless --cache is given
    scored: list[dict[str, Any]] = []
    started = time.time()
    for rep in range(repeat):
        for portal in portals:
            t = truth[portal]
            eid = new_run_id()
            progress(f"[{portal} rep{rep}] exploring {t['start']} ...")
            entry: dict[str, Any] = {"portal": portal, "split": t["split"], "rep": rep, "exploration_id": eid, "ablation": ablation}
            try:
                client = make_client()
                result = await run_exploration(eid, settings.bench_origin + t["start"], client, options)
                entry["result"] = result
            except Exception as exc:  # recorded, never dropped
                entry["error"] = f"{exc.__class__.__name__}: {str(exc)[:300]}"
                entry["result"] = {"workflows": [], "graph": {}, "cost": {}}
            entry["score"] = score_exploration(entry["result"], t)
            s = entry["score"]
            progress(f"[{portal} rep{rep}] workflows={s['workflows_discovered']} recall={s['discovery_recall']} "
                     f"counts={s['counts']} cost=${(entry['result'].get('cost') or {}).get('cost_usd', 0):.5f} "
                     f"time={entry['result'].get('duration_s')}s "
                     f"coverage={_coverage_line(entry['result'].get('coverage') or {})} {entry.get('error') or ''}")
            scored.append(entry)
            if partial_path is not None:  # every finished run is kept even if the benchmark is stopped later
                partial_path.parent.mkdir(parents=True, exist_ok=True)
                partial_path.write_text(json.dumps({"kind": "exploration-partial", "started_at": started, "split": split,
                                                    "repeat": repeat, "cache": cache, "ablation": ablation,
                                                    "explorations": scored}, indent=1, default=str))
    metrics = {"all": _aggregate(scored)}
    for sp in sorted({s["split"] for s in scored}):
        sub = [s for s in scored if s["split"] == sp]
        if sub:
            metrics[sp] = _aggregate(sub)
    return {"kind": "exploration", "started_at": started, "finished_at": time.time(), "split": split, "repeat": repeat,
            "cache": cache, "ablation": ablation, "options": options.__dict__ if hasattr(options, "__dict__") else str(options), "explorations": scored, "metrics": metrics}


def _md(result: dict[str, Any]) -> str:
    out = ["# AccessPath exploration benchmark", "",
           f"Generated {time.strftime('%Y-%m-%d %H:%M', time.localtime(result['finished_at']))}; split `{result['split']}`, "
           f"repeat {result['repeat']}, response cache {'on' if result['cache'] else 'off'}.", ""]
    for name, m in result["metrics"].items():
        if not m:
            continue
        b = m["barrier"]
        out += [f"## {name}", "",
                "| Metric | Value |", "|---|---|",
                f"| Explorations (errors) | {m['explorations']} ({m['errors']}) |",
                f"| Workflow-page discovery recall / precision | {m['discovery_recall']} / {m['discovery_precision']} |",
                f"| Barrier TP / FP / FN / TN | {b['tp']} / {b['fp']} / {b['fn']} / {b['tn']} |",
                f"| Barrier precision / recall / F1 | {b['precision']} / {b['recall']} / {b['f1']} |",
                f"| Keyboard-unreachable pages TP / FP / FN | {m['unreachable']['tp']} / {m['unreachable']['fp']} / {m['unreachable']['fn']} |",
                f"| Unreachable pages confirmed (journey map, red) TP / FP / FN | {m['unreachable_confirmed']['tp']} / {m['unreachable_confirmed']['fp']} / {m['unreachable_confirmed']['fn']} |",
                f"| Alternatives correct | {m['alternatives_correct']} |",
                f"| Repairs verified (of confirmed barriers) | {m['repairs_verified']} |",
                f"| AI plan revisions (resolved to a conclusive verdict) | {m['investigation_revisions']} ({m['revisions_resolved']}) |",
                f"| Barriers not reproduced on repeat (downgraded) | {m['unconfirmed_on_repeat']} |",
                f"| LLM calls (cached) | {m['llm_calls']} ({m['llm_cached_calls']}) |",
                f"| Tokens in / out | {m['llm_input_tokens']} / {m['llm_output_tokens']} |",
                f"| LLM cost, total / per exploration (USD, provider-reported) | {m['llm_cost_usd']} / {m['mean_cost_usd_per_exploration']} |",
                f"| Mean wall time per exploration | {m['mean_duration_s']} s |",
                f"| Models | {', '.join(m['models'])} |", ""]
    out += ["## Per page", "", "| Portal | Rep | Page | Label | Discovered | Verdicts | Outcome | Alternative | Repair |", "|---|---|---|---|---|---|---|---|---|"]
    for e in result["explorations"]:
        for d in e["score"]["detection"]:
            alt = "" if "alternative_correct" not in d else ("correct" if d["alternative_correct"] else f"wrong ({d['alternative_found']})")
            rep = "" if "repair_verified" not in d else ("verified" if d["repair_verified"] else "not verified")
            out.append(f"| {e['portal']} | {e['rep']} | `{d['page']}` | {'blocked' if d['blocked'] else 'passable'} | "
                       f"{'yes' if d['discovered'] else 'no'} | {', '.join(d['verdicts'])} | {d['outcome']} | {alt} | {rep} |")
    return "\n".join(out) + "\n"


def write_explore_outputs(result: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(result["finished_at"]))
    stamp += f"-{result.get('ablation', 'full')}-{str(result.get('split', 'all')).replace(',', '+')}"
    text = json.dumps(result, indent=1, default=str)
    (out_dir / "latest.json").write_text(text)
    (out_dir / f"{stamp}.json").write_text(text)
    md = _md(result)
    (out_dir / "latest.md").write_text(md)
    (out_dir / f"{stamp}.md").write_text(md)


async def main(args: Any) -> int:
    from accesspath.bench.server import BenchServer
    from accesspath.browser.session import get_browser_manager

    settings = get_settings()
    server = BenchServer(settings.bench_host, settings.bench_port).start()
    try:
        result = await run_explore_benchmark(split=args.split, repeat=args.repeat, only=args.only, cache=args.cache,
                                             ablation=getattr(args, "ablation", "full"),
                                             truth_path=Path(args.truth) if getattr(args, "truth", None) else None,
                                             partial_path=Path(args.out) / f"partial-{time.strftime('%Y%m%d-%H%M%S')}.json")
    finally:
        await get_browser_manager().close()
        server.stop()
    out = Path(args.out)
    write_explore_outputs(result, out)
    print(_md(result))
    print(f"wrote {out}/latest.json and latest.md")
    return 0


__all__ = ["run_explore_benchmark", "score_exploration", "load_explore_truth", "ROOT_DIR"]
