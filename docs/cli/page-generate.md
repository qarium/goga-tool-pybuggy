# CLI — `goga tool pybuggy page generate`

Scaffolds a page-object module for the web test kind: a `BasePage` subclass plus its
function-scoped pytest fixture binding the page's address at construction, under `pages/` of the
current working directory — the web counterpart of [endpoint generate](generate.md).

```bash
goga tool pybuggy page generate /admin/api/v1/mocks
goga tool pybuggy page generate /login login
goga tool pybuggy page generate /login login -f
goga tool pybuggy page generate / home                                  # the site root — the name is mandatory
goga tool pybuggy page generate "/catalog/:shard/search.aspx" search     # a route template
```

## Options and arguments

| Element | Meaning |
|---------|---------|
| `path` (positional, required) | the tested-site page path; must start with `/`. A path with at least one non-empty segment names a page — `login` fails with `path must start with '/'`. The bare root (`/`, `//`) names the site root and **requires `name`** — without one it fails with `path carries no non-empty segment: … the site root takes a name`. A whole segment `:name` is a [route parameter](#route-templates); a `?` (query parameters are passed at the activation call), a `#` fragment and any brace are rejected |
| `name` (positional, optional) | the page name driving the fixture and class names; absent derives them from the path; a blank value fails with `name must not be blank`; mandatory for the site root and for a path ending with a route parameter — there is no last segment to derive the names from |
| `-f`, `--force` | overwrite an existing page-object module; `__init__.py` markers are created only when missing |

## Artifact tree

```
pages/__init__.py                       # empty package marker, created only when missing
pages/admin/__init__.py
pages/admin/api/__init__.py
pages/admin/api/v1/__init__.py
pages/admin/api/v1/mocks_page.py        # the page-object module
```

Directories come from the path segments minus the last one; the module file is
`<stem>_page.py` where the stem is the given `name` (whole) or the last path segment. Every
segment and the name are sanitized to a Python identifier segment (non-word characters become
`_`, a leading digit is prefixed with `_`) — every directory of the tree is importable and the
derived names never disagree. The generated fixture constructs the class with the verbatim input
path — never the sanitized segments, `:name` tokens included.

| Invocation | Module file | Fixture | Class |
|------------|-------------|---------|-------|
| `page generate /admin/api/v1/mocks` | `pages/admin/api/v1/mocks_page.py` | `page_admin_api_v1_mocks` | `MocksPage` |
| `page generate /login login` | `pages/login_page.py` | `page_login` | `LoginPage` |
| `page generate /admin/login auth` | `pages/admin/auth_page.py` | `page_auth` | `AuthPage` |
| `page generate /login user_profile` | `pages/user_profile_page.py` | `page_user_profile` | `UserProfilePage` |
| `page generate / home` | `pages/home_page.py` | `page_home` | `HomePage` |

## The site root

The root of the tested site is a page object like any other — the one a test opening the main
page activates. It is generated from the bare `/` with the name given explicitly:

```python
@pytest.fixture(scope="function")
def page_home(web: PrettyPlay) -> HomePage:
    return HomePage(web, "/")
```

The fixture binds the **root path `/`**: `BasePage.url` answers the declared base URL **verbatim**
for it — a trailing slash in the top-level `base_url` is significant (servers may answer 404 to
its slashed-off form), so the page never rewrites the declared base. The activation
`page_home()` opens the base URL composed from `base_url` at runtime; the address is never
typed into a step sentence, so switching the environment stays a change of `base_url`.

## Route templates

A path may carry **route parameters**: a whole segment of the form `:name` — a colon plus an
identifier (a letter or an underscore, then letters, digits or underscores) — is a placeholder,
and the page object describes every matching address at once. This is the same route form the
api kind uses: `endpoint generate` converts every OpenAPI `{param}` to `:param`, so a route
parameter is spelled alike in both test kinds. The generated fixture binds the template
**verbatim**:

```python
@pytest.fixture(scope="function")
def page_product(web: PrettyPlay) -> ProductPage:
    return ProductPage(web, "/catalog/:id/detail")
```

The runtime renders the template at the activation call, substituting every placeholder from the
`params` mapping keyed by the token as typed — `page_product(params={":id": 42})` (see
[Web — Tested-site pages](../web/index.md#tested-site-pages-basepage)). **Query parameters are
not part of the address**: they are passed at the same activation call —
`page_search(params={":shard": 0, "search": "ноутбук"})` — so a `?` in the path is rejected
with `path carries a '?': … — query parameters are not part of the page address — pass them at
the activation call: page_<name>(params={...})`.

The shape is strict: a segment is a placeholder **only** when the whole segment matches `:name`.
Any other colon in the path — a colon inside a plain segment (`/a:b`), a lone or trailing one
(`/x/:`, `/catalog/id:`), a doubled one (`/catalog/::id`), a non-identifier name (`/:9a`,
`/:id x`) — is a **malformed placeholder**: the command fails with
`path placeholder is malformed: ':9a' in '/:9a' — a route parameter is a whole segment of the
form :name (…)`. And braces are not part of a page address at all — `{id}` is OpenAPI's form,
which `endpoint generate` converts — so any `{` or `}` in the path fails with
`path carries a brace: '/catalog/{id}/detail' — braces are not part of a page address; a route
parameter is a whole segment of the form :name, e.g. /catalog/:id/detail`.

**Placeholders never become directories.** A parameter is not a package of its own: the runtime
substitutes a value per activation, while the module stays the single home of the page. The
directories come from the non-placeholder segments among all but the last segment, and a derived
(no-name) fixture name joins the non-placeholder segments only. The construction line still
carries the template as typed — never the sanitized segments.

| Invocation | Module file | Fixture | Class |
|------------|-------------|---------|-------|
| `page generate /catalog/:id/detail product` | `pages/catalog/product_page.py` | `page_product` | `ProductPage` |
| `page generate /catalog/:id/detail` | `pages/catalog/detail_page.py` | `page_catalog_detail` | `DetailPage` |
| `page generate "/catalog/:shard/search.aspx" search` | `pages/catalog/search_page.py` | `page_search` | `SearchPage` |
| `page generate "/catalog/:shard/search.aspx"` | `pages/catalog/search_aspx_page.py` | `page_catalog_search_aspx` | `SearchAspxPage` |
| `page generate /catalog/:id product` | `pages/catalog/product_page.py` | `page_product` | `ProductPage` |
| `page generate /admin/api/v1/items/:item_id/edit item_edit` | `pages/admin/api/v1/items/item_edit_page.py` | `page_item_edit` | `ItemEditPage` |

Without a `name` the stem is the **last** segment — so a path **ending** with a placeholder has
no stem to derive the module and the fixture name from, and takes a **mandatory `name`**, exactly
as the site root does.

| Case | Behavior |
|------|----------|
| a closing placeholder with a name (`/catalog/:id product`) | the name is the stem: `pages/catalog/product_page.py`, `page_product`, `ProductPage(web, "/catalog/:id")` |
| a closing placeholder without a name (`/users/:id`, `/:id`) | `the last path segment is a placeholder — give a name: page generate <path> <name>` |
| a colon outside a whole-segment placeholder (`/x/:`, `/a:b`, `/:9a`, `/catalog/::id`) | `path placeholder is malformed: … — a route parameter is a whole segment of the form :name (…)` |
| a brace anywhere (`/catalog/{id}/detail`, `/cat{a/x`) | `path carries a brace: … — braces are not part of a page address; a route parameter is a whole segment of the form :name, e.g. /catalog/:id/detail` |
| a query string in the path (`/catalog?sort=popular`, `/catalog/:shard/search.aspx?search=x`) | `path carries a '?': … — query parameters are not part of the page address — pass them at the activation call: page_<name>(params={...})` |
| trailing slash (`/catalog/:id/`) | empty segments drop — behaves exactly as `/catalog/:id` |

Every rejection happens before any write — a rejected path leaves no `pages/` tree behind.

## Contents of the page module

A fixed-shape literal — no formatter runs over it (the shape never varies):

```python
import pytest

from goga_tool_pybuggy.web import BasePage
from prettyplay import PrettyPlay


class LoginPage(BasePage):
    pass


@pytest.fixture(scope="function")
def page_login(web: PrettyPlay) -> LoginPage:
    return LoginPage(web, "/login")
```

The class carries behavior only — **the address lives in the fixture**, bound at construction.
The fixture requests the `web` runtime and builds the page; the activation call — `page_login()`
— opens the full URL and returns the page.

The generated subclass is the working form of a page object — it **inherits `BasePage`** and is
the place to **encapsulate the page's logic as methods** (closing a cookie banner, a form flow)
added by hand: a method runs its steps through the proxied surface (`self.step`,
`self()` to re-open), so the test reads as domain actions. The steps of one work context go
into a group — `with self.group("…") as g:` with `g.step` / `g.expect` (a `self.step` written
inside the block stays outside the group). See
[Web — Overview](../web/index.md#tested-site-pages-basepage).

## `--force` semantics

- Without `-f`: an existing module file is silently skipped (no console output); missing files
  and directories are created. The behavior is idempotent.
- With `-f`: the module file regenerates over an existing one.
- `__init__.py` markers are created only when missing and are **never overwritten — even with
  `-f`**: a consumer project may keep re-exports in its `pages/` package markers. This is the
  deliberate difference from [endpoint generate](generate.md#-force-semantics), whose flag
  regenerates the markers.

## Special cases

| Case | Behavior |
|------|----------|
| path without a leading slash (`login`, empty) | `path must start with '/': ...` |
| the bare root with a name (`/ home`, `// home`) | the site root page object: `pages/home_page.py`, `page_home`, `HomePage(web, "/")` |
| the bare root without a name (`/`, `//`) | `path carries no non-empty segment: ... — the site root takes a name: page generate / <name>` |
| trailing slash (`/login/`) | empty segments drop — behaves exactly as `/login` |
| blank name (`"   "`) | `name must not be blank` |
| non-word characters (`/v1.0/settings`, name `my-page`) | sanitized (`v1_0/`, `MyPagePage`, `page_my_page`); the fixture construction line keeps the verbatim path |
| leading digit (name `2fa`) | the underscore survives everywhere: `_2fa_page.py`, `page__2fa`, `_2faPage` |
| a path containing a quote | the literal renders escaped — the module always compiles |
| a `?` in the path (`/catalog?sort=popular`, `/catalog/:shard/search.aspx?search=x`, `/catalog?`) | `path carries a '?': '/catalog?sort=popular' — query parameters are not part of the page address — pass them at the activation call: page_<name>(params={...})` |
| a `#` fragment (`/catalog#frag`) | `path carries a '#' fragment: '/catalog#frag' — a page address is a path; fragments are out of scope` |
| a brace anywhere (`/catalog/{id}/detail`, `/cat{a/x`) | `path carries a brace: '/catalog/{id}/detail' — braces are not part of a page address; a route parameter is a whole segment of the form :name, e.g. /catalog/:id/detail` |
| a colon outside a whole-segment `:name` placeholder (`/x/:`, `/a:b`, `/:9a`) | `path placeholder is malformed: ':9a' in '/:9a' — a route parameter is a whole segment of the form :name (a letter or an underscore, then letters, digits or underscores)` |
| a closing placeholder without a name (`/users/:id`) | `the last path segment is a placeholder — give a name: page generate <path> <name>` |

Every rejection happens before any write — a rejected input leaves no `pages/` tree behind.

## Preconditions

- Only the current working directory is used: no spec, no `api.yml`, no `web.yml` — the path is
  the single input.
- The generated module imports `goga_tool_pybuggy.web` and `prettyplay` in the consumer project.
- The generated fixtures load automatically: `pages/` is the web kind's default fixture package —
  the web plugin discovers the modules at installation (no imports, no `loader:` section);
  `install(loaders=[])` disables the default.
