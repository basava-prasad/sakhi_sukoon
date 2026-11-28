"""Export the WEB collection of a .blend (with camera rig and animation) to models/<name>.glb."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline import cli, glb, scene  # noqa: E402


def main():
    arg_parser = cli.parser("export_web_glb.py", __doc__)
    cli.add_scene_source(arg_parser)
    arg_parser.add_argument("--name", help="output file name (default: source or builder name)")
    arg_parser.add_argument("--collection", default="WEB")
    arg_parser.add_argument("--overwrite", action="store_true")
    args = arg_parser.parse_args(cli.script_args())

    default_name = scene.load_scene(args.source, args.builder)
    glb.export_web_glb(args.name or default_name, args.collection, overwrite=args.overwrite)


cli.run(main)
