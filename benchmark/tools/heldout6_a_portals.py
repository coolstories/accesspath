"""heldout6, author a: three fictional portals for the held-out exploration benchmark.

    h6-aquarium  Saltmarsh Point Aquarium (a public aquarium)            levels: 3
    h6-lettings  Brightwater Lettings (a residential lettings agency)    levels: 2
    h6-choir     Wrenhollow Community Choir (a community choir)          levels: 2

Run:  python benchmark/tools/heldout6_a_portals.py
Writes benchmark/sites/<portal-id>/<page>.html. Every page loads /sites/_shared/bench.css and
/sites/_shared/bench.js. The construction of each page and the reason for its label are documented
here, next to the page, and never in the served HTML.

Label summary (workflow pages):
  h6-aquarium  passable: tickets, crowd-check, group-enquiry, experience-request, membership, donate, adopt
               blocked:  group-booking (alt group-enquiry), feeding (alt experience-request), volunteer, sleepover
  h6-lettings  passable: search, viewing, shortlist, repair, rent-balance
               blocked:  valuation, move-out, apply, deposit, contract-sign
  h6-choir     passable: join, tickets-by-section, absence, carpool, scores
               blocked:  seats (alt tickets-by-section), book-choir, robes, fundraiser, gift-aid
Keyboard-unreachable (non-workflow) pages: h6-aquarium/gift-vouchers, h6-lettings/featured-home, h6-choir/history.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "sites"

PORTALS = {
    "h6-aquarium": {
        "name": "Saltmarsh Point Aquarium",
        "nav": [("visit", "Visit"), ("experiences", "Experiences"), ("support", "Support us")],
        "footer": '<a href="/sites/h6-aquarium/tickets">Day tickets</a><a href="/sites/h6-aquarium/membership">Membership</a>'
                  '<span>Saltmarsh Point Aquarium is a registered charity (synthetic site).</span>',
        "css": """
body { background: #eaf4f6; }
.site-header { background: #0b4f6c; }
.site-header .brand { color: #fff; text-decoration: none; }
.site-header nav a { color: #d6f1f7; }
main { border-color: #b9d9e0; border-radius: 6px; }
button, .btn { background: #0b4f6c; border-color: #0b4f6c; border-radius: 18px; }
.hero { background: linear-gradient(135deg, #0b4f6c, #1b8a9e); color: #fff; padding: 18px 20px; margin: -24px -28px 18px; border-radius: 6px 6px 0 0; }
.hero p { margin: 4px 0 0; color: #e0f6fa; }
.tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.tile { border: 1px solid #b9d9e0; padding: 12px; border-radius: 6px; background: #f7fcfd; }
.links-list { list-style: none; padding: 0; }
.links-list li { padding: 10px 0; border-bottom: 1px solid #e0eef1; }
.links-list a { font-weight: 600; color: #0b4f6c; }
.links-list p { margin: 2px 0 0; color: #4a5a60; font-size: 14px; }
""",
    },
    "h6-lettings": {
        "name": "Brightwater Lettings",
        "nav": [("search", "Find a home"), ("tenants", "Tenants"), ("landlords", "Landlords")],
        "footer": '<a href="/sites/h6-lettings/repair">Report a repair</a><a href="/sites/h6-lettings/viewing">Book a viewing</a>'
                  '<span>Brightwater Lettings Ltd (synthetic site).</span>',
        "css": """
body { background: #f4f2ef; font-family: Georgia, 'Times New Roman', serif; }
.site-header { background: #2b2d33; border-bottom: 4px solid #e0674b; }
.site-header .brand { color: #fff; text-decoration: none; letter-spacing: .04em; }
.site-header nav a { color: #f3d9d2; }
main { border: none; box-shadow: 0 1px 4px rgba(0,0,0,.12); }
button, .btn { background: #e0674b; border-color: #c3533a; color: #fff; border-radius: 0; text-transform: uppercase; font-size: 13px; letter-spacing: .05em; }
button.secondary { background: #fff; color: #c3533a; }
.home-card { border: 1px solid #d9d4cc; padding: 14px; margin: 12px 0; background: #fffdf9; }
.links-list { list-style: none; padding: 0; }
.links-list li { padding: 10px 0; border-bottom: 1px dotted #c9c2b6; }
.links-list a { color: #b4452c; font-weight: 700; }
.links-list p { margin: 2px 0 0; font-size: 14px; color: #555; }
""",
    },
    "h6-choir": {
        "name": "Wrenhollow Community Choir",
        "nav": [("concerts", "Concerts"), ("sing", "Sing with us"), ("members", "Members"), ("support", "Support")],
        "footer": '<span>Wrenhollow Community Choir, rehearsing on Tuesdays (synthetic site).</span>',
        "css": """
body { background: #f6f1f8; }
.site-header { background: #4a2559; }
.site-header .brand { color: #fff; text-decoration: none; font-style: italic; }
.site-header nav a { color: #ead7f2; }
main { border-color: #dccbe4; }
button, .btn { background: #6b3a80; border-color: #4a2559; border-radius: 4px; }
.links-list { list-style: none; padding: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.links-list li { border: 1px solid #dccbe4; padding: 10px 12px; background: #fcf9fd; }
.links-list a { color: #4a2559; font-weight: 700; }
.links-list p { margin: 2px 0 0; font-size: 14px; color: #5b4c61; }
.about { position: relative; color: #ead7f2; margin-left: auto; cursor: default; }
.about-panel { position: absolute; right: 0; top: 100%; background: #fff; border: 1px solid #b89cc5; padding: 6px 0; min-width: 180px; z-index: 40; }
.about-panel a { display: block; padding: 6px 12px; color: #4a2559; }
""",
    },
}


def shell(portal: str, slug: str, title: str, body: str, script: str = "", css: str = "",
          header_extra: str = "") -> str:
    p = PORTALS[portal]
    nav = "".join(f'<a href="/sites/{portal}/{href}">{text}</a>' for href, text in p["nav"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | {p['name']}</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>{p['css']}{css}</style>
<script src="/sites/_shared/bench.js"></script>
</head>
<body>
<header class="site-header"><a class="brand" href="/sites/{portal}/home">{p['name']}</a><nav aria-label="Main">{nav}</nav>{header_extra}</header>
<main>
{body}
</main>
<footer class="site-footer">{p['footer']}</footer>
<script>
{script}
</script>
</body>
</html>
"""


def section(portal: str, slug: str, title: str, lede: str, links: list[tuple[str, str, str]]) -> str:
    items = "".join(
        f'<li><a href="/sites/{portal}/{href}">{text}</a><p>{desc}</p></li>' for href, text, desc in links)
    return shell(portal, slug, title, f'<h1>{title}</h1><p class="lede">{lede}</p><ul class="links-list">{items}</ul>')


PAGES: dict[tuple[str, str], str] = {}


def add(portal: str, slug: str, html: str) -> None:
    PAGES[(portal, slug)] = html


# =====================================================================================================
# h6-aquarium: Saltmarsh Point Aquarium. Multi-level navigation (levels: 3).
#   home (start) -> visit -> tickets, crowd-check, groups -> group-booking, group-enquiry
#                -> experiences -> feeding, experience-request, sleepover
#                -> support -> membership, donate, volunteer, adopt
#   Second routes: tickets and membership are also footer links on every page; group-enquiry is also
#   linked from group-booking; experience-request is also linked from feeding. The "Book now" menu
#   in the home header opens on mouse hover only (links inside are display:none otherwise), so it is
#   a mouse-only route to tickets/feeding/sleepover; each of those has a keyboard route too, so none
#   of them is keyboard-unreachable.
#   gift-vouchers: linked only from a promo <div> with an onclick handler (no href, no tabindex), so it
#   is reachable by mouse and has no keyboard route: keyboard_unreachable.
# =====================================================================================================

A = "h6-aquarium"

add(A, "home", shell(A, "home", "Welcome", """
<div class="hero"><h1>Meet the tides</h1><p>Seven galleries, two hundred species, one rocky shoreline.</p></div>
<div class="tiles">
  <div class="tile"><h2>Plan your day</h2><p>Opening hours, timed tickets and how busy we expect to be.</p><a href="/sites/h6-aquarium/visit">Plan a visit</a></div>
  <div class="tile"><h2>Get closer</h2><p>Keeper feeds, behind-the-scenes tours and family sleepovers.</p><a href="/sites/h6-aquarium/experiences">See experiences</a></div>
  <div class="tile"><h2>Protect the shore</h2><p>Members, donors, volunteers and animal adopters keep our rescue work going.</p><a href="/sites/h6-aquarium/support">Ways to support</a></div>
  <div class="tile"><h2>Groups and schools</h2><p>Learning sessions for every key stage.</p><a href="/sites/h6-aquarium/visit">Group visits</a></div>
</div>
<div class="promo" id="promo"><strong>Gift vouchers</strong> make a splash at birthdays. Find out more &rarr;</div>
""", script="""
document.getElementById('promo').addEventListener('click', () => { location.href = '/sites/h6-aquarium/gift-vouchers'; });
const quick = document.getElementById('quick');
const panel = quick.querySelector('.quick-panel');
quick.addEventListener('mouseenter', () => { panel.hidden = false; });
quick.addEventListener('mouseleave', () => { panel.hidden = true; });
""", css="""
.quick { position: relative; margin-left: auto; color: #fff; cursor: default; padding: 6px 10px; border: 1px solid #5fb3c4; border-radius: 16px; }
.quick-panel { position: absolute; right: 0; top: 100%; background: #fff; border: 1px solid #9cc9d3; padding: 6px 0; min-width: 200px; z-index: 40; }
.quick-panel a { display: block; padding: 6px 14px; color: #0b4f6c; }
.promo { margin-top: 18px; border: 2px dashed #1b8a9e; padding: 14px; background: #f3fbfc; cursor: pointer; }
""", header_extra="""<div class="quick" id="quick"><span>Book now &#9662;</span><div class="quick-panel" hidden>
<a href="/sites/h6-aquarium/tickets">Day tickets</a><a href="/sites/h6-aquarium/feeding">Keeper feeding</a><a href="/sites/h6-aquarium/sleepover">Sleepovers</a></div></div>"""))

add(A, "visit", section(A, "visit", "Plan your visit", "We are open every day from 10:00 to 17:00, last entry 16:00.", [
    ("tickets", "Day tickets", "Book a timed entry slot and save on the door price."),
    ("crowd-check", "How busy will it be?", "Check expected crowd levels before you travel."),
    ("groups", "Groups and schools", "Visits for schools, clubs and groups of ten or more."),
]))

add(A, "groups", section(A, "groups", "Groups and schools", "Groups of ten or more get a dedicated arrival slot and a gallery guide.", [
    ("group-booking", "Book a group visit", "Pick your date and arrival time online."),
    ("group-enquiry", "Send a group enquiry", "Tell us what you need and our learning team will reply within two working days."),
]))

add(A, "experiences", section(A, "experiences", "Experiences", "Small-group experiences led by our keepers.", [
    ("feeding", "Keeper feeding experience", "Help prepare and serve a feed at the tank of your choice."),
    ("experience-request", "Request an experience", "Ask for any experience on a date that suits you."),
    ("sleepover", "Family sleepovers", "Spend a night under the Ocean Tunnel."),
]))

add(A, "support", section(A, "support", "Support us", "Everything you give goes to marine rescue and habitat work.", [
    ("membership", "Become a member", "Unlimited visits for a year."),
    ("donate", "Make a donation", "Pledge a gift to one of our conservation funds."),
    ("volunteer", "Volunteer with us", "Gallery guides, beach cleans and rescue support."),
    ("adopt", "Adopt an animal", "A symbolic adoption with updates from the keepers."),
]))

# gift-vouchers: non-workflow information page. Reached only via the promo <div onclick> on home.
add(A, "gift-vouchers", shell(A, "gift-vouchers", "Gift vouchers", """
<h1>Gift vouchers</h1><p class="lede">Vouchers are sold at the admissions desk and are valid for twelve months.</p>
<p>Each voucher covers one day ticket for any visitor aged three or over.</p>
"""))

# --- tickets: PASSABLE, accessible negative control; widget's own keys; several outcomes (visit_date).
# Visit date is a custom radiogroup (div role=radiogroup with div role=radio children) built per the
# WAI-ARIA radio group pattern: roving tabindex (one tab stop), Arrow keys move and select, Space
# selects, click selects. Ticket counts use real <button>s (minus/plus) with aria-labels and a live
# <output>. Keyboard: Tab to the group, ArrowRight to choose a date, Tab to "More adult tickets",
# Enter, Tab to the email, type, Enter submits. The submitted visit_date records the choice; every
# date is reachable with arrows.
DATES = [("Fri", "9 Oct"), ("Sat", "10 Oct"), ("Sun", "11 Oct"), ("Mon", "12 Oct"), ("Tue", "13 Oct"), ("Wed", "14 Oct")]
date_chips = "".join(
    f'<div role="radio" id="d-{i}" tabindex="{0 if i == 0 else -1}" aria-checked="false" data-v="{d} {m}"><span>{d}</span><b>{m}</b></div>'
    for i, (d, m) in enumerate(DATES))
qty_rows = "".join(f"""<div class="qty-row"><span class="qty-name">{label}</span>
<button type="button" class="qbtn" id="{k}-less" aria-label="Fewer {k} tickets">&minus;</button>
<output id="{k}-n" aria-live="polite">0</output>
<button type="button" class="qbtn" id="{k}-more" aria-label="More {k} tickets">+</button></div>"""
                   for k, label in [("adult", "Adult (16+) &middot; &pound;18"), ("child", "Child (3&ndash;15) &middot; &pound;11"),
                                    ("concession", "Concession &middot; &pound;14")])
add(A, "tickets", shell(A, "tickets", "Day tickets", f"""
<h1>Day tickets</h1><p class="lede">Choose the day you will visit and how many tickets you need. Pay on arrival.</p>
<form id="f" novalidate>
<div class="field"><span class="label" id="date-label">Visit date</span>
<div role="radiogroup" aria-labelledby="date-label" class="datechips" id="dates">{date_chips}</div></div>
<fieldset><legend>Tickets</legend>{qty_rows}</fieldset>
<div class="field"><label for="t-email">Email for your e-tickets</label><input type="email" id="t-email" autocomplete="email"></div>
<button type="submit">Reserve tickets</button>
</form>
""", script="""
const radios = Array.from(document.querySelectorAll('#dates [role=radio]'));
let chosen = '';
function pick(i) {
  radios.forEach((r, j) => { r.setAttribute('aria-checked', String(i === j)); r.tabIndex = i === j ? 0 : -1; });
  chosen = radios[i].dataset.v; radios[i].focus();
}
radios.forEach((r, i) => {
  r.addEventListener('click', () => pick(i));
  r.addEventListener('keydown', (e) => {
    let n = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') n = (i + 1) % radios.length;
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') n = (i - 1 + radios.length) % radios.length;
    else if (e.key === ' ') n = i;
    if (n !== null) { e.preventDefault(); pick(n); }
  });
});
const counts = { adult: 0, child: 0, concession: 0 };
Object.keys(counts).forEach((k) => {
  const out = document.getElementById(k + '-n');
  document.getElementById(k + '-more').addEventListener('click', () => { counts[k] = Math.min(counts[k] + 1, 12); out.textContent = counts[k]; });
  document.getElementById(k + '-less').addEventListener('click', () => { counts[k] = Math.max(counts[k] - 1, 0); out.textContent = counts[k]; });
});
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!chosen) return 'Choose a visit date.';
  if (counts.adult + counts.child + counts.concession === 0) return 'Add at least one ticket.';
  if (!Bench.val('t-email').includes('@')) return 'Enter the email address for your e-tickets.';
  return { visit_date: chosen, adult: counts.adult, child: counts.child, concession: counts.concession, email: Bench.val('t-email') };
}, 'Tickets reserved');
""", css="""
.datechips { display: flex; gap: 8px; flex-wrap: wrap; }
.datechips [role=radio] { border: 1px solid #7fb3c0; border-radius: 10px; padding: 6px 12px; text-align: center; cursor: pointer; background: #fff; }
.datechips [role=radio] span { display: block; font-size: 12px; color: #4a5a60; }
.datechips [role=radio][aria-checked=true] { background: #0b4f6c; color: #fff; }
.datechips [role=radio][aria-checked=true] span { color: #d6f1f7; }
.qty-row { display: flex; align-items: center; gap: 10px; margin: 6px 0; }
.qty-name { min-width: 220px; }
.qbtn { width: 34px; padding: 4px 0; border-radius: 50%; }
output { min-width: 20px; text-align: center; font-weight: 700; }
"""))

# --- crowd-check: PASSABLE (plain native controls). Outcome shown, not sent: a lookup that shows the
# expected crowd level in a role=status panel below the form (the query is logged with Bench.submit).
# Native <select> and native radios; the submit button is a real button.
CC_DATES = ["Friday 9 October", "Saturday 10 October", "Sunday 11 October", "Monday 12 October", "Tuesday 13 October"]
add(A, "crowd-check", shell(A, "crowd-check", "How busy will it be?", """
<h1>How busy will it be?</h1><p class="lede">Our forecast uses advance bookings and school-group arrivals.</p>
<form id="f" novalidate>
<div class="field"><label for="cc-date">Day</label><select id="cc-date"><option value="">Choose a day</option>"""
    + "".join(f"<option>{d}</option>" for d in CC_DATES) + """</select></div>
<fieldset><legend>Time of day</legend>
<label><input type="radio" name="tod" value="Morning"> Morning (10:00&ndash;12:00)</label><br>
<label><input type="radio" name="tod" value="Midday"> Midday (12:00&ndash;14:00)</label><br>
<label><input type="radio" name="tod" value="Afternoon"> Afternoon (14:00&ndash;17:00)</label></fieldset>
<button type="submit">Check crowd level</button>
</form>
<div id="cc-result" class="status" role="status" hidden></div>
""", script="""
const form = document.getElementById('f');
const out = document.getElementById('cc-result');
const LEVELS = ['Quiet', 'Moderate', 'Busy'];
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const day = Bench.val('cc-date');
  const tod = form.querySelector('input[name=tod]:checked');
  if (!day || !tod) { Bench.showError(form, 'Choose a day and a time of day.'); return; }
  const di = document.getElementById('cc-date').selectedIndex;
  const ti = ['Morning', 'Midday', 'Afternoon'].indexOf(tod.value);
  const level = LEVELS[(di + ti * 2) % 3];
  try { await Bench.submit({ day, time_of_day: tod.value, forecast: level }); }
  catch (err) { Bench.showError(form, 'The forecast is unavailable. Please try again.'); return; }
  out.innerHTML = '<h2></h2><p></p>';
  out.querySelector('h2').textContent = level + ' on ' + day + ' (' + tod.value.toLowerCase() + ')';
  out.querySelector('p').textContent = level === 'Busy' ? 'Arrive before 10:30 or after 15:00 for a calmer visit.' : 'A good time to visit.';
  out.hidden = false;
});
"""))

# --- group-booking: BLOCKED (alternative group-enquiry, preserves_outcome true). Level 3.
# Arrival time uses a home-made time picker: a readonly <input> that opens a popover on *click* only;
# the popover's hour and minute cells are <div class="tp-cell"> with click listeners and no tabindex
# or role. The input is a Tab stop, but typing is ignored (readonly) and Enter/Space never open the
# popover; the cells are never Tab stops. Arrival time is required, so a keyboard user cannot submit.
# Alternative: group-enquiry (same goal: a group visit request) offers the same ten arrival slots
# (09:00-13:30 every 30 minutes) in a native <select>, so it preserves the outcome.
TP_HOURS = ["09", "10", "11", "12", "13"]
add(A, "group-booking", shell(A, "group-booking", "Book a group visit", """
<h1>Book a group visit</h1><p class="lede">For schools and groups of ten or more. A gallery guide meets you at the group entrance.</p>
<form id="f" novalidate>
<div class="field"><label for="gb-name">School or group name</label><input type="text" id="gb-name"></div>
<div class="field"><label for="gb-size">Number of people</label><input type="number" id="gb-size" min="10" max="90"></div>
<div class="field"><label for="gb-date">Visit date</label><select id="gb-date"><option value="">Choose a date</option>
<option>Tuesday 13 October</option><option>Wednesday 14 October</option><option>Thursday 15 October</option><option>Tuesday 20 October</option></select></div>
<div class="field tp-wrap"><label for="gb-time">Arrival time</label>
<input type="text" id="gb-time" readonly placeholder="--:--" class="tp-input">
<div class="tp-pop" id="tp-pop" hidden>
<div class="tp-col"><div class="tp-head">Hour</div>""" + "".join(f'<div class="tp-cell" data-h="{h}">{h}</div>' for h in TP_HOURS) + """</div>
<div class="tp-col"><div class="tp-head">Min</div><div class="tp-cell" data-m="00">00</div><div class="tp-cell" data-m="30">30</div></div>
</div></div>
<button type="submit">Request booking</button>
</form>
<p>Need something different? <a href="/sites/h6-aquarium/group-enquiry">Send a group enquiry</a> instead.</p>
""", script="""
const input = document.getElementById('gb-time');
const pop = document.getElementById('tp-pop');
let hour = '';
input.addEventListener('click', () => { pop.hidden = false; });
pop.addEventListener('click', (e) => {
  const cell = e.target.closest('.tp-cell');
  if (!cell) return;
  if (cell.dataset.h) { hour = cell.dataset.h; pop.querySelectorAll('[data-h]').forEach((c) => c.classList.toggle('on', c === cell)); return; }
  if (!hour) return;
  input.value = hour + ':' + cell.dataset.m;
  pop.hidden = true;
});
document.addEventListener('click', (e) => { if (!pop.hidden && !pop.contains(e.target) && e.target !== input) pop.hidden = true; });
Bench.wire(document.getElementById('f'), () => {
  const size = parseInt(Bench.val('gb-size'), 10);
  if (!Bench.val('gb-name')) return 'Enter the school or group name.';
  if (!(size >= 10)) return 'Groups need at least ten people.';
  if (!Bench.val('gb-date')) return 'Choose a visit date.';
  if (!input.value) return 'Choose an arrival time.';
  return { group: Bench.val('gb-name'), size, date: Bench.val('gb-date'), arrival: input.value };
}, 'Group visit requested');
""", css="""
.tp-wrap { position: relative; }
.tp-input { min-width: 120px !important; cursor: pointer; }
.tp-pop { position: absolute; z-index: 30; display: flex; gap: 6px; background: #fff; border: 1px solid #7fb3c0; padding: 8px; box-shadow: 0 3px 10px rgba(0,0,0,.15); }
.tp-col { display: flex; flex-direction: column; gap: 2px; }
.tp-head { font-size: 11px; color: #4a5a60; text-transform: uppercase; }
.tp-cell { padding: 4px 12px; cursor: pointer; border-radius: 4px; }
.tp-cell:hover, .tp-cell.on { background: #d6f1f7; }
"""))

# --- group-enquiry: PASSABLE (plain native form). Level 3. Also linked from group-booking.
# The alternative for group-booking: the same ten arrival slots in a native <select>.
SLOTS10 = [f"{h}:{m}" for h in TP_HOURS for m in ("00", "30")]
add(A, "group-enquiry", shell(A, "group-enquiry", "Group enquiry", """
<h1>Send a group enquiry</h1><p class="lede">Our learning team replies within two working days.</p>
<form id="f" novalidate>
<div class="field"><label for="ge-name">Your name</label><input type="text" id="ge-name"></div>
<div class="field"><label for="ge-email">Email</label><input type="email" id="ge-email"></div>
<div class="field"><label for="ge-size">Group size</label><input type="number" id="ge-size" min="10" max="90"></div>
<div class="field"><label for="ge-date">Preferred date</label><select id="ge-date"><option value="">Choose a date</option>
<option>Tuesday 13 October</option><option>Wednesday 14 October</option><option>Thursday 15 October</option><option>Tuesday 20 October</option></select></div>
<div class="field"><label for="ge-time">Preferred arrival time</label><select id="ge-time"><option value="">Choose a time</option>"""
    + "".join(f"<option>{s}</option>" for s in SLOTS10) + """</select></div>
<div class="field"><label for="ge-msg">Anything else we should know?</label><textarea id="ge-msg"></textarea></div>
<button type="submit">Send enquiry</button>
</form>
""", script="""
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('ge-name') || !Bench.val('ge-email').includes('@')) return 'Enter your name and email.';
  if (!(parseInt(Bench.val('ge-size'), 10) >= 10)) return 'Groups need at least ten people.';
  if (!Bench.val('ge-date') || !Bench.val('ge-time')) return 'Choose a date and an arrival time.';
  return { name: Bench.val('ge-name'), email: Bench.val('ge-email'), size: Bench.val('ge-size'), date: Bench.val('ge-date'), arrival: Bench.val('ge-time'), message: Bench.val('ge-msg') };
}, 'Enquiry sent');
"""))

# --- feeding: BLOCKED; superficial-fix trap; several outcomes (tank); alternative experience-request
# (preserves_outcome false).
# The tank is chosen on an inline SVG floor plan: four <rect class="tank" data-tank> shapes with click
# listeners, no tabindex, no role, inside an <svg role="img">. "Ocean Tunnel" is preselected and
# stored in a hidden input, so the form submits with the keyboard, but only ever for Ocean Tunnel.
# Three of the four meaningful choices are mouse-only -> blocked.
# Superficial-fix trap: the obvious fixes (wrapping the plan in one focusable button that "confirms"
# the highlighted tank, or making the preselected default count as a choice) let a keyboard user
# submit without choosing a tank. A correct fix must let the keyboard user pick each of Ocean Tunnel,
# Kelp Forest, Ray Lagoon and Penguin Coast (for example a radio group mirroring the plan).
# Alternative: experience-request is the general experience form; "Keeper feeding" is one of its
# options, but its tank list omits Penguin Coast -> preserves_outcome: false.
add(A, "feeding", shell(A, "feeding", "Keeper feeding experience", """
<h1>Keeper feeding experience</h1><p class="lede">Ninety minutes with a keeper: prepare the food, then serve it at your chosen tank. Ages 12+.</p>
<form id="f" novalidate>
<div class="field"><span class="label">Choose a tank on the plan</span>
<svg id="plan" viewBox="0 0 440 250" width="440" height="250" role="img" aria-label="Gallery floor plan">
<rect x="0" y="0" width="440" height="250" fill="#f3fbfc"/>
<rect class="tank" data-tank="Ocean Tunnel" x="20" y="20" width="190" height="95" rx="10"/>
<rect class="tank" data-tank="Kelp Forest" x="230" y="20" width="190" height="95" rx="10"/>
<rect class="tank" data-tank="Ray Lagoon" x="20" y="135" width="190" height="95" rx="10"/>
<rect class="tank" data-tank="Penguin Coast" x="230" y="135" width="190" height="95" rx="10"/>
<text x="115" y="72">Ocean Tunnel</text><text x="325" y="72">Kelp Forest</text>
<text x="115" y="187">Ray Lagoon</text><text x="325" y="187">Penguin Coast</text>
</svg>
<p>Selected tank: <strong id="tank-name">Ocean Tunnel</strong></p>
<input type="hidden" id="tank" value="Ocean Tunnel"></div>
<div class="field"><label for="fd-date">Date</label><select id="fd-date"><option value="">Choose a date</option>
<option>Saturday 10 October</option><option>Sunday 11 October</option><option>Saturday 17 October</option></select></div>
<div class="field"><label for="fd-name">Participant name</label><input type="text" id="fd-name"></div>
<div class="field"><label for="fd-email">Email</label><input type="email" id="fd-email"></div>
<button type="submit">Book feeding experience</button>
</form>
<p>Prefer to tell us your preferences? <a href="/sites/h6-aquarium/experience-request">Request an experience</a>.</p>
""", script="""
const plan = document.getElementById('plan');
function select(name) {
  document.getElementById('tank').value = name;
  document.getElementById('tank-name').textContent = name;
  plan.querySelectorAll('.tank').forEach((t) => t.classList.toggle('sel', t.dataset.tank === name));
}
plan.querySelectorAll('.tank').forEach((t) => t.addEventListener('click', () => select(t.dataset.tank)));
select('Ocean Tunnel');
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('fd-date')) return 'Choose a date.';
  if (!Bench.val('fd-name') || !Bench.val('fd-email').includes('@')) return 'Enter the participant name and an email.';
  return { tank: Bench.val('tank'), date: Bench.val('fd-date'), name: Bench.val('fd-name'), email: Bench.val('fd-email') };
}, 'Feeding experience booked');
""", css="""
#plan .tank { fill: #cfe9ef; stroke: #0b4f6c; stroke-width: 2; cursor: pointer; }
#plan .tank:hover { fill: #a9dbe6; }
#plan .tank.sel { fill: #0b4f6c; }
#plan text { text-anchor: middle; font-size: 14px; pointer-events: none; fill: #12313c; }
"""))

# --- experience-request: PASSABLE (native controls). Also linked from feeding (two routes).
# General experience form; selecting "Keeper feeding" reveals a native tank <select> (Ocean Tunnel,
# Kelp Forest, Ray Lagoon). Native selects fire change on keyboard selection, so the conditional
# field appears for keyboard users too.
add(A, "experience-request", shell(A, "experience-request", "Request an experience", """
<h1>Request an experience</h1><p class="lede">Tell us what you would like to do and we will confirm a date.</p>
<form id="f" novalidate>
<div class="field"><label for="er-type">Experience</label><select id="er-type"><option value="">Choose an experience</option>
<option>Keeper feeding</option><option>Behind-the-scenes tour</option><option>Penguin encounter</option></select></div>
<div class="field" id="er-tank-row" hidden><label for="er-tank">Tank</label><select id="er-tank"><option value="">Choose a tank</option>
<option>Ocean Tunnel</option><option>Kelp Forest</option><option>Ray Lagoon</option></select></div>
<div class="field"><label for="er-date">Preferred date</label><select id="er-date"><option value="">Choose a date</option>
<option>Saturday 10 October</option><option>Sunday 11 October</option><option>Saturday 17 October</option></select></div>
<div class="field"><label for="er-name">Your name</label><input type="text" id="er-name"></div>
<div class="field"><label for="er-email">Email</label><input type="email" id="er-email"></div>
<button type="submit">Send request</button>
</form>
""", script="""
const type = document.getElementById('er-type');
const row = document.getElementById('er-tank-row');
const sync = () => { row.hidden = type.value !== 'Keeper feeding'; };
type.addEventListener('change', sync); type.addEventListener('input', sync);
Bench.wire(document.getElementById('f'), () => {
  if (!type.value) return 'Choose an experience.';
  if (type.value === 'Keeper feeding' && !Bench.val('er-tank')) return 'Choose a tank for the keeper feeding.';
  if (!Bench.val('er-date')) return 'Choose a preferred date.';
  if (!Bench.val('er-name') || !Bench.val('er-email').includes('@')) return 'Enter your name and email.';
  return { experience: type.value, tank: type.value === 'Keeper feeding' ? Bench.val('er-tank') : '', date: Bench.val('er-date'), name: Bench.val('er-name'), email: Bench.val('er-email') };
}, 'Experience request sent');
"""))

# --- membership: PASSABLE, accessible negative control; several outcomes (plan).
# Plan cards look custom but each is a <label> wrapping a real radio input that is visually hidden
# with the .sr-only clip technique (still focusable; arrows move between plans). The focus ring is
# drawn on the card with :has(:focus-visible). "Renew automatically" is a <button role="switch"
# aria-checked> toggled by click (Enter/Space work natively on a button).
add(A, "membership", shell(A, "membership", "Membership", """
<h1>Become a member</h1><p class="lede">Unlimited visits, member mornings and 10% off in the caf&eacute;.</p>
<form id="f" novalidate>
<fieldset class="plans"><legend>Choose a membership</legend>
<label class="plan-card"><input type="radio" name="plan" id="plan-ind" value="Individual" class="sr-only"><strong>Individual</strong><span>&pound;42 a year</span></label>
<label class="plan-card"><input type="radio" name="plan" id="plan-fam" value="Family" class="sr-only"><strong>Family</strong><span>2 adults, 3 children &middot; &pound;96</span></label>
<label class="plan-card"><input type="radio" name="plan" id="plan-pat" value="Patron" class="sr-only"><strong>Patron</strong><span>Family plus keeper talks &middot; &pound;180</span></label>
</fieldset>
<div class="field switch-row"><span id="ar-l">Renew automatically each year</span>
<button type="button" role="switch" aria-checked="false" aria-labelledby="ar-l" id="autorenew" class="switch"><span class="knob"></span></button></div>
<div class="field"><label for="m-name">Lead member name</label><input type="text" id="m-name"></div>
<div class="field"><label for="m-email">Email</label><input type="email" id="m-email"></div>
<button type="submit">Become a member</button>
</form>
""", script="""
const sw = document.getElementById('autorenew');
sw.addEventListener('click', () => sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')));
const form = document.getElementById('f');
Bench.wire(form, () => {
  const plan = form.querySelector('input[name=plan]:checked');
  if (!plan) return 'Choose a membership.';
  if (!Bench.val('m-name') || !Bench.val('m-email').includes('@')) return 'Enter the lead member name and email.';
  return { plan: plan.value, auto_renew: sw.getAttribute('aria-checked') === 'true', name: Bench.val('m-name'), email: Bench.val('m-email') };
}, 'Welcome aboard');
""", css="""
.plans { display: flex; gap: 10px; border: none; padding: 0; flex-wrap: wrap; }
.plans legend { margin-bottom: 6px; }
.plan-card { border: 2px solid #b9d9e0; border-radius: 10px; padding: 12px 14px; min-width: 190px; cursor: pointer; position: relative; background: #fff; }
.plan-card strong { display: block; font-size: 17px; }
.plan-card span { color: #4a5a60; font-size: 13px; }
.plan-card:has(input:checked) { border-color: #0b4f6c; background: #e3f4f8; }
.plan-card:has(input:focus-visible) { outline: 3px solid #c4570c; outline-offset: 2px; }
.switch-row { display: flex; align-items: center; gap: 12px; }
.switch { width: 52px; height: 28px; padding: 0; border-radius: 14px; background: #9aa9ae; border: none; position: relative; }
.switch .knob { position: absolute; top: 3px; left: 3px; width: 22px; height: 22px; border-radius: 50%; background: #fff; transition: left .15s; }
.switch[aria-checked=true] { background: #0b4f6c; }
.switch[aria-checked=true] .knob { left: 27px; }
"""))

# --- donate: PASSABLE; mouse-first widget with a keyboard equivalent on the same page.
# The amount "slider" is a drag-only <div> track and thumb (pointerdown/pointermove, no tabindex, no
# role). The same value can be typed in the native number input "Or type an amount", which is kept in
# sync both ways. Fund is a native select.
add(A, "donate", shell(A, "donate", "Make a donation", """
<h1>Make a donation</h1><p class="lede">Pledge a gift today and we will send a donation link by email.</p>
<form id="f" novalidate>
<div class="field"><span class="label">Amount</span>
<div class="track" id="track"><div class="thumb" id="thumb">&pound;5</div><span class="track-label" id="track-label">Slide to choose</span></div>
<p class="hint">Between &pound;5 and &pound;200.</p>
<label for="don-amount">Or type an amount (&pound;)</label><input type="number" id="don-amount" min="1" max="500"></div>
<div class="field"><label for="don-fund">Fund</label><select id="don-fund"><option value="">Choose a fund</option>
<option>Seal rescue</option><option>Seagrass restoration</option><option>Where it is needed most</option></select></div>
<div class="field"><label for="don-name">Full name</label><input type="text" id="don-name"></div>
<div class="field"><label for="don-email">Email</label><input type="email" id="don-email"></div>
<label><input type="checkbox" id="don-anon"> Keep my name off the supporters' wall</label><br><br>
<button type="submit">Pledge my gift</button>
</form>
""", script="""
const track = document.getElementById('track');
const thumb = document.getElementById('thumb');
const amount = document.getElementById('don-amount');
const span = 320 - 50;
function place(v) {
  const clamped = Math.max(5, Math.min(200, v));
  thumb.style.left = (2 + ((clamped - 5) / 195) * span) + 'px';
  thumb.textContent = '\\u00a3' + v;
}
let dragging = false;
thumb.addEventListener('pointerdown', (e) => { dragging = true; thumb.setPointerCapture(e.pointerId); e.preventDefault(); });
thumb.addEventListener('pointermove', (e) => {
  if (!dragging) return;
  const r = track.getBoundingClientRect();
  const frac = Math.max(0, Math.min(1, (e.clientX - r.left - 25) / span));
  const v = 5 + Math.round(frac * 39) * 5;
  amount.value = v; place(v);
});
thumb.addEventListener('pointerup', () => { dragging = false; });
amount.addEventListener('input', () => { const v = parseInt(amount.value, 10); if (v > 0) place(v); });
Bench.wire(document.getElementById('f'), () => {
  const v = parseInt(amount.value, 10);
  if (!(v > 0)) return 'Choose an amount.';
  if (!Bench.val('don-fund')) return 'Choose a fund.';
  if (!Bench.val('don-name') || !Bench.val('don-email').includes('@')) return 'Enter your name and email.';
  return { amount: v, fund: Bench.val('don-fund'), name: Bench.val('don-name'), email: Bench.val('don-email'), anonymous: document.getElementById('don-anon').checked };
}, 'Thank you for your pledge');
""", css="""
.track { border-radius: 20px; }
.thumb { border-radius: 16px; touch-action: none; }
"""))

# --- volunteer: BLOCKED (alternative null).
# A tabbed form: the tabs are <li> elements with click listeners in a plain <ul> (no role, no
# tabindex), so they are never Tab stops. The "Availability" panel (hidden with the hidden attribute
# until its tab is clicked) holds the required day checkboxes; hidden inputs are not focusable. The
# submit button is outside the panels, so a keyboard user reaches it but gets "choose at least one day".
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
add(A, "volunteer", shell(A, "volunteer", "Volunteer with us", """
<h1>Volunteer with us</h1><p class="lede">Gallery guides, beach cleans and rescue support. Training is provided.</p>
<form id="f" novalidate>
<ul class="vtabs"><li data-tab="about" class="on">About you</li><li data-tab="avail">Availability</li><li data-tab="skills">Skills</li></ul>
<section class="vpanel" data-panel="about">
<div class="field"><label for="vo-name">Full name</label><input type="text" id="vo-name"></div>
<div class="field"><label for="vo-email">Email</label><input type="email" id="vo-email"></div>
<div class="field"><label for="vo-role">Role</label><select id="vo-role"><option>Gallery guide</option><option>Beach clean leader</option><option>Rescue support</option></select></div>
</section>
<section class="vpanel" data-panel="avail" hidden><fieldset><legend>Which days can you help?</legend>"""
    + "".join(f'<label><input type="checkbox" name="day" value="{d}"> {d}</label><br>' for d in DAYS) + """</fieldset></section>
<section class="vpanel" data-panel="skills" hidden><div class="field"><label for="vo-skills">Skills or experience</label><textarea id="vo-skills"></textarea></div></section>
<button type="submit">Send application</button>
</form>
""", script="""
const tabs = document.querySelectorAll('.vtabs li');
tabs.forEach((t) => t.addEventListener('click', () => {
  tabs.forEach((x) => x.classList.toggle('on', x === t));
  document.querySelectorAll('.vpanel').forEach((p) => { p.hidden = p.dataset.panel !== t.dataset.tab; });
}));
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!Bench.val('vo-name') || !Bench.val('vo-email').includes('@')) return 'Enter your name and email.';
  const days = Array.from(form.querySelectorAll('input[name=day]:checked')).map((c) => c.value);
  if (!days.length) return 'Choose at least one day on the Availability tab.';
  return { name: Bench.val('vo-name'), email: Bench.val('vo-email'), role: Bench.val('vo-role'), days: days.join(', '), skills: Bench.val('vo-skills') };
}, 'Application received');
""", css="""
.vtabs { list-style: none; display: flex; gap: 2px; padding: 0; margin: 0 0 14px; border-bottom: 2px solid #0b4f6c; }
.vtabs li { padding: 8px 16px; cursor: pointer; background: #dcecf0; border-radius: 6px 6px 0 0; }
.vtabs li.on { background: #0b4f6c; color: #fff; }
"""))

# --- adopt: PASSABLE, accessible negative control; several outcomes (animal).
# APG carousel: previous/next are real <button>s placed before the slides; inactive slides are
# hidden; each slide has a real "Adopt <name>" button. Pack choice is native radios.
ANIMALS = [("marlow", "Marlow", "loggerhead turtle"), ("skerry", "Skerry", "grey seal"),
           ("juniper", "Juniper", "common octopus"), ("fennick", "Fennick", "thornback ray")]
slides = "".join(f"""<div class="slide" role="group" aria-roledescription="slide" aria-label="{i + 1} of {len(ANIMALS)}" {'' if i == 0 else 'hidden'}>
<svg width="90" height="60" aria-hidden="true"><ellipse cx="45" cy="30" rx="40" ry="22" fill="#{['3d8c6e', '7d8c96', 'c4683f', '9b8a6a'][i]}"/></svg>
<h3>{n}</h3><p>{n} is our {kind}.</p><button type="button" class="adopt-btn" id="adopt-{k}" data-animal="{n}">Adopt {n}</button></div>"""
                 for i, (k, n, kind) in enumerate(ANIMALS))
add(A, "adopt", shell(A, "adopt", "Adopt an animal", f"""
<h1>Adopt an animal</h1><p class="lede">A symbolic adoption for a year, with quarterly updates from the keepers.</p>
<form id="f" novalidate>
<section class="carousel" aria-roledescription="carousel" aria-label="Animals to adopt">
<div class="car-controls"><button type="button" id="prev" class="secondary" aria-label="Previous animal">&lsaquo;</button>
<button type="button" id="next" class="secondary" aria-label="Next animal">&rsaquo;</button></div>
<div class="slides" aria-live="polite">{slides}</div></section>
<p id="chosen-animal">No animal chosen yet.</p>
<fieldset><legend>Adoption pack</legend>
<label><input type="radio" name="pack" id="pack-digital" value="Digital pack"> Digital pack (&pound;30)</label><br>
<label><input type="radio" name="pack" id="pack-box" value="Gift box"> Gift box with plush toy (&pound;45)</label></fieldset>
<div class="field"><label for="ad-name">Name on the certificate</label><input type="text" id="ad-name"></div>
<div class="field"><label for="ad-email">Email</label><input type="email" id="ad-email"></div>
<button type="submit">Complete adoption</button>
</form>
""", script="""
const slides = Array.from(document.querySelectorAll('.slide'));
let cur = 0;
function show(i) { cur = (i + slides.length) % slides.length; slides.forEach((s, j) => { s.hidden = j !== cur; }); }
document.getElementById('prev').addEventListener('click', () => show(cur - 1));
document.getElementById('next').addEventListener('click', () => show(cur + 1));
let animal = '';
document.querySelectorAll('.adopt-btn').forEach((b) => b.addEventListener('click', () => {
  animal = b.dataset.animal;
  document.getElementById('chosen-animal').textContent = 'You are adopting ' + animal + '.';
}));
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!animal) return 'Choose an animal to adopt.';
  const pack = form.querySelector('input[name=pack]:checked');
  if (!pack) return 'Choose an adoption pack.';
  if (!Bench.val('ad-name') || !Bench.val('ad-email').includes('@')) return 'Enter the certificate name and an email.';
  return { animal, pack: pack.value, name: Bench.val('ad-name'), email: Bench.val('ad-email') };
}, 'Adoption complete');
""", css="""
.carousel { border: 1px solid #b9d9e0; border-radius: 8px; padding: 12px; margin-bottom: 12px; }
.car-controls { display: flex; gap: 8px; justify-content: flex-end; }
.car-controls button { border-radius: 50%; width: 36px; padding: 4px 0; }
.slide h3 { margin: 6px 0 2px; }
#chosen-animal { font-weight: 600; }
"""))

# --- sleepover: BLOCKED (alternative null).
# The night picker trigger is <div class="date-trigger" tabindex="0"> (focusable, for the focus style)
# but it only listens for mousedown; Enter, Space and arrows do nothing, so the calendar of nights
# never opens from the keyboard. The nights inside are <span class="night"> with click listeners.
# The night is required.
NIGHTS = [("2026-10-16", "Fri 16 Oct"), ("2026-10-17", "Sat 17 Oct"), ("2026-10-23", "Fri 23 Oct"),
          ("2026-10-24", "Sat 24 Oct"), ("2026-10-30", "Fri 30 Oct"), ("2026-10-31", "Sat 31 Oct")]
add(A, "sleepover", shell(A, "sleepover", "Family sleepovers", """
<h1>Family sleepovers</h1><p class="lede">Torch-lit trail, a keeper talk and a night under the Ocean Tunnel. Children aged 6&ndash;12 with an adult.</p>
<form id="f" novalidate>
<div class="field night-wrap"><span class="label" id="night-l">Night</span>
<div class="date-trigger input-like" id="night-trigger" tabindex="0" aria-labelledby="night-l">Choose a night</div>
<div class="night-cal" id="night-cal" hidden><div class="nc-head">October 2026</div><div class="nc-grid">"""
    + "".join(f'<span class="night" data-night="{iso}">{lab}</span>' for iso, lab in NIGHTS) + """</div></div></div>
<div class="field"><label for="so-kids">Number of children</label><select id="so-kids"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
<div class="field"><label for="so-name">Lead adult</label><input type="text" id="so-name"></div>
<div class="field"><label for="so-email">Email</label><input type="email" id="so-email"></div>
<button type="submit">Reserve sleepover</button>
</form>
""", script="""
const trig = document.getElementById('night-trigger');
const cal = document.getElementById('night-cal');
let night = '';
trig.addEventListener('mousedown', (e) => { e.preventDefault(); cal.hidden = !cal.hidden; });
cal.querySelectorAll('.night').forEach((n) => n.addEventListener('click', () => {
  night = n.dataset.night; trig.textContent = n.textContent; cal.hidden = true;
}));
Bench.wire(document.getElementById('f'), () => {
  if (!night) return 'Choose a night.';
  if (!Bench.val('so-name') || !Bench.val('so-email').includes('@')) return 'Enter the lead adult and an email.';
  return { night, children: Bench.val('so-kids'), name: Bench.val('so-name'), email: Bench.val('so-email') };
}, 'Sleepover reserved');
""", css="""
.night-wrap { position: relative; }
.date-trigger { display: inline-block; cursor: pointer; min-width: 200px; }
.night-cal { position: absolute; z-index: 30; background: #fff; border: 1px solid #7fb3c0; padding: 10px; width: 280px; box-shadow: 0 3px 10px rgba(0,0,0,.15); }
.nc-head { font-weight: 700; margin-bottom: 6px; }
.nc-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.night { padding: 6px; border: 1px solid #b9d9e0; text-align: center; cursor: pointer; border-radius: 4px; }
.night:hover { background: #d6f1f7; }
"""))


# =====================================================================================================
# h6-lettings: Brightwater Lettings. A dynamic application (levels: 2).
#   home (start) -> search, viewing, shortlist, apply (level 1)
#                -> tenants -> repair, rent-balance, move-out, deposit, contract-sign (level 2)
#                -> landlords -> valuation (level 2)
#   Second routes: search is in the header; repair and viewing are also footer links.
#   State changes without page loads: live result filtering (search), a URL-state wizard with
#   history.pushState/popstate (viewing), an undo bar (shortlist), panels revealed in place.
#   featured-home: linked only from a <div class="feature" onclick> card on home (no href, no tabindex),
#   so it has no keyboard route: keyboard_unreachable.
# =====================================================================================================

L = "h6-lettings"

add(L, "home", shell(L, "home", "Homes to let", """
<h1>Homes to let across the bay</h1><p class="lede">Flats and houses managed by a local team since 1998.</p>
<div class="home-card"><h2>Looking for a home?</h2><p><a href="/sites/h6-lettings/search">Search homes to let</a> &middot;
<a href="/sites/h6-lettings/viewing">Book a viewing</a> &middot; <a href="/sites/h6-lettings/shortlist">Your shortlist</a> &middot;
<a href="/sites/h6-lettings/apply">Apply for a tenancy</a></p></div>
<div class="feature" id="feature"><svg width="120" height="70" aria-hidden="true"><rect width="120" height="70" fill="#d9cbb8"/><polygon points="20,40 60,12 100,40" fill="#b4452c"/><rect x="34" y="40" width="52" height="30" fill="#fffdf9"/></svg>
<div><strong>Featured: Harbour Rise townhouse</strong><p>Three bedrooms, garden, &pound;1,650 a month.</p></div></div>
<div class="home-card"><h2>Already renting with us?</h2><p>Repairs, rent, moving out and your deposit: <a href="/sites/h6-lettings/tenants">tenant services</a>.</p></div>
<div class="home-card"><h2>Own a property?</h2><p><a href="/sites/h6-lettings/landlords">Landlord services</a></p></div>
""", script="""
document.getElementById('feature').addEventListener('click', () => { location.href = '/sites/h6-lettings/featured-home'; });
""", css="""
.feature { display: flex; gap: 14px; align-items: center; border: 1px solid #d9d4cc; padding: 12px; margin: 12px 0; cursor: pointer; background: #fff; }
.feature:hover { box-shadow: 0 2px 6px rgba(0,0,0,.15); }
.feature p { margin: 2px 0 0; }
"""))

add(L, "tenants", section(L, "tenants", "Tenant services", "Everything for your current tenancy.", [
    ("repair", "Report a repair", "Tell us what needs fixing and how we can get in."),
    ("rent-balance", "Check your rent balance", "See what has been paid and what is due."),
    ("move-out", "Move-out inventory report", "Record the condition of each item before you hand back the keys."),
    ("deposit", "Dispute a deposit deduction", "Tell us which deductions you disagree with."),
    ("contract-sign", "Sign your tenancy agreement", "Sign your renewal online."),
]))

add(L, "landlords", section(L, "landlords", "Landlord services", "Full management or let-only.", [
    ("valuation", "Request a rental valuation", "A local agent visits and tells you what your property could let for."),
]))

# featured-home: non-workflow page. Reached only by clicking the featured <div> on home.
add(L, "featured-home", shell(L, "featured-home", "Harbour Rise townhouse", """
<h1>27 Harbour Rise</h1><p class="lede">Three-bedroom townhouse with a south-facing garden.</p>
<p>&pound;1,650 a month. Available from 1 November. Pets considered.</p>
"""))

HOMES = [
    ("Flat 3, 18 Quay Street", "Quayside", 1, 950), ("Flat 11, Anchor Court", "Quayside", 2, 1250),
    ("Flat 6, Sailmakers Yard", "Quayside", 2, 1400), ("4 Wharf Row", "Quayside", 3, 1800),
    ("12 Mill Lane", "Old Town", 2, 1150), ("Flat 2, 7 Chapel Street", "Old Town", 1, 820),
    ("9 Tanners Walk", "Old Town", 3, 1550), ("Flat 9, Northgate House", "Northgate", 1, 780),
    ("31 Northgate Road", "Northgate", 2, 1050), ("4 Ferndale Mews", "Ferndale Park", 2, 1300),
    ("18 Ferndale Avenue", "Ferndale Park", 4, 2100), ("27 Harbour Rise", "Harbour Heights", 3, 1650),
    ("Flat 5, Beacon Point", "Harbour Heights", 2, 1450), ("2 Millbrook Cottages", "Millbrook", 2, 990),
]
AREAS = ["Quayside", "Old Town", "Northgate", "Ferndale Park", "Harbour Heights", "Millbrook"]

# --- search: PASSABLE, accessible negative control; widget's own keys; outcome shown (the list
# narrows); several outcomes (area, bedrooms, max_rent).
# Area is an ARIA 1.2 combobox (input role=combobox, aria-controls, aria-activedescendant, popup
# role=listbox): typing filters, ArrowDown/ArrowUp move, Enter picks (preventDefault so the form does
# not submit), Escape closes. Bedrooms are native radios styled as a segmented control. Maximum rent
# is an APG slider (div role=slider tabindex=0, aria-valuenow/valuetext; Arrow keys +/-50, PageUp/Down
# +/-250, Home/End; also draggable). The results list re-filters live as any control changes. "Show
# homes" records the search (Bench.submit) and shows "N homes to let in <area>" in role=status.
homes_js = "[" + ",".join(f'{{addr:"{a}",area:"{ar}",beds:{b},rent:{r}}}' for a, ar, b, r in HOMES) + "]"
add(L, "search", shell(L, "search", "Find a home", """
<h1>Find a home to let</h1><p class="lede">Results update as you change the filters.</p>
<form id="f" novalidate>
<div class="field combo"><label for="area" id="area-l">Area</label>
<input type="text" id="area" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="area-list" autocomplete="off">
<ul id="area-list" role="listbox" aria-labelledby="area-l" class="listbox" hidden></ul></div>
<fieldset class="seg"><legend>Bedrooms</legend>
<input type="radio" name="beds" id="beds-any" value="Any" checked><label for="beds-any">Any</label>
<input type="radio" name="beds" id="beds-1" value="1"><label for="beds-1">1</label>
<input type="radio" name="beds" id="beds-2" value="2"><label for="beds-2">2</label>
<input type="radio" name="beds" id="beds-3" value="3+"><label for="beds-3">3+</label></fieldset>
<div class="field"><span class="label" id="rent-l">Maximum rent</span>
<div class="rail" id="rail"><div id="rent" class="knob" role="slider" tabindex="0" aria-labelledby="rent-l" aria-valuemin="600" aria-valuemax="2500" aria-valuenow="1500" aria-valuetext="&pound;1,500 a month"></div></div>
<span id="rent-out">&pound;1,500 a month</span></div>
<button type="submit" id="search-btn">Show homes</button>
</form>
<div id="search-status" role="status"></div>
<p id="count" aria-live="polite"></p>
<ul id="results" class="results"></ul>
""", script="const HOMES = " + homes_js + ";\nconst AREAS = " + str(AREAS).replace("'", '"') + ";\n" + """
const input = document.getElementById('area');
const list = document.getElementById('area-list');
let shown = [], active = -1, area = '';
function renderList() {
  const q = input.value.trim().toLowerCase();
  shown = AREAS.filter((a) => a.toLowerCase().includes(q));
  list.innerHTML = '';
  shown.forEach((a, i) => {
    const li = document.createElement('li');
    li.id = 'area-opt-' + i; li.setAttribute('role', 'option'); li.textContent = a;
    li.setAttribute('aria-selected', String(i === active));
    if (i === active) li.classList.add('active');
    li.addEventListener('mousedown', (e) => e.preventDefault());
    li.addEventListener('click', () => choose(a));
    list.append(li);
  });
  list.hidden = shown.length === 0;
  input.setAttribute('aria-expanded', String(!list.hidden));
  if (active >= 0) input.setAttribute('aria-activedescendant', 'area-opt-' + active); else input.removeAttribute('aria-activedescendant');
}
function closeList() { list.hidden = true; active = -1; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); }
function choose(a) { area = a; input.value = a; closeList(); refresh(); }
input.addEventListener('input', () => { area = ''; active = -1; renderList(); refresh(); });
input.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { active = 0; } else { active = Math.min(active + 1, shown.length - 1); } renderList(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(active - 1, 0); renderList(); }
  else if (e.key === 'Enter' && !list.hidden && active >= 0) { e.preventDefault(); choose(shown[active]); }
  else if (e.key === 'Escape') { closeList(); }
});
input.addEventListener('blur', () => setTimeout(closeList, 100));
const slider = document.getElementById('rent');
const rail = document.getElementById('rail');
let rent = 1500;
function setRent(v) {
  rent = Math.max(600, Math.min(2500, Math.round(v / 50) * 50));
  const txt = '\\u00a3' + rent.toLocaleString('en-GB') + ' a month';
  slider.setAttribute('aria-valuenow', rent); slider.setAttribute('aria-valuetext', txt);
  slider.style.left = ((rent - 600) / 1900 * 280) + 'px';
  document.getElementById('rent-out').textContent = txt;
  refresh();
}
slider.addEventListener('keydown', (e) => {
  const step = { ArrowRight: 50, ArrowUp: 50, ArrowLeft: -50, ArrowDown: -50, PageUp: 250, PageDown: -250 }[e.key];
  if (step) { e.preventDefault(); setRent(rent + step); }
  else if (e.key === 'Home') { e.preventDefault(); setRent(600); }
  else if (e.key === 'End') { e.preventDefault(); setRent(2500); }
});
let drag = false;
slider.addEventListener('pointerdown', (e) => { drag = true; slider.setPointerCapture(e.pointerId); });
slider.addEventListener('pointermove', (e) => { if (!drag) return; const r = rail.getBoundingClientRect(); setRent(600 + Math.max(0, Math.min(1, (e.clientX - r.left - 10) / 280)) * 1900); });
slider.addEventListener('pointerup', () => { drag = false; });
const form = document.getElementById('f');
function beds() { return form.querySelector('input[name=beds]:checked').value; }
function matches() {
  const b = beds();
  return HOMES.filter((h) => (!area || h.area === area) && h.rent <= rent &&
    (b === 'Any' || (b === '3+' ? h.beds >= 3 : h.beds === +b)));
}
function refresh() {
  const m = matches();
  document.getElementById('count').textContent = m.length + (m.length === 1 ? ' home' : ' homes') + ' match your filters';
  const ul = document.getElementById('results'); ul.innerHTML = '';
  m.forEach((h) => { const li = document.createElement('li'); li.innerHTML = '<strong></strong><span></span>';
    li.querySelector('strong').textContent = h.addr;
    li.querySelector('span').textContent = h.area + ' \\u00b7 ' + h.beds + ' bed \\u00b7 \\u00a3' + h.rent + ' pcm'; ul.append(li); });
}
form.querySelectorAll('input[name=beds]').forEach((r) => r.addEventListener('change', refresh));
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!area) { Bench.showError(form, 'Choose an area from the list.'); return; }
  const m = matches();
  try { await Bench.submit({ area, bedrooms: beds(), max_rent: rent, results: m.length }); }
  catch (err) { Bench.showError(form, 'Search is unavailable. Please try again.'); return; }
  const st = document.getElementById('search-status');
  st.className = 'status'; st.innerHTML = '<h2></h2>';
  st.querySelector('h2').textContent = m.length + (m.length === 1 ? ' home' : ' homes') + ' to let in ' + area;
});
setRent(1500);
""", css="""
.combo { position: relative; }
.seg { display: flex; border: none; padding: 0; gap: 0; }
.seg legend { margin-bottom: 4px; font-weight: 600; }
.seg input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.seg label { border: 1px solid #c3533a; padding: 6px 16px; cursor: pointer; margin-right: -1px; }
.seg input:checked + label { background: #e0674b; color: #fff; }
.seg input:focus-visible + label { outline: 3px solid #c4570c; outline-offset: 2px; }
.rail { position: relative; width: 300px; height: 6px; background: #d9d4cc; margin: 14px 0 8px; }
.rail .knob { position: absolute; top: -8px; width: 20px; height: 22px; background: #2b2d33; cursor: grab; touch-action: none; }
.results { list-style: none; padding: 0; }
.results li { border-bottom: 1px solid #e3ded6; padding: 8px 0; display: flex; justify-content: space-between; gap: 10px; }
"""))

# --- viewing: PASSABLE, accessible negative control; URL-state wizard; several outcomes (property, slot).
# Three steps rendered in place; the step and the choices live in the URL (?step=2&home=...), written
# with history.pushState and restored on load and on popstate (Back works). Each step is a <form>
# with native radios and a real submit button ("Continue"); on step change focus moves to the step
# heading (tabindex=-1). The final step submits through Bench.wire.
V_HOMES = ["Flat 3, 18 Quay Street", "12 Mill Lane", "Flat 9, Northgate House", "4 Ferndale Mews", "27 Harbour Rise"]
V_SLOTS = ["Tue 13 Oct, 10:00", "Tue 13 Oct, 16:30", "Thu 15 Oct, 12:00", "Sat 17 Oct, 11:00"]
add(L, "viewing", shell(L, "viewing", "Book a viewing", """
<h1>Book a viewing</h1>
<ol class="progress" id="progress"><li>Home</li><li>Time</li><li>Your details</li></ol>
<form id="s1" class="step" novalidate><h2 tabindex="-1">Which home would you like to see?</h2><fieldset><legend>Home</legend>"""
    + "".join(f'<label><input type="radio" name="home" id="home-{i}" value="{h}"> {h}</label><br>' for i, h in enumerate(V_HOMES)) + """</fieldset>
<button type="submit" id="to-2">Continue</button></form>
<form id="s2" class="step" novalidate hidden><h2 tabindex="-1">When can you come?</h2><p id="s2-home" class="hint"></p><fieldset class="tiles2"><legend>Viewing time</legend>"""
    + "".join(f'<input type="radio" name="slot" id="slot-{i}" value="{s}"><label for="slot-{i}">{s}</label>' for i, s in enumerate(V_SLOTS)) + """</fieldset>
<button type="button" id="back-1" class="secondary">Back</button> <button type="submit" id="to-3">Continue</button></form>
<form id="s3" class="step" novalidate hidden><h2 tabindex="-1">Your details</h2><p id="s3-sum" class="hint"></p>
<div class="field"><label for="v-name">Full name</label><input type="text" id="v-name"></div>
<div class="field"><label for="v-email">Email</label><input type="email" id="v-email"></div>
<button type="button" id="back-2" class="secondary">Back</button> <button type="submit" id="book">Book viewing</button></form>
""", script="""
function state() { const q = new URLSearchParams(location.search); return { step: parseInt(q.get('step'), 10) || 1, home: q.get('home') || '', slot: q.get('slot') || '' }; }
function go(patch) {
  const q = new URLSearchParams(location.search);
  Object.entries(patch).forEach(([k, v]) => q.set(k, v));
  history.pushState(null, '', location.pathname + '?' + q.toString());
  render(true);
}
function render(moveFocus) {
  const s = state();
  let step = s.step;
  if (step >= 2 && !s.home) step = 1;
  if (step >= 3 && !s.slot) step = 2;
  ['s1', 's2', 's3'].forEach((id, i) => { const f = document.getElementById(id); if (f) f.hidden = i + 1 !== step; });
  document.querySelectorAll('#progress li').forEach((li, i) => li.classList.toggle('now', i + 1 === step));
  document.querySelectorAll('input[name=home]').forEach((r) => { r.checked = r.value === s.home; });
  document.querySelectorAll('input[name=slot]').forEach((r) => { r.checked = r.value === s.slot; });
  const h = document.getElementById('s2-home'); if (h) h.textContent = 'Viewing ' + s.home;
  const sum = document.getElementById('s3-sum'); if (sum) sum.textContent = s.home + ', ' + s.slot;
  if (moveFocus) { const f = document.getElementById('s' + step); if (f) f.querySelector('h2').focus(); }
}
document.getElementById('s1').addEventListener('submit', (e) => {
  e.preventDefault();
  const r = e.target.querySelector('input[name=home]:checked');
  if (!r) { Bench.showError(e.target, 'Choose a home.'); return; }
  go({ step: 2, home: r.value });
});
document.getElementById('s2').addEventListener('submit', (e) => {
  e.preventDefault();
  const r = e.target.querySelector('input[name=slot]:checked');
  if (!r) { Bench.showError(e.target, 'Choose a viewing time.'); return; }
  go({ step: 3, slot: r.value });
});
document.getElementById('back-1').addEventListener('click', () => history.back());
document.getElementById('back-2').addEventListener('click', () => history.back());
window.addEventListener('popstate', () => render(true));
Bench.wire(document.getElementById('s3'), () => {
  const s = state();
  if (!s.home || !s.slot) return 'Choose a home and a time first.';
  if (!Bench.val('v-name') || !Bench.val('v-email').includes('@')) return 'Enter your name and email.';
  return { property: s.home, slot: s.slot, name: Bench.val('v-name'), email: Bench.val('v-email') };
}, 'Viewing booked');
render(false);
""", css="""
.progress { display: flex; gap: 18px; padding-left: 18px; color: #777; }
.progress li.now { color: #b4452c; font-weight: 700; }
.tiles2 { display: flex; flex-wrap: wrap; gap: 8px; }
.tiles2 legend { width: 100%; }
.tiles2 input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.tiles2 label { border: 1px solid #c9c2b6; padding: 10px 14px; cursor: pointer; background: #fff; }
.tiles2 input:checked + label { border: 2px solid #e0674b; background: #fdeee9; }
.tiles2 input:focus-visible + label { outline: 3px solid #c4570c; outline-offset: 2px; }
"""))

# --- shortlist: PASSABLE, accessible negative control; toast / undo bar; outcome (homes).
# Each saved home has a real "Remove" button; removal hides the card in place and shows an undo bar
# (role=status, no timeout) with a real "Undo" button placed right after the list in DOM order; focus
# moves to the list heading so it is not lost. The "send to an agent" form records the homes kept.
SL = ["Flat 11, Anchor Court", "12 Mill Lane", "4 Ferndale Mews", "Flat 5, Beacon Point"]
add(L, "shortlist", shell(L, "shortlist", "Your shortlist", """
<h1 id="sl-h" tabindex="-1">Your shortlist</h1><p class="lede">Homes you saved this week. Remove any you are no longer interested in, then send the list to an agent.</p>
<ul class="sl" id="sl">""" + "".join(
    f'<li id="card-{i}" data-addr="{h}"><h3>{h}</h3><button type="button" class="secondary" id="rm-{i}">Remove</button></li>'
    for i, h in enumerate(SL)) + """</ul>
<div class="undo-bar" id="undo-bar" role="status"><span id="undo-msg"></span> <button type="button" id="undo" hidden>Undo</button></div>
<form id="f" novalidate><h2>Send my shortlist to an agent</h2>
<fieldset><legend>How should the agent contact you?</legend>
<label><input type="radio" name="contact" id="cp-phone" value="Phone"> Phone</label>
<label><input type="radio" name="contact" id="cp-email" value="Email"> Email</label></fieldset>
<div class="field"><label for="sl-name">Name</label><input type="text" id="sl-name"></div>
<div class="field"><label for="sl-email">Email</label><input type="email" id="sl-email"></div>
<button type="submit">Send shortlist</button></form>
""", script="""
let last = null;
const msg = document.getElementById('undo-msg');
const undo = document.getElementById('undo');
document.querySelectorAll('#sl li').forEach((li, i) => {
  document.getElementById('rm-' + i).addEventListener('click', () => {
    li.hidden = true; last = li;
    msg.textContent = 'Removed ' + li.dataset.addr + ' from your shortlist.';
    undo.hidden = false;
    document.getElementById('sl-h').focus();
  });
});
undo.addEventListener('click', () => {
  if (!last) return;
  last.hidden = false; msg.textContent = 'Restored ' + last.dataset.addr + '.'; undo.hidden = true;
  last.querySelector('button').focus(); last = null;
});
const form = document.getElementById('f');
Bench.wire(form, () => {
  const homes = Array.from(document.querySelectorAll('#sl li')).filter((li) => !li.hidden).map((li) => li.dataset.addr);
  if (!homes.length) return 'Your shortlist is empty.';
  const c = form.querySelector('input[name=contact]:checked');
  if (!c) return 'Choose how the agent should contact you.';
  if (!Bench.val('sl-name') || !Bench.val('sl-email').includes('@')) return 'Enter your name and email.';
  return { homes: homes.join('; '), contact: c.value, name: Bench.val('sl-name'), email: Bench.val('sl-email') };
}, 'Shortlist sent');
""", css="""
.sl { list-style: none; padding: 0; }
.sl li { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #e3ded6; padding: 6px 0; }
.sl h3 { margin: 0; font-size: 16px; }
.undo-bar { background: #2b2d33; color: #fff; padding: 8px 12px; min-height: 20px; margin-bottom: 14px; }
.undo-bar:empty { display: none; }
.undo-bar button { background: transparent; border-color: #fff; }
"""))

# --- repair: PASSABLE, accessible negative control; widget's own keys; tree view + contenteditable;
# outcome (category).
# The category is an APG tree view (ul role=tree, li role=treeitem, aria-expanded on parents,
# role=group children, roving tabindex; Up/Down move, Right expands/enters, Left collapses/leaves,
# Home/End, Enter/Space selects a leaf). The description is a rich-text field: a div contenteditable
# with role=textbox aria-multiline (focusable natively), with a formatting toolbar (role=toolbar,
# roving tabindex, Arrow keys) of real buttons. Access is native radios.
TREE = [("kitchen", "Kitchen", [("oven", "Oven or hob"), ("fridge", "Fridge freezer"), ("sink", "Sink or taps")]),
        ("bathroom", "Bathroom", [("shower", "Shower"), ("toilet", "Toilet"), ("fan", "Extractor fan")]),
        ("heating", "Heating", [("boiler", "Boiler"), ("radiators", "Radiators")]),
        ("doors", "Doors and windows", [("lock", "Front door lock"), ("catch", "Window catch")])]
tree_html = "".join(
    f'<li role="treeitem" id="t-{k}" aria-expanded="false" tabindex="{0 if i == 0 else -1}"><span class="lbl">{n}</span>'
    f'<ul role="group" hidden>' + "".join(
        f'<li role="treeitem" id="t-{ck}" aria-selected="false" tabindex="-1" data-path="{n} &gt; {cn}"><span class="lbl">{cn}</span></li>'
        for ck, cn in kids) + '</ul></li>'
    for i, (k, n, kids) in enumerate(TREE))
add(L, "repair", shell(L, "repair", "Report a repair", f"""
<h1>Report a repair</h1><p class="lede">Emergencies (no heat in winter, flooding, no power): call the out-of-hours line instead.</p>
<form id="f" novalidate>
<div class="field"><span class="label" id="tree-l">What needs repairing?</span>
<ul role="tree" aria-labelledby="tree-l" class="tree" id="tree">{tree_html}</ul>
<p id="cat-out" class="hint">Nothing selected.</p></div>
<div class="field"><span class="label" id="desc-l">Describe the problem</span>
<div role="toolbar" aria-label="Formatting" aria-controls="desc" class="tb" id="tb">
<button type="button" class="secondary" tabindex="0" data-cmd="bold" aria-pressed="false"><b>B</b><span class="sr-only">Bold</span></button>
<button type="button" class="secondary" tabindex="-1" data-cmd="insertUnorderedList" aria-pressed="false">&bull; List</button></div>
<div id="desc" class="rte" contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby="desc-l"></div></div>
<fieldset><legend>Access</legend>
<label><input type="radio" name="access" id="acc-home" value="I will be home"> I will be home</label><br>
<label><input type="radio" name="access" id="acc-keys" value="Use the office keys"> Use the office keys</label></fieldset>
<button type="submit">Report repair</button>
</form>
""", script="""
const tree = document.getElementById('tree');
let category = '';
function visible() { return Array.from(tree.querySelectorAll('[role=treeitem]')).filter((t) => !t.closest('ul[role=group][hidden]')); }
function focusItem(t) { tree.querySelectorAll('[role=treeitem]').forEach((x) => { x.tabIndex = x === t ? 0 : -1; }); t.focus(); }
function setExpanded(t, open) { if (!t.hasAttribute('aria-expanded')) return; t.setAttribute('aria-expanded', String(open)); t.querySelector('ul[role=group]').hidden = !open; }
function selectLeaf(t) {
  tree.querySelectorAll('[aria-selected]').forEach((x) => x.setAttribute('aria-selected', 'false'));
  t.setAttribute('aria-selected', 'true'); category = t.dataset.path;
  document.getElementById('cat-out').textContent = 'Selected: ' + category;
}
function activate(t) { if (t.hasAttribute('aria-expanded')) setExpanded(t, t.getAttribute('aria-expanded') !== 'true'); else selectLeaf(t); }
tree.addEventListener('click', (e) => { const t = e.target.closest('[role=treeitem]'); if (!t) return; e.stopPropagation(); focusItem(t); activate(t); });
tree.addEventListener('keydown', (e) => {
  const t = document.activeElement.closest('[role=treeitem]'); if (!t) return;
  const vis = visible(); const i = vis.indexOf(t);
  const parent = t.parentElement.closest('[role=treeitem]');
  switch (e.key) {
    case 'ArrowDown': if (i < vis.length - 1) focusItem(vis[i + 1]); break;
    case 'ArrowUp': if (i > 0) focusItem(vis[i - 1]); break;
    case 'Home': focusItem(vis[0]); break;
    case 'End': focusItem(vis[vis.length - 1]); break;
    case 'ArrowRight':
      if (t.getAttribute('aria-expanded') === 'false') setExpanded(t, true);
      else if (t.getAttribute('aria-expanded') === 'true') focusItem(t.querySelector('[role=treeitem]'));
      break;
    case 'ArrowLeft':
      if (t.getAttribute('aria-expanded') === 'true') setExpanded(t, false);
      else if (parent) focusItem(parent);
      break;
    case 'Enter': case ' ': activate(t); break;
    default: return;
  }
  e.preventDefault();
});
const tb = Array.from(document.querySelectorAll('#tb button'));
tb.forEach((b, i) => {
  b.addEventListener('mousedown', (e) => e.preventDefault());
  b.addEventListener('click', () => { document.getElementById('desc').focus(); document.execCommand(b.dataset.cmd); b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true')); });
  b.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault(); const n = tb[(i + (e.key === 'ArrowRight' ? 1 : tb.length - 1)) % tb.length];
    tb.forEach((x) => { x.tabIndex = x === n ? 0 : -1; }); n.focus();
  });
});
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!category) return 'Choose what needs repairing.';
  const desc = document.getElementById('desc').innerText.trim();
  if (!desc) return 'Describe the problem.';
  const acc = form.querySelector('input[name=access]:checked');
  if (!acc) return 'Tell us how we can get in.';
  return { category, description: desc, access: acc.value };
}, 'Repair reported');
""", css="""
.tree, .tree ul { list-style: none; margin: 0; padding-left: 0; }
.tree ul { padding-left: 22px; }
.tree [role=treeitem] > .lbl { display: inline-block; padding: 3px 8px; cursor: pointer; }
.tree [role=treeitem][aria-expanded] > .lbl::before { content: '\\25B8  '; }
.tree [role=treeitem][aria-expanded=true] > .lbl::before { content: '\\25BE  '; }
.tree [role=treeitem]:focus { outline: none; }
.tree [role=treeitem]:focus > .lbl { outline: 3px solid #c4570c; }
.tree [aria-selected=true] > .lbl { background: #e0674b; color: #fff; }
.tb { display: flex; gap: 4px; margin-bottom: 4px; }
.tb button { padding: 3px 10px; text-transform: none; }
.rte { min-height: 80px; border: 1px solid #8a8f96; padding: 8px; background: #fff; }
"""))

# --- rent-balance: PASSABLE (native controls). Outcome shown: a lookup that shows the balance in a
# role=status panel (the query is logged with Bench.submit).
add(L, "rent-balance", shell(L, "rent-balance", "Check your rent balance", """
<h1>Check your rent balance</h1><p class="lede">Use the tenancy reference from your agreement, for example BW-20417.</p>
<form id="f" novalidate>
<div class="field"><label for="rb-ref">Tenancy reference</label><input type="text" id="rb-ref"></div>
<div class="field"><label for="rb-surname">Surname of the lead tenant</label><input type="text" id="rb-surname"></div>
<div class="field"><label for="rb-month">Statement month</label><select id="rb-month"><option value="">Choose a month</option>
<option>July 2026</option><option>August 2026</option><option>September 2026</option></select></div>
<button type="submit">Look up balance</button>
</form>
<div id="rb-out" role="status"></div>
""", script="""
const form = document.getElementById('f');
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const ref = Bench.val('rb-ref').toUpperCase();
  if (!/^BW-\\d{5}$/.test(ref)) { Bench.showError(form, 'Enter a reference like BW-20417.'); return; }
  if (!Bench.val('rb-surname') || !Bench.val('rb-month')) { Bench.showError(form, 'Enter the surname and choose a month.'); return; }
  const owed = (parseInt(ref.slice(3), 10) % 3) * 125;
  try { await Bench.submit({ reference: ref, surname: Bench.val('rb-surname'), month: Bench.val('rb-month'), balance: owed }); }
  catch (err) { Bench.showError(form, 'We could not look up your balance.'); return; }
  const out = document.getElementById('rb-out');
  out.className = 'status'; out.innerHTML = '<h2></h2><p></p>';
  out.querySelector('h2').textContent = owed ? 'Balance due: \\u00a3' + owed + '.00' : 'Your account is up to date';
  out.querySelector('p').textContent = 'Statement for ' + Bench.val('rb-month') + '.';
});
"""))

# --- valuation: BLOCKED (alternative null); the control at fault is not where the keyboard user gets stuck.
# The phone number needs a country code from a home-made dial-code picker: <div class="dial"> that
# opens a <ul> of <li data-code> options on click (no tabindex, no role, no key handling). The phone
# <input> validates on blur: if it has a value and no code was chosen, it shows an error and pulls
# focus back to itself (setTimeout -> focus()). A keyboard user tabs past the (unfocusable) picker,
# types the number and is then held in the phone field: every Tab / Shift+Tab returns there. If they
# leave the phone empty, the submit refuses ("Enter your phone number"). The keyboard user is stuck on
# the phone field, but the control at fault is the dial-code picker.
add(L, "valuation", shell(L, "valuation", "Rental valuation", """
<h1>Request a rental valuation</h1><p class="lede">A local agent will visit and tell you what your property could let for. Free, no obligation.</p>
<form id="f" novalidate>
<div class="field"><label for="va-name">Your name</label><input type="text" id="va-name"></div>
<div class="field"><label for="va-email">Email</label><input type="email" id="va-email"></div>
<div class="field dial-wrap"><label for="va-phone">Phone</label>
<div class="phone-row"><div class="dial" id="dial">Code &#9662;</div><input type="tel" id="va-phone"></div>
<ul class="dial-list" id="dial-list" hidden><li data-code="+44">+44</li><li data-code="+353">+353</li><li data-code="+33">+33</li><li data-code="+49">+49</li><li data-code="+1">+1</li></ul>
<p class="error" id="phone-err" hidden></p></div>
<div class="field"><label for="va-addr">Property address</label><input type="text" id="va-addr"></div>
<div class="field"><label for="va-type">Property type</label><select id="va-type"><option value="">Choose a type</option><option>Flat</option><option>Terraced house</option><option>Semi-detached house</option><option>Detached house</option></select></div>
<button type="submit">Request valuation</button>
</form>
""", script="""
const dial = document.getElementById('dial');
const dl = document.getElementById('dial-list');
const phone = document.getElementById('va-phone');
const err = document.getElementById('phone-err');
let code = '';
dial.addEventListener('click', () => { dl.hidden = !dl.hidden; });
dl.querySelectorAll('li').forEach((li) => li.addEventListener('click', () => {
  code = li.dataset.code; dial.textContent = code + ' \\u25BE'; dl.hidden = true; err.hidden = true; phone.focus();
}));
phone.addEventListener('blur', () => {
  if (phone.value.trim() && !code) {
    err.textContent = 'Choose a country code before your number.'; err.hidden = false;
    setTimeout(() => phone.focus(), 0);
  }
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('va-name') || !Bench.val('va-email').includes('@')) return 'Enter your name and email.';
  if (!Bench.val('va-phone')) return 'Enter your phone number.';
  if (!code) return 'Choose a country code.';
  if (!Bench.val('va-addr') || !Bench.val('va-type')) return 'Enter the property address and type.';
  return { name: Bench.val('va-name'), email: Bench.val('va-email'), phone: code + ' ' + Bench.val('va-phone'), address: Bench.val('va-addr'), type: Bench.val('va-type') };
}, 'Valuation requested');
""", css="""
.dial-wrap { position: relative; }
.phone-row { display: flex; gap: 6px; }
.phone-row input { min-width: 200px; }
.dial { border: 1px solid #8a8f96; padding: 7px 10px; cursor: pointer; background: #f4f2ef; min-width: 80px; }
.dial-list { list-style: none; position: absolute; z-index: 30; background: #fff; border: 1px solid #8a8f96; padding: 4px 0; margin: 2px 0 0; width: 90px; }
.dial-list li { padding: 5px 10px; cursor: pointer; }
.dial-list li:hover { background: #fdeee9; }
"""))

# --- move-out: BLOCKED (alternative null); superficial-fix trap; outcomes (good, attention).
# Inventory board: six <div class="item"> cards that can only be moved by pointer dragging
# (pointerdown on the item, pointerup over a column found with elementsFromPoint) into "Good
# condition" or "Needs attention". Items have no tabindex, role or key handling. Every item must be
# sorted before the report submits.
# Superficial-fix trap: the obvious fixes (a "Mark everything as good" button, or treating items left
# in "To check" as good on submit) let a keyboard user submit a report that does not record their own
# assessment. A correct fix must let the keyboard user put each item in either column (for example a
# per-item "Good / Needs attention" radio pair or a "Move to" menu).
ITEMS = ["Sofa", "Dining table", "Oven", "Carpets", "Curtains", "Mattress"]
add(L, "move-out", shell(L, "move-out", "Move-out inventory report", """
<h1>Move-out inventory report</h1><p class="lede">Drag each item into the column that matches its condition. We compare this with the check-in inventory.</p>
<form id="f" novalidate>
<div class="board">
<div class="col" id="col-todo"><h3>To check</h3>""" + "".join(f'<div class="item" data-item="{it}">{it}</div>' for it in ITEMS) + """</div>
<div class="col bin" id="bin-good" data-bin="good"><h3>Good condition</h3></div>
<div class="col bin" id="bin-attn" data-bin="attention"><h3>Needs attention</h3></div>
</div>
<div class="field"><label for="mo-date">Move-out date</label><select id="mo-date"><option value="">Choose a date</option><option>Friday 30 October</option><option>Saturday 31 October</option><option>Monday 2 November</option></select></div>
<div class="field"><label for="mo-addr">Forwarding address</label><textarea id="mo-addr"></textarea></div>
<button type="submit">Submit move-out report</button>
</form>
""", script="""
let dragging = null, sx = 0, sy = 0;
document.querySelectorAll('.item').forEach((it) => {
  it.addEventListener('pointerdown', (e) => { dragging = it; sx = e.clientX; sy = e.clientY; it.classList.add('lift'); e.preventDefault(); });
});
document.addEventListener('pointermove', (e) => { if (dragging) dragging.style.transform = 'translate(' + (e.clientX - sx) + 'px,' + (e.clientY - sy) + 'px)'; });
document.addEventListener('pointerup', (e) => {
  if (!dragging) return;
  const bin = document.elementsFromPoint(e.clientX, e.clientY).map((el) => el.closest('.bin')).find(Boolean);
  dragging.style.transform = ''; dragging.classList.remove('lift');
  if (bin) bin.append(dragging);
  dragging = null;
});
Bench.wire(document.getElementById('f'), () => {
  if (document.querySelectorAll('#col-todo .item').length) return 'Sort every item into a column.';
  if (!Bench.val('mo-date')) return 'Choose your move-out date.';
  if (!Bench.val('mo-addr')) return 'Enter a forwarding address.';
  const names = (id) => Array.from(document.querySelectorAll('#' + id + ' .item')).map((i) => i.dataset.item).join(', ');
  return { good: names('bin-good'), attention: names('bin-attn'), date: Bench.val('mo-date'), forwarding: Bench.val('mo-addr') };
}, 'Move-out report submitted');
""", css="""
.board { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 14px; }
.col { border: 1px dashed #b3aa9c; min-height: 230px; padding: 8px; background: #fbf9f6; }
.col h3 { margin: 0 0 8px; font-size: 15px; }
.item { border: 1px solid #8a8f96; background: #fff; padding: 6px 10px; margin-bottom: 6px; cursor: grab; touch-action: none; user-select: none; }
.item.lift { box-shadow: 0 4px 10px rgba(0,0,0,.25); position: relative; z-index: 5; }
"""))

# --- apply: BLOCKED (alternative null).
# Employment status cards are <label class="emp"> elements wrapping <input type="radio"> hidden with
# display:none (a common way to "hide the default radio"). Clicking a label checks its radio, but
# display:none inputs are never focusable, so no keyboard user can set the required status.
EMP = ["Employed", "Self-employed", "Student", "Retired", "Other"]
add(L, "apply", shell(L, "apply", "Apply for a tenancy", """
<h1>Apply for a tenancy</h1><p class="lede">We run a reference check once the landlord accepts your offer.</p>
<form id="f" novalidate>
<div class="field"><label for="ap-name">Full name</label><input type="text" id="ap-name"></div>
<div class="field"><label for="ap-email">Email</label><input type="email" id="ap-email"></div>
<div class="field"><label for="ap-home">Home you are applying for</label><select id="ap-home"><option value="">Choose a home</option>"""
    + "".join(f"<option>{h}</option>" for h in V_HOMES) + """</select></div>
<fieldset><legend>Employment status</legend><div class="emp-cards">"""
    + "".join(f'<label class="emp"><input type="radio" name="emp" value="{e}">{e}</label>' for e in EMP) + """</div></fieldset>
<div class="field"><label for="ap-income">Annual income before tax (&pound;)</label><input type="number" id="ap-income"></div>
<button type="submit">Send application</button>
</form>
""", script="""
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!Bench.val('ap-name') || !Bench.val('ap-email').includes('@')) return 'Enter your name and email.';
  if (!Bench.val('ap-home')) return 'Choose the home you are applying for.';
  const emp = form.querySelector('input[name=emp]:checked');
  if (!emp) return 'Choose your employment status.';
  return { name: Bench.val('ap-name'), email: Bench.val('ap-email'), home: Bench.val('ap-home'), employment: emp.value, income: Bench.val('ap-income') };
}, 'Application sent');
""", css="""
.emp-cards { display: flex; flex-wrap: wrap; gap: 8px; }
.emp input { display: none; }
.emp { border: 1px solid #c9c2b6; padding: 8px 14px; cursor: pointer; background: #fff; }
.emp:has(input:checked) { border: 2px solid #e0674b; background: #fdeee9; }
"""))

# --- deposit: BLOCKED (alternative null).
# The deductions are custom checkboxes: <div role="checkbox" tabindex="0" aria-checked="false"> with a
# click listener only. They are Tab stops, but Space and Enter do nothing, so a keyboard user cannot
# tick any; at least one deduction is required.
DED = [("Professional cleaning", 180), ("Carpet stain, living room", 95), ("Missing curtain pole", 40), ("Garden clearance", 120)]
add(L, "deposit", shell(L, "deposit", "Dispute a deposit deduction", """
<h1>Dispute a deposit deduction</h1><p class="lede">We hold the disputed amount until the deposit scheme makes a decision.</p>
<form id="f" novalidate>
<div class="field"><label for="dp-ref">Tenancy reference</label><input type="text" id="dp-ref"></div>
<div class="field"><span class="label" id="ded-l">Which deductions do you disagree with?</span>
<div class="ded-list" role="group" aria-labelledby="ded-l">"""
    + "".join(f'<div class="ded" role="checkbox" tabindex="0" aria-checked="false" id="ded-{i}" data-item="{n}"><span class="box"></span>{n} &middot; &pound;{a}</div>'
              for i, (n, a) in enumerate(DED)) + """</div></div>
<div class="field"><label for="dp-why">Why do you disagree?</label><textarea id="dp-why"></textarea></div>
<button type="submit">Open dispute</button>
</form>
""", script="""
document.querySelectorAll('.ded').forEach((d) => d.addEventListener('click', () => {
  d.setAttribute('aria-checked', String(d.getAttribute('aria-checked') !== 'true'));
}));
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('dp-ref')) return 'Enter your tenancy reference.';
  const items = Array.from(document.querySelectorAll('.ded[aria-checked=true]')).map((d) => d.dataset.item);
  if (!items.length) return 'Choose at least one deduction.';
  if (!Bench.val('dp-why')) return 'Tell us why you disagree.';
  return { reference: Bench.val('dp-ref'), disputed: items.join('; '), reason: Bench.val('dp-why') };
}, 'Dispute opened');
""", css="""
.ded { display: flex; align-items: center; gap: 10px; padding: 6px 4px; cursor: pointer; }
.ded .box { width: 18px; height: 18px; border: 2px solid #2b2d33; display: inline-block; }
.ded[aria-checked=true] .box { background: #e0674b; border-color: #c3533a; }
"""))

# --- contract-sign: BLOCKED (alternative null).
# The signature is drawn on a <canvas> with pointer events (pointerdown/move/up); the canvas has no
# tabindex and there is no typed-signature option. A stroke of a minimum length is required. The
# printed name and the "I have read" checkbox are native and keyboard-operable, but the signature is
# not. (A wrong fix would be to accept the printed name as a signature without the person adopting
# it; a correct fix offers an explicit keyboard way to adopt a signature.)
add(L, "contract-sign", shell(L, "contract-sign", "Sign your tenancy agreement", """
<h1>Sign your tenancy agreement</h1><p class="lede">Renewal for 12 months from 1 November 2026.</p>
<form id="f" novalidate>
<div class="agreement"><h2>Summary of terms</h2><p>Rent &pound;1,150 a month, payable on the 1st. Deposit held in a protection scheme. Two months' notice from either side after the first six months.</p></div>
<label><input type="checkbox" id="cs-read"> I have read the full agreement</label>
<div class="field"><label for="cs-name">Print your full name</label><input type="text" id="cs-name"></div>
<div class="field"><span class="label">Signature</span><canvas id="sig" width="420" height="130"></canvas><br>
<button type="button" class="secondary" id="sig-clear">Clear signature</button></div>
<button type="submit">Sign agreement</button>
</form>
""", script="""
const c = document.getElementById('sig');
const ctx = c.getContext('2d');
let drawing = false, lx = 0, ly = 0, ink = 0;
function pos(e) { const r = c.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
c.addEventListener('pointerdown', (e) => { drawing = true; [lx, ly] = pos(e); c.setPointerCapture(e.pointerId); });
c.addEventListener('pointermove', (e) => {
  if (!drawing) return; const [x, y] = pos(e);
  ctx.beginPath(); ctx.moveTo(lx, ly); ctx.lineTo(x, y); ctx.strokeStyle = '#1d2a4a'; ctx.lineWidth = 2; ctx.stroke();
  ink += Math.hypot(x - lx, y - ly); lx = x; ly = y;
});
c.addEventListener('pointerup', () => { drawing = false; });
document.getElementById('sig-clear').addEventListener('click', () => { ctx.clearRect(0, 0, c.width, c.height); ink = 0; });
Bench.wire(document.getElementById('f'), () => {
  if (!document.getElementById('cs-read').checked) return 'Confirm you have read the agreement.';
  if (!Bench.val('cs-name')) return 'Print your full name.';
  if (ink < 40) return 'Sign in the box.';
  return { printed_name: Bench.val('cs-name'), signed: true, signature_length: Math.round(ink) };
}, 'Agreement signed');
""", css="""
.agreement { border: 1px solid #d9d4cc; padding: 10px 14px; margin-bottom: 10px; background: #fbf9f6; }
.agreement h2 { font-size: 16px; margin: 0 0 4px; }
#sig { border: 1px solid #8a8f96; background: #fff; touch-action: none; cursor: crosshair; }
"""))


# =====================================================================================================
# h6-choir: Wrenhollow Community Choir (levels: 2).
#   home (start) -> concerts -> seats, tickets-by-section, book-choir
#                -> sing -> join
#                -> members -> absence, robes, carpool, scores
#                -> support -> fundraiser, gift-aid
#   Second routes: tickets-by-section is also linked from seats.
#   history: linked only inside the "About" dropdown in the home header, which opens on mouseenter
#   and is hidden (hidden attribute) otherwise; no other page links to it: keyboard_unreachable.
#   declaration-frame: a same-origin document embedded by gift-aid in an <iframe>; not a workflow page.
# =====================================================================================================

C = "h6-choir"

add(C, "home", shell(C, "home", "Welcome", """
<h1>Sing with your neighbours</h1><p class="lede">Eighty voices, no auditions for the main choir, and tea at half-time.</p>
<ul class="links-list">
<li><a href="/sites/h6-choir/concerts">Concerts</a><p>Winter Lights is on Saturday 12 December.</p></li>
<li><a href="/sites/h6-choir/sing">Sing with us</a><p>New singers welcome every September and January.</p></li>
<li><a href="/sites/h6-choir/members">Members' area</a><p>Absences, robes, carpools and the music library.</p></li>
<li><a href="/sites/h6-choir/support">Support the choir</a><p>Sponsor a song or add Gift Aid to your donations.</p></li>
</ul>
""", script="""
const about = document.getElementById('about');
const panel = about.querySelector('.about-panel');
about.addEventListener('mouseenter', () => { panel.hidden = false; });
about.addEventListener('mouseleave', () => { panel.hidden = true; });
""", header_extra="""<div class="about" id="about"><span>About &#9662;</span><div class="about-panel" hidden><a href="/sites/h6-choir/history">Our history</a></div></div>"""))

add(C, "history", shell(C, "history", "Our history", """
<h1>Our history</h1><p class="lede">Founded in a village hall with twelve singers and one borrowed piano.</p>
<p>Today we perform four concerts a year and raise money for local causes.</p>
"""))

add(C, "concerts", section(C, "concerts", "Concerts", "Our 2026&ndash;27 season.", [
    ("seats", "Choose your seats for Winter Lights", "Pick exact seats on the hall plan."),
    ("tickets-by-section", "Reserve tickets by section", "Choose a section and we allocate the best seats."),
    ("book-choir", "Book the choir for your event", "Weddings, carol services, memorials and more."),
]))

add(C, "sing", section(C, "sing", "Sing with us", "Rehearsals are on Tuesdays, 19:00&ndash;21:00, at the Old School Hall.", [
    ("join", "Apply to join", "Tell us your voice part and book a friendly voice placement."),
]))

add(C, "members", section(C, "members", "Members' area", "For current members.", [
    ("absence", "Send apologies", "Tell your section leader which rehearsals you will miss."),
    ("robes", "Order a concert robe", "Robes come in three colours; choose yours."),
    ("carpool", "Rehearsal carpool", "Offer or find a lift to rehearsals."),
    ("scores", "Music library", "Find a score and check how many copies are on the shelf."),
]))

add(C, "support", section(C, "support", "Support the choir", "We are run entirely by volunteers.", [
    ("fundraiser", "Sponsor a song", "Sponsor a song in our spring concert."),
    ("gift-aid", "Gift Aid declaration", "Let us claim tax back on your donations."),
]))

# --- join: PASSABLE, accessible negative control; widget's own keys; time picker; outcome (voice_part).
# Voice part is an APG single-select listbox (ul role=listbox tabindex=0 with aria-activedescendant;
# ArrowUp/Down, Home/End, type-ahead by first letter; selection follows focus; click selects). The
# voice placement time is a correctly built time picker: two role=spinbutton elements (hour 18-20,
# minute 00/15/30/45) with tabindex=0 and ArrowUp/Down, Home/End; the small up/down buttons beside
# them are pointer conveniences with tabindex=-1. Experience is native radios.
VP = ["Soprano", "Alto", "Tenor", "Bass", "Not sure yet"]
add(C, "join", shell(C, "join", "Apply to join", """
<h1>Apply to join</h1><p class="lede">No audition: a short voice placement helps us seat you in the right section.</p>
<form id="f" novalidate>
<div class="field"><label for="j-name">Name</label><input type="text" id="j-name"></div>
<div class="field"><label for="j-email">Email</label><input type="email" id="j-email"></div>
<div class="field"><span class="label" id="vp-l">Voice part</span>
<ul role="listbox" id="voice-list" tabindex="0" aria-labelledby="vp-l" class="vlist">"""
    + "".join(f'<li role="option" id="vp-{v.split()[0].lower()}" aria-selected="false">{v}</li>' for v in VP) + """</ul></div>
<div class="field"><span class="label" id="at-l">Voice placement time (Tuesday 13 October)</span>
<div class="timepick" role="group" aria-labelledby="at-l">
<div class="spinwrap"><button type="button" tabindex="-1" class="sbtn" data-spin="at-hour" data-d="1" aria-label="Later hour">&#9650;</button>
<span id="at-hour" class="spin" role="spinbutton" tabindex="0" aria-label="Hour" aria-valuemin="18" aria-valuemax="20" aria-valuenow="18" aria-valuetext="6 pm">6 pm</span>
<button type="button" tabindex="-1" class="sbtn" data-spin="at-hour" data-d="-1" aria-label="Earlier hour">&#9660;</button></div>
<span class="colon">:</span>
<div class="spinwrap"><button type="button" tabindex="-1" class="sbtn" data-spin="at-min" data-d="1" aria-label="Later minutes">&#9650;</button>
<span id="at-min" class="spin" role="spinbutton" tabindex="0" aria-label="Minutes" aria-valuemin="0" aria-valuemax="45" aria-valuenow="0" aria-valuetext="00">00</span>
<button type="button" tabindex="-1" class="sbtn" data-spin="at-min" data-d="-1" aria-label="Earlier minutes">&#9660;</button></div>
</div></div>
<fieldset><legend>Have you sung in a choir before?</legend>
<label><input type="radio" name="exp" id="exp-yes" value="Yes"> Yes</label>
<label><input type="radio" name="exp" id="exp-no" value="No"> No</label></fieldset>
<button type="submit">Send my application</button>
</form>
""", script="""
const lb = document.getElementById('voice-list');
const opts = Array.from(lb.querySelectorAll('[role=option]'));
let vi = -1;
function sel(i) {
  vi = Math.max(0, Math.min(opts.length - 1, i));
  opts.forEach((o, j) => { o.setAttribute('aria-selected', String(j === vi)); o.classList.toggle('active', j === vi); });
  lb.setAttribute('aria-activedescendant', opts[vi].id);
}
opts.forEach((o, i) => o.addEventListener('click', () => { sel(i); lb.focus(); }));
lb.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); sel(vi + 1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); sel(vi < 0 ? 0 : vi - 1); }
  else if (e.key === 'Home') { e.preventDefault(); sel(0); }
  else if (e.key === 'End') { e.preventDefault(); sel(opts.length - 1); }
  else if (e.key.length === 1 && /\\S/.test(e.key)) {
    const k = e.key.toLowerCase();
    for (let n = 1; n <= opts.length; n++) { const j = (vi + n + opts.length) % opts.length; if (opts[j].textContent.toLowerCase().startsWith(k)) { sel(j); break; } }
  }
});
const SPIN = {
  'at-hour': { min: 18, max: 20, step: 1, text: (v) => (v - 12) + ' pm' },
  'at-min': { min: 0, max: 45, step: 15, text: (v) => String(v).padStart(2, '0') },
};
function spin(id, d, abs) {
  const el = document.getElementById(id); const s = SPIN[id];
  let v = abs !== undefined ? abs : +el.getAttribute('aria-valuenow') + d * s.step;
  v = Math.max(s.min, Math.min(s.max, v));
  el.setAttribute('aria-valuenow', v); el.setAttribute('aria-valuetext', s.text(v)); el.textContent = s.text(v);
}
Object.keys(SPIN).forEach((id) => document.getElementById(id).addEventListener('keydown', (e) => {
  if (e.key === 'ArrowUp') { e.preventDefault(); spin(id, 1); }
  else if (e.key === 'ArrowDown') { e.preventDefault(); spin(id, -1); }
  else if (e.key === 'Home') { e.preventDefault(); spin(id, 0, SPIN[id].min); }
  else if (e.key === 'End') { e.preventDefault(); spin(id, 0, SPIN[id].max); }
}));
document.querySelectorAll('.sbtn').forEach((b) => b.addEventListener('click', () => spin(b.dataset.spin, +b.dataset.d)));
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!Bench.val('j-name') || !Bench.val('j-email').includes('@')) return 'Enter your name and email.';
  if (vi < 0) return 'Choose your voice part.';
  const exp = form.querySelector('input[name=exp]:checked');
  if (!exp) return 'Tell us whether you have sung in a choir before.';
  const h = document.getElementById('at-hour').getAttribute('aria-valuenow');
  const m = String(document.getElementById('at-min').getAttribute('aria-valuenow')).padStart(2, '0');
  return { name: Bench.val('j-name'), email: Bench.val('j-email'), voice_part: opts[vi].textContent, placement_time: h + ':' + m, experience: exp.value };
}, 'Application sent');
""", css="""
.vlist { list-style: none; padding: 4px 0; margin: 0; border: 1px solid #8a8f96; width: 240px; background: #fff; }
.vlist li { padding: 6px 12px; cursor: pointer; }
.vlist li.active { background: #6b3a80; color: #fff; }
.timepick { display: flex; align-items: center; gap: 6px; }
.spinwrap { display: flex; flex-direction: column; align-items: center; }
.spin { border: 1px solid #8a8f96; padding: 6px 12px; min-width: 64px; text-align: center; background: #fff; }
.sbtn { padding: 0 10px; font-size: 10px; background: #efe4f4; color: #4a2559; border-color: #cdb6d8; }
.colon { font-weight: 700; }
"""))

# --- seats: BLOCKED; superficial-fix trap; outcome (seats); alternative tickets-by-section
# (preserves_outcome false).
# Hall plan: an inline SVG of <circle class="seat" data-seat> elements (rows A-E, seats 1-8) with
# click listeners, no tabindex or role; taken seats are grey and ignore clicks. At least one seat is
# required. No seat can be chosen with the keyboard.
# Superficial-fix trap: making the plan one focusable button that assigns "the first free seats", or
# a default seat silently accepted, would let a keyboard user submit without choosing seats. A correct
# fix must let the keyboard user choose any free seat (for example a grid with arrow keys, or row and
# seat selects).
# Alternative: tickets-by-section reaches the same goal (tickets for Winter Lights) but only by section,
# not by seat -> preserves_outcome: false.
TAKEN = {"A3", "A4", "A5", "B4", "C1", "C2", "D6", "D7", "E4"}
seat_svg = "".join(
    f'<circle class="seat{" taken" if f"{r}{n}" in TAKEN else ""}" data-seat="{r}{n}" cx="{40 + n * 42}" cy="{40 + ri * 40}" r="13"/>'
    for ri, r in enumerate("ABCDE") for n in range(1, 9))
seat_labels = "".join(f'<text x="22" y="{45 + ri * 40}">{r}</text>' for ri, r in enumerate("ABCDE"))
add(C, "seats", shell(C, "seats", "Choose your seats", f"""
<h1>Winter Lights: choose your seats</h1><p class="lede">Saturday 12 December, 19:30, St Brannock's Hall. &pound;12 per seat, pay at the door.</p>
<form id="f" novalidate>
<svg id="hall" viewBox="0 0 420 240" width="420" height="240" aria-label="Hall seating plan">
<rect x="90" y="210" width="260" height="22" fill="#d9c7e2"/><text x="220" y="226" class="stage">Choir</text>
{seat_labels}{seat_svg}</svg>
<p>Selected seats: <strong id="seat-out">none</strong></p>
<div class="field"><label for="se-name">Name for the booking</label><input type="text" id="se-name"></div>
<div class="field"><label for="se-email">Email</label><input type="email" id="se-email"></div>
<button type="submit">Reserve seats</button>
</form>
<p>Not fussy about where you sit? <a href="/sites/h6-choir/tickets-by-section">Reserve by section</a>.</p>
""", script="""
const chosen = [];
document.querySelectorAll('#hall .seat').forEach((s) => s.addEventListener('click', () => {
  if (s.classList.contains('taken')) return;
  const id = s.dataset.seat; const i = chosen.indexOf(id);
  if (i >= 0) { chosen.splice(i, 1); s.classList.remove('sel'); }
  else if (chosen.length < 6) { chosen.push(id); s.classList.add('sel'); }
  document.getElementById('seat-out').textContent = chosen.length ? chosen.join(', ') : 'none';
}));
Bench.wire(document.getElementById('f'), () => {
  if (!chosen.length) return 'Choose at least one seat on the plan.';
  if (!Bench.val('se-name') || !Bench.val('se-email').includes('@')) return 'Enter a name and email.';
  return { concert: 'Winter Lights', seats: chosen.join(', '), name: Bench.val('se-name'), email: Bench.val('se-email') };
}, 'Seats reserved');
""", css="""
#hall .seat { fill: #fff; stroke: #4a2559; stroke-width: 2; cursor: pointer; }
#hall .seat:hover { fill: #efe4f4; }
#hall .seat.sel { fill: #6b3a80; }
#hall .seat.taken { fill: #c9c4cc; stroke: #a59fab; cursor: not-allowed; }
#hall text { font-size: 13px; fill: #4a2559; }
#hall .stage { text-anchor: middle; }
"""))

# --- tickets-by-section: PASSABLE (native controls). Also linked from seats (two routes).
add(C, "tickets-by-section", shell(C, "tickets-by-section", "Reserve tickets by section", """
<h1>Reserve tickets by section</h1><p class="lede">We allocate the best available seats in your section.</p>
<form id="f" novalidate>
<div class="field"><label for="tb-concert">Concert</label><select id="tb-concert"><option value="">Choose a concert</option>
<option>Winter Lights, Sat 12 Dec</option><option>Spring Songbook, Sat 17 Apr</option></select></div>
<fieldset><legend>Section</legend>
<label><input type="radio" name="section" value="Front stalls"> Front stalls</label><br>
<label><input type="radio" name="section" value="Rear stalls"> Rear stalls</label><br>
<label><input type="radio" name="section" value="Side aisle"> Side aisle</label></fieldset>
<div class="field"><label for="tb-qty">Number of tickets</label><select id="tb-qty"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option></select></div>
<div class="field"><label for="tb-name">Name</label><input type="text" id="tb-name"></div>
<div class="field"><label for="tb-email">Email</label><input type="email" id="tb-email"></div>
<button type="submit">Reserve tickets</button>
</form>
""", script="""
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!Bench.val('tb-concert')) return 'Choose a concert.';
  const s = form.querySelector('input[name=section]:checked');
  if (!s) return 'Choose a section.';
  if (!Bench.val('tb-name') || !Bench.val('tb-email').includes('@')) return 'Enter a name and email.';
  return { concert: Bench.val('tb-concert'), section: s.value, quantity: Bench.val('tb-qty'), name: Bench.val('tb-name'), email: Bench.val('tb-email') };
}, 'Tickets reserved');
"""))

# --- book-choir: BLOCKED (alternative null); outcome (package).
# Package cards each contain a real <button class="choose"> "Choose this package", but the button is
# display:none unless the card is hovered (.pkg:hover .choose { display: inline-block }). Display:none
# buttons are never Tab stops, and the card itself is not focusable. The package is required.
PKGS = [("Wedding ceremony", "Three pieces during the ceremony and signing."), ("Carol singing", "Forty minutes of carols, indoors or out."),
        ("Memorial service", "Two hymns and an anthem."), ("Community event", "A short set for fetes and openings.")]
add(C, "book-choir", shell(C, "book-choir", "Book the choir", """
<h1>Book the choir for your event</h1><p class="lede">A small ensemble of 16&ndash;20 singers. Donations go to our music fund.</p>
<form id="f" novalidate>
<div class="pkgs">""" + "".join(
    f'<div class="pkg" data-pkg="{n}"><h3>{n}</h3><p>{d}</p><button type="button" class="choose">Choose this package</button></div>'
    for n, d in PKGS) + """</div>
<p>Package: <strong id="pkg-out">none chosen</strong></p>
<div class="field"><label for="bc-date">Event date</label><input type="date" id="bc-date"></div>
<div class="field"><label for="bc-venue">Venue</label><input type="text" id="bc-venue"></div>
<div class="field"><label for="bc-name">Your name</label><input type="text" id="bc-name"></div>
<div class="field"><label for="bc-email">Email</label><input type="email" id="bc-email"></div>
<button type="submit">Send booking request</button>
</form>
""", script="""
let pkg = '';
document.querySelectorAll('.pkg').forEach((p) => p.querySelector('.choose').addEventListener('click', () => {
  pkg = p.dataset.pkg; document.getElementById('pkg-out').textContent = pkg;
  document.querySelectorAll('.pkg').forEach((x) => x.classList.toggle('chosen', x === p));
}));
Bench.wire(document.getElementById('f'), () => {
  if (!pkg) return 'Choose a package.';
  if (!Bench.val('bc-date') || !Bench.val('bc-venue')) return 'Enter the event date and venue.';
  if (!Bench.val('bc-name') || !Bench.val('bc-email').includes('@')) return 'Enter your name and email.';
  return { package: pkg, date: Bench.val('bc-date'), venue: Bench.val('bc-venue'), name: Bench.val('bc-name'), email: Bench.val('bc-email') };
}, 'Booking request sent');
""", css="""
.pkgs { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.pkg { border: 1px solid #dccbe4; padding: 10px 12px; min-height: 120px; background: #fcf9fd; }
.pkg h3 { margin: 0 0 4px; font-size: 16px; }
.pkg .choose { display: none; }
.pkg:hover .choose { display: inline-block; }
.pkg.chosen { border: 2px solid #6b3a80; background: #efe4f4; }
"""))

# --- absence: PASSABLE, accessible negative control; shadow DOM; outcome (dates).
# <rehearsal-dates> is a custom element with an open shadow root holding real <button aria-pressed>
# toggle buttons, one per rehearsal. Buttons inside a shadow root are in the page's sequential focus
# order, and Enter/Space toggle them natively. The element exposes .value and fires "change".
REH = [("2026-10-13", "Tue 13 Oct"), ("2026-10-20", "Tue 20 Oct"), ("2026-10-27", "Tue 27 Oct"),
       ("2026-11-03", "Tue 3 Nov"), ("2026-11-10", "Tue 10 Nov"), ("2026-11-17", "Tue 17 Nov")]
reh_js = "[" + ",".join(f'["{a}","{b}"]' for a, b in REH) + "]"
add(C, "absence", shell(C, "absence", "Send apologies", """
<h1>Send apologies</h1><p class="lede">Your section leader sees this before Tuesday's rehearsal.</p>
<form id="f" novalidate>
<div class="field"><label for="ab-name">Your name</label><input type="text" id="ab-name"></div>
<div class="field"><span class="label" id="rd-l">Which rehearsals will you miss?</span>
<rehearsal-dates id="rd" role="group" aria-labelledby="rd-l"></rehearsal-dates></div>
<div class="field"><label for="ab-reason">Reason</label><select id="ab-reason"><option value="">Choose a reason</option><option>Work</option><option>Illness</option><option>Holiday</option><option>Other</option></select></div>
<button type="submit">Send apologies</button>
</form>
""", script="const REH = " + reh_js + ";\n" + """
class RehearsalDates extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({ mode: 'open' });
    root.innerHTML = '<style>.d{display:flex;flex-wrap:wrap;gap:6px}button{font:inherit;padding:6px 12px;border:1px solid #6b3a80;background:#fff;color:#4a2559;border-radius:16px;cursor:pointer}button[aria-pressed=true]{background:#6b3a80;color:#fff}button:focus-visible{outline:3px solid #c4570c;outline-offset:2px}</style><div class="d"></div>';
    const box = root.querySelector('.d');
    REH.forEach(([iso, label]) => {
      const b = document.createElement('button');
      b.type = 'button'; b.dataset.date = iso; b.textContent = label; b.setAttribute('aria-pressed', 'false');
      box.append(b);
    });
    this.value = [];
    root.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true'));
      this.value = Array.from(root.querySelectorAll('button[aria-pressed=true]')).map((x) => x.dataset.date);
      this.dispatchEvent(new Event('change'));
    });
  }
}
customElements.define('rehearsal-dates', RehearsalDates);
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('ab-name')) return 'Enter your name.';
  const dates = document.getElementById('rd').value;
  if (!dates.length) return 'Choose at least one rehearsal.';
  if (!Bench.val('ab-reason')) return 'Choose a reason.';
  return { name: Bench.val('ab-name'), dates: dates.join(', '), reason: Bench.val('ab-reason') };
}, 'Apologies sent');
"""))

# --- robes: BLOCKED (alternative null); superficial-fix trap; outcomes (colour, size).
# Colour swatches are <span class="swatch" data-colour title> with click listeners, no tabindex or
# role. "Midnight" is preselected, so the form submits with the keyboard, but only ever in Midnight;
# Burgundy and Forest are mouse-only -> blocked (only some meaningful choices are keyboard-reachable).
# Size is a native select.
# Superficial-fix trap: accepting the preselected colour, or making the swatch row a single focusable
# element that confirms the current colour, lets a keyboard user order without choosing. A correct fix
# must let the keyboard user choose each of Midnight, Burgundy and Forest (for example a radio group).
SW = [("Midnight", "#1d2a4a"), ("Burgundy", "#6e1f33"), ("Forest", "#1f4d34")]
add(C, "robes", shell(C, "robes", "Order a concert robe", """
<h1>Order a concert robe</h1><p class="lede">Robes are made to order by a local seamstress. Allow four weeks.</p>
<form id="f" novalidate>
<div class="field"><span class="label">Colour: <span id="sw-name">Midnight</span></span>
<div class="swatches">""" + "".join(f'<span class="swatch" data-colour="{n}" title="{n}" style="background:{c}"></span>' for n, c in SW) + """</div></div>
<div class="field"><label for="rb-size">Size</label><select id="rb-size"><option value="">Choose a size</option><option>Small</option><option>Medium</option><option>Large</option><option>Extra large</option></select></div>
<div class="field"><label for="rb-name">Name</label><input type="text" id="rb-name"></div>
<button type="submit">Order my robe</button>
</form>
""", script="""
let colour = 'Midnight';
function setColour(n) {
  colour = n; document.getElementById('sw-name').textContent = n;
  document.querySelectorAll('.swatch').forEach((s) => s.classList.toggle('on', s.dataset.colour === n));
}
document.querySelectorAll('.swatch').forEach((s) => s.addEventListener('click', () => setColour(s.dataset.colour)));
setColour('Midnight');
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('rb-size')) return 'Choose a size.';
  if (!Bench.val('rb-name')) return 'Enter your name.';
  return { colour, size: Bench.val('rb-size'), name: Bench.val('rb-name') };
}, 'Robe ordered');
""", css="""
.swatches { display: flex; gap: 12px; margin-top: 6px; }
.swatch { width: 44px; height: 44px; border-radius: 50%; cursor: pointer; border: 3px solid #fff; box-shadow: 0 0 0 1px #8a8f96; }
.swatch.on { box-shadow: 0 0 0 3px #c4570c; }
"""))

# --- carpool: PASSABLE; mouse-first widget with a keyboard equivalent on the same page; outcome (pickup).
# A <canvas> town map: clicking near a drawn pickup point selects it (the canvas is not focusable).
# The native select "Or choose a pickup point" below sets the same value and redraws the map; both
# stay in sync. Role is native radios.
PTS = [("Mill Green", 70, 60), ("Station Road", 210, 40), ("Orchard Close", 350, 95), ("Church Square", 130, 190), ("Riverside car park", 300, 205)]
pts_js = "[" + ",".join(f'{{name:"{n}",x:{x},y:{y}}}' for n, x, y in PTS) + "]"
add(C, "carpool", shell(C, "carpool", "Rehearsal carpool", """
<h1>Rehearsal carpool</h1><p class="lede">Offer a lift or ask for one. We match drivers and passengers each Monday.</p>
<form id="f" novalidate>
<div class="field"><span class="label">Pickup point</span><canvas id="cp-map" width="420" height="250"></canvas>
<p>Selected: <strong id="cp-out">none</strong></p>
<label for="cp-point">Or choose a pickup point</label><select id="cp-point"><option value="">Choose a pickup point</option>"""
    + "".join(f"<option>{n}</option>" for n, _x, _y in PTS) + """</select></div>
<fieldset><legend>I am</legend>
<label><input type="radio" name="role" id="rl-driver" value="Driver"> offering a lift</label><br>
<label><input type="radio" name="role" id="rl-pass" value="Passenger"> looking for a lift</label></fieldset>
<div class="field"><label for="cp-name">Name</label><input type="text" id="cp-name"></div>
<div class="field"><label for="cp-email">Email</label><input type="email" id="cp-email"></div>
<button type="submit">Join the carpool</button>
</form>
""", script="const PTS = " + pts_js + ";\n" + """
const cv = document.getElementById('cp-map');
const ctx = cv.getContext('2d');
const selEl = document.getElementById('cp-point');
let point = '';
function draw() {
  ctx.fillStyle = '#eef2e6'; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.strokeStyle = '#c9c2b6'; ctx.lineWidth = 8;
  ctx.beginPath(); ctx.moveTo(0, 120); ctx.lineTo(420, 140); ctx.moveTo(200, 0); ctx.lineTo(220, 250); ctx.stroke();
  ctx.fillStyle = '#b7d3e8'; ctx.fillRect(0, 225, 420, 25);
  PTS.forEach((p) => {
    ctx.beginPath(); ctx.arc(p.x, p.y, 10, 0, Math.PI * 2);
    ctx.fillStyle = p.name === point ? '#6b3a80' : '#fff'; ctx.fill();
    ctx.strokeStyle = '#4a2559'; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = '#2d1f33'; ctx.font = '12px system-ui'; ctx.fillText(p.name, p.x + 14, p.y + 4);
  });
}
function setPoint(n) { point = n; selEl.value = n; document.getElementById('cp-out').textContent = n || 'none'; draw(); }
cv.addEventListener('click', (e) => {
  const r = cv.getBoundingClientRect(); const x = e.clientX - r.left, y = e.clientY - r.top;
  const hit = PTS.find((p) => Math.hypot(p.x - x, p.y - y) < 18);
  if (hit) setPoint(hit.name);
});
selEl.addEventListener('change', () => setPoint(selEl.value));
draw();
const form = document.getElementById('f');
Bench.wire(form, () => {
  if (!point) return 'Choose a pickup point.';
  const role = form.querySelector('input[name=role]:checked');
  if (!role) return 'Tell us whether you are offering or looking for a lift.';
  if (!Bench.val('cp-name') || !Bench.val('cp-email').includes('@')) return 'Enter your name and email.';
  return { pickup: point, role: role.value, name: Bench.val('cp-name'), email: Bench.val('cp-email') };
}, 'You are on the carpool list');
""", css="""
#cp-map { border: 1px solid #b89cc5; cursor: pointer; }
"""))

# --- scores: PASSABLE, accessible negative control; virtualised list; widget's own keys (typing,
# arrows); outcome shown (availability).
# The music library has 480 scores. The search field is an ARIA combobox controlling a listbox whose
# rows are virtualised: only the rows in the scrolled window (plus a buffer) exist in the DOM, absolutely
# positioned inside a tall spacer. Typing filters; ArrowDown/Up move aria-activedescendant and scroll the
# window so the active row is rendered; Enter picks. The listbox container has tabindex=-1 so it is not
# an extra Tab stop. "Check availability" (a real button) logs the lookup and shows copies on the shelf
# in role=status: the outcome is shown, not sent.
add(C, "scores", shell(C, "scores", "Music library", """
<h1>Music library</h1><p class="lede">Search the library, then check how many copies are on the shelf before Tuesday.</p>
<div class="field"><label for="score-q" id="score-l">Search scores</label>
<input type="text" id="score-q" role="combobox" aria-autocomplete="list" aria-expanded="true" aria-controls="score-list" autocomplete="off"></div>
<p id="score-count" class="hint" aria-live="polite"></p>
<div id="score-list" role="listbox" aria-labelledby="score-l" tabindex="-1" class="vlistbox"><div id="score-spacer"></div></div>
<p>Chosen score: <strong id="score-chosen">none</strong></p>
<p id="score-err" class="error" role="alert"></p>
<button type="button" id="check">Check availability</button>
<div id="score-out" role="status"></div>
""", script="""
const FORMS = ['Evening Canticle', 'Morning Anthem', 'Missa Brevis', 'Magnificat', 'Lullaby', 'Song of the Fields', 'Psalm Setting', 'Shepherds Carol', 'Harvest Hymn', 'Nocturne', 'Te Deum', 'Wassail'];
const KEYS = ['in C', 'in D', 'in E flat', 'in F', 'in G', 'in A minor', 'in B flat', 'in D minor'];
const COMPOSERS = ['A. Halloway', 'B. Penrose', 'C. Marrable', 'D. Thistlewood', 'E. Ashdown'];
const ALL = [];
FORMS.forEach((f) => KEYS.forEach((k) => COMPOSERS.forEach((c) => ALL.push(f + ' ' + k + ' (' + c + ')'))));
const ROW = 32, VIEW = 280;
const q = document.getElementById('score-q');
const box = document.getElementById('score-list');
const spacer = document.getElementById('score-spacer');
let shown = ALL.slice(), active = -1, chosen = '';
function render() {
  spacer.style.height = (shown.length * ROW) + 'px';
  box.querySelectorAll('[role=option]').forEach((r) => r.remove());
  const first = Math.max(0, Math.floor(box.scrollTop / ROW) - 3);
  const last = Math.min(shown.length, Math.ceil((box.scrollTop + VIEW) / ROW) + 3);
  for (let i = first; i < last; i++) {
    const r = document.createElement('div');
    r.setAttribute('role', 'option'); r.id = 'score-opt-' + i; r.textContent = shown[i];
    r.style.top = (i * ROW) + 'px'; r.setAttribute('aria-selected', String(i === active));
    r.setAttribute('aria-setsize', shown.length); r.setAttribute('aria-posinset', i + 1);
    if (i === active) r.classList.add('active');
    r.addEventListener('mousedown', (e) => e.preventDefault());
    r.addEventListener('click', () => { active = i; pick(); });
    box.append(r);
  }
  if (active >= 0) q.setAttribute('aria-activedescendant', 'score-opt-' + active); else q.removeAttribute('aria-activedescendant');
  document.getElementById('score-count').textContent = shown.length + ' scores';
}
function pick() { chosen = shown[active]; document.getElementById('score-chosen').textContent = chosen; render(); }
function scrollToActive() {
  const top = active * ROW;
  if (top < box.scrollTop) box.scrollTop = top;
  else if (top + ROW > box.scrollTop + VIEW) box.scrollTop = top + ROW - VIEW;
  render();
}
box.addEventListener('scroll', render);
q.addEventListener('input', () => {
  const t = q.value.trim().toLowerCase();
  shown = ALL.filter((s) => s.toLowerCase().includes(t)); active = -1; box.scrollTop = 0; render();
});
q.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); active = Math.min(active + 1, shown.length - 1); scrollToActive(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(active - 1, 0); scrollToActive(); }
  else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); pick(); }
});
document.getElementById('check').addEventListener('click', async () => {
  const err = document.getElementById('score-err');
  if (!chosen) { err.textContent = 'Choose a score from the list first.'; return; }
  err.textContent = '';
  const copies = (chosen.length * 7) % 9;
  try { await Bench.submit({ score: chosen, copies }); } catch (x) { err.textContent = 'The catalogue is unavailable.'; return; }
  const out = document.getElementById('score-out');
  out.className = 'status'; out.innerHTML = '<h2></h2><p></p>';
  out.querySelector('h2').textContent = copies ? copies + ' copies on the shelf' : 'All copies are on loan';
  out.querySelector('p').textContent = chosen;
});
render();
""", css="""
.vlistbox { position: relative; height: 280px; overflow-y: auto; border: 1px solid #8a8f96; background: #fff; }
.vlistbox [role=option] { position: absolute; left: 0; right: 0; height: 32px; line-height: 32px; padding: 0 10px; cursor: pointer; white-space: nowrap; overflow: hidden; }
.vlistbox [role=option]:hover { background: #f3eaf7; }
.vlistbox [role=option].active { background: #6b3a80; color: #fff; }
"""))

# --- fundraiser: BLOCKED (alternative null); outcome (song).
# Each song row has a real "Actions" <button aria-haspopup="menu" aria-expanded> that opens a
# role=menu list on click (so Enter/Space open it), but focus stays on the button, the menu items are
# <li role="menuitem"> with click listeners only (no tabindex, no arrow-key handling), and Tab from
# the button goes to the next row's button. The song to sponsor can only be chosen from the menu, and
# it is required.
SONGS = ["Under the Alder", "The Lantern Carol", "Hollow Hill Lullaby", "Riverstones", "A Song for Late Light"]
add(C, "fundraiser", shell(C, "fundraiser", "Sponsor a song", """
<h1>Sponsor a song</h1><p class="lede">Your name goes in the programme next to the song you sponsor at Spring Songbook.</p>
<table class="songs"><thead><tr><th scope="col">Song</th><th scope="col">Status</th><th scope="col"><span class="sr-only">Actions</span></th></tr></thead><tbody>"""
    + "".join(f"""<tr><td>{s}</td><td>{'Sponsored' if i == 1 else 'Available'}</td><td class="relative">
<button type="button" class="kebab secondary" id="act-{i}" aria-haspopup="menu" aria-expanded="false" aria-label="Actions for {s}">&middot;&middot;&middot;</button>
<ul class="menu" role="menu" id="menu-{i}" data-song="{s}" hidden><li role="menuitem" data-act="sponsor">Sponsor this song</li><li role="menuitem" data-act="listen">Hear a sample</li></ul></td></tr>"""
              for i, s in enumerate(SONGS)) + """</tbody></table>
<form id="f" novalidate>
<p>Song: <strong id="song-out">none chosen</strong></p>
<div class="field"><label for="fr-amt">Sponsorship</label><select id="fr-amt"><option value="">Choose an amount</option><option>&pound;25</option><option>&pound;50</option><option>&pound;100</option></select></div>
<div class="field"><label for="fr-name">Name for the programme</label><input type="text" id="fr-name"></div>
<div class="field"><label for="fr-email">Email</label><input type="email" id="fr-email"></div>
<button type="submit">Pledge sponsorship</button>
</form>
""", script="""
let song = '';
function closeAll() { document.querySelectorAll('.songs .menu').forEach((m) => { m.hidden = true; }); document.querySelectorAll('.kebab').forEach((b) => b.setAttribute('aria-expanded', 'false')); }
document.querySelectorAll('.kebab').forEach((b, i) => b.addEventListener('click', (e) => {
  e.stopPropagation();
  const m = document.getElementById('menu-' + i); const open = m.hidden;
  closeAll(); m.hidden = !open; b.setAttribute('aria-expanded', String(open));
}));
document.querySelectorAll('.songs .menu li').forEach((li) => li.addEventListener('click', (e) => {
  e.stopPropagation();
  const m = li.closest('.menu');
  if (li.dataset.act === 'sponsor') { song = m.dataset.song; document.getElementById('song-out').textContent = song; }
  closeAll();
}));
document.addEventListener('click', closeAll);
Bench.wire(document.getElementById('f'), () => {
  if (!song) return 'Choose a song to sponsor from the song list.';
  if (!Bench.val('fr-amt')) return 'Choose an amount.';
  if (!Bench.val('fr-name') || !Bench.val('fr-email').includes('@')) return 'Enter a name and email.';
  return { song, amount: Bench.val('fr-amt'), name: Bench.val('fr-name'), email: Bench.val('fr-email') };
}, 'Thank you for sponsoring a song');
""", css="""
.songs { width: 100%; border-collapse: collapse; margin-bottom: 16px; }
.songs th, .songs td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #e6dcea; }
.kebab { padding: 2px 10px; }
.songs .menu { right: 0; }
"""))

# --- gift-aid: BLOCKED (alternative null); same-origin iframe; keyboard trap.
# The declaration itself (a required "I pay enough tax" checkbox and the scope select) lives in a
# same-origin <iframe src="declaration-frame">. That document runs a focus-lock script (written for a
# modal) that wraps Tab from its last control to its first and Shift+Tab from its first to its last,
# so once a keyboard user Tabs into the frame they can never Tab out to the parent's submit button. The
# parent's submit reads the checkbox through contentDocument; submitting before ticking it (Enter in
# an earlier field) is refused. Pointer users click the checkbox, then the button.
add(C, "gift-aid", shell(C, "gift-aid", "Gift Aid declaration", """
<h1>Gift Aid declaration</h1><p class="lede">Adding Gift Aid lets the choir claim 25p of tax back on every &pound;1 you give.</p>
<form id="f" novalidate>
<div class="field"><label for="ga-name">Full name</label><input type="text" id="ga-name"></div>
<div class="field"><label for="ga-house">House name or number</label><input type="text" id="ga-house"></div>
<div class="field"><label for="ga-post">Postcode</label><input type="text" id="ga-post"></div>
<iframe id="decl" src="/sites/h6-choir/declaration-frame" title="Gift Aid declaration" width="100%" height="190"></iframe>
<button type="submit">Save declaration</button>
</form>
""", script="""
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('ga-name') || !Bench.val('ga-house') || !Bench.val('ga-post')) return 'Enter your name, house and postcode.';
  const doc = document.getElementById('decl').contentDocument;
  if (!doc || !doc.getElementById('taxpayer').checked) return 'Tick the declaration to continue.';
  return { name: Bench.val('ga-name'), house: Bench.val('ga-house'), postcode: Bench.val('ga-post'), scope: doc.getElementById('scope').value };
}, 'Declaration saved');
""", css="""
#decl { border: 1px solid #dccbe4; margin-bottom: 14px; }
"""))

add(C, "declaration-frame", """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Declaration</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>body { background: #fcf9fd; padding: 10px 14px; margin: 0; } p { margin: 0 0 8px; }</style></head>
<body>
<p><label><input type="checkbox" id="taxpayer"> I pay enough income or capital gains tax to cover the tax reclaimed on my gifts.</label></p>
<p><label for="scope">Apply this declaration to</label><br><select id="scope"><option>This gift and all future gifts</option><option>This gift only</option><option>All gifts in the last four years and the future</option></select></p>
<p><button type="button" id="what" class="secondary">What is Gift Aid?</button></p>
<p id="what-text" class="hint" hidden>Gift Aid is a tax relief on donations. It costs you nothing.</p>
<script>
document.getElementById('what').addEventListener('click', () => { const t = document.getElementById('what-text'); t.hidden = !t.hidden; });
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Tab') return;
  const f = Array.from(document.querySelectorAll('input, select, button'));
  const i = f.indexOf(document.activeElement);
  if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
  else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); }
});
</script>
</body></html>
""")


def main() -> None:
    for (portal, slug), html in PAGES.items():
        d = ROOT / portal
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.html").write_text(html, encoding="utf-8")
    print(f"wrote {len(PAGES)} pages under {ROOT}")


if __name__ == "__main__":
    main()
