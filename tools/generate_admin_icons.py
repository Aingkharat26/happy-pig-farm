"""Generate crisp 256x256 transparent-background 2D game UI icons for the Happy Pig Farm Admin Panel."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(r"D:\ModelPigHappyPigFarm\AdminUI_Icons")
OUT_DIR.mkdir(parents=True, exist_ok=True)

S = 1024  # 4x supersampling -> 256x256


def new_canvas():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def finish(img: Image.Image, name: str):
    out = img.resize((256, 256), Image.Resampling.LANCZOS)
    path = OUT_DIR / name
    out.save(path, "PNG")
    print(f"Saved {path}")


def add_shadow(img: Image.Image, offset=(0, 18), blur=22, alpha=110) -> Image.Image:
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    a = img.getchannel("A")
    black = Image.new("RGBA", img.size, (12, 8, 22, alpha))
    sh.paste(black, offset, a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    sh.alpha_composite(img)
    return sh


def draw_badge_bg(draw: ImageDraw.ImageDraw, top_col, bot_col, border_col):
    pad = 84
    r = 210
    # Vertical gradient inside rounded rect via strips
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([pad, pad, S - pad, S - pad], radius=r, fill=255)
    grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(pad, S - pad):
        t = (y - pad) / (S - 2 * pad)
        col = tuple(int(top_col[i] * (1 - t) + bot_col[i] * t) for i in range(3)) + (255,)
        gd.line([(pad, y), (S - pad, y)], fill=col)
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    base.paste(grad, (0, 0), mask)
    bd = ImageDraw.Draw(base)
    # Glossy top highlight
    bd.rounded_rectangle([pad + 28, pad + 24, S - pad - 28, pad + 220], radius=140, fill=(255, 255, 255, 42))
    bd.rounded_rectangle([pad, pad, S - pad, S - pad], radius=r, outline=border_col, width=28)
    return base


def make_admin_shield():
    img = draw_badge_bg(None, (92, 62, 168), (52, 34, 102), (255, 206, 72, 255))
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Shield body
    shield = [
        (512, 220),
        (760, 290),
        (736, 560),
        (512, 790),
        (288, 560),
        (264, 290),
    ]
    d.polygon(shield, fill=(134, 88, 224, 255), outline=(255, 214, 88, 255), width=26)
    inner = [
        (512, 266),
        (712, 324),
        (692, 540),
        (512, 734),
        (332, 540),
        (312, 324),
    ]
    d.polygon(inner, fill=(104, 64, 186, 255))
    # Golden Crown inside shield
    crown = [
        (356, 560),
        (340, 390),
        (440, 468),
        (512, 348),
        (584, 468),
        (684, 390),
        (668, 560),
    ]
    d.polygon(crown, fill=(255, 212, 72, 255), outline=(196, 126, 20, 255), width=14)
    d.rounded_rectangle([356, 564, 668, 618], radius=24, fill=(255, 190, 48, 255), outline=(196, 126, 20, 255), width=14)
    # Crown gems
    for cx, cy, col in [(512, 348, (72, 224, 240, 255)), (340, 390, (255, 102, 146, 255)), (684, 390, (255, 102, 146, 255))]:
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=col, outline=(255, 255, 255, 230), width=8)
    fg = add_shadow(fg)
    img.alpha_composite(fg)
    finish(img, "icon_admin_shield.png")


def make_quick_actions():
    img = draw_badge_bg(None, (48, 178, 194), (28, 104, 134), (146, 244, 255, 255))
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    bolt = [
        (560, 200),
        (340, 520),
        (492, 520),
        (430, 824),
        (690, 468),
        (534, 468),
    ]
    d.polygon(bolt, fill=(255, 222, 68, 255), outline=(214, 128, 18, 255), width=22)
    # Inner highlight
    bolt_in = [
        (542, 252),
        (386, 492),
        (506, 492),
        (466, 738),
        (644, 496),
        (514, 496),
    ]
    d.polygon(bolt_in, fill=(255, 244, 146, 255))
    # Sparkles
    for sx, sy, sr in [(280, 310, 42), (736, 680, 48), (724, 278, 32)]:
        pts = [(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28), (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
               (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28), (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)]
        d.polygon(pts, fill=(255, 255, 255, 245))
    fg = add_shadow(fg)
    img.alpha_composite(fg)
    finish(img, "icon_quick_actions.png")


def make_coins_mail():
    img = draw_badge_bg(None, (244, 178, 54), (192, 106, 24), (255, 232, 142, 255))
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Coin stack (left-back)
    for idx, cy in enumerate([640, 560, 480]):
        d.ellipse([210, cy - 60, 530, cy + 80], fill=(246, 186, 36, 255), outline=(168, 96, 12, 255), width=18)
        d.ellipse([210, cy - 86, 530, cy + 54], fill=(255, 224, 84, 255), outline=(188, 114, 16, 255), width=16)
    d.ellipse([268, 418, 472, 514], fill=(255, 240, 146, 255))
    # Gift Envelope (right-front)
    d.rounded_rectangle([404, 424, 830, 744], radius=42, fill=(255, 246, 232, 255), outline=(196, 68, 68, 255), width=20)
    # Envelope flap
    d.polygon([(418, 438), (617, 608), (816, 438)], fill=(255, 224, 212, 255), outline=(218, 78, 78, 255), width=16)
    # Red wax seal / heart badge
    d.ellipse([562, 542, 672, 652], fill=(236, 62, 86, 255), outline=(255, 255, 255, 240), width=12)
    fg = add_shadow(fg)
    img.alpha_composite(fg)
    finish(img, "icon_coins_mail.png")


def make_items_crate():
    img = draw_badge_bg(None, (112, 182, 76), (58, 118, 46), (196, 242, 148, 255))
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Potion bottle peeking out (left)
    d.ellipse([260, 260, 470, 480], fill=(96, 236, 168, 255), outline=(32, 118, 78, 255), width=18)
    d.rounded_rectangle([326, 200, 404, 286], radius=16, fill=(214, 246, 255, 255), outline=(32, 118, 78, 255), width=14)
    # Carrot peeking out (right)
    d.polygon([(630, 216), (764, 330), (590, 460)], fill=(255, 138, 36, 255), outline=(182, 74, 12, 255), width=16)
    d.ellipse([678, 176, 760, 258], fill=(82, 208, 74, 255), outline=(42, 122, 38, 255), width=12)
    d.ellipse([724, 218, 804, 298], fill=(82, 208, 74, 255), outline=(42, 122, 38, 255), width=12)
    # Wooden crate box
    d.rounded_rectangle([244, 412, 780, 790], radius=36, fill=(198, 132, 72, 255), outline=(112, 64, 26, 255), width=22)
    # Planks
    for py in [516, 640]:
        d.line([(256, py), (768, py)], fill=(124, 72, 30, 255), width=16)
    # Rim
    d.rounded_rectangle([222, 390, 802, 472], radius=24, fill=(224, 158, 92, 255), outline=(112, 64, 26, 255), width=20)
    # Star emblem on crate
    cx, cy, r_out, r_in = 512, 626, 86, 40
    star = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r_out if k % 2 == 0 else r_in
        star.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(star, fill=(255, 224, 84, 255), outline=(146, 86, 18, 255), width=12)
    fg = add_shadow(fg)
    img.alpha_composite(fg)
    finish(img, "icon_items_crate.png")


def make_pig_spawn():
    img = draw_badge_bg(None, (242, 114, 162), (186, 58, 112), (255, 202, 224, 255))
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Ears
    d.polygon([(256, 410), (240, 210), (414, 294)], fill=(255, 164, 198, 255), outline=(176, 62, 108, 255), width=20)
    d.polygon([(768, 410), (784, 210), (610, 294)], fill=(255, 164, 198, 255), outline=(176, 62, 108, 255), width=20)
    # Head
    d.ellipse([236, 266, 788, 796], fill=(255, 188, 214, 255), outline=(176, 62, 108, 255), width=22)
    # Rosy cheeks
    d.ellipse([292, 540, 396, 620], fill=(255, 126, 164, 180))
    d.ellipse([628, 540, 732, 620], fill=(255, 126, 164, 180))
    # Eyes
    for ex in [386, 638]:
        d.ellipse([ex - 36, 420, ex + 36, 506], fill=(42, 24, 38, 255))
        d.ellipse([ex - 16, 434, ex + 10, 462], fill=(255, 255, 255, 255))
    # Snout
    d.ellipse([392, 532, 632, 706], fill=(255, 142, 182, 255), outline=(176, 62, 108, 255), width=16)
    d.ellipse([446, 578, 494, 654], fill=(142, 38, 78, 255))
    d.ellipse([530, 578, 578, 654], fill=(142, 38, 78, 255))
    fg = add_shadow(fg)
    img.alpha_composite(fg)
    finish(img, "icon_pig_spawn.png")


def make_balance_stats():
    img = draw_badge_bg(None, (86, 134, 232), (48, 74, 166), (176, 206, 255, 255))
    fg = new_canvas()
    d = ImageDraw.Draw(fg)
    # Card base
    d.rounded_rectangle([240, 230, 784, 790], radius=48, fill=(244, 248, 255, 255), outline=(44, 62, 128, 255), width=20)
    # 3 colorful bars
    bars = [
        (316, 520, 412, 706, (255, 122, 136, 255)),
        (464, 380, 560, 706, (255, 198, 62, 255)),
        (612, 446, 708, 706, (62, 212, 168, 255)),
    ]
    for x1, y1, x2, y2, col in bars:
        d.rounded_rectangle([x1, y1, x2, y2], radius=20, fill=col, outline=(44, 62, 128, 255), width=14)
    # Baseline
    d.line([(290, 712), (734, 712)], fill=(44, 62, 128, 255), width=18)
    # Trend line
    d.line([(364, 466), (512, 326), (660, 388)], fill=(54, 152, 246, 255), width=18)
    for px, py in [(364, 466), (512, 326), (660, 388)]:
        d.ellipse([px - 24, py - 24, px + 24, py + 24], fill=(255, 255, 255, 255), outline=(54, 152, 246, 255), width=12)
    fg = add_shadow(fg)
    img.alpha_composite(fg)
    finish(img, "icon_balance_stats.png")


if __name__ == "__main__":
    make_admin_shield()
    make_quick_actions()
    make_coins_mail()
    make_items_crate()
    make_pig_spawn()
    make_balance_stats()
