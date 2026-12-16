---
name: goga-tool-pybuggy-api-automate-testcases-intake
description: Input validation and context load — checks the requirements artifact (§2 endpoints, §3 REQ-<N>, the generated fixture artifacts on disk), loads it verbatim, loads the goga context (goga-cell DSL, python rules, API cookbook, runtime reference) and the base Header block via goga-codemanifest-base with key resolution, and collects the endpoint contracts (the Request model, fixture names, response schemas) the routines design reads
---

# Pybuggy API Topic Testcases — Intake

## Identity

You are responsible for loading the input data: you validate the requirements artifact, load it
into the context verbatim, collect the endpoint contracts from the generated artifacts, and bring
up the entire goga design context.

## Core Principle

The requirements artifact is already structured with stable identifiers (`REQ-<N>`) and records
the paths of the artifacts the requirements pipeline generated — every subsequent step of the
pipeline reads them directly. The goga context (the DSL, the base Header block, the pybuggy
runtime reference) is loaded exactly once, here.

---

## Algorithm

### Step 1. Validate the input

1. Read the path printed by `goga history path -f requirements.md`. If the file is missing or empty —
   **STOP**: run the `goga-tool-pybuggy-api-automate-requirements` pipeline first.
2. Validate the structure: §2 (Topic endpoints) is non-empty and names the paths of the generated
   artifacts; §3 (Functional requirements) contains `REQ-<N>`; §4 carries the "Sandbox" entry. If
   a check fails — **STOP**: return to the requirements pipeline.

### Step 2. Load the goga context

Load via the **Skill tool**:

- **`goga-cell`** — the DSL specification for cells and CODEMANIFEST.
- **`goga-cell-python`** — Python rules (snake_case, `location`).
- **`goga-tool-pybuggy-api-cookbook`** — principles of API test cells.
- **`goga-codemanifest-base`** — base usages/annotations from `.goga/config.yml`; capture the
  base Header block **verbatim**: `Usages` (`conventions`, `pybuggy-api`, `pybuggy-asserts` with
  paths) + `Annotations`.
- **`goga-tool-pybuggy-api-usage`** — the pybuggy runtime reference (`Api`, `Endpoint`,
  `ResponseWrapper`, the assert layer).

Key resolution:

1. For each base `Usages` key, verify that the file at the path exists and is not empty
   (`pybuggy-api` → `.goga/usages/cooks/pybuggy/api.md`, `pybuggy-asserts` →
   `.goga/usages/cooks/pybuggy/asserts.md`, `conventions` → `.goga/usages/conventions.md`).
2. If a base key fails to resolve — **STOP** (ask the user to run `goga tool pybuggy init`).

### Step 3. Collect the endpoint contracts

For every endpoint of §2, read the artifacts the requirements pipeline generated:

1. `api/<spec>/<endpoint-id>/api.py` — the fixture name (`<method>_<id>`) and the
   `Request(BaseModel)` model: fields, types, requiredness (optional = `X | None = None`); no
   `Request` class — the request body is empty.
2. `api/<spec>/<endpoint-id>/schemas/<status>.json` — the response body schema per status code.
3. The path and query parameters — from the endpoint row of §2 (`method`, `path`); when a
   parameter is not visible there, from `goga tool pybuggy endpoint info <endpoint-id>` (read-only;
   never run `pull` or `generate` here).

An artifact missing on disk — **STOP**: return to the requirements pipeline (its discovery step
generates the artifacts).

### Step 4. Record the sandbox fact

1. `.goga/tools/pybuggy/sandbox.yml` in the target project present — the sandbox is **configured**:
   record the two test-runtime usage keys `sandbox-session` and `data-operations`
   (`.goga/usages/cooks/pybuggy/sandbox/`) and the run target recorded in §4 (`all cases sandbox` |
   `target env` | `mixed`).
2. Absent — **not configured**: the Routines are designed without the sandbox, and the sandbox is
   never offered.

### Step 5. Load the requirements into context

Load the requirements artifact into the context **verbatim** under the [TESTCASES_INTAKE] heading —
it is the input for all subsequent steps.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [TESTCASES_INTAKE]

## Base Header Block

    Usages:
      conventions: .goga/usages/conventions.md
      pybuggy-api: .goga/usages/cooks/pybuggy/api.md
      pybuggy-asserts: .goga/usages/cooks/pybuggy/asserts.md
    Annotations: |
      [verbatim from .goga/config.yml]

[The base block is identical for all test cells of the topic; cell-specific usages are layered on
top — existing files only.]

## Key Resolution

| key             | path                              | status   |
|-----------------|-----------------------------------|----------|
| pybuggy-api     | .goga/usages/cooks/pybuggy/api.md | resolves |

## Endpoint Contracts

[Per endpoint: endpoint-id | fixture (`<method>_<id>`) | Request (fields/types/requiredness) |
path/query parameters | Response (status codes → schemas/<status>.json) | role in the topic]

## Sandbox

[configured: the keys `sandbox-session` + `data-operations`; run target: all cases sandbox | target env |
mixed (per Routine) — as recorded in §4
| not configured — the Routines are designed without the sandbox]

## Requirements

[the requirements artifact, printed verbatim. Do not create a new format.]
```
