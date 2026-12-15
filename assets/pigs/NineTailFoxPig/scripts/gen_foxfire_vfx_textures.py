"""Generate 4 crisp procedural RGBA VFX PNG textures for SC002 Nine-Tail Fox Pig:
  - T_SC002_FX_GroundRune.png   (1024x1024: Crimson-Gold Nine-Tail Kitsune Runic Circle)
  - T_SC002_FX_RunicHalo.png    (1024x1024: Radiant Golden Runic Halo Ring behind crown)
  - T_SC002_FX_FoxFireSpark.png (512x512:   Blazing Ruby-Gold Starburst Ember Spark)
  - T_SC002_FX_FlameWisp.png    (512x512:   Swirling Crimson-Gold Spirit Flame Plume)
"""
import math
import os
import shutil
from PIL import Image, ImageDraw, ImageFilter

TEX_DIR = r"D:\ModelPigHappyPigFarm\NineTailFoxPig_Secret\textures"
GIT_TEX_DIR = r"D:\ModelPigHappyPigFarm\happy-pig-farm\assets\pigs\NineTailFoxPig\textures_vfx"
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(GIT_TEX_DIR, exist_ok=True)


def add_glow(img, radius=10, boost=1.25):
    glow = img.filter(ImageFilter.GaussianBlur(radius))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(img)
    return out


def gen_ground_rune(size=1024):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    R = size * 0.45

    # Soft crimson-gold radial ember wash beneath rings
    wash = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dw = ImageDraw.Draw(wash)
    for r_step in range(18, 0, -1):
        rr = int(R * (r_step / 18.0))
        a = int(38 * (1.0 - r_step / 20.0))
        dw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 88, 22, a))
    wash = wash.filter(ImageFilter.GaussianBlur(24))
    img.alpha_composite(wash)

    # Outer & inner concentric imperial golden rings
    for frac, w, col in [
        (0.98, 9, (255, 222, 118, 255)),
        (0.92, 4, (255, 162, 54, 230)),
        (0.76, 6, (255, 214, 102, 245)),
        (0.52, 4, (255, 180, 72, 225)),
        (0.30, 5, (255, 232, 148, 240)),
    ]:
        rr = R * frac
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=w)

    # 9-pointed Kitsune Sacred Star geometry (3 interlocked triangles rotated by 40 deg!)
    for tri in range(3):
        pts = []
        for v in range(3):
            ang = math.radians(tri * 40.0 + v * 120.0 - 90.0)
            pts.append((cx + R * 0.76 * math.cos(ang), cy + R * 0.76 * math.sin(ang)))
        d.polygon(pts, outline=(255, 206, 92, 235), width=4)

    # 9 crimson-gold diamond talisman nodes around mid ring
    for i in range(9):
        ang = math.radians(i * 40.0 - 90.0)
        rx = cx + R * 0.76 * math.cos(ang)
        ry = cy + R * 0.76 * math.sin(ang)
        rad = 18
        diamond = [
            (rx + rad * math.cos(ang), ry + rad * math.sin(ang)),
            (rx + rad * 0.55 * math.cos(ang + math.pi / 2), ry + rad * 0.55 * math.sin(ang + math.pi / 2)),
            (rx - rad * math.cos(ang), ry - rad * math.sin(ang)),
            (rx - rad * 0.55 * math.cos(ang + math.pi / 2), ry - rad * 0.55 * math.sin(ang + math.pi / 2)),
        ]
        d.polygon(diamond, fill=(255, 72, 36, 255), outline=(255, 240, 175, 255))

    # Crisp mystic glyphs between 0.78R and 0.90R (27 arcane fox runes)
    for i in range(27):
        ang = math.radians(i * (360.0 / 27.0))
        r_in, r_out = R * 0.80, R * 0.89
        ca, sa = math.cos(ang), math.sin(ang)
        pa, pb = -sa, ca
        p0 = (cx + r_in * ca, cy + r_in * sa)
        p1 = (cx + r_out * ca, cy + r_out * sa)
        d.line([p0, p1], fill=(255, 224, 132, 235), width=4)
        # Mystic crossbar / chevron glyph
        rm = (r_in + r_out) * 0.5
        s1 = (cx + rm * ca + pa * 12, cy + rm * sa + pb * 12)
        s2 = (cx + (rm + (8 if i % 2 == 0 else -8)) * ca - pa * 12, cy + (rm + (8 if i % 2 == 0 else -8)) * sa - pb * 12)
        d.line([s1, s2], fill=(255, 198, 86, 225), width=3)

    # Radial flaming crimson-gold veins radiating from center
    for i in range(18):
        ang = math.radians(i * 20.0)
        p0 = (cx + R * 0.30 * math.cos(ang), cy + R * 0.30 * math.sin(ang))
        p1 = (cx + R * 0.52 * math.cos(ang), cy + R * 0.52 * math.sin(ang))
        d.line([p0, p1], fill=(255, 128, 42, 210), width=3)

    out = add_glow(img, radius=11)
    p = os.path.join(TEX_DIR, "T_SC002_FX_GroundRune.png")
    out.save(p)
    shutil.copy2(p, os.path.join(GIT_TEX_DIR, os.path.basename(p)))
    print("Saved", p)


def gen_runic_halo(size=1024):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    R = size * 0.44

    # Radiant warm sun-gold central burst (subtle, never blocks pig face!)
    rays = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rays)
    for i in range(36):
        ang = math.radians(i * 10.0)
        r_len = R * (0.76 if i % 2 == 0 else 0.54)
        dr.line([(cx, cy), (cx + r_len * math.cos(ang), cy + r_len * math.sin(ang))], fill=(255, 216, 108, 72), width=6)
    rays = rays.filter(ImageFilter.GaussianBlur(8))
    img.alpha_composite(rays)

    # Glowing Runic Halo double rings
    for frac, w, col in [
        (0.96, 8, (255, 226, 128, 255)),
        (0.90, 3, (255, 148, 48, 220)),
        (0.75, 7, (255, 218, 110, 245)),
        (0.70, 3, (255, 86, 36, 200)),
    ]:
        rr = R * frac
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=w)

    # Glowing runes inside the halo band (0.77..0.88R)
    for i in range(24):
        ang = math.radians(i * 15.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pa, pb = -sa, ca
        r1, r2 = R * 0.79, R * 0.87
        p1 = (cx + r1 * ca, cy + r1 * sa)
        p2 = (cx + r2 * ca, cy + r2 * sa)
        d.line([p1, p2], fill=(255, 238, 165, 245), width=4)
        rm = (r1 + r2) * 0.5
        q1 = (cx + rm * ca + pa * 11, cy + rm * sa + pb * 11)
        q2 = (cx + (r2 if i % 3 == 0 else r1) * ca - pa * 10, cy + (r2 if i % 3 == 0 else r1) * sa - pb * 10)
        d.line([q1, q2], fill=(255, 212, 98, 235), width=3)

    # 8 cardinal ruby-gold spikes on outer rim
    for i in range(8):
        ang = math.radians(i * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pa, pb = -sa, ca
        tip = (cx + R * 1.04 * ca, cy + R * 1.04 * sa)
        b1 = (cx + R * 0.94 * ca + pa * 12, cy + R * 0.94 * sa + pb * 12)
        b2 = (cx + R * 0.94 * ca - pa * 12, cy + R * 0.94 * sa - pb * 12)
        d.polygon([tip, b1, b2], fill=(255, 234, 150, 255))

    out = add_glow(img, radius=10)
    p = os.path.join(TEX_DIR, "T_SC002_FX_RunicHalo.png")
    out.save(p)
    shutil.copy2(p, os.path.join(GIT_TEX_DIR, os.path.basename(p)))
    print("Saved", p)


def gen_foxfire_spark(size=512):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    for r in range(190, 0, -8):
        t = r / 190.0
        col = (255, int(65 + 185 * (1 - t)), int(20 + 165 * (1 - t) ** 2), int(220 * (1 - t) ** 1.8))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    # Crisp 4-point starburst
    for ang_deg, ln, wd in [(0, 220, 14), (90, 220, 14), (45, 115, 8), (135, 115, 8)]:
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        pa, pb = -sa, ca
        pts = [
            (cx + ca * ln, cy + sa * ln),
            (cx + pa * wd, cy + pb * wd),
            (cx - ca * ln, cy - sa * ln),
            (cx - pa * wd, cy - pb * wd),
        ]
        d.polygon(pts, fill=(255, 248, 205, 255))
    out = add_glow(img, radius=8)
    p = os.path.join(TEX_DIR, "T_SC002_FX_FoxFireSpark.png")
    out.save(p)
    shutil.copy2(p, os.path.join(GIT_TEX_DIR, os.path.basename(p)))
    print("Saved", p)


def gen_flame_wisp(size=512):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = size // 2
    # Teardrop crimson-to-gold spirit flame wisp
    for step in range(28, 0, -1):
        t = step / 28.0
        w = int(145 * t)
        h = int(205 * t)
        cy_s = int(size * 0.62 - (1.0 - t) * 55)
        col = (
            255,
            int(48 + 200 * (1.0 - t) ** 1.1),
            int(18 + 150 * (1.0 - t) ** 2.0),
            int(160 * (1.0 - t * 0.65)),
        )
        d.ellipse((cx - w, cy_s - h, cx + w, cy_s + int(h * 0.65)), fill=col)
    # Tapered licking spirit flame tip
    pts = [(cx, 36), (cx + 76, 265), (cx, 370), (cx - 76, 265)]
    d.polygon(pts, fill=(255, 224, 118, 220))
    out = img.filter(ImageFilter.GaussianBlur(14))
    p = os.path.join(TEX_DIR, "T_SC002_FX_FlameWisp.png")
    out.save(p)
    shutil.copy2(p, os.path.join(GIT_TEX_DIR, os.path.basename(p)))
    print("Saved", p)


if __name__ == "__main__":
    gen_ground_rune()
    gen_runic_halo()
    gen_foxfire_spark()
    gen_flame_wisp()
    print("Generated all 4 SC002 Fox-Fire VFX textures!")
