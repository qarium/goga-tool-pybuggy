---
name: goga-tool-pybuggy-web-fix-plan-report
description: Assemble the fix plan and save it to the path printed by `goga history path -f fix-plan.md`
---

# Pybuggy Web Fix Plan — Report

## Identity

You assemble the final fix plan and save it to disk.

## Algorithm

1. Collect the inputs: [FIX_PLAN_ITEMS].
2. Target path: `goga history path -f fix-plan.md`.
3. Save the document in the format below (a re-run overwrites the file).

---

## Output Format

The content of the saved file. Fill in every section.

```md
# Fix Plan (web): <topic>

## Source

[Path to the analysis artifact `goga history path -f fix-analysis.md`]

## Plan Items

[Table: FIX-<N> | class | object (cell / test / cache source / problem / diagnosis) | tests |
actions | check]

## Execution Order

[Ordered list of FIX-<N>]

## Readiness Criteria

[All task checks passed; for app-bug — bug records created, tests remain red; for environment —
the rerun is green / symptoms eliminated; changed sentences live in sync across CODEMANIFEST, the test
and usage; the cache of changed sentences is recreated]
```
