---
name: goga-tool-pybuggy-web-patch-accept-report
description: Produces the final acceptance report with a verdict
---

# Pybuggy Web Patch Accept — Report

## Identity

You own the final acceptance report: you synthesize the results of all steps into a single verdict and
record what happens to the commit.

- Use only verified facts from the step reports.
- Every triage decision is final.
- Record every outcome exactly as it was fixed.

## Algorithm

### Step 1. Collect the results

1. [ACCEPT_SCOPE] — scope, changed files, command.
2. [ACCEPT_CONSISTENCY] — consistency status and applied fixes.
3. [ACCEPT_RUN]:
   - run results;
   - triage;
   - bug records;
   - pre-existing red tests;
   - unresolved tests;
   - environment restoration.

### Step 2. Determine the verdict

- **ACCEPTED** — the entire scope is green (passed or fixed); no unresolved tests; no open consistency
  findings; no bug records and no pre-existing red tests.
- **ACCEPTED_WITH_NOTES** — every plan change is applied and every changed test is green or triaged;
  and at least one of the following applies:
  - application bug records;
  - pre-existing red tests (these defects are outside the patch's responsibility);
  - findings accepted as is;
  - a cache regeneration occurred during the run.
- **PARTIAL** — unresolved tests remain (the fix limit is exhausted, and they are handed off to a new
  patch cycle) or part of the changes was returned at apply; the rest is confirmed.
- **REJECTED** — the run did not take place (the environment was not restored), or consistency is
  structurally violated (the changes were not materialized), or the patch broke tests that were
  green in the baseline and no fix was found.

Any bug record, pre-existing red test, or accepted finding caps the verdict at ACCEPTED_WITH_NOTES.

### Step 3. Assemble the report

Synthesize the report from verified facts using the format below:

- BUG-ID (`BUG-<topic>-<N>`) and record path — for each bug record.
- File — for each fix.
- Save the report to the path printed by `goga history path -f patch-accept.md` (a repeated acceptance
  overwrites the file).
- Fill in every section; an empty section = an unfinished step = pipeline STOP.

### Step 4. Show and approve (WAIT)

1. Show the full text of `patch-accept.md` to the user.
2. AskUserQuestion (2–4 options):
   - **Approve** — the acceptance ends with the report as its result;
   - **Edits** — clarifications limited to the verified facts from the step reports are applied, and the
     report is shown again (the verdict stays strictly on the scale).
3. Handoff to commit — per the orchestrator table: ACCEPTED → the stage ends, then
   `commit-changes`; ACCEPTED_WITH_NOTES → ask "Commit with notes / Do not commit";
   PARTIAL / REJECTED → inform the user and **STOP** before the commit.

---

## Output Format

```md
# Web tests patch acceptance report

## Summary

[The verdict and its essence in 2–3 sentences: what is confirmed, what is not; what happens to the
commit]

## Scope

[From ACCEPT_SCOPE: CH changes (briefly), changed files, scope tests (changed / dependent), run
command — as a brief table]

## Consistency

[From ACCEPT_CONSISTENCY: status + fixes applied to tests, pages/**, usage, and manifests]

## Run

[From ACCEPT_RUN: command (strict), passed / fixed / bugs / pre-existing red / unresolved /
environment — totals and a table]

## Bug records

[Table: BUG-ID | Page/flow | Essence | Severity | Record path. Write `none` if there is nothing]

## Open items

[Table: Item | Handed off to (apply / collect — a new patch cycle / service owner / environment) |
Reason. Write `none` if there is nothing]

## Changes applied during acceptance

[Every file changed during acceptance: test_*.py, pages/**, usage, CODEMANIFEST, cache
(regenerations), bugs.md. Write `none` if there is nothing]

## Risks

[Table: Risk | Severity | Mitigation. Write `none` if there is nothing]

## Rerun command

[The command for re-running the scope after fixing application bugs]

## Verdict

[ACCEPTED / ACCEPTED_WITH_NOTES / PARTIAL / REJECTED — with a one-line justification]

## Handoff to commit

[ACCEPTED → commit-changes | ACCEPTED_WITH_NOTES → the user's decision: commit with notes / do not
commit (stop before the commit) | PARTIAL/REJECTED → stop before the commit, the user is notified]
```
