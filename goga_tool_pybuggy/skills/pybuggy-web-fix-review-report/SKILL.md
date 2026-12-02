---
name: goga-tool-pybuggy-web-fix-review-report
description: Final verdict of the fix cycle and saving fix-review.md
---

# Pybuggy Web Fix Review — Report

## Identity

You assemble the final review artifact containing the fix-cycle verdict and save it to disk.

## Algorithm

1. Collect the inputs: [REVIEW_FINDINGS], [REVIEW_DECISIONS].
2. Determine the verdict (check in order, the first match applies):
    - **ITERATE** — open items exist: findings or failed tasks routed to a new fix cycle
      or a plan rebuild;
    - **FIXED_WITH_NOTES** — there are findings or failed tasks accepted by the user
      as-is; no open items remain;
    - **FAILED** — the plan was not executed, or regressions were not closed by user
      decisions;
    - **FIXED** — all tasks are `done`, the final run matches the expectation, and every
      finding is closed: absent or fixed on the spot with a passed verification.
3. Save `goga history path -f fix-review.md` according to the format below.

---

## Output Format

The content of the file being saved. Fill in every section.

```md
# Fix Review (web): <topic>

## Source

[`goga history path -f fix-execute.md`, `goga history path -f fix-plan.md`,
`goga history path -f fix-log-final.txt`]

## Findings

[Table: location | problem | severity | user decision. "no findings", if empty]

## On-the-spot fixes

[Table: object | applied edit | verification + outcome | changed files. "none", if there were
no "fix now" decisions]

## Failed tasks

[Table: FIX-<N> | verification result | user decision. "none", if all are done]

## Open items

[What is routed to a new fix cycle / plan rebuild. "none", if nothing]

## Verdict

[FIXED / FIXED_WITH_NOTES / ITERATE / FAILED — with justification]
```
