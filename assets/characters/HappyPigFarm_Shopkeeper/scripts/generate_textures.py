"""
Generate high-craft 1024x1024 stylized chibi textures for HappyPigFarm_Shopkeeper.
Matches the 4-view reference sheet (cream beret with piggy embroidery & stitching,
amber-brown anime eyes, glossy pink hair, crimson-pink plaid skirt, pink apron with
piggy + golden laurel wreath, warm brown leather, cream fur).
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\textures"
os.makedirs(OUT_DIR, exist_ok=True)


def draw_piggy_emblem(draw: ImageDraw.ImageDraw, cx: float, cy: float, scale: float, with_wreath: bool = True):
    """Draw the signature embroidered cute pink piggy face + golden laurel sprigs."""
    s = scale
    # Golden laurel wreath/sprigs flanking the piggy
    if with_wreath:
        gold = (206, 152, 68, 255)
        gold_hi = (232, 184, 96, 255)
        for side in (-1, 1):
            # Curved stem arc
            pts = []
            for i in range(14):
                t = i / 13.0
                ang = math.radians(-58 + t * 108)
                rx = s * 1.42
                ry = s * 1.15
                x = cx + side * rx * math.cos(ang)
                y = cy + ry * math.sin(ang) + s * 0.08
                pts.append((x, y))
            draw.line(pts, fill=gold, width=max(3, int(s * 0.075)))
            # Laurel leaves along stem
            for i in range(1, 12, 2):
                x, y = pts[i]
                dx = pts[i + 1][0] - pts[i - 1][0]
                dy = pts[i + 1][1] - pts[i - 1][1]
                ang = math.atan2(dy, dx)
                for lside in (-1, 1):
                    la = ang + lside * 0.65
                    lx = x + math.cos(la) * s * 0.22
                    ly = y + math.sin(la) * s * 0.22
                    draw.line([(x, y), (lx, ly)], fill=gold_hi, width=max(4, int(s * 0.11)))
                    r = s * 0.07
                    draw.ellipse([lx - r, ly - r, lx + r, ly + r], fill=gold)

    outline = (165, 78, 92, 255)
    pink_fill = (252, 194, 206, 255)
    ear_inner = (238, 134, 156, 255)
    snout_fill = (248, 158, 178, 255)
    dark = (92, 42, 46, 255)
    blush = (245, 132, 154, 180)
    w_line = max(3, int(s * 0.085))

    # Ears (rounded triangles)
    for side in (-1, 1):
        ear_pts = [
            (cx + side * s * 0.44, cy - s * 0.56),
            (cx + side * s * 0.88, cy - s * 0.84),
            (cx + side * s * 0.84, cy - s * 0.24),
        ]
        draw.polygon(ear_pts, fill=pink_fill, outline=outline)
        draw.line(ear_pts + [ear_pts[0]], fill=outline, width=w_line)
        ear_in = [
            (cx + side * s * 0.54, cy - s * 0.52),
            (cx + side * s * 0.78, cy - s * 0.70),
            (cx + side * s * 0.76, cy - s * 0.34),
        ]
        draw.polygon(ear_in, fill=ear_inner)

    # Round piggy head
    hw, hh = s * 0.96, s * 0.78
    draw.ellipse([cx - hw, cy - hh, cx + hw, cy + hh], fill=pink_fill, outline=outline, width=w_line)

    # Cheek blush
    for side in (-1, 1):
        bx = cx + side * s * 0.56
        by = cy + s * 0.18
        draw.ellipse([bx - s * 0.17, by - s * 0.11, bx + s * 0.17, by + s * 0.11], fill=blush)

    # Eyes
    for side in (-1, 1):
        ex = cx + side * s * 0.38
        ey = cy - s * 0.10
        er = s * 0.105
        draw.ellipse([ex - er, ey - er, ex + er, ey + er], fill=dark)
        hr = er * 0.38
        draw.ellipse([ex - er * 0.35 - hr, ey - er * 0.35 - hr, ex - er * 0.35 + hr, ey - er * 0.35 + hr], fill=(255, 255, 255, 255))

    # Snout
    sw, sh = s * 0.34, s * 0.23
    sy = cy + s * 0.14
    draw.ellipse([cx - sw, sy - sh, cx + sw, sy + sh], fill=snout_fill, outline=outline, width=max(2, int(s * 0.06)))
    # Nostrils
    for side in (-1, 1):
        nx = cx + side * s * 0.12
        draw.ellipse([nx - s * 0.055, sy - s * 0.08, nx + s * 0.055, sy + s * 0.08], fill=outline)

    # Cute tiny smile under snout
    draw.arc([cx - s * 0.18, sy + sh * 0.3, cx + s * 0.18, sy + sh * 1.45], start=20, end=160, fill=outline, width=max(2, int(s * 0.06)))


def make_face_texture():
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    # Warm velvety chibi peach skin (#FDE0CB) with soft forehead & jawline warmth
    r = np.full((S, S), 0.992, dtype=np.float32)
    g = np.full((S, S), 0.865, dtype=np.float32)
    b = np.full((S, S), 0.780, dtype=np.float32)

    forehead = np.clip((0.28 - y) / 0.28, 0.0, 1.0) ** 1.5
    r -= forehead * 0.04
    g -= forehead * 0.08
    b -= forehead * 0.07

    # Lush warm coral-pink chibi cheek blush directly below eyes (UV x=0.28 & 0.72, PIL y=0.58)
    for cx in (0.285, 0.715):
        cy = 0.585
        d2 = ((x - cx) / 0.125) ** 2 + ((y - cy) / 0.072) ** 2
        blush = np.exp(-d2 * 1.45) * 0.64
        r = r * (1.0 - blush) + 0.99 * blush
        g = g * (1.0 - blush) + 0.46 * blush
        b = b * (1.0 - blush) + 0.48 * blush

    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    # Dainty diagonal anime blush lines + cute tiny cheek specular dot (matches target reference!)
    for side_idx, cx_u in enumerate((0.285, 0.715)):
        for off in (-0.036, -0.012, 0.012, 0.036):
            px = int((cx_u + off) * S)
            py = int(0.588 * S)
            draw.line([(px - 5, py + 13), (px + 5, py - 13)], fill=(235, 90, 102, 105), width=3)
        # Cute little white glossy cheek dot on outer upper blush
        dot_x = int((cx_u + (-0.065 if side_idx == 0 else 0.065)) * S)
        dot_y = int(0.575 * S)
        draw.ellipse([dot_x - 7, dot_y - 5, dot_x + 7, dot_y + 5], fill=(255, 250, 248, 175))

    # Subtle warm nose tip shadow dot
    nx, ny = int(0.50 * S), int(0.555 * S)
    draw.ellipse([nx - 7, ny - 4, nx + 7, ny + 4], fill=(232, 162, 134, 110))
    img = img.filter(ImageFilter.GaussianBlur(radius=1.4))
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_Face.png"))


def make_eye_texture():
    """Soulful warm amber-brown anime eye filling iris generously (soft cute look, NOT startled circles!)."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    cx, cy = 0.50, 0.52
    # Larger soft iris radius (0.39 x 0.43) so white sclera stays subtle and warm like target reference!
    dx = (x - cx) / 0.39
    dy = (y - cy) / 0.42
    rad = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    # Warm ivory sclera with rich upper-eyelid cast shadow (removes harsh stark-white ring!)
    r = np.full((S, S), 0.990, dtype=np.float32)
    g = np.full((S, S), 0.975, dtype=np.float32)
    b = np.full((S, S), 0.962, dtype=np.float32)
    top_sh = np.clip((0.44 - y) / 0.30, 0.0, 1.0) ** 1.15
    r -= top_sh * 0.16
    g -= top_sh * 0.18
    b -= top_sh * 0.15

    # Rich espresso top -> warm chestnut amber mid -> glowing golden-honey crescent bottom!
    iris_mask = np.clip((1.0 - rad) * 26.0, 0.0, 1.0)
    v_iris = np.clip((y - 0.14) / 0.74, 0.0, 1.0)
    fibers = 0.035 * np.sin(ang * 32.0) + 0.020 * np.cos(ang * 58.0)

    ir = 0.14 + 0.76 * (v_iris ** 1.25) + fibers
    ig = 0.05 + 0.50 * (v_iris ** 1.55) + fibers * 0.65
    ib = 0.02 + 0.11 * (v_iris ** 1.85)

    # Luminous golden-amber lower crescent glow
    cres_d = np.sqrt(((x - 0.50) / 0.28) ** 2 + ((y - 0.72) / 0.16) ** 2)
    cres = np.clip(1.0 - cres_d, 0.0, 1.0) ** 1.3 * iris_mask
    ir = np.clip(ir + cres * 0.40, 0.0, 1.0)
    ig = np.clip(ig + cres * 0.44, 0.0, 1.0)
    ib = np.clip(ib + cres * 0.12, 0.0, 1.0)

    # Deep dark chocolate limbal ring
    ring = np.clip((rad - 0.81) / 0.19, 0.0, 1.0) * iris_mask
    ir *= (1.0 - ring * 0.78)
    ig *= (1.0 - ring * 0.84)
    ib *= (1.0 - ring * 0.84)

    # Rich espresso-black centered pupil
    p_rad = np.sqrt(((x - 0.50) / 0.17) ** 2 + ((y - 0.50) / 0.20) ** 2)
    pupil = np.clip((1.0 - p_rad) * 20.0, 0.0, 1.0)
    ir = ir * (1.0 - pupil) + 0.09 * pupil
    ig = ig * (1.0 - pupil) + 0.03 * pupil
    ib = ib * (1.0 - pupil) + 0.015 * pupil

    # Soft upper-lash shadow across top 40% of iris
    lid_sh = np.clip((0.46 - y) / 0.28, 0.0, 1.0) * iris_mask
    ir *= (1.0 - lid_sh * 0.62)
    ig *= (1.0 - lid_sh * 0.68)
    ib *= (1.0 - lid_sh * 0.68)

    r = r * (1.0 - iris_mask) + ir * iris_mask
    g = g * (1.0 - iris_mask) + ig * iris_mask
    b = b * (1.0 - iris_mask) + ib * iris_mask

    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Crisp anime catchlights matching reference!
    draw.ellipse([int(0.28 * S), int(0.24 * S), int(0.49 * S), int(0.44 * S)], fill=(255, 255, 255, 252))
    draw.ellipse([int(0.61 * S), int(0.61 * S), int(0.71 * S), int(0.70 * S)], fill=(255, 250, 228, 240))
    draw.ellipse([int(0.60 * S), int(0.29 * S), int(0.66 * S), int(0.35 * S)], fill=(255, 255, 255, 215))

    img = img.filter(ImageFilter.GaussianBlur(radius=1.0))
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_Eye.png"))


def make_hair_texture():
    """Vibrant glossy rose-pink anime hair with rich root-to-tip depth & angel-ring sheen."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    strand = (
        0.042 * np.sin(x * 2.0 * math.pi * 34.0)
        + 0.022 * np.sin(x * 2.0 * math.pi * 73.0 + 1.3)
        + 0.012 * np.cos(x * 2.0 * math.pi * 121.0)
    )
    # Deeper berry-rose root & tip darkening for lush 3D volume!
    root_dark = np.clip((0.18 - y) / 0.18, 0.0, 1.0) * 0.16
    tip_dark  = np.clip((y - 0.70) / 0.30, 0.0, 1.0) * 0.18
    # Bright silky pastel-pink angel-ring highlight across upper-mid hair!
    halo = np.exp(-((y - 0.35) / 0.095) ** 2) * (0.24 + 0.15 * np.sin(x * 2.0 * math.pi * 12.0) ** 2)

    r = np.clip(0.955 + strand * 0.45 + halo * 0.12 - (root_dark + tip_dark) * 0.55, 0.0, 1.0)
    g = np.clip(0.340 + strand * 0.75 + halo * 0.46 - (root_dark + tip_dark) * 0.85, 0.0, 1.0)
    b = np.clip(0.545 + strand * 0.65 + halo * 0.38 - (root_dark + tip_dark) * 0.55, 0.0, 1.0)

    arr = np.stack([r, g, b], axis=-1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(os.path.join(OUT_DIR, "T_Shopkeeper_Hair.png"))


def make_beret_texture():
    """Warm cream wool beret with stitched seams + front piggy embroidery."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    # Warm creamy ivory (#FAF0E6) with subtle woven felt grain
    weave = 0.008 * np.sin(x * 2.0 * math.pi * 160.0) * np.sin(y * 2.0 * math.pi * 160.0)
    grad = np.clip((y - 0.65) / 0.35, 0.0, 1.0) * 0.045
    r = np.clip(0.985 + weave - grad * 0.5, 0.0, 1.0)
    g = np.clip(0.945 + weave - grad * 0.9, 0.0, 1.0)
    b = np.clip(0.905 + weave - grad * 1.1, 0.0, 1.0)
    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray((arr * 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle stitched dashed line near lower rim band (y = 0.78)
    stitch_col = (210, 178, 160, 210)
    sy = int(0.79 * S)
    for sx in range(16, S - 16, 28):
        draw.line([(sx, sy), (sx + 14, sy)], fill=stitch_col, width=4)

    # Subtle crown radial dart lines
    for rx in (0.16, 0.38, 0.62, 0.84):
        draw.line([(int(rx * S), int(0.08 * S)), (int(rx * S), int(0.75 * S))], fill=(228, 206, 192, 90), width=3)

    # Centered front piggy emblem + tiny golden laurel sprigs! (UV center x=0.50, y=0.50)
    draw_piggy_emblem(draw, cx=0.50 * S, cy=0.52 * S, scale=0.145 * S, with_wreath=True)
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_Beret.png"))


def make_beret_plain_texture():
    """Matching cream stitched beret texture (no emblem) for dome & back."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    weave = 0.008 * np.sin(x * 2.0 * math.pi * 180.0) * np.sin(y * 2.0 * math.pi * 180.0)
    # Soft warm blush tint toward the lower rim seam
    rim_warm = np.clip((y - 0.72) / 0.28, 0.0, 1.0) * 0.05
    r = np.clip(0.985 + weave - rim_warm * 0.3, 0.0, 1.0)
    g = np.clip(0.945 + weave - rim_warm * 1.1, 0.0, 1.0)
    b = np.clip(0.905 + weave - rim_warm * 1.2, 0.0, 1.0)
    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray((arr * 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    # Dashed stitch seam ring around beret edge (UV v=0.80 -> y=0.20 or 0.80)
    stitch_col = (205, 168, 152, 220)
    for sy_f in (0.82,):
        sy = int(sy_f * S)
        for sx in range(8, S - 8, 26):
            draw.line([(sx, sy), (sx + 13, sy)], fill=stitch_col, width=4)
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_BeretDome.png"))


def make_apron_texture():
    """Soft pink-cream scalloped apron with embroidered piggy face + golden laurel wreath."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    # Warm baby pink center (#FDB7C8) fading softly into cream-pink edges
    grad = np.clip(y, 0.0, 1.0)
    r = np.full((S, S), 0.992, dtype=np.float32)
    g = 0.745 - grad * 0.075
    b = 0.805 - grad * 0.065
    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Cream inner lace frame border around apron panel
    draw.rounded_rectangle([int(0.08 * S), int(0.06 * S), int(0.92 * S), int(0.90 * S)], radius=95, outline=(255, 244, 240, 230), width=16)
    draw.rounded_rectangle([int(0.11 * S), int(0.09 * S), int(0.89 * S), int(0.87 * S)], radius=80, outline=(228, 118, 146, 175), width=6)

    # Embroidered cute piggy + golden laurel wreath in lower-middle of apron!
    draw_piggy_emblem(draw, cx=0.50 * S, cy=0.56 * S, scale=0.175 * S, with_wreath=True)
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_Apron.png"))


def make_plaid_skirt_texture():
    """Refined subtle rose-crimson tartan plaid so 3D sculpted skirt pleats read super clearly!"""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    u = (x * 6.0) % 1.0
    v = (y * 3.0) % 1.0

    # Rich warm crimson-rose base (#D63F64)
    r = np.full((S, S), 0.840, dtype=np.float32)
    g = np.full((S, S), 0.245, dtype=np.float32)
    b = np.full((S, S), 0.390, dtype=np.float32)

    # Soft deeper berry plaid checks (subtle tonal weave, not overpowering!)
    band_u = (np.abs(u - 0.5) < 0.18).astype(np.float32)
    band_v = (np.abs(v - 0.5) < 0.18).astype(np.float32)
    dark_band = np.clip(band_u * 0.42 + band_v * 0.42, 0.0, 1.0)
    r -= dark_band * 0.16
    g -= dark_band * 0.10
    b -= dark_band * 0.09

    # Soft muted blush accent stripes (gentle woven look)
    pink_u = ((np.abs(u - 0.22) < 0.032) | (np.abs(u - 0.78) < 0.032)).astype(np.float32)
    pink_v = ((np.abs(v - 0.22) < 0.032) | (np.abs(v - 0.78) < 0.032)).astype(np.float32)
    light_stripe = np.clip(pink_u + pink_v, 0.0, 1.0)
    r = r * (1.0 - light_stripe * 0.24) + 0.96 * (light_stripe * 0.24)
    g = g * (1.0 - light_stripe * 0.24) + 0.58 * (light_stripe * 0.24)
    b = b * (1.0 - light_stripe * 0.24) + 0.68 * (light_stripe * 0.24)

    # Delicate muted rose-cream pinstripes (45% softer than harsh white so 3D pleats stand out!)
    thin_u = ((np.abs(u - 0.50) < 0.009) | (np.abs(u - 0.03) < 0.008)).astype(np.float32)
    thin_v = ((np.abs(v - 0.50) < 0.009) | (np.abs(v - 0.03) < 0.008)).astype(np.float32)
    cream = np.clip(thin_u + thin_v, 0.0, 1.0)
    r = r * (1.0 - cream * 0.34) + 0.98 * (cream * 0.34)
    g = g * (1.0 - cream * 0.34) + 0.78 * (cream * 0.34)
    b = b * (1.0 - cream * 0.34) + 0.82 * (cream * 0.34)

    # Subtle vertical top-to-bottom hem gradient for cozy figure shading
    top_sh = np.clip((0.25 - y) / 0.25, 0.0, 1.0) * 0.14
    r = np.clip(r - top_sh * 0.6, 0, 1)
    g = np.clip(g - top_sh * 0.7, 0, 1)
    b = np.clip(b - top_sh * 0.6, 0, 1)

    arr = np.stack([r, g, b], axis=-1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(os.path.join(OUT_DIR, "T_Shopkeeper_PlaidSkirt.png"))


def make_leather_texture():
    """Warm cognac-brown fantasy leather with rich depth & soft satin grain."""
    S = 512
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 0.018, (S, S)).astype(np.float32)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    var = 0.035 * np.sin(x * 16.0) * np.cos(y * 12.0) + noise
    r = np.clip(0.56 + var, 0.0, 1.0)
    g = np.clip(0.28 + var * 0.75, 0.0, 1.0)
    b = np.clip(0.13 + var * 0.50, 0.0, 1.0)
    img = Image.fromarray((np.stack([r, g, b], axis=-1) * 255).astype(np.uint8), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_Leather.png"))


def make_fur_texture():
    """Soft warm cream-ivory fur cuff texture."""
    S = 512
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    fluff = 0.025 * np.sin(x * 2.0 * math.pi * 24.0 + np.sin(y * 12.0)) + rng.normal(0, 0.012, (S, S))
    r = np.clip(0.985 + fluff * 0.4, 0.0, 1.0)
    g = np.clip(0.940 + fluff * 0.7, 0.0, 1.0)
    b = np.clip(0.910 + fluff * 0.8, 0.0, 1.0)
    img = Image.fromarray((np.stack([r, g, b], axis=-1) * 255).astype(np.uint8), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=1.0))
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_CreamFur.png"))


if __name__ == "__main__":
    make_face_texture()
    make_eye_texture()
    make_hair_texture()
    make_beret_texture()
    make_beret_plain_texture()
    make_apron_texture()
    make_plaid_skirt_texture()
    make_leather_texture()
    make_fur_texture()
    print("Generated all Shopkeeper textures in:", OUT_DIR)
