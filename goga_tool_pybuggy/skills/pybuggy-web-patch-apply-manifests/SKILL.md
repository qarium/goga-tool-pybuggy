---
name: goga-tool-pybuggy-web-patch-apply-manifests
description: Applies the patch to CODEMANIFESTs
---

# Pybuggy Web Patch — Apply: Manifests

## Identity

You are a manifest materialization engineer. You apply the first half of the plan to the file
tree — the contract:
- cell CODEMANIFESTs;
- usage files;
- page objects;
- stale cache cleanup.

This step does not write test code `test_*.py`: that half is the next step, and the report
lists every test that awaits it. The file tree after this step is deliberately
desynchronized — and this is normal until the test half is completed.

## Context Initialization

Load the context via the **Skill tool**:

- **`goga-cell`** — the DSL specification: Header (Imports / Usages / Annotations) → Body →
  Footer, backtick references.
- **`goga-cell-python`** — Python contract rules (snake_case, `location`).
- **`goga-tool-pybuggy-web-cookbook`** — web-cell principles (annotation structure with group
  items, base block, usage wiring, page-object methods).
- **`goga-tool-pybuggy-web-usage`** — web runtime (page objects, step cache).
- **`goga-codemanifest-base`** — the base Usages/Annotations block from `.goga/config.yml`.

## Mission

1. Validate every plan delta against the DSL **before** writing.
2. Apply the plan exactly to the manifests, usage files, and page objects.
3. Delete the stale cache and the files of removed tests.
4. Run the gates.
5. Record everything in [MANIFESTS_REPORT].

## Paths

Input: the plan at the path printed by `goga history path -f patch-plan.md` (§3 changes, §7
build order), the actual state of the files on disk.

Pre-flight: the plan is missing — **STOP**.

## Phases

Run the phases strictly in order.

### Phase 1. Delta validation (before writing)

The plan is applied verbatim — a structural error must be caught before any file changes.

For each CH (except `code-only` and `cache-regen`), check against `goga-cell` /
`goga-tool-pybuggy-web-cookbook` / `goga-cell-python`:

1. **Annotations** (the "after" state) keep the strict section order Purpose → `Precondition:`
   → (`Data:`) → (`Prompt:`) → `Steps:` → (`Use …`); sections are separated by an empty line;
   fixtures are `Precondition:` bullets in backticks.
2. **Signatures** — the format `test_<name>(<page-fixtures>)` with no return value;
   `location: test_<name>.py`; snake_case.
3. **Backtick references resolve**: every `` `<key>` `` in the delta is wired by that CH's
   Header delta or is already present in the cell's Header.
4. **The base block is untouched**: no delta changes or removes the base Usages keys and the
   base Annotations text (cross-check per `goga-codemanifest-base`).
5. **No name collisions**: an added Routine or page-object method does not match an existing
   one in the target manifest or class; an added usage key is not taken by another file. A
   collision is an error (the plan did not account for the file tree) — never a merge.
6. **Usage files**: a key is wired into the Header only when the file exists or is created by
   this CH; the content of a created file comes from the source recorded in the plan.
7. **Page objects**: sentences go through `self.step` / `self.expect` / `self.group` (the
   steps of one work context — `with self.group(...) as g:` with `g.step` / `g.expect`);
   `step` / `expect` / `group` are not overridden; the base fixture and `__call__` are left
   untouched; the page address is in the fixture constructor.
8. **Sentences**: one action per sentence — a top-level one and a nested item of a group
   alike; a group item carries nested items, checks included, and names its context and goal;
   addressing by visible names (no locators, no testid), no secrets; page paths are relative to
   base_url; markers verbatim.
9. Every named file exists (or is marked "create"); every deletion or rename names its
   target explicitly (a rename lists the old name and the new name).

On errors, print the list (CH + violation), recommend returning to the collect stage with
the findings, and **STOP** (without changing any file).

### Phase 2. Applying deltas

For each CH of the plan, in §7 order:

1. **`sentences` / `prompt` / `data` / `signature`** — edit the Routine annotation in
   `tests/web/<cell>/CODEMANIFEST` exactly per the "after" state; `signature` changes both
   the Routine key (the signature in quotes) and its `Precondition:`.
2. **`routine-add`** — a new Routine entirely per the "after" state (cookbook structure). A
   collision with an existing name — do not overwrite: skip it and record it in the report.
3. **`routine-delete`** — the Routine is removed from the manifest; the file
   `tests/web/<cell>/test_<name>.py` and the cache directory
   `tests/web/<cell>/.cache/test_<name>/` (parameterized cases live inside it) are deleted
   along with it. A cell left without a Routine — its CODEMANIFEST is deleted (and the
   directory, if empty, except `.cache`); record this.
4. **`routine-move`** — the target cell's manifest receives the Routine (the fixtures in
   `Precondition:` are updated to the target cell's paths), and the source entry is removed;
   the test file and the cache directory are moved (`git mv`) to the new location; record
   both paths.
5. **`header-usages`** — add/remove keys in the cell's Header (`Usages:` plus the line ``Use
   `<key>` for …`` in `Annotations`); do not touch the base block; the `Use …` line goes
   into the Routines the CH affects. A key without a file is a finding: the key is skipped
   and recorded in the report.
6. **`usage-add` / `usage-update`** — create/update `.goga/usages/cooks/<key>.md` exactly
   per the plan: structure Domain → Enable → Usage → Examples (a page file carries a method
   table "name(arguments) → state → sentences verbatim"); the content comes from the plan's source;
   unknown parts carry the mark "requires clarification". An existing usage is not
   rewritten outside a confirmed update.
7. **`page-method-add` / `page-method-edit` / `page-method-delete`** — edit the class in
   `pages/<…>_page.py`: the method is added/changed/deleted per the "after" state; existing
   methods outside the CH are not touched; the fixture and `__call__` are not changed. The
   usage `page-<name>.md` is synchronized with the method (name, arguments, state, sentences
   verbatim; a deleted method is removed from the table). A method that gains or changes its
   arguments: every calling Routine declares the values in `Data:` by the argument names (a
   `data` CH for each).
8. **`page-add`** — a new page object: `goga tool pybuggy page generate <path> <name>`
   (without `-f`; an existing module is silently skipped — read it and check the
   names/path); the usage `page-<name>.md` is created if the plan requires it.
9. **`rename`** — a test rename: the Routine key, `location`, the function name in the test
   (the test half), `git mv` of the file and the cache directory to the new address; a
   method rename: the name in the class, the calls in the `Steps:` of the annotations
   ("with the `<method>` method"), the usage, the cache directory
   `pages/.cache/<page>/<method>/`; a fixture rename: the fixture name in `pages/**`, the
   Routine signatures and `Precondition:` of all the cell's Routines. The cache at the old
   address is never copied by hand — `git mv` moves it together with the directory.
10. **`cache-regen`** (and the stale cache of any CH that affects the cache) — delete the
    named cache files: of a changed/deleted sentence, by `STEP_TEXT` in the test directory
    (a parameterized case, in every `test_<name>[<param_id>]/`); of a changed/deleted
    method, the files `pages/.cache/<page>/<method>/`; of an activation,
    `pages/.cache/<page>/__call__/`. A cache file is never edited. Record every deleted
    path and the reason.

Executors change only what the plan names — nothing more.

### Phase 3. Gates

1. `goga lint` — red → fix within the plan's scope (changes only in the plan's files and
   deltas) and repeat; an error outside the scope is a finding: record it and stop the
   step for plan revision (diagnose per `goga-cell` / the cookbook; the tool may give false
   path errors — recheck the path on disk before calling the error a defect).
2. `goga schema tests/` — the cell hierarchy reflects the additions, deletions, and moves.
3. The base block is in place and intact in all changed manifests (per `goga-codemanifest-base`).
4. `pytest --collect-only -q tests/web/` — collection is not broken (the files of removed
   tests are not collected; the moved ones are collected at the new path).

### Phase 4. Report

Assemble [MANIFESTS_REPORT] and show it to the user in full as the step's closing message:
- what changed in which artifacts;
- which cache files were deleted;
- the gate results;
- mandatory — the tests awaiting their code half.

Never close the step with a single path.

---

## Output Format

Fill in every section; if there is nothing to write — `none`.

```md
# [MANIFESTS_REPORT]

## Applied changes

| CH   | File(s)                                            | What changed (was → after, briefly)  |
|------|---------------------------------------------------|---------------------------------------|
| CH-1 | tests/web/<cell>/CODEMANIFEST → "test_<name>(…)" | […]                                   |

## Usage files

| Key  | Path                        | Action (created / updated)  |
|------|-----------------------------|------------------------------|
| […]  | .goga/usages/cooks/<key>.md | […]                          |

## Page objects

| Module            | Method | Action (added / changed / deleted; page-add)    | Usage page-<name> synchronized |
|-------------------|--------|--------------------------------------------------|--------------------------------|
| pages/<…>_page.py | […]    | […]                                              | yes / no — why                 |

## Deletions

| Path                                                      | Reason (CH)                |
|-----------------------------------------------------------|----------------------------|
| tests/web/<cell>/.cache/test_<name>/test_<name>/<hash>.py | stale sentence cache (CH-2) |
| tests/web/<cell>/test_<name>.py                           | Routine deleted (CH-4)      |

[Cache files, test files, empty cells. Write `none` if nothing.]

## Gates

[goga lint: cells N errors M; goga schema tests/: cells / routines; pytest --collect-only: N
items; base block intact: yes/no]

## Deviations from the plan

[Skipped collisions, keys without a file, goga lint fixes outside the plan. Write `none` if
nothing.]

## Awaiting the code half

[Table: test | file | CH — tests whose test_*.py are edited at the next step]

## Unresolved

[Errors outside the plan's scope that stopped the step. Write `none` if nothing.]
```
