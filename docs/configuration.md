# Configuration

pybuggy reads a single YAML file — `.goga/tools/pybuggy/api.yml` — from a **fixed
path** relative to the project root. There is no `--config` option; every command loads
the config itself. (The sandbox capability reads a separate, fixed-path document —
`.goga/tools/pybuggy/sandbox.yml` under the pybuggy tools home — described in
[the sandbox document](sandbox/configuration.md); it is not part of this file. The sandbox service entries carry
their own vocabulary — `kind`, `image`, `probe`, kafka `topics`, the optional,
postgresql-only `migrations` block, and the redis `password`/`db` pair — covered there,
not here. The web test kind likewise reads its own fixed-path document —
`.goga/tools/pybuggy/web.yml`, described in [the web document](web/configuration.md) —
and it is not part of this file either.)

The file carries four concerns: the **plugin options** (feed the `api` fixture), the
**`specs`** section (what the CLI commands operate on), the optional **`loader`**
section (generated-fixture discovery), and the optional **`pipelines`** section
(autonomous-run switches).

## Plugin options

| Option                | Type           | Env (default)    | CLI flag               | Default  |
|-----------------------|----------------|------------------|------------------------|----------|
| `base_url`            | `str`          | `BASE_URL`       | `--base-url`           | required |
| `headers`             | `dict[str, str]` | —              | —                      | `{}`     |
| `timeout`             | `float`        | `API_TIMEOUT`    | `--api-timeout`        | `None`   |
| `retries`             | `int`          | —                | `--retries`            | `0`      |
| `assert_timeout`      | `int`          | —                | `--api-assert-timeout` | `None`   |
| `assert_delay`        | `float`        | —                | `--api-assert-delay`   | `None`   |
| `assert_field_class`  | `str`          | —                | —                      | `None`   |
| `assert_response_class` | `str`        | —                | —                      | `None`   |

### Resolution priority

Each option resolves by the first non-empty source:

1. the plugin config key (this file)
2. the environment variable
3. the CLI flag
4. the default (or required/None)

So the config file overrides env, env overrides the CLI flag, the flag overrides the
default. **`base_url` is the exception** — when you actually type `--base-url`, its value
wins over the config file and `BASE_URL`. The flag governs the tests that do not bind
their api to the sandbox; a test that binds (`endpoint.bind(sandbox)`) takes the sandbox
address and ignores it.

The api plugin activates only when this file exists — a project without it (a web-only
or sandbox-only project) registers no api plugin and needs no `base_url` at all. When
the plugin is active and `base_url` resolves from no source, the run fails at
`pytest_configure` (the required-option error).

### `base_url` as a Jinja2 template

`base_url` is rendered **once**, eagerly, at `pytest_configure` against
`os.environ` + the CLI options you actually passed:

```yaml
base_url: "https://{{ env }}.svc.example/api/{{ api_version }}"
```

```bash
pytest --env=dev --api-version=1.2   # -> https://dev.svc.example/api/1.2
```

Placeholders fed from the CLI (e.g. `{{ env }}`) require registering the options in
`conftest.py` (pytest rejects unregistered flags):

```python
def pytest_addoption(parser):
    parser.addoption("--env", action="store", default=None)
```

Behavior:

- An unknown variable **raises** (`StrictUndefined`) — URLs are never silently truncated.
- Every whitespace run in the rendered URL is removed — multi-line YAML scalars (`>`/`|`)
  render to one clean URL.
- Internal pytest/plugin options do not enter the template — only the flags you typed.
- Conditional assembly works via the registered `match_re` test (regex anchored at the
  start):

  ```yaml
  base_url: "http://x/api/v1{% if service_version is match_re('^feature-.*$') %}-{{ service_version }}{% endif %}"
  ```

### Assert polling

`assert_timeout`/`assert_delay` are the **baseline** for matchcrest assertion polling:
when `assert_timeout` is set, each assertion retries — re-fetching the response by
replaying the request — until it passes or the timeout elapses. `None` (default) runs
each assertion once. Per-check `timeout`/`delay` kwargs override the baseline for a
single call (see [Assertions — polling](matchers/asserts.md#polling)).

### Pluggable assert classes

`assert_field_class` / `assert_response_class` are dotted `module:Class` paths selecting
custom `AssertField`/`Expect` subclasses (they must subclass the built-ins):

```yaml
assert_field_class: my_pkg.asserts:CustomAssertField
assert_response_class: my_pkg.asserts:CustomExpect
```

## The `specs` section

Each entry describes one specification:

```yaml
specs:
  shop:
    type: openapi                                     # swagger | openapi (declarative)
    location: .specs/openapi/shop/shop-openapi.yaml   # project-root-relative (required)
    git:                                              # optional; absent → local spec
      url: https://git.example.com/specs/shop.git     # clone URL, no embedded tokens
      location: openapi/shop-openapi.yaml             # path inside the repository
      ref: main                                      # optional; None → default branch
```

- The dict key (`shop`) is the spec name used by output and the `--spec` filters. The key is
  free-form: the commands that write or read artifacts derive a Python-identifier directory
  segment from it (`some-spec` → `some_spec` — see [generate](cli/generate.md#artifact-tree)).
- `type` is declarative — parsing auto-detects the actual version.
- A spec without `git` is local-only: `pull` skips it, the other commands read
  `location` directly.
- `git.ref` is the default ref for cloning; `--ref` overrides it (priority:
  `--ref` > `git.ref` > default branch — see [pull](cli/pull.md)).

## The `pipelines` section

Optional per-pipeline autonomy switches, keyed by pipeline name. The axis lives in the
kind's own document: the api lines (`api.automate`, `api.patch`) in this file, the web
line (`web.automate`) in [`web.yml`](web/configuration.md):

```yaml
# .goga/tools/pybuggy/api.yml          # .goga/tools/pybuggy/web.yml
pipelines:                             pipelines:
  api.automate:                          web.automate:
    autonomous: true                       autonomous: true
```

- The dict key (`api.automate`) names the pipeline; each entry carries exactly one
  boolean member, `autonomous`. An entry with any other member is a **hard error** —
  a mistyped key fails the run instead of silently disabling autonomy.
- An absent file, an absent `pipelines` section, an absent name, and
  `autonomous: false` all mean **disabled** (the default interactive run).
- Entries for pipeline names the tool does not implement are ignored.
- The files never substitute for each other: a `web.automate` entry is read from
  `web.yml` only, an `api.*` entry from `api.yml` only.
- `autonomous: true` makes a running `api.automate`, `api.patch`, or `web.automate`
  pipeline run unattended — see
  [Automate — Autonomous runs](pipelines/api-automate.md#autonomous-runs),
  [Patch — Autonomous runs](pipelines/api-patch.md#autonomous-runs), and
  [web.automate — Autonomous runs](pipelines/web-automate.md#autonomous-runs).

## The `loader` section

Overrides the generated-fixture discovery of the plugin (default: the `api/` package,
missing tree tolerated):

```yaml
loader:
  packages:
    - name: api        # walk the api/ package tree (dots map to path separators)
      required: false  # tolerate a missing tree
  modules:
    - my_plugin.conftest
```

Details: [Plugin — loaders](plugins/loaders.md).

## Loading

The file is read as YAML and validated into a typed model; an invalid configuration
raises a validation error. Scalar plugin keys that `Config` does not know are ignored
(`extra=ignore`), and the `pipelines` section is likewise ignored by the plugin model —
the same file safely serves the CLI, the plugin, and autonomy.
