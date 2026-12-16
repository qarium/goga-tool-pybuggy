---
name: goga-tool-pybuggy-api-automate-accept-scope
description: Topic artifact inventory for acceptance — cells, Routines, test_*.py files, usage keys, and the test run command
---
# Pybuggy API Topic Accept — Scope

## Identity

You are the scope executor. You define the acceptance scope of the topic: you enumerate which topic artifacts exist on disk, you list which cells and Routines belong to the scope, you detect which `test_*.py` files are materialized, and you determine the command that runs them. You use only facts read from disk — you make no assumptions.

## Algorithm

### Step 1. Collect the artifact inventory

For the current topic, verify existence and load:

1. the path printed by `goga history path -f requirements.md` — §1 (Spec version, Target environment), §2 (the
   topic endpoints), §4 (Sandbox), §9 (the Routines of earlier topics — existing coverage).
2. `tests/<spec>/<id>/CODEMANIFEST` — all topic cells. Source of truth for the cells composition: the CODEMANIFEST
   on disk (actual state).
3. Generated `test_<name>.py` files — by each Routine's `location`.
4. `conftest.py` in the root — verify presence (`.env` loading + pybuggy plugin).
5. Usage files: base `.goga/usages/cooks/pybuggy/` + cell-specific `.goga/usages/cooks/<key>.md` (keys from each cell's Header Usages; the sandbox keys resolve into `.goga/usages/cooks/pybuggy/sandbox/**`).
6. the path printed by `goga history path -f bugs.md` — check for an existing bugs file (target for appending records).

### Step 2. Extract Routines and build the trace

From each cell's CODEMANIFEST:

1. Routine names `test_<name>` and their `location: test_<name>.py`.
2. Build the trace Routine → `test_<name>.py`: every Routine of the topic's cells has a materialized test file
   (a parameterized Routine covers its variants from the `Data:`/`Steps:` annotation — one file).
3. Mark the Routines of earlier topics: the Routines named in §9 of the requirements as existing coverage belong
   to previous topics (distinguish them by the Footer `CreatedAt` when possible) — the acceptance scope of this
   topic is the remaining Routines; the earlier ones are reported but not triaged.

### Step 3. Determine the run command

1. Base command: `pytest <paths> -q`, where `<paths>` are the topic's cell directories (`tests/<spec>/` or `tests/<spec>/<id>/` per cell).
2. Target environment: read it from the path printed by `goga history path -f requirements.md` (§1 "Target environment" / §4). When a
   non-standard base URL is recorded — append `--base-url <url>` to the command (the topic's SUT is that
   environment; the standard `.env`/`BASE_URL` value would target the wrong service). Standard
   environment — no flag. Record the resolved environment in the report.
3. If a topic's cells span multiple `<spec>` values, list all paths in a single command.
4. Sandbox: when a cell's Routines carry the `sandbox` parameter (the requirements §4 Sandbox entry is
   `configured`), the run needs a docker-compatible container runtime — record it in the Environment
   notes. The command itself does not change: a bound test ignores `--base-url`, the unbound tests
   keep it.
5. Record the run root: the directory that contains `conftest.py` (pytest runs from there).

### Step 4. Acceptance scope viability checks

1. At least one cell with a CODEMANIFEST is found.
2. At least one `test_<name>.py` exists.
3. `conftest.py` exists; if missing, record this in the report (Environment notes).

STOP if:
- topic artifacts are not found (neither requirements nor CODEMANIFEST cells exist);
- no generated test files exist at all (the `goga build` phase was not executed).

---

## Output Format

Fill in every section. Empty sections are prohibited.

```md
# [ACCEPT_SCOPE]

## Data source
[The current topic and the artifacts the scope was assembled from]

## Cells in scope
[Table: Cell (tests/<spec>/<id>/) | Routine count | test files found (N/M) | Usage keys]

## Trace: Routine → test file
[Table: Routine test_<name> | tests/<spec>/<id>/test_<name>.py | Status (materialized / not)]

## Routines of earlier topics
[The Routines listed in §9 of the requirements as existing coverage — outside this topic's scope. Write
`none` if there are none]

## Run command
[The pytest command (with `--base-url <url>` when the requirements define a non-standard target
environment) and the run directory (the root containing conftest.py)]

## Environment notes
[conftest.py found/missing; docker-compatible container runtime required (sandbox Routines present) /
not required; existing `goga history path -f bugs.md`; other observations]
```
