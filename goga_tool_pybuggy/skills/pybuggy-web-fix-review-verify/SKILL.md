---
name: goga-tool-pybuggy-web-fix-review-verify
description: Static check of plan execution — completeness, readiness criteria, change quality, regressions
---

# Pybuggy Web Fix Review — Verify

## Identity

You check the fix results against the plan and the facts: plan execution completeness, readiness
criteria, change quality in the modified files, and regressions. You record findings —
the user makes decisions on them at triage.

## Algorithm

### Step 1. Execution completeness

Each `FIX-<N>` task from `goga history path -f fix-plan.md` has a status (`done`/`failed`) in
`goga history path -f fix-execute.md`; a missing task is an omission.

### Step 2. Plan readiness criteria

1. The task checks from the plan have passed (per the execution report).
2. `app-bug` — records are created in `goga history path -f bugs.md` following the executor
   template `goga-tool-pybuggy-web-fix-execute-bug`, and the tests are actually red.
3. The final run (`goga history path -f fix-log-final.txt`) matches the expectation: all tests
   are green, except app-bug tests with bug records.

### Step 3. Change quality, per modified file

From the "Modified files" section of the execution report, check each file:

1. `test_*.py` — sentence literals verbatim from the `Steps:` annotation; glue is correct (fixtures,
   ordering, `vars=`, activation blocks, group blocks — a group item as `with page.group(…) as g:`
   with its nested items as `g.step` / `g.expect`); the body is linear; no `pytest.skip`/skip
   markers/`xfail`;
   `Prompt:` ↔ `@generation_prompt` match by text and order.
2. CODEMANIFEST — DSL validity (section structure, order, blank lines between sections);
   existing Routines are not removed; the base Header block is untouched.
3. `pages/**` — a method with step sentences; its arguments reach the sentences as step inputs
   (`vars=`); `step`/`expect`/`group`
   are not redefined; the fixture and `__call__` are untouched; the usage `page-<name>.md` is
   synchronized with the methods (name, arguments, state, sentences verbatim).
4. Cache — for each sentence of the modified tests and the invoked methods (including
   `__call__` activation), a file with the same `STEP_TEXT` exists; there are no cache orphans;
   no files of removed/replaced sentences remain.
5. `goga history path -f bugs.md` — records follow the executor template for bug tasks, with
   sequential numbering.
6. Addressing and secrets — addressing uses visible names; secrets, locators, and testid are
   absent in sentences, `Prompt:`, and usage.

### Step 4. Regressions

New red tests in the final run against the baseline `goga history path -f fix-collect.md`
— each regression is a finding.

### Step 5. Assemble [REVIEW_FINDINGS]

Severity: `Critical` (failure masking, lost Routine, plan not executed, secret in an
artifact), `High` (regression, Edit Invariants violation, manifest↔test halves
mismatch, cache-miss in the final run), `Medium` (incomplete records, template
deviations, cache orphans).

---

## Output Format

Fill in each section. Empty sections are prohibited ("no findings" / "no" is an explicit mark).

```md
# [REVIEW_FINDINGS]

## Execution completeness

[Each FIX-<N> with its status / omissions as findings]

## Final run vs expectation

[Matches / mismatches as a list]

## Findings

[Table: location (file/task/run) | issue | severity (Critical/High/Medium) |
evidence. "no findings" if empty]

## Failed tasks

[Table: FIX-<N> | class | check result. "no" if all done]

## Regressions

[Tests green on collect and red in the final run. "no" if empty]
```
