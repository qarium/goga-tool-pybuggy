"""page generate command handler - scaffold pages/ page-object modules (a BasePage subclass and its fixture)."""

import re
from pathlib import Path
from typing import Optional

import click

_FORCE_HELP = "Overwrite an existing page-object module; __init__.py markers are created only when missing"

_NON_IDENT_RE = re.compile(r"\W")

#: A route template placeholder — a whole path segment of the form ``:name``, the api kind's route form.
_PLACEHOLDER_RE = re.compile(r"^:[A-Za-z_][A-Za-z0-9_]*$")


def _safe_identifier(text: str) -> str:
    """Make ``text`` a valid Python identifier segment (package dir, module name, def name or class stem)."""
    ident = _NON_IDENT_RE.sub("_", text)
    return f"_{ident}" if ident[:1].isdigit() else ident


def _string_literal(text: str) -> str:
    """Render ``text`` as a double-quoted Python literal, falling back to ``repr`` when it carries a quote."""
    if '"' not in text:
        return f'"{text}"'

    return repr(text)


def _class_name(base: str) -> str:
    """The ``base`` stem in CamelCase plus the ``Page`` suffix."""
    camel = "".join((part[:1].upper() + part[1:]) if part else "_" for part in base.split("_"))

    return f"{camel}Page"


def _write_package_markers(bottom: Path, top: Path) -> None:
    """Write an empty ``__init__.py`` in every directory from ``bottom`` up to ``top`` — only when missing.

    Never overwritten, even with --force: a consumer project may keep real re-exports in its
    ``pages/__init__.py``.
    """
    current = bottom
    while True:
        init_file = current / "__init__.py"
        if not init_file.exists():
            init_file.write_text("", encoding="utf-8")
        if current == top:
            break
        current = current.parent


def _parse_route(path: Optional[str]) -> tuple[list[str], list[bool]]:
    """Split a tested-site address into segments flagged as whole-segment ``:name`` placeholders.

    Every address-level rejection lives here, so nothing reaches the disk before all of them passed.
    """
    if not path or not path.startswith("/"):
        raise click.ClickException(f"path must start with '/': {path!r}")

    if "#" in path:
        raise click.ClickException(
            f"path carries a '#' fragment: {path!r} — a page address is a path; fragments are out of scope"
        )

    if "?" in path:
        raise click.ClickException(
            f"path carries a '?': {path!r} — query parameters are not part of the page address — "
            "pass them at the activation call: page_<name>(params={...})"
        )

    if "{" in path or "}" in path:
        raise click.ClickException(
            f"path carries a brace: {path!r} — braces are not part of a page address; a route parameter "
            "is a whole segment of the form :name, e.g. /catalog/:id/detail"
        )

    segments = [segment for segment in path.split("/") if segment]

    placeholders = [bool(_PLACEHOLDER_RE.match(segment)) for segment in segments]
    for segment, is_placeholder in zip(segments, placeholders, strict=True):
        if not is_placeholder and ":" in segment:
            raise click.ClickException(
                f"path placeholder is malformed: {segment!r} in {path!r} — a route parameter is a whole "
                "segment of the form :name (a letter or an underscore, then letters, digits or underscores)"
            )

    return segments, placeholders


def render_page_module(path: str, class_name: str, fixture_name: str) -> str:
    """Render the full source text of a page-object module; deterministic — identical input, identical output.

    Args:
        path: The tested-site address bound by the fixture line, ``:name`` placeholders verbatim.
        class_name: The page class name (CamelCase stem plus ``Page``).
        fixture_name: The pytest fixture name (``page_`` prefix plus the stem).

    Returns:
        The module source text, trailing newline included.
    """
    return (
        "import pytest\n"
        "\n"
        "from goga_tool_pybuggy.web import BasePage\n"
        "from prettyplay import PrettyPlay\n"
        "\n"
        "\n"
        f"class {class_name}(BasePage):\n"
        "    pass\n"
        "\n"
        "\n"
        '@pytest.fixture(scope="function")\n'
        f"def {fixture_name}(web: PrettyPlay) -> {class_name}:\n"
        f"    return {class_name}(web, {_string_literal(path)})\n"
    )


def run_page_generate(path: Optional[str], name: Optional[str] = None, force: bool = False) -> None:
    """Scaffold one page-object module under ``pages/`` of the current working directory.

    The site root (``/``) takes a mandatory ``name``; so does a path ending in a placeholder. A
    whole segment of the form ``:name`` is a route placeholder: it never becomes a directory, and
    the fixture binds the template verbatim.

    Args:
        path: The tested-site page address; must start with "/".
        name: The page name driving the fixture and class names; derived from the last path
            segment when omitted.
        force: Overwrite an existing page-object module; skip it silently otherwise.

    Raises:
        click.ClickException: A malformed path (no leading slash, a "#", a "?", a brace, a colon
            outside a placeholder), a missing name for the root or a trailing placeholder, or a
            blank name — always before any write.
    """
    segments, placeholders = _parse_route(path)
    root = not segments

    if name is not None and not name.strip():
        raise click.ClickException("name must not be blank")

    if root and name is None:
        raise click.ClickException(
            f"path carries no non-empty segment: {path!r} — the site root takes a name: page generate / <name>"
        )

    if name is None and segments and placeholders[-1]:
        raise click.ClickException("the last path segment is a placeholder — give a name: page generate <path> <name>")

    safe_segments = [_safe_identifier(segment) for segment in segments]
    safe_name = _safe_identifier(name.strip()) if name is not None else None
    short = safe_name if safe_name is not None else safe_segments[-1]
    # placeholders stay out of the directories and the derived fixture name — a parameter is not a package
    flagged_segments = list(zip(safe_segments, placeholders, strict=True))
    static_segments = [safe for safe, is_placeholder in flagged_segments if not is_placeholder]
    dir_segments = [safe for safe, is_placeholder in flagged_segments[:-1] if not is_placeholder]
    fixture_name = "page_" + (safe_name if safe_name is not None else "_".join(static_segments))
    class_name = _class_name(short)
    module = render_page_module("/" if root else path, class_name, fixture_name)

    target_dir = Path.cwd() / "pages" / Path(*dir_segments)
    target_dir.mkdir(parents=True, exist_ok=True)
    _write_package_markers(target_dir, Path.cwd() / "pages")

    target_file = target_dir / f"{short}_page.py"
    if force or not target_file.exists():
        target_file.write_text(module, encoding="utf-8")


@click.command("generate")
@click.option("-f", "--force", is_flag=True, default=False, help=_FORCE_HELP)
@click.argument("path")
@click.argument("name", required=False, default=None)
def page_generate_cmd(path: str, name: Optional[str], force: bool) -> None:
    """Scaffold a tested-site page object (a BasePage subclass and its fixture) under pages/."""
    run_page_generate(path, name, force)
