"""Player-triggered birth icons (Cozy Valley sticker style) - [PlayerBirth 2026-12-19].

Owner rule: no emoji / text glyphs as in-game icons; every icon is a generated image.
  icon_birth_ready  - pink heart holding a baby-pig face + sparkles (bouncing badge above a ready mother)
  icon_birth_bundle - cream swaddle bundle with a sleepy baby pig and a ribbon (birth button / prompt icon)

Run:  python -I tools/gen_player_birth_icons.py
Out:  assets/ui/player_birth/*.png (256x256 RGBA) + contact_sheet.png
"""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_coop_booth_icons as base  # noqa: E402
from gen_coop_booth_icons import Part, heart_pts, render, rgba, star_pts  # noqa: E402

base.OUT_DIR = os.path.normpath(os.path.join(base.HERE, "..", "assets", "ui", "player_birth"))

BROWN = rgba(92, 50, 24)
PINK, PINK_DK = rgba(255, 178, 198), rgba(236, 132, 160)
SNOUT, SNOUT_DK = rgba(255, 140, 168), rgba(226, 104, 136)
HEART, HEART_DK = rgba(255, 96, 140), rgba(214, 56, 100)
GOLD, GOLD_DK = rgba(255, 214, 92), rgba(232, 168, 40)
CREAM, CREAM_DK = rgba(255, 248, 230), rgba(238, 214, 178)
BLUE, BLUE_DK = rgba(130, 204, 255), rgba(78, 160, 230)


def pig_face(cx, cy, s, sleepy=False):
    """Returns Parts for a small baby-pig face centred at (cx, cy) with scale s (1 = 300px wide)."""
    def ear(sign):
        return lambda d: d.polygon([(cx + sign * 95 * s, cy - 70 * s), (cx + sign * 140 * s, cy - 175 * s),
                                    (cx + sign * 30 * s, cy - 120 * s)], fill=255)

    def eye(sign):
        if sleepy:
            return lambda d: d.arc((cx + sign * 62 * s - 26 * s, cy - 40 * s, cx + sign * 62 * s + 26 * s, cy + 6 * s),
                                   200, 340, fill=255, width=max(4, int(14 * s)))
        return lambda d: d.ellipse((cx + sign * 62 * s - 20 * s, cy - 40 * s, cx + sign * 62 * s + 20 * s, cy + 4 * s), fill=255)

    return [
        Part(ear(-1), PINK, PINK_DK, inner=8),
        Part(ear(1), PINK, PINK_DK, inner=8),
        Part(lambda d: d.ellipse((cx - 150 * s, cy - 130 * s, cx + 150 * s, cy + 130 * s), fill=255), PINK, PINK_DK,
             (cx - 110 * s, cy - 105 * s, cx - 20 * s, cy - 50 * s), inner=8),
        Part(lambda d: d.ellipse((cx - 66 * s, cy + 18 * s, cx + 66 * s, cy + 100 * s), fill=255), SNOUT, SNOUT_DK, inner=6),
        Part(lambda d: d.ellipse((cx - 34 * s, cy + 42 * s, cx - 10 * s, cy + 78 * s), fill=255), BROWN, inner=0),
        Part(lambda d: d.ellipse((cx + 10 * s, cy + 42 * s, cx + 34 * s, cy + 78 * s), fill=255), BROWN, inner=0),
        Part(eye(-1), BROWN, inner=0),
        Part(eye(1), BROWN, inner=0),
        Part(lambda d: d.ellipse((cx - 128 * s, cy + 10 * s, cx - 84 * s, cy + 44 * s), fill=255), rgba(255, 120, 150, 255), inner=0),
        Part(lambda d: d.ellipse((cx + 84 * s, cy + 10 * s, cx + 128 * s, cy + 44 * s), fill=255), rgba(255, 120, 150, 255), inner=0),
    ]


def icon_birth_ready():
    parts = [
        Part(lambda d: d.polygon(heart_pts(512, 540, 25), fill=255), HEART, HEART_DK, (300, 260, 440, 360)),
    ]
    parts += pig_face(512, 520, 1.05)
    parts += [
        Part(lambda d: d.polygon(star_pts(830, 190, 92, 40), fill=255), GOLD, GOLD_DK, inner=8),
        Part(lambda d: d.polygon(star_pts(190, 230, 62, 27), fill=255), GOLD, GOLD_DK, inner=8),
        Part(lambda d: d.polygon(star_pts(860, 800, 54, 24), fill=255), GOLD, GOLD_DK, inner=8),
    ]
    return render(parts, "icon_birth_ready")


def icon_birth_bundle():
    def blanket(d):
        d.ellipse((170, 300, 854, 900), fill=255)

    def fold(d):
        d.polygon([(190, 640), (512, 470), (834, 640), (800, 760), (512, 640), (224, 760)], fill=255)

    def ribbon(d):
        d.rounded_rectangle((200, 660, 824, 740), 30, fill=255)

    def bow(d):
        d.polygon([(512, 700), (390, 620), (390, 790)], fill=255)
        d.polygon([(512, 700), (634, 620), (634, 790)], fill=255)

    parts = [Part(blanket, CREAM, CREAM_DK, (260, 340, 420, 420))]
    parts += pig_face(512, 400, 0.95, sleepy=True)
    parts += [
        Part(fold, CREAM, CREAM_DK, inner=10),
        Part(ribbon, BLUE, BLUE_DK, inner=8),
        Part(bow, BLUE, BLUE_DK, inner=8),
        Part(lambda d: d.ellipse((474, 662, 550, 738), fill=255), BLUE_DK, inner=6),
        Part(lambda d: d.polygon(heart_pts(820, 210, 5.2), fill=255), HEART, HEART_DK, inner=8),
        Part(lambda d: d.polygon(star_pts(190, 190, 70, 30), fill=255), GOLD, GOLD_DK, inner=8),
    ]
    return render(parts, "icon_birth_bundle")


def main():
    paths = [icon_birth_ready(), icon_birth_bundle()]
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
