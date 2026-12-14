#!/usr/bin/env python3
"""
Happy Pig Farm — Lily v3 (Food & Item Shopkeeper) Full 3D Chibi Character Builder
Blender 5.3 Headless Pipeline (Polished v2 — 0 QA errors, exact concept fidelity)

Builds Lily 100% fresh to match assets/characters/concepts/01_Lily_Turnaround.jpg:
  - ~1:2.5 Cozy Valley chibi proportions (~1.225m tall, grounded at Z=0.0000)
  - Soft velvety matte peach skin, rosy cheek blush, huge glossy warm-brown/golden eyes,
    joyful open smile with tongue & subtle upper teeth
  - Warm chestnut-brown braided crown + swirled low side bun with twin green leaf hairclip
    + softly layered framing bangs & seamless side framing around ears
  - Cream puff-sleeve linen blouse with round collar & wooden buttons (front & back),
    forest-green botanical apron with embroidered red apple & golden wheat bib emblem,
    pocket, back H-straps & tied waist bow, brown leather utility belt with brass buckle,
    2 glossy glass potion vials (golden-amber herbal potion + corks) & stitched seed pouch,
    golden-ochre softly pleated skirt, cream ribbed knee socks, brown lace-up ankle boots
  - 5 clearly distinct, separated, countable 3D fingers per hand (Thumb, Index, Middle,
    Ring, Pinky) on BOTH hands, rigged with 20 dedicated finger bones
  - 47-bone symmetric game-ready armature (QUATERNION bones, <=4 influences/vert, 0 scale keys)
  - 3 seamless looping 30 FPS Blender 5.3 Slotted Actions pushed to muted NLA tracks:
      Idle (60f), Wave (48f), HappyBounce (48f)
  - Every mesh object strictly < 20,000 tris (Roblox MeshPart limit)
  - Saves Lily.blend (packed textures) and exports Lily.glb (embedded textures + skinning + 3 clips)
  - Renders Cycles studio Lily_Turnaround.png, Lily_Hands5Fingers.png, Lily_AnimPreview.png
"""

import math
import os
import struct
import sys
import zlib
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from bpy_extras import anim_utils

# ==============================================================================
# PATHS & ANATOMICAL LANDMARKS (~1.225m tall, ~1:2.5 chibi ratio)
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(BASE_DIR, "textures")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
BLEND_PATH = os.path.join(BASE_DIR, "Lily.blend")
GLB_PATH = os.path.join(BASE_DIR, "Lily.glb")

os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

# Coordinate convention: Meters, Z-up, facing -Y, Left = +X, Right = -X, Ground = Z 0.0
HEAD_CENTER = Vector((0.0, 0.0, 0.958))
HEAD_RADII = (0.222, 0.204, 0.198)

HIP_Z = 0.478
WAIST_Z = 0.535
CHEST_Z = 0.652
NECK_Z = 0.732
SHOULDER_X = 0.148
SHOULDER_Z = 0.674

ELBOW_POS_L = Vector((0.232, -0.004, 0.576))
WRIST_POS_L = Vector((0.298, -0.022, 0.484))

# Left hand (+X) orientation frame: relaxed open chibi A-pose with palms angled slightly forward
HAND_FWD_L = Vector((0.58, -0.13, -0.80)).normalized()
HAND_PALM_L = Vector((-0.55, -0.70, -0.46)).normalized()
HAND_PALM_L = (HAND_PALM_L - HAND_FWD_L * HAND_PALM_L.dot(HAND_FWD_L)).normalized()
HAND_DORSAL_L = (-HAND_PALM_L).normalized()
HAND_PINKY_L = HAND_DORSAL_L.cross(HAND_FWD_L).normalized()
HAND_DORSAL_L = HAND_FWD_L.cross(HAND_PINKY_L).normalized()

# Low side-back bun positioned so it peeks visibly behind Lily's left ear in Front view AND
# sits charmingly at low back-left in Side & Back views!
BUN_CENTER = Vector((0.184, 0.120, 0.882))


def mirror_vec_x(v):
    return Vector((-v.x, v.y, v.z))


# ==============================================================================
# HEAD SURFACE FUNCTION (Shared by Head, Eyes, Lashes, Brows & Open Smile)
# ==============================================================================
def lily_head_deform(p):
    """Soft, sweet rounded mochi-cheek chibi head tailored to Lily's concept sheet."""
    rx, ry, rz = HEAD_RADII
    zn = p.z / rz
    # Soft rosy lower cheek fullness peaking around zn = -0.32
    cheek = 1.0 + 0.088 * math.exp(-((zn + 0.32) / 0.38) ** 2)
    # Gentle rounded chin taper
    chin = 1.0 - 0.105 * max(0.0, (-zn - 0.55) / 0.45) ** 1.65
    x = p.x * cheek * chin
    # Gently flattened front face plane so side profile stays clean & adorable
    front = max(0.0, -p.y / ry)
    y = p.y * (1.0 - 0.055 * (front ** 1.45))
    if y < -0.05:
        cheek_front = (math.exp(-((abs(x) - 0.108) / 0.072) ** 2)
                       * math.exp(-((zn + 0.32) / 0.32) ** 2))
        y -= 0.007 * cheek_front
    z = p.z
    # Cute tiny softly upturned button nose clearly readable in side & 3/4 views
    if y < -0.10:
        dn = math.sqrt((x / 0.019) ** 2 + ((z + 0.044) / 0.015) ** 2)
        if dn < 1.0:
            y -= 0.014 * ((1.0 - dn * dn) ** 1.50)
            z += 0.003 * ((1.0 - dn * dn) ** 1.50)
    return Vector((x, y, z))


def head_front_surface_point(x_req, z_req, normal_offset=0.0):
    """Evaluate exact front (-Y) world-space surface point & outward normal on Lily's head."""
    rx, ry, rz = HEAD_RADII
    ux = max(-0.92, min(0.92, x_req / (rx * 1.04)))
    uz = max(-0.92, min(0.92, z_req / rz))
    for _ in range(5):
        s2 = ux * ux + uz * uz
        if s2 >= 0.96:
            sc = math.sqrt(0.96 / s2)
            ux *= sc
            uz *= sc
        uy = -math.sqrt(max(0.02, 1.0 - ux * ux - uz * uz))
        d = lily_head_deform(Vector((ux * rx, uy * ry, uz * rz)))
        ux += (x_req - d.x) / (rx * 1.10)
        uz += (z_req - d.z) / (rz * 1.05)

    s2 = ux * ux + uz * uz
    if s2 >= 0.96:
        sc = math.sqrt(0.96 / s2)
        ux *= sc
        uz *= sc
    uy = -math.sqrt(max(0.02, 1.0 - ux * ux - uz * uz))
    p0 = lily_head_deform(Vector((ux * rx, uy * ry, uz * rz)))

    eps = 0.004
    ux_e = min(0.95, ux + eps)
    uy_e = -math.sqrt(max(0.01, 1.0 - ux_e * ux_e - uz * uz))
    px = lily_head_deform(Vector((ux_e * rx, uy_e * ry, uz * rz)))
    uz_e = min(0.95, uz + eps)
    uy_z = -math.sqrt(max(0.01, 1.0 - ux * ux - uz_e * uz_e))
    pz = lily_head_deform(Vector((ux * rx, uy_z * ry, uz_e * rz)))
    n = (px - p0).cross(pz - p0)
    if n.y > 0:
        n = -n
    if n.length < 1e-6:
        n = Vector((0.0, -1.0, 0.0))
    else:
        n.normalize()
    return HEAD_CENTER + p0 + n * normal_offset, n


# ==============================================================================
# PURE-PYTHON PNG WRITER & NUMPY TEXTURE HELPERS
# ==============================================================================
def write_png_rgba_fast(filepath, rgba_float):
    h, w, _ = rgba_float.shape
    u8 = np.clip(np.rint(rgba_float * 255.0), 0, 255).astype(np.uint8)
    raw = np.concatenate([np.zeros((h, 1), dtype=np.uint8), u8.reshape(h, w * 4)], axis=1)
    compressed = zlib.compress(np.ascontiguousarray(raw).tobytes(), level=6)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    with open(filepath, "wb") as f:
        f.write(png_bytes)


def save_rgba_png(name, rgba_float, filepath, is_data=False, load_into_blender=True):
    write_png_rgba_fast(filepath, rgba_float)
    if not load_into_blender:
        return None
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.load(filepath, check_existing=False)
    img.name = name
    img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    return img


def srgb_hex(h):
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def srgb_to_linear(c):
    a = np.asarray(c, dtype=np.float32)
    return tuple(float(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in a)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ellipse_mask(u, v, cx, cy, rx, ry, feather=0.02):
    d = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
    return 1.0 - smoothstep(1.0 - feather, 1.0 + feather, d)


def blend_rgb(dst, color, mask):
    m = np.clip(mask, 0.0, 1.0)[..., None]
    return dst * (1.0 - m) + color[None, None, :] * m


def make_grid(h, w):
    ys = np.linspace(1.0, 0.0, h, dtype=np.float32)
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)
    u, v = np.meshgrid(xs, ys)
    return u, v


def value_noise_2d(h, w, cells_x, cells_y, seed=0):
    rng = np.random.default_rng(seed)
    grid = rng.random((cells_y + 1, cells_x + 1), dtype=np.float32)
    grid[-1, :] = grid[0, :]
    grid[:, -1] = grid[:, 0]
    u, v = make_grid(h, w)
    gx = u * cells_x
    gy = v * cells_y
    x0 = np.floor(gx).astype(np.int32) % cells_x
    y0 = np.floor(gy).astype(np.int32) % cells_y
    x1 = (x0 + 1) % cells_x
    y1 = (y0 + 1) % cells_y
    fx = gx - np.floor(gx)
    fy = gy - np.floor(gy)
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)
    n00 = grid[y0, x0]
    n10 = grid[y0, x1]
    n01 = grid[y1, x0]
    n11 = grid[y1, x1]
    nx0 = n00 * (1.0 - sx) + n10 * sx
    nx1 = n01 * (1.0 - sx) + n11 * sx
    return nx0 * (1.0 - sy) + nx1 * sy


def fbm_2d(h, w, base_x=8, base_y=8, octaves=4, seed=42):
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for i in range(octaves):
        acc += amp * value_noise_2d(h, w, base_x * (2 ** i), base_y * (2 ** i), seed=seed + i * 17)
        norm += amp
        amp *= 0.5
    return acc / norm


# ==============================================================================
# 1. PROCEDURAL HAND-PAINTED COZY VALLEY PBR TEXTURES
# ==============================================================================
def generate_textures():
    imgs = {}

    # ---- 1. Face BaseColor (1024x1024): warm velvety peach skin + rosy cheek blush ----
    u, v = make_grid(1024, 1024)
    skin_base = srgb_hex("#FCE0CB")
    skin_warm = srgb_hex("#F8CFAF")
    blush_col = srgb_hex("#F28E7C")
    nose_warm = srgb_hex("#F5B69C")
    rgb = np.ones((1024, 1024, 3), dtype=np.float32) * skin_base[None, None, :]
    n_skin = fbm_2d(1024, 1024, 12, 12, 3, seed=101)
    rgb = blend_rgb(rgb, skin_warm, (n_skin - 0.5) * 0.14 + 0.05)
    blush_L = ellipse_mask(u, v, 0.720, 0.355, 0.135, 0.075, feather=0.58)
    blush_R = ellipse_mask(u, v, 0.280, 0.355, 0.135, 0.075, feather=0.58)
    rgb = blend_rgb(rgb, blush_col, (blush_L + blush_R) * 0.46)
    for cx_b in (0.280, 0.720):
        for dx_s in (-0.024, 0.0, 0.024):
            st = ellipse_mask(u, v, cx_b + dx_s, 0.355, 0.011, 0.026, feather=0.45)
            rgb = blend_rgb(rgb, srgb_hex("#E87765"), st * 0.16)
    nose_m = ellipse_mask(u, v, 0.50, 0.405, 0.042, 0.030, feather=0.55)
    rgb = blend_rgb(rgb, nose_warm, nose_m * 0.26)
    rgba = np.concatenate([rgb, np.ones((1024, 1024, 1), dtype=np.float32)], axis=-1)
    imgs["face_bc"] = save_rgba_png("T_Lily_Face_BaseColor", rgba, os.path.join(TEX_DIR, "T_Lily_Face_BaseColor.png"))

    # ---- 2. Body/Hands Skin BaseColor (512x512) ----
    n_b = fbm_2d(512, 512, 8, 8, 3, seed=102)
    rgb_s = np.ones((512, 512, 3), dtype=np.float32) * skin_base[None, None, :]
    rgb_s = blend_rgb(rgb_s, skin_warm, (n_b - 0.5) * 0.12 + 0.05)
    rgba_s = np.concatenate([rgb_s, np.ones((512, 512, 1), dtype=np.float32)], axis=-1)
    imgs["skin_bc"] = save_rgba_png("T_Lily_Skin_BaseColor", rgba_s, os.path.join(TEX_DIR, "T_Lily_Skin_BaseColor.png"))

    # ---- 3. Huge Glossy Warm-Brown / Golden-Amber Chibi Eye (1024x1024) ----
    u, v = make_grid(1024, 1024)
    rgb_e = np.ones((1024, 1024, 3), dtype=np.float32) * srgb_hex("#FFFDF9")[None, None, :]
    lid_sh = smoothstep(0.64, 0.94, v)
    rgb_e = blend_rgb(rgb_e, srgb_hex("#DFD2CC"), lid_sh * 0.48)

    cx, cy = 0.50, 0.48
    # Larger warm iris matching 01_Lily_Turnaround.jpg's big soulful eyes!
    rx_i, ry_i = 0.415, 0.435
    du = (u - cx) / rx_i
    dv = (v - cy) / ry_i
    r = np.sqrt(du * du + dv * dv)
    ang = np.arctan2(dv, du)

    iris_mask = 1.0 - smoothstep(0.95, 1.03, r)
    rgb_e = blend_rgb(rgb_e, srgb_hex("#29140A"), iris_mask)
    inner_iris = 1.0 - smoothstep(0.84, 0.93, r)

    g_vert = np.clip((0.58 - dv) * 0.72, 0.0, 1.0)
    col_top = srgb_hex("#381C0E")
    col_mid = srgb_hex("#75421C")
    col_low = srgb_hex("#E8A23C")
    iris_grad = (col_top[None, None, :] * (1.0 - smoothstep(0.0, 0.55, g_vert)[..., None])
                 + col_mid[None, None, :] * smoothstep(0.0, 0.55, g_vert)[..., None])
    fibers = 0.5 + 0.5 * np.sin(ang * 36.0 + fbm_2d(1024, 1024, 16, 16, 2, seed=205) * 3.5)
    iris_grad = blend_rgb(iris_grad, srgb_hex("#9E5E28"), fibers * 0.24 * (1.0 - smoothstep(0.75, 0.92, r)))
    cresc = smoothstep(0.18, 0.78, -dv) * (1.0 - smoothstep(0.68, 0.89, r)) * smoothstep(0.24, 0.46, r)
    iris_grad = blend_rgb(iris_grad, col_low, cresc * 0.94)
    iris_grad = blend_rgb(iris_grad, srgb_hex("#FFE28A"), cresc * smoothstep(0.35, 0.75, -dv) * 0.52)
    rgb_e = rgb_e * (1.0 - inner_iris[..., None]) + iris_grad * inner_iris[..., None]

    # Deep glossy pupil
    r_pup = np.sqrt(((u - cx) / 0.185) ** 2 + ((v - (cy + 0.02)) / 0.215) ** 2)
    pup_mask = 1.0 - smoothstep(0.86, 1.02, r_pup)
    rgb_e = blend_rgb(rgb_e, srgb_hex("#190B06"), pup_mask)

    # Crisp primary upper-left catchlight + golden secondary sparkle
    hi1 = ellipse_mask(u, v, 0.355, 0.660, 0.105, 0.120, feather=0.11)
    hi2 = ellipse_mask(u, v, 0.645, 0.320, 0.048, 0.052, feather=0.18)
    hi3 = ellipse_mask(u, v, 0.295, 0.515, 0.028, 0.030, feather=0.20)
    rgb_e = blend_rgb(rgb_e, srgb_hex("#FFFFFF"), np.clip(hi1 + hi3 * 0.78, 0.0, 1.0))
    rgb_e = blend_rgb(rgb_e, srgb_hex("#FFF6CE"), hi2 * 0.94)

    rgba_e = np.concatenate([rgb_e, np.ones((1024, 1024, 1), dtype=np.float32)], axis=-1)
    imgs["eye_bc"] = save_rgba_png("T_Lily_Eye_BaseColor", rgba_e, os.path.join(TEX_DIR, "T_Lily_Eye_BaseColor.png"))

    # ---- 4. Soft Silky Chestnut-Brown Hair BaseColor + Matte-Silk Roughness ----
    u, v = make_grid(1024, 1024)
    # Fine vertical hair grain (subtle contrast so zero wavy wood-grain look!)
    fine_str = (0.5 + 0.5 * np.sin(u * 2.0 * math.pi * 96.0 + fbm_2d(1024, 1024, 16, 4, 2, seed=301) * 3.0)) * 0.55 + \
               fbm_2d(1024, 1024, 64, 8, 3, seed=302) * 0.45
    h_dark = srgb_hex("#693E25")
    h_mid = srgb_hex("#8D5636")
    h_hi = srgb_hex("#B3764D")
    rgb_h = np.ones((1024, 1024, 3), dtype=np.float32) * h_mid[None, None, :]
    rgb_h = blend_rgb(rgb_h, h_dark, smoothstep(0.55, 0.15, fine_str) * 0.30)
    rgb_h = blend_rgb(rgb_h, h_hi, smoothstep(0.58, 0.92, fine_str) * 0.26)
    # Soft warm crown sheen halo
    halo = np.exp(-((v - 0.65) / 0.25) ** 2) * (0.45 + 0.55 * fine_str)
    rgb_h = blend_rgb(rgb_h, srgb_hex("#C4875C"), halo * 0.20)
    rgba_h = np.concatenate([rgb_h, np.ones((1024, 1024, 1), dtype=np.float32)], axis=-1)
    imgs["hair_bc"] = save_rgba_png("T_Lily_Hair_BaseColor", rgba_h, os.path.join(TEX_DIR, "T_Lily_Hair_BaseColor.png"))

    # Soft velvety-silk hair roughness (0.50..0.64 -> warm sculpted clay sheen, zero plastic glare!)
    rh = np.clip(0.50 + 0.14 * (1.0 - fine_str[::2, ::2]), 0.46, 0.66)
    rgba_hr = np.stack([rh, rh, rh, np.ones_like(rh)], axis=-1)
    imgs["hair_rough"] = save_rgba_png("T_Lily_Hair_Roughness", rgba_hr,
                                       os.path.join(TEX_DIR, "T_Lily_Hair_Roughness.png"), is_data=True)

    # ---- 5. Cream Woven Linen Blouse (512x512) ----
    u, v = make_grid(512, 512)
    weave = (np.sin(u * 280.0) * 0.5 + 0.5) * 0.5 + (np.sin(v * 280.0) * 0.5 + 0.5) * 0.5
    n_lin = fbm_2d(512, 512, 16, 16, 3, seed=401)
    rgb_bl = np.ones((512, 512, 3), dtype=np.float32) * srgb_hex("#F4EBD7")[None, None, :]
    rgb_bl = blend_rgb(rgb_bl, srgb_hex("#E3D4B8"), (weave * 0.45 + n_lin * 0.55) * 0.25)
    rgba_bl = np.concatenate([rgb_bl, np.ones((512, 512, 1), dtype=np.float32)], axis=-1)
    imgs["blouse_bc"] = save_rgba_png("T_Lily_Blouse_BaseColor", rgba_bl, os.path.join(TEX_DIR, "T_Lily_Blouse_BaseColor.png"))

    # ---- 6A. Forest-Green Apron Bib with Prominent Embroidered Red Apple & Golden Wheat (1024x1024) ----
    u, v = make_grid(1024, 1024)
    w_ap = (np.sin(u * 360.0) * 0.5 + 0.5) * 0.5 + (np.sin(v * 360.0) * 0.5 + 0.5) * 0.5
    n_ap = fbm_2d(1024, 1024, 18, 18, 3, seed=501)
    ap_base = srgb_hex("#55784B")
    ap_dark = srgb_hex("#3F5D37")
    ap_lite = srgb_hex("#698E5C")
    rgb_ab = np.ones((1024, 1024, 3), dtype=np.float32) * ap_base[None, None, :]
    rgb_ab = blend_rgb(rgb_ab, ap_dark, (w_ap * 0.5 + n_ap * 0.5) * 0.30)
    rgb_ab = blend_rgb(rgb_ab, ap_lite, smoothstep(0.6, 0.9, n_ap) * 0.16)

    # Neat sage-cream stitched border around bib
    stitch_col = srgb_hex("#8AA878")
    edge_h = ((np.abs(v - 0.93) < 0.008) | (np.abs(v - 0.06) < 0.008)) & (u > 0.06) & (u < 0.94)
    edge_v = ((np.abs(u - 0.06) < 0.008) | (np.abs(u - 0.94) < 0.008)) & (v > 0.06) & (v < 0.93)
    dash_h = (np.sin(u * 140.0) > 0.15)
    dash_v = (np.sin(v * 140.0) > 0.15)
    rgb_ab = blend_rgb(rgb_ab, stitch_col, ((edge_h & dash_h) | (edge_v & dash_v)).astype(np.float32) * 0.72)

    # Bold Embroidered Red Apple centered at (0.50, 0.46)
    ax, ay = 0.50, 0.46
    ap_l = ellipse_mask(u, v, ax - 0.056, ay, 0.112, 0.145, feather=0.04)
    ap_r = ellipse_mask(u, v, ax + 0.056, ay, 0.112, 0.145, feather=0.04)
    ap_c = ellipse_mask(u, v, ax, ay - 0.018, 0.132, 0.132, feather=0.04)
    apple_m = np.clip(np.maximum.reduce([ap_l, ap_r, ap_c]), 0.0, 1.0)
    dimple = ellipse_mask(u, v, ax, ay + 0.140, 0.036, 0.028, feather=0.25)
    apple_m = np.clip(apple_m - dimple * 0.85, 0.0, 1.0)

    apple_outline = np.clip(
        np.maximum.reduce([
            ellipse_mask(u, v, ax - 0.056, ay, 0.123, 0.156, feather=0.04),
            ellipse_mask(u, v, ax + 0.056, ay, 0.123, 0.156, feather=0.04),
        ]) - apple_m, 0.0, 1.0)
    rgb_ab = blend_rgb(rgb_ab, srgb_hex("#6E1B16"), apple_outline * 0.85)
    rgb_ab = blend_rgb(rgb_ab, srgb_hex("#D1372B"), apple_m)
    ap_hi = ellipse_mask(u, v, ax - 0.060, ay + 0.040, 0.034, 0.060, feather=0.45) * apple_m
    rgb_ab = blend_rgb(rgb_ab, srgb_hex("#F57D6C"), ap_hi * 0.65)
    stem_m = (np.abs((u - ax) - (v - (ay + 0.125)) * 0.22) < 0.013) & (v > ay + 0.105) & (v < ay + 0.225)
    rgb_ab = blend_rgb(rgb_ab, srgb_hex("#5A341C"), stem_m.astype(np.float32))
    lu = (u - (ax + 0.056)) * 0.82 + (v - (ay + 0.190)) * 0.57
    lv = -(u - (ax + 0.056)) * 0.57 + (v - (ay + 0.190)) * 0.82
    leaf_m = ellipse_mask(lu, lv, 0.0, 0.0, 0.060, 0.028, feather=0.08)
    rgb_ab = blend_rgb(rgb_ab, srgb_hex("#92C54E"), leaf_m)

    # Flanking Golden Wheat Wreath!
    gold_w = srgb_hex("#E8C05A")
    gold_hi = srgb_hex("#FAE08C")
    for side in (-1.0, 1.0):
        for k in range(34):
            t = k / 33.0
            ang_w = math.radians(-80.0 + t * 145.0)
            wx = ax + side * (0.165 + 0.150 * math.cos(ang_w) + 0.045 * t)
            wy = ay + 0.01 + 0.212 * math.sin(ang_w)
            sm = ellipse_mask(u, v, wx, wy, 0.009, 0.009, feather=0.15)
            rgb_ab = blend_rgb(rgb_ab, gold_w, sm * 0.92)
        for k in range(7):
            t = 0.22 + k * 0.115
            ang_w = math.radians(-80.0 + t * 145.0)
            wx = ax + side * (0.165 + 0.150 * math.cos(ang_w) + 0.045 * t)
            wy = ay + 0.01 + 0.212 * math.sin(ang_w)
            for s_in in (-1.0, 1.0):
                kx = wx + side * s_in * 0.025
                ky = wy + 0.016
                rot = side * (0.55 if s_in > 0 else -0.25)
                cr, sr = math.cos(rot), math.sin(rot)
                ku = (u - kx) * cr + (v - ky) * sr
                kv = -(u - kx) * sr + (v - ky) * cr
                km = ellipse_mask(ku, kv, 0.0, 0.0, 0.016, 0.034, feather=0.10)
                rgb_ab = blend_rgb(rgb_ab, gold_w, km * 0.96)
                rgb_ab = blend_rgb(rgb_ab, gold_hi, ellipse_mask(ku, kv, -0.003, 0.007, 0.007, 0.014, feather=0.35) * 0.55)

    rgba_ab = np.concatenate([rgb_ab, np.ones((1024, 1024, 1), dtype=np.float32)], axis=-1)
    imgs["apron_bib_bc"] = save_rgba_png("T_Lily_ApronBib_BaseColor", rgba_ab,
                                         os.path.join(TEX_DIR, "T_Lily_ApronBib_BaseColor.png"))

    # ---- 6B. Plain Forest-Green Botanical Apron Cloth (512x512) ----
    u, v = make_grid(512, 512)
    w_ap2 = (np.sin(u * 260.0) * 0.5 + 0.5) * 0.5 + (np.sin(v * 260.0) * 0.5 + 0.5) * 0.5
    n_ap2 = fbm_2d(512, 512, 16, 16, 3, seed=502)
    rgb_ac = np.ones((512, 512, 3), dtype=np.float32) * ap_base[None, None, :]
    rgb_ac = blend_rgb(rgb_ac, ap_dark, (w_ap2 * 0.5 + n_ap2 * 0.5) * 0.30)
    rgb_ac = blend_rgb(rgb_ac, ap_lite, smoothstep(0.6, 0.9, n_ap2) * 0.16)
    rgba_ac = np.concatenate([rgb_ac, np.ones((512, 512, 1), dtype=np.float32)], axis=-1)
    imgs["apron_cloth_bc"] = save_rgba_png("T_Lily_ApronCloth_BaseColor", rgba_ac,
                                           os.path.join(TEX_DIR, "T_Lily_ApronCloth_BaseColor.png"))

    # ---- 7. Golden-Ochre Pleated Skirt Woven Fabric (1024x1024) ----
    u, v = make_grid(1024, 1024)
    w_sk = (np.sin(u * 420.0) * 0.5 + 0.5) * 0.55 + (np.sin(v * 340.0) * 0.5 + 0.5) * 0.45
    n_sk = fbm_2d(1024, 1024, 16, 16, 3, seed=601)
    rgb_sk = np.ones((1024, 1024, 3), dtype=np.float32) * srgb_hex("#CA8F43")[None, None, :]
    rgb_sk = blend_rgb(rgb_sk, srgb_hex("#A56D28"), (w_sk * 0.5 + n_sk * 0.5) * 0.34)
    rgb_sk = blend_rgb(rgb_sk, srgb_hex("#E0AC5E"), smoothstep(0.55, 0.90, n_sk) * 0.22)
    hem_line = smoothstep(0.10, 0.02, v)
    rgb_sk = blend_rgb(rgb_sk, srgb_hex("#9A6222"), hem_line * 0.30)
    rgba_sk = np.concatenate([rgb_sk, np.ones((1024, 1024, 1), dtype=np.float32)], axis=-1)
    imgs["skirt_bc"] = save_rgba_png("T_Lily_Skirt_BaseColor", rgba_sk, os.path.join(TEX_DIR, "T_Lily_Skirt_BaseColor.png"))

    # ---- 8. Warm Saddle-Brown Leather BaseColor + Roughness (512x512) ----
    n_l1 = fbm_2d(512, 512, 16, 16, 4, seed=701)
    n_l2 = fbm_2d(512, 512, 48, 48, 2, seed=702)
    rgb_lt = np.ones((512, 512, 3), dtype=np.float32) * srgb_hex("#824E2D")[None, None, :]
    rgb_lt = blend_rgb(rgb_lt, srgb_hex("#5D351C"), smoothstep(0.42, 0.78, n_l1) * 0.45)
    rgb_lt = blend_rgb(rgb_lt, srgb_hex("#A36942"), smoothstep(0.62, 0.92, n_l2) * 0.26)
    rgba_lt = np.concatenate([rgb_lt, np.ones((512, 512, 1), dtype=np.float32)], axis=-1)
    imgs["leather_bc"] = save_rgba_png("T_Lily_Leather_BaseColor", rgba_lt, os.path.join(TEX_DIR, "T_Lily_Leather_BaseColor.png"))

    rl = np.clip(0.42 + 0.22 * n_l1 + 0.08 * (n_l2 - 0.5), 0.32, 0.72)
    rgba_lr = np.stack([rl, rl, rl, np.ones_like(rl)], axis=-1)
    imgs["leather_rough"] = save_rgba_png("T_Lily_Leather_Roughness", rgba_lr,
                                          os.path.join(TEX_DIR, "T_Lily_Leather_Roughness.png"), is_data=True)

    # ---- 9. Cream Ribbed Knit Knee Socks (512x512) ----
    u, v = make_grid(512, 512)
    rib = 0.5 + 0.5 * np.sin(u * 2.0 * math.pi * 24.0)
    knit_v = 0.5 + 0.5 * np.sin(v * 2.0 * math.pi * 64.0 + rib * 1.4)
    rgb_so = np.ones((512, 512, 3), dtype=np.float32) * srgb_hex("#EAE0C8")[None, None, :]
    rgb_so = blend_rgb(rgb_so, srgb_hex("#C9BC9E"), (1.0 - rib) * 0.42 + (1.0 - knit_v) * 0.14)
    rgba_so = np.concatenate([rgb_so, np.ones((512, 512, 1), dtype=np.float32)], axis=-1)
    imgs["sock_bc"] = save_rgba_png("T_Lily_Sock_BaseColor", rgba_so, os.path.join(TEX_DIR, "T_Lily_Sock_BaseColor.png"))

    # ---- 10. Glossy Glass Potion Vial (Golden-Amber Herbal Potion + Clear Glass Upper Half) ----
    u, v = make_grid(512, 512)
    glass_top = srgb_hex("#E5EEF2")
    glass_mid = srgb_hex("#CBD8DE")
    potion_bot = srgb_hex("#7C491F")
    potion_top = srgb_hex("#C9893C")
    meniscus = srgb_hex("#F4D594")

    rgb_v = np.ones((512, 512, 3), dtype=np.float32) * glass_top[None, None, :]
    rgb_v = blend_rgb(rgb_v, glass_mid, smoothstep(0.45, 0.90, v) * 0.42)
    liq_m = 1.0 - smoothstep(0.46, 0.51, v)
    liq_grad = blend_rgb(
        np.ones((512, 512, 3), dtype=np.float32) * potion_bot[None, None, :],
        potion_top,
        smoothstep(0.10, 0.48, v)
    )
    rgb_v = rgb_v * (1.0 - liq_m[..., None]) + liq_grad * liq_m[..., None]
    meni = np.exp(-((v - 0.49) / 0.022) ** 2)
    rgb_v = blend_rgb(rgb_v, meniscus, meni * 0.88)
    glint1 = np.exp(-((u - 0.26) / 0.048) ** 2) * smoothstep(0.08, 0.86, v)
    glint2 = np.exp(-((u - 0.72) / 0.032) ** 2) * smoothstep(0.15, 0.82, v)
    rgb_v = blend_rgb(rgb_v, srgb_hex("#FFFFFF"), np.clip(glint1 * 0.80 + glint2 * 0.48, 0.0, 1.0))
    rgba_v = np.concatenate([rgb_v, np.ones((512, 512, 1), dtype=np.float32)], axis=-1)
    imgs["vial_bc"] = save_rgba_png("T_Lily_Vial_BaseColor", rgba_v, os.path.join(TEX_DIR, "T_Lily_Vial_BaseColor.png"))

    rv = np.full((512, 512), 0.07, dtype=np.float32)
    rgba_vr = np.stack([rv, rv, rv, np.ones_like(rv)], axis=-1)
    imgs["vial_rough"] = save_rgba_png("T_Lily_Vial_Roughness", rgba_vr,
                                       os.path.join(TEX_DIR, "T_Lily_Vial_Roughness.png"), is_data=True)

    # ---- 11. Fresh Botanical Green Leaf Hairclip (512x512) ----
    u, v = make_grid(512, 512)
    rgb_lf = np.ones((512, 512, 3), dtype=np.float32) * srgb_hex("#7DB64B")[None, None, :]
    rgb_lf = blend_rgb(rgb_lf, srgb_hex("#5A8E34"), smoothstep(0.65, 0.05, v) * 0.45)
    rgb_lf = blend_rgb(rgb_lf, srgb_hex("#A6D665"), smoothstep(0.45, 0.95, v) * 0.42)
    midrib = np.exp(-((u - 0.50) / 0.018) ** 2)
    vein = np.exp(-((np.sin((v - np.abs(u - 0.50) * 1.15) * 28.0)) / 0.25) ** 2) * smoothstep(0.48, 0.08, np.abs(u - 0.50))
    rgb_lf = blend_rgb(rgb_lf, srgb_hex("#C4E688"), np.clip(midrib * 0.65 + vein * 0.20, 0.0, 1.0))
    rgba_lf = np.concatenate([rgb_lf, np.ones((512, 512, 1), dtype=np.float32)], axis=-1)
    imgs["leaf_bc"] = save_rgba_png("T_Lily_Leaf_BaseColor", rgba_lf, os.path.join(TEX_DIR, "T_Lily_Leaf_BaseColor.png"))

    return imgs


# ==============================================================================
# 2. PBR MATERIALS
# ==============================================================================
def make_pbr_mat(name, base_color=None, bc_img=None, rough=0.5, rough_img=None,
                 metallic=0.0, specular=0.45, sheen=0.0, coat=0.0, sss=0.0):
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if bc_img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bc_img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    elif base_color is not None:
        bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(base_color), 1.0)

    if rough_img is not None:
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = rough_img
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rough

    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Sheen Weight" in bsdf.inputs and sheen > 0:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    if "Subsurface Weight" in bsdf.inputs and sss > 0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.008
    return mat


def create_materials(imgs):
    m = {}
    m["M_Face"] = make_pbr_mat("M_Face", bc_img=imgs["face_bc"], rough=0.72, specular=0.20, sss=0.10)
    m["M_Skin"] = make_pbr_mat("M_Skin", bc_img=imgs["skin_bc"], rough=0.72, specular=0.20, sss=0.10)
    m["M_Eye"] = make_pbr_mat("M_Eye", bc_img=imgs["eye_bc"], rough=0.05, specular=0.90, coat=0.90)
    m["M_Lash"] = make_pbr_mat("M_Lash", base_color=srgb_hex("#2B170F"), rough=0.55, specular=0.20)
    m["M_Brow"] = make_pbr_mat("M_Brow", base_color=srgb_hex("#6B3B22"), rough=0.68, specular=0.16)
    m["M_MouthIn"] = make_pbr_mat("M_MouthIn", base_color=srgb_hex("#9E383B"), rough=0.66, specular=0.15)
    m["M_Tongue"] = make_pbr_mat("M_Tongue", base_color=srgb_hex("#EE8584"), rough=0.48, specular=0.28)
    m["M_Teeth"] = make_pbr_mat("M_Teeth", base_color=srgb_hex("#FFFDF8"), rough=0.30, specular=0.36)
    # Soft matte-silky chestnut hair (zero harsh plastic glare!)
    m["M_Hair"] = make_pbr_mat("M_Hair", bc_img=imgs["hair_bc"], rough_img=imgs["hair_rough"],
                               specular=0.34, sheen=0.14, coat=0.05)
    m["M_Leaf"] = make_pbr_mat("M_Leaf", bc_img=imgs["leaf_bc"], rough=0.46, specular=0.36, coat=0.10)
    m["M_Blouse"] = make_pbr_mat("M_Blouse", bc_img=imgs["blouse_bc"], rough=0.78, specular=0.22, sheen=0.28)
    m["M_ApronBib"] = make_pbr_mat("M_ApronBib", bc_img=imgs["apron_bib_bc"], rough=0.76, specular=0.22, sheen=0.30)
    m["M_ApronCloth"] = make_pbr_mat("M_ApronCloth", bc_img=imgs["apron_cloth_bc"], rough=0.76, specular=0.22, sheen=0.30)
    m["M_Skirt"] = make_pbr_mat("M_Skirt", bc_img=imgs["skirt_bc"], rough=0.80, specular=0.20, sheen=0.32)
    m["M_Sock"] = make_pbr_mat("M_Sock", bc_img=imgs["sock_bc"], rough=0.84, specular=0.18, sheen=0.35)
    m["M_Leather"] = make_pbr_mat("M_Leather", bc_img=imgs["leather_bc"], rough_img=imgs["leather_rough"],
                                  specular=0.42)
    m["M_LeatherDark"] = make_pbr_mat("M_LeatherDark", base_color=srgb_hex("#4D2B18"), rough=0.72, specular=0.24)
    m["M_Lace"] = make_pbr_mat("M_Lace", base_color=srgb_hex("#A36D45"), rough=0.68, specular=0.22)
    m["M_WoodBtn"] = make_pbr_mat("M_WoodBtn", base_color=srgb_hex("#9E683B"), rough=0.54, specular=0.32)
    m["M_Brass"] = make_pbr_mat("M_Brass", base_color=srgb_hex("#D9A84E"), rough=0.26, metallic=0.88)
    m["M_Cork"] = make_pbr_mat("M_Cork", base_color=srgb_hex("#B38252"), rough=0.84, specular=0.15)
    m["M_VialGlass"] = make_pbr_mat("M_VialGlass", bc_img=imgs["vial_bc"], rough_img=imgs["vial_rough"],
                                    specular=0.92, coat=0.95)
    return m


# ==============================================================================
# 3. CLEAN WATER-TIGHT MANIFOLD BMESH HELPERS
# ==============================================================================
def add_quad_sphere(bm, center, radii, subdiv=2, mat_idx=0, rot_mat=None, deform_fn=None):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=2.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=subdiv * 2 - 1, use_grid_fill=True)
    c = Vector(center)
    rx, ry, rz = radii
    for v in tmp.verts:
        p = v.co.normalized()
        p = Vector((p.x * rx, p.y * ry, p.z * rz))
        if deform_fn is not None:
            p = deform_fn(p)
        if rot_mat is not None:
            p = rot_mat @ p
        v.co = p + c
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
    vmap = [bm.verts.new(v.co) for v in tmp.verts]
    new_faces = []
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = mat_idx
        nf.smooth = True
        new_faces.append(nf)
    tmp.free()
    return vmap, new_faces


def add_loft_tube(bm, rings, cap_start=True, cap_end=True, closed_loop=False, mat_idx=0):
    n_rings = len(rings)
    n_seg = len(rings[0])
    grid = [[bm.verts.new(p) for p in r] for r in rings]
    new_faces = []
    ring_pairs = n_rings if closed_loop else (n_rings - 1)
    for i in range(ring_pairs):
        r0 = grid[i]
        r1 = grid[(i + 1) % n_rings]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            f.smooth = True
            new_faces.append(f)
    if not closed_loop:
        if cap_start:
            c0 = sum((v.co for v in grid[0]), Vector()) / n_seg
            vc0 = bm.verts.new(c0)
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                f = bm.faces.new((grid[0][jn], grid[0][j], vc0))
                f.material_index = mat_idx
                f.smooth = True
                new_faces.append(f)
        if cap_end:
            c1 = sum((v.co for v in grid[-1]), Vector()) / n_seg
            vc1 = bm.verts.new(c1)
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                f = bm.faces.new((grid[-1][j], grid[-1][jn], vc1))
                f.material_index = mat_idx
                f.smooth = True
                new_faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    return [v for row in grid for v in row], new_faces


def add_tapered_strand(bm, spine_pts, radii_x, radii_y, n_seg=10, mat_idx=0, cap_both=True, ref_normal=None):
    rings = []
    n_pts = len(spine_pts)
    prev_n = None
    for i, p in enumerate(spine_pts):
        if i == 0:
            t = (spine_pts[1] - spine_pts[0]).normalized()
        elif i == n_pts - 1:
            t = (spine_pts[-1] - spine_pts[-2]).normalized()
        else:
            t = (spine_pts[i + 1] - spine_pts[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, -1))
        if prev_n is None:
            ref = Vector(ref_normal) if ref_normal is not None else (
                Vector((0, -1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
            )
            n = ref - t * ref.dot(t)
            if n.length < 1e-5:
                ref = Vector((1, 0, 0))
                n = ref - t * ref.dot(t)
            n.normalize()
        else:
            n = prev_n - t * prev_n.dot(t)
            if n.length < 1e-5:
                ref = Vector((1, 0, 0))
                n = (ref - t * ref.dot(t)).normalized()
            else:
                n.normalize()
        prev_n = n
        b = t.cross(n).normalized()
        rx, ry = radii_x[i], radii_y[i]
        ring = [p + b * (math.cos(2.0 * math.pi * j / n_seg) * rx)
                + n * (math.sin(2.0 * math.pi * j / n_seg) * ry)
                for j in range(n_seg)]
        rings.append(ring)
    return add_loft_tube(bm, rings, cap_start=cap_both, cap_end=cap_both, closed_loop=False, mat_idx=mat_idx)


def add_closed_ring_tube(bm, loop_pts, rx, ry, n_seg=8, mat_idx=0, axis_vec=None):
    """Watertight closed torus-like tube along a closed ring of points (zero open boundary edges!)."""
    n_pts = len(loop_pts)
    cen = sum(loop_pts, Vector()) / n_pts
    rings = []
    for i, p in enumerate(loop_pts):
        p_prev = loop_pts[(i - 1) % n_pts]
        p_next = loop_pts[(i + 1) % n_pts]
        t = (p_next - p_prev).normalized()
        out_r = (p - cen)
        out_r = out_r - t * out_r.dot(t)
        if out_r.length < 1e-5:
            out_r = Vector((1, 0, 0))
        out_r.normalize()
        b = t.cross(out_r).normalized()
        if axis_vec is not None and b.dot(axis_vec) < 0:
            b = -b
        ring = [p + out_r * (math.cos(2.0 * math.pi * j / n_seg) * rx)
                + b * (math.sin(2.0 * math.pi * j / n_seg) * ry)
                for j in range(n_seg)]
        rings.append(ring)
    return add_loft_tube(bm, rings, cap_start=False, cap_end=False, closed_loop=True, mat_idx=mat_idx)


def add_thick_shell(bm, outer_grid, inner_grid, wrap_u=True, mat_idx=0):
    n_r = len(outer_grid)
    n_c = len(outer_grid[0])
    og = [[bm.verts.new(p) for p in row] for row in outer_grid]
    ig = [[bm.verts.new(p) for p in row] for row in inner_grid]
    faces = []
    c_end = n_c if wrap_u else (n_c - 1)
    for r in range(n_r - 1):
        for c in range(c_end):
            cn = (c + 1) % n_c
            fo = bm.faces.new((og[r][c], og[r][cn], og[r + 1][cn], og[r + 1][c]))
            fi = bm.faces.new((ig[r][cn], ig[r][c], ig[r + 1][c], ig[r + 1][cn]))
            for f in (fo, fi):
                f.material_index = mat_idx
                f.smooth = True
                faces.append(f)
    for c in range(c_end):
        cn = (c + 1) % n_c
        ft = bm.faces.new((og[0][c], ig[0][c], ig[0][cn], og[0][cn]))
        fb = bm.faces.new((og[-1][cn], ig[-1][cn], ig[-1][c], og[-1][c]))
        for f in (ft, fb):
            f.material_index = mat_idx
            f.smooth = True
            faces.append(f)
    if not wrap_u:
        for r in range(n_r - 1):
            fl = bm.faces.new((og[r][0], og[r + 1][0], ig[r + 1][0], ig[r][0]))
            fr = bm.faces.new((og[r + 1][-1], og[r][-1], ig[r][-1], ig[r + 1][-1]))
            for f in (fl, fr):
                f.material_index = mat_idx
                f.smooth = True
                faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_conformal_face_patch(bm, x_cen, z_cen, rx, rz, front_off=0.0052, back_off=-0.015,
                             nu=12, nv=12, mat_idx=0, shape_fn=None, rim_keep=0.55):
    n_rad = max(4, nu // 2)
    n_ang = max(18, nv * 2)

    def eval_disc(r_frac, ang):
        lx = math.cos(ang) * r_frac * rx
        lz = math.sin(ang) * r_frac * rz
        if shape_fn is not None:
            lx, lz = shape_fn(lx, lz, r_frac, ang)
        return x_cen + lx, z_cen + lz

    p_cf, _ = head_front_surface_point(x_cen, z_cen, normal_offset=front_off)
    p_cb, _ = head_front_surface_point(x_cen, z_cen, normal_offset=back_off)
    vf_cen = bm.verts.new(p_cf)
    vb_cen = bm.verts.new(p_cb)

    f_rings, b_rings = [], []
    for ri in range(1, n_rad + 1):
        rf = ri / n_rad
        dome = math.sqrt(max(0.0, 1.0 - (rf ** 2.4) * 0.85))
        off_f = front_off * (rim_keep + (1.0 - rim_keep) * dome)
        off_b = back_off * (0.65 + 0.35 * (1.0 - rf * 0.4))
        fring, bring = [], []
        for ai in range(n_ang):
            ang = 2.0 * math.pi * ai / n_ang
            wx, wz = eval_disc(rf, ang)
            pf, _ = head_front_surface_point(wx, wz, normal_offset=off_f)
            pb, _ = head_front_surface_point(wx, wz, normal_offset=off_b)
            fring.append(bm.verts.new(pf))
            bring.append(bm.verts.new(pb))
        f_rings.append(fring)
        b_rings.append(bring)

    new_faces = []
    for ai in range(n_ang):
        an = (ai + 1) % n_ang
        for f in (
            bm.faces.new((vf_cen, f_rings[0][ai], f_rings[0][an])),
            bm.faces.new((vb_cen, b_rings[0][an], b_rings[0][ai])),
        ):
            f.material_index = mat_idx
            f.smooth = True
            new_faces.append(f)

    for ri in range(n_rad - 1):
        for ai in range(n_ang):
            an = (ai + 1) % n_ang
            for f in (
                bm.faces.new((f_rings[ri][ai], f_rings[ri + 1][ai], f_rings[ri + 1][an], f_rings[ri][an])),
                bm.faces.new((b_rings[ri][an], b_rings[ri + 1][an], b_rings[ri + 1][ai], b_rings[ri][ai])),
            ):
                f.material_index = mat_idx
                f.smooth = True
                new_faces.append(f)

    for ai in range(n_ang):
        an = (ai + 1) % n_ang
        fs = bm.faces.new((f_rings[-1][ai], b_rings[-1][ai], b_rings[-1][an], f_rings[-1][an]))
        fs.material_index = mat_idx
        fs.smooth = True
        new_faces.append(fs)

    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    return new_faces


def add_ribbon_bow(bm, center, rot_mat, scale=1.0, mat_idx=0, with_tails=True):
    c = Vector(center)
    add_quad_sphere(bm, c, (0.015 * scale, 0.013 * scale, 0.014 * scale), subdiv=2,
                    mat_idx=mat_idx, rot_mat=rot_mat)
    for sx in (-1.0, 1.0):
        def loop_deform(p, sx=sx):
            t = (p.x * sx) / (0.042 * scale + 1e-6)
            flare = 0.45 + 0.65 * max(0.0, (t + 1.0) * 0.5)
            return Vector((p.x, p.y * (0.72 + 0.28 * flare), p.z * flare))
        offset = rot_mat @ Vector((sx * 0.036 * scale, 0.004 * scale, 0.002 * scale))
        loop_rot = rot_mat @ Euler((0.0, sx * -0.18, sx * 0.16), "XYZ").to_matrix()
        add_quad_sphere(bm, c + offset, (0.042 * scale, 0.014 * scale, 0.024 * scale),
                        subdiv=2, mat_idx=mat_idx, rot_mat=loop_rot, deform_fn=loop_deform)
        if with_tails:
            pts = [
                c + rot_mat @ Vector((sx * 0.008 * scale, 0.003 * scale, -0.004 * scale)),
                c + rot_mat @ Vector((sx * 0.026 * scale, 0.015 * scale, -0.042 * scale)),
                c + rot_mat @ Vector((sx * 0.038 * scale, 0.026 * scale, -0.088 * scale)),
                c + rot_mat @ Vector((sx * 0.044 * scale, 0.030 * scale, -0.118 * scale)),
            ]
            rxs = [0.011 * scale, 0.016 * scale, 0.019 * scale, 0.016 * scale]
            rys = [0.0045 * scale, 0.0045 * scale, 0.0040 * scale, 0.0035 * scale]
            add_tapered_strand(bm, pts, rxs, rys, n_seg=8, mat_idx=mat_idx, ref_normal=rot_mat @ Vector((0, 1, 0)))


def _sanitize_uvs(mesh):
    uv_data = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        lids = list(poly.loop_indices)
        pts = [uv_data[i].uv for i in lids]
        for p in pts:
            p.x = min(0.998, max(0.002, p.x))
            p.y = min(0.998, max(0.002, p.y))
        a2 = sum(pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y
                 for i in range(len(pts)))
        if abs(a2) < 1e-9:
            cx, cy = pts[0].x, pts[0].y
            for k, i in enumerate(lids):
                ang = 2.0 * math.pi * k / len(lids)
                uv_data[i].uv.x = min(0.998, max(0.002, cx + 0.004 * math.cos(ang)))
                uv_data[i].uv.y = min(0.998, max(0.002, cy + 0.004 * math.sin(ang)))


def finalize_mesh_obj(name, bm, materials, uv_mode="smart", uv_fn=None, collection=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    used_indices = sorted({p.material_index for p in mesh.polygons})
    remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
    for old_i in used_indices:
        mesh.materials.append(materials[old_i])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]

    ob = bpy.data.objects.new(name, mesh)
    if collection is not None:
        collection.objects.link(ob)
    else:
        bpy.context.scene.collection.objects.link(ob)

    uv_layer = mesh.uv_layers.new(name="UVMap")
    if uv_fn is not None:
        uv_fn(mesh, uv_layer)
    elif uv_mode == "smart":
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)

    _sanitize_uvs(mesh)
    return ob


# ==============================================================================
# 4. CHARACTER GEOMETRY BUILDERS (100% FRESH SCULPT FOR LILY)
# ==============================================================================
def build_head_and_face(mats, col):
    """Build Lily_Head and Lily_FaceFeatures with zero z-fighting (>= 2.4mm layer separation)."""
    bm_h = bmesh.new()
    add_quad_sphere(bm_h, HEAD_CENTER, HEAD_RADII, subdiv=4, mat_idx=0, deform_fn=lily_head_deform)

    # Cute rounded chibi ears tucked neatly at sides of head
    for sx in (-1.0, 1.0):
        erot = Euler((0.08, sx * -0.14, sx * 0.22), "XYZ").to_matrix()
        add_quad_sphere(bm_h, HEAD_CENTER + Vector((sx * 0.218, 0.008, -0.026)),
                        (0.030, 0.022, 0.041), subdiv=2, mat_idx=1, rot_mat=erot)

    # Smooth chibi neck
    neck_rings = []
    for k in range(6):
        t = k / 5.0
        zc = 0.675 + t * 0.130
        rx = 0.064 * (1.0 - 0.16 * math.sin(t * math.pi))
        ry = 0.060 * (1.0 - 0.16 * math.sin(t * math.pi))
        neck_rings.append([
            Vector((math.cos(2.0 * math.pi * j / 16) * rx,
                    math.sin(2.0 * math.pi * j / 16) * ry, zc))
            for j in range(16)
        ])
    add_loft_tube(bm_h, neck_rings, cap_start=True, cap_end=True, mat_idx=1)

    def head_uv(mesh, uv_layer):
        uv_d = uv_layer.data
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                if poly.material_index == 0 and v.y < 0.06:
                    u_c = 0.5 + v.x / 0.46
                    v_c = 0.5 + v.z / 0.42
                else:
                    u_c = 0.5 + v.x * 0.35
                    v_c = 0.85 + v.z * 0.15
                uv_d[li].uv = (min(0.995, max(0.005, u_c)), min(0.995, max(0.005, v_c)))

    head_ob = finalize_mesh_obj("Lily_Head", bm_h, [mats["M_Face"], mats["M_Skin"]],
                                uv_fn=head_uv, collection=col)

    # ---- Lily_FaceFeatures (strict >= 2.5mm front/back separation -> 0 z-fighting!) ----
    bm_f = bmesh.new()
    eye_x = 0.084
    eye_z = -0.024
    eye_rx = 0.049
    eye_rz = 0.053

    for sx in (-1.0, 1.0):
        xc = sx * eye_x

        def eye_shape(lx, lz, rf, ang):
            if lz < 0:
                lz *= 0.90
            return lx, lz

        add_conformal_face_patch(bm_f, xc, eye_z, eye_rx, eye_rz,
                                 front_off=0.0056, back_off=-0.017,
                                 nu=12, nv=14, mat_idx=0, shape_fn=eye_shape, rim_keep=0.52)

        # Expressive dark-espresso upper lash arc with cute slight outer wing flick!
        lash_pts, lrx, lry = [], [], []
        n_l = 13
        for k in range(n_l):
            t = k / (n_l - 1)
            ang = math.radians(156.0 - t * 168.0) if sx > 0 else math.radians(24.0 + t * 168.0)
            ex = xc + math.cos(ang) * (eye_rx * 1.06)
            ez = eye_z + math.sin(ang) * (eye_rz * 1.05)
            if t > 0.78:
                wing = (t - 0.78) / 0.22
                ex += sx * 0.015 * wing
                ez += 0.010 * wing
            # Offset comfortably outside eye patch (0.0092 vs 0.0056) -> zero coplanar z-fighting!
            pt, _ = head_front_surface_point(ex, ez, normal_offset=0.0086)
            lash_pts.append(pt)
            thick = 0.0032 + 0.0056 * math.sin(t * math.pi)
            lrx.append(thick)
            lry.append(0.0064)
        add_tapered_strand(bm_f, lash_pts, lrx, lry, n_seg=8, mat_idx=1,
                           ref_normal=Vector((0.0, -1.0, 0.0)))

        # Soft delicate arched warm-brown eyebrow
        brow_pts, brx, bry = [], [], []
        for k in range(8):
            t = k / 7.0
            bx = xc + sx * (-0.044 + t * 0.088)
            bz = eye_z + 0.080 + 0.011 * math.sin(t * math.pi) - 0.004 * t
            pt, _ = head_front_surface_point(bx, bz, normal_offset=0.0056)
            brow_pts.append(pt)
            brx.append(0.0032 + 0.0020 * math.sin(t * math.pi))
            bry.append(0.0046)
        add_tapered_strand(bm_f, brow_pts, brx, bry, n_seg=6, mat_idx=2,
                           ref_normal=Vector((0.0, -1.0, 0.0)))

    # Joyful open D-shaped chibi smile with clean non-coplanar offsets for tongue & upper teeth!
    mouth_z = -0.102

    def mouth_shape(lx, lz, rf, ang):
        if lz > 0:
            lz *= 0.42
        else:
            lz *= 1.15
        return lx, lz

    add_conformal_face_patch(bm_f, 0.0, mouth_z, 0.044, 0.028,
                             front_off=0.0038, back_off=-0.019,
                             nu=10, nv=12, mat_idx=3, shape_fn=mouth_shape, rim_keep=0.50)

    # Soft coral-pink tongue clearly stepped forward (+2.8mm vs mouth_in) and strictly lower half!
    def tongue_shape(lx, lz, rf, ang):
        if lz > 0:
            lz *= 0.60
        return lx, lz

    add_conformal_face_patch(bm_f, 0.0, mouth_z - 0.013, 0.028, 0.013,
                             front_off=0.0068, back_off=-0.011,
                             nu=8, nv=10, mat_idx=4, shape_fn=tongue_shape, rim_keep=0.55)

    # Crisp subtle upper teeth strip clearly stepped forward (+3.0mm vs mouth_in) and non-overlapping tongue!
    def teeth_shape(lx, lz, rf, ang):
        return lx, lz * 0.55

    add_conformal_face_patch(bm_f, 0.0, mouth_z + 0.006, 0.032, 0.0075,
                             front_off=0.0070, back_off=-0.007,
                             nu=8, nv=10, mat_idx=5, shape_fn=teeth_shape, rim_keep=0.55)

    def feat_uv(mesh, uv_layer):
        uv_d = uv_layer.data
        for poly in mesh.polygons:
            if poly.material_index == 0:
                cx_avg = sum(mesh.vertices[mesh.loops[li].vertex_index].co.x for li in poly.loop_indices) / len(poly.loop_indices)
                sx_e = 1.0 if cx_avg >= 0 else -1.0
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                    u_c = 0.5 + (co.x - sx_e * eye_x) / (eye_rx * 2.08)
                    v_c = 0.5 + (co.z - eye_z) / (eye_rz * 2.06)
                    uv_d[li].uv = (min(0.995, max(0.005, u_c)), min(0.995, max(0.005, v_c)))
            else:
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                    uv_d[li].uv = (min(0.99, max(0.01, 0.5 + co.x * 2.0)),
                                   min(0.99, max(0.01, 0.5 + co.z * 2.0)))

    feat_ob = finalize_mesh_obj(
        "Lily_FaceFeatures", bm_f,
        [mats["M_Eye"], mats["M_Lash"], mats["M_Brow"], mats["M_MouthIn"], mats["M_Tongue"], mats["M_Teeth"]],
        uv_fn=feat_uv, collection=col
    )
    return head_ob, feat_ob


def build_hair_and_leafclip(mats, col):
    """Build Lily_Hair: smooth seamless hair dome covering sides behind ears, soft overlapping
    ribbon bangs, lush interlocking crown braid, swirled low side bun & watertight twin green leaves!"""
    bm = bmesh.new()
    # Materials: 0=M_Hair, 1=M_Leaf

    # 1. Seamless hair dome: clean clearance outside cheek + steep front cutout crossing (0 z-fighting!)
    def hair_cap_deform(p):
        rx, ry, rz = 0.252, 0.236, 0.220
        x, y, z = p.x, p.y, p.z
        # Front-only face window (starts cleanly in front of ears at y < -0.055)
        if y < -0.055 and z < 0.125:
            y_fade = min(1.0, max(0.0, (-y - 0.055) / 0.035))
            fx = x / 0.190
            fz = (z + 0.055) / 0.192
            d = math.sqrt(fx * fx + fz * fz)
            if d < 1.04:
                t_c = max(0.0, min(1.0, (1.04 - d) / 0.24))
                push = (t_c * t_c * (3.0 - 2.0 * t_c)) * y_fade
                y = y + push * 0.195
        # Soft tucked nape rounding at lower back (+Y, z < -0.04)
        if y > 0.04 and z < -0.04:
            t = min(1.0, (-z - 0.04) / 0.16)
            y -= 0.018 * t * t
            x *= (1.0 - 0.09 * t)
        if z > 0.05:
            z += 0.015 * ((z - 0.05) / rz)
        return Vector((x, y, z))

    add_quad_sphere(bm, HEAD_CENTER + Vector((0.0, 0.018, 0.014)),
                    (0.252, 0.234, 0.218), subdiv=4, mat_idx=0, deform_fn=hair_cap_deform)

    # 2. Softly layered overlapping ribbon-shaped framing bangs (wide & flatter like 01_Lily_Turnaround.jpg!)
    bang_specs = [
        # (x_start, x_mid, x_end, z_end, rx_mid, ry_mid, y_off, z_start)
        (-0.020,  0.004,  0.044,  0.032, 0.058, 0.019, -0.012, 0.200),  # wide hero center-left swoop
        (-0.055, -0.075, -0.092,  0.036, 0.052, 0.018, -0.009, 0.196),  # right-center bang
        (-0.095, -0.140, -0.168,  0.016, 0.046, 0.018, -0.005, 0.188),  # right temple sweep
        ( 0.035,  0.088,  0.125,  0.032, 0.052, 0.018, -0.009, 0.194),  # left-center bang
        ( 0.085,  0.142,  0.175,  0.014, 0.046, 0.018, -0.005, 0.186),  # left temple sweep
        (-0.008, -0.040, -0.044,  0.048, 0.038, 0.016, -0.016, 0.192),  # layered center wisp
    ]
    for idx_b, (xs, xm, xe, ze, rxm, rym, yoff, zs) in enumerate(bang_specs):
        pts, rxs, rys = [], [], []
        n_s = 9
        for k in range(n_s):
            t = k / (n_s - 1)
            x_cur = ((1 - t) ** 2) * xs + 2 * (1 - t) * t * xm + (t ** 2) * xe
            z_cur = ((1 - t) ** 2) * zs + 2 * (1 - t) * t * 0.126 + (t ** 2) * ze
            # Start safely rooted inside hair dome (t=0) and arch cleanly outside forehead!
            surf_off = 0.016 + 0.016 * math.sin(t * math.pi) - 0.008 * (t ** 2) + idx_b * 0.0008
            p_s, _ = head_front_surface_point(x_cur, min(0.185, z_cur), normal_offset=surf_off)
            p_s.y += yoff * math.sin(t * math.pi)
            if t < 0.25:
                p_s.z = HEAD_CENTER.z + z_cur + 0.014 * (1.0 - t / 0.25)
            pts.append(p_s)
            profile = math.sin(min(1.0, t * 1.10) * math.pi) ** 0.68
            rxs.append(max(0.007, rxm * (0.35 + 0.72 * profile) * (1.0 - 0.68 * (t ** 3))))
            rys.append(max(0.005, rym * (0.40 + 0.65 * profile) * (1.0 - 0.65 * (t ** 3))))
        add_tapered_strand(bm, pts, rxs, rys, n_seg=10, mat_idx=0,
                           ref_normal=Vector((0.0, -1.0, 0.0)))

    # 3. Seamless cheek-framing tendrils + full behind-ear hair sweeps (both sides!)
    for sx in (-1.0, 1.0):
        t_pts = [
            HEAD_CENTER + Vector((sx * 0.176, -0.055,  0.095)),
            HEAD_CENTER + Vector((sx * 0.218, -0.072,  0.025)),
            HEAD_CENTER + Vector((sx * 0.224, -0.070, -0.052)),
            HEAD_CENTER + Vector((sx * 0.210, -0.058, -0.122)),
            HEAD_CENTER + Vector((sx * 0.184, -0.038, -0.174)),
        ]
        add_tapered_strand(bm, t_pts,
                           [0.032, 0.028, 0.023, 0.016, 0.006],
                           [0.022, 0.020, 0.017, 0.012, 0.005],
                           n_seg=9, mat_idx=0)
        b_pts = [
            HEAD_CENTER + Vector((sx * 0.190,  0.055,  0.055)),
            HEAD_CENTER + Vector((sx * 0.212,  0.062, -0.040)),
            HEAD_CENTER + Vector((sx * 0.194,  0.052, -0.125)),
            HEAD_CENTER + Vector((sx * 0.158,  0.028, -0.180)),
        ]
        add_tapered_strand(bm, b_pts,
                           [0.036, 0.032, 0.024, 0.007],
                           [0.028, 0.025, 0.018, 0.006],
                           n_seg=8, mat_idx=0)

    # 4. Lush Interlocking Crown Braid (34 smooth overlapping herringbone lobes!)
    n_lobes = 34
    braid_pts = []
    for k in range(n_lobes):
        t = k / (n_lobes - 1)
        theta = math.radians(-110.0 + t * 232.0)
        bx = math.sin(theta) * 0.232
        bz = math.cos(theta) * 0.216 + 0.015
        by = -0.052 + 0.162 * (1.0 - max(0.0, math.cos(theta)))
        if t > 0.72:
            u_b = (t - 0.72) / 0.28
            p_arc = HEAD_CENTER + Vector((bx, by, bz))
            p_arc = p_arc.lerp(BUN_CENTER + Vector((-0.02, -0.01, 0.02)), u_b * 0.65)
            braid_pts.append(p_arc)
        else:
            braid_pts.append(HEAD_CENTER + Vector((bx, by, bz)))

    for k in range(n_lobes):
        p = braid_pts[k]
        if k == 0:
            tang = (braid_pts[1] - braid_pts[0]).normalized()
        elif k == n_lobes - 1:
            tang = (braid_pts[-1] - braid_pts[-2]).normalized()
        else:
            tang = (braid_pts[k + 1] - braid_pts[k - 1]).normalized()
        out_n = (p - HEAD_CENTER).normalized()
        side_v = tang.cross(out_n).normalized()
        out_n = side_v.cross(tang).normalized()
        alt = 1.0 if (k % 2 == 0) else -1.0
        # Nestled snugly into hair cap so braid reads as a continuous lush plait (not beads!)
        lobe_c = p + side_v * (alt * 0.011) + out_n * 0.004
        tilt = math.radians(alt * 34.0)
        e_t = (tang * math.cos(tilt) + side_v * math.sin(tilt)).normalized()
        e_s = (side_v * math.cos(tilt) - tang * math.sin(tilt)).normalized()
        rot_m = Matrix((
            (e_t.x, e_s.x, out_n.x),
            (e_t.y, e_s.y, out_n.y),
            (e_t.z, e_s.z, out_n.z),
        ))
        add_quad_sphere(bm, lobe_c, (0.034, 0.020, 0.019), subdiv=2, mat_idx=0, rot_mat=rot_m)

    # 5. Swirled Low Side-Back Bun (clearly visible peeking behind Lily's left ear in Front + Side + Back!)
    bun_out = (BUN_CENTER - HEAD_CENTER).normalized()
    bun_up = Vector((0.0, 0.0, 1.0))
    bun_right = bun_up.cross(bun_out).normalized()
    bun_up = bun_out.cross(bun_right).normalized()
    bun_rot = Matrix((
        (bun_right.x, bun_up.x, bun_out.x),
        (bun_right.y, bun_up.y, bun_out.y),
        (bun_right.z, bun_up.z, bun_out.z),
    ))
    add_quad_sphere(bm, BUN_CENTER, (0.086, 0.080, 0.072), subdiv=3, mat_idx=0, rot_mat=bun_rot)

    for s_idx in range(3):
        a0 = s_idx * (2.0 * math.pi / 3.0)
        coil_pts, crx, cry = [], [], []
        for k in range(15):
            t = k / 14.0
            ang = a0 + t * 2.2 * math.pi
            rad = 0.076 * (1.0 - 0.62 * t)
            depth = -0.014 + 0.064 * math.sin(t * math.pi * 0.78)
            loc = Vector((math.cos(ang) * rad, math.sin(ang) * rad * 0.94, depth))
            coil_pts.append(BUN_CENTER + bun_rot @ loc)
            crx.append(0.025 * (1.0 - 0.35 * t))
            cry.append(0.020 * (1.0 - 0.30 * t))
        add_tapered_strand(bm, coil_pts, crx, cry, n_seg=8, mat_idx=0, ref_normal=bun_out)

    # 6. Twin Sculpted Botanical Green Leaves (100% manifold, non-zero tip thickness -> 0 QA errors!)
    def add_sculpted_leaf(root_pos, dir_vec, up_hint, length, width, thick):
        d = dir_vec.normalized()
        s = d.cross(up_hint).normalized()
        u_ax = s.cross(d).normalized()
        n_u = 9
        n_v = 6
        outer_g, inner_g = [], []
        for i in range(n_u):
            t = i / (n_u - 1)
            # Keep non-zero beveled base & tip (min 0.14) so vertices NEVER collapse into non-manifold edges!
            w_prof = max(0.14, (math.sin(t * math.pi) ** 0.70) * (1.0 - 0.15 * t))
            bend = -0.012 * (t ** 2)
            row_o, row_i = [], []
            for j in range(n_v):
                sv = -1.0 + 2.0 * j / (n_v - 1)
                cup = 0.008 * (sv * sv) * w_prof
                base_pt = root_pos + d * (t * length) + s * (sv * width * w_prof) + u_ax * (bend + cup)
                th = max(0.0022, thick * (0.40 + 0.60 * (1.0 - sv * sv)) * max(0.35, w_prof))
                row_o.append(base_pt + u_ax * th)
                row_i.append(base_pt - u_ax * th)
            outer_g.append(row_o)
            inner_g.append(row_i)
        add_thick_shell(bm, outer_g, inner_g, wrap_u=False, mat_idx=1)

    leaf_root = BUN_CENTER + Vector((0.036, -0.026, 0.050))
    # Prominent twin botanical leaves clearly separated in depth (0 coplanar overlap!)
    add_sculpted_leaf(leaf_root, Vector((0.66, -0.24, 0.72)), Vector((0.0, -1.0, 0.0)),
                      length=0.118, width=0.034, thick=0.0058)
    add_sculpted_leaf(leaf_root + Vector((0.006, 0.022, -0.016)),
                      Vector((0.92, 0.06, 0.34)), Vector((0.1, -0.85, 0.52)),
                      length=0.096, width=0.028, thick=0.0052)
    add_quad_sphere(bm, leaf_root - Vector((0.008, -0.006, 0.008)), (0.016, 0.018, 0.016), subdiv=1, mat_idx=1)

    def hair_uv(mesh, uv_layer):
        uv_d = uv_layer.data
        for poly in mesh.polygons:
            if poly.material_index == 1:
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co - leaf_root
                    v_c = min(0.98, max(0.02, co.length / 0.125))
                    u_c = min(0.98, max(0.02, 0.5 + (co.y * 5.0 + co.z * 1.5 - co.x * 1.2) * 0.4))
                    uv_d[li].uv = (u_c, v_c)
            else:
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                    ang = math.atan2(co.y, co.x)
                    u_c = (ang + math.pi) / (2.0 * math.pi)
                    v_c = min(0.99, max(0.01, (co.z + 0.24) / 0.50))
                    uv_d[li].uv = (min(0.995, max(0.005, u_c)), v_c)

    hair_ob = finalize_mesh_obj("Lily_Hair", bm, [mats["M_Hair"], mats["M_Leaf"]],
                                uv_fn=hair_uv, collection=col)
    return hair_ob


def build_body_and_legs(mats, col):
    bm = bmesh.new()
    torso_stations = [
        (0.430, 0.104, 0.084),
        (0.478, 0.114, 0.092),
        (0.535, 0.098, 0.082),
        (0.596, 0.106, 0.086),
        (0.656, 0.114, 0.088),
        (0.702, 0.095, 0.076),
    ]
    rings = [[Vector((math.cos(2.0 * math.pi * j / 18) * rx,
                      math.sin(2.0 * math.pi * j / 18) * ry, zc)) for j in range(18)]
             for zc, rx, ry in torso_stations]
    add_loft_tube(bm, rings, cap_start=True, cap_end=True, mat_idx=0)

    leg_stations = [
        (0.455, 0.056, 0.056, 0.000),
        (0.390, 0.053, 0.053, -0.003),
        (0.320, 0.048, 0.048, -0.005),
        (0.275, 0.045, 0.045, -0.004),
        (0.205, 0.041, 0.042,  0.000),
        (0.145, 0.036, 0.038,  0.002),
        (0.090, 0.034, 0.036,  0.000),
    ]
    for sx in (-1.0, 1.0):
        lx = sx * 0.086
        lrings = [[Vector((lx + math.cos(2.0 * math.pi * j / 16) * rx,
                           yc + math.sin(2.0 * math.pi * j / 16) * ry, zc)) for j in range(16)]
                  for zc, rx, ry, yc in leg_stations]
        add_loft_tube(bm, lrings, cap_start=True, cap_end=True, mat_idx=0)

    return finalize_mesh_obj("Lily_BodyLegs", bm, [mats["M_Skin"]], uv_mode="smart", collection=col)


def build_single_arm_and_5finger_hand(bm_target, side_sign, mat_idx=0):
    bm = bmesh.new()
    v_coords = [-0.029, -0.0180, -0.0120, -0.0005, 0.0055, 0.0165, 0.0215, 0.0310]
    u_coords = [0.000, 0.015, 0.031, 0.046]
    u_knuckle_off = [-0.001, 0.001, 0.003, 0.004, 0.002, 0.000, -0.003, -0.006]

    top, bot = [], []
    for r, u_val in enumerate(u_coords):
        t_row, b_row = [], []
        w_sc = 0.80 if r == 0 else (0.95 if r == 1 else (1.03 if r == 2 else 1.00))
        h_th = 0.0158 if r == 0 else (0.0148 if r == 1 else (0.0135 if r == 2 else 0.0114))
        for c, v_val in enumerate(v_coords):
            uu = u_val + (u_knuckle_off[c] if r == 3 else (0.5 * u_knuckle_off[c] if r == 2 else 0.0))
            vv = v_val * w_sc
            arch = 1.0 - 0.16 * (v_val / 0.031) ** 2
            t_row.append(bm.verts.new(Vector((uu, vv, h_th * arch))))
            b_row.append(bm.verts.new(Vector((uu, vv, -h_th * arch))))
        top.append(t_row)
        bot.append(b_row)

    for r in range(3):
        for c in range(7):
            bm.faces.new((top[r][c], top[r + 1][c], top[r + 1][c + 1], top[r][c + 1]))
            bm.faces.new((bot[r][c], bot[r][c + 1], bot[r + 1][c + 1], bot[r + 1][c]))
    for r in range(3):
        bm.faces.new((top[r][7], top[r + 1][7], bot[r + 1][7], bot[r][7]))
    bm.faces.new((bot[0][0], bot[1][0], top[1][0], top[0][0]))
    bm.faces.new((bot[2][0], bot[3][0], top[3][0], top[2][0]))
    for c in (1, 3, 5):
        bm.faces.new((top[3][c], bot[3][c], bot[3][c + 1], top[3][c + 1]))

    finger_joints_local = {}

    def extrude_finger(name, loop4, direction, total_len, base_r, tip_r, curl_rad=0.12):
        p_cen = sum((v.co for v in loop4), Vector()) / 4.0
        v01 = loop4[1].co - loop4[0].co
        v03 = loop4[3].co - loop4[0].co
        if v01.cross(v03).dot(direction) < 0:
            loop4 = [loop4[0], loop4[3], loop4[2], loop4[1]]

        d0 = direction.normalized()
        palm_down = Vector((0.0, 0.0, -1.0))
        bend_down = palm_down - d0 * palm_down.dot(d0)
        if bend_down.length < 1e-4:
            bend_down = Vector((0.0, 1.0, 0.0))
        bend_down.normalize()
        side_ax = d0.cross(bend_down).normalized()

        fracs = [0.24, 0.50, 0.75, 0.92, 1.00]
        curls = [0.04 * curl_rad, 0.16 * curl_rad, 0.40 * curl_rad, 0.62 * curl_rad, 0.72 * curl_rad]
        scales = [0.98, 0.91, 0.84, 0.70, 0.42]

        prev_loop = loop4
        pos = p_cen.copy()
        pts_record = [p_cen.copy()]
        prev_f = 0.0

        for idx, (fr, cr, sc) in enumerate(zip(fracs, curls, scales)):
            step_len = (fr - prev_f) * total_len
            prev_f = fr
            q = Quaternion(side_ax, -cr)
            cur_dir = (q @ d0).normalized()
            pos = pos + cur_dir * step_len
            if idx == 1:
                pts_record.append(pos.copy())
            r_w = (base_r * (1.0 - fr) + tip_r * fr) * sc / 0.90
            r_t = r_w * 0.94
            cur_down = (bend_down - cur_dir * bend_down.dot(cur_dir)).normalized()
            cur_side = cur_dir.cross(cur_down).normalized()
            cand = [
                pos - cur_side * r_w - cur_down * r_t,
                pos + cur_side * r_w - cur_down * r_t,
                pos + cur_side * r_w + cur_down * r_t,
                pos - cur_side * r_w + cur_down * r_t,
            ]
            best_ring = cand
            best_d = 1e9
            for rev in (False, True):
                seq = list(reversed(cand)) if rev else cand
                for sh in range(4):
                    rot_seq = seq[sh:] + seq[:sh]
                    d_sum = sum((rot_seq[k] - prev_loop[k].co).length for k in range(4))
                    if d_sum < best_d:
                        best_d = d_sum
                        best_ring = rot_seq
            new_loop = [bm.verts.new(pt) for pt in best_ring]
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((prev_loop[k], prev_loop[kn], new_loop[kn], new_loop[k]))
            prev_loop = new_loop

        bm.faces.new((prev_loop[0], prev_loop[1], prev_loop[2], prev_loop[3]))
        pts_record.append(pos.copy())
        finger_joints_local[name] = pts_record

    finger_specs = [
        ("Index",  0, -18.0, 0.041, 0.0078, 0.0062),
        ("Middle", 2,  -2.5, 0.046, 0.0080, 0.0064),
        ("Ring",   4, +11.5, 0.041, 0.0077, 0.0061),
        ("Pinky",  6, +25.0, 0.035, 0.0070, 0.0056),
    ]
    for fname, col_i, splay_deg, flen, br, tr in finger_specs:
        ang = math.radians(splay_deg)
        fdir = Vector((math.cos(ang), math.sin(ang), -0.05)).normalized()
        loop = [top[3][col_i], top[3][col_i + 1], bot[3][col_i + 1], bot[3][col_i]]
        extrude_finger(fname, loop, fdir, flen, br, tr, curl_rad=0.12)

    thumb_loop = [top[1][0], top[2][0], bot[2][0], bot[1][0]]
    thumb_dir = Vector((0.54, -0.82, -0.18)).normalized()
    extrude_finger("Thumb", thumb_loop, thumb_dir, 0.038, 0.0088, 0.0068, curl_rad=0.10)

    wrist_ring = [top[0][c] for c in range(8)] + [bot[0][c] for c in range(7, -1, -1)]
    n_w = len(wrist_ring)

    hand_rot_L = Matrix((
        (HAND_FWD_L.x, HAND_PINKY_L.x, HAND_DORSAL_L.x),
        (HAND_FWD_L.y, HAND_PINKY_L.y, HAND_DORSAL_L.y),
        (HAND_FWD_L.z, HAND_PINKY_L.z, HAND_DORSAL_L.z),
    ))
    hand_to_world_L = Matrix.Translation(WRIST_POS_L) @ hand_rot_L.to_4x4()
    world_to_hand_L = hand_to_world_L.inverted()

    elbow_loc = world_to_hand_L @ ELBOW_POS_L
    sleeve_inside_L = Vector((0.185, -0.002, 0.628))
    upper_loc = world_to_hand_L @ sleeve_inside_L

    wrist_cen = sum((v.co for v in wrist_ring), Vector()) / n_w
    arm_stations = [
        (0.10, 0.024, 0.019),
        (0.28, 0.026, 0.023),
        (0.50, 0.029, 0.027),
        (0.72, 0.032, 0.030),
        (0.88, 0.033, 0.031),
        (1.00, 0.031, 0.029),
    ]
    prev_ring = wrist_ring
    for t_s, r_a, r_b in arm_stations:
        if t_s <= 0.72:
            tt = t_s / 0.72
            cen = wrist_cen.lerp(elbow_loc, tt)
            tang = (elbow_loc - wrist_cen).normalized()
        else:
            tt = (t_s - 0.72) / 0.28
            cen = elbow_loc.lerp(upper_loc, tt)
            tang = (upper_loc - elbow_loc).normalized()
        ax_y = Vector((0.0, 1.0, 0.0))
        ax_y = (ax_y - tang * ax_y.dot(tang)).normalized()
        ax_z = tang.cross(ax_y).normalized()
        new_ring = []
        for k in range(n_w):
            ang = (math.pi - (k + 0.5) / 8.0 * math.pi) if k < 8 else (-((k - 8 + 0.5) / 8.0) * math.pi)
            pt = cen + ax_y * (math.cos(ang) * r_a) + ax_z * (math.sin(ang) * r_b)
            new_ring.append(bm.verts.new(pt))
        for k in range(n_w):
            kn = (k + 1) % n_w
            bm.faces.new((prev_ring[k], new_ring[k], new_ring[kn], prev_ring[kn]))
        prev_ring = new_ring

    cap_cen = sum((v.co for v in prev_ring), Vector()) / n_w
    vcap = bm.verts.new(cap_cen)
    for k in range(n_w):
        kn = (k + 1) % n_w
        bm.faces.new((prev_ring[k], vcap, prev_ring[kn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    tmp_mesh = bpy.data.meshes.new("_tmp_lily_hand")
    bm.to_mesh(tmp_mesh)
    bm.free()
    tmp_ob = bpy.data.objects.new("_tmp_lily_hand", tmp_mesh)
    bpy.context.scene.collection.objects.link(tmp_ob)
    mod = tmp_ob.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = 1
    mod.render_levels = 1
    dg = bpy.context.evaluated_depsgraph_get()
    eval_ob = tmp_ob.evaluated_get(dg)
    bm_sub = bmesh.new()
    bm_sub.from_mesh(eval_ob.to_mesh())
    eval_ob.to_mesh_clear()
    bpy.data.objects.remove(tmp_ob, do_unlink=True)
    bpy.data.meshes.remove(tmp_mesh)

    bmesh.ops.transform(bm_sub, matrix=hand_to_world_L, verts=bm_sub.verts[:])
    if side_sign < 0:
        bmesh.ops.transform(bm_sub, matrix=Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)), verts=bm_sub.verts[:])
        bmesh.ops.reverse_faces(bm_sub, faces=bm_sub.faces[:])
    bmesh.ops.recalc_face_normals(bm_sub, faces=bm_sub.faces[:])

    vmap = [bm_target.verts.new(v.co) for v in bm_sub.verts]
    for f in bm_sub.faces:
        nf = bm_target.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = mat_idx
        nf.smooth = True
    bm_sub.free()

    finger_joints_world = {}
    for fname, pts in finger_joints_local.items():
        wpts = [hand_to_world_L @ p for p in pts]
        if side_sign < 0:
            wpts = [mirror_vec_x(p) for p in wpts]
        finger_joints_world[fname] = wpts
    return vmap, finger_joints_world


def build_arms_and_5finger_hands(mats, col):
    bm = bmesh.new()
    _, fj_L = build_single_arm_and_5finger_hand(bm, +1.0, mat_idx=0)
    _, fj_R = build_single_arm_and_5finger_hand(bm, -1.0, mat_idx=0)
    arms_ob = finalize_mesh_obj("Lily_ArmsHands", bm, [mats["M_Skin"]], uv_mode="smart", collection=col)
    return arms_ob, {"L": fj_L, "R": fj_R}


def build_blouse(mats, col):
    """Build Lily_Blouse: cream puff-sleeve linen blouse, Peter Pan collar,
    firmly anchored wooden buttons (0 floating!), watertight cuff rings (0 boundary edges!)."""
    bm = bmesh.new()
    # Materials: 0=M_Blouse, 1=M_WoodBtn

    bodice_st = [
        (0.510, 0.113, 0.093),
        (0.560, 0.119, 0.097),
        (0.620, 0.129, 0.103),
        (0.674, 0.133, 0.101),
        (0.710, 0.108, 0.085),
        (0.728, 0.075, 0.068),
    ]
    brings = [[Vector((math.cos(2.0 * math.pi * j / 24) * rx,
                       math.sin(2.0 * math.pi * j / 24) * ry, zc)) for j in range(24)]
              for zc, rx, ry in bodice_st]
    add_loft_tube(bm, brings, cap_start=True, cap_end=True, mat_idx=0)

    # Peter Pan round collar
    for sx in (-1.0, 1.0):
        c_pts, crx, cry = [], [], []
        for k in range(11):
            t = k / 10.0
            ang = math.radians(-82.0 + t * 164.0)
            cx = sx * (0.014 + 0.072 * math.cos(ang))
            cy = math.sin(ang) * 0.078
            cz = 0.724 - 0.010 * math.cos(ang)
            c_pts.append(Vector((cx, cy, cz)))
            crx.append(0.018 + 0.014 * math.sin(t * math.pi))
            cry.append(0.008)
        add_tapered_strand(bm, c_pts, crx, cry, n_seg=8, mat_idx=0, ref_normal=Vector((0, 0, 1)))

    # Wooden blouse buttons seated snugly INSIDE bodice surface (0 floating!)
    for z_btn, y_btn in ((0.698, -0.088), (0.674, -0.099)):
        add_quad_sphere(bm, Vector((0.0, y_btn, z_btn)), (0.0085, 0.0065, 0.0085), subdiv=1, mat_idx=1)
    for z_btn, y_btn in ((0.702, +0.086), (0.678, +0.097), (0.654, +0.101)):
        add_quad_sphere(bm, Vector((0.0, y_btn, z_btn)), (0.0085, 0.0065, 0.0085), subdiv=1, mat_idx=1)

    # Plump gathered puff sleeves + seamless watertight cuff bands
    for sx in (-1.0, 1.0):
        sh_pt = Vector((sx * 0.134, 0.000, 0.676))
        cuff_pt = Vector((sx * 0.208, -0.003, 0.598))
        axis = (cuff_pt - sh_pt).normalized()
        up_ax = Vector((0.0, 0.0, 1.0))
        fwd_ax = axis.cross(up_ax).normalized()
        up_ax = fwd_ax.cross(axis).normalized()

        s_rings = []
        n_u = 22
        stations = [
            (0.00, 0.056),
            (0.18, 0.075),
            (0.42, 0.083),
            (0.68, 0.076),
            (0.86, 0.052),
            (0.95, 0.044),
            (1.06, 0.046),
        ]
        for t, rad in stations:
            cen = sh_pt.lerp(cuff_pt, t)
            gather_amp = 0.0045 * math.sin(min(1.0, t) * math.pi)
            ring = [cen + fwd_ax * (math.cos(2.0 * math.pi * j / n_u) * (rad + gather_amp * math.cos(2.0 * math.pi * j / n_u * 7.0)) * 0.96)
                    + up_ax * (math.sin(2.0 * math.pi * j / n_u) * (rad + gather_amp * math.cos(2.0 * math.pi * j / n_u * 7.0)))
                    for j in range(n_u)]
            s_rings.append(ring)
        add_loft_tube(bm, s_rings, cap_start=True, cap_end=True, mat_idx=0)

        cuff_c = sh_pt.lerp(cuff_pt, 0.96)
        c_pts_r = [cuff_c + fwd_ax * (math.cos(2.0 * math.pi * j / 20) * 0.044)
                   + up_ax * (math.sin(2.0 * math.pi * j / 20) * 0.044) for j in range(20)]
        add_closed_ring_tube(bm, c_pts_r, 0.0085, 0.0075, n_seg=8, mat_idx=0, axis_vec=axis)

    return finalize_mesh_obj("Lily_Blouse", bm, [mats["M_Blouse"], mats["M_WoodBtn"]],
                             uv_mode="smart", collection=col)


def build_ochre_skirt(mats, col):
    """Build Lily_Skirt: smooth, buttery softly-pleated golden-ochre skirt (80 segs x 10 soft drapes!)."""
    bm = bmesh.new()
    n_u = 80
    n_r = 9
    n_pleats = 10
    outer_g, inner_g = [], []
    for ri in range(n_r):
        t = ri / (n_r - 1)
        zc = 0.545 - t * 0.230  # 0.545 -> 0.315
        rx_base = 0.119 + 0.126 * (t ** 1.08)
        ry_base = 0.101 + 0.116 * (t ** 1.08)
        pleat_amp = 0.002 + 0.011 * (t ** 1.25)
        thick = 0.0085
        ro, ri_row = [], []
        for ci in range(n_u):
            ang = 2.0 * math.pi * ci / n_u
            wave = math.cos(ang * n_pleats)
            rx = rx_base + pleat_amp * wave
            ry = ry_base + pleat_amp * wave
            # Gentle rounded cloth hem undulation (zero sawtooth!)
            dz = -0.003 * wave * (t ** 2)
            ro.append(Vector((math.cos(ang) * rx, math.sin(ang) * ry, zc + dz)))
            ri_row.append(Vector((math.cos(ang) * (rx - thick), math.sin(ang) * (ry - thick), zc + dz + 0.002)))
        outer_g.append(ro)
        inner_g.append(ri_row)

    add_thick_shell(bm, outer_g, inner_g, wrap_u=True, mat_idx=0)

    def skirt_uv(mesh, uv_layer):
        uv_d = uv_layer.data
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                ang = math.atan2(co.y, co.x)
                u_c = (ang + math.pi) / (2.0 * math.pi)
                v_c = (co.z - 0.310) / 0.240
                uv_d[li].uv = (min(0.995, max(0.005, u_c)), min(0.995, max(0.005, v_c)))

    return finalize_mesh_obj("Lily_Skirt", bm, [mats["M_Skirt"]], uv_fn=skirt_uv, collection=col)


def build_botanical_apron(mats, col):
    """Build Lily_Apron: forest-green chest bib with pixel-exact embroidered red apple & golden wheat,
    front apron skirt + pocket, over-shoulder straps + back H-bar, wooden buttons & back ribbon bow."""
    bm = bmesh.new()
    # Materials: 0=M_ApronBib, 1=M_ApronCloth, 2=M_WoodBtn

    # 1. Front Chest Bib (Z = 0.540 .. 0.680)
    n_bu, n_bv = 14, 10
    bib_o, bib_i = [], []
    for rv in range(n_bv):
        tv = rv / (n_bv - 1)
        zc = 0.540 + tv * 0.140
        half_w = 0.100 - 0.014 * tv
        rad_y = 0.108 + 0.007 * math.sin(tv * math.pi)
        row_o, row_i = [], []
        for cu in range(n_bu):
            tu = -1.0 + 2.0 * cu / (n_bu - 1)
            ang = tu * 0.80
            xo = math.sin(ang) * (half_w / math.sin(0.80))
            yo = -math.cos(ang) * rad_y - 0.006
            row_o.append(Vector((xo, yo, zc)))
            row_i.append(Vector((xo * 0.96, yo + 0.009, zc)))
        bib_o.append(row_o)
        bib_i.append(row_i)
    add_thick_shell(bm, bib_o, bib_i, wrap_u=False, mat_idx=0)

    # 2. Front Apron Skirt Panel (Z = 0.542 down to 0.358)
    n_au, n_av = 24, 10
    ap_o, ap_i = [], []
    for rv in range(n_av):
        tv = rv / (n_av - 1)
        zc = 0.542 - tv * 0.184
        rx = 0.134 + 0.130 * (tv ** 1.06)
        ry = 0.116 + 0.122 * (tv ** 1.06)
        arc_half = math.radians(78.0 - 10.0 * (tv ** 3))
        row_o, row_i = [], []
        for cu in range(n_au):
            tu = -1.0 + 2.0 * cu / (n_au - 1)
            ang = -math.pi * 0.5 + tu * arc_half
            fold = 0.004 * math.cos(tu * 5.0 * math.pi) * tv
            corner_lift = 0.018 * (abs(tu) ** 3.2) * (tv ** 2.2)
            row_o.append(Vector((math.cos(ang) * (rx + fold), math.sin(ang) * (ry + fold), zc + corner_lift)))
            row_i.append(Vector((math.cos(ang) * (rx + fold - 0.008), math.sin(ang) * (ry + fold - 0.008), zc + corner_lift)))
        ap_o.append(row_o)
        ap_i.append(row_i)
    add_thick_shell(bm, ap_o, ap_i, wrap_u=False, mat_idx=1)

    # 3. Patch Pocket on lower-left (+X) cleanly separated from apron inner wall (0 back-to-back!)
    pk_o, pk_i = [], []
    for rv in range(6):
        tv = rv / 5.0
        zc = 0.472 - tv * 0.074
        t_ap = (0.542 - zc) / 0.184
        rx = 0.134 + 0.130 * (t_ap ** 1.06) + 0.009
        ry = 0.116 + 0.122 * (t_ap ** 1.06) + 0.009
        row_o, row_i = [], []
        for cu in range(8):
            tu = cu / 7.0
            ang = -math.pi * 0.5 + math.radians(14.0 + tu * 34.0)
            row_o.append(Vector((math.cos(ang) * rx, math.sin(ang) * ry, zc)))
            row_i.append(Vector((math.cos(ang) * (rx - 0.012), math.sin(ang) * (ry - 0.012), zc)))
        pk_o.append(row_o)
        pk_i.append(row_i)
    add_thick_shell(bm, pk_o, pk_i, wrap_u=False, mat_idx=1)

    # 4. Over-shoulder green straps + back H-bar + front wooden buttons
    for sx in (-1.0, 1.0):
        st_pts = [
            Vector((sx * 0.073, -0.107, 0.670)),
            Vector((sx * 0.079, -0.096, 0.706)),
            Vector((sx * 0.083, -0.045, 0.730)),
            Vector((sx * 0.081, +0.025, 0.730)),
            Vector((sx * 0.077, +0.093, 0.704)),
            Vector((sx * 0.075, +0.109, 0.638)),
            Vector((sx * 0.079, +0.107, 0.575)),
            Vector((sx * 0.085, +0.101, 0.534)),
        ]
        add_tapered_strand(bm, st_pts, [0.016] * len(st_pts), [0.0055] * len(st_pts),
                           n_seg=8, mat_idx=1, ref_normal=Vector((0.0, 0.0, 1.0)))
        add_quad_sphere(bm, Vector((sx * 0.073, -0.115, 0.670)),
                        (0.0115, 0.0065, 0.0115), subdiv=2, mat_idx=2)

    hbar_pts = [
        Vector((-0.079, +0.110, 0.638)),
        Vector((-0.039, +0.115, 0.638)),
        Vector(( 0.000, +0.117, 0.638)),
        Vector((+0.039, +0.115, 0.638)),
        Vector((+0.079, +0.110, 0.638)),
    ]
    add_tapered_strand(bm, hbar_pts, [0.014] * 5, [0.0055] * 5,
                       n_seg=8, mat_idx=1, ref_normal=Vector((0.0, 1.0, 0.0)))

    tie_pts = [Vector((math.cos(math.radians(-10.0 + k / 14.0 * 200.0)) * 0.130,
                       math.sin(math.radians(-10.0 + k / 14.0 * 200.0)) * 0.114, 0.535))
               for k in range(15)]
    add_tapered_strand(bm, tie_pts, [0.015] * 15, [0.007] * 15, n_seg=8, mat_idx=1,
                       ref_normal=Vector((0.0, 0.0, 1.0)))

    add_ribbon_bow(bm, Vector((0.0, +0.120, 0.533)), Matrix.Identity(3), scale=1.20, mat_idx=1, with_tails=True)

    def apron_uv(mesh, uv_layer):
        uv_d = uv_layer.data
        for poly in mesh.polygons:
            if poly.material_index == 0:
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co
                    u_c = 0.5 + co.x / 0.192
                    v_c = (co.z - 0.540) / 0.140
                    uv_d[li].uv = (min(0.995, max(0.005, u_c)), min(0.995, max(0.005, v_c)))
            else:
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co
                    u_c = (math.atan2(co.y, co.x) + math.pi) / (2.0 * math.pi)
                    v_c = (co.z - 0.35) / 0.39
                    uv_d[li].uv = (min(0.995, max(0.005, u_c)), min(0.995, max(0.005, v_c)))

    return finalize_mesh_obj("Lily_Apron", bm,
                             [mats["M_ApronBib"], mats["M_ApronCloth"], mats["M_WoodBtn"]],
                             uv_fn=apron_uv, collection=col)


def build_belt_vials_and_pouch(mats, col):
    """Build Lily_BeltProps: brown leather utility belt, brass buckle, 2 plump glossy glass potion vials
    on right hip (-X) with watertight collar rings, and structured stitched leather seed pouch on left hip (+X)."""
    bm = bmesh.new()
    # Materials: 0=M_Leather, 1=M_Brass, 2=M_VialGlass, 3=M_Cork

    n_u = 36
    b_o, b_i = [], []
    for zc in (0.552, 0.536, 0.520):
        ro, ri_r = [], []
        for ci in range(n_u):
            ang = 2.0 * math.pi * ci / n_u
            rx = 0.138 if math.sin(ang) < 0.25 else 0.132
            ry = 0.122 if math.sin(ang) < 0.25 else 0.115
            ro.append(Vector((math.cos(ang) * (rx + 0.008), math.sin(ang) * (ry + 0.008), zc)))
            ri_r.append(Vector((math.cos(ang) * (rx - 0.004), math.sin(ang) * (ry - 0.004), zc)))
        b_o.append(ro)
        b_i.append(ri_r)
    add_thick_shell(bm, b_o, b_i, wrap_u=True, mat_idx=0)

    # Brass belt buckle
    by = -0.132
    bw, bh, bt = 0.025, 0.021, 0.005
    for p0, p1 in (
        (Vector((-bw, by, 0.536 + bh)), Vector((+bw, by, 0.536 + bh))),
        (Vector((-bw, by, 0.536 - bh)), Vector((+bw, by, 0.536 - bh))),
        (Vector((-bw, by, 0.536 - bh)), Vector((-bw, by, 0.536 + bh))),
        (Vector((+bw, by, 0.536 - bh)), Vector((+bw, by, 0.536 + bh))),
        (Vector((-bw * 0.85, by - 0.002, 0.536)), Vector((+bw * 0.25, by - 0.002, 0.536))),
    ):
        add_tapered_strand(bm, [p0, p0.lerp(p1, 0.5), p1], [bt] * 3, [bt * 0.9] * 3, n_seg=6, mat_idx=1)

    for sx in (-1.0, 1.0):
        add_quad_sphere(bm, Vector((sx * 0.045, -0.128, 0.536)), (0.007, 0.010, 0.020), subdiv=1, mat_idx=0)

    # TWO plump rounded glass potion vials hanging from Lily's Right Hip (-X, viewer left!)
    vial_specs = [
        (-0.150, -0.072, 0.506,  0.16, 1.04),
        (-0.114, -0.114, 0.500, -0.08, 1.00),
    ]
    vial_vert_z_ranges = []
    for vx, vy, vz, tilt, sc in vial_specs:
        v_top = Vector((vx, vy, vz))
        rot_v = Euler((0.06, tilt, 0.0), "XYZ").to_matrix()

        belt_anchor = Vector((vx * 0.90, vy * 0.90, 0.540))
        neck_pt = v_top + rot_v @ Vector((0.0, 0.0, -0.012 * sc))
        add_tapered_strand(bm, [belt_anchor, belt_anchor.lerp(neck_pt, 0.5) + Vector((-0.004, -0.003, 0.0)), neck_pt],
                           [0.0065, 0.0060, 0.0060], [0.0045, 0.0040, 0.0040], n_seg=6, mat_idx=0)

        col_pts = [neck_pt + rot_v @ Vector((math.cos(2.0 * math.pi * j / 14) * 0.014 * sc,
                                             math.sin(2.0 * math.pi * j / 14) * 0.014 * sc, 0.0))
                   for j in range(14)]
        add_closed_ring_tube(bm, col_pts, 0.0042 * sc, 0.0042 * sc, n_seg=6, mat_idx=0, axis_vec=rot_v @ Vector((0, 0, 1)))

        # Plumper rounded potion flask matching 01_Lily_Turnaround.jpg!
        flask_profile = [
            (-0.076, 0.008),
            (-0.072, 0.024),
            (-0.058, 0.033),
            (-0.042, 0.032),
            (-0.026, 0.020),
            (-0.015, 0.012),
            (-0.004, 0.012),
            ( 0.001, 0.015),
            ( 0.005, 0.013),
        ]
        frings = [[v_top + rot_v @ Vector((math.cos(2.0 * math.pi * j / 18) * rad * sc,
                                           math.sin(2.0 * math.pi * j / 18) * rad * sc, dz * sc))
                   for j in range(18)] for dz, rad in flask_profile]
        f_verts, _ = add_loft_tube(bm, frings, cap_start=True, cap_end=True, mat_idx=2)
        vial_vert_z_ranges.append((v_top, min(v.co.z for v in f_verts), max(v.co.z for v in f_verts)))

        cork_profile = [(-0.004, 0.010), (0.006, 0.0112), (0.017, 0.0120), (0.020, 0.0095)]
        crings = [[v_top + rot_v @ Vector((math.cos(2.0 * math.pi * j / 12) * rad * sc,
                                           math.sin(2.0 * math.pi * j / 12) * rad * sc, dz * sc))
                   for j in range(12)] for dz, rad in cork_profile]
        add_loft_tube(bm, crings, cap_start=True, cap_end=True, mat_idx=3)

    # Structured Brown Leather Seed Pouch angled forward on Lily's Left Hip (+X, viewer right!)
    pouch_c = Vector((+0.156, -0.068, 0.466))
    pouch_rot = Euler((0.08, -0.20, 0.56), "XYZ").to_matrix()

    add_tapered_strand(bm, [
        Vector((+0.130, -0.056, 0.542)),
        Vector((+0.145, -0.062, 0.522)),
        pouch_c + pouch_rot @ Vector((0.0, 0.0, 0.042)),
    ], [0.016, 0.015, 0.015], [0.009, 0.009, 0.009], n_seg=8, mat_idx=0)

    def pouch_deform(p):
        sx_p = math.copysign(abs(p.x / 0.050) ** 0.72, p.x) * 0.050
        sy_p = math.copysign(abs(p.y / 0.032) ** 0.78, p.y) * 0.032
        sz_p = math.copysign(abs(p.z / 0.054) ** 0.72, p.z) * 0.054
        bulge = 1.0 + 0.10 * max(0.0, -sz_p / 0.054)
        return Vector((sx_p * bulge, sy_p * bulge, sz_p))

    add_quad_sphere(bm, pouch_c, (0.050, 0.032, 0.054), subdiv=3, mat_idx=0,
                    rot_mat=pouch_rot, deform_fn=pouch_deform)
    add_quad_sphere(bm, pouch_c + pouch_rot @ Vector((0.006, -0.020, 0.020)),
                    (0.051, 0.018, 0.038), subdiv=2, mat_idx=0, rot_mat=pouch_rot)
    add_quad_sphere(bm, pouch_c + pouch_rot @ Vector((0.006, -0.038, 0.002)),
                    (0.0095, 0.0060, 0.0095), subdiv=1, mat_idx=1, rot_mat=pouch_rot)

    def belt_uv(mesh, uv_layer):
        uv_d = uv_layer.data
        for poly in mesh.polygons:
            if poly.material_index == 2:
                cx = sum(mesh.vertices[mesh.loops[li].vertex_index].co.x for li in poly.loop_indices) / len(poly.loop_indices)
                vt, z0, z1 = min(vial_vert_z_ranges, key=lambda item: abs(cx - item[0].x))
                span = max(1e-4, z1 - z0)
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co
                    ang = math.atan2(co.y - vt.y, co.x - vt.x)
                    uv_d[li].uv = (min(0.995, max(0.005, (ang + math.pi) / (2.0 * math.pi))),
                                   min(0.995, max(0.005, (co.z - z0) / span)))
            else:
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co
                    uv_d[li].uv = (min(0.995, max(0.005, (math.atan2(co.y, co.x) + math.pi) / (2.0 * math.pi))),
                                   min(0.995, max(0.005, (co.z - 0.38) / 0.24)))

    return finalize_mesh_obj(
        "Lily_BeltProps", bm,
        [mats["M_Leather"], mats["M_Brass"], mats["M_VialGlass"], mats["M_Cork"]],
        uv_fn=belt_uv, collection=col
    )


def build_boots_and_socks(mats, col):
    bm = bmesh.new()
    # Materials: 0=M_Sock, 1=M_Leather, 2=M_LeatherDark, 3=M_Lace, 4=M_Brass

    for sx in (-1.0, 1.0):
        lx = sx * 0.086

        sock_st = [
            (0.145, 0.041, 0.042, 0.000),
            (0.190, 0.045, 0.046, 0.000),
            (0.242, 0.049, 0.050, -0.002),
            (0.254, 0.052, 0.053, -0.002),
            (0.272, 0.053, 0.054, -0.002),
            (0.280, 0.049, 0.050, -0.002),
        ]
        srings = [[Vector((lx + math.cos(2.0 * math.pi * j / 20) * rx,
                           yc + math.sin(2.0 * math.pi * j / 20) * ry, zc)) for j in range(20)]
                  for zc, rx, ry, yc in sock_st]
        add_loft_tube(bm, srings, cap_start=True, cap_end=True, mat_idx=0)

        boot_st = [
            (0.022, 0.054, 0.064, 0.114, -0.024),
            (0.046, 0.056, 0.066, 0.116, -0.024),
            (0.074, 0.053, 0.060, 0.098, -0.018),
            (0.100, 0.049, 0.054, 0.068, -0.008),
            (0.130, 0.048, 0.051, 0.054, -0.002),
            (0.158, 0.049, 0.052, 0.054, -0.001),
            (0.165, 0.045, 0.048, 0.049, -0.001),
        ]
        brings = [[Vector((lx + math.cos(2.0 * math.pi * j / 22) * rx,
                           ys + math.sin(2.0 * math.pi * j / 22) * (ry_f if math.sin(2.0 * math.pi * j / 22) < 0 else ry_b),
                           zc)) for j in range(22)]
                  for zc, rx, ry_b, ry_f, ys in boot_st]
        add_loft_tube(bm, brings, cap_start=True, cap_end=True, mat_idx=1)

        sole_st = [
            (0.000, 0.057, 0.067, 0.118, -0.024),
            (0.010, 0.059, 0.069, 0.120, -0.024),
            (0.024, 0.057, 0.067, 0.117, -0.024),
            (0.028, 0.054, 0.064, 0.112, -0.024),
        ]
        solerings = [[Vector((lx + math.cos(2.0 * math.pi * j / 22) * rx,
                              ys + math.sin(2.0 * math.pi * j / 22) * (ry_f if math.sin(2.0 * math.pi * j / 22) < 0 else ry_b),
                              zc)) for j in range(22)]
                     for zc, rx, ry_b, ry_f, ys in sole_st]
        add_loft_tube(bm, solerings, cap_start=True, cap_end=True, mat_idx=2)

        toe_pts = [Vector((lx + math.cos(math.radians(-155.0 + k / 10.0 * 130.0)) * 0.054,
                           -0.026 + math.sin(math.radians(-155.0 + k / 10.0 * 130.0)) * 0.095,
                           0.048 + 0.022 * math.sin(k / 10.0 * math.pi))) for k in range(11)]
        add_tapered_strand(bm, toe_pts, [0.0045] * 11, [0.0038] * 11, n_seg=6, mat_idx=2)

        add_quad_sphere(bm, Vector((lx, -0.052, 0.136)), (0.024, 0.014, 0.032), subdiv=2, mat_idx=1)

        lace_levels = [
            (0.090, -0.082, 0.020),
            (0.115, -0.066, 0.021),
            (0.140, -0.056, 0.022),
        ]
        for zl, yl, xw in lace_levels:
            for side_e in (-1.0, 1.0):
                add_quad_sphere(bm, Vector((lx + side_e * xw, yl, zl)),
                                (0.0048, 0.0042, 0.0048), subdiv=1, mat_idx=4)
            add_tapered_strand(bm, [
                Vector((lx - xw, yl - 0.002, zl)),
                Vector((lx,      yl - 0.006, zl)),
                Vector((lx + xw, yl - 0.002, zl)),
            ], [0.0036] * 3, [0.0032] * 3, n_seg=6, mat_idx=3)

        for idx in range(2):
            z0, y0, w0 = lace_levels[idx]
            z1, y1, w1 = lace_levels[idx + 1]
            for s_dir in (-1.0, 1.0):
                p0 = Vector((lx - s_dir * w0, y0 - 0.003, z0))
                p1 = Vector((lx + s_dir * w1, y1 - 0.003, z1))
                pm = p0.lerp(p1, 0.5) + Vector((0.0, -0.0045, 0.0))
                add_tapered_strand(bm, [p0, pm, p1], [0.0034] * 3, [0.0030] * 3, n_seg=6, mat_idx=3)

        add_ribbon_bow(bm, Vector((lx, -0.058, 0.152)),
                       Euler((0.18, 0.0, math.pi), "XYZ").to_matrix(),
                       scale=0.58, mat_idx=3, with_tails=True)

    def boot_uv(mesh, uv_layer):
        uv_d = uv_layer.data
        for poly in mesh.polygons:
            cx = sum(mesh.vertices[mesh.loops[li].vertex_index].co.x for li in poly.loop_indices) / len(poly.loop_indices)
            lx_c = 0.086 if cx >= 0 else -0.086
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                ang = math.atan2(co.y, co.x - lx_c)
                uv_d[li].uv = (min(0.995, max(0.005, (ang + math.pi) / (2.0 * math.pi))),
                               min(0.995, max(0.005, co.z / 0.29)))

    return finalize_mesh_obj(
        "Lily_BootsSocks", bm,
        [mats["M_Sock"], mats["M_Leather"], mats["M_LeatherDark"], mats["M_Lace"], mats["M_Brass"]],
        uv_fn=boot_uv, collection=col
    )


# ==============================================================================
# 5. GAME-READY 47-BONE ARMATURE (20 DEDICATED FINGER BONES, QUATERNION)
# ==============================================================================
def build_rig(finger_joints, col):
    arm_data = bpy.data.armatures.new("Lily_Armature")
    arm_ob = bpy.data.objects.new("Lily_Rig", arm_data)
    col.objects.link(arm_ob)

    bpy.context.view_layer.objects.active = arm_ob
    arm_ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False, deform=True):
        b = eb.new(name)
        b.head = Vector(head)
        t = Vector(tail)
        if (t - b.head).length < 1e-4:
            t = b.head + Vector((0.0, 0.0, 0.02))
        b.tail = t
        b.use_deform = deform
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    add_bone("Root",  (0.0, 0.0, 0.0),    (0.0, -0.12, 0.0),   parent=None,   connect=False, deform=False)
    add_bone("Hips",  (0.0, 0.0, 0.460),  (0.0, 0.0, 0.535),   parent="Root", connect=False, deform=True)
    add_bone("Spine", (0.0, 0.0, 0.535),  (0.0, 0.0, 0.618),   parent="Hips", connect=True,  deform=True)
    add_bone("Chest", (0.0, 0.0, 0.618),  (0.0, 0.0, 0.722),   parent="Spine", connect=True, deform=True)
    add_bone("Neck",  (0.0, 0.0, 0.722),  (0.0, 0.0, 0.780),   parent="Chest", connect=True, deform=True)
    add_bone("Head",  (0.0, 0.0, 0.780),  (0.0, 0.0, 1.180),   parent="Neck",  connect=True, deform=True)

    add_bone("Bun", BUN_CENTER - Vector((0.02, 0.02, 0.0)),
             BUN_CENTER + Vector((0.08, 0.06, 0.05)), parent="Head", connect=False, deform=True)

    add_bone("Skirt_F", (0.0, -0.128, 0.530), (0.0, -0.225, 0.315), parent="Hips", deform=True)
    add_bone("Skirt_B", (0.0, +0.128, 0.530), (0.0, +0.225, 0.315), parent="Hips", deform=True)
    add_bone("Skirt_L", (+0.138, 0.0, 0.530), (+0.240, 0.0, 0.315), parent="Hips", deform=True)
    add_bone("Skirt_R", (-0.138, 0.0, 0.530), (-0.240, 0.0, 0.315), parent="Hips", deform=True)

    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        lx = sx * 0.086
        add_bone(f"Thigh.{suf}", (lx, 0.0, 0.450),    (lx, -0.006, 0.280), parent="Hips", connect=False, deform=True)
        add_bone(f"Shin.{suf}",  (lx, -0.006, 0.280), (lx, 0.0, 0.118),    parent=f"Thigh.{suf}", connect=True, deform=True)
        add_bone(f"Foot.{suf}",  (lx, 0.0, 0.118),    (lx, -0.075, 0.028), parent=f"Shin.{suf}",  connect=True, deform=True)
        add_bone(f"Toe.{suf}",   (lx, -0.075, 0.028), (lx, -0.122, 0.028), parent=f"Foot.{suf}",  connect=True, deform=True)

        sh_head = Vector((sx * 0.056, 0.0, 0.682))
        sh_tail = Vector((sx * SHOULDER_X, 0.0, SHOULDER_Z))
        el_pos = ELBOW_POS_L if sx > 0 else mirror_vec_x(ELBOW_POS_L)
        wr_pos = WRIST_POS_L if sx > 0 else mirror_vec_x(WRIST_POS_L)
        hfwd = HAND_FWD_L if sx > 0 else mirror_vec_x(HAND_FWD_L)
        hand_tail = wr_pos + hfwd * 0.045

        add_bone(f"Shoulder.{suf}", sh_head, sh_tail, parent="Chest", connect=False, deform=True)
        add_bone(f"UpperArm.{suf}", sh_tail, el_pos,  parent=f"Shoulder.{suf}", connect=True, deform=True)
        add_bone(f"Forearm.{suf}",  el_pos,  wr_pos,  parent=f"UpperArm.{suf}", connect=True, deform=True)
        add_bone(f"Hand.{suf}",     wr_pos,  hand_tail, parent=f"Forearm.{suf}", connect=True, deform=True)

        for fname in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            p0, p1, p2 = finger_joints[suf][fname]
            add_bone(f"{fname}_01.{suf}", p0, p1, parent=f"Hand.{suf}", connect=False, deform=True)
            add_bone(f"{fname}_02.{suf}", p1, p2, parent=f"{fname}_01.{suf}", connect=True, deform=True)

    bpy.ops.armature.select_all(action="SELECT")
    bpy.ops.armature.calculate_roll(type="GLOBAL_POS_Z")
    bpy.ops.object.mode_set(mode="OBJECT")

    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"

    arm_ob.select_set(False)
    return arm_ob


# ==============================================================================
# 6. DETERMINISTIC ANALYTICAL SKINNING WEIGHTS (<= 4 influences, 0 unweighted)
# ==============================================================================
def _add_armature_mod_and_parent(ob, arm_ob):
    ob.parent = arm_ob
    ob.matrix_parent_inverse = arm_ob.matrix_world.inverted()
    mod = ob.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_ob
    mod.use_vertex_groups = True


def _set_vertex_weights(ob, v_weights_dict):
    vgs = {}
    for vi, wmap in v_weights_dict.items():
        items = [(k, float(w)) for k, w in wmap.items() if w > 1e-4]
        items.sort(key=lambda x: -x[1])
        items = items[:4]
        s = sum(w for _, w in items)
        if s <= 1e-6:
            continue
        for bname, w in items:
            vg = vgs.get(bname)
            if vg is None:
                vg = ob.vertex_groups.get(bname) or ob.vertex_groups.new(name=bname)
                vgs[bname] = vg
            vg.add([vi], w / s, "REPLACE")


def _weight_rigid(ob, arm_ob, bone_name):
    _add_armature_mod_and_parent(ob, arm_ob)
    vg = ob.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")


def _pt_seg_param(p, a, b):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-10:
        return 0.0, (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    proj = a + ab * t
    return t, (p - proj).length


def assign_all_skin_weights(arm_ob, obs, finger_joints):
    _weight_rigid(obs["features"], arm_ob, "Head")

    ob_hd = obs["head"]
    _add_armature_mod_and_parent(ob_hd, arm_ob)
    w_hd = {}
    for v in ob_hd.data.vertices:
        z = v.co.z
        if z >= 0.770:
            w_hd[v.index] = {"Head": 1.0}
        elif z >= 0.720:
            t = (z - 0.720) / 0.050
            w_hd[v.index] = {"Head": t, "Neck": 1.0 - t}
        else:
            t = max(0.0, min(1.0, (z - 0.675) / 0.045))
            w_hd[v.index] = {"Neck": t, "Chest": 1.0 - t}
    _set_vertex_weights(ob_hd, w_hd)

    ob_hr = obs["hair"]
    _add_armature_mod_and_parent(ob_hr, arm_ob)
    w_hr = {}
    for v in ob_hr.data.vertices:
        d_bun = (v.co - BUN_CENTER).length
        if d_bun < 0.145 and v.co.x > 0.100 and v.co.y > 0.030:
            tb = max(0.0, min(1.0, (0.145 - d_bun) / 0.070))
            w_hr[v.index] = {"Bun": 0.75 * tb, "Head": 1.0 - 0.75 * tb}
        else:
            w_hr[v.index] = {"Head": 1.0}
    _set_vertex_weights(ob_hr, w_hr)

    ob_bd = obs["body"]
    _add_armature_mod_and_parent(ob_bd, arm_ob)
    w_bd = {}
    for v in ob_bd.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0 else "R"
        if p.z >= 0.470:
            if p.z < 0.535:
                t = (p.z - 0.470) / 0.065
                w_bd[v.index] = {"Hips": 1.0 - t, "Spine": t}
            elif p.z < 0.620:
                t = (p.z - 0.535) / 0.085
                w_bd[v.index] = {"Spine": 1.0 - t, "Chest": t}
            else:
                w_bd[v.index] = {"Chest": 1.0}
        elif p.z >= 0.430:
            t = (p.z - 0.430) / 0.040
            w_bd[v.index] = {"Hips": t, f"Thigh.{suf}": 1.0 - t}
        elif p.z >= 0.265:
            t = max(0.0, min(1.0, (p.z - 0.265) / 0.040))
            w_bd[v.index] = {f"Thigh.{suf}": t, f"Shin.{suf}": 1.0 - t}
        elif p.z >= 0.118:
            w_bd[v.index] = {f"Shin.{suf}": 1.0}
        else:
            w_bd[v.index] = {f"Foot.{suf}": 1.0}
    _set_vertex_weights(ob_bd, w_bd)

    ob_arm = obs["arms"]
    _add_armature_mod_and_parent(ob_arm, arm_ob)
    w_arm = {}
    for v in ob_arm.data.vertices:
        p = v.co
        sx = 1.0 if p.x >= 0 else -1.0
        suf = "L" if sx > 0 else "R"
        sh_t = Vector((sx * SHOULDER_X, 0.0, SHOULDER_Z))
        el = ELBOW_POS_L if sx > 0 else mirror_vec_x(ELBOW_POS_L)
        wr = WRIST_POS_L if sx > 0 else mirror_vec_x(WRIST_POS_L)
        hfwd = HAND_FWD_L if sx > 0 else mirror_vec_x(HAND_FWD_L)

        along_hand = (p - wr).dot(hfwd)
        if along_hand < -0.010:
            t_fa, d_fa = _pt_seg_param(p, el, wr)
            t_ua, d_ua = _pt_seg_param(p, sh_t, el)
            if d_ua < d_fa and t_ua < 0.92:
                if t_ua > 0.72:
                    bl = (t_ua - 0.72) / 0.20
                    w_arm[v.index] = {f"UpperArm.{suf}": 1.0 - bl * 0.5, f"Forearm.{suf}": bl * 0.5}
                else:
                    w_arm[v.index] = {f"UpperArm.{suf}": 1.0}
            else:
                if t_fa < 0.20:
                    bl = t_fa / 0.20
                    w_arm[v.index] = {f"UpperArm.{suf}": 0.5 * (1.0 - bl), f"Forearm.{suf}": 0.5 + 0.5 * bl}
                else:
                    w_arm[v.index] = {f"Forearm.{suf}": 1.0}
        elif along_hand < 0.012:
            t_w = (along_hand + 0.010) / 0.022
            w_arm[v.index] = {f"Forearm.{suf}": 1.0 - t_w, f"Hand.{suf}": t_w}
        else:
            best_fn, best_d, best_seg, best_t = None, 1e9, 0, 0.0
            for fname in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
                p0, p1, p2 = finger_joints[suf][fname]
                t1, d1 = _pt_seg_param(p, p0, p1)
                t2, d2 = _pt_seg_param(p, p1, p2)
                if d1 < best_d:
                    best_d, best_fn, best_seg, best_t = d1, fname, 1, t1
                if d2 < best_d:
                    best_d, best_fn, best_seg, best_t = d2, fname, 2, t2

            p0, p1, p2 = finger_joints[suf][best_fn]
            f_dir = (p1 - p0).normalized()
            proj_knuckle = (p - p0).dot(f_dir)
            if best_d < 0.0155 and proj_knuckle > -0.005:
                if best_seg == 1:
                    if proj_knuckle < 0.006:
                        bl = max(0.0, min(1.0, (proj_knuckle + 0.005) / 0.011))
                        w_arm[v.index] = {f"Hand.{suf}": 1.0 - bl, f"{best_fn}_01.{suf}": bl}
                    elif best_t > 0.78:
                        bl = (best_t - 0.78) / 0.22
                        w_arm[v.index] = {f"{best_fn}_01.{suf}": 1.0 - 0.45 * bl, f"{best_fn}_02.{suf}": 0.45 * bl}
                    else:
                        w_arm[v.index] = {f"{best_fn}_01.{suf}": 1.0}
                else:
                    if best_t < 0.22:
                        bl = best_t / 0.22
                        w_arm[v.index] = {f"{best_fn}_01.{suf}": 0.45 * (1.0 - bl), f"{best_fn}_02.{suf}": 0.55 + 0.45 * bl}
                    else:
                        w_arm[v.index] = {f"{best_fn}_02.{suf}": 1.0}
            else:
                w_arm[v.index] = {f"Hand.{suf}": 1.0}
    _set_vertex_weights(ob_arm, w_arm)

    ob_bl = obs["blouse"]
    _add_armature_mod_and_parent(ob_bl, arm_ob)
    w_bl = {}
    for v in ob_bl.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0 else "R"
        ax = abs(p.x)
        if ax > 0.126:
            t_arm = max(0.0, min(1.0, (ax - 0.126) / 0.065))
            w_bl[v.index] = {f"UpperArm.{suf}": 0.75 * t_arm, f"Shoulder.{suf}": 0.25 * t_arm,
                             "Chest": 1.0 - t_arm}
        elif p.z > 0.605:
            w_bl[v.index] = {"Chest": 1.0}
        elif p.z > 0.535:
            t = (p.z - 0.535) / 0.070
            w_bl[v.index] = {"Chest": t, "Spine": 1.0 - t}
        else:
            w_bl[v.index] = {"Spine": 0.65, "Hips": 0.35}
    _set_vertex_weights(ob_bl, w_bl)

    def weight_skirt_like(ob, waist_z=0.535, hem_z=0.315):
        _add_armature_mod_and_parent(ob, arm_ob)
        wm = {}
        for v in ob.data.vertices:
            p = v.co
            if p.z >= waist_z:
                if p.z >= 0.610:
                    wm[v.index] = {"Chest": 1.0}
                else:
                    t = (p.z - waist_z) / (0.610 - waist_z)
                    wm[v.index] = {"Chest": t, "Spine": 1.0 - t}
            else:
                t_drop = max(0.0, min(1.0, (waist_z - p.z) / max(0.05, waist_z - hem_z)))
                ang = math.atan2(p.y, p.x)
                wf = max(0.0, -math.sin(ang)) ** 1.5
                wb = max(0.0,  math.sin(ang)) ** 1.5
                wl = max(0.0,  math.cos(ang)) ** 1.5
                wr = max(0.0, -math.cos(ang)) ** 1.5
                s_dir = wf + wb + wl + wr + 1e-6
                d_w = {"Hips": 1.0 - 0.78 * t_drop}
                for bn, val in (("Skirt_F", wf), ("Skirt_B", wb), ("Skirt_L", wl), ("Skirt_R", wr)):
                    if val > 0.02:
                        d_w[bn] = 0.78 * t_drop * (val / s_dir)
                wm[v.index] = d_w
        _set_vertex_weights(ob, wm)

    weight_skirt_like(obs["skirt"], waist_z=0.540, hem_z=0.315)
    weight_skirt_like(obs["apron"], waist_z=0.540, hem_z=0.358)

    _weight_rigid(obs["belt_props"], arm_ob, "Hips")

    ob_bs = obs["boots_socks"]
    _add_armature_mod_and_parent(ob_bs, arm_ob)
    w_bs = {}
    for v in ob_bs.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0 else "R"
        if p.z >= 0.150:
            w_bs[v.index] = {f"Shin.{suf}": 1.0}
        elif p.z >= 0.098:
            t = (p.z - 0.098) / 0.052
            w_bs[v.index] = {f"Shin.{suf}": t, f"Foot.{suf}": 1.0 - t}
        elif p.y < -0.090:
            t = max(0.0, min(1.0, (-0.090 - p.y) / 0.035))
            w_bs[v.index] = {f"Foot.{suf}": 1.0 - t, f"Toe.{suf}": t}
        else:
            w_bs[v.index] = {f"Foot.{suf}": 1.0}
    _set_vertex_weights(ob_bs, w_bs)


# ==============================================================================
# 7. BLENDER 5.3 SLOTTED ACTIONS + MUTED NLA TRACKS (3 SEAMLESS 30 FPS LOOPS)
# ==============================================================================
def _create_slotted_action(arm_ob, name):
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=arm_ob.name)
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    return act, slot, cb


def _key_pose_curves(cb, bone_name, frames, quats=None, locs=None):
    if quats is not None:
        fixed_q = []
        prev = None
        for q in quats:
            qn = q.normalized()
            if prev is not None and prev.dot(qn) < 0.0:
                qn = -qn
            fixed_q.append(qn)
            prev = qn
        dp = f'pose.bones["{bone_name}"].rotation_quaternion'
        for idx in range(4):
            fc = cb.fcurves.ensure(dp, index=idx, group_name=bone_name)
            for f, q in zip(frames, fixed_q):
                kp = fc.keyframe_points.insert(f, q[idx], options={"FAST"})
                kp.interpolation = "LINEAR"
            fc.update()

    if locs is not None:
        dp = f'pose.bones["{bone_name}"].location'
        for idx in range(3):
            fc = cb.fcurves.ensure(dp, index=idx, group_name=bone_name)
            for f, l in zip(frames, locs):
                kp = fc.keyframe_points.insert(f, l[idx], options={"FAST"})
                kp.interpolation = "LINEAR"
            fc.update()


def _world_delta_to_bone_local_quat(arm_ob, bone_name, world_euler_xyz):
    b = arm_ob.data.bones[bone_name]
    r_rest = b.matrix_local.to_3x3()
    r_world = Euler(world_euler_xyz, "XYZ").to_matrix()
    r_local = r_rest.transposed() @ r_world @ r_rest
    return r_local.to_quaternion()


def _world_delta_to_bone_local_loc(arm_ob, bone_name, world_vec):
    b = arm_ob.data.bones[bone_name]
    r_rest = b.matrix_local.to_3x3()
    return r_rest.transposed() @ Vector(world_vec)


def build_animations(arm_ob):
    """3 seamless 30 FPS loops (Idle, Wave, HappyBounce) with exact World-Y right-hand-rule arm raising!
    Right arm (-X, -Z): +Y world rotation RAISES arm up!
    Left  arm (+X, -Z): -Y world rotation RAISES arm up!
    """
    scene = bpy.context.scene
    scene.render.fps = 30
    arm_ob.animation_data_create()
    actions_info = []
    finger_names = ("Thumb", "Index", "Middle", "Ring", "Pinky")

    # ---- CLIP 1: Idle (60f: 1..61, 2.0s @ 30 FPS) ----
    act_idle, slot_idle, cb_idle = _create_slotted_action(arm_ob, "Idle")
    f_idle = list(range(1, 62))
    ph_i = lambda f: 2.0 * math.pi * (f - 1) / 60.0

    _key_pose_curves(cb_idle, "Hips", f_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hips",
                            (0.016 * math.sin(ph_i(f)), 0.018 * math.sin(ph_i(f)), 0.024 * math.sin(ph_i(f))))
                            for f in f_idle],
                     locs=[_world_delta_to_bone_local_loc(arm_ob, "Hips",
                           (0.004 * math.sin(ph_i(f)), 0.0, 0.006 * math.sin(ph_i(f) * 2.0)))
                           for f in f_idle])
    _key_pose_curves(cb_idle, "Spine", f_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Spine",
                            (0.032 * math.sin(ph_i(f)), 0.015 * math.cos(ph_i(f)), 0.0))
                            for f in f_idle])
    _key_pose_curves(cb_idle, "Chest", f_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Chest",
                            (0.038 * math.sin(ph_i(f) - 0.3), -0.014 * math.cos(ph_i(f)), 0.0))
                            for f in f_idle])
    _key_pose_curves(cb_idle, "Head", f_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Head",
                            (-0.040 * math.sin(ph_i(f) - 0.5), 0.048 * math.sin(ph_i(f)), 0.030 * math.cos(ph_i(f))))
                            for f in f_idle])
    _key_pose_curves(cb_idle, "Bun", f_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Bun",
                            (0.04 * math.sin(ph_i(f) - 0.9), 0.06 * math.sin(ph_i(f) - 0.7), 0.0))
                            for f in f_idle])

    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        _key_pose_curves(cb_idle, f"UpperArm.{suf}", f_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"UpperArm.{suf}",
                                (0.04 * math.sin(ph_i(f) - 0.4), -sx * 0.045 * math.sin(ph_i(f)), 0.0))
                                for f in f_idle])
        _key_pose_curves(cb_idle, f"Forearm.{suf}", f_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Forearm.{suf}",
                                (0.05 * math.sin(ph_i(f) - 0.7), -sx * 0.03 * math.cos(ph_i(f)), 0.0))
                                for f in f_idle])
        _key_pose_curves(cb_idle, f"Hand.{suf}", f_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Hand.{suf}",
                                (0.04 * math.sin(ph_i(f) - 1.0), 0.0, sx * 0.03 * math.sin(ph_i(f))))
                                for f in f_idle])
        for fi, fn in enumerate(finger_names):
            off = fi * 0.35
            _key_pose_curves(cb_idle, f"{fn}_01.{suf}", f_idle,
                             quats=[Euler((0.08 + 0.06 * math.sin(ph_i(f) - off), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in f_idle])
            _key_pose_curves(cb_idle, f"{fn}_02.{suf}", f_idle,
                             quats=[Euler((0.10 + 0.07 * math.sin(ph_i(f) - off - 0.4), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in f_idle])

    for sk, am in (("Skirt_F", (-1, 0)), ("Skirt_B", (1, 0)), ("Skirt_L", (0, 1)), ("Skirt_R", (0, -1))):
        _key_pose_curves(cb_idle, sk, f_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, sk,
                                (am[0] * 0.035 * math.sin(ph_i(f) * 2.0 - 0.6),
                                 am[1] * 0.035 * math.sin(ph_i(f) * 2.0 - 0.6), 0.0))
                                for f in f_idle])
    actions_info.append((act_idle, slot_idle, 1, 61))

    # ---- CLIP 2: Wave (48f: 1..49, 1.6s @ 30 FPS) ----
    # Cheerful raised right-hand wave matching Lily's 4th pose on 01_Lily_Turnaround.jpg!
    act_wv, slot_wv, cb_wv = _create_slotted_action(arm_ob, "Wave")
    f_wv = list(range(1, 50))
    wp = lambda f: 2.0 * math.pi * (f - 1) / 48.0
    env_w = lambda f: 0.5 * (1.0 - math.cos(wp(f)))

    _key_pose_curves(cb_wv, "Hips", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hips",
                            (0.0, 0.03 * math.sin(wp(f)), 0.04 * env_w(f))) for f in f_wv],
                     locs=[_world_delta_to_bone_local_loc(arm_ob, "Hips",
                           (0.0, 0.0, 0.008 * math.sin(wp(f) * 2.0))) for f in f_wv])
    _key_pose_curves(cb_wv, "Spine", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Spine",
                            (-0.04 * env_w(f), 0.04 * math.sin(wp(f)), 0.04 * env_w(f))) for f in f_wv])
    _key_pose_curves(cb_wv, "Chest", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Chest",
                            (-0.05 * env_w(f), 0.05 * env_w(f), 0.05 * env_w(f))) for f in f_wv])
    _key_pose_curves(cb_wv, "Head", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Head",
                            (-0.05 * env_w(f), 0.09 * env_w(f), -0.05 * env_w(f))) for f in f_wv])
    _key_pose_curves(cb_wv, "Bun", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Bun",
                            (0.05 * math.sin(wp(f) * 2.0), 0.08 * env_w(f), 0.0)) for f in f_wv])

    # Positive World Y rotation RAISES Right Arm (-X, -Z) up into a joyful open wave!
    _key_pose_curves(cb_wv, "Shoulder.R", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Shoulder.R",
                            (0.0, +0.20 * env_w(f), 0.0)) for f in f_wv])
    _key_pose_curves(cb_wv, "UpperArm.R", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "UpperArm.R",
                            (-0.22 * env_w(f), +1.05 * env_w(f) + 0.14 * env_w(f) * math.sin(wp(f) * 3.0),
                             -0.16 * env_w(f))) for f in f_wv])
    _key_pose_curves(cb_wv, "Forearm.R", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Forearm.R",
                            (-0.15 * env_w(f), +0.85 * env_w(f) + 0.34 * env_w(f) * math.sin(wp(f) * 3.0 - 0.3),
                             0.14 * env_w(f))) for f in f_wv])
    _key_pose_curves(cb_wv, "Hand.R", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hand.R",
                            (0.0, 0.24 * env_w(f) * math.sin(wp(f) * 3.0 - 0.6), 0.0)) for f in f_wv])

    # Left arm gentle outward balance
    _key_pose_curves(cb_wv, "UpperArm.L", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "UpperArm.L",
                            (0.05 * env_w(f), -0.10 * env_w(f), 0.0)) for f in f_wv])
    _key_pose_curves(cb_wv, "Forearm.L", f_wv,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Forearm.L",
                            (0.08 * env_w(f), -0.08 * env_w(f), 0.0)) for f in f_wv])

    for fn in finger_names:
        _key_pose_curves(cb_wv, f"{fn}_01.R", f_wv,
                         quats=[Euler((-0.06 * env_w(f), 0.0, 0.0), "XYZ").to_quaternion() for f in f_wv])
        _key_pose_curves(cb_wv, f"{fn}_02.R", f_wv,
                         quats=[Euler((-0.04 * env_w(f), 0.0, 0.0), "XYZ").to_quaternion() for f in f_wv])
        _key_pose_curves(cb_wv, f"{fn}_01.L", f_wv,
                         quats=[Euler((0.12 * env_w(f), 0.0, 0.0), "XYZ").to_quaternion() for f in f_wv])
        _key_pose_curves(cb_wv, f"{fn}_02.L", f_wv,
                         quats=[Euler((0.14 * env_w(f), 0.0, 0.0), "XYZ").to_quaternion() for f in f_wv])

    actions_info.append((act_wv, slot_wv, 1, 49))

    # ---- CLIP 3: HappyBounce (48f: 1..49, 1.6s @ 30 FPS) ----
    act_hb, slot_hb, cb_hb = _create_slotted_action(arm_ob, "HappyBounce")
    f_hb = list(range(1, 50))
    hp = lambda f: 2.0 * math.pi * (f - 1) / 48.0
    bval = lambda f: 0.5 * (1.0 - math.cos(hp(f) * 2.0))

    _key_pose_curves(cb_hb, "Hips", f_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hips",
                            (0.05 * math.sin(hp(f) * 2.0), 0.06 * math.sin(hp(f)), 0.08 * math.sin(hp(f))))
                            for f in f_hb],
                     locs=[_world_delta_to_bone_local_loc(arm_ob, "Hips",
                           (0.010 * math.sin(hp(f)), 0.0, -0.022 + 0.068 * bval(f)))
                           for f in f_hb])
    _key_pose_curves(cb_hb, "Spine", f_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Spine",
                            (0.08 * (1.0 - bval(f)) - 0.05 * bval(f), 0.05 * math.sin(hp(f)), 0.0))
                            for f in f_hb])
    _key_pose_curves(cb_hb, "Chest", f_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Chest",
                            (-0.08 * bval(f) + 0.05 * (1.0 - bval(f)), -0.04 * math.sin(hp(f)), 0.0))
                            for f in f_hb])
    _key_pose_curves(cb_hb, "Head", f_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Head",
                            (-0.09 * bval(f), 0.10 * math.sin(hp(f)), 0.06 * math.sin(hp(f))))
                            for f in f_hb])
    _key_pose_curves(cb_hb, "Bun", f_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Bun",
                            (0.14 * math.sin(hp(f) * 2.0 - 0.6), 0.10 * math.sin(hp(f)), 0.0))
                            for f in f_hb])

    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        bend = lambda f: (1.0 - bval(f))
        _key_pose_curves(cb_hb, f"Thigh.{suf}", f_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Thigh.{suf}",
                                (-0.28 * bend(f) + 0.06 * bval(f), -sx * 0.04 * bval(f), 0.0))
                                for f in f_hb])
        _key_pose_curves(cb_hb, f"Shin.{suf}", f_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Shin.{suf}",
                                (0.50 * bend(f) + 0.04 * bval(f), 0.0, 0.0))
                                for f in f_hb])
        _key_pose_curves(cb_hb, f"Foot.{suf}", f_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Foot.{suf}",
                                (-0.20 * bend(f) + 0.15 * bval(f), 0.0, 0.0))
                                for f in f_hb])
        # Joyful arms swinging UP and OUT on each hop (-sx * +angle raises BOTH L & R arms!)
        _key_pose_curves(cb_hb, f"UpperArm.{suf}", f_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"UpperArm.{suf}",
                                (-0.12 * bval(f), -sx * (0.58 * bval(f) - 0.06 * bend(f)), 0.0))
                                for f in f_hb])
        _key_pose_curves(cb_hb, f"Forearm.{suf}", f_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Forearm.{suf}",
                                (-0.18 * bval(f), -sx * 0.28 * bval(f), 0.0))
                                for f in f_hb])
        for fn in finger_names:
            _key_pose_curves(cb_hb, f"{fn}_01.{suf}", f_hb,
                             quats=[Euler((0.18 * bend(f) - 0.05 * bval(f), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in f_hb])
            _key_pose_curves(cb_hb, f"{fn}_02.{suf}", f_hb,
                             quats=[Euler((0.20 * bend(f) - 0.04 * bval(f), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in f_hb])

    for sk, am in (("Skirt_F", (-1, 0)), ("Skirt_B", (1, 0)), ("Skirt_L", (0, 1)), ("Skirt_R", (0, -1))):
        _key_pose_curves(cb_hb, sk, f_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, sk,
                                (am[0] * 0.14 * math.sin(hp(f) * 2.0 - 0.5),
                                 am[1] * 0.14 * math.sin(hp(f) * 2.0 - 0.5), 0.0))
                                for f in f_hb])
    actions_info.append((act_hb, slot_hb, 1, 49))

    ad = arm_ob.animation_data
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    for act, slot, f0, f1 in actions_info:
        tr = ad.nla_tracks.new()
        tr.name = f"NLA_{act.name}"
        strip = tr.strips.new(name=act.name, start=f0, action=act)
        strip.action_frame_start = f0
        strip.action_frame_end = f1
        strip.frame_end = f1
        if hasattr(strip, "action_slot"):
            strip.action_slot = slot
        tr.mute = True

    for pb in arm_ob.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    ad.action = act_idle
    ad.action_slot = slot_idle
    scene.frame_start = 1
    scene.frame_end = 61
    scene.frame_set(1)
    return [a[0] for a in actions_info]


# ==============================================================================
# 8. BITMAP LABEL DRAWING & CYCLES STUDIO RENDERING
# ==============================================================================
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_label(img_arr, text, x0, y0, scale=3, fg=(1.0, 1.0, 1.0), bg=(0.24, 0.17, 0.11)):
    h, w, _ = img_arr.shape
    txt = text.upper()
    pad = 8
    tw = len(txt) * 6 * scale + pad * 2
    th = 7 * scale + pad * 2
    x1, y1 = min(w, x0 + tw), min(h, y0 + th)
    img_arr[y0:y1, x0:x1, :3] = img_arr[y0:y1, x0:x1, :3] * 0.25 + np.array(bg, dtype=np.float32) * 0.75
    cx = x0 + pad
    cy = y0 + pad
    for ch in txt:
        bmp = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, row in enumerate(bmp):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0, py0 = cx + rx * scale, cy + ry * scale
                    px1, py1 = min(w, px0 + scale), min(h, py0 + scale)
                    if px0 < px1 and py0 < py1:
                        img_arr[py0:py1, px0:px1, :3] = fg
        cx += 6 * scale


def load_png_rgba(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    arr = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(im)
    return arr[::-1, :, :].copy()


def setup_studio_lighting_and_render(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    gpu_ok = False
    if prefs:
        cprefs = prefs.preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                cprefs.compute_device_type = dev_type
                cprefs.get_devices()
                devs = [d for d in cprefs.devices if d.type == dev_type]
                if devs:
                    for d in cprefs.devices:
                        d.use = (d.type == dev_type)
                    scene.cycles.device = "GPU"
                    gpu_ok = True
                    break
            except Exception:
                pass
    if not gpu_ok:
        scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"

    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.15
    except Exception:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.05

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*srgb_to_linear((0.95, 0.92, 0.87)), 1.0)
    bg.inputs["Strength"].default_value = 0.68

    scol = bpy.data.collections.new("Studio_Render")
    scene.collection.children.link(scol)

    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scol.objects.link(lo)
        lo.location = Vector(loc)
        direction = (Vector(target) - lo.location).normalized()
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("KeyLight",  (1.6, -2.3, 2.0),  (0.0, 0.0, 0.64), 100.0, 2.3, (1.0, 0.97, 0.93))
    add_area("FillLight", (-2.0, -1.8, 1.3), (0.0, 0.0, 0.64), 62.0,  2.6, (0.98, 0.97, 1.0))
    add_area("RimLight",  (0.2, +2.3, 2.0),  (0.0, 0.0, 0.75), 90.0,  1.9, (1.0, 0.95, 0.89))

    bm_g = bmesh.new()
    bmesh.ops.create_circle(bm_g, cap_ends=True, cap_tris=False, segments=48, radius=3.5)
    g_mesh = bpy.data.meshes.new("_StudioGround")
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    g_ob = bpy.data.objects.new("_StudioGround", g_mesh)
    g_ob.location = (0.0, 0.0, -0.0005)
    g_mat = make_pbr_mat("_M_StudioFloor", base_color=(0.94, 0.91, 0.86), rough=0.88, specular=0.10)
    g_ob.data.materials.append(g_mat)
    scol.objects.link(g_ob)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 58.0
    cam_ob = bpy.data.objects.new("StudioCam", cam_data)
    scol.objects.link(cam_ob)
    scene.camera = cam_ob
    return scol, cam_ob, g_ob


def aim_camera(cam_ob, loc, target, lens=58.0, up_axis="Y"):
    cam_ob.data.lens = lens
    cam_ob.location = Vector(loc)
    direction = (Vector(target) - cam_ob.location).normalized()
    cam_ob.rotation_euler = direction.to_track_quat("-Z", up_axis).to_euler()


def render_all_sheets(arm_ob, finger_joints, scol, cam_ob, g_ob):
    scene = bpy.context.scene
    tmp_path = os.path.join(RENDER_DIR, "_tmp_shot.png")

    arm_ob.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # ---- 1. 3x2 Turnaround Sheet ----
    tw, th = 760, 760
    scene.render.resolution_x = tw
    scene.render.resolution_y = th
    target = Vector((0.0, 0.0, 0.63))
    dist = 2.40
    views = [
        ("FRONT",         (0.0, -dist, 0.68),                 target,                         64.0),
        ("3/4 FRONT",     (-dist * 0.56, -dist * 0.82, 0.74), target,                         64.0),
        ("SIDE (VIALS)",  (-dist, 0.0, 0.68),                 target,                         64.0),
        ("BACK",          (0.0, +dist, 0.68),                 target,                         64.0),
        ("FACE CLOSE-UP", (-0.08, -1.16, 0.97),               Vector((0.0, -0.02, 0.95)),     76.0),
        ("SIDE (POUCH)",  (+dist, 0.0, 0.68),                 target,                         64.0),
    ]
    tiles = []
    for label, cloc, ctgt, lens in views:
        aim_camera(cam_ob, cloc, ctgt, lens=lens)
        scene.render.filepath = tmp_path
        bpy.ops.render.render(write_still=True)
        arr = load_png_rgba(tmp_path)
        draw_label(arr, label, 20, 20, scale=3)
        tiles.append(arr)

    sheet = np.zeros((th * 2, tw * 3, 4), dtype=np.float32)
    sheet[0:th, 0:tw] = tiles[0]
    sheet[0:th, tw:tw * 2] = tiles[1]
    sheet[0:th, tw * 2:tw * 3] = tiles[2]
    sheet[th:th * 2, 0:tw] = tiles[3]
    sheet[th:th * 2, tw:tw * 2] = tiles[4]
    sheet[th:th * 2, tw * 2:tw * 3] = tiles[5]
    sheet[th - 2:th + 2, :, :3] = 0.82
    sheet[:, tw - 2:tw + 2, :3] = 0.82
    sheet[:, tw * 2 - 2:tw * 2 + 2, :3] = 0.82
    save_rgba_png("_Turnaround", sheet, os.path.join(RENDER_DIR, "Lily_Turnaround.png"), load_into_blender=False)

    # ---- 2. Close-up 5-Finger Hands Verification ----
    hw, hh = 800, 800
    scene.render.resolution_x = hw
    scene.render.resolution_y = hh
    mid_L = WRIST_POS_L.lerp(finger_joints["L"]["Middle"][2], 0.54)
    mid_R = mirror_vec_x(WRIST_POS_L).lerp(finger_joints["R"]["Middle"][2], 0.54)
    cam_pos_L = mid_L + Vector((-0.07, -0.31, -0.04))
    cam_pos_R = mid_R + Vector((+0.07, -0.31, -0.04))

    htiles = []
    for label, hpos, htgt in [
        ("LEFT HAND (5 FINGERS)",  cam_pos_L, mid_L),
        ("RIGHT HAND (5 FINGERS)", cam_pos_R, mid_R),
    ]:
        aim_camera(cam_ob, hpos, htgt, lens=96.0)
        scene.render.filepath = tmp_path
        bpy.ops.render.render(write_still=True)
        arr = load_png_rgba(tmp_path)
        draw_label(arr, label, 24, 24, scale=3)
        htiles.append(arr)

    hsheet = np.zeros((hh, hw * 2, 4), dtype=np.float32)
    hsheet[:, 0:hw] = htiles[0]
    hsheet[:, hw:hw * 2] = htiles[1]
    hsheet[:, hw - 2:hw + 2, :3] = 0.82
    save_rgba_png("_Hands5Fingers", hsheet, os.path.join(RENDER_DIR, "Lily_Hands5Fingers.png"), load_into_blender=False)

    # ---- 3. Animation Contact Sheet ----
    arm_ob.data.pose_position = "POSE"
    aw, ah = 480, 480
    scene.render.resolution_x = aw
    scene.render.resolution_y = ah
    scene.cycles.samples = 32
    aim_camera(cam_ob, (-0.75, -2.35, 0.74), Vector((0.0, 0.0, 0.63)), lens=58.0)

    ad = arm_ob.animation_data
    clips = [
        ("Idle",        [1, 16, 31, 46]),
        ("Wave",        [1, 13, 25, 37]),
        ("HappyBounce", [1, 13, 25, 37]),
    ]
    asheet = np.zeros((ah * 3, aw * 4, 4), dtype=np.float32)

    def _reset_pose():
        for pb in arm_ob.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)

    for row_i, (cname, f_list) in enumerate(clips):
        _reset_pose()
        act = bpy.data.actions[cname]
        ad.action = act
        ad.action_slot = act.slots[0]
        for col_i, fr in enumerate(f_list):
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            scene.render.filepath = tmp_path
            bpy.ops.render.render(write_still=True)
            arr = load_png_rgba(tmp_path)
            draw_label(arr, f"{cname} F{fr}", 14, 14, scale=2)
            asheet[row_i * ah:(row_i + 1) * ah, col_i * aw:(col_i + 1) * aw] = arr

    for r in (1, 2):
        asheet[r * ah - 2:r * ah + 2, :, :3] = 0.82
    for c in (1, 2, 3):
        asheet[:, c * aw - 2:c * aw + 2, :3] = 0.82
    save_rgba_png("_AnimPreview", asheet, os.path.join(RENDER_DIR, "Lily_AnimPreview.png"), load_into_blender=False)

    if os.path.exists(tmp_path):
        os.remove(tmp_path)

    _reset_pose()
    ad.action = bpy.data.actions["Idle"]
    ad.action_slot = bpy.data.actions["Idle"].slots[0]
    scene.frame_set(1)
    bpy.context.view_layer.update()


# ==============================================================================
# 9. MAIN PIPELINE
# ==============================================================================
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    char_col = bpy.data.collections.new("Lily")
    scene.collection.children.link(char_col)

    print("[1/7] Generating Lily Cozy Valley PBR textures (v2 polished)...")
    imgs = generate_textures()
    mats = create_materials(imgs)

    print("[2/7] Sculpting Lily 3D chibi geometry (100% fresh from 01_Lily_Turnaround.jpg)...")
    head_ob, feat_ob = build_head_and_face(mats, char_col)
    hair_ob = build_hair_and_leafclip(mats, char_col)
    body_ob = build_body_and_legs(mats, char_col)
    arms_ob, finger_joints = build_arms_and_5finger_hands(mats, char_col)
    blouse_ob = build_blouse(mats, char_col)
    skirt_ob = build_ochre_skirt(mats, char_col)
    apron_ob = build_botanical_apron(mats, char_col)
    belt_ob = build_belt_vials_and_pouch(mats, char_col)
    boots_ob = build_boots_and_socks(mats, char_col)

    obs = {
        "head": head_ob,
        "features": feat_ob,
        "hair": hair_ob,
        "body": body_ob,
        "arms": arms_ob,
        "blouse": blouse_ob,
        "skirt": skirt_ob,
        "apron": apron_ob,
        "belt_props": belt_ob,
        "boots_socks": boots_ob,
    }

    # Exact ground-plane snap (lowest vertex at Z = 0.0000)
    min_z = min(min(v.co.z for v in o.data.vertices) for o in obs.values())
    if abs(min_z) > 1e-6:
        for o in obs.values():
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()
        for suf in ("L", "R"):
            for fn in finger_joints[suf]:
                finger_joints[suf][fn] = [p - Vector((0, 0, min_z)) for p in finger_joints[suf][fn]]

    print("[3/7] Building 47-bone symmetric game-ready armature (20 dedicated finger bones)...")
    arm_ob = build_rig(finger_joints, char_col)

    print("[4/7] Assigning smooth analytical skinning weights (<= 4 influences/vert)...")
    assign_all_skin_weights(arm_ob, obs, finger_joints)

    print("[5/7] Authoring 3 seamless 30 FPS looping Slotted Actions + muted NLA tracks...")
    actions = build_animations(arm_ob)

    print("[6/7] Rendering Cycles studio Turnaround, Hands5Fingers, and AnimPreview sheets...")
    scol, cam_ob, g_ob = setup_studio_lighting_and_render(scene)
    render_all_sheets(arm_ob, finger_joints, scol, cam_ob, g_ob)

    for o in list(scol.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(scol)
    for img_n in ("_Turnaround", "_Hands5Fingers", "_AnimPreview"):
        im = bpy.data.images.get(img_n)
        if im:
            bpy.data.images.remove(im)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved: {BLEND_PATH}")

    print("[7/7] Exporting Lily.glb (embedded textures + skinning + 3 animations)...")
    bpy.ops.object.select_all(action="DESELECT")
    arm_ob.select_set(True)
    for o in obs.values():
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_ob

    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_force_sampling=True,
        export_skins=True,
        export_influence_nb=4,
        export_def_bones=True,
        export_cameras=False,
        export_lights=False,
    )

    print("\n=== LILY v3 MESH SUMMARY ===")
    total_tris = 0
    for k, o in obs.items():
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        total_tris += tris
        print(f"  {o.name:20s}: {tris:6d} tris  (materials={len(o.data.materials)})")
    max_z = max(max(v.co.z for v in o.data.vertices) for o in obs.values())
    min_z_final = min(min(v.co.z for v in o.data.vertices) for o in obs.values())
    print(f"DONE! Meshes={len(obs)}, TotalTris={total_tris}, Bones={len(arm_ob.data.bones)}, "
          f"Actions={[a.name for a in actions]}, Height={max_z - min_z_final:.3f}m (Z={min_z_final:.4f}..{max_z:.3f})")


if __name__ == "__main__":
    main()
