"""Generate a soft 4-point gold sparkle (256px, transparent) for the Golden Berry Bush ParticleEmitter.
Run with Blender's Python (numpy + bpy):  blender -b --factory-startup --python make_sparkle.py"""
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 256
y, x = (np.mgrid[0:N, 0:N].astype(np.float32) + 0.5) / N * 2 - 1
r = np.sqrt(x * x + y * y)
ax, ay = np.abs(x), np.abs(y)
# 4-point star: thin tapering rays along the axes + smaller diagonal rays + soft core
ray = np.exp(-(ay / (0.035 + 0.11 * np.clip(1 - ax, 0, 1))) ** 2) * np.clip(1 - ax, 0, 1) ** 1.4
ray = np.maximum(ray, np.exp(-(ax / (0.035 + 0.11 * np.clip(1 - ay, 0, 1))) ** 2) * np.clip(1 - ay, 0, 1) ** 1.4)
u, v = (x + y) / np.sqrt(2), (x - y) / np.sqrt(2)
au, av = np.abs(u), np.abs(v)
diag = np.exp(-(av / (0.03 + 0.06 * np.clip(1 - au / 0.6, 0, 1))) ** 2) * np.clip(1 - au / 0.6, 0, 1) ** 1.6
diag = np.maximum(diag, np.exp(-(au / (0.03 + 0.06 * np.clip(1 - av / 0.6, 0, 1))) ** 2) * np.clip(1 - av / 0.6, 0, 1) ** 1.6)
core = np.exp(-(r / 0.16) ** 2)
glow = np.exp(-(r / 0.45) ** 2) * 0.35
a = np.clip(np.maximum.reduce([ray, diag * 0.7, core, glow]), 0, 1)
white = np.clip(core * 1.2 + ray * 0.35, 0, 1)
col = np.stack([1.0 * np.ones_like(a), 0.86 + 0.14 * white, 0.42 + 0.58 * white], -1)
img = np.concatenate([col, a[..., None]], -1).astype(np.float32)
im = bpy.data.images.new("T_GoldSparkle", N, N, alpha=True)
im.pixels.foreach_set(img.ravel())
out = os.path.join(ROOT, "export", "T_GoldSparkle.png")
im.filepath_raw = out
im.file_format = "PNG"
im.save()
print("[sparkle] wrote", out)
