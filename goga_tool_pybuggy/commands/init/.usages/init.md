# goga_tool_pybuggy.commands.init — goga project initialization and pybuggy bootstrap

## Domain

The `pybuggy init` command **initializes the goga project** and **bootstraps the pybuggy test environment** in the
directory where it is invoked. It operates in three modes selected by the CLI arguments:

- **bare** (`pybuggy init`) — interactive onboarding of a fresh project; refused (exit 1) when `.goga/` already
  exists — the same already-initialized guard `goga init` applies;
- **template** (`pybuggy init <tpl> [--ref <git-ref>]`) — scaffold a copier-compatible template project first, then
  run the onboarding session and the pybuggy bootstrap with skip-if-exists gates;
- **upgrade** (`pybuggy init --upgrade [--ref <git-ref>]`) — migrate a previously scaffolded project to a newer
  template version; no onboarding.

The audience is the integrator wiring pybuggy into their project (`goga install pybuggy`), and the consumer's goga
agent.

## CLI surface

- `pybuggy init` — bare onboarding.
- `pybuggy init <tpl>` — template onboarding. `<tpl>` is a local path or a git URL of a copier-compatible template
  project, optionally carrying a `#ref` fragment (`https://host/repo.git#v2`).
- `--ref <git-ref>` — overrides the template ref: beats the URL fragment in template mode; sets the migration target
  in upgrade mode.
- `--upgrade` — template migration only (the template source is read from `.goga/scaffold.yml`).

Flag rules (mirroring `goga init`): `<tpl>` and `--upgrade` are mutually exclusive; `--ref` requires `<tpl>` or
`--upgrade`. Violations print an error message and exit with code 1.

The command stays interactive: the onboarding session (the core goga questions plus the pybuggy block) and the
copier TUI (template questions) require a TTY.

## The onboarding session

`pybuggy init` and a native `goga init -t pybuggy` run the **same** engine session with pybuggy invited. The engine
asks the core goga questions and then the pybuggy block under a heading with the tool name. The block is
**kind-aware**: its first record asks the test kind — `api`, `web`, or `both` (default `api`) — and gates every
downstream survey on it. The declarative block carries only the unconditional records — the kind, the base image,
and the built-image name; every kind-dependent ask is a pybuggy-owned amendment-moment follow-up, run by the
amendment hook right after the engine survey:

- the **api branch** (kind `api` or `both`) — `base_url` (required, a Jinja2 template string) and the optional
  scalar plugin keys, then the specs as one flow: the first spec field by field plus the confirm-gated additional
  specs (`Add another spec?` with its per-field loop), then the autonomy confirms — `Run the api.automate pipeline
  unattended (autonomous mode)?` and `Run the api.patch pipeline unattended (autonomous mode)?` — specs first and
  autonomy last (a confirm-gated repeated group is beyond the declarative records, and the autonomy questions must
  not interleave the spec fields);
- the **web branch** (kind `web` or `both`) — the web minimum: the LLM provider (`openai`/`anthropic`, default
  `openai`; the prompt states that the provider's models write and classify the browser-test steps), the LLM API
  base URL (required; the prompt states that this endpoint serves the provider's models; the answer writes
  `agent.base_url` of web.yml), the
  generation and classification models (required; each prompt states which job the model does), the tested-site
  base URL (optional, a Jinja2 template; the answer writes the top-level `base_url` of web.yml — an empty answer
  leaves the key absent and undocumented), the browser name (a choice of
  `chromium`/`firefox`/`webkit`/`chrome`/`msedge`, default `chromium`), and headless (default yes) — the written
  minimum is the nested layout (the `agent` group, the `browser` group, no `site` group) — then the autonomy
  confirm `Run the web.automate pipeline unattended (autonomous mode)?` (default no), the web minimum first and
  autonomy last, the same closing pattern as the api branch.

The api and web question sets never cross; a `both` session asks both branches in order (api first, web after it).

The session skips three core sections:

- the **language choice** — the pybuggy test runtime is pytest: the language question never appears, and the fixed
  `python` lands in `.goga/config.yml` through the session amendments (see below);
- the **base convention** — a pybuggy session never offers the goga language-convention download, because the engine
  would land it in `.goga/usages/conventions.md` first and the bootstrap's skip-if-exists gate would keep the wrong
  convention. The `conventions` slot is the bootstrap's delivery and always carries the packaged pybuggy test
  convention in a fresh project.
- the **docker image decision** — the engine's `Create Dockerfile?` gate never appears: a pybuggy project always
  carries a Dockerfile. The pybuggy block asks the base image (FROM — the goga-python family hints of the running
  minor tag, newest as the default) and the built-image name (`{project}:latest` from the git origin when
  derivable, a required input otherwise); the fixed path is always `.goga/Dockerfile`.

Session semantics that shape the modes:

- An existing `.goga/config.yml` ends the session immediately — no questions, no tool events, no artifacts.
  Whoever created the config first wins; it is never rewritten.
- In bare mode this case is unreachable through the CLI: the already-initialized guard refuses first.
- In template mode it is the expected path when the template brings its own `.goga/config.yml`: the session returns
  at once and only the bootstrap below runs.
- A failing tool contribution is soft: the engine discards it with a warning naming pybuggy and continues; the
  session still returns 0. This includes a Ctrl-C at the additional-spec or autonomy prompts.

Through the session pybuggy delivers its questions (the kind question, the image inputs, the kind-gated surveys)
and its tool config files — `.goga/tools/pybuggy/api.yml` when the kind is api or both, and
`.goga/tools/pybuggy/web.yml` (the surveyed minimum as active keys) when the kind is web or both. An old
`.goga/tools/pybuggy/config.yml` is not read — pybuggy 2.1 renamed the file to `api.yml` (clean break): rename an
existing `config.yml` by hand. It also buffers the config amendments — the tool's declared intent in the session
answer space:

- `language: python` — the fixed project language: the language question is skipped, so the amendment is the single
  source of the `language` field the generated `.goga/config.yml` requires;
- `build.review.skip: true` — the engine's config mapper does not carry that flag into the generated
  `.goga/config.yml`; the `pybuggy init` bootstrap enforces it afterwards (`ensure_review_skip`);
- the Dockerfile pair — the fixed `.goga/Dockerfile` path plus the answered FROM (the engine's generator writes the
  Dockerfile from exactly this pair) and the answered built-image name;
- the `tools` record `pybuggy: <installed-major.minor>.x` — a quoted string, e.g. `"2.0.x"` (the floating
  x-range pin — a concrete `"2.0"` would pin `==2.0` forever) — merged over whatever
  the core tools question collected, so pybuggy is always recorded in `.goga/config.yml` whatever the answer to
  `Add tools?` was.

Consequence: a native `goga init -t pybuggy` session (without the pybuggy CLI) runs no bootstrap and sets no flag —
add `build.review.skip: true` by hand or run the bootstrap programmatically.

## The pybuggy bootstrap

After the session (bare and template modes only), the command delivers the files the session does not carry:

| Artifact | Gate |
|---|---|
| `.goga/usages/cooks/pybuggy/<stem>.md` — the packaged api usages (`api.md`, `asserts.md`) and the web usage (`pybuggy-web.md`) | kind-gated: the api pair copies only when `api.yml` was written, `pybuggy-web.md` only when `web.yml` was written (a `both` session ships both); template: skip existing (INFO); bare: overwrite |
| `.goga/usages/cooks/pybuggy/sandbox/<stem>.md` — the packaged sandbox capability usages (`sandbox-session.md`, `sandbox-file.md`, `data-operations.md`, `migration-set.md`) | always (kind-neutral); template: skip existing (INFO); bare: overwrite; pre-existing flat copies stay untouched |
| commented example records for the absent members of `.goga/tools/pybuggy/api.yml` | added when the file exists (kind api or both), idempotent |
| commented default records for the absent keys of `.goga/tools/pybuggy/web.yml` in the nested layout — each carrying its prettyplay library default (uncomment to activate the default), agent records at the group's indentation, the `agent.polling` block inside `agent`, browser records as today, no `site` block | added when the file exists (kind web or both), idempotent |
| `.goga/usages/conventions.md` — the `conventions` slot | skip-if-exists in both modes |
| `build.review.skip: true` in `.goga/config.yml` | always enforced, idempotent |
| the pybuggy install block in the project Dockerfile (the config `dockerfile` field, default `.goga/Dockerfile`) — `ENV NPM_CONFIG_PREFIX` + `ENV PATH` (the npm-global preamble), `COPY --chown=goga:goga  . /tmp/project`, `RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project`, `USER goga` | written when the file exists — appended when absent, replacing a previous release's root-wrapped block or single-line install in place; idempotent at the current block; the bulk `goga install` reads the project's own `tools:` pin, so the block carries no version |
| the playwright trailing root section in the project Dockerfile — `USER root` / blank / `RUN playwright install --with-deps <browser>` / blank / `USER goga`, the browser read from the written `web.yml` | when the web config was written — written in place of the install block's closing `USER goga` (the section's own closing `USER goga` ends the Dockerfile), repinned in place on a browser change, relocated when a previous layout left the line inside the install block's root section; idempotent |
| the api usage keys (`pybuggy-api`, `pybuggy-asserts`) and `conventions` with their annotation lines in `.goga/config.yml` (`codemanifest`); the `pybuggy-web` usage key with its annotation line | idempotent — `conventions` always; the api pair only when `api.yml` was written; the `pybuggy-web` key only when `web.yml` was written; the sandbox capability usages are copied as files only — never registered (they may or may not apply to a given cell, and the config usages bind every cell) |
| `conftest.py` at the project root | template: skip existing (INFO); bare: ask, default no |

A Dockerfile missing after the session fails the command with a non-zero exit — pybuggy requires one to carry its
install block. The session always creates the Dockerfile (the amendments deliver the fixed path and the answered
FROM), so the missing-file branch is the unreachable safety net of the mandatory-Dockerfile invariant, not a
declinable outcome of the survey.

### The generated Dockerfile layouts

The bootstrap writes the install block right after the engine's `FROM` stub — kind `api`:

```dockerfile
FROM <base_image>

ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global
ENV PATH=/home/goga/.npm-global/bin:$PATH

COPY --chown=goga:goga  . /tmp/project
RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project

USER goga
```

Kind `web` or `both` — the trailing root section takes over the install block's closing `USER goga` line (its own
closing `USER goga` ends the Dockerfile):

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

The layouts are pinned verbatim (the blank lines and the double space in the `COPY` line included); the `FROM`
value is the session-answered base image and the browser stays dynamic from `web.yml` (`chromium` above is the
default). Re-running the bootstrap over an older layout replaces it in place — never a second block or line.

## Upgrade mode

Only the template migration runs (copier run_update via the `.goga/scaffold.yml` state file); no onboarding prompts
appear, nothing else is written. A template without a persisted answers-file entry leaves `--upgrade` unusable: the
engine reports the missing state file with a non-zero exit, which the command propagates without wrapping. Engine
preconditions (a clean git repository, a git-trackable template, a non-decreasing version) surface as non-zero
exits.

## Programmatic usage (tests/scripts)

`run_init` is the testable entry point: it takes the three CLI values and returns an exit
code. It raises `click.ClickException` on an invalid flag combination (`<tpl>` with
`--upgrade`, or `--ref` without either) — at the CLI boundary click prints the message
and exits 1.
`run_session` and `run_bootstrap` are the seams behind it — stub them with monkeypatch to avoid the TTY and the
filesystem. `resolve_init_mode` is pure and safe to call directly.
