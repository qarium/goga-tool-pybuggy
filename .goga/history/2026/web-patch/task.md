# Deduplicate status registration and add the web.patch status line

## Current State

The `goga_tool_pybuggy/statuses` cell registers five status lines through five hooks
subscribed in `reg_hooks.py` (subscription names: `api.automate`, `web.automate`,
`api.fix`, `web.fix`, `api.patch`). All pybuggy hooks share one platform
`StatusRegistry` (one registry per tool identity); `context.register` rejects duplicate
qualified names but never checks the artifact `filepath`. The platform deliberately
allows two *tools* to share an artifact path — but nothing stops one *tool* from
registering several statuses onto the same artifact, and nothing stops a tool status
from landing on an artifact that a goga builtin status already marks.

Confirmed by simulating the platform scale assembly
(`goga.history.statuses.assembly`) with all five pybuggy hooks: one artifact file
marks several statuses, and `goga history` shows duplicated, cross-contaminated
status lines per topic:

| Artifact present | Status line shown today |
|---|---|
| `fix-analysis.md` | `[pybuggy.api.fix.analyzed] [pybuggy.web.fix.analyzed]` |
| `fix-collect.md`, `fix-analysis.md` | `[pybuggy.api.fix.analyzed] [pybuggy.web.fix.analyzed]` |
| `completed/plan.md` | `[pybuggy.api.automate.done] [pybuggy.web.automate.done]` |
| `plan.md` | `[pybuggy.api.automate.coding-planned] [pybuggy.web.automate.planned]` |
| `requirements.md` | `[pybuggy.api.automate.requirements-created] [pybuggy.web.automate.requirements-created]` |

The assembled scale carries 35 entries (9 builtins + 26 pybuggy statuses). Meanwhile
the `web.patch` pipeline (stages collect-requirements → apply-changes → accept-result →
commit-changes) registers no statuses at all: its artifacts `patch-plan.md`,
`patch-apply.md`, `patch-accept.md` are untracked, and `docs/pipelines/web-patch.md`
explicitly states "The patch line registers no topic statuses".

## Description

Rework the pybuggy status registration so that **one artifact carries at most one
status**, under two user-approved rules:

1. **Builtin collision rule** — if the artifact already carries a registered goga
   status (builtin axis: `todo.md`, `prd.md`, `adr.md`, `task.md`, `arch.md`,
   `design.md`, `plan.md`, `completed/plan.md`), pybuggy does not register its own
   status on that artifact again.
2. **Cross-pipeline neutrality rule** — when pybuggy pipelines share the same
   artifacts (`api.fix` and `web.fix` both write `fix-collect.md`, `fix-analysis.md`,
   `fix-plan.md`, `fix-execute.md`, `fix-review.md`; `api.automate` and `web.automate`
   both write `requirements.md`), exactly one status is registered, with a
   pipeline-neutral name that semantically relates to the *artifact*, not to the
   pipeline: a single fix line
   `pybuggy.fix.collected / analyzed / planned / executed / reviewed`, and one
   neutral automate status on `requirements.md`.

Enforcement: a shared guard in the statuses cell that, before every
`context.register(name, filepath, …)`, reads `context.stages` and skips the
registration with a `logging` warning (structured `extra`: the skipped status name,
the filepath, the occupying status name) when the filepath is already taken — the
platform's soft skip-with-warning convention. The guard never raises and never
cancels the remaining registrations of the hook.

New line: `web.patch` registers `pybuggy.web.patch.planned` → `patch-plan.md`,
`pybuggy.web.patch.applied` → `patch-apply.md`, `pybuggy.web.patch.accepted` →
`patch-accept.md`, chained after the builtin `empty` (the same anchoring pattern as
the fix line). The `commit-changes` stage writes no artifact and gets no status.

Normative resulting scale — 25 entries (9 builtins + 16 pybuggy statuses):

| Source | Statuses | Artifacts |
|---|---|---|
| builtin axis | `empty`, `todo`, `defined`, `discovered`, `backlog`, `prototyped`, `designed`, `planned`, `done` | todo.md, prd.md, adr.md, task.md, arch.md, design.md, plan.md, completed/plan.md |
| neutral fix line (merged api.fix + web.fix) | `pybuggy.fix.collected`, `pybuggy.fix.analyzed`, `pybuggy.fix.planned`, `pybuggy.fix.executed`, `pybuggy.fix.reviewed` | fix-collect.md, fix-analysis.md, fix-plan.md, fix-execute.md, fix-review.md |
| api patch line (unchanged) | `pybuggy.api.patch.intended`, `.analyzed`, `.applied`, `.designed`, `.planned`, `.done` | intent.md, impact.md, apply.md, rework.md, workplan.md, completed/workplan.md |
| automate remainder | one status on `testcases.md` (exact name per design — currently `pybuggy.api.automate.testcases-designed`) and one neutral status on `requirements.md` (exact name per design — the artifact is shared by the two automate lines and is *not* a builtin: the builtin `defined` marks `prd.md`) | testcases.md, requirements.md |
| new web patch line | `pybuggy.web.patch.planned`, `pybuggy.web.patch.applied`, `pybuggy.web.patch.accepted` | patch-plan.md, patch-apply.md, patch-accept.md |

Line outcomes: `web.automate` registers nothing of its own (three of its four
artifacts are builtins; the fourth, `requirements.md`, is covered by the shared
neutral automate status); `api.automate` keeps the `testcases.md` status and the
neutral `requirements.md` status (its other four artifacts are builtins); the two
fix lines merge into the neutral line; `api.patch` is unaffected (its artifacts
are unique); `web.patch` gains its line.

## Scope

**In scope:**

- A shared registration guard in `goga_tool_pybuggy/statuses` (skip-with-warning on a
  taken filepath), applied by every status line the cell registers
- Restructure of the status lines to the normative table above: neutral fix line,
  automate remainder on `testcases.md`, removal of the registrations landing on
  builtin artifacts
- New `web.patch` status line registration (`web_patch` module in the statuses cell)
- Re-anchoring of surviving statuses whose current anchors name removed entries
  (e.g. the testcases status anchors to `pybuggy.api.automate.arch-prepared`, which
  disappears)
- Restructure of the subscription table in `reg_hooks.py` and the corresponding root
  CODEMANIFEST `register_hooks` algorithm and hook-count constraint (the "eight
  subscriptions" wording)
- Spec alignment: statuses CODEMANIFEST (routine set and normative tables),
  `goga_tool_pybuggy/statuses/.usages/registration.md` (hook lineup, subscribe
  example, stable-names list, guard behavior note),
  `goga_tool_pybuggy/.usages/assembly.md` (status-line and registration tables,
  shared-artifact notes), `skills/pybuggy/SKILL.md` (Web fix flow status references)
- Docs alignment: status tables in `docs/pipelines/api-automate.md`, `web-automate.md`,
  `api-fix.md`, `web-fix.md`, `api-patch.md` (verify), and the "registers no topic
  statuses" statement in `docs/pipelines/web-patch.md`
- Tests: update `tests/statuses/test_automate.py`, `test_web.py`, `test_fix.py`,
  `test_web_fix.py`, `test_patch.py`, `test_scale_assembly.py` (expected scale), add
  `test_web_patch.py` and guard tests (skip-on-taken-filepath, no-cancel-on-skip)

**Out of scope:**

- Any change to the goga platform (`goga.history.statuses` stays read-only for this
  task; the platform's allowance of cross-tool artifact sharing remains)
- Renaming the artifact files themselves (`fix-*.md`, `patch-*.md` names stay)
- Pipeline and skill logic of `web.patch` / `web.fix` beyond the status references
- Behavior of `goga history` in already-existing target projects (display-only change)

## Acceptance Criteria

- Assembling the scale with all pybuggy hooks yields exactly the 25 normative entries;
  across the assembled scale no filepath maps to more than one status (uniqueness
  assertion over `Stage.filepath`), and every anchor resolves (no
  `skipping status registration` warnings in the assembly log)
- `maximal_present` over a simulated topic: `fix-analysis.md` → exactly one fix
  status; `completed/plan.md` → builtin `done` only; `plan.md` → builtin `planned`
  only; `requirements.md` → exactly one neutral pybuggy automate status;
  `patch-accept.md` → `pybuggy.web.patch.accepted`; no artifact produces two
  pybuggy statuses
- The guard, fed a context whose `stages` already contain the taken filepath, skips
  the registration with a warning and lets the subsequent registrations of the same
  hook proceed (unit test with a registration-surface double)
- The `web.patch` line registers its three statuses in pipeline order, each anchored
  to its predecessor, the first anchored after builtin `empty`
- No stale qualified names remain in docs, skills, usages, or CODEMANIFESTs:
  `pybuggy.web.automate.*`, `pybuggy.web.fix.*`, `pybuggy.api.fix.*` (all three lines
  are renamed or merged away), and the removed
  `pybuggy.api.automate.done / coding-planned / code-designed / arch-prepared /
  requirements-created` references are grep-clean outside historical artifacts
  (`.goga/history/**`)
- The full test suite passes and `ruff` is clean

## Stack

- **Frameworks:** pytest (existing test suite layout under `tests/statuses/`)
- **Libraries:** Python ≥ 3.10 stdlib only for the new code (`logging` for the guard
  warning with structured `extra` metadata); relative intra-package imports per
  project conventions
- **Infrastructure:** none — no databases, brokers, or services involved

## External Dependencies

| Component | Usage file | Status |
|-----------|------------|--------|
| goga statuses registration surface (hooks subscribe, `register`, `stages`, skip-with-warning) | `.goga/usages/github/goga/history/registering-hooks.md` | existing (synced) |
| goga topic statuses consumption (`maximal_present`, qualified names) | `.goga/usages/github/goga/history/topic-statuses.md` | existing (synced) |
| project code and test conventions | `.goga/usages/conventions.md` | existing |

Synced usage files are managed by `goga usages sync` — reference them read-only, never create or update them in the task.

## Risks and Constraints

- **Anchor cascade**: removing statuses invalidates the anchors of the survivors (the
  testcases status currently anchors below `pybuggy.api.automate.arch-prepared`); every
  surviving anchor must be re-resolved explicitly, or the platform silently drops the
  entry with a warning — the exact defect class `test_scale_assembly.py` was written to
  catch
- **Subscription-table rework**: the root CODEMANIFEST pins the register_hooks
  algorithm and a hook-count constraint ("eight subscriptions"); the restructure must
  rewrite both coherently, or the spec drifts from the code
- **Display change for existing topics**: target projects will show different (fewer,
  neutral) status names for existing artifacts — accepted; artifacts and history files
  are untouched
- **Guard is tool-side only**: another tool may still register onto the same artifact
  (platform-permitted); the guard protects pybuggy's own registrations only
- **Exact neutral names are a design-stage decision** (fix-line names, the testcases
  status name, subscription names); this task fixes the rules and the naming principle,
  not the final identifiers

## Scope Estimate

Single task — no decomposition. The change lives in one cell (`statuses`) plus the
mandatory spec/docs/test alignment that must land with it; splitting code from spec
would create artificial boundaries and manifest drift. No additional topics are
created; the work stays on the current branch and topic (`2026/web-patch`).

## Existing Architecture

- `goga_tool_pybuggy/statuses` — the affected leaf cell: five registration routines
  (`automate.py`, `web.py`, `fix.py`, `web_fix.py`, `patch.py`), facade `__init__.py`,
  `CODEMANIFEST` with per-routine normative tables, local `.usages/` practices
- `goga_tool_pybuggy` package root — `reg_hooks.py` (the subscription table the
  platform imports) and the root `CODEMANIFEST` (register_hooks algorithm, hook-count
  constraint, statuses import list)
- `goga_tool_pybuggy/.usages/assembly.md` — the registration and status-line tables
  consumers read
- `goga_tool_pybuggy/skills/pybuggy/SKILL.md` and `docs/pipelines/*.md` — the human
 -facing surfaces listing qualified status names per pipeline
- `tests/statuses/` — per-line behavior tests, the shared `recorder_context` double
  (`conftest.py`), and `test_scale_assembly.py` resolving every anchor through the
  platform's own placement code
- Platform cells (read-only context): `goga.history.statuses.registry` (one
  `StatusRegistry` per tool; duplicate-name check only), `.assembly` (per-tool registry
  reuse, anchor resolution, soft skip), `.scale` (`maximal_present`, `_strictly_above`)

## Notes

- Rules approved by the user during grooming (2026-12-03): (1) no pybuggy status on an
  artifact that a goga builtin status already marks; (2) shared pybuggy artifacts get
  one pipeline-neutral status named after the artifact's meaning, not the pipeline
- The duplicate-status evidence table in Current State was produced by driving the
  platform's real `_placement_index` / `maximal_present` logic over the five hooks —
  reproducible as a scratch script; `test_scale_assembly.py` is the in-repo guard
- The merged fix line matches the documented design intent "one topic hosts one fix
  lifecycle at a time" (`web-fix.md`; `api-fix.md` documents the same shared artifact
  set) — the artifacts were always shared; only the status names duplicated
- `docs/pipelines/web-patch.md` currently documents the absence of statuses — its
  Artifacts and status sections gain the new line
