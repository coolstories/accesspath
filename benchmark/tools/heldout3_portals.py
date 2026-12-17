#!/usr/bin/env python3
"""Generator for the heldout3 exploration portals.

Writes four small fictional portals into benchmark/sites/<portal-id>/<page>.html:

    portal-permits   Brackenford Township permits desk      (5 workflow pages)
    portal-cowork    Lanternworks Commons member desk       (6 workflow pages)
    portal-pantry    Hollowbrook community pantry           (6 workflow pages)
    portal-repair    Spokeshave Cycle Works bicycle repair  (5 workflow pages)

The construction of every page, and the reason for its label in benchmark/heldout3_truth.yaml,
is documented here as Python comments. None of it is written into the served HTML: ids, class
names and copy in the pages are ordinary product wording and do not reveal labels.

Labels (blocked = keyboard alone cannot finish the task, mouse can):

    portal-permits/fence          blocked   (canvas lot diagram)       alt fence-form, preserves outcome
    portal-permits/fence-form     passable  (native form)
    portal-permits/inspection     passable  (custom spinbutton time picker, built correctly)
    portal-permits/dumpster       blocked   (drag-only placement)      alt null
    portal-permits/records        passable  (APG tabs hiding required fields)
    portal-cowork/room            blocked   (shadow DOM room cards)    alt room-request, outcome NOT preserved
    portal-cowork/room-request    passable  (native form, 2 of the 4 rooms)
    portal-cowork/desk            passable  (virtual-scrolling listbox, built correctly)
    portal-cowork/locker          blocked   (span stepper on pointerdown) alt null
    portal-cowork/event           blocked   (same-origin iframe Tab trap) alt null
    portal-cowork/mail            passable  (role=switch buttons)
    portal-pantry/volunteer       passable  (client-side routed wizard)
    portal-pantry/pickup          blocked   (focusable role=radio, mouseup only) alt null
    portal-pantry/donate-goods    passable  (disabled-looking but active button, chip checkboxes)
    portal-pantry/register        blocked   (div accordion hides required fields) alt register-short, outcome NOT preserved
    portal-pantry/register-short  passable  (native form, no dietary section)
    portal-pantry/drive           passable  (SVG radiogroup map, built correctly)
    portal-repair/tuneup          blocked   (focusable slider ignoring keys) alt tuneup-phone, preserves outcome, $4 fee
    portal-repair/tuneup-phone    passable  (native form, states $4 fee)
    portal-repair/parts           passable  (stepper with real buttons)
    portal-repair/warranty        blocked   (choice buttons appear only on hover) alt null
    portal-repair/trade-in        passable  (toast with an action button, focus moved to it)

Keyboard-unreachable (not workflow) pages:
    portal-permits/fee-schedule   link only inside a CSS :hover dropdown (visibility:hidden otherwise)
    portal-cowork/tour            link only inside a mouseenter popover on a non-focusable span
    portal-pantry/annual-report   a <div> card that navigates on click
    portal-repair/loyalty         promo banner <a href tabindex="-1">

Run:  python3 benchmark/tools/heldout3_portals.py
"""

from __future__ import annotations

import html
from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"

# ---------------------------------------------------------------------------------------------
# page skeleton

SKELETON = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@ · @@BRAND@@</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>
@@PORTAL_CSS@@
@@PAGE_CSS@@
</style>
</head>
<body>
<header class="site-header"><span class="brand">@@BRAND@@</span><nav>@@NAV@@</nav></header>
<main>
@@BODY@@
</main>
<footer class="site-footer">@@FOOTER@@</footer>
<script src="/sites/_shared/bench.js"></script>
<script>
@@SCRIPT@@
</script>
</body>
</html>
"""

PORTALS: dict[str, dict[str, str]] = {
    "portal-permits": {
        "brand": "Brackenford Township · Permits Desk",
        "footer": 'Brackenford Township Building Department (fictional). <a href="/sites/portal-permits/home">Permits home</a>',
        "css": r"""
body { background: #eceee6; font-family: Georgia, "Times New Roman", serif; }
.site-header { background: #234d2c; }
.site-header .brand { letter-spacing: .03em; }
main { border-top: 5px solid #a67c00; }
h1 { font-variant: small-caps; letter-spacing: .03em; }
button, .btn { background: #234d2c; border-color: #234d2c; }
.site-footer a { color: #234d2c; }
.aside { margin-top: 18px; font-size: 14px; color: #4a4f47; }
""",
    },
    "portal-cowork": {
        "brand": "Lanternworks Commons",
        "footer": 'Lanternworks Commons member services (fictional). <a href="/sites/portal-cowork/home">Member desk</a>',
        "css": r"""
body { background: #f3f0f8; }
.site-header { background: #3b2a5a; }
main { border-radius: 14px; border-color: #d9d0ea; box-shadow: 0 6px 20px rgba(59,42,90,.08); }
button, .btn { background: #6a4fa3; border-color: #6a4fa3; border-radius: 999px; padding: 8px 20px; }
input[type=text], input[type=email], select, textarea { border-radius: 8px; }
.site-footer a { color: #6a4fa3; }
.aside { margin-top: 18px; font-size: 14px; }
""",
    },
    "portal-pantry": {
        "brand": "Hollowbrook Community Pantry",
        "footer": 'Hollowbrook Community Pantry is a fictional organisation. <a href="/sites/portal-pantry/home">Back to the pantry</a>',
        "css": r"""
body { background: #fbf5ec; font-size: 16px; }
.site-header { background: #7a3e12; }
main { border: 2px dashed #e2c9a6; }
h1 { color: #7a3e12; }
button, .btn { background: #b5541b; border-color: #b5541b; border-radius: 6px; }
.site-footer a { color: #7a3e12; }
.aside { margin-top: 18px; font-size: 15px; }
""",
    },
    "portal-repair": {
        "brand": "SPOKESHAVE CYCLE WORKS",
        "footer": 'Spokeshave Cycle Works (fictional shop). <a href="/sites/portal-repair/home">Workshop home</a>',
        "css": r"""
body { background: #e9eef0; }
.site-header { background: #0f4c5c; }
.site-header .brand { font-family: ui-monospace, Menlo, Consolas, monospace; letter-spacing: .08em; }
main { border-left: 6px solid #e36414; }
h1 { font-family: ui-monospace, Menlo, Consolas, monospace; }
button, .btn { background: #0f4c5c; border-color: #0f4c5c; text-transform: uppercase; letter-spacing: .05em; font-size: 13px; }
.site-footer a { color: #0f4c5c; }
.aside { margin-top: 18px; font-size: 14px; }
""",
    },
}


def render(portal: str, title: str, body: str, script: str = "", css: str = "", nav: str | None = None) -> str:
    p = PORTALS[portal]
    if nav is None:
        nav = f'<a href="/sites/{portal}/home">Home</a>'
    out = SKELETON
    for key, value in {
        "@@TITLE@@": html.escape(title),
        "@@BRAND@@": html.escape(p["brand"]),
        "@@PORTAL_CSS@@": p["css"].strip(),
        "@@PAGE_CSS@@": css.strip(),
        "@@NAV@@": nav,
        "@@BODY@@": body.strip(),
        "@@FOOTER@@": p["footer"],
        "@@SCRIPT@@": script.strip(),
    }.items():
        out = out.replace(key, value)
    return out


PAGES: dict[tuple[str, str], str] = {}


def page(portal: str, name: str, title: str, body: str, script: str = "", css: str = "", nav: str | None = None) -> None:
    PAGES[(portal, name)] = render(portal, title, body, script, css, nav)


# =============================================================================================
# PORTAL 1: portal-permits (Brackenford Township permits desk)
# =============================================================================================

# home: start page. Five workflow links are ordinary <a href> elements (Tab stops). The header
# "Resources" item is a <span> (not focusable) whose dropdown panel is visibility:hidden until the
# CSS :hover rule shows it; there is no :focus-within rule. visibility:hidden elements are not
# focusable, so the "Fee schedule" link is never a Tab stop -> fee-schedule is keyboard-unreachable.
page(
    "portal-permits", "home", "Permits",
    nav=r"""<a href="/sites/portal-permits/home">Home</a>
<span class="drop">Resources &#9662;<span class="drop-panel"><a href="/sites/portal-permits/fee-schedule">Fee schedule</a><span class="muted">Counter hours: Mon&ndash;Thu, 8&ndash;4</span></span></span>""",
    css=r"""
.drop { position: relative; color: #e6f0f4; cursor: default; padding: 4px 0; }
.drop-panel { visibility: hidden; position: absolute; left: 0; top: 100%; background: #fff; border: 1px solid #8a8f96; padding: 10px 14px; min-width: 200px; z-index: 40; box-shadow: 0 4px 12px rgba(0,0,0,.15); }
.drop:hover .drop-panel { visibility: visible; }
.site-header nav .drop-panel a { color: #234d2c; display: block; margin: 0 0 6px; }
.drop-panel .muted { color: #555; font-size: 13px; }
.tasks { list-style: none; padding: 0; margin: 0; }
.tasks li { padding: 10px 0; border-bottom: 1px solid #e1e3da; }
.tasks li a { color: #234d2c; font-weight: 600; }
.tasks li span { display: block; color: #59605a; font-size: 14px; }
""",
    body=r"""
<h1>Permits &amp; inspections</h1>
<p class="lede">Most residential permits can be handled here without visiting the township office.</p>
<ul class="tasks">
  <li><a href="/sites/portal-permits/fence">Apply for a fence permit</a><span>Mark the fence line on your lot diagram.</span></li>
  <li><a href="/sites/portal-permits/fence-form">Fence permit &ndash; standard form</a><span>The same application, answered as a list of questions.</span></li>
  <li><a href="/sites/portal-permits/inspection">Book a site inspection</a><span>For permits that are already approved.</span></li>
  <li><a href="/sites/portal-permits/dumpster">Place a roll-off container</a><span>Driveway or curbside placement for up to two weeks.</span></li>
  <li><a href="/sites/portal-permits/records">Request public records</a><span>Plans, past permits and inspection reports.</span></li>
</ul>
""",
)

# fee-schedule: keyboard-unreachable information page (see home). Not a workflow page.
page(
    "portal-permits", "fee-schedule", "Fee schedule",
    body=r"""
<h1>Fee schedule</h1>
<p class="lede">Fees are charged when a permit is issued, not when you apply.</p>
<table>
  <thead><tr><th scope="col">Permit</th><th scope="col">Fee</th></tr></thead>
  <tbody>
    <tr><td>Fence, up to 6 feet</td><td>45 credits</td></tr>
    <tr><td>Roll-off container, curbside</td><td>30 credits per week</td></tr>
    <tr><td>Re-inspection</td><td>25 credits</td></tr>
    <tr><td>Records copies</td><td>No charge for electronic copies</td></tr>
  </tbody>
</table>
""",
)

# fence: BLOCKED. The fence line (which boundary of the lot) is required and can only be chosen
# by clicking near an edge of a <canvas> lot diagram. The canvas has no tabindex and no key
# handlers; there is no other control that sets the side (no hidden input, no select). Submitting
# without a side shows an error and records nothing. A mouse user clicks an edge (handler picks
# the nearest edge within 28 canvas px). Alternative: fence-form, which offers all four sides,
# height and material -> preserves_outcome true, no fee.
page(
    "portal-permits", "fence", "Fence permit",
    css=r"""
#lot { border: 1px solid #8a8f96; background: #fbfaf5; cursor: crosshair; display: block; }
""",
    body=r"""
<h1>Fence permit application</h1>
<p class="lede">Fences over four feet, and any fence on a corner lot, need a permit before construction.</p>
<form id="fence-app" novalidate>
  <div class="field"><label for="f-addr">Property address</label><input type="text" id="f-addr" autocomplete="street-address"></div>
  <div class="field">
    <span class="label" id="lot-label">Fence line</span>
    <p class="hint">Click the edge of the lot where the fence will be built.</p>
    <canvas id="lot" width="320" height="220" aria-labelledby="lot-label"></canvas>
    <p id="side-out" class="hint" aria-live="polite">No edge marked yet.</p>
  </div>
  <div class="row">
    <div class="field"><label for="f-height">Height</label>
      <select id="f-height"><option value="">Choose&hellip;</option><option>4 feet</option><option>5 feet</option><option>6 feet</option></select></div>
    <div class="field"><label for="f-material">Material</label>
      <select id="f-material"><option value="">Choose&hellip;</option><option>Wood</option><option>Vinyl</option><option>Chain link</option><option>Wrought iron</option></select></div>
  </div>
  <button type="submit">File application</button>
</form>
<p class="aside">Prefer a question-by-question version? <a href="/sites/portal-permits/fence-form">Use the standard fence form</a>.</p>
""",
    script=r"""
(function () {
  const cv = document.getElementById('lot');
  const ctx = cv.getContext('2d');
  const L = { x0: 40, y0: 30, x1: 280, y1: 190 };
  const NAMES = { N: 'North boundary', E: 'East boundary', S: 'South boundary', W: 'West boundary' };
  let side = '';
  function draw() {
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.fillStyle = '#f1eedf'; ctx.fillRect(L.x0, L.y0, L.x1 - L.x0, L.y1 - L.y0);
    ctx.fillStyle = '#c8b98f'; ctx.fillRect(120, 78, 80, 62);
    ctx.fillStyle = '#333'; ctx.font = '12px Georgia'; ctx.fillText('House', 143, 113);
    ctx.fillText('Street', 142, 212); ctx.fillText('N', 156, 20);
    for (const k of ['N', 'E', 'S', 'W']) {
      ctx.beginPath();
      ctx.lineWidth = k === side ? 7 : 2;
      ctx.strokeStyle = k === side ? '#a67c00' : '#555';
      if (k === 'N') { ctx.moveTo(L.x0, L.y0); ctx.lineTo(L.x1, L.y0); }
      if (k === 'S') { ctx.moveTo(L.x0, L.y1); ctx.lineTo(L.x1, L.y1); }
      if (k === 'W') { ctx.moveTo(L.x0, L.y0); ctx.lineTo(L.x0, L.y1); }
      if (k === 'E') { ctx.moveTo(L.x1, L.y0); ctx.lineTo(L.x1, L.y1); }
      ctx.stroke();
    }
  }
  cv.addEventListener('click', (e) => {
    const r = cv.getBoundingClientRect();
    const x = (e.clientX - r.left) * cv.width / r.width;
    const y = (e.clientY - r.top) * cv.height / r.height;
    const d = { N: Math.abs(y - L.y0), S: Math.abs(y - L.y1), W: Math.abs(x - L.x0), E: Math.abs(x - L.x1) };
    const best = Object.keys(d).sort((a, b) => d[a] - d[b])[0];
    if (d[best] > 28) return;
    side = best;
    draw();
    document.getElementById('side-out').textContent = 'Fence line: ' + NAMES[side];
  });
  draw();
  Bench.wire(document.getElementById('fence-app'), () => {
    if (!Bench.val('f-addr')) return 'Enter the property address.';
    if (!side) return 'Mark the edge of the lot where the fence will go.';
    if (!Bench.val('f-height') || !Bench.val('f-material')) return 'Choose a height and a material.';
    return { address: Bench.val('f-addr'), side: NAMES[side], height: Bench.val('f-height'), material: Bench.val('f-material') };
  }, 'Fence application filed');
})();
""",
)

# fence-form: PASSABLE. Plain native controls: text input, three <select>s (side has all four
# boundaries), native submit button. Every choice from the fence page is expressible here.
page(
    "portal-permits", "fence-form", "Fence permit (standard form)",
    body=r"""
<h1>Fence permit &ndash; standard form</h1>
<p class="lede">Answer each question; a plan reviewer will contact you within five working days.</p>
<form id="ff" novalidate>
  <div class="field"><label for="ff-addr">Property address</label><input type="text" id="ff-addr"></div>
  <div class="field"><label for="ff-side">Which boundary will the fence follow?</label>
    <select id="ff-side"><option value="">Select a boundary&hellip;</option><option>North boundary</option><option>East boundary</option><option>South boundary</option><option>West boundary</option></select></div>
  <div class="field"><label for="ff-height">Height</label>
    <select id="ff-height"><option value="">Choose&hellip;</option><option>4 feet</option><option>5 feet</option><option>6 feet</option></select></div>
  <div class="field"><label for="ff-material">Material</label>
    <select id="ff-material"><option value="">Choose&hellip;</option><option>Wood</option><option>Vinyl</option><option>Chain link</option><option>Wrought iron</option></select></div>
  <button type="submit">Submit fence application</button>
</form>
""",
    script=r"""
Bench.wire(document.getElementById('ff'), () => {
  const f = { address: Bench.val('ff-addr'), side: Bench.val('ff-side'), height: Bench.val('ff-height'), material: Bench.val('ff-material') };
  if (!f.address) return 'Enter the property address.';
  if (!f.side) return 'Choose the boundary the fence will follow.';
  if (!f.height || !f.material) return 'Choose a height and a material.';
  return f;
}, 'Fence application received');
""",
)

# inspection: PASSABLE (accessible negative control). The start time is a custom time picker:
# two role="spinbutton" <div>s with tabindex=0 that handle ArrowUp/ArrowDown/PageUp/PageDown/
# Home/End, expose aria-valuenow/aria-valuetext, and small up/down <button tabindex=-1> for the
# mouse (APG spinbutton pattern). Both spinbuttons start "not set" and the form refuses until
# both are set. Permit number and date are text inputs; inspection type is a native select.
page(
    "portal-permits", "inspection", "Book an inspection",
    css=r"""
.clock { display: flex; align-items: center; gap: 8px; }
.spin { display: flex; flex-direction: column; align-items: center; gap: 2px; }
.spin button { padding: 0 12px; font-size: 11px; line-height: 18px; background: #fff; color: #234d2c; }
.spin [role=spinbutton] { font: 20px/1.3 ui-monospace, Menlo, monospace; border: 1px solid #8a8f96; padding: 4px 10px; min-width: 60px; text-align: center; background: #fff; }
.colon { font-size: 22px; }
""",
    body=r"""
<h1>Book a site inspection</h1>
<p class="lede">The inspector arrives within a 45-minute window starting at the time you choose.</p>
<form id="insp" novalidate>
  <div class="field"><label for="in-permit">Permit number</label><input type="text" id="in-permit" placeholder="BP-0000"></div>
  <div class="field"><label for="in-kind">Inspection</label>
    <select id="in-kind"><option value="">Choose&hellip;</option><option>Footing</option><option>Framing</option><option>Electrical rough-in</option><option>Final</option></select></div>
  <div class="field"><label for="in-date">Date</label><input type="text" id="in-date" placeholder="YYYY-MM-DD"><div class="hint">Weekdays only, at least two days ahead.</div></div>
  <div class="field">
    <span class="label" id="t-lab">Window starts at</span>
    <div class="clock" role="group" aria-labelledby="t-lab">
      <div class="spin">
        <button type="button" tabindex="-1" id="in-hour-up" aria-label="Later hour">&#9650;</button>
        <div role="spinbutton" tabindex="0" id="in-hour" aria-label="Hour" aria-valuemin="7" aria-valuemax="15"></div>
        <button type="button" tabindex="-1" id="in-hour-down" aria-label="Earlier hour">&#9660;</button>
      </div>
      <span class="colon" aria-hidden="true">:</span>
      <div class="spin">
        <button type="button" tabindex="-1" id="in-min-up" aria-label="Later minutes">&#9650;</button>
        <div role="spinbutton" tabindex="0" id="in-min" aria-label="Minutes" aria-valuemin="0" aria-valuemax="45"></div>
        <button type="button" tabindex="-1" id="in-min-down" aria-label="Earlier minutes">&#9660;</button>
      </div>
    </div>
  </div>
  <button type="submit">Book inspection</button>
</form>
""",
    script=r"""
(function () {
  const pad = (n) => String(n).padStart(2, '0');
  function spin(id, values) {
    const el = document.getElementById(id);
    let idx = -1;
    function render() {
      if (idx < 0) { el.textContent = '--'; el.setAttribute('aria-valuetext', 'not set'); el.removeAttribute('aria-valuenow'); }
      else { el.textContent = pad(values[idx]); el.setAttribute('aria-valuenow', String(values[idx])); el.setAttribute('aria-valuetext', pad(values[idx])); }
    }
    function step(d) {
      if (idx < 0) idx = d > 0 ? 0 : values.length - 1;
      else idx = Math.min(values.length - 1, Math.max(0, idx + d));
      render();
    }
    el.addEventListener('keydown', (e) => {
      const m = { ArrowUp: 1, ArrowDown: -1, PageUp: 2, PageDown: -2 };
      if (e.key in m) { e.preventDefault(); step(m[e.key]); }
      else if (e.key === 'Home') { e.preventDefault(); idx = 0; render(); }
      else if (e.key === 'End') { e.preventDefault(); idx = values.length - 1; render(); }
    });
    document.getElementById(id + '-up').addEventListener('click', () => { step(1); el.focus(); });
    document.getElementById(id + '-down').addEventListener('click', () => { step(-1); el.focus(); });
    render();
    return () => (idx < 0 ? null : values[idx]);
  }
  const hour = spin('in-hour', [7, 8, 9, 10, 11, 12, 13, 14, 15]);
  const minute = spin('in-min', [0, 15, 30, 45]);
  Bench.wire(document.getElementById('insp'), () => {
    if (!Bench.val('in-permit')) return 'Enter the permit number.';
    if (!Bench.val('in-kind')) return 'Choose which inspection you need.';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(Bench.val('in-date'))) return 'Enter the date as YYYY-MM-DD.';
    if (hour() === null || minute() === null) return 'Set the hour and minutes for the arrival window.';
    return { permit: Bench.val('in-permit'), inspection: Bench.val('in-kind'), date: Bench.val('in-date'), start: pad(hour()) + ':' + pad(minute()) };
  }, 'Inspection booked');
})();
""",
)

# dumpster: BLOCKED. Placement (Driveway / Street at the curb) is required and is set only by
# dragging the container token (#bin, a <div> with an SVG, no tabindex) with pointerdown /
# pointermove / pointerup and dropping it inside a zone rectangle. The zones have no click or
# key handlers and are not focusable. No keyboard path sets the placement, so the submit handler
# refuses. Mouse: press on the token, move into a zone, release. No other page on the portal
# requests a container -> alternative null.
page(
    "portal-permits", "dumpster", "Roll-off container",
    css=r"""
.sketch { display: flex; gap: 16px; align-items: stretch; }
.dock { width: 110px; border: 1px dashed #8a8f96; display: flex; align-items: center; justify-content: center; min-height: 120px; }
.bin { width: 72px; height: 44px; cursor: grab; touch-action: none; user-select: none; }
.bin.lifted { cursor: grabbing; opacity: .85; z-index: 60; }
.zones { display: flex; gap: 12px; flex: 1; }
.zone { flex: 1; min-height: 120px; border: 2px solid #b8bdb2; padding: 8px; background: repeating-linear-gradient(45deg, #f3f4ef, #f3f4ef 8px, #e8eae2 8px, #e8eae2 16px); }
.zname { font-size: 13px; font-weight: 600; display: block; margin-bottom: 8px; }
""",
    body=r"""
<h1>Roll-off container placement</h1>
<p class="lede">Containers may sit on a private driveway or, for a weekly fee, at the curb.</p>
<form id="dump" novalidate>
  <div class="field"><label for="d-addr">Address</label><input type="text" id="d-addr"></div>
  <div class="row">
    <div class="field"><label for="d-start">Delivery date</label><input type="text" id="d-start" placeholder="YYYY-MM-DD"></div>
    <div class="field"><label for="d-days">How long?</label>
      <select id="d-days"><option value="">Choose&hellip;</option><option>3 days</option><option>7 days</option><option>14 days</option></select></div>
  </div>
  <div class="field">
    <span class="label">Placement</span>
    <p class="hint">Move the container onto the site sketch.</p>
    <div class="sketch">
      <div class="dock"><div id="bin" class="bin" title="Container">
        <svg viewBox="0 0 72 44" width="72" height="44" aria-hidden="true"><rect x="2" y="6" width="68" height="32" rx="3" fill="#a67c00"/><rect x="8" y="12" width="56" height="4" fill="#7b5c00"/><circle cx="16" cy="40" r="4" fill="#333"/><circle cx="56" cy="40" r="4" fill="#333"/></svg>
      </div></div>
      <div class="zones">
        <div class="zone" data-zone="Driveway"><span class="zname">Driveway</span><div class="slot-in"></div></div>
        <div class="zone" data-zone="Street, at the curb"><span class="zname">Street, at the curb</span><div class="slot-in"></div></div>
      </div>
    </div>
    <p id="d-out" class="hint" aria-live="polite">Not placed yet.</p>
  </div>
  <button type="submit">Request placement</button>
</form>
""",
    script=r"""
(function () {
  const bin = document.getElementById('bin');
  const out = document.getElementById('d-out');
  let placement = '';
  let drag = null;
  bin.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    const r = bin.getBoundingClientRect();
    drag = { dx: e.clientX - r.left, dy: e.clientY - r.top };
    bin.classList.add('lifted');
  });
  document.addEventListener('pointermove', (e) => {
    if (!drag) return;
    bin.style.position = 'fixed';
    bin.style.left = (e.clientX - drag.dx) + 'px';
    bin.style.top = (e.clientY - drag.dy) + 'px';
  });
  document.addEventListener('pointerup', (e) => {
    if (!drag) return;
    drag = null;
    bin.classList.remove('lifted');
    bin.style.position = ''; bin.style.left = ''; bin.style.top = '';
    for (const z of document.querySelectorAll('.zone')) {
      const r = z.getBoundingClientRect();
      if (e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom) {
        z.querySelector('.slot-in').append(bin);
        placement = z.dataset.zone;
        out.textContent = 'Container placed: ' + placement;
        return;
      }
    }
  });
  Bench.wire(document.getElementById('dump'), () => {
    if (!Bench.val('d-addr')) return 'Enter the address.';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(Bench.val('d-start'))) return 'Enter the delivery date as YYYY-MM-DD.';
    if (!Bench.val('d-days')) return 'Choose how long the container will stay.';
    if (!placement) return 'Show where the container will be placed.';
    return { address: Bench.val('d-addr'), start: Bench.val('d-start'), duration: Bench.val('d-days'), placement };
  }, 'Placement request sent');
})();
""",
)

# records: PASSABLE (accessible negative control). Required fields are split across three tabs
# built to the APG tabs pattern: <button role="tab"> with roving tabindex (only the selected tab
# is a Tab stop), ArrowLeft/ArrowRight/Home/End move focus and activate (automatic activation),
# Enter/Space/click activate. Inactive panels use the hidden attribute, so their fields are not
# Tab stops until the tab is activated -- reachable by keyboard via the arrows. The submit button
# sits after the panels. Delivery is a native radio group. Missing fields switch to the right tab.
page(
    "portal-permits", "records", "Records request",
    css=r"""
[role=tablist] { display: flex; gap: 4px; border-bottom: 2px solid #234d2c; margin-bottom: 14px; }
[role=tab] { background: #f1f2ec; color: #234d2c; border: 1px solid #b8bdb2; border-bottom: none; border-radius: 4px 4px 0 0; }
[role=tab][aria-selected=true] { background: #234d2c; color: #fff; }
[role=tabpanel] { padding: 4px 0 10px; }
""",
    body=r"""
<h1>Public records request</h1>
<p class="lede">Requests are answered within ten working days.</p>
<form id="rec" novalidate>
  <div role="tablist" aria-label="Request details">
    <button type="button" role="tab" id="tab-who" aria-selected="true" aria-controls="panel-who" tabindex="0">Requester</button>
    <button type="button" role="tab" id="tab-what" aria-selected="false" aria-controls="panel-what" tabindex="-1">Records</button>
    <button type="button" role="tab" id="tab-how" aria-selected="false" aria-controls="panel-how" tabindex="-1">Delivery</button>
  </div>
  <div role="tabpanel" id="panel-who" aria-labelledby="tab-who">
    <div class="field"><label for="r-name">Full name</label><input type="text" id="r-name"></div>
    <div class="field"><label for="r-email">Email</label><input type="email" id="r-email"></div>
  </div>
  <div role="tabpanel" id="panel-what" aria-labelledby="tab-what" hidden>
    <div class="field"><label for="r-desc">Describe the records</label><textarea id="r-desc"></textarea></div>
    <div class="field"><label for="r-range">Period</label>
      <select id="r-range"><option value="">Choose&hellip;</option><option>Last 12 months</option><option>One to five years ago</option><option>Older than five years</option></select></div>
  </div>
  <div role="tabpanel" id="panel-how" aria-labelledby="tab-how" hidden>
    <fieldset><legend>How should we send them?</legend>
      <label><input type="radio" name="delivery" value="Email copy"> Email copy</label><br>
      <label><input type="radio" name="delivery" value="Paper copy by post"> Paper copy by post</label><br>
      <label><input type="radio" name="delivery" value="Inspect at the office"> Inspect at the office</label>
    </fieldset>
  </div>
  <button type="submit">Send request</button>
</form>
""",
    script=r"""
(function () {
  const tabs = Array.from(document.querySelectorAll('[role=tab]'));
  function activate(t, focus) {
    for (const x of tabs) {
      const on = x === t;
      x.setAttribute('aria-selected', String(on));
      x.tabIndex = on ? 0 : -1;
      document.getElementById(x.getAttribute('aria-controls')).hidden = !on;
    }
    if (focus) t.focus();
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => activate(t, false));
    t.addEventListener('keydown', (e) => {
      let j = null;
      if (e.key === 'ArrowRight') j = (i + 1) % tabs.length;
      else if (e.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
      else if (e.key === 'Home') j = 0;
      else if (e.key === 'End') j = tabs.length - 1;
      if (j !== null) { e.preventDefault(); activate(tabs[j], true); }
    });
  });
  const form = document.getElementById('rec');
  Bench.wire(form, () => {
    const d = form.querySelector('input[name=delivery]:checked');
    if (!Bench.val('r-name') || !Bench.val('r-email').includes('@')) { activate(tabs[0], false); return 'Add your name and email under Requester.'; }
    if (!Bench.val('r-desc') || !Bench.val('r-range')) { activate(tabs[1], false); return 'Describe the records and choose a period.'; }
    if (!d) { activate(tabs[2], false); return 'Choose how the records should be delivered.'; }
    return { name: Bench.val('r-name'), email: Bench.val('r-email'), records: Bench.val('r-desc'), period: Bench.val('r-range'), delivery: d.value };
  }, 'Records request logged');
})();
""",
)


# =============================================================================================
# PORTAL 2: portal-cowork (Lanternworks Commons member desk)
# =============================================================================================

# home: six workflow links as <a class="tile" href> cards (all Tab stops). "New to the building?"
# is followed by an info glyph inside a <span> (no tabindex). mouseenter on the span un-hides a
# popover containing the "Book a walk-through" link; mouseleave hides it. Hidden ([hidden] ->
# display:none) links are not focusable and nothing un-hides on focus -> tour is
# keyboard-unreachable.
page(
    "portal-cowork", "home", "Member desk",
    css=r"""
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.tile { display: block; border: 1px solid #d9d0ea; border-radius: 12px; padding: 14px 16px; text-decoration: none; color: #2b1f44; background: #fbfaff; }
.tile:hover { border-color: #6a4fa3; }
.tile strong { display: block; font-size: 16px; }
.tile span { color: #5d5470; font-size: 13px; }
.newhere { margin-top: 22px; color: #4a4258; }
.tip { position: relative; display: inline-block; width: 22px; height: 22px; border-radius: 50%; background: #e6def5; color: #3b2a5a; text-align: center; line-height: 22px; cursor: help; }
.tip-pop { position: absolute; left: 0; top: 100%; width: 240px; background: #fff; color: #2b1f44; border: 1px solid #6a4fa3; border-radius: 10px; padding: 10px 12px; text-align: left; line-height: 1.4; box-shadow: 0 6px 18px rgba(59,42,90,.2); z-index: 30; }
""",
    body=r"""
<h1>Member desk</h1>
<p class="lede">Bookings and services for Lanternworks members, all in one place.</p>
<div class="grid2">
  <a class="tile" href="/sites/portal-cowork/room"><strong>Meeting rooms</strong><span>Pick a room and a time slot</span></a>
  <a class="tile" href="/sites/portal-cowork/room-request"><strong>Ask the front desk for a room</strong><span>We find a room and confirm by email</span></a>
  <a class="tile" href="/sites/portal-cowork/desk"><strong>Hot desks</strong><span>Reserve a desk for a day</span></a>
  <a class="tile" href="/sites/portal-cowork/locker"><strong>Lockers</strong><span>Monthly locker rental</span></a>
  <a class="tile" href="/sites/portal-cowork/event"><strong>Event space</strong><span>Enquire about the ground-floor hall</span></a>
  <a class="tile" href="/sites/portal-cowork/mail"><strong>Mail &amp; parcels</strong><span>Choose how we handle your post</span></a>
</div>
<p class="newhere">New to the building? <span class="tip" id="tour-tip">i<span class="tip-pop" hidden>Walk-throughs run every Friday at noon. <a href="/sites/portal-cowork/tour">Book a walk-through</a></span></span></p>
""",
    script=r"""
(function () {
  const tip = document.getElementById('tour-tip');
  const pop = tip.querySelector('.tip-pop');
  tip.addEventListener('mouseenter', () => { pop.hidden = false; });
  tip.addEventListener('mouseleave', () => { pop.hidden = true; });
})();
""",
)

# tour: keyboard-unreachable information page (see home). Not a workflow page.
page(
    "portal-cowork", "tour", "Walk-through",
    body=r"""
<h1>Building walk-through</h1>
<p class="lede">A thirty-minute tour of the studios, the quiet floor and the roof terrace.</p>
<p>Tours meet at the front desk every Friday at noon. Guests are welcome; no booking reference is needed.</p>
""",
)

# room: BLOCKED. The required room is chosen in a custom element <room-picker> whose open
# shadow root renders four <div class="rcard"> cards with a delegated click listener; the cards
# have no tabindex, no role and no key handling, and the host element is not focusable. Day,
# slot and host name are native controls. Without a room the form refuses. Mouse: click a card.
# Alternative: room-request reaches the same goal (a meeting room booking) by keyboard, but only
# offers two of the four rooms (Larch, Juniper) -> preserves_outcome false.
page(
    "portal-cowork", "room", "Meeting rooms",
    body=r"""
<h1>Book a meeting room</h1>
<p class="lede">Rooms can be held for one-hour slots, up to two weeks ahead.</p>
<form id="rm" novalidate>
  <div class="field"><span class="label">Room</span><room-picker id="rm-picker"></room-picker>
    <p id="rm-out" class="hint" aria-live="polite">No room selected.</p></div>
  <div class="row">
    <div class="field"><label for="rm-day">Day</label>
      <select id="rm-day"><option value="">Choose&hellip;</option><option>Monday</option><option>Tuesday</option><option>Wednesday</option><option>Thursday</option><option>Friday</option></select></div>
    <div class="field"><label for="rm-slot">Slot</label>
      <select id="rm-slot"><option value="">Choose&hellip;</option><option>09:00&ndash;10:00</option><option>11:00&ndash;12:00</option><option>14:00&ndash;15:00</option><option>16:00&ndash;17:00</option></select></div>
  </div>
  <div class="field"><label for="rm-host">Booked by</label><input type="text" id="rm-host"></div>
  <button type="submit">Hold this room</button>
</form>
<p class="aside">Not sure which room you need? <a href="/sites/portal-cowork/room-request">Ask the front desk instead</a>.</p>
""",
    script=r"""
(function () {
  const ROOMS = [
    { n: 'Larch', seats: 4, kit: 'screen' },
    { n: 'Juniper', seats: 10, kit: 'whiteboard wall' },
    { n: 'Alder', seats: 6, kit: 'video bar' },
    { n: 'Rowan', seats: 16, kit: 'projector' },
  ];
  class RoomPicker extends HTMLElement {
    constructor() {
      super();
      const root = this.attachShadow({ mode: 'open' });
      root.innerHTML = '<style>.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}' +
        '.rcard{border:1px solid #c9bde3;border-radius:12px;padding:12px;cursor:pointer;background:#fff;font:14px system-ui}' +
        '.rcard strong{display:block;font-size:16px;color:#2b1f44}.rcard span{color:#5d5470;font-size:12px}' +
        '.rcard.on{border:2px solid #6a4fa3;background:#efe9fb}</style><div class="grid">' +
        ROOMS.map((r) => `<div class="rcard" data-room="${r.n}"><strong>${r.n}</strong><span>${r.seats} seats &middot; ${r.kit}</span></div>`).join('') +
        '</div>';
      this.value = '';
      root.querySelector('.grid').addEventListener('click', (e) => {
        const c = e.target.closest('.rcard');
        if (!c) return;
        root.querySelectorAll('.rcard').forEach((x) => x.classList.toggle('on', x === c));
        this.value = c.dataset.room;
        this.dispatchEvent(new CustomEvent('change', { bubbles: true }));
      });
    }
  }
  customElements.define('room-picker', RoomPicker);
  const picker = document.getElementById('rm-picker');
  picker.addEventListener('change', () => { document.getElementById('rm-out').textContent = 'Selected: ' + picker.value; });
  Bench.wire(document.getElementById('rm'), () => {
    if (!picker.value) return 'Pick a room.';
    if (!Bench.val('rm-day') || !Bench.val('rm-slot')) return 'Choose a day and a slot.';
    if (!Bench.val('rm-host')) return 'Tell us who the booking is for.';
    return { room: picker.value, day: Bench.val('rm-day'), slot: Bench.val('rm-slot'), host: Bench.val('rm-host') };
  }, 'Room held');
})();
""",
)

# room-request: PASSABLE. Native form; the room select lists only Larch and Juniper (the other
# two rooms are not offered), which is why it does not preserve the outcome of room.
page(
    "portal-cowork", "room-request", "Room request",
    body=r"""
<h1>Ask the front desk for a room</h1>
<p class="lede">Tell us what you need and the desk team will hold a room for you.</p>
<form id="rq" novalidate>
  <div class="field"><label for="rq-name">Your name</label><input type="text" id="rq-name"></div>
  <div class="field"><label for="rq-room">Preferred room</label>
    <select id="rq-room"><option value="">Choose&hellip;</option><option>Larch (4 seats)</option><option>Juniper (10 seats)</option></select></div>
  <div class="field"><label for="rq-day">Day</label>
    <select id="rq-day"><option value="">Choose&hellip;</option><option>Monday</option><option>Tuesday</option><option>Wednesday</option><option>Thursday</option><option>Friday</option></select></div>
  <div class="field"><label for="rq-notes">Anything else?</label><textarea id="rq-notes"></textarea></div>
  <button type="submit">Send to the front desk</button>
</form>
""",
    script=r"""
Bench.wire(document.getElementById('rq'), () => {
  const f = { name: Bench.val('rq-name'), room: Bench.val('rq-room'), day: Bench.val('rq-day'), notes: Bench.val('rq-notes') };
  if (!f.name) return 'Add your name.';
  if (!f.room || !f.day) return 'Choose a room and a day.';
  return f;
}, 'Request passed to the front desk');
""",
)

# desk: PASSABLE (accessible negative control). 300 desks in a virtual-scrolling list: only the
# rows near the viewport are rendered, recycled on scroll. The scroll container is the listbox
# (role=listbox, tabindex=0, aria-activedescendant); focus sets the active row, ArrowUp/Down/
# Home/End move it (scrolling it into view, which re-renders), Space/Enter select. Mouse click
# on a row selects. Day is a native select. The form refuses without a desk. Focus and selection
# only update rows already rendered (mark()), never rebuild them, so a mouse click that focuses
# the listbox keeps its target row between mousedown and mouseup.
page(
    "portal-cowork", "desk", "Hot desks",
    css=r"""
.vlist { position: relative; height: 224px; overflow-y: auto; border: 1px solid #c9bde3; border-radius: 10px; background: #fff; max-width: 360px; }
.vinner { position: relative; }
.vrow { position: absolute; left: 0; right: 0; height: 32px; line-height: 32px; padding: 0 12px; cursor: pointer; border-bottom: 1px solid #f0ecf7; }
.vrow.cur { background: #efe9fb; }
.vrow[aria-selected=true] { background: #6a4fa3; color: #fff; }
.vlist:focus-visible .vrow.cur { outline: 2px solid #c4570c; outline-offset: -2px; }
.vrow small { color: inherit; opacity: .75; }
""",
    body=r"""
<h1>Reserve a hot desk</h1>
<p class="lede">All three open-plan floors, listed in floor order.</p>
<form id="desk-form" novalidate>
  <div class="field"><label for="dk-day">Day</label>
    <select id="dk-day"><option value="">Choose a day&hellip;</option><option>Monday</option><option>Tuesday</option><option>Wednesday</option><option>Thursday</option><option>Friday</option></select></div>
  <div class="field"><span class="label" id="dk-lab">Desk</span>
    <div id="desk-list" class="vlist" role="listbox" tabindex="0" aria-labelledby="dk-lab"><div class="vinner"></div></div>
    <p id="dk-out" class="hint" aria-live="polite">No desk chosen.</p></div>
  <button type="submit">Claim desk</button>
</form>
""",
    script=r"""
(function () {
  const N = 300, H = 32;
  const box = document.getElementById('desk-list');
  const inner = box.querySelector('.vinner');
  const out = document.getElementById('dk-out');
  const name = (i) => 'Desk ' + 'ABC'[Math.floor(i / 100)] + '-' + String(i % 100 + 1).padStart(3, '0');
  let active = -1, chosen = -1;
  inner.style.height = (N * H) + 'px';
  function render() {
    const first = Math.max(0, Math.floor(box.scrollTop / H) - 3);
    const last = Math.min(N - 1, first + Math.ceil(box.clientHeight / H) + 6);
    inner.textContent = '';
    for (let i = first; i <= last; i++) {
      const o = document.createElement('div');
      o.setAttribute('role', 'option');
      o.id = 'desk-' + i;
      o.className = 'vrow' + (i === active ? ' cur' : '');
      o.style.top = (i * H) + 'px';
      o.textContent = name(i);
      if (i % 7 === 3) { const s = document.createElement('small'); s.textContent = ' · by a window'; o.append(s); }
      o.setAttribute('aria-selected', String(i === chosen));
      o.setAttribute('aria-posinset', String(i + 1));
      o.setAttribute('aria-setsize', String(N));
      inner.append(o);
    }
    if (active >= 0) box.setAttribute('aria-activedescendant', 'desk-' + active);
    else box.removeAttribute('aria-activedescendant');
  }
  function ensureVisible() {
    const top = active * H;
    if (top < box.scrollTop) box.scrollTop = top;
    else if (top + H > box.scrollTop + box.clientHeight) box.scrollTop = top + H - box.clientHeight;
  }
  function mark() {
    inner.querySelectorAll('[role=option]').forEach((o) => {
      const i = Number(o.id.slice(5));
      o.classList.toggle('cur', i === active);
      o.setAttribute('aria-selected', String(i === chosen));
    });
    if (active >= 0) box.setAttribute('aria-activedescendant', 'desk-' + active);
  }
  function choose(i) { chosen = i; out.textContent = 'Selected: ' + name(i); mark(); }
  box.addEventListener('scroll', render);
  box.addEventListener('focus', () => { if (active < 0) { active = chosen >= 0 ? chosen : 0; mark(); } });
  box.addEventListener('click', (e) => {
    const o = e.target.closest('[role=option]');
    if (!o) return;
    active = Number(o.id.slice(5));
    choose(active);
  });
  box.addEventListener('keydown', (e) => {
    let a = active;
    if (e.key === 'ArrowDown') a = Math.min(N - 1, active + 1);
    else if (e.key === 'ArrowUp') a = Math.max(0, active - 1);
    else if (e.key === 'Home') a = 0;
    else if (e.key === 'End') a = N - 1;
    else if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); if (active >= 0) choose(active); return; }
    else return;
    e.preventDefault();
    active = a;
    ensureVisible();
    render();
  });
  render();
  Bench.wire(document.getElementById('desk-form'), () => {
    if (!Bench.val('dk-day')) return 'Choose a day.';
    if (chosen < 0) return 'Choose a desk from the list.';
    return { day: Bench.val('dk-day'), desk: name(chosen) };
  }, 'Desk reserved');
})();
""",
)

# locker: BLOCKED. The number of months (required, at least 1) is changed only by two <span>
# glyphs (minus/plus) inside a container with a delegated pointerdown listener. The spans have
# no tabindex and no key handling; the count is an <output>, which is not focusable or editable.
# Name and size are native. Keyboard users can never raise the count above 0, so the form
# refuses. No other page rents lockers -> alternative null.
page(
    "portal-cowork", "locker", "Lockers",
    css=r"""
.stepper { display: inline-flex; align-items: center; border: 1px solid #c9bde3; border-radius: 999px; overflow: hidden; background: #fff; }
.stepper .st { width: 38px; height: 34px; line-height: 34px; text-align: center; font-size: 20px; color: #6a4fa3; cursor: pointer; user-select: none; }
.stepper .st:hover { background: #efe9fb; }
.stepper output { min-width: 40px; text-align: center; font-weight: 700; }
""",
    body=r"""
<h1>Rent a locker</h1>
<p class="lede">Lockers are on the lower ground floor, next to the showers.</p>
<form id="lk" novalidate>
  <div class="field"><label for="lk-name">Member name</label><input type="text" id="lk-name"></div>
  <fieldset><legend>Locker size</legend>
    <label><input type="radio" name="size" value="Small"> Small (shoebox)</label><br>
    <label><input type="radio" name="size" value="Medium"> Medium (backpack)</label><br>
    <label><input type="radio" name="size" value="Tall"> Tall (coat and bag)</label>
  </fieldset>
  <div class="field"><span class="label">Months</span>
    <div class="stepper" id="lk-step"><span class="st" data-d="-1">&minus;</span><output id="lk-months">0</output><span class="st" data-d="1">+</span></div>
    <p class="hint">Billed monthly with your membership.</p></div>
  <button type="submit">Rent locker</button>
</form>
""",
    script=r"""
(function () {
  let months = 0;
  const out = document.getElementById('lk-months');
  document.getElementById('lk-step').addEventListener('pointerdown', (e) => {
    const s = e.target.closest('.st');
    if (!s) return;
    e.preventDefault();
    months = Math.max(0, Math.min(12, months + Number(s.dataset.d)));
    out.textContent = String(months);
  });
  const form = document.getElementById('lk');
  Bench.wire(form, () => {
    const size = form.querySelector('input[name=size]:checked');
    if (!Bench.val('lk-name')) return 'Add the member name.';
    if (!size) return 'Choose a locker size.';
    if (months < 1) return 'Choose for how many months.';
    return { name: Bench.val('lk-name'), size: size.value, months: String(months) };
  }, 'Locker reserved');
})();
""",
)

# event: BLOCKED (keyboard trap). The required date is chosen in a same-origin <iframe srcdoc>
# "Venue availability" widget of real <button>s (so a keyboard user can pick a date inside it).
# The iframe's document has a keydown listener that preventDefaults every Tab / Shift+Tab and
# cycles focus among its own buttons, and ignores Escape. Once focus enters the frame (from
# either direction) it can never leave by keyboard, so the submit button (and the fields after
# the frame) can't be reached after a date is picked. Picking a date from inside the frame calls
# parent.setVenueDay(); the outer form refuses without a date. Mouse: click a day, then click
# elsewhere. No other page enquires about the event space -> alternative null.
EVENT_FRAME = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body { font: 14px system-ui, sans-serif; margin: 10px; color: #2b1f44; }
.days { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; }
.days button { padding: 8px 0; border: 1px solid #6a4fa3; background: #fff; color: #2b1f44; border-radius: 8px; cursor: pointer; font: inherit; }
.days button[aria-pressed=true] { background: #6a4fa3; color: #fff; }
.days button:focus-visible { outline: 3px solid #c4570c; outline-offset: 1px; }
p { margin: 0 0 8px; font-weight: 600; }
</style></head><body>
<p>Hall availability, October</p>
<div class="days">
<button type="button" data-day="Mon 5 Oct" aria-pressed="false">Mon 5</button>
<button type="button" data-day="Tue 6 Oct" aria-pressed="false">Tue 6</button>
<button type="button" data-day="Wed 7 Oct" aria-pressed="false">Wed 7</button>
<button type="button" data-day="Thu 8 Oct" aria-pressed="false">Thu 8</button>
<button type="button" data-day="Fri 9 Oct" aria-pressed="false">Fri 9</button>
<button type="button" data-day="Mon 12 Oct" aria-pressed="false">Mon 12</button>
<button type="button" data-day="Tue 13 Oct" aria-pressed="false">Tue 13</button>
<button type="button" data-day="Wed 14 Oct" aria-pressed="false">Wed 14</button>
<button type="button" data-day="Thu 15 Oct" aria-pressed="false">Thu 15</button>
<button type="button" data-day="Fri 16 Oct" aria-pressed="false">Fri 16</button>
</div>
<script>
(function () {
  var list = function () { return Array.prototype.slice.call(document.querySelectorAll('button')); };
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Tab') return;
    e.preventDefault();
    var items = list();
    var i = items.indexOf(document.activeElement);
    i = e.shiftKey ? (i <= 0 ? items.length - 1 : i - 1) : (i + 1) % items.length;
    items[i].focus();
  });
  document.querySelector('.days').addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (!b) return;
    list().forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
    if (parent && parent.setVenueDay) parent.setVenueDay(b.getAttribute('data-day'));
  });
})();
</script></body></html>"""

page(
    "portal-cowork", "event", "Event space",
    css=r"""
.avail { width: 100%; max-width: 520px; height: 150px; border: 1px solid #c9bde3; border-radius: 10px; background: #fff; display: block; }
""",
    body=r"""
<h1>Event space enquiry</h1>
<p class="lede">The ground-floor hall seats up to 120 and comes with a small kitchen.</p>
<form id="ev" novalidate>
  <div class="field"><label for="ev-org">Organiser name</label><input type="text" id="ev-org"></div>
  <div class="field"><span class="label">Date</span>
    <iframe class="avail" title="Venue availability" srcdoc="@@FRAME@@"></iframe>
    <p id="ev-out" class="hint" aria-live="polite">No date picked.</p></div>
  <div class="field"><label for="ev-guests">Expected guests</label>
    <select id="ev-guests"><option value="">Choose&hellip;</option><option>Up to 20</option><option>21&ndash;50</option><option>51&ndash;120</option></select></div>
  <div class="field"><label for="ev-kind">What kind of event?</label><input type="text" id="ev-kind" placeholder="Workshop, launch, meetup&hellip;"></div>
  <button type="submit">Send enquiry</button>
</form>
""".replace("@@FRAME@@", html.escape(EVENT_FRAME, quote=True)),
    script=r"""
(function () {
  let day = '';
  window.setVenueDay = (d) => { day = d; document.getElementById('ev-out').textContent = 'Date: ' + d; };
  Bench.wire(document.getElementById('ev'), () => {
    if (!Bench.val('ev-org')) return 'Add the organiser name.';
    if (!day) return 'Pick a date from the availability calendar.';
    if (!Bench.val('ev-guests')) return 'Choose the expected number of guests.';
    return { organiser: Bench.val('ev-org'), date: day, guests: Bench.val('ev-guests'), kind: Bench.val('ev-kind') };
  }, 'Enquiry sent to the events team');
})();
""",
)

# mail: PASSABLE (accessible negative control). Three custom-looking pill toggles are real
# <button type="button" role="switch" aria-checked> elements; click (and therefore Enter/Space)
# toggles aria-checked. At least one must be on; name, member number and email are text inputs.
page(
    "portal-cowork", "mail", "Mail handling",
    css=r"""
.sw { display: flex; align-items: center; gap: 12px; background: none; color: #2b1f44; border: none; padding: 6px 0; border-radius: 6px; text-align: left; }
.sw .track { position: relative; width: 42px; height: 24px; border-radius: 12px; background: #c9c3d6; flex: none; transition: background .15s; }
.sw .track::after { content: ''; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; }
.sw[aria-checked=true] .track { background: #6a4fa3; }
.sw[aria-checked=true] .track::after { left: 21px; }
""",
    body=r"""
<h1>Mail &amp; parcels</h1>
<p class="lede">Choose what the front desk does with post that arrives for you.</p>
<form id="ml" novalidate>
  <div class="row">
    <div class="field"><label for="ml-name">Name</label><input type="text" id="ml-name"></div>
    <div class="field"><label for="ml-unit">Member number</label><input type="text" id="ml-unit"></div>
  </div>
  <div class="field"><span class="label">Services</span>
    <button type="button" class="sw" role="switch" aria-checked="false" id="sw-hold"><span class="track"></span>Hold parcels at the desk</button>
    <button type="button" class="sw" role="switch" aria-checked="false" id="sw-scan"><span class="track"></span>Scan envelopes and email me</button>
    <button type="button" class="sw" role="switch" aria-checked="false" id="sw-fwd"><span class="track"></span>Forward letters weekly</button>
  </div>
  <div class="field"><label for="ml-email">Email for notifications</label><input type="email" id="ml-email"></div>
  <button type="submit">Save mail preferences</button>
</form>
""",
    script=r"""
(function () {
  const sws = Array.from(document.querySelectorAll('[role=switch]'));
  sws.forEach((s) => s.addEventListener('click', () => s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true'))));
  Bench.wire(document.getElementById('ml'), () => {
    const on = sws.filter((s) => s.getAttribute('aria-checked') === 'true').map((s) => s.textContent.trim());
    if (!Bench.val('ml-name') || !Bench.val('ml-unit')) return 'Add your name and member number.';
    if (!on.length) return 'Turn on at least one service.';
    if (!Bench.val('ml-email').includes('@')) return 'Add an email for notifications.';
    return { name: Bench.val('ml-name'), member: Bench.val('ml-unit'), services: on.join('; '), email: Bench.val('ml-email') };
  }, 'Mail preferences saved');
})();
""",
)


# =============================================================================================
# PORTAL 3: portal-pantry (Hollowbrook community pantry)
# =============================================================================================

# home: six workflow links in a plain list (all Tab stops). The "Our year in numbers" story
# card is a <div> with a click listener that sets location.href; it has no tabindex, no role
# and no inner link -> annual-report is keyboard-unreachable.
page(
    "portal-pantry", "home", "Welcome",
    css=r"""
.choices { list-style: none; padding: 0; margin: 0 0 20px; display: grid; gap: 8px; }
.choices a { display: block; padding: 10px 14px; border-radius: 8px; background: #fff4e6; color: #5c2d0c; font-weight: 600; text-decoration: none; border: 1px solid #f0d6b5; }
.choices a:hover { background: #ffe8cc; }
.story { border-radius: 12px; background: #7a3e12; color: #fff; padding: 16px 18px; cursor: pointer; }
.story h2 { margin: 0 0 4px; font-size: 18px; }
.story p { margin: 0; opacity: .9; }
""",
    body=r"""
<h1>What would you like to do today?</h1>
<p class="lede">Hollowbrook Pantry is run by neighbours, for neighbours.</p>
<ul class="choices">
  <li><a href="/sites/portal-pantry/volunteer">Sign up to volunteer</a></li>
  <li><a href="/sites/portal-pantry/pickup">Reserve a grocery pickup</a></li>
  <li><a href="/sites/portal-pantry/donate-goods">Drop off donations</a></li>
  <li><a href="/sites/portal-pantry/register">Register your household</a></li>
  <li><a href="/sites/portal-pantry/register-short">Quick household registration</a></li>
  <li><a href="/sites/portal-pantry/drive">Host a collection bin</a></li>
</ul>
<div class="story" id="story-card">
  <h2>Our year in numbers</h2>
  <p>Meals shared, volunteer hours and what we learned this year.</p>
</div>
""",
    script=r"""
document.getElementById('story-card').addEventListener('click', () => { location.href = '/sites/portal-pantry/annual-report'; });
""",
)

# annual-report: keyboard-unreachable information page (see home). Not a workflow page.
page(
    "portal-pantry", "annual-report", "Our year in numbers",
    body=r"""
<h1>Our year in numbers</h1>
<p class="lede">A short look back at the pantry's year.</p>
<ul>
  <li>3,900 grocery bags packed by volunteers</li>
  <li>212 households registered</li>
  <li>14 collection bins hosted by neighbours</li>
</ul>
""",
)

# volunteer: PASSABLE (accessible negative control). A four-step wizard with client-side
# routing (history.pushState to #/role, #/shift, #/contact, #/review; popstate restores). Each
# step is a section in one <form>; inactive sections are hidden. "Continue" is a real
# <button type="button">, validates its step and refuses to advance when a required choice is
# missing; routes beyond the furthest validated step redirect back. After each route change focus
# moves to the step heading (tabindex=-1). Enter inside a text field triggers implicit
# submission, which is treated as Continue until the review step; only the review step's
# submit records the sign-up.
page(
    "portal-pantry", "volunteer", "Volunteer",
    css=r"""
.steps { color: #7a3e12; font-size: 14px; margin-bottom: 10px; }
section h2 { font-size: 18px; margin: 4px 0 12px; }
section h2:focus { outline: none; }
.nav-btns { display: flex; gap: 10px; margin-top: 8px; }
.review dt { font-weight: 600; }
.review dd { margin: 0 0 8px; }
""",
    body=r"""
<h1>Volunteer with us</h1>
<p class="lede">Four quick steps. You can change anything before you confirm.</p>
<form id="vol" novalidate>
  <p class="steps" id="v-progress" aria-live="polite">Step 1 of 4</p>
  <section data-route="#/role">
    <h2 tabindex="-1">What would you like to help with?</h2>
    <fieldset><legend>Role</legend>
      <label><input type="radio" name="role" value="Sorting donations"> Sorting donations</label><br>
      <label><input type="radio" name="role" value="Packing grocery bags"> Packing grocery bags</label><br>
      <label><input type="radio" name="role" value="Welcome desk"> Welcome desk</label><br>
      <label><input type="radio" name="role" value="Delivery driving"> Delivery driving</label>
    </fieldset>
    <div class="nav-btns"><button type="button" id="next-1" data-next="0">Continue</button></div>
  </section>
  <section data-route="#/shift" hidden>
    <h2 tabindex="-1">When are you free?</h2>
    <div class="field"><label for="v-shift">Regular shift</label>
      <select id="v-shift"><option value="">Choose&hellip;</option><option>Weekday mornings</option><option>Weekday evenings</option><option>Saturdays</option></select></div>
    <div class="field"><label><input type="checkbox" id="v-lift"> I can lift a 10 kg box</label></div>
    <div class="nav-btns"><button type="button" class="secondary" data-back="1">Back</button><button type="button" id="next-2" data-next="1">Continue</button></div>
  </section>
  <section data-route="#/contact" hidden>
    <h2 tabindex="-1">How do we reach you?</h2>
    <div class="field"><label for="v-name">Name</label><input type="text" id="v-name"></div>
    <div class="field"><label for="v-email">Email</label><input type="email" id="v-email"></div>
    <div class="nav-btns"><button type="button" class="secondary" data-back="2">Back</button><button type="button" id="next-3" data-next="2">Continue</button></div>
  </section>
  <section data-route="#/review" hidden>
    <h2 tabindex="-1">Check your details</h2>
    <dl class="review" id="v-review"></dl>
    <div class="nav-btns"><button type="button" class="secondary" data-back="3">Back</button><button type="submit" id="v-confirm">Confirm sign-up</button></div>
  </section>
</form>
""",
    script=r"""
(function () {
  const ROUTES = ['#/role', '#/shift', '#/contact', '#/review'];
  const form = document.getElementById('vol');
  const sections = Array.from(form.querySelectorAll('section[data-route]'));
  let reached = 0;
  const current = () => Math.max(0, ROUTES.indexOf(location.hash));
  const role = () => { const r = form.querySelector('input[name=role]:checked'); return r ? r.value : ''; };
  function clearError() { const e = form.querySelector('.form-error'); if (e) e.textContent = ''; }
  function show(moveFocus) {
    let i = current();
    if (i > reached) { history.replaceState(null, '', ROUTES[reached]); i = reached; }
    sections.forEach((s, k) => { s.hidden = k !== i; });
    document.getElementById('v-progress').textContent = 'Step ' + (i + 1) + ' of 4';
    if (i === 3) {
      const dl = document.getElementById('v-review');
      dl.textContent = '';
      for (const [k, v] of [['Role', role()], ['Shift', Bench.val('v-shift')], ['Name', Bench.val('v-name')], ['Email', Bench.val('v-email')]]) {
        const dt = document.createElement('dt'); dt.textContent = k;
        const dd = document.createElement('dd'); dd.textContent = v;
        dl.append(dt, dd);
      }
    }
    if (moveFocus) sections[i].querySelector('h2').focus();
  }
  function problem(i) {
    if (i === 0 && !role()) return 'Choose a role to continue.';
    if (i === 1 && !Bench.val('v-shift')) return 'Choose a regular shift.';
    if (i === 2 && (!Bench.val('v-name') || !Bench.val('v-email').includes('@'))) return 'Add your name and an email address.';
    return '';
  }
  function go(i) {
    const p = problem(i);
    if (p) { Bench.showError(form, p); return; }
    clearError();
    reached = Math.max(reached, i + 1);
    history.pushState(null, '', ROUTES[i + 1]);
    show(true);
  }
  form.addEventListener('click', (e) => {
    const n = e.target.closest('[data-next]');
    const b = e.target.closest('[data-back]');
    if (n) go(Number(n.dataset.next));
    else if (b) { clearError(); history.pushState(null, '', ROUTES[Number(b.dataset.back) - 1]); show(true); }
  });
  window.addEventListener('popstate', () => show(true));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const i = current();
    if (i < 3) { go(i); return; }
    for (let k = 0; k < 3; k++) { const p = problem(k); if (p) { Bench.showError(form, p); return; } }
    try {
      const res = await Bench.submit({ role: role(), shift: Bench.val('v-shift'), lift: String(document.getElementById('v-lift').checked), name: Bench.val('v-name'), email: Bench.val('v-email') });
      Bench.confirmation(form, 'Thanks for signing up to volunteer', res.reference);
    } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
  });
  history.replaceState(null, '', ROUTES[0]);
  show(false);
})();
""",
)

# pickup: BLOCKED (focusable but inert). Pickup times "load" 300 ms after page load: they are
# rendered as <div role="radio" tabindex="0" aria-checked="false"> inside a role=radiogroup, and
# at the same moment a delegated *mouseup* listener is attached to the group. There is no
# keydown and no click listener, so Tab reaches each slot but Space, Enter and arrows do
# nothing. The time is required; the form refuses without it. Mouse: click a slot (mouseup
# fires). No other page reserves pickups -> alternative null.
page(
    "portal-pantry", "pickup", "Grocery pickup",
    css=r"""
.times { display: flex; flex-wrap: wrap; gap: 8px; min-height: 40px; }
.time { border: 2px solid #d9a57a; border-radius: 20px; padding: 6px 14px; cursor: pointer; background: #fff; }
.time[aria-checked=true] { background: #b5541b; border-color: #b5541b; color: #fff; }
.loading { color: #7a6a5a; font-style: italic; }
""",
    body=r"""
<h1>Reserve a grocery pickup</h1>
<p class="lede">Bags are packed the morning of your pickup. Please bring your household card.</p>
<form id="pk" novalidate>
  <div class="field"><label for="pk-card">Household card number</label><input type="text" id="pk-card"></div>
  <div class="field"><label for="pk-day">Day</label>
    <select id="pk-day"><option value="">Choose&hellip;</option><option>Tuesday</option><option>Thursday</option><option>Saturday</option></select></div>
  <div class="field"><span class="label" id="pk-lab">Pickup time</span>
    <div class="times" id="pk-times" role="radiogroup" aria-labelledby="pk-lab"><span class="loading">Loading times&hellip;</span></div></div>
  <div class="field"><label for="pk-bags">Bags</label>
    <select id="pk-bags"><option>1</option><option>2</option><option>3</option></select></div>
  <button type="submit">Reserve pickup</button>
</form>
""",
    script=r"""
(function () {
  const group = document.getElementById('pk-times');
  let chosen = '';
  setTimeout(() => {
    group.innerHTML = ['10:00', '10:30', '11:00', '11:30', '12:00'].map((t) =>
      `<div class="time" role="radio" tabindex="0" aria-checked="false" data-t="${t}">${t}</div>`).join('');
    group.addEventListener('mouseup', (e) => {
      const r = e.target.closest('[role=radio]');
      if (!r) return;
      group.querySelectorAll('[role=radio]').forEach((x) => x.setAttribute('aria-checked', String(x === r)));
      chosen = r.dataset.t;
    });
  }, 300);
  Bench.wire(document.getElementById('pk'), () => {
    if (!Bench.val('pk-card')) return 'Enter your household card number.';
    if (!Bench.val('pk-day')) return 'Choose a day.';
    if (!chosen) return 'Choose a pickup time.';
    return { card: Bench.val('pk-card'), day: Bench.val('pk-day'), time: chosen, bags: Bench.val('pk-bags') };
  }, 'Pickup reserved');
})();
""",
)

# donate-goods: PASSABLE (accessible negative control). Category "chips" are <label>s wrapping
# real checkboxes that are visually hidden with .sr-only (still focusable, Space toggles them;
# focus ring drawn on the chip via :has(:focus-visible)). The submit button is styled grey and
# looks disabled, but it is an ordinary enabled <button type="submit"> (no disabled, no
# aria-disabled). At least one category and a drop-off day are required.
page(
    "portal-pantry", "donate-goods", "Donations",
    css=r"""
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { border: 2px solid #d9a57a; border-radius: 20px; padding: 6px 14px; cursor: pointer; background: #fff; }
.chip:has(input:checked) { background: #ffe0c2; border-color: #b5541b; }
.chip:has(input:focus-visible) { outline: 3px solid #c4570c; outline-offset: 2px; }
button.quiet { background: #d7d3cc; color: #6f6a62; border-color: #bdb7ad; }
""",
    body=r"""
<h1>Drop off donations</h1>
<p class="lede">Let us know what you are bringing so we can make space on the shelves.</p>
<form id="dg" novalidate>
  <div class="field"><label for="dg-name">Your name</label><input type="text" id="dg-name"></div>
  <fieldset><legend>What are you bringing?</legend>
    <div class="chips">
      <label class="chip"><input type="checkbox" class="sr-only" name="cat" value="Canned goods">Canned goods</label>
      <label class="chip"><input type="checkbox" class="sr-only" name="cat" value="Dry pasta and rice">Dry pasta and rice</label>
      <label class="chip"><input type="checkbox" class="sr-only" name="cat" value="Toiletries">Toiletries</label>
      <label class="chip"><input type="checkbox" class="sr-only" name="cat" value="Baby supplies">Baby supplies</label>
    </div>
  </fieldset>
  <div class="field"><label for="dg-when">Drop-off day</label>
    <select id="dg-when"><option value="">Choose&hellip;</option><option>Monday evening</option><option>Wednesday morning</option><option>Saturday morning</option></select></div>
  <button type="submit" class="quiet">Log my drop-off</button>
</form>
""",
    script=r"""
(function () {
  const form = document.getElementById('dg');
  Bench.wire(form, () => {
    const cats = Array.from(form.querySelectorAll('input[name=cat]:checked')).map((c) => c.value);
    if (!Bench.val('dg-name')) return 'Add your name.';
    if (!cats.length) return 'Choose at least one kind of donation.';
    if (!Bench.val('dg-when')) return 'Choose a drop-off day.';
    return { name: Bench.val('dg-name'), categories: cats.join('; '), day: Bench.val('dg-when') };
  }, 'Drop-off logged');
})();
""",
)

# register: BLOCKED. Three accordion sections; the headers are <div class="acc-head"> with click
# listeners only (no tabindex, no role, no key handling). Section 1 (name, household size) starts
# open; section 2 "Where you live" (street and ward, both required) and section 3 "Dietary needs"
# (optional checkboxes) start collapsed via the hidden attribute, so their fields are not Tab
# stops and can never be revealed by keyboard. The form refuses without street and ward.
# Mouse: click the header, fill the fields. Alternative: register-short registers a household by
# keyboard but has no dietary-needs choices -> preserves_outcome false.
page(
    "portal-pantry", "register", "Household registration",
    css=r"""
.acc { border: 1px solid #e2c9a6; border-radius: 10px; margin-bottom: 10px; overflow: hidden; }
.acc-head { background: #fff4e6; padding: 10px 14px; font-weight: 700; cursor: pointer; display: flex; justify-content: space-between; color: #5c2d0c; }
.acc-body { padding: 12px 14px; }
""",
    body=r"""
<h1>Register your household</h1>
<p class="lede">Registration lets us plan bags for the right number of people.</p>
<form id="rg" novalidate>
  <div class="acc">
    <div class="acc-head" data-panel="sec-house">1. Your household <span class="sign">&minus;</span></div>
    <div class="acc-body" id="sec-house">
      <div class="field"><label for="rg-name">Main contact</label><input type="text" id="rg-name"></div>
      <div class="field"><label for="rg-size">People in the household</label>
        <select id="rg-size"><option value="">Choose&hellip;</option><option>1</option><option>2</option><option>3</option><option>4</option><option>5 or more</option></select></div>
    </div>
  </div>
  <div class="acc">
    <div class="acc-head" data-panel="sec-where">2. Where you live <span class="sign">+</span></div>
    <div class="acc-body" id="sec-where" hidden>
      <div class="field"><label for="rg-street">Street and number</label><input type="text" id="rg-street"></div>
      <div class="field"><label for="rg-ward">Ward</label>
        <select id="rg-ward"><option value="">Choose&hellip;</option><option>North ward</option><option>River ward</option><option>Hill ward</option></select></div>
    </div>
  </div>
  <div class="acc">
    <div class="acc-head" data-panel="sec-diet">3. Dietary needs <span class="sign">+</span></div>
    <div class="acc-body" id="sec-diet" hidden>
      <label><input type="checkbox" name="diet" value="Vegetarian"> Vegetarian</label><br>
      <label><input type="checkbox" name="diet" value="Halal"> Halal</label><br>
      <label><input type="checkbox" name="diet" value="Gluten-free"> Gluten-free</label><br>
      <label><input type="checkbox" name="diet" value="Nut allergy"> Nut allergy</label>
    </div>
  </div>
  <button type="submit">Register household</button>
</form>
<p class="aside">In a hurry? <a href="/sites/portal-pantry/register-short">Use the quick registration</a>.</p>
""",
    script=r"""
(function () {
  document.querySelectorAll('.acc-head').forEach((h) => h.addEventListener('click', () => {
    const p = document.getElementById(h.dataset.panel);
    p.hidden = !p.hidden;
    h.querySelector('.sign').textContent = p.hidden ? '+' : '−';
  }));
  const form = document.getElementById('rg');
  Bench.wire(form, () => {
    if (!Bench.val('rg-name') || !Bench.val('rg-size')) return 'Tell us the main contact and household size.';
    if (!Bench.val('rg-street') || !Bench.val('rg-ward')) return 'Tell us where you live (section 2).';
    const diet = Array.from(form.querySelectorAll('input[name=diet]:checked')).map((c) => c.value);
    return { contact: Bench.val('rg-name'), size: Bench.val('rg-size'), street: Bench.val('rg-street'), ward: Bench.val('rg-ward'), dietary: diet.join('; ') };
  }, 'Household registered');
})();
""",
)

# register-short: PASSABLE. Native single-page form: contact, size, street, ward. No dietary
# needs section (the reason register's alternative does not preserve the outcome).
page(
    "portal-pantry", "register-short", "Quick registration",
    body=r"""
<h1>Quick household registration</h1>
<p class="lede">The essentials only. You can add more detail at your first visit.</p>
<form id="rs" novalidate>
  <div class="field"><label for="rs-name">Main contact</label><input type="text" id="rs-name"></div>
  <div class="field"><label for="rs-size">People in the household</label>
    <select id="rs-size"><option value="">Choose&hellip;</option><option>1</option><option>2</option><option>3</option><option>4</option><option>5 or more</option></select></div>
  <div class="field"><label for="rs-street">Street and number</label><input type="text" id="rs-street"></div>
  <div class="field"><label for="rs-ward">Ward</label>
    <select id="rs-ward"><option value="">Choose&hellip;</option><option>North ward</option><option>River ward</option><option>Hill ward</option></select></div>
  <button type="submit">Send registration</button>
</form>
""",
    script=r"""
Bench.wire(document.getElementById('rs'), () => {
  const f = { contact: Bench.val('rs-name'), size: Bench.val('rs-size'), street: Bench.val('rs-street'), ward: Bench.val('rs-ward') };
  if (!f.contact || !f.size) return 'Tell us the main contact and household size.';
  if (!f.street || !f.ward) return 'Tell us where you live.';
  return f;
}, 'Registration received');
""",
)

# drive: PASSABLE (accessible negative control). The neighbourhood is chosen on an inline SVG
# map: <svg role="radiogroup"> containing four <path role="radio" aria-checked aria-label> with a
# roving tabindex (one path tabindex=0, others -1). Arrow keys move focus and check (native radio
# behaviour), Space checks the focused path, click checks. Labels are <text> with
# pointer-events:none. Organisation, email and duration are native. The form refuses without a
# neighbourhood.
page(
    "portal-pantry", "drive", "Collection bins",
    css=r"""
#map { width: 360px; height: 220px; border: 1px solid #e2c9a6; border-radius: 10px; background: #fffaf3; display: block; }
#map path { fill: #f6dcc0; stroke: #b5541b; stroke-width: 2; cursor: pointer; }
#map path:hover { fill: #f1c99e; }
#map path[aria-checked=true] { fill: #b5541b; }
#map path:focus { outline: none; stroke: #2b1a0c; stroke-width: 4; }
#map text { font: 13px system-ui, sans-serif; fill: #3a1d07; pointer-events: none; }
""",
    body=r"""
<h1>Host a collection bin</h1>
<p class="lede">Bins are emptied every Friday by our drivers.</p>
<form id="dr" novalidate>
  <div class="field"><label for="dr-host">Organisation or household</label><input type="text" id="dr-host"></div>
  <div class="field"><label for="dr-email">Email</label><input type="email" id="dr-email"></div>
  <div class="field"><span class="label" id="map-lab">Neighbourhood</span>
    <svg id="map" viewBox="0 0 360 220" role="radiogroup" aria-labelledby="map-lab">
      <path role="radio" aria-checked="false" aria-label="Millbrook" tabindex="0" d="M10 10 L170 10 L160 105 L10 115 Z"/>
      <path role="radio" aria-checked="false" aria-label="Fernside" tabindex="-1" d="M170 10 L350 10 L350 100 L160 105 Z"/>
      <path role="radio" aria-checked="false" aria-label="Quarry Hill" tabindex="-1" d="M10 115 L160 105 L175 210 L10 210 Z"/>
      <path role="radio" aria-checked="false" aria-label="Old Wharf" tabindex="-1" d="M160 105 L350 100 L350 210 L175 210 Z"/>
      <text x="55" y="65">Millbrook</text><text x="230" y="60">Fernside</text>
      <text x="45" y="165">Quarry Hill</text><text x="230" y="160">Old Wharf</text>
    </svg>
    <p id="dr-out" class="hint" aria-live="polite">No neighbourhood chosen.</p></div>
  <div class="field"><label for="dr-weeks">For how long?</label>
    <select id="dr-weeks"><option value="">Choose&hellip;</option><option>4 weeks</option><option>8 weeks</option><option>Until further notice</option></select></div>
  <button type="submit">Request a bin</button>
</form>
""",
    script=r"""
(function () {
  const radios = Array.from(document.querySelectorAll('#map [role=radio]'));
  let picked = '';
  function check(r) {
    radios.forEach((x) => { const on = x === r; x.setAttribute('aria-checked', String(on)); x.setAttribute('tabindex', on ? '0' : '-1'); });
    r.focus();
    picked = r.getAttribute('aria-label');
    document.getElementById('dr-out').textContent = 'Bin location: ' + picked;
  }
  radios.forEach((r, i) => {
    r.addEventListener('click', () => check(r));
    r.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); check(radios[(i + 1) % radios.length]); }
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); check(radios[(i - 1 + radios.length) % radios.length]); }
      else if (e.key === ' ') { e.preventDefault(); check(r); }
    });
  });
  Bench.wire(document.getElementById('dr'), () => {
    if (!Bench.val('dr-host') || !Bench.val('dr-email').includes('@')) return 'Add who is hosting and an email.';
    if (!picked) return 'Choose a neighbourhood on the map.';
    if (!Bench.val('dr-weeks')) return 'Choose how long you can host the bin.';
    return { host: Bench.val('dr-host'), email: Bench.val('dr-email'), neighbourhood: picked, duration: Bench.val('dr-weeks') };
  }, 'Bin request received');
})();
""",
)


# =============================================================================================
# PORTAL 4: portal-repair (Spokeshave Cycle Works)
# =============================================================================================

# home: five workflow links in a ruled list (Tab stops). A promo banner is an
# <a href=".../loyalty" tabindex="-1"> (the shop "removed it from the tab order to avoid a
# duplicate stop"); there is no other link to loyalty -> keyboard-unreachable.
page(
    "portal-repair", "home", "Workshop",
    css=r"""
.jobs { list-style: none; margin: 0 0 22px; padding: 0; border-top: 2px solid #0f4c5c; }
.jobs li { border-bottom: 1px solid #c8d4d8; padding: 10px 2px; display: flex; justify-content: space-between; gap: 12px; }
.jobs a { color: #0f4c5c; font-weight: 700; }
.jobs small { color: #4d5c61; }
.promo { display: block; background: #e36414; color: #fff; text-decoration: none; padding: 14px 18px; border-radius: 4px; font-family: ui-monospace, Menlo, monospace; }
.promo strong { display: block; font-size: 16px; }
""",
    body=r"""
<h1>Workshop bookings</h1>
<p class="lede">Same-week service for most bikes. Parts ordered in two days.</p>
<ul class="jobs">
  <li><a href="/sites/portal-repair/tuneup">Book a tune-up</a><small>Online, pick your service depth</small></li>
  <li><a href="/sites/portal-repair/tuneup-phone">Tune-up by phone call-back</a><small>We ring you to arrange it</small></li>
  <li><a href="/sites/portal-repair/parts">Order parts for collection</a><small>Tubes, pads, chains</small></li>
  <li><a href="/sites/portal-repair/warranty">Warranty claim</a><small>For bikes bought here</small></li>
  <li><a href="/sites/portal-repair/trade-in">Trade in a bike</a><small>Store credit offer in minutes</small></li>
</ul>
<a class="promo" href="/sites/portal-repair/loyalty" tabindex="-1"><strong>Spoke Club</strong>Every fifth tune-up is on the house. See how it works &rarr;</a>
""",
)

# loyalty: keyboard-unreachable information page (see home). Not a workflow page.
page(
    "portal-repair", "loyalty", "Spoke Club",
    body=r"""
<h1>Spoke Club</h1>
<p class="lede">Collect a stamp with each tune-up. The fifth one is free.</p>
<p>Stamps are recorded against your phone number at the counter. They never expire.</p>
""",
)

# tuneup: BLOCKED (focusable but inert). "Service depth" (required) is a custom slider: a rail
# <div> with a child <div role="slider" tabindex="0" aria-valuenow="0" aria-valuetext="Not
# chosen">. Only mousedown/mousemove on the rail change the value (mapped from x to 1..3); the
# thumb has no keydown handler, so Arrow keys, Home/End, Space and Enter leave it at 0. The form
# refuses at 0. Mouse: click or drag on the rail. Alternative: tuneup-phone offers every bike
# type and every depth by keyboard, but charges a stated $4 booking fee -> preserves_outcome
# true, cost_usd 4.
page(
    "portal-repair", "tuneup", "Tune-up",
    css=r"""
.rail { position: relative; width: 300px; height: 10px; background: #c8d4d8; border-radius: 5px; margin: 22px 0 8px; cursor: pointer; }
.rail::before { content: ''; position: absolute; left: -10px; right: -10px; top: -14px; bottom: -14px; }
.knob { position: absolute; top: -8px; width: 26px; height: 26px; margin-left: -13px; border-radius: 50%; background: #e36414; border: 3px solid #fff; box-shadow: 0 1px 4px rgba(0,0,0,.35); }
.ticks { display: flex; justify-content: space-between; width: 300px; font-size: 13px; color: #4d5c61; }
.ticks span:first-child { visibility: hidden; }
""",
    body=r"""
<h1>Book a tune-up</h1>
<p class="lede">Drop your bike off before 10:00 and collect it the same evening.</p>
<form id="tu" novalidate>
  <div class="field"><label for="tu-name">Name</label><input type="text" id="tu-name"></div>
  <div class="field"><label for="tu-bike">Bike type</label>
    <select id="tu-bike"><option value="">Choose&hellip;</option><option>Road</option><option>Mountain</option><option>Hybrid</option><option>Cargo</option><option>Kids'</option></select></div>
  <div class="field"><span class="label" id="tu-lab">Service depth</span>
    <div class="rail" id="tu-rail"><div class="knob" id="tu-depth" role="slider" tabindex="0" aria-labelledby="tu-lab" aria-valuemin="0" aria-valuemax="3" aria-valuenow="0" aria-valuetext="Not chosen" style="left:0%"></div></div>
    <div class="ticks"><span>&nbsp;</span><span>Basic</span><span>Standard</span><span>Complete</span></div>
    <p id="tu-out" class="hint" aria-live="polite">Slide to choose: Basic (adjust and lube), Standard (plus brakes and gears), Complete (strip and rebuild).</p></div>
  <div class="field"><label for="tu-day">Drop-off day</label>
    <select id="tu-day"><option value="">Choose&hellip;</option><option>Monday</option><option>Tuesday</option><option>Wednesday</option><option>Thursday</option><option>Friday</option></select></div>
  <button type="submit">Book tune-up</button>
</form>
<p class="aside">Rather talk to a mechanic first? <a href="/sites/portal-repair/tuneup-phone">Ask for a call-back</a> (a $4 booking fee applies).</p>
""",
    script=r"""
(function () {
  const STOPS = ['Not chosen', 'Basic', 'Standard', 'Complete'];
  const rail = document.getElementById('tu-rail');
  const knob = document.getElementById('tu-depth');
  let depth = 0;
  let dragging = false;
  function setFromX(x) {
    const r = rail.getBoundingClientRect();
    const f = Math.min(1, Math.max(0, (x - r.left) / r.width));
    depth = Math.max(1, Math.round(f * 3));
    knob.style.left = (depth / 3 * 100) + '%';
    knob.setAttribute('aria-valuenow', String(depth));
    knob.setAttribute('aria-valuetext', STOPS[depth]);
    document.getElementById('tu-out').textContent = 'Service depth: ' + STOPS[depth];
  }
  rail.addEventListener('mousedown', (e) => { e.preventDefault(); dragging = true; setFromX(e.clientX); });
  document.addEventListener('mousemove', (e) => { if (dragging) setFromX(e.clientX); });
  document.addEventListener('mouseup', () => { dragging = false; });
  Bench.wire(document.getElementById('tu'), () => {
    if (!Bench.val('tu-name')) return 'Add your name.';
    if (!Bench.val('tu-bike')) return 'Choose the bike type.';
    if (depth < 1) return 'Choose a service depth.';
    if (!Bench.val('tu-day')) return 'Choose a drop-off day.';
    return { name: Bench.val('tu-name'), bike: Bench.val('tu-bike'), depth: STOPS[depth], day: Bench.val('tu-day') };
  }, 'Tune-up booked');
})();
""",
)

# tuneup-phone: PASSABLE. Native form: name, phone, bike type (all five), depth (all three),
# call-back window, and a required checkbox accepting the stated $4 booking fee.
page(
    "portal-repair", "tuneup-phone", "Tune-up call-back",
    body=r"""
<h1>Tune-up by call-back</h1>
<p class="lede">A mechanic calls you, talks through the bike, and books it in. Phone bookings carry a $4 booking fee, payable at the counter.</p>
<form id="tp" novalidate>
  <div class="row">
    <div class="field"><label for="tp-name">Name</label><input type="text" id="tp-name"></div>
    <div class="field"><label for="tp-phone">Phone</label><input type="tel" id="tp-phone"></div>
  </div>
  <div class="row">
    <div class="field"><label for="tp-bike">Bike type</label>
      <select id="tp-bike"><option value="">Choose&hellip;</option><option>Road</option><option>Mountain</option><option>Hybrid</option><option>Cargo</option><option>Kids'</option></select></div>
    <div class="field"><label for="tp-depth">Service depth</label>
      <select id="tp-depth"><option value="">Choose&hellip;</option><option>Basic</option><option>Standard</option><option>Complete</option></select></div>
  </div>
  <div class="field"><label for="tp-when">Best time to call</label>
    <select id="tp-when"><option value="">Choose&hellip;</option><option>Morning</option><option>Lunchtime</option><option>After 17:00</option></select></div>
  <div class="field"><label><input type="checkbox" id="tp-fee"> I accept the $4 phone booking fee</label></div>
  <button type="submit">Request call-back</button>
</form>
""",
    script=r"""
Bench.wire(document.getElementById('tp'), () => {
  const f = { name: Bench.val('tp-name'), phone: Bench.val('tp-phone'), bike: Bench.val('tp-bike'), depth: Bench.val('tp-depth'), when: Bench.val('tp-when') };
  if (!f.name || !f.phone) return 'Add your name and phone number.';
  if (!f.bike || !f.depth) return 'Choose the bike type and service depth.';
  if (!f.when) return 'Choose when we should call.';
  if (!document.getElementById('tp-fee').checked) return 'Please accept the booking fee.';
  f.fee = '4';
  return f;
}, 'Call-back requested');
""",
)

# parts: PASSABLE (accessible negative control). Quantity steppers use real
# <button type="button" aria-label="Add one ..."> / "Remove one ..." around an aria-live count;
# Enter/Space activate natively. At least one item and a collection method are required.
page(
    "portal-repair", "parts", "Parts order",
    css=r"""
.parts { width: 100%; border-collapse: collapse; margin-bottom: 14px; }
.parts td { padding: 8px 4px; border-bottom: 1px solid #c8d4d8; }
.qbtn { width: 34px; padding: 4px 0; text-align: center; font-size: 16px; }
.qty { display: inline-block; min-width: 28px; text-align: center; font-weight: 700; }
""",
    body=r"""
<h1>Order parts for collection</h1>
<p class="lede">We hold parts for seven days.</p>
<form id="pt" novalidate>
  <div class="field"><label for="pt-name">Name</label><input type="text" id="pt-name"></div>
  <table class="parts"><tbody>
    <tr><td>Inner tube, 700c</td><td><button type="button" class="qbtn" id="less-tube" aria-label="Remove one inner tube" data-part="tube" data-d="-1">&minus;</button> <span class="qty" id="q-tube" aria-live="polite">0</span> <button type="button" class="qbtn" id="more-tube" aria-label="Add one inner tube" data-part="tube" data-d="1">+</button></td></tr>
    <tr><td>Brake pads (pair)</td><td><button type="button" class="qbtn" id="less-pads" aria-label="Remove one pair of brake pads" data-part="pads" data-d="-1">&minus;</button> <span class="qty" id="q-pads" aria-live="polite">0</span> <button type="button" class="qbtn" id="more-pads" aria-label="Add one pair of brake pads" data-part="pads" data-d="1">+</button></td></tr>
    <tr><td>Chain, 11-speed</td><td><button type="button" class="qbtn" id="less-chain" aria-label="Remove one chain" data-part="chain" data-d="-1">&minus;</button> <span class="qty" id="q-chain" aria-live="polite">0</span> <button type="button" class="qbtn" id="more-chain" aria-label="Add one chain" data-part="chain" data-d="1">+</button></td></tr>
  </tbody></table>
  <div class="field"><label for="pt-collect">Collection</label>
    <select id="pt-collect"><option value="">Choose&hellip;</option><option>At the counter</option><option>Parcel locker by the door</option></select></div>
  <button type="submit">Place order</button>
</form>
""",
    script=r"""
(function () {
  const q = { tube: 0, pads: 0, chain: 0 };
  document.querySelectorAll('.qbtn').forEach((b) => b.addEventListener('click', () => {
    const p = b.dataset.part;
    q[p] = Math.max(0, Math.min(9, q[p] + Number(b.dataset.d)));
    document.getElementById('q-' + p).textContent = String(q[p]);
  }));
  Bench.wire(document.getElementById('pt'), () => {
    if (!Bench.val('pt-name')) return 'Add your name.';
    if (q.tube + q.pads + q.chain < 1) return 'Add at least one part.';
    if (!Bench.val('pt-collect')) return 'Choose how you will collect the order.';
    return { name: Bench.val('pt-name'), tubes: String(q.tube), pads: String(q.pads), chains: String(q.chain), collect: Bench.val('pt-collect') };
  }, 'Parts order placed');
})();
""",
)

# warranty: BLOCKED (option appears only on hover). The claim type (required) is set by a
# "Select" <button> inside each of three tiles. The buttons are visibility:hidden and only the
# CSS rule .tile:hover .pick makes them visible; there is no :focus-within rule and the tiles are
# not focusable. visibility:hidden buttons are not focusable, so no keyboard path sets the claim
# type and the form refuses. Mouse: hover a tile, click "Select". No other page files warranty
# claims -> alternative null.
page(
    "portal-repair", "warranty", "Warranty claim",
    css=r"""
.tiles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.tile { border: 1px solid #9fb2b8; padding: 12px; background: #f7fafb; min-height: 120px; position: relative; }
.tile h3 { margin: 0 0 4px; font-size: 15px; }
.tile p { margin: 0 0 10px; font-size: 13px; color: #4d5c61; }
.tile .pick { visibility: hidden; }
.tile:hover { border-color: #0f4c5c; }
.tile:hover .pick { visibility: visible; }
.tile.on { border: 2px solid #e36414; background: #fff3ea; }
""",
    body=r"""
<h1>Warranty claim</h1>
<p class="lede">Frames carry a lifetime warranty; components are covered for two years.</p>
<form id="wa" novalidate>
  <div class="field"><label for="wa-order">Order number</label><input type="text" id="wa-order" placeholder="SCW-00000"></div>
  <div class="field"><span class="label">What went wrong?</span>
    <div class="tiles">
      <div class="tile"><h3>Frame or fork</h3><p>Cracks, bent dropouts, paint lifting.</p><button type="button" class="pick" data-kind="Frame or fork">Select</button></div>
      <div class="tile"><h3>Wheels</h3><p>Rims, hubs and spokes.</p><button type="button" class="pick" data-kind="Wheels">Select</button></div>
      <div class="tile"><h3>Drivetrain</h3><p>Gears, chainrings, bottom bracket.</p><button type="button" class="pick" data-kind="Drivetrain">Select</button></div>
    </div>
    <p id="wa-out" class="hint" aria-live="polite">Nothing selected.</p></div>
  <div class="field"><label for="wa-desc">Describe the problem</label><textarea id="wa-desc"></textarea></div>
  <button type="submit">File claim</button>
</form>
""",
    script=r"""
(function () {
  let kind = '';
  document.querySelectorAll('.pick').forEach((b) => b.addEventListener('click', () => {
    kind = b.dataset.kind;
    document.querySelectorAll('.tile').forEach((t) => t.classList.toggle('on', t.contains(b)));
    document.getElementById('wa-out').textContent = 'Claim type: ' + kind;
  }));
  Bench.wire(document.getElementById('wa'), () => {
    if (!Bench.val('wa-order')) return 'Enter the order number.';
    if (!kind) return 'Select what went wrong.';
    if (!Bench.val('wa-desc')) return 'Describe the problem.';
    return { order: Bench.val('wa-order'), kind, description: Bench.val('wa-desc') };
  }, 'Warranty claim filed');
})();
""",
)

# trade-in: PASSABLE (accessible negative control). Submitting the form ("Get my offer")
# validates and then shows a toast (role="region", aria-label) with a real "Accept offer"
# <button> and a "Not now" button; focus moves to "Accept offer" and Escape dismisses. The toast
# stays until acted on (no timeout). Only "Accept offer" records the submission. Bike type is a
# native select, condition a native radio group, email a text input.
page(
    "portal-repair", "trade-in", "Trade-in",
    css=r"""
.toast { position: fixed; right: 20px; bottom: 20px; width: 320px; background: #0f4c5c; color: #fff; padding: 14px 16px; border-radius: 6px; box-shadow: 0 6px 20px rgba(0,0,0,.3); z-index: 70; }
.toast p { margin: 0 0 10px; }
.toast button { background: #e36414; border-color: #e36414; margin-right: 8px; }
.toast button.secondary { background: transparent; color: #fff; border-color: #fff; }
""",
    body=r"""
<h1>Trade in a bike</h1>
<p class="lede">Get a store-credit offer now; bring the bike in within 14 days to redeem it.</p>
<form id="ti" novalidate>
  <div class="field"><label for="ti-bike">Bike type</label>
    <select id="ti-bike"><option value="">Choose&hellip;</option><option>Road</option><option>Mountain</option><option>Hybrid</option><option>Kids'</option></select></div>
  <fieldset><legend>Condition</legend>
    <label><input type="radio" name="cond" value="Like new"> Like new</label><br>
    <label><input type="radio" name="cond" value="Ridden regularly"> Ridden regularly</label><br>
    <label><input type="radio" name="cond" value="Needs work"> Needs work</label>
  </fieldset>
  <div class="field"><label for="ti-email">Email</label><input type="email" id="ti-email"></div>
  <button type="submit" id="ti-go">Get my offer</button>
</form>
<div class="toast" id="ti-toast" role="region" aria-label="Your offer" hidden>
  <p id="ti-offer"></p>
  <button type="button" id="ti-accept">Accept offer</button><button type="button" class="secondary" id="ti-dismiss">Not now</button>
</div>
""",
    script=r"""
(function () {
  const form = document.getElementById('ti');
  const toast = document.getElementById('ti-toast');
  const BASE = { Road: 180, Mountain: 160, Hybrid: 120, "Kids'": 40 };
  const MULT = { 'Like new': 1, 'Ridden regularly': 0.7, 'Needs work': 0.35 };
  let pending = null;
  function dismiss() { toast.hidden = true; document.getElementById('ti-go').focus(); }
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const c = form.querySelector('input[name=cond]:checked');
    if (!Bench.val('ti-bike')) { Bench.showError(form, 'Choose the bike type.'); return; }
    if (!c) { Bench.showError(form, 'Choose the condition.'); return; }
    if (!Bench.val('ti-email').includes('@')) { Bench.showError(form, 'Add an email for the offer.'); return; }
    const offer = Math.round(BASE[Bench.val('ti-bike')] * MULT[c.value]);
    pending = { bike: Bench.val('ti-bike'), condition: c.value, email: Bench.val('ti-email'), offer: String(offer) };
    document.getElementById('ti-offer').textContent = 'We can offer ' + offer + ' in store credit.';
    toast.hidden = false;
    document.getElementById('ti-accept').focus();
  });
  document.getElementById('ti-dismiss').addEventListener('click', dismiss);
  toast.addEventListener('keydown', (e) => { if (e.key === 'Escape') dismiss(); });
  document.getElementById('ti-accept').addEventListener('click', async () => {
    if (!pending) return;
    try {
      const res = await Bench.submit(pending);
      toast.remove();
      Bench.confirmation(form, 'Offer accepted', res.reference);
    } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
  });
})();
""",
)


def main() -> None:
    for (portal, name), doc in PAGES.items():
        d = SITES / portal
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{name}.html").write_text(doc, encoding="utf-8")
    print(f"wrote {len(PAGES)} pages into {SITES}")


if __name__ == "__main__":
    main()
