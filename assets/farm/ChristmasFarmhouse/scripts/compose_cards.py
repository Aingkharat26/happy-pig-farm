"""Compose upgrade-card images (852x400) from transparent cutout renders.
Winter backdrop: sky gradient, sun glow, snowy hills with pines, falling snow,
soft contact shadow, white rim glow around the building, vignette.
Usage: python compose_cards.py <cutout_dir> <out_dir> [W H]
Every *.png in cutout_dir becomes a card with the same name in out_dir.
Deterministic (fixed seeds), so reruns give identical cards."""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

src, dst = sys.argv[1], sys.argv[2]
W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (852, 400)
SS = 2  # supersample the backdrop
os.makedirs(dst, exist_ok=True)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def background(seed):
    w, h = W * SS, H * SS
    rnd = random.Random(seed)
    # sky gradient
    y = np.linspace(0, 1, h)[:, None]
    top, mid, hor = np.array([38, 104, 214]), np.array([92, 168, 240]), np.array([206, 236, 255])
    t1 = np.clip(y / 0.45, 0, 1)
    t2 = np.clip((y - 0.45) / 0.30, 0, 1)
    sky = top + (mid - top) * t1
    sky = sky + (hor - mid) * t2 * (y > 0.45)
    img = np.repeat(sky[:, None, :], w, axis=1).reshape(h, w, 3)
    # warm sun glow behind the building
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.5, h * 0.42
    r = np.sqrt(((xx - cx) / (w * 0.42)) ** 2 + ((yy - cy) / (h * 0.62)) ** 2)
    glow = np.clip(1 - r, 0, 1) ** 2.2
    img = img + (np.array([255, 246, 214]) - img) * glow[..., None] * 0.75
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

    # soft clouds
    cl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(cl)
    for _ in range(7):
        x0 = rnd.uniform(-0.1, 1.0) * w
        y0 = rnd.uniform(0.06, 0.32) * h
        for k in range(5):
            rr = rnd.uniform(0.035, 0.07) * w
            ox = x0 + k * rr * 0.9
            oy = y0 + rnd.uniform(-0.3, 0.3) * rr
            d.ellipse([ox - rr, oy - rr * 0.6, ox + rr, oy + rr * 0.6], fill=(255, 255, 255, 120))
    cl = cl.filter(ImageFilter.GaussianBlur(14 * SS))
    base = Image.alpha_composite(base, cl)

    # far hills with pines, then near snow ground
    def hill(y_base, amp, col, seedk, pines=0, pine_col=None):
        r2 = random.Random(seed * 31 + seedk)
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dd = ImageDraw.Draw(layer)
        ph = [r2.uniform(0, 6.28) for _ in range(3)]
        pts = []
        for i in range(0, w + 8, 8):
            u = i / w
            yv = y_base + amp * (0.5 * math.sin(u * 5.2 + ph[0]) + 0.3 * math.sin(u * 11.0 + ph[1]) + 0.2 * math.sin(u * 2.1 + ph[2]))
            pts.append((i, yv * h))
        if pines:
            for _ in range(pines):
                i = r2.randrange(0, len(pts))
                px, py = pts[i]
                s = r2.uniform(0.035, 0.07) * h
                for tier in range(3):
                    tw = s * (0.55 - tier * 0.13)
                    ty = py - s * (0.35 + tier * 0.33)
                    dd.polygon([(px - tw, ty + s * 0.42), (px + tw, ty + s * 0.42), (px, ty - s * 0.12)], fill=pine_col)
        dd.polygon(pts + [(w, h), (0, h)], fill=col)
        return layer

    base = Image.alpha_composite(base, hill(0.60, 0.035, (214, 234, 250, 255), 1, pines=26, pine_col=(150, 190, 222, 255)))
    base = Image.alpha_composite(base, hill(0.70, 0.028, (232, 244, 253, 255), 2, pines=14, pine_col=(118, 168, 206, 255)))
    # foreground snow with a gentle blue shade toward the bottom
    fg = hill(0.80, 0.018, (248, 252, 255, 255), 3)
    shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sa = np.zeros((h, w, 4), np.uint8)
    yy2 = np.linspace(0, 1, h)[:, None]
    a = (np.clip((yy2 - 0.82) / 0.18, 0, 1) * 70).astype(np.uint8)
    sa[..., 0], sa[..., 1], sa[..., 2] = 170, 205, 240
    sa[..., 3] = np.repeat(a, w, axis=1)
    shade = Image.fromarray(sa)
    fg = Image.alpha_composite(fg, Image.composite(shade, Image.new("RGBA", (w, h)), fg.split()[3]))
    base = Image.alpha_composite(base, fg)
    return base.resize((W, H), Image.LANCZOS)


def snow(seed, front):
    rnd = random.Random(seed * 7 + (1 if front else 0))
    layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    n = 26 if front else 80
    for _ in range(n):
        x, y = rnd.uniform(0, W * SS), rnd.uniform(0, H * SS * 0.92)
        r = rnd.uniform(2.2, 4.4) * SS if front else rnd.uniform(0.9, 2.0) * SS
        al = rnd.randint(150, 235) if front else rnd.randint(110, 200)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, al))
    layer = layer.filter(ImageFilter.GaussianBlur(0.8 * SS if front else 0.4 * SS))
    return layer.resize((W, H), Image.LANCZOS)


def sparkles(seed):
    rnd = random.Random(seed * 13)
    layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(9):
        x, y = rnd.uniform(0.05, 0.95) * W * SS, rnd.uniform(0.05, 0.5) * H * SS
        s = rnd.uniform(5, 10) * SS
        c = (255, 250, 220, 220)
        d.polygon([(x, y - s), (x + s * 0.18, y - s * 0.18), (x + s, y), (x + s * 0.18, y + s * 0.18),
                   (x, y + s), (x - s * 0.18, y + s * 0.18), (x - s, y), (x - s * 0.18, y - s * 0.18)], fill=c)
    return layer.resize((W, H), Image.LANCZOS)


def card(path, out, seed):
    cut = Image.open(path).convert("RGBA")
    # bbox = longest run of occupied columns/rows, so stray slivers at the frame edge are dropped
    a = np.array(cut.split()[3]) > 8

    def run(counts):
        best, start, cur = (0, 0), None, 0
        for i, c in enumerate(list(counts) + [0]):
            if c >= 4 and start is None:
                start = i
            elif c < 4 and start is not None:
                if i - start > best[1] - best[0]:
                    best = (start, i)
                start = None
        return best

    x0b, x1b = run(a.sum(0))
    y0b, y1b = run(a[:, x0b:x1b].sum(1))
    cut = cut.crop((x0b, y0b, x1b, y1b))
    # punch up colour a little
    rgb, al = cut.convert("RGB"), cut.split()[3]
    rgb = ImageEnhance.Color(rgb).enhance(1.12)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.05)
    cut = rgb.convert("RGBA")
    cut.putalpha(al)
    # fit: up to 86% height and 84% width, base sits at 91% of the card
    s = min(H * 0.86 / cut.height, W * 0.84 / cut.width)
    cw, ch = max(1, int(cut.width * s)), max(1, int(cut.height * s))
    cut = cut.resize((cw, ch), Image.LANCZOS)
    x0, y0 = (W - cw) // 2, int(H * 0.91) - ch

    img = background(seed)
    img = Image.alpha_composite(img, snow(seed, False))
    # contact shadow: soft ellipse under the footprint
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.ellipse([x0 + cw * 0.04, y0 + ch - H * 0.075, x0 + cw * 0.96, y0 + ch + H * 0.012], fill=(40, 70, 120, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    img = Image.alpha_composite(img, sh)
    # white rim glow so the building pops off the sky
    a = Image.new("L", (W, H), 0)
    a.paste(cut.split()[3], (x0, y0))
    rim = a.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5))
    glow = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    glow.putalpha(rim.point(lambda v: int(v * 0.55)))
    img = Image.alpha_composite(img, glow)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(cut, (x0, y0), cut)
    img = Image.alpha_composite(img, layer)
    img = Image.alpha_composite(img, snow(seed, True))
    img = Image.alpha_composite(img, sparkles(seed))
    # vignette
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.70)) ** 2)
    v = (np.clip(r - 0.55, 0, 1) ** 1.6 * 150).astype(np.uint8)
    vg = np.zeros((H, W, 4), np.uint8)
    vg[..., 0], vg[..., 1], vg[..., 2], vg[..., 3] = 16, 40, 90, v
    img = Image.alpha_composite(img, Image.fromarray(vg))
    img.convert("RGB").save(out, optimize=True)
    return out


names = sorted(f for f in os.listdir(src) if f.lower().endswith(".png"))
for i, f in enumerate(names):
    print(card(os.path.join(src, f), os.path.join(dst, f), seed=101 + i))
