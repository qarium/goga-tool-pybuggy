"""pull command handler - clone specs from git repositories."""

import shutil
import tempfile
import urllib.parse
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

import click
from git import GitCommandError, Repo

from ...config import load_config


def _validate_no_path_traversal(path_str: str, path_type: str) -> None:
    """Reject a path carrying ``..`` or starting with ``/``."""
    if ".." in path_str or path_str.startswith("/"):
        raise click.ClickException(f"invalid {path_type} (must be relative path without '..'): {path_str}")


def _validate_git_url(url: str) -> None:
    """Reject a git URL with a disallowed scheme or embedded credentials."""
    parsed = urllib.parse.urlparse(url)
    allowed_schemes = {"https", "http", "git", "ssh", "git@github.com"}
    if parsed.scheme and parsed.scheme not in allowed_schemes:
        raise click.ClickException(
            f"disallowed git URL scheme: {parsed.scheme} (allowed: {', '.join(sorted(allowed_schemes))})"
        )
    # ssh URLs legitimately carry ``user@host``; for the other schemes "@" means embedded credentials
    if "@" in parsed.netloc and parsed.scheme not in ("ssh", ""):
        raise click.ClickException(f"git URL must not contain embedded credentials: {url}")


@contextmanager
def clone_repo(url: str, ref: Optional[str] = None):
    """Shallow-clone into a temporary directory, cleaned up on exit; yields the directory path.

    Args:
        ref: Branch or tag to clone; ``None`` — the remote default branch.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        click.echo(f"Cloning {url} to {tmp_dir}")
        # branch=None makes GitPython omit --branch, preserving the default-branch behavior.
        Repo.clone_from(url, tmp_dir, depth=1, branch=ref)
        yield tmp_dir


def _validate_and_prepare_destination(entry) -> tuple:
    """Validate the entry's paths and URL; returns ``(url, destination)`` with ``destination`` inside the cwd."""
    _validate_no_path_traversal(entry.git.location, "git.location")
    _validate_no_path_traversal(entry.location, "location")
    _validate_git_url(entry.git.url)

    destination = Path.cwd() / entry.location
    resolved_dest = destination.resolve()
    cwd_resolved = Path.cwd().resolve()
    if not str(resolved_dest).startswith(str(cwd_resolved)):
        raise click.ClickException(f"destination path escapes working directory: {entry.location}")
    return entry.git.url, destination


def _resolve_refs(ref: Optional[str | tuple]) -> tuple:
    """Normalize a ref override into ``(global_ref, per_spec)``.

    ``ref`` is ``None``, a global ref string, or the ``multiple=True`` tuple of ``SmartParam`` results —
    each a global ref string or a ``(spec_name, ref)`` pair.
    """
    if ref is None or isinstance(ref, str):
        return ref, {}

    global_ref = None
    per_spec: dict = {}
    for item in ref:
        if item is None:
            continue

        if isinstance(item, tuple):
            spec_name, spec_ref = item
            per_spec[spec_name] = spec_ref
        else:
            global_ref = item

    return global_ref, per_spec


def _effective_ref(name: str, git_ref: Optional[str], global_ref: Optional[str], per_spec: dict) -> Optional[str]:
    """The effective ref for one spec — per-spec override, then global, then the config ``git.ref``."""
    if name in per_spec:
        return per_spec[name]

    if global_ref is not None:
        return global_ref

    return git_ref


def _validate_per_spec_refs(per_spec: dict, config_specs: dict) -> None:
    """Reject a per-spec ref naming a spec absent from the configuration."""
    unknown = [name for name in per_spec if name not in config_specs]

    if unknown:
        raise click.ClickException(f"unknown spec in --ref: {', '.join(sorted(unknown))}")


def run_pull(spec_name: Optional[str], ref: Optional[str | tuple] = None) -> None:
    """Clone specs from git repositories to local locations — idempotent, existing files are overwritten.

    Args:
        spec_name: Spec to pull; ``None`` — all specs.
        ref: Git ref override — a global ref string, or the ``SmartParam`` tuple mixing global ref strings
            and ``(spec_name, ref)`` pairs (per-spec wins over global); ``None`` — the config ``git.ref``,
            else the remote default branch.

    Raises:
        click.ClickException: An unknown spec, a per-spec ref naming an unknown spec, or a failed clone or copy.
    """
    config = load_config()

    if spec_name is not None:
        if spec_name not in config.specs:
            raise click.ClickException(f"spec not found: {spec_name}")
        specs = {spec_name: config.specs[spec_name]}
    else:
        specs = config.specs

    global_ref, per_spec = _resolve_refs(ref)

    _validate_per_spec_refs(per_spec, config.specs)

    for name, entry in specs.items():
        if entry.git is None:
            continue

        git_url, destination = _validate_and_prepare_destination(entry)

        effective_ref = _effective_ref(name, entry.git.ref, global_ref, per_spec)

        try:
            with clone_repo(git_url, effective_ref) as repo_root:
                source = Path(repo_root) / entry.git.location
                if not source.exists():
                    raise click.ClickException(f"spec path not found in repo: {entry.git.location}")

                destination.parent.mkdir(parents=True, exist_ok=True)

                if source.is_dir():
                    shutil.copytree(source, destination, dirs_exist_ok=True)
                else:
                    shutil.copy2(source, destination)

                click.echo(f"Pulled {name} to {destination}")

        except GitCommandError as exc:
            raise click.ClickException(f"git clone failed: {exc}") from exc
        except OSError as exc:
            raise click.ClickException(f"file operation failed: {exc}") from exc


class SmartParam(click.ParamType):
    """Parses a ``--ref`` value: a global ref, or ``NAME:REF`` overriding the ref of a single spec."""

    name = "smart-ref"

    def convert(self, value, _param, _ctx):
        """Parse one --ref value into None, a global ref, or a per-spec (name, ref) pair."""
        if value is None or value == "":
            return None

        if ":" not in value:
            return value

        key, val = value.split(":", 1)

        return key, val


@click.command("pull")
@click.option("--spec", "spec_name", default=None, help="Spec name to pull")
@click.option(
    "--ref",
    "ref",
    type=SmartParam(),
    multiple=True,
    default=(),
    envvar="PYBUGGY_REF",
    show_envvar=True,
    help="Git ref (branch/tag); 'NAME:REF' overrides the ref for a single spec",
)
def pull_cmd(spec_name: Optional[str], ref: tuple = ()) -> None:
    """Clone specs from git repositories."""
    run_pull(spec_name, ref)
