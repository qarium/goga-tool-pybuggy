"""info command handler - display endpoint details in JSON format."""

from pathlib import Path
from typing import Optional

import click

from ...config import load_config
from ...output import render_info
from ...spec import extract_endpoints, load_spec


def run_info(endpoint_ids: Optional[list[str]] = None, spec_name: Optional[str] = None) -> None:
    """Display endpoint information in JSON format.

    Prints a JSON object for a single match, an array for multiple matches.

    Args:
        endpoint_ids: Endpoint-id filter; ``None`` or empty — every endpoint of the selected specs.
        spec_name: Spec to search; ``None`` — all specs.

    Raises:
        click.ClickException: An unknown spec, an invalid spec, or an endpoint id found in no selected spec.
    """
    config = load_config()

    if spec_name is not None:
        if spec_name not in config.specs:
            raise click.ClickException(f"spec not found: {spec_name}")
        specs = {spec_name: config.specs[spec_name]}
    else:
        specs = config.specs

    endpoint_filter: set[str] | None = set(endpoint_ids) if endpoint_ids else None

    matches = []
    for _name, entry in specs.items():
        spec_path = Path.cwd() / entry.location
        spec = load_spec(spec_path)
        # `paths:` with no value parses to None; a non-mapping document is equally invalid.
        if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
            raise click.ClickException(f"invalid spec file (missing 'paths'): {entry.location}")
        try:
            endpoints = extract_endpoints(spec)
        except ValueError as error:
            raise click.ClickException(f"invalid spec file ({error}): {entry.location}") from error
        if endpoint_filter is not None:
            matches.extend(e for e in endpoints if e.id in endpoint_filter)
        else:
            matches.extend(endpoints)

    if endpoint_filter is not None:
        missing = sorted(endpoint_filter - {e.id for e in matches})
        if missing:
            raise click.ClickException(f"endpoint not found: {', '.join(missing)}")

    print(render_info(matches))


@click.command("info")
@click.option("--spec", "spec_name", default=None, help="Spec name to search")
@click.argument("endpoint-ids", nargs=-1, default=None)
def info_cmd(spec_name: Optional[str], endpoint_ids: tuple[str, ...]) -> None:
    """Display endpoint information in JSON format."""
    run_info(list(endpoint_ids) if endpoint_ids else None, spec_name)
