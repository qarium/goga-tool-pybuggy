# Plan: `web-config-update`

<!-- topic: .goga/history/2026/web-config-update/ — the grouped web.yml layout with a hard cut -->

## Purpose

Implement the grouped `web.yml` layout with a hard cut, exactly as the working-tree CODEMANIFEST
contracts (`goga_tool_pybuggy/plugins`, `goga_tool_pybuggy/commands/init`,
`goga_tool_pybuggy/web`) already declare:

- the web config document moves from the flat top-level layout to the grouped layout (top-level
  `strict` + `base_url`; the nested `agent` group with its `agent.polling` subgroup; the nested
  `browser` group);
- the web plugin reads and maps the groups at pytest configphase (the 13-step `configure`
  compose ending in the activation, the strict/interactive re-store, the env scrub, the
  formatter install);
- an old flat document fails at configphase with a clean error naming `web.yml` and every
  offending top-level key — no dual read, no migration writer;
- `goga tool pybuggy init` writes the surveyed minimum in the nested layout (fixed key order
  `strict`, `base_url`, `agent`, `browser`, `pipelines` last) and documents every absent nested
  key as a commented example record inside the existing groups;
- prettyplay is unchanged: `PrettyConfig` stays the flat validation model, the nested→flat
  mapping lives in the web plugin's `configure()`.

After implementation the package provides: a validating grouped web config pipeline
(`WebConfigKeys` 25 members → plugin group read → flat payload → `PrettyConfig.model_validate`
→ activation), a nested-layout onboarding writer + example documenter, the realigned `BasePage`
error wording, and a green `pytest tests/ -x` + clean `ruff check goga_tool_pybuggy/`.

## Mandatory Convention Rules

The rules below are extracted from the project conventions and are **mandatory for every task**
of this plan. Sources: `.goga/usages/conventions.md` (the `conventions` practice every cell's
CODEMANIFEST references — Development + Testing + Validation Commands) and the repository
tooling (`pyproject.toml`, `.githooks/`). The implementation agent MUST read
`.goga/usages/conventions.md` before starting Task 2 and apply it throughout.

### C1. Coding style (from the `conventions` practice — Development)

- **M1 — Environment.** Python 3.10+ only; all configuration in `pyproject.toml`; all code
  executes inside a virtualenv environment — create it if missing (Task 1 owns the bootstrap).
- **M2 — Imports.** Relative imports for all intra-package references
  (`from .render import render_base_url`, `from ..web.pretty import build_pretty_config`);
  absolute imports only for stdlib and third-party packages
  (`import logging`, `from prettyplay import PrettyConfig`). No absolute import within the
  package.
- **M3 — Logging.** Use the built-in `logging` library; one isolated logger per module,
  initialized exactly `logger = logging.getLogger(__name__)` at the top of the file;
  `logging.basicConfig` and manual handlers are FORBIDDEN; `print()` is FORBIDDEN in source and
  tests; third-party loggers (`loguru`, `structlog`) are FORBIDDEN here. Operational logs carry
  contextual metadata through `extra={...}` (machine-readable, filterable). Messages: lowercase,
  concise, stable event names. Level discipline: DEBUG — request/response details, branch
  decisions, retries, payload previews; INFO — lifecycle events and significant state
  transitions (the configure-time env scrub logs one INFO line naming the scrubbed variables;
  the bootstrap logs INFO only when the dump-compare writes); WARNING — recoverable/fallback;
  ERROR — an operation cannot complete (a failed bootstrap step). No secrets in logs — `web.yml`
  carries no keys and none may appear in a message or `extra`.
- **M4 — Formatting.** Inside function and method bodies, logical blocks are separated by one
  blank line: variable initialization from conditionals/loops, loops from conditions, data
  preparation from processing, processing from the returned result.
- **M5 — Docstrings.** All public functions, methods, and classes carry Google-style
  docstrings: the first line required, starts with a capital letter, ends with a period;
  `Args:` when parameters exist; `Returns:` when a value is returned; `Raises:` for exceptions
  beyond built-in types. The realigned wordings of `BasePage` (module docstring, class docstring
  Args/Raises, `url` docstring) follow this rule.
- **M6 — Data models.** pydantic for all data models; `kw_only=True`; empty defaults
  (`""`, `0`) for value fields, `None` only for explicit absence. This change introduces no new
  models — the flat `PrettyConfig` of the library stays the single model; the plugin casts
  nothing before `model_validate` (contract constraint).
- **M7 — Dependencies.** No new third-party dependency is added by this change; any exception
  must land in `pyproject.toml` with a minimum version (out of scope here — the design forbids
  new dependencies).

### C2. Test writing rules (from the `conventions` practice — Testing, plus the repo test profile)

- **M8 — Test structure mirrors the source tree directly:**
  `<src>/module/file.py` → `tests/module/test_file.py`; each test directory holds an
  `__init__.py`; local fixtures live in `tests/<package>/conftest.py`, shared fixtures in
  `tests/conftest.py`; cross-package integration tests live directly in `tests/` (this change:
  `tests/plugins/test_integration.py`, `tests/test_autonomy_integration.py` stay in place).
- **M9 — Naming.** Files `test_<module>.py`; functions `test_<what>_<scenario>`
  (e.g. `test_configure_fails_configphase_on_flat_layout_document`); grouping
  `class Test<Component>:`. Test names communicate the subject, the scenario, and the expected
  behavior; comments in test code stay minimal (self-documenting names).
- **M10 — Coverage classification.** Unit tests for every public function/method/class — main
  scenario + typical data; edge cases — empty inputs (`None`, `""`, `[]`, `{}`), boundary
  values (`0`, negative, large), invalid types, expected exceptions via `pytest.raises`;
  integration tests only for cross-module/package interaction. The design's scenarios map onto
  this: positive tests = unit main scenarios, negative tests = invalid input/exception paths,
  edge-case tests = boundary and empty-input paths, the integration suite = cross-cell runs.
- **M11 — Boundary tests** use `@pytest.mark.parametrize` with a table including each boundary.
- **M12 — Mocks.** Pure logic tested without mocks; file I/O via the `tmp_path` fixture
  exclusively; subprocess calls mocked via `mock.patch` of the subprocess seam (the existing
  subprocess integration tests run real subprocesses by design — keep them); external
  dependencies mocked at the import point. Mock only at external boundaries; business logic
  tests stay mock-free. The existing doubles carry over: `_FakePytestConfig`,
  `_configured_plugin`, `_RecordingPrettyPlay` (the pluginator config seam).
- **M13 — Test environment.** Tests run in the repository virtualenv (`pytest tests/ -x`);
  test dependencies live in `pyproject.toml` `[project.optional-dependencies] test`
  (pytest, pytest-cov, ruff, allure-pytest, goga) — no new test dependency is added.
- **M14 — Lint profile of tests.** `tests/**` carries the per-file ruff ignores
  (`S101`, `ARG001`, `ARG002`, `PLR2004`, `RUF001`, `PLC0415`) — asserts, unused fixture
  arguments, magic-value comparisons, and local imports are legitimate in tests; everything
  else lints identically to source code.

### C3. Linters and formatters — enforced across all development stages and local commits

- **M15 — Ruff is the project linter and formatter.** Configuration lives in
  `pyproject.toml` `[tool.ruff]`: `target-version = "py310"`, `line-length = 120`,
  the select/ignore rule sets, `mccabe.max-complexity = 10`, format profile
  (`quote-style = "double"`, `indent-style = "space"`, LF line endings,
  `skip-magic-trailing-comma = false`). Never restyle by hand — the tool owns the format.
- **M16 — Stage enforcement.** Every task of this plan ends with
  `ruff check goga_tool_pybuggy/ tests/` green and `ruff format` applied to every file the
  task touched (`ruff format <touched files>`); a task is not complete while lint reports a
  finding, and implementation may not proceed to the next task with a red lint (ralphex STEP 7
  / STEP 8 gate).
- **M17 — Commit enforcement.** A local commit is made only from a state where
  `pytest tests/ -x` and `ruff check goga_tool_pybuggy/ tests/` both pass. Commit messages
  MUST NOT carry a `Co-Authored-By` trailer — `.githooks/commit-msg` and `.githooks/pre-push`
  reject it (this checkout does not set `core.hooksPath`; the rule applies by policy). Never
  commit with `--no-verify` to bypass a lint or test failure.
- **M18 — Contract lint.** CODEMANIFEST files are read-only (see C4); run `goga lint` as a
  read-only verification after contract-sensitive work — the baseline is 27 cells, 0 errors,
  and it must stay there.

### C4. Contract discipline

- **M19 — CODEMANIFEST files are read-only.** The three working-tree CODEMANIFESTs are the
  contract — already realigned to the grouped layout and reviewed. Do NOT modify them; if the
  implementation does not match the contract, fix the implementation — never fix the contract.
- **M20 — The design's concrete texts are the refinement of the contract.** Where this plan
  pins exact error messages, record texts, or wordings, they satisfy the contract's
  requirements; implement them verbatim.
- **M21 — Cell usage files and the packaged convention asset** (`plugins/.usages/enable.md`,
  `commands/init/.usages/{config-build,init}.md`, `web/.usages/pybuggy-web.md`,
  `assets/conventions.md`) are already realigned in the working tree — do not re-edit them;
  Task 9 verifies their claims against the implementation.

### C5. REPL verification cycle — the workflow rule

The project conventions mandate virtualenv execution (M1) and a green, linted tree at every
stage boundary (M16/M17). This plan structures the implementation workflow around the
**REPL verification cycle** — continuous interactive evaluation of every change, hot reload of
edited modules, and immediate migration of verified code into the source files. There is no
separate REPL practice file in the project; these rules adapt the conventions' environment and
validation rules into the per-step workflow and are mandatory:

- **M22 — One interpreter for everything.** Every interactive evaluation, focused test run,
  and CLI invocation uses the repository virtualenv interpreter bootstrapped in Task 1
  (`.venv/bin/python`; an already-activated compliant venv is equivalent). No evaluation
  outside the venv.
- **M23 — Hot reload through the editable install.** The package is installed editable
  (`pip install -e ".[test]"`): a source edit is picked up by the next interpreter start with
  no reinstall, no rebuild. When iterating inside one long-lived REPL process, reload the
  touched modules explicitly (`importlib.reload`) — or prefer fresh-process evaluation
  (`python -c "..."`, a focused `pytest` run), which sidesteps stale module state entirely.
  Never conclude from a stale import.
- **M24 — Continuous interactive evaluation.** After every implementation step (an enum
  member set, an option surface, one configure gate, one mapping branch, one documenter walk,
  one payload rule, one wording swap) and before starting the next step, evaluate the changed
  surface interactively: import the touched module in the venv interpreter and exercise the new
  behavior with a short snippet (e.g. the member grid of `WebConfigKeys`, one gate's error
  message against a scratch document, the payload builder on the canonical answers, the
  documenter on a `tmp` file), then run the focused pytest selection
  (`pytest tests/plugins/test_web_plugin.py -k <scenario> -x -q`). A step without its
  evaluation is not done.
- **M25 — Migration to source files.** REPL- and test-verified code lives in the contract
  `location` files (`web_plugin.py`, `session.py`, `bootstrap.py`, `init.py`, `pages.py`) —
  never in scratch files, throwaway scripts, or notebook states. Scratch verification snippets
  are migrated (typed, docstringed, linted) into the source file in the same task that
  verified them, or discarded. No debug residue may survive a completed task: no `print()`,
  no dead code, no commented-out experiments, no temporary files (the lint step
  (`ruff check`) and the Task 9 residue greps enforce this).
- **M26 — The suite is the harness of record.** A failing check is evaluated immediately —
  run the focused test, read the assertion, fix the implementation, re-run (the Debugging
  step of the ralphex protocol). Interactive snippets complement, never replace, the pytest
  evidence required by each task.

### C6. Out-of-scope boundaries (hard, from the design)

- prettyplay is untouched (no library change — the flat model is the validation target); the
  loader machinery, the `pipelines` semantics, the CLI flag authority surface (no new flags, no
  renames), and `api.yml` are out of scope.
- No migration writer, no dual read, no deprecated-key rescue — the hard cut is the contract.
- No document value is cast before `model_validate`; the documenter casts nothing ever; the
  payload builder casts nothing.
- The documenter creates no absent groups; `run_bootstrap` writes nothing when the
  dump-compare finds no change.

---

## Context

### Contract Surface

All entities exist (modification mode — no new cell, no new type, no new routine). The
locations below are the contract's `location` values, relative to the cell directory.

**Entity: `WebConfigKeys`**
- Type: class (fixed enumeration — a plain `enum.Enum`, the `conventions` enum style; no
  computed values)
- Declared `location`: `goga_tool_pybuggy/plugins/web_plugin.py`
- Facade obligation: must stay importable from `goga_tool_pybuggy.plugins` (already in
  `__all__`)
- Properties (25 members, values are the full key paths of the grouped layout; the declaration
  order is the contract order — the documenter walk order and the payload builder order):

```
FILENAME = "web.yml"
STRICT = "strict"
BASE_URL = "base_url"
AGENT = "agent"
BROWSER = "browser"
AGENT_PROVIDER = "agent.provider"
AGENT_BASE_URL = "agent.base_url"
AGENT_MODEL = "agent.model"
AGENT_GENERATION_MODEL = "agent.generation_model"
AGENT_CLASSIFICATION_MODEL = "agent.classification_model"
AGENT_GENERATION_PROMPT = "agent.generation_prompt"
AGENT_CLASSIFICATION_PROMPT = "agent.classification_prompt"
AGENT_INTERACTIVE = "agent.interactive"
AGENT_GENERATION_ATTEMPTS = "agent.generation_attempts"
AGENT_HEALING_ATTEMPTS = "agent.healing_attempts"
AGENT_LLM_REQUEST_ATTEMPTS = "agent.llm_request_attempts"
AGENT_REQUEST_MAX_TOKENS = "agent.request_max_tokens"
AGENT_SEND_SCREENSHOTS = "agent.send_screenshots"
AGENT_SEND_STRUCTURE = "agent.send_structure"
AGENT_GENERATION_APPROVE = "agent.generation_approve"
AGENT_PROBE_TIMEOUT = "agent.probe_timeout"
AGENT_CACHE_ROOT = "agent.cache_root"
AGENT_POLLING = "agent.polling"
AGENT_POLLING_TIMEOUT = "agent.polling.timeout"
AGENT_POLLING_DELAY = "agent.polling.delay"
```

- Semantic requirements: every member value is the full key path (`agent.polling.timeout`, not
  `timeout`); the top-level members (STRICT, BASE_URL, AGENT, BROWSER) double as the
  configure-step-5 allowlist; the agent scalar tails equal the flat field names
  (AGENT_POLLING_TIMEOUT/DELAY map to `polling_timeout`/`polling_delay`); the browser nested
  keys are deliberately NOT members (the browser group rides whole into the library
  validation, which owns its nested key set); the absent top-level `base_url` stays
  undocumented (the docs carry the full new-layout example); fixed set — no add/remove/rename.
- Errors: none (a pure declaration). Edge cases: none.

**Entity: `WebPlugin`**
- Type: class (`@define.plugin("pybuggy-web", config=defaults.WEB_CONFIG_FILE)`)
- Declared `location`: `goga_tool_pybuggy/plugins/web_plugin.py`
- Facade obligation: importable from `goga_tool_pybuggy.plugins` (already in `__all__`)
- Constructor signature (unchanged): `(*, context: dict, loaders: list[BaseLoader] | None = None)`
  — stores the pluginator wiring and resolves the loader section of the web document for the
  generated-fixture discovery (the `pages` package default when the section is absent);
  an unparsable document defers to the configure-time gate (no discovery, no crash at install
  time); every document gate belongs to `configure`; the constructor validates nothing.
- Properties:
  - `strict -> bool` — the document top-level `strict` key is read by the configure-time group
    read; a typed `--strict-mode` flag forces true; default False; after the activation the
    option re-stores from the validated model plus the typed flag — never the raw routed parse.
  - `interactive -> bool` — the document `agent.interactive` key via the group read; a typed
    `--interactive` flag forces true; the same validated-activation re-store.
  - `browser_endpoint -> str | None` — the typed `--browser-endpoint` CLI value only; no
    plugin-config key, no env source; None when the flag is not typed.
  - `activation -> PrettyConfig | None` — the validated web config composed by `configure`;
    None before configure ran.
- Option surface (the three CLI carriers, resolved by the pluginator chain — no config keys):

```
strict           bool  --strict-mode  (store-true)   default False
interactive      bool  --interactive   (store-true)   default False
browser_endpoint str|None --browser-endpoint (store)  default None
```

  Every option is a `define.option` directive WITHOUT `plugin_config_key`.
- Method `configure()` — the 13-step compose. **The mapping table (step 9's substance):**

```
nested document key              flat validation payload field
───────────────────────────────  ──────────────────────────────
strict                           strict
base_url (rendered)              site = {"base_url": <rendered>}
agent.provider                   provider
agent.base_url                   base_url        (the LLM endpoint)
agent.model                      model
agent.generation_model           generation_model
agent.classification_model       classification_model
agent.generation_prompt          generation_prompt
agent.classification_prompt      classification_prompt
agent.interactive                interactive
agent.generation_attempts        generation_attempts
agent.healing_attempts           healing_attempts
agent.llm_request_attempts       llm_request_attempts
agent.request_max_tokens         request_max_tokens
agent.send_screenshots           send_screenshots
agent.send_structure             send_structure
agent.generation_approve         generation_approve
agent.probe_timeout              probe_timeout
agent.cache_root                 cache_root
agent.polling.timeout            polling_timeout
agent.polling.delay              polling_delay
browser (injected copy)          browser
agent.<unknown>                  agent.<unknown>   (rides; the library forbids)
agent.polling.<unknown>          agent.polling.<unknown>  (rides)
agent (non-mapping, non-null)    agent             (rides whole)
agent.polling (non-mapping,      agent.polling     (rides whole)
non-null)
```

  **The algorithm:**

```
1.  Register the pybuggy_generation_prompt marker with its help line.
2.  Read the typed CLI flags raw (--strict-mode, --interactive, --browser-endpoint).
3.  Parse guard:
    - IF the document parse raised → ValueError naming the document (the reader error chained).
    - IF the parse is not a mapping → the explicit mapping error naming the document.
4.  Copy the top level (dict()); drop pipelines and loader from the copy.
    - IF the copy is empty → the empty-document error (below).
5.  Allowlist: offending = [key for key in the copy if key not in the top-level member values].
    - IF offending → the hard-cut error naming every offending key, document order.
6.  Nested walk (collect riding entries; nothing raises here):
    - agent = copy.get("agent")
    - IF isinstance(agent, Mapping):
        - polling = agent.get("polling")
        - IF isinstance(polling, Mapping):
            - "timeout" → polling_timeout; "delay" → polling_delay
            - every other key → rides as agent.polling.<key>
        - ELIF "polling" in agent and agent.get("polling") is not None → the scalar rides as
          agent.polling
        - for key, value in agent: IF key == "polling": skip
          - key in the agent scalar tails → payload[key] = value
          - else → rides as agent.<key>
    - ELIF "agent" in copy and copy.get("agent") is not None → the scalar rides as agent
    - browser: rides whole (a mapping only — the injection of step 7 works on a copy); a null
      browser group is treated as absent (the library default applies, a typed endpoint still
      creates the group).
7.  Endpoint authority: IF the typed endpoint is not None:
    - browser = dict(browser) when the document carries a mapping browser,
      otherwise a fresh mapping (a missing or null group included)
    - browser["endpoint"] = typed value (verbatim; "" included)
8.  base_url render: base = copy.get("base_url")
    - IF isinstance(base, str) and base:
        rendered = render_base_url(base, {**environ, **passed_cli_options(config)})
        → site slot = {"base_url": rendered}
    - ELIF "base_url" in copy → site slot = {"base_url": base} (the raw value rides into the
      site slot — the validator rejects a non-string naming site.base_url, "" validates as
      unset; the flat base_url field is never touched here)
    - ELSE → the site slot stays absent (the library default '')
9.  Apply the mapping table (steps 6–8 collected everything; strict = copy.get("strict")).
10. activation = PrettyConfig.model_validate(payload)
    → a ValidationError chains into the configphase ValueError naming the document.
11. self.strict = activation.strict or strict_flag
    self.interactive = activation.interactive or interactive_flag
12. Scrub the PRETTYPLAY_* environ entries (one INFO log naming them).
13. install_event_log_formatter().
```

  **Errors** (exact message contracts — all `ValueError` at configphase, all naming the
  document through the platform tool-config path constant `web.yml` resolves under):

  - Unparsable — carried text from the current implementation (the reader error chained).
  - Non-mapping — carried text (the explicit mapping error naming the document).
  - Empty — `.goga/tools/pybuggy/web.yml: the document is empty — it must carry at least the
    agent group with provider and the browser group with name` (re-based from the old flat
    "provider and browser name" form).
  - Hard cut — `.goga/tools/pybuggy/web.yml: unknown top-level keys — <k1>, <k2>, …; the
    grouped web.yml layout carries strict, base_url, agent, browser; the former flat layout is
    gone: move the LLM directives under agent and the site address to the top-level base_url`
    (the offending keys in document order).
  - Invalid — carried text (the pydantic detail chained; a riding `agent.foo` or
    `agent.polling.foo` is named by the library's forbid rule with its dotted path).
  - Render failure — the raw render error, no wrapping, no document naming (carried — the api
    pattern; an unknown template variable raises at configphase as the bare jinja2
    `UndefinedError`; the single exception to the ValueError-and-naming rule).

  **Edge cases:**
  - An absent `agent` group → no agent scalars land; the library defaults apply (the old flat
    behavior of a browser-only document is preserved — only emptiness is structural).
  - A null `agent`, `agent.polling`, or `browser` group → treated as absent (the mapping skips;
    a typed endpoint still creates the browser group; a null scalar section never rides into
    the payload).
  - A partial `agent.polling` (only `timeout`) → only `polling_timeout` lands; `polling_delay`
    keeps the library default.
  - A non-string top-level `base_url` (a list, a number) → skips the render, rides into the
    site slot, rejected there with the clean error naming `site.base_url`. An explicit empty
    string rides the same route and validates as unset (the SiteConfig `''` rule) — the agent
    endpoint is never touched by the top-level `base_url` routing.
  - An old flat document → every flat key is named by the hard-cut error (the `site` group, the
    LLM scalars, the polling pair — all top-level offenders).
  - The document object the reader supplied is never mutated: the top-level copy (step 4), the
    browser copy (step 7), and the render's copy semantics (step 8) guarantee it.

- Method `web(request) -> Iterator[PrettyPlay]` — the per-test fixture: **carried unchanged**
  (the cache addressing, the marker-extras join, `build_pretty_config`, the runtime
  construction with cleanup disabled, the guarded AllureStepHooks attach, the close).
  The step order of configure is load-bearing: marker first, gates before reads, injection
  before validation, render before the site-slot mapping, validation before the re-store.
- Imported dependencies: `build_pretty_config`, `install_event_log_formatter`,
  `AllureStepHooks` (from `goga_tool_pybuggy/web`); `render_base_url`, `passed_cli_options`
  (from the cell's `render.py` — untouched); `loader_section_of`, `load_fixture_plugins`,
  `BaseLoader`, `PackageLoader` (discovery — untouched); `PrettyConfig` (prettyplay).

**Routine: `install(...)`**
- Type: function; `location`: `goga_tool_pybuggy/plugins/__init__.py`
- **No code change** — only the CODEMANIFEST step-4 annotation wording delta, already in the
  working tree (the web gate registers a plugin that reads the document groups in configure).
  The implementation carries `install()` verbatim.

**Routine: `survey_web_config() -> answers:dict[str, object]`**
- Type: function (TTY survey); `location`: `goga_tool_pybuggy/commands/init/session.py`
- The same six questions in the same order: `provider` (choice openai|anthropic, default
  openai), `generation_model` (required, re-asked), `classification_model` (required,
  re-asked), `site_base_url` (optional free-text Jinja2 template; empty means unset),
  `browser_name` (choice of the five runtime-accepted names — chromium|firefox|webkit|chrome|
  msedge, default chromium; an out-of-matrix name is rejected at the prompt), `headless`
  (confirm, default yes).
- Deltas: the `site_base_url` prompt wording realigns to the CODEMANIFEST annotation — the
  answer writes the **top-level `base_url` key of web.yml**, rendered once at configphase by
  the plugin; the answers dict shape is unchanged (the `site_base_url` answer key keeps its
  name — a survey answer, not a document key); an empty answer feeds the builder as the empty
  string (the payload builder then writes no top-level `base_url`).
- Constraints: no `click.Abort` catching (propagates — the mediator drops the contribution);
  no surveying prompts/attempts/polling/cache keys — the bootstrap documents them as commented
  examples; logging-free TTY practices (`conventions`).

**Routine: `build_web_config_data(answers, autonomous=None) -> data:dict[str, object]`**
- Type: pure function; `location`: `goga_tool_pybuggy/commands/init/session.py`
- **Full replacement** — the surveyed minimum in the nested layout:

```
1. payload = {"strict": False}
2. IF answers["site_base_url"] is a non-empty string:
     payload["base_url"] = answers["site_base_url"]
3. payload["agent"] = {"provider": …, "generation_model": …,
                       "classification_model": …, "interactive": False}
4. payload["browser"] = {"name": …, "headless": …}
5. IF autonomous is True:
     payload["pipelines"] = {"web.automate": {"autonomous": True}}
6. Return the payload (insertion order = the fixed key order strict, base_url, agent,
   browser, pipelines).
```

- Errors: none — pure; the survey owns the re-ask loops, the engine owns the write.
- Edge cases: an empty `site_base_url` writes no `base_url`; `autonomous` absent/None/False
  writes no `pipelines`; the values pass verbatim (no casting); no commented records (the
  documenter owns them); no `site` group.
- Imported dependencies: `WebConfigKeys` (from `goga_tool_pybuggy/plugins` — the key values are
  the dotted paths; data-driven, no duplicated literals), `prettyplay` (the document model the
  payload feeds after validation), `click` (the survey prompt types).

**Routine: `document_web_config_examples(document: CommentedMap) -> document: CommentedMap`**
- Type: pure function (round-trip edit); `location`: `goga_tool_pybuggy/commands/init/bootstrap.py`
- **Full replacement** — the pure signature (the caller owns the load and the write-back):

```
1. Probe: dump the document to text through the shared round-trip instance;
   match ^agent:\n([ \t]+)\S → column = len(group(1)).
   The dump doubles as the marker-detection text.
2. agent = document.get("agent")
   IF not a CommentedMap or empty → no agent records (do not create the group).
3. Walk the agent scalar members in the WebConfigKeys declaration order:
   - tail = member.value.split(".", 1)[1]; flat field = tail (the scalar members' tails
     equal the flat field names)
   - IF tail in agent → active; flush the pending buffer above this key
     (yaml_set_comment_before_after_key + the token column surgery to `column`)
   - ELSE record = f"{tail}: {_WEB_DEFAULTS[flat]}"
     - IF the record text is not already in the probe text → pending.append(record)
4. Polling block: IF "polling" not in agent and "polling:" not in the probe text:
     pending.append("polling:\n  timeout: null\n  delay: 0.5")
   (the flat defaults: polling_timeout None → null, polling_delay 0.5)
5. Flush the remaining pending above the agent group's LAST active key
   (the tail records — the walk order preserved, the polling block last).
6. _document_browser_defaults(shared_instance, document, probe_text) — as today.
7. Return the document.
```

- Record texts (grounded in `PrettyConfig().model_dump()`): `base_url: ''`, `model: ''`,
  `generation_prompt: ''`, `classification_prompt: ''`, `generation_attempts: 3`,
  `healing_attempts: 2`, `llm_request_attempts: 3`, `request_max_tokens: 16384`,
  `send_screenshots: false`, `send_structure: true`, `generation_approve: true`,
  `probe_timeout: 0`, `cache_root: ''`; the polling pair `timeout: null`, `delay: 0.5`.
- The emitted record forms (the design's pins): `"  # base_url: ''"` — hash+1 at the probed
  column; `"  # polling:"` / `"  #   timeout: null"` / `"  #   delay: 0.5"` — hash+1 on the
  head line, hash+3 on the nested lines (the text's own relative indent) at the probed column;
  ruamel's before-comment emission builds one `# ` + record-text token per line, and the token
  column surgery retargets every new token's `start_mark.column` to the probed agent column.
  The canonical layout reference's `#  polling:` / `#    timeout: null` forms are its
  column-0 stylization, not the emitted bytes.
- Mechanics: a module-level round-trip YAML factory (the `preserve_quotes`, width-4096
  settings) shared with the caller so the probe dump and the write-back cannot drift; the
  tail-records position is above the group's last active key (before-comments can only attach
  above a key — a tail pinned below would uncomment to an indented orphan).
- Errors: none — a pure edit; the caller's load/dump errors (OSError, YAMLError, ValueError)
  stay handled by `run_bootstrap`'s existing except arm (exit 1).
- Edge cases: an absent or empty `agent` group → no agent records; the browser walk still
  runs; the group is never created (the survey wrote the group markers). A second run → the
  marker detection finds every record text in the probe dump → nothing pending. Active
  entries, user comments, and key order are never touched. The absent top-level `base_url` is
  never documented — the walk covers only the nested-zone members.
- Implementation-level deletion inside `bootstrap.py`: the `_SITE_BLOCK` constant and the old
  top-level record walk (`_web_example_record`'s flat walk) — replaced by the agent-group
  walk. No contract entity disappears.
- `_document_browser_defaults` is kept (unchanged behavior, re-plumbed to the internal probe
  text); `_scalar_text` and `_WEB_DEFAULTS` are kept.

**Routine: `run_bootstrap(template_mode: bool) -> exit_code:int` — step 3b caller wiring**
- Type: function; `location`: `goga_tool_pybuggy/commands/init/init.py`
- The step-3b wiring replaces the old step-3 call (the old documenter wrote the file itself
  and returned the record list):

```
IF web_written:
    yaml = the shared round-trip instance (preserve_quotes, width 4096)
    document = yaml.load(web_config)
    IF isinstance(document, CommentedMap):
        before = dump-to-text(document)
        document = document_web_config_examples(document)
        after = dump-to-text(document)
        IF after != before:
            web_config.write_text(after, encoding="utf-8")
            logger.info("web config examples documented")
```

- Errors: the existing `(OSError, YAMLError, ValueError)` arm of the bootstrap step catches,
  logs ERROR, and fails the command (exit 1) — unchanged.
- Edge cases: an unchanged document → no write (idempotent, no mtime churn); a non-mapping or
  unparsable document → the documentation is skipped silently (unreachable — the engine wrote
  the file). The old count log drops with the old signature.

**Entity: `BasePage`** — the wording realignment only
- Type: class; `location`: `goga_tool_pybuggy/web/pages.py`
- Replace the four `site.base_url` wordings — the module docstring ("(the top-level
  ``base_url`` key of ``web.yml``)"), the class docstring (Args: "the site base URL source";
  Raises: "the top-level ``base_url`` key of ``web.yml`` is missing or empty"), the `url`
  docstring (the base notation and the trailing-slash sentence), and the raised message:

```
"the site base URL is unset — set the top-level base_url key of web.yml to build page URLs"
```

- Errors: the same `PrettyplayError` at the same points (first use — `url` or the activation
  call, never construction). The runtime slot semantics (`PrettyPlay.site_base_url`) are
  unchanged — the activation's site slot is filled by the plugin's mapping.

### Re-exports

No new re-export blocks. The plugins facade (`goga_tool_pybuggy/plugins/__init__.py`)
`__all__` already carries `WebConfigKeys` and `WebPlugin` — both must stay importable from the
facade after the rewrite (the facade obligations: `WebConfigKeys` for data-driven consumption
by the init cell, `WebPlugin` as the third plugin class). The `commands/init` facade already
exports `build_web_config_data`, `document_web_config_examples`, `run_bootstrap`,
`survey_web_config`; the `web` facade already exports `BasePage`. No `__all__` edit is planned.

### Usages Context

- **`conventions`** (all three cells — `.goga/usages/conventions.md`): the code-writing rules —
  relative imports, docstring style, the Enum style, logging-free TTY practices, testing
  discipline. Where used: every changed entity (the enum declaration, the plugin methods, the
  pure builders, the TTY survey). How exactly: the enum keeps the plain `enum.Enum` form; the
  survey stays logging-free; the tests keep the class-per-domain layout. → mandatory rules M1–M14.
- **`pluginator`** (plugins cell — `.goga/usages/cooks/pluginator.md`): `@define.plugin`,
  `define.option`, the option resolution chain (plugin_config_key → env → CLI → default),
  fixtures as plugin-class methods, the configure() lifecycle discovery, the config-time CLI
  sources. Where used: `WebPlugin` (the three carriers, the constructor, configure, the web
  fixture), `install()`. How exactly: the carriers declare no `plugin_config_key`; the typed
  flags are read raw from the config's CLI options (the `--base-url` pattern); the marker
  registration precedes the gates. The design's pivot: the chain's `plugin_config_key` resolves
  flat top-level keys only — exactly why the group read lives in configure.
- **`jinja2`** (plugins cell — `.goga/usages/cooks/jinja2.md`): the single render engine —
  `Environment`/`StrictUndefined`, the custom `match_re` test, the required-dependency
  contract. Where used: configure step 8 (the top-level `base_url` render, through render.py's
  `render_base_url`). How exactly: one render, on a copy, against the environment plus
  `passed_cli_options(config)`; the rendered value reaches the activation.
- **`prettyplay`** (all three cells — `.goga/usages/cooks/prettyplay.md`): the flat
  `PrettyConfig` model (the field table, the validators, the browser matrix, the endpoint
  scheme rule, the site http/https rule), the explicit config layer, `PrettyPlay`
  construction, `BrowserConfig`/`SiteConfig`. Where used: configure steps 9–10 (the mapping
  target and the validation gate), the documenter (the re-mapped flat defaults), the payload
  builder's target model, the web cell's runtime consumption. How exactly: `model_validate` on
  the mapped payload; `PrettyConfig().model_dump()` for the documenter's record texts;
  `build_pretty_config` in the fixture consumes the activation.
- **`allure-pytest`** (plugins + web cells — `.goga/usages/cooks/allure-pytest.md`): the
  guarded allure import, the StepHooks-to-Allure mapping. Where used: the web fixture's
  conditional `AllureStepHooks` attach; the formatter is NOT allure-gated. Unchanged by this
  design — the fixture contract is carried over.
- **`click`** (commands/init cell — `.goga/usages/cooks/click.md`): the command wrapper, flag
  validation, the prompt/confirm primitives. Where used: `survey_web_config` (prompt/confirm),
  the bootstrap gates. Unchanged — the six prompts keep their shapes; `click.Abort` propagates.
- **`ruamel-yaml`** (commands/init cell — `.goga/usages/cooks/ruamel-yaml.md`): the round-trip
  load/modify/dump with comment preservation. Where used: `document_web_config_examples` (the
  probe, the before-comment pinning, the token column surgery), the step-3b caller (the load,
  the dump-compare). How exactly: the shared round-trip instance (preserve_quotes, width 4096);
  `yaml_set_comment_before_after_key` flushes; `start_mark.column` retargeting; a `StringIO`
  probe dump.
- **`goga-scaffold`, `goga-onboarding`, `goga-onboarding-hooks`, `goga-onboarding-questions`,
  `goga-onboarding-generator`** (commands/init cell): the session run, the hook context, the
  question records, the buffered tool config serialization; the scaffold engine for template
  mode. Unchanged contracts — the only deltas are the payload shape (nested) and the survey
  wording; the engine writes the file exactly as before.

### Imported Usages

- `api AS api_usage` from `goga_tool_pybuggy/api` (`goga_tool_pybuggy/api/.usages/api.md`) —
  untouched by this change (the api plugin contract carried verbatim); referenced by the
  plugins cell's global annotations.
- `registration`, `discovery` from `goga_tool_pybuggy/plugins/loaders`
  (`goga_tool_pybuggy/plugins/loaders/.usages/{registration,discovery}.md`) — the install gate
  and the loader section read (configure leaves discovery to the constructor).
- `sandbox-session` from `goga_tool_pybuggy/sandbox`
  (`goga_tool_pybuggy/sandbox/.usages/sandbox-session.md`) — untouched.
- `pybuggy-web` from `goga_tool_pybuggy/web`
  (`goga_tool_pybuggy/web/.usages/pybuggy-web.md`, imported by the plugins and the
  commands/init cells) — the consumer meaning of the surveyed fields and the runtime the
  fixture builds; already realigned to the grouped layout (Task 9 verifies).
- `configuration`, `autonomy` from `goga_tool_pybuggy/config`
  (`goga_tool_pybuggy/config/.usages/{configuration,autonomy}.md`, imported by the
  commands/init cell) — the specs schema and the pipelines axis shape; the web payload's
  `pipelines` section follows the same autonomy contract (foreign to the plugin, consumed by
  the tool's own resolver).

### Local Usages

None. No new usage file is created; no existing usage file is edited by this plan (all five
realigned files — `plugins/.usages/enable.md`, `commands/init/.usages/config-build.md`,
`commands/init/.usages/init.md`, `web/.usages/pybuggy-web.md`,
`assets/conventions.md` — are already current in the working tree; Task 9 verifies them).

### External Dependencies

- **prettyplay** (`>=0.0.4,<0.1.0`) — the flat validation model `PrettyConfig`, the library
  defaults (`PrettyConfig().model_dump()`), the forbid rules naming dotted paths; NOT changed.
- **pluginator** (`>=1.0.0,<1.1.0`) — the plugin framework, the option chain, the configure
  lifecycle, `plugin_config` (the parsed document the group read consumes).
- **pydantic 2** (`>=2.0`) — the validation gate (`model_validate`, the chained detail).
- **jinja2** (`>=3.1`) — the `base_url` render (via the untouched `render.py`).
- **ruamel.yaml** (`>=0.18`) — the round-trip documenter (verified library behavior: comment
  tokens and the `start_mark.column` surgery).
- **click** (`>=8.0`) — the survey prompts.
- **pytest** (`>=9.0`, test extra) — the suite; `pytest.MonkeyPatch`, `tmp_path`,
  `pytest.raises`.
- **ruff** (`>=0.15.0`) — the linter/formatter (M15–M16).

No new dependency is introduced. The repository virtualenv (Task 1) carries all of them via
`pip install -e ".[test]"`.

### Interaction Diagram (verbatim from the design)

```
                      ONBOARDING — the commands/init cell
 ┌──────────────────┐  answers     ┌───────────────────────┐  payload    ┌───────────────┐
 │ survey_web_config │────────────▶│ build_web_config_data  │────────────▶│ amend_pybuggy │
 │ (session.py)      │              │ (session.py)           │             │ _config hook  │
 └──────────────────┘              └───────────────────────┘             └───────┬───────┘
                                     nested minimum, fixed order          engine-buffered
                                                                           tool config file
 ┌─────────────────────────┐ round-trip load/dump  ┌────────────────────────────▼──┐
 │ run_bootstrap step 3b   │◀────────────────────▶ │ .goga/tools/pybuggy/web.yml   │
 │ (init.py)               │                       │  strict / base_url / agent /   │
 └───────────┬─────────────┘                       │  browser (+ pipelines)        │
             │ document (CommentedMap)             └───────────────────────────────┘
             ▼
 ┌─────────────────────────┐  pure edit: agent records + polling block + browser records
 │ document_web_config_    │  (bootstrap.py — round-trip, idempotent, never touches actives)
 │ examples                │
 └─────────────────────────┘

                      RUNTIME — the plugins cell, then the web cell
 pytest_configure (configphase, single-threaded, before any collection)
 ┌────────────────────────────┐ typed flags      ┌────────────────────────────────────┐
 │ pluginator option loading  │──(raw read)────▶ │ WebPlugin.configure                │
 │ 3 CLI carriers, no keys   │                  │ 1  marker registration             │
 └────────────────────────────┘                 │ 2  typed flags raw                 │
                                                │ 3  parse guard (unparsable/        │
                                                │    non-mapping → clean errors)    │
                                                │ 4  foreign drop + empty gate       │
                                                │ 5  top-level allowlist — HARD CUT  │
                                                │ 6  nested walk / riding collection │
                                                │ 7  endpoint injection (copy)       │
 web.yml ──(document)──────────────────────────▶ │ 8  base_url render (once, copy)   │
                                                │ 9  nested→flat mapping             │
                                                │ 10 PrettyConfig.model_validate     │
                                                │ 11 strict/interactive re-store     │
                                                │ 12 PRETTYPLAY_* env scrub          │
                                                │ 13 event log formatter install     │
                                                └───────────────┬────────────────────┘
                                                                │ activation (PrettyConfig)
 ┌────────────────────────────┐ prompt extras   ┌──────────────▼────────────────────┐
 │ pybuggy_generation_prompt   │───────────────▶ │ web fixture (per test)            │
 │ markers on request.node     │                 │ build_pretty_config → PrettyPlay   │
 └────────────────────────────┘                 └──────────────┬─────────────────────┘
                                                               │ runtime.site_base_url
                                                               ▼
                                                ┌────────────────────────────────────┐
                                                │ BasePage.url (web cell)            │
                                                │ <base>/<path>, slashes normalized; │
                                                │ unset base → PrettyplayError      │
                                                │ naming the top-level base_url     │
                                                └────────────────────────────────────┘
```

### Data Flows (verbatim from the design)

1. **The onboarding contribution.** `survey_web_config` returns the six answers
   (`provider`, `generation_model`, `classification_model`, `site_base_url`, `browser_name`,
   `headless`); `build_web_config_data` maps them into the nested payload (fixed order
   `strict`, `base_url`, `agent`, `browser`, `pipelines`); the amendment hook buffers the
   payload; the onboarding engine serializes and writes `.goga/tools/pybuggy/web.yml`; later,
   `run_bootstrap` step 3b loads the written file round-trip, calls the pure documenter, and
   writes it back when the dump changed.
2. **The configphase compose.** The pluginator chain resolves only the three CLI carriers
   (no config keys exist for the document values); `WebPlugin.configure` reads the document
   from `plugin_config`, gates it (parse → empty → allowlist), walks the groups into the flat
   payload with riding unknowns under dotted paths, injects a typed `--browser-endpoint` into
   a copy of the browser group, renders the top-level `base_url` once, validates through
   `PrettyConfig.model_validate`, re-stores `strict`/`interactive` from the validated
   activation plus the typed flags, scrubs the library env, installs the formatter.
3. **The per-test runtime.** The `web` fixture reads the activation, the resolved
   `strict`/`interactive` options, and the marker extras; `build_pretty_config` builds the
   explicit library config; the runtime's `site_base_url` (filled from the activation's site
   slot) feeds `BasePage.url`.

---

## Facts

- The working tree (branch `web-config-update`) already carries the updated contract layer,
  uncommitted: the three CODEMANIFESTs, the four cell usage files, and
  `assets/conventions.md`. They are the contract this plan implements — read-only for the
  implementation agent (M19/M21).
- The source layer is still the flat implementation: `WebConfigKeys` is a
  `str, Enum` with 23 flat members (`SITE` included); `WebPlugin` declares twenty
  `plugin_config_key` option directives; `configure()` validates the resolved option values
  (not a group read); `build_web_config_data` emits the flat payload with the `site` group;
  `document_web_config_examples(config_path) -> list[str]` loads and writes the file itself
  and walks the flat members with a `_SITE_BLOCK`; `run_bootstrap` step 3 calls it by path;
  `BasePage` names the `site.base_url` directive in four wordings.
- The canonical layout reference (the target structure; commented lines are the documenter's
  example records, uncommented lines one active state — the init-written minimum plus active
  `base_url` entries):

```yaml
strict: false

base_url: https://some-url

agent:
  provider: anthropic
  base_url: 'https://some-host/api/anthropic'
#  model: ''
  generation_model: some-model
  classification_model: some-model
#  generation_prompt: ''
#  classification_prompt: ''
  interactive: false
#  generation_attempts: 3
#  healing_attempts: 2
#  llm_request_attempts: 3
#  request_max_tokens: 16384
#  send_screenshots: false
#  send_structure: true
#  generation_approve: true
#  probe_timeout: 0
#  cache_root: ''
#  polling:
#    timeout: null
#    delay: 0.5

browser:
  name: chrome
  # screen: ''
  # endpoint: ''
  # accept_dialogs: false
  # speed: 100
  # timeout: 30
  # ignore_https_errors: false
  headless: false

pipelines:
  web.automate:
    autonomous: true
```

- Untouched files: `goga_tool_pybuggy/plugins/render.py`, `goga_tool_pybuggy/web/pretty.py`,
  `goga_tool_pybuggy/plugins/install` step order (`__init__.py` — only the annotation wording
  delta, already in the contract), `defaults.WEB_CONFIG_FILE`, `_scrub_prettyplay_env`,
  `web_cache_path`, the marker help line, the fixture algorithm, `PluginConfigKeys`, the
  loaders machinery.
- The repository virtualenv does not exist in a fresh environment; the conventions require
  virtualenv execution ("create it if missing"). `pytest` config lives in
  `pyproject.toml [tool.pytest.ini_options]` (this repo's own suite — the root `pytest.ini`
  mandate of the packaged consumer convention applies to generated consumer projects, not to
  this repo).
- `.githooks/commit-msg` and `.githooks/pre-push` reject `Co-Authored-By` trailers;
  `core.hooksPath` is not configured in this checkout — the rule applies by policy (M17).
- No REPL-specific practice exists in the project; the REPL verification cycle rules (M22–M26)
  adapt the conventions' environment and validation rules into the per-step workflow.
- New shared test constants (from the design): `NESTED_DOCUMENT` — the full nested web.yml
  (strict false, base_url template, the agent group with every scalar, agent.polling with both
  keys, the browser group); `OLD_FLAT_DOCUMENT` — a former-release flat web.yml (provider,
  model, site, browser, polling_timeout, polling_delay at top level) — the hard-cut input;
  `SURVEYED_MINIMUM` — the payload `build_web_config_data` returns for the canonical answers.
- Existing test doubles carry over: `_FakePytestConfig` (the pluginator config double),
  `_configured_plugin` (the configphase harness), `VALID_DOCUMENT` (re-based to the nested
  layout), the marker/fixture helpers; `_WEB_CONFIG_SOURCE` (re-based), `_seed_web_config`
  (writes the nested minimum), the pinned `_WEB_LAYOUT` expected Dockerfile bytes.
- The subprocess integration suite makes `goga_tool_pybuggy` importable in the subprocess via
  a source-root `PYTHONPATH` and shims `resq` in the scratch project's conftest — carried.

## Gap Analysis

- **Missing contract entities:** none (modification mode).
- **`WebConfigKeys`** — 23 flat members → 25 dotted members; `SITE` removed; `AGENT`,
  `AGENT_POLLING` group markers added; `BASE_URL` re-purposed (the tested-site address; the
  LLM endpoint moves under `agent.base_url`); declaration order pinned; the plain
  `enum.Enum` form replaces the `str, Enum` mixin.
- **`WebPlugin`** — twenty `define.option` directives carrying a `plugin_config_key` to delete
  (provider, base_url, model, the generation/classification pair, the prompt pair, interactive,
  the four attempt keys, request_max_tokens, the two send keys, generation_approve,
  probe_timeout, cache_root, site, browser, the polling pair); three CLI carriers keep their
  declarations minus their `plugin_config_key` (strict, interactive) or unchanged
  (browser_endpoint); `configure()` rewritten from the option-value assembly into the 13-step
  group read; the class docstring realigned; the `web` fixture carried.
- **`survey_web_config`** — code shape unchanged; the `site_base_url` prompt wording realigns
  to the top-level `base_url` destination.
- **`build_web_config_data`** — flat payload (provider/models at top level + the `site` group
  + flat `strict`/`interactive`) → the nested payload (strict, base_url?, agent{4 keys incl.
  interactive false}, browser{2 keys}, pipelines last).
- **`document_web_config_examples`** — `(config_path) -> list[str]` self-writing →
  `(document) -> CommentedMap` pure; the flat walk + `_SITE_BLOCK` + `_web_example_record`
  → the agent-group walk + the polling block + the column surgery; a module-level shared
  round-trip factory appears; `_document_browser_defaults` re-plumbed to the probe text.
- **`run_bootstrap`** — step 3's path-based call → step 3b's round-trip load → pure call →
  dump-compare write; the count log drops.
- **`BasePage`** — four `site.base_url` wordings → the top-level `base_url` wordings.
- **Missing facade exposure:** none — verify the three facades keep their `__all__` members
  importable.
- **Incorrect location placement:** none.
- **API mismatches:** the documenter's signature (the 1A fix) — pinned by
  `test_writer_signature_matches_contract` (`{"document": CommentedMap, "return": CommentedMap}`).
- **Behavioral mismatches:** the error texts (the empty gate message; the hard-cut message),
  the render routing (present-but-unrenderable top-level `base_url` → the site slot, never the
  flat LLM-endpoint field), the null-group semantics, the riding rules, the polling
  member-wise mapping, the typed-endpoint verbatim authority ("" included).
- **Existing code reused:** `_scrub_prettyplay_env`, `web_cache_path`, `_readable_node_name`,
  the fixture body, `render.py`, `pretty.py`, `_document_browser_defaults`, `_scalar_text`,
  `_WEB_DEFAULTS`, the column-surgery technique, `install()`, the test doubles.
- **Test coverage gaps:** 30 scenarios of the design (traced below per task) plus the carried
  suite re-base — the current suite still asserts the flat layout (e.g. the site-group render
  tests, the option-resolution tests, the `# site:` record assertions).
- **Missing visibility in workspace or git:** the implementation is not started (no source
  change on the branch yet); docs (`docs/**`) and packaged skills (`goga_tool_pybuggy/skills/**`)
  still show the flat layout.

---

## Tasks

> **Package ordering rule** (the design's pinned implementation order): `plugins` cell first
> (`web_plugin.py`), then the `commands/init` cell (`session.py` → `bootstrap.py` + `init.py`),
> then the `web` cell (`pages.py` wordings), then the cross-cell tests, then the docs and the
> packaged skills, then the final verification. Within each coding task, contract tests are
> written first (TDD workflow). Every task follows the Mandatory Convention Rules
> (M1–M26) — in particular the REPL verification cycle (M22–M26): one venv interpreter
> (Task 1), editable-install hot reload, continuous interactive evaluation after every step,
> verified code migrated into the `location` files, no debug residue.

### Task 1: Repository virtualenv and toolchain bootstrap (infrastructure)

This task prepares the execution environment every later task evaluates in (M1, M22–M26): the
repository virtualenv with an editable install of the package and its test extras, the baseline
of the untouched suite, and the lint baseline. Nothing in the source tree changes here.

**Usages relevant to this task:**
- `conventions`: "Execute all code within a virtualenv environment — create it if missing";
  the validation-command table (`pytest tests/ -x`, `ruff check <src>/`).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: environment bootstrap only; no source or test edit.
- [x] If `.venv/` is missing in the repository root: create it and install the package editable with
      the test extras — `python3 -m venv .venv && .venv/bin/pip install -e ".[test]"`.
      If a compliant virtualenv already exists (an activated one), verify instead of recreating:
      `.venv/bin/python -c "import prettyplay, pluginator, pytest, ruamel.yaml, jinja2, click, pydantic"`.
- [x] Record the interpreter used for all later evaluation (M22): every later command runs through
      `.venv/bin/python` / `.venv/bin/pytest` / `.venv/bin/ruff` (or the equivalent activated venv).
- [x] Verify the editable install is hot (M23): touch nothing, run
      `.venv/bin/python -c "import goga_tool_pybuggy.plugins as p; print(p.__file__)"`
      and confirm the path resolves inside the repository working tree (not site-packages).
- [x] Baseline the untouched suite: `.venv/bin/pytest tests/ -x -q` — all green (the flat
      implementation still matches the not-yet-rebased tests). If red, stop and report — do not
      start Task 2 on a broken baseline.
- [x] Baseline the lint: `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — clean.
- [x] Baseline the contract lint (read-only): `goga lint` — 27 cells, 0 errors.
- [x] Lint: nothing changed — re-run `.venv/bin/ruff check goga_tool_pybuggy/ tests/` to close.

### Task 2: `WebConfigKeys` and `WebPlugin` — the grouped layout, the group read, the hard cut (TDD coding)

Covers the two contract entities of `goga_tool_pybuggy/plugins/web_plugin.py` (same `location` —
one task): the 25-member `WebConfigKeys` re-base and the `WebPlugin` rewrite (delete the twenty
`plugin_config_key` directives, keep the three CLI carriers, rewrite `configure()` as the
13-step compose, carry the fixture). The full algorithm, the mapping table, the error texts and
the edge cases are pinned in **Context → Contract Surface → `WebConfigKeys` / `WebPlugin`**
above and are binding here. Carry verbatim: the parse-guard and validation error texts,
`_scrub_prettyplay_env`, `web_cache_path`, `_readable_node_name`, the marker help line, the
fixture algorithm, `render.py` and `pretty.py` untouched. The class docstring realigns to the
grouped layout (the group read, the single loading path, the activation holding the
library-shaped validated model with the site slot filled from the rendered top-level
`base_url`).

**Usages relevant to this task:**
- `pluginator`: `@define.plugin`, `define.option` WITHOUT `plugin_config_key`, the
  `configure()` lifecycle discovery, the config-time CLI sources (the raw typed-flag read, the
  `--base-url` authority pattern), fixtures as plugin-class methods.
- `prettyplay`: `PrettyConfig.model_validate` (the single caster and validator — the plugin
  casts nothing before it), the forbid rules naming `agent.foo` / `agent.polling.foo` dotted
  paths, the site http/https rule, the browser matrix.
- `jinja2`: the step-8 render via `render_base_url` (StrictUndefined, `match_re`, whitespace
  normalization) against `{**environ, **passed_cli_options(config)}`.
- `allure-pytest`: the guarded allure import and the conditional `AllureStepHooks` attach inside
  the carried `web` fixture — unchanged behavior, carried verbatim with the fixture.
- `registration`, `discovery` (the loaders practices, Imported): the install gate and the
  loader-section read stay untouched — the constructor keeps its discovery behavior
  (an unparsable document defers to the configure-time gate).
- `conventions`: the enum style, relative imports, docstrings, logging (the env scrub keeps its
  one INFO line naming the scrubbed variables).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: the plugins cell (`web_plugin.py` +
      `tests/plugins/test_web_plugin_keys.py` + `tests/plugins/test_web_plugin.py`).
- [x] **Contract tests** (written FIRST, expected to fail): create the re-based
      `tests/plugins/test_web_plugin_keys.py` with the three key-set scenarios below, and the
      option-surface scenario in `tests/plugins/test_web_plugin.py`
      (`test_web_plugin_declares_the_three_cli_carriers_only`) — plus re-base
      `test_web_plugin_declares_the_web_options` to the three-carrier inventory.
- [x] **Code — `WebConfigKeys`**: replace the enum with the plain `enum.Enum`, 25 members in the
      pinned declaration order (values = full dotted key paths; `SITE` gone; `AGENT`,
      `AGENT_POLLING` markers in; `BASE_URL` re-purposed); realign the docstring to the
      contract annotation (the grouped layout, the dual role: allowlist + walk order, the
      absent top-level `base_url` staying undocumented, the browser nested keys deliberately
      absent).
- [x] **Code — option surface**: delete the twenty config-key directives (and their
      `_default_*` class constants — the library defaults now flow through `model_validate`
      alone); keep exactly three `define.option` directives, none with `plugin_config_key`:
      strict (`--strict-mode`, store-true), interactive (`--interactive`, store-true),
      browser_endpoint (`--browser-endpoint`, store, nullable).
- [x] **Code — `configure()` rewrite**, steps in the pinned order (evaluate interactively after
      each step per M24, then the focused pytest selection):
      1. the marker registration (before every gate);
      2. the raw typed-flag read;
      3. the parse guard (carried texts);
      4. the top-level `dict()` copy + the foreign drop (`pipelines`, `loader`) + the empty gate
         (the re-based message naming "the agent group with provider and the browser group with name");
      5. the top-level allowlist from the enum's top-level member values — the hard-cut error
         naming web.yml and every offending key in document order with the migration guidance;
      6. the nested walk with the riding collection (null sections absent, scalar sections ride
         whole under their dotted paths, unknown agent/polling keys ride dotted);
      7. the typed-endpoint injection into a browser copy (a missing/null group created; ""
         verbatim);
      8. the top-level `base_url` render (a non-empty string renders once through
         `render_base_url` against env + `passed_cli_options`, on a copy; a present-but-
         unrenderable value skips the render and rides into the site slot as
         `{"base_url": <raw>}` — never the flat `base_url` field);
      9. the mapping table (strict = `copy.get("strict")`);
      10. `PrettyConfig.model_validate(payload)` — the ValidationError chains into the
          configphase ValueError naming the document;
      11. the strict/interactive re-store from the validated activation plus the typed flags;
      12. the env scrub (one INFO log naming the variables);
      13. `install_event_log_formatter()`.
- [x] **Code** — realign the module and class docstrings; delete the dead flat residues (no
      debug residue per M25).
- [x] **Interface verification**: run the contract tests —
      `.venv/bin/pytest tests/plugins/test_web_plugin_keys.py tests/plugins/test_web_plugin.py -k
      "keys or declares" -q` — all pass.
- [x] **Logic tests** — re-base the carried suite and add the design's scenarios. The shared
      constants go in `tests/plugins/test_web_plugin.py`: `NESTED_DOCUMENT`, `OLD_FLAT_DOCUMENT`,
      `SURVEYED_MINIMUM` (the design's General Setup); `VALID_DOCUMENT` re-based to the nested
      layout. Carry and re-base: `test_configure_drops_the_pipelines_section_before_validation`,
      `test_configure_does_not_mutate_the_read_document`,
      `test_configure_resolves_modes_from_the_validated_document`,
      `test_configure_fails_configphase_on_invalid_document` (the pydantic detail chained),
      `test_configure_fails_configphase_on_off_matrix_browser_name`,
      `test_configure_accepts_http_cdp_endpoint`,
      `test_configure_fails_configphase_on_invalid_typed_endpoint`,
      `test_configure_browser_endpoint_creates_the_missing_browser_section`,
      `test_configure_browser_endpoint_overrides_a_null_browser_section`,
      `test_configure_registers_the_generation_prompt_marker`,
      `test_configure_registers_the_marker_before_the_document_gates`,
      `test_configure_installs_the_event_log_formatter_unconditionally`, the render-family tests
      (now over the top-level `base_url`), the CLI-authority family, and the fixture/cache-path
      suites (unchanged). The design's scenarios, verbatim:
      - `test_web_config_keys_exposes_twenty_five_members` — `len(WebConfigKeys) == 25`;
        `[(m.name, m.value) for m in WebConfigKeys] == _CONTRACT_MEMBERS` (the 25 pinned pairs,
        FILENAME "web.yml" … AGENT_POLLING "agent.polling", AGENT_POLLING_TIMEOUT
        "agent.polling.timeout", AGENT_POLLING_DELAY "agent.polling.delay", BROWSER "browser");
        the declaration order is the contract order (`list(WebConfigKeys)`).
      - `test_web_config_keys_top_level_members_are_the_allowlist` — the set
        `{STRICT, BASE_URL, AGENT, BROWSER}` values == `{"strict", "base_url", "agent", "browser"}`.
      - `test_web_config_keys_agent_scalars_mirror_flat_fields` — the tails
        `[m.value.split(".", 1)[1] for m in the agent scalars]` ==
        `["provider", "base_url", "model", "generation_model", "classification_model",
        "generation_prompt", "classification_prompt", "interactive", "generation_attempts",
        "healing_attempts", "llm_request_attempts", "request_max_tokens", "send_screenshots",
        "send_structure", "generation_approve", "probe_timeout", "cache_root"]`;
        `AGENT_POLLING_TIMEOUT.value == "agent.polling.timeout"`,
        `AGENT_POLLING_DELAY.value == "agent.polling.delay"`.
      - `test_web_plugin_declares_the_three_cli_carriers_only` — the declared option set ==
        `{"strict", "interactive", "browser_endpoint"}`; no option's `plugin_config_key` is set.
      - `test_configure_maps_the_nested_document_into_the_activation` —
        `_configured_plugin(NESTED_DOCUMENT)` with `SITE_HOST=example.test` in the env and
        `base_url: "https://{{ SITE_HOST }}/app"`; asserts
        `plugin.activation.site.base_url == "https://example.test/app"`, the provider, the flat
        LLM `base_url`, `polling_timeout`, `polling_delay`, `browser.name` — every nested group
        in the right flat slot, the rendered (never raw) site value.
      - `test_configure_fills_library_defaults_from_surveyed_minimum` — over the surveyed
        minimum document; `provider` the answered value, `model == ""`, `polling_timeout is
        None`, `polling_delay == 0.5`, `site.base_url == ""`.
      - `test_configure_reads_typed_cli_flags_raw` (carried, re-based) —
        `cli={"--strict-mode": True, "--interactive": True}` over a document with
        `strict: false` / `agent.interactive: false`; `plugin.strict is True and
        plugin.interactive is True`.
      - `test_configure_injects_typed_endpoint_into_browser_copy` — the typed
        `ws://127.0.0.1:9222` lands on the activation's browser and the original document's
        browser mapping gains no `endpoint` key (the copy rule).
      - `test_configure_registers_marker_and_installs_formatter` (carried) — the marker lands
        on `addinivalue_line("markers", …)` before the gates; the formatter installed
        unconditionally.
      - `test_configure_fails_configphase_on_flat_layout_document` (THE hard cut) —
        `_configured_plugin(OLD_FLAT_DOCUMENT)`; `pytest.raises(ValueError)` with the message
        containing `"web.yml"`, `"provider"`, `"site"`, `"model"`, `"polling_timeout"`,
        `"polling_delay"`, `"unknown top-level keys"`.
      - `test_configure_fails_configphase_on_unknown_top_level_key` — the nested document plus
        top-level `extra: 1`; the message names `"web.yml"` and `"extra"`, not the nested groups.
      - `test_configure_fails_configphase_on_unknown_agent_key` —
        `agent: {provider: openai, foo: 1}`; `"agent.foo"` in the chained pydantic detail,
        `"web.yml"` in the message.
      - `test_configure_fails_configphase_on_unknown_polling_key` —
        `agent: {provider: openai, polling: {timeout: null, foo: 1}}`;
        `"agent.polling.foo"` in the chained detail.
      - `test_configure_fails_configphase_on_scalar_agent_section` — `agent: openai`;
        `"agent"` named in the chained detail (the whole-value ride).
      - `test_configure_fails_configphase_on_scalar_polling_section` —
        `agent: {provider: openai, polling: 5}`; `"agent.polling"` named in the chained detail.
      - `test_configure_fails_configphase_on_empty_document` — a document of only
        `pipelines`/`loader`; the message names `"web.yml"` and "the agent group with provider
        and the browser group with name".
      - `test_configure_fails_configphase_on_non_mapping_and_unparsable` (carried) — a list
        document; a `":\n"` document; the carried texts.
      - `test_configure_base_url_unknown_variable_fails_configphase` (carried, re-based) —
        `base_url: "https://{{ UNKNOWN_VAR }}"`; `pytest.raises(UndefinedError)` — the raw
        render error, no document naming.
      - `test_configure_agent_polling_partial_applies_half` — `agent.polling: {timeout: 30}`;
        `polling_timeout == 30`, `polling_delay == 0.5`.
      - `test_configure_absent_agent_group_keeps_library_defaults` —
        `{browser: {name: chromium}}` validates; `provider == "openai"`.
      - `test_configure_null_agent_and_browser_groups_with_typed_endpoint` — `agent:` null and
        `browser:` null with the typed endpoint; validates; the endpoint lands in the created
        browser group; the agent null rides as absent.
      - `test_configure_base_url_non_string_rides_into_validation` — `base_url: [1, 2]`; the
        pydantic detail names `site.base_url` (never a render TypeError; the flat `base_url`
        field is not named).
      - `test_configure_empty_top_level_base_url_keeps_the_agent_endpoint` — top-level
        `base_url: ""` with `agent.base_url: "https://llm.example"`; no error;
        `activation.site.base_url == ""` and `activation.base_url == "https://llm.example"`.
      - `test_configure_empty_typed_endpoint_forces_local_launch` — the document with
        `browser: {name: chromium, endpoint: "ws://old"}` and the typed `--browser-endpoint=""`;
        `activation.browser.endpoint == ""`.
- [x] **Debugging**: `.venv/bin/pytest tests/plugins/ -x -q` — fix the implementation until all
      plugins-cell tests pass (do NOT fix test code to make a contract violation pass).
- [x] **Contract re-verification**: the facade still exports `WebConfigKeys` and `WebPlugin`;
      the option surface is exactly the three carriers; the 13-step order holds (marker before
      gates, gates before reads, injection before validation, render before the site-slot
      mapping, validation before the re-store); the reader's document is never mutated.
- [x] **Lint**: `.venv/bin/ruff format goga_tool_pybuggy/plugins/web_plugin.py
      tests/plugins/test_web_plugin.py tests/plugins/test_web_plugin_keys.py` then
      `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — green (M16).

### Task 3: `commands/init` — the nested payload builder and the realigned survey (TDD coding)

Covers the two contract routines of `goga_tool_pybuggy/commands/init/session.py`:
`build_web_config_data` (full replacement — the nested payload in the fixed key order) and
`survey_web_config` (the `site_base_url` prompt wording realigned to the top-level `base_url`
destination; the answers shape unchanged). `amend_pybuggy_config` needs no code edit — its
step-5/8 wording deltas are annotation-level (already in the contract); the existing
participation tests keep passing.

**Usages relevant to this task:**
- `conventions`: the pure-builder style, type hints, testing discipline.
- `prettyplay`: the document model the payload feeds after validation (the payload itself is
  never validated flat — the direct `PrettyConfig.model_validate(payload)` test dies here).
- `click`: the prompt/confirm primitives; `click.Abort` propagates.
- `goga-scaffold`, `goga-onboarding`, `goga-onboarding-hooks`, `goga-onboarding-questions`,
  `goga-onboarding-generator`: unchanged engine contracts — the session run, the hook context,
  the question records, the buffered tool-config serialization; only the payload shape (nested)
  and the survey wording change; the engine writes the file exactly as before.
- `WebConfigKeys` (Imports): the dotted key values are the payload's data-driven key source.
- `autonomy` (Imports, `goga_tool_pybuggy/config/.usages/autonomy.md`): the payload's
  `pipelines` entry `{"web.automate": {"autonomous": True}}` follows the autonomy axis shape —
  foreign to the plugin, consumed by the tool's own resolver (re-verified by the web-axis
  storage tests of Task 6).
- `configuration` (Imports, `goga_tool_pybuggy/config/.usages/configuration.md`): the buffered
  payload obeys the config schema (language, build.review.skip, dockerfile, tools) — the web
  minimum joins it without disturbing the other axes.

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: the session builders of the init cell
      (`session.py` + `tests/commands/init/test_session.py`).
- [x] **Contract tests** (written FIRST, expected to fail): re-base the payload tests of
      `TestBuildWebConfigData` to the nested shape (below) and add the builder-signature pin —
      `(answers: dict[str, object], autonomous: bool | None = None) -> dict[str, object]` (the
      existing signature-row test covers it — verify, don't weaken).
- [x] **Code — `build_web_config_data`**: implement the six-step algorithm verbatim (Context →
      Contract Surface); the payload keys read from the `WebConfigKeys` dotted values
      (data-driven); the fixed insertion order `strict`, `base_url`, `agent`, `browser`,
      `pipelines`; the `agent` group always present with the three surveyed members plus
      `interactive: false`; no `site` group; no commented records; no casting.
- [x] **Code — `survey_web_config`**: realign the `site_base_url` prompt wording to the
      CODEMANIFEST annotation (the tested site's base URL — a Jinja2 template; the answer
      writes the top-level `base_url` key of web.yml, rendered once at configphase by the
      plugin); keep the six prompts' shapes, the required re-ask loops, the browser matrix, the
      `click.Abort` propagation, the logging-free TTY practice.
- [x] **Interface verification**: `.venv/bin/pytest tests/commands/init/test_session.py -k
      "signature or exports" -q` — all pass.
- [x] **Logic tests** — re-base and add (the design's scenarios, verbatim):
      - `test_build_web_config_data_payload_shape` — for the canonical answers
        (`provider: anthropic`, the two models, `site_base_url: "https://{{ HOST }}"`,
        `browser_name: firefox`, `headless: True`) and `autonomous=False`:
        `list(payload) == ["strict", "base_url", "agent", "browser"]`; `payload["strict"] is
        False`; `payload["base_url"] == "https://{{ HOST }}"`; `payload["agent"] ==
        {"provider": "anthropic", "generation_model": "claude-3-7",
        "classification_model": "claude-3-7", "interactive": False}`; `payload["browser"] ==
        {"name": "firefox", "headless": True}`.
      - `test_build_web_config_data_empty_site_answer_writes_no_base_url` — `site_base_url=""`,
        `autonomous=None`; `"base_url" not in payload`;
        `list(payload) == ["strict", "agent", "browser"]`.
      - `test_build_web_config_data_enabling_answer_emits_the_web_axis` (carried) —
        `autonomous=True`; `payload["pipelines"] == {"web.automate": {"autonomous": True}}`;
        `list(payload)[-1] == "pipelines"`.
      - Re-base `test_build_web_config_data_non_empty_site_answer_writes_the_site_group` → the
        non-empty answer writes the top-level `base_url` (no `site` group).
      - Delete `test_build_web_config_data_site_payload_validates_and_maps` and
        `test_build_web_config_data_payload_validates_and_maps` (the direct flat
        `PrettyConfig.model_validate(payload)` assertions) — the nested payload no longer
        validates flat.
      - `test_build_web_config_data_payload_survives_the_plugin_mapping` (the replacement) —
        the payload written to a scratch web.yml and driven through the plugin's mapping: build
        the payload, write it under a tmp cwd's `.goga/tools/pybuggy/web.yml`, load it, and run
        it through `WebPlugin.configure` using the plugins-cell harness (import
        `_FakePytestConfig`/`_configured_plugin` from `tests.plugins.test_web_plugin`, or
        replicate the minimal double locally if the import proves brittle); asserts the
        activation validates and `plugin.activation.provider ==` the answered provider.
      - Re-base `TestSurveyWebConfig`: the six questions keep their order, defaults, and re-ask
        behavior; the `site_base_url` prompt now names the top-level `base_url` destination
        (assert the new wording where the old test pinned the prompt text); the answers dict
        shape is unchanged.
- [x] **Debugging**: `.venv/bin/pytest tests/commands/init/test_session.py -x -q` — fix the
      implementation until all session tests pass.
- [x] **Contract re-verification**: the facade still exports `build_web_config_data` and
      `survey_web_config`; the payload matches the canonical layout reference (the top-level
      `base_url`, no `site` group); the builder casts nothing.
- [x] **Lint**: `.venv/bin/ruff format goga_tool_pybuggy/commands/init/session.py
      tests/commands/init/test_session.py` then `.venv/bin/ruff check goga_tool_pybuggy/ tests/`
      — green.

### Task 4: `commands/init` — the pure example documenter and the step-3b caller (TDD coding)

Covers `document_web_config_examples` (`goga_tool_pybuggy/commands/init/bootstrap.py`, full
replacement — the pure round-trip edit) and `run_bootstrap` step 3b
(`goga_tool_pybuggy/commands/init/init.py`, the caller wiring). The two are interlocked (the
new pure signature is consumed only by the new caller) and land in one task. Implementation
details pinned in **Context → Contract Surface** above: the module-level round-trip YAML
factory (preserve_quotes, width 4096) shared by the documenter's probe dump and the caller's
load/compare/write; the agent walk in the `WebConfigKeys` declaration order; the polling block
last inside the agent group; the token column surgery; `_document_browser_defaults` kept and
re-plumbed to the probe text; `_SITE_BLOCK` and the old `_web_example_record` flat walk
deleted; `_scalar_text` and `_WEB_DEFAULTS` kept.

**Usages relevant to this task:**
- `ruamel-yaml`: the round-trip load/modify/dump; `yaml_set_comment_before_after_key` flushes;
  `start_mark.column` retargeting; the `StringIO` probe dump (verified library behavior:
  before-comment emission builds one `# ` + record-text token per line).
- `prettyplay`: `PrettyConfig().model_dump()` — the flat defaults the records re-map
  (`polling_timeout` None → `null`, `polling_delay` `0.5`).
- `conventions`: the pure-editor style, logging (INFO only when the dump-compare writes).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: the web documenter and the bootstrap
      caller (`bootstrap.py`, `init.py`, `tests/commands/init/test_bootstrap.py`).
- [x] **Contract tests** (written FIRST, expected to fail): re-base the writer-signature row —
      `document_web_config_examples.__annotations__ == {"document": CommentedMap, "return":
      CommentedMap}` (the 1A fix pinned); re-base the documenter block of
      `TestDocumentWebConfigExamples` to the nested layout.
- [x] **Code — `bootstrap.py`**: add the module-level round-trip factory; rewrite
      `document_web_config_examples` to the pure seven-step algorithm verbatim (the probe, the
      agent walk, the polling block, the flushes, the column surgery, the browser walk, the
      return); delete `_SITE_BLOCK` and the flat record walk; keep
      `_document_browser_defaults` (its `text` argument now receives the probe dump text).
- [x] **Code — `init.py` step 3b**: replace the old step-3 call with the caller wiring verbatim
      (Context → Contract Surface): the shared instance, the round-trip load, the
      `isinstance(document, CommentedMap)` guard, `before`/`after` dumps, the write-back only
      when different, the INFO log, the old count log dropped.
- [x] **Interface verification**: `.venv/bin/pytest tests/commands/init/test_bootstrap.py -k
      "signature or callable" -q` — all pass.
- [x] **Logic tests** — the design's scenarios, verbatim:
      - `test_document_web_config_examples_documents_absent_agent_scalars` — the surveyed
        minimum loaded round-trip into a `CommentedMap` (the shared instance); on the re-dumped
        text: `"  # base_url: ''"` present at column 2; every record text of the walk present
        exactly once; the active keys (provider, generation_model, classification_model,
        interactive) unchanged; `"  # polling:"` / `"  #   timeout: null"` / `"  #   delay:
        0.5"` present inside the agent block; no `"# site:"` record anywhere.
      - `test_document_web_config_examples_is_idempotent` — the second pass finds every record
        text in the probe → nothing pending → the second dump equals the first; the file bytes
        and mtime unchanged after the second caller pass.
      - `test_document_web_config_examples_never_touches_active_entries_and_comments` — the
        minimum plus a user comment above `agent.provider` and an extra active key
        (`agent.probe_timeout: 3`); the comment survives verbatim; the active key stays active
        (no duplicate record); the key order unchanged.
      - `test_document_web_config_examples_uncommented_records_validate` — every commented
        agent record uncommented (the `# ` prefix stripped at the record lines); the load →
        configure → `model_validate` chain validates; each uncommented key equals the record's
        default (`model == ""`, `generation_attempts == 3`, `polling_timeout is None`,
        `polling_delay == 0.5`, …).
      - `test_document_web_config_examples_noop_without_agent_group` — a document without an
        `agent` group; no agent records; the browser walk still runs; the group is never
        created.
      - `test_document_web_config_examples_absent_top_level_base_url_stays_undocumented` — the
        surveyed minimum with an EMPTY site answer; no commented `base_url` record at the top
        level anywhere in the dump; the agent records present as usual.
      - `test_writer_signature_matches_contract` (re-based row) — the annotations pin.
      - `test_bootstrap_web_kind_composes_the_pinned_web_layout` (re-based) — `_seed_web_config`
        writes the nested minimum; the bootstrap runs; `dockerfile.read_text() == _WEB_LAYOUT`
        (the pinned bytes, the browser from the nested `browser.name`).
      - Re-base the remaining documenter tests of the block (the walk-order pinning, the
        library-default records) to the nested layout: the records assert the agent-group
        indentation and the polling block; the `# site:` assertions are gone.
- [x] **Debugging**: `.venv/bin/pytest tests/commands/init/test_bootstrap.py
      tests/commands/init/test_init.py -x -q` — fix the implementation until all bootstrap and
      init tests pass.
- [x] **Contract re-verification**: the documenter is pure (no path parameter, no file I/O);
      idempotent; never touches active entries, user comments, or key order; the caller writes
      only on a changed dump; the existing `(OSError, YAMLError, ValueError)` arm still catches
      the load/dump failures.
- [x] **Lint**: `.venv/bin/ruff format goga_tool_pybuggy/commands/init/bootstrap.py
      goga_tool_pybuggy/commands/init/init.py tests/commands/init/test_bootstrap.py` then
      `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — green.

### Task 5: `web` cell — the `BasePage` wording realignment (TDD coding)

Covers `BasePage` (`goga_tool_pybuggy/web/pages.py`): the four `site.base_url` wordings → the
top-level `base_url` wordings. The runtime slot semantics are unchanged; only the naming of the
document key realigns. This task is order-independent (the cell depends on nothing changed) and
is small by design.

**Usages relevant to this task:**
- `conventions`: the docstring rules (M5) — the module docstring, the class docstring
  Args/Raises, the `url` docstring.
- `prettyplay`: the runtime slot `PrettyPlay.site_base_url` the message names; the
  `PrettyplayError` at first use.

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: the `BasePage` wordings of the web cell
      (`pages.py` + `tests/web/test_pages.py`).
- [x] **Contract tests** (written FIRST, expected to fail): re-base
      `test_unset_base_url_fails_loudly_naming_the_directive` —
      `BasePage(FakeWeb(), "")` with an empty `site_base_url`; asserts `"base_url" in
      str(excinfo.value)`, `"web.yml" in str(excinfo.value)`, and
      `"site.base_url" not in str(excinfo.value)`.
- [x] **Code**: swap the four wordings verbatim — the module docstring ("(the top-level
      ``base_url`` key of ``web.yml``)"), the class docstring Args ("the site base URL source")
      and Raises ("the top-level ``base_url`` key of ``web.yml`` is missing or empty"), the
      `url` docstring (the base notation and the trailing-slash sentence), and the raised
      message "the site base URL is unset — set the top-level base_url key of web.yml to build
      page URLs".
- [x] **Interface verification**: the facade still exports `BasePage` —
      `.venv/bin/python -c "from goga_tool_pybuggy.web import BasePage"`.
- [x] **Logic tests**: the full `tests/web/test_pages.py` suite — the URL join, the trailing
      slash, the subclass pattern, the activation call — all carried and green; the reworded
      message test above is the only assertion change.
- [x] **Debugging**: `.venv/bin/pytest tests/web/ -x -q` — fix until green.
- [x] **Contract re-verification**: the same `PrettyplayError` at the same points (first use —
      `url` or the activation call, never construction); the docstrings follow M5.
- [x] **Lint**: `.venv/bin/ruff format goga_tool_pybuggy/web/pages.py tests/web/test_pages.py`
      then `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — green.

### Task 6: Integration tests — the nested document drives a real run; the hard cut observed from outside (integration tests)

Cross-cell scenarios spanning `commands/init` → `plugins` (the payload round trip), the plugins
cell → the real pytest run (the integration suite), and the storage layer's fixture text. These
complement — never replace — the contract and logic tests of Tasks 2–5 (the general rule:
integration tests do not substitute per-entity coverage).

**Usages relevant to this task:**
- `pluginator`: the real pluginator run the integration suite drives (the installed plugins
  reading the nested web.yml, the `web` fixture resolving).
- `prettyplay`: the activation fields the integration assertions compare.
- `conventions`: the subprocess mock/boundary rules (the subprocess tests run real subprocesses
  by design — keep the `PYTHONPATH` source-root wiring and the `resq` conftest shim).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: the cross-cell integration surface
      (`tests/plugins/test_integration.py`, `tests/config/test_storage.py`).
- [x] Create/re-base the shared source: `_WEB_CONFIG_SOURCE` in
      `tests/plugins/test_integration.py` re-based to the nested layout (the `pipelines`
      entries unchanged; `_WEB_PROMPT_CONFIG_SOURCE` re-based with the prompt under
      `agent.generation_prompt`).
- [x] Test `test_integration_web_config_drives_the_run` (re-based): the installed plugins read
      the nested web.yml → configure → the `web` fixture resolves; the fixture resolves; the
      activation fields match the source; the carried assertions unchanged.
- [x] Test `test_old_flat_web_config_fails_the_subprocess_run` (new): a scratch project
      (conftest installing the plugins) with `OLD_FLAT_DOCUMENT` as its web.yml; pytest run in a
      subprocess; asserts the combined output (stdout + stderr) contains `web.yml`, `provider`,
      and `site` (substring checks, traceback-tolerant) and the exit code is nonzero. The
      observable form (a clean ERROR line vs an INTERNALERROR traceback) is pytest's choice for
      a plain `ValueError` from `configure()` — not pinned.
- [x] Re-base `tests/config/test_storage.py`: the flat web.yml fixture text → the nested layout
      (the `pipelines` entries unchanged); the storage resolves the autonomy axis from the
      re-based file (carried assertions).
- [x] Run validation: `.venv/bin/pytest tests/plugins/test_integration.py tests/config/ -x -q`
      — green.
- [x] **Lint**: `.venv/bin/ruff format tests/plugins/test_integration.py
      tests/config/test_storage.py` then `.venv/bin/ruff check goga_tool_pybuggy/ tests/` —
      green.

### Task 7: Docs realignment — every docs page shows the grouped layout (documentation)

Grep-driven realignment of the documentation surface (no code, no tests). The canonical layout
reference of the task (the YAML block in **Facts** above) is included verbatim in
`docs/web/configuration.md` as the layout reference — by decision. Grep for `site.base_url`,
`site:`, the flat key names at top level (`provider`, `generation_model`,
`classification_model`, `generation_prompt`, `classification_prompt`, `interactive`,
`polling_timeout`, `polling_delay`, `generation_attempts`, `healing_attempts`,
`llm_request_attempts`, `request_max_tokens`, `send_screenshots`, `send_structure`,
`generation_approve`, `probe_timeout`, `cache_root` as *document* keys), and the `site` group —
then realign each hit to the grouped layout (`agent.*`, the top-level `base_url`,
`agent.polling.{timeout, delay}`). The docs pages may reference keys freely (the
backtick-reference lint rule applies to CODEMANIFEST edits only).

**Usages relevant to this task:**
- `pybuggy-web` (the web cell's consumer usage — already realigned): the addressing paragraph
  and the activation-call rule are the reference wording for the docs.
- The canonical layout reference (Facts) — the single source of the shown layout.

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: the docs realignment only.
- [x] Realign `docs/web/configuration.md`: the key tables, the layout examples (the canonical
      reference verbatim), the surveyed-minimum section, the `site.base_url` Jinja2 section →
      the top-level `base_url` section.
- [x] Realign the remaining pages found by `grep -rln "web.yml" docs/`:
      `docs/web/index.md`, `docs/web/steps.md`, `docs/getting-started.md`,
      `docs/configuration.md`, `docs/plugins/index.md`, `docs/pipelines/web-fix.md`,
      `docs/pipelines/web-patch.md`, `docs/pipelines/web-automate.md`, `docs/cli/init.md`
      (and any further hit) — every shown `web.yml` example becomes the grouped layout; every
      `site.base_url` mention becomes the top-level `base_url`.
- [x] Verify no old-layout residue: `grep -rn "site\.base_url\|site:" docs/` and the flat-key
      grep above return no document-layout hits (runtime attribute names like `site_base_url`
      and the plugin's internal mapping notes are legitimate — only document-layout claims
      change).
- [x] Validation: `mkdocs build` (the docs extra) or a manual link/anchor sanity pass if
      mkdocs is unavailable in the venv — no broken page structure introduced.
- [x] **Lint**: `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — green (unchanged source).

### Task 8: Packaged skills realignment — the shipped automation reads the new keys (documentation)

Grep-driven realignment of every `SKILL.md` under `goga_tool_pybuggy/skills/` that shows a
web.yml example or names `site.base_url` / flat top-level keys. The shipped automation skills
must not read keys the new layout no longer carries. Careful: `site_base_url` (the runtime
attribute) and flat field names inside the plugin's mapping notes are legitimate — only
document-layout claims change. The task.md inventory: the web-automate requirements
intake/report/review skills, web-fix-collect intake/report, web-patch-collect intake/report
skills' read-verbatim instructions, the `pybuggy-web-usage` and `pybuggy-web-cookbook`
environment-switching notes.

**Usages relevant to this task:**
- `pybuggy-web`: the addressing and the generation-prompt wording (the decorator appends to
  `web.yml:agent.generation_prompt`).

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: the packaged skills realignment only.
- [x] Inventory the surface:
      `grep -rln "site\.base_url\|site:\|polling_timeout\|polling_delay\|generation_prompt"
      goga_tool_pybuggy/skills/` — then, per hit file, distinguish document-layout claims (to
      realign) from runtime-attribute or mapping-table mentions (to keep).
- [x] Realign every document-layout hit to the grouped layout (`agent.*` key paths, the
      top-level `base_url`, the `agent.polling` subgroup); the read-verbatim instructions read
      the new key paths.
- [x] Verify the residue greps return no stale document-layout claims across `skills/`.
- [x] **Lint**: `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — green (unchanged source).

### Task 9: Final verification — full suite, lint, contract lint, usages lockstep audit (verification)

The closing gate: the whole change is verified end to end against the contract and the
conventions. No new behavior; only verification and, if a finding surfaces, the minimal fix in
the implementation files (never in the contract).

**Usages relevant to this task:**
- All five realigned usage/convention files (M21) — the audit compares their claims against the
  implementation.
- The `conventions` validation-command table — the acceptance commands.

**CRITICAL: `CODEMANIFEST` files — read-only contract definitions. Do NOT modify them. If implementation does not match the contract, fix the implementation — never fix the contract.**

- [x] **STEP 0 (DECLARATION)** — declare this task: verification and audit only.
- [x] Acceptance run 1: `.venv/bin/pytest tests/ -x -q` — the full suite green inside the
      repository virtualenv.
- [x] Acceptance run 2: `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — clean; every file
      touched by Tasks 2–8 is format-clean under `ruff format --check`.
- [x] Acceptance run 3: `goga lint` — 27 cells, 0 errors (the contract untouched).
- [x] Facade checks: `python -c "from goga_tool_pybuggy.plugins import WebConfigKeys,
      WebPlugin, install"`; `python -c "from goga_tool_pybuggy.commands.init import
      run_bootstrap, build_web_config_data, document_web_config_examples, survey_web_config"`;
      `python -c "from goga_tool_pybuggy.web import BasePage"`.
- [x] Untouched imports still importable (the api, registration, discovery, sandbox-session
      practices carry over verbatim):
      `python -c "import goga_tool_pybuggy.api, goga_tool_pybuggy.plugins.loaders,
      goga_tool_pybuggy.sandbox"`.
- [x] Residue audit (the old layout is gone from the shipped surface):
      `grep -rn "site\.base_url\|_SITE_BLOCK\|plugin_config_key=WebConfigKeys"
      goga_tool_pybuggy/` returns no live hit (mapping-table notes excluded);
      `grep -rn "SITE" goga_tool_pybuggy/plugins/web_plugin.py` shows no `WebConfigKeys.SITE`.
- [x] Usages lockstep audit — verify each realigned file's claims against the implementation:
      `plugins/.usages/enable.md` (the grouped key set, the configure-time group read, the
      three CLI carriers, the hard-cut failure semantics);
      `commands/init/.usages/config-build.md` (the `agent.*` destinations, the top-level
      `base_url`, the contribution payload shape, the agent-group records with the polling
      block, the undocumented top-level `base_url`);
      `commands/init/.usages/init.md` (the web branch questions, the artifact table row —
      nested records, no `site` block);
      `web/.usages/pybuggy-web.md` (the top-level `base_url` mapped into the site slot, the
      `BasePage` error wording, the decorator appending to `web.yml:agent.generation_prompt`);
      `assets/conventions.md` (the activation-call rule naming `base_url` (`web.yml`, top
      level)).
- [x] Any finding → the minimal implementation fix → re-run the acceptance runs (M17: no commit
      until green). (No finding surfaced — the audit passed clean; nothing to fix.)
- [x] **Lint**: final `.venv/bin/ruff check goga_tool_pybuggy/ tests/` — green.

---

## Validation Commands

All commands run in the repository virtualenv (Task 1; M22). Python 3.10+ required.

- `.venv/bin/python -m venv --help && .venv/bin/pip install -e ".[test]"`: (bootstrap) the venv
  with the editable install and the test extras — `python3 -m venv .venv && .venv/bin/pip
  install -e ".[test]"` when `.venv` is missing.
- `.venv/bin/pytest tests/ -x`: Run all tests — the acceptance command (M17: green before any
  commit).
- `.venv/bin/pytest tests/plugins/test_web_plugin.py -q`: Run the web plugin suite.
- `.venv/bin/pytest tests/commands/init/test_bootstrap.py -q`: Run the bootstrap suite.
- `.venv/bin/ruff check goga_tool_pybuggy/ tests/`: Lint check (M15–M16).
- `.venv/bin/ruff format --check <touched files>`: Format check of the changed surface.
- `python -c "from goga_tool_pybuggy.plugins import WebConfigKeys, WebPlugin, install"`:
  Facade check — the plugins contract surface is importable.
- `python -c "from goga_tool_pybuggy.commands.init import run_bootstrap, build_web_config_data,
  document_web_config_examples, survey_web_config"`: Facade check — the init contract surface.
- `python -c "from goga_tool_pybuggy.web import BasePage"`: Facade check — the web cell surface.
- `goga lint`: The contract lint (read-only; 27 cells, 0 errors expected).

---

## Completion Criteria

- [x] Every contract entity is implemented in the correct `location` (`WebConfigKeys`,
      `WebPlugin` in `plugins/web_plugin.py`; `survey_web_config`, `build_web_config_data` in
      `commands/init/session.py`; `document_web_config_examples` in `commands/init/bootstrap.py`;
      `run_bootstrap` step 3b in `commands/init/init.py`; `BasePage` wordings in `web/pages.py`).
- [x] Every contract entity is accessible from its facade (`WebConfigKeys`, `WebPlugin` from
      `goga_tool_pybuggy.plugins`; the init routines from `goga_tool_pybuggy.commands.init`;
      `BasePage` from `goga_tool_pybuggy.web`).
- [x] Properties and methods match the declared API (the three CLI carriers only, no
      `plugin_config_key`; the pure documenter signature `(document: CommentedMap) ->
      CommentedMap`).
- [x] Descriptions are reflected in behavior (the 13-step compose order, the hard cut, the
      riding rules, the null-group semantics, the render routing, the payload key order, the
      documenter records, the `BasePage` wording).
- [x] Contract dependencies are met (prettyplay untouched; `render.py`, `pretty.py`,
      `install()` carried; no new dependency).
- [x] Re-exports are accessible from the facade (no `__all__` change; all prior members
      importable).
- [x] Every coding task followed the TDD workflow (contract tests → code → verification →
      logic tests → debugging → re-verification → lint).
- [x] Contract tests and logic tests cover facade, API, and behavior within each coding task;
      the 30 design scenarios all exist and pass.
- [x] Integration tests exist for the cross-cell scenarios (the payload→mapping round trip,
      the real pluginator run, the subprocess hard cut, the storage fixture).
- [x] No package boundary was expanded (no new cell, no new type, no new routine).
- [x] `CODEMANIFEST` files were not modified (contract is read-only; `goga lint` still clean).
- [x] The Mandatory Convention Rules held: the venv workflow (M1, M22–M23), the interactive
      evaluation trail (M24), no debug residue (M25), lint green at every stage boundary and
      before every local commit (M16–M17), docstrings and logging per M3/M5, tests per M8–M14.
- [x] All validation commands pass.
- [x] Every Usages entry is mentioned in at least one task (Phase 2 calibration: `conventions`,
      `pluginator`, `jinja2`, `prettyplay`, `allure-pytest`, `click`, `ruamel-yaml`,
      `goga-scaffold`, `goga-onboarding`, `goga-onboarding-hooks`, `goga-onboarding-questions`,
      `goga-onboarding-generator`, `api_usage`, `registration`, `discovery`,
      `sandbox-session`, `pybuggy-web`, `configuration`, `autonomy`).
- [x] The docs pages and the packaged skills show only the grouped layout (Tasks 7–8 verified
      by the residue greps).
