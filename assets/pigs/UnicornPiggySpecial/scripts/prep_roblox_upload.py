"""Prepare Roblox-ready lightweight uploads (< 4 MB each) for SP002 Unicorn Pig:
  1. Resize 4K PBR maps to 1024x1024 PNGs (Color, Normal, Roughness, Metallic)
  2. Resize/generate VFX PNG sprites:
       - T_SP002_FX_MagicCircle.png (1024x1024)
       - T_SP002_FX_StarFlare.png   (512x512)
       - T_SP002_FX_HoofRipple.png  (512x512)
       - T_SP002_FX_RainbowRibbon.png (512x512 silky feathered 5-band pastel rainbow!)
"""
import math
import os
import numpy as np
from PIL import Image

SRC_TEX = r"D:\ModelPigHappyPigFarm\UnicornPiggy_Special\textures"
OUT = r"D:\ModelPigHappyPigFarm\UnicornPiggy_Special\roblox_upload"
os.makedirs(OUT, exist_ok=True)


def resize_png(src_name, dst_name, size, mode=None):
    src = os.path.join(SRC_TEX, src_name)
    dst = os.path.join(OUT, dst_name)
    im = Image.open(src)
    if mode:
        im = im.convert(mode)
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    im.save(dst, "PNG", optimize=True)
    print(f"Saved {dst_name} ({size}x{size}, {os.path.getsize(dst)/1024:.1f} KB)")


def gen_rainbow_ribbon_tex(size=512):
    """Silky feathered 5-band pastel rainbow ribbon RGBA texture (U=length, V=width)."""
    v, u = np.mgrid[0:size, 0:size].astype(np.float32) / float(size - 1)
    # 5-band pastel rainbow along V (Pink -> Gold -> Mint -> Cyan -> Lavender)
    vp = np.array([0.05, 0.28, 0.50, 0.72, 0.95], dtype=np.float32)
    rp = np.array([255, 255, 118, 110, 192], dtype=np.float32)
    gp = np.array([135, 212, 245, 208, 145], dtype=np.float32)
    bp = np.array([205, 115, 200, 255, 255], dtype=np.float32)
    r = np.interp(v, vp, rp)
    g = np.interp(v, vp, gp)
    b = np.interp(v, vp, bp)

    # Luminous pearl-white center streak along V = 0.5
    dv = np.abs(v - 0.5)
    core = np.clip(1.0 - dv / 0.14, 0.0, 1.0) ** 2 * 0.65
    r = r * (1.0 - core) + 255.0 * core
    g = g * (1.0 - core) + 252.0 * core
    b = b * (1.0 - core) + 245.0 * core

    # Silky feathered alpha across width (V) and smooth fade at ends (U)
    v_alpha = np.maximum(0.0, np.sin(np.pi * v)) ** 1.85
    u_alpha = np.maximum(0.0, np.sin(np.pi * u)) ** 0.75
    # Subtle silky shimmer bands along U
    shimmer = 0.78 + 0.22 * np.sin(u * 2.0 * math.pi * 6.0 + v * 4.0)
    alpha = np.clip(v_alpha * u_alpha * shimmer * 0.92, 0.0, 1.0)

    rgba = np.stack([
        np.clip(r, 0, 255).astype(np.uint8),
        np.clip(g, 0, 255).astype(np.uint8),
        np.clip(b, 0, 255).astype(np.uint8),
        np.clip(alpha * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    dst = os.path.join(OUT, "T_SP002_FX_RainbowRibbon.png")
    Image.fromarray(rgba, "RGBA").save(dst, "PNG", optimize=True)
    print(f"Saved T_SP002_FX_RainbowRibbon.png ({size}x{size}, {os.path.getsize(dst)/1024:.1f} KB)")


if __name__ == "__main__":
    resize_png("T_UnicornPig_texture_pbr_20250901.png",           "T_SP002_Color.png",     1024, "RGB")
    resize_png("T_UnicornPig_texture_pbr_20250901_normal.png",    "T_SP002_Normal.png",    1024, "RGB")
    resize_png("T_UnicornPig_texture_pbr_20250901_roughness.png", "T_SP002_Roughness.png", 1024, "L")
    resize_png("T_UnicornPig_texture_pbr_20250901_metallic.png",  "T_SP002_Metallic.png",  1024, "L")
    resize_png("T_UnicornPig_FX_MagicCircle.png",                 "T_SP002_FX_MagicCircle.png", 1024, "RGBA")
    resize_png("T_UnicornPig_FX_StarFlare.png",                   "T_SP002_FX_StarFlare.png",   512,  "RGBA")
    resize_png("T_UnicornPig_FX_HoofRipple.png",                  "T_SP002_FX_HoofRipple.png",  512,  "RGBA")
    gen_rainbow_ribbon_tex(512)
