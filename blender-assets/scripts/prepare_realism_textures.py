"""Surface-detail maps for the realism pass (system Python + numpy + Pillow).

Run from the project root:  python -I blender-assets/scripts/prepare_realism_textures.py

Reads textures/ and writes textures/realism/ only. The printed artwork is never
altered: these maps carry micro-relief (tangent-space normals, OpenGL/glTF
convention), roughness and a metallic foil mask measured from that artwork.
Everything is small and tileable so the web GLB stays light.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TEX = Path(__file__).resolve().parents[1] / "textures"
OUT = TEX / "realism"


def load(name):
    return np.asarray(Image.open(TEX / name).convert("RGB")).astype(np.float32) / 255


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / name, optimize=True)


def blur(a, r):
    """Gaussian blur with wrap-around, so tiles stay seamless."""
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    ry, rx = (r, r) if np.isscalar(r) else r
    k = np.exp(-2 * np.pi ** 2 * ((fy * ry) ** 2 + (fx * rx) ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * k, s=(h, w)).astype(np.float32)


def unit(a):
    a = a - a.mean()
    return a / (a.std() + 1e-9)


def noise(shape, r, seed):
    return unit(blur(np.random.default_rng(seed).standard_normal(shape), r))


def normal(height, strength, name):
    """height -> tangent normal. Image rows run downwards, glTF +Y is up."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    save(n * 0.5 + 0.5, name)


def strokes(size, count, length, width, seed, angle=None, spread=np.pi):
    """Short wrapped fibres drawn at 2x and averaged down."""
    rng = np.random.default_rng(seed)
    s = size * 2
    im = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = rng.uniform(0, s, 2)
        a = rng.uniform(0, 2 * np.pi) if angle is None else angle + rng.uniform(-spread, spread)
        ln = rng.uniform(*length) * 2
        bend = rng.uniform(-0.9, 0.9)
        pts = []
        for t in np.linspace(0, 1, 6):
            aa = a + bend * t
            pts.append((x + np.cos(aa) * ln * t, y + np.sin(aa) * ln * t))
        v = int(rng.uniform(90, 255))
        for ox in (-s, 0, s):
            for oy in (-s, 0, s):
                d.line([(px + ox, py + oy) for px, py in pts], fill=v, width=width)
    return np.asarray(im.resize((size, size), Image.BOX)).astype(np.float32) / 255


def paper():
    """Uncoated art board: soft cloudy formation, short fibres, fine tooth."""
    n = 512
    fib = unit(blur(strokes(n, 2600, (14, 46), 2, 1), 0.7))
    h = 0.55 * fib + 0.45 * noise((n, n), 1.6, 2) + 0.5 * noise((n, n), 5, 3)
    normal(h, 0.16, "paper_n.png")


def creases():
    """Unfolded tissue: long straight-ish fold lines that fade in and out over
    soft buckling. Shared by the tissue, pad wrappers and sachet film."""
    n = 512
    rng = np.random.default_rng(12)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    h = 1.1 * noise((n, n), 30, 60) + 0.35 * noise((n, n), 12, 61)
    for k in range(22):
        a, b = 0, 0
        while a == 0 and b == 0:
            a, b = rng.integers(-3, 4, 2)          # whole periods keep it tileable
        warp = 0.10 * noise((n, n), 45, 70 + k)
        phase = (a * x + b * y + warp + rng.random()) % 1
        ridge = np.abs(phase - 0.5) * 2            # sharp fold at 0, flat at 1
        sharp = np.exp(-ridge * np.hypot(a, b) ** -1 / 0.05)
        fade = np.clip(noise((n, n), 34, 100 + k) - 0.25, 0, 1.6)
        h += rng.choice((-1, 1)) * rng.uniform(0.35, 1.0) * sharp * fade
    normal(blur(h, 1.0), 2.6, "crease_n.png")


def satin():
    """Gathered satin. u runs around the ring, v across the tube: irregular
    pleats run along v, with a fine warp thread on top."""
    h, w = 256, 1024
    rng = np.random.default_rng(4)
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    v, u = v / h, u / w
    drift = 0.010 * noise((h, w), (60, 50), 5) + 0.004 * np.sin(2 * np.pi * v)
    out = np.zeros((h, w), np.float32)
    for k, amp in ((23, 0.8), (41, 1.0), (67, 0.75), (113, 0.35)):
        fade = 0.55 + 0.45 * np.tanh(noise((h, w), (34, 26), 10 + k))
        out += amp * fade * (1 - np.abs(np.sin(np.pi * k * (u + drift) + rng.uniform(0, 6.28)))) ** 1.5
    out = blur(out, (2.0, 1.1))
    out += 0.02 * noise((h, w), (3.0, 0.6), 6)
    normal(out, 2.2, "satin_n.png")


def plush():
    """Short-pile plush: tufted clumps with individual fibres. The colour maps
    are the existing ones, darkened between the tufts (fibre roots)."""
    n = 512
    fib = blur(np.maximum(strokes(n, 9000, (10, 24), 3, 21), strokes(n, 9000, (8, 20), 3, 22)), 0.6)
    clump = noise((n, n), 4.5, 23)
    h = unit(fib) + 0.9 * clump
    normal(h, 0.62, "plush_n.png")
    r = unit(fib) + 0.35 * clump
    root = 1 - np.clip((r - np.percentile(r, 3)) / (np.percentile(r, 85) - np.percentile(r, 3)), 0, 1)
    for name, depth in (("brown", 0.42), ("blue", 0.34), ("cream", 0.20)):
        col = load(f"fur_{name}.png")
        mean = col.mean((0, 1))
        shade = 1 - depth * root
        shade /= shade.mean()              # keep the toy's average colour
        tint = (col * shade[..., None])
        save(tint / tint.mean((0, 1)) * mean, f"plush_{name}.png")


def spun_metal():
    """Spun aluminium: streaks follow u (around the tin). G = roughness, B = metal."""
    h, w = 512, 128
    s = 0.7 * noise((h, w), (0.8, 60), 31) + 0.5 * noise((h, w), (5, 80), 32)
    s += 0.35 * noise((h, w), (14, 14), 33)          # faint handling marks
    rough = np.clip(0.34 + 0.045 * s, 0.22, 0.5)
    save(np.dstack([np.ones_like(rough), rough, np.ones_like(rough)]), "spun_orm.png")


def interior_ao():
    """Corner darkening for the walls of the open box (u = along the wall,
    v = up the wall). Corners and the foot of the wall see less ambient light."""
    n = 128
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1)
    up = 1 - y                                       # v of the wall
    d = np.minimum(x, 1 - x) * 4.0                   # box is ~4x longer than deep
    ao = (1 - 0.42 * np.exp(-d / 0.28)) * (1 - 0.40 * np.exp(-up / 0.38))
    save(np.dstack([ao] * 3), "interior_ao.png")


def print_orm(src, name, size, board_rough, seed, foil_rough=0.34):
    """Roughness (G) + metallic (B) for a printed panel. The hot-stamped foil is
    found where the existing artwork is clearly darker than the board."""
    im = Image.open(TEX / src).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    # Board tone: per-pixel local maximum, smoothed (ignores the thin artwork).
    small = im.convert("L").resize((im.width // 8, im.height // 8), Image.BOX)
    board = small.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(12))
    board = np.asarray(board.resize(im.size, Image.BICUBIC)).astype(np.float32) / 255
    foil = np.clip((board - lum - 0.10) / 0.16, 0, 1)
    foil = np.asarray(Image.fromarray((foil * 255).astype(np.uint8)).resize(size, Image.LANCZOS)).astype(np.float32) / 255
    w, h = size
    mottled = noise((h, w), 2.2, seed) * 0.018 + noise((h, w), 40, seed + 1) * 0.016
    rough = (board_rough + mottled) * (1 - foil) + (foil_rough + mottled) * foil
    save(np.dstack([np.ones_like(foil), rough, foil]), name)
    print(f"{name}: foil covers {foil.mean() * 100:.1f}% of the panel")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    paper()
    creases()
    satin()
    plush()
    spun_metal()
    interior_ao()
    print_orm("lid_top.png", "lid_top_orm.png", (1024, 768), 0.70, 41)
    print_orm("base_front.png", "base_front_orm.png", (1024, 256), 0.72, 43)
    print_orm("base_side.png", "base_side_orm.png", (768, 256), 0.72, 45)
    print_orm("lid_inner.png", "lid_inner_orm.png", (768, 576), 0.80, 47)
    print("realism maps written to", OUT)
