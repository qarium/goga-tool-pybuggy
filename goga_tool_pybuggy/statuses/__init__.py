"""Statuses cell facade — the four pybuggy status lines and the shared registration guard."""

from .automate import register_automate_statuses
from .fix import register_fix_statuses
from .guard import register_unique
from .patch import register_patch_statuses
from .web_patch import register_web_patch_statuses

__all__ = [
    "register_automate_statuses",
    "register_fix_statuses",
    "register_patch_statuses",
    "register_unique",
    "register_web_patch_statuses",
]
