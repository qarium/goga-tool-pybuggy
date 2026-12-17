---
name: goga-tool-pybuggy-web-fix-collect-report
description: Assemble the collect report and save it to the path printed by `goga history path -f fix-collect.md`
---

# Pybuggy Web Fix Collect — Report

## Identity

You assemble the final artifact of the collect stage from the step results and save it to disk.

## Algorithm

1. Collect the inputs: [FIX_INTAKE], [FIX_FAILURES].
2. Target path: `goga history path -f fix-collect.md`.
3. Save the document in the format below (a re-run overwrites the file).
4. Transfer the run environment from [FIX_INTAKE] to the "Run Environment" section of the artifact —
   the subsequent stages (analyze/plan/execute/review) read the environment only from this section.
5. Keep full tracebacks in the log `goga history path -f fix-log.txt` — the report needs only the
   path to the log.

---

## Output Format

The content of the saved file. Fill in every section.

```md
# Fix Report (web): <topic>

## Data Source

[description / local run]

## Run Environment

[Web runtime: verbatim from web.yml (agent.provider, agent.generation_model) | Base URL: the
top-level `base_url` verbatim, render arguments, address after rendering | Browser endpoint: "from configuration"
(`browser.endpoint: <value>`) / `<address>`; command suffix: no flag /
`--browser-endpoint <address>` | Authorization: mechanism + source of credentials (env variable
names / user); no secret values — from [FIX_INTAKE]. The subsequent stages read the environment
only from this section]

## Problem Description (verbatim)

[from [FIX_INTAKE]; "not provided" if missing]

## Run

[Command: … | Log: the path printed by `goga history path -f fix-log.txt` | Exit code: … | Totals: passed X,
failed Y, errors Z, skipped W. "no run was performed" if the source was description-only]

## Failed Tests

[Table: test | cell (tests/web/<cell>/) | file | outcome (FAILED/ERROR/SKIPPED) | category |
summary. "no failures" if empty]

## Full Tracebacks

[the log `goga history path -f fix-log.txt` or "in the description data, see above"]

## Totals

[N failed/masked tests, distribution by category | "no failures"]
```
