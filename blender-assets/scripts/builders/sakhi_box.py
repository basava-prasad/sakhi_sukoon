"""Sakhi Sukoon gift box: model, materials, studio and the full reveal animation.

Units are metres, Z up, front of the box faces -Y. Box 32 x 24 x 10 cm: an
8 cm base and a 2 cm lid hinged on the back top edge.

Everything the website needs lives in the WEB collection (exported to GLB);
lights and the floor live in STAGE (Blender renders only).

Timeline (30 fps, frames 1-300), scrubbed by scroll on the website:
    1-40    intro: camera glides in towards the closed box
    40-110  reveal: camera orbits, rises over the lid logo
    112-168 opening: lid swings on its hinge, camera leans in
    150-188 the note card lifts off the tissue
    166-206 tissue sheets fold back over the walls
    190-280 products rise in a staggered arc and settle around the box
    280-300 hero hold: soft float, slow push-in

Artwork: all printed surfaces come from textures/ (cut from references/ by
prepare_textures.py). Product packaging is deliberately unbranded.
"""

import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

TEX = Path(__file__).resolve().parents[2] / "textures"
FPS = 30
END = 300

L, W = 0.32, 0.24          # box footprint
H_BASE, H_LID = 0.08, 0.02  # base + lid = 10 cm
WALL = 0.003
HINGE = (0.0, W / 2, H_BASE)
LID_OPEN_DEG = -110.0
IN_X, IN_Y = L / 2 - 0.008, W / 2 - 0.008  # usable interior half-extents


# ----------------------------------------------------------------- helpers

def srgb(hexstr, a=1.0):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, a)


_mats = {}


def material(name, color="#ffffff", rough=0.6, metal=0.0, image=None, sheen=0.0,
             coat=0.0, spec=0.5, double=False):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = srgb(color)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = srgb(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Specular IOR Level"].default_value = spec
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
        p.inputs["Sheen Roughness"].default_value = 0.4
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.2
    if image:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(TEX / image), check_existing=True)
        tex.interpolation = "Linear"
        nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    m.use_backface_culling = not double
    _mats[name] = m
    return m


def mesh_object(name, bm, mats, collection, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        me.shade_smooth()
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    return obj


def bevel(obj, width, segments=3, angle=30):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    mod.harden_normals = True
    obj.data.shade_smooth()
    return mod


def box_uv(bm, size, center=(0, 0, 0)):
    """Planar UVs by dominant normal; u runs along +X (or +Y for side faces)
    as seen from outside, v along Z (or Y for top/bottom)."""
    uv = bm.loops.layers.uv.verify()
    sx, sy, sz = size
    cx, cy, cz = center
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            x, y, z = lp.vert.co
            nx, ny, nz = (x - cx) / sx + 0.5, (y - cy) / sy + 0.5, (z - cz) / sz + 0.5
            if ax == 2:
                u, v = (nx, ny) if n.z > 0 else (nx, 1 - ny)
            elif ax == 1:
                u, v = (nx, nz) if n.y < 0 else (1 - nx, nz)
            else:
                u, v = (ny, nz) if n.x > 0 else (1 - ny, nz)
            lp[uv].uv = (u, v)


def rounded_box(bm, size, center=(0, 0, 0), mat=0):
    sx, sy, sz = size
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res["verts"]:
        v.co = Vector((v.co.x * sx + center[0], v.co.y * sy + center[1], v.co.z * sz + center[2]))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
    return res


def cylinder(bm, r, h, z0, mat=0, segs=48, axis="Z"):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                                radius1=r, radius2=r, depth=h)
    for v in res["verts"]:
        v.co.z += z0 + h / 2
        if axis == "X":
            v.co = Vector((v.co.z, v.co.y, -v.co.x))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
    return res


def cyl_uv(bm):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            x, y, z = lp.vert.co
            lp[uv].uv = (math.atan2(y, x) / (2 * math.pi) + 0.5, z * 4)


# ------------------------------------------------------------- box + lid

def open_box(bm, sx, sy, z0, z1, open_side):
    """Five-sided box (top or bottom open). Material per face:
    0 plain, 1 front/back print, 2 side print, (lid) 1 = top print."""
    x0, x1, y0, y1 = -sx / 2, sx / 2, -sy / 2, sy / 2
    V = {}
    for i, x in enumerate((x0, x1)):
        for j, y in enumerate((y0, y1)):
            for k, z in enumerate((z0, z1)):
                V[i, j, k] = bm.verts.new((x, y, z))
    quads = {
        "bottom": [V[0, 0, 0], V[0, 1, 0], V[1, 1, 0], V[1, 0, 0]],
        "top": [V[0, 0, 1], V[1, 0, 1], V[1, 1, 1], V[0, 1, 1]],
        "front": [V[0, 0, 0], V[1, 0, 0], V[1, 0, 1], V[0, 0, 1]],
        "back": [V[1, 1, 0], V[0, 1, 0], V[0, 1, 1], V[1, 1, 1]],
        "left": [V[0, 1, 0], V[0, 0, 0], V[0, 0, 1], V[0, 1, 1]],
        "right": [V[1, 0, 0], V[1, 1, 0], V[1, 1, 1], V[1, 0, 1]],
    }
    faces = {}
    for k, q in quads.items():
        if k != open_side:
            faces[k] = bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=list(faces.values()))
    # recalc on an open shell can flip everything; force outward normals
    for k, f in faces.items():
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.dot(c - Vector((0, 0, (z0 + z1) / 2))) < 0:
            f.normal_flip()
    return faces


def build_base(col):
    bm = bmesh.new()
    faces = open_box(bm, L, W, 0.0, H_BASE, "top")
    for k, f in faces.items():
        f.material_index = {"bottom": 0, "front": 1, "back": 1, "left": 2, "right": 2}[k]
    box_uv(bm, (L, W, H_BASE), (0, 0, H_BASE / 2))
    interior = material("Box_Interior", "#f3d9d2", rough=0.78, sheen=0.25)
    mats = [
        material("Box_Blush", "#e2b5ab", rough=0.62, sheen=0.2),
        material("Box_Front_Print", rough=0.6, image="base_front.png", sheen=0.2),
        material("Box_Side_Print", rough=0.6, image="base_side.png", sheen=0.2),
        interior, interior, interior,
    ]
    obj = mesh_object("Box_Base", bm, mats, col)
    sol = obj.modifiers.new("Wall", "SOLIDIFY")
    sol.thickness = WALL
    sol.offset = -1
    sol.use_rim = True
    sol.material_offset = 3
    sol.material_offset_rim = 3
    bevel(obj, 0.0012)
    return obj


def build_lid(col):
    bm = bmesh.new()
    faces = open_box(bm, L, W, 0.0, H_LID, "bottom")
    for k, f in faces.items():
        f.material_index = 1 if k == "top" else 0
    box_uv(bm, (L, W, H_LID), (0, 0, H_LID / 2))
    # Origin on the hinge: geometry sits in front of (-Y) the hinge line.
    for v in bm.verts:
        v.co.y -= W / 2
    interior = material("Box_Interior")
    mats = [
        material("Lid_Band", "#ecc7be", rough=0.58, sheen=0.2),
        material("Lid_Top_Print", rough=0.55, image="lid_top.png", sheen=0.2),
        interior, interior,
    ]
    lid = mesh_object("Box_Lid", bm, mats, col)
    sol = lid.modifiers.new("Wall", "SOLIDIFY")
    sol.thickness = WALL
    sol.offset = -1
    sol.use_rim = True
    sol.material_offset = 2
    sol.material_offset_rim = 2
    bevel(lid, 0.0012)
    lid.location = HINGE

    # Printed panel inside the lid (faces down while closed, towards the viewer when open).
    bm = bmesh.new()
    px, py, z = 0.296, 0.216, H_LID - WALL - 0.0006
    y0 = -W / 2 - py / 2
    vs = [bm.verts.new(c) for c in ((-px / 2, y0 + py, z), (px / 2, y0 + py, z), (px / 2, y0, z), (-px / 2, y0, z))]
    f = bm.faces.new(vs)  # wound clockwise from above -> normal points down
    f.normal_update()
    if f.normal.z > 0:
        f.normal_flip()
    uv = bm.loops.layers.uv.verify()
    for lp in f.loops:
        x, y, _ = lp.vert.co
        lp[uv].uv = (x / px + 0.5, 1 - (y - y0) / py)  # image top = lid front edge
    inner = mesh_object("Lid_Inner_Print", bm, [material("Lid_Inner_Print", rough=0.7, image="lid_inner.png")], col)
    inner.parent = lid

    # Satin pull ribbon at the front edge of the lid.
    bm = bmesh.new()
    rw, drop = 0.011, 0.011
    pts = [(0.0, -W - 0.0006, H_LID * 0.55), (0.0, -W - 0.0014, -drop * 0.5), (0.0, -W - 0.0006, -drop)]
    prev = None
    for (x, y, z) in pts:
        a = bm.verts.new((-rw / 2, y, z))
        b = bm.verts.new((rw / 2, y, z))
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    # little V-cut at the tail
    tip = bm.verts.new((0, pts[-1][1], -drop + 0.0035))
    bm.faces.new((prev[0], prev[1], tip))
    rib = mesh_object("Lid_Ribbon", bm, [material("Satin_Champagne", "#e3c7a4", rough=0.32, sheen=0.6, spec=0.6, double=True)], col, smooth=True)
    rib.parent = lid
    return lid


# ------------------------------------------------------------ tissue + bed

TIS_S = IN_X + 0.012      # sheet depth from hinge to past the centre line
TIS_NU, TIS_NV = 40, 16
TIS_Z = 0.079


def _tissue_points(side, state, lift=0.0):
    """Vertex grid for one sheet. side -1 = left wall hinge, +1 = right.
    state: 'closed', ('bend', start_deg, curl_rad_per_m), 'drape'."""
    rnd = random.Random(7 if side < 0 else 11)
    phases = [rnd.uniform(0, 6.28) for _ in range(4)]
    xh = side * (L / 2 - WALL - 0.0015)
    inward = -side
    pts = []
    for i in range(TIS_NU + 1):
        s = TIS_S * i / TIS_NU
        for j in range(TIS_NV + 1):
            t = -IN_Y + 2 * IN_Y * j / TIS_NV
            wr = 0.0016 * math.sin(t * 38 + s * 22 + phases[0]) + 0.0011 * math.sin(t * 71 - s * 35 + phases[1])
            wr *= min(1.0, s / 0.02)
            if state == "closed":
                ease = min(1.0, s / 0.035)
                x = xh + inward * s
                z = TIS_Z - 0.008 * ease * ease * (3 - 2 * ease) + lift + wr
                pts.append((x, t, z))
                continue
            if state == "drape":
                x, z, nx, nz = _drape(s, side)
            else:
                _, start, curl = state
                # integrate the bent centreline
                n = 24
                a0 = math.radians(start)
                x, z = 0.0, 0.0
                ds = s / n
                for k in range(n):
                    a = a0 + curl * (k + 0.5) * ds
                    x += math.cos(a) * ds
                    z += math.sin(a) * ds
                a = a0 + curl * s
                nx, nz = -math.sin(a), math.cos(a)
                x, z = xh + inward * x, TIS_Z + z
                nx *= inward
            pts.append((x + nx * wr, t, z + nz * wr))
    return pts


def _drape(s, side):
    """Path over the wall top and down the outside onto the table."""
    xw = side * (L / 2 - WALL / 2)  # wall centre
    r = 0.0055
    top = H_BASE + 0.0008
    arc = math.pi * r
    x_out = side * (L / 2 + 0.0015 + 0.0008)
    down = top - 0.004
    if s <= arc:
        a = s / r  # 0..pi, from inner side over the top to the outer side
        x = xw - side * r * math.cos(a)
        z = top + r * math.sin(a) - r * 0.25
        return x, z, -side * math.cos(a), math.sin(a)
    s -= arc
    if s <= down:
        return x_out, top - s - r * 0.25, side * 1.0, 0.0
    s -= down
    q = 0.004 * math.pi / 2
    if s <= q:
        a = s / 0.004
        return x_out + side * 0.004 * (1 - math.cos(a)), 0.004 - 0.004 * math.sin(a) + 0.0008, 0, 1
    s -= q
    return x_out + side * (0.004 + s), 0.0011, 0.0, 1.0


def build_tissue(col, side):
    name = "Tissue_L" if side < 0 else "Tissue_R"
    bm = bmesh.new()
    lift = 0.0018 if side > 0 else 0.0  # right sheet rests on the left one
    grid = _tissue_points(side, "closed", lift)
    verts = [bm.verts.new(p) for p in grid]
    stride = TIS_NV + 1
    for i in range(TIS_NU):
        for j in range(TIS_NV):
            a, b = i * stride + j, (i + 1) * stride + j
            q = (verts[a], verts[b], verts[b + 1], verts[a + 1])
            bm.faces.new(q if side < 0 else q[::-1])
    bm.verts.index_update()
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            idx = lp.vert.index
            lp[uv].uv = (idx // stride / TIS_NU, idx % stride / TIS_NV)
    mat = material("Tissue_Paper", "#f7e6e1", rough=0.9, sheen=0.5, spec=0.3, double=True)
    obj = mesh_object(name, bm, [mat], col, smooth=True)
    obj.shape_key_add(name="Basis", from_mix=False)
    for key, state in (("Lift", ("bend", 62, -1.5)), ("Over", ("bend", 118, 9.0)), ("Open", "drape")):
        kb = obj.shape_key_add(name=key, from_mix=False)
        for v, p in zip(kb.data, _tissue_points(side, state, lift)):
            v.co = p
    return obj


def build_crinkle(col):
    rnd = random.Random(42)
    bm = bmesh.new()
    # lumpy fill so nothing reads as empty between strands
    nx, ny = 32, 24
    grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = -IN_X - 0.002 + (2 * IN_X + 0.004) * i / nx
            y = -IN_Y - 0.002 + (2 * IN_Y + 0.004) * j / ny
            z = 0.013 + 0.004 * math.sin(x * 61 + 1.3) * math.cos(y * 47) + rnd.uniform(-0.002, 0.002)
            grid[i, j] = bm.verts.new((x, y, z))
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
            f.material_index = 0
    # shredded paper strands
    for n in range(420):
        cx, cy = rnd.uniform(-IN_X + 0.01, IN_X - 0.01), rnd.uniform(-IN_Y + 0.01, IN_Y - 0.01)
        cz = rnd.uniform(0.014, 0.027)
        ang = rnd.uniform(0, math.pi)
        length = rnd.uniform(0.035, 0.07)
        width = rnd.uniform(0.0022, 0.0032)
        roll = rnd.uniform(-1.2, 1.2)
        seg = 12
        d = Vector((math.cos(ang), math.sin(ang), 0))
        side = Vector((-d.y, d.x, 0)) * math.cos(roll) + Vector((0, 0, 1)) * math.sin(roll)
        prev = None
        ph = rnd.uniform(0, 6.28)
        for k in range(seg + 1):
            t = k / seg - 0.5
            c = Vector((cx, cy, cz)) + d * (t * length)
            c.z += 0.003 * math.sin(t * length / 0.006 * math.pi + ph)
            c += side * 0.0012 * math.cos(t * length / 0.005 * math.pi)
            c.x = max(-IN_X - 0.003, min(IN_X + 0.003, c.x))
            c.y = max(-IN_Y - 0.003, min(IN_Y + 0.003, c.y))
            a = bm.verts.new(c - side * width / 2)
            b = bm.verts.new(c + side * width / 2)
            if prev:
                f = bm.faces.new((prev[0], prev[1], b, a))
                f.material_index = n % 2
            prev = (a, b)
    mats = [
        material("Crinkle_Champagne", "#f0dcc0", rough=0.5, sheen=0.5, double=True),
        material("Crinkle_Blush", "#f4cfc7", rough=0.55, sheen=0.5, double=True),
    ]
    return mesh_object("Crinkle_Bed", bm, mats, col, smooth=True)


# ---------------------------------------------------------------- products

def pouch(name, size, mat, col, crimp=0.006):
    """Soft pillow pack: inflated top/bottom surfaces meeting in a seam, with
    flat crimped seals at both short ends."""
    lx, ly, h = size
    bm = bmesh.new()
    nu, nv = 28, 18
    rows = {}
    for side in (1, -1):
        for i in range(nu + 1):
            for j in range(nv + 1):
                u, v = i / nu * 2 - 1, j / nv * 2 - 1
                x, y = u * lx / 2, v * ly / 2
                seal = lx / 2 - crimp
                fx = max(0.0, 1 - (max(0.0, abs(x) - 0) / seal) ** 6) if abs(x) < seal else 0.0
                fy = max(0.0, 1 - abs(v) ** 5)
                z = side * h / 2 * (fx * fy) ** 0.45
                if abs(x) >= seal:  # crimp ridges
                    z = side * 0.0004 + 0.00035 * math.sin(y * 900)
                if i in (0, nu) or j in (0, nv):
                    z = 0.00035 * math.sin(y * 900) if abs(x) >= seal else 0.0
                key = (i, j) if (i in (0, nu) or j in (0, nv)) else (side, i, j)
                if key not in rows:
                    rows[key] = bm.verts.new((x, y, z))
    for side in (1, -1):
        for i in range(nu):
            for j in range(nv):
                def g(a, b):
                    return rows.get((a, b)) or rows[(side, a, b)]
                q = [g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)]
                if side < 0:
                    q = q[::-1]
                bm.faces.new(q)
    box_uv(bm, (lx, ly, h))
    return mesh_object(name, bm, [mat], col, smooth=True)


def build_products(col):
    gold = material("Foil_RoseGold", "#c08a74", rough=0.28, metal=1.0)
    champ = material("Metal_Champagne", "#dcc29a", rough=0.25, metal=1.0)
    P = {}

    P["Product_Pads"] = pouch("Product_Pads", (0.12, 0.08, 0.03),
                              material("Pack_Pads", rough=0.45, image="pack_pads.png", sheen=0.3, coat=0.3), col)
    P["Product_SheetMask"] = pouch("Product_SheetMask", (0.11, 0.075, 0.006),
                                   material("Pack_Mask", rough=0.3, image="pack_mask.png", metal=0.2, coat=0.5), col, crimp=0.005)

    bm = bmesh.new()
    rounded_box(bm, (0.15, 0.072, 0.012))
    box_uv(bm, (0.15, 0.072, 0.012))
    P["Product_Chocolate"] = mesh_object("Product_Chocolate", bm, [material("Pack_Chocolate", rough=0.4, image="pack_choc.png", coat=0.4)], col)
    bevel(P["Product_Chocolate"], 0.0015)

    bm = bmesh.new()
    rounded_box(bm, (0.095, 0.065, 0.04))
    box_uv(bm, (0.095, 0.065, 0.04))
    P["Product_Tea"] = mesh_object("Product_Tea", bm, [material("Pack_Tea", rough=0.55, image="pack_tea.png")], col)
    bevel(P["Product_Tea"], 0.0012)

    # Ceramic candle vessel with champagne-gold lid.
    bm = bmesh.new()
    cylinder(bm, 0.034, 0.042, -0.026, mat=0)
    cylinder(bm, 0.0348, 0.010, 0.016, mat=1)
    cyl_uv(bm)
    P["Product_Candle"] = mesh_object("Product_Candle", bm, [material("Ceramic_Blush", "#f1d8cf", rough=0.35, coat=0.6), champ], col)
    bevel(P["Product_Candle"], 0.0018, segments=3, angle=40)

    # Cookie tin.
    bm = bmesh.new()
    cylinder(bm, 0.030, 0.022, -0.015, mat=0)
    cylinder(bm, 0.0308, 0.008, 0.007, mat=1)
    cyl_uv(bm)
    P["Product_Cookies"] = mesh_object("Product_Cookies", bm, [material("Tin_Cream", "#f6ebdd", rough=0.3, metal=0.3, coat=0.5), gold], col)
    bevel(P["Product_Cookies"], 0.0015, segments=3, angle=40)

    # Roll-on wax: cream body, rose-gold cap, lying along X.
    bm = bmesh.new()
    cylinder(bm, 0.015, 0.072, -0.051, mat=0, axis="X")
    cylinder(bm, 0.0156, 0.030, 0.021, mat=1, axis="X")
    cyl_uv(bm)
    P["Product_RollOn"] = mesh_object("Product_RollOn", bm, [material("Bottle_Cream", "#f8eee4", rough=0.25, coat=0.6), gold], col)
    bevel(P["Product_RollOn"], 0.002, segments=3, angle=40)

    # Satin scrunchie: ruffled torus.
    bm = bmesh.new()
    R, r, nu, nv = 0.035, 0.014, 96, 16
    verts = []
    for i in range(nu):
        th = 2 * math.pi * i / nu
        rr = r * (1 + 0.2 * math.sin(th * 15))
        for j in range(nv):
            ph = 2 * math.pi * j / nv
            x = (R + rr * math.cos(ph)) * math.cos(th)
            y = (R + rr * math.cos(ph)) * math.sin(th)
            z = rr * 0.72 * math.sin(ph)
            verts.append(bm.verts.new((x, y, z)))
    for i in range(nu):
        for j in range(nv):
            a = verts[i * nv + j]
            b = verts[((i + 1) % nu) * nv + j]
            c = verts[((i + 1) % nu) * nv + (j + 1) % nv]
            d = verts[i * nv + (j + 1) % nv]
            bm.faces.new((a, b, c, d))
    P["Product_Scrunchie"] = mesh_object("Product_Scrunchie", bm, [material("Satin_Rose", "#d9a39a", rough=0.3, sheen=0.8, spec=0.7)], col, smooth=True)

    # Note card with the original logo, sitting on the tissue.
    bm = bmesh.new()
    rounded_box(bm, (0.12, 0.085, 0.0012))
    box_uv(bm, (0.12, 0.085, 0.0012))
    P["Product_NoteCard"] = mesh_object("Product_NoteCard", bm, [material("Card_Front", rough=0.7, image="card_front.png")], col)
    return P


# Interior layout (centre x, y, z) and final floating composition.
# Final rotations face the hero camera (front, ~15 degrees above).
PLAN = {
    #                    in-box position         rz     final position          final rotation (deg)
    "Product_NoteCard":  ((0.000, -0.010, 0.0742), -6, (0.000, 0.000, 0.405), (78, 0, 0)),
    "Product_Chocolate": ((-0.072, 0.071, 0.024), 0, (-0.300, -0.010, 0.300), (74, 10, 14)),
    "Product_Tea":       ((0.093, 0.075, 0.036), 0, (0.300, -0.010, 0.300), (70, -6, -14)),
    "Product_RollOn":    ((0.022, 0.060, 0.033), 90, (0.165, -0.020, 0.385), (8, -18, -12)),
    "Product_Pads":      ((-0.088, -0.005, 0.047), 2, (-0.290, -0.070, 0.050), (68, 4, 18)),
    "Product_SheetMask": ((-0.080, -0.073, 0.0285), -3, (-0.165, -0.020, 0.385), (76, -8, 8)),
    "Product_Candle":    ((0.010, -0.040, 0.032), 0, (-0.345, -0.060, 0.170), (26, 0, 0)),
    "Product_Scrunchie": ((0.100, -0.010, 0.032), 0, (0.345, -0.060, 0.175), (60, 12, -6)),
    "Product_Cookies":   ((0.066, -0.080, 0.029), 0, (0.290, -0.070, 0.055), (30, 0, 0)),
}
# Rise order: top of the pile first, alternating left/right.
RISE = ["Product_Scrunchie", "Product_Chocolate", "Product_Tea", "Product_SheetMask",
        "Product_RollOn", "Product_Pads", "Product_Candle", "Product_Cookies"]


# --------------------------------------------------------------- animation

def key(obj, frame, loc=None, rot=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if rot is not None:
        obj.rotation_euler = [math.radians(a) for a in rot]
        obj.keyframe_insert("rotation_euler", frame=frame)


def animate_products(P):
    for name, (start, rz, final, frot) in PLAN.items():
        obj = P[name]
        obj.location = start
        obj.rotation_euler = (0, 0, math.radians(rz))

    card = P["Product_NoteCard"]
    s, _, f, fr = PLAN["Product_NoteCard"][0], 0, PLAN["Product_NoteCard"][2], PLAN["Product_NoteCard"][3]
    rz = PLAN["Product_NoteCard"][1]
    key(card, 150, s, (0, 0, rz))
    key(card, 168, (0.0, -0.03, 0.21), (40, 0, rz * 0.4))
    key(card, 190, f, fr)
    key(card, END, (f[0], f[1], f[2] + 0.004), fr)

    first, stagger, dur = 192, 6, 42
    for k, name in enumerate(RISE):
        obj = P[name]
        start, rz, final, frot = PLAN[name]
        t0 = first + k * stagger
        t1 = t0 + dur
        # Rise straight out of the box first, then arc out to the final spot.
        mid = (start[0] * 0.55 + final[0] * 0.45, start[1] * 0.5 + final[1] * 0.5,
               max(0.17, final[2] * 0.75 + 0.06))
        side = 1 if final[0] >= 0 else -1
        mrot = (frot[0] * 0.55, frot[1] * 0.5 + 8 * side, rz * 0.5 + frot[2] * 0.5 - 10 * side)
        key(obj, t0, start, (0, 0, rz))
        key(obj, t0 + int(dur * 0.22), (start[0], start[1], start[2] + 0.07), (frot[0] * 0.12, 0, rz))
        key(obj, t0 + int(dur * 0.58), mid, mrot)
        key(obj, t1, final, frot)
        # gentle float during the hero hold (alternating up/down)
        bob = 0.005 if k % 2 else -0.004
        key(obj, END, (final[0], final[1], final[2] + bob), (frot[0], frot[1], frot[2] + 2 * side))


def animate_lid(lid):
    key(lid, 1, rot=(0, 0, 0))
    key(lid, 112, rot=(0, 0, 0))
    key(lid, 160, rot=(LID_OPEN_DEG - 3, 0, 0))
    key(lid, 170, rot=(LID_OPEN_DEG, 0, 0))


def animate_tissue(obj, t0):
    keys = obj.data.shape_keys.key_blocks
    order = ["Lift", "Over", "Open"]
    times = [t0, t0 + 10, t0 + 22, t0 + 34]
    for kb in order:
        keys[kb].value = 0
        keys[kb].keyframe_insert("value", frame=1)
        keys[kb].keyframe_insert("value", frame=times[0])
    for i, name in enumerate(order):
        keys[name].value = 1.0
        keys[name].keyframe_insert("value", frame=times[i + 1])
        if i + 2 < len(times):
            keys[name].value = 0.0
            keys[name].keyframe_insert("value", frame=times[i + 2])


def _pchip(xs, ys):
    """Monotone cubic interpolation (no overshoot) as a callable."""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        i = max(0, min(n - 2, next((k for k in range(n - 1) if x <= xs[k + 1]), n - 2)))
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
                + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])
    return f


# frame: (azimuth deg, elevation deg, distance m, target x, y, z)
CAMERA_KEYS = [
    (1, 0, 12, 1.50, 0, 0, 0.05),
    (40, 0, 16, 1.12, 0, 0, 0.05),
    (76, 36, 24, 1.02, 0, 0, 0.05),
    (110, 6, 56, 0.92, 0, 0, 0.06),
    (140, 0, 52, 0.86, 0, 0.01, 0.07),
    (178, 0, 46, 0.74, 0, 0.0, 0.07),
    (228, 0, 26, 1.08, 0, 0.0, 0.15),
    (276, 0, 14, 1.52, 0, 0.0, 0.215),
    (300, 0, 14, 1.46, 0, 0.0, 0.215),
]


def camera_eye(frame):
    cols = list(zip(*CAMERA_KEYS))
    fr = cols[0]
    az, el, d, tx, ty, tz = (_pchip(fr, c)(frame) for c in cols[1:])
    a, e = math.radians(az), math.radians(el)
    target = Vector((tx, ty, tz))
    eye = target + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
    return eye, target


def build_camera(col):
    target = bpy.data.objects.new("CamRig_Target", None)
    target.empty_display_size = 0.03
    col.objects.link(target)
    cam_data = bpy.data.cameras.new("CamRig_Eye")
    cam_data.lens = 50
    cam_data.sensor_width = 36
    cam_data.clip_start = 0.02
    cam_data.clip_end = 20
    cam = bpy.data.objects.new("CamRig_Eye", cam_data)
    col.objects.link(cam)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    for f in list(range(1, END + 1, 3)) + [END]:
        eye, tgt = camera_eye(f)
        key(cam, f, tuple(eye))
        key(target, f, tuple(tgt))
    bpy.context.scene.camera = cam
    return cam


# ------------------------------------------------------------------ stage

def build_stage(col):
    scene = bpy.context.scene
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40.0)
    floor = mesh_object("Stage_Floor", bm, [material("Stage_Floor", "#f1d9d1", rough=0.9)], col)

    def area(name, loc, energy, size, color="#fff4ee"):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.size = size
        data.color = srgb(color)[:3]
        obj = bpy.data.objects.new(name, data)
        obj.location = loc
        col.objects.link(obj)
        direction = Vector((0, 0, 0.08)) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return obj

    area("Key", (-0.9, -1.0, 1.4), 26, 1.4)
    area("Fill", (1.2, -0.7, 0.6), 9, 1.6, "#ffe9e4")
    area("Rim", (0.3, 1.3, 1.1), 16, 1.0, "#ffe1d6")
    area("Top", (0.0, 0.0, 1.8), 7, 1.2)

    world = bpy.data.worlds.new("Blush_Studio")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = srgb("#f3dcd4")
    bg.inputs["Strength"].default_value = 0.9

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, END
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    for attr, val in (("use_raytracing", True), ("taa_render_samples", 64), ("use_shadows", True)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)
    return floor


# ------------------------------------------------------------------ build

def build():
    scene = bpy.context.scene
    web = bpy.data.collections.new("WEB")
    stage = bpy.data.collections.new("STAGE")
    scene.collection.children.link(web)
    scene.collection.children.link(stage)

    build_base(web)
    lid = build_lid(web)
    build_crinkle(web)
    tl = build_tissue(web, -1)
    tr = build_tissue(web, 1)
    products = build_products(web)
    build_camera(web)
    build_stage(stage)

    animate_lid(lid)
    animate_tissue(tl, 168)
    animate_tissue(tr, 174)
    animate_products(products)
    scene.frame_set(1)
    print(f"BUILT: {len(web.objects)} web objects, frames 1-{END}")
