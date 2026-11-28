"""Workspace layout and path guards.

Every file the pipeline writes goes through output_path(), which only allows
models/ and renders/. references/ is read-only by design.
"""

import re
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2]
SCRIPTS = WORKSPACE / "scripts"
BUILDERS = SCRIPTS / "builders"
REFERENCES = WORKSPACE / "references"
MODELS = WORKSPACE / "models"
RENDERS = WORKSPACE / "renders"

_OUTPUT_DIRS = (MODELS, RENDERS)
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


class PipelineError(Exception):
    """An expected, user-facing failure (bad input, refused write, ...)."""


def is_inside(path, directory):
    return Path(path).resolve().is_relative_to(Path(directory).resolve())


def output_path(directory, name, suffix, overwrite=False):
    """Return a safe output file path, e.g. output_path(MODELS, "x", ".blend")."""
    if directory not in _OUTPUT_DIRS:
        raise PipelineError(f"Writing to {directory} is not allowed")
    if name.lower().endswith(suffix):
        name = name[: -len(suffix)]
    if not _NAME.fullmatch(name):
        raise PipelineError(
            f"Invalid output name {name!r}: use a plain file name "
            "(letters, digits, '_', '-', '.'), not a path"
        )

    path = (directory / (name + suffix)).resolve()
    if not is_inside(path, WORKSPACE) or is_inside(path, REFERENCES):
        raise PipelineError(f"Refusing to write outside the output folders: {path}")
    if path.exists() and not overwrite:
        raise PipelineError(f"{path} already exists; pass --overwrite to replace it")

    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def input_blend(value):
    """Resolve a .blend inside the workspace from a name, relative or full path."""
    given = Path(value)
    if given.suffix.lower() != ".blend":
        given = given.with_name(given.name + ".blend")

    candidates = [given] if given.is_absolute() else [MODELS / given, WORKSPACE / given]
    for candidate in candidates:
        if candidate.is_file():
            if not is_inside(candidate, WORKSPACE):
                raise PipelineError(f"Source must be inside {WORKSPACE}: {candidate}")
            return candidate.resolve()

    raise PipelineError(f"Source .blend not found: {value}")
