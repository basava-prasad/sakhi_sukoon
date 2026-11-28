"""Load a scene, either from a .blend file or from a builder module."""

import importlib.util
import re

import bpy

from .paths import BUILDERS, PipelineError, input_blend


def open_blend(path):
    # use_scripts=False: never auto-run Python embedded in a .blend file.
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)


def build_scene(name):
    """Start from an empty scene and call build() in scripts/builders/<name>.py."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        raise PipelineError(f"Invalid builder name: {name!r}")
    module_path = BUILDERS / f"{name}.py"
    if not module_path.is_file():
        raise PipelineError(f"Builder not found: {module_path}")

    spec = importlib.util.spec_from_file_location(f"builders.{name}", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "build", None)):
        raise PipelineError(f"{module_path.name} must define build()")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    module.build()


def load_scene(source=None, builder=None):
    if source:
        path = input_blend(source)
        open_blend(path)
        return path.stem
    build_scene(builder)
    return builder
