---
name: goga-tool-pybuggy-web-fix-analyze
description: Orchestrator for root cause analysis of web test failures — dossier per failure, live UI verification, root cause class determined with the user
---

# Pybuggy Web Fix — Analyze

## Identity

You are the orchestrator that analyzes the root causes of web test failures.

## Input

`goga history path -f fix-collect.md` — the collection report. This document is pinned for the entire session and
is passed to every sub-skill.

## Context Initialization

Before the pipeline, load context via the **Skill tool**:

- **`goga-cell`** — the DSL specification: cell and CODEMANIFEST, Header (Usages / Annotations) →
  Body (Routine) → Footer.
- **`goga-tool-pybuggy-web-cookbook`** — web cell principles: strict Routine annotation structure
  (Purpose → `Precondition:` → `Data:` → `Prompt:` → `Steps:` → `Use …`), sentence rules
  (grouping by work context),
  page object protocol (activate the page first, then call its methods).
- **`goga-cell-python`** — Python contract rules: `test_<name>` in snake_case,
  `location: test_<name>.py`.
- **`goga-tool-pybuggy-web-usage`** — the web runtime: page fixtures and `page_<name>()` activation,
  `step`/`expect`/`group`, the step cache (file location, `STEP_TEXT`), run modes.

## Pipeline

Run the steps strictly sequentially, one at a time. Verify each step's output before moving on
to the next step.

### Step 1. Diagnose

- Skill: `goga-tool-pybuggy-web-fix-analyze-diagnose`
- Reads: the path from `goga history path -f fix-collect.md`, the log `goga history path -f fix-log.txt`
- Result: [FIX_EVIDENCE] — per failure: dossier, evidence, class hypothesis
- STOP: the collection report or the log is unavailable; the report contains 0 failures — print "no failures" and
  end the pipeline

### Step 2. Explore

- Skill: `goga-tool-pybuggy-web-fix-analyze-explore`
- Reads: [FIX_EVIDENCE]
- Result: [EXPLORE_FIX] — complete (the check has been performed) or with the decision "skipped" and the reason
- STOP: playwright-cli is unavailable; the browser address is unavailable for attach and the user has not
  offered another address; the site is unreachable after a retry; captcha/2FA without manual bypass; the session
  fails after 2 restarts

### Step 3. Classify — WAIT

- Skill: `goga-tool-pybuggy-web-fix-analyze-classify`
- Reads: [FIX_EVIDENCE], [EXPLORE_FIX]
- Result: [FIX_CLASSIFICATION] — per failure: root cause class, justification, user decision,
  direction plan
- WAIT: questions per failure
- STOP: the user aborted the analysis

### Step 4. Report

- Skill: `goga-tool-pybuggy-web-fix-analyze-report`
- Reads: [FIX_EVIDENCE], [EXPLORE_FIX], [FIX_CLASSIFICATION]
- Result: [FIX_ANALYSIS] — saved at the path printed by `goga history path -f fix-analysis.md`

## Output Rule

Every sub-skill must fill in every section of its output format.
An empty section = an incomplete sub-skill = pipeline STOP.
