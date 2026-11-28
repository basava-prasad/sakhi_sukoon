"""Cut box textures out of the supplied reference artwork (system Python + Pillow).

Run from the project root:  python -I blender-assets/scripts/prepare_textures.py

Reads references/ (never writes there) and writes textures/*.png. Only the
supplied artwork is used: crops are recomposed onto pink sampled from the same
reference, nothing is drawn or lettered by hand.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

WS = Path(__file__).resolve().parents[1]
REF = WS / "references"
OUT = WS / "textures"


def arr(img):
    return np.asarray(img.convert("RGB")).astype(np.float32)


def img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def lid_top():
    """Lid face from the top view. The gift tag and its string cover the
    upper-right corner; the lid design is mirror-symmetric, so that corner is
    replaced by the mirrored upper-left corner, feathered in."""
    face = _lid_face()
    h, w, _ = face.shape
    plane = _lighting_plane(face, exclude_right=520)
    # Transplant only the mirrored detail (art + frame), not its lighting.
    mirrored = face[:, ::-1] - plane[:, ::-1] + plane
    xs = np.arange(w)[None, :]
    ys = np.arange(h)[:, None]
    mx = np.clip((xs - (w - 520)) / 50.0, 0, 1)
    my = np.clip((950 - ys) / 100.0, 0, 1)
    m = (mx * my)[..., None]
    face = face * (1 - m) + mirrored * m
    out = img(face).resize((2048, 1536), Image.LANCZOS)
    out.save(OUT / "lid_top.png")


def _lid_face():
    a = arr(Image.open(REF / "1_top_view.png"))
    x0, x1, y0, y1 = 712, 3288, 552, 2440  # top face only (edges excluded)
    return a[y0:y1, x0:x1].copy()


def _lighting_plane(face, exclude_right=0):
    """Least-squares plane per channel over the plain pink (no foil, no tag)."""
    h, w, _ = face.shape
    yy, xx = np.mgrid[0:h:8, 0:w:8]
    s = face[::8, ::8]
    lum = s.mean(axis=2)
    ok = (lum > 205) & (s[..., 0] - s[..., 2] > 25) & (s[..., 0] - s[..., 2] < 55)
    if exclude_right:
        ok &= xx < w - exclude_right
    A = np.stack([xx[ok], yy[ok], np.ones(ok.sum())], 1).astype(np.float64)
    Y, X = np.mgrid[0:h, 0:w]
    plane = np.empty_like(face)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, s[..., c][ok], rcond=None)
        plane[..., c] = coef[0] * X + coef[1] * Y + coef[2]
    return plane


def _panel(src, face_box, art_boxes, size, places):
    """Plain panel with the face's own vertical gradient, then art crops pasted
    at relative x positions with feathered edges."""
    a = arr(Image.open(REF / src))
    fx0, fy0, fx1, fy1 = face_box
    clean = a[fy0:fy1, fx0:fx0 + 120]  # art-free strip at the left of the face
    column = clean.mean(axis=1)  # (h, 3) vertical gradient
    W, H = size
    col = img(column[:, None, :].repeat(4, axis=1)).resize((4, H), Image.BICUBIC)
    base = arr(col)[:, :1, :].repeat(W, axis=1)
    scale = H / (fy1 - fy0)
    for (bx0, by0, bx1, by1), cx in zip(art_boxes, places):
        crop = a[by0:by1, bx0:bx1]
        # Remove the face gradient from the crop so it sits on our gradient.
        grad = column[by0 - fy0:by1 - fy0][:, None, :]
        delta = crop - grad
        cw, ch = int((bx1 - bx0) * scale), int((by1 - by0) * scale)
        delta_img = Image.fromarray(np.clip(delta + 128, 0, 255).astype(np.uint8)).resize((cw, ch), Image.LANCZOS)
        d = arr(delta_img) - 128
        mask = Image.new("L", (cw, ch), 0)
        mask.paste(255, (12, 12, cw - 12, ch - 12))
        m = arr(mask.filter(ImageFilter.GaussianBlur(6)).convert("RGB")) / 255
        px = int(cx * W - cw / 2)
        py = int((by0 - fy0) * scale)
        base[py:py + ch, px:px + cw] += d * m
    return img(base)


def front():
    # Base front face in the front view: x 500..3500, y 1222..1828 (orig px).
    face = (520, 1232, 3480, 1826)
    arts = [(640, 1400, 990, 1640), (1640, 1260, 2380, 1760), (3110, 1420, 3330, 1600)]
    # Panel is 32 x 8 cm -> 4:1. Place words near the ends like the reference.
    _panel("2_front_view.png", face, arts, (2048, 512), [0.12, 0.5, 0.88]).save(OUT / "base_front.png")


def side():
    face = (870, 1232, 3130, 1826)
    arts = [(1470, 1236, 2660, 1645)]
    _panel("3_side_view.png", face, arts, (1536, 512), [0.5]).save(OUT / "base_side.png")


def logo_alpha():
    """Logo with transparency, keyed off the plain pink of the lid."""
    face = _lid_face()
    plane = _lighting_plane(face, exclude_right=520)
    box = face[368:1448, 548:2048]
    bg = plane[368:1448, 548:2048]
    dist = np.linalg.norm(box - bg, axis=2)
    alpha = np.clip((dist - 9) / 50, 0, 1)
    # Un-mix the pink: c = a*fg + (1-a)*bg  ->  fg = (c - (1-a)bg)/a
    fg = (box - (1 - alpha[..., None]) * bg) / np.maximum(alpha[..., None], 1e-3)
    rgba = np.dstack([np.clip(fg, 0, 255), alpha * 255]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(OUT / "logo_alpha.png")


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _logo(width):
    logo = Image.open(OUT / "logo_alpha.png")
    return logo.resize((width, int(width * logo.height / logo.width)), Image.LANCZOS)


def lid_inner():
    """Inside of the lid: interior pink with the original logo, framed by a
    hairline like the lid top. Image top = lid front edge (up when open)."""
    W, H = 1536, 1152
    im = Image.new("RGBA", (W, H), hexrgb("#f4dcd5") + (255,))
    a = np.asarray(im).astype(np.float32)
    yy = np.linspace(1.0, 0.94, H)[:, None, None]
    a[..., :3] *= yy
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    logo = _logo(int(W * 0.52))
    im.alpha_composite(logo, ((W - logo.width) // 2, (H - logo.height) // 2 - 20))
    _hairline(im, 46, hexrgb("#b98470"), 3)
    im.convert("RGB").save(OUT / "lid_inner.png")


def _hairline(im, inset, rgb, w):
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    W, H = im.size
    d.rectangle((inset, inset, W - inset, H - inset), outline=rgb + (255,), width=w)
    d.rectangle((inset + 14, inset + 14, W - inset - 14, H - inset - 14), outline=rgb + (160,), width=1)


def card_front():
    W, H = 1200, 850
    im = Image.new("RGBA", (W, H), hexrgb("#fbf5ee") + (255,))
    logo = _logo(int(W * 0.56))
    im.alpha_composite(logo, ((W - logo.width) // 2, (H - logo.height) // 2))
    _hairline(im, 38, hexrgb("#c19a72"), 3)
    im.convert("RGB").save(OUT / "card_front.png")


def packaging(name, base, band, line, band_frac=0.36, vertical=False):
    """Unbranded packaging: base colour, soft band and two foil hairlines.
    No lettering or marks: there is no supplied product artwork."""
    S = 512
    im = Image.new("RGB", (S, S), hexrgb(base))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    lo, hi = int(S * (0.5 - band_frac / 2)), int(S * (0.5 + band_frac / 2))
    if vertical:
        d.rectangle((lo, 0, hi, S), fill=hexrgb(band))
        for x in (lo - 10, hi + 8):
            d.rectangle((x, 0, x + 2, S), fill=hexrgb(line))
    else:
        d.rectangle((0, lo, S, hi), fill=hexrgb(band))
        for y in (lo - 10, hi + 8):
            d.rectangle((0, y, S, y + 2), fill=hexrgb(line))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(OUT / f"pack_{name}.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    lid_top()
    front()
    side()
    logo_alpha()
    lid_inner()
    card_front()
    packaging("pads", "#f1cfc8", "#fbf3ec", "#c08a74")
    packaging("mask", "#e5dbee", "#f8f2f6", "#b79bc4")
    packaging("tea", "#d3dcc8", "#f7f1e6", "#b89a6e", vertical=True)
    packaging("choc", "#9a6863", "#e9d5b0", "#c9a77a", band_frac=0.42, vertical=True)
    print("textures written to", OUT)
