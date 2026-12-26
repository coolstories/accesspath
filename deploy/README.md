# Deploying AccessPath on Render's free plan

This runs AccessPath publicly with no paid service, open to anyone, with daily limits per person and in total:
- the server runs on a Render **free** web service (0.1 CPU, 512 MB, sleeps after 15 idle minutes);
- the browsers run on **Notte** (your existing prepaid balance; about $0.01 per browser-hour);
- results are stored in a **private Supabase Storage** bucket (free, 1 GB);
- the AI model runs on **OpenRouter** (your key and its limits).

The local app is unchanged. Everything below is switched on only by `ACCESSPATH_CLOUD=1`, which the Dockerfile sets.

## What the cloud mode adds

| Area | Behaviour |
|---|---|
| Access | Open: anyone who opens the site can use it, with no code. Every visitor gets a signed visitor session automatically (a random visitor id in an HttpOnly + Secure + SameSite=Lax cookie, signed with `ACCESSPATH_SESSION_SECRET`, 7 days). Old `/login` links open the app. `ACCESSPATH_INVITE_CODES` is no longer read. |
| Owner | `/owner` asks for an owner code (`ACCESSPATH_OWNER_CODES`). A correct code marks that browser's session as the owner's: no per-person or global daily limit (the per-audit limits still apply), never queued for budget reasons. 5 wrong codes per 10 minutes per client address → wait. "Stop being the owner here" on `/owner` ends it; removing a code from the list ends the exemption of every session it gave. |
| A "person" | The visitor id **and** the network together: the server stores the visitor id plus an HMAC hash of the client address (see "Client address" below) keyed with the session secret, never the address itself. A person's spend today = the larger of what their visitor id and their network have used: clearing cookies on the same network does not reset it, and two visitors on one network are not added together. |
| Hidden | The benchmark lab (`/lab`), ground-truth labels, scenario runner, repository upload/clone and the CAPTCHA hand-off (it needs a browser window on the server). |
| Targets | Public websites only: http(s) on ports 80/443, a host name that resolves only to public addresses. IP addresses, `localhost`, `.local`/`.internal` names, private and metadata addresses are refused even when "I'm allowed to test it" is ticked. The server's own robots.txt fetch re-checks every redirect. |
| Limits | See "Limits" below. The daily counters are stored with the results, so a restart does not reset them. |
| Queue for the next day | An audit that does not fit today's per-person or global budget is saved as **Waiting for reset** (status `scheduled`) with a start time of the next 00:00 UTC, and shown in the list with "Starts automatically after 00:00 UTC (in …)". A scheduler in the app checks every 60 s (and 5 s after start-up) and starts waiting audits oldest first once their day has come and the budgets and the one-running-plus-one-waiting rule allow; one that still does not fit waits for the following midnight. Its address is checked against the public-URL policy again before it starts. Waiting audits live in the database, so they survive restarts with the snapshot. Only the visitor who asked for one (or the owner) can remove it. |
| Sleep caveat | **Render's free instance sleeps after 15 idle minutes, and a sleeping server runs nothing.** A waiting audit starts at the reset, or as soon as the server next wakes after it (the next visit to the site or the start-up page). The UI says "starts after 00:00 UTC, as soon as the server is awake". |
| Who can stop what | The audit list is shared, as before (everyone sees every audit). Stopping a running audit or removing a waiting one is allowed only to the visitor who asked for it and to the owner. Audits from before this change stay stoppable by anyone. |
| Models | One model (`ACCESSPATH_LLM_MODEL`). The stronger paid "escalation" model is off (`ACCESSPATH_ESCALATION_MODEL` empty). OpenRouter is sent exactly one model per request, so there is no automatic fallback to another (paid) model. |
| Depth | Quick or Standard. A Deep request runs as Standard (no repository to repair). Standard verifies a repair for each confirmed barrier on the live page. |
| Storage | Restored from the bucket at start-up; snapshots (SQLite backup API, gzip) after each audit phase and at the end; only new or changed screenshots are uploaded; event logs gzip; task screenshots (PNG) re-encoded with a palette only when that is ≥30% smaller and visually faithful. Screenshots are read back from the bucket on demand. At `ACCESSPATH_CLOUD_STORAGE_MB` (800 MB of the free 1 GB) new audits are refused; nothing is deleted automatically. |
| Restarts | Render restarts and sleeps free services. An audit cut short is shown as "Interrupted … results gathered before that are kept". If the bucket cannot be read at start-up, the server never overwrites it with an empty database: new audits are paused and it keeps retrying. |

## Limits

All are env vars on the app service: change them in Render without a code change.

| Limit | Env var | Value | Applies to |
|---|---|---|---|
| AI spend per audit | `ACCESSPATH_CLOUD_AUDIT_USD` | 0.50 | everyone, the owner too |
| Time per audit | `ACCESSPATH_CLOUD_AUDIT_MINUTES` | 20 min | everyone, the owner too |
| AI spend per person per UTC day | `ACCESSPATH_CLOUD_PERSON_DAILY_USD` | 10.00 | each visitor (not the owner) |
| AI spend per UTC day, all visitors together | `ACCESSPATH_CLOUD_DAILY_USD` | 25.00 | everyone but the owner |
| Audits per UTC day, all visitors together | `ACCESSPATH_CLOUD_DAILY_AUDITS` | 60 | everyone but the owner |
| Audits waiting for the next day, per person | `ACCESSPATH_CLOUD_PERSON_QUEUED` | 5 | each visitor |
| Audits asked for per person per hour | `ACCESSPATH_CLOUD_PERSON_HOURLY_AUDITS` | 10 | each visitor |
| Audits at once | (fixed) | 1 running + 1 waiting | everyone, the owner too |
| Notte browsers at once | (fixed) | 4 (5 on Notte's free plan) | everyone |
| Stored results | `ACCESSPATH_CLOUD_STORAGE_MB` | 800 MB | everyone |

How the daily limits are kept: an audit is admitted only if its whole per-audit cap fits in **both** the person's remaining budget and the global remaining budget (spend today plus what audits already running may still spend). A running audit is therefore never cut off halfway by a daily limit, and neither daily total can pass its limit. Otherwise the audit waits for the next day (above). The first moment a person (and, separately, everyone together) could not start another audit is recorded with a UTC timestamp; the app shows it, e.g. "You reached your $10.00 daily testing limit at 14:32 (your time) / 22:32 UTC. Audits you start now are saved and begin automatically after the reset at 00:00 UTC (in 1 h 28 m)…". Visitors see "Today: $X.XX of $10.00 used" in the top bar; the owner sees "Owner, no daily limit".

**Client address.** The per-person limit and the `/owner` rate limit use the client address in this order: `True-Client-IP`, then `CF-Connecting-IP` (Render is behind Cloudflare, which sets these at its edge and overwrites any value a client sends), then, only if both are missing, the first `X-Forwarded-For` entry, then the connection's own address. A value that is not an IP address is skipped. Render's proxy only appends to `X-Forwarded-For`, so its first entry is whatever the client wrote. If the server ever falls back to it, it logs one warning ("no valid True-Client-IP or CF-Connecting-IP header"), and per-person limits can then be evaded by sending a made-up header (the global limit still holds). **Not yet verified on the live deploy:** that Render's Cloudflare actually sends `True-Client-IP` or `CF-Connecting-IP` to the app. After deploying, check the app's log for that warning.

Worst case per UTC day: $25.00 from all visitors together, plus whatever the owner runs ($0.50 per owner audit), plus Notte browser time. An audit admitted just before midnight counts toward the day it was admitted.

## One-time setup

1. **Supabase**: create a project. In Project Settings → API keys, copy the project URL and a **secret** key. The bucket (`accesspath`, private) is created by the server on first start. Never use the publishable/anon key.
2. **GitHub**: the code must be in a GitHub repository Render can read (a private repository is fine).
3. **Render**: sign up with GitHub (no card needed for free services). Then **New → Blueprint**, pick the repository and branch. Render reads `render.yaml` and creates:
   - `accesspath-app`: the app (Docker, free);
   - `accesspath`: the start-up page (static site, free, never sleeps).
4. Render asks for the secret values (they are marked `sync: false`, never stored in the repository):
   - `ACCESSPATH_OWNER_CODES`: your owner code(s), separated by commas, each ≥ 8 characters (capitals and spaces are ignored when typed). Use a long random string, keep it to yourself, and never reuse an invite code you gave testers.
   - `OPENROUTER_API_KEY`, `NOTTE_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (the Supabase secret key).
5. After the first deploy, check the app's address in the Render dashboard. If it is not `accesspath-app.onrender.com`, set `APP_HOST` on the `accesspath` static site to the app's host name and redeploy that site.

### Owner code (an existing deployment)

1. Make a long random code, e.g. `python3 -c "import secrets; print(secrets.token_urlsafe(18))"`.
2. Render dashboard → `accesspath-app` → **Environment** → add `ACCESSPATH_OWNER_CODES` with that code → **Save** (the service restarts by itself).
3. Delete `ACCESSPATH_INVITE_CODES` there: it is no longer read.
4. Open `https://<app>/owner`, enter the code. The top bar then says "Owner, no daily limit". Do it once in each browser you use.

Keep `ACCESSPATH_SESSION_SECRET` unchanged: it signs visitor and owner sessions and keys the network hash, so changing it signs everyone out of the owner exemption and starts every person's daily count afresh. (If it were empty, the server would make a new one at every restart, with the same effect at every restart.)

## Using it

Share the start-up page, `https://accesspath.onrender.com` (or the name Render gave it). It shows "Waking the server up…", polls the app's health check and opens the app as soon as it answers. Open it a couple of minutes before a demo so the wake-up is over.

## Checks after deploying

- `https://<app>/api/health` → `{"ok": true, "storage": true}`.
- `https://<app>/` → the app opens with no code; the top bar says "Today: $0.00 of $10.00 used".
- `https://<app>/owner` → a wrong code is refused; the right code makes the top bar say "Owner, no daily limit".
- Start an audit of a site you may test; watch it live; when it finishes, use **Manual Deploy → Restart service** in Render; open the app again: the audit and its screenshots are still there.

## Recovering

- **Supabase paused** (free projects pause after about a week without use): resume it in the Supabase dashboard; the app retries by itself.
- **Storage full**: delete old `x-<id>/…` folders in the bucket (Supabase dashboard → Storage), then restart the app.
- **Out of OpenRouter or Notte credit**: audits fail with the provider's message; nothing else breaks.
- **Change a limit or the model**: edit the env var in Render (the service restarts by itself).
