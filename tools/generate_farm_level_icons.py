"""Farm Level icon set (2026-12-15) - procedural cartoon "sticker" icons.

Draws every icon at 2048 px (supersampled), with a thick dark-brown outline,
vertical gradient fills, glossy highlights and a soft drop shadow, then
downsizes to 512 px transparent PNGs in assets/ui/farm_level/.

Run:  python -I tools/generate_farm_level_icons.py
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 2048  # working size
OUT = 512
BROWN = (74, 42, 24, 255)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "assets", "ui", "farm_level")


# ------------------------------------------------------------------ helpers
def new_mask():
    return Image.new("L", (S, S), 0)


def dilate(mask, r):
    if r <= 0:
        return mask
    m = mask.filter(ImageFilter.GaussianBlur(r * 0.55))
    m = m.point(lambda v: 255 if v > 6 else 0)
    return m.filter(ImageFilter.GaussianBlur(2))


def smooth(mask):
    return mask.filter(ImageFilter.GaussianBlur(1.6))


def gradient(c1, c2, y0=0, y1=S, horizontal=False):
    g = Image.new("RGBA", (S, S))
    px = []
    for i in range(S):
        t = (i - y0) / max(1, (y1 - y0))
        t = min(1, max(0, t))
        px.append(tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3)) + (255,))
    col = Image.new("RGBA", (1, S)) if not horizontal else Image.new("RGBA", (S, 1))
    col.putdata(px)
    return col.resize((S, S))


def radial(c_in, c_out, cx, cy, r):
    small = 256
    g = Image.new("RGBA", (small, small))
    data = []
    for y in range(small):
        for x in range(small):
            X = x / small * S
            Y = y / small * S
            t = min(1.0, math.hypot(X - cx, Y - cy) / r)
            data.append(tuple(int(c_in[k] + (c_out[k] - c_in[k]) * t) for k in range(3)) + (255,))
    g.putdata(data)
    return g.resize((S, S), Image.BICUBIC)


def solid(c):
    return Image.new("RGBA", (S, S), tuple(c[:3]) + (255,))


def paste(canvas, fill, mask, alpha=255):
    m = smooth(mask)
    if alpha < 255:
        m = m.point(lambda v: v * alpha // 255)
    layer = fill.copy()
    layer.putalpha(ImageChops.multiply(fill.getchannel("A"), m))
    canvas.alpha_composite(layer)


def part(canvas, mask, fill, outline=34, ocolor=BROWN):
    """outlined filled shape"""
    if outline:
        paste(canvas, solid(ocolor), dilate(mask, outline))
    paste(canvas, fill, mask)


def gloss(canvas, mask, box, alpha=110):
    g = new_mask()
    ImageDraw.Draw(g).ellipse(box, fill=255)
    g = ImageChops.multiply(g, mask).filter(ImageFilter.GaussianBlur(10))
    paste(canvas, solid((255, 255, 255)), g, alpha)


def shade(canvas, mask, box, alpha=70, color=(0, 0, 0)):
    """darker band inside a shape (box = ellipse that is SUBTRACTED, i.e. lit area)"""
    lit = new_mask()
    ImageDraw.Draw(lit).ellipse(box, fill=255)
    m = ImageChops.subtract(mask, lit).filter(ImageFilter.GaussianBlur(24))
    m = ImageChops.multiply(m, mask)
    paste(canvas, solid(color), m, alpha)


def sparkle(canvas, cx, cy, r, color=(255, 255, 255), outline=0):
    m = new_mask()
    d = ImageDraw.Draw(m)
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.22
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=255)
    part(canvas, m, solid(color), outline)


def star_pts(cx, cy, r_out, r_in, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def rounded_star(cx, cy, r_out, r_in, round_r=60, n=5, rot=-90):
    m = new_mask()
    ImageDraw.Draw(m).polygon(star_pts(cx, cy, r_out - round_r * 0.6, r_in, n, rot), fill=255)
    return dilate(m, round_r)


def heart_mask(cx, cy, size):
    m = new_mask()
    pts = []
    for i in range(360):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 32, cy - y * size / 32))
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def drop_mask(cx, cy, size):
    m = new_mask()
    pts = []
    for i in range(360):
        t = math.radians(i)
        x = math.sin(t) * (1 - math.cos(t)) * 0.5 * 1.25
        y = math.cos(t)  # tip at the top, round belly at the bottom
        pts.append((cx + x * size, cy - y * size))
    # make round bottom: union with circle
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def ellipse_mask(box):
    m = new_mask()
    ImageDraw.Draw(m).ellipse(box, fill=255)
    return m


def poly_mask(pts):
    m = new_mask()
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def rrect_mask(box, r):
    m = new_mask()
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m


def union(*masks):
    out = masks[0]
    for m in masks[1:]:
        out = ImageChops.lighter(out, m)
    return out


def finish(canvas, name):
    a = canvas.getchannel("A")
    shadow_m = a.filter(ImageFilter.GaussianBlur(26))
    shadow = Image.new("RGBA", (S, S), (40, 20, 8, 0))
    shadow.putalpha(shadow_m.point(lambda v: v * 70 // 255))
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    base.alpha_composite(shadow, (0, 34))
    base.alpha_composite(canvas)
    img = base.resize((OUT, OUT), Image.LANCZOS)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name + ".png")
    img.save(path)
    print("wrote", os.path.normpath(path))


def blank():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


GOLD_T, GOLD_B = (255, 232, 110), (240, 150, 24)
PINK_T, PINK_B = (255, 200, 214), (244, 128, 164)


def pig_face(c, cx, cy, r, outline=26):
    """round pink pig face with ears, eyes, snout, blush"""
    ear_l = poly_mask([(cx - r * 0.92, cy - r * 0.35), (cx - r * 0.78, cy - r * 1.12), (cx - r * 0.2, cy - r * 0.82)])
    ear_r = poly_mask([(cx + r * 0.92, cy - r * 0.35), (cx + r * 0.78, cy - r * 1.12), (cx + r * 0.2, cy - r * 0.82)])
    ears = dilate(union(ear_l, ear_r), r * 0.08)
    part(c, ears, gradient(PINK_B, (226, 98, 136), int(cy - r * 1.1), int(cy)), outline)
    head = ellipse_mask((cx - r, cy - r * 0.9, cx + r, cy + r * 0.92))
    part(c, head, gradient(PINK_T, PINK_B, int(cy - r), int(cy + r)), outline)
    gloss(c, head, (cx - r * 0.75, cy - r * 0.85, cx + r * 0.2, cy - r * 0.2), 90)
    snout = ellipse_mask((cx - r * 0.48, cy + r * 0.02, cx + r * 0.48, cy + r * 0.62))
    part(c, snout, gradient((255, 170, 196), (236, 112, 150), int(cy), int(cy + r * 0.62)), outline * 0.75)
    for sx in (-1, 1):
        nost = ellipse_mask((cx + sx * r * 0.2 - r * 0.09, cy + r * 0.2, cx + sx * r * 0.2 + r * 0.09, cy + r * 0.45))
        paste(c, solid((120, 46, 64)), nost)
        eye = ellipse_mask((cx + sx * r * 0.42 - r * 0.1, cy - r * 0.38, cx + sx * r * 0.42 + r * 0.1, cy - r * 0.1))
        paste(c, solid((52, 28, 20)), eye)
        hl = ellipse_mask((cx + sx * r * 0.42 - r * 0.04, cy - r * 0.34, cx + sx * r * 0.42 + r * 0.03, cy - r * 0.25))
        paste(c, solid((255, 255, 255)), hl)
        blush = ellipse_mask((cx + sx * r * 0.7 - r * 0.15, cy - r * 0.02, cx + sx * r * 0.7 + r * 0.15, cy + r * 0.16))
        paste(c, solid((255, 110, 140)), blush.filter(ImageFilter.GaussianBlur(14)), 150)


# ------------------------------------------------------------------ icons
def icon_badge():
    c = blank()
    cx, cy = S / 2, S / 2 - 40
    # ribbon tails
    tl = poly_mask([(560, 1250), (820, 1300), (760, 1830), (650, 1700), (500, 1790)])
    tr = poly_mask([(1488, 1250), (1228, 1300), (1288, 1830), (1398, 1700), (1548, 1790)])
    part(c, union(tl, tr), gradient((240, 84, 84), (178, 36, 52), 1250, 1830), 34)
    # big star
    star = rounded_star(cx, cy, 900, 470, 80)
    part(c, star, gradient(GOLD_T, GOLD_B, 150, 1750), 46)
    inner = rounded_star(cx, cy, 760, 395, 60)
    part(c, inner, gradient((255, 214, 72), (250, 176, 40), 300, 1600), 0)
    shade(c, star, (cx - 900, cy - 1000, cx + 700, cy + 560), 60, (196, 96, 0))
    gloss(c, star, (cx - 640, cy - 860, cx + 120, cy - 200), 120)
    # barn roof hint behind face
    roof = poly_mask([(cx - 420, cy - 40), (cx, cy - 430), (cx + 420, cy - 40)])
    part(c, dilate(roof, 30), gradient((236, 90, 74), (186, 48, 44), int(cy - 430), int(cy)), 26)
    pig_face(c, cx, cy + 120, 330)
    sparkle(c, 1660, 360, 130)
    sparkle(c, 380, 520, 80)
    finish(c, "FarmLevel_Badge")


def icon_exp_orb():
    c = blank()
    cx, cy, r = S / 2, S / 2, 760
    orb = ellipse_mask((cx - r, cy - r, cx + r, cy + r))
    part(c, orb, radial((150, 255, 170), (24, 150, 120), cx - 200, cy - 260, r * 1.6), 46)
    shade(c, orb, (cx - r * 1.1, cy - r * 1.2, cx + r * 0.8, cy + r * 0.7), 70, (0, 70, 70))
    star = rounded_star(cx, cy + 20, 470, 230, 50)
    part(c, star, gradient(GOLD_T, GOLD_B, int(cy - 470), int(cy + 470)), 30)
    gloss(c, star, (cx - 300, cy - 420, cx + 60, cy - 60), 120)
    gloss(c, orb, (cx - r * 0.75, cy - r * 0.9, cx + r * 0.1, cy - r * 0.35), 140)
    sparkle(c, cx + 520, cy - 560, 150)
    sparkle(c, cx - 560, cy + 470, 90)
    finish(c, "FarmLevel_ExpOrb")


def icon_levelup_burst():
    c = blank()
    cx, cy = S / 2, S / 2 - 60
    rays = new_mask()
    d = ImageDraw.Draw(rays)
    n = 16
    for i in range(n):
        a0 = math.radians(i * 360 / n - 6)
        a1 = math.radians(i * 360 / n + 6)
        R = 980 if i % 2 == 0 else 820
        d.polygon([(cx, cy), (cx + math.cos(a0) * R, cy + math.sin(a0) * R), (cx + math.cos(a1) * R, cy + math.sin(a1) * R)], fill=255)
    paste(c, radial((255, 250, 200), (255, 196, 60), cx, cy, 980), rays.filter(ImageFilter.GaussianBlur(4)), 200)
    burst = poly_mask(star_pts(cx, cy, 720, 520, n=12))
    part(c, dilate(burst, 40), gradient((255, 238, 120), (248, 160, 30), 300, 1500), 44)
    gloss(c, dilate(burst, 40), (cx - 560, cy - 640, cx + 200, cy - 120), 110)
    up = poly_mask([(cx, cy - 430), (cx + 330, cy - 40), (cx + 140, cy - 40), (cx + 140, cy + 300),
                    (cx - 140, cy + 300), (cx - 140, cy - 40), (cx - 330, cy - 40)])
    part(c, dilate(up, 26), gradient((140, 240, 110), (40, 170, 70), int(cy - 430), int(cy + 300)), 34)
    gloss(c, up, (cx - 250, cy - 420, cx + 60, cy - 40), 120)
    # banner ribbon at bottom
    band = poly_mask([(240, 1360), (1808, 1360), (1740, 1640), (308, 1640)])
    fl = poly_mask([(70, 1420), (330, 1400), (360, 1700), (90, 1700), (190, 1560)])
    fr = poly_mask([(1978, 1420), (1718, 1400), (1688, 1700), (1958, 1700), (1858, 1560)])
    part(c, union(fl, fr), gradient((214, 54, 70), (150, 28, 44), 1400, 1700), 34)
    part(c, band, gradient((250, 96, 96), (204, 46, 60), 1360, 1640), 40)
    gloss(c, band, (300, 1300, 1750, 1470), 90)
    sparkle(c, 330, 330, 120)
    sparkle(c, 1720, 420, 150)
    sparkle(c, 1600, 1150, 80)
    finish(c, "FarmLevel_LevelUpBurst")


def icon_chest():
    c = blank()
    body = rrect_mask((330, 900, 1718, 1700), 90)
    lid = union(ellipse_mask((330, 520, 1718, 1200)), rrect_mask((330, 860, 1718, 1000), 20))
    lid = ImageChops.multiply(lid, rrect_mask((300, 400, 1750, 960), 0))
    # glow from inside
    glow = ellipse_mask((520, 520, 1528, 1080)).filter(ImageFilter.GaussianBlur(80))
    paste(c, solid((255, 236, 140)), glow, 220)
    part(c, body, gradient((198, 120, 64), (132, 72, 34), 900, 1700), 46)
    part(c, lid, gradient((214, 138, 76), (150, 84, 40), 520, 960), 46)
    for x in (560, 1488):
        band = rrect_mask((x - 80, 880, x + 80, 1700), 24)
        part(c, band, gradient(GOLD_T, GOLD_B, 880, 1700), 22)
        lb = ImageChops.multiply(rrect_mask((x - 80, 500, x + 80, 960), 24), lid)
        part(c, lb, gradient(GOLD_T, GOLD_B, 500, 960), 22)
    trim = rrect_mask((330, 900, 1718, 1010), 30)
    part(c, trim, gradient(GOLD_T, GOLD_B, 900, 1010), 26)
    lock = rrect_mask((904, 960, 1144, 1260), 50)
    part(c, lock, gradient(GOLD_T, GOLD_B, 960, 1260), 28)
    kh = union(ellipse_mask((990, 1040, 1058, 1108)), poly_mask([(1004, 1090), (1044, 1090), (1060, 1190), (988, 1190)]))
    paste(c, solid((96, 52, 20)), kh)
    gloss(c, body, (380, 1000, 1100, 1300), 70)
    gloss(c, lid, (420, 560, 1200, 800), 90)
    # coins peeking
    for (x, y, r) in ((760, 520, 130), (1060, 470, 150), (1320, 540, 120)):
        coin = ellipse_mask((x - r, y - r, x + r, y + r))
        part(c, coin, gradient(GOLD_T, GOLD_B, y - r, y + r), 24)
        gloss(c, coin, (x - r * 0.7, y - r * 0.8, x + r * 0.1, y - r * 0.1), 140)
    sparkle(c, 1640, 420, 140)
    sparkle(c, 420, 470, 90)
    finish(c, "FarmLevel_RewardChest")


def icon_feed():
    c = blank()
    # bowl
    food = union(ellipse_mask((420, 700, 1628, 1180)), ellipse_mask((560, 560, 1000, 980)), ellipse_mask((900, 520, 1480, 1000)))
    part(c, food, gradient((255, 214, 110), (226, 150, 50), 520, 1180), 34)
    for (x, y) in ((700, 760), (900, 650), (1150, 700), (1320, 820), (820, 900), (1050, 880), (1220, 610)):
        g = ellipse_mask((x - 46, y - 30, x + 46, y + 30))
        paste(c, solid((196, 116, 30)), g, 200)
    bowl = union(poly_mask([(300, 980), (1748, 980), (1500, 1620), (548, 1620)]), ellipse_mask((300, 900, 1748, 1080)))
    part(c, bowl, gradient((120, 190, 255), (40, 110, 210), 900, 1620), 44)
    rim = rrect_mask((270, 940, 1778, 1060), 60)
    part(c, rim, gradient((170, 220, 255), (90, 150, 230), 940, 1060), 30)
    gloss(c, bowl, (380, 1060, 1000, 1400), 90)
    pig = ellipse_mask((900, 1200, 1148, 1420))
    paste(c, solid((255, 180, 200)), pig)
    for sx in (-1, 1):
        paste(c, solid((150, 60, 80)), ellipse_mask((1024 + sx * 50 - 22, 1280, 1024 + sx * 50 + 22, 1340)))
    sparkle(c, 1650, 560, 120)
    finish(c, "FarmLevel_Src_Feed")


def icon_water():
    c = blank()
    d = drop_mask(S / 2, S / 2 + 120, 760)
    part(c, d, gradient((140, 220, 255), (30, 120, 220), 300, 1800), 46)
    shade(c, d, (500, 200, 1500, 1500), 60, (0, 40, 120))
    gloss(c, d, (700, 900, 1000, 1400), 150)
    gloss(c, d, (1180, 1400, 1360, 1560), 120)
    sparkle(c, 1560, 520, 130)
    finish(c, "FarmLevel_Src_Water")


def icon_bath():
    c = blank()
    bubbles = [(700, 620, 300), (1260, 520, 230), (1500, 900, 200), (520, 1050, 180), (1010, 960, 360)]
    for (x, y, r) in bubbles:
        b = ellipse_mask((x - r, y - r, x + r, y + r))
        part(c, b, radial((235, 250, 255), (150, 210, 255), x - r * 0.3, y - r * 0.3, r * 1.4), 30)
        gloss(c, b, (x - r * 0.7, y - r * 0.75, x - r * 0.05, y - r * 0.15), 200)
    tub = union(rrect_mask((260, 1150, 1788, 1360), 60), poly_mask([(330, 1300), (1718, 1300), (1560, 1700), (488, 1700)]))
    part(c, tub, gradient((255, 255, 255), (190, 214, 236), 1150, 1700), 44)
    foam = union(*[ellipse_mask((x - 130, 1060, x + 130, 1260)) for x in range(430, 1700, 170)])
    part(c, foam, gradient((255, 255, 255), (220, 236, 255), 1060, 1260), 28)
    for x in (560, 1488):
        leg = rrect_mask((x - 70, 1640, x + 70, 1800), 30)
        part(c, leg, gradient(GOLD_T, GOLD_B, 1640, 1800), 26)
    sparkle(c, 1700, 400, 120)
    finish(c, "FarmLevel_Src_Bath")


def icon_pet():
    c = blank()
    h = heart_mask(S / 2, S / 2 + 60, 1500)
    part(c, h, gradient((255, 150, 186), (228, 52, 110), 400, 1700), 46)
    shade(c, h, (300, 250, 1500, 1400), 50, (120, 0, 40))
    gloss(c, h, (480, 520, 900, 900), 150)
    # paw print in middle
    pad = ellipse_mask((870, 1000, 1180, 1260))
    paste(c, solid((255, 236, 242)), pad)
    for (x, y) in ((820, 880), (960, 800), (1110, 800), (1240, 880)):
        paste(c, solid((255, 236, 242)), ellipse_mask((x - 62, y - 72, x + 62, y + 72)))
    sparkle(c, 1650, 420, 130)
    sparkle(c, 400, 1500, 80)
    finish(c, "FarmLevel_Src_Pet")


def icon_adventure():
    c = blank()
    ang = math.radians(-45)

    def rot(pts):
        cx, cy = S / 2, S / 2
        out = []
        for (x, y) in pts:
            dx, dy = x - cx, y - cy
            out.append((cx + dx * math.cos(ang) - dy * math.sin(ang), cy + dx * math.sin(ang) + dy * math.cos(ang)))
        return out

    blade = poly_mask(rot([(944, 1240), (944, 380), (1024, 200), (1104, 380), (1104, 1240)]))
    part(c, blade, gradient((240, 248, 255), (150, 176, 206), 200, 1300, horizontal=True), 40)
    ridge = poly_mask(rot([(1012, 1220), (1012, 380), (1024, 300), (1036, 380), (1036, 1220)]))
    paste(c, solid((255, 255, 255)), ridge, 180)
    guard = dilate(poly_mask(rot([(724, 1230), (1324, 1230), (1324, 1330), (724, 1330)])), 30)
    part(c, guard, gradient(GOLD_T, GOLD_B, 1200, 1360), 36)
    grip = dilate(poly_mask(rot([(974, 1330), (1074, 1330), (1074, 1640), (974, 1640)])), 14)
    part(c, grip, gradient((170, 90, 50), (110, 56, 30), 1300, 1700), 32)
    pommel = dilate(poly_mask(rot([(964, 1650), (1084, 1650), (1084, 1770), (964, 1770)])), 40)
    part(c, pommel, gradient((255, 120, 140), (210, 40, 70), 1620, 1800), 32)
    gloss(c, blade, (700, 300, 1300, 900), 90)
    sparkle(c, 560, 520, 160)
    sparkle(c, 1600, 1500, 90)
    finish(c, "FarmLevel_Src_Adventure")


def icon_growth():
    c = blank()
    stem = dilate(poly_mask([(1000, 1500), (1048, 1500), (1060, 820), (990, 820)]), 20)
    part(c, stem, gradient((140, 220, 90), (60, 150, 50), 800, 1500), 34)
    leaf_l = union(ellipse_mask((380, 620, 1040, 1020)))
    leaf_r = ellipse_mask((1010, 420, 1700, 860))
    for lf in (leaf_l, leaf_r):
        part(c, lf, gradient((170, 240, 110), (60, 170, 60), 400, 1100), 38)
        gloss(c, lf, (0, 0, S, 760), 70)
    vein = new_mask()
    dv = ImageDraw.Draw(vein)
    dv.line([(470, 860), (1010, 820)], fill=255, width=30)
    dv.line([(1660, 590), (1060, 700)], fill=255, width=30)
    paste(c, solid((60, 140, 50)), vein, 180)
    pot = union(poly_mask([(560, 1400), (1488, 1400), (1380, 1840), (668, 1840)]))
    part(c, pot, gradient((236, 136, 84), (182, 84, 46), 1400, 1840), 44)
    rim = rrect_mask((500, 1330, 1548, 1500), 40)
    part(c, rim, gradient((248, 160, 104), (206, 104, 60), 1330, 1500), 34)
    gloss(c, pot, (600, 1500, 1000, 1760), 80)
    sparkle(c, 1650, 300, 130)
    sparkle(c, 420, 380, 90)
    finish(c, "FarmLevel_Src_Growth")


def icon_breed():
    c = blank()
    h1 = heart_mask(800, 900, 1050)
    part(c, h1, gradient((150, 210, 255), (60, 130, 230), 400, 1400), 42)
    gloss(c, h1, (430, 560, 760, 860), 140)
    h2 = heart_mask(1260, 1150, 1050)
    part(c, h2, gradient((255, 160, 196), (228, 60, 120), 650, 1650), 42)
    gloss(c, h2, (890, 810, 1220, 1110), 140)
    sparkle(c, 1650, 420, 140)
    sparkle(c, 380, 1550, 90)
    finish(c, "FarmLevel_Src_Breed")


def icon_order():
    c = blank()
    board = rrect_mask((440, 360, 1608, 1800), 90)
    part(c, board, gradient((206, 140, 82), (150, 92, 50), 360, 1800), 46)
    paper = rrect_mask((560, 520, 1488, 1700), 50)
    part(c, paper, gradient((255, 252, 240), (240, 228, 200), 520, 1700), 26)
    clip = rrect_mask((800, 280, 1248, 560), 60)
    part(c, clip, gradient(GOLD_T, GOLD_B, 280, 560), 32)
    lines = new_mask()
    dl = ImageDraw.Draw(lines)
    for i, y in enumerate((820, 1060, 1300, 1540)):
        dl.rounded_rectangle((900, y - 26, 1400, y + 26), 26, fill=255)
    paste(c, solid((170, 140, 110)), lines)
    for y in (820, 1060, 1300, 1540):
        box = rrect_mask((660, y - 80, 820, y + 80), 30)
        part(c, box, solid((255, 255, 255)), 16)
        tick = new_mask()
        ImageDraw.Draw(tick).line([(680, y), (735, y + 55), (830, y - 90)], fill=255, width=46)
        paste(c, solid((60, 176, 80)), tick)
    sparkle(c, 1660, 320, 130)
    finish(c, "FarmLevel_Src_Order")


def icon_factory():
    c = blank()
    cx, cy = S / 2, S / 2
    gear = poly_mask(star_pts(cx, cy, 820, 640, n=10, rot=-90))
    gear = dilate(gear, 50)
    part(c, gear, gradient((200, 210, 226), (120, 132, 156), 200, 1800), 46)
    shade(c, gear, (200, 100, 1600, 1500), 60)
    hole = ellipse_mask((cx - 420, cy - 420, cx + 420, cy + 420))
    part(c, hole, gradient((255, 214, 72), (240, 150, 24), cy - 420, cy + 420), 30)
    coin_pig = ellipse_mask((cx - 220, cy - 160, cx + 220, cy + 160))
    part(c, coin_pig, gradient((255, 200, 214), (236, 120, 156), cy - 160, cy + 160), 22)
    for sx in (-1, 1):
        paste(c, solid((130, 50, 70)), ellipse_mask((cx + sx * 80 - 40, cy - 60, cx + sx * 80 + 40, cy + 60)))
    gloss(c, gear, (cx - 700, cy - 760, cx, cy - 200), 90)
    sparkle(c, 1680, 360, 120)
    finish(c, "FarmLevel_Src_Factory")


def icon_login():
    c = blank()
    cal = rrect_mask((380, 440, 1668, 1720), 110)
    part(c, cal, gradient((255, 252, 240), (234, 222, 196), 440, 1720), 46)
    top = ImageChops.multiply(rrect_mask((380, 440, 1668, 1720), 110), rrect_mask((300, 400, 1750, 820), 0))
    part(c, top, gradient((250, 100, 100), (204, 46, 60), 440, 820), 0)
    for x in (700, 1348):
        ring = rrect_mask((x - 50, 300, x + 50, 600), 50)
        part(c, ring, gradient(GOLD_T, GOLD_B, 300, 600), 26)
    st = rounded_star(S / 2, 1240, 380, 190, 40)
    part(c, st, gradient(GOLD_T, GOLD_B, 860, 1620), 32)
    gloss(c, st, (800, 880, 1060, 1160), 140)
    sparkle(c, 1700, 300, 120)
    finish(c, "FarmLevel_Src_Login")


ALL = [icon_badge, icon_exp_orb, icon_levelup_burst, icon_chest, icon_feed, icon_water, icon_bath,
       icon_pet, icon_adventure, icon_growth, icon_breed, icon_order, icon_factory, icon_login]

if __name__ == "__main__":
    want = set(sys.argv[1:])
    for fn in ALL:
        if not want or fn.__name__ in want:
            fn()
