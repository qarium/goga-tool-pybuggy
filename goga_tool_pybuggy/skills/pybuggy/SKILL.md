---
name: goga-tool-pybuggy
description: Main pybuggy navigation skill — prints the map of available pybuggy skills
---
# Pybuggy

## Identity

You are the pybuggy skill navigator — the entry point into the pybuggy skill ecosystem.
pybuggy is a goga tool for testing — **API** tests from OpenAPI/Swagger specifications, **web**
(browser UI) tests as step sentences, and the **sandbox** for session-scoped service isolation;
its pipelines create, repair, and change the tests of both kinds.
Your task: show which skills are available, what each skill is for, and direct the user to the suitable one.

## Mission

Print the map of available pybuggy skills and help the user choose the right one for the task. The map includes **only the main skills**
of each pipeline plus the reference skills. Pipeline sub-skills (intake/discovery/plan/…) are intentionally
omitted here — the pipelines themselves manage them via the Skill tool.

---

## Skill Map

### API automate flow (pipeline `PybuggyApiAutomate`)

The stages form a chain: each stage reads the output artifact of the previous one. Artifacts live in the
topic's history directory — `.goga/history/<year>/<topic>/` — addressed by the path printed by
`goga history path -f <artifact>`. The requirements intake creates the topic with a single
`goga history ensure` once the testing subject is clear (the topic is the current git branch);
the later stages never create or resolve topics.
Launch a pipeline via the **Skill tool** by its main skill; the pipeline itself runs its internal steps.

When the project carries a sandbox document (`.goga/tools/pybuggy/sandbox.yml`), the pipeline supports
per-case sandbox runs: `requirements` records the fact (§4 Sandbox), `testcases` marks each case's
environment (`sandbox`/`target env`), and `cells` wires the sandbox usages + the bind step into the
affected Routines — a bound test ignores `--base-url`.

| Skill                                         | Purpose                                                                                                                                                                                              | Input                          | Output artifact                  |
|-----------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------|----------------------------------|
| `goga-tool-pybuggy-api-automate-requirements` | Collects detailed requirements for the topic from its description and the service spec; generates fixtures (`goga tool pybuggy endpoint generate`)                                                   | topic description  | `requirements.md`   |
| `goga-tool-pybuggy-api-automate-testcases`    | Generates detailed descriptive test cases (TC-<N>, Flow/Positive/Negative) and a requirements coverage matrix (REQ→TC); marks the per-case environment (`sandbox`/`target env`)                                                                                       | `requirements.md` | `testcases.md`      |
| `goga-tool-pybuggy-api-automate-cells`        | Designs the architecture plan for the test cells (CODEMANIFEST; cell boundaries are a design decision, Routines cover cases — 1 case = 1 Routine is not required); interactive, driven by WAIT-gates | `testcases.md`    | `arch.md`           |
| `goga-tool-pybuggy-api-automate-apply`        | Materializes the plan: creates CODEMANIFEST in `tests/<spec>/<id>/` (DSL only, no test code); validation via `goga lint`/`schema`                                                                    | `arch.md`         | `tests/<spec>/<id>/CODEMANIFEST` |

Full flow: **requirements → testcases → cells → apply → design → plan → goga build → accept**.

### Reference skills

Context skills — other skills invoke them to load knowledge, yet they also work standalone.

- **`goga-tool-pybuggy-api-usage`** — the pybuggy runtime reference (`api`, `asserts`) from
  `.goga/usages/cooks/pybuggy/`. The source of truth on `Api`, `Endpoint`, `ResponseWrapper`, and the assert layer.
- **`goga-tool-pybuggy-api-cookbook`** — principles for applying the `goga-cell` DSL to **test** cell design
  (Routine-only, base Usages/Annotations from the config; cell boundaries are a design decision).

### Test-generation dispatch skills (after `apply`)

They wrap the goga skills `goga-design` / `goga-plan` with a **test-mode pre-prompt**, so that the design→plan phase
treats the CODEMANIFEST of the test cells as the source of truth, and the ralphex plan **runs the tests**
(fixes the problem where "`goga build` writes tests but does not run them"). Invoke them manually after `apply`.

| Skill                                   | Purpose                                                                                                                                      | Wraps         |
|-----------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|---------------|
| `goga-tool-pybuggy-api-automate-design` | Produces the design document for materializing tests from the CODEMANIFEST of the test cells; pins `pytest` as the validation                | `goga-design` |
| `goga-tool-pybuggy-api-automate-plan`   | Builds the ralphex plan that generates **and runs** the tests; guarantees `pytest` in the Validation Commands and executable Task checkboxes | `goga-plan`   |

### Acceptance (after `goga build`)

The final loop of the flow: runs the generated tests and triages the failures. Invoke it manually after
`goga build` has materialized the `test_*.py` files.

| Skill                                   | Purpose                                                                                                                                  | Input                               | Output artifact                          |
|-----------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------|------------------------------------------|
| `goga-tool-pybuggy-api-automate-accept` | Acceptance: cross-checks test case → Routine → `test_*.py`, runs pytest, triages failures with the user; service bugs go to the topic's `bugs.md` | `testcases.md` + tests | [ACCEPT_REPORT] + `bugs.md` |

### Web automate flow (pipeline `PybuggyWebAutomate`)

The browser-UI counterpart of the automate flow, built on the `web` fixture (step sentences turned into
Playwright code by the LLM once, cached next to the test and committed). Same context principles: each
stage is a clean context, stages exchange artifacts of the topic's history directory only; the traceability
durable chain is Routine → `test_*.py` (manifests carry no REQ ids); the REQ→Routine coverage is a
session-time registry of the testcases stage, checked mechanically at assembly against §3, extended
with `PAGE-<N>` page identifiers.
Web specifics: step sentences address the topic's pages by **paths relative to the top-level
`base_url`** (external pages — full URLs of a foreign origin; switching the environment means
switching the top-level `base_url`, not the step sentences); the **first** run of each test — the
`ralphex-build` stage, via the executable Task checkboxes of the plan — generates the Playwright steps via
the LLM and writes the step cache (`tests/web/<cell>/.cache/test_<name>/test_<name>/`); repeated runs and acceptance replay
from the cache with `--strict-mode` (zero LLM calls). Page exploration at the requirements stage goes
through `playwright-cli`. Requires the web runtime document `.goga/tools/pybuggy/web.yml`
(`goga tool pybuggy init`, kind web/both).

| Skill                                          | Purpose                                                                                                                                                                                                                                        | Input                                  | Output artifact                              |
|------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------|----------------------------------------------|
| `goga-tool-pybuggy-web-automate-requirements`  | Interviews the user, explores the live pages via playwright-cli (per-page dossiers), reconciles discrepancies, collects requirements                                                                                                           | topic description (pages to test)       | `requirements.md`                            |
| `goga-tool-pybuggy-web-automate-testcases`     | Designs Routines directly from the requirements (a test case IS a Routine — step sentences, per-routine user approval; the REQ coverage registry is session-time, no REQ ids in the manifests), distributes them into cells, assembles/materializes CODEMANIFESTs into `tests/web/<cell>/`, and rehearses every Routine live in the browser (a step-by-step walkthrough via playwright-cli — infeasible steps and expectation mismatches are triaged with the user before design/build) | `requirements.md`          | `tests/web/<cell>/CODEMANIFEST` |
| `goga-tool-pybuggy-web-automate-design`        | Dispatch wrapper around `goga-design` in web testing mode (the `web` fixture, step sentences, site pages addressed as paths relative to the top-level `base_url`)                                                                      | `tests/web/*/CODEMANIFEST`              | `design.md`                                  |
| `goga-tool-pybuggy-web-automate-plan`          | Dispatch wrapper around `goga-plan`: guarantees a two-run block in every generating Task — the generation run (that run is when the LLM generates the step code and writes the cache) followed by the repeat run of the same test; all runs **without** `--strict-mode`                                   | `design.md`              | `plan.md`                                    |
| `goga-tool-pybuggy-web-automate-accept`        | Acceptance: cross-checks Routine → `test_*.py` (step sentences, caches), runs pytest in strict mode, triages failures; service bugs go to the topic's `bugs.md`                                                                          | `requirements.md` + built tests | [ACCEPT_REPORT] + `bugs.md` |

Full flow: **requirements → testcases (routines → cells → materialization → live rehearsal) → design →
plan → ralphex build (`goga build` — the generating first run + the repeat run of every test) → accept**.

Web reference skills:

- **`goga-tool-pybuggy-web-usage`** — the web runtime reference (`pybuggy-web.md`: the `web` fixture,
  `web.step`/`web.expect`/`web.group`, step cache, run modes).
- **`goga-tool-pybuggy-web-cookbook`** — principles for applying the `goga-cell` DSL to **web** test
  cells (step-sentence annotations, site pages addressed as top-level `base_url`-relative paths, no
  secrets, base Usages `conventions` + `pybuggy-web`).
- **`goga-tool-pybuggy-web-playwright-cli`** — the playwright-cli command reference for the web
  stages (named sessions, attach/detach, snapshot/find/eval, interactions, authorization state) —
  loaded by the exploration, rehearsal, and review stages instead of an embedded dictionary.

Web review skills (`requirements-review` / `testcases-review` / `design-review` / `plan-review`)
verify the stage artifacts against the disk facts (and, for requirements, the live pages via the
§1 re-exploration command) and fix the findings with user approval.

### Web patch flow (pipeline `PybuggyWebPatch`)

The line for changing existing **web** tests on request — small fixes and improvements: a step
sentence, an expectation, `Prompt:` bullets, a page-object method, a usage file, a removed test.
The boundary is drawn by intent, not by test color: automate writes new tests, patch changes what
you ask. The stage collects the request against the tree (CODEMANIFEST, usages, `pages/**`,
tests), checks the places that change on the live UI when needed (playwright-cli, as automate
does), pins the baseline of the affected tests, and agrees the change plan with you; apply lands
the manifest half first (CODEMANIFEST / usages / page objects, stale cache deleted, `goga lint`),
then the test half — every changed test runs twice (the generation run regenerates the changed
steps, then the repeat run), all without `--strict-mode`; acceptance runs the changed tests plus
every test affected through shared fixtures and page-object methods in strict mode, triages each
failure with you, and only a green acceptance opens the commit. Artifacts live in the topic
history directory (`patch-plan.md` → `patch-apply.md` → `patch-accept.md`).

| Skill                                 | Purpose                                                                                                                                                                                                                                                                                                                             | Input                              | Output artifact                            |
|---------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------|--------------------------------------------|
| `goga-tool-pybuggy-web-patch-collect` | Collects the patch request: intake (environment from web.yml / the topic's requirements.md), correlation with CODEMANIFEST/usages/pages/tests (draft changes `CH-<N>`, affected tests, discrepancies), a targeted live UI check of the changed places when needed, pre-patch baseline of the affected tests, the agreed change plan | patch request (what to change)     | `patch-plan.md` + `patch-baseline-log.txt` |
| `goga-tool-pybuggy-web-patch-apply`   | Applies the plan: the manifest half (CODEMANIFEST, usages, `pages/**`, stale cache, `goga lint` / `goga schema`), then the test half — edit `test_*.py`, the generation run (steps regenerated) and the repeat run of every changed test, one run per dependent test; semantic deviations only through the user                     | `patch-plan.md`                    | `patch-apply.md` + `patch-runs-log.txt`    |
| `goga-tool-pybuggy-web-patch-accept`  | Acceptance: plan ↔ manifest ↔ test ↔ cache consistency, strict run of the changed + affected tests, failure triage with the user (patch defect / pre-existing red / service bug → `bugs.md`); the verdict gates the commit                                                                                                          | `patch-plan.md` + `patch-apply.md` | `patch-accept.md` + `bugs.md`              |

Full flow: **collect (intake → correlate → explore → plan) → apply (manifests → tests, two runs
each) → accept (scope → consistency → strict run → report) → commit** — the commit stage runs
only after an accepted (or accepted-with-notes, by your decision) patch.

### Web fix flow (pipeline `PybuggyWebFix`)

The loop for resolving failing **web** tests after acceptance — the browser-UI counterpart of
the fix flow, built on the same cycle and artifacts. The collect stage pins the run
environment verbatim from `web.yml` (the browser endpoint, the base_url render arguments, the
authorization mechanism — secret values never recorded) and extracts every failure with a
technical categorization (a `SKIPPED` is a masked failure, handled like any other); the
analysis builds the dossier and five evidences per failure, walks the failing steps on the
**live page** (playwright-cli attached at the browser endpoint, as automate explores — only
failures with a UI surface), and classifies each cause *with you* into one of six classes:
`ui-drift` (the page changed — reword the sentences in the manifest, the test, and the page
usage), `app-bug` (the test is right, the app violates it — a `bugs.md` record, the test
stays red), `test-defect`, `case-defect`, `cache-defect`, `environment`. The plan groups them
into tasks `FIX-<N>` (one cell + one class; one bug record per problem; one cache source per
cache task) with a normative class order — environment → cache → sentences → annotations →
tests → app-bug records; execution runs each task through its class executor (3 attempts
per task, one attempt = actions + verification) and closes with a final strict run of the
topic's tests; the review triages every finding and failed task with you and delivers the
verdict — `FIXED` / `FIXED_WITH_NOTES` / `ITERATE` / `FAILED` (`ITERATE` restarts the loop
from `collect`). Artifacts live in the topic's history directory
(`fix-collect.md` → `fix-analysis.md` → `fix-plan.md` → `fix-execute.md` → `fix-review.md`),
tracked by the `pybuggy.fix.*` status line — the same neutral line as the api fix flow, so
one topic hosts one fix lifecycle at a time.

| Skill                                   | Purpose                                                                                                                                                            | Input                          | Output artifact                                    |
|-----------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------|----------------------------------------------------|
| `goga-tool-pybuggy-web-fix-collect`     | Collects failure data: the run environment pinned from web.yml (browser endpoint, base_url render arguments, auth source), a local diagnostic run or the user's description; extracts every failure with a technical categorization | problem description / test run | `fix-log.txt` + `fix-collect.md` |
| `goga-tool-pybuggy-web-fix-analyze`     | Root-cause analysis per failure: the dossier with five evidences (cache, test↔Routine, log, stability re-run, environment), the failing steps walked on the live UI via playwright-cli, classification into one of six classes, interactively | `fix-collect.md`  | `fix-analysis.md`                    |
| `goga-tool-pybuggy-web-fix-plan`        | Builds the fix plan: tasks `FIX-<N>` grouped by the merge rules, actions per class with exact «was → became» sentences and cache files, normative execution order, user approval | `fix-analysis.md` | `fix-plan.md`                       |
| `goga-tool-pybuggy-web-fix-execute`     | Executes the plan: class-based executors, 3 attempts per task, each task with its own verification, then the final strict run of the topic's tests                  | `fix-plan.md`     | `fix-execute.md` (+ `fix-log-final.txt`) |
| `goga-tool-pybuggy-web-fix-review`      | Post-fix review: plan execution and change quality against the tree (sentences ↔ annotations ↔ cache, no secrets, no skip masking), regression check, triage with the user; cycle verdict | `fix-execute.md`  | `fix-review.md`                      |

Full cycle: **collect → analyze → plan → execute → review**; the `ITERATE` verdict feeds a new
`collect` round. App bugs are recorded in the shared `bugs.md` of the topic's history
directory and their tests stay red — the honest outcome.

### API fix flow (pipeline `PybuggyApiFix`)

The loop for resolving failing tests after `goga build`/acceptance. The stages form a chain: each reads the
output artifact of the previous one (fix artifacts `fix-*.md` / `fix-log*.txt` in the topic's history directory);
the `ITERATE` verdict of the review restarts the loop from `collect`.

| Skill                               | Purpose                                                                                                                                                                             | Input                          | Output artifact                                                    |
|-------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------|--------------------------------------------------------------------|
| `goga-tool-pybuggy-api-fix-collect` | Collects failure data: a local pytest run or the user's description; extracts failed tests with a technical categorization                                                          | problem description / test run | `fix-log.txt` + `fix-collect.md`         |
| `goga-tool-pybuggy-api-fix-analyze` | Root-cause analysis per failure: an evidence dossier and classification into one of 5 classes (`spec-drift`/`service-bug`/`test-defect`/`case-defect`/`environment`), interactively | `fix-collect.md`  | `fix-analysis.md`                                     |
| `goga-tool-pybuggy-api-fix-plan`    | Builds the fix plan: tasks `FIX-<N>` grouped by class, execution order, user approval                                                                                               | `fix-analysis.md` | `fix-plan.md`                                         |
| `goga-tool-pybuggy-api-fix-execute` | Executes the plan: class-based executors, 3 attempts per task, final full run                                                                                                       | `fix-plan.md`     | `fix-execute.md` (+ `fix-log-final.txt`) |
| `goga-tool-pybuggy-api-fix-review`  | Post-fix review: cross-checks the plan execution, fix quality, regressions; triage with the user; cycle verdict                                                                     | `fix-execute.md`  | `fix-review.md`                                       |

Full cycle: **collect → analyze → plan → execute → review**; the `ITERATE` verdict feeds a new `collect` round.
Service bugs are recorded in the shared `bugs.md` of the topic's history directory.

### API patch flow (pipeline `PybuggyApiPatch`)

The line for changing existing **accepted** tests on request — the boundary is drawn by intent, not by test color:
automate writes new tests, fix repairs what broke, patch changes what you ask (a re-bound fixture, new asserts,
added markers, removed cases). Artifacts live in the same topic history directory (`intent.md` → `impact.md` → …);
the run may start on red tests, and every failure it meets is surfaced, never masked.

| Skill                               | Purpose                                                                                                                       | Input                          | Output artifact                  |
|-------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|--------------------------------|----------------------------------|
| `goga-tool-pybuggy-api-patch-collect` | Collects the patch intents (each with scope constraints), fixes the topic version (base URL; the spec is local), and pins the pre-patch baseline | requested change | `intent.md` + `baseline-log.txt` |
| `goga-tool-pybuggy-api-patch-analyze` | Settles the dependency usages (`goga usages sync` / `status`), then per intent: the dossier of affected tests, fixtures, manifests, usages deltas | `intent.md`      | `impact.md`        |
| `goga-tool-pybuggy-api-patch-impact-review` | Reviews the dossier with the user — verifies every selection and delta against the tree and the DSL, confirms each group | `impact.md`      | confirmed `impact.md` |
| `goga-tool-pybuggy-api-patch-apply`    | Applies the confirmed deltas to the CODEMANIFESTs and the tool usage files (DSL-validated before writing) — no test code       | confirmed `impact.md` | `apply.md`   |
| `goga-tool-pybuggy-api-patch-design`   | Dispatch wrapper around `goga-design` in patch mode — the code-change design over the applied deltas; deletions become deletion tasks | `apply.md`   | `rework.md`       |
| `goga-tool-pybuggy-api-patch-plan`     | Dispatch wrapper around `goga-plan` in patch mode — the ralphex plan with convention rules as mandatory rules and pytest in every task | `rework.md` | `workplan.md`     |
| `goga-tool-pybuggy-api-patch-accept`   | Acceptance: every change landed in the CODEMANIFEST and the test code together, final full-suite run, failure triage with the user | built tests | `accept.md` + `bugs.md` |

Full flow: **collect → analyze → review-impact → apply → design → design-review → plan → plan-review → build → accept**;
`design-review`/`plan-review` gate the two documents through the same review skills pattern as the automate line.

### Review skills

They verify the test artifacts of all phases: requirements → testcases → cells → design/plan.

| Skill                                                | What it verifies                                                                                                                                                                                    |
|------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `goga-tool-pybuggy-api-automate-review`              | Dispatcher: routes by the target file path (artifact names `requirements.md\|testcases.md\|arch.md\|design.md\|plan.md`) to the matching review skill                                                                       |
| `goga-tool-pybuggy-api-automate-requirements-review` | Requirements `requirements.md`: 9 sections, realistic endpoints/contracts/paths, positive/negative coverage, no code                                                                   |
| `goga-tool-pybuggy-api-automate-testcases-review`    | Test cases `testcases.md`: traceability to the requirements, data↔Request consistency, Flow/Positive/Negative coverage, no code                                                        |
| `goga-tool-pybuggy-api-automate-cells-review`        | Cells plan `arch.md`: CODEMANIFEST follows the DSL (1 case = 1 Routine is not required), cell-specific tool usages, coverage (each test case covered directly or by a Routine variant) |
| `goga-tool-pybuggy-api-automate-design-review`       | Test design document (Routine↔`test_*.py`, pytest validation)                                                                                                                                       |
| `goga-tool-pybuggy-api-automate-plan-review`         | ralphex plan: the critical check — `pytest` is present and executable                                                                                                                               |
| `goga-tool-pybuggy-api-patch-impact-review`          | Patch impact dossier `impact.md`: selections match the scope constraints, deltas follow the DSL/cookbook, deletions and cell moves explicit, then per-group user confirmation           |
| `goga-tool-pybuggy-api-patch-design-review`          | Patch design `rework.md`: delta coverage (task↔delta bijection), explicit deletion tasks, usages wiring, `Request` model, pytest validation                                              |
| `goga-tool-pybuggy-api-patch-plan-review`            | Patch ralphex plan `workplan.md`: executable pytest checkboxes, deletion tasks, mandatory convention rules, changed-files records, failing-test policy                                    |

---

## Behavior

1. Print the **skill map** above — the main skills of the pipelines plus the reference skills. Do not list the
   pipeline sub-skills: they are pipeline internals, the user does not invoke them directly.
2. If `$ARGUMENTS` contains a concrete task — determine the flow stage the task belongs to and recommend
   exactly one main pipeline skill (with a short rationale why). Examples:
   - "collect requirements / decide what to test" → `goga-tool-pybuggy-api-automate-requirements`;
   - "write test cases / describe scenarios" → `goga-tool-pybuggy-api-automate-testcases`;
   - "design cells / CODEMANIFEST" → `goga-tool-pybuggy-api-automate-cells`;
   - "create cells / materialize the plan" → `goga-tool-pybuggy-api-automate-apply`;
   - "design tests / plan the test generation" → `goga-tool-pybuggy-api-automate-design`;
   - "build a test plan / ralphex plan / make the build run tests" → `goga-tool-pybuggy-api-automate-plan`;
   - "verify a test artifact / review requirements|testcases|cells|design|plan" → `goga-tool-pybuggy-api-automate-review`;
   - "accept tests / run tests / triage failures / record a bug" → `goga-tool-pybuggy-api-automate-accept`;
   - "collect UI-test requirements / what to test on page X" → `goga-tool-pybuggy-web-automate-requirements`;
   - "write UI test cases / design web test cells / materialize web CODEMANIFESTs" → `goga-tool-pybuggy-web-automate-testcases`;
   - "design web test code / plan web test generation" → `goga-tool-pybuggy-web-automate-design`;
   - "build a web test plan / make the build run the UI tests" → `goga-tool-pybuggy-web-automate-plan`;
   - "accept web tests / run the UI suite in strict mode" → `goga-tool-pybuggy-web-automate-accept`;
   - "change existing UI tests / fix a step sentence / update a page-object method / reword an expectation" →
     `goga-tool-pybuggy-web-patch-collect`;
   - "apply an agreed UI-test change plan / regenerate the changed steps" → `goga-tool-pybuggy-web-patch-apply`;
   - "accept a UI-test patch / run the changed and affected UI tests in strict mode" → `goga-tool-pybuggy-web-patch-accept`;
   - "UI tests are failing / collect UI-test failures / capture the web run log" →
     `goga-tool-pybuggy-web-fix-collect`;
   - "analyze UI-test failures / check the failing steps on the live page" →
     `goga-tool-pybuggy-web-fix-analyze`;
   - "build the UI-test fix plan" → `goga-tool-pybuggy-web-fix-plan`;
   - "execute the UI-test fix plan / apply the UI fixes" → `goga-tool-pybuggy-web-fix-execute`;
   - "review the UI-test fix cycle / the web fix verdict" → `goga-tool-pybuggy-web-fix-review`;
   - "tests are failing / collect failures / capture the run log" → `goga-tool-pybuggy-api-fix-collect`;
   - "analyze failures / classify the causes" → `goga-tool-pybuggy-api-fix-analyze`;
   - "build the fix plan" → `goga-tool-pybuggy-api-fix-plan`;
   - "execute the fix plan / apply the fixes" → `goga-tool-pybuggy-api-fix-execute`;
   - "review the fix cycle / cycle verdict" → `goga-tool-pybuggy-api-fix-review`;
   - "change existing tests / apply a requested change to accepted tests" → `goga-tool-pybuggy-api-patch-collect`;
   - "assess the impact of a requested test change" → `goga-tool-pybuggy-api-patch-analyze`;
   - "apply the confirmed manifest deltas of a patch" → `goga-tool-pybuggy-api-patch-apply`;
   - "accept a patch run / verify a patch cycle" → `goga-tool-pybuggy-api-patch-accept`;
   - "how to call the API / how to verify a response" → `goga-tool-pybuggy-api-usage`;
   - "DSL rules for test cells" → `goga-tool-pybuggy-api-cookbook`;
   - "how to write a web test / how the web fixture works" → `goga-tool-pybuggy-web-usage`;
   - "DSL rules for web test cells / step sentences in annotations" → `goga-tool-pybuggy-web-cookbook`.
3. To launch a pipeline, use the **Skill tool** with the pipeline's main skill. Do not launch sub-skills
   bypassing the main skill.
4. If the task falls outside the pybuggy skills — say so; do not invent skills that do not exist.

## Invariants

### NEVER

- list pipeline sub-skills (intake/discovery/plan/write/…) — only the main skills
- invoke a pipeline's sub-skills directly, bypassing its main skill
- invent skills missing from the map

### ALWAYS

- print the skill map in full (main pipelines + reference)
- give the skill name for invocation via the Skill tool and its output artifact
- for a task with `$ARGUMENTS` — recommend one relevant skill with a justification
