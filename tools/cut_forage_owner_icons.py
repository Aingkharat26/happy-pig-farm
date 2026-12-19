"""Cut the owner's forage icon sheets into 512x512 transparent PNGs.

These are the owner's own pictures (6 sheets, 2026-12-19). This tool only cuts
them out of the background; it never redraws anything.
Input : assets/ui/forage_2026-12-19/owner_sheets/*.jpg
Output: assets/ui/forage_2026-12-19/ingredients/ING_*.png, foods/F001..F030.png
Run tools/pixelfix_alpha_bleed.py on the outputs before uploading to Roblox.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "assets", "ui", "forage_2026-12-19")
SHEETS = os.path.join(BASE, "owner_sheets")
OUT_ING = os.path.join(BASE, "ingredients")
OUT_FOOD = os.path.join(BASE, "foods")
CORE_T = 34.0      # dark sheets: min contrast vs local backdrop for a solid body pixel
MAX_HOLE = 4000    # dark sheets: fill enclosed gaps smaller than this (px) inside a body
INK_T = 8.0        # dark sheets: outline/engraving contrast used to find enclosed stone areas
FILL_R = 22        # dark sheets: bridge gaps between outline lines up to ~2x this (px)
LOWER_FRAC = 0.35  # dark sheets: gap-filling only below this fraction of each object's height
# Glowing items (glass, potions, jelly, swirls): their glow ring encloses backdrop,
# so the lower-part fill is switched off (1.0) or reduced for them.
LOWER_FRAC_OVERRIDE = {
    "F002": 0.2, "F017": 1.0, "F018": 0.6, "F020": 1.0, "F021": 0.75, "F022": 1.0,
    "F023": 1.0, "F025": 1.0, "F026": 1.0, "F028": 1.0, "F030": 1.0,
}
DARK_T = 6.0       # dark sheets: luminance below the backdrop that counts as an ink line
DARK_NEAR = 34     # dark sheets: fill only within this distance (px) of such a line
DIM_T = 70.0       # dark sheets: luminance under which an above-body pixel counts as glow
DIM_FULL = {"F017", "F022"}  # glow rings at mid-height too
DARK_NEAR_OFF = {"F006", "F024"}  # dishes whose stone shading has no dark line near it
R1, R2 = 0.30, 0.71
C4 = [0.155, 0.385, 0.615, 0.845]
LAYOUT = {
    "ingredients_1.jpg": ("white", [("ING_FLOUR", C4[0], R1), ("ING_MILK", C4[1], R1), ("ING_WILD_BERRY", C4[2], R1), ("ING_WILD_CARROT", C4[3], R1),
        ("ING_HONEY", C4[0], R2), ("ING_GOLDEN_BERRY", C4[1], R2), ("ING_WHITE_MUSHROOM", C4[2], R2), ("ING_ACORN", C4[3], R2)]),
    "ingredients_2.jpg": ("white", [("ING_HERB", C4[0], R1), ("ING_BLACK_TRUFFLE", C4[1], R1), ("ING_LOTUS_LEAF", C4[2], R1), ("ING_COOL_MINT", C4[3], R1),
        ("ING_CRYSTAL_DEW", C4[0], R2), ("ING_SUN_CHILI", C4[1], R2), ("ING_CLOUD_PEACH", C4[2], R2), ("ING_PHOENIX_FRUIT", C4[3], R2)]),
    "foods_F001_F008.jpg": ("dark", [("F001", 0.14, 0.27), ("F002", 0.37, 0.27), ("F003", 0.62, 0.27), ("F004", 0.87, 0.27),
        ("F005", 0.14, 0.71), ("F006", 0.38, 0.71), ("F007", 0.62, 0.71), ("F008", 0.86, 0.71)]),
    "foods_F009_F016.jpg": ("dark", [("F009", 0.14, 0.27), ("F010", 0.38, 0.27), ("F011", 0.62, 0.27), ("F012", 0.86, 0.27),
        ("F013", 0.14, 0.71), ("F014", 0.38, 0.71), ("F015", 0.62, 0.71), ("F016", 0.86, 0.71)]),
    "foods_F017_F023.jpg": ("dark", [("F017", 0.16, 0.28), ("F018", 0.38, 0.28), ("F019", 0.62, 0.30), ("F020", 0.85, 0.28),
        ("F021", 0.27, 0.70), ("F022", 0.50, 0.71), ("F023", 0.73, 0.71)]),
    "foods_F024_F030.jpg": ("dark", [("F024", 0.16, 0.29), ("F025", 0.39, 0.30), ("F026", 0.61, 0.29), ("F027", 0.84, 0.29),
        ("F028", 0.24, 0.71), ("F029", 0.50, 0.71), ("F030", 0.76, 0.71)]),
}


def _disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def cut_sheet(name, mode, cells, out_dir):
    im = np.asarray(Image.open(os.path.join(SHEETS, name)).convert("RGB")).astype(np.float32)
    h, w, _ = im.shape
    border = np.concatenate([im[:8].reshape(-1, 3), im[-8:].reshape(-1, 3), im[:, :8].reshape(-1, 3), im[:, -8:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    t_lo, t_hi = (8.0, 46.0) if mode == "white" else (6.0, 15.0)
    dist = np.abs(im - bg).max(axis=2)
    if mode == "dark":
        m = (dist < 18).astype(np.float32)
        num = np.dstack([ndimage.gaussian_filter(im[..., c] * m, 60) for c in range(3)])
        den = ndimage.gaussian_filter(m, 60)[..., None]
        local = np.where(den > 0.05, num / np.maximum(den, 1e-6), bg)
        dist = np.abs(im - local).max(axis=2)
        bg = local
    if mode == "white":
        lab, _ = ndimage.label(dist < t_hi)
        edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        bg_region = np.isin(lab, edge[edge > 0])
        a = np.ones((h, w), np.float32)
        ramp = np.clip((dist - t_lo) / (t_hi - t_lo), 0, 1)
        a[bg_region] = ramp[bg_region]
    else:
        # Dark sheets: the painted glow/steam is light added over a dark backdrop.
        # Solid object = strong-contrast pixels (closed + holes filled) -> opaque.
        # Everything else = minimal alpha that explains the pixel as light over bg
        # (glow/smoke become see-through, the dark backdrop/halo disappears).
        # Backdrop-coloured painted stone enclosed by the black outline/engraving lines.
        ink = ndimage.binary_opening(dist > INK_T, structure=_disk(2))
        pad = FILL_R + 2
        enclosed = ndimage.binary_closing(np.pad(ink, pad), structure=_disk(FILL_R))[pad:-pad, pad:-pad]
        enclosed = ndimage.binary_opening(ndimage.binary_fill_holes(enclosed), structure=_disk(FILL_R // 2))
        # Dark shading of a dish sits in its lower part; steam and its dark halo sit
        # above, so only the lower part of each enclosed blob is made solid.
        lower = np.zeros_like(enclosed)
        el, en = ndimage.label(enclosed)
        for k, ss in enumerate(ndimage.find_objects(el), start=1):
            if ss is None:
                continue
            sub = el[ss] == k
            rows = np.where(sub.any(axis=1))[0]
            cols = np.where(sub.any(axis=0))[0]
            bx = ss[1].start + (cols[0] + cols[-1]) / 2
            by = ss[0].start + (rows[0] + rows[-1]) / 2
            near = min(cells, key=lambda c: (c[1] * w - bx) ** 2 + (c[2] * h - by) ** 2)
            frac = LOWER_FRAC_OVERRIDE.get(near[0], LOWER_FRAC)
            cut = rows[0] + int((rows[-1] - rows[0]) * frac)
            lo = sub.copy()
            lo[:cut] = False
            lower[ss] |= lo
        # ...and only near ink lines darker than the backdrop (dish outlines and
        # engravings); glow/flame/sparkle rings are lighter, so their halo stays out.
        lum = np.array([0.299, 0.587, 0.114], np.float32)
        darkline = ndimage.binary_opening((bg - im) @ lum > DARK_T, structure=np.ones((2, 2)))
        near_line = ndimage.distance_transform_edt(~darkline) < DARK_NEAR
        for iid, cx, cy in cells:
            if iid in DARK_NEAR_OFF:
                r = int(0.11 * w)
                y0, x0 = max(int(cy * h) - r, 0), max(int(cx * w) - r, 0)
                near_line[y0:int(cy * h) + r, x0:int(cx * w) + r] = True
        lower &= near_line
        # Dim pixels above the dish body are glow over the backdrop, not solid paint.
        dim = (im @ lum) < DIM_T
        above = np.zeros((h, w), bool)  # band above each object's centre (steam/flame zone)
        for iid, cx, cy in cells:
            r = int(0.11 * w)
            y1 = int((cy + 0.22) * h) if iid in DIM_FULL else int((cy - 0.04) * h)
            above[max(int((cy - 0.22) * h), 0):y1, max(int(cx * w) - r, 0):int(cx * w) + r] = True
        dim &= above
        core = lower | (ndimage.binary_opening(dist > CORE_T, structure=np.ones((3, 3))) & ~(dim & ~lower))
        core = ndimage.binary_closing(core, structure=_disk(2))
        holes = ndimage.binary_fill_holes(core) & ~core
        hl, hn = ndimage.label(holes)
        if hn:
            hs = ndimage.sum(holes, hl, range(1, hn + 1))
            core |= np.isin(hl, np.where(hs < MAX_HOLE)[0] + 1)
        core = ndimage.binary_erosion(core, iterations=1)
        up = np.clip((im - bg) / np.maximum(255.0 - bg, 1.0), 0, 1).max(axis=2)
        dn = np.clip((bg - im) / np.maximum(bg, 1.0), 0, 1).max(axis=2)
        glow = np.clip(np.maximum(up, dn) * 1.25, 0, 1)
        glow = np.where(dist < t_hi, glow * np.clip((dist - t_lo) / (t_hi - t_lo), 0, 1), glow)
        a = np.maximum(glow, ndimage.gaussian_filter(core.astype(np.float32), 1.2))
        a = np.where(a < 0.04, 0, a)
    aa = np.maximum(a, 1e-3)[..., None]
    bgc = bg if np.ndim(bg) == 3 else bg[None, None, :]
    un = np.clip((im - bgc * (1 - aa)) / aa, 0, 255)
    rgb = np.where(aa > (0.35 if mode == "white" else 0.02), un, im)
    alpha8 = (a * 255).astype(np.uint8)
    fg = alpha8 > 40
    plab, n = ndimage.label(fg)
    objs = ndimage.find_objects(plab)
    sizes = ndimage.sum(fg, plab, range(1, n + 1))
    centres = np.array([[cx * w, cy * h] for _, cx, cy in cells])
    boxes = {i: None for i in range(len(cells))}
    owner = np.zeros(n + 1, np.int32) - 1
    for k, sl in enumerate(objs, start=1):
        if sl is None or sizes[k - 1] < 25:
            continue
        cy = (sl[0].start + sl[0].stop) / 2
        cx = (sl[1].start + sl[1].stop) / 2
        d = np.hypot(centres[:, 0] - cx, centres[:, 1] - cy)
        j = int(d.argmin())
        if d[j] > 0.2 * w:
            continue
        owner[k] = j
        b = boxes[j]
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        boxes[j] = (y0, y1, x0, x1) if b is None else (min(b[0], y0), max(b[1], y1), min(b[2], x0), max(b[3], x1))
    os.makedirs(out_dir, exist_ok=True)
    rgba = np.dstack([rgb.astype(np.uint8), alpha8])
    for j, (iid, _, _) in enumerate(cells):
        if boxes[j] is None:
            print("MISSING", iid)
            continue
        y0, y1, x0, x1 = boxes[j]
        keep = np.isin(plab[y0:y1, x0:x1], np.where(owner == j)[0]) | (alpha8[y0:y1, x0:x1] <= 40)
        crop = rgba[y0:y1, x0:x1].copy()
        crop[..., 3] = np.where(keep, crop[..., 3], 0)
        ch, cw = crop.shape[:2]
        side = int(max(ch, cw) * 1.08)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(Image.fromarray(crop, "RGBA"), ((side - cw) // 2, (side - ch) // 2))
        canvas.resize((512, 512), Image.LANCZOS).save(os.path.join(out_dir, iid + ".png"))
        print(iid, "box", (x1 - x0, y1 - y0))


if __name__ == "__main__":
    for name, (mode, cells) in LAYOUT.items():
        cut_sheet(name, mode, cells, OUT_ING if name.startswith("ingredients") else OUT_FOOD)
