"""The autonomous workflow document — the record-driven contribution of a qualifying run.

The record's auto-approval window ending at ``commit-changes``, the build stage after it, and the
acceptance stage after the build — launched automatically (its authored manual trigger cancelled),
its communication left as authored.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .contributions import PipelineContribution

if TYPE_CHECKING:  # the platform document type — reached at call time in the builder
    from goga.pipeline.workflow import WorkflowDocument

_BUILD_NAME = "build"
_BUILD_TITLE = "Build tests"
_BUILD_AFTER_SCRIPT = "rm -rf .ralphex"
_BUILD_TIMEOUT = "8h"

# The acceptance stage — the same name in every qualifying pipeline. Authored with a manual
# trigger (a non-autonomous run builds outside the pipeline and launches it by hand); the
# contribution cancels the trigger so an autonomous run proceeds from the build into acceptance
# without a launch button. No approve directive: the stage keeps its communication — it still
# turns to the user (the failure triage) exactly as authored.
_ACCEPT_NAME = "accept-result"


def build_autonomous_workflow(contribution: PipelineContribution) -> WorkflowDocument:
    """Build the declarative autonomy contribution from the pipeline's record.

    Every stage of the record's window carries ``approve: "auto"``; the acceptance stage carries
    ``manual: False`` only — its authored manual trigger is cancelled, so the run goes from the
    build straight into acceptance, while the stage's communication stays as authored.

    Args:
        contribution: The pipeline's compile-time record — the window, the build artifact, and the
            extend positioning derive from it.

    Returns:
        A :class:`WorkflowDocument` with the ``stages`` overrides plus the single ``extend`` entry.
    """
    # Call-time import keeps goga out of the module's import-time dependencies.
    from goga.pipeline.workflow import (  # noqa: PLC0415
        WorkflowDocument,
        WorkflowExtendStage,
        WorkflowStage,
    )

    stages = {name: WorkflowStage(approve="auto") for name in contribution.window}
    stages[_ACCEPT_NAME] = WorkflowStage(manual=False)

    build_entry = WorkflowExtendStage(
        after=[contribution.window[-1]],
        body={
            "title": _BUILD_TITLE,
            "script": f'python3 -P -m goga.build "$(python3 -m goga history path -f {contribution.build_artifact})"',
            "after_script": _BUILD_AFTER_SCRIPT,
            "timeout": _BUILD_TIMEOUT,
        },
    )

    return WorkflowDocument(stages=stages, extend={_BUILD_NAME: build_entry})
