"""WebPlugin entity: the pluginator activation of the web test kind — the ``web`` fixture.

Owns the fixed key set of the grouped ``web.yml`` layout (``WebConfigKeys``): the file name, the
top-level members — ``strict``, ``base_url``, and the two groups ``agent`` and ``browser`` — and
the nested agent members (their scalar tails mirroring the flat ``PrettyConfig`` field names 1:1,
plus the ``agent.polling`` subgroup). The set is consumed data-driven by the init survey, the
commented-example documentation, and the installation gate; the configure-time group read walks it
to map the nested document onto the flat validation payload.
"""

import logging
import os
import re
import typing as t
import warnings
from collections.abc import Mapping
from enum import Enum
from pathlib import Path

import pytest
from pluginator import CommandLine, define
from prettyplay import PrettyConfig, PrettyPlay
from pydantic import ValidationError
from yaml import YAMLError

from ..web import allure_hooks
from ..web.allure_hooks import AllureStepHooks
from ..web.logging_setup import install_event_log_formatter
from ..web.pretty import build_pretty_config
from . import defaults
from .discovery import LOADER_SECTION, load_fixture_plugins, loader_section_of
from .loaders import BaseLoader, PackageLoader
from .render import passed_cli_options, render_base_url

logger = logging.getLogger(__name__)


class WebConfigKeys(Enum):
    """Fixed value set of the grouped web config keys — the canonical key set of ``web.yml``.

    Members map to the ``web.yml`` key strings of the grouped layout: ``FILENAME`` names the
    document file; the top-level members double as the configure-time top-level allowlist; the
    agent members carry their full dotted paths — the scalar tails mirror the flat
    ``PrettyConfig`` field names 1:1, and ``agent.polling`` names the subgroup with its
    ``timeout``/``delay`` pair. The plugins-cell ``defaults.WEB_CONFIG_FILE`` constant
    (``.goga/tools/pybuggy/`` plus the file name) binds the ``@define.plugin`` config and gates
    the installation. Member order is contract order (the documenter walks it). Fixed set: do not
    add, remove, or rename members or change their values — the init survey, the example
    documentation, the validation alignment, and the installation gate depend on the exact key
    set.
    """

    FILENAME = "web.yml"
    STRICT = "strict"
    BASE_URL = "base_url"
    AGENT = "agent"
    BROWSER = "browser"
    AGENT_PROVIDER = "agent.provider"
    AGENT_BASE_URL = "agent.base_url"
    AGENT_MODEL = "agent.model"
    AGENT_GENERATION_MODEL = "agent.generation_model"
    AGENT_CLASSIFICATION_MODEL = "agent.classification_model"
    AGENT_GENERATION_PROMPT = "agent.generation_prompt"
    AGENT_CLASSIFICATION_PROMPT = "agent.classification_prompt"
    AGENT_INTERACTIVE = "agent.interactive"
    AGENT_GENERATION_ATTEMPTS = "agent.generation_attempts"
    AGENT_HEALING_ATTEMPTS = "agent.healing_attempts"
    AGENT_LLM_REQUEST_ATTEMPTS = "agent.llm_request_attempts"
    AGENT_REQUEST_MAX_TOKENS = "agent.request_max_tokens"
    AGENT_SEND_SCREENSHOTS = "agent.send_screenshots"
    AGENT_SEND_STRUCTURE = "agent.send_structure"
    AGENT_GENERATION_APPROVE = "agent.generation_approve"
    AGENT_PROBE_TIMEOUT = "agent.probe_timeout"
    AGENT_CACHE_ROOT = "agent.cache_root"
    AGENT_POLLING = "agent.polling"
    AGENT_POLLING_TIMEOUT = "agent.polling.timeout"
    AGENT_POLLING_DELAY = "agent.polling.delay"


# The top-level allowlist of the grouped document — the hard cut judges every top-level key
# against exactly this tuple; its order pins the layout listing of the migration error.
_TOP_LEVEL_KEYS: t.Final[tuple[str, ...]] = (
    WebConfigKeys.STRICT.value,
    WebConfigKeys.BASE_URL.value,
    WebConfigKeys.AGENT.value,
    WebConfigKeys.BROWSER.value,
)

# The polling subgroup key inside the agent group.
_POLLING_GROUP: t.Final[str] = WebConfigKeys.AGENT_POLLING.value.partition(".")[2]

# The agent group's scalar tails that map 1:1 onto the flat validation fields — every other agent
# key rides along under its dotted path (the forbid rule names it). The polling subgroup is a
# group marker, not a scalar; its two members map onto the flat polling pair by their full paths.
_AGENT_SCALAR_TAILS: t.Final[frozenset[str]] = frozenset(
    member.value.partition(".")[2]
    for member in WebConfigKeys
    if member.value.startswith(f"{WebConfigKeys.AGENT.value}.")
    and member is not WebConfigKeys.AGENT_POLLING
    and "." not in member.value.partition(".")[2]
)

# The polling subgroup's flat pair — the subgroup's ``timeout``/``delay`` onto the flat
# ``polling_timeout``/``polling_delay`` validation fields.
_POLLING_FLAT_KEYS: t.Final[dict[str, str]] = {
    WebConfigKeys.AGENT_POLLING_TIMEOUT.value.rpartition(".")[2]: "polling_timeout",
    WebConfigKeys.AGENT_POLLING_DELAY.value.rpartition(".")[2]: "polling_delay",
}

# Prefix of the library's env layer — every matching variable is scrubbed at configphase.
_PRETTYPLAY_ENV_PREFIX: t.Final[str] = "PRETTYPLAY_"

# Characters unsafe as one path segment of the node-name tail — both separators, the
# Windows-forbidden set, and whitespace; every run flattens to a single dash, so a parametrize
# id never nests directories, escapes the cache root, or carries spaces.
_FLATTENED_CHARS: t.Final[re.Pattern[str]] = re.compile(r'[/\\:*?"<>|\s]+')

# Help line of the per-test generation-instruction marker — registered at configphase so
# applying it in test modules stays warning-free.
_GENERATION_PROMPT_MARKER_HELP: t.Final[str] = (
    "pybuggy_generation_prompt: per-test extra generation instructions (applied by the pybuggy web plugin)"
)


def _scrub_prettyplay_env() -> None:
    """Remove every ``PRETTYPLAY_`` environment variable of the process.

    ``web.yml`` is the single configuration source of a web run (the typed ``--browser-endpoint``
    flag — the single CLI exception — lands on the document copy before the validation) — the
    library's env layer must never override it. The scrub is permanent for the run and race-free:
    configphase is single-threaded.
    """
    names = sorted(name for name in os.environ if name.startswith(_PRETTYPLAY_ENV_PREFIX))

    for name in names:
        os.environ.pop(name, None)

    if names:
        logger.info("prettyplay env layer scrubbed", extra={"variables": names})
    else:
        logger.debug("prettyplay env layer scrubbed", extra={"variables": names})


def _readable_node_name(name: str) -> str:
    """Decode the pytest ASCII escape of a non-latin node name back into readable characters.

    pytest escapes every non-ASCII id through ``unicode_escape`` (``имя`` becomes
    ``\\u0438\\u043c\\u044f``) — this restores the characters, so a Cyrillic parameter case
    keeps a readable cache directory instead of a ``-u0438-`` tail. A name that never went
    through the escape (pure ASCII without a backslash, or an escaping-disabled run keeping
    the real letters) returns unchanged; an undecodable one returns unchanged too — the
    readable form is cosmetic, never a failure of the run.

    Args:
        name: The item's node name.

    Returns:
        The name with pytest's escape sequences restored to characters.
    """
    if "\\" not in name or not name.isascii():
        return name

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # a lone un-escaped backslash passes through
            return name.encode("ascii").decode("unicode_escape")
    except (UnicodeError, ValueError):
        return name


def web_cache_path(item: pytest.Item, root: Path) -> str:
    """Compute the per-test step-cache path from the requesting test item.

    Args:
        item: The pytest item of the requesting test.
        root: The cache root the path is relative to — the rootdir or the explicit
            ``agent.cache_root`` key of ``web.yml``; the test module's own directory
            in the legacy fallback of a module outside the root.

    Returns:
        The posix-relative subdirectory inside the cache root — the test module's path
        relative to the root (every directory, a ``cache`` segment, then the stem),
        then ``<ClassName>`` with a class; ``<test_name>`` is the item's node name with
        pytest's ASCII escape of a non-latin id decoded back, so a parametrized test
        addresses ``<test_name>[<param_id>]`` — one readable directory per parameter
        case. The module-relative head keeps the physical layout of the legacy
        module-directory root — ``<root>/<module_path…>/.cache/<test_name>`` — while the
        root turns shared: the page-scope directories of the pages' own step vocabulary
        live beside it.

    Raises:
        ValueError: The test module lives outside ``root`` — the caller falls back to
            the legacy address with the module's own directory as the root.
    """
    segments = list(item.path.relative_to(root).with_suffix("").parts)
    segments.insert(-1, ".cache")  # the generated directories of one module directory — under one roof

    cls = getattr(item, "cls", None)
    if cls is not None:
        segments.append(cls.__name__)

    segments.append(_FLATTENED_CHARS.sub("-", _readable_node_name(item.name)))

    return "/".join(segments)


def _agent_group_payload(agent: Mapping) -> dict[str, t.Any]:
    """Map the agent group onto its flat validation payload entries.

    The scalar keys map by their tails (the flat ``PrettyConfig`` field names, riding uncast —
    the library model stays the single caster); the polling subgroup maps its ``timeout``/
    ``delay`` pair onto the flat polling fields; every other key rides along under its dotted
    document path — the library forbid rule names it.

    Args:
        agent: The parsed ``agent`` group of the document.

    Returns:
        The payload entries of the group — flat field names and dotted ride-along paths.
    """
    payload: dict[str, t.Any] = {}

    polling = agent.get(_POLLING_GROUP)

    if isinstance(polling, Mapping):
        for key, value in polling.items():
            payload[_POLLING_FLAT_KEYS.get(key, f"{WebConfigKeys.AGENT_POLLING.value}.{key}")] = value
    elif polling is not None:
        payload[WebConfigKeys.AGENT_POLLING.value] = polling

    for key, value in agent.items():
        if key == _POLLING_GROUP:
            continue

        payload[key if key in _AGENT_SCALAR_TAILS else f"{WebConfigKeys.AGENT.value}.{key}"] = value

    return payload


def _site_payload(document: Mapping, config: t.Any) -> dict[str, t.Any] | None:
    """Map the top-level ``base_url`` onto the site payload entry — the rendered template.

    A string template renders once at configphase against the full environment plus the passed
    CLI options (the api ``base_url`` pattern): a plain URL renders to itself, an unknown
    variable raises, and the rendered value reaches the validation (the library http/https gate
    judges the rendered URL). A non-string value skips the render and rides raw — the validation
    rejects it with its clean error; an explicit empty string rides too — it validates as unset,
    so the site stays addressless while the agent endpoint keeps the LLM one. An absent key maps
    nothing.

    Args:
        document: The parsed grouped document.
        config: The pytest config the passed CLI options are read from.

    Returns:
        The site payload entry — ``{"base_url": …}``; ``None`` when the document carries no
        ``base_url`` key.
    """
    base = document.get(WebConfigKeys.BASE_URL.value)

    if isinstance(base, str) and base:
        context: dict[str, t.Any] = dict(os.environ)
        context.update(passed_cli_options(config))
        rendered = render_base_url(base, context)
        logger.debug("rendered top-level base_url", extra={"base_url": rendered})

        return {"base_url": rendered}

    if WebConfigKeys.BASE_URL.value in document:
        return {"base_url": base}

    return None


def _compose_payload(document: Mapping, endpoint_flag: str | None, config: t.Any) -> dict[str, t.Any]:
    """Compose the flat validation payload from the grouped document — the group read.

    Args:
        document: The parsed grouped document (the foreign sections already dropped).
        endpoint_flag: The typed ``--browser-endpoint`` value; ``None`` when the flag is not
            typed — a typed value (the empty string included) lands on a copy of the browser
            group, so the injected value passes the same gate and the read document stays
            intact.
        config: The pytest config the ``base_url`` rendering context is built from.

    Returns:
        The flat payload for ``PrettyConfig.model_validate`` — the mapped agent fields, the
        browser group riding whole, the rendered site entry, the strict mode when the document
        carries it, and the mistyped keys riding along under their dotted paths.
    """
    payload: dict[str, t.Any] = {}

    agent = document.get(WebConfigKeys.AGENT.value)

    if isinstance(agent, Mapping):
        payload.update(_agent_group_payload(agent))
    elif agent is not None:
        payload[WebConfigKeys.AGENT.value] = agent

    browser = document.get(WebConfigKeys.BROWSER.value)

    if browser is not None:
        payload[WebConfigKeys.BROWSER.value] = browser

    if endpoint_flag is not None:
        group = payload.get(WebConfigKeys.BROWSER.value)
        browser_group = dict(group) if isinstance(group, Mapping) else {}
        browser_group["endpoint"] = endpoint_flag
        payload[WebConfigKeys.BROWSER.value] = browser_group

    site = _site_payload(document, config)

    if site is not None:
        payload["site"] = site

    # The strict mode rides only when the document carries it — an absent key must not map a
    # null onto the payload; the library default fills an absent one.
    if WebConfigKeys.STRICT.value in document:
        payload[WebConfigKeys.STRICT.value] = document[WebConfigKeys.STRICT.value]

    return payload


@define.plugin("pybuggy-web", config=defaults.WEB_CONFIG_FILE)
class WebPlugin:
    """Pluginator plugin exposing the ``web`` fixture of the web test kind.

    The grouped document loads through a configure-time group read — no directive option routes a
    document value any more (``plugin_config_key`` resolves flat top-level keys only, and the
    grouped layout's values live in nested groups); exactly three CLI carriers remain declared as
    options: the mode flags ``--strict-mode`` / ``--interactive`` and the typed
    ``--browser-endpoint``.

    ``configure()`` reads the parsed document and maps it onto the flat validation payload: the
    agent scalars by their tails (the flat field names — the values ride uncast, the library
    ``PrettyConfig`` stays the single caster and validator), the polling subgroup onto the flat
    polling pair, the browser group riding whole; a key that maps nowhere rides along under its
    dotted document path — the library forbid rule names it. The top-level walk is a hard cut: an
    unknown top-level key (every directive of the former flat layout among them) fails the run at
    configphase naming the offending keys and the migration guidance — no dual read, no rescue.
    The composed payload validates into the library model — the single gate carrying the library
    validators and defaults; an invalid configuration fails the run at configphase, before any
    collection or browser. The foreign ``pipelines`` section — the web autonomy axis, read by the
    tool's own resolver, never by the plugin — never rides along, and neither does the
    ``loader:`` section: the external fixture packages/modules a project wires in feed the shared
    fixture discovery at construction (`discovery`), the one install-time step besides the
    activation. The library's env layer is scrubbed so ``web.yml`` is the single configuration
    source; the console formatter lands unconditionally — it is not allure-gated.

    Attributes:
        plugin_config: Anchor declaration; ``BasePlugin`` supplies the parsed document dict.
        strict: The replay-only mode — the validated ``strict`` of the document plus the
            ``--strict-mode`` flag authority.
        interactive: The interactive step healing mode — the validated ``agent.interactive``
            of the document plus the ``--interactive`` flag authority.
        browser_endpoint: The typed ``--browser-endpoint`` CLI value — a remote Playwright
            endpoint overriding the ``browser.endpoint`` key of the document at the
            configure-time injection; ``None`` when the flag is not typed.
        activation: The validated web config — the library ``PrettyConfig``; set by ``configure``,
            ``None`` before it.
    """

    plugin_config: dict

    strict = define.option(
        bool,
        command_line=CommandLine("--strict-mode", action="store_true", help="Strict mode for using cache only"),
        strict=False,
    )
    interactive = define.option(
        bool,
        command_line=CommandLine("--interactive", action="store_true", help="Interactive step healing mode"),
        strict=False,
    )
    browser_endpoint = define.option(
        str,
        nullable=True,
        command_line=CommandLine(
            "--browser-endpoint", action="store", help="Remote Playwright endpoint; overrides web.yml browser.endpoint"
        ),
    )

    def __init__(self, *, context: dict, loaders: list[BaseLoader] | None = None) -> None:
        """Initialize the plugin and synchronously register the configured fixture plugins.

        The ``loader:`` section of the web document joins the explicit ``loaders`` in the shared
        discovery; it runs synchronously here — pytest reads ``pytest_plugins`` once the conftest
        import finishes — and an unparsable document defers to the configure-time gate (no
        discovery, the run fails at configphase with the clean error).

        Args:
            context: Namespace dict the plugin installs into; its ``pytest_plugins`` key is
                populated here.
            loaders: Explicit loaders in addition to the ``loader:`` section; ``None`` (the
                default) discovers the generated ``pages/`` package — the web kind's own default,
                the mirror of the api plugin's ``api/`` default, so the page-object fixtures of
                ``page generate`` load without any loader configuration; an explicit empty list
                disables the default (the ``install(loaders=[])`` form).
        """
        super().__init__()

        self.activation: PrettyConfig | None = None

        load_fixture_plugins(
            context,
            loaders if loaders is not None else [PackageLoader("pages", required=False)],
            loader_section_of(self),
        )

    def configure(self) -> None:
        """Map the grouped document onto the flat validation payload and ready the environment.

        Pluginator lifecycle callback at pytest configphase, before any collection. The
        ``pybuggy_generation_prompt`` marker is registered first — applying the per-test
        generation-instruction decorator in test modules stays warning-free. The document gates
        run next (the parse guard, the non-mapping and the empty rejection), then the top-level
        hard cut. The group read composes the flat validation payload (see ``_compose_payload``):
        the agent scalars by their tails, the polling subgroup onto the flat polling pair, the
        typed ``--browser-endpoint`` on a copy of the browser group, and the rendered top-level
        ``base_url``. The validation of the composed payload wraps a violation into the clean
        error naming ``web.yml`` (the pydantic detail chained).

        The resolved strict and interactive modes re-store from the validated activation plus the
        typed flags — never from the raw document: a string-typed ``"false"``/``"no"`` the model
        coerces to false must not surface as true.

        Raises:
            ValueError: The document is unparsable, non-mapping, empty, carries an unknown
                top-level key, or is invalid; the message names the document location (the
                pydantic detail chained).
        """
        self.pytest_config.addinivalue_line("markers", _GENERATION_PROMPT_MARKER_HELP)

        strict_flag = bool(self.pytest_config.getoption("strict_mode", default=False))
        interactive_flag = bool(self.pytest_config.getoption("interactive", default=False))
        endpoint_flag = self.pytest_config.getoption("browser_endpoint", default=None)

        try:
            parsed = self.plugin_config
        except YAMLError as exc:
            raise ValueError(f"{defaults.WEB_CONFIG_FILE}: unparsable document: {exc}") from exc

        if not isinstance(parsed, Mapping):
            raise ValueError(f"{defaults.WEB_CONFIG_FILE}: the document must parse to a mapping")

        document = dict(parsed)

        # The foreign sections — the web autonomy axis consumed by the tool's resolver and the
        # fixture-discovery section consumed at install time — never ride into the validation;
        # dropped from the copy so the gates below judge the web keys only.
        document.pop("pipelines", None)
        document.pop(LOADER_SECTION, None)

        if not document:
            raise ValueError(
                f"{defaults.WEB_CONFIG_FILE}: the document is empty — "
                "it must carry at least the agent group with provider and the browser group with name"
            )

        # The hard cut of the former flat layout: the top-level walk judges every key against the
        # grouped allowlist — a former flat directive is an unknown top-level key now, and the
        # error carries the migration guidance instead of any dual read. The keys are named in
        # document order, coerced to text — a scalar YAML key (a bool, a number) joins the
        # message instead of crashing the compose.
        offending = [str(key) for key in document if key not in _TOP_LEVEL_KEYS]

        if offending:
            raise ValueError(
                f"{defaults.WEB_CONFIG_FILE}: unknown top-level keys — {', '.join(offending)}; "
                f"the grouped web.yml layout carries {', '.join(_TOP_LEVEL_KEYS)}; "
                "the former flat layout is gone: move the LLM directives under agent "
                "and the site address to the top-level base_url"
            )

        # The group read — the nested walk composing the flat validation payload.
        payload = _compose_payload(document, endpoint_flag, self.pytest_config)

        try:
            self.activation = PrettyConfig.model_validate(payload)
        except ValidationError as err:
            raise ValueError(f"{defaults.WEB_CONFIG_FILE}: invalid web config document") from err

        self.strict = self.activation.strict or strict_flag
        self.interactive = self.activation.interactive or interactive_flag

        _scrub_prettyplay_env()

        install_event_log_formatter()

    @pytest.fixture
    def web(self, request: pytest.FixtureRequest) -> t.Iterator[PrettyPlay]:
        """Build the per-test prettyplay runtime and close it after the test.

        The cache root is the activation's ``cache_root`` when set, otherwise the pytest
        rootdir of the run — one shared root for every test of the project, so the
        page-scope directories of the pages' own step vocabulary (the shared cache of
        page-class methods, see ``BasePage``) address identically from every test. The
        per-test path is the test module's path relative to that root plus the class and
        the item's own name, under a ``cache`` segment above the module stem —
        parametrize-aware, one cache directory per parameter case, the generated
        directories of one module directory under one roof. A test module outside the
        root falls back to the legacy address: the module's own directory as the root and
        the module stem as the path head (page-scope sharing degrades for such tests).
        The item's ``pybuggy_generation_prompt`` marker texts join (written order, top
        decorator first) into the generation prompt of exactly this test. Cleanup is
        disabled: the persistence mode of the committed-cache workflow keeps every cached
        file of the test's key.

        Args:
            request: The fixture request of the test being set up.

        Yields:
            The opened prettyplay runtime — ``step`` / ``expect`` / ``group`` / ``run_on_page``.
        """
        activation = self._require_activation()

        item = request.node
        root = Path(activation.cache_root) if activation.cache_root else request.config.rootpath
        try:
            path = web_cache_path(item, root)
        except ValueError:
            # the test module lives outside the root — the legacy per-module address
            root = item.path.parent.resolve()
            path = web_cache_path(item, root)

        texts = [marker.kwargs.get("text", "") for marker in item.iter_markers("pybuggy_generation_prompt")]
        extras = "\n".join(text for text in reversed(texts) if text)

        config = build_pretty_config(activation, self.strict, self.interactive, prompt_extra=extras)

        if not activation.cache_root:
            config = config.model_copy(update={"cache_root": str(root)})

        runtime = PrettyPlay(item.name, path, cleanup=False, config=config)

        if allure_hooks.allure is not None:
            runtime.add_hooks(AllureStepHooks(runtime))

        logger.debug("web runtime built", extra={"cache_key": item.name, "cache_root": config.cache_root})

        with runtime as play:
            yield play

    def _require_activation(self) -> PrettyConfig:
        """The validated activation the web fixture builds the runtime from.

        Returns:
            The configuration built by ``configure``.

        Raises:
            RuntimeError: ``configure`` has not run — the fixture only works on a configured
                plugin.
        """
        if self.activation is None:
            raise RuntimeError("the web plugin is not configured — configure() did not run")

        return self.activation
