# Design Document: `web-patch`

Deduplicate pybuggy topic-status registration (one artifact carries at most one status)
and add the `web.patch` status line. This design turns the materialized contracts
(`goga_tool_pybuggy/statuses/CODEMANIFEST`, root `goga_tool_pybuggy/CODEMANIFEST`) into a
complete implementation specification: modules, algorithms, cross-cutting concerns,
docs/skills alignment, and the full test stack.

## Contract Changes

### Changed CODEMANIFEST Files

- `goga_tool_pybuggy/statuses/CODEMANIFEST`: five contract types (was five different ones) —
  `register_unique` added, `register_web_patch_statuses` added,
  `register_automate_statuses` reduced to the two-status remainder with re-resolved
  anchors, `register_fix_statuses` renamed to the neutral `fix.*` line,
  `register_patch_statuses` kept (registrations re-routed through the guard),
  `register_web_statuses` and `register_web_fix_statuses` removed; header Annotations
  rewritten (four lines + the guard + the two one-status-per-artifact rules); footer
  updated (`CreatedAt: 03/12/26`).
- `goga_tool_pybuggy/CODEMANIFEST` (root): the statuses Imports edge lists exactly the four
  line routines + the `registration` usage (`register_unique` deliberately NOT imported —
  the guard is internal to the statuses cell); one global-Annotations sentence updated
  ("four status lines"); `register_hooks` rewritten to seven subscriptions with the
  constraint "seven named hooks".

### New Entities

- `register_unique` — the shared registration guard at `goga_tool_pybuggy/statuses/guard.py`:
  issues one status registration through the surface unless the artifact filepath is
  already taken, then skips with one structured warning. Returns `registered: bool`.
- `register_web_patch_statuses` — the web patch status line at
  `goga_tool_pybuggy/statuses/web_patch.py`: three statuses (`web.patch.planned` /
  `applied` / `accepted`) chained after the builtin `empty`.

### Changed Entities

- `register_automate_statuses` (`statuses/automate.py`) — reduced to the two neutral
  statuses surviving the builtin collision rule: `automate.testcases-designed` →
  `testcases.md` (after `backlog`, before `prototyped`) and
  `automate.requirements-created` → `requirements.md` (after `defined`, before
  `pybuggy.automate.testcases-designed`). All registrations route through the guard.
- `register_fix_statuses` (`statuses/fix.py`) — the single neutral fix line
  (`fix.collected` / `analyzed` / `planned` / `executed` / `reviewed`) serving both fix
  pipelines; all registrations route through the guard.
- `register_patch_statuses` (`statuses/patch.py`) — the api patch line is unchanged in
  names and anchors; its six registrations route through the guard.
- `register_hooks` (`goga_tool_pybuggy/reg_hooks.py`) — seven subscriptions with neutral
  status hook names: `automate`, `fix`, `patch`, `web.patch`, plus the unchanged
  `declare` / `amend` / `autonomy`.

### Deleted Entities

- `register_web_statuses` (module `goga_tool_pybuggy/statuses/web.py` deleted) — the web
  automate line registered three statuses on builtin artifacts and one duplicating
  `requirements.md` status; nothing of it survives.
- `register_web_fix_statuses` (module `goga_tool_pybuggy/statuses/web_fix.py` deleted) —
  merged into the neutral fix line (same artifact set, one lifecycle per topic).

### Usages and Annotations Changes

- `goga_tool_pybuggy/statuses/.usages/registration.md` — REWRITTEN (already materialized
  by `apply-architecture`): neutral hook lineup, matching subscribe example, the
  "Wiring a new status line" section routed through `register_unique`, consumer
  preconditions. Verified consistent with this design; no further edits.
- `goga_tool_pybuggy/.usages/assembly.md` — the `## goga hooks platform integration`
  section replaced (already materialized): seven-row hook table, 16-entry status table,
  the one-status-per-artifact rules, the guard note, the 25-entry scale statement.
  Verified consistent; no further edits.
- Root and statuses CODEMANIFEST annotations — rewritten per the architecture plan
  (already on disk, lint-clean).

## Applied Fixes

### Fixed CODEMANIFEST Defects

- None. Phase 3 validation and Phase 4 tracing surfaced no contract defects: `goga lint`
  reports 0 errors over 27 cells; the Imports edge matches the declared types exactly;
  every anchor in every normative table names a builtin (`empty`, `defined`, `backlog`,
  `prototyped`) or a status registered earlier in the same run; the 16 pybuggy artifact
  filepaths are unique and disjoint from the 8 builtin artifacts; `goga schema
  --depends-on goga_tool_pybuggy/statuses` shows one direction (root only), no cycles.
  `goga drift` shows exactly the expected contract-leads-implementation state
  (`schema_only`: `register_unique`, `register_web_patch_statuses`; `codegraph_only`:
  `register_web_statuses`, `register_web_fix_statuses`).

## Entity Interaction and Data Flow

### Interaction Diagram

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

### Data Flows

1. **Scale assembly (run-time)** — the platform imports the root facade, calls
   `register_hooks`; the registry delivers one `StatusRegistry` per tool identity; the
   platform invokes each subscribed status hook with it; every hook funnels its literal
   registrations through `register_unique`; the guard passes each free filepath to
   `context.register` and skips taken ones with one warning; afterwards the platform
   resolves anchors (`_placement_index`) and builds the 25-entry scale.
2. **Guard decision (per registration)** — input `(context, name, filepath, after,
   before)`; the guard scans `context.stages` for an entry whose `filepath` equals the
   argument; a hit emits exactly one `logging.warning` and returns `False`; a miss calls
   `context.register` and returns `True`. Return values are ignored by the line routines —
   a skip never cancels the remaining registrations of the hook.
3. **Status consumption** — `goga history status` reads the assembled scale;
   `maximal_present(paths)` maps present artifacts to their maximal statuses. Verified
   outcomes on the new scale: `fix-analysis.md` → `pybuggy.fix.analyzed`;
   `completed/plan.md` → builtin `done` only; `plan.md` → builtin `planned` only;
   `requirements.md` → `pybuggy.automate.requirements-created`;
   `patch-accept.md` → `pybuggy.web.patch.accepted`.

### Entity Dependencies

- `statuses/guard.py` — no intra-cell dependencies; stdlib `logging` only.
- `statuses/automate.py`, `fix.py`, `patch.py`, `web_patch.py` — each imports
  `register_unique` from `.guard` (relative import per `conventions`).
- `statuses/__init__.py` — imports the four line routines + the guard; `__all__` carries
  exactly the five contract types.
- `reg_hooks.py` — imports the four line routines from `.statuses`, plus the unchanged
  `amend_workflow` (`.autonomous`) and `declare_pybuggy_session` /
  `amend_pybuggy_config` (`.commands.init`).
- Initialization order is irrelevant: all modules are import-pure; registration happens
  only when the platform invokes the hooks.
- NOTE: the root `goga_tool_pybuggy/web/` package (`generation_prompt`) is unrelated to
  `statuses/web.py` — the deletion touches only the file inside the statuses cell.

## Code Stack Trace

### Trace: `register_unique`

#### Chain

1. **Input**: a line routine calls `register_unique(context, name, filepath, after,
   before)` with literal arguments from its normative table.
2. **Step**: the guard iterates `context.stages` — the platform property returns a fresh
   list `[**builtin_axis, **accepted_entries]` of `Stage` objects (`name`, `filepath`,
   `after`, `before`) → checkpoint: attribute names verified against
   `goga/history/statuses/registry.py` and `scale.py` — **passed**.
3. **Step**: on an entry with `entry.filepath == filepath` the guard emits one
   `logging.warning("status artifact already tracked", extra={...})` and returns `False`
   → checkpoint: builtin axis is inside `context.stages`, so builtin-artifact collisions
   are caught by the same scan (builtin collision rule) — **passed**; message is distinct
   from the platform's `"skipping status registration"` so tests can tell the two warning
   classes apart — **passed**.
4. **Step**: otherwise `context.register(name, filepath, after=after, before=before)` —
   keyword call, safe against the platform's `(name, filepath, before, after)` positional
   order → checkpoint: signature verified against `StatusRegistry.register` — **passed**.
   The platform qualifies `name` with the tool prefix, validates structure (non-empty
   name/filepath, at least one anchor, no duplicate qualified name) and appends the entry.
5. **Output**: `True`; the entry is visible to every later guard call through
   `context.stages` (fresh property read — no staleness).

#### Checkpoint Summary

- `context.stages` shape (`Stage.filepath`, `Stage.name`): passed (platform source read).
- `context.register` signature + keyword passthrough: passed.
- Guard scope boundary: the guard relies ONLY on `register` and `stages` (the contract's
  stated surface); it never touches `tool_prefix` or registry internals: passed.

### Trace: `register_automate_statuses` / `register_fix_statuses` / `register_patch_statuses` / `register_web_patch_statuses`

#### Chain

1. **Input**: the platform invokes each subscribed hook with the per-tool
   `StatusRegistry` as `context`.
2. **Step**: the routine issues its literal guard calls in normative table order.
   Anchors reference qualified pybuggy names (`pybuggy.<line>.<predecessor>`) for
   same-run predecessors and bare names for builtins — exactly as the platform expects
   (anchors are stored verbatim; only `name` is qualified) → checkpoint: every anchor of
   every normative table names a builtin or an earlier-registered entry — **passed**
   (verified by assembling the scale with the real placement code: zero skips).
3. **Step**: each guard call either registers or skips (one warning); the routine ignores
   the return value and continues → checkpoint: no skip cancels later registrations —
   **passed** (guard returns, never raises, on a taken filepath).
4. **Output**: the registry holds the line's entries; the platform placement loop inserts
   them; the assembled scale is exactly the 25-entry list below (verified by running
   `goga.history.statuses` code in this design phase).

#### Checkpoint Summary

- Anchor resolution through the platform's own `_placement_index`: passed (simulated).
- Filepath uniqueness over the assembled 25 stages: passed (simulated — 25 distinct paths).
- Cross-line contamination (two pybuggy statuses on one artifact): impossible by
  construction — every registration passes the guard, and the guard sees earlier
  registrations of the same run through the shared per-tool registry.

### Trace: `register_hooks`

#### Chain

1. **Input**: the platform calls `register_hooks(hooks)` once per run (first hook
   checkpoint) with the subscription surface.
2. **Step**: seven `hooks.subscribe(domain, action, name, handler)` calls — four to
   `("statuses", "register_statuses", …)` under the neutral names `automate`, `fix`,
   `patch`, `web.patch`, two onboarding, one autonomy → checkpoint: hook names unique
   within the tool, each status name subscribed exactly once — **passed**; the platform
   keeps subscriptions in subscription order (`HookRegistry._subscriptions` list), which
   fixes the line registration order (automate → fix → patch → web.patch) — **passed**.
3. **Output**: the registry enumerates the subscriptions; scale assembly follows Trace 2/3.

#### Checkpoint Summary

- Seven subscriptions, all four addresses valid: passed.
- Subscription order determines the assembled scale order (asserted by the scale test):
  passed.

## Algorithm Design

### `register_unique` (guard.py)

**Responsibility**: the single funnel for every pybuggy status registration — enforce
"one artifact carries at most one status" tool-side, with a soft skip-with-warning.

**Algorithm:**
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

**Errors:**
- Taken filepath → NOT an error: one warning, return `False`, never raise, never retry,
  never cancel other registrations.
- `ValueError` from `context.register` (structural violation: empty name/filepath, no
  anchor, duplicate qualified name) → propagates: a contract bug in a line routine, not a
  runtime condition; the guard owns none of that validation.

**Edge Cases:**
- `after` and `before` both `None` — the guard passes them through unchanged; the platform
  raises (at least one anchor required). The line routines never do this (every literal
  call carries an anchor).
- Nested path (`completed/workplan.md`) — compared as a plain string against
  `Stage.filepath`; nesting needs no special handling.
- The builtin `empty` entry carries `filepath == ""` — never matches a real artifact path.

**Module skeleton (Python mapping of the contract signature; stdlib only):**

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

Docstrings follow the repo's Google style (`Args:` / `Returns:`), matching the existing
line modules; `logging.getLogger(__name__)` + structured `extra` per `conventions`.

### `register_automate_statuses` (automate.py)

**Responsibility**: register the automate remainder — the two statuses whose artifacts are
not builtins.

**Algorithm:**
```
1. register_unique(context, "automate.testcases-designed", "testcases.md",
                   after="backlog", before="prototyped")
2. register_unique(context, "automate.requirements-created", "requirements.md",
                   after="defined", before="pybuggy.automate.testcases-designed")
```

**Errors:** none of its own — the guard's skip-with-warning and the platform's structural
`ValueError` are the only failure paths.

**Edge Cases:** registration order is normative — step 2 anchors below the status
registered in step 1; reordering breaks the anchor (the platform would drop it with a
warning, which the scale test catches).

### `register_fix_statuses` (fix.py)

**Responsibility**: the single neutral fix line shared by `api.fix` and `web.fix`.

**Algorithm:**
```
1. register_unique(context, "fix.collected", "fix-collect.md", after="empty")
2. register_unique(context, "fix.analyzed", "fix-analysis.md", after="pybuggy.fix.collected")
3. register_unique(context, "fix.planned",  "fix-plan.md",     after="pybuggy.fix.analyzed")
4. register_unique(context, "fix.executed", "fix-execute.md",  after="pybuggy.fix.planned")
5. register_unique(context, "fix.reviewed", "fix-review.md",   after="pybuggy.fix.executed")
```

**Errors / Edge Cases:** as above; module docstring states the neutrality rationale (the
fix artifacts are shared by the two fix pipelines; one topic hosts one fix lifecycle at a
time).

### `register_patch_statuses` (patch.py)

**Responsibility**: the api patch line — unchanged names/anchors, now guard-routed.

**Algorithm:**
```
1. register_unique(context, "api.patch.intended", "intent.md",              after="empty")
2. register_unique(context, "api.patch.analyzed", "impact.md",              after="pybuggy.api.patch.intended")
3. register_unique(context, "api.patch.applied",  "apply.md",               after="pybuggy.api.patch.analyzed")
4. register_unique(context, "api.patch.designed", "rework.md",              after="pybuggy.api.patch.applied")
5. register_unique(context, "api.patch.planned",  "workplan.md",            after="pybuggy.api.patch.designed")
6. register_unique(context, "api.patch.done",     "completed/workplan.md",  after="pybuggy.api.patch.planned")
```

### `register_web_patch_statuses` (web_patch.py)

**Responsibility**: the web patch line.

**Algorithm:**
```
1. register_unique(context, "web.patch.planned",  "patch-plan.md",   after="empty")
2. register_unique(context, "web.patch.applied",  "patch-apply.md",  after="pybuggy.web.patch.planned")
3. register_unique(context, "web.patch.accepted", "patch-accept.md", after="pybuggy.web.patch.applied")
```

**Edge Cases:** the `commit-changes` stage writes no artifact and gets no status — the
line stops at three registrations by design.

### `register_hooks` (reg_hooks.py)

**Responsibility**: the platform subscription table — seven hooks, four addresses.

**Algorithm:**
```
1. hooks.subscribe("statuses",   "register_statuses", "automate",   register_automate_statuses)
2. hooks.subscribe("statuses",   "register_statuses", "fix",        register_fix_statuses)
3. hooks.subscribe("statuses",   "register_statuses", "patch",      register_patch_statuses)
4. hooks.subscribe("statuses",   "register_statuses", "web.patch",  register_web_patch_statuses)
5. hooks.subscribe("onboarding", "declare_session",   "declare",    declare_pybuggy_session)
6. hooks.subscribe("onboarding", "amend_config",      "amend",      amend_pybuggy_config)
7. hooks.subscribe("pipeline",   "amend_workflow",    "autonomy",   amend_workflow)
```

Steps 1–4 in this exact order (it fixes the assembled-scale block order); steps 5–7 are
the unchanged onboarding/autonomy tail. Docstring updated: "seven subscriptions";
imports drop `register_web_statuses` / `register_web_fix_statuses`.

### `statuses/__init__.py` (facade)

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

`__all__` sorted alphabetically (repo style) and carrying EXACTLY the five contract types.

### Deletions

- `goga_tool_pybuggy/statuses/web.py`, `goga_tool_pybuggy/statuses/web_fix.py` — delete
  the files and their `__pycache__` leftovers; no other production module imports them
  (verified by grep: only `reg_hooks.py` and the facade, both rewritten here).

## Cross-cutting Concerns

- **Error handling**: soft-skip on taken filepath (guard warning + `False`); structural
  violations propagate as `ValueError` from the platform (bug indicator); one hook's skip
  or failure never cancels its remaining registrations or other hooks (platform-owned for
  imports, guard-owned for collisions).
- **Logging**: single module-level `logger = logging.getLogger(__name__)` in `guard.py`;
  exactly one `WARNING` per skipped registration — message
  `"status artifact already tracked"` (stable, machine-filterable, distinct from the
  platform's `"skipping status registration"`), structured `extra` keys `status_name`
  (skipped name, unqualified as the tool defines it), `artifact_path` (the taken
  filepath), `occupied_by` (the qualified occupying entry name). Per `conventions`:
  contextual metadata, machine-readable, filterable.
- **Validation**: none added tool-side — the guard checks filepath uniqueness only and
  deliberately does not validate anchors or names (the platform owns that; the contract
  pins it as a constraint).
- **Caching**: none — registration is per-run, single build; package edits apply from the
  next run without reinstall (platform-owned).
- **Concurrency**: single-threaded hook invocation by the platform; no shared mutable
  state beyond the per-tool registry the platform owns.

## Usages Analysis

### `conventions` (.goga/usages/conventions.md)

- **What it provides**: repo-wide Python rules — relative intra-package imports, stdlib
  `logging` with structured `extra`, Python ≥ 3.10 (so `str | None` is native), Google-style
  docstrings, pydantic for data models (N/A here — no new data models).
- **Where used**: every touched module; the guard's warning follows its logging standard.
- **Why chosen**: mandatory project practice.
- **How exactly**: `from .guard import register_unique` in the line modules;
  `logging.getLogger(__name__)`; `extra={...}` warning; test doubles as plain classes
  matching `tests/statuses/conftest.py` style.

### `goga-statuses` (.goga/usages/github/goga/history/registering-hooks.md)

- **What it provides**: the registration surface contract — `hooks.subscribe("statuses",
  "register_statuses", <name>, <handler>)`, the hook's `context` (`register`, `stages`),
  qualified names, anchor semantics (at least one anchor; both = range), skip-with-warning
  failure behavior, cross-tool artifact sharing allowance.
- **Where used**: all five statuses routines; the guard reads `context.stages` and calls
  `context.register` exactly as specified.
- **Why chosen**: the platform API definition — the guard's semantics were checked against
  the actual `StatusRegistry` / `assembly` / `scale` sources, not assumptions.
- **How exactly**: keyword `context.register(name, filepath, after=after, before=before)`;
  anchors passed verbatim (qualified for same-run predecessors, bare for builtins).

### `registration` (imported from `goga_tool_pybuggy/statuses/.usages/registration.md`)

- **What it provides**: the consumer-side subscription pattern for the four line hooks and
  the guard-based wiring pattern for new lines.
- **Where used**: referenced by the root `register_hooks` annotation; consumed by the
  package registration surface (reg_hooks itself).
- **Why chosen**: tracked cross-cell documentation link (statuses → root).
- **How exactly**: the subscribe example in the file mirrors this design's seven-call
  table verbatim (verified consistent — no edits needed).
- Path: `goga_tool_pybuggy/statuses/.usages/registration.md`

### Root-side usages (`goga-hooks`, `contribution`, `goga-onboarding-hooks`)

Unchanged contract parts; not touched by this design (verified: the `register_hooks`
annotation references remain, their cells are untouched).

## `.usages/` Update

### Cell: `goga_tool_pybuggy/statuses`

- **`registration.md`** → `goga_tool_pybuggy/statuses/.usages/registration.md`
  - Status: current (rewritten by `apply-architecture` per the plan).
  - Additions needed: none — hook lineup `automate` / `fix` / `patch` / `web.patch`
    matches the design; the wiring section routes through `register_unique`; consumer
    preconditions match the guard semantics.
  - Updates needed: none.

### Cell: `goga_tool_pybuggy` (root)

- **`assembly.md`** → `goga_tool_pybuggy/.usages/assembly.md`
  - Status: current (hooks-platform section replaced by `apply-architecture`).
  - Additions/Updates needed: none — 7-row hook table, 16-entry status table, guard note,
    and the 25-entry scale statement all match this design (cross-checked pairwise
    against the normative tables).
- **`retries.md`** — untouched (different functional domain).

No new `.usages/` files: the changes stay inside the existing functional domains
(subscribing the lines; package assembly).

## Test Stack Trace

### General Setup

- `tests/statuses/conftest.py` — extend the existing `_RecorderContext` double with a
  `stages` property so guard-routed line routines work against it:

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

  Rationale: the platform qualifies names on `register`, so the double mirrors it; a
  later guard call then sees earlier calls of the same run — an intra-line filepath
  duplicate would silently skip and fail the exact-calls assertion (free regression).
  The builtin axis is deliberately absent from the double: per-line tests assert literal
  call lists; builtin-collision belongs to the real-axis scale test and the explicit
  guard tests.

- Guard unit tests use a dedicated double with pre-seeded `stages` (builtin entry or
  earlier pybuggy entry) plus the same `register` recorder.
- Scale tests import the real platform pieces (`_BUILTIN_AXIS`, `_placement_index`,
  `StatusRegistry`, `assemble_status_scale`) exactly as the current
  `test_scale_assembly.py` does.

### Source File Registry

Under test: `goga_tool_pybuggy/statuses/guard.py`, `automate.py`, `fix.py`, `patch.py`,
`web_patch.py`, `__init__.py`; `goga_tool_pybuggy/reg_hooks.py`.
Support: platform `goga.history.statuses` (read-only), `tests/statuses/conftest.py`.

### The normative 25-entry scale (assertion constant)

Derived by running the platform's own placement code over the four lines in subscription
order (ground truth reproduced in this design phase; the method was validated by
reproducing the current 35-entry scale byte-for-byte):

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

---

### Positive Tests

#### `test_register_unique_registers_when_filepath_free`

**Setup**: a `_GuardContext` double with `stages = []` and an empty `calls` recorder.

**Input**: `register_unique(context, "web.patch.planned", "patch-plan.md", after="empty")`

**Trace**:
```
register_unique(ctx, …)
  → for entry in ctx.stages:      # empty — no match
  → ctx.register("web.patch.planned", "patch-plan.md", after="empty", before=None)
    side effect: calls == [("web.patch.planned", "patch-plan.md", "empty", None)]
  → return True
```

**Assertions**:
```
result is True
context.calls == [("web.patch.planned", "patch-plan.md", "empty", None)]
```

**Sufficiency**: the guard must be a pass-through funnel when the artifact is free —
regression against a guard that over-validates or drops anchors.

#### `test_register_unique_passes_both_anchors_unchanged`

**Setup**: `_GuardContext` with `stages = []`.

**Input**: `register_unique(context, "automate.testcases-designed", "testcases.md", after="backlog", before="prototyped")`

**Trace**: no filepath match → one register call → `True`.

**Assertions**:
```
context.calls == [("automate.testcases-designed", "testcases.md", "backlog", "prototyped")]
```

**Sufficiency**: anchors flow verbatim to the platform (keyword-safe against the
platform's positional order `(name, filepath, before, after)`).

#### `test_register_automate_statuses_registers_two_statuses_in_order`

**Setup**: `recorder_context` (extended double).

**Input**: `register_automate_statuses(recorder_context)`

**Trace**:
```
register_automate_statuses(ctx)
  → register_unique(ctx, "automate.testcases-designed", "testcases.md", after="backlog", before="prototyped")
    → ctx.stages has no "testcases.md" → register recorded → True
  → register_unique(ctx, "automate.requirements-created", "requirements.md", after="defined", before="pybuggy.automate.testcases-designed")
    → ctx.stages now contains testcases entry; "requirements.md" free → register recorded → True
```

**Assertions**:
```
recorder_context.calls == [
    ("automate.testcases-designed", "testcases.md", "backlog", "prototyped"),
    ("automate.requirements-created", "requirements.md", "defined", "pybuggy.automate.testcases-designed"),
]
```

**Sufficiency**: pins the reduced remainder, the re-resolved anchors (`before
prototyped` replacing the removed `arch-prepared` chain) and the normative order —
the anchor-cascade regression the task calls out.

#### `test_register_fix_statuses_registers_five_neutral_statuses_in_order`

**Setup**: `recorder_context`.

**Input**: `register_fix_statuses(recorder_context)`

**Trace**: five guard calls; each filepath free in the double → five register calls.

**Assertions**:
```
recorder_context.calls == [
    ("fix.collected", "fix-collect.md", "empty", None),
    ("fix.analyzed", "fix-analysis.md", "pybuggy.fix.collected", None),
    ("fix.planned", "fix-plan.md", "pybuggy.fix.analyzed", None),
    ("fix.executed", "fix-execute.md", "pybuggy.fix.planned", None),
    ("fix.reviewed", "fix-review.md", "pybuggy.fix.executed", None),
]
```

**Sufficiency**: the merged neutral line — one name set serving both fix pipelines;
prevents reintroducing `api.fix.*` / `web.fix.*` duplicates on the shared artifacts.

#### `test_register_patch_statuses_registers_six_statuses_in_order`

**Setup**: `recorder_context`. **Input**: `register_patch_statuses(recorder_context)`.

**Trace**: six guard calls, each free → six register calls.

**Assertions**:
```
recorder_context.calls == [
    ("api.patch.intended", "intent.md", "empty", None),
    ("api.patch.analyzed", "impact.md", "pybuggy.api.patch.intended", None),
    ("api.patch.applied", "apply.md", "pybuggy.api.patch.analyzed", None),
    ("api.patch.designed", "rework.md", "pybuggy.api.patch.applied", None),
    ("api.patch.planned", "workplan.md", "pybuggy.api.patch.designed", None),
    ("api.patch.done", "completed/workplan.md", "pybuggy.api.patch.planned", None),
]
```

**Sufficiency**: the unchanged line must survive the rework byte-for-byte — catches
accidental renames while routing through the guard.

#### `test_register_web_patch_statuses_registers_three_statuses_in_order`

**Setup**: `recorder_context`.

**Input**: `register_web_patch_statuses(recorder_context)`

**Trace**:
```
register_web_patch_statuses(ctx)
  → register_unique(ctx, "web.patch.planned", "patch-plan.md", after="empty")      → recorded
  → register_unique(ctx, "web.patch.applied", "patch-apply.md", after="pybuggy.web.patch.planned")   → recorded
  → register_unique(ctx, "web.patch.accepted", "patch-accept.md", after="pybuggy.web.patch.applied") → recorded
```

**Assertions**:
```
recorder_context.calls == [
    ("web.patch.planned", "patch-plan.md", "empty", None),
    ("web.patch.applied", "patch-apply.md", "pybuggy.web.patch.planned", None),
    ("web.patch.accepted", "patch-accept.md", "pybuggy.web.patch.applied", None),
]
```

**Sufficiency**: the acceptance criterion "pipeline order, predecessor anchors, first
after `empty`" — also pins that the commit stage gets no status.

#### `test_register_hooks_subscribes_seven_hooks`

**Setup**: `_RecorderHooks` double (unchanged shape).

**Input**: `register_hooks(recorder)`

**Trace**:
```
register_hooks(recorder)
  → recorder.subscribe("statuses", "register_statuses", "automate", register_automate_statuses)
  → … fix, patch, web.patch …
  → recorder.subscribe("onboarding", "declare_session", "declare", declare_pybuggy_session)
  → recorder.subscribe("onboarding", "amend_config", "amend", amend_pybuggy_config)
  → recorder.subscribe("pipeline", "amend_workflow", "autonomy", amend_workflow)
```

**Assertions**:
```
recorder.calls == [
    ("statuses", "register_statuses", "automate", register_automate_statuses),
    ("statuses", "register_statuses", "fix", register_fix_statuses),
    ("statuses", "register_statuses", "patch", register_patch_statuses),
    ("statuses", "register_statuses", "web.patch", register_web_patch_statuses),
    ("onboarding", "declare_session", "declare", declare_pybuggy_session),
    ("onboarding", "amend_config", "amend", amend_pybuggy_config),
    ("pipeline", "amend_workflow", "autonomy", amend_workflow),
]
```

**Sufficiency**: the seven-subscription table with neutral names and the order that fixes
the assembled-scale block order; prevents the old eight-hook table from resurfacing.
The imports in the test file drop `register_web_statuses` / `register_web_fix_statuses`;
module docstring and class docstring say "seven".

---

### Negative Tests

#### `test_register_unique_skips_when_builtin_artifact_taken`

**Setup**: `_GuardContext` with
`stages = [_TrackedEntry("done", "completed/plan.md")]`; `caplog.set_level(logging.WARNING)`.

**Input**: `register_unique(context, "automate.done", "completed/plan.md", after="done")`

**Trace**:
```
register_unique(ctx, …)
  → scans ctx.stages → entry.filepath == "completed/plan.md" matches
  → logger.warning("status artifact already tracked",
      extra={"status_name": "automate.done", "artifact_path": "completed/plan.md", "occupied_by": "done"})
  → return False
```

**Assertions**:
```
result is False
context.calls == []
len(caplog.records) == 1
record.getMessage() == "status artifact already tracked"
record.status_name == "automate.done"
record.artifact_path == "completed/plan.md"
record.occupied_by == "done"
```

**Sufficiency**: the builtin collision rule — a pybuggy status never lands on an artifact
a builtin already marks; exactly one structured warning per skip.

#### `test_register_unique_skips_when_earlier_pybuggy_entry_taken`

**Setup**: `_GuardContext` with
`stages = [_TrackedEntry("pybuggy.fix.collected", "fix-collect.md")]`.

**Input**: `register_unique(context, "web.fix.collected", "fix-collect.md", after="empty")`

**Trace**: scan matches the pybuggy entry → warning with `occupied_by ==
"pybuggy.fix.collected"` → `False`, no register call.

**Assertions**:
```
result is False
context.calls == []
record.occupied_by == "pybuggy.fix.collected"
```

**Sufficiency**: the cross-pipeline neutrality rule at unit level — the second line
hitting a shared artifact skips instead of duplicating (the exact defect this topic
fixes).

#### `test_register_unique_does_not_cancel_remaining_registrations`

**Setup**: `_GuardContext` with `stages = [_TrackedEntry("pybuggy.fix.planned",
"fix-plan.md")]` (a builtin axis is unnecessary — the guard scans whatever `stages`
holds).

**Input**: `register_fix_statuses(context)` (the real line routine)

**Trace**:
```
register_fix_statuses(ctx)
  → collected: "fix-collect.md" free      → registered
  → analyzed:  "fix-analysis.md" free     → registered
  → planned:   "fix-plan.md" TAKEN        → warning, skipped
  → executed:  "fix-execute.md" free      → registered  (no cancel)
  → reviewed:  "fix-review.md" free       → registered  (no cancel)
```

**Assertions**:
```
context.calls == [
    ("fix.collected", "fix-collect.md", "empty", None),
    ("fix.analyzed", "fix-analysis.md", "pybuggy.fix.collected", None),
    ("fix.executed", "fix-execute.md", "pybuggy.fix.planned", None),
    ("fix.reviewed", "fix-review.md", "pybuggy.fix.executed", None),
]
exactly one warning record, record.status_name == "fix.planned"
```

**Sufficiency**: the "no-cancel-on-skip" acceptance criterion through a real line — one
taken artifact must not abort the hook.

---

### Edge Case Tests

#### `test_register_unique_passes_structural_violation_through` (guard boundary)

**Setup**: a `_GuardContext` double with `stages = []` whose `register` mimics the
platform's structural validation: it records the call, but when both anchors are `None`
it raises `ValueError("status entry 'pybuggy.<name>': at least one anchor is required")`
exactly as `StatusRegistry.register` does; `caplog.set_level(logging.WARNING)`.

**Input**: `register_unique(context, "my.status", "my.md", after=None, before=None)`.

**Trace**: the guard scans `context.stages` → empty, no filepath match → calls
`context.register("my.status", "my.md", after=None, before=None)` → the double raises
`ValueError` → the guard neither intercepts nor converts it: no warning, no `False`.

**Assertions**:
```
with pytest.raises(ValueError): register_unique(context, "my.status", "my.md")
context.calls == []
caplog.records == []
```

**Sufficiency**: pins the contract boundary "the guard does not validate anchors or
names — the platform keeps owning that": a future guard that starts validating anchors
itself (turning the platform's `ValueError` into a silent skip) changes the failure
class and fails this test.

#### `test_four_lines_place_completely_in_normative_order` (scale assembly)

**Setup**: real `StatusRegistry(builtin_stages=list(_BUILTIN_AXIS), tool_prefix="pybuggy")`;
imports only the four line routines from the facade.

**Input**: the four line routines called in subscription order
(automate → fix → patch → web.patch), then the platform placement loop from the current
test.

**Trace**: every guard call finds a free filepath (16 distinct, disjoint from the 8
builtin artifacts) → 16 accepted entries → `_placement_index` inserts each without
raising.

**Assertions**:
```
[stage.name for stage in stages] == _EXPECTED_SCALE   # the 25-entry list above
```

**Sufficiency**: catches the anchor-cascade defect class (an anchor naming a removed
status raises here instead of silently skipping on every run) and any anchor-range
inversion; the exact order also pins the subscription-order dependence.

#### `test_assembled_scale_filepath_uniqueness`

**Setup**: as above, after all four lines.

**Input**: `registry.stages` (builtins + accepted entries).

**Trace**: collect `[stage.filepath for stage in registry.stages]`.

**Assertions**:
```
len(filepaths) == 25
len(set(filepaths)) == 25          # no filepath maps to two statuses
```

**Sufficiency**: the one-status-per-artifact invariant stated directly over the scale —
the core acceptance assertion of the topic.

#### `test_maximal_present_outcomes` (acceptance table)

**Setup**: the assembled `StatusScale` from the placement loop (as above).

**Input** / **Assertions** (verified against the platform's real `maximal_present`):
```
scale.maximal_present(["fix-analysis.md"])  == ["pybuggy.fix.analyzed"]
scale.maximal_present(["completed/plan.md"]) == ["done"]
scale.maximal_present(["plan.md"])            == ["planned"]
scale.maximal_present(["requirements.md"])    == ["pybuggy.automate.requirements-created"]
scale.maximal_present(["patch-accept.md"])    == ["pybuggy.web.patch.accepted"]
scale.maximal_present(["fix-collect.md", "fix-analysis.md", "fix-plan.md", "fix-execute.md", "fix-review.md"]) == ["pybuggy.fix.reviewed"]
scale.maximal_present([]) == ["empty"]
```

**Trace**: `maximal_present` marks stages whose filepath is present, drops any strictly
below another marked one (transitive closure over the builtin axis chain + anchor edges),
returns survivors in scale order.

**Sufficiency**: the user-visible behavior change — no artifact ever yields two pybuggy
statuses; builtin artifacts read as builtins only; the shared artifacts read as one
neutral status each.

#### `test_public_assembly_registers_all_pybuggy_statuses_without_warnings`

**Setup**: `caplog.set_level(logging.WARNING)`; `_PYBUGGY_INSTALLED` skipif guard kept
(environment-dependent enumeration).

**Input**: `assemble_status_scale()` (the real platform path).

**Trace**: the platform enumerates installed tool packages, imports the facade, runs
`register_hooks`, invokes the seven hooks, resolves every anchor.

**Assertions**:
```
names = [stage.name for stage in scale.stages]
all(sixteen qualified pybuggy names) in names          # 2 automate + 5 fix + 6 api patch + 3 web patch
not [r for r in caplog.records if r.getMessage() == "skipping status registration"]
```

**Sufficiency**: end-to-end — the subscription table, the facade `__all__`, and every
anchor resolve through the platform's own code with zero skips.

#### Contract tests (per routine, existing pattern kept)

`test_<routine>_importable_from_facade` and `test_<routine>_signature_matches_contract`
for all five facade types: `register_unique` carries parameters
`context: object, name: str, filepath: str, after: str | None, before: str | None` with
return `bool`; the four line routines carry exactly `(context: object)` returning `None`.
`test_register_hooks_facade_and_signature` stays (annotations `{"hooks": object,
"return": None}`).

#### Deleted test files

`tests/statuses/test_web.py`, `tests/statuses/test_web_fix.py` — deleted together with
their subject routines; their coverage (four/five call tables) is superseded by the
neutral-line tests above and the scale test. No new file replaces them by name.

---

## Additional Instructions for the Implementation Agent

Implementation order (leaf → root, then alignment, then tests):

1. `goga_tool_pybuggy/statuses/guard.py` (new), then rewrite `automate.py`, `fix.py`,
   `patch.py`, add `web_patch.py`, delete `web.py` / `web_fix.py`, rewrite the facade
   `__init__.py` (`__all__` = exactly the five contract types, alphabetical).
2. Rewrite `goga_tool_pybuggy/reg_hooks.py` (seven subscriptions, neutral names,
   reduced imports, "seven" in the docstring).
3. Docs sweep (keep table column style and heading levels of each file):
   - `docs/pipelines/api-automate.md` — the Topic status table reduces to two rows
     (`requirements.md` → `pybuggy.automate.requirements-created`, `testcases.md` →
     `pybuggy.automate.testcases-designed`); replace the "one pybuggy status per
     artifact" sentence with the one-status-per-artifact rules: the other chain
     artifacts (`arch.md`, `design.md`, `plan.md`, `completed/plan.md`) carry builtin
     statuses only; every registration routes through the shared guard.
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
     `patch-accept.md`, chained after the builtin `empty`, read via
     `goga history status`; keep the "no autonomous window" clause (it stays true).
   - `goga_tool_pybuggy/skills/pybuggy/SKILL.md` — the web fix flow sentence: artifacts
     are tracked by the `pybuggy.fix.*` status line (the same neutral line as the api fix
     flow — one topic hosts one fix lifecycle at a time).
4. Tests per the Test Stack Trace: extend `conftest.py`, rewrite
   `test_automate.py`/`test_fix.py`/`test_patch.py`, add `test_guard.py` /
   `test_web_patch.py`, delete `test_web.py`/`test_web_fix.py`, rewrite
   `test_scale_assembly.py` (25-entry constant above), update `tests/test_reg_hooks.py`
   (seven entries, reduced imports, "seven" wording).
5. Verify: full suite green; `ruff` clean; `goga lint` 0 errors; `goga drift` empty for
   these cells (contract and code reconciled); grep-clean outside `.goga/history/**` for
   `pybuggy.web.automate.`, `pybuggy.web.fix.`, `pybuggy.api.fix.`, and the removed
   automate names under their old prefix —
   `pybuggy.api.automate.(done|coding-planned|code-designed|arch-prepared|requirements-created)`
   (grouped: the surviving `pybuggy.automate.requirements-created` must NOT match).
6. Constraints: platform code (`goga.history.statuses`) stays read-only; artifact
   filenames stay as-is; no changes to pipeline/skill logic beyond the status references.
