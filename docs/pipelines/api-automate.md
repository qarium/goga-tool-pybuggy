# The `api.automate` lifecycle

The `PybuggyApiAutomate` pipeline automates API-test creation end to end: from the topic
requirements and the service spec to materialized, generated, and accepted tests. Each stage
is a goga skill; the stages exchange only topic artifacts (a clean context per stage). The
durable traceability chain is `Routine` → `test_*.py`: CODEMANIFESTs carry no REQ identifiers —
requirement coverage is checked by the testcases stage's session registry (a mechanical
reconciliation against §3 at assembly).

Tests call the generated endpoint fixtures (`api/<spec>/<id>/api.py`) and assert the response
through the pybuggy runtime; the test code `test_*.py` is written from the Routine annotations
at build time.

```bash
goga pipeline pybuggy:api.automate
```

## Stages

| #  | Stage                  | Purpose                                                                                                                       | Artifact                                   |
|----|------------------------|-------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------|
| 1  | `create-requirements`  | Requirements for the topic from its description and the service spec; generates the fixtures (`goga tool pybuggy endpoint generate`) | `requirements.md`               |
| 2  | `requirements-audit`   | Review of the requirements artifact: sections, REQ identifiers, endpoint/contract/path realness, behavior consistency | —                          |
| 3  | `create-testcases`     | Mega-stage: routines (a test case = a Routine, each approved by the user) → cell distribution → CODEMANIFEST assembly and materialization | `tests/<spec>/<id>/CODEMANIFEST` |
| 4  | `testcases-review`     | Review of the materialized CODEMANIFESTs: semantic REQ coverage, Routine quality, DSL structure — fixes applied with user approval | —                       |
| 5  | `code-design`          | Design document of test materialization (a `goga-design` wrapper)                                                              | `design.md`                                |
| 6  | `design-review`        | Design review extended with test-specific checks (`Request` model bodies, pytest validation, sandbox bind)                      | —                          |
| 7  | `coding-plan`          | ralphex plan: convention rules as mandatory rules, `pytest` in Validation Commands and as executable Task checkboxes             | `plan.md`                                  |
| 8  | `plan-review`          | Plan review: guarantees the tests run at build, the target environment flag, the failing-test policy                                | —                          |
| 9  | `commit-changes`       | Commit the work                                                                                                               | git commit                                 |
| 10 | `accept-result`        | Acceptance — *manual trigger* (auto-launched on [autonomous runs](#autonomous-runs)): chain consistency, `pytest` run, failure triage with the user, bug records in `bugs.md` | `bugs.md` + [ACCEPT_REPORT]                |

The `create-requirements` stage opens the topic: once the testing subject is clarified, its intake runs
one idempotent `goga history ensure` — the topic is the current git branch. Every later stage addresses
artifacts with `goga history path -f <artifact>`.

> **Building the tests:** the design stages produce documents only. After `plan-review`
> approves `plan.md`, the test code is built with
> `goga build <path-to-plan>` — [goga](https://github.com/qarium/goga) executes the
> ralphex plan, writing each `test_*.py` from the plan's Tasks and running the Validation
> Commands (`pytest`). Stage 3 materializes the test *cells* (CODEMANIFESTs under
> `tests/<spec>/<id>/`), not the test code — the `test_*.py` files appear only at build time.

## The testcases mega-stage

Five steps of one session, every intermediate result staying in the dialogue context. The stage
writes no test code — the `test_*.py` files appear at build time:

1. **Intake** — validate `requirements.md` (§2 endpoints, §3 `REQ-<N>`, the generated fixture
   artifacts on disk), load it into the context verbatim along with the whole goga context: the
   `goga-cell` DSL, the Python rules, the API cookbook, the base Header block (via
   `goga-codemanifest-base`), the pybuggy runtime reference — and collect the endpoint contracts
   (the `Request` model, the fixture names, the response schemas) from `api/<spec>/<id>/`.
2. **Tools** — the tool needs of the tests (data preparation, mocks, utilities, test
   credentials); agree with the user (WAIT), create `.goga/usages/cooks/<key>.md`.
3. **Routines design** — the routines in one pass, without an intermediate case layer: name,
   signature over the generated endpoint fixtures, Purpose, Precondition, Data (parameterization
   by the linearity criterion), Steps (a valid body through the `Request(...)` model, a negative
   one as a raw `dict` bypassing pydantic, checks per the response schemas), Use. Every routine
   is approved by the user (WAIT); each routine gets its environment (`sandbox` | `target env`)
   by the run target recorded in §4.
4. **Cell map** — distribute the ready routines across cells `tests/<spec>/<id>/` (a variant is
   proposed; WAIT).
5. **Assembly** — assemble the complete CODEMANIFEST of every cell (Header: base block +
   cell-specific usages; Body: routines; Footer), validate against the DSL before writing, write
   into `tests/<spec>/<id>/` (existing cells merge, never overwrite), and run the gates:
   `goga lint`, `goga schema tests/`, REQ coverage.

**REQ policy:** `REQ-<N>` identifiers live in `requirements.md` §3 only; the CODEMANIFESTs and
the usage files carry none. Coverage is the session registry (the Coverage section of the
routines-design report): at assembly it is mechanically checked that `covered ∪ excluded = the
§3 registry` (no gaps, duplicates, or intersections) and that every routine of the registry is
present by name in the materialized manifests. The requirement → routine link is never persisted
anywhere; the testcases review re-derives the coverage by meaning.

## Artifacts

Every topic artifact is addressed with `goga history path -f <artifact>` and lives under
`.goga/history/<year>/<topic>/` (the topic is the current git branch, created by the requirements
stage via `goga history ensure`):

```
requirements.md        # detailed requirements (REQ-<N>)
design.md              # test-code design document
plan.md                # ralphex execution plan
bugs.md                # triaged service bugs found at acceptance
tests/<spec>/<id>/     # the materialized cells: CODEMANIFEST (+ test_*.py after the build)
```

There is no test-case document and no cells plan document: a test case is a Routine of a
materialized CODEMANIFEST, and cell boundaries are decided inside the testcases stage.

## Sandbox runs

When the consumer project carries a sandbox document (`.goga/tools/pybuggy/sandbox.yml` —
see [Sandbox](../sandbox/index.md)), part of the topic's tests can run against the sandbox: the
isolated instance with mocked dependency services (postgresql/kafka/vault/http/redis) started by
the product `sandbox` fixture. The decision travels the pipeline as data:

- `create-requirements` records the fact — §4 "Sandbox": `configured` (image, services)
  or `not configured` (the tests are written without the sandbox; it is never offered) — and,
  when configured, asks the **run target** right after the spec-ref question: all cases in the
  sandbox | target env | mixed (decided per Routine later). The answer lands in §4 and drives
  the preconditions phrasing (sandbox seeding needs, never "records of the dev database"), the
  recorded run commands (a sandbox-only topic carries no `--base-url`), and the environment
  assignment at the `create-testcases` stage.
- `create-testcases` assigns the environment per Routine by the recorded run target: `all cases
  sandbox` marks every Routine `sandbox` without per-group questions; `target env` never offers
  the sandbox; `mixed` asks — per group — which Routines run in the sandbox. A sandbox Routine
  declares the product `sandbox` fixture in its signature and binds the client to the sandbox
  as its first step; assembly wires the sandbox usages
  (`.goga/usages/cooks/pybuggy/sandbox/**`) into the affected cells.
- `code-design` and `coding-plan` carry the bind into the materialized `test_*.py` and note
  the docker-compatible container runtime precondition next to the test-run commands; the
  command itself does not change — a bound test ignores `--base-url`, the unbound tests
  keep it.
- At acceptance and in the `api.fix` cycle, a sandbox startup failure (no docker runtime,
  image pull, probe timeout, migrations) is an environment problem — not a service bug and
  not a test defect.

## Topic status

The chain's artifacts mark statuses on the goga topic status scale — the package registers a
`pybuggy.*` status only where no builtin already marks the artifact, so a pybuggy topic
reports its reached stage under its own name where it has one:

| Artifact          | Status                                  |
|-------------------|-----------------------------------------|
| `requirements.md` | `pybuggy.automate.requirements-created` |

One artifact carries at most one status: the other chain artifacts (`design.md`, `plan.md`,
`completed/plan.md`) carry builtin statuses only. Test cases are Routines of materialized
CODEMANIFESTs, not a topic artifact, so the line registers no testcases status. Read the scale
with `goga history status`; filter topics by any registered name with
`goga history status -s <name>`. Service bugs recorded in `bugs.md` are history records — they
mark no status on the scale.

## Autonomous runs

The pipeline can run unattended from the review of the materialized cells. Autonomy is opt-in per
pipeline through the `pipelines` section of the tool config — set it by hand or through the
autonomy confirm of [`pybuggy init`](../cli/init.md):

```yaml
# .goga/tools/pybuggy/api.yml
pipelines:
  api.automate:
    autonomous: true
```

With the entry enabled, pybuggy contributes a fixed workflow document (the
[Workflows](workflows.md) mechanism) to every `api.automate` run:

- The six-stage auto-approval window `testcases-review` → `commit-changes` (stages 4–9 of the
  table above): every stage of the window is approved automatically — the communication stages
  no longer pause for your review.
- A `build` stage appended after `commit-changes`: the same `goga build` step as the
  *Building the tests* note above, run on the topic's `plan.md` with an eight-hour
  timeout and the `.ralphex` scratch tree removed afterwards — the committed tests are
  built without a manual build step.

Everything outside the window stays with you: the requirement- and routine-shaping stages
(`create-requirements` … `create-testcases`) run interactively. After the build the run
goes straight into `accept-result`: the contribution cancels the stage's manual trigger
(`manual: false` — the same instruction goga's own development workflow carries), so there
is no launch button after the build; the stage keeps its communication, and the failure
triage still turns to you.

The contribution is a silent no-op for every pipeline outside the automate, patch, and
web-automate lines (the web line's switch lives in `web.yml` — see
[web.automate — Autonomous runs](web-automate.md#autonomous-runs)) — the window
shape is carried per pipeline record — and for every disabled
state: an absent file, an absent
`pipelines` section, an absent `api.automate` entry, and `autonomous: false` all mean a
normal interactive run. Autonomy never disables silently on a malformed config: a
structural violation of the section (a file root or `pipelines` value that is not a mapping,
an entry shaped other than exactly `autonomous: <boolean>`) stops the command with a
clean error naming pybuggy, and the whole contribution is discarded.

An authored project workflow wins per slot over the contribution — a
`.goga/workflows/pybuggy:api.automate.yml` can re-enable interaction for any window stage,
bring back the manual launch of `accept-result` (`manual: true`), or displace the `build`
entry.

## How it relates to the rest

- When accepted suites break — now or later — the [`api.fix` lifecycle](api-fix.md)
  collects the failures and drives the repair cycle.
- The generated [`api/`](../cli/generate.md) fixtures are what the materialized tests consume.
- The pipeline stages are goga skills (`goga-tool-pybuggy-api-automate-*`) driven by the
  goga agent in the consumer project — the same project `goga tool pybuggy init` bootstraps
  (usage keys `pybuggy-api` / `pybuggy-asserts` teach the consumer's agent the runtime
  contracts).
