"""P027 Roblox VFX sprites (system Python + Pillow) -> export/roblox_vfx/textures/*.png

Sprites are white/gold on transparent so ParticleEmitter.Color / Beam.Color can tint them.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "roblox_vfx", "textures")
os.makedirs(OUT, exist_ok=True)
GOLD = (255, 200, 110)
WHITE = (255, 255, 255)


def glow(img, radius, strength=1.0, col=(255, 236, 200)):
    """Soft halo from the blurred alpha only (blurring RGBA directly drags in black -> grey fringes)."""
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(radius))
    a = a.point(lambda v: min(255, int(v * strength)))
    g = Image.new("RGBA", img.size, col + (0,))
    g.putalpha(a)
    return Image.alpha_composite(g, img)


def star_poly(cx, cy, ro, ri, n=5, rot=-math.pi / 2):
    pts = []
    for k in range(2 * n):
        r = ro if k % 2 == 0 else ri
        a = rot + math.pi * k / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def sparkle4(size=256, col=WHITE, thin=0.10):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    d.polygon(star_poly(c, c, size * 0.46, size * thin, 4), fill=col + (255,))
    im = glow(im, size * 0.05, 1.6)
    core = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(core).ellipse((c - size * 0.07, c - size * 0.07, c + size * 0.07, c + size * 0.07), fill=WHITE + (255,))
    return Image.alpha_composite(im, glow(core, size * 0.04, 2.0))


def star5(size=256):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    d.polygon(star_poly(c, c * 1.04, size * 0.40, size * 0.17), fill=GOLD + (255,))
    d.polygon(star_poly(c, c * 1.04, size * 0.24, size * 0.10), fill=(255, 238, 200, 255))
    return glow(im, size * 0.06, 1.4)


def dot(size=128):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size / 2
    px = im.load()
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - c + 0.5, y - c + 0.5) / c
            a = max(0.0, 1 - r) ** 2.2
            px[x, y] = (255, 255, 255, int(255 * a))
    return im


def flipbook(n=4, cell=256):
    sheet = Image.new("RGBA", (cell * n, cell * n), (0, 0, 0, 0))
    for i in range(n * n):
        t = i / (n * n)
        s = 0.35 + 0.65 * math.sin(math.pi * t) ** 0.8         # grow then shrink
        sp = sparkle4(cell, WHITE, 0.08 + 0.05 * math.sin(2 * math.pi * t))
        sp = sp.rotate(t * 90, resample=Image.BICUBIC)
        w = max(1, int(cell * s))
        sp = sp.resize((w, w), Image.LANCZOS)
        cx, cy = (i % n) * cell + (cell - w) // 2, (i // n) * cell + (cell - w) // 2
        sheet.alpha_composite(sp, (cx, cy))
    return sheet


def ring_trail(w=512, h=64):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        v = abs(y - h / 2 + 0.5) / (h / 2)
        for x in range(w):
            u = x / w
            core = max(0.0, 1 - v * 3.0)
            soft = max(0.0, 1 - v) ** 2 * 0.55
            fade = 0.35 + 0.65 * u                      # brighter toward the head of the trail
            a = min(1.0, (core + soft) * fade)
            px[x, y] = (255, 230, 170, int(255 * a))
    d = ImageDraw.Draw(im)
    import random
    random.seed(4)
    for _ in range(46):
        x, y = random.uniform(0, w), random.gauss(h / 2, h * 0.16)
        r = random.uniform(1.0, 2.6)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 255))
    return glow(im, 1.5, 1.2)


def ground_circle(size=1024):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    col = GOLD + (255,)
    for r, wd in ((0.49, 7), (0.465, 3), (0.43, 4), (0.28, 3), (0.25, 5)):
        rr = r * size
        d.ellipse((c - rr, c - rr, c + rr, c + rr), outline=col, width=wd)
    pts = [(c + 0.43 * size * math.cos(-math.pi / 2 + 4 * math.pi * k / 5),
            c + 0.43 * size * math.sin(-math.pi / 2 + 4 * math.pi * k / 5)) for k in range(5)]
    d.line(pts + [pts[0]], fill=col, width=4)
    for k in range(16):
        a = 2 * math.pi * k / 16
        x, y = c + 0.478 * size * math.cos(a), c + 0.478 * size * math.sin(a)
        d.polygon(star_poly(x, y, size * 0.012, size * 0.005, 4 if k % 2 else 5, rot=a), fill=WHITE + (255,))
    for k in range(48):
        a = 2 * math.pi * (k + 0.5) / 48
        x, y = c + 0.265 * size * math.cos(a), c + 0.265 * size * math.sin(a)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=col)
    return glow(im, 6, 1.5)


def soft_glow(size=256, col=(255, 190, 110)):
    im = dot(size)
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r.point(lambda v: col[0]), g.point(lambda v: col[1]), b.point(lambda v: col[2]), a))


files = {
    "T_P027_FX_Sparkle4.png": sparkle4(),
    "T_P027_FX_Star5.png": star5(),
    "T_P027_FX_Dust.png": dot(),
    "T_P027_FX_SparkleFlipbook_4x4.png": flipbook(),
    "T_P027_FX_RingTrail.png": ring_trail(),
    "T_P027_FX_GroundCircle.png": ground_circle(),
    "T_P027_FX_Glow.png": soft_glow(),
}
for n, im in files.items():
    im.save(os.path.join(OUT, n))
# preview strip on dark navy for the hand-off
pv = Image.new("RGBA", (7 * 220, 240), (12, 14, 40, 255))
for i, (n, im) in enumerate(files.items()):
    t = im.copy()
    t.thumbnail((200, 200))
    pv.alpha_composite(t, (i * 220 + 10 + (200 - t.width) // 2, 20 + (200 - t.height) // 2))
pv.convert("RGB").save(os.path.join(ROOT, "renders", "P027_RobloxVFX_Sprites.png"))
print("TEX_OK", list(files))
