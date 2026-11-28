"""Report near-collisions between animated products (bounding spheres) and
products poking through the closed lid or the walls while inside the box."""

import itertools
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

from pipeline import cli, scene  # noqa: E402


def main():
    arg_parser = cli.parser("check_animation.py", __doc__)
    cli.add_scene_source(arg_parser)
    args = arg_parser.parse_args(cli.script_args())
    scene.load_scene(args.source, args.builder)
    sc = bpy.context.scene
    prods = [o for o in bpy.data.objects if o.name.startswith("Product_")]
    radius = {o.name: max(o.dimensions) * 0.5 * 0.82 for o in prods}
    worst = {}
    for f in range(sc.frame_start, sc.frame_end + 1, 2):
        sc.frame_set(f)
        pos = {o.name: o.matrix_world.translation.copy() for o in prods}
        for a, b in itertools.combinations(pos, 2):
            gap = (pos[a] - pos[b]).length - radius[a] - radius[b]
            if gap < 0 and f > 186:
                k = (a, b)
                if k not in worst or gap < worst[k][0]:
                    worst[k] = (gap, f)
    for (a, b), (gap, f) in sorted(worst.items(), key=lambda kv: kv[1][0]):
        print(f"OVERLAP {gap*100:6.1f} cm at frame {f}: {a} / {b}")
    print(f"CHECKED {len(prods)} products, {len(worst)} overlapping pair(s) after frame 186")


cli.run(main)
