# Deploying AccessPath on Render's free plan

This runs AccessPath publicly with no paid service:
- the server runs on a Render **free** web service (0.1 CPU, 512 MB, sleeps after 15 idle minutes);
- the browsers run on **Notte** (your existing prepaid balance; about $0.01 per browser-hour);
- results are stored in a **private Supabase Storage** bucket (free, 1 GB);
- the AI model runs on **OpenRouter** (your key and its limits).

The local app is unchanged. Everything below is switched on only by `ACCESSPATH_CLOUD=1`, which the Dockerfile sets.

## What the cloud mode adds

| Area | Behaviour |
|---|---|
| Access | Invite-only. `/login` asks for an invite code (`ACCESSPATH_INVITE_CODES`). A correct code gives a signed, 7-day, HttpOnly + Secure + SameSite=Strict cookie. 5 wrong codes per 10 minutes per visitor → wait. Removing a code from the list signs out everyone who used it. |
| Hidden | The benchmark lab (`/lab`), ground-truth labels, scenario runner, repository upload/clone and the CAPTCHA hand-off (it needs a browser window on the server). |
| Targets | Public websites only: http(s) on ports 80/443, a host name that resolves only to public addresses. IP addresses, `localhost`, `.local`/`.internal` names, private and metadata addresses are refused even when "I'm allowed to test it" is ticked. The server's own robots.txt fetch re-checks every redirect. |
| Limits (env vars, change without a code change) | `ACCESSPATH_CLOUD_AUDIT_USD` 0.50 per audit · `ACCESSPATH_CLOUD_DAILY_USD` 5.00 per UTC day · `ACCESSPATH_CLOUD_DAILY_AUDITS` 20 per UTC day · `ACCESSPATH_CLOUD_AUDIT_MINUTES` 20 per audit · one audit running + one waiting · at most 4 Notte browsers at once (5 on Notte's free plan). The daily counters are stored with the results, so a restart does not reset them. |
| Models | One model (`ACCESSPATH_LLM_MODEL`). The stronger paid "escalation" model is off (`ACCESSPATH_ESCALATION_MODEL` empty). OpenRouter is sent exactly one model per request, so there is no automatic fallback to another (paid) model. |
| Depth | Quick or Standard. A Deep request runs as Standard (no repository to repair). Standard verifies a repair for each confirmed barrier on the live page. |
| Storage | Restored from the bucket at start-up; snapshots (SQLite backup API, gzip) after each audit phase and at the end; only new or changed screenshots are uploaded; event logs gzip; task screenshots (PNG) re-encoded with a palette only when that is ≥30% smaller and visually faithful. Screenshots are read back from the bucket on demand. At `ACCESSPATH_CLOUD_STORAGE_MB` (800 MB of the free 1 GB) new audits are refused; nothing is deleted automatically. |
| Restarts | Render restarts and sleeps free services. An audit cut short is shown as "Interrupted … results gathered before that are kept". If the bucket cannot be read at start-up, the server never overwrites it with an empty database: new audits are paused and it keeps retrying. |

## One-time setup

1. **Supabase**: create a project. In Project Settings → API keys, copy the project URL and a **secret** key. The bucket (`accesspath`, private) is created by the server on first start. Never use the publishable/anon key.
2. **GitHub**: the code must be in a GitHub repository Render can read (a private repository is fine).
3. **Render**: sign up with GitHub (no card needed for free services). Then **New → Blueprint**, pick the repository and branch. Render reads `render.yaml` and creates:
   - `accesspath-app`: the app (Docker, free);
   - `accesspath`: the start-up page (static site, free, never sleeps).
4. Render asks for the secret values (they are marked `sync: false`, never stored in the repository):
   - `ACCESSPATH_INVITE_CODES`: one or more codes separated by commas, each ≥ 8 characters (long random strings are best; one per person lets you revoke one).
   - `OPENROUTER_API_KEY`, `NOTTE_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (the Supabase secret key).
5. After the first deploy, check the app's address in the Render dashboard. If it is not `accesspath-app.onrender.com`, set `APP_HOST` on the `accesspath` static site to the app's host name and redeploy that site.

## Using it

Share the start-up page, `https://accesspath.onrender.com` (or the name Render gave it). It shows "Waking the server up…", polls the app's health check and opens the app as soon as it answers. Open it a couple of minutes before a demo so the wake-up is over.

## Checks after deploying

- `https://<app>/api/health` → `{"ok": true, "storage": true}`.
- `https://<app>/` → the sign-in page; a wrong code is refused; the right code opens the app.
- Start an audit of a site you may test; watch it live; when it finishes, use **Manual Deploy → Restart service** in Render; sign in again: the audit and its screenshots are still there.

## Recovering

- **Supabase paused** (free projects pause after about a week without use): resume it in the Supabase dashboard; the app retries by itself.
- **Storage full**: delete old `x-<id>/…` folders in the bucket (Supabase dashboard → Storage), then restart the app.
- **Out of OpenRouter or Notte credit**: audits fail with the provider's message; nothing else breaks.
- **Change a limit or the model**: edit the env var in Render (the service restarts by itself).
