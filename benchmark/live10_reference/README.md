# live10 reference (independent audits)

Written by three independent auditor agents commissioned on 2026-12-13, after the engine was frozen at
`phase9-freeze` (935b544). Each followed `audit_brief.md` and its own hand-written Playwright scripts
(`scripts/<site>/`). They never saw engine code, engine output, or another auditor's work (two small slips are
disclosed below). The site list is `benchmark/live10_sites.yaml` after amendment A (`benchmark/live10_amendment.md`).
The partial audits commissioned on 2026-12-12 were never read and are not used.

| Site | Tasks | Blocked | Could not determine |
|---|---|---|---|
| overlaysdontwork | 7 | 2 | 0 |
| tpgarcdemo | 15 | 2 | 1 |
| innorater | 15 | 3 | 0 |
| codepo8-animal-shelter | 6 | 2 | 0 |
| ssa-gov | 8 | 0 | 0 |
| mass-gov | 9 | 0 | 0 |
| **Total** | **60** | **9** | **1** |

**Root causes of the 9 blocked tasks (6 controls):**

- overlaysdontwork, "More reasons why overlays don't work": an `h2` with only a click handler, never focusable.
  Both expanding and collapsing are blocked.
- tpgarcdemo, the menu's "More" item: a focusable `div` (tabindex 0) whose submenu opens only on hover; Enter, Space
  and the arrows do nothing. Its links (e.g. Customer Service) are reachable by no other route, so they are blocked too.
- innorater, the nav "Drop Down" item: its submenu is shown only by CSS `:hover`. "Deep Drop Down", inside that
  submenu, is blocked through it.
- innorater, the portfolio filters (All / App / Card / Web): plain `li` elements with a click handler, never focusable.
- codepo8-animal-shelter, the donation amounts (50 / 100 / 200): plain `div`s, never focusable.
- codepo8-animal-shelter, "Donate": a plain `div`, never focusable.

**Passable by another route (auditor judgement):**

- overlaysdontwork, the search magnifier `span` is never focusable, but Enter in the search field submits the same
  form with the same value.
- tpgarcdemo, the "Shop" `div` (role=button) ignores Enter, but the adjacent "More Shop pages" button opens the same
  submenu.

**Could not determine:** tpgarcdemo's contact form submit opens a reCAPTCHA dialog for mouse and keyboard alike; it
was not solved.

**Notes:**

- overlaysdontwork sets `pointer-events: none` on whatever is hovered, so every mouse click lands on `<html>`. The
  auditor listed the page's intended functions from its HTML and script and marked them `mouse: failed`.
- ssa.gov and mass.gov: no blocked task. Their search submissions (POST / off-scope results host) were aborted and
  compared by parameters only. mass.gov's translation needs a third-party request that was aborted for both routes.
- Safety: every non-GET request was aborted (analytics beacons, innorater's contact form, Wix APIs, a third-party
  currency widget's challenge POST). No logins, sign-ups or purchases; no HTTP 429; no WebSockets.
- Analytics and tag-manager identifiers are replaced with `G-REDACTED` / `GTM-REDACTED` in saved sources.

**Disclosures:**

- The innorater/codepo8 auditor had one tool output saved automatically under `~/.claude`; it was not opened.
- The overlaysdontwork/tpgarcdemo auditor ran one redaction-check `grep` from the parent folder that listed file names
  (not contents) in the ssa-gov and mass-gov folders; nothing there was opened or used.
