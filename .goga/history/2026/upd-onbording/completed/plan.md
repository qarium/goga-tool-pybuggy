# Plan: `upd-onbording` — Dockerfile install-block relayout in the onboarding bootstrap

> Source design: `.goga/history/2026/upd-onbording/design.md` (finalized — design-review remarks applied).
> The contract edits the design prescribes are **already applied** to `goga_tool_pybuggy/commands/init/CODEMANIFEST`
> and both usage mirrors (`commands/init/.usages/init.md`, `lifecycle/.usages/install.md`) — the implementation
> moves the code, the tests, and the docs to that contract.

## Purpose

The onboarding bootstrap (`goga_tool_pybuggy/commands/init`) must write the pinned **API** and **WEB**
Dockerfile layouts instead of the current root-wrapped install block: the npm-global ENV preamble, the
goga-owned project copy (`COPY --chown=goga:goga  . /tmp/project` — two spaces after the chown pair), the
sudo-elevated bulk install (`RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project`), the closing
`USER goga` — and, for the web kind, the playwright browser install as its own trailing root section
(`USER root` / blank / `RUN playwright install --with-deps <browser>` / blank / `USER goga`) that takes over
the install block's closing `USER goga`. Previous-release shapes (the root-wrapped block, the legacy
single-line install, a playwright line riding inside the old root section, a different browser) migrate in
place — never a second install block or playwright line, never a duplicated `USER root`.

Gaps: both writers still emit the old layout; every layout assertion in the three test modules and every
docs mirror still pins the old shape; the install RUN-line idempotency key itself changes with the relayout,
so the legacy block needs an explicit matcher or a second block gets appended over the old one.

Strategy: one **atomic TDD task** moves the writers (constants + algorithms + docstrings) and the full test
realignment together — the layout change breaks the old tests across all three modules simultaneously, so
they cannot ride separate tasks (task.md's own estimate: single task, one cell plus its mirrors). Then the
documentation mirrors move in lockstep, then a final verification pass over the gates and the commit.

## Context

### Contract Surface

**Entity: `install_pybuggy(dockerfile_path: Path) -> block: str | None`**
- Type: `function` (Routine)
- Declared `location`: `bootstrap.py` (cell `goga_tool_pybuggy/commands/init`)
- Facade obligation: importable from `goga_tool_pybuggy.commands.init` — the cell `__all__` (25 names) is
  unchanged, the name stays listed
- Mutations: none
- Semantic requirements (from the applied contract):
  - Writes the default-user project-copy install block: the npm-global ENV preamble → the goga-owned COPY →
    the `--sudo` bulk install → the cleanup → the closing `USER goga`
  - Algorithm (5 steps): no-op when the Dockerfile is absent (never create); no-op when the current `--sudo`
    install RUN line is present (the idempotency key — a trailing playwright section cannot defeat it);
    replace the previous release's root-wrapped extent in place (a riding playwright line included);
    replace a legacy single-line install in place (any pin shape); otherwise append separated by exactly one
    blank line after a trailing-newline fix
  - Requirements: the block layout pinned verbatim (blank lines and the COPY double space included); the
    install runs as the image's default user elevating through sudo — no root-user wrap; the version comes
    from the project's own `tools:` record, never from a Dockerfile pin; the existing content preserved;
    idempotent at the current block
  - Constraints: do not create the Dockerfile when absent; do not normalize the pinned layout; do not derive
    or pin a version
- Imported dependencies: none at the type level (pure text transformation; stdlib `re` / `logging` / `pathlib`)
- Annotation context: `conventions` for logging and testing

**Entity: `install_playwright(dockerfile_path: Path) -> section: str | None`**
- Type: `function` (Routine) — the return label changed: `line` → `section`
- Declared `location`: `bootstrap.py`
- Facade obligation: importable from `goga_tool_pybuggy.commands.init` — unchanged listing
- Mutations: none
- Semantic requirements (from the applied contract):
  - Writes the playwright browser install as its own trailing root section (`USER root` / blank /
    `RUN playwright install --with-deps <browser>` / blank / `USER goga`) that replaces the install block's
    closing `USER goga`; the section's own closing `USER goga` ends the Dockerfile
  - Algorithm (5 steps): no-op when the Dockerfile is absent (never create); read the browser name leniently
    from the written `web.yml` (absent / unreadable / keyless → WARNING no-op); when a playwright install
    line already exists — return None when it equals the current form and sits at its target position
    (inside the trailing root section, or anywhere when no install block exists), otherwise remove it
    together with its previous trailing-root-section scaffold when present (a line stranded inside the
    previous layout's install-block root section is relocated, a different browser is repinned); replace the
    install block's closing `USER goga` with the section (the defensive path, no install block: ensure the
    trailing newline and append at the end); write back, INFO log, return the section
  - Requirements: `--with-deps` installs OS packages, so the RUN sits between its own root-user open and
    close; the composed web layout pinned verbatim — exactly one closing `USER goga` at the end of the
    Dockerfile, none between the install RUN and the section's `USER root`; the existing content preserved;
    idempotent at the current browser and position
  - Constraints: do not create the Dockerfile when absent; do not hardcode the browser — it is read from the
    written web config
- Imported dependencies: none at the type level; the `ruamel-yaml` practice drives the lenient read
- Annotation context: `ruamel-yaml` for the lenient read; `conventions` for logging and testing

**Entity: `run_bootstrap(template_mode: bool) -> exit_code: int`**
- Type: `function` (orchestration routine)
- Declared `location`: `init.py`
- Facade obligation: importable from `goga_tool_pybuggy.commands.init` — unchanged listing
- Mutations: none
- Semantic requirements: **annotations-only change** — steps 6 / 6c and the web-kind Requirements bullet
  already describe the new artifacts (the install block: npm-global ENV preamble, goga-owned copy,
  sudo-elevated bulk install, closing goga-user line; the trailing root section in place of the block's
  closing `USER goga`). The code path (resolve path → `install_pybuggy` → web-gated `_register_web_kind` →
  `install_playwright`), the mandatory-Dockerfile invariant, and the error wrap
  `(OSError, YAMLError, ValueError)` → ERROR log + exit 1 are unchanged
- The implementation delta is **docstring-only mirrors** (see Task 2)
- Annotation context: `click` (the bare-mode gates — unchanged)

**Internal (non-contract) helpers in `bootstrap.py`** — allowed within the cell boundary:
- `_read_surveyed_browser_name()` — unchanged (the lenient ruamel read of cwd-relative
  `.goga/tools/pybuggy/web.yml`)
- `_root_section_anchor(lines)` — signature unchanged; **constant-driven**: it keys on
  `_INSTALL_RUN_LINE`, so the constant's new value flows through with no contract text of its own
- `_playwright_section(browser)` — the new private builder for the pinned section text
- the module-level constants (the verbatim set in Task 2)

### Re-exports

- None affected. No `->Name: {}` blocks change. The root facade import set (`init_cmd`,
  `declare_pybuggy_session`, `amend_pybuggy_config` — module-level imports in `cli.py` / `reg_hooks.py`) is
  unaffected; the root facade `__all__` (8 names) and the cell facade `__all__` (25 names) are
  byte-unchanged.

### Usages Context

- **`conventions`** (`.goga/usages/conventions.md`) — the mandatory project-wide Python practice: relative
  intra-package imports; stdlib `logging` with `extra={...}` and lowercase stable event names; Google
  docstrings; type hints; one blank line between logical blocks; pytest / ruff / pytest-cov gates; tests
  mirror the source structure; `tmp_path` file I/O; `@pytest.mark.parametrize` boundary tests; mocks only at
  external boundaries. Referenced by both changed routines for logging and testing. → the source of the
  Mandatory Rules below.
- **`ruamel-yaml`** (`.goga/usages/cooks/ruamel-yaml.md`) — round-trip and lenient YAML loading;
  `install_playwright`'s lenient `web.yml` browser read (`YAML().load` guarded by `YAMLError` → `None`
  browser → WARNING no-op) — the unchanged pattern.
- **`click`** (`.goga/usages/cooks/click.md`) — the CLI wrapper and the bare-mode confirmation gates —
  unchanged; no CLI surface delta in this task.
- The remaining connected practices (`prettyplay`, `goga-scaffold`, the `goga-onboarding` family) are
  referenced only by unchanged entities — untouched by this plan, none orphaned by the change.

### Imported Usages

- `configuration`, `autonomy` from `goga_tool_pybuggy/config` (`{from_path}/.usages/{name}.md`) and
  `pybuggy-web` from `goga_tool_pybuggy/web` — consumed by the session-side entities only; unchanged by this
  task (no new imported-practice dependencies, none removed; the files are verified present).

### Local Usages

- `goga_tool_pybuggy/commands/init/.usages/init.md` — **current** (already carries the two new
  bootstrap-table rows and the "The generated Dockerfile layouts" subsection with both pinned fences;
  applied with the manifest). No work — verified in Task 4.
- `goga_tool_pybuggy/lifecycle/.usages/install.md` — **current** (the npm-global bullet names
  `NPM_CONFIG_PREFIX` and the image `PATH`; "browser binaries … stay a Dockerfile concern" remains true for
  the trailing root section). No work.
- `goga_tool_pybuggy/.usages/assembly.md` — **outdated, one phrase** (line ~186: "…`build.review.skip`,
  Dockerfile install line, root conftest"). Update (user-approved): "Dockerfile install line" → "Dockerfile
  install block and playwright section". → Task 3.

No new `.usages/` files anywhere — the change stays inside existing functional domains.

### External Dependencies

- **`goga`** (>=2.1,<2.2) — the onboarding engine; a read-only dependency, installed for the editable test
  install (PyPI reachable; the repo's git tags — latest `v3.0.4` — let setuptools-scm resolve the version)
- **pytest** (>=9.0), **pytest-cov** (>=5.0), **ruff** (>=0.15.0) — the test/lint toolchain, already declared
  in `[project.optional-dependencies] test`
- **ruamel-yaml**, **click**, **prettyplay**, **jinja2**, **allure-pytest** — existing runtime/test
  dependencies, unchanged
- No new external dependencies.

## Facts

- The applied contract state is **on disk but uncommitted**: `goga_tool_pybuggy/commands/init/CODEMANIFEST`
  (M), `commands/init/.usages/init.md` (M), `lifecycle/.usages/install.md` (M) — Task 1 commits this baseline
  on the `upd-onbording` branch.
- `goga lint` is clean today: 27 cells / 0 errors.
- `bootstrap.py` today (the old layout): `_INSTALL_RUN_LINE` without `--sudo` and `_INSTALL_BLOCK` as the
  root-wrapped 4-line block (the module constants, lines ~24–25); `install_pybuggy` (lines ~422–467) appends
  or replaces that block; the `_INSTALL_LINE` regex (line ~32) and the `_PLAYWRIGHT_LINE` regex (line ~37)
  carry over unchanged; `_read_surveyed_browser_name` (lines ~470–493) is unchanged; `_root_section_anchor`
  (lines ~496–512) keys on `_INSTALL_RUN_LINE` — constant-driven, signature unchanged; `install_playwright`
  (lines ~514–576) inserts a bare line before the closing `USER goga`.
- `init.py` orchestration is unchanged; its `run_bootstrap` docstring says "the playwright line (3b, 6b,
  6c)" and `_register_web_kind`'s docstring says "pin the playwright install line" with the `dockerfile`
  Arg "receiving the playwright line" — the docstring-only mirrors needed.
- Old-layout assertions across the three test modules: `test_bootstrap.py` — the `_INSTALL_BLOCK` constant
  (line ~48) + `TestInstallPybuggy` (5 tests) + `TestInstallPlaywright` (3 tests); `test_init.py` —
  `_INSTALL_BLOCK` (line ~36) + `_PLAYWRIGHT_LINE` (lines ~44–45) + the endswith/structural assertions (api
  `endswith(_INSTALL_BLOCK + "\n")`, web `endswith(f"{_PLAYWRIGHT_LINE}\nUSER goga\n")`, the firefox
  variant, the `"USER root\nCOPY . /tmp/project\n"` markers); `test_init_integration.py` — `_INSTALL_BLOCK`
  (line ~22) + the api-kind endswith (line ~190) + the web-kind structural markers (lines ~304–309 with the
  "playwright line rides inside the root section" comments).
- `tests/commands/init/conftest.py` doubles/fixtures (`DeclarationRecorder`, `ContributionRecorder`,
  `ExitRecorder`, `SeamRecorder`, `ScriptedTTY`, `scripted_tty`) — unchanged by this plan.
- Docs mirrors today: `docs/getting-started.md` bootstrap-table rows (lines ~98–99);
  `docs/cli/init.md` — "the playwright line" (line ~128), the table rows (~140–141), the install-block prose
  (~145–152, carrying the keep-worthy "the bulk `goga install` reads the `tools:` record … single version
  source" and custom-`dockerfile`-path sentences).
- No `.venv` exists in the repo; the system `python3` is 3.12 (compatible with the py310+ constraint);
  `.venv/` is already git-ignored (`.gitignore` line 156).
- The pinned layouts are byte-constraints: the double space in `COPY --chown=goga:goga  . /tmp/project` and
  every blank line are contractual; the `goga install --sudo` availability is an engine CLI concern — this
  repo only carries the text.
- Design decisions (user-confirmed): **D1** — separation preservation on in-place replacement: the legacy
  extent is replaced byte-exactly and the separation that exists stays as-is (legacy files carry none);
  exactly one blank line is inserted only on the fresh append. **D2** — scaffold removal
  `[USER root, blank, RUN playwright, blank]` keeps the closing `USER goga`: the file returns to the API
  layout, and the anchor write re-creates the section — byte-exact repins with exactly one closing
  `USER goga`, never a duplicated `USER root`.

## Gap Analysis

- **Behavioral mismatches** (the whole delta): `install_pybuggy` writes the old root-wrapped block and keys
  idempotency on the old RUN line; `install_playwright` inserts a bare line inside the old root section
  instead of writing the trailing root section; no legacy root-wrapped matcher exists (the headline risk —
  without it, the new RUN-line gate would treat the old block as absent and append a second block over it).
- **Constants gap**: no `_LEGACY_ROOT_BLOCK`, no `_playwright_section` builder; `_INSTALL_RUN_LINE` lacks
  `--sudo`; `_INSTALL_BLOCK` is the old 4-line shape.
- **Docstring drift**: both writers' docstrings + the two `init.py` docstrings describe the old artifacts.
- **Test coverage gaps**: every layout assertion in the three modules pins the old shape (all break); the
  design's 11 scenarios — fresh api/web composition, legacy root-wrapped migration (incl. the riding
  playwright line), stale single-line migration, newline/blank separation, browser repin, relocation, noop
  paths, version independence, empty Dockerfile, the `run_bootstrap`-level composition — are new or rewritten
  expectations.
- **Docs mirrors outdated**: the two pages' rows/prose carry the old layout; `assembly.md` ~186 carries
  "Dockerfile install line".
- **Missing contract entities / facade exposure / location mismatches**: none — the contract is complete
  and applied; the implementation only moves toward it.
- **Existing code reused as-is**: `_read_surveyed_browser_name`, `_INSTALL_LINE`, `_PLAYWRIGHT_LINE`,
  `_root_section_anchor` (structure), the conftest doubles, the `_seed_*` helpers, `run_bootstrap`'s
  orchestration.

## Mandatory Rules

Extracted from the project convention (`.goga/usages/conventions.md`) — mandatory for every task; the
linters/formatters and the REPL cycle govern **every development stage and every local commit**.

**R1 — Coding style (strictly the project convention).**
- Python 3.10+ compatibility; `pyproject.toml` is the single configuration source.
- All code executes inside a virtualenv — create `.venv` if missing (Task 1).
- Relative imports for intra-package references; absolute imports only for stdlib and third-party.
- stdlib `logging` (`logger = logging.getLogger(__name__)`); lowercase, concise, **stable** event names;
  contextual metadata through `extra={...}`; log levels reflect operational importance — the new events
  are INFO `pybuggy install block added to Dockerfile` / `pybuggy install block replaced in Dockerfile`
  (with `path`), INFO `playwright install section added to Dockerfile` (with `browser`, `path`), WARNING
  `web config unreadable — playwright install section skipped` (with `document`).
- One blank line between logical blocks inside function/method bodies.
- Google-style docstrings on all public functions/methods/classes — first line capitalized and ending with a
  period; `Args` / `Returns` / `Raises` sections; both rewritten writers keep their `Raises: OSError`
  sections.
- Type hints mandatory; PascalCase classes, snake_case functions; every third-party library in
  `pyproject.toml` with a minimum version.

**R2 — Test writing (strictly the project convention).**
- pytest runs the tests; ruff lints and formats test code; pytest-cov measures coverage.
- Tests mirror the source structure directly: `tests/commands/init/test_bootstrap.py` for `bootstrap.py`,
  `tests/commands/init/test_init.py` for `init.py`; `__init__.py` in each test directory; local fixtures in
  `tests/commands/init/conftest.py`, shared fixtures in `tests/conftest.py`.
- Naming `test_<what>_<scenario>`; grouping `class Test<Component>:` — the design's 11 scenario names
  follow it.
- Unit + edge coverage: empty inputs, boundary values, `pytest.raises`; `@pytest.mark.parametrize` for the
  boundary variants (the stale pin shapes `-v 2.0` / `-v 2.0.x`; the legacy block with/without the riding
  playwright line).
- Mocks only at external boundaries: pure logic mock-free; file I/O exclusively through `tmp_path`;
  `monkeypatch.chdir(tmp_path)` for the cwd-relative `web.yml` read; `caplog.at_level` for the events;
  `monkeypatch.setattr(importlib.metadata, "version", ...)` for the version-independence probe.
- Self-documenting test names, comments minimal; test libraries declared in
  `[project.optional-dependencies] test`.

**R3 — Linters and formatters at every development stage and every local commit.**
- `ruff` is the project's single linter AND formatter (the pyproject configuration: py310, line-length 120,
  the project's rule set with mccabe max-complexity 10, `tests/**` per-file ignores; format — double quotes,
  LF, magic trailing comma).
- Gate every stage: the focused test file after each source edit (the hot loop, R4.2); the full suite +
  `.venv/bin/ruff check goga_tool_pybuggy tests` + `.venv/bin/ruff format --check goga_tool_pybuggy tests`
  before **every local commit** — never commit lint-red or test-red.
- The STEP 7 lint checkbox runs inside the venv; fix formatting, decompose the code if the complexity /
  refactor rules trip.

**R4 — REPL cycle rules (continuous interactive evaluation, hot reloading, code migration to source
files).**
- R4.1 **Continuous interactive evaluation** — exercise fragments in the venv REPL before landing them in
  source: compose the pinned `_API_LAYOUT` / `_WEB_LAYOUT` byte-exactly, probe `_LEGACY_ROOT_BLOCK` against
  the legacy strings (with/without the riding playwright line), dry-run the splice / line-list rejoin —
  via `.venv/bin/python - <<'PY'` heredocs.
- R4.2 **Hot reloading** — keep a tight feedback loop during implementation: after each source edit,
  re-import in the running interpreter (`importlib.reload`) or run the focused module
  (`.venv/bin/python -m pytest tests/commands/init/test_bootstrap.py -x -q`); never batch many edits
  before evaluating.
- R4.3 **Code migration to source files** — the REPL is a scratchpad: migrate every verified snippet into
  the contract `location` files (`bootstrap.py`, `init.py`) and the test modules; re-verify via a fresh
  interpreter import (`.venv/bin/python -c "from goga_tool_pybuggy.commands.init import
  install_pybuggy, install_playwright"`).
- R4.4 **Scratch hygiene** — REPL scratch lives in heredocs or `/tmp`, never in the repo, never committed;
  the repo carries only the contract locations, the tests, and the doc mirrors.
- R4.5 **REPL complements TDD** — the cycle feeds the contract/logic tests, never replaces them; the suite
  stays the source of truth (applies inside STEP 2 and STEP 5 of the coding task).

**R5 — Contract discipline.**
- `CODEMANIFEST` files are **read-only** for the implementation agent — if the implementation does not
  match the contract, fix the implementation, never the contract.
- Facade obligations: the cell `__all__` (25 names) and the root facade imports stay byte-unchanged; both
  writers remain importable from `goga_tool_pybuggy.commands.init`.
- Traceability: every design test scenario appears in a task; every touched mirror moves in lockstep
  (contract → tests → docs).
- No new cells, no new contract entities, no `location` moves; the synced usage files under
  `.goga/usages/github/goga/**` are `goga usages sync`-managed — read-only, never edit.
- The pinned layouts are byte-constraints — never normalize the blank lines or the COPY double space;
  migration preserves the FROM separation as it exists (D1).

---

## Tasks

> **Package ordering rule**: the whole plan serves one cell (`goga_tool_pybuggy/commands/init`); its
> Import providers (`config`, `plugins`, `web`) are untouched. Tasks run in order: infrastructure →
> the atomic TDD relayout → the documentation mirrors → final verification. Within the coding task,
> contract tests are written first (TDD workflow).

### Task 1: Test environment and the contract baseline (infrastructure)

Create the virtualenv and the editable test install the whole plan runs in (R1: all code executes
inside a virtualenv; none exists yet — `.venv/` is already git-ignored). Then verify the baseline —
the applied contract (`goga_tool_pybuggy/commands/init/CODEMANIFEST`, the two `.usages/` mirrors)
plus the current implementation and the current old-layout tests must all be green together — and
commit that state as the baseline the following tasks diff against. The repo's git tags (latest
`v3.0.4`) let setuptools-scm resolve the version for the editable install.

**Usages relevant to this task:**
- `conventions`: the virtualenv constraint ("execute all code within a virtualenv environment —
  create it if missing"), the validation-command table (`pytest tests/ -x`, `ruff check`,
  the facade check), the test dependencies rule (`[project.optional-dependencies] test`).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. The contract
edits are already applied (by the design stage); this task commits them, it does not edit them.**

- [x] Create the virtualenv: `python3 -m venv .venv`
- [x] Install the editable package with the test extras: `.venv/bin/pip install -e '.[test]'`
- [x] Verify the baseline suite is green against the current (old-layout) implementation:
      `.venv/bin/python -m pytest tests/ -x` — the old-layout tests pass today; any failure here is
      an environment problem to fix before proceeding (2167 passed, 21 skipped)
- [x] Verify the baseline lint/format state: `.venv/bin/ruff check goga_tool_pybuggy tests` and
      `.venv/bin/ruff format --check goga_tool_pybuggy tests` — clean
- [x] Verify the facades: `.venv/bin/python -c "from goga_tool_pybuggy.commands.init import
      install_pybuggy, install_playwright, run_bootstrap"` and `.venv/bin/python -c "import
      goga_tool_pybuggy; from goga_tool_pybuggy.cli import init_cmd; from
      goga_tool_pybuggy.reg_hooks import declare_pybuggy_session, amend_pybuggy_config"`
- [x] Verify the manifest state: `goga lint` — 27 cells / 0 errors
- [x] Commit the contract baseline on the `upd-onbording` branch (the applied `CODEMANIFEST`,
      `commands/init/.usages/init.md`, `lifecycle/.usages/install.md`, and the topic's history
      artifacts) — the lint + tests gates (R3) pass before this commit (already committed as
      `ec11492` before the loop started; the committed tree verified green by every gate above)

### Task 2: The atomic relayout — writers, docstring mirrors, and the full test realignment (TDD)

The heart of the plan. Covers the contract routines `install_pybuggy` and `install_playwright`
(`bootstrap.py`, the applied contract), the docstring-only mirrors of `run_bootstrap` /
`_register_web_kind` (`init.py`), and the realignment of **all three test modules** to the pinned
layouts. **Why atomic**: changing `install_pybuggy` alone breaks `TestInstallPlaywright`
(`_root_section_anchor` keys on the changed `_INSTALL_RUN_LINE`), the both-kind assertions in
`test_init.py` (the old structural markers `"USER root\nCOPY . /tmp/project\n"`), and
`test_init_integration.py`'s endswith expectations — the writer change and the test realignment ride
in one task. The internal helpers `_read_surveyed_browser_name` and `_root_section_anchor` are
carried (the latter constant-driven); `_playwright_section` is a new private builder.

The orchestration order `install_pybuggy` → `install_playwright` is a **hard invariant** (the
section's anchor is the closing `USER goga` of the *current* install block — the block must land
first); the Dockerfile states move engine stub → API layout (step 6) → WEB layout (step 6c). The
relocation scenario exercises the out-of-order path directly (a defensive branch), and the
legacy-block matcher tolerates a section already appended after the old block's closing
`USER goga`.

**The pinned implementation constants (`bootstrap.py`, module level — the pinned layout is the single
source):**

```python
_INSTALL_RUN_LINE = "RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project"
_INSTALL_BLOCK   = "ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global\n"
                   "ENV PATH=/home/goga/.npm-global/bin:$PATH\n"
                   "\n"
                   "COPY --chown=goga:goga  . /tmp/project\n"      # two spaces after the chown pair — pinned
                   f"{_INSTALL_RUN_LINE}\n"
                   "\n"
                   "USER goga"
_LEGACY_RUN_LINE  = "RUN cd /tmp/project && goga install && rm -rf /tmp/project"
_LEGACY_ROOT_BLOCK = re.compile(
    rf"^USER root\nCOPY \. /tmp/project\n{re.escape(_LEGACY_RUN_LINE)}\n"
    r"(?:[ \t]*RUN playwright install\b[^\n]*\n)?"
    r"USER goga$", re.MULTILINE)
_INSTALL_LINE    = re.compile(r"^[ \t]*RUN goga install pybuggy\b[^\n]*$", re.MULTILINE)  # carried unchanged
```

**`install_pybuggy` algorithm (verbatim from the design):**

1. IF the Dockerfile does not exist → RETURN None                        # never create
2. content ← read_text; IF `_INSTALL_RUN_LINE` in content → RETURN None    # idempotency key
3. m ← `_LEGACY_ROOT_BLOCK.search(content)`
   IF m: write `content[:m.start()] + _INSTALL_BLOCK + content[m.end():]`
         INFO `"pybuggy install block replaced in Dockerfile"` `{path}`
         RETURN `_INSTALL_BLOCK`                                           # FROM separation preserved (D1)
4. m ← `_INSTALL_LINE.search(content)`
   IF m: same in-place splice; INFO replaced; RETURN `_INSTALL_BLOCK`
5. IF content and not content.endswith("\n") → content += "\n"
   write `content + ("\n" if content else "") + _INSTALL_BLOCK + "\n"`     # exactly one blank line
   INFO `"pybuggy install block added to Dockerfile"` `{path}`
   RETURN `_INSTALL_BLOCK`

Errors: `OSError` from read/write propagates unchanged → the orchestrator ERROR-logs and returns
exit 1. Edge cases: an empty existing Dockerfile → the block written with no leading blank; no
trailing newline → fixed before the blank-line separation is added; a legacy block with a riding
playwright line → consumed with the extent (the regex's optional group); step 6c re-creates the
section fresh.

**`install_playwright` algorithm (verbatim from the design):**

Section builder + helpers:

```
def _playwright_section(browser) = f"USER root\n\nRUN playwright install --with-deps {browser}\n\nUSER goga"
_PLAYWRIGHT_LINE = r"^[ \t]*RUN playwright install\b[^\n]*$"             # carried unchanged
_root_section_anchor(lines): index of the first line equal to "USER goga" (stripped)
  after a line containing _INSTALL_RUN_LINE; None when no current install block
```

1. IF the Dockerfile does not exist → RETURN None
2. browser ← `_read_surveyed_browser_name()`                               # lenient web.yml read
   IF None → WARNING `"web config unreadable — playwright install section skipped"` → RETURN None
3. target ← `f"RUN playwright install --with-deps {browser}"`; lines ← `content.split("\n")`
   idx ← first index matching `_PLAYWRIGHT_LINE`
   IF idx is not None:
     IF `lines[idx].strip() == target`
        AND scaffold around idx: USER root at idx-2, blank idx-1, blank idx+1, USER goga idx+2
       → RETURN None                    # idempotent at form+position; the defensive EOF output
                                        # is itself a scaffolded section, so this covers it too
     IF scaffold present at idx → `del lines[idx-2:idx+2]`                 # keeps the closing USER goga (D2)
     ELSE → `del lines[idx]`                                               # stranded line, no scaffold
4. anchor ← `_root_section_anchor(lines)`
   IF anchor is not None → `lines[anchor:anchor+1] = _playwright_section(browser).split("\n")`
   ELSE → defensive: append the section at EOF after the trailing-newline fix
          (trailing "" element present → insert before it; else extend with section lines + "")
5. write `"\n".join(lines)`; INFO `"playwright install section added to Dockerfile"` `{browser, path}`
   RETURN `_playwright_section(browser)`

Errors: `OSError` propagates; `YAMLError` from the lenient web.yml read is swallowed into the WARNING
no-op (unchanged). Edge cases: a different browser inside a correct section → repin byte-exact
(the D2 path); a line stranded inside the legacy root-wrapped block (direct call only — unreachable
in the orchestrated flow) → removed from the block, the section appends at EOF, the legacy block is
migrated by `install_pybuggy` on its next run; no install block at all → EOF append; a bare matching
line (a previous form or a hand-written one) is normalized into the trailing section — removed and
re-appended; idempotent inside the scaffolded section.

**`init.py` docstring-only mirrors (no logic changes):** the `run_bootstrap` docstring — "the
playwright line (3b, 6b, 6c)" → "the playwright section (3b, 6b, 6c)"; `_register_web_kind`'s
docstring — "pin the playwright install line" → "write the playwright trailing root section", and
its `dockerfile` Arg description — "receiving the playwright line" → "receiving the playwright
section". In `bootstrap.py`: the `install_pybuggy` docstring — "the root-user project-copy install
step" → "the default-user project-copy install step" wording with the ENV / `--chown` / `--sudo`
description; the `install_playwright` docstring → the trailing root section; both `Raises: OSError`
sections stay. The stale module docstring ("Six pure writers…") is **out of scope** — leave it
untouched.

**Usages relevant to this task:**
- `conventions`: logging events (R1 — the INFO/WARNING events above with `extra`), Google docstrings,
  blank-line blocks, type hints; tests via `tmp_path` exclusively, `caplog.at_level`,
  `monkeypatch.chdir`, `@pytest.mark.parametrize` for the pin/legacy variants; `class
  Test<Component>:` grouping with `test_<what>_<scenario>` names.
- `ruamel-yaml`: the lenient `web.yml` read in `install_playwright` — `YAML().load` guarded by
  `YAMLError` → `None` browser → WARNING no-op (the unchanged pattern).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If
implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **Contract tests** (expected to FAIL against the current old-layout implementation): in
      `tests/commands/init/test_bootstrap.py` replace the module constants with the shared pinned set
      (below) and realign `TestInstallPybuggy` / `TestInstallPlaywright` to the two fresh-write scenarios —
      `test_install_pybuggy_writes_the_pinned_block_and_is_idempotent` and
      `test_install_playwright_writes_the_trailing_root_section_and_is_idempotent` (full bodies per the
      Test Stack Trace below) — plus the facade check `.venv/bin/python -c "from
      goga_tool_pybuggy.commands.init import install_pybuggy, install_playwright"`
- [x] **Code**: replace the module constants in `bootstrap.py` with the pinned set above —
      `_INSTALL_RUN_LINE` (+`--sudo`), `_INSTALL_BLOCK` (7-line pinned block), `_LEGACY_RUN_LINE`,
      `_LEGACY_ROOT_BLOCK` (new), `_INSTALL_LINE` and `_PLAYWRIGHT_LINE` carried unchanged
- [x] **Code**: rewrite `install_pybuggy` per its algorithm above (5 steps, INFO events,
      `OSError` propagation) and its docstring per the mirror wording above
- [x] **Code**: add the `_playwright_section(browser)` builder; rewrite `install_playwright` per its
      algorithm above (browser read → existing-line scan: idempotent at form+position / scaffold removal
      (D2) / stranded-line removal → anchor replace or the defensive EOF append → write / INFO /
      return) and its docstring
- [x] **Code**: carry `_read_surveyed_browser_name` and `_root_section_anchor` unchanged — verify the
      latter's docstring does not pin the old-layout wording; adjust it only if it does
- [x] **Code**: apply the `init.py` docstring mirrors listed above (`run_bootstrap`,
      `_register_web_kind`, its `dockerfile` Arg) — no logic changes
- [x] **Interface verification**: run the contract tests —
      `.venv/bin/python -m pytest tests/commands/init/test_bootstrap.py -x -q` — the two fresh-write
      scenarios and the facade import pass
- [x] **Logic tests**: write the remaining design scenarios in `test_bootstrap.py`
      (`TestInstallPybuggy`: the legacy root-wrapped migration, the stale single-line migration, the
      newline/blank separation, noop without file, version independence, the empty Dockerfile;
      `TestInstallPlaywright`: the relocation, the noop paths; `TestRunBootstrapUsages`: the
      run_bootstrap-level web-kind composition) — full bodies per the Test Stack Trace below — and
      realign the two mirror modules (`test_init.py`, `test_init_integration.py`) per the mirror-update
      bullets below
- [x] **Debugging**: `.venv/bin/python -m pytest tests/ -x` — fix the implementation code (never the
      tests) until all tests pass
- [x] **Contract re-verification**: verify all contract obligations against the applied CODEMANIFEST —
      the pinned Requirements/Constraints bullets (never create / never normalize / never pin a version;
      the composed web layout's single closing `USER goga`), the facade (`__all__` unchanged), the API
      shape (`block:` / `section:` returns), the behavior (every migration branch)
- [x] **Lint**: `.venv/bin/ruff check goga_tool_pybuggy tests` and
      `.venv/bin/ruff format --check goga_tool_pybuggy tests` — fix formatting, decompose if necessary
- [x] Commit the implementation + the test realignment (R3 gates pass first)

**The shared pinned test constants (`tests/commands/init/test_bootstrap.py`, module level):**

```python
_INSTALL_RUN_LINE = "RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project"
_INSTALL_BLOCK    = ("ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global\n"
                     "ENV PATH=/home/goga/.npm-global/bin:$PATH\n\n"
                     "COPY --chown=goga:goga  . /tmp/project\n"          # two spaces — pinned
                     f"{_INSTALL_RUN_LINE}\n\nUSER goga")
_LEGACY_BLOCK     = ("USER root\nCOPY . /tmp/project\n"
                     "RUN cd /tmp/project && goga install && rm -rf /tmp/project\nUSER goga")
_PLAYWRIGHT_SECTION = "USER root\n\nRUN playwright install --with-deps chromium\n\nUSER goga"
_API_LAYOUT  = "FROM qarium/goga-python-3.14:2.1\n\n" + _INSTALL_BLOCK + "\n"
_WEB_LAYOUT  = _API_LAYOUT.replace("USER goga\n", _PLAYWRIGHT_SECTION + "\n")   # single closing USER goga
```

General setup: `monkeypatch.chdir(tmp_path)` for the cwd-relative web.yml read; `caplog.at_level` for
the INFO/WARNING events; no mocks beyond `importlib.metadata.version` (the version-independence
probe); file I/O exclusively through `tmp_path`.

**Test Stack Trace — the scenarios (verbatim from the design):**

Positive:

1. `test_install_pybuggy_writes_the_pinned_block_and_is_idempotent` — Setup: `tmp_path/Dockerfile`
   containing `"FROM qarium/goga-python-3.14:2.1\n"`; `caplog` at INFO. Input:
   `install_pybuggy(dockerfile)`. Trace: read → no legacy extent (`_LEGACY_ROOT_BLOCK.search` →
   None) → no legacy single line (`_INSTALL_LINE.search` → None) → append with one blank line
   separation → INFO `pybuggy install block added to Dockerfile` → second call: `_INSTALL_RUN_LINE`
   in content → None, bytes unchanged. Assertions: `returned == _INSTALL_BLOCK`;
   `dockerfile.read_text() == _API_LAYOUT` (blank after FROM; ENV pair; blank; chown COPY — two
   spaces; `--sudo` RUN; blank; `USER goga`); the INFO event in `caplog.text`;
   `install_pybuggy(dockerfile) is None`; the bytes snapshot unchanged. Pins the fresh API layout
   byte-exactly — prevents any future normalization or spacing drift of the block.

2. `test_install_pybuggy_replaces_the_legacy_root_wrapped_block_in_place` — Setup: Dockerfile
   containing `"FROM qarium/goga-python-3.14:2.0\n" + _LEGACY_BLOCK + "\n"`; parametrized second
   variant with a riding playwright line inserted before the closing `USER goga`
   (`…goga install && rm -rf /tmp/project\nRUN playwright install --with-deps chromium\nUSER goga\n`).
   Input: `install_pybuggy(dockerfile)`. Trace: the `--sudo` run line absent → continue;
   `_LEGACY_ROOT_BLOCK` matches the whole extent (the optional playwright group in variant 2) →
   splice `"FROM …:2.0\n" + _INSTALL_BLOCK + "\n"` — separation preserved (D1) → INFO `pybuggy
   install block replaced in Dockerfile`. Assertions:
   `dockerfile.read_text() == "FROM qarium/goga-python-3.14:2.0\n" + _INSTALL_BLOCK + "\n"`;
   `content.count("RUN cd /tmp/project") == 1`; `content.count("goga install") == 1`;
   `"USER root\nCOPY . /tmp/project" not in content` (the legacy shape gone); variant 2:
   `"playwright" not in content` (the riding line consumed with the extent); second call → None,
   bytes unchanged. The idempotency-key-shift regression — without the explicit legacy matcher the
   new RUN-line gate would append a second block over the old one (the task's headline risk).

3. `test_install_pybuggy_replaces_a_stale_install_line_instead_of_appending` — Setup: Dockerfile
   `"FROM qarium/goga-python-3.14:2.0\n" + stale + "\n"`, `stale` parametrized:
   `"RUN goga install pybuggy -v 2.0"`, `"RUN goga install pybuggy -v 2.0.x"`. Input:
   `install_pybuggy(dockerfile)`. Trace: legacy root-wrapped no match; `_INSTALL_LINE` matches the
   stale line → splice in place `"FROM …\n" + _INSTALL_BLOCK + "\n"`. Assertions:
   `dockerfile.read_text() == "FROM qarium/goga-python-3.14:2.0\n" + _INSTALL_BLOCK + "\n"`;
   `count("goga install") == 1`; second call → None. Preserves the historical single-line
   migration across the relayout.

4. `test_install_pybuggy_ensures_newline_and_blank_separation` — Setup: Dockerfile
   `"FROM qarium/goga-python-3.14:2.1"` (no trailing newline). Input: `install_pybuggy(dockerfile)`.
   Trace: newline fix → blank separation → block → `"FROM…\n\n" + block + "\n"`. Assertions:
   `dockerfile.read_text() == _API_LAYOUT`. The separation contract ("exactly one blank line") holds
   also for a newline-less stub — prevents both a glued block and a double blank.

5. `test_install_playwright_writes_the_trailing_root_section_and_is_idempotent` — Setup:
   `monkeypatch.chdir(tmp_path)`; `.goga/tools/pybuggy/web.yml` = `"browser: {name: chromium}\n"`;
   Dockerfile = `_API_LAYOUT`. Input: `install_playwright(dockerfile)`. Trace: browser "chromium"; no
   existing playwright line → anchor: `USER goga` after the `--sudo` RUN line (the last content line) →
   `lines[anchor]` replaced by the section lines → write; INFO `playwright install section added to
   Dockerfile` → second call: the line equals the target and sits inside the scaffold → None, bytes
   unchanged → `install_pybuggy(dockerfile)` → None (the trailing section does not defeat the block
   gate) → web.yml repinned to firefox: the scaffold removed (D2) → the API layout restored → the
   section rewritten. Assertions: the first return `== _PLAYWRIGHT_SECTION`;
   `dockerfile.read_text() == _WEB_LAYOUT` (a single closing `USER goga`; none between the install
   RUN and the section's `USER root`); the second call → None, the snapshot bytes unchanged; after
   firefox: `read_text() == _WEB_LAYOUT.replace("chromium", "firefox")`;
   `content.count("RUN playwright install") == 1`; `content.count("USER root") == 1`. Pins the
   composed WEB layout byte-exactly and both idempotency axes (the repeat run, the browser repin) —
   the core web-kind contract.

6. `test_install_playwright_relocates_a_line_from_the_legacy_root_section` — Setup: chdir; web.yml
   chromium; Dockerfile = `"FROM base\n" + _LEGACY_BLOCK_WITH_PLAYWRIGHT + "\n"` (the line inside
   the old block's root section; direct call — `install_pybuggy` did not run; the riding-line shape
   per scenario 2's variant). Input: `install_playwright(dockerfile)`. Trace: the line found; not at
   the target (no trailing scaffold around it) → removed from the block → no scaffold match (the
   neighbors are COPY/RUN lines, not blanks) → delete the line only → anchor None (the legacy RUN
   line ≠ the current run line) → the defensive EOF append of the section → a subsequent
   `install_pybuggy(dockerfile)`: the legacy matcher replaces the old block extent in place.
   Assertions: `"playwright"` appears exactly once in content;
   `content.count("RUN playwright install") == 1`;
   `content.endswith(_PLAYWRIGHT_SECTION + "\n")`; after `install_pybuggy`:
   `count("RUN cd /tmp/project") == 1`; the section survives the splice. The relocation /
   anchor-shift risk — a line left in the previous layout's position never duplicates, and the
   follow-up block migration tolerates the appended section.

Negative:

7. `test_install_pybuggy_noop_without_file` — Setup/Input: absent `tmp_path/Dockerfile`;
   `install_pybuggy(absent)`. Trace: the existence gate → None, no write. Assertions: the return is
   None; `not absent.exists()`. The never-create constraint (the engine owns the FROM stub).

8. `test_install_playwright_noop_paths` — Setup: chdir; `.goga/tools/pybuggy/` exists; Dockerfile
   `"FROM base\n"`. Input: `install_playwright(dockerfile)` across: an absent Dockerfile; an absent
   web.yml; invalid YAML (`"provider: [unclosed\n"`); a readable document without a browser; an
   empty `browser.name`; then (web.yml valid) the no-block defensive appends with and without a
   trailing newline. Trace: each unreadable/absent config → WARNING `web config unreadable —
   playwright install section skipped` → None, the file untouched; the no-block paths → the section
   appended at EOF (`"FROM base\n" + section + "\n"`, and the `"FROM base"` glued-newline variant);
   a repeat → None. Assertions: per branch — the return values, the `caplog` WARNING text, the exact
   byte contents, the repeat-run stability. The lenient-read contract and the defensive EOF path.

9. `test_install_pybuggy_derives_nothing_from_the_installed_version` — Setup: Dockerfile with the
   FROM stub; `monkeypatch.setattr(importlib.metadata, "version", …)` raising `PackageNotFoundError`.
   Input: `install_pybuggy(dockerfile)`. Trace: the block write path never consults metadata.
   Assertions: `return == _INSTALL_BLOCK`; `"-v " not in content`. The no-version-pin invariant
   under the new block text.

Edge:

10. `test_install_pybuggy_over_an_empty_dockerfile` — Setup: Dockerfile `""`. Input:
    `install_pybuggy(dockerfile)`. Trace: empty content → the block written with no leading blank
    (no preceding content). Assertions: `read_text() == _INSTALL_BLOCK + "\n"`. The blank-line rule
    is defined against *preceding content* — an empty stub must not grow a leading blank line.

11. `test_bootstrap_web_kind_composes_the_pinned_web_layout` (`run_bootstrap` level) — Setup:
    `_seed_bootstrap_target` + `_seed_web_config` (chromium) under chdir; the Dockerfile stub
    re-seeded as `FROM qarium/goga-python-3.14:2.1\n` (the shared fixture's `FROM x\n` does not match
    the pinned layout constants); the version patched `"2.0.3"`. Input:
    `run_bootstrap(template_mode=False)`. Trace: steps 1–5 unchanged → step 6 writes the API layout →
    step 6c (web.yml written) registers the usage and replaces the closing `USER goga` with the
    section. Assertions: the exit `== 0`; `Dockerfile.read_text() == _WEB_LAYOUT`; an api-kind sibling
    run (the seed without the web config) → `== _API_LAYOUT`, `"playwright" not in content`. The
    end-to-end kind gating and composition the acceptance criteria pin.

**Mirror updates carried by the existing suites (verbatim from the design):**

- `tests/commands/init/test_init.py` — the `_INSTALL_BLOCK` / `_PLAYWRIGHT_LINE` constants → the new
  pinned texts (the playwright expectation becomes the section); the generated-Dockerfile assertions
  — api `endswith(_INSTALL_BLOCK + "\n")`; web structural markers
  `"ENV NPM_CONFIG_PREFIX=…\nENV PATH=…"` + `"COPY --chown=goga:goga  . /tmp/project\n"` +
  `_INSTALL_RUN_LINE`; web `endswith("RUN playwright install --with-deps chromium\n\nUSER goga\n")`;
  the browser-survey variant (`firefox` — `endswith("RUN playwright install --with-deps
  firefox\n\nUSER goga\n")`); the both-kind assertions keep `"playwright" not in …` for the api-only
  runs.
- `tests/commands/init/test_init_integration.py` — the same constant swap; the end-to-end Dockerfile
  expectations (the api-kind `endswith(_INSTALL_BLOCK + "\n")`; the web-kind structural markers and
  the section endswith); the "playwright line rides inside the root section" comments reworded to
  the trailing section.

### Task 3: Documentation mirrors in lockstep (docs)

The generated-artifact documentation moves in lockstep with the contract: `docs/getting-started.md`
(the bootstrap-table rows + the new generated-Dockerfile prose), `docs/cli/init.md` (the "playwright
line" wording, the table rows, the install-block prose), and the root-facade usage phrase in
`goga_tool_pybuggy/.usages/assembly.md` (user-approved). The cell's `.usages/init.md` and the
lifecycle `.usages/install.md` are **already current — do not touch them**; the docs fences must
byte-match the `.usages/init.md` § "The generated Dockerfile layouts" fences.

**Usages relevant to this task:**
- `conventions`: nothing code-level — this task is documentation; the lockstep-mirror discipline
  comes from the task source (no stale wording left behind).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them.**

- [x] `docs/getting-started.md` — replace the two bootstrap-table rows (the install-block row and
      the playwright row, lines ~98–99) with the `.usages/init.md` wording adapted to the page's
      compact style: the install block — `ENV NPM_CONFIG_PREFIX` + `ENV PATH` (the npm-global
      preamble), `COPY --chown=goga:goga  . /tmp/project`, `RUN cd /tmp/project && goga install
      --sudo && rm -rf /tmp/project`, `USER goga` — written when the file exists, appended when
      absent, a previous release's root-wrapped block or single-line install replaced in place,
      idempotent, the bulk `goga install` reads the project's own `tools:` pin so the block carries
      no version; the playwright trailing root section — `USER root` / blank / `RUN playwright
      install --with-deps <browser>` / blank / `USER goga`, the browser read from the written
      `web.yml` — written in place of the install block's closing `USER goga` (the section's own
      closing `USER goga` ends the Dockerfile), repinned in place on a browser change, relocated
      when a previous layout left the line inside the install block's root section, idempotent
      (wording adapted: "inside the old install block's root section" — the sweep grep
      `inside the install block` must stay empty, so the literal phrase is kept out of docs/)
- [x] `docs/getting-started.md` — add the "The generated Dockerfile" prose after the table with the
      two pinned fences mirroring `.usages/init.md` § "The generated Dockerfile layouts": the
      `FROM <base_image>` placeholder, the api fence (kind `api`), the web fence (the trailing root
      section takes over the install block's closing `USER goga`), the "pinned verbatim" note (the
      blank lines and the double space in the COPY line included; the `FROM` value session-answered,
      the browser dynamic from `web.yml`), and the re-run note (an older layout is replaced in place
      — never a second block or line)
- [x] `docs/cli/init.md` — line ~128: "the playwright line" → "the playwright section"
- [x] `docs/cli/init.md` — replace the two bootstrap-table rows (~140–141) with the new artifact
      wording (same shape as the `getting-started.md` rows above, adapted to this page's style)
- [x] `docs/cli/init.md` — rewrite the install-block prose paragraph (~145–152): the ENV preamble
      puts the goga user's npm-global bin on the image `PATH`; the project copy is owned by the goga
      user via `COPY --chown=goga:goga  . /tmp/project`; the bulk install runs as the image's default
      user elevating through sudo (`RUN cd /tmp/project && goga install --sudo && rm -rf
      /tmp/project`); the block closes on `USER goga`, and the web kind's trailing root section
      takes that line over (`USER root` / `RUN playwright install --with-deps <browser>` /
      `USER goga`) — **keep** the existing "the bulk `goga install` reads the `tools:` record …
      single version source" and the custom-`dockerfile`-path sentences
- [x] `goga_tool_pybuggy/.usages/assembly.md` (~line 186) — "Dockerfile install line" → "Dockerfile
      install block and playwright section"; nothing else on the page changes
- [x] Verify the fences byte-match `.usages/init.md` § "The generated Dockerfile layouts" (the
      double space in the COPY line and every blank line included)
- [x] Sweep for stale wording — none may remain: `grep -rn "playwright line"
      docs/ goga_tool_pybuggy/.usages/assembly.md` (empty); `grep -rn "COPY . /tmp/project" docs/`
      (empty — the chown-less COPY is gone); `grep -rn "goga install && rm" docs/` (empty — the plain
      RUN is gone from the docs; it lives only in the legacy constants of `bootstrap.py` and the
      tests); `grep -rn "inside the install block" docs/` (empty)
- [x] Lint (R3 — unchanged Python surface, but run the gate anyway):
      `.venv/bin/ruff check goga_tool_pybuggy tests` — clean; commit the docs mirrors
      (ruff format --check and the full suite `pytest tests/ -x` also run per R3 — clean,
      2171 passed / 21 skipped)

### Task 4: Final verification and lockstep audit (verification)

The plan-level gates: the full suite, the lint/format gates, the manifest lint, the facade checks,
the read-only audit of the contracts, and the lockstep audit of every mirror. Any failure sends the
fix back to the owning task; when everything is green, the branch state is the deliverable.

**Usages relevant to this task:**
- `conventions`: the validation-command table — `pytest tests/ -x`, `ruff check`, the facade
  check; all inside the venv.

**CRITICAL: `CODEMANIFEST` files — read-only. This task audits that they were never modified after
the Task 1 baseline.**

- [x] Full suite: `.venv/bin/python -m pytest tests/ -x` — green (2171 passed, 21 skipped)
- [x] Lint: `.venv/bin/ruff check goga_tool_pybuggy tests` — clean
- [x] Format: `.venv/bin/ruff format --check goga_tool_pybuggy tests` — clean (435 files)
- [x] Manifest: `goga lint` — 27 cells / 0 errors
- [x] Facades: `.venv/bin/python -c "from goga_tool_pybuggy.commands.init import
      install_pybuggy, install_playwright, run_bootstrap"` and `.venv/bin/python -c "import
      goga_tool_pybuggy; from goga_tool_pybuggy.cli import init_cmd; from
      goga_tool_pybuggy.reg_hooks import declare_pybuggy_session, amend_pybuggy_config"`
      (cell `__all__` verified at 25 names; signatures verified: both writers
      `(dockerfile_path: Path) -> str | None`, `run_bootstrap(template_mode: bool) -> int`)
- [x] Read-only audit: `git diff --stat goga_tool_pybuggy/commands/init/CODEMANIFEST
      goga_tool_pybuggy/commands/init/.usages/init.md goga_tool_pybuggy/lifecycle/.usages/install.md`
      against the Task 1 baseline — empty (the contract and its usage mirrors were never touched
      after the baseline commit)
- [x] Lockstep audit (positive): both docs pages carry the pinned layouts — the ENV pair, the
      `--chown` COPY with its double space, the `--sudo` RUN, the closing `USER goga`, the web
      trailing root section; `grep -rn "COPY --chown=goga:goga  . /tmp/project" docs/` finds both
      (docs/cli/init.md + docs/getting-started.md); all stale-wording sweeps empty
      (`playwright line` / `COPY . /tmp/project` / `goga install && rm` / `inside the install block`)
- [x] Coverage sanity: `.venv/bin/python -m pytest tests/ --cov=goga_tool_pybuggy
      --cov-report=term-missing` — the two rewritten routines keep full branch coverage (the
      design's scenarios enumerate every branch) — bootstrap.py 280 stmts / 0 missed,
      120 branches / 0 partial, 100%
- [x] Commit any straggler fixes (R3 gates pass first); otherwise confirm a clean tree — the
      branch is the deliverable (tree clean before and after verification; no stragglers)

---

## Validation Commands

- `.venv/bin/python -m pytest tests/ -x`: Run all tests (the full-suite gate)
- `.venv/bin/python -m pytest tests/commands/init/test_bootstrap.py -v`: The focused writer tests
- `.venv/bin/ruff check goga_tool_pybuggy tests`: Lint (the project linter — ruff)
- `.venv/bin/ruff format --check goga_tool_pybuggy tests`: Format check (the project formatter — ruff)
- `.venv/bin/python -c "from goga_tool_pybuggy.commands.init import install_pybuggy, install_playwright, run_bootstrap"`: Cell facade check
- `.venv/bin/python -c "import goga_tool_pybuggy; from goga_tool_pybuggy.cli import init_cmd; from goga_tool_pybuggy.reg_hooks import declare_pybuggy_session, amend_pybuggy_config"`: Root facade import check
- `goga lint`: Manifest lint — 27 cells / 0 errors
- `git diff --stat goga_tool_pybuggy/commands/init/CODEMANIFEST goga_tool_pybuggy/commands/init/.usages/init.md goga_tool_pybuggy/lifecycle/.usages/install.md`: Read-only audit — empty against the Task 1 baseline
- `grep -rn "playwright line" docs/ goga_tool_pybuggy/.usages/assembly.md` and `grep -rn "COPY . /tmp/project" docs/` and `grep -rn "goga install && rm" docs/`: Doc sweep — all empty (no stale old-layout wording)

---

## Completion Criteria

- [x] Every contract entity is implemented in the correct `location` (`bootstrap.py`, `init.py`)
- [x] Every contract entity is accessible from the facade (the 25-name cell `__all__` unchanged)
- [x] The signatures match the declared API (`install_pybuggy … -> block: str | None`;
      `install_playwright … -> section: str | None`; `run_bootstrap` unchanged)
- [x] The descriptions are reflected in behavior — the pinned layouts byte-exact (the COPY double
      space, every blank line), the migration / repin / relocation semantics (D1 / D2), both
      idempotency axes
- [x] The contract dependencies are met (no new ones; the `ruamel-yaml` lenient read preserved)
- [x] The re-exports are unchanged (no facade movement anywhere)
- [x] Every coding task followed the TDD workflow (contract tests → code → verification → logic
      tests → debugging → re-verification → lint)
- [x] The contract + logic tests cover the facade, the API shape, and the behavior within the
      coding task (all 11 design scenarios + the two mirror-module updates)
- [x] Integration coverage exists where the cross-entity scenario requires it (the
      `run_bootstrap`-level kind-gating composition test)
- [x] No package boundary was expanded (one cell; internal helpers only; no new cells or entities)
- [x] The `CODEMANIFEST` files were not modified (read-only; the applied contract is the baseline)
- [x] All validation commands pass (the full suite, ruff check + format, `goga lint` 27 / 0, the
      facade checks, the doc sweeps)
- [x] The mirrors are in lockstep (`.usages/init.md` and the lifecycle `install.md` untouched-current;
      `assembly.md` phrase updated; both docs pages carry the pinned layouts)
- [x] The Mandatory Rules were enforced at every development stage and every local commit (R1
      style, R2 tests, R3 lint/format + commit gates, R4 REPL cycle, R5 contract discipline)
- [x] The pinned layouts were never normalized — the blank lines and the COPY double space are
      contractual; migration preserves the FROM separation as it exists (D1)