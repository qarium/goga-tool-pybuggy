---
name: goga-tool-pybuggy-web-fix-plan-build
description: Building plan tasks from the classification — merge rules, per-class instructions, execution order, user approval
---

# Pybuggy Web Fix Plan — Build

## Identity

You are the web test fix plan builder. You build tasks from the analysis classification: group
failures by merge rules, assign actions by task class, define the execution order,
and obtain the user's approval of the plan.

## Algorithm

### Step 1. Read the analysis artifact

Input: the tables "Dossier and evidence", "UI pass", "Classification" (test | class |
justification | user decision | plan direction). Dependency: the run environment — from
the "Run environment" section of `goga history path -f fix-collect.md`; each task verification
command is built from it: the prefix `ENV_NAME=…`, the suffix `--browser-endpoint <address>` / `--name=value`.

### Step 2. Group failures into tasks

Apply the rules of the "Merge rules" section. Each task gets a sequential number `FIX-<N>`.

### Step 3. Assign actions by class

Transfer the actions from the "Per-class instructions" section into each task concretely: test, cell,
and method names; "before → after" suggestion wordings verbatim (the new wording comes
from the classify decisions and the explore observations); exact paths of the cache files to delete.

### Step 4. Define the task order

Apply the rules of the "Execution order" section. Each task ends with its own verification;
the next task starts only after it.

### Step 5. Get the plan approved — WAIT

Show the plan in full; ask the user: approve / adjust. Iterate until approved.

### Step 6. Emit [FIX_PLAN_ITEMS]

---

## Merge rules

1. All failures of one cell `tests/web/<cell>/` with the same class form one task: fix
   one cell for one reason — cohesive work with one verification.
2. Different classes within one cell form different tasks.
3. `app-bug` — one task per problem: failures with one cause (one expectation↔fact
   discrepancy) are grouped into one bug record with the list of tests; different causes produce
   different records.
4. `environment` — one task per environment diagnosis: all tests with this diagnosis.
5. `cache-defect` — one task per cache source: the test cache or the shared method cache (`pages/.cache/<page>/<method>/`);
   deleting the method cache affects all calling tests — they are included in the task, even from other cells.

## Per-class instructions

### `environment` — restore the environment

- Actions per diagnosis: check/start the browser with remote debugging at the Browser endpoint address; site availability
  (the top-level `base_url` after rendering); the LLM provider key in the environment; the network. Write the actions
  in the task concretely.
- Verification: rerun of the affected tests with the same command (environment — from `fix-collect.md`, without strict) —
  the class symptoms are eliminated (browser/site/LLM/network). A test that stays red for a new reason is
  material for a new fix cycle; the environment is considered restored.

### `cache-defect` — rebuild the cache

- Actions:
    1. Delete the named cache files: the test suggestion — by `STEP_TEXT` in
       `tests/web/<cell>/.cache/test_<name>/test_<name>/` (a parameterized case — in all
       `…/test_<name>[<param_id>]/`); the method suggestion — the files `pages/.cache/<page>/<method>/`.
       Never edit the cache — only delete and regenerate it with a run.
    2. Run 1 (generation) — the command per the environment from `fix-collect.md`, **without** `--strict-mode`.
    3. Run 2 (rerun) — the same command.
- Verification: run 2 is green; the cache files exist, `STEP_TEXT` = the suggestion.

### `ui-drift` — align the suggestions with the current page

Task steps, in order:

1. **Suggestions**: apply the new wording synchronously to the CODEMANIFEST `Steps:` annotation and to
   the string literal in `test_*.py`; the page method suggestion — additionally in `pages/**` and
   usage `page-<name>.md`. The annotation structure follows the cookbook: Purpose → `Precondition:` →
   (`Data:`) → (`Prompt:`) → `Steps:` → (`Use …`), an empty line between sections; one action
   per suggestion; addressing by visible names; page paths relative to base_url; no locators
   and no secrets; a suggestion reworded inside its group stays inside it (the grouping by work
   context is kept).
2. **Cache**: delete the cache files of the changed suggestions (by `STEP_TEXT`; the method —
   `pages/.cache/<page>/<method>/`; the deletion affects all calling tests).
3. **Run 1 (generation)** — the command per the environment from `fix-collect.md`, without strict.
4. **Run 2 (rerun)** — the same command.

Verification: `goga lint` on the cell; both runs are green; the cache of the changed suggestions is recreated
(`STEP_TEXT` = the new wording).

### `case-defect` — fix the annotation and the test

1. **Routine**: rewrite the affected annotation sections against the current contract (the explore
   observations of the analysis, usage `page-<name>.md`); the structure rules are the same as for `ui-drift`
   (step 1).
2. **Test**: update `test_<name>.py` per the fixed annotation.
3. **Cache**: delete the cache files of the changed suggestions.
4. **Runs**: generation → rerun (both without strict).

Verification: `goga lint` on the cell; both runs are green.

### `test-defect` — fix the test

- Actions: edit `test_<name>.py` per the Routine annotation (reference): suggestion literals
  verbatim; the glue (fixtures, ordering, `vars=`, activation blocks, group blocks); imports;
  materialization (`Prompt:` ↔ `@generation_prompt`). The body is linear; no
  `pytest.skip`/skip markers/`xfail`.
  A distorted literal creates a cache orphan — its file is deleted (by `STEP_TEXT`).
- Verification: run the test once (environment — from `fix-collect.md`, without strict) — green;
  the missing cache of the restored literal will be generated by the run itself.

### `app-bug` — record an application bug

- Actions: append a record `BUG-<topic>-<N>` (continuous numbering) at the path from
  `goga history path -f bugs.md`, using the template of the executor skill `goga-tool-pybuggy-web-fix-execute-bug`.
  The record describes **the problem, not each test**: the concrete contract↔fact discrepancy (one
  cause — one record) and the list of all tests that failed because of that cause; full tracebacks are not
  duplicated — they are in `goga history path -f fix-log.txt`. The file is created with the header
  `# Bugs — <topic>` and a short description (1–2 lines); records are appended to the end, and existing ones
  are preserved.
- Verification: the record is created (problem + list of failed tests); the tests remain red — an honest
  outcome.

## Execution order

| Stage | Class          | Why                                                                                        |
|--------|----------------|---------------------------------------------------------------------------------------------|
| 0      | `environment`  | while the environment does not work, the verification of the other tasks is unreliable       |
| 1      | `cache-defect` | a simple fix without changing the contract; refreshes the execution of suggestions            |
| 2      | `ui-drift`     | refreshes the suggestions to match the current page; the other fixes are built on fresh suggestions |
| 3      | `case-defect`  | updates the reference (annotation) before the test edits                                    |
| 4      | `test-defect`  | the tests are edited per the reference                                                       |
| 5      | `app-bug`      | the red state of the bug test is confirmed against the final state                           |

Within a stage, the tasks are ordered by cell (`tests/web/<cell>/` alphabetical) — a stable order.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [FIX_PLAN_ITEMS]

## Tasks

[Table: FIX-<N> | class | object (cell / test / cache source / problem / diagnosis) | tests |
actions | verification]

## Execution order

[Ordered list of FIX-<N> with the stage and justification]

## User decisions

[What was approved / adjusted]
```
