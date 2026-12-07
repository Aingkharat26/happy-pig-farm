"""Generate Happy Pig Farm sticker-style 256x256 PNG icons for the Admin Panel.

Matches the art style of HappyPigFarm_UI_Assets/icons/:
- Free-form silhouette (no square background)
- Warm dark-brown cartoon outline (#522214)
- Thick crisp white die-cut sticker border
- Soft warm drop shadow + glossy cel-shaded highlights
"""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(r"D:\ModelPigHappyPigFarm\AdminUI_Icons")
OUT_DIR.mkdir(parents=True, exist_ok=True)

S = 1024  # 4x supersampled canvas -> 256x256


def new_canvas():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def dilate_alpha(alpha: Image.Image, radius: int) -> Image.Image:
    # Fast, perfectly circular dilation via GaussianBlur + threshold
    blurred = alpha.filter(ImageFilter.GaussianBlur(radius * 0.55))
    return blurred.point(lambda p: 255 if p > 20 else 0)


def stickerize(fg: Image.Image, brown_r=22, white_r=46) -> Image.Image:
    """Wrap any RGBA illustration in dark-brown outline + white sticker border + soft drop shadow."""
    alpha = fg.getchannel("A")

    # 1. Dark-brown cartoon outline
    brown_mask = dilate_alpha(alpha, brown_r)
    brown_layer = Image.new("RGBA", (S, S), (84, 34, 18, 255))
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
    sh_col = Image.new("RGBA", (S, S), (92, 62, 38, 110))
    shadow.paste(sh_col, (0, 22), sh_alpha)
    shadow.alpha_composite(sticker)
    return shadow


def finish(img: Image.Image, name: str):
    out = img.resize((256, 256), Image.Resampling.LANCZOS)
    path = OUT_DIR / name
    out.save(path, "PNG")
    print(f"Saved {path}")


def draw_gloss_dot(d: ImageDraw.ImageDraw, x: int, y: int, r: int):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 235))
    d.ellipse([x + r + 8, y + int(r * 0.4), x + r + 8 + int(r * 0.6), y + int(r * 1.0)], fill=(255, 255, 255, 210))


def make_admin_shield():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Royal purple & gold shield
    shield = [
        (512, 168),
        (800, 252),
        (766, 594),
        (512, 856),
        (258, 594),
        (224, 252),
    ]
    d.polygon(shield, fill=(255, 204, 62, 255))
    inner = [
        (512, 224),
        (744, 294),
        (714, 574),
        (512, 796),
        (310, 574),
        (280, 294),
    ]
    d.polygon(inner, fill=(134, 88, 226, 255))
    # Upper glossy sheen on shield
    sheen = [
        (512, 234),
        (728, 298),
        (714, 420),
        (294, 420),
        (280, 298),
    ]
    d.polygon(sheen, fill=(164, 122, 246, 255))

    # Golden Crown inside shield
    crown = [
        (352, 574),
        (332, 396),
        (438, 476),
        (512, 344),
        (586, 476),
        (692, 396),
        (672, 574),
    ]
    d.polygon(crown, fill=(255, 214, 72, 255), outline=(146, 82, 14, 255), width=14)
    d.rounded_rectangle([350, 568, 674, 626], radius=24, fill=(255, 178, 38, 255), outline=(146, 82, 14, 255), width=14)
    for cx, cy, col in [
        (512, 344, (86, 232, 255, 255)),
        (332, 396, (255, 114, 152, 255)),
        (692, 396, (255, 114, 152, 255)),
    ]:
        d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=col, outline=(146, 82, 14, 255), width=10)
        d.ellipse([cx - 12, cy - 14, cx + 2, cy], fill=(255, 255, 255, 230))
    draw_gloss_dot(d, 380, 294, 18)
    finish(stickerize(fg), "icon_admin_shield.png")


def make_quick_actions():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Chunky golden lightning bolt with warm orange shading
    bolt = [
        (586, 150),
        (282, 540),
        (476, 540),
        (410, 874),
        (742, 464),
        (542, 464),
    ]
    d.polygon(bolt, fill=(255, 188, 38, 255))
    bolt_top = [
        (572, 182),
        (320, 514),
        (494, 514),
        (456, 760),
        (696, 488),
        (518, 488),
    ]
    d.polygon(bolt_top, fill=(255, 230, 84, 255))
    # Cute cyan/white sparkle stars around bolt
    for sx, sy, sr, col in [
        (260, 286, 62, (112, 234, 255, 255)),
        (756, 710, 68, (255, 224, 96, 255)),
    ]:
        pts = [
            (sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
            (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
            (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
            (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28),
        ]
        d.polygon(pts, fill=col, outline=(84, 34, 18, 255), width=10)
    draw_gloss_dot(d, 496, 294, 20)
    finish(stickerize(fg), "icon_quick_actions.png")


def make_coins_mail():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Star Coin (back-left)
    d.ellipse([156, 194, 556, 594], fill=(246, 174, 28, 255), outline=(146, 78, 14, 255), width=16)
    d.ellipse([196, 234, 516, 554], fill=(255, 214, 62, 255))
    # Star on coin
    cx, cy, r_out, r_in = 356, 394, 114, 52
    star = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r_out if k % 2 == 0 else r_in
        star.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(star, fill=(255, 242, 134, 255), outline=(214, 132, 18, 255), width=10)
    draw_gloss_dot(d, 256, 276, 18)

    # Cozy Cream & Coral Envelope (front-right)
    d.rounded_rectangle([358, 412, 868, 796], radius=48, fill=(255, 244, 224, 255), outline=(146, 78, 34, 255), width=16)
    d.polygon([(374, 426), (613, 624), (852, 426)], fill=(255, 212, 198, 255), outline=(146, 78, 34, 255), width=14)
    # Coral heart/wax seal
    d.ellipse([546, 556, 680, 690], fill=(244, 86, 112, 255), outline=(146, 36, 48, 255), width=12)
    draw_gloss_dot(d, 586, 590, 14)
    finish(stickerize(fg), "icon_coins_mail.png")


def make_items_crate():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Green Potion Bottle peeking out left
    d.ellipse([232, 248, 474, 490], fill=(82, 218, 152, 255), outline=(42, 116, 76, 255), width=16)
    d.rounded_rectangle([310, 174, 396, 276], radius=18, fill=(214, 246, 255, 255), outline=(42, 116, 76, 255), width=14)
    d.rounded_rectangle([322, 148, 384, 194], radius=10, fill=(208, 142, 74, 255), outline=(112, 64, 26, 255), width=10)
    draw_gloss_dot(d, 294, 326, 16)

    # Carrot peeking out right
    d.polygon([(622, 196), (784, 320), (574, 470)], fill=(255, 142, 36, 255), outline=(168, 68, 12, 255), width=16)
    d.ellipse([678, 146, 774, 242], fill=(86, 206, 74, 255), outline=(42, 116, 36, 255), width=12)
    d.ellipse([732, 196, 824, 288], fill=(86, 206, 74, 255), outline=(42, 116, 36, 255), width=12)

    # Cozy Wooden Crate
    d.rounded_rectangle([216, 404, 808, 824], radius=44, fill=(218, 148, 76, 255), outline=(112, 60, 22, 255), width=18)
    for py in [528, 668]:
        d.line([(230, py), (794, py)], fill=(124, 68, 28, 255), width=14)
    d.rounded_rectangle([192, 378, 832, 474], radius=28, fill=(242, 174, 96, 255), outline=(112, 60, 22, 255), width=18)
    # Golden Star Badge on crate
    cx, cy, r_out, r_in = 512, 646, 94, 44
    star = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r_out if k % 2 == 0 else r_in
        star.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(star, fill=(255, 224, 78, 255), outline=(146, 82, 16, 255), width=12)
    finish(stickerize(fg), "icon_items_crate.png")


def make_pig_spawn():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Cute floppy/perky pig ears like icon_11_my_pigs
    d.polygon([(224, 440), (192, 202), (416, 288)], fill=(255, 164, 196, 255), outline=(126, 44, 64, 255), width=16)
    d.polygon([(800, 440), (832, 202), (608, 288)], fill=(255, 164, 196, 255), outline=(126, 44, 64, 255), width=16)
    d.polygon([(256, 404), (242, 256), (380, 314)], fill=(255, 122, 162, 255))
    d.polygon([(768, 404), (782, 256), (644, 314)], fill=(255, 122, 162, 255))

    # Chubby Pink Head
    d.ellipse([196, 250, 828, 816], fill=(255, 192, 214, 255), outline=(126, 44, 64, 255), width=16)
    # Rosy cheeks
    d.ellipse([258, 540, 386, 636], fill=(255, 146, 178, 190))
    d.ellipse([638, 540, 766, 636], fill=(255, 146, 178, 190))
    # Happy curved eyes (like icon_11_my_pigs!)
    for ex in [374, 650]:
        d.arc([ex - 48, 434, ex + 48, 534], start=195, end=345, fill=(76, 32, 22, 255), width=26)
    # Big cute snout
    d.ellipse([364, 514, 660, 718], fill=(255, 152, 186, 255), outline=(168, 64, 92, 255), width=14)
    d.ellipse([434, 566, 490, 662], fill=(92, 34, 42, 255))
    d.ellipse([534, 566, 590, 662], fill=(92, 34, 42, 255))
    draw_gloss_dot(d, 486, 314, 22)
    finish(stickerize(fg), "icon_pig_spawn.png")


def make_balance_stats():
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Cozy Cream Clipboard / Card
    d.rounded_rectangle([206, 214, 818, 830], radius=56, fill=(255, 248, 232, 255), outline=(126, 74, 36, 255), width=18)
    # Wooden/Gold clip at top
    d.rounded_rectangle([392, 160, 632, 252], radius=28, fill=(255, 196, 62, 255), outline=(126, 74, 36, 255), width=14)
    # 3 vibrant rounded bars
    bars = [
        (292, 536, 404, 738, (255, 118, 134, 255)),
        (456, 386, 568, 738, (255, 200, 64, 255)),
        (620, 462, 732, 738, (76, 212, 166, 255)),
    ]
    for x1, y1, x2, y2, col in bars:
        d.rounded_rectangle([x1, y1, x2, y2], radius=22, fill=col, outline=(104, 58, 30, 255), width=12)
    d.line([(264, 746), (760, 746)], fill=(104, 58, 30, 255), width=16)
    # Trend line
    d.line([(348, 476), (512, 326), (676, 396)], fill=(72, 168, 246, 255), width=18)
    for px, py in [(348, 476), (512, 326), (676, 396)]:
        d.ellipse([px - 24, py - 24, px + 24, py + 24], fill=(255, 255, 255, 255), outline=(72, 168, 246, 255), width=12)
    finish(stickerize(fg), "icon_balance_stats.png")


if __name__ == "__main__":
    make_admin_shield()
    make_quick_actions()
    make_coins_mail()
    make_items_crate()
    make_pig_spawn()
    make_balance_stats()
