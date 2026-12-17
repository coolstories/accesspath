# live10 amendment A (written 2026-12-13, before any load of the new candidates)

Finding (while preparing the live10 audits after the Phase 9 development rounds): the header of
benchmark/live10_sites.yaml says no site is in live1-live9. That is false for the two ordinary sites:
- www.nhs.uk/ (start page) was run in live3; www.nhs.uk's pharmacy search was run in live1.
- www.canada.ca was run in live6.
Rule 2's other candidates were also used or considered before (www.ed.gov in live8's candidate list, www.abs.gov.au
in live7). Both sites are development data and are removed. The four demo sites (rule 1) appear in no earlier set,
candidate list or the dev benchmark (checked by grepping every live*_sites.yaml and dev_real_key.yaml).

Amended rule 2: ordinary sites, the first two passing the rule 3 load check, in this order:
  www.ssa.gov, www.mass.gov, www.citizensinformation.ie, www.vic.gov.au, www.ready.gov
None of these hosts appears in any live1-live9 site list or candidate comment, in dev_real_key.yaml, or anywhere else
in this project's benchmark files, and none has been loaded in this project before this check. Start address: the
host root, prefix "/".

Also disclosed:
- live10 was chosen to evaluate phase8i-freeze. It now evaluates phase9-freeze (tagged before the audits are
  commissioned).
- The live10 audits commissioned on 2026-12-12 were interrupted. Their partial outputs were never read; they are moved
  out of the repository unread, and all six audits are commissioned again from the committed brief after phase9-freeze.
- Scoring stays as pre-registered for live9 / live10.

Load check output (2026-12-13):

    https://www.ssa.gov/ status=200 final_same_host=True challenge=False robots 200 allowed=True title='The United States Social Security Administration' -> PASS
    https://www.mass.gov/ status=200 final_same_host=True challenge=False robots 200 allowed=True title='Mass.gov' -> PASS
    CHOSEN ['https://www.ssa.gov/', 'https://www.mass.gov/']
