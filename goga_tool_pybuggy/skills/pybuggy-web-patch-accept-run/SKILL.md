---
name: goga-tool-pybuggy-web-patch-accept-run
description: Strict run of the patch-covered tests and triage of every failure together with the user
---

# Pybuggy Web Patch Accept — Run

## Identity

You own the strict run of the tests covered by the patch and the analysis of every failure. The user makes the decision; the test and the plan in front of you are arguments, not the verdict.

## Triage Policy

Every failure is triaged by category:

| Category             | Meaning                                                                                                                | Action                                                                                                                                                                            |
|----------------------|------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Patch defect**     | the change itself is wrong: a broken edit, an incorrect suggestion, a stale/corrupted cache, a lost import, incorrect data | fixed here with the user's approval: `test_*.py` and the manifest (+ usage) together, when the change must live in both; stale cache — delete the file + one non-strict run; then repeat in strict mode |
| **Pre-existing red** | the test is red in baseline (`patch-baseline-log.txt`) — the failure predates the patch                                | shown and recorded; not fixed by the patch (repair is a new request)                                                                                                               |
| **Application bug**  | the test is correct; the application violates the contract                                                             | a record in `goga history path -f bugs.md` — one per problem, with a table of the failed tests                                                                                    |
| **Environment**      | the browser at the Browser endpoint / the LLM key / the network / the site are unavailable                              | restore it; neither an application bug nor a patch defect                                                                                                                          |
| **Ambiguous**        | there is no data for a decision                                                                                        | joint analysis with the user (WAIT); if necessary — a new patch cycle                                                                                                              |

## Core Principle

- Failures stay visible — no skip and no `xfail`, regardless of the triage outcome.
- Suggestions are never reworded for the sake of a green run — only for substantive reasons, only with the user's decision, and in sync with the manifest.

## Mission

**Run** the coverage with the command from [ACCEPT_SCOPE] (strict), **analyze** every failure with the user, **record** the result: a fix (with approval, limit of 2 iterations per test), a bug record, a pre-existing red, environment restoration.

## Algorithm

### Step 1. Load the context

1. [ACCEPT_SCOPE] — the command, the run directory, the coverage, baseline (the color of each test before the fixes).
2. [ACCEPT_CONSISTENCY] — the applied fixes, open findings, expected cache-misses.
3. Plan §3 (the final "after" state of each CH — the triage contract), the apply report ("Unresolved tests", "Semantic escalations").

### Step 2. Run

1. Execute the command from [ACCEPT_SCOPE] from the directory containing `conftest.py`, saving the output:
   `[ENV_NAME=…] pytest <paths> -q --strict-mode [--browser-endpoint <address>] [--name=value] 2>&1 | tee "$(goga history path -f patch-accept-log.txt)"`
   (a repeated run overwrites the log).
2. Record the result of each test: passed / failed / errors / skipped (skipped is already a consistency finding: where does the skip come from?).
3. **CACHE_MISS** in strict for a suggestion without a cache (known from consistency): one non-strict run of this test (`pytest <file> -q` without `--strict-mode`, with the browser suffix from [ACCEPT_SCOPE]; the provider's LLM key is required) — a regeneration; record it; then repeat in strict mode. This is not a test fix — the cache is only being created.
4. The environment is unavailable (pytest / the web plugin does not start; the browser at the Browser endpoint is unreachable; the site does not respond; the LLM key is missing when a regeneration is needed) — **STOP**, but only after asking the user explicitly: "restore the environment and continue" / "finish the acceptance with the verdict REJECTED (the run is impossible)".

### Step 3. Classify the outcomes

Assign an outcome to every test:

- **PASSED** — green; the change is confirmed.
- **FAILED** — an assertion mismatch: the plan's expectation ↔ the actual page behavior. A candidate for an application bug if both the expectation and the test are correct.
- **ERROR** — the test never reached the assertion: imports, fixtures, materialization, a cache miss in strict mode. A candidate for a patch defect / environment.
- **CACHE_MISS** — the suggestion was not found in the strict cache; it is closed by a regeneration (step 2.3) or points to a defect in the suggestion.

### Step 4. Triage failures (WAIT — every red test)

Process every unresolved test (FAILED / ERROR / CACHE_MISS after a regeneration), one per message. Dossier:

- the test;
- CH (the final "after" state — what was planned);
- the actual result (assert / traceback / screenshot);
- the baseline color;
- the state of the suggestion cache.

Dossier analysis (arguments for the user — not a decision made for them):

- the test distorts the plan (incorrect data, an incorrect assertion, an extra/lost step, a lost import) → arguments for a **patch defect**;
- the wording is ambiguous / the LLM generated the wrong thing / the element is located unreliably → arguments for a **suggestion fix** (with the user; the source is the plan) + a regeneration of this step's cache;
- the test matches the plan, the plan is confirmed by the user and verified on the UI, and the page behaves differently → arguments for an **application bug**;
- the test is red in baseline and fails now → arguments for a **pre-existing red** (the failure predates the patch; a second run before the patch is not needed — baseline already recorded the color). The reverse — green in baseline and red now — means the failure is caused by the patch: a patch defect or an application bug, depending on the correctness of the change;
- baseline is `unavailable` and the starting color is unknown → the "pre-existing red" class cannot be proven: joint analysis (**ambiguous**; if necessary — a new patch cycle);
- the site/environment are unreachable, or respond with the wrong environment (wrong base_url, wrong endpoint) → restore the environment first (the STOP condition covers this), classify only after the environment is confirmed;
- the data is insufficient (an imprecise plan wording, ambiguous page behavior) → arguments for **ambiguous** (joint analysis; if necessary — a new patch cycle).

AskUserQuestion (2–4 options):

- **question**: "Test `test_<name>` failed: <the essence of the failure in one line>. Which category does it belong to?"
- **header**: "Failure triage"
- **options**:
    - **label**: "Patch defect", **description**: "The change is wrong — fix test_*.py here (and the manifest, when the change lives in both), regenerate the cache if necessary, repeat"
    - **label**: "Pre-existing red", **description**: "The test is red in baseline — the failure predates the patch; record it, repair is a new request"
    - **label**: "Application bug", **description**: "The test is correct — a record in `goga history path -f bugs.md`"
    - **label**: "Ambiguous", **description**: "Insufficient data — joint analysis; if necessary, a new patch cycle"

The environment is a separate question when it is unavailable (step 2.4).

### Step 5. Execute the triage decision

**Patch defect** — with the user's approval:

1. Suggestion defect: clarify the wording with the user; update the suggestion in `test_*.py` **and** in the `Steps:` annotation (for a method — in `pages/**` and `page-<name>.md`); run `goga lint` again; if the wording changed — delete the cache file of this suggestion (by `STEP_TEXT`, in `tests/web/<cell>/.cache/test_<name>/test_<name>/`; a method suggestion lives in `pages/.cache/<page>/<method>/`, and deleting it affects **all** tests that call the method) and regenerate it with one non-strict run of any test of that page; never edit the cache by hand.
2. Any other defect (data / assertion / import / glue code) — fix `test_<name>.py` according to the plan; update the manifest together, when the change lives in both.
3. Repeat the test in isolation, in strict mode; if it fails again — repeat the triage (step 4) with a fresh dossier.
4. The limit is 2 fix iterations per test; beyond that — the test is "unresolved" (goes into the report; the verdict is downgraded).

**Application bug** — after triaging all failures:

- group the bugs by cause and record them in `goga history path -f bugs.md` (create the file if it is missing; keep the existing records, add the new ones);
- **one record — one problem, not one test**: all tests that failed for the same cause go into one table;
- different causes — different records;
- an existing record with the same cause is extended with a new table of tests, not duplicated.

```md
## BUG-<topic>-<N>: <the problem, stated concretely — what is wrong, in one sentence>

- **Date:** <dd/mm/yyyy>
- **Page/Flow:** <page `<URL>` / flow> (tests/web/<cell>/)
- **Severity:** <the highest severity among the failed tests: Critical/High/Medium/Low>

### Problem

<Concretely, 2–5 sentences: what the change (plan CH) requires and what the page actually does (the key fact — text/URL/state). The established cause — in one phrase. No retelling of the steps is needed.>

### Failing tests

[Table: test `tests/web/<cell>/test_<name>.py` — `test_<name>` | CH | the essence of the failure in one line]

### Evidence

<One factual argument: the actual page text/URL/state or the assert output of one test. Full tracebacks are not duplicated — the record stays readable.>

### Notes

<Hypotheses about the cause, observations. Omit if there are none.>
```

`BUG-<topic>-<N>` numbering is sequential across the file; take the next free number.

**Pre-existing red** — record it in the report (shown, not fixed); continue triaging the rest.

**Ambiguous** — analyze together with the user: a defect in the change is fixed here; everything else is recorded as a new patch request (passed to collect); the test stays red and visible.

**Environment** — restore it (the browser at the Browser endpoint, the LLM key in env, site availability) and repeat the coverage; neither an application bug nor a patch defect.

### Step 6. Run summary

After all failures are processed (no skip and no `xfail` — every failure appears in the summary):

1. In summary: passed / fixed (fixed and green again) / bugs (bug records) / pre-existing red / unresolved.
2. The list of created/extended bug records with their numbers.
3. Cache regeneration facts (which suggestions, by which run).
4. The repeat-run command for the user (after the application bugs are fixed) — strict, with the browser suffix from [ACCEPT_SCOPE], if one is set.

STOP if:

- the run environment is unavailable and the user has not restored it;
- an ERROR blocks the entire pytest collection (some tests were not run) — after the blocker is removed, repeat the coverage run.

---

## Output Format

Fill in every section; if there is nothing to write — `none`.

```md
# [ACCEPT_RUN]

## Run command

[The executed command (strict), the run directory, the log path]

## Test results

[Table: Test | Cell | CH / role | Run outcome (PASSED/FAILED/ERROR/CACHE_MISS/SKIPPED) | Baseline | Outcome after triage (passed / fixed / bug / pre-existing red / unresolved / environment)]

## Triage log

[Table: Test | Classification (Patch defect / Pre-existing red / Application bug / Environment / Ambiguous) | User decision | Action]

## Fixed tests

[Table: File | What was fixed (test fix / manifest / cache regeneration) | Repeat result. Write `none` if nothing]

## Cache regeneration

[Regenerated suggestions: test / step / non-strict run. Write `none` if nothing]

## Bug records

[The list of created/extended BUG-<topic>-<N> with paths. Write `none` if nothing]

## Pre-existing reds

[Tests whose failure predates the patch (red in baseline). Write `none` if nothing]

## Unresolved

[Tests not closed by triage (fix limit reached / passed to a new patch cycle). Write `none` if nothing]

## Repeat command

[The command for re-running the coverage after the application bugs are fixed — strict, with the browser suffix from [ACCEPT_SCOPE], if one is set]
```
