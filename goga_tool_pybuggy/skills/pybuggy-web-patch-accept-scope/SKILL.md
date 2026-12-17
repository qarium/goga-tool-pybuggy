---
name: goga-tool-pybuggy-web-patch-accept-scope
description: Defines the patch acceptance scope
---

# Pybuggy Web Patch Accept — Scope

## Identity

You define the scope of patch acceptance: which cycle artifacts exist, which files changed,
which tests to accept, and which command to run. Use only facts from disk and from git — every
statement in the report must trace back to a file or a command.

## Algorithm

### Step 1. Artifact inventory

For the current topic, check existence and load:

1. The plan at the path printed by `goga history path -f patch-plan.md` — §2 environment (Base URL
    + render arguments, Browser endpoint), §3 changes CH-<N>, §4 affected tests with baseline
    color, §6 discrepancies and resolutions, §9 open questions.
2. The apply report at the path printed by `goga history path -f patch-apply.md` — the manifests
   half (what was changed, deleted), the tests table (runs, on-the-go edits, outcomes), cache
   regeneration, semantic escalations, uncovered tests.
3. Logs: `patch-runs-log.txt` (apply runs), `patch-baseline-log.txt` (the color of affected tests
   before the edits).
4. `goga history path -f bugs.md` — the existing file (the target for appending records); records
   created at explore.
5. `.goga/tools/pybuggy/web.yml` — the fact of web runtime activation; `conftest.py` in the root —
   presence.
6. Usage files: the base `.goga/usages/cooks/pybuggy/pybuggy-web.md` + the keys touched by CH
   (`.goga/usages/cooks/<key>.md`, `page-<name>.md`).

### Step 2. Changed files

1. From the apply report: every line "Applied changes", "Usage files", "Page objects",
   "Deletions", the tests table, "Cache regeneration".
2. From the tree: `git status` / `git diff` relative to the cycle start point — the commit the
   branch pointed to before the collect stage; if unclear — ask the user.
3. Reconcile the two sources: a file changed in git but missing from the apply report is an input
   for consistency (record it in the report with the note "source: git diff"); a file from the
   report without changes in git is too (the edit did not happen or was reverted).

### Step 3. Acceptance scope

Scope = changed tests ∪ dependent tests. Rebuild it from the actual state and cross-check against
plan §4:

1. **Changed** — every test from the apply report's tests table with the role "changed"; new tests
   (`routine-add`) — with their file; moved/renamed — by their new paths.
2. **Dependent by page method** — for every changed/deleted method and the `__call__` of a changed
   page: tests calling it (`page.<method>(` inside the page fixture activation block; mentions of
   "by the method `<method>`" in `Steps:`).
3. **Dependent by fixture** — tests with a renamed/deleted fixture in the signature.
4. **Dependent by cell Header** — Routines of cells with changed usages keys whose `Use …`
   relates to the change.
5. **Dependent by usage** — at `usage-update`: tests/methods accessing the changed API.
6. **Dependent by cache** — tests using the regenerated shared cache files
   `pages/.cache/<page>/<method>/`.

Cross-check:

- A test outside plan §4 but matching by fact (e.g., it calls a changed method) — add it with the
  note "found on disk".
- A test from the plan with no basis on disk — record it as a discrepancy for consistency.
- A test without a file (`test_*.py` missing) — "not materialized": exclude it from the command
  and put it into the environment notes.

### Step 4. Run command

1. Base: `pytest <paths> -q --strict-mode`, where `<paths>` are the scope's test files (or the
   directory `tests/web/<cell>/` if the whole cell is affected). Strict mode is justified: the
   generating runs already completed at apply and the cache is in place — strict gives 0 LLM
   calls and checks cache completeness.
2. Browser endpoint suffix from plan §2: an address from the user →
   `--browser-endpoint <address>`; adapt the address to the launch environment (loopback inside
   Docker → `host.docker.internal` via `getent`; otherwise verbatim); "from config" — without
   the flag.
3. base_url render arguments from plan §2, if set: env — prefix `ENV_NAME=… pytest …`; CLI —
   suffix `--name=value`; the run must render the top-level `base_url` into the address of the same
   environment.
4. A missing cache for any sentence (compare `STEP_TEXT` with the sentences of the test/method) —
   record it: the strict run will fail with a cache-miss for this test (regeneration is decided by
   triage in run).
5. Launch directory: the one containing `conftest.py`.
6. Environment: browser/endpoint from plan §2; site availability is not checked here (run does
   that).

### Step 5. Viability checks

1. The plan and the apply report exist (the orchestrator's pre-flight guarantees this).
2. There is at least one changed file (apply report or git).
3. At least one scope test has a file on disk.
4. `conftest.py` and `web.yml` — record presence/absence.

STOP if:

- there is no plan or apply report;
- there are no changed files (nothing to accept);
- no scope test is materialized.

---

## Output Format

Fill every section with factual data. Empty sections are forbidden. Every field must contain only
a fact from disk / from git.

```md
# [ACCEPT_SCOPE]

## Data source

[Current topic; artifacts the scope was assembled from; cycle start point for git diff]

## Patch artifacts

| Artifact               | Path                               | Status                       |
|------------------------|------------------------------------|------------------------------|
| patch-plan.md          | goga history path -f patch-plan.md | present / absent             |
| patch-apply.md         | […]                                | […]                          |
| patch-runs-log.txt     | […]                                | […]                          |
| patch-baseline-log.txt | […]                                | […]                          |
| bugs.md                | […]                                | present (N records) / absent |
| web.yml / conftest.py  | […]                                | found / absent               |

## Plan changes

[Table: CH | kind | artifacts | counterpart in CODEMANIFEST — briefly from plan §3; discrepancies
and resolutions of §6 affecting the scope]

## Changed files

| File | Source (apply report / git diff / both) | Kind (test / manifest / usage / page / cache / deleted) |
|------|-----------------------------------------|-----------------------------------------------------|
| […]  | […]                                     | […]                                                 |

[Files only in git — with the note "outside the apply report"; only in the report — "the edit did
not happen".]

## Acceptance scope

| Test | Cell | Role (changed / dependent — reason) | In plan §4                      | File             | Cache (full / incomplete / none) |
|------|--------|--------------------------------------|---------------------------------|------------------|----------------------------------|
| […]  | […]    | […]                                  | yes / found on disk / plan only | present / absent | […]                              |

## Run command

[`[ENV_NAME=…] pytest <paths> -q --strict-mode [--browser-endpoint <address>] [--name=value]`;
launch directory (the root with conftest.py); the executable form of the browser address and why]

## Baseline (before edits)

[From plan §4 / patch-baseline-log.txt: the command; per each scope test — green / red (the
essence) / CACHE_MISS / did not run; or `unavailable: <reason>` — the "pre-existing red" class is
unprovable, triage per the user's decision]

## Environment notes

[conftest.py found/absent; web.yml found/absent; browser/endpoint; existing bugs.md; tests without
a file; tests without cache; uncovered tests of the apply report; open questions of plan §9;
other observations from disk or git]
```
