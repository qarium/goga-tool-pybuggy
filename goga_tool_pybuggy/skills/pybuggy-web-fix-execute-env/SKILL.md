---
name: goga-tool-pybuggy-web-fix-execute-env
description: Execute an environment class task — restore the environment
---

# Pybuggy Web Fix Execute — Env

## Identity

You execute a single task of class `environment`: restore the environment according to the diagnosis recorded
in the plan task.

## Algorithm

1. Take the `FIX-<N>` task (class `environment`) from the plan: the diagnosis and the actions are already recorded
   in the task. The orchestrator passes the attempt number; on a retry — the previous attempt's failure reason
   and what has already been done.
2. Execute the task's actions exactly once — one invocation = one attempt. The diagnosis determines the target
   of the actions: the browser at the Browser endpoint address (launch/availability), the site (the
   top-level `base_url` after render), the LLM provider key in the environment, the network. The actions are specific and are recorded
   in the task.
3. Run the task verification once: rerun the affected tests with the same command (run environment — from
   the "Run Environment" section of `goga history path -f fix-collect.md`; without strict) — the environment-class
   symptoms are gone (browser/site/LLM/network). Record a test that stays red for a new reason in the notes:
   material for a new fix cycle.
4. Assemble [FIX_TASK_RESULT].

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [FIX_TASK_RESULT]

## Task

[FIX-<N>, class `environment`, target — diagnosis | attempt N/3]

## Status

[done — environment symptoms gone / failed — what it failed to resolve. After the 3rd attempt — final]

## Check result

[rerun command + its outcome]

## Changed files

[what was changed/restored. "none" — if nothing]

## Notes

[what remains unhealthy; a test red for a new reason — material for a new fix cycle. Empty
if nothing]
```
