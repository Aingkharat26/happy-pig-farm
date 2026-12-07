"""Generate Happy Pig Farm sticker-style 256x256 PNG illustrations (v3)
for the redesigned Admin Control Panel Quick Action cards & header/footer decorations.

Style:
- Free-form silhouette on transparent RGBA background
- Warm dark-brown cartoon outline (#542212)
- Crisp white die-cut sticker border (GaussianBlur + point threshold)
- Soft warm drop shadow + glossy cel-shaded highlights
- 4x supersampled (1024x1024) downsampled via LANCZOS to 256x256
"""

from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(r"D:\ModelPigHappyPigFarm\AdminUI_Icons\v3")
OUT_DIR.mkdir(parents=True, exist_ok=True)

S = 1024  # 4x supersampled canvas -> 256x256
OUTLINE = (84, 34, 18, 255)


def new_canvas() -> Image.Image:
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def dilate_alpha(alpha: Image.Image, radius: int) -> Image.Image:
    """Fast, smooth circular dilation via GaussianBlur + point threshold."""
    blurred = alpha.filter(ImageFilter.GaussianBlur(radius * 0.55))
    return blurred.point(lambda p: 255 if p > 20 else 0)


def stickerize(fg: Image.Image, brown_r: int = 18, white_r: int = 42) -> Image.Image:
    """Wrap RGBA illustration in dark-brown outline + white sticker border + soft drop shadow."""
    alpha = fg.getchannel("A")

    # 1. Dark-brown cartoon outline
    brown_mask = dilate_alpha(alpha, brown_r)
    brown_layer = Image.new("RGBA", (S, S), OUTLINE)
    brown_out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    brown_out.paste(brown_layer, (0, 0), brown_mask)
    brown_out.alpha_composite(fg)

    # 2. Crisp white die-cut sticker border
    white_mask = dilate_alpha(brown_mask, white_r)
    white_layer = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    sticker = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sticker.paste(white_layer, (0, 0), white_mask)
    sticker.alpha_composite(brown_out)

    # 3. Soft warm drop shadow underneath
    sh_alpha = white_mask.filter(ImageFilter.GaussianBlur(14))
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh_col = Image.new("RGBA", (S, S), (82, 48, 32, 105))
    shadow.paste(sh_col, (0, 20), sh_alpha)
    shadow.alpha_composite(sticker)
    return shadow


def finish(img: Image.Image, name: str) -> Path:
    out = img.resize((256, 256), Image.Resampling.LANCZOS)
    path = OUT_DIR / name
    out.save(path, "PNG")
    print(f"Saved {path}")
    return path


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for cand in [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ]:
        if Path(cand).exists():
            return ImageFont.truetype(cand, size=size)
    return ImageFont.load_default()


def draw_gloss_dot(d: ImageDraw.ImageDraw, x: int, y: int, r: int):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 235))
    r2 = max(4, int(r * 0.55))
    dx = int(r * 1.45)
    dy = int(r * 0.7)
    d.ellipse([x + dx - r2, y + dy - r2, x + dx + r2, y + dy + r2], fill=(255, 255, 255, 210))


def draw_sparkle(d: ImageDraw.ImageDraw, sx: int, sy: int, sr: int, col: tuple[int, int, int, int], width: int = 8):
    pts = [
        (sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
        (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
        (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
        (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28),
    ]
    d.polygon(pts, fill=col, outline=OUTLINE, width=width)


def draw_heart(d: ImageDraw.ImageDraw, cx: int, cy: int, size: int, fill, highlight=None, outline_w: int = 12):
    r = int(size * 0.34)
    # Two top lobes + bottom triangle
    pts_poly = [
        (cx - size * 0.62, cy - size * 0.05),
        (cx, cy + size * 0.68),
        (cx + size * 0.62, cy - size * 0.05),
        (cx, cy - size * 0.28),
    ]
    # Draw outline lobes first, then inner fill for clean silhouette
    d.ellipse([cx - size * 0.65 - outline_w, cy - size * 0.48 - outline_w,
               cx + size * 0.02 + outline_w, cy + size * 0.19 + outline_w], fill=OUTLINE)
    d.ellipse([cx - size * 0.02 - outline_w, cy - size * 0.48 - outline_w,
               cx + size * 0.65 + outline_w, cy + size * 0.19 + outline_w], fill=OUTLINE)
    d.polygon([
        (cx - size * 0.62 - outline_w, cy - size * 0.02),
        (cx, cy + size * 0.68 + outline_w * 1.2),
        (cx + size * 0.62 + outline_w, cy - size * 0.02),
        (cx, cy - size * 0.28),
    ], fill=OUTLINE)

    d.ellipse([cx - size * 0.65, cy - size * 0.48, cx + size * 0.02, cy + size * 0.19], fill=fill)
    d.ellipse([cx - size * 0.02, cy - size * 0.48, cx + size * 0.65, cy + size * 0.19], fill=fill)
    d.polygon(pts_poly, fill=fill)
    if highlight:
        d.ellipse([cx - size * 0.48, cy - size * 0.36, cx - size * 0.18, cy - size * 0.10], fill=highlight)


def draw_crown(d: ImageDraw.ImageDraw, cx: int, bottom_y: int, w: int, h: int, outline_w: int = 12):
    hw = w // 2
    pts = [
        (cx - hw * 0.88, bottom_y),
        (cx - hw, bottom_y - h * 0.78),
        (cx - hw * 0.42, bottom_y - h * 0.36),
        (cx, bottom_y - h),
        (cx + hw * 0.42, bottom_y - h * 0.36),
        (cx + hw, bottom_y - h * 0.78),
        (cx + hw * 0.88, bottom_y),
    ]
    d.polygon(pts, fill=(255, 214, 68, 255), outline=OUTLINE, width=outline_w)
    # Inner highlight band
    d.rounded_rectangle(
        [cx - hw * 0.90, bottom_y - h * 0.16, cx + hw * 0.90, bottom_y + h * 0.10],
        radius=max(8, int(h * 0.1)),
        fill=(255, 178, 36, 255),
        outline=OUTLINE,
        width=outline_w,
    )
    # Gems on crown tips & center
    gems = [
        (cx, bottom_y - h, (86, 232, 255, 255), int(w * 0.085)),
        (cx - hw, bottom_y - h * 0.78, (255, 96, 134, 255), int(w * 0.07)),
        (cx + hw, bottom_y - h * 0.78, (255, 96, 134, 255), int(w * 0.07)),
    ]
    for gx, gy, gcol, gr in gems:
        d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=gcol, outline=OUTLINE, width=max(6, outline_w - 3))
        d.ellipse([gx - gr * 0.45, gy - gr * 0.45, gx, gy], fill=(255, 255, 255, 225))


def draw_pig_face(
    d: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    r: int,
    body_col=(255, 192, 214, 255),
    shade_col=(255, 156, 190, 255),
    snout_col=(255, 138, 176, 255),
    outline_w: int = 12,
    happy_eyes: bool = False,
):
    # Ears
    ear_l = [(cx - r * 0.84, cy - r * 0.18), (cx - r * 0.98, cy - r * 1.02), (cx - r * 0.24, cy - r * 0.74)]
    ear_r = [(cx + r * 0.84, cy - r * 0.18), (cx + r * 0.98, cy - r * 1.02), (cx + r * 0.24, cy - r * 0.74)]
    d.polygon(ear_l, fill=body_col, outline=OUTLINE, width=outline_w)
    d.polygon(ear_r, fill=body_col, outline=OUTLINE, width=outline_w)
    d.polygon([(cx - r * 0.74, cy - r * 0.30), (cx - r * 0.82, cy - r * 0.82), (cx - r * 0.36, cy - r * 0.64)], fill=snout_col)
    d.polygon([(cx + r * 0.74, cy - r * 0.30), (cx + r * 0.82, cy - r * 0.82), (cx + r * 0.36, cy - r * 0.64)], fill=snout_col)

    # Head base + lower cel shadow
    d.ellipse([cx - r, cy - r * 0.92, cx + r, cy + r * 0.92], fill=body_col, outline=OUTLINE, width=outline_w)
    d.arc([cx - r * 0.88, cy - r * 0.78, cx + r * 0.88, cy + r * 0.82], start=20, end=160, fill=shade_col, width=max(10, int(r * 0.14)))

    # Rosy cheeks
    cr = int(r * 0.22)
    d.ellipse([cx - r * 0.76, cy + r * 0.08, cx - r * 0.76 + cr * 2, cy + r * 0.08 + cr * 1.3], fill=(255, 134, 170, 185))
    d.ellipse([cx + r * 0.76 - cr * 2, cy + r * 0.08, cx + r * 0.76, cy + r * 0.08 + cr * 1.3], fill=(255, 134, 170, 185))

    # Eyes
    for side in (-1, 1):
        ex = cx + side * int(r * 0.42)
        ey = cy - int(r * 0.14)
        if happy_eyes:
            er = int(r * 0.16)
            d.arc([ex - er, ey - er, ex + er, ey + er], start=195, end=345, fill=OUTLINE, width=max(10, int(r * 0.09)))
        else:
            er = int(r * 0.14)
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(56, 26, 20, 255))
            d.ellipse([ex - er * 0.55, ey - er * 0.60, ex + er * 0.05, ey], fill=(255, 255, 255, 240))

    # Snout
    sw, sh = int(r * 0.46), int(r * 0.30)
    sy = cy + int(r * 0.24)
    d.ellipse([cx - sw, sy - sh, cx + sw, sy + sh], fill=snout_col, outline=OUTLINE, width=max(8, outline_w - 2))
    nw, nh = int(sw * 0.18), int(sh * 0.42)
    for side in (-1, 1):
        nx = cx + side * int(sw * 0.36)
        d.ellipse([nx - nw, sy - nh, nx + nw, sy + nh], fill=(92, 34, 42, 255))

    # Gloss highlight on forehead
    draw_gloss_dot(d, cx - int(r * 0.32), cy - int(r * 0.58), max(6, int(r * 0.08)))


# ---------------------------------------------------------------------------
# 1. card_grow_adult.png
# ---------------------------------------------------------------------------
def make_card_grow_adult():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # Red royal cape behind & around shoulders
    cape_outer = [
        (230, 560), (794, 560), (846, 818),
        (512, 876), (178, 818),
    ]
    d.polygon(cape_outer, fill=(224, 48, 72, 255), outline=OUTLINE, width=14)
    # Dark crimson inner fold
    d.polygon([(270, 620), (512, 856), (754, 620), (786, 796), (512, 862), (238, 796)],
              fill=(182, 28, 54, 255))
    # Fluffy white royal collar trim
    for cx, cy, cr in [
        (332, 578, 56), (416, 610, 58), (512, 622, 62), (608, 610, 58), (692, 578, 56)
    ]:
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(255, 250, 248, 255), outline=OUTLINE, width=12)
    # Inner white fill so collar puffs blend seamlessly
    d.rounded_rectangle([326, 558, 698, 636], radius=34, fill=(255, 250, 248, 255))
    # Gold cape clasp
    d.ellipse([478, 594, 546, 662], fill=(255, 206, 58, 255), outline=OUTLINE, width=10)
    d.ellipse([494, 608, 514, 628], fill=(255, 248, 196, 230))

    # Cute chubby pink piggy head
    draw_pig_face(d, 512, 434, 212, outline_w=14)

    # Golden crown perched on head
    draw_crown(d, 512, 266, 268, 146, outline_w=12)

    # "Adult" badge at bottom-right
    bx1, by1, bx2, by2 = 556, 724, 862, 854
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=64, fill=(138, 78, 44, 255), outline=OUTLINE, width=14)
    d.rounded_rectangle([bx1 + 10, by1 + 10, bx2 - 10, by2 - 10], radius=54, fill=(255, 236, 178, 255), outline=(188, 114, 48, 255), width=8)
    font = load_font(76)
    d.text((709, 789), "Adult", fill=(104, 48, 22, 255), font=font, anchor="mm")

    draw_sparkle(d, 214, 290, 42, (255, 228, 102, 255))
    draw_sparkle(d, 816, 332, 36, (255, 228, 102, 255))
    finish(stickerize(fg), "card_grow_adult.png")


# ---------------------------------------------------------------------------
# 2. card_full_care.png
# ---------------------------------------------------------------------------
def make_card_full_care():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # Handle on top of first-aid kit
    d.rounded_rectangle([396, 204, 628, 326], radius=48, fill=(255, 194, 52, 255), outline=OUTLINE, width=14)
    d.rounded_rectangle([438, 244, 586, 316], radius=24, fill=(0, 0, 0, 0), outline=OUTLINE, width=10)
    # Clear inside of handle
    d.rounded_rectangle([442, 248, 582, 312], radius=20, fill=(0, 0, 0, 0))

    # White first-aid kit body
    d.rounded_rectangle([226, 294, 798, 746], radius=64, fill=(252, 250, 248, 255), outline=OUTLINE, width=16)
    # Soft cool shadow along bottom of kit
    d.rounded_rectangle([244, 650, 780, 730], radius=42, fill=(224, 232, 242, 255))
    # Top lid seam + gold clasp
    d.line([(236, 404), (788, 404)], fill=(214, 218, 228, 255), width=12)
    d.rounded_rectangle([466, 376, 558, 434], radius=18, fill=(255, 198, 58, 255), outline=OUTLINE, width=10)

    # Bold red cross in center
    d.rounded_rectangle([474, 434, 550, 650], radius=18, fill=(242, 62, 82, 255), outline=OUTLINE, width=10)
    d.rounded_rectangle([404, 504, 620, 580], radius=18, fill=(242, 62, 82, 255), outline=OUTLINE, width=10)
    d.rounded_rectangle([484, 444, 540, 640], radius=12, fill=(242, 62, 82, 255))
    d.rounded_rectangle([414, 514, 610, 570], radius=12, fill=(242, 62, 82, 255))

    # Glossy pink heart (bottom-left)
    draw_heart(d, 286, 706, 178, fill=(255, 112, 160, 255), highlight=(255, 194, 218, 230), outline_w=12)

    # Green lightning battery (bottom-right)
    d.rounded_rectangle([692, 466, 756, 514], radius=12, fill=(218, 230, 238, 255), outline=OUTLINE, width=10)
    d.rounded_rectangle([624, 496, 824, 804], radius=38, fill=(64, 214, 128, 255), outline=OUTLINE, width=14)
    d.rounded_rectangle([644, 516, 690, 780], radius=22, fill=(116, 240, 166, 255))
    # White lightning bolt inside battery
    bolt = [(746, 554), (674, 658), (722, 658), (700, 752), (778, 638), (728, 638)]
    d.polygon(bolt, fill=(255, 250, 224, 255), outline=OUTLINE, width=8)

    draw_sparkle(d, 220, 278, 38, (255, 228, 102, 255))
    draw_sparkle(d, 808, 290, 34, (132, 240, 255, 255))
    finish(stickerize(fg), "card_full_care.png")


# ---------------------------------------------------------------------------
# 3. card_instant_birth.png
# ---------------------------------------------------------------------------
def make_card_instant_birth():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # Back rim of cozy straw nest
    d.ellipse([184, 512, 840, 774], fill=(166, 104, 46, 255), outline=OUTLINE, width=14)

    # 3 cute pink piglets snuggled inside
    draw_pig_face(d, 418, 474, 148, outline_w=12, happy_eyes=False)
    draw_pig_face(d, 636, 514, 126, outline_w=12, happy_eyes=True)
    draw_pig_face(d, 488, 566, 122, outline_w=12, happy_eyes=False)

    # Front woven straw nest bowl
    d.chord([174, 486, 850, 846], start=0, end=180, fill=(224, 158, 72, 255), outline=OUTLINE, width=14)
    # Straw texture arcs
    for sx1, sy1, sx2, sy2 in [
        (230, 620, 560, 760),
        (420, 640, 790, 760),
        (260, 680, 740, 810),
    ]:
        d.arc([sx1, sy1, sx2, sy2], start=10, end=170, fill=(176, 112, 44, 255), width=12)

    # White thought/speech bubble with pink heart (top-right)
    bx, by, br = 708, 292, 114
    d.ellipse([bx - br, by - br * 0.88, bx + br, by + br * 0.88], fill=(255, 252, 250, 255), outline=OUTLINE, width=12)
    # Bubble tail
    d.polygon([(622, 362), (586, 424), (664, 384)], fill=(255, 252, 250, 255), outline=OUTLINE, width=10)
    d.ellipse([bx - br + 12, by - br * 0.88 + 12, bx + br - 12, by + br * 0.88 - 12], fill=(255, 252, 250, 255))
    draw_heart(d, bx, by + 10, 92, fill=(255, 96, 144, 255), highlight=(255, 190, 212, 230), outline_w=8)

    draw_sparkle(d, 234, 360, 36, (255, 224, 102, 255))
    finish(stickerize(fg), "card_instant_birth.png")


# ---------------------------------------------------------------------------
# 4. card_rush_exp.png
# ---------------------------------------------------------------------------
def make_card_rush_exp():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # Unrolled parchment treasure map (tilted slightly)
    map_poly = [
        (196, 366), (412, 292), (620, 326), (808, 274),
        (764, 714), (568, 768), (370, 728), (156, 784),
    ]
    d.polygon(map_poly, fill=(252, 232, 186, 255), outline=OUTLINE, width=14)

    # Green land patches on map
    d.polygon([(232, 434), (420, 376), (484, 520), (316, 654), (212, 586)], fill=(134, 206, 108, 255))
    d.polygon([(520, 368), (748, 330), (728, 560), (546, 520)], fill=(154, 216, 122, 255))
    # Fold crease lines
    d.line([(412, 304), (370, 718)], fill=(214, 184, 134, 255), width=10)
    d.line([(620, 336), (568, 756)], fill=(214, 184, 134, 255), width=10)

    # Red dotted treasure path
    path_pts = [
        (294, 622), (344, 578), (408, 558), (472, 558),
        (536, 534), (586, 488), (628, 436),
    ]
    for px, py in path_pts:
        d.ellipse([px - 14, py - 14, px + 14, py + 14], fill=(236, 68, 74, 255))

    # Red location pin (top-right)
    px, py = 648, 314
    d.polygon([(px - 74, py + 24), (px, py + 148), (px + 74, py + 24)], fill=(238, 62, 78, 255), outline=OUTLINE, width=12)
    d.ellipse([px - 84, py - 84, px + 84, py + 84], fill=(246, 74, 88, 255), outline=OUTLINE, width=12)
    d.ellipse([px - 36, py - 36, px + 36, py + 36], fill=(255, 250, 246, 255), outline=OUTLINE, width=8)
    draw_gloss_dot(d, px - 42, py - 44, 12)

    # Golden compass (bottom-right)
    cx, cy, cr = 682, 684, 152
    # Top ring
    d.ellipse([cx - 34, cy - cr - 38, cx + 34, cy - cr + 26], fill=(255, 206, 58, 255), outline=OUTLINE, width=12)
    d.ellipse([cx - 14, cy - cr - 18, cx + 14, cy - cr + 6], fill=(0, 0, 0, 0))
    # Outer gold rim
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(255, 202, 54, 255), outline=OUTLINE, width=14)
    # Cream dial
    d.ellipse([cx - cr + 28, cy - cr + 28, cx + cr - 28, cy + cr - 28], fill=(255, 248, 228, 255), outline=OUTLINE, width=8)
    # Compass needle (red NE, white/blue SW)
    d.polygon([(cx - 24, cy - 16), (cx + 76, cy - 76), (cx + 16, cy + 24)], fill=(240, 66, 78, 255), outline=OUTLINE, width=8)
    d.polygon([(cx - 24, cy - 16), (cx - 76, cy + 76), (cx + 16, cy + 24)], fill=(120, 198, 244, 255), outline=OUTLINE, width=8)
    d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(255, 212, 68, 255), outline=OUTLINE, width=8)

    finish(stickerize(fg), "card_rush_exp.png")


# ---------------------------------------------------------------------------
# 5. card_rush_coop.png
# ---------------------------------------------------------------------------
def make_card_rush_coop():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # Purple energy aura puffs behind boss pig
    for ax, ay, ar in [(294, 520, 124), (730, 520, 124), (512, 410, 198)]:
        d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=(166, 94, 246, 175))

    # Small demon bat wings
    wing_l = [(290, 480), (156, 398), (192, 526), (256, 566)]
    wing_r = [(734, 480), (868, 398), (832, 526), (768, 566)]
    d.polygon(wing_l, fill=(108, 46, 164, 255), outline=OUTLINE, width=12)
    d.polygon(wing_r, fill=(108, 46, 164, 255), outline=OUTLINE, width=12)

    # Curved dark-purple demon horns
    horn_l = [(368, 344), (280, 176), (370, 216), (434, 304)]
    horn_r = [(656, 344), (744, 176), (654, 216), (590, 304)]
    d.polygon(horn_l, fill=(92, 40, 134, 255), outline=OUTLINE, width=12)
    d.polygon(horn_r, fill=(92, 40, 134, 255), outline=OUTLINE, width=12)

    # Boss pig head (purple-plum palette)
    cx, cy, r = 512, 444, 192
    d.ellipse([cx - r, cy - r * 0.90, cx + r, cy + r * 0.90], fill=(154, 86, 212, 255), outline=OUTLINE, width=14)
    # Fierce cute brows & glowing yellow eyes
    for side in (-1, 1):
        ex = cx + side * 78
        ey = cy - 22
        d.ellipse([ex - 30, ey - 28, ex + 30, ey + 28], fill=(255, 224, 72, 255), outline=OUTLINE, width=8)
        d.ellipse([ex - 10, ey - 12, ex + 10, ey + 12], fill=(64, 20, 48, 255))
    d.line([(392, cy - 68), (484, cy - 36)], fill=OUTLINE, width=18)
    d.line([(632, cy - 68), (540, cy - 36)], fill=OUTLINE, width=18)

    # Demon pig snout
    d.ellipse([cx - 86, cy + 16, cx + 86, cy + 126], fill=(208, 118, 226, 255), outline=OUTLINE, width=12)
    d.ellipse([cx - 42, cy + 44, cx - 16, cy + 96], fill=(72, 22, 82, 255))
    d.ellipse([cx + 16, cy + 44, cx + 42, cy + 96], fill=(72, 22, 82, 255))

    # Crossed golden swords in front
    def draw_sword(x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy)
        ux, uy = dx / ln, dy / ln
        px, py = -uy, ux
        # Blade (from tip x2,y2 down to guard)
        gx, gy = x1 + ux * 130, y1 + uy * 130
        blade = [
            (gx + px * 32, gy + py * 32),
            (x2 - ux * 40 + px * 26, y2 - uy * 40 + py * 26),
            (x2, y2),
            (x2 - ux * 40 - px * 26, y2 - uy * 40 - py * 26),
            (gx - px * 32, gy - py * 32),
        ]
        d.polygon(blade, fill=(246, 250, 255, 255), outline=OUTLINE, width=12)
        # Center ridge highlight
        d.line([(gx, gy), (x2 - ux * 28, y2 - uy * 28)], fill=(198, 218, 240, 255), width=10)
        # Handle
        d.line([(x1, y1), (gx, gy)], fill=(144, 72, 34, 255), width=32)
        # Gold crossguard
        d.line([(gx - px * 78, gy - py * 78), (gx + px * 78, gy + py * 78)], fill=OUTLINE, width=38)
        d.line([(gx - px * 74, gy - py * 74), (gx + px * 74, gy + py * 74)], fill=(255, 202, 52, 255), width=22)
        # Gold pommel
        d.ellipse([x1 - 24, y1 - 24, x1 + 24, y1 + 24], fill=(255, 202, 52, 255), outline=OUTLINE, width=10)

    draw_sword(296, 822, 704, 514)
    draw_sword(728, 822, 320, 514)

    draw_sparkle(d, 236, 304, 34, (226, 152, 255, 255))
    draw_sparkle(d, 788, 304, 34, (226, 152, 255, 255))
    finish(stickerize(fg), "card_rush_coop.png")


# ---------------------------------------------------------------------------
# 6. card_reset_cd.png
# ---------------------------------------------------------------------------
def make_card_reset_cd():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # White-and-red calendar body
    d.rounded_rectangle([208, 266, 738, 766], radius=54, fill=(255, 250, 246, 255), outline=OUTLINE, width=16)
    # Red top header bar
    d.rounded_rectangle([208, 266, 738, 410], radius=54, fill=(242, 76, 94, 255), outline=OUTLINE, width=16)
    d.rectangle([216, 354, 730, 410], fill=(242, 76, 94, 255))
    d.line([(216, 410), (730, 410)], fill=OUTLINE, width=14)

    # Spiral rings at top
    for rx in [324, 473, 622]:
        d.rounded_rectangle([rx - 22, 198, rx + 22, 316], radius=20, fill=(224, 232, 244, 255), outline=OUTLINE, width=12)

    # Calendar grid squares
    for row in range(3):
        for col in range(4):
            gx1 = 266 + col * 108
            gy1 = 454 + row * 92
            col_sq = (255, 166, 178, 255) if (row == 1 and col == 2) else (228, 232, 242, 255)
            d.rounded_rectangle([gx1, gy1, gx1 + 80, gy1 + 66], radius=16, fill=col_sq)

    # Green circular refresh badge (bottom-right)
    cx, cy, cr = 684, 684, 156
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(64, 212, 118, 255), outline=OUTLINE, width=14)
    d.arc([cx - cr + 18, cy - cr + 18, cx + cr - 18, cy + cr - 18], start=200, end=340, fill=(134, 242, 172, 255), width=22)

    # Two crisp white circular refresh arrows inside badge
    ar = 84
    d.arc([cx - ar, cy - ar, cx + ar, cy + ar], start=205, end=355, fill=(255, 255, 255, 255), width=26)
    d.arc([cx - ar, cy - ar, cx + ar, cy + ar], start=25, end=175, fill=(255, 255, 255, 255), width=26)
    # Arrowheads
    d.polygon([(cx + ar - 26, cy - 18), (cx + ar + 26, cy - 18), (cx + ar + 2, cy + 28)], fill=(255, 255, 255, 255))
    d.polygon([(cx - ar - 26, cy + 18), (cx - ar + 26, cy + 18), (cx - ar - 2, cy - 28)], fill=(255, 255, 255, 255))

    draw_sparkle(d, 200, 720, 42, (255, 224, 96, 255))
    draw_sparkle(d, 804, 304, 34, (255, 224, 96, 255))
    finish(stickerize(fg), "card_reset_cd.png")


# ---------------------------------------------------------------------------
# 7. deco_header_shield.png
# ---------------------------------------------------------------------------
def make_deco_header_shield():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # Gold laurel leaves flanking left & right
    for side in (-1, 1):
        for i, (lx, ly, ang) in enumerate([
            (512 + side * 246, 650, side * 38),
            (512 + side * 292, 550, side * 26),
            (512 + side * 314, 444, side * 14),
            (512 + side * 296, 338, -side * 10),
        ]):
            lw, lh = 64, 36
            leaf_img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
            ld = ImageDraw.Draw(leaf_img)
            ld.ellipse([100 - lw, 100 - lh, 100 + lw, 100 + lh], fill=(255, 204, 58, 255), outline=OUTLINE, width=10)
            ld.line([(48, 100), (152, 100)], fill=(208, 134, 24, 255), width=6)
            rot = leaf_img.rotate(ang, resample=Image.Resampling.BICUBIC)
            fg.alpha_composite(rot, (int(lx - 100), int(ly - 100)))

    # Royal gold outer shield
    shield_out = [(512, 164), (772, 244), (742, 584), (512, 842), (282, 584), (252, 244)]
    d.polygon(shield_out, fill=(255, 204, 58, 255), outline=OUTLINE, width=14)
    # Royal purple inner shield
    shield_in = [(512, 220), (718, 286), (692, 562), (512, 782), (332, 562), (306, 286)]
    d.polygon(shield_in, fill=(124, 72, 218, 255), outline=OUTLINE, width=10)
    # Glossy purple upper sheen
    d.polygon([(512, 232), (702, 294), (692, 434), (318, 434), (308, 294)], fill=(156, 106, 242, 255))

    # Golden crown centered inside shield
    draw_crown(d, 512, 592, 266, 174, outline_w=12)
    draw_gloss_dot(d, 386, 294, 16)
    finish(stickerize(fg), "deco_header_shield.png")


# ---------------------------------------------------------------------------
# 8. deco_footer_pig.png
# ---------------------------------------------------------------------------
def make_deco_footer_pig():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)

    # Gold ribbon tails left & right
    ribbon_l = [(126, 464), (370, 444), (370, 624), (126, 604), (192, 534)]
    ribbon_r = [(898, 464), (654, 444), (654, 624), (898, 604), (832, 534)]
    d.polygon(ribbon_l, fill=(255, 196, 54, 255), outline=OUTLINE, width=14)
    d.polygon(ribbon_r, fill=(255, 196, 54, 255), outline=OUTLINE, width=14)
    # Ribbon inner highlight stripes
    d.line([(210, 492), (350, 480)], fill=(255, 236, 134, 255), width=12)
    d.line([(814, 492), (674, 480)], fill=(255, 236, 134, 255), width=12)

    # Gold circular crest frame
    d.ellipse([282, 282, 742, 742], fill=(255, 206, 60, 255), outline=OUTLINE, width=14)
    d.ellipse([318, 318, 706, 706], fill=(122, 62, 184, 255), outline=OUTLINE, width=10)

    # Cute pink piggy face in center
    draw_pig_face(d, 512, 524, 152, outline_w=12)

    draw_sparkle(d, 268, 326, 32, (255, 228, 102, 255))
    draw_sparkle(d, 756, 326, 32, (255, 228, 102, 255))
    finish(stickerize(fg), "deco_footer_pig.png")


if __name__ == "__main__":
    make_card_grow_adult()
    make_card_full_care()
    make_card_instant_birth()
    make_card_rush_exp()
    make_card_rush_coop()
    make_card_reset_cd()
    make_deco_header_shield()
    make_deco_footer_pig()
