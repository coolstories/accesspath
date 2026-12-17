"""Phase 9 dev benchmark on real sites (development data only: the live1-live9 sites and their independent references).

Runs the crawl and the keyboard-flow-graph verdicts (no AI, no spend) on one site, then scores the findings against
benchmark/dev_real_key.yaml, which maps each blocked reference task to the selector of the control the reference names.
The key is read here, after the engine has finished, and never by the engine.

    uv run python -m accesspath.bench.dev_real --site <name> --out <dir>
    uv run python -m accesspath.bench.dev_real --score <dir>
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any

import yaml

from accesspath.browser.scripts import wrap

KEY = Path(__file__).resolve().parents[3] / "benchmark" / "dev_real_key.yaml"

# For each finding's element: which key selectors it is (or is inside, or holds), with its index among the selector's
# matches (for "the third hint icon") and its text.
MATCH_JS = wrap("""
  const [fps, sels] = arg;
  const out = {};
  for (const f of fps) {
    const el = __AP.byFp(f);
    if (!el) { out[f] = null; continue; }
    const hits = [];
    for (const s of sels) {
      let all = [];
      try { all = Array.from(document.querySelectorAll(s)); } catch (e) { continue; }
      const m = all.find((x) => x === el || x.contains(el) || el.contains(x));
      if (m) hits.push({sel: s, nth: all.indexOf(m), text: (m.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 120)});
    }
    out[f] = hits;
  }
  return out;
""")


def load_key() -> dict[str, Any]:
    return yaml.safe_load(KEY.read_text())


def site_entry(name: str) -> tuple[dict[str, Any], bool]:
    key = load_key()
    for s in key["sites"]:
        if s["name"] == name:
            return s, False
    for s in key.get("clean") or []:
        if s["name"] == name:
            return s, True
    raise SystemExit(f"unknown dev site {name!r}")


async def run_site(name: str, out_dir: Path, time_budget_s: float = 420.0, max_states: int = 25) -> dict[str, Any]:
    from accesspath.browser.session import authorized_origins, get_browser_manager, origin_of
    from accesspath.config import get_settings
    from accesspath.explore import kfg
    from accesspath.explore.crawler import Crawler, CrawlLimits

    site, clean = site_entry(name)
    settings = get_settings()
    settings.live = True
    o = origin_of(site["start"])
    settings.authorized_origins = [o.rsplit(":", 1)[0] if o.endswith(":443") else o]
    t0 = time.monotonic()
    rec: dict[str, Any] = {"site": name, "start": site["start"], "clean": clean}
    try:
        crawler = Crawler(site["start"], authorized_origins(), site.get("prefix") or "/",
                          CrawlLimits(max_states=max_states, max_depth=5, time_budget_s=time_budget_s))
        graph = await crawler.run()
        rec["crawl_s"] = round(time.monotonic() - t0, 1)
        rec["states"] = len(graph.states)
        rec["edges"] = len(graph.edges)
        rec["error"] = (graph.stats or {}).get("error")
        rec["unexplored"] = [f"{u.get('state')}|{(u.get('label') or '')[:50]}|{u.get('reason')}" for u in graph.unexplored]
        findings = await kfg.graph_verdicts(crawler) if graph.states else []
        rec["verdict_s"] = round(time.monotonic() - t0 - rec["crawl_s"], 1)
        # Which key controls each finding is (scoring only; the engine is finished).
        sels = sorted({t["sel"] for t in (site.get("tasks") or {}).values() if t.get("sel")} |
                      {p.strip() for t in (site.get("tasks") or {}).values() if t.get("sel") for p in t["sel"].split(",")})
        by_state: dict[str, list[str]] = {}
        for f in findings:
            by_state.setdefault(f["workflow"]["state"], []).append(f["workflow"]["steps"][0]["anchor"])
        matches: dict[str, Any] = {}
        # Also every control of every state that a key selector names, with its class and whether it was probed:
        # the diagnosis of a miss (never seen, never probed, probed and passed).
        probed = {(e.source, e.control_fp): e for e in graph.edges}
        seen_ctl: list[dict[str, Any]] = []
        if sels:
            for st in graph.states:
                fps = list(dict.fromkeys(by_state.get(st.id, []) + [c.fp for c in crawler.snapshots[st.id].controls]))
                # The same relocation the engine uses on a page that moves its parts between loads (scoring only).
                from accesspath.explore import crawler as _cm
                _cm._TRACKED.set(tuple((c.fp, (c.tag or "").lower(), (c.name or c.text or "").strip())
                                       for c in crawler.snapshots[st.id].controls if c.tag and (c.name or c.text)))
                m = None
                for _try in range(2):  # a page load that fails once is tried again; a failure is recorded, never dropped
                    async with crawler._open(crawler.recipes[st.id], keyboard=False) as (page, _ex, ok):
                        if not ok:
                            continue
                        try:
                            m = await page.evaluate(MATCH_JS, [fps, sels])
                        except Exception:
                            m = None
                    if m is not None:
                        break
                if m is None:
                    rec.setdefault("score_open_failed", []).append(st.id)
                    continue
                for fp, hits in (m or {}).items():
                    if not hits:
                        continue
                    if fp in by_state.get(st.id, []):
                        matches[f"{st.id}|{fp}"] = hits
                    e = probed.get((st.id, fp))
                    seen_ctl.append({"state": st.id, "fp": fp, "hits": hits,
                                     "class": list(crawler.classes.get((st.id, fp), ("", ""))),
                                     "probed": e is not None,
                                     "edge": None if e is None else {"kind": e.kind, "how": e.how, "kb_reach": e.keyboard_reachable,
                                                                     "kb_ok": e.keyboard_ok, "note": e.note}})
        rec["recipes"] = {sid: {"url": r.url, "steps": [list(x) for x in r.steps]} for sid, r in crawler.recipes.items()}
        rec["edges_all"] = [{"id": e.id, "src": e.source, "tgt": e.target, "kind": e.kind, "how": e.how, "label": e.label,
                             "fp": e.control_fp, "kb_reach": e.keyboard_reachable, "kb_ok": e.keyboard_ok, "note": e.note,
                             "shown": list(getattr(e, "shown_fps", []) or [])[:12]}
                            for e in graph.edges if e.note is None or "not probed" not in e.note]
        rec["findings"] = [{"verdict": f["verdict"], "name": f["workflow"]["name"], "state": f["workflow"]["state"],
                            "fp": f["workflow"]["steps"][0]["anchor"], "reason": f["verdict_reason"], "kfg": f["kfg"],
                            "match": matches.get(f"{f['workflow']['state']}|{f['workflow']['steps'][0]['anchor']}")}
                           for f in findings]
        rec["key_controls"] = seen_ctl
    except Exception as exc:  # noqa: BLE001  (recorded, never dropped)
        rec["error"] = f"{exc.__class__.__name__}: {str(exc)[:300]}"
    finally:
        await get_browser_manager().close()
    rec["total_s"] = round(time.monotonic() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.json").write_text(json.dumps(rec, indent=1, default=str))
    return rec


def _task_hit(task: dict[str, Any], match: list[dict[str, Any]] | None) -> bool:
    if not match or not task.get("sel"):
        return False
    parts = {p.strip() for p in task["sel"].split(",")} | {task["sel"]}
    for h in match:
        if h["sel"] not in parts:
            continue
        if "nth" in task and h["sel"] == task["sel"] and h["nth"] != task["nth"]:
            continue
        if task.get("text") and task["text"].lower() not in (h.get("text") or "").lower():
            continue
        return True
    return False


def _why_missed(task: dict[str, Any], rec: dict[str, Any]) -> str:
    """The stage that lost a missed task (Phase 7 rule: discovery, planning, execution, verification; coverage apart)."""
    budget_states = {u.split("|", 1)[0] for u in rec.get("unexplored") or [] if "time budget" in u and "state was probed" in u}
    for f in rec.get("findings") or []:
        if f["verdict"] != "barrier_confirmed" and _task_hit(task, f.get("match")):
            if f["state"] in budget_states:
                return f"coverage: its state {f['state']} was not probed before the time budget ran out ({f['verdict']})"
            return f"verification: {f['verdict']} ({(f.get('reason') or '')[:90]})"
    for k in rec.get("key_controls") or []:
        if not _task_hit(task, k.get("hits")):
            continue
        if k["state"] in budget_states and not k["probed"]:
            return f"coverage: its state {k['state']} was not probed before the time budget ran out"
        if not k["probed"]:
            why = next((u.split("|", 2)[2] for u in rec.get("unexplored") or [] if u.startswith(k["state"] + "|")), "")
            return f"planning: seen in {k['state']}, not probed ({why[:80] or 'no record'})"
        e = k.get("edge") or {}
        if e.get("kb_ok"):
            return f"execution: the keyboard check passed ({(e.get('note') or '')[:80]})"
        return f"verification: probed, failed by keyboard, no confirmed finding ({(e.get('note') or '')[:80]})"
    return "discovery: never seen in any state"


def score(run_dir: Path) -> dict[str, Any]:
    key = load_key()
    total = found = outside = uncovered = 0
    fps_all: list[str] = []
    lines: list[str] = []
    for s in key["sites"] + [dict(c, tasks={}) for c in key.get("clean") or []]:
        p = run_dir / f"{s['name']}.json"
        if not p.exists():
            lines.append(f"{s['name']:24s} NOT RUN")
            continue
        rec = json.loads(p.read_text())
        if rec.get("error") and not rec.get("states"):
            # Coverage, not detection: the site gave the engine nothing to test (reported apart, never as found).
            n = sum(1 for t in (s.get("tasks") or {}).values() if t.get("layer") != "outside")
            uncovered += n
            lines.append(f"{s['name']:24s} NOT COVERED ({n} tasks): {rec['error']}")
            continue
        conf = [f for f in rec.get("findings") or [] if f["verdict"] == "barrier_confirmed"]
        tasks = s.get("tasks") or {}
        got: dict[str, bool] = {}
        for tid, t in tasks.items():
            if t.get("layer") == "outside":
                continue
            if t.get("sel"):
                got[tid] = any(_task_hit(t, f.get("match")) for f in conf)
        for tid, t in tasks.items():
            if t.get("dep"):
                got[tid] = got.get(t["dep"], False)
        n_out = sum(1 for t in tasks.values() if t.get("layer") == "outside")
        outside += n_out
        total += len(got)
        found += sum(got.values())
        unmatched = [f for f in conf if not any(_task_hit(t, f.get("match")) for t in tasks.values())]
        fps_all += [f"{s['name']}: {f['name']} ({f['fp'][-60:]})" for f in unmatched]
        miss = [tid for tid, v in got.items() if not v]
        lines.append(f"{s['name']:24s} {sum(got.values())}/{len(got)} found"
                     f"{f' (+{n_out} outside)' if n_out else ''}  confirmed={len(conf)} unmatched={len(unmatched)} "
                     f"states={rec.get('states')} t={rec.get('total_s')}s {('ERROR ' + rec['error']) if rec.get('error') else ''}{(' SCORING-OPEN-FAILED ' + ','.join(rec['score_open_failed'])) if rec.get('score_open_failed') else ''}"
                     + "".join(f"\n{'':26s}missed: {m} <- {_why_missed(tasks[m], rec)}" for m in miss))
    lines.append(f"TOTAL recall {found}/{total} (+{outside} outside the graph layer, +{uncovered} on sites not covered); "
                 f"unmatched confirmed (hand-check): {len(fps_all)}")
    lines += ["  unmatched: " + x for x in fps_all]
    print("\n".join(lines))
    return {"found": found, "total": total, "unmatched": fps_all}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site")
    ap.add_argument("--out", default="dev_real_out")
    ap.add_argument("--score")
    ap.add_argument("--time", type=float, default=420.0)
    a = ap.parse_args(argv)
    if a.score:
        score(Path(a.score))
        return
    if not a.site:
        sys.exit("--site or --score")
    rec = asyncio.run(run_site(a.site, Path(a.out), a.time))
    conf = [f for f in rec.get("findings") or [] if f["verdict"] == "barrier_confirmed"]
    print(f"[{a.site}] states={rec.get('states')} findings={len(rec.get('findings') or [])} confirmed={len(conf)} "
          f"t={rec.get('total_s')}s {rec.get('error') or ''}")


if __name__ == "__main__":
    main()
