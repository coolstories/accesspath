"""Generator for the multi-page exploration portals (DEVELOPMENT split, authored for Phase 2).

Each portal is a small synthetic site whose home page links to workflow pages (some reused
from the task benchmark, some new) plus informational pages. Some portals also contain an
accessible *alternative* page for a blocked workflow, with a documented trade-off (fewer
choices, a fee, or a delay), so that consequence quantification has something real to measure.

Run: python3 benchmark/tools/portal_pages.py
"""

from pathlib import Path

SITES = Path(__file__).resolve().parents[1] / "sites"

SHELL = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title} (synthetic test site)</title>
<link rel="stylesheet" href="/sites/_shared/bench.css">
<script src="/sites/_shared/bench.js"></script>
</head>
<body>
<header class="site-header">
  <span class="brand">{brand}</span>
  <nav aria-label="Main">{nav}</nav>
</header>
<main>
{body}
</main>
<footer class="site-footer">This is a synthetic test site for accessibility research. No real services are offered.</footer>
<script>
{script}
</script>
</body>
</html>
"""


def write(portal: str, page: str, title: str, brand: str, nav: list[tuple[str, str]], body: str, script: str = "") -> None:
    d = SITES / portal
    d.mkdir(parents=True, exist_ok=True)
    links = "".join(f'<a href="{href}">{label}</a>' for label, href in nav)
    (d / f"{page}.html").write_text(SHELL.format(title=title, brand=brand, nav=links, body=body.strip("\n"),
                                                 script=script.strip("\n")))
    print("wrote", portal, page)


def card(title: str, text: str, href: str, link: str) -> str:
    return f'<section class="service"><h2>{title}</h2><p>{text}</p><p><a href="{href}">{link}</a></p></section>'


DISCLOSURE_OK = """
  const btn = document.getElementById('more-btn');
  const panel = document.getElementById('more-panel');
  btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') === 'true';
    btn.setAttribute('aria-expanded', String(!open));
    panel.hidden = open;
  });
"""

# ----------------------------------------------------------------------------- clinic

CLINIC = "Harbor Health Network"
CLINIC_NAV = [("Home", "/sites/portal-clinic/home"), ("About us", "/sites/portal-clinic/about")]


def clinic() -> None:
    write("portal-clinic", "home", "Patient services", CLINIC, CLINIC_NAV, """
  <h1>Patient services</h1>
  <p>Book care, manage your account and find information.</p>
  <button type="button" id="more-btn" aria-expanded="false" aria-controls="more-panel">More services</button>
  <ul id="more-panel" hidden>
    <li><a href="/sites/portal-clinic/billing">Billing questions</a></li>
  </ul>
""" + card("Vaccinations", "Choose an exact time for your vaccination online.",
           "/sites/focus-roving-radiogroup-appointment/broken", "Book a vaccination appointment")
         + card("Vaccination requests", "Prefer a form? Send a request and we will call you within 2 business days to confirm a time.",
                "/sites/portal-clinic/request", "Request a vaccination by form")
         + card("Follow-up visits", "Pick a date for a follow-up visit.", "/sites/ok-apg-datepicker-appointment/accessible",
                "Request a follow-up visit")
         + card("Your account", "Register for the patient portal.", "/sites/ok-native-registration/accessible",
                "Create a patient portal account"), DISCLOSURE_OK)
    write("portal-clinic", "about", "About us", CLINIC, CLINIC_NAV, """
  <h1>About Harbor Health Network</h1>
  <p>Harbor Health Network is a fictional clinic group used for testing. Opening hours: 8 AM to 6 PM.</p>
""")
    write("portal-clinic", "billing", "Billing questions", CLINIC, CLINIC_NAV, """
  <h1>Billing questions</h1>
  <p>Billing questions are answered by phone. This fictional network has no real billing office.</p>
""")
    write("portal-clinic", "request", "Request a vaccination", CLINIC, CLINIC_NAV, """
  <h1>Request a vaccination by form</h1>
  <p>Requests are confirmed by phone within 2 business days. Exact times cannot be chosen on this form.</p>
  <form id="req" novalidate>
    <div class="field"><label for="patient">Patient name</label><input id="patient" type="text" autocomplete="off"></div>
    <div class="field"><label for="tod">Preferred time of day</label>
      <select id="tod"><option value="">Choose…</option><option>Morning</option><option>Afternoon</option></select></div>
    <button type="submit">Send request</button>
  </form>
""", """
  Bench.wire(document.getElementById('req'), () => {
    const f = { patient: Bench.val('patient'), time_of_day: Bench.val('tod') };
    if (!f.patient || !f.time_of_day) return 'Please enter a name and a time of day.';
    return f;
  }, 'Request sent');
""")


# ----------------------------------------------------------------------------- school

SCHOOL = "Riverside Unified Schools"
SCHOOL_NAV = [("Home", "/sites/portal-school/home"), ("Calendar", "/sites/portal-school/calendar")]

# The "More links" toggle is a div that only responds to the mouse: keyboard users never reach
# the page it reveals. This is an exploration-level barrier (a state unreachable by keyboard).
DISCLOSURE_DIV = """
  const t = document.getElementById('more-toggle');
  const panel = document.getElementById('more-panel');
  t.addEventListener('click', () => { panel.hidden = !panel.hidden; });
"""


def school() -> None:
    write("portal-school", "home", "Family portal", SCHOOL, SCHOOL_NAV, """
  <h1>Family portal</h1>
  <p>Enroll students, register for programs and manage student accounts.</p>
  <div id="more-toggle" class="fake-link" style="cursor:pointer;color:#1f4fb5;text-decoration:underline">More links</div>
  <ul id="more-panel" hidden>
    <li><a href="/sites/portal-school/transport">School transport</a></li>
  </ul>
""" + card("Enrollment", "Enroll a new student online and pick a start date.",
           "/sites/form-datepicker-readonly-enrollment/broken", "Enroll a student")
         + card("Assisted enrollment", "Type the start date yourself. Assisted enrollments are processed in 5 business days instead of immediately.",
                "/sites/portal-school/enroll-assisted", "Use assisted enrollment")
         + card("After-school programs", "Register a child for an after-school club.", "/sites/trap-rich-text-notes/broken",
                "Register for after-school programs")
         + card("Courses", "Add a course for the coming term.", "/sites/ok-apg-combobox-course/accessible",
                "Register for a course"), DISCLOSURE_DIV)
    write("portal-school", "calendar", "School calendar", SCHOOL, SCHOOL_NAV, """
  <h1>School calendar</h1>
  <p>Fall term starts on September 14, 2026. All dates are fictional.</p>
""")
    write("portal-school", "transport", "School transport", SCHOOL, SCHOOL_NAV, """
  <h1>School transport</h1>
  <p>Bus routes are published each August. This is a fictional district.</p>
""")
    write("portal-school", "enroll-assisted", "Assisted enrollment", SCHOOL, SCHOOL_NAV, """
  <h1>Assisted enrollment</h1>
  <p>Assisted enrollments are reviewed by staff and processed in 5 business days.</p>
  <form id="enroll" novalidate>
    <div class="field"><label for="first">Student first name</label><input id="first" type="text" autocomplete="off"></div>
    <div class="field"><label for="last">Student last name</label><input id="last" type="text" autocomplete="off"></div>
    <div class="field"><label for="grade">Grade</label>
      <select id="grade"><option value="">Choose…</option><option>Kindergarten</option><option>Grade 1</option><option>Grade 2</option><option>Grade 3</option><option>Grade 4</option></select></div>
    <div class="field"><label for="start">Start date</label><input id="start" type="text" placeholder="YYYY-MM-DD" autocomplete="off"></div>
    <div class="field"><label for="gemail">Guardian email</label><input id="gemail" type="email" autocomplete="off"></div>
    <button type="submit">Submit enrollment</button>
  </form>
""", """
  Bench.wire(document.getElementById('enroll'), () => {
    const f = { first_name: Bench.val('first'), last_name: Bench.val('last'), grade: Bench.val('grade'),
                start_date: Bench.val('start'), guardian_email: Bench.val('gemail') };
    if (Object.values(f).some((v) => !v)) return 'Please complete every field.';
    if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(f.start_date)) return 'Enter the start date as YYYY-MM-DD.';
    return f;
  }, 'Enrollment received');
""")


# ----------------------------------------------------------------------------- library

LIBRARY = "Cedar Public Library"
LIBRARY_NAV = [("Home", "/sites/portal-library/home"), ("Hours", "/sites/portal-library/hours")]


def library() -> None:
    write("portal-library", "home", "Library services", LIBRARY, LIBRARY_NAV, """
  <h1>Library services</h1>
  <p>Reserve rooms and renew your library card online.</p>
""" + card("Study rooms", "Reserve any study room online, including the large rooms.",
           "/sites/ctrl-span-checkbox-library/broken", "Reserve a study room")
         + card("Staff-assisted room requests", "Ask staff to book a small room for you. A $2.00 processing fee applies; only Room A can be requested.",
                "/sites/portal-library/room-request", "Request a room from staff")
         + card("Library cards", "Renew an existing library card.", "/sites/modal-cookie-banner-div-accept/broken",
                "Renew your library card"))
    write("portal-library", "hours", "Opening hours", LIBRARY, LIBRARY_NAV, """
  <h1>Opening hours</h1>
  <p>Monday to Saturday, 9 AM to 8 PM. This is a fictional library.</p>
""")
    write("portal-library", "room-request", "Staff-assisted room request", LIBRARY, LIBRARY_NAV, """
  <h1>Request a room from staff</h1>
  <p>A $2.00 processing fee applies to staff-assisted bookings. Only Room A (4 people) can be requested here.</p>
  <form id="rr" novalidate>
    <div class="field"><label for="rname">Name on reservation</label><input id="rname" type="text" autocomplete="off"></div>
    <div class="field"><label for="rroom">Room</label>
      <select id="rroom"><option value="">Choose…</option><option>Room A (4 people) - $2.00 fee</option></select></div>
    <div class="field"><input id="ragree" type="checkbox"><label for="ragree">I agree to the room use rules</label></div>
    <button type="submit">Send room request</button>
  </form>
""", """
  Bench.wire(document.getElementById('rr'), () => {
    const f = { name: Bench.val('rname'), room: Bench.val('rroom'), agreed: String(document.getElementById('ragree').checked) };
    if (!f.name || !f.room || f.agreed !== 'true') return 'Please complete the form and agree to the rules.';
    return f;
  }, 'Room request sent');
""")


if __name__ == "__main__":
    clinic()
    school()
    library()
