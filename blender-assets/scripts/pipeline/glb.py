"""Export and inspect GLB (binary glTF 2.0) files in models/."""

import json
import struct

import bpy

from .paths import MODELS, PipelineError, output_path


def read_glb_json(path):
    """Validate the GLB container and return its JSON chunk."""
    data = path.read_bytes()
    if len(data) < 20:
        raise PipelineError(f"{path.name} is too small to be a GLB")
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise PipelineError(f"{path.name} has an invalid GLB header")
    chunk_length, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON":
        raise PipelineError(f"{path.name} does not start with a JSON chunk")
    return json.loads(data[20 : 20 + chunk_length])


def export_glb(name, apply_modifiers=True, overwrite=False):
    """Export renderable objects of the current scene to models/<name>.glb.

    Cameras and lights are left out. glTF is Y-up and measured in metres.
    """
    path = output_path(MODELS, name, ".glb", overwrite)
    before = path.stat().st_mtime_ns if path.exists() else None
    result = bpy.ops.export_scene.gltf(
        filepath=str(path),
        check_existing=False,
        export_format="GLB",
        export_apply=apply_modifiers,
        export_cameras=False,
        export_lights=False,
        export_yup=True,
        use_renderable=True,
    )
    if "FINISHED" not in result or not path.is_file() or path.stat().st_mtime_ns == before:
        raise PipelineError(f"Blender did not export {path}")

    document = read_glb_json(path)
    if not document.get("meshes"):
        raise PipelineError(f"{path.name} was written but contains no meshes")
    print(
        f"SAVED GLB: {path} ({path.stat().st_size} bytes, "
        f"{len(document['meshes'])} mesh(es), {len(document.get('materials', []))} material(s))"
    )
    return path


def export_web_glb(name, collection="WEB", overwrite=False):
    """Export one collection for the website: meshes, empties and the camera,
    with every object's animation merged into a single sampled clip.

    Modifiers are applied (meshes with shape keys keep their morph targets).
    Textures are written as WebP to keep the download small.
    """
    if collection not in bpy.data.collections:
        raise PipelineError(f"Collection {collection!r} not found")
    path = output_path(MODELS, name, ".glb", overwrite)
    before = path.stat().st_mtime_ns if path.exists() else None

    layer = bpy.context.view_layer.layer_collection.children[collection]
    bpy.context.view_layer.active_layer_collection = layer
    scene = bpy.context.scene
    result = bpy.ops.export_scene.gltf(
        filepath=str(path),
        check_existing=False,
        export_format="GLB",
        use_active_collection=True,
        use_active_collection_with_nested=True,
        use_renderable=False,
        export_apply=True,
        export_cameras=True,
        export_lights=False,
        export_yup=True,
        export_animations=True,
        export_animation_mode="ACTIVE_ACTIONS",
        export_force_sampling=True,
        export_frame_range=True,
        export_frame_step=1,
        export_morph=True,
        export_morph_normal=True,
        export_image_format="WEBP",
        export_image_quality=88,
    )
    if "FINISHED" not in result or not path.is_file() or path.stat().st_mtime_ns == before:
        raise PipelineError(f"Blender did not export {path}")

    document = read_glb_json(path)
    anims = document.get("animations", [])
    print(
        f"SAVED WEB GLB: {path} ({path.stat().st_size} bytes, {len(document.get('nodes', []))} nodes, "
        f"{len(document.get('meshes', []))} meshes, {len(anims)} animation(s), "
        f"frames {scene.frame_start}-{scene.frame_end})"
    )
    return path
