"""Expeditions V2 art set [Expeditions 2026-12-17].

Owner rule: no emoji in game; every icon/scene is a generated image.
Sticker icons reuse the Cozy Valley renderer from gen_coop_booth_icons.py
(cream border, dark-brown outline, flat two-tone fills, soft highlight).
Scenes are painterly layered PIL paintings (sky gradient, glow, parallax hills,
soft clouds, zone props, floating destination island on the right).

Run:  python tools/gen_expedition_art.py
Out:  assets/ui/expeditions_2026-12-17/*.png + contact sheets
"""
from __future__ import annotations

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_coop_booth_icons as G  # noqa: E402
from gen_coop_booth_icons import Part, rgba, star_pts, heart_pts, thick_line, BROWN, CREAM, WHITE  # noqa: E402

OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "assets", "ui", "expeditions_2026-12-17"))
G.OUT_DIR = OUT_DIR
os.makedirs(OUT_DIR, exist_ok=True)

# ============================================================ scene painter
SW, SH = 2048, 640  # working size, saved at 1024x320


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def grad_v(w, h, stops):
    """stops: list of (t, (r,g,b))"""
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                px[0, y] = lerp(c0, c1, (t - t0) / max(1e-6, t1 - t0))
                break
    return img.resize((w, h)).convert("RGBA")


def glow(img, cx, cy, r, col, alpha=200):
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    for i in range(30, 0, -1):
        rr = r * i / 30
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=int(alpha * (1 - i / 30) ** 1.6))
    m = m.filter(ImageFilter.GaussianBlur(r * 0.08))
    img.paste(Image.new("RGBA", img.size, col + (255,)), (0, 0), m)


def layer(img, draw_fn, col, blur=0, alpha=255, shade=None):
    m = Image.new("L", img.size, 0)
    draw_fn(ImageDraw.Draw(m))
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 255:
        m = m.point(lambda v: v * alpha // 255)
    img.paste(Image.new("RGBA", img.size, col + (255,)), (0, 0), m)
    if shade:  # top rim highlight
        rim = ImageChops.subtract(m, ImageChops.offset(m, 0, 10))
        img.paste(Image.new("RGBA", img.size, shade + (255,)), (0, 0), rim.point(lambda v: v * 160 // 255))
    return m


def hills(base_y, amp, freq, seed, w=SW, h=SH):
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]

    def f(d):
        pts = [(0, h)]
        for x in range(0, w + 16, 16):
            y = base_y + amp * (0.6 * math.sin(x / w * freq * 6.28 + ph[0]) + 0.3 * math.sin(x / w * freq * 2.3 * 6.28 + ph[1]) + 0.1 * math.sin(x / w * freq * 5.1 * 6.28 + ph[2]))
            pts.append((x, y))
        pts.append((w, h))
        d.polygon(pts, fill=255)
    return f


def cloud(img, cx, cy, s, col=(255, 255, 255), under=(214, 228, 246), alpha=235):
    blobs = [(-1.0, 0.15, 0.55), (-0.45, -0.25, 0.75), (0.2, -0.35, 0.85), (0.8, -0.05, 0.6), (1.25, 0.2, 0.42), (0.1, 0.2, 0.7)]

    def body(d):
        for bx, by, br in blobs:
            r = br * s
            d.ellipse((cx + bx * s - r, cy + by * s - r, cx + bx * s + r, cy + by * s + r), fill=255)
        d.rounded_rectangle((cx - 1.3 * s, cy, cx + 1.6 * s, cy + 0.55 * s), int(0.25 * s), fill=255)
    m = Image.new("L", img.size, 0)
    body(ImageDraw.Draw(m))
    m = m.filter(ImageFilter.GaussianBlur(s * 0.05)).point(lambda v: v * alpha // 255)
    img.paste(Image.new("RGBA", img.size, under + (255,)), (0, 0), m)
    top = ImageChops.offset(m, 0, -int(s * 0.18))
    top = ImageChops.multiply(top, m)
    img.paste(Image.new("RGBA", img.size, col + (255,)), (0, 0), top)


def sparkles(img, n, area, col, seed, size=(4, 12)):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = area
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        r = rnd.uniform(*size)
        a = rnd.randint(140, 255)
        if rnd.random() < 0.35:
            d.polygon(star_pts(x, y, r * 1.8, r * 0.55, 4, -90), fill=col + (a,))
        else:
            d.ellipse((x - r / 2, y - r / 2, x + r / 2, y + r / 2), fill=col + (a,))


def outline_paint(img, draw_fn, fill, line=(72, 38, 16), lw=7, shade=None, hl=None):
    """cartoon object with brown outline, used for props/island"""
    m = Image.new("L", img.size, 0)
    draw_fn(ImageDraw.Draw(m))
    img.paste(Image.new("RGBA", img.size, line + (255,)), (0, 0), G.dilate(m, lw))
    img.paste(Image.new("RGBA", img.size, fill + (255,)), (0, 0), m)
    if shade:
        rim = ImageChops.subtract(m, ImageChops.offset(m, -18, -18))
        img.paste(Image.new("RGBA", img.size, shade + (255,)), (0, 0), rim)
    if hl:
        hm = Image.new("L", img.size, 0)
        ImageDraw.Draw(hm).ellipse(hl, fill=200)
        img.paste(Image.new("RGBA", img.size, (255, 255, 255, 255)), (0, 0), ImageChops.multiply(hm, m))
    return m


def island(img, cx, cy, w, top_col, top_shade, rock=(150, 104, 70), rock2=(118, 78, 50), deco=None):
    def rockf(d):
        d.polygon([(cx - w / 2, cy), (cx + w / 2, cy), (cx + w * 0.3, cy + w * 0.32), (cx + w * 0.08, cy + w * 0.62), (cx - w * 0.12, cy + w * 0.45), (cx - w * 0.36, cy + w * 0.28)], fill=255)
    outline_paint(img, rockf, rock, shade=rock2)

    def topf(d):
        d.rounded_rectangle((cx - w / 2 - 8, cy - w * 0.12, cx + w / 2 + 8, cy + w * 0.06), int(w * 0.08), fill=255)
    outline_paint(img, topf, top_col, shade=top_shade, hl=(cx - w * 0.4, cy - w * 0.11, cx - w * 0.1, cy - w * 0.06))
    if deco:
        deco(img, cx, cy - w * 0.1, w)


def save_scene(img, name):
    out = img.resize((1024, 320), Image.LANCZOS)
    out.save(os.path.join(OUT_DIR, name + ".png"))
    # thumbnail (square crop from the island side + centre) for zone cards
    return out


# ------------------------------------------------------------ zone painters
def deco_mushroom(img, cx, cy, w):
    def stem(d):
        d.rounded_rectangle((cx - w * 0.07, cy - w * 0.32, cx + w * 0.07, cy), 18, fill=255)
    outline_paint(img, stem, (255, 240, 214), shade=(226, 200, 160))

    def cap(d):
        d.pieslice((cx - w * 0.28, cy - w * 0.55, cx + w * 0.28, cy - w * 0.12), 180, 360, fill=255)
    outline_paint(img, cap, (232, 70, 74), shade=(190, 44, 52), hl=(cx - w * 0.18, cy - w * 0.48, cx - w * 0.05, cy - w * 0.4))
    d = ImageDraw.Draw(img)
    for dx, dy, r in ((-0.15, -0.28, 0.045), (0.05, -0.4, 0.05), (0.17, -0.27, 0.035)):
        x, y, rr = cx + dx * w, cy + dy * w, r * w
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 250, 240, 255))


def scene_mushroom():
    img = grad_v(SW, SH, [(0, (110, 196, 255)), (0.7, (196, 238, 255)), (1, (220, 250, 226))])
    glow(img, 300, 120, 260, (255, 250, 210), 190)
    for x, y, s in ((380, 110, 70), (1050, 80, 55), (1500, 150, 80)):
        cloud(img, x, y, s)
    layer(img, hills(390, 40, 1.4, 1), (150, 214, 170), blur=3)
    layer(img, hills(440, 55, 1.1, 2), (110, 196, 120), shade=(170, 230, 150))
    # giant mushrooms on the mid hills
    for x, y, s, c in ((260, 470, 1.0, (236, 92, 96)), (700, 430, 0.7, (246, 150, 70)), (1180, 455, 0.85, (186, 104, 220))):
        def stem(d, x=x, y=y, s=s):
            d.rounded_rectangle((x - 22 * s, y - 120 * s, x + 22 * s, y + 40), 14, fill=255)
        outline_paint(img, stem, (255, 240, 214), shade=(226, 200, 160))

        def cap(d, x=x, y=y, s=s):
            d.pieslice((x - 95 * s, y - 200 * s, x + 95 * s, y - 60 * s), 180, 360, fill=255)
        outline_paint(img, cap, c, shade=tuple(max(0, v - 40) for v in c), hl=(x - 60 * s, y - 180 * s, x - 15 * s, y - 150 * s))
        dd = ImageDraw.Draw(img)
        for dx, dy, r in ((-45, -110, 13), (10, -150, 15), (50, -105, 11)):
            dd.ellipse((x + dx * s - r * s, y + dy * s - r * s, x + dx * s + r * s, y + dy * s + r * s), fill=(255, 250, 238, 255))
    layer(img, hills(540, 30, 2.2, 3), (86, 170, 92), shade=(140, 210, 120))
    sparkles(img, 40, (0, 380, SW, 640), (255, 255, 200), 4, (4, 9))
    island(img, 1780, 300, 360, (120, 206, 96), (86, 170, 70), deco=deco_mushroom)
    return save_scene(img, "scene_z01")


def deco_palm(img, cx, cy, w):
    def trunk(d):
        thick_line(d, [(cx - w * 0.05, cy), (cx - w * 0.02, cy - w * 0.25), (cx + w * 0.06, cy - w * 0.48)], int(w * 0.06))
    outline_paint(img, trunk, (196, 136, 76), shade=(160, 104, 52))
    for ang in (-160, -120, -60, -20, 20):
        def leaf(d, ang=ang):
            a = math.radians(ang)
            x0, y0 = cx + w * 0.06, cy - w * 0.48
            pts = [(x0, y0)]
            for i in range(1, 9):
                t = i / 8
                pts.append((x0 + math.cos(a) * w * 0.3 * t, y0 + math.sin(a) * w * 0.3 * t + w * 0.12 * t * t))
            thick_line(d, pts, int(w * 0.07))
        outline_paint(img, leaf, (86, 196, 96), shade=(60, 150, 70), lw=5)

    def chest(d):
        d.rounded_rectangle((cx + w * 0.12, cy - w * 0.12, cx + w * 0.32, cy + 4), 10, fill=255)
    outline_paint(img, chest, (206, 132, 60), shade=(160, 96, 40))
    dd = ImageDraw.Draw(img)
    dd.rectangle((cx + w * 0.12, cy - w * 0.08, cx + w * 0.32, cy - w * 0.06), fill=(255, 210, 70, 255))


def scene_treasure():
    img = grad_v(SW, SH, [(0, (86, 190, 250)), (0.55, (180, 236, 255)), (0.62, (64, 190, 214)), (1, (30, 140, 190))])
    glow(img, 1200, 160, 300, (255, 246, 200), 170)
    for x, y, s in ((300, 120, 70), (900, 90, 50), (1480, 140, 75)):
        cloud(img, x, y, s)
    # sea sparkles + waves
    d = ImageDraw.Draw(img)
    rnd = random.Random(9)
    for _ in range(80):
        x, y = rnd.uniform(0, SW), rnd.uniform(410, 640)
        d.line([(x, y), (x + rnd.uniform(20, 60), y)], fill=(220, 250, 255, 180), width=4)
    # small palm islets
    for x, s in ((280, 0.7), (760, 0.5)):
        def sand(dr, x=x, s=s):
            dr.ellipse((x - 150 * s, 420, x + 150 * s, 470), fill=255)
        outline_paint(img, sand, (250, 222, 150), shade=(222, 186, 110), lw=5)
        deco_palm(img, x, 440, 300 * s)
    # pirate ship silhouette
    def hull(dr):
        dr.polygon([(1080, 400), (1330, 400), (1290, 450), (1120, 450)], fill=255)
    outline_paint(img, hull, (120, 74, 46), shade=(90, 54, 30), lw=5)

    def sail(dr):
        dr.polygon([(1200, 250), (1200, 390), (1290, 390)], fill=255)
        dr.polygon([(1190, 270), (1190, 390), (1110, 390)], fill=255)
    outline_paint(img, sail, (250, 244, 226), shade=(220, 210, 186), lw=5)
    d.rectangle((1196, 230, 1203, 400), fill=(72, 38, 16, 255))
    d.polygon([(1203, 232), (1250, 244), (1203, 256)], fill=(40, 40, 46, 255))
    island(img, 1790, 300, 360, (250, 222, 150), (222, 186, 110), deco=deco_palm)
    return save_scene(img, "scene_z02")


def sakura_tree(img, x, y, s):
    def trunk(d):
        thick_line(d, [(x, y), (x + 8 * s, y - 70 * s), (x - 20 * s, y - 130 * s)], int(22 * s))
        thick_line(d, [(x + 8 * s, y - 70 * s), (x + 50 * s, y - 120 * s)], int(14 * s))
    outline_paint(img, trunk, (124, 80, 64), shade=(96, 58, 46), lw=5)
    def crown(d):
        for dx, dy, r in ((-40, -150, 60), (20, -175, 70), (70, -135, 55), (-5, -120, 55), (-80, -115, 45)):
            d.ellipse((x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s), fill=255)
    outline_paint(img, crown, (255, 186, 214), shade=(236, 140, 182), lw=6, hl=(x - 70 * s, y - 210 * s, x - 10 * s, y - 180 * s))


def deco_sakura(img, cx, cy, w):
    sakura_tree(img, cx - w * 0.05, cy, w / 300)
    d = ImageDraw.Draw(img)
    # tiny torii
    x = cx + w * 0.24
    d.rectangle((x - 40, cy - 90, x - 30, cy), fill=(212, 60, 52, 255))
    d.rectangle((x + 30, cy - 90, x + 40, cy), fill=(212, 60, 52, 255))
    d.rectangle((x - 56, cy - 100, x + 56, cy - 88), fill=(212, 60, 52, 255))
    d.rectangle((x - 46, cy - 72, x + 46, cy - 64), fill=(212, 60, 52, 255))


def scene_sakura():
    img = grad_v(SW, SH, [(0, (196, 170, 246)), (0.5, (255, 206, 228)), (1, (255, 236, 220))])
    glow(img, 520, 150, 240, (255, 236, 236), 190)
    # fuji-like mountain
    def mt(d):
        d.polygon([(300, 470), (820, 150), (1340, 470)], fill=255)
    layer(img, mt, (170, 150, 214), blur=2)
    def snow(d):
        d.polygon([(700, 224), (820, 150), (940, 224), (890, 250), (850, 228), (800, 256), (760, 232)], fill=255)
    layer(img, snow, (250, 248, 255))
    for x, y, s in ((200, 110, 55), (1280, 90, 60)):
        cloud(img, x, y, s, under=(240, 214, 236))
    layer(img, hills(450, 30, 1.2, 11), (236, 180, 210), blur=2)
    layer(img, hills(500, 36, 1.6, 12), (150, 200, 140), shade=(190, 230, 170))
    for x, y, s in ((200, 540, 1.0), (560, 520, 0.8), (1100, 530, 0.9), (1380, 545, 0.7)):
        sakura_tree(img, x, y, s)
    # petals
    rnd = random.Random(13)
    d = ImageDraw.Draw(img)
    for _ in range(120):
        x, y = rnd.uniform(0, SW), rnd.uniform(0, SH)
        r = rnd.uniform(5, 11)
        d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(255, 190, 220, rnd.randint(160, 240)))
    island(img, 1790, 300, 360, (150, 204, 130), (110, 170, 100), deco=deco_sakura)
    return save_scene(img, "scene_z03")


def deco_coral(img, cx, cy, w):
    for dx, c in ((-0.22, (255, 120, 150)), (0.0, (255, 170, 90)), (0.2, (190, 120, 240))):
        def br(d, dx=dx):
            x = cx + dx * w
            thick_line(d, [(x, cy), (x, cy - w * 0.25)], 22)
            thick_line(d, [(x, cy - w * 0.12), (x - w * 0.08, cy - w * 0.22)], 16)
            thick_line(d, [(x, cy - w * 0.16), (x + w * 0.08, cy - w * 0.3)], 16)
        outline_paint(img, br, c, shade=tuple(max(0, v - 50) for v in c), lw=5)
    def shell(d):
        d.pieslice((cx - 60, cy - 70, cx + 60, cy + 40), 180, 360, fill=255)
    outline_paint(img, shell, (255, 220, 236), shade=(236, 180, 206))
    glow(img, cx, cy - 30, 70, (255, 255, 255), 230)
    d = ImageDraw.Draw(img)
    d.ellipse((cx - 18, cy - 48, cx + 18, cy - 12), fill=(250, 250, 255, 255))


def scene_abyss():
    img = grad_v(SW, SH, [(0, (40, 150, 210)), (0.5, (20, 80, 160)), (1, (10, 34, 90))])
    # light rays
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    for x in (200, 600, 1000, 1400):
        d.polygon([(x, 0), (x + 120, 0), (x + 420, SH), (x + 200, SH)], fill=70)
    m = m.filter(ImageFilter.GaussianBlur(30))
    img.paste(Image.new("RGBA", img.size, (190, 240, 255, 255)), (0, 0), m)
    layer(img, hills(470, 40, 1.3, 21), (30, 70, 130), blur=3)
    layer(img, hills(540, 40, 1.8, 22), (40, 96, 150), shade=(70, 140, 190))
    # kelp
    rnd = random.Random(23)
    for x in (120, 340, 900, 1300, 1500):
        def kelp(dd, x=x):
            pts = [(x + 26 * math.sin(i / 3), SH - i * 22) for i in range(14)]
            thick_line(dd, pts, 26)
        outline_paint(img, kelp, (70, 180, 110), shade=(46, 140, 86), lw=5)
    # fish
    for x, y, c in ((520, 250, (255, 190, 70)), (760, 320, (255, 120, 140)), (1100, 210, (120, 220, 255))):
        def fish(dd, x=x, y=y):
            dd.ellipse((x - 34, y - 20, x + 34, y + 20), fill=255)
            dd.polygon([(x - 28, y), (x - 62, y - 22), (x - 62, y + 22)], fill=255)
        outline_paint(img, fish, c, shade=tuple(max(0, v - 50) for v in c), lw=5)
        ImageDraw.Draw(img).ellipse((x + 12, y - 8, x + 22, y + 2), fill=(40, 30, 30, 255))
    dd = ImageDraw.Draw(img)
    for _ in range(90):
        x, y, r = rnd.uniform(0, SW), rnd.uniform(0, SH), rnd.uniform(4, 14)
        dd.ellipse((x - r, y - r, x + r, y + r), outline=(220, 246, 255, 200), width=3)
    island(img, 1790, 300, 360, (90, 150, 200), (60, 110, 170), rock=(80, 90, 130), rock2=(56, 62, 100), deco=deco_coral)
    return save_scene(img, "scene_z04")


def crystal(img, x, y, h, w, col, col2):
    def f(d):
        d.polygon([(x - w / 2, y), (x - w / 2, y - h * 0.7), (x, y - h), (x + w / 2, y - h * 0.7), (x + w / 2, y)], fill=255)
    outline_paint(img, f, col, shade=col2, lw=6, hl=(x - w * 0.4, y - h * 0.8, x - w * 0.1, y - h * 0.3))


def deco_ice(img, cx, cy, w):
    for dx, h, ww in ((-0.18, 150, 60), (0.0, 220, 80), (0.17, 140, 56)):
        crystal(img, cx + dx * w, cy, h, ww, (170, 226, 255), (110, 180, 236))


def scene_ice():
    img = grad_v(SW, SH, [(0, (40, 60, 140)), (0.45, (120, 170, 230)), (1, (220, 240, 255))])
    # aurora
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    for k in range(3):
        pts = [(x, 120 + k * 40 + 40 * math.sin(x / 260 + k)) for x in range(0, SW + 20, 20)]
        d.line(pts, fill=150, width=60)
    m = m.filter(ImageFilter.GaussianBlur(26))
    img.paste(Image.new("RGBA", img.size, (120, 255, 200, 255)), (0, 0), m)
    sparkles(img, 80, (0, 0, SW, 300), (255, 255, 255), 31, (3, 7))
    def mts(dd):
        dd.polygon([(0, 470), (260, 220), (520, 470)], fill=255)
        dd.polygon([(400, 470), (760, 180), (1120, 470)], fill=255)
        dd.polygon([(980, 470), (1260, 250), (1540, 470)], fill=255)
    layer(img, mts, (190, 214, 246), blur=2)
    layer(img, hills(500, 25, 1.5, 32), (236, 246, 255), shade=(255, 255, 255))
    for x, h, w in ((180, 170, 60), (240, 120, 46), (820, 200, 70), (880, 130, 50), (1260, 160, 56)):
        crystal(img, x, 560, h, w, (150, 214, 255), (100, 170, 236))
    rnd = random.Random(33)
    dd = ImageDraw.Draw(img)
    for _ in range(70):
        x, y, r = rnd.uniform(0, SW), rnd.uniform(0, SH), rnd.uniform(3, 7)
        dd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 220))
    island(img, 1790, 300, 360, (236, 246, 255), (190, 214, 240), rock=(120, 140, 180), rock2=(90, 106, 150), deco=deco_ice)
    return save_scene(img, "scene_z05")


def deco_forge(img, cx, cy, w):
    def anvil(d):
        d.polygon([(cx - 80, cy - 70), (cx + 90, cy - 70), (cx + 60, cy - 40), (cx + 30, cy - 40), (cx + 40, cy), (cx - 40, cy), (cx - 30, cy - 40), (cx - 60, cy - 40)], fill=255)
    outline_paint(img, anvil, (90, 90, 110), shade=(60, 60, 80))
    def lava(d):
        d.ellipse((cx + 60, cy - 30, cx + 150, cy + 10), fill=255)
    outline_paint(img, lava, (255, 140, 40), shade=(230, 80, 30))
    glow(img, cx + 105, cy - 10, 90, (255, 170, 60), 200)


def scene_volcano():
    img = grad_v(SW, SH, [(0, (90, 40, 80)), (0.5, (230, 100, 60)), (1, (255, 190, 110))])
    glow(img, 700, 300, 380, (255, 160, 80), 200)
    def vol(d):
        d.polygon([(250, 520), (620, 200), (780, 200), (1150, 520)], fill=255)
    outline_paint(img, vol, (80, 50, 60), shade=(56, 34, 44))
    def lavaflow(d):
        thick_line(d, [(700, 205), (690, 300), (730, 380), (700, 470)], 30)
        thick_line(d, [(660, 210), (600, 320), (560, 420)], 22)
    outline_paint(img, lavaflow, (255, 140, 40), shade=(230, 80, 30), lw=4)
    glow(img, 700, 190, 150, (255, 120, 40), 230)
    # smoke
    for x, y, s in ((720, 120, 60), (820, 70, 50), (650, 60, 40)):
        cloud(img, x, y, s, col=(120, 100, 110), under=(80, 66, 76), alpha=200)
    layer(img, hills(520, 30, 1.6, 41), (70, 44, 54), shade=(120, 70, 70))
    sparkles(img, 90, (0, 100, SW, SH), (255, 200, 80), 42, (4, 9))
    island(img, 1790, 300, 360, (90, 70, 80), (66, 50, 60), rock=(110, 70, 60), rock2=(80, 50, 40), deco=deco_forge)
    return save_scene(img, "scene_z06")


def lollipop(img, x, y, s, c):
    d0 = ImageDraw.Draw(img)
    d0.rectangle((x - 6 * s, y - 120 * s, x + 6 * s, y), fill=(250, 246, 236, 255))
    def f(d):
        d.ellipse((x - 50 * s, y - 210 * s, x + 50 * s, y - 110 * s), fill=255)
    outline_paint(img, f, c, shade=tuple(max(0, v - 40) for v in c), lw=6)
    dd = ImageDraw.Draw(img)
    for k in range(3):
        rr = (40 - k * 13) * s
        dd.arc((x - rr, y - 160 * s - rr, x + rr, y - 160 * s + rr), 0 + k * 40, 250 + k * 40, fill=(255, 255, 255, 230), width=int(8 * s))


def deco_cupcake(img, cx, cy, w):
    def base(d):
        d.polygon([(cx - 90, cy - 80), (cx + 90, cy - 80), (cx + 70, cy), (cx - 70, cy)], fill=255)
    outline_paint(img, base, (246, 170, 200), shade=(222, 130, 170))
    def frost(d):
        d.ellipse((cx - 110, cy - 170, cx + 110, cy - 60), fill=255)
        d.ellipse((cx - 60, cy - 220, cx + 60, cy - 120), fill=255)
    outline_paint(img, frost, (255, 250, 240), shade=(240, 220, 214), hl=(cx - 80, cy - 200, cx - 20, cy - 160))
    d = ImageDraw.Draw(img)
    d.ellipse((cx - 22, cy - 250, cx + 22, cy - 206), fill=(232, 50, 70, 255), outline=(72, 38, 16, 255), width=5)


def scene_candy():
    img = grad_v(SW, SH, [(0, (255, 190, 226)), (0.55, (255, 236, 200)), (1, (210, 240, 255))])
    # rainbow arc
    for i, c in enumerate([(255, 120, 120), (255, 190, 100), (255, 236, 120), (140, 220, 140), (120, 190, 255), (190, 150, 255)]):
        m = Image.new("L", img.size, 0)
        r = 560 - i * 26
        ImageDraw.Draw(m).arc((700 - r, 560 - r, 700 + r, 560 + r), 180, 360, fill=170, width=26)
        img.paste(Image.new("RGBA", img.size, c + (255,)), (0, 0), m.filter(ImageFilter.GaussianBlur(3)))
    for x, y, s, c in ((250, 130, 80, (255, 220, 240)), (900, 90, 60, (230, 230, 255)), (1450, 140, 85, (255, 236, 220))):
        cloud(img, x, y, s, col=c, under=(255, 190, 220))
    for x, y, s, c in ((160, 580, 1.0, (255, 110, 150)), (480, 600, 0.8, (120, 200, 255)), (1150, 590, 0.9, (255, 200, 80)), (1400, 610, 0.7, (170, 120, 240))):
        lollipop(img, x, y, s, c)
    for x, y, s in ((300, 560, 90), (800, 590, 110), (1300, 570, 95)):
        cloud(img, x, y, s, col=(255, 236, 246), under=(255, 196, 226))
    sparkles(img, 60, (0, 0, SW, SH), (255, 255, 255), 51, (4, 10))
    island(img, 1790, 300, 360, (255, 236, 246), (255, 196, 226), rock=(206, 140, 100), rock2=(170, 104, 70), deco=deco_cupcake)
    return save_scene(img, "scene_z07")


def gear(img, cx, cy, r, col, col2, teeth=10):
    def f(d):
        pts = []
        for i in range(teeth * 4):
            a = i / (teeth * 4) * 2 * math.pi
            rr = r if (i % 4) in (0, 1) else r * 0.8
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        d.polygon(pts, fill=255)
    m = outline_paint(img, f, col, shade=col2, lw=5)
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3), fill=(72, 38, 16, 255))
    return m


def tower(img, x, y, w, h, col, col2, roof):
    def body(d):
        d.rectangle((x - w / 2, y - h, x + w / 2, y), fill=255)
    outline_paint(img, body, col, shade=col2, lw=6)
    def rf(d):
        d.polygon([(x - w / 2 - 14, y - h), (x, y - h - w * 0.9), (x + w / 2 + 14, y - h)], fill=255)
    outline_paint(img, rf, roof, shade=tuple(max(0, v - 40) for v in roof), lw=6)
    d = ImageDraw.Draw(img)
    for k in range(int(h // 70)):
        yy = y - h + 30 + k * 70
        d.rounded_rectangle((x - w * 0.18, yy, x + w * 0.18, yy + 34), 10, fill=(255, 232, 150, 255), outline=(72, 38, 16, 255), width=4)


def deco_clock(img, cx, cy, w):
    tower(img, cx, cy, 110, 200, (226, 196, 150), (190, 156, 110), (90, 120, 200))
    def face(d):
        d.ellipse((cx - 45, cy - 175, cx + 45, cy - 85), fill=255)
    outline_paint(img, face, (255, 250, 236), shade=(230, 220, 200), lw=5)
    d = ImageDraw.Draw(img)
    d.line([(cx, cy - 130), (cx, cy - 162)], fill=(72, 38, 16, 255), width=6)
    d.line([(cx, cy - 130), (cx + 24, cy - 122)], fill=(72, 38, 16, 255), width=6)
    gear(img, cx + 120, cy - 60, 50, (230, 180, 70), (196, 140, 40))


def scene_clockwork():
    img = grad_v(SW, SH, [(0, (110, 130, 210)), (0.5, (255, 196, 140)), (1, (255, 226, 170))])
    glow(img, 400, 300, 320, (255, 220, 150), 200)
    for x, y, s in ((300, 470, 120), (900, 500, 140), (1400, 480, 120)):
        cloud(img, x, y, s, col=(255, 240, 226), under=(240, 196, 170))
    for x, y, r in ((520, 200, 70), (600, 270, 45), (1350, 180, 60)):
        gear(img, x, y, r, (220, 170, 70), (186, 130, 40))
    for x, h, roof in ((260, 260, (200, 80, 80)), (380, 200, (90, 120, 200)), (1000, 300, (120, 170, 110)), (1120, 220, (200, 80, 80))):
        tower(img, x, 470, 90, h, (236, 210, 170), (200, 166, 120), roof)
    # airship rail lines
    d = ImageDraw.Draw(img)
    d.line([(0, 350), (SW, 330)], fill=(120, 90, 70, 120), width=5)
    island(img, 1790, 300, 360, (236, 210, 170), (200, 166, 120), rock=(150, 120, 110), rock2=(120, 90, 80), deco=deco_clock)
    return save_scene(img, "scene_z08")


def planet(img, x, y, r, col, col2, ring=None):
    def f(d):
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    outline_paint(img, f, col, shade=col2, lw=6, hl=(x - r * 0.6, y - r * 0.6, x - r * 0.1, y - r * 0.2))
    if ring:
        d = ImageDraw.Draw(img)
        d.arc((x - r * 1.7, y - r * 0.45, x + r * 1.7, y + r * 0.45), -10, 190, fill=ring + (255,), width=10)


def pillar(img, x, y, h, col=(200, 190, 230), col2=(160, 150, 200), broken=False):
    def f(d):
        d.rectangle((x - 26, y - h, x + 26, y), fill=255)
        d.rectangle((x - 40, y - h - 20, x + 40, y - h), fill=255)
        if broken:
            d.polygon([(x - 40, y - h - 20), (x + 40, y - h - 20), (x + 10, y - h - 46)], fill=0)
    outline_paint(img, f, col, shade=col2, lw=5)


def deco_portal(img, cx, cy, w):
    pillar(img, cx - 80, cy, 190)
    pillar(img, cx + 80, cy, 190)
    glow(img, cx, cy - 100, 110, (200, 140, 255), 240)
    def ring(d):
        d.ellipse((cx - 60, cy - 170, cx + 60, cy - 30), outline=255, width=20)
    outline_paint(img, ring, (170, 120, 255), shade=(120, 80, 220), lw=5)


def scene_cosmic():
    img = grad_v(SW, SH, [(0, (16, 12, 50)), (0.6, (60, 30, 110)), (1, (120, 60, 150))])
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse((300, 60, 1500, 420), fill=110)
    img.paste(Image.new("RGBA", img.size, (170, 90, 220, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(120)))
    sparkles(img, 220, (0, 0, SW, SH), (255, 255, 255), 61, (2, 7))
    planet(img, 330, 150, 80, (255, 170, 120), (226, 120, 90), ring=(255, 230, 180))
    planet(img, 1250, 120, 45, (120, 200, 255), (80, 150, 220))
    for x, y, h, b in ((200, 520, 180, True), (480, 560, 140, False), (950, 540, 210, True), (1300, 560, 150, False)):
        pillar(img, x, y, h, broken=b)
    layer(img, hills(560, 20, 1.4, 62), (80, 60, 120), shade=(130, 100, 180))
    island(img, 1790, 300, 360, (150, 130, 200), (110, 90, 170), rock=(90, 80, 130), rock2=(66, 56, 100), deco=deco_portal)
    return save_scene(img, "scene_z09")


def deco_palace(img, cx, cy, w):
    for dx, h, ww in ((-110, 120, 56), (110, 120, 56), (0, 175, 90)):
        def b(d, dx=dx, h=h, ww=ww):
            d.rectangle((cx + dx - ww / 2, cy - h, cx + dx + ww / 2, cy), fill=255)
        outline_paint(img, b, (255, 250, 236), shade=(226, 214, 190), lw=6)
        def dome(d, dx=dx, h=h, ww=ww):
            d.pieslice((cx + dx - ww / 2 - 8, cy - h - ww * 0.7, cx + dx + ww / 2 + 8, cy - h + ww * 0.5), 180, 360, fill=255)
        outline_paint(img, dome, (255, 206, 80), shade=(230, 160, 40), lw=6)
        d = ImageDraw.Draw(img)
        d.polygon(star_pts(cx + dx, cy - h - ww * 0.7 - 16, 18, 8), fill=(255, 236, 120, 255), outline=(72, 38, 16, 255))
    glow(img, cx, cy - 150, 160, (255, 236, 160), 150)


def scene_palace():
    img = grad_v(SW, SH, [(0, (26, 30, 90)), (0.55, (90, 70, 170)), (1, (220, 170, 230))])
    sparkles(img, 160, (0, 0, SW, 420), (255, 236, 150), 71, (3, 9))
    # moon
    def moon(d):
        d.ellipse((1200, 50, 1340, 190), fill=255)
    outline_paint(img, moon, (255, 246, 200), shade=(240, 220, 150), lw=5)
    skyc = img.getpixel((1400, 110))
    ImageDraw.Draw(img).ellipse((1245, 35, 1375, 165), fill=skyc)
    glow(img, 1270, 120, 150, (255, 240, 190), 160)
    for x, y, s in ((200, 520, 120), (650, 560, 140), (1100, 530, 130), (1500, 560, 120)):
        cloud(img, x, y, s, col=(255, 240, 250), under=(200, 170, 230))
    # distant palace spires on clouds
    for x, h in ((420, 180), (520, 240), (620, 160)):
        tower(img, x, 470, 60, h, (240, 230, 255), (200, 190, 236), (255, 206, 80))
    island(img, 1790, 300, 360, (255, 246, 250), (220, 200, 236), rock=(200, 170, 220), rock2=(160, 130, 190), deco=deco_palace)
    return save_scene(img, "scene_z10")


SCENES = [scene_mushroom, scene_treasure, scene_sakura, scene_abyss, scene_ice, scene_volcano, scene_candy, scene_clockwork, scene_cosmic, scene_palace]


def zone_thumb(i, scene_img):
    """256x256 rounded thumb: right half of the scene (island) with sticker frame"""
    crop = scene_img.crop((1024 - 360, 0, 1024 - 40, 320)).resize((236, 236), Image.LANCZOS)
    S = 256
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    mask = Image.new("L", (236, 236), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 235, 235), 48, fill=255)
    frame = Image.new("L", (S, S), 0)
    ImageDraw.Draw(frame).rounded_rectangle((2, 2, S - 3, S - 3), 58, fill=255)
    out.paste(Image.new("RGBA", (S, S), CREAM), (0, 0), frame)
    inner = Image.new("L", (S, S), 0)
    ImageDraw.Draw(inner).rounded_rectangle((7, 7, S - 8, S - 8), 54, fill=255)
    out.paste(Image.new("RGBA", (S, S), BROWN), (0, 0), inner)
    out.paste(crop, (10, 10), mask)
    out.save(os.path.join(OUT_DIR, f"zone_z{i:02d}.png"))


# ============================================================ sticker icons (via G.render)
def potion(name, liquid, liquid2, mark=None, star_col=None):
    glass = rgba(226, 244, 255)

    def flask(d):
        d.ellipse((220, 340, 804, 900), fill=255)
        d.rectangle((410, 180, 614, 420), fill=255)

    def fluid(d):
        d.chord((250, 370, 774, 870), 10, 170, fill=255)
        d.ellipse((260, 520, 764, 870), fill=255)

    parts = [
        Part(flask, glass, rgba(184, 214, 236), (300, 420, 420, 520)),
        Part(fluid, liquid, liquid2, inner=8),
        Part(lambda d: d.rounded_rectangle((380, 110, 644, 220), 30, fill=255), rgba(196, 128, 70), rgba(160, 96, 48)),
    ]
    if star_col:
        parts.append(Part(lambda d: d.polygon(star_pts(512, 660, 150, 66), fill=255), star_col, None, inner=8))

    def extra(img):
        if mark:
            mark(img)
    return G.render(parts, name, extra)


def arrows_mark(img):
    d = ImageDraw.Draw(img)
    d.arc((380, 540, 644, 804), 200, 340, fill=WHITE, width=34)
    d.arc((380, 540, 644, 804), 20, 160, fill=WHITE, width=34)
    d.polygon([(620, 560), (670, 640), (586, 640)], fill=WHITE)
    d.polygon([(404, 784), (354, 704), (438, 704)], fill=WHITE)


def icons_items():
    out = []
    # I033 Vitality Tonic (heart in green potion)
    def heart_mark(img):
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).polygon(heart_pts(512, 650, 8), fill=255)
        img.paste(Image.new("RGBA", img.size, BROWN), (0, 0), G.dilate(m, 10))
        img.paste(Image.new("RGBA", img.size, (255, 110, 150, 255)), (0, 0), m)
    out.append(potion("item_I033_vitality_tonic", rgba(110, 220, 120), rgba(70, 176, 86), heart_mark))
    # I034 Focus re-stat: blue potion + target
    def target(img):
        d = ImageDraw.Draw(img)
        for r, c in ((150, BROWN), (130, WHITE), (90, (232, 72, 80, 255)), (55, WHITE), (25, (232, 72, 80, 255))):
            d.ellipse((512 - r, 670 - r, 512 + r, 670 + r), fill=c)
    out.append(potion("item_I034_focus_restat", rgba(90, 170, 240), rgba(56, 128, 210), target))
    # I035 Prime re-stat: violet + arrows + star
    out.append(potion("item_I035_prime_restat", rgba(176, 110, 236), rgba(132, 74, 200), arrows_mark))
    # I036 Cap reroll: rainbow-gold + crown star
    def crown(img):
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).polygon([(352, 760), (352, 600), (432, 670), (512, 560), (592, 670), (672, 600), (672, 760)], fill=255)
        img.paste(Image.new("RGBA", img.size, BROWN), (0, 0), G.dilate(m, 10))
        img.paste(Image.new("RGBA", img.size, (255, 214, 60, 255)), (0, 0), m)
        d = ImageDraw.Draw(img)
        for x in (352, 512, 672):
            d.ellipse((x - 26, 540 + (40 if x != 512 else 0) - 26 + (30 if x != 512 else 0), x + 26, 540 + (40 if x != 512 else 0) + 26 + (30 if x != 512 else 0)), fill=(255, 110, 150, 255), outline=BROWN, width=8)
    out.append(potion("item_I036_cap_reroll", rgba(255, 150, 200), rgba(200, 100, 220), crown))
    # I037 speed-up ticket
    def ticket(d):
        d.rounded_rectangle((140, 300, 884, 724), 60, fill=255)
    def bolt(d):
        d.polygon([(560, 360), (420, 540), (500, 540), (450, 680), (610, 480), (530, 480), (590, 360)], fill=255)
    out.append(G.render([Part(ticket, rgba(255, 210, 90), rgba(236, 160, 50), (200, 330, 400, 400)), Part(bolt, rgba(255, 250, 236), rgba(236, 220, 190))], "item_I037_speed_ticket"))
    return out


MAT_SPECS = [
    # id, kind, colours
    ("M101", "mushroom", (232, 70, 74), (190, 44, 52)),
    ("M102", "clover", (110, 210, 110), (70, 168, 80)),
    ("M103", "coin", (255, 204, 64), (230, 150, 30)),
    ("M104", "map", (246, 226, 180), (214, 186, 130)),
    ("M105", "petal", (255, 180, 214), (236, 130, 182)),
    ("M106", "lantern", (255, 150, 80), (226, 100, 50)),
    ("M107", "pearl", (250, 246, 255), (210, 200, 236)),
    ("M108", "coral", (255, 120, 150), (220, 80, 110)),
    ("M109", "shard", (170, 226, 255), (110, 180, 236)),
    ("M110", "aurora", (140, 255, 210), (90, 190, 220)),
    ("M111", "ore", (255, 140, 60), (200, 70, 40)),
    ("M112", "scale", (230, 70, 70), (170, 40, 50)),
    ("M113", "candy", (255, 140, 190), (230, 90, 150)),
    ("M114", "sugar", (190, 150, 255), (150, 110, 230)),
    ("M115", "gear", (230, 180, 70), (196, 140, 40)),
    ("M116", "core", (100, 220, 255), (60, 160, 220)),
    ("M117", "stardust", (255, 230, 120), (236, 180, 60)),
    ("M118", "nebula", (190, 110, 240), (140, 70, 200)),
    ("M119", "feather", (255, 250, 236), (230, 214, 190)),
    ("M120", "heart_star", (255, 200, 80), (240, 140, 60)),
]


def mat_icon(mid, kind, c, c2):
    c, c2 = c + (255,), c2 + (255,)
    P = []
    if kind == "mushroom":
        P = [Part(lambda d: d.rounded_rectangle((420, 480, 604, 860), 60, fill=255), rgba(255, 240, 214), rgba(226, 200, 160)),
             Part(lambda d: d.pieslice((170, 170, 854, 700), 180, 360, fill=255), c, c2, (280, 230, 440, 330))]
    elif kind == "clover":
        def leaves(d):
            for dx, dy in ((-150, -120), (150, -120), (0, -260), (0, 30)):
                d.polygon(heart_pts(512 + dx * 0.9, 470 + dy * 0.9 + 60, 9), fill=255)
        P = [Part(lambda d: thick_line(d, [(512, 600), (560, 880)], 50), rgba(80, 160, 80), inner=8), Part(leaves, c, c2, (330, 250, 440, 330))]
    elif kind == "coin":
        P = [Part(lambda d: d.ellipse((170, 170, 854, 854), fill=255), c, c2, (260, 240, 420, 340)),
             Part(lambda d: d.ellipse((280, 280, 744, 744), fill=255), rgba(255, 220, 110), rgba(240, 176, 52), inner=12)]
    elif kind == "map":
        P = [Part(lambda d: d.polygon([(180, 220), (840, 180), (800, 820), (220, 860)], fill=255), c, c2, (240, 240, 400, 320))]
    elif kind == "petal":
        P = [Part(lambda d: d.polygon(heart_pts(512, 560, 22), fill=255), c, c2, (330, 300, 460, 400))]
    elif kind == "lantern":
        P = [Part(lambda d: d.ellipse((240, 200, 784, 860), fill=255), c, c2, (320, 260, 460, 360)),
             Part(lambda d: d.rounded_rectangle((400, 130, 624, 230), 30, fill=255), rgba(196, 128, 70), rgba(160, 96, 48))]
    elif kind == "pearl":
        P = [Part(lambda d: d.pieslice((130, 280, 894, 980), 180, 360, fill=255), rgba(255, 200, 220), rgba(236, 160, 190)),
             Part(lambda d: d.ellipse((330, 300, 694, 664), fill=255), c, c2, (400, 360, 500, 440))]
    elif kind == "coral":
        def br(d):
            thick_line(d, [(512, 880), (512, 300)], 110)
            thick_line(d, [(512, 560), (300, 330)], 90)
            thick_line(d, [(512, 470), (730, 220)], 90)
        P = [Part(br, c, c2)]
    elif kind in ("shard", "aurora", "core"):
        P = [Part(lambda d: d.polygon([(512, 110), (780, 420), (650, 900), (374, 900), (244, 420)], fill=255), c, c2, (380, 220, 470, 420))]
    elif kind == "ore":
        P = [Part(lambda d: d.polygon([(200, 520), (330, 260), (640, 200), (840, 420), (760, 800), (360, 840)], fill=255), rgba(110, 80, 80), rgba(80, 56, 56)),
             Part(lambda d: d.polygon([(380, 420), (560, 360), (640, 560), (450, 640)], fill=255), c, c2, inner=8)]
    elif kind == "scale":
        P = [Part(lambda d: (d.ellipse((220, 180, 804, 760), fill=255), d.polygon([(220, 470), (804, 470), (512, 900)], fill=255)), c, c2, (300, 240, 440, 340))]
    elif kind == "candy":
        P = [Part(lambda d: (d.polygon([(130, 380), (290, 512), (130, 644)], fill=255), d.polygon([(894, 380), (734, 512), (894, 644)], fill=255)), rgba(255, 220, 120), rgba(236, 180, 70)),
             Part(lambda d: d.ellipse((270, 300, 754, 724), fill=255), c, c2, (330, 340, 460, 420))]
    elif kind == "sugar":
        P = [Part(lambda d: d.rounded_rectangle((220, 220, 804, 804), 90, fill=255), c, c2, (280, 260, 440, 340))]
    elif kind == "gear":
        def g(d):
            pts = []
            for i in range(48):
                a = i / 48 * 2 * math.pi
                rr = 380 if (i % 4) in (0, 1) else 300
                pts.append((512 + rr * math.cos(a), 512 + rr * math.sin(a)))
            d.polygon(pts, fill=255)
        P = [Part(g, c, c2, (300, 240, 420, 320)), Part(lambda d: d.ellipse((410, 410, 614, 614), fill=255), BROWN, inner=0)]
    elif kind == "stardust":
        P = [Part(lambda d: d.polygon(star_pts(430, 560, 330, 140), fill=255), c, c2, (330, 380, 420, 460)),
             Part(lambda d: d.polygon(star_pts(760, 280, 150, 64), fill=255), rgba(255, 250, 200), rgba(240, 200, 90))]
    elif kind == "nebula":
        P = [Part(lambda d: d.ellipse((170, 170, 854, 854), fill=255), c, c2, (280, 240, 440, 340)),
             Part(lambda d: d.polygon(star_pts(512, 512, 170, 70), fill=255), rgba(255, 240, 255), rgba(230, 200, 240), inner=8)]
    elif kind == "feather":
        def f(d):
            d.polygon([(780, 150), (870, 230), (420, 800), (260, 860), (300, 700)], fill=255)
        P = [Part(f, c, c2, (600, 230, 720, 320)), Part(lambda d: thick_line(d, [(250, 880), (800, 200)], 26), rgba(230, 190, 120), inner=6)]
    elif kind == "heart_star":
        P = [Part(lambda d: d.polygon(heart_pts(512, 520, 22), fill=255), rgba(255, 110, 150), rgba(222, 70, 116), (320, 290, 450, 390)),
             Part(lambda d: d.polygon(star_pts(512, 520, 170, 72), fill=255), c, c2, inner=8)]
    return G.render(P, f"mat_{mid}")


TIER_COL = {
    "bronze": ((214, 140, 80), (170, 100, 50)),
    "silver": ((214, 224, 236), (160, 172, 190)),
    "gold": ((255, 204, 64), (230, 150, 30)),
    "rainbow": ((200, 130, 255), (150, 90, 220)),
}


def chest_icon(tier, opened):
    c, c2 = TIER_COL[tier]
    c, c2 = c + (255,), c2 + (255,)
    wood, wood2 = rgba(176, 110, 60), rgba(140, 80, 40)
    parts = [Part(lambda d: d.rounded_rectangle((170, 470, 854, 860), 50, fill=255), wood, wood2, (220, 500, 380, 560))]
    if opened:
        parts.append(Part(lambda d: d.polygon([(190, 470), (834, 470), (900, 230), (250, 170)], fill=255), wood, wood2))
    else:
        parts.append(Part(lambda d: d.pieslice((170, 250, 854, 690), 180, 360, fill=255), wood, wood2, (240, 300, 400, 360)))
    parts += [
        Part(lambda d: d.rectangle((170, 460, 854, 520), fill=255), c, c2, inner=8),
        Part(lambda d: d.rectangle((260, 470, 330, 860), fill=255), c, c2, inner=8),
        Part(lambda d: d.rectangle((694, 470, 764, 860), fill=255), c, c2, inner=8),
        Part(lambda d: d.rounded_rectangle((440, 430, 584, 600), 24, fill=255), c, c2, inner=8),
    ]

    def extra(img):
        if opened:
            m = Image.new("L", img.size, 0)
            ImageDraw.Draw(m).polygon([(240, 470), (784, 470), (900, 40), (120, 40)], fill=150)
            m = m.filter(ImageFilter.GaussianBlur(40))
            glowcol = (255, 240, 160, 255) if tier != "rainbow" else (255, 200, 255, 255)
            gl = Image.new("RGBA", img.size, glowcol[:3] + (0,))
            gl.putalpha(m)
            img.alpha_composite(gl)
            d = ImageDraw.Draw(img)
            for x, y, r in ((400, 260, 60), (620, 200, 50), (520, 120, 36)):
                d.polygon(star_pts(x, y, r, r * 0.42), fill=(255, 250, 220, 255))
        if tier == "rainbow":
            d = ImageDraw.Draw(img)
            for i, col in enumerate([(255, 110, 110), (255, 200, 90), (120, 210, 120), (110, 170, 255)]):
                d.rectangle((300 + i * 110, 640, 380 + i * 110, 700), fill=col + (255,))
    return G.render(parts, f"chest_{tier}_{'open' if opened else 'closed'}", extra)


def tier_badge(tier):
    c, c2 = TIER_COL[tier]
    parts = [Part(lambda d: d.polygon(star_pts(512, 540, 400, 250, 8, -90), fill=255), c + (255,), c2 + (255,), (330, 260, 460, 340)),
             Part(lambda d: d.ellipse((300, 330, 724, 754), fill=255), rgba(255, 250, 236), rgba(232, 220, 196), inner=10)]

    def extra(img):
        G.stroke_text(img, (512, 545), {"bronze": "B", "silver": "S", "gold": "G", "rainbow": "R"}[tier], 300, fill=c + (255,))
    return G.render(parts, f"tier_{tier}", extra)


def state_icons():
    out = []
    out.append(G.render([Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), rgba(104, 196, 84), rgba(70, 156, 56), (260, 240, 420, 340)),
                         Part(lambda d: thick_line(d, [(330, 520), (460, 650), (700, 380)], 110), WHITE, inner=10)], "state_ready"))
    out.append(G.render(airship_parts(scale=0.8, dx=0, dy=40), "state_expedition"))

    def moon(d):
        d.ellipse((170, 170, 854, 854), fill=255)
    def cut(img):
        pass
    parts = [Part(moon, rgba(140, 150, 240), rgba(100, 110, 210), (260, 240, 420, 340))]

    def zz(img):
        G.stroke_text(img, (430, 560), "Z", 360)
        G.stroke_text(img, (690, 360), "z", 220)
    out.append(G.render(parts, "state_resting", zz))
    return out


def airship_parts(scale=1.0, dx=0, dy=0):
    def T(x0, y0, x1, y1):
        cx, cy = 512, 512
        return (cx + (x0 - cx) * scale + dx, cy + (y0 - cy) * scale + dy, cx + (x1 - cx) * scale + dx, cy + (y1 - cy) * scale + dy)
    balloon = Part(lambda d: d.ellipse(T(130, 120, 894, 520), fill=255), rgba(255, 236, 200), rgba(236, 196, 150), T(220, 170, 420, 250))
    stripe = Part(lambda d: d.ellipse(T(380, 130, 644, 510), fill=255), rgba(255, 150, 70), rgba(226, 110, 40), inner=8)
    fin = Part(lambda d: d.polygon([T(150, 320, 0, 0)[:2], T(40, 200, 0, 0)[:2], T(40, 440, 0, 0)[:2]], fill=255), rgba(232, 84, 84), rgba(196, 56, 60))
    gond = Part(lambda d: d.polygon([T(320, 600, 0, 0)[:2], T(704, 600, 0, 0)[:2], T(650, 800, 0, 0)[:2], T(374, 800, 0, 0)[:2]], fill=255), rgba(196, 128, 70), rgba(160, 96, 48))
    ropes = Part(lambda d: (d.line([T(380, 500, 0, 0)[:2], T(360, 600, 0, 0)[:2]], fill=255, width=int(24 * scale)), d.line([T(644, 500, 0, 0)[:2], T(664, 600, 0, 0)[:2]], fill=255, width=int(24 * scale))), rgba(120, 80, 50), inner=0)
    return [fin, ropes, balloon, stripe, gond]


def airship_layers():
    """Two layers for the travel UI: back (balloon + gondola back wall), front (gondola front rim).
    Pigs (ViewportFrames) sit between them."""
    W, H = 1024, 768
    for name, front in (("airship_back", False), ("airship_front", True)):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        def poly(pts, fill, shade=None, lw=12):
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).polygon(pts, fill=255)
            img.paste(Image.new("RGBA", (W, H), BROWN), (0, 0), G.dilate(m, lw))
            img.paste(Image.new("RGBA", (W, H), fill), (0, 0), m)
            if shade:
                rim = ImageChops.subtract(m, ImageChops.offset(m, -20, -20))
                img.paste(Image.new("RGBA", (W, H), shade), (0, 0), rim)
        def ell(box, fill, shade=None, hl=None, lw=12):
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).ellipse(box, fill=255)
            img.paste(Image.new("RGBA", (W, H), BROWN), (0, 0), G.dilate(m, lw))
            img.paste(Image.new("RGBA", (W, H), fill), (0, 0), m)
            if shade:
                rim = ImageChops.subtract(m, ImageChops.offset(m, -24, -24))
                img.paste(Image.new("RGBA", (W, H), shade), (0, 0), rim)
            if hl:
                hm = Image.new("L", (W, H), 0)
                ImageDraw.Draw(hm).ellipse(hl, fill=220)
                img.paste(Image.new("RGBA", (W, H), WHITE), (0, 0), ImageChops.multiply(hm, m))
        if not front:
            # tail fin + propeller
            poly([(170, 230), (40, 120), (40, 340)], rgba(232, 84, 84), rgba(196, 56, 60))
            poly([(170, 230), (70, 230), (40, 270), (170, 260)], rgba(255, 150, 70))
            # ropes
            d = ImageDraw.Draw(img)
            for x0, x1 in ((330, 300), (512, 512), (694, 724)):
                d.line([(x0, 380), (x1, 520)], fill=BROWN, width=12)
            # balloon
            ell((140, 40, 900, 420), rgba(255, 238, 206), rgba(236, 196, 150), (240, 80, 470, 170))
            for k, (a, b) in enumerate(((330, 450), (574, 694))):
                m = Image.new("L", (W, H), 0)
                ImageDraw.Draw(m).ellipse((140, 40, 900, 420), fill=255)
                band = Image.new("L", (W, H), 0)
                ImageDraw.Draw(band).rectangle((a, 0, b, H), fill=255)
                bm = ImageChops.multiply(m, band)
                img.paste(Image.new("RGBA", (W, H), (255, 150, 70, 255)), (0, 0), bm)
            d.ellipse((470, 180, 560, 270), fill=(255, 214, 60, 255), outline=BROWN, width=10)
            # gondola back wall (darker)
            poly([(250, 520), (774, 520), (774, 600), (250, 600)], rgba(150, 92, 50), None, 10)
            # propeller
            ell((880, 200, 930, 260), rgba(200, 200, 210))
        else:
            # gondola front: basket with wood planks + gold rim, top edge low so pig heads show
            poly([(230, 600), (794, 600), (740, 740), (284, 740)], rgba(196, 128, 70), rgba(160, 96, 48))
            d = ImageDraw.Draw(img)
            for y in (640, 690):
                d.line([(250, y), (774, y)], fill=(150, 92, 50, 255), width=8)
            poly([(214, 580), (810, 580), (810, 620), (214, 620)], rgba(255, 204, 64), rgba(230, 150, 30), 10)
            d.ellipse((280, 740, 330, 790), fill=BROWN)
            d.ellipse((694, 740, 744, 790), fill=BROWN)
        img.save(os.path.join(OUT_DIR, name + ".png"))


def incident_icons():
    out = []
    # sunken chest
    out.append(chest_like("inc_sunken_chest", rgba(100, 170, 220)))
    # storm cloud + bolt
    def cl(d):
        for x, y, r in ((360, 470, 180), (560, 400, 220), (720, 500, 160)):
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        d.rounded_rectangle((200, 480, 860, 660), 90, fill=255)
    out.append(G.render([Part(cl, rgba(150, 160, 190), rgba(110, 120, 150), (300, 280, 440, 360)),
                         Part(lambda d: d.polygon([(560, 560), (430, 780), (520, 780), (460, 950), (650, 720), (560, 720), (620, 560)], fill=255), rgba(255, 214, 60), rgba(244, 164, 36))], "inc_storm"))
    # rare ore node / mushroom
    out.append(G.render([Part(lambda d: d.polygon([(160, 860), (300, 520), (520, 420), (760, 520), (870, 860)], fill=255), rgba(130, 110, 100), rgba(96, 80, 72)),
                         Part(lambda d: d.polygon([(420, 600), (512, 250), (604, 600)], fill=255), rgba(140, 255, 210), rgba(90, 190, 220), (470, 330, 510, 450)),
                         Part(lambda d: d.polygon([(600, 680), (690, 420), (760, 680)], fill=255), rgba(255, 180, 230), rgba(220, 120, 200))], "inc_rare_node"))
    return out


def chest_like(name, col):
    wood, wood2 = rgba(176, 110, 60), rgba(140, 80, 40)
    parts = [Part(lambda d: d.rounded_rectangle((170, 470, 854, 860), 50, fill=255), wood, wood2),
             Part(lambda d: d.pieslice((170, 250, 854, 690), 180, 360, fill=255), wood, wood2, (240, 300, 400, 360)),
             Part(lambda d: d.rectangle((170, 460, 854, 520), fill=255), rgba(255, 204, 64), rgba(230, 150, 30), inner=8)]

    def bubbles(img):
        d = ImageDraw.Draw(img)
        for x, y, r in ((780, 220, 60), (860, 360, 40), (700, 110, 34)):
            d.ellipse((x - r, y - r, x + r, y + r), outline=col, width=18)
    return G.render(parts, name, bubbles)


RELIC_KIND = ["mushroom", "coin", "petal", "pearl", "shard", "scale", "candy", "gear", "stardust", "heart_star"]


def relic_icons():
    out = []
    for i, kind in enumerate(RELIC_KIND, start=1):
        spec = next(s for s in MAT_SPECS if s[1] == kind)
        p = mat_icon(f"tmp_{i}", kind, spec[2], spec[3])
        # put a gold medallion ring around it
        im = Image.open(p).convert("RGBA")
        base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        d = ImageDraw.Draw(base)
        d.ellipse((6, 6, 250, 250), fill=CREAM)
        d.ellipse((14, 14, 242, 242), fill=BROWN)
        d.ellipse((22, 22, 234, 234), fill=(255, 214, 90, 255))
        d.ellipse((40, 40, 216, 216), fill=(255, 244, 214, 255))
        base.alpha_composite(im.resize((170, 170), Image.LANCZOS), (43, 40))
        path = os.path.join(OUT_DIR, f"relic_z{i:02d}.png")
        base.save(path)
        os.remove(p)
        out.append(path)
    return out


def ui_icons():
    out = []
    # dock (anchor)
    def anchor(d):
        d.ellipse((430, 120, 594, 284), outline=255, width=60)
        d.rectangle((482, 260, 542, 820), fill=255)
        d.rectangle((340, 360, 684, 420), fill=255)
        d.arc((200, 420, 824, 880), 20, 160, fill=255, width=70)
        d.polygon([(170, 620), (300, 560), (250, 720)], fill=255)
        d.polygon([(854, 620), (724, 560), (774, 720)], fill=255)
    out.append(G.render([Part(anchor, rgba(90, 170, 230), rgba(60, 130, 200))], "ui_dock"))
    # clock
    out.append(G.render([Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), rgba(255, 250, 236), rgba(230, 214, 190), (260, 240, 420, 340)),
                         Part(lambda d: (thick_line(d, [(512, 512), (512, 280)], 60), thick_line(d, [(512, 512), (680, 600)], 60)), BROWN, inner=0)], "ui_clock"))
    # theme sparkle
    out.append(G.render([Part(lambda d: d.polygon(star_pts(470, 560, 330, 110, 4, -90), fill=255), rgba(255, 214, 60), rgba(240, 160, 36), (400, 380, 460, 460)),
                         Part(lambda d: d.polygon(star_pts(760, 260, 150, 50, 4, -90), fill=255), rgba(255, 240, 160), rgba(240, 200, 80))], "ui_theme"))
    # party (two pig heads)
    def head(cx, cy, s, col, col2):
        return [Part(lambda d: d.ellipse((cx - 200 * s, cy - 180 * s, cx + 200 * s, cy + 180 * s), fill=255), col, col2),
                Part(lambda d: d.ellipse((cx - 80 * s, cy, cx + 80 * s, cy + 110 * s), fill=255), rgba(255, 140, 166), inner=8)]
    out.append(G.render(head(360, 560, 1.0, rgba(255, 170, 190), rgba(236, 128, 156)) + head(680, 430, 0.9, rgba(255, 210, 170), rgba(236, 170, 130)), "ui_party"))
    # lock
    def shackle(d):
        d.arc((300, 130, 724, 560), 180, 360, fill=255, width=90)
        d.rectangle((300, 345, 390, 480), fill=255)
        d.rectangle((634, 345, 724, 480), fill=255)
    out.append(G.render([Part(shackle, rgba(190, 196, 208), rgba(150, 156, 170)),
                         Part(lambda d: d.rounded_rectangle((210, 430, 814, 880), 70, fill=255), rgba(170, 160, 150), rgba(130, 120, 110), (260, 460, 420, 540))], "ui_lock"))
    # collapse (chevron down), expand (chevron up), close (x)
    out.append(G.render([Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), rgba(255, 176, 52), rgba(232, 128, 28), (260, 240, 420, 340)),
                         Part(lambda d: thick_line(d, [(330, 430), (512, 620), (694, 430)], 110), WHITE, inner=10)], "ui_collapse"))
    out.append(G.render([Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), rgba(104, 196, 84), rgba(70, 156, 56), (260, 240, 420, 340)),
                         Part(lambda d: thick_line(d, [(330, 600), (512, 410), (694, 600)], 110), WHITE, inner=10)], "ui_expand"))
    out.append(G.render([Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), rgba(232, 72, 80), rgba(196, 44, 54), (260, 240, 420, 340)),
                         Part(lambda d: (thick_line(d, [(360, 360), (664, 664)], 110), thick_line(d, [(664, 360), (360, 664)], 110)), WHITE, inner=10)], "ui_close"))
    # slot (airship ticket)
    out.append(G.render(airship_parts(0.85, 0, 30), "ui_airship"))
    # relic book
    out.append(G.render([Part(lambda d: d.rounded_rectangle((200, 150, 824, 874), 50, fill=255), rgba(170, 110, 220), rgba(130, 76, 190), (250, 190, 400, 260)),
                         Part(lambda d: d.rectangle((260, 150, 330, 874), fill=255), rgba(130, 76, 190), inner=0),
                         Part(lambda d: d.polygon(star_pts(560, 500, 190, 80), fill=255), rgba(255, 214, 60), rgba(240, 160, 36), inner=8)], "ui_relic_book"))
    # power fist -> sword
    out.append(G.render([Part(lambda d: d.polygon([(470, 120), (554, 120), (554, 640), (512, 720), (470, 640)], fill=255), rgba(214, 224, 236), rgba(160, 172, 190), (480, 150, 520, 400)),
                         Part(lambda d: d.rounded_rectangle((330, 620, 694, 690), 30, fill=255), rgba(255, 204, 64), rgba(230, 150, 30)),
                         Part(lambda d: d.rounded_rectangle((470, 680, 554, 900), 30, fill=255), rgba(196, 128, 70), rgba(160, 96, 48))], "ui_power"))
    return out


def contact(paths, name, cols=8, bg=(246, 230, 198, 255)):
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGBA", (cols * 200, rows * 220), bg)
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGBA")
        im.thumbnail((180, 180))
        x, y = (i % cols) * 200 + 10, (i // cols) * 220 + 6
        sheet.alpha_composite(im, (x + (180 - im.width) // 2, y + (180 - im.height) // 2))
        d.text((x + 90, y + 198), os.path.basename(p)[:-4][:24], fill=(72, 38, 16), anchor="mm", font=G.font(14))
    sheet.save(os.path.join(OUT_DIR, name))


def main():
    scene_paths = []
    for i, fn in enumerate(SCENES, start=1):
        img = fn()
        zone_thumb(i, img)
        scene_paths.append(os.path.join(OUT_DIR, f"scene_z{i:02d}.png"))
    airship_layers()
    icons = []
    icons += icons_items()
    icons += [mat_icon(m, k, c, c2) for (m, k, c, c2) in MAT_SPECS]
    for t in TIER_COL:
        icons.append(chest_icon(t, False))
        icons.append(chest_icon(t, True))
        icons.append(tier_badge(t))
    icons += state_icons()
    icons += incident_icons()
    icons += relic_icons()
    icons += ui_icons()
    icons += [os.path.join(OUT_DIR, f"zone_z{i:02d}.png") for i in range(1, 11)]
    icons += [os.path.join(OUT_DIR, "airship_back.png"), os.path.join(OUT_DIR, "airship_front.png")]
    contact(icons, "contact_sheet_icons.png")
    # scene sheet
    sheet = Image.new("RGBA", (2 * 1024 + 30, 5 * 330 + 10), (246, 230, 198, 255))
    for i, p in enumerate(scene_paths):
        sheet.alpha_composite(Image.open(p).convert("RGBA"), ((i % 2) * 1034 + 10, (i // 2) * 330 + 10))
    sheet.save(os.path.join(OUT_DIR, "contact_sheet_scenes.png"))
    print(len(icons) + len(scene_paths), "images")


if __name__ == "__main__":
    main()
