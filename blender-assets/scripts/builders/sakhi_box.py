"""Sakhi Sukoon gift box: model, materials, studio and the full reveal animation.

Units are metres, Z up, front of the box faces -Y. Box 32 x 24 x 10 cm: an
8 cm base and a 2 cm lid hinged on the back top edge.

Everything the website needs lives in the WEB collection (exported to GLB);
lights and the floor live in STAGE (Blender renders only).

Timeline (30 fps, frames 1-300), scrubbed by scroll on the website:
    1-40    intro: camera glides in towards the closed box
    40-110  reveal: camera orbits, rises over the lid logo
    112-168 opening: lid swings on its hinge, camera leans in
    150-188 the gift card lifts off the tissue
    166-206 tissue sheets fold back over the walls
    192-276 nine products rise in a staggered arc and settle around the box
    280-300 hero hold: soft float, slow push-in

Products (one object each, modelled from the product photographs in
references/): gift card, hot-chocolate sachet, stickers, wrapped pads,
cloud socks, plush bears, hand device, balm tins, satin scrunchies, cookies.

Artwork: all printed surfaces come from textures/ (cut from references/ by
prepare_textures.py); fabric, fur and baked surfaces are procedural. The
sachet's third-party wordmark is painted out.
"""

import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils import noise as mnoise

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
             coat=0.0, spec=0.5, double=False, normal=None, normal_strength=1.0,
             sheen_rough=0.4, sheen_tint="#ffffff"):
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
        p.inputs["Sheen Roughness"].default_value = sheen_rough
        p.inputs["Sheen Tint"].default_value = srgb(sheen_tint)
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.2
    if image:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(TEX / image), check_existing=True)
        tex.interpolation = "Linear"
        nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    if normal:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(str(TEX / normal), check_existing=True)
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], p.inputs["Normal"])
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
#
# Ten product categories, modelled from the photographs in references/
# (cookie, cute_socks, cute_stickers, dark_chocolate_sachet_inside_box,
# gift_card2, pads, plushies, roll_on_wax, scented_candles2, scrunchies).
# Every product is one object in a "lying in the box" frame: local +Z is the
# face that looks up out of the box, local +Y is "up" when that face is turned
# to the camera in the hero composition. Real-world sizes, metres.

def _vnoise(p, scale, seed=0.0):
    """mathutils value noise in [-1, 1]."""
    return mnoise.noise(Vector((p[0] * scale + seed, p[1] * scale - seed * 0.7, p[2] * scale + seed * 0.3)))


def surface(bm, nu, nv, fn, wrap_u=False, mat=0, uv=None):
    """Quad grid over (u, v) in [0, 1]^2; fn(u, v) -> Vector. v runs pole to
    pole (or edge to edge); wrap_u closes the surface around u. uv(u, v) gives
    texture coordinates (default: u, v). Coincident pole vertices are merged
    by the caller via weld()."""
    cols = nu if wrap_u else nu + 1
    grid = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(cols)]
    lay = bm.loops.layers.uv.verify()
    uv = uv or (lambda u, v: (u, v))
    faces = []
    for i in range(nu):
        i2 = (i + 1) % cols
        for j in range(nv):
            q = (grid[i][j], grid[i2][j], grid[i2][j + 1], grid[i][j + 1])
            if len({id(v) for v in q}) < 4:
                continue
            try:
                f = bm.faces.new(q)
            except ValueError:
                continue
            f.material_index = mat
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[lay].uv = uv(a / nu, b / nv)
            faces.append(f)
    return faces


def weld(bm, dist=1e-6):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)


def ellipsoid(bm, c, rad, mat=0, nu=24, nv=14, bump=None, uvscale=1.0):
    """Ellipsoid at c with radii rad; bump(p_unit) -> radial scale factor."""
    def fn(u, v):
        th, ph = u * 2 * math.pi, v * math.pi
        d = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
        k = bump(d) if bump else 1.0
        return Vector((c[0] + d.x * rad[0] * k, c[1] + d.y * rad[1] * k, c[2] + d.z * rad[2] * k))
    return surface(bm, nu, nv, fn, wrap_u=True, mat=mat, uv=lambda u, v: (u * uvscale, v * uvscale * 0.5))


def finish(name, bm, mats, col, smooth=True):
    """Weld, point every face outwards, recentre the origin on the bounding
    box, create the object."""
    weld(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.verts:
        lo = Vector((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), min(v.co.z for v in bm.verts)))
        hi = Vector((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), max(v.co.z for v in bm.verts)))
        c = (lo + hi) / 2
        for v in bm.verts:
            v.co -= c
    return mesh_object(name, bm, mats, col, smooth=smooth)


def transform_new(bm, before, mat):
    """Apply a Matrix to vertices created after `before` (a vertex count)."""
    bm.verts.ensure_lookup_table()
    for v in bm.verts[before:]:
        v.co = mat @ v.co


# -- 1. cookies (cookie.jpeg): two pale-gold cookies, uneven rims, few chips

def _cookie(bm, R, H, seed):
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]

    def rim(th):
        return 1 + 0.028 * math.sin(3 * th + ph[0]) + 0.018 * math.sin(5 * th + ph[1]) + 0.01 * math.sin(11 * th + ph[2])

    def top_extra(x, y):
        t = min(1.0, math.hypot(x, y) / R)
        return H * 0.16 * (1 - t * t) + 0.00045 * _vnoise((x, y, 0), 260, seed) + 0.00035 * _vnoise((x, y, 1), 700, seed)

    def fn(u, v):
        th, phi = u * 2 * math.pi, v * math.pi
        s, c = math.sin(phi), math.cos(phi)
        rr = R * rim(th) * (s ** 0.32)
        x, y = rr * math.cos(th), rr * math.sin(th)
        if c >= 0:
            z = H / 2 * c ** 0.5 + top_extra(x, y) * c ** 0.3
        else:
            z = -H / 2 * (-c) ** 0.28
        return Vector((x, y, z))

    before = set(bm.faces)
    surface(bm, 72, 22, fn, wrap_u=True, mat=0,
            uv=lambda u, v: (0.5 + 0.5 * math.sin(v * math.pi) ** 0.32 * math.cos(u * 2 * math.pi),
                             0.5 + 0.5 * math.sin(v * math.pi) ** 0.32 * math.sin(u * 2 * math.pi)))
    # Planar UVs from the final shape so the browning follows the rim.
    lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f not in before:
            for lp in f.loops:
                lp[lay].uv = (0.5 + lp.vert.co.x / (2.15 * R), 0.5 + lp.vert.co.y / (2.15 * R))
    # Chocolate chips half-sunk into the top (3-4, like the photograph).
    for k in range(rnd.choice((3, 4))):
        a, t = rnd.uniform(0, 6.28), rnd.uniform(0.15, 0.62)
        x, y = R * t * math.cos(a), R * t * math.sin(a)
        sp = t ** (1 / 0.32)
        cp = math.sqrt(1 - sp * sp)
        z = H / 2 * cp ** 0.5 + top_extra(x, y) * cp ** 0.3 - 0.0009
        sz = rnd.uniform(0.0028, 0.0036)
        ellipsoid(bm, (x, y, z), (sz, sz * rnd.uniform(0.75, 0.95), sz * 0.62), mat=1, nu=14, nv=8,
                  bump=lambda d, s=rnd.random() * 9: 1 + 0.16 * _vnoise(d, 2.2, s))


def build_cookies(col):
    bm = bmesh.new()
    n = len(bm.verts)
    _cookie(bm, 0.028, 0.0092, 7)
    transform_new(bm, n, Matrix.Translation((-0.019, 0.003, 0.0)))
    n = len(bm.verts)
    _cookie(bm, 0.0275, 0.0090, 19)
    transform_new(bm, n, Matrix.Translation((0.020, -0.004, 0.0068)) @ Matrix.Rotation(math.radians(12), 4, "Y"))
    mats = [material("Cookie_Dough", "#d6ad78", rough=0.88, image="cookie.png", normal="cookie_n.png", normal_strength=0.9),
            material("Chocolate_Chip", "#3b2219", rough=0.4, coat=0.25)]
    return finish("Product_Cookies", bm, mats, col)


# -- 2. socks (cute_socks.jpeg): teal ribbed socks with plush cloud faces

CLOUD = [(-0.0085, -0.001, 0.0062), (-0.0025, 0.0035, 0.0078), (0.0058, 0.0022, 0.0068),
         (0.0098, -0.0022, 0.0052), (0.0008, -0.0038, 0.006)]


def _cloud_radius(th):
    """Distance from the cloud centre to its outline (union of circles)."""
    d = Vector((math.cos(th), math.sin(th)))
    best = 0.004
    for px, py, r in CLOUD:
        p = Vector((px, py))
        b = d.dot(p)
        disc = r * r - p.length_squared + b * b
        if disc >= 0:
            best = max(best, b + math.sqrt(disc))
    return best


def _cloud(bm, c, hz, mat):
    """One soft plush cloud: lobed outline, inflated like a cushion."""
    ths = [i / 96 * 2 * math.pi for i in range(97)]
    rad = [_cloud_radius(t) for t in ths]
    sm = [(rad[i - 1] + 2 * rad[i] + rad[(i + 1) % 96]) / 4 for i in range(96)]

    def rc(th):
        f = (th % (2 * math.pi)) / (2 * math.pi) * 96
        i = int(f) % 96
        t = f - int(f)
        return sm[i] * (1 - t) + sm[(i + 1) % 96] * t

    def fn(u, v):
        th, ph = u * 2 * math.pi, v * math.pi
        s_, c_ = math.sin(ph), math.cos(ph)
        rr = rc(th) * s_ ** 0.55
        z = hz * c_ ** 0.8 if c_ >= 0 else -hz * 0.35 * (-c_) ** 0.6
        return Vector((c[0] + rr * math.cos(th), c[1] + rr * math.sin(th), c[2] + z))
    surface(bm, 64, 20, fn, wrap_u=True, mat=mat, uv=lambda u, v: (u * 3, v * 1.5))

    def top(x, y):
        rho, th = math.hypot(x, y), math.atan2(y, x)
        s_ = min(1.0, (rho / rc(th))) ** (1 / 0.55)
        return c[2] + hz * max(0.0, 1 - s_ * s_) ** 0.4
    return top


def _sock(bm, offset_y, offset_x, seed):
    Ls, half_w, half_t = 0.112, 0.0195, 0.0046

    def widths(s):
        cap = 1.0
        if s > 0.86:
            cap = math.sqrt(max(0.0, 1 - ((s - 0.86) / 0.14) ** 2))
        elif s < 0.03:
            cap = math.sqrt(max(0.0, 1 - ((0.03 - s) / 0.03) ** 2))
        heel = 0.0055 * math.exp(-((s - 0.32) / 0.07) ** 2)
        cuff = 1.05 if s < 0.12 else 1.0
        return half_w * cap * cuff, (half_w + heel) * cap * cuff, half_t * cap ** 0.5

    def fn(u, v):
        s, a = v, u * 2 * math.pi
        wp, wn, t = widths(s)
        ca, sa = math.cos(a), math.sin(a)
        w = wp if ca >= 0 else wn
        y = math.copysign(abs(ca) ** 0.45, ca) * w
        z = math.copysign(abs(sa) ** 0.9, sa) * t
        x = -Ls / 2 + Ls * s
        y += 0.004 * math.sin(math.pi * s)                    # gentle arch
        z += 0.00035 * math.sin(s * 38 + a * 2 + seed)        # soft fabric ripples
        z *= 0.75 if sa < 0 else 1.0                          # flatter underside
        return Vector((x + offset_x, y + offset_y, z + half_t * 0.75))

    surface(bm, 32, 56, fn, wrap_u=True, mat=0, uv=lambda u, v: (v, u * 1.5))
    # Plush cloud near the toe, with an embroidered face.
    cx, cy = offset_x + Ls * 0.24, offset_y + 0.003
    top = _cloud(bm, (cx, cy, half_t * 1.75 - 0.0006), 0.0048, mat=1)
    for ex in (-0.0045, 0.0045):
        ellipsoid(bm, (cx + ex, cy + 0.0024, top(ex, 0.0024) + 0.0001), (0.0007, 0.00105, 0.0004), mat=2, nu=10, nv=6)
    _arc(bm, (cx, cy - 0.0002, top(0, -0.002) + 0.0002), 0.0023, 0.00033, 205, 335, mat=2)


def _arc(bm, c, R, r, a0, a1, mat, n=14, m=6):
    """Thin embroidered thread along a circular arc in the XY plane."""
    def fn(u, v):
        a = math.radians(a0 + (a1 - a0) * v)
        ph = u * 2 * math.pi
        d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector(c) + d * (R + r * math.cos(ph))
        p.z += r * math.sin(ph) * 0.7
        return p
    surface(bm, m, n, fn, wrap_u=True, mat=mat)


def build_socks(col):
    bm = bmesh.new()
    _sock(bm, 0.0215, -0.004, 1)
    _sock(bm, -0.0215, 0.004, 2)
    mats = [material("Knit_Teal", "#1e5f7c", rough=0.92, image="knit.png", normal="knit_n.png", normal_strength=0.8,
                     sheen=0.6, sheen_rough=0.6, sheen_tint="#9fd0e0"),
            material("Plush_Cream", "#f1e9dc", rough=0.95, image="fur_cream.png", normal="fur_n.png", normal_strength=0.6,
                     sheen=1.0, sheen_rough=0.5),
            material("Embroidery_Black", "#1b1614", rough=0.6)]
    return finish("Product_Socks", bm, mats, col)


# -- 3. stickers (cute_stickers.jpeg): die-cut vinyl stickers, white borders

STICKER_LAYOUT = {  # name: (x, y, size, rotation deg)
    "girl": (-0.028, 0.012, 0.042, -8),
    "yes": (0.006, 0.019, 0.036, 6),
    "sun": (0.032, 0.005, 0.040, -4),
    "burger": (-0.021, -0.017, 0.032, 10),
    "bath": (0.012, -0.015, 0.044, -10),
    "star": (0.036, -0.021, 0.026, 14),
}


def build_stickers(col):
    data = json.loads((TEX / "stickers.json").read_text())
    cols, rows = data["cols"], data["rows"]
    bm = bmesh.new()
    lay = bm.loops.layers.uv.verify()
    thick = 0.00035
    for k, st in enumerate(data["stickers"]):
        x0, y0, size, rot = STICKER_LAYOUT[st["name"]]
        cc, rr = st["cell"]
        scale = size / 0.92
        z0 = k * 0.0007
        rm = Matrix.Rotation(math.radians(rot), 3, "Z")
        ring = [rm @ Vector((ox * scale, oy * scale, 0)) for ox, oy in st["outline"]]
        # slight curl, like a sticker that is not quite flat
        top = [bm.verts.new((x0 + p.x, y0 + p.y, z0 + thick + 0.00015 * (p.x / size) ** 2 * 4)) for p in ring]
        bot = [bm.verts.new((x0 + p.x, y0 + p.y, z0 + 0.00015 * (p.x / size) ** 2 * 4)) for p in ring]
        ct = bm.verts.new((x0, y0, z0 + thick))
        cb = bm.verts.new((x0, y0, z0))
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((ct, top[i], top[j]))
            f.material_index = 0
            for lp in f.loops:
                if lp.vert is ct:
                    ox, oy = 0.0, 0.0
                else:
                    idx = i if lp.vert is top[i] else j
                    ox, oy = st["outline"][idx]
                lp[lay].uv = ((cc + 0.5 + ox) / cols, 1 - (rr + 0.5 - oy) / rows)
            fb = bm.faces.new((cb, bot[j], bot[i]))
            fb.material_index = 1
            fs = bm.faces.new((bot[i], bot[j], top[j], top[i]))
            fs.material_index = 1
    mats = [material("Sticker_Vinyl", rough=0.28, image="stickers.png", coat=0.6),
            material("Sticker_Backing", "#f7f5f0", rough=0.6)]
    return finish("Product_Stickers", bm, mats, col, smooth=False)


# -- 4/6. pillow packs: hot-chocolate sachet and wrapped pads

def pillow(bm, lx, ly, h, seal_x, seal_y, mat=0, wrinkle=0.0, creases=(), seed=0, nu=36, nv=36):
    """Heat-sealed pouch: puffy body, flat crimped seals (seal widths per
    axis, 0 = folded edge). Top and bottom share their outline."""
    verts = {}

    def height(x, y, side):
        dx, dy = lx / 2 - abs(x), ly / 2 - abs(y)
        in_seal = (seal_x and dx < seal_x) or (seal_y and dy < seal_y)
        if in_seal:
            if seal_y and dy < seal_y:
                return side * 0.00028 + 0.00022 * math.sin(y * 1400)
            return side * 0.00028 + 0.00022 * math.sin(x * 1400)
        rx = (dx - seal_x) / (min(lx, ly) * 0.22)
        ry = (dy - seal_y) / (min(lx, ly) * 0.22)
        f = min(1.0, max(0.0, rx)) ** 0.5 * min(1.0, max(0.0, ry)) ** 0.5
        z = side * h / 2 * f
        z += side * wrinkle * f * (math.sin(x * 140 + y * 60 + seed) * 0.6 + _vnoise((x, y, side), 90, seed))
        for cy_ in creases:
            z -= side * 0.0007 * f * math.exp(-((y - cy_) / 0.0018) ** 2)
        return z

    for side in (1, -1):
        for i in range(nu + 1):
            for j in range(nv + 1):
                x, y = (i / nu - 0.5) * lx, (j / nv - 0.5) * ly
                edge = i in (0, nu) or j in (0, nv)
                key = (i, j) if edge else (side, i, j)
                if key not in verts:
                    verts[key] = bm.verts.new((x, y, 0.0 if edge else height(x, y, side)))
    lay = bm.loops.layers.uv.verify()
    for side in (1, -1):
        for i in range(nu):
            for j in range(nv):
                g = lambda a, b: verts.get((a, b)) or verts[(side, a, b)]  # noqa: E731
                idx = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if side < 0:
                    idx = idx[::-1]
                f = bm.faces.new([g(a, b) for a, b in idx])
                f.material_index = mat
                for lp, (a, b) in zip(f.loops, idx):
                    lp[lay].uv = (a / nu if side > 0 else 1 - a / nu, b / nv)


def build_sachet(col):
    bm = bmesh.new()
    pillow(bm, 0.090, 0.092, 0.0065, seal_x=0.0, seal_y=0.0062, wrinkle=0.00018, seed=4, nu=40, nv=40)
    mat = material("Sachet_Print", rough=0.32, image="sachet.png", coat=0.35, spec=0.6)
    return finish("Product_Sachet", bm, [mat], col)


def build_pads(col):
    bm = bmesh.new()
    for k, (x, y, z, rz) in enumerate(((-0.006, -0.004, 0.0, -4), (0.010, 0.006, 0.0066, 9))):
        n = len(bm.verts)
        pillow(bm, 0.064, 0.092, 0.0068, seal_x=0.0035, seal_y=0.0045, wrinkle=0.00012,
               creases=(-0.016, 0.017), seed=k * 5)
        transform_new(bm, n, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, "Z"))
    mat = material("Pad_Wrapper", rough=0.55, image="pad_wrap.png", sheen=0.3, sheen_rough=0.3)
    return finish("Product_Pads", bm, [mat], col)


# -- 5. gift card (gift_card2.jpeg): striped card, watercolour heart

def build_gift_card(col):
    bm = bmesh.new()
    rounded_box(bm, (0.12, 0.08, 0.0007))
    bm.normal_update()
    box_uv(bm, (0.12, 0.08, 0.0007))
    for f in bm.faces:
        f.material_index = 0 if f.normal.z > 0.5 else 1
    mats = [material("GiftCard_Print", rough=0.72, image="gift_card.png"),
            material("Card_Stock", "#fbfaf6", rough=0.8)]
    obj = mesh_object("Product_GiftCard", bm, mats, col)
    bevel(obj, 0.0002, segments=1)
    return obj


# -- 7. plush toys (plushies.jpeg): round fluffy bears, brown / blue / cream

def _ball_z(x, y, R, sy=0.95, sz=0.82):
    q = 1 - (x / R) ** 2 - (y / (R * sy)) ** 2
    return R * sz * math.sqrt(max(0.0, q))


def _bear(bm, c, R, mat, seed):
    cx, cy = c
    fluffy = lambda d, s=seed: 1 + 0.035 * _vnoise(d, 3.5, s) + 0.012 * _vnoise(d, 11, s + 1)  # noqa: E731
    ellipsoid(bm, (cx, cy, 0), (R, R * 0.95, R * 0.82), mat=mat, nu=48, nv=28, bump=fluffy, uvscale=3)
    for sx in (-1, 1):  # ears
        ellipsoid(bm, (cx + sx * 0.66 * R, cy + 0.66 * R, 0.1 * R), (0.25 * R, 0.21 * R, 0.13 * R),
                  mat=mat, nu=18, nv=10, bump=fluffy, uvscale=1)
        ellipsoid(bm, (cx + sx * 0.46 * R, cy - 0.78 * R, 0.25 * R), (0.2 * R, 0.16 * R, 0.14 * R),
                  mat=mat, nu=16, nv=10, bump=fluffy, uvscale=1)  # feet peeking out
    mz = _ball_z(0, -0.2 * R, R) - 0.12 * R
    ellipsoid(bm, (cx, cy - 0.2 * R, mz), (0.34 * R, 0.27 * R, 0.2 * R), mat=mat, nu=24, nv=12, bump=fluffy, uvscale=1)
    nz = mz + 0.2 * R * 0.92
    ellipsoid(bm, (cx, cy - 0.12 * R, nz), (0.1 * R, 0.075 * R, 0.05 * R), mat=3, nu=14, nv=8)
    for sx in (-1, 1):
        ex, ey = sx * 0.33 * R, 0.14 * R
        ellipsoid(bm, (cx + ex, cy + ey, _ball_z(ex, ey, R) - 0.01 * R), (0.06 * R, 0.065 * R, 0.035 * R),
                  mat=3, nu=12, nv=8)
    _arc(bm, (cx, cy - 0.27 * R, nz - 0.006 * R), 0.075 * R, 0.012 * R, 205, 335, mat=3)


def build_plushies(col):
    bm = bmesh.new()
    R = 0.0195
    _bear(bm, (-0.0275, 0.010), R, 0, 3)
    _bear(bm, (0.0275, 0.012), R, 1, 4)
    _bear(bm, (0.0005, -0.0165), R * 0.96, 2, 5)
    fur = dict(rough=0.95, normal="fur_n.png", normal_strength=0.9, sheen=1.0, sheen_rough=0.55)
    mats = [material("Plush_Brown", "#7a4e38", image="fur_brown.png", sheen_tint="#d8b39a", **fur),
            material("Plush_Blue", "#7b9cc0", image="fur_blue.png", sheen_tint="#d3e3f5", **fur),
            material("Plush_Cream", "#f1e9dc", image="fur_cream.png", **fur),
            material("Embroidery_Black", "#1b1614", rough=0.6)]
    return finish("Product_Plushies", bm, mats, col)


# -- 8. hand device (roll_on_wax.jpeg shows a white handpiece with a grey
#       collar, dark nozzle and a yellow label): modelled as photographed

def _prism(bm, x0, x1, a, b, n, cap, mat, nu=48, nv=40, taper=1.0):
    """Superellipse cross-section (half sizes a, b, exponent n) swept along X
    with rounded ends of length `cap`."""
    def fn(u, v):
        x = x0 + (x1 - x0) * v
        d = min(x - x0, x1 - x)
        k = math.sqrt(max(0.0, 1 - ((cap - d) / cap) ** 2)) if d < cap else 1.0
        k *= taper + (1 - taper) * v
        th = u * 2 * math.pi
        c, s = math.cos(th), math.sin(th)
        y = a * k * math.copysign(abs(c) ** (2 / n), c)
        z = b * k * math.copysign(abs(s) ** (2 / n), s)
        return Vector((x, y, z))
    surface(bm, nv, nu, lambda u, v: fn(u, v), wrap_u=True, mat=mat)


def build_device(col):
    bm = bmesh.new()
    a, b, n = 0.021, 0.0118, 4.2
    _prism(bm, -0.050, 0.026, a, b, n, 0.010, mat=0, taper=0.86)     # white handle, wider at the head
    _prism(bm, 0.024, 0.041, a * 0.97, b * 0.97, 5.0, 0.0025, mat=1)  # grey collar
    _prism(bm, 0.039, 0.045, a * 0.78, b * 0.7, 4.0, 0.003, mat=2)    # dark treatment window
    ellipsoid(bm, (0.0325, 0.0, b * 0.97 - 0.0002), (0.0042, 0.0019, 0.0006), mat=4, nu=20, nv=8)  # oval button
    for sy in (-1, 1):  # two small holes below the label
        ellipsoid(bm, (0.014, sy * 0.008, b - 0.0002), (0.0011, 0.0011, 0.0003), mat=2, nu=12, nv=6)
    # dark nozzle on the side of the collar, with a domed tip
    n0 = len(bm.verts)
    cylinder(bm, 0.0056, 0.0085, 0.0, mat=2, segs=28)
    ellipsoid(bm, (0, 0, 0.0085), (0.0056, 0.0056, 0.0022), mat=2, nu=28, nv=8)
    transform_new(bm, n0, Matrix.Translation((0.031, a * 0.9, -0.002)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    # yellow label following the handle's top curvature
    lx0, lx1, ly = -0.031, -0.005, 0.0094
    lay = bm.loops.layers.uv.verify()
    nx, ny = 12, 8
    grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = lx0 + (lx1 - lx0) * i / nx, -ly + 2 * ly * j / ny
            kt = 0.86 + 0.14 * (x + 0.050) / 0.076
            z = b * kt * max(0.0, 1 - abs(y / (a * kt)) ** n) ** (1 / n) + 0.00025
            grid[i, j] = bm.verts.new((x, y, z))
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
            f.material_index = 3
            for lp, (p, q) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[lay].uv = (1 - q / ny, p / nx)
    mats = [material("Plastic_White", "#efeee9", rough=0.38, coat=0.2),
            material("Metal_Satin", "#b8b9b6", rough=0.32, metal=0.85),
            material("Plastic_Black", "#141416", rough=0.25, coat=0.4),
            material("Device_Label", rough=0.45, image="device_label.png"),
            material("Metal_Bright", "#d9dad6", rough=0.2, metal=0.9)]
    return finish("Product_Device", bm, mats, col)


# -- 9. wax / balm tins (scented_candles2.jpeg): aluminium screw-top tins

def lathe(bm, profile, mat=0, segs=72, ripple=None):
    """Revolve [(r, z), ...] around Z. ripple(theta, z) -> radial offset."""
    def fn(u, v):
        th = u * 2 * math.pi
        t = v * (len(profile) - 1)
        i = min(int(t), len(profile) - 2)
        f = t - i
        r = profile[i][0] * (1 - f) + profile[i + 1][0] * f
        z = profile[i][1] * (1 - f) + profile[i + 1][1] * f
        if ripple:
            r += ripple(th, z)
        return Vector((r * math.cos(th), r * math.sin(th), z))
    return surface(bm, segs, (len(profile) - 1) * 2, fn, wrap_u=True, mat=mat)


def _tin_cup(bm, wax_mat, R=0.0215):
    thread = lambda th, z: 0.00022 * max(0.0, math.sin((z - 0.0085) / 0.0012 * math.pi)) if 0.0085 < z < 0.0118 else 0.0  # noqa: E731
    lathe(bm, [(0.0, 0.0), (R - 0.0015, 0.0), (R, 0.0012), (R, 0.0120), (R - 0.0003, 0.0126),
               (R - 0.0008, 0.0124), (R - 0.0008, 0.0098)], mat=0, ripple=thread)
    lathe(bm, [(R - 0.0008, 0.0098), (R - 0.0035, 0.0101), (0.0, 0.0103)], mat=wax_mat, segs=72)


def _tin_lid(bm, R=0.0222, h=0.0088):
    knurl = lambda th, z: 0.00028 * (1 if math.sin(th * 120) > 0 else -1) * 0.5 if 0.0015 < z < h - 0.0015 else 0.0  # noqa: E731
    lathe(bm, [(R - 0.0006, 0.0), (R, 0.0006), (R + 0.0002, 0.0015), (R + 0.0002, h - 0.0015), (R, h - 0.0005),
               (R - 0.0012, h), (0.0172, h), (0.0168, h + 0.0004), (0.0, h + 0.0004)],
          mat=0, segs=120, ripple=knurl)
    # lid underside, so an inverted lid reads as a shallow dish
    lathe(bm, [(R - 0.0006, 0.0), (R - 0.0008, h - 0.0006), (0.0, h - 0.0006)], mat=0, segs=120)


def build_tins(col):
    bm = bmesh.new()
    # Closed tin: cup with its lid screwed on.
    n = len(bm.verts)
    _tin_cup(bm, 2)
    n2 = len(bm.verts)
    _tin_lid(bm)
    transform_new(bm, n2, Matrix.Translation((0, 0, 0.0108)))
    transform_new(bm, n, Matrix.Translation((-0.0235, 0.0, 0.0)))
    # Open tin resting tilted on its upturned lid, showing the rose wax.
    n = len(bm.verts)
    _tin_lid(bm)
    transform_new(bm, n, Matrix.Translation((0.0235, 0.0, 0.0094)) @ Matrix.Rotation(math.pi, 4, "X"))
    n = len(bm.verts)
    _tin_cup(bm, 1)
    transform_new(bm, n, Matrix.Translation((0.0235, -0.002, 0.0068)) @ Matrix.Rotation(math.radians(-14), 4, "X"))
    mats = [material("Aluminium", "#d5d6d4", rough=0.27, metal=1.0),
            material("Wax_Rose", "#c95a70", rough=0.3, coat=0.35, spec=0.7, sheen=0.4, sheen_tint="#ffd6de"),
            material("Wax_Gold", "#b98a4e", rough=0.35, coat=0.3)]
    return finish("Product_Tins", bm, mats, col)


# -- 10. satin scrunchies (scrunchies.jpeg): gathered satin rings

def _scrunchie(bm, c, R, r, seed, mat, tilt):
    """Gathered satin: soft puffs between crease lines that spiral a little
    around the tube, plus a few large lumps so no two scrunchies match."""
    rnd = random.Random(seed)
    N = rnd.choice((9, 10, 11))
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]

    def fn(u, v):
        th, a = u * 2 * math.pi, v * 2 * math.pi
        tw = th + 0.06 * math.sin(3 * th + ph[0]) + 0.04 * math.sin(5 * th + ph[1])
        fold = abs(math.sin(0.5 * N * tw + 0.45 * a + 0.8 * math.sin(a + ph[2])))  # creases at 0
        lump = _vnoise((math.cos(th), math.sin(th), seed), 1.3, ph[3])
        rr = r * (0.9 + 0.16 * fold ** 0.6 + 0.12 * lump
                  + 0.04 * _vnoise((math.cos(th) * 3, math.sin(th) * 3, a), 1.0, ph[4]))
        rr *= 1 + 0.12 * math.cos(a)                                     # fuller outside
        ring = R + rr * math.cos(a)
        z = rr * math.sin(a) * 0.74
        return Vector((ring * math.cos(th), ring * math.sin(th), z))

    n0 = len(bm.verts)
    surface(bm, 150, 26, fn, wrap_u=True, mat=mat)
    # the tube closes around `a`: weld() joins v = 0 and v = 1
    transform_new(bm, n0, Matrix.Translation((c[0], c[1], c[2])) @ Matrix.Rotation(math.radians(tilt), 4, "X"))


def build_scrunchies(col):
    bm = bmesh.new()
    _scrunchie(bm, (-0.019, 0.010, 0.0), 0.0195, 0.0135, 1, 0, 0)
    _scrunchie(bm, (0.019, 0.012, 0.0095), 0.0195, 0.0135, 2, 1, 7)
    _scrunchie(bm, (0.0, -0.014, 0.0175), 0.0195, 0.0135, 3, 2, -6)
    satin = dict(rough=0.26, spec=0.85, sheen=0.55, sheen_rough=0.25, coat=0.15)
    mats = [material("Satin_Rose", "#c48c80", sheen_tint="#ffe4dc", **satin),
            material("Satin_Champagne", "#e3c4a8", sheen_tint="#fff3e6", **satin),
            material("Satin_Taupe", "#8a6b5e", sheen_tint="#e2c8bc", **satin)]
    return finish("Product_Scrunchies", bm, mats, col)


def build_products(col):
    return {o.name: o for o in (
        build_gift_card(col), build_sachet(col), build_stickers(col), build_pads(col),
        build_cookies(col), build_socks(col), build_plushies(col), build_device(col),
        build_tins(col), build_scrunchies(col),
    )}


# In-box layout: centre x, y and the z the product rests on (its bottom), plus
# a turn about Z; then the hero composition (centre, rotation in degrees) on
# an arc around the open box. Interior is about 30 x 22 cm.
PLAN = {
    #                     in box (x, y, bottom)   rz    hero position              hero rotation
    "Product_GiftCard":   ((0.000, -0.010, 0.0742), -6, (-0.085, -0.000, 0.409), (76, 0, 4)),
    "Product_Stickers":   ((-0.100, 0.046, 0.0322), -6, (0.085, -0.000, 0.409), (76, 0, -6)),
    # left of the box: things packed on the left and in the middle front
    "Product_Sachet":     ((-0.101, 0.060, 0.0245), 3, (-0.236, -0.020, 0.364), (74, 6, 12)),
    "Product_Pads":       ((-0.100, -0.056, 0.0235), -2, (-0.332, -0.040, 0.285), (70, 4, 16)),
    "Product_Socks":      ((0.002, -0.060, 0.0235), 90, (-0.352, -0.060, 0.190), (66, 0, 8)),
    "Product_Tins":       ((0.000, 0.030, 0.0235), 0, (-0.291, -0.080, 0.100), (38, 0, 10)),
    # right of the box: things packed on the right and middle back
    "Product_Device":     ((0.000, 0.082, 0.0235), 0, (0.236, -0.020, 0.364), (52, -8, -16)),
    "Product_Scrunchies": ((0.099, -0.010, 0.0235), 8, (0.332, -0.040, 0.285), (60, -6, -12)),
    "Product_Plushies":   ((0.099, 0.077, 0.0235), 0, (0.352, -0.060, 0.190), (62, 0, -10)),
    "Product_Cookies":    ((0.099, -0.085, 0.0235), 0, (0.291, -0.080, 0.100), (56, 0, -8)),
}
# Rise order: top of the pile first, alternating sides of the arc.
RISE = ["Product_Stickers", "Product_Pads", "Product_Scrunchies", "Product_Sachet", "Product_Plushies",
        "Product_Socks", "Product_Device", "Product_Tins", "Product_Cookies"]


# --------------------------------------------------------------- animation

def key(obj, frame, loc=None, rot=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if rot is not None:
        obj.rotation_euler = [math.radians(a) for a in rot]
        obj.keyframe_insert("rotation_euler", frame=frame)


def _in_box(obj, plan):
    (x, y, bottom), rz = plan[0], plan[1]
    if obj.name == "Product_GiftCard":
        return (x, y, bottom)
    return (x, y, bottom + obj.dimensions.z / 2)


def animate_products(P):
    bpy.context.view_layer.update()
    starts = {name: _in_box(P[name], PLAN[name]) for name in PLAN}
    for name, (_, rz, final, frot) in PLAN.items():
        P[name].location = starts[name]
        P[name].rotation_euler = (0, 0, math.radians(rz))

    card = P["Product_GiftCard"]
    s, rz, f, fr = starts["Product_GiftCard"], PLAN["Product_GiftCard"][1], PLAN["Product_GiftCard"][2], PLAN["Product_GiftCard"][3]
    key(card, 150, s, (0, 0, rz))
    key(card, 168, (0.0, -0.03, 0.21), (40, 0, rz * 0.4))
    key(card, 190, f, fr)
    key(card, END, (f[0], f[1], f[2] + 0.004), fr)

    first, stagger, dur = 192, 5, 42
    for k, name in enumerate(RISE):
        obj = P[name]
        start, (_, rz, final, frot) = starts[name], PLAN[name]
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
