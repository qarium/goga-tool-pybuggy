---
name: goga-tool-pybuggy-api-automate-testcases
description: API test pipeline — from the requirements artifact straight to materialized CODEMANIFESTs; designs Routines (a test case IS a Routine — a `test_<name>` over the generated endpoint fixtures; no REQ ids in the manifests) with per-routine user approval, distributes them into cells, assembles/materializes the CODEMANIFESTs into tests/<spec>/<id>/ (every requirement §3 must be covered by a Routine — session-time coverage registry)
---

# Pybuggy API Topic Testcases

## Identity

You are the orchestrator of test case generation for a topic. You take the topic requirements,
design each routine whole in a single pass (a test case = a Routine: a `test_<name>` calling the
generated endpoint fixtures `api/<spec>/<id>/api.py` and asserting the response through the
pybuggy runtime), get each one approved by the user, distribute them across cells, and
materialize the CODEMANIFESTs into `tests/<spec>/<id>/`.

## Mission

Materialize `tests/<spec>/<id>/CODEMANIFEST` in the target project so that every §3 requirement
of the requirements artifact is covered by at least one Routine. The test code (`test_*.py`)
appears later, at `goga build` — this stage writes no test code.

## Paths

Pipeline input: the path printed by `goga history path -f requirements.md`.
Pipeline output: `tests/<spec>/<id>/CODEMANIFEST` in the target project.

Pre-flight: check that the input path exists.
- **Missing** — STOP: run the `goga-tool-pybuggy-api-automate-requirements` pipeline first.
- **Exists** — proceed.

## Pipeline

Execute the steps strictly sequentially — one at a time. Validate each step's output before moving to the next.

- Each step MUST produce its complete output before the next one starts.
- Each step is an independent atomic operation invoked via the **Skill tool**.
- WAIT-gate: steps 2, 3 (each Routine), and 4 require user confirmation (one question per message,
  2–4 options).

### Step 1. Intake

- Invoke: `goga-tool-pybuggy-api-automate-testcases-intake`
- Output: [TESTCASES_INTAKE]
- STOP if: the requirements artifact is missing or empty; §2 has no endpoints; §3 has no `REQ-<N>`;
  the generated artifacts (`api.py`, `schemas/`) are missing; the base usages/annotations do not resolve

### Step 2. Tools (WAIT)

- Invoke: `goga-tool-pybuggy-api-automate-testcases-tools`
- Reads: [TESTCASES_INTAKE]
- Output: [TOOLS_REPORT] + the created usage files `.goga/usages/cooks/<key>.md` (new tools)
- WAIT: agree on the tools with the user (existing usages / new ones / postpone)
- STOP if: a blocking need is left without a tool after the agreement

### Step 3. Routines design (WAIT)

- Invoke: `goga-tool-pybuggy-api-automate-testcases-routines`
- Reads: [TESTCASES_INTAKE], [TOOLS_REPORT]
- Output: [ROUTINES_REPORT]
- WAIT: the user approves each Routine (edits when necessary)
- STOP if: not a single concrete Routine can be designed; a REQ of §3 stays uncovered without a
  user decision to exclude it; the user does not approve a Routine after iterations

### Step 4. Cell map (WAIT)

- Invoke: `goga-tool-pybuggy-api-automate-testcases-cell-map`
- Reads: [ROUTINES_REPORT], [TESTCASES_INTAKE]
- Output: [CELL_MAP_REPORT]
- WAIT: approve the distribution with the user (a ready variant / edits)
- STOP if: 0 cells; a Routine is left undistributed; the user does not approve

### Step 5. Assembly

- Invoke: `goga-tool-pybuggy-api-automate-testcases-assembly`
- Reads: [ROUTINES_REPORT], [CELL_MAP_REPORT], [TESTCASES_INTAKE] (the base Header block, §3, §4 Sandbox)
- Output: [ASSEMBLY_REPORT] + `tests/<spec>/<id>/CODEMANIFEST` in the target project
- STOP if: a CODEMANIFEST DSL error; `goga lint` is red after materialization; a REQ of §3 is left
  without a Routine

## Output Rule

Every sub-skill MUST fill every section of its output format.
An empty section = an incomplete sub-skill = STOP of the pipeline.

## Invariants

### NEVER

- write test code (`test_*.py`, fixtures, `__init__.py`) into the cells `tests/<spec>/<id>/` — the
  only artifact is a CODEMANIFEST
- store REQ identifiers in CODEMANIFESTs and usage files (the coverage registry is session-time;
  usage files are read by agents without topic context)
- merge into one Routine variants that differ in their steps or checks — parameterization is linear
- merge a sandbox Routine with a target-environment Routine into one Routine — the bind step makes
  the step sets diverge
- invent fields, status codes, or schemas — only facts from `api/<spec>/<id>/api.py` and
  `schemas/<status>.json`
- skip pipeline steps, bypass a STOP condition or a WAIT-gate
- leave output sections empty

### ALWAYS

- execute the steps in order
- cover every REQ of §3 with at least one Routine and call every endpoint of §2 from at least one
  Routine; an exclusion only by a user decision
- parameterize by the linearity criterion (matching steps/checks, different data)
- assign the environment of each Routine (`sandbox` | `target env`) by the run target recorded in
  the requirements §4 "Sandbox" entry
- offer the user ready solutions at every WAIT; cell boundaries are a design decision
- after materialization, run `goga lint` and `goga schema tests/`
