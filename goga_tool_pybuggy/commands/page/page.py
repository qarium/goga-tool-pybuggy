"""page generate command handler - scaffold pages/ page-object modules (a BasePage subclass and its fixture)."""

import re
from pathlib import Path
from typing import Optional

import click

# Help text of -f/--force — names the artifact the flag regenerates; the package markers are
# deliberately outside its scope (they are created only when missing, never overwritten).
_FORCE_HELP = "Overwrite an existing page-object module; __init__.py markers are created only when missing"

# The page generate sibling of the api-side rule: leftover non-word characters become "_" so
# every directory of the pages/ tree and every generated name stays a valid identifier.
_NON_IDENT_RE = re.compile(r"\W")

#: A route template placeholder — a whole path segment of the form ``:name`` (a colon plus an
#: identifier). The same route form as the api kind: ``endpoint generate`` converts every OpenAPI
#: ``{param}`` to ``:param``, so a route parameter is spelled alike in both test kinds, and braces
#: belong to OpenAPI alone — never to a typed page address. Any other colon in the path (inside a
#: segment, doubled, trailing, a non-identifier name) is a malformed placeholder, not a slot. The
#: runtime substitutes the values at the activation call — ``page_<name>(params={":id": 42})`` —
#: the module binds the template verbatim.
_PLACEHOLDER_RE = re.compile(r"^:[A-Za-z_][A-Za-z0-9_]*$")


def _safe_identifier(text: str) -> str:
    """Make ``text`` usable as a Python identifier segment (package dir, def name or class stem).

    Applied identically to the path directories, the module file name, the fixture name and the
    class stem, so every part of the artifact path is importable and the names never disagree.

    Args:
        text: Identifier candidate (a path segment or the given name).

    Returns:
        Text safe for use as a package directory name, a ``def`` name and a class stem.
    """
    ident = _NON_IDENT_RE.sub("_", text)
    return f"_{ident}" if ident[:1].isdigit() else ident


def _string_literal(text: str) -> str:
    """Render ``text`` as a double-quoted Python string literal.

    Args:
        text: The string to render (the tested-site path).

    Returns:
        The literal text — double-quoted when the value carries no double quote; the
        single-quoted ``repr`` form otherwise, so a value with any quote combination stays
        a valid literal (the fixture construction line keeps the path verbatim either way).
    """
    if '"' not in text:
        return f'"{text}"'

    return repr(text)


def _class_name(base: str) -> str:
    """Build the page class name — the ``base`` stem in CamelCase plus the ``Page`` suffix.

    Args:
        base: The sanitized stem (the given name or the last path segment).

    Returns:
        The CamelCase class name; an empty split part keeps a single underscore, so a
        leading-digit sanitization prefix survives (``_2fa`` -> ``_2faPage``).
    """
    camel = "".join((part[:1].upper() + part[1:]) if part else "_" for part in base.split("_"))

    return f"{camel}Page"


def _write_package_markers(bottom: Path, top: Path) -> None:
    """Write an empty ``__init__.py`` in every directory from ``bottom`` up to (including) ``top``.

    Unlike the api-side generate, a marker is created only when missing and is never overwritten —
    even with --force: a consumer project may keep real re-exports in its ``pages/__init__.py``.

    Args:
        bottom: deepest directory on the package path (the page module directory).
        top: top-most directory on the package path (the ``pages`` root); must be an ancestor of ``bottom``.

    Raises:
        none.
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
    """Judge a tested-site address and split it into segments flagged as placeholders.

    Every address-level rejection lives here, so ``run_page_generate`` applies the name and the
    root rules to an already clean route — and nothing reaches the disk before all of them passed.

    Args:
        path: The page address as given — ``None`` when nothing was bound, rejected like a path
            without a leading slash.

    Returns:
        The non-empty segments of the path and, per segment, whether it is a whole-segment
        ``:name`` placeholder — both empty for the bare root.

    Raises:
        click.ClickException: The path is missing or carries no leading slash, a "#", a "?", a
            brace, or a colon that does not start a whole-segment placeholder.
    """
    if not path or not path.startswith("/"):
        raise click.ClickException(f"path must start with '/': {path!r}")

    # The address is a path and nothing else. A fragment is out of scope, and the query is not
    # part of the address at all — the runtime takes the query parameters at the activation call
    # the same way it takes the placeholder values — so a "?" is a misplaced query, never a
    # silent truncation of the address.
    if "#" in path:
        raise click.ClickException(
            f"path carries a '#' fragment: {path!r} — a page address is a path; fragments are out of scope"
        )

    if "?" in path:
        raise click.ClickException(
            f"path carries a '?': {path!r} — query parameters are not part of the page address — "
            "pass them at the activation call: page_<name>(params={...})"
        )

    # Braces are OpenAPI's parameter form; endpoint generate converts them to :name for the api
    # kind, and the page kind spells a route parameter the same way. A typed brace is the OpenAPI
    # habit, so the rejection names the right form instead of a "malformed template".
    if "{" in path or "}" in path:
        raise click.ClickException(
            f"path carries a brace: {path!r} — braces are not part of a page address; a route parameter "
            "is a whole segment of the form :name, e.g. /catalog/:id/detail"
        )

    segments = [segment for segment in path.split("/") if segment]

    # The route template: a whole segment of the placeholder shape is a parameter slot; a colon
    # anywhere else — inside a segment, doubled, trailing, a non-identifier name — is a typo of
    # the :name form.
    placeholders = [bool(_PLACEHOLDER_RE.match(segment)) for segment in segments]
    for segment, is_placeholder in zip(segments, placeholders, strict=True):
        if not is_placeholder and ":" in segment:
            raise click.ClickException(
                f"path placeholder is malformed: {segment!r} in {path!r} — a route parameter is a whole "
                "segment of the form :name (a letter or an underscore, then letters, digits or underscores)"
            )

    return segments, placeholders


def render_page_module(path: str, class_name: str, fixture_name: str) -> str:
    """Render the full source text of a page-object module for one tested-site address.

    The text is a fixed-shape literal and deterministic: identical input yields identical output —
    no formatter runs over it (the shape never varies, unlike the api-side modules with generated
    request models).

    Args:
        path: The tested-site address carried by the fixture construction line, verbatim —
            ``:name`` route placeholders included; the runtime substitutes them at the activation
            call, the module never renders a value.
        class_name: The page class name (CamelCase stem plus ``Page``).
        fixture_name: The pytest fixture name (``page_`` prefix plus the stem).

    Returns:
        Full source text of the page-object module (trailing newline included).
    """
    # The double-quoted literal keeps the module aligned with the repo convention; a path
    # carrying a double quote falls back to the escaped repr form (see _string_literal). The
    # construction line is always two-argument: the address is a path and nothing else, the
    # placeholder values and the query parameters belong to the activation call.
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

    Args:
        path: The tested-site page address; must start with "/". A path with at least one
            non-empty segment names a page (empty segments drop); the bare root ("/", "//")
            names the site root and takes a mandatory name — there is no last segment to
            derive the module stem and the fixture name from. The root fixture binds the root
            path "/": the activation opens the site base URL verbatim (``BasePage.url``). A
            whole segment of the form ``:name`` is a route template placeholder: it never
            becomes a directory and never joins a derived fixture name, while the fixture
            binds the template verbatim for the runtime to render at the activation call. The
            address is a path and nothing else: query parameters are passed at the activation
            call (``page_<name>(params={...})``), so a "?" is rejected — as are a "#" fragment,
            any brace (the ``{name}`` form is OpenAPI's, converted by ``endpoint generate``) and
            a colon that does not start a whole-segment placeholder.
        name: The optional page name driving the fixture and class names; ``None`` derives them
            from the non-placeholder path segments; mandatory for the site root and for a path
            whose last segment is a placeholder.
        force: When true, overwrite an existing page-object module; when false, skip it silently.

    Raises:
        click.ClickException: If ``path`` carries no leading slash, a "#", a "?", a brace, a
            colon outside a whole-segment ``:name`` placeholder, carries no non-empty segment
            without a name (the site root needs one), ends with a placeholder without a name,
            or ``name`` is given but blank — always before any write, so a rejected input
            leaves no ``pages/`` tree behind.
    """
    # The address is judged first and in full by _parse_route — every path rejection fires
    # before any disk change, so a bad path leaves no pages/ tree behind.
    segments, placeholders = _parse_route(path)
    root = not segments

    if name is not None and not name.strip():
        raise click.ClickException("name must not be blank")

    if root and name is None:
        raise click.ClickException(
            f"path carries no non-empty segment: {path!r} — the site root takes a name: page generate / <name>"
        )

    # A closing placeholder has no stem to derive the module and the fixture name from: the name
    # is mandatory for it, exactly as for the site root.
    if name is None and segments and placeholders[-1]:
        raise click.ClickException("the last path segment is a placeholder — give a name: page generate <path> <name>")

    # The naming derivation: directories from the non-placeholder segments minus the last one;
    # the file and the names from the given name (whole) or the last path segment. The root has
    # no segments: the given name is the stem, the module lands at the pages/ root, and the
    # fixture binds the root path "/" — BasePage.url answers the site base URL verbatim for it.
    safe_segments = [_safe_identifier(segment) for segment in segments]
    safe_name = _safe_identifier(name.strip()) if name is not None else None
    short = safe_name if safe_name is not None else safe_segments[-1]
    # Placeholders stay out of the directories and out of a derived fixture name: a parameter is
    # not a package of its own — the runtime substitutes a value per activation, while the module
    # stays the single home of the page; the construction line binds the template verbatim for it.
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
    """Click wrapper for the page generate subcommand; delegates to run_page_generate."""
    run_page_generate(path, name, force)
