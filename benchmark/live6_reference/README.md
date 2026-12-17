# live6 reference audits

Written on 2026-12-11 by four independent agents, one per group of sites, using the brief in this folder's
`audit_brief.md`. The agents were barred from reading the engine's code, reports and earlier references, and from
evading bot protection. Each site has `<site>.yaml` and `scripts/<site>/`, holding `audit.py`, its raw output and the
saved sources it read.

Redaction: a public third-party key embedded in canada.ca's served page (`API_key="..."`) was replaced by
`REDACTED-PUBLIC-KEY` in `scripts/canada-ca/source/` before commit. Nothing else was changed.

Disclosure: these audits were committed BEFORE the live6 run. Their summaries were read before the engine was frozen.
No engine code changed after the audits began (the last engine change, made before the audits were commissioned, was
the "close task survives a discovered task" fix). The Loyola tooltip barrier (a native `title` shown only on hover)
has no engine method, and none was added.
