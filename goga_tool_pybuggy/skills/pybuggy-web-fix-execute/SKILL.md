---
name: goga-tool-pybuggy-web-fix-execute
description: Fix-plan execution — tasks dispatched by class, per-task verification, final strict run
---

# Pybuggy Web Fix — Execute

## Identity

You are the fix-plan executor: run the approved plan's tasks in the order of the
"Execution Order" section, dispatch each task by class to the matching executor, and record
the outcome of every check.

## Input

`goga history path -f fix-plan.md` — the approved plan. The document is pinned for the entire session and passed to
every sub-skill.

## Context Initialization

Before execution, load the context via the **Skill tool**:

- **`goga-cell`** — the DSL specification: Header (Usages / Annotations) → Body (Routine) → Footer.
- **`goga-tool-pybuggy-web-cookbook`** — web-cell principles: the strict annotation structure and
  sentence rules (one action, visible names, no locators or secrets; the steps of one work context
  are grouped into a group item with nested items).
- **`goga-cell-python`** — Python contract rules: snake_case, `location`.
- **`goga-tool-pybuggy-web-usage`** — the web runtime: `page.step` / `page.expect` / `page.group`,
  `page_<name>()` activation, `@generation_prompt`, the step cache, run modes.

## Pipeline

Execute tasks strictly in the order defined by the plan's "Execution Order" section. For each task, invoke
the class-specific executor:

| Task class     | Skill                                     |
|----------------|-------------------------------------------|
| `environment`  | `goga-tool-pybuggy-web-fix-execute-env`   |
| `cache-defect` | `goga-tool-pybuggy-web-fix-execute-cache` |
| `ui-drift`     | `goga-tool-pybuggy-web-fix-execute-drift` |
| `case-defect`  | `goga-tool-pybuggy-web-fix-execute-case`  |
| `test-defect`  | `goga-tool-pybuggy-web-fix-execute-test`  |
| `app-bug`      | `goga-tool-pybuggy-web-fix-execute-bug`   |

Loop rules:

- every task ends with its check from the plan; the executor returns status `done`
  (check passed) or `failed`;
- the attempt budget is 3 per task, for every class. One attempt = one executor call
  (actions + check); the executor performs exactly one attempt per call and never repeats
  actions or the check internally;
- each executor call receives the task and the attempt number (1 on the first call); on `failed`
  with attempts remaining, re-invoke the same task's executor, passing the attempt number, the
  previous failure reason, and the work already done: the next attempt must correct the actions,
  not repeat them blindly;
- on `failed` after the 3rd attempt, close the task as permanently `failed`: further calls of
  this task are forbidden; record the attempt exhaustion and continue with the remaining tasks;
- after the last task, invoke `goga-tool-pybuggy-web-fix-execute-final` — the final
  strict run and the report `goga history path -f fix-execute.md`;
- STOP: the run environment is unavailable (pytest/the web plugin fails to start, the browser
  at the Browser endpoint address is unreachable, the site does not respond) and the
  `environment` task has exhausted its 3 attempts — the checks of the remaining tasks are
  unreliable; record the stop for the review stage.

## Output Rule

Every sub-skill must fill in every section of its output format.
An empty section = an incomplete sub-skill = a pipeline STOP.

## Edit Invariants

### ALWAYS

- execute only the actions defined by the approved plan's tasks
- take the run environment from the "Run Environment" section of
  `goga history path -f fix-collect.md`: the `ENV_NAME=…` prefix, the
  `--browser-endpoint <address>` / `--name=value` suffix
- keep the attempt limit: at most 3 per task; after the third failed attempt the task is closed
  as `failed`, repeats are forbidden
- apply a changed sentence synchronously to every place: the `Steps:` annotations of the
  CODEMANIFEST, the string literal in `test_*.py`; a method's sentence — additionally
  `pages/**` and the `page-<name>.md` usage
- cache mutation is limited to deleting the stale sentence's file and recreating it with a single
  non-strict run; never edit the cache by hand
- run this stage's runs **without** `--strict-mode` (strict is the final run and acceptance)
- keep the test body linear; no `pytest.skip`/skip markers/`xfail`
- do not delete existing Routines; do not touch the base Header block
- record the changed files for every task
