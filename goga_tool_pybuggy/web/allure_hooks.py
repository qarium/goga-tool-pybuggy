"""Allure step reporting over the prettyplay hook contract — steps, groups, failure screenshots.

Active only when allure-pytest is installed; otherwise ``allure`` stays ``None`` and no hooks are built.
"""

from contextlib import ExitStack, suppress
from types import TracebackType

from playwright.sync_api import Error as PlaywrightError
from prettyplay import PrettyPlay, StepHooks
from prettyplay.failures import PrettyplayError

try:
    import allure
except ImportError:
    allure = None


class _AllureStepWrapper:
    """An allure step context that exits broken when ``fail`` recorded a failure."""

    def __init__(self, title: str) -> None:
        self._step = allure.step(title)
        self._failed_exception: Exception | None = None

    def __enter__(self) -> "_AllureStepWrapper":
        self._step.__enter__()

        return self

    def fail(self, reason: str, *, cls: type[Exception] = AssertionError) -> None:
        """Record the failure the step context exits with."""
        self._failed_exception = cls(reason)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        # a real block exception leads, a recorded failure follows — the class follows the instance
        error_to_raise = exc_value or self._failed_exception

        if error_to_raise:
            return self._step.__exit__(type(error_to_raise), error_to_raise, traceback)

        return self._step.__exit__(None, None, None)


class AllureStepHooks(StepHooks):
    """Allure reporting over the prettyplay step events — nested steps and groups, balanced exits.

    Two exit stacks keep the enter/exit pairs balanced when a step fails mid-group; the failure
    screenshot is captured best-effort.

    Args:
        play: The prettyplay runtime whose steps are reported — the failure screenshot source.
    """

    def __init__(self, play: PrettyPlay) -> None:
        self._play = play

        self._step: _AllureStepWrapper | None = None
        self._step_stack = ExitStack()
        self._group_stack = ExitStack()

    def on_group_started(self, group_prompt: str) -> None:
        """Enter an allure step ``[group] <group_prompt>`` on the group stack."""
        self._group_stack.enter_context(allure.step("[group] " + group_prompt))

    def on_group_finished(self, group_prompt: str) -> None:  # noqa: ARG002
        """Close the group stack — every entered group context exits."""
        self._group_stack.close()
        self._group_stack = ExitStack()

    def on_step_started(self, step_text: str, step_type: str) -> None:
        """Enter an allure step ``[<step_type>] <step_text>`` on the step stack."""
        self._step = _AllureStepWrapper(f"[{step_type}] {step_text}")
        self._step_stack.enter_context(self._step)

    def on_step_failed(self, step_text: str, step_type: str, error: str) -> None:  # noqa: ARG002
        """Mark the current step failed and attach the best-effort failure screenshot.

        An assertion step is marked broken with ``AssertionError``, any other with ``Exception``.
        """
        self._step.fail(error, cls=AssertionError if step_type == "assertion" else Exception)

        # best-effort: no page (PrettyplayError) or a capture failure (PlaywrightError) — both swallowed
        with suppress(PlaywrightError, PrettyplayError):
            allure.attach(
                self._play.get_screenshot(),
                name="screenshot.png",
                attachment_type=allure.attachment_type.PNG,
            )

    def on_step_finished(self, step_text: str, step_type: str, outcome: str) -> None:  # noqa: ARG002
        """Close the step stack — the step context exits with the accumulated failure."""
        self._step_stack.close()
        self._step_stack = ExitStack()
