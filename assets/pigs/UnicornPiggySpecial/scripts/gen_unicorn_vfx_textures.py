"""Generate crisp 2048x2048 Pastel Rainbow Magic Circle, 1024x1024 Hoof Ripple, and 1024x1024 StarFlare
VFX textures matching the Special Unicorn Pig reference image.

Outputs (RGBA PNG, usable in both Blender & Roblox):
  - textures/T_UnicornPig_FX_MagicCircle.png
  - textures/T_UnicornPig_FX_HoofRipple.png
  - textures/T_UnicornPig_FX_StarFlare.png
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_TEX = r"D:\ModelPigHappyPigFarm\UnicornPiggy_Special\textures"
os.makedirs(OUT_TEX, exist_ok=True)


def pastel_rainbow_rgb(angle_01):
    """100% seamless 360-deg pastel rainbow gradient via np.interp:
    Pink -> Peach/Gold -> Mint -> Sky Cyan -> Lavender -> Pink.
    """
    a = np.mod(angle_01, 1.0).astype(np.float32)
    xp = np.array([0.00, 0.20, 0.40, 0.60, 0.80, 1.00], dtype=np.float32)
    rp = np.array([255, 255, 145, 130, 205, 255], dtype=np.float32)
    gp = np.array([150, 215, 245, 215, 158, 150], dtype=np.float32)
    bp = np.array([212, 135, 205, 255, 255, 212], dtype=np.float32)
    r = np.interp(a, xp, rp)
    g = np.interp(a, xp, gp)
    b = np.interp(a, xp, bp)
    return r, g, b


def draw_star_outline(draw, cx, cy, r_out, r_in, n_pts, rot, width, fill=255):
    pts = []
    for k in range(n_pts * 2):
        ang = rot + k * math.pi / n_pts
        rr = r_out if k % 2 == 0 else r_in
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    pts.append(pts[0])
    draw.line(pts, fill=fill, width=width, joint="curve")


def draw_crescent(draw, cx, cy, r, rot, width, fill=255):
    pts_outer = []
    pts_inner = []
    steps = 40
    for k in range(steps + 1):
        a = rot + math.radians(-135 + 270 * k / steps)
        pts_outer.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    ox = cx + r * 0.40 * math.cos(rot)
    oy = cy + r * 0.40 * math.sin(rot)
    ri = r * 0.76
    for k in range(steps, -1, -1):
        a = rot + math.radians(-108 + 216 * k / steps)
        pts_inner.append((ox + ri * math.cos(a), oy + ri * math.sin(a)))
    poly = pts_outer + pts_inner
    draw.polygon(poly, outline=fill, fill=int(fill * 0.42))
    draw.line(pts_outer, fill=fill, width=width, joint="curve")
    draw.line(pts_inner, fill=fill, width=max(3, width - 2), joint="curve")


def draw_spiral(draw, cx, cy, r_max, rot, width, fill=255):
    pts = []
    steps = 64
    for k in range(steps + 1):
        t = k / steps
        a = rot + t * 2.0 * math.pi * 1.85
        rr = r_max * (0.12 + 0.88 * t)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    draw.line(pts, fill=fill, width=width, joint="curve")


def build_magic_circle(size=2048):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    half = size * 0.5
    nx = (x - half) / half
    ny = (y - half) / half
    rad = np.sqrt(nx * nx + ny * ny)
    ang = (np.arctan2(ny, nx) / (2.0 * math.pi)) % 1.0

    # Crisp luminous rings matching reference image
    ring_outer = np.exp(-((rad - 0.865) / 0.013) ** 2)
    ring_outer_glow = np.exp(-((rad - 0.865) / 0.052) ** 2) * 0.55
    ring_mid = np.exp(-((rad - 0.665) / 0.011) ** 2)
    ring_mid_glow = np.exp(-((rad - 0.665) / 0.042) ** 2) * 0.48
    ring_inner = np.exp(-((rad - 0.49) / 0.008) ** 2) * 0.78
    ring_inner_glow = np.exp(-((rad - 0.49) / 0.036) ** 2) * 0.30

    band_glow = np.exp(-((rad - 0.765) / 0.105) ** 2) * 0.34
    center_mist = np.exp(-(rad / 0.56) ** 2) * 0.16
    edge_fade = np.clip(1.0 - np.clip((rad - 0.90) / 0.09, 0.0, 1.0), 0.0, 1.0) ** 1.5

    mask_img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask_img)
    r_rune = half * 0.765
    glyph_r = half * 0.058
    stroke = max(10, size // 190)

    # 12 glyphs (4-fold symmetry: Star -> Moon -> Swirl repeated 4x -> seamless every 90 deg!)
    for k in range(12):
        theta = k * (2.0 * math.pi / 12.0)
        gx = half + r_rune * math.cos(theta)
        gy = half + r_rune * math.sin(theta)
        kind = k % 3
        if kind == 0:
            draw_star_outline(draw, gx, gy, glyph_r * 1.05, glyph_r * 0.46, 5, theta - math.pi / 2, stroke, 255)
        elif kind == 1:
            draw_crescent(draw, gx, gy, glyph_r * 0.86, theta + math.pi * 0.35, stroke, 255)
        else:
            draw_spiral(draw, gx, gy, glyph_r * 0.84, theta, stroke, 255)

        theta_dot = theta + math.pi / 12.0
        for rr_f, dr in [(0.765, size * 0.008), (0.712, size * 0.0046), (0.818, size * 0.0046)]:
            dx = half + half * rr_f * math.cos(theta_dot)
            dy = half + half * rr_f * math.sin(theta_dot)
            draw.ellipse((dx - dr, dy - dr, dx + dr, dy + dr), fill=245)

    for k in range(12):
        theta = (k + 0.5) * (2.0 * math.pi / 12.0)
        gx = half + half * 0.578 * math.cos(theta)
        gy = half + half * 0.578 * math.sin(theta)
        draw_star_outline(draw, gx, gy, half * 0.026, half * 0.009, 4, theta, max(5, stroke // 2), 230)

    rune_sharp = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(radius=1.8)), dtype=np.float32) / 255.0
    rune_halo = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(radius=size * 0.014)), dtype=np.float32) / 255.0

    core_lines = np.clip(ring_outer + ring_mid + ring_inner + rune_sharp, 0.0, 1.0)
    soft_glow = np.clip(ring_outer_glow + ring_mid_glow + ring_inner_glow + band_glow + center_mist + rune_halo * 0.75, 0.0, 1.0)
    alpha = np.clip((core_lines * 0.98 + soft_glow * 0.85) * edge_fade, 0.0, 1.0)

    rr, gg, bb = pastel_rainbow_rgb(ang + 0.08)
    # Crisp bright pearl-white highlight along center of lines, rich pastel rainbow in halo!
    white_mix = np.clip((core_lines ** 1.4) * 0.52, 0.0, 0.65)
    r_out = rr * (1.0 - white_mix) + 255.0 * white_mix
    g_out = gg * (1.0 - white_mix) + 255.0 * white_mix
    b_out = bb * (1.0 - white_mix) + 255.0 * white_mix

    rgba = np.stack([
        np.clip(r_out, 0, 255).astype(np.uint8),
        np.clip(g_out, 0, 255).astype(np.uint8),
        np.clip(b_out, 0, 255).astype(np.uint8),
        np.clip(alpha * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    path = os.path.join(OUT_TEX, "T_UnicornPig_FX_MagicCircle.png")
    Image.fromarray(rgba, "RGBA").save(path)
    print("Saved:", path)


def build_hoof_ripple(size=1024):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    half = size * 0.5
    nx = (x - half) / half
    ny = (y - half) / half
    rad = np.sqrt(nx * nx + ny * ny)
    ang = (np.arctan2(ny, nx) / (2.0 * math.pi)) % 1.0

    r1 = np.exp(-((rad - 0.80) / 0.028) ** 2) * 0.90
    r2 = np.exp(-((rad - 0.56) / 0.022) ** 2) * 0.72
    glow = np.exp(-((rad - 0.70) / 0.16) ** 2) * 0.42 + np.exp(-(rad / 0.45) ** 2) * 0.25
    fade = np.clip(1.0 - np.clip((rad - 0.88) / 0.10, 0.0, 1.0), 0.0, 1.0) ** 1.5

    core = np.clip(r1 + r2, 0.0, 1.0)
    alpha = np.clip((core * 0.90 + glow * 0.65) * fade, 0.0, 1.0)
    rr, gg, bb = pastel_rainbow_rgb(ang + 0.35)
    wm = np.clip(core * 0.55, 0.0, 0.70)
    rgba = np.stack([
        np.clip(rr * (1 - wm) + 255 * wm, 0, 255).astype(np.uint8),
        np.clip(gg * (1 - wm) + 255 * wm, 0, 255).astype(np.uint8),
        np.clip(bb * (1 - wm) + 255 * wm, 0, 255).astype(np.uint8),
        np.clip(alpha * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    path = os.path.join(OUT_TEX, "T_UnicornPig_FX_HoofRipple.png")
    Image.fromarray(rgba, "RGBA").save(path)
    print("Saved:", path)


def build_star_flare(size=1024):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    half = size * 0.5
    nx = (x - half) / half
    ny = (y - half) / half
    rad = np.sqrt(nx * nx + ny * ny)
    ang = (np.arctan2(ny, nx) / (2.0 * math.pi)) % 1.0

    core = np.exp(-(rad / 0.12) ** 2)
    halo = np.exp(-(rad / 0.36) ** 2) * 0.60
    ray4 = np.exp(-((np.abs(nx) / 0.017) ** 1.6)) * np.exp(-((np.abs(ny) / 0.76) ** 1.35)) + \
           np.exp(-((np.abs(ny) / 0.017) ** 1.6)) * np.exp(-((np.abs(nx) / 0.76) ** 1.35))
    u = (nx + ny) * 0.7071
    v = (nx - ny) * 0.7071
    ray_diag = (np.exp(-((np.abs(u) / 0.019) ** 1.6)) * np.exp(-((np.abs(v) / 0.50) ** 1.45)) +
                np.exp(-((np.abs(v) / 0.019) ** 1.6)) * np.exp(-((np.abs(u) / 0.50) ** 1.45))) * 0.80
    prism_rays = (0.5 + 0.5 * np.cos(ang * 2.0 * math.pi * 12.0)) ** 5 * np.exp(-((rad - 0.18) / 0.34) ** 2) * 0.55

    fade = np.clip(1.0 - np.clip((rad - 0.78) / 0.20, 0.0, 1.0), 0.0, 1.0) ** 1.5
    intensity = np.clip((core * 1.3 + halo + ray4 * 1.0 + ray_diag + prism_rays) * fade, 0.0, 1.0)

    rr, gg, bb = pastel_rainbow_rgb(ang + 0.15)
    wm = np.clip(core * 0.95 + ray4 * 0.65, 0.0, 1.0)
    r_out = rr * (1.0 - wm) + 255.0 * wm
    g_out = gg * (1.0 - wm) + 250.0 * wm
    b_out = bb * (1.0 - wm) + 232.0 * wm

    rgba = np.stack([
        np.clip(r_out, 0, 255).astype(np.uint8),
        np.clip(g_out, 0, 255).astype(np.uint8),
        np.clip(b_out, 0, 255).astype(np.uint8),
        np.clip(intensity * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    path = os.path.join(OUT_TEX, "T_UnicornPig_FX_StarFlare.png")
    Image.fromarray(rgba, "RGBA").save(path)
    print("Saved:", path)


if __name__ == "__main__":
    build_magic_circle(2048)
    build_hoof_ripple(1024)
    build_star_flare(1024)
