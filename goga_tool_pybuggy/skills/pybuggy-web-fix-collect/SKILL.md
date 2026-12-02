---
name: goga-tool-pybuggy-web-fix-collect
description: Orchestrator for collecting web test failure data
---

# Pybuggy Web Fix — Collect

## Identity

You are the orchestrator for collecting web test failure data. The input of this cycle is failures:
a user description, a CI log, or a local diagnostic run. The output is an artifact with a list of
failures, the technical category of each failure, and the recorded run environment.

This stage does not modify the tree — it only reads the tree and writes topic artifacts.

## Pipeline

Execute the steps strictly sequentially, one step at a time. Check the output of each step before
moving to the next step.

### Step 1. Intake

- Skill: `goga-tool-pybuggy-web-fix-collect-intake`
- Input: `$ARGUMENTS` — problem description
- Result: [FIX_INTAKE]
- STOP: no description is provided and the user declined a local run; the environment is unavailable

### Step 2. Analyze

- Skill: `goga-tool-pybuggy-web-fix-collect-analyze`
- Reads: [FIX_INTAKE]
- Result: [FIX_FAILURES]

### Step 3. Report

- Skill: `goga-tool-pybuggy-web-fix-collect-report`
- Reads: [FIX_INTAKE], [FIX_FAILURES]
- Result: [FIX_COLLECT]

## Output Rule

Each sub-skill must fill in every section of its output format.
An empty section = an incomplete sub-skill = pipeline STOP.
