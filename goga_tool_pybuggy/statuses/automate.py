"""The pybuggy automate status line — the automate remainder on the topic status scale.

The two statuses whose artifacts carry no builtin status; the other automate artifacts
(``plan.md``, ``design.md``, ``arch.md``, ``completed/plan.md``) are builtin-marked and get
no pybuggy status.
"""

from .guard import register_unique


def register_automate_statuses(context: object) -> None:
    """Register the automate remainder — the two non-builtin automate statuses.

    Registered names carry no tool prefix; the platform assigns the tool identity. A guard
    skip never cancels the remaining registrations of this hook.

    Args:
        context: The registration surface scoped to the tool.
    """
    register_unique(context, "automate.testcases-designed", "testcases.md", after="backlog", before="prototyped")

    register_unique(
        context,
        "automate.requirements-created",
        "requirements.md",
        after="defined",
        before="pybuggy.automate.testcases-designed",
    )
