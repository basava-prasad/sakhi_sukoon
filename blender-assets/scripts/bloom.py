"""The Bloom: a handcrafted paper peony that opens out of the gift box.

A layer on top of sakhi_box_realistic. The box, lid, tissue, crinkle, camera,
lights and every existing keyframe are left alone. The ten Product_* objects are
moved to the PRODUCTS_ARCHIVE collection (hidden, animation kept) for rollback.

Every petal is one surface driven by an openness value 0..1, so a still at any
stage is exactly a pose of the flower that will be animated.

    still(name)   pose the approved stills: bud, half, full
    animate()     the moving flower (morph targets), card and loose petals
    export()      models/sakhi_box_bloom.glb, with the paper's soft translucency

    blender -b models/sakhi_box_realistic.blend -P scripts/bloom.py -- [--overwrite]
"""

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

TEX = HERE.parent / "textures" / "bloom"
NU, NV = 26, 22
CENTRE = (0.0, -0.020)


def lin(h):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v], 1.0)


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mixf(a, b, t):
    return a + (b - a) * t


# --------------------------------------------------------------- the flower

# count, length, width, base radius, base height,
# open angles from the stem (deg): base, waist, lip; ruffle (m); paper
RINGS = [
    (7, 0.140, 0.126, 0.014, 0.000, (92, 62, 88), 0.0040, "outer"),
    (7, 0.126, 0.110, 0.012, 0.004, (82, 44, 74), 0.0042, "outer"),
    (7, 0.108, 0.094, 0.011, 0.007, (70, 28, 60), 0.0042, "mid"),
    (6, 0.088, 0.078, 0.010, 0.009, (62, 20, 44), 0.0036, "mid"),
    (6, 0.068, 0.066, 0.012, 0.010, (66, 22, 40), 0.0030, "inner"),
    (5, 0.050, 0.054, 0.014, 0.011, (70, 26, 38), 0.0024, "inner"),
    # Guard petals: a wide, flat skirt under the flower, cut to the rectangular box.
    (10, 0.144, 0.128, 0.013, -0.003, (95, 88, 76), 0.0034, "outer"),
]
GUARD = 6
CARD_SIDE = math.radians(-136)   # the card stands front left, where the key light falls


class Petal:
    def __init__(self, ring, k, rnd):
        n, L, W, r0, z0, ang, ruffle, self.paper = RINGS[ring]
        self.ring, self.k = ring, k
        self.L, self.W = L * rnd.uniform(0.94, 1.06), W * rnd.uniform(0.94, 1.06)
        self.r0, self.z0 = r0, z0
        self.bud = L * (1 - 0.035 * (ring % GUARD))   # closed petals share one size, so the bud is a smooth shell
        self.phi = 2 * math.pi * (k + 0.5 * (ring % 2)) / n + rnd.uniform(-0.09, 0.09) + ring * 0.21
        self.ang = [a + rnd.uniform(-5, 5) for a in ang]
        # Petals respect the box: the front ones stay above the printed panel, the
        # back ones clear the lid logo, and those behind the card stand up.
        front, back = max(0.0, -math.sin(self.phi)), max(0.0, math.sin(self.phi))
        d = (self.phi - CARD_SIDE + math.pi) % (2 * math.pi) - math.pi
        by_card = math.exp(-(d / math.radians(41)) ** 2)
        outer = max(0.0, 1 - ring / 3.0)
        lift = 1 - outer * (0.28 * front ** 2 + 0.70 * by_card)
        self.ang = [a * lift for a in self.ang]
        self.L *= 1 - outer * (0.02 * front ** 2 + 0.30 * back ** 2 + 0.48 * by_card)
        # The box is wider than deep, so the side petals reach further.
        self.L *= 1 + 0.10 * outer * math.cos(self.phi) ** 2 * (1 - 0.6 * by_card)
        self.L *= 1 - 0.17 * back ** 3 * (ring in (1, 2, 3))      # keep the lid logo in view
        if ring == GUARD:
            # Cut to fit inside the walls, its width included; shorter behind the card.
            c, sn, half = abs(math.cos(self.phi)), math.sin(self.phi), 0.62 * self.W / 2
            card_here = sn < 0 and math.cos(self.phi) < 0.25
            depth = 0.124 if sn > 0 else (0.074 if card_here else 0.088)
            reach = min((0.143 / 1.09 - half * abs(sn)) / max(c, 1e-3), (depth / 1.09 - half * c) / max(abs(sn), 1e-3))
            self.ang = [a + rnd.uniform(-2, 2) for a in ang]
            self.L = min(reach, 0.150) - r0
        self.budW, self.W = self.W, self.W * (1.0 if ring == GUARD else 1 + 0.34 * outer * (1 - 0.5 * by_card))
        self.ruffle = ruffle
        self.ph = [rnd.uniform(0, 6.28) for _ in range(6)]
        self.waves = rnd.uniform(2.1, 3.0)
        self.notch = rnd.uniform(-0.2, 0.2)
        self.curl = rnd.uniform(0.75, 1.25)
        self.twist = rnd.uniform(-0.10, 0.10)
        # Outer rings lead; neighbours follow one another around the ring.
        self.delay = (ring % GUARD) * 0.175 + 0.10 * ((k * 3) % n) / n

        # Bud profile: an egg. Solve the sweep so each petal tip meets at the crown.
        lo, hi = 120.0, 260.0
        for _ in range(30):
            self.sweep = (lo + hi) / 2
            end = self.r0 + sum(math.sin(math.radians(76 - self.sweep * j / NV)) for j in range(NV)) * self.bud / NV
            lo, hi = (self.sweep, hi) if end > -0.009 else (lo, self.sweep)

    def openness(self, stage):
        return smooth(0, 1, (stage * 1.92 - self.delay) / 0.92)

    def points(self, stage, nu=NU, nv=NV):
        return self.pose(self.openness(stage), nu, nv)

    def pose(self, t, nu=NU, nv=NV):
        L, W = mixf(self.bud, self.L, t), mixf(self.budW, self.W, t)
        ds = 1 / nv
        # centreline in the (radius, height) plane
        r, z = self.r0, self.z0
        line = []
        for j in range(nv + 1):
            s = j * ds
            shut = math.radians(76 - self.sweep * s)                 # wraps a globe
            a0, a1, a2 = (math.radians(a) for a in self.ang)
            wide = (1 - s) ** 2 * a0 + 2 * s * (1 - s) * (2 * a1 - 0.5 * (a0 + a2)) + s * s * a2
            wide += math.radians(46) * self.curl * smooth(0.74, 1.0, s) ** 1.5   # rolled lip
            th = mixf(shut, wide, t)
            line.append((r, z, th))
            r = max(mixf(-0.012, 0.0012, t), r + math.sin(th) * L * ds)
            z += math.cos(th) * L * ds
        out = []
        for j, (r, z, th) in enumerate(line):
            s = j * ds
            # fan shape: narrow claw, full shoulders
            half = W * 0.5 * (0.20 + 0.80 * smooth(-0.12, 0.78, s)) * (1 - 0.10 * smooth(0.8, 1, s))
            rho = mixf(max(abs(r) * 1.02, 0.012), W * (0.62 + 0.25 * s), t ** 0.7)
            for i in range(nu + 1):
                u = 2 * i / nu - 1
                # rounded, softly notched lip: pull rows back near the corners
                back = L * smooth(0.45, 1, s) * (
                    0.19 * abs(u) ** 3.0 + 0.035 * math.exp(-((u - self.notch) / 0.16) ** 2)
                    + 0.007 * math.sin(5 * u + self.ph[0]))
                a = max(-1.35, min(1.35, half * u / rho))
                across, inward = rho * math.sin(a), rho * (1 - math.cos(a))
                edge = max(smooth(0.60, 1, abs(u)) * smooth(0.22, 0.6, s), smooth(0.80, 1, s))
                live = mixf(0.35, 1.0, t)
                wave = self.ruffle * live * smooth(0.25, 1.0, s) * (
                    math.sin(u * self.waves * math.pi + self.ph[1]) * (0.35 + 0.65 * abs(u))
                    + 0.45 * math.sin(u * 7.3 + 5 * s + self.ph[2]))
                wave += 0.0011 * math.sin(11 * s + 4 * u + self.ph[3])
                side_curl = -0.0085 * self.curl * t * smooth(0.62, 1, abs(u)) ** 1.6 * smooth(0.25, 0.7, s)
                nrm = inward + wave * (0.5 + edge) * mixf(0.12, 1, t) + side_curl
                nrm -= 0.0036 * u * (1 - t) * smooth(0.0, 0.10, s)     # bud petals overlap in a spiral
                nr, nz = -math.cos(th), math.sin(th)                 # concave side
                tr, tz = math.sin(th), math.cos(th)
                rr = r + nr * nrm - tr * back
                zz = z + nz * nrm - tz * back
                x = across + self.twist * s * half
                c, sn = math.cos(self.phi), math.sin(self.phi)
                out.append(Vector((rr * c - x * sn, rr * sn + x * c, zz)))
        return out


def _grid(me_verts, faces, uvs, mats, pts, nu, nv, mat, uv=None):
    base = len(me_verts)
    me_verts += pts
    for j in range(nv):
        for i in range(nu):
            a = base + j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
            q = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
            uvs += [uv(*p) for p in q] if uv else q
            mats.append(mat)


def _object(name, verts, faces, uvs, mat_idx, materials, col):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    for i, p in enumerate(uvs):
        layer.uv[i].vector = p
    for m in materials:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mat_idx)
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


# ---------------------------------------------------------------- materials

def paper(name, tint, translucent, normal=0.8, image="petal.png"):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    p.inputs["Roughness"].default_value = 0.82
    p.inputs["Specular IOR Level"].default_value = 0.28
    color = None
    if image:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(TEX / image), check_existing=True)
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        fac = next(s for s in mul.inputs if s.name == "Factor" and s.type == "VALUE")
        a, b = [s for s in mul.inputs if s.type == "RGBA"]
        res = next(s for s in mul.outputs if s.type == "RGBA")
        fac.default_value = 1.0
        b.default_value = lin(tint)
        nt.links.new(t.outputs["Color"], a)
        nt.links.new(res, p.inputs["Base Color"])
        color = res
    else:
        p.inputs["Base Color"].default_value = lin(tint)
    nm = None
    if normal:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(str(TEX / "petal_n.png"), check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    if translucent:
        tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = translucent
        if color:
            nt.links.new(color, tl.inputs["Color"])
        else:
            tl.inputs["Color"].default_value = lin(tint)
        if nm:
            nt.links.new(nm.outputs["Normal"], tl.inputs["Normal"])
        nt.links.new(p.outputs[0], mix.inputs[1])
        nt.links.new(tl.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


# -------------------------------------------------------------------- parts

def build_petals(col, stage, parent):
    rnd = random.Random(19)
    papers = {"outer": paper("Bloom_Outer", "#ffffff", 0.46),
              "mid": paper("Bloom_Mid", "#fdf0ea", 0.44),
              "inner": paper("Bloom_Inner", "#fff3e4", 0.46)}
    n = 0
    for ring, spec in enumerate(RINGS):
        for k in range(spec[0]):
            p = Petal(ring, k, rnd)
            v, f, uv, mi = [], [], [], []
            _grid(v, f, uv, mi, p.points(stage), NU, NV, 0)
            o = _object(f"Bloom_Petal_{ring}{k}", v, f, uv, mi, [papers[p.paper]], col)
            o.parent = parent
            n += 1
    return n


def centre_geometry(t):
    """Cream heart: rows of fine cut-paper stamens around a small folded core."""
    rnd = random.Random(5)
    v, f, uv, mi = [], [], [], []
    seg = 5
    for count, rad, h, lean, tip in ((20, 0.003, 0.029, 8, 1), (34, 0.006, 0.034, 17, 1), (46, 0.0095, 0.037, 28, 1), (54, 0.0125, 0.035, 40, 1), (54, 0.0145, 0.030, 54, 1)):
        for k in range(count):
            phi = 2 * math.pi * k / count + rnd.uniform(-0.12, 0.12)
            hh, w = h * rnd.uniform(0.80, 1.14) * mixf(0.62, 1, t), rnd.uniform(0.00055, 0.00085)
            le = math.radians(mixf(-6, lean + rnd.uniform(-7, 7), t))
            curl = math.radians(rnd.uniform(10, 46)) * mixf(0.3, 1, t)
            c, s = math.cos(phi), math.sin(phi)
            r, z, pts = rad * mixf(0.75, 1, t), 0.012, []
            for j in range(seg + 1):
                q = j / seg
                a = le + curl * q * q
                # slim filament ending in a small flattened anther
                ww = w * (0.55 + 0.35 * q) * (1.9 if (tip and q > 0.8) else 1)
                for sd in (-1, 0, 1):
                    rr = r + (0 if sd else 0.0005)
                    pts.append(Vector((rr * c - sd * ww * s, rr * s + sd * ww * c, z)))
                r += math.sin(a) * hh / seg
                z += math.cos(a) * hh / seg
            base = len(v)
            v += pts
            for j in range(seg):
                for i in range(2):
                    a = base + j * 3 + i
                    f.append((a, a + 1, a + 4, a + 3))
                    uv += [(0, 0)] * 4
                    mi.append(1 if (tip and j == seg - 1) else 0)
    return v, f, uv, mi


def build_centre(col, t, parent):
    v, f, uv, mi = centre_geometry(t)
    mats = [paper("Bloom_Stamen", "#fdf0d6", 0.40, normal=0, image=None),
            paper("Bloom_Anther", "#f3d9a8", 0.20, normal=0, image=None)]
    o = _object("Bloom_Centre", v, f, uv, mi, mats, col)
    o.parent = parent
    return o


def build_card(col):
    w, h, d = 0.090, 0.060, 0.0006
    nx = 10
    v, f, uv, mi = [], [], [], []
    bow = lambda x: 0.0016 * (2 * x / w) ** 2   # barely bowed cotton stock  # noqa: E731
    for face, (off, flip) in enumerate(((-d / 2, False), (d / 2, True))):
        pts = [Vector((-w / 2 + w * i / nx, off + bow(-w / 2 + w * i / nx), h * j)) for j in (0, 1) for i in range(nx + 1)]
        base = len(v)
        v += pts
        for i in range(nx):
            q = (base + i, base + i + 1, base + nx + 2 + i, base + nx + 1 + i)
            t = [(i / nx, 0), ((i + 1) / nx, 0), ((i + 1) / nx, 1), (i / nx, 1)]
            f.append(q[::-1] if flip else q)
            uv += t[::-1] if flip else t
            mi.append(1 if flip else 0)
    n = 2 * (nx + 1)
    rim = list(range(nx + 1)) + list(range(2 * nx + 1, nx, -1))
    for a, b in zip(rim, rim[1:] + rim[:1]):
        f.append((b, a, a + n, b + n))
        uv += [(0, 0)] * 4
        mi.append(1)
    front = paper("Bloom_Card", "#ffffff", 0, normal=0, image="bloom_card.png")
    back = paper("Bloom_CardStock", "#fbf5ed", 0, normal=0, image=None)
    o = _object("Bloom_Card", v, f, uv, mi, [front, back], col)
    o.data.shade_flat()
    return o


def build_loose(col, poses):
    """Fallen petals: small, already curled, resting or drifting."""
    rnd = random.Random(44)
    mat = bpy.data.materials["Bloom_Outer"]
    for k, (loc, rot, size) in enumerate(poses):
        L, W = 0.050 * size, 0.040 * size
        ph = rnd.uniform(0, 6.28)
        pts = []
        for j in range(11):
            s = j / 10
            half = W / 2 * (0.22 + 0.78 * smooth(-0.1, 0.65, s)) * (1 - 0.25 * smooth(0.75, 1, s))
            for i in range(11):
                u = i / 5 - 1
                x = half * u
                y = L * (s - 0.5) - L * 0.22 * abs(u) ** 2.6 * smooth(0.4, 1, s)
                z = 0.0085 * size * (u * u * 0.75 + (2 * s - 1) ** 2 * 0.7) + 0.0016 * math.sin(4 * u + 5 * s + ph) * s
                z += 0.004 * size * smooth(0.75, 1, s) ** 2
                pts.append(Vector((x, y, z)))
        v, f, uv, mi = [], [], [], []
        _grid(v, f, uv, mi, pts, 10, 10, 0)
        o = _object(f"Bloom_Loose_{k}", v, f, uv, mi, [mat], col)
        o.rotation_euler = [math.radians(a) for a in rot]
        o.location = loc


# -------------------------------------------------------------------- stage

def archive_products():
    web = bpy.data.collections["WEB"]
    arc = bpy.data.collections.get("PRODUCTS_ARCHIVE") or bpy.data.collections.new("PRODUCTS_ARCHIVE")
    if arc.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(arc)
    for o in [o for o in web.objects if o.name.startswith("Product_")]:
        arc.objects.link(o)
        web.objects.unlink(o)
    arc.hide_render = arc.hide_viewport = True
    return len(arc.objects)


def clear():
    for o in [o for o in bpy.data.objects if o.name.startswith("Bloom_")]:
        d = o.data
        bpy.data.objects.remove(o)
        if d and d.users == 0:
            bpy.data.meshes.remove(d)


# stage name: frame, flower openness, stem height, nod towards camera, card pose, loose petals
STAGES = {
    "bud": dict(frame=185, open=0.23, z=0.036, nod=6, card=None, loose=[]),
    "half": dict(frame=230, open=0.50, z=0.054, nod=15, card=((-0.092, -0.104, 0.048), (-12, -4, -9)),
                 loose=[((-0.212, -0.05, 0.168), (38, 24, 60), 1.0), ((0.222, 0.00, 0.225), (-30, 40, 200), 0.9),
                        ((0.262, -0.09, 0.095), (50, -25, 130), 0.8)]),
    "full": dict(frame=300, open=1.0, z=0.066, nod=24, card=((-0.096, -0.109, 0.072), (-12, -4, -9)),
                 loose=[((-0.275, -0.110, 0.001), (3, 0, 62), 1.1), ((-0.222, -0.190, 0.001), (2, 2, 330), 0.75),
                        ((0.270, -0.135, 0.001), (0, 3, 118), 1.1), ((0.345, -0.045, 0.001), (3, 3, 250), 0.85),
                        ((0.222, -0.205, 0.001), (4, 0, 20), 0.7)]),
}


def still(name):
    st = STAGES[name]
    sc = bpy.context.scene
    col = bpy.data.collections.get("BLOOM") or bpy.data.collections.new("BLOOM")
    if col.name not in sc.collection.children:
        sc.collection.children.link(col)
    clear()
    archive_products()
    stem = bpy.data.objects.new("Bloom_Stem", None)
    stem.empty_display_size = 0.02
    col.objects.link(stem)
    stem.location = (*CENTRE, st["z"])
    stem.rotation_euler = (math.radians(st["nod"]), 0, 0)
    n = build_petals(col, st["open"], stem)
    build_centre(col, smooth(0.25, 1.0, st["open"]), stem)
    if st["card"]:
        card = build_card(col)
        card.location = st["card"][0]
        card.rotation_euler = [math.radians(a) for a in st["card"][1]]
    build_loose(col, st["loose"])
    sc.frame_set(st["frame"])
    tris = sum(2 * len(o.data.polygons) for o in col.objects if o.type == "MESH")
    print(f"BLOOM {name}: frame {st['frame']}, {n} petals, {tris} triangles")
    clashes()


def clashes():
    """Faces of the bloom that cut through the card, box, lid or tissue."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def tree(o):
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        pts = [o.matrix_world @ v.co for v in me.vertices]
        # contact hidden beneath the crinkle bed does not count
        low = [i for i, q in enumerate(pts) if q.z < 0.022] if o.name.startswith("Bloom") else []
        cut = set(low)
        seen = [tuple(p.vertices) for p in me.polygons if not cut.intersection(p.vertices)]
        t = BVHTree.FromPolygons(pts, seen) if seen else None
        e.to_mesh_clear()
        return t
    bloom = [o for o in bpy.data.collections["BLOOM"].objects if o.type == "MESH"]
    solid = [o for o in bpy.data.collections["WEB"].objects if o.type == "MESH" and not o.name.startswith("Crinkle")]
    card = [o for o in bloom if o.name == "Bloom_Card"]
    petals = [(o, t) for o, t in ((o, tree(o)) for o in bloom if o.name != "Bloom_Card") if t]
    hits = []
    for b in solid + card:
        tb = tree(b)
        if tb is None:
            continue
        own = tree(card[0]) if card and b is not card[0] else None
        for o, t in petals + ([(card[0], own)] if own else []):
            n = len(t.overlap(tb))
            if n:
                hits.append(f"{o.name}x{b.name}:{n}")
    low = min(((o.matrix_world @ Vector(c)).z, o.name) for o in bloom for c in o.evaluated_get(dg).bound_box)
    if low[0] < 0:
        hits.append(f"below the floor: {low[1]} {low[0]:.4f}")
    print("BLOOM clashes:", bpy.context.scene.frame_current, hits or "none")
    return hits


# ---------------------------------------------------------------- animation

WEB_NU, WEB_NV = 20, 16
KNOTS = [0.0, 0.25, 0.5, 0.75, 1.0]
FIRST, STEP = 166, 2
END = 300


def curve(keys):
    """Monotone cubic through (frame, value) keys; flat outside them."""
    xs, ys = [float(k[0]) for k in keys], [float(k[1]) for k in keys]
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = next(k for k in range(n - 1) if x <= xs[k + 1])
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
                + (3 * t2 - 2 * t3) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])
    return f


# The approved stills sit at frames 185, 230 and 300. While the tissue is still
# closed the bud nests low in the crinkle paper, then swells up through it.
OPEN = curve([(173, 0.08), (186, 0.24), (206, 0.43), (230, 0.58), (288, 1.0)])
STEM_Z = curve([(173, 0.004), (193, 0.040), (210, 0.060), (230, 0.067), (290, 0.072)])
STEM_S = curve([(173, 0.60), (193, 1.06), (230, 1.07), (290, 1.09)])
NOD = curve([(168, 3), (185, 6), (230, 11), (292, 16)])
# The site's floor is see-through, so nothing may wait below the box: the card
# stands tucked behind the front wall, out of sight, and slides straight up.
CARD_Z = curve([(200, 0.0055), (230, 0.052), (276, 0.074)])
CARD_TILT = curve([(206, 0), (244, -7)])
CARD_TURN = curve([(208, 0), (246, -9)])
CARD_Y = curve([(200, -0.1145), (232, -0.1095)])

# Loose petals leave the heart of the flower, drift out and settle on the table.
# mesh size, then (frame, position, rotation); the first key is hidden in the heart.
LOOSE = [
    (1.10, [(196, (-0.004, -0.010, 0.040), (10, 10, 20)), (213, (-0.105, -0.025, 0.185), (30, 40, 45)),
            (230, (-0.212, -0.050, 0.168), (38, 24, 60)), (252, (-0.262, -0.085, 0.066), (-16, -18, 70)),
            (271, (-0.275, -0.110, 0.0034), (3, 0, 62))], 0.91),
    (0.75, [(236, (-0.004, -0.014, 0.085), (0, 10, 280)), (252, (-0.095, -0.120, 0.200), (34, -26, 300)),
            (269, (-0.185, -0.180, 0.085), (-22, 24, 318)), (284, (-0.222, -0.190, 0.0034), (2, 2, 330))], 1),
    (1.10, [(204, (0.004, -0.010, 0.040), (0, 0, 80)), (217, (0.130, -0.055, 0.170), (20, -35, 105)),
            (230, (0.262, -0.090, 0.095), (50, -25, 130)), (247, (0.268, -0.125, 0.030), (-12, 14, 124)),
            (258, (0.270, -0.135, 0.0034), (0, 3, 118))], 0.73),
    (0.85, [(199, (0.004, -0.006, 0.040), (0, 10, 160)), (214, (0.115, -0.010, 0.215), (-20, 20, 182)),
            (230, (0.222, 0.000, 0.225), (-30, 40, 200)), (256, (0.318, -0.028, 0.092), (22, -20, 228)),
            (278, (0.345, -0.045, 0.0034), (3, 3, 250))], 1),
    (0.70, [(242, (0.004, -0.014, 0.085), (0, 0, 0)), (257, (0.100, -0.130, 0.195), (-30, 24, 8)),
            (275, (0.190, -0.192, 0.080), (24, -20, 14)), (290, (0.222, -0.205, 0.0034), (4, 0, 20))], 1),
]


def morph_weights(t):
    """Catmull-Rom weights over KNOTS: smooth speed, no shrinking between poses."""
    n = len(KNOTS)
    x = max(0.0, min(1.0, t)) * (n - 1)
    i = min(int(x), n - 2)
    u = x - i
    c = [0.5 * (-u + 2 * u * u - u ** 3), 0.5 * (2 - 5 * u * u + 3 * u ** 3),
         0.5 * (u + 4 * u * u - 3 * u ** 3), 0.5 * (u ** 3 - u * u)]
    w = [0.0] * n
    for k, v in zip(range(i - 1, i + 3), c):
        if k < 0:            # mirror the end pose: P(-1) = 2 P0 - P1
            w[0] += 2 * v
            w[1] -= v
        elif k >= n:
            w[n - 1] += 2 * v
            w[n - 2] -= v
        else:
            w[k] += v
    return w


def frames():
    return list(range(FIRST, END, STEP)) + [END]


def bake(owner, path, values, index=-1):
    """Linear keys from sampled values; runs of equal values are skipped."""
    fs = frames()
    for i, (f, v) in enumerate(zip(fs, values)):
        if 0 < i < len(fs) - 1 and abs(values[i - 1] - v) < 1e-6 and abs(values[i + 1] - v) < 1e-6:
            continue
        if index >= 0:
            getattr(owner, path)[index] = v
        else:
            setattr(owner, path, v)
        owner.keyframe_insert(path, index=index, frame=f)


def linear(idblock):
    for layer in idblock.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = "LINEAR"


def add_poses(o, poses, openness):
    """Shape keys for poses[1:] and weights from openness(frame)."""
    o.shape_key_add(name="Basis", from_mix=False)
    blocks = []
    for k, pts in enumerate(poses[1:], 1):
        kb = o.shape_key_add(name=f"Open_{k}", from_mix=False)
        kb.slider_min, kb.slider_max = -1, 2
        kb.data.foreach_set("co", [c for p in pts for c in p])
        blocks.append(kb)
    ws = [morph_weights(openness(f)) for f in frames()]
    for k, kb in enumerate(blocks, 1):
        bake(kb, "value", [w[k] for w in ws])
    linear(o.data.shape_keys)


def animate():
    sc = bpy.context.scene
    col = bpy.data.collections.get("BLOOM") or bpy.data.collections.new("BLOOM")
    web = bpy.data.collections["WEB"]
    if col.name in sc.collection.children:
        sc.collection.children.unlink(col)
    if col.name not in web.children:
        web.children.link(col)
    clear()
    archive_products()

    stem = bpy.data.objects.new("Bloom_Stem", None)
    stem.empty_display_size = 0.02
    col.objects.link(stem)
    stem.location = (*CENTRE, STEM_Z(1))
    bake(stem, "location", [STEM_Z(f) for f in frames()], 2)
    for a in range(3):
        stem.scale[a] = STEM_S(1)
        bake(stem, "scale", [STEM_S(f) for f in frames()], a)
    bake(stem, "rotation_euler", [math.radians(NOD(f)) for f in frames()], 0)
    linear(stem)

    rnd = random.Random(19)
    papers = {"outer": paper("Bloom_Outer", "#ffffff", 0.46), "mid": paper("Bloom_Mid", "#fdf0ea", 0.44),
              "inner": paper("Bloom_Inner", "#fff3e4", 0.46)}
    for ring, spec in enumerate(RINGS):
        for k in range(spec[0]):
            p = Petal(ring, k, rnd)
            nu, nv = (14, 12) if ring in (4, 5) else (WEB_NU, WEB_NV)     # small heart petals need less
            poses = [p.pose(t, nu, nv) for t in KNOTS]
            v, f, uv, mi = [], [], [], []
            _grid(v, f, uv, mi, poses[0], nu, nv, 0)
            o = _object(f"Bloom_Petal_{ring}{k}", v, f, uv, mi, [papers[p.paper]], col)
            o.parent = stem
            add_poses(o, poses, lambda fr, p=p: p.openness(OPEN(fr)))
    centre = build_centre(col, 0.0, stem)
    add_poses(centre, [centre_geometry(t)[0] for t in KNOTS], lambda fr: smooth(0.25, 1.0, OPEN(fr)))

    card = build_card(col)
    card.location = (-0.105, CARD_Y(1), CARD_Z(1))
    card.rotation_euler = [math.radians(a) for a in (CARD_TILT(1), 0, CARD_TURN(1))]
    bake(card, "rotation_euler", [math.radians(CARD_TILT(f)) for f in frames()], 0)
    bake(card, "rotation_euler", [math.radians(-4 * smooth(214, 234, f)) for f in frames()], 1)
    bake(card, "rotation_euler", [math.radians(CARD_TURN(f)) for f in frames()], 2)
    bake(card, "location", [CARD_Y(f) for f in frames()], 1)
    bake(card, "location", [CARD_Z(f) for f in frames()], 2)
    linear(card)

    build_loose(col, [(keys[-1][1], keys[-1][2], size) for size, keys, _ in LOOSE])
    for n, (size, keys, at_half) in enumerate(LOOSE):
        o = bpy.data.objects[f"Bloom_Loose_{n}"]
        f0, f1 = keys[0][0], keys[-1][0]
        air = lambda f: smooth(f0 + 8, f0 + 24, f) * (1 - smooth(f1 - 22, f1 - 2, f))  # noqa: E731
        for a in range(3):
            path = curve([(k[0], k[1][a]) for k in keys])
            sway = (0.011, 0.006, 0.0)[a]
            bake(o, "location", [path(f) + sway * air(f) * math.sin(f * 0.21 + n * 1.9 + a) for f in frames()], a)
            turn = curve([(k[0], k[2][a]) for k in keys])
            rock = (9, 11, 0)[a]
            bake(o, "rotation_euler", [math.radians(turn(f) + rock * air(f) * math.sin(f * 0.19 + n * 1.3 + a)) for f in frames()], a)
            grow = curve([(f0, 0.02), (f0 + 5, 0.30), (f0 + 17, at_half), (f1, 1.0)])
            bake(o, "scale", [grow(f) for f in frames()], a)
        linear(o)
    sc.frame_set(END)
    mesh = [o for o in col.objects if o.type == "MESH"]
    print(f"BLOOM animated: {len(mesh)} meshes, {sum(2 * len(o.data.polygons) for o in mesh)} triangles, "
          f"{sum(len(o.data.vertices) for o in mesh)} vertices")


def export(overwrite=False):
    """Web GLB. Real light transport through paper does not exist in glTF, so the
    petals carry a faint glow of their own colour instead (as Tissue_Paper does)."""
    import json
    import struct
    from pipeline import glb
    path = glb.export_web_glb("sakhi_box_bloom", "WEB", overwrite=overwrite)
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    doc, rest = json.loads(data[20:20 + n]), data[20 + n:]
    for m in doc["materials"]:
        g = GLOW.get(m["name"])
        if g:
            m["emissiveFactor"] = list(g[0])
            if g[1]:
                m["pbrMetallicRoughness"]["baseColorFactor"] = [*g[1], 1]
            tex = m["pbrMetallicRoughness"].get("baseColorTexture")
            if tex:
                m["emissiveTexture"] = dict(tex)
    head = json.dumps(doc, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(head) + len(rest))
                     + struct.pack("<I4s", len(head), b"JSON") + head + rest)
    return path


# emissive, and a warmer base tint: the site's light is cooler than the studio's
GLOW = {
    "Bloom_Outer": ((0.20, 0.155, 0.155), (0.97, 0.90, 0.93)),
    "Bloom_Mid": ((0.215, 0.155, 0.155), (0.96, 0.83, 0.85)),
    "Bloom_Inner": ((0.235, 0.165, 0.155), (0.97, 0.83, 0.82)),
    "Bloom_Stamen": ((0.30, 0.235, 0.15), None),
    "Bloom_Anther": ((0.20, 0.135, 0.06), None),
    "Bloom_Card": ((0.16, 0.145, 0.13), None),
}


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = HERE.parent / "models" / "sakhi_box_bloom.blend"
    if out.exists() and "--overwrite" not in args:
        raise SystemExit(f"{out} exists; pass --overwrite")
    animate()
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    export(overwrite="--overwrite" in args)
