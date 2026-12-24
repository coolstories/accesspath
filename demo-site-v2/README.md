# Millbrook Family Practice: controlled demonstration website (v2)

A fictional family-doctor practice booking site, built to demonstrate AccessPath. It is **not a real practice**. The grey strip at the top of every page and the footer both say so.

v2 replaces the look of `../demo-site/` (Harbor Clinic) with a plainer, slightly dated local-business style:
- Arial and Georgia;
- normal blue links;
- square buttons;
- dense practical copy: opening hours, address, insurance, cancellations, a cookie notice and footer links.

`../demo-site/` is unchanged, because the product benchmarks reference it.

Static HTML/CSS/JS only: no frameworks, no web fonts, no images, no external requests. Booking state lives in `sessionStorage`, and nothing is sent anywhere. `app.js` is the v1 script with a new storage key and reference prefix (`MB-`).

## Serve it

```sh
cd demo-site-v2
python -m http.server 8000
# open http://localhost:8000/book.html
```

## Flow

The booking flow:
1. `index.html` leads to `book.html`.
2. On `book.html`, choose the appointment type (radio), clinician (select), date, time slot, full name and email.
3. **Continue** opens a review step on the same page.
4. **Confirm booking** goes to `confirm.html`, which shows a reference number (`MB-XXXXXX`).

Continue is blocked until a date, a time slot, a name and a valid email are given. Errors are listed, and focus moves to the first problem.

## Ground truth: controls with NO visible focus indicator (the planted barriers)

Every one of these is a native element that is reachable and operable by keyboard. Only the focus indicator is missing: `outline: none`, with nothing else changing on focus. This is the same barrier set as v1.

| # | Control | Page | CSS rule |
|---|---------|------|----------|
| 1 | **Continue** button (`#continue`, `.btn-primary`) | book.html | `.btn-primary:focus { outline: none; }` |
| 1 | **Confirm booking** button (`#confirm`, `.btn-primary`) | book.html (review step) | same rule |
| 2 | **Time-slot buttons**: `.slot` 9:00, 9:30, 10:30, 11:00, 11:30, 14:00, 14:30, 15:30, 16:00, 16:30 (10:00 and 15:00 are disabled, so not focusable) | book.html | `.slot:focus { outline: none; }` |
| 3 | **Header navigation links** (`.site-nav a`: Home, About us, Services, Fees & insurance, Book online) | every page | `.site-nav a:focus { outline: none; }` (hover underline only) |

That makes 3 barrier components:
- the primary button style (2 instances);
- the time-slot style (10 focusable instances);
- the header nav link style (5 instances per page).

## Controls that are accessible (visible focus indicator)

All of these use the browser's default focus ring unless stated:
- "Skip to content" link: the first Tab stop. It appears on focus, with a 2px black border.
- Cookie notice links "Privacy & cookies" and the "OK" button.
- "Millbrook Family Practice" name link (masthead).
- Breadcrumb "Home" link.
- Appointment-type radios. Arrow keys change the choice.
- Clinician `<select>`, date input, Full name and Email inputs.
- Sidebar link "Fees for uninsured patients".
- "Back to edit" button on the review step.
- Footer links.

There are no keyboard traps, and the tab order follows the visual order.

## Tab order on book.html (from the top)

1. Skip to content
2. Privacy & cookies
3. OK
4. Millbrook Family Practice
5. Home, About us, Services, Fees & insurance, Book online (**no focus indicator**)
6. Home (breadcrumb)
7. Type of appointment (radio group)
8. Clinician
9. Date (one Tab stop per date segment in Chromium)
10. The time slots 9:00 to 16:30 (**no focus indicator**)
11. Full name
12. Email
13. Continue (**no focus indicator**)
14. The sidebar link, then the footer links
