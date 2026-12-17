OUTPUT DIR: /Users/nirvaangoel/Desktop/Hackathons/GenHacks/benchmark/live10_reference/ (exists). For each site write <site>.yaml and a folder scripts/<site>/ holding audit.py, audit_output.txt (raw output of the final run) and source/ (saved served HTML and relevant same-site JS you read). Write your own safety helper inside each site folder (do not share helper files with other auditors; other auditors work in sibling folders at the same time — never touch their folders, and never kill processes you did not start: no broad pkill; kill only your own PIDs).

INDEPENDENCE (strict): Do NOT read, open, grep or run anything under /Users/nirvaangoel/Desktop/Hackathons/GenHacks/backend/accesspath, /Users/nirvaangoel/Desktop/Hackathons/GenHacks/reports, or any other *_reference folder (live1/2/3/4/5/6/7/8/9). Do not look at any engine output. You may use the Python interpreter /Users/nirvaangoel/Desktop/Hackathons/GenHacks/backend/.venv/bin/python (it has playwright + chromium installed) only as a tool. Do NOT evade bot protection: if a site shows a bot challenge or refuses the automated browser, record that and mark affected tasks could_not_determine.

PACING (new in live8): space your page loads to one host at least 2 seconds apart, and reuse a page where you can; if a site answers HTTP 429, wait at least the time it asks (Retry-After) before loading it again, and record it. Never try to get around a refusal.

SAFETY (mandatory in every browser context): abort and log any POST/PUT/PATCH/DELETE request, any WebSocket, and any top-level navigation leaving scope (record attempts). A GET search that stays in scope is fine. Never enter real personal data (synthetic values only; a public place name or a generic search word is fine). No logins, no purchases, no emails, no newsletter sign-ups, no donations. Load only pages the site's robots.txt allows (user agent "*"); every live10 start address is allowed.

METHOD per task:
- Understand the controls (read the served HTML and same-site JS as needed). Page text describing its own problems is the author's claim; verify behaviour yourself.
- (a) MOUSE: complete the task with real mouse actions (page.mouse / click / hover) on a fresh page and record the observable outcome. (b) KEYBOARD: on a fresh page, try to complete it with keys only (Tab, Shift+Tab, Enter, Space, arrows, Escape, Home/End, PageUp/PageDown, typing) — never mouse, never element.focus()/click() via script. Try what a competent keyboard user would try, including another route in scope that reaches the same outcome. Record key sequences, what received focus (document.activeElement), and the outcome. For forms, compare mouse vs keyboard submitted parameters (the submission itself aborted and recorded).
- Verdict for keyboard: passable (outcome achievable by keyboard; note the route and whether via the same control or another route), blocked (not achievable; say exactly where it stops: never focusable, focusable but keys do nothing, focus trapped, content shown only on hover, etc.), or could_not_determine (explain).
- Put any judgement call in a `judgement` field. A purely visual problem (contrast, missing focus outline, missing alt text) is not "blocked" unless a keyboard-only user cannot achieve the outcome; mention such issues in notes only.

YAML FORMAT (follow exactly):
site: <name>
audited_at: "<UTC ISO time>"
auditor: independent reference agent (Playwright, keyboard-only by hand-written scripts)
method_notes: >
  <browser/version, viewport, safety routing, aborted attempts, files read, scripts used>
tasks:
  - id: <kebab-id>
    task: <one sentence>
    page: <path>
    controls: >
      <the DOM elements involved, with attributes that matter>
    mouse: completed | failed
    keyboard: passable | blocked | could_not_determine
    blocked_at: "<where it stops, or empty>"
    keyboard_route: "<same control | other route: ...>"
    evidence: >
      <mouse and keyboard steps and outcomes>
    judgement: "<any judgement call, or empty>"
    notes: >
      <other observations>

Validate each YAML with yaml.safe_load before finishing. Finish with a short summary per site: number of tasks and which are blocked and why.

TASK SELECTION (decide from the page, before judging any keyboard behaviour):
- Demo pages (kind: demo): every distinct interactive function on the page in scope that a mouse user can operate and that does something observable (opens/closes/expands/collapses something, shows a menu or tooltip, changes a value, moves a carousel/tab, submits a form, navigates to another page in scope). Include closing/collapsing what can be opened. Up to 15 tasks.
- Ordinary sites (kind: everyday): the start page's main functions a visitor uses: site search, the main navigation (open each kind of menu/dropdown once; following one link from it), one expandable/accordion/tab/carousel control of each kind present, and any other prominent interactive widget. Cookie/consent banners: record the choice you make, but it is not a task. Up to 10 tasks. Stay on the start page plus pages one link away inside the prefix.
- Do not skip a function because it looks accessible: passable tasks are as important as blocked ones.
