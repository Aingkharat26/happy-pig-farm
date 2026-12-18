"""[AdminRedeemCodes 2026-12-18] Sticker-style icons for the Admin Console "REDEEM CODES" tab.

Same pipeline/style as tools/generate_admin_icons_v3.py (dark-brown outline, white die-cut
sticker border, soft drop shadow, 4x supersampled -> 256x256). No emoji, no text glyphs.

Output: assets/ui/admin_console/icons/Admin_Tab_Codes.png + Admin_Code_*.png
Run:    python tools/generate_admin_redeem_code_icons.py
"""

from pathlib import Path
import math
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_admin_icons_v3 as v3  # noqa: E402  (reuse stickerize / helpers)

S = v3.S
OUTLINE = v3.OUTLINE
OW = 14  # outline width at 4x
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "ui" / "admin_console" / "icons"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def finish(img: Image.Image, name: str) -> Path:
    out = img.resize((256, 256), Image.Resampling.LANCZOS)
    path = OUT_DIR / name
    out.save(path, "PNG")
    print(f"Saved {path}")
    return path


def canvas():
    img = v3.new_canvas()
    return img, ImageDraw.Draw(img)


# ---------------------------------------------------------------- ticket (tab icon)
def make_tab_codes():
    img, d = canvas()
    x0, y0, x1, y1 = 120, 270, 904, 760
    gold, gold_dark, gold_light = (255, 206, 72, 255), (232, 150, 36, 255), (255, 236, 150, 255)
    # body (rounded rect) rotated look via polygon tilt: draw straight then rotate whole layer
    layer = v3.new_canvas()
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([x0, y0, x1, y1], radius=60, fill=gold, outline=OUTLINE, width=OW)
    # side notches (punch holes)
    cy = (y0 + y1) // 2
    for nx in (x0, x1):
        ld.ellipse([nx - 62, cy - 62, nx + 62, cy + 62], fill=(0, 0, 0, 0), outline=OUTLINE, width=OW)
    # clear inside notches
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    for nx in (x0, x1):
        md.ellipse([nx - 62 + OW // 2, cy - 62 + OW // 2, nx + 62 - OW // 2, cy + 62 - OW // 2], fill=255)
    clear = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer.paste(clear, (0, 0), mask)
    ld = ImageDraw.Draw(layer)
    # lower shade band
    ld.rounded_rectangle([x0 + 70, y1 - 110, x1 - 70, y1 - 40], radius=30, fill=gold_dark)
    # inner frame
    ld.rounded_rectangle([x0 + 90, y0 + 50, x1 - 250, y1 - 140], radius=34, fill=gold_light, outline=OUTLINE, width=10)
    # code bars inside frame (abstract "code" stripes)
    bx = x0 + 130
    for i, w in enumerate([46, 22, 60, 22, 38, 60, 22, 46]):
        col = (196, 98, 30, 255) if i % 2 == 0 else (236, 128, 36, 255)
        ld.rounded_rectangle([bx, y0 + 90, bx + w, y1 - 180], radius=8, fill=col)
        bx += w + 18
    # perforation line
    px = x1 - 210
    for yy in range(y0 + 40, y1 - 40, 56):
        ld.rounded_rectangle([px - 9, yy, px + 9, yy + 30], radius=8, fill=OUTLINE)
    # star stub
    sx, sy, sr = x1 - 105, cy - 10, 78
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = sr if k % 2 == 0 else sr * 0.45
        pts.append((sx + rr * math.cos(ang), sy + rr * math.sin(ang)))
    ld.polygon(pts, fill=(255, 96, 134, 255), outline=OUTLINE, width=10)
    v3.draw_gloss_dot(ld, x0 + 70, y0 + 60, 18)
    layer = layer.rotate(12, resample=Image.Resampling.BICUBIC, center=(S // 2, S // 2))
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    v3.draw_sparkle(d, 860, 210, 70, (255, 250, 200, 255), width=8)
    v3.draw_sparkle(d, 170, 830, 48, (255, 250, 200, 255), width=7)
    return finish(v3.stickerize(img), "Admin_Tab_Codes.png")


# ---------------------------------------------------------------- uses (two pig faces + counter)
def make_uses():
    img, d = canvas()
    v3.draw_pig_face(d, 640, 430, 210, body_col=(255, 214, 228, 255), shade_col=(255, 176, 204, 255),
                     snout_col=(255, 156, 190, 255), outline_w=OW)
    v3.draw_pig_face(d, 400, 560, 250, outline_w=OW, happy_eyes=True)
    # tally badge
    d.ellipse([620, 640, 900, 920], fill=(62, 170, 66, 255), outline=OUTLINE, width=OW)
    for i in range(3):
        x = 690 + i * 50
        d.rounded_rectangle([x, 710, x + 24, 850], radius=10, fill=(255, 255, 255, 255))
    d.line([(668, 830), (860, 730)], fill=(255, 255, 255, 255), width=24)
    return finish(v3.stickerize(img), "Admin_Code_Uses.png")


# ---------------------------------------------------------------- calendar + clock
def make_calendar():
    img, d = canvas()
    x0, y0, x1, y1 = 140, 200, 820, 860
    d.rounded_rectangle([x0, y0, x1, y1], radius=56, fill=(255, 248, 232, 255), outline=OUTLINE, width=OW)
    d.rounded_rectangle([x0, y0, x1, y0 + 190], radius=56, fill=(222, 64, 52, 255), outline=OUTLINE, width=OW)
    d.rectangle([x0 + OW, y0 + 120, x1 - OW, y0 + 190 - OW // 2], fill=(222, 64, 52, 255))
    d.line([(x0, y0 + 190), (x1, y0 + 190)], fill=OUTLINE, width=OW)
    for rx in (x0 + 150, x1 - 150):
        d.rounded_rectangle([rx - 26, y0 - 70, rx + 26, y0 + 60], radius=24, fill=(255, 206, 72, 255), outline=OUTLINE, width=10)
    # grid days
    for r in range(3):
        for c in range(4):
            gx = x0 + 70 + c * 150
            gy = y0 + 250 + r * 125
            col = (255, 204, 92, 255) if (r, c) == (1, 2) else (236, 214, 184, 255)
            d.rounded_rectangle([gx, gy, gx + 100, gy + 85], radius=18, fill=col)
    # clock badge
    cx, cy, cr = 760, 770, 190
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(68, 150, 230, 255), outline=OUTLINE, width=OW)
    d.ellipse([cx - cr + 40, cy - cr + 40, cx + cr - 40, cy + cr - 40], fill=(255, 255, 255, 255), outline=OUTLINE, width=10)
    d.line([(cx, cy), (cx, cy - 100)], fill=OUTLINE, width=22)
    d.line([(cx, cy), (cx + 75, cy + 30)], fill=OUTLINE, width=22)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(222, 64, 52, 255))
    v3.draw_gloss_dot(d, x0 + 80, y0 + 60, 18)
    return finish(v3.stickerize(img), "Admin_Code_Calendar.png")


# ---------------------------------------------------------------- gift box
def make_gift():
    img, d = canvas()
    red, red_dark, gold = (226, 62, 70, 255), (178, 34, 48, 255), (255, 206, 72, 255)
    # bow loops
    d.ellipse([300, 150, 520, 360], fill=gold, outline=OUTLINE, width=OW)
    d.ellipse([500, 150, 720, 360], fill=gold, outline=OUTLINE, width=OW)
    # box
    d.rounded_rectangle([210, 480, 810, 880], radius=40, fill=red, outline=OUTLINE, width=OW)
    d.rounded_rectangle([230, 760, 790, 860], radius=30, fill=red_dark)
    # lid
    d.rounded_rectangle([160, 330, 860, 500], radius=40, fill=red, outline=OUTLINE, width=OW)
    # ribbons
    d.rectangle([450, 330 + OW // 2, 570, 500 - OW // 2], fill=gold)
    d.rectangle([450, 480 + OW // 2, 570, 880 - OW // 2], fill=gold)
    d.line([(450, 330), (450, 880)], fill=OUTLINE, width=10)
    d.line([(570, 330), (570, 880)], fill=OUTLINE, width=10)
    d.ellipse([455, 270, 565, 380], fill=gold, outline=OUTLINE, width=OW)
    v3.draw_gloss_dot(d, 260, 380, 20)
    v3.draw_sparkle(d, 860, 220, 60, (255, 250, 200, 255), width=8)
    return finish(v3.stickerize(img), "Admin_Code_Gift.png")


# ---------------------------------------------------------------- dice (random)
def _die(size, pips, fill):
    layer = v3.new_canvas()
    d = ImageDraw.Draw(layer)
    c = S // 2
    h = size // 2
    d.rounded_rectangle([c - h, c - h, c + h, c + h], radius=size // 5, fill=fill, outline=OUTLINE, width=OW)
    shade = tuple(int(v * 0.86) for v in fill[:3]) + (255,)
    d.rounded_rectangle([c - h + 30, c + h - 80, c + h - 30, c + h - 30], radius=24, fill=shade)
    off = size * 0.27
    spots = {
        1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)],
        4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
    }[pips]
    pr = size * 0.085
    for sx, sy in spots:
        px, py = c + sx * off, c + sy * off
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=OUTLINE)
    v3.draw_gloss_dot(d, int(c - h + 60), int(c - h + 55), 16)
    return layer


def make_dice():
    img, _ = canvas()
    a = _die(440, 5, (255, 255, 255, 255)).rotate(-14, resample=Image.Resampling.BICUBIC)
    b = _die(400, 3, (255, 206, 72, 255)).rotate(18, resample=Image.Resampling.BICUBIC)
    img.alpha_composite(b, (190, -150))
    img.alpha_composite(a, (-170, 130))
    d = ImageDraw.Draw(img)
    v3.draw_sparkle(d, 830, 790, 70, (120, 220, 255, 255), width=8)
    return finish(v3.stickerize(img), "Admin_Code_Dice.png")


# ---------------------------------------------------------------- trash can (delete)
def make_trash():
    img, d = canvas()
    body = (150, 160, 176, 255)
    d.polygon([(250, 330), (774, 330), (716, 880), (308, 880)], fill=body, outline=OUTLINE, width=OW)
    for x in (400, 512, 624):
        d.rounded_rectangle([x - 18, 400, x + 18, 800], radius=16, fill=(108, 116, 132, 255))
    d.rounded_rectangle([190, 230, 834, 330], radius=36, fill=(196, 204, 216, 255), outline=OUTLINE, width=OW)
    d.rounded_rectangle([420, 150, 604, 250], radius=34, fill=(196, 204, 216, 255), outline=OUTLINE, width=OW)
    # red badge X drawn as shapes
    cx, cy, r = 760, 760, 150
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(222, 64, 52, 255), outline=OUTLINE, width=OW)
    d.line([(cx - 60, cy - 60), (cx + 60, cy + 60)], fill=(255, 255, 255, 255), width=34)
    d.line([(cx + 60, cy - 60), (cx - 60, cy + 60)], fill=(255, 255, 255, 255), width=34)
    v3.draw_gloss_dot(d, 250, 270, 16)
    return finish(v3.stickerize(img), "Admin_Code_Trash.png")


# ---------------------------------------------------------------- restore (circular arrow)
def make_restore():
    img, d = canvas()
    cx, cy, r = 512, 540, 300
    green = (62, 170, 66, 255)
    d.arc([cx - r - 40, cy - r - 40, cx + r + 40, cy + r + 40], start=200, end=500, fill=OUTLINE, width=150)
    d.arc([cx - r - 26, cy - r - 26, cx + r + 26, cy + r + 26], start=203, end=497, fill=green, width=122)
    ang = math.radians(200)
    tx, ty = cx + r * math.cos(ang), cy + r * math.sin(ang)
    tri = [(tx - 150, ty - 10), (tx + 120, ty - 40), (tx - 20, ty + 200)]
    d.polygon(tri, fill=green, outline=OUTLINE, width=OW)
    d.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], fill=(255, 206, 72, 255), outline=OUTLINE, width=OW)
    v3.draw_gloss_dot(d, cx - 30, cy - 30, 16)
    return finish(v3.stickerize(img), "Admin_Code_Restore.png")


# ---------------------------------------------------------------- add row (plus)
def make_add():
    img, d = canvas()
    cx, cy, r = 512, 512, 360
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(62, 170, 66, 255), outline=OUTLINE, width=OW)
    d.ellipse([cx - r + 50, cy - r + 40, cx + r - 50, cy - 40], fill=(104, 196, 104, 255))
    t = 70
    d.rounded_rectangle([cx - 230, cy - t, cx + 230, cy + t], radius=40, fill=(255, 255, 255, 255), outline=OUTLINE, width=10)
    d.rounded_rectangle([cx - t, cy - 230, cx + t, cy + 230], radius=40, fill=(255, 255, 255, 255), outline=OUTLINE, width=10)
    d.rectangle([cx - t + 6, cy - t + 6, cx + t - 6, cy + t - 6], fill=(255, 255, 255, 255))
    return finish(v3.stickerize(img), "Admin_Code_Add.png")


if __name__ == "__main__":
    make_tab_codes()
    make_uses()
    make_calendar()
    make_gift()
    make_dice()
    make_trash()
    make_restore()
    make_add()
