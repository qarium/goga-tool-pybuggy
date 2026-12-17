# Design Document: `upd-onbording`

<!-- Topic: upd-onbording — Dockerfile install-block relayout in the onboarding bootstrap
(npm-global ENV preamble, chowned COPY, sudo-elevated install, trailing playwright root section).
Sources: `.goga/history/2026/upd-onbording/task.md`, `arch.md`, the applied CODEMANIFEST of
`goga_tool_pybuggy/commands/init`. -->

## Contract Changes

### Changed CODEMANIFEST Files

- `goga_tool_pybuggy/commands/init/CODEMANIFEST` — the only changed manifest (4 edit zones,
  everything else byte-carried):
  1. Header `Annotations` — one sentence reworded: "the Dockerfile playwright **line** only when
     web.yml was written" → "…playwright **section** only…".
  2. Body — `install_pybuggy(dockerfile_path: Path) -> block:str | None` — whole entry replaced
     with the current-state contract (pinned block layout, legacy root-wrapped and single-line
     in-place replacement, blank-line-separated append).
  3. Body — `install_playwright` — whole entry replaced; the signature key changes its return
     label: `-> line:str | None` → `-> section:str | None` (the written artifact is now the
     trailing root section that takes over the install block's closing `USER goga`).
  4. Body — `run_bootstrap` — step 6, step 6c, and the web-kind Requirements bullet reworded to
     the new layout semantics (orchestration order unchanged).
- `goga_tool_pybuggy/lifecycle/.usages/install.md` — light mirror (usage file, not a manifest):
  the npm-global side-effects bullet now names `NPM_CONFIG_PREFIX` / the image `PATH`. The
  lifecycle CODEMANIFEST is untouched — its "browser binaries stay an image concern" annotation
  remains accurate for the trailing root section.

### New Entities

- None. The cell keeps its 25 contract types; the root facade import set
  (`init_cmd`, `declare_pybuggy_session`, `amend_pybuggy_config`) is unaffected.

### Changed Entities

- `install_pybuggy` (`bootstrap.py`) — writes the re-pinned install block: the npm-global ENV
  preamble, the goga-owned project copy, the sudo-elevated bulk install, the closing `USER goga`;
  migrates the previous release's root-wrapped block (a riding playwright line included) and the
  legacy single-line install in place; appends fresh content separated by exactly one blank line.
- `install_playwright` (`bootstrap.py`) — writes the playwright browser install as its own
  trailing root section (`USER root` / blank / `RUN playwright install --with-deps <browser>` /
  blank / `USER goga`) that replaces the install block's closing `USER goga` line; repins a
  different browser and relocates a stranded line; return label `section`.
- `run_bootstrap` (`init.py`) — annotations only: steps 6/6c and the web-kind requirement bullet
  describe the new artifacts. The code path (resolve path → `install_pybuggy` → web-gated
  `_register_web_kind` → `install_playwright`) is unchanged.

### Deleted Entities

- None.

### Usages and Annotations Changes

- No `Usages`/`Imports` directive changes. The practices consumed by the changed entities stay:
  `conventions` (logging + testing), `ruamel-yaml` (the lenient web.yml read in
  `install_playwright`), `click` (bare-mode gates in `run_bootstrap`). Every connected practice
  remains referenced by at least one annotation (verified — see Usages Analysis).

## Applied Fixes

### Fixed CODEMANIFEST Defects

- None. Phase-3 validation found no defects: `goga lint` — 27 cells / 0 errors; both changed
  routines are DSL-valid Routine types (typed input/output with semantic labels `block` /
  `section`); `location: bootstrap.py` resolves at the cell level; all backtick references in the
  changed entries (`dockerfile_path`, `block`, `section`, `conventions`, `ruamel-yaml`,
  `install_pybuggy`, `install_playwright`) resolve in-document; header/footer byte-unchanged; no
  mutations, no embeddings, no Import cycles (dependency map identical to the arch plan:
  `config` / `plugins` / `web` → `commands/init` → root facade).

## Entity Interaction and Data Flow

### Interaction Diagram

```
run_bootstrap(template_mode)                    init.py  (orchestrator, unchanged order)
 ├─ _resolve_dockerfile_path(config)  -> Path   .goga/config.yml dockerfile field | .goga/Dockerfile
 ├─ step 6:  install_pybuggy(dockerfile)        bootstrap.py  -> block:str | None
 └─ step 6c (web.yml written, via _register_web_kind):
            install_playwright(dockerfile)     bootstrap.py  -> section:str | None
                 └─ _read_surveyed_browser_name()  reads .goga/tools/pybuggy/web.yml (lenient)
                    └─ _root_section_anchor(lines)  internal helper: index of the install
                       block's closing USER goga (keyed on the --sudo RUN line)

Dockerfile states on disk:
  engine stub        FROM <base_image>
  after step 6   →   API layout  (install block; blank line after FROM on a fresh write)
  after step 6c  →   WEB layout  (trailing root section replaces the block's closing USER goga)
```

### Data Flows

1. **Fresh api kind** — engine wrote `FROM <base>\n`; `install_pybuggy` appends the block
   separated by one blank line; `install_playwright` not called (no web.yml). Final: pinned API
   layout.
2. **Fresh web/both kind** — as above, then `install_playwright` reads `browser.name` from the
   written `web.yml` and replaces the block's closing `USER goga` line with the trailing root
   section. Final: pinned WEB layout, exactly one closing `USER goga`.
3. **Migration, root-wrapped block (previous release)** — `install_pybuggy` matches the whole
   legacy extent (`USER root` / `COPY . /tmp/project` / plain `RUN` / optional riding playwright
   line / `USER goga`) and replaces it in place with the block; the separation from the FROM stub
   is preserved as it exists (legacy files carry none). A riding playwright line is consumed with
   the extent; step 6c then writes the section fresh.
4. **Migration, legacy single-line install** — `RUN goga install pybuggy …` (any pin shape) is
   replaced in place by the block; separation around the replaced line untouched.
5. **Repinned browser** — an existing playwright line with another browser is removed together
   with its trailing-root-section scaffold (which restores the block's closing `USER goga`), then
   the section is rewritten with the surveyed browser.
6. **Relocated line (defensive)** — a playwright line left inside the previous layout's
   install-block root section is removed from there; with no current install block present the
   section appends at the end of the file (the legacy block itself is `install_pybuggy`'s
   business — in the orchestrated flow it was already migrated in step 6).

### Entity Dependencies

Unchanged: `config` (SpecEntry, GitEntry; usages autonomy, configuration), `plugins`
(PluginConfigKeys, WebConfigKeys), `web` (usage pybuggy-web) feed `commands/init`; the root
facade re-exports its three types. The internal orchestration order `install_pybuggy` →
`install_playwright` is a hard invariant: the section's anchor is the closing `USER goga` of the
*current* install block, so the block must land first.

## Code Stack Trace

### Trace: `install_pybuggy`

#### Chain

1. **Input**: `run_bootstrap` step 6 passes the resolved Dockerfile `Path` (existing file — the
   engine wrote the `FROM` stub; a missing file is a no-op returning `None`). → checkpoint: type
   `Path` matches the contract signature ✓
2. **Read**: `content = dockerfile_path.read_text(encoding="utf-8")` — the whole file as text;
   `OSError` propagates unchanged (the orchestrator maps it to exit 1). ✓
3. **Idempotency gate**: the current install RUN line
   (`RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project`) present in `content` →
   return `None`. The trailing playwright section never contains this line, so it cannot defeat
   the gate. → checkpoint: logic ✓ (contract step 2)
4. **Legacy root-wrapped matcher**: a multiline-anchored regex over the exact legacy extent —
   `^USER root\nCOPY \. /tmp/project\n<legacy plain RUN line>\n(?:[ \t]*RUN playwright
   install\b[^\n]*\n)?USER goga$` — matches → the matched extent is replaced by the block
   (`content[:start] + _INSTALL_BLOCK + content[end:]`); the ENV preamble takes the old block's
   position; the separation from the FROM stub is preserved (legacy files: none — see Design
   Decision D1); a riding playwright line dies with the extent. INFO log; return the block. →
   checkpoint: the optional playwright group keeps the match total, so exactly one block remains
   and no `RUN goga install`/`RUN playwright` line survives duplicates ✓ (contract step 3)
5. **Legacy single-line matcher**: `^[ \t]*RUN goga install pybuggy\b[^\n]*$` matches → the line
   is replaced in place by the block (same splice; the trailing `\n` after the match stays).
   INFO log; return the block. → checkpoint: the two legacy matchers are disjoint (the
   root-wrapped RUN line never matches the `RUN goga install pybuggy` prefix) ✓ (contract step 4)
6. **Fresh append**: `content` empty → write `_INSTALL_BLOCK + "\n"`; otherwise ensure a trailing
   newline, then write `content + "\n" + _INSTALL_BLOCK + "\n"` — exactly one blank line before
   the block. INFO log; return the block. → checkpoint: byte-result equals the pinned API layout
   fenced in `.usages/init.md` (double space in the COPY line, internal blank lines) ✓
   (contract step 5)
7. **Output**: the written block text (`str`) or `None`; the caller ignores the value — the exit
   code comes from the orchestrator's exception wrap. ✓

#### Checkpoint Summary

- Fresh-write bytes = pinned API layout: passed (blank line after FROM; `COPY --chown=goga:goga␠␠. /tmp/project` two spaces; blank before `USER goga`).
- Migration preserves the FROM separation: passed by contract wording (D1) — the migrated file
  differs from a fresh one only in the FROM↔block separation.
- Idempotency under a trailing section: passed (gate keys on the `--sudo` RUN line only).
- Interaction with `install_playwright`: passed (the block ends with the closing `USER goga` the
  section will replace).

### Trace: `install_playwright`

#### Chain

1. **Input**: `run_bootstrap` step 6c (via `_register_web_kind`) passes the same Dockerfile
   `Path`, after `install_pybuggy` has run. → checkpoint: type ✓, ordering invariant ✓
2. **Browser read**: `_read_surveyed_browser_name()` loads cwd-relative
   `.goga/tools/pybuggy/web.yml` leniently (absent / unreadable / no `browser.name` → `None`
   with a WARNING, return `None` — no write). → checkpoint: ruamel `YAML().load` + `YAMLError`
   guard, unchanged behavior ✓ (contract step 2)
3. **Existing-line scan**: first line matching `^[ \t]*RUN playwright install\b[^\n]*$`. When
   found and equal to `RUN playwright install --with-deps <browser>` and already at its target
   position — inside the trailing root section (`USER root` two lines above, blanks around,
   `USER goga` two lines below) — return `None`.
   → checkpoint: position test is structural and matches the pinned section layout byte-for-byte ✓
   (contract step 3, first half)
4. **Removal with scaffold**: otherwise remove the found line; when its trailing-root-section
   scaffold is present (`USER root` / blank / line / blank, followed by `USER goga`) remove the
   four scaffold lines and keep the closing `USER goga` — the section's closing line physically
   occupies the block-closing position, so removing the scaffold restores the API layout (Design
   Decision D2). Never a second line, never a duplicated `USER root`. → checkpoint: after removal
   the file is exactly the API layout, so the re-write below is byte-idempotent ✓ (contract step
   3, second half)
5. **Anchor write**: `_root_section_anchor(lines)` — the first `USER goga` line after the current
   (`--sudo`) install RUN line. Found → replace that single line with the section's lines
   (`lines[anchor:anchor+1] = section.split("\n")`); the blank line before the section is the
   blank line that already preceded the replaced line (the block's own layout). Not found (no
   current install block — the defensive path) → ensure the content ends with a newline and
   append the section at the end. Write back; INFO log; return the section. → checkpoint: the
   composed result equals the pinned WEB layout — exactly one closing `USER goga` at EOF, none
   between the install RUN and the section's `USER root` ✓ (contract step 4)
6. **Output**: the written section text or `None`. ✓

#### Checkpoint Summary

- Fresh web bytes = pinned WEB layout: passed.
- Repin byte-exactness: passed (scaffold removal → API layout → re-write; single `USER root`).
- Relocation from the legacy root-wrapped block (direct call only): passed — the line is removed
  from inside the old block, no scaffold matches there, no current-block anchor exists, the
  section appends at EOF; the old block itself awaits `install_pybuggy`'s legacy matcher (whose
  extent regex tolerates the appended section after the closing `USER goga`).
- Defensive path (no install block): passed — append at EOF after newline fix, idempotent at the
  current form inside the trailing root section (the defensive output is itself scaffolded).

### Trace: `run_bootstrap` steps 6 → 6c (interaction)

1. **Input**: `template_mode` bool; cwd is the consumer project. Steps 1–5 (usage copy, config
   examples, conventions slot, review skip) are untouched by this change.
2. **Step 6**: `dockerfile = _resolve_dockerfile_path(config)` → `install_pybuggy(dockerfile)`.
   The file exists (engine stub) or the call no-ops. ✓
3. **Step 6c**: gated on `web_written` (the written `web.yml` — the single kind signal);
   `_register_web_kind` registers the usage/annotation lines, then calls
   `install_playwright(dockerfile)`. ✓
4. **Output**: steps 9–10 unchanged; the mandatory-Dockerfile invariant and exit codes are
   untouched. → checkpoint: type flow Path→Path, ordering invariant, error wrap
   `(OSError, YAMLError, ValueError)` → exit 1 all preserved ✓

#### Checkpoint Summary

- All checkpoints passed; no CODEMANIFEST defects surfaced during tracing.

## Algorithm Design

### `install_pybuggy` (Routine, `bootstrap.py`)

**Responsibility**: write the re-pinned pybuggy-install block into an existing consumer
Dockerfile — npm-global preamble, goga-owned copy, sudo-elevated bulk install, closing goga user —
migrating previous release shapes in place.

**Constants** (module level; the pinned layout is the single source):

```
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

**Algorithm:**
```
1. IF the Dockerfile does not exist → RETURN None                        # never create
2. content ← read_text; IF _INSTALL_RUN_LINE in content → RETURN None    # idempotency key
3. m ← _LEGACY_ROOT_BLOCK.search(content)
   IF m: write content[:m.start()] + _INSTALL_BLOCK + content[m.end():]
         INFO "pybuggy install block replaced in Dockerfile" {path}
         RETURN _INSTALL_BLOCK                                           # FROM separation preserved
4. m ← _INSTALL_LINE.search(content)
   IF m: same in-place splice; INFO replaced; RETURN _INSTALL_BLOCK
5. IF content and not content.endswith("\n") → content += "\n"
   write content + ("\n" if content else "") + _INSTALL_BLOCK + "\n"     # exactly one blank line
   INFO "pybuggy install block added to Dockerfile" {path}
   RETURN _INSTALL_BLOCK
```

**Errors:** `OSError` from read/write propagates unchanged → the orchestrator ERROR-logs and
returns exit 1.

**Edge Cases:**
- Empty existing Dockerfile → block written with no leading blank (no preceding content).
- No trailing newline → fixed before the blank-line separation is added.
- Legacy block with a riding playwright line → consumed with the extent (the regex's optional
  group); step 6c re-creates the section fresh.

### `install_playwright` (Routine, `bootstrap.py`)

**Responsibility**: write the playwright browser-install trailing root section — its own
`USER root` / blank / `RUN` / blank / `USER goga` — taking over the install block's closing
`USER goga`; repin/relocate previous forms.

**Section builder + helpers:**
```
def _playwright_section(browser) = f"USER root\n\nRUN playwright install --with-deps {browser}\n\nUSER goga"
_PLAYWRIGHT_LINE = r"^[ \t]*RUN playwright install\b[^\n]*$"             # carried unchanged
_root_section_anchor(lines): index of the first line equal to "USER goga" (stripped)
  after a line containing _INSTALL_RUN_LINE; None when no current install block
```

**Algorithm:**
```
1. IF the Dockerfile does not exist → RETURN None
2. browser ← _read_surveyed_browser_name()                               # lenient web.yml read
   IF None → WARNING "web config unreadable — playwright install section skipped" → RETURN None
3. target ← f"RUN playwright install --with-deps {browser}"; lines ← content.split("\n")
   idx ← first index matching _PLAYWRIGHT_LINE
   IF idx is not None:
     IF lines[idx].strip() == target
        AND scaffold around idx: USER root at idx-2, blank idx-1, blank idx+1, USER goga idx+2
       → RETURN None                    # idempotent at form+position; the defensive EOF output
                                        # is itself a scaffolded section, so this covers it too
     IF scaffold present at idx → del lines[idx-2:idx+2]                 # keeps the closing USER goga (D2)
     ELSE → del lines[idx]                                               # stranded line, no scaffold
4. anchor ← _root_section_anchor(lines)
   IF anchor is not None → lines[anchor:anchor+1] = _playwright_section(browser).split("\n")
   ELSE → defensive: append the section at EOF after the trailing-newline fix
          (trailing "" element present → insert before it; else extend with section lines + "")
5. write "\n".join(lines); INFO "playwright install section added to Dockerfile" {browser, path}
   RETURN _playwright_section(browser)
```

**Errors:** `OSError` propagates; `YAMLError` from the lenient web.yml read is swallowed into the
WARNING no-op (unchanged).

**Edge Cases:**
- Different browser inside a correct section → repin byte-exact (D2 path).
- Line stranded inside the legacy root-wrapped block (direct call; unreachable in the orchestrated
  flow) → removed from the block; section appends at EOF; the legacy block is migrated by
  `install_pybuggy` on its next run.
- No install block at all → EOF append; a bare matching line (a previous form or a hand-written
  one) is normalized into the trailing section — removed and re-appended; idempotent inside the
  scaffolded section.

### `run_bootstrap` (Entity routine, `init.py`)

**Responsibility**: unchanged orchestration; annotations already describe the new artifacts.
Code deltas are docstring-only mirrors: the `run_bootstrap` docstring's "the playwright line
(3b, 6b, 6c)" → "the playwright section (3b, 6b, 6c)"; `_register_web_kind`'s docstring "pin the
playwright install line" → "write the playwright trailing root section" (and its `dockerfile`
Arg description "receiving the playwright line" → "receiving the playwright section").

### Design Decisions (user-confirmed)

- **D1 — separation preservation on in-place replacement.** "The separation from the engine's
  FROM stub preserved" reads literally: the legacy extent is replaced byte-exactly and the
  separation that exists stays as-is (legacy files carry none — the old writer appended without a
  blank line). Exactly one blank line is inserted only on the fresh append (step 5). A migrated
  file therefore differs from a fresh one only in the FROM↔block separation; both satisfy "one
  install block, no duplicated RUN lines".
- **D2 — scaffold removal restores the block's closing `USER goga`.** The trailing section's own
  closing `USER goga` physically occupies the position of the install block's closing line (the
  section replaced it). "Remove it together with its previous trailing-root-section scaffold"
  therefore removes `[USER root, blank, RUN playwright, blank]` and keeps the closing
  `USER goga` — the file returns to the API layout, and contract step 4 re-writes the section in
  place. This yields byte-exact repins with exactly one closing `USER goga` and never a
  duplicated `USER root`.

## Cross-cutting Concerns

- **Error handling**: unchanged strategy — the writers stay pure text transformers; `OSError`
  propagates; `run_bootstrap` wraps `(OSError, YAMLError, ValueError)` into an ERROR log + exit 1;
  the lenient web.yml read converts `YAMLError` into a WARNING no-op.
- **Logging** (per `conventions` — structured, lowercase, stable event names, contextual
  `extra`): INFO `pybuggy install block added to Dockerfile` / `…replaced in Dockerfile` with
  `{"path": …}`; INFO `playwright install section added to Dockerfile` with
  `{"browser": …, "path": …}` (the event text moves from "line" to "section"); WARNING
  `web config unreadable — playwright install section skipped` with `{"document": …}`.
- **Validation**: existence gates only (`Dockerfile` must exist — never created; `web.yml` read
  leniently). The pinned layouts are byte-constraints, not normalized — the double space in the
  COPY line and every blank line are contractual.
- **Caching**: none — every call re-reads and re-derives from disk.
- **Concurrency**: none — single-process CLI bootstrap; no thread-safety requirements.

## Usages Analysis

### `conventions`
- **What it provides**: the project's Python rules — relative imports, Google docstrings,
  structured logging with `extra`, blank-line block formatting, pytest/ruff gates.
- **Where used**: every writer in `bootstrap.py`; both changed routines reference it for logging
  and testing.
- **Why chosen**: the mandatory project-wide practice; already connected.
- **How exactly**: `logger = logging.getLogger(__name__)`; INFO/WARNING events with `extra`;
  tmp_path-based file-I/O tests; `ruff check` + `pytest tests/ -x` gates.

### `ruamel-yaml`
- **What it provides**: round-trip and lenient YAML loading.
- **Where used**: `install_playwright` (the lenient `web.yml` browser read — unchanged pattern);
  the other round-trip editors (unchanged entities).
- **Why chosen**: the cell's declared YAML practice; the lenient read must not fail the bootstrap
  on a hand-broken web config.
- **How exactly**: `YAML().load(path)` guarded by `YAMLError` → `None` browser → WARNING no-op.

### `click`
- **What it provides**: the CLI wrapper and the bare-mode confirmation gates.
- **Where used**: `run_bootstrap` (via `_gate_conftest`), `run_init`, `init_cmd` — unchanged.
- **Why chosen**: the declared CLI practice of the cell.
- **How exactly**: unchanged — no CLI surface delta in this task.

The remaining connected practices (`prettyplay`, `goga-scaffold`, `goga-onboarding`,
`goga-onboarding-hooks`, `goga-onboarding-questions`, `goga-onboarding-generator`; imported
`configuration`, `autonomy`, `pybuggy-web`) are referenced only by unchanged entities — verified
still referenced, none orphaned by the change.

### Imported Usages
- `configuration`, `autonomy` from `goga_tool_pybuggy/config` and `pybuggy-web` from
  `goga_tool_pybuggy/web` — consumed by the session-side entities (unchanged); the change adds
  no new imported-practice dependencies and removes none. Files verified present at
  `{from_path}/.usages/{name}.md`.

## `.usages/` Update

### Cell: `goga_tool_pybuggy/commands/init`

#### Existing Files — Consistency
- **`init.md`** → `goga_tool_pybuggy/commands/init/.usages/init.md`
  - Status: **current** — already carries the two new table rows and the "The generated Dockerfile
    layouts" subsection with both pinned fences (applied with the manifest). No additions needed.

### Cell: `goga_tool_pybuggy/lifecycle`

#### Existing Files — Consistency
- **`install.md`** → `goga_tool_pybuggy/lifecycle/.usages/install.md`
  - Status: **current** — the npm-global bullet names `NPM_CONFIG_PREFIX` and the image PATH;
    "browser binaries … stay a Dockerfile concern" remains true for the trailing root section.

### Cell: `goga_tool_pybuggy` (root facade — affected consumer)

#### Existing Files — Consistency
- **`assembly.md`** → `goga_tool_pybuggy/.usages/assembly.md`
  - Status: **outdated (one phrase)** — line 186 lists the bootstrap deliveries as "…
    `build.review.skip`, Dockerfile install line, root conftest".
  - Updates needed (user-approved): "Dockerfile install line" → "Dockerfile install block and
    playwright section". No additions; no other file of the facade mentions the layout.

No new `.usages/` files anywhere — the change stays inside existing functional domains.

## Test Stack Trace

### General Setup

- `monkeypatch.chdir(tmp_path)` for the cwd-relative web.yml read; `caplog.at_level` for the
  INFO/WARNING events; no mocks beyond `importlib.metadata.version` (the version-independence
  probe); file I/O exclusively through `tmp_path`.
- Shared pinned constants (new values):

```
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

### Source File Registry

- `goga_tool_pybuggy/commands/init/bootstrap.py` — `install_pybuggy`, `install_playwright`,
  `_root_section_anchor`, `_read_surveyed_browser_name`, the block/matcher constants.
- `goga_tool_pybuggy/commands/init/init.py` — `run_bootstrap` orchestration (via the public
  routines).

---

### Positive Tests

#### `test_install_pybuggy_writes_the_pinned_block_and_is_idempotent`

**Setup**: `tmp_path/Dockerfile` containing `"FROM qarium/goga-python-3.14:2.1\n"`; `caplog` at
INFO.

**Input**: `install_pybuggy(dockerfile)`.

**Trace**:
```
install_pybuggy(Dockerfile)
  → read_text → "FROM qarium/goga-python-3.14:2.1\n"          # step 1-2: file exists, run line absent
  → _LEGACY_ROOT_BLOCK.search → None                          # step 3: no legacy extent
  → _INSTALL_LINE.search → None                               # step 4: no legacy single line
  → write content + "\n" + _INSTALL_BLOCK + "\n"              # step 5: one blank line separation
  → INFO "pybuggy install block added to Dockerfile"
  → second call: _INSTALL_RUN_LINE in content → None; bytes unchanged
```

**Assertions**:
```
returned == _INSTALL_BLOCK
dockerfile.read_text() == _API_LAYOUT          # blank after FROM; ENV pair; blank; chown COPY
                                               # (two spaces); --sudo RUN; blank; USER goga
"pybuggy install block added to Dockerfile" in caplog.text
install_pybuggy(dockerfile) is None; bytes snapshot unchanged
```

**Sufficiency**: pins the fresh API layout byte-exactly (the double space and every blank line);
prevents any future normalization or spacing drift of the block.

---

#### `test_install_pybuggy_replaces_the_legacy_root_wrapped_block_in_place`

**Setup**: Dockerfile containing
`"FROM qarium/goga-python-3.14:2.0\n" + _LEGACY_BLOCK + "\n"`; parametrized second variant with a
riding playwright line inserted before the closing `USER goga`
(`…goga install && rm -rf /tmp/project\nRUN playwright install --with-deps chromium\nUSER goga\n`).

**Input**: `install_pybuggy(dockerfile)`.

**Trace**:
```
install_pybuggy(Dockerfile)
  → run line (--sudo) absent → continue
  → _LEGACY_ROOT_BLOCK matches the whole extent (optional playwright group in variant 2)
  → splice: "FROM …:2.0\n" + _INSTALL_BLOCK + "\n"            # separation preserved (D1)
  → INFO "pybuggy install block replaced in Dockerfile"
```

**Assertions**:
```
dockerfile.read_text() == "FROM qarium/goga-python-3.14:2.0\n" + _INSTALL_BLOCK + "\n"
content.count("RUN cd /tmp/project") == 1
content.count("goga install") == 1
"USER root\nCOPY . /tmp/project" not in content               # legacy shape gone
variant 2: "playwright" not in content                         # riding line consumed with the extent
second call → None; bytes unchanged
```

**Sufficiency**: the idempotency-key shift regression — without the explicit legacy matcher the
new RUN-line gate would append a second block over the old one (the task's headline risk).

---

#### `test_install_pybuggy_replaces_a_stale_install_line_instead_of_appending`

**Setup**: Dockerfile `"FROM qarium/goga-python-3.14:2.0\n" + stale + "\n"`, `stale`
parametrized: `"RUN goga install pybuggy -v 2.0"`, `"RUN goga install pybuggy -v 2.0.x"`.

**Input**: `install_pybuggy(dockerfile)`.

**Trace**:
```
install_pybuggy(Dockerfile)
  → legacy root-wrapped: no match; _INSTALL_LINE matches the stale line
  → splice in place → "FROM …\n" + _INSTALL_BLOCK + "\n"
```

**Assertions**:
```
dockerfile.read_text() == "FROM qarium/goga-python-3.14:2.0\n" + _INSTALL_BLOCK + "\n"
count("goga install") == 1; second call → None
```

**Sufficiency**: preserves the historical single-line migration across the relayout (existing
behavior carried forward under the new block text).

---

#### `test_install_pybuggy_ensures_newline_and_blank_separation`

**Setup**: Dockerfile `"FROM qarium/goga-python-3.14:2.1"` (no trailing newline).

**Input**: `install_pybuggy(dockerfile)`.

**Trace**: newline fix → blank separation → block → `FROM…\n\n` + block + `"\n"`.

**Assertions**: `dockerfile.read_text() == _API_LAYOUT`.

**Sufficiency**: the separation contract ("exactly one blank line") holds also for a
newline-less stub — prevents both a glued block and a double blank.

---

#### `test_install_playwright_writes_the_trailing_root_section_and_is_idempotent`

**Setup**: `monkeypatch.chdir(tmp_path)`; `.goga/tools/pybuggy/web.yml` =
`"browser: {name: chromium}\n"`; Dockerfile = `_API_LAYOUT`.

**Input**: `install_playwright(dockerfile)`.

**Trace**:
```
install_playwright(Dockerfile)
  → browser "chromium"; no existing playwright line
  → anchor: USER goga after the --sudo RUN line (last content line)
  → lines[anchor] replaced by section lines
  → write; INFO "playwright install section added to Dockerfile"
  → second call: line equals target and sits inside the scaffold → None; bytes unchanged
  → install_pybuggy(dockerfile) → None                      # trailing section does not defeat the block gate
  → web.yml repinned to firefox: scaffold removed (D2) → API layout restored → section rewritten
```

**Assertions**:
```
first return == _PLAYWRIGHT_SECTION
dockerfile.read_text() == _WEB_LAYOUT
   # single closing USER goga; none between the install RUN and the section's USER root
second call → None; snapshot bytes unchanged
after firefox: read_text() == _WEB_LAYOUT.replace("chromium", "firefox")
content.count("RUN playwright install") == 1; content.count("USER root") == 1
```

**Sufficiency**: pins the composed WEB layout byte-exactly and both idempotency axes (repeat run,
browser repin) — the core web-kind contract.

---

#### `test_install_playwright_relocates_a_line_from_the_legacy_root_section`

**Setup**: chdir; web.yml chromium; Dockerfile =
`"FROM base\n" + _LEGACY_BLOCK_WITH_PLAYWRIGHT + "\n"` (the line inside the old block's root
section; direct call — `install_pybuggy` did not run).

**Input**: `install_playwright(dockerfile)`.

**Trace**:
```
install_playwright(Dockerfile)
  → line found; not at target (no trailing scaffold around it) → removed from the block
  → no scaffold match (neighbors are COPY/RUN lines, not blanks) → del line only
  → anchor None (legacy RUN line ≠ current run line) → defensive EOF append of the section
  → subsequent install_pybuggy(dockerfile): legacy matcher replaces the old block extent in place
```

**Assertions**:
```
"playwright" appears exactly once in content; content.count("RUN playwright install") == 1
content.endswith(_PLAYWRIGHT_SECTION + "\n")
after install_pybuggy: count("RUN cd /tmp/project") == 1; the section survives the splice
```

**Sufficiency**: the relocation/anchor-shift risk from the task — a line left in the previous
layout's position never duplicates and the follow-up block migration tolerates the appended
section.

---

### Negative Tests

#### `test_install_pybuggy_noop_without_file`

**Setup/Input**: absent `tmp_path/Dockerfile`; `install_pybuggy(absent)`.

**Trace**: existence gate → `None`, no write.

**Assertions**: `return is None`; `not absent.exists()`.

**Sufficiency**: the never-create constraint (the engine owns the FROM stub).

---

#### `test_install_playwright_noop_paths`

**Setup**: chdir; `.goga/tools/pybuggy/` exists; Dockerfile `"FROM base\n"`.

**Input**: `install_playwright(dockerfile)` across: absent Dockerfile; absent web.yml;
invalid YAML (`"provider: [unclosed\n"`); readable doc without browser; empty `browser.name`;
then (web.yml valid) the no-block defensive appends with and without a trailing newline.

**Trace**: each unreadable/absent config → WARNING `web config unreadable — playwright install
section skipped` → `None`, file untouched; the no-block paths → section appended at EOF
(`"FROM base\n" + section + "\n"`, and `"FROM base"` glued-newline variant); repeat → `None`.

**Assertions**: per branch — return values, `caplog` WARNING text, exact byte contents, repeat-run
stability.

**Sufficiency**: the lenient-read contract and the defensive EOF path (no anchor available).

---

#### `test_install_pybuggy_derives_nothing_from_the_installed_version`

**Setup**: Dockerfile with FROM stub; `monkeypatch.setattr(importlib.metadata, "version", …)`
raising `PackageNotFoundError`.

**Input**: `install_pybuggy(dockerfile)`.

**Trace**: block write path never consults metadata.

**Assertions**: `return == _INSTALL_BLOCK`; `"-v " not in content`.

**Sufficiency**: the no-version-pin invariant under the new block text.

---

### Edge Case Tests

#### `test_install_pybuggy_over_an_empty_dockerfile`

**Setup**: Dockerfile `""`.

**Input**: `install_pybuggy(dockerfile)`.

**Trace**: empty content → block written with no leading blank (no preceding content).

**Assertions**: `read_text() == _INSTALL_BLOCK + "\n"`.

**Sufficiency**: the blank-line rule is defined against *preceding content* — an empty stub must
not grow a leading blank line.

---

#### `test_bootstrap_web_kind_composes_the_pinned_web_layout` (`run_bootstrap` level)

**Setup**: `_seed_bootstrap_target` + `_seed_web_config` (chromium) under chdir; the Dockerfile
stub re-seeded as `FROM qarium/goga-python-3.14:2.1\n` (the shared fixture's `FROM x\n` does not
match the pinned layout constants); version patched `"2.0.3"`.

**Input**: `run_bootstrap(template_mode=False)`.

**Trace**: steps 1–5 unchanged → step 6 writes the API layout → step 6c (web.yml written)
registers the usage and replaces the closing `USER goga` with the section.

**Assertions**: `exit == 0`; `Dockerfile.read_text() == _WEB_LAYOUT`; api-kind sibling run
(seed without web config) → `== _API_LAYOUT`, `"playwright" not in content`.

**Sufficiency**: the end-to-end kind gating and composition the acceptance criteria pin.

---

#### Mirror updates carried by the existing suites

- `tests/commands/init/test_init.py` — `_INSTALL_BLOCK`/`_PLAYWRIGHT_LINE` constants → the new
  pinned texts (the playwright expectation becomes the section); the generated-Dockerfile
  assertions (api `endswith(_INSTALL_BLOCK + "\n")`; web structural markers
  `"ENV NPM_CONFIG_PREFIX=…\nENV PATH=…"` + `"COPY --chown=goga:goga  . /tmp/project\n" +
  _INSTALL_RUN_LINE`; web `endswith("RUN playwright install --with-deps chromium\n\nUSER goga\n")`)
  and the browser-survey variant (`firefox`).
- `tests/commands/init/test_init_integration.py` — same constant swap; the end-to-end Dockerfile
  expectations; the "playwright line rides inside the root section" comments reworded to the
  trailing section.

## Additional Instructions for the Implementation Agent

- **Implementation** (`goga_tool_pybuggy/commands/init/bootstrap.py`): apply the constants and
  algorithms above verbatim; keep Google-style docstrings aligned with the new contract texts
  (the `install_pybuggy` docstring's "root-user project-copy install step" → "default-user
  project-copy install step" wording, the ENV/--chown/--sudo description; `install_playwright`'s
  docstring → the trailing root section; both `Raises: OSError` sections stay). The stale module
  docstring ("Six pure writers…") is out of scope for this task — leave it untouched.
- **`init.py`**: docstring-only mirrors listed in the `run_bootstrap` section above; no logic
  changes.
- **Docs mirrors**:
  - `docs/getting-started.md` — replace the two bootstrap-table rows (install block row and
    playwright row) with the .usages/init.md wording adapted to the page's compact style; after
    the table, add the "The generated Dockerfile" prose with the two pinned fences
    (`FROM <base_image>` placeholder, double space in the COPY line) mirroring
    `.usages/init.md` § "The generated Dockerfile layouts".
  - `docs/cli/init.md` — line ~128 "the playwright line" → "the playwright section"; replace the
    two table rows (~140–141) with the new artifact wording; rewrite the install-block prose
    paragraph (~145–152) to: the ENV preamble puts the goga user's npm-global bin on the image
    PATH; the project copy is owned by the goga user (`COPY --chown=goga:goga  . /tmp/project`);
    the bulk install runs as the image's default user elevating through sudo
    (`RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project`); the block closes on
    `USER goga`, and the web kind's trailing root section takes that line over
    (`USER root` / `RUN playwright install --with-deps <browser>` / `USER goga`) — keep the
    existing "the bulk `goga install` reads the `tools:` record … single version source" and
    custom-`dockerfile`-path sentences.
- **Facade mirror** (user-approved): `goga_tool_pybuggy/.usages/assembly.md:186` — "Dockerfile
  install line" → "Dockerfile install block and playwright section".
- **Synced usage files** (`.goga/usages/github/goga/**`) are `goga usages sync`-managed —
  read-only, never edit.
- **Gates**: `pytest tests/ -x` green; `ruff check` clean; `goga lint` clean (27 cells /
  0 errors). Do not normalize the pinned layouts — the blank lines and the COPY double space are
  contractual; migration preserves the FROM separation as it exists (D1).
