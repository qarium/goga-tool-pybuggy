---
name: goga-tool-pybuggy-web-usage
description: Loads and provides the pybuggy web runtime documentation (pybuggy-web) from .goga/usages/cooks/pybuggy/ — the reference for skills and tasks that write browser UI tests
---

# Pybuggy Web Runtime Usage

## Purpose

This skill provides documentation for the pybuggy web runtime — the `web` fixture (`pybuggy-web`): browser UI tests in
which each step is a natural-language sentence that the LLM converts into Playwright code once and caches next to the
test. This skill is the single source of context about the actual pybuggy web API.

Other skills and tasks (test design, code generation, and acceptance stages) invoke this skill to obtain an up-to-date
reference. The reference is based on the project's cooks file, not on guesswork.

---

## Behavior

1. Check the file `.goga/usages/cooks/pybuggy/pybuggy-web.md`. If the file is missing or empty, the web documentation is
   not loaded: ask the user to run `goga tool pybuggy init` (kind `web` or `both`; the command copies the web runtime
   documentation and registers the `pybuggy-web` key in `.goga/config.yml`), and stop.

2. Read the file in full. The file corresponds to the usage key `pybuggy-web`.

3. If `$ARGUMENTS` is passed (a theme: `web` or another), use only the parts relevant to the theme; otherwise use the
   entire file.

4. Apply the read content to the context of the calling skill. Web runtime surface:

    - The `web` fixture — activated by the document `.goga/tools/pybuggy/web.yml`.
    - Steps: `web.step(sentence)` — an action step; `web.expect(sentence)` — a check step (polling until the condition
      is true); `web.group(...)` — the block for the steps of one work context (a widget, a dialog, a form, an entity):
      group as much as possible, checks included, with no step-count limit; inside the block the steps go through the
      group object (`g.step` / `g.expect`); the group prompt names the context and the goal, reaches every generation
      request of the group's steps, and the group is healed as a whole (diagnosis across all
      steps, regeneration of the row); `run_on_page(...)`.
    - Page objects: `BasePage(web, path)` — a subclass per page; the fixture `page_<name>` binds the path at
      construction and **returns the page instance** — the object the test receives as its parameter. The page object is
      **callable** (`__call__`): the activation call `page_<name>()` opens the page (one action step carrying the full
      URL composed from the top-level `base_url`) and returns the instance; `with page_<name>() as page:` scopes the work on the
      opened page. A path may carry `:name` route tokens (`page_product` binds `/catalog/:id/detail`,
      `page_search` — `/catalog/:shard/search.aspx`) — the page is templated, and the activation takes one flat
      `params=` mapping, the mirror of the api kind (`endpoint(params={":id": "42", "q": "x"})` ↔
      `with page_<name>(params={":shard": 0, "search": "ноутбук"}) as page:`): the `:`-keys fill the path tokens,
      the rest form the query string, percent-encoded by the runtime. `url_for(params={...})` renders the canonical
      percent-encoded address (UTF-8, spaces → `+`, `&`/`=`/`#` escaped); `url` raises before the first activation
      of a templated page.
      How the activation step is generated (runtime mechanics — the agent never writes this sentence):
      a parameterized activation's step is generated in the dynamic form (`Open {% dynamic vars.url %}`) —
      one cache entry for any values; a static page's activation step is composed by the runtime from
      `base_url` and the bound path at the call.
      Authoring rule: a Routine's navigation sentence names the page by its §2 route — "Open the
      `/catalog/:id/detail` page" — and materializes as that activation; the tested site's full URL is
      never written into a sentence (external pages only), and a concrete instance path where §2 carries
      a route is a finding.
      Reached by: a page the routine ARRIVES at by an interaction (§2 "Reached by" lists the interaction —
      fill + Enter, click a card) is used without activation in that routine — the page is already open; a
      routine that STARTS on the page activates it (with its `params` when templated).
      The `page.step/expect/group` surface is proxied (the same sentences and keyword-only parameters as
      the runtime's); generate the skeleton with `goga tool pybuggy page generate <path> <name>` — the site root too:
      `page generate / <name>` binds `/` and its activation opens the base URL verbatim; `pages/` fixtures are
      picked up automatically.
    - **Call protocol: activation first, then methods.** A page method (`page.<method>(<arguments>)`) never navigates — its
      sentences run on the page currently open in the test's single-page session, so the navigation/activation step
      precedes the method calls; a method call is not a group member — it stays outside group blocks. Inside a method
      the surface is the instance's own: `self.step(...)` /
      `self.expect(...)` / `with self.group(...) as g:` with `g.step` / `g.expect`.
    - Variable capture: the `{% var <name> %}` marker inside a step sentence captures a value from the page; a
      captured value is referenced in subsequent sentences (steps and checks) in either of two forms —
      `{{ <name> }}` (static: the value is rendered into the sentence and its cache address, each value its own
      cache entry) or `{% dynamic <name> %}` (dynamic: the value resolves at every execution, the sentence keeps
      one cache entry for any value). Sentences are string literals: `{{ … }}` / `{{ vars.<name> }}` / `{% var %}` /
      `{% dynamic %}` / `{% static %}` are engine markers passed verbatim; a Python value enters a step only via
      the `vars={...}` kwarg (separate namespaces: `{{ name }}` — memory, `{{ vars.name }}` — call inputs), in the
      same two forms — `{{ vars.name }}` or `{% dynamic vars.name %}`. Capture is only for page dynamics (values
      unknown at test-writing time); static literals are written without markers.
    - Dynamic inputs: `vars=` accepts values of any type; a callable input runs once per execution of the step (a
      one-time code, a value read from env at execution) — the runtime never writes the resolved value into a
      request or a log record; the error text of a failed comparison may quote it.
    - Page-object methods may take arguments: an argument enters the method's sentences as a step input (`vars=`)
      in either form — the dynamic one keeps one shared cache entry for every value, the static one gives each
      value its own entry; capture markers inside a method read and save the vars of the calling test.
    - Page addressing: a page of the site under test is opened only through its page object's activation — the
      fixture binds the path (with `:name` route tokens) and the runtime composes the URL from the top-level
      `base_url` (switching environments means switching the key plus one run without `--strict-mode`); a
      navigation sentence names the page by its §2 route and materializes as that activation (never a URL typed
      into the sentence); a page the routine arrives at by an interaction is used without activation; for
      external pages (a foreign origin), the full URL in the step sentence.
    - One step = one action.
    - The step cache is committed to the repository; the cache location is resolved automatically by call site: an
      inline step of a test — `tests/…/.cache/<module>/<test_name>/`; a step from a page-object method (the activation
      call included) — the shared cache `pages/.cache/<page>/<method>/` of that method: the step binds to the method, so
      the same sentence of two methods is two entries.
    - Modes: `--strict-mode` (0 LLM calls, cache-miss = failure; for CI and repeat runs); `--interactive` (interactive
      step healing); `--browser-endpoint ws://…|http://…`.

   Rules for applying the reference:

    - **Secrets in step sentences are forbidden** (everything reaches the provider prompt and the repository).
    - Use only the file's actual content as the source — do not invent API details.
    - Do not retell the file verbatim — give an applicable reference.

5. Provide the file path so the caller can read the full details if needed.
