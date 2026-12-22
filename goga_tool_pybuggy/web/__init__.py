"""The web test kind library — browser UI tests as step sentences."""

from .allure_hooks import AllureStepHooks
from .logging_setup import EventLogFormatter, install_event_log_formatter
from .pages import BasePage
from .pretty import build_pretty_config, generation_prompt

__all__ = [
    "AllureStepHooks",
    "BasePage",
    "EventLogFormatter",
    "build_pretty_config",
    "generation_prompt",
    "install_event_log_formatter",
]
