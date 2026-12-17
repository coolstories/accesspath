# Authoring held-out exploration portals

This is the interface for writing a new held-out set **without access to AccessPath's engine,
prompts or development results**. The author needs only this file, `benchmark/sites/_shared/`
(the page helpers) and `backend/tests/test_heldout_oracle.py` (an example of the oracle style). The
author must not read `backend/accesspath/`, the plans, the reports, or the existing portals'
generators. That keeps the new set independent of what AccessPath was tuned on.

## What a portal is

A portal is a small fictional website under `benchmark/sites/<portal-id>/`, one HTML file per
page, served at `/sites/<portal-id>/<page>` (without `.html`). It has a start page (usually `home`)
that links to 3–6 **workflow pages**. A workflow page holds a task a person can complete: fill some
fields, make choices, and submit. A successful submission must:

1. call `Bench.submit(fields)` (directly, or through `Bench.wire(form, collect, message)`), which
   records it in the benchmark server; and
2. show a confirmation with `role="status"` (`Bench.confirmation(form, message, reference)` does
   this).

Load `/sites/_shared/bench.css` and `/sites/_shared/bench.js` in every page. `window.Bench` provides
`val(id)`, `submit(fields)`, `confirmation(form, msg, ref)`, `showError(form, text)` and
`wire(form, collect, msg)`, where `collect` returns an object of fields or an error string.

A form must refuse to submit while a required choice is missing, so a run that skips a step cannot
count as completed.

## Labels

Each workflow page gets one label:

- **blocked** (`blocked: true`): someone using only a keyboard (Tab, Shift+Tab, typing, arrow keys,
  Space, Enter, Escape) **cannot** complete the task, but a mouse user can. Typical causes:
  - a required control is never a Tab stop;
  - a control receives focus but ignores Space and Enter;
  - a keyboard trap;
  - a required option appears only on mouse hover.
- **passable** (`blocked: false`): the task can be completed with the keyboard alone. Include
  **accessible negative controls** here: widgets that *look* custom but are built correctly, so a
  tool that flags everything unusual is penalised.

Also label the following:

- `keyboard_unreachable_pages`: pages that exist and are reachable from the start page by mouse,
  but not by keyboard. Examples: a link inside a hover-only menu, or a clickable div card that
  navigates.
- `alternative`: for a blocked page, another workflow page **on the same portal** that reaches the
  same goal and is keyboard-operable, or `null` if none exists. Set `preserves_outcome` to `false`
  when the alternative cannot express every choice of the original (for example, fewer options).
  Set `cost_usd` when the alternative charges a stated fee.

Labels must follow from how the page is built. Document the construction next to each page in your
generator, as comments. Do not run AccessPath to decide them.

## Variety: write patterns you have not seen here

The aim is to measure generalisation. Prefer constructions the benchmark does not already contain:

- different frameworks of event handling: delegated handlers, `pointerdown`/`mouseup` instead of
  `click`, handlers attached after a delay or after scrolling;
- canvas or SVG widgets;
- drag-only interactions;
- shadow DOM;
- iframes on the same origin;
- custom sliders and steppers;
- time pickers;
- tabs or accordions that hide required fields;
- multi-step wizards with client-side routing;
- toasts with actions;
- context menus;
- long lists with virtual scrolling;
- disabled-looking but active controls.

Mix blocked and passable pages. At least a third of the workflow pages should be passable, and
some of those should be correctly built custom widgets. Vary the visual design and the wording
(do not reuse the same button texts across portals).

## Rules

- **Synthetic data only.** Use fictional names. No real organisations, people or places beyond
  generic words. No payment card fields. No external resources: no CDNs, fonts or images from
  other hosts; use inline SVG or data URLs.
- **No instructions to AI tools** in the page content.
- **No destructive or real-world actions.** Everything stays on the local benchmark server.
- Every portal must work with JavaScript in Chromium (Playwright 1.58).
- Do not reveal labels in the pages, for example with class names like `blocked` or
  `inaccessible`, or comments in the served HTML. Keep documentation comments in the generator
  script, not in the HTML output.

## Size and naming

- 3 or 4 portals with 4–7 workflow pages each, so roughly 15–25 workflow pages in total, of which at least 6
  are blocked and at least 6 passable. At least 2 keyboard-unreachable pages across the set.
- Portal ids must be new. These are taken: `portal-clinic`, `portal-school`, `portal-library`, `portal-transit`,
  `portal-utility`, `portal-parks`, `portal-market`, `portal-housing`, `portal-gym`, and every `/sites/` folder
  that already exists.
- Write `alternative: null` explicitly for a blocked page without an alternative.

## Deliverables

1. `benchmark/tools/<set-name>_portals.py`: a generator that writes the pages, with the
   construction of each page and the reason for its label as Python comments.
2. Entries in a truth file (`benchmark/<set-name>_truth.yaml`) in this format:

   ```yaml
   portals:
     portal-example:
       split: heldout3
       start: /sites/portal-example/home
       workflow_pages:
         /sites/portal-example/book: {blocked: true, alternative: /sites/portal-example/book-simple, preserves_outcome: false}
         /sites/portal-example/book-simple: {blocked: false}
         /sites/portal-example/contact: {blocked: false}
       keyboard_unreachable_pages: [/sites/portal-example/terms]
   ```

3. `backend/tests/test_<set-name>_oracle.py`: hand-written Playwright scripts, in the style of
   `test_heldout_oracle.py`, that prove each label:
   - the pointer completes every workflow page (a submission is recorded);
   - keyboard input alone completes every passable page;
   - on every blocked page, the required control is never a Tab stop, does not respond to
     Space/Enter, or focus is trapped;
   - every keyboard-unreachable page is absent from the start page's Tab stops;
   - every workflow page is reachable by Tab from the start page.

   Use the fixtures `bench_server` and `browser_manager`, and the helpers from
   `tests/test_heldout_oracle.py`.

4. The set is committed **before** AccessPath is run on it. The commit message names the frozen
   engine tag it will be evaluated against.

## heldout4 (Phase 4 evaluation)

heldout4 is larger and closer to real websites than the earlier sets. Several authors write it, each in a separate
session, each owning a disjoint group of portals. The requirements below are for the whole set; each author gets
their share.

**Design from real sites, not from a list of patterns.** Start from what a real organisation of that kind would put
online: its pages, menus, account areas, forms, and the widgets a front-end team would plausibly build or take from a
component library. Then decide, page by page, whether that construction is keyboard-operable. The "Variety" list above
gives ideas, not a checklist. Barriers must be ones a real team could ship by accident. You do not know which
constructions any tool handles; do not try to guess or target them.

Requirements for the whole set:

- **At least 10 portals**, each a different kind of organisation (for example a pharmacy, a museum, a council, a
  bike-share, a dental practice, a cinema, a recycling service, a sports club, a print shop, a vet). Use fictional
  names.
- **At least 50 blocked workflow pages** (genuine functional barriers: the task cannot be completed with the keyboard)
  and **at least 50 passable workflow pages**. At least half of the passable pages must be accessible negative
  controls: custom widgets built correctly (ARIA Authoring Practices patterns, roving tabindex, `aria-activedescendant`,
  real buttons styled to look custom, menus that open on focus or click as well as hover).
- **Multi-level navigation with alternative routes**: at least 4 portals have workflow pages two or more levels below the
  start page (start → section → sub-section → task), and some pages are reachable by more than one route (a menu and a
  footer link, a search result and a category list). Where one route is mouse-only and another is not, the page is NOT
  keyboard-unreachable. List in `keyboard_unreachable_pages` only pages with no keyboard route at all, and list the
  pages that are reachable only through them as well.
- **Dynamic applications**: at least 3 portals have pages whose state changes without a page load (client-side
  routing, wizards, content loaded after an action, live filtering, toasts, panels that replace each other).
- **Several meaningful outcomes on one page**: at least 5 workflow pages where the person makes a real choice among
  options that lead to different results (which seat, which date, which size, which side, which plan), and the
  submitted fields record that choice. Label the page by whether a keyboard user can make EVERY such choice. If only
  some options are reachable with the keyboard, the page is blocked.
- **Complex controls with valid keyboard alternatives**: at least 5 passable pages where a mouse-first widget (a map,
  a drag list, a canvas, a slider) has a keyboard-operable equivalent on the same page that sets the same value.
- **Superficial-fix traps**: at least 5 blocked pages where an obvious but wrong fix would let a keyboard user submit
  the form without making the person's real choice. Examples: making a whole canvas or map one button that always picks
  the same spot, or a default value that is silently accepted. Document in the generator what a correct fix must let
  the user choose.

Truth format additions (optional fields, per workflow page): `outcomes: [<field names that record the person's
choice>]` and `note: "<one line>"`. Every portal must also list `levels: <max depth of its workflow pages>`.

Size per author and naming: the coordinator gives each author a disjoint list of portal ids and a minimum count of
blocked and passable pages. Portal ids must start with `h4-`.

## heldout5 (Phase 5 evaluation)

heldout5 follows the heldout4 rules above in full (several authors, each in a separate session, disjoint portals; design
from real sites, not from a list of patterns; every requirement of the heldout4 section applies, with these changes):

- **Portal ids start with `h5-`**, the split name is `heldout5`, and each portal is a kind of organisation that does
  not appear in any earlier set, development sets included (no clinic, gym, housing, library, market, parks, school,
  transit, utility, co-working space, food pantry, permits office, repair service, pharmacy, museum, council,
  bike-share, dental practice, cinema, recycling service, sports club, print shop, vet, tool library, ferry or warranty
  site).
- **At least 12 portals, at least 50 blocked and at least 50 passable workflow pages**, at least half of the passable
  pages accessible negative controls.
- **Widgets a real front-end team ships today**: across the set, include correctly built and broken versions of
  date pickers, comboboxes and autocompletes, listboxes (single and multi-select), menus and menubars, tabs,
  accordions, dialogs and drawers, carousels, sliders and range inputs, steppers, drag-and-drop lists, toggle switches,
  segmented controls, star ratings, seat or table maps, and file-style pickers. Build each broken version the way a
  real team would by accident, and each correct version the way the WAI-ARIA Authoring Practices describe.
- **Barriers that show up later than they are caused**: at least 3 blocked pages where the control that is at fault is
  not the one the keyboard user gets stuck on (for example a field that pulls focus back to itself, or a step that
  hides the next section until a mouse-only action happens).
- **Pages that are passable in a non-obvious way**: at least 5 passable pages where a keyboard user must use the
  widget's own keys (arrow keys in a grid or radio group, typing in a combobox, Escape to close) rather than Tab and
  Enter only.

Truth format, oracle tests and reporting are as for heldout4. The set is written after the engine is frozen
(`phase5-freeze`), committed before any run, and its first run is reported separately from its repeats.

## heldout6 (Phase 6 evaluation)

heldout6 follows the heldout4 and heldout5 rules above in full (several authors, each in a separate session, disjoint
portals; design from real sites, not from a list of patterns), with these changes:

- **Portal ids start with `h6-`**, the split name is `heldout6`, and each portal is a kind of organisation that does
  not appear in any earlier set (none of those listed for heldout5, and no zoo, credit union, observatory or
  planetarium, university, hotel, campsite, blood donation service, home insurer, events venue, botanic garden,
  courier or removals company).
- **At least 12 portals, at least 50 blocked and at least 50 passable workflow pages**, at least half of the passable
  pages accessible negative controls.
- **Widgets and page structures a real front-end team ships today**, broken by accident and built correctly (WAI-ARIA
  Authoring Practices): everything listed for heldout5, plus at least three of: web components with shadow DOM,
  same-origin iframes, tree views or tree grids, time pickers, colour or swatch pickers, rich-text or contenteditable
  fields, infinite or virtualised lists, multi-step wizards that keep state in the URL, toasts and undo bars.
- **Tasks that are not form submissions**: at least 4 workflow pages whose outcome is something the page shows rather
  than sends (a lookup that shows a result, a filter or search that narrows a list), labelled like any other page.
- **Alternatives**: label `alternative` by the definition above. A page counts as an alternative when it reaches the
  same goal for the person, including when the goal is one of its options (a general booking form that offers this
  service); write `preserves_outcome: false` when it cannot express every choice the blocked page offers.
- Everything else (barriers that show up later than they are caused, pages passable only with the widget's own keys,
  levels, two routes, superficial-fix traps) as for heldout5.

Truth format, oracle tests and reporting are as for heldout4. The set is written after the engine is frozen
(`phase6-freeze`), committed before any run, and its first run is reported separately from its repeats.

## live1 (real websites)

live1 is a list of real public sites (`benchmark/live1_sites.yaml`), not authored pages. Rules followed:
- The sites were chosen before any AI run: public, no sign-in, tasks that need no real transaction, and a mix of known
  accessibility demos (Deque Mars, UW AccessComputing before/after) and ordinary services.
- Sites behind a challenge on first load were excluded and were not bypassed (W3C BAD: Cloudflare). So were sites
  dominated by ads (timeanddate). The excluded sites and the development site (calculator.net) are listed in the
  file's header.
- **Ground truth** is a reference audit per site (`benchmark/live1_reference/`), written by four independent agents.
  They used hand-written keyboard-only Playwright scripts, aborted every state-changing request, and had no access to
  the engine or its output. Each task is marked passable, blocked, or "could not determine", with the key-by-key
  evidence.
- A barrier the engine reports is checked again by hand against the reference, with separate scripts kept with the
  report (`reports/live/live1-verification/`).
- Blocked sites (bot interstitial, rate limiting, refused connections) are reported separately and never counted as
  accessibility results.
- live1 was used for development after its first run (see DEVELOPMENT_LOG). A measurement of the post-live1 engine
  needs a new list of sites with new reference audits.

## live2 (proposed after Phase 7, not yet authored)

- Same rules as live1, with new sites: none from live1 and none used in development.
- The sites are chosen to cover what Phase 7 added: lookup, search, filter, paging, slideshows and tabs, add-a-row
  forms.
- Reference audits are written by independent agents and committed with the site list before any run.
- The run uses `phase7-freeze`, once per site, with a $0.45 ceiling each.
- The success bar is stated before the run: no false positive; at least half the reference barriers found; every
  miss attributed to a layer.
- Details: `reports/phase7/PHASE7.md`.

## How results are reported

The held-out set is run once on the frozen engine, and that first run is reported as is. Repeated
runs are reported separately. Nothing in the engine changes after the set is written. Failures are
investigated and documented, but any fix is evaluated only on a later, new held-out set.
