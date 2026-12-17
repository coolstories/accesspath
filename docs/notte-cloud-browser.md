# Notte cloud browsers: setup status and compatibility with AccessPath

Written 2026-12-09, updated the same day after the adapter was built and compared (branch `notte-adapter`).
AccessPath has started three Notte sessions: the comparison below, one session per site. The account log also shows
one earlier session, with a `page.execute` and $0.02 of proxy use, which AccessPath did not start.

**Decision (user, 2026-12-09):** the first real-site evaluation (live1, 13 sites) runs on local Playwright, not Notte.
If Notte is used later, every session turns off residential proxies, captcha solving, ad blocking, recording and
network logging wherever Notte supports it. The reason: anything the provider changes per session (a proxy exit, a
solved challenge, a filtered ad) can make the mouse and keyboard runs see different pages and vary the result. Local Playwright Chromium
remains the default provider. Notte is an optional provider (`ACCESSPATH_BROWSER_PROVIDER=notte`) that changes only
where the browser runs.

## Status

| Item | State |
|---|---|
| CLI | `notte` 0.0.93 installed to `~/.local/bin/notte` (on PATH). Installed with Notte's documented script (`https://notte.cc/install-cli.sh`, SHA-256 `cb6545bc…6022`). The script was read before it ran. It downloads the GitHub release `nottelabs/notte-cli`, checks the archive against the release's `checksums.txt`, and installs one binary. `NOTTE_INSTALL_DIR` was set so it did not use sudo. |
| Credentials | `NOTTE_API_KEY` is already in the git-ignored `.env`. `NOTTE_API_URL=https://api.notte.cc` and `NOTTE_REQUEST_ORIGIN=cli` were appended; no other line changed. No saved CLI credentials exist on this machine (no `notte login` was run), so the environment key is the one used. |
| Authentication | `notte auth status`: signed in, key stored in the environment, `prod`. |
| `notte usage` (December 2026) | Free plan. Balance **$20.00** (top-up $20.00; subscription $0.00 of $0.00). Spent $0.00: browsers $0.00 (0 sessions), functions $0.00 (0 runs), LLM $0.00, proxies $0.00. (At setup.) After the comparison: balance $29.98 (top-up), spent $0.02: browsers $0.00 over 4 sessions (3 from AccessPath), proxies $0.02 (from the earlier session, not from AccessPath). |

## Pricing and limits (notte.cc/pricing, read 2026-12-09)

- Browser sessions: **$0.01 per hour**, rounded by the billing policy. No per-minute rate is published.
- Browser functions: $0.05 per hour.
- Residential proxies: **$10 per GB**, billed when enabled. Proxies are **on by default**.
- LLM tokens: provider cost plus fees. AccessPath would not use Notte's LLM.

| Plan | Price | Credits | Concurrent browsers | Longest session |
|---|---|---|---|---|
| Free (this account) | $0 | $10 once, no expiry (the account shows a $20 top-up) | 5 | 15 min |
| Developer | $20/mo | $20/mo | 25 | 120 min |
| Startup | $100/mo | $100/mo | 100 | 300 min |

Browser time is cheap: one live-site exploration uses about 30–60 browser contexts of a few minutes each, so a few
cents. **Proxy traffic** could dominate the cost if left on, so it must be turned off.

## How Python Playwright connects (docs.notte.cc/features/sessions/playwright.md)

`pip install notte-sdk playwright`. Start a session with `client.Session(...)`, take `session.cdp_url()`, and call
`p.chromium.connect_over_cdp(cdp_url)`. The session comes with **one context and one page**
(`browser.contexts[0].pages[0]`), and `browser.new_context()` is **not supported** over CDP.

There is also a single-URL form, `wss://api.notte.cc/sessions/connect?...`. Opening the connection starts a session
and closing it stops the session. Flat options go in the query string: `proxies`, `solve_captchas`, `block_ads`,
`viewport_width`/`viewport_height`, `user_agent`, `dialog_policy`, `idle_timeout_minutes`, `max_duration_minutes`.
Unknown parameters are silently ignored.

## Compatibility with AccessPath

AccessPath's browser layer is in `backend/accesspath/browser/session.py`. `isolated_context()` creates a fresh context
for every agent run, crawl probe and repair check, with the settings and guards below. What survives a move to Notte:

| AccessPath relies on | On a Notte session | Concern |
|---|---|---|
| A **fresh context per run** (`browser.new_context`) with viewport 1280×860, `locale`, `timezone_id`, `reduced_motion`, `service_workers="block"`, `accept_downloads=False` | Not available: one pre-made context per session | **High.** Each isolated context would need its own Notte session (session start time, concurrency cap of 5 on Free). Viewport can be set at session start (minimum 500). Locale, timezone and reduced motion would need CDP emulation calls on the page. **Service workers cannot be blocked** the local way. Measured since: Playwright 1.58 does route a worker's own requests on a CDP context (see below), and the adapter also refuses worker registration. |
| The **network guard** (`context.route("**/*")`, `route_web_socket`), including live-site mode: no submission or typed data ever leaves | Playwright routing works on an existing context over CDP; WebSocket routing is unverified | **High for safety.** The service-worker gap above. Notte also adds its own residential proxy, ad blocking and captcha solving under our guard, so requests could leave by routes we do not see. All of these must be turned off, and the guard re-verified against a page with a service worker before any live use. |
| Keyboard-only enforcement (policy in `ActionExecutor`, keys via `page.keyboard`) | Works: enforcement is ours, input goes over CDP | **Medium (timing).** Every Tab is followed by a page evaluation. A keyboard sweep is 100–200 round trips, which become internet round trips instead of local calls. Run deadlines (90 s per task, watchdog) and the crawl time budget would be hit more often, so tasks end inconclusive. The deadlines would need re-measuring on Notte. |
| Event instrumentation (`add_init_script` listener probe, repair overlays as init scripts, `page.evaluate`) | Works over CDP (scripts added to the existing context) | Low. Overlays must be added before the first navigation of each session. |
| Dialogs dismissed by our handler; pop-ups closed; synthetic file for file choosers | Notte's `dialog_policy` defaults to `auto` (Notte answers dialogs) | Medium. Use `dialog_policy=client` so dialogs reach our handler. File choosers are unverified over CDP. |
| Screenshots (`page.screenshot`, vision naming, evidence frames) | Works over CDP | Low (slower; viewport must be set at session start). |
| Repair verification (the same differential re-run with an overlay in a fresh context) | One session per verification run | Medium. Cost and latency as above. Notte's ad blocking would change the page between the original and repaired runs unless it is off. |
| A faithful page: the site as a visitor's browser sees it | Notte's **stealth fingerprint is on by default with no documented switch**. Captcha solving and proxies are on by default but can be turned off. | **Policy.** Our live-site rule is not to bypass bot walls (W3C's Cloudflare challenge was left out for that reason). Captcha solving must be off. A fingerprint that cannot be disabled is a decision for you: it makes sites behave as for a real browser, which is closer to what users see, but it is also how bot walls get past. |
| Privacy of test data | `record_session` and `log_session` default **on** (video, raw CDP and network logs on Notte) | Medium. Turn both off. Our test data is synthetic, but typed values and page content would otherwise be stored by a third party. |

## Integration (built, branch `notte-adapter`)

- **`backend/accesspath/browser/notte.py`.** It holds `NotteSession` (start, verify, stop), `SAFE_OPTIONS`, the
  service-worker refusal script and `harden_page`. `session.py` uses it only when `ACCESSPATH_BROWSER_PROVIDER` is
  not `local`. The guards, policies, probes and checks are the same code for every provider; the accessibility engine
  is unchanged.
- **Every session is started** with `proxies`, `solve_captchas`, `block_ads`, `record_session` and `log_session`
  all false, `dialog_policy=client` and a viewport of 1280×860.
- **Settings are checked after start.** The settings Notte reports back (`proxies`, `solve_captchas`,
  `record_session`, `log_session`, `secret_proxy`) must each be explicitly off. Otherwise the session is stopped and
  refused. `block_ads` and `dialog_policy` are not reported back by the API, so they cannot be verified.
- **One session per isolated run**, always stopped in `finally`. Cookies and permissions are cleared, and
  locale, timezone, reduced motion and download refusal are set over CDP.
- **Provider `cdp`** reaches a browser started on this machine with remote debugging, the same way a Notte session is
  reached. It is used to test the remote path for free and accepts loopback addresses only.
- **Key handling.** The key is read from the environment at call time and is never logged. Error messages carry no
  key; this is tested.

### Service-worker gap (item 9): measured and closed

Fixture `t7-live/sw`: the page registers a worker, and the worker POSTs to the bench server by itself.

| Setup | Worker | POSTs received by the server |
|---|---|---|
| Pre-made CDP context, no guard (control) | registered | 1 |
| Pre-made CDP context, the page-level guard only | registered | 0. The guard saw the request with `service_worker=True` and aborted it |
| Adapter (refusal script + `setBypassServiceWorker`) | refused (SecurityError) | 0 |

The gap does not exist on Chromium with Playwright 1.58: context routing covers a worker's requests. The refusal
script is a second layer, and it also matches the local behaviour, where no worker runs.

### Keyboard-only enforcement over a remote context (item 9)

The mouse/keyboard policy is enforced in `ActionExecutor` before anything reaches the page, so it does not depend on
where the browser runs. This is tested over the remote path (`tests/test_browser_provider.py`):
- a click is denied and recorded;
- the page's own `pointerdown` counter stays 0;
- Tab moves focus;
- the live-mode submission is intercepted for both agents and never reaches the server.

The tests also assert that no local browser was launched.

## Local vs Notte comparison (item 10)

Run 2026-12-09 on three public accessibility demo sites, which exist for testing: Deque Mars, UW AccessComputing
"before" and "after". Both providers ran in live-site mode with the full guard and no AI calls. Script and raw
output: `reports/live/provider-compare/`. Notte cost: three sessions, browser time rounded to $0.00. Proxy spend
stayed at the $0.02 already on the account before them, so proxies stayed off.

| | Local Chromium | Notte |
|---|---|---|
| Load, final URL, bot wall | 200, same URLs, none | Same |
| First 40 keyboard Tab stops | – | **Identical on all 3 sites (120/120)** |
| Requests refused by the guard | 0 | 0 |
| Viewport, language, reduced motion | 1280×860, en-US, reduce | Same |
| Timezone | UTC | **America/Los_Angeles**: the UTC override did not take |
| `navigator.webdriver`, headless user agent | true, headless | **false, not headless**: Notte's stealth fingerprint, no documented switch |
| Service worker registration | Playwright's `block` fakes success, and no worker runs | Rejected (SecurityError), and no worker runs |
| Time per site (load + 40 Tabs) | 5.5–7.5 s | 8.3–10.3 s |

**What this means.** For keyboard behaviour the two providers are equivalent on these sites. Within one provider
the mouse and keyboard runs always see the same browser, so the differences above do not vary a differential result.
They can vary results between providers:
- dates and times differ, because of the timezone;
- sites that refuse automated browsers may serve Notte and refuse local Chromium, because of the fingerprint.

**Recommendation for deployment: keep local Chromium as the default.** Use Notte only as an opt-in for scale
(parallel sites without loading one machine).
- **Fingerprint.** Notte's stealth fingerprint makes the tool look like a person's browser. That runs against the
  project's rule of not getting past bot protection: a site that refuses automated clients should be reported as
  blocked, not tested.
- **Timezone.** It cannot be pinned to UTC.
- **Speed and data.** It is about 3 s slower per page, and page content passes through a third party. Logging and
  recording are off, but request metering remains.

The choice is yours. If Notte is used, the timezone must be pinned another way, or results compared only within one
provider.

## Earlier plan (kept for reference)

1. **Provider interface, local by default.** Add `ACCESSPATH_BROWSER_PROVIDER=local|notte`, defaulting to `local`. Today's `isolated_context()` becomes the local provider. A Notte provider would:
   - start one session per isolated context with `proxies=False`, `solve_captchas=False`, `block_ads=False`, `record_session=False`, `log_session=False`, `dialog_policy=client`, `viewport_width=1280`, `viewport_height=860`, `max_duration_minutes` set from the run deadline, and a short idle timeout;
   - connect with `connect_over_cdp` and use `contexts[0]`;
   - install the same guard and init scripts, and apply locale, timezone and reduced-motion emulation over CDP;
   - always stop the session in `finally`.

   This would be a post-freeze change, under a new tag; the `phase6-freeze` engine stays as it is.
2. **Concurrency and cost ledger.** Use a semaphore of 5 on Free, covering crawl concurrency 4 plus operator parallelism. Record session minutes and any proxy bytes beside the LLM cost.
3. **Safety check before any live use.** Run the live-mode guard tests against a Notte session (they need no AI), plus one new fixture whose service worker tries a POST. The guard must hold, or the provider stays off for live sites.
4. **Parity check.** Run one synthetic dev portal through both providers with the AI response cache on (no new LLM spend). The verdicts must match; time per task shows how much the deadlines need to grow. Browser cost would be cents. This step needs your go-ahead, because it rents browsers.
5. **What it would buy.** Sites that refuse headless Chromium, and running many sites in parallel without loading this laptop. The fidelity question above (default stealth) should be decided before item 1 is used on real sites.
