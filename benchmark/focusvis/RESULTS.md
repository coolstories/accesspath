# Focus-visibility benchmark results

Engine: `accesspath.explore.focus.check_page` (the same detector the audit pipeline runs at every Tab stop). It receives
only each page's URL. `evaluate.py` reads `truth.yaml` only after the engine has returned, and maps engine controls to
truth controls by element identity in a separate browser. All counts are raw. Nothing is excluded: a truth control the
engine did not reach, did not test or called inconclusive stays in the denominator.

Classes: visible / missing (no visible indicator, WCAG 2.4.7 AA) / obscured (entirely hidden by other content, 2.4.11
AA) / insufficient (a faint change: a review item for 2.4.13 Focus Appearance, AAA, never an AA failure).

## Held-out set (frozen before any engine run)

- 32 pages, 143 controls (58 visible, 53 missing, 20 insufficient, 12 obscured), written by a separate agent that never
  read the engine's code.
- Frozen 2026-12-24 11:28 UTC: `heldout.MANIFEST.sha256` (manifest sha256 `60a3b97e…2824`).
- Engine state at the run: `fv-heldout-engine.sha256` (file checksums). Run once, 11:32 UTC. Raw output: `fv-heldout-run1.json`, `fv-heldout-run1.txt`.

| | First run, as recorded | Same engine output, scorer bug fixed |
|---|---|---|
| Controls classified exactly | 135 / 143 (94.4%) | 138 / 143 (96.5%) |
| Missing focus: precision / recall | 1.00 / 0.92 | 1.00 / 0.96 |
| Missing focus, confirmed by an independent repeat: precision / recall | 1.00 / 0.74 | 1.00 / 0.74 |
| Obscured: precision / recall | 0.92 / 1.00 | 0.92 / 1.00 |
| Faint (insufficient): precision / recall | 1.00 / 0.90 | 1.00 / 0.90 |
| Visible as a pass: precision / recall | 0.97 / 0.97 | 0.97 / 0.98 |
| Inconclusive | 0 | 0 |
| Not reached / not tested | 5 | 2 |
| Median time per page | 4.6 s | (not re-run) |

The scorer bug: three hv-18 truth selectors cross into a shadow root, which Playwright CSS allows and the first scorer
could not resolve, so those controls counted as "not reached". The engine had classified all three correctly (missing,
missing, visible). The right column re-scores the stored first-run engine output with Playwright's own locator; the
engine was not re-run.

Misses in the first run, and their causes:
- hv-20 "Standard" (missing, predicted visible) and hv-05 "Remember my Customer ID" (faint, predicted visible): a visually
  hidden native control (opacity 0, 1x1 px). The engine trusted the browser's own focus ring on it, which nobody can see.
- hv-20 "Add guided onboarding" (faint, predicted obscured): the same hidden checkbox counted as covered by its own label.
- hv-12 "Search" and "Home" (not reached): the page loads scrolled to a section, so Tab starts partway down. The sweep
  stopped at the end of the page instead of wrapping to the header.

All four were fixed afterwards (see below). After those fixes the held-out set is development data: its later score
(143/143) is not a held-out measure and is not reported as one.

## Development set (used for tuning)

32 pages, 135 controls. Five controls in it are not Tab stops (listbox options and radio cards reached with arrow keys);
the Tab sweep does not reach them by design, and they stay in the denominator as misses.

| Run | Exact | Missing P / R | Notes |
|---|---|---|---|
| 1 (first) | 108 / 135 | 0.80 / 0.78 | faint changes graded missing; visible rings of 2.25-2.75:1 graded faint; iframe blur failed; smooth-scroll page read before it settled; scorer could not map `>>>` selectors |
| 2 | 129 / 135 | 1.00 / 0.92 | after those fixes |
| 3 (after the held-out fixes, re-scored) | 130 / 135 | 1.00 / 0.92 | the 5 misses are the arrow-key controls |

## Demo site (Harbor Clinic booking page, our own page)

Full audit pipeline, Quick depth, local browser, no AI: 32 controls reached by Tab, 13 visible, 16 missing (4 confirmed
findings covering all 16 by component), 2 faint (one finding: a dark blue ring on a dark teal button), 1 inconclusive.
4 of 4 repairs verified in the test browser. This is a demonstration page, not a benchmark.
