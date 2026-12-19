"""Alpha-bleed ("pixelfix") for Roblox UI images [UIAlphaBleed 2026-12-19].

Roblox filters / mipmaps images without premultiplied alpha, so the RGB of
fully transparent pixels bleeds into the edges of a scaled ImageLabel. Most of
our PNGs store black (0,0,0) under alpha 0, which shows as a faint dark outline.

This tool sets the RGB of every alpha==0 pixel to the colour of the nearest
visible (alpha>0) pixel, then softens the filled area with a few masked
neighbour-average passes so far-away fill is smooth. Alpha and every visible
pixel stay byte-identical (verified after writing).

usage:
  python tools/pixelfix_alpha_bleed.py <in.png|dir> [<out.png|dir>] [--check]
    dir mode processes *.png recursively; without an out path files are fixed in place.
    --check only reports which files would change.
Exit code 0; prints one line per changed file and a summary.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage


def fix_array(rgba: np.ndarray) -> np.ndarray:
    alpha = rgba[..., 3]
    hole = alpha == 0
    if not hole.any() or hole.all():
        return rgba
    # nearest visible pixel for every hole pixel
    _, (iy, ix) = ndimage.distance_transform_edt(hole, return_indices=True)
    out = rgba.copy()
    rgb = rgba[..., :3].astype(np.float32)
    filled = rgb[iy, ix]
    # smooth only the hole area (3 masked 3x3 box passes) so blocky Voronoi
    # seams far from the art do not matter; visible pixels act as fixed borders
    for _ in range(3):
        blurred = np.stack([ndimage.uniform_filter(filled[..., c], size=3, mode="nearest") for c in range(3)], -1)
        filled = np.where(hole[..., None], blurred, rgb)
    out[..., :3] = np.where(hole[..., None], np.clip(np.rint(filled), 0, 255).astype(np.uint8), rgba[..., :3])
    return out


def needs_fix(rgba: np.ndarray) -> bool:
    hole = rgba[..., 3] == 0
    if not hole.any() or hole.all():
        return False
    fixed = fix_array(rgba)
    # count as a change only if a hole pixel touching the art differs noticeably
    edge = hole & ndimage.binary_dilation(~hole, iterations=2)
    diff = np.abs(fixed[..., :3].astype(int) - rgba[..., :3].astype(int)).max(-1)
    return bool((diff[edge] > 24).any())


def process(src: str, dst: str, check: bool) -> bool:
    im = Image.open(src)
    if im.mode not in ("RGBA", "LA", "P", "PA") and "transparency" not in im.info:
        return False
    rgba = np.array(im.convert("RGBA"))
    if not needs_fix(rgba):
        return False
    if check:
        return True
    fixed = fix_array(rgba)
    assert (fixed[..., 3] == rgba[..., 3]).all()
    vis = rgba[..., 3] > 0
    assert (fixed[vis] == rgba[vis]).all()
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    Image.fromarray(fixed, "RGBA").save(dst, optimize=True)
    return True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    src = args[0]
    dst = args[1] if len(args) > 1 else src
    pairs = []
    if os.path.isdir(src):
        for root, _, files in os.walk(src):
            for f in files:
                if f.lower().endswith(".png"):
                    p = os.path.join(root, f)
                    pairs.append((p, os.path.join(dst, os.path.relpath(p, src))))
    else:
        pairs.append((src, dst))
    changed = 0
    for s, d in sorted(pairs):
        try:
            if process(s, d, check):
                changed += 1
                print(("WOULD FIX " if check else "FIXED ") + s)
        except Exception as e:  # noqa: BLE001
            print("ERROR", s, e)
    print(f"files={len(pairs)} changed={changed}")


if __name__ == "__main__":
    main()
