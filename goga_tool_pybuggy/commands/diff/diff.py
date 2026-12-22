"""Handler and Click wrapper for the endpoint diff command."""

import json
from pathlib import Path
from typing import Optional

import click
from deepdiff import DeepDiff

from ...config import Config, SpecEntry, load_config
from ...output import render_diff
from ...spec import Endpoint, extract_endpoints, load_spec
from .artifacts import orphan_artifact_dirs, sanitize_id
from .contract import artifact_contract, spec_contract


def _collect_specs(
    specs: dict[str, SpecEntry], endpoint_filter: Optional[set[str]], cwd: Path
) -> tuple[list[tuple[str, list[Endpoint], list[Endpoint]]], set[str]]:
    """Parse, extract and filter the selected specs without printing anything.

    Collects ``(name, endpoints, kept)`` triples plus the matched ids. A spec with no operations is not skipped
    (unlike generate): its artifact dirs are still reported as removed.
    """
    collected: list[tuple[str, list[Endpoint], list[Endpoint]]] = []
    matched_ids: set[str] = set()
    for name, entry in specs.items():
        spec = load_spec(cwd / entry.location)

        # The key alone is not enough: a null `paths:` or non-mapping document would crash extract_endpoints.
        if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
            raise click.ClickException(f"invalid spec file (missing 'paths'): {entry.location}")

        try:
            endpoints = extract_endpoints(spec)
        except ValueError as error:
            # ValueError marks an invalid spec file — not a traceback; pydantic ValidationError is a subclass.
            raise click.ClickException(f"invalid spec file ({error}): {entry.location}") from error
        kept = [e for e in endpoints if endpoint_filter is None or e.id in endpoint_filter]
        matched_ids |= {e.id for e in kept}
        collected.append((name, endpoints, kept))
    return collected, matched_ids


def _print_comparison(unit: str, generated_side: dict, spec_side: dict) -> None:
    """Print the JSON diff document of one compared unit — generated side first, the spec as the current truth."""
    diff = DeepDiff(generated_side, spec_side)
    print(render_diff(unit, json.loads(diff.to_json())))


def run_diff(spec_name: Optional[str], endpoint_ids: Optional[list[str]] = None) -> None:
    """Report per-endpoint drift between the current spec and the generated artifacts.

    Read-only; unknown ids raise before any output, and the endpoint-id filter narrows only the spec side.

    Args:
        spec_name: Compare only this spec; ``None`` — all specs.
        endpoint_ids: Raw endpoint ids to compare; ``None`` or empty — every endpoint of the selected specs.

    Raises:
        click.ClickException: An unknown spec, an invalid spec, an unknown endpoint id, or an unreadable
            or corrupt artifact file.
    """
    config: Config = load_config()

    if spec_name is not None and spec_name not in config.specs:
        raise click.ClickException(f"spec not found: {spec_name}")

    specs: dict[str, SpecEntry] = config.specs if spec_name is None else {spec_name: config.specs[spec_name]}

    endpoint_filter: Optional[set[str]] = set(endpoint_ids) if endpoint_ids else None

    cwd = Path.cwd()

    collected, matched_ids = _collect_specs(specs, endpoint_filter, cwd)

    if endpoint_filter is not None:
        missing = sorted(endpoint_filter - matched_ids)
        if missing:
            raise click.ClickException(f"endpoint not found: {', '.join(missing)}")

    for name, endpoints, kept in collected:
        api_spec_dir = cwd / "api" / sanitize_id(name)
        for endpoint in kept:
            spec_side = spec_contract(endpoint)
            endpoint_dir = api_spec_dir / sanitize_id(endpoint.id)
            generated_side = artifact_contract(endpoint_dir) if endpoint_dir.is_dir() else {}
            _print_comparison(endpoint.id, generated_side, spec_side)
        for orphan in orphan_artifact_dirs(api_spec_dir, endpoints):
            _print_comparison(orphan.name, artifact_contract(orphan), {})


@click.command("diff", help="Report drift between the specs and the generated artifacts")
@click.option("-s", "--spec", "spec_name", default=None, help="Spec name to diff")
@click.argument("endpoint-ids", nargs=-1, default=None)
def diff_cmd(spec_name: Optional[str], endpoint_ids: tuple[str, ...]) -> None:
    """Report drift between the specs and the generated artifacts."""
    run_diff(spec_name, list(endpoint_ids) if endpoint_ids else None)
