# Plan: `2026/web-patch` — deduplicated status registration and the `web.patch` status line

<!-- Topic: `.goga/history/2026/web-patch/` — compiled from `design.md` (post design-review,
     all three remarks resolved: scale-order constant verified on disk, the step-5 grep
     grouped under the removed prefix, the guard boundary edge-case test added) into a
     ralphex-executable task sequence. The two CODEMANIFESTs and both `.usages/` files are
     already materialized by apply-architecture and verified consistent — read-only inputs.
     The task file's scope estimate declares the code change single-task; this plan keeps
     that atomicity for the coupled swap (Task 3) while splitting the purely additive
     infrastructure (Tasks 1–2) and the docs sweep (Task 4) into their own green gates. -->

## Purpose

Implement the deduplicated pybuggy topic-status registration — **one artifact carries at
most one status** — and add the `web.patch` status line, against the already-materialized
contracts (`goga_tool_pybuggy/statuses/CODEMANIFEST`, root `goga_tool_pybuggy/CODEMANIFEST`;
`goga lint` 27 cells, 0 errors). After implementation the package must provide: the shared
registration guard `register_unique` that funnels every pybuggy status registration through
a filepath-uniqueness check (skip-with-warning, never cancel); the reduced automate
remainder (two statuses); the single neutral fix line serving both fix pipelines; the
unchanged api patch line re-routed through the guard; the new three-status `web.patch`
line; the seven-subscription `register_hooks` table; the deletion of `web.py` / `web_fix.py`
and their routines; and the docs/skills alignment. The assembled scale becomes exactly 25
entries (9 builtins + 16 pybuggy statuses) with every filepath unique.

Overall strategy: additive infrastructure first (the guard, then the `web_patch` line —
each independently green), then ONE atomic swap task that moves the facade, the four line
modules, `reg_hooks.py`, and every affected test file together (the coupling is forced:
deleting `web.py`/`web_fix.py` breaks the old facade import, which breaks `reg_hooks.py`,
which breaks the package import and the whole suite — these cannot be split without a red
gate between tasks), then the docs/skills sweep with the final grep verification. Every
coding task runs the STEP 0–8 ralphex protocol with the Mandatory Rules (M1–M4) enforced
throughout.

## Context

### Contract Surface

**Entity: `register_unique(context: object, name: str, filepath: str, after: str | None, before: str | None) -> registered: bool`**
- Type: function (Routine) — NEW
- Declared `location`: `goga_tool_pybuggy/statuses/guard.py`
- Facade obligation: importable from `goga_tool_pybuggy.statuses` (final cell facade
  `__all__` carries exactly the five contract types, alphabetically sorted)
- Semantic requirements: the single funnel for every pybuggy status registration —
  enforce "one artifact carries at most one status" tool-side with a soft
  skip-with-warning; scans `context.stages` (builtins + earlier accepted entries of this
  run) for an entry whose `filepath` equals the argument; a hit emits exactly one
  `logging.warning` and returns `False`; a miss calls
  `context.register(name, filepath, after=after, before=before)` — keyword call, safe
  against the platform's `(name, filepath, before, after)` positional order — and returns
  `True`. Return values are ignored by the line routines; a skip never cancels the
  remaining registrations of the hook. The guard relies ONLY on `register` and `stages`
  (the contract's stated surface); it never touches `tool_prefix` or registry internals;
  it does NOT validate anchors or names — the platform owns that (a structural
  `ValueError` from `context.register` propagates undamped: a contract bug in a line
  routine, not a runtime condition).
- Algorithm (from the design, verbatim):

```
1. FOR each entry IN context.stages:            # builtins + earlier entries of this run
   → IF entry.filepath == filepath: GOTO 2
2. IF a matching entry was found (the occupying entry):
   - logger.warning("status artifact already tracked",
       extra={"status_name": name,              # the skipped name, as the tool defines it
              "artifact_path": filepath,        # the taken artifact path
              "occupied_by": entry.name})       # the qualified occupying status name
   - return False
3. context.register(name, filepath, after=after, before=before)   # keyword passthrough
   → return True
```

- Logging contract (per `conventions`): one module-level
  `logger = logging.getLogger(__name__)`; exactly one `WARNING` per skipped registration;
  message `"status artifact already tracked"` — lowercase, stable, machine-filterable,
  distinct from the platform's `"skipping status registration"` so tests can tell the two
  warning classes apart; structured `extra` keys `status_name` (the skipped name,
  unqualified as the tool defines it), `artifact_path` (the taken filepath), `occupied_by`
  (the qualified occupying entry name).
- Edge cases: `after` and `before` both `None` — passed through unchanged (the platform
  raises "at least one anchor is required"; the line routines never do this); nested path
  (`completed/workplan.md`) compared as a plain string against `Stage.filepath`; the
  builtin `empty` entry carries `filepath == ""` and never matches a real artifact path.
- Module skeleton (design, verbatim — stdlib only, Python ≥ 3.10 so `str | None` is
  native):

```python
"""The shared registration guard — one pybuggy status per artifact filepath."""

import logging

logger = logging.getLogger(__name__)


def register_unique(
    context: object,
    name: str,
    filepath: str,
    after: str | None = None,
    before: str | None = None,
) -> bool:
    """Register one status unless the artifact path is already taken.

    ...
    """
```

  Docstrings follow the repo's Google style (`Args:` / `Returns:` / `Raises:`), matching
  the existing line modules.
- Imported dependencies: none intra-cell; stdlib `logging` only.

**Entity: `register_web_patch_statuses(context: object)`**
- Type: function (Routine) — NEW
- Declared `location`: `goga_tool_pybuggy/statuses/web_patch.py`
- Facade obligation: importable from `goga_tool_pybuggy.statuses`
- Semantic requirements: the web patch status line — three statuses chained after the
  builtin `empty`, each anchored to its predecessor, in pipeline order; registrations
  route through `register_unique`; the `commit-changes` stage writes no artifact and gets
  no status (the line stops at three registrations by design); raises nothing.
- Normative table (registration order):
  1. `web.patch.planned` → `patch-plan.md` — after `empty`
  2. `web.patch.applied` → `patch-apply.md` — after `pybuggy.web.patch.planned`
  3. `web.patch.accepted` → `patch-accept.md` — after `pybuggy.web.patch.applied`
- Imported dependencies: `register_unique` from `.guard` (relative import per
  `conventions`).

**Entity: `register_automate_statuses(context: object)`** — CHANGED (reduced to the remainder)
- Declared `location`: `goga_tool_pybuggy/statuses/automate.py`
- Facade obligation: importable from `goga_tool_pybuggy.statuses` (name and signature
  unchanged)
- Semantic requirements: register the automate remainder — the two statuses whose
  artifacts are not builtins; all registrations route through the guard; registration
  order is normative (step 2 anchors below the status registered in step 1; reordering
  breaks the anchor and the scale test catches it); the current reverse-order-from-`done`
  registration style and the four builtin-artifact registrations (`done`,
  `coding-planned`, `code-designed`, `arch-prepared`) are removed entirely.
- Normative table (registration order):
  1. `automate.testcases-designed` → `testcases.md` — after `backlog`, before `prototyped`
  2. `automate.requirements-created` → `requirements.md` — after `defined`, before
     `pybuggy.automate.testcases-designed`

**Entity: `register_fix_statuses(context: object)`** — CHANGED (renamed to the neutral line)
- Declared `location`: `goga_tool_pybuggy/statuses/fix.py`
- Facade obligation: importable from `goga_tool_pybuggy.statuses` (name and signature
  unchanged)
- Semantic requirements: the single neutral fix line (`fix.collected` / `analyzed` /
  `planned` / `executed` / `reviewed`) serving both fix pipelines — the fix artifacts are
  shared by `api.fix` and `web.fix`, and one topic hosts one fix lifecycle at a time (the
  module docstring states this neutrality rationale); all registrations route through the
  guard; the old `api.fix.*` qualified names are gone.
- Normative table (registration order):
  1. `fix.collected` → `fix-collect.md` — after `empty`
  2. `fix.analyzed` → `fix-analysis.md` — after `pybuggy.fix.collected`
  3. `fix.planned` → `fix-plan.md` — after `pybuggy.fix.analyzed`
  4. `fix.executed` → `fix-execute.md` — after `pybuggy.fix.planned`
  5. `fix.reviewed` → `fix-review.md` — after `pybuggy.fix.executed`

**Entity: `register_patch_statuses(context: object)`** — CHANGED (guard-routed only)
- Declared `location`: `goga_tool_pybuggy/statuses/patch.py`
- Facade obligation: importable from `goga_tool_pybuggy.statuses` (name and signature
  unchanged)
- Semantic requirements: the api patch line is unchanged in names and anchors; its six
  registrations route through the guard; the line must survive the rework byte-for-byte.
- Normative table (registration order):
  1. `api.patch.intended` → `intent.md` — after `empty`
  2. `api.patch.analyzed` → `impact.md` — after `pybuggy.api.patch.intended`
  3. `api.patch.applied` → `apply.md` — after `pybuggy.api.patch.analyzed`
  4. `api.patch.designed` → `rework.md` — after `pybuggy.api.patch.applied`
  5. `api.patch.planned` → `workplan.md` — after `pybuggy.api.patch.designed`
  6. `api.patch.done` → `completed/workplan.md` — after `pybuggy.api.patch.planned`

**Entity: `register_hooks(hooks: object)`** — CHANGED (seven subscriptions)
- Declared `location`: `goga_tool_pybuggy/reg_hooks.py`
- Facade obligation: importable from `goga_tool_pybuggy` (root facade `__init__.py`
  unchanged — `register_hooks` is already exported)
- Semantic requirements: seven subscriptions with neutral status hook names; steps 1–4 in
  this exact order (it fixes the assembled-scale block order — the platform keeps
  subscriptions in subscription order); steps 5–7 are the unchanged
  onboarding/autonomy tail; docstring updated to "seven subscriptions"; imports drop
  `register_web_statuses` / `register_web_fix_statuses`.
- Normative table (subscription order):
  1. `hooks.subscribe("statuses", "register_statuses", "automate", register_automate_statuses)`
  2. `hooks.subscribe("statuses", "register_statuses", "fix", register_fix_statuses)`
  3. `hooks.subscribe("statuses", "register_statuses", "patch", register_patch_statuses)`
  4. `hooks.subscribe("statuses", "register_statuses", "web.patch", register_web_patch_statuses)`
  5. `hooks.subscribe("onboarding", "declare_session", "declare", declare_pybuggy_session)`
  6. `hooks.subscribe("onboarding", "amend_config", "amend", amend_pybuggy_config)`
  7. `hooks.subscribe("pipeline", "amend_workflow", "autonomy", amend_workflow)`

**Deleted entities** (no contract obligations remain):
- `register_web_statuses` — module `goga_tool_pybuggy/statuses/web.py` deleted (the web
  automate line registered three statuses on builtin artifacts and one duplicating
  `requirements.md` status; nothing of it survives).
- `register_web_fix_statuses` — module `goga_tool_pybuggy/statuses/web_fix.py` deleted
  (merged into the neutral fix line — same artifact set, one lifecycle per topic).
- NOTE: the root `goga_tool_pybuggy/web/` package (`generation_prompt`) is unrelated to
  `statuses/web.py` — the deletion touches only the file inside the statuses cell.

### Cell facade (final shape, verbatim from the design)

```python
"""Statuses cell facade — the four pybuggy status lines and the shared registration guard."""

from .automate import register_automate_statuses
from .fix import register_fix_statuses
from .guard import register_unique
from .patch import register_patch_statuses
from .web_patch import register_web_patch_statuses

__all__ = [
    "register_automate_statuses",
    "register_fix_statuses",
    "register_patch_statuses",
    "register_unique",
    "register_web_patch_statuses",
]
```

`__all__` sorted alphabetically (repo style, ruff `RUF022`) and carrying EXACTLY the five
contract types. Note: "four status lines" (automate, fix, patch, web.patch) = five types
(four line routines + the guard).

### Re-exports

The root contract's three embedding blocks (`install`, `services`, `generation_prompt`)
belong to contract parts untouched by this feature and stay as-is; the statuses contract
declares none — no embedding tasks. The root facade
`__init__.py` is untouched by this plan (`register_hooks` already exported; statuses
members deliberately do not reach the root per `assembly.md`).

### Usages Context

- `conventions` (`.goga/usages/conventions.md`) — mandatory Python rules: Python 3.10+,
  `pyproject.toml` as the single config source, virtualenv execution, relative
  intra-package imports, stdlib `logging` with structured `extra` (the guard's warning
  standard), Google-style docstrings, blank-line block separation, the test-tree mirroring
  rule, test naming/categories/mocks, the validation command table. Referenced by the
  global annotation of both changed cells; compiled into **Mandatory Rules M1–M4** below.
  Every new/changed file and every test file in this plan applies it.
- `goga-statuses` (`.goga/usages/github/goga/history/registering-hooks.md`) — the
  registration surface contract: `hooks.subscribe("statuses", "register_statuses",
  <name>, <handler>)`, the hook's `context` (`register`, `stages`), qualified names
  (`pybuggy.<name>`), anchor semantics (at least one anchor; both = range),
  skip-with-warning failure behavior, cross-tool artifact sharing allowance. Applied by
  all five statuses routines and the guard: keyword
  `context.register(name, filepath, after=after, before=before)`; anchors passed verbatim
  (qualified for same-run predecessors, bare for builtins); the tests' recorder double
  mirrors the surface.
- `goga-topic-statuses` (`.goga/usages/github/goga/history/topic-statuses.md`) — the
  consumption surface: `maximal_present(paths)` semantics and qualified status names.
  Applied by the scale-assembly test task (Task 3): the acceptance outcomes over the new
  25-entry scale are asserted against the platform's real `maximal_present`.

### Imported Usages

- `registration` from `goga_tool_pybuggy/statuses` (path
  `goga_tool_pybuggy/statuses/.usages/registration.md`) — the consumer-side subscription
  pattern for the four line hooks and the guard-based wiring pattern for new lines.
  Applied by the root `register_hooks` (Task 3): the file's subscribe example mirrors the
  seven-call table verbatim (verified consistent by the design — no edits needed).

### Local Usages

None created or updated. The design's `.usages/` Update audit found both consumer files
already materialized in their target form by the apply-architecture stage
(`registration.md`: neutral hook lineup, subscribe example, guard-routed wiring section;
`assembly.md`: seven-row hook table, 16-entry status table, one-status-per-artifact
rules, guard note, 25-entry scale statement). Additions needed: none; updates needed:
none. They are **read-only** for the implementation agent together with the CODEMANIFESTs.

### External Dependencies

- The goga platform API (test extra `goga>=2.1,<2.2` in the venv) — read-only: the
  statuses tests import the real platform pieces (`_BUILTIN_AXIS`, `_placement_index`,
  `StatusRegistry`, `assemble_status_scale`) exactly as the current
  `tests/statuses/test_scale_assembly.py` does. Platform code (`goga.history.statuses`)
  stays read-only throughout.
- pytest + pytest-cov + ruff (test extra) — the validation toolchain.
- Python ≥ 3.10 stdlib only for the new code (`logging` for the guard warning) — no new
  third-party libraries anywhere in this plan (M1.10).
- pydantic — N/A here (no new data models).

### Entity Interaction and Data Flow (from the design, verbatim)

```
goga platform (read-only)
  assemble_status_scale()
    │  enumerate tool packages → import facade → register_hooks(hooks)
    ▼
goga_tool_pybuggy/reg_hooks.py
  register_hooks(hooks)
    │  hooks.subscribe("statuses","register_statuses", <name>, <line>)   ×4
    │  hooks.subscribe("onboarding", …) ×2; hooks.subscribe("pipeline", …) ×1
    ▼
goga_tool_pybuggy/statuses/            (leaf cell — all internals relative)
  __init__.py   facade __all__ = the five contract types
    ├─ automate.py    register_automate_statuses(context)   ─┐
    ├─ fix.py         register_fix_statuses(context)         │ every call:
    ├─ patch.py       register_patch_statuses(context)       ├─▶ guard.py
    └─ web_patch.py   register_web_patch_statuses(context)  ─┘   register_unique(context, name, filepath, after, before)
                                                                   │ read context.stages (builtins + earlier entries)
                                                                   │ filepath taken → logging.warning(extra=…) → False
                                                                   │ else context.register(name, filepath, after, before) → True
                                                                   ▼
                                                     platform StatusRegistry (one per tool identity)
                                                       stages = [*builtin_axis, *accepted_entries]
```

Verified `maximal_present` outcomes on the new scale (the user-visible behavior change):
`fix-analysis.md` → `pybuggy.fix.analyzed`; `completed/plan.md` → builtin `done` only;
`plan.md` → builtin `planned` only; `requirements.md` →
`pybuggy.automate.requirements-created`; `patch-accept.md` → `pybuggy.web.patch.accepted`.

## Facts

- Both CODEMANIFESTs and both `.usages/` files are already materialized in the working
  tree (uncommitted modifications of the apply-architecture stage); design-review PASSED
  with three remarks resolved (scale-order constant already correct on disk; the step-5
  grep pattern grouped under the removed prefix; the guard boundary edge-case test added
  to the design's Edge Case Tests); `goga lint` reports 27 cells, 0 errors; `goga drift`
  shows exactly the expected contract-leads state — `schema_only`: `register_unique`,
  `register_web_patch_statuses`; `codegraph_only`: `register_web_statuses`,
  `register_web_fix_statuses`.
- No CODEMANIFEST defects were found by the design or its review — no contract edits are
  needed or allowed; the Imports edge lists exactly the four line routines + the
  `registration` usage (`register_unique` deliberately NOT imported at root — the guard
  is internal to the statuses cell).
- The 16 pybuggy artifact filepaths are unique and disjoint from the 8 builtin artifacts;
  every anchor in every normative table names a builtin (`empty`, `defined`, `backlog`,
  `prototyped`) or a status registered earlier in the same run; the assembled scale
  (derived by running the platform's own placement code) is exactly the 25-entry
  `_EXPECTED_SCALE` below — the method was validated by reproducing the current 35-entry
  scale byte-for-byte.
- Current code state (verified in the working tree): the statuses facade exports five
  routines (including `register_web_statuses`, `register_web_fix_statuses`); `automate.py`
  issues six direct `context.register` calls (four landing on builtin artifacts);
  `fix.py`/`web_fix.py` register the duplicated `api.fix.*`/`web.fix.*` lines;
  `reg_hooks.py` subscribes eight hooks (`api.automate`, `web.automate`, `api.fix`,
  `web.fix`, `api.patch`, `declare`, `amend`, `autonomy`); `tests/statuses/` holds
  `conftest.py` (the `_RecorderContext` double), `test_automate.py`, `test_web.py`,
  `test_fix.py`, `test_web_fix.py`, `test_patch.py`, `test_scale_assembly.py` (the
  35-entry constant, `test_five_lines_place_completely_in_normative_order`,
  `test_public_assembly_registers_all_pybuggy_statuses_without_warnings` with the
  `_PYBUGGY_INSTALLED` skipif guard); `tests/test_reg_hooks.py` asserts the eight-entry
  table (`test_register_hooks_subscribes_eight_hooks`).
- All modules are import-pure; registration happens only when the platform invokes the
  hooks; initialization order is irrelevant.
- The existing `recorder_context` fixture records `(name, artifact, after, before)`
  tuples; per-line tests assert literal call lists; the platform qualifies names on
  `register`, so the extended double mirrors it (see Task 1).
- No project virtualenv exists in the tree yet — it is created at Task 1 per M1.2
  (`python3 -m venv .venv && .venv/bin/pip install -e ".[test]"`; the test extra carries
  `goga>=2.1,<2.2`, pytest, pytest-cov, ruff).
- Ruff configuration (pyproject): `target-version = "py310"`, `line-length = 120`, rule
  sets `E,W,F,I,N,UP,B,SIM,PL,PLR,C4,DTZ,PT,ARG,RUF,PTH,C90` + `max-complexity = 10`,
  global ignores `UP045`/`N999`, per-file ignores for `tests/**` (`S101`, `ARG001`,
  `ARG002`, `PLR2004`, `RUF001`, `PLC0415`), format double-quote / space-indent / LF /
  magic-trailing-comma. pytest addopts `-v --tb=short`, testpaths `tests/`.
- `goga_tool_pybuggy/statuses/__init__.py` exists; `tests/statuses/__init__.py` exists —
  no new test directories are created by this plan.

## Gap Analysis

- **Missing contract entities**: `goga_tool_pybuggy/statuses/guard.py` (the whole file);
  `goga_tool_pybuggy/statuses/web_patch.py` (the whole file).
- **Missing facade exposure**: `register_unique` and `register_web_patch_statuses`
  absent from `statuses/__init__.py`; the facade currently exports the two soon-dead
  routines instead.
- **API mismatches vs contract**: `automate.py` registers six statuses with old
  `api.automate.*` names and reverse-order anchors (contract: two `automate.*` statuses,
  guard-routed); `fix.py` registers the `api.fix.*` names (contract: the neutral
  `fix.*` line); `patch.py` calls `context.register` directly (contract: guard-routed);
  `reg_hooks.py` subscribes eight hooks under `api.automate`/`web.automate`/`api.fix`/
  `web.fix`/`api.patch` names (contract: seven under `automate`/`fix`/`patch`/
  `web.patch`).
- **Behavioral mismatches**: the assembled scale carries 35 entries with duplicated
  statuses per artifact (`[pybuggy.api.fix.analyzed] [pybuggy.web.fix.analyzed]` etc.);
  `web.patch` artifacts are untracked; `requirements.md` yields two pybuggy statuses.
- **Dead code to remove**: `statuses/web.py`, `statuses/web_fix.py` (plus their
  `__pycache__` leftovers) and their tests `tests/statuses/test_web.py`,
  `tests/statuses/test_web_fix.py`.
- **Existing code reused as-is**: the conftest `_RecorderContext` (extended, not
  replaced), the `recorder_context` fixture, the `_RecorderHooks` double inline in
  `tests/test_reg_hooks.py`, the scale test's platform import pattern, the root
  `__init__.py`.
- **Test coverage gaps**: no `tests/statuses/test_guard.py`; no
  `tests/statuses/test_web_patch.py`; `test_automate.py`/`test_fix.py`/`test_patch.py`
  assert the old tables and direct-register style; `test_scale_assembly.py` pins the
  35-entry scale and five lines; `tests/test_reg_hooks.py` pins the eight-entry table
  with the old imports.
- **Docs/skills misalignment**: `docs/pipelines/web-patch.md` states "The patch line
  registers no topic statuses"; `api-automate.md`/`web-automate.md`/`api-fix.md`/
  `web-fix.md`/`api-patch.md` and `skills/pybuggy/SKILL.md` reference the removed
  qualified names.
- **Workspace state**: the CODEMANIFEST/.usages modifications sit uncommitted in the
  working tree (owned by the apply-architecture stage; the pipeline's commit-changes
  stage commits them) — per-task commits must add only their own files by name (M3.3).

---

## Mandatory Rules

Extracted from the project convention (`.goga/usages/conventions.md` — the `conventions`
practice connected by both changed cells) and the project tool configuration
(`pyproject.toml`: ruff `target-version = "py310"`, `line-length = 120`, rule sets
`E,W,F,I,N,UP,B,SIM,PL,PLR,C4,DTZ,PT,ARG,RUF,PTH,C90` + `max-complexity = 10`, format
double-quote/space-indent/LF/magic-trailing-comma, per-file ignores for `tests/**`). These
rules are **mandatory for every task**; they override convenience and apply in addition to
each task's contract annotations. Where a contract annotation and these rules overlap, the
contract wins; where both are silent, the rules decide.

### M1. Coding Style (strictly per `conventions`)

- **M1.1** Python 3.10+ only. No syntax or stdlib usage beyond 3.10 compatibility
  (`str | None` is native — use it in the guard signature exactly as the contract
  declares).
- **M1.2** `pyproject.toml` is the single configuration source; all commands run inside
  the project virtualenv — create it if missing (`python3 -m venv .venv && .venv/bin/pip
  install -e ".[test]"`). Never execute against the system interpreter.
- **M1.3** Imports: **relative** for all intra-package references (`from .guard import
  register_unique` in the four line modules; `from .statuses import
  register_automate_statuses, register_fix_statuses, register_patch_statuses,
  register_web_patch_statuses` in `reg_hooks.py`); **absolute** only for stdlib and
  third-party (`import logging`). An absolute import of the project's own package is
  forbidden.
- **M1.4** Type hints are mandatory on every function and method (including tests); the
  guard's signature is exactly `(context: object, name: str, filepath: str, after:
  str | None = None, before: str | None = None) -> bool`; the line routines keep
  `(context: object) -> None`.
- **M1.5** Docstrings: Google style, on **all** public functions and classes. First line
  capitalized and ending with a period; `Args` when parameters exist; `Returns` when a
  value returns; `Raises` for exceptions beyond built-ins (the guard documents the
  propagating `ValueError`). Module docstrings updated where scope changed: the facade
  ("the four pybuggy status lines and the shared registration guard"), `automate.py`
  (the remainder), `fix.py` (the neutrality rationale — shared artifacts, one lifecycle
  per topic), `reg_hooks.py` ("seven subscriptions"), and the rewritten test module
  docstrings.
- **M1.6** Function-body formatting: one blank line between logical blocks — the guard
  separates the scan loop from the warning/return and from the register/return; the line
  modules keep one blank line between the literal guard calls (the visual rhythm of the
  existing `fix.py`).
- **M1.7** Logging (the guard — the only new logging in this plan): stdlib `logging`
  only; one module-level `logger = logging.getLogger(__name__)` in `guard.py`; exactly
  one `WARNING` per skipped registration — lowercase message `"status artifact already
  tracked"` (stable, machine-filterable, distinct from the platform's
  `"skipping status registration"`), structured `extra` with `status_name`,
  `artifact_path`, `occupied_by`; WARNING level because the skip is abnormal but
  recoverable (the operation continues). No secrets or sensitive data in any output. No
  logging anywhere else.
- **M1.8** Dependencies: nothing new is added to `pyproject.toml` in this plan — the new
  code is stdlib-only (`logging`).
- **M1.9** Naming: PascalCase classes, snake_case functions/methods; `__all__` stays
  ruff-sorted (`RUF022`) — the final statuses facade is `["register_automate_statuses",
  "register_fix_statuses", "register_patch_statuses", "register_unique",
  "register_web_patch_statuses"]`. The guard's double names in tests (`_GuardContext`,
  `_TrackedEntry`) are snake_case private support names.
- **M1.10** Engineering principles: readable, explicit code; predictable, straightforward
  control flow (the guard is a linear scan → warn-or-register → return); no cleverness
  added beyond the contract.

### M2. Test Writing Rules (strictly per `conventions`)

- **M2.1** The test tree mirrors the source directly: `goga_tool_pybuggy/statuses/<module>.py`
  → `tests/statuses/test_<module>.py` (`guard.py` → `test_guard.py`, `web_patch.py` →
  `test_web_patch.py`); root-package module `reg_hooks.py` → `tests/test_reg_hooks.py`;
  the scale-assembly regression stays in `tests/statuses/test_scale_assembly.py`.
- **M2.2** Every test directory carries `__init__.py` (all needed ones exist). Local
  fixtures stay in `tests/statuses/conftest.py` — the shared `recorder_context` double is
  EXTENDED (the `stages` property, Task 1), not replaced; test-local doubles
  (`_GuardContext`) live in their own test file.
- **M2.3** File names `test_<module>.py`; test functions `test_<what>_<scenario>`
  (self-documenting — who/what, under what condition, what should happen; e.g.
  `test_register_unique_skips_when_builtin_artifact_taken`); grouping
  `class Test<Component>:`; minimal comments — the existing suites'
  docstring-per-test style is the reference.
- **M2.4** Test categories (mirrored by the ralphex steps): **contract tests** — facade
  accessibility, API shape, signatures — written FIRST, expected to fail; **logic tests**
  — positive, negative, edge — written after implementation; **integration tests** —
  cross-entity interaction through the REAL platform pieces (the scale-assembly file:
  `StatusRegistry` + `_BUILTIN_AXIS` + `_placement_index` + `maximal_present` +
  `assemble_status_scale`), never replacing the per-entity contract/logic tests.
- **M2.5** Edge coverage per the convention: expected exceptions via `pytest.raises`
  (the guard's propagating `ValueError` on both anchors `None`); the literal call tables
  and the `maximal_present` outcome table are the normative pinned assertions from the
  design — exact-list equality, not subset checks.
- **M2.6** Doubles, not business-logic mocks: recorder doubles for the platform
  registration surface only (`_RecorderContext`, `_GuardContext`, `_RecorderHooks`); pure
  logic tested mock-free; log assertions through the pytest `caplog` fixture
  (`caplog.set_level(logging.WARNING)`); no `mock.patch` anywhere in this plan (there is
  no external I/O boundary to seam — the platform pieces are imported real).
- **M2.7** Update the existing tests **in place** (`test_automate.py`, `test_fix.py`,
  `test_patch.py`, `test_scale_assembly.py`, `tests/test_reg_hooks.py`); add the two new
  files; deletions are explicit task steps (`test_web.py`, `test_web_fix.py` deleted with
  their subject routines).
- **M2.8** The `_PYBUGGY_INSTALLED` skipif guard on the public-assembly test is
  convention-sanctioned (environment-dependent external dependency) and stays; no other
  skip markers exist or may be written.
- **M2.9** Failing-test policy: when debugging, fix **implementation code**, never test
  code, unless the test contradicts the design (then stop and re-check the design, never
  the contract). If a test fails and the executor cannot fix the failure, leave that test
  failing, record it in the task's result note, and proceed to the next task without
  blocking the build — do NOT write `pytest.skip` / skip-markers / `xfail` to hide it;
  skipping a test is a human decision made at acceptance, never the executor's.
- **M2.10** Test dependencies stay in `[project.optional-dependencies].test`; no new test
  libraries.

### M3. Linters and Formatters — Enforced at Every Development Stage and Every Local Commit

- **M3.1** `ruff` is the project's linter **and** formatter, configured in
  `pyproject.toml` (`target-version = "py310"`, `line-length = 120`, the full select set,
  `max-complexity = 10`, format double quotes / space indent / LF / magic trailing
  comma). The per-file ignores for `tests/**` (`S101`, `ARG001`, `ARG002`, `PLR2004`,
  `RUF001`, `PLC0415`) apply automatically. This plan adds no ruff configuration
  changes.
- **M3.2** **Stage gate** — every task ends with BOTH commands clean (run in the venv):
  - `.venv/bin/ruff check goga_tool_pybuggy/ tests/`
  - `.venv/bin/ruff format --check goga_tool_pybuggy/ tests/` (apply
    `.venv/bin/ruff format goga_tool_pybuggy/ tests/` first, then verify)
  Formatting fixes are applied before the task's completion checkbox is ticked.
  Decompose when `C90`/complexity or pylint rules demand it. For the docs task (4) the
  `.py` set is untouched — the two commands must still exit 0.
- **M3.3** **Local commit gate** — before **every** `git commit` (one commit per
  completed task):
  1. `.venv/bin/ruff check goga_tool_pybuggy/ tests/` → clean
  2. `.venv/bin/ruff format --check goga_tool_pybuggy/ tests/` → clean
  3. `.venv/bin/pytest tests/ -x` → green (every task in this plan leaves the full suite
     green — no declared red set)
  A commit that fails either ruff command is not made. Fix, re-run, commit. Commits add
  **only the task's own files by name** (`git add <explicit paths> && git commit`,
  recording deletions with their paths too) — never `git add -A`: the CODEMANIFEST and
  `.usages/` modifications of the apply-architecture stage stay uncommitted for the
  pipeline's commit-changes stage.
- **M3.4** Facade checks follow the convention's command shape
  (`python -c "from package import Entity"`), run in the venv at every task gate where a
  facade changes.

### M4. REPL Cycle Rules — Continuous Interactive Evaluation, Hot Reloading, Code Migration

The workflow of every coding task is structured around a live REPL cycle: evaluate as you
write, reload instead of restart, and migrate verified code into source files.

- **M4.1 Continuous evaluation** — develop each entity against a live interpreter
  session (`.venv/bin/python3 -i` or `.venv/bin/python3 -c` probes) with prepared scratch
  state: an inline recorder object with a `stages` property for the guard and the line
  routines; a pre-seeded double (builtin entry or earlier pybuggy entry) for the
  collision branches; a raising double for the `ValueError` passthrough; the real
  `StatusRegistry` over `_BUILTIN_AXIS` for the scale assembly. Settle platform-surface
  questions (the `stages` shape, the keyword `register` passthrough, the placement
  order) in the REPL against the installed goga — never from memory.
- **M4.2 Hot reloading** — after each source edit, re-evaluate in the same session via
  `importlib.reload(<module>)` (or re-import the facade) rather than restarting; keep the
  scratch state valid across reloads. The point is a tight edit→reload→observe loop per
  entity.
- **M4.3 Code migration REPL → source** — the migration direction is one-way: snippets
  verified in the REPL are moved into the module file (with docstrings, type hints, and
  blank-line blocks per M1), never re-typed divergently. No working behavior may live
  only in the REPL session; the session is scaffolding, the source file is the
  deliverable.
- **M4.4 Pin REPL findings as tests** — every behavior confirmed interactively that the
  contract depends on (the guard's True/False branches and warning payload; the literal
  call tables of the four lines; the 25-entry scale; the `maximal_present` outcomes; the
  seven subscriptions) becomes an assertion in the task's logic/contract tests. The REPL
  observation is not done until it is pinned in `tests/`.
- **M4.5 REPL checkpoints in the task flow** — each coding task includes an explicit REPL
  verification checkbox between implementation and logic tests (see tasks: "REPL
  cycle"), covering: import resolution, one positive call, one negative call per error or
  no-op branch.

---

## Tasks

> **Package ordering rule**: coding tasks for each package are completed before starting
> the next (statuses → root → docs). Within each coding task, contract tests are written
> first (TDD workflow). The ralphex execution protocol steps (STEP 0–8) are embedded in
> each coding task. Every task is executed inside the project virtualenv (M1.2) and ends
> with the lint/format stage gate (M3.2) and the local commit gate (M3.3).

### Task 1: statuses cell — the `register_unique` guard and the extended recorder double (TDD coding)

<Context: this task creates the shared registration guard — the first new Routine of the
`statuses` cell contract — and extends the shared test double so later guard-routed
routines work against it. `goga_tool_pybuggy/statuses/guard.py` holds one function,
`register_unique(context: object, name: str, filepath: str, after: str | None = None,
before: str | None = None) -> bool`, implementing the algorithm verbatim from the Context
section above: scan `context.stages` for a matching `filepath`; on a hit emit exactly one
`logger.warning("status artifact already tracked", extra={"status_name": name,
"artifact_path": filepath, "occupied_by": entry.name})` and return `False`; otherwise call
`context.register(name, filepath, after=after, before=before)` (keyword passthrough — the
platform's positional order is `(name, filepath, before, after)`) and return `True`. The
guard never raises on a taken filepath, never retries, never cancels anything; a
structural `ValueError` from `context.register` propagates undamped (the guard owns no
anchor/name validation — the platform does). Stdlib `logging` only, module-level logger,
Google docstring with `Args` / `Returns` / `Raises`. The facade
`goga_tool_pybuggy/statuses/__init__.py` gains the `.guard` import and the
`register_unique` entry in `__all__` (alphabetical) plus the docstring update toward the
final wording (intermediate state: the five old routines + the guard — the old routines
are removed only in Task 3; purely additive, suite stays green). The shared double
`tests/statuses/conftest.py` gains the `stages` property (design, verbatim):

```python
class _TrackedEntry:
    """One synthesized scale entry — the attributes the guard reads."""

    def __init__(self, name: str, filepath: str) -> None:
        self.name = name
        self.filepath = filepath


class _RecorderContext:
    # … existing register(…) recording stays verbatim …

    @property
    def stages(self) -> list[_TrackedEntry]:
        """The accepted entries so far, qualified — the guard's uniqueness input."""
        return [_TrackedEntry(f"pybuggy.{name}", artifact) for name, artifact, _, _ in self.calls]
```

Rationale (design): the platform qualifies names on `register`, so the double mirrors it;
a later guard call then sees earlier calls of the same run — an intra-line filepath
duplicate would silently skip and fail the exact-calls assertion (free regression). The
builtin axis is deliberately absent from the double: per-line tests assert literal call
lists; builtin-collision belongs to the real-axis scale test and the explicit guard tests
below. Guard unit tests use a dedicated `_GuardContext` double (defined in
`tests/statuses/test_guard.py`) with pre-seeded `stages` plus the same `register`
recording.>

**Usages relevant to this task:**
- `conventions`: stdlib `logging` with structured `extra` (the warning standard);
  relative imports; Google docstrings; blank-line blocks; test file
  `tests/statuses/test_guard.py` mirroring `statuses/guard.py`; recorder doubles, no
  mocks; `caplog` for log assertions.
- `goga-statuses`: the hook `context` surface — `register(name, filepath, after=,
  before=)` and the `stages` property returning `[**builtin_axis, **accepted_entries]`
  of `Stage` objects (`name`, `filepath`, `after`, `before`); qualified storage
  `pybuggy.<name>`; the skip-with-warning convention.

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [ ] **STEP 0 (DECLARATION + ENVIRONMENT)**: declare this task (`Task 1: statuses cell —
      the register_unique guard and the extended recorder double`); ensure the project
      virtualenv exists (M1.2) — if `.venv/bin/pytest` is absent, run `python3 -m venv
      .venv && .venv/bin/pip install -e ".[test]"`.
- [ ] **STEP 1 (CONTRACT TESTS)**: create `tests/statuses/test_guard.py` — contract
      tests first: `test_register_unique_importable_from_facade`
      (`from goga_tool_pybuggy.statuses import register_unique`;
      `callable(register_unique)`; `"register_unique" in
      goga_tool_pybuggy.statuses.__all__`) and
      `test_register_unique_signature_matches_contract` (`inspect.signature` →
      `list(signature.parameters) == ["context", "name", "filepath", "after", "before"]`,
      `signature.parameters["context"].annotation is object`,
      `signature.parameters["name"].annotation is str`,
      `signature.parameters["filepath"].annotation is str`,
      `signature.parameters["after"].annotation == str | None`,
      `signature.parameters["before"].annotation == str | None` (the module carries no
      `from __future__ import annotations` — annotations evaluate to real objects, and
      `str | None` compares as the UnionType object), `signature.return_annotation is bool`).
      Expected to fail now (`guard.py` does not exist).
- [ ] **STEP 2 (IMPLEMENTATION)**: create `goga_tool_pybuggy/statuses/guard.py` per the
      task context — module docstring ("The shared registration guard — one pybuggy
      status per artifact filepath."), `import logging`, module-level `logger =
      logging.getLogger(__name__)`, the function with its Google docstring (`Args` for
      the five parameters, `Returns` for the bool, `Raises` documenting the propagating
      `ValueError` from `context.register`), the scan loop, the single structured
      warning, the keyword register call, the two returns; one blank line between
      logical blocks (M1.6).
- [ ] **STEP 2 (IMPLEMENTATION)**: update `goga_tool_pybuggy/statuses/__init__.py` — add
      `from .guard import register_unique`; insert `"register_unique"` into `__all__` in
      alphabetical position; adjust the module docstring toward "…and the shared
      registration guard" (the final four-lines wording lands in Task 3 when the old
      routines leave).
- [ ] **STEP 2 (IMPLEMENTATION)**: extend `tests/statuses/conftest.py` — add the
      `_TrackedEntry` class and the `stages` property on `_RecorderContext` verbatim
      from the task context (the existing `register` recording and the
      `recorder_context` fixture stay untouched).
- [ ] **REPL cycle (M4)**: in the venv REPL — `from goga_tool_pybuggy.statuses import
      register_unique` resolves; drive it against an inline double with `stages = []`
      and a recording `register` → observe the keyword call and `True`; re-run with
      `stages = [("_TrackedEntry" instance, "completed/plan.md")]` and
      `filepath="completed/plan.md"` → observe `False`, no register call, one warning
      with the three `extra` keys (inspect via `logging` capture or the record object);
      re-run with a `register` that raises `ValueError` on both anchors `None` → observe
      the exception propagating (no warning, no `False`); `importlib.reload` after any
      edit.
- [ ] **STEP 3 (INTERFACE VERIFICATION)**: `.venv/bin/pytest tests/statuses/test_guard.py -v`
      — all contract tests pass.
- [ ] **STEP 4 (LOGIC TESTS)**: in `tests/statuses/test_guard.py`, class
      `TestRegisterUnique` with the `_GuardContext` double (pre-seeded `stages` + the
      register recorder) — the design's five guard scenarios (the design's sixth guard
      scenario — `test_register_unique_does_not_cancel_remaining_registrations` — lands
      in Task 3, after the real fix line exists):
      `test_register_unique_registers_when_filepath_free` (`stages = []`; call
      `("web.patch.planned", "patch-plan.md", after="empty")`; assert `result is True`
      and `context.calls == [("web.patch.planned", "patch-plan.md", "empty", None)]`);
      `test_register_unique_passes_both_anchors_unchanged` (`stages = []`; call
      `("automate.testcases-designed", "testcases.md", after="backlog",
      before="prototyped")`; assert `context.calls ==
      [("automate.testcases-designed", "testcases.md", "backlog", "prototyped")]`);
      `test_register_unique_skips_when_builtin_artifact_taken` (`stages =
      [_TrackedEntry("done", "completed/plan.md")]`, `caplog.set_level(logging.WARNING)`;
      call `("automate.done", "completed/plan.md", after="done")`; assert `result is
      False`, `context.calls == []`, `len(caplog.records) == 1`,
      `record.getMessage() == "status artifact already tracked"`,
      `record.status_name == "automate.done"`,
      `record.artifact_path == "completed/plan.md"`, `record.occupied_by == "done"`);
      `test_register_unique_skips_when_earlier_pybuggy_entry_taken` (`stages =
      [_TrackedEntry("pybuggy.fix.collected", "fix-collect.md")]`; call
      `("web.fix.collected", "fix-collect.md", after="empty")`; assert `result is False`,
      `context.calls == []`, `record.occupied_by == "pybuggy.fix.collected"`);
      `test_register_unique_passes_structural_violation_through` (a `_GuardContext`
      whose `register` records the call but raises
      `ValueError("status entry 'pybuggy.<name>': at least one anchor is required")`
      when both anchors are `None`, mimicking `StatusRegistry.register`;
      `caplog.set_level(logging.WARNING)`; `with pytest.raises(ValueError):
      register_unique(context, "my.status", "my.md")`; assert `context.calls == []`,
      `caplog.records == []`).
- [ ] **STEP 5 (DEBUGGING)**: `.venv/bin/pytest tests/ -x` — fix implementation code
      until all tests pass (M2.9: never fix test code unless it contradicts the design).
- [ ] **STEP 6 (CONTRACT RE-VERIFICATION)**: facade probe — `.venv/bin/python -c "from
      goga_tool_pybuggy.statuses import register_unique"`; confirm the guard touches
      ONLY `context.stages` and `context.register` (no `tool_prefix`, no registry
      internals); confirm the warning message and `extra` keys match the contract
      exactly.
- [ ] **STEP 7 (LINT)**: `.venv/bin/ruff format goga_tool_pybuggy/ tests/` then
      `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — fix formatting, decompose if
      necessary.
- [ ] **STEP 8 (COMPLETION + COMMIT GATE)**: mark this task's checkboxes complete; run
      the local commit gate (M3.3) and commit exactly
      `goga_tool_pybuggy/statuses/guard.py`, `goga_tool_pybuggy/statuses/__init__.py`,
      `tests/statuses/conftest.py`, `tests/statuses/test_guard.py`.
- [ ] → REVIEW → APPROVAL → NEXT TASK

### Task 2: statuses cell — the `web.patch` status line `register_web_patch_statuses` (TDD coding)

<Context: this task creates the second new Routine of the `statuses` cell contract — the
web patch status line. `goga_tool_pybuggy/statuses/web_patch.py` holds one function,
`register_web_patch_statuses(context: object) -> None`, issuing three literal
`register_unique` calls in normative table order: `("web.patch.planned", "patch-plan.md",
after="empty")`, `("web.patch.applied", "patch-apply.md",
after="pybuggy.web.patch.planned")`, `("web.patch.accepted", "patch-accept.md",
after="pybuggy.web.patch.applied")` — the chain anchored after the builtin `empty`, each
status anchored to its predecessor. The `commit-changes` stage writes no artifact and
gets no status — the line stops at three registrations by design (module docstring notes
this). Import: `from .guard import register_unique` (relative, per conventions). Return
values of the guard are ignored (a skip never cancels the remaining registrations).
Errors: none of its own — the guard's skip-with-warning and the platform's structural
`ValueError` are the only failure paths. The facade
`goga_tool_pybuggy/statuses/__init__.py` gains the `.web_patch` import and the
`register_web_patch_statuses` entry in `__all__` (alphabetical, after
`register_unique`) — purely additive, suite stays green. Tests: the new
`tests/statuses/test_web_patch.py` mirrors the module per M2.1 and reuses the extended
`recorder_context` fixture (its new `stages` property makes the double guard-compatible:
each earlier call becomes a tracked entry, so the exact-calls assertion also proves no
intra-line filepath collision).>

**Usages relevant to this task:**
- `conventions`: relative imports; Google docstrings; blank-line blocks between the
  literal guard calls; test file `tests/statuses/test_web_patch.py` mirroring
  `statuses/web_patch.py`; the `recorder_context` double, no mocks.
- `goga-statuses`: the registration surface — anchors passed verbatim (qualified for
  same-run predecessors, bare for builtins); registered names carry no tool prefix.

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [ ] **STEP 0 (DECLARATION)**: declare this task (`Task 2: statuses cell — the web.patch
      status line register_web_patch_statuses`).
- [ ] **STEP 1 (CONTRACT TESTS)**: create `tests/statuses/test_web_patch.py` — contract
      tests first: `test_register_web_patch_statuses_importable_from_facade`
      (`from goga_tool_pybuggy.statuses import register_web_patch_statuses`;
      `callable(register_web_patch_statuses)`; `"register_web_patch_statuses" in
      goga_tool_pybuggy.statuses.__all__`) and
      `test_register_web_patch_statuses_signature_matches_contract`
      (`inspect.signature` → `list(signature.parameters) == ["context"]`,
      `signature.parameters["context"].annotation is object`,
      `signature.return_annotation is None`). Expected to fail now.
- [ ] **STEP 2 (IMPLEMENTATION)**: create `goga_tool_pybuggy/statuses/web_patch.py` per
      the task context — module docstring (the web patch status line; the commit stage
      writes no artifact and gets no status); `from .guard import register_unique`; the
      function with its Google docstring; three guard calls in table order, one blank
      line between them.
- [ ] **STEP 2 (IMPLEMENTATION)**: update `goga_tool_pybuggy/statuses/__init__.py` — add
      `from .web_patch import register_web_patch_statuses`; insert
      `"register_web_patch_statuses"` into `__all__` in alphabetical position (between
      `"register_web_fix_statuses"` and `"register_web_statuses"` — the intermediate list
      still carries the two old web routines).
- [ ] **REPL cycle (M4)**: in the venv REPL — `from goga_tool_pybuggy.statuses import
      register_web_patch_statuses` resolves; drive it against the extended inline
      recorder (with the `stages` property); observe the three tuples
      `("web.patch.planned", "patch-plan.md", "empty", None)`,
      `("web.patch.applied", "patch-apply.md", "pybuggy.web.patch.planned", None)`,
      `("web.patch.accepted", "patch-accept.md", "pybuggy.web.patch.applied", None)` and
      that each `after` names the previous call's qualified form or `empty`;
      `importlib.reload` after any edit.
- [ ] **STEP 3 (INTERFACE VERIFICATION)**: `.venv/bin/pytest
      tests/statuses/test_web_patch.py -v` — all contract tests pass.
- [ ] **STEP 4 (LOGIC TESTS)**: in `tests/statuses/test_web_patch.py` —
      `test_register_web_patch_statuses_registers_three_statuses_in_order` using the
      `recorder_context` fixture, asserting `recorder_context.calls == [
      ("web.patch.planned", "patch-plan.md", "empty", None),
      ("web.patch.applied", "patch-apply.md", "pybuggy.web.patch.planned", None),
      ("web.patch.accepted", "patch-accept.md", "pybuggy.web.patch.applied", None)]` —
      the acceptance criterion "pipeline order, predecessor anchors, first after
      `empty`"; also pins that the commit stage gets no status.
- [ ] **STEP 5 (DEBUGGING)**: `.venv/bin/pytest tests/ -x` — fix implementation code
      until all tests pass.
- [ ] **STEP 6 (CONTRACT RE-VERIFICATION)**: facade probe — `.venv/bin/python -c "from
      goga_tool_pybuggy.statuses import register_web_patch_statuses"`; confirm the three
      literals are byte-identical to the CODEMANIFEST normative table.
- [ ] **STEP 7 (LINT)**: `.venv/bin/ruff format goga_tool_pybuggy/ tests/` then
      `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — fix formatting, decompose if
      necessary.
- [ ] **STEP 8 (COMPLETION + COMMIT GATE)**: mark this task's checkboxes complete; run
      the local commit gate (M3.3) and commit exactly
      `goga_tool_pybuggy/statuses/web_patch.py`,
      `goga_tool_pybuggy/statuses/__init__.py`, `tests/statuses/test_web_patch.py`.
- [ ] → REVIEW → APPROVAL → NEXT TASK

### Task 3: the atomic swap — guard-routed lines, the five-type facade, the seven-subscription root, and the full test realignment (TDD coding)

<Context: this task lands the coupled core of the topic in ONE task — the task file's
scope estimate declares the code change single-task, and the coupling is mechanical:
deleting `web.py`/`web_fix.py` removes facade exports that `reg_hooks.py` imports, which
breaks the package import and the entire suite; the old tests import the deleted routines
directly. Splitting would leave a red gate between tasks. Everything below moves
together: the four line modules (three rewritten, one already new), the facade to its
final five-type shape, the two module deletions, the `reg_hooks.py` rewrite, and the full
test realignment (three files rewritten in place, the scale file rewritten, the reg_hooks
test updated, two test files deleted).

`statuses/automate.py` — reduced to the remainder, guard-routed, module docstring
rewritten (the automate remainder — the two statuses whose artifacts are not builtins;
the old reverse-order-from-`done` note is gone): two calls —
`register_unique(context, "automate.testcases-designed", "testcases.md", after="backlog",
before="prototyped")` then `register_unique(context, "automate.requirements-created",
"requirements.md", after="defined", before="pybuggy.automate.testcases-designed")`.
Order is normative: step 2 anchors below the status registered in step 1.

`statuses/fix.py` — the neutral line, guard-routed, module docstring stating the
neutrality rationale (the fix artifacts are shared by the two fix pipelines; one topic
hosts one fix lifecycle at a time): five calls in table order —
`("fix.collected", "fix-collect.md", after="empty")`,
`("fix.analyzed", "fix-analysis.md", after="pybuggy.fix.collected")`,
`("fix.planned", "fix-plan.md", after="pybuggy.fix.analyzed")`,
`("fix.executed", "fix-execute.md", after="pybuggy.fix.planned")`,
`("fix.reviewed", "fix-review.md", after="pybuggy.fix.executed")`.

`statuses/patch.py` — names and anchors byte-for-byte unchanged, only the six direct
`context.register` calls become `register_unique` calls: `("api.patch.intended",
"intent.md", after="empty")`, `("api.patch.analyzed", "impact.md",
after="pybuggy.api.patch.intended")`, `("api.patch.applied", "apply.md",
after="pybuggy.api.patch.analyzed")`, `("api.patch.designed", "rework.md",
after="pybuggy.api.patch.applied")`, `("api.patch.planned", "workplan.md",
after="pybuggy.api.patch.designed")`, `("api.patch.done", "completed/workplan.md",
after="pybuggy.api.patch.planned")`.

`statuses/__init__.py` — the final facade verbatim from the Context section: imports
from `.automate`, `.fix`, `.guard`, `.patch`, `.web_patch`; `__all__` = exactly the five
contract types, alphabetical; docstring "Statuses cell facade — the four pybuggy status
lines and the shared registration guard."; the `.web` / `.web_fix` imports and entries
are gone.

Deletions: `goga_tool_pybuggy/statuses/web.py`, `goga_tool_pybuggy/statuses/web_fix.py`
(`git rm`), plus the `__pycache__` leftovers of the statuses package. No other production
module imports them after this task's `reg_hooks.py` rewrite (verified by the design:
only `reg_hooks.py` and the facade referenced them).

`reg_hooks.py` — the seven-subscription table verbatim from the Context section: the
`.statuses` import becomes the four line routines; subscriptions 1–4 in exact order
(automate → fix → patch → web.patch — the order fixes the assembled-scale block order),
then the unchanged onboarding/autonomy tail; function docstring "seven subscriptions"
(was "eight"); module docstring scope wording unchanged.

Tests: `tests/statuses/test_automate.py` rewritten to the two-entry table;
`test_fix.py` rewritten to the five neutral entries; `test_patch.py` updated to the
guard-routed style (same six tuples — the recorder sees identical calls because the
guard is a pass-through on free filepaths); `tests/statuses/test_web.py` and
`test_web_fix.py` DELETED (`git rm`) together with their subject routines — their
coverage (four/five call tables) is superseded by the neutral-line tests and the scale
test; no new file replaces them by name. `tests/statuses/test_scale_assembly.py`
rewritten: the module docstring updated to the four lines; the `_EXPECTED_SCALE`
constant replaced with the 25-entry list below; the placement test renamed
`test_four_lines_place_completely_in_normative_order` driving the four routines in
subscription order (automate → fix → patch → web.patch) over a real
`StatusRegistry(builtin_stages=list(_BUILTIN_AXIS), tool_prefix="pybuggy")` and the
platform placement loop; plus the uniqueness, maximal_present, and public-assembly tests
detailed in STEP 4. `tests/test_reg_hooks.py` updated: module docstring "the seven hook
subscriptions", class docstring "seven entries", the test renamed
`test_register_hooks_subscribes_seven_hooks`, the import block reduced to the four line
routines. `tests/statuses/test_guard.py`: add
`test_register_unique_does_not_cancel_remaining_registrations` (its assertion table is
the real fix line's — the scenario is deferred to this task by design, not an optional
completion).>

**Usages relevant to this task:**
- `conventions`: relative imports; Google docstrings; counts updated in docstrings;
  tests updated in place; deletions explicit; the scale test imports the real platform
  pieces — no mocks.
- `goga-statuses`: the registration surface — keyword `register` passthrough, anchors
  verbatim (qualified for same-run predecessors, bare for builtins), skip-with-warning
  failure behavior, `_placement_index` anchor resolution, add-only builtins.
- `goga-topic-statuses`: `maximal_present(paths)` semantics — marks stages whose
  filepath is present, drops any strictly below another marked one, returns survivors
  in scale order; qualified status names.
- `registration` (imported, from `statuses`): the consumer-side subscription pattern —
  its subscribe example mirrors the seven-call table verbatim (read-only reference).
- `goga-hooks` / `goga-onboarding-hooks` (root usages): the facade callback contract
  (`subscribe(domain, action, name, hook)`) and the unchanged onboarding tail — context
  for the `reg_hooks.py` rewrite.
- `contribution` (root usage, autonomous cell): the `autonomy` subscription line —
  unchanged step 7.

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [ ] **STEP 0 (DECLARATION)**: declare this task (`Task 3: the atomic swap — guard-routed
      lines, the five-type facade, the seven-subscription root, and the full test
      realignment`).
- [ ] **STEP 1 (CONTRACT TESTS)**: write the target contract tests FIRST so they fail
      against the current code: in `tests/statuses/test_scale_assembly.py` replace
      `_EXPECTED_SCALE` with the 25-entry constant below and rewrite the placement test
      to `test_four_lines_place_completely_in_normative_order` importing only the four
      line routines from the facade; in `tests/test_reg_hooks.py` rename the table test
      to `test_register_hooks_subscribes_seven_hooks` with the seven-entry table and the
      reduced import block; in `tests/statuses/test_automate.py` /
      `test_fix.py` / `test_patch.py` rewrite the contract tests' expectations to the
      new tables (facade import checks for the four routines stay; signature tests stay
      — names and signatures do not move). The facade contract tests for
      `register_web_statuses` / `register_web_fix_statuses` are removed with their files
      in this same step-set.
- [ ] **STEP 2 (IMPLEMENTATION)**: rewrite `goga_tool_pybuggy/statuses/automate.py` to
      the two-call remainder per the task context (docstring, guard import, two
      `register_unique` calls in normative order).
- [ ] **STEP 2 (IMPLEMENTATION)**: rewrite `goga_tool_pybuggy/statuses/fix.py` to the
      five-call neutral line per the task context (neutrality rationale in the module
      docstring).
- [ ] **STEP 2 (IMPLEMENTATION)**: re-route `goga_tool_pybuggy/statuses/patch.py` — the
      six literals byte-for-byte unchanged, each direct `context.register` replaced by
      `register_unique`; add the `.guard` import.
- [ ] **STEP 2 (IMPLEMENTATION)**: rewrite `goga_tool_pybuggy/statuses/__init__.py` to
      the final facade verbatim from the Context section (five imports, five `__all__`
      entries, the four-lines-plus-guard docstring).
- [ ] **STEP 2 (IMPLEMENTATION)**: delete `goga_tool_pybuggy/statuses/web.py` and
      `goga_tool_pybuggy/statuses/web_fix.py` (`git rm`) and remove the statuses
      package's `__pycache__` leftovers.
- [ ] **STEP 2 (IMPLEMENTATION)**: rewrite `goga_tool_pybuggy/reg_hooks.py` — the
      `.statuses` import reduced to the four line routines; the seven-subscription table
      verbatim from the Context section (statuses quartet in order, then declare, amend,
      autonomy); docstring "seven subscriptions".
- [ ] **STEP 2 (IMPLEMENTATION)**: delete `tests/statuses/test_web.py` and
      `tests/statuses/test_web_fix.py` (`git rm`).
- [ ] **REPL cycle (M4)**: in the venv REPL — re-import the facade
      (`importlib.reload(goga_tool_pybuggy.statuses)`) and confirm the five exports;
      assemble the scale for real: `from goga.history.statuses.registry import
      StatusRegistry`, `from goga.history.statuses.assembly import _BUILTIN_AXIS,
      _placement_index`; `registry = StatusRegistry(builtin_stages=list(_BUILTIN_AXIS),
      tool_prefix="pybuggy")`; call the four routines in subscription order; run the
      platform placement loop; observe `[stage.name for stage in stages]` equals the
      25-entry `_EXPECTED_SCALE` (the normative assertion constant below) with zero
      warnings; spot-check `maximal_present(["fix-analysis.md"]) == ["pybuggy.fix.analyzed"]`,
      `maximal_present(["completed/plan.md"]) == ["done"]`,
      `maximal_present(["requirements.md"]) == ["pybuggy.automate.requirements-created"]`,
      `maximal_present(["patch-accept.md"]) == ["pybuggy.web.patch.accepted"]`;
      drive `register_hooks` against an inline `_RecorderHooks`-shaped double and
      observe the seven tuples; `importlib.reload` after any edit.
- [ ] **STEP 3 (INTERFACE VERIFICATION)**: `.venv/bin/pytest tests/statuses/ tests/test_reg_hooks.py -v`
      — all contract tests pass.
- [ ] **STEP 4 (LOGIC TESTS)**: realign the logic tests — in
      `tests/statuses/test_automate.py`:
      `test_register_automate_statuses_registers_two_statuses_in_order` asserting
      `recorder_context.calls == [("automate.testcases-designed", "testcases.md",
      "backlog", "prototyped"), ("automate.requirements-created", "requirements.md",
      "defined", "pybuggy.automate.testcases-designed")]` (pins the reduced remainder,
      the re-resolved anchors, and the normative order); in `tests/statuses/test_fix.py`:
      `test_register_fix_statuses_registers_five_neutral_statuses_in_order` asserting
      the five `("fix.*", "fix-*.md", "<predecessor>", None)` tuples exactly as the
      normative table (prevents reintroducing `api.fix.*` / `web.fix.*` duplicates on
      the shared artifacts); in `tests/statuses/test_patch.py`:
      `test_register_patch_statuses_registers_six_statuses_in_order` asserting the six
      tuples byte-for-byte as before (catches accidental renames while routing through
      the guard); in `tests/test_reg_hooks.py`:
      `test_register_hooks_subscribes_seven_hooks` asserting `recorder.calls ==` the
      seven-entry table (statuses quartet in order with the neutral names, onboarding
      pair, autonomy), module/class docstrings saying "seven"; ADD
      `test_register_unique_does_not_cancel_remaining_registrations` to
      `tests/statuses/test_guard.py` — it belongs to this task because it drives the
      real `register_fix_statuses` through the guard, which exists only after this
      task's rewrite (setup:
      `_GuardContext` with `stages = [_TrackedEntry("pybuggy.fix.planned",
      "fix-plan.md")]`; input: the real `register_fix_statuses(context)`; assertions:
      the four surviving tuples `[("fix.collected", "fix-collect.md", "empty", None),
      ("fix.analyzed", "fix-analysis.md", "pybuggy.fix.collected", None),
      ("fix.executed", "fix-execute.md", "pybuggy.fix.planned", None),
      ("fix.reviewed", "fix-review.md", "pybuggy.fix.executed", None)]`, exactly one
      warning record with `record.status_name == "fix.planned"`).
- [ ] **STEP 4 (LOGIC TESTS — scale assembly)**: rewrite
      `tests/statuses/test_scale_assembly.py` completely — module docstring (the four
      status lines against the real goga platform axis); imports: the four line routines
      from the facade plus the platform pieces; the normative assertion constant
      (design, verbatim):

```python
_EXPECTED_SCALE: list[str] = [
    "empty",
    "pybuggy.fix.collected",
    "pybuggy.api.patch.intended",
    "pybuggy.web.patch.planned",
    "pybuggy.web.patch.applied",
    "pybuggy.web.patch.accepted",
    "pybuggy.api.patch.analyzed",
    "pybuggy.api.patch.applied",
    "pybuggy.api.patch.designed",
    "pybuggy.api.patch.planned",
    "pybuggy.api.patch.done",
    "pybuggy.fix.analyzed",
    "pybuggy.fix.planned",
    "pybuggy.fix.executed",
    "pybuggy.fix.reviewed",
    "todo",
    "defined",
    "discovered",
    "backlog",
    "pybuggy.automate.requirements-created",
    "pybuggy.automate.testcases-designed",
    "prototyped",
    "designed",
    "planned",
    "done",
]
```

      Tests: `test_four_lines_place_completely_in_normative_order` (real
      `StatusRegistry(builtin_stages=list(_BUILTIN_AXIS), tool_prefix="pybuggy")`; the
      four routines called in subscription order; the platform placement loop from the
      current test; assert `[stage.name for stage in stages] == _EXPECTED_SCALE`);
      `test_assembled_scale_filepath_uniqueness` (collect
      `[stage.filepath for stage in registry.stages]`; assert `len(filepaths) == 25` and
      `len(set(filepaths)) == 25` — the core acceptance assertion of the topic);
      `test_maximal_present_outcomes` (over the assembled `StatusScale`:
      `maximal_present(["fix-analysis.md"]) == ["pybuggy.fix.analyzed"]`;
      `maximal_present(["completed/plan.md"]) == ["done"]`;
      `maximal_present(["plan.md"]) == ["planned"]`;
      `maximal_present(["requirements.md"]) == ["pybuggy.automate.requirements-created"]`;
      `maximal_present(["patch-accept.md"]) == ["pybuggy.web.patch.accepted"]`;
      `maximal_present(["fix-collect.md", "fix-analysis.md", "fix-plan.md",
      "fix-execute.md", "fix-review.md"]) == ["pybuggy.fix.reviewed"]`;
      `maximal_present([]) == ["empty"]`); keep
      `test_public_assembly_registers_all_pybuggy_statuses_without_warnings`
      (unchanged shape: the `_PYBUGGY_INSTALLED` skipif guard stays; `caplog` at
      WARNING; `assemble_status_scale()`; assert all sixteen qualified pybuggy names —
      2 automate + 5 fix + 6 api patch + 3 web patch — appear in
      `[stage.name for stage in scale.stages]`, and no record with
      `getMessage() == "skipping status registration"`).
- [ ] **STEP 5 (DEBUGGING)**: `.venv/bin/pytest tests/ -x` — fix implementation code
      until all tests pass (an anchor-cascade defect — an anchor naming a removed
      status — surfaces here as a placement error or a missing entry, exactly what the
      scale test exists to catch).
- [ ] **STEP 6 (CONTRACT RE-VERIFICATION)**: facade probes — `.venv/bin/python -c "from
      goga_tool_pybuggy.statuses import register_automate_statuses,
      register_fix_statuses, register_patch_statuses, register_unique,
      register_web_patch_statuses"` and `.venv/bin/python -c "import
      goga_tool_pybuggy.statuses as s; assert s.__all__ ==
      ['register_automate_statuses', 'register_fix_statuses',
      'register_patch_statuses', 'register_unique', 'register_web_patch_statuses']"`;
      confirm the seven subscriptions match the CODEMANIFEST algorithm exactly; confirm
      no surviving import of `register_web_statuses` / `register_web_fix_statuses`
      anywhere (`grep -rn "register_web_statuses\|register_web_fix_statuses"
      goga_tool_pybuggy/ tests/` — expect zero matches: the alternation does not match
      `register_web_patch_statuses`, which shares no `register_web_statuses` /
      `register_web_fix_statuses` substring, and the routine itself is verified by the
      facade probe above);
      confirm `goga drift` no longer lists the four current entries (schema_only /
      codegraph_only reconciled for these cells).
- [ ] **STEP 7 (LINT)**: `.venv/bin/ruff format goga_tool_pybuggy/ tests/` then
      `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — fix formatting, decompose if
      necessary.
- [ ] **STEP 8 (COMPLETION + COMMIT GATE)**: mark this task's checkboxes complete; run
      the local commit gate (M3.3) and commit exactly `goga_tool_pybuggy/statuses/automate.py`,
      `goga_tool_pybuggy/statuses/fix.py`, `goga_tool_pybuggy/statuses/patch.py`,
      `goga_tool_pybuggy/statuses/__init__.py`, `goga_tool_pybuggy/reg_hooks.py`,
      `tests/statuses/test_guard.py`, `tests/statuses/test_automate.py`,
      `tests/statuses/test_fix.py`, `tests/statuses/test_patch.py`,
      `tests/statuses/test_scale_assembly.py`, `tests/test_reg_hooks.py`, and the
      deletions of `goga_tool_pybuggy/statuses/web.py`,
      `goga_tool_pybuggy/statuses/web_fix.py`, `tests/statuses/test_web.py`,
      `tests/statuses/test_web_fix.py`.
- [ ] → REVIEW → APPROVAL → NEXT TASK

### Task 4: docs and skill alignment — the status-name sweep with the final grep verification (package data)

<Context: this task aligns every human-facing surface with the implemented scale —
markdown only, no `.py` file touched, the suite stays green by construction. Keep each
file's table column style and heading levels. The replacements (design, verbatim):

- `docs/pipelines/api-automate.md` — the Topic status table reduces to two rows
  (`requirements.md` → `pybuggy.automate.requirements-created`, `testcases.md` →
  `pybuggy.automate.testcases-designed`); replace the "one pybuggy status per artifact"
  sentence with the one-status-per-artifact rules: the other chain artifacts (`arch.md`,
  `design.md`, `plan.md`, `completed/plan.md`) carry builtin statuses only; every
  registration routes through the shared guard.
- `docs/pipelines/web-automate.md` — the Status model section rewritten: the web
  automate pipeline registers no statuses of its own; `requirements.md` carries the
  shared neutral `pybuggy.automate.requirements-created`; `design.md` / `plan.md` /
  `completed/plan.md` read as the builtins `designed` / `planned` / `done`; drop the
  "two apply independently" duplicate-status sentence.
- `docs/pipelines/api-fix.md` — table rows to `pybuggy.fix.collected` …
  `pybuggy.fix.reviewed`; the line is the single neutral fix line shared by both fix
  pipelines; update the mid-repair example to `[pybuggy.fix.analyzed] [done]`.
- `docs/pipelines/web-fix.md` — same table swap; replace the "same artifact names…
  chains stay distinct" sentence with: the artifacts are shared, so the topic carries
  the one neutral fix line — `pybuggy.fix.*` — regardless of which fix pipeline runs;
  example `[pybuggy.fix.analyzed] [done]`.
- `docs/pipelines/api-patch.md` — statuses unchanged; replace the example's removed
  `[pybuggy.api.automate.done]` with a surviving/builtin status (e.g.
  `[pybuggy.api.patch.planned] [done]`).
- `docs/pipelines/web-patch.md` — replace "The patch line registers no topic statuses
  …" with the three-status line: `pybuggy.web.patch.planned` → `patch-plan.md`,
  `pybuggy.web.patch.applied` → `patch-apply.md`, `pybuggy.web.patch.accepted` →
  `patch-accept.md`, chained after the builtin `empty`, read via `goga history status`;
  keep the "no autonomous window" clause (it stays true).
- `goga_tool_pybuggy/skills/pybuggy/SKILL.md` — the web fix flow sentence: artifacts are
  tracked by the `pybuggy.fix.*` status line (the same neutral line as the api fix flow
  — one topic hosts one fix lifecycle at a time).

The final verification block closes the topic's acceptance criteria: the stale-name grep
over everything outside `.goga/history/**`.>

**Read-only reminder: the CODEMANIFEST and `.usages/` files stay untouched by this task —
the docs pages describe the contracts but never modify them.**

**Usages relevant to this task:**
- `conventions`: nothing code-level — markdown authoring; the venv is needed only for
  the lint gate commands.
- Design "Additional Instructions" item 3: the verbatim replacement content above.

- [ ] Apply the seven file edits per the context above — `docs/pipelines/api-automate.md`,
      `docs/pipelines/web-automate.md`, `docs/pipelines/api-fix.md`,
      `docs/pipelines/web-fix.md`, `docs/pipelines/api-patch.md`,
      `docs/pipelines/web-patch.md`, `goga_tool_pybuggy/skills/pybuggy/SKILL.md` —
      keeping each file's table column style and heading levels.
- [ ] Verify the stale-name sweep (the acceptance criterion): `grep -rnE
      "pybuggy\.(web\.automate|web\.fix|api\.fix)\." goga_tool_pybuggy/ docs/ tests/
      .goga/usages/` → zero hits; `grep -rnE
      "pybuggy\.api\.automate\.(done|coding-planned|code-designed|arch-prepared|requirements-created)"
      goga_tool_pybuggy/ docs/ tests/ .goga/usages/` → zero hits — the pattern is
      grouped under the removed `api.automate.` prefix, so the SURVIVING name
      `pybuggy.automate.requirements-created` must NOT match (verify it does not);
      confirm the surviving name is present where it belongs (`grep -rn
      "pybuggy.automate.requirements-created" docs/ goga_tool_pybuggy/ | head`).
- [ ] Verify the positive references: the sixteen qualified names appear in
      `goga_tool_pybuggy/.usages/assembly.md`'s status table (already materialized —
      read-only cross-check, no edit) and the docs pages carry the new tables.
- [ ] Run the contract gates: `goga lint` (27 cells, 0 errors) and `goga drift` (no
      entries for `goga_tool_pybuggy/statuses` or the root cell — contract and code
      reconciled).
- [ ] Lint gate (M3.2): `.venv/bin/ruff check goga_tool_pybuggy/ tests/` and
      `.venv/bin/ruff format --check goga_tool_pybuggy/ tests/` — clean (no `.py`
      touched).
- [ ] Commit gate (M3.3): `.venv/bin/pytest tests/ -x` green; commit exactly the seven
      markdown paths above.

---

## Validation Commands

- `.venv/bin/pytest tests/ -x`: Run all tests (the convention's run-all command; green
  at every task gate — every task in this plan leaves the full suite green)
- `.venv/bin/pytest tests/statuses/ tests/test_reg_hooks.py -v`: Focused suite for every
  test file this plan touches
- `.venv/bin/ruff check goga_tool_pybuggy/ tests/`: Lint check (M3.1 config; exit 0
  required at every task end and before every commit)
- `.venv/bin/ruff format --check goga_tool_pybuggy/ tests/`: Format check on every file
  the tasks touch (apply `ruff format` first; M3.2/M3.3)
- `.venv/bin/python -c "from goga_tool_pybuggy.statuses import register_automate_statuses, register_fix_statuses, register_patch_statuses, register_unique, register_web_patch_statuses"`:
  Statuses facade check (exactly the five contract types)
- `.venv/bin/python -c "from goga_tool_pybuggy import register_hooks"`: Root facade
  check (unchanged facade, re-verified)
- `goga lint`: Contract consistency of the read-only manifests — 27 cells, 0 errors
- `goga drift`: Empty for `goga_tool_pybuggy/statuses` and the root cell after Task 3
  (the current `schema_only`/`codegraph_only` entries reconciled)
- `grep -rnE "pybuggy\.(web\.automate|web\.fix|api\.fix)\." goga_tool_pybuggy/ docs/ tests/ .goga/usages/`
  and `grep -rnE "pybuggy\.api\.automate\.(done|coding-planned|code-designed|arch-prepared|requirements-created)" goga_tool_pybuggy/ docs/ tests/ .goga/usages/`:
  Stale-name sweep — both must return zero hits (Task 4; the surviving
  `pybuggy.automate.requirements-created` must not match the second pattern)

---

## Completion Criteria

- [ ] Every contract entity is implemented in the correct `location`:
      `register_unique` in `statuses/guard.py`; `register_web_patch_statuses` in
      `statuses/web_patch.py`; `register_automate_statuses` (reduced) in
      `statuses/automate.py`; `register_fix_statuses` (neutral) in `statuses/fix.py`;
      `register_patch_statuses` (guard-routed) in `statuses/patch.py`;
      `register_hooks` (seven) in `reg_hooks.py`
- [ ] Every contract entity is accessible from the facade: statuses `__all__` carries
      exactly the five contract types, alphabetical; the root facade still carries
      `register_hooks` (unchanged file)
- [ ] Properties and methods match the declared API — in particular
      `register_unique(context: object, name: str, filepath: str, after: str | None,
      before: str | None) -> registered: bool` and the four line routines carrying
      exactly `(context: object)` returning `None`
- [ ] Descriptions are reflected in behavior: the guard's skip-with-warning (one
      structured `WARNING`, `False`, never cancel, `ValueError` passthrough); the
      normative tables verbatim for all four lines; the seven subscriptions in the exact
      order that fixes the assembled-scale block order
- [ ] Deleted entities are gone: `statuses/web.py`, `statuses/web_fix.py`, their tests,
      and every import of their routines
- [ ] The assembled scale is exactly the 25-entry `_EXPECTED_SCALE`; the 25 filepaths
      are unique; every anchor resolves with zero
      `"skipping status registration"` warnings; the `maximal_present` acceptance
      outcomes hold
- [ ] Every coding task followed the TDD workflow (contract tests → code →
      verification → logic tests → debugging → re-verification → lint)
- [ ] Contract tests and logic tests cover facade, API, and behavior within each coding
      task; the scale-assembly integration tests drive the real platform pieces
- [ ] The docs/skill sweep is applied (seven files) and the stale-name greps return
      zero hits outside `.goga/history/**`
- [ ] No package boundary was expanded (no new cells, no new facades beyond the
      statuses `__all__` final shape, no changes to out-of-scope files: the goga
      platform, artifact filenames, pipeline/skill logic beyond the status references)
- [ ] `CODEMANIFEST` and `.usages/` files were not modified (contract and consumer docs
      are read-only; the apply-architecture stage's uncommitted changes remain
      untouched for the pipeline's commit-changes stage)
- [ ] All validation commands pass — `pytest tests/ -x` fully green, both ruff commands
      clean, every facade probe resolves, `goga lint` 27 cells 0 errors, `goga drift`
      reconciled for the changed cells, both stale-name greps empty
- [ ] Every Usages entry is mentioned in at least one task (`conventions`,
      `goga-statuses`, `goga-topic-statuses`; imported `registration`; root `goga-hooks`,
      `goga-onboarding-hooks`, `contribution`)
- [ ] The Mandatory Rules were enforced throughout: coding style per M1, test rules per
      M2, ruff lint+format at every task gate and every local commit per M3, and the
      REPL cycle (continuous evaluation, hot reloading, REPL→source migration, findings
      pinned as tests) per M4
