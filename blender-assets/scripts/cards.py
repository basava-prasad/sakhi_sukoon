"""Encouragement cards: twelve printed cards that rise out of the gift box and
open into a layered fan as the lid and tissue open.

A layer on top of sakhi_box_realistic. The box, lid, tissue, camera,
lights, render settings and every existing keyframe are left alone. The ten
Product_* objects and the Crinkle_Bed move to PRODUCTS_ARCHIVE (hidden, animation
kept), as the bloom layer does, so the cards have a clean box to themselves.

Motion, at 30 fps:
    112-170  the lid opens (existing)          168-210  tissue folds back (existing)
    <192     the cards lie in the box as one neat stack, "Sukoon" card on top
    192-222  the stack lifts off the box floor and stands up, facing the camera
    212-236  the stack eases apart front to back, like a deck being loosened
    222-291  the cards fan out one by one,
             each sweeping round a common pivot below the box, then settles;
             front tier first, the tall back tier last, rising from behind
    290-300  hold

Every card turns only in its own plane and all share one tilt, so the cards
are parallel sheets at different depths: they can slide past one another but
never pass through one another. clashes() checks this frame by frame.

    & $run cards.py --overwrite [--check]      (opens models/sakhi_box_realistic.blend)
"""

import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

TEX = HERE.parent / "textures" / "cards"
REALISM = HERE.parent / "textures" / "realism"

THICK = 0.00045               # 400 gsm cotton board
CORNER = 0.0042
BOW = 0.0005                  # paper is never perfectly flat
PITCH = math.radians(75)      # all cards lean back 15 degrees, towards the lid
ORIGIN = Vector((0.0, 0.02, 0.0))
PIVOT_V = -0.259              # in-plane pivot of the fan, 25 cm below the table

# tier: card ids left to right, distance from pivot to card centre, angle step
# (deg), depth along the card normal (towards the camera)
TIERS = {
    "back":   ([9, 7, 10, 11, 5], 0.560, 10.7, 0.025),
    "middle": ([1, 3, 8, 4], 0.452, 12.2, 0.060),
    "front":  ([2, 12, 6], 0.362, 15.0, 0.095),
}
# The stack stands on its bottom edge: every card's lower edge
# sits this far from the pivot, so cards of all heights line up at the bottom.
STACK_BASE = 0.2925
STACK_GAP = 0.0013             # cards of different heights bow differently

# timeline
LIE_END, STAND_END = 192, 222
SPREAD = (212, 236)
# Scatter: each card's final pose is nudged off the neat fan by a fixed random
# amount, so the spread looks dropped by hand rather than laid out. All of it is
# in-plane, so the cards stay parallel sheets and still cannot intersect.
SCATTER_SEED = 21
SCATTER_ARC = 3.2      # deg, shift along the fan arc
SCATTER_R = 0.013      # m, towards / away from the pivot
SCATTER_SPIN = 6.0     # deg, extra turn of the card about itself
# Floor of the empty box (no crinkle bed): where the lying stack rests.
STACK_FLOOR = 0.0062
FAN_START, STAGGER, TIER_GAP, FAN_DUR = 222, 3, 3, 30
FIRST, END = 186, 300


def lin(h):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v], 1.0)


def ease(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * t * (t * (6 * t - 15) + 10)


def mixf(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ layout

def plan():
    """Per card: final polar pose round the pivot, depth, and motion timing."""
    meta = {m["id"]: m for m in json.loads((TEX / "cards.json").read_text())}
    cards, order = [], 0
    # front tier slides aside first; each tier behind then rises from behind it,
    # so no card is ever seen hanging free of the cards in front
    for tier in ("front", "middle", "back"):
        ids, radius, step, depth = TIERS[tier]
        n = len(ids)
        mid = (n - 1) / 2
        # centre-out, so the fan opens symmetrically
        rank = sorted(range(n), key=lambda i: (abs(i - mid), i))
        for i, cid in enumerate(ids):
            theta = math.radians(step * (mid - i))           # left cards lean left
            cards.append(dict(
                id=cid, tier=tier, size=meta[cid]["size"], paper=meta[cid]["paper"],
                R=radius, theta=theta,
                # V-layering: centre cards sit in front of their neighbours
                depth=depth + 0.0042 * (mid - abs(i - mid)) + 0.0022 * (i < mid),
                start=FAN_START + STAGGER * (order + rank.index(i)),
            ))
        order += n + TIER_GAP // STAGGER
    # the stack: front-most card on top
    rnd = random.Random(8)
    for k, c in enumerate(sorted(cards, key=lambda c: -c["depth"])):
        c["stack_d"] = STACK_GAP * (len(cards) - 1 - k)
        c["jitter"] = math.radians(rnd.uniform(-1.6, 1.6)) if k else 0.0
        c["jitter_v"] = rnd.uniform(-0.002, 0.002) if k else 0.0
    sc = random.Random(SCATTER_SEED)
    for c in cards:
        c["d_arc"] = math.radians(sc.uniform(-SCATTER_ARC, SCATTER_ARC))
        c["d_R"] = sc.uniform(-SCATTER_R, SCATTER_R)
        c["d_spin"] = math.radians(sc.uniform(-SCATTER_SPIN, SCATTER_SPIN))
    return cards


def card_local(c, f):
    """Card pose in the rig: in-plane position, depth and in-plane turn."""
    s = ease(SPREAD[0], SPREAD[1], f)
    d = mixf(c["stack_d"], c["depth"], s)
    t0 = c["start"]
    r = ease(t0, t0 + FAN_DUR, f)
    a = ease(t0 + 4, t0 + FAN_DUR + 2, f)            # the turn trails the lift a little
    R = mixf(STACK_BASE + c["size"][1] / 2 + c["jitter_v"], c["R"] + c["d_R"], r)
    phi = mixf(c["jitter"], c["theta"] + c["d_arc"], a)       # position on the arc
    th = phi + c["d_spin"] * a                                  # the card's own turn
    # paper settles: a small, fast-dying sway after arrival
    after = f - (t0 + FAN_DUR + 2)
    if after > 0:
        th += math.radians(0.45) * math.exp(-after / 5.0) * math.sin(after * 0.9) * (1 if c["theta"] >= 0 else -1)
    return Vector((-R * math.sin(phi), PIVOT_V + R * math.cos(phi), d)), th


def rig_pose(f, d_mid):
    """Rig pitch and location. The stack's bottom edge lies near the front wall;
    it is lifted a little and tipped up on that edge like a book, its edge
    sliding back to the middle of the box. The rig is solved from that edge."""
    t = ease(LIE_END, STAND_END, f)
    pitch = PITCH * t
    lift = math.sin(math.pi * min(1.0, max(0.0, (f - LIE_END) / (STAND_END - LIE_END)))) * 0.016
    stack = Vector((0.0, PIVOT_V + STACK_BASE, d_mid))
    final_c = ORIGIN + Matrix.Rotation(PITCH, 3, "X") @ stack
    start_c = Vector((0.0, -0.104, STACK_FLOOR + d_mid))
    centre = start_c.lerp(final_c, t) + Vector((0, 0, lift))
    loc = centre - Matrix.Rotation(pitch, 3, "X") @ stack
    return loc, pitch


# ------------------------------------------------------------------- mesh

def _axis(half, r, mid_step=0.006):
    """Grid coordinates from -half to half with denser rows inside the corners."""
    inner = half - r
    n_mid = max(2, int(2 * inner / mid_step))
    xs = [-half + r * k / 4 for k in range(4)]
    xs += [-inner + 2 * inner * k / n_mid for k in range(n_mid + 1)]
    xs += [inner + r * k / 4 for k in range(1, 5)]
    return xs


def card_mesh(name, w, h):
    xs, ys = _axis(w / 2, CORNER), _axis(h / 2, CORNER)
    nx, ny = len(xs), len(ys)

    def pos(x, y):
        ax, ay = abs(x) - (w / 2 - CORNER), abs(y) - (h / 2 - CORNER)
        if ax > 0 and ay > 0:                           # square corner -> quarter disc
            a, b = ax / CORNER, ay / CORNER
            a, b = a * math.sqrt(1 - b * b / 2), b * math.sqrt(1 - a * a / 2)
            x = math.copysign(w / 2 - CORNER + a * CORNER, x)
            y = math.copysign(h / 2 - CORNER + b * CORNER, y)
        return x, y

    verts, faces, uvs, mats = [], [], [], []
    grid = [[pos(x, y) for x in xs] for y in ys]
    for side, z0 in ((0, THICK / 2), (1, -THICK / 2)):
        for row in grid:
            for x, y in row:
                verts.append((x, y, z0 + BOW * (1 - (2 * y / h) ** 2)))
    plane = nx * ny
    idx = lambda s, i, j: s * plane + j * nx + i  # noqa: E731
    for s in (0, 1):
        for j in range(ny - 1):
            for i in range(nx - 1):
                q = [idx(s, i, j), idx(s, i + 1, j), idx(s, i + 1, j + 1), idx(s, i, j + 1)]
                if s:
                    q = q[::-1]
                faces.append(q)
                mats.append(s)
                uvs.append([((verts[v][0] + w / 2) / w, (verts[v][1] + h / 2) / h) for v in q])
    ring = [(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(1, ny)]
    ring += [(i, ny - 1) for i in range(nx - 2, -1, -1)] + [(0, j) for j in range(ny - 2, 0, -1)]
    for (i0, j0), (i1, j1) in zip(ring, ring[1:] + ring[:1]):
        q = [idx(1, i0, j0), idx(1, i1, j1), idx(0, i1, j1), idx(0, i0, j0)]
        faces.append(q)
        mats.append(2)
        uvs.append([(0.5, 0.5)] * 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    flat = [p for f in uvs for p in f]
    for k, p in enumerate(flat):
        layer.uv[k].vector = p
    me.polygons.foreach_set("material_index", mats)
    me.polygons.foreach_set("use_smooth", [m != 2 for m in mats])
    rim = {idx(s, i, j) for s in (0, 1) for i, j in ring}
    sharp = me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    for e in me.edges:
        a, b = e.vertices
        sharp.data[e.index].value = a in rim and b in rim and (a < plane) == (b < plane)
    me.update()
    return me


# -------------------------------------------------------------- materials

def _img(path, data):
    im = bpy.data.images.load(str(path), check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return im


def _fresh(name):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    return m, m.node_tree, p


def face_material(cid):
    m, nt, p = _fresh(f"Card_{cid:02d}_Face")
    base = nt.nodes.new("ShaderNodeTexImage")
    base.image = _img(TEX / f"card_{cid:02d}.png", False)
    base.interpolation = "Cubic"
    nt.links.new(base.outputs["Color"], p.inputs["Base Color"])
    orm = nt.nodes.new("ShaderNodeTexImage")
    orm.image = _img(TEX / f"card_{cid:02d}_orm.png", True)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(orm.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs["Green"], p.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], p.inputs["Metallic"])
    nrm = nt.nodes.new("ShaderNodeTexImage")
    nrm.image = _img(TEX / f"card_{cid:02d}_n.png", True)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.9
    nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Specular IOR Level"].default_value = 0.35
    p.inputs["Sheen Weight"].default_value = 0.15
    p.inputs["Sheen Roughness"].default_value = 0.5
    for k, n in enumerate((base, orm, sep, nrm, nm)):
        n.location = (-700 + 200 * (k // 3), 300 - 260 * (k % 3))
    return m


def back_material(cid, paper):
    m, nt, p = _fresh(f"Card_{cid:02d}_Back")
    base = nt.nodes.new("ShaderNodeTexImage")
    base.image = _img(TEX / f"back_{cid:02d}.png", False)
    nt.links.new(base.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.82
    p.inputs["Specular IOR Level"].default_value = 0.3
    p.inputs["Sheen Weight"].default_value = 0.15
    if (REALISM / "paper_n.png").exists():
        nrm = nt.nodes.new("ShaderNodeTexImage")
        nrm.image = _img(REALISM / "paper_n.png", True)
        uv = nt.nodes.new("ShaderNodeUVMap")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (3, 4, 1)
        nt.links.new(uv.outputs[0], mp.inputs["Vector"])
        nt.links.new(mp.outputs[0], nrm.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.6
        nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    return m


def edge_material():
    m, nt, p = _fresh("Card_Edge")
    p.inputs["Base Color"].default_value = lin("#efe2d6")
    p.inputs["Roughness"].default_value = 0.9
    p.inputs["Specular IOR Level"].default_value = 0.25
    return m


# ------------------------------------------------------------------ stage

def archive_products():
    web = bpy.data.collections["WEB"]
    arc = bpy.data.collections.get("PRODUCTS_ARCHIVE") or bpy.data.collections.new("PRODUCTS_ARCHIVE")
    if arc.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(arc)
    for o in [o for o in web.objects if o.name.startswith("Product_")]:
        arc.objects.link(o)
        web.objects.unlink(o)
    # the shredded-paper bed goes too: the box interior stays clean
    for o in [o for o in web.objects if o.name.startswith("Crinkle")]:
        arc.objects.link(o)
        web.objects.unlink(o)
    arc.hide_render = arc.hide_viewport = True
    return len(arc.objects)


def clear():
    for o in [o for o in bpy.data.objects if o.name.startswith("Card")]:
        d = o.data
        bpy.data.objects.remove(o)
        if d and d.users == 0:
            bpy.data.meshes.remove(d)


def key_linear(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return
    for layer in ad.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = "LINEAR"


def build():
    sc = bpy.context.scene
    web = bpy.data.collections["WEB"]
    col = bpy.data.collections.get("CARDS") or bpy.data.collections.new("CARDS")
    if col.name not in web.children:
        web.children.link(col)
    clear()
    archived = archive_products()

    cards = plan()
    d_mid = sum(c["stack_d"] for c in cards) / len(cards)
    rig = bpy.data.objects.new("Cards_Rig", None)
    rig.empty_display_size = 0.05
    col.objects.link(rig)

    edge = edge_material()
    objs = {}
    for c in cards:
        w, h = c["size"]
        o = bpy.data.objects.new(f"Card_{c['id']:02d}", card_mesh(f"Card_{c['id']:02d}", w, h))
        for m in (face_material(c["id"]), back_material(c["id"], c["paper"]), edge):
            o.data.materials.append(m)
        col.objects.link(o)
        o.parent = rig
        objs[c["id"]] = o

    frames = [1] + list(range(FIRST, END + 1))
    for f in frames:
        loc, pitch = rig_pose(f, d_mid)
        rig.location, rig.rotation_euler = loc, (pitch, 0, 0)
        rig.keyframe_insert("location", frame=f)
        rig.keyframe_insert("rotation_euler", frame=f)
        for c in cards:
            o = objs[c["id"]]
            p, th = card_local(c, f)
            o.location, o.rotation_euler = p, (0, 0, th)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    key_linear(rig)
    for o in objs.values():
        key_linear(o)
    sc.frame_set(END)
    print(f"CARDS built: {len(cards)} cards, {archived} products archived, keys {frames[1]}-{END}")
    return cards


# ------------------------------------------------------------------ check

def clashes(frames):
    """Cards cutting through each other, the box, lid or tissue."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    solid = [bpy.data.objects[n] for n in ("Box_Base", "Box_Lid", "Lid_Inner_Print", "Lid_Ribbon", "Tissue_L", "Tissue_R")
             if n in bpy.data.objects]
    cards = sorted((o for o in bpy.data.objects if o.name.startswith("Card_") and o.type == "MESH"), key=lambda o: o.name)

    def tree(o, floor=None):
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons
                 if floor is None or max(pts[i].z for i in p.vertices) > floor]
        t = BVHTree.FromPolygons(pts, polys) if polys else None
        e.to_mesh_clear()
        return t

    bad = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ct = {o.name: tree(o) for o in cards}
        hits = []
        for i, a in enumerate(cards):
            for b in cards[i + 1:]:
                if ct[a.name] and ct[b.name] and ct[a.name].overlap(ct[b.name]):
                    hits.append(f"{a.name}x{b.name}")
        for s in solid:
            ts = tree(s)
            for a in cards:
                if ct[a.name] and ts and ct[a.name].overlap(ts):
                    hits.append(f"{a.name}x{s.name}")
        low = min((o.matrix_world @ Vector(v)).z for o in cards for v in o.bound_box)
        if low < 0.004:
            hits.append(f"low {low:.4f}")
        if hits:
            bad.append((f, hits))
            print("CARDS clash", f, hits)
    print("CARDS clash check:", "none" if not bad else f"{len(bad)} frames")
    return bad


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = HERE.parent / "models" / "sakhi_box_cards.blend"
    if out.exists() and "--overwrite" not in args:
        raise SystemExit(f"{out} exists; pass --overwrite")
    if not bpy.data.filepath:
        from pipeline import scene
        scene.load_scene("sakhi_box_realistic")
    build()
    if "--check" in args:
        clashes(list(range(FIRST, END + 1, 2)) + [END])
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    print("SAVED", out)
