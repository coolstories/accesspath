# live5 reference

Written by four independent auditor agents (Playwright, keyboard-only by hand-written scripts) with no access to the
engine, its reports or earlier references. One YAML per site; scripts, raw output and saved sources under `scripts/`.

- `scripts/census-viewport.py`: a plain Playwright check run before the engine run, showing that census.gov's
  header search has the same layout at the engine's 1280x860 viewport as at the auditor's 1366x900.
- Saved page sources had the sites' own public client tokens (Mapbox `pk.` tokens, Gigya/API keys embedded in the
  served HTML) replaced by `REDACTED` before commit. No other content was changed; no verdict depends on them.
