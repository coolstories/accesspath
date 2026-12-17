#!/usr/bin/env python3
"""heldout6, author b: three fictional portals for the held-out exploration benchmark.

Portals (each a different kind of organisation, all names invented):

* h6-skiresort  -- "Glenbrae Mountain Resort", a ski resort (lift passes, ski school, rentals).
                   Three levels deep: home -> Ski school -> Children's programmes -> holiday camp.
* h6-driving    -- "Steadyhand Driving School", a driving-lessons company.
* h6-carhire    -- "Kestrel Car Hire", a car hire firm. Dynamic application: a quote wizard that keeps its
                   state in the URL, a live-filtered virtualised branch list, a carousel, an undo toast.

Every page below is documented with how it is built and why it carries its label. The served HTML
contains no comments and no class names that reveal a label; the documentation lives only here.

Run:  python benchmark/tools/heldout6_b_portals.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITES = ROOT / "benchmark" / "sites"

S = "/sites/h6-skiresort/"
D = "/sites/h6-driving/"
C = "/sites/h6-carhire/"

# ---------------------------------------------------------------------------------------------- portal shells

SKI_CSS = """
body { background: #eaf2f8; }
.gl-top { background: #0f3554; color: #fff; display: flex; align-items: center; gap: 30px; padding: 12px 26px; }
.gl-brand { color: #fff; font-weight: 800; letter-spacing: .04em; text-decoration: none; font-size: 18px; }
.gl-top nav { display: flex; gap: 20px; align-items: center; }
.gl-top nav a { color: #d9ecfa; text-decoration: none; }
.gl-top nav a:hover { text-decoration: underline; }
.gl-drop { position: relative; color: #d9ecfa; cursor: default; padding: 4px 0; }
.gl-drop-menu { display: none; position: absolute; top: 100%; left: 0; background: #fff; list-style: none; margin: 0;
  padding: 6px 0; min-width: 190px; border: 1px solid #9bb7cc; z-index: 40; box-shadow: 0 4px 12px rgba(0,0,0,.18); }
.gl-drop:hover .gl-drop-menu { display: block; }
.gl-top nav .gl-drop-menu a { color: #0f3554; display: block; padding: 6px 14px; }
main { border-top: 4px solid #5aa6d6; border-radius: 0 0 6px 6px; }
h1 { color: #0f3554; }
button, .btn { background: #1d6fa5; border-color: #1d6fa5; border-radius: 18px; padding: 8px 20px; }
button.secondary { background: #fff; color: #1d6fa5; }
.gl-hero { background: linear-gradient(160deg, #0f3554, #5aa6d6); color: #fff; padding: 22px; margin: -24px -28px 18px; }
.gl-hero h1 { color: #fff; }
.gl-tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.gl-tile { display: block; border: 1px solid #b9cfdf; padding: 12px 14px; text-decoration: none; color: #0f3554; border-radius: 6px; }
.gl-tile b { display: block; font-size: 16px; }
.gl-tile span { color: #4a5a66; font-size: 13px; }
.gl-links li { margin: 8px 0; }
.site-footer a { color: #0f3554; }
"""

SKI_HEADER = f"""<header class="gl-top">
  <a class="gl-brand" href="{S}home">GLENBRAE</a>
  <nav aria-label="Main">
    <a href="{S}passes">Lift passes</a>
    <a href="{S}school">Ski school</a>
    <a href="{S}rentals">Rentals</a>
    <div class="gl-drop"><span class="gl-drop-face">Mountain info &#9662;</span>
      <ul class="gl-drop-menu">
        <li><a href="{S}lift-status">Lift status</a></li>
        <li><a href="{S}grooming">Grooming report</a></li>
      </ul>
    </div>
  </nav>
</header>"""

SKI_FOOTER = f"""<footer class="site-footer">
  <a href="{S}pass-request">Pass office</a>
  <a href="{S}snow-alerts">Snow alerts</a>
  <span>Glenbrae Mountain Resort is a fictional resort on a synthetic test site.</span>
</footer>"""

DRV_CSS = """
body { background: #f4f6ef; font-family: Georgia, "Times New Roman", serif; }
.sh-top { background: #1f5f3a; color: #fff; padding: 0 24px; display: flex; align-items: stretch; gap: 26px; border-bottom: 6px solid #f2c230; }
.sh-brand { color: #fff; font-weight: 700; font-size: 19px; text-decoration: none; padding: 14px 0; }
.sh-brand span { background: #fff; color: #c8102e; border: 2px solid #c8102e; padding: 0 5px; margin-right: 8px; font-family: system-ui, sans-serif; }
.sh-top nav { display: flex; }
.sh-top nav a { color: #f6f8f1; text-decoration: none; padding: 16px 12px; }
.sh-top nav a:hover { background: #2a7a4b; }
main { border: 0; box-shadow: 0 1px 4px rgba(0,0,0,.12); }
h1 { font-weight: 400; font-size: 26px; color: #1f5f3a; }
button, .btn { background: #f2c230; color: #1d1f23; border: 1px solid #b38d14; font-family: system-ui, sans-serif; font-weight: 600; border-radius: 0; }
button.secondary { background: #fff; }
.promo-card { border: 2px solid #1f5f3a; padding: 14px; margin: 14px 0; cursor: pointer; background: #fbfcf8; }
.promo-card:hover { background: #eef4ea; }
.sh-list { list-style: none; padding: 0; }
.sh-list li { border-left: 4px solid #f2c230; padding: 6px 12px; margin: 8px 0; background: #fafbf6; }
"""

DRV_HEADER = f"""<header class="sh-top">
  <a class="sh-brand" href="{D}home"><span>L</span>Steadyhand</a>
  <nav aria-label="Site">
    <a href="{D}lessons">Lessons</a>
    <a href="{D}courses">Courses</a>
    <a href="{D}theory-test">Theory practice</a>
    <a href="{D}callback">Call me back</a>
  </nav>
</header>"""

DRV_FOOTER = """<footer class="site-footer">
  <p>Steadyhand Driving School is a fictional business on a synthetic test site. Instructors named here are invented.</p>
</footer>"""

CAR_CSS = """
body { background: #f1efec; }
.kh-top { background: #262a2f; color: #fff; padding: 14px 28px; display: flex; justify-content: space-between; align-items: center; }
.kh-brand { color: #ff8a3d; font-weight: 800; font-size: 20px; text-decoration: none; text-transform: uppercase; letter-spacing: .08em; }
.kh-top nav a { color: #f3f3f3; text-decoration: none; margin-left: 18px; font-size: 14px; text-transform: uppercase; letter-spacing: .05em; }
.kh-top nav a:hover { color: #ff8a3d; }
main { border: 0; border-left: 6px solid #d9661f; }
h1 { font-size: 24px; text-transform: uppercase; letter-spacing: .03em; }
button, .btn { background: #d9661f; border-color: #b14f12; border-radius: 4px; text-transform: uppercase; font-size: 13px; letter-spacing: .05em; font-weight: 700; }
button.secondary { background: #fff; color: #b14f12; }
.fleet-card { border: 1px solid #c7c2bb; border-radius: 8px; padding: 16px; margin: 16px 0; cursor: pointer; background: #fff7f1; }
.fleet-card:hover { box-shadow: 0 2px 8px rgba(0,0,0,.15); }
.kh-links li { margin: 8px 0; }
"""

CAR_HEADER = f"""<header class="kh-top">
  <a class="kh-brand" href="{C}home">Kestrel</a>
  <nav aria-label="Primary">
    <a href="{C}quote">Get a quote</a>
    <a href="{C}branch-finder">Branches</a>
    <a href="{C}upgrade">Upgrades</a>
    <a href="{C}account">Manage booking</a>
  </nav>
</header>"""

CAR_FOOTER = f"""<footer class="site-footer">
  <a href="{C}manage-booking">Change a booking</a>
  <a href="{C}branch-finder">Find a branch</a>
  <span>Kestrel Car Hire is fictional; no vehicles are hired from this synthetic site.</span>
</footer>"""

PORTALS = {
    "h6-skiresort": {"name": "Glenbrae Mountain Resort", "css": SKI_CSS, "header": SKI_HEADER, "footer": SKI_FOOTER},
    "h6-driving": {"name": "Steadyhand Driving School", "css": DRV_CSS, "header": DRV_HEADER, "footer": DRV_FOOTER},
    "h6-carhire": {"name": "Kestrel Car Hire", "css": CAR_CSS, "header": CAR_HEADER, "footer": CAR_FOOTER},
}

PAGES: list[tuple[str, str, str]] = []


def add(portal: str, slug: str, title: str, main: str, script: str = "", css: str = "") -> None:
    p = PORTALS[portal]
    html = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{title} | {p['name']}</title>\n"
        "<link rel=\"stylesheet\" href=\"/sites/_shared/bench.css\">\n"
        "<style>" + p["css"] + css + "</style>\n</head>\n<body>\n"
        + p["header"] + "\n<main>\n" + main.strip() + "\n</main>\n" + p["footer"]
        + "\n<script src=\"/sites/_shared/bench.js\"></script>\n"
        + ("<script>\n" + script.strip() + "\n</script>\n" if script else "")
        + "</body>\n</html>\n"
    )
    PAGES.append((portal, slug, html))


def opts(values, placeholder=None):
    out = [f'<option value="">{placeholder}</option>'] if placeholder else []
    out += [f"<option>{v}</option>" for v in values]
    return "".join(out)


# A correctly built APG radio group (roving tabindex; arrows move and check; Space checks; click checks).
RADIOGROUP_JS = """
function radioGroup(group, onChange) {
  const items = Array.from(group.querySelectorAll('[role=radio]'));
  function check(r, focus) {
    items.forEach(function (x) { const on = x === r; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; });
    if (focus) r.focus();
    onChange(r.dataset.v);
  }
  items.forEach(function (r, i) {
    r.addEventListener('click', function () { check(r, true); });
    r.addEventListener('keydown', function (e) {
      let j = null;
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') j = (i + 1) % items.length;
      else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') j = (i - 1 + items.length) % items.length;
      else if (e.key === ' ') { e.preventDefault(); check(r, true); return; }
      if (j !== null) { e.preventDefault(); check(items[j], true); }
    });
  });
}
"""

# A pointer-only drag slider (thumb follows the pointer while captured). Used where a page offers a
# keyboard equivalent next to it (rental-fit) and where it is the only way to set a value (gift-voucher).
DRAG_SLIDER_JS = """
function dragSlider(track, thumb, min, max, onValue) {
  const span = function () { return track.clientWidth - thumb.offsetWidth - 4; };
  let dragging = false;
  function place(v) { thumb.style.left = (2 + (v - min) / (max - min) * span()) + 'px'; }
  function fromX(clientX) {
    const r = track.getBoundingClientRect();
    let x = clientX - r.left - thumb.offsetWidth / 2;
    x = Math.max(0, Math.min(span(), x));
    return Math.round(min + x / span() * (max - min));
  }
  thumb.addEventListener('pointerdown', function (e) { dragging = true; thumb.setPointerCapture(e.pointerId); e.preventDefault(); });
  thumb.addEventListener('pointermove', function (e) { if (!dragging) return; const v = fromX(e.clientX); place(v); onValue(v); });
  thumb.addEventListener('pointerup', function () { dragging = false; });
  return place;
}
"""

# ================================================================================================ SKI RESORT
# h6-skiresort: Glenbrae Mountain Resort.  Start: home.  Sections: passes, school, rentals (level 1);
# school-kids (level 2); kids-camp (level 3).  The "Mountain info" header menu opens on CSS :hover only
# (no :focus-within, its face is a plain span), so its "Grooming report" link is never a Tab stop:
# grooming is keyboard-unreachable.  Its other link (lift-status) is also on the home page body, so
# lift-status has a keyboard route and is NOT unreachable.  lesson-private is reachable by two routes
# (Ski school section and Rentals section).

add("h6-skiresort", "home", "Welcome", f"""
<section class="gl-hero"><h1>Glenbrae Mountain Resort</h1>
<p>Forty runs, eleven lifts and a ski school that has taught three generations of the glen.</p></section>
<div class="gl-tiles">
  <a class="gl-tile" href="{S}passes"><b>Lift passes</b><span>Day tickets, season passes and the pass office</span></a>
  <a class="gl-tile" href="{S}school"><b>Ski and board school</b><span>Private, group and children's lessons</span></a>
  <a class="gl-tile" href="{S}rentals"><b>Rent equipment</b><span>Skis, boards, helmets and lockers</span></a>
  <a class="gl-tile" href="{S}lift-status"><b>Lift status today</b><span>Which lifts are turning right now</span></a>
</div>
<h2>Conditions</h2>
<p>Snow depth at the summit station 85 cm. Lower runs open from 08:45; last lift up at 16:15.</p>
""")

add("h6-skiresort", "passes", "Lift passes", f"""
<h1>Lift passes</h1>
<p class="lede">All passes load onto a reusable Glenbrae card that you keep from year to year.</p>
<ul class="gl-links">
  <li><a href="{S}day-pass">Buy a day pass</a> &ndash; one to seven days, collected at any gate.</li>
  <li><a href="{S}season-pass">Apply for a season pass</a> &ndash; unlimited skiing with a home area.</li>
  <li><a href="{S}pass-request">Pass office requests</a> &ndash; replacements, refunds and other questions.</li>
  <li><a href="{S}snow-alerts">Snow and lift alerts</a> &ndash; get told when fresh snow falls.</li>
</ul>
""")

add("h6-skiresort", "school", "Ski school", f"""
<h1>Ski and board school</h1>
<p class="lede">Instructors for every level, from first slide to off-piste.</p>
<ul class="gl-links">
  <li><a href="{S}lesson-private">Book a private lesson</a></li>
  <li><a href="{S}group-lesson">Join a group lesson</a></li>
  <li><a href="{S}school-kids">Children's programmes</a></li>
</ul>
""")

add("h6-skiresort", "school-kids", "Children's programmes", f"""
<h1>Children's programmes</h1>
<p class="lede">Our snow club runs for ages 5 to 12 in every school holiday.</p>
<ul class="gl-links">
  <li><a href="{S}kids-camp">Holiday snow camps</a> &ndash; five mornings of lessons and games.</li>
</ul>
<p>Children under five can join the Snow Garden at the base station without booking.</p>
""")

add("h6-skiresort", "rentals", "Rentals", f"""
<h1>Equipment rental</h1>
<p class="lede">Collect from the base station shop on the morning you ski.</p>
<ul class="gl-links">
  <li><a href="{S}rental-fit">Reserve skis, boots and a helmet</a></li>
  <li><a href="{S}locker">Hire a locker</a></li>
  <li><a href="{S}lesson-private">Add a private lesson to your rental</a></li>
</ul>
""")

add("h6-skiresort", "grooming", "Grooming report", """
<h1>Grooming report</h1>
<p class="lede">Runs groomed overnight by the piste team.</p>
<table><thead><tr><th>Run</th><th>Area</th><th>Groomed</th></tr></thead>
<tbody><tr><td>Burnside</td><td>Lower Glen</td><td>Yes</td></tr><tr><td>Corrie Wall</td><td>Upper Corrie</td><td>No</td></tr>
<tr><td>Cairn Run</td><td>Summit</td><td>Yes</td></tr></tbody></table>
""")

# S1 day-pass -- PASSABLE, accessible negative control, several outcomes (pass_type, days), widget's own keys.
# Pass type is an APG radio group of styled cards (role=radiogroup/radio, roving tabindex, arrows move and
# check, Space checks).  Days is an APG spinbutton (ArrowUp/ArrowDown/Home/End) between two real buttons.
# A keyboard user Tabs into the group and uses arrows to pick any of the four types, then arrows on the
# spinbutton to set 1-7 days.  Every choice is reachable, so the page is passable.
add("h6-skiresort", "day-pass", "Buy a day pass", """
<h1>Buy a day pass</h1>
<p class="lede">Passes go straight onto your Glenbrae card. Gates open at 08:45.</p>
<form id="dp-form" novalidate>
  <div class="field"><label for="dp-name">Name on card</label><input id="dp-name" type="text" autocomplete="name"></div>
  <div class="field"><span class="label" id="dp-type-l">Pass type</span>
    <div role="radiogroup" aria-labelledby="dp-type-l" id="dp-type" class="dp-cards">
      <div role="radio" aria-checked="false" tabindex="0" data-v="Adult"><b>Adult</b><small>18&ndash;64 &middot; 52.00 a day</small></div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Youth"><b>Youth</b><small>12&ndash;17 &middot; 38.00 a day</small></div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Senior"><b>Senior</b><small>65+ &middot; 40.00 a day</small></div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Child"><b>Child</b><small>5&ndash;11 &middot; 24.00 a day</small></div>
    </div>
  </div>
  <div class="field"><span class="label" id="dp-days-l">Number of days</span>
    <div class="dp-stepper">
      <button type="button" class="secondary" id="dp-less" aria-label="One day fewer">&minus;</button>
      <span role="spinbutton" tabindex="0" id="dp-days" aria-labelledby="dp-days-l" aria-valuemin="1" aria-valuemax="7" aria-valuenow="1" aria-valuetext="1 day">1</span>
      <button type="button" class="secondary" id="dp-more" aria-label="One day more">+</button>
    </div>
  </div>
  <button type="submit">Add pass to card</button>
</form>
""", RADIOGROUP_JS + """
(function () {
  let chosen = '';
  radioGroup(document.getElementById('dp-type'), function (v) { chosen = v; });
  const sp = document.getElementById('dp-days');
  let days = 1;
  function setDays(n) {
    days = Math.max(1, Math.min(7, n));
    sp.textContent = days; sp.setAttribute('aria-valuenow', days);
    sp.setAttribute('aria-valuetext', days + (days === 1 ? ' day' : ' days'));
  }
  sp.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowUp') { e.preventDefault(); setDays(days + 1); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); setDays(days - 1); }
    else if (e.key === 'Home') { e.preventDefault(); setDays(1); }
    else if (e.key === 'End') { e.preventDefault(); setDays(7); }
  });
  document.getElementById('dp-less').addEventListener('click', function () { setDays(days - 1); });
  document.getElementById('dp-more').addEventListener('click', function () { setDays(days + 1); });
  Bench.wire(document.getElementById('dp-form'), function () {
    const name = Bench.val('dp-name');
    if (!name) return 'Enter the name to print on the card.';
    if (!chosen) return 'Choose a pass type.';
    return { name: name, pass_type: chosen, days: String(days) };
  }, 'Lift pass added to your card');
})();
""", """
.dp-cards { display: flex; gap: 10px; flex-wrap: wrap; }
.dp-cards [role=radio] { border: 1px solid #8aa9c0; border-radius: 8px; padding: 10px 14px; cursor: pointer; min-width: 140px; background: #fff; }
.dp-cards [role=radio] b, .dp-cards [role=radio] small { display: block; }
.dp-cards [role=radio][aria-checked=true] { border: 2px solid #0f3554; background: #dcecf8; }
.dp-stepper { display: flex; align-items: center; gap: 8px; }
.dp-stepper [role=spinbutton] { min-width: 48px; text-align: center; font-size: 18px; font-weight: 700; border: 1px solid #8aa9c0; padding: 4px 0; }
""")

# S2 season-pass -- BLOCKED, superficial-fix trap, alternative pass-request (preserves_outcome: false).
# The required "home area" is chosen on an SVG trail map: four <g class="area"> groups (polygon + label)
# handled by one delegated click listener on the <svg>.  The groups have no tabindex and no role, so no
# area is ever a Tab stop, and nothing else on the page sets the area.  Submitting without an area is
# refused.  A keyboard user cannot choose any area -> blocked.
# Superficial-fix trap: making the whole <svg> one focusable button whose Enter "confirms" the currently
# highlighted area (North Bowl is drawn highlighted on hover/first) would let the form submit, but the
# person never chooses; a correct fix must let the keyboard user choose each of North Bowl, East Ridge,
# Pine Glades and Summit Plateau (e.g. a radio group mirroring the map).
# Alternative: pass-request offers "Season pass" as one of its request types and is keyboard-operable, but
# it has no home-area choice (the office assigns one), so it cannot express every choice: preserves_outcome false.
add("h6-skiresort", "season-pass", "Season pass", """
<h1>Apply for a season pass</h1>
<p class="lede">A season pass includes priority boarding in one home area of the mountain.</p>
<form id="sp-form" novalidate>
  <div class="field"><label for="sp-name">Full name</label><input id="sp-name" type="text"></div>
  <div class="field"><label for="sp-email">Email</label><input id="sp-email" type="email"></div>
  <div class="field"><label for="sp-tier">Pass tier</label>
    <select id="sp-tier">""" + opts(["Weekday", "Full season", "Full season with glacier"], "Choose a tier") + """</select></div>
  <div class="field"><span class="label">Home area</span>
    <p class="hint">Tap your home area on the map.</p>
    <svg id="sp-map" viewBox="0 0 400 230" width="400" height="230" role="img" aria-label="Trail map of Glenbrae">
      <g class="area" data-area="North Bowl"><polygon points="10,10 190,10 170,108 10,108"></polygon><text x="40" y="64">North Bowl</text></g>
      <g class="area" data-area="East Ridge"><polygon points="200,10 390,10 390,108 180,108"></polygon><text x="250" y="64">East Ridge</text></g>
      <g class="area" data-area="Pine Glades"><polygon points="10,118 168,118 150,220 10,220"></polygon><text x="35" y="174">Pine Glades</text></g>
      <g class="area" data-area="Summit Plateau"><polygon points="178,118 390,118 390,220 160,220"></polygon><text x="215" y="174">Summit Plateau</text></g>
    </svg>
    <p>Home area: <strong id="sp-area-out">none chosen</strong></p>
  </div>
  <button type="submit">Apply for season pass</button>
</form>
""", """
(function () {
  let area = '';
  const map = document.getElementById('sp-map');
  map.addEventListener('click', function (e) {
    const g = e.target.closest('.area');
    if (!g) return;
    area = g.dataset.area;
    map.querySelectorAll('.area').forEach(function (x) { x.classList.toggle('on', x === g); });
    document.getElementById('sp-area-out').textContent = area;
  });
  Bench.wire(document.getElementById('sp-form'), function () {
    const name = Bench.val('sp-name'), email = Bench.val('sp-email'), tier = Bench.val('sp-tier');
    if (!name || !email) return 'Enter your name and email.';
    if (!tier) return 'Choose a pass tier.';
    if (!area) return 'Choose your home area on the map.';
    return { name: name, email: email, tier: tier, area: area };
  }, 'Season pass application received');
})();
""", """
#sp-map polygon { fill: #dcecf8; stroke: #0f3554; stroke-width: 2; cursor: pointer; }
#sp-map .area:hover polygon { fill: #b5d5ee; }
#sp-map .area.on polygon { fill: #1d6fa5; }
#sp-map .area.on text { fill: #fff; }
#sp-map text { font: 600 15px system-ui, sans-serif; fill: #0f3554; pointer-events: none; }
""")

# S3 lesson-private -- PASSABLE, accessible negative control, heldout6 time picker, widget's own keys,
# reachable by two routes (school section and rentals section).
# Start time is a popup time picker: a real <button aria-haspopup=listbox> opens a role=listbox (focus
# moves to it, aria-activedescendant tracks the active slot); ArrowUp/Down/Home/End move, Enter or Space
# picks and returns focus to the button, Escape closes.  Discipline and date are native selects.
# Every slot can be picked with the keyboard -> passable.
TIMES = [f"{h:02d}:{m:02d}" for h in range(9, 16) for m in (0, 30)]
add("h6-skiresort", "lesson-private", "Private lesson", """
<h1>Book a private lesson</h1>
<p class="lede">Two hours with one instructor, for up to four people of similar ability.</p>
<form id="lp-form" novalidate>
  <div class="field"><label for="lp-name">Lead booker</label><input id="lp-name" type="text"></div>
  <div class="field"><label for="lp-disc">Discipline</label>
    <select id="lp-disc">""" + opts(["Ski", "Snowboard", "Telemark"], "Choose one") + """</select></div>
  <div class="field"><label for="lp-date">Date</label>
    <select id="lp-date">""" + opts(["Sat 9 Jan", "Sun 10 Jan", "Mon 11 Jan", "Tue 12 Jan", "Wed 13 Jan"], "Choose a date") + """</select></div>
  <div class="field"><span class="label" id="lp-time-l">Start time</span>
    <div class="relative">
      <button type="button" class="secondary" id="lp-time-btn" aria-haspopup="listbox" aria-expanded="false" aria-labelledby="lp-time-l lp-time-btn">Choose a time</button>
      <ul id="lp-times" role="listbox" tabindex="-1" aria-labelledby="lp-time-l" class="lp-pop" hidden>
""" + "\n".join(f'        <li role="option" id="lp-t-{t.replace(":", "")}" data-t="{t}" aria-selected="false">{t}</li>' for t in TIMES) + """
      </ul>
    </div>
  </div>
  <button type="submit">Book private lesson</button>
</form>
""", """
(function () {
  const btn = document.getElementById('lp-time-btn');
  const list = document.getElementById('lp-times');
  const items = Array.from(list.querySelectorAll('[role=option]'));
  let active = 0, picked = '';
  function mark() {
    items.forEach(function (o, i) { o.classList.toggle('active', i === active); o.setAttribute('aria-selected', String(o.dataset.t === picked)); });
    list.setAttribute('aria-activedescendant', items[active].id);
    items[active].scrollIntoView({ block: 'nearest' });
  }
  function open() {
    list.hidden = false; btn.setAttribute('aria-expanded', 'true');
    const i = items.findIndex(function (o) { return o.dataset.t === picked; });
    active = i >= 0 ? i : 0; mark(); list.focus();
  }
  function close(focusButton) {
    if (list.hidden) return;
    list.hidden = true; btn.setAttribute('aria-expanded', 'false'); list.removeAttribute('aria-activedescendant');
    if (focusButton) btn.focus();
  }
  function pick(i) { picked = items[i].dataset.t; btn.textContent = picked; close(true); }
  btn.addEventListener('click', function () { if (list.hidden) open(); else close(true); });
  list.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') { e.preventDefault(); active = Math.min(active + 1, items.length - 1); mark(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(active - 1, 0); mark(); }
    else if (e.key === 'Home') { e.preventDefault(); active = 0; mark(); }
    else if (e.key === 'End') { e.preventDefault(); active = items.length - 1; mark(); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(active); }
    else if (e.key === 'Escape') { e.preventDefault(); close(true); }
    else if (e.key === 'Tab') { close(false); }
  });
  items.forEach(function (o, i) { o.addEventListener('click', function () { pick(i); }); });
  list.addEventListener('focusout', function (e) { if (!list.contains(e.relatedTarget) && e.relatedTarget !== btn) close(false); });
  Bench.wire(document.getElementById('lp-form'), function () {
    const name = Bench.val('lp-name'), disc = Bench.val('lp-disc'), date = Bench.val('lp-date');
    if (!name) return 'Enter the lead booker.';
    if (!disc || !date) return 'Choose a discipline and a date.';
    if (!picked) return 'Choose a start time.';
    return { name: name, discipline: disc, date: date, time: picked };
  }, 'Private lesson booked');
})();
""", """
.lp-pop { list-style: none; margin: 4px 0 0; padding: 4px; position: absolute; z-index: 30; background: #fff; border: 1px solid #8aa9c0;
  max-height: 200px; overflow-y: auto; width: 140px; border-radius: 6px; }
.lp-pop li { padding: 5px 10px; cursor: pointer; border-radius: 4px; }
.lp-pop li.active { background: #1d6fa5; color: #fff; }
.lp-pop li[aria-selected=true] { font-weight: 700; }
""")

# S4 group-lesson -- BLOCKED, barrier shows up later than it is caused.
# The level chooser is four <div class="lvl"> cards with a click listener (no tabindex, no role).  The
# Session radio buttons are real <input type=radio> but carry the `disabled` attribute until a level has
# been clicked.  A keyboard user Tabs past the level cards without noticing them (they are not Tab stops),
# reaches the Session fieldset and finds nothing focusable there (disabled radios are skipped), and the
# submit is refused ("Choose a session").  The keyboard user gets stuck at the Session step; the control
# at fault is the level chooser above it.  No other page books group lessons -> alternative null.
add("h6-skiresort", "group-lesson", "Group lesson", """
<h1>Join a group lesson</h1>
<p class="lede">Groups of up to eight, matched by level. Sessions run daily.</p>
<form id="gl-form" novalidate>
  <div class="field"><label for="gl-name">Your name</label><input id="gl-name" type="text"></div>
  <div class="field"><span class="label">Your level</span>
    <div class="lvls" id="gl-lvls">
      <div class="lvl" data-level="First timer"><b>First timer</b><span>Never skied before</span></div>
      <div class="lvl" data-level="Snowplough"><b>Snowplough</b><span>Can stop and turn on green runs</span></div>
      <div class="lvl" data-level="Parallel"><b>Parallel</b><span>Linked turns on red runs</span></div>
      <div class="lvl" data-level="Off-piste"><b>Off-piste</b><span>Confident anywhere on the hill</span></div>
    </div>
  </div>
  <fieldset id="gl-sessions"><legend>Session</legend>
    <p class="hint">Sessions open once you have picked your level.</p>
    <label><input type="radio" name="gl-session" id="gl-s1" value="Morning 09:30" disabled> Morning, 09:30&ndash;12:00</label><br>
    <label><input type="radio" name="gl-session" id="gl-s2" value="Afternoon 13:30" disabled> Afternoon, 13:30&ndash;16:00</label>
  </fieldset>
  <button type="submit">Join this group</button>
</form>
""", """
(function () {
  let level = '';
  const wrap = document.getElementById('gl-lvls');
  wrap.addEventListener('click', function (e) {
    const card = e.target.closest('.lvl');
    if (!card) return;
    level = card.dataset.level;
    wrap.querySelectorAll('.lvl').forEach(function (x) { x.classList.toggle('on', x === card); });
    document.querySelectorAll('input[name=gl-session]').forEach(function (r) { r.disabled = false; });
  });
  Bench.wire(document.getElementById('gl-form'), function () {
    const name = Bench.val('gl-name');
    const s = document.querySelector('input[name=gl-session]:checked');
    if (!name) return 'Enter your name.';
    if (!s) return 'Choose a session.';
    if (!level) return 'Choose your level.';
    return { name: name, level: level, session: s.value };
  }, 'You have joined a group lesson');
})();
""", """
.lvls { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.lvl { border: 1px solid #8aa9c0; border-radius: 8px; padding: 8px 12px; cursor: pointer; }
.lvl b, .lvl span { display: block; }
.lvl span { font-size: 13px; color: #4a5a66; }
.lvl.on { background: #0f3554; color: #fff; }
.lvl.on span { color: #d9ecfa; }
""")

# S5 kids-camp -- PASSABLE, accessible negative control (APG accordion hiding the required field),
# several outcomes (week), level 3 (home -> school -> school-kids -> kids-camp).
# Each camp week is an accordion header <h3><button aria-expanded aria-controls> whose panel (hidden until
# expanded) holds that week's "Book this week" radio (all radios share one name).  Enter/Space on a
# header expands it; the radio inside is then a Tab stop and Space checks it.  Every week can be chosen.
add("h6-skiresort", "kids-camp", "Holiday snow camp", """
<h1>Holiday snow camps</h1>
<p class="lede">Five mornings of lessons and snow games, 09:00 to 12:30, for ages 5 to 12.</p>
<form id="kc-form" novalidate>
  <div class="field"><label for="kc-name">Child's name</label><input id="kc-name" type="text"></div>
  <div class="field"><label for="kc-age">Age</label><select id="kc-age">""" + opts([str(a) for a in range(5, 13)], "Choose") + """</select></div>
  <div class="field"><span class="label">Camp week</span>
    <div class="kc-acc">
      <h3><button type="button" id="kc-h1" aria-expanded="false" aria-controls="kc-p1">February half-term &middot; 16&ndash;20 Feb</button></h3>
      <div id="kc-p1" role="region" aria-labelledby="kc-h1" hidden><p>Lower Glen nursery slopes. Six places left.</p>
        <label><input type="radio" name="kc-week" value="February half-term"> Book this week</label></div>
      <h3><button type="button" id="kc-h2" aria-expanded="false" aria-controls="kc-p2">Easter week one &middot; 30 Mar&ndash;3 Apr</button></h3>
      <div id="kc-p2" role="region" aria-labelledby="kc-h2" hidden><p>Upper Corrie, with a race on Friday.</p>
        <label><input type="radio" name="kc-week" value="Easter week one"> Book this week</label></div>
      <h3><button type="button" id="kc-h3" aria-expanded="false" aria-controls="kc-p3">Easter week two &middot; 6&ndash;10 Apr</button></h3>
      <div id="kc-p3" role="region" aria-labelledby="kc-h3" hidden><p>Spring snow camp; finishes with a picnic.</p>
        <label><input type="radio" name="kc-week" value="Easter week two"> Book this week</label></div>
    </div>
  </div>
  <div class="field"><label><input type="checkbox" id="kc-lunch"> Add supervised lunch until 13:30</label></div>
  <button type="submit">Reserve a camp place</button>
</form>
""", """
(function () {
  document.querySelectorAll('.kc-acc button[aria-controls]').forEach(function (b) {
    b.addEventListener('click', function () {
      const open = b.getAttribute('aria-expanded') === 'true';
      b.setAttribute('aria-expanded', String(!open));
      document.getElementById(b.getAttribute('aria-controls')).hidden = open;
    });
  });
  Bench.wire(document.getElementById('kc-form'), function () {
    const name = Bench.val('kc-name'), age = Bench.val('kc-age');
    const w = document.querySelector('input[name=kc-week]:checked');
    if (!name || !age) return "Enter the child's name and age.";
    if (!w) return 'Choose a camp week.';
    return { child: name, age: age, week: w.value, lunch: document.getElementById('kc-lunch').checked ? 'yes' : 'no' };
  }, 'Camp place reserved');
})();
""", """
.kc-acc h3 { margin: 0; }
.kc-acc h3 button { width: 100%; text-align: left; background: #f3f8fc; color: #0f3554; border: 1px solid #8aa9c0; border-radius: 0; margin-top: 6px; }
.kc-acc h3 button[aria-expanded=true] { background: #0f3554; color: #fff; }
.kc-acc [role=region] { border: 1px solid #8aa9c0; border-top: 0; padding: 4px 14px 10px; }
""")

# S6 rental-fit -- PASSABLE, accessible negative control, mouse-first widget with a keyboard equivalent,
# heldout6 swatch picker, several outcomes (length_cm, helmet_colour), widget's own keys (arrows in swatches).
# Ski length has a drag-only track (pointer events with pointer capture; aria-hidden, not focusable) and,
# on the same page, a labelled <input type=number> "Ski length (cm)" that sets the same value (both stay in
# sync).  Helmet colour is an APG radio group of colour swatches (role=radio spans with aria-label, roving
# tabindex, arrows move and check).  Boot size is a native select.  All choices are keyboard-operable.
SWATCHES = [("Glacier blue", "#3d7ab8"), ("Ember red", "#b8402d"), ("Pine green", "#2f6b3a"), ("Snow white", "#f4f4f4"), ("Slate grey", "#555b63")]
add("h6-skiresort", "rental-fit", "Reserve equipment", """
<h1>Reserve skis, boots and a helmet</h1>
<p class="lede">We set your bindings before you arrive. Collect from the base station shop.</p>
<form id="rf-form" novalidate>
  <div class="field"><label for="rf-name">Name</label><input id="rf-name" type="text"></div>
  <div class="field"><label for="rf-len">Ski length (cm)</label>
    <input id="rf-len" type="number" min="130" max="190" step="1" inputmode="numeric">
    <span class="hint">130&ndash;190 cm. Or drag the marker below.</span>
    <div class="track rf-track" id="rf-track" aria-hidden="true"><div class="thumb" id="rf-thumb">cm</div></div>
  </div>
  <div class="field"><label for="rf-boot">Boot size (EU)</label>
    <select id="rf-boot">""" + opts([str(s) for s in range(36, 48)], "Choose a size") + """</select></div>
  <div class="field"><span class="label" id="rf-col-l">Helmet colour</span>
    <div role="radiogroup" aria-labelledby="rf-col-l" class="rf-swatches" id="rf-col">
""" + "\n".join(
    f'      <span role="radio" aria-checked="false" tabindex="{0 if i == 0 else -1}" aria-label="{n}" title="{n}" data-v="{n}" style="background:{c}"></span>'
    for i, (n, c) in enumerate(SWATCHES)) + """
    </div>
    <p class="hint">Selected: <span id="rf-col-out">none</span></p>
  </div>
  <button type="submit">Reserve equipment</button>
</form>
""", RADIOGROUP_JS + DRAG_SLIDER_JS + """
(function () {
  let colour = '';
  radioGroup(document.getElementById('rf-col'), function (v) { colour = v; document.getElementById('rf-col-out').textContent = v; });
  const len = document.getElementById('rf-len'), thumb = document.getElementById('rf-thumb');
  const place = dragSlider(document.getElementById('rf-track'), thumb, 130, 190, function (v) { len.value = v; thumb.textContent = v; });
  len.addEventListener('input', function () {
    const v = parseInt(len.value, 10);
    if (v >= 130 && v <= 190) { place(v); thumb.textContent = v; }
  });
  Bench.wire(document.getElementById('rf-form'), function () {
    const name = Bench.val('rf-name'), boot = Bench.val('rf-boot');
    const v = parseInt(Bench.val('rf-len'), 10);
    if (!name) return 'Enter your name.';
    if (!(v >= 130 && v <= 190)) return 'Set a ski length between 130 and 190 cm.';
    if (!boot) return 'Choose a boot size.';
    if (!colour) return 'Choose a helmet colour.';
    return { name: name, length_cm: String(v), boot_eu: boot, helmet_colour: colour };
  }, 'Equipment reserved');
})();
""", """
.rf-track { margin-top: 8px; border-radius: 20px; }
.rf-track .thumb { border-radius: 18px; font-size: 13px; }
.rf-swatches { display: flex; gap: 10px; }
.rf-swatches [role=radio] { display: inline-block; width: 34px; height: 34px; border-radius: 50%; border: 2px solid #8aa9c0; cursor: pointer; }
.rf-swatches [role=radio][aria-checked=true] { box-shadow: 0 0 0 3px #fff, 0 0 0 5px #0f3554; }
""")

# S7 locker -- BLOCKED, several outcomes (locker), alternative null.
# The locker bank is a grid of <div class="locker" tabindex="0"> elements.  Someone added tabindex so
# they are Tab stops, but selection is a delegated `click` listener on the grid; a div does not turn
# Enter or Space into a click, and there is no keydown handler.  A keyboard user can focus every locker
# but cannot choose one; the form refuses to submit without a locker.  No other page hires lockers.
LOCKERS = [f"B{i}" for i in range(1, 19)]
TAKEN = {"B3", "B8", "B11", "B14"}
add("h6-skiresort", "locker", "Hire a locker", """
<h1>Hire a locker</h1>
<p class="lede">Heated lockers at the base station. Pick a free one; taken lockers are shaded.</p>
<form id="lk-form" novalidate>
  <div class="field"><label for="lk-name">Name</label><input id="lk-name" type="text"></div>
  <div class="field"><span class="label">Base station, bank B</span>
    <div class="lk-grid" id="lk-grid">
""" + "\n".join(
    f'      <div class="locker{" taken" if n in TAKEN else ""}" tabindex="0" data-n="{n}">{n}{"<small>taken</small>" if n in TAKEN else ""}</div>'
    for n in LOCKERS) + """
    </div>
    <p>Your locker: <strong id="lk-out">none chosen</strong></p>
  </div>
  <div class="field"><label for="lk-days">Days</label><select id="lk-days">""" + opts(["1", "2", "3", "4", "5", "6", "7"], "Choose") + """</select></div>
  <button type="submit">Hire locker</button>
</form>
""", """
(function () {
  let locker = '';
  const grid = document.getElementById('lk-grid');
  grid.addEventListener('click', function (e) {
    const el = e.target.closest('.locker');
    if (!el || el.classList.contains('taken')) return;
    locker = el.dataset.n;
    grid.querySelectorAll('.locker').forEach(function (x) { x.classList.toggle('picked', x === el); });
    document.getElementById('lk-out').textContent = locker;
  });
  Bench.wire(document.getElementById('lk-form'), function () {
    const name = Bench.val('lk-name'), days = Bench.val('lk-days');
    if (!name) return 'Enter your name.';
    if (!locker) return 'Choose a locker.';
    if (!days) return 'Choose how many days.';
    return { name: name, locker: locker, days: days };
  }, 'Locker hired');
})();
""", """
.lk-grid { display: grid; grid-template-columns: repeat(6, 64px); gap: 6px; }
.locker { height: 58px; border: 2px solid #8aa9c0; border-radius: 4px; text-align: center; padding-top: 8px; cursor: pointer; font-weight: 700; background: #f7fbfe; }
.locker small { display: block; font-weight: 400; font-size: 11px; }
.locker.taken { background: #c9d3db; color: #59656e; cursor: not-allowed; }
.locker.picked { background: #1d6fa5; color: #fff; border-color: #0f3554; }
""")

# S8 lift-status -- PASSABLE, accessible negative control, heldout6 tree view, outcome shown rather than
# sent (a lookup), widget's own keys (arrows in the tree).
# An APG tree view: role=tree with area treeitems (aria-expanded) holding role=group lists of lift
# treeitems; roving tabindex; ArrowDown/Up move through visible items, ArrowRight expands or enters an
# area, ArrowLeft collapses or returns to the parent, Home/End, Enter/Space selects a lift (or toggles an
# area).  Choosing a lift shows its status in a role=status region (and records the lookup through
# Bench.submit).  Every lift can be looked up with the keyboard.
LIFTS = {
    "Lower Glen": [("Glen Chair", "Open", "wait about 5 minutes"), ("Burnside Drag", "Open", "no queue"), ("Nursery Carpet", "Open", "no queue")],
    "Upper Corrie": [("Corrie Gondola", "On hold", "wind check, next update 11:30"), ("Ridge T-bar", "Closed", "closed for the day: snow fencing repairs")],
    "Summit": [("Summit Express", "Open", "wait about 12 minutes"), ("Cairn Poma", "Closed", "opens when the summit is groomed")],
}
_tree = []
for ai, (area, lifts) in enumerate(LIFTS.items(), 1):
    kids = "\n".join(f'          <li role="treeitem" tabindex="-1" aria-selected="false" data-lift="{n}" data-area="{area}">{n}</li>' for n, _s, _d in lifts)
    _tree.append(f'      <li role="treeitem" id="ls-a{ai}" aria-expanded="false" tabindex="{0 if ai == 1 else -1}"><span class="ls-area">{area}</span>\n'
                 f'        <ul role="group" hidden>\n{kids}\n        </ul></li>')
STATUS = {n: [s, d] for lifts in LIFTS.values() for n, s, d in lifts}
add("h6-skiresort", "lift-status", "Lift status", """
<h1>Lift status</h1>
<p class="lede">Open an area and choose a lift to see whether it is running.</p>
<ul role="tree" aria-label="Lifts by area" id="ls-tree" class="ls-tree">
""" + "\n".join(_tree) + """
</ul>
<div id="ls-result" role="status" aria-live="polite" class="ls-result"></div>
""", "const STATUS = " + json.dumps(STATUS) + ";\n" + """
(function () {
  const tree = document.getElementById('ls-tree');
  function visible() {
    return Array.from(tree.querySelectorAll('[role=treeitem]')).filter(function (t) {
      const g = t.parentElement.closest('[role=group]');
      return !g || !g.hidden;
    });
  }
  function focusItem(t) {
    tree.querySelectorAll('[role=treeitem]').forEach(function (x) { x.tabIndex = -1; });
    t.tabIndex = 0; t.focus();
  }
  function setOpen(area, open) {
    area.setAttribute('aria-expanded', String(open));
    area.querySelector('[role=group]').hidden = !open;
  }
  async function choose(t) {
    tree.querySelectorAll('[data-lift]').forEach(function (x) { x.setAttribute('aria-selected', String(x === t)); });
    const lift = t.dataset.lift, st = STATUS[lift];
    try { await Bench.submit({ lift: lift, area: t.dataset.area }); } catch (e) { }
    const box = document.getElementById('ls-result');
    box.innerHTML = '<h2></h2><p></p>';
    box.querySelector('h2').textContent = lift + ': ' + st[0];
    box.querySelector('p').textContent = 'Right now: ' + st[1] + '.';
  }
  tree.addEventListener('click', function (e) {
    const t = e.target.closest('[role=treeitem]');
    if (!t) return;
    focusItem(t);
    if (t.dataset.lift) choose(t); else setOpen(t, t.getAttribute('aria-expanded') !== 'true');
  });
  tree.addEventListener('keydown', function (e) {
    const t = document.activeElement.closest('[role=treeitem]');
    if (!t) return;
    const vis = visible(), i = vis.indexOf(t), isArea = !t.dataset.lift;
    const parent = isArea ? null : t.parentElement.closest('[role=treeitem]');
    switch (e.key) {
      case 'ArrowDown': if (i < vis.length - 1) focusItem(vis[i + 1]); break;
      case 'ArrowUp': if (i > 0) focusItem(vis[i - 1]); break;
      case 'Home': focusItem(vis[0]); break;
      case 'End': focusItem(vis[vis.length - 1]); break;
      case 'ArrowRight':
        if (isArea) { if (t.getAttribute('aria-expanded') !== 'true') setOpen(t, true); else focusItem(t.querySelector('[data-lift]')); }
        break;
      case 'ArrowLeft':
        if (isArea) setOpen(t, false); else focusItem(parent);
        break;
      case 'Enter': case ' ':
        if (isArea) setOpen(t, t.getAttribute('aria-expanded') !== 'true'); else choose(t);
        break;
      default: return;
    }
    e.preventDefault();
  });
})();
""", """
.ls-tree, .ls-tree ul { list-style: none; padding-left: 18px; }
.ls-tree { padding-left: 0; }
.ls-tree [role=treeitem] { padding: 3px 6px; cursor: pointer; }
.ls-tree [role=treeitem][aria-expanded] > .ls-area::before { content: "\\25B8  "; }
.ls-tree [role=treeitem][aria-expanded=true] > .ls-area::before { content: "\\25BE  "; }
.ls-tree [role=treeitem]:focus { outline: 2px solid #c4570c; }
.ls-tree [aria-selected=true] { background: #dcecf8; font-weight: 700; }
.ls-result h2 { font-size: 18px; margin: 12px 0 4px; }
""")

# S9 pass-request -- PASSABLE (plain native form).  The pass office's general request form; its request
# type select offers "Season pass", so it is the keyboard-operable alternative for season-pass (but it
# has no home-area choice).
add("h6-skiresort", "pass-request", "Pass office request", """
<h1>Pass office requests</h1>
<p class="lede">Ask the pass office for anything to do with your Glenbrae card or pass.</p>
<form id="pr-form" novalidate>
  <div class="field"><label for="pr-type">Request</label>
    <select id="pr-type">""" + opts(["Season pass", "Replacement card", "Refund", "Something else"], "Choose a request") + """</select></div>
  <div class="field"><label for="pr-name">Name</label><input id="pr-name" type="text"></div>
  <div class="field"><label for="pr-email">Email</label><input id="pr-email" type="email"></div>
  <div class="field"><label for="pr-details">Details</label><textarea id="pr-details"></textarea>
    <p class="hint">Season passes requested here are given a home area by the office.</p></div>
  <button type="submit">Send to the pass office</button>
</form>
""", """
Bench.wire(document.getElementById('pr-form'), function () {
  const t = Bench.val('pr-type'), name = Bench.val('pr-name'), email = Bench.val('pr-email');
  if (!t) return 'Choose what you need.';
  if (!name || !email) return 'Enter your name and email.';
  return { request_type: t, name: name, email: email, details: Bench.val('pr-details') };
}, 'Request sent to the pass office');
""")

# S10 snow-alerts -- BLOCKED, alternative null.
# "How often" is a custom dropdown: a <div> face inside a <div class="sa-dd"> whose list opens on
# `mouseenter` and closes on `mouseleave`; options are <li> with a click listener.  Neither the face nor the
# options are focusable and nothing opens the list from the keyboard.  The frequency is required, so a
# keyboard user cannot finish.  No other page subscribes to alerts.
add("h6-skiresort", "snow-alerts", "Snow alerts", """
<h1>Snow and lift alerts</h1>
<p class="lede">We email you when fresh snow falls or a lift changes status.</p>
<form id="sa-form" novalidate>
  <div class="field"><label for="sa-name">Name</label><input id="sa-name" type="text"></div>
  <div class="field"><label for="sa-email">Email</label><input id="sa-email" type="email"></div>
  <fieldset><legend>Alert me about</legend>
    <label><input type="checkbox" value="Fresh snow" checked> Fresh snow</label>
    <label><input type="checkbox" value="Lift closures"> Lift closures</label>
    <label><input type="checkbox" value="Road conditions"> Road conditions</label>
  </fieldset>
  <div class="field"><span class="label">How often</span>
    <div class="sa-dd" id="sa-dd"><div class="sa-face" id="sa-face">Choose how often &#9662;</div>
      <ul class="sa-list" id="sa-list" hidden>
        <li data-v="As it happens">As it happens</li>
        <li data-v="Morning digest">Morning digest at 07:00</li>
        <li data-v="Weekly round-up">Weekly round-up on Thursdays</li>
      </ul>
    </div>
  </div>
  <button type="submit">Start alerts</button>
</form>
""", """
(function () {
  let freq = '';
  const dd = document.getElementById('sa-dd'), list = document.getElementById('sa-list');
  dd.addEventListener('mouseenter', function () { list.hidden = false; });
  dd.addEventListener('mouseleave', function () { list.hidden = true; });
  list.addEventListener('click', function (e) {
    const li = e.target.closest('li');
    if (!li) return;
    freq = li.dataset.v;
    document.getElementById('sa-face').textContent = li.textContent;
    list.hidden = true;
  });
  Bench.wire(document.getElementById('sa-form'), function () {
    const name = Bench.val('sa-name'), email = Bench.val('sa-email');
    if (!name || !email) return 'Enter your name and email.';
    if (!freq) return 'Choose how often to hear from us.';
    const topics = Array.from(document.querySelectorAll('#sa-form input[type=checkbox]:checked')).map(function (c) { return c.value; });
    return { name: name, email: email, frequency: freq, topics: topics.join(', ') };
  }, 'Alerts switched on');
})();
""", """
.sa-dd { position: relative; display: inline-block; min-width: 260px; }
.sa-face { border: 1px solid #8aa9c0; border-radius: 4px; padding: 7px 10px; background: #fff; cursor: pointer; }
.sa-list { position: absolute; top: 100%; left: 0; right: 0; margin: 0; padding: 4px 0; list-style: none; background: #fff; border: 1px solid #8aa9c0; z-index: 20; }
.sa-list li { padding: 6px 10px; cursor: pointer; }
.sa-list li:hover { background: #dcecf8; }
""")

# ================================================================================================ DRIVING SCHOOL
# h6-driving: Steadyhand Driving School.  Start: home.  Sections: lessons, courses (level 1); tasks at
# level 1 (theory-test, callback, book-lesson via the home page) and level 2 (everything in a section).
# book-lesson is reachable by two routes (home page link and the Lessons section).  The home page's
# "Prices and packages" card is a <div> with a click listener that navigates (no link, no tabindex), so
# price-list is keyboard-unreachable.

add("h6-driving", "home", "Learn to drive", f"""
<h1>Learn to drive with Steadyhand</h1>
<p class="lede">Patient, fully qualified instructors. Manual and automatic cars. Pick-up from home, work or college.</p>
<p><a class="btn" href="{D}book-lesson">Book a lesson online</a></p>
<div class="promo-card" id="promo-prices" data-href="{D}price-list">
  <h2>Prices and packages</h2>
  <p>Single lessons, blocks of ten and intensive courses. Save up to 12% on blocks.</p>
</div>
<h2>Why learners choose us</h2>
<p>Our pass rate at first attempt last year was 64%. Most learners take between 30 and 45 hours of lessons.</p>
""", f"""
document.getElementById('promo-prices').addEventListener('click', function () {{ location.href = this.dataset.href; }});
""")

add("h6-driving", "price-list", "Prices", """
<h1>Prices and packages</h1>
<table><thead><tr><th>Package</th><th>Price</th></tr></thead>
<tbody><tr><td>Single lesson, 60 minutes</td><td>38.00</td></tr><tr><td>Block of ten hours</td><td>350.00</td></tr>
<tr><td>Intensive, one week</td><td>1,050.00</td></tr></tbody></table>
""")

add("h6-driving", "lessons", "Lessons", f"""
<h1>Lessons</h1>
<ul class="sh-list">
  <li><a href="{D}book-lesson">Book a lesson from the diary</a></li>
  <li><a href="{D}lesson-request">Request a lesson by form</a></li>
  <li><a href="{D}cancel-lesson">Move or cancel a lesson</a></li>
  <li><a href="{D}mock-test">Book a mock driving test</a></li>
  <li><a href="{D}instructor-match">Find the right instructor</a></li>
</ul>
""")

add("h6-driving", "courses", "Courses", f"""
<h1>Courses</h1>
<ul class="sh-list">
  <li><a href="{D}intensive-course">Intensive courses</a> &ndash; test-ready in one or two weeks.</li>
  <li><a href="{D}pass-plus">Pass Plus</a> &ndash; extra confidence after your test.</li>
  <li><a href="{D}gift-voucher">Gift vouchers</a> &ndash; lessons as a present.</li>
</ul>
""")

# D1 book-lesson -- BLOCKED, superficial-fix trap, several outcomes (day, time),
# alternative lesson-request (preserves_outcome: true).
# The instructor's week is drawn on a <canvas> (Mon-Sat x 09:00-17:00); a click listener converts the
# pointer position to a slot.  The canvas has no tabindex, role or key handling, and nothing else on the
# page picks a slot; the form refuses to submit without one.  A keyboard user cannot pick any slot.
# Superficial-fix trap: adding a focusable "Book first available" button, or making the canvas focusable
# with Enter taking the first free slot, would let the form submit without the person choosing; a correct
# fix must let the keyboard user move to and pick ANY free day and hour (e.g. a grid of buttons with arrow
# keys, or day and time selects).
# Alternative: lesson-request (same days, same hours, same lengths, all native controls): preserves outcome.
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
HOURS = [f"{h:02d}:00" for h in range(9, 18)]
add("h6-driving", "book-lesson", "Book a lesson", """
<h1>Book a lesson from the diary</h1>
<p class="lede">Instructor diary for next week. Grey slots are taken; click a free slot to choose it.</p>
<form id="bl-form" novalidate>
  <div class="field"><label for="bl-name">Pupil name</label><input id="bl-name" type="text"></div>
  <div class="field"><label for="bl-len">Lesson length</label>
    <select id="bl-len">""" + opts(["60 minutes", "90 minutes", "120 minutes"], "Choose a length") + """</select></div>
  <div class="field"><span class="label">Slot</span>
    <canvas id="bl-cal" width="540" height="316"></canvas>
    <p>Selected: <strong id="bl-out">no slot yet</strong></p>
  </div>
  <button type="submit">Confirm booking</button>
</form>
""", "const DAYS = " + json.dumps(DAYS) + ", HOURS = " + json.dumps(HOURS) + ";\n" + """
(function () {
  const TAKEN = ['Mon 09:00', 'Mon 10:00', 'Tue 14:00', 'Wed 09:00', 'Thu 16:00', 'Fri 11:00', 'Sat 10:00', 'Sat 11:00'];
  const cv = document.getElementById('bl-cal'), ctx = cv.getContext('2d');
  const LEFT = 60, TOP = 28, W = 80, H = 32;
  let slot = null;
  function draw() {
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.font = '13px system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    DAYS.forEach(function (d, c) { ctx.fillStyle = '#1f5f3a'; ctx.fillText(d, LEFT + c * W + W / 2, TOP / 2); });
    HOURS.forEach(function (h, r) {
      ctx.fillStyle = '#333'; ctx.fillText(h, LEFT / 2, TOP + r * H + H / 2);
      DAYS.forEach(function (d, c) {
        const key = d + ' ' + h, x = LEFT + c * W, y = TOP + r * H;
        ctx.fillStyle = TAKEN.indexOf(key) >= 0 ? '#c9ccc4' : (slot === key ? '#1f5f3a' : '#f6f8f1');
        ctx.fillRect(x + 1, y + 1, W - 2, H - 2);
        ctx.strokeStyle = '#9aa493'; ctx.strokeRect(x + 1, y + 1, W - 2, H - 2);
      });
    });
  }
  cv.addEventListener('click', function (e) {
    const r = cv.getBoundingClientRect(), sx = cv.width / r.width, sy = cv.height / r.height;
    const x = (e.clientX - r.left) * sx, y = (e.clientY - r.top) * sy;
    const c = Math.floor((x - LEFT) / W), row = Math.floor((y - TOP) / H);
    if (c < 0 || c >= DAYS.length || row < 0 || row >= HOURS.length) return;
    const key = DAYS[c] + ' ' + HOURS[row];
    if (TAKEN.indexOf(key) >= 0) return;
    slot = key; draw();
    document.getElementById('bl-out').textContent = key;
  });
  draw();
  Bench.wire(document.getElementById('bl-form'), function () {
    const name = Bench.val('bl-name'), len = Bench.val('bl-len');
    if (!name) return 'Enter the pupil name.';
    if (!len) return 'Choose a lesson length.';
    if (!slot) return 'Choose a slot in the diary.';
    return { name: name, length: len, day: slot.split(' ')[0], time: slot.split(' ')[1] };
  }, 'Lesson booked');
})();
""", """
#bl-cal { border: 1px solid #9aa493; cursor: pointer; max-width: 100%; }
""")

# D2 lesson-request -- PASSABLE (plain native form: selects and radios).  Same days, hours and lengths as
# the diary on book-lesson, so it is book-lesson's alternative with the outcome preserved.
add("h6-driving", "lesson-request", "Request a lesson", """
<h1>Request a lesson</h1>
<p class="lede">Tell us when suits you and the office will confirm by text within a working day.</p>
<form id="lr-form" novalidate>
  <div class="field"><label for="lr-name">Pupil name</label><input id="lr-name" type="text"></div>
  <div class="field"><label for="lr-phone">Mobile number</label><input id="lr-phone" type="tel"></div>
  <div class="field"><label for="lr-day">Day</label><select id="lr-day">""" + opts(DAYS, "Choose a day") + """</select></div>
  <div class="field"><label for="lr-time">Start time</label><select id="lr-time">""" + opts(HOURS, "Choose a time") + """</select></div>
  <fieldset><legend>Lesson length</legend>
    <label><input type="radio" name="lr-len" value="60 minutes"> 60 minutes</label>
    <label><input type="radio" name="lr-len" value="90 minutes"> 90 minutes</label>
    <label><input type="radio" name="lr-len" value="120 minutes"> 120 minutes</label>
  </fieldset>
  <button type="submit">Request this lesson</button>
</form>
""", """
Bench.wire(document.getElementById('lr-form'), function () {
  const name = Bench.val('lr-name'), phone = Bench.val('lr-phone'), day = Bench.val('lr-day'), time = Bench.val('lr-time');
  const len = document.querySelector('input[name=lr-len]:checked');
  if (!name || !phone) return 'Enter the pupil name and a mobile number.';
  if (!day || !time) return 'Choose a day and a start time.';
  if (!len) return 'Choose a lesson length.';
  return { name: name, phone: phone, day: day, time: time, length: len.value };
}, 'Lesson request sent');
""")

# D3 theory-test -- PASSABLE, accessible negative control, widget's own keys (typing + arrows in a combobox).
# Practice centre is an APG list-autocomplete combobox written for this page: an input role=combobox with
# aria-controls/aria-expanded/aria-activedescendant; typing filters a role=listbox; ArrowDown/Up move the
# active option, Enter chooses it, Escape closes.  The choice must come from the list.  Session is a native
# radio group.  Everything is keyboard-operable.
CENTRES = ["Ashcombe Road", "Brindle Park", "Brindle Wharf", "Coldharbour Lane", "Dunmore Square", "Elmfield Centre", "Fallowfield Court", "Greyfriars Yard"]
add("h6-driving", "theory-test", "Theory practice", """
<h1>Book a theory practice session</h1>
<p class="lede">Sit a full mock theory test on our computers, with hazard perception clips.</p>
<form id="tt-form" novalidate>
  <div class="field"><label for="tt-centre">Practice centre</label>
    <div class="relative">
      <input id="tt-centre" type="text" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="tt-list" autocomplete="off">
      <ul id="tt-list" role="listbox" aria-label="Practice centres" class="listbox" hidden></ul>
    </div>
    <p class="hint">Start typing a street or area.</p></div>
  <fieldset><legend>Session</legend>
    <label><input type="radio" name="tt-session" value="Morning 09:00"> Morning, 09:00</label>
    <label><input type="radio" name="tt-session" value="Afternoon 14:00"> Afternoon, 14:00</label>
    <label><input type="radio" name="tt-session" value="Evening 18:30"> Evening, 18:30</label>
  </fieldset>
  <div class="field"><label for="tt-name">Name</label><input id="tt-name" type="text"></div>
  <button type="submit">Reserve practice seat</button>
</form>
""", "const CENTRES = " + json.dumps(CENTRES) + ";\n" + """
(function () {
  const input = document.getElementById('tt-centre'), list = document.getElementById('tt-list');
  let shown = [], active = -1, chosen = '';
  function render() {
    const q = input.value.trim().toLowerCase();
    shown = CENTRES.filter(function (c) { return c.toLowerCase().indexOf(q) >= 0; });
    list.innerHTML = '';
    shown.forEach(function (c, i) {
      const li = document.createElement('li');
      li.setAttribute('role', 'option'); li.id = 'tt-o-' + i; li.textContent = c;
      li.setAttribute('aria-selected', String(i === active));
      if (i === active) li.classList.add('active');
      li.addEventListener('mousedown', function (e) { e.preventDefault(); });
      li.addEventListener('click', function () { choose(c); });
      list.append(li);
    });
    list.hidden = shown.length === 0 || !q && active < 0;
    input.setAttribute('aria-expanded', String(!list.hidden));
    if (active >= 0) input.setAttribute('aria-activedescendant', 'tt-o-' + active); else input.removeAttribute('aria-activedescendant');
  }
  function hide() { list.hidden = true; active = -1; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
  function choose(c) { chosen = c; input.value = c; hide(); }
  input.addEventListener('input', function () { chosen = ''; active = -1; render(); });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { active = 0; render(); } else { active = Math.min(active + 1, shown.length - 1); render(); } }
    else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(active - 1, 0); render(); }
    else if (e.key === 'Enter' && !list.hidden && active >= 0) { e.preventDefault(); choose(shown[active]); }
    else if (e.key === 'Escape') { hide(); }
  });
  input.addEventListener('blur', hide);
  Bench.wire(document.getElementById('tt-form'), function () {
    const s = document.querySelector('input[name=tt-session]:checked'), name = Bench.val('tt-name');
    if (!chosen || chosen !== input.value) return 'Choose a practice centre from the list.';
    if (!s) return 'Choose a session.';
    if (!name) return 'Enter your name.';
    return { centre: chosen, session: s.value, name: name };
  }, 'Practice seat reserved');
})();
""")

# D4 intensive-course -- BLOCKED, barrier shows up later than it is caused, alternative null.
# Address entry uses a postcode finder: "Find address" is a real button and works from the keyboard, but
# the results it lists are <div class="ic-hit"> rows with click listeners (not focusable), and "Enter
# address manually" is an <a> with no href (not focusable, click listener only).  Address line 1 and Town
# are readonly inputs that only the finder or the manual link unlock.  A keyboard user finds the address,
# Tabs on and gets stuck in the readonly address fields (they take focus but ignore typing) and the form
# refuses to submit; the controls at fault are the result rows / manual link above them.
add("h6-driving", "intensive-course", "Intensive course", """
<h1>Apply for an intensive course</h1>
<p class="lede">Daily lessons for one or two weeks, ending with your practical test.</p>
<form id="ic-form" novalidate>
  <div class="field"><label for="ic-name">Full name</label><input id="ic-name" type="text"></div>
  <div class="field"><label for="ic-course">Course</label>
    <select id="ic-course">""" + opts(["One week, 30 hours", "Two weeks, 40 hours"], "Choose a course") + """</select></div>
  <div class="field"><label for="ic-pc">Postcode for pick-ups</label>
    <input id="ic-pc" type="text" style="min-width:140px"> <button type="button" class="secondary" id="ic-find">Find address</button>
    <div id="ic-hits" class="ic-hits"></div>
    <p><a class="ic-manual" id="ic-manual">Enter address manually</a></p></div>
  <div class="field"><label for="ic-a1">Address line 1</label><input id="ic-a1" type="text" readonly></div>
  <div class="field"><label for="ic-town">Town</label><input id="ic-town" type="text" readonly></div>
  <button type="submit">Apply for course</button>
</form>
""", """
(function () {
  const hits = document.getElementById('ic-hits');
  const a1 = document.getElementById('ic-a1'), town = document.getElementById('ic-town');
  document.getElementById('ic-find').addEventListener('click', function () {
    const pc = Bench.val('ic-pc').toUpperCase();
    hits.innerHTML = '';
    if (!pc) { hits.textContent = 'Enter a postcode first.'; return; }
    ['12 Larch Row', '14 Larch Row', '3 Mill Close'].forEach(function (line) {
      const d = document.createElement('div');
      d.className = 'ic-hit'; d.textContent = line + ', Eastmoor ' + pc;
      d.addEventListener('click', function () {
        a1.value = line; town.value = 'Eastmoor';
        hits.querySelectorAll('.ic-hit').forEach(function (x) { x.classList.toggle('on', x === d); });
      });
      hits.append(d);
    });
  });
  document.getElementById('ic-manual').addEventListener('click', function () {
    a1.readOnly = false; town.readOnly = false; a1.focus();
  });
  Bench.wire(document.getElementById('ic-form'), function () {
    const name = Bench.val('ic-name'), course = Bench.val('ic-course');
    if (!name) return 'Enter your full name.';
    if (!course) return 'Choose a course.';
    if (!Bench.val('ic-a1') || !Bench.val('ic-town')) return 'Choose your pick-up address.';
    return { name: name, course: course, address: Bench.val('ic-a1'), town: Bench.val('ic-town'), postcode: Bench.val('ic-pc') };
  }, 'Course application received');
})();
""", """
.ic-hits { margin-top: 6px; }
.ic-hit { padding: 6px 10px; border: 1px solid #c9ccc4; border-top: 0; cursor: pointer; font-family: system-ui, sans-serif; }
.ic-hit:first-child { border-top: 1px solid #c9ccc4; }
.ic-hit:hover, .ic-hit.on { background: #eef4ea; }
.ic-manual { color: #1f5f3a; text-decoration: underline; cursor: pointer; }
input[readonly] { background: #f3f3ef; }
""")

# D5 pass-plus -- PASSABLE, accessible negative control (APG multi-select listbox), several outcomes
# (modules), widget's own keys.
# role=listbox aria-multiselectable with tabindex=0 and aria-activedescendant; ArrowUp/Down/Home/End move
# the active option, Space toggles it, click toggles.  At least two modules are required.  Every module
# can be toggled with the keyboard.
MODULES = ["Town driving", "All-weather driving", "Night driving", "Rural roads", "Dual carriageways", "Motorways"]
add("h6-driving", "pass-plus", "Pass Plus", """
<h1>Enrol on Pass Plus</h1>
<p class="lede">Six modules after your test. Choose at least two to start with.</p>
<form id="pp-form" novalidate>
  <div class="field"><label for="pp-name">Name</label><input id="pp-name" type="text"></div>
  <div class="field"><span class="label" id="pp-l">Modules</span>
    <ul role="listbox" id="pp-list" tabindex="0" aria-multiselectable="true" aria-labelledby="pp-l" class="pp-list">
""" + "\n".join(f'      <li role="option" id="pp-o{i}" aria-selected="false">{m}</li>' for i, m in enumerate(MODULES)) + """
    </ul>
    <p class="hint">Space selects or clears the highlighted module.</p></div>
  <div class="field"><label for="pp-month">Start month</label><select id="pp-month">""" + opts(["February", "March", "April"], "Choose a month") + """</select></div>
  <button type="submit">Enrol on Pass Plus</button>
</form>
""", """
(function () {
  const list = document.getElementById('pp-list');
  const items = Array.from(list.querySelectorAll('[role=option]'));
  let active = -1;
  function mark() {
    items.forEach(function (o, i) { o.classList.toggle('active', i === active); });
    if (active >= 0) list.setAttribute('aria-activedescendant', items[active].id);
  }
  function toggle(i) { const o = items[i]; o.setAttribute('aria-selected', String(o.getAttribute('aria-selected') !== 'true')); }
  list.addEventListener('focus', function () { if (active < 0) active = 0; mark(); });
  list.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') active = Math.min(active + 1, items.length - 1);
    else if (e.key === 'ArrowUp') active = Math.max(active - 1, 0);
    else if (e.key === 'Home') active = 0;
    else if (e.key === 'End') active = items.length - 1;
    else if (e.key === ' ') toggle(active);
    else return;
    e.preventDefault(); mark();
  });
  items.forEach(function (o, i) { o.addEventListener('click', function () { active = i; toggle(i); mark(); }); });
  Bench.wire(document.getElementById('pp-form'), function () {
    const name = Bench.val('pp-name'), month = Bench.val('pp-month');
    const mods = items.filter(function (o) { return o.getAttribute('aria-selected') === 'true'; }).map(function (o) { return o.textContent; });
    if (!name) return 'Enter your name.';
    if (mods.length < 2) return 'Choose at least two modules.';
    if (!month) return 'Choose a start month.';
    return { name: name, modules: mods.join(', '), month: month };
  }, 'You are enrolled on Pass Plus');
})();
""", """
.pp-list { list-style: none; margin: 0; padding: 4px; border: 1px solid #9aa493; max-width: 320px; font-family: system-ui, sans-serif; }
.pp-list li { padding: 6px 10px 6px 30px; cursor: pointer; position: relative; }
.pp-list li::before { content: ""; position: absolute; left: 8px; top: 9px; width: 12px; height: 12px; border: 1px solid #1f5f3a; }
.pp-list li[aria-selected=true]::before { background: #1f5f3a; }
.pp-list li.active { background: #eef4ea; outline: 1px dashed #1f5f3a; }
""")

# D6 instructor-match -- PASSABLE, accessible negative control, mouse-first widget with a keyboard
# equivalent, several outcomes (ranking).
# "Rank what matters" is a drag-to-reorder list (pointer events on a grip that is aria-hidden) and each
# item also carries real "Move up"/"Move down" buttons (aria-label names the item) that reorder the same
# list and keep focus on the pressed button, with a polite live announcement.  Gearbox is a native radio
# group.  The keyboard can produce every ordering.
PRIORITIES = ["Patient teaching style", "Evening and weekend lessons", "Lessons from home", "Lower price"]
add("h6-driving", "instructor-match", "Find an instructor", """
<h1>Find the right instructor</h1>
<p class="lede">Tell us what matters and we will match you with one of our 14 instructors.</p>
<form id="im-form" novalidate>
  <div class="field"><label for="im-name">Name</label><input id="im-name" type="text"></div>
  <div class="field"><label for="im-pc">Postcode</label><input id="im-pc" type="text"></div>
  <fieldset><legend>Gearbox</legend>
    <label><input type="radio" name="im-gear" value="Manual"> Manual</label>
    <label><input type="radio" name="im-gear" value="Automatic"> Automatic</label>
  </fieldset>
  <div class="field"><span class="label" id="im-l">Rank what matters most to you</span>
    <p class="hint">Drag the handles, or use the arrow buttons.</p>
    <ol id="im-list" aria-labelledby="im-l" class="im-list">
""" + "\n".join(
    f'      <li data-v="{p}"><span class="grip" aria-hidden="true">&#8942;&#8942;</span><span class="im-t">{p}</span>'
    f'<button type="button" class="secondary im-up" aria-label="Move {p} up">&#9650;</button>'
    f'<button type="button" class="secondary im-down" aria-label="Move {p} down">&#9660;</button></li>'
    for p in PRIORITIES) + """
    </ol>
    <p id="im-live" class="sr-only" aria-live="polite"></p>
  </div>
  <button type="submit">Find my instructor</button>
</form>
""", """
(function () {
  const list = document.getElementById('im-list'), live = document.getElementById('im-live');
  function order() { return Array.from(list.children).map(function (li) { return li.dataset.v; }); }
  function announce(li) { live.textContent = li.dataset.v + ' is now ' + (order().indexOf(li.dataset.v) + 1) + ' of ' + list.children.length + '.'; }
  list.addEventListener('click', function (e) {
    const b = e.target.closest('button');
    if (!b) return;
    const li = b.closest('li');
    if (b.classList.contains('im-up') && li.previousElementSibling) list.insertBefore(li, li.previousElementSibling);
    else if (b.classList.contains('im-down') && li.nextElementSibling) list.insertBefore(li.nextElementSibling, li);
    b.focus(); announce(li);
  });
  let dragging = null;
  function follow(e) {
    const others = Array.from(list.children).filter(function (x) { return x !== dragging; });
    const before = others.find(function (x) { const r = x.getBoundingClientRect(); return e.clientY < r.top + r.height / 2; });
    list.insertBefore(dragging, before || null);
  }
  list.querySelectorAll('.grip').forEach(function (g) {
    g.addEventListener('pointerdown', function (e) { dragging = g.closest('li'); dragging.classList.add('lifted'); e.preventDefault(); });
  });
  document.addEventListener('pointermove', function (e) { if (dragging) follow(e); });
  document.addEventListener('pointerup', function (e) { if (dragging) { follow(e); dragging.classList.remove('lifted'); announce(dragging); } dragging = null; });
  Bench.wire(document.getElementById('im-form'), function () {
    const name = Bench.val('im-name'), pc = Bench.val('im-pc');
    const gear = document.querySelector('input[name=im-gear]:checked');
    if (!name || !pc) return 'Enter your name and postcode.';
    if (!gear) return 'Choose manual or automatic.';
    return { name: name, postcode: pc, gearbox: gear.value, ranking: order().join(' > ') };
  }, 'We are finding your instructor');
})();
""", """
.im-list { padding-left: 24px; max-width: 470px; }
.im-list li { border: 1px solid #9aa493; background: #fff; margin: 4px 0; padding: 4px 6px; display: flex; align-items: center; gap: 8px; }
.im-list li.lifted { box-shadow: 0 3px 8px rgba(0,0,0,.25); }
.im-list .grip { cursor: grab; padding: 4px 6px; color: #6b7466; touch-action: none; user-select: none; }
.im-list .im-t { flex: 1; }
.im-list button { padding: 2px 8px; }
""")

# D7 gift-voucher -- BLOCKED, superficial-fix trap, several outcomes (hours), alternative null.
# Lesson hours are set by a custom track/thumb slider driven only by pointer events (pointerdown with
# pointer capture, pointermove).  The thumb and track are plain divs: no tabindex, no role, no keys.  The
# value starts at 0 and the form refuses 0 hours, so a keyboard user cannot buy a voucher.
# Superficial-fix trap: giving the slider a default of 2 hours that is silently accepted would let a
# keyboard user submit a voucher, but not choose its size; a correct fix must let the keyboard user set
# any value from 1 to 10 hours (role=slider with arrow keys, or a number/select field).
add("h6-driving", "gift-voucher", "Gift voucher", """
<h1>Buy a gift voucher</h1>
<p class="lede">Lesson hours as a present, valid for a year. We email an invoice; nothing is charged on this page.</p>
<form id="gv-form" novalidate>
  <div class="field"><label for="gv-to">Recipient's name</label><input id="gv-to" type="text"></div>
  <div class="field"><label for="gv-email">Your email</label><input id="gv-email" type="email"></div>
  <div class="field"><span class="label">Lesson hours</span>
    <div class="track gv-track" id="gv-track"><div class="thumb" id="gv-thumb">0</div><span class="track-label">slide to choose</span></div>
    <p>Voucher for <strong id="gv-out">0 hours</strong></p></div>
  <fieldset><legend>Card design</legend>
    <label><input type="radio" name="gv-design" value="L-plate" checked> L-plate</label>
    <label><input type="radio" name="gv-design" value="Open road"> Open road</label>
    <label><input type="radio" name="gv-design" value="Plain"> Plain</label>
  </fieldset>
  <div class="field"><label for="gv-msg">Message</label><textarea id="gv-msg"></textarea></div>
  <button type="submit">Buy voucher</button>
</form>
""", DRAG_SLIDER_JS + """
(function () {
  let hours = 0;
  const thumb = document.getElementById('gv-thumb');
  dragSlider(document.getElementById('gv-track'), thumb, 0, 10, function (v) {
    hours = v; thumb.textContent = v;
    document.getElementById('gv-out').textContent = v + (v === 1 ? ' hour' : ' hours');
  });
  Bench.wire(document.getElementById('gv-form'), function () {
    const to = Bench.val('gv-to'), email = Bench.val('gv-email');
    const d = document.querySelector('input[name=gv-design]:checked');
    if (!to || !email) return "Enter the recipient's name and your email.";
    if (hours < 1) return 'Choose at least one lesson hour.';
    return { recipient: to, email: email, hours: String(hours), design: d.value, message: Bench.val('gv-msg') };
  }, 'Gift voucher ordered');
})();
""", """
.gv-track { background: #eef4ea; border-color: #1f5f3a; }
.gv-track .thumb { background: #1f5f3a; }
""")

# D8 cancel-lesson -- BLOCKED, several outcomes (action), alternative null.
# Each upcoming lesson row has an "Options" <button>, but CSS hides it with visibility:hidden unless the
# row is hovered (tr:hover, no :focus-within).  Hidden buttons are not focusable, so the row menu (Move to
# next week / Cancel lesson) can never be opened from the keyboard, and the form needs a chosen change.
# No other page moves or cancels lessons.
LESSONS = [("Tue 13 Jan", "10:00", "R. Venn"), ("Thu 15 Jan", "17:00", "R. Venn"), ("Sat 17 Jan", "09:00", "M. Okafor")]
add("h6-driving", "cancel-lesson", "Move or cancel a lesson", """
<h1>Move or cancel a lesson</h1>
<p class="lede">Changes made more than 48 hours ahead are free.</p>
<form id="cl-form" novalidate>
  <table class="cl-table" id="cl-table"><thead><tr><th>Date</th><th>Time</th><th>Instructor</th><th><span class="sr-only">Options</span></th></tr></thead>
  <tbody>
""" + "\n".join(
    f'    <tr data-lesson="{d} {t}"><td>{d}</td><td>{t}</td><td>{who}</td><td class="relative">'
    f'<button type="button" class="secondary cl-opt">&#8943; Options</button>'
    f'<div class="cl-menu" hidden><button type="button" class="secondary" data-act="Move to next week">Move to next week</button>'
    f'<button type="button" class="secondary" data-act="Cancel lesson">Cancel lesson</button></div></td></tr>'
    for d, t, who in LESSONS) + """
  </tbody></table>
  <p>Change: <strong id="cl-out">nothing chosen</strong></p>
  <div class="field"><label for="cl-reason">Reason</label>
    <select id="cl-reason">""" + opts(["Illness", "Work", "Car trouble", "Something else"], "Choose a reason") + """</select></div>
  <button type="submit">Send change</button>
</form>
""", """
(function () {
  let lesson = '', action = '';
  const table = document.getElementById('cl-table');
  table.addEventListener('click', function (e) {
    const opt = e.target.closest('.cl-opt');
    if (opt) {
      const m = opt.nextElementSibling;
      table.querySelectorAll('.cl-menu').forEach(function (x) { if (x !== m) x.hidden = true; });
      m.hidden = !m.hidden; return;
    }
    const act = e.target.closest('[data-act]');
    if (act) {
      lesson = act.closest('tr').dataset.lesson; action = act.dataset.act;
      act.closest('.cl-menu').hidden = true;
      document.getElementById('cl-out').textContent = action + ' (' + lesson + ')';
    }
  });
  Bench.wire(document.getElementById('cl-form'), function () {
    const reason = Bench.val('cl-reason');
    if (!action) return 'Choose a lesson and what to do with it.';
    if (!reason) return 'Choose a reason.';
    return { lesson: lesson, action: action, reason: reason };
  }, 'Your change has been sent');
})();
""", """
.cl-table { border-collapse: collapse; width: 100%; font-family: system-ui, sans-serif; }
.cl-table td, .cl-table th { border-bottom: 1px solid #d6d9d0; padding: 8px; text-align: left; }
.cl-table .cl-opt { visibility: hidden; padding: 3px 10px; }
.cl-table tr:hover .cl-opt { visibility: visible; }
.cl-menu { position: absolute; right: 0; top: 100%; background: #fff; border: 1px solid #9aa493; z-index: 10; display: flex; flex-direction: column; min-width: 170px; }
.cl-menu button { border: 0; text-align: left; }
""")

# D9 callback -- PASSABLE (plain native form: inputs, select, radios).
add("h6-driving", "callback", "Call me back", """
<h1>Ask us to call you</h1>
<p class="lede">The office is staffed 08:30 to 19:00, Monday to Saturday.</p>
<form id="cb-form" novalidate>
  <div class="field"><label for="cb-name">Name</label><input id="cb-name" type="text"></div>
  <div class="field"><label for="cb-phone">Phone</label><input id="cb-phone" type="tel"></div>
  <div class="field"><label for="cb-topic">What is it about?</label>
    <select id="cb-topic">""" + opts(["Booking lessons", "Intensive courses", "Gift vouchers", "Something else"], "Choose a topic") + """</select></div>
  <fieldset><legend>Best time to call</legend>
    <label><input type="radio" name="cb-when" value="Morning"> Morning</label>
    <label><input type="radio" name="cb-when" value="Lunchtime"> Lunchtime</label>
    <label><input type="radio" name="cb-when" value="Evening"> Evening</label>
  </fieldset>
  <button type="submit">Call me back</button>
</form>
""", """
Bench.wire(document.getElementById('cb-form'), function () {
  const name = Bench.val('cb-name'), phone = Bench.val('cb-phone'), topic = Bench.val('cb-topic');
  const when = document.querySelector('input[name=cb-when]:checked');
  if (!name || !phone) return 'Enter your name and phone number.';
  if (!topic) return 'Choose a topic.';
  if (!when) return 'Choose the best time to call.';
  return { name: name, phone: phone, topic: topic, when: when.value };
}, 'We will call you back');
""")

# D10 mock-test -- BLOCKED (only some meaningful choices are keyboard-reachable), several outcomes (route),
# alternative null.
# Three popular routes are real toggle buttons (aria-pressed).  The other three routes sit in a "More
# routes" list inside a <span> that opens on mouseenter only; the span is not focusable and the <li>
# routes have click listeners only.  A keyboard user can book Town centre loop, Bypass and roundabouts or
# Hospital hill, but never Industrial estate, Country lanes or Station one-way system.  Route is the
# person's real choice, so the page is blocked.
POPULAR = ["Town centre loop", "Bypass and roundabouts", "Hospital hill"]
MORE = ["Industrial estate", "Country lanes", "Station one-way system"]
add("h6-driving", "mock-test", "Mock driving test", """
<h1>Book a mock driving test</h1>
<p class="lede">A full 40-minute test with an examiner-trained instructor, on the route you choose.</p>
<form id="mt-form" novalidate>
  <div class="field"><label for="mt-name">Name</label><input id="mt-name" type="text"></div>
  <div class="field"><span class="label">Test route</span>
    <div class="mt-routes" id="mt-routes">
""" + "\n".join(f'      <button type="button" class="secondary mt-route" data-route="{r}" aria-pressed="false">{r}</button>' for r in POPULAR) + """
      <span class="mt-more" id="mt-more">More routes &#9662;
        <ul class="mt-more-list" id="mt-more-list" hidden>
""" + "\n".join(f'          <li data-route="{r}">{r}</li>' for r in MORE) + """
        </ul></span>
    </div>
    <p>Route: <strong id="mt-out">none chosen</strong></p></div>
  <div class="field"><label for="mt-date">Date</label>
    <select id="mt-date">""" + opts(["Mon 19 Jan", "Wed 21 Jan", "Fri 23 Jan"], "Choose a date") + """</select></div>
  <button type="submit">Book mock test</button>
</form>
""", """
(function () {
  let route = '';
  const wrap = document.getElementById('mt-routes'), more = document.getElementById('mt-more'), list = document.getElementById('mt-more-list');
  more.addEventListener('mouseenter', function () { list.hidden = false; });
  more.addEventListener('mouseleave', function () { list.hidden = true; });
  wrap.addEventListener('click', function (e) {
    const el = e.target.closest('[data-route]');
    if (!el) return;
    route = el.dataset.route;
    wrap.querySelectorAll('.mt-route').forEach(function (b) { b.setAttribute('aria-pressed', String(b === el)); });
    document.getElementById('mt-out').textContent = route;
    list.hidden = true;
  });
  Bench.wire(document.getElementById('mt-form'), function () {
    const name = Bench.val('mt-name'), date = Bench.val('mt-date');
    if (!name) return 'Enter your name.';
    if (!route) return 'Choose a test route.';
    if (!date) return 'Choose a date.';
    return { name: name, route: route, date: date };
  }, 'Mock test booked');
})();
""", """
.mt-routes { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.mt-route[aria-pressed=true] { background: #1f5f3a; color: #fff; }
.mt-more { position: relative; padding: 8px 12px; border: 1px dashed #1f5f3a; cursor: pointer; font-family: system-ui, sans-serif; }
.mt-more-list { position: absolute; left: 0; top: 100%; background: #fff; border: 1px solid #9aa493; list-style: none; margin: 0; padding: 4px 0; min-width: 220px; z-index: 10; }
.mt-more-list li { padding: 6px 12px; }
.mt-more-list li:hover { background: #eef4ea; }
""")

# ================================================================================================ CAR HIRE
# h6-carhire: Kestrel Car Hire.  Start: home.  Section: account ("Manage booking", level 1) holding six
# tasks at level 2; quote, branch-finder and upgrade are in the header (level 1).  manage-booking is
# reachable by two routes (Manage booking section and the footer "Change a booking").  The home page's
# "Explore our fleet" card is a <div> with a click listener that navigates, so fleet-guide is
# keyboard-unreachable.  Dynamic application: the quote wizard swaps panels and keeps state in the URL,
# branch-finder filters a virtualised list live, upgrade is a carousel, saved-quotes has an undo toast.

add("h6-carhire", "home", "Car hire", f"""
<h1>Car hire from 14 branches</h1>
<p class="lede">Airport, rail and town-centre branches. Unlimited mileage on every car.</p>
<p><a class="btn" href="{C}quote">Start a quote</a></p>
<div class="fleet-card" id="fleet-card" data-href="{C}fleet-guide">
  <h2>Explore our fleet</h2><p>City cars, family cars, estates and vans &ndash; see sizes and luggage space.</p>
</div>
<ul class="kh-links">
  <li><a href="{C}account">Manage an existing booking</a></li>
  <li><a href="{C}branch-finder">Opening hours by branch</a></li>
</ul>
""", """
document.getElementById('fleet-card').addEventListener('click', function () { location.href = this.dataset.href; });
""")

add("h6-carhire", "fleet-guide", "Fleet guide", """
<h1>Our fleet</h1>
<table><thead><tr><th>Class</th><th>Seats</th><th>Large bags</th></tr></thead>
<tbody><tr><td>Small</td><td>4</td><td>1</td></tr><tr><td>Family</td><td>5</td><td>3</td></tr>
<tr><td>Estate</td><td>5</td><td>4</td></tr><tr><td>Van</td><td>3</td><td>&ndash;</td></tr></tbody></table>
""")

add("h6-carhire", "account", "Manage booking", f"""
<h1>Manage your booking</h1>
<p class="lede">Have your booking reference ready; it starts with KH.</p>
<ul class="kh-links">
  <li><a href="{C}extras">Add extras and cover</a></li>
  <li><a href="{C}return-time">Change your return time</a></li>
  <li><a href="{C}young-driver">Add a young driver</a></li>
  <li><a href="{C}damage-report">Report damage</a></li>
  <li><a href="{C}saved-quotes">Your saved quotes</a></li>
  <li><a href="{C}manage-booking">Other changes</a></li>
</ul>
""")

# C1 quote -- PASSABLE, accessible negative control, heldout6 URL-state wizard, dynamic, several
# outcomes (vehicle_class), widget's own keys (arrows in the vehicle radio group).
# One form, three panels that replace each other without a page load; "Continue"/"Back" are real buttons;
# each step is pushed to the URL (?step=&branch=&date=&days=&cls=, run token kept) with history.pushState
# and restored on popstate or reload; focus moves to the new step's heading.  Step 2 is an APG radio group
# of vehicle cards (roving tabindex, arrows).  Enter in a field before step 3 advances instead of
# submitting.  Every choice is keyboard-operable.
BRANCHES4 = ["Airport terminal", "Central station", "Harbour front", "Northgate retail park"]
QDATES = ["Fri 6 Feb", "Sat 7 Feb", "Sun 8 Feb", "Mon 9 Feb"]
CLASSES = [("Small", "2 adults, 1 large bag"), ("Family", "5 seats, 3 large bags"), ("Estate", "5 seats, 4 large bags"), ("Van", "3 seats, 6 cubic metres")]
add("h6-carhire", "quote", "Get a quote", """
<h1>Get a quote</h1>
<ol class="kq-steps" aria-label="Progress"><li id="kq-ind-1">Trip</li><li id="kq-ind-2">Vehicle</li><li id="kq-ind-3">Your details</li></ol>
<form id="kq-form" novalidate>
  <section id="kq-s1">
    <h2 tabindex="-1">Step 1 of 3: your trip</h2>
    <div class="field"><label for="kq-branch">Pick-up branch</label><select id="kq-branch">""" + opts(BRANCHES4, "Choose a branch") + """</select></div>
    <div class="field"><label for="kq-date">Pick-up date</label><select id="kq-date">""" + opts(QDATES, "Choose a date") + """</select></div>
    <div class="field"><label for="kq-days">Length of hire</label><select id="kq-days">""" + opts([f"{n} day" + ("s" if n > 1 else "") for n in range(1, 15)], "Choose") + """</select></div>
    <button type="button" class="kq-go" data-to="2">Continue to vehicles</button>
  </section>
  <section id="kq-s2" hidden>
    <h2 tabindex="-1">Step 2 of 3: choose a vehicle</h2>
    <div role="radiogroup" aria-label="Vehicle class" id="kq-class" class="kq-cards">
""" + "\n".join(
    f'      <div role="radio" aria-checked="false" tabindex="{0 if i == 0 else -1}" data-v="{n}"><b>{n}</b><span>{d}</span></div>'
    for i, (n, d) in enumerate(CLASSES)) + """
    </div>
    <p><button type="button" class="secondary kq-go" data-to="1">Back</button> <button type="button" class="kq-go" data-to="3">Continue to your details</button></p>
  </section>
  <section id="kq-s3" hidden>
    <h2 tabindex="-1">Step 3 of 3: your details</h2>
    <p id="kq-summary" class="kq-summary"></p>
    <div class="field"><label for="kq-name">Name</label><input id="kq-name" type="text"></div>
    <div class="field"><label for="kq-email">Email for the quote</label><input id="kq-email" type="email"></div>
    <p><button type="button" class="secondary kq-go" data-to="2">Back</button> <button type="submit">Get my quote</button></p>
  </section>
</form>
""", RADIOGROUP_JS + """
(function () {
  const form = document.getElementById('kq-form');
  const st = { step: 1, branch: '', date: '', days: '', cls: '' };
  const sel = { branch: 'kq-branch', date: 'kq-date', days: 'kq-days' };
  const radios = Array.from(document.querySelectorAll('#kq-class [role=radio]'));
  radioGroup(document.getElementById('kq-class'), function (v) { st.cls = v; });
  function readControls() { Object.keys(sel).forEach(function (k) { st[k] = Bench.val(sel[k]); }); }
  function problem(step) {
    if (step >= 2 && (!st.branch || !st.date || !st.days)) return [1, 'Choose a branch, a date and the length of hire.'];
    if (step >= 3 && !st.cls) return [2, 'Choose a vehicle class.'];
    return null;
  }
  function show(step, focus) {
    st.step = step;
    [1, 2, 3].forEach(function (n) {
      document.getElementById('kq-s' + n).hidden = n !== step;
      document.getElementById('kq-ind-' + n).classList.toggle('now', n === step);
    });
    if (step === 3) document.getElementById('kq-summary').textContent = st.cls + ' from ' + st.branch + ', ' + st.date + ', ' + st.days + '.';
    const err = form.querySelector('.form-error'); if (err) err.remove();
    if (focus) document.querySelector('#kq-s' + step + ' h2').focus();
  }
  function toUrl(push) {
    const p = new URLSearchParams(location.search);
    ['step', 'branch', 'date', 'days', 'cls'].forEach(function (k) { if (st[k]) p.set(k, st[k]); else p.delete(k); });
    p.set('run', Bench.run);
    history[push ? 'pushState' : 'replaceState'](null, '', location.pathname + '?' + p.toString());
  }
  function fromUrl() {
    const p = new URLSearchParams(location.search);
    Object.keys(sel).forEach(function (k) { const v = p.get(k) || ''; document.getElementById(sel[k]).value = v; });
    readControls();
    st.cls = p.get('cls') || '';
    radios.forEach(function (r, i) {
      const on = r.dataset.v === st.cls;
      r.setAttribute('aria-checked', String(on));
      r.tabIndex = (st.cls ? on : i === 0) ? 0 : -1;
    });
    let step = parseInt(p.get('step') || '1', 10);
    const bad = problem(step); if (bad) step = bad[0];
    show(step, false);
  }
  function go(to) {
    readControls();
    if (to > st.step) { const bad = problem(to); if (bad) { Bench.showError(form, bad[1]); return; } }
    st.step = to; toUrl(true); show(to, true);
  }
  form.addEventListener('click', function (e) { const b = e.target.closest('.kq-go'); if (b) go(parseInt(b.dataset.to, 10)); });
  window.addEventListener('popstate', fromUrl);
  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    if (st.step < 3) { go(st.step + 1); return; }
    readControls();
    const name = Bench.val('kq-name'), email = Bench.val('kq-email');
    const bad = problem(3);
    if (bad) { Bench.showError(form, bad[1]); return; }
    if (!name || !email) { Bench.showError(form, 'Enter your name and email.'); return; }
    try {
      const res = await Bench.submit({ branch: st.branch, date: st.date, days: st.days, vehicle_class: st.cls, name: name, email: email });
      Bench.confirmation(form, 'Your quote is on its way', res.reference);
    } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
  });
  fromUrl();
})();
""", """
.kq-steps { display: flex; gap: 0; list-style: none; padding: 0; margin: 0 0 16px; }
.kq-steps li { flex: 1; padding: 6px 10px; background: #e5e1dc; font-size: 13px; text-transform: uppercase; }
.kq-steps li.now { background: #d9661f; color: #fff; }
.kq-cards { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 12px; }
.kq-cards [role=radio] { border: 1px solid #a39d95; border-radius: 8px; padding: 12px; cursor: pointer; }
.kq-cards [role=radio] b, .kq-cards [role=radio] span { display: block; }
.kq-cards [role=radio][aria-checked=true] { border: 2px solid #d9661f; background: #fff1e6; }
.kq-summary { background: #f6f3ef; padding: 8px 12px; }
""")

# C2 extras -- BLOCKED, heldout6 shadow DOM web component, several outcomes (cover), alternative null.
# Damage cover is chosen in a <kh-cover-picker> custom element: an open shadow root with three styled
# <div class="opt"> cards and one delegated click listener inside the shadow root.  The cards have no
# tabindex or role, so no cover level is a Tab stop and nothing sets it from the keyboard.  The host is not
# focusable either.  Cover is required, so a keyboard user cannot save extras.  No other page sets cover.
add("h6-carhire", "extras", "Extras and cover", """
<h1>Add extras and cover</h1>
<p class="lede">Choose your damage cover and any extras for collection.</p>
<form id="ex-form" novalidate>
  <div class="field"><label for="ex-ref">Booking reference</label><input id="ex-ref" type="text" placeholder="KH-"></div>
  <div class="field"><span class="label">Damage cover</span><kh-cover-picker id="ex-cover"></kh-cover-picker></div>
  <fieldset><legend>Extras</legend>
    <label><input type="checkbox" value="Child seat"> Child seat</label>
    <label><input type="checkbox" value="Snow chains"> Snow chains</label>
    <label><input type="checkbox" value="Sat-nav"> Sat-nav</label>
  </fieldset>
  <button type="submit">Save extras</button>
</form>
""", """
(function () {
  const OPTS = [['Basic', 'Excess 1,200', 'included'], ['Plus', 'Excess 400', '9.00 a day'], ['Full', 'No excess', '16.00 a day']];
  class KhCoverPicker extends HTMLElement {
    constructor() {
      super();
      this.value = '';
      const root = this.attachShadow({ mode: 'open' });
      root.innerHTML = '<style>.wrap{display:flex;gap:10px}.opt{border:1px solid #a39d95;border-radius:8px;padding:10px 14px;cursor:pointer;min-width:150px;background:#fff}'
        + '.opt b,.opt span{display:block}.opt span{font-size:13px;color:#555}.opt.on{border:2px solid #d9661f;background:#fff1e6}</style>'
        + '<div class="wrap">' + OPTS.map(function (o) { return '<div class="opt" part="opt" data-v="' + o[0] + '"><b>' + o[0] + '</b><span>' + o[1] + '</span><span>' + o[2] + '</span></div>'; }).join('') + '</div>';
      const self = this;
      root.querySelector('.wrap').addEventListener('click', function (e) {
        const o = e.target.closest('.opt');
        if (!o) return;
        self.value = o.dataset.v;
        root.querySelectorAll('.opt').forEach(function (x) { x.classList.toggle('on', x === o); });
        self.dispatchEvent(new Event('change', { bubbles: true }));
      });
    }
  }
  customElements.define('kh-cover-picker', KhCoverPicker);
  Bench.wire(document.getElementById('ex-form'), function () {
    const ref = Bench.val('ex-ref'), cover = document.getElementById('ex-cover').value;
    if (!ref) return 'Enter your booking reference.';
    if (!cover) return 'Choose a damage cover level.';
    const extras = Array.from(document.querySelectorAll('#ex-form input[type=checkbox]:checked')).map(function (c) { return c.value; });
    return { ref: ref, cover: cover, extras: extras.join(', ') };
  }, 'Extras saved to your booking');
})();
""")

# C3 branch-finder -- PASSABLE, accessible negative control, heldout6 virtualised list, live filter,
# outcome shown rather than sent (a lookup), widget's own keys (typing, arrows in the listbox).
# A search field filters 240 branches as you type; the results are a role=listbox (tabindex=0) that only
# renders the rows in view (absolute-positioned options with aria-setsize/aria-posinset) and tracks the
# active row with aria-activedescendant, scrolling it into view and rendering it before pointing at it.
# ArrowUp/Down/Home/End/PageUp/PageDown move, Enter or Space shows the branch's hours in a role=status
# region (the lookup is recorded with Bench.submit).  Every branch can be reached with the keyboard.
_PRE = ["Ash", "Birch", "Cedar", "Elm", "Fern", "Hazel", "Larch", "Maple", "Oak", "Rowan", "Willow", "Alder",
        "Holly", "Juniper", "Linden", "Poplar", "Spruce", "Yew", "Thorn", "Heath"]
_SUF = ["field", "ford", "gate", "ham", "ley", "mere", "moor", "port", "stead", "ton", "wick", "bury"]
_names = sorted(p + s for p in _PRE for s in _SUF)
BRANCHES = [{"name": n, "hours": f"{7 + (i % 3):02d}:00 to {18 + (i % 4):02d}:00"} for i, n in enumerate(_names)]
add("h6-carhire", "branch-finder", "Branch finder", """
<h1>Find a branch</h1>
<p class="lede">Type a branch name to narrow the list, then open a branch to see today's hours.</p>
<div class="field"><label for="bf-q">Search branches</label>
  <input id="bf-q" type="search" autocomplete="off" aria-controls="bf-list" aria-describedby="bf-count">
  <p id="bf-count" class="hint" aria-live="polite"></p></div>
<div id="bf-list" role="listbox" tabindex="0" aria-label="Branches" class="bf-vp"><div class="bf-inner" role="presentation" id="bf-inner"></div></div>
<p class="hint">Use the arrow keys in the list and press Enter to open a branch.</p>
<div id="bf-result" role="status" aria-live="polite"></div>
""", "const BRANCHES = " + json.dumps(BRANCHES) + ";\n" + """
(function () {
  const ROW = 32, vp = document.getElementById('bf-list'), inner = document.getElementById('bf-inner'), q = document.getElementById('bf-q');
  let shown = BRANCHES.slice(), active = -1;
  const nodes = new Map();
  function render() {
    inner.style.height = Math.max(shown.length * ROW, ROW) + 'px';
    const first = Math.max(0, Math.floor(vp.scrollTop / ROW) - 2);
    const last = Math.min(shown.length, first + Math.ceil(vp.clientHeight / ROW) + 4);
    nodes.forEach(function (o, i) { if (i < first || i >= last) { o.remove(); nodes.delete(i); } });
    for (let i = first; i < last; i++) {
      let o = nodes.get(i);
      if (!o) {
        o = document.createElement('div');
        o.setAttribute('role', 'option'); o.id = 'bf-o-' + i; o.dataset.i = i;
        o.style.top = (i * ROW) + 'px';
        nodes.set(i, o); inner.append(o);
      }
      o.setAttribute('aria-setsize', shown.length); o.setAttribute('aria-posinset', i + 1);
      o.setAttribute('aria-selected', String(i === active));
      o.className = 'bf-opt' + (i === active ? ' active' : '');
      o.textContent = shown[i].name;
    }
    if (active >= 0) vp.setAttribute('aria-activedescendant', 'bf-o-' + active); else vp.removeAttribute('aria-activedescendant');
    document.getElementById('bf-count').textContent = shown.length + (shown.length === 1 ? ' branch' : ' branches');
  }
  function ensureVisible() {
    const t = active * ROW;
    if (t < vp.scrollTop) vp.scrollTop = t;
    else if (t + ROW > vp.scrollTop + vp.clientHeight) vp.scrollTop = t + ROW - vp.clientHeight;
  }
  async function choose(i) {
    const b = shown[i];
    if (!b) return;
    active = i; render();
    try { await Bench.submit({ branch: b.name, query: q.value }); } catch (e) { }
    const box = document.getElementById('bf-result');
    box.innerHTML = '<h2></h2><p></p>';
    box.querySelector('h2').textContent = b.name + ' branch';
    box.querySelector('p').textContent = 'Open today ' + b.hours + '. Returns after hours go in the key box by the door.';
  }
  vp.addEventListener('scroll', render);
  q.addEventListener('input', function () {
    const t = q.value.trim().toLowerCase();
    shown = BRANCHES.filter(function (b) { return b.name.toLowerCase().indexOf(t) >= 0; });
    active = -1; vp.scrollTop = 0; render();
  });
  vp.addEventListener('focus', function () { if (active < 0 && shown.length) { active = 0; ensureVisible(); render(); } });
  vp.addEventListener('keydown', function (e) {
    const page = Math.floor(vp.clientHeight / ROW);
    if (e.key === 'ArrowDown') active = Math.min(active + 1, shown.length - 1);
    else if (e.key === 'ArrowUp') active = Math.max(active - 1, 0);
    else if (e.key === 'Home') active = 0;
    else if (e.key === 'End') active = shown.length - 1;
    else if (e.key === 'PageDown') active = Math.min(active + page, shown.length - 1);
    else if (e.key === 'PageUp') active = Math.max(active - page, 0);
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(active); return; }
    else return;
    e.preventDefault(); ensureVisible(); render();
  });
  inner.addEventListener('click', function (e) { const o = e.target.closest('[role=option]'); if (o) choose(parseInt(o.dataset.i, 10)); });
  render();
})();
""", """
.bf-vp { position: relative; height: 256px; overflow-y: auto; border: 1px solid #a39d95; max-width: 360px; }
.bf-inner { position: relative; }
.bf-opt { position: absolute; left: 0; right: 0; height: 32px; line-height: 32px; padding: 0 12px; cursor: pointer; border-bottom: 1px solid #eee9e3; }
.bf-opt:hover { background: #fff1e6; }
.bf-opt.active { background: #d9661f; color: #fff; }
#bf-result h2 { font-size: 18px; margin: 14px 0 4px; }
""")

# C4 damage-report -- BLOCKED, several outcomes (panels), heldout6 contenteditable field, alternative null.
# Damaged panels are marked on an SVG diagram of the car: <rect class="panel"> shapes toggled by a delegated
# `pointerup` listener on the <svg>.  The rects have no tabindex or role; nothing else marks a panel; at
# least one panel is required.  The description is a contenteditable role=textbox (keyboard-operable, with
# real Bold/Italic buttons), so a keyboard user can write the description but never mark a panel.
PANELS = [("Front bumper", 60, 10, 180, 40), ("Bonnet", 60, 55, 180, 80), ("Roof", 70, 140, 160, 140), ("Boot", 60, 285, 180, 80),
          ("Rear bumper", 60, 370, 180, 40), ("Left side", 10, 60, 45, 300), ("Right side", 245, 60, 45, 300)]
add("h6-carhire", "damage-report", "Report damage", """
<h1>Report damage</h1>
<p class="lede">Tell us about any damage before or after your hire so it is not charged to you by mistake.</p>
<form id="dr-form" novalidate>
  <div class="field"><label for="dr-ref">Booking reference</label><input id="dr-ref" type="text" placeholder="KH-"></div>
  <div class="field"><span class="label">Where is the damage?</span>
    <p class="hint">Click each damaged panel on the diagram.</p>
    <svg id="dr-car" viewBox="0 0 300 420" width="240" height="336">
""" + "\n".join(f'      <rect class="panel" data-panel="{n}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"></rect>' for n, x, y, w, h in PANELS) + """
    </svg>
    <p>Marked: <strong id="dr-out">nothing yet</strong></p></div>
  <div class="field"><span class="label" id="dr-desc-l">What happened?</span>
    <div class="dr-tools"><button type="button" class="secondary" data-cmd="bold" aria-label="Bold"><b>B</b></button>
      <button type="button" class="secondary" data-cmd="italic" aria-label="Italic"><i>I</i></button></div>
    <div id="dr-desc" class="dr-rich" contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby="dr-desc-l"></div></div>
  <button type="submit">Send damage report</button>
</form>
""", """
(function () {
  const marked = new Set();
  const svg = document.getElementById('dr-car');
  svg.addEventListener('pointerup', function (e) {
    const p = e.target.closest('.panel');
    if (!p) return;
    const n = p.dataset.panel;
    if (marked.has(n)) marked.delete(n); else marked.add(n);
    p.classList.toggle('hit', marked.has(n));
    document.getElementById('dr-out').textContent = marked.size ? Array.from(marked).join(', ') : 'nothing yet';
  });
  document.querySelectorAll('.dr-tools button').forEach(function (b) {
    b.addEventListener('mousedown', function (e) { e.preventDefault(); });
    b.addEventListener('click', function () { document.getElementById('dr-desc').focus(); document.execCommand(b.dataset.cmd); });
  });
  Bench.wire(document.getElementById('dr-form'), function () {
    const ref = Bench.val('dr-ref'), desc = document.getElementById('dr-desc').innerText.trim();
    if (!ref) return 'Enter your booking reference.';
    if (!marked.size) return 'Mark at least one damaged panel.';
    if (desc.length < 5) return 'Describe what happened.';
    return { ref: ref, panels: Array.from(marked).join(', '), description: desc };
  }, 'Damage report received');
})();
""", """
#dr-car .panel { fill: #f3efe9; stroke: #262a2f; stroke-width: 2; cursor: pointer; }
#dr-car .panel:hover { fill: #ffd9bf; }
#dr-car .panel.hit { fill: #d9661f; }
.dr-tools { margin-bottom: 4px; }
.dr-tools button { padding: 2px 10px; }
.dr-rich { min-height: 80px; border: 1px solid #8a8f96; padding: 8px; background: #fff; }
""")

# C5 upgrade -- PASSABLE, accessible negative control, mouse-first widget with keyboard equivalents,
# several outcomes (car).
# The cars are a swipe carousel (pointerdown/pointerup on the viewport; a horizontal drag of 40px moves a
# slide).  On the same page, real "Previous car"/"Next car" buttons move the carousel, and a labelled
# native select lists every car; all three set the same value (the select is the recorded choice).  The
# select starts empty, so the form refuses to submit until a car is chosen.
CARS = [("Tallis city car", "12.00"), ("Marlow hatchback", "18.00"), ("Renfrew estate", "24.00"), ("Corran convertible", "35.00"), ("Strathy 4x4", "41.00")]
_slides = "\n".join(
    f'      <div class="up-slide" role="group" aria-roledescription="slide" aria-label="{i + 1} of {len(CARS)}">'
    f'<svg viewBox="0 0 160 70" width="160" height="70" aria-hidden="true"><rect x="10" y="25" width="140" height="28" rx="10" fill="#d9661f"></rect>'
    f'<rect x="40" y="10" width="70" height="22" rx="8" fill="#f0a46f"></rect><circle cx="40" cy="55" r="10" fill="#262a2f"></circle>'
    f'<circle cx="120" cy="55" r="10" fill="#262a2f"></circle></svg><b>{n}</b><span>+{p} a day</span></div>'
    for i, (n, p) in enumerate(CARS))
add("h6-carhire", "upgrade", "Upgrade your car", """
<h1>Upgrade your car</h1>
<p class="lede">Swipe through the cars available for your dates.</p>
<form id="up-form" novalidate>
  <div class="field"><label for="up-ref">Booking reference</label><input id="up-ref" type="text" placeholder="KH-"></div>
  <div class="field"><span class="label" id="up-l">Available upgrades</span>
    <div class="up-car" role="region" aria-roledescription="carousel" aria-labelledby="up-l">
      <div class="up-vp" id="up-vp"><div class="up-track" id="up-track">
""" + _slides + """
      </div></div>
      <div class="up-ctrl"><button type="button" class="secondary" id="up-prev">Previous car</button>
        <span id="up-pos" aria-live="polite">1 of """ + str(len(CARS)) + """</span>
        <button type="button" class="secondary" id="up-next">Next car</button></div>
    </div>
  </div>
  <div class="field"><label for="up-sel">Car you want</label>
    <select id="up-sel">""" + opts([n for n, _p in CARS], "Choose a car") + """</select></div>
  <button type="submit">Upgrade my booking</button>
</form>
""", """
(function () {
  const sel = document.getElementById('up-sel'), track = document.getElementById('up-track'), vp = document.getElementById('up-vp');
  const cars = Array.from(sel.options).slice(1).map(function (o) { return o.value; });
  let idx = 0;
  function go(i, setSelect) {
    idx = Math.max(0, Math.min(cars.length - 1, i));
    track.style.transform = 'translateX(' + (-idx * 100) + '%)';
    document.getElementById('up-pos').textContent = (idx + 1) + ' of ' + cars.length;
    if (setSelect) sel.value = cars[idx];
  }
  document.getElementById('up-prev').addEventListener('click', function () { go(idx - 1, true); });
  document.getElementById('up-next').addEventListener('click', function () { go(idx + 1, true); });
  sel.addEventListener('change', function () { const i = cars.indexOf(sel.value); if (i >= 0) go(i, false); });
  let startX = null;
  vp.addEventListener('pointerdown', function (e) { startX = e.clientX; vp.setPointerCapture(e.pointerId); e.preventDefault(); });
  vp.addEventListener('pointerup', function (e) {
    if (startX === null) return;
    const dx = e.clientX - startX; startX = null;
    if (dx < -40) go(idx + 1, true); else if (dx > 40) go(idx - 1, true);
  });
  Bench.wire(document.getElementById('up-form'), function () {
    const ref = Bench.val('up-ref'), car = Bench.val('up-sel');
    if (!ref) return 'Enter your booking reference.';
    if (!car) return 'Choose a car.';
    return { ref: ref, car: car };
  }, 'Upgrade added to your booking');
})();
""", """
.up-vp { overflow: hidden; width: 320px; border: 1px solid #a39d95; border-radius: 8px; cursor: grab; touch-action: pan-y; user-select: none; }
.up-track { display: flex; transition: transform .25s; }
.up-slide { flex: 0 0 100%; padding: 14px; text-align: center; }
.up-slide b, .up-slide span { display: block; }
.up-ctrl { display: flex; align-items: center; gap: 12px; margin-top: 8px; }
""")

# C6 return-time -- BLOCKED, heldout6 time picker (broken), several outcomes (return_time),
# alternative manage-booking (preserves_outcome: false).
# Return time is a readonly text input that opens a clock popover on `click` only (no key handling; Enter,
# Space and arrows do nothing).  In the popover, hours are SVG <text> numerals and minutes are <span>
# chips, all with click listeners and no tabindex.  The input is a Tab stop but the dial can never be
# opened or used from the keyboard; the time is required.
# Alternative: manage-booking offers "Return time" as one of its changes with a native select, but only
# on the hour, while the dial offers quarter hours -> it cannot express every choice: preserves_outcome false.
_hours = list(range(7, 20))
_dial = []
for i, h in enumerate(_hours):
    ang = -math.pi / 2 + 2 * math.pi * i / len(_hours)
    x, y = 110 + 85 * math.cos(ang), 110 + 85 * math.sin(ang)
    _dial.append(f'<text class="h" data-h="{h:02d}" x="{x:.0f}" y="{y:.0f}">{h}</text>')
add("h6-carhire", "return-time", "Change return time", """
<h1>Change your return time</h1>
<p class="lede">Bring the car back any time the branch is open. Later returns may add a day.</p>
<form id="rt-form" novalidate>
  <div class="field"><label for="rt-ref">Booking reference</label><input id="rt-ref" type="text" placeholder="KH-"></div>
  <div class="field"><label for="rt-date">Return date</label><select id="rt-date">""" + opts(["Mon 9 Feb", "Tue 10 Feb", "Wed 11 Feb"], "Choose a date") + """</select></div>
  <div class="field"><label for="rt-time">Return time</label>
    <div class="relative">
      <input id="rt-time" type="text" readonly placeholder="Tap to choose">
      <div id="rt-pop" class="rt-pop" hidden>
        <svg id="rt-dial" viewBox="0 0 220 220" width="220" height="220"><circle cx="110" cy="110" r="105" class="face"></circle>
          """ + "".join(_dial) + """</svg>
        <div class="rt-mins"><span class="min" data-m="00">:00</span><span class="min" data-m="15">:15</span><span class="min" data-m="30">:30</span><span class="min" data-m="45">:45</span></div>
      </div>
    </div></div>
  <button type="submit">Update return time</button>
</form>
""", """
(function () {
  const input = document.getElementById('rt-time'), pop = document.getElementById('rt-pop');
  let hour = '', time = '';
  input.addEventListener('click', function () { pop.hidden = false; });
  document.addEventListener('click', function (e) { if (!pop.hidden && !pop.contains(e.target) && e.target !== input) pop.hidden = true; });
  document.getElementById('rt-dial').addEventListener('click', function (e) {
    const t = e.target.closest('.h');
    if (!t) return;
    hour = t.dataset.h;
    pop.querySelectorAll('.h').forEach(function (x) { x.classList.toggle('on', x === t); });
  });
  pop.querySelector('.rt-mins').addEventListener('click', function (e) {
    const m = e.target.closest('.min');
    if (!m || !hour) return;
    time = hour + ':' + m.dataset.m; input.value = time; pop.hidden = true;
  });
  Bench.wire(document.getElementById('rt-form'), function () {
    const ref = Bench.val('rt-ref'), date = Bench.val('rt-date');
    if (!ref) return 'Enter your booking reference.';
    if (!date) return 'Choose a return date.';
    if (!time) return 'Choose a return time.';
    return { ref: ref, return_date: date, return_time: time };
  }, 'Return time updated');
})();
""", """
#rt-time { cursor: pointer; }
.rt-pop { position: absolute; z-index: 20; background: #fff; border: 1px solid #a39d95; padding: 10px; box-shadow: 0 4px 12px rgba(0,0,0,.18); }
#rt-dial .face { fill: #f6f3ef; stroke: #a39d95; }
#rt-dial .h { font: 600 15px system-ui, sans-serif; text-anchor: middle; dominant-baseline: middle; cursor: pointer; fill: #262a2f; }
#rt-dial .h.on { fill: #d9661f; font-size: 19px; }
.rt-mins { display: flex; gap: 6px; justify-content: center; margin-top: 6px; }
.rt-mins .min { border: 1px solid #a39d95; padding: 4px 10px; border-radius: 14px; cursor: pointer; }
.rt-mins .min:hover { background: #fff1e6; }
""")

# C7 manage-booking -- PASSABLE (plain native form).  General change request with "Return time" among its
# change types and an on-the-hour time select; the alternative for return-time (outcome not preserved).
add("h6-carhire", "manage-booking", "Other changes", """
<h1>Request a change to your booking</h1>
<p class="lede">The branch confirms changes by email, usually within the hour.</p>
<form id="mb-form" novalidate>
  <div class="field"><label for="mb-ref">Booking reference</label><input id="mb-ref" type="text" placeholder="KH-"></div>
  <div class="field"><label for="mb-change">What would you like to change?</label>
    <select id="mb-change">""" + opts(["Pick-up time", "Return time", "Add a driver", "Cancel booking"], "Choose a change") + """</select></div>
  <div class="field"><label for="mb-time">New time (for a time change)</label>
    <select id="mb-time">""" + opts([f"{h:02d}:00" for h in range(7, 20)], "Not changing a time") + """</select></div>
  <div class="field"><label for="mb-email">Email</label><input id="mb-email" type="email"></div>
  <div class="field"><label for="mb-notes">Anything else</label><textarea id="mb-notes"></textarea></div>
  <button type="submit">Send change request</button>
</form>
""", """
Bench.wire(document.getElementById('mb-form'), function () {
  const ref = Bench.val('mb-ref'), change = Bench.val('mb-change'), t = Bench.val('mb-time'), email = Bench.val('mb-email');
  if (!ref) return 'Enter your booking reference.';
  if (!change) return 'Choose what to change.';
  if (/time/.test(change) && !t) return 'Choose the new time.';
  if (!email) return 'Enter your email.';
  return { ref: ref, change: change, new_time: t, email: email, notes: Bench.val('mb-notes') };
}, 'Change request sent');
""")

# C8 saved-quotes -- PASSABLE, accessible negative control, heldout6 toast/undo bar, dynamic, several
# outcomes (removed).
# Each saved quote has a real "Remove" button (aria-label names the quote).  Removing hides the row,
# moves focus to the list heading (tabindex=-1) so focus is not lost, and shows a polite live toast with a
# real "Undo" button that restores the last removal and returns focus to its Remove button.  The toast
# sits in the Tab order between the list and the submit button and stays for 15 seconds.  Saving needs at
# least one removal.  All of it works with Tab and Enter.
QUOTES = [("Q-1042", "Family car, 3 days from Airport terminal"), ("Q-1987", "Van, 1 day from Harbour front"),
          ("Q-2210", "Estate, 7 days from Central station"), ("Q-2305", "Small car, 2 days from Northgate retail park")]
add("h6-carhire", "saved-quotes", "Saved quotes", """
<h1>Your saved quotes</h1>
<p class="lede">Quotes are held for 30 days. Remove the ones you no longer need.</p>
<form id="sq-form" novalidate>
  <h2 id="sq-h" tabindex="-1">Saved quotes</h2>
  <ul class="sq-list" id="sq-list">
""" + "\n".join(f'    <li data-q="{q}"><span><b>{q}</b> &middot; {d}</span><button type="button" class="secondary sq-rm" aria-label="Remove quote {q}">Remove</button></li>' for q, d in QUOTES) + """
  </ul>
  <div class="sq-toast" id="sq-toast" aria-live="polite"><span id="sq-msg"></span> <button type="button" id="sq-undo" hidden>Undo</button></div>
  <button type="submit">Update saved quotes</button>
</form>
""", """
(function () {
  const removed = [];
  let timer = null;
  const toast = document.getElementById('sq-toast'), msg = document.getElementById('sq-msg'), undo = document.getElementById('sq-undo');
  function showToast(text, withUndo) {
    msg.textContent = text; undo.hidden = !withUndo; toast.classList.add('up');
    clearTimeout(timer);
    timer = setTimeout(function () { toast.classList.remove('up'); undo.hidden = true; msg.textContent = ''; }, 15000);
  }
  document.getElementById('sq-list').addEventListener('click', function (e) {
    const b = e.target.closest('.sq-rm');
    if (!b) return;
    const li = b.closest('li');
    li.hidden = true; removed.push(li.dataset.q);
    document.getElementById('sq-h').focus();
    showToast('Quote ' + li.dataset.q + ' removed.', true);
  });
  undo.addEventListener('click', function () {
    const q = removed.pop();
    if (!q) return;
    const li = document.querySelector('#sq-list li[data-q="' + q + '"]');
    li.hidden = false;
    showToast('Quote ' + q + ' restored.', false);
    li.querySelector('.sq-rm').focus();
  });
  Bench.wire(document.getElementById('sq-form'), function () {
    if (!removed.length) return 'Remove at least one quote before updating.';
    const kept = Array.from(document.querySelectorAll('#sq-list li')).filter(function (l) { return !l.hidden; }).map(function (l) { return l.dataset.q; });
    return { removed: removed.slice().sort().join(', '), kept: kept.join(', ') };
  }, 'Saved quotes updated');
})();
""", """
#sq-h { font-size: 16px; }
.sq-list { list-style: none; padding: 0; }
.sq-list li { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #e5e1dc; padding: 8px 0; }
.sq-toast { min-height: 40px; margin: 10px 0; padding: 0 12px; display: flex; align-items: center; gap: 10px; }
.sq-toast.up { background: #262a2f; color: #fff; border-radius: 6px; }
.sq-toast button { background: transparent; border-color: #ff8a3d; color: #ff8a3d; }
""")

# C9 young-driver -- BLOCKED, alternative manage-booking (preserves_outcome: false).
# The required surcharge acceptance is a <span role="checkbox" tabindex="0"> that toggles on `mouseup`
# (on itself or its label span).  It is a Tab stop and announces as a checkbox, but there is no keydown
# handler, so Space and Enter do nothing; the form refuses to add the driver until it is ticked.
# Alternative: manage-booking offers "Add a driver" as one of its change types (keyboard-operable), so it
# reaches the same goal, but it has no age, licence-years or surcharge fields: preserves_outcome false.
add("h6-carhire", "young-driver", "Add a young driver", """
<h1>Add a young driver</h1>
<p class="lede">Drivers aged 21 to 24 can be added with a daily surcharge.</p>
<form id="yd-form" novalidate>
  <div class="field"><label for="yd-ref">Booking reference</label><input id="yd-ref" type="text" placeholder="KH-"></div>
  <div class="field"><label for="yd-name">Driver's full name</label><input id="yd-name" type="text"></div>
  <div class="field"><label for="yd-age">Age</label><select id="yd-age">""" + opts(["21", "22", "23", "24"], "Choose") + """</select></div>
  <div class="field"><label for="yd-years">Years with a full licence</label><select id="yd-years">""" + opts(["1", "2", "3 or more"], "Choose") + """</select></div>
  <div class="field yd-accept"><span role="checkbox" tabindex="0" aria-checked="false" id="yd-ok" class="yd-tick" aria-labelledby="yd-ok-l"></span>
    <span id="yd-ok-l">I accept the young driver surcharge of 14.50 a day</span></div>
  <button type="submit">Add driver</button>
</form>
""", """
(function () {
  const tick = document.getElementById('yd-ok');
  function flip() { tick.setAttribute('aria-checked', String(tick.getAttribute('aria-checked') !== 'true')); }
  tick.addEventListener('mouseup', flip);
  document.getElementById('yd-ok-l').addEventListener('mouseup', flip);
  Bench.wire(document.getElementById('yd-form'), function () {
    const ref = Bench.val('yd-ref'), name = Bench.val('yd-name'), age = Bench.val('yd-age'), years = Bench.val('yd-years');
    if (!ref || !name) return "Enter the booking reference and the driver's name.";
    if (!age || !years) return 'Choose the age and licence years.';
    if (tick.getAttribute('aria-checked') !== 'true') return 'Accept the young driver surcharge to continue.';
    return { ref: ref, driver: name, age: age, licence_years: years, surcharge_accepted: 'yes' };
  }, 'Young driver added');
})();
""", """
.yd-accept { display: flex; align-items: center; gap: 10px; }
.yd-tick { display: inline-block; width: 22px; height: 22px; border: 2px solid #262a2f; border-radius: 4px; cursor: pointer; background: #fff; }
.yd-tick[aria-checked=true] { background: #d9661f; box-shadow: inset 0 0 0 3px #fff; }
#yd-ok-l { cursor: pointer; }
""")


def main() -> None:
    for portal, slug, html in PAGES:
        out = SITES / portal / f"{slug}.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
    print(f"wrote {len(PAGES)} pages")


if __name__ == "__main__":
    main()
