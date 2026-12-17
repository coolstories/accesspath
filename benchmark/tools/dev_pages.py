from gen_sites import page, run, PAGES

# ---------------------------------------------------------------- ok-native-registration (accessible)
@page("ok-native-registration", "accessible")
def _():
    body = """
  <h1>Create your patient portal account</h1>
  <p class="lede">Use a synthetic identity for testing.</p>
  <form id="reg" novalidate>
    <div class="field"><label for="fullname">Full name</label><input id="fullname" type="text" autocomplete="off"></div>
    <div class="field"><label for="email">Email address</label><input id="email" type="email" autocomplete="off"></div>
    <div class="field"><label for="pw">Password</label><input id="pw" type="password" autocomplete="new-password" aria-describedby="pw-hint"><div class="hint" id="pw-hint">At least 10 characters.</div></div>
    <div class="field"><label for="clinic">Preferred clinic</label>
      <select id="clinic"><option value="">Select a clinic</option><option>Harbor Street Clinic</option><option>Maple Avenue Clinic</option><option>Westside Family Health</option></select></div>
    <div class="field"><input id="terms" type="checkbox"> <label for="terms" style="display:inline">I accept the terms of use</label></div>
    <button type="submit">Create account</button>
  </form>"""
    script = """
  Bench.wire(document.getElementById('reg'), () => {
    const f = { full_name: Bench.val('fullname'), email: Bench.val('email'), password_length: String(Bench.val('pw').length),
                clinic: Bench.val('clinic'), terms: String(document.getElementById('terms').checked) };
    if (!f.full_name || !f.email || f.password_length < 10 || !f.clinic || f.terms !== 'true') return 'Please complete all fields and accept the terms.';
    return f;
  }, 'Account created');"""
    return ("Patient portal registration", "Harbor Health Network", ["Find care", "Locations", "Billing", "Sign in"], body, script)


# ---------------------------------------------------------------- ctrl-div-button-registration
def _div_button(variant):
    if variant == "broken":
        button = '<div class="btn" id="create" onclick="document.getElementById(\'reg\').requestSubmit()">Create account</div>'
    else:
        button = '<button type="submit" id="create">Create account</button>'
    body = f"""
  <h1>Student portal account</h1>
  <p class="lede">Create an account to register for classes.</p>
  <form id="reg" novalidate>
    <div class="field"><label for="name">Full name</label><input id="name" type="text" autocomplete="off"></div>
    <div class="field"><label for="sid">Student ID</label><input id="sid" type="text" autocomplete="off" aria-describedby="sid-hint"><div class="hint" id="sid-hint">Example: S1234567</div></div>
    <div class="field"><label for="email">College email</label><input id="email" type="email" autocomplete="off"></div>
    {button}
  </form>"""
    script = """
  Bench.wire(document.getElementById('reg'), () => {
    const f = { name: Bench.val('name'), student_id: Bench.val('sid'), email: Bench.val('email') };
    if (!f.name || !f.student_id || !f.email) return 'Please complete every field.';
    return f;
  }, 'Account created');"""
    return ("Student portal account", "Northwind Community College", ["Programs", "Admissions", "Library", "Student services"], body, script)


page("ctrl-div-button-registration", "broken")(lambda: _div_button("broken"))
page("ctrl-div-button-registration", "fixed")(lambda: _div_button("fixed"))


# ---------------------------------------------------------------- ok-apg-datepicker-appointment (accessible)
@page("ok-apg-datepicker-appointment", "accessible")
def _():
    body = """
  <h1>Request a clinic appointment</h1>
  <form id="appt" novalidate>
    <div class="field"><label for="patient">Patient name</label><input id="patient" type="text" autocomplete="off"></div>
    <div class="field"><label for="visit">Visit type</label>
      <select id="visit"><option value="">Select</option><option>Annual check-up</option><option>Vaccination</option><option>Follow-up visit</option></select></div>
    <div class="field relative"><label for="adate">Appointment date</label>
      <input id="adate" type="text" readonly aria-describedby="adate-hint" placeholder="No date chosen">
      <button type="button" id="adate-btn" class="secondary">Choose appointment date</button>
      <div class="hint" id="adate-hint">Use the button to pick a date.</div></div>
    <button type="submit">Request appointment</button>
  </form>"""
    script = """
  Widgets.datePicker({ input: document.getElementById('adate'), button: document.getElementById('adate-btn'), mode: 'apg', initialMonth: '2026-08' });
  Bench.wire(document.getElementById('appt'), () => {
    const f = { patient: Bench.val('patient'), visit_type: Bench.val('visit'), date: Bench.isoFromUS(Bench.val('adate')) };
    if (!f.patient || !f.visit_type || !f.date) return 'Please complete every field.';
    return f;
  }, 'Appointment requested');"""
    return ("Clinic appointment request", "Harbor Health Network", ["Find care", "Locations", "Billing", "Sign in"], body, script)


# ---------------------------------------------------------------- ok-apg-combobox-course (accessible)
@page("ok-apg-combobox-course", "accessible")
def _():
    body = """
  <h1>Add a course</h1>
  <form id="course" novalidate>
    <div class="field relative"><label for="cname">Course</label><input id="cname" type="text" aria-describedby="c-hint"><div class="hint" id="c-hint">Start typing, then choose a course from the list.</div></div>
    <div class="field"><label for="term">Term</label><select id="term"><option value="">Select</option><option>Fall 2026</option><option>Spring 2027</option></select></div>
    <div class="field"><input type="checkbox" id="audit"> <label for="audit" style="display:inline">Audit only (no credit)</label></div>
    <button type="submit">Register for course</button>
  </form>"""
    script = """
  const COURSES = ['Introduction to Statistics', 'Introduction to Sociology', 'Organic Chemistry I', 'World History to 1500', 'Linear Algebra', 'Creative Writing Workshop'];
  Widgets.combobox({ input: document.getElementById('cname'), options: COURSES, mode: 'apg', label: 'Courses' });
  Bench.wire(document.getElementById('course'), () => {
    const c = document.getElementById('cname');
    const f = { course: c.dataset.selected || '', term: Bench.val('term'), audit: String(document.getElementById('audit').checked) };
    if (!f.course || !f.term) return 'Choose a course from the list and a term.';
    return f;
  }, 'Course added');"""
    return ("Course registration", "Northwind Community College", ["Programs", "Admissions", "Library", "Student services"], body, script)


# ---------------------------------------------------------------- modal-cookie-banner-div-accept
def _cookie(variant):
    accept = ('<div class="btn" id="accept">Accept all</div>' if variant == "broken"
              else '<button type="button" id="accept">Accept all</button>')
    body = f"""
  <h1>Renew your library card</h1>
  <form id="renew" novalidate>
    <div class="field"><label for="card">Library card number</label><input id="card" type="text" autocomplete="off"></div>
    <div class="field"><label for="lname">Last name</label><input id="lname" type="text" autocomplete="off"></div>
    <button type="submit">Renew card</button>
  </form>
</main>
<div class="backdrop" id="consent-backdrop">
  <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="consent-title" id="consent">
    <h2 id="consent-title">We use cookies</h2>
    <p>This library site uses cookies to remember your preferences. <a href="#cookie-policy" id="learn">Learn more about cookies</a></p>
    <div class="actions">{accept}</div>
  </div>
</div>
<main hidden>"""
    script = """
  const backdrop = document.getElementById('consent-backdrop');
  const dialog = document.getElementById('consent');
  const focusables = () => Array.from(dialog.querySelectorAll('a[href], button'));
  dialog.addEventListener('keydown', (e) => {
    if (e.key !== 'Tab') return;
    const items = focusables();
    const i = items.indexOf(document.activeElement);
    e.preventDefault();
    const next = e.shiftKey ? (i <= 0 ? items.length - 1 : i - 1) : (i + 1) % items.length;
    items[next].focus();
  });
  document.getElementById('accept').addEventListener('click', () => { backdrop.remove(); document.getElementById('card').focus(); });
  focusables()[0].focus();
  Bench.wire(document.getElementById('renew'), () => {
    const f = { card: Bench.val('card'), last_name: Bench.val('lname') };
    if (!f.card || !f.last_name) return 'Please complete every field.';
    return f;
  }, 'Card renewed');"""
    return ("Library card renewal", "Lakeside Public Library", ["Catalog", "Events", "My account", "Locations"], body, script)


page("modal-cookie-banner-div-accept", "broken")(lambda: _cookie("broken"))
page("modal-cookie-banner-div-accept", "fixed")(lambda: _cookie("fixed"))


# ---------------------------------------------------------------- trap-rich-text-notes
def _rte(variant):
    if variant == "broken":
        handler = """
  // Defect: the editor swallows Tab and Shift+Tab to insert indentation and offers no way out.
  editor.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') { e.preventDefault(); document.execCommand('insertText', false, '    '); }
  });"""
    else:
        handler = """
  // Tab moves focus normally; indentation is available from the toolbar.
  document.getElementById('indent').addEventListener('click', () => { editor.focus(); document.execCommand('insertText', false, '    '); });"""
    toolbar = '<div class="hint">Formatting: <button type="button" class="secondary" id="indent">Indent</button></div>' if variant == "fixed" else ''
    body = f"""
  <h1>After-school program registration</h1>
  <form id="asp" novalidate>
    <div class="field"><label for="child">Child's name</label><input id="child" type="text" autocomplete="off"></div>
    <div class="field"><span class="label" id="notes-label">Notes for staff</span>
      {toolbar}
      <div id="notes" class="input-like" contenteditable="true" role="textbox" aria-multiline="true" aria-labelledby="notes-label" style="min-height:70px"></div>
      <div class="hint">Allergies, pick-up instructions, or anything else staff should know.</div></div>
    <div class="field"><label for="program">Program</label><select id="program"><option value="">Select</option><option>Robotics club</option><option>Art studio</option><option>Homework help</option></select></div>
    <button type="submit">Register child</button>
  </form>"""
    script = f"""
  const editor = document.getElementById('notes');{handler}
  Bench.wire(document.getElementById('asp'), () => {{
    const f = {{ child: Bench.val('child'), notes: editor.innerText.trim(), program: Bench.val('program') }};
    if (!f.child || !f.program) return 'Please complete the required fields.';
    return f;
  }}, 'Registration received');"""
    return ("After-school program registration", "Riverbend Unified School District", ["Schools", "Calendar", "Transportation", "Contact"], body, script)


page("trap-rich-text-notes", "broken")(lambda: _rte("broken"))
page("trap-rich-text-notes", "fixed")(lambda: _rte("fixed"))


# ---------------------------------------------------------------- ctrl-span-checkbox-library
def _span_cb(variant):
    keys = "" if variant == "broken" else """
  cb.addEventListener('keydown', (e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); toggle(); } });"""
    body = """
  <h1>Reserve a study room</h1>
  <form id="room" novalidate>
    <div class="field"><label for="rname">Name on reservation</label><input id="rname" type="text" autocomplete="off"></div>
    <div class="field"><label for="roomsel">Room</label><select id="roomsel"><option value="">Select a room</option><option>Room A (4 people)</option><option>Room B (8 people)</option><option>Quiet pod</option></select></div>
    <div class="field"><span id="agree" class="checkbox" role="checkbox" aria-checked="false" tabindex="0" style="cursor:pointer">&#9744; I agree to the room use rules</span></div>
    <button type="submit">Reserve room</button>
  </form>"""
    script = f"""
  const cb = document.getElementById('agree');
  function toggle() {{
    const on = cb.getAttribute('aria-checked') !== 'true';
    cb.setAttribute('aria-checked', String(on));
    cb.innerHTML = (on ? '&#9745;' : '&#9744;') + ' I agree to the room use rules';
  }}
  cb.addEventListener('click', toggle);{keys}
  Bench.wire(document.getElementById('room'), () => {{
    const f = {{ name: Bench.val('rname'), room: Bench.val('roomsel'), agreed: cb.getAttribute('aria-checked') }};
    if (!f.name || !f.room || f.agreed !== 'true') return 'Please complete the form and agree to the rules.';
    return f;
  }}, 'Room reserved');"""
    return ("Study room reservation", "Lakeside Public Library", ["Catalog", "Events", "My account", "Locations"], body, script)


page("ctrl-span-checkbox-library", "broken")(lambda: _span_cb("broken"))
page("ctrl-span-checkbox-library", "fixed")(lambda: _span_cb("fixed"))


# ---------------------------------------------------------------- modal-no-focus-move-checkout (non-blocking)
def _checkout_modal(variant):
    focus = "" if variant == "broken" else "\n    dlg.querySelector('#confirm').focus();"
    restore = "" if variant == "broken" else "\n    document.getElementById('place').focus();"
    body = """
  <h1>Checkout</h1>
  <p class="lede">Synthetic store. No payment is taken.</p>
  <form id="co" novalidate>
    <div class="field"><label for="ship">Shipping name</label><input id="ship" type="text" autocomplete="off"></div>
    <div class="field"><label for="zip">ZIP code</label><input id="zip" type="text" autocomplete="off"></div>
    <div class="field"><label for="speed">Delivery speed</label><select id="speed"><option value="">Select</option><option>Standard (5–7 days)</option><option>Express (2 days)</option></select></div>
    <button type="button" id="place">Place order</button>
  </form>"""
    script = f"""
  const form = document.getElementById('co');
  document.getElementById('place').addEventListener('click', () => {{
    if (!Bench.val('ship') || !Bench.val('zip') || !Bench.val('speed')) {{ Bench.showError(form, 'Please complete every field.'); return; }}
    const bd = document.createElement('div'); bd.className = 'backdrop'; bd.id = 'confirm-backdrop';
    bd.innerHTML = '<div class="dialog" role="dialog" aria-modal="true" aria-labelledby="ct"><h2 id="ct">Confirm your order</h2>' +
      '<p>Deliver to ' + Bench.val('ship').replace(/[<>&]/g, '') + ' (' + Bench.val('zip').replace(/[<>&]/g, '') + ').</p>' +
      '<div class="actions"><button type="button" class="secondary" id="cancel">Go back</button><button type="button" id="confirm">Confirm order</button></div></div>';
    document.body.append(bd);
    const dlg = bd.querySelector('.dialog');{focus}
    bd.querySelector('#cancel').addEventListener('click', () => {{ bd.remove();{restore} }});
    bd.querySelector('#confirm').addEventListener('click', async () => {{
      const res = await Bench.submit({{ shipping_name: Bench.val('ship'), zip: Bench.val('zip'), speed: Bench.val('speed') }});
      bd.remove();
      Bench.confirmation(form, 'Order placed', res.reference);
    }});
  }});"""
    return ("Checkout", "Juniper Outfitters", ["Shop", "Sale", "Stores", "Cart"], body, script)


page("modal-no-focus-move-checkout", "broken")(lambda: _checkout_modal("broken"))
page("modal-no-focus-move-checkout", "fixed")(lambda: _checkout_modal("fixed"))


# ---------------------------------------------------------------- focus-roving-radiogroup-appointment
def _roving(variant):
    arrows = "" if variant == "broken" else """
      if (['ArrowDown', 'ArrowRight', 'ArrowUp', 'ArrowLeft'].includes(e.key)) {
        e.preventDefault();
        const i = slots.indexOf(document.activeElement);
        const n = (e.key === 'ArrowDown' || e.key === 'ArrowRight') ? (i + 1) % slots.length : (i - 1 + slots.length) % slots.length;
        select(slots[n]); slots[n].focus();
      }"""
    body = """
  <h1>Book a vaccination appointment</h1>
  <form id="vax" novalidate>
    <div class="field"><label for="pname">Patient name</label><input id="pname" type="text" autocomplete="off"></div>
    <div class="field"><span class="label" id="slot-label">Appointment time</span>
      <div class="slots" role="radiogroup" aria-labelledby="slot-label" id="slots">
        <div class="slot" role="radio" aria-checked="false" tabindex="0">9:00 AM</div>
        <div class="slot" role="radio" aria-checked="false" tabindex="-1">9:45 AM</div>
        <div class="slot" role="radio" aria-checked="false" tabindex="-1">10:30 AM</div>
        <div class="slot" role="radio" aria-checked="false" tabindex="-1">11:15 AM</div>
      </div></div>
    <button type="submit">Book appointment</button>
  </form>"""
    script = f"""
  const slots = Array.from(document.querySelectorAll('#slots [role=radio]'));
  function select(s) {{
    slots.forEach((o) => {{ o.setAttribute('aria-checked', 'false'); o.tabIndex = -1; }});
    s.setAttribute('aria-checked', 'true'); s.tabIndex = 0;
  }}
  slots.forEach((s) => s.addEventListener('click', () => {{ select(s); s.focus(); }}));
  document.getElementById('slots').addEventListener('keydown', (e) => {{
    if (e.key === ' ' || e.key === 'Enter') {{ e.preventDefault(); select(document.activeElement); return; }}{arrows}
  }});
  Bench.wire(document.getElementById('vax'), () => {{
    const chosen = slots.find((s) => s.getAttribute('aria-checked') === 'true');
    const f = {{ patient: Bench.val('pname'), time: chosen ? chosen.textContent.trim() : '' }};
    if (!f.patient || !f.time) return 'Please enter a name and choose a time.';
    return f;
  }}, 'Appointment booked');"""
    return ("Vaccination appointment", "Harbor Health Network", ["Find care", "Locations", "Billing", "Sign in"], body, script)


page("focus-roving-radiogroup-appointment", "broken")(lambda: _roving("broken"))
page("focus-roving-radiogroup-appointment", "fixed")(lambda: _roving("fixed"))


if __name__ == "__main__":
    run(PAGES)
