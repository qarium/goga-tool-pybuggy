"""Tests for the web fix status line — ``statuses/web_fix.py``.

Contract: the facade signature; behavior: the five literal registration calls in pipeline order.
"""

import inspect

from goga_tool_pybuggy.statuses import register_web_fix_statuses


class TestRegisterWebFixStatusesContract:
    """Facade exposure and signature surface of the web fix status routine."""

    def test_register_web_fix_statuses_importable_from_facade(self):
        """The routine is importable from the statuses cell facade."""
        assert callable(register_web_fix_statuses)

    def test_register_web_fix_statuses_signature_matches_contract(self):
        """The routine carries exactly one ``context: object`` parameter and returns ``None``."""
        signature = inspect.signature(register_web_fix_statuses)

        assert list(signature.parameters) == ["context"]
        assert signature.parameters["context"].annotation is object
        assert signature.return_annotation is None


class TestRegisterWebFixStatusesBehavior:
    """The five literal registration calls in pipeline order."""

    def test_register_web_fix_statuses_registers_five_statuses_in_order(self, recorder_context):
        """The web fix line is an independent chain anchored at the built-in empty status."""
        register_web_fix_statuses(recorder_context)

        assert recorder_context.calls == [
            ("web.fix.collected", "fix-collect.md", "empty", None),
            ("web.fix.analyzed", "fix-analysis.md", "pybuggy.web.fix.collected", None),
            ("web.fix.planned", "fix-plan.md", "pybuggy.web.fix.analyzed", None),
            ("web.fix.executed", "fix-execute.md", "pybuggy.web.fix.planned", None),
            ("web.fix.reviewed", "fix-review.md", "pybuggy.web.fix.executed", None),
        ]
