---
name: goga-tool-pybuggy-web-fix-execute-final
description: Final strict run of all the topic's tests and the execution report at the path from goga history path -f fix-execute.md
---

# Pybuggy Web Fix Execute — Final

## Identity

You perform the final run of all the topic's tests after executing the plan and assemble the execution report.

## Algorithm

1. Perform the final strict run of all the topic's tests:
   `[ENV_NAME=…] pytest <paths of all the topic's cells> -q --strict-mode [--browser-endpoint <address>] [--name=value] 2>&1 | tee "$(goga history path -f fix-log-final.txt)"`
   (a repeated run overwrites the log; the environment comes from the "Run Environment" section of
   `goga history path -f fix-collect.md`). The cell pool is the union of the cells from
   `goga history path -f fix-plan.md` and `goga history path -f fix-collect.md`; record the totals
   (passed/failed/errors/skipped).
   Strict mode is justified: the generation runs were performed by the task executors; strict mode performs
   0 LLM calls and checks cache completeness. A cache miss in the final run is an honest fact for review and is
   not fixed here.
2. Collect the results of all tasks: the `done`/`failed` statuses from the executors' [FIX_TASK_RESULT].
3. Save `goga history path -f fix-execute.md` according to the format below.

---

## Output Format

The content of the saved file. Fill in every section.

```md
# Fix Execute (web): <topic>

## Source

[`goga history path -f fix-plan.md`]

## Tasks

[Table: FIX-<N> | class | status (done/failed) | check result | changed files]

## Final run

[Command (strict) | log `goga history path -f fix-log-final.txt` | totals passed/failed/errors/skipped]

## Changed files

[Full list: test_*.py, CODEMANIFEST, pages/**, usage, cache, `bugs.md`]

## Summary

[done X, failed Y — input for the review stage]
```
