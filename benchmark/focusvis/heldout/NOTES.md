# focusvis held-out set: construction notes

32 pages (`hv-01` to `hv-32`) and 143 labelled tab stops. The set was written before any detector was run on it. Its first result is to be reported unchanged.

| class | controls |
|---|---|
| visible | 58 (40.6%) |
| missing | 53 (37.1%) |
| insufficient | 20 (14.0%) |
| obscured | 12 (8.4%) |

## How the labels were checked

Labels come from the CSS as written. I also checked them with a throwaway script, which is not part of the set. For each control it reached the control with real Tab presses and took a screenshot after a 700 ms settle. It then blurred the control and took a second screenshot. It compared the two screenshots pixel by pixel (WCAG relative-luminance contrast of each changed pixel). The script froze animations and timers and hid the caret, and the page did not scroll between the two shots. For obscured controls it also sampled `elementFromPoint` at 9 points across the control.

What the check found:

- **visible**: at least 70 changed pixels with contrast of 3:1 or more, in every case. The highest contrast per control ran from 3.5:1 to 19.7:1.
- **missing**: 0 changed pixels, with three exceptions. Native `<select>` elements in hv-01 and hv-06 had 8 to 42 pixels of renderer noise at 1.01:1, and the hv-32 text field had a 1.06:1 change. The `accept` entries below cover these.
- **insufficient**: all changes stayed at or below 1.28:1 (most are 1.03 to 1.18).
- **obscured**: 9/9 sample points land on the covering element. The page does not scroll when the control is focused, because the control is already inside the viewport or scroller rectangle.

`check_truth.py` checks structure only: selectors are unique, every Tab stop is labelled, and every labelled control is reachable.

## Assumptions

- Chromium, viewport 1280x720 or wider. Every page fits in 1000x680 CSS px. Obscuring never depends on viewport height: the coverings are absolutely positioned inside fixed-size boxes, are fixed headers sitting over content at the top of the page, or are sticky bars inside fixed-height scrollers.
- Labels describe the page as served, after `load` and with real keyboard Tab focus, so `:focus-visible` matches.
- Every obscured control has its own clear indicator (an outline of 2 px or more), so the only thing wrong with it is being covered. Each covering element extends at least 10 px past the control plus its outline on every side.
- In the "missing" class, text-entry fields are limited to two controls. Chromium draws a blinking caret in a focused text field, and it is arguable whether a caret counts. Both of those fields carry `accept: [insufficient]`. No text field is labelled insufficient or obscured, and every other text field has a strong author indicator.

## Scenarios

**hv-01: Outdoor clothing product page (light).** "Size guide" has no author focus CSS, so it gets the browser's default ring: visible. The quantity `<select>` has `outline:none` and no other rule: missing. Measured change is 8 px at 1.01:1, which is renderer noise, hence `accept: [insufficient]`. "Add to cart" shows a two-colour box-shadow ring on `:focus-visible`: visible. "Add to wishlist" has `outline:none`: missing.

**hv-02: Council parking-permit start page.** Both breadcrumb links have `outline:none` and nothing else: missing. "Start now" turns yellow with black text and a black underline-shadow on focus: visible. "Contact us" in the footer gets a 1 px `#ececec` outline on white, 1.18:1: insufficient.

**hv-03: Dark SaaS analytics dashboard, with a clock ticking every second.** The three sidebar links (Overview, Funnels, Billing) have `outline:none` and are styled only on `:hover`, so keyboard focus changes nothing: missing. "New project" gets a 2 px `#7aa2ff` outline on `:focus-visible`: visible. The clock text changes every second and is unrelated to focus.

**hv-04: Regional news homepage, with a continuously scrolling ticker.** The page sets `a{outline:none}`. World and Business match `.sections > a:focus`, which adds a thick red underline and a colour change: visible. Sport looks identical, but it is wrapped in a `<span>` so the child-combinator rule does not match: missing (a look-alike). The round Share and Copy link icon buttons have `outline:none`: missing.

**hv-05: Credit-union online-banking sign-in.** Customer ID and Password change border colour to navy and add a 3 px halo: visible. "Remember my Customer ID" is a visually hidden native checkbox, and focus only shifts its drawn box border from `#c9d1db` to `#c1c9d4` (1.08:1): insufficient. "Log in" changes background from `#0b3d91` to `#0c3f95` (1.03:1): insufficient. "Forgot your password?" has `outline:none`: missing.

**hv-06: Airline flight search.** The From and To selects have `outline:none`: missing. They show the same tiny renderer noise as hv-01 (42 px at 1.01:1), so each has `accept: [insufficient]`. The Departure text field has `outline:none` and no other change: missing, with `accept: [insufficient]` for the caret (see assumptions). "Search flights" draws a 3 px white bar through `::after` on `:focus-visible` (3.5:1 on orange): visible, via a pseudo-element.

**hv-07: Health portal appointments.** The Dr. Okafor card has `.appt:focus-within`, which adds a teal border and halo when its "Reschedule" button is focused: visible, via the parent container. The Dr. Lindqvist card looks the same, but its class (`.visit`) has no `:focus-within` rule, so "Join details" is missing (a look-alike). "Message your care team" is underlined only on `:hover`: missing. "View lab results" is a box-shadow ring with a 250 ms transition: visible once the transition settles.

**hv-08: Developer docs (all visible).** The Version select, the Copy button and the "Next" link have no author focus CSS, so all three get the browser default ring: visible.

**hv-09: Dark streaming browse page.** "Play" has `outline:none`: missing. The four genre chips look identical, and all have `.chip:focus{outline:none}`. Drama and Comedy are `<button>` elements and match `button.chip:focus-visible`, which adds a gold outline: visible. Documentary and Kids are `<a>` elements and match no restoring rule: missing (look-alikes).

**hv-10: Grocery category tiles.** Each tile button fills a `190x130` wrapper with `overflow:hidden`. The button's `:focus-visible` outline is drawn 3 px outside its border box, so the wrapper clips all of it, and nothing else changes: missing for all three tiles (measured 0 px). "See all categories" gets the default ring: visible.

**hv-11: Note-app settings with a roving-tabindex listbox.** Only the selected option ("System", `tabindex=0`) is a Tab stop. Options have `outline:none`, and the selected styling is the same focused or not: missing. The other options are reachable only with arrow keys and are not labelled. "Save changes" gets a box-shadow ring: visible. "Reset to defaults" gets a 1 px `#f1f1f4` outline on white (1.13:1): insufficient.

**hv-12: News site with a sticky 112 px masthead. The page opens at its "Latest" section.** On `load` the script calls `#latest.scrollIntoView()`, which lands the page at scrollY 752. This leaves the first two live-blog links (y 11 to 28 and 51 to 68 in the viewport) under the sticky masthead. Both are inside the viewport, so focusing them does not scroll. Both have a 2 px red outline, all of it under the masthead: obscured. Chromium starts sequential navigation from the scrolled-to position, so these two are the first Tab stops; the masthead controls are reached after wrapping. "Search" (in the masthead) has `outline:none`: missing. "Home" (in the masthead) gets an underline: visible. "Energy price cap" gets an underline and turns red: visible. "Libraries win reprieve" changes colour from `#1a1a1a` to `#222` (1.12:1): insufficient. If a tool resets scroll to the top before tabbing, it is no longer testing the page as served.

**hv-13: Accounting invoice list in a 360 px scroller with a sticky 100 px totals bar (bottom).** Only overdue rows have a "Send reminder" link. INV-2042 gets a 2 px outline: visible. INV-2044 is the same link without the `.rm` class, so it has no rule: missing (a look-alike). INV-2047 and INV-2048 sit at scroller y 276 to 296 and 320 to 340, entirely under the sticky bar (y 260 to 360). They are fully inside the scrollport, so focusing them does not scroll, and their outlines are under the bar too: obscured. "Archive paid" gets a 2 px `#0052cc` box-shadow: visible. "Export CSV" has `outline:none`: missing.

**hv-14: Courier support page with an open chat panel.** "Help centre" gets a background and text inversion: visible. "Contact sales" and "System status" are in an aside at (600,240). The non-modal chat panel at (570,170, 360x420, opaque, z-index 10) completely covers that aside: obscured, even though both links have 2 px outlines. In the panel, "Minimise chat" gets a 1 px `#2a2a2a` outline on a `#222` header (1.11:1): insufficient. The message field turns its border blue: visible. "Send" has `outline:none`: missing.

**hv-15: County water-bill page with a fixed header that grew taller.** The header is fixed and 132 px tall (a 44 px closure alert plus an 88 px bar), but the body has only `padding-top:72px`. The breadcrumb links therefore sit at y 81 to 98, under the header. They are in the viewport, so focus does not scroll. Their 3 px amber outline (to about y 102) is covered as well: obscured. "Services" inverts to white: visible. "Sign in" has `outline:none`: missing. "View payment options" gets a 1 px `#eef1f4` outline (1.11:1): insufficient.

**hv-16: Rental search with an open Filters dropdown.** The sort links are fixed-width 90 px boxes at x 80, 170 and 260 inside the results box. The non-modal filters panel starts at x 125 and is 300 px wide. "Price" is covered on its right half only, so the left half of its 2 px outline and its text stay visible: visible (partly covered is not obscured). "Newest" and "Size", outlines included, are fully covered: obscured. In the panel, "Pets allowed" has `outline:none`: missing. "Off-street parking" gets a 1 px `#f2f2f2` outline (1.12:1): insufficient. "Apply filters" gets a box-shadow ring: visible.

**hv-17: Dark bank accounts page (all visible).** The account select border turns from slate to amber `#fbbf24`. "Transfer money" gets a teal ring. "Statements" turns to a light background with dark text. All three are visible.

**hv-18: Bakery reviews built from web components (open shadow DOM).** "Read all 312 reviews" (light DOM) gets a 1 px `#f3efe9` outline on cream (1.08:1): insufficient. `<review-actions>` has "Helpful (24)" and "Report" in its shadow root, with `outline:none` in the shadow stylesheet: missing. `<promo-card>` has "Claim offer" with a 3 px `#ffd99a` outline on `:focus-visible`: visible. The selectors rely on Playwright CSS piercing open shadow roots.

**hv-19: Bookshop checkout with a same-origin `srcdoc` payment iframe.** The two frame controls carry `frame: 'iframe[title="Secure payment"]'`, and their selectors are evaluated inside that frame. "Back to basket" has `outline:none`: missing. "Card number" (in the frame, no author focus CSS) gets the default input ring: visible. "Pay £24.98" (in the frame) has `outline:none`: missing. "Problems paying?" gets a 1 px `#f2f2f2` outline (1.12:1): insufficient.

**hv-20: Plan picker with visually hidden radios and checkbox (opacity 0, 1x1).** Billing group: the checked radio "Annual" is the Tab stop, and `.bill input:focus-visible + label` puts a white and `#b45309` ring around its pill label (5.0:1): visible, via the label. Support group: the checked "Standard" radio is the Tab stop, and no label rule exists: missing. "Add guided onboarding" changes its label text from `#505050` to `#4a4a4a` (1.10:1): insufficient. "Continue to payment" gets a box-shadow ring: visible.

**hv-21: Newsletter email preferences (sparse).** The three native checkboxes have `outline:none`: missing. "Update preferences" turns from white with dark text to dark with white text: visible, via background. "Unsubscribe from all emails" gets a 1 px dotted `#e3e3e3` outline (1.28:1): insufficient.

**hv-22: Rail trip summary (all visible).** "Change seats" gets an underline and turns dark navy. "Add luggage" gets a 3 px navy outline on `:focus-visible`. The ticket-type select has `outline:none`, but its wrapper's `:focus-within` adds a navy border and a light-blue halo. All three are visible.

**hv-23: Dev-tools pricing table with transitions on the indicators.** "Start free" gets a 3 px `#0057ff` box-shadow with a 0.3 s transition: visible. "Start 14-day trial" starts with a transparent outline that fades to `#0057ff` over 0.3 s: visible. "Compare all features" fades to blue and gains an underline over 0.4 s: visible. For all three, the indicator is present once the transition finishes; a tool that samples immediately after Tab may see a partial frame. "Contact sales" changes background from `#fafafa` to `#f5f5f5` over 0.3 s (1.05:1): insufficient.

**hv-24: Dark crypto trading panel, with the price updating every 700 ms and a pulsing dot.** "Price alerts" gets a 1 px `#1f2630` outline on `#161b22` (1.14:1): insufficient. The timeframe tabs use roving tabindex, and only the selected "1D" is a Tab stop; it gets a 2 px gold outline: visible. "Buy BTC" and "Sell BTC" have `outline:none`: missing.

**hv-25: Hobby forum thread.** Both "Reply" links are styled only on `:hover`: missing. The comment textarea turns its border dark brown and its background cream: visible. "Post comment" gets a `rgba(0,0,0,.05)` 1 px shadow on a brown button (1.12:1): insufficient.

**hv-26: Government date-of-move question.** The Day, Month and Year fields get a 3 px yellow outline plus a black inset: visible. "Continue" changes background from `#00703c` to `#006c3a` (1.06:1): insufficient. "Save and come back later" has `outline:none`: missing.

**hv-27: Dark health portal medications (all visible).** "Request refill" gets a 2 px `#8ab4f8` outline. "Pharmacy details" turns to a light-blue background. The reminder-time select keeps the browser default ring under `color-scheme: dark`. All three are visible (measured 6.97 to 10.19:1).

**hv-28: Dark boutique-hotel page with a consent card over the footer.** "Check availability" has `outline:none`: missing. The footer links are fixed-width 120 px boxes at x 0, 120 and 240. The non-modal consent card covers x 70 to 400 and y -10 to 180 relative to the footer. "Accessibility" is only partly covered, and its left part with the outline stays visible: visible. "Careers" and "Press" are fully covered, outlines included: obscured. In the card, "Accept all" gets a two-colour ring: visible. "Settings" has `outline:none`: missing.

**hv-29: Checkout order review.** The two "?" fee-info icons are `span[role=button][tabindex=0]` with `outline:none`: missing. The promo-code field turns its border dark and adds a 1 px dark shadow: visible. "Apply" changes only `cursor` on `:focus`, which shows nothing without a mouse: missing. "Add gift wrap" gets a 1 px `#ececec` outline (1.18:1): insufficient. "Place order" gets a 3 px dark outline: visible.

**hv-30: SaaS marketing navigation (look-alike links).** All nav items have `outline:none`. Product and Customers (class `u`) gain a 2 px underline and darken: visible. Docs (class `d`) is styled only on `:hover`: missing. "Pricing" is a `<button>` styled like the links, with no focus rule: missing. "Log in" changes colour from `#222` to `#2b2b2b` (1.13:1): insufficient. "Sign up free" gets a box-shadow ring: visible.

**hv-31: Dark smart-home panel.** "Scenes" gets a 2 px `#9cc3ff` ring: visible. The brightness range has `outline:none`, and the thumb does not change: missing (measured 0 px). The floor-lamp switch (`role=switch` button) has `outline:none`: missing. The minus and plus thermostat buttons get a 1 px `#333a44` outline next to a `#2b313a` tile (1.12:1): insufficient.

**hv-32: Public library catalogue search (sparse).** The search field has `outline:none`; the only changes are the caret and a 1.06:1 rendering shift, so it is labelled missing with `accept: [insufficient]`. "Search" changes background only on `:hover`: missing. "Advanced search" gets the default ring: visible.

## Uses of `accept`

There are 5 in total, all `[insufficient]` on a `missing` control:

- the hv-01 quantity select;
- the hv-06 From and To selects;
- the hv-06 Departure field;
- the hv-32 catalogue search field.

For the selects, the author removed the outline and added nothing, but Chromium repaints a few pixels at 1.01:1. A pixel-based tool can fairly call that "a change that is very hard to perceive". For the text fields, the only change is the caret.
