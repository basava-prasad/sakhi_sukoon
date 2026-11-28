"""Render PNG previews into renders/.

Temporary cameras and lights exist only in memory: nothing here saves the .blend.
"""

import math

import bpy
from mathutils import Euler, Vector

from .paths import RENDERS, PipelineError, output_path

VIEWS = ("auto", "camera", "front", "side", "top", "iso")
ENGINES = {"eevee": "BLENDER_EEVEE", "cycles": "CYCLES"}

_GEOMETRY = {"MESH", "CURVE", "SURFACE", "META", "FONT"}
_MARGIN = 1.15
# view: (direction from the subject to the camera, camera rotation in degrees)
_ORTHO_VIEWS = {
    "front": ((0, -1, 0), (90, 0, 0)),
    "side": ((1, 0, 0), (90, 0, 90)),
    "top": ((0, 0, 1), (0, 0, 0)),
}


def _bounds_corners(scene):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    corners = []
    for obj in scene.objects:
        if obj.type in _GEOMETRY and not obj.hide_render:
            evaluated = obj.evaluated_get(depsgraph)
            corners += [evaluated.matrix_world @ Vector(c) for c in evaluated.bound_box]
    if not corners:
        raise PipelineError("Scene has no renderable geometry to frame")
    return corners


def _temporary_camera(scene, view, width, height):
    corners = _bounds_corners(scene)
    low = Vector([min(c[i] for c in corners) for i in range(3)])
    high = Vector([max(c[i] for c in corners) for i in range(3)])
    center = (low + high) / 2
    radius = max((high - low).length / 2, 1e-4)

    data = bpy.data.cameras.new(f"TEMP_{view}")
    camera = bpy.data.objects.new(f"TEMP_{view}", data)
    scene.collection.objects.link(camera)

    if view in _ORTHO_VIEWS:
        direction, degrees = _ORTHO_VIEWS[view]
        direction = Vector(direction)
        rotation = Euler([math.radians(d) for d in degrees])
        axes = rotation.to_matrix()
        spans = []
        for axis in (axes.col[0], axes.col[1]):  # camera right, camera up
            projected = [(c - center).dot(axis) for c in corners]
            spans.append(max(projected) - min(projected))
        # ortho_scale applies to the longer side of the image.
        longest = max(width, height)
        data.type = "ORTHO"
        data.ortho_scale = max(spans[0] * longest / width, spans[1] * longest / height) * _MARGIN
        distance = radius * 4
    else:
        direction = Vector((1.0, -1.0, 0.75)).normalized()
        rotation = (-direction).to_track_quat("-Z", "Y").to_euler()
        data.lens = 70
        narrow = 2 * math.atan(math.tan(data.angle / 2) * min(width, height) / max(width, height))
        distance = radius / math.sin(narrow / 2) * 1.05

    camera.location = center + direction * distance
    camera.rotation_euler = rotation
    data.clip_start = radius * 0.01
    data.clip_end = distance + radius * 4
    return camera


def _preview_lights_if_unlit(scene):
    """Return [(light, offset from the camera direction)], empty if the scene is lit."""
    if any(o.type == "LIGHT" and not o.hide_render for o in scene.objects):
        return []
    print("NOTE: scene has no lights; adding temporary preview sun lights")
    lights = []
    # Offsets are camera-relative: key from upper left, fill from the right.
    for name, energy, degrees in (("TEMP_key", 2.0, (-35, -35, 0)), ("TEMP_fill", 0.8, (-10, 50, 0))):
        data = bpy.data.lights.new(name, "SUN")
        data.energy = energy
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        lights.append((light, Euler([math.radians(d) for d in degrees])))
    return lights


def _preview_world_if_missing(scene):
    """Give a scene without a world a temporary neutral grey backdrop."""
    if scene.world is not None:
        return None
    print("NOTE: scene has no world; using a temporary grey backdrop")
    world = bpy.data.worlds.new("TEMP_world")
    if world.node_tree is None:
        world.use_nodes = True
    background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1.0)
    background.inputs["Strength"].default_value = 1.0
    scene.world = world
    return world


def render_previews(name, views=("auto",), width=1200, height=1200,
                    engine=None, samples=None, overwrite=False):
    """Render one PNG per view. With several views, files are <name>_<view>.png."""
    scene = bpy.context.scene
    if width < 1 or height < 1:
        raise PipelineError("Width and height must be positive")
    views = list(dict.fromkeys(views))
    if "camera" in views and scene.camera is None:
        raise PipelineError("--view camera requested but the scene has no active camera")

    # Check every output before rendering any of them.
    outputs = [
        (view, output_path(RENDERS, name if len(views) == 1 else f"{name}_{view}", ".png", overwrite))
        for view in views
    ]

    lights = _preview_lights_if_unlit(scene)
    world = _preview_world_if_missing(scene)

    render = scene.render
    if engine:
        render.engine = ENGINES[engine]
    if samples:
        if render.engine == "CYCLES":
            scene.cycles.samples = samples
        else:
            scene.eevee.taa_render_samples = samples
    render.resolution_x = width
    render.resolution_y = height
    render.resolution_percentage = 100
    if hasattr(render.image_settings, "media_type"):
        render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"

    original_camera = scene.camera
    written = []
    for view, path in outputs:
        resolved = view
        if view == "auto":
            resolved = "camera" if original_camera else "iso"
        temporary = None
        if resolved != "camera":
            temporary = _temporary_camera(scene, resolved, width, height)
        scene.camera = temporary or original_camera
        if lights:
            bpy.context.view_layer.update()
            facing = scene.camera.matrix_world.to_quaternion()
            for light, offset in lights:
                light.rotation_euler = (facing @ offset.to_quaternion()).to_euler()

        render.filepath = str(path)
        before = path.stat().st_mtime_ns if path.exists() else None
        result = bpy.ops.render.render(write_still=True)
        if "FINISHED" not in result or not path.is_file() or path.stat().st_mtime_ns == before:
            raise PipelineError(f"Render did not produce {path}")

        scene.camera = original_camera
        if temporary:
            bpy.data.objects.remove(temporary)
        print(f"SAVED RENDER ({resolved}): {path}")
        written.append(path)

    for light, _ in lights:
        bpy.data.objects.remove(light)
    if world:
        bpy.data.worlds.remove(world)
    return written
