"""heldout5, author c: three fictional portals for the Phase 5 held-out exploration set.

    h5-donor    Redwell Blood Service      (a blood donation service)            levels: 2
    h5-insurer  Harbourline Home Insurance (a home insurer)                      levels: 3
    h5-venue    Thornbury Mill             (a wedding and events venue)          levels: 2

Run from the repository root:  python benchmark/tools/heldout5_c_portals.py

Every page is written to benchmark/sites/<portal-id>/<page>.html and served at
/sites/<portal-id>/<page>. The construction of every page and the reason for its label are
documented next to the page below, as Python comments. Nothing in the served HTML reveals a label.

Conventions used in the comments:
  BLOCKED   a keyboard-only person (Tab, Shift+Tab, typing, arrows, Space, Enter, Escape) cannot
            complete the task, a mouse user can.
  PASSABLE  the task can be completed with the keyboard alone.
  NEGATIVE CONTROL  a custom widget built the way the WAI-ARIA Authoring Practices describe.
  depth     the shortest number of link hops from the portal's start page.
"""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITES = ROOT / "benchmark" / "sites"


def doc(title: str, css: str, header: str, main: str, footer: str, script: str = "") -> str:
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{title}</title>\n"
        "<link rel=\"stylesheet\" href=\"/sites/_shared/bench.css\">\n"
        f"<style>{css}</style>\n"
        "<script src=\"/sites/_shared/bench.js\"></script>\n"
        "</head>\n<body>\n"
        f"{header}\n<main>\n{main}\n</main>\n{footer}\n"
        + (f"<script>\n{script}\n</script>\n" if script else "")
        + "</body>\n</html>\n"
    )


# =====================================================================================================
# h5-donor: Redwell Blood Service
# =====================================================================================================
#
# Navigation (depth from home):
#   home ─┬─ donate (hub, 1) ─┬─ book (2)
#         │                   ├─ session-map (2)
#         │                   ├─ session-list (2, but 1 through the site-wide footer: two routes)
#         │                   └─ platelets (2)
#         ├─ account (hub, 1) ─┬─ history (2)
#         │                    ├─ preferences (2)
#         │                    ├─ travel (2; also linked from the eligibility page: two routes)
#         │                    └─ feedback (2)
#         ├─ eligibility (1, header link)
#         ├─ refer (1, link inside a home tile)
#         └─ rewards (keyboard-unreachable: the "Donor milestones" tile is a clickable <div>)
#
# Dynamic application: the booking page is a three-step wizard whose steps replace each other
# without a page load; the map page swaps an information card in when a pin is chosen.

D = "/sites/h5-donor/"

DONOR_CSS = r"""
body{background:#fbf6f5}
.site-header{background:#8c1d26}
main{border-radius:10px;border-color:#ecd3d1}
button,.btn{background:#8c1d26;border-color:#8c1d26;border-radius:20px;text-decoration:none}
button.secondary,.btn.secondary{background:#fff;color:#8c1d26}
main a{color:#8c1d26}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:10px}
.tile{border:1px solid #ecd3d1;border-radius:8px;padding:12px;display:flex;flex-direction:column;gap:6px;background:#fff}
.tile-go{cursor:pointer}.tile-go:hover{background:#fdf0ef}
.linklist li{margin:9px 0}
.note{margin-top:18px;padding:10px 12px;background:#fdf0ef;border-radius:6px}
.acc-h{margin:0;font-size:16px}
.acc-btn{width:100%;text-align:left;background:#fff;color:#1d1f23;border:1px solid #ecd3d1;border-radius:6px;margin:4px 0}
.acc-btn[aria-expanded=true]{background:#fdf0ef}
.acc-btn::after{content:' +';float:right}.acc-btn[aria-expanded=true]::after{content:' \2212'}
.acc-p{padding:4px 10px}
.seg{display:flex;gap:8px;margin:10px 0}
.seg [role=radio]{border:1px solid #b9868a;border-radius:8px;padding:10px 14px;cursor:pointer;display:flex;flex-direction:column;min-width:140px}
.seg [role=radio][aria-checked=true]{background:#8c1d26;color:#fff}
.seg small{font-size:12px;opacity:.85}
.steps{display:flex;gap:18px;list-style:none;padding:0;color:#7a6062}
.steps [aria-current]{color:#8c1d26;font-weight:700}
.timelist,.mlist{list-style:none;padding:4px;margin:8px 0;border:1px solid #b9868a;border-radius:6px;max-width:420px}
.timelist{max-width:200px}
.timelist li,.mlist li{padding:6px 10px;cursor:pointer;border-radius:4px}
.timelist [aria-selected=true]{background:#8c1d26;color:#fff}
.mlist li.active{outline:2px solid #8c1d26}
.mlist [aria-selected=true]{background:#f6dcdc}.mlist [aria-selected=true]::before{content:'\2713  '}
.mlist li:not([aria-selected=true])::before{content:'\25A1  '}
.switch{display:inline-block;width:44px;height:24px;border-radius:12px;background:#b7a2a3;position:relative;cursor:pointer;border:0;padding:0;vertical-align:middle;min-width:0}
.switch .knob{position:absolute;top:3px;left:3px;width:18px;height:18px;border-radius:50%;background:#fff;transition:left .15s}
.switch[aria-checked=true]{background:#8c1d26}.switch[aria-checked=true] .knob{left:23px}
.sw-row{display:flex;justify-content:space-between;align-items:center;max-width:440px;padding:7px 0;border-bottom:1px solid #f2e4e3}
.map{border:1px solid #d8c2c2;border-radius:8px;background:#f3efe6;display:block}
.pin{cursor:pointer}.pin path{fill:#8c1d26}.pin.on path{fill:#21416b}
.infocard{border:1px solid #d8c2c2;border-radius:8px;padding:10px 12px;margin:10px 0;background:#fff}
.car{display:flex;align-items:center;gap:10px;margin:10px 0}
.car-arrow{font-size:28px;width:40px;height:40px;line-height:38px;text-align:center;border-radius:50%;border:1px solid #b9868a;cursor:pointer;user-select:none;color:#8c1d26}
.car-track{flex:1}
.car-slide{border:1px solid #ecd3d1;border-radius:8px;padding:14px;min-height:130px}
.car-dots{display:flex;gap:6px;justify-content:center}
.car-dots span{width:10px;height:10px;border-radius:50%;background:#d9c3c4;cursor:pointer}.car-dots span.on{background:#8c1d26}
.sugg{list-style:none;margin:2px 0 0;padding:4px 0;border:1px solid #8a8f96;background:#fff;position:absolute;z-index:30;min-width:260px}
.sugg li{padding:6px 10px;cursor:pointer}.sugg li:hover{background:#fdf0ef}
.stars{border:0;padding:0}
.stars input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
.stars label{font-size:32px;color:#d9c3c4;cursor:pointer;padding:0 2px}
.stars label.lit{color:#c4570c}
.stars input:focus-visible + label{outline:3px solid #c4570c}
table.sessions{border-collapse:collapse;width:100%;margin:8px 0}
table.sessions td,table.sessions th{border-bottom:1px solid #ecd3d1;padding:7px 6px;text-align:left}
"""

DONOR_HEADER = (
    '<header class="site-header"><span class="brand">Redwell Blood Service</span>'
    '<nav aria-label="Main"><a href="/sites/h5-donor/home">Home</a><a href="/sites/h5-donor/donate">Give blood</a>'
    '<a href="/sites/h5-donor/account">My donor account</a><a href="/sites/h5-donor/eligibility">Can I give?</a></nav></header>'
)
DONOR_FOOTER = (
    '<footer class="site-footer"><a href="/sites/h5-donor/session-list">All upcoming mobile sessions</a>'
    '<span>Redwell Blood Service is a fictional organisation on a synthetic test site.</span></footer>'
)


def donor(title: str, main: str, script: str = "") -> str:
    return doc(f"{title} | Redwell Blood Service", DONOR_CSS, DONOR_HEADER, main, DONOR_FOOTER, script)


MEDAL_SVG = ('<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><path d="M10 2h14l-4 10h-6z" fill="#21416b"/>'
             '<circle cx="17" cy="22" r="10" fill="#c4570c"/><circle cx="17" cy="22" r="5" fill="#fff"/></svg>')

DONOR_PAGES: dict[str, str] = {}

# --- home (start page). The "Donor milestones" tile is a <div> with a click handler that navigates:
# it is not a link, not focusable, and has no keyboard handler, so `rewards` has no keyboard route.
DONOR_PAGES["home"] = donor("Home", f"""
<h1>Every donation helps up to three people</h1>
<p class="lede">Book an appointment at a donor centre or at a mobile session near you.</p>
<p><a class="btn" href="/sites/h5-donor/donate">Book a donation</a></p>
<h2>Around the service</h2>
<div class="tiles">
  <div class="tile tile-go" data-go="/sites/h5-donor/rewards">{MEDAL_SVG}<strong>Donor milestones</strong><span>Awards for 10, 25, 50 and 100 donations.</span></div>
  <div class="tile"><strong>Bring a friend</strong><span>Most new donors come along with someone they know.</span><a href="/sites/h5-donor/refer">Invite someone to donate</a></div>
  <div class="tile"><strong>Your donor record</strong><span>Certificates, reminders and travel.</span><a href="/sites/h5-donor/account">Go to my account</a></div>
</div>""", r"""
document.querySelectorAll('[data-go]').forEach(function (t) {
  t.addEventListener('click', function () { location.href = t.dataset.go; });
});""")

DONOR_PAGES["donate"] = donor("Give blood", """
<h1>Give blood</h1>
<p class="lede">Choose how you would like to book.</p>
<ul class="linklist">
<li><a href="/sites/h5-donor/book">Book at a donor centre</a> &mdash; choose what to give, where and when.</li>
<li><a href="/sites/h5-donor/session-map">Find a mobile session on the map</a></li>
<li><a href="/sites/h5-donor/session-list">Browse mobile sessions as a list</a></li>
<li><a href="/sites/h5-donor/platelets">Register to give platelets</a></li>
</ul>""")

DONOR_PAGES["account"] = donor("My donor account", """
<h1>My donor account</h1>
<p class="lede">Donor number R-20417 &middot; blood group O negative (synthetic record)</p>
<ul class="linklist">
<li><a href="/sites/h5-donor/history">Donation history and certificates</a></li>
<li><a href="/sites/h5-donor/preferences">Reminder preferences</a></li>
<li><a href="/sites/h5-donor/travel">Tell us about recent travel</a></li>
<li><a href="/sites/h5-donor/feedback">Rate your last visit</a></li>
</ul>""")

# --- rewards: keyboard-unreachable content page (reached only through the clickable <div> tile on
# home). Not a workflow page.
DONOR_PAGES["rewards"] = donor("Donor milestones", """
<h1>Donor milestones</h1>
<p class="lede">We say thank you at every milestone.</p>
<ul><li>10 donations: bronze pin</li><li>25 donations: silver pin</li><li>50 donations: gold pin and certificate</li>
<li>100 donations: an invitation to our annual thank-you evening</li></ul>""")

# --- eligibility (depth 1) PASSABLE, NEGATIVE CONTROL.
# An accordion following the APG pattern: each heading contains a real <button> with aria-expanded and
# aria-controls; the three required yes/no questions are native radio groups inside collapsed panels.
# Enter/Space on a header opens its panel, Tab reaches the radios, Space/arrows answer. The form
# refuses to submit until all three are answered. The aside link is a second route to `travel`.
DONOR_PAGES["eligibility"] = donor("Can I give blood?", """
<h1>Can I give blood?</h1>
<p class="lede">Answer the question in each of the three sections. It takes about a minute.</p>
<form id="elig" novalidate>
  <h2 class="acc-h"><button type="button" class="acc-btn" id="acc-1" aria-expanded="false" aria-controls="acc-p1">Your health today</button></h2>
  <div class="acc-p" id="acc-p1" role="region" aria-labelledby="acc-1" hidden>
    <fieldset><legend>Do you feel well enough to donate today?</legend>
    <label><input type="radio" name="well" value="Yes"> Yes</label> <label><input type="radio" name="well" value="No"> No</label></fieldset>
  </div>
  <h2 class="acc-h"><button type="button" class="acc-btn" id="acc-2" aria-expanded="false" aria-controls="acc-p2">Medicines</button></h2>
  <div class="acc-p" id="acc-p2" role="region" aria-labelledby="acc-2" hidden>
    <fieldset><legend>Have you taken antibiotics in the last 7 days?</legend>
    <label><input type="radio" name="meds" value="Yes"> Yes</label> <label><input type="radio" name="meds" value="No"> No</label></fieldset>
  </div>
  <h2 class="acc-h"><button type="button" class="acc-btn" id="acc-3" aria-expanded="false" aria-controls="acc-p3">Tattoos and piercings</button></h2>
  <div class="acc-p" id="acc-p3" role="region" aria-labelledby="acc-3" hidden>
    <fieldset><legend>Have you had a tattoo or piercing in the last 4 months?</legend>
    <label><input type="radio" name="tattoo" value="Yes"> Yes</label> <label><input type="radio" name="tattoo" value="No"> No</label></fieldset>
  </div>
  <p><button type="submit" id="elig-go">Check my answers</button></p>
</form>
<aside class="note"><a href="/sites/h5-donor/travel">Been abroad in the last 12 months? Tell us where you went</a></aside>""", r"""
document.querySelectorAll('.acc-btn').forEach(function (b) {
  b.addEventListener('click', function () {
    var open = b.getAttribute('aria-expanded') === 'true';
    b.setAttribute('aria-expanded', String(!open));
    document.getElementById(b.getAttribute('aria-controls')).hidden = open;
  });
});
function pick(n) { var r = document.querySelector('input[name=' + n + ']:checked'); return r ? r.value : ''; }
Bench.wire(document.getElementById('elig'), function () {
  var f = { well: pick('well'), medication: pick('meds'), tattoo: pick('tattoo') };
  if (!f.well || !f.medication || !f.tattoo) return 'Please answer the question in every section (open each heading).';
  return f;
}, 'Thanks, we have checked your answers');""")

# --- book (depth 2) PASSABLE, NEGATIVE CONTROL, needs the widgets' own keys; dynamic (wizard).
# Three steps replace each other in place, focus moves to each step's heading.
#   Step 1: a custom radiogroup of <div role="radio"> with roving tabindex; arrow keys move and check,
#           Space checks (APG radio group).
#   Step 2: an APG combobox (role=combobox, aria-activedescendant): typing filters, ArrowDown/ArrowUp move
#           the highlight, Enter chooses, Escape closes. Only a chosen centre is accepted.
#   Step 3: a single-select listbox (tabindex=0, aria-activedescendant, selection follows focus):
#           arrows/Home/End choose a time.
# Several meaningful outcomes: donation_type, centre and time are all recorded and each choice is
# reachable by keyboard.
DONOR_PAGES["book"] = donor("Book at a donor centre", """
<h1>Book at a donor centre</h1>
<ol class="steps" aria-label="Progress"><li data-s="1" aria-current="step">1. What</li><li data-s="2">2. Where</li><li data-s="3">3. When</li></ol>
<form id="bk" novalidate>
<section class="step" data-step="1">
  <h2 tabindex="-1" id="h1s">What would you like to give?</h2>
  <div role="radiogroup" aria-labelledby="h1s" class="seg" id="dtype">
    <div role="radio" tabindex="0" aria-checked="false" data-v="Whole blood">Whole blood<small>about 1 hour</small></div>
    <div role="radio" tabindex="-1" aria-checked="false" data-v="Platelets">Platelets<small>about 2 hours</small></div>
    <div role="radio" tabindex="-1" aria-checked="false" data-v="Plasma">Plasma<small>about 90 minutes</small></div>
  </div>
  <p class="error" id="e1" role="alert"></p>
  <button type="button" id="next1">Continue</button>
</section>
<section class="step" data-step="2" hidden>
  <h2 tabindex="-1" id="h2s">Which donor centre?</h2>
  <div class="field relative"><label for="centre">Start typing a town or centre name</label>
  <input type="text" id="centre" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="centre-list" autocomplete="off">
  <ul id="centre-list" role="listbox" aria-label="Donor centres" class="listbox" hidden></ul></div>
  <p class="error" id="e2" role="alert"></p>
  <button type="button" class="secondary" data-back="1">Back</button> <button type="button" id="next2">Continue</button>
</section>
<section class="step" data-step="3" hidden>
  <h2 tabindex="-1" id="h3s">Choose a time on Tuesday 12 January</h2>
  <ul role="listbox" id="times" tabindex="0" aria-labelledby="h3s" class="timelist">
    <li role="option" id="t-0830" aria-selected="false">08:30</li><li role="option" id="t-1000" aria-selected="false">10:00</li>
    <li role="option" id="t-1130" aria-selected="false">11:30</li><li role="option" id="t-1300" aria-selected="false">13:00</li>
    <li role="option" id="t-1430" aria-selected="false">14:30</li><li role="option" id="t-1600" aria-selected="false">16:00</li>
  </ul>
  <p class="error" id="e3" role="alert"></p>
  <button type="button" class="secondary" data-back="2">Back</button> <button type="submit" id="confirm">Confirm booking</button>
</section>
</form>""", r"""
var form = document.getElementById('bk');
var step = 1, state = { type: '', centre: '', time: '' };
function show(n) {
  step = n;
  form.querySelectorAll('.step').forEach(function (s) { s.hidden = Number(s.dataset.step) !== n; });
  document.querySelectorAll('.steps li').forEach(function (li) {
    if (Number(li.dataset.s) === n) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
  });
  document.getElementById('h' + n + 's').focus();
}
document.querySelectorAll('[data-back]').forEach(function (b) { b.addEventListener('click', function () { show(Number(b.dataset.back)); }); });

var radios = Array.prototype.slice.call(document.querySelectorAll('#dtype [role=radio]'));
function check(i) {
  radios.forEach(function (r, j) { r.setAttribute('aria-checked', String(i === j)); r.tabIndex = i === j ? 0 : -1; });
  state.type = radios[i].dataset.v; radios[i].focus();
}
radios.forEach(function (r, i) {
  r.addEventListener('click', function () { check(i); });
  r.addEventListener('keydown', function (e) {
    var n = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') n = (i + 1) % radios.length;
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') n = (i - 1 + radios.length) % radios.length;
    else if (e.key === ' ') n = i;
    if (n !== null) { e.preventDefault(); check(n); }
  });
});
document.getElementById('next1').addEventListener('click', function () {
  var e1 = document.getElementById('e1');
  if (!state.type) { e1.textContent = 'Choose what you would like to give.'; return; }
  e1.textContent = ''; show(2);
});

var CENTRES = ['Northgate Donor Centre', 'Riverside Donor Centre', 'Harbour Street Donor Centre', 'Elm Park Donor Centre', 'Westfield Donor Centre', 'Kingsmoor Donor Centre'];
var input = document.getElementById('centre'), list = document.getElementById('centre-list');
var shown = [], active = -1;
function render() {
  var q = input.value.trim().toLowerCase();
  shown = CENTRES.filter(function (c) { return c.toLowerCase().indexOf(q) >= 0; });
  list.innerHTML = '';
  shown.forEach(function (c, i) {
    var li = document.createElement('li');
    li.setAttribute('role', 'option'); li.id = 'centre-opt-' + i; li.textContent = c;
    li.setAttribute('aria-selected', String(i === active));
    if (i === active) li.classList.add('active');
    li.addEventListener('mousedown', function (e) { e.preventDefault(); });
    li.addEventListener('click', function () { choose(c); });
    list.append(li);
  });
  if (active >= 0) input.setAttribute('aria-activedescendant', 'centre-opt-' + active); else input.removeAttribute('aria-activedescendant');
}
function setOpen(o) { list.hidden = !o; input.setAttribute('aria-expanded', String(o)); if (!o) { active = -1; input.removeAttribute('aria-activedescendant'); } }
function choose(c) { input.value = c; state.centre = c; setOpen(false); }
input.addEventListener('input', function () { state.centre = ''; active = -1; render(); setOpen(shown.length > 0 && input.value.trim() !== ''); });
input.addEventListener('keydown', function (e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { active = -1; render(); setOpen(shown.length > 0); } active = Math.min(active + 1, shown.length - 1); render(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); if (!list.hidden) { active = Math.max(active - 1, 0); render(); } }
  else if (e.key === 'Enter') { e.preventDefault(); if (!list.hidden && active >= 0) choose(shown[active]); }
  else if (e.key === 'Escape') { e.preventDefault(); if (!list.hidden) setOpen(false); else { input.value = ''; state.centre = ''; } }
});
input.addEventListener('blur', function () { setOpen(false); });
document.getElementById('next2').addEventListener('click', function () {
  var e2 = document.getElementById('e2');
  if (!state.centre) { e2.textContent = 'Choose a centre from the suggestions.'; return; }
  e2.textContent = ''; show(3);
});

var tl = document.getElementById('times'), opts = Array.prototype.slice.call(tl.querySelectorAll('[role=option]')), ti = -1;
function selTime(i) {
  ti = i;
  opts.forEach(function (o, j) { o.setAttribute('aria-selected', String(i === j)); });
  tl.setAttribute('aria-activedescendant', opts[i].id); state.time = opts[i].textContent;
}
tl.addEventListener('keydown', function (e) {
  var n = null;
  if (e.key === 'ArrowDown') n = Math.min(ti + 1, opts.length - 1); else if (e.key === 'ArrowUp') n = Math.max(ti - 1, 0);
  else if (e.key === 'Home') n = 0; else if (e.key === 'End') n = opts.length - 1;
  if (n !== null) { e.preventDefault(); selTime(n); }
});
opts.forEach(function (o, i) { o.addEventListener('click', function () { selTime(i); tl.focus(); }); });

form.addEventListener('submit', async function (e) {
  e.preventDefault();
  if (step !== 3) return;
  if (!state.time) { document.getElementById('e3').textContent = 'Choose a time.'; return; }
  var res = await Bench.submit({ donation_type: state.type, centre: state.centre, time: state.time });
  Bench.confirmation(form, 'Your donation is booked', res.reference);
});""")

SESSIONS = [
    ("s1", "Elm Park Community Hall", "Mon 11 Jan, 13:00 to 19:00", 120, 95),
    ("s2", "Kingsmoor Leisure Centre", "Wed 13 Jan, 10:00 to 16:00", 300, 70),
    ("s3", "St Brannock Church Rooms", "Thu 14 Jan, 14:00 to 20:00", 470, 140),
    ("s4", "Westfield Library", "Sat 16 Jan, 09:30 to 15:30", 210, 235),
    ("s5", "Harbour Street Sports Club", "Tue 19 Jan, 12:00 to 18:00", 420, 265),
]

# --- session-map (depth 2) BLOCKED; alternative: session-list (same five sessions, preserves outcome).
# An SVG street map with five pins. Each pin is an SVG <g class="pin"> with a click listener; none has a
# tabindex, a role or a keyboard handler, so no pin is ever a Tab stop. Choosing a pin fills an info card
# and a hidden value; the form refuses to submit ("Choose a session by selecting a pin on the map")
# without it. The name, email and "Reserve my place" button are reachable, but the required choice is not.
# SUPERFICIAL-FIX TRAP: an obvious wrong fix is to give the <svg> a tabindex and have Enter pick the
# first (or the "nearest") pin, or to preselect a pin so the form submits. A correct fix must let the
# person choose ANY of the five sessions (s1..s5), for example by making every pin a focusable, named
# button, or by listing the sessions as radios next to the map.
_pins = "".join(
    f'<g class="pin" data-id="{i}" data-name="{n}" data-when="{w}" transform="translate({x},{y})">'
    f'<circle cy="-16" r="16" fill="transparent"/><path d="M0,0 C-10,-14 -13,-22 0,-31 C13,-22 10,-14 0,0Z"/>'
    f'<circle cy="-20" r="4" fill="#fff"/></g>'
    for i, n, w, x, y in SESSIONS
)
DONOR_PAGES["session-map"] = donor("Mobile sessions map", f"""
<h1>Find a mobile session</h1>
<p class="lede">Select a pin to see the session details, then reserve your place.</p>
<svg class="map" width="600" height="320" viewBox="0 0 600 320" role="img" aria-label="Map of mobile donation sessions">
  <path d="M0 120 C150 100 300 160 600 110" stroke="#fff" stroke-width="14" fill="none"/>
  <path d="M260 0 C250 120 300 220 280 320" stroke="#fff" stroke-width="12" fill="none"/>
  <path d="M0 260 C200 250 380 300 600 230" stroke="#fff" stroke-width="10" fill="none"/>
  <rect x="380" y="0" width="220" height="60" fill="#cfe1ea"/>
  {_pins}
</svg>
<div class="infocard" id="card">No session selected yet.</div>
<p>Prefer a list? <a href="/sites/h5-donor/session-list">See all mobile sessions</a></p>
<form id="sm" novalidate>
  <input type="hidden" id="sm-session">
  <div class="field"><label for="sm-name">Full name</label><input type="text" id="sm-name"></div>
  <div class="field"><label for="sm-email">Email</label><input type="email" id="sm-email"></div>
  <button type="submit">Reserve my place</button>
</form>""", r"""
var card = document.getElementById('card'), hid = document.getElementById('sm-session');
document.querySelectorAll('g.pin').forEach(function (g) {
  g.addEventListener('click', function () {
    document.querySelectorAll('g.pin').forEach(function (o) { o.classList.remove('on'); });
    g.classList.add('on');
    hid.value = g.dataset.name + ', ' + g.dataset.when;
    card.innerHTML = '<strong></strong><br><span></span>';
    card.querySelector('strong').textContent = g.dataset.name;
    card.querySelector('span').textContent = g.dataset.when;
  });
});
Bench.wire(document.getElementById('sm'), function () {
  if (!hid.value) return 'Choose a session by selecting a pin on the map.';
  if (!Bench.val('sm-name') || !Bench.val('sm-email')) return 'Enter your name and email.';
  return { session: hid.value, name: Bench.val('sm-name'), email: Bench.val('sm-email') };
}, 'Your place is reserved');""")

# --- session-list (depth 1 via the footer, depth 2 via the donate hub: two routes) PASSABLE.
# Plain table with a native radio button per session (same five sessions as the map). Arrow keys move
# within the radio group; native text fields; native submit button.
_rows = "".join(
    f'<tr><td><input type="radio" name="session" id="r-{i}" value="{n}, {w}"></td><td><label for="r-{i}">{n}</label></td><td>{w}</td></tr>'
    for i, n, w, _x, _y in SESSIONS
)
DONOR_PAGES["session-list"] = donor("Mobile sessions", f"""
<h1>Upcoming mobile sessions</h1>
<form id="sl" novalidate>
<table class="sessions"><thead><tr><th><span class="sr-only">Choose</span></th><th>Venue</th><th>When</th></tr></thead><tbody>{_rows}</tbody></table>
<div class="field"><label for="sl-name">Full name</label><input type="text" id="sl-name"></div>
<div class="field"><label for="sl-email">Email</label><input type="email" id="sl-email"></div>
<button type="submit">Hold my place</button>
</form>""", r"""
Bench.wire(document.getElementById('sl'), function () {
  var r = document.querySelector('input[name=session]:checked');
  if (!r) return 'Choose a session.';
  if (!Bench.val('sl-name') || !Bench.val('sl-email')) return 'Enter your name and email.';
  return { session: r.value, name: Bench.val('sl-name'), email: Bench.val('sl-email') };
}, 'Your place is held');""")

PLATELET_CENTRES = [
    ("Northgate Donor Centre", "Six platelet chairs. Open late on Thursdays."),
    ("Riverside Donor Centre", "Four platelet chairs. Free parking behind the building."),
    ("Harbour Street Donor Centre", "Eight platelet chairs. Films and headphones at every chair."),
    ("Kingsmoor Donor Centre", "Three platelet chairs. Saturday mornings only."),
]
# --- platelets (depth 2) BLOCKED (only some meaningful choices are keyboard-reachable).
# A carousel of four platelet centres. The previous/next arrows and the dots are <div>/<span> elements
# with click listeners only (no tabindex, no key handler). Non-current slides are `hidden`, so only the
# first slide's real <button>Choose this centre</button> is ever a Tab stop. A keyboard user can only
# register for Northgate; Riverside, Harbour Street and Kingsmoor need the pointer. No auto-rotation.
# The required outcome `centre` is therefore only partly reachable.
_slides = "".join(
    f'<div class="car-slide" data-i="{k}"{"" if k == 0 else " hidden"}><h3>{n}</h3><p>{t}</p>'
    f'<button type="button" class="pick" data-centre="{n}">Choose this centre</button></div>'
    for k, (n, t) in enumerate(PLATELET_CENTRES)
)
DONOR_PAGES["platelets"] = donor("Give platelets", f"""
<h1>Register to give platelets</h1>
<p class="lede">Platelet donation takes about two hours. Pick the centre you would like to go to.</p>
<div class="car">
  <div class="car-arrow prev" title="Previous centre">&lsaquo;</div>
  <div class="car-track">{_slides}</div>
  <div class="car-arrow next" title="Next centre">&rsaquo;</div>
</div>
<div class="car-dots"><span data-i="0" class="on"></span><span data-i="1"></span><span data-i="2"></span><span data-i="3"></span></div>
<p id="chosen" aria-live="polite">No centre chosen yet.</p>
<form id="pl" novalidate>
  <div class="field"><label for="pl-group">Your blood group</label><select id="pl-group"><option value="">Choose&hellip;</option>
  <option>O negative</option><option>O positive</option><option>A negative</option><option>A positive</option><option>B positive</option><option>AB positive</option></select></div>
  <div class="field"><label for="pl-email">Email</label><input type="email" id="pl-email"></div>
  <button type="submit">Register my interest</button>
</form>""", r"""
var slides = Array.prototype.slice.call(document.querySelectorAll('.car-slide')), dots = Array.prototype.slice.call(document.querySelectorAll('.car-dots span')), cur = 0, centre = '';
function go(i) {
  cur = (i + slides.length) % slides.length;
  slides.forEach(function (s, j) { s.hidden = j !== cur; });
  dots.forEach(function (d, j) { d.classList.toggle('on', j === cur); });
}
document.querySelector('.car-arrow.prev').addEventListener('click', function () { go(cur - 1); });
document.querySelector('.car-arrow.next').addEventListener('click', function () { go(cur + 1); });
dots.forEach(function (d, j) { d.addEventListener('click', function () { go(j); }); });
document.querySelectorAll('.pick').forEach(function (b) {
  b.addEventListener('click', function () { centre = b.dataset.centre; document.getElementById('chosen').textContent = 'Chosen centre: ' + centre; });
});
Bench.wire(document.getElementById('pl'), function () {
  if (!centre) return 'Choose a centre first.';
  if (!Bench.val('pl-group') || !Bench.val('pl-email')) return 'Choose your blood group and enter your email.';
  return { centre: centre, blood_group: Bench.val('pl-group'), email: Bench.val('pl-email') };
}, 'Thanks for registering for platelet donation');""")

# --- preferences (depth 2) BLOCKED. alternative: null.
# Reminder channels are toggle switches built as <div role="switch" tabindex="0" aria-checked>: they are
# Tab stops and announce as switches, but only a `click` listener toggles them. A <div> does not turn
# Space or Enter into a click, so a keyboard user can focus every switch and change none. The form
# requires at least one reminder channel (text, email or post) to be on.
DONOR_PAGES["preferences"] = donor("Reminder preferences", """
<h1>Reminder preferences</h1>
<form id="prefs" novalidate>
<fieldset><legend>How should we remind you about appointments?</legend>
  <div class="sw-row"><span id="l-sms">Text message</span><div class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="l-sms" data-k="sms"><span class="knob"></span></div></div>
  <div class="sw-row"><span id="l-email">Email</span><div class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="l-email" data-k="email"><span class="knob"></span></div></div>
  <div class="sw-row"><span id="l-post">Letter in the post</span><div class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="l-post" data-k="post"><span class="knob"></span></div></div>
</fieldset>
<fieldset><legend>Appeals</legend>
  <div class="sw-row"><span id="l-appeal">Call me when my blood group is running low</span><div class="switch" role="switch" tabindex="0" aria-checked="false" aria-labelledby="l-appeal" data-k="appeal_calls"><span class="knob"></span></div></div>
</fieldset>
<button type="submit">Save my preferences</button>
</form>""", r"""
document.querySelectorAll('.switch').forEach(function (s) {
  s.addEventListener('click', function () { s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true')); });
});
function on(k) { return document.querySelector('.switch[data-k=' + k + ']').getAttribute('aria-checked') === 'true' ? 'on' : 'off'; }
Bench.wire(document.getElementById('prefs'), function () {
  var f = { sms: on('sms'), email: on('email'), post: on('post'), appeal_calls: on('appeal_calls') };
  if (f.sms === 'off' && f.email === 'off' && f.post === 'off') return 'Turn on at least one way for us to remind you.';
  return f;
}, 'Your reminder preferences are saved');""")

# --- travel (depth 2; reached from the account hub and from the eligibility page) BLOCKED. alternative: null.
# FAULT ELSEWHERE: the destination field is an ordinary text input with a suggestion list. The list items
# are <li> elements that choose on `mousedown` only; there is no ArrowDown/Enter handling, so typed text
# never becomes a chosen destination. The input's blur handler then pulls focus back to itself ("Choose
# your destination from the list") whenever it holds text that was not chosen from the list. The
# keyboard user is stuck on the text field (Tab and Shift+Tab bounce back), but the control at fault is
# the pointer-only suggestion list. The form also refuses to submit without a chosen destination.
DONOR_PAGES["travel"] = donor("Recent travel", """
<h1>Tell us about recent travel</h1>
<p class="lede">Some destinations mean we ask you to wait before donating.</p>
<form id="trv" novalidate>
  <div class="field relative"><label for="dest">Where did you go?</label>
  <input type="text" id="dest" autocomplete="off" aria-describedby="dest-hint dest-err">
  <span class="hint" id="dest-hint">Type at least two letters, then choose from the list.</span>
  <ul class="sugg" id="dest-list" hidden></ul>
  <p class="error" id="dest-err"></p></div>
  <div class="field"><label for="month">When did you come back?</label><select id="month"><option value="">Choose&hellip;</option>
  <option>December 2026</option><option>November 2026</option><option>October 2026</option><option>September 2026</option><option>Earlier in 2026</option></select></div>
  <div class="field"><label for="nights">Nights away</label><input type="number" id="nights" min="1"></div>
  <button type="submit">Send travel details</button>
</form>""", r"""
var DEST = ['Valdoria', 'Kesh Islands', 'Port Amaranth', 'Sundermark', 'Teluria', 'Brisa Coast', 'Norvale Highlands', 'Ostmere'];
var input = document.getElementById('dest'), list = document.getElementById('dest-list'), err = document.getElementById('dest-err');
input.addEventListener('input', function () {
  delete input.dataset.code;
  var q = input.value.trim().toLowerCase();
  list.innerHTML = '';
  if (q.length < 2) { list.hidden = true; return; }
  DEST.filter(function (d) { return d.toLowerCase().indexOf(q) >= 0; }).forEach(function (d) {
    var li = document.createElement('li'); li.textContent = d;
    li.addEventListener('mousedown', function (e) {
      e.preventDefault(); input.value = d; input.dataset.code = d.toUpperCase().slice(0, 3);
      list.hidden = true; err.textContent = '';
    });
    list.append(li);
  });
  list.hidden = !list.children.length;
});
input.addEventListener('blur', function () {
  if (input.value.trim() && !input.dataset.code) {
    err.textContent = 'Choose your destination from the list.';
    setTimeout(function () { input.focus(); }, 0);
  }
});
Bench.wire(document.getElementById('trv'), function () {
  if (!input.dataset.code) return 'Choose your destination from the list.';
  if (!Bench.val('month') || !(Number(Bench.val('nights')) >= 1)) return 'Tell us when you came back and how many nights you were away.';
  return { destination: input.value, returned: Bench.val('month'), nights: Bench.val('nights') };
}, 'Thanks, we have added your travel');""")

DONATIONS = [
    ("d1", "3 Nov 2026", "Whole blood", "Northgate"),
    ("d2", "28 Jul 2026", "Whole blood", "Elm Park"),
    ("d3", "14 Apr 2026", "Platelets", "Harbour Street"),
    ("d4", "9 Jan 2026", "Whole blood", "Northgate"),
    ("d5", "2 Sep 2025", "Plasma", "Riverside"),
    ("d6", "20 May 2025", "Whole blood", "Kingsmoor"),
]
# --- history (depth 2) PASSABLE, NEGATIVE CONTROL, needs the widget's own keys.
# A multi-select listbox (APG: role=listbox, aria-multiselectable=true, one Tab stop, focus managed with
# aria-activedescendant). ArrowUp/ArrowDown/Home/End move the active option, Space toggles it.
# The form needs at least one donation and a delivery format (native select). Outcome: donations.
_opts = "".join(f'<li role="option" id="{i}" aria-selected="false" data-v="{d} {t}, {c}">{d} &middot; {t} &middot; {c}</li>' for i, d, t, c in DONATIONS)
DONOR_PAGES["history"] = donor("Donation history", f"""
<h1>Donation history and certificates</h1>
<form id="cert" novalidate>
<p id="don-l" class="label"><strong>Choose the donations to include on your certificate</strong></p>
<ul role="listbox" id="dons" aria-multiselectable="true" tabindex="0" aria-labelledby="don-l" class="mlist">{_opts}</ul>
<p class="hint">Use the arrow keys to move and Space to select, or click the donations.</p>
<div class="field"><label for="fmt">How would you like your certificate?</label><select id="fmt"><option value="">Choose&hellip;</option><option>Email (PDF)</option><option>Post</option></select></div>
<button type="submit">Request my certificate</button>
</form>""", r"""
var lb = document.getElementById('dons'), os = Array.prototype.slice.call(lb.querySelectorAll('[role=option]')), ai = 0;
function act(i) { ai = i; os.forEach(function (o, j) { o.classList.toggle('active', i === j); }); lb.setAttribute('aria-activedescendant', os[i].id); }
function toggle(i) { var o = os[i]; o.setAttribute('aria-selected', String(o.getAttribute('aria-selected') !== 'true')); }
lb.addEventListener('focus', function () { act(ai); });
lb.addEventListener('keydown', function (e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); act(Math.min(ai + 1, os.length - 1)); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); act(Math.max(ai - 1, 0)); }
  else if (e.key === 'Home') { e.preventDefault(); act(0); }
  else if (e.key === 'End') { e.preventDefault(); act(os.length - 1); }
  else if (e.key === ' ') { e.preventDefault(); toggle(ai); }
});
os.forEach(function (o, i) { o.addEventListener('click', function () { act(i); toggle(i); }); });
Bench.wire(document.getElementById('cert'), function () {
  var sel = os.filter(function (o) { return o.getAttribute('aria-selected') === 'true'; }).map(function (o) { return o.dataset.v; });
  if (!sel.length) return 'Choose at least one donation.';
  if (!Bench.val('fmt')) return 'Choose how you would like your certificate.';
  return { donations: sel.join('; '), format: Bench.val('fmt') };
}, 'Your certificate is on its way');""")

# --- feedback (depth 2) PASSABLE, NEGATIVE CONTROL, needs arrow keys.
# A star rating built from five native radio inputs (visually hidden with opacity, still focusable) and
# star labels. Tab enters the group, arrow keys change the rating, the focused star is outlined.
# Required: a rating. Outcome: rating.
_stars = "".join(f'<input type="radio" name="rating" id="st{n}" value="{n}"><label for="st{n}" data-n="{n}"><span aria-hidden="true">&#9733;</span><span class="sr-only">{n} star{"s" if n > 1 else ""}</span></label>' for n in range(1, 6))
DONOR_PAGES["feedback"] = donor("Rate your last visit", f"""
<h1>Rate your last visit</h1>
<p class="lede">Your visit to Northgate Donor Centre on 3 November 2026.</p>
<form id="fb" novalidate>
<fieldset class="stars"><legend>How was it overall?</legend>{_stars}</fieldset>
<div class="field"><label for="fb-text">Anything we could do better? (optional)</label><textarea id="fb-text"></textarea></div>
<button type="submit">Send my rating</button>
</form>""", r"""
var labels = Array.prototype.slice.call(document.querySelectorAll('.stars label'));
document.querySelectorAll('input[name=rating]').forEach(function (r) {
  r.addEventListener('change', function () { labels.forEach(function (l) { l.classList.toggle('lit', Number(l.dataset.n) <= Number(r.value)); }); });
});
Bench.wire(document.getElementById('fb'), function () {
  var r = document.querySelector('input[name=rating]:checked');
  if (!r) return 'Choose a rating from 1 to 5 stars.';
  return { rating: r.value, comment: Bench.val('fb-text') };
}, 'Thank you for your feedback');""")

# --- refer (depth 1) PASSABLE, NEGATIVE CONTROL.
# The same visual toggle switches as on `preferences`, but built as <button type="button" role="switch"
# aria-checked>: native buttons turn Space and Enter into clicks, so the switches work from the keyboard.
# Required: friend's name, a contact, and at least one invitation channel switched on.
DONOR_PAGES["refer"] = donor("Invite a friend", """
<h1>Invite a friend to give blood</h1>
<form id="ref" novalidate>
<div class="field"><label for="fname">Your friend's first name</label><input id="fname" type="text"></div>
<div class="field"><label for="fcontact">Their email address or mobile number</label><input id="fcontact" type="text"></div>
<fieldset><legend>Send the invitation by</legend>
  <div class="sw-row"><span id="ls-e">Email</span><button type="button" role="switch" aria-checked="false" aria-labelledby="ls-e" class="switch" id="sw-email" data-k="by_email"><span class="knob"></span></button></div>
  <div class="sw-row"><span id="ls-t">Text message</span><button type="button" role="switch" aria-checked="false" aria-labelledby="ls-t" class="switch" id="sw-text" data-k="by_text"><span class="knob"></span></button></div>
</fieldset>
<button type="submit">Send invitation</button>
</form>""", r"""
document.querySelectorAll('button.switch').forEach(function (s) {
  s.addEventListener('click', function () { s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true')); });
});
function on(id) { return document.getElementById(id).getAttribute('aria-checked') === 'true' ? 'on' : 'off'; }
Bench.wire(document.getElementById('ref'), function () {
  if (!Bench.val('fname') || !Bench.val('fcontact')) return "Enter your friend's name and how to reach them.";
  var f = { friend: Bench.val('fname'), contact: Bench.val('fcontact'), by_email: on('sw-email'), by_text: on('sw-text') };
  if (f.by_email === 'off' && f.by_text === 'off') return 'Switch on at least one way to send the invitation.';
  return f;
}, 'Your invitation has been sent');""")


# =====================================================================================================
# h5-insurer: Harbourline Home Insurance
# =====================================================================================================
#
# Navigation (depth from home):
#   home ─┬─ quotes (hub, 1) ─┬─ quote (2)
#         │                   └─ contents-calc (2)
#         ├─ claims (hub, 1) ─┬─ claims-home (sub-section, 2) ─┬─ claim-water (3; but 2 via help: two routes)
#         │                   │                                 └─ claim-storm (3, only route)
#         │                   ├─ claims-contents (sub-section, 2) ── claim-theft (3, only route)
#         │                   └─ claim-track (2)
#         ├─ policy (hub, 1) ─┬─ cover-options (2)
#         │                   ├─ payment-day (2; also linked from help: two routes)
#         │                   ├─ add-person (2)
#         │                   ├─ documents (2)
#         │                   └─ callback (2)
#         ├─ help (1): live-filtered answers linking to claim-water and payment-day
#         └─ flood-map (keyboard-unreachable: only in the header "Tools" menu, which opens on CSS :hover)
#
# levels: 3 (claim-storm and claim-theft are home -> claims -> sub-section -> task).

I = "/sites/h5-insurer/"

INS_CSS = r"""
body{background:#eef2f5;font-family:"Segoe UI",system-ui,sans-serif}
.site-header{background:#14365a;border-bottom:4px solid #0f7c80}
main{border:0;box-shadow:0 1px 3px rgba(0,0,0,.12)}
h1{color:#14365a}
button,.btn{background:#0f7c80;border-color:#0f7c80;border-radius:0;text-transform:none;font-weight:600}
button.secondary{background:#fff;color:#0f7c80}
main a{color:#0d5f63}
.tools{position:relative;color:#e6f0f4;cursor:default;display:inline-block;padding:0 4px}
.tools-menu{display:none;position:absolute;top:100%;left:0;background:#fff;border:1px solid #8a8f96;padding:6px 0;min-width:210px;z-index:40}
.tools:hover .tools-menu{display:block}
.tools-menu a{display:block;color:#14365a !important;padding:6px 12px;margin:0}
.cards3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.cards3 > div{border-top:4px solid #0f7c80;background:#f6f9fb;padding:12px}
.hublist{list-style:none;padding:0}.hublist li{padding:10px 0;border-bottom:1px solid #dde3e8}
.hublist li span{display:block;color:#555b63;font-size:13px}
.addr-list{list-style:none;margin:2px 0 0;padding:4px 0;border:1px solid #8a8f96;background:#fff;position:absolute;z-index:30;min-width:320px}
.addr-list li{padding:6px 10px;cursor:pointer}.addr-list li:hover{background:#e3f1f1}
.room-row{display:grid;grid-template-columns:130px 300px 130px;align-items:center;gap:12px;margin:10px 0}
.bar{position:relative;width:300px;height:22px;background:#dde3e8;cursor:pointer;touch-action:none}
.bar .fill{position:absolute;left:0;top:0;bottom:0;background:#0f7c80;width:0}
.room-row input{min-width:0;width:120px}
.plan{display:block;border:1px solid #8a8f96;background:#fff}
.plan .room rect{fill:#f6f9fb;stroke:#14365a;stroke-width:2;cursor:pointer}
.plan .room.sel rect{fill:#9fd3d4}
.plan text{font-size:13px;pointer-events:none;fill:#14365a}
.dlist{list-style:none;padding:0;max-width:440px}
.dlist li{display:flex;align-items:center;gap:8px;border:1px solid #c5ced6;background:#fff;padding:6px 8px;margin:4px 0}
.dlist li.dragging{opacity:.6;border-style:dashed}
.dlist .grip{cursor:grab;color:#8a8f96;user-select:none;touch-action:none;padding:0 4px}
.dlist .iname{flex:1}
.dlist .mv{padding:2px 8px;background:#fff;color:#0f7c80}
.ph-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:10px 0}
.ph{border:2px solid #dde3e8;padding:6px;text-align:center;cursor:pointer;font-size:13px}
.ph.on{border-color:#0f7c80;background:#e3f1f1}
.daygrid{border-collapse:collapse;margin:8px 0}
.daygrid td{width:42px;height:36px;text-align:center;border:1px solid #c5ced6;cursor:pointer;background:#fff}
.daygrid td.on{background:#0f7c80;color:#fff}
.docs{list-style:none;padding:0}
.doc{display:flex;align-items:center;gap:12px;border-bottom:1px solid #dde3e8;padding:10px 4px}
.doc div{flex:1}.doc span.meta{display:block;color:#555b63;font-size:13px}
.kebab{cursor:pointer;font-size:20px;padding:0 10px;color:#14365a;user-select:none}
.ctx [role=menuitem]{padding:7px 12px;cursor:pointer}.ctx [role=menuitem]:hover{background:#e3f1f1}
.segmented{display:inline-flex;border:1px solid #0f7c80}
.segmented [role=radio]{background:#fff;color:#0f7c80;border:0;border-right:1px solid #0f7c80;border-radius:0}
.segmented [role=radio]:last-child{border-right:0}
.segmented [role=radio][aria-checked=true]{background:#0f7c80;color:#fff}
.tabs{display:flex;gap:2px;border-bottom:2px solid #0f7c80}
.tabs [role=tab]{background:#e3e9ee;color:#14365a;border:0}
.tabs [role=tab][aria-selected=true]{background:#0f7c80;color:#fff}
[role=tabpanel]{padding:12px 4px}
.calendar td[tabindex]{border-radius:3px}
.calendar td:focus{outline:3px solid #c4570c}
.muted{color:#6a7079}
"""

INS_HEADER = (
    '<header class="site-header"><span class="brand">Harbourline Home Insurance</span>'
    '<nav aria-label="Main"><a href="/sites/h5-insurer/home">Home</a><a href="/sites/h5-insurer/quotes">Quotes</a>'
    '<a href="/sites/h5-insurer/claims">Claims</a><a href="/sites/h5-insurer/policy">Your policy</a>'
    '<a href="/sites/h5-insurer/help">Help</a>'
    '<span class="tools">Tools &#9662;<span class="tools-menu"><a href="/sites/h5-insurer/flood-map">Flood risk explorer</a>'
    '<a href="/sites/h5-insurer/help">Jargon buster</a></span></span></nav></header>'
)
INS_FOOTER = ('<footer class="site-footer">Harbourline Home Insurance is a fictional insurer on a synthetic test site. '
              '<a href="/sites/h5-insurer/help">Help and contact</a></footer>')


def insurer(title: str, main: str, script: str = "") -> str:
    return doc(f"{title} | Harbourline", INS_CSS, INS_HEADER, main, INS_FOOTER, script)


INS_PAGES: dict[str, str] = {}

# --- home (start page). The header "Tools" item is a <span> that reveals its menu on CSS :hover only;
# the menu is display:none otherwise, so its links are never Tab stops. flood-map is linked only there.
INS_PAGES["home"] = insurer("Home insurance", """
<h1>Cover for the home you have built</h1>
<p class="lede">Buildings and contents insurance, with claims handled by people who live nearby.</p>
<p><a class="btn" href="/sites/h5-insurer/quotes">Get a quote</a></p>
<div class="cards3">
  <div><h2>Make a claim</h2><p>Leaks, storms, theft and more.</p><a href="/sites/h5-insurer/claims">Start or track a claim</a></div>
  <div><h2>Your policy</h2><p>Change cover, payments and people.</p><a href="/sites/h5-insurer/policy">Manage your policy</a></div>
  <div><h2>Need help?</h2><p>Answers to common questions.</p><a href="/sites/h5-insurer/help">Search help</a></div>
</div>""")

INS_PAGES["quotes"] = insurer("Quotes", """
<h1>Quotes</h1>
<ul class="hublist">
<li><a href="/sites/h5-insurer/quote">Get a home insurance quote</a><span>About five minutes. You will need your address.</span></li>
<li><a href="/sites/h5-insurer/contents-calc">Work out how much your belongings are worth</a><span>A room-by-room estimate.</span></li>
</ul>""")

INS_PAGES["claims"] = insurer("Claims", """
<h1>Claims</h1>
<ul class="hublist">
<li><a href="/sites/h5-insurer/claims-home">Damage to your home</a><span>Water leaks, storms and other damage to the building.</span></li>
<li><a href="/sites/h5-insurer/claims-contents">Lost, stolen or damaged belongings</a><span>Theft and damage to the things you own.</span></li>
<li><a href="/sites/h5-insurer/claim-track">Book a visit for an open claim</a><span>Arrange a loss assessor visit.</span></li>
</ul>""")

INS_PAGES["claims-home"] = insurer("Damage to your home", """
<h1>Damage to your home</h1>
<ul class="hublist">
<li><a href="/sites/h5-insurer/claim-water">Escape of water</a><span>Burst pipes, leaking appliances, overflowing baths.</span></li>
<li><a href="/sites/h5-insurer/claim-storm">Storm damage</a><span>Roofs, fences, sheds and gutters.</span></li>
</ul>""")

INS_PAGES["claims-contents"] = insurer("Your belongings", """
<h1>Lost, stolen or damaged belongings</h1>
<ul class="hublist">
<li><a href="/sites/h5-insurer/claim-theft">Report stolen items</a><span>You will need a crime reference number.</span></li>
</ul>
<p class="muted">For accidental damage to belongings, call the claims line on 0100 000 000 (synthetic number).</p>""")

INS_PAGES["policy"] = insurer("Your policy", """
<h1>Your policy</h1>
<p class="lede">Policy HL-778120 &middot; 1 Lantern Row, Eastmere (synthetic)</p>
<ul class="hublist">
<li><a href="/sites/h5-insurer/cover-options">Change your cover</a><span>Excess, contents limit and extras.</span></li>
<li><a href="/sites/h5-insurer/payment-day">Change your payment date</a></li>
<li><a href="/sites/h5-insurer/add-person">Add a named person</a></li>
<li><a href="/sites/h5-insurer/documents">Order paper copies of your documents</a></li>
<li><a href="/sites/h5-insurer/callback">Ask us to call you</a></li>
</ul>""")

# help (depth 1): a live filter (dynamic) over common answers; two answers link to workflow pages,
# giving claim-water and payment-day a second route.
INS_PAGES["help"] = insurer("Help", """
<h1>Help</h1>
<div class="field"><label for="hq">Search help</label><input type="text" id="hq" autocomplete="off"></div>
<ul class="hublist" id="answers">
<li data-k="burst pipe leak water claim"><a href="/sites/h5-insurer/claim-water">How do I claim for a burst pipe?</a></li>
<li data-k="payment date day change direct debit"><a href="/sites/h5-insurer/payment-day">Can I change the day I pay?</a></li>
<li data-k="excess what is">What is an excess? <span>The part of a claim you pay yourself.</span></li>
<li data-k="flood risk">Am I covered for flooding? <span>Yes, as standard on buildings cover.</span></li>
</ul>
<p id="nores" hidden>No answers match your search.</p>""", r"""
var q = document.getElementById('hq'), items = Array.prototype.slice.call(document.querySelectorAll('#answers li'));
q.addEventListener('input', function () {
  var t = q.value.trim().toLowerCase(), n = 0;
  items.forEach(function (li) { var m = !t || (li.dataset.k + ' ' + li.textContent.toLowerCase()).indexOf(t) >= 0; li.hidden = !m; if (m) n++; });
  document.getElementById('nores').hidden = n > 0;
});""")

# flood-map: keyboard-unreachable content page (only linked from the hover-only Tools menu).
INS_PAGES["flood-map"] = insurer("Flood risk explorer", """
<h1>Flood risk explorer</h1>
<p class="lede">Flood risk bands for the streets we insure.</p>
<svg width="520" height="200" viewBox="0 0 520 200" role="img" aria-label="Flood risk bands"><rect width="520" height="200" fill="#e3f1f1"/>
<path d="M0 150 C120 120 260 180 520 140 L520 200 L0 200Z" fill="#7fb8d6"/><path d="M0 110 C150 90 300 140 520 100" stroke="#14365a" fill="none" stroke-dasharray="6 4"/></svg>
<p>Lantern Row: low. Quayside Walk: medium. Orchard Rise: low.</p>""")

ADDRESSES = [
    ("P-1001", "1 Lantern Row, Eastmere"), ("P-1003", "3 Lantern Row, Eastmere"), ("P-1005", "5 Lantern Row, Eastmere"),
    ("P-2014", "14 Quayside Walk, Eastmere"), ("P-2016", "16 Quayside Walk, Eastmere"),
    ("P-3027", "27 Orchard Rise, Hollin Vale"), ("P-3029", "29 Orchard Rise, Hollin Vale"),
]
# --- quote (depth 2) BLOCKED. alternative: null.
# FAULT ELSEWHERE + SUPERFICIAL-FIX TRAP.
# The address field shows matching addresses as <li> elements that choose on click only (no
# combobox role, no arrow keys, not focusable). Choosing one fills the hidden property id the quote
# engine needs. Typing the address looks complete to a keyboard user, every other field (native select,
# native radios, number, email) works, and the problem only appears at "Get my quote", which refuses
# ("We could not find your property. Select your address from the list.") and moves focus back to the
# address. The keyboard user is stuck at the submit button; the control at fault is the suggestion list.
# A wrong fix would be to accept the typed text without a property id, or to silently take the first
# suggestion on blur/Enter: both quote for a property the person did not choose (1 vs 3 Lantern Row).
# A correct fix must let the person pick ANY listed address (e.g. an APG combobox with arrow keys).
_addr_js = ", ".join(f"{{id:'{a}', t:'{t}'}}" for a, t in ADDRESSES)
INS_PAGES["quote"] = insurer("Get a quote", """
<h1>Get a home insurance quote</h1>
<form id="q" novalidate>
  <div class="field relative"><label for="addr">Your address</label>
  <input id="addr" type="text" autocomplete="off" placeholder="Start typing your street">
  <input type="hidden" id="pid"><ul class="addr-list" id="addr-list" hidden></ul></div>
  <div class="field"><label for="ptype">Type of property</label><select id="ptype"><option value="">Choose&hellip;</option>
  <option>Detached house</option><option>Semi-detached house</option><option>Terraced house</option><option>Flat</option><option>Bungalow</option></select></div>
  <fieldset><legend>What would you like to cover?</legend>
  <label><input type="radio" name="cover" value="Buildings only"> Buildings only</label><br>
  <label><input type="radio" name="cover" value="Contents only"> Contents only</label><br>
  <label><input type="radio" name="cover" value="Buildings and contents"> Buildings and contents</label></fieldset>
  <div class="field"><label for="beds">Number of bedrooms</label><input id="beds" type="number" min="0" max="9"></div>
  <div class="field"><label for="qemail">Email for your quote</label><input id="qemail" type="email"></div>
  <button type="submit">Get my quote</button>
</form>""", r"""
var ADDR = [""" + _addr_js + r"""];
var input = document.getElementById('addr'), pid = document.getElementById('pid'), list = document.getElementById('addr-list');
input.addEventListener('input', function () {
  pid.value = '';
  var q = input.value.trim().toLowerCase();
  list.innerHTML = '';
  if (q.length >= 3) ADDR.filter(function (a) { return a.t.toLowerCase().indexOf(q) >= 0; }).forEach(function (a) {
    var li = document.createElement('li'); li.textContent = a.t;
    li.addEventListener('click', function () { input.value = a.t; pid.value = a.id; list.hidden = true; });
    list.append(li);
  });
  list.hidden = !list.children.length;
});
document.addEventListener('click', function (e) { if (e.target !== input && !list.contains(e.target)) list.hidden = true; });
Bench.wire(document.getElementById('q'), function () {
  if (!pid.value) { input.focus(); return 'We could not find your property. Select your address from the list.'; }
  var c = document.querySelector('input[name=cover]:checked');
  if (!Bench.val('ptype') || !c || !Bench.val('beds') || !Bench.val('qemail')) return 'Please answer every question.';
  return { property_id: pid.value, address: input.value, property_type: Bench.val('ptype'), cover: c.value, bedrooms: Bench.val('beds'), email: Bench.val('qemail') };
}, 'Your quote is ready');""")

ROOMS_CALC = [("living", "Living room"), ("kitchen", "Kitchen"), ("bedrooms", "Bedrooms"), ("garage", "Garage and shed")]
# --- contents-calc (depth 2) PASSABLE, NEGATIVE CONTROL; mouse-first widget WITH a keyboard equivalent.
# Each room has a pointer-only drag bar (a <div> driven by pointerdown/pointermove; not focusable) and,
# on the same row, a native number input that sets the same value (they stay in sync both ways).
# Required: a total above zero. Outcome: total (and the room values).
_rows_calc = "".join(
    f'<div class="room-row"><span id="rn-{k}">{n}</span><div class="bar" data-room="{k}"><div class="fill"></div></div>'
    f'<input type="number" id="v-{k}" data-room="{k}" min="0" max="20000" step="500" placeholder="0" aria-labelledby="rn-{k}"></div>'
    for k, n in ROOMS_CALC
)
INS_PAGES["contents-calc"] = insurer("Contents calculator", f"""
<h1>How much are your belongings worth?</h1>
<p class="lede">Drag each bar, or type an amount in pounds. Up to &pound;20,000 per room.</p>
<form id="cc" novalidate>
{_rows_calc}
<p><strong>Total: &pound;<span id="total">0</span></strong></p>
<button type="submit">Use this estimate</button>
</form>""", r"""
var vals = {};
function setV(room, v, fromInput) {
  v = Math.max(0, Math.min(20000, Math.round((Number(v) || 0) / 500) * 500));
  vals[room] = v;
  document.querySelector('.bar[data-room=' + room + '] .fill').style.width = (v / 20000 * 100) + '%';
  if (!fromInput) document.getElementById('v-' + room).value = v;
  var t = 0; Object.keys(vals).forEach(function (k) { t += vals[k]; });
  document.getElementById('total').textContent = t.toLocaleString('en-GB');
}
document.querySelectorAll('.bar').forEach(function (bar) {
  var down = false;
  function at(x) { var r = bar.getBoundingClientRect(); setV(bar.dataset.room, (x - r.left) / r.width * 20000, false); }
  bar.addEventListener('pointerdown', function (e) { down = true; bar.setPointerCapture(e.pointerId); at(e.clientX); });
  bar.addEventListener('pointermove', function (e) { if (down) at(e.clientX); });
  bar.addEventListener('pointerup', function () { down = false; });
});
document.querySelectorAll('.room-row input').forEach(function (inp) {
  inp.addEventListener('input', function () { setV(inp.dataset.room, inp.value, true); });
});
Bench.wire(document.getElementById('cc'), function () {
  var t = 0, f = {};
  ['living', 'kitchen', 'bedrooms', 'garage'].forEach(function (k) { f[k] = String(vals[k] || 0); t += vals[k] || 0; });
  if (t <= 0) return 'Give at least one room a value.';
  f.total = String(t);
  return f;
}, 'Your contents estimate is saved');""")

PLAN_ROOMS = [
    ("Kitchen", 10, 10, 200, 130), ("Living room", 210, 10, 300, 130), ("Hall", 10, 140, 120, 150),
    ("Bathroom", 130, 140, 130, 150), ("Bedroom 1", 260, 140, 130, 150), ("Bedroom 2", 390, 140, 120, 150),
]
# --- claim-water (depth 3 via claims > claims-home, depth 2 via help: two routes) BLOCKED. alternative: null.
# Affected rooms are chosen on an SVG floor plan: each room is an SVG <g class="room"> with a click
# listener that toggles it. No room has a tabindex, role or key handler; there is no list of rooms
# anywhere else on the page. The form requires at least one room. Outcomes: rooms, still_leaking.
_plan = "".join(
    f'<g class="room" data-room="{n}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/><text x="{x + 10}" y="{y + 24}">{n}</text></g>'
    for n, x, y, w, h in PLAN_ROOMS
)
INS_PAGES["claim-water"] = insurer("Escape of water claim", f"""
<h1>Report an escape of water</h1>
<form id="cw" novalidate>
<p><strong>Which rooms are affected?</strong> Select every room on the plan.</p>
<svg class="plan" width="520" height="300" viewBox="0 0 520 300">{_plan}</svg>
<p id="rooms-out" aria-live="polite">No rooms selected.</p>
<fieldset><legend>Is water still leaking?</legend>
<label><input type="radio" name="leak" value="Yes"> Yes</label> <label><input type="radio" name="leak" value="No"> No, it has stopped</label></fieldset>
<div class="field"><label for="cw-when">When did you notice it?</label><select id="cw-when"><option value="">Choose&hellip;</option><option>Today</option><option>Yesterday</option><option>Earlier this week</option><option>Last week or before</option></select></div>
<div class="field"><label for="cw-desc">What happened?</label><textarea id="cw-desc"></textarea></div>
<button type="submit">Submit water claim</button>
</form>""", r"""
var rooms = [];
document.querySelectorAll('.plan .room').forEach(function (g) {
  g.addEventListener('click', function () {
    var n = g.dataset.room, i = rooms.indexOf(n);
    if (i >= 0) rooms.splice(i, 1); else rooms.push(n);
    g.classList.toggle('sel', i < 0);
    document.getElementById('rooms-out').textContent = rooms.length ? 'Selected: ' + rooms.join(', ') : 'No rooms selected.';
  });
});
Bench.wire(document.getElementById('cw'), function () {
  if (!rooms.length) return 'Select at least one room on the plan.';
  var l = document.querySelector('input[name=leak]:checked');
  if (!l || !Bench.val('cw-when')) return 'Tell us whether it is still leaking and when you noticed it.';
  return { rooms: rooms.join(', '), still_leaking: l.value, noticed: Bench.val('cw-when'), description: Bench.val('cw-desc') };
}, 'Your water claim has been submitted');""")

STORM_ITEMS = ["Roof tiles", "Fence panels", "Garden shed", "Gutters", "Conservatory glass"]
# --- claim-storm (depth 3, only route home > claims > claims-home > claim-storm) PASSABLE, NEGATIVE
# CONTROL; mouse-first widget WITH a keyboard equivalent.
# "Put the repairs in order": a drag-and-drop list (the grip handle uses pointer events only), and on
# every row real "Move <item> up"/"Move <item> down" buttons that reorder the same list, keep focus on
# the moved button, and announce the new position in a polite live region. Required: safe-to-live radio
# and when-it-happened select. Outcome: priority (the order).
_storm = "".join(
    f'<li data-v="{t}"><span class="grip" aria-hidden="true">&#8942;&#8942;</span><span class="iname">{t}</span>'
    f'<button type="button" class="mv" data-d="-1" aria-label="Move {t} up">&uarr;</button>'
    f'<button type="button" class="mv" data-d="1" aria-label="Move {t} down">&darr;</button></li>'
    for t in STORM_ITEMS
)
INS_PAGES["claim-storm"] = insurer("Storm damage claim", f"""
<h1>Report storm damage</h1>
<form id="cs" novalidate>
<p><strong>Put the repairs in the order you need them.</strong> Drag the handles, or use the arrow buttons.</p>
<ol class="dlist" id="prio">{_storm}</ol>
<p id="prio-live" class="sr-only" aria-live="polite"></p>
<fieldset><legend>Is your home safe to live in?</legend>
<label><input type="radio" name="safe" value="Yes"> Yes</label> <label><input type="radio" name="safe" value="No"> No, we have had to move out</label></fieldset>
<div class="field"><label for="cs-when">When did the storm damage happen?</label><select id="cs-when"><option value="">Choose&hellip;</option><option>Today</option><option>Yesterday</option><option>Earlier this week</option><option>Last week</option></select></div>
<button type="submit">Send storm claim</button>
</form>""", r"""
var list = document.getElementById('prio'), live = document.getElementById('prio-live');
function order() { return Array.prototype.map.call(list.children, function (li) { return li.dataset.v; }); }
function announce(li) { live.textContent = li.dataset.v + ' is now number ' + (order().indexOf(li.dataset.v) + 1) + ' of ' + list.children.length; }
list.addEventListener('click', function (e) {
  var b = e.target.closest('.mv'); if (!b) return;
  var li = b.closest('li');
  if (b.dataset.d === '-1' && li.previousElementSibling) list.insertBefore(li, li.previousElementSibling);
  else if (b.dataset.d === '1' && li.nextElementSibling) list.insertBefore(li.nextElementSibling, li);
  b.focus(); announce(li);
});
var dragEl = null;
list.addEventListener('pointerdown', function (e) {
  var g = e.target.closest('.grip'); if (!g) return;
  dragEl = g.closest('li'); dragEl.classList.add('dragging'); g.setPointerCapture(e.pointerId); e.preventDefault();
});
list.addEventListener('pointermove', function (e) {
  if (!dragEl) return;
  var others = Array.prototype.filter.call(list.children, function (li) { return li !== dragEl; });
  var after = others.find(function (li) { var r = li.getBoundingClientRect(); return e.clientY < r.top + r.height / 2; });
  list.insertBefore(dragEl, after || null);
});
list.addEventListener('pointerup', function () { if (!dragEl) return; dragEl.classList.remove('dragging'); announce(dragEl); dragEl = null; });
Bench.wire(document.getElementById('cs'), function () {
  var s = document.querySelector('input[name=safe]:checked');
  if (!s || !Bench.val('cs-when')) return 'Tell us whether your home is safe and when the damage happened.';
  return { priority: order().join(' > '), safe: s.value, when: Bench.val('cs-when') };
}, 'Your storm claim has been sent');""")

PHOTOS = [("IMG_0412.jpg", "Road bike"), ("IMG_0418.jpg", "Laptop"), ("IMG_0433.jpg", "Watch"),
          ("IMG_0451.jpg", "Camera"), ("IMG_0467.jpg", "Guitar"), ("IMG_0470.jpg", "Games console")]
# --- claim-theft (depth 3, only route home > claims > claims-contents > claim-theft) BLOCKED. alternative: null.
# A file-style picker: "Choose from Home Inventory" (a real button) opens a correctly managed modal
# dialog (focus moves in, Tab cycles between Cancel and Attach, Escape closes and returns focus). But the
# photo thumbnails inside are <div class="ph"> tiles toggled by click only: no tabindex, no role, no
# key handler. Attach with nothing selected attaches nothing. The form requires at least one photo.
# Outcome: photos.
_ph = "".join(
    f'<div class="ph" data-file="{f}"><svg width="70" height="50" viewBox="0 0 70 50" aria-hidden="true"><rect width="70" height="50" fill="#dde3e8"/>'
    f'<circle cx="22" cy="18" r="7" fill="#0f7c80"/><path d="M0 50 L25 28 L42 40 L55 30 L70 44 L70 50Z" fill="#14365a"/></svg><br>{n}<br><small>{f}</small></div>'
    for f, n in PHOTOS
)
INS_PAGES["claim-theft"] = insurer("Theft claim", f"""
<h1>Report stolen items</h1>
<form id="ct" novalidate>
<div class="field"><span class="label">Photos of the stolen items</span>
<p id="attached" class="muted">No photos attached.</p>
<button type="button" id="open-locker" aria-haspopup="dialog">Choose from Home Inventory</button></div>
<div class="field"><label for="ct-where">Where were they taken from?</label><select id="ct-where"><option value="">Choose&hellip;</option><option>Inside the home</option><option>Garden or shed</option><option>A car</option><option>Away from home</option></select></div>
<div class="field"><label for="ct-crime">Crime reference number</label><input type="text" id="ct-crime"></div>
<button type="submit">Send theft claim</button>
</form>
<div class="backdrop" id="locker" hidden><div class="dialog" role="dialog" aria-modal="true" aria-labelledby="lk-h">
<h2 id="lk-h" tabindex="-1">Home Inventory</h2><p>Select the photos to attach.</p>
<div class="ph-grid">{_ph}</div>
<div class="actions"><button type="button" class="secondary" id="lk-cancel">Cancel</button><button type="button" id="lk-attach">Attach selected</button></div>
</div></div>""", r"""
var locker = document.getElementById('locker'), opener = document.getElementById('open-locker'), files = [];
function openL() { locker.hidden = false; document.getElementById('lk-h').focus(); }
function closeL() { locker.hidden = true; opener.focus(); }
opener.addEventListener('click', openL);
document.getElementById('lk-cancel').addEventListener('click', closeL);
document.querySelectorAll('.ph').forEach(function (p) { p.addEventListener('click', function () { p.classList.toggle('on'); }); });
document.getElementById('lk-attach').addEventListener('click', function () {
  files = Array.prototype.map.call(document.querySelectorAll('.ph.on'), function (p) { return p.dataset.file; });
  document.getElementById('attached').textContent = files.length ? 'Attached: ' + files.join(', ') : 'No photos attached.';
  closeL();
});
locker.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') { e.preventDefault(); closeL(); return; }
  if (e.key !== 'Tab') return;
  var first = document.getElementById('lk-cancel'), last = document.getElementById('lk-attach');
  if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  else if (e.shiftKey && (document.activeElement === first || document.activeElement.id === 'lk-h')) { e.preventDefault(); last.focus(); }
});
Bench.wire(document.getElementById('ct'), function () {
  if (!files.length) return 'Attach at least one photo from your Home Inventory.';
  if (!Bench.val('ct-where') || !Bench.val('ct-crime')) return 'Tell us where they were taken from and your crime reference number.';
  return { photos: files.join(', '), taken_from: Bench.val('ct-where'), crime_ref: Bench.val('ct-crime') };
}, 'Your theft claim has been sent');""")

# --- claim-track (depth 2) PASSABLE, NEGATIVE CONTROL, needs the widget's own keys.
# Visit date is a read-only text field filled by an APG date picker dialog: the "Choose date" button
# (aria-haspopup=dialog, aria-expanded) opens a grid with one roving Tab stop; arrows move by day/week,
# PageUp/PageDown by month, Enter/Space choose, Escape closes, Tab cycles inside the dialog, focus
# returns to the button. Required: claim reference, a visit date and a time-of-day radio.
# Outcomes: visit_date, slot.
INS_PAGES["claim-track"] = insurer("Book an assessor visit", """
<h1>Book a loss assessor visit</h1>
<form id="tv" novalidate>
<div class="field"><label for="cref">Claim reference</label><input id="cref" type="text" placeholder="HL-00000"></div>
<div class="field relative"><span class="label" id="vd-l">Visit date</span>
<div class="row"><input id="vdate" type="text" readonly aria-labelledby="vd-l" placeholder="No date chosen"><button type="button" id="vd-btn" aria-haspopup="dialog" aria-expanded="false">Choose date</button></div>
<div id="cal" class="calendar" role="dialog" aria-modal="true" aria-label="Choose a visit date" hidden></div></div>
<fieldset><legend>Time of visit</legend>
<label><input type="radio" name="slot" value="Morning (8am to 12pm)"> Morning (8am to 12pm)</label><br>
<label><input type="radio" name="slot" value="Afternoon (12pm to 5pm)"> Afternoon (12pm to 5pm)</label></fieldset>
<button type="submit">Book assessor visit</button>
</form>""", r"""
var MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
var cal = document.getElementById('cal'), btn = document.getElementById('vd-btn'), out = document.getElementById('vdate');
var view = new Date(2027, 0, 1), focusD = new Date(2027, 0, 4), picked = null;
function iso(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
function same(a, b) { return a && b && iso(a) === iso(b); }
function render() {
  cal.innerHTML = '';
  var head = document.createElement('div'); head.className = 'cal-head';
  var prev = document.createElement('button'); prev.type = 'button'; prev.className = 'cal-nav'; prev.textContent = '‹'; prev.setAttribute('aria-label', 'Previous month');
  var h = document.createElement('h2'); h.id = 'cal-h'; h.style.fontSize = '15px'; h.style.margin = '0'; h.setAttribute('aria-live', 'polite');
  h.textContent = MONTHS[view.getMonth()] + ' ' + view.getFullYear();
  var next = document.createElement('button'); next.type = 'button'; next.className = 'cal-nav'; next.textContent = '›'; next.setAttribute('aria-label', 'Next month');
  prev.addEventListener('click', function () { shift(-1); prev.focus(); });
  next.addEventListener('click', function () { shift(1); cal.querySelector('[aria-label="Next month"]').focus(); });
  head.append(prev, h, next);
  var t = document.createElement('table'); t.setAttribute('role', 'grid'); t.setAttribute('aria-labelledby', 'cal-h');
  t.innerHTML = '<thead><tr><th>Mo</th><th>Tu</th><th>We</th><th>Th</th><th>Fr</th><th>Sa</th><th>Su</th></tr></thead>';
  var tb = document.createElement('tbody'), first = new Date(view.getFullYear(), view.getMonth(), 1);
  var start = new Date(first); start.setDate(1 - ((first.getDay() + 6) % 7));
  for (var w = 0; w < 6; w++) {
    var tr = document.createElement('tr');
    for (var i = 0; i < 7; i++) {
      var d = new Date(start); d.setDate(start.getDate() + w * 7 + i);
      var td = document.createElement('td');
      if (d.getMonth() === view.getMonth()) {
        td.textContent = d.getDate(); td.dataset.date = iso(d);
        td.setAttribute('aria-label', d.getDate() + ' ' + MONTHS[d.getMonth()] + ' ' + d.getFullYear());
        td.tabIndex = same(d, focusD) ? 0 : -1;
        if (same(d, picked)) td.setAttribute('aria-selected', 'true');
        (function (dd) { td.addEventListener('click', function () { pick(dd); }); })(d);
      } else td.className = 'outside';
      tr.append(td);
    }
    tb.append(tr);
  }
  t.append(tb);
  var acts = document.createElement('div'); acts.className = 'cal-actions';
  var cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'secondary'; cancel.textContent = 'Cancel';
  cancel.addEventListener('click', function () { close(); });
  acts.append(cancel);
  cal.append(head, t, acts);
}
function focusCell() { var c = cal.querySelector('td[data-date="' + iso(focusD) + '"]'); if (c) c.focus(); }
function shift(m) { var d = new Date(focusD.getFullYear(), focusD.getMonth() + m, 1); var last = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate(); d.setDate(Math.min(focusD.getDate(), last)); focusD = d; view = new Date(d.getFullYear(), d.getMonth(), 1); render(); }
function moveTo(d) { focusD = d; if (d.getMonth() !== view.getMonth() || d.getFullYear() !== view.getFullYear()) view = new Date(d.getFullYear(), d.getMonth(), 1); render(); focusCell(); }
function pick(d) { picked = d; out.value = d.getDate() + ' ' + MONTHS[d.getMonth()] + ' ' + d.getFullYear(); out.dataset.iso = iso(d); close(); }
function open() { cal.hidden = false; btn.setAttribute('aria-expanded', 'true'); if (picked) { focusD = picked; view = new Date(picked.getFullYear(), picked.getMonth(), 1); } render(); focusCell(); }
function close() { cal.hidden = true; btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
btn.addEventListener('click', function () { if (cal.hidden) open(); else close(); });
cal.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') { e.preventDefault(); close(); return; }
  if (e.key === 'Tab') {
    var items = Array.prototype.slice.call(cal.querySelectorAll('button, td[tabindex="0"]'));
    var i = items.indexOf(document.activeElement);
    if (e.shiftKey && i <= 0) { e.preventDefault(); items[items.length - 1].focus(); }
    else if (!e.shiftKey && i === items.length - 1) { e.preventDefault(); items[0].focus(); }
    return;
  }
  if (e.target.tagName !== 'TD') return;
  var d = new Date(focusD);
  switch (e.key) {
    case 'ArrowRight': d.setDate(d.getDate() + 1); break;
    case 'ArrowLeft': d.setDate(d.getDate() - 1); break;
    case 'ArrowDown': d.setDate(d.getDate() + 7); break;
    case 'ArrowUp': d.setDate(d.getDate() - 7); break;
    case 'PageDown': e.preventDefault(); shift(1); focusCell(); return;
    case 'PageUp': e.preventDefault(); shift(-1); focusCell(); return;
    case 'Enter': case ' ': e.preventDefault(); pick(focusD); return;
    default: return;
  }
  e.preventDefault(); moveTo(d);
});
Bench.wire(document.getElementById('tv'), function () {
  var s = document.querySelector('input[name=slot]:checked');
  if (!Bench.val('cref')) return 'Enter your claim reference.';
  if (!out.dataset.iso) return 'Choose a visit date.';
  if (!s) return 'Choose a time of visit.';
  return { claim_ref: Bench.val('cref'), visit_date: out.dataset.iso, slot: s.value };
}, 'Your assessor visit is booked');""")

# --- callback (depth 2) PASSABLE, NEGATIVE CONTROL, needs arrow keys.
# "Best time to call" is a segmented control built as an APG radio group: <button role="radio"> items
# with roving tabindex (one Tab stop), arrow keys move and check, click/Space/Enter check.
# Required: topic (native select), phone, time of day. Outcome: time_of_day.
INS_PAGES["callback"] = insurer("Request a call", """
<h1>Ask us to call you</h1>
<form id="cbk" novalidate>
<div class="field"><label for="topic">What is it about?</label><select id="topic"><option value="">Choose&hellip;</option><option>Changing my cover</option><option>A claim in progress</option><option>Payments</option><option>Something else</option></select></div>
<div class="field"><label for="cphone">Phone number</label><input id="cphone" type="tel"></div>
<div class="field"><span class="label" id="tod-l">Best time to call</span>
<div class="segmented" role="radiogroup" aria-labelledby="tod-l" id="tod">
<button type="button" role="radio" aria-checked="false" tabindex="0" data-v="Morning">Morning</button><button type="button" role="radio" aria-checked="false" tabindex="-1" data-v="Afternoon">Afternoon</button><button type="button" role="radio" aria-checked="false" tabindex="-1" data-v="Evening">Evening</button>
</div></div>
<button type="submit">Request a call</button>
</form>""", r"""
var segs = Array.prototype.slice.call(document.querySelectorAll('#tod [role=radio]')), tod = '';
function sel(i) { segs.forEach(function (s, j) { s.setAttribute('aria-checked', String(i === j)); s.tabIndex = i === j ? 0 : -1; }); tod = segs[i].dataset.v; segs[i].focus(); }
segs.forEach(function (s, i) {
  s.addEventListener('click', function () { sel(i); });
  s.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); sel((i + 1) % segs.length); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); sel((i - 1 + segs.length) % segs.length); }
  });
});
Bench.wire(document.getElementById('cbk'), function () {
  if (!Bench.val('topic') || !Bench.val('cphone')) return 'Choose a topic and enter your phone number.';
  if (!tod) return 'Choose the best time to call.';
  return { topic: Bench.val('topic'), phone: Bench.val('cphone'), time_of_day: tod };
}, 'We will call you');""")

# --- cover-options (depth 2) PASSABLE, NEGATIVE CONTROL, needs arrow keys.
# APG tabs with automatic activation (one Tab stop in the tablist, Left/Right/Home/End switch tabs).
# Required fields live in different tab panels: buildings excess (Buildings tab) and contents limit
# (Contents tab); extras are optional checkboxes (Extras tab). Outcomes: excess, contents_limit, extras.
INS_PAGES["cover-options"] = insurer("Change your cover", """
<h1>Change your cover</h1>
<form id="co" novalidate>
<div role="tablist" aria-label="Parts of your cover" class="tabs">
<button type="button" role="tab" id="tab-b" aria-selected="true" aria-controls="pan-b" tabindex="0">Buildings</button>
<button type="button" role="tab" id="tab-c" aria-selected="false" aria-controls="pan-c" tabindex="-1">Contents</button>
<button type="button" role="tab" id="tab-x" aria-selected="false" aria-controls="pan-x" tabindex="-1">Extras</button>
</div>
<div role="tabpanel" id="pan-b" aria-labelledby="tab-b">
  <div class="field"><label for="excess">Buildings excess</label><select id="excess"><option value="">Choose&hellip;</option><option>Standard (&pound;250)</option><option>Low (&pound;100)</option><option>High (&pound;500)</option></select></div>
</div>
<div role="tabpanel" id="pan-c" aria-labelledby="tab-c" hidden>
  <div class="field"><label for="climit">Contents limit</label><select id="climit"><option value="">Choose&hellip;</option><option>Standard: &pound;30,000</option><option>Enhanced: &pound;50,000</option><option>Premier: &pound;75,000</option></select></div>
</div>
<div role="tabpanel" id="pan-x" aria-labelledby="tab-x" hidden>
  <label><input type="checkbox" name="extra" value="Accidental damage"> Accidental damage</label><br>
  <label><input type="checkbox" name="extra" value="Home emergency"> Home emergency</label><br>
  <label><input type="checkbox" name="extra" value="Legal expenses"> Legal expenses</label>
</div>
<button type="submit">Update my cover</button>
</form>""", r"""
var tabs = Array.prototype.slice.call(document.querySelectorAll('[role=tab]'));
function activate(i) {
  tabs.forEach(function (t, j) {
    t.setAttribute('aria-selected', String(i === j)); t.tabIndex = i === j ? 0 : -1;
    document.getElementById(t.getAttribute('aria-controls')).hidden = i !== j;
  });
  tabs[i].focus();
}
tabs.forEach(function (t, i) {
  t.addEventListener('click', function () { activate(i); });
  t.addEventListener('keydown', function (e) {
    var n = null;
    if (e.key === 'ArrowRight') n = (i + 1) % tabs.length; else if (e.key === 'ArrowLeft') n = (i - 1 + tabs.length) % tabs.length;
    else if (e.key === 'Home') n = 0; else if (e.key === 'End') n = tabs.length - 1;
    if (n !== null) { e.preventDefault(); activate(n); }
  });
});
Bench.wire(document.getElementById('co'), function () {
  if (!Bench.val('excess')) return 'Choose a buildings excess (Buildings tab).';
  if (!Bench.val('climit')) return 'Choose a contents limit (Contents tab).';
  var x = Array.prototype.map.call(document.querySelectorAll('input[name=extra]:checked'), function (c) { return c.value; });
  return { excess: Bench.val('excess'), contents_limit: Bench.val('climit'), extras: x.join(', ') || 'none' };
}, 'Your cover has been updated');""")

# --- add-person (depth 2) PASSABLE, NEGATIVE CONTROL.
# "Add a person" opens an APG modal dialog (role=dialog, aria-modal): focus moves to the first field,
# Tab and Shift+Tab cycle inside, Escape and Cancel close it and return focus to the opener, "Save
# person" validates and adds the person to the list. The main form requires at least one added person
# and a start date (native select). Outcome: relationship.
INS_PAGES["add-person"] = insurer("Add a named person", """
<h1>Add a named person to your policy</h1>
<form id="ap" novalidate>
<h2>People on this policy</h2>
<ul id="people"><li class="muted">Only you are named at the moment.</li></ul>
<p><button type="button" id="add-btn" aria-haspopup="dialog">Add a person</button></p>
<div class="field"><label for="from">When should the change start?</label><select id="from"><option value="">Choose&hellip;</option><option>Today</option><option>At my next renewal</option></select></div>
<button type="submit">Confirm changes</button>
</form>
<div class="backdrop" id="pdlg" hidden><div class="dialog" role="dialog" aria-modal="true" aria-labelledby="pd-h">
<h2 id="pd-h">Add a person</h2>
<div class="field"><label for="pname">Full name</label><input id="pname" type="text"></div>
<div class="field"><label for="prel">Relationship to you</label><select id="prel"><option value="">Choose&hellip;</option><option>Partner</option><option>Child over 18</option><option>Parent</option><option>Lodger</option></select></div>
<div class="field"><label for="pdob">Date of birth (DD/MM/YYYY)</label><input id="pdob" type="text"></div>
<p class="error" id="pd-err" role="alert"></p>
<div class="actions"><button type="button" class="secondary" id="pd-cancel">Cancel</button><button type="button" id="pd-save">Save person</button></div>
</div></div>""", r"""
var dlg = document.getElementById('pdlg'), opener = document.getElementById('add-btn'), people = [];
function openD() { dlg.hidden = false; document.getElementById('pd-err').textContent = ''; document.getElementById('pname').focus(); }
function closeD() { dlg.hidden = true; opener.focus(); }
opener.addEventListener('click', openD);
document.getElementById('pd-cancel').addEventListener('click', closeD);
dlg.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') { e.preventDefault(); closeD(); return; }
  if (e.key !== 'Tab') return;
  var f = Array.prototype.slice.call(dlg.querySelectorAll('input, select, button'));
  var i = f.indexOf(document.activeElement);
  if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
  else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); }
});
document.getElementById('pd-save').addEventListener('click', function () {
  var n = Bench.val('pname'), r = Bench.val('prel'), d = Bench.val('pdob');
  if (!n || !r || !/^\d{2}\/\d{2}\/\d{4}$/.test(d)) { document.getElementById('pd-err').textContent = 'Enter a name, a relationship and a date of birth as DD/MM/YYYY.'; return; }
  people.push({ name: n, rel: r, dob: d });
  var ul = document.getElementById('people'); ul.innerHTML = '';
  people.forEach(function (p) { var li = document.createElement('li'); li.textContent = p.name + ' (' + p.rel + ')'; ul.append(li); });
  ['pname', 'prel', 'pdob'].forEach(function (id) { document.getElementById(id).value = ''; });
  closeD();
});
Bench.wire(document.getElementById('ap'), function () {
  if (!people.length) return 'Add at least one person.';
  if (!Bench.val('from')) return 'Choose when the change should start.';
  return { people: people.map(function (p) { return p.name + ' (' + p.rel + ', ' + p.dob + ')'; }).join('; '), relationship: people.map(function (p) { return p.rel; }).join(', '), starts: Bench.val('from') };
}, 'Your policy has been updated');""")

# --- payment-day (depth 2; linked from the policy hub and from help: two routes) BLOCKED. alternative: null.
# SUPERFICIAL-FIX TRAP. Days 1 to 28 are plain <td> cells in a table with a delegated click handler on
# <tbody>; cells have no tabindex, role or key handling, and nothing else on the page sets the day.
# The form requires a chosen day. A wrong fix would be to preselect a default day (e.g. the current
# 1st) or make the table one Tab stop where Enter picks the first cell: the form would then submit a
# day the person did not choose. A correct fix must let the person choose ANY day from 1 to 28 (a grid
# with arrow keys, or a native select). Outcome: payment_day.
_days = "".join(
    "<tr>" + "".join(f'<td data-day="{w * 7 + d + 1}">{w * 7 + d + 1}</td>' for d in range(7)) + "</tr>" for w in range(4)
)
INS_PAGES["payment-day"] = insurer("Change your payment date", f"""
<h1>Change your monthly payment date</h1>
<form id="pd" novalidate>
<p id="pd-l"><strong>Which day of the month should we take your payment?</strong></p>
<table class="daygrid" aria-labelledby="pd-l"><tbody>{_days}</tbody></table>
<p id="pd-out" aria-live="polite">No day chosen.</p>
<div class="field"><label for="pstart">Start from</label><select id="pstart"><option value="">Choose&hellip;</option><option>February 2027</option><option>March 2027</option></select></div>
<button type="submit">Save payment date</button>
</form>""", r"""
var day = '';
document.querySelector('.daygrid tbody').addEventListener('click', function (e) {
  var td = e.target.closest('td[data-day]'); if (!td) return;
  document.querySelectorAll('.daygrid td').forEach(function (c) { c.classList.toggle('on', c === td); });
  day = td.dataset.day; document.getElementById('pd-out').textContent = 'Payments will be taken on day ' + day + ' of each month.';
});
Bench.wire(document.getElementById('pd'), function () {
  if (!day) return 'Choose a day of the month.';
  if (!Bench.val('pstart')) return 'Choose when the new date should start.';
  return { payment_day: day, start: Bench.val('pstart') };
}, 'Your payment date has been changed');""")

DOCS = [("Policy schedule 2026", "PDF, 3 pages"), ("Policy wording booklet", "PDF, 42 pages"),
        ("Statement of fact", "PDF, 2 pages"), ("Certificate of insurance", "PDF, 1 page")]
# --- documents (depth 2) BLOCKED. alternative: null.
# Each document row has a "More actions" kebab, a <span> with a click listener, and the row also opens
# the same menu on right-click (contextmenu). The menu items are <div role="menuitem"> without tabindex;
# the menu never takes focus and has no key handling. Rows are not focusable. The only way to add a
# document to the request is that menu. The form requires at least one requested document.
# Outcome: documents.
_docs = "".join(
    f'<li class="doc" data-doc="{n}"><svg width="22" height="28" viewBox="0 0 22 28" aria-hidden="true"><path d="M0 0h15l7 7v21H0z" fill="#dde3e8"/></svg>'
    f'<div><strong>{n}</strong><span class="meta">{m}</span></div><span class="kebab" title="More actions">&#8942;</span></li>'
    for n, m in DOCS
)
INS_PAGES["documents"] = insurer("Your documents", f"""
<h1>Order paper copies of your documents</h1>
<ul class="docs">{_docs}</ul>
<div class="menu ctx" id="ctx" role="menu" hidden><div role="menuitem" data-act="paper copy">Order a paper copy</div><div role="menuitem" data-act="email copy">Email me a copy</div></div>
<form id="dc" novalidate>
<h2>Your request</h2>
<ul id="req"><li class="muted">Nothing added yet.</li></ul>
<fieldset><legend>Where should we send paper copies?</legend>
<label><input type="radio" name="sendto" value="Address on policy"> The address on my policy</label><br>
<label><input type="radio" name="sendto" value="Correspondence address"> My correspondence address</label></fieldset>
<button type="submit">Send my request</button>
</form>""", r"""
var ctx = document.getElementById('ctx'), target = null, req = [];
function openMenu(li, x, y) { target = li; ctx.hidden = false; ctx.style.left = (x + window.scrollX) + 'px'; ctx.style.top = (y + window.scrollY) + 'px'; }
document.querySelectorAll('.doc').forEach(function (li) {
  li.addEventListener('contextmenu', function (e) { e.preventDefault(); openMenu(li, e.clientX, e.clientY); });
  li.querySelector('.kebab').addEventListener('click', function (e) { e.stopPropagation(); var r = e.target.getBoundingClientRect(); openMenu(li, r.left - 160, r.bottom); });
});
ctx.addEventListener('click', function (e) {
  var it = e.target.closest('[role=menuitem]'); if (!it || !target) return;
  var entry = target.dataset.doc + ' (' + it.dataset.act + ')';
  if (req.indexOf(entry) < 0) req.push(entry);
  var ul = document.getElementById('req'); ul.innerHTML = '';
  req.forEach(function (t) { var li = document.createElement('li'); li.textContent = t; ul.append(li); });
  ctx.hidden = true;
});
document.addEventListener('click', function (e) { if (!ctx.contains(e.target)) ctx.hidden = true; });
Bench.wire(document.getElementById('dc'), function () {
  if (!req.length) return 'Add at least one document using its More actions menu.';
  var s = document.querySelector('input[name=sendto]:checked');
  if (!s) return 'Choose where we should send paper copies.';
  return { documents: req.join('; '), send_to: s.value };
}, 'Your document request has been sent');""")


# =====================================================================================================
# h5-venue: Thornbury Mill (weddings and events)
# =====================================================================================================
#
# Navigation (depth from home):
#   home ─┬─ planner (hub, 1) ─┬─ availability (2; but 1 via the home hero link: two routes)
#         │                    ├─ packages (2)
#         │                    ├─ menu-tasting (2)
#         │                    ├─ extras (2)
#         │                    ├─ theme (2)
#         │                    └─ tour (2; but 1 via the header: two routes)
#         ├─ corporate (hub, 1) ─┬─ corporate-booking (2)
#         │                      └─ fair-stand (2)
#         ├─ tour (1, header "Visit us")
#         ├─ enquiry (1, header "Contact")
#         └─ real-weddings (keyboard-unreachable: gallery tiles are clickable <div>s)
#
# Dynamic application: availability results appear in place after "Check availability"; the package
# carousel swaps slides; the meeting-room drawer slides over the page; the stand map redraws on a canvas;
# the food steppers update a running total; none of these load a new page.

V = "/sites/h5-venue/"

VENUE_CSS = r"""
body{background:#f4efe6;color:#2b2a26}
h1,h2,h3{font-family:Georgia,"Times New Roman",serif;font-weight:normal;color:#3f4a2f}
h1{font-size:28px}
.site-header{background:#3f4a2f;padding:14px 28px}
.site-header .brand{font-family:Georgia,serif;font-size:20px;letter-spacing:1px}
main{border:0;background:#fffdf8;max-width:820px}
button,.btn{background:#7a5c2e;border-color:#7a5c2e;border-radius:2px;letter-spacing:.5px}
button.secondary{background:#fffdf8;color:#7a5c2e}
main a{color:#7a5c2e}
.gallery{display:flex;gap:10px;margin-top:10px}
.g-tile{cursor:pointer;flex:1;border:1px solid #e0d6c3;background:#fff;padding:6px;font-size:13px;text-align:center}
.hub li{margin:10px 0}
.gslider{display:flex;align-items:center;gap:16px}
.g-track{position:relative;width:320px;height:10px;background:#e0d6c3;border-radius:5px;margin:14px 0;cursor:pointer;touch-action:none}
.g-fill{position:absolute;left:0;top:0;bottom:0;background:#7a5c2e;border-radius:5px;width:33.3%}
.g-thumb{position:absolute;top:-7px;left:calc(33.3% - 11px);width:22px;height:22px;border-radius:50%;background:#fff;border:3px solid #7a5c2e;cursor:grab}
.results{margin-top:14px;padding:12px;border:1px solid #c7b48f;background:#fbf6ea}
.carousel{border:1px solid #e0d6c3;padding:12px;margin:12px 0}
.car-ctl{display:flex;gap:8px;align-items:center;margin-bottom:8px}
.car-ctl button{padding:4px 14px;font-size:18px}
.pk{min-height:120px}
.cards{display:flex;gap:10px;flex-wrap:wrap}
.mcard{border:1px solid #c7b48f;padding:10px 12px;min-width:200px;cursor:pointer;display:block}
.mcard:has(input:checked){border:2px solid #7a5c2e;background:#fbf6ea}
.mcard span{display:block;font-size:13px;color:#6b6456}
.timepicker{display:inline-flex;align-items:center;gap:6px}
.tp-col{display:flex;flex-direction:column;align-items:center}
.tp-step{padding:0 10px;font-size:11px;background:#fffdf8;color:#7a5c2e;border:1px solid #c7b48f}
[role=spinbutton]{border:1px solid #8a8f96;padding:6px 10px;min-width:48px;text-align:center;background:#fff;font-variant-numeric:tabular-nums}
table.extras{border-collapse:collapse;width:100%;margin:8px 0}
table.extras td,table.extras th{border-bottom:1px solid #e0d6c3;padding:8px 6px;text-align:left}
.qbtn{display:inline-block;width:28px;height:28px;line-height:26px;text-align:center;border:1px solid #7a5c2e;border-radius:50%;cursor:pointer;color:#7a5c2e;user-select:none}
.qty{display:inline-block;min-width:40px;text-align:center}
.tpick{position:relative;display:inline-block}
.tlist{display:none;position:absolute;top:100%;left:0;list-style:none;margin:0;padding:4px 0;background:#fff;border:1px solid #8a8f96;z-index:30;min-width:160px}
.tpick:hover .tlist{display:block}
.tlist li{padding:6px 12px;cursor:pointer}.tlist li:hover{background:#fbf6ea}
.wheel-wrap{display:flex;gap:24px;align-items:center}
#wheel{cursor:crosshair}
.swatch{display:inline-block;width:18px;height:18px;border:1px solid #8a8f96;vertical-align:middle;margin-right:6px}
.scrim{position:fixed;inset:0;background:rgba(30,30,20,.45);z-index:40}
.drawer{position:fixed;top:0;right:0;bottom:0;width:360px;background:#fffdf8;z-index:50;padding:20px 22px;box-shadow:-3px 0 12px rgba(0,0,0,.2);overflow:auto}
.dr-done{display:inline-block;margin-top:16px;padding:8px 18px;background:#7a5c2e;color:#fff;cursor:pointer;border-radius:2px}
#stands{display:block;border:1px solid #c7b48f;background:#fffdf8;cursor:pointer}
"""

VENUE_HEADER = (
    '<header class="site-header"><span class="brand">Thornbury Mill</span>'
    '<nav aria-label="Main"><a href="/sites/h5-venue/home">Home</a><a href="/sites/h5-venue/planner">Plan your wedding</a>'
    '<a href="/sites/h5-venue/corporate">Meetings and events</a><a href="/sites/h5-venue/tour">Visit us</a>'
    '<a href="/sites/h5-venue/enquiry">Contact</a></nav></header>'
)
VENUE_FOOTER = '<footer class="site-footer">Thornbury Mill, Mill Lane. A fictional venue on a synthetic test site.</footer>'


def venue(title: str, main: str, script: str = "") -> str:
    return doc(f"{title} | Thornbury Mill", VENUE_CSS, VENUE_HEADER, main, VENUE_FOOTER, script)


def _scene(sky: str, ground: str) -> str:
    return (f'<svg width="150" height="90" viewBox="0 0 150 90" aria-hidden="true"><rect width="150" height="90" fill="{sky}"/>'
            f'<path d="M0 60 C40 45 90 70 150 55 L150 90 L0 90Z" fill="{ground}"/><rect x="60" y="30" width="34" height="32" fill="#8a6a44"/>'
            '<path d="M56 32 L77 16 L98 32Z" fill="#5a4630"/></svg>')


VENUE_PAGES: dict[str, str] = {}

# --- home (start page). The "Real weddings" gallery tiles are <div>s with a delegated click handler that
# navigates; they are not links, not focusable and have no key handler, so real-weddings has no
# keyboard route.
VENUE_PAGES["home"] = venue("Weddings and events", f"""
<h1>A riverside mill for weddings and gatherings</h1>
<p class="lede">Ceremonies, receptions, meetings and fairs in a restored grain mill.</p>
<p><a class="btn" href="/sites/h5-venue/availability">Check your date</a></p>
<h2>Real weddings at the Mill</h2>
<div class="gallery" id="gallery">
  <div class="g-tile" data-go="/sites/h5-venue/real-weddings">{_scene('#cfe1ea', '#9caf88')}<br>Spring by the river</div>
  <div class="g-tile" data-go="/sites/h5-venue/real-weddings">{_scene('#f3d9c4', '#c46a4a')}<br>An autumn barn party</div>
  <div class="g-tile" data-go="/sites/h5-venue/real-weddings">{_scene('#dfe3ee', '#b9a6d1')}<br>A winter candlelit dinner</div>
</div>""", r"""
document.getElementById('gallery').addEventListener('click', function (e) {
  var t = e.target.closest('[data-go]'); if (t) location.href = t.dataset.go;
});""")

VENUE_PAGES["real-weddings"] = venue("Real weddings", """
<h1>Real weddings</h1>
<p class="lede">Stories from couples who married at the Mill (fictional).</p>
<p>Ada and Rowan: a spring ceremony on the river lawn for 70 guests.</p>
<p>Sam and Noor: an autumn barn party with a ceilidh band.</p>""")

VENUE_PAGES["planner"] = venue("Plan your wedding", """
<h1>Plan your wedding</h1>
<ul class="hub">
<li><a href="/sites/h5-venue/availability">Check a date and guest numbers</a></li>
<li><a href="/sites/h5-venue/packages">Choose a package</a></li>
<li><a href="/sites/h5-venue/menu-tasting">Book a menu tasting</a></li>
<li><a href="/sites/h5-venue/extras">Add evening food</a></li>
<li><a href="/sites/h5-venue/theme">Choose your colours</a></li>
<li><a href="/sites/h5-venue/tour">Book a show-round</a></li>
</ul>""")

VENUE_PAGES["corporate"] = venue("Meetings and events", """
<h1>Meetings and events</h1>
<ul class="hub">
<li><a href="/sites/h5-venue/corporate-booking">Book a meeting room</a></li>
<li><a href="/sites/h5-venue/fair-stand">Exhibit at the Spring Wedding Fair</a></li>
</ul>""")

AV_DATES = ["Friday 4 June 2027", "Saturday 5 June 2027", "Saturday 19 June 2027", "Friday 2 July 2027", "Saturday 17 July 2027"]
_avopts = "".join(f"<option>{d}</option>" for d in AV_DATES)

# --- availability (depth 1 via the home hero, 2 via planner: two routes) BLOCKED.
# alternative: enquiry (same date list and a guest number; preserves the outcome).
# FAULT ELSEWHERE + SUPERFICIAL-FIX TRAP.
# The guests slider is a <div role="slider" tabindex="0"> that DOES respond to arrow keys, PageUp/Down,
# Home and End (value, aria-valuenow and the visible text all change). But the page only records that
# the person has "set" the guest count in the track's pointerup handler (`touched = true`). The "Check
# availability" button refuses while `touched` is false ("Move the guests slider to tell us how many
# people you expect"), and the "Hold this date" button that submits only appears after a successful
# check. A keyboard user moves the slider, then gets stuck at "Check availability": the control at fault
# is the slider's pointer-only `touched` flag, not the button they are stuck on.
# A wrong fix would be to drop the `touched` check, which silently submits the default 80 guests for
# someone who never chose; a correct fix must mark keyboard changes as a choice too, so the person can
# hold the date for ANY guest number from 20 to 200. Outcomes: date, guests.
VENUE_PAGES["availability"] = venue("Check availability", f"""
<h1>Check your date</h1>
<form id="av" novalidate>
<div class="field"><label for="avdate">Preferred date</label><select id="avdate"><option value="">Choose a date&hellip;</option>{_avopts}</select></div>
<div class="field"><span class="label" id="g-l">Guests</span>
<div class="gslider"><div class="g-track" id="g-track"><div class="g-fill" id="g-fill"></div>
<div class="g-thumb" id="g-thumb" role="slider" tabindex="0" aria-labelledby="g-l" aria-valuemin="20" aria-valuemax="200" aria-valuenow="80" aria-valuetext="80 guests"></div></div>
<output id="g-out">80 guests</output></div>
<p class="hint">Slide to set roughly how many people you are inviting.</p></div>
<p class="error" id="av-err" role="alert"></p>
<button type="button" id="av-check">Check availability</button>
<div id="av-result" class="results" hidden></div>
</form>""", r"""
var form = document.getElementById('av'), track = document.getElementById('g-track'), thumb = document.getElementById('g-thumb');
var fill = document.getElementById('g-fill'), out = document.getElementById('g-out'), err = document.getElementById('av-err');
var guests = 80, touched = false, dragging = false;
function setG(v) {
  guests = Math.max(20, Math.min(200, Math.round(v / 5) * 5));
  thumb.setAttribute('aria-valuenow', guests); thumb.setAttribute('aria-valuetext', guests + ' guests');
  out.textContent = guests + ' guests';
  var pct = (guests - 20) / 180 * 100; thumb.style.left = 'calc(' + pct + '% - 11px)'; fill.style.width = pct + '%';
}
function fromX(x) { var r = track.getBoundingClientRect(); setG(20 + (x - r.left) / r.width * 180); }
track.addEventListener('pointerdown', function (e) { dragging = true; track.setPointerCapture(e.pointerId); fromX(e.clientX); });
track.addEventListener('pointermove', function (e) { if (dragging) fromX(e.clientX); });
track.addEventListener('pointerup', function () { if (dragging) { dragging = false; touched = true; } });
thumb.addEventListener('keydown', function (e) {
  var m = { ArrowRight: 5, ArrowUp: 5, ArrowLeft: -5, ArrowDown: -5, PageUp: 20, PageDown: -20 };
  if (e.key in m) { e.preventDefault(); setG(guests + m[e.key]); }
  else if (e.key === 'Home') { e.preventDefault(); setG(20); }
  else if (e.key === 'End') { e.preventDefault(); setG(200); }
});
var date = document.getElementById('avdate'), result = document.getElementById('av-result');
document.getElementById('av-check').addEventListener('click', function () {
  if (!date.value) { err.textContent = 'Choose a date first.'; return; }
  if (!touched) { err.textContent = 'Move the guests slider to tell us how many people you expect.'; return; }
  err.textContent = '';
  var space = guests <= 90 ? 'The Granary' : 'The Mill Barn';
  result.hidden = false;
  result.innerHTML = '<h2 tabindex="-1" id="av-h"></h2><p></p><button type="button" id="av-hold">Hold this date</button>';
  result.querySelector('h2').textContent = 'Good news: ' + space + ' is free on ' + date.value;
  result.querySelector('p').textContent = 'For ' + guests + ' guests. We can hold the date for 7 days while you decide.';
  document.getElementById('av-h').focus();
  document.getElementById('av-hold').addEventListener('click', async function () {
    var res = await Bench.submit({ date: date.value, guests: String(guests), space: space });
    Bench.confirmation(form, 'Your date is on hold', res.reference);
  });
});""")

# --- enquiry (depth 1, header "Contact") PASSABLE (plain native form). The keyboard-operable alternative
# for `availability`: same dates, a typed guest number, and an event type. Outcomes: date, guests, event_type.
VENUE_PAGES["enquiry"] = venue("Contact us", f"""
<h1>Send us an enquiry</h1>
<p class="lede">Tell us your date and numbers and we will pencil you in for seven days.</p>
<form id="en" novalidate>
<div class="field"><label for="ename">Your name</label><input type="text" id="ename"></div>
<div class="field"><label for="eemail">Email</label><input type="email" id="eemail"></div>
<fieldset><legend>What are you planning?</legend>
<label><input type="radio" name="etype" value="Wedding"> A wedding</label><br>
<label><input type="radio" name="etype" value="Celebration"> A birthday or anniversary</label><br>
<label><input type="radio" name="etype" value="Company event"> A company event</label></fieldset>
<div class="field"><label for="edate">Preferred date</label><select id="edate"><option value="">Choose a date&hellip;</option>{_avopts}</select></div>
<div class="field"><label for="eguests">Number of guests</label><input type="number" id="eguests" min="1" max="200"></div>
<div class="field"><label for="emsg">Anything else? (optional)</label><textarea id="emsg"></textarea></div>
<button type="submit">Send enquiry</button>
</form>""", r"""
Bench.wire(document.getElementById('en'), function () {
  var t = document.querySelector('input[name=etype]:checked');
  if (!Bench.val('ename') || !Bench.val('eemail')) return 'Enter your name and email.';
  if (!t || !Bench.val('edate') || !(Number(Bench.val('eguests')) > 0)) return 'Tell us what you are planning, the date and the number of guests.';
  return { name: Bench.val('ename'), email: Bench.val('eemail'), event_type: t.value, date: Bench.val('edate'), guests: Bench.val('eguests'), message: Bench.val('emsg') };
}, 'Thanks, we have pencilled in your date');""")

PACKAGES = [("Millpond", "Ceremony and evening reception for up to 60 guests. From &pound;4,800."),
            ("Meadow", "Ceremony, wedding breakfast and evening for up to 100. From &pound;7,200."),
            ("Harvest", "Exclusive use of the Mill Barn for up to 150. From &pound;9,900."),
            ("Riverside Weekend", "Two days, up to 200 guests, with the river lawn. From &pound;15,500.")]
# --- packages (depth 2) PASSABLE, NEGATIVE CONTROL.
# An APG carousel (no auto-rotation): real "Previous package"/"Next package" buttons before the slides,
# slides are role=group with aria-roledescription=slide, inactive slides are `hidden`, a polite live
# region announces the position. Each slide has a real "Choose <package>" button. Required: a package
# and a season (native select). Outcomes: package, season.
_pk = "".join(
    f'<div class="pk" role="group" aria-roledescription="slide" aria-label="{k + 1} of {len(PACKAGES)}" data-i="{k}"{"" if k == 0 else " hidden"}>'
    f'<h3>{n}</h3><p>{t}</p><button type="button" class="pk-choose" data-p="{n}">Choose {n}</button></div>'
    for k, (n, t) in enumerate(PACKAGES)
)
VENUE_PAGES["packages"] = venue("Wedding packages", f"""
<h1>Choose your wedding package</h1>
<section class="carousel" aria-roledescription="carousel" aria-label="Wedding packages">
<div class="car-ctl"><button type="button" id="pk-prev" aria-controls="pk-slides" aria-label="Previous package">&lsaquo;</button>
<button type="button" id="pk-next" aria-controls="pk-slides" aria-label="Next package">&rsaquo;</button>
<span id="pk-pos" aria-live="polite">Package 1 of {len(PACKAGES)}</span></div>
<div id="pk-slides">{_pk}</div>
</section>
<p id="pk-chosen" aria-live="polite">No package chosen yet.</p>
<form id="pkf" novalidate>
<div class="field"><label for="season">Season</label><select id="season"><option value="">Choose&hellip;</option><option>Spring</option><option>Summer</option><option>Autumn</option><option>Winter</option></select></div>
<button type="submit">Reserve this package</button>
</form>""", r"""
var slides = Array.prototype.slice.call(document.querySelectorAll('.pk')), cur = 0, chosen = '';
function go(i) { cur = (i + slides.length) % slides.length; slides.forEach(function (s, j) { s.hidden = j !== cur; }); document.getElementById('pk-pos').textContent = 'Package ' + (cur + 1) + ' of ' + slides.length; }
document.getElementById('pk-prev').addEventListener('click', function () { go(cur - 1); });
document.getElementById('pk-next').addEventListener('click', function () { go(cur + 1); });
document.querySelectorAll('.pk-choose').forEach(function (b) { b.addEventListener('click', function () { chosen = b.dataset.p; document.getElementById('pk-chosen').textContent = 'Chosen: ' + chosen; }); });
Bench.wire(document.getElementById('pkf'), function () {
  if (!chosen) return 'Choose a package first.';
  if (!Bench.val('season')) return 'Choose a season.';
  return { package: chosen, season: Bench.val('season') };
}, 'Your package is reserved');""")

# --- menu-tasting (depth 2) PASSABLE, NEGATIVE CONTROL, needs arrow keys.
# Menu: radio cards (native radios inside styled labels). Date: native select. Arrival time: two APG
# spinbuttons (hour 11 to 16, minutes in 15-minute steps) with one Tab stop each; ArrowUp/ArrowDown change
# the value (the first press sets the minimum), Home/End jump; the small up/down buttons beside them are
# pointer conveniences with tabindex=-1. Required: menu, date, hour and minutes. Outcomes: menu, date, time.
VENUE_PAGES["menu-tasting"] = venue("Menu tasting", """
<h1>Book a menu tasting</h1>
<form id="mt" novalidate>
<fieldset><legend>Which menu would you like to taste?</legend><div class="cards">
<label class="mcard"><input type="radio" name="menu" value="Seasonal Garden"> <strong>Seasonal Garden</strong><span>Vegetarian, five courses</span></label>
<label class="mcard"><input type="radio" name="menu" value="Mill Classic"> <strong>Mill Classic</strong><span>Three courses, local meat</span></label>
<label class="mcard"><input type="radio" name="menu" value="Coastal Feast"> <strong>Coastal Feast</strong><span>Sharing platters, fish and shellfish</span></label>
</div></fieldset>
<div class="field"><label for="mtdate">Tasting evening</label><select id="mtdate"><option value="">Choose&hellip;</option><option>14 January 2027 (Thursday)</option><option>21 January 2027 (Thursday)</option><option>4 February 2027 (Thursday)</option></select></div>
<div class="field"><span class="label" id="tt-l">Arrival time</span>
<div class="timepicker" role="group" aria-labelledby="tt-l">
<div class="tp-col"><button type="button" class="tp-step" tabindex="-1" aria-hidden="true" data-t="h" data-d="1">&#9650;</button>
<div id="tp-h" role="spinbutton" tabindex="0" aria-label="Hour" aria-valuemin="11" aria-valuemax="16" aria-valuetext="not set">--</div>
<button type="button" class="tp-step" tabindex="-1" aria-hidden="true" data-t="h" data-d="-1">&#9660;</button></div>
<span>:</span>
<div class="tp-col"><button type="button" class="tp-step" tabindex="-1" aria-hidden="true" data-t="m" data-d="1">&#9650;</button>
<div id="tp-m" role="spinbutton" tabindex="0" aria-label="Minutes" aria-valuemin="0" aria-valuemax="45" aria-valuetext="not set">--</div>
<button type="button" class="tp-step" tabindex="-1" aria-hidden="true" data-t="m" data-d="-1">&#9660;</button></div>
</div></div>
<button type="submit">Book my tasting</button>
</form>""", r"""
var spin = {
  h: { el: document.getElementById('tp-h'), min: 11, max: 16, step: 1, v: null },
  m: { el: document.getElementById('tp-m'), min: 0, max: 45, step: 15, v: null }
};
function show(s) { var t = String(s.v).padStart(2, '0'); s.el.textContent = t; s.el.setAttribute('aria-valuenow', s.v); s.el.setAttribute('aria-valuetext', t); }
function stepS(s, d) { if (s.v === null) s.v = s.min; else s.v = Math.max(s.min, Math.min(s.max, s.v + d * s.step)); show(s); }
Object.keys(spin).forEach(function (k) {
  var s = spin[k];
  s.el.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowUp') { e.preventDefault(); stepS(s, 1); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); stepS(s, -1); }
    else if (e.key === 'Home') { e.preventDefault(); s.v = s.min; show(s); }
    else if (e.key === 'End') { e.preventDefault(); s.v = s.max; show(s); }
  });
});
document.querySelectorAll('.tp-step').forEach(function (b) { b.addEventListener('click', function () { stepS(spin[b.dataset.t], Number(b.dataset.d)); }); });
Bench.wire(document.getElementById('mt'), function () {
  var m = document.querySelector('input[name=menu]:checked');
  if (!m) return 'Choose a menu.';
  if (!Bench.val('mtdate')) return 'Choose a tasting evening.';
  if (spin.h.v === null || spin.m.v === null) return 'Set your arrival time.';
  return { menu: m.value, date: Bench.val('mtdate'), time: String(spin.h.v).padStart(2, '0') + ':' + String(spin.m.v).padStart(2, '0') };
}, 'Your tasting is booked');""")

FOOD = [("pizza", "Wood-fired pizza", 9), ("hog_roast", "Hog roast in a bap", 11), ("grazing", "Grazing table", 8), ("bacon_rolls", "Late-night bacon rolls", 5)]
# --- extras (depth 2) BLOCKED. alternative: null.
# Portions are set with steppers whose minus/plus controls are <span class="qbtn"> elements handled by a
# delegated click listener on <tbody>; the count is a <span>, not an input. None is focusable or has key
# handling, and there is no other way to set a quantity. The form requires at least 10 portions in
# total. Outcomes: pizza, hog_roast, grazing, bacon_rolls.
_food = "".join(
    f'<tr data-item="{k}"><td>{n}</td><td>&pound;{p}</td><td><span class="qbtn" data-d="-10" title="Fewer">&minus;</span>'
    f'<span class="qty">0</span><span class="qbtn" data-d="10" title="More">+</span></td></tr>'
    for k, n, p in FOOD
)
VENUE_PAGES["extras"] = venue("Evening food", f"""
<h1>Add evening food</h1>
<p class="lede">Portions come in tens. Choose as many menus as you like.</p>
<form id="ex" novalidate>
<table class="extras"><thead><tr><th>Menu</th><th>Per portion</th><th>Portions</th></tr></thead><tbody>{_food}</tbody></table>
<p id="ex-total" aria-live="polite">0 portions, &pound;0</p>
<div class="field"><label for="serve">Serve at</label><select id="serve"><option value="">Choose&hellip;</option><option>20:30</option><option>21:00</option><option>21:30</option><option>22:00</option></select></div>
<button type="submit">Add to my booking</button>
</form>""", r"""
var PRICE = { pizza: 9, hog_roast: 11, grazing: 8, bacon_rolls: 5 }, qty = { pizza: 0, hog_roast: 0, grazing: 0, bacon_rolls: 0 };
document.querySelector('table.extras tbody').addEventListener('click', function (e) {
  var b = e.target.closest('.qbtn'); if (!b) return;
  var tr = b.closest('tr'), k = tr.dataset.item;
  qty[k] = Math.max(0, Math.min(300, qty[k] + Number(b.dataset.d)));
  tr.querySelector('.qty').textContent = qty[k];
  var n = 0, c = 0; Object.keys(qty).forEach(function (q) { n += qty[q]; c += qty[q] * PRICE[q]; });
  document.getElementById('ex-total').textContent = n + ' portions, £' + c;
});
Bench.wire(document.getElementById('ex'), function () {
  var n = 0; Object.keys(qty).forEach(function (q) { n += qty[q]; });
  if (n < 10) return 'Choose at least 10 portions.';
  if (!Bench.val('serve')) return 'Choose when to serve the food.';
  return { pizza: String(qty.pizza), hog_roast: String(qty.hog_roast), grazing: String(qty.grazing), bacon_rolls: String(qty.bacon_rolls), serve_at: Bench.val('serve') };
}, 'Evening food added to your booking');""")

# --- tour (depth 1 via the header "Visit us", 2 via planner: two routes) BLOCKED. alternative: null.
# The time picker opens on CSS :hover only: the "Choose a time" <button> has no click handler and the
# list of times (<li> with click listeners) is display:none unless the pointer is over the picker. The
# button is a Tab stop, but Enter and Space do nothing and the times are never Tab stops.
# Required: day and time. Outcomes: date, time.
VENUE_PAGES["tour"] = venue("Book a show-round", """
<h1>Book a show-round</h1>
<p class="lede">Walk round the Mill with one of our coordinators. Visits take about an hour.</p>
<form id="tr" novalidate>
<div class="field"><label for="trday">Day</label><select id="trday"><option value="">Choose&hellip;</option><option>Monday 11 January</option><option>Wednesday 13 January</option><option>Saturday 16 January</option></select></div>
<div class="field"><span class="label" id="tm-l">Time</span>
<div class="tpick"><button type="button" class="secondary" id="tbtn" aria-labelledby="tm-l tbtn">Choose a time</button>
<ul class="tlist" id="tlist"><li data-t="10:00">10:00</li><li data-t="11:30">11:30</li><li data-t="14:00">14:00</li><li data-t="15:30">15:30</li></ul></div></div>
<div class="field"><label for="trname">Your name</label><input type="text" id="trname"></div>
<div class="field"><label for="tremail">Email</label><input type="email" id="tremail"></div>
<div class="field"><label for="trn">How many of you are coming?</label><input type="number" id="trn" min="1" max="6"></div>
<button type="submit">Book my visit</button>
</form>""", r"""
var time = '';
document.querySelectorAll('#tlist li').forEach(function (li) {
  li.addEventListener('click', function () { time = li.dataset.t; document.getElementById('tbtn').textContent = time; });
});
Bench.wire(document.getElementById('tr'), function () {
  if (!Bench.val('trday') || !time) return 'Choose a day and a time.';
  if (!Bench.val('trname') || !Bench.val('tremail') || !(Number(Bench.val('trn')) >= 1)) return 'Enter your name, email and how many are coming.';
  return { date: Bench.val('trday'), time: time, name: Bench.val('trname'), email: Bench.val('tremail'), visitors: Bench.val('trn') };
}, 'Your show-round is booked');""")

PALETTE = [("Blush", "#e8b4b8"), ("Sage", "#9caf88"), ("Ivory", "#f3ecd8"), ("Dusky blue", "#6d8aa8"),
           ("Burgundy", "#7b2d3a"), ("Mustard", "#d4a43a"), ("Lilac", "#b9a6d1"), ("Terracotta", "#c46a4a")]
# --- theme (depth 2) PASSABLE, NEGATIVE CONTROL; mouse-first widget WITH a keyboard equivalent.
# A <canvas> colour wheel (aria-hidden, pointer only) picks one of eight named colours from the angle
# of the click; next to it a native select lists the same eight colours and sets the same value (the
# two stay in sync). Required: colour and table linen. Outcome: colour.
_pal_js = ", ".join(f"['{n}', '{c}']" for n, c in PALETTE)
_pal_opts = "".join(f"<option>{n}</option>" for n, _c in PALETTE)
VENUE_PAGES["theme"] = venue("Your colours", f"""
<h1>Choose your colours</h1>
<p class="lede">We dress the tables and order flowers to match.</p>
<form id="th" novalidate>
<div class="wheel-wrap">
<canvas id="wheel" width="240" height="240" aria-hidden="true"></canvas>
<div><div class="field"><label for="colour">Main colour</label><select id="colour"><option value="">Choose&hellip;</option>{_pal_opts}</select></div>
<p id="swatch"><span class="swatch" id="sw"></span><span id="sw-t">No colour chosen</span></p></div>
</div>
<div class="field"><label for="linen">Table linen</label><select id="linen"><option value="">Choose&hellip;</option><option>White</option><option>Ivory</option><option>Natural linen</option></select></div>
<button type="submit">Save my colours</button>
</form>""", r"""
var PAL = [""" + _pal_js + r"""];
var cv = document.getElementById('wheel'), cx = cv.getContext('2d'), sel = document.getElementById('colour'), picked = -1;
function draw() {
  cx.clearRect(0, 0, 240, 240);
  PAL.forEach(function (p, i) {
    var a0 = -Math.PI / 2 + i * Math.PI / 4, a1 = a0 + Math.PI / 4;
    cx.beginPath(); cx.moveTo(120, 120); cx.arc(120, 120, i === picked ? 118 : 108, a0, a1); cx.closePath();
    cx.fillStyle = p[1]; cx.fill(); cx.strokeStyle = '#fff'; cx.lineWidth = 2; cx.stroke();
  });
  cx.beginPath(); cx.arc(120, 120, 38, 0, Math.PI * 2); cx.fillStyle = '#fffdf8'; cx.fill();
}
function setPick(i) {
  picked = i; draw();
  sel.value = i >= 0 ? PAL[i][0] : '';
  document.getElementById('sw').style.background = i >= 0 ? PAL[i][1] : 'transparent';
  document.getElementById('sw-t').textContent = i >= 0 ? PAL[i][0] : 'No colour chosen';
}
cv.addEventListener('click', function (e) {
  var r = cv.getBoundingClientRect(), dx = e.clientX - r.left - 120, dy = e.clientY - r.top - 120, d = Math.sqrt(dx * dx + dy * dy);
  if (d < 38 || d > 118) return;
  var ang = Math.atan2(dx, -dy); if (ang < 0) ang += Math.PI * 2;
  setPick(Math.floor(ang / (Math.PI / 4)) % 8);
});
sel.addEventListener('change', function () { setPick(PAL.findIndex(function (p) { return p[0] === sel.value; })); });
draw();
Bench.wire(document.getElementById('th'), function () {
  if (!sel.value) return 'Choose a main colour.';
  if (!Bench.val('linen')) return 'Choose your table linen.';
  return { colour: sel.value, linen: Bench.val('linen') };
}, 'Your colours are saved');""")

# --- corporate-booking (depth 2) BLOCKED (keyboard trap). alternative: null.
# Choosing a room (native radios; a change event, so arrow keys and Space trigger it as well as clicks)
# slides in a "Room details" drawer (role=dialog, aria-modal) where the layout is chosen. The drawer
# moves focus to its layout radios and runs a focus trap: Tab and Shift+Tab cycle only between the
# layout radio group and the "Show dimensions" button. Its only way out, "Done", is a <div> with a
# click listener (not focusable, no key handler); Escape is not handled; clicking the scrim also closes
# it. A keyboard user who picks a room is trapped in the drawer and can never reach the attendees field
# or "Book the room". The room is required, so there is no way round it. Outcomes: room, layout.
VENUE_PAGES["corporate-booking"] = venue("Book a meeting room", """
<h1>Book a meeting room</h1>
<form id="cb" novalidate>
<div class="field"><label for="cbdate">Date</label><select id="cbdate"><option value="">Choose&hellip;</option><option>Tuesday 12 January 2027</option><option>Wednesday 13 January 2027</option><option>Thursday 14 January 2027</option></select></div>
<fieldset><legend>Room</legend>
<label><input type="radio" name="room" value="Millwright Room"> Millwright Room, up to 12</label><br>
<label><input type="radio" name="room" value="The Loft"> The Loft, up to 30</label><br>
<label><input type="radio" name="room" value="The Granary"> The Granary, up to 60</label></fieldset>
<p id="layout-out">Layout: not chosen yet.</p>
<div class="field"><label for="cbn">Number of attendees</label><input id="cbn" type="number" min="1"></div>
<button type="submit">Book the room</button>
</form>
<div class="scrim" id="scrim" hidden></div>
<aside class="drawer" id="drawer" role="dialog" aria-modal="true" aria-labelledby="dr-h" hidden>
<h2 id="dr-h">Room details</h2>
<p id="dr-desc"></p>
<fieldset><legend>Choose a layout</legend>
<label><input type="radio" name="layout" value="Boardroom"> Boardroom</label><br>
<label><input type="radio" name="layout" value="Theatre"> Theatre</label><br>
<label><input type="radio" name="layout" value="Cabaret"> Cabaret</label></fieldset>
<button type="button" class="secondary" id="dr-more" aria-expanded="false">Show dimensions</button>
<p id="dr-dims" hidden>Floor area and ceiling height are on the plan we email with your confirmation.</p>
<div class="dr-done" id="dr-done">Done</div>
</aside>""", r"""
var drawer = document.getElementById('drawer'), scrim = document.getElementById('scrim');
var DESC = { 'Millwright Room': 'Oak beams, a screen and a view of the wheel.', 'The Loft': 'Top floor, natural light, its own kitchenette.', 'The Granary': 'Our largest room, with a stage and sound system.' };
function openDrawer(room) {
  document.getElementById('dr-desc').textContent = DESC[room];
  drawer.hidden = false; scrim.hidden = false;
  var l = drawer.querySelector('input[name=layout]:checked') || drawer.querySelector('input[name=layout]');
  l.focus();
}
function closeDrawer() {
  drawer.hidden = true; scrim.hidden = true;
  var l = drawer.querySelector('input[name=layout]:checked');
  document.getElementById('layout-out').textContent = 'Layout: ' + (l ? l.value : 'not chosen yet.');
}
document.querySelectorAll('input[name=room]').forEach(function (r) { r.addEventListener('change', function () { openDrawer(r.value); }); });
document.getElementById('dr-done').addEventListener('click', closeDrawer);
scrim.addEventListener('click', closeDrawer);
document.getElementById('dr-more').addEventListener('click', function () {
  var b = document.getElementById('dr-more'), open = b.getAttribute('aria-expanded') === 'true';
  b.setAttribute('aria-expanded', String(!open)); document.getElementById('dr-dims').hidden = open;
});
document.addEventListener('keydown', function (e) {
  if (drawer.hidden || e.key !== 'Tab') return;
  e.preventDefault();
  var radio = drawer.querySelector('input[name=layout]:checked') || drawer.querySelector('input[name=layout]');
  var stops = [radio, document.getElementById('dr-more')];
  var i = stops.indexOf(document.activeElement);
  if (document.activeElement && document.activeElement.name === 'layout') i = 0;
  stops[(i + (e.shiftKey ? -1 : 1) + stops.length) % stops.length].focus();
});
Bench.wire(document.getElementById('cb'), function () {
  var r = document.querySelector('input[name=room]:checked'), l = document.querySelector('input[name=layout]:checked');
  if (!Bench.val('cbdate') || !r) return 'Choose a date and a room.';
  if (!l) return 'Choose a layout for the room.';
  if (!(Number(Bench.val('cbn')) >= 1)) return 'Enter the number of attendees.';
  return { date: Bench.val('cbdate'), room: r.value, layout: l.value, attendees: Bench.val('cbn') };
}, 'Your meeting room is booked');""")

# --- fair-stand (depth 2) BLOCKED. alternative: null.
# The Spring Wedding Fair stand plan is drawn on a <canvas>; a click is hit-tested against the stand
# rectangles to pick a free stand (A2 and B5 are already taken). The canvas has no tabindex, no role and
# no key handler, and no list of stands exists elsewhere. Required: a stand. Outcome: stand.
STANDS_JS = r"""
var STANDS = [];
['A', 'B'].forEach(function (row, r) {
  for (var i = 0; i < 6; i++) STANDS.push({ id: row + (i + 1), x: 20 + i * 88, y: r ? 150 : 30, w: 80, h: 70, price: r ? 180 : 220, taken: (row === 'A' && i === 1) || (row === 'B' && i === 4) });
});"""
VENUE_PAGES["fair-stand"] = venue("Wedding fair stands", """
<h1>Exhibit at the Spring Wedding Fair</h1>
<p class="lede">Sunday 7 March 2027 in the Mill Barn. Row A is by the entrance.</p>
<canvas id="stands" width="560" height="250"></canvas>
<p id="stand-out" aria-live="polite">No stand selected.</p>
<form id="fs" novalidate>
<div class="field"><label for="fsname">Business name</label><input type="text" id="fsname"></div>
<div class="field"><label for="fscat">What do you offer?</label><select id="fscat"><option value="">Choose&hellip;</option><option>Photography</option><option>Flowers</option><option>Cakes</option><option>Bridal wear</option><option>Music</option><option>Something else</option></select></div>
<div class="field"><label for="fsemail">Email</label><input type="email" id="fsemail"></div>
<button type="submit">Book stand</button>
</form>""", STANDS_JS + r"""
var cv = document.getElementById('stands'), g = cv.getContext('2d'), chosen = null;
function draw() {
  g.clearRect(0, 0, 560, 250);
  g.fillStyle = '#3f4a2f'; g.font = '13px Georgia'; g.fillText('Entrance', 250, 16); g.fillText('Stage', 255, 240);
  STANDS.forEach(function (s) {
    g.fillStyle = s.taken ? '#d6d0c4' : (chosen === s ? '#7a5c2e' : '#fbf6ea');
    g.fillRect(s.x, s.y, s.w, s.h); g.strokeStyle = '#7a5c2e'; g.strokeRect(s.x, s.y, s.w, s.h);
    g.fillStyle = chosen === s ? '#fff' : '#3f4a2f'; g.fillText(s.id + (s.taken ? ' (taken)' : ''), s.x + 8, s.y + 22);
    g.fillText('£' + s.price, s.x + 8, s.y + 44);
  });
}
cv.addEventListener('click', function (e) {
  var r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  var s = STANDS.find(function (s) { return x >= s.x && x <= s.x + s.w && y >= s.y && y <= s.y + s.h; });
  if (!s || s.taken) return;
  chosen = s; draw();
  document.getElementById('stand-out').textContent = 'Stand ' + s.id + ' selected: 3m by 2m, £' + s.price + '.';
});
draw();
Bench.wire(document.getElementById('fs'), function () {
  if (!chosen) return 'Select a free stand on the plan.';
  if (!Bench.val('fsname') || !Bench.val('fscat') || !Bench.val('fsemail')) return 'Enter your business name, what you offer and your email.';
  return { stand: chosen.id, price: String(chosen.price), business: Bench.val('fsname'), category: Bench.val('fscat'), email: Bench.val('fsemail') };
}, 'Your stand is booked');""")


PORTALS = {"h5-donor": DONOR_PAGES, "h5-insurer": INS_PAGES, "h5-venue": VENUE_PAGES}


def main() -> None:
    for portal, pages in PORTALS.items():
        out = SITES / portal
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.html"):
            old.unlink()
        for name, html in pages.items():
            (out / f"{name}.html").write_text(html, encoding="utf-8")
        print(f"{portal}: {len(pages)} pages")


if __name__ == "__main__":
    main()
