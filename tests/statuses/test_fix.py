"""Tests for the fix status line — ``statuses/fix.py``.

Contract: the facade signature; behavior: the five literal guard calls of the single neutral
fix line in the normative table order.
"""

import inspect

from goga_tool_pybuggy.statuses import register_fix_statuses


class TestRegisterFixStatusesContract:
    """Facade exposure and signature surface of the fix status routine."""

    def test_register_fix_statuses_importable_from_facade(self):
        """The routine is importable from the statuses cell facade."""
        assert callable(register_fix_statuses)

    def test_register_fix_statuses_signature_matches_contract(self):
        """The routine carries exactly one ``context: object`` parameter and returns ``None``."""
        signature = inspect.signature(register_fix_statuses)

        assert list(signature.parameters) == ["context"]
        assert signature.parameters["context"].annotation is object
        assert signature.return_annotation is None


class TestRegisterFixStatusesBehavior:
    """The five literal guard calls of the single neutral fix line in pipeline order."""

    def test_register_fix_statuses_registers_five_neutral_statuses_in_order(self, recorder_context):
        """The neutral line chains after the built-in empty — one lifecycle per topic."""
        register_fix_statuses(recorder_context)

        assert recorder_context.calls == [
            ("fix.collected", "fix-collect.md", "empty", None),
            ("fix.analyzed", "fix-analysis.md", "pybuggy.fix.collected", None),
            ("fix.planned", "fix-plan.md", "pybuggy.fix.analyzed", None),
            ("fix.executed", "fix-execute.md", "pybuggy.fix.planned", None),
            ("fix.reviewed", "fix-review.md", "pybuggy.fix.executed", None),
        ]

    def test_register_fix_statuses_second_run_registers_nothing(self, recorder_context):
        """A second run of the line over the same surface registers no duplicate statuses.

        Every artifact of the line is already tracked, so the guard skips each call — the
        one-status-per-artifact invariant that a direct ``register`` bypass would break.
        """
        register_fix_statuses(recorder_context)

        once = list(recorder_context.calls)

        register_fix_statuses(recorder_context)

        assert recorder_context.calls == once
