"""Generate white (tintable) FX images for the birth reveal: soft radial glow + rotating light rays.

Usage: python -I tools/gen_birth_reveal_fx.py
Output: assets/ui/birth_reveal/upload1024/BirthReveal_SoftGlow.png, BirthReveal_LightRays.png (512x512 RGBA)
"""
import math
import os
import numpy as np
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui", "birth_reveal", "upload1024")
S = 512
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
cx = cy = (S - 1) / 2
r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (S / 2)

# Soft glow: smooth radial falloff
glow = np.clip(1 - r, 0, 1) ** 2.2
a = (glow * 255).astype(np.uint8)
img = np.dstack([np.full_like(a, 255)] * 3 + [a])
Image.fromarray(img, "RGBA").save(os.path.join(OUT, "BirthReveal_SoftGlow.png"), optimize=True)

# Light rays: 16 tapered rays, alternating widths, radial fade, slight blur
ang = np.arctan2(yy - cy, xx - cx)
rays = 16
phase = (ang / (2 * math.pi) * rays) % 1.0
width = np.where((np.floor(ang / (2 * math.pi) * rays) % 2) == 0, 0.48, 0.30)
tri = np.clip(1 - np.abs(phase - 0.5) / width, 0, 1)
fade = np.clip(1 - r, 0, 1) ** 1.3 * np.clip(r / 0.12, 0, 1)
ra = (tri ** 1.1 * fade * 235).astype(np.uint8)
rimg = Image.fromarray(np.dstack([np.full_like(ra, 255)] * 3 + [ra]), "RGBA").filter(ImageFilter.GaussianBlur(2.5))
rimg.save(os.path.join(OUT, "BirthReveal_LightRays.png"), optimize=True)
print("ok")
