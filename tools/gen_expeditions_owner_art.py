"""Expeditions travel strip: owner-supplied art pipeline [ExpeditionsArt 2026-12-18].

The owner painted the 10 zone scenes + the airship themselves (no new scene art is generated here).
This script only prepares them for Roblox and makes the few new sticker icons:
  * scene_owner_zNN.png  - owner scene downscaled to 1024 wide (21:9 kept)
  * airship_owner.png    - owner airship cropped to its alpha bbox, 1024 wide
  * zone_owner_zNN.png   - 256 zone thumb cropped from the destination landmark (right side)
  * mat_M113.png / mat_M114.png / relic_z07.png - new desert sticker icons (zone 7 became the Golden Pyramid Desert)

Run:  python tools/gen_expeditions_owner_art.py <owner_art_dir>
Out:  assets/ui/expeditions_2026-12-17/owner_art/ (originals copied too) + processed PNGs next to them
"""
from __future__ import annotations

import json
import os
import shutil
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_coop_booth_icons as G  # noqa: E402
from gen_coop_booth_icons import Part, rgba, star_pts, thick_line, BROWN, CREAM  # noqa: E402

BASE = os.path.normpath(os.path.join(HERE, "..", "assets", "ui", "expeditions_2026-12-17"))
OWNER = os.path.join(BASE, "owner_art")
OUT = os.path.join(OWNER, "processed")
G.OUT_DIR = OUT
os.makedirs(OUT, exist_ok=True)

SCENES = [
    "z01_mushroom_woods.jpg", "z02_treasure_island.jpg", "z03_sakura_spirit_valley.jpg", "z04_abyssal_trench.jpg",
    "z05_crystal_ice_cavern.jpg", "z06_volcano_forge.jpg", "z07_desert_pyramid_NEW.jpg", "z08_clockwork_sky_city.jpg",
    "z09_astro_cosmic_ruins.jpg", "z10_rainbow_sky_palace.jpg",
]
# thumb crop centre (fraction of width, height) on the destination landmark
THUMB_C = {1: (0.80, 0.50), 2: (0.80, 0.50), 3: (0.80, 0.50), 4: (0.80, 0.52), 5: (0.80, 0.50),
           6: (0.80, 0.48), 7: (0.78, 0.40), 8: (0.80, 0.48), 9: (0.80, 0.48), 10: (0.80, 0.45)}


def scene(i, src):
    im = Image.open(src).convert("RGB")
    w = 1024
    h = round(im.height * w / im.width)
    im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, f"scene_owner_z{i:02d}.png"), optimize=True)
    # thumb: square crop around the landmark
    side = int(im.height * 0.78)
    cx, cy = THUMB_C[i]
    x0 = min(max(0, int(im.width * cx - side / 2)), im.width - side)
    y0 = min(max(0, int(im.height * cy - side / 2)), im.height - side)
    crop = im.crop((x0, y0, x0 + side, y0 + side)).resize((236, 236), Image.LANCZOS).convert("RGBA")
    S = 256
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    mask = Image.new("L", (236, 236), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 235, 235), 48, fill=255)
    frame = Image.new("L", (S, S), 0)
    ImageDraw.Draw(frame).rounded_rectangle((2, 2, S - 3, S - 3), 58, fill=255)
    out.paste(Image.new("RGBA", (S, S), CREAM), (0, 0), frame)
    inner = Image.new("L", (S, S), 0)
    ImageDraw.Draw(inner).rounded_rectangle((7, 7, S - 8, S - 8), 54, fill=255)
    out.paste(Image.new("RGBA", (S, S), BROWN), (0, 0), inner)
    out.paste(crop, (10, 10), mask)
    out.save(os.path.join(OUT, f"zone_owner_z{i:02d}.png"))


def airship(src):
    im = Image.open(src).convert("RGBA")
    bbox = im.getchannel("A").point(lambda a: 255 if a > 12 else 0).getbbox()
    im = im.crop(bbox)
    w = 1024
    h = round(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    im.save(os.path.join(OUT, "airship_owner.png"), optimize=True)
    return {"crop_bbox_in_original": bbox, "size": [w, h]}


def mat_sand():
    # golden sand: a pointed sand dune heap with ripples, gold nuggets and sparkles
    def heap(d):
        pts = [(110, 860), (230, 700), (360, 520), (470, 360), (512, 330), (556, 360), (670, 520), (800, 700), (914, 860)]
        d.polygon(pts, fill=255)
        d.rounded_rectangle((110, 800, 914, 880), 40, fill=255)

    def ripples(img):
        d = ImageDraw.Draw(img)
        col = (214, 150, 52, 255)
        for (x0, y0, x1, y1) in ((330, 560, 600, 660), (240, 690, 560, 800), (520, 650, 820, 780)):
            d.arc((x0, y0, x1, y1), 200, 330, fill=col, width=18)
        for x, y, r in ((640, 790, 34), (380, 820, 28), (720, 830, 22)):
            d.ellipse((x - r - 8, y - r - 8, x + r + 8, y + r + 8), fill=BROWN)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 236, 140, 255))

    return G.render([
        Part(heap, rgba(255, 204, 90), rgba(226, 160, 56), (380, 400, 500, 560)),
        Part(lambda d: d.polygon(star_pts(780, 260, 150, 50, 4, -90), fill=255), rgba(255, 250, 210), rgba(250, 214, 110)),
        Part(lambda d: d.polygon(star_pts(250, 360, 96, 34, 4, -90), fill=255), rgba(255, 250, 210), rgba(250, 214, 110)),
    ], "mat_M113", ripples)


def scarab_parts(scale=1.0, cx=512, cy=540):
    def S(v):
        return v * scale

    def legs(d):
        for sx in (-1, 1):
            for dy, ang in ((-120, -60), (20, 0), (150, 60)):
                x0, y0 = cx + sx * S(170), cy + S(dy)
                thick_line(d, [(x0, y0), (x0 + sx * S(140), y0 + S(ang * 0.6)), (x0 + sx * S(190), y0 + S(ang * 0.6) + S(70))], int(S(44)))

    def body(d):
        d.ellipse((cx - S(230), cy - S(190), cx + S(230), cy + S(330)), fill=255)

    def head(d):
        d.ellipse((cx - S(130), cy - S(330), cx + S(130), cy - S(140)), fill=255)
        thick_line(d, [(cx - S(80), cy - S(300)), (cx - S(160), cy - S(400))], int(S(40)))
        thick_line(d, [(cx + S(80), cy - S(300)), (cx + S(160), cy - S(400))], int(S(40)))

    def split(d):
        thick_line(d, [(cx, cy - S(170)), (cx, cy + S(320))], int(S(26)))

    return [
        Part(legs, rgba(176, 116, 40), rgba(140, 88, 24), inner=0),
        Part(head, rgba(222, 160, 40), rgba(180, 120, 24)),
        Part(body, rgba(255, 200, 60), rgba(214, 144, 28), (cx - S(150), cy - S(120), cx - S(20), cy + S(40))),
        Part(split, rgba(150, 96, 20), inner=0),
        Part(lambda d: d.polygon(star_pts(cx + S(110), cy + S(60), S(70), S(26), 4, -90), fill=255), rgba(120, 220, 255), rgba(70, 170, 230), inner=6),
    ]


def mat_scarab():
    return G.render(scarab_parts(0.95), "mat_M114")


def relic_desert():
    p = G.render(scarab_parts(0.9), "tmp_relic7")
    im = Image.open(p).convert("RGBA")
    base = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.ellipse((6, 6, 250, 250), fill=CREAM)
    d.ellipse((14, 14, 242, 242), fill=BROWN)
    d.ellipse((22, 22, 234, 234), fill=(255, 214, 90, 255))
    d.ellipse((40, 40, 216, 216), fill=(255, 244, 214, 255))
    base.alpha_composite(im.resize((170, 170), Image.LANCZOS), (43, 40))
    path = os.path.join(OUT, "relic_z07.png")
    base.save(path)
    os.remove(p)
    return path


def ui_dock_gold():
    # anchor icon for the travel-strip bottom bar, cream/gold so it reads on the dark navy bar
    def anchor(d):
        d.ellipse((430, 120, 594, 284), outline=255, width=60)
        d.rectangle((482, 260, 542, 820), fill=255)
        d.rectangle((340, 360, 684, 420), fill=255)
        d.arc((200, 420, 824, 880), 20, 160, fill=255, width=70)
        d.polygon([(170, 620), (300, 560), (250, 720)], fill=255)
        d.polygon([(854, 620), (724, 560), (774, 720)], fill=255)
    return G.render([Part(anchor, rgba(255, 213, 79), rgba(226, 164, 40))], "ui_dock_gold")


def main():
    src_dir = sys.argv[1] if len(sys.argv) > 1 else OWNER
    os.makedirs(OWNER, exist_ok=True)
    for fn in SCENES + ["airship.png"]:
        if os.path.normpath(src_dir) != os.path.normpath(OWNER):
            shutil.copy2(os.path.join(src_dir, fn), os.path.join(OWNER, fn))
    for i, fn in enumerate(SCENES, start=1):
        scene(i, os.path.join(OWNER, fn))
    info = airship(os.path.join(OWNER, "airship.png"))
    mat_sand()
    mat_scarab()
    relic_desert()
    ui_dock_gold()
    with open(os.path.join(OUT, "airship_info.json"), "w") as f:
        json.dump(info, f)
    print("ok", info)


if __name__ == "__main__":
    main()
