# Design Document: `web-config-update`

The grouped `web.yml` layout with a hard cut: the web config document moves from the flat
top-level layout to the grouped layout (top-level `strict` + `base_url`; the nested `agent`
group with its `agent.polling` subgroup; the nested `browser` group), the web plugin reads and
maps the groups at pytest configphase, and an old flat document fails there with a clean error
naming `web.yml` and every offending top-level key — no dual read, no migration writer. The
prettyplay library is unchanged: `PrettyConfig` stays the flat validation model, and the
nested→flat mapping lives in the web plugin's `configure()`.

Contract source: the working-tree CODEMANIFESTs (they ARE the new contract — the apply stage
implements against them). Task scope: `.goga/history/2026/web-config-update/task.md`. Reviewed
plan: `.goga/history/2026/web-config-update/arch.md`.

---

## Contract Changes

### Changed CODEMANIFEST Files

- `goga_tool_pybuggy/plugins/CODEMANIFEST` — the `WebPlugin` entity rewritten for the grouped
  layout (constructor: discovery only; four properties `strict`/`interactive`/
  `browser_endpoint`/`activation`; `configure()` with the 13-step compose; the `web()` fixture
  carried with one reworded constraint line), `WebConfigKeys` fully replaced (25 members with
  full dotted-path values), the `install()` annotation step-4 delta (the web gate registers a
  plugin that reads the document groups in configure), the global annotations (the web
  paragraphs — the group read, the CLI carriers, the hard cut), and the footer Description.
- `goga_tool_pybuggy/commands/init/CODEMANIFEST` — `survey_web_config` (annotation deltas: the
  nested minimum, the `site_base_url` answer writing the top-level `base_url`), 
  `build_web_config_data` (full replacement: the nested payload in the fixed key order),
  `document_web_config_examples` (full replacement: the pure round-trip edit), `run_bootstrap`
  (the step-3b caller wiring), `amend_pybuggy_config` (step 5/8 wording deltas).
- `goga_tool_pybuggy/web/CODEMANIFEST` — the global annotations (the addressing paragraph: the
  URL is composed from the top-level `base_url` of the web config, mapped into the site slot
  of the activation), the `BasePage` url-join step and its Raises wording (naming the top-level
  `base_url` key of `web.yml`), the footer Description.

### New Entities

None — Modification mode. No new cell, no new type, no new routine.

### Changed Entities

- `WebPlugin` (`plugins` cell, `web_plugin.py`) — the option surface collapses to the three CLI
  carriers (`--strict-mode`, `--interactive`, `--browser-endpoint`), none with a
  `plugin_config_key`: every document value flows through the configure-time group read. The
  configure algorithm is the 13-step compose ending in the activation, the strict/interactive
  re-store, the env scrub, and the formatter install. The constructor keeps only the loader
  discovery; every document gate moves to configure.
- `WebConfigKeys` (`plugins` cell, `web_plugin.py`) — 23 → 25 members; every member value is
  the full key path (`agent.polling.timeout`, not `timeout`); the declaration order is the
  contract order (the documenter walk + the payload builder order); `SITE` removed; `AGENT`,
  `AGENT_POLLING` group markers added; `BASE_URL` re-purposed (the tested-site address, the
  former `site.base_url`; the LLM endpoint moves under `agent.base_url`).
- `install()` (`plugins` cell, `install.py`) — the step-4 gate description: the `WebPlugin`
  registers on the document's presence and reads the document groups in its configure step.
- `survey_web_config` (`commands/init` cell, `session.py`) — annotation-level: the same six
  questions; the answers feed the nested payload builder; the `site_base_url` answer writes
  the top-level `base_url`; an empty answer writes no key.
- `build_web_config_data` (`commands/init` cell, `session.py`) — full replacement: the surveyed
  minimum in the nested layout, the fixed key order `strict`, `base_url`, `agent`, `browser`,
  `pipelines` last; the `agent` group always present with its three surveyed members plus the
  active written `interactive: false` default.
- `document_web_config_examples` (`commands/init` cell, `bootstrap.py`) — full replacement:
  signature `(document: CommentedMap) -> document: CommentedMap`, a pure round-trip edit; the
  agent scalar walk in the `WebConfigKeys` declaration order, the `agent.polling` block last
  inside the agent group, the browser walk as today, no `site` block.
- `run_bootstrap` (`commands/init` cell, `init.py`) — the step-3b caller wiring: round-trip
  load → the pure documenter call → the dump-compare write.
- `amend_pybuggy_config` (`commands/init` cell, `session.py`) — annotation deltas: step 5 (the
  web survey writes the nested minimum), step 8 (the buffered web tool config built by
  `build_web_config_data`).
- `BasePage` (`web` cell, `pages.py`) — the `url` error message and the docstring wordings
  name the top-level `base_url` key of `web.yml` (the runtime slot semantics are unchanged: the
  activation's site slot is filled by the plugin's mapping).

### Deleted Entities

- The `WebPlugin` flat option declarations — the twenty `define.option` directives carrying a
  `plugin_config_key` (`provider`, `base_url`, `model`, the generation/classification pair,
  the prompt pair, `interactive`, the four attempt keys, `request_max_tokens`, the two send
  keys, `generation_approve`, `probe_timeout`, `cache_root`, `site`, `browser`, the polling
  pair): deleted from the contract. The configure-time group read is the single document
  loading path; only the three CLI carriers keep directive declarations, and none of them
  carries a `plugin_config_key`.
- `WebConfigKeys.SITE` — the flat `site` group key. The tested-site address moves to the
  top-level `BASE_URL`; the payload builder fills the `site` slot of the validation model
  from the rendered top-level value.
- Implementation-level, inside `bootstrap.py`: the `_SITE_BLOCK` constant and the old
  top-level record walk — replaced by the agent-group walk. No contract entity disappears.

### Usages and Annotations Changes

- `goga_tool_pybuggy/plugins/.usages/enable.md` — the web paragraphs realigned: the grouped
  document key set, the configure-time group read, the three CLI carriers, the hard cut.
- `goga_tool_pybuggy/commands/init/.usages/config-build.md` — the web survey records (the
  `agent.*` destinations, the top-level `base_url`), the contribution payload shape, the
  documenter claims (the agent-group records, the polling block, the undocumented top-level
  `base_url`).
- `goga_tool_pybuggy/commands/init/.usages/init.md` — the web branch questions, the bootstrap
  artifact table row for the web documenter (nested records, no `site` block).
- `goga_tool_pybuggy/web/.usages/pybuggy-web.md` — the activation addressing (the top-level
  `base_url` mapped into the site slot), the `BasePage` error wording.
- `goga_tool_pybuggy/assets/conventions.md` — the packaged pybuggy test convention asset (the
  `assets` cell's copy target `.goga/usages/conventions.md`): the activation-call rule now
  reads `base_url` (`web.yml`, top level) instead of `site.base_url`.

All five files are already realigned in the working tree (the apply-architecture stage), plus
the two consistency fixes below. No new usage files.

## Applied Fixes

### Fixed CODEMANIFEST Defects

1. `goga_tool_pybuggy/commands/init/CODEMANIFEST` — `document_web_config_examples`:
   before `(document: CommentedMap, data: dict[str, object]) -> document: CommentedMap`,
   after `(document: CommentedMap) -> document: CommentedMap`.
   Reason: interface-edge defect — the `data` parameter ("the surveyed minimum payload") was
   consumed by no algorithm step and unreachable at its only contract caller `run_bootstrap`
   (the payload is engine-buffered and serialized before the document exists on disk); a dead
   parameter misleads the implementation agent into threading data the round-trip edit never
   needs. The caller now owns the load and the write-back. User-approved (answer "1A").
2. `goga_tool_pybuggy/commands/init/.usages/config-build.md` (two passages) and
   `goga_tool_pybuggy/commands/init/.usages/init.md` (one passage) — before: "the absent
   top-level `base_url` gets a commented example record"; after: "the absent top-level
   `base_url` stays undocumented — the docs carry the full new-layout example with it".
   Reason: usages↔contract consistency — the CODEMANIFEST fixes the undocumented-`base_url`
   decision in three places (the `WebConfigKeys` annotation, the documenter's walk scope, the
   `survey_web_config` requirement), and the passages had been key-renamed from the old
   site-group text instead of replaced. User-approved (answer "1A + 2A (обе рекомендации)").

Post-fix validation: `goga lint` → 27 cells, 0 errors; the schema resolves
`document_web_config_examples` and `build_web_config_data` in the init cell's types; zero
residue greps for the removed phrases.

---

## Entity Interaction and Data Flow

### Interaction Diagram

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

### Data Flows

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

### Entity Dependencies

- `commands/init` imports `PluginConfigKeys` and `WebConfigKeys` from `plugins` (the key sets
  are data-driven sources for the payload builder and the documenter) — so `plugins` is the
  design-first cell and the implementation-first file.
- `commands/init` imports the `pybuggy-web` usage from `web` (the consumer meaning of the
  surveyed fields).
- `plugins` imports `build_pretty_config`, `install_event_log_formatter`, `AllureStepHooks`
  from `web`; `web` consumes the activation the plugins cell validated (no mirror model).
- Implementation order: `web_plugin.py` → `session.py` → `bootstrap.py` + `init.py` →
  `pages.py` wordings → tests → docs/skills.

---

## Code Stack Trace

### Trace: `WebPlugin.__init__`

#### Chain
1. **Input**: `install()` appends a `WebPlugin` instance when the web config document exists
   (the presence gate on `WebConfigKeys.FILENAME` under the fixed tool-config path); the
   pluginator context of the host conftest and the optional loader override arrive as
   keyword arguments.
2. **Step**: store the pluginator wiring; resolve the loader section of the web document for
   the generated-fixture discovery (the pages package default when the section is absent).
   → checkpoint: the guarded section read — an unparsable document defers to the
   configure-time gate (no discovery, no crash at install time); the discovery contract is
   unchanged by this design. **passed**
3. **Step**: declare the three CLI carriers (`--strict-mode`, `--interactive`,
   `--browser-endpoint`) — `bool` store-true for the mode flags, `str | None` for the
   endpoint; no `plugin_config_key` on any.
   → checkpoint: the contract's constraint "no document group key declares a pluginator
   option" holds — the flat-only resolution of `plugin_config_key` is exactly why the group
   read moved into `configure`; with no config keys declared, the pluginator chain resolves
   each carrier from the CLI or its default. **passed**
4. **Output**: a wired plugin instance holding no document state — `activation` stays `None`,
   `strict`/`interactive` hold the option defaults, `browser_endpoint` holds the typed value
   or `None`. Every document gate belongs to `configure`.

#### Checkpoint Summary
- Discovery defers document errors to configure: passed.
- The option surface is exactly the three carriers: passed (contract constraint honored).

### Trace: `WebPlugin.configure`

#### Chain
1. **Input**: the pluginator lifecycle callback at pytest configphase, after the option
   loading; `plugin_config` holds the parsed web document (the pluginator-supplied mapping —
   the group read's single source).
2. **Step 1**: register the `pybuggy_generation_prompt` marker with its help line before any
   document gate, so a marker consumer never depends on a valid document.
   → checkpoint: marker-before-gates ordering is a contract requirement. **passed**
3. **Step 2**: read the typed CLI flags raw from the config's CLI options — the mode flags
   force-on over the document values, the endpoint applies verbatim.
   → checkpoint: the pluginator chain resolves the document before the CLI, so the typed
   forcing cannot ride the chain (the `--base-url` pattern of the api plugin); the raw read
   is the only authority path. **passed**
4. **Step 3**: the parse guard — an unparsable document (the reader's parse error) surfaces
   as the clean `ValueError` naming the document; a non-mapping parse fails with the explicit
   mapping error naming the document. The gates run before any group read.
   → checkpoint: the errors name `web.yml` (through the platform tool-config path constant
   the current implementation already uses); never a raw reader traceback. **passed**
5. **Step 4**: drop the foreign sections from the document copy — `pipelines` (the web
   autonomy axis, owned by the tool's own autonomy resolver) and `loader` (the
   fixture-discovery section, consumed at install time) — then reject an empty remaining
   copy.
   → checkpoint: the empty gate's message names the surveyed minimum ("the agent group with
   provider and the browser group with name") — re-based from the old flat message; the drop
   works on the copy, never the supplied document. **passed**
6. **Step 5**: the top-level allowlist — every top-level key outside {`strict`, `base_url`,
   `agent`, `browser`} fails with the clean error naming the document and every offending
   top-level key, in document order.
   → checkpoint: THE HARD CUT — an old flat document's `provider`, `model`, `site`,
   `polling_timeout`, … land here and are all named; the message carries the migration
   guidance (move the LLM directives under `agent`, the site address to the top-level
   `base_url`); no dual read, no rescue. **passed**
7. **Step 6**: the nested walk — collect the riding entries: agent keys outside the agent
   member set ride as `agent.<key>`; `agent.polling` keys outside its two members ride as
   `agent.polling.<key>`; a non-mapping `agent` or `agent.polling` rides whole under its
   dotted path; the browser group rides whole as today.
   → checkpoint: no nested unknown can collide with a valid flat field name — the dotted
   prefix guarantees it, and the library's forbid rule names `agent.foo` /
   `agent.polling.foo` with its clean error (the site-group precedent). **passed**
8. **Step 7**: the endpoint authority — when the user typed `--browser-endpoint`, inject the
   typed value into a copy of the browser group (creating the group when the document carries
   none or a null one); the typed value applies verbatim, an empty string included (it
   forces the local launch over a document endpoint).
   → checkpoint: the read document is never mutated (the copy rule); an invalid typed
   endpoint fails the same validation gate below, never a browser start. **passed**
9. **Step 8**: render the top-level `base_url` template once — a non-empty string renders
   through `render.py`'s `render_base_url` (Jinja2, `StrictUndefined`, the `match_re` test,
   whitespace normalized) against the full environment plus the CLI options the user actually
   typed (`passed_cli_options`), on a copy; a present-but-unrenderable value (a non-string, an
   empty string) skips the render and rides into the site slot as
   `{"base_url": <raw>}` — the flat `base_url` field is the `agent.base_url` mapping alone.
   → checkpoint: the api base_url pattern verbatim, relocated to the site slot; an unknown
   variable raises at configphase; the rendered value (never the raw template) reaches the
   activation. **passed**
10. **Step 9**: the nested→flat mapping — see the table in Algorithm Design. The riding
    entries of step 6 pass along under their dotted paths.
    → checkpoint: every flat field of `PrettyConfig` is reachable from the grouped layout,
    and every grouped key maps to exactly one destination; `site` is filled only from the
    top-level `base_url` (the rendered value, or the raw one when the render is skipped),
    never from a `site:` group (which the allowlist now rejects). **passed**
11. **Step 10**: `PrettyConfig.model_validate(payload)` — the single caster and validator;
    a structural or semantic violation (an off-matrix browser name, an invalid endpoint — a
    typed one included, a non-http site base URL — a rendered one included, a riding unknown
    key) fails with its clean error at configphase, the pydantic detail chained.
    → checkpoint: the plugin casts nothing before this gate (the contract constraint);
    `model_validate` is the only validation call. **passed**
12. **Step 11**: re-store `strict` and `interactive` from the validated activation plus the
    typed flags — never a raw routed parse.
    → checkpoint: the re-store reads the validated model, so a malformed document value can
    never leak into the options. **passed**
13. **Step 12**: scrub the `PRETTYPLAY_*` environment variables (one INFO log naming them) —
    permanent for the run.
    → checkpoint: `web.yml` is the single configuration source; configphase is
    single-threaded, so the scrub is race-free. **passed**
14. **Step 13**: install the prettyplay event log formatter via `install_event_log_formatter`,
    unconditionally with the plugin active.
    → checkpoint: not allure-gated; the web cell's formatter contract. **passed**
15. **Output**: `activation` holds the validated `PrettyConfig`; the `web` fixture and the
    consumers (the web cell) read it unchanged.

#### Checkpoint Summary
- All thirteen steps verified against the contract text, the pluginator resolution chain, the
  render.py helpers, and the prettyplay model: passed, no contract defect surfaced.
- The step order is load-bearing: marker first (2 precedes nothing), gates before reads,
  injection before validation, render before the site-slot mapping, validation before the
  re-store.

### Trace: `WebConfigKeys`

#### Chain
1. **Input**: the fixed enumeration declaration in `web_plugin.py`.
2. **Step**: 25 members, values as full key paths — FILENAME, STRICT, BASE_URL, AGENT,
   AGENT_PROVIDER, AGENT_BASE_URL, AGENT_MODEL, AGENT_GENERATION_MODEL,
   AGENT_CLASSIFICATION_MODEL, AGENT_GENERATION_PROMPT, AGENT_CLASSIFICATION_PROMPT,
   AGENT_INTERACTIVE, AGENT_GENERATION_ATTEMPTS, AGENT_HEALING_ATTEMPTS,
   AGENT_LLM_REQUEST_ATTEMPTS, AGENT_REQUEST_MAX_TOKENS, AGENT_SEND_SCREENSHOTS,
   AGENT_SEND_STRUCTURE, AGENT_GENERATION_APPROVE, AGENT_PROBE_TIMEOUT, AGENT_CACHE_ROOT,
   AGENT_POLLING, AGENT_POLLING_TIMEOUT, AGENT_POLLING_DELAY, BROWSER.
   → checkpoint: 25 members; the top-level members (STRICT, BASE_URL, AGENT, BROWSER) double
   as the allowlist of configure step 5; the agent scalar tails equal the flat field names;
   AGENT_POLLING_TIMEOUT/DELAY map to `polling_timeout`/`polling_delay`. **passed**
3. **Step**: the browser nested keys are deliberately not members — the browser group rides
   whole into the library validation, which owns its nested key set.
   → checkpoint: the documenter's browser walk is NOT a `WebConfigKeys` walk (it reads the
   library model's browser fields, as today). **passed**
4. **Output**: the declaration order is the contract order — the documenter walks the
   nested-zone members in it; the payload builder emits the surveyed minimum in it.

#### Checkpoint Summary
- Member count, values, zones, and the dual role (allowlist + walk order): passed.

### Trace: `install()` (step-4 delta)

#### Chain
1. **Input**: the host conftest calls `install()`; the document presence check reads the
   FILENAME member under the fixed platform tool-config path.
2. **Step**: with the document, append a `WebPlugin` instance to the same positional plugin
   list by name; the plugin reads the document groups in its configure step.
   → checkpoint: the registration gate is unchanged (presence only); the group read belongs
   to configure, so an invalid document fails at configphase, never at install time.
   **passed**
3. **Output**: the plugin registered; an unparsable document defers to the configure-time
   gate (no discovery, no crash).

### Trace: `survey_web_config`

#### Chain
1. **Input**: the amendment moment of the onboarding session, kind `web` or `both`.
2. **Step**: ask the six questions — `provider` (openai|anthropic, default openai),
   `generation_model` (required, re-asked), `classification_model` (required, re-asked),
   `site_base_url` (optional free-text Jinja2 template; empty means unset), `browser_name`
   (the five runtime-accepted names, default chromium), `headless` (confirm, default yes).
   → checkpoint: the answers shape feeds `build_web_config_data` unchanged; the
   `site_base_url` answer key keeps its name (a survey answer, not a document key). **passed**
3. **Output**: the answers dict; the nested keys the user skips are never surveyed — they
   land as the documenter's commented example records.

### Trace: `build_web_config_data`

#### Chain
1. **Input**: the survey answers plus the web autonomy answer (`True`/`False`/`None`).
2. **Step**: build the nested payload — `strict: false` first (an active written default);
   the top-level `base_url` only when the `site_base_url` answer is a non-empty string; the
   `agent` group always present with `provider`, `generation_model`,
   `classification_model`, and `interactive: false` (an active written default); the
   `browser` group with `name` and `headless`; the `pipelines` entry last only on a true
   autonomy answer (`web.automate` with `autonomous: true`).
   → checkpoint: the fixed key order `strict`, `base_url`, `agent`, `browser`, `pipelines`;
   no `site` group; no commented records (the documenter owns them); no casting. **passed**
3. **Output**: the serializable payload; the engine writes the YAML.

#### Checkpoint Summary
- The payload validates through the plugin's mapping (the old direct
  `PrettyConfig.model_validate(payload)` test dies with this change — the tests re-base).

### Trace: `document_web_config_examples`

#### Chain
1. **Input**: the round-tripped document (a `CommentedMap` loaded by the caller).
2. **Step**: probe the agent group's emitted indentation column (the
   `_document_browser_defaults` technique: a probe dump of the document, the regex
   `^agent:\n([ \t]+)\S`, the captured group's length is the column).
   → checkpoint: the internal probe dump (a `StringIO` dump through an identically configured
   YAML instance) also supplies the marker-detection text — the routine no longer receives
   the file path, and the round-trip dump equals the file text in every reachable state.
   **passed**
3. **Step**: walk the agent scalar members in the `WebConfigKeys` declaration order; for
   every key absent from the active agent group whose record text is not already present,
   buffer the record `tail: <default>` (the default re-mapped from the flat library model —
   `_WEB_DEFAULTS[<flat field>]`); flush the buffer above each active agent key the walk
   passes; the tail buffer (the records after the last active key, the `agent.polling` block
   included) flushes above the group's last active key.
   → checkpoint: the records carry the flat library defaults verbatim (`model: ''`,
   `generation_attempts: 3`, `send_structure: true`, `probe_timeout: 0`, `cache_root: ''`,
   …) — they match the canonical layout reference; the flush target is always an active key
   inside the group, so an uncommented record is a valid active key of the `agent` mapping.
   **passed**
4. **Step**: append the `agent.polling` block last inside the agent group as one multi-line
   commented record — `polling:\n  timeout: null\n  delay: 0.5` (the flat
   `polling_timeout`/`polling_delay` defaults) — when the subgroup is absent and its marker
   is not present.
   → checkpoint: the block lands as the last record of the walk; ruamel's before-comment
   emission builds one `# ` + record-text token per line (one token per line, the probed
   column as the leading indent), so the block reads as `  # polling:` / `  #   timeout:
   null` / `  #   delay: 0.5` — hash+1 on the head line, hash+3 on the nested lines (the
   text's own relative indent) — and uncomments to a valid nested mapping. The canonical
   layout reference's `#  polling:` / `#    timeout: null` forms are its column-0
   stylization (the nesting shown as spaces after the hash), not the emitted bytes. **passed**
5. **Step**: the token column surgery — every new comment token the flushes appended gets
   `start_mark.column` retargeted to the probed agent column (the
   `_document_browser_defaults` technique verbatim).
   → checkpoint: the records land at the group's own indentation, not at column 0.
   **passed**
6. **Step**: walk the browser section as today — `_document_browser_defaults` over the
   document's browser group (the probe dump as its text source); no `site` block.
   → checkpoint: unchanged behavior, re-plumbed to the internal text. **passed**
7. **Output**: the same document object with the records added; every active entry, user
   comment, and key order untouched; idempotent (the marker detection skips present record
   texts).

#### Checkpoint Summary
- The pure-signature mechanics (probe + markers without the file path): passed.
- The unreachable-interleaving note: the canonical layout reference shows the
  attempts-…-polling tail records AFTER the last active agent key (`interactive`); before-comments
  can only attach above a key, so a tail pinned below the group's last active key would
  uncomment to an indented orphan (a YAML parse error). The design pins the tail above the
  group's last active key — the closest achievable layout; the contract's algorithm ("walk …
  for every key absent … add a commented record at the probed group indentation; append the
  polling block last inside the agent group") is satisfied: polling is the last record, and
  every record uncomments to a valid active key.

### Trace: `run_bootstrap` (step 3b caller wiring)

#### Chain
1. **Input**: the kind signals resolved in step 1 — `web_written` is the presence of the
   session-written `.goga/tools/pybuggy/web.yml`.
2. **Step**: with `web_written` — construct the round-trip YAML instance (the
   `preserve_quotes`, width-4096 settings; a small module-level factory shared with the
   documenter so the probe dump and the write-back cannot drift), load the document; when it
   is a `CommentedMap`, dump it to text (`before`), call the pure documenter, dump again
   (`after`).
   → checkpoint: the load/dump settings are identical for both dumps, so the comparison is
   stable; a non-mapping or unparsable document skips the documentation (the engine wrote
   the file, so the branch is the unreachable safety net). **passed**
3. **Step**: when `after != before`, write `after` to the file (UTF-8) and log INFO; when
   equal, do not write at all.
   → checkpoint: the old no-write-when-unchanged behavior is preserved exactly — a repeat
   run changes nothing (not even the mtime); a user-authored file with nothing absent is
   never rewritten. **passed**
4. **Output**: the documented file; the count log of the old flow is dropped (the signature
   carries no records).

#### Checkpoint Summary
- The dump-compare keeps the idempotency contract byte-exact: passed.

### Trace: `BasePage.url` (the wording realignment)

#### Chain
1. **Input**: the runtime's `site_base_url` (the activation's site slot, filled by the
   plugin's mapping from the rendered top-level `base_url`).
2. **Step**: the empty-base branch raises the loud actionable `PrettyplayError`; the message
   and every docstring wording that named the `site.base_url` directive now name the
   top-level `base_url` key of `web.yml` — the module docstring, the class docstring (Args /
   Raises), the `url` docstring, and the raised message.
   → checkpoint: the web CODEMANIFEST's requirement ("a missing top-level base_url fails
   loudly … PrettyplayError naming the top-level base_url key of web.yml") — the runtime slot
   semantics are unchanged; only the naming of the document key realigns. **passed**
3. **Output**: the message "the site base URL is unset — set the top-level base_url key of
   web.yml to build page URLs"; `tests/web/test_pages.py`'s
   `test_unset_base_url_fails_loudly_naming_the_directive` asserts the new names
   ("base_url", "web.yml").

---

## Algorithm Design

### `WebConfigKeys`

**Responsibility**: the fixed value set of the web config document keys — the grouped
layout, with full key paths as the member values; the declaration order is the contract order.

**Algorithm** — a plain `enum.Enum` (the `conventions` style), 25 members, values:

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

Fixed enumeration, no computed values, no browser nested keys.

**Errors**: none (a pure declaration).

**Edge cases**: none.

### `WebPlugin` — the option surface

**Responsibility**: the three CLI carriers, resolved by the pluginator chain (no config keys):

```
strict           bool  --strict-mode  (store-true)   default False
interactive      bool  --interactive   (store-true)   default False
browser_endpoint str|None --browser-endpoint (store)  default None
```

**Algorithm**: `@define.plugin` as today; each option a `define.option` directive WITHOUT
`plugin_config_key`; the constructor stores the wiring and resolves the loader section
(discovery only).

**Errors**: none at construction (every gate belongs to configure).

**Edge cases**: a document absent at construction time cannot reach the plugin (the install
gate); a `loaders` override wins over the document's loader section.

### `WebPlugin.configure` — the 13-step compose

**Responsibility**: the single document loading path — read the groups, apply the CLI
authorities, render the site address once, map into the flat payload, validate into the
activation.

**Algorithm** (the mapping table first — step 9's substance):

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

**Errors** (the exact message contracts — all `ValueError` at configphase, all naming the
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
  `UndefinedError`; the single exception to the header's ValueError-and-naming rule).

**Edge cases**:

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

### `build_web_config_data`

**Responsibility**: the pure mapping of the survey answers into the nested payload.

**Algorithm**:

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

**Errors**: none — pure; the survey owns the re-ask loops, the engine owns the write.

**Edge cases**: an empty `site_base_url` writes no `base_url`; `autonomous` absent/None/False
writes no `pipelines`; the values pass verbatim (no casting).

### `document_web_config_examples`

**Responsibility**: the pure round-trip edit — document every absent nested key as a
commented example record carrying its prettyplay library default, inside the existing groups.

**Algorithm**:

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

Record texts (grounded in `PrettyConfig().model_dump()`): `base_url: ''`, `model: ''`,
`generation_prompt: ''`, `classification_prompt: ''`, `generation_attempts: 3`,
`healing_attempts: 2`, `llm_request_attempts: 3`, `request_max_tokens: 16384`,
`send_screenshots: false`, `send_structure: true`, `generation_approve: true`,
`probe_timeout: 0`, `cache_root: ''`; the polling pair `timeout: null`, `delay: 0.5`.

**Errors**: none — a pure edit; the caller's load/dump errors (OSError, YAMLError,
ValueError) stay handled by `run_bootstrap`'s existing except arm (exit 1).

**Edge cases**:

- An absent or empty `agent` group → no agent records; the browser walk still runs; the group
  is never created (the survey wrote the group markers).
- A second run → the marker detection finds every record text in the probe dump → the pending
  buffers stay empty → the dump-compare caller writes nothing.
- Active entries, user comments, and key order are never touched (the round-trip contract).
- The absent top-level `base_url` is never documented (the docs carry the full new-layout
  example) — the walk covers only the nested-zone members.

### `run_bootstrap` step 3b (the caller wiring)

**Responsibility**: own the file I/O around the pure documenter.

**Algorithm**:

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

**Errors**: the existing `(OSError, YAMLError, ValueError)` arm of the bootstrap step
catches, logs ERROR, and fails the command (exit 1) — unchanged.

**Edge cases**: an unchanged document → no write (idempotent, no mtime churn); a non-mapping
document → the documentation is skipped silently (unreachable — the engine wrote the file).

### `BasePage` — the wording realignment

**Responsibility**: the error message and the docstrings name the top-level `base_url` key.

**Algorithm**: replace the four `site.base_url` wordings — the module docstring
("(the top-level ``base_url`` key of ``web.yml``)"), the class docstring (Args: "the site
base URL source"; Raises: "the top-level ``base_url`` key of ``web.yml`` is missing or
empty"), the `url` docstring (the base notation and the trailing-slash sentence), and the
raised message:

```
"the site base URL is unset — set the top-level base_url key of web.yml to build page URLs"
```

**Errors**: the same `PrettyplayError` at the same points (first use — `url` or the
activation call, never construction).

**Edge cases**: none new — the slot semantics (`PrettyPlay.site_base_url`) are unchanged.

---

## Cross-cutting Concerns

- **Error handling**: one strategy — fail at pytest configphase with a clean `ValueError`
  naming the document, never a raw reader traceback and never a mid-test surprise. The gates
  in order: unparsable → non-mapping → empty → the top-level allowlist (the hard cut) → the
  library validation (riding unknowns under dotted paths included). The render failure is a
  configphase raise (the api pattern). The onboarding side adds no new error surface: the
  bootstrap's existing `(OSError, YAMLError, ValueError)` arm covers the new caller wiring.
- **Validation**: `PrettyConfig.model_validate` is the single caster and validator — the
  plugin casts nothing before it, the documenter casts nothing ever (the record texts carry
  the flat model's defaults verbatim), and the payload builder casts nothing (the answers
  pass verbatim). The document key set is validated structurally by the allowlist and the
  riding collection; the value semantics stay with the library.
- **Logging**: configure logs one INFO line for the env scrub (naming the scrubbed
  `PRETTYPLAY_*` variables) and debug-level render logs (carried); the bootstrap logs INFO
  only when the dump-compare writes; the record-count log of the old flow is dropped with
  the old signature. No secrets are ever logged (`web.yml` carries no keys).
- **Caching**: the base_url render runs exactly once at configphase (its result is stored on
  the activation; the api plugin's re-render-on-fixture antipattern is not reproduced). The
  step-cache addressing of the `web` fixture is untouched by this design.
- **Concurrency**: configphase is single-threaded — the env scrub is permanent for the run
  and race-free; no new shared state is introduced (the plugin's activation is written once,
  read per test).

---

## Usages Analysis

### `conventions` (all three cells)

- **What it provides**: the code-writing rules — relative imports, docstring style, the
  Enum style, logging-free TTY practices, testing discipline.
- **Where used**: every changed entity (the enum declaration, the plugin methods, the pure
  builders, the TTY survey).
- **Why chosen**: the cell-level constant every annotation references for style.
- **How exactly**: the enum keeps the plain `enum.Enum` form; the survey stays
  logging-free; the tests keep the class-per-domain layout.

### `pluginator` (plugins cell)

- **What it provides**: `@define.plugin`, `define.option`, the option resolution chain
  (plugin_config_key → env → CLI → default), fixtures as plugin-class methods, the
  configure() lifecycle discovery, the config-time CLI sources.
- **Where used**: `WebPlugin` (the three carriers, the constructor, configure, the web
  fixture), `install()`.
- **Why chosen**: the plugin framework contract — and the design's pivot: the chain's
  `plugin_config_key` resolves flat top-level keys only, which is exactly why the group read
  lives in configure.
- **How exactly**: the carriers declare no `plugin_config_key`; the typed flags are read
  raw from the config's CLI options (the `--base-url` pattern); the marker registration
  precedes the gates.

### `jinja2` (plugins cell)

- **What it provides**: the single render engine — `Environment`/`StrictUndefined`, the
  custom `match_re` test, the required-dependency contract.
- **Where used**: configure step 8 (the top-level `base_url` render, through render.py's
  `render_base_url`).
- **Why chosen**: the api base_url pattern relocated to the site slot; URLs must not be
  silently truncated (StrictUndefined) and multi-line templates collapse to one URL.
- **How exactly**: one render, on a copy, against the environment plus
  `passed_cli_options(config)`; the rendered value reaches the activation.

### `prettyplay` (all three cells)

- **What it provides**: the flat `PrettyConfig` model (the field table, the validators, the
  browser matrix, the endpoint scheme rule, the site http/https rule), the explicit config
  layer, `PrettyPlay` construction, `BrowserConfig`/`SiteConfig`.
- **Where used**: configure step 9–10 (the mapping target and the validation gate), the
  documenter (the re-mapped flat defaults), the payload builder's target model, the web
  cell's runtime consumption.
- **Why chosen**: the single caster and validator — the design changes the document layout,
  never the library.
- **How exactly**: `model_validate` on the mapped payload; `PrettyConfig().model_dump()` for
  the documenter's record texts; `build_pretty_config` in the fixture consumes the
  activation.

### `allure-pytest` (plugins + web cells)

- **What it provides**: the guarded allure import, the StepHooks-to-Allure mapping.
- **Where used**: the web fixture's conditional `AllureStepHooks` attach; the formatter is
  NOT allure-gated.
- **Why chosen / how**: unchanged by this design — the fixture contract is carried over.

### `click` (commands/init cell)

- **What it provides**: the command wrapper, flag validation, the prompt/confirm primitives.
- **Where used**: `survey_web_config` (prompt/confirm), the bootstrap gates.
- **Why chosen / how**: unchanged — the six prompts keep their shapes; `click.Abort`
  propagates (the engine mediator drops the contribution).

### `ruamel-yaml` (commands/init cell)

- **What it provides**: the round-trip load/modify/dump with comment preservation.
- **Where used**: `document_web_config_examples` (the probe, the before-comment pinning, the
  token column surgery), the step-3b caller (the load, the dump-compare).
- **Why chosen**: the commented example records must ride in the file without touching
  active entries, comments, or key order.
- **How exactly**: the shared round-trip instance (preserve_quotes, width 4096);
  `yaml_set_comment_before_after_key` flushes; `start_mark.column` retargeting; a `StringIO`
  probe dump.

### `goga-scaffold`, `goga-onboarding`, `goga-onboarding-hooks`, `goga-onboarding-questions`, `goga-onboarding-generator` (commands/init cell)

- **What they provide**: the session run, the hook context, the question records, the
  buffered tool config serialization; the scaffold engine for template mode.
- **Where used**: the session orchestration around the changed builders — the engine
  serializes and writes the web tool config from the buffered payload (the documenter's
  input), the kind-gated branches, the amendments.
- **Why chosen / how**: unchanged contracts — the only deltas are the payload shape
  (nested) and the survey wording; the engine writes the file exactly as before.

### Imported Usages

- `api AS api_usage` from `goga_tool_pybuggy/api` — untouched by this change (the api plugin
  contract carried verbatim); referenced by the plugins cell's global annotations.
  Path: `goga_tool_pybuggy/api/.usages/api.md`.
- `registration`, `discovery` from `goga_tool_pybuggy/plugins/loaders` — the install gate
  and the loader section read (configure leaves discovery to the constructor).
  Path: `goga_tool_pybuggy/plugins/loaders/.usages/{registration,discovery}.md`.
- `sandbox-session` from `goga_tool_pybuggy/sandbox` — untouched.
  Path: `goga_tool_pybuggy/sandbox/.usages/sandbox-session.md`.
- `pybuggy-web` from `goga_tool_pybuggy/web` (imported by the plugins and the commands/init
  cells) — the consumer meaning of the surveyed fields and the runtime the fixture builds;
  already realigned to the grouped layout.
  Path: `goga_tool_pybuggy/web/.usages/pybuggy-web.md`.
- `configuration`, `autonomy` from `goga_tool_pybuggy/config` (imported by the commands/init
  cell) — the specs schema and the pipelines axis shape; the web payload's `pipelines`
  section follows the same autonomy contract (foreign to the plugin, consumed by the tool's
  own resolver).
  Path: `goga_tool_pybuggy/config/.usages/{configuration,autonomy}.md`.

---

## `.usages/` Update

### Cell: `goga_tool_pybuggy/plugins`

#### Existing Files — Consistency

- **`enable`** → `goga_tool_pybuggy/plugins/.usages/enable.md`
  - Status: current (verified against the new contract in the working tree).
  - Additions needed: none.
  - Updates needed: none — the web paragraphs carry the grouped key set, the group read,
    the three CLI carriers, and the hard-cut failure semantics.

#### New Files

None — the changes stay within the enablement domain (the cookbook supplement rule).

### Cell: `goga_tool_pybuggy/commands/init`

#### Existing Files — Consistency

- **`config-build`** → `goga_tool_pybuggy/commands/init/.usages/config-build.md`
  - Status: current after the 2A fix.
  - Additions needed: none.
  - Updates needed: none — the three passages now match the contract (the top-level
    `base_url` stays undocumented; the agent-group records with the polling block; the
    nested payload in the fixed key order).
- **`init`** → `goga_tool_pybuggy/commands/init/.usages/init.md`
  - Status: current after the 2A fix.
  - Additions needed: none.
  - Updates needed: none — the web branch questions, the artifact table row (nested records,
    no `site` block), and the empty-answer wording align with the contract.

#### New Files

None — the survey, contribution, and bootstrap domains keep their files.

### Cell: `goga_tool_pybuggy/web`

#### Existing Files — Consistency

- **`pybuggy-web`** → `goga_tool_pybuggy/web/.usages/pybuggy-web.md`
  - Status: current after the review fix (the decorator-append passage realigned).
  - Additions needed: none.
  - Updates needed: one line — the per-test decorator passage appends to
    `web.yml:agent.generation_prompt` (was the flat `web.yml:generation_prompt`); the
    addressing paragraph (the top-level `base_url` mapped into the site slot) and the
    `BasePage` error wording match the CODEMANIFEST.

#### New Files

None.

Note: `goga_tool_pybuggy/assets/conventions.md` is not a cell `.usages` file — it is the
packaged convention asset the bootstrap delivers as the consumer
`.goga/usages/conventions.md`; its activation-call rule names the top-level `base_url` of
`web.yml` and is already realigned.

---

## Test Stack Trace

### General Setup

The existing doubles of `tests/plugins/test_web_plugin.py` carry over: `_FakePytestConfig`
(the pluginator config double), `_configured_plugin` (the configphase harness), the
`VALID_DOCUMENT` constant re-based to the nested layout, and the marker/fixture helpers. The
integration suite keeps `_WEB_CONFIG_SOURCE` re-based to the nested layout. The bootstrap
suite keeps `_seed_web_config` writing the nested minimum, and the pinned `_WEB_LAYOUT`
expected Dockerfile bytes. The virtualenv of the repository (`pytest tests/ -x` inside it)
runs everything; no new dependencies.

New shared test constants:

```
NESTED_DOCUMENT — the full nested web.yml (strict false, base_url template, the agent group
                  with every scalar, agent.polling with both keys, the browser group)
OLD_FLAT_DOCUMENT — a former-release flat web.yml (provider, model, site, browser,
                    polling_timeout, polling_delay at top level) — the hard-cut input
SURVEYED_MINIMUM — the payload build_web_config_data returns for the canonical answers
```

### Source File Registry

- `goga_tool_pybuggy/plugins/web_plugin.py` — `WebConfigKeys`, `WebPlugin` (the carriers,
  configure, the fixture)
- `goga_tool_pybuggy/plugins/render.py` — unchanged (`render_base_url`,
  `passed_cli_options`), consumed by configure
- `goga_tool_pybuggy/commands/init/session.py` — `survey_web_config`,
  `build_web_config_data`
- `goga_tool_pybuggy/commands/init/bootstrap.py` — `document_web_config_examples`,
  `_document_browser_defaults`, the shared round-trip instance
- `goga_tool_pybuggy/commands/init/init.py` — `run_bootstrap` step 3b
- `goga_tool_pybuggy/web/pages.py` — `BasePage.url` (the message)
- `goga_tool_pybuggy/web/pretty.py` — unchanged (`build_pretty_config` consumes the
  activation's `site` slot)

---

### Positive Tests

#### `test_web_config_keys_exposes_twenty_five_members`

**Setup**: none (a pure enum contract test, `tests/plugins/test_web_plugin_keys.py`).

**Input**: `WebConfigKeys` — the re-based `_CONTRACT_MEMBERS` constant (25 name→value pairs
in the declaration order).

**Trace**:
```
assert list(WebConfigKeys) == _CONTRACT_MEMBERS
  → WebConfigKeys.__members__            # the declaration order is the contract order
```

**Assertions**:
```
len(WebConfigKeys) == 25
[(m.name, m.value) for m in WebConfigKeys] == _CONTRACT_MEMBERS
  # FILENAME "web.yml", STRICT "strict", BASE_URL "base_url", AGENT "agent", …
  # AGENT_POLLING "agent.polling", AGENT_POLLING_TIMEOUT "agent.polling.timeout",
  # AGENT_POLLING_DELAY "agent.polling.delay", BROWSER "browser"
```

**Sufficiency**: pins the key set the allowlist, the documenter, and the payload builder all
consume — a member drift breaks the hard cut or the documentation silently.

---

#### `test_web_config_keys_top_level_members_are_the_allowlist`

**Setup**: none.

**Input**: the four top-level members.

**Trace**:
```
{WebConfigKeys.STRICT.value, WebConfigKeys.BASE_URL.value,
 WebConfigKeys.AGENT.value, WebConfigKeys.BROWSER.value}
  → configure step 5 consumes exactly this set
```

**Assertions**:
```
the set == {"strict", "base_url", "agent", "browser"}
```

**Sufficiency**: the allowlist is data-driven — this test keeps it so (no literal drift in
configure).

---

#### `test_web_config_keys_agent_scalars_mirror_flat_fields`

**Setup**: none.

**Input**: the 17 agent scalar members.

**Trace**:
```
tails = [m.value.split(".", 1)[1] for m in the agent scalars]
  → the mapping step uses the tails as the flat field names
```

**Assertions**:
```
tails == ["provider", "base_url", "model", "generation_model",
          "classification_model", "generation_prompt", "classification_prompt",
          "interactive", "generation_attempts", "healing_attempts",
          "llm_request_attempts", "request_max_tokens", "send_screenshots",
          "send_structure", "generation_approve", "probe_timeout", "cache_root"]
WebConfigKeys.AGENT_POLLING_TIMEOUT.value → "agent.polling.timeout" (maps polling_timeout)
WebConfigKeys.AGENT_POLLING_DELAY.value   → "agent.polling.delay"   (maps polling_delay)
```

**Sufficiency**: the tail-is-flat-field invariant is what makes the 9-step mapping a
single table — a renamed flat field or member must break here, not in production.

---

#### `test_web_plugin_declares_the_three_cli_carriers_only`

**Setup**: `_FakePytestConfig`; the plugin wired via `_configured_plugin`.

**Input**: the option declarations of `WebPlugin`.

**Trace**:
```
WebPlugin option descriptors
  → three define.option directives: strict (--strict-mode), interactive (--interactive),
    browser_endpoint (--browser-endpoint)
  → none carries plugin_config_key
```

**Assertions**:
```
the declared option set == {"strict", "interactive", "browser_endpoint"}
no option's plugin_config_key is set
```

**Sufficiency**: the contract's single-loading-path constraint — a reintroduced
config-key option would shadow the group read and silently dual-read the document.

---

#### `test_configure_maps_the_nested_document_into_the_activation`

**Setup**: `_configured_plugin(NESTED_DOCUMENT)` with the env carrying a variable the
`base_url` template uses (e.g. `SITE_HOST=example.test`), `base_url:
"https://{{ SITE_HOST }}/app"`.

**Input**: the full nested document.

**Trace**:
```
WebPlugin.configure()
  → step 4 copy; step 5 allowlist passes (strict, base_url, agent, browser)
  → step 6 walk: 17 agent scalars + polling pair collected; browser rides
  → step 8 render: "https://{{ SITE_HOST }}/app" → "https://example.test/app"
  → step 9 payload: strict, site={"base_url": rendered}, provider, base_url (LLM), …,
    polling_timeout, polling_delay, browser
  → step 10 activation = PrettyConfig.model_validate(payload)
```

**Assertions**:
```
plugin.activation.site.base_url == "https://example.test/app"
plugin.activation.provider == <the document agent.provider>
plugin.activation.base_url == <the document agent.base_url>
plugin.activation.polling_timeout == <agent.polling.timeout>
plugin.activation.polling_delay == <agent.polling.delay>
plugin.activation.browser.name == <browser.name>
```

**Sufficiency**: the design's core mapping — every nested group lands in the right flat
slot, and the rendered (never raw) site value reaches the activation.

---

#### `test_configure_fills_library_defaults_from_surveyed_minimum`

**Setup**: `_configured_plugin(SURVEYED_MINIMUM_DOCUMENT)` (the payload the session writes:
strict false, agent {provider, generation_model, classification_model, interactive false},
browser {name, headless}).

**Trace**:
```
configure → the walk collects only the surveyed keys → the payload leaves every other
flat field absent → model_validate applies the library defaults
```

**Assertions**:
```
plugin.activation.provider == "openai" (the answered value)
plugin.activation.model == ""            # the library default — never surveyed
plugin.activation.polling_timeout is None
plugin.activation.polling_delay == 0.5
plugin.activation.site.base_url == ""
```

**Sufficiency**: the onboarding-written minimum must validate and run — the documenter's
records (not the payload) carry the rest.

---

#### `test_configure_reads_typed_cli_flags_raw` (carried, re-based)

**Setup**: `_configured_plugin(document, cli={"--strict-mode": True, "--interactive": True})`.

**Trace**: the raw flag read of step 2 → the re-store of step 11.

**Assertions**: `plugin.strict is True and plugin.interactive is True` over a document
carrying `strict: false` / `agent.interactive: false`.

**Sufficiency**: the CLI authority over the document mode keys (the pluginator chain cannot
carry it).

---

#### `test_configure_injects_typed_endpoint_into_browser_copy`

**Setup**: `_configured_plugin(document_without_browser_endpoint,
cli={"--browser-endpoint": "ws://127.0.0.1:9222"})`.

**Trace**:
```
step 7 → browser copy gains endpoint "ws://127.0.0.1:9222" → model_validate
  → the supplied document object unchanged (assert the original mapping's keys)
```

**Assertions**:
```
plugin.activation.browser.endpoint == "ws://127.0.0.1:9222"
"endpoint" not in the original document's browser mapping   # the copy rule
```

**Sufficiency**: the endpoint authority plus the never-mutate rule — the injected copy,
not the reader's document.

---

#### `test_configure_registers_marker_and_installs_formatter` (carried)

**Setup/Trace/Assertions**: unchanged from the current suite — the marker lands on
`config.addinivalue_line("markers", …)` before the gates; the formatter installed
unconditionally. Sufficiency: the ordering requirement (marker before gates).

---

#### `test_build_web_config_data_payload_shape`

**Setup**: none (the pure builder, `tests/commands/init/test_session.py`).

**Input**: `answers = {"provider": "anthropic", "generation_model": "claude-3-7",
"classification_model": "claude-3-7", "site_base_url": "https://{{ HOST }}",
"browser_name": "firefox", "headless": True}`, `autonomous=False`.

**Trace**:
```
build_web_config_data(answers, False)
  → strict False; base_url the template; agent the 4-key group; browser {firefox, True};
    no pipelines
```

**Assertions**:
```
list(payload) == ["strict", "base_url", "agent", "browser"]
payload["strict"] is False
payload["base_url"] == "https://{{ HOST }}"
payload["agent"] == {"provider": "anthropic", "generation_model": "claude-3-7",
                     "classification_model": "claude-3-7", "interactive": False}
payload["browser"] == {"name": "firefox", "headless": True}
```

**Sufficiency**: the payload's shape is the document contract — the order, the active
defaults, the group nesting.

---

#### `test_build_web_config_data_empty_site_answer_writes_no_base_url`

**Input**: `site_base_url=""`, `autonomous=None`.

**Assertions**: `"base_url" not in payload`; `list(payload) == ["strict", "agent",
"browser"]`.

**Sufficiency**: the empty-answer rule — the key stays absent and undocumented (the 2A
decision's payload side).

---

#### `test_build_web_config_data_enabling_answer_emits_the_web_axis` (carried)

**Input**: `autonomous=True`. **Assertions**: `payload["pipelines"] ==
{"web.automate": {"autonomous": True}}`; `list(payload)[-1] == "pipelines"`.

**Sufficiency**: the autonomy confirm's only payload effect, last-key pinned.

---

#### `test_build_web_config_data_payload_survives_the_plugin_mapping`

**Setup**: the payload written to a web.yml; `_configured_plugin` over it.

**Trace**: the session-written minimum → configure → the activation validates.

**Assertions**: `plugin.activation.provider == the answered provider` (no error).

**Sufficiency**: replaces the old direct `PrettyConfig.model_validate(payload)` test (the
nested payload no longer validates flat) — the round trip through the plugin's mapping is
the new integration invariant.

---

#### `test_document_web_config_examples_documents_absent_agent_scalars`

**Setup**: `tests/commands/init/test_bootstrap.py`; the surveyed minimum loaded round-trip
into a `CommentedMap` (the shared instance).

**Input**: the document via the pure call.

**Trace**:
```
document_web_config_examples(document)
  → probe: ^agent:\n([ \t]+)\S → column 2
  → walk: provider/generation_model/classification_model/interactive active;
    base_url, model, prompts, attempts, … buffered
  → flush above generation_model (base_url, model), above interactive (the prompt pair),
    above the last active key (the tail + the polling block)
  → the browser walk as today
```

**Assertions** (on the re-dumped text):
```
"  # base_url: ''" present at column 2; every record text of the walk present exactly once
active keys unchanged: provider, generation_model, classification_model, interactive
"  # polling:" / "  #   timeout: null" / "  #   delay: 0.5" present inside the agent block
no "# site:" record anywhere
```

**Sufficiency**: the nested documentation itself — the records, their indentation, their
library defaults.

---

#### `test_document_web_config_examples_is_idempotent`

**Setup**: the surveyed-minimum file documented once; the file re-loaded.

**Trace**:
```
first pass → the records added → dump written
second pass (a fresh load of the written file) → every record text found in the probe
  → nothing pending → the document unchanged → the caller writes nothing
```

**Assertions**:
```
the second dump equals the first dump
the file bytes and mtime unchanged after the second caller pass
```

**Sufficiency**: the bootstrap's repeat-run contract — a duplicate record or a rewrite churn
would corrupt hand-edited files.

---

#### `test_document_web_config_examples_never_touches_active_entries_and_comments`

**Setup**: the minimum plus a user comment above `agent.provider` and an extra active key
(`agent.probe_timeout: 3`).

**Assertions**: the user comment survives verbatim; `agent.probe_timeout` stays active (no
duplicate record for it); the key order unchanged.

**Sufficiency**: the round-trip contract over user-authored content.

---

#### `test_document_web_config_examples_uncommented_records_validate`

**Setup**: the documented file; every commented agent record uncommented (the `# ` prefix
stripped at the record lines).

**Trace**:
```
yaml.load(the uncommented file) → configure → model_validate
```

**Assertions**: the activation validates; each uncommented key equals the record's default
(`model == ""`, `generation_attempts == 3`, `polling_timeout is None`, `polling_delay ==
0.5`, …).

**Sufficiency**: the uncomment-to-activate promise — the record texts ARE the library
defaults and the records sit at the group's own indentation (the pinning-position design).

---

#### `test_writer_signature_matches_contract` (re-based row)

**Input**: `document_web_config_examples.__annotations__`.

**Assertions**: `{"document": CommentedMap, "return": CommentedMap}`.

**Sufficiency**: the 1A fix's signature is contract-pinned.

---

#### `test_bootstrap_web_kind_composes_the_pinned_web_layout` (re-based)

**Setup**: `_seed_web_config` writes the nested minimum; the bootstrap runs.

**Trace**: the session seed → the documenter → the Dockerfile playwright section.

**Assertions**: `dockerfile.read_text() == _WEB_LAYOUT` (the pinned bytes, the browser from
the nested `browser.name`).

**Sufficiency**: the end-to-end bootstrap delivery for the web kind, nested.

---

#### `test_integration_web_config_drives_the_run` (re-based)

**Setup**: `tests/plugins/test_integration.py`; `_WEB_CONFIG_SOURCE` re-based to the nested
layout.

**Trace**: the installed plugins read the nested web.yml → configure → the `web` fixture
resolves.

**Assertions**: the fixture resolves; the activation fields match the source; carried
assertions unchanged.

**Sufficiency**: the nested document drives a real pluginator run end to end.

---

### Negative Tests

#### `test_configure_fails_configphase_on_flat_layout_document` (the hard cut)

**Setup**: `_configured_plugin(OLD_FLAT_DOCUMENT)` — the former release's document
(`provider`, `base_url`, `model`, `site`, `browser`, `polling_timeout`, `polling_delay`,
… at top level).

**Trace**:
```
configure → step 4 copy → step 5 allowlist → offending == every flat key
  → ValueError before any group read
```

**Assertions**:
```
pytest.raises(ValueError) with the message containing:
  "web.yml"                      # the named document
  "provider", "site", "model", "polling_timeout", "polling_delay"   # every offender named
  "unknown top-level keys"       # the hard-cut headline
```

**Sufficiency**: THE hard cut — an old document fails once, at configphase, naming every
offending key so the manual fix is mechanical. No rescue path may ever appear.

---

#### `test_configure_fails_configphase_on_unknown_top_level_key`

**Input**: the nested document plus a top-level `extra: 1`.

**Assertions**: `ValueError`; "web.yml" and "extra" in the message; the nested groups are
not named.

**Sufficiency**: the allowlist rejects new top-level keys too — not just the old flat ones.

---

#### `test_configure_fails_configphase_on_unknown_agent_key`

**Input**: `agent: {provider: openai, foo: 1}`.

**Trace**: step 6 rides `agent.foo` → step 10 `model_validate` → the forbid rule names it.

**Assertions**: `ValueError`; "agent.foo" in the chained pydantic detail; "web.yml" in the
message.

**Sufficiency**: the riding rule — a nested unknown never collides with a flat field name
and is named with its dotted path.

---

#### `test_configure_fails_configphase_on_unknown_polling_key`

**Input**: `agent: {provider: openai, polling: {timeout: null, foo: 1}}`.

**Assertions**: `ValueError`; "agent.polling.foo" in the chained detail.

**Sufficiency**: the subgroup's own riding rule.

---

#### `test_configure_fails_configphase_on_scalar_agent_section`

**Input**: `agent: openai` (a non-mapping agent).

**Trace**: the scalar rides whole as `agent` → the forbid rule rejects the bare name.

**Assertions**: `ValueError`; "agent" named in the chained detail (the whole-value ride
spec).

**Sufficiency**: the non-mapping ride — a clean library error, never a walk TypeError.

---

#### `test_configure_fails_configphase_on_scalar_polling_section`

**Input**: `agent: {provider: openai, polling: 5}`.

**Assertions**: `ValueError`; "agent.polling" named in the chained detail.

**Sufficiency**: the subgroup's non-mapping ride.

---

#### `test_configure_fails_configphase_on_empty_document`

**Input**: a document of only `pipelines`/`loader` (the foreign sections dropped, the copy
empty).

**Assertions**: `ValueError` naming `web.yml`; the message names "the agent group with
provider and the browser group with name".

**Sufficiency**: the empty gate's re-based message — the surveyed minimum is the stated
floor.

---

#### `test_configure_fails_configphase_on_non_mapping_and_unparsable` (carried)

**Input**: a list document; a `":\n"` document.

**Assertions**: the carried errors (the explicit mapping error; the unparsable error naming
the document) — unchanged texts.

**Sufficiency**: the parse guard precedes every group read.

---

#### `test_configure_base_url_unknown_variable_fails_configphase` (carried, re-based)

**Input**: the nested document with `base_url: "https://{{ UNKNOWN_VAR }}"`.

**Assertions**: `pytest.raises(UndefinedError)` — the raw render error, no document naming
(carried; StrictUndefined).

**Sufficiency**: the unknown-variable cut stays at configphase after the key relocation.

---

#### `test_old_flat_web_config_fails_the_subprocess_run`

**Setup**: `tests/plugins/test_integration.py`; a scratch project (conftest installing the
plugins) with `OLD_FLAT_DOCUMENT` as its web.yml; pytest run in a subprocess.

**Trace**:
```
subprocess pytest → pytest_configure → WebPlugin.configure → the allowlist error
  → the failure surfaces in the run's output naming web.yml and the offending keys;
    exit code nonzero
```

**Assertions**: the combined output (stdout + stderr) contains `web.yml`, `provider`, and
`site` (substring checks, traceback-tolerant); the exit code is nonzero. The observable
form (a clean ERROR line vs an INTERNALERROR traceback) is pytest's choice for a plain
`ValueError` from `configure()` — not pinned here; a clean one-line form would require a
`pytest.UsageError` at the plugin boundary, a contract change out of this change's scope.

**Sufficiency**: the hard cut observed from outside the process — the failure a consumer
of the former release actually sees.

---

### Edge Case Tests

#### `test_configure_agent_polling_partial_applies_half`

**Input**: `agent.polling: {timeout: 30}` only.

**Assertions**: `polling_timeout == 30`; `polling_delay == 0.5` (the library default).

**Sufficiency**: the subgroup maps member-wise, not as a block.

---

#### `test_configure_absent_agent_group_keeps_library_defaults`

**Input**: `{browser: {name: chromium}}` (a browser-only document — not empty).

**Assertions**: validates; `provider == "openai"` (the library default); no error.

**Sufficiency**: the structural gate is emptiness only — the old flat behavior preserved
(the empty-gate message describes the surveyed minimum, not a structural mandate).

---

#### `test_configure_null_agent_and_browser_groups_with_typed_endpoint`

**Input**: `agent:` (null) and `browser:` (null), the typed endpoint flag set.

**Assertions**: validates; the endpoint lands in the created browser group; the agent null
rides as absent (the library defaults apply).

**Sufficiency**: the null-group forms a hand-edited file can carry.

---

#### `test_configure_base_url_non_string_rides_into_validation`

**Input**: `base_url: [1, 2]` (a non-string, non-empty base).

**Trace**: the render is skipped (the shape check) → the raw value rides into the site slot
(`site = {"base_url": [1, 2]}`) → the validator rejects it.

**Assertions**: `ValueError` with the pydantic detail naming `site.base_url` (never a render
TypeError; the flat `base_url` field is not named).

**Sufficiency**: the render guards its own input; the library owns the shape rule; the
routing names the field the user actually set.

---

#### `test_configure_empty_top_level_base_url_keeps_the_agent_endpoint`

**Input**: the nested document with the top-level `base_url: ""` and
`agent.base_url: "https://llm.example"`.

**Trace**: the render is skipped (the empty-string shape check) → the site slot carries the
raw `""` → the agent walk fills the flat `base_url` field → both validate.

**Assertions**: no error; `plugin.activation.site.base_url == ""` (unset); 
`plugin.activation.base_url == "https://llm.example"` (the agent endpoint intact).

**Sufficiency**: the field-collision cut — the top-level `base_url` routing (any present
value, an empty string included) never reaches the flat LLM-endpoint field, so an explicit
empty address cannot silently drop the `agent.base_url` proxy.

---

#### `test_configure_empty_typed_endpoint_forces_local_launch`

**Input**: the document with `browser: {name: chromium, endpoint: "ws://old"}` and the
typed `--browser-endpoint=""`.

**Assertions**: `plugin.activation.browser.endpoint == ""` (the empty string applies
verbatim — the local launch over a document endpoint).

**Sufficiency**: the empty-string authority of the typed flag.

---

#### `test_document_web_config_examples_noop_without_agent_group`

**Input**: a document without an `agent` group (a hand-stripped file).

**Assertions**: no agent records; the browser walk still runs; the group is never created.

**Sufficiency**: the constraint "do not create absent sections beyond the group markers the
survey wrote".

---

#### `test_document_web_config_examples_absent_top_level_base_url_stays_undocumented`

**Setup**: the surveyed minimum with an EMPTY site answer (no top-level `base_url`).

**Input**: the documenter pass.

**Assertions**: no commented `base_url` record at the top level anywhere in the dump; the
agent records present as usual.

**Sufficiency**: the 2A decision pinned from the documenter side — the docs (not the file)
carry the full example.

---

#### `test_unset_base_url_fails_loudly_naming_the_directive` (re-based)

**Setup**: `tests/web/test_pages.py`; `BasePage(FakeWeb(), "")` with an empty
`site_base_url`.

**Trace**: `BasePage.url` → the empty-base branch → the re-worded `PrettyplayError`.

**Assertions**:
```
"base_url" in str(excinfo.value)      # the top-level key named
"web.yml" in str(excinfo.value)       # the document named
"site.base_url" not in str(excinfo.value)
```

**Sufficiency**: the actionable failure names the key the user must actually set in the new
layout.

---

#### `test_storage_web_fixture_rebased` (re-base only)

**Setup**: `tests/config/test_storage.py`; the flat web.yml fixture text re-based to the
nested layout (the `pipelines` entries unchanged).

**Assertions**: carried — the storage resolves the autonomy axis from the re-based file.

**Sufficiency**: the storage layer's fixture rides the new layout without behavior change.

---

## Additional Instructions for the Implementation Agent

- **The working-tree CODEMANIFESTs are the contract.** Implement against them, not against
  this document's paraphrases; where this document pins concrete texts (the error messages,
  the record texts, the message wordings), they are the design's refinement of the contract
  requirements and satisfy them.
- **Implementation order**: `goga_tool_pybuggy/plugins/web_plugin.py` (the enum, then the
  plugin: delete the twenty config-key option directives, keep the three carriers, rewrite
  configure) → `commands/init/session.py` (`survey_web_config` prompt texts per the
  CODEMANIFEST wording, `build_web_config_data`) → `commands/init/bootstrap.py` (the shared
  round-trip instance, the new documenter, keep `_document_browser_defaults`) →
  `commands/init/init.py` (the step-3b caller) → `web/pages.py` (the four wording swaps) →
  the tests → the docs and the packaged skills.
- **Carry verbatim from the current implementation**: the parse-guard and validation error
  texts, `_scrub_prettyplay_env`, `web_cache_path`, the marker help line, the fixture
  algorithm, `render.py` and `pretty.py` untouched, the `install()` step order (only the
  step-4 wording delta lands).
- **Docs realignment (grep-driven)**: `docs/web/configuration.md` (the layout reference from
  task.md verbatim — the canonical example), `docs/web/index.md`, `docs/web/steps.md`,
  `docs/getting-started.md`, `docs/configuration.md`, `docs/plugins/index.md`,
  `docs/pipelines/web-fix.md`, `docs/pipelines/web-patch.md`,
  `docs/pipelines/web-automate.md`, `docs/cli/init.md`. Grep for `site.base_url`,
  `site:`, the flat key names at top level, and `polling_timeout`/`polling_delay` as
  document keys; the canonical layout reference of task.md is included verbatim by decision.
- **Packaged skills realignment (grep-driven)**: every `SKILL.md` under
  `goga_tool_pybuggy/skills/` that shows a web.yml example or names `site.base_url` /
  flat top-level keys — grep first, then realign each hit to the grouped layout. Careful:
  `site_base_url` (the runtime attribute) and flat field names inside the plugin's mapping
  notes are legitimate — only document-layout claims change.
- **Tests to re-base** (the full list): `tests/plugins/test_web_plugin_keys.py`
  (`_CONTRACT_MEMBERS`), `tests/plugins/test_web_plugin.py` (`VALID_DOCUMENT`, the option
  inventory, the message assertions), `tests/plugins/test_integration.py`
  (`_WEB_CONFIG_SOURCE` + the subprocess hard-cut test), `tests/commands/init/
  test_bootstrap.py` (the writer-signature row, `_seed_web_config`, `_WEB_LAYOUT`,
  the documenter block), `tests/commands/init/test_session.py` (the payload tests; replace
  the direct `PrettyConfig.model_validate(payload)` test with the plugin-mapping round
  trip), `tests/config/test_storage.py` (the fixture text), `tests/web/test_pages.py` (the
  message assertions).
- **Acceptance**: `pytest tests/ -x` green inside the repository virtualenv, and
  `ruff check goga_tool_pybuggy/` clean. The old-layout failure must be observable in a
  subprocess run (the negative integration test), not only in-process.
- **Out of scope** (hard boundaries): prettyplay (no library change — the flat model is the
  validation target), the loader machinery, the `pipelines` semantics (foreign to the
  plugin), the CLI flag authority surface (no new flags, no flag renames), `api.yml`.
- **Do not** add a migration writer, a dual read, or a deprecated-key rescue — the hard cut
  is the contract. Do not cast any document value before `model_validate`. Do not create
  absent groups in the documenter. Do not write the file when the dump-compare finds no
  change.
- **Apply-stage note**: this document's record-text and layout pins (the `  # polling:` /
  `  #   timeout: null` emitted block form — hash+1 on the head line, hash+3 on the nested
  lines at the probed column — the tail-records position above the group's last active key)
  are the design's choice where the contract's algorithm leaves byte-level freedom; the
  pinned `_WEB_LAYOUT` and documenter tests encode them. The backtick-reference lint rule
  (annotation links must resolve in-file) applies to CODEMANIFEST edits only — the docs
  pages and SKILL.md files may reference keys freely.
