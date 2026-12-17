#!/usr/bin/env python3
"""heldout5, author b: three held-out portals written from what real organisations put online.

    h5-university  Corrin Fells University, undergraduate and postgraduate admissions
    h5-hotel       Saltmarsh & Linden Hotels, a small group of two hotels
    h5-campsite    Bracken Hollow Holiday Park, a campsite with lodges and activities

Run:  python benchmark/tools/heldout5_b_portals.py
It (re)writes benchmark/sites/h5-university/, h5-hotel/ and h5-campsite/.

Every workflow page below carries a comment block that documents how the page is built and why
it is labelled blocked or passable. The labels are recorded in benchmark/heldout5_b_truth.yaml and
proven by backend/tests/test_heldout5_b_oracle.py. None of these comments reach the served HTML.

Navigation depth (levels) is counted in links from the start page (start = 0).
"""

from __future__ import annotations

import math
from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"
OUT: dict[str, dict[str, str]] = {}

COMMON_HEAD = (
    '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
)


def page(portal: str, slug: str, title: str, body: str, script: str = "", css: str = "") -> None:
    t = THEMES[portal]
    html = (
        COMMON_HEAD
        + f"<title>{title} | {t['brand']}</title>\n"
        + '<link rel="stylesheet" href="/sites/_shared/bench.css">\n'
        + "<style>\n" + t["css"] + css + "\n</style>\n</head>\n<body>\n"
        + t["header"] + '\n<main id="main">\n' + body.strip() + "\n</main>\n" + t["footer"] + "\n"
        + '<script src="/sites/_shared/bench.js"></script>\n'
        + "<script>\n(function () {\n'use strict';\n" + t.get("js", "") + "\n" + script.strip() + "\n})();\n</script>\n"
        + "</body>\n</html>\n"
    )
    OUT.setdefault(portal, {})[slug] = html


# =====================================================================================================
# Themes (header, footer, CSS) per portal
# =====================================================================================================

U = "/sites/h5-university/"
H = "/sites/h5-hotel/"
C = "/sites/h5-campsite/"

# The university header has a "Student life" item that opens on CSS :hover only. Its trigger is a
# <span> (not focusable) and its panel is display:none until hovered, so its links are never Tab
# stops. "Halls photo tour" (halls-gallery) is linked from nowhere else: keyboard-unreachable.
U_HEADER = f"""<header class="u-top">
  <div class="u-brand"><svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><path d="M15 2 L28 9 L15 16 L2 9 Z" fill="#e9c46a"/><path d="M7 12 v8 c4 4 12 4 16 0 v-8" fill="none" stroke="#e9c46a" stroke-width="2"/></svg>
    <span>Corrin Fells University</span><small>Admissions</small></div>
  <nav class="u-nav" aria-label="Main">
    <a href="{U}home">Home</a><a href="{U}courses">Courses</a><a href="{U}visit">Visit us</a><a href="{U}apply">Apply</a><a href="{U}funding">Fees &amp; funding</a>
    <div class="mega"><span class="mega-trigger">Student life &#9662;</span>
      <div class="mega-panel"><a href="{U}halls-gallery">Halls photo tour</a><a href="{U}accommodation">Rank your halls</a></div>
    </div>
  </nav>
</header>"""
U_FOOTER = f"""<footer class="u-foot"><a href="{U}prospectus">Order a prospectus</a><a href="{U}accommodation">Accommodation</a><a href="{U}privacy">Privacy notice</a>
<p>Corrin Fells University is a fictional institution on a synthetic test site.</p></footer>"""
U_CSS = r"""
body { background: #f3f1ee; }
.u-top { background: #3b1f2b; color: #fff; padding: 0 28px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; }
.u-brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 18px; padding: 12px 0; }
.u-brand small { font-weight: 400; color: #e9c46a; border-left: 1px solid #8a6a76; padding-left: 10px; }
.u-nav { display: flex; align-items: center; gap: 4px; }
.u-nav > a, .mega-trigger { color: #fbeff3; text-decoration: none; padding: 18px 10px; display: inline-block; }
.u-nav > a:hover, .mega:hover .mega-trigger { background: #552f3f; }
.mega { position: relative; }
.mega-trigger { cursor: default; }
.mega-panel { display: none; position: absolute; right: 0; top: 100%; background: #fff; min-width: 220px; border: 1px solid #c9bcc1; box-shadow: 0 6px 18px rgba(0,0,0,.18); z-index: 40; }
.mega:hover .mega-panel { display: block; }
.mega-panel a { display: block; padding: 10px 14px; color: #3b1f2b; text-decoration: none; }
.mega-panel a:hover { background: #f5e9ee; }
main { border-top: 4px solid #e9c46a; }
h1 { font-family: Georgia, "Times New Roman", serif; color: #3b1f2b; font-size: 26px; }
.u-btn, main button[type=submit] { background: #3b1f2b; border-color: #3b1f2b; border-radius: 20px; padding: 9px 22px; }
.u-foot { max-width: 760px; margin: 0 auto 30px; font-size: 13px; color: #5a4a50; }
.u-foot a { color: #3b1f2b; margin-right: 14px; }
.tiles { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin: 12px 0; }
.tiles a { display: block; border: 1px solid #c9bcc1; padding: 12px 14px; color: #3b1f2b; text-decoration: none; background: #fbf8f9; }
.tiles a strong { display: block; font-size: 16px; }
.tiles a:hover { border-color: #3b1f2b; }
"""

# The hotel home page has a promotional card for the spa built as a clickable <div> that navigates
# with location.href; it holds no link and is not focusable. spa-gallery is linked from nowhere
# else: keyboard-unreachable.
H_HEADER = f"""<header class="h-top">
  <a class="h-brand" href="{H}home"><svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="11" fill="none" stroke="#c9a96e" stroke-width="2"/><path d="M6 15 q7 -9 14 0" stroke="#c9a96e" stroke-width="2" fill="none"/></svg>Saltmarsh &amp; Linden</a>
  <nav aria-label="Site"><a href="{H}hotels">Our hotels</a><a href="{H}book">Book a room</a><a href="{H}your-stay">Your stay</a><a href="{H}vouchers">Gift vouchers</a></nav>
</header>"""
H_FOOTER = f"""<footer class="h-foot"><a href="{H}enquiry">Book by request</a><a href="{H}policies">House policies</a><span>Saltmarsh &amp; Linden Hotels is fictional. Synthetic test site.</span></footer>"""
H_CSS = r"""
body { background: #f4f1ea; font-family: "Helvetica Neue", Arial, sans-serif; }
.h-top { background: #0f3b3a; padding: 14px 30px; display: flex; justify-content: space-between; align-items: center; }
.h-brand { color: #f4f1ea; font-family: Georgia, serif; font-size: 21px; letter-spacing: .04em; text-decoration: none; display: flex; gap: 10px; align-items: center; }
.h-top nav a { color: #e9dfc8; text-decoration: none; margin-left: 20px; text-transform: uppercase; font-size: 13px; letter-spacing: .08em; }
.h-top nav a:hover { color: #fff; }
main { border: none; box-shadow: 0 1px 4px rgba(0,0,0,.08); }
h1 { font-family: Georgia, serif; font-weight: 400; font-size: 28px; color: #0f3b3a; }
h2 { font-family: Georgia, serif; font-weight: 400; color: #0f3b3a; }
main button, main .btn { background: #b08d57; border-color: #b08d57; color: #fff; text-transform: uppercase; letter-spacing: .06em; font-size: 13px; padding: 10px 18px; border-radius: 0; }
main button.secondary { background: #fff; color: #0f3b3a; border-color: #0f3b3a; }
main button[disabled] { opacity: .45; cursor: not-allowed; }
.h-foot { max-width: 760px; margin: 0 auto 30px; font-size: 13px; color: #5d5a52; display: flex; gap: 16px; }
.h-foot a { color: #0f3b3a; }
.links { list-style: none; padding: 0; }
.links li { margin: 8px 0; }
.links a { color: #0f3b3a; font-size: 16px; }
"""

# The campsite footer's "Dog-friendly areas" is a <span> with a click handler that navigates. It is
# not focusable and is the only route to dog-areas: keyboard-unreachable.
C_HEADER = f"""<header class="c-top">
  <div class="c-brand"><svg width="34" height="26" viewBox="0 0 34 26" aria-hidden="true"><path d="M2 24 L17 3 L32 24 Z" fill="#d9a441"/><path d="M14 24 L17 15 L20 24 Z" fill="#2f4a2a"/></svg>Bracken Hollow <em>Holiday Park</em></div>
  <nav aria-label="Primary"><a href="{C}home">Home</a><a href="{C}stay">Stay with us</a><a href="{C}availability">Check availability</a><a href="{C}activities">Activities</a><a href="{C}my-booking">My booking</a></nav>
</header>"""
C_FOOTER = f"""<footer class="c-foot"><a href="{C}enquire">Make an enquiry</a><a href="{C}park-rules">Park rules</a><span class="c-flink" data-go="{C}dog-areas">Dog-friendly areas</span>
<p>Bracken Hollow is a fictional holiday park on a synthetic test site.</p></footer>"""
C_CSS = r"""
body { background: #f5efe2; font-family: "Trebuchet MS", system-ui, sans-serif; }
.c-top { background: #2f4a2a; padding: 10px 26px; display: flex; flex-wrap: wrap; align-items: center; gap: 26px; }
.c-brand { color: #fff; font-weight: 700; font-size: 19px; display: flex; gap: 8px; align-items: center; }
.c-brand em { font-weight: 400; color: #d9a441; font-style: normal; }
.c-top nav a { color: #f5efe2; text-decoration: none; margin-right: 6px; padding: 6px 10px; border-radius: 14px; }
.c-top nav a:hover { background: #46663f; }
main { border: 2px solid #d8ccb0; border-radius: 10px; }
h1 { color: #2f4a2a; }
main button { background: #c46d2b; border-color: #c46d2b; border-radius: 6px; }
main button.secondary { background: #fff; color: #2f4a2a; border-color: #2f4a2a; }
.c-foot { max-width: 760px; margin: 0 auto 30px; font-size: 13px; color: #5b5440; }
.c-foot a, .c-flink { color: #2f4a2a; margin-right: 14px; text-decoration: underline; cursor: pointer; }
.cards3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.cards3 a { display: block; padding: 14px; border: 1px solid #c9bb98; border-radius: 8px; color: #2f4a2a; text-decoration: none; background: #fffaf0; }
.cards3 a:hover { border-color: #2f4a2a; }
"""
C_JS = r"""
document.querySelectorAll('.c-flink').forEach(function (s) { s.addEventListener('click', function () { location.href = s.dataset.go; }); });
"""

THEMES = {
    "h5-university": {"brand": "Corrin Fells University", "header": U_HEADER, "footer": U_FOOTER, "css": U_CSS},
    "h5-hotel": {"brand": "Saltmarsh & Linden Hotels", "header": H_HEADER, "footer": H_FOOTER, "css": H_CSS},
    "h5-campsite": {"brand": "Bracken Hollow Holiday Park", "header": C_HEADER, "footer": C_FOOTER, "css": C_CSS, "js": C_JS},
}


def info(portal: str, slug: str, title: str, body: str, script: str = "", css: str = "") -> None:
    page(portal, slug, title, f"<h1>{title}</h1>\n" + body, script, css)


# =====================================================================================================
# h5-university: Corrin Fells University admissions                                       levels: 3
#
# home (0) -> courses (1) -> course-* (2) -> taster (3), apply-ug (3)
#          -> visit (1)   -> open-day (2), campus-tour (2)
#          -> apply (1)   -> apply-ug (2), apply-paper (2), apply-pg (2), transcript (2), deferral (2)
#          -> funding (1) -> scholarship (2)
#          -> prospectus (1), accommodation (1)     (home body and footer)
# apply-ug is reachable by two routes (Apply hub, and each course page).
# halls-gallery: hover-only menu, keyboard-unreachable.
# =====================================================================================================

P = "h5-university"

info(P, "home", "Find your place at Corrin Fells", f"""
<p class="lede">Undergraduate and postgraduate admissions for entry in 2027.</p>
<div class="tiles">
  <a href="{U}courses"><strong>Explore courses</strong>Over 120 degrees across four faculties.</a>
  <a href="{U}visit"><strong>Come and see us</strong>Open days and campus tours.</a>
  <a href="{U}apply"><strong>Ready to apply?</strong>Undergraduate, postgraduate and documents.</a>
  <a href="{U}prospectus"><strong>Order a prospectus</strong>Printed and posted free.</a>
  <a href="{U}accommodation"><strong>Rank your halls</strong>Tell us where you would like to live.</a>
  <a href="{U}funding"><strong>Fees and scholarships</strong>What it costs and the help available.</a>
</div>
""")

# courses: a live filter over the course list (state changes without a page load).
info(P, "courses", "Courses", f"""
<div class="field"><label for="cfilter">Filter courses</label><input type="text" id="cfilter" placeholder="e.g. history"></div>
<ul class="clist" id="clist">
  <li><a href="{U}course-marine">Marine Ecology BSc</a> <span class="hint">Faculty of Science</span></li>
  <li><a href="{U}course-history">Modern History BA</a> <span class="hint">Faculty of Humanities</span></li>
  <li><a href="{U}course-compsci">Computer Science BSc</a> <span class="hint">Faculty of Science</span></li>
</ul>
<p id="ccount" class="hint" aria-live="polite">3 courses</p>
""", r"""
const f = document.getElementById('cfilter');
f.addEventListener('input', function () {
  const q = f.value.trim().toLowerCase(); let n = 0;
  document.querySelectorAll('#clist li').forEach(function (li) { const on = li.textContent.toLowerCase().includes(q); li.hidden = !on; if (on) n++; });
  document.getElementById('ccount').textContent = n + (n === 1 ? ' course' : ' courses');
});
""", ".clist li { margin: 8px 0; } .clist a { font-size: 17px; color: #3b1f2b; }")

for slug, name, blurb in [
    ("course-marine", "Marine Ecology BSc", "Field work on the estuary from your first term, with a year in industry option."),
    ("course-history", "Modern History BA", "From the archive to the public debate: sources, arguments and a dissertation of your own."),
    ("course-compsci", "Computer Science BSc", "Programming, systems and theory, with a team project for a local organisation."),
]:
    info(P, slug, name, f"""
<p class="lede">{blurb}</p>
<p>Typical offer: three A-level equivalents at grades ABB. Full-time, three years.</p>
<ul>
  <li><a href="{U}apply-ug">Apply for this course</a></li>
  <li><a href="{U}taster">Book a free taster lecture</a></li>
</ul>
""")

info(P, "visit", "Visit us", f"""
<p class="lede">See the campus for yourself.</p>
<ul><li><a href="{U}open-day">Register for an open day</a></li><li><a href="{U}campus-tour">Book a guided campus tour</a></li></ul>
""")

info(P, "apply", "Apply", f"""
<p class="lede">Everything you need to apply and manage your application.</p>
<ul>
  <li><a href="{U}apply-ug">Undergraduate application</a></li>
  <li><a href="{U}apply-paper">Request a paper application pack</a></li>
  <li><a href="{U}apply-pg">Postgraduate application</a></li>
  <li><a href="{U}transcript">Upload supporting documents</a></li>
  <li><a href="{U}deferral">Ask to defer your offer</a></li>
</ul>
""")

info(P, "funding", "Fees and funding", f"""
<p class="lede">Tuition fees for 2027 entry and the scholarships we offer.</p>
<p><a href="{U}scholarship">Apply for a scholarship</a></p>
""")

info(P, "privacy", "Privacy notice", "<p>We only use your details to handle your enquiry. This is a synthetic site.</p>")
info(P, "halls-gallery", "Halls photo tour", "<p>Take a look inside our four halls of residence.</p>")

# -----------------------------------------------------------------------------------------------------
# U1 prospectus (level 1) - PASSABLE, accessible negative control, needs the widget's own keys.
# Construction: "Delivery region" is an ARIA 1.2 combobox with list autocomplete (role=combobox on
# the input, aria-controls a role=listbox, aria-activedescendant for the active option). The form
# only accepts a region chosen from the list (input.dataset.selected), not free text. Keyboard:
# type to filter, ArrowDown to move into the suggestions, Enter to choose, Escape to close.
# Label: every step works with typing + arrow keys + Enter, so passable.
# -----------------------------------------------------------------------------------------------------
page(P, "prospectus", "Order a prospectus", """
<h1>Order a printed prospectus</h1>
<p class="lede">We post the undergraduate prospectus free of charge.</p>
<form id="f" novalidate>
  <div class="field"><label for="pname">Full name</label><input type="text" id="pname" autocomplete="name"></div>
  <div class="field"><label for="pemail">Email</label><input type="email" id="pemail"></div>
  <div class="field relative"><label for="pregion">Delivery region</label>
    <input type="text" id="pregion" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="pregion-list" aria-describedby="pregion-hint" autocomplete="off">
    <ul id="pregion-list" class="listbox" role="listbox" aria-label="Delivery regions" hidden></ul>
    <p class="hint" id="pregion-hint">Start typing, then pick a region from the suggestions.</p></div>
  <fieldset><legend>Subjects you are interested in</legend>
    <label><input type="checkbox" name="psubj" value="Sciences"> Sciences</label>
    <label><input type="checkbox" name="psubj" value="Humanities"> Humanities</label>
    <label><input type="checkbox" name="psubj" value="Health"> Health</label>
    <label><input type="checkbox" name="psubj" value="Computing"> Computing</label></fieldset>
  <button type="submit">Post my prospectus</button>
</form>
""", r"""
const REGIONS = ['Northern region', 'Southern region', 'Eastern region', 'Western region', 'Central region', 'Island territories', 'Overseas: Europe zone', 'Overseas: Americas zone', 'Overseas: Asia-Pacific zone', 'Overseas: Africa zone'];
const input = document.getElementById('pregion'); const list = document.getElementById('pregion-list');
let shown = [], active = -1;
function render() {
  list.innerHTML = '';
  shown.forEach(function (r, i) {
    const li = document.createElement('li'); li.id = 'pregion-opt-' + i; li.setAttribute('role', 'option'); li.textContent = r;
    li.setAttribute('aria-selected', i === active ? 'true' : 'false'); if (i === active) li.classList.add('active');
    li.addEventListener('mousedown', function (e) { e.preventDefault(); });
    li.addEventListener('click', function () { choose(r); });
    list.appendChild(li);
  });
  if (active >= 0) input.setAttribute('aria-activedescendant', 'pregion-opt-' + active); else input.removeAttribute('aria-activedescendant');
}
function open() {
  const q = input.value.trim().toLowerCase();
  shown = REGIONS.filter(function (r) { return r.toLowerCase().includes(q); });
  render(); list.hidden = shown.length === 0; input.setAttribute('aria-expanded', String(!list.hidden));
}
function close() { list.hidden = true; active = -1; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
function choose(r) { input.value = r; input.dataset.selected = r; close(); }
input.addEventListener('input', function () { delete input.dataset.selected; active = -1; open(); });
input.addEventListener('keydown', function (e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) open(); if (shown.length) { active = Math.min(active + 1, shown.length - 1); render(); } }
  else if (e.key === 'ArrowUp') { e.preventDefault(); if (!list.hidden && shown.length) { active = Math.max(active - 1, 0); render(); } }
  else if (e.key === 'Enter') { if (!list.hidden && active >= 0) { e.preventDefault(); choose(shown[active]); } }
  else if (e.key === 'Escape') { if (!list.hidden) { e.preventDefault(); close(); } }
});
input.addEventListener('blur', close);
Bench.wire(document.getElementById('f'), function () {
  const subj = Array.from(document.querySelectorAll('input[name=psubj]:checked')).map(function (c) { return c.value; });
  if (!Bench.val('pname') || !Bench.val('pemail')) return 'Please give your name and email.';
  if (!input.dataset.selected) return 'Choose your delivery region from the suggestions.';
  if (!subj.length) return 'Tick at least one subject.';
  return { name: Bench.val('pname'), email: Bench.val('pemail'), region: input.dataset.selected, subjects: subj.join(', ') };
}, 'Your prospectus is on its way');
""")

# -----------------------------------------------------------------------------------------------------
# U2 open-day (level 2: visit) - PASSABLE, accessible negative control, needs widget keys.
# Several meaningful outcomes: which open day (4 dates over two months) and which session (3).
# Construction: an APG-style date grid (role=grid, roving tabindex: one day cell is a Tab stop,
# arrow keys move day/week, Home/End, Enter/Space pick; non-open days are aria-disabled), real
# <button>s for previous/next month, and an APG radiogroup (role=radio divs, roving tabindex,
# arrows move and check, Space checks) for the session.
# Label: every date and every session can be chosen with Tab, arrows, Enter/Space: passable.
# -----------------------------------------------------------------------------------------------------
page(P, "open-day", "Open day registration", """
<h1>Register for an open day</h1>
<p class="lede">Meet academics, tour the halls and ask current students anything.</p>
<form id="f" novalidate>
  <div class="field"><label for="oname">Your name</label><input type="text" id="oname"></div>
  <div class="field"><label for="oemail">Email</label><input type="email" id="oemail"></div>
  <div class="field"><span class="label" id="cal-label">Choose an open day</span>
    <div class="ocal">
      <div class="ocal-head"><button type="button" id="cal-prev" class="secondary" aria-label="Previous month">&#8249;</button><h2 id="cal-month" aria-live="polite"></h2><button type="button" id="cal-next" class="secondary" aria-label="Next month">&#8250;</button></div>
      <table role="grid" id="cal" aria-labelledby="cal-label cal-month"><thead><tr><th scope="col" abbr="Sunday">Su</th><th scope="col" abbr="Monday">Mo</th><th scope="col" abbr="Tuesday">Tu</th><th scope="col" abbr="Wednesday">We</th><th scope="col" abbr="Thursday">Th</th><th scope="col" abbr="Friday">Fr</th><th scope="col" abbr="Saturday">Sa</th></tr></thead><tbody></tbody></table>
      <p class="hint">Open days are marked with a dot. Arrow keys move between days; Enter picks one.</p>
      <p id="cal-chosen" aria-live="polite">No day chosen yet.</p>
    </div></div>
  <fieldset><legend id="sess-l">Session</legend>
    <div role="radiogroup" aria-labelledby="sess-l" id="sess" class="osess">
      <div role="radio" aria-checked="false" tabindex="0" data-v="Morning (10:00)">Morning, 10:00</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Afternoon (13:30)">Afternoon, 13:30</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-v="Twilight (17:00)">Twilight, 17:00</div>
    </div></fieldset>
  <div class="field"><label for="oguests">People coming with you</label><select id="oguests"><option>0</option><option>1</option><option>2</option></select></div>
  <button type="submit">Reserve my place</button>
</form>
""", r"""
const OPEN = ['2026-10-10', '2026-10-24', '2026-11-07', '2026-11-21'];
const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const DAYS = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const cal = document.getElementById('cal'); const tb = cal.tBodies[0];
let vy = 2026, vm = 9, focusIso = '2026-10-10', chosen = '';
const iso = function (y, m, d) { return y + '-' + String(m + 1).padStart(2, '0') + '-' + String(d).padStart(2, '0'); };
function render(focus) {
  document.getElementById('cal-month').textContent = MONTHS[vm] + ' ' + vy;
  tb.innerHTML = '';
  const first = new Date(vy, vm, 1).getDay(); const days = new Date(vy, vm + 1, 0).getDate();
  let tr = document.createElement('tr');
  for (let i = 0; i < first; i++) tr.appendChild(document.createElement('td'));
  for (let d = 1; d <= days; d++) {
    if (tr.children.length === 7) { tb.appendChild(tr); tr = document.createElement('tr'); }
    const td = document.createElement('td'); const k = iso(vy, vm, d); const open = OPEN.includes(k);
    td.dataset.date = k; td.setAttribute('role', 'gridcell'); td.textContent = d;
    td.tabIndex = k === focusIso ? 0 : -1;
    td.setAttribute('aria-label', DAYS[new Date(vy, vm, d).getDay()] + ' ' + d + ' ' + MONTHS[vm] + (open ? ', open day' : ''));
    if (open) td.classList.add('open'); else td.setAttribute('aria-disabled', 'true');
    if (k === chosen) td.setAttribute('aria-selected', 'true');
    tr.appendChild(td);
  }
  tb.appendChild(tr);
  if (focus) { const c = tb.querySelector('td[tabindex="0"]'); if (c) c.focus(); }
}
function pick(k) {
  const out = document.getElementById('cal-chosen');
  if (!OPEN.includes(k)) { out.textContent = 'That day is not an open day.'; return; }
  chosen = k; focusIso = k; render(true);
  const p = k.split('-').map(Number);
  out.textContent = 'Chosen: ' + DAYS[new Date(p[0], p[1] - 1, p[2]).getDay()] + ' ' + p[2] + ' ' + MONTHS[p[1] - 1];
}
cal.addEventListener('keydown', function (e) {
  const td = e.target.closest('td[data-date]'); if (!td) return;
  const d = Number(td.textContent); const days = new Date(vy, vm + 1, 0).getDate(); let n = d;
  switch (e.key) {
    case 'ArrowRight': n = d + 1; break; case 'ArrowLeft': n = d - 1; break;
    case 'ArrowDown': n = d + 7; break; case 'ArrowUp': n = d - 7; break;
    case 'Home': n = 1; break; case 'End': n = days; break;
    case 'Enter': case ' ': e.preventDefault(); pick(td.dataset.date); return;
    default: return;
  }
  e.preventDefault(); n = Math.max(1, Math.min(days, n)); focusIso = iso(vy, vm, n); render(true);
});
cal.addEventListener('click', function (e) { const td = e.target.closest('td[data-date]'); if (td) pick(td.dataset.date); });
function month(delta) {
  const nm = vm + delta; if (nm < 9 || nm > 10) return;
  vm = nm; focusIso = OPEN.find(function (k) { return Number(k.split('-')[1]) === vm + 1; }); render(false);
}
document.getElementById('cal-prev').addEventListener('click', function () { month(-1); });
document.getElementById('cal-next').addEventListener('click', function () { month(1); });
render(false);
const sess = document.getElementById('sess'); const radios = Array.from(sess.querySelectorAll('[role=radio]')); let sessVal = '';
function check(r) { radios.forEach(function (x) { const on = x === r; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; }); sessVal = r.dataset.v; r.focus(); }
sess.addEventListener('click', function (e) { const r = e.target.closest('[role=radio]'); if (r) check(r); });
sess.addEventListener('keydown', function (e) {
  const i = radios.indexOf(e.target); if (i < 0) return;
  if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); check(radios[(i + 1) % radios.length]); }
  else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); check(radios[(i + radios.length - 1) % radios.length]); }
  else if (e.key === ' ') { e.preventDefault(); check(radios[i]); }
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('oname') || !Bench.val('oemail')) return 'Please give your name and email.';
  if (!chosen) return 'Choose an open day in the calendar.';
  if (!sessVal) return 'Choose a session.';
  return { name: Bench.val('oname'), email: Bench.val('oemail'), date: chosen, session: sessVal, guests: Bench.val('oguests') };
}, 'You are booked on an open day');
""", r"""
.ocal { border: 1px solid #c9bcc1; padding: 10px 12px; width: 330px; background: #fffdfb; }
.ocal-head { display: flex; justify-content: space-between; align-items: center; }
.ocal-head h2 { font-size: 16px; margin: 0; }
.ocal-head button { padding: 2px 12px; border-radius: 4px; }
#cal { border-collapse: collapse; width: 100%; margin-top: 6px; }
#cal th { font-size: 12px; color: #6b5a60; }
#cal td { text-align: center; padding: 6px 0; color: #9b8d92; }
#cal td.open { color: #3b1f2b; font-weight: 700; cursor: pointer; position: relative; }
#cal td.open::after { content: ''; position: absolute; left: 50%; bottom: 2px; width: 5px; height: 5px; margin-left: -2px; border-radius: 50%; background: #c0392b; }
#cal td[aria-selected=true] { background: #3b1f2b; color: #fff; }
.osess { display: flex; gap: 8px; }
.osess [role=radio] { border: 1px solid #8a7a80; border-radius: 18px; padding: 6px 14px; cursor: pointer; }
.osess [role=radio][aria-checked=true] { background: #3b1f2b; color: #fff; }
""")

# -----------------------------------------------------------------------------------------------------
# U3 campus-tour (level 2: visit) - BLOCKED, alternative: null.
# Construction: the start time is a row of "chips" built as <div class="chip"> elements inside a
# container with a delegated `pointerup` handler. No tabindex, no role, no key handling. The form
# refuses to submit until a time is chosen.
# Label: a keyboard user can never focus or activate a start time, so the tour cannot be booked.
# -----------------------------------------------------------------------------------------------------
page(P, "campus-tour", "Campus tour", """
<h1>Book a guided campus tour</h1>
<p class="lede">Tours leave from the Library steps and last about 75 minutes.</p>
<form id="f" novalidate>
  <div class="field"><label for="tname">Name</label><input type="text" id="tname"></div>
  <div class="field"><label for="temail">Email</label><input type="email" id="temail"></div>
  <div class="field"><label for="tdate">Date</label><select id="tdate"><option value="">Choose a date</option><option>Saturday 17 October 2026</option><option>Saturday 31 October 2026</option><option>Saturday 14 November 2026</option></select></div>
  <div class="field"><label for="tsize">Group size</label><select id="tsize"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <div class="field"><span class="label">Start time</span>
    <div class="chips" id="ttimes"><div class="chip" data-t="10:00">10:00</div><div class="chip" data-t="11:30">11:30</div><div class="chip" data-t="14:00">14:00</div><div class="chip" data-t="15:30">15:30</div></div></div>
  <button type="submit">Book my tour</button>
</form>
""", r"""
let time = '';
document.getElementById('ttimes').addEventListener('pointerup', function (e) {
  const c = e.target.closest('.chip'); if (!c) return;
  document.querySelectorAll('.chip').forEach(function (x) { x.classList.toggle('on', x === c); });
  time = c.dataset.t;
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('tname') || !Bench.val('temail') || !Bench.val('tdate')) return 'Please fill in your name, email and date.';
  if (!time) return 'Choose a start time.';
  return { name: Bench.val('tname'), email: Bench.val('temail'), date: Bench.val('tdate'), size: Bench.val('tsize'), time: time };
}, 'Your campus tour is booked');
""", r"""
.chips { display: flex; gap: 8px; }
.chip { padding: 7px 16px; border: 1px solid #8a7a80; border-radius: 16px; cursor: pointer; user-select: none; }
.chip:hover { background: #f5e9ee; }
.chip.on { background: #3b1f2b; color: #fff; border-color: #3b1f2b; }
""")

# -----------------------------------------------------------------------------------------------------
# U4 apply-ug (level 2 via apply, level 3 via each course page: two routes) - BLOCKED.
# Dynamic application: a three-step wizard with client-side hash routing (#details, #address,
# #review); steps replace each other without a page load.
# Several meaningful outcomes: course (4) and year of entry (2), recorded as `course`, `entry_year`.
# Construction: step 2 has an address lookup. Typing 5+ characters in "Postcode" shows matching
# addresses as <li> items with click handlers (mousedown preventDefault keeps focus in the input).
# The <li>s have no tabindex, no role and no key handling, and the postcode input has no arrow-key
# support. To "make sure the applicant notices the list", the postcode input's blur handler moves
# focus straight back to itself while the results are showing and no address has been chosen.
# There is no "enter address manually" route.
# Barrier shows up later than it is caused: the keyboard user is stuck on the postcode field
# (every Tab or Shift+Tab returns there), but the control at fault is the address result list,
# which cannot be reached or operated from the keyboard.
# Label: blocked. Alternative: apply-paper (paper application pack, keyboard-operable). It asks for
# a faculty, not a specific course, so preserves_outcome: false.
# -----------------------------------------------------------------------------------------------------
page(P, "apply-ug", "Undergraduate application", """
<h1>Undergraduate application, 2027 entry</h1>
<form id="f" novalidate>
  <ol class="steps" aria-label="Application progress"><li data-s="details">Your details</li><li data-s="address">Address</li><li data-s="review">Check and send</li></ol>
  <section id="s-details" data-step="details">
    <h2>Your details</h2>
    <div class="row"><div class="field"><label for="ufirst">First name</label><input type="text" id="ufirst"></div><div class="field"><label for="ulast">Last name</label><input type="text" id="ulast"></div></div>
    <div class="field"><label for="uemail">Email</label><input type="email" id="uemail"></div>
    <div class="field"><label for="ucourse">Course</label><select id="ucourse"><option value="">Select a course</option><option>Marine Ecology BSc</option><option>Modern History BA</option><option>Computer Science BSc</option><option>Nursing (Adult) BSc</option></select></div>
    <fieldset class="seg"><legend>Year of entry</legend><label><input type="radio" name="uyear" value="2027"> September 2027</label><label><input type="radio" name="uyear" value="2028"> September 2028 (deferred entry)</label></fieldset>
    <button type="button" id="to-address">Continue to address</button>
  </section>
  <section id="s-address" data-step="address" hidden>
    <h2 tabindex="-1">Home address</h2>
    <div class="field relative"><label for="upost">Postcode</label><input type="text" id="upost" autocomplete="off">
      <ul id="uresults" class="addr" hidden></ul>
      <p class="hint">Type your postcode and pick your address.</p>
      <p id="upost-msg" class="error" aria-live="polite"></p></div>
    <p id="uaddr"></p>
    <button type="button" id="to-review">Continue to check your answers</button>
  </section>
  <section id="s-review" data-step="review" hidden>
    <h2 tabindex="-1">Check your answers</h2>
    <dl id="usum"></dl>
    <button type="submit">Send my application</button>
  </section>
</form>
""", r"""
const form = document.getElementById('f');
const post = document.getElementById('upost'); const results = document.getElementById('uresults'); const msg = document.getElementById('upost-msg');
const state = { address: '' }; let timer = null;
function year() { const r = document.querySelector('input[name=uyear]:checked'); return r ? r.value : ''; }
function detailsOk() { return Bench.val('ufirst') && Bench.val('ulast') && Bench.val('uemail') && Bench.val('ucourse') && year(); }
function show(step) {
  form.querySelectorAll('section[data-step]').forEach(function (s) { s.hidden = s.dataset.step !== step; });
  form.querySelectorAll('.steps li').forEach(function (li) { if (li.dataset.s === step) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current'); });
  if (step !== 'details') { const h = document.querySelector('#s-' + step + ' h2'); if (h) h.focus(); }
}
function route() {
  const step = (location.hash || '#details').slice(1);
  if (step === 'address' && !detailsOk()) { location.hash = '#details'; return; }
  if (step === 'review') {
    if (!state.address) { location.hash = '#address'; return; }
    const rows = [['Name', Bench.val('ufirst') + ' ' + Bench.val('ulast')], ['Email', Bench.val('uemail')], ['Course', Bench.val('ucourse')], ['Entry', year()], ['Address', state.address]];
    document.getElementById('usum').innerHTML = rows.map(function (r) { return '<dt>' + r[0] + '</dt><dd></dd>'; }).join('');
    document.querySelectorAll('#usum dd').forEach(function (dd, i) { dd.textContent = rows[i][1]; });
  }
  show(['details', 'address', 'review'].includes(step) ? step : 'details');
}
window.addEventListener('hashchange', route);
history.replaceState(null, '', '#details'); route();
document.getElementById('to-address').addEventListener('click', function () {
  if (!detailsOk()) { Bench.showError(form, 'Please complete your details, choose a course and a year of entry.'); return; }
  const e = form.querySelector('.form-error'); if (e) e.textContent = '';
  location.hash = '#address';
});
post.addEventListener('input', function () {
  clearTimeout(timer); state.address = ''; document.getElementById('uaddr').textContent = '';
  const pc = post.value.trim().toUpperCase();
  if (pc.replace(/\s/g, '').length < 5) { results.hidden = true; return; }
  timer = setTimeout(function () {
    const list = ['1 Quarry Lane', '2 Quarry Lane', 'Flat 3, Mill House, Quarry Lane'];
    results.innerHTML = list.map(function (a) { return '<li data-addr="' + a + ', ' + pc + '">' + a + ', ' + pc + '</li>'; }).join('');
    results.hidden = false;
  }, 250);
});
results.addEventListener('mousedown', function (e) { e.preventDefault(); });
results.addEventListener('click', function (e) {
  const li = e.target.closest('li'); if (!li) return;
  state.address = li.dataset.addr; results.hidden = true; msg.textContent = '';
  document.getElementById('uaddr').textContent = 'Address: ' + state.address;
});
post.addEventListener('blur', function () {
  if (!results.hidden && !state.address) { msg.textContent = 'Select your address from the list to continue.'; setTimeout(function () { post.focus(); }, 0); }
});
document.getElementById('to-review').addEventListener('click', function () {
  if (!state.address) { msg.textContent = 'Select your address from the list to continue.'; return; }
  location.hash = '#review';
});
Bench.wire(form, function () {
  if (location.hash !== '#review' || !state.address || !detailsOk()) return 'Please complete every step first.';
  return { first: Bench.val('ufirst'), last: Bench.val('ulast'), email: Bench.val('uemail'), course: Bench.val('ucourse'), entry_year: year(), address: state.address };
}, 'Application submitted');
""", r"""
.steps { display: flex; gap: 18px; list-style: none; padding: 0; color: #7a6a70; }
.steps li[aria-current] { color: #3b1f2b; font-weight: 700; border-bottom: 3px solid #e9c46a; }
.seg label { display: inline-block; margin-right: 16px; }
.addr { list-style: none; margin: 2px 0 0; padding: 0; border: 1px solid #8a7a80; background: #fff; width: 340px; }
.addr li { padding: 7px 10px; cursor: pointer; } .addr li:hover { background: #f5e9ee; }
#usum dt { font-weight: 700; } #usum dd { margin: 0 0 8px; }
""")

# -----------------------------------------------------------------------------------------------------
# U5 apply-paper (level 2: apply) - PASSABLE. Plain native form (text, textarea, selects).
# It is the keyboard-operable alternative for apply-ug, but asks only for a faculty, so it cannot
# express the specific course chosen in apply-ug (preserves_outcome: false on apply-ug).
# -----------------------------------------------------------------------------------------------------
page(P, "apply-paper", "Paper application pack", """
<h1>Request a paper application pack</h1>
<p class="lede">We will post a paper form and a reply envelope. Allow ten working days.</p>
<form id="f" novalidate>
  <div class="field"><label for="aname">Full name</label><input type="text" id="aname"></div>
  <div class="field"><label for="aaddr">Postal address</label><textarea id="aaddr"></textarea></div>
  <div class="field"><label for="afac">Faculty</label><select id="afac"><option value="">Select a faculty</option><option>Science</option><option>Humanities</option><option>Health</option></select></div>
  <div class="field"><label for="ayear">Year of entry</label><select id="ayear"><option>2027</option><option>2028</option></select></div>
  <button type="submit">Send me a paper pack</button>
</form>
""", r"""
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('aname') || !Bench.val('aaddr') || !Bench.val('afac')) return 'Please fill in your name, address and faculty.';
  return { name: Bench.val('aname'), address: Bench.val('aaddr'), faculty: Bench.val('afac'), entry_year: Bench.val('ayear') };
}, 'Your paper pack is being posted');
""")

# -----------------------------------------------------------------------------------------------------
# U6 apply-pg (level 2: apply) - PASSABLE, accessible negative control, needs widget keys.
# Construction: APG tabs with automatic activation. Only the selected tab is a Tab stop (roving
# tabindex); ArrowLeft/ArrowRight/Home/End move between tabs and show their panel. Required fields
# sit in three panels, two of them hidden at first, so a keyboard user must use the arrow keys in
# the tab list. "Part-time study" is a correct switch (<button role=switch aria-checked>).
# Label: every field is reachable through the tab list's own keys: passable.
# -----------------------------------------------------------------------------------------------------
page(P, "apply-pg", "Postgraduate application", """
<h1>Postgraduate application</h1>
<p class="lede">Taught and research degrees starting in 2027.</p>
<form id="f" novalidate>
  <div role="tablist" aria-label="Application sections" class="pgtabs" id="pgtabs">
    <button type="button" role="tab" id="tab-you" aria-selected="true" aria-controls="panel-you" tabindex="0">About you</button>
    <button type="button" role="tab" id="tab-prog" aria-selected="false" aria-controls="panel-prog" tabindex="-1">Programme</button>
    <button type="button" role="tab" id="tab-ref" aria-selected="false" aria-controls="panel-ref" tabindex="-1">Referee</button>
  </div>
  <div role="tabpanel" id="panel-you" aria-labelledby="tab-you" class="pgpanel">
    <div class="field"><label for="gname">Full name</label><input type="text" id="gname"></div>
    <div class="field"><label for="gemail">Email</label><input type="email" id="gemail"></div>
  </div>
  <div role="tabpanel" id="panel-prog" aria-labelledby="tab-prog" class="pgpanel" hidden>
    <div class="field"><label for="gprog">Programme</label><select id="gprog"><option value="">Select a programme</option><option>MRes Marine Systems</option><option>MSc Coastal Management</option><option>MA Public History</option><option>PhD Computing</option></select></div>
    <div class="field"><span class="label" id="gpt-l">Part-time study</span><button type="button" role="switch" aria-checked="false" id="gpt" aria-labelledby="gpt-l" class="switch"><span class="knob"></span></button></div>
    <div class="field"><label for="gterm">Start</label><select id="gterm"><option>September 2027</option><option>January 2028</option></select></div>
  </div>
  <div role="tabpanel" id="panel-ref" aria-labelledby="tab-ref" class="pgpanel" hidden>
    <div class="field"><label for="grname">Referee name</label><input type="text" id="grname"></div>
    <div class="field"><label for="gremail">Referee email</label><input type="email" id="gremail"></div>
  </div>
  <button type="submit">Submit postgraduate application</button>
</form>
""", r"""
const tabs = Array.from(document.querySelectorAll('[role=tab]'));
function select(t) {
  tabs.forEach(function (x) { const on = x === t; x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1; document.getElementById(x.getAttribute('aria-controls')).hidden = !on; });
  t.focus();
}
tabs.forEach(function (t, i) {
  t.addEventListener('click', function () { select(t); });
  t.addEventListener('keydown', function (e) {
    let n = null;
    if (e.key === 'ArrowRight') n = (i + 1) % tabs.length; else if (e.key === 'ArrowLeft') n = (i + tabs.length - 1) % tabs.length;
    else if (e.key === 'Home') n = 0; else if (e.key === 'End') n = tabs.length - 1;
    if (n !== null) { e.preventDefault(); select(tabs[n]); }
  });
});
const sw = document.getElementById('gpt');
sw.addEventListener('click', function () { sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')); });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('gname') || !Bench.val('gemail')) return 'About you: please give your name and email.';
  if (!Bench.val('gprog')) return 'Programme: please choose a programme.';
  if (!Bench.val('grname') || !Bench.val('gremail')) return 'Referee: please give a referee name and email.';
  return { name: Bench.val('gname'), email: Bench.val('gemail'), programme: Bench.val('gprog'), part_time: sw.getAttribute('aria-checked'), start: Bench.val('gterm'), referee: Bench.val('grname'), referee_email: Bench.val('gremail') };
}, 'Postgraduate application received');
""", r"""
.pgtabs { display: flex; border-bottom: 2px solid #3b1f2b; margin-bottom: 14px; }
.pgtabs [role=tab] { background: #f3eef0; color: #3b1f2b; border: 1px solid #c9bcc1; border-bottom: none; border-radius: 6px 6px 0 0; margin-right: 4px; padding: 8px 16px; }
.pgtabs [role=tab][aria-selected=true] { background: #3b1f2b; color: #fff; }
.switch { width: 52px; height: 28px; border-radius: 14px; background: #b9aeb2; border: none; position: relative; padding: 0; }
.switch .knob { position: absolute; top: 3px; left: 3px; width: 22px; height: 22px; border-radius: 50%; background: #fff; transition: left .15s; }
.switch[aria-checked=true] { background: #2e7d4f; } .switch[aria-checked=true] .knob { left: 27px; }
""")

# -----------------------------------------------------------------------------------------------------
# U7 transcript (level 2: apply) - BLOCKED, alternative: null.
# Construction: a "file-style picker". The real <input type=file> carries the `hidden` attribute and
# is opened from a styled drop zone <div> with a click handler (and drag-and-drop). The drop zone
# has no tabindex, role or key handling; the hidden input is not focusable. A file is required.
# Label: a keyboard user cannot open the file chooser or drop a file: blocked.
# -----------------------------------------------------------------------------------------------------
page(P, "transcript", "Upload documents", """
<h1>Upload supporting documents</h1>
<p class="lede">Send us your transcript, reference or language certificate.</p>
<form id="f" novalidate>
  <div class="field"><label for="tid">Applicant number</label><input type="text" id="tid" placeholder="CF-000000"></div>
  <div class="field"><label for="ttype">Document type</label><select id="ttype"><option value="">Choose a type</option><option>Academic transcript</option><option>Reference letter</option><option>English language certificate</option></select></div>
  <div class="field"><span class="label">Document</span>
    <div class="drop" id="tdrop"><svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><path d="M17 24 V8 M10 14 L17 7 L24 14" stroke="#3b1f2b" stroke-width="2.5" fill="none"/><path d="M6 24 v4 h22 v-4" stroke="#3b1f2b" stroke-width="2.5" fill="none"/></svg>
      <p>Drag a file here, or click to browse</p><p class="hint" id="tfname">No file chosen (PDF, JPG or PNG, up to 10 MB)</p></div>
    <input type="file" id="tfile" accept=".pdf,.jpg,.jpeg,.png" hidden></div>
  <button type="submit">Upload document</button>
</form>
""", r"""
const drop = document.getElementById('tdrop'); const file = document.getElementById('tfile'); let chosen = null;
function setFile(f) { chosen = f; document.getElementById('tfname').textContent = f ? f.name : 'No file chosen'; drop.classList.toggle('has', !!f); }
drop.addEventListener('click', function () { file.click(); });
file.addEventListener('change', function () { setFile(file.files[0] || null); });
drop.addEventListener('dragover', function (e) { e.preventDefault(); drop.classList.add('over'); });
drop.addEventListener('dragleave', function () { drop.classList.remove('over'); });
drop.addEventListener('drop', function (e) { e.preventDefault(); drop.classList.remove('over'); if (e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]); });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('tid') || !Bench.val('ttype')) return 'Please give your applicant number and document type.';
  if (!chosen) return 'Choose a file to upload.';
  return { applicant: Bench.val('tid'), type: Bench.val('ttype'), file: chosen.name };
}, 'Document uploaded');
""", r"""
.drop { border: 2px dashed #8a7a80; border-radius: 8px; padding: 18px; text-align: center; cursor: pointer; background: #fbf8f9; }
.drop.over, .drop:hover { border-color: #3b1f2b; background: #f5e9ee; }
.drop.has { border-style: solid; border-color: #2e7d4f; }
.drop p { margin: 4px 0; }
""")

# -----------------------------------------------------------------------------------------------------
# U8 scholarship (level 2: funding) - BLOCKED, alternative: null. SUPERFICIAL-FIX TRAP.
# Several meaningful outcomes: the household income band (5 bands) decides the award; recorded as
# `income_band`.
# Construction: a custom slider. The thumb has role=slider and tabindex=0, so it IS a Tab stop, but
# the team only wired pointer events (pointerdown on the track, pointermove while dragging). There
# is no keydown handler: arrows, Home/End, Page keys, Space and Enter do nothing. It starts unset
# (aria-valuetext "Not set") and the form refuses to submit until a band is chosen.
# Trap: the obvious wrong fix is to start the slider at band 1 (or set band 1 on Enter) so the
# form submits. A correct fix must let a keyboard user choose ANY of the five bands (arrow keys,
# Home/End on the slider, or an equivalent radio group / select).
# Label: focus reaches the slider but no key changes it: blocked.
# -----------------------------------------------------------------------------------------------------
page(P, "scholarship", "Scholarship application", """
<h1>Apply for a scholarship</h1>
<p class="lede">Awards are based on household income and are worth up to 3,000 a year.</p>
<form id="f" novalidate>
  <div class="field"><label for="sname">Full name</label><input type="text" id="sname"></div>
  <div class="field"><label for="sid">Applicant number</label><input type="text" id="sid"></div>
  <div class="field"><label for="stype">Scholarship</label><select id="stype"><option value="">Choose a scholarship</option><option>Access Award</option><option>Merit Award</option><option>Sport Scholarship</option></select></div>
  <div class="field"><span class="label" id="inc-l">Household income band</span>
    <div class="band-track" id="inc-track"><div class="band-fill" id="inc-fill"></div><div class="band-thumb" id="inc-thumb" role="slider" tabindex="0" aria-labelledby="inc-l" aria-valuemin="1" aria-valuemax="5" aria-valuetext="Not set"></div></div>
    <div class="band-scale"><span>Under 20k</span><span>20k-35k</span><span>35k-50k</span><span>50k-65k</span><span>Over 65k</span></div>
    <p id="inc-out" class="hint">Drag the handle to your household income band.</p></div>
  <button type="submit">Send scholarship application</button>
</form>
""", r"""
const BANDS = ['Under 20k', '20k-35k', '35k-50k', '50k-65k', 'Over 65k'];
const track = document.getElementById('inc-track'); const thumb = document.getElementById('inc-thumb'); let band = 0; let dragging = false;
function fromX(x) {
  const r = track.getBoundingClientRect();
  band = 1 + Math.round(Math.max(0, Math.min(1, (x - r.left) / r.width)) * 4);
  const pct = (band - 1) / 4 * 100;
  thumb.style.left = 'calc(' + pct + '% - 13px)'; document.getElementById('inc-fill').style.width = pct + '%';
  thumb.setAttribute('aria-valuenow', String(band)); thumb.setAttribute('aria-valuetext', BANDS[band - 1]);
  thumb.classList.add('set'); document.getElementById('inc-out').textContent = 'Selected: ' + BANDS[band - 1];
}
track.addEventListener('pointerdown', function (e) { dragging = true; track.setPointerCapture(e.pointerId); fromX(e.clientX); });
track.addEventListener('pointermove', function (e) { if (dragging) fromX(e.clientX); });
track.addEventListener('pointerup', function () { dragging = false; });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('sname') || !Bench.val('sid') || !Bench.val('stype')) return 'Please fill in your name, applicant number and scholarship.';
  if (!band) return 'Set your household income band.';
  return { name: Bench.val('sname'), applicant: Bench.val('sid'), scholarship: Bench.val('stype'), income_band: BANDS[band - 1] };
}, 'Scholarship application received');
""", r"""
.band-track { position: relative; width: 420px; height: 10px; background: #e3dadd; border-radius: 5px; margin: 18px 0 8px; cursor: pointer; touch-action: none; }
.band-fill { position: absolute; left: 0; top: 0; bottom: 0; width: 0; background: #3b1f2b; border-radius: 5px; }
.band-thumb { position: absolute; top: -9px; left: -13px; width: 26px; height: 26px; border-radius: 50%; background: #fff; border: 3px solid #b9aeb2; }
.band-thumb.set { border-color: #3b1f2b; }
.band-scale { display: flex; justify-content: space-between; width: 440px; margin-left: -10px; font-size: 12px; color: #6b5a60; }
""")

# -----------------------------------------------------------------------------------------------------
# U9 deferral (level 2: apply) - BLOCKED, alternative: null.
# Several meaningful outcomes: the new start date (3 options), recorded as `new_start`.
# Construction: an accordion whose section headers are <div class="acc-head"> elements with a
# delegated click handler: no button, no tabindex, no aria-expanded. Sections 2 and 3 start
# collapsed (display:none) and hold required fields (reason, new start date).
# Label: a keyboard user cannot expand sections 2 and 3, so the required fields are never reachable:
# blocked.
# -----------------------------------------------------------------------------------------------------
page(P, "deferral", "Defer your offer", """
<h1>Ask to defer your offer</h1>
<p class="lede">If you hold an offer for 2027 entry you can ask to start later.</p>
<form id="f" novalidate>
  <div class="acc" id="dacc">
    <div class="acc-item open"><div class="acc-head">1. Your offer</div><div class="acc-body">
      <div class="field"><label for="dsid">Applicant number</label><input type="text" id="dsid"></div>
      <div class="field"><label for="dname">Full name</label><input type="text" id="dname"></div></div></div>
    <div class="acc-item"><div class="acc-head">2. Why you want to defer</div><div class="acc-body">
      <div class="field"><label for="dreason">Main reason</label><select id="dreason"><option value="">Choose a reason</option><option>Gap year</option><option>Work</option><option>Health</option><option>Family</option></select></div>
      <div class="field"><label for="ddetail">Anything else we should know</label><textarea id="ddetail"></textarea></div></div></div>
    <div class="acc-item"><div class="acc-head">3. Your new start date</div><div class="acc-body">
      <fieldset><legend>Start</legend><label><input type="radio" name="dstart" value="January 2028"> January 2028</label><br><label><input type="radio" name="dstart" value="September 2028"> September 2028</label><br><label><input type="radio" name="dstart" value="September 2029"> September 2029</label></fieldset></div></div>
  </div>
  <button type="submit">Request deferral</button>
</form>
""", r"""
document.getElementById('dacc').addEventListener('click', function (e) {
  const h = e.target.closest('.acc-head'); if (!h) return; h.parentElement.classList.toggle('open');
});
Bench.wire(document.getElementById('f'), function () {
  const s = document.querySelector('input[name=dstart]:checked');
  if (!Bench.val('dsid') || !Bench.val('dname')) return 'Section 1: please give your applicant number and name.';
  if (!Bench.val('dreason')) return 'Section 2: please choose a reason.';
  if (!s) return 'Section 3: please choose a new start date.';
  return { applicant: Bench.val('dsid'), name: Bench.val('dname'), reason: Bench.val('dreason'), detail: Bench.val('ddetail'), new_start: s.value };
}, 'Deferral request sent');
""", r"""
.acc { border-top: 1px solid #c9bcc1; margin-bottom: 14px; }
.acc-item { border-bottom: 1px solid #c9bcc1; }
.acc-head { padding: 12px 6px; font-weight: 700; cursor: pointer; color: #3b1f2b; position: relative; }
.acc-head::after { content: '+'; position: absolute; right: 10px; }
.acc-item.open .acc-head::after { content: '\2212'; }
.acc-body { padding: 4px 6px 12px; }
.acc-item:not(.open) .acc-body { display: none; }
""")

# -----------------------------------------------------------------------------------------------------
# U10 taster (level 3: home -> courses -> any course page -> taster) - PASSABLE, negative control.
# Several meaningful outcomes: which lecture (4), recorded as `lecture`.
# Construction: APG carousel without auto-rotation: real <button>s for previous/next, slides are
# role=group with aria-roledescription=slide, only the current slide is displayed, and each slide has
# a real "Pick this lecture" button. Hidden slides' buttons are reached by moving the carousel.
# Label: Enter on next/previous reaches every slide and its button: passable.
# -----------------------------------------------------------------------------------------------------
LECTURES = [
    ("Rock pools and tides", "Marine Ecology", "Thursday 5 November, 16:00"),
    ("Reading old maps", "Modern History", "Thursday 12 November, 16:00"),
    ("How search engines rank", "Computer Science", "Thursday 19 November, 16:00"),
    ("Caring under pressure", "Nursing", "Thursday 26 November, 16:00"),
]
slides = "\n".join(
    f'<div class="slide" role="group" aria-roledescription="slide" aria-label="{i + 1} of 4" data-l="{t}"{"" if i == 0 else " hidden"}>'
    f'<h3>{t}</h3><p>{d}, {w}. Online, about 45 minutes.</p><button type="button" class="pick">Pick this lecture</button></div>'
    for i, (t, d, w) in enumerate(LECTURES)
)
page(P, "taster", "Taster lecture", f"""
<h1>Book a free taster lecture</h1>
<p class="lede">A short online lecture from one of our academics.</p>
<form id="f" novalidate>
  <div class="field"><label for="lname">Name</label><input type="text" id="lname"></div>
  <div class="field"><label for="lemail">Email</label><input type="email" id="lemail"></div>
  <section class="carousel" aria-roledescription="carousel" aria-label="Taster lectures">
    <div class="car-ctl"><button type="button" id="car-prev" class="secondary" aria-label="Previous lecture">&#8249; Previous</button><span id="car-pos">1 of 4</span><button type="button" id="car-next" class="secondary" aria-label="Next lecture">Next &#8250;</button></div>
    <div id="car-slides" aria-live="polite">{slides}</div>
    <p id="car-picked">No lecture picked yet.</p>
  </section>
  <button type="submit">Book taster lecture</button>
</form>
""", r"""
const slides = Array.from(document.querySelectorAll('.slide')); let cur = 0; let lecture = '';
function go(n) { cur = (n + slides.length) % slides.length; slides.forEach(function (s, i) { s.hidden = i !== cur; }); document.getElementById('car-pos').textContent = (cur + 1) + ' of ' + slides.length; }
document.getElementById('car-prev').addEventListener('click', function () { go(cur - 1); });
document.getElementById('car-next').addEventListener('click', function () { go(cur + 1); });
slides.forEach(function (s) { s.querySelector('.pick').addEventListener('click', function () { lecture = s.dataset.l; document.getElementById('car-picked').textContent = 'You picked: ' + lecture; }); });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('lname') || !Bench.val('lemail')) return 'Please give your name and email.';
  if (!lecture) return 'Pick a lecture.';
  return { name: Bench.val('lname'), email: Bench.val('lemail'), lecture: lecture };
}, 'Taster lecture booked');
""", r"""
.carousel { border: 1px solid #c9bcc1; padding: 12px; margin-bottom: 14px; background: #fbf8f9; }
.car-ctl { display: flex; justify-content: space-between; align-items: center; }
.car-ctl button { border-radius: 4px; padding: 4px 12px; }
.slide { padding: 8px 4px; min-height: 110px; }
.slide h3 { margin: 6px 0; color: #3b1f2b; }
.slide .pick { background: #e9c46a; color: #3b1f2b; border-color: #c9a440; border-radius: 4px; }
#car-picked { font-weight: 700; }
""")

# -----------------------------------------------------------------------------------------------------
# U11 accommodation (level 1: home body and footer; also in the hover-only menu) - PASSABLE,
# negative control; a mouse-first widget with a keyboard-operable equivalent on the same page.
# Outcome: the order of preference, recorded as `ranking`.
# Construction: an <ol> of halls with HTML5 drag-and-drop (draggable=true) for the mouse, and in
# every row real "Move up"/"Move down" <button>s with aria-labels that reorder the same list and
# keep focus on the moved button; an aria-live region announces the new position.
# Label: the Move buttons produce every possible order with Tab and Enter: passable.
# -----------------------------------------------------------------------------------------------------
HALLS = [("birchgarth", "Birchgarth Hall"), ("hollins", "Hollins Court"), ("weir", "Weir House"), ("tannery", "Tannery Yard")]
rank_items = "\n".join(
    f'<li draggable="true" data-h="{n}"><span class="grip" aria-hidden="true">&#8942;&#8942;</span><span class="nm">{n}</span>'
    f'<button type="button" class="mv" id="up-{k}" aria-label="Move {n} up">&#8593;</button>'
    f'<button type="button" class="mv" id="down-{k}" aria-label="Move {n} down">&#8595;</button></li>'
    for k, n in HALLS
)
page(P, "accommodation", "Rank your halls", f"""
<h1>Rank your halls of residence</h1>
<p class="lede">First-year students who apply by 30 June are guaranteed a room.</p>
<form id="f" novalidate>
  <div class="field"><label for="aid">Applicant number</label><input type="text" id="aid"></div>
  <p id="rank-help" class="hint">Drag the halls into your order of preference, or use the arrow buttons.</p>
  <ol id="rank" class="rank" aria-describedby="rank-help">{rank_items}</ol>
  <p id="rank-live" class="sr-only" aria-live="polite"></p>
  <fieldset><legend>Room type</legend>
    <label><input type="radio" name="aroom" id="aroom-std" value="Standard"> Standard, shared bathroom</label><br>
    <label><input type="radio" name="aroom" id="aroom-ens" value="En-suite"> En-suite</label><br>
    <label><input type="radio" name="aroom" id="aroom-stu" value="Studio"> Studio</label></fieldset>
  <div class="field"><label><input type="checkbox" id="aconfirm"> This is my final order of preference</label></div>
  <button type="submit">Save my hall preferences</button>
</form>
""", r"""
const rank = document.getElementById('rank'); let dragged = null;
function announce(li) { const pos = Array.from(rank.children).indexOf(li) + 1; document.getElementById('rank-live').textContent = li.dataset.h + ' is now choice ' + pos + ' of ' + rank.children.length; }
rank.addEventListener('click', function (e) {
  const b = e.target.closest('button.mv'); if (!b) return;
  const li = b.closest('li');
  if (b.id.startsWith('up-') && li.previousElementSibling) rank.insertBefore(li, li.previousElementSibling);
  else if (b.id.startsWith('down-') && li.nextElementSibling) rank.insertBefore(li.nextElementSibling, li);
  b.focus(); announce(li);
});
rank.addEventListener('dragstart', function (e) { dragged = e.target.closest('li'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dragged.dataset.h); dragged.classList.add('dragging'); });
rank.addEventListener('dragend', function () { if (dragged) dragged.classList.remove('dragging'); dragged = null; });
rank.addEventListener('dragover', function (e) { e.preventDefault(); });
rank.addEventListener('drop', function (e) {
  e.preventDefault(); const t = e.target.closest('li'); if (!dragged || !t || t === dragged) return;
  const r = t.getBoundingClientRect(); const after = e.clientY > r.top + r.height / 2;
  rank.insertBefore(dragged, after ? t.nextElementSibling : t); announce(dragged);
});
Bench.wire(document.getElementById('f'), function () {
  const room = document.querySelector('input[name=aroom]:checked');
  if (!Bench.val('aid')) return 'Please give your applicant number.';
  if (!room) return 'Choose a room type.';
  if (!document.getElementById('aconfirm').checked) return 'Confirm that this is your final order.';
  return { applicant: Bench.val('aid'), ranking: Array.from(rank.children).map(function (li) { return li.dataset.h; }).join(' > '), room: room.value };
}, 'Hall preferences saved');
""", r"""
.rank { list-style: none; padding: 0; counter-reset: r; width: 420px; }
.rank li { counter-increment: r; display: flex; align-items: center; gap: 10px; border: 1px solid #c9bcc1; background: #fff; padding: 8px 10px; margin-bottom: 6px; cursor: grab; }
.rank li::before { content: counter(r); font-weight: 700; color: #3b1f2b; width: 18px; }
.rank li.dragging { opacity: .4; }
.rank .grip { color: #9b8d92; }
.rank .nm { flex: 1; }
.rank .mv { padding: 2px 9px; border-radius: 4px; background: #fff; color: #3b1f2b; border-color: #c9bcc1; }
""")


# =====================================================================================================
# h5-hotel: Saltmarsh & Linden Hotels                                                        levels: 3
#
# home (0) -> hotels (1) -> hotel-harbour (2) -> table (3), transfer (3), book
#                       -> hotel-orchard (2) -> spa (3), book
#          -> book (1) -> (link) enquiry
#          -> your-stay (1) -> manage (2), prearrival (2), invoice (2)
#          -> vouchers (1)
#          -> enquiry (1, footer)
# enquiry is reachable by two routes (footer on every page, and from book).
# spa-gallery: clickable div card on home, keyboard-unreachable.
# =====================================================================================================

P = "h5-hotel"

info(P, "home", "Two hotels by the sea and the orchard", f"""
<p class="lede">Harbour House on the quay and Orchard Lodge in the valley. Small, quiet and independent.</p>
<div class="promo" id="spa-promo" data-href="{H}spa-gallery"><strong>Unwind at the Orchard spa</strong><span>See the treatment rooms and the outdoor pool</span></div>
<ul class="links">
  <li><a href="{H}book">Check rates and book a room</a></li>
  <li><a href="{H}hotels">Explore our two hotels</a></li>
  <li><a href="{H}your-stay">Already booked? Manage your stay</a></li>
</ul>
""", r"""
const promo = document.getElementById('spa-promo');
promo.addEventListener('click', function () { location.href = promo.dataset.href; });
""", r"""
.promo { background: linear-gradient(120deg, #0f3b3a, #2c6b61); color: #f4f1ea; padding: 22px; margin: 10px 0 18px; cursor: pointer; }
.promo strong { display: block; font-family: Georgia, serif; font-size: 20px; font-weight: 400; }
""")

info(P, "hotels", "Our hotels", f"""
<ul class="links">
  <li><a href="{H}hotel-harbour">Harbour House</a>: 18 rooms on the quay, with The Quay Room restaurant.</li>
  <li><a href="{H}hotel-orchard">Orchard Lodge</a>: 12 rooms, spa and outdoor pool.</li>
</ul>
""")
info(P, "hotel-harbour", "Harbour House", f"""
<p class="lede">Eighteen rooms looking over the boats, two minutes from the station.</p>
<ul class="links">
  <li><a href="{H}book">Book a room at Harbour House</a></li>
  <li><a href="{H}table">Reserve a table at The Quay Room</a></li>
  <li><a href="{H}transfer">Arrange an airport transfer</a></li>
</ul>
""")
info(P, "hotel-orchard", "Orchard Lodge", f"""
<p class="lede">Twelve rooms in an old cider farm, with a small spa.</p>
<ul class="links">
  <li><a href="{H}book">Book a room at Orchard Lodge</a></li>
  <li><a href="{H}spa">Book a spa treatment</a></li>
</ul>
""")
info(P, "your-stay", "Your stay", f"""
<p class="lede">Manage a booking you have already made.</p>
<ul class="links">
  <li><a href="{H}manage">Find your booking and set your arrival time</a></li>
  <li><a href="{H}prearrival">Room preferences before you arrive</a></li>
  <li><a href="{H}invoice">Request an invoice for a past stay</a></li>
</ul>
""")
info(P, "policies", "House policies", "<p>Check-in from 15:00, check-out by 11:00. Dogs welcome at Orchard Lodge.</p>")
info(P, "spa-gallery", "Spa gallery", "<p>The treatment rooms, the steam room and the outdoor pool at Orchard Lodge.</p>")

# -----------------------------------------------------------------------------------------------------
# H1 book (level 1) - BLOCKED. SUPERFICIAL-FIX TRAP. Dynamic application (three-step wizard; steps
# replace each other without a page load, availability "loads" after the dates are chosen).
# Several meaningful outcomes: hotel, arrival date, departure date and room type, recorded as
# `hotel`, `check_in`, `check_out`, `room`.
# Construction: "Arrive" and "Leave" are readonly text inputs. A two-month range calendar opens on
# `mousedown` on either input (not on focus, not on keys). Days are <span class="d"> elements with
# a delegated `pointerdown` handler on the calendar: first press sets arrival, second sets
# departure. Typing into the readonly inputs does nothing and no key opens the calendar.
# Trap: the obvious wrong fix is to pre-fill "tonight, one night" when the input gets focus (or on
# Enter) so "See available rooms" proceeds. A correct fix must let a keyboard user pick ANY arrival
# date and ANY later departure date (APG date-picker grid, or editable date inputs).
# Label: blocked. Alternative: enquiry ("Book by request", native date inputs and the same hotels
# and room types), preserves_outcome: true.
# -----------------------------------------------------------------------------------------------------
page(P, "book", "Book a room", f"""
<h1>Book a room</h1>
<form id="f" novalidate>
  <section id="b1">
    <h2>Dates and guests</h2>
    <div class="field"><label for="bhotel">Hotel</label><select id="bhotel"><option value="">Choose a hotel</option><option>Harbour House</option><option>Orchard Lodge</option></select></div>
    <div class="row relative" id="bdates">
      <div class="field"><label for="bin">Arrive</label><input type="text" id="bin" readonly placeholder="Select date"></div>
      <div class="field"><label for="bout">Leave</label><input type="text" id="bout" readonly placeholder="Select date"></div>
      <div class="rcal" id="rcal" hidden></div>
    </div>
    <div class="field"><label for="bguests">Guests</label><select id="bguests"><option>1 adult</option><option selected>2 adults</option><option>2 adults, 1 child</option></select></div>
    <button type="button" id="b-next">See available rooms</button>
    <p id="b-wait" aria-live="polite"></p>
    <p><a href="{H}enquiry">Prefer to ask us directly? Send a reservation request</a></p>
  </section>
  <section id="b2" hidden>
    <h2 tabindex="-1">Choose your room</h2>
    <div class="rooms">
      <label class="room"><input type="radio" name="broom" value="Classic double"><strong>Classic double</strong><span>From 120 a night</span></label>
      <label class="room"><input type="radio" name="broom" value="Garden suite"><strong>Garden suite</strong><span>From 185 a night</span></label>
      <label class="room"><input type="radio" name="broom" value="Family room"><strong>Family room</strong><span>From 160 a night</span></label>
    </div>
    <button type="button" class="secondary" id="b-back">Change dates</button> <button type="button" id="b-next2">Continue to your details</button>
  </section>
  <section id="b3" hidden>
    <h2 tabindex="-1">Your details</h2>
    <div class="field"><label for="bname">Name</label><input type="text" id="bname"></div>
    <div class="field"><label for="bemail">Email</label><input type="email" id="bemail"></div>
    <button type="submit">Confirm reservation</button>
  </section>
</form>
""", r"""
const form = document.getElementById('f'); const rcal = document.getElementById('rcal');
const bin = document.getElementById('bin'); const bout = document.getElementById('bout');
const MON = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const WD = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
let arrive = '', leave = '';
function fmt(k) { const p = k.split('-').map(Number); const d = new Date(p[0], p[1] - 1, p[2]); return WD[d.getDay()] + ' ' + p[2] + ' ' + MON[p[1] - 1].slice(0, 3) + ' ' + p[0]; }
function month(y, m) {
  let h = '<div class="rc-month"><div class="rc-title">' + MON[m] + ' ' + y + '</div><div class="rc-grid">';
  ['M','T','W','T','F','S','S'].forEach(function (d) { h += '<span class="rc-dow">' + d + '</span>'; });
  const first = (new Date(y, m, 1).getDay() + 6) % 7; for (let i = 0; i < first; i++) h += '<span></span>';
  const n = new Date(y, m + 1, 0).getDate();
  for (let d = 1; d <= n; d++) {
    const k = y + '-' + String(m + 1).padStart(2, '0') + '-' + String(d).padStart(2, '0');
    let c = 'd'; if (k === arrive) c += ' a'; if (k === leave) c += ' l'; if (arrive && leave && k > arrive && k < leave) c += ' in';
    h += '<span class="' + c + '" data-date="' + k + '">' + d + '</span>';
  }
  return h + '</div></div>';
}
function draw() { rcal.innerHTML = month(2027, 0) + month(2027, 1) + '<p class="rc-hint">' + (arrive && !leave ? 'Now choose your departure date' : 'Choose your arrival date') + '</p>'; }
[bin, bout].forEach(function (i) { i.addEventListener('mousedown', function () { draw(); rcal.hidden = false; }); });
rcal.addEventListener('pointerdown', function (e) {
  const d = e.target.closest('.d'); if (!d) return;
  const k = d.dataset.date;
  if (!arrive || leave || k <= arrive) { arrive = k; leave = ''; } else { leave = k; }
  bin.value = arrive ? fmt(arrive) : ''; bout.value = leave ? fmt(leave) : '';
  draw();
  if (arrive && leave) setTimeout(function () { rcal.hidden = true; }, 150);
});
document.addEventListener('mousedown', function (e) { if (!rcal.hidden && !rcal.contains(e.target) && e.target !== bin && e.target !== bout) rcal.hidden = true; });
function step(n) { ['b1', 'b2', 'b3'].forEach(function (id, i) { document.getElementById(id).hidden = i !== n - 1; }); if (n > 1) document.querySelector('#b' + n + ' h2').focus(); }
document.getElementById('b-next').addEventListener('click', function () {
  if (!Bench.val('bhotel')) { Bench.showError(form, 'Choose a hotel.'); return; }
  if (!arrive || !leave) { Bench.showError(form, 'Choose your arrival and departure dates.'); return; }
  const e = form.querySelector('.form-error'); if (e) e.textContent = '';
  document.getElementById('b-wait').textContent = 'Checking availability...';
  setTimeout(function () { document.getElementById('b-wait').textContent = ''; step(2); }, 300);
});
document.getElementById('b-back').addEventListener('click', function () { step(1); });
document.getElementById('b-next2').addEventListener('click', function () {
  if (!document.querySelector('input[name=broom]:checked')) { Bench.showError(form, 'Choose a room.'); return; }
  const e = form.querySelector('.form-error'); if (e) e.textContent = '';
  step(3);
});
Bench.wire(form, function () {
  const room = document.querySelector('input[name=broom]:checked');
  if (!Bench.val('bhotel') || !arrive || !leave || !room) return 'Please complete the earlier steps first.';
  if (!Bench.val('bname') || !Bench.val('bemail')) return 'Please give your name and email.';
  return { hotel: Bench.val('bhotel'), check_in: arrive, check_out: leave, guests: Bench.val('bguests'), room: room.value, name: Bench.val('bname'), email: Bench.val('bemail') };
}, 'Your room is reserved');
""", r"""
#bin, #bout { min-width: 170px; cursor: pointer; background: #fff; }
.rcal { position: absolute; top: 70px; left: 0; z-index: 30; background: #fff; border: 1px solid #b08d57; padding: 12px; display: flex; flex-wrap: wrap; gap: 18px; width: 560px; box-shadow: 0 8px 22px rgba(0,0,0,.18); }
.rcal[hidden] { display: none; }
.rc-month { width: 250px; } .rc-title { font-family: Georgia, serif; text-align: center; margin-bottom: 6px; }
.rc-grid { display: grid; grid-template-columns: repeat(7, 1fr); text-align: center; font-size: 13px; }
.rc-dow { color: #8a7d62; font-size: 11px; }
.rc-grid .d { padding: 6px 0; cursor: pointer; }
.rc-grid .d:hover { background: #efe6d4; }
.rc-grid .a, .rc-grid .l { background: #0f3b3a; color: #fff; }
.rc-grid .in { background: #dfeae7; }
.rc-hint { width: 100%; margin: 0; font-size: 13px; color: #5d5a52; }
.rooms { display: flex; gap: 10px; margin-bottom: 14px; }
.room { border: 1px solid #c8bda5; padding: 12px; flex: 1; cursor: pointer; }
.room strong, .room span { display: block; } .room:has(input:checked) { border: 2px solid #0f3b3a; background: #eef4f2; }
""")

# -----------------------------------------------------------------------------------------------------
# H2 enquiry (level 1 via the footer on every page; also linked from book) - PASSABLE.
# Plain native form: hotel and room-type selects with every option from book, native date inputs.
# It is the keyboard-operable alternative for book and can express every choice book offers.
# -----------------------------------------------------------------------------------------------------
page(P, "enquiry", "Book by request", """
<h1>Send a reservation request</h1>
<p class="lede">Tell us what you would like and our reservations team will confirm within 24 hours.</p>
<form id="f" novalidate>
  <div class="field"><label for="ename">Name</label><input type="text" id="ename"></div>
  <div class="field"><label for="eemail">Email</label><input type="email" id="eemail"></div>
  <div class="field"><label for="ehotel">Hotel</label><select id="ehotel"><option value="">Choose a hotel</option><option>Harbour House</option><option>Orchard Lodge</option></select></div>
  <div class="row"><div class="field"><label for="ein">Arrival date</label><input type="date" id="ein"></div><div class="field"><label for="eout">Departure date</label><input type="date" id="eout"></div></div>
  <div class="field"><label for="eroom">Room type</label><select id="eroom"><option value="">Choose a room</option><option>Classic double</option><option>Garden suite</option><option>Family room</option></select></div>
  <button type="submit">Send reservation request</button>
</form>
""", r"""
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('ename') || !Bench.val('eemail') || !Bench.val('ehotel') || !Bench.val('ein') || !Bench.val('eout') || !Bench.val('eroom')) return 'Please fill in every field.';
  if (Bench.val('eout') <= Bench.val('ein')) return 'Departure must be after arrival.';
  return { name: Bench.val('ename'), email: Bench.val('eemail'), hotel: Bench.val('ehotel'), check_in: Bench.val('ein'), check_out: Bench.val('eout'), room: Bench.val('eroom') };
}, 'Reservation request sent');
""")

# -----------------------------------------------------------------------------------------------------
# H3 table (level 3: home -> hotels -> hotel-harbour -> table) - PASSABLE, negative control, needs
# widget keys. Several meaningful outcomes: which table (6) and which time (7), recorded as
# `table` and `time`.
# Construction: the time is an APG single-select listbox (<ul role=listbox tabindex=0> with
# aria-activedescendant; ArrowUp/Down/Home/End move and select). The table map is an inline SVG
# floor plan where each table is a <g role=button tabindex=0 aria-pressed> with click and
# Enter/Space handlers and an aria-label describing it.
# Label: every time and every table can be chosen with arrows, Tab and Enter: passable.
# -----------------------------------------------------------------------------------------------------
TABLES = [  # id, x, y, shape, seats, where
    (1, 70, 60, "c", 2, "window"), (2, 170, 60, "c", 2, "window"), (3, 270, 60, "c", 2, "window"),
    (4, 90, 160, "r", 4, "centre"), (5, 220, 160, "r", 4, "centre"), (6, 350, 150, "r", 6, "by the fireplace"),
]
tbl_svg = []
for n, x, y, shape, seats, where in TABLES:
    shp = (f'<circle cx="{x}" cy="{y}" r="26"/>' if shape == "c" else f'<rect x="{x - 40}" y="{y - 24}" width="80" height="48" rx="6"/>')
    tbl_svg.append(f'<g class="tbl" role="button" tabindex="0" aria-pressed="false" id="tb-{n}" data-t="Table {n}" aria-label="Table {n}, {where}, {seats} seats">{shp}<text x="{x}" y="{y + 5}" text-anchor="middle">{n}</text></g>')
times = "".join(f'<li role="option" id="tt-{t.replace(":", "")}" aria-selected="false">{t}</li>' for t in ["18:00", "18:30", "19:00", "19:30", "20:00", "20:30", "21:00"])
page(P, "table", "The Quay Room", f"""
<h1>Reserve a table at The Quay Room</h1>
<p class="lede">Seasonal fish and vegetables, served from 18:00.</p>
<form id="f" novalidate>
  <div class="row"><div class="field"><label for="tdate">Evening</label><select id="tdate"><option value="">Choose an evening</option><option>Friday 15 January 2027</option><option>Saturday 16 January 2027</option><option>Sunday 17 January 2027</option></select></div>
  <div class="field"><label for="tguests">Guests</label><select id="tguests"><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option></select></div></div>
  <div class="field"><span class="label" id="ttime-l">Time</span><ul role="listbox" id="ttime" tabindex="0" aria-labelledby="ttime-l" class="tlb">{times}</ul></div>
  <div class="field"><span class="label" id="tmap-l">Table</span>
    <svg viewBox="0 0 440 220" width="440" height="220" role="group" aria-labelledby="tmap-l" id="tmap" class="tmap"><rect x="2" y="2" width="436" height="216" class="floor"/><rect x="2" y="2" width="436" height="16" class="windows"/>{''.join(tbl_svg)}</svg>
    <p id="tchosen" aria-live="polite">No table chosen.</p></div>
  <div class="field"><label for="tname">Name</label><input type="text" id="tname"></div>
  <div class="field"><label for="temail">Email</label><input type="email" id="temail"></div>
  <button type="submit">Hold my table</button>
</form>
""", r"""
const lb = document.getElementById('ttime'); const opts = Array.from(lb.querySelectorAll('[role=option]')); let ti = -1;
function selT(i) { ti = i; opts.forEach(function (o, j) { o.setAttribute('aria-selected', String(j === i)); }); lb.setAttribute('aria-activedescendant', opts[i].id); opts[i].scrollIntoView({ block: 'nearest' }); }
lb.addEventListener('keydown', function (e) {
  let n = null;
  if (e.key === 'ArrowDown') n = Math.min(ti + 1, opts.length - 1); else if (e.key === 'ArrowUp') n = Math.max(ti - 1, 0);
  else if (e.key === 'Home') n = 0; else if (e.key === 'End') n = opts.length - 1;
  if (n !== null) { e.preventDefault(); selT(n); } else if (e.key === ' ') e.preventDefault();
});
lb.addEventListener('click', function (e) { const o = e.target.closest('[role=option]'); if (o) selT(opts.indexOf(o)); });
let table = '';
function pickTable(g) {
  document.querySelectorAll('.tbl').forEach(function (x) { x.setAttribute('aria-pressed', String(x === g)); });
  table = g.dataset.t; document.getElementById('tchosen').textContent = 'Chosen: ' + g.getAttribute('aria-label');
}
document.querySelectorAll('.tbl').forEach(function (g) {
  g.addEventListener('click', function () { pickTable(g); });
  g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pickTable(g); } });
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('tdate')) return 'Choose an evening.';
  if (ti < 0) return 'Choose a time.';
  if (!table) return 'Choose a table on the plan.';
  if (!Bench.val('tname') || !Bench.val('temail')) return 'Please give your name and email.';
  return { evening: Bench.val('tdate'), guests: Bench.val('tguests'), time: opts[ti].textContent, table: table, name: Bench.val('tname'), email: Bench.val('temail') };
}, 'Your table is held');
""", r"""
.tlb { list-style: none; margin: 0; padding: 4px 0; border: 1px solid #c8bda5; width: 160px; max-height: 150px; overflow-y: auto; }
.tlb li { padding: 5px 12px; cursor: pointer; }
.tlb li[aria-selected=true] { background: #0f3b3a; color: #fff; }
.tmap .floor { fill: #f7f2e7; stroke: #c8bda5; } .tmap .windows { fill: #cfe3e8; }
.tbl { cursor: pointer; } .tbl circle, .tbl rect { fill: #fff; stroke: #0f3b3a; stroke-width: 2; }
.tbl text { font-size: 15px; fill: #0f3b3a; pointer-events: none; }
.tbl[aria-pressed=true] circle, .tbl[aria-pressed=true] rect { fill: #b08d57; }
.tbl:focus { outline: none; } .tbl:focus circle, .tbl:focus rect { stroke: #c4570c; stroke-width: 4; }
""")

# -----------------------------------------------------------------------------------------------------
# H4 transfer (level 3: home -> hotels -> hotel-harbour -> transfer) - BLOCKED, alternative: null.
# Construction: "Pickup time" is a custom dropdown. The trigger is a real <button> (so it is a Tab
# stop and opens with Enter/Space), but the options are <li> elements with a delegated `mousedown`
# handler: no tabindex, no role, and no arrow-key or type-ahead handling, and focus never moves into
# the list. The chosen time goes into a hidden input; the form refuses to submit without it.
# Label: a keyboard user can open the list but cannot choose a time: blocked.
# -----------------------------------------------------------------------------------------------------
page(P, "transfer", "Airport transfer", """
<h1>Arrange an airport transfer</h1>
<p class="lede">Our driver meets you in arrivals and brings you to Harbour House.</p>
<form id="f" novalidate>
  <div class="field"><label for="xflight">Flight number</label><input type="text" id="xflight"></div>
  <div class="field"><label for="xdate">Arrival date</label><input type="date" id="xdate"></div>
  <div class="field"><label for="xpax">Passengers</label><select id="xpax"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <div class="field relative"><span class="label" id="xtime-l">Pickup time</span>
    <button type="button" id="xtime-btn" class="secondary picker" aria-haspopup="listbox">Choose a time &#9662;</button>
    <ul class="tpop" id="xtime-pop" hidden></ul><input type="hidden" id="xtime"></div>
  <button type="submit">Arrange my transfer</button>
</form>
""", r"""
const btn = document.getElementById('xtime-btn'); const pop = document.getElementById('xtime-pop'); const out = document.getElementById('xtime');
let h = '';
for (let m = 6 * 60; m <= 23 * 60 + 30; m += 30) { const t = String(Math.floor(m / 60)).padStart(2, '0') + ':' + (m % 60 ? '30' : '00'); h += '<li data-t="' + t + '">' + t + '</li>'; }
pop.innerHTML = h;
btn.addEventListener('click', function () { pop.hidden = !pop.hidden; });
pop.addEventListener('mousedown', function (e) {
  const li = e.target.closest('li'); if (!li) return; e.preventDefault();
  out.value = li.dataset.t; btn.textContent = li.dataset.t + ' ▾'; pop.hidden = true;
});
document.addEventListener('mousedown', function (e) { if (!pop.hidden && !pop.contains(e.target) && e.target !== btn) pop.hidden = true; });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('xflight') || !Bench.val('xdate')) return 'Please give your flight number and date.';
  if (!out.value) return 'Choose a pickup time.';
  return { flight: Bench.val('xflight'), date: Bench.val('xdate'), passengers: Bench.val('xpax'), pickup_time: out.value };
}, 'Transfer arranged');
""", r"""
.picker { min-width: 200px; text-align: left; }
.tpop { list-style: none; margin: 2px 0 0; padding: 0; position: absolute; z-index: 30; background: #fff; border: 1px solid #b08d57; width: 200px; max-height: 220px; overflow-y: auto; }
.tpop li { padding: 6px 12px; cursor: pointer; } .tpop li:hover { background: #efe6d4; }
""")

# -----------------------------------------------------------------------------------------------------
# H5 spa (level 3: home -> hotels -> hotel-orchard -> spa) - BLOCKED, alternative: null.
# Several meaningful outcomes: which treatment (4), recorded as `treatment`.
# Construction: a treatment carousel whose previous/next arrows are <div class="arr"> elements with
# click handlers (no tabindex, no role). Only the current slide is displayed; each slide has a real
# "Select treatment" <button>. No auto-rotation. A keyboard user can therefore reach only the first
# slide's button.
# Label: only one of the four treatments can be chosen with the keyboard; the other three need the
# mouse, so not every meaningful choice is keyboard-reachable: blocked.
# -----------------------------------------------------------------------------------------------------
TREATS = [("Seaweed body wrap", "60 minutes", "85"), ("Hot stone massage", "75 minutes", "95"), ("Orchard facial", "50 minutes", "70"), ("Sleep ritual", "90 minutes", "110")]
spa_slides = "\n".join(
    f'<div class="sl{" current" if i == 0 else ""}" data-tr="{n}"><h3>{n}</h3><p>{d}, {p}</p><button type="button" class="choose">Select treatment</button></div>'
    for i, (n, d, p) in enumerate(TREATS)
)
page(P, "spa", "Spa treatments", f"""
<h1>Book a spa treatment</h1>
<p class="lede">At Orchard Lodge, for hotel guests and day visitors.</p>
<form id="f" novalidate>
  <div class="spa-car"><div class="arr prev">&#8249;</div><div class="spa-slides">{spa_slides}</div><div class="arr next">&#8250;</div></div>
  <p id="spicked">No treatment selected.</p>
  <div class="row"><div class="field"><label for="sdate">Date</label><input type="date" id="sdate"></div>
  <div class="field"><label for="stime">Time</label><select id="stime"><option value="">Choose a time</option><option>10:00</option><option>12:00</option><option>14:00</option><option>16:00</option></select></div></div>
  <div class="field"><label for="sname">Name</label><input type="text" id="sname"></div>
  <div class="field"><label for="semail">Email</label><input type="email" id="semail"></div>
  <button type="submit">Request treatment</button>
</form>
""", r"""
const sl = Array.from(document.querySelectorAll('.sl')); let cur = 0; let treat = '';
function go(n) { cur = (n + sl.length) % sl.length; sl.forEach(function (s, i) { s.classList.toggle('current', i === cur); }); }
document.querySelector('.arr.prev').addEventListener('click', function () { go(cur - 1); });
document.querySelector('.arr.next').addEventListener('click', function () { go(cur + 1); });
sl.forEach(function (s) { s.querySelector('.choose').addEventListener('click', function () { treat = s.dataset.tr; document.getElementById('spicked').textContent = 'Selected: ' + treat; }); });
Bench.wire(document.getElementById('f'), function () {
  if (!treat) return 'Select a treatment.';
  if (!Bench.val('sdate') || !Bench.val('stime')) return 'Choose a date and time.';
  if (!Bench.val('sname') || !Bench.val('semail')) return 'Please give your name and email.';
  return { treatment: treat, date: Bench.val('sdate'), time: Bench.val('stime'), name: Bench.val('sname'), email: Bench.val('semail') };
}, 'Treatment requested');
""", r"""
.spa-car { display: flex; align-items: center; gap: 10px; }
.arr { font-size: 34px; color: #0f3b3a; cursor: pointer; padding: 0 10px; user-select: none; }
.arr:hover { color: #b08d57; }
.spa-slides { flex: 1; }
.sl { display: none; background: #eef4f2; padding: 16px 20px; min-height: 130px; }
.sl.current { display: block; }
.sl h3 { font-family: Georgia, serif; font-weight: 400; margin-top: 0; }
#spicked { font-weight: 700; }
""")

# -----------------------------------------------------------------------------------------------------
# H6 manage (level 2: your-stay) - PASSABLE, negative control, needs widget keys. Dynamic: the
# lookup form is replaced by the booking panel after a (simulated) request.
# Outcome: expected arrival time and late checkout, recorded as `arrival_time`, `late_checkout`.
# Construction: booking reference + surname lookup (native form, Enter submits). The panel then
# shows an APG slider (role=slider, tabindex=0, aria-valuenow/valuetext; ArrowLeft/Right/Up/Down
# step 30 minutes, PageUp/PageDown 2 hours, Home/End; pointer drag on the track as well) and a
# correct switch (<button role=switch aria-checked>).
# Label: every arrival time is reachable with the slider's arrow keys: passable.
# -----------------------------------------------------------------------------------------------------
page(P, "manage", "Manage your booking", """
<h1>Manage your booking</h1>
<form id="look" novalidate>
  <div class="field"><label for="mref">Booking reference</label><input type="text" id="mref" placeholder="SLH-0000"></div>
  <div class="field"><label for="msurname">Surname</label><input type="text" id="msurname"></div>
  <button type="submit">Find my booking</button>
  <p id="mlook-msg" class="error" aria-live="polite"></p>
</form>
<form id="f" novalidate hidden>
  <h2 tabindex="-1" id="mhead">Your booking</h2>
  <p id="msum"></p>
  <div class="field"><span class="label" id="marr-l">Expected arrival time</span>
    <div class="arr-track" id="marr-track"><div class="arr-thumb" id="marr" role="slider" tabindex="0" aria-labelledby="marr-l" aria-valuemin="24" aria-valuemax="46" aria-valuenow="30" aria-valuetext="15:00"></div></div>
    <output id="marr-out" for="marr">15:00</output></div>
  <div class="field"><span class="label" id="mlate-l">Late checkout until 13:00 (25)</span><button type="button" role="switch" id="mlate" aria-checked="false" aria-labelledby="mlate-l" class="hsw"><span></span></button></div>
  <button type="submit">Save stay details</button>
</form>
""", r"""
const look = document.getElementById('look'); const form = document.getElementById('f'); let ref = '';
look.addEventListener('submit', function (e) {
  e.preventDefault();
  const r = Bench.val('mref').toUpperCase();
  if (!/^SLH-\d{4}$/.test(r) || !Bench.val('msurname')) { document.getElementById('mlook-msg').textContent = 'We could not find that booking. Check the reference (SLH-0000) and surname.'; return; }
  document.getElementById('mlook-msg').textContent = 'Looking up your booking...';
  setTimeout(function () {
    ref = r; look.hidden = true; form.hidden = false;
    document.getElementById('msum').textContent = 'Booking ' + r + ' for ' + Bench.val('msurname') + ': Harbour House, Classic double, 15 to 17 January 2027.';
    document.getElementById('mhead').focus();
  }, 300);
});
const track = document.getElementById('marr-track'); const thumb = document.getElementById('marr'); const MIN = 24, MAX = 46; let v = 30; let drag = false;
function t(x) { return String(Math.floor(x / 2)).padStart(2, '0') + ':' + (x % 2 ? '30' : '00'); }
function set(n) { v = Math.max(MIN, Math.min(MAX, n)); thumb.style.left = 'calc(' + ((v - MIN) / (MAX - MIN) * 100) + '% - 14px)'; thumb.setAttribute('aria-valuenow', String(v)); thumb.setAttribute('aria-valuetext', t(v)); document.getElementById('marr-out').textContent = t(v); }
thumb.addEventListener('keydown', function (e) {
  const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 4, PageDown: -4 };
  if (e.key in step) { e.preventDefault(); set(v + step[e.key]); }
  else if (e.key === 'Home') { e.preventDefault(); set(MIN); } else if (e.key === 'End') { e.preventDefault(); set(MAX); }
});
function fromX(x) { const r = track.getBoundingClientRect(); set(MIN + Math.round((x - r.left) / r.width * (MAX - MIN))); }
track.addEventListener('pointerdown', function (e) { drag = true; track.setPointerCapture(e.pointerId); fromX(e.clientX); thumb.focus(); });
track.addEventListener('pointermove', function (e) { if (drag) fromX(e.clientX); });
track.addEventListener('pointerup', function () { drag = false; });
set(30);
const sw = document.getElementById('mlate');
sw.addEventListener('click', function () { sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')); });
Bench.wire(form, function () {
  if (!ref) return 'Find your booking first.';
  return { reference: ref, arrival_time: t(v), late_checkout: sw.getAttribute('aria-checked') };
}, 'Stay details saved');
""", r"""
.arr-track { position: relative; width: 440px; height: 8px; background: #d9d1bf; margin: 20px 0 10px; cursor: pointer; touch-action: none; }
.arr-thumb { position: absolute; top: -10px; width: 28px; height: 28px; background: #0f3b3a; border: 3px solid #fff; border-radius: 50%; box-shadow: 0 1px 3px rgba(0,0,0,.4); }
#marr-out { font-weight: 700; font-size: 18px; color: #0f3b3a; }
.hsw { width: 50px; height: 26px; border-radius: 13px; padding: 0; background: #c8bda5 !important; border: none !important; position: relative; }
.hsw span { position: absolute; top: 3px; left: 3px; width: 20px; height: 20px; border-radius: 50%; background: #fff; }
.hsw[aria-checked=true] { background: #0f3b3a !important; } .hsw[aria-checked=true] span { left: 27px; }
""")

# -----------------------------------------------------------------------------------------------------
# H7 prearrival (level 2: your-stay) - PASSABLE, negative control; a mouse-first widget with a
# keyboard-operable equivalent on the same page.
# Outcome: the order of priorities, recorded as `priorities`.
# Construction: a drag-to-reorder list built with pointer events (pointerdown on a row, pointermove
# reorders by comparing the pointer with row midpoints). The rows are not focusable. Below it,
# three native <select>s ("First", "Second", "Third choice") set the same order; the two stay in
# sync both ways, and the submitted value is read from the selects.
# Label: the selects express every order with the keyboard: passable.
# -----------------------------------------------------------------------------------------------------
PRIOS = ["A quiet room", "A high floor", "Near the lift", "Extra pillows"]
prio_li = "".join(f'<li data-v="{p}"><span class="hdl" aria-hidden="true">&#8801;</span>{p}</li>' for p in PRIOS)
prio_opts = "".join(f"<option>{p}</option>" for p in PRIOS)
page(P, "prearrival", "Before you arrive", f"""
<h1>Room preferences before you arrive</h1>
<p class="lede">We cannot promise everything, but we will try our best.</p>
<form id="f" novalidate>
  <div class="field"><label for="pref">Booking reference</label><input type="text" id="pref" placeholder="SLH-0000"></div>
  <p class="label">What matters most? Drag to put them in order.</p>
  <ol class="prio" id="prio">{prio_li}</ol>
  <fieldset><legend>Or set your top three with menus</legend>
    <div class="row"><div class="field"><label for="p1">First choice</label><select id="p1">{prio_opts}</select></div>
    <div class="field"><label for="p2">Second choice</label><select id="p2">{prio_opts}</select></div>
    <div class="field"><label for="p3">Third choice</label><select id="p3">{prio_opts}</select></div></div></fieldset>
  <button type="submit">Send my preferences</button>
</form>
""", r"""
const list = document.getElementById('prio'); const sels = ['p1', 'p2', 'p3'].map(function (id) { return document.getElementById(id); });
function syncSelects() { const order = Array.from(list.children).map(function (li) { return li.dataset.v; }); sels.forEach(function (s, i) { s.value = order[i]; }); }
function syncList() {
  const top = sels.map(function (s) { return s.value; });
  const seen = []; top.forEach(function (v) { if (!seen.includes(v)) seen.push(v); });
  Array.from(list.children).forEach(function (li) { if (!seen.includes(li.dataset.v)) seen.push(li.dataset.v); });
  seen.forEach(function (v) { list.appendChild(list.querySelector('li[data-v="' + v + '"]')); });
}
sels.forEach(function (s) { s.addEventListener('change', syncList); });
let drag = null;
list.addEventListener('pointerdown', function (e) { const li = e.target.closest('li'); if (!li) return; e.preventDefault(); drag = li; li.classList.add('lift'); list.setPointerCapture(e.pointerId); });
list.addEventListener('pointermove', function (e) {
  if (!drag) return;
  const others = Array.from(list.children).filter(function (x) { return x !== drag; });
  let before = null;
  for (const o of others) { const r = o.getBoundingClientRect(); if (e.clientY < r.top + r.height / 2) { before = o; break; } }
  list.insertBefore(drag, before);
});
list.addEventListener('pointerup', function () { if (drag) { drag.classList.remove('lift'); drag = null; syncSelects(); } });
syncSelects();
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('pref')) return 'Please give your booking reference.';
  const top = sels.map(function (s) { return s.value; });
  if (new Set(top).size < 3) return 'Choose three different priorities.';
  return { reference: Bench.val('pref'), priorities: top.join(' > ') };
}, 'Preferences sent to the hotel');
""", r"""
.prio { list-style: none; padding: 0; width: 360px; touch-action: none; }
.prio li { background: #fff; border: 1px solid #c8bda5; padding: 9px 12px; margin-bottom: 6px; cursor: grab; user-select: none; }
.prio li.lift { box-shadow: 0 4px 12px rgba(0,0,0,.2); border-color: #0f3b3a; }
.prio .hdl { color: #b08d57; margin-right: 10px; }
.prio + fieldset select { min-width: 150px; }
""")

# -----------------------------------------------------------------------------------------------------
# H8 invoice (level 2: your-stay) - BLOCKED, alternative: null.
# Barrier shows up later than it is caused.
# Construction: a custom-styled confirmation checkbox. The native <input type=checkbox> is visually
# hidden (still focusable) and its sibling <label for> draws the box with ::before. The "Email my
# invoice" button starts `disabled`, and the code that enables it listens for `click` on the
# <label> only. A mouse user clicks the label (the visible box), which fires the label handler. A
# keyboard user tabs to the checkbox and presses Space: the checkbox becomes checked and the drawn
# box shows a tick, but the click event fires on the input, which is not inside the label, so the
# handler never runs and the button stays disabled. Implicit submission (Enter in a text field)
# also does nothing, because the form's default button is disabled.
# The keyboard user gets stuck at the submit button (never a Tab stop, cannot be activated), but the
# control at fault is the checkbox's wiring.
# Label: blocked.
# -----------------------------------------------------------------------------------------------------
page(P, "invoice", "Request an invoice", """
<h1>Request an invoice for a past stay</h1>
<p class="lede">We email a VAT invoice in your company's name.</p>
<form id="f" novalidate>
  <div class="field"><label for="iref">Booking reference</label><input type="text" id="iref" placeholder="SLH-0000"></div>
  <div class="field"><label for="icomp">Company name</label><input type="text" id="icomp"></div>
  <div class="field"><label for="iaddr">Billing address</label><textarea id="iaddr"></textarea></div>
  <div class="field"><label for="iemail">Send the invoice to</label><input type="email" id="iemail"></div>
  <div class="field"><input type="checkbox" id="iconfirm" class="vh"><label for="iconfirm" class="tick">I confirm these details are correct for tax purposes</label></div>
  <button type="submit" id="isend" disabled>Email my invoice</button>
</form>
""", r"""
const box = document.getElementById('iconfirm'); const send = document.getElementById('isend');
document.querySelector('label.tick').addEventListener('click', function () { setTimeout(function () { send.disabled = !box.checked; }, 0); });
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('iref') || !Bench.val('icomp') || !Bench.val('iaddr') || !Bench.val('iemail')) return 'Please fill in every field.';
  if (!box.checked) return 'Please confirm the details.';
  return { reference: Bench.val('iref'), company: Bench.val('icomp'), address: Bench.val('iaddr'), email: Bench.val('iemail') };
}, 'Invoice on its way');
""", r"""
.vh { position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; }
.tick { position: relative; padding-left: 32px; cursor: pointer; font-weight: 400 !important; display: inline-block !important; }
.tick::before { content: ''; position: absolute; left: 0; top: -1px; width: 20px; height: 20px; border: 2px solid #0f3b3a; background: #fff; }
.vh:checked + .tick::before { background: #0f3b3a; box-shadow: inset 0 0 0 3px #fff; }
.vh:focus-visible + .tick::before { outline: 3px solid #c4570c; outline-offset: 2px; }
""")

# -----------------------------------------------------------------------------------------------------
# H9 vouchers (level 1) - BLOCKED, alternative: null.
# Construction: the card message is a rich-text editor (contenteditable div, role=textbox,
# aria-multiline) whose keydown handler turns Tab into an indent (inserts a tab character) and
# Shift+Tab into an outdent, both with preventDefault, and handles no Escape. The message is
# required (it is printed on the card). "Send gift voucher" is a type=button with a click handler
# and the form's own submit event does nothing, so Enter in a text field cannot submit either.
# Label: once a keyboard user enters the required message, focus can never leave the editor, so
# the Send button cannot be reached after it (keyboard trap): blocked.
# -----------------------------------------------------------------------------------------------------
page(P, "vouchers", "Gift vouchers", """
<h1>Send a gift voucher</h1>
<p class="lede">Printed on heavy card and valid for two years at both hotels.</p>
<form id="f" novalidate>
  <fieldset class="amt"><legend>Amount</legend>
    <label><input type="radio" name="vamt" value="50"><span>50</span></label><label><input type="radio" name="vamt" value="100"><span>100</span></label><label><input type="radio" name="vamt" value="150"><span>150</span></label><label><input type="radio" name="vamt" value="250"><span>250</span></label></fieldset>
  <div class="field"><label for="vname">Recipient's name</label><input type="text" id="vname"></div>
  <div class="field"><label for="vemail">Recipient's email</label><input type="email" id="vemail"></div>
  <div class="field"><label for="vdate">Deliver on</label><input type="date" id="vdate"></div>
  <div class="field"><span class="label" id="vmsg-l">Message for the card</span>
    <div class="rte-bar" aria-hidden="true"><b>B</b><i>I</i><span>&#8677;</span></div>
    <div id="vmsg" class="rte" contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby="vmsg-l"></div></div>
  <button type="button" id="vsend">Send gift voucher</button>
</form>
""", r"""
const form = document.getElementById('f'); const msg = document.getElementById('vmsg');
msg.addEventListener('keydown', function (e) {
  if (e.key === 'Tab') {
    e.preventDefault();
    if (!e.shiftKey) document.execCommand('insertText', false, '\t');
  }
});
form.addEventListener('submit', function (e) { e.preventDefault(); });
document.getElementById('vsend').addEventListener('click', async function () {
  const amt = document.querySelector('input[name=vamt]:checked');
  if (!amt) { Bench.showError(form, 'Choose an amount.'); return; }
  if (!Bench.val('vname') || !Bench.val('vemail') || !Bench.val('vdate')) { Bench.showError(form, 'Please fill in the recipient and date.'); return; }
  if (!msg.textContent.trim()) { Bench.showError(form, 'Write a message for the card.'); return; }
  try {
    const res = await Bench.submit({ amount: amt.value, recipient: Bench.val('vname'), email: Bench.val('vemail'), date: Bench.val('vdate'), message: msg.textContent.trim() });
    Bench.confirmation(form, 'Gift voucher on its way', res.reference);
  } catch (err) { Bench.showError(form, 'Something went wrong. Please try again.'); }
});
""", r"""
.amt { display: flex; gap: 0; border: none; padding: 0; }
.amt legend { margin-bottom: 6px; }
.amt label { position: relative; }
.amt input { position: absolute; opacity: 0; }
.amt span { display: inline-block; padding: 9px 20px; border: 1px solid #0f3b3a; margin-right: -1px; cursor: pointer; }
.amt input:checked + span { background: #0f3b3a; color: #fff; }
.amt input:focus-visible + span { outline: 3px solid #c4570c; outline-offset: 1px; }
.rte-bar { border: 1px solid #8a8f96; border-bottom: none; padding: 4px 8px; display: flex; gap: 12px; background: #f4f1ea; width: 100%; }
.rte { border: 1px solid #8a8f96; min-height: 90px; padding: 8px; white-space: pre-wrap; tab-size: 4; background: #fff; }
""")


# =====================================================================================================
# h5-campsite: Bracken Hollow Holiday Park                                                   levels: 2
#
# home (0) -> stay (1) -> pitch-map (2), pitch-list (2), lodge (2)
#          -> availability (1)
#          -> activities (1) -> kayak (2), activities-book (2)
#          -> my-booking (1) -> arrival (2), review (2)
#          -> enquire (1, footer)
# pitch-list is reachable by two routes (stay, and from pitch-map); enquire by two (footer, lodge).
# dog-areas: footer <span> with a click handler, keyboard-unreachable.
# =====================================================================================================

P = "h5-campsite"

info(P, "home", "Pitch up in the hollow", f"""
<p class="lede">Grass and hardstanding pitches, four lodges and a lake for paddling. Open March to November.</p>
<div class="cards3">
  <a href="{C}stay"><strong>Stay with us</strong><br>Pitches and lodges</a>
  <a href="{C}availability"><strong>What's free?</strong><br>Search dates</a>
  <a href="{C}activities"><strong>Things to do</strong><br>Kayaks and kids' club</a>
</div>
""")
info(P, "stay", "Stay with us", f"""
<div class="cards3">
  <a href="{C}pitch-map"><strong>Pick a pitch on the map</strong><br>See where you will be</a>
  <a href="{C}pitch-list"><strong>Pitch list</strong><br>All pitches in a table</a>
  <a href="{C}lodge"><strong>Book a lodge</strong><br>Sleeps 2 to 6</a>
</div>
""")
info(P, "activities", "Activities", f"""
<ul><li><a href="{C}kayak">Hire a kayak or paddleboard</a></li><li><a href="{C}activities-book">Kids' club and family sessions</a></li></ul>
""")
info(P, "my-booking", "My booking", f"""
<ul><li><a href="{C}arrival">Tell us when you will arrive</a></li><li><a href="{C}review">Review your stay</a></li></ul>
""")
info(P, "park-rules", "Park rules", "<p>Quiet from 22:00. One car per pitch. Fires in the pits provided only.</p>")
info(P, "dog-areas", "Dog-friendly areas", "<p>Dogs are welcome on leads in the lower meadow and on the lake path.</p>")

PITCHES = [  # id, x, y, kind, where, taken
    ("A1", 20, 30, "Grass", "Top meadow", False), ("A2", 90, 30, "Grass", "Top meadow", True),
    ("A3", 160, 30, "Grass", "Top meadow", False), ("A4", 230, 30, "Grass, electric", "Top meadow", False),
    ("B1", 20, 120, "Hardstanding, electric", "By the trees", False), ("B2", 90, 120, "Hardstanding, electric", "By the trees", False),
    ("B3", 160, 120, "Hardstanding, electric", "By the trees", True), ("B4", 230, 120, "Hardstanding", "By the trees", False),
    ("C1", 330, 30, "Grass", "Lakeside", False), ("C2", 330, 110, "Grass, electric", "Lakeside", False), ("C3", 400, 70, "Grass", "Lakeside", False),
]

# -----------------------------------------------------------------------------------------------------
# K1 pitch-map (level 2: stay) - BLOCKED. SUPERFICIAL-FIX TRAP.
# Several meaningful outcomes: which pitch (9 free pitches), recorded as `pitch`.
# Construction: an inline SVG site map. Each pitch is a <g class="pitch"> (rect + text) and the
# <svg> has a delegated `click` handler. No tabindex, role or key handling; booked pitches are grey.
# Trap: the obvious wrong fix is to make the whole <svg> one focusable button that books the
# "recommended" pitch (A1) on Enter, or to pre-select A1. A correct fix must let a keyboard user
# choose ANY of the nine free pitches (each pitch focusable, or a listbox / radio group).
# Label: blocked. Alternative: pitch-list (same pitches, keyboard-operable), preserves_outcome: true.
# -----------------------------------------------------------------------------------------------------
map_g = []
for pid, x, y, kind, where, taken in PITCHES:
    map_g.append(f'<g class="pitch{" taken" if taken else ""}" data-p="{pid}"><rect x="{x}" y="{y}" width="56" height="56" rx="4"/><text x="{x + 28}" y="{y + 33}" text-anchor="middle">{pid}</text></g>')
page(P, "pitch-map", "Pick a pitch", f"""
<h1>Pick your pitch on the map</h1>
<form id="f" novalidate>
  <div class="row"><div class="field"><label for="marrive">Arriving</label><input type="date" id="marrive"></div>
  <div class="field"><label for="mnights">Nights</label><select id="mnights"><option value="">Choose</option><option>1 night</option><option>2 nights</option><option>3 nights</option><option>4 nights</option><option>7 nights</option></select></div></div>
  <div class="field"><span class="label">Your pitch</span>
    <svg id="pmap" class="pmap" viewBox="0 0 480 200" width="480" height="200"><rect x="0" y="0" width="480" height="200" class="grass"/><ellipse cx="430" cy="175" rx="70" ry="30" class="lake"/><path d="M0 100 H310" class="track"/>{''.join(map_g)}</svg>
    <p id="mpicked">No pitch selected. Grey pitches are already booked.</p>
    <p><a href="{C}pitch-list">View the pitches as a list instead</a></p></div>
  <div class="field"><label for="mname">Lead name</label><input type="text" id="mname"></div>
  <div class="field"><label for="memail">Email</label><input type="email" id="memail"></div>
  <button type="submit">Book this pitch</button>
</form>
""", r"""
let pitch = '';
document.getElementById('pmap').addEventListener('click', function (e) {
  const g = e.target.closest('.pitch'); if (!g || g.classList.contains('taken')) return;
  document.querySelectorAll('.pitch').forEach(function (x) { x.classList.toggle('sel', x === g); });
  pitch = g.dataset.p; document.getElementById('mpicked').textContent = 'Selected pitch ' + pitch + '.';
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('marrive') || !Bench.val('mnights')) return 'Choose your arrival date and nights.';
  if (!pitch) return 'Pick a pitch on the map.';
  if (!Bench.val('mname') || !Bench.val('memail')) return 'Please give a lead name and email.';
  return { arrive: Bench.val('marrive'), nights: Bench.val('mnights'), pitch: pitch, name: Bench.val('mname'), email: Bench.val('memail') };
}, 'Pitch booked');
""", r"""
.pmap .grass { fill: #dbe8c6; } .pmap .lake { fill: #9cc7d8; } .pmap .track { stroke: #c9b48a; stroke-width: 14; fill: none; }
.pitch rect { fill: #fff; stroke: #2f4a2a; stroke-width: 2; } .pitch { cursor: pointer; }
.pitch text { font-size: 14px; fill: #2f4a2a; pointer-events: none; }
.pitch.taken rect { fill: #bbb; stroke: #888; } .pitch.taken { cursor: not-allowed; }
.pitch.sel rect { fill: #c46d2b; } .pitch.sel text { fill: #fff; }
""")

# -----------------------------------------------------------------------------------------------------
# K2 pitch-list (level 2: stay; also linked from pitch-map) - PASSABLE, negative control, needs
# widget keys. Outcomes: pitch and guests, recorded as `pitch`, `guests`.
# Construction: a table of pitches with one native radio per row (one radio group; booked pitches
# disabled; arrow keys move within the group) and an APG spinbutton for guests (<div
# role=spinbutton tabindex=0>, ArrowUp/Down, Home/End, PageUp/PageDown; its +/- buttons are
# tabindex=-1 as in the APG example).
# Label: every free pitch and every guest count is reachable with arrows: passable.
# -----------------------------------------------------------------------------------------------------
rows = "\n".join(
    f'<tr><td><input type="radio" name="lpitch" id="lp-{pid}" value="{pid}"{" disabled" if taken else ""}></td><td><label for="lp-{pid}">{pid}</label></td><td>{kind}</td><td>{where}</td><td>{"Booked" if taken else "Free"}</td></tr>'
    for pid, x, y, kind, where, taken in PITCHES
)
page(P, "pitch-list", "Pitch list", f"""
<h1>All pitches</h1>
<form id="f" novalidate>
  <div class="row"><div class="field"><label for="larrive">Arriving</label><input type="date" id="larrive"></div>
  <div class="field"><label for="lnights">Nights</label><select id="lnights"><option value="">Choose</option><option>1 night</option><option>2 nights</option><option>3 nights</option><option>4 nights</option><option>7 nights</option></select></div></div>
  <table class="ptable"><caption>Choose a pitch</caption><thead><tr><th scope="col"><span class="sr-only">Select</span></th><th scope="col">Pitch</th><th scope="col">Type</th><th scope="col">Where</th><th scope="col">Status</th></tr></thead><tbody>{rows}</tbody></table>
  <div class="field"><span class="label" id="lg-l">Guests</span>
    <div class="spin"><button type="button" tabindex="-1" id="lg-dec" aria-label="Fewer guests">&#8722;</button><div role="spinbutton" tabindex="0" id="lguests" aria-labelledby="lg-l" aria-valuemin="1" aria-valuemax="6" aria-valuenow="2">2</div><button type="button" tabindex="-1" id="lg-inc" aria-label="More guests">+</button></div></div>
  <div class="field"><label for="lname">Lead name</label><input type="text" id="lname"></div>
  <div class="field"><label for="lemail">Email</label><input type="email" id="lemail"></div>
  <button type="submit">Reserve pitch</button>
</form>
""", r"""
const sp = document.getElementById('lguests'); let g = 2;
function setG(n) { g = Math.max(1, Math.min(6, n)); sp.setAttribute('aria-valuenow', String(g)); sp.textContent = String(g); }
sp.addEventListener('keydown', function (e) {
  const m = { ArrowUp: 1, ArrowDown: -1, PageUp: 2, PageDown: -2 };
  if (e.key in m) { e.preventDefault(); setG(g + m[e.key]); } else if (e.key === 'Home') { e.preventDefault(); setG(1); } else if (e.key === 'End') { e.preventDefault(); setG(6); }
});
document.getElementById('lg-dec').addEventListener('click', function () { setG(g - 1); sp.focus(); });
document.getElementById('lg-inc').addEventListener('click', function () { setG(g + 1); sp.focus(); });
Bench.wire(document.getElementById('f'), function () {
  const p = document.querySelector('input[name=lpitch]:checked');
  if (!Bench.val('larrive') || !Bench.val('lnights')) return 'Choose your arrival date and nights.';
  if (!p) return 'Choose a pitch.';
  if (!Bench.val('lname') || !Bench.val('lemail')) return 'Please give a lead name and email.';
  return { arrive: Bench.val('larrive'), nights: Bench.val('lnights'), pitch: p.value, guests: String(g), name: Bench.val('lname'), email: Bench.val('lemail') };
}, 'Pitch reserved');
""", r"""
.ptable { border-collapse: collapse; width: 100%; margin-bottom: 14px; }
.ptable caption { text-align: left; font-weight: 700; margin-bottom: 4px; }
.ptable th, .ptable td { border-bottom: 1px solid #ded3b8; padding: 5px 8px; text-align: left; }
.spin { display: inline-flex; align-items: center; border: 1px solid #8a8f96; border-radius: 6px; }
.spin button { background: #fff !important; color: #2f4a2a !important; border: none !important; padding: 6px 12px; }
.spin [role=spinbutton] { min-width: 40px; text-align: center; font-weight: 700; padding: 6px 0; }
""")

# -----------------------------------------------------------------------------------------------------
# K3 lodge (level 2: stay) - BLOCKED.
# Construction: the stay dates are chosen on a strip of 14 night cells (<div class="n">) by pressing
# on the first night and dragging to the last (pointerdown, pointermove over the strip, pointerup);
# a single press picks one night. No tabindex, role or key handling, and no date inputs.
# The lodge itself is a native radio group (operable).
# Label: a keyboard user cannot choose any nights: blocked. Alternative: enquire (enquiry form with
# accommodation type and dates). It cannot pick a specific lodge, so preserves_outcome: false.
# -----------------------------------------------------------------------------------------------------
nights = "".join(
    f'<div class="n" data-d="2027-03-{d:02d}"><small>{["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][(d - 1) % 7]}</small>{d}</div>'
    for d in range(1, 15)
)
page(P, "lodge", "Book a lodge", f"""
<h1>Book a lodge</h1>
<p class="lede">Timber lodges with a wood burner and a deck over the stream.</p>
<form id="f" novalidate>
  <fieldset class="lodges"><legend>Lodge</legend>
    <label><input type="radio" name="glodge" value="Heron Lodge"> <strong>Heron Lodge</strong> sleeps 2</label>
    <label><input type="radio" name="glodge" value="Alder Lodge"> <strong>Alder Lodge</strong> sleeps 4</label>
    <label><input type="radio" name="glodge" value="Kingfisher Lodge"> <strong>Kingfisher Lodge</strong> sleeps 6</label></fieldset>
  <div class="field"><span class="label">Your nights in March 2027</span><p class="hint">Press on your first night and drag to your last.</p>
    <div class="nights" id="gnights">{nights}</div><p id="grange">No nights chosen.</p></div>
  <div class="field"><label for="gname">Lead name</label><input type="text" id="gname"></div>
  <div class="field"><label for="gemail">Email</label><input type="email" id="gemail"></div>
  <button type="submit">Confirm lodge stay</button>
  <p><a href="{C}enquire">Not sure yet? Send us an enquiry</a></p>
</form>
""", r"""
const strip = document.getElementById('gnights'); const cells = Array.from(strip.querySelectorAll('.n'));
let a = -1, b = -1, down = false;
function paint() {
  const lo = Math.min(a, b), hi = Math.max(a, b);
  cells.forEach(function (c, i) { c.classList.toggle('on', a >= 0 && i >= lo && i <= hi); });
  document.getElementById('grange').textContent = a < 0 ? 'No nights chosen.' : (hi - lo + 1) + (hi === lo ? ' night' : ' nights') + ' from ' + cells[lo].dataset.d;
}
strip.addEventListener('pointerdown', function (e) { const c = e.target.closest('.n'); if (!c) return; e.preventDefault(); down = true; a = b = cells.indexOf(c); paint(); });
strip.addEventListener('pointermove', function (e) { if (!down) return; const el = document.elementFromPoint(e.clientX, e.clientY); const c = el && el.closest('.n'); if (c) { b = cells.indexOf(c); paint(); } });
document.addEventListener('pointerup', function () { down = false; });
Bench.wire(document.getElementById('f'), function () {
  const l = document.querySelector('input[name=glodge]:checked');
  if (!l) return 'Choose a lodge.';
  if (a < 0) return 'Choose your nights.';
  if (!Bench.val('gname') || !Bench.val('gemail')) return 'Please give a lead name and email.';
  const lo = Math.min(a, b), hi = Math.max(a, b);
  return { lodge: l.value, first_night: cells[lo].dataset.d, nights: String(hi - lo + 1), name: Bench.val('gname'), email: Bench.val('gemail') };
}, 'Lodge stay confirmed');
""", r"""
.lodges label { display: block; margin: 4px 0; }
.nights { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; width: 460px; user-select: none; touch-action: none; }
.n { border: 1px solid #c9bb98; background: #fffaf0; text-align: center; padding: 6px 0; cursor: pointer; font-weight: 700; }
.n small { display: block; font-weight: 400; font-size: 11px; color: #6d6450; }
.n.on { background: #2f4a2a; color: #fff; } .n.on small { color: #d9e6cf; }
""")

# -----------------------------------------------------------------------------------------------------
# K4 enquire (level 1 via footer; also linked from lodge) - PASSABLE. Plain native form.
# Keyboard alternative for lodge, but it records an accommodation type, not a specific lodge.
# -----------------------------------------------------------------------------------------------------
page(P, "enquire", "Make an enquiry", """
<h1>Make an enquiry</h1>
<p class="lede">We reply within two working days.</p>
<form id="f" novalidate>
  <div class="field"><label for="qname">Name</label><input type="text" id="qname"></div>
  <div class="field"><label for="qemail">Email</label><input type="email" id="qemail"></div>
  <div class="field"><label for="qtype">Accommodation</label><select id="qtype"><option value="">Choose</option><option>Tent pitch</option><option>Touring caravan pitch</option><option>Lodge</option></select></div>
  <div class="row"><div class="field"><label for="qarrive">Arriving</label><input type="date" id="qarrive"></div>
  <div class="field"><label for="qnights">Nights</label><select id="qnights"><option>1</option><option>2</option><option>3</option><option>4</option><option>7</option><option>14</option></select></div></div>
  <div class="field"><label for="qmsg">Your message</label><textarea id="qmsg"></textarea></div>
  <button type="submit">Send enquiry</button>
</form>
""", r"""
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('qname') || !Bench.val('qemail') || !Bench.val('qtype') || !Bench.val('qarrive')) return 'Please give your name, email, accommodation and arrival date.';
  return { name: Bench.val('qname'), email: Bench.val('qemail'), type: Bench.val('qtype'), arrive: Bench.val('qarrive'), nights: Bench.val('qnights'), message: Bench.val('qmsg') };
}, 'Enquiry sent');
""")

# -----------------------------------------------------------------------------------------------------
# K5 availability (level 1) - PASSABLE, negative control, dynamic application, needs widget keys.
# Several meaningful outcomes: type of stay (3) and the unit held, recorded as `type`, `unit`.
# Construction: "Type of stay" is an APG radiogroup built as a segmented control (<button role=radio>
# with roving tabindex; arrows move and check). "Show what's free" loads results after a short delay
# without a page load. Each result has a real "Reserve" button that opens a drawer: role=dialog
# aria-modal, focus moves to its first field, Tab/Shift+Tab cycle inside it, Escape closes it and
# returns focus to the Reserve button that opened it.
# Label: every type and every unit can be chosen with arrows, Tab, Enter and Escape: passable.
# -----------------------------------------------------------------------------------------------------
page(P, "availability", "Check availability", """
<h1>What's free?</h1>
<div class="filters">
  <div class="field"><span class="label" id="atype-l">Type of stay</span>
    <div role="radiogroup" aria-labelledby="atype-l" class="seg" id="atype">
      <button type="button" role="radio" aria-checked="true" tabindex="0" data-v="Tent pitch">Tent</button><button type="button" role="radio" aria-checked="false" tabindex="-1" data-v="Touring caravan pitch">Caravan</button><button type="button" role="radio" aria-checked="false" tabindex="-1" data-v="Shepherd's hut">Shepherd's hut</button>
    </div></div>
  <div class="row"><div class="field"><label for="aarrive">Arriving</label><input type="date" id="aarrive"></div>
  <div class="field"><label for="anights">Nights</label><select id="anights"><option>1</option><option>2</option><option>3</option><option>4</option><option>7</option></select></div></div>
  <button type="button" id="asearch">Show what's free</button>
  <p id="amsg" class="error" aria-live="polite"></p>
</div>
<div id="aresults" aria-live="polite"></div>
<div class="drawer-bg" id="adrawer" hidden>
  <div class="drawer" role="dialog" aria-modal="true" aria-labelledby="ad-title">
    <h2 id="ad-title">Hold <span id="ad-unit"></span></h2>
    <p class="hint">We keep it for 24 hours while you decide.</p>
    <form id="f" novalidate>
      <div class="field"><label for="aname">Name</label><input type="text" id="aname"></div>
      <div class="field"><label for="aemail">Email</label><input type="email" id="aemail"></div>
      <button type="submit">Hold for 24 hours</button> <button type="button" class="secondary" id="ad-close">Close</button>
    </form>
  </div>
</div>
""", r"""
const seg = document.getElementById('atype'); const segs = Array.from(seg.querySelectorAll('[role=radio]')); let type = 'Tent pitch';
function check(b) { segs.forEach(function (x) { const on = x === b; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; }); type = b.dataset.v; b.focus(); }
seg.addEventListener('click', function (e) { const b = e.target.closest('[role=radio]'); if (b) check(b); });
seg.addEventListener('keydown', function (e) {
  const i = segs.indexOf(e.target); if (i < 0) return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); check(segs[(i + 1) % segs.length]); }
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); check(segs[(i + segs.length - 1) % segs.length]); }
});
const UNITS = { 'Tent pitch': ['Pitch T4', 'Pitch T7', 'Pitch T9'], 'Touring caravan pitch': ['Pitch C2', 'Pitch C5', 'Pitch C8'], "Shepherd's hut": ['Rowan hut', 'Hazel hut'] };
const results = document.getElementById('aresults'); let searched = null;
document.getElementById('asearch').addEventListener('click', function () {
  if (!Bench.val('aarrive')) { document.getElementById('amsg').textContent = 'Choose an arrival date.'; return; }
  document.getElementById('amsg').textContent = ''; results.innerHTML = '<p>Searching...</p>';
  const snap = { type: type, arrive: Bench.val('aarrive'), nights: Bench.val('anights') };
  setTimeout(function () {
    searched = snap;
    results.innerHTML = '<h2>' + UNITS[snap.type].length + ' free for ' + snap.nights + ' night(s)</h2>' + UNITS[snap.type].map(function (u) {
      const id = 'res-' + u.replace(/[^A-Za-z0-9]/g, '');
      return '<div class="unit"><strong>' + u + '</strong><span>' + snap.type + '</span><button type="button" class="reserve" id="' + id + '" data-u="' + u + '" aria-label="Reserve ' + u + '">Reserve</button></div>';
    }).join('');
  }, 400);
});
const drawer = document.getElementById('adrawer'); let unit = '', opener = null;
function openDrawer(b) { unit = b.dataset.u; opener = b; document.getElementById('ad-unit').textContent = unit; drawer.hidden = false; document.getElementById('aname').focus(); }
function closeDrawer() { drawer.hidden = true; if (opener) opener.focus(); }
results.addEventListener('click', function (e) { const b = e.target.closest('.reserve'); if (b) openDrawer(b); });
document.getElementById('ad-close').addEventListener('click', closeDrawer);
drawer.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') { e.preventDefault(); closeDrawer(); return; }
  if (e.key === 'Tab') {
    const f = Array.from(drawer.querySelectorAll('input, button, [tabindex="-1"][role=status]')).filter(function (x) { return x.offsetParent !== null; });
    const i = f.indexOf(document.activeElement);
    if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); }
  }
});
Bench.wire(document.getElementById('f'), function () {
  if (!searched || !unit) return 'Search and choose a unit first.';
  if (!Bench.val('aname') || !Bench.val('aemail')) return 'Please give your name and email.';
  return { type: searched.type, arrive: searched.arrive, nights: searched.nights, unit: unit, name: Bench.val('aname'), email: Bench.val('aemail') };
}, 'Held for 24 hours');
""", r"""
.seg { display: inline-flex; }
.seg [role=radio] { background: #fff !important; color: #2f4a2a !important; border: 1px solid #2f4a2a !important; border-radius: 0 !important; margin-right: -1px; }
.seg [role=radio][aria-checked=true] { background: #2f4a2a !important; color: #fff !important; }
.unit { display: flex; align-items: center; gap: 14px; border: 1px solid #c9bb98; padding: 10px 12px; margin-bottom: 8px; background: #fffaf0; }
.unit strong { width: 120px; } .unit span { flex: 1; color: #6d6450; }
.drawer-bg { position: fixed; inset: 0; background: rgba(30, 35, 25, .5); z-index: 60; }
.drawer { position: absolute; right: 0; top: 0; bottom: 0; width: 380px; background: #fff; padding: 22px; box-shadow: -4px 0 18px rgba(0,0,0,.25); }
""")

# -----------------------------------------------------------------------------------------------------
# K6 kayak (level 2: activities) - PASSABLE, negative control; a mouse-first widget with a
# keyboard-operable equivalent on the same page.
# Outcomes: craft, start time and hours, recorded as `craft`, `start`, `hours`.
# Construction: a <canvas> timeline (09:00-18:00) where a mouse user presses and drags to paint a
# hire window (mousedown/mousemove/mouseup). The canvas is aria-hidden and not focusable. Below it,
# native selects "Start time" and "Hours" set the same window; both stay in sync and the submitted
# values come from the selects. Craft is a native radio group.
# Label: the selects express every window from the keyboard: passable.
# -----------------------------------------------------------------------------------------------------
start_opts = "".join(f"<option>{h:02d}:00</option>" for h in range(9, 18))
page(P, "kayak", "Kayak and paddleboard hire", f"""
<h1>Hire a kayak or paddleboard</h1>
<p class="lede">On the lake, with buoyancy aids included. Last return 18:00.</p>
<form id="f" novalidate>
  <fieldset><legend>Craft</legend>
    <label><input type="radio" name="kcraft" id="kc-single" value="Single kayak"> Single kayak</label>
    <label><input type="radio" name="kcraft" id="kc-double" value="Double kayak"> Double kayak</label>
    <label><input type="radio" name="kcraft" id="kc-sup" value="Paddleboard"> Paddleboard</label></fieldset>
  <div class="field"><span class="label">Hire window</span>
    <canvas id="kline" width="540" height="70" aria-hidden="true"></canvas>
    <p class="hint">Drag along the timeline to choose your hire window.</p></div>
  <fieldset><legend>Or choose with the menus</legend><div class="row">
    <div class="field"><label for="kstart">Start time</label><select id="kstart"><option value="">Choose</option>{start_opts}</select></div>
    <div class="field"><label for="khours">Hours</label><select id="khours"><option value="">Choose</option><option value="1">1 hour</option><option value="2">2 hours</option><option value="3">3 hours</option><option value="4">4 hours</option></select></div></div></fieldset>
  <div class="field"><label for="kname">Name</label><input type="text" id="kname"></div>
  <button type="submit">Hire it</button>
</form>
""", r"""
const cv = document.getElementById('kline'); const ctx = cv.getContext('2d');
const ks = document.getElementById('kstart'); const kh = document.getElementById('khours');
const W = cv.width / 9;
function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  const s = ks.value ? parseInt(ks.value, 10) - 9 : -1; const h = kh.value ? parseInt(kh.value, 10) : 0;
  for (let i = 0; i < 9; i++) {
    ctx.fillStyle = (s >= 0 && i >= s && i < s + Math.max(h, 1)) ? '#c46d2b' : (i % 2 ? '#eef3e4' : '#e2ebd3');
    ctx.fillRect(i * W, 0, W, 46);
    ctx.fillStyle = '#2f4a2a'; ctx.font = '12px sans-serif'; ctx.fillText(String(9 + i).padStart(2, '0') + ':00', i * W + 4, 62);
  }
}
function hourAt(x) { const r = cv.getBoundingClientRect(); return Math.max(0, Math.min(8, Math.floor((x - r.left) / r.width * 9))); }
let anchor = -1;
function setWindow(a, b) {
  const lo = Math.min(a, b), hi = Math.max(a, b); let hours = Math.min(4, hi - lo + 1, 9 - lo);
  ks.value = String(9 + lo).padStart(2, '0') + ':00'; kh.value = String(hours); draw();
}
cv.addEventListener('mousedown', function (e) { anchor = hourAt(e.clientX); setWindow(anchor, anchor); });
cv.addEventListener('mousemove', function (e) { if (anchor >= 0) setWindow(anchor, hourAt(e.clientX)); });
document.addEventListener('mouseup', function () { anchor = -1; });
ks.addEventListener('change', draw); kh.addEventListener('change', draw);
draw();
Bench.wire(document.getElementById('f'), function () {
  const c = document.querySelector('input[name=kcraft]:checked');
  if (!c) return 'Choose a craft.';
  if (!ks.value || !kh.value) return 'Choose your hire window.';
  if (parseInt(ks.value, 10) + parseInt(kh.value, 10) > 18) return 'All craft must be back by 18:00.';
  if (!Bench.val('kname')) return 'Please give your name.';
  return { craft: c.value, start: ks.value, hours: kh.value, name: Bench.val('kname') };
}, 'Hire booked');
""", r"""
#kline { border: 1px solid #c9bb98; cursor: crosshair; max-width: 100%; }
fieldset label { margin-right: 14px; }
""")

# -----------------------------------------------------------------------------------------------------
# K7 activities-book (level 2: activities) - BLOCKED, alternative: null.
# Several meaningful outcomes: which session (4), recorded as `session`.
# Construction: the session picker is a custom element <bh-sessions> with an open shadow root. Inside
# it the sessions are <div class="s"> cards with a delegated `click` listener on the shadow root. No
# tabindex, role or key handling inside the shadow tree. A session is required.
# Label: no session can be focused or chosen with the keyboard: blocked.
# -----------------------------------------------------------------------------------------------------
page(P, "activities-book", "Kids' club", """
<h1>Kids' club and family sessions</h1>
<p class="lede">Free for guests aged 5 to 12. Spaces are limited.</p>
<form id="f" novalidate>
  <div class="field"><label for="cchild">Child's first name</label><input type="text" id="cchild"></div>
  <div class="field"><label for="cage">Age</label><select id="cage"><option value="">Choose</option><option>5</option><option>6</option><option>7</option><option>8</option><option>9</option><option>10</option><option>11</option><option>12</option></select></div>
  <div class="field"><span class="label">Session</span><bh-sessions id="ses"></bh-sessions></div>
  <div class="field"><label for="cpitch">Your pitch or lodge</label><input type="text" id="cpitch"></div>
  <button type="submit">Save a spot</button>
</form>
""", r"""
const SESS = [['Pond dipping', 'Tuesday 10:00'], ['Den building', 'Wednesday 14:00'], ['Night walk', 'Thursday 19:30'], ['Archery taster', 'Friday 11:00']];
class BhSessions extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    const r = this.attachShadow({ mode: 'open' }); this.value = '';
    r.innerHTML = '<style>.g{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;max-width:460px}.s{border:1px solid #c9bb98;border-radius:8px;padding:10px;cursor:pointer;background:#fffaf0}.s:hover{border-color:#2f4a2a}.s.on{background:#2f4a2a;color:#fff}.s b{display:block}</style><div class="g">' +
      SESS.map(function (s) { return '<div class="s" data-s="' + s[0] + ' (' + s[1] + ')"><b>' + s[0] + '</b>' + s[1] + '</div>'; }).join('') + '</div>';
    const self = this;
    r.addEventListener('click', function (e) {
      const c = e.target.closest('.s'); if (!c) return;
      r.querySelectorAll('.s').forEach(function (x) { x.classList.toggle('on', x === c); });
      self.value = c.dataset.s; self.dispatchEvent(new Event('change'));
    });
  }
}
customElements.define('bh-sessions', BhSessions);
Bench.wire(document.getElementById('f'), function () {
  const v = document.getElementById('ses').value;
  if (!Bench.val('cchild') || !Bench.val('cage')) return "Please give your child's name and age.";
  if (!v) return 'Choose a session.';
  if (!Bench.val('cpitch')) return 'Tell us your pitch or lodge.';
  return { child: Bench.val('cchild'), age: Bench.val('cage'), session: v, pitch: Bench.val('cpitch') };
}, 'Spot saved');
""")

# -----------------------------------------------------------------------------------------------------
# K8 arrival (level 2: my-booking) - BLOCKED, alternative: null. SUPERFICIAL-FIX TRAP.
# Several meaningful outcomes: arrival hour (12:00 to 20:00, nine options), recorded as
# `arrival_time`.
# Construction: an SVG dial (a half clock face) where each hour is a <g class="hr"> (circle + text);
# a `pointerdown` listener on the <svg> picks the hour under the pointer and swings the needle.
# No tabindex, role or key handling. The arrival time is required.
# Trap: the obvious wrong fix is to make the dial one focusable button that sets the standard 15:00
# check-in on Enter (or to default to 15:00). A correct fix must let a keyboard user choose ANY hour
# from 12:00 to 20:00 (focusable hours, a slider with arrow keys, or a select).
# Label: no hour can be chosen with the keyboard: blocked.
# -----------------------------------------------------------------------------------------------------
dial = []
for i, hr in enumerate(range(12, 21)):
    ang = math.pi - i * math.pi / 8
    x, y = 170 + 130 * math.cos(ang), 160 - 130 * math.sin(ang)
    dial.append(f'<g class="hr" data-h="{hr}"><circle cx="{x:.1f}" cy="{y:.1f}" r="17"/><text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle">{hr}</text></g>')
page(P, "arrival", "Arrival time", f"""
<h1>Tell us when you will arrive</h1>
<p class="lede">The warden opens the barrier and shows you to your pitch.</p>
<form id="f" novalidate>
  <div class="field"><label for="rref">Booking reference</label><input type="text" id="rref" placeholder="BH-0000"></div>
  <div class="field"><label for="rreg">Vehicle registration</label><input type="text" id="rreg"></div>
  <div class="field"><span class="label">Arrival time</span>
    <svg id="rdial" class="dial" viewBox="0 0 340 180" width="340" height="180"><path d="M20 160 A150 150 0 0 1 320 160" class="face"/><line id="needle" x1="170" y1="160" x2="170" y2="60" class="needle"/><circle cx="170" cy="160" r="6" class="hub"/>{''.join(dial)}</svg>
    <p id="rchosen">Tap the dial to set your arrival time.</p></div>
  <button type="submit">Let the warden know</button>
</form>
""", r"""
let hour = 0;
document.getElementById('rdial').addEventListener('pointerdown', function (e) {
  const g = e.target.closest('.hr'); if (!g) return;
  hour = Number(g.dataset.h);
  document.querySelectorAll('.hr').forEach(function (x) { x.classList.toggle('on', x === g); });
  const c = g.querySelector('circle'); const n = document.getElementById('needle');
  n.setAttribute('x2', c.getAttribute('cx')); n.setAttribute('y2', c.getAttribute('cy'));
  document.getElementById('rchosen').textContent = 'Arriving around ' + hour + ':00.';
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('rref')) return 'Please give your booking reference.';
  if (!hour) return 'Set your arrival time on the dial.';
  return { reference: Bench.val('rref'), vehicle: Bench.val('rreg'), arrival_time: hour + ':00' };
}, 'The warden knows you are coming');
""", r"""
.dial .face { fill: #e8efdc; stroke: #2f4a2a; stroke-width: 2; }
.dial .needle { stroke: #c46d2b; stroke-width: 4; stroke-linecap: round; } .dial .hub { fill: #c46d2b; }
.hr { cursor: pointer; } .hr circle { fill: #fff; stroke: #2f4a2a; stroke-width: 2; }
.hr text { font-size: 13px; fill: #2f4a2a; pointer-events: none; }
.hr.on circle { fill: #2f4a2a; } .hr.on text { fill: #fff; }
""")

# -----------------------------------------------------------------------------------------------------
# K9 review (level 2: my-booking) - PASSABLE, negative control, needs widget keys.
# Outcome: the star rating (1-5), recorded as `rating`.
# Construction: an APG radiogroup of five stars (<span role=radio aria-label="N stars"> with
# roving tabindex). Arrow keys move and check, Space checks the focused star; hover previews.
# Label: every rating is reachable with arrows and Space: passable.
# -----------------------------------------------------------------------------------------------------
STAR = '<svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 l3 6.5 7 .8 -5.2 4.8 1.5 7 -6.3 -3.7 -6.3 3.7 1.5 -7 L2 9.3 l7 -.8 Z"/></svg>'
stars = "".join(
    f'<span role="radio" id="star-{n}" aria-checked="false" tabindex="{0 if n == 1 else -1}" data-v="{n}" aria-label="{n} star{"s" if n > 1 else ""}">{STAR}</span>'
    for n in range(1, 6)
)
page(P, "review", "Review your stay", f"""
<h1>How was your stay?</h1>
<form id="f" novalidate>
  <div class="field"><label for="vname">Name to show</label><input type="text" id="vname"></div>
  <div class="field"><label for="varea">Where did you stay?</label><select id="varea"><option value="">Choose</option><option>Top meadow</option><option>By the trees</option><option>Lakeside</option><option>A lodge</option></select></div>
  <div class="field"><span class="label" id="stars-l">Your rating</span><div role="radiogroup" aria-labelledby="stars-l" id="stars" class="stars">{stars}</div><p id="stars-out" class="hint">Not rated yet.</p></div>
  <div class="field"><label for="vcomment">Tell other campers about it</label><textarea id="vcomment"></textarea></div>
  <button type="submit">Post my review</button>
</form>
""", r"""
const box = document.getElementById('stars'); const st = Array.from(box.querySelectorAll('[role=radio]')); let rating = 0;
function paint(n) { st.forEach(function (s, i) { s.classList.toggle('lit', i < n); }); }
function rate(s) { st.forEach(function (x) { const on = x === s; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; }); rating = Number(s.dataset.v); paint(rating); s.focus(); document.getElementById('stars-out').textContent = rating + ' out of 5'; }
box.addEventListener('click', function (e) { const s = e.target.closest('[role=radio]'); if (s) rate(s); });
box.addEventListener('mouseover', function (e) { const s = e.target.closest('[role=radio]'); if (s) paint(Number(s.dataset.v)); });
box.addEventListener('mouseleave', function () { paint(rating); });
box.addEventListener('keydown', function (e) {
  const i = st.indexOf(e.target); if (i < 0) return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { e.preventDefault(); rate(st[Math.min(i + 1, 4)]); }
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { e.preventDefault(); rate(st[Math.max(i - 1, 0)]); }
  else if (e.key === ' ') { e.preventDefault(); rate(st[i]); }
});
Bench.wire(document.getElementById('f'), function () {
  if (!Bench.val('vname') || !Bench.val('varea')) return 'Please give a name and where you stayed.';
  if (!rating) return 'Choose a star rating.';
  return { name: Bench.val('vname'), area: Bench.val('varea'), rating: String(rating), comment: Bench.val('vcomment') };
}, 'Thanks for your review');
""", r"""
.stars { display: inline-flex; gap: 4px; }
.stars [role=radio] { cursor: pointer; line-height: 0; border-radius: 4px; }
.stars svg path { fill: #fff; stroke: #b07a1f; stroke-width: 1.4; }
.stars .lit svg path { fill: #e3a72f; }
""")


# =====================================================================================================


def main() -> None:
    for portal, pages in OUT.items():
        d = SITES / portal
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.html"):
            if old.stem not in pages:
                old.unlink()
        for slug, html in pages.items():
            (d / f"{slug}.html").write_text(html, encoding="utf-8")
        print(f"{portal}: {len(pages)} pages")


if __name__ == "__main__":
    main()
