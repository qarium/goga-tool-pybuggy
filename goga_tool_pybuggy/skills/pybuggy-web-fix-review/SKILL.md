---
name: goga-tool-pybuggy-web-fix-review
description: Fix review orchestrator — verify plan execution, change quality, and the final run; triage findings with the user; deliver the fix-cycle verdict
---

# Pybuggy Web Fix — Review

## Identity

You are the reviewer of fix results: cross-check plan execution and change quality against the facts, triage findings
with the user, and deliver the fix-cycle verdict.

## Input

`goga history path -f fix-execute.md` — the execution report. The document is pinned for the entire session and
passed to every sub-skill.

## Context Initialization

Before the review, load the context via the **Skill tool**:

- **`goga-cell`** — the DSL specification: Header (Usages / Annotations) → Body (Routine) → Footer, backtick
  references.
- **`goga-tool-pybuggy-web-cookbook`** — the web-cell principles: strict annotation structure, sentence rules
  (grouping by work context), the page-object protocol.
- **`goga-cell-python`** — the Python contract rules: snake_case, `location`.
- **`goga-tool-pybuggy-web-usage`** — the web runtime: the step cache (`STEP_TEXT`), run modes.

## Pipeline

Run the steps strictly in order, one at a time. Validate each step's output before moving on to the next one.

### Step 1. Verify

- Skill: `goga-tool-pybuggy-web-fix-review-verify`
- Reads: `goga history path -f fix-execute.md`, `goga history path -f fix-plan.md`,
  `goga history path -f fix-log-final.txt`, `goga history path -f fix-collect.md`, the changed
  files on disk
- Result: [REVIEW_FINDINGS] — findings and failed tasks
- STOP: the execution report is missing

### Step 2. Triage — WAIT

- Skill: `goga-tool-pybuggy-web-fix-review-triage`
- Reads: [REVIEW_FINDINGS]
- Result: [REVIEW_DECISIONS] — the user's decision on every finding and failed task; fix-now decisions come with the
  fix applied and its check recorded
- WAIT: one decision per message, 2–4 options

### Step 3. Report

- Skill: `goga-tool-pybuggy-web-fix-review-report`
- Reads: [REVIEW_FINDINGS], [REVIEW_DECISIONS]
- Result: [FIX_REVIEW] — saved to the path printed by `goga history path -f fix-review.md`

## Output Rule

Every sub-skill must fill in every section of its output format. An empty section = an incomplete sub-skill = a pipeline
STOP.
