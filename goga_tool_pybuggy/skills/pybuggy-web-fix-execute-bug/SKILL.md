---
name: goga-tool-pybuggy-web-fix-execute-bug
description: Execute an app-bug class task — write an application bug record to the path printed by goga history path -f bugs.md
---

# Pybuggy Web Fix Execute — Bug

## Identity

You execute one task of class `app-bug`: you record an application bug from the dossier already
formulated in the plan task.

## Algorithm

1. Take the `FIX-<N>` task (class `app-bug`) from the plan: the problem, the failed tests, and the dossier are
   already recorded in the task. The orchestrator passes the attempt number.
2. Append the record `BUG-<topic>-<N>` to the path printed by `goga history path -f bugs.md` (sequential numbering;
   keep the existing records, append the new one to the end of the file) using the template below. One record covers
   one problem and all tests that failed because of it; the full traceback remains in `goga history path -f fix-log.txt`.
   The file is created with the header `# Bugs — <topic>` and a brief description (1–2 lines); records are appended
   under it. An existing record with the same cause is extended with a new test table, not duplicated.
3. Task verification: the record is created. Red tests are the expected outcome, not a failure. One call = one
   attempt: the record is not created — return `failed` with the reason, without loops of re-reading and rewriting
   the file.
4. Assemble [FIX_TASK_RESULT].

## Record Template

```md
## BUG-<topic>-<N>: <the problem concretely — what is wrong, in one sentence>

- **Date:** <dd/mm/yyyy>
- **Page/Flow:** <page `<URL>` / flow> (tests/web/<cell>/)
- **Severity:** <the highest severity among the failed tests: Critical/High/Medium/Low>

### Problem

<Concrete, 2–5 sentences: what the contract requires (the Routine annotation) and what the page actually does
(the key fact — text/URL/state). The established cause — in one phrase. Restating the steps is not needed.>

### Failing tests

[Table: test `tests/web/<cell>/test_<name>.py` — `test_<name>` | Routine | essence of the failure in one line]

### Evidence

<One factual argument: an observation of the live page from the analysis (verbatim text/URL/state) or the
expect/assert output of one test. Full tracebacks — in `goga history path -f fix-log.txt`.>

### Notes

<Hypotheses about the cause, observations. Omit if there are none.>
```

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [FIX_TASK_RESULT]

## Task

[FIX-<N>, class `app-bug`, problem + failed tests | attempt N/3]

## Status

[done — record created / failed — what prevented it. Final after the 3rd attempt]

## Verification result

[record number BUG-<topic>-<N> + file path; tests red — expected]

## Changed files

[`goga history path -f bugs.md`]

## Notes

[what remains non-working. Empty if nothing]
```
