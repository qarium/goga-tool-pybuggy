"""The pybuggy automate status line — the automate remainder on the topic status scale.

The one status whose artifact carries no builtin status; the other automate artifacts
(``design.md``, ``plan.md``, ``completed/plan.md``) are builtin-marked and get no pybuggy
status. Test cases are not an artifact of the automate pipelines — a test case is a Routine
of a materialized CODEMANIFEST — so the line registers no testcases status.
"""

from .guard import register_unique


def register_automate_statuses(context: object) -> None:
    """Register the automate remainder — the single non-builtin automate status.

    Registered names carry no tool prefix; the platform assigns the tool identity. A guard
    skip never cancels the remaining registrations of this hook.

    Args:
        context: The registration surface scoped to the tool.
    """
    register_unique(
        context,
        "automate.requirements-created",
        "requirements.md",
        after="defined",
        before="prototyped",
    )
