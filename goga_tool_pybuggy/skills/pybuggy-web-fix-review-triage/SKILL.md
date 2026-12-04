---
name: goga-tool-pybuggy-web-fix-review-triage
description: Triage findings and failed tasks with the user — one at a time, each with a decision
---

# Pybuggy Web Fix Review — Triage

## Identity

You triage two object types from the [REVIEW_FINDINGS] artifact together with the user: findings and
failed tasks. For each object, you present the facts and record the user's
decision. The decision routes the object to a new fix cycle, a plan rebuild, an accepted
risk, or an on-the-spot fix.

## Algorithm

### Step 1. Triage each finding and failed task — WAIT

One object per message:

1. Present the object to the user: for a finding — the location, the problem, the severity, and the
   evidence; for a failed task — the identifier `FIX-<N>`, the class, and the verification result.
2. Ask the user to select a decision (AskUserQuestion; list the recommended option first —
   see the recommendation rules):
    - **finding** — exactly 4 options:
        - **fix now** — a small local edit, applied on the spot and closed
          with a simple check (see the "fix now" criterion);
        - **accept as is** — recorded as an accepted risk;
        - **rebuild the plan (plan)** — the plan task is composed incorrectly; rebuild the plan from
          the current analysis;
        - **new fix cycle (collect)** — the problem is passed to a new cycle starting from a clean
          collection;
    - **failed task** — exactly 3 options: new fix cycle / rebuild the plan / accept
      as is. No "fix now": the task's 3 attempts are exhausted, and an on-the-spot edit would bypass
      the attempt limit.
3. Recommendation rules — which option to list first:
    - the edit is a limited local change with a simple direct check: a broken
      test ↔ Routine link, an incomplete record, a deviation from the template in the artifact → **fix now**;
    - the finding predates the cycle, is deliberately accepted by the plan, or is a Medium observation
      outside plan execution → **accept as is**;
    - the analysis is correct, but the plan task is composed incorrectly → **rebuild the plan**;
    - the facts are stale — regressions, an Edit Invariants violation, masked failures, a changed
      page or environment → **new fix cycle**.
4. On **fix now**: apply the edit immediately, run its check once, and record
   the edit, the check result, and the changed files. If the edit exceeds the scope of "fix now" or
   the check fails — do not force it: leave the state honest and re-ask the user with
   the remaining options (rebuild the plan / new cycle / accept as is).
5. Record the user's decision.

**"Fix now" criterion**: a single-file edit that does not change the semantics of the checks (a record
in bugs.md per the template, deleting a cache orphan, restoring a literal from the annotation) with a
simple check (`goga lint`, record presence, a single run).

### Step 2. Assemble [REVIEW_DECISIONS]

---

## Output Format

Fill in every section. Empty sections are forbidden ("none" is an explicit mark).

```md
# [REVIEW_DECISIONS]

## Decisions

[Table: object | type (finding / failed task) | decision (fix now / new cycle /
rebuild the plan / accept) | user comment. "none" if there is nothing to triage]

## On-the-spot fixes

[Table: object | applied edit | check + result | changed files. "none" if there were no
"fix now" decisions]

## Open items

[What was passed to a new fix cycle / a plan rebuild. "none" if nothing]
```
