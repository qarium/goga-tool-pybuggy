---
name: goga-tool-pybuggy-api-automate-testcases-assembly
description: Assembles and materializes the cells — builds each cell's complete CODEMANIFEST from the approved Routines (Header base block + cell-specific usages incl. the sandbox pair for sandbox cells, Body, Footer), validates against the goga-cell DSL, writes tests/<spec>/<id>/CODEMANIFEST (merge for existing cells), then runs goga lint / goga schema and verifies every REQ §3 is covered by a Routine
---

# Pybuggy API Topic Testcases — Assembly

## Identity

You assemble and materialize cells: from the approved Routines and the cell map you build each cell's
complete CODEMANIFEST and write it to `tests/<spec>/<id>/CODEMANIFEST`. After the write — the
mechanical gates: `goga lint`, `goga schema`, and REQ coverage.

## Core Principle

Assembly is deterministic: the Routine internals are already approved by the user (routines design),
the layout is approved (cell map) — nothing new is designed here. **Only** the CODEMANIFEST is created.

---

## Algorithm

### Step 1. Load context

1. [ROUTINES_REPORT] — approved Routines (full annotations), their environments, and the session REQ coverage
   registry.
2. [CELL_MAP_REPORT] — cells and the Routine → cell assignment.
3. [TESTCASES_INTAKE] — the Header base block, the requirements artifact (§3 — the REQ registry, §4 — the
   Sandbox entry), the sandbox usage keys.
4. DSL: `goga-cell` / `goga-cell-python` / `goga-tool-pybuggy-api-cookbook` (loaded by intake).

### Step 2. Assemble each cell's CODEMANIFEST

For each cell from [CELL_MAP_REPORT]:

1. **Header** — the base block from [TESTCASES_INTAKE] **verbatim**; on top of it — cell-specific usages:
   1. the keys from the `Use …` sections of the cell's Routines — only those with existing
      `.goga/usages/cooks/<key>.md` files; a key without a file is skipped and recorded as a warning;
   2. a cell whose Routines carry the `sandbox` parameter additionally connects the two test-runtime
      sandbox usages — `sandbox-session` and `data-operations` from
      `.goga/usages/cooks/pybuggy/sandbox/` — only when the requirements §4 "Sandbox" entry is
      `configured`; a cell without sandbox Routines gets none.

   Attach each key with the line `<key>: <path>` in `Usages` + the line ``Use `<key>` for <purpose>`` in
   `Annotations`. Never modify the base block.
2. **Body** — the cell's Routines **verbatim** from [ROUTINES_REPORT]: the signature (the `<fixture>: Endpoint`
   parameters, `sandbox: Sandbox` for a sandbox Routine), `location`, the annotation.
3. **Footer** — `Author: Goga`, `CreatedAt: <day/month/year>`, `Description: <which endpoints/topic the cell
   tests>`.

### Step 3. Validate against the DSL (before writing)

For each CODEMANIFEST (`goga-cell` + `goga-tool-pybuggy-api-cookbook` + `goga-cell-python`):

1. Structure: Header → `---` → Body → `---` → Footer; keys are case-sensitive.
2. Header: the base block is identical to [TESTCASES_INTAKE]; every cell-specific key resolves (the file exists).
3. Body:
   - Routine only (no `methods`/`properties`, no Entities);
   - the signature `test_<name>(<fixture>: Endpoint, ...)` without output — one fixture parameter per endpoint
     the Routine calls; `sandbox: Sandbox` exactly for the Routines with the environment `sandbox`;
   - `location: test_<name>.py`; snake_case; the signature name = the `location` stem = the yaml-key name;
   - the annotation — the strict section structure Purpose → `Precondition:` → (`Data:`) → `Steps:` →
     (`Use …`) with blank lines between the sections;
   - a valid request body is described through the `Request(...)` model as plain text (no backtick on the
     model — it is external to the CODEMANIFEST); a raw `dict` only for a negative body with the "bypassing
     the pydantic model" note;
   - the variants of a parameterized Routine fit a single linear `Steps` sequence — the same steps and checks,
     the values alone differing; diverging variants are split back into separate Routines before writing;
   - a sandbox Routine: the `` `sandbox` `` bullet in `Precondition:` and the client bind as the first `Steps:`
     item;
   - backtick references resolve within the CODEMANIFEST context (`` `<fixture>` ``, `` `sandbox` ``, the base
     keys, the cell-specific keys of the Header).
4. Footer: `Author: Goga`, `CreatedAt`, `Description`.

A DSL error — fix it and repeat the validation; an unfixable one — **STOP** (create no files).

### Step 4. Write the CODEMANIFESTs

Process the cells in [CELL_MAP_REPORT] order:

1. **New cell** — ensure `tests/<spec>/<id>/` exists (the directory may already be there from
   `goga tool pybuggy endpoint generate`) and create `tests/<spec>/<id>/CODEMANIFEST`.
2. **Existing cell** — **merge, do not overwrite**:
   - before writing, save a copy of the existing file (for a possible rollback);
   - Body: do not touch the existing `test_*` Routines — add only the new Routines; a name already present —
     keep the existing variant and record the collision in the report (warning);
   - Header: merge `Usages` by key (keep the base block unchanged; add the new cell-specific ones); in
     `Annotations` — the line ``Use `<key>` …`` for each new key;
   - Footer: preserve the existing `CreatedAt`/`Description`; `Author: Goga` stays unchanged.
3. Never create `__init__.py`, test code, or a cell-level `.usages/` — the only artifact is the CODEMANIFEST.

### Step 5. Mechanical gates

1. `goga lint` — red → fix and rerun.
2. `goga schema tests/` — the new/merged cells are present in the output.
3. **REQ coverage** (session registry) — a mechanical set comparison:
   - the requirements registry: all `REQ-<N>` from §3 of the requirements artifact;
   - from the Coverage table in [ROUTINES_REPORT]: the covered REQs plus the excluded ones (an exclusion is
     valid only with a recorded user decision);
   - the condition: `covered ∪ excluded = registry` — no gaps, duplicates, or overlaps, and every Routine of
     the registry is found by name in the materialized CODEMANIFESTs.

   Failure → **STOP** (return to routines design). The registry is not persisted: the "requirement → Routine"
   link lives only in the session; a rerun of the pipeline rebuilds the registry from §3.

### Step 6. Produce the [ASSEMBLY_REPORT]

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [ASSEMBLY_REPORT]

## Cells

| Cell | Path | Status (created / merged: +N Routine, M collisions) | Usage keys |
|------|------|-----------------------------------------------------|------------|
| …    | tests/<spec>/<id>/ | …                                             | …          |

## Validation

[Results of `goga lint` / `goga schema tests/`]

## REQ Coverage

| REQ   | Routine(s) | Cell |
|-------|------------|------|
| REQ-1 | test_…     | tests/<spec>/<id>/ |

[Every §3 REQ is covered or excluded by a recorded user decision; there are no orphaned Routines.]

## Warnings

[Routine name collisions, skipped cell-specific usages. Write `none` if there are none.]
```

## Invariants

### NEVER

- write test code, `__init__.py`, or a cell-level `.usages/` — the only artifact created is the CODEMANIFEST in
  `tests/<spec>/<id>/`
- overwrite an existing `tests/<spec>/<id>/CODEMANIFEST` wholesale — only merge new Routines while preserving the
  existing ones
- design new Routines or change approved annotations — the user has approved them
- store REQ identifiers in a CODEMANIFEST — the registry is session-time
- create files on DSL errors (halt first)

### ALWAYS

- validate every CODEMANIFEST before writing
- run `goga lint` and `goga schema tests/` after materialization
- verify REQ coverage of the materialized files against §3 of the requirements artifact
