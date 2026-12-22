"""Tests for the autonomous workflow builder — ``autonomous/workflow.py``.

Contract: the facade signature; behavior: the record-driven auto-approval window, the auto-launched
acceptance stage, and the build extend entry.
"""

import inspect

import pytest
from goga.pipeline.workflow import WorkflowDocument
from goga_tool_pybuggy.autonomous import build_autonomous_workflow
from goga_tool_pybuggy.autonomous.contributions import (
    AUTOMATE_CONTRIBUTION,
    CONTRIBUTIONS,
    PATCH_CONTRIBUTION,
    WEB_AUTOMATE_CONTRIBUTION,
)

_WINDOW_STAGES = [
    "review-testcases",
    "create-testcases",
    "code-design",
    "design-review",
    "coding-plan",
    "plan-review",
    "commit-changes",
]

_PATCH_WINDOW_STAGES = [
    "review-impact",
    "apply-manifests",
    "code-design",
    "design-review",
    "coding-plan",
    "plan-review",
    "commit-changes",
]

_WEB_WINDOW_STAGES = [
    "testcases-review",
    "code-design",
    "design-review",
    "coding-plan",
    "plan-review",
    "commit-changes",
]

# The acceptance stage rides after the window in every record's document — its authored manual
# trigger cancelled, no approve directive (the stage keeps its communication).
_ACCEPT_STAGE = "accept-result"


class TestBuildAutonomousWorkflowContract:
    """Facade exposure and signature surface of the workflow builder."""

    def test_build_autonomous_workflow_importable_from_facade(self):
        """The builder is importable from the autonomous cell facade."""
        assert callable(build_autonomous_workflow)

    def test_build_autonomous_workflow_signature_matches_contract(self):
        """The builder takes the contribution record and returns the platform document type."""
        signature = inspect.signature(build_autonomous_workflow)

        assert list(signature.parameters) == ["contribution"]
        assert signature.parameters["contribution"].annotation == "PipelineContribution"
        assert signature.return_annotation == "WorkflowDocument"


class TestBuildAutonomousWorkflowBehavior:
    """The record-driven document shape and the deterministic rebuild."""

    def test_build_autonomous_workflow_document_shape(self):
        """The automate record's document carries the seven-stage window, the acceptance stage, and the build entry."""
        document = build_autonomous_workflow(AUTOMATE_CONTRIBUTION)

        assert isinstance(document, WorkflowDocument)
        assert document.prompt is None
        assert document.memory is None
        assert list(document.stages) == [*_WINDOW_STAGES, _ACCEPT_STAGE]
        assert all(stage.approve == "auto" for name, stage in document.stages.items() if name != _ACCEPT_STAGE)

        build = document.extend["build"]

        assert build.after == ["commit-changes"]
        assert build.before is None
        assert build.body == {
            "title": "Build tests",
            "script": 'python3 -P -m goga.build "$(python3 -m goga history path -f plan.md)"',
            "after_script": "rm -rf .ralphex",
            "timeout": "8h",
        }

        assert "accept-result" not in document.extend

    def test_build_autonomous_workflow_patch_document_shape(self):
        """The patch record's document carries the patch window, the acceptance stage, and the workplan build script."""
        document = build_autonomous_workflow(PATCH_CONTRIBUTION)

        assert isinstance(document, WorkflowDocument)
        assert document.prompt is None
        assert document.memory is None
        assert list(document.stages) == [*_PATCH_WINDOW_STAGES, _ACCEPT_STAGE]
        assert all(stage.approve == "auto" for name, stage in document.stages.items() if name != _ACCEPT_STAGE)

        build = document.extend["build"]

        assert build.after == ["commit-changes"]
        assert build.before is None
        assert build.body == {
            "title": "Build tests",
            "script": 'python3 -P -m goga.build "$(python3 -m goga history path -f workplan.md)"',
            "after_script": "rm -rf .ralphex",
            "timeout": "8h",
        }

        assert "accept-result" not in document.extend

    def test_build_autonomous_workflow_web_document_shape(self):
        """The web record's document carries the six-stage window, the acceptance stage, and the plan build script."""
        document = build_autonomous_workflow(WEB_AUTOMATE_CONTRIBUTION)

        assert isinstance(document, WorkflowDocument)
        assert document.prompt is None
        assert document.memory is None
        assert list(document.stages) == [*_WEB_WINDOW_STAGES, _ACCEPT_STAGE]
        assert all(stage.approve == "auto" for name, stage in document.stages.items() if name != _ACCEPT_STAGE)

        build = document.extend["build"]

        assert build.after == ["commit-changes"]
        assert build.before is None
        assert build.body == {
            "title": "Build tests",
            "script": 'python3 -P -m goga.build "$(python3 -m goga history path -f plan.md)"',
            "after_script": "rm -rf .ralphex",
            "timeout": "8h",
        }

        assert "accept-result" not in document.extend

    @pytest.mark.parametrize("contribution", CONTRIBUTIONS, ids=["api.automate", "api.patch", "web.automate"])
    def test_build_autonomous_workflow_acceptance_stage_launches_itself_and_keeps_communication(self, contribution):
        """The acceptance stage carries only the manual-launch cancellation — no approve: it still talks to the user."""
        stage = build_autonomous_workflow(contribution).stages[_ACCEPT_STAGE]

        assert stage.manual is False
        assert stage.approve is None
        assert stage.prompt is None
        assert stage.skills is None

    @pytest.mark.parametrize("contribution", CONTRIBUTIONS, ids=["api.automate", "api.patch", "web.automate"])
    def test_build_autonomous_workflow_window_stages_leave_the_launch_mode_alone(self, contribution):
        """Only the acceptance stage carries a manual instruction — the window stages leave their trigger alone."""
        document = build_autonomous_workflow(contribution)

        assert all(document.stages[name].manual is None for name in contribution.window)

    @pytest.mark.parametrize("contribution", CONTRIBUTIONS, ids=["api.automate", "api.patch", "web.automate"])
    def test_build_autonomous_workflow_deterministic(self, contribution):
        """Two calls with the same record return deeply equal documents — a pure builder."""
        first = build_autonomous_workflow(contribution)
        second = build_autonomous_workflow(contribution)

        assert first == second
