"""Generate the Backpack item-detail effect icons (Cozy Valley sticker style).

[BagItemDetails 2026-12-17] Owner rule: no emoji in the game; every icon is a
generated image. Reuses the sticker renderer from gen_coop_booth_icons.py
(cream border, thick brown outline, two-tone fill, soft highlight).

Run:  python tools/gen_bag_item_detail_icons.py
Out:  assets/ui/bag_item_details/*.png (256x256 RGBA) + contact_sheet.png
"""
from __future__ import annotations

import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_coop_booth_icons as cb  # noqa: E402
from gen_coop_booth_icons import BROWN, CREAM, WHITE, Part, heart_pts, rgba, star_pts, stroke_text, thick_line  # noqa: E402

cb.OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "assets", "ui", "bag_item_details"))
render = cb.render

GREEN, GREEN2 = rgba(104, 204, 84), rgba(64, 156, 54)
RED, RED2 = rgba(236, 76, 84), rgba(196, 44, 54)
GOLD, GOLD2 = rgba(255, 204, 64), rgba(230, 150, 30)
STEEL, STEEL2 = rgba(170, 178, 196), rgba(124, 132, 154)


def arrow_up(cx, top, w, h):
    """Polygon for a chunky up arrow; (cx, top) is the tip."""
    hw = w / 2
    sw = w * 0.22
    hh = h * 0.48
    return [(cx, top), (cx + hw, top + hh), (cx + sw, top + hh), (cx + sw, top + h),
            (cx - sw, top + h), (cx - sw, top + hh), (cx - hw, top + hh)]


def arrow_down(cx, bottom, w, h):
    """Polygon for a chunky down arrow; (cx, bottom) is the tip."""
    return [
        (cx, bottom), (cx + w / 2, bottom - h * 0.48), (cx + w * 0.22, bottom - h * 0.48), (cx + w * 0.22, bottom - h),
        (cx - w * 0.22, bottom - h), (cx - w * 0.22, bottom - h * 0.48), (cx - w / 2, bottom - h * 0.48)]


def kg_weight_parts():
    def handle(d):
        d.arc((360, 150, 600, 390), 180, 360, fill=255, width=70)
        d.rectangle((360, 260, 430, 340), fill=255)
        d.rectangle((530, 260, 600, 340), fill=255)

    return [
        Part(handle, STEEL, STEEL2),
        Part(lambda d: d.polygon([(290, 320), (670, 320), (790, 860), (170, 860)], fill=255), rgba(120, 128, 148), rgba(84, 90, 110), (250, 360, 380, 440)),
    ]


def kg_text(img):
    stroke_text(img, (480, 640), "kg", 260)


def icon_weight_up():
    parts = kg_weight_parts() + [Part(lambda d: d.polygon(arrow_up(800, 150, 300, 420), fill=255), GREEN, GREEN2)]
    return render(parts, "icon_weight_up", kg_text)


def icon_weight_down():
    parts = kg_weight_parts() + [Part(lambda d: d.polygon(arrow_down(800, 600, 300, 420), fill=255), RED, RED2)]
    return render(parts, "icon_weight_down", kg_text)


def icon_happy():
    def face(img):
        d = ImageDraw.Draw(img)
        d.ellipse((370, 380, 440, 460), fill=BROWN)
        d.ellipse((584, 380, 654, 460), fill=BROWN)
        d.arc((400, 420, 624, 600), 20, 160, fill=BROWN, width=34)

    parts = [
        Part(lambda d: d.polygon(heart_pts(512, 500, 23), fill=255), rgba(255, 120, 160), rgba(226, 76, 122), (290, 260, 430, 370)),
        Part(lambda d: d.polygon(star_pts(830, 200, 120, 50), fill=255), rgba(255, 220, 80), rgba(240, 170, 40), inner=8),
    ]
    return render(parts, "icon_happy", face)


def icon_exp():
    parts = [Part(lambda d: d.polygon(star_pts(512, 540, 400, 190), fill=255), rgba(96, 200, 240), rgba(56, 150, 210), (400, 250, 490, 350))]
    return render(parts, "icon_exp", lambda img: stroke_text(img, (512, 575), "XP", 230))


def clock_parts(rim, rim2, face=CREAM):
    def hands(d):
        thick_line(d, [(470, 540), (470, 360)], 56)
        thick_line(d, [(470, 540), (610, 600)], 56)

    return [
        Part(lambda d: d.ellipse((120, 160, 820, 860), fill=255), rim, rim2, (220, 230, 380, 330)),
        Part(lambda d: d.ellipse((210, 250, 730, 770), fill=255), face, rgba(236, 214, 176), inner=10),
        Part(hands, BROWN, inner=0),
    ]


def icon_grow_time():
    def ff(d):
        d.polygon([(640, 620), (800, 740), (640, 860)], fill=255)
        d.polygon([(780, 620), (940, 740), (780, 860)], fill=255)

    parts = clock_parts(GREEN, GREEN2) + [Part(ff, rgba(255, 214, 60), rgba(240, 160, 36), inner=10)]
    return render(parts, "icon_grow_time")


def icon_grow_instant():
    parts = [
        Part(lambda d: d.ellipse((140, 140, 884, 884), fill=255), GOLD, GOLD2, (240, 220, 400, 320)),
        Part(lambda d: d.polygon([(590, 200), (330, 560), (490, 560), (420, 830), (710, 450), (545, 450), (620, 200)], fill=255), WHITE, rgba(230, 230, 236), inner=10),
    ]
    return render(parts, "icon_grow_instant")


def icon_labor_time():
    parts = clock_parts(rgba(255, 136, 180), rgba(226, 92, 142)) + [
        Part(lambda d: d.polygon(heart_pts(790, 760, 8.5), fill=255), RED, RED2, inner=10),
    ]
    return render(parts, "icon_labor_time")


def icon_recovery_time():
    def plus(d):
        d.rounded_rectangle((740, 600, 820, 900), 24, fill=255)
        d.rounded_rectangle((630, 710, 930, 790), 24, fill=255)

    parts = clock_parts(rgba(64, 200, 190), rgba(36, 156, 150)) + [Part(plus, GREEN, GREEN2, inner=10)]
    return render(parts, "icon_recovery_time")


def icon_recovery_instant():
    def arrows(d):
        d.arc((200, 200, 824, 824), 210, 330, fill=255, width=90)
        d.arc((200, 200, 824, 824), 30, 150, fill=255, width=90)
        d.polygon([(720, 230), (830, 440), (610, 430)], fill=255)
        d.polygon([(304, 794), (194, 584), (414, 594)], fill=255)

    parts = [
        Part(lambda d: d.ellipse((120, 120, 904, 904), fill=255), rgba(64, 200, 190), rgba(36, 156, 150), (230, 200, 390, 300)),
        Part(arrows, WHITE, inner=10),
        Part(lambda d: d.polygon([(560, 330), (420, 540), (510, 540), (460, 700), (620, 480), (530, 480), (580, 330)], fill=255), rgba(255, 214, 60), rgba(240, 160, 36), inner=8),
    ]
    return render(parts, "icon_recovery_instant")


def icon_cure():
    def cross(d):
        d.rounded_rectangle((420, 220, 604, 804), 40, fill=255)
        d.rounded_rectangle((220, 420, 804, 604), 40, fill=255)

    parts = [
        Part(lambda d: d.ellipse((130, 130, 894, 894), fill=255), WHITE, rgba(226, 226, 236), (230, 210, 390, 310)),
        Part(cross, RED, RED2, (440, 240, 520, 330)),
    ]
    return render(parts, "icon_cure")


def icon_health():
    def plus(d):
        d.rounded_rectangle((462, 330, 562, 630), 26, fill=255)
        d.rounded_rectangle((362, 430, 662, 530), 26, fill=255)

    parts = [
        Part(lambda d: d.polygon(heart_pts(512, 480, 23), fill=255), GREEN, GREEN2, (290, 250, 430, 360)),
        Part(plus, WHITE, inner=10),
    ]
    return render(parts, "icon_health")


def icon_gene():
    a, a2 = rgba(150, 110, 240), rgba(110, 74, 204)
    b, b2 = rgba(110, 220, 140), rgba(70, 176, 100)

    def strand(phase):
        def f(d):
            pts = []
            for i in range(61):
                y = 140 + i * 12.4
                x = 512 + 220 * math.sin(i / 60 * 2.0 * math.pi + phase)
                pts.append((x, y))
            thick_line(d, pts, 96)
        return f

    def rungs(d):
        for i in range(3, 60, 7):
            y = 140 + i * 12.4
            ang = i / 60 * 2.0 * math.pi
            x1 = 512 + 220 * math.sin(ang)
            x2 = 512 + 220 * math.sin(ang + math.pi)
            if abs(x1 - x2) > 130:
                d.line([(x1, y), (x2, y)], fill=255, width=44)

    parts = [Part(rungs, rgba(255, 236, 150), rgba(236, 196, 90), inner=8), Part(strand(0), a, a2), Part(strand(math.pi), b, b2)]
    return render(parts, "icon_gene_score")


def icon_luck():
    g, g2 = rgba(96, 200, 96), rgba(56, 152, 60)

    # stem + 4 heart leaves rotated around the centre
    parts = [Part(lambda d: thick_line(d, [(512, 540), (590, 720), (680, 880)], 60), rgba(80, 160, 70), inner=10)]
    for ang in (0, 90, 180, 270):
        def make(ang=ang):
            def f(d):
                pts = heart_pts(0, 0, 9.0)
                r = math.radians(ang)
                out = []
                for x, y in pts:
                    # heart tip points down (towards +y); move so the tip sits at the centre
                    yy = y - 150
                    out.append((512 + x * math.cos(r) - yy * math.sin(r), 470 + x * math.sin(r) + yy * math.cos(r)))
                d.polygon(out, fill=255)
            return f
        parts.append(Part(make(), g, g2))
    return render(parts, "icon_luck")


def icon_reroll():
    def pips(img):
        d = ImageDraw.Draw(img)
        for x, y in ((390, 390), (512, 512), (634, 634), (634, 390), (390, 634)):
            d.ellipse((x - 46, y - 46, x + 46, y + 46), fill=BROWN)

    parts = [Part(lambda d: d.rounded_rectangle((210, 210, 814, 814), 110, fill=255), WHITE, rgba(214, 214, 228), (260, 250, 420, 330))]
    return render(parts, "icon_reroll", pips)


def icon_coin_cost():
    parts = [
        Part(lambda d: d.ellipse((150, 150, 874, 874), fill=255), GOLD, GOLD2, (250, 230, 420, 340)),
        Part(lambda d: d.ellipse((260, 260, 764, 764), fill=255), rgba(255, 218, 96), rgba(240, 176, 52), inner=12),
    ]
    return render(parts, "icon_coin_cost", lambda img: stroke_text(img, (512, 530), "$", 420))


def icon_price_down():
    def tag(d):
        d.polygon([(160, 420), (420, 160), (860, 160), (860, 680), (600, 680)], fill=255)

    def hole(img):
        ImageDraw.Draw(img).ellipse((700, 240, 790, 330), fill=BROWN)
        stroke_text(img, (620, 470), "%", 260)

    parts = [
        Part(tag, rgba(255, 196, 92), rgba(236, 150, 50), (480, 190, 620, 260)),
        Part(lambda d: d.polygon(arrow_down(300, 900, 300, 420), fill=255), RED, RED2),
    ]
    return render(parts, "icon_price_down", hole)


def icon_once():
    pink, pink2 = rgba(255, 170, 190), rgba(236, 128, 156)
    parts = [
        Part(lambda d: d.polygon([(220, 330), (270, 150), (390, 260)], fill=255), pink, pink2),
        Part(lambda d: d.polygon([(700, 330), (650, 150), (530, 260)], fill=255), pink, pink2),
        Part(lambda d: d.ellipse((150, 220, 770, 800), fill=255), pink, pink2, (250, 290, 420, 390)),
        Part(lambda d: d.ellipse((330, 500, 590, 700), fill=255), rgba(255, 140, 166), rgba(226, 106, 136)),
        Part(lambda d: d.ellipse((620, 600, 920, 900), fill=255), rgba(96, 168, 240), rgba(60, 126, 210)),
    ]

    def face(img):
        d = ImageDraw.Draw(img)
        for x in (290, 570):
            d.ellipse((x, 400, x + 64, 480), fill=BROWN)
        d.ellipse((390, 560, 440, 640), fill=BROWN)
        d.ellipse((480, 560, 530, 640), fill=BROWN)
        stroke_text(img, (770, 760), "1", 220)

    return render(parts, "icon_once", face)


def icon_craft():
    def pot(d):
        d.chord((170, 300, 854, 900), 0, 180, fill=255)
        d.rectangle((170, 560, 854, 600), fill=255)

    def bubbles(d):
        d.ellipse((330, 330, 450, 450), fill=255)
        d.ellipse((480, 230, 620, 370), fill=255)
        d.ellipse((620, 360, 720, 460), fill=255)

    parts = [
        Part(bubbles, rgba(150, 230, 120), rgba(100, 190, 80), inner=8),
        Part(pot, rgba(120, 110, 140), rgba(84, 76, 104), (260, 620, 420, 700)),
        Part(lambda d: d.rounded_rectangle((130, 500, 894, 600), 40, fill=255), rgba(156, 146, 178), rgba(120, 110, 140)),
    ]
    return render(parts, "icon_craft")


def icon_info():
    parts = [Part(lambda d: d.ellipse((140, 140, 884, 884), fill=255), rgba(96, 168, 240), rgba(60, 126, 210), (240, 220, 400, 320))]

    def mark(img):
        d = ImageDraw.Draw(img)
        d.ellipse((460, 260, 564, 364), fill=WHITE, outline=BROWN, width=12)
        d.rounded_rectangle((458, 420, 566, 760), 40, fill=WHITE, outline=BROWN, width=12)

    return render(parts, "icon_info", mark)


def main():
    paths = [
        icon_weight_up(), icon_happy(), icon_exp(), icon_grow_time(), icon_grow_instant(),
        icon_labor_time(), icon_recovery_time(), icon_recovery_instant(), icon_once(), icon_cure(),
        icon_health(), icon_gene(), icon_luck(), icon_reroll(), icon_coin_cost(),
        icon_weight_down(), icon_price_down(), icon_craft(), icon_info(),
    ]
    cols = 5
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGBA", (cols * 280, rows * 300), (246, 230, 198, 255))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        im = Image.open(p)
        x, y = (i % cols) * 280 + 12, (i // cols) * 300 + 8
        sheet.alpha_composite(im, (x, y))
        d.text((x + 128, y + 272), os.path.basename(p)[:-4], fill=(72, 38, 16), anchor="mm", font=cb.font(20))
    sheet.save(os.path.join(cb.OUT_DIR, "contact_sheet.png"))
    print("\n".join(paths))


if __name__ == "__main__":
    main()
