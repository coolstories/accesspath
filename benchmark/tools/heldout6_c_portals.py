#!/usr/bin/env python3
"""heldout6, author c: three held-out portals for the Phase 6 evaluation.

Portals (all organisations and people are fictional):

  h6-marina      Saltmarsh Reach Marina & Boatyard     static, multi-level (start -> section -> sub-section -> task)
  h6-allotments  Furrowbank & Hollins Lane Allotment Society   members' area one level down
  h6-salon       Copper & Fern Hair and Beauty         dynamic application (URL-state wizard, live filters, toasts,
                                                       web components, an embedded same-origin booking iframe)

Every workflow page records a successful task with Bench.submit(fields) and shows a role="status" confirmation with
an <h2>. Lookup and filter pages (tides, waitlist-check, stylists) show their result in a role="status" region; the
lookup request itself is the recorded submission, as a real site would query its server.

The construction of each page and the reason for its label are documented in the comment above the function that
writes it. Nothing in the served HTML reveals a label.

Run:  python benchmark/tools/heldout6_c_portals.py
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITES = ROOT / "benchmark" / "sites"


# ====================================================================================================== page shell

THEMES: dict[str, dict] = {}


def theme(portal: str, name: str, nav: list[tuple[str, str]], footer: list[tuple[str, str]], css: str,
          nav_extra: str = "") -> None:
    THEMES[portal] = {"name": name, "nav": nav, "footer": footer, "css": css, "nav_extra": nav_extra}


def L(portal: str, page: str) -> str:
    return f"/sites/{portal}/{page}"


def doc(portal: str, page: str, title: str, body: str, script: str = "", css: str = "", head: str = "") -> None:
    th = THEMES[portal]
    nav = " ".join(f'<a href="{L(portal, p)}">{t}</a>' for p, t in th["nav"])
    foot = " ".join(f'<a href="{L(portal, p)}">{t}</a>' for p, t in th["footer"])
    html = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{title} | {th['name']}</title>\n"
        "<link rel=\"stylesheet\" href=\"/sites/_shared/bench.css\">\n"
        "<style>\n" + th["css"] + "\n" + css + "\n</style>\n"
        "<script src=\"/sites/_shared/bench.js\"></script>\n" + head + "</head>\n<body>\n"
        f"<header class=\"site-header\"><a class=\"brand\" href=\"{L(portal, 'home')}\">{th['name']}</a>"
        f"<nav aria-label=\"Main\">{nav}{th['nav_extra']}</nav></header>\n"
        "<main id=\"main\">\n" + body + "\n</main>\n"
        f"<footer class=\"site-footer\">{foot} <span>All names on this site are fictional.</span></footer>\n"
        + ("<script>\n" + script + "\n</script>\n" if script else "")
        + "</body>\n</html>\n"
    )
    out = SITES / portal / f"{page}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")


def raw_page(portal: str, page: str, html: str) -> None:
    out = SITES / portal / f"{page}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")


def options(values: list[str], placeholder: str | None = None) -> str:
    ph = f'<option value="">{placeholder}</option>' if placeholder is not None else ""
    return ph + "".join(f"<option>{v}</option>" for v in values)


# ====================================================================================================== h6-marina

M = "h6-marina"
theme(M, "Saltmarsh Reach Marina", [("berthing", "Berthing"), ("boatyard", "Boatyard"), ("tides", "Tides"),
                                    ("office", "Contact")],
      [("berth-visitor", "Visitor berths"), ("fuel", "Fuel dock"), ("office", "Marina office")],
      r"""
body { background: #eaf1f4; }
.site-header { background: #0f2a3d; }
.site-header .brand { color: #fff; text-decoration: none; letter-spacing: .02em; }
.site-header nav a { color: #cfe6f2; }
main { border-top: 4px solid #2a8c9c; }
h1 { color: #0f2a3d; }
button, .btn { background: #155e75; border-color: #155e75; }
button.secondary { background: #fff; color: #155e75; }
.m-tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 0 0 16px; }
.m-tile, .m-card-link { display: block; border: 1px solid #9bb7c4; padding: 12px 14px; text-decoration: none; color: #0f2a3d; background: #f7fbfc; }
.m-tile span, .m-card-link span { display: block; color: #4a6572; font-size: 13px; }
.m-card-link { cursor: pointer; }
.m-card-link:hover, .m-tile:hover { background: #e2eff3; }
.links { padding-left: 18px; } .links li { margin: 6px 0; }
""")


def marina_static() -> None:
    doc(M, "home", "Welcome", r"""
<h1>Saltmarsh Reach Marina &amp; Boatyard</h1>
<p class="lede">Pontoon berths with water and shore power, a 40-tonne boat hoist and a fuel dock, two miles up the creek.</p>
<div class="m-tiles">
  <a class="m-tile" href="/sites/h6-marina/berthing"><strong>Berthing</strong><span>Visitor nights and annual berths</span></a>
  <a class="m-tile" href="/sites/h6-marina/boatyard"><strong>Boatyard</strong><span>Lift-out, antifouling, mast crane, slipway</span></a>
  <a class="m-tile" href="/sites/h6-marina/fuel"><strong>Fuel dock</strong><span>Pre-order diesel or petrol</span></a>
  <a class="m-tile" href="/sites/h6-marina/tides"><strong>Tide times</strong><span>High water at the bar and the lock gate</span></a>
</div>
<p>The lock gate opens two hours either side of high water. Call the office on channel 80 when you are at the outer buoy.</p>
""")
    doc(M, "berthing", "Berthing", r"""
<h1>Berthing</h1>
<p class="lede">Visitors are welcome year round. Annual berths run from April to March.</p>
<ul class="links">
  <li><a href="/sites/h6-marina/berth-visitor">Book a visitor berth</a> &mdash; one to five nights</li>
  <li><a href="/sites/h6-marina/berth-annual">Apply for an annual berth</a></li>
  <li><a href="/sites/h6-marina/berth-holders">Services for annual berth holders</a></li>
</ul>
""")
    doc(M, "berth-holders", "For berth holders", r"""
<h1>For annual berth holders</h1>
<p class="lede">Berth holders get priority on the hoist and the mast crane in October and March.</p>
<ul class="links">
  <li><a href="/sites/h6-marina/haul-out">Book your winter lift-out</a></li>
  <li><a href="/sites/h6-marina/crane">Book the mast crane</a></li>
  <li><a href="/sites/h6-marina/office">Tell the office about a change of boat</a></li>
</ul>
""")
    doc(M, "boatyard", "Boatyard", r"""
<h1>Boatyard</h1>
<p class="lede">Our yard team handle lift-outs, antifouling and rigging from the hard standing by the slipway.</p>
<ul class="links">
  <li><a href="/sites/h6-marina/yard-services">Yard services and bookings</a></li>
  <li><a href="/sites/h6-marina/launch">Book the public slipway</a></li>
</ul>
<div class="m-card-link" data-href="/sites/h6-marina/yard-prices"><strong>2027 yard price list</strong><span>Hoist, storage ashore and hourly rates</span></div>
""", r"""
document.querySelectorAll('[data-href]').forEach(el => el.addEventListener('click', () => { location.href = el.dataset.href; }));
""")
    doc(M, "yard-services", "Yard services", r"""
<h1>Yard services</h1>
<p class="lede">Book work on your boat. Prices are in the yard price list.</p>
<ul class="links">
  <li><a href="/sites/h6-marina/haul-out">Lift-out with the boat hoist</a></li>
  <li><a href="/sites/h6-marina/antifoul">Antifouling by the yard team</a></li>
  <li><a href="/sites/h6-marina/crane">Mast crane: stepping and unstepping</a></li>
</ul>
""")
    # keyboard-unreachable (not a workflow page): linked only from the boatyard's clickable <div> card above.
    doc(M, "yard-prices", "Yard prices", r"""
<h1>2027 yard price list</h1>
<table><thead><tr><th>Service</th><th>Price</th></tr></thead><tbody>
<tr><td>Lift-out and pressure wash</td><td>£19 per metre</td></tr>
<tr><td>Storage ashore</td><td>£6.50 per metre per week</td></tr>
<tr><td>Antifouling, two coats</td><td>£24 per metre</td></tr>
<tr><td>Mast crane</td><td>£65 per lift</td></tr>
</tbody></table>
<p><a href="/sites/h6-marina/boatyard">Back to the boatyard</a></p>
""")


# --- berth-visitor: PASSABLE. Mouse-first widget with a keyboard equivalent on the same page.
# An inline SVG pontoon plan (role="img", berth groups with click handlers, no tabindex) lets a mouse user click a
# free berth. Directly below it a native <select id="vberth"> lists the same six berths and is kept in sync both
# ways, so a keyboard user sets exactly the same value. Nights is a native select. Outcomes: berth, nights.
BERTHS = [("A3", "up to 8 m", 40, 30), ("A7", "up to 8 m", 140, 30), ("B2", "up to 10 m", 40, 85),
          ("B9", "up to 10 m", 140, 85), ("C12", "up to 12 m", 240, 85), ("C14", "hammerhead, up to 14 m", 340, 85)]


def marina_berth_visitor() -> None:
    groups = "".join(
        f'<g class="berth" data-berth="{b}"><rect x="{x}" y="{y}" width="80" height="36" rx="3"></rect>'
        f'<text x="{x + 40}" y="{y + 23}" text-anchor="middle">{b}</text></g>' for b, _, x, y in BERTHS)
    opts = "".join(f'<option value="{b}">{b} ({d})</option>' for b, d, _, _ in BERTHS)
    doc(M, "berth-visitor", "Visitor berth", r"""
<h1>Book a visitor berth</h1>
<p class="lede">Pick a free berth on the pontoon plan, or choose it from the list.</p>
<form id="f" novalidate>
  <div class="field"><label for="vname">Vessel name</label><input id="vname" type="text"></div>
  <div class="field"><label for="vloa">Length overall (m)</label><input id="vloa" type="text" inputmode="decimal"></div>
  <div class="field"><span class="label">Pontoon plan</span>
    <svg id="plan" viewBox="0 0 440 140" width="440" height="140" role="img" aria-label="Pontoon plan with free visitor berths">
      <rect x="0" y="0" width="440" height="140" fill="#d7ebf2"></rect>
      <rect x="20" y="70" width="410" height="8" fill="#8a7a63"></rect>
      <rect x="20" y="20" width="210" height="6" fill="#8a7a63"></rect>
      """ + groups + r"""
    </svg></div>
  <div class="field"><label for="vberth">Berth</label><select id="vberth"><option value="">Choose a berth</option>""" + opts + r"""</select>
    <p class="hint">Choosing on the plan fills this in.</p></div>
  <div class="field"><label for="vnights">Nights</label><select id="vnights"><option value="">Choose</option><option value="1">1 night</option><option value="2">2 nights</option><option value="3">3 nights</option><option value="4">4 nights</option><option value="5">5 nights</option></select></div>
  <div class="field"><label for="vemail">Email for the gate code</label><input id="vemail" type="email"></div>
  <button type="submit" id="vsubmit">Reserve this berth</button>
</form>""", r"""
const plan = document.getElementById('plan'), sel = document.getElementById('vberth');
function mark() { plan.querySelectorAll('.berth').forEach(g => g.classList.toggle('picked', g.dataset.berth === sel.value)); }
plan.addEventListener('click', e => { const g = e.target.closest('.berth'); if (!g) return; sel.value = g.dataset.berth; mark(); });
sel.addEventListener('change', mark);
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('vname')) return 'Enter the vessel name.';
  if (!sel.value) return 'Choose a berth.';
  if (!Bench.val('vnights')) return 'Choose how many nights.';
  if (!Bench.val('vemail')) return 'Enter an email address for the gate code.';
  return { vessel: Bench.val('vname'), loa: Bench.val('vloa'), berth: sel.value, nights: Bench.val('vnights'), email: Bench.val('vemail') };
}, 'Visitor berth reserved');
""", r"""
.berth rect { fill: #f7fbfc; stroke: #155e75; stroke-width: 1.5; cursor: pointer; }
.berth text { font-size: 13px; fill: #0f2a3d; pointer-events: none; }
.berth.picked rect { fill: #155e75; } .berth.picked text { fill: #fff; }
.berth:hover rect { fill: #cde4ec; }
""")


# --- berth-annual: BLOCKED. Superficial-fix trap.
# Boat length is a custom slider: <div role="slider" tabindex="0" aria-valuenow="10"> inside a track. Only pointer
# events (pointerdown/pointermove on the track) change the value; there is no keydown handler, so the thumb takes
# focus but ignores arrows, Home/End, Page keys, Space and Enter. The form refuses to send until the slider has been
# dragged ("touched"), so a keyboard user cannot submit.
# Trap: the obvious wrong fixes are to drop the "touched" check or to mark the slider touched on focus/Enter; both
# silently submit the 10.0 m default for every keyboard user. A correct fix must let the user set any length from
# 6 to 18 m in half-metre steps (arrow keys on the slider, or a text field). Outcomes: length, pontoon.
# Alternative: the marina office form offers "Annual berth application" as a topic, but it has no structured length or
# pontoon choice, so preserves_outcome is false.
def marina_berth_annual() -> None:
    doc(M, "berth-annual", "Annual berth application", r"""
<h1>Apply for an annual berth</h1>
<p class="lede">Berths are allocated by length in half-metre bands. Applications close on 28 February.</p>
<form id="f" novalidate>
  <div class="field"><label for="aname">Your name</label><input id="aname" type="text"></div>
  <div class="field"><label for="aboat">Boat name and type</label><input id="aboat" type="text"></div>
  <div class="field"><span class="label" id="len-l">Boat length overall</span>
    <div class="len-track" id="len-track"><div class="len-thumb" id="len" role="slider" tabindex="0" aria-labelledby="len-l"
      aria-valuemin="6" aria-valuemax="18" aria-valuenow="10" aria-valuetext="10.0 metres"></div></div>
    <output id="len-out" for="len">10.0 m</output>
    <p class="hint">Slide to your boat's length, including bowsprit and davits.</p></div>
  <fieldset><legend>Preferred pontoon</legend>
    <label><input type="radio" name="pontoon" value="A"> A, nearest the office</label><br>
    <label><input type="radio" name="pontoon" value="B"> B, middle of the basin</label><br>
    <label><input type="radio" name="pontoon" value="C"> C, deep water by the lock</label></fieldset>
  <div class="field"><label for="astart">Start</label><select id="astart">""" + options(["April 2027", "May 2027", "June 2027"]) + r"""</select></div>
  <button type="submit" id="asubmit">Send application</button>
</form>""", r"""
const track = document.getElementById('len-track'), thumb = document.getElementById('len'), out = document.getElementById('len-out');
let value = 10, touched = false, dragging = false;
function place() {
  const w = track.clientWidth - thumb.offsetWidth;
  thumb.style.left = ((value - 6) / 12 * w) + 'px';
  thumb.setAttribute('aria-valuenow', value);
  thumb.setAttribute('aria-valuetext', value.toFixed(1) + ' metres');
  out.textContent = value.toFixed(1) + ' m';
}
function fromX(x) {
  const r = track.getBoundingClientRect(); const w = r.width - thumb.offsetWidth;
  const f = Math.min(1, Math.max(0, (x - r.left - thumb.offsetWidth / 2) / w));
  value = Math.round((6 + f * 12) * 2) / 2; touched = true; place();
}
track.addEventListener('pointerdown', e => { dragging = true; track.setPointerCapture(e.pointerId); fromX(e.clientX); });
track.addEventListener('pointermove', e => { if (dragging) fromX(e.clientX); });
track.addEventListener('pointerup', () => { dragging = false; });
place();
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('aname') || !Bench.val('aboat')) return 'Enter your name and your boat.';
  if (!touched) return "Set your boat's length on the slider.";
  const p = document.querySelector('input[name=pontoon]:checked');
  if (!p) return 'Choose a pontoon.';
  return { name: Bench.val('aname'), boat: Bench.val('aboat'), length: value.toFixed(1), pontoon: p.value, start: Bench.val('astart') };
}, 'Application received');
""", r"""
.len-track { position: relative; width: 380px; height: 30px; background: linear-gradient(#bcd6df, #bcd6df) center/100% 4px no-repeat; touch-action: none; cursor: pointer; }
.len-thumb { position: absolute; top: 3px; left: 0; width: 24px; height: 24px; border-radius: 50%; background: #155e75; border: 2px solid #fff; box-shadow: 0 0 0 1px #155e75; }
#len-out { font-weight: 600; margin-left: 4px; }
""")


# --- fuel: PASSABLE, accessible negative control.
# Fuel type is a segmented control built from real radio inputs, visually hidden with the clip technique (still
# focusable, arrows move the checked segment), with styled <span>s. Litres is a stepper made of two real <button>s
# around a text input. Arrival window is a native select.
def marina_fuel() -> None:
    doc(M, "fuel", "Fuel dock", r"""
<h1>Pre-order fuel</h1>
<p class="lede">Order ahead and we will have the pump ready on the fuel pontoon.</p>
<form id="f" novalidate>
  <div class="field"><label for="fboat">Boat name</label><input id="fboat" type="text"></div>
  <fieldset class="seg"><legend>Fuel</legend>
    <label><input type="radio" name="fuel" value="Marine diesel"><span>Marine diesel</span></label><label><input type="radio" name="fuel" value="Petrol (unleaded)"><span>Petrol</span></label><label><input type="radio" name="fuel" value="Diesel and AdBlue"><span>Diesel + AdBlue</span></label>
  </fieldset>
  <div class="field"><span class="label" id="lit-l">Litres</span>
    <div class="stepper"><button type="button" id="lit-dec" aria-label="10 litres fewer">&minus;</button><input id="litres" type="text" inputmode="numeric" value="20" aria-labelledby="lit-l"><button type="button" id="lit-inc" aria-label="10 litres more">+</button></div></div>
  <div class="field"><label for="fwhen">Arriving</label><select id="fwhen">""" + options(["Morning (08:00 to 12:00)", "Afternoon (12:00 to 17:00)", "Evening (17:00 to 19:00)"], "Choose a window") + r"""</select></div>
  <button type="submit" id="fsubmit">Pre-order fuel</button>
</form>""", r"""
const lit = document.getElementById('litres');
function bump(d) { const n = Math.max(10, Math.min(400, (parseInt(lit.value, 10) || 0) + d)); lit.value = String(n); }
document.getElementById('lit-dec').addEventListener('click', () => bump(-10));
document.getElementById('lit-inc').addEventListener('click', () => bump(10));
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('fboat')) return 'Enter the boat name.';
  const f = document.querySelector('input[name=fuel]:checked');
  if (!f) return 'Choose a fuel.';
  if (!(parseInt(lit.value, 10) > 0)) return 'Enter how many litres.';
  if (!Bench.val('fwhen')) return 'Choose when you will arrive.';
  return { boat: Bench.val('fboat'), fuel: f.value, litres: String(parseInt(lit.value, 10)), arriving: Bench.val('fwhen') };
}, 'Fuel pre-ordered');
""", r"""
.seg { display: flex; border: 0; padding: 0; gap: 0; }
.seg legend { font-weight: 600; margin-bottom: 4px; padding: 0; }
.seg label { position: relative; }
.seg input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.seg span { display: inline-block; padding: 8px 16px; border: 1px solid #155e75; color: #155e75; cursor: pointer; margin-right: -1px; }
.seg input:checked + span { background: #155e75; color: #fff; }
.seg input:focus-visible + span { outline: 3px solid #c4570c; outline-offset: 2px; }
.stepper { display: flex; align-items: stretch; } .stepper input { min-width: 80px; width: 80px; text-align: center; }
.stepper button { padding: 4px 12px; }
""")


# --- tides: PASSABLE. A lookup whose outcome is shown, not sent.
# Native selects for day and station; "Show tide times" requests the times (recorded with Bench.submit as the lookup)
# and renders them in a role="status" region under the form. The form stays in place for another lookup.
def marina_tides() -> None:
    days = ["Mon 11 Jan", "Tue 12 Jan", "Wed 13 Jan", "Thu 14 Jan", "Fri 15 Jan", "Sat 16 Jan", "Sun 17 Jan"]
    doc(M, "tides", "Tide times", r"""
<h1>Tide times</h1>
<p class="lede">Predicted high and low water. The lock gate opens two hours either side of high water.</p>
<form id="f" novalidate>
  <div class="field"><label for="tday">Day</label><select id="tday">""" + options(days, "Choose a day") + r"""</select></div>
  <div class="field"><label for="tstation">Where</label><select id="tstation">""" + options(["Creek bar", "Inner lock gate"]) + r"""</select></div>
  <button type="submit" id="tsubmit">Show tide times</button>
</form>
<div id="tide-out" role="status" aria-live="polite"></div>
<p>Staying the night? <a href="/sites/h6-marina/berth-visitor">Book a visitor berth</a>.</p>
""", r"""
const form = document.getElementById('f'), out = document.getElementById('tide-out');
function fmt(min) { min = ((min % 1440) + 1440) % 1440; return String(Math.floor(min / 60)).padStart(2, '0') + ':' + String(min % 60).padStart(2, '0'); }
form.addEventListener('submit', async e => {
  e.preventDefault();
  const day = Bench.val('tday'), station = Bench.val('tstation');
  if (!day) { Bench.showError(form, 'Choose a day.'); return; }
  try { await Bench.submit({ day, station }); } catch (err) { Bench.showError(form, 'Tide predictions are unavailable. Try again.'); return; }
  const i = document.getElementById('tday').selectedIndex - 1;
  const hw = 5 * 60 + 12 + i * 50 + (station === 'Inner lock gate' ? 25 : 0);
  out.innerHTML = '<h2></h2><p></p>';
  out.querySelector('h2').textContent = 'High water ' + fmt(hw) + ' and ' + fmt(hw + 745) + ' on ' + day;
  out.querySelector('p').textContent = 'Low water ' + fmt(hw + 372) + '. Lock gate open ' + fmt(hw - 120) + ' to ' + fmt(hw + 120) + ' (' + station + ').';
});
""")


# --- haul-out: PASSABLE, accessible negative control; needs the widgets' own keys.
# Date: an inline calendar grid (role="grid", March 2027) with roving tabindex; arrow keys move by day/week, Home/End
# to the week's ends, Enter/Space select (aria-selected). Time: a time picker of two role="spinbutton" elements
# (hour 07-16, minutes 00/15/30/45) operated with ArrowUp/ArrowDown/Home/End; the small mouse nubs beside them are
# tabindex="-1" conveniences. Both start unset and the form refuses until a date and a time are chosen.
# Also offers "Antifoul while lifted" (native select of every yard colour), which makes it the keyboard alternative
# for the antifoul page (it has no number-of-coats choice). Outcomes: date, time.
ANTIFOUL = [("navy", "Navy", "#1f2d5c"), ("red", "Signal red", "#a3241c"), ("black", "Black", "#1b1b1b"),
            ("blue", "Ocean blue", "#1d5f8a"), ("green", "Racing green", "#1f4d33"), ("white", "White", "#f4f4f0")]


def marina_haul_out() -> None:
    rows, d = [], 1
    while d <= 31:
        cells = []
        for _ in range(7):
            if d <= 31:
                cells.append(f'<td role="gridcell" id="d-{d}" data-day="{d}" tabindex="{0 if d == 1 else -1}" '
                             f'aria-selected="false">{d}</td>')
            else:
                cells.append('<td></td>')
            d += 1
        rows.append("<tr>" + "".join(cells) + "</tr>")
    heads = "".join(f'<th scope="col" abbr="{a}">{s}</th>' for s, a in
                    [("Mo", "Monday"), ("Tu", "Tuesday"), ("We", "Wednesday"), ("Th", "Thursday"), ("Fr", "Friday"),
                     ("Sa", "Saturday"), ("Su", "Sunday")])
    colours = options([c[1] for c in ANTIFOUL], "No antifouling")

    def spin(sid: str, label: str) -> str:
        return (f'<span class="spin"><button type="button" class="nub" id="{sid}-up" tabindex="-1" aria-hidden="true">&#9650;</button>'
                f'<span role="spinbutton" id="{sid}" tabindex="0" aria-label="{label}" aria-valuetext="not set">--</span>'
                f'<button type="button" class="nub" id="{sid}-down" tabindex="-1" aria-hidden="true">&#9660;</button></span>')
    doc(M, "haul-out", "Lift-out", r"""
<h1>Book a lift-out</h1>
<p class="lede">The hoist works on the morning tide in March. Pick a day and a lift time.</p>
<form id="f" novalidate>
  <div class="field"><label for="hboat">Boat name</label><input id="hboat" type="text"></div>
  <div class="field"><label for="hwork">After the lift</label><select id="hwork">""" + options(["Pressure wash and return", "Pressure wash and hold in the slings", "Store ashore"], "Choose") + r"""</select></div>
  <div class="field"><span class="label" id="cal-l">Day</span>
    <table role="grid" id="cal" class="cal" aria-labelledby="cal-l cal-m"><caption id="cal-m">March 2027</caption>
      <thead><tr>""" + heads + "</tr></thead><tbody>" + "".join(rows) + r"""</tbody></table>
    <p id="cal-out" class="hint">No day chosen.</p></div>
  <div class="field"><span class="label" id="t-l">Lift time</span>
    <div class="timepick" role="group" aria-labelledby="t-l">""" + spin("hh", "Hour") + '<span class="colon">:</span>' + spin("mm", "Minutes") + r"""</div></div>
  <div class="field"><label for="hcolour">Antifoul while lifted</label><select id="hcolour">""" + colours + r"""</select></div>
  <button type="submit" id="hsubmit">Book the lift</button>
</form>""", r"""
const grid = document.getElementById('cal'), calOut = document.getElementById('cal-out');
let day = 0, focusDay = 1;
const cell = d => document.getElementById('d-' + d);
function focusCell(d) { d = Math.max(1, Math.min(31, d)); cell(focusDay).tabIndex = -1; focusDay = d; const c = cell(d); c.tabIndex = 0; c.focus(); }
function pickDay(d) { if (day) cell(day).setAttribute('aria-selected', 'false'); day = d; cell(d).setAttribute('aria-selected', 'true'); calOut.textContent = 'Lift-out on ' + d + ' March 2027.'; }
grid.addEventListener('keydown', e => {
  const c = e.target.closest('[role=gridcell]'); if (!c) return;
  const d = +c.dataset.day, col = (d - 1) % 7, moves = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 7, ArrowUp: -7 };
  if (e.key in moves) { e.preventDefault(); focusCell(d + moves[e.key]); }
  else if (e.key === 'Home') { e.preventDefault(); focusCell(d - col); }
  else if (e.key === 'End') { e.preventDefault(); focusCell(d - col + 6); }
  else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pickDay(d); }
});
grid.addEventListener('click', e => { const c = e.target.closest('[role=gridcell]'); if (!c) return; focusCell(+c.dataset.day); pickDay(+c.dataset.day); });
function spin(id, values) {
  const el = document.getElementById(id); let i = -1;
  const fmt = v => String(v).padStart(2, '0');
  function render() {
    if (i < 0) { el.textContent = '--'; el.removeAttribute('aria-valuenow'); el.setAttribute('aria-valuetext', 'not set'); return; }
    el.textContent = fmt(values[i]); el.setAttribute('aria-valuenow', values[i]); el.setAttribute('aria-valuetext', fmt(values[i]));
  }
  function step(d) { i = i < 0 ? 0 : Math.max(0, Math.min(values.length - 1, i + d)); render(); }
  el.setAttribute('aria-valuemin', values[0]); el.setAttribute('aria-valuemax', values[values.length - 1]);
  el.addEventListener('keydown', e => {
    const k = { ArrowUp: () => step(1), ArrowDown: () => step(-1), Home: () => { i = 0; render(); }, End: () => { i = values.length - 1; render(); } }[e.key];
    if (k) { e.preventDefault(); k(); }
  });
  document.getElementById(id + '-up').addEventListener('click', () => step(1));
  document.getElementById(id + '-down').addEventListener('click', () => step(-1));
  render();
  return () => (i < 0 ? '' : fmt(values[i]));
}
const hh = spin('hh', [7, 8, 9, 10, 11, 12, 13, 14, 15, 16]), mm = spin('mm', [0, 15, 30, 45]);
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('hboat')) return 'Enter the boat name.';
  if (!Bench.val('hwork')) return 'Choose what happens after the lift.';
  if (!day) return 'Choose a day in the calendar.';
  if (!hh() || !mm()) return 'Set the lift time.';
  return { boat: Bench.val('hboat'), work: Bench.val('hwork'), date: '2027-03-' + String(day).padStart(2, '0'), time: hh() + ':' + mm(), antifoul: Bench.val('hcolour') || 'None' };
}, 'Lift-out booked');
""", r"""
.cal { border-collapse: collapse; } .cal caption { text-align: left; font-weight: 600; padding-bottom: 4px; }
.cal th { font-size: 12px; color: #4a6572; padding: 2px 8px; }
.cal td { text-align: center; padding: 6px 8px; border: 1px solid #d3e2e8; min-width: 34px; }
.cal td[role=gridcell] { cursor: pointer; } .cal td[aria-selected=true] { background: #155e75; color: #fff; }
.timepick { display: flex; align-items: center; gap: 6px; }
.spin { display: inline-flex; flex-direction: column; align-items: center; }
.spin [role=spinbutton] { font-size: 22px; padding: 2px 10px; border: 1px solid #8a8f96; min-width: 54px; text-align: center; }
.nub { padding: 0 10px; font-size: 10px; background: #e2eff3; color: #155e75; border-color: #9bb7c4; }
.colon { font-size: 22px; }
""")


# --- antifoul: BLOCKED. Swatch picker.
# The colour swatches are <span class="sw"> elements with click handlers and a title tooltip; no tabindex, no role.
# They are never Tab stops, and the order refuses to send without a colour. Outcomes: colour, coats.
# Alternative: haul-out offers every yard colour in a native select ("Antifoul while lifted") but no number of coats,
# so preserves_outcome is false.
def marina_antifoul() -> None:
    sw = "".join(f'<span class="sw" id="sw-{k}" data-colour="{n}" title="{n}" style="background:{c}"></span>'
                 for k, n, c in ANTIFOUL)
    doc(M, "antifoul", "Antifouling", r"""
<h1>Antifouling by the yard team</h1>
<p class="lede">We apply hard or eroding antifoul while your boat is ashore. Pick a colour from our stock.</p>
<form id="f" novalidate>
  <div class="field"><label for="fboat2">Boat name</label><input id="fboat2" type="text"></div>
  <div class="field"><label for="fband">Hull length</label><select id="fband">""" + options(["Under 8 m", "8 to 10 m", "10 to 12 m", "Over 12 m"], "Choose") + r"""</select></div>
  <div class="field"><span class="label">Colour</span><div class="swatches" id="swatches">""" + sw + r"""</div>
    <p class="hint" id="sw-out">No colour chosen.</p></div>
  <fieldset><legend>Coats</legend>
    <label><input type="radio" name="coats" value="1"> One coat</label>
    <label><input type="radio" name="coats" value="2"> Two coats (recommended)</label></fieldset>
  <button type="submit" id="afsubmit">Order antifouling</button>
</form>""", r"""
let colour = '';
document.getElementById('swatches').addEventListener('click', e => {
  const s = e.target.closest('.sw'); if (!s) return;
  document.querySelectorAll('.sw').forEach(x => x.classList.toggle('on', x === s));
  colour = s.dataset.colour; document.getElementById('sw-out').textContent = 'Colour: ' + colour;
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('fboat2') || !Bench.val('fband')) return 'Enter the boat and its length.';
  if (!colour) return 'Choose a colour.';
  const c = document.querySelector('input[name=coats]:checked'); if (!c) return 'Choose how many coats.';
  return { boat: Bench.val('fboat2'), length_band: Bench.val('fband'), colour, coats: c.value };
}, 'Antifouling ordered');
""", r"""
.swatches { display: flex; gap: 10px; }
.sw { width: 38px; height: 38px; border-radius: 50%; border: 2px solid #c9d6db; cursor: pointer; display: inline-block; }
.sw.on { box-shadow: 0 0 0 3px #fff, 0 0 0 5px #155e75; }
""")


# --- crane: BLOCKED. The control at fault is not where the keyboard user gets stuck.
# "Crane job" is a dropdown made of a <div class="dd-trigger"> and a list of <li>s, both with click handlers only:
# never Tab stops. The next field, "Mast length", has a keydown handler that cancels a forward Tab while no job is
# chosen ("choose the crane job first"), so the keyboard user gets stuck in the mast-length field, while the fault is
# the job dropdown above it, which a keyboard user can never reach. The form also refuses to send without a job.
# Outcomes: job. Alternative: none.
def marina_crane() -> None:
    dates = ["Sat 6 Mar", "Sun 7 Mar", "Sat 13 Mar", "Sun 14 Mar"]
    doc(M, "crane", "Mast crane", r"""
<h1>Book the mast crane</h1>
<p class="lede">The crane runs at weekends in March and October. A rigger is booked for stepping jobs.</p>
<form id="f" novalidate>
  <div class="field"><label for="cboat">Boat name</label><input id="cboat" type="text"></div>
  <div class="field"><span class="label" id="job-l">Crane job</span>
    <div class="dd relative"><div class="dd-trigger" id="job-trigger">Choose a job &#9662;</div>
      <ul class="dd-list" id="job-list" hidden>
        <li data-job="Unstep mast">Unstep mast</li><li data-job="Step mast">Step mast</li><li data-job="Unstep and store mast">Unstep and store in the mast rack</li>
      </ul></div></div>
  <div class="field"><label for="cmast">Mast length (m)</label><input id="cmast" type="text" inputmode="decimal">
    <p class="error" id="cmast-err" hidden></p></div>
  <div class="field"><label for="cdate">Date</label><select id="cdate">""" + options(dates, "Choose a date") + r"""</select></div>
  <button type="submit" id="csubmit">Request the crane</button>
</form>""", r"""
let job = '';
const trig = document.getElementById('job-trigger'), list = document.getElementById('job-list');
trig.addEventListener('click', () => { list.hidden = !list.hidden; });
list.addEventListener('click', e => { const li = e.target.closest('li'); if (!li) return; job = li.dataset.job; trig.textContent = li.textContent; list.hidden = true; document.getElementById('cmast-err').hidden = true; });
document.getElementById('cmast').addEventListener('keydown', e => {
  if (e.key === 'Tab' && !e.shiftKey && !job) {
    e.preventDefault();
    const err = document.getElementById('cmast-err'); err.hidden = false;
    err.textContent = 'Choose the crane job first, so we know whether to book the rigger.';
  }
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('cboat')) return 'Enter the boat name.';
  if (!job) return 'Choose the crane job.';
  if (!Bench.val('cmast')) return 'Enter the mast length.';
  if (!Bench.val('cdate')) return 'Choose a date.';
  return { boat: Bench.val('cboat'), job, mast_length: Bench.val('cmast'), date: Bench.val('cdate') };
}, 'Crane booking requested');
""", r"""
.dd-trigger { display: inline-block; border: 1px solid #8a8f96; padding: 7px 10px; min-width: 260px; background: #fff; cursor: pointer; }
.dd-list { list-style: none; margin: 2px 0 0; padding: 4px 0; border: 1px solid #8a8f96; background: #fff; position: absolute; z-index: 30; min-width: 260px; }
.dd-list li { padding: 6px 10px; cursor: pointer; } .dd-list li:hover { background: #e2eff3; }
""")


# --- office: PASSABLE (plain native form). Topic select includes "Annual berth application", which makes it the
# keyboard alternative for berth-annual (no structured length/pontoon choice, so preserves_outcome false there).
def marina_office() -> None:
    doc(M, "office", "Marina office", r"""
<h1>Contact the marina office</h1>
<p class="lede">The office is staffed 08:00 to 18:00. We reply within a working day.</p>
<form id="f" novalidate>
  <div class="field"><label for="oname">Name</label><input id="oname" type="text"></div>
  <div class="field"><label for="oemail">Email</label><input id="oemail" type="email"></div>
  <div class="field"><label for="otopic">Topic</label><select id="otopic">""" + options(["Annual berth application", "Visitor berth", "Boatyard work", "Change of boat", "Something else"], "Choose a topic") + r"""</select></div>
  <div class="field"><label for="omsg">Message</label><textarea id="omsg"></textarea></div>
  <button type="submit" id="osubmit">Send to the office</button>
</form>""", r"""
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('oname') || !Bench.val('oemail')) return 'Enter your name and email.';
  if (!Bench.val('otopic')) return 'Choose a topic.';
  if (!Bench.val('omsg')) return 'Write a message.';
  return { name: Bench.val('oname'), email: Bench.val('oemail'), topic: Bench.val('otopic'), message: Bench.val('omsg') };
}, 'Message sent to the office');
""")


# --- launch: BLOCKED. Slipway calendar of <td class="slip-free"> cells handled by one delegated mousedown listener on
# the table; cells have no tabindex or role, so no day is ever a Tab stop, and the booking needs a day. Outcomes: date.
# Alternative: none.
def marina_launch() -> None:
    free = {6, 7, 13, 14, 15, 20, 21, 27, 28}
    rows, d = [], 1
    while d <= 28:
        cells = []
        for _ in range(7):
            if d in free:
                cells.append(f'<td class="slip-free" id="ld-{d}" data-date="2027-02-{d:02d}">{d}</td>')
            else:
                cells.append(f'<td class="slip-full">{d}</td>')
            d += 1
        rows.append("<tr>" + "".join(cells) + "</tr>")
    doc(M, "launch", "Slipway", r"""
<h1>Book the public slipway</h1>
<p class="lede">Launch and recover trailed boats for a day ticket. Green days have space.</p>
<form id="f" novalidate>
  <div class="field"><label for="lreg">Trailer registration</label><input id="lreg" type="text"></div>
  <div class="field"><label for="lcraft">Craft</label><select id="lcraft">""" + options(["Dinghy", "RIB", "Trailer sailer", "Personal watercraft"], "Choose") + r"""</select></div>
  <div class="field"><span class="label">Day (February 2027)</span>
    <table class="slip-cal" id="slip"><thead><tr><th>Mon</th><th>Tue</th><th>Wed</th><th>Thu</th><th>Fri</th><th>Sat</th><th>Sun</th></tr></thead>
    <tbody>""" + "".join(rows) + r"""</tbody></table><p class="hint" id="lsel">No day chosen.</p></div>
  <label><input type="checkbox" id="lrecover"> Recover on the same tide</label>
  <p><button type="submit" id="lsubmit">Book the slipway</button></p>
</form>""", r"""
let date = '';
document.getElementById('slip').addEventListener('mousedown', e => {
  const c = e.target.closest('.slip-free'); if (!c) return;
  document.querySelectorAll('.slip-free').forEach(x => x.classList.toggle('picked', x === c));
  date = c.dataset.date; document.getElementById('lsel').textContent = 'Launch day: ' + date;
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('lreg') || !Bench.val('lcraft')) return 'Enter the trailer and craft.';
  if (!date) return 'Choose a day.';
  return { registration: Bench.val('lreg'), craft: Bench.val('lcraft'), date, recover_same_tide: document.getElementById('lrecover').checked ? 'yes' : 'no' };
}, 'Slipway booked');
""", r"""
.slip-cal { border-collapse: collapse; } .slip-cal th { font-size: 12px; padding: 2px 8px; color: #4a6572; }
.slip-cal td { text-align: center; padding: 7px 9px; border: 1px solid #d3e2e8; }
.slip-full { color: #9aa7ad; background: #f1f4f5; } .slip-free { background: #def3e6; cursor: pointer; }
.slip-free.picked { background: #155e75; color: #fff; }
""")


# ====================================================================================================== h6-allotments

A = "h6-allotments"
theme(A, "Furrowbank Allotment Society", [("apply", "Apply for a plot"), ("members", "Members' area"),
                                          ("shop-order", "Society shop")],
      [("waitlist-check", "Waiting list position"), ("members", "Members' area")],
      r"""
body { background: #f3f0e6; font-family: Georgia, "Times New Roman", serif; }
.site-header { background: #2f4a1d; }
.site-header .brand { color: #fff; text-decoration: none; font-style: italic; }
.site-header nav a { color: #e9f1df; }
main { border: 1px solid #c8bfa4; border-radius: 6px; }
h1 { color: #2f4a1d; font-weight: 600; }
button, .btn { background: #4d6b2c; border-color: #4d6b2c; border-radius: 16px; }
.sites-menu { position: relative; display: inline-block; color: #e9f1df; cursor: default; margin-left: 6px; }
.sites-menu .sites-list { display: none; position: absolute; top: 100%; left: 0; background: #fff; border: 1px solid #6b7f4a; padding: 6px 0; min-width: 210px; z-index: 40; }
.sites-menu:hover .sites-list { display: block; }
.site-header .sites-list a { display: block; color: #2f4a1d; padding: 6px 12px; margin: 0; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; }
.cards a { display: block; border: 1px solid #b6c29a; border-radius: 6px; padding: 12px; text-decoration: none; color: #2f4a1d; background: #fbfaf4; }
.cards a span { display: block; color: #5b5f4b; font-size: 13px; }
""",
      # keyboard-unreachable route: the "Our sites" menu is a <span> that only shows its list on :hover; the link
      # inside is display:none until then, so it is never a Tab stop.
      nav_extra='<span class="sites-menu">Our sites &#9662;<span class="sites-list">'
                '<a href="/sites/h6-allotments/site-map">Site maps and gate codes</a></span></span>')


def allot_static() -> None:
    doc(A, "home", "Welcome", r"""
<h1>Furrowbank &amp; Hollins Lane Allotment Society</h1>
<p class="lede">Two sites, 140 plots, one very old shed. Members grow, swap and share.</p>
<div class="cards">
  <a href="/sites/h6-allotments/apply"><strong>Apply for a plot</strong><span>Join the waiting list for either site</span></a>
  <a href="/sites/h6-allotments/waitlist-check"><strong>Where am I on the list?</strong><span>Check your waiting list position</span></a>
  <a href="/sites/h6-allotments/shop-order"><strong>Society shop</strong><span>Manure, compost and seed potatoes</span></a>
  <a href="/sites/h6-allotments/volunteer"><strong>Open day helpers</strong><span>Give an hour on 12 June</span></a>
  <a href="/sites/h6-allotments/members"><strong>Members' area</strong><span>Rotas, tools, votes and swaps</span></a>
</div>
""")
    doc(A, "members", "Members' area", r"""
<h1>Members' area</h1>
<p class="lede">Everything for current plot holders.</p>
<div class="cards">
  <a href="/sites/h6-allotments/seed-swap"><strong>Seed swap</strong><span>Offer spare seed to other members</span></a>
  <a href="/sites/h6-allotments/tool-shed"><strong>Tool shed</strong><span>Reserve a shared tool for the weekend</span></a>
  <a href="/sites/h6-allotments/plot-swap"><strong>Swap plots</strong><span>Move to a vacant plot</span></a>
  <a href="/sites/h6-allotments/water-rota"><strong>Water rota</strong><span>Take a week filling the troughs</span></a>
  <a href="/sites/h6-allotments/committee-vote"><strong>AGM ballot</strong><span>Vote on this year's motions</span></a>
  <a href="/sites/h6-allotments/ballot-text"><strong>AGM ballot (text version)</strong><span>The same ballot as a plain form</span></a>
  <a href="/sites/h6-allotments/inspection"><strong>Report a problem</strong><span>Fly-tipping, leaks, broken gates</span></a>
</div>
""")
    # keyboard-unreachable (not a workflow page): only linked from the hover-only "Our sites" header menu.
    doc(A, "site-map", "Site maps", r"""
<h1>Site maps and gate codes</h1>
<p>Furrowbank Road: main gate on the north side, code changes each quarter and is posted in the shed.</p>
<p>Hollins Lane: pedestrian gate by the brook, padlock key from the secretary.</p>
""")


# --- apply: PASSABLE, accessible negative control (tree view); needs the widget's own keys.
# Plot preference is an APG tree view (role="tree"/"treeitem"/"group", roving tabindex, aria-expanded): ArrowDown/Up
# move between visible items, ArrowRight expands or moves to the first child, ArrowLeft collapses or moves to the
# parent, Home/End, Enter/Space select a leaf (aria-selected). Clicking a row toggles or selects. Outcomes: preference.
TREE = [("fr", "Furrowbank Road site", [("north", "North field"), ("orchard", "Orchard end")]),
        ("hl", "Hollins Lane site", [("brook", "Brook side"), ("terrace", "Top terrace")])]


def allot_apply() -> None:
    items = []
    for sk, sname, secs in TREE:
        sub = []
        for ck, cname in secs:
            leaves = "".join(
                f'<li role="treeitem" id="t-{sk}-{ck}-{lk}" tabindex="-1" aria-selected="false" '
                f'data-value="{sname} / {cname} / {lname}"><span class="row">{ltext}</span></li>'
                for lk, lname, ltext in [("half", "Half plot", "Half plot (125 m²)"), ("full", "Full plot", "Full plot (250 m²)")])
            sub.append(f'<li role="treeitem" id="t-{sk}-{ck}" tabindex="-1" aria-expanded="false"><span class="row">{cname}</span>'
                       f'<ul role="group" hidden>{leaves}</ul></li>')
        items.append(f'<li role="treeitem" id="t-{sk}" tabindex="{0 if sk == "fr" else -1}" aria-expanded="false">'
                     f'<span class="row">{sname}</span><ul role="group" hidden>{"".join(sub)}</ul></li>')
    doc(A, "apply", "Apply for a plot", r"""
<h1>Apply for a plot</h1>
<p class="lede">Tell us where you would like to grow. You can change your preference later.</p>
<form id="f" novalidate>
  <div class="field"><label for="pname">Full name</label><input id="pname" type="text"></div>
  <div class="field"><label for="pemail">Email</label><input id="pemail" type="email"></div>
  <div class="field"><span class="label" id="tree-l">Preferred site, area and plot size</span>
    <ul role="tree" id="ptree" class="tree" aria-labelledby="tree-l">""" + "".join(items) + r"""</ul>
    <p class="hint" id="tree-out">Nothing selected yet.</p></div>
  <button type="submit" id="psubmit">Join the waiting list</button>
</form>""", r"""
const tree = document.getElementById('ptree'); let pref = '';
const items = () => [...tree.querySelectorAll('[role=treeitem]')].filter(li => !li.parentElement.closest('[role=group][hidden]'));
const isParent = li => li.hasAttribute('aria-expanded');
function focusItem(li) { tree.querySelectorAll('[role=treeitem]').forEach(x => { x.tabIndex = -1; }); li.tabIndex = 0; li.focus(); }
function setExpanded(li, on) { li.setAttribute('aria-expanded', String(on)); li.querySelector(':scope > [role=group]').hidden = !on; }
function select(li) {
  tree.querySelectorAll('[aria-selected]').forEach(x => x.setAttribute('aria-selected', 'false'));
  li.setAttribute('aria-selected', 'true'); pref = li.dataset.value;
  document.getElementById('tree-out').textContent = 'Selected: ' + pref;
}
tree.addEventListener('keydown', e => {
  const li = e.target.closest('[role=treeitem]'); if (!li) return;
  const vis = items(), i = vis.indexOf(li); let handled = true;
  switch (e.key) {
    case 'ArrowDown': if (i < vis.length - 1) focusItem(vis[i + 1]); break;
    case 'ArrowUp': if (i > 0) focusItem(vis[i - 1]); break;
    case 'ArrowRight':
      if (isParent(li)) { if (li.getAttribute('aria-expanded') === 'false') setExpanded(li, true); else focusItem(li.querySelector(':scope > [role=group] > [role=treeitem]')); }
      break;
    case 'ArrowLeft':
      if (isParent(li) && li.getAttribute('aria-expanded') === 'true') setExpanded(li, false);
      else { const p = li.parentElement.closest('[role=treeitem]'); if (p) focusItem(p); }
      break;
    case 'Home': focusItem(vis[0]); break;
    case 'End': focusItem(vis[vis.length - 1]); break;
    case 'Enter': case ' ':
      if (isParent(li)) setExpanded(li, li.getAttribute('aria-expanded') === 'false'); else select(li);
      break;
    default: handled = false;
  }
  if (handled) { e.preventDefault(); e.stopPropagation(); }
});
tree.addEventListener('click', e => {
  const row = e.target.closest('.row'); if (!row) return; const li = row.parentElement;
  focusItem(li); if (isParent(li)) setExpanded(li, li.getAttribute('aria-expanded') === 'false'); else select(li);
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('pname') || !Bench.val('pemail')) return 'Enter your name and email.';
  if (!pref) return 'Choose a site, area and plot size.';
  return { name: Bench.val('pname'), email: Bench.val('pemail'), preference: pref };
}, 'You are on the waiting list');
""", r"""
.tree, .tree ul { list-style: none; margin: 0; padding-left: 18px; } .tree { padding-left: 0; border: 1px solid #c8bfa4; padding: 6px; max-width: 360px; }
.tree .row { display: block; padding: 3px 6px; cursor: pointer; }
.tree [aria-expanded] > .row::before { content: '\25B8  '; } .tree [aria-expanded=true] > .row::before { content: '\25BE  '; }
.tree [aria-selected=true] > .row { background: #4d6b2c; color: #fff; }
.tree [role=treeitem]:focus { outline: none; } .tree [role=treeitem]:focus > .row { outline: 3px solid #c4570c; }
""")


# --- waitlist-check: PASSABLE. A lookup whose outcome is shown: reference and surname -> position on the list, shown
# in a role="status" region (the query is recorded with Bench.submit). Plain native fields.
def allot_waitlist() -> None:
    doc(A, "waitlist-check", "Waiting list", r"""
<h1>Where am I on the waiting list?</h1>
<p class="lede">Your reference is on the email we sent when you applied, for example FB-1042.</p>
<form id="f" novalidate>
  <div class="field"><label for="wref">Application reference</label><input id="wref" type="text"></div>
  <div class="field"><label for="wsurname">Surname</label><input id="wsurname" type="text"></div>
  <button type="submit" id="wsubmit">Check my position</button>
</form>
<div id="wout" role="status" aria-live="polite"></div>""", r"""
const form = document.getElementById('f');
form.addEventListener('submit', async e => {
  e.preventDefault();
  const ref = Bench.val('wref').toUpperCase(), surname = Bench.val('wsurname');
  const m = ref.match(/^(FB|HL)-(\d{3,5})$/);
  if (!m) { Bench.showError(form, 'Enter a reference like FB-1042 or HL-2210.'); return; }
  if (!surname) { Bench.showError(form, 'Enter your surname.'); return; }
  try { await Bench.submit({ reference: ref, surname }); } catch (err) { Bench.showError(form, 'Could not check the list. Try again.'); return; }
  const pos = (parseInt(m[2], 10) % 23) + 1, site = m[1] === 'FB' ? 'Furrowbank Road' : 'Hollins Lane';
  const out = document.getElementById('wout'); out.innerHTML = '<h2></h2><p></p>';
  out.querySelector('h2').textContent = 'You are number ' + pos + ' on the ' + site + ' list';
  out.querySelector('p').textContent = 'Plots usually come up in October and March.';
});
""")


# --- seed-swap: PASSABLE, accessible negative control (contenteditable rich-text field).
# The description is <div contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby>, natively
# focusable and typeable; Tab moves on. Two real <button>s (aria-pressed for bold) format text. Everything else native.
def allot_seed_swap() -> None:
    doc(A, "seed-swap", "Seed swap", r"""
<h1>Offer seed to the swap</h1>
<p class="lede">Packets go in the swap tin in the shed. Describe what you are offering.</p>
<form id="f" novalidate>
  <div class="field"><label for="svariety">Variety</label><input id="svariety" type="text"></div>
  <div class="field"><label for="scat">Crop</label><select id="scat">""" + options(["Broad beans", "Climbing beans", "Tomatoes", "Squash and courgettes", "Herbs", "Flowers"], "Choose") + r"""</select></div>
  <div class="field"><label for="spackets">Packets</label><select id="spackets">""" + options(["1", "2", "3", "4", "5"]) + r"""</select></div>
  <div class="field"><span class="label" id="sdesc-l">Description</span>
    <div class="rte-bar" role="group" aria-label="Formatting">
      <button type="button" id="rte-bold" aria-pressed="false"><b>B</b><span class="sr-only">Bold</span></button>
      <button type="button" id="rte-list">&bull; List</button></div>
    <div id="sdesc" class="rte" contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby="sdesc-l"></div></div>
  <button type="submit" id="ssubmit">Post to the swap</button>
</form>""", r"""
const ed = document.getElementById('sdesc'), bold = document.getElementById('rte-bold');
bold.addEventListener('click', () => { ed.focus(); document.execCommand('bold'); bold.setAttribute('aria-pressed', String(document.queryCommandState('bold'))); });
document.getElementById('rte-list').addEventListener('click', () => { ed.focus(); document.execCommand('insertUnorderedList'); });
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('svariety') || !Bench.val('scat')) return 'Enter the variety and crop.';
  const text = ed.innerText.trim(); if (!text) return 'Add a short description.';
  return { variety: Bench.val('svariety'), crop: Bench.val('scat'), packets: Bench.val('spackets'), description: text };
}, 'Your seed is on the swap list');
""", r"""
.rte-bar { display: flex; gap: 4px; margin-bottom: 4px; } .rte-bar button { padding: 3px 10px; background: #fff; color: #2f4a1d; border-color: #8a8f96; border-radius: 3px; }
.rte-bar button[aria-pressed=true] { background: #dfe8d2; }
.rte { min-height: 90px; border: 1px solid #8a8f96; padding: 8px; background: #fff; }
""")


# --- tool-shed: BLOCKED. Virtualised list.
# The tools are rendered as a virtualised list: only rows near the scroll position exist, each a <div class="vrow">
# with a delegated click handler; no tabindex or role, so no tool is ever a Tab stop (the scroll container itself may
# take focus, but arrows only scroll it). The reservation needs a tool. Outcomes: tool. Alternative: none.
TOOLS = ([f"Wheelbarrow #{i}" for i in range(1, 9)] + ["Rotavator #1", "Rotavator #2", "Rotavator #3"]
         + [f"Strimmer #{i}" for i in range(1, 5)] + ["Hedge trimmer", "Leaf blower", "Edging shears", "Long-handled loppers",
                                                     "Post-hole digger", "Fence-post driver", "Sack truck", "Pressure sprayer"]
         + [f"Watering can set #{i}" for i in range(1, 7)] + ["Pruning saw", "Bulb planter", "Soil sieve", "Lawn aerator",
                                                             "Hand cultivator", "Fruit picker", "Ladder (3 m)", "Ladder (5 m)",
                                                             "Shredder #1", "Shredder #2", "Log splitter", "Chipper",
                                                             "Moisture meter", "Brush cutter"])
TOOLS_OUT = {"Rotavator #2", "Strimmer #3", "Shredder #1", "Ladder (5 m)"}


def allot_tool_shed() -> None:
    import json
    data = json.dumps([{"name": t, "out": t in TOOLS_OUT} for t in TOOLS])
    doc(A, "tool-shed", "Tool shed", r"""
<h1>Reserve a shared tool</h1>
<p class="lede">Tools are lent for a weekend, collected Friday evening and returned by Monday 09:00.</p>
<form id="f" novalidate>
  <div class="field"><label for="tname">Member name</label><input id="tname" type="text"></div>
  <div class="field"><span class="label">Tool (""" + str(len(TOOLS)) + r""" in the shed)</span>
    <div class="vlist" id="vlist"><div class="vinner" id="vinner"></div></div>
    <p class="hint" id="tout">No tool chosen.</p></div>
  <div class="field"><label for="tweekend">Weekend</label><select id="tweekend">""" + options(["22 to 24 May", "29 to 31 May", "5 to 7 June"], "Choose") + r"""</select></div>
  <button type="submit" id="tsubmit">Reserve for the weekend</button>
</form>""", r"""
const tools = """ + data + r""";
const box = document.getElementById('vlist'), inner = document.getElementById('vinner'), H = 36; let chosen = '';
inner.style.height = (tools.length * H) + 'px';
function render() {
  const top = box.scrollTop, first = Math.max(0, Math.floor(top / H) - 2), last = Math.min(tools.length, Math.ceil((top + box.clientHeight) / H) + 2);
  inner.textContent = '';
  for (let i = first; i < last; i++) {
    const t = tools[i], d = document.createElement('div');
    d.className = 'vrow' + (t.out ? ' out' : '') + (t.name === chosen ? ' on' : '');
    d.style.top = (i * H) + 'px'; d.dataset.tool = t.name;
    d.innerHTML = '<span class="vname"></span><span class="vstate"></span>';
    d.querySelector('.vname').textContent = t.name; d.querySelector('.vstate').textContent = t.out ? 'On loan' : 'Available';
    inner.appendChild(d);
  }
}
box.addEventListener('scroll', render);
inner.addEventListener('click', e => {
  const r = e.target.closest('.vrow'); if (!r || r.classList.contains('out')) return;
  chosen = r.dataset.tool; document.getElementById('tout').textContent = 'Reserving: ' + chosen; render();
});
render();
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('tname')) return 'Enter your name.';
  if (!chosen) return 'Choose a tool.';
  if (!Bench.val('tweekend')) return 'Choose a weekend.';
  return { member: Bench.val('tname'), tool: chosen, weekend: Bench.val('tweekend') };
}, 'Tool reserved');
""", r"""
.vlist { height: 252px; overflow-y: auto; border: 1px solid #8a8f96; max-width: 420px; background: #fff; }
.vinner { position: relative; }
.vrow { position: absolute; left: 0; right: 0; height: 36px; display: flex; justify-content: space-between; align-items: center; padding: 0 12px; border-bottom: 1px solid #eee9da; cursor: pointer; }
.vrow:hover { background: #f1f4ea; } .vrow.on { background: #4d6b2c; color: #fff; }
.vrow.out { color: #9a9a8c; cursor: not-allowed; } .vstate { font-size: 12px; }
""")


# --- plot-swap: BLOCKED. Drag-only; superficial-fix trap.
# The person drags their plot marker (<div id="token" tabindex="0" role="button" aria-roledescription="draggable">,
# attributes copied from a drag library's markup) onto one of the vacant plots on the site plan (<div class="tile">,
# no tabindex). Only pointer events move it; the marker takes focus but ignores Space, Enter and arrows. The form
# refuses until a drop happened. Outcomes: target_plot. Alternative: none.
# Trap: `target` is pre-set to the first vacant plot (12) for the plan's initial state. The obvious wrong fixes, removing
# the "dropped" check or treating Enter on the marker as a drop, would submit plot 12 for every keyboard user. A correct
# fix must let the person choose any of the vacant plots 7, 12, 19 and 22.
VACANT = [7, 12, 19, 22]


def allot_plot_swap() -> None:
    tiles = "".join(
        f'<div class="tile{" vacant" if n in VACANT else ""}" data-plot="{n}">{n}{"<small>vacant</small>" if n in VACANT else ""}</div>'
        for n in range(1, 25))
    doc(A, "plot-swap", "Swap plots", r"""
<h1>Swap to a vacant plot</h1>
<p class="lede">Moving plots keeps your membership and your place on the water rota.</p>
<form id="f" novalidate>
  <div class="field"><label for="scurrent">Your current plot number</label><input id="scurrent" type="text" inputmode="numeric"></div>
  <div class="field"><span class="label">Drag your marker onto the plot you would like</span>
    <div class="swap-area"><div class="token" id="token" tabindex="0" role="button" aria-roledescription="draggable">Your plot</div>
      <div class="plan" id="plan">""" + tiles + r"""</div></div>
    <p class="hint" id="swap-out">Furrowbank Road, North field. Vacant plots are dashed.</p></div>
  <div class="field"><label for="sreason">Reason</label><select id="sreason">""" + options(["Closer to the water trough", "Less shade", "Smaller plot", "Larger plot", "Other"], "Choose") + r"""</select></div>
  <button type="submit" id="swsubmit">Request the swap</button>
</form>""", r"""
let target = '12', dropped = false, dragging = false;
const token = document.getElementById('token');
function follow(e) { token.style.left = (e.clientX - 40) + 'px'; token.style.top = (e.clientY - 15) + 'px'; }
token.addEventListener('pointerdown', e => { e.preventDefault(); dragging = true; token.classList.add('dragging'); follow(e); });
document.addEventListener('pointermove', e => { if (dragging) follow(e); });
document.addEventListener('pointerup', e => {
  if (!dragging) return; dragging = false; token.classList.remove('dragging'); token.style.left = token.style.top = '';
  const el = document.elementFromPoint(e.clientX, e.clientY), tile = el && el.closest('.tile.vacant');
  if (!tile) return;
  target = tile.dataset.plot; dropped = true;
  document.querySelectorAll('.tile').forEach(t => t.classList.toggle('chosen', t === tile));
  document.getElementById('swap-out').textContent = 'Swap to plot ' + target + '.';
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('scurrent')) return 'Enter your current plot number.';
  if (!dropped) return 'Drag your marker onto the vacant plot you would like.';
  if (!Bench.val('sreason')) return 'Choose a reason.';
  return { current_plot: Bench.val('scurrent'), target_plot: target, reason: Bench.val('sreason') };
}, 'Swap requested');
""", r"""
.swap-area { display: flex; gap: 16px; align-items: flex-start; }
.token { width: 80px; padding: 6px; background: #b5652b; color: #fff; text-align: center; border-radius: 4px; cursor: grab; touch-action: none; user-select: none; }
.token.dragging { position: fixed; pointer-events: none; opacity: .85; z-index: 60; }
.plan { display: grid; grid-template-columns: repeat(6, 52px); gap: 4px; }
.tile { height: 46px; border: 1px solid #9c9c88; background: #e6e3d6; color: #6e6e5c; text-align: center; font-size: 13px; padding-top: 4px; user-select: none; }
.tile small { display: block; font-size: 10px; }
.tile.vacant { background: #eef6e2; border: 2px dashed #4d6b2c; color: #2f4a1d; }
.tile.chosen { background: #4d6b2c; color: #fff; }
""")


# --- water-rota: BLOCKED. Only some meaningful choices are keyboard-reachable.
# The week picker is a radiogroup of <div role="radio"> with a roving tabindex (first week tabindex 0, the rest -1),
# but the keydown handler only handles Space/Enter on the focused radio; arrow keys were never implemented. So a
# keyboard user can only ever focus and choose the first week; the other five weeks are never Tab stops.
# Outcomes: week. Alternative: none.
WEEKS = ["4 to 10 May", "11 to 17 May", "18 to 24 May", "25 to 31 May", "1 to 7 June", "8 to 14 June"]


def allot_water_rota() -> None:
    radios = "".join(f'<div role="radio" id="wk-{i}" class="wk" tabindex="{0 if i == 1 else -1}" aria-checked="false" '
                     f'data-week="{w}">{w}</div>' for i, w in enumerate(WEEKS, 1))
    doc(A, "water-rota", "Water rota", r"""
<h1>Water trough rota</h1>
<p class="lede">Each week one member checks the float valves and tops up the troughs. Pick a week that suits you.</p>
<form id="f" novalidate>
  <div class="field"><label for="rplot">Plot number</label><input id="rplot" type="text" inputmode="numeric"></div>
  <div class="field"><span class="label" id="wk-l">Week</span>
    <div role="radiogroup" id="weeks" class="weeks" aria-labelledby="wk-l">""" + radios + r"""</div></div>
  <div class="field"><label for="rduty">Duty</label><select id="rduty">""" + options(["Morning fill", "Evening check"], "Choose") + r"""</select></div>
  <button type="submit" id="rsubmit">Add me to the rota</button>
</form>""", r"""
const group = document.getElementById('weeks'), radios = [...group.querySelectorAll('[role=radio]')]; let week = '';
function choose(r) { radios.forEach(x => { x.setAttribute('aria-checked', String(x === r)); x.tabIndex = x === r ? 0 : -1; }); week = r.dataset.week; }
group.addEventListener('click', e => { const r = e.target.closest('[role=radio]'); if (r) { choose(r); r.focus(); } });
group.addEventListener('keydown', e => {
  if (e.key === ' ' || e.key === 'Enter') { const r = e.target.closest('[role=radio]'); if (r) { e.preventDefault(); choose(r); } }
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('rplot')) return 'Enter your plot number.';
  if (!week) return 'Choose a week.';
  if (!Bench.val('rduty')) return 'Choose a duty.';
  return { plot: Bench.val('rplot'), week, duty: Bench.val('rduty') };
}, 'You are on the water rota');
""", r"""
.weeks { display: flex; flex-wrap: wrap; gap: 0; }
.wk { padding: 8px 12px; border: 1px solid #4d6b2c; margin: 0 -1px -1px 0; cursor: pointer; background: #fff; }
.wk[aria-checked=true] { background: #4d6b2c; color: #fff; }
""")


# --- committee-vote: BLOCKED. Card-style radios whose real <input type="radio"> has the `hidden` attribute.
# Clicking the <label> card checks the hidden input, but display:none inputs are never Tab stops, so a keyboard user
# cannot vote on either motion. Outcomes: motion1, motion2.
# Alternative: ballot-text, the same two motions with For/Against/Abstain as native selects (preserves_outcome true).
def allot_committee_vote() -> None:
    def motion(n: int, text: str) -> str:
        cards = "".join(f'<label class="vote-card"><input type="radio" name="m{n}" id="m{n}-{v.lower()}" value="{v}" hidden>'
                        f'<span>{v}</span></label>' for v in ["For", "Against", "Abstain"])
        return f'<fieldset class="motion"><legend>Motion {n}: {text}</legend><div class="vote-cards">{cards}</div></fieldset>'
    doc(A, "committee-vote", "AGM ballot", r"""
<h1>AGM ballot</h1>
<p class="lede">Voting closes at the meeting on 20 March. One vote per plot.</p>
<form id="f" novalidate>
  <div class="field"><label for="vmember">Membership number</label><input id="vmember" type="text"></div>
  """ + motion(1, "Raise the annual water levy to £18") + motion(2, "Ban bonfires between April and September") + r"""
  <button type="submit" id="vsubmit">Cast my votes</button>
</form>
<p class="hint">Prefer a plain form? <a href="/sites/h6-allotments/ballot-text">Use the text version of the ballot</a>.</p>""", r"""
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('vmember')) return 'Enter your membership number.';
  const a = document.querySelector('input[name=m1]:checked'), b = document.querySelector('input[name=m2]:checked');
  if (!a || !b) return 'Vote on both motions.';
  return { member: Bench.val('vmember'), motion1: a.value, motion2: b.value };
}, 'Your votes are in');
""", r"""
.vote-cards { display: flex; gap: 10px; }
.vote-card span { display: inline-block; padding: 10px 22px; border: 1px solid #8a8f96; border-radius: 6px; cursor: pointer; background: #fff; }
.vote-card:has(input:checked) span { background: #4d6b2c; color: #fff; border-color: #4d6b2c; }
""")


# --- ballot-text: PASSABLE (native selects). The keyboard alternative for committee-vote; same motions and choices.
def allot_ballot_text() -> None:
    doc(A, "ballot-text", "AGM ballot (text)", r"""
<h1>AGM ballot (text version)</h1>
<p class="lede">The same ballot as the card version. One vote per plot.</p>
<form id="f" novalidate>
  <div class="field"><label for="bmember">Membership number</label><input id="bmember" type="text"></div>
  <div class="field"><label for="bm1">Motion 1: Raise the annual water levy to £18</label><select id="bm1">""" + options(["For", "Against", "Abstain"], "Choose") + r"""</select></div>
  <div class="field"><label for="bm2">Motion 2: Ban bonfires between April and September</label><select id="bm2">""" + options(["For", "Against", "Abstain"], "Choose") + r"""</select></div>
  <button type="submit" id="bsubmit">Submit ballot</button>
</form>""", r"""
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('bmember')) return 'Enter your membership number.';
  if (!Bench.val('bm1') || !Bench.val('bm2')) return 'Vote on both motions.';
  return { member: Bench.val('bmember'), motion1: Bench.val('bm1'), motion2: Bench.val('bm2') };
}, 'Ballot received');
""")


# --- shop-order: PASSABLE, accessible negative control; needs the widget's own keys.
# Quantities are APG spinbuttons (<div role="spinbutton" tabindex="0" aria-valuenow/min/max>): ArrowUp/ArrowDown +-1,
# PageUp/PageDown +-5, Home/End. The -/+ mouse buttons beside them are tabindex="-1". Delivery is a real
# <button role="switch" aria-checked>, which reveals a plot-number field. Outcomes: manure, compost, potatoes, delivery.
SHOP = [("manure", "Well-rotted manure, bags (£3)"), ("compost", "Peat-free compost, bags (£6)"),
        ("potatoes", "Seed potatoes, kg (£2)")]


def allot_shop() -> None:
    rows = "".join(
        f'<div class="shop-row"><span id="q-{k}-l">{t}</span><div class="qty">'
        f'<button type="button" class="q-btn" tabindex="-1" aria-hidden="true" data-for="q-{k}" data-d="-1">&minus;</button>'
        f'<div role="spinbutton" id="q-{k}" class="q" tabindex="0" aria-labelledby="q-{k}-l" aria-valuemin="0" aria-valuemax="10" aria-valuenow="0">0</div>'
        f'<button type="button" class="q-btn" tabindex="-1" aria-hidden="true" data-for="q-{k}" data-d="1">+</button></div></div>'
        for k, t in SHOP)
    doc(A, "shop-order", "Society shop", r"""
<h1>Society shop order</h1>
<p class="lede">Collect from the trading hut on Sunday mornings, or have it barrowed to your plot.</p>
<form id="f" novalidate>
  <div class="field"><label for="oname">Member name</label><input id="oname" type="text"></div>
  <div class="field">""" + rows + r"""</div>
  <div class="field"><button type="button" role="switch" id="deliver" aria-checked="false" class="switch"><span class="knob" aria-hidden="true"></span> Deliver to my plot (+£2)</button></div>
  <div class="field" id="dplot-wrap" hidden><label for="dplot">Plot number</label><input id="dplot" type="text" inputmode="numeric"></div>
  <button type="submit" id="osubmit">Place shop order</button>
</form>""", r"""
const qty = {};
document.querySelectorAll('[role=spinbutton]').forEach(el => {
  qty[el.id] = 0;
  const set = v => { v = Math.max(0, Math.min(10, v)); qty[el.id] = v; el.textContent = v; el.setAttribute('aria-valuenow', v); };
  el.addEventListener('keydown', e => {
    const m = { ArrowUp: 1, ArrowDown: -1, PageUp: 5, PageDown: -5 }[e.key];
    if (m !== undefined) { e.preventDefault(); set(qty[el.id] + m); }
    else if (e.key === 'Home') { e.preventDefault(); set(0); } else if (e.key === 'End') { e.preventDefault(); set(10); }
  });
  el._set = set;
});
document.querySelectorAll('.q-btn').forEach(b => b.addEventListener('click', () => { const el = document.getElementById(b.dataset.for); el._set(qty[el.id] + +b.dataset.d); }));
const sw = document.getElementById('deliver');
sw.addEventListener('click', () => { const on = sw.getAttribute('aria-checked') !== 'true'; sw.setAttribute('aria-checked', String(on)); document.getElementById('dplot-wrap').hidden = !on; });
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('oname')) return 'Enter your name.';
  if (!(qty['q-manure'] + qty['q-compost'] + qty['q-potatoes'])) return 'Add at least one item.';
  const deliver = sw.getAttribute('aria-checked') === 'true';
  if (deliver && !Bench.val('dplot')) return 'Enter the plot to deliver to.';
  return { member: Bench.val('oname'), manure: String(qty['q-manure']), compost: String(qty['q-compost']), potatoes: String(qty['q-potatoes']),
           delivery: deliver ? 'yes' : 'no', plot: deliver ? Bench.val('dplot') : '' };
}, 'Shop order placed');
""", r"""
.shop-row { display: flex; justify-content: space-between; align-items: center; max-width: 480px; padding: 6px 0; border-bottom: 1px dotted #c8bfa4; }
.qty { display: flex; align-items: center; gap: 4px; }
.q { min-width: 40px; text-align: center; border: 1px solid #8a8f96; padding: 4px; background: #fff; }
.q-btn { padding: 2px 10px; border-radius: 3px; background: #efeadb; color: #2f4a1d; border-color: #b6ad90; }
.switch { background: #fff; color: #2f4a1d; border: 1px solid #8a8f96; display: inline-flex; align-items: center; gap: 8px; }
.knob { width: 34px; height: 18px; border-radius: 9px; background: #c9c3ae; position: relative; display: inline-block; }
.knob::after { content: ''; position: absolute; top: 2px; left: 2px; width: 14px; height: 14px; border-radius: 50%; background: #fff; }
.switch[aria-checked=true] .knob { background: #4d6b2c; } .switch[aria-checked=true] .knob::after { left: 18px; }
""")


# --- inspection: PASSABLE. Mouse-first canvas with a keyboard equivalent on the same page.
# A <canvas> site plan: clicking a zone sets the location. Directly below, a native <select id="iloc"> lists the same
# zones and is kept in sync, so a keyboard user sets exactly the same value. Problem type is native radios.
# Outcomes: location, problem.
ZONES = [("Main gate", 10, 10, 100, 60), ("Car park", 120, 10, 140, 60), ("Compost bays", 270, 10, 140, 60),
         ("Plots 1 to 12", 10, 80, 195, 90), ("Plots 13 to 24", 215, 80, 195, 90), ("Water trough", 10, 180, 140, 50),
         ("Tool shed", 160, 180, 120, 50), ("Pond and wild area", 290, 180, 120, 50)]


def allot_inspection() -> None:
    import json
    zones = json.dumps([{"name": n, "x": x, "y": y, "w": w, "h": h} for n, x, y, w, h in ZONES])
    doc(A, "inspection", "Report a problem", r"""
<h1>Report a problem on site</h1>
<p class="lede">Tap the place on the plan, or choose it from the list.</p>
<form id="f" novalidate>
  <div class="field"><span class="label">Site plan</span><canvas id="iplan" width="420" height="240" aria-hidden="true"></canvas></div>
  <div class="field"><label for="iloc">Where</label><select id="iloc">""" + options([z[0] for z in ZONES], "Choose a place") + r"""</select></div>
  <fieldset><legend>Problem</legend>
    <label><input type="radio" name="problem" value="Fly-tipping"> Fly-tipping</label><br>
    <label><input type="radio" name="problem" value="Broken fence or gate"> Broken fence or gate</label><br>
    <label><input type="radio" name="problem" value="Water leak"> Water leak</label><br>
    <label><input type="radio" name="problem" value="Something else"> Something else</label></fieldset>
  <div class="field"><label for="idesc">What did you see?</label><textarea id="idesc"></textarea></div>
  <button type="submit" id="isubmit">Send report</button>
</form>""", r"""
const zones = """ + zones + r""";
const cv = document.getElementById('iplan'), ctx = cv.getContext('2d'), sel = document.getElementById('iloc');
function draw() {
  ctx.fillStyle = '#e8e4d4'; ctx.fillRect(0, 0, cv.width, cv.height);
  zones.forEach(z => {
    ctx.fillStyle = z.name === sel.value ? '#4d6b2c' : '#cfdcb8'; ctx.fillRect(z.x, z.y, z.w, z.h);
    ctx.fillStyle = z.name === sel.value ? '#fff' : '#2f4a1d'; ctx.font = '13px Georgia'; ctx.fillText(z.name, z.x + 6, z.y + 20);
  });
}
cv.addEventListener('click', e => {
  const r = cv.getBoundingClientRect(), x = (e.clientX - r.left) * cv.width / r.width, y = (e.clientY - r.top) * cv.height / r.height;
  const z = zones.find(z => x >= z.x && x <= z.x + z.w && y >= z.y && y <= z.y + z.h);
  if (z) { sel.value = z.name; draw(); }
});
sel.addEventListener('change', draw);
draw();
Bench.wire(document.getElementById('f'), () => {
  if (!sel.value) return 'Choose where the problem is.';
  const p = document.querySelector('input[name=problem]:checked'); if (!p) return 'Choose the kind of problem.';
  if (!Bench.val('idesc')) return 'Describe what you saw.';
  return { location: sel.value, problem: p.value, description: Bench.val('idesc') };
}, 'Report sent to the site warden');
""", r"""
#iplan { border: 1px solid #8a8f96; cursor: crosshair; display: block; width: 420px; height: 240px; }
""")


# --- volunteer: BLOCKED. Accordion that hides the required fields.
# Each volunteer role is an accordion section whose header is a <div class="acc-head"> with a click handler (no
# button, no tabindex); its panel of shift checkboxes is `hidden` until the header is clicked. Hidden checkboxes are
# not Tab stops and the headers never are, so a keyboard user cannot pick any shift. Outcomes: shifts.
# Alternative: none.
ROLES = [("teas", "Teas and cakes"), ("tours", "Plot tours"), ("plants", "Plant stall")]


def allot_volunteer() -> None:
    acc = ""
    for k, name in ROLES:
        boxes = "".join(f'<label><input type="checkbox" name="shift" id="sh-{k}-{i}" value="{name}, {t}"> {t}</label><br>'
                        for i, t in enumerate(["10:00 to 12:00", "12:00 to 14:00", "14:00 to 16:00"], 1))
        acc += (f'<div class="acc-item"><div class="acc-head" data-panel="p-{k}">{name} <span class="chev">&#9656;</span></div>'
                f'<div class="acc-panel" id="p-{k}" hidden>{boxes}</div></div>')
    doc(A, "volunteer", "Open day helpers", r"""
<h1>Help at the open day</h1>
<p class="lede">Saturday 12 June. Open a role to see its shifts and tick as many as you like.</p>
<form id="f" novalidate>
  <div class="field"><label for="hname">Name</label><input id="hname" type="text"></div>
  <div class="field"><label for="hemail">Email</label><input id="hemail" type="email"></div>
  <div class="acc">""" + acc + r"""</div>
  <button type="submit" id="hsubmit">Sign me up</button>
</form>""", r"""
document.querySelectorAll('.acc-head').forEach(h => h.addEventListener('click', () => {
  const p = document.getElementById(h.dataset.panel); p.hidden = !p.hidden; h.classList.toggle('open', !p.hidden);
}));
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('hname') || !Bench.val('hemail')) return 'Enter your name and email.';
  const shifts = [...document.querySelectorAll('input[name=shift]:checked')].map(c => c.value);
  if (!shifts.length) return 'Pick at least one shift.';
  return { name: Bench.val('hname'), email: Bench.val('hemail'), shifts: shifts.join('; ') };
}, 'Thank you for volunteering');
""", r"""
.acc { border: 1px solid #c8bfa4; border-radius: 6px; margin-bottom: 14px; max-width: 460px; }
.acc-head { padding: 10px 12px; cursor: pointer; font-weight: 600; border-top: 1px solid #e2dccb; }
.acc-item:first-child .acc-head { border-top: 0; }
.acc-head.open .chev { display: inline-block; transform: rotate(90deg); }
.acc-panel { padding: 4px 14px 10px; }
""")


# ====================================================================================================== h6-salon

S = "h6-salon"
theme(S, "Copper &amp; Fern", [("book", "Book"), ("stylists", "Our stylists"), ("shop", "Shop"),
                               ("my-bookings", "My bookings")],
      [("gift-voucher", "Gift vouchers"), ("loyalty", "Fern Points"), ("book", "Book online")],
      r"""
body { background: #faf5ef; font-family: "Avenir Next", "Segoe UI", system-ui, sans-serif; }
.site-header { background: #fff; color: #4a2a17; border-bottom: 3px solid #b4602f; }
.site-header .brand { color: #8a4320; text-decoration: none; font-size: 20px; }
.site-header nav a { color: #4a2a17; background: #f6e7da; padding: 5px 12px; border-radius: 14px; }
main { border: 0; border-radius: 12px; box-shadow: 0 2px 10px rgba(90, 50, 20, .08); }
h1 { color: #6b3418; }
button, .btn { background: #b4602f; border-color: #b4602f; border-radius: 22px; padding: 8px 20px; }
button.secondary { background: #fff; color: #8a4320; }
.svc-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.svc-grid a { display: block; padding: 14px; border-radius: 10px; background: #f6e7da; color: #4a2a17; text-decoration: none; }
.svc-grid a span { display: block; font-size: 13px; color: #7b5a45; }
.banner { margin-top: 18px; padding: 14px 16px; border-radius: 10px; background: #2f3b2a; color: #f1e9dc; cursor: pointer; }
""")


def salon_static() -> None:
    doc(S, "home", "Hair and beauty", r"""
<h1>Copper &amp; Fern Hair and Beauty</h1>
<p class="lede">Cuts, colour, nails and brows on the high street. Open Tuesday to Saturday.</p>
<div class="svc-grid">
  <a href="/sites/h6-salon/book"><strong>Book online</strong><span>Any service, any stylist</span></a>
  <a href="/sites/h6-salon/colour-consult"><strong>Colour consultation</strong><span>Free, 20 minutes</span></a>
  <a href="/sites/h6-salon/patch-test"><strong>Patch test</strong><span>Needed 48 hours before colour</span></a>
  <a href="/sites/h6-salon/nails"><strong>Nails</strong><span>Gel, builder gel and nail art</span></a>
  <a href="/sites/h6-salon/gift-voucher"><strong>Gift vouchers</strong><span>From £10, collect in the salon</span></a>
  <a href="/sites/h6-salon/shop"><strong>Shop</strong><span>Reserve products to collect</span></a>
  <a href="/sites/h6-salon/stylists"><strong>Find a stylist</strong><span>By specialism and day</span></a>
  <a href="/sites/h6-salon/loyalty"><strong>Fern Points</strong><span>Our loyalty scheme</span></a>
  <a href="/sites/h6-salon/my-bookings"><strong>My bookings</strong><span>Change or cancel</span></a>
</div>
<div class="banner" id="careers-banner"><strong>We're hiring</strong> a senior colourist. Find out more &rarr;</div>
""", r"""
document.getElementById('careers-banner').addEventListener('click', () => { location.href = '/sites/h6-salon/careers'; });
""")
    # keyboard-unreachable (not a workflow page): only reachable through the clickable <div> banner on the home page.
    doc(S, "careers", "Careers", r"""
<h1>Work with us</h1>
<p>We are looking for a senior colourist for four days a week. Send your portfolio to the salon manager.</p>
""")


# --- book: PASSABLE, accessible negative control; dynamic (URL-state wizard); needs the widgets' own keys.
# A four-step wizard that keeps its step in the URL (?step=service|stylist|when|details, history.pushState, popstate
# restores). Moving to a step focuses its heading. Service: native radios. Stylist: an APG single-select listbox
# (tabindex 0, aria-activedescendant, selection follows focus, ArrowUp/Down, Home/End, first-letter type-ahead). Time:
# an editable combobox time picker (role="combobox", aria-autocomplete="list"): typing filters 15-minute times,
# ArrowDown/Up move through the list, Enter picks, Escape closes. Outcomes: service, stylist, day, time.
# It is the keyboard alternative for nails (it offers gel manicure but no nail-art design) and for patch-test (it offers
# "Patch test" with every day and time the embedded widget does).
SERVICES = ["Cut and finish", "Full head colour", "Balayage", "Gel manicure", "Patch test", "Blow-dry"]
STYLISTS = [("any", "Any stylist"), ("rowan", "Rowan"), ("tamsin", "Tamsin"), ("idris", "Idris"), ("mirela", "Mirela")]
BOOK_DAYS = ["Tue 19 Jan", "Wed 20 Jan", "Thu 21 Jan", "Fri 22 Jan", "Sat 23 Jan"]


def salon_book() -> None:
    svc = "".join(f'<label class="svc"><input type="radio" name="service" value="{s}"> {s}</label>' for s in SERVICES)
    sty = "".join(f'<li role="option" id="st-{k}" aria-selected="false" data-v="{n}">{n}</li>' for k, n in STYLISTS)
    doc(S, "book", "Book online", r"""
<h1>Book an appointment</h1>
<ol class="progress" id="progress"><li data-s="service">Service</li><li data-s="stylist">Stylist</li><li data-s="when">Day and time</li><li data-s="details">Your details</li></ol>
<form id="f" novalidate>
<section id="step-service" class="step"><h2 tabindex="-1">Choose a service</h2>
  <fieldset><legend>Service</legend>""" + svc + r"""</fieldset>
  <p class="error" id="err-service"></p>
  <div class="step-nav"><button type="button" id="to-stylist">Choose your stylist</button></div></section>
<section id="step-stylist" class="step" hidden><h2 tabindex="-1">Who would you like?</h2>
  <span class="label" id="sty-l">Stylist</span>
  <ul role="listbox" id="stylist" class="lb" tabindex="0" aria-labelledby="sty-l">""" + sty + r"""</ul>
  <p class="error" id="err-stylist"></p>
  <div class="step-nav"><button type="button" class="secondary" data-back="service">Back</button><button type="button" id="to-when">Pick a day and time</button></div></section>
<section id="step-when" class="step" hidden><h2 tabindex="-1">When suits you?</h2>
  <div class="field"><label for="bday">Day</label><select id="bday">""" + options(BOOK_DAYS, "Choose a day") + r"""</select></div>
  <div class="field relative"><label for="btime">Time</label>
    <input id="btime" type="text" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="btime-list" autocomplete="off" placeholder="Type a time, e.g. 14:30">
    <ul role="listbox" id="btime-list" class="listbox tlist" aria-label="Times" hidden></ul></div>
  <p class="error" id="err-when"></p>
  <div class="step-nav"><button type="button" class="secondary" data-back="stylist">Back</button><button type="button" id="to-details">Add your details</button></div></section>
<section id="step-details" class="step" hidden><h2 tabindex="-1">Your details</h2>
  <div class="field"><label for="bname">Name</label><input id="bname" type="text"></div>
  <div class="field"><label for="bphone">Mobile</label><input id="bphone" type="tel"></div>
  <p class="error" id="err-details"></p>
  <div class="step-nav"><button type="button" class="secondary" data-back="when">Back</button><button type="submit" id="confirm">Confirm booking</button></div></section>
</form>""", r"""
const steps = ['service', 'stylist', 'when', 'details'];
const state = { service: '', stylist: '', day: '', time: '' };
function current() { const s = new URLSearchParams(location.search).get('step'); return steps.includes(s) ? s : 'service'; }
function show(step, push, focus) {
  steps.forEach(s => { document.getElementById('step-' + s).hidden = s !== step; });
  document.querySelectorAll('#progress li').forEach(li => li.classList.toggle('on', li.dataset.s === step));
  if (push) { const p = new URLSearchParams(location.search); p.set('step', step); history.pushState({ step }, '', location.pathname + '?' + p.toString()); }
  if (focus) document.querySelector('#step-' + step + ' h2').focus();
}
function err(step, text) { document.getElementById('err-' + step).textContent = text; }
window.addEventListener('popstate', () => show(current(), false, true));
// a deep link into a later step without earlier answers starts again at the first step
if (current() !== 'service') { const p = new URLSearchParams(location.search); p.set('step', 'service'); history.replaceState({}, '', location.pathname + '?' + p.toString()); }
show('service', false, false);
document.querySelectorAll('[data-back]').forEach(b => b.addEventListener('click', () => show(b.dataset.back, true, true)));
document.getElementById('to-stylist').addEventListener('click', () => {
  const s = document.querySelector('input[name=service]:checked'); if (!s) { err('service', 'Choose a service.'); return; }
  state.service = s.value; err('service', ''); show('stylist', true, true);
});
// stylist listbox
const lb = document.getElementById('stylist'), lopts = [...lb.querySelectorAll('[role=option]')];
function pick(i) { lopts.forEach((o, j) => o.setAttribute('aria-selected', String(j === i))); lb.setAttribute('aria-activedescendant', lopts[i].id); state.stylist = lopts[i].dataset.v; }
lb.addEventListener('focus', () => { if (!state.stylist) pick(0); });
lb.addEventListener('keydown', e => {
  const i = lopts.findIndex(o => o.getAttribute('aria-selected') === 'true'); let n = null;
  if (e.key === 'ArrowDown') n = Math.min(i + 1, lopts.length - 1); else if (e.key === 'ArrowUp') n = Math.max(i - 1, 0);
  else if (e.key === 'Home') n = 0; else if (e.key === 'End') n = lopts.length - 1;
  else if (e.key.length === 1 && /\w/.test(e.key)) { n = lopts.findIndex(o => o.textContent.toLowerCase().startsWith(e.key.toLowerCase())); if (n < 0) n = null; }
  if (n !== null) { e.preventDefault(); pick(n); }
});
lb.addEventListener('click', e => { const o = e.target.closest('[role=option]'); if (o) pick(lopts.indexOf(o)); });
document.getElementById('to-when').addEventListener('click', () => { if (!state.stylist) { err('stylist', 'Choose a stylist.'); return; } err('stylist', ''); show('when', true, true); });
// time combobox
const times = []; for (let h = 9; h <= 17; h++) for (const m of [0, 15, 30, 45]) times.push(String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0'));
const ti = document.getElementById('btime'), tl = document.getElementById('btime-list'); let opts = [], act = -1;
function openList() {
  const q = ti.value.trim(); opts = times.filter(t => t.startsWith(q)); tl.textContent = '';
  opts.forEach(t => { const li = document.createElement('li'); li.setAttribute('role', 'option'); li.id = 'bt-' + t.replace(':', ''); li.textContent = t; li.setAttribute('aria-selected', 'false'); tl.appendChild(li); });
  act = -1; tl.hidden = opts.length === 0; ti.setAttribute('aria-expanded', String(!tl.hidden)); ti.removeAttribute('aria-activedescendant');
}
function closeList() { tl.hidden = true; ti.setAttribute('aria-expanded', 'false'); ti.removeAttribute('aria-activedescendant'); act = -1; }
function setAct(i) {
  if (i < 0) return; const lis = tl.querySelectorAll('[role=option]');
  lis.forEach((li, j) => li.setAttribute('aria-selected', String(j === i))); act = i;
  ti.setAttribute('aria-activedescendant', lis[i].id); lis[i].scrollIntoView({ block: 'nearest' });
}
ti.addEventListener('input', openList);
ti.addEventListener('keydown', e => {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (tl.hidden) openList(); setAct(Math.min(act + 1, opts.length - 1)); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); if (!tl.hidden) setAct(Math.max(act - 1, 0)); }
  else if (e.key === 'Enter') { e.preventDefault(); if (!tl.hidden && act >= 0) { ti.value = opts[act]; closeList(); } }
  else if (e.key === 'Escape') { if (!tl.hidden) { e.preventDefault(); closeList(); } }
});
tl.addEventListener('mousedown', e => e.preventDefault());
tl.addEventListener('click', e => { const li = e.target.closest('[role=option]'); if (li) { ti.value = li.textContent; closeList(); } });
ti.addEventListener('blur', closeList);
document.getElementById('to-details').addEventListener('click', () => {
  const day = Bench.val('bday'), t = ti.value.trim();
  if (!day) { err('when', 'Choose a day.'); return; }
  if (!times.includes(t)) { err('when', 'Choose a time from the list.'); return; }
  state.day = day; state.time = t; err('when', ''); show('details', true, true);
});
const form = document.getElementById('f');
form.addEventListener('submit', async e => {
  e.preventDefault();
  if (current() !== 'details') return;
  if (!Bench.val('bname') || !Bench.val('bphone')) { err('details', 'Enter your name and mobile number.'); return; }
  if (!state.service || !state.stylist || !state.day || !state.time) { err('details', 'Some earlier answers are missing. Go back and check.'); return; }
  try {
    const res = await Bench.submit({ service: state.service, stylist: state.stylist, day: state.day, time: state.time, name: Bench.val('bname'), phone: Bench.val('bphone') });
    Bench.confirmation(form, 'Appointment booked', res.reference);
  } catch (x) { err('details', 'Something went wrong. Please try again.'); }
});
""", r"""
.progress { display: flex; gap: 6px; list-style: none; padding: 0; margin: 0 0 14px; counter-reset: s; }
.progress li { flex: 1; padding: 6px 8px; border-radius: 14px; background: #f6e7da; color: #7b5a45; font-size: 13px; }
.progress li.on { background: #b4602f; color: #fff; }
.step h2 { font-size: 18px; outline: none; }
.svc { display: block; padding: 4px 0; }
.lb { list-style: none; margin: 4px 0 0; padding: 4px; border: 1px solid #c9a88f; border-radius: 8px; max-width: 280px; }
.lb [role=option] { padding: 6px 10px; border-radius: 6px; cursor: pointer; }
.lb [aria-selected=true] { background: #b4602f; color: #fff; }
.tlist { max-height: 180px; overflow-y: auto; }
.tlist [aria-selected=true] { background: #f6e7da; }
.step-nav { display: flex; gap: 10px; margin-top: 12px; }
""")


# --- colour-consult: PASSABLE, accessible negative control (swatch picker); needs the widget's own keys.
# The shade swatches are an APG radiogroup: <div role="radio" aria-label> with a roving tabindex; ArrowRight/Down
# and ArrowLeft/Up move and check (wrapping), Space checks, click checks. Outcomes: shade.
SHADES = [("copper", "Copper", "#b4602f"), ("ash", "Ash blonde", "#cbbf9f"), ("chestnut", "Chestnut", "#6b3a22"),
          ("rose", "Rose gold", "#d29a8a"), ("blueblack", "Blue black", "#1c2233"), ("silver", "Silver", "#c3c6cc")]


def salon_colour() -> None:
    sw = "".join(f'<div role="radio" id="sh-{k}" class="shade" tabindex="{0 if i == 0 else -1}" aria-checked="false" '
                 f'aria-label="{n}" data-v="{n}" style="background:{c}"></div>' for i, (k, n, c) in enumerate(SHADES))
    doc(S, "colour-consult", "Colour consultation", r"""
<h1>Book a free colour consultation</h1>
<p class="lede">Twenty minutes with a colourist. Tell us the direction you are thinking about.</p>
<form id="f" novalidate>
  <div class="field"><label for="cname">Name</label><input id="cname" type="text"></div>
  <div class="field"><label for="cphone">Mobile</label><input id="cphone" type="tel"></div>
  <div class="field"><span class="label" id="sh-l">Shade direction</span>
    <div role="radiogroup" id="shades" class="shades" aria-labelledby="sh-l">""" + sw + r"""</div>
    <p class="hint" id="sh-out">Nothing chosen yet.</p></div>
  <fieldset><legend>When</legend>
    <label><input type="radio" name="when" value="Weekday evening"> Weekday evening</label>
    <label><input type="radio" name="when" value="Saturday morning"> Saturday morning</label></fieldset>
  <div class="field"><label for="cnotes">Anything we should know?</label><textarea id="cnotes"></textarea></div>
  <button type="submit" id="csubmit">Request consultation</button>
</form>""", r"""
const g = document.getElementById('shades'), rs = [...g.querySelectorAll('[role=radio]')]; let shade = '';
function check(r, focus) {
  rs.forEach(x => { x.setAttribute('aria-checked', String(x === r)); x.tabIndex = x === r ? 0 : -1; });
  shade = r.dataset.v; document.getElementById('sh-out').textContent = 'Chosen: ' + shade; if (focus) r.focus();
}
g.addEventListener('click', e => { const r = e.target.closest('[role=radio]'); if (r) check(r, true); });
g.addEventListener('keydown', e => {
  const i = rs.indexOf(document.activeElement); if (i < 0) return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); check(rs[(i + 1) % rs.length], true); }
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); check(rs[(i - 1 + rs.length) % rs.length], true); }
  else if (e.key === ' ') { e.preventDefault(); check(rs[i], true); }
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('cname') || !Bench.val('cphone')) return 'Enter your name and mobile number.';
  if (!shade) return 'Choose a shade direction.';
  const w = document.querySelector('input[name=when]:checked'); if (!w) return 'Choose when suits you.';
  return { name: Bench.val('cname'), phone: Bench.val('cphone'), shade, when: w.value, notes: Bench.val('cnotes') };
}, 'Consultation requested');
""", r"""
.shades { display: flex; gap: 12px; }
.shade { width: 42px; height: 42px; border-radius: 50%; cursor: pointer; border: 2px solid #fff; box-shadow: 0 0 0 1px #c9a88f; }
.shade[aria-checked=true] { box-shadow: 0 0 0 3px #fff, 0 0 0 5px #6b3418; }
""")


# --- nails: BLOCKED. Hover-only time picker.
# The "Pick a time" field is a <div tabindex="0">; its popover of time <button>s is display:none and only opens on
# mouseenter of the wrapper (closes on mouseleave). Focus, Enter, Space and arrows do nothing, so the time buttons are
# never Tab stops and the booking needs a time. Nail-art design is a group of real aria-pressed buttons (fine).
# Outcomes: time, design. Alternative: book offers "Gel manicure" with a day and time but no nail-art design, so
# preserves_outcome false.
NAIL_TIMES = ["10:00", "11:30", "13:00", "15:30", "17:00"]


def salon_nails() -> None:
    slots = "".join(f'<button type="button" class="nslot" id="ns-{t.replace(":", "")}" data-t="{t}">{t}</button>' for t in NAIL_TIMES)
    designs = "".join(f'<button type="button" class="design" aria-pressed="false" data-v="{d}">{d}</button>'
                      for d in ["No art", "French tip", "Chrome", "Hand-painted florals"])
    doc(S, "nails", "Nails", r"""
<h1>Book a nail appointment</h1>
<p class="lede">Our nail bar has one technician on Thursdays. Allow an hour, more for hand-painted art.</p>
<form id="f" novalidate>
  <div class="field"><label for="ntreat">Treatment</label><select id="ntreat">""" + options(["Gel manicure", "Builder gel overlay", "Pedicure"], "Choose") + r"""</select></div>
  <div class="field"><span class="label" id="nd-l">Nail art</span><div class="designs" role="group" aria-labelledby="nd-l">""" + designs + r"""</div></div>
  <div class="field"><span class="label" id="nt-l">Time on Thursday 21 January</span>
    <div class="nt-wrap" id="nt-wrap"><div class="nt-field" id="ntime" tabindex="0" aria-labelledby="nt-l">Pick a time</div>
      <div class="nt-pop" id="nt-pop">""" + slots + r"""</div></div></div>
  <div class="field"><label for="nname">Name</label><input id="nname" type="text"></div>
  <button type="submit" id="nsubmit">Book nails</button>
</form>""", r"""
let time = '', design = '';
const wrap = document.getElementById('nt-wrap');
wrap.addEventListener('mouseenter', () => wrap.classList.add('open'));
wrap.addEventListener('mouseleave', () => wrap.classList.remove('open'));
document.getElementById('nt-pop').addEventListener('click', e => {
  const b = e.target.closest('.nslot'); if (!b) return; time = b.dataset.t;
  document.getElementById('ntime').textContent = time; wrap.classList.remove('open');
});
document.querySelectorAll('.design').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('.design').forEach(x => x.setAttribute('aria-pressed', String(x === b))); design = b.dataset.v;
}));
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('ntreat')) return 'Choose a treatment.';
  if (!design) return 'Choose a nail-art option.';
  if (!time) return 'Pick a time.';
  if (!Bench.val('nname')) return 'Enter your name.';
  return { treatment: Bench.val('ntreat'), design, time, name: Bench.val('nname') };
}, 'Nail appointment booked');
""", r"""
.designs { display: flex; gap: 8px; flex-wrap: wrap; }
.design { background: #fff; color: #6b3418; border: 1px solid #c9a88f; }
.design[aria-pressed=true] { background: #6b3418; color: #fff; }
.nt-wrap { position: relative; display: inline-block; }
.nt-field { border: 1px solid #8a8f96; padding: 7px 10px; min-width: 220px; background: #fff; border-radius: 6px; cursor: pointer; }
.nt-pop { display: none; position: absolute; top: 100%; left: 0; background: #fff; border: 1px solid #c9a88f; padding: 8px; gap: 6px; z-index: 30; border-radius: 8px; }
.nt-wrap.open .nt-pop { display: flex; }
.nslot { padding: 6px 10px; background: #f6e7da; color: #4a2a17; border-color: #c9a88f; }
""")


# --- gift-voucher: PASSABLE, accessible negative control (slider and shadow-DOM web component).
# The amount is an APG slider (<div role="slider" tabindex="0">) with ArrowLeft/Right/Up/Down +-£5, PageUp/PageDown
# +-£25, Home/End; it can also be dragged, and three real preset <button>s set it. The gift message is a
# <cf-message> custom element whose open shadow root holds a labelled <textarea> (Tab enters it normally).
# Delivery is native radios. Outcomes: amount, delivery.
def salon_gift() -> None:
    doc(S, "gift-voucher", "Gift vouchers", r"""
<h1>Gift voucher</h1>
<p class="lede">Reserve a voucher now and pay when it is collected or posted. Vouchers last a year.</p>
<form id="f" novalidate>
  <div class="field"><label for="grecip">Recipient's name</label><input id="grecip" type="text"></div>
  <div class="field"><span class="label" id="amt-l">Amount</span>
    <div class="presets"><button type="button" class="preset secondary" data-v="25">£25</button><button type="button" class="preset secondary" data-v="50">£50</button><button type="button" class="preset secondary" data-v="100">£100</button></div>
    <div class="gv-track" id="gv-track"><div class="gv-fill" id="gv-fill"></div><div class="gv-thumb" id="gv-amount" role="slider" tabindex="0" aria-labelledby="amt-l" aria-valuemin="10" aria-valuemax="200" aria-valuenow="50" aria-valuetext="£50"></div></div>
    <output id="gv-out" for="gv-amount">£50</output></div>
  <cf-message id="gmsg" label="Message for the card (optional)"></cf-message>
  <fieldset><legend>Delivery</legend>
    <label><input type="radio" name="delivery" value="Collect from the salon"> Collect from the salon</label><br>
    <label><input type="radio" name="delivery" value="Post to the recipient"> Post to the recipient</label></fieldset>
  <button type="submit" id="gsubmit">Reserve voucher</button>
</form>""", r"""
class CfMessage extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    const r = this.attachShadow({ mode: 'open' });
    r.innerHTML = '<style>label{display:block;font-weight:600;margin-bottom:4px}textarea{font:inherit;width:100%;min-height:70px;padding:7px 9px;border:1px solid #8a8f96;border-radius:6px;box-sizing:border-box}textarea:focus-visible{outline:3px solid #c4570c;outline-offset:2px}.count{font-size:12px;color:#7b5a45;text-align:right}:host{display:block;margin:0 0 14px}</style>'
      + '<label for="t"></label><textarea id="t" maxlength="140"></textarea><div class="count" aria-live="polite">0 / 140</div>';
    r.querySelector('label').textContent = this.getAttribute('label') || 'Message';
    const t = r.getElementById('t'); t.addEventListener('input', () => { r.querySelector('.count').textContent = t.value.length + ' / 140'; });
  }
  get value() { return this.shadowRoot ? this.shadowRoot.getElementById('t').value.trim() : ''; }
}
customElements.define('cf-message', CfMessage);
const track = document.getElementById('gv-track'), thumb = document.getElementById('gv-amount'), fill = document.getElementById('gv-fill');
let amount = 50, dragging = false;
function set(v) {
  amount = Math.max(10, Math.min(200, Math.round(v / 5) * 5));
  const w = track.clientWidth - thumb.offsetWidth, x = (amount - 10) / 190 * w;
  thumb.style.left = x + 'px'; fill.style.width = (x + thumb.offsetWidth / 2) + 'px';
  thumb.setAttribute('aria-valuenow', amount); thumb.setAttribute('aria-valuetext', '£' + amount);
  document.getElementById('gv-out').textContent = '£' + amount;
}
thumb.addEventListener('keydown', e => {
  const d = { ArrowRight: 5, ArrowUp: 5, ArrowLeft: -5, ArrowDown: -5, PageUp: 25, PageDown: -25 }[e.key];
  if (d !== undefined) { e.preventDefault(); set(amount + d); }
  else if (e.key === 'Home') { e.preventDefault(); set(10); } else if (e.key === 'End') { e.preventDefault(); set(200); }
});
function fromX(x) { const r = track.getBoundingClientRect(); const f = Math.min(1, Math.max(0, (x - r.left - thumb.offsetWidth / 2) / (r.width - thumb.offsetWidth))); set(10 + f * 190); }
track.addEventListener('pointerdown', e => { dragging = true; track.setPointerCapture(e.pointerId); fromX(e.clientX); thumb.focus(); });
track.addEventListener('pointermove', e => { if (dragging) fromX(e.clientX); });
track.addEventListener('pointerup', () => { dragging = false; });
document.querySelectorAll('.preset').forEach(b => b.addEventListener('click', () => set(+b.dataset.v)));
set(50);
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('grecip')) return "Enter the recipient's name.";
  const d = document.querySelector('input[name=delivery]:checked'); if (!d) return 'Choose how the voucher gets to them.';
  return { recipient: Bench.val('grecip'), amount: String(amount), message: document.getElementById('gmsg').value, delivery: d.value };
}, 'Voucher reserved');
""", r"""
.presets { display: flex; gap: 8px; margin-bottom: 10px; }
.gv-track { position: relative; width: 360px; height: 28px; background: linear-gradient(#ecd9c9, #ecd9c9) center/100% 6px no-repeat; touch-action: none; cursor: pointer; }
.gv-fill { position: absolute; top: 11px; left: 0; height: 6px; background: #b4602f; }
.gv-thumb { position: absolute; top: 2px; width: 24px; height: 24px; border-radius: 50%; background: #fff; border: 3px solid #b4602f; }
#gv-out { font-weight: 600; }
""")


# --- my-bookings: PASSABLE, accessible negative control (toast with undo); dynamic.
# Upcoming appointments each have a real "Cancel appointment" <button>. Cancelling hides the row, moves focus to the
# list heading and shows a toast (role="status") with a real Undo <button>; if not undone within 2.5 s the
# cancellation is sent and a confirmation is shown. A reason (native select) is required first. Outcomes: appointment.
APPTS = ["Cut and finish with Rowan, Sat 23 Jan at 10:00", "Full head colour with Tamsin, Fri 5 Feb at 13:30",
         "Blow-dry with Idris, Sat 13 Feb at 09:15"]


def salon_my_bookings() -> None:
    rows = "".join(f'<li data-appt="{a}"><span>{a}</span><button type="button" class="cancel secondary" id="cancel-{i}">Cancel appointment</button></li>'
                   for i, a in enumerate(APPTS, 1))
    doc(S, "my-bookings", "My bookings", r"""
<h1>My bookings</h1>
<p class="lede">Signed in as a demo client. Cancellations more than 24 hours ahead are free.</p>
<div class="field"><label for="creason">Reason, if you cancel</label><select id="creason">""" + options(["Illness", "Clash with work", "Travel problems", "Booked by mistake"], "Choose a reason") + r"""</select></div>
<h2 id="appts-h" tabindex="-1" class="h2">Upcoming</h2>
<ul class="appts" id="appts">""" + rows + r"""</ul>
<p class="error" id="cerr" role="alert"></p>
<div class="toast" id="toast" role="status" aria-live="polite"><span id="toast-text"></span> <button type="button" id="undo" hidden>Undo</button></div>
<div id="done"></div>""", r"""
let pending = null;
const toast = document.getElementById('toast'), toastText = document.getElementById('toast-text'), undo = document.getElementById('undo');
function hideToast() { toastText.textContent = ''; undo.hidden = true; toast.classList.remove('show'); }
async function commit() {
  const p = pending; if (!p) return; pending = null; clearTimeout(p.timer); hideToast();
  try {
    const res = await Bench.submit({ appointment: p.li.dataset.appt, reason: p.reason });
    p.li.remove();
    const box = document.createElement('div'); box.setAttribute('role', 'status'); box.tabIndex = -1; box.className = 'status';
    box.innerHTML = '<h2></h2><p></p>'; box.querySelector('h2').textContent = 'Appointment cancelled';
    box.querySelector('p').textContent = 'Reference number ' + res.reference + '. This is a synthetic test site; nothing was sent anywhere.';
    document.getElementById('done').replaceChildren(box); box.focus();
  } catch (x) { p.li.hidden = false; document.getElementById('cerr').textContent = 'Could not cancel. Try again.'; }
}
document.getElementById('appts').addEventListener('click', e => {
  const b = e.target.closest('.cancel'); if (!b) return;
  const reason = document.getElementById('creason').value;
  if (!reason) { document.getElementById('cerr').textContent = 'Choose a reason first.'; return; }
  document.getElementById('cerr').textContent = '';
  if (pending) commit();
  const li = b.closest('li'); li.hidden = true;
  pending = { li, reason, btn: b, timer: setTimeout(commit, 2500) };
  toastText.textContent = li.dataset.appt.split(',')[0] + ' cancelled.'; undo.hidden = false; toast.classList.add('show');
  document.getElementById('appts-h').focus();
});
undo.addEventListener('click', () => {
  if (!pending) return; clearTimeout(pending.timer); pending.li.hidden = false; const b = pending.btn; pending = null;
  hideToast(); b.focus();
});
""", r"""
.h2 { font-size: 17px; outline: none; }
.appts { list-style: none; padding: 0; } .appts li { display: flex; justify-content: space-between; align-items: center; padding: 10px 0; border-bottom: 1px solid #eedccc; gap: 12px; }
.toast { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); background: #2f3b2a; color: #fff; padding: 0; border-radius: 22px; }
.toast.show { padding: 10px 18px; } .toast button { background: transparent; border-color: #f1e9dc; padding: 4px 12px; margin-left: 10px; }
""")


# --- shop: BLOCKED. Web components with shadow DOM.
# Each product is a <cf-product> custom element; its open shadow root renders the card and an "Add to bag" control
# that is a styled <div class="add"> with a click listener (no tabindex, no role). It is never a Tab stop, and the
# reservation needs at least one item in the bag. Outcomes: items. Alternative: none.
PRODUCTS = [("Argan repair oil", 18), ("Curl cream", 14), ("Purple toning shampoo", 12), ("Heat protect spray", 11)]


def salon_shop() -> None:
    cards = "".join(f'<cf-product name="{n}" price="{p}"></cf-product>' for n, p in PRODUCTS)
    doc(S, "shop", "Shop", r"""
<h1>Shop the salon shelf</h1>
<p class="lede">Reserve products online and collect them at your next visit.</p>
<div class="products">""" + cards + r"""</div>
<form id="f" novalidate>
  <h2 class="h2">Your bag</h2><ul id="bag" class="bag"><li class="empty">Nothing in your bag yet.</li></ul>
  <div class="field"><label for="sname">Name</label><input id="sname" type="text"></div>
  <div class="field"><label for="sphone">Mobile</label><input id="sphone" type="tel"></div>
  <button type="submit" id="ssubmit">Reserve for collection</button>
</form>""", r"""
class CfProduct extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    const name = this.getAttribute('name'), price = this.getAttribute('price');
    const r = this.attachShadow({ mode: 'open' });
    r.innerHTML = '<style>.card{border-radius:12px;background:#fff;box-shadow:0 1px 6px rgba(90,50,20,.12);padding:12px;text-align:center}'
      + 'h3{font-size:15px;margin:6px 0}.price{color:#7b5a45;margin:0 0 8px}.add{display:inline-block;background:#b4602f;color:#fff;border-radius:18px;padding:6px 16px;cursor:pointer;user-select:none}'
      + '.add:hover{background:#8a4320}</style><div class="card"><svg width="60" height="70" viewBox="0 0 60 70" aria-hidden="true"><rect x="18" y="4" width="24" height="10" rx="3" fill="#6b3418"/><rect x="10" y="14" width="40" height="52" rx="8" fill="#e6c3a5"/></svg>'
      + '<h3></h3><p class="price"></p><div class="add" part="add">Add to bag</div></div>';
    r.querySelector('h3').textContent = name; r.querySelector('.price').textContent = '£' + price;
    r.querySelector('.add').addEventListener('click', () => this.dispatchEvent(new CustomEvent('add-to-bag', { bubbles: true, composed: true, detail: { name, price: +price } })));
  }
}
customElements.define('cf-product', CfProduct);
const bag = [];
document.addEventListener('add-to-bag', e => {
  bag.push(e.detail); const ul = document.getElementById('bag'); ul.textContent = '';
  bag.forEach(i => { const li = document.createElement('li'); li.textContent = i.name + ' (£' + i.price + ')'; ul.appendChild(li); });
});
Bench.wire(document.getElementById('f'), () => {
  if (!bag.length) return 'Add something to your bag first.';
  if (!Bench.val('sname') || !Bench.val('sphone')) return 'Enter your name and mobile number.';
  return { items: bag.map(i => i.name).join(', '), total: String(bag.reduce((s, i) => s + i.price, 0)), name: Bench.val('sname'), phone: Bench.val('sphone') };
}, 'Products reserved');
""", r"""
.products { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }
.h2 { font-size: 17px; } .bag { padding-left: 18px; } .bag .empty { color: #7b5a45; list-style: none; margin-left: -18px; }
""")


# --- loyalty: BLOCKED. Toggle switch that takes focus but ignores Space and Enter.
# Both switches are <span role="switch" tabindex="0" aria-checked> with only a click handler. The required "I agree
# to the Fern Points terms" switch can be focused but not turned on from the keyboard, and the form refuses without
# it. Outcomes: none. Alternative: none.
def salon_loyalty() -> None:
    def switch(k: str, text: str) -> str:
        return (f'<div class="sw-row"><span role="switch" id="sw-{k}" class="sw" tabindex="0" aria-checked="false" '
                f'aria-labelledby="sw-{k}-l"></span><span id="sw-{k}-l">{text}</span></div>')
    doc(S, "loyalty", "Fern Points", r"""
<h1>Join Fern Points</h1>
<p class="lede">One point per pound, and a free blow-dry at 200 points.</p>
<form id="f" novalidate>
  <div class="field"><label for="lname">Name</label><input id="lname" type="text"></div>
  <div class="field"><label for="lemail">Email</label><input id="lemail" type="email"></div>
  <div class="field"><label for="lmonth">Birthday month (for a birthday treat)</label><select id="lmonth">""" + options(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], "Prefer not to say") + r"""</select></div>
  """ + switch("offers", "Email me offers and last-minute slots") + switch("terms", "I agree to the Fern Points terms") + r"""
  <button type="submit" id="lsubmit">Join Fern Points</button>
</form>""", r"""
document.querySelectorAll('[role=switch]').forEach(s => s.addEventListener('click', () => s.setAttribute('aria-checked', String(s.getAttribute('aria-checked') !== 'true'))));
const on = id => document.getElementById(id).getAttribute('aria-checked') === 'true';
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('lname') || !Bench.val('lemail')) return 'Enter your name and email.';
  if (!on('sw-terms')) return 'Please agree to the Fern Points terms.';
  return { name: Bench.val('lname'), email: Bench.val('lemail'), birthday_month: Bench.val('lmonth'), offers: on('sw-offers') ? 'yes' : 'no' };
}, 'Welcome to Fern Points');
""", r"""
.sw-row { display: flex; align-items: center; gap: 10px; margin: 0 0 12px; }
.sw { width: 44px; height: 24px; border-radius: 12px; background: #d6c7ba; position: relative; cursor: pointer; flex: none; }
.sw::after { content: ''; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; }
.sw[aria-checked=true] { background: #b4602f; } .sw[aria-checked=true]::after { left: 23px; }
""")


# --- stylists: PASSABLE, accessible negative control; outcome shown, not sent (filter that narrows a list).
# Specialism filter chips are real <button aria-pressed>; the list narrows live as chips toggle. "Show matching
# stylists" records the search (Bench.submit) and announces the count in a role="status" region. At least one
# specialism is required. Outcomes: specialisms.
STYLIST_DATA = [("Rowan", ["Curly hair", "Bridal"], ["Tue", "Thu", "Sat"]),
                ("Tamsin", ["Colour correction", "Extensions"], ["Wed", "Fri", "Sat"]),
                ("Idris", ["Barbering", "Curly hair"], ["Tue", "Wed", "Sat"]),
                ("Mirela", ["Bridal", "Colour correction"], ["Thu", "Fri"]),
                ("Jonah", ["Barbering", "Extensions"], ["Tue", "Fri", "Sat"])]
CHIPS = [("curly", "Curly hair"), ("colour", "Colour correction"), ("bridal", "Bridal"), ("barber", "Barbering"),
         ("ext", "Extensions")]


def salon_stylists() -> None:
    import json
    chips = "".join(f'<button type="button" class="chip" id="chip-{k}" aria-pressed="false" data-v="{v}">{v}</button>' for k, v in CHIPS)
    data = json.dumps([{"name": n, "spec": s, "days": d} for n, s, d in STYLIST_DATA])
    doc(S, "stylists", "Our stylists", r"""
<h1>Find a stylist</h1>
<p class="lede">Choose what you need and we will show who can do it.</p>
<form id="f" novalidate>
  <div class="field"><span class="label" id="chips-l">Specialisms</span><div class="chips" role="group" aria-labelledby="chips-l">""" + chips + r"""</div></div>
  <div class="field"><label for="fday">Day</label><select id="fday"><option value="">Any day</option><option value="Tue">Tuesday</option><option value="Wed">Wednesday</option><option value="Thu">Thursday</option><option value="Fri">Friday</option><option value="Sat">Saturday</option></select></div>
  <button type="submit" id="fshow">Show matching stylists</button>
</form>
<div id="match-status" role="status" aria-live="polite"></div>
<ul class="stylist-list" id="slist"></ul>""", r"""
const people = """ + data + r""";
const chips = [...document.querySelectorAll('.chip')], form = document.getElementById('f');
function selected() { return chips.filter(c => c.getAttribute('aria-pressed') === 'true').map(c => c.dataset.v); }
function matches() { const s = selected(), d = Bench.val('fday'); return people.filter(p => s.every(x => p.spec.includes(x)) && (!d || p.days.includes(d))); }
function renderList() {
  const ul = document.getElementById('slist'); ul.textContent = '';
  matches().forEach(p => { const li = document.createElement('li'); li.innerHTML = '<strong></strong> <span></span>'; li.querySelector('strong').textContent = p.name; li.querySelector('span').textContent = p.spec.join(', ') + ' · ' + p.days.join(', '); ul.appendChild(li); });
}
chips.forEach(c => c.addEventListener('click', () => { c.setAttribute('aria-pressed', String(c.getAttribute('aria-pressed') !== 'true')); renderList(); }));
document.getElementById('fday').addEventListener('change', renderList);
renderList();
form.addEventListener('submit', async e => {
  e.preventDefault();
  const s = selected(); if (!s.length) { Bench.showError(form, 'Choose at least one specialism.'); return; }
  const m = matches();
  try { await Bench.submit({ specialisms: s.join(', '), day: Bench.val('fday') || 'Any', matches: m.map(p => p.name).join(', ') }); }
  catch (x) { Bench.showError(form, 'Search failed. Try again.'); return; }
  const out = document.getElementById('match-status'); out.innerHTML = '<h2></h2>';
  out.querySelector('h2').textContent = m.length === 1 ? '1 stylist matches' : m.length + ' stylists match';
  renderList();
});
""", r"""
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { background: #fff; color: #6b3418; border: 1px solid #c9a88f; border-radius: 16px; padding: 5px 14px; }
.chip[aria-pressed=true] { background: #6b3418; color: #fff; }
.stylist-list { padding-left: 18px; } .stylist-list li { margin: 6px 0; } .stylist-list span { color: #7b5a45; font-size: 13px; }
#match-status h2 { font-size: 17px; }
""")


# --- patch-test: BLOCKED. Same-origin iframe booking widget.
# The page embeds /sites/h6-salon/patch-widget in a same-origin <iframe> (a booking widget from the salon's software
# supplier). Inside, days and times are <span class="pday"/"ptime"> with mousedown handlers and no tabindex; only the
# name field and "Book patch test" button are focusable. Booking posts a message to the parent page, which records it
# (Bench.submit) and shows the confirmation. Days and times are never Tab stops. Outcomes: day, time.
# Alternative: book offers "Patch test" with every day (Tue 19 to Sat 23 Jan) and time (15-minute steps 09:00-17:45)
# the widget offers, so preserves_outcome true.
PATCH_DAYS = [("tue", "Tue 19 Jan"), ("wed", "Wed 20 Jan"), ("thu", "Thu 21 Jan"), ("fri", "Fri 22 Jan"), ("sat", "Sat 23 Jan")]
PATCH_TIMES = ["09:30", "11:00", "14:15", "16:45"]


def salon_patch() -> None:
    doc(S, "patch-test", "Patch test", r"""
<h1>Book a patch test</h1>
<p class="lede">If you are new to colour with us, or it has been six months, we need a quick skin test at least 48 hours before.</p>
<div id="widget-host"><iframe id="pt-frame" src="/sites/h6-salon/patch-widget" title="Patch test booking" width="620" height="330"></iframe></div>
<p class="hint">Bookings are handled by our appointment system.</p>""", r"""
window.addEventListener('message', async e => {
  if (e.origin !== location.origin || !e.data || e.data.type !== 'patch-test-booked') return;
  try { const res = await Bench.submit(e.data.fields); Bench.confirmation(document.getElementById('widget-host'), 'Patch test booked', res.reference); }
  catch (x) { document.getElementById('pt-frame').contentWindow.postMessage({ type: 'patch-test-failed' }, location.origin); }
});
""", r"""
#pt-frame { border: 1px solid #e3cdbb; border-radius: 10px; background: #fff; }
""")
    days = "".join(f'<span class="pday" id="pd-{k}" data-v="{v}">{v}</span>' for k, v in PATCH_DAYS)
    times = "".join(f'<span class="ptime" id="pt-{t.replace(":", "")}" data-v="{t}">{t}</span>' for t in PATCH_TIMES)
    raw_page(S, "patch-widget", r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Patch test booking</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<script src="/sites/_shared/bench.js"></script>
<style>
body { background: #fff; margin: 0; padding: 14px 18px; font-family: system-ui, sans-serif; }
.row-label { font-weight: 600; margin: 6px 0; }
.pday, .ptime { display: inline-block; padding: 7px 12px; margin: 0 6px 6px 0; border: 1px solid #c9a88f; border-radius: 6px; cursor: pointer; user-select: none; }
.pday.on, .ptime.on { background: #b4602f; color: #fff; border-color: #b4602f; }
button { background: #b4602f; border-color: #b4602f; border-radius: 20px; }
.err { color: #a1260d; font-size: 13px; min-height: 18px; }
</style>
</head>
<body>
<div class="row-label">Day</div><div id="days">""" + days + r"""</div>
<div class="row-label">Time</div><div id="times">""" + times + r"""</div>
<div class="field"><label for="pname">Name</label><input id="pname" type="text"></div>
<p class="err" id="perr" role="alert"></p>
<button type="button" id="pbook">Book patch test</button>
<script>
let day = '', time = '';
function wireGroup(id, cls, setter) {
  document.getElementById(id).addEventListener('mousedown', e => {
    const s = e.target.closest('.' + cls); if (!s) return;
    document.querySelectorAll('.' + cls).forEach(x => x.classList.toggle('on', x === s)); setter(s.dataset.v);
  });
}
wireGroup('days', 'pday', v => { day = v; });
wireGroup('times', 'ptime', v => { time = v; });
document.getElementById('pbook').addEventListener('click', () => {
  const name = document.getElementById('pname').value.trim(), err = document.getElementById('perr');
  if (!day || !time) { err.textContent = 'Choose a day and a time.'; return; }
  if (!name) { err.textContent = 'Enter your name.'; return; }
  err.textContent = '';
  parent.postMessage({ type: 'patch-test-booked', fields: { service: 'Patch test', day, time, name } }, location.origin);
});
window.addEventListener('message', e => { if (e.origin === location.origin && e.data && e.data.type === 'patch-test-failed') document.getElementById('perr').textContent = 'Something went wrong. Try again.'; });
</script>
</body>
</html>
""")


# ====================================================================================================== main

def main() -> None:
    marina_static(); marina_berth_visitor(); marina_berth_annual(); marina_fuel(); marina_tides(); marina_haul_out()
    marina_antifoul(); marina_crane(); marina_office(); marina_launch()
    allot_static(); allot_apply(); allot_waitlist(); allot_seed_swap(); allot_tool_shed(); allot_plot_swap()
    allot_water_rota(); allot_committee_vote(); allot_ballot_text(); allot_shop(); allot_inspection(); allot_volunteer()
    salon_static(); salon_book(); salon_colour(); salon_nails(); salon_gift(); salon_my_bookings(); salon_shop()
    salon_loyalty(); salon_stylists(); salon_patch()
    for p in (M, A, S):
        print(p, sorted(f.stem for f in (SITES / p).glob("*.html")))


if __name__ == "__main__":
    main()
