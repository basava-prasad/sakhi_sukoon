"""Render PNG previews of a .blend (or builder scene) into renders/."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline import cli, render, scene  # noqa: E402


def main():
    arg_parser = cli.parser("render_preview.py", __doc__)
    cli.add_scene_source(arg_parser)
    arg_parser.add_argument("--name", help="output file name (default: source or builder name)")
    arg_parser.add_argument("--view", nargs="+", choices=render.VIEWS, default=["auto"])
    arg_parser.add_argument("--width", type=int, default=1200)
    arg_parser.add_argument("--height", type=int, default=1200)
    arg_parser.add_argument("--engine", choices=sorted(render.ENGINES), help="default: as saved in the scene")
    arg_parser.add_argument("--samples", type=int)
    arg_parser.add_argument("--overwrite", action="store_true")
    args = arg_parser.parse_args(cli.script_args())

    default_name = scene.load_scene(args.source, args.builder)
    render.render_previews(
        args.name or default_name,
        views=args.view,
        width=args.width,
        height=args.height,
        engine=args.engine,
        samples=args.samples,
        overwrite=args.overwrite,
    )


cli.run(main)
