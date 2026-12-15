from pathlib import Path
from PIL import Image

IN_DIR = Path(r"c:\Users\engka\OneDrive\เอกสาร\Raise a Pigs\Raise a Pigs\assets\ui\rarity_badges")
QA_OUT = Path(r"C:\Users\engka\.gemini\antigravity\brain\6a2e1df3-0cc2-4c62-b892-9292e7cb9367\rarity_icons_qa.png")

# Center X of each left pig-gem medallion inside badge_<name>.png (measured from left edge)
CENTER_X_RATIO = {
    "common":    0.192,
    "uncommon":  0.190,
    "rare":      0.186,
    "epic":      0.196,
    "legendary": 0.200,
    "special":   0.192,
    "secret":    0.184,
    "limited":   0.195,
}

icons = []
for name, cx_ratio in CENTER_X_RATIO.items():
    src = IN_DIR / f"badge_{name}.png"
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    cx = int(round(w * cx_ratio))
    # Crop symmetric window [0 .. 2*cx] around cx
    crop_w = min(w, cx * 2 + 2)
    crop = im.crop((0, 0, crop_w, h))
    px = crop.load()
    cw, ch = crop.size

    # Mirror the clean left-side alpha silhouette onto the right side!
    # This cleanly trims the attached horizontal badge bar while keeping the exact medallion shape!
    for y in range(ch):
        for x in range(cx + 1, cw):
            mx = 2 * cx - x
            r, g, b, a = px[x, y]
            if 0 <= mx < cw:
                ma = px[mx, y][3]
                if ma < a:
                    px[x, y] = (r, g, b, ma)
            else:
                px[x, y] = (r, g, b, 0)

    bbox = crop.getbbox()
    if bbox:
        crop = crop.crop(bbox)
    side = max(crop.width, crop.height) + 8
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.alpha_composite(crop, ((side - crop.width) // 2, (side - crop.height) // 2))
    sq = sq.resize((160, 160), Image.LANCZOS)

    out = IN_DIR / f"icon_{name}.png"
    sq.save(out, "PNG")
    icons.append((name, sq))
    print(f"Saved {out.name}: {sq.size}")

cell = 180
qa = Image.new("RGBA", (cell * 4, cell * 2), (40, 44, 54, 255))
qpx = qa.load()
for y in range(qa.height):
    for x in range(qa.width):
        if ((x // 16) + (y // 16)) % 2 == 0:
            qpx[x, y] = (58, 64, 76, 255)
for idx, (name, ic) in enumerate(icons):
    r, c = idx // 4, idx % 4
    qa.alpha_composite(ic, (c * cell + 10, r * cell + 10))
qa.save(QA_OUT, "PNG")
print("Saved QA:", QA_OUT)
