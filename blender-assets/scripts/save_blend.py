"""Build a scene (or open one) and save it as models/<name>.blend."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline import blend_io, cli, scene  # noqa: E402
from pipeline.paths import MODELS, output_path  # noqa: E402


def main():
    arg_parser = cli.parser("save_blend.py", __doc__)
    cli.add_scene_source(arg_parser)
    arg_parser.add_argument("--name", required=True, help="output file name, no folders")
    arg_parser.add_argument("--overwrite", action="store_true")
    args = arg_parser.parse_args(cli.script_args())

    output_path(MODELS, args.name, ".blend", args.overwrite)  # fail before building
    scene.load_scene(args.source, args.builder)
    blend_io.save_blend(args.name, args.overwrite)


cli.run(main)
