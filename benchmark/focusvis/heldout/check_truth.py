"""Structural check for the focusvis held-out set.

Serves this directory over http.server on a free port, opens every scenario in
Chromium and asserts that:
  * every truth selector matches exactly one element (in the page, or inside
    the same-origin iframe named by the control's `frame` field);
  * every element reached by real Tab presses (at most 40) is labelled in truth
    (the active element is read through open shadow roots and same-origin
    iframes);
  * every truth control is reached by Tab unless it says `reachable: false`.

It does not judge whether focus is perceivable; it only checks the labels line
up with the pages.

Run:  cd backend && uv run python ../benchmark/focusvis/heldout/check_truth.py
"""
from __future__ import annotations

import functools
import http.server
import socket
import sys
import threading
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
MAX_TABS = 40
VALID = {"visible", "missing", "insufficient", "obscured"}

DEEP_ACTIVE = """() => {
  let a = document.activeElement;
  for (let i = 0; i < 20 && a; i++) {
    if (a.shadowRoot && a.shadowRoot.activeElement) { a = a.shadowRoot.activeElement; continue; }
    if (a.tagName === 'IFRAME') {
      let d = null;
      try { d = a.contentDocument; } catch (e) { d = null; }
      if (d && d.activeElement && d.activeElement !== d.body) { a = d.activeElement; continue; }
    }
    break;
  }
  if (!a || a === document.body || a === document.documentElement) return null;
  const idx = (typeof a.__truthIdx === 'number') ? a.__truthIdx : -1;
  let desc = a.tagName.toLowerCase();
  if (a.id) desc += '#' + a.id;
  if (a.className && typeof a.className === 'string') desc += '.' + a.className.trim().split(/\\s+/).join('.');
  const txt = (a.getAttribute('aria-label') || a.textContent || '').trim().slice(0, 40);
  return {idx: idx, desc: desc + ' "' + txt + '"'};
}"""


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serve(port: int) -> http.server.ThreadingHTTPServer:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):  # noqa: D401
            pass

    handler = functools.partial(Quiet, directory=str(HERE))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def locate(page, ctl):
    if ctl.get("frame"):
        return page.frame_locator(ctl["frame"]).locator(ctl["selector"])
    return page.locator(ctl["selector"])


def check_scenario(page, base: str, sc: dict) -> list[str]:
    errs: list[str] = []
    sid = sc["id"]
    ctls = sc.get("controls") or []
    if not (2 <= len(ctls) <= 7):
        errs.append(f"{sid}: {len(ctls)} controls (expected 2-7)")
    page.goto(f"{base}/{sid}/index.html", wait_until="load")
    page.wait_for_timeout(400)
    for i, ctl in enumerate(ctls):
        exp = ctl.get("expected")
        if exp not in VALID:
            errs.append(f"{sid}: {ctl['selector']}: bad expected {exp!r}")
        for a in ctl.get("accept") or []:
            if a not in VALID | {"inconclusive"}:
                errs.append(f"{sid}: {ctl['selector']}: bad accept {a!r}")
        loc = locate(page, ctl)
        n = loc.count()
        if n != 1:
            errs.append(f"{sid}: selector {ctl['selector']!r} matches {n} elements")
            continue
        loc.evaluate("(el, i) => { el.__truthIdx = i; }", i)

    reached: list[int] = []
    seen_desc: list[str] = []
    nulls = 0  # consecutive presses that left focus on the body / browser UI
    for _ in range(MAX_TABS):
        page.keyboard.press("Tab")
        page.wait_for_timeout(30)
        info = page.evaluate(DEEP_ACTIVE)
        if info is None:
            # Focus left the document (past the last stop) or is on the body.
            # Keep going once: Chromium may start sequential navigation part-way
            # down a scrolled page, so stops above it are only met after wrapping.
            nulls += 1
            if nulls >= 3:
                break
            continue
        nulls = 0
        if info["idx"] < 0:
            errs.append(f"{sid}: Tab reached unlabelled element {info['desc']}")
            seen_desc.append(info["desc"])
            if seen_desc.count(info["desc"]) > 1:
                break
            continue
        if info["idx"] in reached:
            break  # wrapped around
        reached.append(info["idx"])

    for i, ctl in enumerate(ctls):
        want = ctl.get("reachable", True)
        got = i in reached
        if want and not got:
            errs.append(f"{sid}: truth control {ctl['selector']!r} not reached by Tab")
        if not want and got:
            errs.append(f"{sid}: {ctl['selector']!r} marked reachable: false but was reached")
    order = ", ".join(ctls[i]["name"] for i in reached)
    print(f"  {sid}: {len(ctls)} controls, {len(reached)} tab stops [{order}]" + ("" if not errs else "  <-- ERRORS"))
    return errs


def main() -> int:
    truth = yaml.safe_load((HERE / "truth.yaml").read_text())
    scenarios = truth["scenarios"]
    ids = [s["id"] for s in scenarios]
    errs: list[str] = []
    if len(set(ids)) != len(ids):
        errs.append("duplicate scenario ids")
    for sid in ids:
        if not (HERE / sid / "index.html").is_file():
            errs.append(f"{sid}: index.html missing on disk")
    port = free_port()
    httpd = serve(port)
    base = f"http://127.0.0.1:{port}"
    external: list[str] = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1280, "height": 720})
            page = ctx.new_page()
            page.on("request", lambda r: external.append(r.url) if not r.url.startswith((base, "about:", "data:")) else None)
            print(f"focusvis held-out: {len(scenarios)} scenarios")
            for sc in scenarios:
                errs.extend(check_scenario(page, base, sc))
            browser.close()
    finally:
        httpd.shutdown()
    for u in external:
        errs.append(f"external request: {u}")
    counts: dict[str, int] = {}
    for sc in scenarios:
        for ctl in sc["controls"]:
            counts[ctl["expected"]] = counts.get(ctl["expected"], 0) + 1
    print("controls by class:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())), f"(total {sum(counts.values())})")
    if errs:
        print(f"FAIL: {len(errs)} problem(s)")
        for e in errs:
            print("  -", e)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
