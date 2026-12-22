"""Prettyplay settings construction and the per-test ``generation_prompt`` decorator."""

import typing as t

import pytest
from prettyplay import BrowserConfig, PrettyConfig, SiteConfig


def build_pretty_config(
    config: PrettyConfig, strict_flag: bool, interactive_flag: bool, prompt_extra: str = ""
) -> PrettyConfig:
    """Materialize the validated web config with the resolved strict and interactive modes.

    Every field is set explicitly: prettyplay 0.0.4 adopts an explicit config verbatim — pyproject
    and the ``PRETTYPLAY_*`` env never load for it and never back-fill an empty field.

    Args:
        config: The validated web config — the activation of the web plugin.
        strict_flag: Forces strict even when the document says false.
        interactive_flag: Forces interactive the same way.
        prompt_extra: Per-test extra generation instructions, appended to the document prompt.

    Returns:
        The complete effective settings, adopted verbatim by the runtime.
    """
    fields = config.model_dump()

    browser = BrowserConfig(**fields.pop("browser"))
    site = SiteConfig(**fields.pop("site"))

    fields["strict"] = config.strict or strict_flag
    fields["interactive"] = config.interactive or interactive_flag

    fields["generation_prompt"] = "\n".join(part for part in (config.generation_prompt, prompt_extra) if part)

    return PrettyConfig(browser=browser, site=site, **fields)


def generation_prompt(text: str) -> t.Callable[..., t.Any]:
    """Mark one test with per-test extra generation instructions, appended to the document prompt.

    Stacked declarations apply top-to-bottom; the test is stamped with ``usefixtures("web")``.
    Nothing executes at decoration time beyond the validation.

    Args:
        text: The extra generation instructions — a non-empty, non-whitespace-only string, stripped.

    Returns:
        The decorator; the marked function is returned unchanged.

    Raises:
        ValueError: ``text`` is not a string or its stripped form is empty.
    """
    if not isinstance(text, str) or text.strip() == "":
        raise ValueError("generation_prompt text must be a non-empty, non-whitespace-only string")

    stripped = text.strip()

    def _decorate(item: t.Any) -> t.Any:
        marked = pytest.mark.pybuggy_generation_prompt(text=stripped)(item)

        return pytest.mark.usefixtures("web")(marked)

    return _decorate
