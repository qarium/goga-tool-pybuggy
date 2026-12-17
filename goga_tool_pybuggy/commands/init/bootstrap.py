"""Post-session bootstrap writers — the files the onboarding session does not carry.

Six pure writers orchestrated by :func:`goga_tool_pybuggy.commands.init.run_bootstrap`.
"""

import importlib.resources
import logging
import re
from io import StringIO
from pathlib import Path

from prettyplay import PrettyConfig
from ruamel.yaml import YAML, YAMLError
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.scalarstring import LiteralScalarString

from ...plugins import PluginConfigKeys, WebConfigKeys

logger = logging.getLogger(__name__)

# The install block written into the consumer Dockerfile — the default-user project-copy install
# step: the npm-global ENV preamble, the goga-owned project copy, the sudo-elevated bulk install.
# The bulk ``goga install`` reads the ``tools:`` record of the copied project's .goga/config.yml
# (the session's amendment pins pybuggy there), so no version lives in the block — the project
# config is the single version source.
_INSTALL_RUN_LINE = "RUN cd /tmp/project && goga install --sudo && rm -rf /tmp/project"
_INSTALL_BLOCK = (
    "ENV NPM_CONFIG_PREFIX=/home/goga/.npm-global\n"
    "ENV PATH=/home/goga/.npm-global/bin:$PATH\n"
    "\n"
    "COPY --chown=goga:goga  . /tmp/project\n"  # two spaces after the chown pair — pinned
    f"{_INSTALL_RUN_LINE}\n"
    "\n"
    "USER goga"
)

# The previous release's root-wrapped install extent — matched whole for the in-place migration;
# an optional playwright line riding inside the root section is consumed with the extent.
_LEGACY_RUN_LINE = "RUN cd /tmp/project && goga install && rm -rf /tmp/project"
_LEGACY_ROOT_BLOCK = re.compile(
    rf"^USER root\nCOPY \. /tmp/project\n{re.escape(_LEGACY_RUN_LINE)}\n"
    r"(?:[ \t]*RUN playwright install\b[^\n]*\n)?"
    r"USER goga$",
    re.MULTILINE,
)

# Any single-line pybuggy install step a previous release of this writer may have pinned (the spec
# shape changed with the x-range pin — e.g. the concrete ``-v 2.0`` before it). Matching the
# command prefix, not the exact current line text, keeps re-running the bootstrap
# idempotent across releases: the found line is replaced by the install block, never joined by a
# second install step.
_INSTALL_LINE = re.compile(r"^[ \t]*RUN goga install pybuggy\b[^\n]*$", re.MULTILINE)

# Any playwright install line a previous run may have pinned to a different browser. Matching the
# command prefix, not the exact line text, keeps the writer idempotent across browser changes: the
# found line is repinned, never joined by a second one.
_PLAYWRIGHT_LINE = re.compile(r"^[ \t]*RUN playwright install\b[^\n]*$", re.MULTILINE)

# The line offset from a section's ``RUN`` line to its ``USER root`` open / ``USER goga`` close —
# the scaffold shape a section this writer emits carries around the line.
_SECTION_SCAFFOLD_SPAN = 2


def _ensure_map(parent: CommentedMap, key: str) -> CommentedMap:
    """Return ``parent[key]`` as a ``CommentedMap``, creating it when missing or null.

    Args:
        parent: The mapping that may hold ``key``.
        key: The key to resolve or create.

    Returns:
        The existing or freshly created ``CommentedMap`` at ``parent[key]``.

    Raises:
        ValueError: If ``key`` exists but holds a non-mapping value (never overwrites user data).
    """
    if key not in parent or parent[key] is None:
        parent[key] = CommentedMap()

        return parent[key]

    if isinstance(parent[key], CommentedMap):
        return parent[key]

    raise ValueError(f"{key!r} is not a mapping and cannot be extended")


def _ensure_scalar(parent: CommentedMap, key: str) -> str:
    """Return ``parent[key]`` as a string scalar, empty when missing or null.

    Args:
        parent: The mapping that may hold ``key``.
        key: The key to resolve or read.

    Returns:
        The existing string value, or an empty string when ``key`` is absent or null.

    Raises:
        ValueError: If ``key`` exists but holds a non-scalar value (mapping/list); never
            overwrites user data.
    """
    if key not in parent or parent[key] is None:
        return ""

    value = parent[key]
    if isinstance(value, str):
        return value

    raise ValueError(f"{key!r} is not a scalar and cannot be extended")


# Fixed root conftest.py template — hardcoded verbatim, no parameterization.
# load_dotenv() precedes plugins.install() and keeps override=False (exported variables win).
_CONFTEST_TEMPLATE = (
    "from dotenv import load_dotenv\n\nload_dotenv()\n\nfrom goga_tool_pybuggy import plugins\n\nplugins.install()\n"
)

# Commented example records for plugin members the session never captures (1.x texts).
# Ruamel writes each before-comment line with the ``# `` prefix, matching the 1.x layout.
_HEADERS_BLOCK = "headers: example (skipped complex member)\n  X-Example: value\n  default request headers dict"
_LOADER_BLOCK = "loader: example (skipped complex member)\n  packages:\n    - api\n  modules: []"

# The web defaults the example records carry — computed from the library model, the single default
# source (the same resolution the plugin's own ``_default_*`` constants perform); a library default
# change re-renders every record without touching this cell. The browser entry is the nested
# BrowserConfig default in field order.
_WEB_DEFAULTS = PrettyConfig().model_dump()

# The scalar shapes that render bare — identifier-like strings (chromium, openai); every other
# string (the empty defaults included) renders as a quoted '' scalar.
_BARE_TEXT = re.compile(r"[A-Za-z_][A-Za-z0-9_./-]*")


def _scalar_text(value: object) -> str:
    """Return the YAML scalar text of one default ``value`` — type-faithful and uncommentable.

    ``None`` renders as ``null``, booleans and numbers verbatim, identifier-like strings bare,
    every other string (the empty defaults included) as a quoted ``''`` scalar — so an uncommented
    record parses back to exactly the library default of its key.

    Args:
        value: The default value of one config key (or nested browser key).

    Returns:
        The YAML scalar text of the value.
    """
    if value is None:
        return "null"

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, (int, float)):
        return str(value)

    text = str(value)

    return text if _BARE_TEXT.fullmatch(text) else "''"


# The polling subgroup key inside the agent group — the nested pair's container.
_POLLING_GROUP = WebConfigKeys.AGENT_POLLING.value.partition(".")[2]

# The agent scalar members the example walk covers, in ``WebConfigKeys`` declaration order — the
# walk order is the record order. Every member's tail is its flat library field name (the default
# source of its record); the polling subgroup and its pair are walked separately (the block
# below), and the browser nested keys are deliberately absent — the browser walk covers them.
_AGENT_RECORD_MEMBERS = tuple(
    member
    for member in WebConfigKeys
    if member is not WebConfigKeys.AGENT_POLLING
    and member.value.startswith(f"{WebConfigKeys.AGENT.value}.")
    and member.value.count(".") == 1
)

# The polling subgroup's example record — the flat polling pair re-mapped into the subgroup shape
# (``timeout``/``delay`` nested under the group key at their relative indent).
_POLLING_RECORD = (
    f"{_POLLING_GROUP}:\n"
    f"  timeout: {_scalar_text(_WEB_DEFAULTS['polling_timeout'])}\n"
    f"  delay: {_scalar_text(_WEB_DEFAULTS['polling_delay'])}"
)


def _round_trip_yaml() -> YAML:
    """Return a fresh round-trip YAML instance — the shared web-document dump settings.

    The documenter's probe dump and the bootstrap caller's load/dump both build their instance
    here, so the measured comment columns and the compared dump texts can never drift apart.

    Returns:
        The configured instance — quote-preserving, line-wrapping disabled.
    """
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 4096

    return yaml


def _round_trip_dump(yaml: YAML, document: CommentedMap) -> str:
    """Return the round-trip dump of ``document`` as text.

    Args:
        yaml: The round-trip instance the caller loaded ``document`` with.
        document: The round-trip document.

    Returns:
        The emitted text — the probe source and the write-back payload of the web documentation.
    """
    stream = StringIO()
    yaml.dump(document, stream)

    return stream.getvalue()


def _flush_records(group: CommentedMap, key: str, records: list[str], column: int) -> None:
    """Pin ``records`` as the before-comment block of ``key`` inside ``group``, draining the buffer.

    The new tokens land at ``column`` — the group's own emitted indentation, measured by the
    caller's probe — so an uncommented record line parses back inside the group; only the tokens
    this call added are retargeted, a prior flush of the same key keeps its own column.

    Args:
        group: The round-trip mapping the records document (the ``agent`` / ``browser`` group).
        key: The active key the records pin above.
        records: The buffered record texts; emptied by the call.
        column: The emitted column of the group's nested keys.
    """
    if not records:
        return

    known = len((group.ca.items.get(key) or [None, []])[1] or [])
    group.yaml_set_comment_before_after_key(key, before="\n".join(records))
    records.clear()

    for token in group.ca.items[key][1][known:]:
        token.start_mark.column = column


def write_test_convention(path: Path) -> None:
    """Occupy the consumer's ``conventions`` slot with the packaged pybuggy test convention.

    Pure writer — reads the packaged asset (never the cwd checkout or the network) and always overwrites ``path``.

    Args:
        path: Destination convention slot path (``<cwd>/.goga/usages/conventions.md``).

    Raises:
        OSError: Forwarded unchanged on a read/write failure (including
            ``FileNotFoundError`` from a broken installation without the packaged asset).
    """
    asset_text = (importlib.resources.files("goga_tool_pybuggy") / "assets" / "conventions.md").read_text(
        encoding="utf-8"
    )

    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(asset_text, encoding="utf-8")


def _example_record(member: PluginConfigKeys) -> str:
    """Return the commented example record text of one plugin member.

    Complex members resolve to their example blocks; scalars to the ``(skipped optional scalar)`` record.

    Args:
        member: The plugin config key to document.

    Returns:
        The record text emitted as ``# ``-prefixed comment lines.
    """
    if member is PluginConfigKeys.HEADERS:
        return _HEADERS_BLOCK

    if member is PluginConfigKeys.LOADER:
        return _LOADER_BLOCK

    return f"{member.value}: (skipped optional scalar)"


def document_config_examples(config_path: Path) -> list[str]:
    """Document the absent plugin members of the tool config as commented example records.

    Idempotent comment-only edit: records are pinned in plugin key order, and active keys are never modified.

    Args:
        config_path: Path to the tool config file (``<cwd>/.goga/tools/pybuggy/api.yml``).

    Returns:
        The record texts added; empty when the file is absent, holds no mapping, or every
        absent member is already documented.

    Raises:
        YAMLError: If the existing file contains invalid YAML.
    """
    if not config_path.exists():
        return []

    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 4096

    data = yaml.load(config_path)

    if not isinstance(data, CommentedMap):
        return []

    text = config_path.read_text(encoding="utf-8")
    pending: list[str] = []
    documented: list[str] = []

    for member in PluginConfigKeys:
        record = _example_record(member)
        # The marker is the emitted comment line — carrying the ``# `` prefix keeps a sibling's
        # record line (``timeout`` inside ``assert_timeout``'s) from matching.
        marker = f"# {record.splitlines()[0]}"

        if member.value in data:
            if pending:
                data.yaml_set_comment_before_after_key(member.value, before="\n".join(pending))
                documented.extend(pending)
                pending = []
        elif marker not in text:
            pending.append(record)

    if pending and "specs" in data:
        data.yaml_set_comment_before_after_key("specs", before="\n".join(pending))
        documented.extend(pending)

    if documented:
        yaml.dump(data, config_path)

    return documented


def _document_browser_defaults(yaml: YAML, data: CommentedMap, text: str) -> list[str]:
    """Document the absent nested keys of the browser group as commented default records.

    The records pin above the group's last active nested key — before-comments of a nested map
    emit above the key line — at the group's own emitted indentation (the probe-measured token
    column), so an uncommented nested line lands inside the browser mapping as a valid active key.

    Args:
        yaml: The round-trip YAML instance the caller dumps with.
        data: The round-trip web config document.
        text: The probe dump text — the marker detection source.

    Returns:
        The record texts added; empty when the group is absent, empty, flow-style, or fully active.
    """
    browser = data.get(WebConfigKeys.BROWSER.value)

    if not isinstance(browser, CommentedMap) or not browser:
        return []

    defaults = _WEB_DEFAULTS[WebConfigKeys.BROWSER.value]
    records = [
        f"{key}: {_scalar_text(value)}"
        for key, value in defaults.items()
        if key not in browser and f"# {key}: {_scalar_text(value)}" not in text
    ]

    if not records:
        return []

    # Probe-dump to measure the group's emitted indentation — the token column the new lines must
    # carry to sit inside the block (the default column 0 would land them at the top level).
    block = re.search(rf"(?m)^{WebConfigKeys.BROWSER.value}:\n([ \t]+)\S", _round_trip_dump(yaml, data))

    if block is None:  # a flow-style or single-line group — nothing to pin into
        return []

    _flush_records(browser, list(browser)[-1], records, len(block.group(1)))

    return records


def _document_agent_defaults(document: CommentedMap, text: str) -> None:
    """Document the absent scalar keys of the agent group as commented default records.

    The walk covers the agent scalar members in ``WebConfigKeys`` declaration order: an absent
    key accumulates its default record, the buffer flushing above the next active key of the
    group; the remaining records (the tails and the polling block) flush above the group's last
    active key — a before-comment pins above a key only, and a tail pinned below it would
    uncomment to an indented orphan.

    Args:
        document: The round-trip web config document.
        text: The probe dump text — the marker detection and indentation source.
    """
    agent = document.get(WebConfigKeys.AGENT.value)

    if not isinstance(agent, CommentedMap) or not agent:
        return  # an absent, empty, or non-mapping group is never documented, never created

    block = re.search(rf"(?m)^{WebConfigKeys.AGENT.value}:\n([ \t]+)\S", text)

    if block is None:  # a flow-style or single-line group — nothing to pin into
        return

    column = len(block.group(1))
    pending: list[str] = []

    for member in _AGENT_RECORD_MEMBERS:
        tail = member.value.partition(".")[2]
        record = f"{tail}: {_scalar_text(_WEB_DEFAULTS[tail])}"

        if tail in agent:
            _flush_records(agent, tail, pending, column)
        elif f"# {record}" not in text:
            # The marker is the emitted comment line — the ``# `` prefix keeps a sibling's record
            # line (``model`` inside ``generation_model``'s) from matching.
            pending.append(record)

    if _POLLING_GROUP not in agent and f"{_POLLING_GROUP}:" not in text:
        pending.append(_POLLING_RECORD)

    _flush_records(agent, list(agent)[-1], pending, column)


def document_web_config_examples(document: CommentedMap) -> CommentedMap:
    """Document the absent nested web config keys as commented example records — a pure edit.

    The agent walk covers the scalar members in ``WebConfigKeys`` declaration order — every
    absent key gets its default record, the buffer flushing above the next active key of the
    group and the tail records with the polling block above the group's last active key — and
    the browser walk the absent nested keys of the browser group. Active entries, user comments,
    and key order are never touched; the absent top-level ``base_url`` stays undocumented.

    Args:
        document: The round-trip web config document — the caller owns the load and the write-back.

    Returns:
        The same document with the commented example records added.
    """
    yaml = _round_trip_yaml()
    text = _round_trip_dump(yaml, document)

    _document_agent_defaults(document, text)
    _document_browser_defaults(yaml, document, text)

    return document


def ensure_review_skip(config_path: Path) -> bool:
    """Ensure ``build.review.skip: true`` in the consumer ``.goga/config.yml``.

    Idempotent round-trip edit — comments, key order, and unrelated ``build`` content are preserved.

    Args:
        config_path: Path to the consumer ``.goga/config.yml``.

    Returns:
        ``True`` when the flag was added or corrected (file written); ``False`` when it
        already held ``True`` (no write).

    Raises:
        ValueError: If ``build`` or ``build.review`` exists but is not a mapping.
        YAMLError: If an existing file contains invalid YAML.
    """
    yaml = YAML()
    yaml.preserve_quotes = True

    if config_path.exists():
        data = yaml.load(config_path)
        if data is None:
            data = CommentedMap()
    else:
        data = CommentedMap()

    build = _ensure_map(data, "build")
    review = _ensure_map(build, "review")

    if review.get("skip") is True:
        return False

    review["skip"] = True

    config_path.parent.mkdir(parents=True, exist_ok=True)
    yaml.dump(data, config_path)
    logger.info("review executor skip enabled", extra={"path": str(config_path)})

    return True


def install_pybuggy(dockerfile_path: Path) -> str | None:
    """Write the pybuggy-install block — the default-user project-copy install step of the Dockerfile.

    The block puts the goga user's npm-global bin directory on the image ``PATH`` (the ``ENV``
    preamble), copies the project into the image owned by the goga user (``COPY --chown``), and
    runs the bulk ``goga install`` from the copied project as the image's default user elevating
    through sudo — which reads the ``tools:`` record of the copied ``.goga/config.yml`` (the
    session's amendment pins pybuggy there) — so the block carries no version, the project config
    is the single version source. A root-wrapped block (a playwright line riding inside included)
    or a single install line written by an older release of this writer is replaced in place by
    the block — never joined by a second install step — so re-running the bootstrap stays
    idempotent across releases.

    Args:
        dockerfile_path: Path to the project Dockerfile (resolved from the consumer
            config ``dockerfile`` field by the bootstrap).

    Returns:
        The written install block text, or ``None`` when nothing was written (file absent or
        block already present).

    Raises:
        OSError: Forwarded unchanged on a Dockerfile read/write failure.
    """
    if not dockerfile_path.exists():
        return None

    content = dockerfile_path.read_text(encoding="utf-8")

    if _INSTALL_RUN_LINE in content:
        return None

    existing = _LEGACY_ROOT_BLOCK.search(content)

    if existing is None:
        existing = _INSTALL_LINE.search(content)

    if existing is not None:
        dockerfile_path.write_text(
            content[: existing.start()] + _INSTALL_BLOCK + content[existing.end() :], encoding="utf-8"
        )
        logger.info("pybuggy install block replaced in Dockerfile", extra={"path": str(dockerfile_path)})

        return _INSTALL_BLOCK

    if content and not content.endswith("\n"):
        content += "\n"

    dockerfile_path.write_text(content + ("\n" if content else "") + _INSTALL_BLOCK + "\n", encoding="utf-8")
    logger.info("pybuggy install block added to Dockerfile", extra={"path": str(dockerfile_path)})

    return _INSTALL_BLOCK


def _read_surveyed_browser_name() -> str | None:
    """Read the surveyed browser name leniently from the written ``web.yml`` (cwd-relative).

    Returns:
        The ``browser.name`` string, or ``None`` when the document is absent, unreadable,
        or carries no usable browser name.
    """
    web_config = Path(".goga/tools/pybuggy/web.yml")

    if not web_config.exists():
        return None

    try:
        data = YAML().load(web_config)
    except YAMLError:
        return None

    browser = data.get("browser") if isinstance(data, CommentedMap) else None
    name = browser.get("name") if isinstance(browser, CommentedMap) else None

    if not isinstance(name, str) or not name:
        return None

    return name


def _root_section_anchor(lines: list[str]) -> int | None:
    """Return the index of the install block's closing ``USER goga`` line.

    Args:
        lines: The Dockerfile lines (the ``str.split("\\n")`` view of the file).

    Returns:
        The index of the ``USER goga`` line that follows the install block's ``RUN`` line, or
        ``None`` when the file carries no install block.
    """
    run_idx = next((i for i, text in enumerate(lines) if _INSTALL_RUN_LINE in text), None)

    if run_idx is None:
        return None

    return next((i for i in range(run_idx + 1, len(lines)) if lines[i].strip() == "USER goga"), None)


def _playwright_section(browser: str) -> str:
    """Return the pinned trailing root section installing the playwright ``browser``.

    Args:
        browser: The surveyed browser name.

    Returns:
        The section text — ``USER root`` / blank / the ``--with-deps`` ``RUN`` / blank /
        ``USER goga``; the section's own closing line ends the Dockerfile.
    """
    return f"USER root\n\nRUN playwright install --with-deps {browser}\n\nUSER goga"


def _section_scaffolded(lines: list[str], idx: int) -> bool:
    """Return whether the playwright line at ``idx`` sits inside its trailing root-section scaffold.

    Args:
        lines: The Dockerfile lines (the ``str.split("\\n")`` view of the file).
        idx: The index of the playwright install line.

    Returns:
        ``True`` when the ``USER root`` open, the two blanks, and the ``USER goga`` close surround
        the line — the exact shape of a section this writer emitted.
    """
    return (
        idx >= _SECTION_SCAFFOLD_SPAN
        and idx + _SECTION_SCAFFOLD_SPAN < len(lines)
        and lines[idx - _SECTION_SCAFFOLD_SPAN].strip() == "USER root"
        and not lines[idx - 1].strip()
        and not lines[idx + 1].strip()
        and lines[idx + _SECTION_SCAFFOLD_SPAN].strip() == "USER goga"
    )


def _playwright_at_target(lines: list[str], target: str) -> bool:
    """Return whether the current playwright line already sits inside its trailing root section.

    Args:
        lines: The Dockerfile lines (the ``str.split("\\n")`` view of the file).
        target: The current-form ``RUN playwright install --with-deps <browser>`` line.

    Returns:
        ``True`` when the line matches the current form and its scaffold — the idempotent state.
    """
    idx = next((i for i, text in enumerate(lines) if _PLAYWRIGHT_LINE.match(text)), None)

    return idx is not None and lines[idx].strip() == target and _section_scaffolded(lines, idx)


def _drop_existing_playwright(lines: list[str]) -> None:
    """Remove the existing playwright install line from ``lines`` — in place.

    A scaffolded previous section is removed whole but keeps its closing ``USER goga`` — the file
    returns to the API layout and the anchor write re-creates the section byte-exact (never a
    duplicated ``USER root``). A line stranded inside the previous layout's install-block root
    section carries no scaffold — it is removed alone and relocated.

    Args:
        lines: The Dockerfile lines (the ``str.split("\\n")`` view of the file), mutated in place.
    """
    idx = next((i for i, text in enumerate(lines) if _PLAYWRIGHT_LINE.match(text)), None)

    if idx is None:
        return

    if _section_scaffolded(lines, idx):
        del lines[idx - _SECTION_SCAFFOLD_SPAN : idx + _SECTION_SCAFFOLD_SPAN]
    else:
        del lines[idx]


def install_playwright(dockerfile_path: Path) -> str | None:
    """Write the playwright browser-install section — the Dockerfile's own trailing root section.

    The browser comes from the written ``web.yml`` (the surveyed ``browser.name``); an absent or
    unreadable document is a lenient no-op with a WARNING. ``--with-deps`` installs OS packages,
    so the ``RUN`` sits between its own ``USER root`` open and ``USER goga`` close; the section
    takes over the install block's closing ``USER goga`` — the section's own closing line ends
    the Dockerfile. A section pinned to a different browser is repinned byte-exact, and a line
    left inside the previous layout's install-block root section is relocated to the trailing
    section — never joined by a second line, never a duplicated ``USER root`` — so re-running the
    bootstrap stays idempotent across browser changes and repairs the pre-fix layout in place.
    Without an install block (the defensive path) the section appends at the end of the file.

    Args:
        dockerfile_path: Path to the project Dockerfile (resolved from the consumer config
            ``dockerfile`` field by the bootstrap).

    Returns:
        The written trailing section text, or ``None`` when nothing was written (file absent,
        web config unreadable, or the current section already present at its target position).

    Raises:
        OSError: Forwarded unchanged on a Dockerfile read/write failure.
    """
    if not dockerfile_path.exists():
        return None

    browser = _read_surveyed_browser_name()

    if browser is None:
        logger.warning(
            "web config unreadable — playwright install section skipped",
            extra={"document": ".goga/tools/pybuggy/web.yml"},
        )

        return None

    target = f"RUN playwright install --with-deps {browser}"
    lines = dockerfile_path.read_text(encoding="utf-8").split("\n")

    if _playwright_at_target(lines, target):
        return None

    _drop_existing_playwright(lines)

    section = _playwright_section(browser)
    anchor = _root_section_anchor(lines)

    if anchor is not None:
        lines[anchor : anchor + 1] = section.split("\n")
    elif lines and lines[-1] == "":
        lines[len(lines) - 1 : len(lines) - 1] = section.split("\n")
    else:
        # No install block and no trailing newline — the defensive end-of-file append.
        lines.extend((*section.split("\n"), ""))

    dockerfile_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(
        "playwright install section added to Dockerfile", extra={"browser": browser, "path": str(dockerfile_path)}
    )

    return section


def register_usages(config_path: Path, usage_keys: dict[str, str]) -> list[str]:
    """Register ``usage_keys`` in the consumer ``.goga/config.yml`` under ``codemanifest.usages``.

    Idempotent round-trip edit — existing keys (including user-defined ones) are never overwritten.

    Args:
        config_path: Path to the consumer ``.goga/config.yml``.
        usage_keys: Mapping of usage key to the relative path of the usage file to
            register (``pybuggy-<stem>`` → ``.goga/usages/cooks/pybuggy/<stem>.md``;
            ``conventions`` → ``.goga/usages/conventions.md``).

    Returns:
        The keys actually added; pre-existing keys are skipped and excluded.

    Raises:
        ValueError: If ``codemanifest`` or ``usages`` exists but is not a mapping.
        YAMLError: If an existing file contains invalid YAML.
    """
    yaml = YAML()
    yaml.preserve_quotes = True

    if config_path.exists():
        data = yaml.load(config_path)
        if data is None:
            data = CommentedMap()
    else:
        data = CommentedMap()

    codemanifest = _ensure_map(data, "codemanifest")
    usages = _ensure_map(codemanifest, "usages")

    added_keys: list[str] = []
    for key, value in usage_keys.items():
        if key in usages:
            continue

        usages[key] = value
        added_keys.append(key)

    config_path.parent.mkdir(parents=True, exist_ok=True)
    yaml.dump(data, config_path)

    return added_keys


def register_annotations(config_path: Path, annotation_lines: dict[str, str]) -> list[str]:
    """Round-trip edit ``codemanifest.annotations`` by backtick reference.

    The first line carrying a key's backtick reference is replaced in place or appended; other lines are preserved.

    Args:
        config_path: Path to the consumer ``.goga/config.yml``.
        annotation_lines: Mapping of usage key to the annotation line to register.

    Returns:
        The keys whose annotation line was appended or replaced; identical lines are excluded.

    Raises:
        ValueError: If ``codemanifest`` is not a mapping, or ``annotations`` exists but is
            not a scalar.
        YAMLError: If an existing file contains invalid YAML.
    """
    yaml = YAML()
    yaml.preserve_quotes = True

    if config_path.exists():
        data = yaml.load(config_path)
        if data is None:
            data = CommentedMap()
    else:
        data = CommentedMap()

    codemanifest = _ensure_map(data, "codemanifest")
    text = _ensure_scalar(codemanifest, "annotations")

    lines = text.split("\n")
    changed_keys: list[str] = []
    for key, line in annotation_lines.items():
        needle = f"`{key}`"
        idx = next((i for i, existing in enumerate(lines) if needle in existing), None)

        if idx is None:
            if lines[-1] == "":
                lines.insert(len(lines) - 1, line)  # text with a trailing newline
            else:
                lines.extend([line, ""])  # scalar without one — add the separator
            changed_keys.append(key)
        elif lines[idx] == line:
            continue  # identical line — no-op
        else:
            lines[idx] = line  # replace exactly the first line carrying the reference
            changed_keys.append(key)

        text = "\n".join(lines)  # the trailing "" element keeps the final newline

    if changed_keys:
        codemanifest["annotations"] = LiteralScalarString(text)

    config_path.parent.mkdir(parents=True, exist_ok=True)
    yaml.dump(data, config_path)

    return changed_keys


def write_pybuggy_conftest(path: Path) -> None:
    """Emit the target project's root ``conftest.py`` from the fixed ``_CONFTEST_TEMPLATE``.

    Always (over)writes ``path`` — the overwrite gate lives in the bootstrap orchestrator.

    Args:
        path: Destination conftest path (``<cwd>/conftest.py``); the parent directory is
            created when missing.

    Raises:
        OSError: Forwarded unchanged to the caller on a write failure.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(_CONFTEST_TEMPLATE, encoding="utf-8")
