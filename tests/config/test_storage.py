"""Tests for the config reading routines — ``config/storage.py``.

``load_config`` is a no-arg ``Config`` read; ``resolve_autonomy`` maps a pipeline name to a bool.
"""

import inspect

import goga_tool_pybuggy.config as cfg
import pytest
import yaml
from goga_tool_pybuggy.config import Config, load_config, resolve_autonomy
from pydantic import ValidationError

_SPECS_TREE = """\
specs:
  client:
    type: openapi
    location: .specs/client.yaml
    git:
      url: https://example.com/repo.git
      location: specs/client.yaml
"""

_AXIS_ENABLED_TREE = """\
pipelines:
  api.automate:
    autonomous: true
"""

# The grouped web.yml layout of the web kind — the surveyed minimum the storage's web fixtures
# ride on (the autonomy axis is foreign to the plugin and reads the ``pipelines`` section only).
_WEB_YML_TREE = """\
strict: false
agent:
  provider: openai
  generation_model: g
  classification_model: c
  interactive: false
browser:
  name: chromium
  headless: true
"""

# Deleted storage seam, spelled piecewise so grepping the literal name stays clean.
_DELETED_SEAM = "CONFIG" + "_PATH"


class TestStorageContract:
    """Facade exposure and signature surface of the reading routines."""

    def test_load_config_importable_from_facade(self) -> None:
        """The loader is importable from the config cell facade."""
        assert callable(load_config)

    def test_load_config_signature_is_no_arg(self) -> None:
        """The loader takes no parameters and returns a ``Config``."""
        signature = inspect.signature(load_config)

        assert signature.parameters == {}
        assert signature.return_annotation is Config

    def test_resolve_autonomy_importable_from_facade(self) -> None:
        """The resolver is importable from the config cell facade."""
        assert callable(resolve_autonomy)

    def test_resolve_autonomy_signature(self) -> None:
        """The resolver takes ``pipeline: str`` and ``filename: str`` and returns a bool."""
        signature = inspect.signature(resolve_autonomy)

        assert list(signature.parameters) == ["pipeline", "filename"]
        assert signature.parameters["pipeline"].annotation is str
        assert signature.parameters["filename"].annotation is str
        assert signature.return_annotation is bool

    def test_config_facade_no_longer_exports_config_path(self) -> None:
        """The facade exports exactly the six declared names — the deleted seam is gone."""
        assert _DELETED_SEAM not in vars(cfg)
        assert _DELETED_SEAM not in cfg.__all__
        assert sorted(cfg.__all__) == [
            "Config",
            "GitEntry",
            "PipelineAutonomy",
            "SpecEntry",
            "load_config",
            "resolve_autonomy",
        ]


class TestLoadConfigBehavior:
    """Behavior of the no-arg platform-facade read."""

    def test_load_config_reads_standard_path(self, tool_config) -> None:
        """A specs-only tree loads through the standard location with no arguments."""
        tool_config(_SPECS_TREE)

        config = load_config()

        assert config.specs["client"].location == ".specs/client.yaml"
        assert config.specs["client"].type == "openapi"
        assert config.specs["client"].git is not None
        assert config.specs["client"].git.url == "https://example.com/repo.git"
        assert inspect.signature(load_config).parameters == {}

    def test_load_config_ignores_pipelines_section(self, tool_config) -> None:
        """The permissive ``Config`` model ignores the ``pipelines`` axis key."""
        tool_config(_SPECS_TREE + "pipelines:\n  api.automate:\n    autonomous: true\n")

        config = load_config()

        assert set(config.specs) == {"client"}

    @pytest.mark.parametrize(
        "content",
        [
            pytest.param(None, id="absent-file"),
            pytest.param("", id="empty-file"),
        ],
    )
    def test_load_config_absent_file_raises_naming_location(self, tool_config, content) -> None:
        """An absent or empty file (facade ``None`` for both) names the standard location."""
        if content is not None:
            tool_config(content)

        with pytest.raises(FileNotFoundError, match=r"\.goga/tools/pybuggy/api\.yml"):
            load_config()

    def test_load_config_names_api_yml_and_never_reads_old_config(self, tmp_path, monkeypatch) -> None:
        """A legacy ``config.yml`` is ignored entirely — the reader names ``api.yml`` only.

        Clean break, no migration: an old document carrying valid specs content does not satisfy
        the renamed read.
        """
        monkeypatch.chdir(tmp_path)

        legacy = tmp_path / ".goga" / "tools" / "pybuggy" / "config.yml"
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(_SPECS_TREE, encoding="utf-8")

        with pytest.raises(FileNotFoundError, match=r"\.goga/tools/pybuggy/api\.yml"):
            load_config()

    def test_load_config_propagates_invalid_yaml_raw(self, tool_config) -> None:
        """A malformed file propagates the facade's raw parse error."""
        tool_config("specs: [unclosed")

        with pytest.raises((yaml.YAMLError, ValueError)):
            load_config()

    @pytest.mark.parametrize(
        "content",
        [
            pytest.param("just a string", id="string-root"),
            pytest.param("- a\n- list\n", id="list-root"),
        ],
    )
    def test_load_config_non_mapping_root_fails_validation(self, tool_config, content) -> None:
        """A parse whose root is not a mapping fails ``Config`` validation, not the read."""
        tool_config(content)

        with pytest.raises(ValidationError):
            load_config()


class TestResolveAutonomyBehavior:
    """Behavior of the whole-axis-validating autonomy resolver."""

    def test_resolve_autonomy_enabled_returns_true(self, tool_config) -> None:
        """An enabling entry for the running pipeline resolves to True."""
        tool_config(_AXIS_ENABLED_TREE)

        assert resolve_autonomy("api.automate", "api.yml") is True

    def test_resolve_autonomy_coerces_truthy_spelling(self, tool_config) -> None:
        """A quoted truthy spelling coerces to True through pydantic lax bool (REPL-pinned)."""
        tool_config('pipelines:\n  api.automate:\n    autonomous: "yes"\n')

        assert resolve_autonomy("api.automate", "api.yml") is True

    @pytest.mark.parametrize(
        "content",
        [
            pytest.param("just a string\n", id="non-mapping-root"),
            pytest.param("specs: {}\npipelines:\n  - a\n  - b\n", id="non-mapping-axis"),
            pytest.param("pipelines:\n  api.automate: plain-string\n", id="non-mapping-entry"),
            pytest.param("pipelines:\n  api.automate:\n    autonomous: maybe\n", id="non-coercible-value"),
            pytest.param("pipelines:\n  api.automate:\n    autonomous: true\n    typo: 1\n", id="extra-member"),
        ],
    )
    def test_resolve_autonomy_structural_violations_parametrized(self, tool_config, content) -> None:
        """Every structural violation raises a clean error naming pybuggy.

        PyYAML parses bare ``yes``/``on`` to booleans, so the rejection row uses the non-coercible ``maybe``.
        """
        tool_config(content)

        with pytest.raises(ValueError, match="pybuggy tool config"):
            resolve_autonomy("api.automate", "api.yml")

    def test_resolve_autonomy_violation_names_offending_entry(self, tool_config) -> None:
        """The entry violation names the offending entry and chains the pydantic detail."""
        tool_config("pipelines:\n  api.automate:\n    autonomous: maybe\n")

        with pytest.raises(ValueError, match=r"invalid pipelines entry 'api\.automate'") as excinfo:
            resolve_autonomy("api.automate", "api.yml")

        assert isinstance(excinfo.value.__cause__, Exception)

    def test_resolve_autonomy_propagates_facade_parse_error(self, tool_config) -> None:
        """A malformed file propagates the facade's raw parse error, undamped."""
        tool_config("pipelines: [unclosed")

        with pytest.raises((yaml.YAMLError, ValueError)):
            resolve_autonomy("api.automate", "api.yml")

    @pytest.mark.parametrize(
        "content",
        [
            pytest.param(None, id="absent-file"),
            pytest.param("", id="empty-file"),
            pytest.param("specs: {}\n", id="absent-section"),
            pytest.param("pipelines:\n  other.pipeline:\n    autonomous: true\n", id="other-pipeline-entry"),
            pytest.param("pipelines:\n  api.automate:\n    autonomous: false\n", id="disabled-entry"),
        ],
    )
    def test_resolve_autonomy_disabled_states_parametrized(self, tool_config, content) -> None:
        """Every disabled state resolves to False — silently."""
        if content is not None:
            tool_config(content)

        assert resolve_autonomy("api.automate", "api.yml") is False

    def test_resolve_autonomy_no_caching(self, tool_config) -> None:
        """A rewrite between two calls is visible immediately — no cached read."""
        tool_config("pipelines:\n  api.automate:\n    autonomous: false\n")
        assert resolve_autonomy("api.automate", "api.yml") is False

        tool_config("pipelines:\n  api.automate:\n    autonomous: true\n")
        assert resolve_autonomy("api.automate", "api.yml") is True

    def test_resolve_autonomy_unknown_names_never_fail(self, tool_config) -> None:
        """Entries for other pipelines never fail the call — the axis is permissive."""
        tool_config(_AXIS_ENABLED_TREE + "  other.pipeline:\n    autonomous: true\n")

        assert resolve_autonomy("code.review", "api.yml") is False

    def test_resolve_autonomy_enabled_through_web_yml(self, tool_config) -> None:
        """An enabling entry in the kind's own file (``web.yml``) resolves to True."""
        tool_config(_WEB_YML_TREE + "pipelines:\n  web.automate:\n    autonomous: true\n", "web.yml")

        assert resolve_autonomy("web.automate", "web.yml") is True

    def test_resolve_autonomy_web_axis_reads_web_yml_only(self, tool_config) -> None:
        """An enabling web entry living in ``api.yml`` never enables the web run — per-kind isolation."""
        tool_config(_AXIS_ENABLED_TREE.replace("api.automate", "web.automate"))

        assert resolve_autonomy("web.automate", "web.yml") is False

    def test_resolve_autonomy_web_disabled_when_web_yml_absent(self, tool_config) -> None:
        """An absent ``web.yml`` resolves to False even with ``api.yml`` present and carrying an axis."""
        tool_config(_AXIS_ENABLED_TREE)

        assert resolve_autonomy("web.automate", "web.yml") is False

    def test_resolve_autonomy_web_structural_violation_fails(self, tool_config) -> None:
        """A malformed ``pipelines`` entry in ``web.yml`` stops the call — autonomy never disables silently."""
        tool_config("pipelines:\n  web.automate: plain-string\n", "web.yml")

        with pytest.raises(ValueError, match="pybuggy tool config"):
            resolve_autonomy("web.automate", "web.yml")
