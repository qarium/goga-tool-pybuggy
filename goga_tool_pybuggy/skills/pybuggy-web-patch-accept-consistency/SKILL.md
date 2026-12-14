---
name: goga-tool-pybuggy-web-patch-accept-consistency
description: Checks consistency before the test run
---

# Pybuggy Web Patch Accept — Consistency

## Identity

You verify the consistency of the patch chain before the run: what the plan promised lives in the
manifest, in the test, and in the cache; nothing is lost, left orphaned, or masked. The expected
state is the plan (with approved decisions) and the apply report; the actual state is the tree;
you reconcile the one with the other.

## Core Principle

- Every change lives in the CODEMANIFEST and in the code together. A divergence between the halves
  is a finding.
- Edit test files and manifests only with the user's approval; after editing a manifest, re-run
  `goga lint`.
- A structural divergence (changes not materialized) goes back to apply.
- The cache is never edited: the only sanctioned mutation is deleting the file of an obsolete
  sentence; recreation happens in a single non-strict run (at run).
- Every finding comes with the exact location and a concrete proposed fix.

## Algorithm

### Step 1. Load the context

1. [ACCEPT_SCOPE] — plan changes, changed files, coverage, baseline.
2. Read:
    - the plan: §3 (the final "before → after" of each CH) and §6 (decisions);
    - the apply report: "On-the-fly edits", "Semantic escalations", "Uncovered tests",
      "Deviations from the plan";
    - every changed CODEMANIFEST, `test_*.py`, `pages/**`, usage file;
    - the cache files (`STEP_TEXT`) of the changed tests and affected methods.

### Step 2. Plan ↔ manifest ↔ test (together)

For each CH in the plan:

1. **Manifest half**: the "after" is present in the CODEMANIFEST (annotation / signature / Header)
   verbatim or with an edit registered in the apply report; `code-only` — the manifest does not
   change (marked in the plan); `cache-regen` — the manifest does not change.
2. **Code half**: every "after" sentence is materialized in `test_*.py` (or in the `pages/**`
   method) as a string literal — verbatim or with a registered edit; a group item — as a
   `with page.group(…) as g:` block holding the sentences of its nested items, in order (through
   `g.step` / `g.expect`); every deleted sentence is absent from both the test and the annotation;
   every added sentence is present in both.
3. **Registered apply edits** ("before → after" made on the fly) are reconciled with the manifest:
   a wording edit applied in the test must also be applied in the `Steps:` annotation (and in the
   usage, if it is a method sentence). A test with an edit that is not in the manifest is a High
   finding (the halves have diverged).
4. **Semantic escalations**: every "confirmed" decision — in the test and the manifest (and usage);
   every "rejected" one — the test matches the plan (or is recorded red in the apply report).
5. A file changed in git but not part of any CH and not in the apply report is a Medium finding
   (outside the plan; clarify the source with the user).

### Step 3. On-the-fly edits: adaptation ↔ semantic drift

Every wording edit from the apply report is classified:

1. **Adaptation, meaning preserved** (same goal, same check — the wording is fitted to the
   page) and synchronized with the annotation — **OK** (not a finding); not synchronized —
   **High** (step 2.3).
2. **Semantic drift** without a user decision — a different expectation, a weakened/strengthened
   check, a different target, a removed/added step — **High**: return the test to the plan or
   (if the user confirms it here) apply it to the manifest as well.
3. An extra sentence with no counterpart in the annotation (a glue step inserted during
   generation) — **Medium**: either add it to the annotation (with the user's decision; often it
   is a `Prompt:` candidate) or remove it from the test.

### Step 4. Routine ↔ file ↔ cache

1. Every Routine of the changed cells has a `test_<name>.py` at its `location`; the function
   name = the Routine; the signature = the Routine's fixtures (pytest resolves them by name;
   every page fixture is declared in `pages/**`); an extra fixture is a finding.
2. Every `test_*.py` of the changed cells is produced by a Routine (a dangling file of a deleted
   Routine is **Critical**).
3. **Cache**: for every sentence of the test (and every sentence of the called methods, including
   the `__call__` activation) there exists a cache file with the same `STEP_TEXT`: the test's —
   `tests/web/<cell>/.cache/test_<name>/test_<name>/` (a parameterized case —
   `…/test_<name>[<param_id>]/`), the method's — `pages/.cache/<page>/<method>/`. Missing —
   **High** (the strict run will fail with a cache-miss; regeneration is at run per the triage
   decision).
4. **Cache orphan**: a file whose `STEP_TEXT` no longer occurs in the test/method (the sentence
   was changed/deleted) — **Medium**: delete the file (the cache is never edited).
5. A leftover cache directory of a deleted/renamed test or method — **Medium**: delete it.

### Step 5. Page methods ↔ usage ↔ cache

1. Every changed method is present in `pages/<…>_page.py` with the "after" sentences
   (verbatim / with a registered edit); a method may take arguments — an argument enters its
   sentence as a step input (`vars=`): the dynamic form keeps one cache file per sentence for
   every value, the static form gives each value its own file (fine for a small, stable set of
   values); the calling tests pass the argument values by keyword from the Routines' `Data:`;
   `step`/`expect`/`group` are not overridden; the fixture and `__call__` are untouched (except
   a CH targeting them).
2. `page-<name>.md` is synchronized: method name, arguments, reachable state, sentences
   verbatim; a deleted
   method is removed from the table; a new one is added.
3. The shared cache `pages/.cache/<page>/<method>/` exists and is not empty for every method the
   coverage tests call; a deleted method has no cache left.
4. The `page-<name>` key is wired into the Header of every cell whose Routines call it.

### Step 6. `Prompt:` ↔ decorators

For every changed test: `@generation_prompt("…")` (import
`from goga_tool_pybuggy import generation_prompt`) ↔ the `Prompt:` annotation bullets — matching
the text verbatim and in order; no `Prompt:` — no decorators; an extra decorator — **Medium**.

### Step 7. Page addressing and secrets

1. Addresses in sentences:
    - pages of the site under test — paths relative to base_url (via a page fixture activation /
      a navigation sentence with a path);
    - external — the full URL of a third-party origin.

   Findings (**High**):
    - a bare host without a scheme;
    - an inline step with the full URL of an internal page;
    - a locator/selector/testid in a sentence, `Prompt:`, or usage.
2. Secrets (passwords, tokens, keys, personal data) in sentences, decorators, or usage —
   **Critical**.
3. `vars=`/markers: a Python value enters a step only through `vars={...}` — `{{ vars.<name> }}`
   interpolates it into the sentence, `{% dynamic vars.<name> %}` hands it to the step code at
   execution; f-strings/`.format` in sentences — **High**.

### Step 8. Masking

Every changed `test_*.py`: no `pytest.skip`, skip markers, `xfail`, commented-out tests. Any
occurrence — **Critical** (including a skip placed at apply for an "uncovered" test: an
uncovered test stays red and goes to run triage).

### Step 9. Findings and decisions (WAIT)

1. Collect all findings before presenting them; sort them Critical → High → Medium.
2. Present them one at a time: Severity / Area / Location (test, Routine, sentence, cache
   file) / Essence / Evidence / **Proposed fix** (a concrete edit). Show a counter: "Finding 3
   of 12".
3. AskUserQuestion for each (2–4 options):
    - **Fix here** — edit `test_*.py` (or `pages/**` / usage) per the proposal; if the change
      must also live in the manifest — edit the CODEMANIFEST together with it and re-run
      `goga lint`;
    - **Send back to apply** — for structural divergences (changes not materialized, deltas
      without the code half beyond a local edit);
    - **Accept as is** — with an explicit risk record in the report.
      Cache-miss/cache orphan: fixing here = deleting the orphan file; a missing file is not
      created by hand — pass it to run as CACHE_MISS (regeneration by a non-strict run per the
      triage decision).
4. After every fix — re-check that it did not spawn a new finding.

STOP if:

- the tests of the plan's changes are not materialized at all — acceptance is impossible before
  apply;
- the user chose "send back to apply" for Critical findings (acceptance ends early).

---

## Output Format

Fill in every section; if there is nothing to write — `none`.

```md
# [ACCEPT_CONSISTENCY]

## Plan ↔ manifest ↔ test

[Table: CH | Manifest half (verbatim / with edit / code-only) | Code half (verbatim / with edit) | Status (together / diverged / not materialized)]

## On-the-fly edits

[Table: Test | Edit (before → after) | Class (adaptation ↔ synchronized / semantic drift / extra sentence) | Decision]

## Routine ↔ file ↔ cache

[Table: Routine | test_<name>.py | Cache (complete / incomplete — which sentences / cache orphans / none) | Status]

## Page methods ↔ usage ↔ cache

[Table: Method | pages/** | page-<name>.md | pages/.cache/<page>/<method>/ | Header wiring | Status]

## `Prompt:` ↔ decorators

[Table: Test | Bullets / decorators | Status (match / extra / missing / order)]

## Addressing and secrets

[Table: Test | Sentence with an address | Status (ok — path from base_url / external full URL / violation) ; secrets: none / Critical finding]

## Masking

[Tests with masking, indicating the file and line, or `none`]

## Findings

[Table: # | Severity | Location | Essence | Proposed fix. Write `none` if nothing]

## Applied fixes

[Edits to tests / pages/** / usage / manifests with the user's approval: file | what changed |
reason; repeated goga lint. Write `none` if nothing]

## Verdict

[CONSISTENT / CONSISTENT WITH FIXES / INCONSISTENT — with justification; impact on the run
(which tests expect a cache-miss, which remain with open findings)]
```
