# [ARCHITECTURE_PLAN]

## Topic

**web-config-update** — the grouped `web.yml` layout (`agent` group with the `agent.polling`
subgroup, top-level `base_url`, hard cut of the flat layout).

Plan path: `.goga/history/2026/web-config-update/arch.md` (task: `.goga/history/2026/web-config-update/task.md`).

Modified cells only — no new cells. All changes are CODEMANIFEST contract changes plus
`.usages/` realignments; the prettyplay library, the CLI flags, the `pipelines` semantics, and
the `loader:` machinery are out of scope (task.md).

## Implementation Order

| # | Cell | Modified / created | Reason for the order |
|---|---|---|---|
| 1 | `goga_tool_pybuggy/plugins` | ★ modified | Imports only from unchanged cells (api, plugins/loaders, sandbox, sandbox/engines, sandbox/config, web); owns `WebConfigKeys` — the canonical key set every other artifact consumes. |
| 2 | `goga_tool_pybuggy/commands/init` | ★ modified | Imports `PluginConfigKeys` + `WebConfigKeys` from plugins (cell 1) and `SpecEntry`/`GitEntry` from the unchanged config cell — must land after the key set is restructured. |
| 3 | `goga_tool_pybuggy/web` | △ annotations + usage file | No signature or behavior change; the CODEMANIFEST document-directive wordings and the `.usages/pybuggy-web.md` passages realign — after the contract they describe is final. | |

Task-scope work items that follow the cells (not plan artifacts — no CODEMANIFEST, no `.usages/`
content specified here): the docs pages, the `web/pages.py` directive wordings (the docstrings
and the unset-base PrettyplayError message — the site.base_url directive phrases become the
top-level base_url, so the migration error stays mechanical), the ~10 packaged `SKILL.md`
files, the packaged convention asset realignment detailed below (it is a one-line text change
tracked with the cells), and the ~9 test files. They consume the contract landed by cells 1–3.

## Artifacts

### Cell 1: `goga_tool_pybuggy/plugins` ★ MODIFIED

#### CODEMANIFEST diff (against the current `goga_tool_pybuggy/plugins/CODEMANIFEST`)

**Header**

- `Imports` — unchanged: the six blocks (api; plugins/loaders; sandbox; sandbox/engines;
  sandbox/config; web) stay byte-identical.
- `Usages` — unchanged: conventions, pluginator, jinja2, testcontainers, prettyplay,
  allure-pytest stay byte-identical.
- `Annotations` — sentence-level replacements inside the two web paragraphs of the global
  block; every other paragraph and sentence byte-identical.

Replacement 1 — inside the web-activation paragraph, the fragment

```text
the plugin options of every web.yml
directive (the standard pluginator loading) with the --strict-mode, --interactive, and
--browser-endpoint CLI flags, Allure step reporting, the prettyplay event log formatter, and
```

becomes

```text
the web CLI carriers (--strict-mode, --interactive, and --browser-endpoint — the typed flags
only; every document value flows through the configure-time group read), Allure step
reporting, the prettyplay event log formatter, and
```

The rest of that paragraph (the installation gate on the document presence, the web fixture
and step-cache description, the marker registration) stays byte-identical.

Replacement 2 — the key-set paragraph

```text
The web config key set (the canonical key set of web.yml) and the document validation live in
this cell — the web plugin loads every web.yml directive through its plugin options and validates
the composed values into the activation in its configure step — an invalid document fails the run at
configphase; without the document nothing web-related is registered, and a test requesting the web
fixture gets pytest's standard "fixture 'web' not found".
```

is replaced with

```text
The web config key set (the canonical key set of web.yml — the grouped layout: the top-level
strict and base_url, the nested agent group with its agent.polling subgroup, and the browser
section) and the document validation live in this cell — the web plugin reads the document
groups in its configure step, maps the nested layout into the flat validation payload of the
library model (`prettyplay` — the single caster and validator), and validates the composed
values into the activation — an invalid document fails the run at configphase; without the
document nothing web-related is registered, and a test requesting the web fixture gets
pytest's standard "fixture 'web' not found".
```

**Body**

- `ApiPlugin(...)` — unchanged (byte-identical carry).
- `install(...kwargs: object)` — annotation delta only (signature and `location` unchanged):
  the sentences around Algorithm step 4 now read "…the plugin runs its loader-section
  discovery and reads the document groups in its configure step, mapping the grouped layout
  into the flat validation payload…". Requirements/constraints unchanged (the presence gate
  performs no validation).
- `SandboxPlugin(...)` — unchanged (byte-identical carry).
- `WebPlugin(*, context: dict, loaders: list[BaseLoader] | None = None)` — **full replacement**
  with the block below.
- `WebConfigKeys()` — **full replacement** with the block below.
- `PluginConfigKeys()` — unchanged (byte-identical carry).

**Footer** — `Author: Goga` and `CreatedAt` unchanged; `Description` extended to: "…the
WebPlugin (pybuggy-web — the grouped web.yml layout: the top-level base_url, the agent group
with the polling subgroup, the browser group; relocated from the web cell together with its
config key set and the document validation)…".

#### New Body block — `WebPlugin`

```yaml
"WebPlugin(*, context: dict, loaders: list[BaseLoader] | None = None)":
  location: web_plugin.py
  annotations: |
    The web test kind plugin — validates the web config document at configphase and provides
    the `web` fixture for step-sentence tests.

    The document key set is the fixed `WebConfigKeys` member values — the grouped layout: the
    top-level strict and base_url, the nested agent group with its agent.polling subgroup,
    the nested browser section. The plugin reads the document groups in its configure step
    and maps them into the flat validation payload of the library model (`prettyplay` — the
    single caster and validator); plugin_config_key resolves flat top-level keys only, so no
    document group key declares a pluginator option.

    Only the three CLI carriers keep directive declarations — strict (--strict-mode),
    interactive (--interactive), and browser_endpoint (--browser-endpoint) — and none carries
    a plugin_config_key: every document value flows through the configure-time group read,
    the single document loading path, while the typed flags keep their authority (the mode
    flags force-on; the endpoint injects into the browser group before validation — see
    configure).

    The activation holds the library-shaped validated model: the plugin's mapping fills the
    site slot with the rendered top-level base_url, so the web cell consumes it unchanged.

    `context`: the pluginator context of the host conftest.
    `loaders`: the explicit loader override (None — the plugin's own pages default applies;
    see `discovery`).

    Algorithm:
    1. Store the pluginator wiring and resolve the loader section of the web document for the
       generated-fixture discovery (the `pages` package default when the section is absent).
    2. Leave every document gate to the configure step — the constructor validates nothing.

    Requirements:
    - The plugin is registered only when the web config document exists (the install presence
      gate).

    Constraints:
    - Do not declare a pluginator option or a plugin_config_key for any document group key —
      the configure-time group read is the single loading path.

    Use `pluginator` for the option declarations and the lifecycle hooks.
    Use `prettyplay` for the validation target the configure step maps into.
    Use `conventions` for the code style.
  properties:
    "strict -> bool": |
      Resolved strict mode — the replay-only switch. The document top-level strict key is read
      by the configure-time group read; a typed --strict-mode flag forces true (the CLI
      authority, applied in configure); the default False. Strict runs are replay-only: zero
      LLM calls, a cache miss fails the test. After the activation the option re-stores from
      the validated model plus the typed flag — never the raw routed parse.
    "interactive -> bool": |
      Resolved interactive healing mode. The document agent.interactive key is read by the
      configure-time group read; a typed --interactive flag forces true (the same CLI-authority
      form); the default False. The same validated-activation re-store as strict.
    "browser_endpoint -> str | None": |
      The typed --browser-endpoint CLI value — a remote Playwright endpoint (ws/wss or
      http/https, the CDP family). No plugin-config key and no env source: the document value
      of browser.endpoint flows through the configure-time browser group read, and a typed flag
      overrides it in configure before validation (see configure). None when the flag is not
      typed — the option never carries the document value.
    "activation -> PrettyConfig | None": |
      The validated web config — the library prettyplay model (see `prettyplay`), composed by
      the configure step from the mapped document groups and the typed-flag overrides; None
      before configure ran. The fixture builds the runtime from it.
  methods:
    "configure()": |
      Compose the document into the activation: apply the CLI authority to the mode options
      and the typed endpoint to the browser group, render the top-level base_url once, map
      the nested layout into the flat validation payload, validate it, scrub the library's
      env layer, install the prettyplay event log formatter, and register the
      pybuggy_generation_prompt marker. Runs after the pluginator option loading — the
      document reading and the mapping land here because plugin_config_key resolves flat
      top-level keys only (see `pluginator`).

      Algorithm:
      1. Register the pybuggy_generation_prompt marker with a help line (the pattern of the
         sandbox plugin's pybuggy_services) — before the document gates, at configphase,
         before any collection.
      2. Read the typed CLI flags raw (--strict-mode, --interactive, --browser-endpoint) —
         the mode flags carry authority over the document values: the pluginator chain
         resolves the document before the CLI, so the typed forcing cannot ride the chain
         (see `pluginator` for the config-time CLI sources; the pattern of --base-url).
      3. Gate the document under a parse guard: an unparsable document (the config reader's
         parse error) surfaces as the clean error naming the web config document — the
         pattern of the sandbox plugin; never a raw reader traceback. A non-mapping parse
         fails with the explicit mapping error naming the document. The gates run before any
         group read.
      4. Drop the foreign sections from the document copy — the web autonomy axis
         (pipelines, consumed by the tool's own autonomy resolver, never by the plugin) and
         the fixture-discovery section (loader, consumed at install time by the constructor's
         discovery) — and reject an empty remaining copy with the explicit empty-document
         error (the document must carry at least the surveyed minimum — the agent group with
         provider and the browser group with name).
      5. Enforce the top-level allowlist (the non-nested `WebConfigKeys` member values —
         strict, base_url, agent, browser): any other top-level key fails with the clean
         error naming web.yml and every offending top-level key — the hard cut of the former
         flat layout (an old document's provider, model, site, polling_timeout, … land here
         and are named; no dual read, no rescue).
      6. Walk the nested layout and collect the riding entries: agent keys outside the agent
         member set, agent.polling keys outside its two members, and a non-mapping agent or
         agent.polling section ride into the composed payload under their dotted document
         path (`agent.foo`, `agent.polling.foo`) as payload keys — never a bare name, so no
         nested unknown can collide with a valid flat field name — and the library forbid and
         shape rules name them with their clean errors (the site-group precedent); the browser
         group rides whole as today.
      7. Apply the endpoint authority: when the user typed --browser-endpoint, inject the
         typed value into a copy of the browser group (creating the group when the document
         carries none or a null one) — the typed value applies verbatim, an empty string
         included (it forces the local launch over a document endpoint); the read document
         is never mutated.
      8. Render the top-level base_url template once — the api base_url pattern: a non-empty
         string base_url renders through the internal render_base_url routine of render.py
         (Jinja2; StrictUndefined; the match_re test; whitespace normalized) against the
         full environment plus the CLI options the user actually typed (the shared
         passed_cli_options routine of render.py), on a copy; a plain URL renders to itself,
         an unknown variable raises at configphase, and the rendered value is what the gate
         below judges. A malformed shape (a non-string) skips the render and rides into the
         validation, which rejects it with its clean error.
      9. Map the nested layout into the flat validation payload: strict to strict; the
         rendered top-level base_url to the site.base_url slot; the agent scalars to the
         same-named flat fields (agent.base_url to the flat base_url); agent.polling.timeout
         and agent.polling.delay to polling_timeout and polling_delay; the injected browser
         group to browser; the riding entries of step 6 pass along under their dotted paths.
      10. Validate the composed payload into the activation via
          PrettyConfig.model_validate: the library model with the library validators, so a
          structural or a semantic violation (an off-matrix browser name, an invalid
          endpoint — a typed one included, a non-http site base URL — a rendered one
          included, a riding unknown key) fails with its clean error at configphase (the
          pydantic detail chained).
      11. Re-store the resolved strict and interactive options from the validated activation
          plus the typed flags — never from a raw routed parse.
      12. Scrub the PRETTYPLAY_* environment variables of the process (one INFO log naming
          them) — web.yml is the single configuration source; the library's env layer never
          overrides it.
      13. Install the prettyplay event log formatter via `install_event_log_formatter`.

      Requirements:
      - Runs once at pytest configphase, before any collection and before any fixture
        invocation.
      - An unparsable, non-mapping, or empty document fails at configphase with its explicit
        error naming web.yml — never a raw reader traceback.
      - An unknown top-level key fails at configphase with the clean error naming web.yml
        and every offending top-level key — the hard cut; an old flat-layout document names
        its flat keys so the manual fix is mechanical.
      - A typed --browser-endpoint passes the same activation gate: an invalid endpoint
        fails at configphase with the document error, never at a browser start.
      - The top-level base_url renders exactly once at configphase against the environment
        plus the typed CLI options — the api base_url pattern; an unknown template variable
        raises there, and the rendered value (never the raw template) reaches the
        activation.
      - The endpoint injection, the base_url render, the foreign-section drop, and the
        unknown-key collection work on copies — the document object the reader supplied is
        never mutated.
      - The env scrub is permanent for the run and race-free — configphase is
        single-threaded.
      - The formatter is installed unconditionally with the plugin active — it is not
        allure-gated.
      - The marker is registered with a help line whenever the plugin is active.

      Constraints:
      - Do not resolve any grouped document key through a pluginator option —
        plugin_config_key is flat-only; the configure-time group read is the single document
        loading path.
      - Do not map an old flat top-level key into the payload — top-level unknowns are
        rejected, never rescued (no dual read).
      - Do not cast any document value before the library validation — PrettyConfig stays
        the single caster and validator.
      - Do not interpret the foreign pipelines section — the tool's own resolver owns it.

      Use `pluginator` for the configure lifecycle and the config-time CLI sources.
      Use `prettyplay` for the env layer the scrub neutralizes and the validators of the
      gate.
    "web(request: pytest.FixtureRequest) -> web: Iterator[PrettyPlay]": |
      [DIFF INSTRUCTION — the current annotation is carried byte-identical, with exactly one
      sentence reworded: the sentence "No base_url templating of sentences and no sandbox
      binding — a site page opens through its page object (the web cell's BasePage composes
      the URL from site.base_url); a full URL in a step sentence only for an external page or
      a query-parameter address." becomes "No base_url templating of sentences and no sandbox
      binding — a site page opens through its page object (the web cell's BasePage composes
      the URL from the runtime site base — the activation's site slot); a full URL in a step
      sentence only for an external page or a query-parameter address." Every other sentence
      of the current annotation is unchanged.]
```

#### New Body block — `WebConfigKeys`

```yaml
"WebConfigKeys()":
  location: web_plugin.py
  annotations: |
    The fixed value set of the web config document keys — the grouped layout, with full key
    paths as the member values. The declaration order is the contract order: the documenter
    walks the nested-zone members in it (the agent scalars, the `agent.polling` subgroup, the
    browser group) for the commented example records, and the payload builder emits the
    surveyed minimum in it. The absent top-level `base_url` stays undocumented — the docs
    carry the full new-layout example.

    Members by zone: FILENAME (the document file name under the fixed platform tool-config
    path); the top-level allowlist STRICT, BASE_URL (the tested-site address — the former
    site.base_url), AGENT, BROWSER; the agent group scalars (AGENT_PROVIDER through
    AGENT_CACHE_ROOT); the polling subgroup AGENT_POLLING with AGENT_POLLING_TIMEOUT and
    AGENT_POLLING_DELAY.

    The browser nested keys (name, screen, endpoint, …) are deliberately not members: the
    browser group rides whole into the library validation, which owns its nested key set
    (`prettyplay`).

    Requirements:
    - Every member value is the full key path of the grouped layout (agent.polling.timeout —
      not timeout).
    - The top-level members double as the top-level allowlist the configure step enforces
      (the hard cut of the former flat layout).

    Constraints:
    - Fixed enumeration — no computed values.
    - Do not add the browser nested keys as members.

    Use `conventions` for the enum style.
    Use `prettyplay` for the flat model the key paths map onto.
  properties:
    "FILENAME -> str": |
      web.yml — the web config document file name (under the fixed platform tool-config path
      of pybuggy).
    "STRICT -> str": |
      strict — the top-level replay-only default key.
    "BASE_URL -> str": |
      base_url — the top-level tested-site address key (the former site.base_url; a Jinja2
      template rendered once at configphase; consumed through the runtime by the web cell's
      BasePage).
    "AGENT -> str": |
      agent — the nested agent group key (the LLM directives); complex member (the surveyed
      minimum active, the absent keys documented as commented records inside the group).
    "AGENT_PROVIDER -> str": |
      agent.provider — the LLM provider key.
    "AGENT_BASE_URL -> str": |
      agent.base_url — the optional LLM API proxy endpoint key.
    "AGENT_MODEL -> str": |
      agent.model — the shared model override key.
    "AGENT_GENERATION_MODEL -> str": |
      agent.generation_model — the step-code generation model key.
    "AGENT_CLASSIFICATION_MODEL -> str": |
      agent.classification_model — the step classification model key.
    "AGENT_GENERATION_PROMPT -> str": |
      agent.generation_prompt — the extra generation instructions key.
    "AGENT_CLASSIFICATION_PROMPT -> str": |
      agent.classification_prompt — the extra classification instructions key.
    "AGENT_INTERACTIVE -> str": |
      agent.interactive — the interactive healing default key.
    "AGENT_GENERATION_ATTEMPTS -> str": |
      agent.generation_attempts — the blind generation attempts key.
    "AGENT_HEALING_ATTEMPTS -> str": |
      agent.healing_attempts — the healing attempts key.
    "AGENT_LLM_REQUEST_ATTEMPTS -> str": |
      agent.llm_request_attempts — the retries of a failed LLM request key.
    "AGENT_REQUEST_MAX_TOKENS -> str": |
      agent.request_max_tokens — the anthropic completion cap key.
    "AGENT_SEND_SCREENSHOTS -> str": |
      agent.send_screenshots — the attach-screenshots-to-LLM-requests key.
    "AGENT_SEND_STRUCTURE -> str": |
      agent.send_structure — the attach-the-structural-element-registry-to-LLM-requests key.
    "AGENT_GENERATION_APPROVE -> str": |
      agent.generation_approve — the confirm-generated-code-before-caching key.
    "AGENT_PROBE_TIMEOUT -> str": |
      agent.probe_timeout — the locator probe timeout key.
    "AGENT_CACHE_ROOT -> str": |
      agent.cache_root — the step cache root key.
    "AGENT_POLLING -> str": |
      agent.polling — the nested polling subgroup key; complex member (documented as a
      commented block inside the agent group, never surveyed).
    "AGENT_POLLING_TIMEOUT -> str": |
      agent.polling.timeout — the assertion polling timeout key (maps to the flat
      polling_timeout).
    "AGENT_POLLING_DELAY -> str": |
      agent.polling.delay — the delay between polling attempts key (maps to the flat
      polling_delay).
    "BROWSER -> str": |
      browser — the nested browser section key; complex member (the surveyed minimum active,
      the absent nested keys documented inside the group).
```

#### `.usages` files

**File:** `goga_tool_pybuggy/plugins/.usages/enable.md` — the closing of the "## Web
activation" section is replaced. The paragraph up to "…is committed to the repository." keeps
its current text with one key-path fix (`cache_root` → `agent.cache_root`); the final
sentences are replaced with:

```md
The web config is a grouped layout: the top-level `strict` and `base_url` (the tested site's
address), the `agent` group holding every LLM directive (the `agent.polling` subgroup for the
assertion polling pair), and the `browser` section. The tested site's base URL is the
top-level `base_url` of the web config — a Jinja2 template rendered once at pytest
configuration against the environment plus the typed CLI options (the api `base_url` pattern;
the rendered value is what the http/https validation judges), carried by the runtime and
consumed by the page objects of the web cell (`BasePage`).

The former flat layout is gone: an old flat document fails at pytest configuration with a
clean error naming `web.yml` and the offending top-level keys — move the LLM keys under
`agent`, the site address to the top-level `base_url` (no migration writer; the docs carry
the full new-layout example).
```

**File:** `goga_tool_pybuggy/plugins/.usages/configuration.md` — unchanged.

---

### Cell 2: `goga_tool_pybuggy/commands/init` ★ MODIFIED

#### CODEMANIFEST diff (against the current `goga_tool_pybuggy/commands/init/CODEMANIFEST`)

**Header** — `Imports`, `Usages`, and the global `Annotations` stay byte-identical (the web
wording lives at the routine level).

**Body** — the session model and every routine not listed below stay byte-identical.

`survey_web_config() -> answers: dict` — annotation delta only (signature and `location`
unchanged):

```text
The web-branch bullet for site_base_url now reads: the tested site's base URL (a Jinja2
template; the answer writes the top-level `base_url` key of web.yml, rendered once at
configphase by the plugin). The provider question text and the rest of the branch are
unchanged.

"What is not asked" adds: the nested keys the user skips are never surveyed — they land as
commented example records inside the `agent` group (the `agent.polling` block included).

"The contribution" now reads: the surveyed minimum in the nested layout — strict false (an
active default, not surveyed), base_url (top level, when answered non-empty), agent {provider,
generation_model, classification_model, interactive false (an active default, not surveyed)},
browser {name, headless}.
```

`run_bootstrap(...)` — annotation delta only: step 3b and its requirement now state that the
documenter writes the commented example records for every absent key **in the nested layout**
— agent records at the group's indentation, the `agent.polling` block inside `agent`, browser
records as today, no `site` block.

`build_web_config_data(answers: dict[str, object], autonomous: bool | None = None) -> data: dict[str, object]` —
**full replacement** with the block below.

`document_web_config_examples(document: CommentedMap, data: dict[str, object]) -> document: CommentedMap` —
**full replacement** with the block below.

**Footer** — unchanged.

#### New Body block — `build_web_config_data`

```yaml
"build_web_config_data(answers: dict[str, object], autonomous: bool | None = None) -> data: dict[str, object]":
  location: session.py
  annotations: |
    Build the nested web config payload from the survey answers — the surveyed minimum in the
    grouped layout.

    `answers`: the survey answer dict (see `goga-onboarding-questions`).
    `autonomous`: the web autonomy answer of the `survey_autonomy` web axis; absent, None, or
    false writes no pipelines entry.
    `data`: the serializable payload of .goga/tools/pybuggy/web.yml — the engine serializes
    and writes the file.

    Algorithm:
    1. Start from strict false (an active written default — never surveyed).
    2. When the site_base_url answer is a non-empty string, emit the top-level base_url with
       it (the tested site's address — a Jinja2 template the plugin renders once at
       configphase).
    3. Emit the agent group with the three surveyed members — provider, generation_model,
       classification_model — plus interactive false (the active written default).
    4. Emit the browser group with name and headless (the surveyed browser name and the
       headless default).
    5. Read `autonomous`; a true answer appends the pipelines entry of the web.automate axis
       with autonomous true — last key of the payload; an absent, None, or false answer adds
       no entry.
    6. Return the payload in the fixed key order: strict, base_url, agent, browser,
       pipelines.

    Requirements:
    - base_url appears only when answered non-empty; the key order is fixed (strict,
      base_url, agent, browser, pipelines last).
    - The agent group is always present with its three surveyed members plus the interactive
      false default; the browser group with name and headless.
    - The payload matches the canonical layout reference of the task (the top-level base_url,
      no site group).

    Constraints:
    - Do not emit commented example records — the documenter owns them.
    - Do not cast any answer — the values pass to the document verbatim.

    Use `conventions` for the code style.
    Use `click` for the survey prompt types.
    Use `prettyplay` for the document model the payload feeds after validation.
    Use `goga-onboarding-generator` for the buffered tool config serialization the payload feeds.
```

#### New Body block — `document_web_config_examples`

```yaml
"document_web_config_examples(document: CommentedMap, data: dict[str, object]) -> document: CommentedMap":
  location: bootstrap.py
  annotations: |
    Document every absent web config key as a commented example record — in the nested
    layout.

    `document`: the round-tripped web config document (see `ruamel-yaml`).
    `data`: the surveyed minimum payload (build_web_config_data).
    `document`: the same document with the commented example records added.

    Algorithm:
    1. Probe the agent group's emitted indentation column (the _document_browser_defaults
       technique — measure the column of an existing agent record).
    2. Walk the agent scalar keys in the `WebConfigKeys` declaration order; for every key
       absent from the active agent group, add a commented example record at the probed group
       indentation, carrying the default re-mapped from the flat library model (`prettyplay`
       PrettyConfig.model_fields).
    3. Append the agent.polling block last inside the agent group as a commented record pair
       (timeout, delay — the defaults re-mapped from the flat polling_timeout and
       polling_delay) when the subgroup is absent.
    4. Walk the browser section as today — commented records inside the existing browser
       group; no site block.
    5. Keep every active entry, user comment, and key order untouched (the round-trip
       contract).

    Requirements:
    - Idempotent — a repeated run adds nothing (marker detection on the commented record
      text).
    - Never touches active entries; preserves comments and key order.

    Constraints:
    - Do not cast values — the record texts carry the flat model's defaults verbatim.
    - Do not create absent sections beyond the group markers the survey wrote.

    Use `ruamel-yaml` for the round-trip edits.
    Use `prettyplay` for the flat defaults the records re-map.
    Use `goga-scaffold` for the file the documenter writes into.
    Use `conventions` for the code style.
```

#### `.usages` files

**File:** `goga_tool_pybuggy/commands/init/.usages/config-build.md` — passage replacements:

- The web branch bullets: `site_base_url` described as writing the **top-level `base_url`**
  (the tested site's address, a Jinja2 template rendered once at configphase); the provider /
  generation_model / classification_model bullets now name the `agent.*` paths.
- "What is not asked": the nested keys the user skips are never surveyed — they land as
  commented example records inside the `agent` group (the `agent.polling` block included).
- "The contribution": the surveyed minimum in the nested layout, in the fixed key order —
  strict, base_url (top level, when non-empty), agent {provider, generation_model,
  classification_model, interactive}, browser {name, headless}, pipelines last.

**File:** `goga_tool_pybuggy/commands/init/.usages/init.md` — passage replacements:

- The web branch description: the `site_base_url` answer writes the top-level `base_url`; the
  written minimum is the nested layout (agent group, browser group, no site group).
- The bootstrap artifact table row for `web.yml`: commented records for every absent key in
  the nested layout — agent records at the group's indentation, the `agent.polling` block
  inside `agent`, browser records as today, no `site` block.

---

### Cell 3: `goga_tool_pybuggy/web` △ directive-wording realignment (CODEMANIFEST + `.usages`)

#### CODEMANIFEST diff (against the current `goga_tool_pybuggy/web/CODEMANIFEST`)

Annotation deltas only — no signature, property, method, or `location` change; the runtime
attribute `site_base_url` and the library `PrettyConfig` site slot stay exactly as they are
(they are the library surface, not document keys). Only the document-directive wordings
realign:

- Global Annotations (the addressing paragraph): "the URL is composed from the site.base_url
  directive of web.yml (the site group of the library PrettyConfig)" becomes "the URL is
  composed from the top-level base_url of the web config (mapped into the site slot of the
  activation)".
- The BasePage activation/step annotation: "an unset base URL raises the loud actionable
  PrettyplayError naming the site.base_url directive of web.yml" becomes "… naming the
  top-level base_url key of web.yml".
- Requirements: "A missing site.base_url fails loudly at first use" becomes "A missing
  top-level base_url fails loudly at first use".
- Footer Description: "a path over the site.base_url directive" becomes "a path over the
  top-level base_url of the web config".

#### `.usages` files

**File:** `goga_tool_pybuggy/web/.usages/pybuggy-web.md` — the directive wording realigns:
every "the tested site's base URL is the `site.base_url` directive of the web config" wording
becomes "the tested site's base URL is the **top-level `base_url`** of the web config". The
render-once sentences and the page-object consumption sentences are unchanged. Two further
passages carry stale flat directive names and realign the same way: the step-parameters
sentence "re-executes after `polling_delay` while time remains inside `polling_timeout`
(web.yml)" names `agent.polling.delay` / `agent.polling.timeout`; the cache-root sentence "the
explicit `cache_root` directive" names `agent.cache_root`. The runtime attribute
`site_base_url` (`page.web.site_base_url`, `self.web.site_base_url`) is a library API name and
stays.

---

### Packaged convention asset (tracked with the cells; a one-line text change)

**File:** `goga_tool_pybuggy/assets/conventions.md` — the `site.base_url` (`web.yml`)
reference becomes `base_url` (`web.yml`, top level).

## Dependency Map

```
                        .goga/usages/{conventions,cooks/*}          (project practices — read only)
                                     │
        ┌────────────────────────────┼─────────────────────────────┐
        │                            │                             │
  goga_tool_pybuggy/config      goga_tool_pybuggy/plugins     goga_tool_pybuggy/web
  (SpecEntry, GitEntry;          (WebConfigKeys ★, WebPlugin ★, (PrettyPlay runtime;
   autonomy — unchanged)          install △, ApiPlugin,           BasePage consumes the
                                 SandboxPlugin,                   activation's site slot —
                                 PluginConfigKeys)                wording △: annotations
                                                                  + .usages)
        │                            │ ▲                             │
        │  (SpecEntry, GitEntry;     │ │ (PluginConfigKeys,          │
        │   configuration, autonomy  │ │  WebConfigKeys;              │
        │   usages)                  │ │  pybuggy-web usage)          │
        ▼                            ▼ │                             ▼
  goga_tool_pybuggy/commands/init ────┘◄──── pybuggy-web.md (cross-cell usage △)
  (survey_web_config △, build_web_config_data ★,
   document_web_config_examples ★, run_bootstrap △)

  ★ fully rewritten   △ annotation/wording delta
  No cycles: config → commands/init; plugins → commands/init (leaves → root).
```

## Verification Checklist

Per artifact, after implementation:

- **plugins CODEMANIFEST** — the DSL parses (`goga schema` still resolves the cell; `goga lint`
  clean); every backtick reference resolves in-file or to a connected usage; no
  `plugin_config_key` remains on any web directive option; the removed 20 directive-option
  properties (the 22 directive options minus the kept strict and interactive carriers), the
  `site`/`browser` group options, and the SITE member leave no dangling references.
- **plugins enable.md** — the Web-activation closing names the top-level `base_url`, the
  `agent` group, and the hard cut; no `site.base_url` residue.
- **commands/init CODEMANIFEST** — the DSL parses; the documenter and payload-builder
  annotations reference `WebConfigKeys` as the single key-set source; no `site`-block wording
  remains.
- **commands/init config-build.md / init.md** — the passages describe the nested minimum and
  the commented-record layout; no flat-key residue.
- **web CODEMANIFEST + pybuggy-web.md + assets/conventions.md** — the four directive wordings
  and the passage realignments applied; `grep -r "site.base_url"` over `goga_tool_pybuggy/`
  returns nothing, and the usage/docs/skills surfaces carry no stale flat directive names
  (`polling_timeout`, `polling_delay`, `cache_root`, `provider` as document keys — the flat
  field names inside the plugins CODEMANIFEST nested→flat mapping are legitimate).
- **Acceptance run (task criteria)** — `pytest tests/ -x` passes in a virtualenv (the
  realigned suite: the new-layout document validates and drives the run; the old flat document
  fails the hard-cut gate with the clean naming error; unknown keys at every level fail at
  configphase; init writes and documents the nested minimum idempotently);
  `ruff check goga_tool_pybuggy/` is clean.
