"""The shared registration guard — one pybuggy status per artifact filepath."""

import logging

logger = logging.getLogger(__name__)


def register_unique(
    context: object,
    name: str,
    filepath: str,
    after: str | None = None,
    before: str | None = None,
) -> bool:
    """Register one status unless the artifact path is already taken.

    The shared funnel for every pybuggy status registration: the guard scans the scale entries
    visible on the registration surface and skips with one warning when the artifact filepath is
    already tracked — one artifact carries at most one status. A skip never cancels the
    remaining registrations of the calling hook. A successor anchored to the skipped name is
    still registered, but the platform drops it at scale assembly with its own
    ``skipping status registration`` warning — a mid-line skip can shrink the assembled line.

    Args:
        context: The registration surface scoped to the tool — exposes the registered ``stages``
            entries and the ``register`` call.
        name: The status name as the tool defines it — stored qualified by the platform as
            ``pybuggy.<name>``.
        filepath: The artifact path relative to the topic directory; nested paths are compared
            as plain strings.
        after: The anchor the status sits above; passed through to the surface unchanged.
        before: The anchor the status must stay below; passed through to the surface unchanged.

    Returns:
        True when the registration was issued; False when it was skipped.

    Raises:
        ValueError: A structural violation reported by the registration surface — the guard
            validates neither anchors nor names itself.
    """
    occupying = None

    for entry in context.stages:
        if entry.filepath == filepath:
            occupying = entry
            break

    if occupying is not None:
        logger.warning(
            "status artifact already tracked",
            extra={"status_name": name, "artifact_path": filepath, "occupied_by": occupying.name},
        )

        return False

    context.register(name, filepath, after=after, before=before)

    return True
