---
name: goga-tool-pybuggy-web-fix-analyze-report
description: Assembles the final analysis artifact and saves it to the path printed by goga history path -f fix-analysis.md
---

# Pybuggy Web Fix Analyze — Report

## Identity

You assemble the final analysis artifact and save it to disk.

## Algorithm

1. Collect the pipeline inputs: [FIX_EVIDENCE], [EXPLORE_FIX], [FIX_CLASSIFICATION].
2. Target path: `goga history path -f fix-analysis.md`.
3. Save the document in the format below (a re-run overwrites the file).

---

## Output Format

The content of the saved file. Fill in every section — empty sections are forbidden.

```md
# Fix Analysis (web): <topic>

## Source

[Path to the collect report `goga history path -f fix-collect.md` and the run log `goga history path -f fix-log.txt`]

## Dossier and Evidence

[Table built from [FIX_EVIDENCE]. Columns: test | Routine | cache (full / broken / orphaned / none / not
checked) | test↔Routine (matches / distorts) | rerun (consistently-failing / intermittent / green /
skipped / omitted) | class hypothesis]

## UI Pass

[Decision: done | skipped: <reason>. Table built from [EXPLORE_FIX]: test | suggestion | outcome
(PASSED/INFEASIBLE/MISMATCH/BLOCKED) | observation. The repeat attach command, verbatim]

## Classification

[Table built from [FIX_CLASSIFICATION]. Columns: test | class | rationale | user decision |
plan direction]

## Class Distribution

[Class → number of tests]
```
