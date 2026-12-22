"""Generates the media that is composed in code rather than filmed:

  public/frames/pads/      petals drifting over a pads flat lay   (72 frames)
  public/frames/tea/       steam rising from a cup of tea         (72 frames)
  public/videos/sip.mp4    the same tea scene as a seamless portrait loop
  public/images/products/  one collage per box tier, from its real contents

Usage: python scripts/generate-scenes.py <folder of source photos> [scene ...]
Source photos are Pexels originals named <id>.jpg (see MEDIA-CREDITS.md).
Needs Pillow and numpy. Frame counts must match src/config/sequences.ts.
"""
import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
SRC = Path(sys.argv[1])
ONLY = sys.argv[2:]
FRAMES, W, H = 72, 1280, 720


def photo(pid):
    return Image.open(SRC / f"{pid}.jpg").convert("RGB")


def zoom(base, z, size, cx=0.5, cy=0.5):
    """Crop `base` at zoom z around (cx, cy) with sub-pixel accuracy."""
    bw, bh = base.size
    w, h = bw / z, bh / z
    x, y = (bw - w) * cx, (bh - h) * cy
    return base.resize(size, Image.BICUBIC, box=(x, y, x + w, y + h))


def real_petals(pid, limit=8):
    """Cut the loose red petals out of a photo and tint them brand pink."""
    im = photo(pid)
    small = im.resize((im.width // 4, im.height // 4))
    r, g, b = (np.asarray(small)[..., i].astype(int) for i in range(3))
    seen = (r > 150) & (g < 95) & (b < 95)
    h, w = seen.shape
    found = []
    todo = seen.copy()
    for y0, x0 in np.argwhere(seen):
        if not todo[y0, x0]:
            continue
        todo[y0, x0] = False
        stack, blob = [(y0, x0)], []
        while stack:
            y, x = stack.pop()
            blob.append((y, x))
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < h and 0 <= nx < w and todo[ny, nx]:
                    todo[ny, nx] = False
                    stack.append((ny, nx))
        ys, xs = zip(*blob)
        box = (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
        inside = box[0] > 2 and box[1] > 2 and box[2] < w - 2 and box[3] < h - 2
        bw, bh = box[2] - box[0], box[3] - box[1]
        # Single, whole petals only: compact blobs of a sensible size.
        if inside and 28 < min(bw, bh) and max(bw, bh) < 90 and len(blob) > 0.6 * bw * bh:
            mask = np.zeros((h, w), "uint8")
            mask[ys, xs] = 255
            big = tuple(4 * v for v in box)
            alpha = Image.fromarray(mask[box[1]:box[3], box[0]:box[2]]).filter(ImageFilter.MaxFilter(3))
            alpha = alpha.resize((4 * bw, 4 * bh), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2))
            px = np.asarray(im.crop(big)).astype(float)
            light = np.clip(px[..., 0] / 235 * 0.55 + px[..., 1] / 140 * 0.45, 0, 1.15)[..., None]
            rgb = np.clip(light * np.array([255, 128, 160]) + 26, 0, 255).astype("uint8")
            cut = Image.fromarray(rgb)
            cut.putalpha(alpha)
            found.append((len(blob), cut))
    found.sort(key=lambda f: -f[0])
    if not found:
        raise SystemExit("no petals found")
    return [c for _, c in found[:limit]]


def pads():
    out = PUB / "frames/pads"
    out.mkdir(parents=True, exist_ok=True)
    base = photo(7692275).crop((0, 880, 2000, 2005))
    art = real_petals(7692278)
    rnd = random.Random(7)
    drops = [
        dict(x=rnd.uniform(0, 1), y=rnd.uniform(-1.1, 0.5), v=rnd.uniform(0.7, 1.3), s=rnd.randint(60, 130),
             spin=rnd.uniform(-200, 200), a=rnd.uniform(0, 360), sway=rnd.uniform(0.01, 0.05), i=i)
        for i in range(16)
    ]
    for f in range(FRAMES):
        t = f / (FRAMES - 1)
        im = zoom(base, 1.02 + 0.16 * t, (W, H), 0.3, 0.5).convert("RGBA")
        for d in drops:
            x = (d["x"] + d["sway"] * math.sin(t * 7 + d["i"])) * W
            y = (d["y"] + d["v"] * t) * H
            flip = 0.45 + 0.55 * abs(math.cos(t * 4 + d["i"]))
            p = art[d["i"] % len(art)].resize((d["s"], max(8, int(d["s"] * flip))), Image.LANCZOS)
            p = p.rotate(d["a"] + d["spin"] * t, expand=True, resample=Image.BICUBIC)
            if d["s"] > 115:
                p = p.filter(ImageFilter.GaussianBlur(2.2))
            sh = Image.new("RGBA", p.size, (120, 40, 60, 0))
            sh.putalpha(p.getchannel("A").point(lambda v: v * 0.22).filter(ImageFilter.GaussianBlur(5)))
            im.paste(sh, (int(x) + 14, int(y) + 20), sh)
            im.paste(p, (int(x), int(y)), p)
        im.convert("RGB").save(out / f"{f + 1:04d}.webp", quality=78, method=4)


def dusk(im):
    """Lower, warmer light so the steam reads against white china."""
    k = np.array([0.80, 0.72, 0.68])
    return Image.fromarray((np.asarray(im.filter(ImageFilter.GaussianBlur(1.6))) * k).astype("uint8"))


def periodic_noise(size, seed):
    """Smooth noise that tiles in both directions (0..1)."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((size, size)))
    k = np.fft.fftfreq(size) * size
    ky, kx = np.meshgrid(k, k, indexing="ij")
    n = np.real(np.fft.ifft2(f * np.exp(-((kx / 9) ** 2 + (ky / 5) ** 2))))
    return (n - n.min()) / (n.max() - n.min())


def add_steam(im, t, cx, cy, sw, sh, noise):
    """Wisps rising from (cx, cy). t in 0..1 is one seamless cycle."""
    n = noise.shape[0]
    ys, xs = np.mgrid[0:sh, 0:sw]
    up = 1 - ys / sh  # 0 at the cup, 1 at the top
    x = xs / sw - 0.5 + 0.09 * up * np.sin(2 * math.pi * (up * 1.3 - t))
    ix = ((x + 0.5) * n * 0.7).astype(int) % n
    iy = ((ys / sh * 0.8 + t) * n).astype(int) % n
    iy2 = ((ys / sh * 0.6 + 2 * t) * n).astype(int) % n
    d = noise[iy, ix] * 0.6 + noise[iy2, (ix + n // 3) % n] * 0.4
    width = 0.13 + 0.16 * up
    a = np.clip((d - 0.42) * 4.6, 0, 1) * np.exp(-((x / width) ** 2)) * np.clip(up * 7, 0, 1) * np.clip((1 - up) * 1.5, 0, 1)
    layer = Image.fromarray((a * 235).astype("uint8")).filter(ImageFilter.GaussianBlur(sw / 90))
    im.paste((255, 255, 255), (int(cx - sw / 2), int(cy - sh)), layer)
    return im


CUP = (1465 / 2000, 1450 / 2667)  # centre of the tea in the photo


def tea():
    out = PUB / "frames/tea"
    out.mkdir(parents=True, exist_ok=True)
    top = 760
    base = dusk(photo(1758279).crop((0, top, 2000, top + 1125)))
    noise = periodic_noise(512, 3)
    cx, cy = CUP[0], (CUP[1] * 2667 - top) / 1125
    for f in range(FRAMES):
        t = f / (FRAMES - 1)
        z = 1 + 0.2 * t
        im = zoom(base, z, (W, H), 0.8, 0.6)
        px = (cx - (1 - 1 / z) * 0.8) * z * W
        py = (cy - (1 - 1 / z) * 0.6) * z * H
        add_steam(im, (t * 1.5) % 1, px, py, int(620 * z), int(520 * z), noise)
        im.save(out / f"{f + 1:04d}.webp", quality=66, method=4)


def sip():
    """6 s portrait loop, 25 fps, piped straight into ffmpeg."""
    ff = ROOT / "node_modules/ffmpeg-static/ffmpeg.exe"
    if not ff.exists():
        ff = ff.with_suffix("")
    dst = PUB / "videos/sip.mp4"
    dst.parent.mkdir(parents=True, exist_ok=True)
    w, h, n = 720, 960, 150
    x0 = 800
    base = dusk(photo(1758279).crop((x0, 540, 2000, 2140)))
    noise = periodic_noise(512, 5)
    cmd = [str(ff), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "25", "-i", "-",
           "-c:v", "libx264", "-crf", "25", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dst)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        t = f / n
        z = 1.06 + 0.03 * math.sin(2 * math.pi * t)
        im = zoom(base, z, (w, h))
        px = (((CUP[0] * 2000 - x0) / 1200) - 0.5) * z * w + w / 2
        py = (((CUP[1] * 2667 - 540) / 1600) - 0.5) * z * h + h / 2
        add_steam(im, t, px, py, 620, 640, noise)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")


TIERS = {
    "basic-box": ("sakhi_box_realistic_f110", [["pads", "tea", "chocolate"], ["stickers", "gift-card"]]),
    "premium-box": ("sakhi_box_realistic_f076", [["pads", "tea", "chocolate", "mask", "socks"], ["scrunchies", "cookies", "stickers", "gift-card"]]),
    "luxury-box": ("sakhi_box_cards_hero_f300", [["pads", "tea", "chocolate", "mask", "candle", "plushie"], ["wax", "socks", "scrunchies", "cookies", "stickers", "gift-card"]]),
}


def boxes():
    out = PUB / "images/products"
    out.mkdir(parents=True, exist_ok=True)
    for slug, (render, rows) in TIERS.items():
        box = Image.open(ROOT / f"blender-assets/renders/{render}.png").convert("RGB")
        for suffix, (cw, ch), share in (("", (1600, 1200), 0.56), ("-square", (1400, 1400), 0.52)):
            gap = 16
            sheet = Image.new("RGB", (cw, ch), "#fde9ef")

            def tile(im, x, y, w, h):
                x, y, w, h = map(round, (x, y, w, h))
                big = Image.new("L", (w * 3, h * 3), 0)
                ImageDraw.Draw(big).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), 84, fill=255)
                sheet.paste(ImageOps.fit(im, (w, h), Image.LANCZOS), (x, y), big.resize((w, h), Image.LANCZOS))

            bh = (ch - 2 * gap) * share
            tile(box, gap, gap, cw - 2 * gap, bh)
            rh = (ch - 2 * gap - bh - gap * len(rows)) / len(rows)
            for r, row in enumerate(rows):
                tw = (cw - gap * (len(row) + 1)) / len(row)
                for c, name in enumerate(row):
                    im = Image.open(PUB / f"images/items/{name}.webp").convert("RGB")
                    tile(im, gap + c * (tw + gap), gap + bh + gap + r * (rh + gap), tw, rh)
            sheet.save(out / f"{slug}{suffix}.webp", quality=84, method=5)


SCENES = {"pads": pads, "tea": tea, "sip": sip, "boxes": boxes}
if __name__ == "__main__":
    for name in ONLY or SCENES:
        SCENES[name]()
        print(name, "done")
