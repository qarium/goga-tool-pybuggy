# pybuggy-web — browser UI tests with step sentences

## Domain

The `web` fixture for browser UI/E2E tests: each step sentence ('Click the "Sign in" button') is
turned into Playwright code by an LLM once, cached next to the test, and replayed from the cache
without any LLM involvement. Target audience: test authors writing web tests in a pybuggy-initialized
project.

## Enable

The fixture requires the web config document `.goga/tools/pybuggy/web.yml` in the repository. With
the document present, the standard `goga_tool_pybuggy.plugins.install()` call (the root conftest of a
pybuggy project) registers the web plugin and the `web` fixture; without it nothing web-related is
registered and a test requesting `web` fails with pytest's standard "fixture 'web' not found".
`pybuggy init` (test kind: web or both) writes the document — the surveyed minimum (LLM provider,
the LLM API endpoint, generation/classification model, the tested-site base URL, browser,
headless) as active keys, the remaining keys as commented examples inside the file. LLM API keys
live only in env/`.env`; the document never contains keys.

## Write a web test

```python
# test_home.py — page_home is the page object of the site root
# (scaffolded by `goga tool pybuggy page generate / home`, see Tested-site pages below)
def test_duckduckgo_search(page_home):
    with page_home() as page:
        page.step('Find results for "UI testing automation"')
        page.expect('The results page contains the text "test"')
```

- `page.step(sentence)` / `web.step(sentence)` — an action step: generated once, then replayed
  from the cache.
- `page.expect(sentence)` / `web.expect(sentence)` — an assertion step: polled until it holds or
  the polling budget ends.
- `page.group(prompt)` / `web.group(prompt)` — the block for the steps of one work context: group
  as much as possible, checks included (see Group steps by work context).
- The page surface is the `web` runtime's surface proxied onto the page object (below); a test
  takes a **page fixture** (`page_<name>`), never the bare `web`, whenever it touches a page of
  the tested site.
- **Transient elements verify inside their triggering sentence.** A toast / notification banner
  that appears on an action and auto-disappears seconds later is checked (or read) in the very
  sentence that triggers it — `web.step('Click the "Save" button — the "Changes saved" toast
  appears in the top-left corner')`, a toast-borne value through a `{% var %}` capture placed in
  that same sentence. On the generating run each sentence's code is produced by an LLM round
  (tens of seconds) immediately before the sentence executes, so a separate expectation sentence
  only starts generating after the trigger already ran — by the time its check executes the
  transient element is long gone and the polling can never observe it. The sentence is the unit of generation: wrapping
  the two in a group or a page-object method does not help — fold the check into the triggering sentence.
- Addressing: a page of the tested site — the site root included — opens only through its page
  object's activation call (`with page_<name>() as page:`); the URL is composed from the top-level
  `base_url` of the web config (consumed by `BasePage`) and is **never typed into a sentence**.
  A sentence that carries the tested site's own address is an authoring error: it hardcodes one
  environment and survives a `base_url` switch as a stale literal. A full URL in a step sentence
  is for an **external page** (an origin other than the rendered `base_url`) only — such a step
  is an ordinary `page.step` of a page fixture the test already holds, the full URL inside its
  sentence. The query parameters of the tested site are passed at the activation call — `params=`
  (see Tested-site pages) — never typed into a sentence. There is no sandbox binding.
- One action per step sentence; name the target and the action in plain language: the target is
  addressed by its visible name (label, text) — never by CSS/XPath selectors or testids.

### Step parameters (keyword-only)

`step` and `expect` (and the page-object proxies `page.step` / `page.expect`) take three
keyword-only parameters:

- `tries=N` — the total number of executions of the step's code, the first execution included.
  `None` (default) — the settle mode: on a pollable failure the same code re-executes after
  `agent.polling.delay` while time remains inside `agent.polling.timeout` (web.yml). The settle window
  starts at the **first execution**, never at the first failure; the step's internal auto-waits
  count inside it, and the first execution may consume the whole window (no repetitions follow).
  Non-pollable failures (locator ambiguity, Python-level errors of the step code) never
  re-execute — they propagate.
- `delay=S` — a quiet pause before the step, seconds (non-negative, fractional allowed).
- `vars={...}` — call-local inputs of this one step: a mapping of names to values of any type.
  A separate namespace from captures: `{{ name }}` reads a captured memory value,
  `{{ vars.name }}` reads a call input — call inputs never establish memory.

A sentence is always a plain string literal: `{{ … }}`, `{{ vars.… }}`, `{% var %}`,
`{% dynamic %}` and `{% static %}` are prettyplay markers reaching the engine verbatim, and a
Python value enters a step only through `vars=`. There are two forms, and both are valid:

- static — `{{ vars.… }}`: the value is rendered into the sentence and is part of its cache
  address;
- dynamic — `{% dynamic vars.… %}`: the value stays out of the sentence and reaches the step
  code at execution (see Dynamic references).

```python
page.expect(
    "Ячейка строки {% dynamic driver_id %} показывает {{ vars.expected_telephone }}",
    vars={"expected_telephone": expected_telephone},
)
```

Here `driver_id` is a value captured earlier in the test (see Capture vars from a page) in the
dynamic form, `expected_telephone` a Python value of the test in the static form; either could
take the other form.

## Tested-site pages (`BasePage`)

When the suite addresses one site, set its base URL once — the top-level `base_url` of the
web config (a Jinja2 template rendered at pytest configuration) — and model pages as classes:
a page object **inherits `BasePage`**, carries its address at construction (never in the
class), and encapsulates the page's own logic as methods — the web counterpart of the api
kind's `Endpoint`, but with behavior.

```python
# pages/login_page.py — the page object: inheritance + encapsulated logic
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
  binding it (`LoginPage(web, "/login")`); the class-level `path` declaration form is gone.
- **The page performs its characteristic action on call** — `page_login()` opens the page (one
  action step carrying the full URL, composed from the top-level `base_url`) and returns the page, the
  pattern of the api kind's `Endpoint`; `with page_login() as page:` scopes the work on the
  opened page under a short local name — the exit closes nothing (the `web` fixture owns the
  runtime lifecycle) and never suppresses.
- **Activation first, method calls second.** The test's fixture parameter is the page object
  itself, and the activation is what opens the page: the navigation/activation call (`page_login()`,
  normally as `with page_login() as page:`) precedes every `page.<method>()`. A method call never
  navigates — the runtime holds one page per test, so without the activation the method's sentences
  execute on whatever page is currently open (and before any step there is no page at all):
  navigation belongs to the activation and to navigation sentences, never to a scenario method.
- **The step surface is proxied onto the page**: `page.step` / `page.expect` / `page.group` —
  the same sentences and keyword-only parameters (`tries`/`delay`/`vars`) as the runtime's,
  without the `.web` hop; the runtime stays public for everything else
  (`page.web.run_on_page`, `page.web.site_base_url` — the rendered site base of this run).
- **Encapsulate the page's logic as methods**: closing a cookie banner, a form flow, adding to
  cart — any repeated scenario becomes a method running its steps through the same proxied
  surface (`self.step`, `self()` to re-open). The test reads as domain actions; the sentences
  live next to the page they belong to, one fixture per page.
- **Method sentences are the page's shared vocabulary**: a step executed from a named method of
  the page class (the activation call included) addresses the page's **shared cache** — one
  cached entry per sentence per method for every test calling that method (the first test
  generates it, every other test replays it with no LLM call; the same sentence of another
  method of the same page is another entry). A step called inline from a test (`page.step(...)` in
  the test body) stays the test's own per-test entry. The boundary is automatic — no path is
  ever passed by hand — so make it a deliberate choice: a method is a reusable sentence, an
  inline step is private.
- **A method may take arguments.** The data a method works with is passed by the calling test
  and enters the method's sentences as a step input (`vars=`) — the same two forms as anywhere
  else: `{% dynamic vars.query %}` keeps the sentence and its cache entry the same for every
  value, `{{ vars.query }}` gives each value its own entry in the shared cache (fine for a
  small, stable set of values). Capture markers work inside a method too — it reads and saves
  the vars of the calling test: `{% var <name> %}` in a method sentence saves into the calling
  test's memory, `{% dynamic <name> %}` / `{{ <name> }}` read it. Word method sentences against
  the live DOM (position, role, visible text), and pass the data of the moment as arguments
  instead of baking it into the sentences.
- **A path may carry route parameters as `:name` tokens** — `"/catalog/:shard/search.aspx"`: a
  colon plus a Python identifier, the token syntax of the api kind's
  `Endpoint(api, "/catalog/:id/detail", "GET")`. A page whose path carries a token is a
  **templated page**; a colon not followed by an identifier (`"/catalog/:123/x"`,
  `"/catalog/:/x"`) is an authoring error and fails at construction with `PrettyplayError`.
- **Activate a templated page with `params=`** — one flat mapping, the mirror of the api kind's
  `endpoint(params={":id": "42", "q": "x"})`: a key starting with `:` is a **path parameter**
  (the rest of the key names the token — `":shard"` fills `:shard`), every other key is a
  **query parameter**. `with page_search(params={":shard": 0, "search": "ноутбук"}) as page:`
  opens the page and returns it exactly as `page_login()` does — the values come from the test
  by key. Without `params` a static page is activated as before (`page_login()`); a templated
  page activated without `params` — or with a token left unfilled, or with a `:`-key naming no
  token of the path — fails with `PrettyplayError` naming it, before any cache or LLM work.
- **Query values are percent-encoded, path values are not.** A path value replaces its token as
  given (its string form); the query keys join the address as `?` + `urlencode(...)` of the
  mapping's non-`:` keys: UTF-8 percent-encoding, a space becomes `+`, `&`/`=`/`#`/`+` are
  escaped, the key order is the mapping's order — `"search": "ноутбук"` reaches the address
  as `search=%D0%BD%D0%BE%D1%83%D1%82%D0%B1%D1%83%D0%BA`. A hand-typed address may encode the
  same value differently — compare against `url_for`, never against a typed literal.
- **The parameterized activation step is generated in the dynamic form** — the sentence is
  `Open {% dynamic vars.url %}` with the rendered address as the `url` input — so the page's
  `__call__` cache entry is **one for any values**: no value, path or query, ever reaches the LLM
  request or the cache file (see Dynamic references).
- **`url_for(params=...)` renders an address without opening the page** — the same checks as the
  activation (a missing token or an unknown `:`-key fails with `PrettyplayError` naming it),
  the result joined with the top-level `base_url` (the same slash rules as `url`). A static page
  takes query params too: `page_catalog.url_for(params={"sort": "popular"})` →
  `<base>/catalog?sort=popular`. It is the source of an address expectation after an
  interaction (below).
- **A start page is activated; a page reached by an interaction is not.** The page a test starts
  from is activated — with `params=` when templated. A page the scenario **reaches by an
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

- **An address expectation compares against `url_for(params=...)`.** A page reached by an
  interaction (the search form submitted with Enter) ends on a query address the test never
  typed — compare the observed address with the canonical encoded one, never a full URL of the
  tested site typed into a sentence:
  `page.expect("The page address is {{ vars.expected }}", vars={"expected":
  page_search.url_for(params={":shard": 0, "search": "ноутбук"})})` — the wording of the
  sentence is yours. When a route parameter's value is not the test's to know (the clicked card's
  `:id`), word the expectation as the route pattern —
  `page.expect("The page address matches the route /catalog/:id/detail")` — never a concrete
  instance address. In either form the check covers the route and the test's own query keys — noise
  keys the page appends (`utm_*` and the like) are not part of it.

- `page.url` joins the site base URL with the page path (slashes normalized); a path without a
  non-empty segment (`""` or `"/"`) yields the declared base URL **verbatim** — a trailing
  slash in the top-level `base_url` is significant (servers may answer 404 to the slashed-off
  form). For a templated page `url` raises before the first activation — the address is a
  template, activate with `params=` — and returns the opened address after it;
  `url_for(params=None)` renders any values without opening. The activation call is an ordinary
  step of the cycle (generated once, cached, replayed, healed) — step, expect and group are
  reserved names, never redefined by a subclass.
- **The site root is a page object like any other** — the one a test opening the main page
  activates. It is scaffolded from the bare `/` with a mandatory name: `goga tool pybuggy page
  generate / home` writes `HomePage(web, "/")` and the `page_home` fixture; `page_home()` opens the
  base URL composed at runtime. Never open the tested site's root by a sentence carrying its URL.
- Scaffold the class and its fixture with `goga tool pybuggy page generate /login login` — it
  writes the `LoginPage` skeleton and the fixture under `pages/`; the scenario methods are added
  by hand inside the generated subclass. A templated path is quoted and bound verbatim:
  `goga tool pybuggy page generate "/catalog/:shard/search.aspx" search` writes
  `pages/catalog/search_page.py` with `SearchPage(web, "/catalog/:shard/search.aspx")` in the
  fixture — a `:param` segment never becomes a directory. The query is not declared: a `?`, a
  `#` fragment and braces in the path are rejected, the query keys are given per call in `params=`.
- The fixtures load **automatically**: `pages/` is the web kind's default fixture package (the
  mirror of the api kind's `api/`) — the web plugin discovers every module under `pages/` at
  installation, no imports and no `loader:` section needed; `install(loaders=[])` disables the
  default.
- `page generate` is idempotent: an existing module is silently skipped without `-f` (the
  scenario methods added inside it survive); `__init__.py` markers are created only when missing
  and never overwritten — even with `-f`.
- Only the tested site's own pages become page objects — every one of them, the site root
  included (`page generate / <name>` binds the root path `/`). A query-parameter address of the
  tested site is one of them — a page object whose query keys (`search`, `sort`, `page`) are
  given per call in `params`, its tracking/noise keys (`utm_*`, `ref`, `fbclid`, session ids)
  left out — and never a sentence. Only an external page (an origin other than the rendered
  top-level `base_url`) opens through an ordinary step sentence carrying the full URL, run
  through a page fixture the test already holds. The tested site's own address never appears in
  a sentence.
- **The entry-page pattern (auth)**: the site's login flow lives in the entry page object, never
  in every test. The sanctioned overrides: `url` — return `self.web.site_base_url` verbatim when
  the page is the site root (the trailing slash is significant); `__call__` — chain pre-navigation
  work into the activation (`self.server_auth()` setting extra HTTP headers via `run_on_page`
  from env-cred variables — secrets never reach sentences) and call `super().__call__()`; the
  app-level login form / city selection — named methods (`app_auth()`, `select_town()`) the test
  calls after the activation. `step` / `expect` / `group` stay reserved — a subclass never
  redefines them; anything else (raw Playwright pre-auth, dialog arming) goes through
  `run_on_page`.
- Environment switch: change the top-level `base_url` — not the code — and run once without
  `--strict-mode`: the navigation sentences are composed from the directive at runtime, so their
  cache regenerates; literal URLs kept in sentences (external pages, URL expectations) are
  revised by hand.
- A missing top-level `base_url` fails loudly at first use (`url` or the activation call), never at
  construction.
- The no-secrets rule covers everything a page method renders into a sentence — the base URL,
  the vars, the literals: real secrets (passwords, tokens, keys) never go into a step sentence —
  it reaches the LLM prompt and the committed cache.

## One session per test

The `web` fixture is function-scoped: each test composes its own runtime — a Playwright driver,
a browser, one isolated context with a single page — and closes it after the test. Nothing is
shared between tests: cookies, localStorage, and auth state never carry over from one test into
another.

- With `browser.endpoint` set, the runtime connects to that browser for the test (`ws://` —
  a Playwright server, `http://` — CDP) and opens a fresh isolated context inside it; the
  external browser process keeps running between tests. Without an endpoint the browser is
  launched per test and closed with it.
- Cross-test state must be produced inside the test itself: logging in is part of the test's own
  steps (a login group / a precondition), never a shared setup between tests.

## Capture vars from a page

```python
def test_open_third_video(page_feed):
    with page_feed() as page:  # page_feed — the /feed page object of the tested site
        page.step("Save the title of the third video in {% var video_title %}")
        page.step("Open the video '{{ video_title }}'")  # static: the title is part of the sentence

        page.expect("The opened video page shows the text {% dynamic video_title %}")  # dynamic: it is not
```

- `{% var <name> %}` inside a step sentence captures a value from the page into a variable —
  place the marker inline at the point of the sentence where the value belongs.
- A captured value is referenced in any later sentence — a step or an expectation — in one of
  two forms, and both are valid:
    - static — `{{ <name> }}`: the value is rendered into the sentence and is part of its cache
      address, so each value is a separate step with its own generated code; the log line and
      the Allure step title show the value;
    - dynamic — `{% dynamic <name> %}`: the value stays out of the sentence and resolves at
      every execution of the step's code, so the sentence keeps one cache entry for any value —
      a replay, `--strict-mode` included, works with whatever the page holds at the moment.
- Choose by the value: one that is the same across runs, or from a small known set, reads
  naturally in the static form; one that changes between runs (a generated order number, a
  title other users keep changing) fits the dynamic form — in the static form every new value
  is a new step, and a strict replay fails on it.
- A step input travels the same two ways: `{{ vars.<name> }}` (static) and
  `{% dynamic vars.<name> %}` (dynamic) read a call-local input of this step (the `vars=`
  parameter) — a separate namespace from captures: `<name>` reads memory, `vars.<name>` reads
  the call inputs, and call inputs never establish memory.
- Capture only a value the test cannot know at write time — dynamic page data (the title of the
  third video, a generated order number). A value known in advance — a URL, a typed text, an
  expected literal — stays inline in the sentence; capturing it is noise. A captured var lives
  inside its own test only (one session per test, nothing carries between tests).
- A marker is part of the sentence text — sentences are plain string literals, and a Python value
  rides the `vars=` parameter (see Step parameters).
- Everything captured — and every step sentence — reaches the LLM provider prompt and the
  repository: **never put secrets in step sentences** (no passwords, tokens, keys, personal data).

## Dynamic references — values that resolve at execution

The dynamic form keeps a value out of the sentence: the `{% dynamic %}` tag marks the position,
and the value resolves at every execution of the step's code. Typical values are those that
change between runs or between executions of the same step — a name generated per run, a slot
other users keep booking, a one-time code.

```python
def next_free_slot() -> str:  # your code — runs once per execution of the step
    return booking_api.first_free_slot()


def test_booking(page_booking):
    name = f"guest-{uuid4().hex[:8]}"  # a new name on every run

    with page_booking() as page:
        page.step('Fill the "Guest name" field with {% dynamic vars.name %}', vars={"name": name})
        page.step('Fill the "Slot" field with {% dynamic vars.slot %}', vars={"slot": next_free_slot})
        page.step('Click the "Book" button')
        page.expect("The confirmation shows the guest {% dynamic vars.name %}", vars={"name": name})
```

Two sentences share one value (`name` — a plain value passed twice) and one takes a callable
(`next_free_slot`): a callable input runs afresh on every execution, a plain value is passed as is.

- Grammar: one name — `{% dynamic video_title %}` reads the captured var of this test;
  `vars.` plus one name — `{% dynamic vars.slot %}` reads the call input `slot`. Anything else (a
  dotted path, a string literal, a filter) fails at the call as an authoring error, the same
  family as a malformed capture tag.
- Availability is checked at the call, before any cache or LLM work: a reference to an input
  this step never passed, or to a capture not saved yet, fails with `PrettyplayError` naming the
  reference.
- `vars=` takes values of any type: a static `{{ vars.x }}` interpolates the string form, a
  dynamic value reaches the step code as is (a number stays a number). A callable input runs
  once per execution of the step — the generating run, a settle retry, a cached replay — so
  every execution observes the current value; a callable that raises fails the step with an
  error naming its input. A value several sentences must share is computed once and passed as a
  plain value; a callable referenced only through `{{ vars.x }}` interpolates its `str()` form —
  keep callables behind the dynamic tag.
- `{% static expr %}` is the plain interpolation written as a tag — an exact synonym of
  `{{ expr }}` for any Jinja expression: the value enters the sentence and the cache address.
- Where the value goes: the LLM instruction carries a `<dynamic:key>` placeholder and the
  request names the reference — never the value — in its DYNAMICS block; the generated code reads
  `DYNAMICS["key"]`, and a deterministic check before the first execution rejects any other
  way of reading it. The key is what follows `{% dynamic ` in the tag — `vars.slot` for a call
  input, `video_title` for a capture — so one name may serve as both in one sentence, each read
  through its own key. The cache address, the log line and the Allure step title keep the tag
  verbatim.
- Hygiene: the runtime writes a resolved value into no request and no log record. The exception
  is the error of a failed comparison — its text may quote the value, and the requests and logs
  that follow the failure read that text.
- A dynamic tag works in `step` / `expect` sentences only — the group prompt is not a template.

## Group steps by work context

```python
def test_checkout(page_checkout):
    with page_checkout() as page:  # the activation opens /checkout — the URL comes from base_url
        with page.group("Apply a promo code to the order") as g:
            g.step('Click the "Promo code" link')
            g.expect("The promo code field is open")
            g.step('Fill the "Promo code" field with SAVE10')
            g.step('Click the "Apply" button')
            g.expect("The order total shows the discounted price")
```

- `web.group(prompt)` — the authoring block for the steps of one work context; the prompt
  names that context and its goal and reaches generation requests verbatim. Inside the block
  the surface is the group object: `g.step` / `g.expect` with the `tries`/`delay`/`vars` step
  parameters.
- **Group as much as possible, by work context.** Every sequence of steps that works with one
  context — a widget, a dialog, a form, an entity — goes into one group: opening the widget,
  working inside it, saving, and the check that the result is displayed. There is no limit on
  the number of steps in a group, and checks belong inside it as `g.expect` — the final check
  of a context stays in the group it confirms.
- Outside groups stay only what belongs to no multi-step context: the page activation
  (`with page_<name>() as page:`), a sentence that stands alone, and a page-object method call
  (a method call is not a group member — its sentences run under the method's own cache scope).
- A sentence is a group member only when it goes through the group object: a `web.step` (or
  `page.step`, `self.step`) written inside the block is an ordinary step outside the group.
- A group heals as a unit: on a non-strict run a failed group step is diagnosed once against
  the whole group, and a `recoverable` verdict regenerates the affected steps forward — the
  case where a later step fails because an earlier action never actually moved the page to
  the expected state. A diagnosed product defect still fails the test loudly.
- Group membership changes no step's cache address: cached group steps replay as ordinary
  steps, `--strict-mode` included; the steps after the block are ordinary steps again.
- `speed` (0–100, between-step pace) and `delay` (entry pause, seconds) optionally pace the
  block.
- The group prompt follows the same no-secrets rule as step sentences.

## Raw Playwright escape hatch (`run_on_page`)

`web.run_on_page(action)` (or `page.web.run_on_page(action)` from a page object) executes the
callable wholly inside the driver worker thread with the **genuine sync Playwright `Page`** —
the stateful actions excluded from generated code (auth headers, dialog handlers, downloads,
uploads, exact waits) are the author's explicit tools here:

```python
def test_delete_confirm(page_drivers):
    with page_drivers() as page:
        page.web.run_on_page(lambda pw: pw.on("dialog", lambda dialog: dialog.accept()))
        page.step("Click the Delete button of the first row")
```

- The callable runs sequentially with every step; whatever it raises propagates to the caller
  as-is; a call back into the test object from inside is rejected loudly.
- Returns plain data only — Playwright objects never cross back to the calling thread.
- Requires an open page: the page opens lazily on the first step — run a step (or activate a
  page object) first; before that the call fails with the loud "no test page yet" error.
- The same no-secrets rule: credentials come from env inside the callable, never from sentences.

## Per-test extra instructions

Some tests need test-specific instructions (a page quirk) that must not
leak into the global prompt. Declare them with the `generation_prompt` decorator — imported
from the package root:

```python
from goga_tool_pybuggy import generation_prompt


@generation_prompt("A cookie banner covers the page on every navigation — dismiss it before any interaction.")
def test_checkout(page_checkout):
    with page_checkout() as page:
        page.step('Click the "Promo code" link')
```

- The text **appends** to `web.yml:agent.generation_prompt` (newline-joined) for this test only — the
  file stays the single project-wide source, the decorator carries only the extras; other
  tests are unaffected.
- The marked test gets the web runtime even without an explicit `web` parameter (an automatic
  `usefixtures("web")` stamp). Without `web.yml` it fails at setup with pytest's standard
  "fixture 'web' not found" — the same as any web test.
- Stack decorators; texts apply top-to-bottom in the order written:

```python
@generation_prompt("The country dropdown is a native <select> — use select_option.")
@generation_prompt("Dates render as DD.MM.YYYY.")
def test_order_form(page_order): ...
```

- Validation is early: a non-string, empty, or whitespace-only text raises `ValueError` at
  collection — before any browser or LLM. The text is trimmed at decoration.
- **Never put secrets in the text** — it lands in LLM prompts and logs, exactly like step
  sentences.
- The prompt participates only in generation (a cache miss): changing the text never
  regenerates already-cached steps — delete the step's cache file to force regeneration on
  the next non-strict run. In `--strict-mode` runs the decorator is inert (zero LLM calls).

## Run modes

- `pytest tests/` — normal runs: a cache miss triggers one LLM generation round, then the step is cached.
- `pytest tests/ --strict-mode` — replay-only: zero LLM calls; a cache miss fails the test. CI should
  always run web suites with `--strict-mode`. A dynamic reference never misses on a changed
  value — its address carries the tag, not the value (see Step cache).
- `pytest tests/ --interactive` — interactive step healing on failures: when a step fails on a
  non-strict run, the steering dialog opens — review the failed code and the page state, steer
  the regeneration (adjust the instruction, approve or edit the code); the healed code lands in
  the step cache, and the next runs replay it with no dialog.
- `pytest tests/ --browser-endpoint ws://grid.example:3000` — run against a remote Playwright
  endpoint for this run only: the flag overrides `browser.endpoint` of the web config, and a typed
  empty string forces the local launch. `ws://`/`wss://` address a Playwright server,
  `http://`/`https://` a CDP browser of the chromium family; an invalid value fails the run at
  pytest configuration.

Both mode flags force the mode on; they never switch off a mode enabled in the web config.

## Terminal failures and verdicts

Every library failure is a structured `PrettyplayError`. The terminal ones a test author meets:

- `ProductDefectError` — the step's expectation is genuinely broken in the product: neither
  replay nor regeneration helps, the test fails loudly (the triage signal of a service bug).
- `IncurableStepError` — the step never generated successfully, or the diagnosis verdict says
  regeneration cannot help.
- A **recoverable** verdict — a later step failed because an earlier action never actually moved
  the page to the expected state — regenerates the affected steps forward (group healing on
  non-strict runs); a diagnosed product defect still fails the test loudly.

In `--strict-mode` nothing regenerates: a cache miss or a failing step fails the test as-is —
that is exactly what CI replay checks.

## Step cache

The step cache is committed to the repository — replay (and strict runs) needs no LLM. Steps
address two ways, decided automatically by where the call comes from — the step binds to the
page **method** it runs from, never to the page whole: the same sentence of two methods of one
page is two entries (two same-named «OK» buttons of one page press in their own contexts):

```
tests/test_search.py
tests/.cache/test_search/test_duckduckgo_search/    # the per-test cache — inline steps of the test
pages/.cache/login_page/fill_credentials/3f2a….py  # the page's shared cache — per method + __call__ for activation
```

The cache root is the run's rootdir (or the explicit `agent.cache_root` directive); the per-test
address is the test module's path under it with a `.cache` segment above the module stem,
class-aware: a test inside `class TestLogin` gets
`tests/.cache/test_login/TestLogin/<test_name>`. A parametrized test gets a directory per
parameter case — the address carries the node name with its `[<param_id>]` suffix
(`.cache/test_search/test_duckduckgo_search[phrase-ui]/`); pytest's ASCII escape of a non-latin
id decodes back to the letters (`имя и отчество` → `имя-и-отчество`), and unsafe characters and
spaces flatten to dashes. The page's shared cache lives under the same `.cache` segment at the
page module's path (`pages/` + the module's dotted path as directories, `.cache` above the
module's own name) with one directory per method below the page's own (`__call__` for the
activation) — one entry per sentence per method, shared by every test calling that
method. **Never put an `__init__.py` inside a page's cache directory** — the fixture discovery
walks `pages/` by `__init__.py` markers and imports every module of a marked directory at
startup: a marked cache directory feeds the generated step files to that import sweep (they
are not fixture modules; an import-time failure of any of them fails the whole run). Cache
files are never deleted automatically — the
runtime runs in the persistence mode, so a run that fails mid-test keeps the cached steps it
never reached. Do not edit cache files by hand — delete a step's file to force its regeneration
on the next non-strict run (deleting a method's file affects every test calling that method).

A step's address is its rendered sentence. An interpolated value is part of it — `Open the video
'Cool title'` and `Open the video 'New title'` are two entries — while the `{% var %}` capture tag
and the `{% dynamic %}` reference tag stay verbatim: `Open the video {% dynamic video_title %}`
is one entry for every title. A page method's arguments follow the same rule: a dynamic input
keeps one shared entry for every argument value, a static one gives each value its own entry.
A dynamic step's cache file defines a module-level `DYNAMICS = {}`
and reads the value as `DYNAMICS["video_title"]`; the runtime fills the dict before every
execution — the file never contains the value, and the replay uses the current one.

## Reporting

When allure-pytest is installed, every step renders as an Allure step (groups as nested steps) and a
failed step attaches `screenshot.png` to the report; without the package the integration stays
inactive and the tests run exactly the same.

Author-initiated screenshots: `web.get_screenshot()` returns full-page PNG bytes,
`web.save_screenshot(filepath)` writes them to a file — the decision to capture belongs to the
author (nothing is captured automatically outside the failure hooks above); both require an open
page and fail loudly before the first step.

Attachments reach the report only when the run passes
`--alluredir` (`pytest tests/web/ -q --alluredir=allure-results --clean-alluredir`, then `allure
serve allure-results`) — the project convention keeps the flag out of addopts (a CI concern), and
without it allure-pytest writes no result files: steps and failure screenshots go nowhere silently.
Web-test runs render prettyplay log events in the
console (human-readable, no payload duplication). Browser binaries are an environment requirement:
`playwright install --with-deps <browser>` locally; the trailing root section `pybuggy init` writes
into the project Dockerfile covers images.
