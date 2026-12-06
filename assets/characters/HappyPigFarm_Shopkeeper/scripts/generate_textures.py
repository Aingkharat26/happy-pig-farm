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
    # Base warm soft chibi peach skin (#FFE0CC)
    r = np.full((S, S), 1.00, dtype=np.float32)
    g = np.full((S, S), 0.875, dtype=np.float32)
    b = np.full((S, S), 0.795, dtype=np.float32)

    # Subtle top-forehead warm peach shadow & chin softness
    forehead = np.clip((0.26 - y) / 0.26, 0.0, 1.0) ** 1.6
    r -= forehead * 0.05
    g -= forehead * 0.08
    b -= forehead * 0.07

    # Warm rosy chibi cheeks (mapped cleanly around UV x=0.30 & 0.70, PIL y=0.56 -> Blender v=0.44 right below eyes!)
    for cx in (0.305, 0.695):
        cy = 0.565
        d2 = ((x - cx) / 0.115) ** 2 + ((y - cy) / 0.065) ** 2
        blush = np.exp(-d2 * 1.55) * 0.68
        r = r * (1.0 - blush) + 1.00 * blush
        g = g * (1.0 - blush) + 0.48 * blush
        b = b * (1.0 - blush) + 0.50 * blush

    # Subtle cute diagonal blush hatch strokes inside cheek glow
    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    for cx_u in (0.305, 0.695):
        for off in (-0.032, 0.0, 0.032):
            px = int((cx_u + off) * S)
            py = int(0.565 * S)
            draw.line([(px - 7, py + 12), (px + 7, py - 12)], fill=(238, 92, 108, 125), width=4)

    # Tiny warm nose dot highlight at center
    nx, ny = int(0.50 * S), int(0.565 * S)
    draw.ellipse([nx - 8, ny - 5, nx + 8, ny + 5], fill=(240, 178, 152, 110))
    img = img.filter(ImageFilter.GaussianBlur(radius=1.5))
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_Face.png"))


def make_eye_texture():
    """Sparkling amber-brown anime eye matching reference."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    cx, cy = 0.5, 0.5
    dx = (x - cx) / 0.34
    dy = (y - cy) / 0.38
    rad = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    # Clean warm white sclera with soft upper eyelid shadow
    r = np.full((S, S), 0.995, dtype=np.float32)
    g = np.full((S, S), 0.985, dtype=np.float32)
    b = np.full((S, S), 0.975, dtype=np.float32)
    top_sh = np.clip((0.36 - y) / 0.25, 0.0, 1.0)
    r -= top_sh * 0.08
    g -= top_sh * 0.09
    b -= top_sh * 0.06

    # Iris gradient: rich espresso brown at top -> warm amber -> glowing honey gold crescent at bottom
    iris_mask = np.clip((1.0 - rad) * 24.0, 0.0, 1.0)
    v_iris = np.clip((y - 0.14) / 0.72, 0.0, 1.0)
    # Fine radial iris fibers
    fibers = 0.04 * np.sin(ang * 36.0) + 0.025 * np.cos(ang * 64.0)

    ir = 0.18 + 0.72 * (v_iris ** 1.15) + fibers
    ig = 0.07 + 0.50 * (v_iris ** 1.45) + fibers * 0.7
    ib = 0.03 + 0.14 * (v_iris ** 1.75)

    # Bright golden-amber lower crescent glow
    cres_d = np.sqrt(((x - 0.50) / 0.22) ** 2 + ((y - 0.67) / 0.14) ** 2)
    cres = np.clip(1.0 - cres_d, 0.0, 1.0) ** 1.4 * iris_mask
    ir = np.clip(ir + cres * 0.36, 0.0, 1.0)
    ig = np.clip(ig + cres * 0.42, 0.0, 1.0)
    ib = np.clip(ib + cres * 0.16, 0.0, 1.0)

    # Dark limbal ring around outer iris edge
    ring = np.clip((rad - 0.80) / 0.20, 0.0, 1.0) * iris_mask
    ir *= (1.0 - ring * 0.72)
    ig *= (1.0 - ring * 0.78)
    ib *= (1.0 - ring * 0.78)

    # Deep dark brown-black pupil
    p_rad = np.sqrt(((x - 0.50) / 0.15) ** 2 + ((y - 0.49) / 0.18) ** 2)
    pupil = np.clip((1.0 - p_rad) * 18.0, 0.0, 1.0)
    ir = ir * (1.0 - pupil) + 0.11 * pupil
    ig = ig * (1.0 - pupil) + 0.04 * pupil
    ib = ib * (1.0 - pupil) + 0.02 * pupil

    # Upper eyelid cast shadow over top 35% of iris
    lid_sh = np.clip((0.40 - y) / 0.24, 0.0, 1.0) * iris_mask
    ir *= (1.0 - lid_sh * 0.55)
    ig *= (1.0 - lid_sh * 0.62)
    ib *= (1.0 - lid_sh * 0.62)

    r = r * (1.0 - iris_mask) + ir * iris_mask
    g = g * (1.0 - iris_mask) + ig * iris_mask
    b = b * (1.0 - iris_mask) + ib * iris_mask

    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Crisp anime specular catchlights!
    # Main large upper-left white catchlight
    draw.ellipse([int(0.32 * S), int(0.26 * S), int(0.49 * S), int(0.43 * S)], fill=(255, 255, 255, 250))
    # Secondary small lower-right sparkle dot
    draw.ellipse([int(0.61 * S), int(0.58 * S), int(0.69 * S), int(0.66 * S)], fill=(255, 252, 235, 235))
    # Tiny upper-right accent dot
    draw.ellipse([int(0.60 * S), int(0.31 * S), int(0.65 * S), int(0.36 * S)], fill=(255, 255, 255, 210))

    img = img.filter(ImageFilter.GaussianBlur(radius=1.0))
    img.save(os.path.join(OUT_DIR, "T_Shopkeeper_Eye.png"))


def make_hair_texture():
    """Vibrant rose-pink anime hair with vertical strands & angel-ring sheen."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    # Rich pink base (#F35B8E) -> deeper berry rose at roots & tips (#D4366E)
    strand = (
        0.045 * np.sin(x * 2.0 * math.pi * 42.0)
        + 0.025 * np.sin(x * 2.0 * math.pi * 89.0 + 1.3)
        + 0.015 * np.cos(x * 2.0 * math.pi * 145.0)
    )
    # Soft glossy angel-ring highlight band across mid-upper hair
    halo = np.exp(-((y - 0.38) / 0.10) ** 2) * (0.20 + 0.14 * np.sin(x * 2.0 * math.pi * 16.0) ** 2)
    tip_dark = np.clip((y - 0.72) / 0.28, 0.0, 1.0) * 0.14

    r = np.clip(0.955 + strand * 0.5 + halo * 0.10 - tip_dark * 0.6, 0.0, 1.0)
    g = np.clip(0.365 + strand * 0.8 + halo * 0.42 - tip_dark * 0.9, 0.0, 1.0)
    b = np.clip(0.565 + strand * 0.7 + halo * 0.34 - tip_dark * 0.6, 0.0, 1.0)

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
    """Rich crimson-rose & pink tartan/plaid pattern matching the reference skirt!"""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    # Repeat 6x horizontally, 4x vertically
    u = (x * 6.0) % 1.0
    v = (y * 4.0) % 1.0

    # Base vibrant crimson-rose pink (#DA4368)
    r = np.full((S, S), 0.855, dtype=np.float32)
    g = np.full((S, S), 0.265, dtype=np.float32)
    b = np.full((S, S), 0.410, dtype=np.float32)

    # Deeper berry plaid bands
    band_u = (np.abs(u - 0.5) < 0.16).astype(np.float32)
    band_v = (np.abs(v - 0.5) < 0.16).astype(np.float32)
    dark_band = np.clip(band_u * 0.5 + band_v * 0.5, 0.0, 1.0)
    r -= dark_band * 0.20
    g -= dark_band * 0.13
    b -= dark_band * 0.12

    # Soft blush pink secondary stripes
    pink_u = ((np.abs(u - 0.22) < 0.04) | (np.abs(u - 0.78) < 0.04)).astype(np.float32)
    pink_v = ((np.abs(v - 0.22) < 0.04) | (np.abs(v - 0.78) < 0.04)).astype(np.float32)
    light_stripe = np.clip(pink_u + pink_v, 0.0, 1.0)
    r = r * (1.0 - light_stripe * 0.45) + 0.99 * (light_stripe * 0.45)
    g = g * (1.0 - light_stripe * 0.45) + 0.68 * (light_stripe * 0.45)
    b = b * (1.0 - light_stripe * 0.45) + 0.76 * (light_stripe * 0.45)

    # Crisp cream accent pinstripes
    thin_u = ((np.abs(u - 0.50) < 0.014) | (np.abs(u - 0.04) < 0.012)).astype(np.float32)
    thin_v = ((np.abs(v - 0.50) < 0.014) | (np.abs(v - 0.04) < 0.012)).astype(np.float32)
    cream = np.clip(thin_u + thin_v, 0.0, 1.0)
    r = r * (1.0 - cream * 0.72) + 0.99 * (cream * 0.72)
    g = g * (1.0 - cream * 0.72) + 0.92 * (cream * 0.72)
    b = b * (1.0 - cream * 0.72) + 0.92 * (cream * 0.72)

    arr = np.stack([np.clip(r, 0, 1), np.clip(g, 0, 1), np.clip(b, 0, 1)], axis=-1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(os.path.join(OUT_DIR, "T_Shopkeeper_PlaidSkirt.png"))


def make_leather_texture():
    """Warm hand-painted saddle brown leather with subtle pebble grain."""
    S = 512
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 0.022, (S, S)).astype(np.float32)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    var = 0.03 * np.sin(x * 18.0) * np.cos(y * 14.0) + noise
    r = np.clip(0.51 + var, 0.0, 1.0)
    g = np.clip(0.28 + var * 0.75, 0.0, 1.0)
    b = np.clip(0.15 + var * 0.55, 0.0, 1.0)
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
