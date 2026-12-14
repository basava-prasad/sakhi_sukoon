"""Photoreal look pass for the gift-box scene: materials, studio light, render setup.

Never touches geometry, modifiers, object names, hierarchy, transforms of WEB
objects, the camera path or any keyframe. The single mesh-data addition is a UV
layer on Lid_Ribbon (it had none), needed for its weave.

Headless, from the project root (writes a NEW .blend, the source stays as is):
    & $run enhance_realism.py --source sakhi_box --name sakhi_box_realistic --overwrite
In a live session: import it and call materials(), lighting(), render_setup().
Safe to run repeatedly. Needs textures/realism (prepare_realism_textures.py).
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

TEX = HERE.parent / "textures" / "realism"
TAG = "RL_"  # every node this script adds is prefixed, so a re-run replaces it


def lin(hexstr):
    h = hexstr.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v], 1.0)


def _image(name, data=True):
    img = bpy.data.images.load(str(TEX / f"{name}.png"), check_existing=True)
    img.name = name
    img.colorspace_settings.name = "Non-Color" if data else "sRGB"
    img.reload()
    return img


def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _clean(nt):
    for n in [n for n in nt.nodes if n.name.startswith(TAG)]:
        nt.nodes.remove(n)


def _node(nt, kind, name, loc=(0, 0)):
    n = nt.nodes.new(kind)
    n.name = TAG + name
    n.location = loc
    return n


def _tex(nt, image, name, loc, scale=None):
    """Image node; scale adds a Mapping node (exported as KHR_texture_transform)."""
    t = _node(nt, "ShaderNodeTexImage", name, loc)
    t.image = image
    if scale:
        uv = _node(nt, "ShaderNodeUVMap", name + "_uv", (loc[0] - 400, loc[1]))
        mp = _node(nt, "ShaderNodeMapping", name + "_map", (loc[0] - 200, loc[1]))
        mp.inputs["Scale"].default_value = (*scale, 1)
        nt.links.new(uv.outputs[0], mp.inputs["Vector"])
        nt.links.new(mp.outputs[0], t.inputs["Vector"])
    return t


def _gltf_occlusion(nt, tex):
    """Feed the exporter's 'glTF Material Output' group (no effect in Blender)."""
    g = bpy.data.node_groups.get("glTF Material Output")
    if g is None:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    n = _node(nt, "ShaderNodeGroup", "gltf", (300, -500))
    n.node_tree = g
    if tex:
        nt.links.new(tex.outputs["Color"], n.inputs["Occlusion"])


def tune(name, normal=None, strength=1.0, scale=None, orm=None, orm_scale=None,
         base=None, occlusion=None, **inputs):
    """Edit an existing material in place. Inputs left out keep their value."""
    m = bpy.data.materials[name]
    nt, p = m.node_tree, _bsdf(m)
    _clean(nt)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    if not out.inputs["Surface"].is_linked:
        nt.links.new(p.outputs[0], out.inputs["Surface"])
    if inputs.get("Coat_Weight") == 0.0:
        inputs["Coat_Roughness"] = 0.03   # Blender default: no empty clearcoat in the GLB
    for key, value in inputs.items():
        p.inputs[key.replace("_", " ")].default_value = value
    if normal:
        for link in list(p.inputs["Normal"].links):
            old = link.from_node
            for src in [l.from_node for l in old.inputs["Color"].links] if old.type == "NORMAL_MAP" else []:
                nt.nodes.remove(src)
            nt.nodes.remove(old)
        t = _tex(nt, _image(normal), "normal", (-500, -400), scale)
        nm = _node(nt, "ShaderNodeNormalMap", "nmap", (-200, -400))
        nm.inputs["Strength"].default_value = strength
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    if orm:
        t = _tex(nt, _image(orm), "orm", (-500, -100), orm_scale)
        sep = _node(nt, "ShaderNodeSeparateColor", "sep", (-200, -100))
        nt.links.new(t.outputs["Color"], sep.inputs[0])
        nt.links.new(sep.outputs["Green"], p.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], p.inputs["Metallic"])
    if base:
        node = p.inputs["Base Color"].links[0].from_node
        node.image = _image(base, data=False)
    if occlusion:
        _gltf_occlusion(nt, _tex(nt, _image(occlusion), "ao", (0, -500)))


def _translucent_inside(name):
    """Thin satin passes some light, so the inside of the tube is never black.
    The scrunchie meshes have a hairline opening along their outer seam; the
    geometry is left alone and the opening shows fabric instead of a void.
    Web: glTF doubleSided. Blender: a faint glow on back faces only."""
    m = bpy.data.materials[name]
    m.use_backface_culling = False
    nt, p = m.node_tree, _bsdf(m)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    # The glow sits in a second Principled. With a (here empty) glTF output group
    # present the exporter walks the original tree and reads the first Principled
    # only, so nothing emissive reaches the website. Do not remove the group.
    _gltf_occlusion(nt, None)
    back = _node(nt, "ShaderNodeBsdfPrincipled", "inside", (0, 500))
    color = p.inputs["Base Color"].default_value
    back.inputs["Base Color"].default_value = color
    back.inputs["Roughness"].default_value = 1.0
    back.inputs["Emission Color"].default_value = color
    back.inputs["Emission Strength"].default_value = 0.45
    geo = _node(nt, "ShaderNodeNewGeometry", "facing", (0, 800))
    mix = _node(nt, "ShaderNodeMixShader", "inside_mix", (350, 300))
    nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(back.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def _ribbon_uv():
    me = bpy.data.objects["Lid_Ribbon"].data
    if me.uv_layers:
        return
    uv = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        c = me.vertices[lp.vertex_index].co
        uv.uv[lp.index].vector = (c.x / 0.011 + 0.5, c.z / 0.022 + 0.5)


# Off: effects that read as plastic film over paper and cloth.
PAPER = dict(Sheen_Weight=0.0, Coat_Weight=0.0, Specular_IOR_Level=0.4)


def materials():
    # --- packaging: uncoated art board, one 5 cm grain tile on every panel
    tile = 1 / 0.05
    tune("Box_Front_Print", "paper_n", 1.2, (0.32 * tile, 0.08 * tile), orm="base_front_orm", **PAPER)
    tune("Box_Side_Print", "paper_n", 1.2, (0.24 * tile, 0.08 * tile), orm="base_side_orm", **PAPER)
    tune("Lid_Top_Print", "paper_n", 1.2, (0.32 * tile, 0.24 * tile), orm="lid_top_orm", **PAPER)
    tune("Lid_Inner_Print", "paper_n", 0.6, (0.296 * tile, 0.216 * tile), orm="lid_inner_orm", **PAPER)
    tune("Lid_Band", "paper_n", 1.2, (0.32 * tile, 0.02 * tile), Roughness=0.71, **PAPER)
    tune("Box_Blush", "paper_n", 1.2, (0.32 * tile, 0.24 * tile), Roughness=0.74, **PAPER)
    tune("Box_Interior", "paper_n", 0.9, (0.32 * tile, 0.08 * tile), occlusion="interior_ao",
         Roughness=0.86, **PAPER)

    # --- gift wrap
    tune("Tissue_Paper", "crease_n", 0.55, (1.6, 2.1), Roughness=0.88, Sheen_Weight=0.0,
         Specular_IOR_Level=0.3)
    for n in ("Crinkle_Champagne", "Crinkle_Blush"):
        tune(n, Roughness=0.82, Sheen_Weight=0.0, Specular_IOR_Level=0.3)

    # --- satin, knit, plush
    _ribbon_uv()
    satin = dict(Roughness=0.40, Specular_IOR_Level=0.6, Coat_Weight=0.0, Sheen_Weight=0.25, Sheen_Roughness=0.3)
    tune("Satin_Rose", "satin_n", 1.7, (1, 1), **satin)
    tune("Satin_Taupe", "satin_n", 1.7, (1, 1), **satin)
    tune("Satin_Champagne", "satin_n", 1.7, (1, 1), Sheen_Tint=lin("#f3e0c4"), **satin)
    for n in ("Satin_Rose", "Satin_Taupe", "Satin_Champagne"):
        _translucent_inside(n)
    for n, c in (("Plush_Brown", "plush_brown"), ("Plush_Blue", "plush_blue"), ("Plush_Cream", "plush_cream")):
        tune(n, "plush_n", 1.0, (1.5, 1.5), base=c, Roughness=1.0, Sheen_Weight=0.55, Sheen_Roughness=0.6,
             Specular_IOR_Level=0.15)
    m = bpy.data.materials["Knit_Teal"]
    next(n for n in m.node_tree.nodes if n.type == "NORMAL_MAP").inputs["Strength"].default_value = 1.25
    tune("Knit_Teal", Roughness=0.96, Sheen_Weight=0.35, Sheen_Roughness=0.6, Specular_IOR_Level=0.2)
    tune("Embroidery_Black", Roughness=0.7, Specular_IOR_Level=0.35)

    # --- printed inserts
    tune("GiftCard_Print", "paper_n", 0.6, (2.4, 1.6), Roughness=0.66, Specular_IOR_Level=0.4)
    tune("Card_Stock", Roughness=0.85, Specular_IOR_Level=0.35)
    tune("Pad_Wrapper", "crease_n", 0.30, (1.4, 2.2), Roughness=0.58, Sheen_Weight=0.0, Specular_IOR_Level=0.4)
    tune("Sachet_Print", "crease_n", 0.22, (1.3, 1.3), Roughness=0.42, Coat_Weight=0.0, Specular_IOR_Level=0.5)
    tune("Sticker_Vinyl", Roughness=0.46, Coat_Weight=0.0, Specular_IOR_Level=0.45)

    # --- metal, plastic, balm, baked goods (metallic is either 0 or 1)
    tune("Aluminium", orm="spun_orm", orm_scale=(1, 1))
    tune("Metal_Satin", Metallic=1.0, Roughness=0.38)
    tune("Metal_Bright", Metallic=1.0, Roughness=0.26)
    tune("Plastic_White", Roughness=0.46, Coat_Weight=0.0, Specular_IOR_Level=0.45)
    tune("Plastic_Black", Roughness=0.38, Coat_Weight=0.0)
    tune("Device_Label", Roughness=0.6)
    tune("Wax_Rose", Roughness=0.46, Coat_Weight=0.0, Sheen_Weight=0.0, Specular_IOR_Level=0.45)
    tune("Wax_Gold", Roughness=0.46, Coat_Weight=0.0, Specular_IOR_Level=0.45)
    tune("Chocolate_Chip", Roughness=0.5, Coat_Weight=0.0, Specular_IOR_Level=0.45)
    tune("Cookie_Dough", Roughness=0.92, Specular_IOR_Level=0.25)


def _area(name, loc, aim, size, energy, color, spread=180):
    o = bpy.data.objects[name]
    d = o.data
    d.shape = "RECTANGLE"
    d.size, d.size_y = size
    d.energy = energy
    d.color = lin(color)[:3]
    d.spread = spread * 3.14159265 / 180
    o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def lighting():
    """Re-aims the four existing STAGE lights (names kept, nothing added) and
    turns the floor/world into a seamless sweep in the website's own gradient."""
    _area("Key", (-1.0, -0.62, 1.15), (0, 0, 0.06), (0.95, 0.75), 33, "#fffaf5")
    _area("Fill", (1.35, -0.9, 0.75), (0, 0, 0.1), (1.8, 1.4), 3.2, "#fff8f5")
    _area("Rim", (0.45, 1.25, 0.95), (0, 0, 0.1), (1.5, 0.35), 13, "#fff4ec")
    _area("Top", (0.0, 0.15, 1.7), (0, 0, 0), (1.4, 1.0), 5, "#fffaf7")

    nt = bpy.context.scene.world.node_tree
    _clean(nt)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    amb = next(n for n in nt.nodes if n.type == "BACKGROUND" and not n.name.startswith(TAG))
    amb.inputs["Color"].default_value = lin("#fbf4f0")
    amb.inputs["Strength"].default_value = 0.27
    # Camera rays see radial-gradient(120% 80% at 50% 62%, ...) from BoxReveal.tsx.
    tc = _node(nt, "ShaderNodeTexCoord", "tc", (-1000, 300))
    mp = _node(nt, "ShaderNodeMapping", "map", (-800, 300))
    mp.inputs["Location"].default_value = (-0.5 / 1.2, -0.38 / 0.8, 0)
    mp.inputs["Scale"].default_value = (1 / 1.2, 1 / 0.8, 0)
    ln = _node(nt, "ShaderNodeVectorMath", "len", (-600, 300))
    ln.operation = "LENGTH"
    ramp = _node(nt, "ShaderNodeValToRGB", "ramp", (-400, 300))
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, lin("#fbeee8")
    e[1].position, e[1].color = 1.0, lin("#ecccc2")
    mid = e.new(0.45)
    mid.color = lin("#f5dfd7")
    cam = _node(nt, "ShaderNodeBackground", "cam", (-100, 300))
    lp = _node(nt, "ShaderNodeLightPath", "lp", (-100, 600))
    mix = _node(nt, "ShaderNodeMixShader", "mix", (150, 200))
    nt.links.new(tc.outputs["Window"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(amb.outputs[0], mix.inputs[1])
    nt.links.new(cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])

    # Floor: matte paper sweep near the set, dissolving before its edge shows.
    m = bpy.data.materials["Stage_Floor"]
    nt, p = m.node_tree, _bsdf(m)
    _clean(nt)
    p.inputs["Base Color"].default_value = lin("#f4e6df")
    p.inputs["Roughness"].default_value = 0.85
    p.inputs["Specular IOR Level"].default_value = 0.25
    geo = _node(nt, "ShaderNodeNewGeometry", "geo", (-700, -300))
    ln = _node(nt, "ShaderNodeVectorMath", "len", (-500, -300))
    ln.operation = "LENGTH"
    mr = _node(nt, "ShaderNodeMapRange", "range", (-300, -300))
    mr.interpolation_type = "SMOOTHERSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 1.15
    tr = _node(nt, "ShaderNodeBsdfTransparent", "tr", (0, -300))
    mix = _node(nt, "ShaderNodeMixShader", "mix", (300, 100))
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(geo.outputs["Position"], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], mix.inputs[0])
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def render_setup(samples=256):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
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
            c.device = "GPU"
            break
    else:
        c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.01
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 10, 5, 4
    c.sample_clamp_indirect = 6.0
    c.caustics_reflective = c.caustics_refractive = False
    v = sc.view_settings
    v.view_transform = "Khronos PBR Neutral"   # same curve as the site's NeutralToneMapping
    v.look = "None"
    v.exposure, v.gamma = 0.0, 1.0
    cam = sc.camera.data
    cam.dof.use_dof = True
    cam.dof.focus_object = bpy.data.objects["CamRig_Target"]
    cam.dof.aperture_fstop = 8.0


def main():
    from pipeline import blend_io, cli, scene
    ap = cli.parser("enhance_realism.py", __doc__)
    cli.add_scene_source(ap)
    ap.add_argument("--name", required=True, help="output .blend name")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args(cli.script_args())
    scene.load_scene(args.source, args.builder)
    materials()
    lighting()
    render_setup()
    blend_io.save_blend(args.name, overwrite=args.overwrite)


if __name__ == "__main__":
    from pipeline import cli
    cli.run(main)
