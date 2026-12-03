"""Scale-assembly regression tests — the four status lines against the real goga platform axis.

The registration routines hand anchors to the platform; the platform resolves them against
its built-in axis at scale assembly. These tests resolve every anchor through the platform's
own placement code, so an anchor naming a status that does not exist fails here — the defect
class that silently dropped statuses with ``skipping status registration`` warnings on every
pipeline run.
"""

import logging
from importlib.metadata import packages_distributions

import pytest
from goga.history.statuses import StatusScale
from goga.history.statuses.assembly import _BUILTIN_AXIS, _placement_index, assemble_status_scale
from goga.history.statuses.registry import StatusRegistry
from goga_tool_pybuggy.statuses import (
    register_automate_statuses,
    register_fix_statuses,
    register_patch_statuses,
    register_web_patch_statuses,
)

# The full assembled scale in normative order — observed from the platform's own placement
# logic over the real built-in axis: nine built-ins plus the sixteen pybuggy statuses.
_EXPECTED_SCALE: list[str] = [
    "empty",
    "pybuggy.fix.collected",
    "pybuggy.api.patch.intended",
    "pybuggy.web.patch.planned",
    "pybuggy.web.patch.applied",
    "pybuggy.web.patch.accepted",
    "pybuggy.api.patch.analyzed",
    "pybuggy.api.patch.applied",
    "pybuggy.api.patch.designed",
    "pybuggy.api.patch.planned",
    "pybuggy.api.patch.done",
    "pybuggy.fix.analyzed",
    "pybuggy.fix.planned",
    "pybuggy.fix.executed",
    "pybuggy.fix.reviewed",
    "todo",
    "defined",
    "discovered",
    "backlog",
    "pybuggy.automate.requirements-created",
    "pybuggy.automate.testcases-designed",
    "prototyped",
    "designed",
    "planned",
    "done",
]

_ALL_PYBUGGY_STATUSES: list[str] = [name for name in _EXPECTED_SCALE if name.startswith("pybuggy.")]

# The public assembly enumerates installed tool packages — the source distribution alone,
# without an install, hides pybuggy from the platform for environmental (not code) reasons.
_PYBUGGY_INSTALLED = "goga_tool_pybuggy" in packages_distributions()


def _assembled_scale() -> StatusScale:
    """Assemble the scale exactly as the platform does — the four lines in subscription order.

    The placement loop of the platform assembly: an unresolvable anchor of any entry raises
    here instead of logging a skip.
    """
    registry = StatusRegistry(builtin_stages=list(_BUILTIN_AXIS), tool_prefix="pybuggy")

    register_automate_statuses(registry)

    register_fix_statuses(registry)

    register_patch_statuses(registry)

    register_web_patch_statuses(registry)

    stages = list(_BUILTIN_AXIS)

    for entry in registry.stages[len(_BUILTIN_AXIS) :]:
        index = _placement_index(stages, entry)

        stages.insert(index, entry)

    return StatusScale(stages=stages)


class TestScaleAssembly:
    """Placement, uniqueness, and maximal-present outcomes of the assembled scale."""

    def test_four_lines_place_completely_in_normative_order(self):
        """Every pybuggy registration resolves against the real built-in axis with zero skips."""
        scale = _assembled_scale()

        assert [stage.name for stage in scale.stages] == _EXPECTED_SCALE

    def test_assembled_scale_filepath_uniqueness(self):
        """The 25 scale entries carry 25 distinct artifact paths — one status per artifact."""
        scale = _assembled_scale()

        filepaths = [stage.filepath for stage in scale.stages]

        assert len(filepaths) == 25

        assert len(set(filepaths)) == 25

    def test_maximal_present_outcomes(self):
        """The maximal-present outcomes over the assembled scale match the acceptance table."""
        scale = _assembled_scale()

        assert scale.maximal_present(["fix-analysis.md"]) == ["pybuggy.fix.analyzed"]

        assert scale.maximal_present(["completed/plan.md"]) == ["done"]

        assert scale.maximal_present(["plan.md"]) == ["planned"]

        assert scale.maximal_present(["requirements.md"]) == ["pybuggy.automate.requirements-created"]

        assert scale.maximal_present(["patch-accept.md"]) == ["pybuggy.web.patch.accepted"]

        assert scale.maximal_present(
            ["fix-collect.md", "fix-analysis.md", "fix-plan.md", "fix-execute.md", "fix-review.md"]
        ) == ["pybuggy.fix.reviewed"]

        assert scale.maximal_present([]) == ["empty"]

    @pytest.mark.skipif(not _PYBUGGY_INSTALLED, reason="pybuggy is not an installed distribution in this environment")
    def test_public_assembly_registers_all_pybuggy_statuses_without_warnings(self, caplog):
        """The public platform assembly accepts all sixteen pybuggy statuses and logs no skips."""
        caplog.set_level(logging.WARNING)

        scale = assemble_status_scale()

        names = [stage.name for stage in scale.stages]

        assert all(qualified in names for qualified in _ALL_PYBUGGY_STATUSES)

        assert [name for name in names if name.startswith("pybuggy.")] == _ALL_PYBUGGY_STATUSES

        skipped = [record for record in caplog.records if record.getMessage() == "skipping status registration"]
        guarded = [record for record in caplog.records if record.getMessage() == "status artifact already tracked"]

        assert not skipped

        assert not guarded
