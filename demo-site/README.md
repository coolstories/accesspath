# Harbor Clinic: controlled demonstration website

A fictional clinic booking site built to demonstrate AccessPath. It is **not a
real clinic**; a banner on every page says so. Static HTML/CSS/JS only: no
frameworks, no web fonts, no external requests. Booking state lives in
`sessionStorage` and nothing is sent anywhere.

## Serve it

```sh
cd demo-site
python -m http.server 8000
# open http://localhost:8000/
```

## Flow

`index.html` -> "Book an appointment" -> `book.html` (service radio cards,
clinician select, date, time slot, name, email) -> **Continue** -> review step
on the same page -> **Confirm booking** -> `confirm.html` with a reference
number (`HC-XXXXXX`). Continue is blocked until a date, a time slot, a name
and a valid email are given; errors are listed and focus moves to the first
problem.

## Ground truth: controls with NO visible focus indicator (the planted barriers)

All of these are native elements that are reachable and operable by keyboard;
only the focus indicator is missing (`outline: none`, with no other change on
focus).

| # | Control | Page | CSS rule |
|---|---------|------|----------|
| 1 | **Continue** button (`#continue`, `.btn-primary`) | book.html | `.btn-primary:focus { outline: none; }` |
| 1 | **Confirm booking** button (`#confirm`, `.btn-primary`) | book.html (review step) | same rule |
| 2 | **Time-slot chips** (`.slot` buttons: 9:00 ... 16:30; 10:00 and 15:00 are disabled, so not focusable) | book.html | `.slot:focus { outline: none; }` |
| 3 | **Header navigation links** (`.site-nav a`: Home, Services, Our clinicians, Visit us, Book online) | every page | `.site-nav a:focus { outline: none; }` (hover underline only) |

That is 3 barrier components: the primary button style (2 instances), the slot
chip style (10 focusable instances) and the header nav link style (5 instances
per page).

## Controls that are accessible (clear focus indicator)

- "Skip to content" link (first Tab stop on every page; 3px blue outline)
- "Harbor Clinic" logo link (3px outline)
- Home page "Book an appointment" / "See our services" buttons (`.btn-accent`, `.btn-ghost`; 3px outline)
- Service radio cards (visually hidden native radios; the card label gets a 3px blue ring; arrow keys change the choice)
- Clinician `<select>`, date input, name and email inputs (blue border plus 3px ring, via `:focus` and `:focus-within`)
- "Back to edit" button on the review step (`.btn-secondary`; 3px outline)
- "Back to home" on confirm.html (`.btn-secondary`)
- Footer links (default browser focus ring)

No keyboard traps; tab order follows visual order.
