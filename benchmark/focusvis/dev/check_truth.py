"""Check focusvis-dev truth.yaml against the pages.

For every scenario: each truth selector matches exactly one element; every Tab stop
(found with real Tab presses, following shadow roots and same-origin iframes) is
labelled in truth; every truth control is reached by Tab unless it says
`reachable: false` (and such controls are really not reached).

Selectors use " >>> " to step into a shadow root or an iframe's document.

Run: cd backend && uv run python ../benchmark/focusvis/dev/check_truth.py
"""
import functools
import http.server
import pathlib
import socket
import sys
import threading

import yaml
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
MAX_TABS = 40

JS_RESOLVE = r"""
(selectors) => {
  function resolve(sel) {
    const parts = sel.split(' >>> ');
    let root = document;
    let el = null;
    for (let i = 0; i < parts.length; i++) {
      const found = root.querySelectorAll(parts[i]);
      if (found.length !== 1) return {count: found.length, step: i, el: null};
      el = found[0];
      if (i < parts.length - 1) {
        if (el.shadowRoot) root = el.shadowRoot;
        else if (el.tagName === 'IFRAME' && el.contentDocument) root = el.contentDocument;
        else return {count: 0, step: i + 1, el: null};
      }
    }
    return {count: 1, step: parts.length - 1, el: el};
  }
  window.__truthEls = [];
  return selectors.map((s) => {
    const r = resolve(s);
    window.__truthEls.push(r.el);
    return {count: r.count, step: r.step};
  });
}
"""

JS_ACTIVE = r"""
() => {
  let el = document.activeElement;
  for (;;) {
    if (el && el.shadowRoot && el.shadowRoot.activeElement) { el = el.shadowRoot.activeElement; continue; }
    if (el && el.tagName === 'IFRAME' && el.contentDocument && el.contentDocument.activeElement
        && el.contentDocument.activeElement !== el.contentDocument.body) { el = el.contentDocument.activeElement; continue; }
    break;
  }
  if (!el || el === document.body || el === document.documentElement) return {idx: -2, desc: null};
  const idx = window.__truthEls.indexOf(el);
  let desc = el.tagName.toLowerCase();
  if (el.id) desc += '#' + el.id;
  if (el.className && typeof el.className === 'string') desc += '.' + el.className.trim().split(/\s+/).join('.');
  desc += ' "' + (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 40) + '"';
  return {idx: idx, desc: desc};
}
"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    truth = yaml.safe_load((HERE / "truth.yaml").read_text())
    port = free_port()
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", port), functools.partial(QuietHandler, directory=str(HERE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    failures = []
    n_controls = 0
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for sc in truth["scenarios"]:
                sid = sc["id"]
                controls = sc["controls"]
                n_controls += len(controls)
                if not (HERE / sid / "index.html").exists():
                    failures.append(f"{sid}: index.html not found")
                    continue
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.goto(f"http://127.0.0.1:{port}/{sid}/index.html")
                page.wait_for_load_state("load")
                page.wait_for_timeout(100)
                sels = [ctl["selector"] for ctl in controls]
                res = page.evaluate(JS_RESOLVE, sels)
                for ctl, r in zip(controls, res):
                    if r["count"] != 1:
                        failures.append(f"{sid}: selector {ctl['selector']!r} matches {r['count']} "
                                        f"elements at step {r['step']}")
                reached = set()
                for _ in range(MAX_TABS):
                    page.keyboard.press("Tab")
                    page.wait_for_timeout(30)
                    a = page.evaluate(JS_ACTIVE)
                    if a["idx"] == -2:
                        continue
                    if a["idx"] == -1:
                        msg = f"{sid}: unlabelled Tab stop {a['desc']}"
                        if msg not in failures:
                            failures.append(msg)
                        continue
                    reached.add(a["idx"])
                for i, ctl in enumerate(controls):
                    want = ctl.get("reachable", True)
                    if want and i not in reached:
                        failures.append(f"{sid}: {ctl['selector']!r} not reached by Tab")
                    if not want and i in reached:
                        failures.append(f"{sid}: {ctl['selector']!r} is marked reachable: false but Tab reached it")
                    if ctl["expected"] not in ("visible", "missing", "insufficient", "obscured"):
                        failures.append(f"{sid}: {ctl['selector']!r} has unknown class {ctl['expected']!r}")
                page.close()
                print(f"ok   {sid}: {len(controls)} controls, {len(reached)} Tab stops" if not any(
                    f.startswith(sid + ":") for f in failures) else f"FAIL {sid}")
            browser.close()
    finally:
        server.shutdown()
    print(f"\n{len(truth['scenarios'])} scenarios, {n_controls} controls")
    if failures:
        print(f"{len(failures)} failure(s):")
        for f in failures:
            print("  " + f)
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
