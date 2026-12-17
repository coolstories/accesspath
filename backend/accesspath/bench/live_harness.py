"""Live-site runs: the full exploration pipeline on real websites, in live-site mode (no write ever leaves the browser).

There is no ground truth on a real site. Each site's result is recorded whole (graph, tasks, verdicts, evidence,
intercepted submissions, blocked requests, cost) for checking afterwards; the summary separates what the engine could
not cover (crawl failures, robots.txt, bot walls, inconclusive tasks) from what it reported (barriers, passes).

Sites come from a YAML list written before the run: name, start URL, the path prefix under test, and why the site is
in the set. Results are written after every site, so a stopped run keeps what it measured."""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from accesspath.config import get_settings
from accesspath.deadline import Stalled, bounded
from accesspath.orchestrator import new_run_id
from accesspath.browser.pacing import paced_goto

KEY_LIMIT = ("key limit", "limit exceeded", "insufficient credits", "402")
SITE_DEADLINE_S = 60 * 60.0  # Phase 9: the slowest dev site took 26 min for the crawl and graph verdicts alone


def live_options(prefix: str | None, ceiling: float) -> Any:
    from accesspath.explore.pipeline import ExploreOptions

    # Real sites are larger than benchmark portals: the crawl and task ceilings are lower so that one site cannot take
    # the whole budget; what they leave out is recorded as unexplored (never dropped).
    # Phase 8i: the post-verdict stages (repairs) must end before the site deadline, with a margin to report.
    # Phase 9: the crawl is the one the dev benchmark measured (bench/dev_real.py: 25 states, depth 5, 14 actions per
    # state, 420 s), so the live run measures the configuration that was developed.
    return ExploreOptions(max_states=25, max_depth=5, max_actions_per_state=14, max_workflows=8, crawl_time_budget_s=420.0,
                          cost_ceiling_usd=ceiling,
                          operator_parallel=2, outcome_variants=4, option_variants=2, navigation_tasks=3,
                          source_repair=False, screenshots="failures", path_prefix=prefix,
                          finish_by=time.monotonic() + SITE_DEADLINE_S - 6 * 60)


def _short(s: Any, n: int = 220) -> str:
    return " ".join(str(s or "").split())[:n]


def summarize(entry: dict[str, Any]) -> dict[str, Any]:
    res = entry.get("result") or {}
    tasks = []
    for w in res.get("workflows") or []:
        wf = w.get("workflow") or {}
        rep = w.get("rehearsal") or {}
        tasks.append({"id": wf.get("id"), "name": wf.get("name"), "kind": wf.get("kind") or "task",
                      "page": urlsplit(wf.get("start_url") or "").path, "verdict": w.get("verdict"),
                      "confirmed": w.get("confirmed"), "reason": _short(w.get("verdict_reason"), 400),
                      "steps": [f"{s.get('action')} '{_short(s.get('target'), 50)}'" + (f" = '{_short(s.get('value'), 30)}'" if s.get("value") else "")
                                for s in wf.get("steps") or []],
                      "rehearsal": _short(rep.get("reason"), 200),
                      "alternative": _short(((w.get("alternative") or {}).get("name")) or "", 120),
                      "repair_verified": (w.get("repair") or {}).get("verified")})
    cov = res.get("coverage") or {}
    return {"site": entry["site"], "start": entry["start"], "error": entry.get("error"),
            "states": len((res.get("graph") or {}).get("states") or []),
            "tasks": tasks, "untested": [_short(u.get("reason"), 160) for u in res.get("untested") or []],
            "coverage": {k: cov.get(k) for k in ("tasks", "conclusive", "inconclusive", "unexplored", "ceilings_hit") if k in cov},
            "cost_usd": (res.get("cost") or {}).get("cost_usd"), "duration_s": res.get("duration_s"),
            # Bot protection is tracked apart from accessibility: a site or task that ended on an interstitial.
            "bot_protection": entry.get("bot_protection"),
            "bot_protected_tasks": [t["name"] for t in tasks if "bot protection" in (t["reason"] or "")]}


def _md(run: dict[str, Any]) -> str:
    out = ["# AccessPath on live websites", "", f"Engine {run.get('commit', '')}; started "
           f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(run['started_at']))}; live-site mode (no write sent).", ""]
    for s in run["sites"]:
        sm = s["summary"]
        out += [f"## {sm['site']}", "", f"`{sm['start']}` — states {sm['states']}, cost ${sm['cost_usd'] or 0:.3f}, "
                f"{sm['duration_s']} s" + (f", **error: {sm['error']}**" if sm["error"] else ""), ""]
        if sm.get("bot_protection"):
            out += [f"**Blocked by bot protection** (not an accessibility result): {sm['bot_protection']}", ""]
        if sm.get("bot_protected_tasks"):
            out += ["Tasks that ended on a bot-protection page (not accessibility results): "
                    + "; ".join(sm["bot_protected_tasks"]), ""]
        if sm["tasks"]:
            out += ["| Task | Page | Verdict | Reason |", "|---|---|---|---|"]
            for t in sm["tasks"]:
                out.append(f"| {t['name']} ({t['kind']}) | `{t['page']}` | {t['verdict']}{' (confirmed)' if t['confirmed'] else ''} "
                           f"| {t['reason'][:200].replace('|', '/')} |")
        if sm["untested"]:
            out += ["", "Unexplored: " + "; ".join(sm["untested"][:10])]
        out.append("")
    return "\n".join(out) + "\n"


async def run_live(sites_path: Path, out_dir: Path, only: list[str] | None = None, ceiling: float = 0.75) -> dict[str, Any]:
    from accesspath.browser.session import get_browser_manager, origin_of
    from accesspath.explore.pipeline import run_exploration
    from accesspath.llm.client import make_client

    sites = yaml.safe_load(sites_path.read_text())["sites"]
    settings = get_settings()
    settings.live = True
    settings.llm_cache = False
    out_dir.mkdir(parents=True, exist_ok=True)
    run: dict[str, Any] = {"kind": "live", "started_at": time.time(), "sites_file": str(sites_path), "ceiling_usd": ceiling,
                           "sites": []}
    try:
        for site in sites:
            if only and site["name"] not in only:
                continue
            settings.authorized_origins = [origin_of(site["start"]).rsplit(":", 1)[0] if origin_of(site["start"]).endswith(":443")
                                           else origin_of(site["start"])]
            eid = new_run_id()
            print(f"[{site['name']}] exploring {site['start']} (prefix {site.get('prefix') or '/'}) ...", flush=True)
            entry: dict[str, Any] = {"site": site["name"], "start": site["start"], "exploration_id": eid}
            try:
                # A hard per-site deadline: a page call that never returns costs one site, not the run (live2's
                # first run hung seven hours on one site). Where everything was waiting is kept for diagnosis.
                result = await bounded(run_exploration(eid, site["start"], make_client(),
                                                       live_options(site.get("prefix"), ceiling)), SITE_DEADLINE_S)
                entry["result"] = result
            except Stalled as st:
                stacks = "STUCK WORK, THEN EVERY PENDING TASK:\n" + st.where
                (out_dir / f"{site['name']}-stall.txt").write_text(stacks)
                entry["error"] = (f"stalled: the exploration had not finished after {SITE_DEADLINE_S / 60:.0f} min "
                                  f"and was stopped (where it waited: {site['name']}-stall.txt)")
                entry["result"] = {}
            except Exception as exc:  # recorded, never dropped
                entry["error"] = f"{exc.__class__.__name__}: {str(exc)[:300]}"
                entry["result"] = {}
            if entry.get("error") or not (entry["result"].get("graph") or {}).get("states"):
                entry["bot_protection"] = await start_page_challenge(site["start"])
            entry["summary"] = summarize(entry)
            run["sites"].append(entry)
            sm = entry["summary"]
            print(f"[{site['name']}] states={sm['states']} tasks={len(sm['tasks'])} verdicts="
                  f"{dict(Counter(t['verdict'] for t in sm['tasks']))} cost=${sm['cost_usd'] or 0:.3f} "
                  f"time={sm['duration_s']}s {sm['error'] or ''}", flush=True)
            (out_dir / "latest.json").write_text(json.dumps(run, indent=1, default=str))
            (out_dir / "latest.md").write_text(_md(run))
            errors = " ".join(str(c.get("error") or "") for c in (entry["result"].get("llm_calls") or [])).lower()
            if any(k in errors or k in str(entry.get("error") or "").lower() for k in KEY_LIMIT):
                run["stopped"] = "the OpenRouter key's spend limit was reached: run stopped (void from this site on)"
                print(run["stopped"], flush=True)
                break
    finally:
        try:
            await bounded(get_browser_manager().close(), 60)
        except Stalled:
            print("the browser did not close in 60 s", flush=True)
    run["finished_at"] = time.time()
    (out_dir / "latest.json").write_text(json.dumps(run, indent=1, default=str))
    (out_dir / "latest.md").write_text(_md(run))
    return run


async def start_page_challenge(start: str) -> str | None:
    """Load the start page once (live mode, read-only) and name the bot-protection interstitial it shows, if any."""
    from accesspath.browser.botwall import bot_challenge
    from accesspath.browser.session import get_browser_manager, origin_of

    try:
        async with get_browser_manager().isolated_context({origin_of(start)}, "/", read_only=True) as (_c, page, _l):
            resp = await paced_goto(page, start, wait_until="load", timeout=20000)
            await page.wait_for_timeout(3000)
            return bot_challenge(await page.title(), await page.inner_text("body", timeout=5000),
                                 resp.status if resp is not None else None)
    except Exception:  # noqa: BLE001 - unreachable: not a bot wall, the site error stands
        return None


async def crawl_only(start: str, prefix: str | None) -> dict[str, Any]:
    """No AI: the crawl alone in live-site mode (to check a site loads and what the guard blocks)."""
    from accesspath.browser.session import get_browser_manager, origin_of
    from accesspath.explore.crawler import CrawlLimits, Crawler

    settings = get_settings()
    settings.live = True
    o = origin_of(start)
    settings.authorized_origins = [o.rsplit(":", 1)[0] if o.endswith(":443") else o]
    from accesspath.browser.session import authorized_origins

    try:
        c = Crawler(start, authorized_origins(), prefix or "/", CrawlLimits(max_states=6, max_depth=2, time_budget_s=90))
        g = await c.run()
        return {"states": [(s.url, s.title) for s in g.states][:10], "stats": g.stats,
                "unexplored": Counter(u["reason"][:60] for u in g.unexplored).most_common(8)}
    finally:
        await get_browser_manager().close()


__all__ = ["run_live", "crawl_only", "live_options", "summarize"]
