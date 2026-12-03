"""The pybuggy api patch status line — the topic status registrations for api.patch runs.

An independent chain anchored at the built-in ``empty``, sharing no statuses with the automate
and fix lines.
"""

from .guard import register_unique


def register_patch_statuses(context: object) -> None:
    """Register the api patch status line.

    Registered names carry no tool prefix; the platform assigns the tool identity. A guard
    skip never cancels the remaining registrations of this hook.

    Args:
        context: The registration surface scoped to the tool.
    """
    register_unique(context, "api.patch.intended", "intent.md", after="empty")

    register_unique(context, "api.patch.analyzed", "impact.md", after="pybuggy.api.patch.intended")

    register_unique(context, "api.patch.applied", "apply.md", after="pybuggy.api.patch.analyzed")

    register_unique(context, "api.patch.designed", "rework.md", after="pybuggy.api.patch.applied")

    register_unique(context, "api.patch.planned", "workplan.md", after="pybuggy.api.patch.designed")

    register_unique(context, "api.patch.done", "completed/workplan.md", after="pybuggy.api.patch.planned")
