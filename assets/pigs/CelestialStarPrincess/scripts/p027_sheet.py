"""Compose the P027 reference sheet from the renders (system Python + Pillow).

python p027_sheet.py  ->  sheets/P027_CelestialStarPrincess_RefSheet.png
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "renders")
OUT = os.path.join(ROOT, "sheets", "P027_CelestialStarPrincess_RefSheet.png")
W, H = 3200, 1900
BG = (10, 12, 36)
GOLD = (255, 200, 110)
LAV = (200, 185, 255)


def font(sz, bold=False):
    for f in (("seguisb.ttf" if bold else "segoeui.ttf"), "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            continue
    return ImageFont.load_default()


def load(name, box, crop=None):
    im = Image.open(os.path.join(R, f"P027_{name}.png")).convert("RGB")
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    im.thumbnail(box, Image.LANCZOS)
    return im


sheet = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(sheet)
# subtle star dots
import random
random.seed(7)
for _ in range(500):
    x, y = random.randrange(W), random.randrange(H)
    c = random.randint(60, 160)
    d.point((x, y), fill=(c, c, min(255, c + 40)))

d.text((60, 40), "P027  ·  Celestial Star Princess Pig", font=font(78, True), fill=GOLD)
d.text((64, 135), "Happy Pig Farm · Special tier · reference sheet round 2 · light + aura (Cycles render, review before Roblox import)",
       font=font(34), fill=LAV)


def panel(im, x, y, label):
    b = Image.new("RGB", (im.width + 8, im.height + 8), (120, 100, 200))
    sheet.paste(b, (x - 4, y - 4))
    sheet.paste(im, (x, y))
    d.text((x + 14, y + 10), label, font=font(30, True), fill=GOLD)


beauty = load("beauty", (1880, 1060))
panel(beauty, 60, 200, "Beauty 3/4 · full aura VFX")
tw = 560
ty = 200
for i, (nm, lb) in enumerate((("front", "Front"), ("side", "Side"), ("back", "Back"), ("q34", "3/4"))):
    im = load(nm, (10000, 10000), crop=(0.14, 0.05, 0.86, 0.98) if nm == "side" else (0.2, 0.05, 0.8, 0.98))
    im.thumbnail((tw, 520), Image.LANCZOS)
    x = 2010 + (i % 2) * (tw + 30)
    y = ty + (i // 2) * (im.height + 40)
    panel(im, x, y, lb + " · no VFX")
cy = 200 + beauty.height + 40
t = load("tiara", (900, 520))
panel(t, 60, cy, "Close-up · star tiara")
c = load("collar", (900, 520))
panel(c, 60 + t.width + 40, cy, "Close-up · lace collar")

# palette
px, py = 2000, 1310
d.text((px, py), "Palette", font=font(38, True), fill=GOLD)
PAL = [("Deep Galaxy Blue", (27, 34, 110)), ("Indigo Violet", (84, 52, 150)), ("Soft Pink", (244, 168, 190)),
       ("Golden Amber", (255, 196, 92)), ("Pastel Lavender", (196, 178, 248)), ("Pearl White", (246, 242, 250))]
for i, (nm, col) in enumerate(PAL):
    x = px + (i % 3) * 400
    y = py + 60 + (i // 3) * 120
    d.rounded_rectangle((x, y, x + 90, y + 90), 18, fill=col, outline=(255, 255, 255), width=2)
    d.text((x + 105, y + 26), nm, font=font(28), fill=(235, 230, 255))
notes = ["Galaxy skin + golden stardust, constellations on flanks/back", "Star tiara: lavender crystal star, filigree,",
         "  pearl swags + teardrops, crescent moon charm", "Lace collar (pearl/lavender) + crescent pendant",
         "Gold star hoof cuffs · aura: 3 gold rings + lavender ring,", "  crystal planets, constellations, stardust trails, rim glow"]
for i, n in enumerate(notes):
    d.text((px, py + 330 + i * 42), "• " + n if not n.startswith("  ") else "   " + n.strip(), font=font(27),
           fill=(220, 215, 245))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sheet.save(OUT, optimize=True)
print("SHEET_OK", OUT, sheet.size)
