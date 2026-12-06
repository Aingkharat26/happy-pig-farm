"""
Reproducible Blender 5.3 Headless Builder for Character 2: PinkPigGirl (v2 Polish)
Workspace: D:\\ModelPigHappyPigFarm\\chibi_characters\\PinkPigGirl\\

Upgrades in v2 (closely matching Reference Sheet Row 2):
  - Compact adorable ~1:2.4 chibi proportions (~1.22m tall, grounded Z=0, facing -Y)
  - Soft chubby mochi-cheek chibi face, huge glossy warm-chocolate-to-amber anime eyes
    (surface-conformal lenses so side profile is spotless), delicate curved upper lashes,
    soft rose-brown eyebrows, tiny button nose, happy wide D-shaped open smiling mouth,
    and warm glowing rosy cheek blush
  - Soft velvety stylized skin (roughness 0.70, low specular, no plastic glare)
  - Smooth glossy bubblegum-pink hair dome (analytical UV + angel-ring highlight, zero lumps),
    soft rounded overlapping chibi bangs (zero spiky v1 bangs!), smooth cheek-framing side locks,
    and two plump bouncy woven braided pigtails with red/pink ribbon bows & curled puff tips
  - Plump cozy white piggy bonnet/beret cap tilted back on crown with soft pillowy pink & white
    scalloped ruffles, sculpted pink piggy snout, nostrils, dark glossy eyes, rosy cheeks,
    floppy piggy ears, and cute ribbon bow accents (matching Front, Side, Back & Top Hat views!)
  - Refined outfit: crisp white puff-sleeve blouse, Peter Pan collar, neat red collar bow,
    back corset ribbon lacing & bow, fuller bell-shaped pink pinafore apron dress with
    aspect-calibrated round piggy face emblem & soft white scalloped ruffle hem, compact
    brown leather waist pouches tucked snugly against hips, white sock cuffs & chunky brown boots
  - NON-NEGOTIABLE 5 clearly separated, countable bare peach fingers per hand (Thumb, Index,
    Middle, Ring, Pinky) in continuous seamless quad geometry + 20 dedicated finger bones
  - 52-bone symmetric game-ready armature (QUATERNION bones, <=4 influences/vert, 0 scale keys)
  - 3 seamless looping Blender 5.3 Slotted Actions pushed to NLA tracks (30 FPS):
      Idle (60f), Wave (48f), HappyBounce (48f)
  - Saves PinkPigGirl.blend (packed textures) and exports PinkPigGirl.glb
  - Renders bright pastel high-craft studio Turnaround (3x2 incl. Face Close-up & Top Piggy Hat),
    Hands5Fingers close-up, and AnimPreview contact sheets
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
# PATHS & COMPACT CHIBI ANATOMICAL LANDMARKS (~1:2.4 head-to-body ratio!)
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(BASE_DIR, "textures")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
BLEND_PATH = os.path.join(BASE_DIR, "PinkPigGirl.blend")
GLB_PATH = os.path.join(BASE_DIR, "PinkPigGirl.glb")

os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

# Meters, Z-up, facing -Y, Left = +X, Right = -X, grounded at Z = 0.000
HEAD_CENTER = Vector((0.0, 0.0, 0.905))
HEAD_RADII = (0.224, 0.204, 0.198)

HIP_Z = 0.440
WAIST_Z = 0.488
CHEST_Z = 0.615
NECK_Z = 0.692
SHOULDER_X = 0.148
SHOULDER_Z = 0.635
ELBOW_POS_L = Vector((0.218, -0.004, 0.548))
WRIST_POS_L = Vector((0.274, -0.024, 0.468))

# Hand orientation frame for Left Hand (+X side)
# Cute relaxed downward-outward chibi A-pose with palms angled slightly forward
# so all 5 separated fingers fan cleanly and visibly from Front & Close-up!
HAND_FWD_L = Vector((0.56, -0.14, -0.82)).normalized()
HAND_PALM_L = Vector((-0.56, -0.68, -0.47)).normalized()
HAND_PALM_L = (HAND_PALM_L - HAND_FWD_L * HAND_PALM_L.dot(HAND_FWD_L)).normalized()
HAND_DORSAL_L = (-HAND_PALM_L).normalized()
HAND_PINKY_L = HAND_DORSAL_L.cross(HAND_FWD_L).normalized()
HAND_DORSAL_L = HAND_FWD_L.cross(HAND_PINKY_L).normalized()


def mirror_vec_x(v):
    return Vector((-v.x, v.y, v.z))


# ==============================================================================
# HEAD SURFACE FUNCTION (shared by Head_Face, Eyes, Lashes, Brows & Mouth!)
# ==============================================================================
def chibi_head_deform(p):
    """Soft, chubby mochi-cheek anime-chibi head shape (local space around HEAD_CENTER)."""
    rx, ry, rz = HEAD_RADII
    z_norm = p.z / rz
    # Wide adorable lower cheeks (peak around z_norm = -0.30)
    cheek_bulge = 1.0 + 0.095 * math.exp(-((z_norm + 0.30) / 0.36) ** 2)
    # Soft gentle rounded chin taper (no sharp chin!)
    chin_taper = 1.0 - 0.11 * max(0.0, (-z_norm - 0.56) / 0.44) ** 1.7
    # Slight cute fullness across mid-lower cheeks in front (-Y)
    front_factor = max(0.0, -p.y / ry)
    x = p.x * cheek_bulge * chin_taper
    # Gently flattened anime front face plane (avoids bulging snout/forehead in side view!)
    y = p.y * (1.0 - 0.065 * (front_factor ** 1.4))
    # Subtle soft lower-cheek roundness in front
    if y < -0.05:
        cheek_front = math.exp(-((abs(x) - 0.115) / 0.075) ** 2) * math.exp(-((z_norm + 0.32) / 0.30) ** 2)
        y -= 0.008 * cheek_front
    z = p.z
    # Tiny cute upturned chibi button nose at center-front (x~0, y<0, z~-0.052)
    if y < -0.10:
        dn = math.sqrt((x / 0.020) ** 2 + ((z + 0.052) / 0.015) ** 2)
        if dn < 1.0:
            y -= 0.010 * ((1.0 - dn * dn) ** 1.6)
    return Vector((x, y, z))


def head_front_surface_point(x_req, z_req, normal_offset=0.0):
    """Evaluate exact front (-Y) world-space surface point & outward normal on Head_Face
    at local (x_req, z_req) so eyes, lashes, brows & mouth conform 100% smoothly!
    """
    rx, ry, rz = HEAD_RADII
    # Approximate unit sphere direction whose deformed (x, z) matches (x_req, z_req)
    ux = max(-0.92, min(0.92, x_req / (rx * 1.04)))
    uz = max(-0.92, min(0.92, z_req / rz))
    # 3 quick Newton-style refinement steps on (ux, uz) so deformed (x, z) matches accurately
    for _ in range(4):
        s2 = ux * ux + uz * uz
        if s2 >= 0.96:
            sc = math.sqrt(0.96 / s2)
            ux *= sc
            uz *= sc
        uy = -math.sqrt(max(0.02, 1.0 - ux * ux - uz * uz))
        d = chibi_head_deform(Vector((ux * rx, uy * ry, uz * rz)))
        ux += (x_req - d.x) / (rx * 1.10)
        uz += (z_req - d.z) / (rz * 1.05)

    s2 = ux * ux + uz * uz
    if s2 >= 0.96:
        sc = math.sqrt(0.96 / s2)
        ux *= sc
        uz *= sc
    uy = -math.sqrt(max(0.02, 1.0 - ux * ux - uz * uz))
    p0 = chibi_head_deform(Vector((ux * rx, uy * ry, uz * rz)))

    # Finite-difference outward normal on deformed surface
    eps = 0.004
    ux_e = min(0.95, ux + eps)
    uy_e = -math.sqrt(max(0.01, 1.0 - ux_e * ux_e - uz * uz))
    px = chibi_head_deform(Vector((ux_e * rx, uy_e * ry, uz * rz)))
    uz_e = min(0.95, uz + eps)
    uy_z = -math.sqrt(max(0.01, 1.0 - ux * ux - uz_e * uz_e))
    pz = chibi_head_deform(Vector((ux * rx, uy_z * ry, uz_e * rz)))
    n = (px - p0).cross(pz - p0)
    if n.y > 0:
        n = -n
    if n.length < 1e-6:
        n = Vector((0.0, -1.0, 0.0))
    else:
        n.normalize()
    return HEAD_CENTER + p0 + n * normal_offset, n


# ==============================================================================
# UTILITY: PURE-PYTHON PNG WRITER + BLENDER IMAGE LOADER
# ==============================================================================
def write_png_rgba_fast(filepath, rgba_float):
    """Write HxWx4 float32 [0..1] (row 0 = top) directly to standard 8-bit RGBA PNG."""
    h, w, _ = rgba_float.shape
    u8 = np.clip(np.rint(rgba_float * 255.0), 0, 255).astype(np.uint8)
    raw = np.concatenate([np.zeros((h, 1), dtype=np.uint8), u8.reshape(h, w * 4)], axis=1)
    compressed = zlib.compress(np.ascontiguousarray(raw).tobytes(), level=6)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    with open(filepath, "wb") as f:
        f.write(png_bytes)


def save_rgba_png(name, rgba_float, filepath, is_data=False, load_into_blender=True):
    """Save HxWx4 float32 [0..1] array (row 0 = top) to PNG and optionally load into bpy.data.images."""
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


def ellipse_mask(u, v, cx, cy, rx, ry, feather=0.01):
    d = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
    return 1.0 - smoothstep(1.0 - feather, 1.0 + feather, d)


def blend_rgb(dst, color, mask):
    m = np.clip(mask, 0.0, 1.0)[..., None]
    return dst * (1.0 - m) + color[None, None, :] * m


# ==============================================================================
# 1. PAINTED CHIBI PBR TEXTURE GENERATOR (Saved to textures/*.png)
# ==============================================================================
def generate_textures():
    """Generate vibrant, crisp hand-painted stylized chibi PBR textures in TEX_DIR."""
    imgs = {}

    # ---- A. WARM PEACHY FACE TEXTURE WITH GLOWING ROSY BLUSH (1024x1024) ----
    res = 1024
    u = np.linspace(0.0, 1.0, res, dtype=np.float32)[None, :]
    v = np.linspace(1.0, 0.0, res, dtype=np.float32)[:, None]

    skin_base = srgb_hex("#FFE0CE")
    skin_warm = srgb_hex("#F4B89E")
    skin_hi = srgb_hex("#FFF0E6")
    blush_outer = srgb_hex("#FF99B4")
    blush_core = srgb_hex("#FF648F")

    rgb = np.ones((res, res, 3), dtype=np.float32) * skin_base[None, None, :]
    rad = np.sqrt((u - 0.5) ** 2 + (v - 0.48) ** 2)
    rgb = blend_rgb(rgb, skin_warm, smoothstep(0.28, 0.58, rad) * 0.36)
    rgb = blend_rgb(rgb, skin_hi, (1.0 - smoothstep(0.0, 0.24, np.sqrt((u - 0.5) ** 2 + (v - 0.54) ** 2))) * 0.28)

    # Rich, adorable glowing rosy chibi cheek blush right below outer eye corners!
    # Head UV: u = 0.5 + (x / 0.255) * 0.42, v = 0.5 + (z / 0.225) * 0.42
    # Cheeks sit at x ≈ ±0.118 -> u = 0.5 ± 0.194; z ≈ -0.070 -> v = 0.370
    for sx in (-1.0, 1.0):
        cx = 0.50 + sx * 0.188
        cy = 0.365
        m_halo = ellipse_mask(u, v, cx, cy, 0.098, 0.056, feather=0.55)
        m_mid = ellipse_mask(u, v, cx, cy, 0.068, 0.038, feather=0.45)
        m_core = ellipse_mask(u, v, cx, cy, 0.042, 0.024, feather=0.40)
        rgb = blend_rgb(rgb, blush_outer, m_halo * 0.58)
        rgb = blend_rgb(rgb, blush_core, m_mid * 0.55)
        rgb = blend_rgb(rgb, srgb_hex("#FF5484"), m_core * 0.35)
        # Tiny cute pastel gloss dot on upper-outer cheek
        m_dot = ellipse_mask(u, v, cx + sx * 0.022, cy + 0.010, 0.011, 0.006, feather=0.35)
        rgb = blend_rgb(rgb, srgb_hex("#FFF7FA"), m_dot * 0.62)

    # Subtle cute rosy blush tint on tiny button nose
    m_nose = ellipse_mask(u, v, 0.50, 0.405, 0.030, 0.018, feather=0.55)
    rgb = blend_rgb(rgb, blush_outer, m_nose * 0.32)

    # Very soft warm eye-socket shading & gentle chin warmth
    for sx in (-1.0, 1.0):
        m_sock = ellipse_mask(u, v, 0.50 + sx * 0.140, 0.460, 0.075, 0.082, feather=0.45)
        rgb = blend_rgb(rgb, srgb_hex("#F0BEA8"), m_sock * 0.22)
    m_chin = ellipse_mask(u, v, 0.50, 0.21, 0.15, 0.07, feather=0.55)
    rgb = blend_rgb(rgb, skin_warm, m_chin * 0.26)

    rgba = np.concatenate([rgb, np.ones((res, res, 1), dtype=np.float32)], axis=-1)
    imgs["face_bc"] = save_rgba_png("T_PinkPigGirl_Face_BaseColor", rgba,
                                    os.path.join(TEX_DIR, "T_PinkPigGirl_Face_BaseColor.png"))

    # ---- B. HUGE GLOSSY WARM-BROWN ANIME-CHIBI EYE TEXTURE (1024x1024) ------
    # Matches Ref Row 2: Huge dark-chocolate iris filling ~82% of eye, glowing golden-amber
    # lower crescent, crisp huge upper-left catchlight + cute lower-right sparkle!
    res_e = 1024
    ue = np.linspace(0.0, 1.0, res_e, dtype=np.float32)[None, :]
    ve = np.linspace(1.0, 0.0, res_e, dtype=np.float32)[:, None]

    sclera = srgb_hex("#FFFDFC")
    sclera_sh = srgb_hex("#DDD3DC")
    ergb = np.ones((res_e, res_e, 3), dtype=np.float32) * sclera[None, None, :]
    ergb = blend_rgb(ergb, sclera_sh, smoothstep(0.58, 0.94, ve) * 0.58)

    # HUGE round-oval chocolate-brown iris!
    ix, iy = 0.50, 0.48
    irx, iry = 0.405, 0.435
    d_iris = np.sqrt(((ue - ix) / irx) ** 2 + ((ve - iy) / iry) ** 2)
    m_iris_rim = 1.0 - smoothstep(0.955, 1.015, d_iris)
    m_iris_in = 1.0 - smoothstep(0.86, 0.92, d_iris)

    # Rich dark espresso outer iris ring
    ergb = blend_rgb(ergb, srgb_hex("#1D0A08"), m_iris_rim)

    # Deep dark chocolate top -> warm chestnut mid -> luminous amber-honey bottom
    grad_y = np.clip((ve - (iy - iry)) / (2.0 * iry), 0.0, 1.0)
    col_top = srgb_hex("#1F0A08")
    col_mid = srgb_hex("#5B2114")
    col_low = srgb_hex("#C96F32")
    iris_col = (col_low[None, None, :] * (1.0 - smoothstep(0.06, 0.48, grad_y))[..., None]
                + col_mid[None, None, :] * (smoothstep(0.06, 0.48, grad_y) * (1.0 - smoothstep(0.42, 0.80, grad_y)))[..., None]
                + col_top[None, None, :] * smoothstep(0.42, 0.80, grad_y)[..., None])
    ang = np.arctan2(ve - iy, ue - ix)
    fibers = 0.5 + 0.5 * np.sin(ang * 28.0)
    iris_col = np.clip(iris_col * (0.93 + 0.14 * fibers[..., None]), 0.0, 1.0)
    ergb = ergb * (1.0 - m_iris_in[..., None]) + iris_col * m_iris_in[..., None]

    # Glowing warm golden-amber lower crescent (signature adorable anime-chibi sparkle!)
    m_cresc = (ellipse_mask(ue, ve, ix, iy - 0.155, 0.295, 0.165, feather=0.22)
               * (1.0 - ellipse_mask(ue, ve, ix, iy - 0.025, 0.285, 0.165, feather=0.22))
               * m_iris_in)
    ergb = blend_rgb(ergb, srgb_hex("#FFB85C"), m_cresc * 0.88)
    m_cresc_hi = (ellipse_mask(ue, ve, ix, iy - 0.195, 0.20, 0.095, feather=0.25)
                  * (1.0 - ellipse_mask(ue, ve, ix, iy - 0.105, 0.20, 0.10, feather=0.25))
                  * m_iris_in)
    ergb = blend_rgb(ergb, srgb_hex("#FFE29A"), m_cresc_hi * 0.72)

    # Big deep dark expressive pupil
    m_pupil = ellipse_mask(ue, ve, ix, iy + 0.03, 0.215, 0.235, feather=0.14)
    ergb = blend_rgb(ergb, srgb_hex("#120504"), m_pupil)

    # Soft dark upper-eyelid shadow band across top of iris for glassy depth
    m_topsh = smoothstep(0.66, 0.88, ve) * m_iris_in
    ergb = blend_rgb(ergb, srgb_hex("#160605"), m_topsh * 0.72)

    # HUGE crisp glossy upper-left white catchlight + cute lower-right sparkle!
    m_hi1 = ellipse_mask(ue, ve, ix - 0.165, iy + 0.185, 0.135, 0.132, feather=0.08)
    m_hi2 = ellipse_mask(ue, ve, ix + 0.160, iy - 0.175, 0.064, 0.062, feather=0.10)
    m_hi3 = ellipse_mask(ue, ve, ix - 0.245, iy - 0.030, 0.036, 0.036, feather=0.12)
    ergb = blend_rgb(ergb, srgb_hex("#FFFFFF"), np.clip(m_hi1 + m_hi2 + m_hi3 * 0.88, 0.0, 1.0))

    # Smooth curved dark upper lash shadow edge at very top of eye
    lash_y = 0.885 - 0.12 * ((ue - 0.5) * 2.0) ** 2
    m_lash = smoothstep(lash_y - 0.025, lash_y + 0.025, ve)
    ergb = blend_rgb(ergb, srgb_hex("#220D0B"), m_lash * 0.92)

    ergba = np.concatenate([ergb, np.ones((res_e, res_e, 1), dtype=np.float32)], axis=-1)
    imgs["eye_bc"] = save_rgba_png("T_PinkPigGirl_Eye_BaseColor", ergba,
                                   os.path.join(TEX_DIR, "T_PinkPigGirl_Eye_BaseColor.png"))

    # ---- C. SILKY GLOSSY BUBBLEGUM-PINK HAIR TEXTURE + ROUGHNESS (1024x1024) -
    # Analytical UV: U wraps horizontally around head/strands, V goes bottom (0) -> crown (1)
    h_base = srgb_hex("#FF4C98")
    h_dark = srgb_hex("#C91F6B")
    h_bright = srgb_hex("#FF8AC0")
    h_spec = srgb_hex("#FFE2F2")

    strands = (0.52 + 0.24 * np.sin(u * 2.0 * math.pi * 22.0 + 0.25 * np.sin(v * 7.0))
               + 0.14 * np.sin(u * 2.0 * math.pi * 47.0 + 1.1)
               + 0.08 * np.cos(u * 2.0 * math.pi * 89.0))
    strands = np.clip(strands, 0.0, 1.0)
    hrgb = h_dark[None, None, :] * (0.45 * (1.0 - strands[..., None])) + h_base[None, None, :] * (0.55 + 0.45 * strands[..., None])
    # Rich subtle root/tip depth & luminous mid-section
    v_mid = smoothstep(0.05, 0.38, v) * (1.0 - 0.22 * smoothstep(0.86, 1.0, v))
    hrgb = blend_rgb(hrgb, h_bright, v_mid * 0.42)
    # Clean anime glossy angel-ring highlight band around v ≈ 0.62!
    zig = 0.022 * np.sin(u * 2.0 * math.pi * 16.0)
    halo = np.exp(-((v - 0.62 - zig) / 0.068) ** 2) * (0.45 + 0.55 * strands)
    hrgb = blend_rgb(hrgb, h_spec, halo * 0.62)
    # Subtle soft lower bounce-light gleam
    halo2 = np.exp(-((v - 0.28 + zig * 0.5) / 0.07) ** 2) * (0.4 + 0.6 * strands)
    hrgb = blend_rgb(hrgb, h_bright, halo2 * 0.25)

    hrgba = np.concatenate([hrgb, np.ones((res, res, 1), dtype=np.float32)], axis=-1)
    imgs["hair_bc"] = save_rgba_png("T_PinkPigGirl_Hair_BaseColor", hrgba,
                                    os.path.join(TEX_DIR, "T_PinkPigGirl_Hair_BaseColor.png"))

    res_r = 512
    ur = np.linspace(0.0, 1.0, res_r, dtype=np.float32)[None, :]
    vr = np.linspace(1.0, 0.0, res_r, dtype=np.float32)[:, None]
    r_strands = 0.5 + 0.5 * np.sin(ur * 2.0 * math.pi * 28.0)
    r_halo = np.exp(-((vr - 0.62) / 0.09) ** 2)
    rough = np.clip(0.38 - 0.16 * r_halo + 0.06 * (1.0 - r_strands), 0.18, 0.52)
    r_rgba = np.stack([rough, rough, rough, np.ones_like(rough)], axis=-1)
    imgs["hair_rough"] = save_rgba_png("T_PinkPigGirl_Hair_Roughness", r_rgba,
                                       os.path.join(TEX_DIR, "T_PinkPigGirl_Hair_Roughness.png"), is_data=True)

    # ---- D. PINK PINAFORE APRON TEXTURE WITH ROUND PIGGY EMBLEM (1024x1024) --
    # Aspect-calibrated! Skirt circumference (~1.16m) / skirt height (~0.25m) ≈ 4.55.
    # So to draw a 100% ROUND piggy face in 3D world space, ry_uv = rx_uv * 4.25!
    ap_base = srgb_hex("#F872A4")
    ap_shade = srgb_hex("#D14279")
    ap_light = srgb_hex("#FFA8C8")
    ap_white = srgb_hex("#FFF9FB")

    argb = np.ones((res, res, 3), dtype=np.float32) * ap_base[None, None, :]
    weave = 0.5 + 0.25 * np.sin(u * 2.0 * math.pi * 180.0) + 0.25 * np.sin(v * 2.0 * math.pi * 90.0)
    argb = blend_rgb(argb, ap_light, weave * 0.08)
    pleats = 0.5 + 0.5 * np.cos(u * 2.0 * math.pi * 14.0)
    argb = blend_rgb(argb, ap_shade, (1.0 - pleats) * 0.18 * (1.0 - v * 0.45))

    # Crisp white hem lace trim + pink scallop dots along skirt bottom (V < 0.14)
    m_hem = 1.0 - smoothstep(0.08, 0.11, v)
    argb = blend_rgb(argb, ap_white, m_hem)
    scallop_y = 0.115 + 0.022 * np.abs(np.sin(u * 2.0 * math.pi * 26.0))
    m_scal = 1.0 - smoothstep(scallop_y - 0.008, scallop_y + 0.008, v)
    argb = blend_rgb(argb, ap_white, m_scal)
    m_stitch = np.exp(-((v - 0.165) / 0.007) ** 2) * (0.5 + 0.5 * np.sign(np.sin(u * 2.0 * math.pi * 72.0)))
    argb = blend_rgb(argb, ap_white, m_stitch * 0.72)

    # Rounded White-Trimmed Front Apron Panel (centered at U=0.50, V=0.20..0.88)
    # Using rounded-box SDF (aspect calibrated!)
    ap_x = np.abs(u - 0.50) / 0.105
    ap_y = np.abs(v - 0.53) / 0.345
    ap_d = np.maximum(np.maximum(ap_x, ap_y), np.sqrt(np.maximum(0, ap_x - 0.72) ** 2 + np.maximum(0, ap_y - 0.72) ** 2) + 0.72)
    m_panel_out = 1.0 - smoothstep(0.97, 1.02, ap_d)
    m_panel_in = 1.0 - smoothstep(0.87, 0.92, ap_d)
    argb = blend_rgb(argb, srgb_hex("#FFAEC9"), m_panel_in * 0.65)
    argb = blend_rgb(argb, ap_white, np.clip(m_panel_out - m_panel_in, 0.0, 1.0) * 0.95)

    # ASPECT-CALIBRATED SUPER CUTE ROUND PIGGY FACE EMBLEM (U=0.50, V=0.51)
    # rx_u * 4.2 = ry_v -> 100% round circle on the flared bell skirt!
    px, py = 0.50, 0.50
    AS = 4.15
    # Cute piggy ears
    for sx in (-1.0, 1.0):
        ex = px + sx * 0.036
        ey = py + 0.036 * AS
        m_ear = ellipse_mask(u, v, ex, ey, 0.018, 0.020 * AS, feather=0.10)
        argb = blend_rgb(argb, srgb_hex("#FF76A5"), m_ear)
        m_ear_in = ellipse_mask(u, v, ex - sx * 0.002, ey - 0.002 * AS, 0.010, 0.011 * AS, feather=0.15)
        argb = blend_rgb(argb, srgb_hex("#FFD4E4"), m_ear_in)
    # Round piggy head with crisp white embroidered outline
    m_phead_out = ellipse_mask(u, v, px, py, 0.052, 0.048 * AS, feather=0.06)
    m_phead = ellipse_mask(u, v, px, py, 0.047, 0.043 * AS, feather=0.06)
    argb = blend_rgb(argb, ap_white, m_phead_out)
    argb = blend_rgb(argb, srgb_hex("#FFC8DC"), m_phead)
    # Cute oval piggy snout
    m_snout = ellipse_mask(u, v, px, py - 0.008 * AS, 0.023, 0.017 * AS, feather=0.08)
    argb = blend_rgb(argb, srgb_hex("#FF82AE"), m_snout)
    for sx in (-1.0, 1.0):
        # Nostrils
        m_nos = ellipse_mask(u, v, px + sx * 0.0085, py - 0.008 * AS, 0.0042, 0.0062 * AS, feather=0.15)
        argb = blend_rgb(argb, srgb_hex("#591F32"), m_nos)
        # Cute little dark piggy eyes + tiny white sparkle
        m_peye = ellipse_mask(u, v, px + sx * 0.022, py + 0.014 * AS, 0.0065, 0.0072 * AS, feather=0.12)
        argb = blend_rgb(argb, srgb_hex("#2E141C"), m_peye)
        m_phi = ellipse_mask(u, v, px + sx * 0.020, py + 0.016 * AS, 0.0026, 0.0028 * AS, feather=0.20)
        argb = blend_rgb(argb, ap_white, m_phi)
        # Rosy piggy cheek dots
        m_pblush = ellipse_mask(u, v, px + sx * 0.032, py - 0.003 * AS, 0.009, 0.006 * AS, feather=0.35)
        argb = blend_rgb(argb, srgb_hex("#FF5C8D"), m_pblush * 0.65)

    argba = np.concatenate([argb, np.ones((res, res, 1), dtype=np.float32)], axis=-1)
    imgs["apron_bc"] = save_rgba_png("T_PinkPigGirl_Apron_BaseColor", argba,
                                     os.path.join(TEX_DIR, "T_PinkPigGirl_Apron_BaseColor.png"))

    # ---- E. COZY WHITE PIGGY BONNET FABRIC TEXTURE (512x512) -----------------
    res_h = 512
    uh = np.linspace(0.0, 1.0, res_h, dtype=np.float32)[None, :]
    vh = np.linspace(1.0, 0.0, res_h, dtype=np.float32)[:, None]
    bon_base = srgb_hex("#FFFAF8")
    bon_sh = srgb_hex("#F2DFE5")
    brgb = np.ones((res_h, res_h, 3), dtype=np.float32) * bon_base[None, None, :]
    plush = 0.5 + 0.25 * np.sin(uh * 2.0 * math.pi * 32.0) * np.sin(vh * 2.0 * math.pi * 32.0)
    brgb = blend_rgb(brgb, bon_sh, (1.0 - plush) * 0.10)
    brgb = blend_rgb(brgb, bon_sh, (1.0 - smoothstep(0.0, 0.28, vh)) * 0.22)
    brgba = np.concatenate([brgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["bonnet_bc"] = save_rgba_png("T_PinkPigGirl_PiggyHat_BaseColor", brgba,
                                      os.path.join(TEX_DIR, "T_PinkPigGirl_PiggyHat_BaseColor.png"))

    # ---- F. CHESTNUT LEATHER TEXTURE + ROUGHNESS (512x512) -------------------
    l_base = srgb_hex("#874824")
    l_dark = srgb_hex("#542811")
    l_hi = srgb_hex("#B36E42")
    grain = (0.5 + 0.25 * np.sin(uh * 2.0 * math.pi * 40.0 + np.sin(vh * 25.0))
             + 0.25 * np.cos(vh * 2.0 * math.pi * 55.0 + np.cos(uh * 35.0)))
    lrgb = l_dark[None, None, :] * (0.25 * (1.0 - grain[..., None])) + l_base[None, None, :] * (0.75 + 0.25 * grain[..., None])
    lrgb = blend_rgb(lrgb, l_hi, smoothstep(0.35, 0.85, vh) * 0.35)
    stitch_v = (np.exp(-((vh - 0.12) / 0.012) ** 2) + np.exp(-((vh - 0.88) / 0.012) ** 2))
    stitch_dash = smoothstep(0.2, 0.5, np.sin(uh * 2.0 * math.pi * 36.0))
    lrgb = blend_rgb(lrgb, srgb_hex("#E0B27E"), np.clip(stitch_v * stitch_dash, 0.0, 1.0) * 0.65)
    lrgba = np.concatenate([lrgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["leather_bc"] = save_rgba_png("T_PinkPigGirl_Leather_BaseColor", lrgba,
                                       os.path.join(TEX_DIR, "T_PinkPigGirl_Leather_BaseColor.png"))

    lrough = np.clip(0.48 + 0.12 * (1.0 - grain) - 0.08 * smoothstep(0.4, 0.9, vh), 0.30, 0.66)
    lrough_rgba = np.stack([lrough, lrough, lrough, np.ones_like(lrough)], axis=-1)
    imgs["leather_rough"] = save_rgba_png("T_PinkPigGirl_Leather_Roughness", lrough_rgba,
                                          os.path.join(TEX_DIR, "T_PinkPigGirl_Leather_Roughness.png"), is_data=True)

    # ---- G. CRISP WHITE COTTON BLOUSE TEXTURE (512x512) ----------------------
    w_base = srgb_hex("#FFFBFA")
    w_fold = srgb_hex("#EFE2E7")
    cweave = 0.5 + 0.25 * np.sin(uh * 2.0 * math.pi * 90.0) + 0.25 * np.sin(vh * 2.0 * math.pi * 90.0)
    wrgb = blend_rgb(np.ones((res_h, res_h, 3), dtype=np.float32) * w_base[None, None, :],
                     w_fold, (1.0 - cweave) * 0.12 + (1.0 - vh) * 0.14)
    wrgba = np.concatenate([wrgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["blouse_bc"] = save_rgba_png("T_PinkPigGirl_Blouse_BaseColor", wrgba,
                                      os.path.join(TEX_DIR, "T_PinkPigGirl_Blouse_BaseColor.png"))

    # ---- H. SOFT PEACHY SKIN LIMBS TEXTURE (512x512) -------------------------
    srgb = np.ones((res_h, res_h, 3), dtype=np.float32) * skin_base[None, None, :]
    srgb = blend_rgb(srgb, srgb_hex("#FFB2C0"), (1.0 - smoothstep(0.0, 0.25, vh)) * 0.24)
    srgb = blend_rgb(srgb, skin_hi, smoothstep(0.55, 0.95, vh) * 0.18)
    srgba = np.concatenate([srgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["skin_bc"] = save_rgba_png("T_PinkPigGirl_Skin_BaseColor", srgba,
                                    os.path.join(TEX_DIR, "T_PinkPigGirl_Skin_BaseColor.png"))

    return imgs


# ==============================================================================
# 2. SOFT STYLIZED PBR MATERIALS (Velvety skin, silky pink hair, clean glTF!)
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
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if "Subsurface Weight" in bsdf.inputs and sss > 0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.008
    return mat


def create_materials(imgs):
    m = {}
    # Soft velvety chibi skin: roughness 0.70, low specular, subtle warm SSS (zero plastic glare!)
    m["M_Face"] = make_pbr_mat("M_Face", bc_img=imgs["face_bc"], rough=0.70, specular=0.22, sss=0.10)
    m["M_Skin"] = make_pbr_mat("M_Skin", bc_img=imgs["skin_bc"], rough=0.70, specular=0.22, sss=0.10)
    # Glossy expressive anime eyes
    m["M_Eye"] = make_pbr_mat("M_Eye", bc_img=imgs["eye_bc"], rough=0.06, specular=0.85, coat=0.80)
    m["M_Lash"] = make_pbr_mat("M_Lash", base_color=srgb_hex("#2B1311"), rough=0.58, specular=0.20)
    m["M_Brow"] = make_pbr_mat("M_Brow", base_color=srgb_hex("#B33E68"), rough=0.65, specular=0.15)
    m["M_MouthIn"] = make_pbr_mat("M_MouthIn", base_color=srgb_hex("#8E1E34"), rough=0.65, specular=0.15)
    m["M_Tongue"] = make_pbr_mat("M_Tongue", base_color=srgb_hex("#FF7D9A"), rough=0.48, specular=0.28)
    m["M_Teeth"] = make_pbr_mat("M_Teeth", base_color=srgb_hex("#FFF9F7"), rough=0.32, specular=0.35)
    # Glossy bubblegum-pink hair
    m["M_Hair"] = make_pbr_mat("M_Hair", bc_img=imgs["hair_bc"], rough_img=imgs["hair_rough"],
                               specular=0.58, coat=0.22)
    # Cozy plush bonnet, ruffles, fabrics & leather
    m["M_PiggyBonnet"] = make_pbr_mat("M_PiggyBonnet", bc_img=imgs["bonnet_bc"], rough=0.74, specular=0.28, sheen=0.38)
    m["M_PiggyPink"] = make_pbr_mat("M_PiggyPink", base_color=srgb_hex("#FF99BB"), rough=0.58, specular=0.32, sheen=0.20)
    m["M_PiggyDark"] = make_pbr_mat("M_PiggyDark", base_color=srgb_hex("#261016"), rough=0.14, specular=0.85, coat=0.6)
    m["M_RufflePink"] = make_pbr_mat("M_RufflePink", base_color=srgb_hex("#F5588A"), rough=0.66, specular=0.28, sheen=0.32)
    m["M_BlouseWhite"] = make_pbr_mat("M_BlouseWhite", bc_img=imgs["blouse_bc"], rough=0.72, specular=0.25, sheen=0.28)
    m["M_RedBow"] = make_pbr_mat("M_RedBow", base_color=srgb_hex("#E6264B"), rough=0.40, specular=0.48, sheen=0.30)
    m["M_ApronPink"] = make_pbr_mat("M_ApronPink", bc_img=imgs["apron_bc"], rough=0.68, specular=0.28, sheen=0.32)
    m["M_StrapPink"] = make_pbr_mat("M_StrapPink", base_color=srgb_hex("#FF82AE"), rough=0.66, specular=0.28, sheen=0.25)
    m["M_Leather"] = make_pbr_mat("M_Leather", bc_img=imgs["leather_bc"], rough_img=imgs["leather_rough"],
                                  specular=0.42)
    m["M_BootSole"] = make_pbr_mat("M_BootSole", base_color=srgb_hex("#3B1C0E"), rough=0.76, specular=0.22)
    m["M_GoldBrass"] = make_pbr_mat("M_GoldBrass", base_color=srgb_hex("#F2C24E"), rough=0.24, metallic=0.88)
    return m


# ==============================================================================
# 3. CLEAN MANIFOLD BMESH GEOMETRY HELPERS (Zero n-gons, zero degenerates!)
# ==============================================================================
def add_quad_sphere(bm, center, radii, subdiv=2, mat_idx=0, rot_mat=None, deform_fn=None):
    """Add a 100% quad manifold sphere (subdivided cube projected to ellipsoid)."""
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


def add_loft_tube(bm, rings, cap_start=True, cap_end=True, mat_idx=0):
    """Add a closed or open lofted quad tube from a list of rings."""
    n_rings = len(rings)
    n_seg = len(rings[0])
    grid = [[bm.verts.new(p) for p in r] for r in rings]

    new_faces = []
    for i in range(n_rings - 1):
        r0 = grid[i]
        r1 = grid[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            f.smooth = True
            new_faces.append(f)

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
    """Sweep an elliptical tube along a 3D spine polyline (for hair locks, straps, lashes, brows)."""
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
            n = (ref - t * ref.dot(t))
            if n.length < 1e-5:
                ref = Vector((1, 0, 0))
                n = (ref - t * ref.dot(t))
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
        rx = radii_x[i]
        ry = radii_y[i]
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            pt = p + b * (math.cos(ang) * rx) + n * (math.sin(ang) * ry)
            ring.append(pt)
        rings.append(ring)
    return add_loft_tube(bm, rings, cap_start=cap_both, cap_end=cap_both, mat_idx=mat_idx)


def add_conformal_face_patch(bm, x_cen, z_cen, rx, rz, front_off=0.0050, back_off=-0.014,
                             nu=12, nv=12, mat_idx=0, shape_fn=None, rim_keep=0.55):
    """Build a 100% watertight, smooth, surface-conformal lens/patch hugging Head_Face!
    Front face sits smoothly `front_off` outside the face surface (zero bulge in side view!),
    while back face sits `back_off` safely inside the head (zero z-fighting, zero floating!).
    """
    n_rad = max(4, nu // 2)
    n_ang = max(16, nv * 2)

    def eval_disc(r_frac, ang):
        lx = math.cos(ang) * r_frac * rx
        lz = math.sin(ang) * r_frac * rz
        if shape_fn is not None:
            lx, lz = shape_fn(lx, lz, r_frac, ang)
        return x_cen + lx, z_cen + lz

    p_cf, n_cf = head_front_surface_point(x_cen, z_cen, normal_offset=front_off)
    p_cb, _ = head_front_surface_point(x_cen, z_cen, normal_offset=back_off)
    vf_cen = bm.verts.new(p_cf)
    vb_cen = bm.verts.new(p_cb)

    f_rings = []
    b_rings = []
    for ri in range(1, n_rad + 1):
        rf = ri / n_rad
        dome = math.sqrt(max(0.0, 1.0 - (rf ** 2.4) * 0.85))
        off_f = front_off * (rim_keep + (1.0 - rim_keep) * dome)
        off_b = back_off * (0.65 + 0.35 * (1.0 - rf * 0.4))
        fring = []
        bring = []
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
    # Center fan (front & back)
    for ai in range(n_ang):
        an = (ai + 1) % n_ang
        ff = bm.faces.new((vf_cen, f_rings[0][ai], f_rings[0][an]))
        fb = bm.faces.new((vb_cen, b_rings[0][an], b_rings[0][ai]))
        for f in (ff, fb):
            f.material_index = mat_idx
            f.smooth = True
            new_faces.append(f)

    # Concentric quad bands (front & back)
    for ri in range(n_rad - 1):
        for ai in range(n_ang):
            an = (ai + 1) % n_ang
            ff = bm.faces.new((f_rings[ri][ai], f_rings[ri + 1][ai], f_rings[ri + 1][an], f_rings[ri][an]))
            fb = bm.faces.new((b_rings[ri][an], b_rings[ri + 1][an], b_rings[ri + 1][ai], b_rings[ri][ai]))
            for f in (ff, fb):
                f.material_index = mat_idx
                f.smooth = True
                new_faces.append(f)

    # Watertight side rim connecting outer front ring to outer back ring
    for ai in range(n_ang):
        an = (ai + 1) % n_ang
        fs = bm.faces.new((f_rings[-1][ai], b_rings[-1][ai], b_rings[-1][an], f_rings[-1][an]))
        fs.material_index = mat_idx
        fs.smooth = True
        new_faces.append(fs)

    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    return new_faces


def add_ribbon_bow(bm, center, rot_mat, scale=1.0, mat_idx=0, with_tails=True):
    """Build a cute plump sculpted chibi ribbon bow."""
    c = Vector(center)
    add_quad_sphere(bm, c, (0.015 * scale, 0.012 * scale, 0.014 * scale), subdiv=2,
                    mat_idx=mat_idx, rot_mat=rot_mat)
    for sx in (-1.0, 1.0):
        def loop_deform(p, sx=sx):
            t = (p.x * sx) / (0.036 * scale + 1e-6)
            flare = 0.45 + 0.65 * max(0.0, (t + 1.0) * 0.5)
            return Vector((p.x, p.y * (0.75 + 0.25 * flare), p.z * flare))
        offset = rot_mat @ Vector((sx * 0.033 * scale, -0.002 * scale, 0.003 * scale))
        loop_rot = rot_mat @ Euler((0.0, sx * -0.16, sx * 0.14), "XYZ").to_matrix()
        add_quad_sphere(bm, c + offset, (0.036 * scale, 0.013 * scale, 0.025 * scale),
                        subdiv=2, mat_idx=mat_idx, rot_mat=loop_rot, deform_fn=loop_deform)
        if with_tails:
            pts = [
                c + rot_mat @ Vector((sx * 0.008 * scale, -0.002 * scale, -0.006 * scale)),
                c + rot_mat @ Vector((sx * 0.022 * scale, -0.008 * scale, -0.034 * scale)),
                c + rot_mat @ Vector((sx * 0.034 * scale, -0.012 * scale, -0.060 * scale)),
            ]
            rxs = [0.009 * scale, 0.014 * scale, 0.011 * scale]
            rys = [0.004 * scale, 0.004 * scale, 0.003 * scale]
            add_tapered_strand(bm, pts, rxs, rys, n_seg=8, mat_idx=mat_idx)


def finalize_mesh_obj(name, bm, materials, uv_mode="smart", uv_fn=None, collection=None):
    """Clean bmesh, enforce manifold outward normals, assign UVs, and create Blender object."""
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


def _sanitize_uvs(mesh):
    """Ensure every face has non-zero UV area and UVs stay inside [0.002, 0.998]."""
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


# ==============================================================================
# 4. CONTINUOUS 5-FINGER HAND & CHUBBY CHIBI FOREARM (NON-NEGOTIABLE 5 FINGERS!)
# ==============================================================================
def build_single_arm_and_5finger_hand(bm_target, side_sign, mat_idx=0):
    """
    Build ONE continuous, watertight, all-quad chubby chibi forearm + smooth wrist +
    palm + 5 SEPARATED COUNTABLE FINGERS (Thumb, Index, Middle, Ring, Pinky).
    """
    bm = bmesh.new()

    # 7-column palm grid: 4 finger sockets (cols 0,2,4,6) + 3 generous webbing gap cols (1,3,5)
    v_coords = [-0.030, -0.0185, -0.0125, -0.0005, 0.0055, 0.0170, 0.0220, 0.0315]
    u_coords = [0.000, 0.015, 0.032, 0.047]
    u_knuckle_off = [-0.001, 0.001, 0.003, 0.004, 0.002, 0.000, -0.003, -0.006]

    top = []
    bot = []
    for r, u_val in enumerate(u_coords):
        t_row = []
        b_row = []
        width_scale = 0.80 if r == 0 else (0.95 if r == 1 else (1.03 if r == 2 else 1.00))
        half_thick = 0.0165 if r == 0 else (0.0155 if r == 1 else (0.0140 if r == 2 else 0.0118))
        for c, v_val in enumerate(v_coords):
            uu = u_val + (u_knuckle_off[c] if r == 3 else (0.5 * u_knuckle_off[c] if r == 2 else 0.0))
            vv = v_val * width_scale
            arch = 1.0 - 0.16 * (v_val / 0.0315) ** 2
            wt = half_thick * arch
            wb = -half_thick * arch
            t_row.append(bm.verts.new(Vector((uu, vv, wt))))
            b_row.append(bm.verts.new(Vector((uu, vv, wb))))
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

    def extrude_finger(name, loop4, direction, total_len, base_r, tip_r, curl_rad=0.14):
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
        curls = [0.04 * curl_rad, 0.16 * curl_rad, 0.42 * curl_rad, 0.65 * curl_rad, 0.75 * curl_rad]
        scales = [0.98, 0.91, 0.84, 0.70, 0.40]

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

    # Cute slightly chubby chibi fingers with crystal-clear fan separation!
    finger_specs = [
        ("Index",  0, -17.0, 0.039, 0.0080, 0.0064),
        ("Middle", 2,  -2.5, 0.044, 0.0083, 0.0066),
        ("Ring",   4, +11.0, 0.039, 0.0079, 0.0063),
        ("Pinky",  6, +24.0, 0.033, 0.0072, 0.0058),
    ]
    for fname, col, splay_deg, flen, br, tr in finger_specs:
        ang = math.radians(splay_deg)
        fdir = Vector((math.cos(ang), math.sin(ang), -0.05)).normalized()
        loop = [top[3][col], top[3][col + 1], bot[3][col + 1], bot[3][col]]
        extrude_finger(fname, loop, fdir, flen, br, tr, curl_rad=0.14)

    thumb_loop = [top[1][0], top[2][0], bot[2][0], bot[1][0]]
    thumb_dir = Vector((0.56, -0.80, -0.20)).normalized()
    extrude_finger("Thumb", thumb_loop, thumb_dir, 0.036, 0.0090, 0.0070, curl_rad=0.12)

    # Seamless Forearm lofted smoothly from wrist_ring (zero wrist pinch!)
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
    sleeve_inside_L = Vector((0.180, -0.002, 0.592))
    upper_loc = world_to_hand_L @ sleeve_inside_L

    # Smoothly matched wrist transition + plump cute chibi forearm
    wrist_cen = sum((v.co for v in wrist_ring), Vector()) / n_w
    arm_stations = [
        (0.10, 0.025, 0.019),
        (0.26, 0.026, 0.023),
        (0.48, 0.029, 0.027),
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
            if k < 8:
                ang = math.pi - (k + 0.5) / 8.0 * math.pi
            else:
                ang = -((k - 8 + 0.5) / 8.0) * math.pi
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

    # Apply 1 level of Catmull-Clark Subsurf for soft plump organic 5-finger hands!
    tmp_mesh = bpy.data.meshes.new("_tmp_hand")
    bm.to_mesh(tmp_mesh)
    bm.free()
    tmp_ob = bpy.data.objects.new("_tmp_hand", tmp_mesh)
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
        mirror_m = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
        bmesh.ops.transform(bm_sub, matrix=mirror_m, verts=bm_sub.verts[:])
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


# ==============================================================================
# 5. CHARACTER PART BUILDERS (v2 REF-ROW-2 POLISH)
# ==============================================================================
def build_head_and_face(mats, col):
    """Build chubby adorable chibi head + surface-conformal huge glossy eyes,
    delicate upper lashes, soft rose-brown eyebrows, and joyful open D-shaped smile!
    """
    mat_list = [mats["M_Face"], mats["M_Eye"], mats["M_Lash"], mats["M_Brow"],
                mats["M_MouthIn"], mats["M_Tongue"], mats["M_Teeth"]]

    # ---- Head Skin Mesh (single clean manifold chibi head island!) ----
    bm = bmesh.new()
    add_quad_sphere(bm, HEAD_CENTER, HEAD_RADII, subdiv=4, mat_idx=0, deform_fn=chibi_head_deform)

    def face_uv_fn(mesh, uv_layer):
        for poly in mesh.polygons:
            center_y = sum(mesh.vertices[vi].co.y for vi in poly.vertices) / len(poly.vertices)
            is_front = center_y < HEAD_CENTER.y + 0.015
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                if is_front:
                    uu = 0.50 + (v.x / 0.255) * 0.42
                    vv = 0.50 + (v.z / 0.225) * 0.42
                else:
                    uu = 0.08 + (v.x / 0.26 + 0.5) * 0.16
                    vv = 0.85 + (v.z / 0.25 + 0.5) * 0.12
                uv_layer.data[li].uv = (min(0.99, max(0.01, uu)), min(0.99, max(0.01, vv)))

    head_ob = finalize_mesh_obj("Head_Face", bm, mat_list, uv_mode="custom", uv_fn=face_uv_fn, collection=col)

    # ---- Surface-Conformal Huge Eyes, Delicate Lashes, Brows & D-Smile Mouth ----
    bm_f = bmesh.new()
    eye_ex = 0.084
    eye_ez = -0.024   # Local Z relative to HEAD_CENTER (low cute chibi placement!)
    eye_rx = 0.056
    eye_rz = 0.060

    for sx in (-1.0, 1.0):
        cx = sx * eye_ex
        cz = eye_ez
        # Surface-conformal glossy anime eye lens!
        # Protrudes cleanly 5.2mm proud of face curve (zero z-fight & spotless Side view!), back tucked -16mm!
        add_conformal_face_patch(bm_f, cx, cz, eye_rx, eye_rz,
                                 front_off=0.0052, back_off=-0.016, nu=12, nv=12, mat_idx=1, rim_keep=0.52)

        # Delicate smooth dark curved upper lash line hugging top edge of each eye!
        lash_pts = []
        lash_rxs = []
        lash_rys = []
        n_l = 9
        for i in range(n_l):
            t = i / (n_l - 1)  # 0 inner corner -> 1 outer corner
            ang = math.radians(160.0 - t * 144.0)
            lx = cx - sx * math.cos(ang) * (eye_rx * 1.08)
            lz = cz + math.sin(ang) * (eye_rz * 1.06)
            if t > 0.82:
                extra = (t - 0.82) / 0.18
                lx += sx * 0.006 * extra
                lz += 0.005 * extra
            p_l, _ = head_front_surface_point(lx, lz, normal_offset=0.0062)
            lash_pts.append(p_l)
            thick = 0.0032 + 0.0038 * math.sin(t * math.pi)
            lash_rxs.append(thick)
            lash_rys.append(thick * 0.80)
        add_tapered_strand(bm_f, lash_pts, lash_rxs, lash_rys, n_seg=8, mat_idx=2)

        # Soft delicate arched rose-brown eyebrows clearly visible just below the bangs!
        brow_pts = []
        for t in (0.0, 0.25, 0.50, 0.75, 1.0):
            bx = cx + sx * (-0.034 + t * 0.068)
            bz = cz + 0.072 + 0.008 * math.sin(t * math.pi) - 0.003 * t
            p_b, _ = head_front_surface_point(bx, bz, normal_offset=0.0046)
            brow_pts.append(p_b)
        add_tapered_strand(bm_f, brow_pts,
                           [0.0030, 0.0044, 0.0048, 0.0040, 0.0026],
                           [0.0028, 0.0038, 0.0040, 0.0035, 0.0024], n_seg=8, mat_idx=3)

    # Happy Wide Open D-Shaped Smiling Mouth (conformal to lower cheek surface -> ZERO side bump & ZERO zfight!)
    mz = -0.104

    def d_mouth_shape(lx, lz, rf, ang):
        if lz > 0.0:
            lz = lz * 0.26 + 0.004 * (lx / 0.044) ** 2
        return lx, lz

    # Dark warm-crimson mouth interior (front +3.2mm, back -16mm)
    add_conformal_face_patch(bm_f, 0.0, mz, 0.042, 0.032,
                             front_off=0.0032, back_off=-0.016, nu=10, nv=10,
                             mat_idx=4, shape_fn=d_mouth_shape, rim_keep=0.65)

    # Cute soft coral-pink tongue inside lower half of open smile (cleanly +3.0mm proud of mouth interior!)
    def tongue_shape(lx, lz, rf, ang):
        if lz > 0.0:
            lz = lz * 0.52
        return lx, lz

    add_conformal_face_patch(bm_f, 0.0, mz - 0.012, 0.025, 0.013,
                             front_off=0.0064, back_off=-0.006, nu=8, nv=8,
                             mat_idx=5, shape_fn=tongue_shape, rim_keep=0.78)

    # Subtle crisp white upper teeth highlight bar strictly inside upper lip (2.3mm clearance from top rim!)
    add_conformal_face_patch(bm_f, 0.0, mz + 0.0038, 0.022, 0.0022,
                             front_off=0.0064, back_off=-0.006, nu=8, nv=6, mat_idx=6, rim_keep=0.80)

    def facial_uv_fn(mesh, uv_layer):
        eye_slot = next((i for i, m in enumerate(mesh.materials) if m and m.name == "M_Eye"), -1)
        for poly in mesh.polygons:
            if poly.material_index == eye_slot:
                c = sum((mesh.vertices[vi].co for vi in poly.vertices), Vector()) / len(poly.vertices)
                sx = -1.0 if c.x < 0 else +1.0
                cx = sx * eye_ex
                cz = eye_ez
                # Mirror U horizontally on Right vs Left eye? NO! Keep highlight upper-left on BOTH eyes
                # (standard anime lighting direction!) matching Ref Row 2!
                for li in poly.loop_indices:
                    v = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                    uu = 0.50 + ((v.x - cx) / (eye_rx * 1.04)) * 0.48
                    vv = 0.50 + ((v.z - cz) / (eye_rz * 1.04)) * 0.48
                    uv_layer.data[li].uv = (min(0.98, max(0.02, uu)), min(0.98, max(0.02, vv)))
            else:
                for li in poly.loop_indices:
                    v = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                    uv_layer.data[li].uv = (min(0.95, max(0.05, 0.5 + v.x * 2.0)),
                                            min(0.95, max(0.05, 0.5 + v.z * 2.0)))

    face_feat_ob = finalize_mesh_obj("Eyes_And_Features", bm_f, mat_list, uv_mode="custom",
                                     uv_fn=facial_uv_fn, collection=col)
    return head_ob, face_feat_ob


def build_hair_and_braids(mats, col):
    """Build smooth glossy bubblegum-pink hair dome (ZERO lumps!), soft rounded overlapping
    curtain chibi bangs (ZERO spiky v1 bangs!), cheek-framing locks, and TWO PLUMP BOUNCY
    BRAIDED PIGTAILS with cute pink-red ribbon bows & curled puff tips!
    """
    mat_list = [mats["M_Hair"], mats["M_RedBow"], mats["M_RufflePink"]]

    # ---- A. Smooth Cohesive Glossy Hair Dome + Soft Rounded Bangs ----
    bm = bmesh.new()

    def hair_dome_deform(p):
        # Smooth, cohesive plump rounded pink hair dome wrapping crown, sides & back!
        ang = math.atan2(p.x, -p.y)  # 0 at front (-Y), ±pi at back (+Y)
        z_n = p.z / 0.220
        back_w = max(0.0, -math.cos(ang))
        front_w = max(0.0, math.cos(ang))

        # Plump smooth lower-back hair volume (smooth rounded nape curve — ZERO sharp point in Side view!)
        back_plump = 1.0 + 0.085 * (back_w ** 1.4) * math.exp(-((z_n + 0.14) / 0.56) ** 2)
        nape_tuck = 1.0 - 0.07 * (back_w ** 1.5) * max(0.0, (-z_n - 0.62) / 0.38) ** 2.0
        # Keep lower sides generously clear of Head_Face jawline (zero z-fight!)
        side_clear = 1.0 + 0.04 * (1.0 - back_w) * max(0.0, (-z_n - 0.20) / 0.80)
        x = p.x * (1.00 + 0.04 * back_w) * nape_tuck * side_clear
        y = p.y * back_plump * nape_tuck
        z = p.z

        # Smooth deep front face opening tucked safely inside upper-center skull:
        # Never peeks under chin AND clamped at y <= +0.015 so never pokes out back nape!
        front_mask = front_w ** 1.65
        if z_n < 0.44 and front_mask > 0.08:
            t_in = min(1.0, (0.44 - z_n) / 0.30)
            t_s = t_in * t_in * (3.0 - 2.0 * t_in)
            push_in = front_mask * t_s * 0.235
            x = x * (1.0 - min(0.55, push_in * 1.4))
            y = min(0.015, y + push_in)
            # Lift bottom-front pole cleanly into skull cavity so zero pink shows under chin!
            if z_n < -0.35:
                t_chin = min(1.0, (-z_n - 0.35) / 0.55)
                z = z + front_mask * (t_chin ** 1.4) * 0.085

        flute = 1.0 + 0.010 * math.cos(ang * 12.0) * (1.0 - front_mask * 0.9)
        return Vector((x * flute, y * flute, z))

    add_quad_sphere(bm, HEAD_CENTER + Vector((0.0, 0.026, 0.016)),
                    (0.244, 0.236, 0.220), subdiv=5, mat_idx=0, deform_fn=hair_dome_deform)

    # ---- Soft, Sleek, Smooth Rounded Chibi Curtain Bangs (Ref Row 2!) ----
    # Roots tucked CLEANLY INSIDE the white piggy bonnet dome (zero corners poking through hat!),
    # smoothly hugging the forehead curve above the eyebrows, softly tapered into adorable rounded bangs!
    def add_forehead_bang(x_pts, z_pts, w_pts, t_pts, off_pts):
        spine = []
        for xx, zz, off in zip(x_pts, z_pts, off_pts):
            p_s, _ = head_front_surface_point(xx, zz, normal_offset=off)
            spine.append(p_s)
        add_tapered_strand(bm, spine, w_pts, t_pts, n_seg=12, mat_idx=0, ref_normal=(0.0, -1.0, 0.15))

    # 1. Plump Soft Center Bang Lock (emerges smoothly from under white hat rim, soft rounded tip between brows!)
    add_forehead_bang(
        [0.000,  0.000,  0.002,  0.004,  0.002],
        [0.165,  0.132,  0.098,  0.068,  0.044],
        [0.032,  0.056,  0.058,  0.044,  0.016],
        [0.014,  0.020,  0.020,  0.016,  0.008],
        [0.002,  0.016,  0.022,  0.020,  0.012],
    )

    # 2. Inner-Left & Inner-Right Soft Sweeping Curtain Bangs (hugging forehead smoothly, framing eyebrows!)
    for sx in (-1.0, 1.0):
        add_forehead_bang(
            [sx * 0.040, sx * 0.062, sx * 0.082, sx * 0.094, sx * 0.086],
            [0.162,      0.130,      0.098,      0.072,      0.052],
            [0.030,      0.054,      0.054,      0.042,  0.018],
            [0.014,      0.019,      0.019,      0.015,  0.008],
            [0.002,      0.015,      0.021,      0.018,  0.011],
        )

    # 3. Outer-Left & Outer-Right Smooth Temple Curtain Locks curving softly around outer eyes!
    for sx in (-1.0, 1.0):
        add_forehead_bang(
            [sx * 0.085, sx * 0.132, sx * 0.168, sx * 0.184, sx * 0.178],
            [0.150,      0.115,      0.068,      0.012,     -0.035],
            [0.028,      0.050,      0.048,      0.038,  0.016],
            [0.014,      0.020,      0.020,      0.016,  0.009],
            [0.000,      0.016,      0.022,      0.020,  0.012],
        )

    # 4. Lush Soft Cheek-Framing Side Locks curving sweetly inward around chubby cheeks (cleanly clear of ears!)
    for sx in (-1.0, 1.0):
        pts_side = [
            Vector((sx * 0.194, -0.022, 0.992)),
            Vector((sx * 0.234, -0.054, 0.916)),
            Vector((sx * 0.232, -0.068, 0.842)),
            Vector((sx * 0.206, -0.074, 0.784)),
            Vector((sx * 0.180, -0.064, 0.750)),
        ]
        add_tapered_strand(bm, pts_side,
                           [0.042, 0.044, 0.038, 0.028, 0.014],
                           [0.024, 0.024, 0.022, 0.016, 0.009], n_seg=12, mat_idx=0, ref_normal=(0.0, -1.0, 0.15))

    # Analytical Spherical/Cylindrical Hair UV so strands & glossy angel-ring highlight wrap SEAMLESSLY!
    def hair_uv_fn(mesh, uv_layer):
        h_cen = HEAD_CENTER + Vector((0.0, 0.018, 0.012))
        for poly in mesh.polygons:
            angs = []
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co - h_cen
                a = math.atan2(v.x, v.y)  # -pi..pi
                if a < 0:
                    a += 2.0 * math.pi
                angs.append(a)
            span = max(angs) - min(angs)
            for idx_l, li in enumerate(poly.loop_indices):
                v = mesh.vertices[mesh.loops[li].vertex_index].co - h_cen
                a = angs[idx_l]
                if span > math.pi and a < math.pi:
                    a += 2.0 * math.pi
                uu = min(0.99, max(0.01, a / (2.0 * math.pi)))
                # Map Z from bottom chin/cheek (~ -0.22) -> crown (~ +0.23) to V in [0.08..0.96]
                vv = min(0.96, max(0.08, (v.z + 0.22) / 0.45 * 0.88 + 0.08))
                uv_layer.data[li].uv = (uu, vv)

    hair_main_ob = finalize_mesh_obj("Hair_Main", bm, mat_list, uv_mode="custom",
                                     uv_fn=hair_uv_fn, collection=col)

    # ---- B. Two Plump Bouncy Woven Braided Pigtails (Ref Row 2 Length & Curve!) ----
    # Curving cute & bouncy alongside the puff sleeves down to waist/hip level, kicking outward
    # slightly at the bottom with red/pink ribbon bows & curled pink hair puffs — completely clear of hands!
    bm_b = bmesh.new()
    braid_spines = {}
    for sx, sname in ((+1.0, "L"), (-1.0, "R")):
        spine = [
            Vector((sx * 0.182, 0.056, 0.818)),  # Gather behind ear/cheek
            Vector((sx * 0.228, 0.068, 0.752)),
            Vector((sx * 0.256, 0.072, 0.684)),
            Vector((sx * 0.274, 0.070, 0.618)),
            Vector((sx * 0.292, 0.062, 0.562)),  # Bouncy slight outward kick near ribbon tie!
        ]
        braid_spines[sname] = spine

        # 12 tightly interlocking plump herringbone plait pillows (smooth thick woven braid!)
        n_links = 12
        for k in range(n_links):
            t = k / (n_links - 1)
            seg_f = t * (len(spine) - 1)
            si = min(len(spine) - 2, int(seg_f))
            sf = seg_f - si
            p = spine[si].lerp(spine[si + 1], sf)
            alt = 1.0 if (k % 2 == 0) else -1.0
            sc = 1.04 - 0.20 * t
            lat_off = Vector((sx * alt * 0.015 * sc, alt * 0.006 * sc, 0.0))
            link_rot = Euler((alt * 0.16, sx * alt * 0.54, 0.0), "XYZ").to_matrix()
            add_quad_sphere(bm_b, p + lat_off,
                            (0.039 * sc, 0.034 * sc, 0.045 * sc),
                            subdiv=2, mat_idx=0, rot_mat=link_rot)

        # Cute pink-red ribbon bow tying the braid near the bottom!
        tie_pos = spine[-1] + Vector((sx * 0.008, -0.018, -0.006))
        bow_rot = Euler((0.12, sx * -0.18, sx * -0.40), "XYZ").to_matrix()
        add_ribbon_bow(bm_b, tie_pos, bow_rot, scale=0.80, mat_idx=1, with_tails=True)
        add_quad_sphere(bm_b, spine[-1], (0.030, 0.028, 0.015), subdiv=2, mat_idx=1)

        # Adorable plump bouncy curled hair-tuft puff kicking outward below the bow!
        tip_pts = [
            spine[-1] + Vector((0.0, 0.0, -0.004)),
            spine[-1] + Vector((sx * 0.024, -0.006, -0.034)),
            spine[-1] + Vector((sx * 0.056, -0.012, -0.048)),
            spine[-1] + Vector((sx * 0.070, -0.008, -0.026)),
        ]
        add_tapered_strand(bm_b, tip_pts, [0.026, 0.036, 0.028, 0.012],
                           [0.024, 0.032, 0.024, 0.010], n_seg=10, mat_idx=0)

    def braid_uv_fn(mesh, uv_layer):
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                uu = min(0.95, max(0.05, 0.5 + math.atan2(v.x, v.y) / (2.0 * math.pi)))
                vv = min(0.92, max(0.12, (v.z - 0.48) / 0.38 * 0.78 + 0.14))
                uv_layer.data[li].uv = (uu, vv)

    hair_braids_ob = finalize_mesh_obj("Hair_Braids", bm_b, mat_list, uv_mode="custom",
                                       uv_fn=braid_uv_fn, collection=col)
    return hair_main_ob, hair_braids_ob, braid_spines


def build_piggy_bonnet(mats, col):
    """Build the plump, cozy white Piggy Bonnet/Beret Cap matching Ref Row 2 Front, Side,
    3/4 Back, AND Top Piggy Hat views! Soft pillowy scalloped pink & white ruffles (no zig-zags!),
    sculpted cute pink piggy snout, nostrils, dark glossy eyes, rosy blush, floppy piggy ears & bows!
    """
    mat_list = [mats["M_PiggyBonnet"], mats["M_RufflePink"], mats["M_PiggyPink"],
                mats["M_PiggyDark"], mats["M_BlouseWhite"], mats["M_RedBow"]]

    bm = bmesh.new()
    # Perched snugly & tilted gently back (~13 deg) over upper crown/back of hair dome
    hat_origin = HEAD_CENTER + Vector((0.0, 0.028, 0.132))
    hat_rot = Euler((math.radians(-13.0), 0.0, 0.0), "XYZ").to_matrix()

    def to_hat(v):
        return hat_origin + (hat_rot @ Vector(v))

    # 1. Plump Cozy Cream-White Plush Bonnet / Beret Dome
    def bonnet_deform(p):
        z = p.z
        if z < -0.015:
            t = (-z - 0.015) / 0.12
            shrink = 1.0 - 0.14 * min(1.0, t)
            return Vector((p.x * shrink, p.y * shrink, z * 0.80))
        # Soft plump beret puffiness on upper dome
        return Vector((p.x * 1.04, p.y * 1.04, z * 1.02))

    add_quad_sphere(bm, hat_origin, (0.250, 0.236, 0.138), subdiv=4, mat_idx=0,
                    rot_mat=hat_rot, deform_fn=bonnet_deform)

    # 2. Soft Pillowy Scalloped Pink & White Lace Ruffle Trim (26 overlapping rounded puffs -> ZERO sawtooth!)
    n_puffs = 26
    for i in range(n_puffs):
        ang = 2.0 * math.pi * i / n_puffs
        ca, sa = math.cos(ang), math.sin(ang)
        # Outer plump pink scalloped ruffle pillow
        p_out = Vector((ca * 0.244, sa * 0.230, -0.056))
        puff_rot = hat_rot @ Euler((0.0, 0.0, ang), "XYZ").to_matrix()
        add_quad_sphere(bm, to_hat(p_out), (0.024, 0.036, 0.024), subdiv=2, mat_idx=1, rot_mat=puff_rot)
        # Inner crisp white lace scallop pillow tucked slightly higher & inward (offset >12mm -> zero zfight!)
        ang_w = ang + math.pi / n_puffs
        caw, saw = math.cos(ang_w), math.sin(ang_w)
        p_in = Vector((caw * 0.232, saw * 0.218, -0.038))
        puff_rot_w = hat_rot @ Euler((0.0, 0.0, ang_w), "XYZ").to_matrix()
        add_quad_sphere(bm, to_hat(p_in), (0.022, 0.034, 0.022), subdiv=2, mat_idx=4, rot_mat=puff_rot_w)

    # 3. Adorable Sculpted Piggy Face on Upper-Front Crown (matches Ref Front, 3/4, Side & Top Piggy Hat!)
    snout_loc = Vector((0.0, -0.138, 0.108))
    # Negative X rotation tilts -Y UPWARD toward +Z so snout & nostrils sit DEAD CENTER in Top & Front views!
    snout_rot = hat_rot @ Euler((math.radians(-48.0), 0.0, 0.0), "XYZ").to_matrix()
    add_quad_sphere(bm, to_hat(snout_loc), (0.064, 0.032, 0.044), subdiv=3, mat_idx=2, rot_mat=snout_rot)

    # Two neat dark vertical oval nostrils centered squarely on the outer face of the oval snout!
    for sx in (-1.0, 1.0):
        nos_pos = to_hat(snout_loc) + snout_rot @ Vector((sx * 0.020, -0.027, 0.000))
        add_quad_sphere(bm, nos_pos, (0.0095, 0.0085, 0.0155), subdiv=2, mat_idx=3, rot_mat=snout_rot)

    # Two cute glossy dark button piggy eyes + tiny crisp white sparkle + soft pink cheek blushes
    for sx in (-1.0, 1.0):
        eye_pos = to_hat(Vector((sx * 0.095, -0.118, 0.116)))
        add_quad_sphere(bm, eye_pos, (0.019, 0.019, 0.019), subdiv=2, mat_idx=3, rot_mat=hat_rot)
        dot_pos = to_hat(Vector((sx * 0.090, -0.128, 0.128)))
        add_quad_sphere(bm, dot_pos, (0.0065, 0.0065, 0.0065), subdiv=1, mat_idx=4, rot_mat=hat_rot)
        blush_pos = to_hat(Vector((sx * 0.128, -0.125, 0.088)))
        add_quad_sphere(bm, blush_pos, (0.028, 0.016, 0.016), subdiv=2, mat_idx=2, rot_mat=hat_rot)

    # 4. Cute Plump Floppy Piggy Ears on upper-left & upper-right of the bonnet!
    for sx in (-1.0, 1.0):
        ear_base = to_hat(Vector((sx * 0.182, -0.020, 0.094)))
        ear_rot = hat_rot @ Euler((math.radians(22.0), sx * math.radians(-38.0), sx * math.radians(-16.0)), "XYZ").to_matrix()

        def pig_ear_deform(p):
            t = (p.z + 0.068) / 0.136
            w = 1.0 - 0.50 * max(0.0, t - 0.35)
            cup = -0.014 * (t ** 2)
            return Vector((p.x * w, p.y + cup, p.z))

        # White outer piggy ear
        add_quad_sphere(bm, ear_base, (0.054, 0.026, 0.068), subdiv=2, mat_idx=0,
                        rot_mat=ear_rot, deform_fn=pig_ear_deform)
        # Soft pink inner piggy ear lining
        add_quad_sphere(bm, ear_base + ear_rot @ Vector((0.0, -0.016, -0.002)),
                        (0.036, 0.016, 0.046), subdiv=2, mat_idx=2,
                        rot_mat=ear_rot, deform_fn=pig_ear_deform)

    # 5. Cute Pink-Red Ribbon Bows at front-rim & left/right temple edges (matches Ref Front & Top!)
    add_ribbon_bow(bm, to_hat(Vector((0.0, -0.224, -0.018))),
                   hat_rot @ Euler((math.radians(-28.0), 0.0, 0.0), "XYZ").to_matrix(),
                   scale=0.66, mat_idx=5, with_tails=False)
    for sx in (-1.0, 1.0):
        add_ribbon_bow(bm, to_hat(Vector((sx * 0.228, -0.055, -0.010))),
                       hat_rot @ Euler((0.0, sx * math.radians(-22.0), sx * math.radians(-74.0)), "XYZ").to_matrix(),
                       scale=0.72, mat_idx=5, with_tails=False)

    bonnet_ob = finalize_mesh_obj("Hat_PiggyBonnet", bm, mat_list, uv_mode="smart", collection=col)
    return bonnet_ob


def build_body_and_legs(mats, col):
    """Build compact cute chibi neck, core torso, and chubby chibi legs."""
    mat_list = [mats["M_Skin"]]
    bm = bmesh.new()

    # Short cute neck & compact torso core (cleanly inside blouse, chin sits snug above collar!)
    torso_stations = [
        (0.360, 0.098, 0.082),  # Pelvis base inside skirt
        (0.425, 0.110, 0.090),  # Hips
        (0.488, 0.095, 0.078),  # High chibi waist
        (0.585, 0.104, 0.084),  # Chest
        (0.665, 0.086, 0.072),  # Shoulders
        (0.692, 0.054, 0.050),  # Neck base
        (0.732, 0.048, 0.046),  # Mid neck (short & cute!)
        (0.785, 0.050, 0.048),  # Inside head base
    ]
    n_seg = 16
    rings = []
    for z, rx, ry in torso_stations:
        rings.append([Vector((math.cos(2 * math.pi * j / n_seg) * rx,
                              math.sin(2 * math.pi * j / n_seg) * ry, z)) for j in range(n_seg)])
    add_loft_tube(bm, rings, cap_start=True, cap_end=True, mat_idx=0)

    # Chubby compact chibi Left & Right legs!
    for sx in (-1.0, 1.0):
        lx = sx * 0.088
        leg_stations = [
            (0.108, 0.044, 0.046, 0.000),  # Inside boot ankle
            (0.165, 0.046, 0.048, -0.002), # Sock cuff level
            (0.215, 0.050, 0.051, -0.004), # Chubby chibi calf/knee peeking below ruffle
            (0.275, 0.055, 0.055, -0.002), # Upper knee / lower thigh
            (0.355, 0.062, 0.060, 0.000),  # Thigh
            (0.415, 0.060, 0.058, 0.000),  # Hip socket
        ]
        lrings = []
        for z, rx, ry, yoff in leg_stations:
            lrings.append([Vector((lx + math.cos(2 * math.pi * j / n_seg) * rx,
                                   yoff + math.sin(2 * math.pi * j / n_seg) * ry, z)) for j in range(n_seg)])
        add_loft_tube(bm, lrings, cap_start=True, cap_end=True, mat_idx=0)

    body_ob = finalize_mesh_obj("Body_Skin", bm, mat_list, uv_mode="smart", collection=col)
    return body_ob


def build_arms_and_5finger_hands(mats, col):
    """Build Left & Right continuous forearm + palm + 5 SEPARATED COUNTABLE FINGERS."""
    mat_list = [mats["M_Skin"]]
    bm = bmesh.new()
    _, joints_L = build_single_arm_and_5finger_hand(bm, +1.0, mat_idx=0)
    _, joints_R = build_single_arm_and_5finger_hand(bm, -1.0, mat_idx=0)
    arms_ob = finalize_mesh_obj("Arms_Hands_5Fingers", bm, mat_list, uv_mode="smart", collection=col)
    return arms_ob, {"L": joints_L, "R": joints_R}


def build_blouse_and_bows(mats, col):
    """Build crisp white puff-sleeve blouse, Peter Pan collar, neat red collar bow,
    and cute criss-cross back corset ribbon lacing & bow!
    """
    mat_list = [mats["M_BlouseWhite"], mats["M_RedBow"], mats["M_StrapPink"]]
    bm = bmesh.new()

    # 1. Compact White Blouse Bodice
    n_seg = 20
    bodice_stations = [
        (0.465, 0.126, 0.104),
        (0.520, 0.124, 0.102),
        (0.585, 0.132, 0.108),
        (0.648, 0.130, 0.104),
        (0.688, 0.106, 0.088),
        (0.706, 0.068, 0.062),
    ]
    rings = []
    for z, rx, ry in bodice_stations:
        rings.append([Vector((math.cos(2 * math.pi * j / n_seg) * rx,
                              math.sin(2 * math.pi * j / n_seg) * ry, z)) for j in range(n_seg)])
    add_loft_tube(bm, rings, cap_start=True, cap_end=True, mat_idx=0)

    # 2. Cute White Peter Pan Collar petals framing the neckline
    for sx in (-1.0, 1.0):
        crot = Euler((math.radians(24.0), sx * math.radians(-18.0), sx * math.radians(-22.0)), "XYZ").to_matrix()
        add_quad_sphere(bm, Vector((sx * 0.060, -0.058, 0.690)),
                        (0.058, 0.046, 0.016), subdiv=2, mat_idx=0, rot_mat=crot)
        brot = Euler((math.radians(-22.0), sx * math.radians(-15.0), sx * math.radians(25.0)), "XYZ").to_matrix()
        add_quad_sphere(bm, Vector((sx * 0.056, 0.054, 0.690)),
                        (0.056, 0.044, 0.016), subdiv=2, mat_idx=0, rot_mat=brot)

    # 3. Plump White Puff Sleeves with soft gather flutes & pink elastic cuffs!
    for sx in (-1.0, 1.0):
        puff_cen = Vector((sx * 0.174, -0.002, 0.618))
        puff_rot = Euler((0.0, sx * math.radians(-26.0), 0.0), "XYZ").to_matrix()

        def puff_deform(p):
            ang = math.atan2(p.y, p.x)
            pleat = 1.0 + 0.045 * math.cos(ang * 10.0)
            return Vector((p.x * pleat, p.y * pleat, p.z))

        add_quad_sphere(bm, puff_cen, (0.080, 0.074, 0.076), subdiv=3, mat_idx=0,
                        rot_mat=puff_rot, deform_fn=puff_deform)

        # Gathered cuff ring where chubby peach forearm emerges!
        cuff_cen = Vector((sx * 0.204, -0.004, 0.562))
        cuff_rot = Euler((0.0, sx * math.radians(-40.0), 0.0), "XYZ").to_matrix()
        add_quad_sphere(bm, cuff_cen, (0.048, 0.046, 0.022), subdiv=2, mat_idx=0, rot_mat=cuff_rot)
        add_quad_sphere(bm, cuff_cen + Vector((sx * 0.010, -0.001, -0.011)),
                        (0.044, 0.043, 0.012), subdiv=2, mat_idx=2, rot_mat=cuff_rot)

    # 4. Crisp Red Collar Bow Tie tucked right below chin!
    add_ribbon_bow(bm, Vector((0.0, -0.114, 0.672)),
                   Euler((math.radians(12.0), 0.0, 0.0), "XYZ").to_matrix(),
                   scale=1.18, mat_idx=1, with_tails=True)

    # 5. Cute Red Corset Lacing & Back Waist Ribbon Bow (matching Row 2 3/4 Back!)
    back_bow_rot = Euler((math.radians(-8.0), 0.0, math.pi), "XYZ").to_matrix()
    add_ribbon_bow(bm, Vector((0.0, 0.112, 0.540)), back_bow_rot, scale=0.92, mat_idx=1, with_tails=True)
    for z_lace in (0.572, 0.606, 0.640):
        for sx in (-1.0, 1.0):
            pts = [
                Vector((-sx * 0.026, 0.109, z_lace - 0.014)),
                Vector((0.0,         0.116, z_lace)),
                Vector((+sx * 0.026, 0.109, z_lace + 0.014)),
            ]
            add_tapered_strand(bm, pts, [0.006, 0.006, 0.006], [0.004, 0.004, 0.004], n_seg=6, mat_idx=1)

    blouse_ob = finalize_mesh_obj("Outfit_Blouse", bm, mat_list, uv_mode="smart", collection=col)
    return blouse_ob


def build_apron_dress_and_ruffles(mats, col):
    """Build fuller bell-shaped pink pinafore apron skirt (with aspect-calibrated UV for
    the round Piggy Face Emblem!), pink apron bib & straps, and soft white scalloped ruffle hem!
    """
    mat_list = [mats["M_ApronPink"], mats["M_BlouseWhite"], mats["M_StrapPink"]]

    # ---- A. Fuller Bell-Shaped Pink Pinafore Skirt ----
    bm = bmesh.new()
    n_seg = 40
    skirt_profile = [
        (0.495, 0.136, 0.118, 0.003),
        (0.445, 0.162, 0.142, 0.006),
        (0.382, 0.192, 0.172, 0.009),
        (0.318, 0.215, 0.194, 0.012),
        (0.255, 0.228, 0.205, 0.013),  # Fuller cute bell hem!
    ]
    rings = []
    for z, rx, ry, pa in skirt_profile:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            pleat = pa * math.cos(ang * 14.0)
            front_flat = math.exp(-((ang - math.pi) / 0.58) ** 2)
            pleat *= (1.0 - 0.78 * front_flat)
            ring.append(Vector((math.sin(ang) * (rx + pleat), math.cos(ang) * (ry + pleat), z)))
        rings.append(ring)

    for z, rx, ry, pa in reversed(skirt_profile):
        ring = []
        inset = 0.014 if z < 0.44 else 0.018
        z_in = z + (0.004 if z < 0.27 else -0.002)
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ring.append(Vector((math.sin(ang) * (rx - inset), math.cos(ang) * (ry - inset), z_in)))
        rings.append(ring)

    n_r = len(rings)
    grid = [[bm.verts.new(p) for p in r] for r in rings]
    new_fs = []
    for i in range(n_r):
        inext = (i + 1) % n_r
        for j in range(n_seg):
            jnext = (j + 1) % n_seg
            f = bm.faces.new((grid[i][j], grid[i][jnext], grid[inext][jnext], grid[inext][j]))
            f.material_index = 0
            f.smooth = True
            new_fs.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=new_fs)

    def skirt_uv_fn(mesh, uv_layer):
        for poly in mesh.polygons:
            c = sum((mesh.vertices[vi].co for vi in poly.vertices), Vector()) / len(poly.vertices)
            rad = Vector((c.x, c.y, 0.0))
            is_outer = poly.normal.dot(rad) >= 0.0
            angs = []
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                a = math.atan2(v.x, v.y)
                if a < 0:
                    a += 2.0 * math.pi
                angs.append(a)
            span = max(angs) - min(angs)
            for idx_l, li in enumerate(poly.loop_indices):
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                a = angs[idx_l]
                if span > math.pi and a < math.pi:
                    a += 2.0 * math.pi
                if is_outer:
                    uu = min(0.99, max(0.01, a / (2.0 * math.pi)))
                    vv = min(0.96, max(0.04, (v.z - 0.255) / (0.495 - 0.255) * 0.92 + 0.04))
                else:
                    uu = 0.05 + (a / (2.0 * math.pi)) * 0.12
                    vv = 0.78 + (v.z - 0.255) / (0.495 - 0.255) * 0.16
                uv_layer.data[li].uv = (min(0.99, max(0.01, uu)), min(0.99, max(0.01, vv)))

    apron_skirt_ob = finalize_mesh_obj("Outfit_ApronSkirt", bm, mat_list, uv_mode="custom",
                                       uv_fn=skirt_uv_fn, collection=col)

    # ---- B. Apron Bib, Shoulder Straps & Soft Pillowy White Scalloped Ruffle Hem ----
    bm_d = bmesh.new()

    # Soft pillowy white scalloped lace ruffle puffs peeking cleanly below the pink skirt hem!
    n_hem_puffs = 28
    for i in range(n_hem_puffs):
        ang = 2.0 * math.pi * i / n_hem_puffs
        sa, ca = math.sin(ang), math.cos(ang)
        c_pt = Vector((sa * 0.224, ca * 0.201, 0.242))
        p_rot = Euler((0.0, 0.0, -ang), "XYZ").to_matrix()
        add_quad_sphere(bm_d, c_pt, (0.032, 0.022, 0.020), subdiv=2, mat_idx=1, rot_mat=p_rot)

    # Pink Pinafore Front Bib (cleanly proud of white blouse front!)
    bib_rot = Euler((math.radians(-6.0), 0.0, 0.0), "XYZ").to_matrix()
    add_quad_sphere(bm_d, Vector((0.0, -0.114, 0.576)), (0.080, 0.018, 0.082),
                    subdiv=2, mat_idx=2, rot_mat=bib_rot)
    # White ruffled trim flanking left & right edges of pink bib
    for sx in (-1.0, 1.0):
        pts = [
            Vector((sx * 0.074, -0.110, 0.496)),
            Vector((sx * 0.084, -0.112, 0.562)),
            Vector((sx * 0.082, -0.104, 0.634)),
            Vector((sx * 0.080, -0.072, 0.684)),
        ]
        add_tapered_strand(bm_d, pts, [0.014, 0.016, 0.015, 0.012],
                           [0.010, 0.012, 0.012, 0.010], n_seg=8, mat_idx=1)

    # Pink Pinafore Shoulder Straps arching over shoulders from front bib to back waist
    for sx in (-1.0, 1.0):
        strap_pts = [
            Vector((sx * 0.066, -0.112, 0.498)),
            Vector((sx * 0.072, -0.114, 0.588)),
            Vector((sx * 0.076, -0.090, 0.672)),
            Vector((sx * 0.084, -0.015, 0.708)),
            Vector((sx * 0.080, +0.070, 0.676)),
            Vector((sx * 0.068, +0.108, 0.588)),
            Vector((sx * 0.058, +0.110, 0.498)),
        ]
        add_tapered_strand(bm_d, strap_pts,
                           [0.017, 0.017, 0.017, 0.018, 0.017, 0.017, 0.017],
                           [0.008, 0.008, 0.008, 0.009, 0.008, 0.008, 0.008], n_seg=8, mat_idx=2)

    apron_trim_ob = finalize_mesh_obj("Outfit_ApronTrim", bm_d, mat_list, uv_mode="smart", collection=col)
    return apron_skirt_ob, apron_trim_ob


def build_belt_and_pouches(mats, col):
    """Build chestnut brown leather waist belt and TWO compact rounded brown leather hip
    pouches tucked neatly against both hips with flaps & gold-brass clasps!
    """
    mat_list = [mats["M_Leather"], mats["M_GoldBrass"]]
    bm = bmesh.new()

    # 1. Leather Waist Belt wrapping high chibi waist (Z=0.488)
    n_b = 32
    b_rings = []
    for i in range(n_b):
        ang = 2.0 * math.pi * i / n_b
        c_pt = Vector((math.sin(ang) * 0.144, math.cos(ang) * 0.125, 0.488))
        rad = Vector((math.sin(ang), math.cos(ang), 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))
        ring = [c_pt + rad * (math.cos(2 * math.pi * j / 8) * 0.012)
                + up * (math.sin(2 * math.pi * j / 8) * 0.017) for j in range(8)]
        b_rings.append(ring)
    bgrid = [[bm.verts.new(p) for p in r] for r in b_rings]
    bfs = []
    for i in range(n_b):
        inext = (i + 1) % n_b
        for j in range(8):
            jnext = (j + 1) % 8
            f = bm.faces.new((bgrid[i][j], bgrid[i][jnext], bgrid[inext][jnext], bgrid[inext][j]))
            f.material_index = 0
            f.smooth = True
            bfs.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=bfs)

    # Neat brass buckle at front center of belt
    add_quad_sphere(bm, Vector((0.0, -0.134, 0.488)), (0.017, 0.010, 0.017), subdiv=2, mat_idx=1)

    # 2. Compact Left & Right Brown Leather Hip Pouches tucked neatly against hips!
    for sx in (-1.0, 1.0):
        p_cen = Vector((sx * 0.168, -0.022, 0.426))
        p_rot = Euler((math.radians(6.0), sx * math.radians(-22.0), sx * math.radians(18.0)), "XYZ").to_matrix()

        # Belt loop strap connecting belt to pouch
        add_quad_sphere(bm, Vector((sx * 0.150, -0.016, 0.474)), (0.015, 0.015, 0.026),
                        subdiv=1, mat_idx=0, rot_mat=p_rot)
        # Compact plump rounded leather pouch body
        add_quad_sphere(bm, p_cen, (0.030, 0.044, 0.046), subdiv=2, mat_idx=0, rot_mat=p_rot)
        # Overlapping rounded pouch flap (offset outward >8mm -> zero zfight!)
        flap_pos = p_cen + p_rot @ Vector((sx * 0.013, 0.0, 0.018))
        add_quad_sphere(bm, flap_pos, (0.022, 0.046, 0.029), subdiv=2, mat_idx=0, rot_mat=p_rot)
        # Brass clasp button
        clasp_pos = p_cen + p_rot @ Vector((sx * 0.032, 0.0, 0.002))
        add_quad_sphere(bm, clasp_pos, (0.009, 0.011, 0.011), subdiv=2, mat_idx=1, rot_mat=p_rot)

    pouches_ob = finalize_mesh_obj("Outfit_Pouches", bm, mat_list, uv_mode="smart", collection=col)
    return pouches_ob


def build_boots_and_socks(mats, col):
    """Build chunky adorable rounded brown boots (grounded flat at Z=0.000!) and puffy white sock cuffs."""
    mat_list = [mats["M_Leather"], mats["M_BootSole"], mats["M_BlouseWhite"], mats["M_GoldBrass"]]
    bm = bmesh.new()

    for sx in (-1.0, 1.0):
        bx = sx * 0.088

        # 1. Flat-grounded Dark Brown Boot Sole (exact flat bottom at Z = 0.000!)
        n_s = 20
        sole_rings = []
        for z, sc in [(0.000, 0.96), (0.011, 1.03), (0.026, 1.00), (0.034, 0.92)]:
            ring = []
            for j in range(n_s):
                ang = 2.0 * math.pi * j / n_s
                y_raw = math.sin(ang)
                x_raw = math.cos(ang)
                if y_raw < 0:
                    rx = 0.062 * sc
                    ry = 0.110 * sc
                else:
                    rx = 0.052 * sc
                    ry = 0.070 * sc
                ring.append(Vector((bx + x_raw * rx, y_raw * ry - 0.014, z)))
            sole_rings.append(ring)
        add_loft_tube(bm, sole_rings, cap_start=True, cap_end=True, mat_idx=1)

        # 2. Chunky Plump Chestnut Brown Boot Toe Box
        add_quad_sphere(bm, Vector((bx, -0.058, 0.052)), (0.060, 0.066, 0.044), subdiv=3, mat_idx=0)

        # 3. Boot Ankle Shaft rising from sole up to Z=0.135
        shaft_rings = []
        for z, rx, ry, yoff in [
            (0.022, 0.054, 0.066, 0.000),
            (0.062, 0.052, 0.058, -0.004),
            (0.102, 0.051, 0.052, -0.002),
            (0.136, 0.055, 0.056, -0.002),
        ]:
            shaft_rings.append([Vector((bx + math.cos(2 * math.pi * j / 16) * rx,
                                        yoff + math.sin(2 * math.pi * j / 16) * ry, z)) for j in range(16)])
        add_loft_tube(bm, shaft_rings, cap_start=True, cap_end=True, mat_idx=0)

        # Rolled leather cuff at top of boot
        cuff_rings = []
        for i in range(20):
            ang = 2.0 * math.pi * i / 20
            c_pt = Vector((bx + math.cos(ang) * 0.055, -0.002 + math.sin(ang) * 0.056, 0.134))
            rad = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
            up = Vector((0.0, 0.0, 1.0))
            cuff_rings.append([c_pt + rad * (math.cos(2 * math.pi * j / 8) * 0.012)
                               + up * (math.sin(2 * math.pi * j / 8) * 0.014) for j in range(8)])
        cgrid = [[bm.verts.new(p) for p in r] for r in cuff_rings]
        cfs = []
        for i in range(20):
            inext = (i + 1) % 20
            for j in range(8):
                jnext = (j + 1) % 8
                f = bm.faces.new((cgrid[i][j], cgrid[i][jnext], cgrid[inext][jnext], cgrid[inext][j]))
                f.material_index = 0
                f.smooth = True
                cfs.append(f)
        bmesh.ops.recalc_face_normals(bm, faces=cfs)

        # Cute brass lace clasps on boot front
        for zl in (0.084, 0.108):
            add_quad_sphere(bm, Vector((bx, -0.058, zl)), (0.018, 0.008, 0.007), subdiv=1, mat_idx=3)

        # 4. Puffy Folded White Sock Cuff right above boot (Z = 0.132..0.196)!
        sock_rings = []
        for z, rx, ry in [
            (0.130, 0.052, 0.054),
            (0.154, 0.062, 0.064),
            (0.178, 0.064, 0.066),
            (0.196, 0.054, 0.056),
        ]:
            sock_rings.append([Vector((bx + math.cos(2 * math.pi * j / 16) * rx,
                                       -0.002 + math.sin(2 * math.pi * j / 16) * ry, z)) for j in range(16)])
        add_loft_tube(bm, sock_rings, cap_start=True, cap_end=True, mat_idx=2)

    boots_ob = finalize_mesh_obj("Outfit_BootsSocks", bm, mat_list, uv_mode="smart", collection=col)
    return boots_ob


# ==============================================================================
# 6. CLEAN 52-BONE GAME-READY ARMATURE (WITH 20 DEDICATED FINGER BONES!)
# ==============================================================================
def build_rig(finger_joints, braid_spines, col):
    """Create symmetric game-ready deform armature PinkPigGirl_Rig."""
    arm_data = bpy.data.armatures.new("PinkPigGirl_Armature")
    arm_ob = bpy.data.objects.new("PinkPigGirl_Rig", arm_data)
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

    # Core spine chain matched to compact v2 chibi proportions
    add_bone("Root",  (0.0, 0.0, 0.0),    (0.0, -0.12, 0.0),   parent=None,   connect=False, deform=False)
    add_bone("Hips",  (0.0, 0.0, 0.425),  (0.0, 0.0, 0.495),   parent="Root", connect=False, deform=True)
    add_bone("Spine", (0.0, 0.0, 0.495),  (0.0, 0.0, 0.578),   parent="Hips", connect=True,  deform=True)
    add_bone("Chest", (0.0, 0.0, 0.578),  (0.0, 0.0, 0.688),   parent="Spine", connect=True, deform=True)
    add_bone("Neck",  (0.0, 0.0, 0.688),  (0.0, 0.0, 0.745),   parent="Chest", connect=True, deform=True)
    add_bone("Head",  (0.0, 0.0, 0.745),  (0.0, 0.0, 1.120),   parent="Neck",  connect=True, deform=True)

    # Skirt helper bones (4 directional flaps parented to Hips)
    add_bone("Skirt_F", (0.0, -0.120, 0.482), (0.0, -0.205, 0.255), parent="Hips", deform=True)
    add_bone("Skirt_B", (0.0, +0.120, 0.482), (0.0, +0.205, 0.255), parent="Hips", deform=True)
    add_bone("Skirt_L", (+0.132, 0.0, 0.482), (+0.220, 0.0, 0.255), parent="Hips", deform=True)
    add_bone("Skirt_R", (-0.132, 0.0, 0.482), (-0.220, 0.0, 0.255), parent="Hips", deform=True)

    # Symmetric Left (+1) and Right (-1) limbs, braids, and 20 FINGER BONES!
    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        sp = braid_spines[suf]
        add_bone(f"Braid_01.{suf}", sp[0], sp[2], parent="Head", connect=False, deform=True)
        add_bone(f"Braid_02.{suf}", sp[2], sp[4], parent=f"Braid_01.{suf}", connect=True, deform=True)
        add_bone(f"Braid_03.{suf}", sp[4], sp[4] + Vector((sx * 0.055, -0.010, -0.048)),
                 parent=f"Braid_02.{suf}", connect=True, deform=True)

        lx = sx * 0.088
        add_bone(f"Thigh.{suf}", (lx, 0.0, 0.405),    (lx, -0.008, 0.250), parent="Hips", connect=False, deform=True)
        add_bone(f"Shin.{suf}",  (lx, -0.008, 0.250), (lx, 0.0, 0.110),    parent=f"Thigh.{suf}", connect=True, deform=True)
        add_bone(f"Foot.{suf}",  (lx, 0.0, 0.110),    (lx, -0.075, 0.030), parent=f"Shin.{suf}",  connect=True, deform=True)
        add_bone(f"Toe.{suf}",   (lx, -0.075, 0.030), (lx, -0.120, 0.030), parent=f"Foot.{suf}",  connect=True, deform=True)

        sh_head = Vector((sx * 0.056, 0.0, 0.642))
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
# 7. DETERMINISTIC ANALYTICAL SKINNING WEIGHTS (<= 4 influences, 0 bleed!)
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
    """Assign exact, smooth, zero-bleed analytical skinning weights to every character mesh."""
    # 1. Rigid Head parts -> 100% Head
    for key in ("head", "features", "hair_main", "bonnet"):
        _weight_rigid(obs[key], arm_ob, "Head")

    # 2. Hair Braids -> smooth Head -> Braid_01 -> Braid_02 -> Braid_03 per side!
    ob_b = obs["hair_braids"]
    _add_armature_mod_and_parent(ob_b, arm_ob)
    w_b = {}
    for v in ob_b.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0.0 else "R"
        z = p.z
        if z > 0.78:
            t = min(1.0, max(0.0, (0.83 - z) / 0.05))
            w_b[v.index] = {"Head": 1.0 - t * 0.65, f"Braid_01.{suf}": t * 0.65}
        elif z > 0.68:
            t = min(1.0, max(0.0, (0.78 - z) / 0.10))
            w_b[v.index] = {f"Braid_01.{suf}": 1.0 - t * 0.5, f"Braid_02.{suf}": t * 0.5}
        elif z > 0.58:
            t = min(1.0, max(0.0, (0.68 - z) / 0.10))
            w_b[v.index] = {f"Braid_01.{suf}": max(0.0, 0.5 - t * 0.5),
                            f"Braid_02.{suf}": 0.5 + (0.5 - abs(t - 0.5)),
                            f"Braid_03.{suf}": t * 0.5}
        else:
            t = min(1.0, max(0.0, (0.58 - z) / 0.07))
            w_b[v.index] = {f"Braid_02.{suf}": max(0.05, 0.5 - t * 0.45), f"Braid_03.{suf}": 0.5 + t * 0.45}
    _set_vertex_weights(ob_b, w_b)

    # 3. Body Skin (Torso + Neck + Legs)
    ob_body = obs["body"]
    _add_armature_mod_and_parent(ob_body, arm_ob)
    w_body = {}
    for v in ob_body.data.vertices:
        p = v.co
        z = p.z
        suf = "L" if p.x >= 0.0 else "R"
        if z < 0.390 and abs(p.x) > 0.025:
            if z > 0.265:
                t = min(1.0, max(0.0, (z - 0.34) / 0.055))
                w_body[v.index] = {f"Thigh.{suf}": 1.0 - 0.5 * t, "Hips": 0.5 * t}
            elif z > 0.220:
                t = (z - 0.220) / 0.045
                w_body[v.index] = {f"Thigh.{suf}": t, f"Shin.{suf}": 1.0 - t}
            elif z > 0.138:
                w_body[v.index] = {f"Shin.{suf}": 1.0}
            else:
                t = min(1.0, max(0.0, (z - 0.108) / 0.030))
                w_body[v.index] = {f"Shin.{suf}": t, f"Foot.{suf}": 1.0 - t}
        else:
            if z < 0.470:
                w_body[v.index] = {"Hips": 1.0}
            elif z < 0.555:
                t = (z - 0.470) / 0.085
                w_body[v.index] = {"Hips": 1.0 - t, "Spine": t}
            elif z < 0.655:
                t = (z - 0.555) / 0.100
                w_body[v.index] = {"Spine": 1.0 - t, "Chest": t}
            elif z < 0.715:
                t = (z - 0.655) / 0.060
                w_body[v.index] = {"Chest": 1.0 - t, "Neck": t}
            elif z < 0.755:
                t = (z - 0.715) / 0.040
                w_body[v.index] = {"Neck": 1.0 - t, "Head": t}
            else:
                w_body[v.index] = {"Head": 1.0}
    _set_vertex_weights(ob_body, w_body)

    # 4. Arms & 5-FINGER HANDS (Exact per-finger capsule proximity, ZERO cross-finger bleeding!)
    ob_arm = obs["arms"]
    _add_armature_mod_and_parent(ob_arm, arm_ob)
    w_arm = {}
    finger_names = ("Thumb", "Index", "Middle", "Ring", "Pinky")
    for v in ob_arm.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0.0 else "R"
        wr = WRIST_POS_L if suf == "L" else mirror_vec_x(WRIST_POS_L)
        el = ELBOW_POS_L if suf == "L" else mirror_vec_x(ELBOW_POS_L)
        hfwd = HAND_FWD_L if suf == "L" else mirror_vec_x(HAND_FWD_L)

        u_hand = (p - wr).dot(hfwd)

        if u_hand < -0.012:
            dist_el = (p - el).dot((wr - el).normalized())
            if dist_el < 0.0:
                blend = min(1.0, max(0.0, (-dist_el) / 0.032))
                w_arm[v.index] = {f"UpperArm.{suf}": 0.5 + 0.5 * blend, f"Forearm.{suf}": 0.5 - 0.5 * blend}
            elif dist_el < 0.024:
                blend = dist_el / 0.024
                w_arm[v.index] = {f"UpperArm.{suf}": 0.5 * (1.0 - blend), f"Forearm.{suf}": 0.5 + 0.5 * blend}
            else:
                w_arm[v.index] = {f"Forearm.{suf}": 1.0}
        elif u_hand < 0.012:
            p0_th, p1_th, p2_th = finger_joints[suf]["Thumb"]
            _, d_th = _pt_seg_param(p, p0_th, p2_th)
            if d_th < 0.017 and (p - p0_th).dot((p1_th - p0_th).normalized()) > 0.004:
                w_arm[v.index] = {f"Hand.{suf}": 0.55, f"Thumb_01.{suf}": 0.45}
            else:
                t_w = (u_hand + 0.012) / 0.024
                w_arm[v.index] = {f"Forearm.{suf}": 1.0 - t_w, f"Hand.{suf}": t_w}
        else:
            best_f = None
            best_d = 1e9
            best_s = 0.0
            best_proj = -1.0
            for fn in finger_names:
                p0, p1, p2 = finger_joints[suf][fn]
                t1, d1 = _pt_seg_param(p, p0, p1)
                t2, d2 = _pt_seg_param(p, p1, p2)
                if d1 <= d2:
                    d_min = d1
                    s_pos = t1 * 0.5
                else:
                    d_min = d2
                    s_pos = 0.5 + t2 * 0.5
                fdir = (p1 - p0).normalized()
                proj_past = (p - p0).dot(fdir)
                if proj_past > -0.005 and d_min < best_d:
                    best_d = d_min
                    best_f = fn
                    best_s = s_pos
                    best_proj = proj_past

            if best_f is not None and best_d < 0.017 and best_proj > -0.002:
                if best_proj < 0.008:
                    t_kn = max(0.0, min(1.0, (best_proj + 0.002) / 0.010))
                    w_arm[v.index] = {f"Hand.{suf}": 1.0 - t_kn, f"{best_f}_01.{suf}": t_kn}
                elif best_s < 0.42:
                    w_arm[v.index] = {f"{best_f}_01.{suf}": 1.0}
                elif best_s < 0.58:
                    t_pip = (best_s - 0.42) / 0.16
                    w_arm[v.index] = {f"{best_f}_01.{suf}": 1.0 - t_pip, f"{best_f}_02.{suf}": t_pip}
                else:
                    w_arm[v.index] = {f"{best_f}_02.{suf}": 1.0}
            else:
                w_arm[v.index] = {f"Hand.{suf}": 1.0}
    _set_vertex_weights(ob_arm, w_arm)

    # 5. Outfit Blouse
    ob_bl = obs["blouse"]
    _add_armature_mod_and_parent(ob_bl, arm_ob)
    w_bl = {}
    for v in ob_bl.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0.0 else "R"
        ax = abs(p.x)
        if ax > 0.118 and p.z > 0.525:
            t_sh = min(1.0, max(0.0, (ax - 0.118) / 0.046))
            t_arm = min(1.0, max(0.0, (ax - 0.154) / 0.052))
            w_bl[v.index] = {"Chest": max(0.0, 1.0 - t_sh),
                             f"Shoulder.{suf}": max(0.0, t_sh * (1.0 - t_arm)),
                             f"UpperArm.{suf}": t_arm}
        else:
            if p.z < 0.535:
                t = min(1.0, max(0.0, (p.z - 0.470) / 0.065))
                w_bl[v.index] = {"Hips": 1.0 - t, "Spine": t}
            elif p.z < 0.618:
                t = (p.z - 0.535) / 0.083
                w_bl[v.index] = {"Spine": 1.0 - t, "Chest": t}
            else:
                w_bl[v.index] = {"Chest": 1.0}
    _set_vertex_weights(ob_bl, w_bl)

    # 6. Apron Skirt + White Ruffled Trim
    for key in ("apron_skirt", "apron_trim"):
        ob_s = obs[key]
        _add_armature_mod_and_parent(ob_s, arm_ob)
        w_s = {}
        for v in ob_s.data.vertices:
            p = v.co
            if p.z > 0.495:
                if p.z < 0.565:
                    t = (p.z - 0.495) / 0.070
                    w_s[v.index] = {"Spine": 1.0 - t, "Chest": t}
                else:
                    w_s[v.index] = {"Chest": 1.0}
            else:
                hem_t = min(1.0, max(0.0, (0.490 - p.z) / 0.250))
                ang = math.atan2(p.x, -p.y)
                wf = max(0.0, math.cos(ang)) ** 2
                wb = max(0.0, -math.cos(ang)) ** 2
                wl = max(0.0, math.sin(ang)) ** 2
                wr = max(0.0, -math.sin(ang)) ** 2
                wsum = wf + wb + wl + wr + 1e-6
                dirs = sorted([("Skirt_F", wf / wsum), ("Skirt_B", wb / wsum),
                               ("Skirt_L", wl / wsum), ("Skirt_R", wr / wsum)], key=lambda x: -x[1])[:2]
                ds = sum(d[1] for d in dirs)
                wm = {"Hips": 1.0 - 0.72 * hem_t}
                for dn, dv in dirs:
                    wm[dn] = 0.72 * hem_t * (dv / (ds + 1e-6))
                w_s[v.index] = wm
        _set_vertex_weights(ob_s, w_s)

    # 7. Waist Belt & Compact Hip Pouches -> crisp Hips
    _weight_rigid(obs["pouches"], arm_ob, "Hips")

    # 8. Boots & White Sock Cuffs -> clean Shin / Foot / Toe weighting!
    ob_bt = obs["boots"]
    _add_armature_mod_and_parent(ob_bt, arm_ob)
    w_bt = {}
    for v in ob_bt.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0.0 else "R"
        if p.z > 0.136:
            w_bt[v.index] = {f"Shin.{suf}": 1.0}
        elif p.z > 0.100:
            t = (p.z - 0.100) / 0.036
            w_bt[v.index] = {f"Shin.{suf}": t, f"Foot.{suf}": 1.0 - t}
        elif p.y < -0.074:
            t = min(1.0, max(0.0, (-p.y - 0.074) / 0.032))
            w_bt[v.index] = {f"Foot.{suf}": 1.0 - 0.65 * t, f"Toe.{suf}": 0.65 * t}
        else:
            w_bt[v.index] = {f"Foot.{suf}": 1.0}
    _set_vertex_weights(ob_bt, w_bt)


# ==============================================================================
# 8. BLENDER 5.3 SLOTTED ACTIONS + NLA TRACKS (3 SEAMLESS PERIODIC LOOPS, 30 FPS)
# ==============================================================================
def _create_slotted_action(arm_ob, name):
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=arm_ob.name)
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    return act, slot, cb


def _key_pose_curves(cb, bone_name, frames, quats=None, locs=None):
    """Write smooth quaternion (and optional location) keyframes directly into channelbag.
    Never writes scale keyframes (game engine rule)!
    """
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
    """Author 3 seamless looping game animations (30 FPS, QUATERNION, no scale anim)
    and push each to a muted NLA track so glTF exports all 3 clips!
    """
    scene = bpy.context.scene
    scene.render.fps = 30
    arm_ob.animation_data_create()

    actions_info = []
    finger_names = ("Thumb", "Index", "Middle", "Ring", "Pinky")

    # ---- CLIP 1: Idle (60-frame cycle: frames 1..61, 2.0s at 30 FPS) ---------
    act_idle, slot_idle, cb_idle = _create_slotted_action(arm_ob, "Idle")
    frames_idle = list(range(1, 62))
    P = 60.0

    def idle_phase(f):
        return 2.0 * math.pi * (f - 1) / P

    _key_pose_curves(cb_idle, "Hips", frames_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hips",
                            (0.015 * math.sin(idle_phase(f)), 0.018 * math.sin(idle_phase(f)), 0.025 * math.sin(idle_phase(f))))
                            for f in frames_idle],
                     locs=[_world_delta_to_bone_local_loc(arm_ob, "Hips",
                           (0.004 * math.sin(idle_phase(f)), 0.0, 0.006 * math.sin(idle_phase(f) * 2.0)))
                           for f in frames_idle])
    _key_pose_curves(cb_idle, "Spine", frames_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Spine",
                            (0.035 * math.sin(idle_phase(f)), 0.015 * math.cos(idle_phase(f)), 0.0))
                            for f in frames_idle])
    _key_pose_curves(cb_idle, "Chest", frames_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Chest",
                            (0.042 * math.sin(idle_phase(f) - 0.3), -0.015 * math.cos(idle_phase(f)), 0.0))
                            for f in frames_idle])
    _key_pose_curves(cb_idle, "Head", frames_idle,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Head",
                            (-0.042 * math.sin(idle_phase(f) - 0.6), 0.045 * math.sin(idle_phase(f)), 0.032 * math.cos(idle_phase(f))))
                            for f in frames_idle])

    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        _key_pose_curves(cb_idle, f"UpperArm.{suf}", frames_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"UpperArm.{suf}",
                                (0.04 * math.sin(idle_phase(f) - 0.4), sx * 0.045 * math.sin(idle_phase(f)), 0.0))
                                for f in frames_idle])
        _key_pose_curves(cb_idle, f"Forearm.{suf}", frames_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Forearm.{suf}",
                                (0.05 * math.sin(idle_phase(f) - 0.7), sx * 0.03 * math.cos(idle_phase(f)), 0.0))
                                for f in frames_idle])
        _key_pose_curves(cb_idle, f"Hand.{suf}", frames_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Hand.{suf}",
                                (0.04 * math.sin(idle_phase(f) - 1.0), 0.0, sx * 0.03 * math.sin(idle_phase(f))))
                                for f in frames_idle])
        for fi, fn in enumerate(finger_names):
            ph_off = fi * 0.35
            _key_pose_curves(cb_idle, f"{fn}_01.{suf}", frames_idle,
                             quats=[Euler((0.08 + 0.07 * math.sin(idle_phase(f) - ph_off), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in frames_idle])
            _key_pose_curves(cb_idle, f"{fn}_02.{suf}", frames_idle,
                             quats=[Euler((0.06 + 0.06 * math.sin(idle_phase(f) - ph_off - 0.4), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in frames_idle])
        for bi, amp in ((1, 0.05), (2, 0.08), (3, 0.11)):
            _key_pose_curves(cb_idle, f"Braid_0{bi}.{suf}", frames_idle,
                             quats=[_world_delta_to_bone_local_quat(arm_ob, f"Braid_0{bi}.{suf}",
                                    (amp * 0.6 * math.sin(idle_phase(f) - bi * 0.5),
                                     sx * amp * math.cos(idle_phase(f) - bi * 0.5), 0.0))
                                    for f in frames_idle])
    for sk, axis_mul in (("Skirt_F", (1, 0)), ("Skirt_B", (-1, 0)), ("Skirt_L", (0, -1)), ("Skirt_R", (0, 1))):
        _key_pose_curves(cb_idle, sk, frames_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, sk,
                                (axis_mul[0] * 0.035 * math.sin(idle_phase(f) * 2.0 - 0.4),
                                 axis_mul[1] * 0.035 * math.sin(idle_phase(f) * 2.0 - 0.4), 0.0))
                                for f in frames_idle])

    actions_info.append((act_idle, slot_idle, 1, 61))

    # ---- CLIP 2: Wave (48-frame cycle: frames 1..49, 1.6s at 30 FPS) ---------
    act_wave, slot_wave, cb_wave = _create_slotted_action(arm_ob, "Wave")
    frames_wave = list(range(1, 50))
    Pw = 48.0

    def wp(f):
        return 2.0 * math.pi * (f - 1) / Pw

    _key_pose_curves(cb_wave, "Hips", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hips",
                            (0.015 * math.sin(wp(f) * 2.0), -0.04 + 0.025 * math.sin(wp(f)), 0.05))
                            for f in frames_wave],
                     locs=[_world_delta_to_bone_local_loc(arm_ob, "Hips",
                           (0.0, 0.0, 0.008 * math.sin(wp(f) * 2.0)))
                           for f in frames_wave])
    _key_pose_curves(cb_wave, "Spine", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Spine",
                            (0.02, -0.05 + 0.03 * math.sin(wp(f)), 0.04))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "Chest", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Chest",
                            (0.03 * math.sin(wp(f) * 2.0), -0.06 + 0.035 * math.sin(wp(f)), 0.06))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "Head", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Head",
                            (-0.04 + 0.04 * math.sin(wp(f) * 2.0), -0.12 + 0.05 * math.sin(wp(f)), -0.08))
                            for f in frames_wave])

    # Cheerful right-hand wave raised slightly forward & high beside her face!
    _key_pose_curves(cb_wave, "Shoulder.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Shoulder.R",
                            (0.05, +0.26 + 0.05 * math.sin(wp(f)), 0.0))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "UpperArm.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "UpperArm.R",
                            (-0.28, +1.28 + 0.16 * math.sin(wp(f) * 2.0), +0.24))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "Forearm.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Forearm.R",
                            (-0.14, +0.60 + 0.36 * math.sin(wp(f) * 2.0 - 0.3), +0.18))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "Hand.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hand.R",
                            (0.05, 0.28 * math.sin(wp(f) * 2.0 - 0.6), -0.15))
                            for f in frames_wave])

    for fi, fn in enumerate(finger_names):
        splay = (fi - 2.0) * 0.045
        _key_pose_curves(cb_wave, f"{fn}_01.R", frames_wave,
                         quats=[Euler((-0.06 + 0.10 * math.sin(wp(f) * 2.0 - fi * 0.25), 0.0, splay), "XYZ").to_quaternion()
                                for f in frames_wave])
        _key_pose_curves(cb_wave, f"{fn}_02.R", frames_wave,
                         quats=[Euler((0.04 + 0.10 * math.sin(wp(f) * 2.0 - fi * 0.25 - 0.3), 0.0, 0.0), "XYZ").to_quaternion()
                                for f in frames_wave])

    _key_pose_curves(cb_wave, "UpperArm.L", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "UpperArm.L",
                            (0.08, -0.12 + 0.06 * math.sin(wp(f)), 0.05))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "Forearm.L", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Forearm.L",
                            (0.14, 0.18 + 0.06 * math.sin(wp(f) - 0.4), 0.08))
                            for f in frames_wave])
    for fi, fn in enumerate(finger_names):
        _key_pose_curves(cb_wave, f"{fn}_01.L", frames_wave,
                         quats=[Euler((0.12 + 0.06 * math.sin(wp(f) - fi * 0.2), 0.0, 0.0), "XYZ").to_quaternion()
                                for f in frames_wave])
        _key_pose_curves(cb_wave, f"{fn}_02.L", frames_wave,
                         quats=[Euler((0.10 + 0.06 * math.sin(wp(f) - fi * 0.2), 0.0, 0.0), "XYZ").to_quaternion()
                                for f in frames_wave])

    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        for bi, amp in ((1, 0.08), (2, 0.12), (3, 0.16)):
            _key_pose_curves(cb_wave, f"Braid_0{bi}.{suf}", frames_wave,
                             quats=[_world_delta_to_bone_local_quat(arm_ob, f"Braid_0{bi}.{suf}",
                                    (amp * 0.5 * math.sin(wp(f) * 2.0 - bi * 0.5),
                                     sx * amp * math.sin(wp(f) - bi * 0.5), 0.0))
                                    for f in frames_wave])
    for sk, am in (("Skirt_F", (1, 0)), ("Skirt_B", (-1, 0)), ("Skirt_L", (0, -1)), ("Skirt_R", (0, 1))):
        _key_pose_curves(cb_wave, sk, frames_wave,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, sk,
                                (am[0] * 0.05 * math.sin(wp(f) * 2.0 - 0.4),
                                 am[1] * 0.05 * math.sin(wp(f) - 0.4), 0.0))
                                for f in frames_wave])

    actions_info.append((act_wave, slot_wave, 1, 49))

    # ---- CLIP 3: HappyBounce (48-frame cycle: frames 1..49, 1.6s at 30 FPS) --
    act_hb, slot_hb, cb_hb = _create_slotted_action(arm_ob, "HappyBounce")
    frames_hb = list(range(1, 50))
    Ph = 48.0

    def hp(f):
        return 2.0 * math.pi * (f - 1) / Ph + 0.45

    def bounce_val(f):
        return 0.5 - 0.5 * math.cos(hp(f) * 2.0)

    _key_pose_curves(cb_hb, "Hips", frames_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hips",
                            (0.05 * (1.0 - bounce_val(f)), 0.09 * math.sin(hp(f)), 0.14 * math.sin(hp(f))))
                            for f in frames_hb],
                     locs=[_world_delta_to_bone_local_loc(arm_ob, "Hips",
                           (0.016 * math.sin(hp(f)), 0.0, -0.024 * (1.0 - bounce_val(f)) + 0.012 * bounce_val(f)))
                           for f in frames_hb])
    _key_pose_curves(cb_hb, "Spine", frames_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Spine",
                            (0.04 * (1.0 - bounce_val(f)), -0.05 * math.sin(hp(f)), 0.08 * math.sin(hp(f))))
                            for f in frames_hb])
    _key_pose_curves(cb_hb, "Chest", frames_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Chest",
                            (-0.04 * bounce_val(f), 0.07 * math.sin(hp(f) - 0.3), -0.08 * math.sin(hp(f))))
                            for f in frames_hb])
    _key_pose_curves(cb_hb, "Head", frames_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Head",
                            (-0.07 * bounce_val(f) + 0.04, 0.12 * math.sin(hp(f) - 0.4), -0.09 * math.sin(hp(f))))
                            for f in frames_hb])

    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        _key_pose_curves(cb_hb, f"Thigh.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Thigh.{suf}",
                                (0.22 * (1.0 - bounce_val(f)), -0.05 * math.sin(hp(f)), 0.0))
                                for f in frames_hb])
        _key_pose_curves(cb_hb, f"Shin.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Shin.{suf}",
                                (-0.38 * (1.0 - bounce_val(f)), 0.0, 0.0))
                                for f in frames_hb])
        _key_pose_curves(cb_hb, f"Foot.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Foot.{suf}",
                                (0.16 * (1.0 - bounce_val(f)), 0.0, 0.0))
                                for f in frames_hb])

        _key_pose_curves(cb_hb, f"UpperArm.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"UpperArm.{suf}",
                                (-0.18 - 0.16 * math.sin(hp(f) + (0.0 if sx > 0 else math.pi)),
                                 -sx * (0.42 * bounce_val(f) + 0.14), 0.0))
                                for f in frames_hb])
        _key_pose_curves(cb_hb, f"Forearm.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Forearm.{suf}",
                                (-0.16 * bounce_val(f), -sx * (0.28 * bounce_val(f)), 0.0))
                                for f in frames_hb])
        _key_pose_curves(cb_hb, f"Hand.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Hand.{suf}",
                                (0.12 * math.sin(hp(f) * 2.0 - 0.5), sx * 0.12 * bounce_val(f), 0.0))
                                for f in frames_hb])
        for fi, fn in enumerate(finger_names):
            _key_pose_curves(cb_hb, f"{fn}_01.{suf}", frames_hb,
                             quats=[Euler((0.22 * (1.0 - bounce_val(f)) - 0.06, 0.0, (fi - 2.0) * 0.03 * bounce_val(f)), "XYZ").to_quaternion()
                                    for f in frames_hb])
            _key_pose_curves(cb_hb, f"{fn}_02.{suf}", frames_hb,
                             quats=[Euler((0.20 * (1.0 - bounce_val(f)) - 0.04, 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in frames_hb])

        for bi, amp in ((1, 0.14), (2, 0.22), (3, 0.28)):
            _key_pose_curves(cb_hb, f"Braid_0{bi}.{suf}", frames_hb,
                             quats=[_world_delta_to_bone_local_quat(arm_ob, f"Braid_0{bi}.{suf}",
                                    (amp * 0.45 * math.sin(hp(f) * 2.0 - bi * 0.55),
                                     sx * (0.14 + amp * math.sin(hp(f) * 2.0 - bi * 0.55)), 0.0))
                                    for f in frames_hb])

    for sk, am in (("Skirt_F", (-1, 0)), ("Skirt_B", (1, 0)), ("Skirt_L", (0, 1)), ("Skirt_R", (0, -1))):
        _key_pose_curves(cb_hb, sk, frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, sk,
                                (am[0] * 0.14 * math.sin(hp(f) * 2.0 - 0.5),
                                 am[1] * 0.14 * math.sin(hp(f) * 2.0 - 0.5), 0.0))
                                for f in frames_hb])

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
# 9. BITMAP LABELER + CONTACT SHEET COMPOSITOR (Pure Numpy)
# ==============================================================================
_FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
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


def draw_label(img_arr, text, x0, y0, scale=3, fg=(1.0, 1.0, 1.0), bg=(0.24, 0.12, 0.18)):
    text = text.upper()
    pad_x, pad_y = 10, 6
    tw = len(text) * 6 * scale
    th = 7 * scale
    h, w, _ = img_arr.shape
    bx0, by0 = max(0, x0 - pad_x), max(0, y0 - pad_y)
    bx1, by1 = min(w, x0 + tw + pad_x), min(h, y0 + th + pad_y)
    img_arr[by0:by1, bx0:bx1, :3] = img_arr[by0:by1, bx0:bx1, :3] * 0.20 + np.array(bg, dtype=np.float32) * 0.80
    img_arr[by0:by1, bx0:bx1, 3] = 1.0
    cx = x0
    for ch in text:
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for r, row_s in enumerate(glyph):
            for c, bit in enumerate(row_s):
                if bit == "1":
                    py0, py1 = y0 + r * scale, y0 + (r + 1) * scale
                    px0, px1 = cx + c * scale, cx + (c + 1) * scale
                    if py1 <= h and px1 <= w:
                        img_arr[py0:py1, px0:px1, :3] = fg
        cx += 6 * scale


def load_png_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return np.flipud(arr.reshape((h, w, 4)))


# ==============================================================================
# 10. BRIGHT PASTEL STUDIO RENDERING (Khronos PBR Neutral for vibrant albedos!)
# ==============================================================================
def setup_studio_lighting_and_render(scene):
    """Set up bright, warm pastel studio lighting with Cycles GPU & Khronos PBR Neutral."""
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

    # Khronos PBR Neutral preserves crisp creamy whites, rosy pinks & peachy skin true-to-albedo!
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.18
    except Exception:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.05

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*srgb_to_linear((0.88, 0.85, 0.90)), 1.0)
    bg.inputs["Strength"].default_value = 0.62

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

    # Bright soft pastel 3-point + top bounce lighting for luminous chibi lookdev!
    add_area("KeyLight",  (1.5, -2.3, 2.0),  (0.0, 0.0, 0.65), 95.0,  2.2, (1.0, 0.98, 0.96))
    add_area("FillLight", (-2.0, -1.8, 1.3), (0.0, 0.0, 0.62), 58.0,  2.6, (0.98, 0.96, 1.0))
    add_area("RimLight",  (0.2, +2.2, 2.0),  (0.0, 0.0, 0.75), 95.0,  1.8, (1.0, 0.94, 0.97))

    bm_g = bmesh.new()
    bmesh.ops.create_circle(bm_g, cap_ends=True, cap_tris=False, segments=48, radius=3.5)
    g_mesh = bpy.data.meshes.new("_StudioGround")
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    g_ob = bpy.data.objects.new("_StudioGround", g_mesh)
    g_ob.location = (0.0, 0.0, -0.0005)
    g_mat = make_pbr_mat("_M_StudioFloor", base_color=(0.89, 0.86, 0.90), rough=0.88, specular=0.12)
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
    """Render:
      1. renders/PinkPigGirl_Turnaround.png (3x2: Front, 3/4 Front, Left Side | 3/4 Back, Face Close-up, Top Piggy Hat)
      2. renders/PinkPigGirl_Hands5Fingers.png (Close-up Left & Right open hands proving 5 distinct fingers!)
      3. renders/PinkPigGirl_AnimPreview.png (3x4 contact sheet of Idle, Wave, HappyBounce!)
    """
    scene = bpy.context.scene
    tmp_path = os.path.join(RENDER_DIR, "_tmp_shot.png")

    arm_ob.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # ---- 1. 3x2 HIGH-CRAFT TURNAROUND SHEET (matches all Ref Row 2 angles!) ----
    tw, th = 760, 760
    scene.render.resolution_x = tw
    scene.render.resolution_y = th
    target = Vector((0.0, 0.0, 0.62))
    dist = 2.30
    views = [
        ("FRONT",         (0.0, -dist, 0.68),                   target,                         64.0),
        ("3/4 FRONT",     (-dist * 0.62, -dist * 0.78, 0.78),   target,                         64.0),
        ("LEFT SIDE",     (dist, 0.0, 0.68),                    target,                         64.0),
        ("3/4 BACK",      (dist * 0.56, dist * 0.82, 0.80),     target,                         64.0),
        ("FACE CLOSE-UP", (-0.10, -1.15, 0.94),                 Vector((0.0, -0.02, 0.90)),     78.0),
        ("TOP PIGGY HAT", (0.0, -0.45, 2.25),                   Vector((0.0, 0.01, 1.00)),      88.0),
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
    sheet[th - 2:th + 2, :, :3] = 0.85
    sheet[:, tw - 2:tw + 2, :3] = 0.85
    sheet[:, tw * 2 - 2:tw * 2 + 2, :3] = 0.85
    save_rgba_png("_Turnaround", sheet, os.path.join(RENDER_DIR, "PinkPigGirl_Turnaround.png"), load_into_blender=False)

    # ---- 2. CLOSE-UP 5-FINGER HANDS VERIFICATION (Left & Right Hands!) -------
    hw, hh = 800, 800
    scene.render.resolution_x = hw
    scene.render.resolution_y = hh
    mid_L = WRIST_POS_L.lerp(finger_joints["L"]["Middle"][2], 0.54)
    mid_R = mirror_vec_x(WRIST_POS_L).lerp(finger_joints["R"]["Middle"][2], 0.54)

    cam_pos_L = mid_L + Vector((-0.07, -0.30, -0.04))
    cam_pos_R = mid_R + Vector((+0.07, -0.30, -0.04))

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
    hsheet[:, hw - 2:hw + 2, :3] = 0.85
    save_rgba_png("_Hands5Fingers", hsheet, os.path.join(RENDER_DIR, "PinkPigGirl_Hands5Fingers.png"), load_into_blender=False)

    # ---- 3. ANIMATION PREVIEW CONTACT SHEET (3 clips x 4 key poses!) ---------
    arm_ob.data.pose_position = "POSE"
    aw, ah = 480, 480
    scene.render.resolution_x = aw
    scene.render.resolution_y = ah
    scene.cycles.samples = 32
    aim_camera(cam_ob, (-0.82, -2.22, 0.76), Vector((0.0, 0.0, 0.62)), lens=58.0)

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
        asheet[r * ah - 2:r * ah + 2, :, :3] = 0.85
    for c in (1, 2, 3):
        asheet[:, c * aw - 2:c * aw + 2, :3] = 0.85
    save_rgba_png("_AnimPreview", asheet, os.path.join(RENDER_DIR, "PinkPigGirl_AnimPreview.png"), load_into_blender=False)

    if os.path.exists(tmp_path):
        os.remove(tmp_path)

    _reset_pose()
    ad.action = bpy.data.actions["Idle"]
    ad.action_slot = bpy.data.actions["Idle"].slots[0]
    scene.frame_set(1)
    bpy.context.view_layer.update()


# ==============================================================================
# 11. MAIN PIPELINE
# ==============================================================================
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    char_col = bpy.data.collections.new("PinkPigGirl")
    scene.collection.children.link(char_col)

    print("[1/7] Generating v2 hand-painted chibi PBR textures...")
    imgs = generate_textures()
    mats = create_materials(imgs)

    print("[2/7] Building v2 PinkPigGirl geometry (Ref Row 2 proportions + 5-finger hands)...")
    head_ob, feat_ob = build_head_and_face(mats, char_col)
    hair_main_ob, hair_braids_ob, braid_spines = build_hair_and_braids(mats, char_col)
    bonnet_ob = build_piggy_bonnet(mats, char_col)
    body_ob = build_body_and_legs(mats, char_col)
    arms_ob, finger_joints = build_arms_and_5finger_hands(mats, char_col)
    blouse_ob = build_blouse_and_bows(mats, char_col)
    apron_skirt_ob, apron_trim_ob = build_apron_dress_and_ruffles(mats, char_col)
    pouches_ob = build_belt_and_pouches(mats, char_col)
    boots_ob = build_boots_and_socks(mats, char_col)

    obs = {
        "head": head_ob,
        "features": feat_ob,
        "hair_main": hair_main_ob,
        "hair_braids": hair_braids_ob,
        "bonnet": bonnet_ob,
        "body": body_ob,
        "arms": arms_ob,
        "blouse": blouse_ob,
        "apron_skirt": apron_skirt_ob,
        "apron_trim": apron_trim_ob,
        "pouches": pouches_ob,
        "boots": boots_ob,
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
            braid_spines[suf] = [p - Vector((0, 0, min_z)) for p in braid_spines[suf]]

    print("[3/7] Building 52-bone game-ready armature (20 dedicated finger bones)...")
    arm_ob = build_rig(finger_joints, braid_spines, char_col)

    print("[4/7] Assigning smooth analytical skinning weights (<= 4 influences/vert)...")
    assign_all_skin_weights(arm_ob, obs, finger_joints)

    print("[5/7] Creating 3 seamless looping animations (Idle, Wave, HappyBounce) + NLA...")
    actions = build_animations(arm_ob)

    print("[6/7] Rendering bright pastel v2 Turnaround (3x2), Hands5Fingers, and AnimPreview...")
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

    print("[7/7] Exporting PinkPigGirl.glb...")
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

    total_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs.values())
    max_z = max(max(v.co.z for v in o.data.vertices) for o in obs.values())
    min_z_final = min(min(v.co.z for v in o.data.vertices) for o in obs.values())
    print(f"DONE! Meshes={len(obs)}, TotalTris={total_tris}, Bones={len(arm_ob.data.bones)}, "
          f"Actions={[a.name for a in actions]}, Height={max_z - min_z_final:.3f}m (Z={min_z_final:.4f}..{max_z:.3f})")


if __name__ == "__main__":
    main()
