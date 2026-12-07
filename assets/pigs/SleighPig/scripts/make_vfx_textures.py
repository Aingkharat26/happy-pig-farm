"""Generate the P025 VFX textures (white on transparent, tinted in Roblox).
Usage: python make_vfx_textures.py <out_dir>"""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFilter

out = sys.argv[1]
os.makedirs(out, exist_ok=True)


def snowflake(size=256):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    w = max(2, size // 28)
    for k in range(6):
        a = math.pi / 3 * k
        ex, ey = c + math.cos(a) * size * 0.44, c + math.sin(a) * size * 0.44
        d.line([(c, c), (ex, ey)], fill=(255, 255, 255, 255), width=w)
        for r, L in ((0.22, 0.12), (0.33, 0.09)):
            bx, by = c + math.cos(a) * size * r, c + math.sin(a) * size * r
            for s in (-1, 1):
                b = a + s * math.pi / 4
                d.line([(bx, by), (bx + math.cos(b) * size * L, by + math.sin(b) * size * L)], fill=(255, 255, 255, 255), width=w)
    d.ellipse([c - w * 1.6, c - w * 1.6, c + w * 1.6, c + w * 1.6], fill=(255, 255, 255, 255))
    glow = im.filter(ImageFilter.GaussianBlur(size / 40))
    return Image.alpha_composite(glow, im)


def soft_dot(size=128):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = im.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - c, y - c) / c
            a = max(0.0, 1 - r) ** 2.2
            core = max(0.0, 1 - r * 3.2)
            px[x, y] = (255, 255, 255, int(255 * min(1.0, a + core)))
    return im


def sparkle(size=128):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = im.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            dx, dy = abs(x - c) / c, abs(y - c) / c
            star = max(0.0, 1 - (dx * 9 + dy)) + max(0.0, 1 - (dy * 9 + dx))
            r = math.hypot(dx, dy)
            px[x, y] = (255, 255, 255, int(255 * min(1.0, star + max(0.0, 1 - r * 2.4) ** 2)))
    return im


def streak(w=256, h=64):
    """Trail / beam texture: bright core along U with soft edges, a few frost sparkles."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        v = abs(y - (h - 1) / 2) / ((h - 1) / 2)
        a = (1 - v) ** 1.6
        for x in range(w):
            u = x / (w - 1)
            ripple = 0.85 + 0.15 * math.sin(u * 18 + v * 4)
            px[x, y] = (255, 255, 255, int(255 * a * ripple))
    d = ImageDraw.Draw(im)
    for k in range(9):
        x = (k * 61) % w
        y = (k * 23) % h
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255, 255))
    return im


snowflake().save(os.path.join(out, "T_P025_Snowflake.png"))
soft_dot().save(os.path.join(out, "T_P025_Glow.png"))
sparkle().save(os.path.join(out, "T_P025_Sparkle.png"))
streak().save(os.path.join(out, "T_P025_IceStreak.png"))
print("ok", sorted(os.listdir(out)))
