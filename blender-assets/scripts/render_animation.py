"""Render a frame range through the scene camera, then encode it to MP4.

    & $run render_animation.py --source sakhi_box_cards --start 1 --end 300 [--samples 64]
    & $run render_animation.py --source sakhi_box_cards --encode

Frames go to renders/<source>_frames/####.png. Existing frames are kept, so an
interrupted render resumes where it stopped. --encode writes renders/<source>.mp4
(H.264, 30 fps) from those frames with Blender's own encoder.
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

from pipeline import cli, scene  # noqa: E402
from pipeline.paths import RENDERS, PipelineError, output_path  # noqa: E402


def use_gpu(sc):
    """--factory-startup forgets the compute device; pick the best one again."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            print("CYCLES DEVICE:", kind)
            return
    sc.cycles.device = "CPU"
    print("CYCLES DEVICE: CPU")


def render(args, folder):
    scene.load_scene(args.source)
    sc = bpy.context.scene
    use_gpu(sc)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = args.width, args.height, 100
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    sc.cycles.samples = args.samples
    sc.cycles.adaptive_threshold = 0.02
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.35
    r.use_persistent_data = False   # keeps memory low on a 16 GB laptop
    folder.mkdir(exist_ok=True)
    for f in range(args.start, args.end + 1):
        path = folder / f"{f:04d}.png"
        if path.exists() and not args.overwrite:
            continue
        sc.frame_set(f)
        r.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not path.is_file():
            raise PipelineError(f"Render did not produce {path}")
        print(f"FRAME {f} -> {path}", flush=True)


def encode(args, folder):
    frames = sorted(folder.glob("*.png"))
    if not frames:
        raise PipelineError(f"No frames in {folder}")
    out = output_path(RENDERS, args.source, ".mp4", overwrite=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ed = sc.sequence_editor_create()
    strips = ed.strips if hasattr(ed, "strips") else ed.sequences
    strip = strips.new_image("frames", str(frames[0]), 1, 1)
    for p in frames[1:]:
        strip.elements.append(p.name)
    img = bpy.data.images.load(str(frames[0]))
    r = sc.render
    r.resolution_x, r.resolution_y = img.size
    r.resolution_percentage = 100
    r.fps = 30
    sc.frame_start, sc.frame_end = 1, len(frames)
    sc.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "HIGH"
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.filepath = str(out)
    bpy.ops.render.render(animation=True)
    print(f"SAVED VIDEO: {out} ({len(frames)} frames)")


def main():
    ap = cli.parser("render_animation.py", __doc__)
    ap.add_argument("--source", required=True)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=300)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--overwrite", action="store_true", help="re-render frames that exist")
    ap.add_argument("--encode", action="store_true")
    args = ap.parse_args(cli.script_args())
    folder = RENDERS / f"{args.source}_frames"
    if args.encode:
        encode(args, folder)
    else:
        render(args, folder)


cli.run(main)
