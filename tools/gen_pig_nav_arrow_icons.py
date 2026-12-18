"""PigInfo prev/next arrow buttons (Cozy Valley sticker style) - [PigInfoNavArrows 2026-12-19].

Owner rule: no emoji / text glyphs as in-game icons; every icon is a generated image.
Round glossy orange button with a darker lower band, a chunky cream arrow and a
small pig-snout accent, rendered with the sticker renderer of gen_coop_booth_icons.

Run:  python -I tools/gen_pig_nav_arrow_icons.py
Out:  assets/ui/pig_nav_arrows/*.png (256x256 RGBA) + contact_sheet.png
"""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_coop_booth_icons as base  # noqa: E402
from gen_coop_booth_icons import Part, render, rgba, thick_line  # noqa: E402

base.OUT_DIR = os.path.normpath(os.path.join(base.HERE, "..", "assets", "ui", "pig_nav_arrows"))

ORANGE, ORANGE_DK = rgba(250, 158, 58), rgba(214, 108, 26)
BAND = rgba(226, 120, 30)
ARROW, ARROW_DK = rgba(255, 250, 236), rgba(246, 222, 184)
SNOUT, SNOUT_DK = rgba(255, 178, 196), rgba(236, 130, 160)


def arrow_points(direction: int):
    # rounded chunky arrow: triangle head + short stem, pointing right for +1
    cx = 512
    head = [(cx - 40, 300), (cx + 190, 512), (cx - 40, 724)]
    stem = (cx - 210, 430, cx - 10, 594)
    if direction < 0:
        head = [(1024 - x, y) for x, y in head]
        stem = (1024 - stem[2], stem[1], 1024 - stem[0], stem[3])
    return head, stem


def icon_arrow(direction: int, name: str):
    head, stem = arrow_points(direction)

    def disc(d):
        d.ellipse((120, 120, 904, 904), fill=255)

    def band(d):
        # lower darker crescent gives the button a pressed-in 3D rim
        d.chord((120, 120, 904, 904), 20, 160, fill=255)

    def arrow(d):
        d.polygon(head, fill=255)
        thick_line(d, head + [head[0]], 70)
        d.rounded_rectangle(stem, 40, fill=255)

    sx = -1 if direction > 0 else 1  # snout sits on the tail end of the arrow stem
    scx = 512 + sx * 250

    def snout(d):
        d.ellipse((scx - 62, 462, scx + 62, 562), fill=255)

    def nostrils(d):
        d.ellipse((scx - 34, 494, scx - 10, 530), fill=255)
        d.ellipse((scx + 10, 494, scx + 34, 530), fill=255)

    parts = [
        Part(disc, ORANGE, ORANGE_DK, (270, 200, 560, 320)),
        Part(band, BAND, inner=0),
        Part(arrow, ARROW, ARROW_DK, inner=16),
        Part(snout, SNOUT, SNOUT_DK, inner=12),
        Part(nostrils, rgba(140, 60, 80), inner=0),
    ]
    return render(parts, name)


def main():
    paths = [icon_arrow(-1, "icon_pig_nav_prev"), icon_arrow(1, "icon_pig_nav_next")]
    sheet = Image.new("RGBA", (len(paths) * 280, 300), (246, 230, 198, 255))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        im = Image.open(p)
        x = i * 280 + 12
        sheet.alpha_composite(im, (x, 8))
        d.text((x + 128, 280), os.path.basename(p)[:-4], fill=(72, 38, 16), anchor="mm")
    sheet.save(os.path.join(base.OUT_DIR, "contact_sheet.png"))
    print("\n".join(paths))


if __name__ == "__main__":
    main()
