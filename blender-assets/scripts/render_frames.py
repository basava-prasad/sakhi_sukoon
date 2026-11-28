"""Render chosen animation frames through the scene camera into renders/<name>_f<frame>.png."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

from pipeline import cli, scene  # noqa: E402
from pipeline.paths import RENDERS, PipelineError, output_path  # noqa: E402


def main():
    arg_parser = cli.parser("render_frames.py", __doc__)
    cli.add_scene_source(arg_parser)
    arg_parser.add_argument("--name", help="output prefix (default: source or builder name)")
    arg_parser.add_argument("--frames", type=int, nargs="+", required=True)
    arg_parser.add_argument("--width", type=int, default=1600)
    arg_parser.add_argument("--height", type=int, default=900)
    arg_parser.add_argument("--samples", type=int, default=32)
    arg_parser.add_argument("--overwrite", action="store_true")
    args = arg_parser.parse_args(cli.script_args())

    name = args.name or scene.load_scene(args.source, args.builder)
    if args.name:
        scene.load_scene(args.source, args.builder)
    sc = bpy.context.scene
    if sc.camera is None:
        raise PipelineError("Scene has no camera")
    outputs = [(f, output_path(RENDERS, f"{name}_f{f:03d}", ".png", args.overwrite)) for f in args.frames]
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = args.width, args.height, 100
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    if r.engine == "CYCLES":
        sc.cycles.samples = args.samples
    else:
        sc.eevee.taa_render_samples = args.samples
    for f, path in outputs:
        sc.frame_set(f)
        r.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not path.is_file():
            raise PipelineError(f"Render did not produce {path}")
        print(f"SAVED RENDER (frame {f}): {path}")


cli.run(main)
