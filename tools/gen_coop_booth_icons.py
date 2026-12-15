"""Generate the Co-op Breeding Booth icon set (Cozy Valley sticker style).

Owner rule 2026-12-15: no emoji in the game; every icon is a generated image.
Style follows HappyPigFarm_UI_Assets/icons: cream outer border, thick dark-brown
outline, flat two-tone fills (rim shade bottom-right), soft white highlight.

Run:  python tools/gen_coop_booth_icons.py
Out:  assets/ui/coop_booth/*.png (256x256 RGBA) + contact_sheet.png
"""
from __future__ import annotations

import math
import os
from typing import Callable

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

S = 1024  # working canvas
OUT = 256
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "assets", "ui", "coop_booth"))

BROWN = (72, 38, 16, 255)
CREAM = (255, 246, 224, 255)
WHITE = (255, 255, 255, 255)


def rgba(r, g, b, a=255):
    return (r, g, b, a)


def new_mask():
    return Image.new("L", (S, S), 0)


def dilate(mask: Image.Image, px: int) -> Image.Image:
    out = mask
    while px > 0:
        k = min(px, 6)
        out = out.filter(ImageFilter.MaxFilter(2 * k + 1))
        px -= k
    return out


def shift(mask: Image.Image, dx: int, dy: int) -> Image.Image:
    return ImageChops.offset(mask, dx, dy)


def thick_line(d: ImageDraw.ImageDraw, pts, w: int):
    d.line(pts, fill=255, width=w, joint="curve")
    r = w // 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)


class Part:
    def __init__(self, draw: Callable[[ImageDraw.ImageDraw], None], fill, shade=None, highlight=None, inner=10):
        self.draw = draw
        self.fill = fill
        self.shade = shade
        self.highlight = highlight  # (x0,y0,x1,y1) ellipse in canvas coords
        self.inner = inner  # inner outline thickness

    def mask(self) -> Image.Image:
        m = new_mask()
        self.draw(ImageDraw.Draw(m))
        return m


def render(parts: list[Part], name: str, extra: Callable[[Image.Image], None] | None = None):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    masks = [p.mask() for p in parts]
    sil = new_mask()
    for m in masks:
        sil = ImageChops.lighter(sil, m)
    # soft drop shadow + cream sticker border + brown outline
    border = dilate(sil, 40)
    shadow = shift(border, 0, 14).filter(ImageFilter.GaussianBlur(10))
    img.paste(Image.new("RGBA", (S, S), (72, 38, 16, 70)), (0, 0), shadow)
    img.paste(Image.new("RGBA", (S, S), CREAM), (0, 0), border)
    img.paste(Image.new("RGBA", (S, S), BROWN), (0, 0), dilate(sil, 22))
    for p, m in zip(parts, masks):
        if p.inner:
            img.paste(Image.new("RGBA", (S, S), BROWN), (0, 0), dilate(m, p.inner))
        img.paste(Image.new("RGBA", (S, S), p.fill), (0, 0), m)
        if p.shade:
            rim = ImageChops.subtract(m, shift(m, -34, -34))
            img.paste(Image.new("RGBA", (S, S), p.shade), (0, 0), rim)
        if p.highlight:
            hm = new_mask()
            ImageDraw.Draw(hm).ellipse(p.highlight, fill=235)
            hm = ImageChops.multiply(hm, m)
            img.paste(Image.new("RGBA", (S, S), WHITE), (0, 0), hm)
    if extra:
        extra(img)
    out = img.resize((OUT, OUT), Image.LANCZOS)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"{name}.png")
    out.save(path)
    return path


def font(size: int):
    for f in ("arialbd.ttf", "seguibl.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def stroke_text(img: Image.Image, xy, text: str, size: int, fill=WHITE):
    d = ImageDraw.Draw(img)
    d.text(xy, text, font=font(size), fill=fill, anchor="mm", stroke_width=max(8, size // 9), stroke_fill=BROWN)


# ---------------------------------------------------------------- shapes
def star_pts(cx, cy, ro, ri, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def heart_pts(cx, cy, s):
    pts = []
    for i in range(200):
        t = i / 200 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s, cy - y * s))
    return pts


def icon_pig():
    pink, pink2 = rgba(255, 170, 190), rgba(236, 128, 156)
    parts = [
        Part(lambda d: d.polygon([(250, 330), (300, 140), (430, 260)], fill=255), pink, pink2),
        Part(lambda d: d.polygon([(774, 330), (724, 140), (594, 260)], fill=255), pink, pink2),
        Part(lambda d: d.ellipse((170, 220, 854, 860), fill=255), pink, pink2, (280, 300, 470, 420)),
        Part(lambda d: d.ellipse((370, 540, 654, 760), fill=255), rgba(255, 140, 166), rgba(226, 106, 136)),
        Part(lambda d: d.ellipse((430, 610, 490, 700), fill=255), BROWN, inner=0),
        Part(lambda d: d.ellipse((534, 610, 594, 700), fill=255), BROWN, inner=0),
        Part(lambda d: d.ellipse((330, 420, 410, 510), fill=255), BROWN, inner=0),
        Part(lambda d: d.ellipse((614, 420, 694, 510), fill=255), BROWN, inner=0),
    ]
    return render(parts, "icon_pig")


def icon_booth():
    red, red2 = rgba(232, 84, 84), rgba(196, 56, 60)
    wood, wood2 = rgba(196, 128, 70), rgba(160, 96, 48)

    def awning_stripe(i):
        x0 = 150 + i * 145
        return lambda d: d.polygon([(x0 + 40, 170), (x0 + 145 + 40, 170), (x0 + 145, 420), (x0, 420)], fill=255)

    parts = [
        Part(lambda d: d.rectangle((215, 400, 290, 860), fill=255), wood, wood2),
        Part(lambda d: d.rectangle((734, 400, 809, 860), fill=255), wood, wood2),
        Part(lambda d: d.rounded_rectangle((170, 620, 854, 800), 30, fill=255), wood, wood2, (220, 640, 420, 690)),
    ]
    for i in range(5):
        col = (red, red2) if i % 2 == 0 else (CREAM, rgba(236, 214, 176))
        parts.append(Part(awning_stripe(i), col[0], col[1], inner=8))
    for i in range(5):
        x0 = 150 + i * 145
        col = red if i % 2 == 0 else CREAM
        parts.append(Part(lambda d, x0=x0: d.pieslice((x0, 360, x0 + 145, 500), 0, 180, fill=255), col, inner=8))
    parts.append(Part(lambda d: d.polygon(heart_pts(512, 560, 11), fill=255), rgba(255, 110, 150), rgba(222, 70, 116), (430, 470, 500, 520)))
    return render(parts, "icon_booth")


def icon_gene():
    teal, teal2 = rgba(80, 196, 214), rgba(44, 150, 176)
    pink, pink2 = rgba(255, 140, 180), rgba(224, 96, 142)

    def strand(phase):
        def f(d):
            pts = []
            for i in range(61):
                y = 150 + i * 12.2
                x = 512 + 230 * math.sin(i / 60 * 2.2 * math.pi + phase)
                pts.append((x, y))
            thick_line(d, pts, 92)
        return f

    def rungs(d):
        for i in range(2, 60, 6):
            y = 150 + i * 12.2
            a = i / 60 * 2.2 * math.pi
            x1 = 512 + 230 * math.sin(a)
            x2 = 512 + 230 * math.sin(a + math.pi)
            if abs(x1 - x2) > 120:
                d.line([(x1, y), (x2, y)], fill=255, width=40)

    parts = [
        Part(rungs, rgba(255, 220, 120), rgba(230, 180, 70), inner=8),
        Part(strand(0), teal, teal2),
        Part(strand(math.pi), pink, pink2),
    ]
    return render(parts, "icon_gene")


def icon_coin():
    gold, gold2 = rgba(255, 204, 64), rgba(230, 150, 30)
    parts = [
        Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), gold, gold2, (250, 230, 420, 340)),
        Part(lambda d: d.ellipse((260, 260, 764, 764), fill=255), rgba(255, 218, 96), rgba(240, 176, 52), inner=12),
        Part(lambda d: d.polygon(star_pts(512, 525, 190, 82), fill=255), rgba(255, 238, 150), rgba(240, 190, 70), inner=10),
    ]
    return render(parts, "icon_coin")


def icon_stamina():
    y1, y2 = rgba(255, 214, 60), rgba(244, 164, 36)
    parts = [Part(lambda d: d.polygon([(600, 120), (260, 580), (480, 580), (400, 910), (770, 410), (545, 410), (640, 120)], fill=255), y1, y2, (430, 240, 520, 330))]
    return render(parts, "icon_stamina")


def icon_rest():
    wood, wood2 = rgba(196, 128, 70), rgba(160, 96, 48)
    glass = rgba(214, 240, 255)
    sand, sand2 = rgba(255, 210, 110), rgba(232, 168, 64)
    parts = [
        Part(lambda d: d.polygon([(300, 230), (724, 230), (540, 512), (724, 794), (300, 794), (484, 512)], fill=255), glass, rgba(170, 210, 236), (330, 250, 420, 330)),
        Part(lambda d: d.polygon([(380, 360), (644, 360), (512, 500)], fill=255), sand, sand2, inner=6),
        Part(lambda d: d.polygon([(512, 600), (680, 770), (344, 770)], fill=255), sand, sand2, inner=6),
        Part(lambda d: d.rounded_rectangle((230, 140, 794, 240), 30, fill=255), wood, wood2),
        Part(lambda d: d.rounded_rectangle((230, 784, 794, 884), 30, fill=255), wood, wood2),
    ]
    return render(parts, "icon_rest")


def icon_bell():
    gold, gold2 = rgba(255, 204, 64), rgba(230, 150, 30)

    def body(d):
        d.pieslice((250, 180, 774, 720), 180, 360, fill=255)
        d.polygon([(250, 450), (774, 450), (840, 740), (184, 740)], fill=255)

    parts = [
        Part(lambda d: d.ellipse((440, 700, 584, 860), fill=255), rgba(196, 128, 70), rgba(160, 96, 48)),
        Part(body, gold, gold2, (320, 260, 440, 400)),
        Part(lambda d: d.rounded_rectangle((170, 690, 854, 780), 40, fill=255), rgba(255, 220, 110), rgba(236, 170, 50)),
        Part(lambda d: d.ellipse((462, 110, 562, 210), fill=255), gold, gold2),
    ]
    return render(parts, "icon_bell")


def icon_celebrate():
    cone, cone2 = rgba(122, 108, 230), rgba(88, 74, 196)
    parts = [
        Part(lambda d: d.polygon([(170, 880), (330, 400), (650, 720)], fill=255), cone, cone2),
        Part(lambda d: d.line([(240, 680), (470, 560)], fill=255, width=40), rgba(255, 214, 60), inner=6),
        Part(lambda d: d.ellipse((560, 150, 680, 270), fill=255), rgba(255, 110, 150), inner=8),
        Part(lambda d: d.polygon(star_pts(760, 400, 100, 44), fill=255), rgba(255, 214, 60), rgba(240, 170, 40), inner=8),
        Part(lambda d: d.rounded_rectangle((420, 230, 480, 360), 20, fill=255), rgba(80, 196, 214), inner=8),
        Part(lambda d: d.ellipse((700, 640, 790, 730), fill=255), rgba(120, 210, 100), inner=8),
        Part(lambda d: d.rounded_rectangle((800, 180, 860, 300), 20, fill=255), rgba(255, 150, 60), inner=8),
    ]
    return render(parts, "icon_celebrate")


def icon_heart():
    parts = [Part(lambda d: d.polygon(heart_pts(512, 490, 22), fill=255), rgba(255, 110, 150), rgba(222, 70, 116), (300, 270, 440, 380))]
    return render(parts, "icon_heart")


def icon_star():
    parts = [Part(lambda d: d.polygon(star_pts(512, 540, 390, 170), fill=255), rgba(255, 214, 60), rgba(240, 160, 36), (420, 260, 500, 360))]
    return render(parts, "icon_star")


def icon_lock():
    gold, gold2 = rgba(255, 204, 64), rgba(230, 150, 30)

    def shackle(d):
        d.arc((300, 130, 724, 560), 180, 360, fill=255, width=90)
        d.rectangle((300, 345, 390, 480), fill=255)
        d.rectangle((634, 345, 724, 480), fill=255)

    parts = [
        Part(shackle, rgba(190, 196, 208), rgba(150, 156, 170)),
        Part(lambda d: d.rounded_rectangle((210, 430, 814, 880), 70, fill=255), gold, gold2, (260, 460, 420, 540)),
        Part(lambda d: (d.ellipse((462, 560, 562, 660), fill=255), d.polygon([(480, 630), (544, 630), (560, 770), (464, 770)], fill=255)), BROWN, inner=0),
    ]
    return render(parts, "icon_lock")


def icon_warning():
    parts = [Part(lambda d: d.polygon([(512, 140), (880, 840), (144, 840)], fill=255), rgba(255, 176, 52), rgba(232, 128, 28), (420, 300, 520, 400))]

    def mark(img):
        stroke_text(img, (512, 600), "!", 420)

    return render(parts, "icon_warning", mark)


def icon_potion(level: int, liquid, liquid2):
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
        Part(lambda d: d.ellipse((700, 640, 940, 880), fill=255), rgba(255, 204, 64), rgba(230, 150, 30)),
    ]

    def num(img):
        stroke_text(img, (820, 765), str(level), 190)

    return render(parts, f"icon_potion_lv{level}", num)


def icon_gender(male: bool):
    col, col2 = (rgba(96, 168, 240), rgba(60, 126, 210)) if male else (rgba(255, 130, 176), rgba(228, 90, 140))

    def sym(d):
        d.ellipse((190, 330, 630, 770), outline=255, width=110)
        if male:
            d.line([(560, 430), (800, 190)], fill=255, width=110)
            d.polygon([(600, 150), (860, 150), (860, 410)], fill=255)
        else:
            d.line([(410, 760), (410, 960)], fill=255, width=110)
            d.line([(300, 870), (520, 870)], fill=255, width=110)

    if not male:
        def sym(d):  # noqa: F811 - female symbol centred higher
            d.ellipse((290, 90, 734, 534), outline=255, width=110)
            d.line([(512, 520), (512, 930)], fill=255, width=110)
            d.line([(370, 760), (654, 760)], fill=255, width=110)

    return render([Part(sym, col, col2)], "icon_male" if male else "icon_female")


def icon_check():
    parts = [
        Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), rgba(104, 196, 84), rgba(70, 156, 56), (260, 240, 420, 340)),
        Part(lambda d: thick_line(d, [(330, 520), (460, 650), (700, 380)], 110), WHITE, inner=10),
    ]
    return render(parts, "icon_check")


def icon_refresh():
    def arrows(d):
        d.arc((260, 260, 764, 764), 200, 340, fill=255, width=100)
        d.arc((260, 260, 764, 764), 20, 160, fill=255, width=100)
        d.polygon([(700, 270), (800, 470), (600, 450)], fill=255)
        d.polygon([(324, 754), (224, 554), (424, 574)], fill=255)

    parts = [
        Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), rgba(104, 196, 84), rgba(70, 156, 56), (260, 240, 420, 340)),
        Part(arrows, WHITE, inner=10),
    ]
    return render(parts, "icon_refresh")


def icon_stop():
    def octa(d):
        pts = [(512 + 360 * math.cos(math.radians(22.5 + i * 45)), 512 + 360 * math.sin(math.radians(22.5 + i * 45))) for i in range(8)]
        d.polygon(pts, fill=255)

    parts = [
        Part(octa, rgba(232, 72, 80), rgba(196, 44, 54), (290, 260, 430, 350)),
        Part(lambda d: d.rounded_rectangle((300, 462, 724, 562), 40, fill=255), WHITE, inner=10),
    ]
    return render(parts, "icon_stop")


def main():
    paths = [
        icon_booth(), icon_pig(), icon_gene(), icon_coin(), icon_stamina(), icon_rest(), icon_bell(),
        icon_celebrate(), icon_heart(), icon_star(), icon_lock(), icon_warning(),
        icon_potion(1, rgba(120, 210, 100), rgba(80, 170, 66)),
        icon_potion(2, rgba(90, 170, 240), rgba(56, 128, 210)),
        icon_potion(3, rgba(176, 110, 236), rgba(132, 74, 200)),
        icon_gender(True), icon_gender(False), icon_check(), icon_refresh(), icon_stop(),
    ]
    cols = 5
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGBA", (cols * 280, rows * 300), (246, 230, 198, 255))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        im = Image.open(p)
        x, y = (i % cols) * 280 + 12, (i // cols) * 300 + 8
        sheet.alpha_composite(im, (x, y))
        d.text((x + 128, y + 272), os.path.basename(p)[:-4], fill=(72, 38, 16), anchor="mm", font=font(20))
    sheet.save(os.path.join(OUT_DIR, "contact_sheet.png"))
    print("\n".join(paths))


if __name__ == "__main__":
    main()
