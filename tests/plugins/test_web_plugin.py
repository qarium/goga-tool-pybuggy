"""Tests for the `goga_tool_pybuggy.plugins.web_plugin` module — the web plugin and the config gate."""

import inspect
import logging
import os
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any

import goga_tool_pybuggy.plugins.web_plugin as web_plugin_module
import goga_tool_pybuggy.web.allure_hooks as allure_hooks_module
import pytest
from goga_tool_pybuggy.plugins import defaults
from goga_tool_pybuggy.plugins.loaders import ModuleLoader
from goga_tool_pybuggy.plugins.web_plugin import WebPlugin, web_cache_path
from goga_tool_pybuggy.web.allure_hooks import AllureStepHooks
from goga_tool_pybuggy.web.logging_setup import EventLogFormatter
from prettyplay import PrettyConfig
from pydantic import ValidationError
from yaml import YAMLError

VALID_DOCUMENT = {
    "agent": {"provider": "openai", "generation_model": "g", "classification_model": "c"},
    "browser": {"name": "chrome"},
}

# The full nested web.yml document — every group and every scalar the grouped layout carries
# (the top-level strict and base_url, the agent group with its polling subgroup, the browser
# group); the base_url is a template rendered against the environment at configphase.
NESTED_DOCUMENT = {
    "strict": False,
    "base_url": "https://{{ SITE_HOST }}/app",
    "agent": {
        "provider": "openai",
        "base_url": "https://llm.example",
        "model": "m",
        "generation_model": "g",
        "classification_model": "c",
        "generation_prompt": "gp",
        "classification_prompt": "cp",
        "interactive": False,
        "generation_attempts": 3,
        "healing_attempts": 2,
        "llm_request_attempts": 3,
        "request_max_tokens": 16384,
        "send_screenshots": False,
        "send_structure": True,
        "generation_approve": True,
        "probe_timeout": 0,
        "cache_root": "",
        "polling": {"timeout": 30.0, "delay": 0.5},
    },
    "browser": {"name": "chrome", "headless": False},
}

# A former-release flat web.yml — the hard-cut input: every directive sits at the top level,
# so every one of them but browser is named by the unknown-top-level-keys error.
OLD_FLAT_DOCUMENT = {
    "provider": "openai",
    "model": "m",
    "site": {"base_url": "https://example.com"},
    "browser": {"name": "chromium"},
    "polling_timeout": 30.0,
    "polling_delay": 0.5,
}

# The payload the init cell's builder returns for the canonical answers with an empty site
# answer — the surveyed minimum in the grouped layout; the omitted keys fill from the library.
SURVEYED_MINIMUM = {
    "strict": False,
    "agent": {
        "provider": "anthropic",
        "generation_model": "claude-3-7",
        "classification_model": "claude-3-7",
        "interactive": False,
    },
    "browser": {"name": "firefox", "headless": True},
}


class _FakePytestConfig:
    """Config double serving typed CLI flags and collecting ini registrations.

    Attributes:
        lines: The ``(name, line)`` pairs every ``addinivalue_line`` call registered.
    """

    def __init__(  # noqa: PLR0913 — the double mirrors the real config surface it fakes
        self,
        *,
        strict_mode: bool = False,
        interactive: bool = False,
        browser_endpoint: str | None = None,
        invocation_args: tuple[str, ...] = (),
        cli_options: dict[str, Any] | None = None,
        rootpath: Path | None = None,
    ) -> None:
        self._options = {
            "strict_mode": strict_mode,
            "interactive": interactive,
            "browser_endpoint": browser_endpoint,
        }
        self.lines: list[tuple[str, str]] = []
        # The rendering-context surface of a real pytest config: the raw typed tokens and the
        # resolved option namespace `passed_cli_options` reads the typed names from.
        self.invocation_params = SimpleNamespace(args=list(invocation_args))
        self.option = SimpleNamespace(**self._options, **(cli_options or {}))
        # The cache-root default of the web fixture reads the run's rootdir (None — unset).
        self.rootpath = rootpath

    def getoption(self, name: str, default: Any = None) -> Any:
        """Serve the typed flag by dest name, accepting the ``--flag`` form too.

        Args:
            name: The option dest (``strict_mode``) or flag (``--strict-mode``).
            default: The value returned when the option is unknown.

        Returns:
            The configured flag value, or ``default`` for an unknown option.
        """
        if name.startswith("-"):
            name = name.lstrip("-").replace("-", "_")

        return self._options.get(name, default)

    def addinivalue_line(self, name: str, line: str) -> None:
        """Record one ini value registration.

        Args:
            name: The ini key being extended.
            line: The registered line.
        """
        self.lines.append((name, line))


class _RefusingPlugin(WebPlugin):
    """Plugin double whose config reader refuses — the unparsable-document seam."""

    @property
    def plugin_config(self) -> dict:
        """Raise the reader's parse error instead of serving a document.

        Returns:
            Never returns — the property raises.

        Raises:
            YAMLError: The simulated reader parse failure.
        """
        raise YAMLError("bad indentation")


class _RecordingPrettyPlay:
    """PrettyPlay double recording the construction and lifecycle the fixture drives.

    Attributes:
        cache_key: The cache key the constructor received.
        cache_path: The cache path the constructor received.
        cleanup: The cleanup switch the constructor received.
        config: The prettyplay config the constructor received.
        added_hooks: The hook objects ``add_hooks`` received, in call order.
        entered: Whether the context manager was entered.
        exited: Whether the context manager was exited.
    """

    def __init__(
        self,
        cache_key: str,
        cache_path: str | None = None,
        *,
        cleanup: bool = True,
        hooks: list[object] | None = None,
        config: PrettyConfig | None = None,
    ) -> None:
        """Record the construction arguments of the runtime.

        Args:
            cache_key: The per-test cache key.
            cache_path: The optional subdirectory inside the cache.
            cleanup: The cache lifecycle switch.
            hooks: The constructor-seeded integrator callbacks.
            config: The programmatic settings layer.
        """
        self.cache_key = cache_key
        self.cache_path = cache_path
        self.cleanup = cleanup
        self.config = config
        self.added_hooks: list[object] = []
        self.entered = False
        self.exited = False

    def add_hooks(self, hooks: object) -> None:
        """Record one late hook attachment.

        Args:
            hooks: The integrator callbacks object the fixture attaches.
        """
        self.added_hooks.append(hooks)

    def __enter__(self) -> "_RecordingPrettyPlay":
        """Open the runtime double.

        Returns:
            The double itself — the yielded runtime.
        """
        self.entered = True

        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        """Close the runtime double.

        Args:
            exc_type: The type of the exception leaving the block, if any.
            exc_value: The exception leaving the block, if any.
            traceback: The traceback of the exception leaving the block.
        """
        self.exited = True


def _configured_plugin(
    monkeypatch: pytest.MonkeyPatch,
    document: dict | None = None,
    config: _FakePytestConfig | None = None,
) -> WebPlugin:
    """Build a plugin driven through ``configure`` with a document of the test's choosing.

    Args:
        monkeypatch: The pytest monkeypatch fixture carrying the ``plugin_config`` override.
        document: The parsed document ``plugin_config`` reports; ``None`` keeps a valid one.
        config: The fake pytest config ``configure`` reads the typed flags from.

    Returns:
        The configured plugin — ``configure`` ran, ``activation`` is set.
    """
    plugin = WebPlugin(context={})
    monkeypatch.setattr(plugin, "plugin_config", document if document is not None else VALID_DOCUMENT, raising=False)
    plugin.init_pytest_config(config if config is not None else _FakePytestConfig())
    plugin.configure()

    return plugin


def _wire_recording_prettyplay(monkeypatch: pytest.MonkeyPatch) -> list[_RecordingPrettyPlay]:
    """Patch the module's ``PrettyPlay`` seam to the recording double.

    Args:
        monkeypatch: The pytest monkeypatch fixture replacing the seam.

    Returns:
        The list the seam appends every constructed double to — ``[0]`` after one build.
    """
    made: list[_RecordingPrettyPlay] = []

    def factory(
        cache_key: str,
        cache_path: str | None = None,
        *,
        cleanup: bool = True,
        hooks: list[object] | None = None,
        config: PrettyConfig | None = None,
    ) -> _RecordingPrettyPlay:
        double = _RecordingPrettyPlay(cache_key, cache_path, cleanup=cleanup, hooks=hooks, config=config)
        made.append(double)

        return double

    monkeypatch.setattr(web_plugin_module, "PrettyPlay", factory)

    return made


def _request_for(
    path: str,
    name: str,
    originalname: str | None = None,
    markers: list[pytest.Mark] | None = None,
    root: str = "/proj",
) -> SimpleNamespace:
    """Build a request double whose node carries the addressing attributes of a test item.

    Args:
        path: The module file path of the test item.
        name: The node name of the test item (parametrize-aware).
        originalname: The parametrize-agnostic name; ``None`` omits the attribute.
        markers: The marks of the test item in collection order (bottom decorator first);
            ``None`` serves the empty list.
        root: The rootdir of the run the request's config carries — the cache-root default.

    Returns:
        The request double the fixture reads ``node`` and ``config.rootpath`` from.
    """
    node: dict[str, Any] = {
        "path": Path(path),
        "name": name,
        "iter_markers": lambda name_: [m for m in (markers or []) if m.name == name_],
    }

    if originalname is not None:
        node["originalname"] = originalname

    return SimpleNamespace(node=SimpleNamespace(**node), config=_FakePytestConfig(rootpath=Path(root)))


class TestWebPluginContract:
    """Declared API of the ``WebPlugin`` and ``web_cache_path`` entities."""

    def test_web_plugin_constructs_with_the_namespace_and_loaders(self):
        """The plugin takes the namespace and optional loaders — the activation arrives with ``configure``."""
        parameters = list(inspect.signature(WebPlugin.__init__).parameters)

        assert parameters == ["self", "context", "loaders"]
        assert WebPlugin(context={}).activation is None

    def test_web_plugin_meta_declares_the_name_and_the_document(self):
        """The plugin name is ``pybuggy-web``; its config file is the web config document."""
        plugin = WebPlugin(context={})

        assert plugin.meta.name == "pybuggy-web"
        assert plugin.meta.config_file == defaults.WEB_CONFIG_FILE
        assert plugin.meta.config_file == ".goga/tools/pybuggy/web.yml"

    def test_web_plugin_declares_the_web_options(self):
        """The three CLI carriers keep their bindings — the mode flags store-true, the endpoint stores.

        No document value routes through an option any more: the grouped layout's groups have no
        flat pluginator key, the configure-time group read is the single document loading path.
        """
        plugin = WebPlugin(context={})

        options = {option._name: option for option in plugin.plugin_options}

        assert options["strict"].command_line.opt == "--strict-mode"
        assert options["strict"].command_line.kwargs["action"] == "store_true"
        assert options["interactive"].command_line.opt == "--interactive"
        assert options["interactive"].command_line.kwargs["action"] == "store_true"
        assert options["browser_endpoint"].command_line.opt == "--browser-endpoint"
        assert options["browser_endpoint"].command_line.kwargs["action"] == "store"
        assert options["browser_endpoint"]._nullable is True

    def test_web_plugin_declares_the_three_cli_carriers_only(self):
        """The declared options are exactly the three CLI carriers — none carries a config key.

        ``plugin_config_key`` resolves flat top-level keys only, so no document group key declares
        an option: every document value flows through the configure-time group read.
        """
        plugin = WebPlugin(context={})

        options = {option._name: option for option in plugin.plugin_options}

        assert set(options) == {"strict", "interactive", "browser_endpoint"}
        assert all(option._plugin_config_key is None for option in options.values())

    def test_web_plugin_carries_the_web_fixture(self):
        """A function-scope ``web`` fixture method exists on the plugin."""
        assert WebPlugin.web.name == "web"
        assert callable(WebPlugin.web.__wrapped__)

    def test_web_cache_path_is_a_module_level_callable(self):
        """``web_cache_path`` is a public routine of the plugin module."""
        assert callable(web_cache_path)
        assert web_cache_path.__module__ == "goga_tool_pybuggy.plugins.web_plugin"


def _make_pages_tree(tmp_path):
    """Create a one-fixture ``pages/admin/auth_page.py`` tree under tmp_path — a generated page module."""
    pages = tmp_path / "pages"
    (pages / "admin").mkdir(parents=True)
    (pages / "__init__.py").write_text("", encoding="utf-8")
    (pages / "admin" / "__init__.py").write_text("", encoding="utf-8")
    (pages / "admin" / "auth_page.py").write_text(
        "import pytest\n"
        "\n"
        "from goga_tool_pybuggy.web import BasePage\n"
        "from prettyplay import PrettyPlay\n"
        "\n"
        "\n"
        "class AuthPage(BasePage):\n"
        '    path = "/admin/login"\n'
        "\n"
        "\n"
        '@pytest.fixture(scope="function")\n'
        "def page_auth(web: PrettyPlay) -> AuthPage:\n"
        "    return AuthPage(web)\n",
        encoding="utf-8",
    )


class TestWebPluginDefaultDiscovery:
    """The ``pages/`` default of the constructor — the mirror of the api plugin's ``api/`` default."""

    def test_init_loaders_none_defaults_to_the_pages_package(self, tmp_path, monkeypatch):
        """Constructing without explicit loaders discovers the generated ``pages/`` tree."""
        monkeypatch.syspath_prepend(tmp_path)
        monkeypatch.chdir(tmp_path)
        _make_pages_tree(tmp_path)

        context: dict[str, object] = {}
        WebPlugin(context=context)

        assert context["pytest_plugins"] == ["pages.admin.auth_page"]

    def test_init_empty_loaders_disable_the_pages_package_default(self, tmp_path, monkeypatch):
        """An explicit empty loaders list disables the pages default — the ``install(loaders=[])`` form."""
        monkeypatch.syspath_prepend(tmp_path)
        monkeypatch.chdir(tmp_path)
        _make_pages_tree(tmp_path)

        context: dict[str, object] = {}
        WebPlugin(context=context, loaders=[])

        assert context["pytest_plugins"] == []

    def test_init_absent_pages_directory_is_silent(self, tmp_path, monkeypatch):
        """A project without ``pages/`` constructs cleanly — the default loader is required=False."""
        monkeypatch.chdir(tmp_path)

        context: dict[str, object] = {}
        WebPlugin(context=context)

        assert context["pytest_plugins"] == []

    def test_init_loader_section_joins_the_pages_default(self, tmp_path, monkeypatch):
        """The ``loader:`` section of web.yml joins the pages default — both sources land in one list."""
        monkeypatch.syspath_prepend(tmp_path)
        monkeypatch.chdir(tmp_path)
        _make_pages_tree(tmp_path)

        # A second package discovered through the loader section of the document.
        extra = tmp_path / "helpers"
        extra.mkdir()
        (extra / "__init__.py").write_text("", encoding="utf-8")
        (extra / "steps.py").write_text("import pytest\n\n\n@pytest.fixture\ndef helper():\n    return 1\n")

        document = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        document.parent.mkdir(parents=True)
        document.write_text("agent:\n  provider: openai\nloader:\n  packages:\n    - helpers\n")

        context: dict[str, object] = {}
        WebPlugin(context=context)

        assert set(context["pytest_plugins"]) == {"pages.admin.auth_page", "helpers.steps"}


class TestWebCachePath:
    """The pure cache-path computation: the module path relative to the root, class, node name."""

    def test_web_cache_path_shapes(self):
        """The module's path relative to the root heads the address; class items insert the
        class; the parametrize suffix addresses — one directory per parameter case."""

        class TestLogin:
            pass

        root = Path("/proj")
        plain = SimpleNamespace(
            path=Path("/proj/tests/test_search.py"),
            name="test_duckduckgo_search",
            originalname="test_duckduckgo_search",
        )
        grouped = SimpleNamespace(
            path=Path("/proj/tests/test_login.py"), name="test_foo", originalname="test_foo", cls=TestLogin
        )
        parametrized = SimpleNamespace(
            path=Path("/proj/tests/test_mod.py"), name="test_foo[x-1]", originalname="test_foo"
        )

        assert web_cache_path(plain, root) == "tests/.cache/test_search/test_duckduckgo_search"
        assert web_cache_path(grouped, root) == "tests/.cache/test_login/TestLogin/test_foo"
        assert web_cache_path(parametrized, root) == "tests/.cache/test_mod/test_foo[x-1]"

    def test_web_cache_path_module_directly_under_the_root_keeps_the_legacy_shape(self):
        """A module right in the root addresses ``.cache/<stem>/<name>`` — the legacy module-dir shape."""
        item = SimpleNamespace(path=Path("/proj/tests/test_mod.py"), name="test_foo")

        assert web_cache_path(item, Path("/proj/tests")) == ".cache/test_mod/test_foo"

    def test_web_cache_path_of_a_module_outside_the_root_raises(self):
        """A module outside the root is the caller's fallback signal."""
        item = SimpleNamespace(path=Path("/elsewhere/tests/test_mod.py"), name="test_foo")

        with pytest.raises(ValueError, match="is not in the subpath"):
            web_cache_path(item, Path("/proj"))

    def test_web_cache_path_sanitizes_unsafe_segment_characters(self):
        """Path-unsafe id characters flatten to dashes — the tail stays one directory."""
        item = SimpleNamespace(path=Path("/proj/tests/test_mod.py"), name="test_foo[a/b\\c:d]")

        assert web_cache_path(item, Path("/proj")) == "tests/.cache/test_mod/test_foo[a-b-c-d]"

    def test_web_cache_path_decodes_the_pytest_ascii_escape(self):
        """A non-latin id restored from pytest's ``\\u`` escape keeps a readable directory."""
        escaped = "test_edit[\\u0438\\u043c\\u044f \\u0438 \\u043e\\u0442\\u0447\\u0435\\u0441\\u0442\\u0432\\u043e]"
        item = SimpleNamespace(path=Path("/proj/tests/test_mod.py"), name=escaped)

        assert web_cache_path(item, Path("/proj")) == "tests/.cache/test_mod/test_edit[имя-и-отчество]"

    def test_web_cache_path_flattens_whitespace_runs_and_keeps_plain_names(self):
        """Space runs flatten to single dashes; an escaping-disabled run keeps the real letters."""
        spaced = SimpleNamespace(path=Path("/proj/tests/test_mod.py"), name="test_foo[a  b]")
        native = SimpleNamespace(path=Path("/proj/tests/test_mod.py"), name="test_foo[имя и отчество]")

        assert web_cache_path(spaced, Path("/proj")) == "tests/.cache/test_mod/test_foo[a-b]"
        assert web_cache_path(native, Path("/proj")) == "tests/.cache/test_mod/test_foo[имя-и-отчество]"


class TestWebPluginConfigure:
    """Configphase behavior: the group read, the hard cut, CLI authority, and the env scrub."""

    def test_configure_validates_document_and_scrubs_env(self, monkeypatch: pytest.MonkeyPatch):
        """``configure`` validates the document into the activation and scrubs the env layer."""
        monkeypatch.setenv("PRETTYPLAY_STRICT", "true")
        monkeypatch.setenv("PRETTYPLAY_BROWSER_SPEED", "10")
        monkeypatch.setenv("PYBUGGY_UNRELATED", "keep")

        plugin = _configured_plugin(monkeypatch)

        assert plugin.activation is not None
        assert plugin.activation.provider == "openai"
        assert "PRETTYPLAY_STRICT" not in os.environ
        assert "PRETTYPLAY_BROWSER_SPEED" not in os.environ
        assert os.environ["PYBUGGY_UNRELATED"] == "keep"

    def test_configure_maps_the_nested_document_into_the_activation(self, monkeypatch: pytest.MonkeyPatch):
        """Every nested group lands in its flat validation slot; the site value is the rendered one."""
        monkeypatch.setenv("SITE_HOST", "example.test")

        plugin = _configured_plugin(monkeypatch, document=NESTED_DOCUMENT)

        activation = plugin.activation
        assert activation.site.base_url == "https://example.test/app"  # rendered — never the raw template
        assert activation.provider == "openai"
        assert activation.base_url == "https://llm.example"  # agent.base_url — the flat LLM endpoint slot
        assert activation.model == "m"
        assert activation.generation_model == "g"
        assert activation.classification_model == "c"
        assert activation.generation_prompt == "gp"
        assert activation.classification_prompt == "cp"
        assert activation.interactive is False
        assert activation.generation_attempts == 3
        assert activation.healing_attempts == 2
        assert activation.llm_request_attempts == 3
        assert activation.request_max_tokens == 16384
        assert activation.send_screenshots is False
        assert activation.send_structure is True
        assert activation.generation_approve is True
        assert activation.probe_timeout == 0
        assert activation.cache_root == ""
        assert activation.polling_timeout == 30.0  # agent.polling.timeout — the flat polling pair
        assert activation.polling_delay == 0.5  # agent.polling.delay
        assert activation.strict is False
        assert activation.browser.name == "chrome"
        assert activation.browser.headless is False

    def test_configure_fills_library_defaults_from_surveyed_minimum(self, monkeypatch: pytest.MonkeyPatch):
        """The surveyed minimum validates into the library model; the omitted keys fill from defaults."""
        plugin = _configured_plugin(monkeypatch, document=SURVEYED_MINIMUM)

        assert isinstance(plugin.activation, PrettyConfig)
        assert plugin.activation.provider == "anthropic"
        assert plugin.activation.model == ""
        assert plugin.activation.polling_timeout is None
        assert plugin.activation.polling_delay == 0.5
        assert plugin.activation.site.base_url == ""
        assert plugin.activation.browser.name == "firefox"
        assert plugin.activation.browser.headless is True
        assert plugin.activation.strict is False

    def test_configure_renders_the_top_level_base_url_template_against_env(self, monkeypatch: pytest.MonkeyPatch):
        """The top-level base_url template renders once against the environment — the api pattern."""
        monkeypatch.setenv("STAGE", "staging")

        plugin = _configured_plugin(
            monkeypatch, document={**VALID_DOCUMENT, "base_url": "https://{{ STAGE }}.example.com"}
        )

        assert plugin.activation is not None
        assert plugin.activation.site.base_url == "https://staging.example.com"
        assert plugin.activation.base_url == ""  # the flat LLM endpoint is never touched by the routing

    def test_configure_top_level_base_url_reads_typed_cli_options(self, monkeypatch: pytest.MonkeyPatch):
        """A typed CLI option joins the rendering context; untyped ones never leak in."""
        monkeypatch.delenv("STAGE", raising=False)

        plugin = _configured_plugin(
            monkeypatch,
            document={**VALID_DOCUMENT, "base_url": "https://{{ env }}.example.com"},
            config=_FakePytestConfig(invocation_args=("--env", "dev"), cli_options={"env": "dev"}),
        )

        assert plugin.activation is not None
        assert plugin.activation.site.base_url == "https://dev.example.com"

    def test_configure_top_level_base_url_plain_url_renders_to_itself(self, monkeypatch: pytest.MonkeyPatch):
        """A placeholder-free top-level base_url stays verbatim through the render."""
        plugin = _configured_plugin(monkeypatch, document={**VALID_DOCUMENT, "base_url": "https://example.com"})

        assert plugin.activation is not None
        assert plugin.activation.site.base_url == "https://example.com"

    def test_configure_base_url_unknown_variable_fails_configphase(self, monkeypatch: pytest.MonkeyPatch):
        """An unknown template variable raises at configphase — the raw render error, no wrapping."""
        from jinja2 import UndefinedError

        with pytest.raises(UndefinedError):
            _configured_plugin(
                monkeypatch, document={**VALID_DOCUMENT, "base_url": "https://{{ missing }}.example.com"}
            )

    def test_configure_base_url_non_string_rides_into_validation(self, monkeypatch: pytest.MonkeyPatch):
        """A non-string top-level base_url skips the render and fails the site slot error, not a TypeError."""
        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            _configured_plugin(monkeypatch, document={**VALID_DOCUMENT, "base_url": [1, 2]})

        detail = str(excinfo.value.__cause__)

        assert "site.base_url" in detail
        assert "base_url" in detail  # the site slot path carries the flat field name as its tail

    def test_configure_empty_top_level_base_url_keeps_the_agent_endpoint(self, monkeypatch: pytest.MonkeyPatch):
        """An explicit empty top-level base_url validates as unset — the agent endpoint stays the LLM one."""
        plugin = _configured_plugin(
            monkeypatch,
            document={"base_url": "", "agent": {"provider": "openai", "base_url": "https://llm.example"}},
        )

        assert plugin.activation is not None
        assert plugin.activation.site.base_url == ""
        assert plugin.activation.base_url == "https://llm.example"

    def test_configure_installs_the_event_log_formatter_unconditionally(self, monkeypatch: pytest.MonkeyPatch):
        """``configure`` lands the console formatter on the ``prettyplay`` logger — not allure-gated.

        The requirement pins the install as unconditional: with the guarded allure import
        resolved to ``None`` the formatter still lands, at INFO, exactly once.
        """
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        logger = logging.getLogger("prettyplay")
        logger.handlers.clear()
        logger.setLevel(logging.WARNING)

        _configured_plugin(monkeypatch)

        assert logger.level == logging.INFO
        assert [type(handler.formatter) for handler in logger.handlers] == [EventLogFormatter]

    def test_configure_registers_the_generation_prompt_marker(self, monkeypatch: pytest.MonkeyPatch):
        """``configure`` registers the per-test generation-prompt marker with a help line."""
        config = _FakePytestConfig()
        plugin = _configured_plugin(monkeypatch, config=config)

        assert any(name == "markers" and "pybuggy_generation_prompt" in line for name, line in config.lines)
        assert plugin.activation is not None

    def test_configure_registers_marker_and_installs_formatter(self, monkeypatch: pytest.MonkeyPatch):
        """One configure run registers the marker and installs the formatter — the two standing side effects."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        logger = logging.getLogger("prettyplay")
        logger.handlers.clear()
        logger.setLevel(logging.WARNING)
        config = _FakePytestConfig()

        _configured_plugin(monkeypatch, config=config)

        assert any(name == "markers" and "pybuggy_generation_prompt" in line for name, line in config.lines)
        assert logger.level == logging.INFO
        assert [type(handler.formatter) for handler in logger.handlers] == [EventLogFormatter]

    def test_configure_registers_the_marker_before_the_document_gates(self, monkeypatch: pytest.MonkeyPatch):
        """The registration precedes the gates — the marker line is recorded even in a failing run."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", {"agent": {"provider": "nope"}}, raising=False)
        config = _FakePytestConfig()
        plugin.init_pytest_config(config)

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document"):
            plugin.configure()

        assert any(name == "markers" for name, _ in config.lines)

    def test_configure_reads_typed_cli_flags_raw(self, monkeypatch: pytest.MonkeyPatch):
        """Typed ``--strict-mode`` and ``--interactive`` force the modes on over denied document values."""
        document = {
            "strict": False,
            "agent": {"provider": "openai", "interactive": False},
            "browser": {"name": "chromium"},
        }

        plugin = _configured_plugin(
            monkeypatch, document=document, config=_FakePytestConfig(strict_mode=True, interactive=True)
        )

        assert plugin.strict is True
        assert plugin.interactive is True

    def test_configure_applies_cli_authority(self, monkeypatch: pytest.MonkeyPatch):
        """A typed ``--strict-mode`` flag beats an explicit ``strict: false`` in the document."""
        document = {"agent": {"provider": "openai"}, "browser": {"name": "chromium"}, "strict": False}
        flagged = _configured_plugin(monkeypatch, document=document, config=_FakePytestConfig(strict_mode=True))
        unflagged = _configured_plugin(monkeypatch, document=document)

        assert flagged.strict is True
        assert unflagged.strict is False

    def test_configure_applies_cli_authority_interactive_flag(self, monkeypatch: pytest.MonkeyPatch):
        """A typed ``--interactive`` flag beats an explicit ``agent.interactive: false`` in the document."""
        document = {"agent": {"provider": "openai", "interactive": False}, "browser": {"name": "chromium"}}
        flagged = _configured_plugin(monkeypatch, document=document, config=_FakePytestConfig(interactive=True))
        unflagged = _configured_plugin(monkeypatch, document=document)

        assert flagged.interactive is True
        assert unflagged.interactive is False

    def test_configure_applies_cli_authority_browser_endpoint(self, monkeypatch: pytest.MonkeyPatch):
        """A typed ``--browser-endpoint`` beats the document's ``browser.endpoint``; untyped keeps it."""
        document = {"agent": {"provider": "openai"}, "browser": {"name": "chromium", "endpoint": "wss://doc.example"}}
        flagged = _configured_plugin(
            monkeypatch, document=document, config=_FakePytestConfig(browser_endpoint="ws://flag.example")
        )
        unflagged = _configured_plugin(monkeypatch, document=document)

        assert flagged.activation is not None
        assert flagged.activation.browser.endpoint == "ws://flag.example"
        assert unflagged.activation is not None
        assert unflagged.activation.browser.endpoint == "wss://doc.example"

    def test_configure_injects_typed_endpoint_into_browser_copy(self, monkeypatch: pytest.MonkeyPatch):
        """The typed endpoint lands on the activation's browser; the read document gains no key."""
        document = {"agent": {"provider": "openai"}, "browser": {"name": "chromium"}}

        plugin = _configured_plugin(
            monkeypatch, document=document, config=_FakePytestConfig(browser_endpoint="ws://127.0.0.1:9222")
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == "ws://127.0.0.1:9222"
        assert "endpoint" not in document["browser"]

    def test_configure_browser_endpoint_creates_the_missing_browser_section(self, monkeypatch: pytest.MonkeyPatch):
        """A typed flag on a document without the browser section validates the created section."""
        plugin = _configured_plugin(
            monkeypatch,
            document={"agent": {"provider": "openai"}},
            config=_FakePytestConfig(browser_endpoint="ws://flag.example"),
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == "ws://flag.example"
        assert plugin.activation.browser.name == "chromium"

    def test_configure_browser_endpoint_overrides_a_null_browser_section(self, monkeypatch: pytest.MonkeyPatch):
        """A ``browser:`` null document with a typed flag validates the created section."""
        plugin = _configured_plugin(
            monkeypatch,
            document={"agent": {"provider": "openai"}, "browser": None},
            config=_FakePytestConfig(browser_endpoint="ws://flag.example"),
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == "ws://flag.example"

    def test_configure_empty_typed_endpoint_forces_local_launch(self, monkeypatch: pytest.MonkeyPatch):
        """A typed empty flag applies verbatim — it clears the document endpoint (the local launch)."""
        plugin = _configured_plugin(
            monkeypatch,
            document={
                "agent": {"provider": "openai"},
                "browser": {"name": "chromium", "endpoint": "wss://doc.example"},
            },
            config=_FakePytestConfig(browser_endpoint=""),
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == ""

    def test_configure_fails_configphase_on_invalid_typed_endpoint(self, monkeypatch: pytest.MonkeyPatch):
        """A typed non-URL endpoint fails the same document gate at configphase."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(
            plugin,
            "plugin_config",
            {"agent": {"provider": "openai"}, "browser": {"name": "chromium"}},
            raising=False,
        )
        plugin.init_pytest_config(_FakePytestConfig(browser_endpoint="not-an-endpoint"))

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "ws/wss or http/https" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_does_not_mutate_the_read_document(self, monkeypatch: pytest.MonkeyPatch):
        """The endpoint injection works on a copy — the document the reader supplied stays intact."""
        document = {
            "agent": {"provider": "openai"},
            "browser": {"name": "chromium", "endpoint": "wss://doc.example"},
        }
        plugin = _configured_plugin(
            monkeypatch, document=document, config=_FakePytestConfig(browser_endpoint="ws://flag.example")
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == "ws://flag.example"
        assert document["browser"]["endpoint"] == "wss://doc.example"
        assert set(document["browser"]) == {"name", "endpoint"}

    def test_configure_drops_the_pipelines_section_before_validation(self, monkeypatch: pytest.MonkeyPatch):
        """The foreign ``pipelines`` section (the web autonomy axis) is dropped from the copy —
        the document with it still validates; the read document keeps it."""
        document = {
            "agent": {"provider": "openai"},
            "browser": {"name": "chromium"},
            "pipelines": {"web.automate": {"autonomous": True}},
        }
        plugin = _configured_plugin(monkeypatch, document=document)

        assert plugin.activation is not None
        assert plugin.activation.provider == "openai"
        assert document["pipelines"] == {"web.automate": {"autonomous": True}}

    def test_configure_resolves_modes_from_the_validated_document(self, monkeypatch: pytest.MonkeyPatch):
        """String-typed mode values resolve through the validated model — never the raw parse.

        The document routes its values uncast; the resolved modes must mirror the validated
        activation instead, so a document the model reads as false never flips a mode on (an
        accidentally interactive run could hang CI).
        """
        document = {
            "strict": "false",
            "agent": {"provider": "openai", "interactive": "no"},
            "browser": {"name": "chromium"},
        }
        unflagged = _configured_plugin(monkeypatch, document=document)
        flagged = _configured_plugin(
            monkeypatch, document=document, config=_FakePytestConfig(strict_mode=True, interactive=True)
        )

        assert unflagged.activation is not None
        assert unflagged.activation.strict is False
        assert unflagged.activation.interactive is False
        assert unflagged.strict is False
        assert unflagged.interactive is False
        assert flagged.strict is True
        assert flagged.interactive is True

    def test_configure_fails_configphase_on_flat_layout_document(self, monkeypatch: pytest.MonkeyPatch):
        """THE hard cut: a former flat document fails naming web.yml and every offending key.

        No dual read, no rescue — the flat directives are top-level unknowns now, and the error
        carries the migration guidance (the LLM directives under agent, the site address to the
        top-level base_url).
        """
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", OLD_FLAT_DOCUMENT, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match="unknown top-level keys") as excinfo:
            plugin.configure()

        message = str(excinfo.value)

        for fragment in ("web.yml", "provider", "site", "model", "polling_timeout", "polling_delay"):
            assert fragment in message
        # The offending keys ride in document order — the declaration order of the flat file.
        assert "unknown top-level keys — provider, model, site, polling_timeout, polling_delay;" in message
        assert "the grouped web.yml layout carries strict, base_url, agent, browser" in message
        assert "the former flat layout is gone" in message
        assert plugin.activation is None

    def test_configure_fails_configphase_on_unknown_top_level_key(self, monkeypatch: pytest.MonkeyPatch):
        """A single foreign top-level key fails the hard cut naming it — never the nested groups."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", {**NESTED_DOCUMENT, "extra": 1}, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match="unknown top-level keys") as excinfo:
            plugin.configure()

        message = str(excinfo.value)

        assert "web.yml" in message
        assert "extra" in message
        assert "provider" not in message  # the nested groups are never named by the top-level gate
        assert plugin.activation is None

    @pytest.mark.parametrize(
        ("document", "named"),
        [
            ({2: "x", "provider": "openai"}, "2"),
            ({True: "x", "provider": "openai"}, "True"),
        ],
        ids=["numeric-key", "bool-key"],
    )
    def test_configure_fails_configphase_on_scalar_top_level_key(
        self, monkeypatch: pytest.MonkeyPatch, document, named
    ):
        """A scalar YAML key (a number, a YAML 1.1 bool) is named by the hard cut, not crashed on.

        The YAML reader parses ``2:``/``on:`` to a non-string key; the hard-cut message coerces it
        to text, so the run fails with the clean configphase error instead of a TypeError.
        """
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", document, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match="unknown top-level keys") as excinfo:
            plugin.configure()

        message = str(excinfo.value)

        assert named in message
        assert "provider" in message
        assert plugin.activation is None

    def test_configure_fails_configphase_on_unknown_agent_key(self, monkeypatch: pytest.MonkeyPatch):
        """A mistyped agent key rides dotted into the validation — the library forbid rule names its path."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", {"agent": {"provider": "openai", "foo": 1}}, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "agent.foo" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_unknown_polling_key(self, monkeypatch: pytest.MonkeyPatch):
        """A mistyped polling key rides as ``agent.polling.<key>`` — the forbid rule names its path."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(
            plugin,
            "plugin_config",
            {"agent": {"provider": "openai", "polling": {"timeout": None, "foo": 1}}},
            raising=False,
        )
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "agent.polling.foo" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_scalar_agent_section(self, monkeypatch: pytest.MonkeyPatch):
        """A scalar agent section rides whole — the library shape rule rejects it naming ``agent``."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", {"agent": "openai"}, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "agent" in str(excinfo.value.__cause__)
        assert "extra_forbidden" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_scalar_polling_section(self, monkeypatch: pytest.MonkeyPatch):
        """A scalar polling section rides whole — the shape rule names its dotted path."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", {"agent": {"provider": "openai", "polling": 5}}, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "agent.polling" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_invalid_document(self, monkeypatch: pytest.MonkeyPatch):
        """A structurally invalid document fails the run naming the document; the detail chained."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", {"agent": {"provider": "nope"}}, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert isinstance(excinfo.value.__cause__, ValidationError)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_unparsable_document(self, monkeypatch: pytest.MonkeyPatch):
        """A document the config reader cannot parse surfaces as the clean wrap, cause chained."""
        plugin = _RefusingPlugin(context={})
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: unparsable document.*bad indentation") as excinfo:
            plugin.configure()

        assert isinstance(excinfo.value.__cause__, YAMLError)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_empty_document(self, monkeypatch: pytest.MonkeyPatch):
        """An empty document fails naming the document and the surveyed minimum it must carry."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", {}, raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: the document is empty") as excinfo:
            plugin.configure()

        message = str(excinfo.value)

        assert "the agent group with provider and the browser group with name" in message
        assert plugin.activation is None

    def test_configure_fails_configphase_on_non_mapping_document(self, monkeypatch: pytest.MonkeyPatch):
        """A document parsing to a non-mapping root fails naming the document."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(plugin, "plugin_config", ["not", "a", "mapping"], raising=False)
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: the document must parse to a mapping"):
            plugin.configure()

        assert plugin.activation is None

    def test_configure_agent_polling_partial_applies_half(self, monkeypatch: pytest.MonkeyPatch):
        """A partial polling subgroup maps its present key only — the absent one keeps the library default."""
        plugin = _configured_plugin(
            monkeypatch,
            document={"agent": {"provider": "openai", "polling": {"timeout": 30}}, "browser": {"name": "chromium"}},
        )

        assert plugin.activation is not None
        assert plugin.activation.polling_timeout == 30
        assert plugin.activation.polling_delay == 0.5

    def test_configure_absent_agent_group_keeps_library_defaults(self, monkeypatch: pytest.MonkeyPatch):
        """A browser-only document validates — the omitted agent scalars fill from the library defaults."""
        plugin = _configured_plugin(monkeypatch, document={"browser": {"name": "chromium"}})

        assert plugin.activation is not None
        assert plugin.activation.provider == "openai"

    def test_configure_null_agent_and_browser_groups_with_typed_endpoint(self, monkeypatch: pytest.MonkeyPatch):
        """Null groups are absent ones — the typed endpoint still creates the browser group."""
        plugin = _configured_plugin(
            monkeypatch,
            document={"agent": None, "browser": None},
            config=_FakePytestConfig(browser_endpoint="ws://flag.example"),
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == "ws://flag.example"
        assert plugin.activation.provider == "openai"  # the agent null rides as absent — the default applies

    def test_configure_fails_configphase_on_off_matrix_browser_name(self, monkeypatch: pytest.MonkeyPatch):
        """The library semantic validators run at activation — an off-matrix name fails at configphase."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(
            plugin, "plugin_config", {"agent": {"provider": "openai"}, "browser": {"name": "safari"}}, raising=False
        )
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "must be one of" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_accepts_http_cdp_endpoint(self, monkeypatch: pytest.MonkeyPatch):
        """prettyplay 0.0.4: an http/https endpoint addresses a CDP browser of the chromium family."""
        plugin = _configured_plugin(
            monkeypatch,
            document={
                "agent": {"provider": "openai"},
                "browser": {"name": "chromium", "endpoint": "https://cdp.example"},
            },
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == "https://cdp.example"

    def test_configure_fails_configphase_on_document_endpoint(self, monkeypatch: pytest.MonkeyPatch):
        """A document endpoint that is neither ws/wss nor http/https fails the library validator."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(
            plugin,
            "plugin_config",
            {"agent": {"provider": "openai"}, "browser": {"name": "chromium", "endpoint": "not-an-endpoint"}},
            raising=False,
        )
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "ws/wss or http/https" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_out_of_range_speed(self, monkeypatch: pytest.MonkeyPatch):
        """An out-of-range speed fails the library pace validator at activation."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(
            plugin, "plugin_config", {"agent": {"provider": "openai"}, "browser": {"speed": 200}}, raising=False
        )
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "0-100" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_fails_configphase_on_scalar_browser_section(self, monkeypatch: pytest.MonkeyPatch):
        """A scalar browser section rides whole into the validation — the library rejects it."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(
            plugin, "plugin_config", {"agent": {"provider": "openai"}, "browser": "chromium"}, raising=False
        )
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: invalid web config document") as excinfo:
            plugin.configure()

        assert "browser" in str(excinfo.value.__cause__)
        assert plugin.activation is None

    def test_configure_scalar_browser_with_typed_endpoint_creates_the_group(self, monkeypatch: pytest.MonkeyPatch):
        """A typed endpoint over a scalar browser creates the group — the invalid scalar never rides.

        The injection step copies the document browser only when it is a mapping; a scalar is
        replaced by a fresh group, so the run proceeds on the library browser defaults.
        """
        plugin = _configured_plugin(
            monkeypatch,
            document={"agent": {"provider": "openai"}, "browser": "chromium"},
            config=_FakePytestConfig(browser_endpoint="ws://127.0.0.1:9222"),
        )

        assert plugin.activation is not None
        assert plugin.activation.browser.endpoint == "ws://127.0.0.1:9222"
        assert plugin.activation.browser.name == "chromium"  # the library default — the scalar is replaced

    def test_configure_walks_the_abstract_mapping_interface(self, monkeypatch: pytest.MonkeyPatch):
        """The document gate and the nested walk branch on the abstract ``Mapping`` — a non-dict
        mapping (a ``MappingProxyType``) passes where a ``dict``-narrowed gate would reject it;
        a null group never reaches the payload, the library default applies."""
        plugin = WebPlugin(context={})
        monkeypatch.setattr(
            plugin,
            "plugin_config",
            MappingProxyType({"agent": None, "browser": {"name": "firefox"}}),
            raising=False,
        )
        plugin.init_pytest_config(_FakePytestConfig())
        plugin.configure()

        assert plugin.activation is not None
        assert plugin.activation.browser.name == "firefox"
        assert plugin.activation.provider == "openai"


class TestWebPluginConfigureRealDocument:
    """Configphase against the real on-disk document — the pluginator read seam."""

    def test_configure_reads_the_real_document_from_the_standard_path(self, web_config):
        """A valid nested document at the fixed path configures the plugin through the real reader."""
        web_config(
            "strict: false\n"
            "agent:\n"
            "  provider: anthropic\n"
            "  generation_model: g\n"
            "  classification_model: c\n"
            "browser:\n"
            "  name: firefox\n"
            "  headless: false\n"
        )

        plugin = WebPlugin(context={})
        plugin.init_pytest_config(_FakePytestConfig())
        plugin.configure()

        assert plugin.activation is not None
        assert plugin.activation.provider == "anthropic"
        assert plugin.activation.browser.name == "firefox"
        assert plugin.activation.browser.headless is False

    def test_configure_fails_on_an_unparsable_real_document(self, web_config):
        """A malformed document on disk fails configphase with the parse cause chained."""
        web_config("agent: [unclosed\n")

        plugin = WebPlugin(context={})
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: unparsable document") as excinfo:
            plugin.configure()

        assert isinstance(excinfo.value.__cause__, YAMLError)
        assert plugin.activation is None

    def test_configure_reports_a_non_mapping_real_document_as_empty(self, web_config):
        """A list document collapses to the reader's empty default — the empty-document rejection.

        The pluginator reader replaces a non-mapping parse with its default (empty) config, so
        the user-facing failure of such a file is the empty-document error, not the mapping one.
        """
        web_config("- just\n- a list\n")

        plugin = WebPlugin(context={})
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match="the document is empty"):
            plugin.configure()

        assert plugin.activation is None

    def test_configure_fails_the_real_document_on_the_hard_cut(self, web_config):
        """An old flat document on disk fails configphase naming the flat top-level keys."""
        web_config(
            "provider: openai\n"
            "generation_model: g\n"
            "classification_model: c\n"
            "browser:\n"
            "  name: firefox\n"
            "polling_timeout: 30\n"
        )

        plugin = WebPlugin(context={})
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match="unknown top-level keys") as excinfo:
            plugin.configure()

        message = str(excinfo.value)

        assert "provider" in message
        assert "generation_model" in message
        assert "classification_model" in message
        assert "polling_timeout" in message
        assert plugin.activation is None


class TestWebPluginWebFixture:
    """The function-scope ``web`` fixture: address, config, guarded hooks, lifecycle."""

    def test_web_fixture_builds_address_and_cleanup(self, monkeypatch: pytest.MonkeyPatch):
        """The runtime is addressed from the item, cleanup-disabled, allure-absent, closed."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(monkeypatch)
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        runtime = next(generator)

        assert runtime is made[0]
        assert made[0].cache_key == "test_a"
        assert made[0].cache_path == "tests/.cache/test_a/test_a"  # module path under the rootdir, cache above the stem
        assert made[0].cleanup is False
        assert made[0].config.cache_root == str(Path("/proj"))  # the rootdir — one shared root
        assert made[0].config.browser.name == "chrome"
        assert made[0].added_hooks == []
        assert made[0].entered

        with pytest.raises(StopIteration):
            next(generator)

        assert made[0].exited

    def test_web_fixture_addresses_each_parameter_case_apart(self, monkeypatch: pytest.MonkeyPatch):
        """A parametrized item addresses its own cache directory — the suffix rides the path."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(monkeypatch)
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a[x-1]", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].cache_key == "test_a[x-1]"
        assert made[0].cache_path == "tests/.cache/test_a/test_a[x-1]"

    def test_web_fixture_carries_the_typed_endpoint(self, monkeypatch: pytest.MonkeyPatch):
        """The typed endpoint flows through the activation into the runtime config unchanged."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(
            monkeypatch,
            document={"agent": {"provider": "openai"}, "browser": {"name": "chromium"}},
            config=_FakePytestConfig(browser_endpoint="ws://flag.example"),
        )
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.browser.endpoint == "ws://flag.example"

    def test_web_fixture_closes_runtime_when_test_fails(self, monkeypatch: pytest.MonkeyPatch):
        """An exception raised in the test body still closes the runtime — no browser leak."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(monkeypatch)
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        with pytest.raises(AssertionError, match="test failed"):
            generator.throw(AssertionError("test failed"))

        assert made[0].exited

    def test_web_fixture_honors_cache_root_key(self, monkeypatch: pytest.MonkeyPatch):
        """A non-empty ``agent.cache_root`` in the document passes through without the item override."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(
            monkeypatch,
            document={"agent": {"provider": "openai", "cache_root": "/tmp/webcache"}, "browser": {"name": "chromium"}},
        )
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.cache_root == "/tmp/webcache"

    def test_web_fixture_modes_mirror_the_validated_document(self, monkeypatch: pytest.MonkeyPatch):
        """A string-typed ``strict: "false"`` document builds a non-strict runtime config.

        The raw parse never reaches the prettyplay config — the modes flow through the validated
        activation and the CLI flags only, so no bare cast can turn a denied mode on.
        """
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(
            monkeypatch,
            document={
                "strict": "false",
                "agent": {"provider": "openai", "interactive": "no"},
                "browser": {"name": "chromium"},
            },
        )
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.strict is False
        assert made[0].config.interactive is False

    def test_web_fixture_without_configure_raises_runtime_error(self, monkeypatch: pytest.MonkeyPatch):
        """Driving the fixture on an unconfigured plugin names the missing configure step."""
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        with pytest.raises(RuntimeError, match="not configured"):
            next(WebPlugin.web.__wrapped__(WebPlugin(context={}), request))

        assert made == []

    def test_web_fixture_attaches_allure_hooks_when_importable(self, monkeypatch: pytest.MonkeyPatch):
        """An importable allure attaches the reporting hooks to the runtime exactly once."""
        monkeypatch.setattr(allure_hooks_module, "allure", object())
        plugin = _configured_plugin(monkeypatch)
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert len(made[0].added_hooks) == 1
        assert isinstance(made[0].added_hooks[0], AllureStepHooks)

    def test_web_fixture_falls_back_for_a_module_outside_the_root(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ):
        """A test module outside the rootdir keeps the legacy address — the module's own
        directory as the root, the cache segment above the module stem; never the cwd."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        monkeypatch.chdir(tmp_path)
        plugin = _configured_plugin(monkeypatch)
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/elsewhere/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.cache_root == str(Path("/elsewhere/tests").resolve())
        assert made[0].cache_path == ".cache/test_a/test_a"

    def test_web_fixture_never_reads_the_cwd_for_the_root(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """The default root is the rootdir of the run — the cwd of the moment never enters it."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        monkeypatch.chdir(tmp_path)
        plugin = _configured_plugin(monkeypatch)
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.cache_root == str(Path("/proj"))

    def test_web_fixture_collects_prompt_extras_in_written_order(self, monkeypatch: pytest.MonkeyPatch):
        """The marker texts apply in written order (top decorator first), joined by one newline."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(
            monkeypatch, document={"agent": {"provider": "openai"}, "browser": {"name": "chromium"}}
        )
        made = _wire_recording_prettyplay(monkeypatch)
        markers = [
            pytest.mark.pybuggy_generation_prompt(text="bottom text").mark,
            pytest.mark.pybuggy_generation_prompt(text="top text").mark,
        ]
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a", markers=markers)

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.generation_prompt == "top text\nbottom text"
        assert made[0].cleanup is False
        assert made[0].cache_key == "test_a"

    def test_web_fixture_appends_extras_to_the_document_prompt(self, monkeypatch: pytest.MonkeyPatch):
        """The document prompt comes first, the per-test extras second, one newline between."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(
            monkeypatch,
            document={
                "agent": {"provider": "openai", "generation_prompt": "global instructions"},
                "browser": {"name": "chromium"},
            },
        )
        made = _wire_recording_prettyplay(monkeypatch)
        markers = [
            pytest.mark.pybuggy_generation_prompt(text="extra two").mark,
            pytest.mark.pybuggy_generation_prompt(text="extra one").mark,
        ]
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a", markers=markers)

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.generation_prompt == "global instructions\nextra one\nextra two"

    def test_web_fixture_without_markers_builds_the_unchanged_config(self, monkeypatch: pytest.MonkeyPatch):
        """No markers — the runtime config is exactly the activation, no cross-test leakage."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(
            monkeypatch, document={"agent": {"provider": "openai"}, "browser": {"name": "chromium"}}
        )
        made = _wire_recording_prettyplay(monkeypatch)
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a")

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.generation_prompt == plugin.activation.generation_prompt == ""
        assert made[0].config.provider == "openai"

    def test_web_fixture_ignores_a_marker_without_the_text_kwarg(self, monkeypatch: pytest.MonkeyPatch):
        """A hand-written marker without ``text`` contributes nothing — never a setup crash."""
        monkeypatch.setattr(allure_hooks_module, "allure", None)
        plugin = _configured_plugin(
            monkeypatch, document={"agent": {"provider": "openai"}, "browser": {"name": "chromium"}}
        )
        made = _wire_recording_prettyplay(monkeypatch)
        markers = [
            pytest.mark.pybuggy_generation_prompt.mark,
            pytest.mark.pybuggy_generation_prompt(text="real text").mark,
        ]
        request = _request_for("/proj/tests/test_a.py", "test_a", "test_a", markers=markers)

        generator = WebPlugin.web.__wrapped__(plugin, request)
        next(generator)

        assert made[0].config.generation_prompt == "real text"


class TestWebPluginDiscovery:
    """The install-time fixture discovery of the web document's ``loader:`` section."""

    @staticmethod
    def _make_presets_tree(tmp_path: Path):
        """Create a one-fixture ``presets/orders/api.py`` package tree under ``tmp_path``."""
        presets = tmp_path / "presets"
        (presets / "orders").mkdir(parents=True)
        (presets / "__init__.py").write_text("")
        (presets / "orders" / "__init__.py").write_text("")
        (presets / "orders" / "api.py").write_text(
            "import pytest\n\n\n@pytest.fixture\ndef get_orders():\n    return 1\n"
        )

    def _write_web_document(self, tmp_path: Path) -> None:
        """Write a web document carrying the agent group, the browser, and a ``loader:`` section."""
        document = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        document.parent.mkdir(parents=True)
        document.write_text(
            "agent:\n  provider: openai\nbrowser:\n  name: chromium\nloader:\n  packages:\n    - presets\n",
            encoding="utf-8",
        )

    def test_loader_section_discovers_and_never_rides_into_the_validation(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ):
        """The web document's ``loader:`` section wires an external fixture package into the run
        at construction, and configure treats the section as a foreign one — never an unknown
        key failing the gate."""
        self._make_presets_tree(tmp_path)
        self._write_web_document(tmp_path)
        monkeypatch.syspath_prepend(tmp_path)
        monkeypatch.chdir(tmp_path)

        context: dict[str, Any] = {}
        plugin = WebPlugin(context=context)

        assert context["pytest_plugins"] == ["presets.orders.api"]

        plugin.init_pytest_config(_FakePytestConfig())
        plugin.configure()

        assert plugin.activation is not None
        assert plugin.activation.provider == "openai"

    def test_explicit_loaders_join_the_section(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """The explicit construction loaders run in addition to the document's section."""
        self._make_presets_tree(tmp_path)

        document = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        document.parent.mkdir(parents=True)
        document.write_text("agent:\n  provider: openai\nbrowser:\n  name: chromium\n", encoding="utf-8")
        monkeypatch.syspath_prepend(tmp_path)
        monkeypatch.chdir(tmp_path)

        context: dict[str, Any] = {}

        WebPlugin(context=context, loaders=[ModuleLoader("presets.orders.api", required=False)])

        assert context["pytest_plugins"] == ["presets.orders.api"]

    def test_loader_only_document_still_fails_the_empty_gate(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """A document carrying only the foreign sections fails the empty gate — it must still
        carry at least the agent group with provider and the browser group with name."""
        document = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        document.parent.mkdir(parents=True)
        document.write_text("loader:\n  modules:\n    - {name: presets, required: false}\n", encoding="utf-8")
        monkeypatch.chdir(tmp_path)

        plugin = WebPlugin(context={})
        plugin.init_pytest_config(_FakePytestConfig())

        with pytest.raises(ValueError, match=r"web\.yml: the document is empty"):
            plugin.configure()
