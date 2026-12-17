"""Tests for the nine bootstrap writers — contract surface, round-trip guarantees, deltas.

Covers the writers relocated from the 1.x ``init.py``, the two migration deltas, the 2.0.1
restoration, the web-kind documenter/playwright writers, and the ``run_bootstrap`` packaged-usage
distribution over the sandbox subtree.
"""

import importlib.metadata
import importlib.resources
import logging
import re
from pathlib import Path

import click
import pytest
import yaml
from goga_tool_pybuggy.commands.init import (
    document_config_examples,
    document_web_config_examples,
    ensure_review_skip,
    install_playwright,
    install_pybuggy,
    register_annotations,
    register_usages,
    run_bootstrap,
    write_pybuggy_conftest,
    write_test_convention,
)
from goga_tool_pybuggy.commands.init.bootstrap import _round_trip_dump, _round_trip_yaml
from goga_tool_pybuggy.plugins import PluginConfigKeys
from prettyplay import PrettyConfig
from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap

from tests.plugins.test_web_plugin import _configured_plugin

_EXPECTED_CONFTEST = (
    "from dotenv import load_dotenv\n\nload_dotenv()\n\nfrom goga_tool_pybuggy import plugins\n\nplugins.install()\n"
)

# The exact first lines the documentation step re-delivers for absent complex members.
_HEADERS_FIRST_LINE = "headers: example (skipped complex member)"
_LOADER_FIRST_LINE = "loader: example (skipped complex member)"

_USAGE_INPUT = {"pybuggy-api": "new.md", "conventions": ".goga/usages/conventions.md"}

_ANNOTATION_INPUT = {
    "pybuggy-api": "Use `pybuggy-api` for executing HTTP requests from test fixtures.",
    "conventions": "Use `conventions` for test code: pytest configuration, logging, and Allure reporting.",
}

# The install block the bootstrap writes into the consumer Dockerfile — the default-user
# project-copy install step; the bulk ``goga install`` reads the project's ``tools:`` pin, so no
# version lives here. The COPY double space and every blank line are pinned byte-exact.
_INSTALL_RUN_LINE = "RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project"
_INSTALL_BLOCK = (
    "ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global\n"
    "ENV PATH=/home/goga/.npm-global/bin:$PATH\n"
    "\n"
    "COPY --chown=goga:goga  . /tmp/project\n"
    f"{_INSTALL_RUN_LINE}\n"
    "\n"
    "USER goga"
)

# The previous release's root-wrapped install extent the in-place migration replaces.
_LEGACY_BLOCK = "USER root\nCOPY . /tmp/project\nRUN cd /tmp/project && goga install && rm -rf /tmp/project\nUSER goga"

# The trailing root section the web-kind Dockerfile gains for the surveyed chromium browser.
_PLAYWRIGHT_SECTION = "USER root\n\nRUN playwright install --with-deps chromium\n\nUSER goga"

# The pinned composed layouts over the engine's FROM stub.
_API_LAYOUT = "FROM qarium/goga-python-3.14:2.1\n\n" + _INSTALL_BLOCK + "\n"
_WEB_LAYOUT = _API_LAYOUT.replace("USER goga\n", _PLAYWRIGHT_SECTION + "\n")  # single closing USER goga

# The packaged usage texts the bootstrap distributes — the api root (incl. ``asserts``), the
# sandbox subtree, and the web root; stems are unique across the three roots.
_API_PACKAGE = importlib.resources.files("goga_tool_pybuggy.api")
_SANDBOX_PACKAGE = importlib.resources.files("goga_tool_pybuggy.sandbox")
_WEB_PACKAGE = importlib.resources.files("goga_tool_pybuggy.web")
_PACKAGED_USAGES = {
    "api": (_API_PACKAGE / ".usages" / "api.md").read_text(encoding="utf-8"),
    "asserts": (_API_PACKAGE / "asserts" / ".usages" / "asserts.md").read_text(encoding="utf-8"),
    "sandbox-session": (_SANDBOX_PACKAGE / ".usages" / "sandbox-session.md").read_text(encoding="utf-8"),
    "sandbox-file": (_SANDBOX_PACKAGE / "config" / ".usages" / "sandbox-file.md").read_text(encoding="utf-8"),
    "data-operations": (_SANDBOX_PACKAGE / "data" / ".usages" / "data-operations.md").read_text(encoding="utf-8"),
    "migration-set": (_SANDBOX_PACKAGE / "migrations" / ".usages" / "migration-set.md").read_text(encoding="utf-8"),
    "pybuggy-web": (_WEB_PACKAGE / ".usages" / "pybuggy-web.md").read_text(encoding="utf-8"),
}

# The four sandbox stems — download-only: copied as files, never registered in the consumer config.
_SANDBOX_STEMS = ("sandbox-session", "sandbox-file", "data-operations", "migration-set")

# The surveyed nested minimum as the onboarding engine serializes it — the surveyed members
# active (the LLM endpoint included), every other nested key absent (the web documenter's input
# shape).
_SURVEYED_MINIMUM_SOURCE = (
    "strict: false\n"
    "agent:\n"
    "  provider: openai\n"
    "  base_url: https://llm.example\n"
    "  generation_model: g\n"
    "  classification_model: c\n"
    "  interactive: false\n"
    "browser:\n"
    "  name: chromium\n"
    "  headless: true\n"
)

# The pinned record texts of the surveyed minimum's absent agent scalars — the walk order.
_ABSENT_AGENT_RECORDS = (
    "model: ''",
    "generation_prompt: ''",
    "classification_prompt: ''",
    "generation_attempts: 3",
    "healing_attempts: 2",
    "llm_request_attempts: 3",
    "request_max_tokens: 16384",
    "send_screenshots: false",
    "send_structure: true",
    "generation_approve: true",
    "probe_timeout: 0",
    "cache_root: ''",
)


def _seed_bootstrap_target(root: Path) -> None:
    """Seed a minimal bootstrappable consumer project — config plus the declared Dockerfile.

    Args:
        root: The scratch project root (the test's ``tmp_path``).
    """
    goga = root / ".goga"
    goga.mkdir(exist_ok=True)
    (goga / "config.yml").write_text("language: python\ndockerfile: Dockerfile\n", encoding="utf-8")
    (root / "Dockerfile").write_text("FROM x\n", encoding="utf-8")


def _seed_api_config(root: Path) -> None:
    """Seed the api kind signal — a written ``api.yml`` tool config.

    Args:
        root: The scratch project root (the test's ``tmp_path``).
    """
    api_config = root / ".goga" / "tools" / "pybuggy" / "api.yml"
    api_config.parent.mkdir(parents=True, exist_ok=True)
    api_config.write_text(
        "base_url: https://{{ HOST }}/api\nspecs:\n  shop:\n    type: swagger\n    location: specs/shop.yaml\n",
        encoding="utf-8",
    )


def _seed_web_config(root: Path) -> None:
    """Seed the web kind signal — a written ``web.yml`` tool config (the surveyed nested minimum).

    Args:
        root: The scratch project root (the test's ``tmp_path``).
    """
    web_config = root / ".goga" / "tools" / "pybuggy" / "web.yml"
    web_config.parent.mkdir(parents=True, exist_ok=True)
    web_config.write_text(_SURVEYED_MINIMUM_SOURCE, encoding="utf-8")


class TestBootstrapContract:
    """Facade exposure and signature surface of the nine bootstrap writers."""

    def test_facade_exports_nine_bootstrap_writers(self):
        """All nine writer routines are importable from the cell facade."""
        assert callable(ensure_review_skip)
        assert callable(install_pybuggy)
        assert callable(install_playwright)
        assert callable(register_usages)
        assert callable(register_annotations)
        assert callable(write_pybuggy_conftest)
        assert callable(write_test_convention)
        assert callable(document_config_examples)
        assert callable(document_web_config_examples)

    @pytest.mark.parametrize(
        ("routine", "expected"),
        [
            (write_test_convention, {"path": Path, "return": None}),
            (ensure_review_skip, {"config_path": Path, "return": bool}),
            (install_pybuggy, {"dockerfile_path": Path, "return": str | None}),
            (install_playwright, {"dockerfile_path": Path, "return": str | None}),
            (register_usages, {"config_path": Path, "usage_keys": dict[str, str], "return": list[str]}),
            (register_annotations, {"config_path": Path, "annotation_lines": dict[str, str], "return": list[str]}),
            (write_pybuggy_conftest, {"path": Path, "return": None}),
            (document_config_examples, {"config_path": Path, "return": list[str]}),
            (document_web_config_examples, {"document": CommentedMap, "return": CommentedMap}),
        ],
    )
    def test_writer_signature_matches_contract(self, routine, expected):
        """Every writer carries its contract signature with typed parameters and return."""
        assert routine.__annotations__ == expected


class TestEnsureReviewSkip:
    """``build.review.skip`` enforcement with round-trip preservation."""

    def test_ensure_review_skip_enforces_key_and_preserves_config(self, tmp_path, caplog):
        """The new key lands, comments and siblings survive, and a repeat run never writes."""
        config = tmp_path / "config.yml"
        config.write_text(
            "# keep me\nlanguage: python\nbuild:\n  task_executor:  # sibling stays\n    agent: swax\n",
            encoding="utf-8",
        )

        with caplog.at_level(logging.INFO):
            assert ensure_review_skip(config) is True

        assert "review executor skip enabled" in caplog.text
        yaml = YAML()
        data = yaml.load(config)
        assert data["build"]["review"]["skip"] is True
        assert data["build"]["task_executor"] == {"agent": "swax"}
        assert "# keep me" in config.read_text(encoding="utf-8")
        assert "# sibling stays" in config.read_text(encoding="utf-8")

        first_bytes = config.read_bytes()
        mtime = config.stat().st_mtime_ns
        assert ensure_review_skip(config) is False
        assert config.read_bytes() == first_bytes
        assert config.stat().st_mtime_ns == mtime

    @pytest.mark.parametrize(
        "config_text",
        [
            pytest.param("build:\n  review:\n    skip: false\n", id="explicit-false"),
            pytest.param("build:\n  review:\n    skip: maybe\n", id="non-boolean-string"),
        ],
    )
    def test_ensure_review_skip_corrects_a_present_non_true_value(self, tmp_path, config_text):
        """A present false (or non-boolean) skip value is corrected to true."""
        config = tmp_path / "config.yml"
        config.write_text(config_text, encoding="utf-8")

        assert ensure_review_skip(config) is True
        assert YAML().load(config)["build"]["review"]["skip"] is True


class TestNeverOverwriteGuards:
    """The never-overwrite guards — a non-conforming section raises instead of clobbering."""

    @pytest.mark.parametrize(
        ("config_text", "writer"),
        [
            pytest.param("build: scalar\n", ensure_review_skip, id="build-not-a-mapping"),
            pytest.param("build:\n  review: [list]\n", ensure_review_skip, id="review-not-a-mapping"),
            pytest.param(
                "codemanifest: [a, b]\n",
                lambda config: register_usages(config, _USAGE_INPUT),
                id="codemanifest-not-a-mapping",
            ),
            pytest.param(
                "codemanifest:\n  usages: scalar\n",
                lambda config: register_usages(config, _USAGE_INPUT),
                id="usages-not-a-mapping",
            ),
            pytest.param(
                "codemanifest:\n  annotations: {k: v}\n",
                lambda config: register_annotations(config, _ANNOTATION_INPUT),
                id="annotations-not-a-scalar",
            ),
        ],
    )
    def test_non_conforming_section_raises_and_keeps_file_unchanged(self, tmp_path, config_text, writer):
        """A non-mapping/non-scalar guarded section raises ValueError and leaves the file untouched."""
        config = tmp_path / "config.yml"
        config.write_text(config_text, encoding="utf-8")
        before = config.read_bytes()

        with pytest.raises(ValueError, match="cannot be extended"):
            writer(config)

        assert config.read_bytes() == before


class TestInstallPybuggy:
    """The default-user project-copy install block — pinned layout, migrations, idempotency."""

    def test_install_pybuggy_writes_the_pinned_block_and_is_idempotent(self, tmp_path, caplog):
        """The block appends once with one blank-line separation, then no-ops at the current block."""
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM qarium/goga-python-3.14:2.1\n", encoding="utf-8")

        with caplog.at_level(logging.INFO):
            block = install_pybuggy(dockerfile)

        assert block == _INSTALL_BLOCK
        assert dockerfile.read_text(encoding="utf-8") == _API_LAYOUT
        assert "pybuggy install block added to Dockerfile" in caplog.text

        snapshot = dockerfile.read_bytes()
        assert install_pybuggy(dockerfile) is None
        assert dockerfile.read_bytes() == snapshot

    @pytest.mark.parametrize("riding", [False, True], ids=["plain", "riding-playwright-line"])
    def test_install_pybuggy_replaces_the_legacy_root_wrapped_block_in_place(self, riding, tmp_path, caplog):
        """The previous release's root-wrapped extent (a riding playwright line included) is replaced in place."""
        legacy = _LEGACY_BLOCK
        if riding:
            legacy = legacy.replace("USER goga", "RUN playwright install --with-deps chromium\nUSER goga")

        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text(f"FROM qarium/goga-python-3.14:2.0\n{legacy}\n", encoding="utf-8")

        with caplog.at_level(logging.INFO):
            block = install_pybuggy(dockerfile)

        assert block == _INSTALL_BLOCK
        content = dockerfile.read_text(encoding="utf-8")
        assert content == f"FROM qarium/goga-python-3.14:2.0\n{_INSTALL_BLOCK}\n"
        assert content.count("RUN cd /tmp/project") == 1
        assert content.count("goga install") == 1
        assert "USER root\nCOPY . /tmp/project" not in content  # the legacy shape is gone
        assert "pybuggy install block replaced in Dockerfile" in caplog.text

        if riding:
            assert "playwright" not in content  # the riding line is consumed with the extent

        snapshot = dockerfile.read_bytes()
        assert install_pybuggy(dockerfile) is None
        assert dockerfile.read_bytes() == snapshot

    @pytest.mark.parametrize(
        "stale", ["RUN goga install pybuggy -v 2.0", "RUN goga install pybuggy -v 2.0.x"], ids=["concrete", "x-range"]
    )
    def test_install_pybuggy_replaces_a_stale_install_line_instead_of_appending(self, stale, tmp_path, caplog):
        """A single install line of any previous release shape is replaced by the block, never joined."""
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text(f"FROM qarium/goga-python-3.14:2.0\n{stale}\n", encoding="utf-8")

        with caplog.at_level(logging.INFO):
            block = install_pybuggy(dockerfile)

        assert block == _INSTALL_BLOCK
        assert dockerfile.read_text(encoding="utf-8") == f"FROM qarium/goga-python-3.14:2.0\n{_INSTALL_BLOCK}\n"
        assert "pybuggy install block replaced in Dockerfile" in caplog.text
        assert dockerfile.read_text(encoding="utf-8").count("goga install") == 1

        assert install_pybuggy(dockerfile) is None
        assert dockerfile.read_text(encoding="utf-8") == f"FROM qarium/goga-python-3.14:2.0\n{_INSTALL_BLOCK}\n"

    def test_install_pybuggy_ensures_newline_and_blank_separation(self, tmp_path):
        """A Dockerfile without a trailing newline still gets exactly one blank line before the block."""
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM qarium/goga-python-3.14:2.1", encoding="utf-8")

        assert install_pybuggy(dockerfile) == _INSTALL_BLOCK
        assert dockerfile.read_text(encoding="utf-8") == _API_LAYOUT

    def test_install_pybuggy_noop_without_file(self, tmp_path):
        """An absent Dockerfile is a no-op — the file is never created."""
        absent = tmp_path / "Dockerfile"

        assert install_pybuggy(absent) is None
        assert not absent.exists()

    def test_install_pybuggy_derives_nothing_from_the_installed_version(self, tmp_path, monkeypatch):
        """The block carries no version pin — a metadata-less run writes it all the same."""

        def _missing(name: str) -> str:
            raise importlib.metadata.PackageNotFoundError(name)

        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM qarium/goga-python-3.14:2.1\n", encoding="utf-8")
        monkeypatch.setattr(importlib.metadata, "version", _missing)

        assert install_pybuggy(dockerfile) == _INSTALL_BLOCK
        assert "-v " not in dockerfile.read_text(encoding="utf-8")

    def test_install_pybuggy_over_an_empty_dockerfile(self, tmp_path):
        """An empty Dockerfile gets the block with no leading blank — the rule is about preceding content."""
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("", encoding="utf-8")

        assert install_pybuggy(dockerfile) == _INSTALL_BLOCK
        assert dockerfile.read_text(encoding="utf-8") == _INSTALL_BLOCK + "\n"


class TestInstallPlaywright:
    """The trailing root section — anchor replace, repin, relocation, lenient config reads."""

    def test_install_playwright_writes_the_trailing_root_section_and_is_idempotent(self, tmp_path, monkeypatch, caplog):
        """The section takes over the block's closing USER goga; repeats, the block gate, repins all behave."""
        monkeypatch.chdir(tmp_path)
        tools = tmp_path / ".goga" / "tools" / "pybuggy"
        tools.mkdir(parents=True)
        (tools / "web.yml").write_text("browser: {name: chromium}\n", encoding="utf-8")
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text(_API_LAYOUT, encoding="utf-8")

        with caplog.at_level(logging.INFO):
            section = install_playwright(dockerfile)

        assert section == _PLAYWRIGHT_SECTION
        assert dockerfile.read_text(encoding="utf-8") == _WEB_LAYOUT
        assert "playwright install section added to Dockerfile" in caplog.text

        snapshot = dockerfile.read_bytes()
        assert install_playwright(dockerfile) is None
        assert dockerfile.read_bytes() == snapshot

        # The trailing section does not defeat install_pybuggy's idempotency — the block-present
        # gate keys on the install RUN line, whatever follows the block.
        assert install_pybuggy(dockerfile) is None
        assert dockerfile.read_bytes() == snapshot

        (tools / "web.yml").write_text("browser: {name: firefox}\n", encoding="utf-8")

        assert install_playwright(dockerfile) == _PLAYWRIGHT_SECTION.replace("chromium", "firefox")
        content = dockerfile.read_text(encoding="utf-8")
        assert content == _WEB_LAYOUT.replace("chromium", "firefox")
        assert content.count("RUN playwright install") == 1
        assert content.count("USER root") == 1

    def test_install_playwright_relocates_a_line_from_the_legacy_root_section(self, tmp_path, monkeypatch):
        """A playwright line left inside the previous layout's root section moves to a trailing section."""
        monkeypatch.chdir(tmp_path)
        tools = tmp_path / ".goga" / "tools" / "pybuggy"
        tools.mkdir(parents=True)
        (tools / "web.yml").write_text("browser: {name: chromium}\n", encoding="utf-8")
        dockerfile = tmp_path / "Dockerfile"
        riding = _LEGACY_BLOCK.replace("USER goga", "RUN playwright install --with-deps chromium\nUSER goga")
        dockerfile.write_text(f"FROM base\n{riding}\n", encoding="utf-8")

        assert install_playwright(dockerfile) == _PLAYWRIGHT_SECTION

        content = dockerfile.read_text(encoding="utf-8")
        assert content.count("playwright") == 1
        assert content.count("RUN playwright install") == 1
        assert content.endswith(_PLAYWRIGHT_SECTION + "\n")

        # A subsequent install_pybuggy run migrates the legacy block in place — the section survives.
        assert install_pybuggy(dockerfile) == _INSTALL_BLOCK
        content = dockerfile.read_text(encoding="utf-8")
        assert content.count("RUN cd /tmp/project") == 1
        assert content.count("RUN playwright install") == 1
        assert content.endswith(_PLAYWRIGHT_SECTION + "\n")

    def test_install_playwright_noop_paths(self, tmp_path, monkeypatch, caplog):
        """Absent Dockerfile, absent/unreadable web config, and the no-block defensive appends all behave."""
        monkeypatch.chdir(tmp_path)
        tools = tmp_path / ".goga" / "tools" / "pybuggy"
        tools.mkdir(parents=True)

        absent = tmp_path / "Dockerfile"
        assert install_playwright(absent) is None
        assert not absent.exists()

        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM base\n", encoding="utf-8")

        with caplog.at_level(logging.WARNING):
            assert install_playwright(dockerfile) is None

        assert "web config unreadable" in caplog.text
        assert dockerfile.read_text(encoding="utf-8") == "FROM base\n"

        caplog.clear()
        (tools / "web.yml").write_text("provider: [unclosed\n", encoding="utf-8")

        with caplog.at_level(logging.WARNING):
            assert install_playwright(dockerfile) is None

        assert "web config unreadable" in caplog.text

        # A readable document without a usable browser name — no browser key, then an empty name —
        # is the same lenient no-op.
        for document in ("provider: openai\n", "browser: {name: ''}\n"):
            (tools / "web.yml").write_text(document, encoding="utf-8")
            caplog.clear()

            with caplog.at_level(logging.WARNING):
                assert install_playwright(dockerfile) is None

            assert "web config unreadable" in caplog.text
            assert dockerfile.read_text(encoding="utf-8") == "FROM base\n"

        (tools / "web.yml").write_text("browser:\n  name: chromium\n", encoding="utf-8")
        dockerfile.write_text("FROM base", encoding="utf-8")

        assert install_playwright(dockerfile) == _PLAYWRIGHT_SECTION
        assert dockerfile.read_text(encoding="utf-8") == "FROM base\n" + _PLAYWRIGHT_SECTION + "\n"

        # The defensive end-of-file append also honors an existing trailing newline.
        dockerfile.write_text("FROM base\n", encoding="utf-8")

        assert install_playwright(dockerfile) == _PLAYWRIGHT_SECTION
        assert dockerfile.read_text(encoding="utf-8") == "FROM base\n" + _PLAYWRIGHT_SECTION + "\n"

        snapshot = dockerfile.read_bytes()
        assert install_playwright(dockerfile) is None
        assert dockerfile.read_bytes() == snapshot

    def test_install_playwright_over_an_empty_dockerfile(self, tmp_path, monkeypatch):
        """An empty Dockerfile gets the section alone — no leading blank, one trailing newline."""
        monkeypatch.chdir(tmp_path)
        tools = tmp_path / ".goga" / "tools" / "pybuggy"
        tools.mkdir(parents=True)
        (tools / "web.yml").write_text("browser: {name: chromium}\n", encoding="utf-8")
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("", encoding="utf-8")

        assert install_playwright(dockerfile) == _PLAYWRIGHT_SECTION
        assert dockerfile.read_text(encoding="utf-8") == _PLAYWRIGHT_SECTION + "\n"


class TestDocumentConfigExamples:
    """The commented example records — the 1.x option surface restored post-session."""

    def test_document_adds_records_in_key_order_with_specs_anchor(self, tmp_path):
        """Absent members land as commented records pinned before the next active key / specs."""
        config = tmp_path / "config.yml"
        config.write_text(
            "base_url: https://{{ HOST }}/api\ntimeout: 30.0\nspecs:\n"
            "  shop:\n    type: swagger\n    location: specs/shop.yaml\n",
            encoding="utf-8",
        )

        documented = document_config_examples(config)

        assert [record.split("\n", 1)[0] for record in documented] == [
            _HEADERS_FIRST_LINE,
            "retries: (skipped optional scalar)",
            _LOADER_FIRST_LINE,
            "assert_timeout: (skipped optional scalar)",
            "assert_delay: (skipped optional scalar)",
            "assert_field_class: (skipped optional scalar)",
            "assert_response_class: (skipped optional scalar)",
        ]
        text = config.read_text(encoding="utf-8")
        assert text == (
            "base_url: https://{{ HOST }}/api\n"
            f"# {_HEADERS_FIRST_LINE}\n"
            "#   X-Example: value\n"
            "#   default request headers dict\n"
            "timeout: 30.0\n"
            "# retries: (skipped optional scalar)\n"
            f"# {_LOADER_FIRST_LINE}\n"
            "#   packages:\n"
            "#     - api\n"
            "#   modules: []\n"
            "# assert_timeout: (skipped optional scalar)\n"
            "# assert_delay: (skipped optional scalar)\n"
            "# assert_field_class: (skipped optional scalar)\n"
            "# assert_response_class: (skipped optional scalar)\n"
            "specs:\n"
            "  shop:\n"
            "    type: swagger\n"
            "    location: specs/shop.yaml\n"
        )

    def test_document_is_idempotent_and_preserves_active_values(self, tmp_path):
        """A repeat run adds nothing, and the active keys keep their values throughout."""
        config = tmp_path / "config.yml"
        config.write_text(
            "base_url: https://{{ HOST }}/api\ntimeout: 30.0\nretries: 3\nspecs:\n"
            "  shop:\n    type: swagger\n    location: specs/shop.yaml\n",
            encoding="utf-8",
        )

        assert document_config_examples(config) != []
        snapshot = config.read_text(encoding="utf-8")

        assert document_config_examples(config) == []
        assert config.read_text(encoding="utf-8") == snapshot

        data = YAML().load(config)
        assert data["timeout"] == 30.0
        assert data["retries"] == 3
        assert data["specs"]["shop"] == {"type": "swagger", "location": "specs/shop.yaml"}
        assert "headers" not in data
        assert "loader" not in data

    def test_document_pins_pending_records_before_midway_active_key(self, tmp_path):
        """Records accumulate only up to the next active key — mid-walk anchors split the blocks."""
        config = tmp_path / "config.yml"
        config.write_text(
            "base_url: https://x\nretries: 3\nspecs:\n  shop:\n    type: swagger\n    location: s.yaml\n",
            encoding="utf-8",
        )

        document_config_examples(config)

        text = config.read_text(encoding="utf-8")
        headers_at = text.index(f"# {_HEADERS_FIRST_LINE}")
        timeout_at = text.index("# timeout: (skipped optional scalar)")
        retries_at = text.index("retries: 3")
        loader_at = text.index(f"# {_LOADER_FIRST_LINE}")
        specs_at = text.index("specs:")
        assert headers_at < timeout_at < retries_at < loader_at < specs_at

    def test_document_active_member_never_gains_a_record(self, tmp_path):
        """A member the user activated (headers hand-added) is documented nowhere."""
        config = tmp_path / "config.yml"
        config.write_text(
            "base_url: https://x\nheaders:\n  X-Api-Key: k\nspecs:\n  shop:\n    type: swagger\n    location: s.yaml\n",
            encoding="utf-8",
        )

        documented = document_config_examples(config)

        assert _HEADERS_FIRST_LINE not in "\n".join(documented)
        assert f"# {_HEADERS_FIRST_LINE}" not in config.read_text(encoding="utf-8")
        assert any(record.startswith("timeout:") for record in documented)

    def test_document_noop_without_file_or_mapping(self, tmp_path):
        """An absent config and a non-mapping document are no-ops."""
        absent = tmp_path / "config.yml"
        assert document_config_examples(absent) == []
        assert not absent.exists()

        scalar = tmp_path / "scalar.yml"
        scalar.write_text("just a string\n", encoding="utf-8")
        assert document_config_examples(scalar) == []
        assert scalar.read_text(encoding="utf-8") == "just a string\n"

    def test_document_marker_matches_the_comment_line_only(self, tmp_path):
        """A sibling's record line is not the key's own marker — ``timeout`` still gets documented.

        ``timeout: (skipped optional scalar)`` is a substring of ``assert_timeout: (skipped
        optional scalar)``; the detection must match the emitted comment line so a file carrying
        the sibling's record (e.g. after a hand edit) does not silently skip the key's own.
        """
        config = tmp_path / "config.yml"
        config.write_text(
            "base_url: https://api.example\n"
            "# assert_timeout: (skipped optional scalar)\n"
            "specs:\n"
            "  shop:\n    type: swagger\n    location: specs/shop.yaml\n",
            encoding="utf-8",
        )

        documented = document_config_examples(config)

        assert "timeout: (skipped optional scalar)" in documented
        text = config.read_text(encoding="utf-8")
        assert "# timeout: (skipped optional scalar)" in text
        # The present sibling record is detected by its own marker — never duplicated.
        assert text.count("assert_timeout: (skipped optional scalar)") == 1

    def test_document_covers_every_plugin_member(self, tmp_path):
        """The walk is data-driven — every PluginConfigKeys member gets its record shape."""
        config = tmp_path / "config.yml"
        config.write_text(
            "base_url: https://x\nspecs:\n  shop:\n    type: swagger\n    location: s.yaml\n", encoding="utf-8"
        )

        document_config_examples(config)

        text = config.read_text(encoding="utf-8")
        for member in PluginConfigKeys:
            if member in (PluginConfigKeys.BASE_URL, PluginConfigKeys.HEADERS, PluginConfigKeys.LOADER):
                continue

            assert f"# {member.value}: (skipped optional scalar)" in text

        assert f"# {_HEADERS_FIRST_LINE}" in text
        assert f"# {_LOADER_FIRST_LINE}" in text
        assert "# base_url:" not in text


class TestDocumentWebConfigExamples:
    """The commented nested web default records — the keys the engine serialization does not carry."""

    def test_document_web_config_examples_documents_absent_agent_scalars(self):
        """Absent agent scalars land as commented default records at the group's indentation."""
        document = _round_trip_yaml().load(_SURVEYED_MINIMUM_SOURCE)

        assert document_web_config_examples(document) is document

        text = _round_trip_dump(_round_trip_yaml(), document)
        assert "  # base_url" not in text  # the surveyed LLM endpoint is active, never documented

        for record in _ABSENT_AGENT_RECORDS:
            assert text.count(f"# {record}") == 1, record

        assert "  # polling:" in text
        assert "  #   timeout: null" in text
        assert "  #   delay: 0.5" in text
        assert "# site:" not in text

        data = yaml.safe_load(text)
        assert list(data) == ["strict", "agent", "browser"]
        assert list(data["agent"]) == [
            "provider",
            "base_url",
            "generation_model",
            "classification_model",
            "interactive",
        ]
        assert data["agent"]["provider"] == "openai"
        assert data["agent"]["base_url"] == "https://llm.example"
        assert data["browser"] == {"name": "chromium", "headless": True}

    def test_document_web_config_examples_is_idempotent(self, tmp_path, monkeypatch):
        """A repeat pass adds nothing — the pure dump is stable and the caller never writes."""
        document = _round_trip_yaml().load(_SURVEYED_MINIMUM_SOURCE)
        document_web_config_examples(document)
        first = _round_trip_dump(_round_trip_yaml(), document)

        document_web_config_examples(document)
        assert _round_trip_dump(_round_trip_yaml(), document) == first

        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        _seed_web_config(tmp_path)

        assert run_bootstrap(template_mode=False) == 0

        web = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        assert web.read_text(encoding="utf-8") == first  # the caller writes the documented dump

        snapshot = web.read_bytes()
        mtime = web.stat().st_mtime_ns

        monkeypatch.setattr(click, "confirm", lambda *_args, **_kwargs: False)
        assert run_bootstrap(template_mode=False) == 0
        assert web.read_bytes() == snapshot
        assert web.stat().st_mtime_ns == mtime

    def test_document_web_config_examples_never_touches_active_entries_and_comments(self):
        """A user comment and an extra active key survive verbatim; the key order stays."""
        source = _SURVEYED_MINIMUM_SOURCE.replace("agent:\n", "agent:\n  # user comment above provider\n").replace(
            "  interactive: false\n", "  interactive: false\n  probe_timeout: 3\n"
        )

        document = _round_trip_yaml().load(source)
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        assert "# user comment above provider" in text
        assert "# probe_timeout" not in text  # the active key never gains a record

        data = yaml.safe_load(text)
        assert list(data["agent"]) == [
            "provider",
            "base_url",
            "generation_model",
            "classification_model",
            "interactive",
            "probe_timeout",
        ]
        assert data["agent"]["probe_timeout"] == 3

    def test_document_web_config_examples_uncommented_records_validate(self, monkeypatch):
        """Uncommenting every documented line yields a valid document of exactly the defaults."""
        document = _round_trip_yaml().load(_SURVEYED_MINIMUM_SOURCE)
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        uncommented = "\n".join(("  " + line[4:] if line.startswith("  # ") else line) for line in text.splitlines())
        plugin = _configured_plugin(monkeypatch, yaml.safe_load(uncommented))

        assert plugin.activation is not None
        assert plugin.activation.model == ""
        assert plugin.activation.generation_prompt == ""
        assert plugin.activation.generation_attempts == 3
        assert plugin.activation.healing_attempts == 2
        assert plugin.activation.request_max_tokens == 16384
        assert plugin.activation.send_screenshots is False
        assert plugin.activation.send_structure is True
        assert plugin.activation.probe_timeout == 0
        assert plugin.activation.cache_root == ""
        assert plugin.activation.polling_timeout is None
        assert plugin.activation.polling_delay == 0.5
        # the surveyed values survive the uncommenting — records never overwrite active keys
        assert plugin.activation.provider == "openai"
        assert plugin.activation.base_url == "https://llm.example"
        assert plugin.activation.browser.screen == ""
        assert plugin.activation.browser.speed == 100
        assert plugin.activation.browser.timeout == 30

    def test_document_web_config_examples_noop_without_agent_group(self):
        """A document without an agent group gets no agent records; the browser walk still runs."""
        document = _round_trip_yaml().load("strict: false\nbrowser:\n  name: chromium\n  headless: true\n")
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        assert "# base_url" not in text
        assert "# polling" not in text
        assert "  # screen: ''" in text
        assert "agent" not in yaml.safe_load(text)  # the group is never created

    def test_document_web_config_examples_absent_top_level_base_url_stays_undocumented(self):
        """The surveyed minimum with an empty site answer documents no top-level base_url."""
        document = _round_trip_yaml().load(_SURVEYED_MINIMUM_SOURCE)
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        assert re.search(r"^# base_url", text, re.MULTILINE) is None
        assert "  base_url: https://llm.example" in text  # the surveyed agent endpoint stays active

    def test_document_web_config_examples_keeps_the_active_top_level_base_url(self, tmp_path, monkeypatch):
        """A surveyed source with a site answer documents the records, the active top-level
        ``base_url`` surviving verbatim — driven through the caller's write-back, the path every
        onboarding with a non-empty site answer takes."""
        surveyed_with_site = _SURVEYED_MINIMUM_SOURCE.replace(
            "strict: false\n", "strict: false\nbase_url: https://{{ HOST }}/app\n"
        )
        document = _round_trip_yaml().load(surveyed_with_site)
        document_web_config_examples(document)
        first = _round_trip_dump(_round_trip_yaml(), document)

        assert "base_url: https://{{ HOST }}/app" in first  # the template survives verbatim
        assert "  base_url: https://llm.example" in first  # the surveyed agent endpoint stays active
        assert re.search(r"^# base_url", first, re.MULTILINE) is None  # the active key gains no record

        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)

        web_config = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        web_config.parent.mkdir(parents=True, exist_ok=True)
        web_config.write_text(surveyed_with_site, encoding="utf-8")

        assert run_bootstrap(template_mode=False) == 0
        assert web_config.read_text(encoding="utf-8") == first  # the caller writes the documented dump

    def test_document_web_config_examples_documents_an_unsurveyed_agent_base_url(self, tmp_path, monkeypatch):
        """A ``web.yml`` written before the LLM endpoint was surveyed (no ``agent.base_url``) gains the
        commented ``base_url`` record in the walk order — between provider and the models; driven
        through the caller's write-back, the path every pre-endpoint-survey project takes."""
        unsurveyed_endpoint = _SURVEYED_MINIMUM_SOURCE.replace("  base_url: https://llm.example\n", "")
        document = _round_trip_yaml().load(unsurveyed_endpoint)
        document_web_config_examples(document)
        first = _round_trip_dump(_round_trip_yaml(), document)

        assert "  # base_url: ''" in first  # the absent endpoint is documented as usual
        assert "  # model: ''" in first
        # the records land in the walk order — above the next active key, the generation model
        assert (
            first.index("  provider: openai")
            < first.index("  # base_url: ''")
            < first.index("  # model: ''")
            < first.index("  generation_model: g")
        )

        data = yaml.safe_load(first)
        assert "base_url" not in data["agent"]  # a record never activates a key

        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)

        web_config = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        web_config.parent.mkdir(parents=True, exist_ok=True)
        web_config.write_text(unsurveyed_endpoint, encoding="utf-8")

        assert run_bootstrap(template_mode=False) == 0
        assert web_config.read_text(encoding="utf-8") == first  # the caller writes the documented dump

    def test_document_web_config_examples_pins_records_in_walk_order(self):
        """Records land in walk order — the tail records and the polling block above the last active key."""
        document = _round_trip_yaml().load(_SURVEYED_MINIMUM_SOURCE)
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        # the surveyed endpoint stays second in the group; the records flush above the next active key
        assert text.index("  base_url: https://llm.example") < text.index("  # model: ''")
        assert text.index("  # model: ''") < text.index("  generation_model:")
        assert text.index("  # generation_prompt: ''") < text.index("  interactive:")
        assert text.index("  # generation_attempts: 3") < text.index("  interactive:")
        assert text.index("  # polling:") < text.index("  interactive:")
        # the nested browser records sit inside the browser block, above its last active key
        assert text.index("browser:") < text.index("  # screen: ''") < text.index("  headless:")

    def test_document_web_config_examples_records_carry_library_defaults(self):
        """Every record value equals the flat library default — the model is the single default source."""
        document = _round_trip_yaml().load(_SURVEYED_MINIMUM_SOURCE)
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        defaults = PrettyConfig().model_dump()
        documented: dict[str, str] = {}
        agent_zone = False

        for line in text.splitlines():
            if line.startswith("agent:"):
                agent_zone = True
            elif not line.startswith(" "):
                agent_zone = False
            elif agent_zone and line.lstrip().startswith("# "):
                key, _, value = line.lstrip()[2:].lstrip().partition(": ")
                documented.setdefault(key, value)

        assert set(documented) == {record.partition(": ")[0] for record in _ABSENT_AGENT_RECORDS} | {
            "polling:",  # the block head carries no value — its key keeps the colon
            "timeout",
            "delay",
        }
        assert yaml.safe_load(documented["timeout"]) == defaults["polling_timeout"]
        assert yaml.safe_load(documented["delay"]) == defaults["polling_delay"]

        # Every scalar record's field equals its flat library default — whatever the model carries.
        for field, default in defaults.items():
            if field not in {record.partition(": ")[0] for record in _ABSENT_AGENT_RECORDS}:
                continue

            assert yaml.safe_load(documented[field]) == default, field

    def test_document_web_config_examples_marker_matches_the_comment_line_only(self):
        """A sibling's record line is not the key's own marker — ``model`` still gets documented.

        ``model: ''`` is a substring of ``generation_model: ''``; the detection must match the
        emitted comment line so a file carrying the sibling's record (e.g. after a hand edit)
        does not silently skip the key's own.
        """
        source = _SURVEYED_MINIMUM_SOURCE.replace(
            "  generation_model: g\n", "  # generation_model: ''\n  generation_model: g\n"
        )

        document = _round_trip_yaml().load(source)
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        assert text.count("# model: ''") == 1
        # The present sibling record is detected by its own marker — never duplicated.
        assert text.count("# generation_model: ''") == 1

    def test_document_web_config_examples_skips_nested_of_non_block_browser(self):
        """A flow-style or empty browser group gets no nested records — nothing pins into a flow block."""
        nested_prefixes = ("screen", "endpoint", "accept_dialogs", "speed", "ignore_https_errors")

        for browser_source in ("browser: {name: chromium, headless: true}\n", "browser: {}\n"):
            document = _round_trip_yaml().load(
                f"strict: false\nagent:\n  provider: openai\n  interactive: false\n{browser_source}"
            )
            document_web_config_examples(document)
            text = _round_trip_dump(_round_trip_yaml(), document)

            assert not any(f"# {key}:" in text for key in nested_prefixes), browser_source
            assert "# polling:" in text  # the agent walk still documents its own group

    def test_document_web_config_examples_skips_nested_of_non_block_agent(self):
        """A flow-style agent group gets no records — nothing pins into a flow block."""
        document = _round_trip_yaml().load(
            "strict: false\nagent: {provider: openai, interactive: false}\n"
            "browser:\n  name: chromium\n  headless: true\n"
        )
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        assert "# base_url" not in text
        assert "# polling" not in text
        assert "  # screen: ''" in text  # the browser walk still runs

    def test_document_web_config_examples_documents_agent_without_browser_group(self):
        """Without a browser group the agent records still land — the group is never created."""
        document = _round_trip_yaml().load("strict: false\nagent:\n  provider: openai\n  interactive: false\n")
        document_web_config_examples(document)
        text = _round_trip_dump(_round_trip_yaml(), document)

        assert "# base_url: ''" in text
        assert "# polling:" in text
        assert "browser" not in yaml.safe_load(text)

        document_web_config_examples(document)
        assert _round_trip_dump(_round_trip_yaml(), document) == text


class TestRegistrations:
    """Codemanifest usage/annotation registration — never-overwrite and idempotency."""

    @pytest.mark.parametrize("operation", ["usages", "annotations"])
    def test_register_usages_and_annotations_idempotent(self, tmp_path, operation):
        """First run adds/replaces exactly the missing or stale keys; the second is a no-op."""
        config = tmp_path / "config.yml"
        config.write_text(
            "codemanifest:\n"
            "  usages:\n"
            "    pybuggy-api: old.md\n"
            "  annotations: |\n"
            "    Use `pybuggy-api` stale text here\n"
            "    foreign line untouched\n",
            encoding="utf-8",
        )
        yaml = YAML()

        if operation == "usages":
            assert register_usages(config, _USAGE_INPUT) == ["conventions"]
            usages = yaml.load(config)["codemanifest"]["usages"]
            assert usages["pybuggy-api"] == "old.md"
            assert usages["conventions"] == ".goga/usages/conventions.md"
            rerun = lambda: register_usages(config, _USAGE_INPUT)  # noqa: E731
        else:
            assert register_annotations(config, _ANNOTATION_INPUT) == ["pybuggy-api", "conventions"]
            annotations = yaml.load(config)["codemanifest"]["annotations"]
            assert "Use `pybuggy-api` for executing HTTP requests" in annotations
            assert "stale text here" not in annotations
            assert "foreign line untouched" in annotations
            rerun = lambda: register_annotations(config, _ANNOTATION_INPUT)  # noqa: E731

        snapshot = config.read_text(encoding="utf-8")
        assert rerun() == []
        assert config.read_text(encoding="utf-8") == snapshot

    def test_register_annotations_appends_after_plain_scalar_without_trailing_newline(self, tmp_path):
        """A plain-scalar annotations value gains the line on a fresh line, then no-ops."""
        config = tmp_path / "config.yml"
        config.write_text("codemanifest:\n  annotations: some text", encoding="utf-8")

        assert register_annotations(config, {"pybuggy-api": "Use `pybuggy-api` for requests."}) == ["pybuggy-api"]
        assert YAML().load(config)["codemanifest"]["annotations"] == "some text\nUse `pybuggy-api` for requests.\n"
        assert register_annotations(config, {"pybuggy-api": "Use `pybuggy-api` for requests."}) == []

    def test_register_annotations_replaces_only_the_first_matching_line(self, tmp_path):
        """When several lines carry the same backtick reference, exactly the first is replaced."""
        config = tmp_path / "config.yml"
        config.write_text(
            "codemanifest:\n  annotations: |\n    old `pybuggy-api` line\n    another `pybuggy-api` line\n",
            encoding="utf-8",
        )

        assert register_annotations(config, {"pybuggy-api": "Use `pybuggy-api` for requests."}) == ["pybuggy-api"]

        annotations = YAML().load(config)["codemanifest"]["annotations"]
        assert annotations == "Use `pybuggy-api` for requests.\nanother `pybuggy-api` line\n"

    @pytest.mark.parametrize(
        ("operation", "config_text"),
        [
            pytest.param("usages", None, id="usages-absent-file"),
            pytest.param("usages", "", id="usages-empty-file"),
            pytest.param("annotations", None, id="annotations-absent-file"),
            pytest.param("annotations", "", id="annotations-empty-file"),
        ],
    )
    def test_registrations_create_minimal_document_when_no_file(self, tmp_path, operation, config_text):
        """An absent or zero-byte config gets a minimal document carrying the registrations."""
        config = tmp_path / "config.yml"
        if config_text is not None:
            config.write_text(config_text, encoding="utf-8")

        yaml = YAML()

        if operation == "usages":
            assert register_usages(config, _USAGE_INPUT) == ["pybuggy-api", "conventions"]
            assert yaml.load(config)["codemanifest"]["usages"] == _USAGE_INPUT
        else:
            assert register_annotations(config, _ANNOTATION_INPUT) == ["pybuggy-api", "conventions"]

            annotations = yaml.load(config)["codemanifest"]["annotations"]
            assert "Use `pybuggy-api` for executing HTTP requests" in annotations
            assert "`conventions`" in annotations


class TestFixedAssetWriters:
    """Deterministic emission of the packaged conftest template and convention asset."""

    def test_write_pybuggy_conftest_and_test_convention_emit_fixed_assets(self, tmp_path):
        """Both writers emit their fixed sources verbatim and overwrite on every call."""
        conftest = tmp_path / "conftest.py"
        slot = tmp_path / ".goga" / "usages" / "conventions.md"

        write_pybuggy_conftest(conftest)
        write_test_convention(slot)

        assert conftest.read_text(encoding="utf-8") == _EXPECTED_CONFTEST
        packaged = (importlib.resources.files("goga_tool_pybuggy") / "assets" / "conventions.md").read_text(
            encoding="utf-8"
        )
        assert slot.read_text(encoding="utf-8") == packaged
        assert packaged.startswith("# Testing Convention: pytest")

        conftest.write_text("mutated", encoding="utf-8")
        slot.write_text("mutated", encoding="utf-8")

        write_pybuggy_conftest(conftest)
        write_test_convention(slot)

        assert conftest.read_text(encoding="utf-8") == _EXPECTED_CONFTEST
        assert slot.read_text(encoding="utf-8") == packaged


class TestRunBootstrapUsages:
    """The ``run_bootstrap`` packaged-usage distribution — kind-gated roots, split destinations."""

    def test_bootstrap_without_tool_configs_ships_sandbox_only_and_registers_conventions(self, tmp_path, monkeypatch):
        """Without a written tool config no kind ships: only the sandbox quartet lands, only conventions register."""
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)

        assert run_bootstrap(template_mode=True) == 0

        usages = tmp_path / ".goga" / "usages" / "cooks" / "pybuggy"
        assert sorted(path.name for path in usages.iterdir()) == ["sandbox"]
        assert sorted(path.name[:-3] for path in (usages / "sandbox").iterdir()) == sorted(_SANDBOX_STEMS)

        config = YAML().load(tmp_path / ".goga" / "config.yml")
        assert set(config["codemanifest"]["usages"]) == {"conventions"}
        for stem in (*_SANDBOX_STEMS, "api", "asserts", "web"):
            key = "pybuggy-web" if stem == "web" else f"pybuggy-{stem}"
            assert key not in config["codemanifest"]["usages"]
            assert f"`{key}`" not in config["codemanifest"]["annotations"]

    def test_bootstrap_api_kind_copies_api_and_sandbox_and_registers_api_pair(self, tmp_path, monkeypatch):
        """An api-kind tree (api.yml, no web.yml) ships the api pair plus the sandbox quartet — never the web usage.

        Every delivered file lands byte-identical at its destination; only the api pair registers.
        The scope constraint holds: nothing beyond the packaged roots is copied — the plugin and
        commands usage files never reach the target.
        """
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        _seed_api_config(tmp_path)

        assert run_bootstrap(template_mode=False) == 0

        usages = tmp_path / ".goga" / "usages" / "cooks" / "pybuggy"
        assert sorted(path.name for path in usages.iterdir()) == ["api.md", "asserts.md", "sandbox"]

        for stem in ("api", "asserts"):
            assert (usages / f"{stem}.md").read_text(encoding="utf-8") == _PACKAGED_USAGES[stem]

        for stem in _SANDBOX_STEMS:
            assert (usages / "sandbox" / f"{stem}.md").read_text(encoding="utf-8") == _PACKAGED_USAGES[stem]

        config = YAML().load(tmp_path / ".goga" / "config.yml")
        registered = config["codemanifest"]["usages"]
        annotations = config["codemanifest"]["annotations"]

        for stem in ("api", "asserts"):
            assert registered[f"pybuggy-{stem}"] == f".goga/usages/cooks/pybuggy/{stem}.md"
            assert f"`pybuggy-{stem}`" in annotations

        for stem in _SANDBOX_STEMS:
            assert f"pybuggy-{stem}" not in registered
            assert f"`pybuggy-{stem}`" not in annotations

        # The web usage never crosses into an api-only project — neither file nor registration.
        assert "pybuggy-web" not in registered
        assert "`pybuggy-web`" not in annotations

    def test_bootstrap_web_kind_copies_web_and_sandbox_and_registers_web_usage(self, tmp_path, monkeypatch):
        """A web-kind tree (web.yml, no api.yml) ships the web usage plus the sandbox quartet — never the api files."""
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        _seed_web_config(tmp_path)

        assert run_bootstrap(template_mode=False) == 0

        usages = tmp_path / ".goga" / "usages" / "cooks" / "pybuggy"
        assert sorted(path.name for path in usages.iterdir()) == ["pybuggy-web.md", "sandbox"]
        assert (usages / "pybuggy-web.md").read_text(encoding="utf-8") == _PACKAGED_USAGES["pybuggy-web"]

        config = YAML().load(tmp_path / ".goga" / "config.yml")
        registered = config["codemanifest"]["usages"]
        # The api usage keys never cross into a web-only project; the web usage key is its own
        # stem — no ``pybuggy-`` prefixing at the registration step.
        assert set(registered) == {"pybuggy-web", "conventions"}
        assert "`pybuggy-web`" in config["codemanifest"]["annotations"]
        assert "`pybuggy-api`" not in config["codemanifest"]["annotations"]

    def test_bootstrap_skips_documentation_of_a_non_mapping_web_config(self, tmp_path, monkeypatch, caplog):
        """A non-mapping web document is skipped silently — the documentation never crashes the pass."""
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        web_config = tmp_path / ".goga" / "tools" / "pybuggy" / "web.yml"
        web_config.parent.mkdir(parents=True, exist_ok=True)
        web_config.write_text("- just\n- a list\n", encoding="utf-8")

        with caplog.at_level(logging.INFO):
            assert run_bootstrap(template_mode=False) == 0

        assert web_config.read_text(encoding="utf-8") == "- just\n- a list\n"
        assert "web config examples documented" not in caplog.text

    def test_bootstrap_web_kind_composes_the_pinned_web_layout(self, tmp_path, monkeypatch):
        """The web kind composes the pinned WEB layout; the api kind the pinned API layout — no playwright.

        The playwright browser comes from the nested ``browser.name`` of the seeded minimum.
        """
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        _seed_web_config(tmp_path)
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM qarium/goga-python-3.14:2.1\n", encoding="utf-8")

        assert run_bootstrap(template_mode=False) == 0
        assert dockerfile.read_text(encoding="utf-8") == _WEB_LAYOUT

        # The api-kind sibling — the seed without the web config — composes the API layout.
        sibling = tmp_path / "sibling"
        sibling.mkdir()
        monkeypatch.chdir(sibling)
        _seed_bootstrap_target(sibling)
        (sibling / "Dockerfile").write_text("FROM qarium/goga-python-3.14:2.1\n", encoding="utf-8")

        assert run_bootstrap(template_mode=False) == 0
        content = (sibling / "Dockerfile").read_text(encoding="utf-8")
        assert content == _API_LAYOUT
        assert "playwright" not in content

    def test_bootstrap_migrates_a_legacy_layout_to_the_pinned_layouts(self, tmp_path, monkeypatch):
        """A previous release's root-wrapped block migrates through the orchestrated flow, in writer order."""
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        _seed_web_config(tmp_path)
        riding = _LEGACY_BLOCK.replace("USER goga", "RUN playwright install --with-deps chromium\nUSER goga")
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text(f"FROM qarium/goga-python-3.14:2.1\n\n{riding}\n", encoding="utf-8")

        assert run_bootstrap(template_mode=False) == 0
        assert dockerfile.read_text(encoding="utf-8") == _WEB_LAYOUT

        # The api-kind sibling — the plain legacy block, no web config — migrates to the API layout.
        sibling = tmp_path / "sibling"
        sibling.mkdir()
        monkeypatch.chdir(sibling)
        _seed_bootstrap_target(sibling)
        (sibling / "Dockerfile").write_text(f"FROM qarium/goga-python-3.14:2.1\n\n{_LEGACY_BLOCK}\n", encoding="utf-8")

        assert run_bootstrap(template_mode=False) == 0
        content = (sibling / "Dockerfile").read_text(encoding="utf-8")
        assert content == _API_LAYOUT
        assert "playwright" not in content

    def test_bootstrap_template_mode_skips_existing_targets(self, tmp_path, monkeypatch, caplog):
        """Template mode keeps an existing sandbox-usage sentinel across reruns; bare mode overwrites it."""
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        target = tmp_path / ".goga" / "usages" / "cooks" / "pybuggy" / "sandbox" / "sandbox-session.md"
        target.parent.mkdir(parents=True)
        target.write_text("sentinel\n", encoding="utf-8")

        with caplog.at_level(logging.INFO):
            assert run_bootstrap(template_mode=True) == 0

        assert target.read_text(encoding="utf-8") == "sentinel\n"

        with caplog.at_level(logging.INFO):
            assert run_bootstrap(template_mode=True) == 0

        assert target.read_text(encoding="utf-8") == "sentinel\n"
        assert any(
            record.message == "existing file kept untouched" and record.path == str(target) for record in caplog.records
        )

        monkeypatch.setattr(click, "confirm", lambda *_args, **_kwargs: False)
        assert run_bootstrap(template_mode=False) == 0
        assert target.read_text(encoding="utf-8") == _PACKAGED_USAGES["sandbox-session"]

    def test_bootstrap_keeps_a_stale_flat_sandbox_copy(self, tmp_path, monkeypatch):
        """A flat sandbox copy from an earlier distribution survives — no migration of old layouts."""
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(importlib.metadata, "version", lambda _name: "2.0.3")
        _seed_bootstrap_target(tmp_path)
        stale = tmp_path / ".goga" / "usages" / "cooks" / "pybuggy" / "sandbox-session.md"
        stale.parent.mkdir(parents=True)
        stale.write_text("old flat copy\n", encoding="utf-8")

        assert run_bootstrap(template_mode=True) == 0

        assert stale.read_text(encoding="utf-8") == "old flat copy\n"
        fresh = stale.parent / "sandbox" / "sandbox-session.md"
        assert fresh.read_text(encoding="utf-8") == _PACKAGED_USAGES["sandbox-session"]
