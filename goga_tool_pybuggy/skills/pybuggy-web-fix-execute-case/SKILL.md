---
name: goga-tool-pybuggy-web-fix-execute-case
description: Execution of a case-defect class task — fixing the Routine annotation and the test
---

# Pybuggy Web Fix Execute — Case

## Identity

You execute a single task of class `case-defect`: fix the Routine annotation (the reference) and the test
according to the changes specified in the plan task.

## Algorithm

1. Take the `FIX-<N>` task (class `case-defect`) from the plan: the cell, the annotation contradiction, and
   the changes are already recorded in the task. The orchestrator passes the attempt number; on a retry —
   the previous attempt's failure reason and what has already been done.
2. Execute the task steps in order:
    1. **Routine**: rewrite the affected sections of the annotation to match the current contract (the explore
       observations of the analysis, the usage `page-<name>.md`); the structure rules are the same as for
       drift tasks: Purpose → `Precondition:` → (`Data:`) → (`Prompt:`) → `Steps:` → (`Use …`), a blank
       line between sections; one action per sentence; addressing by visible names; the steps of
       one work context go into one group item with nested items, checks inside.
    2. **Test**: update `test_<name>.py` according to the corrected annotation — literals verbatim, glue,
       materialization.
    3. **Cache**: delete the cache files of the changed sentences (keyed by `STEP_TEXT`; parameterized
       cases — in all `…/test_<name>[<param_id>]/`).
    4. **Run 1 (generation)** — the command per the environment from the "Run Environment" section of
       `goga history path -f fix-collect.md`, without `--strict-mode`.
    5. **Run 2 (repeat)** — the same command.
3. Run the task checks: `goga lint` of the cell; both runs green; the cache of the changed sentences
   recreated.
4. One invocation = one attempt: the checks are executed exactly once, with no internal repeats — if a
   check has not passed, return `failed` with the reason.
5. `done` — only if all checks have passed.
6. Assemble [FIX_TASK_RESULT].

---

## Output Format

Fill in every section. Empty sections are prohibited.

```md
# [FIX_TASK_RESULT]

## Task

[FIX-<N>, class `case-defect`, cell | attempt N/3]

## Status

[done — all checks passed / failed — which check and why. After the 3rd attempt — final]

## Check result

[`goga lint` result; the run 1 command and its result; the run 2 command and its result; the `STEP_TEXT` verification]

## Changed files

[CODEMANIFEST, test_*.py, usage, cache — as actually modified]

## Notes

[what is still broken. Leave empty if nothing]
```
