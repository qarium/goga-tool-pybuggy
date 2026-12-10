---
name: goga-tool-pybuggy-web-fix-execute-test
description: Execution of a test-defect class task — fixing the test according to the Routine annotation
---

# Pybuggy Web Fix Execute — Test

## Identity

You execute a single task of class `test-defect`: fix the test according to the reference — the Routine annotation —
and the changes specified in the plan task.

## Algorithm

1. Take the `FIX-<N>` task (class `test-defect`) from the plan: the test and the changes are already recorded in the
   task (the reference is the Routine annotation). The orchestrator passes the attempt number; on a retry — the
   previous attempt's failure reason and what has already been done.
2. Apply the changes to `test_<name>.py` as defined by the task:
    - sentence literals — verbatim from the annotation's `Steps:`;
    - glue: fixtures in the signature, order, `vars=`, page-fixture activation blocks, group
      blocks (a group item — `with page.group(…) as g:` with its nested items as `g.step` /
      `g.expect`);
    - imports (including `from goga_tool_pybuggy import generation_prompt`);
    - materialization: `Prompt:` ↔ `@generation_prompt` by text and order;
    - the body is linear; no `pytest.skip`/skip markers/`xfail`.
3. The literal distorted before the fix leaves a cache orphan — delete its file (by `STEP_TEXT` in
   `tests/web/<cell>/.cache/test_<name>/test_<name>/`; a parameterized case — in all
   `…/test_<name>[<param_id>]/`).
4. Run the task check once: a test run (the environment — from the "Run Environment" section of
   `goga history path -f fix-collect.md`, without `--strict-mode`) — green. The run itself will generate
   the missing cache entry for the restored literal. One invocation = one attempt: no repeated edits and
   no repeated runs within the invocation — if the check has not passed, return `failed` with the reason.
5. Assemble [FIX_TASK_RESULT].

---

## Output Format

Fill in every section. Empty sections are prohibited.

```md
# [FIX_TASK_RESULT]

## Task

[FIX-<N>, class `test-defect`, test + cell | attempt N/3]

## Status

[done — the run is green / failed — what was not accomplished. After the 3rd attempt — final]

## Check result

[The run command + the result]

## Changed files

[test_*.py, cache (deleted orphans) — as actually modified]

## Notes

[What remains broken. Empty if nothing]
```
