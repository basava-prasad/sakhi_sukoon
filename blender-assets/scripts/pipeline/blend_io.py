"""Save .blend files into models/."""

import bpy

from .paths import MODELS, PipelineError, output_path


def save_blend(name, overwrite=False):
    """Save the current scene to models/<name>.blend.

    When overwriting, Blender keeps the previous version as <name>.blend1.
    """
    path = output_path(MODELS, name, ".blend", overwrite)
    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False)
    if "FINISHED" not in result or not path.is_file():
        raise PipelineError(f"Blender did not save {path}")
    print(f"SAVED BLEND: {path}")
    return path
