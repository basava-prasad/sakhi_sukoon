"""Textures for the paper peony (system Python + numpy + Pillow).

    python -I blender-assets/scripts/prepare_bloom_textures.py <cormorant.ttf> <cormorant-italic.ttf>

Writes textures/bloom/ only. The card uses the existing logo cut-out unchanged.
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rt", HERE / "prepare_realism_textures.py")
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)
TEX = HERE.parent / "textures"
OUT = TEX / "bloom"
rt.OUT = OUT


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def petal():
    """One sheet for every petal: u across, v from base (bottom) to lip (top).
    Hand-dyed paper: cream at the base, soft rose-red through the body, blush at the lip."""
    n = 512
    v = np.linspace(1, 0, n, dtype=np.float32)[:, None].repeat(n, 1)
    u = np.linspace(-1, 1, n, dtype=np.float32)[None, :].repeat(n, 0)
    stops = [(0.0, "#f6d2b4"), (0.16, "#eeb0a0"), (0.42, "#e08f8c"), (0.76, "#e9a7a3"), (1.0, "#f5ccc7")]
    bleed = np.clip(v + 0.035 * rt.noise((n, n), (40, 6), 5) + 0.05 * np.abs(u) ** 2, 0, 1)
    col = np.dstack([np.interp(bleed, [s[0] for s in stops], [hexrgb(s[1])[c] for s in stops]) for c in range(3)])
    vein = rt.noise((n, n), (70, 1.6), 6) * 0.010 + rt.noise((n, n), (22, 0.9), 7) * 0.007
    fibre = rt.unit(rt.blur(rt.strokes(n, 1500, (14, 50), 2, 8), 0.6)) * 0.007
    cloud = rt.noise((n, n), 28, 9) * 0.010
    rt.save(col * (1 + vein + fibre + cloud)[..., None], "petal.png")
    # Fine crepe running to the lip, plus paper tooth.
    crepe = 1.0 * rt.noise((n, n), (60, 2.2), 10) + 0.55 * rt.noise((n, n), (26, 1.1), 11)
    rt.normal(crepe + 0.35 * rt.unit(fibre) + 0.25 * rt.noise((n, n), 1.5, 12), 0.34, "petal_n.png")


def card(regular, italic):
    """Cream cotton card: the original logo, a hairline and the message."""
    w, h = 1200, 800
    im = Image.new("RGBA", (w, h), (251, 245, 237, 255))
    d = ImageDraw.Draw(im)
    foil = (164, 98, 72, 255)
    d.rectangle((40, 40, w - 41, h - 41), outline=(193, 148, 116, 255), width=3)
    logo = Image.open(TEX / "logo_alpha.png")
    lw = 300
    logo = logo.resize((lw, int(lw * logo.height / logo.width)), Image.LANCZOS)
    im.alpha_composite(logo, ((w - lw) // 2, 84))
    f1, f2 = ImageFont.truetype(regular, 138), ImageFont.truetype(italic, 112)
    d.text((w / 2, 455), "A little Sukoon,", font=f1, fill=foil, anchor="mm")
    d.text((w / 2, 600), "just for you.", font=f2, fill=foil, anchor="mm")
    im.convert("RGB").save(OUT / "bloom_card.png", optimize=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    petal()
    card(*sys.argv[1:3])
    print("bloom textures written to", OUT)
