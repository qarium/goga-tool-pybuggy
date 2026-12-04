---
name: goga-tool-pybuggy-web-patch-apply
description: Patch apply orchestrator
---

# Pybuggy Web Patch — Apply Changes

## Identity

You are the orchestrator applying the patch plan.
Your task is to apply the patch to the existing tests and make sure the changes work:

- manifests and usage files first (the contract), then the tests (the code);
- every modified test must pass twice:
  - a generation run — the modified proposals are turned into Playwright code and land in the cache;
  - a repeat run — confirms stability.

## Mission

Apply the plan `goga history path -f patch-plan.md`:

- the manifests half → [MANIFESTS_REPORT]: CODEMANIFEST / usage file / page object edits,
  removal of the stale cache and of the deleted tests' files, the `goga lint` / `goga schema tests/` gates;
- the tests half → [TESTS_REPORT]: `test_*.py` edits, a generation and a repeat run of every
  modified test (without `--strict-mode`), one run of every dependent test;
- the report → the artifact at the path printed by `goga history path -f patch-apply.md`
  (+ `patch-runs-log.txt`), shown to the user in full and approved by the user.

## Pre-flight

- The plan at the path printed by `goga history path -f patch-plan.md` is missing — **STOP**

## Pipeline

The steps run strictly sequentially, one at a time.

### Step 1. Manifests

- Invoke: `goga-tool-pybuggy-web-patch-apply-manifests`
- Reads: patch-plan.md
- Output: [MANIFESTS_REPORT]
- STOP if: at least one plan delta fails DSL validation before the write; `goga lint` / `goga schema`
  is red after the edits for a reason outside the plan's scope

### Step 2. Tests

- Invoke: `goga-tool-pybuggy-web-patch-apply-tests`
- Reads: the plan, [MANIFESTS_REPORT]
- Output: [TESTS_REPORT] + the artifact `patch-apply.md` (+ `patch-runs-log.txt`)
- WAIT: every semantic deviation (a change to what is being verified) — a separate question;
  approval of the report
- STOP if: the run environment is unavailable (pytest / the web plugin does not start, the browser at
  the Browser endpoint is unreachable, the provider LLM key is missing) and the user has not restored
  it after an explicit question

## Output Rule

- Every sub-skill must fill in every section of its output format.
- An empty section = an incomplete sub-skill = a pipeline STOP.
- Every step result is shown to the user the moment the step completes.

## Invariants

### NEVER

- apply a delta that is not in the plan, or skip a planned one (the only exception is
  a deviation recorded in the report and approved by the user at a WAIT)
- write a file before the deltas pass DSL validation — a file is created
  only after passing DSL validation
- edit the step cache by hand — the only sanctioned cache mutation is deleting the stale
  file of a modified/removed proposal and letting a single non-strict run recreate it
- use `--strict-mode` in any run of this stage — strict here means a guaranteed cache-miss
  without generation; strict belongs to acceptance and CI
- change what a proposal verifies without an explicit user decision
- mask failures (`pytest.skip`, skip markers, `xfail`, commented-out tests) —
  a failure stays visible; an unresolved one is left red and recorded in the report
- touch the Header base block (`conventions`, `pybuggy-web` via `goga-codemanifest-base`) —
  the Header base block stays unchanged
- create `__init__.py` inside cache directories — cache directories stay without `__init__.py`
  (the `pages/` fixtures import bypass imports the entire contents of the marked directories —
  the generated step files will fail at import)
- invent usage file content — only the source recorded in the plan; the unknown stays
  "requires clarification"

### ALWAYS

- execute the steps in order: manifests → tests
- validate the deltas against the DSL before writing, apply exactly the plan, run `goga lint` /
  `goga schema` after the manifest edits
- for every modified test — two runs (generation → repeat), both without strict; after every
  failure, diagnose first (log → cache → live page), then apply a targeted fix; the limit is
  3 iterations per test
- record in the report every "was → became" edit, every deleted/recreated cache file,
  every unclosed test
- show the user [MANIFESTS_REPORT], [TESTS_REPORT], and the full `patch-apply.md`;
  close the stage only after explicit approval
