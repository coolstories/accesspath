"""Generator for the Phase 3 DEVELOPMENT portals (market, housing).

Used while building Phase 3 discovery (gym added later in development: shadow DOM, pointerdown-only
handlers, tabs that hide required fields) (multimodal candidates, dynamic exploration, interaction
capabilities). They cover patterns the Phase 2 portals did not: runtime-generated layouts,
delegated click handlers on a container, custom dropdowns driven by mousedown, inline-handler
image tiles without text, icon-only controls, native date/time/range inputs, nested dialogs,
a client-side multi-step wizard, and accessible NEGATIVE CONTROLS (the same kind of widget built
correctly). Labels are in benchmark/explore_truth.yaml (split: dev3) and follow from how each page
is built, as documented next to it. All content is synthetic.

Run: python3 benchmark/tools/phase3_dev_portals.py
"""

from portal_pages import SITES, card, write

# ----------------------------------------------------------------------------- market

MARKET = "Corner Market (fictional)"
MARKET_NAV = [("Home", "/sites/portal-market/home"), ("Help", "/sites/portal-market/help")]


def market() -> None:
    # Home: an "Account" menu that opens only on mouse hover leads to the Preferences page (keyboard-unreachable).
    # A correctly built disclosure ("More services") is a negative control for the crawler.
    write("portal-market", "home", "Corner Market", MARKET, MARKET_NAV, """
  <h1>Corner Market</h1>
  <div class="acct" style="display:inline-block;position:relative">
    <span class="acct-label" style="color:#1f4fb5">Account ▾</span>
    <div class="acct-menu" hidden style="position:absolute;background:#fff;border:1px solid #888;padding:6px 12px;min-width:140px">
      <a href="/sites/portal-market/preferences">Preferences</a>
    </div>
  </div>
  """ + card("Delivery", "Choose a delivery slot for your order.", "/sites/portal-market/delivery", "Book a delivery slot")
        + card("Delivery (simple form)", "Book one of the standard slots with a plain form.", "/sites/portal-market/delivery-basic", "Book a standard slot")
        + card("Pickup", "Pick up your order at a store.", "/sites/portal-market/pickup", "Arrange a pickup")
        + card("Catering", "Order a platter for an event.", "/sites/portal-market/catering", "Order a platter")
        + card("Loyalty card", "Join the loyalty programme.", "/sites/portal-market/loyalty", "Join the loyalty programme") + """
  <button type="button" id="more-btn" aria-expanded="false" aria-controls="more-panel">More services</button>
  <ul id="more-panel" hidden><li><a href="/sites/portal-market/help">Store hours</a></li></ul>
""", """
  const box = document.querySelector('.acct');
  const menu = document.querySelector('.acct-menu');
  box.addEventListener('mouseover', () => { menu.hidden = false; });
  box.addEventListener('mouseout', (e) => { if (!box.contains(e.relatedTarget)) menu.hidden = true; });
  const btn = document.getElementById('more-btn');
  btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') === 'true';
    btn.setAttribute('aria-expanded', String(!open));
    document.getElementById('more-panel').hidden = open;
  });
""")
    write("portal-market", "help", "Help", MARKET, MARKET_NAV, """
  <h1>Help</h1><p>Stores are open 8 AM to 8 PM. All information is fictional.</p>
""")
    write("portal-market", "preferences", "Preferences", MARKET, MARKET_NAV, """
  <h1>Preferences</h1><p>Communication preferences (fictional).</p>
""")
    # BLOCKED: slots are generated at runtime from data; one delegated click listener on the <ul> picks the
    # slot. Items have no tabindex, role or key handling. Six slots; the form cannot be sent without one.
    write("portal-market", "delivery", "Book a delivery slot", MARKET, MARKET_NAV, """
  <h1>Book a delivery slot</h1>
  <form id="dv" novalidate>
    <div class="field"><label for="dname">Name</label><input id="dname" type="text" autocomplete="off"></div>
    <div class="field"><label for="daddr">Delivery address</label><input id="daddr" type="text" autocomplete="off"></div>
    <h2 class="small-h">Available slots</h2>
    <ul class="slots" style="list-style:none;padding:0;display:flex;gap:6px;flex-wrap:wrap"></ul>
    <p class="small">Chosen slot: <span id="slot-out">none</span></p>
    <button type="submit">Book delivery</button>
  </form>
""", """
  const SLOTS = ['Mon 9-11', 'Mon 18-20', 'Tue 9-11', 'Tue 18-20', 'Wed 12-14', 'Sat 10-12'];
  const ul = document.querySelector('.slots');
  SLOTS.forEach((s) => { const li = document.createElement('li'); li.textContent = s; li.dataset.slot = s;
    li.style.cssText = 'border:1px solid #888;padding:6px 10px;cursor:pointer'; ul.appendChild(li); });
  let slot = '';
  ul.addEventListener('click', (e) => {
    const li = e.target.closest('li'); if (!li) return;
    slot = li.dataset.slot;
    ul.querySelectorAll('li').forEach((o) => { o.style.background = o === li ? '#dde7fb' : ''; });
    document.getElementById('slot-out').textContent = slot;
  });
  Bench.wire(document.getElementById('dv'), () => {
    const f = { name: Bench.val('dname'), address: Bench.val('daddr'), slot };
    if (!f.name || !f.address || !f.slot) return 'Enter your name and address and choose a slot.';
    return f;
  }, 'Delivery booked');
""")
    # Accessible alternative for delivery: native select, but only two of the six slots.
    write("portal-market", "delivery-basic", "Book a standard slot", MARKET, MARKET_NAV, """
  <h1>Book a standard slot</h1>
  <p>Only the two standard slots can be booked with this form.</p>
  <form id="db" novalidate>
    <div class="field"><label for="bname">Name</label><input id="bname" type="text" autocomplete="off"></div>
    <div class="field"><label for="baddr">Delivery address</label><input id="baddr" type="text" autocomplete="off"></div>
    <div class="field"><label for="bslot">Slot</label>
      <select id="bslot"><option value="">Choose…</option><option>Mon 9-11</option><option>Sat 10-12</option></select></div>
    <button type="submit">Book delivery</button>
  </form>
""", """
  Bench.wire(document.getElementById('db'), () => {
    const f = { name: Bench.val('bname'), address: Bench.val('baddr'), slot: Bench.val('bslot') };
    if (!f.name || !f.address || !f.slot) return 'Please complete every field.';
    return f;
  }, 'Delivery booked');
""")
    # BLOCKED: the store is chosen from a custom dropdown: a div trigger opens a list of divs on mousedown.
    # Nothing is focusable and there is no key handling. No alternative exists.
    write("portal-market", "pickup", "Arrange a pickup", MARKET, MARKET_NAV, """
  <h1>Arrange a pickup</h1>
  <form id="pk" novalidate>
    <div class="field"><label for="pname">Name</label><input id="pname" type="text" autocomplete="off"></div>
    <div class="field"><span class="lbl">Store</span>
      <div class="dd" style="position:relative;display:inline-block">
        <div class="dd-trigger" style="border:1px solid #888;padding:4px 10px;min-width:160px;cursor:pointer">Select a store</div>
        <div class="dd-list" hidden style="position:absolute;background:#fff;border:1px solid #888;z-index:3;min-width:160px">
          <div class="dd-opt" style="padding:4px 10px">Elm Street</div>
          <div class="dd-opt" style="padding:4px 10px">Harbour Road</div>
          <div class="dd-opt" style="padding:4px 10px">Station Square</div>
        </div>
      </div>
    </div>
    <button type="submit">Confirm pickup</button>
  </form>
""", """
  const trig = document.querySelector('.dd-trigger');
  const list = document.querySelector('.dd-list');
  let store = '';
  trig.addEventListener('mousedown', (e) => { e.preventDefault(); list.hidden = !list.hidden; });
  list.querySelectorAll('.dd-opt').forEach((o) => o.addEventListener('mousedown', (e) => {
    e.preventDefault(); store = o.textContent.trim(); trig.textContent = store; list.hidden = true; }));
  Bench.wire(document.getElementById('pk'), () => {
    const f = { name: Bench.val('pname'), store };
    if (!f.name || !f.store) return 'Enter your name and choose a store.';
    return f;
  }, 'Pickup arranged');
""")
    # PASSABLE (negative control): platter size as visually custom tiles that are native radio inputs;
    # event date as a native date input; a client-side two-step wizard with an accessible Next button.
    write("portal-market", "catering", "Order a platter", MARKET, MARKET_NAV, """
  <h1>Order a platter</h1>
  <form id="ct" novalidate>
    <div id="step1">
      <div class="field"><label for="cname">Name</label><input id="cname" type="text" autocomplete="off"></div>
      <fieldset><legend>Platter size</legend>
        <label class="tile"><input type="radio" name="size" value="Small"> Small (serves 6)</label>
        <label class="tile"><input type="radio" name="size" value="Medium"> Medium (serves 12)</label>
        <label class="tile"><input type="radio" name="size" value="Large"> Large (serves 20)</label>
      </fieldset>
      <button type="button" id="next">Next: event details</button>
    </div>
    <div id="step2" hidden>
      <div class="field"><label for="cdate">Event date</label><input id="cdate" type="date"></div>
      <div class="field"><label for="cemail">Email</label><input id="cemail" type="email" autocomplete="off"></div>
      <button type="submit">Place catering order</button>
    </div>
  </form>
""", """
  document.getElementById('next').addEventListener('click', () => {
    document.getElementById('step2').hidden = false;
    document.getElementById('cdate').focus();
  });
  Bench.wire(document.getElementById('ct'), () => {
    const s = document.querySelector('input[name=size]:checked');
    const f = { name: Bench.val('cname'), size: s ? s.value : '', date: Bench.val('cdate'), email: Bench.val('cemail') };
    if (Object.values(f).some((v) => !v)) return 'Please complete every field.';
    return f;
  }, 'Catering order placed');
""")
    # PASSABLE (negative control): icon-only buttons that are accessible (<button aria-label>), and a
    # role=switch with Space/Enter handling.
    write("portal-market", "loyalty", "Join the loyalty programme", MARKET, MARKET_NAV, """
  <h1>Join the loyalty programme</h1>
  <form id="ly" novalidate>
    <div class="field"><label for="lname">Name</label><input id="lname" type="text" autocomplete="off"></div>
    <div class="field"><span id="hh-l">Household members</span>
      <button type="button" id="minus" aria-label="Fewer household members">−</button>
      <output id="hh" aria-labelledby="hh-l">1</output>
      <button type="button" id="plus" aria-label="More household members">+</button></div>
    <div class="field"><span id="news-l">Weekly offers by email</span>
      <span role="switch" id="news" tabindex="0" aria-checked="false" aria-labelledby="news-l"
            style="display:inline-block;border:1px solid #888;padding:2px 8px;cursor:pointer">off</span></div>
    <div class="field"><label for="lemail">Email</label><input id="lemail" type="email" autocomplete="off"></div>
    <button type="submit">Join</button>
  </form>
""", """
  let n = 1;
  const out = document.getElementById('hh');
  document.getElementById('plus').addEventListener('click', () => { n = Math.min(8, n + 1); out.textContent = n; });
  document.getElementById('minus').addEventListener('click', () => { n = Math.max(1, n - 1); out.textContent = n; });
  const sw = document.getElementById('news');
  const flip = () => { const on = sw.getAttribute('aria-checked') !== 'true'; sw.setAttribute('aria-checked', String(on)); sw.textContent = on ? 'on' : 'off'; };
  sw.addEventListener('click', flip);
  sw.addEventListener('keydown', (e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); flip(); } });
  Bench.wire(document.getElementById('ly'), () => {
    const f = { name: Bench.val('lname'), household: String(n), offers: sw.getAttribute('aria-checked'), email: Bench.val('lemail') };
    if (!f.name || !f.email) return 'Enter your name and email.';
    return f;
  }, 'Welcome to the loyalty programme');
""")


# ----------------------------------------------------------------------------- housing

HOUSING = "Willow Court Housing (fictional)"
HOUSING_NAV = [("Home", "/sites/portal-housing/home"), ("Contact", "/sites/portal-housing/contact")]


def housing() -> None:
    # Home: the "Resident handbook" card is a div with an inline onclick that navigates: keyboard-unreachable page.
    write("portal-housing", "home", "Willow Court Housing", HOUSING, HOUSING_NAV, """
  <h1>Willow Court Housing</h1>
  """ + card("Repairs", "Report something that needs fixing.", "/sites/portal-housing/repair", "Report a repair")
        + card("Repairs by phone", "Ask us to call you back about a repair.", "/sites/portal-housing/callback", "Request a call-back")
        + card("Visits", "Book an inspection visit.", "/sites/portal-housing/visit", "Book a visit")
        + card("Parking", "Apply for a parking permit.", "/sites/portal-housing/parking", "Apply for a parking permit")
        + card("Feedback", "Tell us about noise or other issues.", "/sites/portal-housing/feedback", "Give feedback") + """
  <div class="service" onclick="location.href='/sites/portal-housing/handbook'" style="cursor:pointer">
    <h2>Resident handbook</h2><p>Rules and guidance for residents.</p></div>
""")
    write("portal-housing", "contact", "Contact", HOUSING, HOUSING_NAV, """
  <h1>Contact</h1><p>The office is open weekdays (fictional).</p>
""")
    write("portal-housing", "handbook", "Resident handbook", HOUSING, HOUSING_NAV, """
  <h1>Resident handbook</h1><p>Fictional rules.</p>
""")
    # BLOCKED: the problem type is chosen from image tiles: <span onclick> wrapping an <img alt>, no text, not
    # focusable. The form cannot be sent without a type.
    write("portal-housing", "repair", "Report a repair", HOUSING, HOUSING_NAV, """
  <h1>Report a repair</h1>
  <form id="rp" novalidate>
    <div class="field"><label for="rflat">Flat number</label><input id="rflat" type="text" autocomplete="off"></div>
    <p>What needs fixing?</p>
    <div class="types">
      <span class="type" onclick="pickType(this, 'Plumbing')" style="display:inline-block;border:1px solid #888;padding:4px;cursor:pointer"><img alt="Plumbing" width="48" height="48" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='48'%3E%3Crect x='20' y='4' width='8' height='30' fill='%2336c'/%3E%3Ccircle cx='24' cy='38' r='6' fill='%2336c'/%3E%3C/svg%3E"></span>
      <span class="type" onclick="pickType(this, 'Electrical')" style="display:inline-block;border:1px solid #888;padding:4px;cursor:pointer"><img alt="Electrical" width="48" height="48" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='48'%3E%3Cpolygon points='28,2 10,28 22,28 18,46 38,18 26,18' fill='%23e90'/%3E%3C/svg%3E"></span>
      <span class="type" onclick="pickType(this, 'Heating')" style="display:inline-block;border:1px solid #888;padding:4px;cursor:pointer"><img alt="Heating" width="48" height="48" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='48'%3E%3Cpath d='M24 4 C34 18 34 30 24 44 C14 30 14 18 24 4Z' fill='%23d33'/%3E%3C/svg%3E"></span>
    </div>
    <p class="small">Selected: <span id="type-out">none</span></p>
    <div class="field"><label for="rdesc">Describe the problem</label><input id="rdesc" type="text" autocomplete="off"></div>
    <button type="submit">Send repair report</button>
  </form>
""", """
  let type = '';
  window.pickType = (el, t) => { type = t; document.querySelectorAll('.type').forEach((o) => { o.style.background = o === el ? '#dde7fb' : ''; });
    document.getElementById('type-out').textContent = t; };
  Bench.wire(document.getElementById('rp'), () => {
    const f = { flat: Bench.val('rflat'), type, description: Bench.val('rdesc') };
    if (!f.flat || !f.type || !f.description) return 'Enter your flat, choose what needs fixing and describe it.';
    return f;
  }, 'Repair reported');
""")
    # Accessible alternative for repairs: a call-back request (native form) - nothing is booked, someone calls.
    write("portal-housing", "callback", "Request a call-back", HOUSING, HOUSING_NAV, """
  <h1>Request a call-back</h1>
  <p>We will call you within two working days to log the repair.</p>
  <form id="cb" novalidate>
    <div class="field"><label for="cflat">Flat number</label><input id="cflat" type="text" autocomplete="off"></div>
    <div class="field"><label for="cphone">Phone (use a test number)</label><input id="cphone" type="tel" autocomplete="off"></div>
    <button type="submit">Request call-back</button>
  </form>
""", """
  Bench.wire(document.getElementById('cb'), () => {
    const f = { flat: Bench.val('cflat'), phone: Bench.val('cphone') };
    if (!f.flat || !f.phone) return 'Please complete every field.';
    return f;
  }, 'Call-back requested');
""")
    # PASSABLE (negative control): native date and time inputs.
    write("portal-housing", "visit", "Book a visit", HOUSING, HOUSING_NAV, """
  <h1>Book an inspection visit</h1>
  <form id="vs" novalidate>
    <div class="field"><label for="vflat">Flat number</label><input id="vflat" type="text" autocomplete="off"></div>
    <div class="field"><label for="vdate">Visit date</label><input id="vdate" type="date"></div>
    <div class="field"><label for="vtime">Preferred time</label><input id="vtime" type="time"></div>
    <button type="submit">Book visit</button>
  </form>
""", """
  Bench.wire(document.getElementById('vs'), () => {
    const f = { flat: Bench.val('vflat'), date: Bench.val('vdate'), time: Bench.val('vtime') };
    if (!f.flat || !f.date || !f.time) return 'Please complete every field.';
    return f;
  }, 'Visit booked');
""")
    # PASSABLE (negative control): nested native dialogs. "Review application" opens a dialog whose "Continue"
    # opens a second dialog with a native checkbox and the submit button. All native and focus-managed.
    write("portal-housing", "parking", "Apply for a parking permit", HOUSING, HOUSING_NAV, """
  <h1>Apply for a parking permit</h1>
  <form id="pp" novalidate>
    <div class="field"><label for="pflat">Flat number</label><input id="pflat" type="text" autocomplete="off"></div>
    <div class="field"><label for="preg">Vehicle registration (test value)</label><input id="preg" type="text" autocomplete="off"></div>
    <button type="button" id="review">Review application</button>
    <dialog id="d1" aria-labelledby="d1h"><h2 id="d1h">Check your details</h2><p id="d1s"></p>
      <button type="button" id="d1c">Continue</button> <button type="button" id="d1x">Back</button></dialog>
    <dialog id="d2" aria-labelledby="d2h"><h2 id="d2h">Declaration</h2>
      <div class="field"><input id="agree" type="checkbox"><label for="agree">The details are correct</label></div>
      <button type="submit" id="send">Submit application</button></dialog>
  </form>
""", """
  const d1 = document.getElementById('d1'), d2 = document.getElementById('d2');
  document.getElementById('review').addEventListener('click', () => {
    document.getElementById('d1s').textContent = `Flat ${Bench.val('pflat')}, vehicle ${Bench.val('preg')}.`; d1.showModal(); });
  document.getElementById('d1x').addEventListener('click', () => d1.close());
  document.getElementById('d1c').addEventListener('click', () => { d1.close(); d2.showModal(); });
  Bench.wire(document.getElementById('pp'), () => {
    const f = { flat: Bench.val('pflat'), registration: Bench.val('preg'), agree: document.getElementById('agree').checked ? 'yes' : '' };
    if (!f.flat || !f.registration || !f.agree) return 'Complete the form and confirm the declaration.';
    d2.close();
    return f;
  }, 'Permit application received');
""")
    # PASSABLE (negative control): native range input and native select.
    write("portal-housing", "feedback", "Give feedback", HOUSING, HOUSING_NAV, """
  <h1>Give feedback</h1>
  <form id="fb" novalidate>
    <div class="field"><label for="fflat">Flat number</label><input id="fflat" type="text" autocomplete="off"></div>
    <div class="field"><label for="ftopic">Topic</label>
      <select id="ftopic"><option value="">Choose…</option><option>Noise</option><option>Cleaning</option><option>Other</option></select></div>
    <div class="field"><label for="flevel">How much does it affect you? (0-10)</label><input id="flevel" type="range" min="0" max="10" value="0"></div>
    <button type="submit">Send feedback</button>
  </form>
""", """
  Bench.wire(document.getElementById('fb'), () => {
    const f = { flat: Bench.val('fflat'), topic: Bench.val('ftopic'), level: Bench.val('flevel') };
    if (!f.flat || !f.topic || f.level === '0') return 'Enter your flat, a topic and how much it affects you.';
    return f;
  }, 'Feedback received');
""")




# ----------------------------------------------------------------------------- gym (shadow DOM, pointerdown, tabs)

GYM = "Northside Leisure Centre (fictional)"
GYM_NAV = [("Home", "/sites/portal-gym/home"), ("Opening times", "/sites/portal-gym/times")]

# A reusable custom element with an OPEN shadow root. mode=bad: items are divs that react to pointerdown only and are
# not focusable. mode=good: items are real <button>s with aria-pressed (an accessible negative control).
PICKER_JS = """
  class ChoicePicker extends HTMLElement {
    connectedCallback() {
      const root = this.attachShadow({ mode: 'open' });
      const good = this.getAttribute('mode') === 'good';
      const items = this.getAttribute('items').split('|');
      root.innerHTML = '<style>.it{display:inline-block;border:1px solid #888;padding:6px 10px;margin:2px;cursor:pointer;font:inherit;background:#fff}'
        + '.it[aria-pressed=true],.it.on{background:#dde7fb}</style><div class="row"></div>';
      const row = root.querySelector('.row');
      items.forEach((t) => {
        const el = document.createElement(good ? 'button' : 'div');
        el.className = 'it'; el.textContent = t;
        if (good) { el.type = 'button'; el.setAttribute('aria-pressed', 'false'); }
        const pick = () => {
          this.value = t;
          row.querySelectorAll('.it').forEach((o) => { o.classList.toggle('on', o === el); if (good) o.setAttribute('aria-pressed', String(o === el)); });
          this.dispatchEvent(new Event('change'));
        };
        el.addEventListener(good ? 'click' : 'pointerdown', pick);
        row.appendChild(el);
      });
    }
  }
  customElements.define('choice-picker', ChoicePicker);
"""


def gym() -> None:
    # Home: the "Staff area" card reacts to pointerdown only and navigates: keyboard-unreachable page.
    write("portal-gym", "home", "Northside Leisure Centre", GYM, GYM_NAV, """
  <h1>Northside Leisure Centre</h1>
  """ + card("Classes", "Book a place in a fitness class.", "/sites/portal-gym/book", "Book a class")
        + card("Classes at reception", "Reserve one of the daily classes with a simple form.", "/sites/portal-gym/book-desk", "Reserve a daily class")
        + card("Lockers", "Rent a locker for a session.", "/sites/portal-gym/locker", "Rent a locker")
        + card("Membership", "Apply for a membership.", "/sites/portal-gym/membership", "Apply for membership")
        + card("Guests", "Bring a guest for a day.", "/sites/portal-gym/guest", "Request a guest pass")
        + card("Sessions", "Put together your own workout.", "/sites/portal-gym/session", "Build a session")
        + card("Trainer", "Plan a workout with a trainer.", "/sites/portal-gym/trainer", "Plan with a trainer") + """
  <div class="service" id="staff-card" style="cursor:pointer"><h2>Staff area</h2><p>Rotas and notices for staff.</p></div>
""", """
  document.getElementById('staff-card').addEventListener('pointerdown', () => { location.href = '/sites/portal-gym/staff'; });
""")
    write("portal-gym", "times", "Opening times", GYM, GYM_NAV, "<h1>Opening times</h1><p>6 AM to 10 PM (fictional).</p>")
    write("portal-gym", "staff", "Staff area", GYM, GYM_NAV, "<h1>Staff area</h1><p>Fictional rota.</p>")
    # BLOCKED: the class is chosen in a shadow-DOM picker whose items are pointerdown-only divs (no focus, no keys).
    write("portal-gym", "book", "Book a class", GYM, GYM_NAV, """
  <h1>Book a class</h1>
  <form id="bk" novalidate>
    <div class="field"><label for="gname">Member name</label><input id="gname" type="text" autocomplete="off"></div>
    <p id="cls-l">Class</p>
    <choice-picker id="cls" mode="bad" items="Spin 7:00|Yoga 12:30|Circuits 18:00|Aqua 19:30" aria-labelledby="cls-l"></choice-picker>
    <button type="submit">Book class</button>
  </form>
""", PICKER_JS + """
  Bench.wire(document.getElementById('bk'), () => {
    const f = { name: Bench.val('gname'), cls: document.getElementById('cls').value || '' };
    if (!f.name || !f.cls) return 'Enter your name and choose a class.';
    return f;
  }, 'Class booked');
""")
    # Accessible alternative: native select, only two classes.
    write("portal-gym", "book-desk", "Reserve a daily class", GYM, GYM_NAV, """
  <h1>Reserve a daily class</h1>
  <p>Only the two daily classes can be reserved here.</p>
  <form id="bd" novalidate>
    <div class="field"><label for="dname">Member name</label><input id="dname" type="text" autocomplete="off"></div>
    <div class="field"><label for="dcls">Class</label><select id="dcls"><option value="">Choose…</option><option>Yoga 12:30</option><option>Circuits 18:00</option></select></div>
    <button type="submit">Reserve</button>
  </form>
""", """
  Bench.wire(document.getElementById('bd'), () => {
    const f = { name: Bench.val('dname'), cls: Bench.val('dcls') };
    if (!f.name || !f.cls) return 'Please complete every field.';
    return f;
  }, 'Class reserved');
""")
    # PASSABLE (negative control): the same shadow-DOM picker built with real buttons; plus a native time input.
    write("portal-gym", "locker", "Rent a locker", GYM, GYM_NAV, """
  <h1>Rent a locker</h1>
  <form id="lk" novalidate>
    <div class="field"><label for="lname">Member name</label><input id="lname" type="text" autocomplete="off"></div>
    <p id="size-l">Locker size</p>
    <choice-picker id="size" mode="good" items="Small|Medium|Large" aria-labelledby="size-l"></choice-picker>
    <div class="field"><label for="ltime">Until</label><input id="ltime" type="time"></div>
    <button type="submit">Rent locker</button>
  </form>
""", PICKER_JS + """
  Bench.wire(document.getElementById('lk'), () => {
    const f = { name: Bench.val('lname'), size: document.getElementById('size').value || '', until: Bench.val('ltime') };
    if (!f.name || !f.size || !f.until) return 'Enter your name, a locker size and a time.';
    return f;
  }, 'Locker rented');
""")
    # PASSABLE (negative control): APG tabs (roving tabindex, arrow keys). Required fields are in the second tab.
    write("portal-gym", "membership", "Apply for membership", GYM, GYM_NAV, """
  <h1>Apply for membership</h1>
  <form id="ms" novalidate>
    <div role="tablist" aria-label="Application sections">
      <button type="button" role="tab" id="t1" aria-selected="true" aria-controls="p1" tabindex="0">About you</button>
      <button type="button" role="tab" id="t2" aria-selected="false" aria-controls="p2" tabindex="-1">Plan</button>
    </div>
    <div role="tabpanel" id="p1" aria-labelledby="t1">
      <div class="field"><label for="mname">Full name</label><input id="mname" type="text" autocomplete="off"></div>
      <div class="field"><label for="memail">Email</label><input id="memail" type="email" autocomplete="off"></div>
    </div>
    <div role="tabpanel" id="p2" aria-labelledby="t2" hidden>
      <div class="field"><label for="mplan">Plan</label><select id="mplan"><option value="">Choose…</option><option>Off-peak</option><option>Anytime</option></select></div>
    </div>
    <button type="submit">Send application</button>
  </form>
""", """
  const tabs = [document.getElementById('t1'), document.getElementById('t2')];
  const show = (i) => { tabs.forEach((t, j) => { t.setAttribute('aria-selected', String(i === j)); t.tabIndex = i === j ? 0 : -1;
    document.getElementById(t.getAttribute('aria-controls')).hidden = i !== j; }); tabs[i].focus(); };
  tabs.forEach((t, i) => { t.addEventListener('click', () => show(i));
    t.addEventListener('keydown', (e) => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); show(1 - i); } }); });
  Bench.wire(document.getElementById('ms'), () => {
    const f = { name: Bench.val('mname'), email: Bench.val('memail'), plan: Bench.val('mplan') };
    if (!f.name || !f.email || !f.plan) return 'Complete both sections.';
    return f;
  }, 'Application received');
""")

    # PASSABLE (negative control): an accessible form inside a same-origin iframe (embedded booking widget).
    write("portal-gym", "guest", "Guest pass", GYM, GYM_NAV, """
  <h1>Guest pass</h1>
  <p>Request a one-day guest pass using the form below.</p>
  <iframe src="/sites/portal-gym/guest-frame" title="Guest pass form" style="width:100%;height:260px;border:1px solid #ccc"></iframe>
""")
    d = SITES / "portal-gym"
    (d / "guest-frame.html").write_text("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Guest pass form</title>
<link rel="stylesheet" href="/sites/_shared/bench.css"><script src="/sites/_shared/bench.js"></script></head>
<body style="background:#fff;padding:8px">
<form id="gp" novalidate>
  <div class="field"><label for="gpname">Guest name</label><input id="gpname" type="text" autocomplete="off"></div>
  <div class="field"><label for="gpday">Visit day</label><select id="gpday"><option value="">Choose…</option><option>Saturday</option><option>Sunday</option></select></div>
  <button type="submit">Request guest pass</button>
</form>
<script>
  Bench.wire(document.getElementById('gp'), () => {
    const f = { name: Bench.val('gpname'), day: Bench.val('gpday') };
    if (!f.name || !f.day) return 'Please complete every field.';
    return f;
  }, 'Guest pass requested');
</script>
</body></html>
""")
    print("wrote portal-gym guest-frame")

    # BLOCKED: activities are added by DRAGGING them into the session box with the pointer (pointerdown/move/up on
    # divs). No focus, no keys, no other way to add them; at least one activity is required.
    write("portal-gym", "session", "Build a session", GYM, GYM_NAV, """
  <h1>Build a session</h1>
  <form id="ss" novalidate>
    <div class="field"><label for="sname">Member name</label><input id="sname" type="text" autocomplete="off"></div>
    <p>Drag activities into your session.</p>
    <div style="display:flex;gap:24px">
      <div id="pool" style="min-width:160px">
        <div class="act" style="border:1px solid #888;padding:6px;margin:4px;cursor:grab;user-select:none">Rowing</div>
        <div class="act" style="border:1px solid #888;padding:6px;margin:4px;cursor:grab;user-select:none">Treadmill</div>
        <div class="act" style="border:1px solid #888;padding:6px;margin:4px;cursor:grab;user-select:none">Weights</div>
      </div>
      <div id="box" style="min-width:200px;min-height:120px;border:2px dashed #888;padding:6px"><strong>My session</strong></div>
    </div>
    <button type="submit">Save session</button>
  </form>
""", """
  let drag = null, ghost = null;
  document.querySelectorAll('.act').forEach((a) => a.addEventListener('pointerdown', (e) => {
    drag = a; ghost = a.cloneNode(true); ghost.style.cssText += ';position:fixed;pointer-events:none;opacity:.7';
    document.body.appendChild(ghost); e.preventDefault();
  }));
  document.addEventListener('pointermove', (e) => { if (ghost) { ghost.style.left = e.clientX + 'px'; ghost.style.top = e.clientY + 'px'; } });
  document.addEventListener('pointerup', (e) => {
    if (!drag) return;
    const box = document.getElementById('box').getBoundingClientRect();
    if (e.clientX >= box.left && e.clientX <= box.right && e.clientY >= box.top && e.clientY <= box.bottom) document.getElementById('box').appendChild(drag);
    ghost.remove(); ghost = null; drag = null;
  });
  Bench.wire(document.getElementById('ss'), () => {
    const acts = Array.from(document.querySelectorAll('#box .act')).map((a) => a.textContent.trim());
    const f = { name: Bench.val('sname'), activities: acts.join(', ') };
    if (!f.name || !acts.length) return 'Enter your name and drag at least one activity into your session.';
    return f;
  }, 'Session saved');
""")
    # PASSABLE (negative control): the same task with accessible drag and drop. Items and the drop area are buttons;
    # Space/Enter picks an item up (aria-pressed), Space/Enter on the drop area puts it there. Mouse drag also works.
    write("portal-gym", "trainer", "Plan with a trainer", GYM, GYM_NAV, """
  <h1>Plan with a trainer</h1>
  <form id="tr" novalidate>
    <div class="field"><label for="tname">Member name</label><input id="tname" type="text" autocomplete="off"></div>
    <p id="tr-help">Pick up an exercise (Space or Enter, or drag it), then drop it on the plan.</p>
    <div style="display:flex;gap:24px">
      <div>
        <button type="button" class="ex" aria-pressed="false" draggable="true" aria-describedby="tr-help">Stretching</button>
        <button type="button" class="ex" aria-pressed="false" draggable="true" aria-describedby="tr-help">Core work</button>
      </div>
      <button type="button" id="plan" style="min-width:200px;min-height:80px">Trainer plan (drop here)</button>
    </div>
    <p class="small">In the plan: <span id="plan-out">nothing yet</span></p>
    <button type="submit">Send plan</button>
  </form>
""", """
  let held = null;
  const chosen = [];
  const put = () => { if (!held) return; chosen.push(held.textContent.trim()); held.setAttribute('aria-pressed', 'false'); held.disabled = true; held = null;
    document.getElementById('plan-out').textContent = chosen.join(', '); };
  document.querySelectorAll('.ex').forEach((b) => {
    b.addEventListener('click', () => { document.querySelectorAll('.ex').forEach((o) => o.setAttribute('aria-pressed', 'false')); held = b; b.setAttribute('aria-pressed', 'true'); });
    b.addEventListener('dragstart', () => { held = b; });
  });
  const plan = document.getElementById('plan');
  plan.addEventListener('click', put);
  plan.addEventListener('dragover', (e) => e.preventDefault());
  plan.addEventListener('drop', (e) => { e.preventDefault(); put(); });
  Bench.wire(document.getElementById('tr'), () => {
    const f = { name: Bench.val('tname'), exercises: chosen.join(', ') };
    if (!f.name || !chosen.length) return 'Enter your name and add at least one exercise.';
    return f;
  }, 'Plan sent');
""")


if __name__ == "__main__":
    market()
    housing()
    gym()
