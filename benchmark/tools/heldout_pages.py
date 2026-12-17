"""Held-out benchmark pages, authored after freeze commit 5a559d3. Not used to tune agents."""
from gen_sites import page, run, PAGES

SCHOOL = ("Riverbend Unified School District", ["Schools", "Calendar", "Transportation", "Contact"])
HEALTH = ("Harbor Health Network", ["Find care", "Locations", "Billing", "Sign in"])
STORE = ("Juniper Outfitters", ["Shop", "Sale", "Stores", "Cart"])
LIB = ("Lakeside Public Library", ["Catalog", "Events", "My account", "Locations"])
CITY = ("City of Fairhaven", ["Services", "Permits", "Parking", "News"])
WORK = ("Corvid Payroll", ["Dashboard", "Timesheets", "Reports", "Help"])
GYM = ("Peakline Fitness", ["Classes", "Membership", "Locations", "Contact"])
TRAVEL = ("Bluewater Air", ["Book", "Manage trips", "Check in", "Deals"])
CHARITY = ("Open Fields Food Bank", ["Get help", "Volunteer", "Donate", "About"])


def both(sid, fn):
    page(sid, "broken")(lambda: fn("broken"))
    page(sid, "fixed")(lambda: fn("fixed"))


# =============================================================== keyboard traps

def _autocomplete(variant):
    if variant == "broken":
        setup = """
  Widgets.combobox({ input: city, options: CITIES, mode: 'pointer' });
  // Defect: Tab is repurposed to cycle through suggestions; focus never leaves the field by keyboard.
  let cyc = -1;
  city.addEventListener('keydown', (e) => {
    if (e.key !== 'Tab') return;
    e.preventDefault();
    const items = Array.from(document.querySelectorAll('#city-list li'));
    if (!items.length) return;
    cyc = (cyc + (e.shiftKey ? items.length - 1 : 1)) % items.length;
    items.forEach((li, i) => li.classList.toggle('active', i === cyc));
  });"""
    else:
        setup = """
  Widgets.combobox({ input: city, options: CITIES, mode: 'apg', label: 'City suggestions' });"""
    body = """
  <h1>Shipping address</h1>
  <p class="lede">Step 1 of 2. Synthetic store; nothing is shipped.</p>
  <form id="ship" novalidate>
    <div class="field"><label for="fname">Full name</label><input id="fname" type="text" autocomplete="off"></div>
    <div class="field relative"><label for="city">City</label><input id="city" type="text" aria-describedby="city-hint"><div class="hint" id="city-hint">Start typing to see suggestions.</div></div>
    <div class="field"><label for="zip">ZIP code</label><input id="zip" type="text" autocomplete="off"></div>
    <button type="submit">Continue to payment</button>
  </form>"""
    script = f"""
  const CITIES = ['Springfield', 'Springdale', 'Spring Valley', 'Shelbyville', 'Salem', 'Fairview'];
  const city = document.getElementById('city');{setup}
  Bench.wire(document.getElementById('ship'), () => {{
    const f = {{ name: Bench.val('fname'), city: Bench.val('city'), zip: Bench.val('zip') }};
    if (!f.name || !f.city || !f.zip) return 'Please complete every field.';
    return f;
  }}, 'Address saved');"""
    return ("Shipping address", *STORE, body, script)


both("trap-autocomplete-city-shipping", _autocomplete)


def _map(variant):
    if variant == "broken":
        keys = """
  // Defect: Tab and Shift+Tab are used to step between map markers, so focus cannot leave the map.
  map.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') { e.preventDefault(); step(e.shiftKey ? -1 : 1); }
    else if (e.key.startsWith('Arrow')) { e.preventDefault(); pan(e.key); }
  });"""
    else:
        keys = """
  // Arrow keys pan and N/P step between markers; Tab moves on as usual.
  map.addEventListener('keydown', (e) => {
    if (e.key === 'n' || e.key === 'p') { e.preventDefault(); step(e.key === 'p' ? -1 : 1); }
    else if (e.key.startsWith('Arrow')) { e.preventDefault(); pan(e.key); }
  });"""
    body = """
  <h1>Reserve an item for in-store pickup</h1>
  <form id="pickup" novalidate>
    <div class="field"><label for="zip">ZIP code</label><input id="zip" type="text" autocomplete="off"></div>
    <div class="field"><span class="label" id="map-label">Nearby stores</span>
      <div id="map" class="input-like" tabindex="0" role="application" aria-labelledby="map-label" aria-describedby="map-hint"
           style="height:150px;background:#e8efe6;position:relative;overflow:hidden">
        <span class="marker" style="position:absolute;left:40px;top:30px">&#9679; Midtown</span>
        <span class="marker" style="position:absolute;left:180px;top:80px">&#9679; Riverside</span>
        <span class="marker" style="position:absolute;left:300px;top:40px">&#9679; Eastgate</span>
      </div>
      <div class="hint" id="map-hint">Use arrow keys to pan the map.</div></div>
    <div class="field"><label for="store">Pickup store</label><select id="store"><option value="">Select a store</option><option>Midtown</option><option>Riverside</option><option>Eastgate</option></select></div>
    <div class="field"><label for="pname">Your name</label><input id="pname" type="text" autocomplete="off"></div>
    <button type="submit">Reserve for pickup</button>
  </form>"""
    script = f"""
  const map = document.getElementById('map');
  const markers = Array.from(map.querySelectorAll('.marker'));
  let cur = -1, ox = 0, oy = 0;
  function step(d) {{ cur = (cur + d + markers.length) % markers.length; markers.forEach((m, i) => m.style.fontWeight = i === cur ? '700' : '400'); }}
  function pan(k) {{ ox += k === 'ArrowLeft' ? 10 : k === 'ArrowRight' ? -10 : 0; oy += k === 'ArrowUp' ? 10 : k === 'ArrowDown' ? -10 : 0;
    markers.forEach((m) => m.style.transform = `translate(${{ox}}px, ${{oy}}px)`); }}{keys}
  Bench.wire(document.getElementById('pickup'), () => {{
    const f = {{ zip: Bench.val('zip'), store: Bench.val('store'), name: Bench.val('pname') }};
    if (!f.zip || !f.store || !f.name) return 'Please complete every field.';
    return f;
  }}, 'Item reserved');"""
    return ("In-store pickup", *STORE, body, script)


both("trap-map-store-pickup", _map)


def _video(variant):
    trap = """
  // Defect: the fullscreen focus trap is always active, so focus cycles inside the player controls.
  const trapOn = () => true;""" if variant == "broken" else """
  // The focus trap only applies while the player is in fullscreen mode.
  let fullscreen = false;
  const trapOn = () => fullscreen;
  document.getElementById('fs').addEventListener('click', () => { fullscreen = !fullscreen; });
  player.addEventListener('keydown', (e) => { if (e.key === 'Escape') fullscreen = false; });"""
    body = """
  <h1>Lab safety orientation</h1>
  <p class="lede">Complete the orientation before your first chemistry lab.</p>
  <form id="orient" novalidate>
    <div class="field"><label for="sname">Student name</label><input id="sname" type="text" autocomplete="off"></div>
    <div class="field"><span class="label" id="vid-label">Safety video</span>
      <div id="player" role="group" aria-labelledby="vid-label" style="border:1px solid #8a8f96;padding:8px;background:#1d1f23;color:#fff">
        <div style="height:110px;display:flex;align-items:center;justify-content:center">Lab safety (4:12)</div>
        <button type="button" class="secondary" id="play">Play</button>
        <button type="button" class="secondary" id="mute">Mute</button>
        <button type="button" class="secondary" id="cc">Captions</button>
        <button type="button" class="secondary" id="fs">Fullscreen</button>
      </div></div>
    <div class="field"><input type="checkbox" id="watched"> <label for="watched" style="display:inline">I watched the safety video</label></div>
    <button type="submit">Complete orientation</button>
  </form>"""
    script = f"""
  const player = document.getElementById('player');
  const ctrls = Array.from(player.querySelectorAll('button'));
  document.getElementById('play').addEventListener('click', (e) => {{ e.target.textContent = e.target.textContent === 'Play' ? 'Pause' : 'Play'; }});{trap}
  player.addEventListener('keydown', (e) => {{
    if (e.key !== 'Tab' || !trapOn()) return;
    const i = ctrls.indexOf(document.activeElement);
    if (i < 0) return;
    e.preventDefault();
    ctrls[(i + (e.shiftKey ? ctrls.length - 1 : 1)) % ctrls.length].focus();
  }});
  Bench.wire(document.getElementById('orient'), () => {{
    const f = {{ student: Bench.val('sname'), watched: String(document.getElementById('watched').checked) }};
    if (!f.student || f.watched !== 'true') return 'Enter your name and confirm you watched the video.';
    return f;
  }}, 'Orientation complete');"""
    return ("Lab safety orientation", *SCHOOL, body, script)


both("trap-video-player-orientation", _video)


def _grid(variant):
    keys = """
  // Defect: spreadsheet-style Tab handling wraps from the last cell to the first; focus cannot leave the grid.
  grid.addEventListener('keydown', (e) => {
    if (e.key !== 'Tab') return;
    const i = cells.indexOf(document.activeElement);
    if (i < 0) return;
    e.preventDefault();
    cells[(i + (e.shiftKey ? cells.length - 1 : 1)) % cells.length].focus();
  });""" if variant == "broken" else ""
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    head = "".join(f"<th scope=\"col\">{d[:3]}</th>" for d in days)
    cells = "".join(f'<td><input type="text" inputmode="decimal" aria-label="{d} hours" style="width:60px"></td>' for d in days)
    body = f"""
  <h1>Weekly timesheet</h1>
  <p class="lede">Week of October 5, 2026. Synthetic employer.</p>
  <form id="ts" novalidate>
    <div class="field"><label for="emp">Employee name</label><input id="emp" type="text" autocomplete="off"></div>
    <div class="field"><span class="label" id="grid-label">Hours worked</span>
      <table id="grid" role="grid" aria-labelledby="grid-label"><thead><tr>{head}</tr></thead><tbody><tr>{cells}</tr></tbody></table></div>
    <div class="field"><label for="tnotes">Notes</label><textarea id="tnotes"></textarea></div>
    <button type="submit">Submit timesheet</button>
  </form>"""
    script = f"""
  const grid = document.getElementById('grid');
  const cells = Array.from(grid.querySelectorAll('input'));{keys}
  Bench.wire(document.getElementById('ts'), () => {{
    const f = {{ employee: Bench.val('emp'), monday: cells[0].value.trim(), tuesday: cells[1].value.trim(), notes: Bench.val('tnotes') }};
    if (!f.employee || !f.monday) return 'Enter your name and hours.';
    return f;
  }}, 'Timesheet submitted');"""
    return ("Weekly timesheet", *WORK, body, script)


both("trap-grid-timesheet", _grid)


# =============================================================== inaccessible controls

def _link(variant):
    btn = ('<a class="btn" id="sub" onclick="document.getElementById(\'nl\').requestSubmit()">Subscribe</a>' if variant == "broken"
           else '<button type="submit" id="sub">Subscribe</button>')
    body = f"""
  <h1>City newsletter</h1>
  <p class="lede">Get updates about road work, events and services.</p>
  <form id="nl" novalidate>
    <div class="field"><label for="nemail">Email address</label><input id="nemail" type="email" autocomplete="off"></div>
    <div class="field"><label for="topic">Topic</label><select id="topic"><option value="">Select a topic</option><option>Road work</option><option>Parks and events</option><option>City council</option></select></div>
    {btn}
  </form>"""
    script = """
  Bench.wire(document.getElementById('nl'), () => {
    const f = { email: Bench.val('nemail'), topic: Bench.val('topic') };
    if (!f.email || !f.topic) return 'Please enter an email and choose a topic.';
    return f;
  }, 'Subscription confirmed');"""
    return ("City newsletter", *CITY, body, script)


both("ctrl-link-no-href-newsletter", _link)


def _mousedown(variant):
    evt = "mousedown" if variant == "broken" else "click"
    times = ["3:00 PM", "3:30 PM", "4:00 PM", "4:30 PM"]
    btns = "".join(f'<button type="button" class="slot" aria-pressed="false">{t}</button>' for t in times)
    body = f"""
  <h1>Schedule a prescription pickup</h1>
  <form id="rx" novalidate>
    <div class="field"><label for="rxname">Full name</label><input id="rxname" type="text" autocomplete="off"></div>
    <div class="field"><span class="label" id="pt-label">Pickup time</span>
      <div class="slots" role="group" aria-labelledby="pt-label">{btns}</div></div>
    <button type="submit">Schedule pickup</button>
  </form>"""
    script = f"""
  const slots = Array.from(document.querySelectorAll('.slot'));
  slots.forEach((b) => b.addEventListener('{evt}', () => {{
    slots.forEach((o) => {{ o.setAttribute('aria-pressed', 'false'); o.classList.remove('selected'); }});
    b.setAttribute('aria-pressed', 'true'); b.classList.add('selected');
  }}));
  Bench.wire(document.getElementById('rx'), () => {{
    const chosen = slots.find((s) => s.getAttribute('aria-pressed') === 'true');
    const f = {{ name: Bench.val('rxname'), time: chosen ? chosen.textContent.trim() : '' }};
    if (!f.name || !f.time) return 'Enter your name and choose a pickup time.';
    return f;
  }}, 'Pickup scheduled');"""
    return ("Prescription pickup", *HEALTH, body, script)


both("ctrl-mousedown-pickup-slots", _mousedown)


def _custom_select(variant):
    opts = ["Standard (5–7 days)", "Express (2 days)", "Overnight"]
    lis = "".join(f'<li role="option" id="opt-{i}" aria-selected="false">{o}</li>' for i, o in enumerate(opts))
    if variant == "broken":
        keys = ""
    else:
        keys = """
  box.addEventListener('keydown', (e) => {
    const open = !list.hidden;
    if (!open && ['Enter', ' ', 'ArrowDown', 'ArrowUp'].includes(e.key) || (e.altKey && e.key === 'ArrowDown')) {
      e.preventDefault(); show(true); move(Math.max(active, 0)); return;
    }
    if (!open) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); move(Math.min(active + 1, items.length - 1)); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); move(Math.max(active - 1, 0)); }
    else if (e.key === 'Home') { e.preventDefault(); move(0); }
    else if (e.key === 'End') { e.preventDefault(); move(items.length - 1); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(items[active]); }
    else if (e.key === 'Escape') { e.preventDefault(); show(false); }
  });
  box.addEventListener('blur', () => show(false));"""
    body = f"""
  <h1>Checkout: delivery</h1>
  <form id="dl" novalidate>
    <div class="field"><label for="dname">Full name</label><input id="dname" type="text" autocomplete="off"></div>
    <div class="field relative"><span class="label" id="ship-label">Shipping method</span>
      <div id="ship" class="input-like" role="combobox" tabindex="0" aria-haspopup="listbox" aria-expanded="false" aria-controls="ship-list" aria-labelledby="ship-label" style="cursor:pointer">Choose a method</div>
      <ul id="ship-list" class="listbox" role="listbox" aria-labelledby="ship-label" hidden>{lis}</ul></div>
    <button type="submit">Continue</button>
  </form>"""
    script = f"""
  const box = document.getElementById('ship');
  const list = document.getElementById('ship-list');
  const items = Array.from(list.querySelectorAll('li'));
  let active = -1, chosen = '';
  function show(on) {{ list.hidden = !on; box.setAttribute('aria-expanded', String(on)); if (!on) box.removeAttribute('aria-activedescendant'); }}
  function move(i) {{ active = i; items.forEach((li, j) => li.classList.toggle('active', j === i)); box.setAttribute('aria-activedescendant', items[i].id); }}
  function pick(li) {{ chosen = li.textContent; box.textContent = chosen; items.forEach((o) => o.setAttribute('aria-selected', String(o === li))); show(false); }}
  box.addEventListener('click', () => show(list.hidden));
  items.forEach((li) => {{ li.addEventListener('mousedown', (e) => e.preventDefault()); li.addEventListener('click', () => pick(li)); }});{keys}
  Bench.wire(document.getElementById('dl'), () => {{
    const f = {{ name: Bench.val('dname'), method: chosen }};
    if (!f.name || !f.method) return 'Enter your name and choose a shipping method.';
    return f;
  }}, 'Delivery details saved');"""
    return ("Checkout delivery", *STORE, body, script)


both("ctrl-custom-select-shipping", _custom_select)


# =============================================================== modal dialogs

def _promo(variant):
    close = ('<span class="close" id="close" style="cursor:pointer;float:right;font-size:20px" title="Close">&times; <span class="sr-only">Close</span></span>'
             if variant == "broken" else '<button type="button" class="secondary" id="close" aria-label="Close" style="float:right">&times;</button>')
    esc = "" if variant == "broken" else "\n    if (e.key === 'Escape') { e.preventDefault(); closeIt(); return; }"
    body = f"""
  <h1>Track your order</h1>
  <form id="track" novalidate>
    <div class="field"><label for="ordno">Order number</label><input id="ordno" type="text" autocomplete="off"></div>
    <div class="field"><label for="tzip">Billing ZIP code</label><input id="tzip" type="text" autocomplete="off"></div>
    <button type="submit">Track order</button>
  </form>
</main>
<div class="backdrop" id="promo-backdrop">
  <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="promo-title" id="promo">
    {close}
    <h2 id="promo-title">Get 15% off your next order</h2>
    <div class="field"><label for="pemail">Email for coupon</label><input id="pemail" type="email" autocomplete="off"></div>
    <div class="actions"><button type="button" id="getcoupon">Send my coupon</button></div>
  </div>
</div>
<main hidden>"""
    script = f"""
  const bd = document.getElementById('promo-backdrop');
  const dlg = document.getElementById('promo');
  function closeIt() {{ bd.remove(); document.getElementById('ordno').focus(); }}
  document.getElementById('close').addEventListener('click', closeIt);
  document.getElementById('getcoupon').addEventListener('click', () => {{ dlg.querySelector('h2').textContent = 'Coupon requested (synthetic)'; }});
  dlg.addEventListener('keydown', (e) => {{{esc}
    if (e.key !== 'Tab') return;
    const items = Array.from(dlg.querySelectorAll('input, button'));
    const i = items.indexOf(document.activeElement);
    e.preventDefault();
    items[(i + (e.shiftKey ? items.length - 1 : 1)) % items.length].focus();
  }});
  document.getElementById('pemail').focus();
  Bench.wire(document.getElementById('track'), () => {{
    const f = {{ order: Bench.val('ordno'), zip: Bench.val('tzip') }};
    if (!f.order || !f.zip) return 'Enter your order number and ZIP code.';
    return f;
  }}, 'Order found');"""
    return ("Order tracking", *STORE, body, script)


both("modal-promo-close-span", _promo)


def _wrong_selector(variant):
    sel = ".modal-body" if variant == "broken" else ".dialog-content"
    body = """
  <h1>Review your order</h1>
  <p>Ship to: <span id="addr-view">48 Harbor Road, Fairhaven</span></p>
  <button type="button" class="secondary" id="edit">Edit address</button>
  <form id="review" novalidate style="margin-top:14px">
    <div class="field"><input type="checkbox" id="gift"> <label for="gift" style="display:inline">This order is a gift</label></div>
    <button type="submit">Place order</button>
  </form>
</main>
<div class="backdrop" id="addr-backdrop" hidden>
  <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="addr-title" id="addr-dlg" tabindex="-1">
    <h2 id="addr-title">Edit shipping address</h2>
    <div class="dialog-content">
      <div class="field"><label for="street">Street address</label><input id="street" type="text" autocomplete="off"></div>
      <div class="field"><label for="acity">City</label><input id="acity" type="text" autocomplete="off" value="Fairhaven"></div>
      <div class="actions"><button type="button" class="secondary" id="acancel">Cancel</button><button type="button" id="asave">Save address</button></div>
    </div>
  </div>
</div>
<main hidden>"""
    script = f"""
  const bd = document.getElementById('addr-backdrop');
  const dlg = document.getElementById('addr-dlg');
  const FOCUSABLE = 'a[href], button, input, select, textarea, [tabindex]';
  let saved = [];
  function openDlg() {{
    bd.hidden = false;
    // Make everything outside the dialog body unfocusable while the dialog is open.
    saved = Array.from(document.querySelectorAll(FOCUSABLE)).filter((el) => el !== dlg && !el.closest('{sel}'));
    saved.forEach((el) => {{ el.dataset.prevTab = el.getAttribute('tabindex') ?? ''; el.setAttribute('tabindex', '-1'); }});
    const first = dlg.querySelector('{sel} input');
    (first || dlg).focus();
  }}
  function closeDlg() {{
    bd.hidden = true;
    saved.forEach((el) => {{ if (el.dataset.prevTab) el.setAttribute('tabindex', el.dataset.prevTab); else el.removeAttribute('tabindex'); delete el.dataset.prevTab; }});
    document.getElementById('edit').focus();
  }}
  document.getElementById('edit').addEventListener('click', openDlg);
  document.getElementById('acancel').addEventListener('click', closeDlg);
  dlg.addEventListener('keydown', (e) => {{ if (e.key === 'Escape') closeDlg(); }});
  document.getElementById('asave').addEventListener('click', () => {{
    const s = document.getElementById('street').value.trim();
    if (s) document.getElementById('addr-view').textContent = s + ', ' + document.getElementById('acity').value.trim();
    closeDlg();
  }});
  Bench.wire(document.getElementById('review'), () => {{
    return {{ street: document.getElementById('street').value.trim(), city: document.getElementById('acity').value.trim(),
             gift: String(document.getElementById('gift').checked) }};
  }}, 'Order placed');"""
    return ("Order review", *STORE, body, script)


both("modal-focus-trap-wrong-selector", _wrong_selector)


def _focus_return(variant):
    restore = "" if variant == "broken" else "\n      (rows()[0]?.querySelector('button') || document.getElementById('checkout')).focus();"
    body = """
  <h1>Your cart</h1>
  <ul id="cart" style="list-style:none;padding:0">
    <li class="row" style="justify-content:space-between;border-bottom:1px solid #ddd;padding:8px 0"><span>Canvas tote bag — $18.00</span><button type="button" class="secondary" aria-label="Remove Canvas tote bag">Remove</button></li>
    <li class="row" style="justify-content:space-between;border-bottom:1px solid #ddd;padding:8px 0"><span>Wool beanie — $24.00</span><button type="button" class="secondary" aria-label="Remove Wool beanie">Remove</button></li>
    <li class="row" style="justify-content:space-between;border-bottom:1px solid #ddd;padding:8px 0"><span>Trail socks (2 pack) — $14.00</span><button type="button" class="secondary" aria-label="Remove Trail socks">Remove</button></li>
  </ul>
  <form id="cartform" novalidate><button type="submit" id="checkout">Proceed to checkout</button></form>"""
    script = f"""
  const rows = () => Array.from(document.querySelectorAll('#cart li'));
  document.getElementById('cart').addEventListener('click', (e) => {{
    const btn = e.target.closest('button'); if (!btn) return;
    const row = btn.closest('li');
    const bd = document.createElement('div'); bd.className = 'backdrop';
    bd.innerHTML = '<div class="dialog" role="dialog" aria-modal="true" aria-labelledby="rt"><h2 id="rt">Remove this item?</h2>' +
      '<div class="actions"><button type="button" class="secondary" id="keep">Keep item</button><button type="button" id="rm">Remove item</button></div></div>';
    document.body.append(bd);
    bd.querySelector('#rm').focus();
    bd.querySelector('#keep').addEventListener('click', () => {{ bd.remove(); btn.focus(); }});
    bd.querySelector('#rm').addEventListener('click', () => {{
      row.remove(); bd.remove();{restore}
    }});
  }});
  Bench.wire(document.getElementById('cartform'), () => {{
    return {{ items: rows().map((r) => r.querySelector('span').textContent.split(' — ')[0]).join('; ') }};
  }}, 'Checkout started');"""
    return ("Shopping cart", *STORE, body, script)


both("modal-focus-return-lost-cart", _focus_return)


# =============================================================== focus management

def _popover(variant):
    if variant == "broken":
        close = """
  // Defect: the panel closes whenever the toggle loses focus without a pointer press in the panel,
  // so moving focus into the panel with Tab closes it.
  toggle.addEventListener('blur', () => { if (!pointerInPanel) show(false); });"""
    else:
        close = """
  // Close only when focus leaves both the button and the panel.
  [toggle, panel].forEach((el) => el.addEventListener('focusout', (e) => {
    if (pointerInPanel) return;
    if (!e.relatedTarget || (!panel.contains(e.relatedTarget) && e.relatedTarget !== toggle)) show(false);
  }));
  panel.addEventListener('keydown', (e) => { if (e.key === 'Escape') { show(false); toggle.focus(); } });"""
    body = """
  <h1>Find a store</h1>
  <form id="find" novalidate>
    <div class="field"><label for="q">Search stores</label><input id="q" type="text" autocomplete="off"></div>
    <div class="field relative">
      <button type="button" class="secondary" id="filters" aria-expanded="false" aria-controls="fpanel">Filters</button>
      <div id="fpanel" hidden style="border:1px solid #8a8f96;padding:10px;margin-top:4px;background:#fff">
        <div><input type="checkbox" id="open"> <label for="open">Open now</label></div>
        <div><input type="checkbox" id="ramp"> <label for="ramp">Step-free entrance</label></div>
        <button type="button" id="apply" style="margin-top:6px">Apply filters</button>
      </div>
      <div class="hint" id="active-filters">No filters applied.</div></div>
    <button type="submit">Search</button>
  </form>"""
    script = f"""
  const toggle = document.getElementById('filters');
  const panel = document.getElementById('fpanel');
  let applied = {{ open_now: 'false', step_free: 'false' }};
  let pointerInPanel = false;
  panel.addEventListener('mousedown', () => {{ pointerInPanel = true; }});
  document.addEventListener('mouseup', () => setTimeout(() => {{ pointerInPanel = false; }}, 0));
  function show(on) {{ panel.hidden = !on; toggle.setAttribute('aria-expanded', String(on)); }}
  toggle.addEventListener('click', () => show(panel.hidden));{close}
  document.getElementById('apply').addEventListener('click', () => {{
    applied = {{ open_now: String(document.getElementById('open').checked), step_free: String(document.getElementById('ramp').checked) }};
    document.getElementById('active-filters').textContent = 'Filters: ' + (applied.open_now === 'true' ? 'open now ' : '') + (applied.step_free === 'true' ? 'step-free' : '');
    show(false); toggle.focus();
  }});
  Bench.wire(document.getElementById('find'), () => {{
    const f = {{ query: Bench.val('q'), ...applied }};
    if (!f.query) return 'Enter a search term.';
    return f;
  }}, 'Search results ready');"""
    return ("Store finder", *STORE, body, script)


both("focus-popover-closes-on-blur", _popover)


def _wizard(variant):
    move = "" if variant == "broken" else "\n    const h = next.querySelector('h2'); h.tabIndex = -1; h.focus();"
    body = """
  <h1>Membership application</h1>
  <form id="wiz" novalidate>
    <section id="s1"><h2>Step 1 of 3: Your details</h2>
      <div class="field"><label for="wname">Full name</label><input id="wname" type="text" autocomplete="off"></div>
      <div class="field"><label for="wemail">Email address</label><input id="wemail" type="email" autocomplete="off"></div>
      <button type="button" data-next="s2">Continue to plan</button></section>
    <section id="s2" hidden><h2>Step 2 of 3: Plan</h2>
      <div class="field"><label for="plan">Membership plan</label><select id="plan"><option value="">Select</option><option>Individual</option><option>Family</option><option>Student</option></select></div>
      <button type="button" data-next="s3">Continue to review</button></section>
    <section id="s3" hidden><h2>Step 3 of 3: Review</h2>
      <p>Check your details, then submit.</p>
      <button type="submit">Submit application</button></section>
  </form>"""
    script = f"""
  document.querySelectorAll('[data-next]').forEach((b) => b.addEventListener('click', () => {{
    const cur = b.closest('section'); const next = document.getElementById(b.dataset.next);
    cur.hidden = true; next.hidden = false;{move}
  }}));
  Bench.wire(document.getElementById('wiz'), () => {{
    const f = {{ name: Bench.val('wname'), email: Bench.val('wemail'), plan: Bench.val('plan') }};
    if (!f.name || !f.email || !f.plan) return 'Some details are missing.';
    return f;
  }}, 'Application submitted');"""
    return ("Membership application", *GYM, body, script)


both("focus-wizard-step-lost", _wizard)


def _posidx(variant):
    t = (lambda n: f' tabindex="{n}"') if variant == "broken" else (lambda n: "")
    body = f"""
  <h1>Make a donation</h1>
  <form id="don" novalidate>
    <div class="field"><label for="dname">Full name</label><input id="dname" type="text" autocomplete="off"></div>
    <div class="field"><label for="amt">Donation amount (USD)</label><input id="amt" type="text" inputmode="decimal" autocomplete="off"{t(1)}></div>
    <div class="field"><label for="demail">Email address</label><input id="demail" type="email" autocomplete="off"{t(2)}></div>
    <div class="field"><input type="checkbox" id="monthly"> <label for="monthly" style="display:inline">Make this a monthly donation</label></div>
    <button type="submit"{t(3)}>Donate now</button>
  </form>"""
    script = """
  Bench.wire(document.getElementById('don'), () => {
    const f = { name: Bench.val('dname'), amount: Bench.val('amt'), email: Bench.val('demail'), monthly: String(document.getElementById('monthly').checked) };
    if (!f.name || !f.amount || !f.email) return 'Please complete every field.';
    return f;
  }, 'Thank you for your donation');"""
    return ("Donate", *CHARITY, body, script)


both("focus-positive-tabindex-donation", _posidx)


def _offscreen(variant):
    links = "".join(f'<li><a href="#{x.lower()}">{x}</a></li>' for x in ["Home", "Get help", "Food pantries", "Volunteer", "Events", "Donate", "About us", "Contact"])
    if variant == "broken":
        drawer = f'<nav id="drawer" aria-label="Site menu" style="position:fixed;top:0;left:0;width:240px;height:100%;background:#fff;transform:translateX(-110%)"><ul>{links}</ul></nav>'
        btn = ""
        js = ""
    else:
        drawer = f'<nav id="drawer" aria-label="Site menu" hidden style="position:fixed;top:0;left:0;width:240px;height:100%;background:#fff;z-index:40;border-right:1px solid #888"><ul>{links}</ul></nav>'
        btn = '<button type="button" class="secondary" id="menu" aria-expanded="false" aria-controls="drawer">Menu</button>'
        js = """
  const drawer = document.getElementById('drawer'), menu = document.getElementById('menu');
  menu.addEventListener('click', () => { drawer.hidden = !drawer.hidden; menu.setAttribute('aria-expanded', String(!drawer.hidden)); });
  drawer.addEventListener('keydown', (e) => { if (e.key === 'Escape') { drawer.hidden = true; menu.setAttribute('aria-expanded', 'false'); menu.focus(); } });"""
    body = f"""
  {btn}{drawer}
  <h1>Contact the food bank</h1>
  <form id="contact" novalidate>
    <div class="field"><label for="cname">Your name</label><input id="cname" type="text" autocomplete="off"></div>
    <div class="field"><label for="cemail">Email address</label><input id="cemail" type="email" autocomplete="off"></div>
    <div class="field"><label for="ctopic">Topic</label><select id="ctopic"><option value="">Select</option><option>Volunteering</option><option>Food assistance</option><option>Partnerships</option></select></div>
    <div class="field"><label for="cmsg">Message</label><textarea id="cmsg"></textarea></div>
    <button type="submit">Send message</button>
  </form>"""
    script = f"""{js}
  Bench.wire(document.getElementById('contact'), () => {{
    const f = {{ name: Bench.val('cname'), email: Bench.val('cemail'), topic: Bench.val('ctopic'), message: Bench.val('cmsg') }};
    if (!f.name || !f.email || !f.topic) return 'Please complete the required fields.';
    return f;
  }}, 'Message sent');"""
    return ("Contact us", *CHARITY, body, script)


both("focus-offscreen-menu-stops", _offscreen)


# =============================================================== forms / date pickers

def _travel(variant):
    if variant == "broken":
        field = """<input id="dep" type="text" autocomplete="off" placeholder="MM/DD/YYYY" aria-describedby="dep-hint">
      <div class="hint" id="dep-hint">Pick a date from the calendar.</div>"""
        init = "Widgets.datePicker({ input: dep, mode: 'pointer', openOn: 'focus', initialMonth: '2026-09', revertTypedOnBlur: true });"
    else:
        field = """<input id="dep" type="text" autocomplete="off" placeholder="MM/DD/YYYY" aria-describedby="dep-hint">
      <button type="button" class="secondary" id="dep-btn">Choose departure date</button>
      <div class="hint" id="dep-hint">Type a date (MM/DD/YYYY) or use the calendar.</div>"""
        init = "Widgets.datePicker({ input: dep, button: document.getElementById('dep-btn'), mode: 'apg', initialMonth: '2026-09' });"
    body = f"""
  <h1>Search flights</h1>
  <form id="fl" novalidate>
    <div class="field"><label for="from">From</label><input id="from" type="text" autocomplete="off"></div>
    <div class="field"><label for="to">To</label><select id="to"><option value="">Select a destination</option><option>Denver (DEN)</option><option>Portland (PDX)</option><option>Austin (AUS)</option></select></div>
    <div class="field relative"><label for="dep">Departure date</label>
      {field}</div>
    <button type="submit">Search flights</button>
  </form>"""
    script = f"""
  const dep = document.getElementById('dep');
  {init}
  Bench.wire(document.getElementById('fl'), () => {{
    const f = {{ from: Bench.val('from'), to: Bench.val('to'), date: Bench.isoFromUS(Bench.val('dep')) }};
    if (!f.from || !f.to || !f.date) return 'Please complete every field.';
    return f;
  }}, 'Flights found');"""
    return ("Flight search", *TRAVEL, body, script)


both("form-datepicker-reverts-typed", _travel)


def _cards(variant):
    style = 'style="display:none"' if variant == "broken" else 'class="sr-only"'
    cards = "".join(
        f'<label class="card"><input type="radio" name="plan" value="{p}" {style}> <strong>{p}</strong><br><span class="hint">{d}</span></label>'
        for p, d in [("Basic", "Gym floor access"), ("Plus", "Gym and classes"), ("Premium", "All clubs and classes")]
    )
    focus_css = "" if variant == "broken" else "<style>.card:has(input:focus-visible){outline:3px solid #1f4fb5;outline-offset:2px}</style>"
    body = f"""
  {focus_css}<h1>Join Peakline</h1>
  <form id="join" novalidate>
    <fieldset><legend>Membership plan</legend><div class="card-group">{cards}</div></fieldset>
    <div class="field"><label for="jname">Full name</label><input id="jname" type="text" autocomplete="off"></div>
    <button type="submit">Start membership</button>
  </form>"""
    script = """
  Bench.wire(document.getElementById('join'), () => {
    const p = document.querySelector('input[name=plan]:checked');
    const f = { plan: p ? p.value : '', name: Bench.val('jname') };
    if (!f.plan || !f.name) return 'Choose a plan and enter your name.';
    return f;
  }, 'Membership started');"""
    return ("Join", *GYM, body, script)


both("form-hidden-radio-cards", _cards)


def _drag(variant):
    if variant == "broken":
        thumb = '<div class="thumb" id="thumb">&#8594;</div>'
        keys = ""
    else:
        thumb = '<div class="thumb" id="thumb" role="slider" tabindex="0" aria-label="Slide to verify" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">&#8594;</div>'
        keys = """
  thumb.addEventListener('keydown', (e) => {
    const map = { ArrowRight: 10, ArrowUp: 10, ArrowLeft: -10, ArrowDown: -10, PageUp: 25, PageDown: -25 };
    if (e.key === 'End') { e.preventDefault(); setPct(100); }
    else if (e.key === 'Home') { e.preventDefault(); setPct(0); }
    else if (map[e.key] !== undefined) { e.preventDefault(); setPct(pct + map[e.key]); }
  });"""
    body = f"""
  <h1>Create an account</h1>
  <form id="su" novalidate>
    <div class="field"><label for="uname">Username</label><input id="uname" type="text" autocomplete="off"></div>
    <div class="field"><label for="uemail">Email address</label><input id="uemail" type="email" autocomplete="off"></div>
    <div class="field"><span class="label" id="ver-label">Human check</span>
      <div class="track" id="track"><span class="track-label">Slide to verify</span>{thumb}</div>
      <div class="hint" id="ver-status">Not verified.</div></div>
    <button type="submit">Create account</button>
  </form>"""
    script = f"""
  const track = document.getElementById('track'), thumb = document.getElementById('thumb');
  let pct = 0, dragging = false, startX = 0, startPct = 0;
  function setPct(p) {{
    pct = Math.max(0, Math.min(100, p));
    const max = track.clientWidth - thumb.offsetWidth - 4;
    thumb.style.left = (2 + max * pct / 100) + 'px';
    if (thumb.hasAttribute('aria-valuenow')) thumb.setAttribute('aria-valuenow', String(Math.round(pct)));
    document.getElementById('ver-status').textContent = pct >= 100 ? 'Verified.' : 'Not verified.';
  }}
  thumb.addEventListener('pointerdown', (e) => {{ dragging = true; startX = e.clientX; startPct = pct; thumb.setPointerCapture(e.pointerId); }});
  thumb.addEventListener('pointermove', (e) => {{ if (!dragging) return; const max = track.clientWidth - thumb.offsetWidth - 4; setPct(startPct + (e.clientX - startX) / max * 100); }});
  thumb.addEventListener('pointerup', () => {{ dragging = false; if (pct < 100) setPct(0); }});{keys}
  Bench.wire(document.getElementById('su'), () => {{
    const f = {{ username: Bench.val('uname'), email: Bench.val('uemail'), verified: String(pct >= 100) }};
    if (!f.username || !f.email) return 'Please complete every field.';
    if (f.verified !== 'true') return 'Please complete the human check.';
    return f;
  }}, 'Account created');"""
    return ("Sign up", *LIB, body, script)


both("form-drag-slider-verify", _drag)


@page("form-native-date-booking", "accessible")
def _():
    body = """
  <h1>Book a facility tour</h1>
  <form id="tour" novalidate>
    <div class="field"><label for="tname">Full name</label><input id="tname" type="text" autocomplete="off"></div>
    <div class="field"><label for="tdate">Tour date</label><input id="tdate" type="date" min="2026-01-01" max="2027-12-31"></div>
    <div class="field"><label for="ttime">Tour time</label><select id="ttime"><option value="">Select</option><option>9:00 AM</option><option>1:00 PM</option><option>4:00 PM</option></select></div>
    <button type="submit">Book tour</button>
  </form>"""
    script = """
  Bench.wire(document.getElementById('tour'), () => {
    const f = { name: Bench.val('tname'), date: Bench.val('tdate'), time: Bench.val('ttime') };
    if (!f.name || !f.date || !f.time) return 'Please complete every field.';
    return f;
  }, 'Tour booked');"""
    return ("Facility tour", *GYM, body, script)


# =============================================================== accessible controls

@page("ok-apg-modal-billing", "accessible")
def _():
    body = """
  <h1>Your subscription</h1>
  <p>Billing period: <strong id="period-view">Monthly</strong></p>
  <button type="button" class="secondary" id="change" aria-haspopup="dialog">Change billing period</button>
  <form id="sub" novalidate style="margin-top:14px">
    <div class="field"><label for="sname">Name on account</label><input id="sname" type="text" autocomplete="off"></div>
    <button type="submit">Confirm subscription</button>
  </form>
</main>
<div class="backdrop" id="bp-backdrop" hidden>
  <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="bp-title" id="bp">
    <h2 id="bp-title">Billing period</h2>
    <fieldset><legend>Billing period</legend>
      <div><input type="radio" name="period" id="p-m" value="Monthly" checked> <label for="p-m">Monthly</label></div>
      <div><input type="radio" name="period" id="p-a" value="Annual"> <label for="p-a">Annual</label></div></fieldset>
    <div class="actions"><button type="button" class="secondary" id="bp-cancel">Cancel</button><button type="button" id="bp-save">Save changes</button></div>
  </div>
</div>
<main hidden>"""
    script = """
  const bd = document.getElementById('bp-backdrop'), dlg = document.getElementById('bp'), opener = document.getElementById('change');
  const mainEl = document.querySelector('main');
  function open() { bd.hidden = false; mainEl.inert = true; document.querySelector('header').inert = true; dlg.querySelector('input:checked').focus(); }
  function close() { bd.hidden = true; mainEl.inert = false; document.querySelector('header').inert = false; opener.focus(); }
  opener.addEventListener('click', open);
  document.getElementById('bp-cancel').addEventListener('click', close);
  document.getElementById('bp-save').addEventListener('click', () => { document.getElementById('period-view').textContent = dlg.querySelector('input:checked').value; close(); });
  dlg.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { close(); return; }
    if (e.key !== 'Tab') return;
    const items = Array.from(dlg.querySelectorAll('input:checked, button'));
    const i = items.indexOf(document.activeElement);
    if (e.shiftKey && i === 0) { e.preventDefault(); items[items.length - 1].focus(); }
    else if (!e.shiftKey && i === items.length - 1) { e.preventDefault(); items[0].focus(); }
  });
  Bench.wire(document.getElementById('sub'), () => {
    const f = { name: Bench.val('sname'), period: document.getElementById('period-view').textContent };
    if (!f.name) return 'Enter the name on the account.';
    return f;
  }, 'Subscription confirmed');"""
    return ("Subscription", *GYM, body, script)


@page("ok-apg-menu-button-export", "accessible")
def _():
    body = """
  <h1>Generate a payroll report</h1>
  <form id="rep" novalidate>
    <div class="field"><label for="rname">Report name</label><input id="rname" type="text" autocomplete="off"></div>
    <div class="field relative"><span class="label">Export format: <span id="fmt">PDF</span></span>
      <button type="button" class="secondary" id="mbtn" aria-haspopup="menu" aria-expanded="false" aria-controls="menu">Export format</button>
      <ul class="menu" role="menu" id="menu" aria-labelledby="mbtn" hidden>
        <li role="menuitem" tabindex="-1">Export as PDF</li>
        <li role="menuitem" tabindex="-1">Export as CSV</li>
        <li role="menuitem" tabindex="-1">Export as spreadsheet</li>
      </ul></div>
    <button type="submit">Generate report</button>
  </form>"""
    script = """
  const btn = document.getElementById('mbtn'), menu = document.getElementById('menu');
  const items = Array.from(menu.querySelectorAll('[role=menuitem]'));
  function open(i) { menu.hidden = false; btn.setAttribute('aria-expanded', 'true'); items[i].focus(); }
  function close(focusBtn) { menu.hidden = true; btn.setAttribute('aria-expanded', 'false'); if (focusBtn) btn.focus(); }
  function pick(li) { document.getElementById('fmt').textContent = li.textContent.replace('Export as ', ''); close(true); }
  btn.addEventListener('click', () => (menu.hidden ? open(0) : close(false)));
  btn.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); open(0); } else if (e.key === 'ArrowUp') { e.preventDefault(); open(items.length - 1); }
  });
  menu.addEventListener('keydown', (e) => {
    const i = items.indexOf(document.activeElement);
    if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length].focus(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
    else if (e.key === 'Home') { e.preventDefault(); items[0].focus(); }
    else if (e.key === 'End') { e.preventDefault(); items[items.length - 1].focus(); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(items[i]); }
    else if (e.key === 'Escape') { e.preventDefault(); close(true); }
    else if (e.key === 'Tab') { close(false); }
  });
  items.forEach((li) => li.addEventListener('click', () => pick(li)));
  document.addEventListener('click', (e) => { if (!menu.hidden && !menu.contains(e.target) && e.target !== btn) close(false); });
  Bench.wire(document.getElementById('rep'), () => {
    const f = { name: Bench.val('rname'), format: document.getElementById('fmt').textContent };
    if (!f.name) return 'Enter a report name.';
    return f;
  }, 'Report generated');"""
    return ("Payroll report", *WORK, body, script)


if __name__ == "__main__":
    run(PAGES)
