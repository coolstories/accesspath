# focusvis-dev: construction notes

Labels assume Chromium driven by real Tab key presses (so `:focus-visible` matches), a 1280x800 viewport (every page is laid out to keep its labels at 1024x700 and up), and that the indicator is judged after transitions and smooth scrolling settle. Selectors containing ` >>> ` cross into a shadow root or a same-origin iframe document. Controls with `reachable: false` are not Tab stops (roving tabindex, radio group) but can take focus by arrow keys. Classes: visible, missing, insufficient, obscured; `accept` lists other answers that are also scored correct.

## nav-outline-removed

Three header links have `nav a:focus{outline:none}` and no other rule touches them on focus, so nothing changes when they are tabbed to. The search field replaces its outline with an amber border plus a 3px amber glow on a white field over a dark green bar, a clear change.

## newsletter-transparent-outline

The two share links and the Subscribe button get `outline:2px solid transparent` on focus. A transparent outline paints nothing (it only shows in forced-colors mode), so the screen does not change. The e-mail field gets a 3px near-black box-shadow ring on a white field: visible.

## pricing-focus-identical

The three plan buttons declare a `:focus` rule, but it sets `outline:0` and repeats exactly the resting background, colour and border, so focus changes no pixel. The 'Compare all features' link gains a 2px underline on focus where it had none: a clear change in the text.

## product-cards-hover-only

The card links lift and cast a shadow on `:hover` only; `:focus` just removes the outline. A keyboard user tabbing onto a card sees nothing change (the pointer is not over the cards). The button below has a 3px brown `:focus-visible` outline offset from a black button on white: visible.

## editor-toolbar-spans

Bold, Italic and Insert link are `span role=button tabindex=0` with `outline:none` and only a `:hover` background. Focus changes nothing. Publish gets a white-gap plus 2px dark-green box-shadow ring: visible.

## country-listbox-roving

The listbox is open and uses a roving tabindex: only the current option (Canada, tabindex 0) is a Tab stop; arrow keys move focus to the others (tabindex -1, so `reachable: false`). Arrow keys move focus only; selection changes on Enter/Space. Options have `outline:none` and only `aria-selected` is styled, so the selected option looks the same focused or not, and a focused unselected option looks unfocused. All four options are `missing`. The trigger button (teal `:focus-visible` outline) and Continue (3px dark outline) are visible.

## segmented-ripple-clipped

Each range button sits alone inside a pill wrapper with `overflow:hidden` (a typical ripple container) that is exactly the button's size. The button's focus style is `outline:3px solid` with `outline-offset:2px`, which is drawn entirely outside the button's border box and therefore entirely inside the clipped area: no pixel of it is painted, and nothing else changes. Export CSV has the same outline but no clipping ancestor: visible.

## checkout-sticky-stepper

The header is `position:sticky; top:0`, 104px tall and opaque. Each checkout step has a `focusin` handler that calls `section.scrollIntoView({block:'start'})`, which aligns the section's top with the viewport top and ignores the sticky header (no scroll-padding). Both sections start below the fold (an order summary comes first), so tabbing into them scrolls the page. The first field of each section (Email, Full name) then sits at about 58-94px, so the input and its 3px glow lie wholly under the 104px header: `obscured`. The second field in each section is 56px further down, about 150-190px, below the header, and its indigo glow is seen: `visible`. The header's help link shows the browser's default ring. Continue to payment is outside the steps, scrolled to the viewport centre by the browser, with a 3px outline: visible. Geometry does not depend on viewport size, because the alignment is relative to the viewport top.

## article-cookie-banner

The cookie banner is `position:fixed; bottom:0`, 140px tall, opaque, z-index 100. The chat button is fixed at bottom 24px, 56px tall (24-80px from the bottom, outline to about 85px), z-index 10: it and its outline are wholly under the banner whatever the viewport size or scroll position, so `obscured`. Back to top is fixed at 116-164px from the bottom: the banner covers its lower half, but its upper half and the top of its 3px sky-blue outline remain on screen. Partial covering is not `obscured`; the indicator that remains is clear, so `visible`, with `insufficient` also accepted because only part of the ring can be seen. The header and article links use the default ring; the banner's own buttons have a 3px yellow outline on dark grey.

## docs-default-ring

Negative control. No author rule mentions focus or outline, so every control shows Chromium's default focus ring (a dark blue/white `-webkit-focus-ring-color` auto outline) when tabbed to.

## signin-custom-outline

Negative control. Every control gets a 3px #7c3aed outline offset by 2px on white (contrast about 5.7:1 against white).

## settings-boxshadow-ring

Negative control. Outline is removed but replaced by a solid 3px #2563eb box-shadow ring (about 5.2:1 against white) on every control.

## crm-sidebar-background

Sidebar links remove the outline but switch from no background on #111827 to a #2563eb background with white text, a large change. The collapse chevron button has `outline:none` and no other focus rule: missing.

## catalog-border-change

All three controls replace the outline with a 2px border colour change of the same width: inputs go from light grey #cbd5e1 to #1d4ed8 (about 4.4:1 between the two border colours), the blue button's border turns amber #f59e0b (about 3.9:1 against its old #1d4ed8 border). Negative control by construction, though a single 2px border change is less prominent than a ring.

## footer-underline-dotted

Footer links have no underline at rest; on focus a 2px underline appears under light text on #1f2937, a clear change. The two social links get a 1px dotted #9ca3af outline on #1f2937 (about 5.6:1 contrast). It passes 2.4.7 but is thin and broken, a borderline case for the AAA 2.4.13 Focus Appearance size requirement, so `insufficient` is also accepted for them.

## course-cards-focus-within

The card title links remove their own outline, but the parent card has `:focus-within` that turns its border from pale #fed7aa to #c2410c and adds a 3px #c2410c ring. The change is on the parent, not the link. The header link uses the default ring.

## calendar-focus-visible

Negative control. `:focus` removes the outline but `:focus-visible` (which matches on keyboard focus) adds a 2px #0f62fe outline offset 2px. On the blue New event button the offset leaves a white gap, so the ring still shows. A tool that focuses with the mouse or with a script that does not trigger :focus-visible would wrongly see nothing.

## notification-switches

Correctly built custom switches (`button role=switch aria-checked`) that show a white gap plus a 2px near-black (#1c1917) box-shadow ring on `:focus-visible`. Save preferences has no author focus CSS and shows the browser default ring. All visible (negative control).

## ops-dark-ring

Negative control on a dark theme: a 2px #fbbf24 outline offset 2px against #0b1020 (about 11:1).

## delivery-radio-cards

The native radios are hidden (opacity 0, 1px) but stay focusable; `input:focus-visible + label` draws a 3px #065f46 outline around the label card. The radios form one group, so only the checked one (Standard) is a Tab stop; arrow keys move focus (and selection) to Express or Same day, which then get the same ring, so they are `visible` with `reachable: false`. The focused element itself is invisible: a tool that only inspects the focused element's own box sees nothing and must look at the associated label.

## promo-carousel-animated

The slide track translates continuously (6s loop) and a LIVE badge pulses every 1.2s, so screenshots taken at different moments always differ. All four controls have a real indicator: the arrows (over the moving slides) get a 3px dark outline plus a 7px white halo; the buttons below get a 3px orange outline. All `visible`. The two arrows sit inside the animated region, where a pixel-diff tool cannot separate the ring from motion without freezing animations, so `inconclusive` is also accepted for them. The buttons below are outside the moving area and must be `visible`.

## comment-caret-only

The two fields have `outline:none` and nothing else changes on focus; the only sign is the browser's blinking text caret (fields are empty, so no text gets selected). Whether a caret alone satisfies 2.4.7 is contested: it is a 1px line that blinks off half the time and does not identify the field strongly, so the primary label is `missing`, but `visible` (the caret is a visible change) and `inconclusive` (blink makes before/after captures unstable) are accepted. Post comment has a 2px blue outline; the guidelines link uses the default ring.

## faq-smooth-scroll

`html{scroll-behavior:smooth}` makes the browser animate the scroll to each control (they are about 700px apart), so the page is still moving for a few hundred milliseconds after focus. The question buttons get an amber background (#fde68a on white) and a 2px brown outline on `:focus-visible`: visible. The contact link at the bottom has `outline:none` and a transparent bottom border that stays transparent: missing.

## status-page-ticking

A clock and a request counter rewrite their text every second, far from the controls, so a whole-page before/after diff always finds changes. The Subscribe button gets a 3px green outline: visible. The two links have `outline:none` and nothing else; the only changes on screen are the unrelated ticking text, so they are `missing`.

## podcast-shadow-player

The player is a custom element with an open shadow root; its buttons live inside the shadow tree (selectors use `>>>` to cross into it). `document.activeElement` is the host, so a tool must follow `shadowRoot.activeElement`. The three transport buttons get a dark gap plus a 3px yellow #fde047 ring from a rule inside the shadow stylesheet: visible. The speed button matches the shadow `button:focus{outline:none}` but not the `.ctl` ring rule: missing. The light-DOM download link uses the default ring.

## event-ticket-iframe

The ticket picker is a same-origin `srcdoc` iframe. Inside it `button{outline:none}` removes the ring from the -/+ steppers and the promo-code text button, with no replacement: missing. The terms link inside the frame keeps the default ring: visible. A tool must follow `iframe.contentDocument.activeElement`, because the outer document only reports the iframe. The Pay button in the main page gets a 3px orange outline.

## orders-subtle-change

Rows change background from #ffffff to #fafafa on focus (contrast about 1.04:1) with no outline. Filter buttons get a 1px #ececec outline on a #f7f7f7 toolbar (about 1.06:1). Something changes in both cases, but far below 3:1 and practically imperceptible: `insufficient`. New order has a 2px blue outline: visible.

## split-button-paired

Each pair (split button halves, stepper minus/plus) shares a wrapper whose `:focus-within` darkens the border to #be185d and adds a 2px ring, so focusing either control also highlights its sibling. A tool that compares 'focused vs. previous focus' between the two halves sees only the small change between them. Each control also has its own 2px inset dark outline, so focus is clearly visible on the specific control. Negative control.

## rental-search-transition

Controls carry a permanent 3px transparent outline; on focus its colour becomes dark blue, faded in by `transition: outline-color .3s` (inputs also add an inset ring over .4s). Right after focus the ring is still almost transparent, so a tool that captures immediately would see little; after the transition it is a clear 3px ring. Negative control.

## invoice-lookalike-actions

All four actions look identical. The two buttons get a 2px black `:focus-visible` outline. The two links share the class, but `a.action:focus{outline:none}` (specificity 0,2,1) beats `.action:focus-visible` (0,2,0), and since that rule also removes the default ring, they show nothing: missing.

## topbar-lookalike-links

Four nav items look identical. All have `outline:none`; `.topbar a:focus-visible` restores a 2px sky-blue outline only on the real `<a>` elements (Product, Pricing). Docs and Blog are `span role=link tabindex=0` with script navigation; the restoring rule does not match them, so they show nothing: missing. Sign up gets a 2px white outline.

## music-dark-subtle

Track rows get a 1px #1c2333 outline on a #161b26 page (about 1.1:1). Shuffle play changes background from #1f2937 to #222b3a (about 1.05:1). Both are real changes that a sighted user effectively cannot see: insufficient. Follow gets a 2px cyan outline (about 9:1): visible.

