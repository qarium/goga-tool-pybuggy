# Update the generated Dockerfiles for API and WEB projects (onboarding bootstrap install block)

## Current State

One project Dockerfile per initialized project — the fixed `.goga/Dockerfile` path (or the config
`dockerfile` field answer). The engine (the external goga package) writes only the
`FROM <base_image>` stub during the onboarding session. Then this repo's bootstrap
(`goga_tool_pybuggy/commands/init/bootstrap.py`) augments it:

- `install_pybuggy()` appends — or replaces in place, for a legacy single-line
  `RUN goga install pybuggy …` shape — the install block:

  ```dockerfile
  USER root
  COPY . /tmp/project
  RUN cd /tmp/project && goga install && rm -rf /tmp/project
  USER goga
  ```

- `install_playwright()` — the web kind only, gated by the written `web.yml` — inserts
  `RUN playwright install --with-deps <browser>` immediately before the install block's closing
  `USER goga` (inside its root section); the browser is read leniently from
  `.goga/tools/pybuggy/web.yml`.

The layout is mirrored today in `goga_tool_pybuggy/commands/init/CODEMANIFEST` (the
`install_pybuggy` / `install_playwright` contracts), `commands/init/.usages/init.md`,
`docs/getting-started.md`, `docs/cli/init.md`, and three test modules
(`tests/commands/init/test_bootstrap.py`, `test_init.py`, `test_init_integration.py`).

What is unsatisfactory in the current layout:

- no npm global prefix environment — the goga user's npm global bin directory is not on `PATH`
  in the image;
- the copied project files are owned by root (`COPY . /tmp/project`);
- the bulk install runs as root (the `USER root` wrap) instead of the default user elevating
  through sudo (`goga install --sudo`);
- the playwright install rides inside the install block's root section as a bare line, not as
  its own trailing root section.

## Description

Update the Dockerfile layout the onboarding bootstrap writes, to the pinned target layouts.

**API layout** (kind = api):

```dockerfile
FROM qarium/goga-python-3.14:2.1

ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global
ENV PATH=/home/goga/.npm-global/bin:$PATH

COPY --chown=goga:goga  . /tmp/project
RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project

USER goga
```

**WEB layout** (kind = web or both):

```dockerfile
FROM qarium/goga-python-3.14:2.1

ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global
ENV PATH=/home/goga/.npm-global/bin:$PATH

COPY --chown=goga:goga  . /tmp/project
RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project

USER root

RUN playwright install --with-deps chromium

USER goga
```

The target layouts are pinned verbatim from the user-provided template — the blank-line
spacing and the double space in `COPY --chown=goga:goga  . /tmp/project` included — that text is
the source of truth for the exact generated shape. The `FROM` line carries the session-answered
base image (the example value is the current default hint); the playwright browser stays
dynamic from the written `web.yml` (`browser.name`; `chromium` in the example is the default).

Semantics of each delta:

1. **npm-global ENV preamble** — `NPM_CONFIG_PREFIX` and `PATH` are part of the block
   `install_pybuggy` writes (right after the engine's `FROM` stub), putting the goga user's npm
   global bin directory on `PATH`.
2. **`COPY --chown=goga:goga`** — the copied project files belong to the goga user, not root.
3. **`goga install --sudo`** — the bulk install runs as the image's default user elevating
   through sudo; the `USER root` wrap around the install step is removed.
4. **Playwright root section** — `install_playwright` writes its own trailing section
   (`USER root` / blank / `RUN playwright install --with-deps <browser>` / blank /
   `USER goga`) after the install block's closing `USER goga`, instead of a line inside the
   install block.

Migration and idempotency: re-running the bootstrap over a Dockerfile carrying the current
root-wrapped block, a legacy single-line `RUN goga install pybuggy …` install, or a playwright
line inside the install block's root section, replaces / repins / relocates them in place to
the new layout — never joins a second install block or a second playwright line. The install
RUN line key itself changes (`goga install --sudo` vs `goga install`), so the current
`_INSTALL_RUN_LINE` presence check no longer detects the old block — the legacy root-wrapped
shape needs an explicit matcher, in addition to the new run-line key.

## Scope

**In scope:**

- `goga_tool_pybuggy/commands/init/bootstrap.py` — the new install block (the ENV preamble,
  `--chown` COPY, `--sudo` RUN line, closing `USER goga`; the block/run-line/legacy matcher
  constants), `install_pybuggy()`, `install_playwright()` (the trailing root section),
  `_root_section_anchor()` and the related matcher/anchor logic
- `goga_tool_pybuggy/commands/init/CODEMANIFEST` — the `install_pybuggy` / `install_playwright`
  contracts and the bootstrap orchestration annotations describing the block, in lockstep
- `goga_tool_pybuggy/commands/init/.usages/init.md` — the cell usage mirror
- `docs/getting-started.md` and `docs/cli/init.md` — the generated-artifact documentation
  mirrors
- `tests/commands/init/test_bootstrap.py`, `test_init.py`, `test_init_integration.py` — the
  layout, migration, and idempotency assertions
- a light mirror where wording requires: `goga_tool_pybuggy/lifecycle/.usages/install.md` (its
  "browser binaries stay a Dockerfile concern" and npm-global notes)

**Out of scope:**

- the engine's `FROM <base_image>` stub write (the external goga package — not this repo)
- the session question block and the base image hints / defaults (`commands/init/session.py` —
  unchanged)
- the content shapes of `api.yml` / `web.yml` / `config.yml`
- `conftest.py`, the conventions slot, usages registration
- the `--upgrade` migration mode (`Scaffold().upgrade` — engine-side)

## Acceptance Criteria

- `pybuggy init` in a fresh project with kind = api produces the API Dockerfile layout exactly
  as pinned above.
- `pybuggy init` with kind = web or both produces the WEB layout — the trailing root section
  carries the surveyed `browser.name` from `web.yml`.
- Re-running the bootstrap over a Dockerfile with the current root-wrapped block replaces it in
  place with the new layout (one install block, no duplicated RUN lines).
- A legacy single-line `RUN goga install pybuggy …` install is still replaced in place (the
  existing behavior preserved).
- A playwright line left inside the install block's root section (the previous layout) or pinned
  to a different browser is relocated / repinned into the new trailing section.
- All existing test modules updated; the full suite passes (`pytest tests/ -x`); `ruff check`
  clean; `goga lint` clean (27 cells / 0 errors).
- CODEMANIFEST, `.usages/init.md`, and both docs pages reflect the new layout — the mirrors
  move in lockstep.

## Stack

- **Frameworks:** none — pure stdlib text manipulation in the existing cell
- **Libraries:** click (the CLI wrapper — unchanged), ruamel-yaml (round-trip YAML — unchanged),
  prettyplay (the web defaults — unchanged)
- **Infrastructure:** none — Dockerfiles are generated text; docker is not a code dependency

## External Dependencies

No new external dependencies — the existing cell usages cover everything:

| Component | Usage file | Status |
|-----------|------------|--------|
| click | `.goga/usages/cooks/click.md` | existing |
| ruamel-yaml | `.goga/usages/cooks/ruamel-yaml.md` | existing |
| prettyplay | `.goga/usages/cooks/prettyplay.md` | existing |
| goga-onboarding | `.goga/usages/github/goga/onboarding/onboarding-usage.md` | existing (synced) |
| goga-onboarding-generator | `.goga/usages/github/goga/onboarding/generator/artifact-generation.md` | existing (synced) |

Synced usage files are managed by `goga usages sync` — reference them read-only. Never create or
update them in the task.

## Risks and Constraints

- **Idempotency key shift:** the new install RUN line (`goga install --sudo`) no longer
  string-matches the current block's RUN line, so the `_INSTALL_RUN_LINE` presence check alone
  would treat an old block as absent and append a second block — the legacy root-wrapped block
  shape must be explicitly matched and replaced in place.
- **Playwright anchor shift:** the anchor moves from before the install block's closing
  `USER goga` to after it; the relocation / repin logic must handle a line left inside the old
  root section.
- **`goga install --sudo` availability:** the flag is an engine CLI concern; the generated
  Dockerfile only carries the text — this repo cannot verify the flag's behavior, only that the
  text matches the pinned template.
- **Layout pinning:** the blank lines and the double space in the COPY line are pinned verbatim
  from the user-provided template — do not silently normalize them.
- **Mirror drift:** the docs, CODEMANIFEST, usages, and tests must move in lockstep — the
  project's lint / accept gates check these.

## Scope Estimate

Single task — one cell (`goga_tool_pybuggy/commands/init`) plus its mirrors; no decomposition.

## Existing Architecture

- **Affected cell:** `goga_tool_pybuggy/commands/init` — the routines `install_pybuggy`,
  `install_playwright`, `_root_section_anchor` and the module-level block constants
- **Orchestration:** `commands/init/init.py::run_bootstrap` — the step order is unchanged (the
  install block write, then the web-kind gated playwright section)
- **Engine boundary:** the onboarding session (the engine package) writes the `FROM` stub and
  the tool configs; the bootstrap augments the artifacts afterwards. The engine is a read-only
  dependency — this task never touches it.
- **Mirrors:** the block layout is textually mirrored in the cell's CODEMANIFEST annotations,
  `.usages/init.md`, `docs/getting-started.md`, `docs/cli/init.md`, and three test modules.
- **Conditional light mirror:** `goga_tool_pybuggy/lifecycle/.usages/install.md` — its
  "browser binaries stay a Dockerfile concern" and npm-global wordings, touched only when
  the wording requires.

## Notes

- The task source is the user-provided target Dockerfile content — the topic's ADR / PRD / TODO
  inputs did not exist, so the formulation ran from the user's answers in the specify-stage
  dialog.
- The kinds gate the layout: api → no playwright section; web or both → the trailing playwright
  root section (gated by the written `web.yml`, exactly the current `_register_web_kind` gate).
- The analogous previous change `fix-dockerfile-install-block` (commit 9555e15,
  `.goga/history/2026/fix-dockerfile-install-block/`) is the reference precedent for scope and
  mirror discipline.
- The base image in the examples (`qarium/goga-python-3.14:2.1`) is the current default hint (the
  newest family member plus the runtime minor tag) — it remains session-answered, never
  hardcoded.