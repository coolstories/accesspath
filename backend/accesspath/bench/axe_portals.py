"""axe-core baseline on the exploration portals (T25 comparison).

axe is given every labelled workflow page directly (it does not have to discover them, which favours
it) and runs on the page as loaded, plus once more after every pointer-revealed state is impossible to
reach without interaction, so only the loaded state is scanned. A page is predicted "blocked" when axe
reports a violation of the given severity. Two variants are scored:
* lenient: any serious or critical violation;
* keyboard: any violation of a rule tagged for keyboard operability (WCAG 2.1.1/2.1.2 / cat.keyboard).
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from accesspath.bench.explore_harness import load_explore_truth
from accesspath.browser.session import authorized_origins, get_browser_manager
from accesspath.config import get_settings
from accesspath.evaluator.instrument import Evaluator

KEYBOARD_TAGS = {"wcag211", "wcag212", "cat.keyboard"}


def _score(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    tp = sum(1 for r in rows if r["blocked"] and r[key])
    fp = sum(1 for r in rows if not r["blocked"] and r[key])
    fn = sum(1 for r in rows if r["blocked"] and not r[key])
    tn = sum(1 for r in rows if not r["blocked"] and not r[key])
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "recall": round(tp / (tp + fn), 3) if tp + fn else None}


async def run(split: str, truth_path: Path | None = None) -> dict[str, Any]:
    truth = load_explore_truth(truth_path)
    splits = set(split.split(","))
    origin = get_settings().bench_origin
    rows: list[dict[str, Any]] = []
    manager = get_browser_manager()
    for portal, t in sorted(truth.items()):
        if "all" not in splits and t["split"] not in splits:
            continue
        for page_path, label in t["workflow_pages"].items():
            async with manager.isolated_context(authorized_origins(), "/sites/", read_only=True) as (ctx, page, _l):
                await page.goto(origin + page_path + "?run=axe-baseline", wait_until="load")
                res = await Evaluator(page, ctx).run_axe()
            v = res.get("violations", [])
            rows.append({
                "portal": portal, "split": t["split"], "page": page_path, "blocked": bool(label["blocked"]),
                "rules": sorted({x["id"] for x in v}),
                "lenient": any(x.get("impact") in {"serious", "critical"} for x in v),
                "keyboard": any(KEYBOARD_TAGS & set(x.get("tags", [])) for x in v),
                "error": res.get("error"),
            })
    return {"kind": "axe_portal_baseline", "axe": "4.10.3", "split": split, "finished_at": time.time(), "pages": rows,
            "lenient": _score(rows, "lenient"), "keyboard": _score(rows, "keyboard")}


async def main(args: Any) -> int:
    from accesspath.bench.server import BenchServer

    s = get_settings()
    server = BenchServer(s.bench_host, s.bench_port).start()
    try:
        result = await run(args.split, Path(args.truth) if args.truth else None)
    finally:
        await get_browser_manager().close()
        server.stop()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = f"axe-{args.split.replace(',', '+')}.json"
    (out / name).write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result[k] for k in ("lenient", "keyboard")}, indent=1))
    for r in result["pages"]:
        print(f"{r['page']:45} blocked={r['blocked']!s:5} lenient={r['lenient']!s:5} keyboard={r['keyboard']!s:5} {','.join(r['rules'])}")
    print(f"wrote {out / name}")
    return 0
