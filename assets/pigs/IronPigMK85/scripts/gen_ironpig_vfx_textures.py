"""Generate crisp 1024x1024 transparent RGBA Stark-Tech Iron Man MK 85 VFX PNG textures
using pure numpy + Blender image writer (zero external dependency required!).

Outputs in D:\ModelPigHappyPigFarm\IronPigMK85_Special\textures_vfx\:
  1. T_SP003_FX_HoloGroundRing.png   - Concentric Stark HUD ground ring platform
  2. T_SP003_FX_HoloBackdropHUD.png  - Giant rotating Tony Stark circular HUD dial
  3. T_SP003_FX_NanoSpark.png        - Sci-fi Stark energy 4-point star flare
"""
import os
import math
import numpy as np
import bpy

OUT_DIR = r"D:\ModelPigHappyPigFarm\IronPigMK85_Special\textures_vfx"
os.makedirs(OUT_DIR, exist_ok=True)


def save_rgba_png(name, rgba):
    """Save float32 (H, W, 4) array in [0, 1] as PNG via Blender's bpy.data.images."""
    h, w, _ = rgba.shape
    path = os.path.join(OUT_DIR, name)
    img = bpy.data.images.get(name)
    if img:
        bpy.data.images.remove(img)
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    # Blender expects bottom-to-top flattened RGBA
    flat = np.clip(rgba, 0.0, 1.0).astype(np.float32).ravel()
    img.pixels.foreach_set(flat)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("Generated VFX texture:", path)


def ring_band(r, r0, width, soft=0.006):
    d = np.abs(r - r0)
    return np.clip(1.0 - np.maximum(0.0, d - width * 0.5) / soft, 0.0, 1.0)


def gen_holo_ground_ring(size=1024):
    """Concentric glowing Stark-tech ground platform ring matching top-right hero image."""
    y, x = np.mgrid[0:size, 0:size]
    nx = (x / (size - 1)) * 2.0 - 1.0
    ny = (y / (size - 1)) * 2.0 - 1.0
    r = np.hypot(nx, ny)
    ang = np.arctan2(ny, nx)  # -pi..pi
    ang_u = (ang + math.pi) / (2.0 * math.pi)  # 0..1

    alpha = np.zeros((size, size), dtype=np.float32)

    # Outer blazing neon ring + soft wide bloom halo
    alpha += ring_band(r, 0.88, 0.014, 0.010) * 1.0
    alpha += np.exp(-((r - 0.88) / 0.055) ** 2) * 0.45

    # Segmented outer HUD tech arcs (6 sleek curved bars)
    seg6 = ((ang_u * 6.0) % 1.0 < 0.72).astype(np.float32)
    alpha += ring_band(r, 0.80, 0.022, 0.008) * seg6 * 0.85

    # Fine 72-degree calibration tick ring
    ticks72 = ((ang_u * 72.0) % 1.0 < 0.40).astype(np.float32)
    alpha += ring_band(r, 0.72, 0.026, 0.005) * ticks72 * 0.72

    # Mid bright ring + 3 bold MK85 triangular-arc brackets
    alpha += ring_band(r, 0.64, 0.010, 0.008) * 0.90
    seg3 = ((ang_u * 3.0 + 0.12) % 1.0 < 0.55).astype(np.float32)
    alpha += ring_band(r, 0.55, 0.024, 0.008) * seg3 * 0.70

    # Inner reactor core ring + soft glowing blue floor disc
    alpha += ring_band(r, 0.40, 0.012, 0.008) * 0.75
    ticks24 = ((ang_u * 24.0) % 1.0 < 0.35).astype(np.float32)
    alpha += ring_band(r, 0.33, 0.020, 0.006) * ticks24 * 0.55

    # Subtle radiant floor glow fade inside platform
    alpha += np.exp(-((r - 0.62) / 0.24) ** 2) * 0.22
    alpha *= np.clip((0.98 - r) / 0.04, 0.0, 1.0)
    alpha = np.clip(alpha, 0.0, 1.0)

    # Rich electric Stark cyan with white-hot core on sharpest rings
    core = np.clip((alpha - 0.65) / 0.35, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[..., 0] = 0.05 + 0.80 * core
    rgba[..., 1] = 0.72 + 0.28 * core
    rgba[..., 2] = 1.00
    rgba[..., 3] = alpha
    save_rgba_png("T_SP003_FX_HoloGroundRing.png", rgba)


def gen_holo_backdrop_hud(size=1024):
    """Giant Tony Stark circular holographic HUD backdrop ring behind Iron Pig MK 85."""
    y, x = np.mgrid[0:size, 0:size]
    nx = (x / (size - 1)) * 2.0 - 1.0
    ny = (y / (size - 1)) * 2.0 - 1.0
    r = np.hypot(nx, ny)
    ang = np.arctan2(ny, nx)
    ang_u = (ang + math.pi) / (2.0 * math.pi)

    alpha = np.zeros((size, size), dtype=np.float32)

    # Outer sleek frame arc (broken into 4 heroic quadrants)
    q4 = ((ang_u * 4.0 + 0.06) % 1.0 < 0.78).astype(np.float32)
    alpha += ring_band(r, 0.91, 0.012, 0.006) * q4 * 0.88
    alpha += np.exp(-((r - 0.91) / 0.040) ** 2) * q4 * 0.28

    # Thick segmented JARVIS data ring (12 asymmetric tech blocks!)
    blocks12 = (np.sin(ang * 12.0) > 0.15).astype(np.float32) * (np.cos(ang * 3.0) > -0.45).astype(np.float32)
    alpha += ring_band(r, 0.82, 0.045, 0.006) * blocks12 * 0.65

    # Crisp thin circular reticle + 90 micro-degree ticks
    alpha += ring_band(r, 0.74, 0.006, 0.005) * 0.80
    ticks90 = ((ang_u * 90.0) % 1.0 < 0.32).astype(np.float32)
    alpha += ring_band(r, 0.70, 0.022, 0.004) * ticks90 * 0.70

    # Inner bold Stark targeting arcs (3 sweeping arcs)
    arc3 = ((ang_u * 3.0 + 0.25) % 1.0 < 0.42).astype(np.float32)
    alpha += ring_band(r, 0.61, 0.028, 0.006) * arc3 * 0.82
    alpha += ring_band(r, 0.56, 0.007, 0.005) * 0.55

    # Diagonal radial radar cross-spokes (subtle sci-fi lines between r=0.56 and r=0.88)
    spoke = (np.abs(np.sin(ang * 6.0)) < 0.022).astype(np.float32)
    in_band = ((r > 0.56) & (r < 0.88)).astype(np.float32)
    alpha += spoke * in_band * 0.42

    # Inner delicate ring
    alpha += ring_band(r, 0.44, 0.008, 0.006) * ((ang_u * 8.0) % 1.0 < 0.65).astype(np.float32) * 0.48
    alpha *= np.clip((0.98 - r) / 0.03, 0.0, 1.0)
    alpha = np.clip(alpha, 0.0, 1.0)

    core = np.clip((alpha - 0.68) / 0.32, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[..., 0] = 0.04 + 0.70 * core
    rgba[..., 1] = 0.68 + 0.32 * core
    rgba[..., 2] = 1.00
    rgba[..., 3] = alpha
    save_rgba_png("T_SP003_FX_HoloBackdropHUD.png", rgba)


def gen_nano_spark(size=512):
    """Crisp glowing 4-point Stark diamond energy spark."""
    y, x = np.mgrid[0:size, 0:size]
    nx = (x / (size - 1)) * 2.0 - 1.0
    ny = (y / (size - 1)) * 2.0 - 1.0
    r = np.hypot(nx, ny)

    # Sharp 4-point star + soft circular bloom core
    star = np.exp(-((np.abs(nx) * 10.0) + (np.abs(ny) * 1.8))) + np.exp(-((np.abs(ny) * 10.0) + (np.abs(nx) * 1.8)))
    core = np.exp(-(r / 0.22) ** 2)
    halo = np.exp(-(r / 0.48) ** 2) * 0.42
    alpha = np.clip(star * 0.95 + core * 0.95 + halo, 0.0, 1.0) * np.clip((0.98 - r) / 0.08, 0.0, 1.0)

    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[..., 3] = alpha
    save_rgba_png("T_SP003_FX_NanoSpark.png", rgba)


if __name__ == "__main__":
    gen_holo_ground_ring()
    gen_holo_backdrop_hud()
    gen_nano_spark()
    print("All Iron Pig MK 85 Stark VFX textures generated!")
