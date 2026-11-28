"""Check the files produced by verify-pipeline.ps1 by reading them back."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from builders import pipeline_fixture as fixture  # noqa: E402
from pipeline import cli, glb, scene  # noqa: E402
from pipeline.paths import MODELS, RENDERS, PipelineError, input_blend  # noqa: E402


def check(condition, message):
    if not condition:
        raise PipelineError(f"Verification failed: {message}")
    print(f"CHECK OK: {message}")


def size_of(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return [max(c[i] for c in corners) - min(c[i] for c in corners) for i in range(3)]


def check_dimensions(obj, label):
    expected = (2 * fixture.RADIUS, 2 * fixture.RADIUS, fixture.HEIGHT)
    actual = size_of(obj)
    check(
        all(abs(a - e) < 0.02 for a, e in zip(actual, expected)),
        f"{label} dimensions {[round(a, 3) for a in actual]} match {list(expected)}",
    )


def check_blend(name):
    scene.open_blend(input_blend(name))
    obj = bpy.data.objects.get(fixture.OBJECT_NAME)
    check(obj is not None, ".blend reopens and contains the fixture object")
    check_dimensions(obj, ".blend")
    check(fixture.MATERIAL_NAME in bpy.data.materials, ".blend keeps the material")
    check(
        not any(o.type in {"CAMERA", "LIGHT"} for o in bpy.data.objects),
        "preview rendering left no temporary camera or light in the .blend",
    )


def check_render(path, width, height):
    check(path.is_file(), f"{path.name} exists")
    image = bpy.data.images.load(str(path))
    check(tuple(image.size) == (width, height), f"{path.name} is {width}x{height}")
    pixels = image.pixels[:]
    offset = ((height // 2) * width + width // 2) * 4
    red, green, _, alpha = pixels[offset : offset + 4]
    check(
        alpha > 0.9 and red > green + 0.15,
        f"{path.name} shows the fixture material at the centre (r={red:.2f}, g={green:.2f})",
    )
    check(
        max(abs(pixels[i] - pixels[offset + i]) for i in range(3)) > 0.05,
        f"{path.name} background differs from the subject",
    )
    bpy.data.images.remove(image)


def check_glb(name):
    path = MODELS / f"{name}.glb"
    document = glb.read_glb_json(path)
    check(len(document.get("meshes", [])) == 1, "GLB header is valid and holds one mesh")
    check(not document.get("cameras"), "GLB contains no cameras")
    color = document["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"]
    check(
        all(abs(a - e) < 0.001 for a, e in zip(color, fixture.BASE_COLOR)),
        "GLB material keeps the base colour",
    )

    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    check("FINISHED" in result and len(meshes) == 1, "GLB re-imports into an empty scene")
    bpy.context.view_layer.update()
    check_dimensions(meshes[0], "re-imported GLB")
    check(
        len(meshes[0].data.vertices) > 2 * fixture.CYLINDER_SIDES * 2,
        f"bevel modifier was applied ({len(meshes[0].data.vertices)} vertices)",
    )


def main():
    arg_parser = cli.parser("verify_outputs.py", __doc__)
    arg_parser.add_argument("--name", default="pipeline_verify")
    arg_parser.add_argument("--views", nargs="+", default=["iso", "front", "side", "top"])
    arg_parser.add_argument("--width", type=int, default=600)
    arg_parser.add_argument("--height", type=int, default=600)
    arg_parser.add_argument(
        "--raise-test-exception",
        action="store_true",
        help="raise on purpose to test that failures reach PowerShell",
    )
    args = arg_parser.parse_args(cli.script_args())

    if args.raise_test_exception:
        raise RuntimeError("intentional test exception")

    check_blend(args.name)
    for view in args.views:
        check_render(RENDERS / f"{args.name}_{view}.png", args.width, args.height)
    check_glb(args.name)
    print("ALL OUTPUT CHECKS PASSED")


cli.run(main)
