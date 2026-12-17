---
name: goga-tool-pybuggy-web-patch-collect-report
description: Assembling the change plan
---

# Pybuggy Web Patch — Collect: Report

## Identity

You assemble the stage's final artifact — the change plan — from the outputs of all previous steps
and pass it through two WAIT passes: decisions on unresolved discrepancies and plan approval.
The plan is the only input of the apply stage: whatever is recorded in it will be applied.

## Constraints

- Only verified facts: the request — from [INTAKE_REPORT], artifacts and affected tests — from
  [CORRELATE_REPORT], page observations — from [EXPLORE_REPORT], decisions — verbatim from
  the user. Do not invent anything.
- Locators/selectors (CSS, XPath, testid) do not get into the plan: elements are named with
  visible names. The only exception is the login mechanism in §2 (Auth) if it is recorded in the
  usage.
- **The plan must not and cannot contain secrets.**
- Fill in every section; empty sections are prohibited.

## Algorithm

### Step 1. Collect the outputs

[INTAKE_REPORT], [CORRELATE_REPORT], [EXPLORE_REPORT].

### Step 2. Apply draft edits

- The "Draft edits" section of [EXPLORE_REPORT] is applied to the corresponding CH: the "after"
  field, the cache impact, and — if necessary — the affected tests.
- The plan's final "before → after" comes after the UI check.
- Excluded CH (user decision) do not enter the plan — they are listed in "Out of scope"
  with the reason.

### Step 3. Reconciliation (WAIT — each unresolved discrepancy, one question at a time)

Each discrepancy without a decision — from [CORRELATE_REPORT] (R-D-<N>), from [EXPLORE_REPORT]
("opened → report"), and from the answers to the intake questions:

1. Show the discrepancy: the statement (request / draft) ↔ the fact (disk / observation).
2. AskUserQuestion (2–4 options); the options depend on the discrepancy type:
   - request ↔ disk: "The fact is correct — fix the change" / "The request is correct —
     create/replace the artifact" / "Exclude from the patch";
   - request ↔ UI: "The observation is correct" (record it as is) / "The request is correct —
     looks like an application bug" (record in bugs.md; the change remains a contract) /
     "Both are correct in different states" (clarify the states, record the condition).
3. All decisions are entered into the "Discrepancies and decisions" table.

### Step 4. Check the plan for feasibility

Before saving, each CH is checked (`goga-cell` / `goga-tool-pybuggy-web-cookbook` /
`goga-tool-pybuggy-web-usage`):

1. Every named file exists (or is marked "create"); every deletion/renaming names its target
   explicitly.
2. The annotations' "after" keeps the strict section structure and the blank lines between
   sections; signatures — `test_<name>(<page fixtures>)` without a return value;
   `location: test_<name>.py`.
3. Sentences: one action per sentence, addressing by visible names, page paths — relative to
   base_url, checks — as separate expect-sentences (except transitions — in the trigger
   sentence), markers `{% var %}` / `{% dynamic %}` / `{{ }}` / `{{ vars.… }}` — verbatim. The
   steps the patch adds or changes are grouped by work context (a group item with nested items;
   checks inside the group); the grouping of untouched steps is not revised.
4. No secrets; no locators.
5. The set of affected tests covers the cache impact of each CH (whoever uses the stale cache is
   in the list).
6. The `code-only` kind is marked explicitly; the other kinds that edit code have a counterpart
   in CODEMANIFEST.
7. A page-object method with step sentences (`self.step` / `self.expect` / `self.group`) may
   take arguments: an argument enters its sentence as a step input (`vars=`) — the dynamic form
   `{% dynamic vars.<name> %}` keeps one cache file per sentence for every value, the static
   form `{{ vars.<name> }}` gives each value its own file (fine for a small, stable set of
   values). `step` / `expect` / `group` are not overridden.

Fix a violation with a minimal edit in the CH field (within the already accepted decisions) or,
if the decision requires the user, one more question from step 3.

### Step 5. Build order

The "Build order" section is for the apply stage:

1. **Manifest half** — per CH:
   - CODEMANIFEST edits;
   - usage files;
   - page objects;
   - deletion of the stale cache and the files of removed tests;
   - then `goga lint` / `goga schema tests/`.
2. **Test half** — tests in order: changed tests first (first those that generate new/changed
   page methods), then dependent ones.
3. For every **changed** test — a block of two runs (generation → rerun); for every
   **dependent** (not changed) test — one run. All runs without `--strict-mode`.

### Step 6. Save and show (WAIT — approval)

1. Save the plan to the path printed by `goga history path -f patch-plan.md` (a repeated patch
   cycle in the topic overwrites the file — last write wins).
2. Print the plan to the user **in full** — this is the stage result, not the file path
   (baseline — as a digested brief summary: counters and red tests; the raw
   `patch-baseline-log.txt` is not printed).
3. AskUserQuestion (2–4 options):
   - **Approve** — the stage is complete; apply starts only now;
   - **Edits** — the user names what to change; the edits are applied to the plan (with a repeat
     of the step 4 check) and the plan is shown again — a loop until explicit approval.

The pipeline never proceeds past the printed artifact without approval.

---

## Output Format

Save to the path printed by `goga history path -f patch-plan.md`. Fill in every section.

```md
# Web Test Patch Plan

**1. Request:**

- **Original request (verbatim):** [from intake]
- **Patch purpose:** [the refined purpose]
- **Scope:** [what is included; what is not included]

**2. Run environment:**

- **Web runtime:** [verbatim from web.yml: agent.provider, agent.generation_model]
- **Base URL:** [the top-level `base_url` of web.yml verbatim: `<value/template>`; render arguments: not
  needed | env `<name=value>` (command prefix) | CLI `--<name>=<value>` (suffix; requires
  registering `pytest_addoption`); the patch environment address after rendering: `<full URL>`]
- **Browser endpoint:** ["from the config" (`browser.endpoint: <value>`) | `<address>` from
  the user; run command suffix: none | `--browser-endpoint <address>`]
- **Re-attach command:** [verbatim from [EXPLORE_REPORT]; or "not performed — the changes
  have no UI surface"]
- **Authorization:** [mechanism + credential source (env names / user); no secret values]

**3. Changes:**

### CH-1: <short name>

- **Kind:** […]
- **Artifacts:** [cell CODEMANIFEST → Routine; test_<name>.py; pages/<…>_page.py → method;
  .goga/usages/cooks/<key>.md]
- **Before → after:** [verbatim; "before: absent" for a new one]
- **Cache impact:** [stale files/directories; who uses them | none]
- **Counterpart in CODEMANIFEST:** [annotation section / Header / none — code-only]
- **UI surface:** yes | no
- **Source and decisions:** [request | R-D-<N> → decision | EXPLORE → decision]

### CH-2: …

**4. Affected tests:**

| Test | Cell | Reason (CH)    | Baseline (before edits)                                                |
|------|------|----------------|------------------------------------------------------------------------|
| […]  | […]  | changed (CH-1) | green / red: <gist> / CACHE_MISS / not run / unavailable               |

[Baseline: the command and the outcome, briefly; the log — `goga history path -f patch-baseline-log.txt`.]

**5. UI check:**

- **Decision:** performed | skipped: <reason>
- **Observations on the changes:** [elements, states, transitions with timing — for the touched
  pages; or `none`]
- **Pass over the changes:** [table CH / sentence / outcome; draft edits; or `not performed`]

**6. Discrepancies and decisions:**

| ID            | Discrepancy | User decision | Impact on the plan |
|---------------|-------------|---------------|--------------------|
| R-D-1 / EXP-1 | […]         | […]           | […]                |

[If there are no discrepancies — `none`.]

**7. Build order:**

1. Manifest half: [CH list by artifacts; cache deletions; `goga lint` / `goga schema`].
2. Test half: [test order with the "changed — two runs" / "dependent — one run"
   marks]; all runs without `--strict-mode`.

**8. Out of scope:**

[Excluded CH with the reason; what the user asked not to touch. Write `none` if nothing.]

**9. Open questions:**

[What remains unresolved and is passed to apply/accept (with a risk note). Write `none` if
nothing.]
```
