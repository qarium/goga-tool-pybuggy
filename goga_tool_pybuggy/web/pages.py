"""The page-object base of the web test kind — a tested-site page bound to the web runtime.

``BasePage`` binds a ``PrettyPlay`` runtime and a page path the way the api kind's ``Endpoint``
binds an ``Api`` and a route path: the base URL lives on the runtime (the top-level
``base_url`` key of ``web.yml``), the page adds its own path, and the page performs its characteristic
action — opening the full URL through one ordinary step sentence — **on call**. The step
surface (``step`` / ``expect`` / ``group``) is proxied onto the page, so tests and page methods
alike drive the runtime without the ``.web`` hop; the runtime itself stays public for everything
else (``run_on_page``, ``site_base_url``).

The proxy is also the boundary of the page's shared step vocabulary: a step sentence executed
from a named method of the page class (the activation call included) carries the page method's
cache scope — the page module's path with the method's own name as its last segment — so one
sentence of one page **method** is one shared cache entry for every test using that method;
the same sentence of another method of the same page is another entry — two methods pressing
a same-named button press it in their own contexts, the generated code of one never stands in
for the other. A step called inline from a test stays the test's own per-test entry. The
discrimination is automatic — the caller frame of the proxy is a bound method of this very page
or it is not — no path is ever passed by hand (see ``_scope_if_page_call``).

The proxy is pass-through: the sentence is the template source and its inputs ride ``vars``
unchanged — the prettyplay markers (``{{ … }}``, ``{% var %}``, ``{% static %}``,
``{% dynamic %}``) reach the engine verbatim, and the page adds no handling of these markers
of its own. A page method may take arguments; the method passes their values into its own
sentences as step inputs (``vars=``).

A page **path** may carry route parameters as ``:name`` tokens — ``/catalog/:id/detail``: a
colon, then a Python identifier, ending at its token boundary (the rule of the api kind's
``Endpoint(api, "/catalog/:id/detail", "GET")``); any other colon (``:9a``, ``a:b``,
``:order-id``) or a brace of any shape fails at construction — the failure hints the ``:name``
form. Such a page is activated **with parameters** — ``page_product(params={":id": "123456"})``
— one flat mapping exactly as the api kind takes it: the ``:``-prefixed keys are the path
parameters, every other key is a query parameter. The opening sentence takes the dynamic form
``Open {% dynamic vars.url %}`` with the rendered address as the step input: the sentence is the
same for every value, so the parameterized activation is the one shared ``__call__`` cache entry
for every test of the page — the generated code reads the address from ``DYNAMICS["url"]`` at
execution. ``page(params={":id": "42", "q": "x"})`` mirrors ``endpoint(params={":id": "42",
"q": "x"})`` with two deliberate differences: a token without a value is a loud error, not a
``:id`` left in the address (tests are written by an LLM — a wrong page opened silently is the
costliest failure to notice), and the query is percent-encoded here because the page composes
its URL itself, with no HTTP client to encode it on the way out. ``url_for(params=…)`` renders
an address for parameters without opening the page; ``url`` of a page with tokens is the
address of its last activation.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Mapping
from functools import cache
from inspect import getsourcefile
from urllib.parse import urlencode

from prettyplay import PrettyPlay, StepGroup
from prettyplay.failures import PrettyplayError

#: The upper bound of the caller-frame walk of ``_scope_if_page_call`` — deep helper nesting
#: inside a page module is page vocabulary, a runaway walk is a bug; eight frames cover both.
_CALLER_WALK_LIMIT = 8

#: A route parameter of a page path — ``:name``: a colon, then a Python identifier, ending at
#: the token boundary — not followed by a word char, nor by ``-`` + word char (the api kind's
#: rule: ``:id`` never matches inside ``:identity`` or ``:order-id``). The colon must open the
#: token — not preceded by a word char: a colon glued to a preceding identifier (``a:b``, a
#: scheme-like literal) is part of the address, never a parameter. The api kind never faces the
#: question — it substitutes only the names it is handed — while the web kind has to settle
#: every colon of the path once, at construction.
_PATH_TOKEN = re.compile(r"(?<!\w):([A-Za-z_][A-Za-z0-9_]*)(?!\w|-\w)")

#: Every colon of a page path — the companion scan of ``_path_tokens``: a colon where
#: ``_PATH_TOKEN`` does not match opens no route parameter, and the path is no template.
_PATH_COLON = re.compile(r":")


def _path_tokens(path: str) -> frozenset[str]:
    """Validate a page path as a route template and collect the names of its ``:name`` tokens.

    The one template rule of the page: every colon of the path opens a route parameter
    (``_PATH_TOKEN``), and the path carries no brace — a brace is the prettyplay marker's
    territory, never a placeholder of the page.

    Args:
        path: the page path as declared at construction.

    Returns:
        The token names without the colon — empty for a static path.

    Raises:
        PrettyplayError: The path carries a brace — the failure hints the ``:name`` form; or a
            colon opens no token — a lone ``:``, a digit-led name, a name running into ``-`` +
            a word char, a colon glued to a preceding word char: no route parameter starts
            there, and the page is not constructed.
    """
    if "{" in path or "}" in path:
        raise PrettyplayError(
            f"invalid page path {path!r} — a route parameter is a ':name' token (a colon, then a Python "
            f"identifier), never a '{{name}}' placeholder: write '/catalog/:id/detail' and activate with "
            f"page(params={{':id': …}})"
        )

    names: set[str] = set()

    for colon in _PATH_COLON.finditer(path):
        token = _PATH_TOKEN.match(path, colon.start())

        if token is None:  # no route parameter opens at this colon — the path is no template
            raise PrettyplayError(
                f"invalid page path {path!r} — a route parameter is ':name': a colon, then a Python "
                f"identifier, ending at a token boundary; the colon at position {colon.start()} opens none"
            )

        names.add(token.group(1))

    return frozenset(names)


def _render_path(path: str, values: Mapping[str, object]) -> str:
    """Substitute the ``:name`` tokens of a validated page path with the string of their values.

    Args:
        path: a validated page path — every colon of it opens a token (``_path_tokens``).
        values: the path parameters by token name — a value for every token of the path, as
            ``BasePage._check_params`` has made sure.

    Returns:
        The path with every token replaced by ``str(value)`` — the value verbatim: the page
        encodes the query half of an address, never the path half.
    """
    return _PATH_TOKEN.sub(lambda token: str(values[token.group(1)]), path)


def _params_hint(tokens: Iterable[str]) -> str:
    """Render the inside of the ``params={…}`` activation hint naming every token.

    Args:
        tokens: the token names to name, without the colon.

    Returns:
        ``{':id': …, ':q': …}`` — the keys an LLM-written test copies into the call, in the
        sorted order of the names.
    """
    keys = [":" + name for name in sorted(tokens)]  # the key as the test writes it — the colon included

    return ", ".join(f"{key!r}: …" for key in keys)


@cache
def _page_scope(page_class: type[BasePage]) -> str:
    """Derive the base cache scope of a page class — its module's path under a ``cache`` segment.

    Args:
        page_class: the concrete page class of the instance in hand.

    Returns:
        The module path with the dots of the dotted name as separators and a
        ``.cache`` segment above the module's own name — ``pages.admin.auth_page``
        becomes ``pages/admin/.cache/auth_page``, the subdirectory of the cache
        root holding the page's method directories of shared steps; the ``.cache``
        parent keeps the generated directories of one module directory under one
        roof. The method's own name lands as one more segment on top of this base
        (see ``_scope_if_page_call``).
    """
    segments = page_class.__module__.split(".")
    segments.insert(-1, ".cache")

    return "/".join(segments)


@cache
def _page_files(page_class: type[BasePage]) -> frozenset[str]:
    """Collect the source files whose frames count as this page's own.

    Args:
        page_class: the concrete page class of the instance in hand.

    Returns:
        The page class's source file together with this module's file — the
        two places a frame may sit in while still acting for the page (its
        methods and the base's own ``__call__``); an unresolvable source file
        (a synthetic class without one) drops out, leaving the base module's
        file alone.
    """
    try:
        own = getsourcefile(page_class)
    except TypeError:  # a synthetic class whose module carries no file — the base module's file alone
        own = None

    return frozenset({own, __file__} - {None})


def _scope_if_page_call(page: BasePage) -> str | None:
    """Decide whether this proxy call comes from the page's own code, and from which method.

    Called directly from ``step`` / ``expect`` / ``group`` — two frames up is
    the proxy's caller. The walk stays inside the page's own source files and
    declares the call page-scoped exactly when a frame of this very instance
    (a bound method's ``self``, ``__call__`` included) initiated it; a test
    function, a test-class method (its ``self`` is the test object, never the
    page) and foreign helpers stop the walk at their first frame. The scope of
    a page call is the page's base scope plus the owning method's own name as
    the last segment — the step binds to the method, not to the page whole, so
    the same sentence of two methods is two cache entries, never one shared
    across their different contexts (a method's name is a plain identifier, a
    valid scope segment by construction).

    Args:
        page: the page instance whose proxy is executing.

    Returns:
        The calling page method's cache scope when the call is the page's own;
        ``None`` — the test's per-test address — otherwise.
    """
    frame = sys._getframe(2)  # this helper sits directly under the proxy; frame two is its caller
    files = _page_files(type(page))

    for _ in range(_CALLER_WALK_LIMIT):
        if frame is None or frame.f_code.co_filename not in files:
            return None

        # a method's ``self`` is its first parameter; a closure inside a method sees ``self``
        # only as a free variable — such a frame is the method's implementation detail, the
        # walk continues to the owning method itself
        if frame.f_code.co_varnames[:1] == ("self",) and frame.f_locals.get("self") is page:
            return f"{_page_scope(type(page))}/{frame.f_code.co_name}"

        frame = frame.f_back  # a closure inside a page method — keep walking to the method itself

    return None


class BasePage:
    """One tested-site page: the runtime plus a path; the call opens it.

    Args:
        web: the web runtime of the current test — the site base URL source and the step
            executor of the navigation; held as the public ``web`` attribute the way Endpoint
            holds its api.
        path: the page path resolved against the site base URL; ``""`` — the site root. The
            path may carry route parameters as ``:name`` tokens (``/catalog/:id/detail``) — such
            a page is activated with parameters (see ``__call__``); a static path is opened as
            is. The address arrives at construction (the fixture binds it) — a subclass declares
            behavior, never a path. Held as the public ``path`` attribute, immutable: an
            activation with parameters renders an address from it, never rewrites it.

    Raises:
        PrettyplayError: The path carries a brace, or a colon that opens no ``:name`` token —
            not a valid template, no page is constructed (see ``_path_tokens``).
    """

    def __init__(self, web: PrettyPlay, path: str) -> None:
        self.web = web
        self.path = path
        self._tokens = _path_tokens(path)  # the template is immutable — scanned once, here
        self._opened_url: str | None = None  # the address of the last activation — none before the first

    def _join(self, path: str) -> str:
        """Join a resolved page path with the site base URL — the one join of ``url`` and ``url_for``.

        Args:
            path: a page path with no token left — the static path or a rendered template.

        Returns:
            ``<base_url>/<path>`` with the joining slashes normalized; a path without a
            non-empty segment yields the base verbatim (see ``url``).

        Raises:
            PrettyplayError: The site base URL is unset — ``web.yml`` carries no top-level
                ``base_url``.
        """
        base = self.web.site_base_url

        if not base:
            raise PrettyplayError(
                "the site base URL is unset — set the top-level base_url key of web.yml to build page URLs"
            )

        stripped = path.lstrip("/")

        if not stripped:
            return base  # the declared base verbatim — its trailing slash is the site's own answer

        return f"{base.rstrip('/')}/{stripped}"

    def _check_params(self, params: Mapping[str, object] | None) -> tuple[dict[str, object], list[tuple[str, object]]]:
        """Check a parameter mapping against the tokens of the page and split it into the halves of the address.

        The parameters are the flat mapping of the api kind: a ``:``-prefixed key is a path
        parameter — the rest of the key is the token it feeds — and every other key is a query
        parameter. The check is the availability check of the dynamic reference of a
        parameterized activation: the rendered address is the step input of
        ``{% dynamic vars.url %}``, and a wrong mapping must never reach a cache entry — so it
        runs whole, before anything is rendered.

        Args:
            params: the parameters of the call — ``None`` for none.

        Returns:
            The path parameters by token name and the query pairs in the mapping's order — the
            two halves ``url_for`` renders.

        Raises:
            PrettyplayError: ``params`` is not a mapping or a key is not a string; a token has
                no value (named first); a ``:``-key names no token.
        """
        if params is None:
            params = {}

        if not isinstance(params, Mapping):
            raise PrettyplayError(
                f"invalid page params {params!r} — a mapping of a string key to its value, the path "
                f"parameters under ':'-prefixed keys: params={{':id': '42', 'q': 'x'}}"
            )

        if any(not isinstance(key, str) for key in params):
            raise PrettyplayError(
                f"invalid page params {params!r} — every key is a string: a path parameter under its "
                f"':<token>' key, a query parameter under its own name"
            )

        path_params = {key[1:]: value for key, value in params.items() if key.startswith(":")}
        query = [(key, value) for key, value in params.items() if not key.startswith(":")]

        missing = self._tokens - path_params.keys()

        if missing:
            names = ", ".join(repr(f":{name}") for name in sorted(missing))

            raise PrettyplayError(
                f"the page path {self.path!r} has a token without a value — {names}: pass every token as a "
                f"path parameter of the call (page(params={{{_params_hint(missing)}}}))"
            )

        unknown = path_params.keys() - self._tokens

        if unknown:
            names = ", ".join(repr(f":{name}") for name in sorted(unknown))

            raise PrettyplayError(
                f"the path parameter {names} names no token of the page path {self.path!r} — its tokens: "
                f"{sorted(f':{name}' for name in self._tokens)}"
            )

        return path_params, query

    @property
    def url(self) -> str:
        """The full page URL — the site base URL with this page's path.

        Returns:
            ``<base_url>/<path>`` with the joining slashes normalized — a trailing
            slash of the base and a leading slash of the path never duplicate. A path
            without a non-empty segment (``""`` or ``"/"``) yields the site base URL
            **verbatim**: a trailing slash declared in the top-level ``base_url`` is significant —
            servers may answer 404 to its slashed-off form, so the page never rewrites
            the declared base. The address of a static page is its own — the path, never a
            query: the query of an activation lives in the address that call renders (see
            :meth:`url_for`). A page with tokens has no single address: its ``url`` is the
            address of its **last activation** — the one the parameters of the latest call
            rendered (see ``__call__``); :meth:`url_for` renders an address for any
            parameters without activating.

        Raises:
            PrettyplayError: A page with tokens before its first activation — the address is
                a template, activate the page with parameters (the failure names the tokens).
            PrettyplayError: The site base URL is unset — ``web.yml`` carries no top-level
                ``base_url``.
        """
        if not self._tokens:
            return self._join(self.path)

        if self._opened_url is None:
            raise PrettyplayError(
                f"the page address is a template — activate with parameters: "
                f"page(params={{{_params_hint(self._tokens)}}}) (the path {self.path!r})"
            )

        return self._opened_url

    def url_for(self, params: Mapping[str, object] | None = None) -> str:
        """Render the address for one set of parameters — the tokens substituted, the query encoded.

        The address of the page for one set of parameter values — the page is not activated,
        no step runs; the join with the base URL follows :attr:`url` exactly. The parameters
        are checked whole before anything is rendered (see ``_check_params``) — the
        availability check of the dynamic reference of a parameterized activation: a token
        without a value or a ``:``-key naming no token never reaches a cache entry or the LLM.

        Args:
            params: the parameters of the address — a mapping whose ``:``-prefixed keys carry
                the path parameters by token name and whose other keys carry the query
                parameters, in the mapping's order; ``None`` — none, the address of a static
                page is its own ``url``.

        Returns:
            ``<base_url>/<rendered path>?<query>`` — the address the activation call opens
            with these parameters; the query half is present exactly when a non-``:`` key is,
            percent-encoded by ``urlencode`` (UTF-8, a space → ``+``, ``&`` / ``=`` / ``#`` /
            ``+`` escaped), a path value inserted verbatim.

        Raises:
            PrettyplayError: ``params`` is not a mapping or a key is not a string; a token has
                no value; a ``:``-key names no token; the site base URL is unset.
        """
        path_params, query = self._check_params(params)
        url = self._join(_render_path(self.path, path_params))

        return f"{url}?{urlencode(query)}" if query else url

    def step(
        self,
        text: str,
        *,
        tries: int | None = None,
        delay: float | None = None,
        vars: dict[str, object] | None = None,
    ) -> None:
        """Execute one action step sentence through the bound runtime.

        The sentence carries the calling page method's cache scope when the call comes from
        the page's own code — a method of this class or the activation call; an inline call
        from a test addresses the step under the test's own cache key (see the module
        docstring).

        Args:
            text: The step sentence — the template source, exactly as ``web.step`` takes it.
            tries: Keyword-only retry count; ``None`` — the settle mode (see ``web.step``).
            delay: Keyword-only quiet pre-step pause in seconds.
            vars: Keyword-only call-local inputs of the step — values of any type, passed to
                the runtime unchanged.
        """
        self.web.step(text, tries=tries, delay=delay, vars=vars, _scope=_scope_if_page_call(self))

    def expect(
        self,
        text: str,
        *,
        tries: int | None = None,
        delay: float | None = None,
        vars: dict[str, object] | None = None,
    ) -> None:
        """Execute one assertion step sentence through the bound runtime.

        The scope rule is exactly that of :meth:`step` — the calling method's scope from the
        page's own code, the test's address from a test's inline call.

        Args:
            text: The expectation sentence — the template source, exactly as ``web.expect``
                takes it.
            tries: Keyword-only retry count; ``None`` — the settle mode.
            delay: Keyword-only quiet pre-step pause in seconds.
            vars: Keyword-only call-local inputs of the expectation — values of any type,
                passed to the runtime unchanged.
        """
        self.web.expect(text, tries=tries, delay=delay, vars=vars, _scope=_scope_if_page_call(self))

    def group(self, prompt: str, *, speed: int | None = None, delay: float | None = None) -> StepGroup:
        """Open the group authoring block through the bound runtime.

        The scope rule is exactly that of :meth:`step` — a group opened from the page's own
        code carries the calling method's scope for every step of the block; opened inline
        from a test it addresses under the test's cache key.

        Args:
            prompt: The group prompt — the shared goal of the mini-scenario.
            speed: Keyword-only group pace, an integer 0-100.
            delay: Keyword-only quiet pause before the group's first step, seconds.

        Returns:
            The authoring group object — the same ``web.group`` yields.
        """
        return self.web.group(prompt, speed=speed, delay=delay, _scope=_scope_if_page_call(self))

    def __call__(self, params: Mapping[str, object] | None = None) -> BasePage:
        """Open this page — one action step sentence carrying the full URL — and return self.

        The page performs its characteristic action on call, the pattern of the api kind's
        ``Endpoint``: ``page_login()`` opens the page, ``with page_login() as page:`` scopes
        the work on it under a short local name. The navigation is an ordinary step of the
        cycle executed through the page's own proxy — it carries the ``__call__`` method's
        cache scope (the page's base scope with ``__call__`` as the last segment), so the
        opening sentence is one shared entry for every test of this page: the first run
        generates and caches it, the replay executes the cached code, a failure heals. Never
        override — scenario logic lives in named methods.

        Without parameters the sentence is the plain ``Open <url>`` — a page with tokens has no
        single address then and fails through :attr:`url` naming its tokens, before any step.
        With parameters — ``page_product(params={":id": "123456", "q": "x"})``, the flat mapping
        of the api kind — the address is rendered first (:meth:`url_for`; a wrong mapping raises
        and no step is recorded) and the sentence takes the dynamic form ``Open {% dynamic
        vars.url %}`` with that address as the step input: the sentence never changes with the
        values, so the parameterized activation is the one ``__call__`` entry for **every** value
        of every test of this page — the generated code reads the address from ``DYNAMICS["url"]``.
        The opened address becomes the ``url`` of a page with tokens until the next activation
        — the path itself never changes. A static page is activated without parameters; it may
        still take query parameters — ``page(params={"sort": "popular"})`` — the same dynamic form.

        Args:
            params: the parameters of the activation — ``None`` for none; otherwise a mapping
                whose ``:``-prefixed keys carry the path parameters by token name and whose
                other keys carry the query parameters (see :meth:`url_for`).

        Returns:
            This page — opened, ready for the block.

        Raises:
            PrettyplayError: ``params`` is not a mapping or a key is not a string; a token has no
                value; a ``:``-key names no token (a static page activated with a path parameter
                included); the site base URL is unset; a page with tokens is activated without
                parameters.
        """
        if params is None:
            self.step(f"Open {self.url}")  # a page with tokens fails here through ``url``, before any step

            return self

        url = self.url_for(params)  # the checks run whole before a step could be recorded
        self.step("Open {% dynamic vars.url %}", vars={"url": url})
        self._opened_url = url  # ``url`` of a page with tokens — the opened address until the next activation

        return self

    def __enter__(self) -> BasePage:
        """Enter the page block; the activation call has opened the page.

        Returns:
            This page — the short local name of the ``with`` block.
        """
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        """Leave the page block — scoping only.

        The runtime lifecycle belongs to the ``web`` fixture of the plugins cell: the exit
        closes nothing and never suppresses — a falsy return keeps the exception propagating.
        """
        return None
