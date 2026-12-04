"""The pybuggy fix status line — the single neutral fix line on the topic status scale.

The fix artifacts are shared by the ``api.fix`` and ``web.fix`` pipelines, and one topic
hosts one fix lifecycle at a time — so the line carries pipeline-neutral names anchored at
the built-in ``empty``.
"""

from .guard import register_unique


def register_fix_statuses(context: object) -> None:
    """Register the single neutral fix line.

    Registered names carry no tool prefix; the platform assigns the tool identity. A guard
    skip never cancels the remaining registrations of this hook.

    Args:
        context: The registration surface scoped to the tool.
    """
    register_unique(context, "fix.collected", "fix-collect.md", after="empty")

    register_unique(context, "fix.analyzed", "fix-analysis.md", after="pybuggy.fix.collected")

    register_unique(context, "fix.planned", "fix-plan.md", after="pybuggy.fix.analyzed")

    register_unique(context, "fix.executed", "fix-execute.md", after="pybuggy.fix.planned")

    register_unique(context, "fix.reviewed", "fix-review.md", after="pybuggy.fix.executed")
