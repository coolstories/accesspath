# live7 reference audits

Written on 2026-12-12 by three independent agents, two sites each, using the brief in this folder's
`audit_brief.md`. The brief is the live6 brief with only the paths changed. The agents were barred from reading the
engine's code, reports and earlier references, and from evading bot protection. Each site has `<site>.yaml` and
`scripts/<site>/`, holding `audit.py`, its raw output and the saved sources it read.

Order of events: the engine was frozen and tagged (`phase8f-freeze`, e4c7b21) BEFORE these audits were commissioned.
No engine code changed afterwards.

Redaction: two public third-party tokens embedded in Acquia's served page and rendered DOM were replaced by
`REDACTED-PUBLIC-KEY` / `REDACTED-PUBLIC-TOKEN` in `scripts/acquia-keyboard/source/` before commit: an `api-key`
attribute and two `token` values. Nothing else was changed.

Disclosed by an auditor: during cleanup, one auditor's `rm -rf scripts/*/__pycache__` also matched the sibling
folders. Only Python bytecode caches could have been removed. No audit file was affected.
