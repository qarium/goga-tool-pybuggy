"""The pybuggy web fix status line — the topic status registrations for web.fix runs.

An independent chain anchored at the built-in ``empty``, sharing no statuses with the automate,
api fix, and patch lines. The line tracks the fix artifacts of the web lifecycle.
"""


def register_web_fix_statuses(context: object) -> None:
    """Register the web fix status line.

    Registered names carry no tool prefix; the platform assigns the tool identity.

    Args:
        context: the registration surface scoped to the tool.
    """
    context.register("web.fix.collected", "fix-collect.md", after="empty")

    context.register("web.fix.analyzed", "fix-analysis.md", after="pybuggy.web.fix.collected")

    context.register("web.fix.planned", "fix-plan.md", after="pybuggy.web.fix.analyzed")

    context.register("web.fix.executed", "fix-execute.md", after="pybuggy.web.fix.planned")

    context.register("web.fix.reviewed", "fix-review.md", after="pybuggy.web.fix.executed")
