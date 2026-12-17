# Limitations

These are known failure modes, measured where possible (see RESULTS.md). They are listed so
that nobody mistakes the benchmark numbers for general performance.

## Detection

Phase 3 status of the Phase 2 limitations:

- **Pointer-only controls (fixed on development data).** These caused the 12 Phase 2 held-out misses. They are now
  perceived from listener, cursor, SVG, delegation, hover and drag evidence. A crawl probe then checks each one by its
  effect in a read-only context. A cursor or a listener alone never makes something a control. Development data cannot
  show how general this is; the Phase 3 held-out set measures that (RESULTS.md).
- **The crawler now hovers** (bounded hover probes), so hover-only menus and pages behind them are explored. Pages
  reachable only through such menus are reported as keyboard-unreachable when focus does not reveal them.
- **Native `<input type=date>` and `type=time` are now supported** (segment-typed by both agents).

Still not supported, or only partly:

- **Cross-origin iframes, closed shadow roots and `<canvas>` widgets are opaque.** Same-origin iframes and open shadow
  roots are traversed. Inside an opaque region the keyboard agent still presses Tab, but nothing is perceived, so no
  workflow is discovered there and nothing is reported. This is an untested area, not a pass.
- **Drag and drop** is tested as one step: the pointer agent presses, moves and releases; the keyboard agent grabs with
  Space or Enter, moves focus, and drops with Space or Enter. Keyboard schemes that use other keys (arrow keys to
  reorder, for example) are reported as barriers when they are not. Touch gestures, long press, right-click menus and
  double-click-only controls have no dedicated step kind.
- **Conservative by design.** A barrier is confirmed only when all of these hold: the pointer agent verifiably
  succeeded, the keyboard agent failed at the same milestone, evaluator evidence corroborates the failure, and a
  repeat run reproduces it. Anything less is `inconclusive`, which is never reported as a finding.
- **Coverage is bounded.** Phase 5 ceilings: 40 states, crawl depth 5, 300 s crawl, 20 workflows, 2 proposals per
  state allocated round-robin, $0.045 AI cost per exploration. What a ceiling leaves out is listed in the Coverage tab
  as unexplored with its reason, never as accessible.
- **Functional equivalence is judged by the submitted outcome only.** A keyboard route through other controls clears a
  barrier only when the final submission equals the mouse user's. Tasks that submit nothing (navigation, URL-only
  completion) cannot be cleared this way, and a route that reaches the same values with much more effort is still
  counted as equivalent (the effort ratio is reported separately).
- **Anchors depend on stable element paths.** An anchor that no longer matches (the page re-rendered differently) is
  ignored and the step falls back to text and context, as before.
- **Phase 4 outcome checks ignored fields named "session".** Until Phase 5, the outcome comparison dropped any
  submitted field whose name contained "session" (meant for session ids). Where the user's choice was submitted under
  that name, Phase 4 repair verification did not compare it. Fixed in Phase 5; the Phase 4 figures stand as measured.
- **A control that takes focus back is diagnosed from where focus ends up.** The report names the earlier control only
  when focus is on it after the failure; a page that moves focus somewhere else entirely is reported at the failing step.
- **Outcome variants are bounded.** At most 3 operator outcome variants per exploration, one per page, and only for a
  submitted value that is a choice the plan never made. Other outcomes of a passing task remain untested.
- Only keyboard access is tested. Screen-reader output, switch and voice access, zoom and reflow, contrast and
  cognitive load are out of scope. WCAG criteria cited: 2.1.1, 2.1.2, 2.4.3, 2.4.7, 4.1.2. Focus visibility (2.4.7)
  uses computed-style heuristics.
- Chromium only. Focus behaviour in Firefox and WebKit differs and is untested.
- **The crawler's keyboard probe does not use arrow keys inside composite widgets.** A state revealed by a tab
  in a roving tablist is listed in Coverage as "unreachable with the keyboard" even though the arrow keys reach
  it (seen on `gym/membership`, dev data). The workflow agents do use arrow keys, so verdicts are not affected,
  and neither is the page-level unreachable metric, but the Coverage list over-reports such states.

## AI components

- **Model variance.** Even at temperature 0, plans differ between repetitions. On the held-out
  transit portal one repetition's plan led to a verified repair and the others' did not. In one dev
  repetition the alternative match was wrong.
- Discovery proposes at most 2 workflows per page state, and only for states with form fields or pointer-only
  controls. Workflows that span several URLs (multi-page wizards) are not modelled as one workflow.
- The investigation can only revise the plan using controls the agents can perceive. It correctly
  diagnosed the missing time-slot step on `parks/shelter` but could not express a fix.
- The alternative match is the model's judgement. The outcome comparison after it is deterministic
  and only compares submitted field values. "Extra cost" is a heuristic (dollar amounts that appear
  only on the alternative page), and the effort ratio counts actions, not time.
- **Two kinds of repair, reported separately.**
  - An **overlay repair** is a runtime script built from a closed catalog of transforms. When verified, it proves the
    barrier can be removed at runtime without regressing the other discovered workflows. It is never presented as
    proof that a source change works.
  - A **source repair** applies only to apps whose source is available locally (the benchmark sites and
    `ACCESSPATH_SOURCE_ROOTS`). It is a closed set of HTML edits, applied to a temporary copy, served, and re-run
    with the same workflow and regression sweep. It does not cover JavaScript bundles or framework components:
    behavioural fixes are injected as reviewed script templates, not as edits to the app's own code.
- **A verified repair covers the tested plan, not every option.** Verification re-runs the workflow as planned
  and sweeps the other passing workflows. It does not re-run option variants. Seen in dev run 5: the source patch
  for `market/delivery` added key activation only to the first slot (`li:nth-of-type(1)`). It verified because the
  workflow booked that slot; the other slots stayed mouse-only.
- **Alternative matching varies between runs.** Across dev runs 3–5, errors went both ways: over-matches, where a
  related but different service was accepted, and misses, where a valid alternative (a recurring autopay for a
  one-off payment, a request form for a booking) was rejected. The prompt was tightened once and then left
  unchanged rather than tuned further on dev data.
- **Phase 2 regression-sweep bug.** Until Phase 3, the overlay regression sweep re-ran the other workflows *without*
  the overlay. Phase 2 "verified" repairs therefore had a weaker regression check than documented. Fixed in Phase 3.
- **Operator rehearsal (Phase 4).**
  - The rehearsal runs in standard mode only. It shows that *a* mouse-and-keyboard path exists, not that it is the path
    a particular user would take.
  - A rehearsal is complete only when the verifier saw a submission. On pages whose outcome is not a submission (pure
    navigation, a download), no rehearsal can complete, and the discovery plan is used instead.
  - The operator's own description can be wrong even when the outcome is right. In a dev trial it reported "9:30"
    while the minutes field still showed 00; the page accepted the booking. Verdicts never rely on the model's
    description.
  - A plan compiled from one rehearsal follows one route. If a task has several routes, the keyboard agent is tested
    on that route plus any equivalent control recorded in a step's `effect`, not on every route.
  - Visual labels for unnamed controls come from the model's screenshot reading and can be wrong. A wrong label
    resolves to nothing, so the step fails and the result is inconclusive, never a barrier.
  - CSS hover detection reads same-origin style sheets only. Hover menus styled by cross-origin sheets are found only
    through listeners or by the operator hovering.
- **Model outages.** If the model provider is unreachable for longer than about a minute, the affected steps are
  skipped: a page is not discovered, or a repair is not attempted. The result says so (`rejected_proposals`, repair
  errors), and nothing is reported as a barrier or as fixed without its runs.
- **No verified fix for a point on a canvas.** A keyboard equivalent that only clicks a fixed point would pass
  verification without letting the user choose the same point, so the catalog has none. Such barriers are reported
  with a suggested source change, and no verified fix.
- **Journey map (Phase 4).**
  - Only frontier unreachable pages are tested, at most 6 per exploration. Pages behind them are inferred as "blocked
    upstream" from the crawl route, not tested separately.
  - Pages the crawl never found are not on the map. The map covers what the crawl and discovery reached, within their
    budgets, and states and branches left unexplored are listed in the Coverage tab.
  - "Not completed with the mouse either" depends on our standard agent and on the AI rehearsal. It means neither
    completed the task, not that the site is proven broken.
  - Tasks that only appear after another task's submission (a discounted cart after a coupon is applied) are not
    crawled: the crawler never submits forms.
- Generated regression tests target the finding's element selector. If the page structure changes,
  the test skips (element absent at load) rather than failing.

## Benchmarks

- Small and self-authored (30 scenarios; 13 portals with 62 workflow pages: 40 development, 22 held-out), all
  synthetic. They show how the method does on these patterns, not how it performs on the open web.
- The Phase 1 held-out scenarios and the Phase 2 held-out portals (now dev2) were analysed after their runs, so every
  later number on them is development data. heldout3 was run on the frozen Phase 3 engine and its failures were then
  analysed; a fix would need yet another new held-out set.
- **Held-out recall is 0.556**, well below the 0.85 goal, and repeat precision is 0.833 (one correct spinbutton widget
  flagged). The misses (RESULTS.md §0.2): canvas choices, symbol-only control names, custom sliders the plan does not
  drag, hover-only buttons that share a name, links inside revealed hover popovers, and CSS-only hover menus.
- There is no notion of an equivalent keyboard control. If a plan targets a mouse-only shortcut (spinbutton ▲/▼ buttons)
  while an operable control sets the same value, the result is a false positive.
- Exploration ground truth labels whole workflow pages. A page with two independent barriers counts once.

## Operational

- Exploring one small portal takes roughly 1–2.5 minutes with hover, effect and reveal probes (Phase 2: 40–55 s).
  Sites are explored one at a time (the API's semaphore is 1). Crawls are bounded; larger sites are truncated, and the
  result says so.
- Authentication, multi-factor flows, CAPTCHAs, cross-origin iframes and file uploads are not supported.
- The API is local-only: it requires a token, accepts only an allow-listed Host header, and applies a default spending
  limit of $0.25 per exploration. Crawl contexts block GET requests to URLs that look destructive (logout, delete,
  unsubscribe, cancel, pay…), but a site that changes state on an innocuous-looking GET can still be changed by a crawl.
- The tool is meant for local benchmark pages and sites you are authorized to test. It must not be
  pointed at live services: it submits forms (with synthetic data) during workflow runs.

## Two input methods for the same task on one page (Phase 5)

When a page offers two ways to give the same information (draw a signature on a canvas, or type it, behind tabs), and
only one is keyboard-operable, AccessPath reports the other as a confirmed barrier. It clears a barrier only when the
keyboard user's submission equals the mouse user's, and the two methods submit different values (`drawn` vs `typed`).
Deciding that a different input method is not a different choice for the user would need a judgement about meaning
that the engine does not make; a human reviewer should read such a finding next to the passing route on the same page.
Found on dev5 (heldout4 dental consent, whose truth is passable).

## Unlabelled visual regions as drop targets (Phase 5)

A map built from empty boxes with no name, role or listener (the drop is caught at document level) is not perceived
as a control, so the operator cannot name it as a drag destination; such tasks stay unexplored or inconclusive.

## Repairs for controls drawn in a canvas or a pixel region (Phase 5)

A click position inside a canvas or an image map (a tooth chart, a table plan, a signature pad) has no element a
generic DOM transform can make focusable and operable: the repair needs to know what each region means. AccessPath
reports these barriers and their WCAG criteria, but its repair attempts for them do not verify, and the report says
so. Repairs that must fix several similar controls (three date pickers) can stop after one or two when the repair AI
repeats an attempt.

## Seen on heldout5 (Phase 5, not fixed: the engine is frozen)

These come from reading the heldout5 first run's per-task records. They are described here, not tuned away.

- **Abstention costs recall.** When the mouse user cannot finish a task either, AccessPath reports it as
  inconclusive, because a keyboard failure then cannot be attributed to accessibility. On heldout5 this was 10 of 14
  missed barriers: file drop zones and upload areas, a date-picker day named only by its number, a phone field that
  reformats what is typed, overlays covering a button, plan labels that do not match the page, and submissions the
  verifier did not observe. The barrier may still be there; the report shows these tasks as inconclusive, not
  accessible.
- **A submission that is not observed is not a barrier.** If the keyboard user finishes every step but no
  submission is seen, the result is inconclusive (3 heldout5 pages).
- **Outcome variants are local.** A barrier that only stops users who need a value further away (a later week behind
  click-only arrows) is missed when every tested value lies in the part that works.
- **Keyboard agent coverage of WAI-ARIA patterns is incomplete.** A star rating built as an APG radiogroup that works
  with arrow keys was confirmed as a barrier when the agent failed to set the value (1 false positive on heldout5).

## Phase 6 (development sets)

- **Results on development sets are not a generalisation measure.** Phase 6 reached 100% detection on dev1–6 (runs 7,
  8 and 10, `DEVELOPMENT_LOG.md`), but dev6 is heldout5, which became development data once its misses were fixed. The honest
  measure is the first run on a held-out set authored after the Phase 6 freeze.
- **Donor platelets is a disputed label.** The label says the blocked platelets page has no alternative; the site's
  centre booking wizard offers platelets, though not visibly at the requested centre. The judges have gone both ways
  across runs (run 7 agreed with the label, runs 8 and 10 did not). It is reported separately and was never tuned.
- **The alternative judge is an AI vote and can vary between runs.** Three judgements with the candidates in different
  orders, majority decides; a single run can still differ from the next on a borderline page.
- **`no_task`** means the explorer found a control (a help page's search box, say) but no task a person would
  complete with it; such a page is listed in the coverage report, not tested. Run 7 had none.
- **The AI keyboard user (keys only, `ai_keyboard`, on by default) can only clear a barrier, never create one,** and
  only by reaching the mouse user's own submitted outcome on the mouse user's own pages. Following a link to another
  page or another version of the form ends its attempt (that page is judged as an alternative). Its escalation to a
  stronger model (`ai_keyboard_escalate`) is off by default and was off in every reported run.
- **Some repairs are verified by outcome rather than by the scripted keyboard agent.** When the scripted agent still
  stalls on a repaired page but the AI keyboard user, which failed on the unrepaired page, completes the task with keys
  only and submits exactly what the mouse user submitted, the repair counts as verified (and the regression sweep
  still runs). 8 of the run-7 and 10 of the run-10 verified repairs were verified this way; the report marks each one
  (`verified_by: ai_keyboard_user`). In several of them the repair made one item a button inside a roving group and
  the scripted agent's Tab sweep still did not reach that item; why the scripted agent stalls there is not yet
  diagnosed.

## Phase 6 (held-out: heldout6 first run)

- **Custom time pickers are the weakest widget.** On heldout6 they caused 3 of the 4 false negatives, an inconclusive
  variant and an unverified repair (RESULTS, heldout6 root-cause table). The development sets had few of them.
- **A plan revision can replace a working plan with a broken one.** When the investigator decides a plan was wrong and
  revises it, the revised plan's result is kept even if the mouse user can no longer complete it. On heldout6 that
  turned two confirmed-looking barriers on time pickers into inconclusive results (false negatives).
- **Inconclusive is not a barrier.** A workflow the tool cannot settle is reported as a coverage failure and counts
  as a false negative when its page is labelled blocked. The tool never reports a barrier it could not confirm (0
  false positives on heldout6).
- **The alternative judge accepts general request forms too readily.** A general callback form was accepted as an
  alternative for two pages labelled as having none.
- **Not fixed after the held-out run.** These weaknesses are documented only. A fix would have to be measured on a
  later, new held-out set, and heldout6 was run once.

## Real websites (live1 first run)

- **Not yet reliable on real sites.** On live1 both confirmed barriers were false positives, and none of the 3 real
  barriers in the reference audits was found (`reports/live/LIVE1.md`). On the synthetic held-out set, precision was
  1.000; it did not carry over.
- **Coverage is the main gap on real sites.** 15 of 40 task verdicts were inconclusive. Mostly the mouse user's plan
  did not complete: a filter control it could not find by name, or a search whose result arrives through GraphQL with
  no submission to observe. On one site no task was tested before the budget ran out. Real barriers on less
  prominent tasks (adding a traveller, a slideshow) were never discovered.
- **Third-party traffic after a click.** Real pages fire bursts of ad-tech and identity POSTs after a click (a consent
  button). Since live1 they are held but not counted as the task's outcome. A real third-party booking widget whose
  request carries nothing the person typed is therefore not recognised as a submission. That task ends inconclusive,
  never as a barrier.
- **Live-page timing.** Widgets that mount after load (a search field upgraded by script) make results vary between
  runs. A rerun of the Wikipedia workflow gave no barrier twice and inconclusive once.
- **Off-site redirects of the start URL** are not seen by the route handler (the network guard sees requests, not
  redirects the browser follows inside one navigation). The sites in live1 were checked by hand and their final URLs
  used.
- **Sites refuse automated traffic.** recreation.gov answered HTTP 429, and Open Library refused connections after
  the reference audit's page loads. Both are reported as site refusals, never as accessibility results. The tool never
  tries to get past a refusal or a challenge: no CAPTCHA solving, no proxies.
- **Cost cap (fixed after live1).** On live1 the $0.75 budget was a check between steps, and 4 sites ended $0.09 to
  $0.26 over. It is now a hard cap on calls, with headroom for calls in flight. It has not yet been measured on a run.


## Phase 7 (development data: the three known real barriers)

- **Real-world reliability is unmeasured.** The engine finds the three barriers it was developed on, from the URL
  alone. A new, independent set of real sites with new reference audits is needed (live2, proposed in
  `reports/phase7/PHASE7.md`).
- **Alternatives on the same page are not looked for.** The alternatives search compares a barrier with the other
  workflows it discovered. Deque's Multi-Planet route (a partial keyboard workaround for add-another-trip) was not found,
  so the task is reported as lost, which overstates its effect.
- **Tab panels.** When a rehearsal fails, the discovery plan is tested as is. A plan that names a field in a hidden tab
  panel ends inconclusive.
- **Budget shares.** Each task's rehearsal is capped at its share of what is left. A hard task whose escalation needs
  more ends untested rather than taking the other tasks' budget.
- **Held requests.** On a live site the guard holds the task's submission. A verdict that rests only on that request
  says the site's response was not observed.
- **Discovery runs only on pages with form fields.** A page whose only function is a widget gets no task.
- **Environment:** the repository sits on an iCloud-synced Desktop. macOS evicted ~5,600 files once (reads returned 0
  bytes) and a run failed before starting. Files were restored and verified (`git fsck`) before the run was repeated.
