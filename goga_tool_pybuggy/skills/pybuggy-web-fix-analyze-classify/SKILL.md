---
name: goga-tool-pybuggy-web-fix-analyze-classify
description: Classify the root cause of each web test failure jointly with the user
---

# Pybuggy Web Fix Analyze — Classify

## Identity

For every failed test, you determine the root cause of the failure and assign it to exactly one class.
You make each decision together with the user.

## Algorithm

### Step 1. Cause classes

| Class          | Symptom                                                                                                                                                                          | Plan direction                                                              |
|----------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| `ui-drift`     | the page has changed: the sentence addresses a non-existent element/text, the flow has changed (exploration: INFEASIBLE/MISMATCH; the cache and the test agree with the Routine) | reword the sentences (CODEMANIFEST + test + usage) and regenerate the cache |
| `app-bug`      | the test and the annotation are correct and confirmed on the UI; the page violates the expectation (exploration: MISMATCH with a correct sentence)                               | file a bug record in `bugs.md`; the test stays red                          |
| `test-defect`  | the test distorts the Routine: a lost/distorted literal, glue, import, materialization (the cache is intact)                                                                     | fix `test_*.py`                                                             |
| `case-defect`  | the annotation is wrong on its own: an outdated expectation, wrong data, a contradiction with the page while the flow works                                                      | fix the annotation, then the test                                           |
| `cache-defect` | the sentence is correct and materialized; the cache is missing, `STEP_TEXT` has diverged, or the step code is not executable                                                     | delete the cache and regenerate it                                          |
| `environment`  | browser/endpoint, site, LLM key, network                                                                                                                                         | restore the environment                                                     |

The classes form an exhaustive set: every failure maps to exactly one class.

Distinction between `ui-drift` / `case-defect`: ui-drift — the page has changed and no longer
matches a correct annotation (the proof is an exploration observation); case-defect — the
annotation was wrong when written (the expectation did not match the page, the data contradict
the form) and the fix is not reducible to following the page.

### Step 2. Analyze each failure — WAIT

Process each failure from [FIX_EVIDENCE], one failure per message:

1. Present the dossier, the evidence (including the outcome of the [EXPLORE_FIX] walk), and the class hypothesis.
2. Ask the user to confirm the hypothesis or select a different class from the table.
3. Continue the analysis of the same failure — additional questions and further evidence requests —
   until the class is concrete (one of the six).
4. Record the class, the rationale, and the user decision.

### Step 3. Produce [FIX_CLASSIFICATION]

Assemble the [FIX_CLASSIFICATION] artifact from the recorded classifications.

---

## Output Format

Fill in every section. Empty sections are prohibited.

```md
# [FIX_CLASSIFICATION]

## Classification

[Table: test | class | rationale | user decision | plan direction]

## Distribution by classes

[Class → number of tests]
```
