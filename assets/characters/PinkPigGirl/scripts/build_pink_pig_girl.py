"""
Reproducible Blender 5.3 Headless Builder for Character 2: PinkPigGirl
Workspace: D:\\ModelPigHappyPigFarm\\chibi_characters\\PinkPigGirl\\

Builds:
  - Painted chibi PBR textures in textures/*.png
  - Stylized cute chibi PinkPigGirl (~1.30m tall, grounded Z=0, facing -Y)
    * Big glossy expressive brown eyes, rosy cheeks, cheerful open smile
    * Bright pink hair with soft front bangs & two long braided pigtails with bows
    * White piggy bonnet/beret cap with pink ruffled trim, piggy snout, ears & eyes
    * White puff-sleeve blouse, red collar bow, back corset ribbon, pink pinafore apron
      dress with white ruffled hem & piggy emblem, dual brown leather hip pouches,
      white sock cuffs, and brown boots
    * 5 clearly distinct, separated, countable fingers per hand (Thumb, Index, Middle,
      Ring, Pinky) in continuous manifold quad geometry + 20 dedicated finger bones
  - 52-bone symmetric game-ready armature (QUATERNION bones, <=4 influences/vert)
  - 3 seamless looping Blender 5.3 Slotted Actions pushed to NLA tracks (30 FPS):
      Idle (60f), Wave (48f), HappyBounce (48f)
  - Saves PinkPigGirl.blend (packed textures) and exports PinkPigGirl.glb
  - Renders Turnaround, Hands5Fingers close-up, and AnimPreview contact sheets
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
# PATHS & CONSTANTS
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(BASE_DIR, "textures")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
BLEND_PATH = os.path.join(BASE_DIR, "PinkPigGirl.blend")
GLB_PATH = os.path.join(BASE_DIR, "PinkPigGirl.glb")

os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

# Key anatomical landmarks (meters, Z-up, facing -Y, Left = +X, Right = -X)
HEAD_CENTER = Vector((0.0, 0.0, 1.005))
HIP_Z = 0.505
WAIST_Z = 0.555
CHEST_Z = 0.695
NECK_Z = 0.785
SHOULDER_X = 0.145
SHOULDER_Z = 0.715
ELBOW_POS_L = Vector((0.228, 0.004, 0.618))
WRIST_POS_L = Vector((0.298, -0.022, 0.532))

# Hand orientation frame for Left Hand (+X side)
# Hand points down-outward-slightly-forward in cute relaxed A-pose
HAND_FWD_L = Vector((0.63, -0.14, -0.76)).normalized()
# Thumb-to-pinky axis: Thumb on front-inner (-Y/-X), Pinky on back-outer (+Y/+X)
_raw_up = Vector((-0.55, -0.75, -0.36)).normalized()
HAND_BACK_L = (_raw_up - HAND_FWD_L * _raw_up.dot(HAND_FWD_L)).normalized()
# Wait: let's define palm_normal (pointing inward-forward toward viewer/body) cleanly:
# Looking from Front (-Y toward +Y): we want the open palm slightly angled toward -Y/-X
# so Thumb is on the inner/front side (-Y) and all 5 fingers fan cleanly visibly from Front!
HAND_PALM_L = Vector((-0.58, -0.62, -0.53)).normalized()
HAND_PALM_L = (HAND_PALM_L - HAND_FWD_L * HAND_PALM_L.dot(HAND_FWD_L)).normalized()
# Cross product gives axis from Thumb (-v) toward Pinky (+v)
# Check: HAND_FWD_L = (+0.63, -0.14, -0.76), HAND_PALM_L = (-0.58, -0.62, -0.53)
# Let's define HAND_DORSAL_L = -HAND_PALM_L (pointing outward-back-up: +X, +Y, +Z)
HAND_DORSAL_L = (-HAND_PALM_L).normalized()
# HAND_PINKY_L = HAND_DORSAL_L.cross(HAND_FWD_L) -> check Y sign:
# (+0.58, +0.62, +0.53) x (+0.63, -0.14, -0.76) =
#   x: 0.62*(-0.76) - 0.53*(-0.14) = -0.47 + 0.07 = -0.40
#   y: 0.53*(0.63) - 0.58*(-0.76) = +0.33 + 0.44 = +0.77  (Pinky is +Y back, Thumb is -Y front!)
#   z: 0.58*(-0.14) - 0.62*(0.63) = -0.08 - 0.39 = -0.47
HAND_PINKY_L = HAND_DORSAL_L.cross(HAND_FWD_L).normalized()
# Re-orthogonalize dorsal
HAND_DORSAL_L = HAND_FWD_L.cross(HAND_PINKY_L).normalized()


def mirror_vec_x(v):
    return Vector((-v.x, v.y, v.z))


# ==============================================================================
# UTILITY: ROCK-SOLID PURE-PYTHON PNG WRITER + BLENDER LOADER
# ==============================================================================
def write_png_rgba_fast(filepath, rgba_float):
    """Write HxWx4 float32 [0..1] (row 0 = top) directly to standard 8-bit RGBA PNG."""
    h, w, _ = rgba_float.shape
    u8 = np.clip(np.rint(rgba_float * 255.0), 0, 255).astype(np.uint8)
    # Prepend filter byte 0 to each scanline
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
    """Convert sRGB float [0..1] triple to scene-linear RGB for Principled BSDF Base Color."""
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
# 1. PAINTED PBR TEXTURE GENERATOR (Saved to textures/*.png)
# ==============================================================================
def generate_textures():
    """Generate crisp hand-painted stylized chibi PBR textures in TEX_DIR."""
    imgs = {}

    # ---- A. FACE TEXTURE (1024x1024) ----------------------------------------
    # Analytical face UV: front hemisphere mapped to U in [0.05..0.95], V in [0.05..0.95]
    # Center of front face is U=0.50, V=0.50 (v=0 is top of image, v=1 is bottom)
    # Wait: in our mesh UV we use standard UV (v=1 top, v=0 bottom).
    # In numpy array here, row 0 = top (v_uv = 1.0), row H-1 = bottom (v_uv = 0.0).
    res = 1024
    u = np.linspace(0.0, 1.0, res, dtype=np.float32)[None, :]
    v = np.linspace(1.0, 0.0, res, dtype=np.float32)[:, None]  # v=1 top, v=0 bottom

    skin_base = srgb_hex("#FFD4BC")
    skin_warm = srgb_hex("#EDAE92")
    skin_hi = srgb_hex("#FFE8DA")
    blush_col = srgb_hex("#FF628D")
    blush_soft = srgb_hex("#FF8FAE")

    rgb = np.ones((res, res, 3), dtype=np.float32) * skin_base[None, None, :]
    # Subtle soft radial shading (brighter center forehead/cheeks, warmer edges)
    rad = np.sqrt((u - 0.5) ** 2 + (v - 0.48) ** 2)
    rgb = blend_rgb(rgb, skin_warm, smoothstep(0.24, 0.55, rad) * 0.45)
    rgb = blend_rgb(rgb, skin_hi, (1.0 - smoothstep(0.0, 0.22, np.sqrt((u - 0.5) ** 2 + (v - 0.55) ** 2))) * 0.30)

    # Rosy chibi cheeks! (mapped to front hemisphere: X=±0.115 -> U ≈ 0.5 ± 0.135, Z=0.945 -> V ≈ 0.40)
    for sx in (-1.0, 1.0):
        cx = 0.50 + sx * 0.140
        cy = 0.405
        m_outer = ellipse_mask(u, v, cx, cy, 0.076, 0.046, feather=0.45)
        m_inner = ellipse_mask(u, v, cx, cy, 0.046, 0.028, feather=0.35)
        rgb = blend_rgb(rgb, blush_soft, m_outer * 0.62)
        rgb = blend_rgb(rgb, blush_col, m_inner * 0.55)
        # Cute subtle anime cheek gloss dot
        m_dot = ellipse_mask(u, v, cx + sx * 0.015, cy + 0.008, 0.010, 0.006, feather=0.35)
        rgb = blend_rgb(rgb, srgb_hex("#FFF5F8"), m_dot * 0.55)

    # Subtle soft blush on tiny nose bridge
    m_nose = ellipse_mask(u, v, 0.50, 0.445, 0.026, 0.016, feather=0.5)
    rgb = blend_rgb(rgb, blush_soft, m_nose * 0.32)

    # Soft shadow around eye sockets for depth
    for sx in (-1.0, 1.0):
        m_sock = ellipse_mask(u, v, 0.50 + sx * 0.088, 0.485, 0.056, 0.062, feather=0.35)
        rgb = blend_rgb(rgb, srgb_hex("#E5B3A0"), m_sock * 0.25)

    # Subtle chin warm shadow
    m_chin = ellipse_mask(u, v, 0.50, 0.26, 0.14, 0.07, feather=0.5)
    rgb = blend_rgb(rgb, skin_warm, m_chin * 0.30)

    rgba = np.concatenate([rgb, np.ones((res, res, 1), dtype=np.float32)], axis=-1)
    imgs["face_bc"] = save_rgba_png("T_PinkPigGirl_Face_BaseColor", rgba,
                                    os.path.join(TEX_DIR, "T_PinkPigGirl_Face_BaseColor.png"))

    # ---- B. GLOSSY ANIME-CHIBI EYE TEXTURE (512x512) -------------------------
    res_e = 512
    ue = np.linspace(0.0, 1.0, res_e, dtype=np.float32)[None, :]
    ve = np.linspace(1.0, 0.0, res_e, dtype=np.float32)[:, None]

    # Sclera warm off-white with soft lavender-grey upper shadow
    sclera = srgb_hex("#FFFDFC")
    sclera_sh = srgb_hex("#D7CED6")
    ergb = np.ones((res_e, res_e, 3), dtype=np.float32) * sclera[None, None, :]
    ergb = blend_rgb(ergb, sclera_sh, smoothstep(0.55, 0.92, ve) * 0.55)

    # Big expressive oval chestnut-brown iris centered at (0.50, 0.49)
    ix, iy = 0.50, 0.49
    irx, iry = 0.34, 0.39
    d_iris = np.sqrt(((ue - ix) / irx) ** 2 + ((ve - iy) / iry) ** 2)
    m_iris_rim = 1.0 - smoothstep(0.95, 1.02, d_iris)
    m_iris_in = 1.0 - smoothstep(0.84, 0.92, d_iris)

    # Outer dark espresso rim
    ergb = blend_rgb(ergb, srgb_hex("#230E0A"), m_iris_rim)

    # Rich gradient inside iris: deep dark espresso-brown top -> warm chestnut -> golden amber bottom
    grad_y = np.clip((ve - (iy - iry)) / (2.0 * iry), 0.0, 1.0)
    col_top = srgb_hex("#2E120C")
    col_mid = srgb_hex("#6E301B")
    col_bot = srgb_hex("#D68542")
    iris_col = (col_bot[None, None, :] * (1.0 - smoothstep(0.05, 0.52, grad_y))[..., None]
                + col_mid[None, None, :] * (smoothstep(0.05, 0.52, grad_y) * (1.0 - smoothstep(0.45, 0.88, grad_y)))[..., None]
                + col_top[None, None, :] * smoothstep(0.45, 0.88, grad_y)[..., None])
    # Subtle radial iris fibers
    ang = np.arctan2(ve - iy, ue - ix)
    fibers = 0.5 + 0.5 * np.sin(ang * 26.0)
    iris_col = np.clip(iris_col * (0.92 + 0.14 * fibers[..., None]), 0.0, 1.0)
    ergb = ergb * (1.0 - m_iris_in[..., None]) + iris_col * m_iris_in[..., None]

    # Warm glowing lower amber crescent
    m_cresc = (ellipse_mask(ue, ve, ix, iy - 0.14, 0.22, 0.13, feather=0.25)
               * (1.0 - ellipse_mask(ue, ve, ix, iy - 0.03, 0.21, 0.13, feather=0.25))
               * m_iris_in)
    ergb = blend_rgb(ergb, srgb_hex("#FFB866"), m_cresc * 0.72)

    # Deep dark pupil in center
    m_pupil = ellipse_mask(ue, ve, ix, iy + 0.02, 0.16, 0.19, feather=0.12)
    ergb = blend_rgb(ergb, srgb_hex("#140705"), m_pupil)

    # Crisp glossy white catchlights (big upper-left + cute lower-right sparkle + tiny rim dot)
    m_hi1 = ellipse_mask(ue, ve, ix - 0.14, iy + 0.16, 0.11, 0.11, feather=0.10)
    m_hi2 = ellipse_mask(ue, ve, ix + 0.13, iy - 0.15, 0.055, 0.055, feather=0.12)
    m_hi3 = ellipse_mask(ue, ve, ix - 0.20, iy - 0.02, 0.032, 0.032, feather=0.15)
    ergb = blend_rgb(ergb, srgb_hex("#FFFFFF"), np.clip(m_hi1 + m_hi2 + m_hi3 * 0.85, 0.0, 1.0))

    # Dark upper lash shadow curve on top edge of eye
    m_lash = smoothstep(0.84, 0.92, ve)
    ergb = blend_rgb(ergb, srgb_hex("#1F0C09"), m_lash * 0.88)

    ergba = np.concatenate([ergb, np.ones((res_e, res_e, 1), dtype=np.float32)], axis=-1)
    imgs["eye_bc"] = save_rgba_png("T_PinkPigGirl_Eye_BaseColor", ergba,
                                   os.path.join(TEX_DIR, "T_PinkPigGirl_Eye_BaseColor.png"))

    # ---- C. BRIGHT PINK HAIR TEXTURE + ROUGHNESS (1024x1024) -----------------
    # Vibrant glossy strawberry-bubblegum pink hair matching Row 2 reference!
    h_base = srgb_hex("#F7398C")
    h_dark = srgb_hex("#B3165B")
    h_bright = srgb_hex("#FF82BC")
    h_spec = srgb_hex("#FFD4EA")

    strands = (0.5 + 0.28 * np.sin(u * 2.0 * math.pi * 24.0 + 0.4 * np.sin(v * 9.0))
               + 0.16 * np.sin(u * 2.0 * math.pi * 53.0 + 1.3)
               + 0.10 * np.cos(u * 2.0 * math.pi * 97.0))
    strands = np.clip(strands, 0.0, 1.0)
    hrgb = h_dark[None, None, :] * (1.0 - strands[..., None]) + h_base[None, None, :] * strands[..., None]
    # Vertical gradient: slightly richer near bottom tips & crown root, bright glossy halo band
    v_grad = smoothstep(0.0, 0.35, v) * (1.0 - 0.25 * smoothstep(0.85, 1.0, v))
    hrgb = blend_rgb(hrgb, h_bright, v_grad * 0.38)
    # Glossy anime halo ring band around v ~ 0.68
    halo = np.exp(-((v - 0.68 - 0.025 * np.sin(u * 2.0 * math.pi * 14.0)) / 0.075) ** 2) * (0.45 + 0.55 * strands)
    hrgb = blend_rgb(hrgb, h_spec, halo * 0.55)
    hrgba = np.concatenate([hrgb, np.ones((res, res, 1), dtype=np.float32)], axis=-1)
    imgs["hair_bc"] = save_rgba_png("T_PinkPigGirl_Hair_BaseColor", hrgba,
                                    os.path.join(TEX_DIR, "T_PinkPigGirl_Hair_BaseColor.png"))

    # Hair Roughness (Non-Color, 512x512)
    res_r = 512
    ur = np.linspace(0.0, 1.0, res_r, dtype=np.float32)[None, :]
    vr = np.linspace(1.0, 0.0, res_r, dtype=np.float32)[:, None]
    r_strands = 0.5 + 0.5 * np.sin(ur * 2.0 * math.pi * 32.0)
    r_halo = np.exp(-((vr - 0.68) / 0.10) ** 2)
    rough = np.clip(0.36 - 0.16 * r_halo + 0.07 * (1.0 - r_strands), 0.15, 0.55)
    r_rgba = np.stack([rough, rough, rough, np.ones_like(rough)], axis=-1)
    imgs["hair_rough"] = save_rgba_png("T_PinkPigGirl_Hair_Roughness", r_rgba,
                                       os.path.join(TEX_DIR, "T_PinkPigGirl_Hair_Roughness.png"), is_data=True)

    # ---- D. PINK PINAFORE APRON TEXTURE WITH PIGGY EMBLEM (1024x1024) --------
    # Front skirt UV maps front center (-Y) to U=0.50, V=0.0 (hem) -> V=1.0 (waist)
    ap_base = srgb_hex("#F56498")
    ap_shade = srgb_hex("#C9346B")
    ap_light = srgb_hex("#FF9AC0")
    ap_white = srgb_hex("#FFF8FA")

    argb = np.ones((res, res, 3), dtype=np.float32) * ap_base[None, None, :]
    # Subtle woven linen cotton crosshatch
    weave = 0.5 + 0.25 * np.sin(u * 2.0 * math.pi * 160.0) + 0.25 * np.sin(v * 2.0 * math.pi * 160.0)
    argb = blend_rgb(argb, ap_light, weave * 0.10)
    # Soft pleat shading along U
    pleats = 0.5 + 0.5 * np.cos(u * 2.0 * math.pi * 12.0)
    argb = blend_rgb(argb, ap_shade, (1.0 - pleats) * 0.22 * (1.0 - v * 0.5))
    # White lace stitched trim along bottom hem (V < 0.13)
    m_hem = 1.0 - smoothstep(0.08, 0.11, v)
    argb = blend_rgb(argb, ap_white, m_hem)
    # Cute pink scallop border dots above hem
    scallop_y = 0.115 + 0.014 * np.abs(np.sin(u * 2.0 * math.pi * 24.0))
    m_scal = 1.0 - smoothstep(scallop_y - 0.005, scallop_y + 0.005, v)
    argb = blend_rgb(argb, ap_white, m_scal)
    # Thin stitched pink line
    m_stitch = np.exp(-((v - 0.15) / 0.005) ** 2) * (0.5 + 0.5 * np.sign(np.sin(u * 2.0 * math.pi * 64.0)))
    argb = blend_rgb(argb, ap_white, m_stitch * 0.75)

    # White apron front panel outline & CUTE PIGGY FACE EMBLEM centered at (U=0.50, V=0.45)
    # Front apron white bib-pocket frame (covers U in 0.37..0.63, V in 0.18..0.72)
    m_apron_panel = (smoothstep(0.365, 0.378, u) * (1.0 - smoothstep(0.622, 0.635, u))
                     * smoothstep(0.18, 0.20, v) * (1.0 - smoothstep(0.75, 0.78, v)))
    # Soft lighter pastel pink apron pocket center
    argb = blend_rgb(argb, srgb_hex("#FFA3C4"), m_apron_panel * 0.70)
    # White stitched border around apron front panel
    m_panel_inner = (smoothstep(0.382, 0.392, u) * (1.0 - smoothstep(0.608, 0.618, u))
                     * smoothstep(0.20, 0.215, v) * (1.0 - smoothstep(0.73, 0.75, v)))
    m_border = np.clip(m_apron_panel - m_panel_inner, 0.0, 1.0)
    argb = blend_rgb(argb, ap_white, m_border * 0.92)

    # Piggy Face Emblem on Apron Front (centered at U=0.50, V=0.46)
    px, py = 0.50, 0.46
    # Piggy ears
    for sx in (-1.0, 1.0):
        m_ear = ellipse_mask(u, v, px + sx * 0.055, py + 0.088, 0.028, 0.036, feather=0.10)
        argb = blend_rgb(argb, srgb_hex("#FF6B9C"), m_ear)
        m_ear_in = ellipse_mask(u, v, px + sx * 0.053, py + 0.084, 0.015, 0.020, feather=0.15)
        argb = blend_rgb(argb, srgb_hex("#FFD0E0"), m_ear_in)
    # Round piggy head emblem with crisp white embroidery outline
    m_phead_out = ellipse_mask(u, v, px, py, 0.082, 0.100, feather=0.06)
    m_phead = ellipse_mask(u, v, px, py, 0.074, 0.090, feather=0.06)
    argb = blend_rgb(argb, ap_white, m_phead_out)
    argb = blend_rgb(argb, srgb_hex("#FFC2D6"), m_phead)
    # Piggy snout
    m_snout = ellipse_mask(u, v, px, py - 0.015, 0.038, 0.032, feather=0.08)
    argb = blend_rgb(argb, srgb_hex("#FF82AD"), m_snout)
    for sx in (-1.0, 1.0):
        # Nostrils
        m_nos = ellipse_mask(u, v, px + sx * 0.014, py - 0.015, 0.007, 0.012, feather=0.15)
        argb = blend_rgb(argb, srgb_hex("#591F32"), m_nos)
        # Cute little eyes
        m_peye = ellipse_mask(u, v, px + sx * 0.034, py + 0.032, 0.010, 0.014, feather=0.12)
        argb = blend_rgb(argb, srgb_hex("#2E141C"), m_peye)
        m_phi = ellipse_mask(u, v, px + sx * 0.031, py + 0.036, 0.004, 0.005, feather=0.20)
        argb = blend_rgb(argb, ap_white, m_phi)
        # Cute rosy cheeks
        m_pblush = ellipse_mask(u, v, px + sx * 0.050, py - 0.005, 0.014, 0.010, feather=0.35)
        argb = blend_rgb(argb, srgb_hex("#FF5C8D"), m_pblush * 0.65)

    argba = np.concatenate([argb, np.ones((res, res, 1), dtype=np.float32)], axis=-1)
    imgs["apron_bc"] = save_rgba_png("T_PinkPigGirl_Apron_BaseColor", argba,
                                     os.path.join(TEX_DIR, "T_PinkPigGirl_Apron_BaseColor.png"))

    # ---- E. PIGGY BONNET FABRIC TEXTURE (512x512) ----------------------------
    res_h = 512
    uh = np.linspace(0.0, 1.0, res_h, dtype=np.float32)[None, :]
    vh = np.linspace(1.0, 0.0, res_h, dtype=np.float32)[:, None]
    bon_base = srgb_hex("#FFF8F6")
    bon_sh = srgb_hex("#EDD6DD")
    bon_pink = srgb_hex("#FF8FB4")
    brgb = np.ones((res_h, res_h, 3), dtype=np.float32) * bon_base[None, None, :]
    # Subtle soft plush quilt pattern & blush shading around base
    plush = 0.5 + 0.25 * np.sin(uh * 2.0 * math.pi * 28.0) * np.sin(vh * 2.0 * math.pi * 28.0)
    brgb = blend_rgb(brgb, bon_sh, (1.0 - plush) * 0.14)
    brgb = blend_rgb(brgb, bon_sh, (1.0 - smoothstep(0.0, 0.30, vh)) * 0.28)
    # Soft pink embroidered heart/dots accents along lower crown
    dots = np.exp(-((vh - 0.16) / 0.025) ** 2) * np.clip(np.cos(uh * 2.0 * math.pi * 16.0) * 3.0 - 2.0, 0.0, 1.0)
    brgb = blend_rgb(brgb, bon_pink, dots * 0.45)
    brgba = np.concatenate([brgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["bonnet_bc"] = save_rgba_png("T_PinkPigGirl_PiggyHat_BaseColor", brgba,
                                      os.path.join(TEX_DIR, "T_PinkPigGirl_PiggyHat_BaseColor.png"))

    # ---- F. LEATHER & FABRIC ROUGHNESS / LEATHER BASECOLOR (512x512) ---------
    l_base = srgb_hex("#7C4323")
    l_dark = srgb_hex("#4E2612")
    l_hi = srgb_hex("#A6643C")
    grain = (0.5 + 0.25 * np.sin(uh * 2.0 * math.pi * 40.0 + np.sin(vh * 25.0))
             + 0.25 * np.cos(vh * 2.0 * math.pi * 55.0 + np.cos(uh * 35.0)))
    lrgb = l_dark[None, None, :] * (0.28 * (1.0 - grain[..., None])) + l_base[None, None, :] * (0.72 + 0.28 * grain[..., None])
    lrgb = blend_rgb(lrgb, l_hi, smoothstep(0.35, 0.85, vh) * 0.35)
    # Subtle golden-tan stitch line near edges
    stitch_v = (np.exp(-((vh - 0.12) / 0.012) ** 2) + np.exp(-((vh - 0.88) / 0.012) ** 2))
    stitch_dash = smoothstep(0.2, 0.5, np.sin(uh * 2.0 * math.pi * 36.0))
    lrgb = blend_rgb(lrgb, srgb_hex("#D9A874"), np.clip(stitch_v * stitch_dash, 0.0, 1.0) * 0.65)
    lrgba = np.concatenate([lrgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["leather_bc"] = save_rgba_png("T_PinkPigGirl_Leather_BaseColor", lrgba,
                                       os.path.join(TEX_DIR, "T_PinkPigGirl_Leather_BaseColor.png"))

    lrough = np.clip(0.46 + 0.12 * (1.0 - grain) - 0.08 * smoothstep(0.4, 0.9, vh), 0.28, 0.65)
    lrough_rgba = np.stack([lrough, lrough, lrough, np.ones_like(lrough)], axis=-1)
    imgs["leather_rough"] = save_rgba_png("T_PinkPigGirl_Leather_Roughness", lrough_rgba,
                                          os.path.join(TEX_DIR, "T_PinkPigGirl_Leather_Roughness.png"), is_data=True)

    # ---- G. BLOUSE COTTON TEXTURE (512x512) ----------------------------------
    w_base = srgb_hex("#FFF9F7")
    w_fold = srgb_hex("#EADAE0")
    cweave = 0.5 + 0.25 * np.sin(uh * 2.0 * math.pi * 90.0) + 0.25 * np.sin(vh * 2.0 * math.pi * 90.0)
    wrgb = blend_rgb(np.ones((res_h, res_h, 3), dtype=np.float32) * w_base[None, None, :],
                     w_fold, (1.0 - cweave) * 0.14 + (1.0 - vh) * 0.16)
    wrgba = np.concatenate([wrgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["blouse_bc"] = save_rgba_png("T_PinkPigGirl_Blouse_BaseColor", wrgba,
                                      os.path.join(TEX_DIR, "T_PinkPigGirl_Blouse_BaseColor.png"))

    # ---- H. SKIN LIMBS TEXTURE (512x512) -------------------------------------
    # Smooth peach skin with soft rosy warm tint near tips (fingertips/elbows/knees)
    srgb = np.ones((res_h, res_h, 3), dtype=np.float32) * skin_base[None, None, :]
    srgb = blend_rgb(srgb, srgb_hex("#FFAFBA"), (1.0 - smoothstep(0.0, 0.25, vh)) * 0.22)
    srgb = blend_rgb(srgb, skin_hi, smoothstep(0.55, 0.95, vh) * 0.18)
    srgba = np.concatenate([srgb, np.ones((res_h, res_h, 1), dtype=np.float32)], axis=-1)
    imgs["skin_bc"] = save_rgba_png("T_PinkPigGirl_Skin_BaseColor", srgba,
                                    os.path.join(TEX_DIR, "T_PinkPigGirl_Skin_BaseColor.png"))

    return imgs


# ==============================================================================
# 2. PBR MATERIAL BUILDER (Clean Principled BSDF -> glTF 2.0 compatible)
# ==============================================================================
def make_pbr_mat(name, base_color=None, bc_img=None, rough=0.5, rough_img=None,
                 metallic=0.0, specular=0.45, sheen=0.0, coat=0.0):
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
    return mat


def create_materials(imgs):
    m = {}
    m["M_Face"] = make_pbr_mat("M_Face", bc_img=imgs["face_bc"], rough=0.52, specular=0.35)
    m["M_Skin"] = make_pbr_mat("M_Skin", bc_img=imgs["skin_bc"], rough=0.52, specular=0.35)
    m["M_Eye"] = make_pbr_mat("M_Eye", bc_img=imgs["eye_bc"], rough=0.08, specular=0.85, coat=0.7)
    m["M_Lash"] = make_pbr_mat("M_Lash", base_color=srgb_hex("#2B1310"), rough=0.45, specular=0.3)
    m["M_Brow"] = make_pbr_mat("M_Brow", base_color=srgb_hex("#B83264"), rough=0.55, specular=0.2)
    m["M_MouthIn"] = make_pbr_mat("M_MouthIn", base_color=srgb_hex("#9E2B3E"), rough=0.55, specular=0.2)
    m["M_Tongue"] = make_pbr_mat("M_Tongue", base_color=srgb_hex("#FF7D95"), rough=0.38, specular=0.4)
    m["M_Teeth"] = make_pbr_mat("M_Teeth", base_color=srgb_hex("#FFF9F7"), rough=0.25, specular=0.5)
    m["M_Hair"] = make_pbr_mat("M_Hair", bc_img=imgs["hair_bc"], rough_img=imgs["hair_rough"],
                               specular=0.65, coat=0.25)
    m["M_PiggyBonnet"] = make_pbr_mat("M_PiggyBonnet", bc_img=imgs["bonnet_bc"], rough=0.68, sheen=0.35)
    m["M_PiggyPink"] = make_pbr_mat("M_PiggyPink", base_color=srgb_hex("#FF9BBA"), rough=0.50, specular=0.4)
    m["M_PiggyDark"] = make_pbr_mat("M_PiggyDark", base_color=srgb_hex("#2A131A"), rough=0.18, specular=0.8, coat=0.5)
    m["M_RufflePink"] = make_pbr_mat("M_RufflePink", base_color=srgb_hex("#F04E7E"), rough=0.58, sheen=0.3)
    m["M_BlouseWhite"] = make_pbr_mat("M_BlouseWhite", bc_img=imgs["blouse_bc"], rough=0.65, sheen=0.25)
    m["M_RedBow"] = make_pbr_mat("M_RedBow", base_color=srgb_hex("#E32446"), rough=0.36, specular=0.55, sheen=0.3)
    m["M_ApronPink"] = make_pbr_mat("M_ApronPink", bc_img=imgs["apron_bc"], rough=0.62, sheen=0.3)
    m["M_StrapPink"] = make_pbr_mat("M_StrapPink", base_color=srgb_hex("#FF7AA8"), rough=0.60, sheen=0.25)
    m["M_Leather"] = make_pbr_mat("M_Leather", bc_img=imgs["leather_bc"], rough_img=imgs["leather_rough"],
                                  specular=0.45)
    m["M_BootSole"] = make_pbr_mat("M_BootSole", base_color=srgb_hex("#381B0E"), rough=0.72, specular=0.25)
    m["M_GoldBrass"] = make_pbr_mat("M_GoldBrass", base_color=srgb_hex("#F0BE4C"), rough=0.24, metallic=0.88)
    return m


# ==============================================================================
# 3. CLEAN MANIFOLD BMESH GEOMETRY HELPERS (Zero n-gons, zero degenerates!)
# ==============================================================================
def add_quad_sphere(bm, center, radii, subdiv=2, mat_idx=0, rot_mat=None, deform_fn=None):
    """Add a 100% quad manifold sphere (subdivided cube projected to ellipsoid).
    Zero pole pinching, zero degenerate faces, zero zero-length edges!
    """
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
    # Copy into target bm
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
    """Add a closed or open lofted quad tube from a list of rings (each ring = list of Vector).
    All rings must have equal vertex count N (even N >= 6 recommended).
    Caps use clean quad/tri fan to center point (no n-gons!).
    """
    n_rings = len(rings)
    n_seg = len(rings[0])
    grid = []
    for r in rings:
        grid.append([bm.verts.new(p) for p in r])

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


def add_tapered_strand(bm, spine_pts, radii_x, radii_y, n_seg=8, mat_idx=0, cap_both=True):
    """Sweep an elliptical tube along a 3D spine polyline (for hair locks, straps, ruffles, tails)."""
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
            ref = Vector((0, -1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
            n = (ref - t * ref.dot(t)).normalized()
        else:
            n = (prev_n - t * prev_n.dot(t))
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


def add_ribbon_bow(bm, center, rot_mat, scale=1.0, mat_idx=0, with_tails=True):
    """Build a cute plump sculpted chibi ribbon bow (center knot + 2 loops + 2 optional tails)."""
    c = Vector(center)
    # Central knot
    add_quad_sphere(bm, c, (0.015 * scale, 0.012 * scale, 0.014 * scale), subdiv=2,
                    mat_idx=mat_idx, rot_mat=rot_mat)
    # Left & Right bow loops
    for sx in (-1.0, 1.0):
        def loop_deform(p, sx=sx):
            # Pinch inward toward knot (where p.x * sx < 0) and flare outward
            t = (p.x * sx) / (0.036 * scale + 1e-6)  # -1 at knot, +1 at outer tip
            flare = 0.45 + 0.65 * max(0.0, (t + 1.0) * 0.5)
            return Vector((p.x, p.y * (0.75 + 0.25 * flare), p.z * flare))
        offset = rot_mat @ Vector((sx * 0.034 * scale, -0.002 * scale, 0.003 * scale))
        loop_rot = rot_mat @ Euler((0.0, sx * -0.18, sx * 0.14), "XYZ").to_matrix()
        add_quad_sphere(bm, c + offset, (0.036 * scale, 0.012 * scale, 0.024 * scale),
                        subdiv=2, mat_idx=mat_idx, rot_mat=loop_rot, deform_fn=loop_deform)
        if with_tails:
            pts = [
                c + rot_mat @ Vector((sx * 0.008 * scale, -0.002 * scale, -0.006 * scale)),
                c + rot_mat @ Vector((sx * 0.022 * scale, -0.008 * scale, -0.034 * scale)),
                c + rot_mat @ Vector((sx * 0.034 * scale, -0.012 * scale, -0.062 * scale)),
            ]
            rxs = [0.009 * scale, 0.014 * scale, 0.011 * scale]
            rys = [0.004 * scale, 0.004 * scale, 0.003 * scale]
            add_tapered_strand(bm, pts, rxs, rys, n_seg=8, mat_idx=mat_idx)


def finalize_mesh_obj(name, bm, materials, uv_mode="smart", uv_fn=None, collection=None):
    """Clean bmesh, enforce manifold outward normals, assign UVs, and create Blender object."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    # Triangulate any accidental n-gons (>4 verts)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    # Keep only used material indices mapped cleanly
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

    # Create UVs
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

    # Verify zero-area UV faces & bounds [0..1]
    _sanitize_uvs(mesh)
    return ob


def _sanitize_uvs(mesh):
    """Ensure every face has non-zero UV area and UVs stay inside [0.001, 0.999]."""
    uv_data = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        lids = list(poly.loop_indices)
        pts = [uv_data[i].uv for i in lids]
        for p in pts:
            p.x = min(0.998, max(0.002, p.x))
            p.y = min(0.998, max(0.002, p.y))
        # Check area
        a2 = sum(pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y
                 for i in range(len(pts)))
        if abs(a2) < 1e-9:
            # Assign tiny non-degenerate patch near center
            cx, cy = pts[0].x, pts[0].y
            for k, i in enumerate(lids):
                ang = 2.0 * math.pi * k / len(lids)
                uv_data[i].uv.x = min(0.998, max(0.002, cx + 0.004 * math.cos(ang)))
                uv_data[i].uv.y = min(0.998, max(0.002, cy + 0.004 * math.sin(ang)))


# ==============================================================================
# 4. CONTINUOUS 5-FINGER HAND & FOREARM BUILDER (NON-NEGOTIABLE 5 FINGERS!)
# ==============================================================================
def build_single_arm_and_5finger_hand(bm_target, side_sign, mat_idx=0):
    """
    Build ONE continuous, watertight, all-quad forearm + wrist + palm + 5 SEPARATED
    COUNTABLE FINGERS (Thumb, Index, Middle, Ring, Pinky) in local hand space,
    apply 1 level of Catmull-Clark Subdivision, and return finger bone landmark dict!

    Local coordinates before placing onto the arm:
      u (+X_local): wrist (0.0) -> palm (0.048) -> fingertips (~0.10)
      v (+Y_local): Thumb/Index side (-v) -> Pinky side (+v)
      w (+Z_local): Palm/volar (-w) -> Back-of-hand/dorsal (+w)
    """
    bm = bmesh.new()

    # Palm grid dimensions:
    # 7 columns across width (v): 4 finger sockets (cols 0,2,4,6) + 3 webbing gap cols (1,3,5)
    # That guarantees CLEAR visible gaps between EVERY adjacent finger even after Subsurf!
    v_coords = [-0.028, -0.017, -0.0115, -0.0005, 0.005, 0.0155, 0.020, 0.029]  # 8 verts -> 7 cols
    u_coords = [0.000, 0.016, 0.034, 0.050]  # 4 verts -> 3 rows along palm
    # Slight arched knuckle contour on row 3 (Middle furthest, Pinky slightly back)
    u_knuckle_off = [-0.001, 0.001, 0.003, 0.004, 0.002, 0.000, -0.003, -0.006]

    # Create top (+w dorsal) and bottom (-w palm) vertex grids: [row][col]
    top = []
    bot = []
    for r, u_val in enumerate(u_coords):
        t_row = []
        b_row = []
        # Taper slightly narrower at wrist (row 0) vs knuckles (row 3)
        width_scale = 0.78 if r == 0 else (0.94 if r == 1 else (1.02 if r == 2 else 1.00))
        half_thick = 0.0145 if r == 0 else (0.0140 if r == 1 else (0.0125 if r == 2 else 0.0105))
        for c, v_val in enumerate(v_coords):
            uu = u_val + (u_knuckle_off[c] if r == 3 else (0.5 * u_knuckle_off[c] if r == 2 else 0.0))
            vv = v_val * width_scale
            # Slight transverse arch (middle of hand slightly thicker)
            arch = 1.0 - 0.18 * (v_val / 0.029) ** 2
            wt = half_thick * arch
            wb = -half_thick * arch
            t_row.append(bm.verts.new(Vector((uu, vv, wt))))
            b_row.append(bm.verts.new(Vector((uu, vv, wb))))
        top.append(t_row)
        bot.append(b_row)

    # Top (dorsal) & Bottom (palm) faces
    for r in range(3):
        for c in range(7):
            bm.faces.new((top[r][c], top[r + 1][c], top[r + 1][c + 1], top[r][c + 1]))
            bm.faces.new((bot[r][c], bot[r][c + 1], bot[r + 1][c + 1], bot[r + 1][c]))

    # Side walls:
    # Pinky edge (c = 7) closed along all 3 rows
    for r in range(3):
        bm.faces.new((top[r][7], top[r + 1][7], bot[r + 1][7], bot[r][7]))

    # Thumb edge (c = 0): row 0 & row 2 closed; row 1 (u = 0.016..0.034) is the THUMB SOCKET!
    bm.faces.new((bot[0][0], bot[1][0], top[1][0], top[0][0]))
    bm.faces.new((bot[2][0], bot[3][0], top[3][0], top[2][0]))

    # Front knuckle edge (r = 3): webbing cols (1, 3, 5) closed; finger sockets (0, 2, 4, 6) extruded!
    for c in (1, 3, 5):
        bm.faces.new((top[3][c], bot[3][c], bot[3][c + 1], top[3][c + 1]))

    # Helper to extrude a 4-sided finger loop into a smooth articulated finger (4 segments + rounded tip)
    finger_joints_local = {}

    def extrude_finger(name, loop4, direction, total_len, base_r, tip_r, curl_rad=0.14):
        """loop4 = [v_top_0, v_top_1, v_bot_1, v_bot_0] ordered CCW looking outward along direction."""
        # Ensure loop4 winds correctly relative to direction
        p_cen = sum((v.co for v in loop4), Vector()) / 4.0
        v01 = loop4[1].co - loop4[0].co
        v03 = loop4[3].co - loop4[0].co
        if v01.cross(v03).dot(direction) < 0:
            loop4 = [loop4[0], loop4[3], loop4[2], loop4[1]]

        # Local orthonormal frame for finger
        d0 = direction.normalized()
        # Curl axis: bend gently toward palm (-Z_local)
        palm_down = Vector((0.0, 0.0, -1.0))
        bend_down = (palm_down - d0 * palm_down.dot(d0))
        if bend_down.length < 1e-4:
            bend_down = Vector((0.0, 1.0, 0.0))
        bend_down.normalize()
        side_ax = d0.cross(bend_down).normalized()

        # 5 stations along finger: 0 (knuckle), 0.28, 0.54 (PIP joint), 0.78, 0.94, 1.00 (rounded tip cap)
        fracs = [0.24, 0.50, 0.75, 0.92, 1.00]
        curls = [0.04 * curl_rad, 0.16 * curl_rad, 0.42 * curl_rad, 0.65 * curl_rad, 0.75 * curl_rad]
        scales = [0.96, 0.88, 0.80, 0.66, 0.36]

        prev_loop = loop4
        pos = p_cen.copy()
        cur_dir = d0.copy()
        pts_record = [p_cen.copy()]
        prev_f = 0.0

        for idx, (fr, cr, sc) in enumerate(zip(fracs, curls, scales)):
            step_len = (fr - prev_f) * total_len
            prev_f = fr
            # Rotate direction slightly toward palm
            q = Quaternion(side_ax, -cr)
            cur_dir = (q @ d0).normalized()
            pos = pos + cur_dir * step_len
            if idx == 1:
                pts_record.append(pos.copy())  # Mid joint (PIP)
            # Build 4-vert ring centered at pos aligned with side_ax & bend_down
            r_w = (base_r * (1.0 - fr) + tip_r * fr) * sc / 0.90
            r_t = r_w * 0.92
            cur_down = (bend_down - cur_dir * bend_down.dot(cur_dir)).normalized()
            cur_side = cur_dir.cross(cur_down).normalized()
            # Match orientation to prev_loop!
            # Check which corner of prev_loop is closest to (+cur_side, -cur_down) etc.
            cand = [
                pos - cur_side * r_w - cur_down * r_t,
                pos + cur_side * r_w - cur_down * r_t,
                pos + cur_side * r_w + cur_down * r_t,
                pos - cur_side * r_w + cur_down * r_t,
            ]
            # Pick cyclic shift & orientation minimizing distance to prev_loop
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

        # Close rounded fingertip quad cleanly (no n-gon!)
        bm.faces.new((prev_loop[0], prev_loop[1], prev_loop[2], prev_loop[3]))
        pts_record.append(pos.copy())  # Fingertip
        finger_joints_local[name] = pts_record

    # Extrude the 4 main fingers with cute plump chibi proportions & generous fan splay!
    finger_specs = [
        # (name, col_index, splay_deg_v, length, base_r, tip_r)
        ("Index",  0, -16.0, 0.041, 0.0074, 0.0058),
        ("Middle", 2,  -2.5, 0.046, 0.0076, 0.0060),
        ("Ring",   4, +10.0, 0.041, 0.0073, 0.0057),
        ("Pinky",  6, +23.0, 0.034, 0.0066, 0.0052),
    ]
    for fname, col, splay_deg, flen, br, tr in finger_specs:
        ang = math.radians(splay_deg)
        fdir = Vector((math.cos(ang), math.sin(ang), -0.05)).normalized()
        loop = [top[3][col], top[3][col + 1], bot[3][col + 1], bot[3][col]]
        extrude_finger(fname, loop, fdir, flen, br, tr, curl_rad=0.14)

    # Extrude the THUMB from the side socket (c=0, r=1..2) angled strongly outward & slightly palm-ward!
    thumb_loop = [top[1][0], top[2][0], bot[2][0], bot[1][0]]
    thumb_dir = Vector((0.58, -0.78, -0.22)).normalized()
    extrude_finger("Thumb", thumb_loop, thumb_dir, 0.038, 0.0084, 0.0064, curl_rad=0.12)

    # Now build the seamless FOREARM tube connected directly to the wrist opening (r=0)!
    # Wrist opening ring has 16 verts around: top[0][0..7] then bot[0][7..0]
    wrist_ring = [top[0][c] for c in range(8)] + [bot[0][c] for c in range(7, -1, -1)]
    n_w = len(wrist_ring)  # 16 verts
    # Compute smooth elliptical arm rings extending from wrist (u=0) back up into puff sleeve (u=-0.165)
    # Along arm direction in local space: -u goes from wrist toward elbow/shoulder!
    # Wait: let's transform local forearm cleanly to match exact world Wrist -> Elbow -> UpperArm!
    # First extrude 2 smooth wrist-transition rings in local space, then loft smoothly to elbow & shoulder!
    # Let's build the local->world matrix for the hand first so forearm rings align 100% with Elbow & Shoulder!
    # Local basis for Left Hand (+1):
    #   +X_loc -> HAND_FWD_L
    #   +Y_loc -> HAND_PINKY_L
    #   +Z_loc -> HAND_DORSAL_L
    # For Right Hand (-1), we mirror X in world space at the end (and flip face winding)!
    hand_rot_L = Matrix((
        (HAND_FWD_L.x, HAND_PINKY_L.x, HAND_DORSAL_L.x),
        (HAND_FWD_L.y, HAND_PINKY_L.y, HAND_DORSAL_L.y),
        (HAND_FWD_L.z, HAND_PINKY_L.z, HAND_DORSAL_L.z),
    ))
    hand_to_world_L = Matrix.Translation(WRIST_POS_L) @ hand_rot_L.to_4x4()
    world_to_hand_L = hand_to_world_L.inverted()

    # Transform elbow and upper-arm anchor (inside puff sleeve) into hand local space
    elbow_loc = world_to_hand_L @ ELBOW_POS_L
    sleeve_inside_L = Vector((0.185, 0.002, 0.665))
    upper_loc = world_to_hand_L @ sleeve_inside_L

    # Create 7 forearm/upperarm rings from wrist -> elbow -> inside puff sleeve
    arm_stations = [
        (0.08, 0.022, 0.017),
        (0.25, 0.024, 0.021),
        (0.48, 0.027, 0.025),
        (0.72, 0.030, 0.028),  # elbow region
        (0.88, 0.031, 0.029),
        (1.00, 0.030, 0.028),  # inside puff sleeve
    ]
    wrist_cen = sum((v.co for v in wrist_ring), Vector()) / n_w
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
        # Local cross-section axes matching wrist_ring layout (v along +Y_loc, w along +Z_loc)
        ax_y = Vector((0.0, 1.0, 0.0))
        ax_y = (ax_y - tang * ax_y.dot(tang)).normalized()
        ax_z = tang.cross(ax_y).normalized()
        # Match angle parameterization of wrist_ring:
        # top[0][0..7] goes from -Y to +Y at +Z; bot[0][7..0] goes from +Y to -Y at -Z
        new_ring = []
        for k in range(n_w):
            # k=0 -> (-Y, +Z), k=3.5 -> (0, +Z), k=7 -> (+Y, +Z), k=8 -> (+Y, -Z), k=15 -> (-Y, -Z)
            if k < 8:
                ang = math.pi - (k + 0.5) / 8.0 * math.pi  # pi -> 0 (upper semicircle +Z)
            else:
                ang = -((k - 8 + 0.5) / 8.0) * math.pi     # 0 -> -pi (lower semicircle -Z)
            pt = cen + ax_y * (math.cos(ang) * r_a) + ax_z * (math.sin(ang) * r_b)
            new_ring.append(bm.verts.new(pt))
        for k in range(n_w):
            kn = (k + 1) % n_w
            bm.faces.new((prev_ring[k], new_ring[k], new_ring[kn], prev_ring[kn]))
        prev_ring = new_ring

    # Cap upper end cleanly inside puff sleeve (triangles to center)
    cap_cen = sum((v.co for v in prev_ring), Vector()) / n_w
    vcap = bm.verts.new(cap_cen)
    for k in range(n_w):
        kn = (k + 1) % n_w
        bm.faces.new((prev_ring[k], vcap, prev_ring[kn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    # Apply 1 level of Catmull-Clark Subdivision via temporary mesh object so the
    # hand & 5 fingers become organically smooth, plump, and super cute!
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

    # Transform to world space (Left if side_sign > 0, mirrored Right if side_sign < 0)
    bmesh.ops.transform(bm_sub, matrix=hand_to_world_L, verts=bm_sub.verts[:])
    if side_sign < 0:
        mirror_m = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
        bmesh.ops.transform(bm_sub, matrix=mirror_m, verts=bm_sub.verts[:])
        bmesh.ops.reverse_faces(bm_sub, faces=bm_sub.faces[:])
    bmesh.ops.recalc_face_normals(bm_sub, faces=bm_sub.faces[:])

    # Copy into bm_target and return vertex list + world-space finger joint coordinates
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
# 5. CHARACTER PART BUILDERS
# ==============================================================================
def build_head_and_face(mats, col):
    """Build adorable chibi head, tiny button nose, ears, glossy eyes, lashes, brows, and happy open mouth."""
    mat_list = [mats["M_Face"], mats["M_Eye"], mats["M_Lash"], mats["M_Brow"],
                mats["M_MouthIn"], mats["M_Tongue"], mats["M_Teeth"]]

    # ---- Head Skin Mesh (analytical front-face UV for crisp rosy cheeks!) ----
    bm = bmesh.new()

    def chibi_head_deform(p):
        # Soft plump anime-chibi head: fuller lower cheeks, gentle soft chin, flat-ish front face plane
        z_norm = p.z / 0.184
        # Widen slightly around lower cheeks (z_norm in -0.45..0.0)
        cheek_bulge = 1.0 + 0.065 * math.exp(-((z_norm + 0.28) / 0.35) ** 2)
        # Taper gently at chin (z_norm < -0.55)
        chin_taper = 1.0 - 0.14 * max(0.0, (-z_norm - 0.50) / 0.50) ** 1.6
        x = p.x * cheek_bulge * chin_taper
        y = p.y * (1.0 - 0.04 * max(0.0, (-p.y) / 0.185))  # slightly softer front plane
        z = p.z
        # Subtle cute tiny upturned chibi button nose at front center (x~0, y<0, z~-0.048)
        if y < -0.10:
            dn = math.sqrt((x / 0.022) ** 2 + ((z + 0.042) / 0.018) ** 2)
            if dn < 1.0:
                bump = 0.014 * (1.0 - dn * dn) ** 1.5
                y -= bump
        return Vector((x, y, z))

    add_quad_sphere(bm, HEAD_CENTER, (0.202, 0.186, 0.184), subdiv=4, mat_idx=0, deform_fn=chibi_head_deform)

    # Cute little rounded chibi ears on left & right sides (embedded cleanly into head sides)
    for sx in (-1.0, 1.0):
        ear_rot = Euler((0.0, 0.0, sx * -0.25), "XYZ").to_matrix()
        add_quad_sphere(bm, HEAD_CENTER + Vector((sx * 0.198, 0.008, -0.028)),
                        (0.026, 0.032, 0.042), subdiv=2, mat_idx=0, rot_mat=ear_rot)

    def face_uv_fn(mesh, uv_layer):
        # Front hemisphere (y < 0) maps directly to [0.06..0.94] matching T_PinkPigGirl_Face_BaseColor;
        # Back hemisphere (y >= 0) maps cleanly to top-edge skin margin so zero cheek blush bleeds to back!
        for poly in mesh.polygons:
            center_y = sum(mesh.vertices[vi].co.y for vi in poly.vertices) / len(poly.vertices)
            is_front = center_y < HEAD_CENTER.y + 0.01
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co - HEAD_CENTER
                if is_front:
                    uu = 0.50 + (v.x / 0.225) * 0.42
                    vv = 0.50 + (v.z / 0.210) * 0.42
                else:
                    # Clean neutral skin patch near top border
                    uu = 0.08 + (v.x / 0.24 + 0.5) * 0.16
                    vv = 0.84 + (v.z / 0.24 + 0.5) * 0.12
                uv_layer.data[li].uv = (min(0.99, max(0.01, uu)), min(0.99, max(0.01, vv)))

    head_ob = finalize_mesh_obj("Head_Face", bm, mat_list, uv_mode="custom", uv_fn=face_uv_fn, collection=col)

    # ---- Eyes, Lashes, Eyebrows & Cheerful Open Smile Mouth ------------------
    bm_f = bmesh.new()
    # Big glossy expressive eyes embedded cleanly on front face surface (curvature-matched!)
    eye_face_indices = []
    for sx in (-1.0, 1.0):
        # Bigger, rounder adorable anime-chibi eyes!
        ex = sx * 0.076
        ey = -0.156
        ez = 0.986
        # Tilt slightly outward following chibi head curve
        erot = Euler((0.06, 0.0, sx * -0.32), "XYZ").to_matrix()
        _, efaces = add_quad_sphere(bm_f, Vector((ex, ey, ez)), (0.052, 0.028, 0.058),
                                    subdiv=3, mat_idx=1, rot_mat=erot)
        eye_face_indices.append((sx, Vector((ex, ey, ez)), erot, efaces))

        # Crisp curved 3D upper eyelashes hugging the top of each eye with cute outer wing!
        lash_pts = [
            Vector((ex - sx * 0.042, ey - 0.022, ez + 0.030)),
            Vector((ex - sx * 0.014, ey - 0.030, ez + 0.055)),
            Vector((ex + sx * 0.020, ey - 0.026, ez + 0.054)),
            Vector((ex + sx * 0.050, ey - 0.014, ez + 0.032)),
            Vector((ex + sx * 0.060, ey - 0.006, ez + 0.038)),
        ]
        add_tapered_strand(bm_f, lash_pts,
                           [0.005, 0.009, 0.010, 0.008, 0.004],
                           [0.005, 0.008, 0.008, 0.006, 0.003], n_seg=8, mat_idx=2)

        # Cute arched pink-brown eyebrows above the eyes
        brow_pts = [
            Vector((ex - sx * 0.032, ey - 0.014, ez + 0.076)),
            Vector((ex,              ey - 0.018, ez + 0.084)),
            Vector((ex + sx * 0.034, ey - 0.008, ez + 0.074)),
        ]
        add_tapered_strand(bm_f, brow_pts,
                           [0.0050, 0.0065, 0.0045],
                           [0.0045, 0.0055, 0.0040], n_seg=8, mat_idx=3)

    # Cheerful Open D-shaped Smile Mouth (tucked cleanly flush with front face so Side view is spotless!)
    m_cen = Vector((0.0, -0.155, 0.902))

    def mouth_d_shape(p):
        z = p.z
        if z > 0.0:
            z = z * 0.35
        return Vector((p.x, p.y, z))

    add_quad_sphere(bm_f, m_cen, (0.036, 0.014, 0.025), subdiv=2, mat_idx=4, deform_fn=mouth_d_shape)
    # Cute coral-pink tongue inside lower half of smile
    add_quad_sphere(bm_f, m_cen + Vector((0.0, -0.004, -0.008)), (0.024, 0.011, 0.013),
                    subdiv=2, mat_idx=5)
    # Crisp little white upper teeth bar at top of open smile
    add_quad_sphere(bm_f, m_cen + Vector((0.0, -0.005, +0.006)), (0.026, 0.009, 0.0055),
                    subdiv=2, mat_idx=6)

    def facial_uv_fn(mesh, uv_layer):
        # Project Eye faces cleanly onto T_PinkPigGirl_Eye_BaseColor using each eye's local frame!
        eye_centers = [(-1.0, Vector((-0.076, -0.156, 0.986)), Euler((0.06, 0.0, +0.32), "XYZ").to_matrix().inverted()),
                       (+1.0, Vector((+0.076, -0.156, 0.986)), Euler((0.06, 0.0, -0.32), "XYZ").to_matrix().inverted())]
        eye_slot = next((i for i, m in enumerate(mesh.materials) if m and m.name == "M_Eye"), -1)
        for poly in mesh.polygons:
            if poly.material_index == eye_slot:
                c = sum((mesh.vertices[vi].co for vi in poly.vertices), Vector()) / len(poly.vertices)
                sx, ec, inv_r = eye_centers[0] if c.x < 0 else eye_centers[1]
                for li in poly.loop_indices:
                    v = inv_r @ (mesh.vertices[mesh.loops[li].vertex_index].co - ec)
                    uu = 0.50 + (v.x / 0.052) * 0.44
                    vv = 0.50 + (v.z / 0.058) * 0.44
                    uv_layer.data[li].uv = (min(0.98, max(0.02, uu)), min(0.98, max(0.02, vv)))
            else:
                for li in poly.loop_indices:
                    v = mesh.vertices[mesh.loops[li].vertex_index].co
                    uv_layer.data[li].uv = (min(0.95, max(0.05, 0.5 + v.x * 2.0)),
                                            min(0.95, max(0.05, 0.5 + (v.z - 0.95) * 2.0)))

    face_feat_ob = finalize_mesh_obj("Eyes_And_Features", bm_f, mat_list, uv_mode="custom",
                                     uv_fn=facial_uv_fn, collection=col)
    return head_ob, face_feat_ob


def build_hair_and_braids(mats, col):
    """Build bright glossy pink hair dome, layered soft front bangs, side locks, and TWO LONG BRAIDED PIGTAILS."""
    mat_list = [mats["M_Hair"], mats["M_RedBow"], mats["M_RufflePink"]]

    # ---- A. Main Hair Cap + Soft Front Bangs + Back Strands (rigid to Head) ----
    bm = bmesh.new()

    def hair_cap_deform(p):
        # Slightly fuller at back & sides, cleanly recessed behind front face so zero z-fighting!
        ang = math.atan2(p.x, -p.y)  # 0 at front (-Y), ±pi at back (+Y)
        z_n = p.z / 0.210
        # Smooth steep transition into head cavity on lower front face (never skims coplanar with Head_Face!)
        front_mask = max(0.0, math.cos(ang)) ** 2.2
        if z_n < 0.42 and front_mask > 0.18:
            t_in = min(1.0, (0.42 - z_n) / 0.35)
            push_in = front_mask * t_in * 0.175
            p = Vector((p.x * (1.0 - push_in * 0.65), p.y + push_in, p.z))
        # Subtle sculpted vertical hair-lock grooves around back & crown
        flute = 1.0 + 0.025 * math.cos(ang * 14.0) * (1.0 - front_mask * 0.85)
        return Vector((p.x * flute, p.y * flute, p.z))

    add_quad_sphere(bm, HEAD_CENTER + Vector((0.0, 0.018, 0.022)),
                    (0.228, 0.214, 0.208), subdiv=4, mat_idx=0, deform_fn=hair_cap_deform)

    # Extra plump back hair volume lobes (matching Row 2 3/4 Back & Top Hair views!)
    for sx in (-1.0, 1.0):
        add_quad_sphere(bm, HEAD_CENTER + Vector((sx * 0.088, 0.120, -0.025)),
                        (0.115, 0.095, 0.135), subdiv=3, mat_idx=0)
    # Center back nape hair cushion
    add_quad_sphere(bm, HEAD_CENTER + Vector((0.0, 0.138, -0.055)),
                    (0.110, 0.085, 0.115), subdiv=3, mat_idx=0)

    # Soft Lush Overlapping Front Bangs (5 fuller sculpted curved locks framing forehead cleanly!)
    bang_specs = [
        # Center cute heart-tapered bang lock
        ([Vector((0.000, -0.040, 1.198)),
          Vector((0.000, -0.155, 1.162)),
          Vector((0.004, -0.208, 1.100)),
          Vector((0.008, -0.205, 1.052)),
          Vector((0.002, -0.194, 1.024))],
         [0.064, 0.062, 0.052, 0.034, 0.012],
         [0.028, 0.028, 0.026, 0.018, 0.008]),
        # Inner-Left bang
        ([Vector((0.052, -0.035, 1.192)),
          Vector((0.070, -0.145, 1.154)),
          Vector((0.084, -0.192, 1.094)),
          Vector((0.090, -0.186, 1.050)),
          Vector((0.078, -0.176, 1.024))],
         [0.058, 0.056, 0.048, 0.030, 0.012],
         [0.028, 0.026, 0.024, 0.018, 0.008]),
        # Inner-Right bang
        ([Vector((-0.052, -0.035, 1.192)),
          Vector((-0.070, -0.145, 1.154)),
          Vector((-0.084, -0.192, 1.094)),
          Vector((-0.090, -0.186, 1.050)),
          Vector((-0.078, -0.176, 1.024))],
         [0.058, 0.056, 0.048, 0.030, 0.012],
         [0.028, 0.026, 0.024, 0.018, 0.008]),
        # Outer-Left temple bang
        ([Vector((0.098, -0.020, 1.180)),
          Vector((0.148, -0.105, 1.128)),
          Vector((0.174, -0.135, 1.060)),
          Vector((0.180, -0.118, 0.990)),
          Vector((0.168, -0.095, 0.935))],
         [0.052, 0.050, 0.042, 0.030, 0.014],
         [0.026, 0.026, 0.024, 0.018, 0.010]),
        # Outer-Right temple bang
        ([Vector((-0.098, -0.020, 1.180)),
          Vector((-0.148, -0.105, 1.128)),
          Vector((-0.174, -0.135, 1.060)),
          Vector((-0.180, -0.118, 0.990)),
          Vector((-0.168, -0.095, 0.935))],
         [0.052, 0.050, 0.042, 0.030, 0.014],
         [0.026, 0.026, 0.024, 0.018, 0.010]),
    ]
    for pts, rxs, rys in bang_specs:
        add_tapered_strand(bm, pts, rxs, rys, n_seg=10, mat_idx=0)

    # Cute side-cheek framing locks curving softly inward around cheeks
    for sx in (-1.0, 1.0):
        pts = [
            Vector((sx * 0.165, -0.025, 1.080)),
            Vector((sx * 0.204, -0.055, 1.005)),
            Vector((sx * 0.205, -0.068, 0.925)),
            Vector((sx * 0.176, -0.078, 0.865)),
            Vector((sx * 0.155, -0.072, 0.835)),
        ]
        add_tapered_strand(bm, pts, [0.034, 0.034, 0.028, 0.020, 0.009],
                           [0.024, 0.024, 0.022, 0.016, 0.008], n_seg=10, mat_idx=0)

    hair_main_ob = finalize_mesh_obj("Hair_Main", bm, mat_list, uv_mode="smart", collection=col)

    # ---- B. Two Long Thick Woven Braided Pigtails (Skinned to Braid_01..03.L/R!) ----
    bm_b = bmesh.new()
    braid_spines = {}
    for sx, sname in ((+1.0, "L"), (-1.0, "R")):
        # Thick lush braids draping down behind puff sleeves, well clear of hands in close-ups!
        spine = [
            Vector((sx * 0.162, 0.068, 0.935)),  # Top gather behind ear
            Vector((sx * 0.205, 0.078, 0.855)),
            Vector((sx * 0.228, 0.084, 0.770)),
            Vector((sx * 0.238, 0.086, 0.685)),
            Vector((sx * 0.244, 0.084, 0.605)),
            Vector((sx * 0.252, 0.078, 0.535)),  # Ribbon tie position
        ]
        braid_spines[sname] = spine

        # Build 14 tightly overlapping plump alternating plait links (thick woven braid look!)
        n_links = 14
        for k in range(n_links):
            t = k / (n_links - 1)
            seg_f = t * (len(spine) - 1)
            si = min(len(spine) - 2, int(seg_f))
            sf = seg_f - si
            p = spine[si].lerp(spine[si + 1], sf)
            alt = 1.0 if (k % 2 == 0) else -1.0
            scale = 1.0 - 0.22 * t
            lat_off = Vector((sx * alt * 0.014 * scale, alt * 0.006 * scale, 0.0))
            link_rot = Euler((alt * 0.16, sx * alt * 0.52, 0.0), "XYZ").to_matrix()
            add_quad_sphere(bm_b, p + lat_off,
                            (0.036 * scale, 0.032 * scale, 0.044 * scale),
                            subdiv=2, mat_idx=0, rot_mat=link_rot)

        # Cute pink/red ribbon bow tying the bottom of the braid!
        tie_pos = spine[-1] + Vector((0.0, -0.018, -0.008))
        bow_rot = Euler((0.1, 0.0, sx * -0.45), "XYZ").to_matrix()
        add_ribbon_bow(bm_b, tie_pos, bow_rot, scale=0.82, mat_idx=1, with_tails=True)
        # Ribbon wrap ring around braid tie
        add_quad_sphere(bm_b, spine[-1], (0.028, 0.026, 0.014), subdiv=2, mat_idx=1)

        # Cute plump curled hair tuft tail below the ribbon tie!
        tip_pts = [
            spine[-1] + Vector((0.0, 0.0, -0.005)),
            spine[-1] + Vector((sx * 0.018, -0.008, -0.042)),
            spine[-1] + Vector((sx * 0.045, -0.016, -0.072)),
            spine[-1] + Vector((sx * 0.062, -0.012, -0.056)),
        ]
        add_tapered_strand(bm_b, tip_pts, [0.024, 0.032, 0.024, 0.009],
                           [0.022, 0.028, 0.020, 0.008], n_seg=10, mat_idx=0)

    hair_braids_ob = finalize_mesh_obj("Hair_Braids", bm_b, mat_list, uv_mode="smart", collection=col)
    return hair_main_ob, hair_braids_ob, braid_spines


def build_piggy_bonnet(mats, col):
    """Build the adorable white Piggy Bonnet/Beret Cap with pink ruffled trim,
    sculpted piggy snout, nostrils, button eyes, rosy blush, and cute floppy ears!
    """
    mat_list = [mats["M_PiggyBonnet"], mats["M_RufflePink"], mats["M_PiggyPink"],
                mats["M_PiggyDark"], mats["M_BlouseWhite"], mats["M_RedBow"]]

    bm = bmesh.new()
    # Hat local frame perched jauntily on crown of head, tilted gently back ~9 deg so piggy face shines!
    hat_origin = HEAD_CENTER + Vector((0.0, 0.018, 0.145))
    hat_rot = Euler((math.radians(-9.0), 0.0, 0.0), "XYZ").to_matrix()

    def to_hat(v):
        return hat_origin + (hat_rot @ Vector(v))

    # 1. Plump Cream-White Bonnet / Beret Dome
    def bonnet_deform(p):
        # Slightly puffed beret crown with soft gathered tuck at bottom
        z = p.z
        if z < -0.02:
            t = (-z - 0.02) / 0.11
            shrink = 1.0 - 0.14 * min(1.0, t)
            return Vector((p.x * shrink, p.y * shrink, z * 0.82))
        # Slight puffiness on upper crown
        return Vector((p.x * 1.03, p.y * 1.03, z))

    add_quad_sphere(bm, hat_origin, (0.228, 0.214, 0.132), subdiv=4, mat_idx=0,
                    rot_mat=hat_rot, deform_fn=bonnet_deform)

    # 2. Continuous Pink-and-White Ruffled Scalloped Lace Rim wrapping the entire bonnet edge!
    n_waves = 32
    n_pts = 96
    # Build ruffled frill as a continuous closed undulating torus-ribbon around rim (mat 1 pink + mat 4 white)
    for layer_idx, (r_rad, z_off, wave_amp, tube_rx, tube_rz, mat_i) in enumerate([
        (0.226, -0.056, 0.014, 0.022, 0.018, 1),  # Outer pink ruffled trim
        (0.214, -0.044, 0.010, 0.020, 0.016, 4),  # Inner white lace frill trim (offset >12mm -> zero zfight!)
    ]):
        rings = []
        n_seg = 8
        for i in range(n_pts):
            ang = 2.0 * math.pi * i / n_pts
            w = math.sin(ang * n_waves)
            cx = math.cos(ang) * (r_rad + wave_amp * 0.65 * w)
            cy = math.sin(ang) * (r_rad * 0.94 + wave_amp * 0.65 * w)
            cz = z_off + wave_amp * 0.85 * math.cos(ang * n_waves)
            c_loc = Vector((cx, cy, cz))
            rad_dir = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
            up_dir = Vector((0.0, 0.0, 1.0))
            ring = []
            for j in range(n_seg):
                pa = 2.0 * math.pi * j / n_seg
                pt_loc = c_loc + rad_dir * (math.cos(pa) * tube_rx) + up_dir * (math.sin(pa) * tube_rz)
                ring.append(to_hat(pt_loc))
            rings.append(ring)
        # Connect closed ring loop cleanly
        grid = [[bm.verts.new(p) for p in r] for r in rings]
        new_fs = []
        for i in range(n_pts):
            inext = (i + 1) % n_pts
            for j in range(n_seg):
                jnext = (j + 1) % n_seg
                f = bm.faces.new((grid[i][j], grid[i][jnext], grid[inext][jnext], grid[inext][j]))
                f.material_index = mat_i
                f.smooth = True
                new_fs.append(f)
        bmesh.ops.recalc_face_normals(bm, faces=new_fs)

    # 3. Sculpted Cute Piggy Face prominently perched on upper-front of Bonnet (readable from Front, 3/4, & Top!)
    snout_loc = Vector((0.0, -0.148, 0.088))
    snout_rot = hat_rot @ Euler((math.radians(24.0), 0.0, 0.0), "XYZ").to_matrix()
    add_quad_sphere(bm, to_hat(snout_loc), (0.056, 0.032, 0.040), subdiv=3, mat_idx=2, rot_mat=snout_rot)

    # Two cute dark nostrils on piggy snout
    for sx in (-1.0, 1.0):
        nos_pos = to_hat(snout_loc) + snout_rot @ Vector((sx * 0.019, -0.027, 0.002))
        add_quad_sphere(bm, nos_pos, (0.009, 0.009, 0.014), subdiv=2, mat_idx=3, rot_mat=snout_rot)

    # Two glossy dark button piggy eyes + cute white sparkle dots + pink blush spots flanking snout
    for sx in (-1.0, 1.0):
        eye_pos = to_hat(Vector((sx * 0.088, -0.135, 0.095)))
        add_quad_sphere(bm, eye_pos, (0.018, 0.018, 0.018), subdiv=2, mat_idx=3, rot_mat=hat_rot)
        dot_pos = to_hat(Vector((sx * 0.083, -0.148, 0.104)))
        add_quad_sphere(bm, dot_pos, (0.006, 0.006, 0.006), subdiv=1, mat_idx=4, rot_mat=hat_rot)
        blush_pos = to_hat(Vector((sx * 0.118, -0.130, 0.068)))
        add_quad_sphere(bm, blush_pos, (0.024, 0.014, 0.015), subdiv=2, mat_idx=2, rot_mat=hat_rot)

    # 4. Adorable Plump Floppy Piggy Ears on upper-left & upper-right of the bonnet!
    for sx in (-1.0, 1.0):
        ear_base = to_hat(Vector((sx * 0.168, -0.025, 0.090)))
        ear_rot = hat_rot @ Euler((math.radians(24.0), sx * math.radians(-35.0), sx * math.radians(-18.0)), "XYZ").to_matrix()

        def pig_ear_deform(p):
            t = (p.z + 0.065) / 0.13
            w = 1.0 - 0.52 * max(0.0, t - 0.35)
            cup = -0.014 * (t ** 2)
            return Vector((p.x * w, p.y + cup, p.z))

        # White outer piggy ear
        add_quad_sphere(bm, ear_base, (0.050, 0.025, 0.065), subdiv=2, mat_idx=0,
                        rot_mat=ear_rot, deform_fn=pig_ear_deform)
        # Pink inner piggy ear lining
        add_quad_sphere(bm, ear_base + ear_rot @ Vector((0.0, -0.015, -0.002)),
                        (0.032, 0.015, 0.044), subdiv=2, mat_idx=2,
                        rot_mat=ear_rot, deform_fn=pig_ear_deform)

    # Cute little pink-red ribbon bow accents at front-top & left/right bonnet sides (matches Top view!)
    add_ribbon_bow(bm, to_hat(Vector((0.0, -0.175, 0.040))),
                   hat_rot @ Euler((math.radians(52.0), 0.0, 0.0), "XYZ").to_matrix(),
                   scale=0.68, mat_idx=5, with_tails=False)
    for sx in (-1.0, 1.0):
        add_ribbon_bow(bm, to_hat(Vector((sx * 0.210, -0.040, -0.010))),
                       hat_rot @ Euler((0.0, sx * math.radians(-20.0), sx * math.radians(-78.0)), "XYZ").to_matrix(),
                       scale=0.72, mat_idx=5, with_tails=False)

    bonnet_ob = finalize_mesh_obj("Hat_PiggyBonnet", bm, mat_list, uv_mode="smart", collection=col)
    return bonnet_ob


def build_body_and_legs(mats, col):
    """Build chibi neck, core torso, and cute legs (grounded smoothly into boots)."""
    mat_list = [mats["M_Skin"]]
    bm = bmesh.new()

    # Neck + inner torso core (well clear inside blouse so zero z-fighting, solid under collar!)
    torso_stations = [
        (0.415, 0.092, 0.078),  # Pelvis base (cleanly inside skirt)
        (0.485, 0.104, 0.086),  # Hips
        (0.555, 0.088, 0.074),  # Waist
        (0.665, 0.098, 0.080),  # Chest
        (0.755, 0.082, 0.068),  # Upper shoulders
        (0.785, 0.052, 0.048),  # Neck base
        (0.835, 0.046, 0.044),  # Mid neck
        (0.885, 0.048, 0.046),  # Inside head base
    ]
    n_seg = 16
    rings = []
    for z, rx, ry in torso_stations:
        rings.append([Vector((math.cos(2 * math.pi * j / n_seg) * rx,
                              math.sin(2 * math.pi * j / n_seg) * ry, z)) for j in range(n_seg)])
    add_loft_tube(bm, rings, cap_start=True, cap_end=True, mat_idx=0)

    # Cute chubby chibi Left & Right legs (overlapping pelvis at top and socks/boots at bottom)
    for sx in (-1.0, 1.0):
        lx = sx * 0.082
        leg_stations = [
            (0.115, 0.040, 0.042, 0.000),  # Inside boot ankle
            (0.175, 0.042, 0.044, -0.002), # Sock cuff level
            (0.240, 0.046, 0.047, -0.005), # Chubby chibi calf/knee
            (0.315, 0.052, 0.052, -0.002), # Upper knee / lower thigh
            (0.400, 0.058, 0.058, 0.000),  # Thigh
            (0.465, 0.056, 0.056, 0.000),  # Hip socket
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
    """Build white puff-sleeve blouse, Peter Pan collar, red bow tie, and back corset ribbon."""
    mat_list = [mats["M_BlouseWhite"], mats["M_RedBow"], mats["M_StrapPink"]]
    bm = bmesh.new()

    # 1. White Blouse Bodice (cleanly proud of inner skin torso by >12mm)
    n_seg = 20
    bodice_stations = [
        (0.525, 0.118, 0.098),
        (0.585, 0.115, 0.096),
        (0.655, 0.125, 0.104),
        (0.725, 0.124, 0.100),
        (0.772, 0.102, 0.084),
        (0.790, 0.064, 0.058),
    ]
    rings = []
    for z, rx, ry in bodice_stations:
        rings.append([Vector((math.cos(2 * math.pi * j / n_seg) * rx,
                              math.sin(2 * math.pi * j / n_seg) * ry, z)) for j in range(n_seg)])
    add_loft_tube(bm, rings, cap_start=True, cap_end=True, mat_idx=0)

    # 2. Cute White Peter Pan Collar petals framing the neckline
    for sx in (-1.0, 1.0):
        crot = Euler((math.radians(24.0), sx * math.radians(-18.0), sx * math.radians(-22.0)), "XYZ").to_matrix()
        add_quad_sphere(bm, Vector((sx * 0.058, -0.055, 0.772)),
                        (0.056, 0.044, 0.016), subdiv=2, mat_idx=0, rot_mat=crot)
        # Back collar curve
        brot = Euler((math.radians(-22.0), sx * math.radians(-15.0), sx * math.radians(25.0)), "XYZ").to_matrix()
        add_quad_sphere(bm, Vector((sx * 0.055, 0.052, 0.772)),
                        (0.054, 0.042, 0.016), subdiv=2, mat_idx=0, rot_mat=brot)

    # 3. Big Cute White Puff Sleeves (Left & Right) with soft gather flutes & pink elastic cuffs!
    for sx in (-1.0, 1.0):
        puff_cen = Vector((sx * 0.172, -0.002, 0.695))
        puff_rot = Euler((0.0, sx * math.radians(-24.0), 0.0), "XYZ").to_matrix()

        def puff_deform(p):
            ang = math.atan2(p.y, p.x)
            pleat = 1.0 + 0.045 * math.cos(ang * 10.0)
            return Vector((p.x * pleat, p.y * pleat, p.z))

        add_quad_sphere(bm, puff_cen, (0.078, 0.072, 0.074), subdiv=3, mat_idx=0,
                        rot_mat=puff_rot, deform_fn=puff_deform)

        # Cute elastic gathered cuff ring at lower sleeve where peach forearm emerges!
        cuff_cen = Vector((sx * 0.205, -0.003, 0.640))
        cuff_rot = Euler((0.0, sx * math.radians(-42.0), 0.0), "XYZ").to_matrix()
        add_quad_sphere(bm, cuff_cen, (0.048, 0.046, 0.022), subdiv=2, mat_idx=0, rot_mat=cuff_rot)
        # Delicate pink trim band right at sleeve cuff edge
        add_quad_sphere(bm, cuff_cen + Vector((sx * 0.012, -0.001, -0.012)),
                        (0.044, 0.043, 0.012), subdiv=2, mat_idx=2, rot_mat=cuff_rot)

    # 4. Crisp Red Collar Bow Tie at front neck!
    add_ribbon_bow(bm, Vector((0.0, -0.108, 0.752)),
                   Euler((math.radians(12.0), 0.0, 0.0), "XYZ").to_matrix(),
                   scale=1.18, mat_idx=1, with_tails=True)

    # 5. Cute Red Corset Lacing & Back Waist Ribbon Bow (matching Row 2 3/4 Back view!)
    back_bow_rot = Euler((math.radians(-8.0), 0.0, math.pi), "XYZ").to_matrix()
    add_ribbon_bow(bm, Vector((0.0, 0.108, 0.605)), back_bow_rot, scale=0.95, mat_idx=1, with_tails=True)
    # Crisscross red lacing strips up center back of blouse
    for z_lace in (0.635, 0.675, 0.715):
        for sx in (-1.0, 1.0):
            pts = [
                Vector((-sx * 0.026, 0.105, z_lace - 0.015)),
                Vector((0.0,         0.112, z_lace)),
                Vector((+sx * 0.026, 0.105, z_lace + 0.015)),
            ]
            add_tapered_strand(bm, pts, [0.006, 0.006, 0.006], [0.004, 0.004, 0.004], n_seg=6, mat_idx=1)

    blouse_ob = finalize_mesh_obj("Outfit_Blouse", bm, mat_list, uv_mode="smart", collection=col)
    return blouse_ob


def build_apron_dress_and_ruffles(mats, col):
    """Build flared pink pinafore apron skirt (with analytical UV for the cute Piggy Face Emblem!),
    pink apron bib & shoulder straps, and white scalloped ruffled petticoat hem!
    """
    mat_list = [mats["M_ApronPink"], mats["M_BlouseWhite"], mats["M_StrapPink"]]

    # ---- A. Flared Pink Pinafore Skirt (dedicated analytical UV for piggy emblem!) ----
    bm = bmesh.new()
    n_seg = 36
    # Outer skirt surface + clean inner thickness shell (8mm thick -> manifold, zero zfight!)
    skirt_profile = [
        # (z, rx, ry, pleat_amp)
        (0.562, 0.130, 0.112, 0.003),
        (0.510, 0.148, 0.130, 0.006),
        (0.440, 0.175, 0.156, 0.010),
        (0.370, 0.198, 0.178, 0.013),
        (0.305, 0.214, 0.194, 0.015),  # Skirt hem
    ]
    # Build closed thick-walled bell skirt: outer rings top->bottom, then inner rings bottom->top!
    rings = []
    # Outer wall (top to bottom)
    for z, rx, ry, pa in skirt_profile:
        ring = []
        for j in range(n_seg):
            # Parameterize so j=0 is Back (+Y), j=n_seg//2 is Front (-Y) for clean seam at back!
            ang = 2.0 * math.pi * j / n_seg  # 0 at +Y, pi at -Y
            pleat = pa * math.cos(ang * 12.0)
            # Keep front piggy-emblem area (near ang=pi) smoother so emblem reads super clearly!
            front_flat = math.exp(-((ang - math.pi) / 0.55) ** 2)
            pleat *= (1.0 - 0.72 * front_flat)
            x = math.sin(ang) * (rx + pleat)
            y = math.cos(ang) * (ry + pleat)
            ring.append(Vector((x, y, z)))
        rings.append(ring)

    # Bottom lip + inner wall (bottom back up to waist, inset by 14mm so zero zfight!)
    for z, rx, ry, pa in reversed(skirt_profile):
        ring = []
        inset = 0.014 if z < 0.50 else 0.018
        z_in = z + (0.004 if z < 0.32 else -0.002)
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            x = math.sin(ang) * (rx - inset)
            y = math.cos(ang) * (ry - inset)
            ring.append(Vector((x, y, z_in)))
        rings.append(ring)

    # Connect rings in a closed torus loop (so zero boundary edges, 100% watertight!)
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
        # Map outer skirt cleanly so Front (-Y) is U=0.50, Hem (Z=0.305) is V=0.04, Waist (Z=0.562) is V=0.96!
        for poly in mesh.polygons:
            # Check if outer wall vs inner wall via radial normal dot
            c = sum((mesh.vertices[vi].co for vi in poly.vertices), Vector()) / len(poly.vertices)
            rad = Vector((c.x, c.y, 0.0))
            is_outer = poly.normal.dot(rad) >= 0.0
            # Handle seam wrap at back (+Y, ang=0/2pi)
            angs = []
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                # ang in [0, 2pi], where ang=pi is Front (-Y) -> U=0.50!
                a = math.atan2(v.x, v.y)  # 0 at +Y, +pi/-pi at -Y
                if a < 0:
                    a += 2.0 * math.pi
                angs.append(a)
            # Fix seam wrap if face straddles 0 / 2pi
            span = max(angs) - min(angs)
            for idx_l, li in enumerate(poly.loop_indices):
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                a = angs[idx_l]
                if span > math.pi and a < math.pi:
                    a += 2.0 * math.pi
                if is_outer:
                    uu = min(0.99, max(0.01, a / (2.0 * math.pi)))
                    vv = min(0.96, max(0.04, (v.z - 0.305) / (0.562 - 0.305) * 0.92 + 0.04))
                else:
                    # Inner lining maps cleanly to solid pink top-corner strip (no piggy emblem inside!)
                    uu = 0.05 + (a / (2.0 * math.pi)) * 0.12
                    vv = 0.78 + (v.z - 0.305) / (0.562 - 0.305) * 0.16
                uv_layer.data[li].uv = (min(0.99, max(0.01, uu)), min(0.99, max(0.01, vv)))

    apron_skirt_ob = finalize_mesh_obj("Outfit_ApronSkirt", bm, mat_list, uv_mode="custom",
                                       uv_fn=skirt_uv_fn, collection=col)

    # ---- B. Apron Bib, Shoulder Straps & White Ruffled Petticoat Hem ---------
    bm_d = bmesh.new()

    # White scalloped ruffled petticoat hem peeking cleanly BELOW pink skirt (Z = 0.258..0.320)
    n_ruff = 36
    n_rpts = 72
    r_rings = []
    for i in range(n_rpts):
        ang = 2.0 * math.pi * i / n_rpts
        w = math.sin(ang * 18.0)
        rx = 0.214 + 0.016 * w
        ry = 0.194 + 0.016 * w
        zc = 0.282 + 0.010 * math.cos(ang * 18.0)
        c_pt = Vector((math.sin(ang) * rx, math.cos(ang) * ry, zc))
        rad_d = Vector((math.sin(ang), math.cos(ang), 0.0)).normalized()
        up_d = Vector((0.0, 0.0, 1.0))
        ring = [c_pt + rad_d * (math.cos(2 * math.pi * j / 8) * 0.024)
                + up_d * (math.sin(2 * math.pi * j / 8) * 0.022) for j in range(8)]
        r_rings.append(ring)
    rgrid = [[bm_d.verts.new(p) for p in r] for r in r_rings]
    rfs = []
    for i in range(n_rpts):
        inext = (i + 1) % n_rpts
        for j in range(8):
            jnext = (j + 1) % 8
            f = bm_d.faces.new((rgrid[i][j], rgrid[i][jnext], rgrid[inext][jnext], rgrid[inext][j]))
            f.material_index = 1
            f.smooth = True
            rfs.append(f)
    bmesh.ops.recalc_face_normals(bm_d, faces=rfs)

    # Pink Pinafore Front Bib (cleanly sitting 10mm proud of white blouse front!)
    bib_rot = Euler((math.radians(-6.0), 0.0, 0.0), "XYZ").to_matrix()
    add_quad_sphere(bm_d, Vector((0.0, -0.108, 0.648)), (0.078, 0.018, 0.088),
                    subdiv=2, mat_idx=2, rot_mat=bib_rot)
    # White ruffled trim flanking left & right edges of pink bib
    for sx in (-1.0, 1.0):
        pts = [
            Vector((sx * 0.072, -0.104, 0.562)),
            Vector((sx * 0.082, -0.106, 0.635)),
            Vector((sx * 0.080, -0.098, 0.715)),
            Vector((sx * 0.078, -0.068, 0.770)),
        ]
        add_tapered_strand(bm_d, pts, [0.014, 0.016, 0.015, 0.012],
                           [0.010, 0.012, 0.012, 0.010], n_seg=8, mat_idx=1)

    # Pink Pinafore Shoulder Straps arching neatly over shoulders from front bib to back waist!
    for sx in (-1.0, 1.0):
        strap_pts = [
            Vector((sx * 0.064, -0.106, 0.565)),
            Vector((sx * 0.070, -0.108, 0.665)),
            Vector((sx * 0.074, -0.085, 0.755)),
            Vector((sx * 0.082, -0.015, 0.794)),  # Top of shoulder
            Vector((sx * 0.078, +0.068, 0.760)),
            Vector((sx * 0.066, +0.104, 0.665)),
            Vector((sx * 0.056, +0.106, 0.565)),
        ]
        add_tapered_strand(bm_d, strap_pts,
                           [0.017, 0.017, 0.017, 0.018, 0.017, 0.017, 0.017],
                           [0.008, 0.008, 0.008, 0.009, 0.008, 0.008, 0.008], n_seg=8, mat_idx=2)

    apron_trim_ob = finalize_mesh_obj("Outfit_ApronTrim", bm_d, mat_list, uv_mode="smart", collection=col)
    return apron_skirt_ob, apron_trim_ob


def build_belt_and_pouches(mats, col):
    """Build chestnut brown leather waist belt and TWO adorable brown leather hip satchel pouches
    with rounded flaps and gold-brass buckles (clearly visible in Front, 3/4, Side, Back!).
    """
    mat_list = [mats["M_Leather"], mats["M_GoldBrass"]]
    bm = bmesh.new()

    # 1. Leather Waist Belt wrapping waist (Z=0.550, cleanly proud of skirt waist!)
    n_b = 32
    b_rings = []
    for i in range(n_b):
        ang = 2.0 * math.pi * i / n_b
        cx = math.sin(ang) * 0.138
        cy = math.cos(ang) * 0.120
        c_pt = Vector((cx, cy, 0.550))
        rad = Vector((math.sin(ang), math.cos(ang), 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))
        ring = [c_pt + rad * (math.cos(2 * math.pi * j / 8) * 0.012)
                + up * (math.sin(2 * math.pi * j / 8) * 0.019) for j in range(8)]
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

    # Small brass buckle at front center of belt
    add_quad_sphere(bm, Vector((0.0, -0.128, 0.550)), (0.018, 0.010, 0.018), subdiv=2, mat_idx=1)

    # 2. Left & Right Brown Leather Hip Satchel Pouches!
    for sx in (-1.0, 1.0):
        # Mounted on belt at hip side, flaring gently with skirt contour
        p_cen = Vector((sx * 0.168, -0.025, 0.482))
        p_rot = Euler((math.radians(6.0), sx * math.radians(-18.0), sx * math.radians(16.0)), "XYZ").to_matrix()

        # Connecting belt loop strap from waist belt to pouch
        add_quad_sphere(bm, Vector((sx * 0.146, -0.018, 0.535)), (0.016, 0.016, 0.028),
                        subdiv=1, mat_idx=0, rot_mat=p_rot)
        # Plump rounded leather pouch body
        add_quad_sphere(bm, p_cen, (0.032, 0.048, 0.050), subdiv=2, mat_idx=0, rot_mat=p_rot)
        # Overlapping rounded pouch flap on outer face (offset outward >8mm -> zero zfight!)
        flap_pos = p_cen + p_rot @ Vector((sx * 0.014, 0.0, 0.020))
        add_quad_sphere(bm, flap_pos, (0.024, 0.050, 0.032), subdiv=2, mat_idx=0, rot_mat=p_rot)
        # Shiny gold-brass clasp button on pouch flap
        clasp_pos = p_cen + p_rot @ Vector((sx * 0.034, 0.0, 0.002))
        add_quad_sphere(bm, clasp_pos, (0.010, 0.012, 0.012), subdiv=2, mat_idx=1, rot_mat=p_rot)

    pouches_ob = finalize_mesh_obj("Outfit_Pouches", bm, mat_list, uv_mode="smart", collection=col)
    return pouches_ob


def build_boots_and_socks(mats, col):
    """Build chunky cute brown leather boots (grounded flat at Z=0.000!) and puffy white sock cuffs."""
    mat_list = [mats["M_Leather"], mats["M_BootSole"], mats["M_BlouseWhite"], mats["M_GoldBrass"]]
    bm = bmesh.new()

    for sx in (-1.0, 1.0):
        bx = sx * 0.084

        # 1. Flat-grounded Dark Brown Boot Sole (exact flat bottom at Z = 0.000!)
        n_s = 20
        sole_rings = []
        for z, sc in [(0.000, 0.96), (0.012, 1.02), (0.028, 1.00), (0.036, 0.92)]:
            ring = []
            for j in range(n_s):
                ang = 2.0 * math.pi * j / n_s
                # Wider rounded toe toward -Y, snug heel toward +Y
                y_raw = math.sin(ang)
                x_raw = math.cos(ang)
                if y_raw < 0:
                    rx = 0.058 * sc
                    ry = 0.105 * sc
                else:
                    rx = 0.048 * sc
                    ry = 0.068 * sc
                ring.append(Vector((bx + x_raw * rx, y_raw * ry - 0.014, z)))
            sole_rings.append(ring)
        add_loft_tube(bm, sole_rings, cap_start=True, cap_end=True, mat_idx=1)

        # 2. Plump Chestnut Brown Boot Toe Box & Vamp
        add_quad_sphere(bm, Vector((bx, -0.056, 0.054)), (0.056, 0.062, 0.042), subdiv=3, mat_idx=0)

        # 3. Boot Ankle Shaft rising from sole up to Z=0.142
        shaft_rings = []
        for z, rx, ry, yoff in [
            (0.024, 0.050, 0.064, 0.000),
            (0.065, 0.048, 0.056, -0.004),
            (0.110, 0.048, 0.050, -0.002),
            (0.145, 0.052, 0.054, -0.002),
        ]:
            shaft_rings.append([Vector((bx + math.cos(2 * math.pi * j / 16) * rx,
                                        yoff + math.sin(2 * math.pi * j / 16) * ry, z)) for j in range(16)])
        add_loft_tube(bm, shaft_rings, cap_start=True, cap_end=True, mat_idx=0)

        # Cute rolled boot top leather cuff
        cuff_rings = []
        for i in range(20):
            ang = 2.0 * math.pi * i / 20
            c_pt = Vector((bx + math.cos(ang) * 0.052, -0.002 + math.sin(ang) * 0.054, 0.142))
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

        # Cute brass eyelet studs / strap detail on boot front
        for zl in (0.088, 0.112):
            add_quad_sphere(bm, Vector((bx, -0.056, zl)), (0.018, 0.008, 0.007), subdiv=1, mat_idx=3)

        # 4. Puffy Folded White Sock Cuff right above the boot (Z = 0.145..0.210)!
        sock_rings = []
        for z, rx, ry in [
            (0.138, 0.048, 0.050),
            (0.162, 0.058, 0.060),
            (0.188, 0.060, 0.062),
            (0.208, 0.052, 0.054),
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

    # Core spine chain
    add_bone("Root",  (0.0, 0.0, 0.0),    (0.0, -0.12, 0.0),   parent=None,   connect=False, deform=False)
    add_bone("Hips",  (0.0, 0.0, 0.485),  (0.0, 0.0, 0.560),   parent="Root", connect=False, deform=True)
    add_bone("Spine", (0.0, 0.0, 0.560),  (0.0, 0.0, 0.650),   parent="Hips", connect=True,  deform=True)
    add_bone("Chest", (0.0, 0.0, 0.650),  (0.0, 0.0, 0.775),   parent="Spine", connect=True, deform=True)
    add_bone("Neck",  (0.0, 0.0, 0.775),  (0.0, 0.0, 0.855),   parent="Chest", connect=True, deform=True)
    add_bone("Head",  (0.0, 0.0, 0.855),  (0.0, 0.0, 1.200),   parent="Neck",  connect=True, deform=True)

    # Skirt helper bones (4 directional flaps parented to Hips for lively skirt bounce!)
    add_bone("Skirt_F", (0.0, -0.115, 0.545), (0.0, -0.190, 0.305), parent="Hips", deform=True)
    add_bone("Skirt_B", (0.0, +0.115, 0.545), (0.0, +0.190, 0.305), parent="Hips", deform=True)
    add_bone("Skirt_L", (+0.125, 0.0, 0.545), (+0.205, 0.0, 0.305), parent="Hips", deform=True)
    add_bone("Skirt_R", (-0.125, 0.0, 0.545), (-0.205, 0.0, 0.305), parent="Hips", deform=True)

    # Symmetric Left (+1) and Right (-1) limbs, braids, and 5 FINGERS PER HAND!
    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        # Braided pigtail chain (3 bones per braid for smooth follow-through)
        sp = braid_spines[suf]
        add_bone(f"Braid_01.{suf}", sp[0], sp[2], parent="Head", connect=False, deform=True)
        add_bone(f"Braid_02.{suf}", sp[2], sp[4], parent=f"Braid_01.{suf}", connect=True, deform=True)
        add_bone(f"Braid_03.{suf}", sp[4], sp[5] + Vector((sx * 0.04, -0.01, -0.07)),
                 parent=f"Braid_02.{suf}", connect=True, deform=True)

        # Legs
        lx = sx * 0.084
        add_bone(f"Thigh.{suf}", (lx, 0.0, 0.455),    (lx, -0.008, 0.285), parent="Hips", connect=False, deform=True)
        add_bone(f"Shin.{suf}",  (lx, -0.008, 0.285), (lx, 0.0, 0.115),    parent=f"Thigh.{suf}", connect=True, deform=True)
        add_bone(f"Foot.{suf}",  (lx, 0.0, 0.115),    (lx, -0.075, 0.032), parent=f"Shin.{suf}",  connect=True, deform=True)
        add_bone(f"Toe.{suf}",   (lx, -0.075, 0.032), (lx, -0.118, 0.032), parent=f"Foot.{suf}",  connect=True, deform=True)

        # Arms
        sh_head = Vector((sx * 0.055, 0.0, 0.725))
        sh_tail = Vector((sx * SHOULDER_X, 0.0, SHOULDER_Z))
        el_pos = ELBOW_POS_L if sx > 0 else mirror_vec_x(ELBOW_POS_L)
        wr_pos = WRIST_POS_L if sx > 0 else mirror_vec_x(WRIST_POS_L)
        hfwd = HAND_FWD_L if sx > 0 else mirror_vec_x(HAND_FWD_L)
        hand_tail = wr_pos + hfwd * 0.048

        add_bone(f"Shoulder.{suf}", sh_head, sh_tail, parent="Chest", connect=False, deform=True)
        add_bone(f"UpperArm.{suf}", sh_tail, el_pos,  parent=f"Shoulder.{suf}", connect=True, deform=True)
        add_bone(f"Forearm.{suf}",  el_pos,  wr_pos,  parent=f"UpperArm.{suf}", connect=True, deform=True)
        add_bone(f"Hand.{suf}",     wr_pos,  hand_tail, parent=f"Forearm.{suf}", connect=True, deform=True)

        # 5 DEDICATED FINGER CHAINS (2 segments each = 10 bones per hand = 20 finger bones total!)
        for fname in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            p0, p1, p2 = finger_joints[suf][fname]
            add_bone(f"{fname}_01.{suf}", p0, p1, parent=f"Hand.{suf}", connect=False, deform=True)
            add_bone(f"{fname}_02.{suf}", p1, p2, parent=f"{fname}_01.{suf}", connect=True, deform=True)

    # Set consistent roll for clean symmetrical rotations
    bpy.ops.armature.select_all(action="SELECT")
    bpy.ops.armature.calculate_roll(type="GLOBAL_POS_Z")
    bpy.ops.object.mode_set(mode="OBJECT")

    # Set all pose bones to QUATERNION rotation mode (game-ready standard)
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
    """Assign normalized top-4 weights per vertex cleanly."""
    vgs = {}
    for vi, wmap in v_weights_dict.items():
        # Filter tiny weights, keep at most 4 largest, normalize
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
    bones = arm_ob.data.bones

    def b_seg(name):
        b = bones[name]
        return b.head_local.copy(), b.tail_local.copy()

    # 1. Rigid Head parts -> 100% Head (zero stretching on face, eyes, hair cap, piggy bonnet!)
    for key in ("head", "features", "hair_main", "bonnet"):
        _weight_rigid(obs[key], arm_ob, "Head")

    # 2. Hair Braids -> smooth Head -> Braid_01 -> Braid_02 -> Braid_03 per side!
    ob_b = obs["hair_braids"]
    _add_armature_mod_and_parent(ob_b, arm_ob)
    w_b = {}
    for v in ob_b.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0.0 else "R"
        # Smooth Z-blending along braid chain
        z = p.z
        if z > 0.89:
            t = min(1.0, max(0.0, (0.94 - z) / 0.06))
            w_b[v.index] = {"Head": 1.0 - t * 0.6, f"Braid_01.{suf}": t * 0.6}
        elif z > 0.74:
            t = min(1.0, max(0.0, (0.89 - z) / 0.15))
            w_b[v.index] = {f"Braid_01.{suf}": 1.0 - t * 0.5, f"Braid_02.{suf}": t * 0.5}
        elif z > 0.58:
            t = min(1.0, max(0.0, (0.74 - z) / 0.16))
            w_b[v.index] = {f"Braid_01.{suf}": max(0.0, 0.5 - t * 0.5),
                            f"Braid_02.{suf}": 0.5 + (0.5 - abs(t - 0.5)),
                            f"Braid_03.{suf}": t * 0.5}
        else:
            t = min(1.0, max(0.0, (0.58 - z) / 0.10))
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
        if z < 0.435 and abs(p.x) > 0.025:
            # Leg weighting: Thigh -> Shin -> Foot
            if z > 0.305:
                t = min(1.0, max(0.0, (z - 0.39) / 0.06))
                w_body[v.index] = {f"Thigh.{suf}": 1.0 - 0.5 * t, "Hips": 0.5 * t}
            elif z > 0.255:
                t = (z - 0.255) / 0.050
                w_body[v.index] = {f"Thigh.{suf}": t, f"Shin.{suf}": 1.0 - t}
            elif z > 0.145:
                w_body[v.index] = {f"Shin.{suf}": 1.0}
            else:
                t = min(1.0, max(0.0, (z - 0.115) / 0.030))
                w_body[v.index] = {f"Shin.{suf}": t, f"Foot.{suf}": 1.0 - t}
        else:
            # Spine/Neck smooth weights
            if z < 0.535:
                w_body[v.index] = {"Hips": 1.0}
            elif z < 0.625:
                t = (z - 0.535) / 0.090
                w_body[v.index] = {"Hips": 1.0 - t, "Spine": t}
            elif z < 0.745:
                t = (z - 0.625) / 0.120
                w_body[v.index] = {"Spine": 1.0 - t, "Chest": t}
            elif z < 0.815:
                t = (z - 0.745) / 0.070
                w_body[v.index] = {"Chest": 1.0 - t, "Neck": t}
            elif z < 0.865:
                t = (z - 0.815) / 0.050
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

        # Projection along hand forward axis from wrist
        u_hand = (p - wr).dot(hfwd)

        if u_hand < -0.012:
            # Forearm / UpperArm smooth blend around elbow
            t_f, _ = _pt_seg_param(p, el, wr)
            dist_el = (p - el).dot((wr - el).normalized())
            if dist_el < 0.0:
                # Above elbow -> UpperArm / Forearm blend
                blend = min(1.0, max(0.0, (-dist_el) / 0.032))
                w_arm[v.index] = {f"UpperArm.{suf}": 0.5 + 0.5 * blend, f"Forearm.{suf}": 0.5 - 0.5 * blend}
            elif dist_el < 0.025:
                blend = dist_el / 0.025
                w_arm[v.index] = {f"UpperArm.{suf}": 0.5 * (1.0 - blend), f"Forearm.{suf}": 0.5 + 0.5 * blend}
            else:
                w_arm[v.index] = {f"Forearm.{suf}": 1.0}
        elif u_hand < 0.012:
            # Wrist transition Forearm <-> Hand (check thumb base proximity too!)
            p0_th, p1_th, p2_th = finger_joints[suf]["Thumb"]
            _, d_th = _pt_seg_param(p, p0_th, p2_th)
            if d_th < 0.016 and (p - p0_th).dot((p1_th - p0_th).normalized()) > 0.004:
                w_arm[v.index] = {f"Hand.{suf}": 0.55, f"Thumb_01.{suf}": 0.45}
            else:
                t_w = (u_hand + 0.012) / 0.024
                w_arm[v.index] = {f"Forearm.{suf}": 1.0 - t_w, f"Hand.{suf}": t_w}
        else:
            # Palm or one of the 5 fingers! Find the SINGLE closest finger capsule!
            best_f = None
            best_d = 1e9
            best_s = 0.0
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
                # Check if point actually projects past knuckle into the finger
                fdir = (p1 - p0).normalized()
                proj_past = (p - p0).dot(fdir)
                if proj_past > -0.005 and d_min < best_d:
                    best_d = d_min
                    best_f = fn
                    best_s = s_pos
                    best_proj = proj_past

            # Decide palm vs dedicated finger bone weighting!
            if best_f is not None and best_d < 0.016 and best_proj > -0.002:
                # Smooth Hand -> Finger_01 -> Finger_02 ONLY on this single finger (ZERO cross-finger bleed!)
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

    # 5. Outfit Blouse (Spine/Chest + Puff Sleeves follow Shoulder/UpperArm smoothly!)
    ob_bl = obs["blouse"]
    _add_armature_mod_and_parent(ob_bl, arm_ob)
    w_bl = {}
    for v in ob_bl.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0.0 else "R"
        ax = abs(p.x)
        if ax > 0.112 and p.z > 0.595:
            # Puff sleeve region -> smooth Chest -> Shoulder -> UpperArm blend
            t_sh = min(1.0, max(0.0, (ax - 0.112) / 0.048))
            t_arm = min(1.0, max(0.0, (ax - 0.150) / 0.055))
            w_bl[v.index] = {"Chest": max(0.0, 1.0 - t_sh),
                             f"Shoulder.{suf}": max(0.0, t_sh * (1.0 - t_arm)),
                             f"UpperArm.{suf}": t_arm}
        else:
            if p.z < 0.605:
                t = min(1.0, max(0.0, (p.z - 0.535) / 0.070))
                w_bl[v.index] = {"Hips": 1.0 - t, "Spine": t}
            elif p.z < 0.695:
                t = (p.z - 0.605) / 0.090
                w_bl[v.index] = {"Spine": 1.0 - t, "Chest": t}
            else:
                w_bl[v.index] = {"Chest": 1.0}
    _set_vertex_weights(ob_bl, w_bl)

    # 6. Apron Skirt + White Ruffled Trim (Hips + directional Skirt_F/B/L/R for lively flare!)
    for key in ("apron_skirt", "apron_trim"):
        ob_s = obs[key]
        _add_armature_mod_and_parent(ob_s, arm_ob)
        w_s = {}
        for v in ob_s.data.vertices:
            p = v.co
            if p.z > 0.560:
                # Apron bib / shoulder straps
                if p.z < 0.635:
                    t = (p.z - 0.560) / 0.075
                    w_s[v.index] = {"Spine": 1.0 - t, "Chest": t}
                else:
                    w_s[v.index] = {"Chest": 1.0}
            else:
                # Skirt & ruffle hem: blend Hips -> directional Skirt bones toward hem
                hem_t = min(1.0, max(0.0, (0.555 - p.z) / 0.255))
                ang = math.atan2(p.x, -p.y)  # 0 Front, pi Back, +pi/2 Left, -pi/2 Right
                wf = max(0.0, math.cos(ang)) ** 2
                wb = max(0.0, -math.cos(ang)) ** 2
                wl = max(0.0, math.sin(ang)) ** 2
                wr = max(0.0, -math.sin(ang)) ** 2
                wsum = wf + wb + wl + wr + 1e-6
                # Pick top 2 directional skirt bones + Hips (<= 3 influences!)
                dirs = sorted([("Skirt_F", wf / wsum), ("Skirt_B", wb / wsum),
                               ("Skirt_L", wl / wsum), ("Skirt_R", wr / wsum)], key=lambda x: -x[1])[:2]
                ds = sum(d[1] for d in dirs)
                wm = {"Hips": 1.0 - 0.72 * hem_t}
                for dn, dv in dirs:
                    wm[dn] = 0.72 * hem_t * (dv / (ds + 1e-6))
                w_s[v.index] = wm
        _set_vertex_weights(ob_s, w_s)

    # 7. Waist Belt & Hip Pouches -> crisp Hips (with subtle Spine at very top) so pouches stay firm!
    _weight_rigid(obs["pouches"], arm_ob, "Hips")

    # 8. Boots & White Sock Cuffs -> clean Shin / Foot / Toe weighting!
    ob_bt = obs["boots"]
    _add_armature_mod_and_parent(ob_bt, arm_ob)
    w_bt = {}
    for v in ob_bt.data.vertices:
        p = v.co
        suf = "L" if p.x >= 0.0 else "R"
        if p.z > 0.145:
            w_bt[v.index] = {f"Shin.{suf}": 1.0}
        elif p.z > 0.105:
            t = (p.z - 0.105) / 0.040
            w_bt[v.index] = {f"Shin.{suf}": t, f"Foot.{suf}": 1.0 - t}
        elif p.y < -0.072:
            t = min(1.0, max(0.0, (-p.y - 0.072) / 0.032))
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
    """Write smooth quaternion (and optional location) keyframes directly into a Blender 5.3 channelbag.
    Never writes scale keyframes (game engine rule)!
    """
    if quats is not None:
        # Ensure quaternion sign continuity across frames (no antipodal flip!)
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
                kp.interpolation = "LINEAR"  # Dense per-frame C-infinity analytic curves -> zero overshoot!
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
    """Convert a desired world-space delta Euler rotation (X,Y,Z rad) into the bone's local pose quaternion!
    Super intuitive & rock-solid regardless of bone roll!
    """
    b = arm_ob.data.bones[bone_name]
    r_rest = b.matrix_local.to_3x3()
    r_world = Euler(world_euler_xyz, "XYZ").to_matrix()
    r_local = r_rest.transposed() @ r_world @ r_rest
    return r_local.to_quaternion()


def _world_delta_to_bone_local_loc(arm_ob, bone_name, world_vec):
    """Convert a world-space translation delta into a bone's local pose location."""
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
    frames_idle = list(range(1, 62))  # 1..61 inclusive, f1 == f61
    P = 60.0

    def idle_phase(f):
        return 2.0 * math.pi * (f - 1) / P

    # Subtle breathing hips settle + spine/chest breath + cute head bob & braid/finger sway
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
                            (-0.045 * math.sin(idle_phase(f) - 0.6), 0.045 * math.sin(idle_phase(f)), 0.035 * math.cos(idle_phase(f))))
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
        # Subtle staggered breathing sway on ALL 5 FINGERS of both hands!
        for fi, fn in enumerate(finger_names):
            ph_off = fi * 0.35
            _key_pose_curves(cb_idle, f"{fn}_01.{suf}", frames_idle,
                             quats=[Euler((0.08 + 0.07 * math.sin(idle_phase(f) - ph_off), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in frames_idle])
            _key_pose_curves(cb_idle, f"{fn}_02.{suf}", frames_idle,
                             quats=[Euler((0.06 + 0.06 * math.sin(idle_phase(f) - ph_off - 0.4), 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in frames_idle])
        # Delayed-phase braided pigtail gentle sway
        for bi, amp in ((1, 0.05), (2, 0.08), (3, 0.11)):
            _key_pose_curves(cb_idle, f"Braid_0{bi}.{suf}", frames_idle,
                             quats=[_world_delta_to_bone_local_quat(arm_ob, f"Braid_0{bi}.{suf}",
                                    (amp * 0.6 * math.sin(idle_phase(f) - bi * 0.5),
                                     sx * amp * math.cos(idle_phase(f) - bi * 0.5), 0.0))
                                    for f in frames_idle])
    # Subtle skirt breathing flutter
    for sk, axis_mul in (("Skirt_F", (1, 0)), ("Skirt_B", (-1, 0)), ("Skirt_L", (0, -1)), ("Skirt_R", (0, 1))):
        _key_pose_curves(cb_idle, sk, frames_idle,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, sk,
                                (axis_mul[0] * 0.035 * math.sin(idle_phase(f) * 2.0 - 0.4),
                                 axis_mul[1] * 0.035 * math.sin(idle_phase(f) * 2.0 - 0.4), 0.0))
                                for f in frames_idle])

    actions_info.append((act_idle, slot_idle, 1, 61))

    # ---- CLIP 2: Wave (48-frame cycle: frames 1..49, 1.6s at 30 FPS) ---------
    # Cheerful right-hand wave! Right arm raised high, wrist rocks happily, all 5 fingers
    # spread & ripple gently, head tilts sweetly, left hand rests cutely, braids sway!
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
                            (-0.04 + 0.04 * math.sin(wp(f) * 2.0), -0.14 + 0.06 * math.sin(wp(f)), -0.08))
                            for f in frames_wave])

    # RIGHT ARM (on -X side): raised HIGH & cheerfully up beside her face, waving happily!
    # Right-hand rule: R_y(+theta) maps (-1, 0, 0) -> (-cos, 0, +sin), lifting -X arm UP toward +Z!
    _key_pose_curves(cb_wave, "Shoulder.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Shoulder.R",
                            (0.05, +0.26 + 0.05 * math.sin(wp(f)), 0.0))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "UpperArm.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "UpperArm.R",
                            (-0.22, +1.28 + 0.16 * math.sin(wp(f) * 2.0), +0.18))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "Forearm.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Forearm.R",
                            (-0.12, +0.62 + 0.38 * math.sin(wp(f) * 2.0 - 0.3), +0.18))
                            for f in frames_wave])
    _key_pose_curves(cb_wave, "Hand.R", frames_wave,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hand.R",
                            (0.05, 0.28 * math.sin(wp(f) * 2.0 - 0.6), -0.15))
                            for f in frames_wave])

    # Waving Right Hand 5-finger cheerful spread & playful ripple curl!
    for fi, fn in enumerate(finger_names):
        splay = (fi - 2.0) * 0.045
        _key_pose_curves(cb_wave, f"{fn}_01.R", frames_wave,
                         quats=[Euler((-0.06 + 0.10 * math.sin(wp(f) * 2.0 - fi * 0.25), 0.0, splay), "XYZ").to_quaternion()
                                for f in frames_wave])
        _key_pose_curves(cb_wave, f"{fn}_02.R", frames_wave,
                         quats=[Euler((0.04 + 0.10 * math.sin(wp(f) * 2.0 - fi * 0.25 - 0.3), 0.0, 0.0), "XYZ").to_quaternion()
                                for f in frames_wave])

    # Left arm rests cutely outward with soft rhythm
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

    # Braids & Skirt follow-through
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
    # Joyful rhythmic double-bounce & cheerful sway! Knees flex smoothly while feet
    # stay planted, hips & skirt bounce playfully, both arms & all 10 fingers bounce happily!
    act_hb, slot_hb, cb_hb = _create_slotted_action(arm_ob, "HappyBounce")
    frames_hb = list(range(1, 50))
    Ph = 48.0

    def hp(f):
        # Phase offset avoids zero-velocity turnaround sitting right on loop seam frame 1
        return 2.0 * math.pi * (f - 1) / Ph + 0.45

    # Double bounce on Z (2 bounces per cycle = cos(2*hp)), single left-right cheerful sway (sin(hp))
    def bounce_val(f):
        # Smooth [0..1] bounce: 0 at crouch, 1 at peak
        return 0.5 - 0.5 * math.cos(hp(f) * 2.0)

    _key_pose_curves(cb_hb, "Hips", frames_hb,
                     quats=[_world_delta_to_bone_local_quat(arm_ob, "Hips",
                            (0.05 * (1.0 - bounce_val(f)), 0.09 * math.sin(hp(f)), 0.14 * math.sin(hp(f))))
                            for f in frames_hb],
                     locs=[_world_delta_to_bone_local_loc(arm_ob, "Hips",
                           (0.018 * math.sin(hp(f)), 0.0, -0.028 * (1.0 - bounce_val(f)) + 0.012 * bounce_val(f)))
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
                            (-0.08 * bounce_val(f) + 0.05, 0.14 * math.sin(hp(f) - 0.4), -0.10 * math.sin(hp(f))))
                            for f in frames_hb])

    # Legs flex slightly on crouch so bounce looks grounded and lively!
    for sx, suf in ((+1.0, "L"), (-1.0, "R")):
        _key_pose_curves(cb_hb, f"Thigh.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Thigh.{suf}",
                                (0.24 * (1.0 - bounce_val(f)), -0.05 * math.sin(hp(f)), 0.0))
                                for f in frames_hb])
        _key_pose_curves(cb_hb, f"Shin.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Shin.{suf}",
                                (-0.42 * (1.0 - bounce_val(f)), 0.0, 0.0))
                                for f in frames_hb])
        _key_pose_curves(cb_hb, f"Foot.{suf}", frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, f"Foot.{suf}",
                                (0.18 * (1.0 - bounce_val(f)), 0.0, 0.0))
                                for f in frames_hb])

        # Cheerful swinging/bouncing arms! (Left +X lifts with -Y rot, Right -X lifts with +Y rot!)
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
        # All 5 fingers open joyfully on peak bounce and curl slightly on down-beat!
        for fi, fn in enumerate(finger_names):
            _key_pose_curves(cb_hb, f"{fn}_01.{suf}", frames_hb,
                             quats=[Euler((0.22 * (1.0 - bounce_val(f)) - 0.06, 0.0, (fi - 2.0) * 0.03 * bounce_val(f)), "XYZ").to_quaternion()
                                    for f in frames_hb])
            _key_pose_curves(cb_hb, f"{fn}_02.{suf}", frames_hb,
                             quats=[Euler((0.20 * (1.0 - bounce_val(f)) - 0.04, 0.0, 0.0), "XYZ").to_quaternion()
                                    for f in frames_hb])

        # Lively bouncing braids with delayed phase!
        for bi, amp in ((1, 0.14), (2, 0.22), (3, 0.28)):
            _key_pose_curves(cb_hb, f"Braid_0{bi}.{suf}", frames_hb,
                             quats=[_world_delta_to_bone_local_quat(arm_ob, f"Braid_0{bi}.{suf}",
                                    (amp * 0.45 * math.sin(hp(f) * 2.0 - bi * 0.55),
                                     sx * (0.14 + amp * math.sin(hp(f) * 2.0 - bi * 0.55)), 0.0))
                                    for f in frames_hb])

    # Joyful flaring skirt bounce!
    for sk, am in (("Skirt_F", (-1, 0)), ("Skirt_B", (1, 0)), ("Skirt_L", (0, 1)), ("Skirt_R", (0, -1))):
        _key_pose_curves(cb_hb, sk, frames_hb,
                         quats=[_world_delta_to_bone_local_quat(arm_ob, sk,
                                (am[0] * 0.14 * math.sin(hp(f) * 2.0 - 0.5),
                                 am[1] * 0.14 * math.sin(hp(f) * 2.0 - 0.5), 0.0))
                                for f in frames_hb])

    actions_info.append((act_hb, slot_hb, 1, 49))

    # Push all 3 actions onto dedicated muted NLA tracks so glTF exports EVERY clip cleanly!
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

    # Set Idle as default active action and ensure clean rest-aligned frame 1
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
# 9. TINY BITMAP LABELER + CONTACT SHEET COMPOSITOR (Pure Numpy, zero PIL!)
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


def draw_label(img_arr, text, x0, y0, scale=3, fg=(1.0, 1.0, 1.0), bg=(0.20, 0.11, 0.16)):
    """Stamp a crisp pill label onto HxWx4 numpy array (row 0 = top)."""
    text = text.upper()
    pad_x, pad_y = 10, 6
    tw = len(text) * 6 * scale
    th = 7 * scale
    h, w, _ = img_arr.shape
    bx0, by0 = max(0, x0 - pad_x), max(0, y0 - pad_y)
    bx1, by1 = min(w, x0 + tw + pad_x), min(h, y0 + th + pad_y)
    img_arr[by0:by1, bx0:bx1, :3] = img_arr[by0:by1, bx0:bx1, :3] * 0.22 + np.array(bg, dtype=np.float32) * 0.78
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
# 10. STUDIO RENDERING (Turnaround, 5-Finger Hands Close-up, Animation Preview)
# ==============================================================================
def setup_studio_lighting_and_render(scene):
    """Set up clean bright cute pastel studio lighting with Cycles GPU (RTX 4060 Ti)."""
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
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25

    # Soft warm pastel cream-rose studio world background
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*srgb_to_linear((0.92, 0.87, 0.90)), 1.0)
    bg.inputs["Strength"].default_value = 0.55

    # Clean 3-point studio lights in a separate Studio collection (excluded from GLB export!)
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

    add_area("KeyLight",  (1.6, -2.2, 2.2),  (0.0, 0.0, 0.72), 115.0, 1.8, (1.0, 0.97, 0.94))
    add_area("FillLight", (-2.0, -1.6, 1.4), (0.0, 0.0, 0.65), 48.0,  2.4, (0.93, 0.95, 1.0))
    add_area("RimLight",  (0.2, +2.2, 2.1),  (0.0, 0.0, 0.78), 105.0, 1.6, (1.0, 0.92, 0.96))

    # Subtle pastel studio ground disc
    bm_g = bmesh.new()
    bmesh.ops.create_circle(bm_g, cap_ends=True, cap_tris=False, segments=48, radius=3.5)
    g_mesh = bpy.data.meshes.new("_StudioGround")
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    g_ob = bpy.data.objects.new("_StudioGround", g_mesh)
    g_ob.location = (0.0, 0.0, -0.0005)
    g_mat = make_pbr_mat("_M_StudioFloor", base_color=(0.90, 0.85, 0.88), rough=0.88, specular=0.15)
    g_ob.data.materials.append(g_mat)
    scol.objects.link(g_ob)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 58.0
    cam_ob = bpy.data.objects.new("StudioCam", cam_data)
    scol.objects.link(cam_ob)
    scene.camera = cam_ob
    return scol, cam_ob, g_ob


def aim_camera(cam_ob, loc, target, lens=58.0):
    cam_ob.data.lens = lens
    cam_ob.location = Vector(loc)
    direction = (Vector(target) - cam_ob.location).normalized()
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_all_sheets(arm_ob, finger_joints, scol, cam_ob, g_ob):
    """Render:
      1. renders/PinkPigGirl_Turnaround.png (2x2: Front, 3/4 Front, Left Side, 3/4 Back + Top Hat inset? Clean 2x2!)
      2. renders/PinkPigGirl_Hands5Fingers.png (Close-up Left & Right open hands proving 5 distinct fingers!)
      3. renders/PinkPigGirl_AnimPreview.png (3x4 contact sheet of Idle, Wave, HappyBounce!)
    """
    scene = bpy.context.scene
    tmp_path = os.path.join(RENDER_DIR, "_tmp_shot.png")

    # Put rig in clean REST pose for Turnaround & Hands5Fingers
    arm_ob.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # ---- 1. 2x2 TURNAROUND SHEET (Front, 3/4 Front, Left Side, 3/4 Back) + TOP PIGGY HAT ----
    # Let's render a crisp 3x2 sheet (or 2x2 at 900x900 = 1800x1800 + top-hat detail? Let's do a crisp 2x2
    # 900x900 = 1800x1800 with Front, 3/4 Front, Left Side, 3/4 Back AND a small clean Top-Hat inset OR 3x2!)
    # Actually 2x2 (Front, 3/4 Front, Left Side, 3/4 Back) is classic, super clear, big character size!
    # Let's make 3x2 (Front, 3/4 Front, Left Side | 3/4 Back, Back, Top Piggy Hat) at 720x720 -> 2160x1440!
    # Wait: prompt says "(2x2 or 4-view sheet: Front, 3/4 Front, Side, Back)". Let's do a crisp 2x2 (900x900 = 1800x1800)
    # where the 4 angles are Front, 3/4 Front, Left Side, and 3/4 Back (slightly elevated so Piggy Hat top reads great too)!
    tw, th = 840, 840
    scene.render.resolution_x = tw
    scene.render.resolution_y = th
    target = Vector((0.0, 0.0, 0.67))
    dist = 2.45
    views = [
        ("FRONT",     (0.0, -dist, 0.72),                  target),
        ("3/4 FRONT", (-dist * 0.64, -dist * 0.76, 0.86),  target),
        ("LEFT SIDE", (dist, 0.0, 0.72),                   target),
        ("3/4 BACK",  (dist * 0.60, dist * 0.80, 0.88),    target),
    ]
    tiles = []
    for label, cloc, ctgt in views:
        aim_camera(cam_ob, cloc, ctgt, lens=62.0)
        scene.render.filepath = tmp_path
        bpy.ops.render.render(write_still=True)
        arr = load_png_rgba(tmp_path)
        draw_label(arr, label, 24, 24, scale=3)
        tiles.append(arr)

    sheet = np.zeros((th * 2, tw * 2, 4), dtype=np.float32)
    sheet[0:th, 0:tw] = tiles[0]
    sheet[0:th, tw:tw * 2] = tiles[1]
    sheet[th:th * 2, 0:tw] = tiles[2]
    sheet[th:th * 2, tw:tw * 2] = tiles[3]
    # Crisp divider lines
    sheet[th - 2:th + 2, :, :3] = 0.82
    sheet[:, tw - 2:tw + 2, :3] = 0.82
    save_rgba_png("_Turnaround", sheet, os.path.join(RENDER_DIR, "PinkPigGirl_Turnaround.png"), load_into_blender=False)

    # ---- 2. CLOSE-UP 5-FINGER HANDS VERIFICATION (Left & Right Hands!) -------
    hw, hh = 800, 800
    scene.render.resolution_x = hw
    scene.render.resolution_y = hh
    # Hide ground plane slightly or keep clean backdrop; aim straight at palm/dorsal center of each hand!
    # Left hand center (between wrist and middle fingertip)
    mid_L = WRIST_POS_L.lerp(finger_joints["L"]["Middle"][2], 0.52)
    mid_R = mirror_vec_x(WRIST_POS_L).lerp(finger_joints["R"]["Middle"][2], 0.52)

    # Camera aimed cleanly at each open hand from slightly outer-front so backdrop behind hand is clean!
    cam_pos_L = mid_L + Vector((-0.09, -0.31, -0.04))
    cam_pos_R = mid_R + Vector((+0.09, -0.31, -0.04))

    # Temporarily hide Hair_Braids only during extreme hand-close-up? No, keep character 100% real & intact;
    # the slightly angled outer-front camera frames ALL 5 fingers cleanly against neutral studio background!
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
    save_rgba_png("_Hands5Fingers", hsheet, os.path.join(RENDER_DIR, "PinkPigGirl_Hands5Fingers.png"), load_into_blender=False)

    # ---- 3. ANIMATION PREVIEW CONTACT SHEET (3 clips x 4 key poses!) ---------
    arm_ob.data.pose_position = "POSE"
    aw, ah = 480, 480
    scene.render.resolution_x = aw
    scene.render.resolution_y = ah
    scene.cycles.samples = 32
    aim_camera(cam_ob, (-0.85, -2.35, 0.82), Vector((0.0, 0.0, 0.67)), lens=56.0)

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
    save_rgba_png("_AnimPreview", asheet, os.path.join(RENDER_DIR, "PinkPigGirl_AnimPreview.png"), load_into_blender=False)

    if os.path.exists(tmp_path):
        os.remove(tmp_path)

    # Restore clean Idle action at frame 1 with all unkeyed bones at exact rest!
    _reset_pose()
    ad.action = bpy.data.actions["Idle"]
    ad.action_slot = bpy.data.actions["Idle"].slots[0]
    scene.frame_set(1)
    bpy.context.view_layer.update()


# ==============================================================================
# 11. MAIN PIPELINE
# ==============================================================================
def main():
    # Clean factory startup scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    char_col = bpy.data.collections.new("PinkPigGirl")
    scene.collection.children.link(char_col)

    print("[1/7] Generating painted PBR textures...")
    imgs = generate_textures()
    mats = create_materials(imgs)

    print("[2/7] Building stylized chibi PinkPigGirl geometry (with 5-finger hands)...")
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

    # Pack all textures into .blend and save cleanly BEFORE studio render objects are added
    # (or remove studio objects after rendering, then save)
    print("[6/7] Rendering Turnaround, 5-Finger Hands close-up, and AnimPreview sheets...")
    scol, cam_ob, g_ob = setup_studio_lighting_and_render(scene)
    render_all_sheets(arm_ob, finger_joints, scol, cam_ob, g_ob)

    # Remove temporary studio collection & helper images so PinkPigGirl.blend stays spotless!
    for o in list(scol.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(scol)
    for img_n in ("_Turnaround", "_Hands5Fingers", "_AnimPreview"):
        im = bpy.data.images.get(img_n)
        if im:
            bpy.data.images.remove(im)

    # Pack external textures and save PinkPigGirl.blend
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved: {BLEND_PATH}")

    # Export PinkPigGirl.glb (selected PinkPigGirl meshes + armature, embedded textures, all 3 clips!)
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

    # Summary stats
    total_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs.values())
    max_z = max(max(v.co.z for v in o.data.vertices) for o in obs.values())
    min_z_final = min(min(v.co.z for v in o.data.vertices) for o in obs.values())
    print(f"DONE! Meshes={len(obs)}, TotalTris={total_tris}, Bones={len(arm_ob.data.bones)}, "
          f"Actions={[a.name for a in actions]}, Height={max_z - min_z_final:.3f}m (Z={min_z_final:.4f}..{max_z:.3f})")


if __name__ == "__main__":
    main()
