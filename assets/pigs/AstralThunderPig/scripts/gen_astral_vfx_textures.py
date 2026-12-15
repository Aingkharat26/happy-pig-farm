"""Generate crisp procedural RGBA VFX textures for SC001 Astral Thunder Pig (Blender + Roblox)."""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

OUT_DIRS = [
    r"D:\ModelPigHappyPigFarm\AstralThunderPig_Secret\textures",
    r"D:\ModelPigHappyPigFarm\happy-pig-farm\assets\pigs\AstralThunderPig\textures_vfx",
]


def save_all(im, filename):
    for d in OUT_DIRS:
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, filename)
        im.save(p, "PNG")
    print("Generated:", filename)


def make_ground_circle():
    S = 1024
    cx, cy = S // 2, S // 2
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    db = ImageDraw.Draw(base)

    # Outer soft golden aura ring
    for r, a in [(475, 55), (440, 110), (410, 165), (345, 75)]:
        dg.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 206, 72, a), width=14)

    # Crisp double concentric rings
    db.ellipse([cx - 462, cy - 462, cx + 462, cy + 462], outline=(255, 224, 110, 235), width=9)
    db.ellipse([cx - 432, cy - 432, cx + 432, cy + 432], outline=(255, 194, 58, 210), width=5)
    db.ellipse([cx - 348, cy - 348, cx + 348, cy + 348], outline=(255, 228, 128, 220), width=7)
    db.ellipse([cx - 325, cy - 325, cx + 325, cy + 325], outline=(255, 184, 48, 180), width=4)
    db.ellipse([cx - 190, cy - 190, cx + 190, cy + 190], outline=(255, 212, 88, 175), width=4)

    # 8-fold celestial octagon & rune ticks (seamless 4-fold/8-fold rotation)
    for k in range(8):
        ang = k * math.pi / 4.0
        ang_next = (k + 2) * math.pi / 4.0
        x1, y1 = cx + 346 * math.cos(ang), cy + 346 * math.sin(ang)
        x2, y2 = cx + 346 * math.cos(ang_next), cy + 346 * math.sin(ang_next)
        db.line([(x1, y1), (x2, y2)], fill=(255, 218, 96, 175), width=4)
        dg.line([(x1, y1), (x2, y2)], fill=(255, 188, 48, 140), width=10)
        # Glowing corner gem node
        gx, gy = cx + 448 * math.cos(ang), cy + 448 * math.sin(ang)
        db.ellipse([gx - 12, gy - 12, gx + 12, gy + 12], fill=(255, 250, 215, 255))
        dg.ellipse([gx - 22, gy - 22, gx + 22, gy + 22], fill=(255, 200, 62, 180))

    # 24 arcane rune strokes between r=355 and r=425
    for k in range(24):
        ang = k * (2.0 * math.pi / 24.0)
        r_mid = 390
        tx, ty = cx + r_mid * math.cos(ang), cy + r_mid * math.sin(ang)
        nx, ny = -math.sin(ang), math.cos(ang)
        rx, ry = math.cos(ang), math.sin(ang)
        # Stylized angular Norse/celestial rune glyph
        p1 = (tx - 16 * rx - 10 * nx, ty - 16 * ry - 10 * ny)
        p2 = (tx + 18 * rx, ty + 18 * ry)
        p3 = (tx - 6 * rx + 12 * nx, ty - 6 * ry + 12 * ny)
        p4 = (tx + 12 * rx - 11 * nx, ty + 12 * ry - 11 * ny)
        db.line([p1, p2, p3], fill=(255, 240, 162, 230), width=5)
        if k % 2 == 0:
            db.line([p2, p4], fill=(255, 214, 92, 210), width=4)
        dg.line([p1, p2, p3], fill=(255, 186, 42, 130), width=11)

    # Radial golden lightning cracks from inner ring outward
    rng = random.Random(42)
    for k in range(12):
        ang = k * (2.0 * math.pi / 12.0) + 0.12
        pts = []
        for step in range(7):
            rad = 120 + step * 36
            jitter = rng.uniform(-0.08, 0.08) if 0 < step < 6 else 0.0
            pts.append((cx + rad * math.cos(ang + jitter), cy + rad * math.sin(ang + jitter)))
        dg.line(pts, fill=(255, 198, 52, 165), width=10)
        db.line(pts, fill=(255, 250, 210, 230), width=3)

    glow = glow.filter(ImageFilter.GaussianBlur(radius=9))
    out = Image.alpha_composite(glow, base)
    save_all(out, "T_SC001_FX_GroundCircle.png")


def make_rune_ring():
    S = 1024
    cx, cy = S // 2, S // 2
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    db = ImageDraw.Draw(base)

    db.ellipse([cx - 460, cy - 460, cx + 460, cy + 460], outline=(255, 242, 178, 250), width=8)
    db.ellipse([cx - 390, cy - 390, cx + 390, cy + 390], outline=(255, 214, 94, 235), width=6)
    db.ellipse([cx - 315, cy - 315, cx + 315, cy + 315], outline=(255, 236, 152, 210), width=5)
    dg.ellipse([cx - 425, cy - 425, cx + 425, cy + 425], outline=(255, 196, 48, 175), width=38)

    for k in range(18):
        ang = k * (2.0 * math.pi / 18.0)
        tx, ty = cx + 425 * math.cos(ang), cy + 425 * math.sin(ang)
        rx, ry = math.cos(ang), math.sin(ang)
        nx, ny = -math.sin(ang), math.cos(ang)
        pts = [
            (tx - 18 * rx - 8 * nx, ty - 18 * ry - 8 * ny),
            (tx + 16 * rx + 6 * nx, ty + 16 * ry + 6 * ny),
            (tx - 8 * rx + 14 * nx, ty - 8 * ry + 14 * ny),
        ]
        db.line(pts, fill=(255, 250, 215, 245), width=5)
        dg.line(pts, fill=(255, 200, 62, 150), width=12)

    glow = glow.filter(ImageFilter.GaussianBlur(radius=10))
    out = Image.alpha_composite(glow, base)
    save_all(out, "T_SC001_FX_RuneRing.png")


def make_lightning_spark():
    S = 512
    cx, cy = S // 2, S // 2
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    db = ImageDraw.Draw(base)

    # Radial warm-gold halo
    for r, a in [(210, 40), (150, 85), (95, 155), (52, 230)]:
        dg.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 206, 68, a))

    # 4-point sharp golden star flare + electric mini-bolts
    star = [
        (cx, cy - 220), (cx + 24, cy - 24), (cx + 220, cy), (cx + 24, cy + 24),
        (cx, cy + 220), (cx - 24, cy + 24), (cx - 220, cy), (cx - 24, cy - 24),
    ]
    dg.polygon(star, fill=(255, 216, 86, 220))
    db.polygon(star, fill=(255, 252, 228, 255))
    db.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=(255, 255, 255, 255))

    glow = glow.filter(ImageFilter.GaussianBlur(radius=16))
    out = Image.alpha_composite(glow, base)
    save_all(out, "T_SC001_FX_LightningSpark.png")


def make_golden_bolt():
    S = 512
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    db = ImageDraw.Draw(base)

    # Horizontal lightning bolt strip for Roblox Beam (left -> right)
    pts = [
        (0, 256), (48, 232), (96, 278), (152, 212), (206, 286),
        (264, 218), (322, 290), (378, 226), (436, 272), (512, 256),
    ]
    dg.line(pts, fill=(255, 198, 42, 220), width=46)
    dg.line([(152, 212), (195, 148), (235, 132)], fill=(255, 196, 48, 160), width=22)
    dg.line([(322, 290), (362, 356), (402, 372)], fill=(255, 196, 48, 160), width=22)
    db.line(pts, fill=(255, 252, 224, 255), width=14)
    db.line([(152, 212), (195, 148), (235, 132)], fill=(255, 248, 200, 230), width=7)
    db.line([(322, 290), (362, 356), (402, 372)], fill=(255, 248, 200, 230), width=7)

    glow = glow.filter(ImageFilter.GaussianBlur(radius=14))
    out = Image.alpha_composite(glow, base)
    save_all(out, "T_SC001_FX_GoldenBolt.png")


if __name__ == "__main__":
    make_ground_circle()
    make_rune_ring()
    make_lightning_spark()
    make_golden_bolt()
