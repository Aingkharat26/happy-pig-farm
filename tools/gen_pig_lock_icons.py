"""Generate the Pig Lock icon set (Cozy Valley sticker style) - [PigLock 2026-12-15].

Owner rule: no emoji in the game; every icon is a generated image.
Reuses the sticker renderer of tools/gen_coop_booth_icons.py (cream border,
thick dark-brown outline, flat two-tone fills, soft highlight).

Run:  python tools/gen_pig_lock_icons.py
Out:  assets/ui/pig_lock/*.png (256x256 RGBA) + contact_sheet.png
"""
from __future__ import annotations

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_coop_booth_icons as base  # noqa: E402
from gen_coop_booth_icons import BROWN, WHITE, Part, render, rgba, font  # noqa: E402

base.OUT_DIR = os.path.normpath(os.path.join(base.HERE, "..", "assets", "ui", "pig_lock"))

STEEL, STEEL2 = rgba(196, 202, 214), rgba(150, 156, 172)


def snout_keyhole(d):
    # pig-snout shaped keyhole plate: oval with two nostrils (nostrils drawn as separate parts)
    d.ellipse((392, 560, 632, 740), fill=255)


def nostrils(d):
    d.ellipse((440, 615, 492, 690), fill=255)
    d.ellipse((532, 615, 584, 690), fill=255)


def icon_locked():
    """Closed padlock, pink body with a pig-snout keyhole."""
    pink, pink2 = rgba(255, 150, 178), rgba(226, 98, 136)

    def shackle(d):
        d.arc((292, 120, 732, 560), 180, 360, fill=255, width=96)
        d.rectangle((292, 330, 388, 470), fill=255)
        d.rectangle((636, 330, 732, 470), fill=255)

    parts = [
        Part(shackle, STEEL, STEEL2, (330, 170, 410, 240)),
        Part(lambda d: d.rounded_rectangle((190, 420, 834, 890), 80, fill=255), pink, pink2, (250, 450, 430, 540)),
        Part(snout_keyhole, rgba(255, 196, 210), rgba(240, 160, 182), inner=10),
        Part(nostrils, BROWN, inner=0),
    ]
    return render(parts, "icon_pig_locked")


def icon_unlocked():
    """Open padlock (shackle lifted and swung), mint-green body = free to sell."""
    mint, mint2 = rgba(124, 214, 150), rgba(78, 170, 108)

    def shackle(d):
        # lifted shackle: left leg out of the body, arc raised
        d.arc((292, 40, 732, 480), 180, 360, fill=255, width=96)
        d.rectangle((636, 250, 732, 470), fill=255)
        d.rectangle((292, 250, 388, 330), fill=255)

    parts = [
        Part(shackle, STEEL, STEEL2, (330, 90, 410, 160)),
        Part(lambda d: d.rounded_rectangle((190, 420, 834, 890), 80, fill=255), mint, mint2, (250, 450, 430, 540)),
        Part(snout_keyhole, rgba(214, 248, 222), rgba(170, 226, 186), inner=10),
        Part(nostrils, BROWN, inner=0),
    ]
    return render(parts, "icon_pig_unlocked")


def icon_lock_badge():
    """Small round badge for pig cards: red-pink disc with a white padlock (reads well at 18-24 px)."""
    red, red2 = rgba(236, 84, 112), rgba(200, 52, 84)

    def padlock(d):
        d.arc((380, 230, 644, 494), 180, 360, fill=255, width=70)
        d.rectangle((380, 360, 450, 450), fill=255)
        d.rectangle((574, 360, 644, 450), fill=255)
        d.rounded_rectangle((300, 430, 724, 760), 56, fill=255)

    parts = [
        Part(lambda d: d.ellipse((130, 130, 894, 894), fill=255), red, red2, (240, 220, 420, 330)),
        Part(padlock, WHITE, inner=10),
        Part(lambda d: (d.ellipse((480, 530, 544, 594), fill=255), d.rectangle((496, 570, 528, 670), fill=255)), red2, inner=0),
    ]
    return render(parts, "icon_pig_lock_badge")


def main():
    paths = [icon_locked(), icon_unlocked(), icon_lock_badge()]
    cols = 3
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGBA", (cols * 280, rows * 300), (246, 230, 198, 255))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(paths):
        im = Image.open(p)
        x, y = (i % cols) * 280 + 12, (i // cols) * 300 + 8
        sheet.alpha_composite(im, (x, y))
        d.text((x + 128, y + 272), os.path.basename(p)[:-4], fill=(72, 38, 16), anchor="mm", font=font(20))
    sheet.save(os.path.join(base.OUT_DIR, "contact_sheet.png"))
    print("\n".join(paths))


if __name__ == "__main__":
    main()
