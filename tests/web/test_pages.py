"""Tests for the `goga_tool_pybuggy.web.pages` module (the page-object base of the web kind)."""

import inspect

import pytest
from goga_tool_pybuggy.web import BasePage
from goga_tool_pybuggy.web.pages import BasePage as LocatedBasePage
from goga_tool_pybuggy.web.pages import _page_scope
from prettyplay.failures import PrettyplayError

#: The page with one route parameter and a query — the running example of the parameter model.
_SEARCH = "/catalog/:shard/search.aspx"


def _method_scope(page_class: type[BasePage], method: str) -> str:
    """The expected scope of a step called from a page method — the base scope plus the method."""
    return f"{_page_scope(page_class)}/{method}"


def _dynamic_step(url: str, scope: str) -> tuple:
    """The expected recorded call of a parameterized activation — the dynamic sentence, the address in ``vars``."""
    return ("Open {% dynamic vars.url %}", None, None, {"url": url}, scope)


class _FakeGroup:
    """The group double the FakeWeb.group hands out."""


class FakeWeb:
    """The web runtime double — the ``site_base_url`` source and the step recorder.

    Every recorded call carries the passed ``_scope`` as its fifth element — the page's
    cache scope for the page's own calls, ``None`` for a test's inline calls.
    """

    def __init__(self, site_base_url: str = "") -> None:
        self.site_base_url = site_base_url
        self.steps: list[tuple] = []
        self.expects: list[tuple] = []
        self.groups: list[tuple] = []

    def step(self, text: str, *, tries=None, delay=None, vars=None, _scope=None) -> None:
        self.steps.append((text, tries, delay, vars, _scope))

    def expect(self, text: str, *, tries=None, delay=None, vars=None, _scope=None) -> None:
        self.expects.append((text, tries, delay, vars, _scope))

    def group(self, prompt: str, *, speed=None, delay=None, _scope=None) -> _FakeGroup:
        self.groups.append((prompt, speed, delay, _scope))

        return _FakeGroup()


class TestBasePageContract:
    """Contract tests: location, facade, constructor shape, surface."""

    def test_base_page_lives_on_the_pages_module(self):
        """`BasePage` is defined on `web.pages` and re-exported by the facade."""
        import goga_tool_pybuggy.web as web_module

        assert LocatedBasePage is BasePage
        assert web_module.BasePage is BasePage
        assert "BasePage" in web_module.__all__

    def test_constructor_signature_matches_contract(self):
        """`web` and `path` are positional-or-keyword; the path is required — no class
        fallback, no query argument: the query rides the ``params`` of the call."""
        parameters = list(inspect.signature(BasePage.__init__).parameters.values())[1:]

        assert [parameter.name for parameter in parameters] == ["web", "path"]
        assert parameters[0].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert parameters[1].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert parameters[1].default is inspect.Parameter.empty

    def test_surface_matches_contract(self):
        """`url` is a property; `url_for`, the step proxies, the call and the context manager are callable."""
        assert isinstance(BasePage.url, property)

        for name in ("url_for", "step", "expect", "group", "__call__", "__enter__", "__exit__"):
            assert callable(getattr(BasePage, name)), name

    def test_params_is_the_one_parameter_of_url_for_and_call(self):
        """The api kind's parameter model: one flat ``params`` mapping, positional-or-keyword, ``None`` by default."""
        for method in (BasePage.url_for, BasePage.__call__):
            parameters = list(inspect.signature(method).parameters.values())[1:]

            assert [parameter.name for parameter in parameters] == ["params"]
            assert parameters[0].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
            assert parameters[0].default is None

    def test_goto_is_absent_from_the_public_surface(self):
        """The named navigation method is gone — the activation call owns the navigation."""
        assert not hasattr(BasePage, "goto")

    def test_path_class_attribute_is_gone(self):
        """No class-level path — the address arrives at construction only."""
        assert "path" not in BasePage.__dict__
        assert not hasattr(BasePage, "path")


class TestBasePageUrl:
    """Logic tests: the URL join of the site base URL and the page path."""

    @pytest.mark.parametrize(
        ("base", "path", "expected"),
        [
            ("https://example.com", "/login", "https://example.com/login"),
            ("https://example.com/", "/login", "https://example.com/login"),
            ("https://example.com", "login", "https://example.com/login"),
            ("https://staging.example.com/app", "/dashboard", "https://staging.example.com/app/dashboard"),
            ("https://staging.example.com/app/", "dashboard", "https://staging.example.com/app/dashboard"),
            ("http://localhost:3000", "/users/42/orders", "http://localhost:3000/users/42/orders"),
        ],
    )
    def test_url_joins_base_and_path(self, base, path, expected):
        """Slash normalization: no doubled separators whatever the written forms."""
        assert BasePage(FakeWeb(base), path).url == expected

    @pytest.mark.parametrize(
        ("base", "expected"),
        [
            ("https://example.com", "https://example.com"),
            ("https://example.com/", "https://example.com/"),
            ("https://cabinet.example.com/app/", "https://cabinet.example.com/app/"),
        ],
    )
    def test_empty_path_yields_the_site_base_url_verbatim(self, base, expected):
        """No path — the declared base verbatim: its trailing slash is significant
        (servers may answer 404 to the slashed-off form, so the page never rewrites it)."""
        assert BasePage(FakeWeb(base), "").url == expected

    @pytest.mark.parametrize("path", ["/", "//"])
    def test_root_slash_path_is_the_verbatim_base_too(self, path):
        """``/`` carries no non-empty segment — the same verbatim-base address as ``""``."""
        assert BasePage(FakeWeb("https://cabinet.example.com/app/"), path).url == "https://cabinet.example.com/app/"

    def test_url_of_a_static_page_is_its_path_address_and_no_query(self):
        """A static page declares no query — the query of an activation lives in the address that
        call renders (``url_for``), never in ``url``."""
        page = BasePage(FakeWeb("https://shop.example.com"), "/catalog")

        assert page.url == "https://shop.example.com/catalog"

    def test_unset_base_url_fails_loudly_naming_the_directive(self):
        """A missing top-level `base_url` is the loud actionable failure naming web.yml."""
        with pytest.raises(PrettyplayError) as excinfo:
            _ = BasePage(FakeWeb(), "").url

        assert "base_url" in str(excinfo.value)
        assert "web.yml" in str(excinfo.value)
        assert "site.base_url" not in str(excinfo.value)


class TestBasePageSubclassing:
    """Logic tests: the subclass pattern — behavior classes, the address at construction."""

    def test_subclass_constructs_with_its_path(self):
        class LoginPage(BasePage):
            pass

        assert LoginPage(FakeWeb("https://example.com"), "/login").url == "https://example.com/login"

    def test_path_is_required_at_construction(self):
        """No class-attribute fallback: constructing without a path fails loudly."""
        with pytest.raises(TypeError):
            BasePage(FakeWeb("https://example.com"))

    def test_subclass_inherits_the_runtime_attribute(self):
        web = FakeWeb("https://example.com")

        page = BasePage(web, "/login")

        assert page.web is web


class TestBasePagePathTemplate:
    """Logic tests: the path template — ``:name`` route parameters validated at construction."""

    @pytest.mark.parametrize(
        ("path", "tokens"),
        [
            (_SEARCH, {"shard"}),
            ("/users/:user_id/orders/:order_id", {"user_id", "order_id"}),
            ("/:id", {"id"}),
            ("/:id.json", {"id"}),
            ("/file-:id", {"id"}),
        ],
    )
    def test_a_path_of_tokens_constructs_with_its_token_names(self, path, tokens):
        """A colon, then a Python identifier, ending at its token boundary — a valid template,
        kept verbatim as the path; the names without the colon are the page's parameters."""
        page = BasePage(FakeWeb("https://example.com"), path)

        assert page.path == path
        assert page._tokens == frozenset(tokens)

    @pytest.mark.parametrize("path", ["/login", "/catalog/order-id", "/cabinet.v2", "", "/"])
    def test_a_path_without_a_token_is_static(self, path):
        """No colon opening an identifier — no parameters; dashes and dots of a literal never form one."""
        assert BasePage(FakeWeb("https://example.com"), path)._tokens == frozenset()

    @pytest.mark.parametrize("path", ["/catalog/{id}", "/catalog/{{id}}", "/catalog/{", "/catalog/}", "/catalog/a}b"])
    def test_any_brace_fails_at_construction_hinting_the_token_form(self, path):
        """A brace of any shape is no page placeholder — it is the prettyplay marker's territory;
        the failure names the ``:name`` form to write instead."""
        with pytest.raises(PrettyplayError) as excinfo:
            BasePage(FakeWeb("https://example.com"), path)

        assert "invalid page path" in str(excinfo.value)
        assert path in str(excinfo.value)
        assert "':name'" in str(excinfo.value)
        assert "/catalog/:id/detail" in str(excinfo.value)

    @pytest.mark.parametrize("path", ["/:9a", "/x/:", "/a:b", "/:order-id", "/:", ":a:b", "/:a-b", "/:id:"])
    def test_a_colon_that_opens_no_token_fails_at_construction(self, path):
        """A digit-led name, a lone colon, a colon glued to a preceding word char, a name running
        into ``-`` + word char — no route parameter starts there, and the path is no template."""
        with pytest.raises(PrettyplayError) as excinfo:
            BasePage(FakeWeb("https://example.com"), path)

        assert "invalid page path" in str(excinfo.value)
        assert "':name'" in str(excinfo.value)
        assert path in str(excinfo.value)


class TestBasePageUrlFor:
    """Logic tests: ``url_for`` — the tokens substituted, the query encoded, the checks before any rendering."""

    @pytest.mark.parametrize(
        ("base", "path", "expected"),
        [
            ("https://example.com", "/catalog/:id/detail", "https://example.com/catalog/42/detail"),
            ("https://example.com/", "/catalog/:id/detail", "https://example.com/catalog/42/detail"),
            (
                "https://staging.example.com/app",
                "catalog/:id/detail",
                "https://staging.example.com/app/catalog/42/detail",
            ),
            (
                "https://staging.example.com/app/",
                "catalog/:id/detail",
                "https://staging.example.com/app/catalog/42/detail",
            ),
        ],
    )
    def test_url_for_joins_base_and_rendered_path(self, base, path, expected):
        """The tokens take the path parameter values; the join normalizes slashes exactly as ``url``."""
        assert BasePage(FakeWeb(base), path).url_for(params={":id": "42"}) == expected

    def test_url_for_renders_every_token_by_its_own_name(self):
        page = BasePage(FakeWeb("https://example.com"), "/users/:user_id/orders/:order_id")

        assert page.url_for(params={":user_id": "u1", ":order_id": 7}) == "https://example.com/users/u1/orders/7"

    def test_the_params_mapping_may_be_passed_positionally(self):
        """One parameter — positional or keyword, the api kind's ``endpoint(params={…})`` form."""
        page = BasePage(FakeWeb("https://example.com"), "/catalog/:id")

        assert page.url_for({":id": "42"}) == page.url_for(params={":id": "42"})
        assert page.url_for({":id": "42"}) == "https://example.com/catalog/42"

    def test_url_for_of_a_static_page_without_params_is_its_url(self):
        """No tokens, no query keys — the rendering is the page's own ``url``; ``None`` and an
        empty mapping are the same no parameters."""
        page = BasePage(FakeWeb("https://example.com/"), "/login")

        assert page.url_for() == page.url_for(None) == page.url_for({}) == page.url
        assert page.url == "https://example.com/login"

    def test_a_static_page_takes_query_params(self):
        """No tokens — the ``:``-free keys are the query string, appended in the mapping's order."""
        page = BasePage(FakeWeb("https://example.com"), "/catalog")

        assert page.url_for(params={"sort": "popular"}) == "https://example.com/catalog?sort=popular"

    def test_query_params_follow_the_verbatim_base_at_the_root(self):
        """The root keeps the declared base verbatim — the query is appended to that very address."""
        page = BasePage(FakeWeb("https://example.com/"), "")

        assert page.url_for(params={"preview": "1"}) == "https://example.com/?preview=1"

    def test_query_values_are_percent_encoded_into_the_address(self):
        """A path value is inserted verbatim; a query value rides ``urlencode`` — UTF-8 percent-encoding."""
        page = BasePage(FakeWeb("https://shop.example.com"), _SEARCH)

        assert page.url_for(params={":shard": 0, "search": "ноутбук"}) == (
            "https://shop.example.com/catalog/0/search.aspx?search=%D0%BD%D0%BE%D1%83%D1%82%D0%B1%D1%83%D0%BA"
        )

    @pytest.mark.parametrize(
        ("value", "encoded"),
        [("a b", "a+b"), ("a&b", "a%26b"), ("a=b", "a%3Db"), ("a#b", "a%23b"), ("a+b", "a%2Bb")],
    )
    def test_query_values_are_escaped_the_quote_plus_way(self, value, encoded):
        """A space is ``+``; ``&``, ``=``, ``#`` and ``+`` never pass raw — they would cut the query string."""
        page = BasePage(FakeWeb("https://shop.example.com"), "/catalog")

        assert page.url_for(params={"q": value}) == f"https://shop.example.com/catalog?q={encoded}"

    def test_query_keys_keep_the_mapping_order(self):
        """The mapping's order is the address order — no sorting, no reordering."""
        page = BasePage(FakeWeb("https://shop.example.com"), "/catalog")

        assert page.url_for(params={"sort": "popular", "search": "lamp"}) == (
            "https://shop.example.com/catalog?sort=popular&search=lamp"
        )
        assert page.url_for(params={"search": "lamp", "sort": "popular"}) == (
            "https://shop.example.com/catalog?search=lamp&sort=popular"
        )

    def test_a_path_parameter_and_a_query_key_share_one_value(self):
        """``:id`` and ``id`` are two keys of one mapping — both render from the same value."""
        page = BasePage(FakeWeb("https://example.com"), "/users/:id")

        assert page.url_for(params={":id": 7, "user": 7}) == "https://example.com/users/7?user=7"

    def test_the_path_value_stays_verbatim_while_the_query_value_is_encoded(self):
        """One value, two insertions: the path takes it as is, the query escapes it."""
        page = BasePage(FakeWeb("https://shop.example.com"), "/catalog/:q/all")

        assert page.url_for(params={":q": "a b", "q": "a b"}) == "https://shop.example.com/catalog/a b/all?q=a+b"

    def test_an_empty_query_value_still_renders_its_key(self):
        """An empty value is ``key=`` — the key never drops out of the address."""
        page = BasePage(FakeWeb("https://shop.example.com"), "/catalog")

        assert page.url_for(params={"q": ""}) == "https://shop.example.com/catalog?q="

    def test_values_of_any_type_render_through_str(self):
        page = BasePage(FakeWeb("https://example.com"), "/users/:id")

        assert page.url_for(params={":id": 42, "page": 2}) == "https://example.com/users/42?page=2"

    def test_a_missing_token_fails_naming_it(self):
        """``url_for`` of a page with tokens without a path parameter is the missing-token failure:
        every token needs a value — the failure names it and the call to write."""
        page = BasePage(FakeWeb("https://shop.example.com"), _SEARCH)

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={"search": "x"})

        assert "':shard'" in str(excinfo.value)
        assert "token without a value" in str(excinfo.value)
        assert "page(params={':shard': …})" in str(excinfo.value)

    def test_only_the_tokens_left_without_a_value_are_named(self):
        page = BasePage(FakeWeb("https://example.com"), "/users/:user_id/orders/:order_id")

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={":user_id": "u1"})

        assert "':order_id'" in str(excinfo.value)
        assert "':user_id'" not in str(excinfo.value)

    def test_an_unknown_path_parameter_fails_naming_the_key(self):
        """A ``:``-key naming no token is a typo waiting to happen — it fails, never silently drops."""
        page = BasePage(FakeWeb("https://shop.example.com"), _SEARCH)

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={":shard": 0, ":other": 1})

        assert "':other'" in str(excinfo.value)
        assert "names no token" in str(excinfo.value)

    def test_an_unknown_path_parameter_on_a_static_page_fails_naming_the_key(self):
        """A static page has no tokens — any ``:``-key names none of them."""
        page = BasePage(FakeWeb("https://example.com"), "/catalog")

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={":id": 1})

        assert "':id'" in str(excinfo.value)
        assert "names no token" in str(excinfo.value)

    def test_a_lone_colon_key_names_no_token(self):
        page = BasePage(FakeWeb("https://example.com"), "/catalog/:id")

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={":id": 1, ":": "x"})

        assert "':'" in str(excinfo.value)
        assert "names no token" in str(excinfo.value)

    def test_a_missing_token_is_named_before_an_unknown_one(self):
        """Missing first, then unknown — the order of the two checks never flips."""
        page = BasePage(FakeWeb("https://example.com"), "/users/:user_id/orders/:order_id")

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={":other": 1})

        assert "token without a value" in str(excinfo.value)
        assert "':order_id'" in str(excinfo.value)

    @pytest.mark.parametrize("params", ["not-a-mapping", "", [("k", "v")], ["k"], 42])
    def test_a_non_mapping_params_fails(self, params):
        """A string, a list of pairs, a number — anything but a mapping is no parameter set;
        only ``None`` means none."""
        page = BasePage(FakeWeb("https://example.com"), "/catalog/:id")

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params=params)

        assert "invalid page params" in str(excinfo.value)
        assert "mapping" in str(excinfo.value)

    @pytest.mark.parametrize("key", [1, b"id", None, (":id",)])
    def test_a_non_string_key_fails(self, key):
        """A key is a string by construction — ``:<token>`` or a query name; anything else is no key."""
        page = BasePage(FakeWeb("https://example.com"), "/catalog/:id")

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={key: "42", "q": "x"})

        assert "invalid page params" in str(excinfo.value)
        assert "every key is a string" in str(excinfo.value)

    def test_url_for_without_a_base_url_fails_naming_the_directive(self):
        """The same base failure as ``url`` — rendering the template does not bypass the base check."""
        page = BasePage(FakeWeb(), "/catalog/:id/detail")

        with pytest.raises(PrettyplayError) as excinfo:
            page.url_for(params={":id": "42"})

        assert "base_url" in str(excinfo.value)
        assert "web.yml" in str(excinfo.value)


class TestBasePageTemplatedUrl:
    """Logic tests: ``url`` of a page with tokens — the address of the last activation."""

    def test_url_of_an_unactivated_page_with_tokens_fails_directing_to_activate(self):
        """A template is no address: the failure names the way out — activate with parameters, every token named."""
        page = BasePage(FakeWeb("https://example.com"), "/users/:user_id/orders/:order_id")

        with pytest.raises(PrettyplayError) as excinfo:
            _ = page.url

        assert "template" in str(excinfo.value)
        assert "activate with parameters" in str(excinfo.value)
        assert "page(params={':order_id': …, ':user_id': …})" in str(excinfo.value)

    def test_url_for_does_not_activate_the_page(self):
        """Rendering an address is not opening the page — ``url`` stays unavailable."""
        page = BasePage(FakeWeb("https://example.com"), "/catalog/:id/detail")

        page.url_for(params={":id": "a"})

        with pytest.raises(PrettyplayError) as excinfo:
            _ = page.url

        assert "activate with parameters" in str(excinfo.value)

    def test_url_after_an_activation_is_the_opened_address(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/catalog/:id/detail")

        page(params={":id": "a"})

        assert page.url == "https://example.com/catalog/a/detail"

    def test_activation_never_rewrites_the_path(self):
        """The path stays the template: a second activation with another value still renders."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/catalog/:id/detail")

        page(params={":id": "a"})
        page(params={":id": "b"})

        assert page.path == "/catalog/:id/detail"
        assert page.url == "https://example.com/catalog/b/detail"

    def test_url_of_a_static_page_stays_its_path_address_after_a_query_activation(self):
        """A static page has one address — the query of an activation lives in the address that
        call rendered, never in ``url``."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/catalog")

        page(params={"sort": "popular"})

        assert page.url == "https://example.com/catalog"


class TestBasePageCall:
    """Logic tests: the activation call — the characteristic action on call."""

    def test_call_issues_one_step_sentence_with_the_full_url_and_returns_self(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/login")

        assert page() is page
        assert web.steps == [("Open https://example.com/login", None, None, None, _method_scope(BasePage, "__call__"))]

    def test_call_of_a_subclass_uses_its_constructed_path(self):
        web = FakeWeb("https://example.com")

        class LoginPage(BasePage):
            pass

        LoginPage(web, "/login")()

        assert web.steps == [("Open https://example.com/login", None, None, None, _method_scope(LoginPage, "__call__"))]

    def test_call_without_a_base_url_fails_before_any_step(self):
        web = FakeWeb()

        with pytest.raises(PrettyplayError):
            BasePage(web, "/login")()

        assert web.steps == []

    def test_repeated_call_navigates_again(self):
        """Leaving and returning: the second call is an ordinary re-navigation step."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/login")

        page()
        page()

        assert len(web.steps) == 2


class TestBasePageParameterizedCall:
    """Logic tests: the activation with parameters — the flat ``params`` mapping, one shared sentence."""

    def test_the_activation_renders_the_address_into_the_dynamic_sentence(self):
        """The sentence carries the dynamic reference and the address rides ``vars`` — the
        generated code reads ``DYNAMICS["url"]``; the query is percent-encoded."""
        web = FakeWeb("https://shop.example.com")
        page = BasePage(web, _SEARCH)

        assert page(params={":shard": 0, "search": "a b"}) is page
        assert web.steps == [
            _dynamic_step(
                "https://shop.example.com/catalog/0/search.aspx?search=a+b", _method_scope(BasePage, "__call__")
            )
        ]

    def test_the_params_mapping_may_be_passed_positionally(self):
        """One parameter — positional or keyword, the api kind's ``endpoint(params={…})`` form."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/catalog/:id")

        page({":id": "42"})

        assert web.steps == [_dynamic_step("https://example.com/catalog/42", _method_scope(BasePage, "__call__"))]

    def test_two_activations_with_different_values_are_one_sentence_and_one_scope(self):
        """One cache address for any value: the sentence carries the dynamic reference and the
        address rides ``vars`` — the generated code reads ``DYNAMICS["url"]``; ``url`` after is
        the opened address, the encoded query included."""
        web = FakeWeb("https://shop.example.com")
        page = BasePage(web, _SEARCH)

        first = page(params={":shard": 0, "search": "a b"})
        second = page(params={":shard": 1, "search": "c&d"})

        assert first is second is page
        scope = _method_scope(BasePage, "__call__")
        assert web.steps == [
            _dynamic_step("https://shop.example.com/catalog/0/search.aspx?search=a+b", scope),
            _dynamic_step("https://shop.example.com/catalog/1/search.aspx?search=c%26d", scope),
        ]
        # the cache address — the sentence under its scope — is one for both values
        assert {(text, called_scope) for text, _, _, _, called_scope in web.steps} == {
            ("Open {% dynamic vars.url %}", scope)
        }
        assert page.url == "https://shop.example.com/catalog/1/search.aspx?search=c%26d"

    def test_a_subclass_activates_with_its_own_call_scope(self):
        """The scope follows the concrete page class — exactly as for the plain activation."""

        class ProductPage(BasePage):
            pass

        web = FakeWeb("https://example.com")
        ProductPage(web, "/catalog/:id/detail")(params={":id": "42"})

        assert web.steps == [
            _dynamic_step("https://example.com/catalog/42/detail", _method_scope(ProductPage, "__call__"))
        ]

    def test_a_static_page_activates_with_query_params_the_same_way(self):
        """No tokens — the ``:``-free keys still shape the address, so the sentence is the dynamic form."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/catalog")

        page(params={"sort": "popular"})

        assert web.steps == [
            _dynamic_step("https://example.com/catalog?sort=popular", _method_scope(BasePage, "__call__"))
        ]
        assert page.url == "https://example.com/catalog"

    def test_an_empty_mapping_is_the_parameterized_form_with_no_parameters(self):
        """Only ``None`` is the plain form — a mapping is the parameterized form by its kind, not
        by its size: the dispatch never inspects the values, so a wrong type still fails."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/login")

        page(params={})

        assert web.steps == [_dynamic_step("https://example.com/login", _method_scope(BasePage, "__call__"))]

    def test_a_static_page_activated_with_a_path_parameter_fails_before_any_step(self):
        """A ``:``-key naming no token is the unknown-parameter failure — nothing reaches the cache."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/login")

        with pytest.raises(PrettyplayError) as excinfo:
            page(params={":id": 1})

        assert "':id'" in str(excinfo.value)
        assert web.steps == []

    def test_a_page_with_tokens_activated_without_params_fails_before_any_step(self):
        """No parameters — the template is still no address; the failure directs to activate, the token named."""
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/catalog/:id/detail")

        with pytest.raises(PrettyplayError) as excinfo:
            page()

        assert "activate with parameters" in str(excinfo.value)
        assert "':id'" in str(excinfo.value)
        assert web.steps == []

    def test_an_activation_missing_a_token_value_fails_naming_it_before_any_step(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/users/:user_id/orders/:order_id")

        with pytest.raises(PrettyplayError) as excinfo:
            page(params={":user_id": "u1"})

        assert "':order_id'" in str(excinfo.value)
        assert web.steps == []

    def test_an_activation_with_an_unknown_path_parameter_fails_before_any_step(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, _SEARCH)

        with pytest.raises(PrettyplayError) as excinfo:
            page(params={":shard": 0, ":other": 1})

        assert "':other'" in str(excinfo.value)
        assert web.steps == []

    @pytest.mark.parametrize("params", ["not-a-mapping", [("id", "42")]])
    def test_a_non_mapping_params_fails_before_any_step(self, params):
        """A string, a list of pairs — anything but a mapping is no parameter set, and no step runs."""
        web = FakeWeb("https://example.com")

        with pytest.raises(PrettyplayError) as excinfo:
            BasePage(web, "/catalog/:id")(params=params)

        assert "mapping" in str(excinfo.value)
        assert web.steps == []

    def test_a_non_string_key_fails_before_any_step(self):
        web = FakeWeb("https://example.com")

        with pytest.raises(PrettyplayError) as excinfo:
            BasePage(web, "/catalog/:id")(params={42: "x"})

        assert "every key is a string" in str(excinfo.value)
        assert web.steps == []

    def test_an_activation_without_a_base_url_fails_before_any_step(self):
        web = FakeWeb()

        with pytest.raises(PrettyplayError):
            BasePage(web, "/catalog/:id/detail")(params={":id": "42"})

        assert web.steps == []

    def test_with_block_binds_the_page_activated_with_params(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/catalog/:id/detail")

        with page(params={":id": "a"}) as bound:
            assert bound is page
            assert page.url == "https://example.com/catalog/a/detail"

        assert web.steps == [_dynamic_step("https://example.com/catalog/a/detail", _method_scope(BasePage, "__call__"))]


class TestBasePageContextManager:
    """Logic tests: the with-block — a short local name over the opened page."""

    def test_with_call_binds_the_same_opened_page(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/login")

        with page() as bound:
            assert bound is page

        assert web.steps == [("Open https://example.com/login", None, None, None, _method_scope(BasePage, "__call__"))]

    def test_exit_never_suppresses_exceptions(self):
        page = BasePage(FakeWeb("https://example.com"), "/login")

        with pytest.raises(AssertionError, match="boom"), page():
            raise AssertionError("boom")

    def test_exit_returns_none(self):
        """A falsy exit return keeps the block exception propagating."""
        page = BasePage(FakeWeb("https://example.com"), "")

        with page():
            pass

        assert page.__exit__(AssertionError, AssertionError("x"), None) is None


class TestBasePageStepProxies:
    """Logic tests: the step surface proxied onto the page."""

    def test_step_delegates_with_the_keyword_arguments(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "")

        page.step("Заполнить поле «INN»", tries=3, delay=0.5, vars={"id": "42"})

        assert web.steps == [("Заполнить поле «INN»", 3, 0.5, {"id": "42"}, None)]

    def test_expect_delegates_with_the_keyword_arguments(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "")

        page.expect("Поле содержит значение", tries=2)

        assert web.expects == [("Поле содержит значение", 2, None, None, None)]

    def test_proxies_pass_vars_of_any_type_through_unchanged(self):
        """A number and a callable reach the runtime as passed — the page validates and converts nothing."""

        def next_query() -> str:
            return "lamp"

        sentence = 'Fill the "Search" field with {% dynamic vars.query %}'
        inputs = {"query": next_query, "limit": 5}
        web = FakeWeb("https://example.com")
        page = BasePage(web, "")

        page.step(sentence, vars=inputs)
        page.expect("5 results are shown", vars=inputs)

        assert web.steps == [(sentence, None, None, inputs, None)]
        assert web.expects == [("5 results are shown", None, None, inputs, None)]

    def test_group_delegates_and_returns_the_group(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "")

        group = page.group("Dismiss the cookie banner", speed=50)

        assert isinstance(group, _FakeGroup)
        assert web.groups == [("Dismiss the cookie banner", 50, None, None)]

    def test_proxies_are_used_by_subclass_methods(self):
        """The page's own scenarios drive the runtime through the same proxied surface."""

        class LoginPage(BasePage):
            def dismiss_cookie_banner(self) -> None:
                self.step("Close the cookie banner")
                self.expect("The cookie banner is gone")

        web = FakeWeb("https://example.com")
        LoginPage(web, "/login").dismiss_cookie_banner()

        scope = _method_scope(LoginPage, "dismiss_cookie_banner")

        assert web.steps == [("Close the cookie banner", None, None, None, scope)]
        assert web.expects == [("The cookie banner is gone", None, None, None, scope)]


class TestBasePageScopeDetection:
    """Logic tests: the automatic page-scope discrimination of the proxy calls."""

    def test_a_method_call_carries_the_page_scope(self):
        """A named method of the page class is the page's shared vocabulary."""

        class LoginPage(BasePage):
            def fill_credentials(self) -> None:
                self.step("Заполнить логин и пароль")

        web = FakeWeb("https://example.com")
        LoginPage(web, "/login").fill_credentials()

        expected = _method_scope(LoginPage, "fill_credentials")

        assert web.steps == [("Заполнить логин и пароль", None, None, None, expected)]

    def test_the_same_sentence_of_two_methods_is_two_cache_entries(self):
        """The step binds to the method, not to the page whole.

        Two methods of one page running the same sentence — two same-named «OK» buttons of
        one page — address two cache entries: the code generated for one context never
        stands in for the other.
        """

        class DialogPage(BasePage):
            def save_form(self) -> None:
                self.step("Нажать кнопку «OK»")

            def close_dialog(self) -> None:
                self.step("Нажать кнопку «OK»")

        web = FakeWeb("https://example.com")
        DialogPage(web, "/dialog").save_form()
        DialogPage(web, "/dialog").close_dialog()

        assert [scope for *_, scope in web.steps] == [
            _method_scope(DialogPage, "save_form"),
            _method_scope(DialogPage, "close_dialog"),
        ]

    def test_the_method_scope_is_the_page_scope_with_the_method_segment(self):
        """The scope value adds the method's own name below the page module's cache directory."""

        class LoginPage(BasePage):
            def fill_credentials(self) -> None:
                self.step("Заполнить логин и пароль")

        web = FakeWeb("https://example.com")
        LoginPage(web, "/login").fill_credentials()

        parts = LoginPage.__module__.split(".")

        assert web.steps[0][4] == "/".join([*parts[:-1], ".cache", parts[-1], "fill_credentials"])

    def test_an_inline_call_from_a_test_function_stays_the_tests_own(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/login")

        page.step("Шаг прямо из теста")

        assert web.steps == [("Шаг прямо из теста", None, None, None, None)]

    def test_an_inline_call_from_a_test_class_method_stays_the_tests_own(self):
        """A test-class method's ``self`` is the test object, never the page — no scope."""

        class LoginPage(BasePage):
            pass

        web = FakeWeb("https://example.com")
        page = LoginPage(web, "/login")

        class TestLogin:
            def run(self) -> None:
                page.step("Шаг из метода тест-класса")

        TestLogin().run()

        assert web.steps == [("Шаг из метода тест-класса", None, None, None, None)]

    def test_the_activation_call_carries_the_page_scope(self):
        """``page()`` executes through the page's own proxy — the opening sentence is shared."""
        web = FakeWeb("https://example.com")

        class LoginPage(BasePage):
            pass

        LoginPage(web, "/login")()

        expected = _method_scope(LoginPage, "__call__")

        assert web.steps[-1] == ("Open https://example.com/login", None, None, None, expected)

    def test_the_parameterized_activation_call_carries_the_page_scope(self):
        """``page(params={…})`` executes through the same proxy — the dynamic sentence is shared."""

        class ProductPage(BasePage):
            pass

        web = FakeWeb("https://example.com")
        ProductPage(web, "/catalog/:id")(params={":id": "42"})

        assert web.steps[-1] == _dynamic_step("https://example.com/catalog/42", _method_scope(ProductPage, "__call__"))

    def test_a_closure_inside_a_page_method_carries_the_page_scope(self):
        """The frame walk climbs nested helpers of the page module to the owning method."""

        class LoginPage(BasePage):
            def dismiss_banner(self) -> None:
                def inner() -> None:
                    self.step("Закрыть баннер")

                inner()

        web = FakeWeb("https://example.com")
        LoginPage(web, "/login").dismiss_banner()

        assert web.steps == [("Закрыть баннер", None, None, None, _method_scope(LoginPage, "dismiss_banner"))]

    def test_a_module_level_helper_of_a_foreign_module_stays_the_tests_own(self):
        """A helper outside the page's own files stops the walk — no page scope."""

        def foreign_helper(page: BasePage) -> None:
            page.step("Шаг из чужого хелпера")

        web = FakeWeb("https://example.com")
        foreign_helper(BasePage(web, "/login"))

        assert web.steps == [("Шаг из чужого хелпера", None, None, None, None)]

    def test_a_group_opened_by_a_page_method_carries_the_page_scope(self):
        """A group opened from the page's own code scopes every step of the block."""

        class LoginPage(BasePage):
            def login_flow(self) -> None:
                return self.group("Войти в аккаунт")

        web = FakeWeb("https://example.com")
        LoginPage(web, "/login").login_flow()

        assert web.groups == [("Войти в аккаунт", None, None, _method_scope(LoginPage, "login_flow"))]

    def test_a_group_opened_inline_stays_the_tests_own(self):
        web = FakeWeb("https://example.com")
        page = BasePage(web, "/login")

        page.group("Блок прямо из теста")

        assert web.groups == [("Блок прямо из теста", None, None, None)]

    def test_the_scope_is_the_page_module_path_under_cache(self):
        """The scope value mirrors the page module's dotted path as directories under ``.cache``."""

        class LoginPage(BasePage):
            pass

        parts = LoginPage.__module__.split(".")

        assert _page_scope(LoginPage) == "/".join([*parts[:-1], ".cache", parts[-1]])

    def test_a_subclass_in_another_module_gets_its_own_scope(self):
        """The scope follows the concrete class — a subclass is its own vocabulary."""
        AuthPage = type(  # noqa: N806 — the class name is the assertion's subject
            "AuthPage", (BasePage,), {"__module__": "pages_extra.admin.auth_page"}
        )

        assert _page_scope(AuthPage) == "pages_extra/admin/.cache/auth_page"
