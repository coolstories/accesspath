"""Generate the Phase 6 regression fixtures (benchmark/sites/t6-fixtures/), one or more structurally different pages for
each detection weakness D1-D12 found in Phase 6's root-cause matrix (accesspath-phase6-plan.md §2.1), each with a passable
twin where the class has one. Test-only pages: their labels are proven by backend/tests/test_t6_fixtures_oracle.py, the
engine's verdicts are asserted by backend/tests/test_phase6_detection.py. Synthetic data only; nothing leaves the local
benchmark server.

Run:  python benchmark/tools/t6_fixtures.py   (rewrites every page; the output is committed)
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "sites" / "t6-fixtures"

BASE_CSS = """.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
:focus-visible{outline:3px solid #f80;outline-offset:2px}"""


def page(title: str, body: str, script: str, css: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<style>{BASE_CSS}
{css.strip()}</style></head>
<body><main id="main"><h1>{title}</h1>
{body.strip()}
</main>
<script src="/sites/_shared/bench.js"></script>
<script>
'use strict';
{script.strip()}
</script></body></html>
"""


PAGES: dict[str, str] = {}

# ---------------------------------------------------------------- D1 multi-select item: highlight vs selection
# An option of a multi-select list that the arrow keys move onto (the page changes) but that only a click selects. The
# keyboard user's "already produced its effect" shortcut must read the option's exposed state, not the page change.

for name, space in (("d1-toppings-click", False), ("d1-toppings-space", True)):
    PAGES[name] = page("Build your pizza", """
<form id="f">
 <p id="tl"><b>Extra toppings</b> (choose any)</p>
 <ul role="listbox" id="lb" aria-labelledby="tl" aria-multiselectable="true" class="opts">
  <li role="option" tabindex="0" aria-selected="false">Mushrooms</li>
  <li role="option" tabindex="-1" aria-selected="false">Olives</li>
  <li role="option" tabindex="-1" aria-selected="false">Peppers</li>
 </ul>
 <button type="submit">Add to order</button>
</form>""", f"""
const SPACE_TOGGLES = {str(space).lower()};
const opts = [...document.querySelectorAll('#lb [role=option]')];
function toggle(o) {{ o.setAttribute('aria-selected', o.getAttribute('aria-selected') === 'true' ? 'false' : 'true'); }}
function focusOpt(i) {{ opts.forEach((o, j) => o.tabIndex = j === i ? 0 : -1); opts[i].focus(); }}
opts.forEach((o, i) => o.addEventListener('click', () => {{ toggle(o); focusOpt(i); }}));
document.getElementById('lb').addEventListener('keydown', e => {{
  const i = opts.indexOf(document.activeElement); if (i < 0) return;
  if (e.key === 'ArrowDown') {{ e.preventDefault(); focusOpt(Math.min(i + 1, opts.length - 1)); }}
  else if (e.key === 'ArrowUp') {{ e.preventDefault(); focusOpt(Math.max(i - 1, 0)); }}
  else if (e.key === ' ') {{ e.preventDefault(); if (SPACE_TOGGLES) toggle(opts[i]); }}
}});
Bench.wire(document.getElementById('f'), () => {{
  const s = opts.filter(o => o.getAttribute('aria-selected') === 'true').map(o => o.textContent);
  return s.length ? {{toppings: s.join(', ')}} : 'Choose at least one topping.';
}}, 'Your pizza was added');""", """
.opts{list-style:none;padding:0;width:16rem}.opts li{padding:6px 10px;border:1px solid #789;margin:2px 0;cursor:pointer}
.opts li[aria-selected=true]{background:#036;color:#fff}.opts li:focus{outline:3px solid #f80}""")

for name, keys in (("d1-seats-click", False), ("d1-seats-space", True)):
    PAGES[name] = page("Choose your seats", """
<form id="f">
 <table role="grid" aria-label="Seats" id="grid" class="seats">
  <tr role="row"><td role="gridcell" tabindex="0" aria-selected="false" aria-label="Seat A1">A1</td><td role="gridcell" tabindex="-1" aria-selected="false" aria-label="Seat A2">A2</td><td role="gridcell" tabindex="-1" aria-selected="false" aria-label="Seat A3">A3</td></tr>
  <tr role="row"><td role="gridcell" tabindex="-1" aria-selected="false" aria-label="Seat B1">B1</td><td role="gridcell" tabindex="-1" aria-selected="false" aria-label="Seat B2">B2</td><td role="gridcell" tabindex="-1" aria-selected="false" aria-label="Seat B3">B3</td></tr>
 </table>
 <button type="submit">Reserve seats</button>
</form>""", f"""
const KEYS_SELECT = {str(keys).lower()};
const rows = [...document.querySelectorAll('#grid tr')].map(r => [...r.querySelectorAll('[role=gridcell]')]);
const cells = rows.flat();
function toggle(c) {{ c.setAttribute('aria-selected', c.getAttribute('aria-selected') === 'true' ? 'false' : 'true'); }}
function focusCell(c) {{ cells.forEach(x => x.tabIndex = x === c ? 0 : -1); c.focus(); }}
cells.forEach(c => c.addEventListener('click', () => {{ toggle(c); focusCell(c); }}));
document.getElementById('grid').addEventListener('keydown', e => {{
  const c = document.activeElement; const r = rows.findIndex(row => row.includes(c)); if (r < 0) return;
  const k = rows[r].indexOf(c);
  const move = {{ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0]}}[e.key];
  if (move) {{
    e.preventDefault();
    const nr = Math.max(0, Math.min(rows.length - 1, r + move[0])), nk = Math.max(0, Math.min(rows[nr].length - 1, k + move[1]));
    focusCell(rows[nr][nk]);
  }} else if (e.key === ' ' || e.key === 'Enter') {{ e.preventDefault(); if (KEYS_SELECT) toggle(c); }}
}});
Bench.wire(document.getElementById('f'), () => {{
  const s = cells.filter(c => c.getAttribute('aria-selected') === 'true').map(c => c.textContent);
  return s.length ? {{seats: s.join(', ')}} : 'Choose at least one seat.';
}}, 'Your seats are reserved');""", """
.seats td{width:3rem;height:2.4rem;text-align:center;border:1px solid #789;cursor:pointer}
.seats td[aria-selected=true]{background:#036;color:#fff}.seats td:focus{outline:3px solid #f80}""")

# ---------------------------------------------------------------- D2 single choice: container text vs option state
# A list whose own text holds every option's text. Whether the keyboard user chose an option must come from the option's
# exposed state, never from the list's text. Two focus models: roving focus on the options, aria-activedescendant.

for name, keys in (("d2-slots-click", False), ("d2-slots-enter", True)):
    PAGES[name] = page("Book a delivery slot", """
<form id="f">
 <p id="sl"><b>Delivery slot</b></p>
 <ul role="listbox" id="lb" aria-labelledby="sl" class="opts">
  <li role="option" tabindex="0" aria-selected="false">Morning</li>
  <li role="option" tabindex="-1" aria-selected="false">Afternoon</li>
  <li role="option" tabindex="-1" aria-selected="false">Evening</li>
 </ul>
 <button type="submit">Book delivery</button>
</form>""", f"""
const KEYS_SELECT = {str(keys).lower()};
const opts = [...document.querySelectorAll('#lb [role=option]')];
function pick(o) {{ opts.forEach(x => x.setAttribute('aria-selected', x === o ? 'true' : 'false')); }}
function focusOpt(i) {{ opts.forEach((o, j) => o.tabIndex = j === i ? 0 : -1); opts[i].focus(); }}
opts.forEach((o, i) => o.addEventListener('click', () => {{ pick(o); focusOpt(i); }}));
document.getElementById('lb').addEventListener('keydown', e => {{
  const i = opts.indexOf(document.activeElement); if (i < 0) return;
  if (e.key === 'ArrowDown') {{ e.preventDefault(); focusOpt(Math.min(i + 1, opts.length - 1)); }}
  else if (e.key === 'ArrowUp') {{ e.preventDefault(); focusOpt(Math.max(i - 1, 0)); }}
  else if (e.key === 'Enter' || e.key === ' ') {{ e.preventDefault(); if (KEYS_SELECT) pick(opts[i]); }}
}});
Bench.wire(document.getElementById('f'), () => {{
  const s = opts.find(o => o.getAttribute('aria-selected') === 'true');
  return s ? {{slot: s.textContent}} : 'Choose a delivery slot.';
}}, 'Your delivery is booked');""", """
.opts{list-style:none;padding:0;width:16rem}.opts li{padding:6px 10px;border:1px solid #789;margin:2px 0;cursor:pointer}
.opts li[aria-selected=true]{background:#036;color:#fff}.opts li:focus{outline:3px solid #f80}""")

for name, keys in (("d2-sizes-click", False), ("d2-sizes-enter", True)):
    PAGES[name] = page("Order a team shirt", """
<form id="f">
 <p id="zl"><b>Shirt size</b></p>
 <div role="listbox" id="lb" tabindex="0" aria-labelledby="zl" aria-activedescendant="" class="opts">
  <div role="option" id="sz-s" aria-selected="false">Small</div>
  <div role="option" id="sz-m" aria-selected="false">Medium</div>
  <div role="option" id="sz-l" aria-selected="false">Large</div>
 </div>
 <button type="submit">Add shirt</button>
</form>""", f"""
const KEYS_SELECT = {str(keys).lower()};
const lb = document.getElementById('lb');
const opts = [...lb.querySelectorAll('[role=option]')];
let active = -1;
function pick(o) {{ opts.forEach(x => x.setAttribute('aria-selected', x === o ? 'true' : 'false')); }}
function setActive(i) {{ active = i; opts.forEach((o, j) => o.classList.toggle('active', j === i)); lb.setAttribute('aria-activedescendant', opts[i].id); }}
opts.forEach((o, i) => o.addEventListener('click', () => {{ pick(o); setActive(i); }}));
lb.addEventListener('keydown', e => {{
  if (e.key === 'ArrowDown') {{ e.preventDefault(); setActive(Math.min(active + 1, opts.length - 1)); }}
  else if (e.key === 'ArrowUp') {{ e.preventDefault(); setActive(Math.max(active - 1, 0)); }}
  else if ((e.key === 'Enter' || e.key === ' ') && active >= 0) {{ e.preventDefault(); if (KEYS_SELECT) pick(opts[active]); }}
}});
Bench.wire(document.getElementById('f'), () => {{
  const s = opts.find(o => o.getAttribute('aria-selected') === 'true');
  return s ? {{size: s.textContent}} : 'Choose a shirt size.';
}}, 'Your shirt was added');""", """
.opts{width:16rem;border:1px solid #789}.opts [role=option]{padding:6px 10px;cursor:pointer}
.opts .active{outline:2px dashed #f80}.opts [aria-selected=true]{background:#036;color:#fff}""")

# ---------------------------------------------------------------- D3 radio groups laid out either way
# A horizontal group that clamps at its ends (no wrapping) and starts in the middle, with the wanted option behind the
# start; a vertical group that wraps. Both keyboard-operable. Their blocked twin: radios whose arrow keys do nothing.

RADIO_JS = """
const group = document.getElementById('rg');
const radios = [...group.querySelectorAll('[role=radio]')];
const NEXT = __NEXT__, PREV = __PREV__, WRAP = __WRAP__, ARROWS = __ARROWS__;
function check(r) { radios.forEach(x => { x.setAttribute('aria-checked', x === r ? 'true' : 'false'); x.tabIndex = x === r ? 0 : -1; }); }
radios.forEach(r => r.addEventListener('click', () => { check(r); r.focus(); }));
group.addEventListener('keydown', e => {
  const i = radios.indexOf(document.activeElement); if (i < 0) return;
  let j = null;
  if (NEXT.includes(e.key)) j = i + 1; else if (PREV.includes(e.key)) j = i - 1;
  else if (e.key === ' ') { e.preventDefault(); if (ARROWS) check(radios[i]); return; }
  if (j === null) return;
  e.preventDefault();
  if (!ARROWS) return;
  if (WRAP) j = (j + radios.length) % radios.length; else j = Math.max(0, Math.min(radios.length - 1, j));
  check(radios[j]); radios[j].focus();
});
Bench.wire(document.getElementById('f'), () => {
  const r = radios.find(x => x.getAttribute('aria-checked') === 'true');
  return r ? {__FIELD__: r.textContent.trim()} : 'Choose an option.';
}, 'Saved');"""

RADIO_CSS = """.rg{display:flex;gap:8px}.rg.v{flex-direction:column;width:14rem}
.rg [role=radio]{border:2px solid #789;padding:8px 12px;cursor:pointer}.rg [role=radio][aria-checked=true]{border-color:#036;background:#def}"""


def radio_js(nxt: str, prv: str, wrap: bool, arrows: bool, field: str) -> str:
    return (RADIO_JS.replace("__NEXT__", nxt).replace("__PREV__", prv).replace("__WRAP__", str(wrap).lower())
            .replace("__ARROWS__", str(arrows).lower()).replace("__FIELD__", field))


PAGES["d3-frequency-horizontal"] = page("Start a veg box subscription", """
<form id="f">
 <p id="fl"><b>Delivery frequency</b></p>
 <div role="radiogroup" id="rg" aria-labelledby="fl" class="rg">
  <div role="radio" tabindex="-1" aria-checked="false">Weekly</div>
  <div role="radio" tabindex="0" aria-checked="true">Fortnightly</div>
  <div role="radio" tabindex="-1" aria-checked="false">Monthly</div>
 </div>
 <button type="submit">Start subscription</button>
</form>""", radio_js("['ArrowRight']", "['ArrowLeft']", False, True, "frequency"), RADIO_CSS)

PAGES["d3-contact-vertical"] = page("Update contact preferences", """
<form id="f">
 <p id="cl"><b>How should we contact you?</b></p>
 <div role="radiogroup" id="rg" aria-labelledby="cl" class="rg v">
  <div role="radio" tabindex="-1" aria-checked="false">Email</div>
  <div role="radio" tabindex="0" aria-checked="true">Phone</div>
  <div role="radio" tabindex="-1" aria-checked="false">Post</div>
  <div role="radio" tabindex="-1" aria-checked="false">Text message</div>
 </div>
 <button type="submit">Save preferences</button>
</form>""", radio_js("['ArrowDown']", "['ArrowUp']", True, True, "contact"), RADIO_CSS)

PAGES["d3-branch-dead"] = page("Choose a collection branch", """
<form id="f">
 <p id="bl"><b>Preferred branch</b></p>
 <div role="radiogroup" id="rg" aria-labelledby="bl" class="rg v">
  <div role="radio" tabindex="0" aria-checked="false">Market Square</div>
  <div role="radio" tabindex="-1" aria-checked="false">Hill Street</div>
  <div role="radio" tabindex="-1" aria-checked="false">Riverside</div>
 </div>
 <button type="submit">Save branch</button>
</form>""", radio_js("['ArrowDown','ArrowRight']", "['ArrowUp','ArrowLeft']", True, False, "branch"), RADIO_CSS)

# ---------------------------------------------------------------- D4 input masks
# Fields that reformat what is typed. Two mask implementations: rewriting the value on input, and inserting the
# separators from a keydown handler.

PAGES["d4-phone-mask"] = page("Update your mobile number", """
<form id="f">
 <div class="field"><label for="nm">Full name</label><input id="nm" autocomplete="off"></div>
 <div class="field"><label for="mob">Mobile number</label><input id="mob" inputmode="tel" autocomplete="off" placeholder="555-000-0000"></div>
 <button type="submit">Save contact</button>
</form>""", """
const mob = document.getElementById('mob');
mob.addEventListener('input', () => {
  const d = mob.value.replace(/\\D/g, '').slice(0, 10);
  mob.value = [d.slice(0, 3), d.slice(3, 6), d.slice(6)].filter(Boolean).join('-');
});
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('nm')) return 'Enter your name.';
  if (!/^\\d{3}-\\d{3}-\\d{4}$/.test(mob.value)) return 'Enter a 10 digit mobile number.';
  return {name: Bench.val('nm'), mobile: mob.value};
}, 'Your number was saved');""")

PAGES["d4-voucher-expiry"] = page("Redeem a gift voucher", """
<form id="f">
 <div class="field"><label for="code">Voucher code</label><input id="code" autocomplete="off" placeholder="XXXX XXXX XXXX"></div>
 <div class="field"><label for="exp">Valid until (MM / YY)</label><input id="exp" inputmode="numeric" autocomplete="off"></div>
 <button type="submit">Redeem voucher</button>
</form>""", """
function masked(el, groups, sep, allowed) {
  el.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.key.length !== 1) return;
    e.preventDefault();
    if (!allowed.test(e.key)) return;
    const d = (el.value.replace(/[^0-9A-Z]/g, '') + e.key.toUpperCase()).slice(0, groups.reduce((a, b) => a + b, 0));
    const out = []; let k = 0;
    for (const g of groups) { if (k >= d.length) break; out.push(d.slice(k, k + g)); k += g; }
    el.value = out.join(sep);
    el.dispatchEvent(new Event('input', {bubbles: true}));
  });
}
masked(document.getElementById('code'), [4, 4, 4], ' ', /[0-9a-z]/i);
masked(document.getElementById('exp'), [2, 2], ' / ', /\\d/);
Bench.wire(document.getElementById('f'), () => {
  const c = Bench.val('code'), x = Bench.val('exp');
  if (!/^([0-9A-Z]{4} ){2}[0-9A-Z]{4}$/.test(c)) return 'Enter the 12 character voucher code.';
  if (!/^\\d{2} \\/ \\d{2}$/.test(x)) return 'Enter the date it is valid until.';
  return {code: c, until: x};
}, 'Your voucher was redeemed');""")

# ---------------------------------------------------------------- D5 file upload
# The pointer user's click opens a file chooser (the session supplies a synthetic file). Blocked: a drop zone that opens
# a hidden input, and a label for a display:none input. Passable: a visible input, and a visually hidden (focusable) one.

UPLOAD_JS = """
const file = document.getElementById('file');
const att = document.getElementById('att');
file.addEventListener('change', () => { att.textContent = file.files.length ? 'Attached: ' + file.files[0].name : ''; });
__EXTRA__
Bench.wire(document.getElementById('f'), () => file.files.length ? {file: file.files[0].name} : 'Attach a file first.', '__MSG__');"""

PAGES["d5-dropzone"] = page("Report a damaged parcel", """
<form id="f">
 <p><b>Photo of the damage</b></p>
 <div class="zone" id="zone">Drop photos here or browse your files</div>
 <input type="file" id="file" accept="image/*" hidden>
 <p id="att" aria-live="polite"></p>
 <button type="submit">Send claim</button>
</form>""", UPLOAD_JS.replace("__EXTRA__", "document.getElementById('zone').addEventListener('click', () => file.click());")
    .replace("__MSG__", "Your claim was sent"),
    ".zone{border:2px dashed #789;padding:24px;width:20rem;text-align:center;cursor:pointer}")

PAGES["d5-file-input"] = page("Report a damaged parcel", """
<form id="f">
 <div class="field"><label for="file">Photo of the damage</label><input type="file" id="file" accept="image/*"></div>
 <p id="att" aria-live="polite"></p>
 <button type="submit">Send claim</button>
</form>""", UPLOAD_JS.replace("__EXTRA__", "").replace("__MSG__", "Your claim was sent"))

PAGES["d5-label-hidden"] = page("Upload an academic transcript", """
<form id="f">
 <input type="file" id="file" accept=".pdf" style="display:none">
 <label for="file" class="btn">Upload transcript</label>
 <p id="att" aria-live="polite"></p>
 <button type="submit">Submit transcript</button>
</form>""", UPLOAD_JS.replace("__EXTRA__", "").replace("__MSG__", "Your transcript was received"),
    ".btn{display:inline-block;background:#036;color:#fff;padding:8px 14px;border-radius:4px;cursor:pointer}")

PAGES["d5-label-sronly"] = page("Upload an academic transcript", """
<form id="f">
 <span class="up"><input type="file" id="file" accept=".pdf" class="sr-only"><label for="file" class="btn">Upload transcript</label></span>
 <p id="att" aria-live="polite"></p>
 <button type="submit">Submit transcript</button>
</form>""", UPLOAD_JS.replace("__EXTRA__", "").replace("__MSG__", "Your transcript was received"),
    ".btn{display:inline-block;background:#036;color:#fff;padding:8px 14px;border-radius:4px;cursor:pointer}"
    ".up:focus-within .btn{outline:3px solid #f80;outline-offset:2px}")

# ---------------------------------------------------------------- D6 native select inside something Escape closes
# A modal <dialog> (closes on Escape) and a popover (light dismiss on Escape). Both keyboard-operable.

PAGES["d6-dialog-select"] = page("Book train tickets", """
<form id="f">
 <p>Passengers: <span id="plist">none yet</span></p>
 <button type="button" id="add">Add passenger</button>
 <input type="hidden" id="ticket" name="ticket">
 <button type="submit">Save booking</button>
</form>
<dialog id="dlg" aria-labelledby="dh">
 <h2 id="dh">New passenger</h2>
 <div class="field"><label for="tt">Ticket type</label>
  <select id="tt"><option value="">Choose</option><option>Adult</option><option>Child</option><option>Senior</option></select></div>
 <button type="button" id="savep">Save passenger</button>
</dialog>""", """
const dlg = document.getElementById('dlg');
document.getElementById('add').addEventListener('click', () => { dlg.showModal(); document.getElementById('tt').focus(); });
document.getElementById('savep').addEventListener('click', () => {
  const v = document.getElementById('tt').value; if (!v) return;
  document.getElementById('ticket').value = v; document.getElementById('plist').textContent = '1 ' + v;
  dlg.close(); document.getElementById('add').focus();
});
Bench.wire(document.getElementById('f'), () => Bench.val('ticket') ? {ticket: Bench.val('ticket')} : 'Add a passenger first.',
  'Your booking was saved');""")

PAGES["d6-popover-select"] = page("Choose a seat", """
<form id="f">
 <div class="field"><label for="nm">Passenger name</label><input id="nm" autocomplete="off"></div>
 <button type="button" popovertarget="more">More options</button>
 <div id="more" popover class="pop">
  <div class="field"><label for="seat">Seat preference</label>
   <select id="seat"><option>No preference</option><option>Window</option><option>Aisle</option></select></div>
  <button type="button" popovertarget="more" popovertargetaction="hide">Done</button>
 </div>
 <button type="submit">Book seat</button>
</form>""", """
Bench.wire(document.getElementById('f'), () => Bench.val('nm') ? {name: Bench.val('nm'), seat: Bench.val('seat')} : 'Enter the passenger name.',
  'Your seat is booked');""", ".pop{border:1px solid #789;padding:12px}")

# ---------------------------------------------------------------- D7 lookups the operator must explore for values
# Suggestions only appear once letters are typed; their values are not on the page beforehand.

PAGES["d7-street-lookup"] = page("Find your address", """
<form id="f">
 <div class="field"><label for="st">Street address</label><input id="st" autocomplete="off"></div>
 <ul id="sugg" class="sugg"></ul>
 <div class="field"><label for="notes">Delivery notes</label><input id="notes" autocomplete="off"></div>
 <button type="submit">Use this address</button>
</form>""", """
const ADDRS = ['12 Lantern Row', '3 Mill Lane', '40 Orchard Way', '7 Quarry Close'];
const st = document.getElementById('st'), ul = document.getElementById('sugg');
st.addEventListener('input', () => {
  const q = st.value.trim().toLowerCase(); ul.innerHTML = '';
  if (q.length < 2) return;
  for (const a of ADDRS.filter(a => a.toLowerCase().includes(q))) {
    const li = document.createElement('li'); li.textContent = a;
    li.addEventListener('click', () => { st.value = a; ul.innerHTML = ''; });
    ul.appendChild(li);
  }
});
Bench.wire(document.getElementById('f'), () => ADDRS.includes(st.value) ? {address: st.value} : 'Choose an address from the list.',
  'Address saved');""", ".sugg{list-style:none;padding:0;width:18rem}.sugg li{padding:4px 8px;border:1px solid #ccd;cursor:pointer}")

PAGES["d7-station-lookup"] = page("Plan a rail journey", """
<form id="f">
 <div class="field"><label for="from">From station</label>
  <input id="from" role="combobox" aria-expanded="false" aria-controls="lst" aria-autocomplete="list" autocomplete="off"></div>
 <div role="listbox" id="lst" aria-label="Stations" hidden></div>
 <button type="submit">Find trains</button>
</form>""", """
const STATIONS = ['Stanton Road', 'Arbour Hill', 'Wexley Junction'];
const inp = document.getElementById('from'), lst = document.getElementById('lst');
inp.addEventListener('input', () => {
  const q = inp.value.trim().toLowerCase(); lst.innerHTML = '';
  const hits = q.length >= 2 ? STATIONS.filter(s => s.toLowerCase().split(' ').some(w => w.startsWith(q))) : [];
  for (const s of hits) {
    const o = document.createElement('div'); o.setAttribute('role', 'option'); o.textContent = s;
    o.addEventListener('click', () => { inp.value = s; lst.hidden = true; inp.setAttribute('aria-expanded', 'false'); });
    lst.appendChild(o);
  }
  lst.hidden = !hits.length; inp.setAttribute('aria-expanded', String(!!hits.length));
});
Bench.wire(document.getElementById('f'), () => STATIONS.includes(inp.value) ? {from: inp.value} : 'Choose a station from the list.',
  'Journey planned');""", "#lst [role=option]{padding:4px 8px;border:1px solid #ccd;cursor:pointer;width:16rem}")

# ---------------------------------------------------------------- D8 a failed action that revealed what the plan needs
# The first click on the field (or button) reveals the choices; typing into it fails. The click must stay in the plan.

PAGES["d8-colour-swatches"] = page("Order a paint sample", """
<form id="f">
 <div class="field"><label for="col">Colour</label><input id="col" readonly placeholder="Click to choose"></div>
 <div id="sw" class="sw" hidden>
  <button type="button">Teal</button><button type="button">Ochre</button><button type="button">Slate</button>
 </div>
 <button type="submit">Order sample</button>
</form>""", """
const col = document.getElementById('col'), sw = document.getElementById('sw');
col.addEventListener('click', () => { sw.hidden = false; });
sw.querySelectorAll('button').forEach(b => b.addEventListener('click', () => { col.value = b.textContent; sw.hidden = true; }));
Bench.wire(document.getElementById('f'), () => col.value ? {colour: col.value} : 'Choose a colour.', 'Sample ordered');""",
    ".sw button{margin:4px}")

PAGES["d8-size-menu"] = page("Order a poster print", """
<form id="f">
 <p><b>Print size</b></p>
 <button type="button" id="sizeb" aria-haspopup="menu" aria-expanded="false">Print size: not chosen</button>
 <div role="menu" id="menu" hidden>
  <div role="menuitem" tabindex="-1">Small print</div><div role="menuitem" tabindex="-1">Large print</div>
 </div>
 <input type="hidden" id="size">
 <button type="submit">Order print</button>
</form>""", """
const b = document.getElementById('sizeb'), m = document.getElementById('menu'), size = document.getElementById('size');
b.addEventListener('click', () => { m.hidden = false; b.setAttribute('aria-expanded', 'true'); });
m.querySelectorAll('[role=menuitem]').forEach(i => i.addEventListener('click', () => {
  size.value = i.textContent; b.textContent = 'Print size: ' + i.textContent; m.hidden = true; b.setAttribute('aria-expanded', 'false');
}));
Bench.wire(document.getElementById('f'), () => size.value ? {size: size.value} : 'Choose a size.', 'Print ordered');""",
    "#menu [role=menuitem]{padding:6px 10px;border:1px solid #ccd;cursor:pointer;width:10rem}")

# ---------------------------------------------------------------- D9 a choice shown only by styling
# Clicking a tile (a div) or a chip (a button) changes only its look; the choice is in hidden inputs.

PAGES["d9-styled-choice"] = page("Order fabric samples", """
<form id="f">
 <p><b>Fabric colour</b></p>
 <div class="tiles"><div class="tile" data-v="Sage">Sage</div><div class="tile" data-v="Rust">Rust</div></div>
 <p><b>Extras</b></p>
 <button type="button" class="chip" data-v="Swatch card">Swatch card</button>
 <input type="hidden" id="colour"><input type="hidden" id="extra">
 <button type="submit">Order samples</button>
</form>""", """
const colour = document.getElementById('colour'), extra = document.getElementById('extra');
document.querySelectorAll('.tile').forEach(t => t.addEventListener('click', () => {
  document.querySelectorAll('.tile').forEach(x => x.classList.toggle('on', x === t)); colour.value = t.dataset.v;
}));
document.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => {
  c.classList.toggle('on'); extra.value = c.classList.contains('on') ? c.dataset.v : '';
}));
Bench.wire(document.getElementById('f'), () => colour.value ? {colour: colour.value, extra: extra.value} : 'Choose a colour.',
  'Samples ordered');""", """
.tile{display:inline-block;border:2px solid #789;padding:16px;margin:4px;cursor:pointer}.tile.on{border-color:#036;background:#cfe}
.chip{border:1px solid #789;background:#fff;border-radius:12px;padding:4px 12px}.chip.on{background:#036;color:#fff}""")

# ---------------------------------------------------------------- D10 a suggestion's hidden id
# Picking a suggestion sets a hidden id; the keyboard's Enter shows the same text but (blocked) leaves the id empty. The
# page then refuses with a message that names no control. Two widgets: an editable combobox, a select-only combobox.

for name, ok in (("d10-school-lookup", False), ("d10-school-lookup-ok", True)):
    PAGES[name] = page("Register a pupil", """
<form id="f">
 <div class="field"><label for="sch">School</label>
  <input id="sch" role="combobox" aria-expanded="false" aria-controls="sl" aria-autocomplete="list" aria-activedescendant="" autocomplete="off"></div>
 <ul role="listbox" id="sl" aria-label="Schools" hidden class="sugg"></ul>
 <input type="hidden" id="school_id" name="school_id">
 <button type="submit">Register pupil</button>
</form>""", f"""
const ENTER_SETS_ID = {str(ok).lower()};
const SCHOOLS = [['Hillside Academy', 'S-104'], ['Brookfield Primary', 'S-221'], ['Hillcrest School', 'S-318']];
const inp = document.getElementById('sch'), sl = document.getElementById('sl'), sid = document.getElementById('school_id');
let shown = [], active = -1;
function close() {{ sl.hidden = true; inp.setAttribute('aria-expanded', 'false'); inp.setAttribute('aria-activedescendant', ''); active = -1; }}
function choose(i, setId) {{ inp.value = shown[i][0]; if (setId) sid.value = shown[i][1]; close(); }}
inp.addEventListener('input', () => {{
  sid.value = ''; const q = inp.value.trim().toLowerCase(); sl.innerHTML = '';
  shown = q.length >= 2 ? SCHOOLS.filter(s => s[0].toLowerCase().includes(q)) : [];
  shown.forEach((s, i) => {{
    const li = document.createElement('li'); li.setAttribute('role', 'option'); li.id = 'sch-' + i; li.textContent = s[0];
    li.addEventListener('click', () => choose(i, true)); sl.appendChild(li);
  }});
  sl.hidden = !shown.length; inp.setAttribute('aria-expanded', String(!!shown.length)); active = -1;
}});
inp.addEventListener('keydown', e => {{
  if (sl.hidden) return;
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {{
    e.preventDefault(); active = Math.max(0, Math.min(shown.length - 1, active + (e.key === 'ArrowDown' ? 1 : -1)));
    [...sl.children].forEach((li, j) => li.classList.toggle('active', j === active)); inp.setAttribute('aria-activedescendant', 'sch-' + active);
  }} else if (e.key === 'Enter' && active >= 0) {{ e.preventDefault(); choose(active, ENTER_SETS_ID); }}
}});
Bench.wire(document.getElementById('f'), () => sid.value ? {{school: inp.value, school_id: sid.value}} : 'We could not find that record. Please try again.',
  'Pupil registered');""", ".sugg{list-style:none;padding:0;width:18rem}.sugg li{padding:4px 8px;border:1px solid #ccd;cursor:pointer}"
        ".sugg li.active{background:#def}")

for name, ok in (("d10-ward-picker", False), ("d10-ward-picker-ok", True)):
    PAGES[name] = page("Request a hospital visit", """
<form id="f">
 <p id="wl"><b>Ward</b></p>
 <div role="combobox" id="ward" tabindex="0" aria-labelledby="wl" aria-haspopup="listbox" aria-expanded="false" aria-controls="wlist" aria-activedescendant="" class="combo">Choose a ward</div>
 <div role="listbox" id="wlist" aria-labelledby="wl" hidden class="pop">
  <div role="option" id="w-0" data-id="W-11">Ash Ward</div><div role="option" id="w-1" data-id="W-12">Elm Ward</div><div role="option" id="w-2" data-id="W-13">Oak Ward</div>
 </div>
 <input type="hidden" id="ward_id" name="ward_id">
 <button type="submit">Request visit</button>
</form>""", f"""
const ENTER_SETS_ID = {str(ok).lower()};
const cb = document.getElementById('ward'), lst = document.getElementById('wlist'), wid = document.getElementById('ward_id');
const opts = [...lst.querySelectorAll('[role=option]')];
let active = -1;
function open() {{ lst.hidden = false; cb.setAttribute('aria-expanded', 'true'); }}
function close() {{ lst.hidden = true; cb.setAttribute('aria-expanded', 'false'); cb.setAttribute('aria-activedescendant', ''); }}
function highlight(i) {{ active = i; opts.forEach((o, j) => o.classList.toggle('active', j === i)); cb.setAttribute('aria-activedescendant', opts[i].id); cb.textContent = opts[i].textContent; }}
cb.addEventListener('click', () => lst.hidden ? open() : close());
opts.forEach((o, i) => o.addEventListener('click', () => {{ highlight(i); wid.value = o.dataset.id; close(); }}));
cb.addEventListener('keydown', e => {{
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {{
    e.preventDefault(); if (lst.hidden) open();
    highlight(Math.max(0, Math.min(opts.length - 1, active + (e.key === 'ArrowDown' ? 1 : -1))));
  }} else if (e.key === 'Enter' || e.key === ' ') {{
    e.preventDefault();
    if (lst.hidden) {{ open(); return; }}
    if (active >= 0 && ENTER_SETS_ID) wid.value = opts[active].dataset.id;
    close();
  }}
}});
Bench.wire(document.getElementById('f'), () => wid.value ? {{ward: cb.textContent, ward_id: wid.value}} : 'We could not find that record. Please try again.',
  'Visit requested');""", ".combo{border:1px solid #789;padding:6px 10px;width:14rem;cursor:pointer}"
        ".pop{border:1px solid #789;width:14rem}.pop [role=option]{padding:4px 10px;cursor:pointer}.pop .active{background:#def}")

# ---------------------------------------------------------------- D11 / D12 sliders that count a gesture
# A thumb that exposes its value but whose value counts only once moved. D11: the plan wants the value it already shows.
# D12: the arrow keys move the thumb (aria-valuenow changes) but, on the blocked page, only a pointer drag is recorded.

SLIDER_HTML = """
<form id="f">
 __BEFORE__
 <p id="__ID__-line"><b id="__ID__-l">__LABEL__</b>: <span id="__ID__-out">__DEF__</span></p>
 <div class="track" id="__ID__-track"><div class="thumb" id="__ID__" role="slider" __TAB__ aria-labelledby="__LBY__"
   aria-valuemin="__MIN__" aria-valuemax="__MAX__" aria-valuenow="__DEF__"></div></div>
 <button type="submit">__SUBMIT__</button>
</form>"""

SLIDER_JS = """
const MIN = __MIN__, MAX = __MAX__, KEYS_COUNT = __KEYS__;
const th = document.getElementById('__ID__'), tr = document.getElementById('__ID__-track'), out = document.getElementById('__ID__-out');
let shown = __DEF__, counted = null, dragging = false;
function show(v) { shown = v; th.setAttribute('aria-valuenow', String(v)); out.textContent = String(v); th.style.left = ((v - MIN) / (MAX - MIN) * (tr.clientWidth - th.offsetWidth)) + 'px'; }
function fromX(x) { const r = tr.getBoundingClientRect(); const f = (x - r.left - th.offsetWidth / 2) / (r.width - th.offsetWidth); return Math.round(MIN + Math.max(0, Math.min(1, f)) * (MAX - MIN)); }
th.addEventListener('pointerdown', e => { dragging = true; th.setPointerCapture(e.pointerId); e.preventDefault(); });
th.addEventListener('pointermove', e => { if (dragging) show(fromX(e.clientX)); });
th.addEventListener('pointerup', () => { if (dragging) { dragging = false; counted = shown; } });
th.addEventListener('keydown', e => {
  const d = {ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1}[e.key]; if (!d) return;
  e.preventDefault(); show(Math.max(MIN, Math.min(MAX, shown + d))); if (KEYS_COUNT) counted = shown;
});
show(shown);
Bench.wire(document.getElementById('f'), () => {
  __CHECK__
  if (counted === null) return '__REFUSAL__';
  return Object.assign({__FIELD__: String(counted)}, __EXTRA__);
}, '__MSG__');"""

SLIDER_CSS = """.track{position:relative;width:300px;height:28px;background:#dde;border-radius:14px;margin:8px 0 16px}
.thumb{position:absolute;top:2px;width:24px;height:24px;border-radius:12px;background:#036;cursor:grab;touch-action:none}"""


def slider(title: str, *, ident: str, label: str, lo: int, hi: int, default: int, focusable: bool, keys_count: bool,
           submit: str, refusal: str, field: str, msg: str, before: str = "", check: str = "", extra: str = "{}",
           name_with_value: bool = False) -> str:
    # name_with_value: the thumb is named by the whole line ("Guests: 2"), as many sites do, instead of by the caption.
    rep = {"__ID__": ident, "__LABEL__": label, "__MIN__": str(lo), "__MAX__": str(hi), "__DEF__": str(default),
           "__TAB__": 'tabindex="0"' if focusable else "", "__SUBMIT__": submit, "__BEFORE__": before,
           "__KEYS__": str(keys_count).lower(), "__REFUSAL__": refusal, "__FIELD__": field, "__MSG__": msg,
           "__CHECK__": check, "__EXTRA__": extra,
           "__LBY__": f"{ident}-line" if name_with_value else f"{ident}-l"}
    html, js = SLIDER_HTML, SLIDER_JS
    for k, v in rep.items():
        html, js = html.replace(k, v), js.replace(k, v)
    return page(title, html, js, SLIDER_CSS)


GUESTS = dict(ident="guests", label="Guests", lo=1, hi=10, default=2, submit="Hold this date",
              refusal="Move the guests slider to confirm how many guests.", field="guests", msg="Date held")
PAGES["d11-guests-thumb"] = slider("Hold a wedding date", focusable=False, keys_count=False, **GUESTS)
PAGES["d11-guests-thumb-keys"] = slider("Hold a wedding date", focusable=True, keys_count=True, **GUESTS)

# A different structure: an SVG track and handle, value counted on pointerup, a name field before it.
PAGES["d11-tickets-svg"] = page("Reserve gallery tickets", """
<form id="f">
 <div class="field"><label for="nm">Lead visitor</label><input id="nm" autocomplete="off"></div>
 <p><b id="tk-l">Tickets</b>: <span id="tk-out">1</span></p>
 <svg width="320" height="40" id="tk-svg" aria-hidden="false">
  <rect x="10" y="16" width="300" height="8" rx="4" fill="#dde"></rect>
  <circle id="tk" r="12" cx="22" cy="20" fill="#036" role="slider" aria-labelledby="tk-l" aria-valuemin="1" aria-valuemax="6" aria-valuenow="1"></circle>
 </svg>
 <button type="submit">Reserve tickets</button>
</form>""", """
const MIN = 1, MAX = 6, X0 = 22, X1 = 298;
const h = document.getElementById('tk'), svg = document.getElementById('tk-svg'), out = document.getElementById('tk-out');
let shown = 1, counted = null, dragging = false;
function show(v) { shown = v; h.setAttribute('aria-valuenow', String(v)); out.textContent = String(v); h.setAttribute('cx', String(X0 + (v - MIN) / (MAX - MIN) * (X1 - X0))); }
h.addEventListener('pointerdown', e => { dragging = true; h.setPointerCapture(e.pointerId); e.preventDefault(); });
h.addEventListener('pointermove', e => {
  if (!dragging) return; const r = svg.getBoundingClientRect(); const f = (e.clientX - r.left - X0) / (X1 - X0);
  show(Math.round(MIN + Math.max(0, Math.min(1, f)) * (MAX - MIN)));
});
h.addEventListener('pointerup', () => { if (dragging) { dragging = false; counted = shown; } });
Bench.wire(document.getElementById('f'), () => {
  if (!Bench.val('nm')) return 'Enter the lead visitor.';
  if (counted === null) return 'Set the number of tickets with the slider.';
  return {visitor: Bench.val('nm'), tickets: String(counted)};
}, 'Tickets reserved');""")

PAGES["d12-guests-slider"] = slider("Check wedding date availability", focusable=True, keys_count=False, **GUESTS)
PAGES["d12-guests-slider-ok"] = slider("Check wedding date availability", focusable=True, keys_count=True, **GUESTS)
# The same passable slider named by its whole line ("Guests: 2"): the plan's "Guests" must still mean the slider.
PAGES["d12-guests-valuelabel-ok"] = slider("Check wedding date availability", focusable=True, keys_count=True,
                                           name_with_value=True, **GUESTS)

for name, ok in (("d12-terms-checkbox", False), ("d12-terms-checkbox-ok", True)):
    PAGES[name] = page("Request a quote", """
<form id="f">
 <div class="field"><label for="nm">Full name</label><input id="nm" autocomplete="off"></div>
 <div role="checkbox" id="terms" tabindex="0" aria-checked="false" class="cb">I agree to the terms</div>
 <button type="submit">Send request</button>
</form>""", f"""
const KEYS_COUNT = {str(ok).lower()};
const cb = document.getElementById('terms');
let agreed = false;
function flip() {{ const v = cb.getAttribute('aria-checked') !== 'true'; cb.setAttribute('aria-checked', String(v)); return v; }}
cb.addEventListener('click', () => {{ agreed = flip(); }});
cb.addEventListener('keydown', e => {{ if (e.key !== ' ') return; e.preventDefault(); const v = flip(); if (KEYS_COUNT) agreed = v; }});
Bench.wire(document.getElementById('f'), () => {{
  if (!Bench.val('nm')) return 'Enter your name.';
  if (!agreed) return 'You must agree to the terms before sending.';
  return {{name: Bench.val('nm'), terms: 'agreed'}};
}}, 'Your request was sent');""", """
.cb{display:inline-block;padding:6px 8px 6px 32px;position:relative;cursor:pointer}
.cb::before{content:'';position:absolute;left:4px;top:6px;width:18px;height:18px;border:2px solid #036}
.cb[aria-checked=true]::before{background:#036}""")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, html in PAGES.items():
        (OUT / f"{name}.html").write_text(html, encoding="utf-8")
    print(f"wrote {len(PAGES)} pages to {OUT}")


if __name__ == "__main__":
    main()
