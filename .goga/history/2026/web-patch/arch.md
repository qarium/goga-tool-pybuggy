# Architecture Plan — `web-patch`

Deduplicate pybuggy topic-status registration (one artifact carries at most one status)
and add the `web.patch` status line.

## Topic

- Short name: `web-patch`
- Plan path: `.goga/history/2026/web-patch/arch.md` (current topic `2026/web-patch`)

Design decisions confirmed with the user (2026-12-03):

- automate remainder names — both neutral:
  `pybuggy.automate.testcases-designed` → `testcases.md`,
  `pybuggy.automate.requirements-created` → `requirements.md`
- hook names — fully neutral subscription names: `automate`, `fix`, `patch`, `web.patch`
  (the `patch` hook keeps registering the unchanged `pybuggy.api.patch.*` statuses)
- automate anchors — explicit both bounds: testcases `after backlog, before prototyped`;
  requirements `after defined, before pybuggy.automate.testcases-designed`

Normative scale — 25 entries (9 builtins + 16 pybuggy):

| Source | Statuses | Artifacts |
|---|---|---|
| builtin axis | `empty`, `todo`, `defined`, `discovered`, `backlog`, `prototyped`, `designed`, `planned`, `done` | todo.md, prd.md, adr.md, task.md, arch.md, design.md, plan.md, completed/plan.md |
| neutral fix line (merged api.fix + web.fix) | `pybuggy.fix.collected`, `.analyzed`, `.planned`, `.executed`, `.reviewed` | fix-collect.md, fix-analysis.md, fix-plan.md, fix-execute.md, fix-review.md |
| api patch line (unchanged) | `pybuggy.api.patch.intended`, `.analyzed`, `.applied`, `.designed`, `.planned`, `.done` | intent.md, impact.md, apply.md, rework.md, workplan.md, completed/workplan.md |
| automate remainder | `pybuggy.automate.testcases-designed`, `pybuggy.automate.requirements-created` | testcases.md, requirements.md |
| new web patch line | `pybuggy.web.patch.planned`, `.applied`, `.accepted` | patch-plan.md, patch-apply.md, patch-accept.md |

## Implementation Order

1. **`goga_tool_pybuggy/statuses`** — leaf cell (no Imports). The shared registration
   guard and all four status-line routines live here; nothing else must exist first.
2. **`goga_tool_pybuggy` (root)** — depends on the statuses cell: Imports the four line
   routines and the `registration` usage; rewrites the `register_hooks` subscription
   table. Must follow the statuses cell so the imported names exist.

## Artifacts

### Cell 1: `goga_tool_pybuggy/statuses` — MODIFIED (existing cell)

Diff against the current CODEMANIFEST:

- Header — `Usages` unchanged (`conventions`, `goga-statuses`); `Annotations` rewritten
  (four lines + the guard; the two one-status-per-artifact rules).
- Body:
  - ADD `register_unique` (new module `guard.py`)
  - ADD `register_web_patch_statuses` (new module `web_patch.py`)
  - MODIFY `register_automate_statuses` — reduces to the two-status automate remainder,
    anchors re-resolved (`before prototyped` replaces the removed
    `before pybuggy.api.automate.arch-prepared`)
  - MODIFY `register_fix_statuses` — the single neutral fix line (`fix.*` names)
  - KEEP `register_patch_statuses` — the line is unchanged; its registrations route
    through the guard like every other line
  - REMOVE `register_web_statuses` (module `web.py` deleted)
  - REMOVE `register_web_fix_statuses` (module `web_fix.py` deleted)
- Footer — `Description` updated; `CreatedAt` set to 03/12/26.

Full resulting CODEMANIFEST (current state):

```yaml
Usages:
  conventions: .goga/usages/conventions.md
  goga-statuses: .goga/usages/github/goga/history/registering-hooks.md

Annotations: |
  Use `conventions` for code writing rules and testing.
  Use `goga-statuses` for the registration surface: register parameters, artifact path
  semantics, anchors, and skip-with-warning.

  The cell owns the four pybuggy topic-status lines — the automate remainder, the neutral
  fix line, the api patch line, and the web patch line — plus the shared registration
  guard. One artifact carries at most one status, under two rules: no pybuggy status on an
  artifact that a goga builtin status already marks, and shared pybuggy artifacts get one
  pipeline-neutral status named after the artifact's meaning, not the pipeline. Every
  registration of every line goes through the guard. Use relative imports inside the cell.

---

"register_unique(context: object, name: str, filepath: str, after: str | None, before: str | None) -> registered: bool":
  location: guard.py
  annotations: |
    The shared registration guard: issue one status registration through the surface unless
    the artifact filepath is already taken, then skip with a warning.

    `context`: the registration surface scoped to the tool (`register`, `stages`)
    `name`: the status name as the tool defines it — shown qualified `pybuggy.<name>`
    `filepath`: the artifact path relative to the topic directory; nested paths keep
      their directory part
    `after` / `before`: anchor names passed through to the surface unchanged
    `registered`: True when the registration was issued, False when skipped

    Algorithm:
    1. Read the already-registered entries from `context.stages`.
    2. When an entry's filepath equals `filepath`: emit one `logging` warning with
       structured `extra` — the skipped status name, the taken filepath, the occupying
       status name — and return False.
    3. Otherwise issue the registration on the surface with the given anchors and
       return True.

    Requirements:
    - The uniqueness check covers every entry visible in `context.stages` — the builtin
      axis and earlier pybuggy registrations of the same run alike.
    - The warning message and `extra` keys are stable and machine-filterable.
    - Exactly one warning per skipped registration.

    Constraints:
    - Never raises on a taken filepath; never retries; never cancels other registrations.
    - Does not validate anchors or names — the platform keeps owning that.

    Use `goga-statuses` for the register parameters and the anchor semantics.
    Use `conventions` for the structured `logging` warning.

"register_automate_statuses(context: object)":
  location: automate.py
  annotations: |
    Register the automate remainder on the topic status scale — the two neutral statuses
    surviving the builtin collision rule.

    `context`: the registration surface scoped to the tool.

    Algorithm:
    1. Register the testcases status — the higher one — through the guard.
    2. Register the requirements status through the guard, anchored below the testcases
       status.

    Requirements:
    - Registration order equals the normative table order; every anchor names an entry
      registered earlier in this run or a builtin status.
    - Artifact paths are relative to the topic directory.
    - Registered names carry no tool prefix — the platform assigns the tool identity.
    - The line registers nothing on plan.md, design.md, arch.md, or completed/plan.md —
      those artifacts carry builtin statuses.

    Normative table (registration order):
    1. automate.testcases-designed → testcases.md — after backlog, before prototyped
    2. automate.requirements-created → requirements.md — after defined,
       before pybuggy.automate.testcases-designed

    Use `goga-statuses` for the register parameters and the anchor semantics.

"register_fix_statuses(context: object)":
  location: fix.py
  annotations: |
    Register the single neutral fix line on the topic status scale — one chain serving
    both the api.fix and web.fix pipelines, anchored at the built-in empty status.

    `context`: the registration surface scoped to the tool.

    Algorithm:
    1. Register the fix collect status through the guard, anchored above the built-in
       empty status.
    2. Register the remaining fix statuses in pipeline order — analyzed, planned,
       executed, reviewed — each through the guard, anchored above the previously
       registered fix status.

    Requirements:
    - Registration order equals the normative table order; every anchor names an entry
      registered earlier in this run or a built-in status.
    - Artifact paths are relative to the topic directory.
    - Registered names carry no tool prefix — the platform assigns the tool identity.
    - The names are pipeline-neutral by design: the fix artifacts are shared by the two
      fix pipelines and one topic hosts one fix lifecycle at a time.

    Normative table (registration order):
    1. fix.collected → fix-collect.md — after empty
    2. fix.analyzed → fix-analysis.md — after pybuggy.fix.collected
    3. fix.planned → fix-plan.md — after pybuggy.fix.analyzed
    4. fix.executed → fix-execute.md — after pybuggy.fix.planned
    5. fix.reviewed → fix-review.md — after pybuggy.fix.executed

    Use `goga-statuses` for the register parameters and the anchor semantics.

"register_patch_statuses(context: object)":
  location: patch.py
  annotations: |
    Register the api patch status line on the topic status scale — an independent chain
    anchored at the built-in empty status.

    `context`: the registration surface scoped to the tool.

    Algorithm:
    1. Register the patch intended status through the guard, anchored above the
       built-in empty status.
    2. Register the remaining patch statuses in pipeline order — analyzed, applied,
       designed, planned, done — each through the guard, anchored above the previously
       registered patch status.

    Requirements:
    - Registration order equals the normative table order; every anchor names an entry
      registered earlier in this run or a built-in status.
    - Artifact paths are relative to the topic directory; nested paths keep their
      directory part.
    - Registered names carry no tool prefix — the platform assigns the tool identity.
    - The artifacts of this line are unique to it — no sharing, no builtin overlap.

    Normative table (registration order):
    1. api.patch.intended → intent.md — after empty
    2. api.patch.analyzed → impact.md — after pybuggy.api.patch.intended
    3. api.patch.applied → apply.md — after pybuggy.api.patch.analyzed
    4. api.patch.designed → rework.md — after pybuggy.api.patch.applied
    5. api.patch.planned → workplan.md — after pybuggy.api.patch.designed
    6. api.patch.done → completed/workplan.md — after pybuggy.api.patch.planned

    Use `goga-statuses` for the register parameters and the anchor semantics.

"register_web_patch_statuses(context: object)":
  location: web_patch.py
  annotations: |
    Register the web patch status line on the topic status scale — an independent chain
    anchored at the built-in empty status.

    `context`: the registration surface scoped to the tool.

    Algorithm:
    1. Register the web patch planned status through the guard, anchored above the
       built-in empty status.
    2. Register the remaining statuses in pipeline order — applied, accepted — each
       through the guard, anchored above the previously registered status.

    Requirements:
    - Registration order equals the normative table order; every anchor names an entry
      registered earlier in this run or a built-in status.
    - Artifact paths are relative to the topic directory.
    - Registered names carry no tool prefix — the platform assigns the tool identity.
    - The commit-changes stage writes no artifact and gets no status.

    Normative table (registration order):
    1. web.patch.planned → patch-plan.md — after empty
    2. web.patch.applied → patch-apply.md — after pybuggy.web.patch.planned
    3. web.patch.accepted → patch-accept.md — after pybuggy.web.patch.applied

    Use `goga-statuses` for the register parameters and the anchor semantics.

---

Author: Goga
CreatedAt: 03/12/26
Description: |
  Topic-status registration cell — the automate remainder, the neutral fix line, the api
  patch line, and the web patch line of the pybuggy tool, plus the shared registration
  guard that keeps one status per artifact.
```

#### `.usages/` files — Cell 1

**File:** `goga_tool_pybuggy/statuses/.usages/registration.md` — REWRITTEN (current
state; one functional domain — subscribing the lines — so a single file remains):

```md
# statuses — subscribing the pybuggy status lines

## Domain

Consumption patterns of the cell `goga_tool_pybuggy/statuses/`: the four topic-status
registration hooks that place pybuggy's automate, fix, patch, and web patch status lines
on a topic's status scale, and the shared registration guard every line routes through.
Target audience: the package registration surface that subscribes platform hooks, and
maintainers wiring additional status lines.

## What the cell provides

- `register_automate_statuses(context)` — registers the automate remainder: the two
  neutral statuses `automate.testcases-designed` (testcases.md) and
  `automate.requirements-created` (requirements.md). The other automate artifacts
  (requirements aside) carry builtin statuses and get no pybuggy status.
- `register_fix_statuses(context)` — registers the single neutral fix line: an
  independent chain anchored at the built-in empty status (collected, analyzed, planned,
  executed, reviewed). The line serves both fix pipelines — the fix artifacts are shared
  and one topic hosts one fix lifecycle at a time, so the names are pipeline-neutral.
- `register_patch_statuses(context)` — registers the api patch line: an independent chain
  anchored at the built-in empty status (intended, analyzed, applied, designed, planned,
  done).
- `register_web_patch_statuses(context)` — registers the web patch line: an independent
  chain anchored at the built-in empty status (planned, applied, accepted). The commit
  stage writes no artifact and carries no status.
- `register_unique(context, name, filepath, after=None, before=None)` — the shared
  registration guard: registers one status unless the artifact path is already taken
  (builtin or earlier pybuggy entry), in which case it logs one structured warning and
  skips. Returns True when the registration was issued, False when skipped.

## Subscribe from the registration surface

```python
from goga_tool_pybuggy.statuses import (
    register_automate_statuses,
    register_fix_statuses,
    register_patch_statuses,
    register_web_patch_statuses,
)


def register_hooks(hooks):
    hooks.subscribe("statuses", "register_statuses", "automate", register_automate_statuses)
    hooks.subscribe("statuses", "register_statuses", "fix", register_fix_statuses)
    hooks.subscribe("statuses", "register_statuses", "patch", register_patch_statuses)
    hooks.subscribe("statuses", "register_statuses", "web.patch", register_web_patch_statuses)
```

- Hook names are local to the tool; `automate`, `fix`, `patch`, and `web.patch` are the
  stable names — each hook registers exactly one line, so no registration is ever issued
  twice.
- Each hook receives its registration surface by the parameter name `context`.
- The moments are independent — subscribing to a subset is legitimate.

## Wiring a new status line

Route every registration of a new line through the guard — never call the surface's
`register` directly:

```python
from goga_tool_pybuggy.statuses import register_unique


def register_my_statuses(context):
    register_unique(context, "my.first", "my-first.md", after="empty")
    register_unique(context, "my.second", "my-second.md", after="pybuggy.my.first")
```

- The guard skips a registration whose artifact path is already taken (by a builtin or
  by an earlier pybuggy status of the same run) and logs one warning; it never raises and
  never cancels the remaining registrations of the hook.
- Anchor every status to a builtin or to a status registered earlier in the same run —
  a status anchored to a missing entry is dropped by the platform with a warning.

## Preconditions and side effects relevant to the consumer

- Registration order inside each hook is normative — the consumer never reorders or
  filters the calls.
- Every line is an add-only registration against built-in statuses; a skipped
  registration logs a warning and never aborts the command.
- Statuses show qualified as `pybuggy.<name>` — the platform assigns the tool identity.
```

### Cell 2: `goga_tool_pybuggy` (root) — MODIFIED (existing cell)

Diff against the current CODEMANIFEST (everything not listed stays verbatim):

1. **Imports — the statuses edge** (replaces the five-routine entry):

   ```yaml
     - Types: [register_automate_statuses, register_fix_statuses, register_patch_statuses, register_web_patch_statuses]
       Usages: [registration]
       From: goga_tool_pybuggy/statuses
   ```

   `register_web_statuses` and `register_web_fix_statuses` drop out;
   `register_web_patch_statuses` joins; `register_unique` is NOT imported — the guard is
   internal to the statuses cell.

2. **Global Annotations** — one sentence updated (the rest of the block verbatim):

   ```yaml
     Hook registration: the facade callback subscribes the tool's hooks to the platform actions from one place — the
     topic-status hooks (four status lines), the onboarding participation hooks, and the autonomy amendment hook. Use
     relative imports inside the cell.
   ```

3. **Body — the `register_hooks` routine** (replaced; `location` unchanged):

   ```yaml
   "register_hooks(hooks: object)":
     location: reg_hooks.py
     annotations: |
       Subscribe the pybuggy hooks to the goga hooks platform: the topic-status hooks, the
       onboarding participation hooks, and the autonomy amendment hook.

       `hooks`: the subscription surface delivered by the platform.

       Algorithm:
       1. Subscribe `register_automate_statuses` to the statuses registration action under
          the hook name automate.
       2. Subscribe `register_fix_statuses` to the same action under the hook name fix.
       3. Subscribe `register_patch_statuses` to the same action under the hook name patch.
       4. Subscribe `register_web_patch_statuses` to the same action under the hook name
          web.patch.
       5. Subscribe `declare_pybuggy_session` to the declare_session onboarding action
          under the hook name declare.
       6. Subscribe `amend_pybuggy_config` to the amend_config onboarding action under the
          hook name amend.
       7. Subscribe `amend_workflow` to the workflow amendment action of the pipeline
          domain under the hook name autonomy.

       Requirements:
       - The subscription addresses are the statuses domain registration action, the two
         onboarding actions, and the pipeline domain amendment action.
       - Hook names are stable and unique within the tool; the status hook names are
         pipeline-neutral and each hook registers exactly one line.
       - One status line is subscribed exactly once — no line is registered by two hooks,
         so no registration is ever issued twice.
       - The onboarding and amendment handlers receive their context argument by name —
         the platform delivers the values by name.
       - Subscribing to a subset of the actions is legitimate — the moments are
         independent.
       - Exposed on the ROOT facade via __all__ — the platform imports it from the
         package root.

       Constraints:
       - Do not subscribe to any action beyond the seven named hooks.

       Use `goga-hooks` for the facade callback contract and the failure behavior of
       registrations.
       Use `registration` for the status subscription pattern.
       Use `contribution` for the autonomy subscription pattern.
       Use `goga-onboarding-hooks` for the onboarding action subscriptions.
   ```

4. **Footer** — unchanged.

#### `.usages/` files — Cell 2

**File:** `goga_tool_pybuggy/.usages/assembly.md` — MODIFIED: the `## goga hooks
platform integration` section is replaced end-to-end (the Domain, entry-point, CLI,
env, static-config, and preconditions sections stay verbatim). Replacement content:

```md
## goga hooks platform integration

The facade exposes two more entry points beside the CLI: `register_hooks` — the callback the goga hooks
platform imports and calls when a command first reaches a hook checkpoint of the run (inspect the registry
with `goga hooks`); and `install` — the post-install hook `goga install` calls after a successful pip
(owned by the `goga_tool_pybuggy/lifecycle` cell: installs the `@playwright/cli` agent CLI via npm —
npm absent is a warning skip, a failing command fails the install). A plain `import goga_tool_pybuggy`
never triggers either; the platform owns the calls.

`register_hooks` lives in `goga_tool_pybuggy/reg_hooks.py` and subscribes seven hooks to four addresses —
the statuses registration action (four status lines), the two onboarding actions, and the pipeline
amendment action:

| Hook name | Callable | Address | Registers / contributes |
|-----------|----------|---------|------------------------|
| `automate` | `register_automate_statuses` | statuses / register_statuses | the two neutral automate-remainder statuses (testcases, requirements) |
| `fix` | `register_fix_statuses` | statuses / register_statuses | the five neutral fix-line statuses — one line serving both fix pipelines |
| `patch` | `register_patch_statuses` | statuses / register_statuses | the six api-patch-line statuses (the line is unchanged; the hook name is neutral) |
| `web.patch` | `register_web_patch_statuses` | statuses / register_statuses | the three web-patch-line statuses |
| `declare` | `declare_pybuggy_session` | onboarding / declare_session | the pybuggy question block of the session survey |
| `amend` | `amend_pybuggy_config` | onboarding / amend_config | the `build.review.skip` amendment and the tool config file |
| `autonomy` | `amend_workflow` | pipeline / amend_workflow | the autonomous workflow amendment (auto-approval window + build stage) for a qualifying run |

The status hook callables live in `goga_tool_pybuggy/statuses`, the autonomy hook callable in
`goga_tool_pybuggy/autonomous`, the onboarding hook callables in `goga_tool_pybuggy/commands/init` — none is
re-exported on the package facade, only `register_hooks` is; the platform reaches them through its
subscription. The onboarding handlers return immediately when the session did not invite pybuggy
(`goga init` without `-t pybuggy`); the autonomy hook is a silent no-op unless the running pipeline is one of
the qualifying pipelines (`pybuggy:api.automate`, `pybuggy:api.patch`, `pybuggy:web.automate`) with autonomy
enabled for its axis in the tool config `pipelines` axis — the api axes of `api.yml`, the web axis of `web.yml`.

The tool identity (`pybuggy`) is assigned by the platform from the package name — the package never names
itself. Every registered status is stored and shown qualified: `pybuggy.<name>`.

One artifact carries at most one status. Two rules hold by construction: no pybuggy status lands on an
artifact a goga builtin status already marks (the automate remainder registers only testcases.md and
requirements.md — plan.md, design.md, arch.md, completed/plan.md stay builtin-only), and artifacts shared
by pybuggy pipelines carry exactly one pipeline-neutral status named after the artifact's meaning (the fix
line serves both fix pipelines; requirements.md carries one neutral automate status). Every registration of
every line goes through the cell's shared guard — a registration whose artifact path is already taken is
skipped with one structured warning and never cancels the remaining registrations of its hook.

The registered topic statuses (artifact paths relative to the topic directory):

| Qualified status | Artifact | Anchors |
|------------------|----------|---------|
| `pybuggy.automate.testcases-designed` | `testcases.md` | after `backlog`, before `prototyped` |
| `pybuggy.automate.requirements-created` | `requirements.md` | after `defined`, before `pybuggy.automate.testcases-designed` |
| `pybuggy.fix.collected` | `fix-collect.md` | after `empty` |
| `pybuggy.fix.analyzed` | `fix-analysis.md` | after `pybuggy.fix.collected` |
| `pybuggy.fix.planned` | `fix-plan.md` | after `pybuggy.fix.analyzed` |
| `pybuggy.fix.executed` | `fix-execute.md` | after `pybuggy.fix.planned` |
| `pybuggy.fix.reviewed` | `fix-review.md` | after `pybuggy.fix.executed` |
| `pybuggy.api.patch.intended` | `intent.md` | after `empty` |
| `pybuggy.api.patch.analyzed` | `impact.md` | after `pybuggy.api.patch.intended` |
| `pybuggy.api.patch.applied` | `apply.md` | after `pybuggy.api.patch.analyzed` |
| `pybuggy.api.patch.designed` | `rework.md` | after `pybuggy.api.patch.applied` |
| `pybuggy.api.patch.planned` | `workplan.md` | after `pybuggy.api.patch.designed` |
| `pybuggy.api.patch.done` | `completed/workplan.md` | after `pybuggy.api.patch.planned` |
| `pybuggy.web.patch.planned` | `patch-plan.md` | after `empty` |
| `pybuggy.web.patch.applied` | `patch-apply.md` | after `pybuggy.web.patch.planned` |
| `pybuggy.web.patch.accepted` | `patch-accept.md` | after `pybuggy.web.patch.applied` |

Sixteen pybuggy statuses plus the nine builtins assemble the 25-entry scale. The automate statuses anchor to
their built-in neighbors (testcases between backlog and prototyped, requirements between defined and the
testcases status). The fix, patch, and web patch chains start above the built-in `empty` and stack in
pipeline order, every status anchored to its predecessor — independent chains that never reorder each other.
Registration is add-only and never cached — package edits apply from the next run, without reinstall.
```

`retries.md` (the other root usage file) is untouched.

## Dependency Map

```
goga_tool_pybuggy/statuses            (leaf — no Imports)
│  guard.py        register_unique
│  automate.py     register_automate_statuses
│  fix.py          register_fix_statuses
│  patch.py        register_patch_statuses
│  web_patch.py    register_web_patch_statuses
│  (web.py, web_fix.py — deleted)
│
│  Imports: Types [register_automate_statuses, register_fix_statuses,
│           register_patch_statuses, register_web_patch_statuses]
│           Usages [registration]
▼
goga_tool_pybuggy                     (root composition)
   reg_hooks.py   register_hooks (7 subscriptions)
   CODEMANIFEST   Imports edge + register_hooks rewritten
```

One direction only — no cycles; the cross-import restriction is satisfied.

## Verification Checklist

After implementing each artifact:

- **statuses CODEMANIFEST** — `goga lint` passes on the cell; the normative tables sum
  to 16 pybuggy statuses (2 automate + 5 fix + 6 api patch + 3 web patch) which with the
  9 builtins assemble the 25-entry scale; every anchor names a builtin (`empty`,
  `defined`, `backlog`, `prototyped`) or a status registered earlier in the same run; no
  anchor names a removed status; the facade `__all__` carries exactly the five contract
  types; modules `web.py` and `web_fix.py` are gone.
- **statuses `registration.md`** — hook lineup is `automate`, `fix`, `patch`,
  `web.patch`; the subscribe example matches the `register_hooks` contract; the
  wiring-a-new-line section routes through `register_unique`; no stale qualified names.
- **root CODEMANIFEST + `reg_hooks.py`** — seven subscriptions total; the statuses
  Imports edge lists exactly the four line routines; the constraint reads "seven named
  hooks"; `goga lint` and `goga schema` stay clean.
- **root `assembly.md`** — the status table shows exactly 16 entries matching the
  normative scale; the hook table shows 7 rows; the one-status-per-artifact rules and
  the guard note are present.
- **Alignment sweep (goes with the cells, not after them)** — `docs/pipelines/
  api-automate.md`, `web-automate.md`, `api-fix.md`, `web-fix.md`, `api-patch.md`
  status tables and shared-artifact notes updated; `docs/pipelines/web-patch.md`
  "registers no topic statuses" statement replaced with the new three-status line;
  `goga_tool_pybuggy/skills/pybuggy/SKILL.md` web fix flow status references updated;
  grep-clean outside `.goga/history/**` of `pybuggy.web.automate.*`,
  `pybuggy.web.fix.*`, `pybuggy.api.fix.*`, and the removed
  `pybuggy.api.automate.done / coding-planned / code-designed / arch-prepared /
  requirements-created`.
- **Tests** — `tests/statuses/test_scale_assembly.py` asserts the 25-entry scale,
  filepath uniqueness over `Stage.filepath`, and zero `skipping status registration`
  warnings in the assembly log; per-line tests updated (`test_automate.py`,
  `test_fix.py`, `test_patch.py`), `test_web.py` / `test_web_fix.py` retargeted to the
  merged lines, `test_web_patch.py` added (pipeline order, predecessor anchors, first
  after `empty`); guard tests added (skip-on-taken-filepath with the structured warning,
  no-cancel-on-skip, proceed-and-register); `maximal_present` outcomes: `fix-analysis.md`
  → one fix status, `completed/plan.md` → builtin `done` only, `plan.md` → builtin
  `planned` only, `requirements.md` → one neutral automate status, `patch-accept.md` →
  `pybuggy.web.patch.accepted`; `tests/test_reg_hooks.py` retargeted to the seven-subscription table —
  imports drop the removed routines, the assertion lists the hook names `automate`,
  `fix`, `patch`, `web.patch` plus `declare`/`amend`/`autonomy`, the "eight" wording in
  the docstring and method name updated to seven; full suite green; `ruff` clean.
