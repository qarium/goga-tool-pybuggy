"""Artifact-tree routines for the endpoint diff command."""

import re
from pathlib import Path

from ...spec import Endpoint

# Mirrors generate._safe_identifier so segments match the generated tree; kept local to avoid a cross-cell import.
_NON_IDENT_RE = re.compile(r"\W")


def _is_tooling_dir(name: str) -> bool:
    """Whether a directory name is tooling output — ``__pycache__`` or hidden — not an artifact segment."""
    return name == "__pycache__" or name.startswith(".")


def sanitize_id(endpoint_id: str) -> str:
    """Derive the artifact-directory segment of a raw endpoint id — not injective: two ids may share one segment."""
    segment = _NON_IDENT_RE.sub("_", endpoint_id)
    return f"_{segment}" if segment[:1].isdigit() else segment


def orphan_artifact_dirs(api_spec_dir: Path, endpoints: list[Endpoint]) -> list[Path]:
    """Discover the artifact directories of a spec's api tree matching no endpoint; sorted by segment.

    Args:
        api_spec_dir: The spec's artifact tree directory (``api/<spec>``); may be absent.
        endpoints: Every endpoint of the spec — the unfiltered list.
    """
    if not api_spec_dir.is_dir():
        return []

    expected = {sanitize_id(endpoint.id) for endpoint in endpoints}
    return sorted(
        (d for d in api_spec_dir.iterdir() if d.is_dir() and not _is_tooling_dir(d.name) and d.name not in expected),
        key=lambda d: d.name,
    )
