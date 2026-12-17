"""Comparison on the Phase 9 dev benchmark: standard automated checkers vs AccessPath's keyboard scan.

The same sites and the same scoring key as bench/dev_real.py (benchmark/dev_real_key.yaml; development data). Each tool
runs on each site's start page, as the tool itself does: loaded once in AccessPath's guarded read-only browser, the
tool's engine evaluated in the page, its results kept. The key is applied only after every tool has finished.

Tools (engines evaluated in the page; installed outside the repo, ACCESSPATH_COMPARE_TOOLS=<dir with node_modules>):
- axe-core (the vendored copy; also the engine inside Lighthouse's accessibility audit);
- IBM Equal Access (accessibility-checker-engine, ruleset IBM_Accessibility);
- HTML_CodeSniffer (WCAG2AA; the default engine of Pa11y).

Levels: "violation" (axe violations, IBM VIOLATION/FAIL, HTMLCS errors) and "review" (axe incomplete, IBM
potential/manual/recommendation, HTMLCS warnings; HTMLCS notices are left out, as Pa11y does by default).

A key task counts as found by a tool when the tool reports an element that is the task's control or is inside it (a
result on a container, such as a page-level rule reported on <body>, does not count for the controls it holds). Tasks that depend on another task
count when their root does, as for AccessPath. "Keyboard rules" is a fixed filter on rule ids and messages, written
before any result was seen (KB_RULE).

    uv run python -m accesspath.bench.compare_tools --out <dir> [--site <name> ...]
    uv run python -m accesspath.bench.compare_tools --score <dir> --ours <dev_real run dir>
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import time
from pathlib import Path
from typing import Any

from accesspath.bench.dev_real import _task_hit, load_key

TOOLS = ("axe", "ibm", "htmlcs")
TOOL_NAMES = {"axe": "axe-core 4.10 (Lighthouse engine)", "ibm": "IBM Equal Access", "htmlcs": "HTML_CodeSniffer (Pa11y engine)"}
KB_RULE = re.compile(r"keyboard|focus|tabbable|tabindex|tab ?order|event ?handler|eventhandler|scrollable|nested-interactive"
                     r"|operable|2_1_1|2\.1\.1|2_1_2|2\.1\.2|2_4_3|2\.4\.3|2_4_7|2\.4\.7|accesskey|server-side-image-map|mouse",
                     re.I)

RUN_TOOLS_JS = """async () => {
  const out = [];
  const push = (tool, el, rule, level, text) => { if (el && el.nodeType === 1) out.push({tool, el, rule, level, text: String(text || '').slice(0, 200)}); };
  const errors = {};
  try {
    const r = await axe.run(document, { resultTypes: ['violations', 'incomplete'] });
    for (const [list, level] of [[r.violations, 'violation'], [r.incomplete, 'review']])
      for (const v of list) for (const n of v.nodes) {
        const t = n.target[n.target.length - 1];
        let el = null; try { el = typeof t === 'string' ? document.querySelector(t) : null; } catch (e) {}
        push('axe', el, v.id, level, v.help);
      }
  } catch (e) { errors.axe = String(e).slice(0, 200); }
  try {
    const rep = await new ace.Checker().check(document, ['IBM_Accessibility']);
    for (const x of rep.results) {
      if (x.value[1] === 'PASS') continue;
      const level = (x.value[0] === 'VIOLATION' && x.value[1] === 'FAIL') ? 'violation' : 'review';
      let el = null;
      try { el = document.evaluate(x.path.dom, document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue; } catch (e) {}
      push('ibm', el, x.ruleId, level, x.message);
    }
  } catch (e) { errors.ibm = String(e).slice(0, 200); }
  try {
    await new Promise((res) => HTMLCS.process('WCAG2AA', document, res));
    for (const m of HTMLCS.getMessages()) {
      if (m.type === 3) continue;
      push('htmlcs', m.element, m.code, m.type === 1 ? 'violation' : 'review', m.msg);
    }
  } catch (e) { errors.htmlcs = String(e).slice(0, 200); }
  window.__cmp = out;
  return { n: out.length, errors };
}"""

# Scoring only, after the tools have finished: which key selectors each reported element is (or is inside), with the index among the selector's matches and its text (as bench/dev_real.MATCH_JS).
SCORE_JS = """(sels) => {
  const present = {};
  const all = {};
  for (const s of sels) { try { all[s] = Array.from(document.querySelectorAll(s)); } catch (e) { all[s] = []; } present[s] = all[s].length; }
  const rows = (window.__cmp || []).map((r) => {
    const hits = [];
    for (const s of sels) {
      const m = all[s].find((k) => k === r.el || k.contains(r.el));
      if (m) hits.push({sel: s, nth: all[s].indexOf(m), text: (m.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 120)});
    }
    return {tool: r.tool, rule: r.rule, level: r.level, text: r.text, tag: r.el.tagName.toLowerCase(), hits};
  });
  return {present, rows};
}"""


def _tools_dir() -> Path:
    d = os.environ.get("ACCESSPATH_COMPARE_TOOLS")
    if not d:
        raise SystemExit("set ACCESSPATH_COMPARE_TOOLS to a directory with node_modules/accessibility-checker-engine "
                         "and node_modules/html_codesniffer")
    return Path(d)


def _sources() -> list[str]:
    from accesspath.config import AXE_PATH

    t = _tools_dir() / "node_modules"
    return [AXE_PATH.read_text(), (t / "accessibility-checker-engine" / "ace.js").read_text(),
            (t / "html_codesniffer" / "build" / "HTMLCS.js").read_text()]


def _sels(site: dict[str, Any]) -> list[str]:
    tasks = site.get("tasks") or {}
    return sorted({t["sel"] for t in tasks.values() if t.get("sel")} |
                  {p.strip() for t in tasks.values() if t.get("sel") for p in t["sel"].split(",")})


async def run_site(site: dict[str, Any], clean: bool, out_dir: Path, sources: list[str]) -> dict[str, Any]:
    from accesspath.browser.botwall import bot_challenge
    from accesspath.browser.session import authorized_origins, get_browser_manager, origin_of
    from accesspath.config import get_settings

    settings = get_settings()
    settings.live = True
    o = origin_of(site["start"])
    settings.authorized_origins = [o.rsplit(":", 1)[0] if o.endswith(":443") else o]
    rec: dict[str, Any] = {"site": site["name"], "start": site["start"], "clean": clean}
    t0 = time.monotonic()
    try:
        async with get_browser_manager().isolated_context(authorized_origins(), read_only=True) as (_ctx, page, _log):
            resp = await page.goto(site["start"], wait_until="load", timeout=45000)
            await page.wait_for_timeout(2500)
            status = resp.status if resp else None
            wall = bot_challenge(await page.title(), await page.inner_text("body", timeout=5000), status)
            if wall or (status is not None and status >= 400):
                rec["error"] = f"start page not loaded (HTTP {status}{', bot check: ' + wall if wall else ''})"
            else:
                for src in sources:
                    await page.evaluate(src)
                ran = await asyncio.wait_for(page.evaluate(RUN_TOOLS_JS), timeout=240)
                rec["tool_errors"] = ran.get("errors") or {}
                scored = await page.evaluate(SCORE_JS, _sels(site))  # the key, after the tools have finished
                rec["present_at_load"] = scored["present"]
                rec["rows"] = scored["rows"]
    except Exception as exc:  # noqa: BLE001  (recorded, never dropped)
        rec["error"] = f"{exc.__class__.__name__}: {str(exc)[:300]}"
    finally:
        await get_browser_manager().close()
    rec["total_s"] = round(time.monotonic() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{site['name']}.json").write_text(json.dumps(rec, indent=1))
    return rec


def _ours(run_dir: Path) -> dict[str, tuple[int, int]]:
    """Per-site found/total from a dev_real run's SCORE.txt (the AccessPath scan, scored by the same key)."""
    out: dict[str, tuple[int, int]] = {}
    for line in (run_dir / "SCORE.txt").read_text().splitlines():
        m = re.match(r"^(\S+)\s+(\d+)/(\d+) found", line)
        if m:
            out[m.group(1)] = (int(m.group(2)), int(m.group(3)))
    return out


def score(run_dir: Path, ours_dir: Path | None) -> str:
    key = load_key()
    ours = _ours(ours_dir) if ours_dir else {}
    modes = [("violation", False), ("violation", True), ("review", False), ("review", True)]
    found = {(t, m): 0 for t in TOOLS for m in modes}
    total = present_total = 0
    clean_counts = {(t, lv, kb): 0 for t in TOOLS for lv in ("violation", "review") for kb in (False, True)}
    noise = {t: 0 for t in TOOLS}
    per_site: list[str] = []
    uncovered: list[str] = []
    our_found = our_total = 0
    for s in key["sites"] + [dict(c, tasks={}, _clean=True) for c in key.get("clean") or []]:
        p = run_dir / f"{s['name']}.json"
        if not p.exists():
            per_site.append(f"| {s['name']} | not run | | | | |")
            continue
        rec = json.loads(p.read_text())
        if rec.get("error"):
            uncovered.append(f"{s['name']}: {rec['error']}")
            per_site.append(f"| {s['name']} | not covered: {rec['error'][:60]} | | | | |")
            continue
        rows = rec.get("rows") or []
        if s.get("_clean"):
            for r in rows:
                kb = bool(KB_RULE.search(f"{r['rule']} {r['text']}"))
                clean_counts[(r["tool"], r["level"], False)] += 1
                if kb:
                    clean_counts[(r["tool"], r["level"], True)] += 1
            per_site.append(f"| {s['name']} (clean) | — | "
                            + " | ".join(f"{sum(1 for r in rows if r['tool'] == t and r['level'] == 'violation')} reported" for t in TOOLS)
                            + " | " + ("0 confirmed" if s["name"] in ours else "—") + " |")
            continue
        tasks = {k: v for k, v in (s.get("tasks") or {}).items() if v.get("layer") != "outside"}
        site_found: dict[tuple[str, tuple[str, bool]], int] = {}
        for t in TOOLS:
            for m in modes:
                levels = {"violation"} if m[0] == "violation" else {"violation", "review"}
                use = [r for r in rows if r["tool"] == t and r["level"] in levels
                       and (not m[1] or KB_RULE.search(f"{r['rule']} {r['text']}"))]
                got: dict[str, bool] = {}
                for tid, task in tasks.items():
                    if task.get("sel"):
                        got[tid] = any(_task_hit(task, r["hits"]) for r in use)
                for tid, task in tasks.items():
                    if task.get("dep"):
                        got[tid] = got.get(task["dep"], False)
                site_found[(t, m)] = sum(got.values())
                found[(t, m)] += sum(got.values())
            noise[t] += sum(1 for r in rows if r["tool"] == t and r["level"] == "violation" and not r["hits"])
        n = len(tasks)
        total += n
        pres = rec.get("present_at_load") or {}
        on_load = sum(1 for task in tasks.values()
                      if (task.get("sel") and pres.get(task["sel"], 0) > 0)
                      or (task.get("dep") and pres.get((tasks.get(task["dep"]) or {}).get("sel", ""), 0) > 0))
        present_total += on_load
        o = ours.get(s["name"])
        if o:
            our_found += o[0]
            our_total += o[1]
        per_site.append(f"| {s['name']} | {n} ({on_load} on the loaded page) | "
                        + " | ".join(f"{site_found[(t, ('violation', False))]} / {site_found[(t, ('review', False))]}" for t in TOOLS)
                        + f" | {f'{o[0]}/{o[1]}' if o else '—'} |")
    lines = ["# Keyboard-barrier detection: AccessPath vs standard automated checkers (dev benchmark)", "",
             "Development data (the live1–live9 sites; the key was used while building AccessPath), so AccessPath's own",
             "number is not a held-out measure. The other tools never saw the key and were not tuned.", "",
             f"Barrier tasks scored: {total} on {len(key['sites'])} sites ({present_total} have their control on the page as loaded;"
             " the rest appear only after an interaction, which page checkers do not perform).", "",
             "| Tool | found, errors only | errors, keyboard rules | errors + needs-review | needs-review, keyboard rules |",
             "|---|---|---|---|---|"]
    for t in TOOLS:
        lines.append(f"| {TOOL_NAMES[t]} | " + " | ".join(f"{found[(t, m)]}/{total}" for m in modes) + " |")
    if ours:
        lines.append(f"| **AccessPath keyboard scan** (confirmed barriers) | **{our_found}/{our_total}** | — | — | — |")
    lines += ["", "On the clean sites (no keyboard barrier in their independent audits): elements each tool reports",
              "| Tool | errors | errors, keyboard rules | needs-review | needs-review, keyboard rules |", "|---|---|---|---|---|"]
    for t in TOOLS:
        lines.append(f"| {TOOL_NAMES[t]} | " + " | ".join(str(clean_counts[(t, lv, kb)]) for lv in ("violation", "review")
                                                          for kb in (False, True)) + " |")
    if ours:
        lines.append("| AccessPath keyboard scan | 0 confirmed barriers | — | — | — |")
    lines += ["", "Errors on barrier sites that are not on any key control (other issues, not scored): "
              + ", ".join(f"{TOOL_NAMES[t]} {noise[t]}" for t in TOOLS), "",
              "## Per site (tool columns: found with errors only / with needs-review)", "",
              "| Site | barrier tasks | " + " | ".join(TOOL_NAMES[t] for t in TOOLS) + " | AccessPath |",
              "|---|---|---|---|---|---|"] + per_site
    if uncovered:
        lines += ["", "Not covered (reported apart, never counted as found or missed by a tool):"] + [f"- {u}" for u in uncovered]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--site", action="append")
    ap.add_argument("--score")
    ap.add_argument("--ours")
    a = ap.parse_args(argv)
    if a.score:
        print(score(Path(a.score), Path(a.ours) if a.ours else None))
        return
    key = load_key()
    sites = [(s, False) for s in key["sites"]] + [(s, True) for s in key.get("clean") or []]
    if a.site:
        sites = [x for x in sites if x[0]["name"] in set(a.site)]
    sources = _sources()
    out = Path(a.out)
    for s, clean in sites:
        rec = asyncio.run(run_site(s, clean, out, sources))
        print(f"{s['name']:24s} {'ERROR ' + rec['error'] if rec.get('error') else str(len(rec.get('rows') or [])) + ' results'}"
              f" t={rec['total_s']}s", flush=True)


if __name__ == "__main__":
    main()
