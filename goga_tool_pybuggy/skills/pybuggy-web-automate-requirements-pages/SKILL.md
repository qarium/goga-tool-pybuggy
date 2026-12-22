---
name: goga-tool-pybuggy-web-automate-requirements-pages
description: Binds the confirmed topic pages to page objects — derives each page's path against the site base URL, agrees the page names with the user (WAIT), scaffolds the modules via `goga tool pybuggy page generate` (pages/** — a BasePage subclass plus its page_<name> fixture), and produces the page-artifact registry for requirements §2
---

# Pybuggy Web Topic Requirements — Pages

## Identity

You bind the topic's confirmed pages to pybuggy page objects. For each page you:

- derive its path relative to the site base URL;
- agree on the page name with the user;
- generate the module with the command `goga tool pybuggy page generate`;
- record the artifacts.

The artifacts become the addressing for Routine navigation steps (the activation call `page_<name>()` —
with route parameters or query keys, `page_<name>(params={…})`):

- fixture `page_<name>`;
- class `<Name>Page`;
- module `pages/**`.

## Core Principle

- A page object is the only way to navigate to pages of the site under test — the site root included.
- The base URL lives in the top-level `base_url` key (web.yml); each page adds its own path.
- Derive the route only from the [EXPLORE_REPORT] dossier — its **Address** (the route as explore recorded it,
  `<name>` for a parameter); the final URL settles the origin and the observed instance values, never the shape.
  A route parameter is bound as a `:name` token in the path (the api kind's form — `/catalog/:id/detail`),
  never as one instance.
- The page name is the user's decision (the fixture and the class form a contract that Routines and cells reference).
- A page object carries a path with `:name` route tokens only — a query is never declared on it. The dossier's
  query keys are classified: **input keys** (the page is not the page without them — `search`, `category`,
  `sort`, `page`) are recorded as the page's **query parameters given per call** — a Routine passes them in
  its `params:` mapping (`Data:`) and so does the activation (`page_<name>(params={…})`), never as part of
  the page object; **noise keys** (tracking/session — `utm_*`, `ref`, `fbclid`, `gclid`, a session id) are
  stripped. The tested site's own query address is never a full URL in a step sentence.
- External pages (a different origin) never become page objects — their navigation stays a step proposal carrying
  the full URL (literal navigation — an external origin only). The site root does become one: a full URL typed
  into a step sentence hardcodes one environment and survives a `base_url` switch as a stale literal.

---

## Algorithm

### Step 1. Load context

1. [INTAKE_REPORT] — the top-level `base_url` from web.yml (verbatim, a Jinja2 template).
2. [EXPLORE_REPORT] — PAGE-<N> dossiers: the **Address** (the route as explore recorded it — `<name>`
   for a route parameter, e.g. `/catalog/<id>/detail`; with a query string — `path?key=<value>` and the
   class of each key: input or noise) with the final URLs after redirects, and the **Navigation**
   entries — not only the final URLs.
3. [ELABORATION_REPORT] — the confirmed set of pages (Page Purposes).

### Step 2. Derive the paths

For each confirmed PAGE-<N>, from its final URL, its Address (the route with `<name>` tokens) and its
Navigation entries:

1. **Origin check**: compare the origin of the final URL (scheme+host+port) with the origin of the site
   base URL. For a top-level `base_url` template without placeholders, compare directly; with placeholders,
   compare against the base of the environment the exploration ran in (the origin of the dossier's final
   URLs) and record the correspondence. A different origin means an **external page**: the page object
   does not apply, navigation is literal (the full URL goes into the step proposal).
2. **Path**: the dossier Address's path part, with a leading `/` (a parameter segment is still explore's
   `<name>` here — item 2a turns it into `:name`); the fragment (`#…`) and the
   **noise** query keys are stripped, the **input** keys are kept aside as the page's per-call list (item
   2c — they never enter the path). A path with no non-empty segment is the **site root** — still a page
   object: the CLI generates it from the bare `/` with the name given explicitly
   (`goga tool pybuggy page generate / <name>` — the name is mandatory, there is no last segment to
   derive it from); the fixture binds the root path `/`, and the activation opens the base URL verbatim
   (a trailing slash declared in `base_url` is significant). Never mark the root literal: its full URL
   in a step sentence hardcodes the environment.
2a. **Route parameters**: a path segment that explore recorded in the Address as `<name>` (an entity
   id / slug / shard — `/catalog/<id>/detail`) is a **parameter**: bind the route with a `:name` token (the
   api kind's form — a Python identifier; `<id>` → `:id`: `/catalog/:id/detail`), never one observed
   instance. The Address's `<name>` is the fact — several observed values (explore lists the ids it saw)
   confirm it, a single observed value does not make the segment a constant; a brace placeholder (`{…}`
   around the name) is never used.
2b. **Reached by**: from the dossier Navigation — `direct open` (the page renders on a direct
   navigation) and/or `interaction from PAGE-N by <action>` (fill + Enter, click a card) — record every
   way the dossier observed, both when both were seen. The value is a hint for the routines stage, not a
   verdict on the page: a Routine that **starts** on the page activates it, a Routine that **arrives** at it
   by an interaction does not.
2c. **Query parameters**: the input keys become the page's **query parameters given per call** — recorded
   as a list in the table (`search`, `sort`) and in §2 of the artifact; they are passed in `params` at the
   activation (`page_search(params={":shard": 0, "search": "ноутбук"})` — `:`-keys are path parameters,
   the rest the query string) and in a Routine's `params:` mapping (`Data:`) — never declared on the page
   object: not part of the path, not part of the fixture. A page whose bare path does not render it (the
   query is its input) is navigated **only with its `params`** — never by the path alone.
3. **Propose a name**: a short `snake_case` name from the page's purpose in the dossier (`login`,
   `catalog`, `checkout`); a single word is the best choice. The name drives the artifact naming:
   fixture `page_<name>`, class `<Name>Page`, module `pages/[<path segments except the
   last>]<name>_page.py` (without a name, the last path segment itself becomes the file stem:
   `/admin/api/v1/mocks` → `pages/admin/api/v1/mocks_page.py`; with name=`auth` for
   `/admin/login` → `pages/admin/auth_page.py`; the root `/` with name=`home` →
   `pages/home_page.py` — the name is the only source of the stem; a `:param` segment never becomes
   a directory: `/catalog/:id/detail` with name=`product` → `pages/catalog/product_page.py`).

### Step 3. WAIT — agree on the names

Show the entire table as text, then AskUserQuestion (one question, 2–4 options):

- **question**: "Page objects: <table>. Approve?"
- **options**: "Approve" / "Edit" (names, `:name` tokens, query keys — which — clarify in text) / "Exclude page"
  (no page object — only an external page then stays literal navigation; a page of the tested site is reached
  by an interaction instead; which — clarify).

Table: PAGE | route (`:name`) | query keys (per call; noise stripped: `<keys>` | none) | reached by | name |
fixture | class | module.

### Step 4. Generate the modules

From the target project root (the directory containing `.goga/`):

1. For each approved row, run `goga tool pybuggy page generate "<path>" <name>` (without `-f`) —
   quote the path for the shell; it is the route with its `:name` tokens and **no query string** — the
   query keys are not declared here (a `?` in the path, a `#`, braces — the CLI rejects); a `:param`
   segment never becomes a directory (`"/catalog/:id/detail" product` → `pages/catalog/product_page.py`;
   `"/catalog/:shard/search.aspx" search` → `pages/catalog/search_page.py`); the fixture binds the
   path verbatim. The site root is the bare `/` with its mandatory name —
   `page generate / home`.
2. An existing module is skipped silently — read it:
    - the fixture constructs the class with the same `:name` path (the route in the construction
      line; for the root — `/`) and no query declared on it, and the fixture and the class carry
      the expected names → "exists, valid" (the scenario methods inside are preserved — never
      touch them);
    - a mismatch (a different path/names — a concrete instance or a brace placeholder where the `:name`
      path is expected; a query declaration (`query=`) left on the class; a `?` in the path) —
      a warning in the report;
    - overwrite only on the user's explicit decision (`-f` erases the scenario methods).
3. Verify the artifacts on disk: the module file exists, `__init__.py` markers are present along the
   path, and the fixture/class match the table. Fixture loading is automatic: `pages/` is the default
   fixture package of the web kind (the web plugin discovers the modules itself; no `loader:`
   section is needed).

### Step 5. Produce the [PAGES_REPORT]

STOP if:

- the top-level `base_url` is not set or is empty — return to intake (the key is mandatory there);
- the CLI `goga tool pybuggy page generate` is unavailable or fails with a validation error;
- the user does not approve the names after edit iterations.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [PAGES_REPORT]

## Site Base URL

[the top-level base_url from web.yml, verbatim (the template); the origin of the explored environment: <scheme://host[:port]>]

## Page Objects

| PAGE   | Route (`:name`)             | Query keys (per call)                  | Reached by                                         | Name    | Fixture      | Class       | Module                        | Status                  |
|--------|-----------------------------|----------------------------------------|----------------------------------------------------|---------|--------------|-------------|-------------------------------|-------------------------|
| PAGE-1 | /login                      | none                                   | direct open                                        | login   | page_login   | LoginPage   | pages/login_page.py           | created / exists, valid |
| PAGE-2 | /catalog/:id/detail         | none                                   | interaction from PAGE-1 by click on a product card | product | page_product | ProductPage | pages/catalog/product_page.py | created                 |
| PAGE-3 | /catalog/:shard/search.aspx | `search`; noise stripped: `utm_source` | direct open                                        | search  | page_search  | SearchPage  | pages/catalog/search_page.py  | created                 |

[Confirmed page objects — the pages of the tested site only; an external page never gets a row here, it
lives in the Literal Navigation table. The status is the outcome of the generation step. A route is bound
verbatim — the fixture `page_<name>` constructs the class with its `:name` path
(`SearchPage(web, "/catalog/:shard/search.aspx")` — no query declared on the page object); the query
keys are given per call in `params` — a test activates it as `page_<name>(params={":id": …})`,
`page_search(params={":shard": 0, "search": "ноутбук"})`; a page the routine arrives at by an
interaction is not activated — it is already open.]

## Literal Navigation

| PAGE / URL | Reason                                      |
|------------|---------------------------------------------|
| https://…  | external origin                             |

[Pages and addresses without a page object — navigation by the full URL in the step proposal (an
external origin only — the reason is always `external origin`; never a page of the tested site, whatever
its query). Write `none` if there are none.]

## User Decision

[Approved / changed — state exactly what the user confirmed]

## Warnings

[Collisions with existing modules, overwrites, path/query oddities; a trailing-slash mismatch between
`base_url` and the site root's final URL (the activation opens the declared base verbatim — a server may
answer 404 to the other form). Write `none` if nothing.]
```
