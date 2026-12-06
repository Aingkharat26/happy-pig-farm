"""
ReindeerGirl v2 — Stylized Chibi Character Builder (Blender 5.3 Headless)
Matches Reference Sheet Row 3 (Front, 3/4 Front, Left Side, 3/4 Back, Top):
  - Soft, chubby round chibi head with HUGE glossy warm-brown anime-chibi eyes,
    joyful open D-shaped smile, soft rosy blush, velvety skin shading
  - Lush chestnut-brown hair: smooth glossy crown dome, wide soft feathered bangs
    (zero comb-teeth), bouncy 3D helical spiral ringlets framing cheeks/shoulders,
    and layered curly waves across upper back above cape snowflake
  - Chunky rounded warm-brown reindeer antlers on plush cloud-fluffy white headband
    with bold vivid green holly leaves + glossy bright-red berry clusters at both bases
  - Rich festive crimson winter dress + open flared shoulder cape trimmed with
    plump cloud-like scalloped white fur, red ribbon bow + gold bell, brown leather
    waist belt + chunky gold buckle, centered crisp white winter snowflake motif on
    cape back, and chunky brown winter boots with fluffy white fur cuffs
  - 5 distinct, separated, countable brown-gloved fingers per hand (20 finger bones)
  - 46-bone game-ready skeleton (RIG_ReindeerGirl), clean <=4 normalized skin weights
  - 3 seamless looping animations (Idle 60f, Wave 48f, HappyBounce 36f) @ 30 FPS + NLA
  - ReindeerGirl.blend (packed textures) + ReindeerGirl.glb + studio renders

Run headless:
  blender -b --factory-startup --python-exit-code 1 -P build_reindeer_girl.py
"""

import math
import os
import sys
import json
import struct
import zlib

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from bpy_extras import anim_utils

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
TEX_DIR = os.path.join(BASE_DIR, "textures")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
BLEND_PATH = os.path.join(BASE_DIR, "ReindeerGirl.blend")
GLB_PATH = os.path.join(BASE_DIR, "ReindeerGirl.glb")

os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

FPS = 30

# Compact adorable 2-head-tall chibi proportions (meters, feet strictly at Z = 0.0, facing -Y)
HEAD_CENTER = Vector((0.0, 0.0, 0.958))
HEAD_RAD = Vector((0.260, 0.236, 0.226))  # chin ~0.732 snugly above fur collar, crown ~1.184

# Relaxed cute chibi A-pose arm landmarks (Left side +X; Right side mirrors X -> -X)
SHOULDER_L = Vector((0.150, 0.004, 0.642))
ELBOW_L = Vector((0.256, 0.006, 0.530))
WRIST_L = Vector((0.336, -0.014, 0.428))


def get_hand_frame(side: int):
    """Return (wrist_pos, u_axis, s_axis, n_axis) for side=+1 (Left) or -1 (Right).
    u_axis: wrist -> fingertips along forearm.
    s_axis: Thumb (-s, front-ish) -> Pinky (+s, back-ish).
    n_axis: dorsal normal (back of hand, pointing outward/upward).
    """
    if side > 0:
        wrist = WRIST_L.copy()
        elbow = ELBOW_L.copy()
    else:
        wrist = Vector((-WRIST_L.x, WRIST_L.y, WRIST_L.z))
        elbow = Vector((-ELBOW_L.x, ELBOW_L.y, ELBOW_L.z))

    u = (wrist - elbow).normalized()
    raw_s = Vector((-0.24 * side, 0.96, 0.14)).normalized()
    s = (raw_s - u * raw_s.dot(u)).normalized()
    if s.y < 0:
        s = -s
    n = u.cross(s).normalized()
    if n.z < 0:
        n = -n
    return wrist, u, s, n


# 5 Distinct, Countable, Cute Slightly Chubby Gloved Fingers per hand with crisp air gaps!
FINGER_SPECS = [
    # name, base_u, base_s, base_n, splay_deg (- toward thumb/front, + toward pinky/back),
    # curl_deg (toward palm -n), len1, len2, r_base, r_mid, r_tip
    ("Thumb",  0.020, -0.034, -0.004, -48.0, 12.0, 0.024, 0.020, 0.0108, 0.0096, 0.0080),
    ("Index",  0.049, -0.030,  0.001, -17.0,  9.0, 0.027, 0.022, 0.0092, 0.0083, 0.0070),
    ("Middle", 0.052, -0.010,  0.002,  -2.0, 10.0, 0.030, 0.024, 0.0094, 0.0085, 0.0071),
    ("Ring",   0.050,  0.011,  0.001,  12.0, 11.0, 0.027, 0.021, 0.0090, 0.0081, 0.0068),
    ("Pinky",  0.045,  0.030, -0.001,  26.0, 12.0, 0.022, 0.018, 0.0082, 0.0074, 0.0062),
]


def finger_joints(side: int, spec):
    """Return (p0_base, p1_mid, p2_tip, d1, d2) in world space for a finger."""
    _, base_u, base_s, base_n, splay_deg, curl_deg, len1, len2, *_ = spec
    wrist, u, s, n = get_hand_frame(side)
    p0 = wrist + u * base_u + s * base_s + n * base_n
    sa = math.radians(splay_deg)
    ca = math.radians(curl_deg)
    d_us = (u * math.cos(sa) + s * math.sin(sa)).normalized()
    d1 = (d_us * math.cos(ca) - n * math.sin(ca)).normalized()
    p1 = p0 + d1 * len1
    d2 = (d1 * math.cos(math.radians(8.0)) - n * math.sin(math.radians(8.0))).normalized()
    p2 = p1 + d2 * len2
    return p0, p1, p2, d1, d2


# ---------------------------------------------------------------------------
# Pure Python + NumPy + zlib Exact 8-bit PNG Writer
# ---------------------------------------------------------------------------
def write_png_rgba(filepath: str, rgba_bottom_up: np.ndarray):
    """Writes an exact 8-bit RGBA PNG from a bottom-up float32 [0..1] (H, W, 4) array."""
    arr = np.clip(np.round(rgba_bottom_up[::-1] * 255.0), 0, 255).astype(np.uint8)
    h, w, _ = arr.shape
    raw = np.concatenate([np.zeros((h, 1), dtype=np.uint8), arr.reshape(h, w * 4)], axis=1).tobytes()
    comp = zlib.compress(raw, level=6)

    def chunk(ctype: bytes, data: bytes) -> bytes:
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", comp) + chunk(b"IEND", b"")
    with open(filepath, "wb") as f:
        f.write(png_bytes)


def save_rgba_png(name: str, rgba: np.ndarray, filepath: str, colorspace: str = "sRGB"):
    """Writes crisp PNG directly to disk and loads it cleanly into Blender."""
    write_png_rgba(filepath, rgba)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    loaded = bpy.data.images.load(filepath, check_existing=False)
    loaded.name = name
    loaded.colorspace_settings.name = colorspace
    return loaded


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def alpha_blend(dst, color_rgb, alpha):
    a = np.clip(alpha, 0.0, 1.0)[..., None]
    c = np.array(color_rgb, dtype=np.float32)[None, None, :]
    dst[..., :3] = dst[..., :3] * (1.0 - a) + c * a


# ---------------------------------------------------------------------------
# 1. Procedural Painted PBR Texture Generation (Ref Row 3 Matched)
# ---------------------------------------------------------------------------
def generate_all_textures():
    """Paint high-craft stylized chibi textures matching Ref Row 3 and save PNGs to TEX_DIR."""
    imgs = {}

    # 1A. Chibi Face Albedo (2048x2048) + Roughness (1024x1024 Non-Color)
    W, H = 2048, 2048
    u = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    v = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    face = np.ones((H, W, 4), dtype=np.float32)

    # Warm, healthy soft fair chibi peach skin (velvety, never ghostly grey!)
    skin_base = np.array([0.992, 0.848, 0.742], dtype=np.float32)
    skin_warm = np.array([0.955, 0.755, 0.635], dtype=np.float32)
    grad_v = smoothstep(0.16, 0.62, v)
    face[..., :3] = skin_warm * (1.0 - grad_v * 0.62) + skin_base * (grad_v * 0.62)
    # Soft warm center-face luminosity
    dist_center = np.sqrt(((u - 0.50) / 0.19) ** 2 + ((v - 0.42) / 0.22) ** 2)
    alpha_blend(face, [1.00, 0.895, 0.815], 0.36 * (1.0 - smoothstep(0.0, 1.0, dist_center)))

    RW, RH = 1024, 1024
    ru = np.linspace(0.0, 1.0, RW, dtype=np.float32)[None, :]
    rv = np.linspace(0.0, 1.0, RH, dtype=np.float32)[:, None]
    face_rough = np.ones((RH, RW, 4), dtype=np.float32)
    face_rough[..., :3] = 0.70  # velvety soft chibi skin (no harsh plastic specular!)

    # HUGE, round, glossy dark-chocolate anime-chibi eyes + glowing amber crescent + rosy cheeks!
    for sgn in (-1.0, 1.0):
        eu = 0.50 + sgn * 0.068
        ev = 0.440
        rx, ry = 0.044, 0.090  # large, round, expressive chibi eyes!

        # Warm glowing rosy cheek blush ovals right under outer lower eyes
        bu = 0.50 + sgn * 0.104
        bv = 0.338
        bd = np.sqrt(((u - bu) / 0.046) ** 2 + ((v - bv) / 0.032) ** 2)
        blush_a = 0.78 * np.exp(-2.0 * bd * bd)
        alpha_blend(face, [0.99, 0.43, 0.45], blush_a)
        # Cute subtle warm blush highlight
        bd2 = np.sqrt(((u - (bu + sgn * 0.008)) / 0.018) ** 2 + ((v - (bv + 0.006)) / 0.011) ** 2)
        alpha_blend(face, [1.0, 0.78, 0.78], 0.32 * np.exp(-2.8 * bd2 * bd2))

        # Clean white sclera (subtle crisp crescent framing the big dark iris)
        sd = np.sqrt(((u - eu) / (rx * 1.08)) ** 2 + ((v - ev) / (ry * 1.04)) ** 2)
        sclera_m = 1.0 - smoothstep(0.92, 1.02, sd)
        alpha_blend(face, [0.996, 0.992, 0.986], sclera_m)
        # Gentle upper eyelid shadow tint on top of sclera
        lid_sh = sclera_m * smoothstep(ev + ry * 0.15, ev + ry * 1.02, v) * 0.25
        alpha_blend(face, [0.76, 0.62, 0.62], lid_sh)

        # Glossy eyes on roughness map
        rsd = np.sqrt(((ru - eu) / (rx * 1.08)) ** 2 + ((rv - ev) / (ry * 1.05)) ** 2)
        rm = 1.0 - smoothstep(0.90, 1.02, rsd)
        alpha_blend(face_rough, [0.08, 0.08, 0.08], rm)

        # Huge Rich Dark Chocolate-Brown Iris filling most of the eye opening!
        iu = eu - sgn * 0.003
        iv = ev - 0.003
        irx, iry = rx * 0.88, ry * 0.91
        idist = np.sqrt(((u - iu) / irx) ** 2 + ((v - iv) / iry) ** 2)
        iris_m = 1.0 - smoothstep(0.94, 1.02, idist)
        # Deep dark espresso outer iris ring
        alpha_blend(face, [0.11, 0.042, 0.022], iris_m)
        # Rich dark chocolate-chestnut body
        inner_m = 1.0 - smoothstep(0.76, 0.90, idist)
        alpha_blend(face, [0.27, 0.105, 0.045], inner_m)
        # Deep shadow gradient at upper third of iris
        top_grad = iris_m * smoothstep(iv + iry * 0.02, iv + iry * 0.85, v)
        alpha_blend(face, [0.10, 0.038, 0.020], top_grad * 0.72)
        # Luminous warm amber-gold lower crescent glow
        cres_d = np.sqrt(((u - iu) / (irx * 0.76)) ** 2 + ((v - (iv - iry * 0.34)) / (iry * 0.48)) ** 2)
        cres_m = iris_m * (1.0 - smoothstep(0.35, 0.95, cres_d))
        alpha_blend(face, [0.78, 0.41, 0.13], cres_m * 0.92)
        cres_d2 = np.sqrt(((u - iu) / (irx * 0.54)) ** 2 + ((v - (iv - iry * 0.46)) / (iry * 0.28)) ** 2)
        alpha_blend(face, [0.97, 0.70, 0.32], iris_m * (1.0 - smoothstep(0.25, 0.92, cres_d2)) * 0.85)

        # Deep dark pupil
        pdist = np.sqrt(((u - iu) / (irx * 0.44)) ** 2 + ((v - (iv + iry * 0.05)) / (iry * 0.46)) ** 2)
        alpha_blend(face, [0.06, 0.022, 0.016], 1.0 - smoothstep(0.82, 1.02, pdist))

        # Big juicy upper-left white catchlight + crisp lower-right sparkle!
        hd1 = np.sqrt(((u - (iu - 0.013)) / 0.0145) ** 2 + ((v - (iv + 0.028)) / 0.027) ** 2)
        alpha_blend(face, [1.0, 1.0, 1.0], 1.0 - smoothstep(0.72, 1.02, hd1))
        hd2 = np.sqrt(((u - (iu + 0.014)) / 0.0072) ** 2 + ((v - (iv - 0.028)) / 0.0135) ** 2)
        alpha_blend(face, [1.0, 0.995, 0.97], 0.96 * (1.0 - smoothstep(0.68, 1.02, hd2)))
        hd3 = np.sqrt(((u - (iu + 0.015)) / 0.0044) ** 2 + ((v - (iv + 0.022)) / 0.0080) ** 2)
        alpha_blend(face, [1.0, 1.0, 1.0], 0.85 * (1.0 - smoothstep(0.68, 1.0, hd3)))

        # Plush, soft dark-chocolate curved upper eyelash arch hugging eye top
        dx_lash = (u - eu) / (rx * 1.18)
        arch_v = ev + ry * (1.02 - 0.86 * dx_lash * dx_lash) + sgn * 0.005 * dx_lash
        lash_thick = 0.018 * np.clip(1.0 - 0.48 * dx_lash * dx_lash, 0.22, 1.0)
        lash_band = (np.abs(dx_lash) < 1.05).astype(np.float32) * (1.0 - smoothstep(0.84, 1.05, np.abs(dx_lash)))
        lash_m = lash_band * (1.0 - smoothstep(lash_thick * 0.62, lash_thick * 1.15, np.abs(v - arch_v)))
        alpha_blend(face, [0.14, 0.055, 0.028], lash_m)

        # Cute delicate outer eyelash wing flick
        fd = np.sqrt(((u - (eu + sgn * (rx * 1.15))) / 0.011) ** 2 + ((v - (ev + ry * 0.26)) / 0.007) ** 2)
        alpha_blend(face, [0.14, 0.055, 0.028], 0.88 * (1.0 - smoothstep(0.62, 1.05, fd)))

        # Soft lower lash rim hint (very gentle warm brown)
        low_v = ev - ry * (1.02 - 0.82 * dx_lash * dx_lash)
        low_m = (1.0 - smoothstep(0.55, 0.88, np.abs(dx_lash))) * (1.0 - smoothstep(0.0022, 0.0052, np.abs(v - low_v)))
        alpha_blend(face, [0.36, 0.18, 0.12], low_m * 0.42)

        # Soft curved chestnut eyebrows nestled gently right below bang fringe
        bu_c = eu - sgn * 0.002
        dx_br = (u - bu_c) / 0.034
        br_v = ev + ry * 1.32 - 0.016 * dx_br * dx_br
        br_mask = (1.0 - smoothstep(0.72, 1.02, np.abs(dx_br))) * (1.0 - smoothstep(0.0065, 0.0115, np.abs(v - br_v)))
        alpha_blend(face, [0.40, 0.19, 0.085], br_mask * 0.92)

    # Tiny cute button nose peach shadow dot
    nd = np.sqrt(((u - 0.50) / 0.009) ** 2 + ((v - 0.362) / 0.0065) ** 2)
    alpha_blend(face, [0.85, 0.58, 0.48], 0.38 * (1.0 - smoothstep(0.2, 1.0, nd)))

    # Joyful, expressive open D-shaped chibi smile (warm cherry-dark-red + pink tongue!)
    mu, mv_top = 0.50, 0.312
    mw, mh = 0.041, 0.068
    dx_m = (u - mu) / mw
    top_y = mv_top - 0.008 * (1.0 - dx_m * dx_m)
    bot_y = mv_top - mh * np.sqrt(np.clip(1.0 - dx_m * dx_m, 0.0, 1.0))
    in_x = (np.abs(dx_m) < 0.995).astype(np.float32)
    mouth_inside = in_x * smoothstep(bot_y - 0.003, bot_y + 0.003, v) * (1.0 - smoothstep(top_y - 0.003, top_y + 0.003, v))
    alpha_blend(face, [0.54, 0.11, 0.14], mouth_inside)
    # Cute rosy-pink curved tongue
    td = np.sqrt(((u - mu) / (mw * 0.84)) ** 2 + ((v - (mv_top - mh * 0.92)) / (mh * 0.62)) ** 2)
    alpha_blend(face, [0.98, 0.48, 0.55], mouth_inside * (1.0 - smoothstep(0.76, 0.98, td)))
    # Soft warm-brown upper smile lip outline
    top_line = (1.0 - smoothstep(0.86, 1.06, np.abs(dx_m))) * (1.0 - smoothstep(0.0024, 0.0058, np.abs(v - top_y)))
    alpha_blend(face, [0.38, 0.15, 0.12], top_line * 0.92)
    bot_line = in_x * (1.0 - smoothstep(0.0020, 0.0048, np.abs(v - bot_y)))
    alpha_blend(face, [0.48, 0.19, 0.16], bot_line * 0.65)
    # Mouth roughness slightly smoother than velvety skin
    rm_d = np.sqrt(((ru - mu) / mw) ** 2 + ((rv - (mv_top - mh * 0.45)) / (mh * 0.6)) ** 2)
    alpha_blend(face_rough, [0.36, 0.36, 0.36], 1.0 - smoothstep(0.75, 1.0, rm_d))

    imgs["face_albedo"] = save_rgba_png("T_ReindeerGirl_Face", face, os.path.join(TEX_DIR, "T_ReindeerGirl_Face.png"), "sRGB")
    imgs["face_rough"] = save_rgba_png("T_ReindeerGirl_Face_Roughness", face_rough, os.path.join(TEX_DIR, "T_ReindeerGirl_Face_Roughness.png"), "Non-Color")

    # 1B. Soft Chibi Skin (512x512)
    S = 512
    sv = np.linspace(0.0, 1.0, S, dtype=np.float32)[:, None]
    skin_tex = np.ones((S, S, 4), dtype=np.float32)
    skin_tex[..., :3] = skin_warm * (1.0 - sv * 0.45) + skin_base * (sv * 0.45)
    imgs["skin"] = save_rgba_png("T_ReindeerGirl_Skin", skin_tex, os.path.join(TEX_DIR, "T_ReindeerGirl_Skin.png"), "sRGB")

    # 1C. Rich Glossy Chestnut-Brown Curly Hair Texture (1024x1024)
    HW = 1024
    hu = np.linspace(0.0, 1.0, HW, dtype=np.float32)[None, :]
    hv = np.linspace(0.0, 1.0, HW, dtype=np.float32)[:, None]
    hair = np.ones((HW, HW, 4), dtype=np.float32)
    strands = (
        0.5
        + 0.24 * np.sin(hu * 2.0 * np.pi * 22.0 + 0.7 * np.sin(hv * 5.0 * np.pi))
        + 0.16 * np.sin(hu * 2.0 * np.pi * 49.0 - 0.5 * np.cos(hv * 7.0 * np.pi))
        + 0.10 * np.sin(hu * 2.0 * np.pi * 89.0)
    )
    deep_chestnut = np.array([0.24, 0.10, 0.042], dtype=np.float32)
    mid_chestnut = np.array([0.52, 0.24, 0.105], dtype=np.float32)
    warm_caramel = np.array([0.86, 0.52, 0.25], dtype=np.float32)
    # Soft glossy anime angel-ring sheen band + warm tip/root depth
    halo = np.exp(-((hv - 0.62) / 0.17) ** 2) * (0.55 + 0.45 * strands)
    halo2 = np.exp(-((hv - 0.34) / 0.14) ** 2) * (0.45 + 0.55 * strands) * 0.35
    t_base = np.clip(0.30 + 0.58 * strands * (0.62 + 0.38 * hv), 0.0, 1.0)[..., None]
    hair[..., :3] = deep_chestnut * (1.0 - t_base) + mid_chestnut * t_base
    alpha_blend(hair, warm_caramel, np.clip(halo * 0.64 + halo2, 0.0, 0.82))
    imgs["hair"] = save_rgba_png("T_ReindeerGirl_Hair", hair, os.path.join(TEX_DIR, "T_ReindeerGirl_Hair.png"), "sRGB")

    # 1D. Rich Crimson Dress & Cape Texture with Crisp Winter Snowflake Filigree (2048x2048)
    CW = 2048
    cu = np.linspace(0.0, 1.0, CW, dtype=np.float32)[None, :]
    cv = np.linspace(0.0, 1.0, CW, dtype=np.float32)[:, None]
    cloth = np.ones((CW, CW, 4), dtype=np.float32)
    red_deep = np.array([0.36, 0.020, 0.028], dtype=np.float32)
    red_bright = np.array([0.68, 0.048, 0.056], dtype=np.float32)
    weave = 0.5 + 0.25 * np.sin(cu * 240.0 * np.pi) * np.sin(cv * 240.0 * np.pi)
    folds = 0.5 + 0.5 * np.sin(cu * 24.0 * np.pi)
    shading = np.clip(0.34 + 0.46 * smoothstep(0.05, 0.85, cv) + 0.14 * folds + 0.04 * weave, 0.0, 1.0)[..., None]
    cloth[..., :3] = red_deep * (1.0 - shading) + red_bright * shading

    # Left half (Dress): crisp white festive trim scallops + delicate dots near hem
    in_left = (cu < 0.49).astype(np.float32)
    lace_v = 0.14 + 0.013 * np.abs(np.sin(cu * 24.0 * np.pi))
    lace_line = in_left * (1.0 - smoothstep(0.0026, 0.0056, np.abs(cv - lace_v)))
    alpha_blend(cloth, [0.99, 0.98, 0.97], lace_line * 0.94)
    dot_phase = (cu * 24.0) % 1.0 - 0.5
    dot_d = np.sqrt((dot_phase / 0.17) ** 2 + ((cv - 0.188) / 0.010) ** 2)
    alpha_blend(cloth, [0.99, 0.98, 0.97], in_left * (1.0 - smoothstep(0.68, 1.0, dot_d)) * 0.92)
    # Subtle festive gold/white vertical ribbon pipings on dress bodice/skirt front
    for stripe_u in (0.115, 0.135):
        st_m = in_left * (1.0 - smoothstep(0.0018, 0.0038, np.abs(cu - stripe_u))) * smoothstep(0.14, 0.18, cv) * (1.0 - smoothstep(0.55, 0.62, cv))
        alpha_blend(cloth, [0.98, 0.84, 0.46], st_m * 0.55)

    # Right half (Back Cape): Crisp Ornate Festive White Snowflake / Winter Filigree Emblem (Ref Row 3 Back!)
    # Aspect-compensated cleanly for flared back cape UV [0.52..0.98] x [0..1]
    sx0, sy0 = 0.75, 0.37
    dx = (cu - sx0) / 0.056
    dy = (cv - sy0) / 0.195
    r = np.sqrt(dx * dx + dy * dy)
    in_right = (cu >= 0.51).astype(np.float32)

    snow_mask = np.zeros((CW, CW), dtype=np.float32)
    # 8-fold ornate Nordic snowflake / winter filigree arms
    for k in range(8):
        a = k * (math.pi / 4.0)
        ca, sa = math.cos(a), math.sin(a)
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        # Slightly taller upright vertical axis for graceful fleur-snowflake look matching Ref Row 3!
        is_vert = (k in (2, 6))
        is_card = (k % 2 == 0)
        arm_len = 1.08 if is_vert else (0.90 if is_card else 0.66)
        arm_w = 0.062 if is_card else 0.048
        stem = (lx > 0.0) & (lx < arm_len)
        stem_m = stem.astype(np.float32) * (1.0 - smoothstep(arm_w * 0.52, arm_w, np.abs(ly)))
        snow_mask = np.maximum(snow_mask, stem_m)

        # Diamond / fleur-de-lis tip
        tip_d = np.abs(lx - arm_len) * 1.05 + np.abs(ly) * 1.55
        snow_mask = np.maximum(snow_mask, 1.0 - smoothstep(0.105, 0.155, tip_d))

        # Delicate twin chevron branches along each arm
        for bpos, blen in ((0.36, 0.27), (0.64, 0.22)):
            if bpos >= arm_len - 0.08:
                continue
            for bsgn in (-1.0, 1.0):
                bx = lx - bpos
                by = ly * bsgn
                proj = (bx + by) * 0.7071
                perp = np.abs(bx - by) * 0.7071
                bm = ((proj > 0.0) & (proj < blen)).astype(np.float32) * (1.0 - smoothstep(0.028, 0.048, perp))
                snow_mask = np.maximum(snow_mask, bm)

    # Central crisp jewel diamond + ring
    snow_mask = np.maximum(snow_mask, 1.0 - smoothstep(0.032, 0.056, np.abs(r - 0.18)))
    snow_mask = np.maximum(snow_mask, 1.0 - smoothstep(0.070, 0.105, r))

    # Flanking tiny festive snow-stars & snow-dots around cape back
    for star_u, star_v, star_su, star_sv in (
        (0.662, 0.26, 0.015, 0.044), (0.838, 0.26, 0.015, 0.044),
        (0.680, 0.50, 0.011, 0.032), (0.820, 0.50, 0.011, 0.032),
        (0.630, 0.36, 0.010, 0.028), (0.870, 0.36, 0.010, 0.028),
        (0.600, 0.22, 0.008, 0.022), (0.900, 0.22, 0.008, 0.022),
    ):
        sdx = (cu - star_u) / star_su
        sdy = (cv - star_v) / star_sv
        star_m = 1.0 - smoothstep(0.55, 0.95, np.abs(sdx) ** 0.65 + np.abs(sdy) ** 0.65)
        snow_mask = np.maximum(snow_mask, star_m)

    # Crisp delicate white scallop line right above cape fur hem
    cape_lace_v = 0.115 + 0.010 * np.abs(np.sin((cu - 0.5) * 28.0 * np.pi))
    cape_lace = in_right * (1.0 - smoothstep(0.0025, 0.0055, np.abs(cv - cape_lace_v)))
    snow_mask = np.maximum(snow_mask, cape_lace * 0.92)

    alpha_blend(cloth, [0.995, 0.990, 0.985], in_right * snow_mask * 0.98)
    imgs["outfit_red"] = save_rgba_png("T_ReindeerGirl_CapeDress", cloth, os.path.join(TEX_DIR, "T_ReindeerGirl_CapeDress.png"), "sRGB")

    # 1E. Plush Fluffy White Fur Texture (512x512)
    FW = 512
    fu = np.linspace(0.0, 1.0, FW, dtype=np.float32)[None, :]
    fv = np.linspace(0.0, 1.0, FW, dtype=np.float32)[:, None]
    fur = np.ones((FW, FW, 4), dtype=np.float32)
    tuft = (
        0.5
        + 0.24 * np.sin(fu * 16.0 * np.pi) * np.cos(fv * 14.0 * np.pi)
        + 0.16 * np.sin(fu * 37.0 * np.pi + fv * 27.0 * np.pi)
        + 0.10 * np.cos(fv * 51.0 * np.pi)
    )
    fur_lo = np.array([0.925, 0.912, 0.905], dtype=np.float32)
    fur_hi = np.array([0.996, 0.994, 0.990], dtype=np.float32)
    ft = np.clip(tuft, 0.0, 1.0)[..., None]
    fur[..., :3] = fur_lo * (1.0 - ft) + fur_hi * ft
    imgs["white_fur"] = save_rgba_png("T_ReindeerGirl_WhiteFur", fur, os.path.join(TEX_DIR, "T_ReindeerGirl_WhiteFur.png"), "sRGB")

    # 1F. Rich Warm Chestnut-Brown Leather / Gloves / Boots / Belt (1024x1024)
    LW = 1024
    lu = np.linspace(0.0, 1.0, LW, dtype=np.float32)[None, :]
    lv = np.linspace(0.0, 1.0, LW, dtype=np.float32)[:, None]
    leather = np.ones((LW, LW, 4), dtype=np.float32)
    grain = 0.5 + 0.24 * np.sin(lu * 64.0 * np.pi) * np.sin(lv * 64.0 * np.pi) + 0.14 * np.cos(lu * 19.0 * np.pi + lv * 23.0 * np.pi)
    lt = np.clip(0.32 + 0.42 * lv + 0.15 * grain, 0.0, 1.0)[..., None]
    br_lo = np.array([0.26, 0.125, 0.055], dtype=np.float32)
    br_hi = np.array([0.52, 0.265, 0.125], dtype=np.float32)
    leather[..., :3] = br_lo * (1.0 - lt) + br_hi * lt
    imgs["leather"] = save_rgba_png("T_ReindeerGirl_Leather", leather, os.path.join(TEX_DIR, "T_ReindeerGirl_Leather.png"), "sRGB")

    # 1G. Dark Sole Leather (256x256)
    DW = 256
    sole = np.ones((DW, DW, 4), dtype=np.float32)
    sole[..., :3] = np.array([0.16, 0.08, 0.04], dtype=np.float32)
    imgs["sole"] = save_rgba_png("T_ReindeerGirl_Sole", sole, os.path.join(TEX_DIR, "T_ReindeerGirl_Sole.png"), "sRGB")

    # 1H. Warm Reindeer Antler Texture (512x512)
    AW = 512
    av = np.linspace(0.0, 1.0, AW, dtype=np.float32)[:, None]
    au = np.linspace(0.0, 1.0, AW, dtype=np.float32)[None, :]
    antler = np.ones((AW, AW, 4), dtype=np.float32)
    at = np.clip(av * 0.85 + 0.10 + 0.05 * np.sin(au * 22.0 * np.pi), 0.0, 1.0)[..., None]
    ant_lo = np.array([0.38, 0.20, 0.09], dtype=np.float32)
    ant_hi = np.array([0.68, 0.44, 0.24], dtype=np.float32)
    antler[..., :3] = ant_lo * (1.0 - at) + ant_hi * at
    imgs["antler"] = save_rgba_png("T_ReindeerGirl_Antler", antler, os.path.join(TEX_DIR, "T_ReindeerGirl_Antler.png"), "sRGB")

    # 1I. Vivid Festive Holly Green Leaves (512x512)
    holly = np.ones((AW, AW, 4), dtype=np.float32)
    vein = 1.0 - smoothstep(0.02, 0.075, np.abs(au - 0.5))
    h_lo = np.array([0.07, 0.38, 0.11], dtype=np.float32)
    h_hi = np.array([0.22, 0.68, 0.19], dtype=np.float32)
    ht = np.clip(0.32 + 0.46 * av + 0.28 * vein, 0.0, 1.0)[..., None]
    holly[..., :3] = h_lo * (1.0 - ht) + h_hi * ht
    imgs["holly"] = save_rgba_png("T_ReindeerGirl_Holly", holly, os.path.join(TEX_DIR, "T_ReindeerGirl_Holly.png"), "sRGB")

    # 1J. Glossy Bright Red Berries (256x256)
    berry = np.ones((DW, DW, 4), dtype=np.float32)
    berry[..., :3] = np.array([0.88, 0.07, 0.09], dtype=np.float32)
    imgs["berry"] = save_rgba_png("T_ReindeerGirl_Berry", berry, os.path.join(TEX_DIR, "T_ReindeerGirl_Berry.png"), "sRGB")

    # 1K. Festive Gold (256x256)
    gold = np.ones((DW, DW, 4), dtype=np.float32)
    gold[..., :3] = np.array([0.97, 0.78, 0.24], dtype=np.float32)
    imgs["gold"] = save_rgba_png("T_ReindeerGirl_Gold", gold, os.path.join(TEX_DIR, "T_ReindeerGirl_Gold.png"), "sRGB")

    # 1L. Warm Cream Stockings (256x256)
    stock = np.ones((DW, DW, 4), dtype=np.float32)
    stock[..., :3] = np.array([0.98, 0.93, 0.89], dtype=np.float32)
    imgs["stockings"] = save_rgba_png("T_ReindeerGirl_Stockings", stock, os.path.join(TEX_DIR, "T_ReindeerGirl_Stockings.png"), "sRGB")

    return imgs


# ---------------------------------------------------------------------------
# 2. PBR Material Builder (strict glTF 2.0 compatible Image -> Principled BSDF)
# ---------------------------------------------------------------------------
def make_pbr_mat(name: str, albedo_img, roughness=0.55, metallic=0.0, rough_img=None, sheen=0.0):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if sheen > 0.0 and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 120)
    tex.image = albedo_img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_img is not None:
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.location = (-260, -160)
        rtex.image = rough_img
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def create_all_materials(imgs):
    return {
        "M_Face": make_pbr_mat("M_Face", imgs["face_albedo"], roughness=0.70, metallic=0.0, rough_img=imgs["face_rough"]),
        "M_Skin": make_pbr_mat("M_Skin", imgs["skin"], roughness=0.70, metallic=0.0),
        "M_Hair": make_pbr_mat("M_Hair", imgs["hair"], roughness=0.35, metallic=0.0),
        "M_OutfitRed": make_pbr_mat("M_OutfitRed", imgs["outfit_red"], roughness=0.66, metallic=0.0, sheen=0.25),
        "M_WhiteFur": make_pbr_mat("M_WhiteFur", imgs["white_fur"], roughness=0.88, metallic=0.0, sheen=0.45),
        "M_LeatherBrown": make_pbr_mat("M_LeatherBrown", imgs["leather"], roughness=0.48, metallic=0.0),
        "M_Sole": make_pbr_mat("M_Sole", imgs["sole"], roughness=0.70, metallic=0.0),
        "M_Antler": make_pbr_mat("M_Antler", imgs["antler"], roughness=0.50, metallic=0.0),
        "M_HollyGreen": make_pbr_mat("M_HollyGreen", imgs["holly"], roughness=0.30, metallic=0.0),
        "M_BerryRed": make_pbr_mat("M_BerryRed", imgs["berry"], roughness=0.14, metallic=0.0),
        "M_Gold": make_pbr_mat("M_Gold", imgs["gold"], roughness=0.18, metallic=0.92),
        "M_Stockings": make_pbr_mat("M_Stockings", imgs["stockings"], roughness=0.74, metallic=0.0),
    }


# ---------------------------------------------------------------------------
# 3. Clean BMesh Primitives (ZERO n-gons, ZERO zero-area UV faces, manifold!)
# ---------------------------------------------------------------------------
class TaggedMeshBuilder:
    def __init__(self, name: str, mat_list: list):
        self.name = name
        self.mat_list = mat_list
        self.mat_index = {m.name: i for i, m in enumerate(mat_list)}
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.vert_tags = {}

    def _tag_verts(self, verts, tag, extra=None):
        for v in verts:
            self.vert_tags[v] = (tag, extra)

    def add_uv_ellipsoid(self, center, radii, segs=24, rings=16, mat_name="M_Skin",
                         part_tag="Head", extra=None, deform_fn=None):
        """Creates a closed quad/tri UV ellipsoid with strictly non-zero-area UVs."""
        cx, cy, cz = center
        rx, ry, rz = radii
        ring_verts = []
        all_verts = []

        p_bot = Vector((cx, cy, cz - rz))
        if deform_fn:
            p_bot = deform_fn(p_bot, 0.0, 0.0)
        v_bot = self.bm.verts.new(p_bot)
        all_verts.append(v_bot)

        for r in range(1, rings):
            theta = math.pi * r / rings
            st = math.sin(theta)
            ct = -math.cos(theta)
            row = []
            for s in range(segs):
                phi = 2.0 * math.pi * s / segs
                p = Vector((cx + rx * st * math.cos(phi), cy + ry * st * math.sin(phi), cz + rz * ct))
                if deform_fn:
                    p = deform_fn(p, s / segs, r / rings)
                v = self.bm.verts.new(p)
                row.append(v)
                all_verts.append(v)
            ring_verts.append(row)

        p_top = Vector((cx, cy, cz + rz))
        if deform_fn:
            p_top = deform_fn(p_top, 0.0, 1.0)
        v_top = self.bm.verts.new(p_top)
        all_verts.append(v_top)

        faces = []
        for s in range(segs):
            s2 = (s + 1) % segs
            faces.append((self.bm.faces.new((v_bot, ring_verts[0][s2], ring_verts[0][s])), "bot", s))
        for r in range(len(ring_verts) - 1):
            for s in range(segs):
                s2 = (s + 1) % segs
                faces.append((self.bm.faces.new((
                    ring_verts[r][s], ring_verts[r][s2],
                    ring_verts[r + 1][s2], ring_verts[r + 1][s]
                )), "mid", s))
        for s in range(segs):
            s2 = (s + 1) % segs
            faces.append((self.bm.faces.new((ring_verts[-1][s], ring_verts[-1][s2], v_top)), "top", s))

        self._tag_verts(all_verts, part_tag, extra)
        mi = self.mat_index[mat_name]
        for f, kind, s in faces:
            f.material_index = mi
            f.smooth = True
            us, vs = [], []
            for loop in f.loops:
                d = loop.vert.co - Vector(center)
                u_val = 0.5 + math.atan2(d.x, -d.y) / (2.0 * math.pi)
                v_val = 0.5 + math.asin(max(-0.998, min(0.998, d.z / (max(rz, 1e-4) * 1.04)))) / math.pi
                us.append(u_val)
                vs.append(v_val)
            if kind == "bot":
                us[0] = 0.5 * (us[1] + us[2])
                vs[0] = 0.002
            elif kind == "top":
                us[2] = 0.5 * (us[0] + us[1])
                vs[2] = 0.998
            if max(us) - min(us) > 0.5:
                us = [u_val + 1.0 if u_val < 0.5 else u_val for u_val in us]
                if kind == "bot":
                    us[0] = 0.5 * (us[1] + us[2])
                elif kind == "top":
                    us[2] = 0.5 * (us[0] + us[1])
            for loop, u_val, v_val in zip(f.loops, us, vs):
                loop[self.uv_layer].uv = (u_val, v_val)
        return all_verts

    def add_tube_chain(self, points, radii, segs=12, mat_name="M_Hair",
                       part_tag="Hair", extra=None, cap_start=True, cap_end=True,
                       oval_xy=(1.0, 1.0), fluff_amp=0.0, fluff_freq=6, puff_lobes=0,
                       puff_amp=0.0, uv_u_range=(0.0, 1.0), uv_v_range=(0.0, 1.0),
                       cap_round=0.65, ref_axis=None):
        """Sweeps a clean, manifold, quad-dominant closed tube with optional cloud-puff billowing."""
        n_pts = len(points)
        assert n_pts >= 2 and len(radii) == n_pts

        tangents = []
        for i in range(n_pts):
            if i == 0:
                t = (points[1] - points[0]).normalized()
            elif i == n_pts - 1:
                t = (points[-1] - points[-2]).normalized()
            else:
                t = (points[i + 1] - points[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0, 0, 1))
            tangents.append(t)

        if ref_axis is not None:
            ref = Vector(ref_axis).normalized()
            if abs(ref.dot(tangents[0])) > 0.92:
                ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
        else:
            ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))

        n0 = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
        normals = [n0]
        binormals = [tangents[0].cross(n0).normalized()]
        for i in range(1, n_pts):
            rot = tangents[i - 1].rotation_difference(tangents[i])
            ni = (rot @ normals[-1]).normalized()
            ni = (ni - tangents[i] * ni.dot(tangents[i])).normalized()
            normals.append(ni)
            binormals.append(tangents[i].cross(ni).normalized())

        rings_v = []
        all_verts = []
        ox, oy = oval_xy

        for i in range(n_pts):
            p = points[i]
            frac = i / max(1, n_pts - 1)
            # Smooth pillowy C-infinity cloud-puff scallop modulation (zero sharp cusps!)
            puff = 1.0
            if puff_lobes > 0 and puff_amp > 0.0:
                puff = 1.0 + puff_amp * 0.5 * (math.sin(2.0 * math.pi * frac * puff_lobes) + 0.35 * math.cos(4.0 * math.pi * frac * puff_lobes))
            r = radii[i] * puff
            ni, bi = normals[i], binormals[i]
            row = []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                fl = 1.0 + fluff_amp * math.sin(ang * fluff_freq + frac * 10.0) * math.sin(max(0.08, frac) * math.pi)
                pos = p + ni * (math.cos(ang) * r * ox * fl) + bi * (math.sin(ang) * r * oy * fl)
                v = self.bm.verts.new(pos)
                row.append(v)
                all_verts.append(v)
            rings_v.append(row)

        u0, u1 = uv_u_range
        v0, v1 = uv_v_range
        mi = self.mat_index[mat_name]

        def ring_v(idx):
            return v0 + (0.04 + 0.92 * (idx / max(1, n_pts - 1))) * (v1 - v0)

        for i in range(n_pts - 1):
            va, vb = ring_v(i), ring_v(i + 1)
            for s in range(segs):
                s2 = (s + 1) % segs
                ua = u0 + (s / segs) * (u1 - u0)
                ub = u0 + ((s + 1) / segs) * (u1 - u0)
                f = self.bm.faces.new((
                    rings_v[i][s], rings_v[i][s2],
                    rings_v[i + 1][s2], rings_v[i + 1][s]
                ))
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    loop[self.uv_layer].uv = uv

        if cap_start:
            v_start = self.bm.verts.new(points[0] - tangents[0] * (radii[0] * cap_round))
            all_verts.append(v_start)
            va = ring_v(0)
            vp = v0 + 0.005 * (v1 - v0)
            for s in range(segs):
                s2 = (s + 1) % segs
                ua = u0 + (s / segs) * (u1 - u0)
                ub = u0 + ((s + 1) / segs) * (u1 - u0)
                f = self.bm.faces.new((v_start, rings_v[0][s2], rings_v[0][s]))
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, [(0.5 * (ua + ub), vp), (ub, va), (ua, va)]):
                    loop[self.uv_layer].uv = uv

        if cap_end:
            v_end = self.bm.verts.new(points[-1] + tangents[-1] * (radii[-1] * cap_round))
            all_verts.append(v_end)
            va = ring_v(n_pts - 1)
            vp = v0 + 0.995 * (v1 - v0)
            for s in range(segs):
                s2 = (s + 1) % segs
                ua = u0 + (s / segs) * (u1 - u0)
                ub = u0 + ((s + 1) / segs) * (u1 - u0)
                f = self.bm.faces.new((rings_v[-1][s], rings_v[-1][s2], v_end))
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, [(ua, va), (ub, va), (0.5 * (ua + ub), vp)]):
                    loop[self.uv_layer].uv = uv

        self._tag_verts(all_verts, part_tag, extra)
        return all_verts

    def add_closed_ring_tube(self, points, radii, segs=12, mat_name="M_WhiteFur",
                             part_tag="Torso", extra=None, fluff_amp=0.18, fluff_lobes=14,
                             cloud_scallop=0.0):
        """Manifold closed ring tube with optional plump cloud-puff fur scallops."""
        n_pts = len(points)
        rings_v = []
        all_verts = []
        for i in range(n_pts):
            p_prev = points[(i - 1) % n_pts]
            p_next = points[(i + 1) % n_pts]
            t = (p_next - p_prev).normalized()
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))
            ni = (ref - t * ref.dot(t)).normalized()
            bi = t.cross(ni).normalized()
            r_base = radii[i]
            # Smooth C-infinity pillowy cloud-puff scallops (rounded fur tufts, zero spiky cusps!)
            fl_ring = (
                1.0
                + (fluff_amp * 0.65 + cloud_scallop * 0.55) * math.sin(2.0 * math.pi * i * fluff_lobes / n_pts)
                + (cloud_scallop * 0.22) * math.cos(4.0 * math.pi * i * fluff_lobes / n_pts)
            )
            row = []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                fl_s = 1.0 + fluff_amp * 0.35 * math.cos(ang * 3.0 + i * 0.85)
                r = r_base * fl_ring * fl_s
                pos = points[i] + ni * (math.cos(ang) * r) + bi * (math.sin(ang) * r)
                v = self.bm.verts.new(pos)
                row.append(v)
                all_verts.append(v)
            rings_v.append(row)

        mi = self.mat_index[mat_name]
        for i in range(n_pts):
            i2 = (i + 1) % n_pts
            u_a, u_b = i / n_pts, (i + 1) / n_pts
            for s in range(segs):
                s2 = (s + 1) % segs
                v_a, v_b = s / segs, (s + 1) / segs
                f = self.bm.faces.new((
                    rings_v[i][s], rings_v[i][s2],
                    rings_v[i2][s2], rings_v[i2][s]
                ))
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, [(u_a, v_a), (u_a, v_b), (u_b, v_b), (u_b, v_a)]):
                    loop[self.uv_layer].uv = uv

        self._tag_verts(all_verts, part_tag, extra)
        return all_verts

    def add_helical_curl(self, p_start, p_mid, p_end, coil_r_max, turns, phase0,
                         tube_r_base, mat_name="M_Hair", part_tag="HairSide.L",
                         extra=None, steps=32, segs=10, spin=1.0, oval_xy=(1.22, 0.80)):
        """Sweeps a genuinely bouncy 3D helical corkscrew curl ringlet along a curved spine!"""
        pts = []
        rads = []
        for k in range(steps):
            t = k / (steps - 1)
            mt = 1.0 - t
            # Quadratic Bezier spine
            spine = (mt * mt) * p_start + (2.0 * mt * t) * p_mid + (t * t) * p_end
            # Spine tangent
            tang = (2.0 * mt * (p_mid - p_start) + 2.0 * t * (p_end - p_mid))
            if tang.length < 1e-6:
                tang = Vector((0, 0, -1))
            else:
                tang.normalize()
            ref = Vector((0, 1, 0)) if abs(tang.y) < 0.85 else Vector((1, 0, 0))
            e1 = (ref - tang * ref.dot(tang)).normalized()
            e2 = tang.cross(e1).normalized()

            # Smooth ramp-up from skull root -> big bouncy coil in lower 75% -> cute curled tip!
            coil_env = math.sin(min(1.0, t * 1.18) * math.pi * 0.5) * (1.0 - 0.25 * (t ** 3))
            cr = coil_r_max * coil_env
            ang = phase0 + spin * (2.0 * math.pi * turns * (t ** 1.08))
            p = spine + e1 * (cr * math.cos(ang)) + e2 * (cr * math.sin(ang))
            pts.append(p)

            # Plump ribbon curl tapering gently toward cute rounded tip
            tr = tube_r_base * (0.72 + 0.36 * math.sin(t * math.pi)) * (1.0 - 0.42 * (t ** 2.6))
            rads.append(max(0.013, tr))

        return self.add_tube_chain(
            pts, rads, segs=segs, mat_name=mat_name, part_tag=part_tag,
            extra=extra, oval_xy=oval_xy, cap_round=0.72
        )

    def add_lathe_solid(self, z_r_profile, segs=32, mat_name="M_OutfitRed",
                        part_tag="Skirt", extra=None, pleat_amp=0.0, pleat_count=10,
                        oval_xy=(1.0, 1.0), center_xy=(0.0, 0.0), uv_u_range=(0.0, 0.48),
                        cap_bot=True, cap_top=True):
        """Creates a closed manifold lathe solid with strictly non-zero-area cap UVs."""
        n_rings = len(z_r_profile)
        ox, oy = oval_xy
        cx, cy = center_xy
        rings_v = []
        all_verts = []
        for ri, (z, r) in enumerate(z_r_profile):
            frac = ri / max(1, n_rings - 1)
            row = []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                pl = 1.0 + pleat_amp * (1.0 - frac) * math.cos(ang * pleat_count)
                x = cx + r * ox * pl * math.cos(ang)
                y = cy + r * oy * pl * math.sin(ang)
                v = self.bm.verts.new((x, y, z))
                row.append(v)
                all_verts.append(v)
            rings_v.append(row)

        u0, u1 = uv_u_range
        mi = self.mat_index[mat_name]

        def rv(idx):
            return 0.04 + 0.92 * (idx / max(1, n_rings - 1))

        for ri in range(n_rings - 1):
            va, vb = rv(ri), rv(ri + 1)
            for s in range(segs):
                s2 = (s + 1) % segs
                ua = u0 + (s / segs) * (u1 - u0)
                ub = u0 + ((s + 1) / segs) * (u1 - u0)
                f = self.bm.faces.new((
                    rings_v[ri][s], rings_v[ri][s2],
                    rings_v[ri + 1][s2], rings_v[ri + 1][s]
                ))
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    loop[self.uv_layer].uv = uv

        if cap_bot:
            v_b = self.bm.verts.new((cx, cy, z_r_profile[0][0]))
            all_verts.append(v_b)
            va = rv(0)
            for s in range(segs):
                s2 = (s + 1) % segs
                ua = u0 + (s / segs) * (u1 - u0)
                ub = u0 + ((s + 1) / segs) * (u1 - u0)
                f = self.bm.faces.new((v_b, rings_v[0][s2], rings_v[0][s]))
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, [(0.5 * (ua + ub), 0.005), (ub, va), (ua, va)]):
                    loop[self.uv_layer].uv = uv

        if cap_top:
            v_t = self.bm.verts.new((cx, cy, z_r_profile[-1][0]))
            all_verts.append(v_t)
            va = rv(n_rings - 1)
            for s in range(segs):
                s2 = (s + 1) % segs
                ua = u0 + (s / segs) * (u1 - u0)
                ub = u0 + ((s + 1) / segs) * (u1 - u0)
                f = self.bm.faces.new((rings_v[-1][s], rings_v[-1][s2], v_t))
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, [(ua, va), (ub, va), (0.5 * (ua + ub), 0.995)]):
                    loop[self.uv_layer].uv = uv

        self._tag_verts(all_verts, part_tag, extra)
        return all_verts

    def add_cape_shell(self, mat_name="M_OutfitRed", part_tag="Cape"):
        """Thick closed manifold festive shoulder cape open in front (-Y), snowflake on back (+Y)."""
        n_v = 16
        n_u = 32
        thick = 0.013

        outer_grid = []
        inner_grid = []
        all_verts = []

        for iv in range(n_v):
            fv = iv / (n_v - 1)
            open_half = math.radians(56.0 * (1.0 - fv) + 22.0 * fv)
            ang_start = -math.pi / 2.0 + open_half
            ang_end = 3.0 * math.pi / 2.0 - open_half

            z_back_bot = 0.258
            z_front_bot = 0.312
            z_top = 0.692
            r_top = 0.136
            r_mid = 0.268
            r_bot = 0.335

            o_row, i_row = [], []
            for iu in range(n_u):
                fu = iu / (n_u - 1)
                ang = ang_start + fu * (ang_end - ang_start)
                ca, sa = math.cos(ang), math.sin(ang)
                backness = 0.5 + 0.5 * sa
                z_bot = z_front_bot * (1.0 - backness) + z_back_bot * backness
                z = z_bot + (z_top - z_bot) * (fv ** 0.88)
                if fv > 0.72:
                    t = (fv - 0.72) / 0.28
                    r = r_mid * (1.0 - t * t) + r_top * (t * t)
                else:
                    t = fv / 0.72
                    r = r_bot * (1.0 - t) + r_mid * t
                wave = 1.0 + 0.032 * (1.0 - fv) * math.cos(fu * 6.0 * math.pi)
                rx = r * 1.04 * wave
                ry = r * (0.94 + 0.14 * backness) * wave

                p_out = Vector((rx * ca, ry * sa + 0.016 * (1.0 - fv), z))
                rad_dir = Vector((ca, sa, 0.15 * fv)).normalized()
                p_in = p_out - rad_dir * thick

                vo = self.bm.verts.new(p_out)
                vi = self.bm.verts.new(p_in)
                o_row.append(vo)
                i_row.append(vi)
                all_verts.extend([vo, vi])
            outer_grid.append(o_row)
            inner_grid.append(i_row)

        mi = self.mat_index[mat_name]
        for iv in range(n_v - 1):
            for iu in range(n_u - 1):
                f = self.bm.faces.new((
                    outer_grid[iv][iu], outer_grid[iv][iu + 1],
                    outer_grid[iv + 1][iu + 1], outer_grid[iv + 1][iu]
                ))
                f.material_index = mi
                f.smooth = True
                u0 = 0.52 + (iu / (n_u - 1)) * 0.46
                u1 = 0.52 + ((iu + 1) / (n_u - 1)) * 0.46
                v0 = iv / (n_v - 1)
                v1 = (iv + 1) / (n_v - 1)
                for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    loop[self.uv_layer].uv = uv

        for iv in range(n_v - 1):
            for iu in range(n_u - 1):
                f = self.bm.faces.new((
                    inner_grid[iv][iu + 1], inner_grid[iv][iu],
                    inner_grid[iv + 1][iu], inner_grid[iv + 1][iu + 1]
                ))
                f.material_index = mi
                f.smooth = True
                u0 = 0.05 + (iu / (n_u - 1)) * 0.38
                u1 = 0.05 + ((iu + 1) / (n_u - 1)) * 0.38
                v0 = 0.35 + (iv / (n_v - 1)) * 0.50
                v1 = 0.35 + ((iv + 1) / (n_v - 1)) * 0.50
                for loop, uv in zip(f.loops, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]):
                    loop[self.uv_layer].uv = uv

        rim_uvs = [(0.10, 0.50), (0.14, 0.50), (0.14, 0.54), (0.10, 0.54)]
        for iu in range(n_u - 1):
            for quad in (
                (inner_grid[0][iu], inner_grid[0][iu + 1], outer_grid[0][iu + 1], outer_grid[0][iu]),
                (outer_grid[-1][iu], outer_grid[-1][iu + 1], inner_grid[-1][iu + 1], inner_grid[-1][iu]),
            ):
                f = self.bm.faces.new(quad)
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, rim_uvs):
                    loop[self.uv_layer].uv = uv

        for iv in range(n_v - 1):
            for quad in (
                (inner_grid[iv][0], outer_grid[iv][0], outer_grid[iv + 1][0], inner_grid[iv + 1][0]),
                (outer_grid[iv][-1], inner_grid[iv][-1], inner_grid[iv + 1][-1], outer_grid[iv + 1][-1]),
            ):
                f = self.bm.faces.new(quad)
                f.material_index = mi
                f.smooth = True
                for loop, uv in zip(f.loops, rim_uvs):
                    loop[self.uv_layer].uv = uv

        self._tag_verts(all_verts, part_tag, None)
        bottom_pts = [outer_grid[0][iu].co.copy() for iu in range(n_u)]
        left_front_pts = [outer_grid[iv][0].co.copy() for iv in range(n_v)]
        right_front_pts = [outer_grid[iv][-1].co.copy() for iv in range(n_v)]
        return bottom_pts, left_front_pts, right_front_pts

    def add_holly_leaf(self, base_pos, dir_vec, up_vec, length=0.088, width=0.048,
                       mat_name="M_HollyGreen", part_tag="Head"):
        """Plump solid scalloped holly leaf with crisp non-zero-area UVs."""
        d = dir_vec.normalized()
        s = d.cross(up_vec).normalized()
        u = s.cross(d).normalized()
        n_l = 9
        thick = 0.0085
        top_c, bot_c, edge_l, edge_r = [], [], [], []
        all_verts = []
        for i in range(1, n_l):
            t = i / n_l
            base_w = math.sin(t * math.pi) * (1.0 + 0.28 * math.sin(t * 5.0 * math.pi))
            w = width * 0.5 * base_w
            arch = 0.011 * math.sin(t * math.pi)
            mid = base_pos + d * (t * length) + u * arch
            vt = self.bm.verts.new(mid + u * (thick * 0.65))
            vb = self.bm.verts.new(mid - u * (thick * 0.65))
            vl = self.bm.verts.new(mid - s * w)
            vr = self.bm.verts.new(mid + s * w)
            top_c.append(vt)
            bot_c.append(vb)
            edge_l.append(vl)
            edge_r.append(vr)
            all_verts.extend([vt, vb, vl, vr])
        v0 = self.bm.verts.new(base_pos)
        v1 = self.bm.verts.new(base_pos + d * length)
        all_verts.extend([v0, v1])

        faces = [
            self.bm.faces.new((v0, edge_r[0], top_c[0])),
            self.bm.faces.new((v0, top_c[0], edge_l[0])),
            self.bm.faces.new((v0, bot_c[0], edge_r[0])),
            self.bm.faces.new((v0, edge_l[0], bot_c[0])),
        ]
        for i in range(len(top_c) - 1):
            faces.append(self.bm.faces.new((top_c[i], edge_r[i], edge_r[i + 1], top_c[i + 1])))
            faces.append(self.bm.faces.new((edge_l[i], top_c[i], top_c[i + 1], edge_l[i + 1])))
            faces.append(self.bm.faces.new((edge_r[i], bot_c[i], bot_c[i + 1], edge_r[i + 1])))
            faces.append(self.bm.faces.new((bot_c[i], edge_l[i], edge_l[i + 1], bot_c[i + 1])))
        faces.extend([
            self.bm.faces.new((top_c[-1], edge_r[-1], v1)),
            self.bm.faces.new((edge_l[-1], top_c[-1], v1)),
            self.bm.faces.new((edge_r[-1], bot_c[-1], v1)),
            self.bm.faces.new((bot_c[-1], edge_l[-1], v1)),
        ])

        self._tag_verts(all_verts, part_tag, None)
        mi = self.mat_index[mat_name]
        for f in faces:
            f.material_index = mi
            f.smooth = True
            for loop in f.loops:
                rel = loop.vert.co - base_pos
                uu = 0.5 + rel.dot(s) / max(width, 1e-4)
                vv = rel.dot(d) / max(length, 1e-4)
                loop[self.uv_layer].uv = (max(0.02, min(0.98, uu)), max(0.02, min(0.98, vv)))
        return all_verts

    def finalize_object(self, collection):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        self.bm.verts.ensure_lookup_table()
        tag_by_idx = [self.vert_tags.get(v, ("Pelvis", None)) for v in self.bm.verts]

        me = bpy.data.meshes.new(self.name + "_Mesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mat_list:
            me.materials.append(m)

        ob = bpy.data.objects.new(self.name, me)
        collection.objects.link(ob)
        return ob, tag_by_idx


# ---------------------------------------------------------------------------
# 4. Build All Character Parts (Head, Curly Hair, Headband, Outfit + 5-Finger Hands)
# ---------------------------------------------------------------------------
def build_head_object(mats, col):
    b = TaggedMeshBuilder("ReindeerGirl_Head", [mats["M_Face"], mats["M_Skin"]])

    def head_deform(p, u_frac, v_frac):
        rel = p - HEAD_CENTER
        nx = rel.x / HEAD_RAD.x
        ny = rel.y / HEAD_RAD.y
        nz = rel.z / HEAD_RAD.z
        # Adorable plump wide lower chibi cheeks!
        cheek = math.exp(-((nz + 0.28) / 0.36) ** 2) * math.exp(-((abs(nx) - 0.58) / 0.48) ** 2) * max(0.0, -ny + 0.15)
        rel.x *= (1.0 + 0.088 * cheek)
        rel.y -= 0.013 * cheek
        # Soft round cute chin (no harsh pointy drop)
        if nz < -0.58:
            t = (-0.58 - nz) / 0.42
            rel.x *= (1.0 - 0.08 * t * t)
            rel.y *= (1.0 - 0.05 * t * t)
            rel.z += 0.008 * t * t
        # Tiny adorable chibi button nose
        if ny < -0.5:
            nose_bump = math.exp(-((nx / 0.095) ** 2 + ((nz + 0.28) / 0.080) ** 2))
            rel.y -= 0.017 * nose_bump
            rel.z -= 0.002 * nose_bump
        return HEAD_CENTER + rel

    b.add_uv_ellipsoid(
        center=HEAD_CENTER, radii=HEAD_RAD, segs=56, rings=36,
        mat_name="M_Face", part_tag="Head", deform_fn=head_deform
    )

    # Cute small round chibi ears tucked neatly beside cheeks
    for sgn in (-1.0, 1.0):
        b.add_uv_ellipsoid(
            center=Vector((sgn * 0.252, 0.012, 0.922)),
            radii=Vector((0.036, 0.030, 0.044)),
            segs=16, rings=12, mat_name="M_Skin", part_tag="Head"
        )

    return b.finalize_object(col)


def build_hair_object(mats, col):
    """Lush chestnut curly hair matching Ref Row 3:
      1. Smooth glossy crown & upper-back hair dome (NO vertical ribs on top!)
      2. Soft wide feathered gently-parted bangs (NO comb-teeth!) + curved temple cheek-locks
      3. Bouncy 3D helical spiral ringlets cascading around both cheeks & shoulders
      4. Layered bouncy curly waves blooming across lower back above cape snowflake!
    """
    b = TaggedMeshBuilder("ReindeerGirl_Hair", [mats["M_Hair"]])

    # 1. Smooth Glossy Hair Crown & Upper-Back Dome (clean >=22mm outside head on top/back/sides,
    #    tucked deeply inside face window -> ZERO z-fighting!)
    cap_center = HEAD_CENTER + Vector((0.0, 0.022, 0.028))
    cap_rad = Vector((0.286, 0.272, 0.252))

    def cap_deform(p, uf, vf):
        rel = p - cap_center
        nx = rel.x / cap_rad.x
        ny = rel.y / cap_rad.y
        nz = rel.z / cap_rad.z
        # Tuck open face window cleanly deep inside skull
        face_win = max(0.0, (-ny - 0.14)) * max(0.0, (0.46 - nz))
        if face_win > 0.0:
            k = min(1.0, face_win * 3.2)
            rel.y += 0.20 * (k * k * (3.0 - 2.0 * k))
        # Subtle smooth natural crown-whorl dimple at very top (matching Ref Row 3 Top Hair!)
        r_top = math.sqrt(nx * nx + ny * ny)
        if nz > 0.72 and r_top < 0.35:
            dimp = (1.0 - r_top / 0.35) ** 2 * ((nz - 0.72) / 0.28)
            rel.z -= 0.010 * dimp
        # Gentle lush rounded back-hair volume flaring softly down toward nape
        if ny > 0.15 and nz < 0.15:
            back_bell = max(0.0, (0.15 - nz) / 1.15) * max(0.0, (ny - 0.15) / 0.85)
            rel.x *= (1.0 + 0.12 * back_bell)
            rel.y += 0.042 * back_bell
            rel.z -= 0.068 * back_bell
        # Subtle soft broad hair contour waves (NOT skinny ribs!)
        ang = math.atan2(rel.y, rel.x)
        if ny > 0.25 and nz < 0.45:
            rel.y += 0.008 * math.sin(ang * 5.0) * max(0.0, 0.45 - nz)
        return cap_center + rel

    b.add_uv_ellipsoid(
        center=cap_center, radii=cap_rad, segs=44, rings=28,
        mat_name="M_Hair", part_tag="Head", deform_fn=cap_deform
    )

    # 2A. Soft Inner Forehead Fringe Backing (staggered between outer bangs & recessed 10mm inward -> ZERO z-fighting!)
    inner_bangs = [
        (-0.06, -0.112, -0.126, -0.214, 1.018, 0.052),
        (-0.02, -0.036, -0.044, -0.236, 1.028, 0.052),
        ( 0.02,  0.036,  0.044, -0.236, 1.028, 0.052),
        ( 0.06,  0.112,  0.126, -0.214, 1.018, 0.052),
    ]
    for xr, xm, xtip, ytip, ztip, rwid in inner_bangs:
        pts, rads = [], []
        p0 = Vector((xr, -0.034, 1.148))
        p1 = Vector((xm * 0.85, ytip * 0.68 - 0.012, 1.138))
        p2 = Vector((xm * 0.98, ytip + 0.004, 1.084))
        p3 = Vector((xtip, ytip + 0.008, ztip))
        for k in range(10):
            t = k / 9.0
            mt = 1.0 - t
            p = (mt**3) * p0 + 3 * (mt**2) * t * p1 + 3 * mt * (t**2) * p2 + (t**3) * p3
            pts.append(p)
            r = rwid * (0.72 + 0.36 * math.sin(t * math.pi * 0.90)) * (1.0 - 0.60 * (t ** 2.6))
            rads.append(max(0.012, r))
        b.add_tube_chain(
            pts, rads, segs=12, mat_name="M_Hair", part_tag="Head",
            oval_xy=(1.38, 0.34), ref_axis=(0, -1, 0), cap_round=0.65
        )

    # 2B. Soft Wide Feathered Front Bangs (roots cleanly tucked under white headband -> ZERO crown pokies!)
    wide_bangs = [
        # (x_root, x_mid, x_tip, y_tip, z_tip, r_width, z_lift, radial_off)
        (-0.08, -0.205, -0.228, -0.155, 0.958, 0.056, 0.000,  0.000),
        (-0.05, -0.142, -0.160, -0.222, 1.004, 0.056, 0.003,  0.012),
        (-0.02, -0.072, -0.088, -0.252, 1.016, 0.056, 0.005,  0.004),
        ( 0.01, -0.004, -0.018, -0.258, 1.022, 0.052, 0.006,  0.014),
        ( 0.03,  0.068,  0.084, -0.254, 1.015, 0.056, 0.005,  0.004),
        ( 0.06,  0.140,  0.158, -0.222, 1.002, 0.056, 0.003,  0.012),
        ( 0.08,  0.205,  0.228, -0.155, 0.958, 0.056, 0.000,  0.000),
    ]
    for xr, xm, xtip, ytip, ztip, rwid, zl, roff in wide_bangs:
        pts, rads = [], []
        # Roots cleanly nested beneath the hair crown & behind the white headband!
        p0 = Vector((xr, -0.048, 1.174 + zl))
        p1 = Vector((xm * 0.84, ytip * 0.68 - 0.044, 1.164 + zl))
        p2 = Vector((xm * 0.98, ytip - 0.024 - roff, 1.098))
        p3 = Vector((xtip, ytip - 0.008 - roff, ztip))
        for k in range(11):
            t = k / 10.0
            mt = 1.0 - t
            p = (mt**3) * p0 + 3 * (mt**2) * t * p1 + 3 * mt * (t**2) * p2 + (t**3) * p3
            pts.append(p)
            r = rwid * (0.68 + 0.42 * math.sin(t * math.pi * 0.92)) * (1.0 - 0.68 * (t ** 2.6))
            rads.append(max(0.011, r))
        b.add_tube_chain(
            pts, rads, segs=12, mat_name="M_Hair", part_tag="Head",
            oval_xy=(1.48, 0.44), ref_axis=(0, -1, 0), cap_round=0.65
        )

    # 2C. Soft Curved Face-Framing Cheek Locks (tucking gently beside outer eyes/cheeks)
    for sgn in (-1.0, 1.0):
        pts, rads = [], []
        p0 = Vector((sgn * 0.14, -0.05, 1.145))
        p1 = Vector((sgn * 0.272, -0.145, 1.028))
        p2 = Vector((sgn * 0.282, -0.155, 0.892))
        p3 = Vector((sgn * 0.232, -0.145, 0.785))
        for k in range(12):
            t = k / 11.0
            mt = 1.0 - t
            p = (mt**3) * p0 + 3 * (mt**2) * t * p1 + 3 * mt * (t**2) * p2 + (t**3) * p3
            pts.append(p)
            r = 0.044 * (0.65 + 0.45 * math.sin(t * math.pi)) * (1.0 - 0.55 * (t ** 2.3))
            rads.append(max(0.013, r))
        b.add_tube_chain(
            pts, rads, segs=12, mat_name="M_Hair", part_tag="Head",
            oval_xy=(1.22, 0.68), ref_axis=(sgn, -0.6, 0), cap_round=0.68
        )

    # 3. VOLUMINOUS BOUNCY 3D HELICAL CURLY RINGLETS (Left & Right Sides — roots tucked cleanly into dome!)
    for sgn in (-1.0, 1.0):
        tag = "HairSide.L" if sgn > 0 else "HairSide.R"
        side_curls = [
            # (p_start tucked inside dome, p_mid, p_end, coil_r_max, turns, phase0, tube_r, spin)
            (Vector((sgn * 0.215, -0.060, 1.020)),
             Vector((sgn * 0.322, -0.095, 0.835)),
             Vector((sgn * 0.335, -0.070, 0.655)),
             0.032, 2.5, 0.3, 0.036, sgn),
            (Vector((sgn * 0.225, -0.005, 1.045)),
             Vector((sgn * 0.372, -0.010, 0.840)),
             Vector((sgn * 0.388,  0.015, 0.625)),
             0.040, 2.8, 1.9, 0.042, -sgn),
            (Vector((sgn * 0.220,  0.075, 1.035)),
             Vector((sgn * 0.352,  0.105, 0.825)),
             Vector((sgn * 0.365,  0.125, 0.605)),
             0.038, 2.6, 3.4, 0.042, sgn),
            (Vector((sgn * 0.205,  0.015, 0.960)),
             Vector((sgn * 0.298,  0.030, 0.780)),
             Vector((sgn * 0.305,  0.055, 0.600)),
             0.028, 2.3, 4.8, 0.040, -sgn),
            (Vector((sgn * 0.190,  0.145, 1.005)),
             Vector((sgn * 0.282,  0.205, 0.805)),
             Vector((sgn * 0.295,  0.222, 0.595)),
             0.035, 2.4, 0.9, 0.042, sgn),
        ]
        for ps, pm, pe, cr, trn, ph0, tr, spn in side_curls:
            b.add_helical_curl(
                ps, pm, pe, coil_r_max=cr, turns=trn, phase0=ph0,
                tube_r_base=tr, mat_name="M_Hair", part_tag=tag,
                steps=30, segs=10, spin=spn, oval_xy=(1.22, 0.78)
            )

    # 4. LUSH LAYERED CURLY BACK HAIR (Smooth upper dome -> graceful layered wavy curls above cape snowflake!)
    back_curls = [
        # (x_root, y_root, z_root, x_end, y_end, z_end, coil_r, turns, phase, tube_r, spin)
        (-0.205, 0.185, 0.965, -0.255, 0.270, 0.635, 0.032, 2.0, 0.3, 0.044,  1.0),
        (-0.145, 0.215, 0.975, -0.180, 0.302, 0.618, 0.034, 2.1, 1.6, 0.046, -1.0),
        (-0.075, 0.232, 0.985, -0.092, 0.318, 0.602, 0.035, 2.1, 2.8, 0.048,  1.0),
        ( 0.000, 0.238, 0.990,  0.000, 0.326, 0.588, 0.036, 2.2, 4.1, 0.049, -1.0),
        ( 0.075, 0.232, 0.985,  0.092, 0.318, 0.602, 0.035, 2.1, 5.3, 0.048,  1.0),
        ( 0.145, 0.215, 0.975,  0.180, 0.302, 0.618, 0.034, 2.1, 0.8, 0.046, -1.0),
        ( 0.205, 0.185, 0.965,  0.255, 0.270, 0.635, 0.032, 2.0, 2.2, 0.044,  1.0),
    ]
    for x0, y0, z0, x1, y1, z1, cr, trn, ph0, tr, spn in back_curls:
        ps = Vector((x0, y0, z0))
        pm = Vector((0.5 * (x0 + x1), 0.5 * (y0 + y1) + 0.038, 0.5 * (z0 + z1) - 0.015))
        pe = Vector((x1, y1, z1))
        b.add_helical_curl(
            ps, pm, pe, coil_r_max=cr, turns=trn, phase0=ph0,
            tube_r_base=tr, mat_name="M_Hair", part_tag="HairBack",
            steps=28, segs=10, spin=spn, oval_xy=(1.26, 0.78)
        )

    # Soft inner nape curl layer tucked slightly beneath back curls so zero silhouette gaps!
    for idx in range(5):
        fx = (idx / 4.0) * 2.0 - 1.0
        ps = Vector((fx * 0.16, 0.190, 0.900))
        pm = Vector((fx * 0.19, 0.255, 0.735))
        pe = Vector((fx * 0.20, 0.268, 0.625 + 0.022 * fx * fx))
        b.add_helical_curl(
            ps, pm, pe, coil_r_max=0.022, turns=1.6, phase0=idx * 1.4,
            tube_r_base=0.044, mat_name="M_Hair", part_tag="HairBack",
            steps=22, segs=10, spin=(1.0 if idx % 2 == 0 else -1.0), oval_xy=(1.20, 0.82)
        )

    return b.finalize_object(col)


def build_headband_object(mats, col):
    b = TaggedMeshBuilder(
        "ReindeerGirl_Headband",
        [mats["M_WhiteFur"], mats["M_Antler"], mats["M_HollyGreen"], mats["M_BerryRed"], mats["M_OutfitRed"]]
    )

    # 1. Plush Cloud-Fluffy White Fur Headband arching smoothly over the hair crown
    hb_pts, hb_rads = [], []
    n_hb = 56
    for i in range(n_hb):
        t = i / (n_hb - 1)
        ang = math.radians(-80.0 + 160.0 * t)
        x = 0.292 * math.sin(ang)
        z = 0.980 + 0.256 * math.cos(ang)
        y = -0.050 + 0.026 * abs(math.sin(ang))
        hb_pts.append(Vector((x, y, z)))
        hb_rads.append(0.033 * (1.0 - 0.22 * (abs(t - 0.5) * 2.0) ** 2))
    b.add_tube_chain(
        hb_pts, hb_rads, segs=12, mat_name="M_WhiteFur", part_tag="Head",
        oval_xy=(1.12, 0.94), fluff_amp=0.10, fluff_freq=5, puff_lobes=12, puff_amp=0.18
    )

    # 2. Chunky, Cute, Rounded Warm-Brown Reindeer Antlers + Bold Festive Holly & Berries!
    for sgn in (-1.0, 1.0):
        # Festive crimson ribbon collar wrap right at each antler base (Ref Row 3 detail!)
        wrap_c = Vector((sgn * 0.146, -0.044, 1.192))
        b.add_uv_ellipsoid(
            center=wrap_c, radii=Vector((0.035, 0.033, 0.024)),
            segs=14, rings=10, mat_name="M_OutfitRed", part_tag="Head"
        )

        # Chunky smooth arching main antler beam with smooth rounded hemispherical tip!
        beam_pts = [
            Vector((sgn * 0.145, -0.042, 1.188)),
            Vector((sgn * 0.174, -0.038, 1.246)),
            Vector((sgn * 0.210, -0.034, 1.302)),
            Vector((sgn * 0.242, -0.030, 1.352)),
            Vector((sgn * 0.258, -0.026, 1.394)),
            Vector((sgn * 0.261, -0.025, 1.404)),
        ]
        b.add_tube_chain(
            beam_pts, [0.029, 0.026, 0.023, 0.020, 0.017, 0.011], segs=14,
            mat_name="M_Antler", part_tag="Head", cap_round=0.42
        )

        # Tine 1: cute plump inner-front upward tine
        t1_pts = [
            Vector((sgn * 0.174, -0.038, 1.248)),
            Vector((sgn * 0.144, -0.050, 1.288)),
            Vector((sgn * 0.128, -0.054, 1.320)),
            Vector((sgn * 0.124, -0.055, 1.329)),
        ]
        b.add_tube_chain(
            t1_pts, [0.020, 0.0175, 0.015, 0.0095], segs=12,
            mat_name="M_Antler", part_tag="Head", cap_round=0.42
        )

        # Tine 2: plump outer-mid upward curve tine
        t2_pts = [
            Vector((sgn * 0.210, -0.034, 1.302)),
            Vector((sgn * 0.260, -0.030, 1.330)),
            Vector((sgn * 0.292, -0.026, 1.358)),
            Vector((sgn * 0.300, -0.025, 1.365)),
        ]
        b.add_tube_chain(
            t2_pts, [0.019, 0.0165, 0.0145, 0.0092], segs=12,
            mat_name="M_Antler", part_tag="Head", cap_round=0.42
        )

        # Tine 3: cute upper inner fork prong
        t3_pts = [
            Vector((sgn * 0.234, -0.030, 1.342)),
            Vector((sgn * 0.202, -0.034, 1.374)),
            Vector((sgn * 0.190, -0.034, 1.398)),
            Vector((sgn * 0.186, -0.034, 1.406)),
        ]
        b.add_tube_chain(
            t3_pts, [0.018, 0.0155, 0.014, 0.0088], segs=12,
            mat_name="M_Antler", part_tag="Head", cap_round=0.42
        )

        # Bold Vivid Green Holly Leaves sitting PROUD & VISIBLY right at front of each antler base!
        holly_base = Vector((sgn * 0.146, -0.104, 1.206))
        leaf_cfgs = [
            (Vector((-sgn * 0.84, -0.38,  0.38)), Vector((0.0, -0.5, 0.85)), 0.116, 0.060, Vector((-sgn * 0.004, 0.006, 0.002))),
            (Vector(( sgn * 0.80, -0.40,  0.44)), Vector((0.0, -0.5, 0.85)), 0.110, 0.058, Vector(( sgn * 0.004, 0.006, 0.005))),
            (Vector(( sgn * 0.12, -0.82, -0.40)), Vector((0.0,  0.2, 0.95)), 0.092, 0.054, Vector(( 0.0, -0.002, -0.004))),
        ]
        for ldir, lup, llen, lw, base_off in leaf_cfgs:
            b.add_holly_leaf(
                holly_base + base_off, ldir, lup, length=llen, width=lw,
                mat_name="M_HollyGreen", part_tag="Head"
            )

        # 3 Glossy Bright-Red Holly Berries clustered boldly in front of holly leaves!
        berry_offsets = [
            Vector((0.0, -0.022, 0.013)),
            Vector((sgn * 0.023, -0.020, -0.010)),
            Vector((-sgn * 0.022, -0.021, -0.009)),
        ]
        for bo in berry_offsets:
            b.add_uv_ellipsoid(
                center=holly_base + bo,
                radii=Vector((0.0225, 0.0225, 0.0225)),
                segs=14, rings=10, mat_name="M_BerryRed", part_tag="Head"
            )

    return b.finalize_object(col)


def build_outfit_and_body_object(mats, col):
    mat_list = [
        mats["M_Skin"], mats["M_OutfitRed"], mats["M_WhiteFur"],
        mats["M_LeatherBrown"], mats["M_Sole"], mats["M_Gold"], mats["M_Stockings"]
    ]
    b = TaggedMeshBuilder("ReindeerGirl_Outfit", mat_list)

    # 1. Short Cute Neck & Inner Core Torso (cleanly inset >=16mm inside dress -> ZERO z-fighting!)
    neck_torso_prof = [
        (0.30, 0.096),
        (0.40, 0.104),
        (0.49, 0.102),
        (0.59, 0.112),
        (0.67, 0.092),
        (0.71, 0.064),
        (0.77, 0.058),
        (0.82, 0.054),
    ]
    b.add_lathe_solid(neck_torso_prof, segs=24, mat_name="M_Skin", part_tag="Torso", oval_xy=(1.02, 0.92))

    # 2. Rich Crimson Festive Pleated A-Line Dress
    dress_prof = [
        (0.228, 0.284),
        (0.275, 0.258),
        (0.332, 0.222),
        (0.395, 0.178),
        (0.455, 0.138),
        (0.515, 0.142),
        (0.585, 0.154),
        (0.650, 0.148),
        (0.692, 0.110),
    ]
    b.add_lathe_solid(
        dress_prof, segs=44, mat_name="M_OutfitRed", part_tag="Dress",
        pleat_amp=0.058, pleat_count=10, oval_xy=(1.05, 0.96), uv_u_range=(0.02, 0.48)
    )

    # 3. Snowy White Inner Petticoat Ruffle (cleanly inset inside skirt above hem -> zero z-fighting!)
    petti_prof = [
        (0.190, 0.292),
        (0.215, 0.268),
        (0.255, 0.224),
    ]
    b.add_lathe_solid(
        petti_prof, segs=36, mat_name="M_WhiteFur", part_tag="Dress",
        pleat_amp=0.044, pleat_count=14, oval_xy=(1.05, 0.96), uv_u_range=(0.0, 1.0)
    )

    # 4. PLUMP Cloud-Like Fluffy White Fur Trim Ring around Dress Bottom Hem!
    hem_pts = []
    n_hem = 84
    for i in range(n_hem):
        ang = 2.0 * math.pi * i / n_hem
        pl = 1.0 + 0.050 * math.cos(ang * 10)
        x = 0.294 * 1.05 * pl * math.cos(ang)
        y = 0.294 * 0.96 * pl * math.sin(ang)
        z = 0.232 + 0.005 * math.sin(ang * 10)
        hem_pts.append(Vector((x, y, z)))
    b.add_closed_ring_tube(
        hem_pts, [0.039] * n_hem, segs=12, mat_name="M_WhiteFur", part_tag="Dress",
        fluff_amp=0.12, fluff_lobes=18, cloud_scallop=0.22
    )

    # 5. Flared Crimson Festive Shoulder Cape + PLUMP Cloud-Like White Fur Trim along ALL edges!
    cape_bot_pts, cape_lf_pts, cape_rf_pts = b.add_cape_shell(mat_name="M_OutfitRed", part_tag="Cape")
    def resample_pts(pts, n_out):
        out = []
        n_in = len(pts)
        for k in range(n_out):
            u = k / (n_out - 1) * (n_in - 1)
            i0 = min(n_in - 2, int(u))
            f = u - i0
            out.append(pts[i0].lerp(pts[i0 + 1], f))
        return out

    bot_hi = resample_pts(cape_bot_pts, 76)
    lf_hi = resample_pts(cape_lf_pts, 44)
    rf_hi = resample_pts(cape_rf_pts, 44)

    b.add_tube_chain(
        bot_hi, [0.037] * len(bot_hi), segs=12, mat_name="M_WhiteFur",
        part_tag="Cape", fluff_amp=0.12, fluff_freq=5, puff_lobes=16, puff_amp=0.22, cap_round=0.65
    )
    b.add_tube_chain(
        lf_hi, [0.031] * len(lf_hi), segs=12, mat_name="M_WhiteFur",
        part_tag="Cape", fluff_amp=0.11, fluff_freq=5, puff_lobes=10, puff_amp=0.20, cap_round=0.65
    )
    b.add_tube_chain(
        rf_hi, [0.031] * len(rf_hi), segs=12, mat_name="M_WhiteFur",
        part_tag="Cape", fluff_amp=0.11, fluff_freq=5, puff_lobes=10, puff_amp=0.20, cap_round=0.65
    )

    # 6. PLUMP Cloud-Fluffy White Fur Collar snuggling right beneath her cute round chin!
    col_pts = []
    n_col = 56
    for i in range(n_col):
        ang = 2.0 * math.pi * i / n_col
        x = 0.136 * math.cos(ang)
        y = 0.126 * math.sin(ang)
        z = 0.708 - 0.022 * max(0.0, -math.sin(ang))
        col_pts.append(Vector((x, y, z)))
    b.add_closed_ring_tube(
        col_pts, [0.043] * n_col, segs=12, mat_name="M_WhiteFur", part_tag="Chest",
        fluff_amp=0.12, fluff_lobes=14, cloud_scallop=0.22
    )

    # 7. Cute Plump Crimson Ribbon Bow + Gleaming Gold Bell at Front Throat!
    bow_c = Vector((0.0, -0.164, 0.674))
    b.add_uv_ellipsoid(bow_c, Vector((0.025, 0.024, 0.025)), segs=16, rings=12, mat_name="M_Gold", part_tag="Chest")
    for sgn in (-1.0, 1.0):
        loop_pts = [
            bow_c + Vector((sgn * 0.014,  0.002,  0.002)),
            bow_c + Vector((sgn * 0.052, -0.014,  0.026)),
            bow_c + Vector((sgn * 0.076, -0.010,  0.000)),
            bow_c + Vector((sgn * 0.054, -0.012, -0.026)),
            bow_c + Vector((sgn * 0.014,  0.002, -0.004)),
        ]
        b.add_tube_chain(
            loop_pts, [0.012, 0.018, 0.020, 0.018, 0.012], segs=10,
            mat_name="M_OutfitRed", part_tag="Chest", oval_xy=(1.25, 0.62),
            uv_u_range=(0.05, 0.42), uv_v_range=(0.40, 0.85)
        )
        tail_pts = [
            bow_c + Vector((sgn * 0.016, -0.004, -0.012)),
            bow_c + Vector((sgn * 0.032, -0.016, -0.048)),
            bow_c + Vector((sgn * 0.046, -0.020, -0.082)),
        ]
        b.add_tube_chain(
            tail_pts, [0.011, 0.015, 0.017], segs=10,
            mat_name="M_OutfitRed", part_tag="Chest", oval_xy=(1.35, 0.45),
            uv_u_range=(0.05, 0.42), uv_v_range=(0.40, 0.85)
        )

    # 8. Warm Brown Leather Waist Belt + Chunky Metallic Gold Buckle Frame!
    belt_pts = []
    n_belt = 40
    for i in range(n_belt):
        ang = 2.0 * math.pi * i / n_belt
        belt_pts.append(Vector((0.152 * 1.05 * math.cos(ang), 0.152 * 0.96 * math.sin(ang), 0.470)))
    b.add_closed_ring_tube(
        belt_pts, [0.024] * n_belt, segs=10, mat_name="M_LeatherBrown", part_tag="Belt",
        fluff_amp=0.0, fluff_lobes=1
    )

    # Bold chunky gold rectangular buckle (continuous closed tube + proud central prong -> ZERO z-fighting!)
    bc = Vector((0.0, -0.166, 0.470))
    b_ring = [
        bc + Vector((-0.032, 0.0,  0.025)),
        bc + Vector(( 0.000, 0.0,  0.025)),
        bc + Vector(( 0.032, 0.0,  0.025)),
        bc + Vector(( 0.032, 0.0,  0.000)),
        bc + Vector(( 0.032, 0.0, -0.025)),
        bc + Vector(( 0.000, 0.0, -0.025)),
        bc + Vector((-0.032, 0.0, -0.025)),
        bc + Vector((-0.032, 0.0,  0.000)),
    ]
    b.add_closed_ring_tube(
        b_ring, [0.0085] * len(b_ring), segs=10, mat_name="M_Gold", part_tag="Belt",
        fluff_amp=0.0, fluff_lobes=1
    )
    b.add_tube_chain(
        [bc + Vector((0.0, -0.005, 0.019)), bc + Vector((0.0, -0.005, -0.019))],
        [0.0048, 0.0048], segs=8, mat_name="M_Gold", part_tag="Belt"
    )

    # 9. Arms (Crimson Puffy Sleeves + Plump Cloud-Fur Cuffs) + 5-FINGER GLOVED HANDS (L & R)!
    for side in (-1, 1):
        side_str = "L" if side > 0 else "R"
        sh = Vector((SHOULDER_L.x * side, SHOULDER_L.y, SHOULDER_L.z))
        el = Vector((ELBOW_L.x * side, ELBOW_L.y, ELBOW_L.z))
        wr = Vector((WRIST_L.x * side, WRIST_L.y, WRIST_L.z))

        sh_in = Vector((sh.x * 0.72, sh.y, sh.z + 0.006))
        arm_pts = [
            sh_in,
            sh.lerp(el, 0.15),
            sh.lerp(el, 0.50),
            sh.lerp(el, 0.85),
            el,
            el.lerp(wr, 0.30),
            el.lerp(wr, 0.65),
            el.lerp(wr, 0.94),
        ]
        arm_rads = [0.058, 0.066, 0.062, 0.056, 0.052, 0.052, 0.050, 0.044]
        b.add_tube_chain(
            arm_pts, arm_rads, segs=16, mat_name="M_OutfitRed",
            part_tag=f"Arm.{side_str}", extra=side, uv_u_range=(0.04, 0.44), uv_v_range=(0.30, 0.95)
        )

        # Plump Cloud-Fluffy White Fur Wrist Cuff (high-res smooth rounded puffs!)
        wrist, u, s, n = get_hand_frame(side)
        cuff_c = wrist - u * 0.016
        cuff_pts = []
        n_cf = 48
        for i in range(n_cf):
            ang = 2.0 * math.pi * i / n_cf
            cuff_pts.append(cuff_c + s * (0.048 * math.cos(ang)) + n * (0.048 * math.sin(ang)))
        b.add_closed_ring_tube(
            cuff_pts, [0.027] * n_cf, segs=12, mat_name="M_WhiteFur",
            part_tag=f"WristCuff.{side_str}", extra=side, fluff_amp=0.11, fluff_lobes=10, cloud_scallop=0.18
        )

        # Cute Soft Cushioned Brown Winter Glove Palm
        palm_stations = [
            (-0.014, 0.030, 0.024),
            ( 0.002, 0.035, 0.023),
            ( 0.018, 0.041, 0.022),
            ( 0.036, 0.044, 0.021),
            ( 0.050, 0.040, 0.017),
            ( 0.056, 0.029, 0.012),
        ]
        palm_rings = []
        palm_verts = []
        p_segs = 18
        for su_val, r_s, r_n in palm_stations:
            row = []
            c_pt = wrist + u * su_val
            for k in range(p_segs):
                ang = 2.0 * math.pi * k / p_segs
                ca, sa = math.cos(ang), math.sin(ang)
                sx_e = math.copysign(abs(ca) ** 0.82, ca) * r_s
                ny_e = math.copysign(abs(sa) ** 0.88, sa) * r_n
                v = b.bm.verts.new(c_pt + s * sx_e + n * ny_e)
                row.append(v)
                palm_verts.append(v)
            palm_rings.append(row)

        mi_glv = b.mat_index["M_LeatherBrown"]
        n_pr = len(palm_rings)
        for ri in range(n_pr - 1):
            va = 0.06 + 0.88 * (ri / (n_pr - 1))
            vb = 0.06 + 0.88 * ((ri + 1) / (n_pr - 1))
            for k in range(p_segs):
                k2 = (k + 1) % p_segs
                ua, ub = k / p_segs, (k + 1) / p_segs
                f = b.bm.faces.new((
                    palm_rings[ri][k], palm_rings[ri][k2],
                    palm_rings[ri + 1][k2], palm_rings[ri + 1][k]
                ))
                f.material_index = mi_glv
                f.smooth = True
                for loop, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    loop[b.uv_layer].uv = uv

        v_pw = b.bm.verts.new(wrist - u * 0.022)
        v_pk = b.bm.verts.new(wrist + u * 0.060)
        palm_verts.extend([v_pw, v_pk])
        for k in range(p_segs):
            k2 = (k + 1) % p_segs
            ua, ub = k / p_segs, (k + 1) / p_segs
            f1 = b.bm.faces.new((v_pw, palm_rings[0][k2], palm_rings[0][k]))
            f1.material_index = mi_glv
            f1.smooth = True
            for loop, uv in zip(f1.loops, [(0.5 * (ua + ub), 0.01), (ub, 0.06), (ua, 0.06)]):
                loop[b.uv_layer].uv = uv
            f2 = b.bm.faces.new((palm_rings[-1][k], palm_rings[-1][k2], v_pk))
            f2.material_index = mi_glv
            f2.smooth = True
            for loop, uv in zip(f2.loops, [(ua, 0.94), (ub, 0.94), (0.5 * (ua + ub), 0.99)]):
                loop[b.uv_layer].uv = uv
        b._tag_verts(palm_verts, f"Hand.{side_str}", side)

        # 5 DISTINCT, SEPARATED, COUNTABLE CUTE CHIBI GLOVED FINGERS PER HAND (smooth hemispherical tips!)
        for spec in FINGER_SPECS:
            fname, _, _, _, _, _, len1, len2, r_base, r_mid, r_tip = spec
            p0, p1, p2, d1, d2 = finger_joints(side, spec)
            p_root = p0 - d1 * 0.007
            p_tip_dome = p2 + d2 * (r_tip * 0.48)
            f_pts = [
                p_root,
                p0,
                p0.lerp(p1, 0.50),
                p1,
                p1.lerp(p2, 0.55),
                p2,
                p_tip_dome,
            ]
            f_rads = [
                r_base * 0.98,
                r_base * 1.02,
                (r_base + r_mid) * 0.50,
                r_mid * 1.04,
                (r_mid + r_tip) * 0.52,
                r_tip * 0.94,
                r_tip * 0.62,
            ]
            b.add_tube_chain(
                f_pts, f_rads, segs=14, mat_name="M_LeatherBrown",
                part_tag=f"Finger.{fname}.{side_str}", extra=(side, fname, p0, p1, p2),
                cap_round=0.38
            )

    # 10. Legs (Stockings) & Chunky Cute Brown Winter Boots grounded flat at Z = 0.000!
    for side in (-1, 1):
        side_str = "L" if side > 0 else "R"
        lx = 0.098 * side

        leg_prof = [
            (0.112, 0.044),
            (0.175, 0.048),
            (0.255, 0.054),
            (0.345, 0.060),
            (0.405, 0.062),
        ]
        b.add_lathe_solid(
            leg_prof, segs=18, mat_name="M_Stockings",
            part_tag=f"Leg.{side_str}", extra=side, center_xy=(lx, 0.004)
        )

        # Boot Shaft
        boot_shaft_prof = [
            (0.044, 0.064),
            (0.080, 0.062),
            (0.120, 0.062),
            (0.158, 0.066),
        ]
        b.add_lathe_solid(
            boot_shaft_prof, segs=22, mat_name="M_LeatherBrown",
            part_tag=f"Foot.{side_str}", extra=side, center_xy=(lx, 0.004)
        )

        # Chunky Cute Rounded Chibi Boot Toe Box (naturally >= 0.022 -> ZERO flat-clamped zero-area UV faces!)
        b.add_uv_ellipsoid(
            center=Vector((lx, -0.034, 0.064)),
            radii=Vector((0.070, 0.098, 0.042)),
            segs=24, rings=14, mat_name="M_LeatherBrown",
            part_tag=f"Foot.{side_str}", extra=side
        )

        # Chunky Dark Sole strictly grounded at Z = 0.000!
        sole_prof = [
            (0.000, 0.071),
            (0.006, 0.075),
            (0.024, 0.075),
            (0.032, 0.068),
        ]
        b.add_lathe_solid(
            sole_prof, segs=24, mat_name="M_Sole",
            part_tag=f"Foot.{side_str}", extra=side,
            oval_xy=(1.00, 1.44), center_xy=(lx, -0.030),
            cap_bot=True, cap_top=True
        )

        # Plump Cloud-Fluffy White Fur Cuff around top of each boot!
        bc_pts = []
        n_bc = 48
        for i in range(n_bc):
            ang = 2.0 * math.pi * i / n_bc
            bc_pts.append(Vector((lx + 0.070 * math.cos(ang), 0.004 + 0.070 * math.sin(ang), 0.158)))
        b.add_closed_ring_tube(
            bc_pts, [0.026] * n_bc, segs=12, mat_name="M_WhiteFur",
            part_tag=f"Foot.{side_str}", extra=side, fluff_amp=0.11, fluff_lobes=12, cloud_scallop=0.18
        )

    ob, tags = b.finalize_object(col)
    min_z = min(v.co.z for v in ob.data.vertices)
    if abs(min_z) > 1e-6:
        for v in ob.data.vertices:
            v.co.z -= min_z
        ob.data.update()
    return ob, tags


# ---------------------------------------------------------------------------
# 5. Build 46-Bone Game Skeleton (RIG_ReindeerGirl) with 20 Finger Bones
# ---------------------------------------------------------------------------
def build_armature(col):
    arm_data = bpy.data.armatures.new("RIG_ReindeerGirl_Armature")
    arm_ob = bpy.data.objects.new("RIG_ReindeerGirl", arm_data)
    col.objects.link(arm_ob)

    bpy.context.view_layer.objects.active = arm_ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False, deform=True):
        bn = eb.new(name)
        bn.head = Vector(head)
        bn.tail = Vector(tail)
        bn.use_deform = deform
        if parent is not None:
            bn.parent = parent
            bn.use_connect = connect
        return bn

    b_root = add_bone("Root", (0, 0, 0.0), (0, -0.18, 0.0), parent=None, connect=False, deform=False)
    b_pelvis = add_bone("Pelvis", (0, 0, 0.41), (0, 0, 0.49), parent=b_root, connect=False)
    b_spine = add_bone("Spine", (0, 0, 0.49), (0, 0, 0.59), parent=b_pelvis, connect=True)
    b_chest = add_bone("Chest", (0, 0, 0.59), (0, 0, 0.69), parent=b_spine, connect=True)
    b_neck = add_bone("Neck", (0, 0, 0.69), (0, 0, 0.74), parent=b_chest, connect=True)
    b_head = add_bone("Head", (0, 0, 0.74), (0, 0, 1.18), parent=b_neck, connect=True)

    add_bone("HairBack", (0, 0.21, 0.94), (0, 0.30, 0.59), parent=b_head, connect=False)
    add_bone("CapeBack", (0, 0.14, 0.63), (0, 0.30, 0.27), parent=b_chest, connect=False)

    for side in (-1, 1):
        s_str = "L" if side > 0 else "R"
        add_bone(f"HairSide.{s_str}", (side * 0.25, 0.03, 0.96), (side * 0.35, 0.04, 0.61), parent=b_head, connect=False)

        sh = Vector((SHOULDER_L.x * side, SHOULDER_L.y, SHOULDER_L.z))
        el = Vector((ELBOW_L.x * side, ELBOW_L.y, ELBOW_L.z))
        wr = Vector((WRIST_L.x * side, WRIST_L.y, WRIST_L.z))
        _, u, s, n = get_hand_frame(side)
        hand_tip = wr + u * 0.056

        b_sh = add_bone(f"Shoulder.{s_str}", (side * 0.04, 0.0, 0.642), sh, parent=b_chest, connect=False)
        b_ua = add_bone(f"UpperArm.{s_str}", sh, el, parent=b_sh, connect=True)
        b_fa = add_bone(f"Forearm.{s_str}", el, wr, parent=b_ua, connect=True)
        b_ha = add_bone(f"Hand.{s_str}", wr, hand_tip, parent=b_fa, connect=True)

        # 5 Dedicated 2-segment Finger Chains on BOTH Hands (20 finger bones total)!
        for spec in FINGER_SPECS:
            fname = spec[0]
            p0, p1, p2, _, _ = finger_joints(side, spec)
            b_f1 = add_bone(f"{fname}_01.{s_str}", p0, p1, parent=b_ha, connect=False)
            add_bone(f"{fname}_02.{s_str}", p1, p2, parent=b_f1, connect=True)

        lx = 0.098 * side
        b_th = add_bone(f"Thigh.{s_str}", (lx, 0.005, 0.39), (lx, -0.008, 0.24), parent=b_pelvis, connect=False)
        b_sn = add_bone(f"Shin.{s_str}", (lx, -0.008, 0.24), (lx, 0.004, 0.08), parent=b_th, connect=True)
        b_ft = add_bone(f"Foot.{s_str}", (lx, 0.004, 0.08), (lx, -0.068, 0.032), parent=b_sn, connect=True)
        add_bone(f"Toe.{s_str}", (lx, -0.068, 0.032), (lx, -0.118, 0.032), parent=b_ft, connect=True)

    for bn in eb:
        if bn.name == "Root":
            bn.roll = 0.0
        elif bn.name.startswith(("Thumb", "Index", "Middle", "Ring", "Pinky")):
            side = 1 if bn.name.endswith(".L") else -1
            _, _, _, n = get_hand_frame(side)
            bn.align_roll(n)
        elif bn.name.startswith(("Shoulder", "UpperArm", "Forearm", "Hand")):
            bn.align_roll(Vector((0, 0, 1)))
        else:
            bn.align_roll(Vector((0, -1, 0)))

    bpy.ops.object.mode_set(mode="OBJECT")

    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"

    bc_def = arm_data.collections.new("Deform")
    bc_fin = arm_data.collections.new("Fingers")
    for bn in arm_data.bones:
        if bn.use_deform:
            bc_def.assign(bn)
        if any(bn.name.startswith(f) for f in ("Thumb", "Index", "Middle", "Ring", "Pinky")):
            bc_fin.assign(bn)

    return arm_ob


# ---------------------------------------------------------------------------
# 6. Analytical Normalized Skin Weight Assignment (<= 4 weights, zero bleed)
# ---------------------------------------------------------------------------
def clamp01(x):
    return max(0.0, min(1.0, x))


def lerp_blend(val, a, b):
    return clamp01((val - a) / (b - a + 1e-8))


def assign_weights(ob, tags, arm_ob):
    vgroups = {bn.name: ob.vertex_groups.new(name=bn.name) for bn in arm_ob.data.bones if bn.use_deform}

    def set_w(vidx, wdict):
        clean = [(k, float(v)) for k, v in wdict.items() if v >= 0.01 and k in vgroups]
        if not clean:
            clean = [("Pelvis", 1.0)]
        clean.sort(key=lambda kv: -kv[1])
        clean = clean[:4]
        tot = sum(v for _, v in clean)
        for k, v in clean:
            vgroups[k].add([vidx], v / tot, "REPLACE")

    for i, v in enumerate(ob.data.vertices):
        co = v.co
        tag, extra = tags[i]

        if tag == "Head":
            set_w(i, {"Head": 1.0})
        elif tag == "HairBack":
            t = lerp_blend(0.95 - co.z, 0.0, 0.24)
            set_w(i, {"Head": 1.0 - 0.85 * t, "HairBack": 0.85 * t})
        elif tag in ("HairSide.L", "HairSide.R"):
            t = lerp_blend(0.96 - co.z, 0.0, 0.24)
            set_w(i, {"Head": 1.0 - 0.86 * t, tag: 0.86 * t})
        elif tag == "Chest":
            set_w(i, {"Chest": 0.85, "Spine": 0.15})
        elif tag == "Belt":
            set_w(i, {"Spine": 0.65, "Pelvis": 0.35})
        elif tag == "Torso":
            z = co.z
            if z >= 0.73:
                t = lerp_blend(z, 0.73, 0.78)
                set_w(i, {"Neck": 1.0 - t, "Head": t})
            elif z >= 0.67:
                t = lerp_blend(z, 0.67, 0.73)
                set_w(i, {"Chest": 1.0 - t, "Neck": t})
            elif z >= 0.55:
                t = lerp_blend(z, 0.55, 0.67)
                set_w(i, {"Spine": 1.0 - t, "Chest": t})
            elif z >= 0.44:
                t = lerp_blend(z, 0.44, 0.55)
                set_w(i, {"Pelvis": 1.0 - t, "Spine": t})
            else:
                set_w(i, {"Pelvis": 1.0})
        elif tag == "Dress":
            z = co.z
            if z >= 0.55:
                t = lerp_blend(z, 0.55, 0.65)
                set_w(i, {"Spine": 1.0 - t, "Chest": t})
            elif z >= 0.43:
                t = lerp_blend(z, 0.43, 0.55)
                set_w(i, {"Pelvis": 1.0 - t, "Spine": t})
            else:
                leg_side = "Thigh.L" if co.x >= 0 else "Thigh.R"
                lat = lerp_blend(abs(co.x), 0.04, 0.16) * lerp_blend(0.41 - z, 0.0, 0.16)
                set_w(i, {"Pelvis": 1.0 - 0.25 * lat, leg_side: 0.25 * lat})
        elif tag == "Cape":
            back_f = lerp_blend(co.y, -0.06, 0.14)
            down_f = lerp_blend(0.65 - co.z, 0.0, 0.32)
            cb = back_f * down_f * 0.85
            sp = (1.0 - back_f) * down_f * 0.40
            ch = max(0.10, 1.0 - cb - sp)
            set_w(i, {"Chest": ch, "CapeBack": cb, "Spine": sp})
        elif tag.startswith("Arm."):
            side = extra
            s_str = "L" if side > 0 else "R"
            sh = Vector((SHOULDER_L.x * side, SHOULDER_L.y, SHOULDER_L.z))
            el = Vector((ELBOW_L.x * side, ELBOW_L.y, ELBOW_L.z))
            wr = Vector((WRIST_L.x * side, WRIST_L.y, WRIST_L.z))
            ua_v = el - sh
            fa_v = wr - el
            t_ua = (co - sh).dot(ua_v) / (ua_v.length_squared + 1e-8)
            t_fa = (co - el).dot(fa_v) / (fa_v.length_squared + 1e-8)
            if t_ua < 0.05:
                b_sh = lerp_blend(-t_ua, -0.05, 0.28)
                set_w(i, {f"UpperArm.{s_str}": 1.0 - b_sh, f"Shoulder.{s_str}": b_sh * 0.75, "Chest": b_sh * 0.25})
            elif t_ua < 0.80:
                set_w(i, {f"UpperArm.{s_str}": 1.0})
            elif t_fa < 0.20:
                b_el = lerp_blend(t_fa, -0.20, 0.20)
                set_w(i, {f"UpperArm.{s_str}": 1.0 - b_el, f"Forearm.{s_str}": b_el})
            elif t_fa < 0.85:
                set_w(i, {f"Forearm.{s_str}": 1.0})
            else:
                b_wr = lerp_blend(t_fa, 0.85, 1.05)
                set_w(i, {f"Forearm.{s_str}": 1.0 - b_wr * 0.4, f"Hand.{s_str}": b_wr * 0.4})
        elif tag.startswith("WristCuff."):
            s_str = "L" if extra > 0 else "R"
            set_w(i, {f"Forearm.{s_str}": 0.75, f"Hand.{s_str}": 0.25})
        elif tag.startswith("Hand."):
            side = extra
            s_str = "L" if side > 0 else "R"
            wrist, u, _, _ = get_hand_frame(side)
            along = (co - wrist).dot(u)
            if along < 0.008:
                b_fa = lerp_blend(0.008 - along, 0.0, 0.022)
                set_w(i, {f"Hand.{s_str}": 1.0 - 0.55 * b_fa, f"Forearm.{s_str}": 0.55 * b_fa})
            else:
                set_w(i, {f"Hand.{s_str}": 1.0})
        elif tag.startswith("Finger."):
            side, fname, p0, p1, p2 = extra
            s_str = "L" if side > 0 else "R"
            d1 = p1 - p0
            d2 = p2 - p1
            t1 = (co - p0).dot(d1) / (d1.length_squared + 1e-8)
            t2 = (co - p1).dot(d2) / (d2.length_squared + 1e-8)
            b1 = f"{fname}_01.{s_str}"
            b2 = f"{fname}_02.{s_str}"
            if t1 < 0.15:
                f_in = lerp_blend(t1, -0.22, 0.15)
                set_w(i, {f"Hand.{s_str}": 1.0 - f_in, b1: f_in})
            elif t1 < 0.78:
                set_w(i, {b1: 1.0})
            elif t2 < 0.22:
                f_mid = lerp_blend(t2, -0.22, 0.22)
                set_w(i, {b1: 1.0 - f_mid, b2: f_mid})
            else:
                set_w(i, {b2: 1.0})
        elif tag.startswith("Leg."):
            s_str = "L" if extra > 0 else "R"
            z = co.z
            if z > 0.35:
                t = lerp_blend(z, 0.35, 0.41)
                set_w(i, {f"Thigh.{s_str}": 1.0 - t * 0.7, "Pelvis": t * 0.7})
            elif z > 0.27:
                set_w(i, {f"Thigh.{s_str}": 1.0})
            elif z > 0.20:
                t = lerp_blend(0.27 - z, 0.0, 0.07)
                set_w(i, {f"Thigh.{s_str}": 1.0 - t, f"Shin.{s_str}": t})
            else:
                set_w(i, {f"Shin.{s_str}": 1.0})
        elif tag.startswith("Foot."):
            s_str = "L" if extra > 0 else "R"
            z = co.z
            if z > 0.13:
                t = lerp_blend(z, 0.13, 0.18)
                set_w(i, {f"Foot.{s_str}": 1.0 - 0.75 * t, f"Shin.{s_str}": 0.75 * t})
            elif co.y < -0.075:
                t = lerp_blend(-0.075 - co.y, 0.0, 0.035)
                set_w(i, {f"Foot.{s_str}": 1.0 - 0.65 * t, f"Toe.{s_str}": 0.65 * t})
            else:
                set_w(i, {f"Foot.{s_str}": 1.0})
        else:
            set_w(i, {"Pelvis": 1.0})

    ob.parent = arm_ob
    mod = ob.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_ob
    mod.use_vertex_groups = True


# ---------------------------------------------------------------------------
# 7. Blender 5.3 Slotted Actions / Channelbag Animations + World-Space Axis Helper
# ---------------------------------------------------------------------------
def build_world_rot_helper(arm_ob):
    inv_mats = {bn.name: bn.matrix_local.to_3x3().inverted() for bn in arm_ob.data.bones}

    def wrot(bname: str, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0) -> Quaternion:
        r_w = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
        m_inv = inv_mats[bname]
        r_local = m_inv @ r_w @ m_inv.inverted()
        return r_local.to_quaternion().normalized()

    return wrot


def local_q(rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    return Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_quaternion()


def build_periodic_action(arm_ob, name: str, frame_end: int, pose_fn):
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=arm_ob.name)
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    fcurves_rot = {}
    fcurves_loc = {}
    n_span = frame_end - 1

    for f in range(1, frame_end + 1):
        phase = 2.0 * math.pi * (f - 1) / n_span
        rot_dict, loc_dict = pose_fn(phase)

        for bname, quat in rot_dict.items():
            if bname not in fcurves_rot:
                dp = f'pose.bones["{bname}"].rotation_quaternion'
                fcurves_rot[bname] = [cb.fcurves.ensure(dp, index=i, group_name=bname) for i in range(4)]
            q = quat.normalized()
            if f > 1:
                prev_q = Quaternion([fcurves_rot[bname][i].keyframe_points[-1].co[1] for i in range(4)])
                if prev_q.dot(q) < 0.0:
                    q.negate()
            for i in range(4):
                kp = fcurves_rot[bname][i].keyframe_points.insert(f, q[i], options={"FAST"})
                kp.interpolation = "LINEAR"

        for bname, loc in loc_dict.items():
            if bname not in fcurves_loc:
                dp = f'pose.bones["{bname}"].location'
                fcurves_loc[bname] = [cb.fcurves.ensure(dp, index=i, group_name=bname) for i in range(3)]
            for i in range(3):
                kp = fcurves_loc[bname][i].keyframe_points.insert(f, loc[i], options={"FAST"})
                kp.interpolation = "LINEAR"

    for fc_list in list(fcurves_rot.values()) + list(fcurves_loc.values()):
        for fc in fc_list:
            fc.update()

    act.use_frame_range = True
    act.frame_start = 1.0
    act.frame_end = float(frame_end)

    ad = arm_ob.animation_data_create()
    track = ad.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name=name, start=1, action=act)
    strip.action_slot = slot
    track.mute = True
    return act, slot


def create_all_animations(arm_ob):
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 60

    wrot = build_world_rot_helper(arm_ob)
    finger_names = ["Thumb", "Index", "Middle", "Ring", "Pinky"]

    # 1. Idle (60 frames, 2.0s seamless loop)
    def idle_pose(ph):
        s1 = math.sin(ph)
        s2 = math.sin(ph - 0.55)
        b_up = 0.5 * (1.0 - math.cos(ph))
        rots = {
            "Pelvis": wrot("Pelvis", 0.0, 0.0, 1.8 * s1),
            "Spine": wrot("Spine", 2.0 * s1, 1.2 * s1, 0.8 * s1),
            "Chest": wrot("Chest", 2.5 * s1, -1.0 * s1, -0.8 * s1),
            "Neck": wrot("Neck", -1.5 * s1, 0.8 * s1, 0.0),
            "Head": wrot("Head", -3.0 * b_up + 1.5 * s1, 3.0 * s1, 2.5 * s1),
            "HairBack": wrot("HairBack", 3.5 * s2, 0.0, 2.0 * s2),
            "HairSide.L": wrot("HairSide.L", 1.5 * s2, -3.2 * s2, 0.0),
            "HairSide.R": wrot("HairSide.R", 1.5 * s2,  3.2 * s2, 0.0),
            "CapeBack": wrot("CapeBack", 4.0 * s2, 0.0, 1.5 * s2),
            "Shoulder.L": wrot("Shoulder.L", 0.0, -2.5 * b_up, 0.0),
            "Shoulder.R": wrot("Shoulder.R", 0.0,  2.5 * b_up, 0.0),
            "UpperArm.L": wrot("UpperArm.L", 2.0 * s1, -4.5 * b_up, 2.5 * s1),
            "UpperArm.R": wrot("UpperArm.R", -2.0 * s1, 4.5 * b_up, 2.5 * s1),
            "Forearm.L": wrot("Forearm.L", 0.0, -3.5 * b_up, 5.0 * b_up),
            "Forearm.R": wrot("Forearm.R", 0.0,  3.5 * b_up, -5.0 * b_up),
            "Hand.L": wrot("Hand.L", 0.0, -3.0 * s2, 2.0 * s2),
            "Hand.R": wrot("Hand.R", 0.0,  3.0 * s2, -2.0 * s2),
        }
        for side_str in ("L", "R"):
            for idx, fn in enumerate(finger_names):
                curl = 5.0 + 6.0 * (0.5 + 0.5 * math.sin(ph - idx * 0.20))
                rots[f"{fn}_01.{side_str}"] = local_q(curl, 0.0, 0.0)
                rots[f"{fn}_02.{side_str}"] = local_q(curl * 1.1, 0.0, 0.0)

        locs = {"Pelvis": Vector((0.0, 0.0, 0.008 * b_up))}
        return rots, locs

    # 2. Wave (48 frames, 1.6s seamless loop: cheerful Right-hand wave clear of curly side hair!)
    def wave_pose(ph):
        w2 = math.sin(2.0 * ph)
        w2_lag = math.sin(2.0 * ph - 0.45)
        s1 = math.sin(ph)
        b_up = 0.5 * (1.0 - math.cos(2.0 * ph))
        rots = {
            "Pelvis": wrot("Pelvis", 0.0, 0.0, 3.0 * s1),
            "Spine": wrot("Spine", -2.5, 4.0 + 1.5 * s1, 2.0 * s1),
            "Chest": wrot("Chest", -3.0, 4.5 + 1.5 * s1, 2.5 * s1),
            "Neck": wrot("Neck", -1.5, -3.0, 0.0),
            "Head": wrot("Head", -4.0 + 2.5 * w2, -9.0 - 3.0 * s1, -4.0),
            "HairBack": wrot("HairBack", 4.5 * w2_lag, 3.5 * s1, 0.0),
            "HairSide.L": wrot("HairSide.L", 2.0 * w2_lag, -5.0 * b_up, 0.0),
            "HairSide.R": wrot("HairSide.R", 2.0 * w2_lag,  5.0 * b_up, 0.0),
            "CapeBack": wrot("CapeBack", 4.5 * w2_lag, 2.5 * s1, 0.0),
            "Shoulder.L": wrot("Shoulder.L", 0.0, -4.0 * b_up, 0.0),
            "UpperArm.L": wrot("UpperArm.L", 4.0, -8.0 - 4.0 * b_up, 8.0),
            "Forearm.L": wrot("Forearm.L", 0.0, -10.0, 12.0 + 4.0 * s1),
            "Hand.L": wrot("Hand.L", 0.0, -5.0 * s1, 4.0),
            # Right arm raised proudly OUT & FORWARD beside cheek (100% clear of hair AND eye!)
            "Shoulder.R": wrot("Shoulder.R",  0.0, 14.0 + 3.0 * w2, 12.0),
            "UpperArm.R": wrot("UpperArm.R", -8.0, 50.0 + 5.0 * w2, 20.0),
            "Forearm.R":  wrot("Forearm.R",  -6.0, 30.0 + 18.0 * w2, 10.0),
            "Hand.R":     wrot("Hand.R",      0.0, 16.0 * w2_lag, 6.0),
        }
        for idx, fn in enumerate(finger_names):
            flutter = 4.0 + 9.0 * (0.5 + 0.5 * math.sin(2.0 * ph - idx * 0.25))
            rots[f"{fn}_01.R"] = local_q(flutter, 0.0, 0.0)
            rots[f"{fn}_02.R"] = local_q(flutter * 0.9, 0.0, 0.0)
            l_curl = 10.0 + 4.0 * b_up
            rots[f"{fn}_01.L"] = local_q(l_curl, 0.0, 0.0)
            rots[f"{fn}_02.L"] = local_q(l_curl * 1.1, 0.0, 0.0)

        locs = {"Pelvis": Vector((0.008 * s1, 0.0, 0.009 * b_up))}
        return rots, locs

    # 3. HappyBounce (36 frames, 1.2s seamless loop)
    def bounce_pose(ph):
        b_up = 0.5 * (1.0 - math.cos(ph))
        b_lag = 0.5 * (1.0 - math.cos(ph - 0.6))
        sw = math.sin(ph)
        knee = 22.0 * (1.0 - b_up)
        rots = {
            "Pelvis": wrot("Pelvis", 4.0 * (1.0 - b_up) - 2.0 * b_up, 0.0, 5.0 * sw),
            "Spine": wrot("Spine", 3.0 * (1.0 - b_up) - 4.0 * b_up, 3.0 * sw, -2.0 * sw),
            "Chest": wrot("Chest", 2.0 * (1.0 - b_up) - 5.0 * b_up, 3.5 * sw, -3.0 * sw),
            "Neck": wrot("Neck", -2.0 * b_up, -2.0 * sw, 0.0),
            "Head": wrot("Head", 3.0 * (1.0 - b_up) - 7.0 * b_up, 6.0 * sw, 3.0 * sw),
            "HairBack": wrot("HairBack", -6.0 + 18.0 * b_lag, 4.0 * sw, 0.0),
            "HairSide.L": wrot("HairSide.L", 4.0 * b_lag, -14.0 * b_lag, 0.0),
            "HairSide.R": wrot("HairSide.R", 4.0 * b_lag,  14.0 * b_lag, 0.0),
            "CapeBack": wrot("CapeBack", -5.0 + 20.0 * b_lag, 3.0 * sw, 0.0),
            "Shoulder.L": wrot("Shoulder.L", 0.0, -14.0 * b_up, 0.0),
            "Shoulder.R": wrot("Shoulder.R", 0.0,  14.0 * b_up, 0.0),
            "UpperArm.L": wrot("UpperArm.L", -10.0 * b_up, -46.0 * b_up + 6.0, -20.0 * b_up),
            "UpperArm.R": wrot("UpperArm.R", -10.0 * b_up,  46.0 * b_up - 6.0,  20.0 * b_up),
            "Forearm.L":  wrot("Forearm.L",   -6.0 * b_up, -20.0 * b_up, -14.0 * b_up),
            "Forearm.R":  wrot("Forearm.R",   -6.0 * b_up,  20.0 * b_up,  14.0 * b_up),
            "Hand.L":     wrot("Hand.L",       0.0, -10.0 * b_up, 6.0 * b_up),
            "Hand.R":     wrot("Hand.R",       0.0,  10.0 * b_up, -6.0 * b_up),
            "Thigh.L": wrot("Thigh.L", -knee * 0.85, -4.0 * b_up, 0.0),
            "Thigh.R": wrot("Thigh.R", -knee * 0.85,  4.0 * b_up, 0.0),
            "Shin.L":  wrot("Shin.L",   knee * 1.55, 0.0, 0.0),
            "Shin.R":  wrot("Shin.R",   knee * 1.55, 0.0, 0.0),
            "Foot.L":  wrot("Foot.L",  -knee * 0.70 + 12.0 * b_up, 0.0, 0.0),
            "Foot.R":  wrot("Foot.R",  -knee * 0.70 + 12.0 * b_up, 0.0, 0.0),
        }
        for side_str in ("L", "R"):
            for idx, fn in enumerate(finger_names):
                curl = 22.0 * (1.0 - b_up) + 2.0
                rots[f"{fn}_01.{side_str}"] = local_q(curl, 0.0, 0.0)
                rots[f"{fn}_02.{side_str}"] = local_q(curl * 1.1, 0.0, 0.0)

        locs = {"Pelvis": Vector((0.012 * sw, 0.0, -0.014 * (1.0 - b_up) + 0.052 * b_up))}
        return rots, locs

    a_idle, s_idle = build_periodic_action(arm_ob, "Idle", 60, idle_pose)
    a_wave, s_wave = build_periodic_action(arm_ob, "Wave", 48, wave_pose)
    a_bounce, s_bounce = build_periodic_action(arm_ob, "HappyBounce", 36, bounce_pose)

    arm_ob.animation_data.action = a_idle
    arm_ob.animation_data.action_slot = s_idle
    bpy.context.scene.frame_set(1)
    return [a_idle, a_wave, a_bounce]


# ---------------------------------------------------------------------------
# 8. High-Craft Studio Lighting & Turnaround / 5-Finger Close-Up / AnimPreview
# ---------------------------------------------------------------------------
def setup_studio_render(scene, engine="CYCLES", res_x=640, res_y=720):
    scene.render.engine = engine
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False

    # Khronos PBR Neutral keeps stylized crimson, warm peach skin & chestnut hair rich & true-to-albedo!
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
        scene.view_settings.look = "None"
    except TypeError:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.08

    if engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 40
        scene.cycles.use_denoising = True

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    wout = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.86, 0.91, 0.97, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    nt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    scol = bpy.data.collections.new("Studio_Temp")
    scene.collection.children.link(scol)

    def add_area(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lob = bpy.data.objects.new(name, ldata)
        scol.objects.link(lob)
        lob.location = Vector(loc)
        lob.rotation_euler = (Vector(target) - lob.location).to_track_quat("-Z", "Y").to_euler()
        return lob

    add_area("KeyLight",  (-1.8, -2.5, 2.4), (0, 0, 0.72), 185.0, 1.8, (1.00, 0.96, 0.91))
    add_area("FillLight", ( 2.2, -1.9, 1.8), (0, 0, 0.72),  90.0, 2.4, (0.95, 0.97, 1.00))
    add_area("RimLight",  ( 0.3,  2.5, 2.1), (0, 0, 0.78), 145.0, 1.6, (1.00, 0.97, 0.93))
    add_area("FrontFill", ( 0.0, -2.6, 0.7), (0, 0, 0.68),  48.0, 2.2, (1.00, 0.98, 0.95))

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.25, depth=0.02, location=(0, 0, -0.011))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    scol.objects.link(floor)
    fmat = bpy.data.materials.new("M_StudioFloor")
    bsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.91, 0.94, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.84
    floor.data.materials.append(fmat)

    cdata = bpy.data.cameras.new("StudioCam")
    cdata.lens = 55.0
    cam = bpy.data.objects.new("StudioCam", cdata)
    scol.objects.link(cam)
    scene.camera = cam
    return scol, cam


def aim_camera(cam, loc, target, lens=55.0):
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def render_tile_to_array(scene, tmp_path):
    scene.render.filepath = tmp_path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp_path)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))


def stitch_grid(tiles, rows, cols, out_path, border=8, bg_col=(0.16, 0.20, 0.26, 1.0)):
    th, tw, _ = tiles[0].shape
    out_h = rows * th + (rows + 1) * border
    out_w = cols * tw + (cols + 1) * border
    canvas = np.empty((out_h, out_w, 4), dtype=np.float32)
    canvas[...] = bg_col
    for idx, tile in enumerate(tiles):
        r = idx // cols
        c = idx % cols
        y1 = out_h - border - r * (th + border)
        y0 = y1 - th
        x0 = border + c * (tw + border)
        x1 = x0 + tw
        canvas[y0:y1, x0:x1, :] = tile
    write_png_rgba(out_path, canvas)


def render_all_previews(arm_ob):
    scene = bpy.context.scene
    scol, cam = setup_studio_render(scene, engine="CYCLES", res_x=640, res_y=720)
    scene.cycles.samples = 40
    tmp_path = os.path.join(RENDER_DIR, "_tmp_tile.png")

    orig_action = arm_ob.animation_data.action if arm_ob.animation_data else None
    orig_slot = arm_ob.animation_data.action_slot if arm_ob.animation_data else None
    if arm_ob.animation_data:
        arm_ob.animation_data.action = None
    for pb in arm_ob.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

    # A. 2x2 Turnaround Sheet (Front, 3/4 Front, Left Side, Back)
    target = (0.0, 0.0, 0.69)
    dist = 2.68
    cam_z = 0.78
    angles = [
        (0.0, -dist, cam_z),
        (-dist * 0.56, -dist * 0.83, cam_z),
        (dist, 0.0, cam_z),
        (0.0,  dist, cam_z),
    ]
    turn_tiles = []
    for loc in angles:
        aim_camera(cam, loc, target, lens=52.0)
        turn_tiles.append(render_tile_to_array(scene, tmp_path))
    stitch_grid(turn_tiles, 2, 2, os.path.join(RENDER_DIR, "ReindeerGirl_Turnaround.png"))

    # B. Unobstructed 2x2 Hands 5-Finger Close-Up (Left Front-Oblique, Left Dorsal, Right Front-Oblique, Right Dorsal)
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.cycles.samples = 44
    hand_tiles = []
    for side in (1, -1):
        wrist, u, s, n = get_hand_frame(side)
        palm_mid = wrist + u * 0.056
        cam_palm = palm_mid + Vector((0.09 * side, -0.25, -0.14))
        aim_camera(cam, cam_palm, palm_mid, lens=65.0)
        hand_tiles.append(render_tile_to_array(scene, tmp_path))
        cam_back = palm_mid + n * 0.25 + Vector((0.03 * side, -0.04, 0.03))
        aim_camera(cam, cam_back, palm_mid, lens=65.0)
        hand_tiles.append(render_tile_to_array(scene, tmp_path))
    stitch_grid(hand_tiles, 2, 2, os.path.join(RENDER_DIR, "ReindeerGirl_Hands5Fingers.png"))

    # C. Animation Preview Contact Sheet (Idle x2, Wave x2, HappyBounce x2 = 2x3 grid)
    scene.render.resolution_x = 540
    scene.render.resolution_y = 640
    scene.cycles.samples = 32
    anim_shots = [
        ("Idle",        15),
        ("Idle",        45),
        ("Wave",        13),
        ("Wave",        25),
        ("HappyBounce",  1),
        ("HappyBounce", 19),
    ]
    anim_tiles = []
    aim_camera(cam, (-0.70, -2.72, 0.80), (0.0, 0.0, 0.70), lens=50.0)
    for act_name, frame in anim_shots:
        act = bpy.data.actions[act_name]
        arm_ob.animation_data.action = act
        arm_ob.animation_data.action_slot = act.slots[0]
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        anim_tiles.append(render_tile_to_array(scene, tmp_path))
    stitch_grid(anim_tiles, 2, 3, os.path.join(RENDER_DIR, "ReindeerGirl_AnimPreview.png"))

    if os.path.exists(tmp_path):
        os.remove(tmp_path)
    for ob in list(scol.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(scol)

    if arm_ob.animation_data:
        arm_ob.animation_data.action = orig_action
        arm_ob.animation_data.action_slot = orig_slot
    scene.frame_set(1)
    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# 9. Export GLB & Summary
# ---------------------------------------------------------------------------
def glb_summary(path):
    with open(path, "rb") as f:
        magic, _, _ = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            return {"error": "not a GLB"}
        clen, _ = struct.unpack("<II", f.read(8))
        doc = json.loads(f.read(clen))
    tris = 0
    for m in doc.get("meshes", []):
        for p in m.get("primitives", []):
            acc = doc["accessors"][p["indices"]] if "indices" in p else None
            tris += (acc["count"] // 3) if acc else 0
    return {
        "file_bytes": os.path.getsize(path),
        "nodes": len(doc.get("nodes", [])),
        "meshes": len(doc.get("meshes", [])),
        "materials": len(doc.get("materials", [])),
        "images": len(doc.get("images", [])),
        "skins": len(doc.get("skins", [])),
        "animations": len(doc.get("animations", [])),
        "animation_names": [a.get("name") for a in doc.get("animations", [])],
        "tris": tris,
    }


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    char_col = bpy.data.collections.new("ReindeerGirl")
    scene.collection.children.link(char_col)

    print("[1/7] Generating painted PBR PNG textures (v2 Ref Row 3 match)...")
    imgs = generate_all_textures()
    mats = create_all_materials(imgs)

    print("[2/7] Building sculpted ReindeerGirl v2 meshes (curly hair, cloud fur, 5-finger hands)...")
    ob_head, tags_head = build_head_object(mats, char_col)
    ob_hair, tags_hair = build_hair_object(mats, char_col)
    ob_hb, tags_hb = build_headband_object(mats, char_col)
    ob_outfit, tags_outfit = build_outfit_and_body_object(mats, char_col)
    mesh_objs = [ob_head, ob_hair, ob_hb, ob_outfit]

    for ob in mesh_objs:
        ob.location = (0, 0, 0)
        ob.rotation_euler = (0, 0, 0)
        ob.scale = (1, 1, 1)

    print("[3/7] Building 46-bone game skeleton with 20 finger bones...")
    arm_ob = build_armature(char_col)

    print("[4/7] Assigning clean analytical normalized weights (<= 4 influences/vert)...")
    assign_weights(ob_head, tags_head, arm_ob)
    assign_weights(ob_hair, tags_hair, arm_ob)
    assign_weights(ob_hb, tags_hb, arm_ob)
    assign_weights(ob_outfit, tags_outfit, arm_ob)

    print("[5/7] Creating 3 seamless looping animations (Idle, Wave, HappyBounce) + NLA...")
    actions = create_all_animations(arm_ob)

    print("[6/7] Packing textures & saving ReindeerGirl.blend...")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    print("[7/7] Exporting ReindeerGirl.glb...")
    bpy.ops.object.select_all(action="DESELECT")
    arm_ob.select_set(True)
    for ob in mesh_objs:
        ob.select_set(True)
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
        export_all_influences=False,
        export_def_bones=True,
        export_cameras=False,
        export_lights=False,
    )

    print("[Bonus] Rendering Turnaround, Hands 5-Fingers Close-up, and Animation Preview...")
    render_all_previews(arm_ob)

    total_tris = 0
    mesh_stats = {}
    z_min, z_max = 1e9, -1e9
    for ob in mesh_objs:
        tris = sum(max(1, len(p.vertices) - 2) for p in ob.data.polygons)
        total_tris += tris
        zs = [v.co.z for v in ob.data.vertices]
        z_min = min(z_min, min(zs))
        z_max = max(z_max, max(zs))
        mesh_stats[ob.name] = {"tris": tris, "verts": len(ob.data.vertices)}

    summary = {
        "blend": BLEND_PATH,
        "glb": glb_summary(GLB_PATH),
        "total_tris": total_tris,
        "bones_total": len(arm_ob.data.bones),
        "bones_deform": sum(1 for b in arm_ob.data.bones if b.use_deform),
        "actions": [a.name for a in actions],
        "ground_z": round(z_min, 5),
        "height_m": round(z_max - z_min, 4),
        "meshes": mesh_stats,
    }
    print("@@BUILD_SUMMARY@@" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
