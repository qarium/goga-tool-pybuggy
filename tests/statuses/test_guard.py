"""Tests for the shared registration guard — ``statuses/guard.py``.

Contract: the facade exposure and the signature surface. Behavior: the uniqueness scan over the
scale entries, the skip-with-warning on a taken artifact, and the keyword passthrough of the
registration call with both anchors unchanged.
"""

import inspect
import logging

import goga_tool_pybuggy.statuses
import pytest
from goga_tool_pybuggy.statuses import register_fix_statuses, register_unique

from .conftest import _TrackedEntry


class TestRegisterUniqueContract:
    """Facade exposure and signature surface of the shared registration guard."""

    def test_register_unique_importable_from_facade(self):
        """The guard is importable from the statuses cell facade and listed in ``__all__``."""
        assert callable(register_unique)

        assert "register_unique" in goga_tool_pybuggy.statuses.__all__

    def test_register_unique_signature_matches_contract(self):
        """The guard carries exactly the five declared parameters with the declared annotations."""
        signature = inspect.signature(register_unique)

        assert list(signature.parameters) == ["context", "name", "filepath", "after", "before"]
        assert signature.parameters["context"].annotation is object
        assert signature.parameters["name"].annotation is str
        assert signature.parameters["filepath"].annotation is str
        assert signature.parameters["after"].annotation == str | None
        assert signature.parameters["before"].annotation == str | None
        assert signature.return_annotation is bool


class _GuardContext:
    """Registration surface double with pre-seeded stages for the guard's uniqueness scan.

    Mimics the platform surface: ``stages`` exposes the scale entries the guard scans, and
    ``register`` applies the platform's structural anchor rule before recording an accepted
    registration.

    Attributes:
        calls: The ``(name, artifact, after, before)`` tuples of accepted registrations, in call
            order.
    """

    def __init__(self, stages: list[_TrackedEntry]) -> None:
        self._stages = stages
        self.calls: list[tuple[str, str, str | None, str | None]] = []

    @property
    def stages(self) -> list[_TrackedEntry]:
        """The pre-seeded scale entries — the guard's uniqueness input."""
        return self._stages

    def register(self, name: str, artifact: str, after: str | None = None, before: str | None = None) -> None:
        """Record one accepted registration after the platform's structural validation.

        Args:
            name: The registered status name (no tool prefix — the platform assigns identity).
            artifact: The topic artifact path the status tracks.
            after: The anchor the status sits above.
            before: The anchor the status must stay below.

        Raises:
            ValueError: Both anchors are missing — the platform's structural rule.
        """
        if after is None and before is None:
            raise ValueError(f"status entry 'pybuggy.{name}': at least one anchor is required")

        self.calls.append((name, artifact, after, before))


class TestRegisterUnique:
    """The uniqueness scan, the skip-with-warning, and the keyword passthrough."""

    def test_register_unique_registers_when_filepath_free(self):
        """A free artifact path issues the registration with its anchor and returns True."""
        context = _GuardContext(stages=[])

        result = register_unique(context, "web.patch.planned", "patch-plan.md", after="empty")

        assert result is True
        assert context.calls == [("web.patch.planned", "patch-plan.md", "empty", None)]

    def test_register_unique_passes_both_anchors_unchanged(self):
        """A range registration passes both anchors through to the surface unchanged."""
        context = _GuardContext(stages=[])

        result = register_unique(
            context,
            "automate.requirements-created",
            "requirements.md",
            after="defined",
            before="prototyped",
        )

        assert result is True
        assert context.calls == [("automate.requirements-created", "requirements.md", "defined", "prototyped")]

    def test_register_unique_skips_when_builtin_artifact_taken(self, caplog):
        """An artifact marked by a builtin status is skipped with exactly one structured warning."""
        context = _GuardContext(stages=[_TrackedEntry("done", "completed/plan.md")])
        caplog.set_level(logging.WARNING)

        result = register_unique(context, "automate.done", "completed/plan.md", after="done")

        assert result is False
        assert context.calls == []
        assert len(caplog.records) == 1

        record = caplog.records[0]

        assert record.getMessage() == "status artifact already tracked"
        assert record.status_name == "automate.done"
        assert record.artifact_path == "completed/plan.md"
        assert record.occupied_by == "done"

    def test_register_unique_skips_when_earlier_pybuggy_entry_taken(self, caplog):
        """An artifact taken by an earlier entry of the same run is skipped with one warning."""
        context = _GuardContext(stages=[_TrackedEntry("pybuggy.fix.collected", "fix-collect.md")])
        caplog.set_level(logging.WARNING)

        result = register_unique(context, "web.fix.collected", "fix-collect.md", after="empty")

        assert result is False
        assert context.calls == []
        assert len(caplog.records) == 1
        assert caplog.records[0].occupied_by == "pybuggy.fix.collected"

    def test_register_unique_passes_structural_violation_through(self, caplog):
        """A structural violation from the surface propagates undamped — no warning, no skip."""
        context = _GuardContext(stages=[])
        caplog.set_level(logging.WARNING)

        with pytest.raises(ValueError, match="at least one anchor is required"):
            register_unique(context, "my.status", "my.md")

        assert context.calls == []
        assert caplog.records == []

    def test_register_unique_does_not_cancel_remaining_registrations(self, caplog):
        """A guard skip inside a real line leaves the hook's remaining registrations intact."""
        context = _GuardContext(stages=[_TrackedEntry("pybuggy.fix.planned", "fix-plan.md")])
        caplog.set_level(logging.WARNING)

        register_fix_statuses(context)

        assert context.calls == [
            ("fix.collected", "fix-collect.md", "empty", None),
            ("fix.analyzed", "fix-analysis.md", "pybuggy.fix.collected", None),
            ("fix.executed", "fix-execute.md", "pybuggy.fix.planned", None),
            ("fix.reviewed", "fix-review.md", "pybuggy.fix.executed", None),
        ]
        assert len(caplog.records) == 1
        assert caplog.records[0].status_name == "fix.planned"
