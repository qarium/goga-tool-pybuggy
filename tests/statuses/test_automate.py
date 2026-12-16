"""Tests for the automate status line — ``statuses/automate.py``.

Contract: the facade signature; behavior: the single literal guard call of the automate
remainder.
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
    """The single literal guard call of the automate remainder."""

    def test_register_automate_statuses_registers_requirements_between_builtins(self, recorder_context):
        """The remainder registers requirements between the built-in defined and prototyped statuses."""
        register_automate_statuses(recorder_context)

        assert recorder_context.calls == [
            ("automate.requirements-created", "requirements.md", "defined", "prototyped"),
        ]

    def test_register_automate_statuses_registers_no_testcases_status(self, recorder_context):
        """A test case is a Routine of a materialized CODEMANIFEST — the line registers no testcases status."""
        register_automate_statuses(recorder_context)

        assert all("testcases" not in name for name, _, _, _ in recorder_context.calls)
        assert all(artifact != "testcases.md" for _, artifact, _, _ in recorder_context.calls)

    def test_register_automate_statuses_second_run_registers_nothing(self, recorder_context):
        """A second run of the line over the same surface registers no duplicate statuses.

        The artifact of the line is already tracked, so the guard skips the call — the
        one-status-per-artifact invariant that a direct ``register`` bypass would break.
        """
        register_automate_statuses(recorder_context)

        once = list(recorder_context.calls)

        register_automate_statuses(recorder_context)

        assert recorder_context.calls == once
