"""Integration tests for the autonomy bridge — the feature's end-to-end chains.

Covers the run chain with the real resolver, the emit↔consume YAML bridge, the real platform delivery,
and the drift guard between the contribution windows and the shipped pipeline conventions.
"""

import importlib.resources
import pathlib

import pytest
import yaml
from goga.pipeline.hooks.events import PipelineHooks
from goga.pipeline.hooks.identity import PipelineIdentity, WorkflowDecision, WorkIdentity
from goga_tool_pybuggy.autonomous import build_autonomous_workflow
from goga_tool_pybuggy.autonomous.amendment import amend_workflow
from goga_tool_pybuggy.autonomous.contributions import (
    AUTOMATE_CONTRIBUTION,
    CONTRIBUTIONS,
    PATCH_CONTRIBUTION,
    WEB_AUTOMATE_CONTRIBUTION,
)
from goga_tool_pybuggy.commands.init import build_config_data, build_web_config_data
from goga_tool_pybuggy.config import resolve_autonomy

from .autonomous.conftest import _AmendmentView, amendment_identity

# Minimal survey answers and surveyed specs; the autonomy confirm rides on top as the enabling
# or disabling answer.
_ANSWERS = {
    "base_url": "https://{{ HOST }}/api",
    "first_spec": {"name": "shop", "type": "swagger", "location": "specs/shop.yaml"},
}

_SPECS = [_ANSWERS["first_spec"]]

# Minimal surveyed web answers of the web branch.
_WEB_ANSWERS = {
    "provider": "openai",
    "agent_base_url": "https://llm.example",
    "generation_model": "glm-5.3",
    "classification_model": "glm-5.3",
    "browser_name": "chromium",
    "headless": True,
}

# The tool's pipeline identity as the platform delivers it at the amendment checkpoint.
_RUN_PIPELINE = PipelineIdentity(
    name="pybuggy:api.automate",
    description="Pybuggy API-test automate lifecycle",
    source="user",
)


def _deliver(pipeline: PipelineIdentity) -> object:
    """Drive the real platform amendment emission for one pipeline identity.

    Builds the run registry with the real ``register_hooks`` and delivers the checkpoint as ``run_pipeline`` does.

    Args:
        pipeline: The identity of the pipeline being composed.

    Returns:
        The ``WorkflowOverlay`` — the effective workflow and the provenance.
    """
    return PipelineHooks().amend_workflow(
        pipeline=pipeline,
        decision=WorkflowDecision(kind="silent-miss", workflow_name=None),
        workflow=None,
        work=WorkIdentity(branch="main"),
    )


class TestRunChain:
    """``amend_workflow`` end to end with the real resolver and a real config tree."""

    def test_amend_workflow_end_to_end_with_real_config(self, tool_config) -> None:
        """An enabled axis in the standard tree makes the hook contribute the fixed document."""
        tool_config("pipelines:\n  api.automate:\n    autonomous: true\n")
        view = _AmendmentView(_RUN_PIPELINE)

        amend_workflow(view)

        assert view.contributed == [build_autonomous_workflow(AUTOMATE_CONTRIBUTION)]

    def test_amend_workflow_end_to_end_patch_with_real_config(self, tool_config) -> None:
        """The real ``api.patch`` axis key routes through the real resolver to the patch-shaped document."""
        tool_config("pipelines:\n  api.patch:\n    autonomous: true\n")
        view = _AmendmentView(amendment_identity("pybuggy:api.patch"))

        amend_workflow(view)

        assert view.contributed == [build_autonomous_workflow(PATCH_CONTRIBUTION)]

    def test_amend_workflow_end_to_end_web_with_real_config(self, tool_config) -> None:
        """The real ``web.automate`` axis key in ``web.yml`` routes to the web-shaped document."""
        tool_config("pipelines:\n  web.automate:\n    autonomous: true\n", "web.yml")
        view = _AmendmentView(amendment_identity("pybuggy:web.automate"))

        amend_workflow(view)

        assert view.contributed == [build_autonomous_workflow(WEB_AUTOMATE_CONTRIBUTION)]

    def test_amend_workflow_web_run_reads_web_yml_only(self, tool_config) -> None:
        """An enabling entry in ``api.yml`` never enables a web run — the axis is per kind."""
        tool_config("pipelines:\n  web.automate:\n    autonomous: true\n")
        view = _AmendmentView(amendment_identity("pybuggy:web.automate"))

        amend_workflow(view)

        assert view.contributed == []

    def test_amend_workflow_end_to_end_disabled_is_silent_no_op(self, tool_config) -> None:
        """A disabled axis in the standard tree contributes nothing and raises nothing."""
        tool_config("pipelines:\n  api.automate:\n    autonomous: false\n")
        view = _AmendmentView(_RUN_PIPELINE)

        amend_workflow(view)

        assert view.contributed == []


class TestPlatformDelivery:
    """The hook through the real platform emission — registry, delivery, merge."""

    def test_real_delivery_contributes_and_merges_the_window(self, tool_config) -> None:
        """An enabled run's contribution survives the delivery check and merges."""
        tool_config("pipelines:\n  api.automate:\n    autonomous: true\n")

        overlay = _deliver(_RUN_PIPELINE)

        assert overlay.provenance == ["pybuggy"]
        assert overlay.workflow is not None
        assert overlay.workflow.prompt is None
        assert list(overlay.workflow.stages) == list(build_autonomous_workflow(AUTOMATE_CONTRIBUTION).stages)
        window_stages = (stage for name, stage in overlay.workflow.stages.items() if name != "accept-result")

        assert all(stage.approve == "auto" for stage in window_stages)
        assert overlay.workflow.stages["accept-result"].manual is False
        assert overlay.workflow.extend["build"].after == ["commit-changes"]

    def test_real_delivery_other_pipeline_is_the_passthrough(self, tool_config) -> None:
        """A non-qualifying pipeline commits nothing — the D1 gate at the platform boundary."""
        tool_config("pipelines:\n  api.automate:\n    autonomous: true\n")

        overlay = _deliver(amendment_identity("pybuggy:api.fix"))

        assert overlay.provenance == []
        assert overlay.workflow is None

    def test_real_delivery_disabled_axis_is_the_passthrough(self, tool_config) -> None:
        """A disabled axis commits nothing through the real emission."""
        tool_config("pipelines:\n  api.automate:\n    autonomous: false\n")

        overlay = _deliver(_RUN_PIPELINE)

        assert overlay.provenance == []
        assert overlay.workflow is None


class TestEmitConsumeBridge:
    """The onboarding payload, serialized to the standard tree, consumed by the resolver."""

    def test_build_config_data_payload_enables_resolve_autonomy(self, tool_config) -> None:
        """The enabling payload enables the resolver on both surveyed axes; the disabling one writes no axis."""
        enabling = build_config_data(dict(_ANSWERS), list(_SPECS), {"api.automate": True, "api.patch": True})
        tool_config(yaml.safe_dump(enabling))

        assert resolve_autonomy("api.automate", "api.yml") is True
        assert resolve_autonomy("api.patch", "api.yml") is True

        disabling = build_config_data(dict(_ANSWERS), list(_SPECS), None)

        assert "pipelines" not in disabling

        written: pathlib.Path = tool_config(yaml.safe_dump(disabling))

        assert "pipelines" not in yaml.safe_load(written.read_text(encoding="utf-8"))
        assert resolve_autonomy("api.automate", "api.yml") is False

    def test_build_web_config_data_payload_enables_resolve_autonomy(self, tool_config) -> None:
        """The enabling web payload enables the resolver on the web axis; the disabling one writes no axis."""
        enabling = build_web_config_data(dict(_WEB_ANSWERS), True)
        written = tool_config(yaml.safe_dump(enabling), "web.yml")

        assert written.name == "web.yml"
        assert resolve_autonomy("web.automate", "web.yml") is True

        disabling = build_web_config_data(dict(_WEB_ANSWERS), False)

        assert "pipelines" not in disabling


def _pipeline_stages(axis: str) -> list[dict]:
    """Read the declared stages of the shipped pipeline convention document.

    Args:
        axis: The pipeline axis key (``api.automate`` / ``api.patch`` / ``web.automate``)
            naming the shipped ``pipelines/<axis>.yml`` document of the package.

    Returns:
        The declared stage mappings, in document order.
    """
    resource = importlib.resources.files("goga_tool_pybuggy").joinpath(f"pipelines/{axis}.yml")

    return list(yaml.safe_load_all(resource.read_text(encoding="utf-8")))[1]


def _pipeline_stage_names(axis: str) -> list[str]:
    """Read the declared stage names of the shipped pipeline convention document.

    Args:
        axis: The pipeline axis key (``api.automate`` / ``api.patch`` / ``web.automate``)
            naming the shipped ``pipelines/<axis>.yml`` document of the package.

    Returns:
        The declared stage names, in document order.
    """
    return [stage["name"] for stage in _pipeline_stages(axis)]


class TestConventionDrift:
    """The contribution records against the shipped pipeline convention documents.

    Both sides are hand-maintained — the record windows here, the stage lists in the shipped
    YAML. This class is the seam that fails when a stage rename detaches the auto-approval
    window or the build anchor from the pipeline, or when the acceptance stage loses the
    manual trigger the contribution cancels.
    """

    @pytest.mark.parametrize("contribution", CONTRIBUTIONS, ids=["api.automate", "api.patch", "web.automate"])
    def test_every_window_stage_is_a_declared_pipeline_stage(self, contribution) -> None:
        """Each record's window names real stages of its pipeline — a renamed stage fails here."""
        stages = _pipeline_stage_names(contribution.axis)

        assert set(contribution.window) <= set(stages)

    @pytest.mark.parametrize("contribution", CONTRIBUTIONS, ids=["api.automate", "api.patch", "web.automate"])
    def test_the_build_anchor_names_a_real_stage_before_the_acceptance(self, contribution) -> None:
        """The build ``after`` anchor (the window's last stage) exists and precedes acceptance."""
        stages = _pipeline_stage_names(contribution.axis)

        assert contribution.window[-1] in stages
        assert "accept-result" in stages
        assert "accept-result" not in contribution.window

    @pytest.mark.parametrize("contribution", CONTRIBUTIONS, ids=["api.automate", "api.patch", "web.automate"])
    def test_the_acceptance_stage_keeps_its_authored_manual_trigger(self, contribution) -> None:
        """The contribution cancels a manual trigger — a non-manual accept-result fails the compile."""
        accept = next(stage for stage in _pipeline_stages(contribution.axis) if stage["name"] == "accept-result")

        assert accept.get("trigger") == "manual"
