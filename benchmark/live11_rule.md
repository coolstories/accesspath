# live11 selection rule (written 2026-12-13, before any live11 candidate is loaded)

live10 was run once on phase9-freeze (2026-12-13) and is development data since. live11 evaluates the next freeze
(Phase 9b, tagged before the live11 audits are commissioned). This rule is written before the community list is read
again and before any candidate is loaded.

Rule 1 (demo sites, up to 4): from the same community list as live9 and live10 ("Intentionally inaccessible
websites", gist.github.com/selfthinker), continuing in list order after the last entry live10 considered
(codepo8.github.io /a11y-demos/page-with-errors.html). An entry is kept when it is a hosted demo site or page whose host
was not used in live1-live10, in the dev benchmark (benchmark/dev_real_key.yaml) or in any earlier candidate list, and
it passes the load check (rule 3). Entries on an already-used host are skipped, with the reason written down.

Rule 2 (ordinary sites, 2): the first two passing the load check, in this order, from the list fixed in live10
amendment A and never loaded in this project: www.citizensinformation.ie, www.vic.gov.au, www.ready.gov. If fewer
than two pass, then: www.qld.gov.au, www.nsw.gov.au, www.ny.gov (none of these hosts appears in any benchmark file; checked
by grep before this rule is applied).

Rule 3 (load check): one plain browser load answers HTTP 200, ends on the same host inside the prefix, shows no
automated-visitor challenge, and the host's robots.txt (user agent "*") allows the start address.

Rule 4: the independent reference audits (three auditor agents, the committed audit brief, never shown engine code or
output) decide the barriers. The engine is frozen and tagged before the audits are commissioned.

Disclosure: only the list's link texts and addresses, and the load-check and robots outcomes, are looked at when
choosing. Ceiling $0.30 per site. Scoring: the live10 rules (reports/phase9/PHASE9.md) apply unchanged: all root
causes found, zero false positives, a result on every site; coverage failures reported separately. Run once.

Correction (2026-12-13, before the rule was applied, before any candidate was loaded): the first version of this file
named www.gov.ie as a fallback and said none of the fallback hosts appears in any benchmark file. The grep check run
right after committing it found www.gov.ie in live6's candidate list (loaded then: HTTP 403). It is replaced by
www.qld.gov.au, which appears nowhere in benchmark/ or reports/.
