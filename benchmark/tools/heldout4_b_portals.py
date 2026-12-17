"""heldout4, author b: three fictional portals for the Phase 4 held-out exploration set.

    h4-bikeshare  Riverline Bikes, a city bike-share (a dynamic application: panels that replace
                  each other, a client-side routed wizard, a virtually scrolled ride history)
    h4-dental     Harbourview Family Dental, a dental practice
    h4-cinema     The Lantern Picturehouse, an independent cinema

Every page below is designed from what such an organisation would plausibly put online. The
comment above each page states how it is built and why it carries its label:

  blocked   someone using only Tab, Shift+Tab, typing, arrows, Space, Enter and Escape cannot
            complete the task, while a mouse user can;
  passable  the task can be completed with the keyboard alone.

Labels live in benchmark/heldout4_b_truth.yaml and are proven by
backend/tests/test_heldout4_b_oracle.py. Nothing in the served HTML reveals a label.

Run:  python benchmark/tools/heldout4_b_portals.py
"""

from __future__ import annotations

import html
from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"


# ====================================================================================== helpers


def _page(portal: dict, title: str, body: str, script: str = "", style: str = "", bench: bool = True) -> str:
    """Wrap a page body in the portal's chrome. `@/` in body/script is the portal's URL prefix."""
    prefix = f"/sites/{portal['id']}/"
    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | {html.escape(portal['name'])}</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>{portal['css']}{style}</style>
</head>
<body>
{portal['header']}
<main id="main">
{body}
</main>
{portal['footer']}
{'<script src="/sites/_shared/bench.js"></script>' if bench else ''}
<script>
{script}
</script>
</body>
</html>
"""
    return out.replace("@/", prefix)


def _write(portal_id: str, slug: str, text: str) -> None:
    d = SITES / portal_id
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{slug}.html").write_text(text, encoding="utf-8")


def _links(items: list[tuple[str, str, str]]) -> str:
    """A list of section links: (slug, title, description)."""
    li = "\n".join(
        f'<li><a href="@/{s}">{html.escape(t)}</a><span class="hint"> {html.escape(d)}</span></li>' for s, t, d in items
    )
    return f'<ul class="section-links">\n{li}\n</ul>'


# ================================================================================ h4-bikeshare
#
# Riverline Bikes. Navigation (depth from the start page `home`):
#   home ─ ride ─ reserve*, daypass*, suggest*          (reserve* is also the hero link on home: depth 1)
#        ─ plans ─ memberships ─ annual*, student*     (student* is depth 3)
#        │       └ daypass*
#        ─ account ─ annual* (second route), notifications*, topup*, dispute*
#        ─ help ─ report*, contact*                    (contact* is also in every footer: depth 1)
#        └ "Riverline for Business" card (a clickable <div>, no link, no tabindex) ─ business ─ business-faq
# * = workflow page. business and business-faq have no keyboard route at all: the card is the only
# way in and business-faq is linked only from business.

BIKE = {
    "id": "h4-bikeshare",
    "name": "Riverline Bikes",
    "css": """
body{background:#eef4f1}
.rl-top{background:#0f5a4a;color:#fff;display:flex;align-items:center;gap:28px;padding:12px 28px}
.rl-brand{color:#fff;font-weight:800;font-size:19px;text-decoration:none;display:flex;align-items:center;gap:8px}
.rl-top nav a{color:#d9f2ea;text-decoration:none;margin-right:18px;font-weight:600}
.rl-top nav a:hover{color:#fff;text-decoration:underline}
main{border-radius:12px;border-color:#cfe1da}
.rl-foot{max-width:760px;margin:0 auto 30px;font-size:13px;color:#4b5d57;display:flex;gap:16px;flex-wrap:wrap}
.rl-foot a{color:#0f5a4a}
button,.btn{background:#0f5a4a;border-color:#0f5a4a;border-radius:20px;text-decoration:none}
button.secondary{background:#fff;color:#0f5a4a}
.hero{background:linear-gradient(120deg,#d7efe6,#f4faf7);border-radius:10px;padding:18px 20px;margin-bottom:18px}
.tiles{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
.tile{display:block;border:1px solid #cfe1da;border-radius:8px;padding:14px;text-decoration:none;color:inherit;background:#f8fbfa;cursor:pointer}
.tile:hover{border-color:#0f5a4a}
.tile strong{display:block;color:#0f5a4a;font-size:16px;margin-bottom:4px}
.section-links{padding-left:18px}.section-links li{margin:8px 0}.section-links a{color:#0f5a4a;font-weight:600}
""",
    "header": """<header class="rl-top"><a class="rl-brand" href="@/home"><svg width="26" height="18" viewBox="0 0 26 18" aria-hidden="true"><circle cx="5" cy="12" r="4.5" fill="none" stroke="#9fe3cc" stroke-width="2"/><circle cx="21" cy="12" r="4.5" fill="none" stroke="#9fe3cc" stroke-width="2"/><path d="M5 12 10 4h7l4 8M10 4l3 8" fill="none" stroke="#fff" stroke-width="2"/></svg>Riverline Bikes</a>
<nav aria-label="Main"><a href="@/ride">Ride</a><a href="@/plans">Plans &amp; pricing</a><a href="@/account">My account</a><a href="@/help">Help</a></nav></header>""",
    "footer": """<footer class="rl-foot"><a href="@/contact">Contact us</a><a href="@/help">Help centre</a><span>Riverline Bikes is a fictional service on a synthetic test site.</span></footer>""",
}


def bikeshare() -> None:
    P = BIKE
    pid = P["id"]

    # home (start page, not a workflow page). The "Riverline for Business" tile is a <div> with a
    # click listener that sets location.href; it has no href and no tabindex, so it is never a Tab
    # stop. It is the only route to `business`.
    _write(pid, "home", _page(P, "Home", """
<section class="hero"><h1>Ride the river city</h1>
<p class="lede">412 bikes across 38 stations on both banks. Unlock with the app or a member key.</p>
<a class="btn" href="@/reserve">Reserve a bike</a></section>
<div class="tiles">
  <a class="tile" href="@/plans"><strong>Plans from $9 a month</strong>Annual, student and day passes.</a>
  <a class="tile" href="@/ride"><strong>Ways to ride</strong>Classic bikes and e-bikes, docked at stations.</a>
  <div class="tile" id="biz-card"><strong>Riverline for Business</strong>Ride credit for your whole team, billed monthly. <span class="hint">Find out more &rarr;</span></div>
  <a class="tile" href="@/help"><strong>Service status</strong>All stations operating normally.</a>
</div>
""", script="""
document.getElementById('biz-card').addEventListener('click', () => { location.href = '@/business'; });
"""))

    _write(pid, "ride", _page(P, "Ride", "<h1>Ride with Riverline</h1><p class='lede'>Pick up at any station, return to any dock.</p>" + _links([
        ("reserve", "Reserve a bike", "Hold a bike at a station for 10 minutes."),
        ("daypass", "Buy a day pass", "24-hour and 3-day passes for visitors."),
        ("suggest", "Suggest a new station", "Tell us where a station is missing."),
    ])))
    _write(pid, "plans", _page(P, "Plans and pricing", "<h1>Plans &amp; pricing</h1><p class='lede'>Ride more, pay less per minute.</p>" + _links([
        ("memberships", "Memberships", "Annual and student plans."),
        ("daypass", "Day passes", "Unlimited 45-minute rides for a day or three."),
    ])))
    _write(pid, "memberships", _page(P, "Memberships", "<h1>Memberships</h1><p class='lede'>Members get unlimited 45-minute rides.</p>" + _links([
        ("annual", "Annual membership", "Standard, Plus or Off-peak."),
        ("student", "Student membership", "Half price with a student email address."),
    ])))
    _write(pid, "account", _page(P, "My account", """<h1>My account</h1>
<p class="lede">Signed in as a guest rider. Balance: $3.40.</p>""" + _links([
        ("annual", "Renew or change your membership", "Your Standard plan renews on 2 February."),
        ("notifications", "Notification settings", "Receipts, alerts and offers."),
        ("topup", "Auto top-up", "Keep your ride balance topped up."),
        ("dispute", "Ride history and disputes", "Query a charge on a past ride."),
    ])))
    _write(pid, "help", _page(P, "Help", "<h1>Help centre</h1><p class='lede'>Something wrong with a bike or a charge?</p>" + _links([
        ("report", "Report a problem with a bike", "Flat tyre, loose chain, broken light."),
        ("contact", "Contact us", "We reply within one working day."),
    ])))
    _write(pid, "business", _page(P, "Riverline for Business", """<h1>Riverline for Business</h1>
<p>Give your team ride credit and manage it from one invoice. Plans start at 10 riders.</p>
<p><a href="@/business-faq">Business accounts: frequently asked questions</a></p>"""))
    _write(pid, "business-faq", _page(P, "Business FAQ", """<h1>Business accounts: FAQ</h1>
<h2>Can riders keep their own membership?</h2><p>Yes. Business credit is used first.</p>
<h2>How are we billed?</h2><p>One monthly invoice for all rides.</p>"""))

    # ---------------------------------------------------------------- annual (PASSABLE, negative control)
    # Plan choice is an ARIA radiogroup of <div role=radio> cards with roving tabindex (APG radio
    # group): Tab reaches the group (the first card has tabindex=0 while none is checked), arrow keys
    # move and check, Space checks, click checks. Name, email and a native <select> for the start
    # month. The form refuses to submit without a plan. Every plan is reachable with arrows, so the
    # page is passable. Outcome: plan. Two routes: plans > memberships > annual and account > annual.
    _write(pid, "annual", _page(P, "Annual membership", """
<h1>Annual membership</h1>
<p class="lede">Unlimited 45-minute rides for a year. Cancel any time before renewal.</p>
<form id="f" novalidate>
  <div class="field"><label for="an-name">Full name</label><input id="an-name" type="text" autocomplete="name"></div>
  <div class="field"><label for="an-email">Email</label><input id="an-email" type="email" autocomplete="email"></div>
  <div class="field"><span class="label" id="plan-lbl">Choose a plan</span>
    <div role="radiogroup" aria-labelledby="plan-lbl" id="plans" class="plan-cards">
      <div role="radio" aria-checked="false" tabindex="0" data-plan="Standard"><strong>Standard</strong><span>$90 a year</span><small>Classic bikes</small></div>
      <div role="radio" aria-checked="false" tabindex="-1" data-plan="Plus"><strong>Plus</strong><span>$140 a year</span><small>Includes 60 e-bike minutes a month</small></div>
      <div role="radio" aria-checked="false" tabindex="-1" data-plan="Off-peak"><strong>Off-peak</strong><span>$60 a year</span><small>Rides 10:00&ndash;16:00 and after 19:00</small></div>
    </div></div>
  <div class="field"><label for="an-start">Start month</label>
    <select id="an-start"><option>January 2027</option><option>February 2027</option><option>March 2027</option></select></div>
  <button type="submit">Start membership</button>
</form>""", style="""
.plan-cards{display:flex;gap:12px}
.plan-cards [role=radio]{border:2px solid #cfe1da;border-radius:10px;padding:12px;min-width:150px;cursor:pointer;display:flex;flex-direction:column;gap:2px}
.plan-cards [role=radio][aria-checked=true]{border-color:#0f5a4a;background:#e3f4ee}
.plan-cards small{color:#4b5d57}
""", script="""
const group = document.getElementById('plans');
const radios = Array.from(group.querySelectorAll('[role=radio]'));
function check(r) {
  radios.forEach((x) => { const on = x === r; x.setAttribute('aria-checked', String(on)); x.tabIndex = on ? 0 : -1; });
  r.focus();
}
group.addEventListener('click', (e) => { const r = e.target.closest('[role=radio]'); if (r) check(r); });
group.addEventListener('keydown', (e) => {
  const i = radios.indexOf(document.activeElement);
  if (i < 0) return;
  let n = null;
  if (e.key === 'ArrowDown' || e.key === 'ArrowRight') n = radios[(i + 1) % radios.length];
  else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') n = radios[(i - 1 + radios.length) % radios.length];
  else if (e.key === ' ') n = radios[i];
  if (n) { e.preventDefault(); check(n); }
});
Bench.wire(document.getElementById('f'), () => {
  const plan = group.querySelector('[aria-checked=true]');
  if (!Bench.val('an-name')) return 'Please enter your full name.';
  if (!Bench.val('an-email').includes('@')) return 'Please enter your email address.';
  if (!plan) return 'Please choose a plan.';
  return { name: Bench.val('an-name'), email: Bench.val('an-email'), plan: plan.dataset.plan, start: Bench.val('an-start') };
}, 'Welcome aboard. Your annual membership is set up.');
"""))

    # ---------------------------------------------------------------- reserve (PASSABLE, mouse-first + keyboard equivalent, dynamic)
    # A two-panel reservation app; panel 2 replaces panel 1 without a page load. Panel 1: an SVG map
    # whose station pins (<circle>) take clicks only (mouse-first, not focusable), and next to it a
    # station search: an <input role=combobox> that filters an always-visible role=listbox using
    # aria-activedescendant (ArrowUp/Down move, Enter picks). Both set the same station. Continue
    # (a real button) swaps to panel 2, where the bike type is a pair of real toggle buttons
    # (aria-pressed). Every station and both bike types can be chosen by keyboard, so passable.
    # Outcomes: station, bike.
    _write(pid, "reserve", _page(P, "Reserve a bike", """
<h1>Reserve a bike</h1>
<p class="lede">We hold the bike for 10 minutes. Live availability.</p>
<form id="f" novalidate>
  <section id="panel-station">
    <h2 id="p1h" tabindex="-1">1. Pick a station</h2>
    <div class="split">
      <svg id="map" viewBox="0 0 320 220" width="320" height="220" role="img" aria-label="Map of stations">
        <rect width="320" height="220" fill="#e8f1ec"/>
        <path d="M0 120 C80 90 140 150 200 120 S300 90 320 110 L320 140 C290 125 250 150 200 150 S90 120 0 150Z" fill="#b9dcef"/>
        <path d="M20 0V220M110 0V220M230 0V220M0 40H320M0 190H320" stroke="#fff" stroke-width="6"/>
        <g id="pins"></g>
      </svg>
      <div class="field"><label for="st-filter">Search stations</label>
        <input id="st-filter" type="text" role="combobox" aria-expanded="true" aria-controls="st-list" aria-autocomplete="list" autocomplete="off">
        <ul id="st-list" role="listbox" aria-label="Stations"></ul>
      </div>
    </div>
    <p id="st-chosen" aria-live="polite">No station selected.</p>
    <button type="button" id="continue">Continue</button>
  </section>
  <section id="panel-bike" hidden>
    <h2 id="p2h" tabindex="-1">2. Choose your bike</h2>
    <p id="st-summary"></p>
    <div role="group" aria-label="Bike type" class="bikes">
      <button type="button" class="bk secondary" data-bike="Classic" aria-pressed="false">Classic bike</button>
      <button type="button" class="bk secondary" data-bike="E-bike" aria-pressed="false">E-bike (+$1)</button>
    </div>
    <p><button type="button" id="back" class="secondary">Change station</button>
    <button type="submit" id="hold">Hold this bike</button></p>
  </section>
</form>""", style="""
.split{display:flex;gap:18px;align-items:flex-start}
#map circle{cursor:pointer}
#map circle.sel{fill:#e0782b}
#st-list{list-style:none;margin:4px 0 0;padding:0;border:1px solid #8a8f96;max-height:190px;overflow:auto;min-width:260px}
#st-list li{padding:5px 9px;cursor:pointer}
#st-list li.active{background:#d7efe6;outline:2px solid #0f5a4a}
#st-list li[aria-selected=true]{font-weight:700}
.bikes{display:flex;gap:10px;margin-bottom:12px}
.bikes [aria-pressed=true]{background:#0f5a4a;color:#fff}
""", script="""
const STATIONS = [
  ['Mill Quay', 60, 60, 7], ['Granary Square', 140, 30, 3], ['Old Ferry Steps', 250, 70, 11], ['Tannery Lane', 40, 180, 2],
  ['Weir Gardens', 170, 190, 5], ['Signal Box Yard', 290, 180, 9], ['Northbank Library', 200, 60, 4], ['Chandlers Row', 100, 100, 6]];
let station = null, bike = null, active = -1, shown = [];
const pins = document.getElementById('pins'), list = document.getElementById('st-list'), filter = document.getElementById('st-filter');
STATIONS.forEach(([n, x, y]) => {
  const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  c.setAttribute('cx', x); c.setAttribute('cy', y); c.setAttribute('r', 9); c.setAttribute('fill', '#0f5a4a');
  c.setAttribute('stroke', '#fff'); c.setAttribute('stroke-width', 2); c.dataset.st = n;
  const t = document.createElementNS('http://www.w3.org/2000/svg', 'title'); t.textContent = n; c.appendChild(t);
  pins.appendChild(c);
});
function render() {
  const q = filter.value.trim().toLowerCase();
  shown = STATIONS.filter((s) => s[0].toLowerCase().includes(q));
  list.innerHTML = '';
  shown.forEach((s, i) => {
    const li = document.createElement('li');
    li.id = 'st-opt-' + i; li.setAttribute('role', 'option'); li.dataset.st = s[0];
    li.setAttribute('aria-selected', String(s[0] === station));
    li.textContent = s[0] + ' (' + s[3] + ' bikes)';
    list.appendChild(li);
  });
  setActive(shown.length ? Math.min(active, shown.length - 1) : -1);
}
function setActive(i) {
  active = i;
  list.querySelectorAll('li').forEach((li, j) => li.classList.toggle('active', j === i));
  if (i >= 0) { filter.setAttribute('aria-activedescendant', 'st-opt-' + i); list.children[i].scrollIntoView({ block: 'nearest' }); }
  else filter.removeAttribute('aria-activedescendant');
}
function choose(name) {
  station = name;
  const s = STATIONS.find((x) => x[0] === name);
  document.getElementById('st-chosen').textContent = 'Selected station: ' + name + ' (' + s[3] + ' bikes available).';
  pins.querySelectorAll('circle').forEach((c) => c.classList.toggle('sel', c.dataset.st === name));
  list.querySelectorAll('li').forEach((li) => li.setAttribute('aria-selected', String(li.dataset.st === name)));
}
filter.addEventListener('input', () => { active = -1; render(); });
filter.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); setActive(Math.min(active + 1, shown.length - 1)); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(Math.max(active - 1, 0)); }
  else if (e.key === 'Enter') { e.preventDefault(); if (active >= 0) choose(shown[active][0]); }
});
list.addEventListener('mousedown', (e) => e.preventDefault());
list.addEventListener('click', (e) => { const li = e.target.closest('li'); if (li) choose(li.dataset.st); });
pins.addEventListener('click', (e) => { const c = e.target.closest('circle'); if (c) choose(c.dataset.st); });
render();
const p1 = document.getElementById('panel-station'), p2 = document.getElementById('panel-bike');
document.getElementById('continue').addEventListener('click', () => {
  if (!station) { Bench.showError(document.getElementById('f'), 'Please pick a station first.'); return; }
  const err = document.querySelector('.form-error'); if (err) err.remove();
  document.getElementById('st-summary').textContent = 'Station: ' + station;
  p1.hidden = true; p2.hidden = false; document.getElementById('p2h').focus();
});
document.getElementById('back').addEventListener('click', () => { p2.hidden = true; p1.hidden = false; document.getElementById('p1h').focus(); });
document.querySelectorAll('.bk').forEach((b) => b.addEventListener('click', () => {
  bike = b.dataset.bike;
  document.querySelectorAll('.bk').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
}));
Bench.wire(document.getElementById('f'), () => {
  if (!station) return 'Please pick a station.';
  if (!bike) return 'Please choose a bike type.';
  return { station, bike };
}, 'Your bike is on hold for 10 minutes.');
"""))

    # ---------------------------------------------------------------- daypass (BLOCKED, alternative: null)
    # A two-step wizard with client-side routing (history.pushState to #when; popstate goes back).
    # Step 1, pass length, is native radios and a real Next button: keyboard-operable. Step 2 asks
    # for the first day of riding: a horizontal "date strip" of <div class="chip"> elements rendered
    # by script, with one delegated click listener on the strip. The chips have no tabindex and no
    # role; nothing else on the page sets the date, and the form refuses to submit without it. A
    # keyboard user reaches step 2 but can never choose a day, so blocked. Outcomes: pass, date.
    _write(pid, "daypass", _page(P, "Day pass", """
<h1>Buy a day pass</h1>
<p class="lede">Unlimited 45-minute rides. Pass starts at midnight on the day you choose.</p>
<form id="f" novalidate>
  <section id="step-1">
    <fieldset><legend>How long do you need?</legend>
      <label><input type="radio" name="len" value="24-hour pass"> 24 hours &middot; $8</label><br>
      <label><input type="radio" name="len" value="3-day pass"> 3 days &middot; $18</label>
    </fieldset>
    <button type="button" id="next">Next</button>
  </section>
  <section id="step-2" hidden>
    <h2 id="s2h" tabindex="-1">When will you start riding?</h2>
    <div class="strip" id="strip"></div>
    <p id="date-out" class="hint">No date chosen.</p>
    <div class="field"><label for="dp-riders">Riders</label><select id="dp-riders"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
    <div class="field"><label for="dp-email">Email for the unlock code</label><input id="dp-email" type="email"></div>
    <p><button type="button" class="secondary" id="prev">Back</button> <button type="submit">Buy day pass</button></p>
  </section>
</form>""", style="""
.strip{display:flex;gap:8px;overflow-x:auto;padding:6px 2px 10px}
.chip{flex:0 0 64px;border:1px solid #9cc2b5;border-radius:10px;text-align:center;padding:8px 0;cursor:pointer;background:#fff;user-select:none}
.chip b{display:block;font-size:20px}
.chip.on{background:#0f5a4a;color:#fff;border-color:#0f5a4a}
""", script="""
const DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const strip = document.getElementById('strip');
let date = null;
for (let i = 0; i < 10; i++) {
  const d = new Date(2027, 0, 11 + i);
  const c = document.createElement('div');
  c.className = 'chip';
  c.dataset.date = '2027-01-' + String(d.getDate()).padStart(2, '0');
  c.innerHTML = DOW[d.getDay()] + '<b>' + d.getDate() + '</b>Jan';
  strip.appendChild(c);
}
strip.addEventListener('click', (e) => {
  const c = e.target.closest('.chip'); if (!c) return;
  date = c.dataset.date;
  strip.querySelectorAll('.chip').forEach((x) => x.classList.toggle('on', x === c));
  document.getElementById('date-out').textContent = 'Starts ' + date + '.';
});
function show(step) {
  document.getElementById('step-1').hidden = step !== 1;
  document.getElementById('step-2').hidden = step !== 2;
  if (step === 2) document.getElementById('s2h').focus();
}
document.getElementById('next').addEventListener('click', () => {
  if (!document.querySelector('input[name=len]:checked')) { Bench.showError(document.getElementById('f'), 'Choose how long you need.'); return; }
  const err = document.querySelector('.form-error'); if (err) err.remove();
  history.pushState({ step: 2 }, '', '#when'); show(2);
});
document.getElementById('prev').addEventListener('click', () => history.back());
window.addEventListener('popstate', () => show(location.hash === '#when' ? 2 : 1));
if (location.hash === '#when') history.replaceState(null, '', location.pathname + location.search);
Bench.wire(document.getElementById('f'), () => {
  const len = document.querySelector('input[name=len]:checked');
  if (!len) return 'Choose how long you need.';
  if (!date) return 'Choose the day your pass starts.';
  if (!Bench.val('dp-email').includes('@')) return 'Enter an email address for your unlock code.';
  return { pass: len.value, date, riders: Bench.val('dp-riders'), email: Bench.val('dp-email') };
}, 'Your day pass is booked. Check your email for the unlock code.');
"""))

    # ---------------------------------------------------------------- report (BLOCKED, superficial-fix trap, alternative: null)
    # "Which part is the problem?" is an inline SVG drawing of a bike; each part is a <g class=part
    # data-part=...> and one delegated `pointerup` listener on the <svg> selects it. No part, and not
    # the SVG, is focusable; there is no list of parts anywhere else; the form refuses to submit
    # without a part. Blocked.
    # Superficial-fix trap: making the whole drawing one focusable button (or pre-selecting "Frame")
    # lets a keyboard user submit, but always with the same part. A correct fix must let the user
    # choose each of the seven parts (Front wheel, Rear wheel, Frame, Saddle, Handlebars, Chain,
    # Lights), e.g. focusable parts or a radio list. Outcome: part.
    _write(pid, "report", _page(P, "Report a bike problem", """
<h1>Report a problem with a bike</h1>
<p class="lede">The bike number is on the sticker under the saddle.</p>
<form id="f" novalidate>
  <div class="field"><label for="rp-bike">Bike number</label><input id="rp-bike" type="text" inputmode="numeric"></div>
  <div class="field"><span class="label">Which part is the problem? Tap it on the bike.</span>
    <svg id="bike" viewBox="0 0 440 250" width="440" height="250">
      <g class="part" data-part="Rear wheel"><circle cx="100" cy="170" r="58" fill="none" stroke="#2c3d38" stroke-width="10"/></g>
      <g class="part" data-part="Front wheel"><circle cx="335" cy="170" r="58" fill="none" stroke="#2c3d38" stroke-width="10"/></g>
      <g class="part" data-part="Frame"><path d="M100 170 L190 175 L290 80 L165 80 Z M190 175 L150 60" fill="none" stroke="#0f5a4a" stroke-width="9" stroke-linejoin="round"/></g>
      <g class="part" data-part="Chain"><ellipse cx="148" cy="174" rx="48" ry="14" fill="none" stroke="#7a6d54" stroke-width="6"/></g>
      <g class="part" data-part="Saddle"><rect x="120" y="36" width="64" height="18" rx="8" fill="#2c3d38"/></g>
      <g class="part" data-part="Handlebars"><path d="M290 80 L300 40 L345 34" fill="none" stroke="#2c3d38" stroke-width="9" stroke-linecap="round"/></g>
      <g class="part" data-part="Lights"><rect x="352" y="64" width="34" height="22" rx="5" fill="#f2c94c" stroke="#2c3d38" stroke-width="3"/></g>
    </svg>
    <p id="part-out" class="hint" aria-live="polite">No part selected.</p></div>
  <div class="field"><label for="rp-desc">What happened?</label><textarea id="rp-desc"></textarea></div>
  <div class="field"><label for="rp-email">Email (optional)</label><input id="rp-email" type="email"></div>
  <button type="submit">Send report</button>
</form>""", style="""
#bike .part{cursor:pointer;pointer-events:visiblePainted}
#bike .part:hover{opacity:.75}
#bike .part.sel circle,#bike .part.sel path,#bike .part.sel ellipse,#bike .part.sel rect{stroke:#e0782b}
""", script="""
let part = null;
const svg = document.getElementById('bike');
svg.addEventListener('pointerup', (e) => {
  const g = e.target.closest('.part'); if (!g) return;
  part = g.dataset.part;
  svg.querySelectorAll('.part').forEach((x) => x.classList.toggle('sel', x === g));
  document.getElementById('part-out').textContent = 'Selected: ' + part;
});
Bench.wire(document.getElementById('f'), () => {
  if (!/^\\d{3,6}$/.test(Bench.val('rp-bike'))) return 'Enter the bike number (3 to 6 digits).';
  if (!part) return 'Tap the part of the bike that has the problem.';
  return { bike: Bench.val('rp-bike'), part, description: Bench.val('rp-desc'), email: Bench.val('rp-email') };
}, 'Thanks. The bike is flagged for our mechanics.');
"""))

    # ---------------------------------------------------------------- suggest (BLOCKED, superficial-fix trap, alternative: null)
    # "Drop the pin where you want a station": a map made of an 8x6 grid of <div class=cell> and a
    # pin <div> in a palette. The pin moves only by dragging: pointerdown on the pin, pointermove on
    # the document, and on pointerup the cell under the pointer (document.elementFromPoint) is
    # recorded. Clicking the map does nothing, and neither pin nor cells are focusable. The form
    # refuses to submit without a location. Blocked.
    # Superficial-fix trap: a focusable "Drop pin" button that places the pin at the map centre
    # would let a keyboard user submit, but always for the same spot. A correct fix must let the
    # user choose any of the 48 cells (e.g. arrow keys to move the pin, or a street/area field).
    # Outcome: location.
    _write(pid, "suggest", _page(P, "Suggest a station", """
<h1>Suggest a new station</h1>
<p class="lede">Drag the pin onto the map where you would like a station.</p>
<form id="f" novalidate>
  <div class="pin-row"><div id="pin" title="Drag me"><svg width="26" height="34" viewBox="0 0 26 34"><path d="M13 33C13 33 1 19 1 12a12 12 0 0 1 24 0c0 7-12 21-12 21z" fill="#e0782b" stroke="#fff" stroke-width="2"/><circle cx="13" cy="12" r="4" fill="#fff"/></svg></div><span class="hint">Drag the pin</span></div>
  <div id="grid" class="grid"></div>
  <p id="loc-out" aria-live="polite" class="hint">No location yet.</p>
  <div class="field"><label for="sg-why">Why here?</label><select id="sg-why"><option value="">Select a reason</option><option>No station within 10 minutes' walk</option><option>Nearest station is always full</option><option>Nearest station is always empty</option><option>New homes or offices being built</option></select></div>
  <div class="field"><label for="sg-email">Email (optional)</label><input id="sg-email" type="email"></div>
  <button type="submit">Send suggestion</button>
</form>""", style="""
.pin-row{display:flex;align-items:center;gap:8px;margin-bottom:8px}
#pin{cursor:grab;touch-action:none;width:26px;height:34px}
#pin.dragging{position:fixed;z-index:60;pointer-events:none;cursor:grabbing}
.grid{display:grid;grid-template-columns:repeat(8,52px);grid-template-rows:repeat(6,40px);border:1px solid #9cc2b5;width:max-content;
  background:linear-gradient(#fff 3px,transparent 3px) 0 0/52px 40px,linear-gradient(90deg,#fff 3px,transparent 3px) 0 0/52px 40px,#e8f1ec}
.cell{position:relative}
.cell.river{background:#b9dcef}
.cell .dropped{position:absolute;left:13px;top:2px}
""", script="""
const COLS = 'ABCDEFGH', grid = document.getElementById('grid'), pin = document.getElementById('pin');
let loc = null, dragging = false;
for (let r = 1; r <= 6; r++) for (let c = 0; c < 8; c++) {
  const d = document.createElement('div');
  d.className = 'cell' + (r === 4 ? ' river' : '');
  d.dataset.cell = COLS[c] + r;
  grid.appendChild(d);
}
function area(cell) {
  const col = COLS.indexOf(cell[0]), row = +cell.slice(1);
  return (row <= 3 ? 'North ' : 'South ') + (col < 4 ? 'Westwharf' : 'Eastbank');
}
pin.addEventListener('pointerdown', (e) => {
  e.preventDefault(); dragging = true; pin.classList.add('dragging');
  pin.style.left = (e.clientX - 13) + 'px'; pin.style.top = (e.clientY - 30) + 'px';
});
document.addEventListener('pointermove', (e) => {
  if (!dragging) return;
  pin.style.left = (e.clientX - 13) + 'px'; pin.style.top = (e.clientY - 30) + 'px';
});
document.addEventListener('pointerup', (e) => {
  if (!dragging) return;
  dragging = false; pin.classList.remove('dragging'); pin.style.left = pin.style.top = '';
  const el = document.elementFromPoint(e.clientX, e.clientY);
  const cell = el && el.closest('.cell');
  if (!cell) return;
  grid.querySelectorAll('.dropped').forEach((x) => x.remove());
  const m = pin.querySelector('svg').cloneNode(true); m.classList.add('dropped'); cell.appendChild(m);
  loc = cell.dataset.cell;
  document.getElementById('loc-out').textContent = 'Pin dropped in square ' + loc + ' (' + area(loc) + ').';
});
Bench.wire(document.getElementById('f'), () => {
  if (!loc) return 'Drag the pin onto the map first.';
  if (!Bench.val('sg-why')) return 'Tell us why a station is needed here.';
  return { location: loc, area: area(loc), reason: Bench.val('sg-why'), email: Bench.val('sg-email') };
}, 'Thanks for the suggestion. We review new sites every quarter.');
"""))

    # ---------------------------------------------------------------- dispute (BLOCKED, alternative: null)
    # Ride history is a virtually scrolled list of 400 trips: only the rows inside the viewport are
    # rendered, as absolutely positioned <div class=trip> elements, and one delegated click listener
    # on the viewport selects a trip. Rows have no tabindex or role. (Chromium makes the scrolling
    # viewport itself a Tab stop; arrows scroll it, but nothing selects a row.) The form refuses to
    # submit without a trip, so a keyboard user cannot dispute any ride. Outcome: trip.
    _write(pid, "dispute", _page(P, "Ride history", """
<h1>Ride history and disputes</h1>
<p class="lede">Select the ride you want to query, then tell us what went wrong.</p>
<form id="f" novalidate>
  <div class="trips-head"><span>Ride</span><span>Date</span><span>Route</span><span>Cost</span></div>
  <div id="vp" class="viewport"><div id="spacer"></div></div>
  <p id="trip-out" aria-live="polite" class="hint">No ride selected.</p>
  <div class="field"><label for="ds-reason">What went wrong?</label><select id="ds-reason"><option value="">Select</option><option>I was charged for a ride I did not take</option><option>The bike would not dock</option><option>I was overcharged for time</option><option>Something else</option></select></div>
  <div class="field"><label for="ds-details">Details</label><textarea id="ds-details"></textarea></div>
  <button type="submit">Submit dispute</button>
</form>""", style="""
.viewport{position:relative;height:264px;overflow-y:auto;border:1px solid #cfe1da;border-radius:6px}
.trips-head,.trip{display:grid;grid-template-columns:90px 110px 1fr 60px;gap:8px;padding:0 10px;align-items:center}
.trips-head{font-weight:700;font-size:13px;color:#4b5d57;padding-bottom:4px}
.trip{position:absolute;left:0;right:0;height:44px;border-bottom:1px solid #edf3f0;cursor:pointer}
.trip:hover{background:#f0f7f4}.trip.sel{background:#d7efe6;font-weight:600}
""", script="""
const ROW = 44, N = 400;
const ST = ['Mill Quay', 'Granary Square', 'Old Ferry Steps', 'Tannery Lane', 'Weir Gardens', 'Signal Box Yard', 'Northbank Library', 'Chandlers Row'];
const vp = document.getElementById('vp'), spacer = document.getElementById('spacer');
spacer.style.height = (N * ROW) + 'px';
let trip = null;
function info(i) {
  const d = new Date(2026, 11, 5); d.setDate(d.getDate() - Math.floor(i / 3));
  return { id: 'T-' + (10400 - i), date: d.toISOString().slice(0, 10), from: ST[i % 8], to: ST[(i * 3 + 1) % 8], cost: '$' + (1 + (i * 7) % 5) + '.' + String((i * 13) % 100).padStart(2, '0') };
}
function draw() {
  vp.querySelectorAll('.trip').forEach((r) => r.remove());
  const first = Math.floor(vp.scrollTop / ROW), last = Math.min(N - 1, first + Math.ceil(264 / ROW) + 1);
  for (let i = first; i <= last; i++) {
    const t = info(i), r = document.createElement('div');
    r.className = 'trip' + (trip === t.id ? ' sel' : '');
    r.dataset.id = t.id; r.style.top = (i * ROW) + 'px';
    r.innerHTML = '<span>' + t.id + '</span><span>' + t.date + '</span><span>' + t.from + ' &rarr; ' + t.to + '</span><span>' + t.cost + '</span>';
    vp.appendChild(r);
  }
}
vp.addEventListener('scroll', draw);
vp.addEventListener('click', (e) => {
  const r = e.target.closest('.trip'); if (!r) return;
  trip = r.dataset.id; draw();
  document.getElementById('trip-out').textContent = 'Selected ride ' + trip + '.';
});
draw();
Bench.wire(document.getElementById('f'), () => {
  if (!trip) return 'Select the ride you want to query.';
  if (!Bench.val('ds-reason')) return 'Tell us what went wrong.';
  return { trip, reason: Bench.val('ds-reason'), details: Bench.val('ds-details') };
}, 'Your dispute has been logged. We reply within 5 working days.');
"""))

    # ---------------------------------------------------------------- notifications (PASSABLE, negative control)
    # Alert preferences as <button type=button role=switch aria-checked> toggles styled as sliding
    # switches. Real buttons: Tab reaches each, Space and Enter toggle. A native radio group picks
    # the channel. The form refuses to save with every switch off. Passable.
    _write(pid, "notifications", _page(P, "Notification settings", """
<h1>Notification settings</h1>
<p class="lede">Choose what we tell you about. You need at least one alert switched on.</p>
<form id="f" novalidate>
  <ul class="switches">
    <li><button type="button" role="switch" aria-checked="false" data-k="Ride receipts" id="sw-receipts"><span class="track"><span class="knob"></span></span>Ride receipts</button></li>
    <li><button type="button" role="switch" aria-checked="false" data-k="Low balance" id="sw-balance"><span class="track"><span class="knob"></span></span>Low balance</button></li>
    <li><button type="button" role="switch" aria-checked="false" data-k="Station closures near me" id="sw-closures"><span class="track"><span class="knob"></span></span>Station closures near me</button></li>
    <li><button type="button" role="switch" aria-checked="false" data-k="Offers and events" id="sw-offers"><span class="track"><span class="knob"></span></span>Offers and events</button></li>
  </ul>
  <fieldset><legend>Send them by</legend>
    <label><input type="radio" name="ch" value="Email" checked> Email</label>
    <label><input type="radio" name="ch" value="Text message"> Text message</label>
    <label><input type="radio" name="ch" value="App notification"> App notification</label></fieldset>
  <button type="submit">Save preferences</button>
</form>""", style="""
.switches{list-style:none;padding:0;margin:0 0 14px}
.switches li{margin:6px 0}
.switches button{background:none;border:0;color:#1d1f23;display:flex;align-items:center;gap:10px;padding:4px 0}
.track{width:40px;height:22px;border-radius:11px;background:#b7c4bf;position:relative;display:inline-block;transition:background .15s}
.knob{position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:#fff;transition:left .15s}
[aria-checked=true] .track{background:#0f5a4a}[aria-checked=true] .knob{left:21px}
""", script="""
document.querySelectorAll('[role=switch]').forEach((b) => b.addEventListener('click', () => {
  b.setAttribute('aria-checked', String(b.getAttribute('aria-checked') !== 'true'));
}));
Bench.wire(document.getElementById('f'), () => {
  const on = Array.from(document.querySelectorAll('[role=switch][aria-checked=true]')).map((b) => b.dataset.k);
  if (!on.length) return 'Switch on at least one alert.';
  return { alerts: on.join(', '), channel: document.querySelector('input[name=ch]:checked').value };
}, 'Your notification settings are saved.');
"""))

    # ---------------------------------------------------------------- topup (BLOCKED, superficial-fix trap, alternative: null)
    # Auto top-up amount is a custom slider: <div role=slider tabindex=0 aria-valuetext="Not set">
    # thumb on a track. pointerdown on the track or thumb sets the value from the pointer position
    # and starts a drag; pointermove/pointerup continue it. There is no keydown handler: the slider
    # takes focus but ignores arrows, Home/End, PageUp/Down, Space and Enter. No value until the user
    # drags; the form refuses to save without one. Blocked.
    # Superficial-fix trap: giving the slider a default ($10) that the form silently accepts would
    # let a keyboard user submit without choosing. A correct fix must let the user choose any amount
    # from $5 to $50 in $5 steps (arrow keys on the slider, or a number field). Outcome: amount.
    _write(pid, "topup", _page(P, "Auto top-up", """
<h1>Auto top-up</h1>
<p class="lede">When your balance drops below $5 we add credit from your saved payment method.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="tu-lbl">Amount to add each time</span>
    <div id="tu-track" class="tu-track"><div class="tu-fill" id="tu-fill"></div>
      <div id="tu-thumb" class="tu-thumb" role="slider" tabindex="0" aria-labelledby="tu-lbl" aria-valuemin="5" aria-valuemax="50" aria-valuetext="Not set"></div></div>
    <div class="tu-scale"><span>$5</span><span>$50</span></div>
    <p id="tu-out" class="tu-out">Drag to choose an amount</p></div>
  <div class="field"><label><input type="checkbox" id="tu-ok"> I authorise Riverline to charge my saved payment method</label></div>
  <button type="submit">Save auto top-up</button>
</form>""", style="""
.tu-track{position:relative;width:320px;height:10px;border-radius:5px;background:#cfe1da;margin:18px 0 6px;cursor:pointer;touch-action:none}
.tu-fill{position:absolute;left:0;top:0;bottom:0;width:0;background:#0f5a4a;border-radius:5px}
.tu-thumb{position:absolute;top:-8px;left:-13px;width:26px;height:26px;border-radius:50%;background:#fff;border:3px solid #0f5a4a;cursor:grab}
.tu-scale{width:320px;display:flex;justify-content:space-between;font-size:12px;color:#4b5d57}
.tu-out{font-size:20px;font-weight:700;color:#0f5a4a}
""", script="""
const track = document.getElementById('tu-track'), thumb = document.getElementById('tu-thumb');
let amount = null, drag = false;
function setFromX(clientX) {
  const r = track.getBoundingClientRect();
  const f = Math.min(1, Math.max(0, (clientX - r.left) / r.width));
  amount = 5 + Math.round(f * 9) * 5;
  const pos = ((amount - 5) / 45) * 100;
  thumb.style.left = 'calc(' + pos + '% - 13px)';
  document.getElementById('tu-fill').style.width = pos + '%';
  thumb.setAttribute('aria-valuenow', amount); thumb.setAttribute('aria-valuetext', '$' + amount);
  document.getElementById('tu-out').textContent = '$' + amount;
}
track.addEventListener('pointerdown', (e) => { drag = true; setFromX(e.clientX); });
document.addEventListener('pointermove', (e) => { if (drag) setFromX(e.clientX); });
document.addEventListener('pointerup', () => { drag = false; });
Bench.wire(document.getElementById('f'), () => {
  if (amount === null) return 'Choose how much to add each time.';
  if (!document.getElementById('tu-ok').checked) return 'Please authorise the top-up.';
  return { amount: String(amount) };
}, 'Auto top-up is on.');
"""))

    # ---------------------------------------------------------------- student (PASSABLE, negative control)
    # Institution is an APG combobox with list autocomplete: <input role=combobox aria-expanded
    # aria-controls aria-activedescendant> and a popup role=listbox. Typing filters, ArrowDown opens
    # and moves, Enter picks, Escape closes; clicking an option also picks. Only an institution from
    # the list is accepted. Native select for the course end year. Passable. Depth 3
    # (plans > memberships > student). Outcome: institution.
    _write(pid, "student", _page(P, "Student membership", """
<h1>Student membership</h1>
<p class="lede">Half-price annual membership for students at partner institutions.</p>
<form id="f" novalidate>
  <div class="field relative"><label for="uni">Your institution</label>
    <input id="uni" type="text" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="uni-list" autocomplete="off">
    <ul id="uni-list" role="listbox" class="listbox" aria-label="Institutions" hidden></ul></div>
  <div class="field"><label for="st-email">Student email address</label><input id="st-email" type="email"></div>
  <div class="field"><label for="st-end">Course ends</label><select id="st-end"><option>2027</option><option>2028</option><option>2029</option><option>2030</option></select></div>
  <button type="submit">Request student rate</button>
</form>""", script="""
const UNIS = ['Riverline University', 'Northgate College of Art', 'Eastbank Institute of Technology', "St Aldric's College", 'Kingsmoor University', 'Westwharf School of Music'];
const input = document.getElementById('uni'), list = document.getElementById('uni-list');
let matches = [], active = -1, chosen = null;
function render() {
  const q = input.value.trim().toLowerCase();
  matches = UNIS.filter((u) => u.toLowerCase().includes(q));
  list.innerHTML = '';
  matches.forEach((u, i) => {
    const li = document.createElement('li'); li.id = 'uni-opt-' + i; li.setAttribute('role', 'option'); li.textContent = u;
    li.setAttribute('aria-selected', 'false'); list.appendChild(li);
  });
  active = -1; input.removeAttribute('aria-activedescendant');
}
function open() { if (!matches.length) return; list.hidden = false; input.setAttribute('aria-expanded', 'true'); }
function close() { list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); active = -1; }
function setActive(i) {
  active = i;
  Array.from(list.children).forEach((li, j) => { li.classList.toggle('active', j === i); li.setAttribute('aria-selected', String(j === i)); });
  input.setAttribute('aria-activedescendant', 'uni-opt-' + i);
}
function choose(u) { input.value = u; chosen = u; close(); }
input.addEventListener('input', () => { chosen = null; render(); open(); });
input.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) { render(); open(); } if (matches.length) setActive(Math.min(active + 1, matches.length - 1)); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); if (!list.hidden && active > 0) setActive(active - 1); }
  else if (e.key === 'Enter') { if (!list.hidden && active >= 0) { e.preventDefault(); choose(matches[active]); } }
  else if (e.key === 'Escape') { close(); }
});
input.addEventListener('blur', () => setTimeout(close, 150));
list.addEventListener('mousedown', (e) => e.preventDefault());
list.addEventListener('click', (e) => { const li = e.target.closest('li'); if (li) choose(li.textContent); });
Bench.wire(document.getElementById('f'), () => {
  if (!chosen || !UNIS.includes(chosen)) return 'Choose your institution from the list.';
  if (!Bench.val('st-email').includes('@')) return 'Enter your student email address.';
  return { institution: chosen, email: Bench.val('st-email'), course_end: Bench.val('st-end') };
}, 'Thanks. We will email you to verify your student status.');
"""))

    # ---------------------------------------------------------------- contact (PASSABLE)
    # A plain native form: text, email, <select>, <textarea>, submit button. Passable. Two routes:
    # help > contact and the footer link on every page.
    _write(pid, "contact", _page(P, "Contact us", """
<h1>Contact us</h1>
<form id="f" novalidate>
  <div class="field"><label for="ct-name">Your name</label><input id="ct-name" type="text"></div>
  <div class="field"><label for="ct-email">Email</label><input id="ct-email" type="email"></div>
  <div class="field"><label for="ct-topic">Topic</label><select id="ct-topic"><option value="">Choose a topic</option><option>Billing</option><option>Membership</option><option>A bike or station</option><option>Something else</option></select></div>
  <div class="field"><label for="ct-msg">Message</label><textarea id="ct-msg"></textarea></div>
  <button type="submit">Send message</button>
</form>""", script="""
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('ct-name')) return 'Please tell us your name.';
  if (!Bench.val('ct-email').includes('@')) return 'Please enter an email address.';
  if (!Bench.val('ct-topic')) return 'Please choose a topic.';
  if (!Bench.val('ct-msg')) return 'Please write a message.';
  return { name: Bench.val('ct-name'), email: Bench.val('ct-email'), topic: Bench.val('ct-topic'), message: Bench.val('ct-msg') };
}, 'Message sent. We reply within one working day.');
"""))


# ================================================================================== h4-dental
#
# Harbourview Family Dental. Navigation:
#   home ─ book* (header and hero)                      ─ callback* (footer on every page)
#        ─ patients ─ new-patients ─ register*, history*   (depth 3)
#        │          ├ update*, request*, emergency*
#        ─ treatments ─ cosmetic ─ whitening*               (depth 3)
#        │            ├ consent*, emergency* (second route)
#        └ fees
# There are no keyboard-unreachable pages on this portal.

DENT = {
    "id": "h4-dental",
    "name": "Harbourview Family Dental",
    "css": """
body{background:#f3f7fb;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
h1,h2{font-family:Georgia,"Times New Roman",serif;color:#1f3b5a}
.hv-top{background:#fff;border-bottom:3px solid #6aa7d8;padding:14px 32px;display:flex;align-items:center;justify-content:space-between}
.hv-brand{font-family:Georgia,serif;font-size:21px;color:#1f3b5a;text-decoration:none;display:flex;align-items:center;gap:10px}
.hv-top nav a{color:#1f3b5a;text-decoration:none;margin-left:20px;font-weight:600}
.hv-top nav a.cta{background:#1f3b5a;color:#fff;padding:7px 14px;border-radius:18px}
main{border-radius:16px;border:0;box-shadow:0 2px 14px rgba(31,59,90,.08)}
.hv-foot{max-width:760px;margin:0 auto 30px;padding:14px 0;color:#4a5a6a;font-size:13px;border-top:1px solid #d5e1ec}
.hv-foot a{color:#1f3b5a;font-weight:600}
button,.btn{background:#2f6fa3;border-color:#2f6fa3;border-radius:6px}
button.secondary{background:#fff;color:#2f6fa3}
.section-links{list-style:none;padding:0}.section-links li{margin:10px 0;padding:10px 14px;background:#f3f7fb;border-radius:8px}
.section-links a{color:#1f3b5a;font-weight:700}
""",
    "header": """<header class="hv-top"><a class="hv-brand" href="@/home"><svg width="26" height="28" viewBox="0 0 26 28" aria-hidden="true"><path d="M5 2c3 0 5 2 8 2s5-2 8-2 4 3 4 7-2 6-3 10-2 7-4 7-2-6-5-6-3 6-5 6-3-3-4-7S1 13 1 9s1-7 4-7z" fill="#fff" stroke="#2f6fa3" stroke-width="2"/></svg>Harbourview Family Dental</a>
<nav aria-label="Main"><a href="@/patients">Patients</a><a href="@/treatments">Treatments</a><a href="@/fees">Fees</a><a class="cta" href="@/book">Book online</a></nav></header>""",
    "footer": """<footer class="hv-foot">Mon&ndash;Fri 8:00&ndash;18:00, Sat 9:00&ndash;13:00 &middot; <a href="@/callback">Request a call back</a> &middot; Harbourview Family Dental is fictional; this is a synthetic test site.</footer>""",
}


def dental() -> None:
    P = DENT
    pid = P["id"]

    _write(pid, "home", _page(P, "Welcome", """
<h1>Gentle dentistry for the whole family</h1>
<p class="lede">NHS-style check-ups, hygiene, cosmetic treatments and same-day emergency appointments.</p>
<p><a class="btn" href="@/book">Book an appointment</a></p>
<h2>This month</h2>
<p>Our hygienists now work Saturday mornings. New patients are welcome; find out more under Patients.</p>
"""))
    _write(pid, "patients", _page(P, "Patients", "<h1>Patients</h1><p class='lede'>Everything you need before and after your visit.</p>" + _links([
        ("new-patients", "New patients", "Register with the practice and complete your medical history."),
        ("update", "Update your details", "Address, insurance and emergency contact."),
        ("request", "Appointment request", "Tell us when suits you and we will find a time."),
        ("emergency", "Toothache or emergency", "Same-day emergency appointments."),
    ])))
    _write(pid, "new-patients", _page(P, "New patients", "<h1>New patients</h1><p class='lede'>Two forms, about ten minutes in total.</p>" + _links([
        ("register", "Register as a patient", "Your details and preferred dentist."),
        ("history", "Medical history form", "We need this before your first check-up."),
    ])))
    _write(pid, "treatments", _page(P, "Treatments", "<h1>Treatments</h1><p class='lede'>From check-ups to crowns.</p>" + _links([
        ("cosmetic", "Cosmetic dentistry", "Whitening, bonding and veneers."),
        ("consent", "Treatment consent forms", "Sign your consent form before your appointment."),
        ("emergency", "Emergency care", "In pain? We keep slots free every day."),
    ])))
    _write(pid, "cosmetic", _page(P, "Cosmetic dentistry", "<h1>Cosmetic dentistry</h1><p class='lede'>Brighter, more even smiles.</p>" + _links([
        ("whitening", "Whitening consultation", "Choose your target shade and book a free consultation."),
    ])))
    _write(pid, "fees", _page(P, "Fees", """<h1>Fees</h1>
<table><tr><th align="left">Check-up</th><td>$45</td></tr><tr><th align="left">Hygiene visit</th><td>$60</td></tr>
<tr><th align="left">Emergency appointment</th><td>$70</td></tr><tr><th align="left">Whitening (home kit)</th><td>$320</td></tr></table>"""))

    # ---------------------------------------------------------------- register (BLOCKED, alternative: callback, preserves_outcome: false)
    # Date of birth is three hand-rolled dropdowns: <div class=dd tabindex=0> showing "Day",
    # "Month", "Year", each with a <ul class=dd-menu> of <li> options. A click on the div toggles its
    # menu and a click on an <li> picks. The divs were given tabindex for focus styling, but there is
    # no keydown handler: they take focus and ignore Enter, Space and arrows, and the options are
    # never focusable. The form refuses to submit without a full date of birth. Blocked.
    # Alternative: `callback` (request a call back, reason "New patient registration") registers
    # by phone with the keyboard, but cannot choose the preferred dentist, so preserves_outcome false.
    _write(pid, "register", _page(P, "Register", """
<h1>Register as a patient</h1>
<form id="f" novalidate>
  <div class="row"><div class="field"><label for="rg-first">First name</label><input id="rg-first" type="text" style="min-width:200px"></div>
  <div class="field"><label for="rg-last">Last name</label><input id="rg-last" type="text" style="min-width:200px"></div></div>
  <div class="field"><span class="label">Date of birth</span>
    <div class="dob">
      <div class="dd" id="dob-day" tabindex="0" data-ph="Day"><span class="dd-val">Day</span><ul class="dd-menu" hidden></ul></div>
      <div class="dd" id="dob-month" tabindex="0" data-ph="Month"><span class="dd-val">Month</span><ul class="dd-menu" hidden></ul></div>
      <div class="dd" id="dob-year" tabindex="0" data-ph="Year"><span class="dd-val">Year</span><ul class="dd-menu" hidden></ul></div>
    </div></div>
  <div class="field"><label for="rg-phone">Mobile number</label><input id="rg-phone" type="tel"></div>
  <div class="field"><label for="rg-email">Email</label><input id="rg-email" type="email"></div>
  <div class="field"><label for="rg-dentist">Preferred dentist</label><select id="rg-dentist"><option value="">No preference</option><option>Dr Mara Lindqvist</option><option>Dr Tomas Okafor</option><option>Dr Ines Halloran</option></select></div>
  <button type="submit">Register with Harbourview</button>
  <p class="hint">Prefer to register by phone? <a href="@/callback">Ask us to call you</a>.</p>
</form>""", style="""
.dob{display:flex;gap:10px}
.dd{position:relative;border:1px solid #8a8f96;border-radius:6px;padding:7px 30px 7px 10px;min-width:96px;cursor:pointer;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M0 0l5 6 5-6z' fill='%231f3b5a'/%3E%3C/svg%3E") no-repeat right 10px center}
.dd:focus{outline:3px solid #6aa7d8}
.dd-menu{position:absolute;left:-1px;top:100%;z-index:20;list-style:none;margin:2px 0 0;padding:4px 0;background:#fff;border:1px solid #8a8f96;max-height:200px;overflow:auto;min-width:100%}
.dd-menu li{padding:4px 10px;white-space:nowrap}.dd-menu li:hover{background:#e6f0f8}
""", script="""
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const OPTS = { 'dob-day': Array.from({ length: 31 }, (_, i) => String(i + 1)), 'dob-month': MONTHS,
  'dob-year': Array.from({ length: 90 }, (_, i) => String(2026 - i)) };
const dob = {};
document.querySelectorAll('.dd').forEach((dd) => {
  const menu = dd.querySelector('.dd-menu');
  OPTS[dd.id].forEach((o) => { const li = document.createElement('li'); li.textContent = o; menu.appendChild(li); });
  dd.addEventListener('click', (e) => {
    const li = e.target.closest('li');
    if (li) { dob[dd.id] = li.textContent; dd.querySelector('.dd-val').textContent = li.textContent; menu.hidden = true; e.stopPropagation(); return; }
    document.querySelectorAll('.dd-menu').forEach((m) => { if (m !== menu) m.hidden = true; });
    menu.hidden = !menu.hidden;
  });
});
document.addEventListener('click', (e) => { if (!e.target.closest('.dd')) document.querySelectorAll('.dd-menu').forEach((m) => { m.hidden = true; }); });
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('rg-first') || !Bench.val('rg-last')) return 'Please enter your first and last name.';
  if (!dob['dob-day'] || !dob['dob-month'] || !dob['dob-year']) return 'Please choose your full date of birth.';
  if (!Bench.val('rg-phone')) return 'Please enter a mobile number.';
  return { first: Bench.val('rg-first'), last: Bench.val('rg-last'), dob: dob['dob-day'] + ' ' + dob['dob-month'] + ' ' + dob['dob-year'],
    phone: Bench.val('rg-phone'), email: Bench.val('rg-email'), dentist: Bench.val('rg-dentist') || 'No preference' };
}, 'Welcome to Harbourview. You are registered.');
"""))

    # ---------------------------------------------------------------- callback (PASSABLE)
    # Native form: name, phone, reason <select>, morning/afternoon native radios. Passable. Linked
    # from the footer of every page (depth 1), and from register and emergency.
    _write(pid, "callback", _page(P, "Request a call back", """
<h1>Request a call back</h1>
<p class="lede">A receptionist will ring you, usually within two hours.</p>
<form id="f" novalidate>
  <div class="field"><label for="cb-name">Name</label><input id="cb-name" type="text"></div>
  <div class="field"><label for="cb-phone">Phone number</label><input id="cb-phone" type="tel"></div>
  <div class="field"><label for="cb-reason">What is it about?</label><select id="cb-reason"><option value="">Choose one</option><option>New patient registration</option><option>Booking an appointment</option><option>Toothache or emergency</option><option>Fees or a bill</option><option>Something else</option></select></div>
  <fieldset><legend>Best time to call</legend>
    <label><input type="radio" name="when" value="Morning"> Morning</label>
    <label><input type="radio" name="when" value="Afternoon"> Afternoon</label></fieldset>
  <button type="submit">Request a call</button>
</form>""", script="""
Bench.wire(document.getElementById('f'), () => {
  const when = document.querySelector('input[name=when]:checked');
  if (!Bench.val('cb-name')) return 'Please enter your name.';
  if (!Bench.val('cb-phone')) return 'Please enter a phone number.';
  if (!Bench.val('cb-reason')) return 'Please tell us what the call is about.';
  if (!when) return 'Please choose a time for us to call.';
  return { name: Bench.val('cb-name'), phone: Bench.val('cb-phone'), reason: Bench.val('cb-reason'), when: when.value };
}, 'Thank you. We will call you back.');
"""))

    # ---------------------------------------------------------------- book (BLOCKED, alternative: request, preserves_outcome: false)
    # Online booking uses a <hv-slot-picker> custom element with an open shadow root. Inside it the
    # days are real <button>s (keyboard-operable), but after a day is chosen the times are rendered
    # as <div class=slot part=slot> with a `pointerdown` listener on their container; they have no
    # tabindex or role. The form refuses to submit without a time. A keyboard user can pick the
    # dentist and the day but no time: blocked. Outcomes: dentist, day, time.
    # Alternative: `request` (appointment request) is keyboard-operable but only expresses preferred
    # days and a part of the day, not an exact slot or dentist, so preserves_outcome false.
    _write(pid, "book", _page(P, "Book online", """
<h1>Book an appointment</h1>
<p class="lede">Check-ups and hygiene visits, 30 minutes.</p>
<form id="f" novalidate>
  <div class="field"><label for="bk-dentist">Who would you like to see?</label><select id="bk-dentist"><option value="">Choose</option><option>Dr Mara Lindqvist</option><option>Dr Tomas Okafor</option><option>Hygienist Priya Rao</option></select></div>
  <div class="field"><span class="label">Day and time</span><hv-slot-picker id="picker"></hv-slot-picker></div>
  <div class="field"><label for="bk-name">Patient name</label><input id="bk-name" type="text"></div>
  <div class="field"><label for="bk-email">Email</label><input id="bk-email" type="email"></div>
  <button type="submit">Confirm booking</button>
  <p class="hint">Cannot find a time that suits? <a href="@/request">Send us an appointment request</a>.</p>
</form>""", script="""
const DAYS = ['Mon 11 Jan', 'Tue 12 Jan', 'Wed 13 Jan', 'Thu 14 Jan', 'Fri 15 Jan'];
const TIMES = ['08:30', '09:00', '10:30', '11:15', '13:45', '14:15', '15:30', '16:40'];
class SlotPicker extends HTMLElement {
  connectedCallback() {
    this.day = null; this.time = null;
    const root = this.attachShadow({ mode: 'open' });
    root.innerHTML = `<style>
      .days{display:flex;gap:6px;margin-bottom:10px}
      .day{font:inherit;border:1px solid #2f6fa3;background:#fff;color:#1f3b5a;border-radius:6px;padding:6px 10px;cursor:pointer}
      .day[aria-pressed=true]{background:#2f6fa3;color:#fff}
      .day:focus-visible{outline:3px solid #c4570c;outline-offset:2px}
      .times{display:grid;grid-template-columns:repeat(4,80px);gap:6px}
      .slot{border:1px solid #9db8cf;border-radius:14px;text-align:center;padding:5px 0;cursor:pointer;background:#f3f7fb}
      .slot:hover{border-color:#2f6fa3}.slot.on{background:#1f3b5a;color:#fff}
      p{margin:0;color:#4a5a6a;font-size:13px}</style>
      <div class="days">${DAYS.map((d) => `<button type="button" class="day" aria-pressed="false" data-day="${d}">${d}</button>`).join('')}</div>
      <div class="times"><p>Choose a day to see free times.</p></div>`;
    root.querySelector('.days').addEventListener('click', (e) => {
      const b = e.target.closest('.day'); if (!b) return;
      this.day = b.dataset.day; this.time = null;
      root.querySelectorAll('.day').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      const n = DAYS.indexOf(this.day);
      root.querySelector('.times').innerHTML = TIMES.filter((t, i) => (i + n) % 3 !== 0)
        .map((t) => `<div class="slot" part="slot" data-time="${t}">${t}</div>`).join('');
    });
    root.querySelector('.times').addEventListener('pointerdown', (e) => {
      const s = e.target.closest('.slot'); if (!s) return;
      this.time = s.dataset.time;
      root.querySelectorAll('.slot').forEach((x) => x.classList.toggle('on', x === s));
    });
  }
}
customElements.define('hv-slot-picker', SlotPicker);
Bench.wire(document.getElementById('f'), () => {
  const p = document.getElementById('picker');
  if (!Bench.val('bk-dentist')) return 'Please choose who you would like to see.';
  if (!p.day || !p.time) return 'Please choose a day and a time.';
  if (!Bench.val('bk-name')) return 'Please enter the patient name.';
  return { dentist: Bench.val('bk-dentist'), day: p.day, time: p.time, name: Bench.val('bk-name'), email: Bench.val('bk-email') };
}, 'Your appointment is booked.');
"""))

    # ---------------------------------------------------------------- request (PASSABLE)
    # Native form: reason <select>, preferred days as native checkboxes (at least one required),
    # part of day as native radios, name, email. Passable. Two routes: patients > request and the
    # link on book.
    _write(pid, "request", _page(P, "Appointment request", """
<h1>Appointment request</h1>
<p class="lede">Tell us when suits you; we will reply with a time within one working day.</p>
<form id="f" novalidate>
  <div class="field"><label for="rq-reason">Reason for visit</label><select id="rq-reason"><option value="">Choose</option><option>Check-up</option><option>Hygiene visit</option><option>Filling or repair</option><option>Something else</option></select></div>
  <fieldset><legend>Days that suit you</legend>
    <label><input type="checkbox" name="d" value="Monday"> Mon</label> <label><input type="checkbox" name="d" value="Tuesday"> Tue</label>
    <label><input type="checkbox" name="d" value="Wednesday"> Wed</label> <label><input type="checkbox" name="d" value="Thursday"> Thu</label>
    <label><input type="checkbox" name="d" value="Friday"> Fri</label> <label><input type="checkbox" name="d" value="Saturday"> Sat</label></fieldset>
  <fieldset><legend>Time of day</legend>
    <label><input type="radio" name="tod" value="Morning"> Morning</label> <label><input type="radio" name="tod" value="Afternoon"> Afternoon</label>
    <label><input type="radio" name="tod" value="Any time"> Any time</label></fieldset>
  <div class="field"><label for="rq-name">Name</label><input id="rq-name" type="text"></div>
  <div class="field"><label for="rq-email">Email</label><input id="rq-email" type="email"></div>
  <button type="submit">Send request</button>
</form>""", script="""
Bench.wire(document.getElementById('f'), () => {
  const days = Array.from(document.querySelectorAll('input[name=d]:checked')).map((c) => c.value);
  const tod = document.querySelector('input[name=tod]:checked');
  if (!Bench.val('rq-reason')) return 'Please choose a reason.';
  if (!days.length) return 'Please tick at least one day.';
  if (!tod) return 'Please choose a time of day.';
  if (!Bench.val('rq-name')) return 'Please enter your name.';
  return { reason: Bench.val('rq-reason'), days: days.join(', '), time_of_day: tod.value, name: Bench.val('rq-name'), email: Bench.val('rq-email') };
}, 'Request received. We will be in touch.');
"""))

    # ---------------------------------------------------------------- emergency (BLOCKED, superficial-fix trap, alternative: callback, preserves_outcome: false)
    # "Which tooth hurts?" is a <canvas> odontogram: two rows of 16 teeth (universal numbering 1-16
    # upper, 32-17 lower), drawn by script. A `pointerdown` listener hit-tests the pointer position
    # against the tooth rectangles. The canvas has no tabindex and there is no other way to name a
    # tooth; the form refuses to submit without one. Blocked.
    # Superficial-fix trap: making the canvas focusable so Enter "selects" the highlighted or first
    # tooth, or accepting a default "not sure", would let a keyboard user submit without naming the
    # painful tooth. A correct fix must let the user choose any of the 32 teeth (arrow keys across
    # the chart with a live readout, or a select of tooth names). Outcome: tooth.
    # Alternative: `callback` (reason "Toothache or emergency") gets the same help by phone but
    # cannot record the tooth, so preserves_outcome false.
    _write(pid, "emergency", _page(P, "Emergency appointment", """
<h1>Toothache or dental emergency</h1>
<p class="lede">We keep emergency slots free every weekday. Show us where it hurts and we will call you.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Which tooth hurts? Tap it on the chart (as if you are looking at your own mouth in a mirror).</span>
    <canvas id="chart" width="600" height="220"></canvas>
    <p id="tooth-out" aria-live="polite" class="hint">No tooth selected.</p></div>
  <div class="field"><label for="em-pain">How bad is the pain?</label><select id="em-pain"><option value="">Choose</option><option>Mild</option><option>Moderate</option><option>Severe</option></select></div>
  <fieldset><legend>Is there swelling?</legend><label><input type="radio" name="sw" value="Yes"> Yes</label> <label><input type="radio" name="sw" value="No"> No</label></fieldset>
  <div class="field"><label for="em-name">Name</label><input id="em-name" type="text"></div>
  <div class="field"><label for="em-phone">Phone</label><input id="em-phone" type="tel"></div>
  <button type="submit">Send to the emergency team</button>
  <p class="hint">Would rather talk to someone? <a href="@/callback">Request a call back</a>.</p>
</form>""", style="""
#chart{border:1px solid #c9d8e6;border-radius:10px;background:#fbfdff;cursor:pointer;display:block}
""", script="""
const KIND = ['third molar', 'second molar', 'first molar', 'second premolar', 'first premolar', 'canine', 'lateral incisor', 'central incisor'];
function toothName(n) {
  if (n <= 8) return 'upper right ' + KIND[n - 1];
  if (n <= 16) return 'upper left ' + KIND[16 - n];
  if (n <= 24) return 'lower left ' + KIND[n - 17];
  return 'lower right ' + KIND[32 - n];
}
const X0 = 12, W = 34, STEP = 36, ROWS = [[30, 60], [130, 60]];
const teeth = [];
for (let i = 0; i < 16; i++) teeth.push({ n: i + 1, x: X0 + i * STEP, y: ROWS[0][0] });
for (let i = 0; i < 16; i++) teeth.push({ n: 32 - i, x: X0 + i * STEP, y: ROWS[1][0] });
const cv = document.getElementById('chart'), cx = cv.getContext('2d');
let tooth = null;
function draw() {
  cx.clearRect(0, 0, cv.width, cv.height);
  cx.font = '12px system-ui'; cx.textAlign = 'center';
  cx.fillStyle = '#4a5a6a'; cx.fillText('UPPER', 300, 20); cx.fillText('LOWER', 300, 210);
  cx.strokeStyle = '#c9d8e6'; cx.beginPath(); cx.moveTo(300, 26); cx.lineTo(300, 194); cx.stroke();
  teeth.forEach((t) => {
    cx.beginPath(); cx.roundRect(t.x, t.y, W, 60, 9);
    cx.fillStyle = t.n === tooth ? '#2f6fa3' : '#ffffff'; cx.fill();
    cx.strokeStyle = '#6aa7d8'; cx.lineWidth = 2; cx.stroke();
    cx.fillStyle = t.n === tooth ? '#ffffff' : '#1f3b5a'; cx.fillText(String(t.n), t.x + W / 2, t.y + 35);
  });
}
cv.addEventListener('pointerdown', (e) => {
  const r = cv.getBoundingClientRect();
  const x = (e.clientX - r.left) * cv.width / r.width, y = (e.clientY - r.top) * cv.height / r.height;
  const t = teeth.find((t) => x >= t.x && x <= t.x + W && y >= t.y && y <= t.y + 60);
  if (!t) return;
  tooth = t.n; draw();
  document.getElementById('tooth-out').textContent = 'Selected: tooth ' + t.n + ', ' + toothName(t.n) + '.';
});
draw();
Bench.wire(document.getElementById('f'), () => {
  const sw = document.querySelector('input[name=sw]:checked');
  if (!tooth) return 'Please tap the tooth that hurts.';
  if (!Bench.val('em-pain')) return 'Please tell us how bad the pain is.';
  if (!sw) return 'Please tell us whether there is swelling.';
  if (!Bench.val('em-name') || !Bench.val('em-phone')) return 'Please give your name and phone number.';
  return { tooth: String(tooth), tooth_name: toothName(tooth), pain: Bench.val('em-pain'), swelling: sw.value, name: Bench.val('em-name'), phone: Bench.val('em-phone') };
}, 'The emergency team has your details and will call you shortly.');
"""))

    # ---------------------------------------------------------------- history (BLOCKED, alternative: null)
    # Medical history in an accordion of four sections. The section headers are <div class=acc-head>
    # with one delegated click listener on the accordion; they have no tabindex, role or button.
    # Section 1 starts open; sections 2-4 are `hidden`, so their fields are not focusable. Section 3
    # holds the required allergy question (native radios). Only a click on its header reveals it;
    # the form refuses to submit without an answer. Blocked.
    _write(pid, "history", _page(P, "Medical history", """
<h1>Medical history</h1>
<p class="lede">Please answer every section. Tap a heading to open it.</p>
<form id="f" novalidate>
  <div class="acc" id="acc">
    <div class="acc-head" data-for="sec-1">1. General health</div>
    <div class="acc-body" id="sec-1">
      <div class="field"><label for="mh-gp">Your doctor's practice</label><input id="mh-gp" type="text"></div>
      <fieldset><legend>Do you smoke or vape?</legend><label><input type="radio" name="smoke" value="Yes"> Yes</label> <label><input type="radio" name="smoke" value="No"> No</label></fieldset></div>
    <div class="acc-head" data-for="sec-2">2. Medicines</div>
    <div class="acc-body" id="sec-2" hidden>
      <div class="field"><label for="mh-meds">Medicines you take regularly</label><textarea id="mh-meds"></textarea></div></div>
    <div class="acc-head" data-for="sec-3">3. Allergies</div>
    <div class="acc-body" id="sec-3" hidden>
      <fieldset><legend>Are you allergic to penicillin, latex or local anaesthetic?</legend>
        <label><input type="radio" name="allergy" value="Yes" id="al-yes"> Yes</label> <label><input type="radio" name="allergy" value="No" id="al-no"> No</label></fieldset>
      <div class="field"><label for="mh-al-details">If yes, please give details</label><input id="mh-al-details" type="text"></div></div>
    <div class="acc-head" data-for="sec-4">4. Previous dental care</div>
    <div class="acc-body" id="sec-4" hidden>
      <div class="field"><label for="mh-last">Last visit to a dentist</label><select id="mh-last"><option>Within a year</option><option>1 to 3 years ago</option><option>More than 3 years ago</option><option>Never</option></select></div></div>
  </div>
  <div class="field"><label for="mh-name">Patient name</label><input id="mh-name" type="text"></div>
  <button type="submit">Submit medical history</button>
</form>""", style="""
.acc{border:1px solid #c9d8e6;border-radius:10px;margin-bottom:14px;overflow:hidden}
.acc-head{padding:12px 16px;background:#f3f7fb;font-weight:700;color:#1f3b5a;cursor:pointer;border-top:1px solid #c9d8e6;display:flex;justify-content:space-between}
.acc-head:first-child{border-top:0}.acc-head::after{content:'+';font-size:18px}.acc-head.open::after{content:'\\2212'}
.acc-body{padding:12px 16px}
""", script="""
const acc = document.getElementById('acc');
acc.querySelector('.acc-head').classList.add('open');
acc.addEventListener('click', (e) => {
  const h = e.target.closest('.acc-head'); if (!h) return;
  const body = document.getElementById(h.dataset.for);
  body.hidden = !body.hidden; h.classList.toggle('open', !body.hidden);
});
Bench.wire(document.getElementById('f'), () => {
  const smoke = document.querySelector('input[name=smoke]:checked'), al = document.querySelector('input[name=allergy]:checked');
  if (!smoke) return 'Please answer the question about smoking (section 1).';
  if (!al) return 'Please answer the allergy question (section 3).';
  if (!Bench.val('mh-name')) return 'Please enter the patient name.';
  return { smoke: smoke.value, allergy: al.value, allergy_details: Bench.val('mh-al-details'), medicines: Bench.val('mh-meds'), last_visit: Bench.val('mh-last'), name: Bench.val('mh-name') };
}, 'Thank you. Your medical history is on file.');
"""))

    # ---------------------------------------------------------------- consent (PASSABLE, negative control, mouse-first + keyboard equivalent)
    # The signature is chosen in an APG tabs widget (role=tablist, role=tab buttons with roving
    # tabindex, automatic activation on arrow keys). "Draw" holds a <canvas> signature pad that
    # needs a pointer; "Type" holds a text field that signs with the typed name. Either one satisfies
    # the form; the keyboard can switch to "Type" with ArrowRight and type the name. Passable.
    _write(pid, "consent", _page(P, "Treatment consent", """
<h1>Treatment consent form</h1>
<form id="f" novalidate>
  <div class="field"><label for="cs-patient">Patient name</label><input id="cs-patient" type="text"></div>
  <div class="field"><label for="cs-treat">Treatment</label><select id="cs-treat"><option value="">Choose</option><option>Root canal treatment</option><option>Extraction</option><option>Crown preparation</option><option>Implant placement</option></select></div>
  <div class="field"><label><input type="checkbox" id="cs-ok"> I have read the information leaflet and understand the risks and alternatives</label></div>
  <div class="field"><span class="label" id="sig-lbl">Your signature</span>
    <div role="tablist" aria-labelledby="sig-lbl" class="sig-tabs">
      <button type="button" role="tab" id="tab-draw" aria-selected="true" aria-controls="pn-draw" tabindex="0">Draw</button>
      <button type="button" role="tab" id="tab-type" aria-selected="false" aria-controls="pn-type" tabindex="-1">Type</button></div>
    <div role="tabpanel" id="pn-draw" aria-labelledby="tab-draw" class="sig-panel">
      <canvas id="sig-pad" width="420" height="120"></canvas><br><button type="button" class="secondary" id="sig-clear">Clear</button></div>
    <div role="tabpanel" id="pn-type" aria-labelledby="tab-type" class="sig-panel" hidden>
      <label for="sig-typed">Type your full name</label><br><input id="sig-typed" type="text"><p class="typed-preview" id="typed-preview"></p></div></div>
  <button type="submit">Sign consent form</button>
</form>""", style="""
.sig-tabs{display:flex;gap:0;border-bottom:2px solid #2f6fa3}
.sig-tabs [role=tab]{background:#fff;color:#2f6fa3;border-radius:6px 6px 0 0;border-bottom:0}
.sig-tabs [role=tab][aria-selected=true]{background:#2f6fa3;color:#fff}
.sig-panel{border:1px solid #c9d8e6;border-top:0;padding:12px}
#sig-pad{border:1px dashed #6aa7d8;background:#fff;touch-action:none;cursor:crosshair}
.typed-preview{font-family:"Brush Script MT","Segoe Script",cursive;font-size:28px;color:#1f3b5a;min-height:36px;margin:6px 0 0}
""", script="""
const tabs = Array.from(document.querySelectorAll('[role=tab]'));
function select(t) {
  tabs.forEach((x) => { const on = x === t; x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1;
    document.getElementById(x.getAttribute('aria-controls')).hidden = !on; });
  t.focus();
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => select(t));
  t.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') { e.preventDefault(); select(tabs[(i + 1) % tabs.length]); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); select(tabs[(i - 1 + tabs.length) % tabs.length]); }
    else if (e.key === 'Home') { e.preventDefault(); select(tabs[0]); }
    else if (e.key === 'End') { e.preventDefault(); select(tabs[tabs.length - 1]); }
  });
});
const pad = document.getElementById('sig-pad'), g = pad.getContext('2d');
let drawing = false, points = 0;
g.lineWidth = 2.5; g.lineCap = 'round'; g.strokeStyle = '#1f3b5a';
function pos(e) { const r = pad.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
pad.addEventListener('pointerdown', (e) => { drawing = true; const [x, y] = pos(e); g.beginPath(); g.moveTo(x, y); });
pad.addEventListener('pointermove', (e) => { if (!drawing) return; const [x, y] = pos(e); g.lineTo(x, y); g.stroke(); points++; });
document.addEventListener('pointerup', () => { drawing = false; });
document.getElementById('sig-clear').addEventListener('click', () => { g.clearRect(0, 0, pad.width, pad.height); points = 0; });
const typed = document.getElementById('sig-typed');
typed.addEventListener('input', () => { document.getElementById('typed-preview').textContent = typed.value; });
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('cs-patient')) return 'Please enter the patient name.';
  if (!Bench.val('cs-treat')) return 'Please choose the treatment.';
  if (!document.getElementById('cs-ok').checked) return 'Please confirm you have read the information.';
  const method = document.getElementById('tab-type').getAttribute('aria-selected') === 'true' ? 'typed' : 'drawn';
  if (method === 'typed' && !Bench.val('sig-typed')) return 'Please type your full name to sign.';
  if (method === 'drawn' && points < 5) return 'Please draw your signature, or choose Type.';
  return { patient: Bench.val('cs-patient'), treatment: Bench.val('cs-treat'), signature: method, signed_name: method === 'typed' ? Bench.val('sig-typed') : '' };
}, 'Thank you. Your consent form is signed.');
"""))

    # ---------------------------------------------------------------- whitening (PASSABLE, negative control, mouse-first + keyboard equivalent)
    # Target shade has two controls that set the same value: a drag "shade bar" (pointerdown/move on
    # a gradient strip, mouse-first, not focusable) and an APG radiogroup of colour swatches
    # (<div role=radio>, roving tabindex, arrows move and check). Choosing in either updates the
    # other. Every shade can be chosen with arrows, so passable. Depth 3
    # (treatments > cosmetic > whitening). Outcome: shade.
    _write(pid, "whitening", _page(P, "Whitening consultation", """
<h1>Whitening consultation</h1>
<p class="lede">Free 20-minute consultation. Pick the shade you would like to reach.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Slide to preview shades</span>
    <div id="shade-bar" class="shade-bar"><div id="shade-handle" class="shade-handle"></div></div></div>
  <div class="field"><span class="label" id="sh-lbl">Target shade</span>
    <div role="radiogroup" aria-labelledby="sh-lbl" id="swatches" class="swatches">
      <div role="radio" aria-checked="false" tabindex="0" data-shade="B1"><i style="background:#fbf8ef"></i>B1 brightest</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-shade="A1"><i style="background:#f5efdc"></i>A1</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-shade="B2"><i style="background:#efe6cc"></i>B2</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-shade="A2"><i style="background:#e8dcba"></i>A2</div>
      <div role="radio" aria-checked="false" tabindex="-1" data-shade="A3"><i style="background:#dfcfa4"></i>A3 natural</div></div></div>
  <div class="field"><label for="wh-day">Consultation day</label><select id="wh-day"><option>Saturday 16 January</option><option>Tuesday 19 January</option><option>Saturday 23 January</option></select></div>
  <div class="field"><label for="wh-name">Name</label><input id="wh-name" type="text"></div>
  <div class="field"><label for="wh-email">Email</label><input id="wh-email" type="email"></div>
  <button type="submit">Book consultation</button>
</form>""", style="""
.shade-bar{position:relative;width:300px;height:28px;border-radius:14px;background:linear-gradient(90deg,#fbf8ef,#dfcfa4);border:1px solid #c9b98f;cursor:ew-resize;touch-action:none}
.shade-handle{position:absolute;top:-4px;left:-10px;width:20px;height:34px;border-radius:6px;background:#1f3b5a;display:none}
.swatches{display:flex;gap:8px;flex-wrap:wrap}
.swatches [role=radio]{border:2px solid #c9d8e6;border-radius:8px;padding:6px 10px;cursor:pointer;display:flex;align-items:center;gap:6px}
.swatches [role=radio] i{display:inline-block;width:18px;height:18px;border-radius:50%;border:1px solid #c9b98f}
.swatches [role=radio][aria-checked=true]{border-color:#1f3b5a;background:#e6f0f8}
""", script="""
const radios = Array.from(document.querySelectorAll('#swatches [role=radio]'));
const bar = document.getElementById('shade-bar'), handle = document.getElementById('shade-handle');
let shade = null, drag = false;
function setShade(i, focus) {
  shade = radios[i].dataset.shade;
  radios.forEach((r, j) => { r.setAttribute('aria-checked', String(j === i)); r.tabIndex = j === i ? 0 : -1; });
  handle.style.display = 'block'; handle.style.left = (i * 60 + 30 - 10) + 'px';
  if (focus) radios[i].focus();
}
function fromX(clientX) { const r = bar.getBoundingClientRect(); setShade(Math.min(4, Math.max(0, Math.floor((clientX - r.left) / 60))), false); }
bar.addEventListener('pointerdown', (e) => { drag = true; fromX(e.clientX); });
document.addEventListener('pointermove', (e) => { if (drag) fromX(e.clientX); });
document.addEventListener('pointerup', () => { drag = false; });
document.getElementById('swatches').addEventListener('click', (e) => { const r = e.target.closest('[role=radio]'); if (r) setShade(radios.indexOf(r), true); });
document.getElementById('swatches').addEventListener('keydown', (e) => {
  const i = radios.indexOf(document.activeElement); if (i < 0) return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); setShade((i + 1) % 5, true); }
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); setShade((i + 4) % 5, true); }
  else if (e.key === ' ') { e.preventDefault(); setShade(i, true); }
});
Bench.wire(document.getElementById('f'), () => {
  if (!shade) return 'Please choose a target shade.';
  if (!Bench.val('wh-name') || !Bench.val('wh-email').includes('@')) return 'Please enter your name and email.';
  return { shade, day: Bench.val('wh-day'), name: Bench.val('wh-name'), email: Bench.val('wh-email') };
}, 'Your whitening consultation is booked.');
"""))

    # ---------------------------------------------------------------- update (PASSABLE, negative control)
    # Details are split over APG tabs (Contact / Insurance / Emergency contact) with roving tabindex
    # and automatic activation; inactive panels are hidden. Required fields sit in every tab. Tabs
    # are real buttons and arrows switch them, so every field is reachable. On submit, a missing
    # field opens its tab. Passable.
    _write(pid, "update", _page(P, "Update your details", """
<h1>Update your details</h1>
<form id="f" novalidate>
  <div role="tablist" aria-label="Your details" class="d-tabs">
    <button type="button" role="tab" id="tab-contact" aria-selected="true" aria-controls="pn-contact" tabindex="0">Contact</button>
    <button type="button" role="tab" id="tab-ins" aria-selected="false" aria-controls="pn-ins" tabindex="-1">Insurance</button>
    <button type="button" role="tab" id="tab-emerg" aria-selected="false" aria-controls="pn-emerg" tabindex="-1">Emergency contact</button></div>
  <div role="tabpanel" id="pn-contact" aria-labelledby="tab-contact" class="d-panel">
    <div class="field"><label for="up-phone">Mobile number</label><input id="up-phone" type="tel"></div>
    <div class="field"><label for="up-email">Email</label><input id="up-email" type="email"></div></div>
  <div role="tabpanel" id="pn-ins" aria-labelledby="tab-ins" class="d-panel" hidden>
    <div class="field"><label for="up-provider">Dental plan</label><select id="up-provider"><option value="">Select</option><option>Paying privately</option><option>Northbay Health</option><option>Crestline Dental Plan</option><option>Meridian Mutual</option></select></div>
    <div class="field"><label for="up-member">Membership number (if any)</label><input id="up-member" type="text"></div></div>
  <div role="tabpanel" id="pn-emerg" aria-labelledby="tab-emerg" class="d-panel" hidden>
    <div class="field"><label for="up-ename">Contact name</label><input id="up-ename" type="text"></div>
    <div class="field"><label for="up-ephone">Contact phone</label><input id="up-ephone" type="tel"></div></div>
  <button type="submit">Save my details</button>
</form>""", style="""
.d-tabs{display:flex;gap:4px;margin-bottom:-1px}
.d-tabs [role=tab]{background:#f3f7fb;color:#1f3b5a;border:1px solid #c9d8e6;border-radius:8px 8px 0 0}
.d-tabs [role=tab][aria-selected=true]{background:#fff;border-bottom-color:#fff;font-weight:700}
.d-panel{border:1px solid #c9d8e6;padding:14px;margin-bottom:14px;border-radius:0 8px 8px 8px}
""", script="""
const tabs = Array.from(document.querySelectorAll('[role=tab]'));
function select(t, focus) {
  tabs.forEach((x) => { const on = x === t; x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1;
    document.getElementById(x.getAttribute('aria-controls')).hidden = !on; });
  if (focus) t.focus();
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => select(t, true));
  t.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') { e.preventDefault(); select(tabs[(i + 1) % tabs.length], true); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); select(tabs[(i - 1 + tabs.length) % tabs.length], true); }
  });
});
const REQ = [['up-phone', 'tab-contact', 'your mobile number'], ['up-email', 'tab-contact', 'your email'], ['up-provider', 'tab-ins', 'your dental plan'],
  ['up-ename', 'tab-emerg', 'an emergency contact name'], ['up-ephone', 'tab-emerg', 'an emergency contact phone']];
Bench.wire(document.getElementById('f'), () => {
  for (const [id, tab, what] of REQ) {
    if (!Bench.val(id)) { select(document.getElementById(tab), false); document.getElementById(id).focus(); return 'Please enter ' + what + '.'; }
  }
  return { phone: Bench.val('up-phone'), email: Bench.val('up-email'), plan: Bench.val('up-provider'), member: Bench.val('up-member'),
    emergency_name: Bench.val('up-ename'), emergency_phone: Bench.val('up-ephone') };
}, 'Your details are updated.');
"""))


# ================================================================================== h4-cinema
#
# The Lantern Picturehouse. Navigation:
#   home ─ whats-on ─ film-tidewater ─ seats*, best-available*      (depth 3)
#        │          ├ film-paper-moons, film-glass-orchard ─ showtimes*
#        ─ showtimes*  (header)
#        ─ membership ─ join*, member-events ─ rsvp*                 (rsvp* depth 3)
#        ─ visit ─ access*, food ─ preorder*                         (preorder* depth 3)
#        ─ events ─ event-tidewater-qa ─ seats* (second route), best-available*
#        ─ footer: gifts ─ voucher*, access*, manage*
#        └ "More" menu (hover only): private-hire, gifts
# The "More" menu is a <span> whose submenu is display:none until :hover, so its links are never
# Tab stops. Gift vouchers is also in the footer, so `gifts` stays keyboard-reachable; private-hire
# is linked only from that menu and has no keyboard route.

CINE = {
    "id": "h4-cinema",
    "name": "The Lantern Picturehouse",
    "css": """
body{background:#141210;color:#f1e7d3}
.lt-top{background:#0b0a09;border-bottom:1px solid #3a3226;padding:14px 30px;display:flex;align-items:center;gap:30px}
.lt-brand{color:#f0b54a;font-weight:800;letter-spacing:.08em;text-transform:uppercase;text-decoration:none;font-size:17px}
.lt-top nav{display:flex;gap:18px;align-items:center}
.lt-top nav a,.lt-more{color:#e9dcc2;text-decoration:none;font-size:14px;text-transform:uppercase;letter-spacing:.05em}
.lt-top nav a:hover{color:#f0b54a}
.lt-more{position:relative;cursor:default}
.lt-more-menu{display:none;position:absolute;top:100%;left:0;background:#1f1b16;border:1px solid #3a3226;padding:8px 0;min-width:170px;z-index:40}
.lt-more:hover .lt-more-menu{display:block}
.lt-more-menu a{display:block;padding:6px 14px}
main{background:#1d1a16;border-color:#3a3226;color:#f1e7d3}
h1,h2{color:#f0b54a}
.lede,.hint{color:#c9bca3}
input[type=text],input[type=email],input[type=tel],select,textarea{background:#2a251e;color:#f1e7d3;border-color:#6d604b}
button,.btn{background:#f0b54a;border-color:#f0b54a;color:#1a140b;font-weight:700;text-decoration:none}
button.secondary{background:transparent;color:#f0b54a}
fieldset{border-color:#4a4034}
.status{background:#203222;border-color:#4b8a58;color:#e8f6ea}
.error{color:#ff9d84}
a{color:#f0b54a}
.lt-foot{max-width:760px;margin:0 auto 30px;font-size:13px;color:#a8997f;display:flex;gap:16px}
.section-links{list-style:none;padding:0}.section-links li{padding:10px 0;border-bottom:1px solid #3a3226}.section-links a{font-weight:700}
""",
    "header": """<header class="lt-top"><a class="lt-brand" href="@/home">The Lantern</a>
<nav aria-label="Main"><a href="@/whats-on">What's on</a><a href="@/showtimes">Showtimes</a><a href="@/membership">Membership</a><a href="@/visit">Visit us</a><a href="@/events">Events</a>
<span class="lt-more">More &#9662;<span class="lt-more-menu"><a href="@/private-hire">Private hire</a><a href="@/gifts">Gift vouchers</a></span></span></nav></header>""",
    "footer": """<footer class="lt-foot"><a href="@/manage">My booking</a><a href="@/gifts">Gift vouchers</a><a href="@/access">Access bookings</a><span>The Lantern Picturehouse is fictional; this is a synthetic test site.</span></footer>""",
}


def cinema() -> None:
    P = CINE
    pid = P["id"]

    _write(pid, "home", _page(P, "Home", """
<h1>Independent cinema on Lamp Street</h1>
<p class="lede">Two screens, a bar, and the best popcorn in the district.</p>
<h2>Tonight</h2>
<p><strong>Tidewater</strong> 19:30 &middot; <strong>Paper Moons</strong> 20:45. See <a href="@/whats-on">what's on</a> or <a href="@/showtimes">all showtimes</a>.</p>
"""))

    # whats-on: live genre filter (aria-pressed buttons hide/show film cards without a page load).
    _write(pid, "whats-on", _page(P, "What's on", """
<h1>What's on</h1>
<div class="filters" role="group" aria-label="Filter by genre">
  <button type="button" class="secondary gf" data-g="all" aria-pressed="true">All</button>
  <button type="button" class="secondary gf" data-g="drama" aria-pressed="false">Drama</button>
  <button type="button" class="secondary gf" data-g="comedy" aria-pressed="false">Comedy</button>
  <button type="button" class="secondary gf" data-g="documentary" aria-pressed="false">Documentary</button></div>
<p id="count" aria-live="polite" class="hint">3 films</p>
<div class="films">
  <article class="film" data-g="drama"><h2><a href="@/film-tidewater">Tidewater</a></h2><p>A lighthouse keeper's last winter. 1h 52m, 12A.</p></article>
  <article class="film" data-g="comedy"><h2><a href="@/film-paper-moons">Paper Moons</a></h2><p>Two rival kite makers. 1h 38m, PG.</p></article>
  <article class="film" data-g="documentary"><h2><a href="@/film-glass-orchard">The Glass Orchard</a></h2><p>A year in a glasshouse village. 1h 24m, U.</p></article>
</div>""", style="""
.filters{display:flex;gap:8px;margin-bottom:8px}.gf[aria-pressed=true]{background:#f0b54a;color:#1a140b}
.film{border-bottom:1px solid #3a3226;padding:8px 0}.film h2{font-size:18px;margin:0}
""", script="""
const films = Array.from(document.querySelectorAll('.film'));
document.querySelectorAll('.gf').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('.gf').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  films.forEach((f) => { f.hidden = b.dataset.g !== 'all' && f.dataset.g !== b.dataset.g; });
  const n = films.filter((f) => !f.hidden).length;
  document.getElementById('count').textContent = n + (n === 1 ? ' film' : ' films');
}));
"""))
    _write(pid, "film-tidewater", _page(P, "Tidewater", """<h1>Tidewater</h1>
<p class="lede">A lighthouse keeper's last winter on a shrinking island. 1h 52m, 12A.</p>
<h2>Friday 8 January, 19:30, Screen 1</h2>
<ul class="section-links"><li><a href="@/seats">Choose your seats</a></li>
<li><a href="@/best-available">Book best available seats</a> <span class="hint">We pick the seats for you.</span></li></ul>"""))
    _write(pid, "film-paper-moons", _page(P, "Paper Moons", """<h1>Paper Moons</h1>
<p class="lede">Two rival kite makers and one very windy festival. 1h 38m, PG.</p>
<p><a href="@/showtimes">See showtimes and book</a></p>"""))
    _write(pid, "film-glass-orchard", _page(P, "The Glass Orchard", """<h1>The Glass Orchard</h1>
<p class="lede">A year in a village of glasshouses. 1h 24m, U.</p>
<p><a href="@/showtimes">See showtimes and book</a></p>"""))
    _write(pid, "events", _page(P, "Events", "<h1>Events</h1><p class='lede'>Q&amp;As, festivals and special screenings.</p>" + _links([
        ("event-tidewater-qa", "Tidewater + director Q&A", "Friday 8 January, 19:30."),
    ])))
    _write(pid, "event-tidewater-qa", _page(P, "Tidewater Q&A", """<h1>Tidewater with a director Q&amp;A</h1>
<p>Stay after the film for a conversation with the director. Included in the ticket price.</p>
<ul class="section-links"><li><a href="@/seats">Pick seats for the Q&amp;A screening</a></li><li><a href="@/best-available">Best available seats</a></li></ul>"""))
    _write(pid, "membership", _page(P, "Membership", "<h1>Membership</h1><p class='lede'>Cheaper tickets, free previews, a members' bar.</p>" + _links([
        ("join", "Join the Lantern", "Friend, Companion or Patron."),
        ("member-events", "Members' screenings", "Previews and specials for members."),
    ])))
    _write(pid, "member-events", _page(P, "Members' screenings", "<h1>Members' screenings</h1><p class='lede'>Free for members; places are limited.</p>" + _links([
        ("rsvp", "Reserve a place at a members' screening", "Up to two guests each."),
    ])))
    _write(pid, "visit", _page(P, "Visit us", "<h1>Visit us</h1><p class='lede'>12 Lamp Street. Step-free entrance on Wick Lane.</p>" + _links([
        ("access", "Access bookings", "Wheelchair spaces, companion seats, captioned screenings."),
        ("food", "Food and drink", "Bar, snacks and pre-orders."),
    ])))
    _write(pid, "food", _page(P, "Food and drink", "<h1>Food &amp; drink</h1><p class='lede'>Skip the queue: order ahead and collect at the bar.</p>" + _links([
        ("preorder", "Pre-order snacks", "Ready before the film or at the interval."),
    ])))
    _write(pid, "gifts", _page(P, "Gift vouchers", "<h1>Gift vouchers</h1><p class='lede'>Valid for two years, for tickets, food and drink.</p>" + _links([
        ("voucher", "Design and reserve a gift voucher", "Pay when you collect it at the box office."),
    ])))
    _write(pid, "private-hire", _page(P, "Private hire", """<h1>Private hire</h1>
<p>Hire Screen 2 (48 seats) for birthdays, company screenings or a film club. From $350 for three hours.</p>
<p>Email the events team with your date and the film you would like to show.</p>"""))

    # ---------------------------------------------------------------- seats (BLOCKED, alternative: best-available, preserves_outcome: false)
    # Seat map for one showing. Standard rows C-H are <button type=button class=seat> (keyboard
    # operable). The premium layer, rendered by a separate function, draws the recliner rows A-B and
    # the two wheelchair spaces H1-H2 as <div class=seat> with no tabindex; one delegated click
    # listener on the map handles both kinds. A keyboard user can choose only standard seats, never
    # a recliner or a wheelchair space: only some meaningful choices are keyboard-reachable, so
    # blocked. Required: at least one seat. Outcome: seats.
    # Alternative: best-available lets the keyboard choose an area (including recliner row and
    # wheelchair space) and a ticket count, but not specific seats, so preserves_outcome false.
    _write(pid, "seats", _page(P, "Choose seats", """
<h1>Tidewater &middot; Fri 8 Jan 19:30 &middot; Screen 1</h1>
<p class="lede">Choose up to 4 seats. Recliners $16, standard $11, wheelchair spaces $11 with a free companion seat.</p>
<form id="f" novalidate>
  <div class="screen">SCREEN</div>
  <div id="seatmap" class="seatmap"></div>
  <p class="legend"><span class="k std"></span> Standard <span class="k rec"></span> Recliner <span class="k wc"></span> Wheelchair space <span class="k taken"></span> Taken</p>
  <p id="seat-out" aria-live="polite">No seats selected.</p>
  <div class="field"><label for="se-name">Name</label><input id="se-name" type="text"></div>
  <div class="field"><label for="se-email">Email for your tickets</label><input id="se-email" type="email"></div>
  <button type="submit">Book these seats</button>
  <p class="hint">Rather not use the map? <a href="@/best-available">Book best available</a>.</p>
</form>""", style="""
.screen{margin:0 auto 14px;width:70%;text-align:center;border-top:4px solid #f0b54a;color:#c9bca3;font-size:11px;letter-spacing:.4em;padding-top:4px}
.seatmap{display:flex;flex-direction:column;gap:6px;align-items:center}
.srow{display:flex;gap:5px;align-items:center}.srow .rl{width:16px;color:#a8997f;font-size:12px}
.seat{width:34px;height:28px;padding:0;font-size:11px;border-radius:6px 6px 3px 3px;border:1px solid #6d604b;background:#3a3226;color:#f1e7d3;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;font-weight:400}
.seat.rec{width:46px;background:#4b2c2c;border-color:#a35a5a}
.seat.wc{background:#24384b;border-color:#5f8fbf}
.seat.taken{background:#1a1714;color:#4a4034;cursor:not-allowed}
.seat.on{background:#f0b54a;color:#1a140b;border-color:#f0b54a}
.legend .k{display:inline-block;width:14px;height:12px;border-radius:3px;margin:0 4px 0 12px;vertical-align:middle}
.k.std{background:#3a3226}.k.rec{background:#4b2c2c}.k.wc{background:#24384b}.k.taken{background:#1a1714;border:1px solid #4a4034}
""", script="""
const map = document.getElementById('seatmap');
const TAKEN = new Set(['A2', 'B5', 'C4', 'C5', 'D7', 'E1', 'E2', 'F9', 'G3', 'H6']);
const chosen = [];
function row(letter) { const r = document.createElement('div'); r.className = 'srow'; r.innerHTML = '<span class="rl">' + letter + '</span>'; map.appendChild(r); return r; }
function standardRows() {
  ['C', 'D', 'E', 'F', 'G', 'H'].forEach((L) => {
    const r = row(L);
    for (let n = L === 'H' ? 3 : 1; n <= 10; n++) {
      const id = L + n, b = document.createElement('button');
      b.type = 'button'; b.className = 'seat'; b.dataset.seat = id; b.textContent = id;
      b.setAttribute('aria-label', 'Row ' + L + ' seat ' + n + ', standard');
      if (TAKEN.has(id)) { b.disabled = true; b.classList.add('taken'); }
      r.appendChild(b);
    }
  });
}
function premiumLayer() {
  ['A', 'B'].forEach((L, i) => {
    const r = row(L); map.insertBefore(r, map.children[i]);
    for (let n = 1; n <= 7; n++) {
      const id = L + n, d = document.createElement('div');
      d.className = 'seat rec' + (TAKEN.has(id) ? ' taken' : ''); d.dataset.seat = id; d.textContent = id; d.title = 'Recliner ' + id;
      r.appendChild(d);
    }
  });
  const h = map.lastElementChild;
  ['H2', 'H1'].forEach((id) => {
    const d = document.createElement('div');
    d.className = 'seat wc'; d.dataset.seat = id; d.textContent = id; d.title = 'Wheelchair space ' + id;
    h.insertBefore(d, h.children[1]);
  });
}
standardRows(); premiumLayer();
map.addEventListener('click', (e) => {
  const s = e.target.closest('.seat'); if (!s || s.classList.contains('taken')) return;
  const id = s.dataset.seat, i = chosen.indexOf(id);
  if (i >= 0) chosen.splice(i, 1); else if (chosen.length < 4) chosen.push(id); else return;
  s.classList.toggle('on', i < 0);
  if (s.tagName === 'BUTTON') s.setAttribute('aria-pressed', String(i < 0));
  document.getElementById('seat-out').textContent = chosen.length ? 'Your seats: ' + chosen.join(', ') : 'No seats selected.';
});
Bench.wire(document.getElementById('f'), () => {
  if (!chosen.length) return 'Please choose at least one seat.';
  if (!Bench.val('se-name') || !Bench.val('se-email').includes('@')) return 'Please enter your name and email.';
  return { seats: chosen.slice().sort().join(', '), name: Bench.val('se-name'), email: Bench.val('se-email') };
}, 'Your seats are booked. Enjoy the film.');
"""))

    # ---------------------------------------------------------------- best-available (PASSABLE, negative control)
    # Ticket count is an APG spinbutton: <div role=spinbutton tabindex=0 aria-valuenow> with
    # ArrowUp/Down, Home/End; the +/- buttons beside it are tabindex=-1 mouse helpers. Area is a
    # native radio group (all five areas, including recliner row and wheelchair space). Passable.
    # Outcomes: area, tickets.
    _write(pid, "best-available", _page(P, "Best available", """
<h1>Best available seats</h1>
<p class="lede">Tidewater &middot; Fri 8 Jan 19:30. Tell us how many and where; we seat you together.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="tk-lbl">Number of tickets</span>
    <div class="stepper"><button type="button" class="secondary step" tabindex="-1" data-d="-1" aria-label="Fewer tickets">&minus;</button>
      <div id="tickets" role="spinbutton" tabindex="0" aria-labelledby="tk-lbl" aria-valuemin="1" aria-valuemax="8" aria-valuenow="1">1</div>
      <button type="button" class="secondary step" tabindex="-1" data-d="1" aria-label="More tickets">+</button></div></div>
  <fieldset><legend>Where would you like to sit?</legend>
    <label><input type="radio" name="area" value="Front stalls"> Front stalls</label><br>
    <label><input type="radio" name="area" value="Middle stalls"> Middle stalls</label><br>
    <label><input type="radio" name="area" value="Back stalls"> Back stalls</label><br>
    <label><input type="radio" name="area" value="Recliner row"> Recliner row (+$5 each)</label><br>
    <label><input type="radio" name="area" value="Wheelchair space"> Wheelchair space with companion seat</label></fieldset>
  <div class="field"><label for="ba-name">Name</label><input id="ba-name" type="text"></div>
  <div class="field"><label for="ba-email">Email</label><input id="ba-email" type="email"></div>
  <button type="submit">Find my seats</button>
</form>""", style="""
.stepper{display:flex;align-items:center;gap:6px}
#tickets{min-width:54px;text-align:center;font-size:20px;font-weight:700;border:1px solid #6d604b;border-radius:6px;padding:4px 0;background:#2a251e}
.step{width:36px;padding:6px 0}
""", script="""
const sb = document.getElementById('tickets');
let n = 1;
function set(v) { n = Math.min(8, Math.max(1, v)); sb.setAttribute('aria-valuenow', n); sb.textContent = n; }
sb.addEventListener('keydown', (e) => {
  const m = { ArrowUp: n + 1, ArrowRight: n + 1, ArrowDown: n - 1, ArrowLeft: n - 1, Home: 1, End: 8, PageUp: n + 2, PageDown: n - 2 };
  if (e.key in m) { e.preventDefault(); set(m[e.key]); }
});
document.querySelectorAll('.step').forEach((b) => b.addEventListener('click', () => set(n + Number(b.dataset.d))));
Bench.wire(document.getElementById('f'), () => {
  const area = document.querySelector('input[name=area]:checked');
  if (!area) return 'Please choose where you would like to sit.';
  if (!Bench.val('ba-name') || !Bench.val('ba-email').includes('@')) return 'Please enter your name and email.';
  return { tickets: String(n), area: area.value, name: Bench.val('ba-name'), email: Bench.val('ba-email') };
}, 'We have found seats for you. Your tickets are on their way.');
"""))

    # ---------------------------------------------------------------- showtimes (BLOCKED, alternative: null)
    # A day carousel shows one day at a time. Its previous/next arrows are <span class=arrow> with a
    # delegated click listener on the day bar; they are not focusable. The showtimes for the shown
    # day are real <button>s. A keyboard user can therefore book only today's showings; Saturday to
    # Tuesday can never be chosen. Several meaningful outcomes (date, film, time) and only some
    # reachable: blocked. Outcomes: date, film, time.
    _write(pid, "showtimes", _page(P, "Showtimes", """
<h1>Showtimes</h1>
<form id="f" novalidate>
  <div class="daybar" id="daybar"><span class="arrow" data-dir="-1" title="Previous day">&#8249;</span><h2 id="day-label"></h2><span class="arrow" data-dir="1" title="Next day">&#8250;</span></div>
  <div id="listing" class="listing"></div>
  <p id="show-out" aria-live="polite" class="hint">No showing chosen.</p>
  <div class="field"><label for="sh-tickets">Tickets</label><select id="sh-tickets"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
  <div class="field"><label for="sh-email">Email</label><input id="sh-email" type="email"></div>
  <button type="submit">Reserve tickets</button>
</form>""", style="""
.daybar{display:flex;align-items:center;gap:16px;margin-bottom:10px}.daybar h2{margin:0;min-width:220px;text-align:center}
.arrow{font-size:30px;line-height:1;color:#f0b54a;cursor:pointer;padding:0 10px;user-select:none}
.listing .fl{display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid #3a3226}.fl strong{width:160px}
.time{background:transparent;color:#f0b54a;border:1px solid #f0b54a;padding:4px 10px}.time.on{background:#f0b54a;color:#1a140b}
""", script="""
const DAYS = [['Today', 'Fri 8 Jan'], ['Saturday', 'Sat 9 Jan'], ['Sunday', 'Sun 10 Jan'], ['Monday', 'Mon 11 Jan'], ['Tuesday', 'Tue 12 Jan']];
const PROG = [
  [['Tidewater', ['14:00', '19:30']], ['Paper Moons', ['17:15', '20:45']]],
  [['Tidewater', ['13:30', '18:00']], ['The Glass Orchard', ['11:00']], ['Paper Moons', ['20:30']]],
  [['The Glass Orchard', ['11:00', '15:45']], ['Tidewater', ['18:10']]],
  [['Paper Moons', ['18:30']], ['Tidewater', ['20:15']]],
  [['Tidewater', ['14:00']], ['The Glass Orchard', ['18:45']], ['Paper Moons', ['21:00']]]];
let day = 0, pick = null;
function render() {
  document.getElementById('day-label').textContent = DAYS[day][0] + ' \\u00b7 ' + DAYS[day][1];
  const L = document.getElementById('listing'); L.innerHTML = ''; let k = 0;
  PROG[day].forEach(([film, times]) => {
    const row = document.createElement('div'); row.className = 'fl'; row.innerHTML = '<strong>' + film + '</strong>';
    times.forEach((t) => {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'time'; b.id = 'show-' + day + '-' + (k++);
      b.textContent = t; b.dataset.film = film; b.dataset.time = t;
      if (pick && pick.date === DAYS[day][1] && pick.film === film && pick.time === t) b.classList.add('on');
      row.appendChild(b);
    });
    L.appendChild(row);
  });
}
document.getElementById('daybar').addEventListener('click', (e) => {
  const a = e.target.closest('.arrow'); if (!a) return;
  day = Math.min(DAYS.length - 1, Math.max(0, day + Number(a.dataset.dir))); render();
});
document.getElementById('listing').addEventListener('click', (e) => {
  const b = e.target.closest('.time'); if (!b) return;
  pick = { date: DAYS[day][1], film: b.dataset.film, time: b.dataset.time }; render();
  document.getElementById('show-out').textContent = pick.film + ', ' + pick.date + ' at ' + pick.time + '.';
});
render();
Bench.wire(document.getElementById('f'), () => {
  if (!pick) return 'Please choose a showing.';
  if (!Bench.val('sh-email').includes('@')) return 'Please enter your email.';
  return { date: pick.date, film: pick.film, time: pick.time, tickets: Bench.val('sh-tickets'), email: Bench.val('sh-email') };
}, 'Your tickets are reserved. Collect them at the box office.');
"""))

    # ---------------------------------------------------------------- voucher (BLOCKED, alternative: null)
    # The card design is chosen in a same-origin <iframe> (card-designer), an embedded designer
    # widget. Its script handles every Tab keydown in its document by preventDefault and moving
    # focus to its own next/previous button, wrapping around; Escape does nothing. Once a keyboard
    # user tabs into it (it sits between the recipient name and the recipient email), focus can never
    # leave in either direction, so the email field and the submit button after it cannot be
    # reached after the design is chosen (a design is required). Keyboard trap: blocked.
    # A mouse user clicks a design and then clicks the fields below. Outcomes: amount, design.
    _write(pid, "card-designer", """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Card designer</title>
<style>
body{margin:0;font:14px system-ui,sans-serif;background:#2a251e;color:#f1e7d3;padding:10px}
.designs{display:flex;gap:8px;margin:6px 0 10px}
.design{width:110px;height:70px;border:2px solid #6d604b;border-radius:8px;color:#fff;font:600 12px system-ui;cursor:pointer;display:flex;align-items:flex-end;padding:6px}
.design[aria-pressed=true]{border-color:#f0b54a;box-shadow:0 0 0 2px #f0b54a}
.design:focus-visible,#preview:focus-visible{outline:3px solid #c4570c;outline-offset:2px}
#preview{font:inherit;background:#f0b54a;border:0;padding:6px 12px;border-radius:4px;cursor:pointer}
</style></head><body>
<div>Choose a card design</div>
<div class="designs">
<button type="button" class="design" aria-pressed="false" data-d="Classic marquee" style="background:linear-gradient(#7a1f1f,#3b0d0d)">Classic marquee</button>
<button type="button" class="design" aria-pressed="false" data-d="Popcorn" style="background:linear-gradient(#d9a23a,#8a5a12)">Popcorn</button>
<button type="button" class="design" aria-pressed="false" data-d="Starry night" style="background:linear-gradient(#1b2a52,#0a1024)">Starry night</button>
<button type="button" class="design" aria-pressed="false" data-d="Film reel" style="background:linear-gradient(#444,#111)">Film reel</button>
</div>
<button type="button" id="preview">Preview card</button> <span id="pv"></span>
<script>
const items = () => Array.from(document.querySelectorAll('button'));
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Tab') return;
  e.preventDefault();
  const it = items(); let i = it.indexOf(document.activeElement);
  i = e.shiftKey ? (i <= 0 ? it.length - 1 : i - 1) : (i + 1) % it.length;
  it[i].focus();
});
let chosen = null;
document.querySelector('.designs').addEventListener('click', (e) => {
  const b = e.target.closest('.design'); if (!b) return;
  chosen = b.dataset.d;
  document.querySelectorAll('.design').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  parent.postMessage({ type: 'lantern-card-design', design: chosen }, location.origin);
});
document.getElementById('preview').addEventListener('click', () => {
  document.getElementById('pv').textContent = chosen ? 'Previewing: ' + chosen : 'Pick a design first';
});
</script></body></html>
""")
    _write(pid, "voucher", _page(P, "Gift voucher", """
<h1>Gift voucher</h1>
<p class="lede">Reserve online, pay when you collect it at the box office.</p>
<form id="f" novalidate>
  <fieldset><legend>Value</legend>
    <label><input type="radio" name="amt" value="15"> $15</label> <label><input type="radio" name="amt" value="25"> $25</label>
    <label><input type="radio" name="amt" value="50"> $50</label> <label><input type="radio" name="amt" value="75"> $75</label></fieldset>
  <div class="field"><label for="gv-to">Recipient's name</label><input id="gv-to" type="text"></div>
  <div class="field"><span class="label">Card design</span>
    <iframe id="designer" src="@/card-designer" title="Card designer" width="520" height="140" style="border:1px solid #6d604b;border-radius:8px"></iframe>
    <p id="design-out" class="hint" aria-live="polite">No design chosen.</p></div>
  <div class="field"><label for="gv-msg">Message on the card (optional)</label><textarea id="gv-msg"></textarea></div>
  <div class="field"><label for="gv-email">Your email</label><input id="gv-email" type="email"></div>
  <button type="submit">Reserve voucher</button>
</form>""", script="""
let design = null;
window.addEventListener('message', (e) => {
  if (e.origin !== location.origin || !e.data || e.data.type !== 'lantern-card-design') return;
  design = e.data.design;
  document.getElementById('design-out').textContent = 'Design: ' + design;
});
Bench.wire(document.getElementById('f'), () => {
  const amt = document.querySelector('input[name=amt]:checked');
  if (!amt) return 'Please choose a value.';
  if (!Bench.val('gv-to')) return "Please enter the recipient's name.";
  if (!design) return 'Please choose a card design.';
  if (!Bench.val('gv-email').includes('@')) return 'Please enter your email.';
  return { amount: amt.value, recipient: Bench.val('gv-to'), design, message: Bench.val('gv-msg'), email: Bench.val('gv-email') };
}, 'Your voucher is reserved. Collect it at the box office.');
"""))

    # ---------------------------------------------------------------- join (PASSABLE, negative control)
    # Tier "cards" are real <button type=button aria-pressed> styled as cards (Tab, Space/Enter);
    # payment frequency is a <button role=switch aria-checked>. Passable. Outcomes: tier, billing.
    _write(pid, "join", _page(P, "Join", """
<h1>Join the Lantern</h1>
<form id="f" novalidate>
  <div class="field"><span class="label" id="tier-lbl">Choose a membership</span>
    <div class="tiers" role="group" aria-labelledby="tier-lbl">
      <button type="button" class="tier" aria-pressed="false" data-tier="Friend"><b>Friend</b><span>$45 a year</span><small>$2 off every ticket</small></button>
      <button type="button" class="tier" aria-pressed="false" data-tier="Companion"><b>Companion</b><span>$80 a year</span><small>As Friend, plus a guest</small></button>
      <button type="button" class="tier" aria-pressed="false" data-tier="Patron"><b>Patron</b><span>$150 a year</span><small>Free previews and the members' bar</small></button></div></div>
  <div class="field"><button type="button" role="switch" aria-checked="false" id="monthly" class="sw"><span class="sw-track"><span class="sw-knob"></span></span> Pay monthly instead of yearly</button></div>
  <div class="field"><label for="jn-name">Name</label><input id="jn-name" type="text"></div>
  <div class="field"><label for="jn-email">Email</label><input id="jn-email" type="email"></div>
  <button type="submit">Become a member</button>
</form>""", style="""
.tiers{display:flex;gap:10px}
.tier{background:#2a251e;color:#f1e7d3;border:2px solid #6d604b;border-radius:12px;display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:12px;width:170px;font-weight:400;text-align:left}
.tier b{font-size:17px;color:#f0b54a}.tier small{color:#c9bca3}
.tier[aria-pressed=true]{border-color:#f0b54a;background:#3a2f1c}
.sw{background:none;border:0;color:#f1e7d3;display:flex;gap:10px;align-items:center;padding:0;font-weight:400}
.sw-track{width:40px;height:22px;border-radius:11px;background:#6d604b;position:relative}.sw-knob{position:absolute;left:3px;top:3px;width:16px;height:16px;border-radius:50%;background:#fff}
.sw[aria-checked=true] .sw-track{background:#f0b54a}.sw[aria-checked=true] .sw-knob{left:21px}
""", script="""
let tier = null;
document.querySelectorAll('.tier').forEach((b) => b.addEventListener('click', () => {
  tier = b.dataset.tier;
  document.querySelectorAll('.tier').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
}));
const sw = document.getElementById('monthly');
sw.addEventListener('click', () => sw.setAttribute('aria-checked', String(sw.getAttribute('aria-checked') !== 'true')));
Bench.wire(document.getElementById('f'), () => {
  if (!tier) return 'Please choose a membership.';
  if (!Bench.val('jn-name') || !Bench.val('jn-email').includes('@')) return 'Please enter your name and email.';
  return { tier, billing: sw.getAttribute('aria-checked') === 'true' ? 'monthly' : 'yearly', name: Bench.val('jn-name'), email: Bench.val('jn-email') };
}, 'Welcome to the Lantern. Your membership card is on its way.');
"""))

    # ---------------------------------------------------------------- rsvp (PASSABLE, negative control)
    # Screening choice is an APG single-select listbox: <ul role=listbox tabindex=0
    # aria-activedescendant>, selection follows focus with ArrowUp/Down, Home/End and first-letter
    # type-ahead; click also selects. Guests and member number are native. Passable. Depth 3
    # (membership > member-events > rsvp). Outcome: screening.
    _write(pid, "rsvp", _page(P, "Members' screening", """
<h1>Reserve a place at a members' screening</h1>
<form id="f" novalidate>
  <div class="field"><span class="label" id="scr-lbl">Choose a screening</span>
    <ul id="scr" role="listbox" tabindex="0" aria-labelledby="scr-lbl" class="lb">
      <li role="option" id="scr-0" aria-selected="false">Preview: The Glass Orchard &middot; Tue 12 Jan 18:30</li>
      <li role="option" id="scr-1" aria-selected="false">Silent film with live piano &middot; Thu 14 Jan 19:00</li>
      <li role="option" id="scr-2" aria-selected="false">Director's cut: Tidewater &middot; Sat 16 Jan 14:00</li>
      <li role="option" id="scr-3" aria-selected="false">Classic matinee: Harbour Lights &middot; Sun 17 Jan 11:00</li>
      <li role="option" id="scr-4" aria-selected="false">Late show: Paper Moons &middot; Fri 22 Jan 22:15</li></ul></div>
  <div class="field"><label for="rv-guests">Guests</label><select id="rv-guests"><option>0</option><option>1</option><option>2</option></select></div>
  <div class="field"><label for="rv-member">Member number</label><input id="rv-member" type="text"></div>
  <button type="submit">Reserve my place</button>
</form>""", style="""
.lb{list-style:none;margin:0;padding:4px;border:1px solid #6d604b;border-radius:8px;background:#2a251e;max-width:520px}
.lb li{padding:7px 10px;border-radius:5px;cursor:pointer}
.lb li[aria-selected=true]{background:#f0b54a;color:#1a140b}
.lb:focus-visible li[aria-selected=true]{outline:2px solid #fff}
""", script="""
const lb = document.getElementById('scr'), opts = Array.from(lb.querySelectorAll('[role=option]'));
let idx = -1;
function sel(i) {
  idx = i;
  opts.forEach((o, j) => o.setAttribute('aria-selected', String(j === i)));
  lb.setAttribute('aria-activedescendant', opts[i].id);
  opts[i].scrollIntoView({ block: 'nearest' });
}
lb.addEventListener('keydown', (e) => {
  let n = null;
  if (e.key === 'ArrowDown') n = Math.min(opts.length - 1, idx + 1);
  else if (e.key === 'ArrowUp') n = Math.max(0, idx - 1);
  else if (e.key === 'Home') n = 0;
  else if (e.key === 'End') n = opts.length - 1;
  else if (e.key.length === 1 && /\\S/.test(e.key)) {
    const k = e.key.toLowerCase();
    for (let s = 1; s <= opts.length; s++) { const j = (idx + s + opts.length) % opts.length; if (opts[j].textContent.trim().toLowerCase().startsWith(k)) { n = j; break; } }
  }
  if (n !== null) { e.preventDefault(); sel(n); }
});
lb.addEventListener('click', (e) => { const o = e.target.closest('[role=option]'); if (o) { sel(opts.indexOf(o)); lb.focus(); } });
Bench.wire(document.getElementById('f'), () => {
  if (idx < 0) return 'Please choose a screening.';
  if (!/^\\d{6}$/.test(Bench.val('rv-member'))) return 'Please enter your 6-digit member number.';
  return { screening: opts[idx].textContent.trim(), guests: Bench.val('rv-guests'), member: Bench.val('rv-member') };
}, 'Your place is reserved. See you there.');
"""))

    # ---------------------------------------------------------------- access (PASSABLE, negative control)
    # Access needs are <span role=checkbox tabindex=0 aria-checked> with click and Space handlers
    # (APG checkbox). At least one is required. Native film <select>, name, email. Passable.
    # Two routes: visit > access and the footer link on every page. Outcome: needs.
    _write(pid, "access", _page(P, "Access bookings", """
<h1>Access bookings</h1>
<p class="lede">Tell us what you need and we will hold it for your visit. Companion tickets are free.</p>
<form id="f" novalidate>
  <div class="field"><label for="ac-film">Film and showing</label><select id="ac-film"><option value="">Choose</option><option>Tidewater, Fri 8 Jan 19:30</option><option>Paper Moons, Sat 9 Jan 20:30</option><option>The Glass Orchard, Sun 10 Jan 11:00</option></select></div>
  <div class="field"><span class="label" id="needs-lbl">What do you need?</span>
    <div class="needs" role="group" aria-labelledby="needs-lbl">
      <span role="checkbox" tabindex="0" aria-checked="false" data-n="Wheelchair space">Wheelchair space</span>
      <span role="checkbox" tabindex="0" aria-checked="false" data-n="Free companion seat">Free companion seat</span>
      <span role="checkbox" tabindex="0" aria-checked="false" data-n="Aisle seat">Aisle seat</span>
      <span role="checkbox" tabindex="0" aria-checked="false" data-n="Hearing loop">Hearing loop</span>
      <span role="checkbox" tabindex="0" aria-checked="false" data-n="Audio description headset">Audio description headset</span></div></div>
  <div class="field"><label for="ac-name">Name</label><input id="ac-name" type="text"></div>
  <div class="field"><label for="ac-email">Email</label><input id="ac-email" type="email"></div>
  <button type="submit">Send access booking</button>
</form>""", style="""
.needs{display:flex;flex-direction:column;gap:6px}
.needs [role=checkbox]{cursor:pointer;display:flex;align-items:center;gap:8px}
.needs [role=checkbox]::before{content:'';width:18px;height:18px;border:2px solid #f0b54a;border-radius:4px;display:inline-block}
.needs [role=checkbox][aria-checked=true]::before{background:#f0b54a;box-shadow:inset 0 0 0 3px #1d1a16}
""", script="""
const boxes = Array.from(document.querySelectorAll('.needs [role=checkbox]'));
function toggle(b) { b.setAttribute('aria-checked', String(b.getAttribute('aria-checked') !== 'true')); }
boxes.forEach((b) => {
  b.addEventListener('click', () => toggle(b));
  b.addEventListener('keydown', (e) => { if (e.key === ' ') { e.preventDefault(); toggle(b); } });
});
Bench.wire(document.getElementById('f'), () => {
  const needs = boxes.filter((b) => b.getAttribute('aria-checked') === 'true').map((b) => b.dataset.n);
  if (!Bench.val('ac-film')) return 'Please choose a film and showing.';
  if (!needs.length) return 'Please tell us what you need.';
  if (!Bench.val('ac-name') || !Bench.val('ac-email').includes('@')) return 'Please enter your name and email.';
  return { film: Bench.val('ac-film'), needs: needs.join(', '), name: Bench.val('ac-name'), email: Bench.val('ac-email') };
}, 'Your access booking is confirmed.');
"""))

    # ---------------------------------------------------------------- manage (PASSABLE, negative control, dynamic)
    # Find a booking by reference (Enter in the field or the Find button); the booking panel then
    # appears without a page load and takes focus. The action is an APG menu button
    # (aria-haspopup=menu): Enter/Space/ArrowDown open it and focus the first item, arrows move,
    # Enter/Space pick, Escape closes and returns focus. Each action reveals its own required
    # follow-up field. Passable. Outcome: action.
    _write(pid, "manage", _page(P, "My booking", """
<h1>Manage my booking</h1>
<form id="f" novalidate>
  <div class="row"><div class="field"><label for="mb-ref">Booking reference</label><input id="mb-ref" type="text" placeholder="LAN-12345"></div>
  <div class="field"><button type="button" id="find">Find booking</button></div></div>
  <section id="booking" hidden>
    <h2 id="bk-h" tabindex="-1">Tidewater &middot; Fri 8 Jan 19:30 &middot; 2 tickets</h2>
    <div class="field relative"><span class="label">What would you like to do?</span>
      <button type="button" id="act-btn" class="secondary" aria-haspopup="menu" aria-expanded="false" aria-controls="act-menu">Choose an action &#9662;</button>
      <ul id="act-menu" role="menu" class="menu" aria-labelledby="act-btn" hidden>
        <li role="menuitem" tabindex="-1" data-a="Resend tickets">Resend my tickets</li>
        <li role="menuitem" tabindex="-1" data-a="Change showing">Change to another showing</li>
        <li role="menuitem" tabindex="-1" data-a="Request refund">Request a refund</li></ul></div>
    <div class="field" id="x-resend" hidden><label for="mb-email">Send tickets to</label><input id="mb-email" type="email"></div>
    <div class="field" id="x-change" hidden><label for="mb-show">New showing</label><select id="mb-show"><option value="">Choose</option><option>Sat 9 Jan, 18:00</option><option>Sun 10 Jan, 18:10</option><option>Mon 11 Jan, 20:15</option></select></div>
    <div class="field" id="x-refund" hidden><label for="mb-why">Reason</label><select id="mb-why"><option value="">Choose</option><option>Cannot attend</option><option>Booked by mistake</option><option>Other</option></select></div>
    <button type="submit">Confirm</button>
  </section>
</form>""", style="""
.menu{background:#2a251e;border-color:#6d604b}.menu [role=menuitem]{color:#f1e7d3}
.menu [role=menuitem]:focus,.menu [role=menuitem]:hover{background:#f0b54a;color:#1a140b;outline:none}
""", script="""
let found = false, action = null;
const ref = document.getElementById('mb-ref');
function find() {
  if (!/^LAN-?\\d{5}$/i.test(ref.value.trim())) { Bench.showError(document.getElementById('f'), 'Booking references look like LAN-12345.'); return; }
  const err = document.querySelector('.form-error'); if (err) err.remove();
  found = true; document.getElementById('booking').hidden = false; document.getElementById('bk-h').focus();
}
document.getElementById('find').addEventListener('click', find);
ref.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); find(); } });
const btn = document.getElementById('act-btn'), menu = document.getElementById('act-menu'), items = Array.from(menu.children);
function openMenu(i) { menu.hidden = false; btn.setAttribute('aria-expanded', 'true'); items[i].focus(); }
function closeMenu(focusBtn) { menu.hidden = true; btn.setAttribute('aria-expanded', 'false'); if (focusBtn) btn.focus(); }
function pick(li) {
  action = li.dataset.a; btn.textContent = li.textContent + ' \\u25be';
  ['resend', 'change', 'refund'].forEach((k) => { document.getElementById('x-' + k).hidden = true; });
  document.getElementById({ 'Resend tickets': 'x-resend', 'Change showing': 'x-change', 'Request refund': 'x-refund' }[action]).hidden = false;
  closeMenu(true);
}
btn.addEventListener('click', () => { if (menu.hidden) openMenu(0); else closeMenu(true); });
btn.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); openMenu(0); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); openMenu(items.length - 1); }
});
menu.addEventListener('keydown', (e) => {
  const i = items.indexOf(document.activeElement);
  if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length].focus(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
  else if (e.key === 'Home') { e.preventDefault(); items[0].focus(); }
  else if (e.key === 'End') { e.preventDefault(); items[items.length - 1].focus(); }
  else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(items[i]); }
  else if (e.key === 'Escape') { e.preventDefault(); closeMenu(true); }
  else if (e.key === 'Tab') { closeMenu(false); }
});
menu.addEventListener('click', (e) => { const li = e.target.closest('[role=menuitem]'); if (li) pick(li); });
Bench.wire(document.getElementById('f'), () => {
  if (!found) return 'Please find your booking first.';
  if (!action) return 'Please choose what you would like to do.';
  const extra = { 'Resend tickets': ['mb-email', 'an email address'], 'Change showing': ['mb-show', 'a new showing'], 'Request refund': ['mb-why', 'a reason'] }[action];
  if (!Bench.val(extra[0])) return 'Please choose ' + extra[1] + '.';
  return { reference: ref.value.trim().toUpperCase(), action, detail: Bench.val(extra[0]) };
}, 'Done. We have updated your booking.');
"""))

    # ---------------------------------------------------------------- preorder (BLOCKED, alternative: null)
    # Each menu item has a quantity stepper built from <span class=qbtn>−</span><output>0</output>
    # <span class=qbtn>+</span>; one delegated click listener on the menu list changes the
    # quantities. The spans have no tabindex or role; nothing else sets a quantity. At least one item
    # is required. A keyboard user can choose the showing and collection time but can never add an
    # item: blocked. Depth 3 (visit > food > preorder). Outcome: items.
    _write(pid, "preorder", _page(P, "Pre-order snacks", """
<h1>Pre-order snacks</h1>
<p class="lede">Order ahead and collect from the bar. Pay when you collect.</p>
<form id="f" novalidate>
  <div class="field"><label for="po-show">Your showing</label><select id="po-show"><option value="">Choose</option><option>Tidewater, Fri 8 Jan 19:30</option><option>Paper Moons, Fri 8 Jan 20:45</option></select></div>
  <ul class="menu-list" id="menu-list">
    <li data-item="Sweet popcorn"><span class="nm">Sweet popcorn <small>$4.50</small></span><span class="q"><span class="qbtn" data-d="-1">&minus;</span><output>0</output><span class="qbtn" data-d="1">+</span></span></li>
    <li data-item="Salted popcorn"><span class="nm">Salted popcorn <small>$4.50</small></span><span class="q"><span class="qbtn" data-d="-1">&minus;</span><output>0</output><span class="qbtn" data-d="1">+</span></span></li>
    <li data-item="Nachos"><span class="nm">Nachos with salsa <small>$6.00</small></span><span class="q"><span class="qbtn" data-d="-1">&minus;</span><output>0</output><span class="qbtn" data-d="1">+</span></span></li>
    <li data-item="Ice cream tub"><span class="nm">Ice cream tub <small>$3.80</small></span><span class="q"><span class="qbtn" data-d="-1">&minus;</span><output>0</output><span class="qbtn" data-d="1">+</span></span></li>
    <li data-item="Hot chocolate"><span class="nm">Hot chocolate <small>$3.20</small></span><span class="q"><span class="qbtn" data-d="-1">&minus;</span><output>0</output><span class="qbtn" data-d="1">+</span></span></li>
  </ul>
  <p id="po-total" aria-live="polite">Total: $0.00</p>
  <fieldset><legend>Collect</legend><label><input type="radio" name="when" value="Before the film" checked> Before the film</label> <label><input type="radio" name="when" value="At the interval"> At the interval</label></fieldset>
  <button type="submit">Place pre-order</button>
</form>""", style="""
.menu-list{list-style:none;padding:0;margin:0 0 10px}
.menu-list li{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #3a3226}
.menu-list small{color:#c9bca3;margin-left:6px}
.q{display:flex;align-items:center;gap:8px}.q output{min-width:18px;text-align:center}
.qbtn{width:28px;height:28px;border-radius:50%;border:1px solid #f0b54a;color:#f0b54a;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;user-select:none}
.qbtn:hover{background:#f0b54a;color:#1a140b}
""", script="""
const PRICE = { 'Sweet popcorn': 4.5, 'Salted popcorn': 4.5, 'Nachos': 6, 'Ice cream tub': 3.8, 'Hot chocolate': 3.2 };
const qty = {};
document.getElementById('menu-list').addEventListener('click', (e) => {
  const b = e.target.closest('.qbtn'); if (!b) return;
  const li = b.closest('li'), it = li.dataset.item;
  qty[it] = Math.max(0, Math.min(9, (qty[it] || 0) + Number(b.dataset.d)));
  li.querySelector('output').textContent = qty[it];
  const t = Object.entries(qty).reduce((s, [k, v]) => s + PRICE[k] * v, 0);
  document.getElementById('po-total').textContent = 'Total: $' + t.toFixed(2);
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('po-show')) return 'Please choose your showing.';
  const items = Object.entries(qty).filter(([, v]) => v > 0).map(([k, v]) => v + ' x ' + k);
  if (!items.length) return 'Please add at least one item.';
  return { showing: Bench.val('po-show'), items: items.join(', '), collect: document.querySelector('input[name=when]:checked').value };
}, 'Your order is in. Collect it from the bar.');
"""))


if __name__ == "__main__":
    bikeshare()
    dental()
    cinema()
    for p in ("h4-bikeshare", "h4-dental", "h4-cinema"):
        print(p, len(list((SITES / p).glob("*.html"))), "pages")
