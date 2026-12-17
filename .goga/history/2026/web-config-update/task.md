# Web config layout restructure — grouped `web.yml` (`agent`, `browser`, top-level `base_url`)

## Current State

The web test kind reads `.goga/tools/pybuggy/web.yml` — a **flat** document: 22 top-level keys
(`provider`, `base_url` — the LLM API endpoint, `model`, `generation_model`, `classification_model`,
`generation_prompt`, `classification_prompt`, `strict`, `interactive`, `polling_timeout`,
`polling_delay`, `generation_attempts`, `healing_attempts`, `llm_request_attempts`,
`request_max_tokens`, `send_screenshots`, `send_structure`, `generation_approve`, `probe_timeout`,
`cache_root`) plus two nested groups — `site` (holding the tested site's `base_url` Jinja2 template)
and `browser` — and the foreign sections `pipelines` and `loader:`.

The canonical key set is the flat `WebConfigKeys` enum (`goga_tool_pybuggy/plugins/web_plugin.py`):
every plugin directive loads its own flat key through a pluginator `plugin_config_key`
(`plugin_config.get(key)` — flat top-level lookups only) and rides 1:1 into the flat library model
`PrettyConfig` of prettyplay (the single caster/validator). `goga tool pybuggy init` (kind `web` or
`both`) surveys the minimum and writes it through `build_web_config_data`; the bootstrap's
`document_web_config_examples` adds commented example records for every absent key, walking the flat
enum order. Docs (`docs/web/configuration.md` and related pages) and the test suite mirror the flat
layout.

What is unsatisfactory: the flat layout mixes the tested-site address with LLM directives at one
level and does not group the LLM-related knobs — the file is hard to read and to extend.

## Description

Restructure the `web.yml` document layout into groups, field by field:

| Current (flat) | New |
|---|---|
| `strict: false` | `strict: false` — top level, unchanged |
| `site.base_url` (the tested site address) | `base_url` — top level; the `site` group is removed; the Jinja2 render-once semantics are preserved |
| `provider` | `agent.provider` |
| `base_url` (the LLM API endpoint) | `agent.base_url` |
| `model`, `generation_model`, `classification_model`, `generation_prompt`, `classification_prompt` | same names under `agent.*` |
| `interactive: false` | `agent.interactive` |
| `polling_timeout`, `polling_delay` | the nested group `agent.polling: {timeout, delay}` |
| `generation_attempts`, `healing_attempts`, `llm_request_attempts`, `request_max_tokens`, `send_screenshots`, `send_structure`, `generation_approve`, `probe_timeout`, `cache_root` | same names under `agent.*` |
| `browser: {name, screen, endpoint, accept_dialogs, speed, timeout, ignore_https_errors, headless}` | unchanged |
| `pipelines: {web.automate: {autonomous: true}}` | unchanged (foreign section) |

Canonical layout reference (the target structure; commented lines are the documenter's example
records, uncommented lines one active state — the init-written minimum plus active `base_url`
entries: the example carries a top-level one and an `agent` one, and the init survey writes the
top-level one only):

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

Key decisions:

- The prettyplay library **does not change**: `PrettyConfig` stays the flat validation model. The
  mapping nested document → flat model is the web plugin's job: `agent.*` → the flat LLM fields,
  `agent.polling.{timeout, delay}` → `polling_timeout` / `polling_delay`, the top-level `base_url` →
  the `site.base_url` slot of the activation (Jinja2-rendered once at configphase, as today).
- pluginator's `plugin_config_key` resolves flat top-level keys only, so the directive loading moves
  from per-key flat options to reading the document groups from `plugin_config` in `configure()` and
  mapping them into the flat validation payload — the single validation gate design is preserved.
- The init survey questions stay as-is (the `site_base_url` answer now writes the top-level
  `base_url`); the written minimum becomes `strict`, `base_url` (when answered, non-empty),
  `agent: {provider, generation_model, classification_model, interactive}`, `browser: {name,
  headless}`, and `pipelines` last when autonomy was confirmed.
- **Hard cut**: the old flat layout becomes a validation error — an old-layout file fails at pytest
  configuration with a clean error naming `web.yml` and the offending top-level keys; no dual read,
  no auto-migration writer. Docs carry the new-layout example for manual migration.

## Scope

**In scope:**

- `goga_tool_pybuggy/plugins/web_plugin.py` — restructure `WebConfigKeys` to the nested layout
  (the `agent` group, the `agent.polling` subgroup, the top-level `base_url`, the removed `site`
  group), rework the directive loading (group reading in `configure()`, nested→flat mapping), and
  realign the gates: the empty-document message, the unknown-key detection on the nested layout
  (top level, `agent.*`, `agent.polling.*`, `browser.*`), the `base_url` Jinja2 render, and the
  `--browser-endpoint` injection.
- `goga_tool_pybuggy/commands/init/session.py` — `survey_web_config` (answer shape: `site_base_url`
  → the top-level `base_url`), `build_web_config_data` (the new payload shape and key order).
- `goga_tool_pybuggy/commands/init/bootstrap.py` — `_web_example_record`, the example blocks
  (`_SITE_BLOCK` removed; an `agent` block and an `agent.polling` block appear),
  `_document_browser_defaults` (unchanged behavior), `document_web_config_examples` (record walk and
  pinning for the nested layout — agent records at the agent-group indentation),
  `_read_surveyed_browser_name`.
- CODEMANIFEST contracts: `goga_tool_pybuggy/plugins/CODEMANIFEST` (`WebConfigKeys`, `WebPlugin`
  annotations), `goga_tool_pybuggy/commands/init/CODEMANIFEST` (`survey_web_config`,
  `build_web_config_data`, `document_web_config_examples` annotations).
- Docs: `docs/web/configuration.md` (key tables, layout examples, the surveyed-minimum section),
  plus every other docs page showing a `web.yml` example (`docs/getting-started.md`,
  `docs/configuration.md`, `docs/plugins/index.md`, `docs/pipelines/web-automate.md` and the rest
  found by search).
- Packaged skills: `goga_tool_pybuggy/skills/**` — every SKILL.md referencing the `web.yml` layout
  keys (`provider`, `generation_model`, `classification_model`, `site.base_url` — found by grep
  over `skills/`: the web-automate requirements intake/report/review, web-fix-collect
  intake/report, web-patch-collect intake/report skills' read-verbatim instructions, the
  `pybuggy-web-usage` and `pybuggy-web-cookbook` environment-switching notes) realigned to the
  new key paths (`agent.*`, the top-level `base_url`) — the shipped automation skills must not
  read keys the new layout no longer carries.
- Cell usages and the packaged convention asset describing the `web.yml` layout:
  `commands/init/.usages/{config-build.md, init.md}` (the surveyed-minimum payload and the
  commented-record layout), `plugins/.usages/enable.md`, `web/.usages/pybuggy-web.md` (the
  `site.base_url` directive wording → the top-level `base_url`), and
  `assets/conventions.md` (the packaged test convention's `site.base_url` (`web.yml`)
  reference) — realigned to the new key paths.
- Tests: `tests/plugins/test_web_plugin_keys.py`, `tests/plugins/test_web_plugin.py`,
  `tests/plugins/test_integration.py` (the `_WEB_CONFIG_SOURCE` surveyed minimum and the subprocess
  runs — the flat document now fails the hard-cut gate), `tests/commands/init/test_bootstrap.py`,
  `tests/commands/init/test_session.py`, `tests/commands/init/test_init.py`,
  `tests/commands/init/test_init_integration.py`, `tests/test_autonomy_integration.py`, and the
  `web.yml` fixture text of `tests/config/test_storage.py` (its document carries old-layout keys;
  storage keeps passing — the text re-bases on the new layout for consistency) — realigned to the
  new layout, including the hard-cut error on an old-layout document.

**Out of scope:**

- Any change to the prettyplay library (version pin `>=0.0.4,<0.1.0` stays).
- The `loader:` section and the fixture-discovery machinery.
- The `pipelines` semantics and the autonomy resolver (`goga_tool_pybuggy/config`).
- The CLI flags (`--strict-mode`, `--interactive`, `--browser-endpoint`) and their authority rules.
- Old-layout compatibility of any form: no dual read, no auto-migration writer (hard cut).
- The api kind's `api.yml` layout.

## Acceptance Criteria

- A `web.yml` written in the new layout validates and drives the run: the top-level `base_url`
  renders as a Jinja2 template once at configphase (the api `base_url` pattern — `StrictUndefined`,
  typed-CLI-option context, whitespace collapse) and lands in the activation's site address;
  `agent.*` map to the flat LLM fields; `agent.polling.{timeout, delay}` map to
  `polling_timeout` / `polling_delay`; `browser` and the foreign `pipelines` / `loader:` sections
  behave exactly as before.
- An old-layout (flat) document fails at pytest configuration with a clean error naming
  `web.yml` and the offending top-level keys — before any collection or browser start.
- `goga tool pybuggy init` (kind `web` or `both`) writes the surveyed minimum in the new layout
  and documents every absent key as a commented example record inside the new layout (agent-group
  records at the group's indentation, the `agent.polling` block, browser records as today, no
  `site` block) — idempotently, never touching active entries.
- Unknown keys anywhere in the new layout (top level, `agent.*`, `agent.polling.*`, `browser.*`)
  fail the run at pytest configuration with the clean naming error.
- The CODEMANIFEST contracts of `goga_tool_pybuggy/plugins` and `goga_tool_pybuggy/commands/init`
  describe the new layout; the docs pages show only the new layout.
- `pytest tests/ -x` passes in a virtualenv; `ruff check goga_tool_pybuggy/` is clean.

## Stack

- **Frameworks:** pytest (the plugin runtime and the test suite), pluginator (plugin options and
  lifecycle).
- **Libraries:** pydantic 2 (the mapping payloads and the library model), prettyplay
  (`PrettyConfig` / `BrowserConfig` / `SiteConfig` — the flat validation target), ruamel.yaml
  (round-trip edits of `web.yml` in the documenter), click (the init survey), jinja2 (the
  `base_url` template render).
- **Infrastructure:** none.

## External Dependencies

| Component  | Usage file                        | Status   |
|------------|-----------------------------------|----------|
| pluginator | `.goga/usages/cooks/pluginator.md` | existing |
| prettyplay | `.goga/usages/cooks/prettyplay.md` | existing |
| ruamel.yaml | `.goga/usages/cooks/ruamel-yaml.md` | existing |
| click      | `.goga/usages/cooks/click.md`      | existing |
| jinja2     | `.goga/usages/cooks/jinja2.md`     | existing |

No usage file is created or updated by this task; no synced dependency is involved.

## Risks and Constraints

- **Hard cut is intentional** — existing consumer `web.yml` files in the flat layout break at
  configuration; the error must name the offending keys so the manual fix is mechanical, and the
  docs must carry the full new-layout example.
- `plugin_config_key` is flat-only: moving the directive loading into `configure()` must not
  weaken the single validation gate — every value (document groups included) still passes through
  `PrettyConfig.model_validate` with the unknown keys riding along, and the typed CLI flags keep
  their authority (`--strict-mode`, `--interactive` force-on; `--browser-endpoint` injection).
- The documenter's commented records for the nested `agent` keys must land inside the `agent`
  mapping at the group's emitted indentation (the probe-measured column — the existing
  `_document_browser_defaults` technique), or an uncommented record would escape the group.
- `_WEB_DEFAULTS` derives from the flat library model — the record texts must re-map the flat
  defaults onto the nested layout (`agent.polling` defaults from `polling_timeout` /
  `polling_delay`).
- ruamel round-trip edits must preserve user comments and key order (the existing documenter
  contract).
- The empty-document gate message and the unknown-key detection must be re-based on the nested
  key set, including a non-mapping `agent` or `agent.polling` group (a scalar section rides into
  the validation and fails with its clean error, the `site`-group precedent).

## Scope Estimate

Single task — no decomposition. The surfaces interlock through one key-set contract
(`WebConfigKeys` is consumed data-driven by the plugin gates, the init survey, the example
documentation, and the tests), so splitting would produce shards without independent value.
Scale: ~6–8 source files, 2 CODEMANIFESTs, ~4 doc pages plus ~10 packaged SKILL.md files and
~5 cell-usage/convention files, ~9 test files.

## Existing Architecture

- `goga_tool_pybuggy/plugins` — owns `WebConfigKeys` (the canonical key set), `WebPlugin` (the
  directive loading, the gates, the `web` fixture), `PluginConfigKeys` (untouched), and the
  installation gate keyed on the web config file presence.
- `goga_tool_pybuggy/commands/init` — owns the onboarding session (`survey_web_config`), the
  payload builder (`build_web_config_data`), and the bootstrap example documenter
  (`document_web_config_examples` and its blocks).
- `goga_tool_pybuggy/web` — consumes the validated activation through `build_pretty_config`;
  the activation keeps the library shape (the `site` slot is filled by the plugin's mapping), so
  no code or contract change is expected here — verify during implementation; only the
  `site.base_url` wording of `.usages/pybuggy-web.md` realigns to the new document key.
- `goga_tool_pybuggy/config` — reads the `pipelines` axis only; unchanged.
- Tests mirror the source tree (`tests/plugins/`, `tests/commands/init/`, `tests/web/`,
  `tests/test_autonomy_integration.py`).

## Notes

Decisions made during grooming (all confirmed by the user):

- One task, no decomposition.
- Hard cut for the old flat layout: no dual read, no auto-migration; clean error + docs example.
- The top-level `base_url` is the tested site's address (the former `site.base_url`, Jinja2
  template semantics preserved); the LLM API endpoint moves to `agent.base_url`.
- prettyplay is untouched; the nested→flat mapping lives in the web plugin.
- The target YAML block above is the canonical layout reference for implementation and tests,
  included verbatim by decision.
