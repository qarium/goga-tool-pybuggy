"""Tests for the patch status line — ``statuses/patch.py``.

Contract: the facade signature; behavior: the six literal guard calls in pipeline order —
the literals unchanged from the direct-register era, now routed through the guard.
"""

import inspect

import goga_tool_pybuggy.statuses
from goga_tool_pybuggy.statuses import register_patch_statuses


class TestRegisterPatchStatusesContract:
    """Facade exposure and signature surface of the patch status routine."""

    def test_register_patch_statuses_importable_from_facade(self):
        """The routine is importable from the statuses cell facade."""
        assert callable(register_patch_statuses)
        assert "register_patch_statuses" in goga_tool_pybuggy.statuses.__all__

    def test_register_patch_statuses_signature_matches_contract(self):
        """The routine carries exactly one ``context: object`` parameter and returns ``None``."""
        signature = inspect.signature(register_patch_statuses)

        assert list(signature.parameters) == ["context"]
        assert signature.parameters["context"].annotation is object
        assert signature.return_annotation is None


class TestRegisterPatchStatusesBehavior:
    """The six literal guard calls in pipeline order."""

    def test_register_patch_statuses_registers_six_statuses_in_order(self, recorder_context):
        """The patch line is an independent chain anchored at the built-in empty status."""
        register_patch_statuses(recorder_context)

        assert recorder_context.calls == [
            ("api.patch.intended", "intent.md", "empty", None),
            ("api.patch.analyzed", "impact.md", "pybuggy.api.patch.intended", None),
            ("api.patch.applied", "apply.md", "pybuggy.api.patch.analyzed", None),
            ("api.patch.designed", "rework.md", "pybuggy.api.patch.applied", None),
            ("api.patch.planned", "workplan.md", "pybuggy.api.patch.designed", None),
            ("api.patch.done", "completed/workplan.md", "pybuggy.api.patch.planned", None),
        ]

    def test_register_patch_statuses_second_run_registers_nothing(self, recorder_context):
        """A second run of the line over the same surface registers no duplicate statuses.

        Every artifact of the line is already tracked, so the guard skips each call — the
        one-status-per-artifact invariant that a direct ``register`` bypass would break.
        """
        register_patch_statuses(recorder_context)

        once = list(recorder_context.calls)

        register_patch_statuses(recorder_context)

        assert recorder_context.calls == once
