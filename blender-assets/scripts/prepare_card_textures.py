"""Artwork for the twelve encouragement cards (system Python + numpy + Pillow).

    python -I blender-assets/scripts/prepare_card_textures.py [--sheet <png>]

Writes textures/cards/ only:
    card_NN.png      printed face (sRGB): paper, watercolour, ink, rose-gold foil
    card_NN_orm.png  glTF ORM: G roughness (ink is a little smoother than paper,
                     foil much smoother), B metallic (foil only)
    card_NN_n.png    tangent normals: paper tooth plus a letterpress bite where
                     ink and foil are pressed into the stock
    back_NN.png      plain reverse with a small foil logo
    cards.json       id, message, tier and size in metres, read by cards.py

Typography is the website's own: Cormorant Garamond (messages) and Jost
(captions), from blender-assets/fonts. The logo is textures/logo_alpha.png,
unchanged. Every illustration is drawn here, procedurally.
"""

import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TEX = ROOT / "textures"
OUT = TEX / "cards"
FONTS = ROOT / "fonts"

spec = importlib.util.spec_from_file_location("rt", HERE / "prepare_realism_textures.py")
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)

PX = 90                       # pixels per centimetre of card
FOIL = "#b67c66"              # rose-gold foil, as it prints under soft light
SIZES = {"front": (10.0, 13.0), "middle": (10.5, 15.0), "back": (10.5, 20.0)}

# Paper stocks: warm cream, blush, muted rose and three soft pastels.
TONES = {
    "cream":    dict(paper="#fbf3e8", ink="#55262e", accent="#a2525c", wash=("#e7a69f", "#c9d1b4", "#f0c9a6")),
    "blush":    dict(paper="#f8e1da", ink="#55262e", accent="#9c4855", wash=("#e29a97", "#c3cfb0", "#efc0a4")),
    "rose":     dict(paper="#ebc7bf", ink="#4a1f27", accent="#7c3040", wash=("#c97a7e", "#a9b796", "#f3ddd2")),
    "peach":    dict(paper="#fae5d6", ink="#55262e", accent="#a04f52", wash=("#eaa08f", "#c6cfae", "#f2c08f")),
    "lavender": dict(paper="#efe6ee", ink="#4b2737", accent="#8a4a6a", wash=("#c3a6cf", "#c2ccb2", "#e8b5bd")),
    "sage":     dict(paper="#e9eee2", ink="#3f2a2c", accent="#8d4c56", wash=("#a9bd9c", "#e4aaa4", "#d9c28f")),
}

# id, tier, tone, motif, message with *emphasis* in italic
CARDS = [
    (1, "middle", "blush", "laurel", "You are *stronger* than you know."),
    (2, "front", "lavender", "moon", "*Rest* is productive too."),
    (3, "middle", "cream", "blossoms", "Be *gentle* with yourself today."),
    (4, "middle", "peach", "eucalyptus", "You deserve *comfort and care.*"),
    (5, "back", "sage", "eucalyptus", "Your body deserves *kindness.*"),
    (6, "front", "blush", "lavender", "It\u2019s okay to *slow down.*"),
    (7, "back", "rose", "peony", "You are *beautiful,* even on your hardest days."),
    (8, "middle", "cream", "breath", "Take a *breath.* You\u2019ve got this."),
    (9, "back", "peach", "shine", "A little discomfort cannot dim your *shine.*"),
    (10, "back", "blush", "hearts", "You deserve all the *love* in the world."),
    (11, "back", "lavender", "branch", "*Listen* to your body. It knows what it needs."),
    (12, "front", "cream", "sukoon", "Sending you a little *Sukoon.*"),
]
# Where the message sits (fractions of card height, from the top) so it stays
# in the part of the card that shows above the row in front of it.
TEXT_BOX = {"front": (0.20, 0.57), "middle": (0.165, 0.47), "back": (0.205, 0.50)}


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def font(kind, size, weight):
    path = {"roman": "CormorantGaramond-Variable.woff2", "italic": "CormorantGaramond-Italic-Variable.woff2",
            "sans": "Jost-Variable.woff2"}[kind]
    f = ImageFont.truetype(str(FONTS / path), int(round(size)))
    f.set_variation_by_axes([weight])
    return f


# ------------------------------------------------------------------ type

def tokens(message):
    out, italic = [], False
    for word in message.split():
        start = word.startswith("*")
        if start:
            italic = True
        end = word.endswith("*")
        out.append((word.strip("*"), italic))
        if end:
            italic = False
    return out


def measure(toks, size):
    fr, fi = font("roman", size, 600), font("italic", size, 600)
    widths = [(fi if it else fr).getlength(w) for w, it in toks]
    return widths, fr.getlength(" ")


def best_lines(toks, size, max_w):
    """Balanced breaks: lowest widest line, gentle penalty on one-word lines,
    a bonus for breaking after a full stop or comma."""
    from itertools import combinations
    widths, space = measure(toks, size)
    n = len(toks)
    best = None
    for k in range(1, min(4, n)):
        for cuts in combinations(range(1, n), k):
            edges = (0, *cuts, n)
            lines = [list(range(a, b)) for a, b in zip(edges, edges[1:])]
            lw = [sum(widths[i] for i in ln) + space * (len(ln) - 1) for ln in lines]
            if max(lw) > max_w:
                continue
            score = max(lw) / max_w + 0.10 * len(lines)
            score += sum(0.22 for ln in lines if len(ln) == 1 and len(toks[ln[0]][0]) < 7)
            score -= sum(0.16 for c in cuts if toks[c - 1][0][-1] in ".,")
            score += 0.12 * (max(lw) - min(lw)) / max_w
            if best is None or score < best[0]:
                best = (score, lines)
    if best is None and n == 1 and widths[0] <= max_w:
        best = (0, [[0]])
    return best[1] if best else None


def fit(toks, max_w, max_h, top=1.5 * PX):
    size = top
    while size > 0.5 * PX:
        lines = best_lines(toks, size, max_w)
        if lines and len(lines) * size * 1.13 <= max_h:
            return size, lines
        size *= 0.97
    raise SystemExit("message does not fit")


def draw_message(ink_rgba, toks, size, lines, cx, cy, ink, accent):
    """Draw centred lines with roman and italic runs on one baseline."""
    fr, fi = font("roman", size, 600), font("italic", size, 600)
    widths, space = measure(toks, size)
    lead = size * 1.13
    d = ImageDraw.Draw(ink_rgba)
    first = cy - lead * (len(lines) - 1) / 2 + size * 0.30
    for row, ln in enumerate(lines):
        total = sum(widths[i] for i in ln) + space * (len(ln) - 1)
        x, y = cx - total / 2, first + row * lead
        for i in ln:
            word, it = toks[i]
            d.text((x, y), word, font=fi if it else fr, fill=(*accent, 255) if it else (*ink, 255), anchor="ls")
            x += widths[i] + space


def tracked(d, text, cx, y, f, fill, track):
    w = sum(f.getlength(c) for c in text) + track * (len(text) - 1)
    x = cx - w / 2
    for c in text:
        d.text((x, y), c, font=f, fill=fill, anchor="ls")
        x += f.getlength(c) + track


# ----------------------------------------------------------- watercolour

class Painter:
    """Masks are drawn at 2x and reduced, then laid on like watercolour:
    pigment pools at the edge, granulates in the body, multiplies the paper."""

    def __init__(self, w, h, seed):
        self.w, self.h, self.seed = w, h, seed
        self.rng = np.random.default_rng(seed)
        self.layers = []

    def mask(self):
        im = Image.new("L", (self.w * 2, self.h * 2), 0)
        return im, ImageDraw.Draw(im)

    def lay(self, im, color, opacity=0.55, soft=1.0, edge=0.55):
        m = np.asarray(im.resize((self.w, self.h), Image.LANCZOS)).astype(np.float32) / 255
        if soft:
            m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(soft))).astype(np.float32) / 255
        wide = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))).astype(np.float32) / 255
        rim = np.clip(m - wide, 0, 1) * 2.4
        s = int(self.rng.integers(1 << 30))
        gran = 1 + 0.16 * rt.noise((self.h, self.w), 1.6, s) + 0.20 * rt.noise((self.h, self.w), 14, s + 1)
        a = np.clip(m * 0.72 * gran + rim * edge, 0, 1) * opacity
        self.layers.append((a, hexrgb(color)))

    def apply(self, rgb):
        for a, c in self.layers:
            rgb *= 1 - a[..., None] * (1 - c)
        return rgb


def leaf(d, base, angle, length, width, s=2):
    """Lens-shaped leaf from its base along angle (radians, image space)."""
    pts_l, pts_r = [], []
    ca, sa = math.cos(angle), math.sin(angle)
    for k in range(17):
        t = k / 16
        half = width / 2 * math.sin(math.pi * t) ** 0.85 * (1 - 0.25 * t)
        px, py = base[0] + ca * length * t, base[1] + sa * length * t
        pts_l.append(((px - sa * half) * s, (py + ca * half) * s))
        pts_r.append(((px + sa * half) * s, (py - ca * half) * s))
    d.polygon(pts_l + pts_r[::-1], fill=255)


def curve_pts(p0, p1, p2, n=40):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]


def stem(d, pts, width, s=2):
    for (x0, y0), (x1, y1), k in zip(pts, pts[1:], range(len(pts))):
        wv = width * (1 - 0.55 * k / len(pts))
        d.line([(x0 * s, y0 * s), (x1 * s, y1 * s)], fill=255, width=max(1, int(wv * s)))


def sprig(p, base, tip, bend, leaves, size, color, stem_color, rnd, round_leaves=False, opacity=0.6):
    """A stem with alternate leaves that shrink towards the tip."""
    mid = ((base[0] + tip[0]) / 2 + bend[0], (base[1] + tip[1]) / 2 + bend[1])
    pts = curve_pts(base, mid, tip)
    im, d = p.mask()
    stem(d, pts, size * 0.07)
    p.lay(im, stem_color, opacity * 0.9, soft=0.6, edge=0.3)
    im, d = p.mask()
    for k in range(leaves):
        t = 0.18 + 0.78 * k / max(1, leaves - 1)
        i = min(len(pts) - 2, int(t * (len(pts) - 1)))
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        a = math.atan2(y1 - y0, x1 - x0)
        side = 1 if k % 2 else -1
        sc = size * (1.05 - 0.45 * t) * rnd.uniform(0.9, 1.1)
        if round_leaves:
            r = sc * 0.25
            cx, cy = x0 - math.sin(a) * side * r * 0.95, y0 + math.cos(a) * side * r * 0.95
            d.ellipse([(cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2], fill=255)
        else:
            leaf(d, (x0, y0), a + side * math.radians(rnd.uniform(38, 52)), sc, sc * 0.42)
    leaf(d, pts[-2], math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]), size * 0.55, size * 0.24)
    p.lay(im, color, opacity)


def blossom(p, c, r, color, centre, rnd, petals=5, opacity=0.58, turn=0.0):
    im, d = p.mask()
    for k in range(petals):
        a = turn + 2 * math.pi * k / petals + rnd.uniform(-0.12, 0.12)
        rr = r * rnd.uniform(0.9, 1.08)
        leaf(d, c, a, rr, rr * 0.95)
    p.lay(im, color, opacity, edge=0.7)
    im, d = p.mask()
    q = r * 0.2
    d.ellipse([(c[0] - q) * 2, (c[1] - q) * 2, (c[0] + q) * 2, (c[1] + q) * 2], fill=255)
    p.lay(im, centre, 0.75, soft=0.6)


def bud(p, c, r, angle, color, opacity=0.6):
    im, d = p.mask()
    leaf(d, c, angle, r * 1.6, r * 1.15)
    p.lay(im, color, opacity, edge=0.7)


def heart_pts(cx, cy, s, turn=0.0):
    pts = []
    for t in np.linspace(0, 2 * math.pi, 90):
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        x, y = x * s / 32, y * s / 32
        pts.append((cx + x * math.cos(turn) - y * math.sin(turn), cy + x * math.sin(turn) + y * math.cos(turn)))
    return pts


def heart(p, c, s, color, opacity=0.5, turn=0.0):
    im, d = p.mask()
    d.polygon([(x * 2, y * 2) for x, y in heart_pts(*c, s, turn)], fill=255)
    p.lay(im, color, opacity, edge=0.8)


def wash_blob(p, c, r, color, opacity=0.18, rnd=None):
    im, d = p.mask()
    pts = []
    for t in np.linspace(0, 2 * math.pi, 60, endpoint=False):
        rr = r * (1 + 0.12 * math.sin(3 * t + rnd.uniform(0, 6)) + 0.06 * math.sin(7 * t))
        pts.append(((c[0] + rr * math.cos(t)) * 2, (c[1] + rr * 0.8 * math.sin(t)) * 2))
    d.polygon(pts, fill=255)
    p.lay(im, color, opacity, soft=10, edge=0.25)


def lavender_stalk(p, base, tip, color, stem_color, rnd):
    pts = curve_pts(base, ((base[0] + tip[0]) / 2 + (tip[1] - base[1]) * 0.08, (base[1] + tip[1]) / 2), tip)
    im, d = p.mask()
    stem(d, pts, 4.5)
    p.lay(im, stem_color, 0.55, soft=0.6, edge=0.3)
    im, d = p.mask()
    for k in range(16):
        t = 0.45 + 0.55 * k / 15
        x, y = pts[int(t * (len(pts) - 1))]
        for side in (-1, 1):
            a = math.atan2(tip[1] - base[1], tip[0] - base[0]) + side * 0.7
            leaf(d, (x, y), a, 26 * (1.1 - 0.4 * t), 15)
    p.lay(im, color, 0.6, edge=0.7)


# ------------------------------------------------------------ the cards

def motif(name, p, w, h, tone, rnd, foil):
    """Illustrations: a small accent near the top and a fuller spray low on the card."""
    wa, wb, wc = tone["wash"]
    stemc = "#8f9c7c"
    fd = ImageDraw.Draw(foil)

    def star(x, y, r):
        pts = []
        for k in range(8):
            a = math.pi / 4 * k
            rr = r if k % 2 == 0 else r * 0.28
            pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
        fd.polygon(pts, fill=255)

    if name == "laurel":
        sprig(p, (w * 0.06, h * 0.10), (w * 0.30, h * 0.03), (w * 0.02, h * 0.04), 7, w * 0.10, wb, stemc, rnd)
        sprig(p, (w * 0.94, h * 0.10), (w * 0.70, h * 0.03), (-w * 0.02, h * 0.04), 7, w * 0.10, wb, stemc, rnd)
        sprig(p, (w * 0.20, h * 0.95), (w * 0.47, h * 0.62), (-w * 0.08, -h * 0.02), 9, w * 0.15, wb, stemc, rnd)
        sprig(p, (w * 0.80, h * 0.95), (w * 0.53, h * 0.62), (w * 0.08, -h * 0.02), 9, w * 0.15, wb, stemc, rnd)
        blossom(p, (w * 0.5, h * 0.84), w * 0.075, wa, wc, rnd)
    elif name == "moon":
        im, d = p.mask()
        cx, cy, r = w * 0.5, h * 0.078, w * 0.058
        d.ellipse([(cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2], fill=255)
        d.ellipse([(cx - r + r * 0.55) * 2, (cy - r - r * 0.25) * 2, (cx + r + r * 0.55) * 2, (cy + r - r * 0.25) * 2], fill=0)
        p.lay(im, wa, 0.62, edge=0.8)
        for x, y, r in ((0.63, 0.05, 0.020), (0.34, 0.07, 0.014), (0.70, 0.10, 0.011)):
            star(w * x, h * y, w * r)
        wash_blob(p, (w * 0.5, h * 0.80), w * 0.30, wa, 0.16, rnd)
        for x in (0.22, 0.36, 0.64, 0.78):
            lavender_stalk(p, (w * x, h * 0.97), (w * (0.5 + (x - 0.5) * 1.25), h * 0.70), wa, stemc, rnd)
    elif name == "blossoms":
        blossom(p, (w * 0.17, h * 0.085), w * 0.06, wa, wc, rnd)
        bud(p, (w * 0.27, h * 0.05), w * 0.022, -0.6, wa)
        sprig(p, (w * 0.12, h * 0.12), (w * 0.34, h * 0.11), (0, h * 0.02), 4, w * 0.06, wb, stemc, rnd)
        blossom(p, (w * 0.83, h * 0.09), w * 0.05, wc, wa, rnd, turn=0.5)
        for x, y, r in ((0.36, 0.80, 0.10), (0.62, 0.84, 0.085), (0.48, 0.70, 0.07)):
            blossom(p, (w * x, h * y), w * r, wa, wc, rnd, turn=rnd.uniform(0, 3))
        sprig(p, (w * 0.12, h * 0.96), (w * 0.30, h * 0.74), (0, 0), 6, w * 0.11, wb, stemc, rnd)
        sprig(p, (w * 0.88, h * 0.96), (w * 0.74, h * 0.72), (0, 0), 6, w * 0.11, wb, stemc, rnd)
    elif name == "eucalyptus":
        sprig(p, (w * 0.92, h * 0.03), (w * 0.62, h * 0.12), (0, -h * 0.01), 6, w * 0.10, wb, stemc, rnd, round_leaves=True)
        sprig(p, (w * 0.22, h * 0.97), (w * 0.62, h * 0.64), (-w * 0.12, 0), 9, w * 0.15, wb, stemc, rnd, round_leaves=True)
        sprig(p, (w * 0.82, h * 0.97), (w * 0.70, h * 0.70), (w * 0.06, 0), 6, w * 0.12, wb, stemc, rnd, round_leaves=True)
        if tone["paper"] != TONES["sage"]["paper"]:
            heart(p, (w * 0.5, h * 0.79), w * 0.16, wa, 0.45)
        else:
            blossom(p, (w * 0.47, h * 0.80), w * 0.06, wa, wc, rnd)
    elif name == "lavender":
        for x, top in ((0.78, 0.035), (0.88, 0.05)):
            lavender_stalk(p, (w * 0.97, h * 0.13), (w * x, h * top), "#b49ac6", stemc, rnd)
        for x in (0.30, 0.42, 0.56, 0.70):
            lavender_stalk(p, (w * 0.5, h * 0.98), (w * x, h * 0.68 + abs(x - 0.5) * h * 0.12), "#b49ac6", stemc, rnd)
        wash_blob(p, (w * 0.5, h * 0.88), w * 0.26, wa, 0.14, rnd)
    elif name == "peony":
        c = (w * 0.5, h * 0.11)
        for ring, (r, n, col) in enumerate(((0.095, 7, wa), (0.065, 6, wc), (0.035, 5, wa))):
            blossom(p, c, w * r, col, wa, rnd, petals=n, opacity=0.42 + 0.1 * ring, turn=ring * 0.4)
        sprig(p, (w * 0.30, h * 0.13), (w * 0.10, h * 0.07), (0, -h * 0.01), 4, w * 0.07, wb, stemc, rnd)
        sprig(p, (w * 0.70, h * 0.13), (w * 0.90, h * 0.07), (0, -h * 0.01), 4, w * 0.07, wb, stemc, rnd)
        for x, y, r in ((0.40, 0.78, 0.11), (0.64, 0.83, 0.09)):
            for ring, (rr, n) in enumerate(((1.0, 7), (0.66, 6), (0.36, 5))):
                blossom(p, (w * x, h * y), w * r * rr, wa if ring != 1 else wc, wa, rnd, petals=n, opacity=0.4 + 0.1 * ring)
        sprig(p, (w * 0.12, h * 0.97), (w * 0.28, h * 0.70), (0, 0), 7, w * 0.12, wb, stemc, rnd)
        sprig(p, (w * 0.90, h * 0.96), (w * 0.80, h * 0.66), (0, 0), 6, w * 0.11, wb, stemc, rnd)
    elif name == "breath":
        im, d = p.mask()
        for k, y in enumerate((0.06, 0.095, 0.13)):
            pts = [(w * (0.18 + 0.64 * t), h * y + math.sin(t * 2 * math.pi * 1.2 + k) * h * 0.012) for t in np.linspace(0, 1, 60)]
            for (x0, y0), (x1, y1), j in zip(pts, pts[1:], range(60)):
                width = 7 * math.sin(math.pi * j / 59) ** 0.7 + 1
                d.line([(x0 * 2, y0 * 2), (x1 * 2, y1 * 2)], fill=255, width=int(width * 2))
        p.lay(im, wb, 0.55, soft=0.8, edge=0.6)
        sprig(p, (w * 0.15, h * 0.97), (w * 0.45, h * 0.70), (-w * 0.05, 0), 8, w * 0.14, wb, stemc, rnd)
        sprig(p, (w * 0.86, h * 0.97), (w * 0.60, h * 0.72), (w * 0.05, 0), 7, w * 0.12, wb, stemc, rnd)
        blossom(p, (w * 0.52, h * 0.86), w * 0.06, wa, wc, rnd)
    elif name == "shine":
        wash_blob(p, (w * 0.5, h * 0.11), w * 0.13, wc, 0.35, rnd)
        star(w * 0.5, h * 0.11, w * 0.065)
        for x, y, r in ((0.36, 0.07, 0.022), (0.65, 0.15, 0.026), (0.68, 0.065, 0.014), (0.31, 0.15, 0.012)):
            star(w * x, h * y, w * r)
        wash_blob(p, (w * 0.5, h * 0.80), w * 0.30, wc, 0.20, rnd)
        sprig(p, (w * 0.15, h * 0.97), (w * 0.42, h * 0.66), (-w * 0.06, 0), 8, w * 0.14, wb, stemc, rnd)
        sprig(p, (w * 0.85, h * 0.97), (w * 0.58, h * 0.66), (w * 0.06, 0), 8, w * 0.14, wb, stemc, rnd)
        for x, y in ((0.5, 0.77), (0.38, 0.86), (0.63, 0.88)):
            star(w * x, h * y, w * 0.018)
    elif name == "hearts":
        heart(p, (w * 0.5, h * 0.105), w * 0.16, wa, 0.55)
        heart(p, (w * 0.30, h * 0.08), w * 0.07, wc, 0.5, turn=-0.3)
        heart(p, (w * 0.70, h * 0.08), w * 0.07, wc, 0.5, turn=0.3)
        heart(p, (w * 0.5, h * 0.80), w * 0.34, wa, 0.28)
        sprig(p, (w * 0.12, h * 0.97), (w * 0.30, h * 0.72), (0, 0), 6, w * 0.11, wb, stemc, rnd)
        sprig(p, (w * 0.88, h * 0.97), (w * 0.70, h * 0.72), (0, 0), 6, w * 0.11, wb, stemc, rnd)
    elif name == "branch":
        sprig(p, (w * 0.05, h * 0.15), (w * 0.62, h * 0.06), (w * 0.02, h * 0.05), 9, w * 0.12, wa, stemc, rnd)
        bud(p, (w * 0.75, h * 0.075), w * 0.03, -0.3, tone["wash"][1])
        sprig(p, (w * 0.95, h * 0.98), (w * 0.35, h * 0.68), (w * 0.05, h * 0.06), 11, w * 0.15, wa, stemc, rnd)
        blossom(p, (w * 0.30, h * 0.86), w * 0.07, wb, wc, rnd)
    elif name == "sukoon":
        sprig(p, (w * 0.06, h * 0.12), (w * 0.28, h * 0.04), (0, h * 0.02), 5, w * 0.08, wb, stemc, rnd)
        blossom(p, (w * 0.86, h * 0.08), w * 0.055, wa, wc, rnd)
        bud(p, (w * 0.76, h * 0.05), w * 0.02, -2.4, wa)
        heart(p, (w * 0.5, h * 0.62), w * 0.06, wa, 0.6)
        wash_blob(p, (w * 0.5, h * 0.82), w * 0.30, wa, 0.14, rnd)


def paper_base(w, h, paper, seed):
    base = np.ones((h, w, 3), np.float32) * hexrgb(paper)
    n = max(w, h)
    fib = rt.unit(rt.blur(rt.strokes(512, 2600, (14, 46), 2, seed), 0.7))
    fib = np.asarray(Image.fromarray(((fib - fib.min()) / (np.ptp(fib) + 1e-9) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC))[:h, :w]
    fib = rt.unit(fib.astype(np.float32))
    cloud = rt.noise((h, w), 40, seed + 1)
    return base * (1 + 0.008 * cloud + 0.0035 * fib)[..., None], fib


def make_card(cid, tier, tone_name, motif_name, message):
    tone = TONES[tone_name]
    cw, ch = SIZES[tier]
    w, h = int(cw * PX), int(ch * PX)
    rnd = __import__("random").Random(cid * 31)
    rgb, fib = paper_base(w, h, tone["paper"], cid)

    foil = Image.new("L", (w, h), 0)
    ink = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = Painter(w, h, cid)
    motif(motif_name, p, w, h, tone, rnd, foil)
    rgb = p.apply(rgb)

    fd = ImageDraw.Draw(foil)
    inset, rad = int(0.42 * PX), int(0.30 * PX)
    fd.rounded_rectangle((inset, inset, w - inset, h - inset), radius=rad, outline=255, width=4)
    fd.rounded_rectangle((inset + 11, inset + 11, w - inset - 11, h - inset - 11), radius=rad - 8, outline=255, width=1)

    # caption, message, divider, logo
    ink_c, acc_c = (hexrgb(tone["ink"]) * 255).astype(int), (hexrgb(tone["accent"]) * 255).astype(int)
    d = ImageDraw.Draw(ink)
    cap = font("sans", 0.27 * PX, 420)
    caption_y = {"front": 0.158, "middle": 0.137, "back": 0.178}[tier]
    tracked(d, "FOR YOUR GENTLE DAYS", w / 2, h * caption_y, cap, (*ink_c, 190), 0.11 * PX)
    toks = tokens(message)
    t0, t1 = TEXT_BOX[tier]
    size, lines = fit(toks, w * 0.76, h * (t1 - t0) * 0.92)
    draw_message(ink, toks, size, lines, w / 2, h * (t0 + t1) / 2 + h * 0.012, tuple(ink_c), tuple(acc_c))
    dy = h * t1 + 0.25 * PX
    fd.line((w / 2 - 0.9 * PX, dy, w / 2 - 0.18 * PX, dy), fill=255, width=3)
    fd.line((w / 2 + 0.18 * PX, dy, w / 2 + 0.9 * PX, dy), fill=255, width=3)
    fd.polygon([(w / 2, dy - 9), (w / 2 + 9, dy), (w / 2, dy + 9), (w / 2 - 9, dy)], fill=255)
    num = font("sans", 0.22 * PX, 400)
    tracked(d, f"No. {cid:02d}", w / 2, h - inset - 0.42 * PX, num, (*ink_c, 150), 0.08 * PX)

    logo = Image.open(TEX / "logo_alpha.png").convert("RGBA")
    lw = int(w * (0.50 if motif_name == "sukoon" else 0.30))
    logo = logo.resize((lw, int(lw * logo.height / logo.width)), Image.LANCZOS)
    ly = int(h * 0.80 - logo.height / 2) if motif_name == "sukoon" else int(h - inset - 0.62 * PX - logo.height)
    logo_alpha = Image.new("L", (w, h), 0)
    logo_alpha.paste(logo.getchannel("A"), ((w - lw) // 2, ly))

    # composite: foil (flat rose gold), logo foil, ink
    fa = np.asarray(foil.filter(ImageFilter.GaussianBlur(0.5))).astype(np.float32)[..., None] / 255
    rgb = rgb * (1 - fa) + hexrgb(FOIL) * fa
    lg = np.zeros((h, w, 4), np.float32)
    lg_im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    lg_im.paste(logo, ((w - lw) // 2, ly))
    lg = np.asarray(lg_im).astype(np.float32) / 255
    rgb = rgb * (1 - lg[..., 3:]) + lg[..., :3] * lg[..., 3:]
    ia = np.asarray(ink).astype(np.float32) / 255
    # ink sits in the paper: a touch of the paper's grain shows through
    a = ia[..., 3:] * (0.94 + 0.04 * np.clip(fib, -2, 2)[..., None] / 2)
    rgb = rgb * (1 - a) + ia[..., :3] * a
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / f"card_{cid:02d}.png", optimize=True)

    # ORM: roughness paper 0.80, ink 0.62, foil 0.30; metallic foil 1
    metal = np.clip(fa[..., 0] + np.asarray(logo_alpha).astype(np.float32) / 255 * 0.85, 0, 1)
    rough = 0.80 - 0.18 * ia[..., 3] - 0.50 * metal + 0.03 * np.clip(fib, -2, 2) / 2
    orm = np.dstack([np.ones_like(rough), np.clip(rough, 0, 1), metal])
    Image.fromarray((orm * 255 + 0.5).astype(np.uint8)).save(OUT / f"card_{cid:02d}_orm.png", optimize=True)

    # Normals: paper tooth and a soft letterpress bite (half resolution is plenty)
    hw, hh = w // 2, h // 2
    small = lambda arr: np.asarray(Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).resize((hw, hh), Image.LANCZOS)).astype(np.float32) / 255  # noqa: E731
    press = small(ia[..., 3]) + small(metal) * 1.2
    press = np.asarray(Image.fromarray((np.clip(press, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
    tooth = rt.noise((hh, hw), 1.2, cid + 50) * 0.35 + small(np.clip(fib / 4 + 0.5, 0, 1)) * 0.9
    rt.OUT = OUT
    rt.normal(tooth * 0.5 - press * 2.6, 0.55, f"card_{cid:02d}_n.png")

    # reverse: plain stock, small centred foil logo (low resolution)
    bw, bh = w // 3, h // 3
    back = Image.new("RGB", (bw, bh), tuple(int(c * 255) for c in hexrgb(tone["paper"]) * 0.985))
    small_logo = Image.open(TEX / "logo_alpha.png").convert("RGBA")
    sl = int(bw * 0.34)
    small_logo = small_logo.resize((sl, int(sl * small_logo.height / small_logo.width)), Image.LANCZOS)
    back.paste(small_logo, ((bw - sl) // 2, (bh - small_logo.height) // 2), small_logo)
    back.transpose(Image.FLIP_LEFT_RIGHT).save(OUT / f"back_{cid:02d}.png", optimize=True)
    return dict(id=cid, tier=tier, tone=tone_name, motif=motif_name, message=message.replace("*", ""),
                size=[cw / 100, ch / 100], font_px=round(size, 1), lines=len(lines),
                paper=tone["paper"])


def sheet(meta, path):
    thumbs = [Image.open(OUT / f"card_{m['id']:02d}.png") for m in meta]
    k = 0.5
    row = [t.resize((int(t.width * k), int(t.height * k)), Image.LANCZOS) for t in thumbs]
    th = max(r.height for r in row)
    cols = 6
    cw = max(r.width for r in row) + 30
    im = Image.new("RGB", (cw * cols + 30, (th + 30) * 2 + 30), (226, 205, 198))
    for k, r in enumerate(row):
        im.paste(r, (30 + (k % cols) * cw, 30 + (k // cols) * (th + 30)))
    im.save(path)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    meta = [make_card(*c) for c in CARDS]
    (OUT / "cards.json").write_text(json.dumps(meta, indent=1))
    for m in meta:
        print(f"card {m['id']:02d} {m['tier']:6s} {m['tone']:8s} font {m['font_px'] / PX:.2f} cm, {m['lines']} lines: {m['message']}")
    if "--sheet" in sys.argv:
        sheet(meta, sys.argv[sys.argv.index("--sheet") + 1])
    print("card textures written to", OUT)
