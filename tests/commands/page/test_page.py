"""Contract and logic tests for run_page_generate / page_generate_cmd handler."""

import re
from pathlib import Path
from typing import Optional

import click
import pytest
from goga_tool_pybuggy.commands.page import page_generate_cmd, render_page_module, run_page_generate

# Contract tests -------------------------------------------------------------


def test_run_page_generate_importable_and_signature() -> None:
    """run_page_generate should be importable with signature (path, name, force) and no ctx."""
    params = run_page_generate.__code__.co_varnames[: run_page_generate.__code__.co_argcount]

    assert {"path", "name", "force"} <= set(params)
    assert "ctx" not in params


def test_render_page_module_importable_and_signature() -> None:
    """render_page_module should be importable from the cell facade with (path, class_name, fixture_name)."""
    assert render_page_module.__code__.co_argcount == 3
    assert render_page_module.__code__.co_varnames[:3] == ("path", "class_name", "fixture_name")
    assert render_page_module.__code__.co_kwonlyargcount == 0
    assert render_page_module.__annotations__["return"] is str


def test_page_generate_cmd_is_click_command() -> None:
    """page_generate_cmd is a Click command 'generate' with path/name arguments and a force flag."""
    assert page_generate_cmd.name == "generate"

    param_names = {p.name for p in page_generate_cmd.params}
    assert {"path", "name", "force"} <= param_names
    assert "ctx" not in param_names

    all_opts = {opt for p in page_generate_cmd.params for opt in p.opts}
    assert "--force" in all_opts

    # path is a required positional, name an optional one
    path_arg = next(p for p in page_generate_cmd.params if p.name == "path")
    name_arg = next(p for p in page_generate_cmd.params if p.name == "name")
    assert isinstance(path_arg, click.Argument)
    assert path_arg.required is True
    assert isinstance(name_arg, click.Argument)
    assert name_arg.required is False


def test_page_generate_cmd_force_help_names_artifact_set() -> None:
    """The -f/--force help names the page-object module and the create-only marker rule."""
    force_opt = next(p for p in page_generate_cmd.params if p.name == "force")
    assert isinstance(force_opt, click.Option)

    assert "page-object module" in force_opt.help
    assert "__init__.py markers are created only when missing" in force_opt.help


# Renderer tests -------------------------------------------------------------


def test_render_page_module_login() -> None:
    """The fixed-shape module: imports, the behavior-stub class, the fixture binding the path."""
    module = render_page_module("/login", "LoginPage", "page_login")

    assert module == (
        "import pytest\n"
        "\n"
        "from goga_tool_pybuggy.web import BasePage\n"
        "from prettyplay import PrettyPlay\n"
        "\n"
        "\n"
        "class LoginPage(BasePage):\n"
        "    pass\n"
        "\n"
        "\n"
        '@pytest.fixture(scope="function")\n'
        "def page_login(web: PrettyPlay) -> LoginPage:\n"
        '    return LoginPage(web, "/login")\n'
    )


def test_render_page_module_root() -> None:
    """The site root binds the root path "/" — BasePage.url answers the base URL verbatim for it."""
    module = render_page_module("/", "HomePage", "page_home")

    assert "class HomePage(BasePage):" in module
    assert "def page_home(web: PrettyPlay) -> HomePage:" in module
    assert 'return HomePage(web, "/")' in module
    compile(module, "home_page.py", "exec")


def test_render_page_module_deterministic() -> None:
    """Identical input yields identical output — no timestamps, no formatter runs."""
    assert render_page_module("/login", "LoginPage", "page_login") == render_page_module(
        "/login", "LoginPage", "page_login"
    )


def test_render_page_module_quotes_path_with_special_characters() -> None:
    """A path carrying a single quote stays a valid double-quoted literal (no double quote inside)."""
    module = render_page_module("/o'brien", "BrienPage", "page_brien")

    assert 'return BrienPage(web, "/o\'brien")' in module
    compile(module, "brien_page.py", "exec")


@pytest.mark.parametrize("path", ['/cat"a', "/cat\"a'b", '/a"b/:id'])
def test_render_page_module_double_quote_falls_back_to_repr(path: str) -> None:
    """A path carrying a double quote renders through the escaped repr literal — the module still compiles
    and the fixture line carries the path verbatim."""
    module = render_page_module(path, "QuotedPage", "page_quoted")

    assert f"return QuotedPage(web, {path!r})" in module
    compile(module, "quoted_page.py", "exec")


def test_render_page_module_route_template() -> None:
    """A route template binds verbatim — the :name tokens are ordinary characters of the string
    literal and the construction line stays two-argument: the values come at the activation call."""
    module = render_page_module("/catalog/:shard/search.aspx", "SearchPage", "page_search")

    assert module == (
        "import pytest\n"
        "\n"
        "from goga_tool_pybuggy.web import BasePage\n"
        "from prettyplay import PrettyPlay\n"
        "\n"
        "\n"
        "class SearchPage(BasePage):\n"
        "    pass\n"
        "\n"
        "\n"
        '@pytest.fixture(scope="function")\n'
        "def page_search(web: PrettyPlay) -> SearchPage:\n"
        '    return SearchPage(web, "/catalog/:shard/search.aspx")\n'
    )
    compile(module, "search_page.py", "exec")


# Handler logic tests --------------------------------------------------------


def test_run_page_generate_writes_module_and_markers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A deep path maps to nested directories, the last segment naming the module."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/admin/api/v1/mocks")

    module_file = tmp_path / "pages" / "admin" / "api" / "v1" / "mocks_page.py"
    text = module_file.read_text(encoding="utf-8")
    assert "class MocksPage(BasePage):" in text
    assert "def page_admin_api_v1_mocks(" in text
    assert 'return MocksPage(web, "/admin/api/v1/mocks")' in text

    # Empty __init__.py markers on every directory of the module path
    for marker in (
        tmp_path / "pages" / "__init__.py",
        tmp_path / "pages" / "admin" / "__init__.py",
        tmp_path / "pages" / "admin" / "api" / "__init__.py",
        tmp_path / "pages" / "admin" / "api" / "v1" / "__init__.py",
    ):
        assert marker.exists()
        assert marker.read_text(encoding="utf-8") == ""


def test_run_page_generate_with_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An explicit name drives the fixture and the class; a single-segment path writes at the root."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/login", "login")

    module = (tmp_path / "pages" / "login_page.py").read_text(encoding="utf-8")
    assert "class LoginPage(BasePage):" in module
    assert "def page_login(" in module
    assert (tmp_path / "pages" / "__init__.py").exists()


def test_run_page_generate_snake_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A snake_case name camel-cases the class and keeps the file slug verbatim."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/login", "user_profile")

    module = (tmp_path / "pages" / "user_profile_page.py").read_text(encoding="utf-8")
    assert "class UserProfilePage(BasePage):" in module
    assert "def page_user_profile(" in module


def test_run_page_generate_name_replaces_last_segment_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With a name, the last path segment still becomes the directory part, not the file name."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/admin/login", "auth")

    module = tmp_path / "pages" / "admin" / "auth_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class AuthPage(BasePage):" in text
    assert "def page_auth(" in text
    assert 'return AuthPage(web, "/admin/login")' in text


def test_run_page_generate_trailing_slash_path_collapses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Empty segments drop: '/login/' behaves exactly like '/login'."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/login/")

    assert (tmp_path / "pages" / "login_page.py").exists()


@pytest.mark.parametrize("path", ["login", ""])
def test_run_page_generate_rejects_invalid_path(path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A path without a leading slash fails and writes nothing."""
    monkeypatch.chdir(tmp_path)

    with pytest.raises(click.ClickException, match="path must start with '/'"):
        run_page_generate(path)

    assert not (tmp_path / "pages").exists()


@pytest.mark.parametrize("path", ["/", "//"])
def test_run_page_generate_rejects_root_without_name(
    path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The bare root has no segment to derive the names from — without a name it fails and writes nothing."""
    monkeypatch.chdir(tmp_path)

    with pytest.raises(click.ClickException, match=r"no non-empty segment.*the site root takes a name"):
        run_page_generate(path)

    assert not (tmp_path / "pages").exists()


@pytest.mark.parametrize("path", ["/", "//"])
def test_run_page_generate_root_with_name_binds_the_root_path(
    path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The site root is a page object: the name is the stem, the module lands at the pages/ root,
    and the fixture binds the root path "/" — the activation opens the base URL verbatim."""
    monkeypatch.chdir(tmp_path)

    run_page_generate(path, "home")

    module = tmp_path / "pages" / "home_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class HomePage(BasePage):" in text
    assert "def page_home(" in text
    assert 'return HomePage(web, "/")' in text
    compile(text, "home_page.py", "exec")
    assert (tmp_path / "pages" / "__init__.py").exists()


def test_run_page_generate_root_rejects_blank_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The root's mandatory name is judged by the same blank rule as any other name."""
    monkeypatch.chdir(tmp_path)

    with pytest.raises(click.ClickException, match="name must not be blank"):
        run_page_generate("/", "   ")

    assert not (tmp_path / "pages").exists()


def test_run_page_generate_root_is_idempotent_and_forceable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The root module follows the same skip/force rule as any page module."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/", "home")
    target = tmp_path / "pages" / "home_page.py"
    target.write_text("STALE\n", encoding="utf-8")

    run_page_generate("/", "home")
    assert target.read_text(encoding="utf-8") == "STALE\n"

    run_page_generate("/", "home", force=True)
    assert "class HomePage(BasePage):" in target.read_text(encoding="utf-8")


def _directories(root: Path) -> set[Path]:
    """The set of directories under ``root``, relative to it — the layout footprint of a run."""
    return {path.relative_to(root) for path in root.rglob("*") if path.is_dir()}


def test_run_page_generate_template_with_name_keeps_placeholder_out_of_directories(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A placeholder is a parameter slot, not a directory: '/catalog/:id/detail' + 'product' lands
    under pages/catalog/ and the construction line binds the template verbatim."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/catalog/:id/detail", "product")

    module = tmp_path / "pages" / "catalog" / "product_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class ProductPage(BasePage):" in text
    assert "def page_product(" in text
    assert 'return ProductPage(web, "/catalog/:id/detail")' in text
    compile(text, "product_page.py", "exec")

    # The placeholder became no directory — sanitized or otherwise; the markers cover the real ones
    assert _directories(tmp_path) == {Path("pages"), Path("pages/catalog")}
    assert (tmp_path / "pages" / "__init__.py").exists()
    assert (tmp_path / "pages" / "catalog" / "__init__.py").exists()


def test_run_page_generate_template_without_name_derives_from_static_segments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without a name the stem is the last segment and the fixture joins the non-placeholder
    segments: '/catalog/:id/detail' is DetailPage / page_catalog_detail — the placeholder excluded."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/catalog/:id/detail")

    module = tmp_path / "pages" / "catalog" / "detail_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class DetailPage(BasePage):" in text
    assert "def page_catalog_detail(" in text
    assert 'return DetailPage(web, "/catalog/:id/detail")' in text
    compile(text, "detail_page.py", "exec")
    assert _directories(tmp_path) == {Path("pages"), Path("pages/catalog")}


def test_run_page_generate_search_example_with_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The contract example: '/catalog/:shard/search.aspx' + 'search' lands under pages/catalog/ as
    SearchPage / page_search, the construction line verbatim — the :shard placeholder makes no
    directory and the query stays out of the address (it belongs to the activation call)."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/catalog/:shard/search.aspx", "search")

    module = tmp_path / "pages" / "catalog" / "search_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class SearchPage(BasePage):" in text
    assert "def page_search(" in text
    assert 'return SearchPage(web, "/catalog/:shard/search.aspx")' in text
    assert "params=" not in text
    compile(text, "search_page.py", "exec")
    assert _directories(tmp_path) == {Path("pages"), Path("pages/catalog")}
    assert (tmp_path / "pages" / "catalog" / "__init__.py").exists()


def test_run_page_generate_search_example_without_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a name the stem is the last segment — 'search.aspx' sanitized to search_aspx — the
    directories are the non-placeholder segments minus the last and the fixture joins the
    non-placeholder segments: '/catalog/:shard/search.aspx' is SearchAspxPage /
    page_catalog_search_aspx under pages/catalog/."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/catalog/:shard/search.aspx")

    module = tmp_path / "pages" / "catalog" / "search_aspx_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class SearchAspxPage(BasePage):" in text
    assert "def page_catalog_search_aspx(" in text
    assert 'return SearchAspxPage(web, "/catalog/:shard/search.aspx")' in text
    compile(text, "search_aspx_page.py", "exec")
    assert _directories(tmp_path) == {Path("pages"), Path("pages/catalog")}


@pytest.mark.parametrize("path", ["/catalog/:id", "/catalog/:id/"])
def test_run_page_generate_template_closing_placeholder_with_name(
    path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A closing placeholder is replaced by the name; a trailing slash drops as for any path."""
    monkeypatch.chdir(tmp_path)

    run_page_generate(path, "product")

    module = tmp_path / "pages" / "catalog" / "product_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class ProductPage(BasePage):" in text
    assert "def page_product(" in text
    assert f'return ProductPage(web, "{path}")' in text
    compile(text, "product_page.py", "exec")
    assert _directories(tmp_path) == {Path("pages"), Path("pages/catalog")}


@pytest.mark.parametrize("placeholder", [":id", ":_id", ":Id9", ":a_b_c", ":orderID"])
def test_run_page_generate_placeholder_shape(placeholder: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A placeholder is a whole segment — a colon plus an identifier; every such shape is a slot,
    the api kind's route form (the case is preserved, as endpoint generate keeps it)."""
    monkeypatch.chdir(tmp_path)

    run_page_generate(f"/x/{placeholder}/y", "n")

    assert (tmp_path / "pages" / "x" / "n_page.py").exists()
    assert _directories(tmp_path) == {Path("pages"), Path("pages/x")}


def test_run_page_generate_template_deep_with_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A deep template: the directories are the non-placeholder segments minus the last one and the
    stem is the name — pages/admin/api/v1/items/<name>_page.py, never an :item_id directory."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/admin/api/v1/items/:item_id/edit", "item_edit")

    module = tmp_path / "pages" / "admin" / "api" / "v1" / "items" / "item_edit_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class ItemEditPage(BasePage):" in text
    assert "def page_item_edit(" in text
    assert 'return ItemEditPage(web, "/admin/api/v1/items/:item_id/edit")' in text
    compile(text, "item_edit_page.py", "exec")
    assert _directories(tmp_path) == {
        Path("pages"),
        Path("pages/admin"),
        Path("pages/admin/api"),
        Path("pages/admin/api/v1"),
        Path("pages/admin/api/v1/items"),
    }
    assert (tmp_path / "pages" / "admin" / "api" / "v1" / "items" / "__init__.py").exists()


def test_run_page_generate_template_deep_without_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a name the deep template derives from the static segments only: the stem is 'edit',
    the fixture page_admin_api_v1_items_edit — :item_id joins neither."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/admin/api/v1/items/:item_id/edit")

    module = tmp_path / "pages" / "admin" / "api" / "v1" / "items" / "edit_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class EditPage(BasePage):" in text
    assert "def page_admin_api_v1_items_edit(" in text
    assert 'return EditPage(web, "/admin/api/v1/items/:item_id/edit")' in text
    compile(text, "edit_page.py", "exec")


def test_run_page_generate_template_is_idempotent_and_forceable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A templated page module follows the same skip/force rule as any page module."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/catalog/:id/detail", "product")
    target = tmp_path / "pages" / "catalog" / "product_page.py"
    target.write_text("STALE\n", encoding="utf-8")

    run_page_generate("/catalog/:id/detail", "product")
    assert target.read_text(encoding="utf-8") == "STALE\n"

    run_page_generate("/catalog/:id/detail", "product", force=True)
    assert 'return ProductPage(web, "/catalog/:id/detail")' in target.read_text(encoding="utf-8")
    assert _directories(tmp_path) == {Path("pages"), Path("pages/catalog")}


@pytest.mark.parametrize("path", ["/users/:id", "/catalog/:id/", "/:id"])
def test_run_page_generate_rejects_closing_placeholder_without_name(
    path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A closing placeholder has no stem to derive the names from — without a name it fails and
    writes nothing."""
    monkeypatch.chdir(tmp_path)

    with pytest.raises(
        click.ClickException, match=r"last path segment is a placeholder.*give a name: page generate <path> <name>"
    ):
        run_page_generate(path)

    assert not (tmp_path / "pages").exists()


# The exact rejection texts of the address rules, composed here the way the handler composes them —
# the long ones through small helpers so a table row stays readable.
_PLACEHOLDER_RULE = (
    "a route parameter is a whole segment of the form :name "
    "(a letter or an underscore, then letters, digits or underscores)"
)
_QUERY_RULE = (
    "query parameters are not part of the page address — pass them at the activation call: page_<name>(params={...})"
)
_BRACE_RULE = (
    "braces are not part of a page address; a route parameter is a whole segment of the form :name, "
    "e.g. /catalog/:id/detail"
)


def _brace(path: str) -> str:
    """The rejection of a brace anywhere in the address."""
    return f"path carries a brace: {path!r} — {_BRACE_RULE}"


def _fragment(path: str) -> str:
    """The rejection of a '#' anywhere in the address."""
    return f"path carries a '#' fragment: {path!r} — a page address is a path; fragments are out of scope"


def _query(path: str) -> str:
    """The rejection of a '?' anywhere in the address."""
    return f"path carries a '?': {path!r} — {_QUERY_RULE}"


def _malformed_placeholder(segment: str, path: str) -> str:
    """The rejection of a colon that does not start a whole-segment :name placeholder."""
    return f"path placeholder is malformed: {segment!r} in {path!r} — {_PLACEHOLDER_RULE}"


def _assert_rejected_before_write(path: str, message: str, names: tuple[Optional[str], ...]) -> None:
    """The handler rejects ``path`` with exactly ``message`` for every name in ``names``, and leaves
    no pages/ tree behind (the cwd is the tmp_path the caller chdir'ed into)."""
    for name in names:
        with pytest.raises(click.ClickException, match=re.escape(message)) as excinfo:
            run_page_generate(path, name)

        assert excinfo.value.format_message() == message
        assert not (Path.cwd() / "pages").exists()


@pytest.mark.parametrize(
    "path",
    [
        "/catalog/{id}/detail",  # the OpenAPI form — endpoint generate converts it for the api kind
        "/catalog/{id}",  # a closing one
        "/{id}",  # the only segment
        "/cat{a/x",  # a brace inside a plain segment
        "/catalog/{{id}}/detail",  # doubled braces
        "/catalog/{9a}/detail",  # a leading digit
        "/catalog/id}",  # unbalanced — no opening brace
        "/catalog/{id",  # unbalanced — no closing brace
    ],
)
def test_run_page_generate_rejects_braces(path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Any brace anywhere is the OpenAPI habit, not a page address: the rejection names the :name
    form, fires with or without a name, and writes nothing."""
    monkeypatch.chdir(tmp_path)

    _assert_rejected_before_write(path, _brace(path), (None, "product"))


@pytest.mark.parametrize(
    "path",
    [
        "/catalog?search=x",  # a plain query
        "/catalog/:shard/search.aspx?search=x",  # behind a template too
        "/catalog?",  # a bare '?'
        "/?q=1",  # behind the root too
    ],
)
def test_run_page_generate_rejects_query_in_path(path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The query is not part of the address — it is passed at the activation call: a '?' anywhere
    rejects before any write, with or without a name, whatever else the path carries."""
    monkeypatch.chdir(tmp_path)

    _assert_rejected_before_write(path, _query(path), (None, "product"))


@pytest.mark.parametrize(
    "path",
    [
        "/catalog#frag",
        "/catalog/:id#frag",  # behind a template too
        "/catalog?x#frag",  # the fragment is checked before the query
    ],
)
def test_run_page_generate_rejects_fragment(path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A '#' anywhere is a rejected input, never a silent truncation of the address."""
    monkeypatch.chdir(tmp_path)

    _assert_rejected_before_write(path, _fragment(path), (None, "product"))


@pytest.mark.parametrize(
    ("path", "offending"),
    [
        ("/x/:", ":"),  # a lone colon
        ("/a:b", "a:b"),  # a colon inside a plain segment
        ("/:9a", ":9a"),  # a leading digit is not an identifier — a closing slot without a name too
        ("/catalog/::id/detail", "::id"),  # a doubled colon
        ("/catalog/:id:x/detail", ":id:x"),  # two colons in one segment
        ("/catalog/id:/detail", "id:"),  # a trailing colon
        ("/catalog/:id x/detail", ":id x"),  # a space is not an identifier
    ],
)
def test_run_page_generate_rejects_malformed_placeholder(
    path: str, offending: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A colon that does not start a whole-segment :name placeholder is a typo of the form: the
    rejection names the offending segment, fires with or without a name, and writes nothing."""
    monkeypatch.chdir(tmp_path)

    _assert_rejected_before_write(path, _malformed_placeholder(offending, path), (None, "product"))


def test_run_page_generate_address_rejections_precede_the_placeholder_rules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The address-level rejections come first: a query or a brace behind a closing placeholder is
    the address's rejection, not the ask for a name — nothing is written either way."""
    monkeypatch.chdir(tmp_path)

    with pytest.raises(click.ClickException, match=re.escape(_query("/users/:id?x=1"))):
        run_page_generate("/users/:id?x=1")

    with pytest.raises(click.ClickException, match=re.escape(_brace("/users/{id}"))):
        run_page_generate("/users/{id}")

    with pytest.raises(click.ClickException, match=re.escape(_fragment("/users/:id#x"))):
        run_page_generate("/users/:id#x")

    assert not (tmp_path / "pages").exists()


def test_run_page_generate_rejects_blank_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A blank name fails and writes nothing — the rejection precedes any disk change."""
    monkeypatch.chdir(tmp_path)

    with pytest.raises(click.ClickException, match="name must not be blank"):
        run_page_generate("/login", "   ")

    assert not (tmp_path / "pages").exists()


def test_run_page_generate_sanitizes_segments_and_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Non-word characters become underscores in every derived name and directory."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/v1.0/settings", "my-page")

    module = tmp_path / "pages" / "v1_0" / "my_page_page.py"
    assert module.exists()
    text = module.read_text(encoding="utf-8")
    assert "class MyPagePage(BasePage):" in text
    assert "def page_my_page(" in text
    compile(text, "my_page_page.py", "exec")


def test_run_page_generate_leading_digit_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A leading-digit name keeps the sanitization underscore through the class stem."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/login", "2fa")

    text = (tmp_path / "pages" / "_2fa_page.py").read_text(encoding="utf-8")
    assert "class _2faPage(BasePage):" in text
    assert "def page__2fa(" in text
    compile(text, "_2fa_page.py", "exec")


def test_run_page_generate_idempotent_skips_existing_without_force(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """Without force an existing module is silently preserved."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/login", "login")
    target = tmp_path / "pages" / "login_page.py"
    target.write_text("STALE\n", encoding="utf-8")

    run_page_generate("/login", "login")

    assert target.read_text(encoding="utf-8") == "STALE\n"
    assert capsys.readouterr().out == ""


def test_run_page_generate_force_overwrites_module(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With force the module regenerates over an existing file."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/login", "login")
    (tmp_path / "pages" / "login_page.py").write_text("STALE\n", encoding="utf-8")

    run_page_generate("/login", "login", force=True)

    text = (tmp_path / "pages" / "login_page.py").read_text(encoding="utf-8")
    assert "class LoginPage(BasePage):" in text


def test_run_page_generate_markers_never_overwritten_even_with_force(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A consumer-owned __init__.py marker survives both a plain and a forced rerun."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/admin/login")
    marker = tmp_path / "pages" / "admin" / "__init__.py"
    marker.write_text("from .auth_page import page_auth  # consumer re-export\n", encoding="utf-8")

    run_page_generate("/admin/login", "auth")
    assert "consumer re-export" in marker.read_text(encoding="utf-8")

    run_page_generate("/admin/login", "auth", force=True)
    assert "consumer re-export" in marker.read_text(encoding="utf-8")


def test_run_page_generate_module_is_valid_python(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The written module compiles."""
    monkeypatch.chdir(tmp_path)

    run_page_generate("/admin/api/v1/mocks")

    compile(
        (tmp_path / "pages" / "admin" / "api" / "v1" / "mocks_page.py").read_text(encoding="utf-8"),
        "mocks_page.py",
        "exec",
    )


# Click wrapper tests --------------------------------------------------------


def test_page_generate_cmd_binds_path_name_and_force(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The wrapper binds PATH, the optional NAME and -f/--force onto run_page_generate."""
    from click.testing import CliRunner

    monkeypatch.chdir(tmp_path)

    captured: dict = {}

    def fake_run_page_generate(path, name, force):
        captured["path"] = path
        captured["name"] = name
        captured["force"] = force

    monkeypatch.setattr("goga_tool_pybuggy.commands.page.page.run_page_generate", fake_run_page_generate)

    result = CliRunner().invoke(page_generate_cmd, ["/login", "login", "-f"])

    assert result.exit_code == 0
    assert captured == {"path": "/login", "name": "login", "force": True}

    # Without NAME and the flag the optionals resolve to None/False
    captured.clear()
    result = CliRunner().invoke(page_generate_cmd, ["/x"])

    assert result.exit_code == 0
    assert captured == {"path": "/x", "name": None, "force": False}

    # The bare root binds like any path — the name rides through unchanged
    captured.clear()
    result = CliRunner().invoke(page_generate_cmd, ["/", "home"])

    assert result.exit_code == 0
    assert captured == {"path": "/", "name": "home", "force": False}


def test_page_generate_cmd_route_template(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The ':name' tokens ride through Click untouched: a rejected path exits non-zero with the
    rejection on the console and writes nothing; a valid one scaffolds the module."""
    from click.testing import CliRunner

    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(page_generate_cmd, ["/users/:id"])

    assert result.exit_code == 1
    assert "the last path segment is a placeholder — give a name: page generate <path> <name>" in result.output
    assert not (tmp_path / "pages").exists()

    result = CliRunner().invoke(page_generate_cmd, ["/catalog/{id}/detail", "product"])

    assert result.exit_code == 1
    assert _brace("/catalog/{id}/detail") in result.output
    assert not (tmp_path / "pages").exists()

    result = CliRunner().invoke(page_generate_cmd, ["/x/:"])

    assert result.exit_code == 1
    assert _malformed_placeholder(":", "/x/:") in result.output
    assert not (tmp_path / "pages").exists()

    result = CliRunner().invoke(page_generate_cmd, ["/catalog/:id/detail", "product"])

    assert result.exit_code == 0
    module = (tmp_path / "pages" / "catalog" / "product_page.py").read_text(encoding="utf-8")
    assert 'return ProductPage(web, "/catalog/:id/detail")' in module


def test_page_generate_cmd_rejects_query_in_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A '?…' address is a rejection on the console — the query belongs to the activation call —
    and nothing is written; the same address without the query scaffolds the module."""
    from click.testing import CliRunner

    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(page_generate_cmd, ["/catalog/:shard/search.aspx?search=x", "search"])

    assert result.exit_code == 1
    assert _QUERY_RULE in result.output
    assert not (tmp_path / "pages").exists()

    result = CliRunner().invoke(page_generate_cmd, ["/catalog/:shard/search.aspx", "search"])

    assert result.exit_code == 0
    module = (tmp_path / "pages" / "catalog" / "search_page.py").read_text(encoding="utf-8")
    assert 'return SearchPage(web, "/catalog/:shard/search.aspx")' in module
