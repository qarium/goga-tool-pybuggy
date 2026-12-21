# CLI — `goga tool pybuggy page generate`

Scaffolds a page-object module for the web test kind: a `BasePage` subclass plus its
function-scoped pytest fixture binding the page's address at construction, under `pages/` of the
current working directory — the web counterpart of [endpoint generate](generate.md).

```bash
goga tool pybuggy page generate /admin/api/v1/mocks
goga tool pybuggy page generate /login login
goga tool pybuggy page generate /login login -f
goga tool pybuggy page generate / home              # the site root — the name is mandatory
```

## Options and arguments

| Element | Meaning |
|---------|---------|
| `path` (positional, required) | the tested-site page path; must start with `/`. A path with at least one non-empty segment names a page — `login` fails with `path must start with '/'`. The bare root (`/`, `//`) names the site root and **requires `name`** — without one it fails with `path carries no non-empty segment: … the site root takes a name` |
| `name` (positional, optional) | the page name driving the fixture and class names; absent derives them from the path; a blank value fails with `name must not be blank`; mandatory for the site root — there is no last segment to derive the names from |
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
path — never the sanitized segments.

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

Every rejection happens before any write — a rejected input leaves no `pages/` tree behind.

## Preconditions

- Only the current working directory is used: no spec, no `api.yml`, no `web.yml` — the path is
  the single input.
- The generated module imports `goga_tool_pybuggy.web` and `prettyplay` in the consumer project.
- The generated fixtures load automatically: `pages/` is the web kind's default fixture package —
  the web plugin discovers the modules at installation (no imports, no `loader:` section);
  `install(loaders=[])` disables the default.
