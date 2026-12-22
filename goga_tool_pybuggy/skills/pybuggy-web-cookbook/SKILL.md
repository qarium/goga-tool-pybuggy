---
name: goga-tool-pybuggy-web-cookbook
description: Principles for applying the goga-cell DSL to design web test cells
---

# Pybuggy Web Cookbook

## Purpose

This document defines the principles for applying the `goga-cell` DSL to design **web test**
cells. The document adapts `goga-cookbook` and keeps only the parts relevant to web tests: each
test is a `Routine` that carries the base `Usages`/`Annotations` from the project configuration;
test steps are natural-language sentences that materialize through the page fixture surface
(`page.step(...)`/`page.expect(...)`, gathered by work context into `page.group(...)` blocks).

Other skills invoke this skill to load the web test cell design context.

## Behavior

The calling skill applies these principles in its own context. It does not restate
`goga-cookbook` in full and does not describe the internals of other skills — it uses these
principles to make design decisions about web test cells.

---

# Principles of web test cell design

## Context

Web tests are a standalone project that uses pybuggy as its framework. A web test cell is a
directory containing a CODEMANIFEST inside the test tree:

```
tests/web/<cell-name>/
└── CODEMANIFEST
```

Cell boundaries are a design decision of the cell-map phase: one cell per page, merging the pages
of a single user flow into one cell, or several cells per page — all variants are acceptable.

Artifact locations:

- materialized tests live alongside (`tests/web/<cell-name>/test_<name>.py`);
- the step cache lives in `tests/web/<cell-name>/.cache/test_<name>/test_<name>/`
  (a parameterized case — `…/test_<name>/test_<name>[<param_id>]/`);
- the sentence cache of page-object methods is shared per method and lives in `pages/.cache/<page>/<method>/`
  (the activation call — `__call__`); the same sentence of two methods is two entries.

## Test cell CODEMANIFEST

### Design order

1. **Header** — the base `Usages` + `Annotations` (the contract operates in the context of the
   project's base practices).
2. **Body** — `Routine`: a test case IS a Routine (do not design a separate case layer); one
   Routine can cover several REQ through parameterization; parameterization is a decision of the
   routines design phase.
3. **Footer** — `Author`, `CreatedAt`, `Description`.

### Header

The cell takes the **base block** of `Usages` and `Annotations` from `.goga/config.yml` (via
`goga-codemanifest-base`); the base block is **identical for all web test cells**:

- `Usages`: `conventions`, `pybuggy-web` (paths under `.goga/usages/`).
- `Annotations`: instructions of the form ``Use `pybuggy-web` for ...``.

On top of the base block, a cell may declare **cell-specific usages** — see the
"Cell-specific usages (tools)" section below.

### Cell-specific usages (tools)

A web test cell that uses a data preparation tool, mock, or utility receives a cell-specific
usage **on top of the base block**:

```yaml
Usages:
  conventions: .goga/usages/conventions.md          # base block — identical in all cells
  pybuggy-web: .goga/usages/cooks/pybuggy/pybuggy-web.md
  faker: .goga/usages/cooks/faker.md                # cell-specific (only where used)
```

- Add a usage key to the Header **only when the file exists** — `.goga/usages/cooks/<key>.md`
  must be on disk before cell design starts.
- Connecting a tool requires two entries: the line `<key>: .goga/usages/cooks/<key>.md` in
  `Usages` plus the line ``Use `<key>` for <data preparation/mocks/utilities>`` in the
  `Annotations` of the affected cell.
  The backtick link `` `<key>` `` resolves immediately: the key is already declared in that
  cell's `Usages`.
- Keep the base block **unchanged**. A cell-specific usage exists only in cells that use the
  tool — its presence in some cells and absence in others is **not** a divergence.
- REQ coverage and Routine granularity remain **unaffected** (usage tools belong to
  Header/Annotations, not to Routine).
- A typical web tool is a usage file with "test credentials / how to log in" (the login mechanism
  and the source of credentials, **without secret values**) or an API-based data preparation
  library.
- The page usage file `page-<name>` is the page-object API (the `page_<name>` fixture, methods):
    - the pages stage of the testcases pipeline creates it when a repeated sequence of routine
      steps is extracted into a page-object method — sentences identical verbatim give a method
      without arguments, sentences differing only in data give a method with arguments;
    - the affected routine collapses the sequence into a single goal sentence and references the
      method: `` Use `page-login` for closing the cookie banner — the `dismiss_cookie_banner` method ``;
      the arguments of a method are declared in the Routine's `Data:` by their names;
    - the call protocol: the method is declared on the `BasePage` subclass (sentences via
      `self.step` / `self.expect` / `with self.group(...) as g:` with `g.step` / `g.expect`; an
      argument enters its sentence as a step input — `vars={"query": query}` with
      `{% dynamic vars.query %}` or `{{ vars.query }}`) and is called
      from the test **on the activated page** — the routine's navigation sentence materializes as
      the activation `page_<name>()` (`with page_<name>() as page:`), the `page.<method>(...)`
      calls follow inside the block with the argument values from `Data:` by keyword; a method
      call never opens the page by itself and is never a group
      member — it stays outside group blocks;
    - connect it in the cell's Header the standard way (key + the line ``Use `<key>` for …``).

### Body — Routine

A web test is a `Routine` (no `methods`/`properties`); a test case IS a Routine; one Routine can
cover several REQ through parameterization:

```yaml
"test_<name>(page_<name>)":
  location: test_<name>.py
  annotations: |
    ...
```

- Signature: `test_<name>(<fixtures>)` — no return value (a test returns nothing); the parameters
  are **page fixtures** `page_<name>` (one — `test_<name>(page_drivers_list)`; several —
  `test_<name>(entry_page, page_drivers_list)`: precondition (entry) pages first, then target
  pages). In the materialized test, `def test_<name>(page_drivers_list):` without a type
  annotation is acceptable — pytest resolves fixtures by name;
  the type annotation is the CODEMANIFEST contract.
- Use `snake_case` naming and `location: test_<name>.py` (the `goga-cell-python` rules).
- Parameterization: when one Routine covers several REQ/variants, list them in the annotation — in
  `Data:` and/or `Steps`; the CODEMANIFEST does not describe the parameterization mechanism (for
  example, `@pytest.mark.parametrize`) — that mechanism appears when test code is generated from
  the Routine. One Routine maps to one `test_<name>.py` (several cases → one file). Declare the
  single variant in `Data:` as well — it declares the values the test sets (the single source for
  steps and checks), not just a multi-variant mechanism.
- The parameterization criterion is linearity: merge into one Routine only REQ variants that
  share the same set of steps and checks — variants differ in values (entered data, expected
  texts), not in which steps and checks run. A different set of steps or checks requires a
  separate Routine: a test materialized from a parameterized Routine is linear, so logical
  constructs in the test body (`if`/`else` and the like) indicate excessive parameterization.

### Footer

- `Author` — always `Goga`.
- `CreatedAt` — day/month/year.
- `Description` — why the cell exists (which pages/flows/topic it tests).

## Routine annotation standard

The Routine annotation must contain enough information to implement the test without
clarification. Web tests use a **strict structure** of ordered sections. The order is fixed:
**Purpose → `Precondition:` → `Data:` → `Prompt:` → `Steps:` → `Use …`**.

A blank line separates the sections: a blank line follows Purpose and precedes each of
`Precondition:` / `Data:` / `Prompt:` / `Steps:` / `Use …`. Two adjacent sections without a blank
line between them violate the structure.

**1. Purpose — no label.** The section states what the Routine checks and why — a behavioral
statement of the requirement in your own words. It is the first paragraph of the annotation.

**2. `Precondition:` — fixtures and preconditions.** A bullet list (`- `): one bullet **per
signature fixture** — a page fixture `` `page_<name>` `` (module `pages/<…>_page.py`, path,
purpose; the document `.goga/tools/pybuggy/web.yml` activates the web runtime) — plus common
preconditions (authorization — behavioral, for example
"logged in as test user `<role>`"; the system state/data BEFORE the test, per the case).
Always wrap the fixture name in backticks.

**3. `Data:` — data created inside the test.** A bullet list of the test's internal data: value
captures from the page (a capture is the `{% var <name> %}` marker inside a step sentence; a
captured value is referenced in subsequent sentences as `{{ <name> }}` or `{% dynamic <name> %}`)
and **values the test
sets itself** — fills in, selects, or produces through preparation: declare them here as a
parameterization variant, **even when there is a single variant**, and let them flow from `Data:`
into steps and checks — a single source (a step enters a value from `Data:`, a check expects the
same value) — and into the arguments of a page-object method the Routine calls (by the argument
names). Values the test does not create do not belong in `Data:`. Omit the section when
there is no such data.

**4. `Prompt:` — per-test extra generation instructions.** A bullet list (`- `) of page quirks
that hinder step generation (a cookie banner overlaying the page, a native `<select>` instead of
a custom dropdown, the DD.MM.YYYY date format) — only facts from the requirements (§2 pages).
These are page oddities only, **not element addressing**: locators, selectors, and testids (CSS,
XPath, data attributes) are forbidden in `Prompt:` — as in every other annotation section; name
the target of an action by its visible name in the step sentence itself (visible names are the
page's stable user contract; locators bind the annotation to the markup). Each bullet
materializes as a `@generation_prompt("<text>")` decorator above the test — import
`from goga_tool_pybuggy import generation_prompt`; decorator order = bullet order; the texts are
verbatim. Omit the section when there are no quirks; secrets in bullets are forbidden (the text
lands in the LLM provider's prompt and in the repository).

**5. `Steps:` — numbered test steps.** Steps come from the test case (Action / Data / Expected).
A numbered list (`1. `) of two kinds of items, both running through the surface of the activated
page:

- a **sentence** materializes into exactly one step sentence:
  an action → `page.step("<sentence>")`, a check → `page.expect("<sentence>")`;
- a **group item** — a sentence naming the work context and its goal, closed with a colon, with
  a nested list of the group's sentences — materializes into `with page.group("<group item>") as
  g:` (the closing colon is list punctuation — it stays out of the prompt), where every
  nested item becomes exactly one sentence inside the block:
  an action → `g.step("<nested item>")`, a check → `g.expect("<nested item>")`.

Logic, not code — express steps in plain language (one action per sentence; name the target and
the action), without pytest/playwright code.

Step sentence rules (from `pybuggy-web`):

- one step = one action — for top-level sentences and nested items of a group alike (a group
  item itself is not a step: it names the context and the goal); the sentence names the target
  and the action ("Open the `/login` page",
  "Fill the “Email” field with the value …", "Click the “Log in” button"); name the target by its
  visible name/text — locators, selectors, and testids are forbidden in sentences;
- express navigation to a page of the site under test as a sentence with a path ("Open the
  `/login` page"); it materializes as activation of the page fixture `page_<name>()` — the
  runtime composes the URL from the top-level `base_url`; use a full URL in a sentence only for external
  pages (foreign origin) — the tested site's own query address never appears in a sentence;
- a parameterized page (a templated path — `:name` route tokens: `page_product` binds
  `/catalog/:id/detail`; with query keys — `page_search` binds `/catalog/:shard/search.aspx`, key
  `search`) is navigated to by its §2 route ("Open the `/catalog/:id/detail` page") and activates with
  one flat `params` mapping declared in `Data:` (`params: {":shard": 0, "search": "ноутбук"}` — every
  `:name` token and every query key by that exact key;
  `with page_<name>(params={":id": <value>}) as page:`); its activation step is generated in the
  dynamic form (`Open {% dynamic vars.url %}`) — one cache entry for any values; the runtime
  percent-encodes the query values; an address expectation after an interaction compares the observed
  address with `url_for(params={...})` of the test's own `params` — never a full URL of the tested site;
- a goal sentence carrying a ``Use `page-<name>` … — method `<method>` `` reference materializes
  as a `page_<name>.<method>(...)` call — the argument values from `Data:`, by keyword — **on the
  page the navigation step already activated** (inside
  the `with page_<name>() as page:` block) — a method call never opens the page, the sentences of
  the method run against the page currently open;
- group the steps **as much as possible by work context**: every sequence that works with one
  context — a widget, a dialog, a form, an entity — is one group item: opening the widget,
  working inside it, saving, and the check that the result is displayed all go into it. There
  is no limit on the number of nested items, and the final check of a context stays inside the
  group it confirms. The group item names the context and the goal; nested items are
  sentences only — groups do not nest;
    - outside groups stay only what belongs to no multi-step context: the navigation item, a
      goal sentence with a method reference (a page-object method call is not a group member),
      and a sentence that stands alone;
    - a sentence is a group member only when it goes through the group object — in the test a
      `page.step` written inside the block instead of `g.step` stays outside the group;
    - a group heals as a unit: a failed step is diagnosed against the whole group and the
      affected steps regenerate forward — fix a failed step next to the earliest affected one;
- the address of a page under test is a path relative to base_url (`/catalog`, as in §2 of the
  requirements); a full URL is for external pages (foreign origin) and addresses outside the site
  only; switching environments means changing the top-level `base_url` in web.yml (+ one run without
  `--strict-mode`); step sentences do not change;
- write expectations as separate sentences ("The page displays the text …",
  "The URL became `/orders`") — at the top level as `page.expect`, inside a group as
  `g.expect`; **exception — transient elements**: a toast/banner that
  appears from an action and disappears on its own within seconds (timing from §2 of the
  requirements) is checked (and read — the `{% var %}` capture) **inside the trigger sentence**:
  "Click the “Save” button — a “Changes saved” toast appears in the top left corner". The LLM
  generates the code of each sentence immediately before that sentence executes: a separate
  expect sentence starts executing only after the LLM round in which the transient has already
  disappeared — the step is doomed (the toast will not reappear without a new trigger); a group
  or a page-object method does not help — the generation unit is the sentence, not the group;
- **an expectation verifies only what the test set**: a value entered/selected/produced by this
  test's steps (declared in `Data:` — even a single variant), captured from the page
  (`{{ <name> }}` / `{% dynamic <name> %}`), or resulting from a test operation (after "Save" the field carries what the
  test entered; after reload — what the test saved); a bare expectation of a literal the test
  never set or captured (a field's initial state, full names, balances, content not created by
  this test) is forbidden — the environment is shared, other tests or people will change the
  value, and the test will fail without an actual defect; the test establishes the background it
  needs itself (preparation steps/canonicalization);
- capture a value from the page with the `{% var <name> %}` marker inside a step sentence ("Save
  the title of the third video into `{% var video_title %}`"); reference the captured value in
  subsequent sentences — steps and checks — in either of two forms: `{{ <name> }}` ("Open the
  video `{{ video_title }}`") renders the value into the sentence and its cache address, so each
  value is its own step; `{% dynamic <name> %}` ("Open the video `{% dynamic video_title %}`")
  keeps the value out of the sentence and resolves it at every execution, so the sentence is one
  step for any value; use a capture **only** for values unknown at test-writing time (page
  dynamics: the title of the N-th element, a generated order number) — write static values (URLs,
  entered and expected literals) into sentences without markers;
- a value the test itself brings into a sentence rides the `vars=` input, in the same two forms:
  `{{ vars.<name> }}` renders it into the sentence — each value is its own cache entry;
  `{% dynamic vars.<name> %}` hands it to the step code at execution — one cache entry for any
  value; `vars=` accepts values of any type, a callable input runs once per execution;
- **secrets are forbidden in sentences** (everything lands in the LLM provider's prompt and in
  the repository): describe login behaviorally — "Log in as test user `<role>`";
  take secret values from env/usage files and never write them into steps.

**6. `Use …` — only Routine-specific usages.** The section closes the annotation and lists the
usages used **in this Routine** that the header's global `Annotations` do not already cover. The
base practices (`pybuggy-web`, `conventions`) are already linked in the CODEMANIFEST header's
`Annotations` — **do not duplicate** them in the Routine. Only cell-specific tool usages belong
here (for example, ``Use `faker` for test_id generation``). Omit the section when the Routine has
no specific usages. Backtick links must resolve in the CODEMANIFEST context. A page-object
method with arguments is referenced the same way (``Use `page-catalog` for searching the
catalog — method `search```); the argument values are declared in `Data:` by the argument names.

**Not used** in tests: `Requirements:`/`Constraints:` (when needed, their content moves from the
case into `Precondition:`/`Data:`); `Algorithm:` is replaced by `Steps:`.

## Step cache and run modes (important for design and acceptance)

- The **first run** of the test creates the cache: the LLM generates Playwright code for each
  sentence and writes the cache files:
    - inline test steps — `tests/web/<cell>/.cache/test_<name>/test_<name>/`;
    - a parameterized case — `…/test_<name>/test_<name>[<param_id>]/`;
    - page-object method steps — in the page's shared cache `pages/.cache/<page>/<method>/` (the activation —
      `__call__`).
      Commit the cache to the repository.
- A sentence addresses the cache by its rendered text: an interpolated `{{ … }}` value is part
  of the address — each value is its own entry — while a `{% var %}` capture tag and a
  `{% dynamic %}` reference tag stay verbatim: one entry for any value, and a strict replay works
  with whatever the page holds. The arguments of a page-object method follow the same rule: a
  dynamic input keeps one shared entry for every value, a static one gives each value its own
  entry. A dynamic step's cache file defines a module-level
  `DYNAMICS = {}` and reads the value as `DYNAMICS["key"]` — what follows `{% dynamic ` in the
  tag, `vars.<name>` for a call input or `<name>` for a capture; the runtime fills the dict
  before every execution — the file never contains the value.
- Run the first run **without** `--strict-mode` (strict = 0 LLM calls — a new step fails in
  strict mode). Run repeated runs and CI **with** `--strict-mode` (replay from the cache).
- Never edit the cache by hand; to regenerate a step, delete its cache file and let the next
  non-strict run recreate it.
- The Routine annotation is the source the test is generated from: a marker/decorator or a detail
  that exists only in code is lost at the next regeneration from the Routine — express everything
  significant in the annotation.

Example:

```yaml
"test_search_finds_results(page_catalog)":
  location: test_search_finds_results.py
  annotations: |
    Checks that search on the catalog page finds products by query and shows the results.

    Precondition:
    - `page_catalog`: the catalog page fixture (pages/catalog_page.py, path /catalog;
      the web runtime is activated by the document .goga/tools/pybuggy/web.yml).
    - The catalog is available without authorization.

    Data:
    - Search query: "laptop" — the single variant; entered by the first nested item of step 2,
      expected by its last two nested items.

    Steps:
    1. Open the catalog page `/catalog`.
    2. Search the catalog for "laptop":
       - Fill the "Search" field with the value "laptop".
       - Click the "Find" button.
       - The results page displays at least one product with the text "laptop".
       - The results page address carries the search parameter "q" with the value "laptop".

    Use <usages> specific to the Routine
```

Here step 1 materializes as the activation `with page_catalog() as page:` (one `page.step`),
step 2 — as `with page.group('Search the catalog for "laptop"') as g:` with its nested items
as `g.step(…)` / `g.step(…)` / `g.expect(…)` / `g.expect(…)`.

A parameterized start page and a page the routine arrives at by an interaction:

```yaml
"test_open_product_from_search(page_search)":
  location: test_open_product_from_search.py
  annotations: |
    Checks that the search results page opens by its query and that a product card leads to the
    product page.

    Precondition:
    - `page_search`: the search results page fixture (pages/catalog/search_page.py, route
      /catalog/:shard/search.aspx, query key search) — the start page, activated with the Routine's
      params.
    - The product page (route /catalog/:id/detail) is reached by the click of step 2 — no fixture of
      its own in this Routine, no activation.
    - The site is available without authorization.

    Data:
    - params: {":shard": 0, "search": "ноутбук"} — the start page's route token and query key.

    Steps:
    1. Open the `/catalog/:shard/search.aspx` page.
    2. Open the first product card:
       - Click the first product card in the results.
       - The product page displays the product title.
       - The product page displays the "Add to cart" button.
       - The page address matches the product route `/catalog/:id/detail`.

    Use <usages> specific to the Routine
```

Here step 1 materializes as the parameterized activation
`with page_search(params={":shard": 0, "search": "ноутбук"}) as page:` — the `params` mapping of `Data:`,
one dynamic `Open {% dynamic vars.url %}` step; step 2 — as a group inside that block, its nested items
as `g.step(…)` / `g.expect(…)` / `g.expect(…)` / `g.expect(…)` — the checks of the arrived page go through
the group object, the runtime holds one page. The product page's fixture joins a signature only when a
Routine calls one of its methods (`page_product.<method>()`, outside groups); a Routine that starts on the
product page activates it as `with page_product(params={":id": <value>}) as page:`.
