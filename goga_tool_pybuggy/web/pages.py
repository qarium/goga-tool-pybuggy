"""The page-object base of the web test kind — a tested-site page bound to the web runtime."""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Mapping
from functools import cache
from inspect import getsourcefile
from urllib.parse import urlencode

from prettyplay import PrettyPlay, StepGroup
from prettyplay.failures import PrettyplayError

#: Caller-frame walk limit of ``_scope_if_page_call`` — deeper nesting inside a page module is a bug.
_CALLER_WALK_LIMIT = 8

#: A route parameter of a page path — ``:name``: a colon, then an identifier, at a token boundary
#: (``:id`` never matches inside ``:identity`` or ``:order-id``, nor glued to a preceding word).
_PATH_TOKEN = re.compile(r"(?<!\w):([A-Za-z_][A-Za-z0-9_]*)(?!\w|-\w)")

#: Every colon of a page path — the companion scan of ``_path_tokens``.
_PATH_COLON = re.compile(r":")


def _path_tokens(path: str) -> frozenset[str]:
    """Validate a page path as a route template and collect its ``:name`` token names.

    Every colon must open a token; a brace is prettyplay's marker territory, never a page placeholder.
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

        if token is None:
            raise PrettyplayError(
                f"invalid page path {path!r} — a route parameter is ':name': a colon, then a Python "
                f"identifier, ending at a token boundary; the colon at position {colon.start()} opens none"
            )

        names.add(token.group(1))

    return frozenset(names)


def _render_path(path: str, values: Mapping[str, object]) -> str:
    """Substitute the ``:name`` tokens of a validated path with the string of their values."""
    return _PATH_TOKEN.sub(lambda token: str(values[token.group(1)]), path)


def _params_hint(tokens: Iterable[str]) -> str:
    """Render the inside of the ``params={…}`` activation hint naming every token."""
    keys = [":" + name for name in sorted(tokens)]

    return ", ".join(f"{key!r}: …" for key in keys)


@cache
def _page_scope(page_class: type[BasePage]) -> str:
    """Base cache scope of a page class — its module path with a ``.cache`` segment above the module name."""
    segments = page_class.__module__.split(".")
    segments.insert(-1, ".cache")

    return "/".join(segments)


@cache
def _page_files(page_class: type[BasePage]) -> frozenset[str]:
    """Source files whose frames count as the page's own — the class's file and this module's."""
    try:
        own = getsourcefile(page_class)
    except TypeError:
        own = None

    return frozenset({own, __file__} - {None})


def _scope_if_page_call(page: BasePage) -> str | None:
    """Cache scope of this proxy call when it comes from the page's own method, else ``None``.

    Called two frames under the proxy. The walk stays inside the page's own source files and stops
    at the first foreign frame — a test function, a test-class method, a foreign helper.
    """
    frame = sys._getframe(2)
    files = _page_files(type(page))

    for _ in range(_CALLER_WALK_LIMIT):
        if frame is None or frame.f_code.co_filename not in files:
            return None

        # a closure inside a page method sees ``self`` only as a free variable — walk on to the method
        if frame.f_code.co_varnames[:1] == ("self",) and frame.f_locals.get("self") is page:
            return f"{_page_scope(type(page))}/{frame.f_code.co_name}"

        frame = frame.f_back

    return None


class BasePage:
    """One tested-site page: the web runtime plus a path; the call opens it.

    Args:
        web: the web runtime of the current test — the base URL source and the step executor.
        path: the page path against the site base URL; ``""`` is the site root. May carry ``:name``
            route parameters — such a page is activated with ``params=`` (see ``__call__``).

    Raises:
        PrettyplayError: The path carries a brace, or a colon opening no ``:name`` token.
    """

    def __init__(self, web: PrettyPlay, path: str) -> None:
        self.web = web
        self.path = path
        self._tokens = _path_tokens(path)
        self._opened_url: str | None = None

    def _join(self, path: str) -> str:
        """Join a resolved page path with the site base URL — ``<base_url>/<path>``."""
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
        """Check a params mapping against the path tokens; split it into path params and query pairs.

        ``:``-prefixed keys are path parameters by token name, the rest are query parameters. The check
        runs whole before anything is rendered — a wrong mapping never reaches a cache entry.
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

        An empty path yields the base URL verbatim (a declared trailing slash is significant). A page
        with tokens has no single address: ``url`` is the address of its last activation, and raises
        before the first one.

        Raises:
            PrettyplayError: A page with tokens before its first activation; the base URL is unset.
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
        """Render the address for one set of parameters without opening the page; the query percent-encoded.

        Args:
            params: ``:``-prefixed keys are path parameters by token name, other keys are query
                parameters in mapping order; ``None`` — none.

        Raises:
            PrettyplayError: A token without a value, a ``:``-key naming no token, the base URL unset.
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
        """Execute one action step sentence through the bound runtime, under the caller's cache scope.

        Args:
            text: The step sentence — the template source, as ``web.step`` takes it.
            tries: Retry count; ``None`` — the settle mode.
            delay: Quiet pre-step pause, seconds.
            vars: Call-local inputs of the step.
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
        """Execute one assertion step sentence through the bound runtime; the scope rule of ``step``.

        Args:
            text: The expectation sentence — the template source, as ``web.expect`` takes it.
            tries: Retry count; ``None`` — the settle mode.
            delay: Quiet pre-step pause, seconds.
            vars: Call-local inputs of the expectation.
        """
        self.web.expect(text, tries=tries, delay=delay, vars=vars, _scope=_scope_if_page_call(self))

    def group(self, prompt: str, *, speed: int | None = None, delay: float | None = None) -> StepGroup:
        """Open the group authoring block through the bound runtime; the scope rule of ``step``.

        Args:
            prompt: The group prompt — the shared goal of the mini-scenario.
            speed: Group pace, an integer 0-100.
            delay: Quiet pause before the group's first step, seconds.

        Returns:
            The authoring group object.
        """
        return self.web.group(prompt, speed=speed, delay=delay, _scope=_scope_if_page_call(self))

    def __call__(self, params: Mapping[str, object] | None = None) -> BasePage:
        """Open this page — one action step sentence carrying the full URL — and return self.

        Without parameters the sentence is ``Open <url>``; with parameters the address is rendered by
        ``url_for`` and the sentence takes the dynamic form ``Open {% dynamic vars.url %}`` — one shared
        cache entry for every value. Never override: scenario logic lives in named methods.

        Args:
            params: The parameters of the activation — see ``url_for``.

        Returns:
            This page — opened, ready for the block.

        Raises:
            PrettyplayError: A wrong params mapping (see ``url_for``); a page with tokens activated
                without parameters; the base URL unset.
        """
        if params is None:
            self.step(f"Open {self.url}")  # a page with tokens fails here through ``url``, before any step

            return self

        url = self.url_for(params)  # the checks run whole before a step could be recorded
        self.step("Open {% dynamic vars.url %}", vars={"url": url})
        self._opened_url = url

        return self

    def __enter__(self) -> BasePage:
        """Enter the page block; the activation call has opened the page."""
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        """Leave the page block — scoping only; the ``web`` fixture owns the runtime lifecycle."""
        return None
