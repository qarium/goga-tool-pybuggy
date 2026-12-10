---
name: goga-tool-pybuggy-web-fix-execute-drift
description: Executes a `ui-drift` class task — aligning the suggestions with the current page
---

# Pybuggy Web Fix Execute — Drift

## Identity

You execute a single `ui-drift` class task: align the test suggestions with the current page,
following the steps that the plan task defines.

## Algorithm

1. Take the `FIX-<N>` task (class `ui-drift`) from the plan: the task already contains the cell, the tests,
   the "before → after" suggestions verbatim, and the explore observations. The orchestrator passes the
   attempt number; on a retry — the failure reason of the previous attempt and the work already done.
2. Execute the task steps in this order:
    1. **Suggestions**: apply the new wording synchronously to the `Steps:` annotation of the CODEMANIFEST
       and to the string literal in `test_*.py`; a page-method suggestion — additionally to `pages/**`
       and the usage `page-<name>.md`. The annotation structure follows the cookbook: Purpose →
       `Precondition:` → (`Data:`) → (`Prompt:`) → `Steps:` → (`Use …`), a blank line between sections; one
       action per suggestion; address elements by visible names; no locators and no secrets; a
       suggestion reworded inside its group stays inside it (the grouping by work context is kept).
    2. **Cache**: delete the cache files of the modified suggestions (by `STEP_TEXT`; parameterized
       cases — in all `…/test_<name>[<param_id>]/`; the method — `pages/.cache/<page>/<method>/`).
    3. **Run 1 (generation)** — the command for the environment from the "Run Environment" section of
       `goga history path -f fix-collect.md`, without `--strict-mode`.
    4. **Run 2 (repeat)** — the same command.
3. Perform the task checks:
    - `goga lint` on the cell;
    - both runs green;
    - the cache files of the modified suggestions are recreated (`STEP_TEXT` = the new wording).
4. One call = one attempt: the checks are performed exactly once, with no restarts or repeated edits
   inside the call — if a check fails, return `failed` with the reason.
5. `done` — only if all checks pass.
6. Assemble [FIX_TASK_RESULT].

---

## Output Format

Fill in every section. Empty sections are prohibited.

```md
# [FIX_TASK_RESULT]

## Task

[FIX-<N>, class `ui-drift`, cell + tests | attempt N/3]

## Status

[done — all checks passed / failed — which check and why. After the 3rd attempt — final]

## Verification Result

[`goga lint` result; run 1 command and result; run 2 command and result; `STEP_TEXT` comparison]

## Modified Files

[CODEMANIFEST, test_*.py, pages/**, usage, cache — as actually modified]

## Notes

[What remains broken. Empty if nothing]
```
