# Web

The **web test kind** is pybuggy's browser UI testing: each test writes its scenario as
plain step sentences, an LLM turns every sentence into Playwright code **once**, the
generated code is cached next to the test, and every later run replays it from the cache
with **zero LLM calls**. When a `web.yml` document is present, the built-in `web` pytest
fixture becomes available. Without the document nothing web-related is registered — a
test requesting the fixture fails with pytest's standard `fixture 'web' not found`.

The web kind's documentation has three pages: this one — activation, writing tests, run
modes, and the step cache; [Steps](steps.md) — the step parameters, captured variables,
dynamic references, groups, the raw-Playwright escape hatch, and the failure verdicts; and the
[web document](configuration.md) — `.goga/tools/pybuggy/web.yml`, the fixed-path settings
file written by `goga tool pybuggy init` (test kind `web` or `both`).

## Activation

The web plugin activates by file presence: `.goga/tools/pybuggy/web.yml`, resolved from
the current working directory. The same `plugins.install()` call that wires the pybuggy
plugins also enables the web plugin:

```python
# conftest.py
from goga_tool_pybuggy import plugins

plugins.install()
```

With the document present the `web` fixture exists; a structurally invalid document fails
the run during pytest configuration, before any collection or browser start (a value that
violates the runtime's semantics — an unknown browser name, a non-positive attempt count —
surfaces when the test builds its runtime). The document carries the LLM provider and
models for the one-time generation; **LLM API keys live only in the environment or
`.env`** — the document never contains keys.

One environment requirement applies to every web run:

- Browser binaries: run `playwright install --with-deps <browser>` locally (the
  `pybuggy init` bootstrap writes the matching browser install as a trailing root
  section in the project Dockerfile for image runs).

Nothing api-related is required: the api plugin activates only when `api.yml` exists,
and a **web-only** project writes no `api.yml` — its runs need no api `base_url` at all.
(A `both`-kind project activates the api plugin through its `api.yml`.)

`web.yml` is the web run's single configuration source (the single CLI exception: the typed
`--browser-endpoint` flag overrides `browser.endpoint` for the run): the runtime adopts the config
built from it verbatim, and every `PRETTYPLAY_*` environment variable is removed at pytest
configuration — so neither the library's env layer nor its pyproject section ever applies,
and no `pyproject.toml` is required. A key left empty or omitted keeps the prettyplay
default (see [Web — Configuration](configuration.md)).

## Writing a web test

```python
# test_home.py — page_home is the page object of the site root
# (scaffolded by `goga tool pybuggy page generate / home`, see Tested-site pages below)
def test_duckduckgo_search(page_home):
    with page_home() as page:
        page.step('Find results for "UI testing automation"')
        page.expect('The results page contains the text "test"')
```

- `page.step(sentence)` / `web.step(sentence)` — an **action step**: generated once, then
  replayed from the cache.
- `page.expect(sentence)` / `web.expect(sentence)` — an **assertion step**: polled until it
  holds or the polling budget ends.
- Both take the keyword-only `tries` / `delay` / `vars` parameters — repeats, a pre-step
  pause, and call-local inputs of any type (see [Step parameters](steps.md#step-parameters)).
- `page.group(prompt)` / `web.group(prompt)` — the block for the steps of one work context:
  group as much as possible, checks included; the group renders as one Allure group (see
  [Groups](steps.md#groups)).
- `web.run_on_page(action)` — the escape hatch: run a callable receiving the raw
  Playwright `Page` when a step sentence cannot express the interaction (see
  [Raw Playwright](steps.md#raw-playwright-escape-hatch-run_on_page)).
- The page surface is the `web` runtime's surface proxied onto the page object (below); a test
  takes a **page fixture** (`page_<name>`), never the bare `web`, whenever it touches a page of
  the tested site.
- Addressing: a page of the tested site — the site root included — opens only through its page
  object's activation call (`with page_<name>() as page:`); the URL is composed from the
  top-level [`base_url`](configuration.md#keys) key of `web.yml` and is **never typed into a
  sentence**. A sentence carrying the tested site's own address is an authoring error: it
  hardcodes one environment and survives a `base_url` switch as a stale literal. A full URL in a
  step sentence is for an **external page** (an origin other than the rendered `base_url`) only —
  an ordinary `page.step` of a page fixture the test already holds; the query parameters of the
  tested site are passed at the activation call — `params=` (below) — never typed into a
  sentence. There is no sandbox binding in the web kind.
- One action per sentence; name the target and the action in plain language.
- **Transient elements verify inside their triggering sentence** — a toast that appears on
  an action and auto-disappears is checked in the very sentence that triggers it: each
  sentence's code is generated immediately before it runs, so a separate expectation
  starts generating only after the trigger already ran (see
  [Transient elements](steps.md#transient-elements)).
- Capture values from a page into variables addressed by name in later sentences —
  `{% var <name> %}` captures, a later sentence reads it as `{{ <name> }}` or
  `{% dynamic <name> %}` (see [Capture vars](steps.md#capture-vars-from-a-page)).
- A value that changes between runs can stay out of the sentence — `{% dynamic <name> %}` and
  `{% dynamic vars.<name> %}` resolve at execution and keep one cache entry for every value
  (see [Dynamic references](steps.md#dynamic-references-values-that-resolve-at-execution)).
- Everything captured — and every step sentence — reaches the LLM provider prompt and the
  repository: **never put secrets in step sentences** (no passwords, tokens, keys,
  personal data).

## Tested-site pages (`BasePage`)

When the suite addresses one site, set its base URL once — the top-level `base_url` key of
[the web document](configuration.md#keys) (a Jinja2 template rendered at pytest
configuration) — and model pages as classes: a page object **inherits `BasePage`**, carries
its address at construction (never in the class), and encapsulates the page's logic as
methods — the web counterpart of the api kind's `Endpoint`, but with behavior.

```python
# pages/login_page.py — inheritance + encapsulated logic
import pytest

from goga_tool_pybuggy.web import BasePage


class LoginPage(BasePage):
    def dismiss_cookie_banner(self) -> None:
        """Dismiss the cookie banner that covers the form on every visit."""
        with self.group("Dismiss the cookie banner") as g:
            g.step("Close the cookie banner")
            g.expect("The cookie banner is gone")


@pytest.fixture(scope="function")
def page_login(web) -> LoginPage:
    return LoginPage(web, "/login")  # the address lives here — never in the class
```

```python
# test_login.py — the page fixture replaces the web fixture
def test_login_form(page_login):
    with page_login() as page:
        page.dismiss_cookie_banner()
        page.expect("The login form is visible")
```

A method may take arguments — the data is passed by the test and enters the method's sentences
as a step input:

```python
class CatalogPage(BasePage):
    def search(self, query: str) -> None:
        """Search the catalog for a query — the same cache entries for every query."""
        with self.group("Search the catalog") as g:
            g.step('Fill the "Search" field with {% dynamic vars.query %}', vars={"query": query})
            g.step('Click the "Find" button')


def test_catalog_search(page_catalog):
    with page_catalog() as page:
        page.search("laptop")
```

A page with a route parameter and/or a query string takes a **templated path** — the path
carries its route parameters as `:name` tokens, the query is not declared at all; the fixture
binds the path once, the activation supplies the values:

```python
# pages/catalog/search_page.py — a templated path: :shard is filled at the activation
import pytest

from goga_tool_pybuggy.web import BasePage


class SearchPage(BasePage):
    pass  # no logic of its own — opened and checked from the test


@pytest.fixture(scope="function")
def page_search(web) -> SearchPage:
    return SearchPage(web, "/catalog/:shard/search.aspx")  # the tokens, verbatim; no query declared
```

```python
def test_catalog_search(page_search):
    # the activation opens /catalog/0/search.aspx?search=%D0%BD%D0%BE%D1%83%D1%82%D0%B1%D1%83%D0%BA
    with page_search(params={":shard": 0, "search": "ноутбук"}) as page:
        page.expect('The results list shows the "Add to cart" button')
```

- A page object is a **`BasePage` subclass** carrying behavior only — the **address never
  lives in the class**: it arrives as the required constructor argument, the per-page fixture
  binding it (`LoginPage(web, "/login")`).
- **The page performs its characteristic action on call** — `page_login()` opens the page (one
  action step carrying the full URL, composed from the top-level `base_url` of `web.yml`) and
  returns the page, the
  pattern of the api kind's `Endpoint`; `with page_login() as page:` scopes the work on the
  opened page under a short local name — the exit closes nothing (the `web` fixture owns the
  runtime lifecycle) and never suppresses.
- **Activation first, method calls second.** The test's fixture parameter is the page object
  itself, and the activation is what opens the page: the activation call (`page_login()`,
  normally as `with page_login() as page:`) precedes every `page.<method>()`. A method call
  never navigates — the runtime holds one page per test, so without the activation the
  method's sentences execute on whatever page is currently open (and before any step there is
  no page at all): navigation belongs to the activation and to navigation sentences, never to
  a scenario method.
- **The step surface is proxied onto the page** — `page.step` / `page.expect` / `page.group`
  without the `.web` hop; the runtime stays public for everything else
  (`page.web.run_on_page`). step/expect/group are reserved names, never redefined by a
  subclass. The page adds no template handling of its own: the sentence and its inputs reach
  the runtime verbatim.
- **Encapsulate the page's logic as methods**: closing a cookie banner, a form flow, adding to
  cart — a repeated scenario becomes a method running its steps through the same proxied
  surface. The test reads as domain actions; the sentences live next to the page they belong
  to, one fixture per page.
- **Method sentences are the page's shared vocabulary**: a step executed from a named method
  of the page class (the activation call included) addresses the page's **shared cache** —
  one cached entry per sentence per method for every test calling that method (the first test
  generates it, every other test replays it with no LLM call; the same sentence of two methods
  of one page is two entries). A step called inline from a test
  (`page.step(...)` in the test body) stays the test's own per-test entry. The boundary is
  automatic — no path is ever passed by hand — so make it a deliberate choice: a method is a
  reusable sentence, an inline step is private. Word method sentences against the live DOM
  (position, role, visible text), never against the data of the moment that generated them,
  unless that data is guaranteed in every state the method runs from (see
  [Step cache](#step-cache)).
- **A method may take arguments.** The data a method works with is passed by the calling test
  and enters the method's sentences as a step input (`vars=`) — the same two forms as anywhere
  else: `{% dynamic vars.query %}` keeps the sentence and its cache entry the same for every
  value, `{{ vars.query }}` gives each value its own entry in the shared cache (fine for a
  small, stable set of values). Capture markers work inside a method too — it reads and saves
  the vars of the calling test: `{% var <name> %}` in a method sentence saves into the calling
  test's memory, `{% dynamic <name> %}` / `{{ <name> }}` read it. Pass to each sentence only the
  inputs it references, and pass the data of the moment as arguments instead of writing it into
  the sentences.
- **A path may carry route parameters as `:name` tokens** — `"/catalog/:shard/search.aspx"`:
  a colon plus a Python identifier, the token syntax of the api kind's
  `Endpoint(api, "/catalog/:id/detail", "GET")`; a page whose path carries a token is a
  **templated page**. A colon not followed by an identifier is an authoring error,
  `PrettyplayError` at construction.
- **Activate a templated page with `params=`** — one flat mapping, the mirror of the api kind's
  `endpoint(params={":id": "42", "q": "x"})`: a key starting with `:` is a **path parameter**
  (the rest of the key names the token), every other key is a **query parameter**.
  `with page_search(params={":shard": 0, "search": "ноутбук"}) as page:` opens the page and
  returns it exactly as `page_login()` does; the values come from the test by key, and a page
  with a static path is activated as before. A templated page activated without `params` — or
  with a token left unfilled, or with a `:`-key naming no token of the path — fails with
  `PrettyplayError` naming it, before any cache or LLM work.
- **Query values are percent-encoded, path values are not** — a path value replaces its token
  as given (its string form); the query keys join the address as `?` + `urlencode(...)` of the
  mapping's non-`:` keys: UTF-8 percent-encoding, a space becomes `+`, `&`/`=`/`#`/`+` are
  escaped, keys in the mapping's order (`"search": "ноутбук"` reaches the address as
  `search=%D0%BD%D0%BE%D1%83%D1%82%D0%B1%D1%83%D0%BA`). A hand-typed address may encode the same
  value differently — compare against `url_for`, never a typed literal.
- **The parameterized activation step is a dynamic step** — the sentence is
  `Open {% dynamic vars.url %}` with the rendered address as the `url` input, so the page's
  `__call__` cache entry is **one for any values**: no value, path or query, ever reaches the LLM
  request or the cache file (see
  [Dynamic references](steps.md#dynamic-references-values-that-resolve-at-execution)).
- **`url_for(params=...)` renders an address without opening the page** — the same checks as the
  activation (a missing token or an unknown `:`-key fails with `PrettyplayError` naming it),
  the result joined with the top-level `base_url` (the same slash rules as `url`). A static page
  takes query params too: `page_catalog.url_for(params={"sort": "popular"})` →
  `<base>/catalog?sort=popular`; it is the source of an address expectation after an
  interaction (below).
- **A start page is activated; a page reached by an interaction is not** — the page a test
  starts from is activated, with `params=` when templated; a page the scenario **reaches by an
  interaction** (a card click, a form submitted with Enter) is used **without activation**, as
  vocabulary: the page is already open, the proxy goes to the runtime, and activating it would
  navigate away from the state the scenario reached:

  ```python
  def test_open_product_from_catalog(page_catalog, page_product):
      with page_catalog() as page:
          page.step("Click the first product card")
          # page_product is not activated — the click already opened it
          page_product.expect("The product card shows the price")
  ```

- **An address expectation compares against `url_for(params=...)`** — a page reached by an
  interaction (the search form submitted with Enter) ends on a query address the test never
  typed; compare the observed address with the canonical encoded one, never a full URL of the
  tested site typed into a sentence:
  `page.expect("The page address is {{ vars.expected }}", vars={"expected":
  page_search.url_for(params={":shard": 0, "search": "ноутбук"})})` — the wording of the
  sentence is yours. When a route parameter's value is not the test's to know (the clicked card's
  `:id`), word the expectation as the route pattern —
  `page.expect("The page address matches the route /catalog/:id/detail")` — never a concrete
  instance address; in either form the check covers the route and the test's own query keys, not
  the noise keys the page appends (`utm_*` and the like).

- `page.url` — the joined URL (`<base_url>/<path>`, slashes normalized; an empty or `/`
  path keeps the declared base verbatim — its trailing slash is significant). For a templated
  page `url` raises before the first activation — the address is a template, activate with
  `params=` — and returns the opened address after it; `url_for(params=None)` renders any values
  without opening. The activation call is an ordinary step of the cycle (generated once,
  replayed from the cache like every step); a missing top-level `base_url` fails loudly at the
  call, naming the key of `web.yml`.
- **The site root is a page object like any other** — the one a test opening the main page
  activates. It is scaffolded from the bare `/` with a mandatory name: `goga tool pybuggy page
  generate / home` writes `HomePage(web, "/")` and the `page_home` fixture; `page_home()` opens
  the base URL composed at runtime. Never open the tested site's root by a sentence carrying
  its URL.
- Scaffold the class and its fixture with the generator — `goga tool pybuggy page generate
  /login login` writes the subclass skeleton and the fixture under `pages/` (see
  [page generate](../cli/page-generate.md)); the scenario methods are added by hand inside the
  generated subclass. A templated path is quoted and bound verbatim:
  `goga tool pybuggy page generate "/catalog/:shard/search.aspx" search` writes
  `pages/catalog/search_page.py` with `SearchPage(web, "/catalog/:shard/search.aspx")` in the
  fixture — a `:param` segment never becomes a directory. The query is not declared: a `?`, a
  `#` fragment and braces in the path are rejected, the query keys are given per call in `params=`.
- The fixtures load **automatically**: `pages/` is the web kind's default fixture package (the
  mirror of the api kind's `api/`) — the web plugin discovers every module under `pages/` at
  installation, no imports, no `loader:` section; `install(loaders=[])` disables the default.
- **The entry-page pattern (auth)**: the site's login flow lives in the entry page object,
  never in every test. The sanctioned overrides: `url` — return `self.web.site_base_url`
  verbatim when the page is the site root (the trailing slash is significant); `__call__` —
  chain pre-navigation work into the activation (`self.server_auth()` setting extra HTTP
  headers via `run_on_page` from env-cred variables — secrets never reach sentences) and
  call `super().__call__()`; the app-level login form / city selection — named methods
  (`app_auth()`, `select_town()`) the test calls after the activation. `step` / `expect` /
  `group` stay reserved — a subclass never redefines them; anything else (raw Playwright
  pre-auth, dialog arming) goes through
  [`run_on_page`](steps.md#raw-playwright-escape-hatch-run_on_page).
- **Environment switch**: change the top-level `base_url` of the web document — not the
  code — and run once without
  `--strict-mode`: the navigation sentences are composed from the key at runtime, so
  their cache regenerates; literal URLs kept in sentences (external pages, URL expectations)
  are revised by hand.
- Secrets never belong in the base URL (query tokens included) or in anything a page method
  renders into a sentence — step sentences reach the LLM prompt and the repository.

## One session per test

The `web` fixture is function-scoped: each test composes its own runtime — a Playwright
driver, a browser, one isolated context with a single page — and closes it after the test.
Nothing is shared between tests: cookies, localStorage, and auth state never carry over from
one test into another.

- With `browser.endpoint` set, the runtime connects to that browser for the test (`ws://` —
  a Playwright server, `http://` — CDP) and opens a fresh isolated context inside it; the
  external browser process keeps running between tests. Without an endpoint the browser is
  launched per test and closed with it.
- Cross-test state must be produced inside the test itself: logging in is part of the test's
  own steps (a login group / a precondition), never a shared setup between tests.

## Run modes

| Invocation | Mode | Behavior |
|------------|------|----------|
| `pytest tests/` | normal | a cache miss triggers one LLM generation round, then the step is cached |
| `pytest tests/ --strict-mode` | strict | replay-only: zero LLM calls; a cache miss fails the test |
| `pytest tests/ --interactive` | interactive | interactive step healing on failures |
| `pytest tests/ --browser-endpoint ws://host:port` | endpoint | runs against a remote Playwright endpoint (`ws://`/`wss://`) or a CDP browser (`http://`/`https://`) for this run — it overrides `browser.endpoint` of the web document; a typed empty string forces the local launch |

Both mode flags **force** their mode on — they never switch off a mode enabled in the web
document. CI should always run web suites with `--strict-mode`. A dynamic reference never
misses on a changed value — its address carries the tag, not the value (see
[Step cache](#step-cache)).

## Step cache

The step cache is committed to the repository — replay (and strict runs) needs no LLM. Steps
address two ways, decided automatically by where the call comes from: an inline step of a test
lands in the test's own cache; a step sentence executed from a named method of a page class
(the activation call included) lands in the page's **shared** cache — one entry per sentence
per method for every test using that method: the same sentence of two methods of one page is
two entries (two same-named «OK» buttons of one page press in their own contexts, the code of
one never stands in for the other):

```
tests/test_search.py
tests/.cache/test_search/test_duckduckgo_search/    # the per-test cache — inline steps of the test
pages/.cache/login_page/fill_credentials/3f2a….py  # the page's shared cache — per method
```

The cache root is the run's rootdir (or the explicit `agent.cache_root` key); the per-test
address is the test module's path under it with a `.cache` segment above the module stem,
class-aware: a test inside `class TestLogin` gets
`tests/.cache/test_login/TestLogin/<test_name>`. A parametrized test gets a directory per
parameter case — the address carries the node name with its `[<param_id>]` suffix
(`tests/.cache/test_search/test_duckduckgo_search[phrase-ui]/`); pytest's ASCII escape of a
non-latin id decodes back to the letters (`имя и отчество` → `имя-и-отчество`), and unsafe
characters and spaces flatten to dashes. The page's shared cache lives under the same `.cache`
segment at the page module's path, one directory per method below the page's own (`__call__`
for the activation) — never
put an `__init__.py` inside a page's cache directory (the fixture discovery imports every
module of a marked directory at startup — the generated step files would join that sweep). Cache
files are never deleted
automatically — a run that fails mid-test keeps the cached steps it never reached. Do not
edit cache files by hand — delete a step's file to force its regeneration on the next
non-strict run (deleting a method's file affects every test calling that method).

A step's address is its rendered sentence. An interpolated value is part of it — `Open the video
'Cool title'` and `Open the video 'New title'` are two entries — while the `{% var %}` capture
tag and the `{% dynamic %}` reference tag stay verbatim: `Open the video {% dynamic video_title %}`
is one entry for every title. A page method's arguments follow the same rule: a dynamic input
keeps one shared entry for every argument value, a static one gives each value its own entry.
A dynamic step's cache file defines a module-level `DYNAMICS = {}` and reads the value as
`DYNAMICS["video_title"]`; the runtime fills the dict before every execution — the file never
contains the value, and the replay uses the current one.

## Reporting

When [allure-pytest](https://pypi.org/project/allure-pytest/) is installed, every step
renders as an Allure step (groups as `[group]` steps) and a failed step attaches
`screenshot.png` to the report; without the package the integration stays inactive and
the tests run exactly the same. Attachments reach the report only when the run passes
`--alluredir` (`pytest tests/web/ -q --alluredir=allure-results --clean-alluredir`, then
`allure serve allure-results`) — the project convention keeps the flag out of addopts
(a CI concern), and without it allure-pytest writes no result files: steps and failure
screenshots go nowhere silently. Web-test runs render the prettyplay log events in the
console, human-readable without payload duplication.

Author-initiated screenshots: `web.get_screenshot()` returns full-page PNG bytes and
`web.save_screenshot(filepath)` writes them to a file — the decision to capture belongs to
the author (nothing is captured automatically outside the failure hooks above); both require
an open page and fail loudly before the first step.

Every library failure is a structured `PrettyplayError` — the terminal ones a test author
meets (`ProductDefectError`, `IncurableStepError`, the `recoverable` healing verdict) are
covered in [Terminal failures and verdicts](steps.md#terminal-failures-and-verdicts).
