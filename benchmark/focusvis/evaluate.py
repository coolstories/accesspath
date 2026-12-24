"""Score AccessPath's focus-visibility check against a focus benchmark's ground truth.

Separation: the engine (accesspath.explore.focus.check_page) receives only the page URL. This script alone reads
truth.yaml, and only after the engine has returned; it maps the engine's controls to the truth controls by element
identity in a separate browser (the truth selector's element vs the element the engine's fingerprint names).

Usage (from backend/):  uv run python ../benchmark/focusvis/evaluate.py <set-dir> [--out results.json] [--only id,id]
Counts are reported raw. Nothing is excluded: a truth control the engine did not reach, did not test, or called
inconclusive stays in the denominator (a miss for positives).
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import http.server
import json
import socketserver
import sys
import threading
import time
from pathlib import Path
from typing import Any

import yaml

CLASSES = ["visible", "missing", "insufficient", "obscured", "inconclusive", "not_tested", "not_reached"]

def serve(root: Path) -> tuple[socketserver.TCPServer, int]:
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a: object) -> None:
            pass

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


async def fps_for(url: str, selectors: list[dict]) -> list[str | None]:
    """The engine's fingerprint of each truth selector's element, computed with the engine's own fp function in a
    browser the engine never sees. Truth selectors are Playwright CSS selectors (they pierce open shadow roots);
    `frame` names the iframe they are evaluated in."""
    from playwright.async_api import async_playwright

    from accesspath.browser.scripts import wrap

    fp_fn = wrap("window.__AP_FP = (el) => __AP.fp(el); return true;")
    out: list[str | None] = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 800})
        await pg.goto(url, wait_until="load")
        await pg.evaluate(fp_fn)
        for s in selectors:
            try:
                scope: Any = pg.frame_locator(s["frame"]) if s.get("frame") else pg
                in_frame = bool(s.get("frame"))
                # "host >>> inner": inner is inside host's shadow root (Playwright CSS pierces it) or, when host is an
                # iframe, inside that frame's document.
                parts = s["selector"].split(" >>> ")
                prefix = ""
                for part in parts[:-1]:
                    tag = await scope.locator(prefix + part).first.evaluate("(e) => e.tagName", timeout=3000)
                    if tag == "IFRAME":
                        scope, prefix, in_frame = scope.frame_locator(prefix + part), "", True
                    else:
                        prefix += part + " "
                loc = scope.locator(prefix + parts[-1]).first
                if in_frame:
                    # The fp function lives in the top page: hand it the element through the frame's window.
                    fp = await loc.evaluate("(el) => window.top.__AP_FP(el)", timeout=3000)
                else:
                    fp = await loc.evaluate("(el) => window.__AP_FP(el)", timeout=3000)
            except Exception:  # noqa: BLE001 - not found: the control stays in the denominator as not reached
                fp = None
            out.append(fp)
        await b.close()
    return out


def score(rows: list[dict]) -> dict:
    def pr(pos: str, confirmed_only: bool) -> dict:
        tp = fp = fn = tn = 0
        for r in rows:
            truth_pos = r["expected"] == pos
            pred = r["predicted"] == pos and (not confirmed_only or r.get("confirmed"))
            accept_pos = pos in r.get("accept", [])
            if truth_pos and pred:
                tp += 1
            elif truth_pos and not pred:
                fn += 1
            elif pred and not truth_pos and not accept_pos:
                fp += 1
            elif pred and accept_pos:
                tp += 0  # an accepted alternative answer: neither a false positive nor counted as found
            else:
                tn += 1
        prec = tp / (tp + fp) if tp + fp else None
        rec = tp / (tp + fn) if tp + fn else None
        f1 = 2 * prec * rec / (prec + rec) if prec and rec else None
        return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": prec, "recall": rec, "f1": f1}

    confusion: dict[str, dict[str, int]] = {}
    for r in rows:
        confusion.setdefault(r["expected"], {}).setdefault(r["predicted"], 0)
        confusion[r["expected"]][r["predicted"]] += 1
    exact = sum(1 for r in rows if r["predicted"] == r["expected"])
    accepted = sum(1 for r in rows if r["predicted"] != r["expected"] and r["predicted"] in r.get("accept", []))
    return {
        "controls": len(rows), "exact": exact, "accepted_alternative": accepted,
        "inconclusive": sum(1 for r in rows if r["predicted"] == "inconclusive"),
        "not_tested_or_not_reached": sum(1 for r in rows if r["predicted"] in ("not_tested", "not_reached")),
        "missing_all": pr("missing", False), "missing_confirmed": pr("missing", True),
        "obscured": pr("obscured", False), "insufficient": pr("insufficient", False),
        "visible_as_pass": pr("visible", False),
        "confusion": confusion,
    }


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set_dir")
    ap.add_argument("--out")
    ap.add_argument("--only")
    a = ap.parse_args()
    root = Path(a.set_dir).resolve()
    srv, port = serve(root)
    from accesspath.browser.session import get_browser_manager
    from accesspath.explore.focus import check_page

    only = set(a.only.split(",")) if a.only else None
    scen_ids = sorted(d.name for d in root.iterdir() if d.is_dir() and (d / "index.html").exists())
    if only:
        scen_ids = [s for s in scen_ids if s in only]
    engine: dict[str, dict] = {}
    times: dict[str, float] = {}
    try:
        # 1. The engine, with nothing but each page's address.
        for sid in scen_ids:
            t0 = time.monotonic()
            try:
                engine[sid] = await check_page(f"http://127.0.0.1:{port}/{sid}/index.html")
            except Exception as e:  # noqa: BLE001 - recorded, never hidden
                engine[sid] = {"error": f"{type(e).__name__}: {e}", "controls": [], "findings": []}
            times[sid] = round(time.monotonic() - t0, 2)
            print(f"  {sid}: {len(engine[sid].get('controls', []))} controls in {times[sid]}s", file=sys.stderr)
    finally:
        await get_browser_manager().close()
    # 2. Only now the truth.
    truth = yaml.safe_load((root / "truth.yaml").read_text())
    rows: list[dict] = []
    unlabelled: list[dict] = []
    for sc in truth["scenarios"]:
        sid = sc["id"]
        if sid not in engine:
            continue
        sels = [{"selector": c["selector"], "frame": c.get("frame")} for c in sc["controls"]]
        fps = await fps_for(f"http://127.0.0.1:{port}/{sid}/index.html", sels)
        by_fp = {c["fp"]: c for c in engine[sid].get("controls", [])}
        matched = set()
        for c, fp in zip(sc["controls"], fps):
            e = by_fp.get(fp) if fp else None
            if e is not None:
                matched.add(fp)
            rows.append({"scenario": sid, "selector": c["selector"], "name": c.get("name"), "expected": c["expected"],
                         "accept": c.get("accept", []), "predicted": (e or {}).get("result") or "not_reached",
                         "confirmed": bool((e or {}).get("confirmed")), "reason": (e or {}).get("reason", ""),
                         "evidence": (e or {}).get("evidence")})
        for fp, e in by_fp.items():
            if fp not in matched:
                unlabelled.append({"scenario": sid, "fp": fp, "name": e.get("name"), "predicted": e.get("result")})
    srv.shutdown()
    res = {"set": truth.get("set"), "when": time.strftime("%Y-%m-%d %H:%M:%S"), "scenarios": len(scen_ids),
           "score": score(rows), "rows": rows, "unlabelled_engine_controls": unlabelled,
           "seconds": times, "median_seconds": sorted(times.values())[len(times) // 2] if times else None,
           "errors": {k: v["error"] for k, v in engine.items() if v.get("error")}}
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text)
    s = res["score"]
    print(json.dumps({k: s[k] for k in ("controls", "exact", "accepted_alternative", "inconclusive", "not_tested_or_not_reached")}))
    for k in ("missing_all", "missing_confirmed", "obscured", "insufficient", "visible_as_pass"):
        print(k, json.dumps(s[k]))
    print("confusion (expected -> predicted):", json.dumps(s["confusion"]))
    wrong = [r for r in rows if r["predicted"] != r["expected"] and r["predicted"] not in r["accept"]]
    for r in wrong:
        print(f"  WRONG {r['scenario']:28} {r['name'] or r['selector']!s:30.30} expected {r['expected']:12} got {r['predicted']:12} {r['reason'][:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
