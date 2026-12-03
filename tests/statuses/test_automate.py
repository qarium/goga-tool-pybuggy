"""Tests for the automate status line — ``statuses/automate.py``.

Contract: the facade signature; behavior: the two literal guard calls of the automate
remainder in the normative table order.
"""

import inspect

from goga_tool_pybuggy.statuses import register_automate_statuses


class TestRegisterAutomateStatusesContract:
    """Facade exposure and signature surface of the automate status routine."""

    def test_register_automate_statuses_importable_from_facade(self):
        """The routine is importable from the statuses cell facade."""
        assert callable(register_automate_statuses)

    def test_register_automate_statuses_signature_matches_contract(self):
        """The routine carries exactly one ``context: object`` parameter and returns ``None``."""
        signature = inspect.signature(register_automate_statuses)

        assert list(signature.parameters) == ["context"]
        assert signature.parameters["context"].annotation is object
        assert signature.return_annotation is None


class TestRegisterAutomateStatusesBehavior:
    """The two literal guard calls of the automate remainder in the normative order."""

    def test_register_automate_statuses_registers_two_statuses_in_order(self, recorder_context):
        """The remainder registers testcases between builtins and requirements below it."""
        register_automate_statuses(recorder_context)

        assert recorder_context.calls == [
            ("automate.testcases-designed", "testcases.md", "backlog", "prototyped"),
            (
                "automate.requirements-created",
                "requirements.md",
                "defined",
                "pybuggy.automate.testcases-designed",
            ),
        ]

    def test_register_automate_statuses_second_run_registers_nothing(self, recorder_context):
        """A second run of the line over the same surface registers no duplicate statuses.

        Every artifact of the line is already tracked, so the guard skips each call — the
        one-status-per-artifact invariant that a direct ``register`` bypass would break.
        """
        register_automate_statuses(recorder_context)

        once = list(recorder_context.calls)

        register_automate_statuses(recorder_context)

        assert recorder_context.calls == once
