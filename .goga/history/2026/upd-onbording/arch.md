# Architecture Plan — upd-onbording

Task-based prototype architecture for the Dockerfile install-block relayout in the onboarding bootstrap.

## Topic

- Short name: **upd-onbording** — Dockerfile install-block relayout (npm-global preamble, chowned COPY, sudo install, trailing playwright root section)
- Plan path: `.goga/history/2026/upd-onbording/arch.md`
- Task source: `.goga/history/2026/upd-onbording/task.md`

## Implementation Order

1. **`goga_tool_pybuggy/commands/init`** — the only designed cell (**modified**, extend).
   Rationale: its Import providers (`config`, `plugins`, `web`) are untouched by this task, so no leaf-first
   design work is required — the cell's evolved contract is assembled directly. The root facade import set
   (`init_cmd`, `declare_pybuggy_session`, `amend_pybuggy_config`) is unaffected.

No cells are created. One existing cell is modified.

## Artifacts

### Cell: `goga_tool_pybuggy/commands/init` — MODIFIED (extend)

#### CODEMANIFEST — `goga_tool_pybuggy/commands/init/CODEMANIFEST`

Diff against the current file — everything not listed is carried unchanged (header Imports, header Usages,
the other 22 body types, footer).

**1. Header — `Annotations`: reword one sentence**

- OLD: `…the web examples, the pybuggy-web usage copy and registration, and the Dockerfile playwright line only
  when web.yml was written…`
- NEW: `…the web examples, the pybuggy-web usage copy and registration, and the Dockerfile playwright section only
  when web.yml was written…`

**2. Body — replace the whole entry `install_pybuggy(dockerfile_path: Path) -> block:str | None`** (location:
`bootstrap.py`) with the current-state contract:

```yaml
"install_pybuggy(dockerfile_path: Path) -> block:str | None":
  location: bootstrap.py
  annotations: |
    Write the pybuggy-install block to the consumer Dockerfile — the default-user project-copy install step: put
    the goga user's npm-global bin directory on the image PATH, copy the project into the image owned by the goga
    user, run the bulk goga install from the copied project as the image's default user elevating through sudo
    (which reads the tools record of its .goga/config.yml — the session amendment pins pybuggy there), clean the
    copy up, return to the goga user — so the consumer's test image carries pybuggy installed with the permissions
    it needs and a npm-global tree usable by the goga user.

    `dockerfile_path`: path to the consumer Dockerfile.
    `block`: the written install block; None when nothing was written.

    Algorithm:
    1. No-op (return None) when the Dockerfile does not exist — never create the file here.
    2. No-op (return None) when the install block's RUN step is already present — the block keys on its install
       RUN line, so a trailing playwright section does not defeat idempotency.
    3. When the previous release's root-wrapped block is present (its root-user opening over the project copy, the
       plain bulk-install RUN without the sudo elevation, and its closing goga-user line — a playwright line riding
       inside included): replace the whole extent in place with the block — the ENV preamble takes the old block's
       position, the separation from the engine's FROM stub preserved. Write the file back; log INFO; return the
       block.
    4. When a single-line install step of a previous release is present (the RUN goga install pybuggy prefix, any
       pin shape): replace it in place with the block — never join a second install step. Write the file back;
       log INFO; return the block.
    5. Otherwise ensure the content ends with a newline, append the block separated by exactly one blank line
       from the preceding content, write the file back; log INFO; return the block.

    Requirements:
    - The block layout is pinned verbatim — blank lines and the copy-line double space included. In order:
      ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global; ENV PATH=/home/goga/.npm-global/bin:$PATH; blank line;
      COPY --chown=goga:goga  . /tmp/project (two spaces after the chown pair);
      RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project; blank line; USER goga.
    - The install runs as the image's default user elevating through sudo — no root-user wrap around the
      install step; the copied project files belong to the goga user.
    - The block installs pybuggy over the copied project through the bulk goga installer — the version comes from
      the project's own tools record, never from a Dockerfile pin.
    - The existing Dockerfile content is preserved; the install block is the only thing this step ever writes —
      appended when absent, replacing a previous release's root-wrapped block or single-line install in place.
    - Idempotent at the current block within a single Dockerfile.

    Constraints:
    - Do not create the Dockerfile when absent — only augment an existing one.
    - Do not normalize the pinned layout — the blank-line spacing and the copy-line spacing are part of the
      contract.
    - Do not derive or pin a version — the project config tools record is the single version source.

    Use `conventions` for logging and testing.
```

**3. Body — replace the whole entry `install_playwright`** — the signature key changes its return label
(`line` → `section`), location: `bootstrap.py`:

```yaml
"install_playwright(dockerfile_path: Path) -> section:str | None":
  location: bootstrap.py
  annotations: |
    Write the playwright browser-install section to the consumer Dockerfile as its own trailing root section —
    the web-kind environment step (browser binaries are an environment requirement). The section takes over the
    install block's closing goga-user line: --with-deps installs OS packages, so the RUN must sit between its
    own root-user open and close — the block's closing USER goga line is replaced by the section, whose own
    closing USER goga ends the Dockerfile.

    `dockerfile_path`: path to the consumer Dockerfile.
    `section`: the written trailing section; None when nothing was written.

    Algorithm:
    1. No-op (return None) when the Dockerfile does not exist — never create the file here.
    2. Read the browser name leniently from the written web.yml (the browser.name key); an absent or unreadable
       document or key is a no-op with a WARNING.
    3. When a playwright install line is already present (the RUN playwright install prefix): return None when it
       equals the current form and already sits at its target position — inside the trailing root section, or
       anywhere when no install block exists; otherwise remove it together with its previous trailing-root-section
       scaffold when present — a line left inside the previous layout's install-block root section is relocated,
       a different browser is repinned — never joined by a second line, never a duplicated root-user opening.
    4. Replace the install block's closing goga-user line with the trailing root section — the blank line before
       the section is the blank line that preceded the replaced line; with no install block (the defensive path)
       ensure the content ends with a newline and append the section at the end of the file. Write the file
       back; log INFO; return the section.

    Requirements:
    - The section installs the browsers of the surveyed browser name with their dependencies, executed as the
      root user in its own trailing section that takes over the install block's closing goga-user line.
    - The section layout is pinned verbatim: USER root; blank line; RUN playwright install --with-deps <browser>;
      blank line; USER goga.
    - The composed web layout is pinned verbatim: the install block's RUN step, one blank line, then the section —
      exactly one closing USER goga at the end of the Dockerfile, none between the install RUN and the section's
      USER root.
    - The existing Dockerfile content is preserved — the section is the only thing this step ever writes;
      written in place of the block's closing USER goga when absent, relocated or repinned in place when a
      previous form or position differs.
    - Idempotent at the current browser and position within a single Dockerfile.

    Constraints:
    - Do not create the Dockerfile when absent — only augment an existing one.
    - Do not hardcode the browser — it is read from the written web config.

    Use `ruamel-yaml` for the lenient read. Use `conventions` for logging and testing.
```

**4. Body — `run_bootstrap(template_mode: bool) -> exit_code:int`: three fragments**

- Step 6
  - OLD: `…then augment it via \`install_pybuggy\` — the root-user install block; idempotent; a no-op when the
    file is absent.`
  - NEW: `…then augment it via \`install_pybuggy\` — the install block (the npm-global ENV preamble, the goga-owned
    project copy, the sudo-elevated bulk install, the closing goga-user line); idempotent; a no-op when the file
    is absent.`
- Step 6c
  - OLD: `…augment the Dockerfile via \`install_playwright\` (the browser comes from the written web config; the
    line lands inside the install block's root section).`
  - NEW: `…augment the Dockerfile via \`install_playwright\` (the browser comes from the written web config; the
    section lands as its own trailing root section replacing the install block's closing goga-user line — its
    own closing USER goga ends the Dockerfile).`
- Requirements bullet
  - OLD: `…and the Dockerfile carries the playwright install line inside the install block's root section.`
  - NEW: `…and the Dockerfile carries the playwright install section as its own trailing root section in place of
    the install block's closing USER goga.`

**5. Footer — unchanged** (Author: Goga; CreatedAt: 01/10/26; Description still accurate).

#### `.usages/init.md` — `goga_tool_pybuggy/commands/init/.usages/init.md` — MODIFIED

Replace two rows of the bootstrap artifact table:

- OLD (install block row):
  `| the pybuggy install block in the project Dockerfile (the config \`dockerfile\` field, default \`.goga/Dockerfile\`) — \`USER root\` / \`COPY . /tmp/project\` / \`RUN cd /tmp/project && goga install && rm -rf /tmp/project\` / \`USER goga\` | written when the file exists — appended when absent, replacing a previous release's single-line install in place; idempotent at the current block; the bulk \`goga install\` reads the project's own \`tools:\` pin, so the block carries no version |`
- NEW (install block row):
  `| the pybuggy install block in the project Dockerfile (the config \`dockerfile\` field, default \`.goga/Dockerfile\`) — \`ENV NPM_CONFIG_PREFIX\` + \`ENV PATH\` (the npm-global preamble), \`COPY --chown=goga:goga  . /tmp/project\`, \`RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project\`, \`USER goga\` | written when the file exists — appended when absent, replacing a previous release's root-wrapped block or single-line install in place; idempotent at the current block; the bulk \`goga install\` reads the project's own \`tools:\` pin, so the block carries no version |`
- OLD (playwright row):
  `| the playwright browser-install RUN line in the project Dockerfile — \`RUN playwright install --with-deps <browser>\`, the browser read from the written \`web.yml\` | when the web config was written — inserted inside the install block's root section (before its \`USER goga\`), repinned in place on a browser change, relocated when a previous layout left it outside the root section; idempotent |`
- NEW (playwright row):
  `| the playwright trailing root section in the project Dockerfile — \`USER root\` / blank / \`RUN playwright install --with-deps <browser>\` / blank / \`USER goga\`, the browser read from the written \`web.yml\` | when the web config was written — written in place of the install block's closing \`USER goga\` (the section's own closing \`USER goga\` ends the Dockerfile), repinned in place on a browser change, relocated when a previous layout left the line inside the install block's root section; idempotent |`

Add a new subsection after the table (before "## Upgrade mode"):

````md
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
````

#### `.usages/install.md` — `goga_tool_pybuggy/lifecycle/.usages/install.md` — MODIFIED (light, conditional)

Reword one side-effects bullet:

- OLD: `- Writes into the npm global tree and the user's home (skills); needs npm-global write rights for the
  running user.`
- NEW: `- Writes into the npm global tree (the user's npm-global prefix — the generated Dockerfile points
  \`NPM_CONFIG_PREFIX\` at \`/home/goga/.npm-global\`, putting its \`bin\` on the image PATH) and the user's home
  (skills); needs npm-global write rights for the running user.`

The lifecycle CODEMANIFEST is untouched — its "browser binaries stay an image concern" annotation remains
accurate for the new layout.

### Mirror artifacts (outside the plan's artifact scope — listed for the apply stage)

Not CODEMANIFEST/`.usages` artifacts; they move in lockstep during implementation:

| Mirror | Path | Functional change |
|---|---|---|
| Docs | `docs/getting-started.md` | bootstrap table rows + layout prose → the new pinned layouts (api fence, web trailing section) |
| Docs | `docs/cli/init.md` | bootstrap table rows, "The install block…" prose paragraph, exit-codes/behavior notes → new layout wording |
| Tests | `tests/commands/init/test_bootstrap.py` | layout assertions for both kinds; migration cases (root-wrapped block, legacy single-line, playwright line inside the old root section, browser repin); idempotency (double run) |
| Tests | `tests/commands/init/test_init.py` | generated-artifact expectations → the pinned layouts |
| Tests | `tests/commands/init/test_init_integration.py` | end-to-end Dockerfile expectations → the pinned layouts |
| Implementation | `goga_tool_pybuggy/commands/init/bootstrap.py` | bound by the contract above: the pinned block lines, the new install RUN-line key, the explicit legacy root-wrapped matcher, the legacy single-line prefix matcher, `_root_section_anchor` resolved at the install block's closing `USER goga` (the section replaces that line) |

## Dependency Map

Unchanged by this task — no new or removed Imports:

```
goga_tool_pybuggy/config ──(SpecEntry, GitEntry; usages: configuration, autonomy)──┐
goga_tool_pybuggy/plugins ──(PluginConfigKeys, WebConfigKeys)──────────────────────┼──> goga_tool_pybuggy/commands/init
goga_tool_pybuggy/web ──(usage: pybuggy-web)───────────────────────────────────────┘
                                              │
                                              ├──(init_cmd, declare_pybuggy_session, amend_pybuggy_config;
                                              │    usages: init, config-build)──> goga_tool_pybuggy (root facade)
                                              └── internal: run_bootstrap → install_pybuggy, install_playwright
```

No cycles: leaves (`config`, `plugins`, `web`) → `commands/init` → root facade.

## Verification Checklist

After implementing each artifact:

- **CODEMANIFEST (`commands/init`)**: `goga lint` clean (27 cells / 0 errors); the three entries read exactly as
  this plan's current-state contracts; the header Imports/Usages, the other 22 body types, and the footer are
  byte-unchanged.
- **`.usages/init.md`**: the two table rows match the new layout; both fences byte-match the pinned templates —
  the double space in `COPY --chown=goga:goga  . /tmp/project` and every blank line included; the "inside the
  install block's root section" wording is gone.
- **`.usages/install.md` (lifecycle)**: the npm-global bullet aligns with the ENV preamble; nothing else changes.
- **Docs mirrors**: both pages carry the pinned layouts; no stale root-wrap/inside-root-section wording remains;
  cross-references stay valid.
- **Tests**: kind-gated layout assertions (api → the pinned API layout; web/both → the pinned WEB layout
  byte-exact — a single closing `USER goga` — with `browser.name` from `web.yml`); migration — a root-wrapped
  legacy block replaced in place (one block, no duplicate RUN lines), a
  legacy single-line install replaced in place, a playwright line inside the old root section relocated, a
  different browser repinned; idempotency — a second bootstrap run changes nothing.
- **Commands**: `pytest tests/ -x` green; `ruff check` clean; `goga lint` clean.
- **Acceptance criteria** (from the analysis, all covered by this plan): exact pinned layouts per kind; dynamic
  browser; in-place legacy replacement; relocation/repin; lockstep mirrors.
