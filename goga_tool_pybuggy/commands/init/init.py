"""init command handler — initializes the pybuggy test environment in three modes."""

import importlib.resources
import logging
from pathlib import Path
from typing import Any

import click
import yaml
from goga.scaffold import Scaffold
from ruamel.yaml import YAMLError
from ruamel.yaml.comments import CommentedMap

from .bootstrap import (
    _round_trip_dump,
    _round_trip_yaml,
    document_config_examples,
    document_web_config_examples,
    ensure_review_skip,
    install_playwright,
    install_pybuggy,
    register_annotations,
    register_usages,
    write_pybuggy_conftest,
    write_test_convention,
)
from .session import run_session

logger = logging.getLogger(__name__)


def _walk(directory: Any, discovered: list[tuple[str, str]]) -> None:
    """Recurse into ``directory`` collecting ``.usages/*.md`` files as ``(stem, text)`` pairs."""
    for entry in directory.iterdir():
        if not entry.is_dir():
            continue

        if entry.name == ".usages":
            for item in entry.iterdir():
                if item.is_file() and item.name.endswith(".md"):
                    discovered.append((item.name[:-3], item.read_text(encoding="utf-8")))
        else:
            _walk(entry, discovered)


def _discover_usages(root: Any) -> list[tuple[str, str]]:
    """Recursively discover ``.usages/*.md`` files under an installed package ``root``."""
    discovered: list[tuple[str, str]] = []

    _walk(root, discovered)

    return discovered


# Packaged usage roots the bootstrap distributes, as ``(package, destination subdir, kind signal)``: the
# kind whose written tool config gates the root; ``None`` — kind-neutral, always delivered.
_USAGE_ROOTS = (
    ("goga_tool_pybuggy.api", "", "api"),
    ("goga_tool_pybuggy.sandbox", "sandbox", None),
    ("goga_tool_pybuggy.web", "", "web"),
)

# Roots whose discovered usages are also registered in the consumer config; the sandbox subtree is download-only.
_REGISTERED_USAGE_ROOTS = ("goga_tool_pybuggy.api",)


def _discover_packaged_usages(usage_roots: tuple[tuple[str, str], ...]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Discover the usage files of the roots as ``(stem, text, subdir)`` and the registered roots' stems."""
    discovered: list[tuple[str, str, str]] = []
    registered: list[str] = []

    for root, subdir in usage_roots:
        found = _discover_usages(importlib.resources.files(root))
        discovered.extend((stem, text, subdir) for stem, text in found)

        if root in _REGISTERED_USAGE_ROOTS:
            registered.extend(stem for stem, _ in found)

    return discovered, registered


# Hand-authored annotation line per registered usage stem.
PYBUGGY_ANNOTATIONS: dict[str, str] = {
    "api": ("Use `pybuggy-api` for executing HTTP requests from test fixtures and checking responses."),
    "asserts": ("Use `pybuggy-asserts` for response-level and field-level assertions on HTTP responses."),
    "pybuggy-web": (
        "Use `pybuggy-web` for browser UI tests written as step sentences "
        "(the web fixture: step/expect, capture vars, strict replay)."
    ),
}

_CONVENTION_LINE = "Use `conventions` for test code: pytest configuration, logging, and Allure reporting."


def _annotation_for(stem: str) -> str:
    """Annotation line for a usage ``stem``; an unknown one gets a bare backtick reference (the DSL requires one)."""
    return PYBUGGY_ANNOTATIONS.get(stem, f"`pybuggy-{stem}`")


def _log_registration(
    usage_keys: dict[str, str],
    added_usage_keys: list[str],
    annotation_lines: dict[str, str],
    changed_annotation_keys: list[str],
) -> None:
    """Log INFO for newly-registered usages/annotations and WARNING for already-present (skipped) ones."""
    for key, path in usage_keys.items():
        if key in added_usage_keys:
            logger.info("usage registered", extra={"key": key, "path": path})
        else:
            logger.warning("usage already registered, skipped", extra={"key": key})

    for key in annotation_lines:
        if key in changed_annotation_keys:
            logger.info("annotation registered", extra={"key": key})
        else:
            logger.warning("annotation already registered, skipped", extra={"key": key})


def _register_web_kind(config: Path, dockerfile: Path) -> None:
    """Register the pybuggy-web usage and write the playwright trailing root section."""
    usage_keys = {"pybuggy-web": ".goga/usages/cooks/pybuggy/pybuggy-web.md"}
    annotation_lines = {"pybuggy-web": _annotation_for("pybuggy-web")}
    added_usage_keys = register_usages(config, usage_keys)
    changed_annotation_keys = register_annotations(config, annotation_lines)
    _log_registration(usage_keys, added_usage_keys, annotation_lines, changed_annotation_keys)

    install_playwright(dockerfile)


def _gate_conftest(cwd: Path, template_mode: bool) -> None:
    """Deliver the root ``conftest.py``: absent — written; existing — skipped in template mode, asked in bare mode."""
    conftest = cwd / "conftest.py"

    if not conftest.exists():
        write_pybuggy_conftest(conftest)
    elif template_mode:
        logger.info("existing file kept untouched", extra={"path": str(conftest)})
    elif click.confirm("conftest.py exists — overwrite it?", default=False):
        write_pybuggy_conftest(conftest)


# The three init modes — the contract fixes the literal strings.
_BARE = "bare"
_TEMPLATE = "template"
_UPGRADE = "upgrade"

# Fallback Dockerfile path when the config carries no ``dockerfile`` field; matches the engine's prompt default.
_DOCKERFILE_DEFAULT = Path(".goga") / "Dockerfile"


def _resolve_dockerfile_path(config: Path) -> Path:
    """Resolve the project's Dockerfile path: the config's ``dockerfile`` field, else ``_DOCKERFILE_DEFAULT``."""
    if config.exists():
        try:
            document = yaml.safe_load(config.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            document = None

        if isinstance(document, dict):
            field = document.get("dockerfile")

            if isinstance(field, str) and field:
                return Path(field)

    return _DOCKERFILE_DEFAULT


def resolve_init_mode(tpl: str | None, ref: str | None, upgrade: bool) -> str:
    """Resolve the init mode from the CLI flags — pure validation and mapping.

    Flag values reach the engine verbatim — empty-string normalization is the engine's concern.

    Args:
        tpl: Template source (local path or git URL, optionally with a ``#ref`` fragment); ``None`` — absent.
        ref: Git ref override; ``None`` — absent.
        upgrade: Whether ``--upgrade`` is set.

    Returns:
        ``_UPGRADE`` when ``upgrade`` is set, ``_TEMPLATE`` when ``tpl`` is given, ``_BARE`` otherwise.

    Raises:
        click.ClickException: ``tpl`` combined with ``upgrade``, or ``ref`` given without either.
    """
    if tpl is not None and upgrade:
        raise click.ClickException(
            "<tpl> and --upgrade are mutually exclusive "
            "(--upgrade updates existing state tied to a specific repository)"
        )

    if ref is not None and tpl is None and not upgrade:
        raise click.ClickException("--ref requires <tpl> or --upgrade")

    if upgrade:
        return _UPGRADE

    return _TEMPLATE if tpl is not None else _BARE


def run_init(tpl: str | None, ref: str | None, upgrade: bool) -> int:
    """Initialize the project in one of the three modes resolved from the CLI flags.

    Args:
        tpl: Template source (local path or git URL, optionally with a ``#ref`` fragment); ``None`` in
            bare and upgrade modes.
        ref: Git ref override; ``None`` when absent.
        upgrade: Whether ``--upgrade`` is set (template migration mode).

    Returns:
        0 on success; 1 for an already-initialized refusal (bare mode over an existing ``.goga/``) or
        a failed bootstrap step; the engine's or the session's non-zero code propagated as-is.

    Raises:
        click.ClickException: An invalid flag combination — see ``resolve_init_mode``.
    """
    mode = resolve_init_mode(tpl, ref, upgrade)

    if mode == _BARE and Path(".goga").is_dir():
        click.echo("Project already initialized", err=True)
        return 1

    if mode == _UPGRADE:
        return Scaffold().upgrade(ref)

    if mode == _TEMPLATE:
        engine_code = Scaffold().generate(tpl, ref)

        if engine_code != 0:
            return engine_code

    session_code = run_session()

    if session_code != 0:
        return session_code

    return run_bootstrap(template_mode=(mode == _TEMPLATE))


def _document_web_config(web_config: Path) -> None:
    """Round-trip the written ``web.yml`` through the documenter, writing only a changed document.

    A non-mapping document is skipped silently — unreachable: the engine wrote the file.
    """
    yaml = _round_trip_yaml()
    document = yaml.load(web_config)

    if not isinstance(document, CommentedMap):
        return

    before = _round_trip_dump(yaml, document)
    document = document_web_config_examples(document)
    after = _round_trip_dump(yaml, document)

    if after == before:
        return

    web_config.write_text(after, encoding="utf-8")
    logger.info("web config examples documented", extra={"path": str(web_config)})


def _kind_gated_roots(api_written: bool, web_written: bool) -> tuple[tuple[str, str], ...]:
    """The ``_USAGE_ROOTS`` entries active for the written kinds — the kind-neutral ones always."""
    signals = {"api": api_written, "web": web_written}
    roots = tuple((root, subdir) for root, subdir, signal in _USAGE_ROOTS if signal is None or signals[signal])

    for kind, written in signals.items():
        if not written:
            path = f".goga/tools/pybuggy/{kind}.yml"
            logger.debug(f"{kind} config absent, {kind} artifacts skipped", extra={"path": path})

    return roots


def run_bootstrap(template_mode: bool) -> int:
    """Run the post-session bootstrap with mode-dependent gates.

    The kind gates read the written tool configs — the kind answer never crosses the session boundary.

    Args:
        template_mode: Whether the bootstrap runs after template scaffolding (silent-skip gates
            instead of overwrite or confirmation prompts).

    Returns:
        0 on success; 1 on a failed step or a missing Dockerfile after the session.
    """
    cwd = Path.cwd()
    config = cwd / ".goga" / "config.yml"
    tools_dir = cwd / ".goga" / "tools" / "pybuggy"
    web_config = tools_dir / "web.yml"
    api_written = (tools_dir / "api.yml").exists()
    web_written = web_config.exists()

    active_roots = _kind_gated_roots(api_written, web_written)

    try:
        discovered, registered = _discover_packaged_usages(active_roots)

        for stem, text, subdir in discovered:
            dest = cwd / ".goga" / "usages" / "cooks" / "pybuggy" / subdir / f"{stem}.md"

            if dest.exists() and template_mode:
                logger.info("existing file kept untouched", extra={"path": str(dest)})
                continue

            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")

        documented = document_config_examples(cwd / ".goga" / "tools" / "pybuggy" / "api.yml")

        if documented:
            logger.info("tool config examples documented", extra={"count": len(documented)})

        if web_written:
            _document_web_config(web_config)

        slot = cwd / ".goga" / "usages" / "conventions.md"

        if slot.exists():
            logger.info("existing file kept untouched", extra={"path": str(slot)})
        else:
            write_test_convention(slot)

        ensure_review_skip(config)

        dockerfile = _resolve_dockerfile_path(config)
        install_pybuggy(dockerfile)

        if web_written:
            _register_web_kind(config, dockerfile)

        usage_keys = {f"pybuggy-{stem}": f".goga/usages/cooks/pybuggy/{stem}.md" for stem in registered}
        usage_keys["conventions"] = ".goga/usages/conventions.md"
        annotation_lines = {f"pybuggy-{stem}": _annotation_for(stem) for stem in registered}
        annotation_lines["conventions"] = _CONVENTION_LINE

        added_usage_keys = register_usages(config, usage_keys)
        changed_annotation_keys = register_annotations(config, annotation_lines)
        _log_registration(usage_keys, added_usage_keys, annotation_lines, changed_annotation_keys)

        _gate_conftest(cwd, template_mode)
    except (OSError, YAMLError, ValueError) as e:
        logger.error("onboarding bootstrap failed", extra={"error": str(e)})
        return 1

    if not dockerfile.exists():
        logger.error("Dockerfile missing after the session", extra={"path": str(dockerfile)})
        return 1

    return 0


@click.command("init")
@click.argument("tpl", required=False)
@click.option(
    "--upgrade",
    is_flag=True,
    default=False,
    help="Migrate a previously scaffolded project; no session, no bootstrap",
)
@click.option(
    "--ref",
    default=None,
    help="Override the git ref: with <tpl> the URL fragment, with --upgrade the migration target",
)
@click.pass_context
def init_cmd(ctx: click.Context, tpl: str | None, ref: str | None, upgrade: bool) -> None:
    """Initialize the project in one of three modes: bare session, template scaffold, or template migration."""
    ctx.exit(run_init(tpl, ref, upgrade))
