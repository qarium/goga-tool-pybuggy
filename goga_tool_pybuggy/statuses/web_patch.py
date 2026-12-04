"""The pybuggy web patch status line — the topic status registrations for web.patch runs.

A three-status chain anchored at the built-in ``empty``; the ``commit-changes`` stage writes
no artifact and gets no status — the line stops at three registrations by design.
"""

from .guard import register_unique


def register_web_patch_statuses(context: object) -> None:
    """Register the web patch status line.

    Registered names carry no tool prefix; the platform assigns the tool identity. A guard
    skip never cancels the remaining registrations of this hook.

    Args:
        context: The registration surface scoped to the tool.
    """
    register_unique(context, "web.patch.planned", "patch-plan.md", after="empty")

    register_unique(context, "web.patch.applied", "patch-apply.md", after="pybuggy.web.patch.planned")

    register_unique(
        context,
        "web.patch.accepted",
        "patch-accept.md",
        after="pybuggy.web.patch.applied",
    )
