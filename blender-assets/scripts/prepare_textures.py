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


# ------------------------------------------------------------ product art
# Printed surfaces are cut from the product photographs in references/.
# Fabric, fur and baked surfaces are procedural (colour sampled by eye from
# the same photographs); nothing is lettered by hand.

def _ref(name):
    return Image.open(REF / name).convert("RGB")


def gift_card():
    """The striped 'You're the best' card, rectified from the top-down photo.
    Flowers cover two corners; the stripes run straight across, so those
    areas are refilled from clean columns of the same rows."""
    W, H = 1500, 1000
    card = _ref("gift_card2.jpeg").transform(
        (W, H), Image.QUAD, (72, 313, 140, 975, 1035, 972, 1058, 313), Image.BICUBIC)
    a = arr(card)

    def refill(x0, x1, y0, src_x0):
        w = x1 - x0
        a[y0:, x0:x1] = a[y0:, src_x0:src_x0 + w]
    refill(0, 135, 360, 140)          # left flower
    refill(1210, W, 640, 1080)        # bottom-right flower
    refill(1330, W, 0, 1200)          # right edge, any petal shadow
    img(a).save(OUT / "gift_card.png")


def sachet():
    """Hot-chocolate sachet front. The third-party wordmark is painted out
    (rows interpolated from the plain purple either side); the sachet's own
    cup illustration, crimp bands and colours are kept."""
    a = arr(_ref("dark_chocolate_sachet_inside_box.jpeg").crop((62, 68, 990, 1012)))
    h, w, _ = a.shape
    # Wordmark box (crop coordinates), interpolated row by row.
    x0, x1, y0, y1 = 88, 550, 58, 300
    t = np.linspace(0, 1, x1 - x0)[None, :, None]
    left = a[y0:y1, x0 - 6:x0].mean(axis=1, keepdims=True)
    right = a[y0:y1, x1:x1 + 6].mean(axis=1, keepdims=True)
    fill = left * (1 - t) + right * t
    fill += np.random.default_rng(3).normal(0, 1.2, fill.shape)
    m = np.ones((y1 - y0, x1 - x0, 1))
    feather = 10
    xs, ys = np.arange(x1 - x0)[None, :], np.arange(y1 - y0)[:, None]
    ramp = np.clip(np.minimum(np.minimum(xs, x1 - x0 - 1 - xs), np.minimum(ys, y1 - y0 - 1 - ys)) / feather, 0, 1)
    m *= ramp[..., None]
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + fill * m
    # The body is narrower than the seals: extend purple over the white margins.
    lum = a.mean(axis=2)
    for y in range(h):
        purple = np.where(lum[y] < 200)[0]
        if purple.size:
            l, r = purple[0], purple[-1]
            a[y, :l] = a[y, l + 2]
            a[y, r + 1:] = a[y, r - 2]
    img(a).resize((1024, 1040), Image.LANCZOS).save(OUT / "sachet.png")


def pad_wrap():
    """Individually wrapped pad, pale pink floral print. The photo's soft
    shading is removed (high-pass) so only the printed florals remain; the
    wrapper's folds and seals come from the geometry."""
    im = _ref("pads.jpeg").rotate(-3, Image.BICUBIC, center=(272, 500)).crop((190, 362, 366, 640))
    a = arr(im)
    shade = arr(im.filter(ImageFilter.GaussianBlur(18)))
    white = np.array([250, 246, 244], np.float32)
    detail = a - shade                      # print lines (negative = pinker/darker)
    a = white + detail * 2.2
    img(a).resize((512, 809), Image.LANCZOS).save(OUT / "pad_wrap.png")


def device_label():
    _ref("roll_on_wax.jpeg").crop((378, 130, 502, 304)).resize((256, 360), Image.LANCZOS).save(OUT / "device_label.png")


STICKERS = [
    # name, crop box in cute_stickers.jpeg, outline style
    ("girl", (268, 318, 468, 472), "blob"),
    ("yes", (368, 195, 522, 302), "blob"),
    ("sun", (640, 165, 826, 330), "blob"),
    ("burger", (640, 368, 798, 498), "round"),
    ("bath", (578, 500, 808, 606), "rect"),
    ("star", (392, 540, 470, 612), "star"),
]


def _sticker_radius(style, theta, ax, ay, seed):
    """Outline radius (cell units) at angle theta for an ellipse-like die cut."""
    c, s = np.cos(theta), np.sin(theta)
    if style == "rect":
        n = 5.0
        r = (np.abs(c / ax) ** n + np.abs(s / ay) ** n) ** (-1 / n)
    else:
        r = 1 / np.sqrt((c / ax) ** 2 + (s / ay) ** 2)
    if style == "star":
        r = r * (0.72 + 0.28 * np.cos(5 * (theta - np.pi / 2))) ** 0.8
    elif style == "blob":
        rng = np.random.default_rng(seed)
        for k, amp in ((3, 0.035), (5, 0.025), (7, 0.015)):
            r = r * (1 + amp * np.sin(k * theta + rng.uniform(0, 6.28)))
    return r


def stickers():
    """Die-cut stickers: art cut from the sticker photo inside a white border.
    Writes an atlas (3 x 2 cells) and the outlines the builder extrudes."""
    import json
    from PIL import ImageDraw
    cell, cols = 512, 3
    atlas = Image.new("RGB", (cell * cols, cell * 2), (251, 250, 247))
    src = _ref("cute_stickers.jpeg")
    meta = []
    theta = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    for i, (name, box, style) in enumerate(STICKERS):
        cx0, cy0 = (i % cols) * cell, (i // cols) * cell
        bw, bh = box[2] - box[0], box[3] - box[1]
        k = max(bw, bh)
        ax, ay = 0.46 * bw / k, 0.46 * bh / k
        outer = _sticker_radius(style, theta, ax, ay, i)
        border = 0.035
        inner = outer - border
        # Art fills the inner outline.
        art = src.crop(box).resize((int(cell * 2 * ax), int(cell * 2 * ay)), Image.LANCZOS)
        mask = Image.new("L", art.size, 0)
        pts = [(art.width / 2 + np.cos(t) * r * cell, art.height / 2 - np.sin(t) * r * cell)
               for t, r in zip(theta, inner)]
        ImageDraw.Draw(mask).polygon(pts, fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(1.2))
        atlas.paste(art, (cx0 + cell // 2 - art.width // 2, cy0 + cell // 2 - art.height // 2), mask)
        meta.append({
            "name": name,
            "cell": [i % cols, i // cols],
            "outline": [[float(np.cos(t) * r), float(np.sin(t) * r)] for t, r in zip(theta, outer)],
        })
    atlas.save(OUT / "stickers.png")
    (OUT / "stickers.json").write_text(json.dumps({"cols": cols, "rows": 2, "stickers": meta}))


def _noise(size, cells, seed, octaves=4):
    """Tileable-ish value noise in [0, 1] (bicubic-upsampled random grids)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        n = cells * 2 ** o
        g = rng.random((n, n)).astype(np.float32)
        g = np.tile(g, (3, 3))
        up = Image.fromarray(g).resize((size * 3, size * 3), Image.BICUBIC)
        acc += amp * np.asarray(up)[size:2 * size, size:2 * size]
        total += amp
        amp *= 0.5
    acc /= total
    return (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)


def _normal_map(height, strength, name):
    gy, gx = np.gradient(height.astype(np.float32))
    n = np.dstack([-gx * strength, gy * strength, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(OUT / name)


def knit():
    """Ribbed cotton knit for the socks: ribs run along the sock (u),
    small knit loops across them; a toe seam near u = 0.9."""
    S = 512
    u = np.linspace(0, 1, S, endpoint=False)[None, :]
    v = np.linspace(0, 1, S, endpoint=False)[:, None]
    ribs = 0.5 + 0.5 * np.cos(2 * np.pi * v * 24)
    loops = np.abs(np.sin(np.pi * (u * 96 + 0.5 * np.sin(2 * np.pi * v * 48))))
    seam = np.exp(-((u - 0.905) / 0.004) ** 2)
    h = 0.75 * ribs + 0.25 * loops * ribs - 0.6 * seam + 0.08 * _noise(S, 16, 5)
    _normal_map(h, 7.0, "knit_n.png")
    base = np.array(hexrgb("#1e5f7c"), np.float32)
    shade = 0.86 + 0.14 * ribs + 0.05 * (_noise(S, 8, 6) - 0.5)
    img(base[None, None, :] * shade[..., None]).save(OUT / "knit.png")


def fur():
    """Short curly plush: a shared normal map and one colour map per toy."""
    S = 512
    h = 0.6 * _noise(S, 48, 11, 3) + 0.4 * _noise(S, 96, 12, 2)
    curls = np.sin(h * 26) * 0.5 + 0.5
    _normal_map(0.5 * h + 0.5 * curls, 9.0, "fur_n.png")
    for name, hexc, seed in (("brown", "#7a4e38", 21), ("blue", "#7b9cc0", 22), ("cream", "#f6f0e6", 23)):
        tint = 0.9 + 0.14 * _noise(S, 24, seed, 3) * (0.6 + 0.4 * curls)
        img(np.array(hexrgb(hexc), np.float32)[None, None, :] * tint[..., None]).save(OUT / f"fur_{name}.png")


def cookie():
    """Baked surface: pale gold centre browning towards the rim, fine crackle
    and sugar speckle. Mapped top-down (planar) onto each cookie."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S] / (S - 1) * 2 - 1
    r = np.sqrt(x ** 2 + y ** 2)
    n1 = _noise(S, 12, 31)
    n2 = _noise(S, 40, 32, 3)
    crack = np.clip(1 - np.abs(n1 - 0.5) / 0.010, 0, 1) * (r < 0.92) * _noise(S, 6, 35)
    centre, rim = np.array(hexrgb("#d9b27c"), np.float32), np.array(hexrgb("#ad7340"), np.float32)
    t = np.clip((r - 0.45) / 0.5, 0, 1) ** 1.6
    col = centre * (1 - t[..., None]) + rim * t[..., None]
    col *= (0.93 + 0.12 * n2)[..., None]
    col *= (1 - 0.10 * crack)[..., None]
    grain = _noise(S, 220, 36, 1)
    col *= (0.95 + 0.09 * grain)[..., None]
    speck = (_noise(S, 160, 33, 1) > 0.86) * 0.12
    col *= (1 - speck)[..., None]
    img(col).save(OUT / "cookie.png")
    h = 0.5 * n2 - 0.35 * crack + 0.45 * grain + 0.3 * _noise(S, 120, 34, 2)
    h = np.asarray(Image.fromarray(h.astype(np.float32)).resize((512, 512), Image.BILINEAR))
    _normal_map(h, 2.5, "cookie_n.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    lid_top()
    front()
    side()
    logo_alpha()
    lid_inner()
    card_front()
    gift_card()
    sachet()
    pad_wrap()
    device_label()
    stickers()
    knit()
    fur()
    cookie()
    print("textures written to", OUT)
