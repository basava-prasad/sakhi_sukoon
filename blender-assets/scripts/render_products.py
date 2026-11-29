"""Render each Product_* object on its own, in its hero pose, framed close up,
to renders/<name>_<product>.png (box, tissue and other products hidden)."""

import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from pipeline import cli, scene  # noqa: E402
from pipeline.paths import RENDERS, PipelineError, output_path  # noqa: E402


def main():
    arg_parser = cli.parser("render_products.py", __doc__)
    cli.add_scene_source(arg_parser)
    arg_parser.add_argument("--frame", type=int, default=300)
    arg_parser.add_argument("--size", type=int, default=720)
    arg_parser.add_argument("--samples", type=int, default=48)
    arg_parser.add_argument("--only", nargs="*", help="product names without the Product_ prefix")
    arg_parser.add_argument("--overwrite", action="store_true")
    args = arg_parser.parse_args(cli.script_args())

    name = scene.load_scene(args.source, args.builder)
    sc = bpy.context.scene
    sc.frame_set(args.frame)
    web = bpy.data.collections.get("WEB")
    if web is None:
        raise PipelineError("Scene has no WEB collection")
    products = sorted((o for o in web.objects if o.name.startswith("Product_")), key=lambda o: o.name)
    if args.only:
        products = [o for o in products if o.name.removeprefix("Product_") in args.only]

    cam_data = bpy.data.cameras.new("ProductCam")
    cam_data.lens = 85
    cam_data.sensor_width = 36
    cam_data.clip_start = 0.005
    cam = bpy.data.objects.new("ProductCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam

    r = sc.render
    r.resolution_x = r.resolution_y = args.size
    r.resolution_percentage = 100
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    sc.eevee.taa_render_samples = args.samples

    for target in products:
        for o in web.objects:
            o.hide_render = o is not target
        bpy.context.view_layer.update()
        corners = [target.matrix_world @ Vector(c) for c in target.bound_box]
        centre = sum(corners, Vector()) / 8
        radius = max((c - centre).length for c in corners)
        fov = 2 * math.atan(18 / cam_data.lens)
        dist = radius / math.sin(fov / 2) * 1.08
        el = math.radians(14)
        cam.location = centre + Vector((0, -math.cos(el), math.sin(el))) * dist
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        path = output_path(RENDERS, f"{name}_{target.name.removeprefix('Product_').lower()}", ".png", args.overwrite)
        r.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not path.is_file():
            raise PipelineError(f"Render did not produce {path}")
        print(f"SAVED PRODUCT RENDER: {path}")


cli.run(main)
