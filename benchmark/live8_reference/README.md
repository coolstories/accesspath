# live8 reference audits

Written on 2026-12-12 by three independent agents, two sites each, using `audit_brief.md` in this folder. That is
the live7 brief with the paths changed and one addition, a PACING section (space page loads to a host 2 s apart and
honour Retry-After). The agents were barred from reading the engine's code, reports and earlier references, and from
evading bot protection. Each site has `<site>.yaml` and `scripts/<site>/` (`audit.py`, raw output, saved sources).

Order: the engine was frozen and tagged (`phase8g-freeze`, 24d8a2e) BEFORE these audits were commissioned.

Redactions before commit:
- in `scripts/irs-gov/source/`, a public page token (`REDACTED-PUBLIC-TOKEN`);
- in `scripts/arizona-keyboard/`, per-load Drupal `form_build_id` values (`form-REDACTED`).

Disclosed by an auditor: one `grep -c` with a wildcard also matched the sibling folders' `audit_output.txt`. It showed
line counts only; nothing was read or written outside its own folders.
