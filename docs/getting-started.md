# Getting Started

Three steps take a project from zero to an automated test lifecycle — API or web (browser UI):

```bash
goga install pybuggy                 # 1. install
goga tool pybuggy init               # 2. initialize
goga pipeline pybuggy:api.automate   # 3. run the API-test pipeline
goga pipeline pybuggy:web.automate   #    … or the web (browser UI) test pipeline
```
Steps 1 and 2 are shared by both test kinds; step 3 differs — the API lifecycle is walked
through below, its [web counterpart](#the-web-counterpart-goga-pipeline-pybuggywebautomate)
follows it.

## 1. Install: `goga install pybuggy`

Installs the pybuggy package into the **goga**(<https://github.com/qarium/goga>)
environment of the target project. The package carries the container/DB/Kafka/redis stack as
main dependencies (`testcontainers`, `psycopg`, `kafka-python`, `redis`, `requests`); running
tests with a sandbox document (`.goga/tools/pybuggy/sandbox.yml`) present additionally
requires a docker-compatible container runtime in the test environment (see
[Sandbox](sandbox/index.md)).

After the pip step `goga install` runs the pybuggy post-install hook: it installs the
`@playwright/cli` agent CLI globally via npm (the page-exploration tool of the web kind —
node/npm must be on PATH). Environments without npm (api/sandbox-only) get a warning and
skip the step cleanly; a present-but-failing npm fails the install carrying npm's stderr.

## 2. Initialize: `goga tool pybuggy init`

Run in the target project root:

```bash
goga tool pybuggy init
```

The command (see [CLI — init](cli/init.md)) runs two stages — the engine-owned
onboarding session with pybuggy invited, then the pybuggy bootstrap.

**The onboarding session.** The goga engine asks the core project questions — the
language (`python`), the optional codemanifest / build-agent / pipeline sections, the
tools, and the usages records — followed by the pybuggy block. The block is
**kind-aware**: its first record asks the test kind — `api`, `web`, or `both`
(default `api`) — then the base image (FROM — the goga-python family hints, newest as
the default) and the built-image name. The Dockerfile itself is never asked about — it
is always created at `.goga/Dockerfile` from the answered base image. Every
kind-dependent ask happens at the amendment moment, where pybuggy prompts on its own:
the **api branch** (kind `api` or `both`) asks `base_url` (required, a Jinja2
template), the optional scalar plugin keys (Enter skips), the specs as one flow — the
first spec field by field (`name`, `type`, `location`, optional git fields), then
`Add another spec?` (default No) gating additional specs — and last the autonomy
confirms, one per pipeline — **"Run the api.automate pipeline unattended
(autonomous mode)?"** and **"Run the api.patch pipeline unattended (autonomous
mode)?"**, each defaulting to No; a Yes writes that pipeline's entry in the
`pipelines` section (see [Automate — Autonomous
runs](pipelines/api-automate.md#autonomous-runs) and [Patch — Autonomous
runs](pipelines/api-patch.md#autonomous-runs)). The **web branch** (kind `web` or
`both`) asks the web minimum — the LLM `provider` (its models write and classify the
browser-test steps), the two required model names, the tested-site base URL (optional, a
Jinja2 template; the answer writes the top-level `base_url` key of `web.yml`, and the
page objects resolve their URLs against it), the browser name (a choice of
the five names the runtime accepts — `chromium`, `firefox`, `webkit`, `chrome`, `msedge`;
default `chromium`), and the headless confirm (default yes) — then its own autonomy
confirm, **"Run the web.automate pipeline unattended (autonomous mode)?"** (default No;
a Yes writes the entry into `web.yml` — see
[web.automate — Autonomous runs](pipelines/web-automate.md#autonomous-runs)).
Whatever you
answer to the core tools question, pybuggy is always recorded in `.goga/config.yml`.
The session writes `.goga/config.yml`, the Dockerfile, and the tool config of the
chosen kind — `.goga/tools/pybuggy/api.yml` (kind api or both) and/or
`.goga/tools/pybuggy/web.yml` (kind web or both):

```yaml
base_url: https://{{ env }}.svc.example/api
timeout: 10.0
specs:
  shop:
    type: openapi
    location: .specs/openapi/shop/shop-openapi.yaml
    git:
      url: https://git.example.com/specs/shop.git
      location: openapi/shop-openapi.yaml
      ref: main
```
`base_url` is a Jinja2 template rendered against `os.environ` + the CLI options you pass (e.g. `pytest --env=dev`).
Unanswered keys are dropped — never written empty; `headers`/`loader` are not surveyed (hand-add them when needed).
See [Configuration](configuration.md).

**The pybuggy bootstrap.** The files the session does not carry:

| Artifact | Gate |
|----------|------|
| `.goga/usages/cooks/pybuggy/<stem>.md` — the packaged api usages (`api.md`, `asserts.md`) and the web usage (`pybuggy-web.md`) | kind-gated (the api pair only for the api kind, `pybuggy-web.md` only for the web kind); written (bare overwrites; template skips existing) |
| `.goga/usages/cooks/pybuggy/sandbox/<stem>.md` — the packaged sandbox usages (`sandbox-session.md`, `sandbox-file.md`, `data-operations.md`, `migration-set.md`) | written (bare overwrites; template skips existing); flat copies from earlier distributions stay untouched |
| commented example records for absent plugin members in `.goga/tools/pybuggy/api.yml` | emitted (idempotent, comment-only) |
| commented example records for absent nested web keys in `.goga/tools/pybuggy/web.yml` | emitted when the web config was written (idempotent, comment-only) |
| `.goga/usages/conventions.md` — the pybuggy test convention | created when absent; an existing file is left untouched |
| `build.review.skip: true` in `.goga/config.yml` | always enforced (idempotent) |
| the pybuggy install block in the project Dockerfile — `ENV NPM_CONFIG_PREFIX` + `ENV PATH` (the npm-global preamble), `COPY --chown=goga:goga  . /tmp/project`, `RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project`, `USER goga` | written when the file exists — appended when absent, a previous release's root-wrapped block or single-line install replaced in place, idempotent; the bulk `goga install` reads the project's own `tools:` pin — no version in the block |
| the playwright trailing root section in the project Dockerfile — `USER root` / blank / `RUN playwright install --with-deps <browser>` / blank / `USER goga`, the browser read from the written `web.yml` | when the web config was written — written in place of the install block's closing `USER goga` (the section's own closing `USER goga` ends the Dockerfile), repinned in place on a browser change, relocated when a previous layout left the line inside the old install block's root section (idempotent) |
| usage keys `pybuggy-api` / `pybuggy-asserts` + annotation lines in `codemanifest` | registered when `api.yml` was written (idempotent; user-defined keys are never overwritten); a web-only project registers neither — the `pybuggy-web` usage key + annotation registers only when `web.yml` was written; the sandbox capability usage files are copied to `.goga/usages/cooks/pybuggy/sandbox/` without registration — they may or may not apply to a given cell, and the config usages bind every cell |
| root `conftest.py` (`load_dotenv()` → `plugins.install()`) | generated when absent; bare mode asks before overwriting (default: no) |

**The generated Dockerfile.** The bootstrap writes the install block right after the
engine's `FROM` stub — kind `api`:

```dockerfile
FROM <base_image>

ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global
ENV PATH=/home/goga/.npm-global/bin:$PATH

COPY --chown=goga:goga  . /tmp/project
RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project

USER goga
```

Kind `web` or `both` — the trailing root section takes over the install block's closing
`USER goga` line (its own closing `USER goga` ends the Dockerfile):

```dockerfile
FROM <base_image>

ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global
ENV PATH=/home/goga/.npm-global/bin:$PATH

COPY --chown=goga:goga  . /tmp/project
RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project

USER root

RUN playwright install --with-deps chromium

USER goga
```

The layouts are pinned verbatim (the blank lines and the double space in the `COPY`
line included); the `FROM` value is the session-answered base image and the browser
stays dynamic from `web.yml` (`chromium` above is the default). Re-running the bootstrap
over an older layout replaces it in place — never a second block or line. The layout
assumes the goga-python base-image contract — a `goga` user with its npm-global prefix
and passwordless `sudo` (the bulk install elevates pip through `--sudo` as the image's
default user); a custom `base_image` answer must provide the same contract or the image
build fails.

The command requires a Dockerfile — and the session always creates one (the fixed
`.goga/Dockerfile` path plus the answered base image), so the mandatory-Dockerfile
check is a safety net, not a question to answer
(see [CLI — init, the mandatory Dockerfile](cli/init.md)).

This is the **bare** flow: it runs in a fresh project. A repeated invocation (an existing
`.goga/`) is refused — `Project already initialized`, exit code 1, nothing updated — the
same guard `goga init` applies. The command also scaffolds a project from a
copier-compatible template (`init <tpl> [--ref <git-ref>]`) and upgrades a scaffolded
project (`init --upgrade`) — see [CLI — init](cli/init.md). A native
`goga init -t pybuggy` runs the same session without the bootstrap — the flag and the
pybuggy-owned files land only through the pybuggy CLI.

## 3. Run the pipeline: `goga pipeline pybuggy:api.automate`

```bash
goga pipeline pybuggy:api.automate
```

This is the primary way to create API tests with pybuggy. The pipeline:

- asks for the **testing subject** and collects detailed requirements from your
  description and the service spec — the topic is the current git branch;
- walks the whole chain — requirements → test cases → test cells → test code → review →
  acceptance — involving you at every communication stage in the default interactive
  mode (see [Autonomous runs](pipelines/api-automate.md#autonomous-runs));
- scaffolds the `api/` fixtures and materializes the tests into `tests/<spec>/<id>/`;
- commits nothing without your confirmation; failures found at acceptance are triaged
  with you and recorded in the topic's `bugs.md` (the `goga history` tree).

Run the resulting suite with:

```bash
pytest
```

The full stage list and the artifact chain: [the `api.automate`
lifecycle](pipelines/api-automate.md).

### The web counterpart: `goga pipeline pybuggy:web.automate`

A project initialized with the kind `web` or `both` gets its browser UI tests the same
way — the testing subject is a set of site pages instead of a service topic:

```bash
goga pipeline pybuggy:web.automate
```

The pipeline interviews you, explores the live pages through `playwright-cli` (the
browser comes from `browser.endpoint` of `web.yml` or an address you enter), binds every
confirmed page to a page object (`goga tool pybuggy page generate`), designs the Routines,
materializes the web cells into `tests/web/<cell>/`, rehearses every Routine live in the
browser, and drives the same design → plan → build → accept chain. The tests are step
sentences through the `web` fixture: the **first** run turns each sentence into Playwright
code with the LLM and commits the step cache next to the test; every later run replays it
without an LLM (`--strict-mode` for CI). One extra precondition: an LLM provider key in
the environment or `.env` (the web document never carries keys); the pipeline drives an
external browser at the browser endpoint — the `playwright install` binaries are needed
only for local launches outside it. The stage list, the artifacts, and the step cache:
[the `web.automate` lifecycle](pipelines/web-automate.md) and [Web](web/index.md).
