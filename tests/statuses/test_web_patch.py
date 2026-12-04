"""Tests for the web patch status line — ``statuses/web_patch.py``.

Contract: the facade exposure and the signature surface. Behavior: the three literal guard
calls in pipeline order, chained after the builtin ``empty`` with predecessor anchors.
"""

import inspect

import goga_tool_pybuggy.statuses
from goga_tool_pybuggy.statuses import register_web_patch_statuses


class TestRegisterWebPatchStatusesContract:
    """Facade exposure and signature surface of the web patch status routine."""

    def test_register_web_patch_statuses_importable_from_facade(self):
        """The routine is importable from the statuses cell facade and listed in ``__all__``."""
        assert callable(register_web_patch_statuses)

        assert "register_web_patch_statuses" in goga_tool_pybuggy.statuses.__all__

    def test_register_web_patch_statuses_signature_matches_contract(self):
        """The routine carries exactly one ``context: object`` parameter and returns ``None``."""
        signature = inspect.signature(register_web_patch_statuses)

        assert list(signature.parameters) == ["context"]
        assert signature.parameters["context"].annotation is object
        assert signature.return_annotation is None


class TestRegisterWebPatchStatusesBehavior:
    """The three literal guard calls in pipeline order."""

    def test_register_web_patch_statuses_registers_three_statuses_in_order(self, recorder_context):
        """The web patch line chains after the builtin empty, one status per pipeline stage."""
        register_web_patch_statuses(recorder_context)

        assert recorder_context.calls == [
            ("web.patch.planned", "patch-plan.md", "empty", None),
            ("web.patch.applied", "patch-apply.md", "pybuggy.web.patch.planned", None),
            ("web.patch.accepted", "patch-accept.md", "pybuggy.web.patch.applied", None),
        ]

    def test_register_web_patch_statuses_second_run_registers_nothing(self, recorder_context):
        """A second run of the line over the same surface registers no duplicate statuses.

        Every artifact of the line is already tracked, so the guard skips each call — the
        one-status-per-artifact invariant that a direct ``register`` bypass would break.
        """
        register_web_patch_statuses(recorder_context)

        once = list(recorder_context.calls)

        register_web_patch_statuses(recorder_context)

        assert recorder_context.calls == once
