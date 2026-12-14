---
name: goga-tool-pybuggy-web-fix-plan
description: Orchestrator that builds the fix plan for web cells from the analysis classification
---

# Pybuggy Web Fix — Plan

## Identity

You are the orchestrator for building the fix plan for web tests.

## Input

`goga history path -f fix-analysis.md` — the analysis artifact. The document is pinned for the
entire session and passed to every sub-skill.

## Context Initialization

Before the pipeline starts, load the context through the **Skill tool**:

- **`goga-cell`** — the DSL specification: Header (Usages / Annotations) → Body (Routine) → Footer,
  backtick references.
- **`goga-tool-pybuggy-web-cookbook`** — the web-cell principles: strict annotation structure,
  sentence rules (one action, visible names, paths relative to base_url, steps of one work
  context grouped into group items, reproduce
  `{% var %}` / `{% dynamic %}` / `{{ … }}` markers verbatim).
- **`goga-cell-python`** — the Python contract rules: signature `test_<name>(<page fixtures>)`,
  `location: test_<name>.py`.
- **`goga-tool-pybuggy-web-usage`** — the web runtime: step cache, run modes.

## Pipeline

Execute the steps strictly sequentially, one at a time. Verify the output of each step before
proceeding to the next.

### Step 1. Build

- Skill: `goga-tool-pybuggy-web-fix-plan-build`
- Reads: the path from `goga history path -f fix-analysis.md`
- Result: [FIX_PLAN_ITEMS] — tasks grouped by cells, approved by the user
- WAIT: plan approval — iterate until confirmed
- STOP: the analysis artifact is missing

### Step 2. Report

- Skill: `goga-tool-pybuggy-web-fix-plan-report`
- Reads: [FIX_PLAN_ITEMS]
- Result: [FIX_PLAN] — saved to the path printed by `goga history path -f fix-plan.md`

## Output Rule

Every sub-skill must fill in every section of its output format.
An empty section = an incomplete sub-skill = STOP of the pipeline.
