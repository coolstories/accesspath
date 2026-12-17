# live9 reference (independent audits)

Written by three independent auditor agents commissioned on 2026-12-12, after the engine was frozen at
`phase8h-freeze` (c79f361). Each followed `audit_brief.md` and its own hand-written Playwright scripts
(`scripts/<site>/`). They never saw engine code, engine output, or another auditor's work.

| Site | Tasks | Blocked for a keyboard-only user |
|---|---|---|
| bstackdemo | 14 | 6 |
| deque-broken-workshop | 14 | 8 |
| deque-webtestingcourse | 15 | 0 |
| fakewinebarrel | 9 | 0 |
| who-int | 8 | 0 |
| stats-govt-nz | 7 | 0 |
| **Total** | **67** | **14** |

**Root causes of the 14 blocked tasks (6 controls):**

- bstackdemo, "Add to cart": a `div` that is never in the Tab order. With no item in the cart, "change quantity" is
  also blocked.
- bstackdemo, the bag icon that opens the cart: a `span` that is never in the Tab order.
- bstackdemo, the cart's "X": a `div` that is never focusable, even with the cart opened by mouse.
- bstackdemo, the cart's "Continue Shopping": a `div` that is never focusable, even with the cart opened by mouse.
- bstackdemo, the cart item's remove (x): a `div` that is never focusable, even with an item added by mouse.
- deque-broken-workshop, the recipe card's pencil "Edit" icon: a `div` with tabindex=0 that takes focus but ignores
  Enter and Space. Because the Edit dialog can't be opened, its 7 functions are blocked too. With the dialog opened
  by mouse, they all work by keyboard.

**Auditor judgement calls (recorded in each task's `judgement`):**

- deque-webtestingcourse, "Photo Credits": the start page's control is a `span` that Tab never reaches. The Desktops
  page has a real link to the same page, which works by keyboard, so the task is passable by another route.
- bstackdemo, "Sign In": the `span` is never focusable. The Favourites, Orders and Offers links lead to the same
  login form, so the task is passable by another route.
- bstackdemo, "Order by": in headless Chromium on macOS, the arrow keys did not change the native `select`, but typing
  a letter did. The task is passable.

**Not tasks:**

- fakewinebarrel's return-to-top button: a script error on the page means it never appears.
- The stats-govt-nz live chat: the safety rules blocked its connection, so it never loaded. Untested.
- who-int "Donate": out of bounds.

**Disclosures:**

- One auditor (webtestingcourse and fakewinebarrel) ran a `grep -c` whose wildcard also matched the bstackdemo and
  deque-broken-workshop `audit_output.txt` files. It printed only match counts for safety keywords, not content.
- The bstackdemo/deque auditor submitted the Deque "I cooked it" and "Save" actions. They only change the page in the
  browser, and no request was sent.
- Safety: the auditors aborted every non-GET request (third-party analytics included), never signed in or checked
  out, and saw no challenges or 429 responses.
- Public third-party identifiers (analytics measurement and tag-manager IDs) in the saved sources were replaced with
  `G-REDACTED` / `GTM-REDACTED`.
