"""Step 3 (v3 Polish - fast, reuses baked 2K Normal & AO):
Fixes the 5 visual details caught in v2 inspection:
1. Full 360-degree cream ruffled underskirt hem on sides & back (raised ruffle_z curve on Y > -0.05).
2. Crisp side hat brim right above ear (no pink bleeding onto temple hair or ear).
3. Seamless 360-degree pink/cream striped socks matching 02_Pippa_Solo.jpg exact stripe phase.
4. Clean collar/neck transition & tight spherical gold bell/buttons.
5. Seamless warm honey-peach hair tone matching front bangs <-> side locks <-> back hair & pigtails.
"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Pippa")
TEX_DIR = os.path.join(OUT_DIR, "textures")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\e15cb809-3639-4f30-8ad0-9cad1e13a3d4\scratch"
REF_IMG = r"C:\Users\mketc\.gemini\antigravity\brain\e15cb809-3639-4f30-8ad0-9cad1e13a3d4\.user_uploaded\media_1797266765990_10c8254a.jpg"

for rel in [
    os.path.join(SKILLS, "blender-pbr-materials", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import build_pbr_material  # noqa: E402
import qa_check  # noqa: E402

RES = 2048


def srgb_to_lin(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hex_srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def set_cycles_gpu(scene):
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = backend
            except TypeError:
                continue
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                scene.cycles.device = "GPU"
                return
    except Exception:
        pass
    scene.cycles.device = "CPU"


def bake_geom_float_map(ob, socket_name, scale_mul, offset_add, res=RES, margin=16):
    scene = bpy.context.scene
    set_cycles_gpu(scene)
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.bake.use_selected_to_active = False
    scene.render.bake.use_clear = True
    scene.render.bake.margin = margin
    scene.render.bake.margin_type = "EXTEND"

    img = bpy.data.images.new(f"_tmp_{socket_name}", width=res, height=res, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"

    mat = bpy.data.materials.new(f"_tmp_mat_{socket_name}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vmath = nt.nodes.new("ShaderNodeVectorMath")
    vmath.operation = "MULTIPLY_ADD"
    vmath.inputs[1].default_value = (scale_mul, scale_mul, scale_mul)
    vmath.inputs[2].default_value = (offset_add, offset_add, offset_add)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img

    nt.links.new(geom.outputs[socket_name], vmath.inputs[0])
    nt.links.new(vmath.outputs["Vector"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    for n in nt.nodes:
        n.select = False
    tex.select = True
    nt.nodes.active = tex

    orig_mats = [s.material for s in ob.material_slots]
    ob.data.materials.clear()
    ob.data.materials.append(mat)

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="EMIT")

    buf = np.empty(res * res * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(res, res, 4)[:, :, :3].copy()
    decoded = (arr - offset_add) / scale_mul

    ob.data.materials.clear()
    for m in orig_mats:
        ob.data.materials.append(m)
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    return decoded


def dilate_foreground_colors(rgb, fg_mask, iters=26):
    m = fg_mask.copy()
    for _ in range(2):
        e = m.copy()
        e[1:, :] &= m[:-1, :]
        e[:-1, :] &= m[1:, :]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
        m = e
    out = rgb.copy()
    valid = m.copy()
    for _ in range(iters):
        acc = np.zeros_like(out)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
            sv = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
            sr = np.roll(np.roll(out, dy, axis=0), dx, axis=1)
            w = sv.astype(np.float32)
            acc += sr * w[:, :, None]
            cnt += w
        fill = (~valid) & (cnt > 0)
        if not np.any(fill):
            break
        out[fill] = acc[fill] / cnt[fill, None]
        valid[fill] = True
    return out, m


def build_front_depth_buffer(ob, width=640, height=854):
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(ob, dg)
    x_min, x_max = -0.40, 0.40
    z_min, z_max = -0.02, 1.20
    depth = np.full((height, width), 1e6, dtype=np.float32)
    xs = np.linspace(x_min, x_max, width)
    zs = np.linspace(z_min, z_max, height)
    direction = Vector((0.0, 1.0, 0.0))
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            loc, _, _, _ = bvh.ray_cast(Vector((x, -2.0, z)), direction)
            if loc is not None:
                depth[j, i] = loc.y
    return depth, (x_min, x_max, z_min, z_max)


def bilinear_sample(img, u, v):
    h, w = img.shape[:2]
    fx = np.clip(u * (w - 1), 0.0, w - 1.001)
    fy = np.clip(v * (h - 1), 0.0, h - 1.001)
    x0 = fx.astype(np.int32)
    y0 = fy.astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    wx = (fx - x0)[..., None]
    wy = (fy - y0)[..., None]
    return (img[y0, x0] * (1 - wx) + img[y0, x1] * wx) * (1 - wy) + (img[y1, x0] * (1 - wx) + img[y1, x1] * wx) * wy


def save_png(arr, path, colorspace="sRGB"):
    h, w = arr.shape[:2]
    if arr.ndim == 2:
        rgba = np.stack([arr, arr, arr, np.ones((h, w), dtype=np.float32)], axis=-1)
    elif arr.shape[2] == 3:
        rgba = np.concatenate([arr, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    else:
        rgba = arr
    rgba = np.clip(rgba, 0.0, 1.0).astype(np.float32)
    img = bpy.data.images.new(os.path.basename(path), width=w, height=h, alpha=False)
    img.colorspace_settings.name = colorspace
    if colorspace == "sRGB":
        rgba_out = rgba.copy()
        rgba_out[:, :, :3] = srgb_to_lin(rgba[:, :, :3])
    else:
        rgba_out = rgba
    img.pixels.foreach_set(rgba_out.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "Pippa_step2.blend"))
    lo = bpy.data.objects["Pippa"]
    hi = bpy.data.objects["Pippa_High"]
    hi.hide_set(True)
    hi.hide_render = True

    # Reuse clean baked 2K AO
    ao_im = bpy.data.images.load(os.path.join(TEX_DIR, "T_Pippa_AO.png"))
    ao_buf = np.empty(RES * RES * 4, dtype=np.float32)
    ao_im.pixels.foreach_get(ao_buf)
    ao = np.clip(ao_buf.reshape(RES, RES, 4)[:, :, 0].copy(), 0.42, 1.0)
    bpy.data.images.remove(ao_im)

    # Signed-safe Position & Normal GPU bake (~2s)
    pos = bake_geom_float_map(lo, "Position", scale_mul=0.25, offset_add=0.5, res=RES, margin=16)
    wn = bake_geom_float_map(lo, "Normal", scale_mul=0.5, offset_add=0.5, res=RES, margin=16)
    wn = wn / np.maximum(np.linalg.norm(wn, axis=-1, keepdims=True), 1e-6)
    X, Y, Z = pos[:, :, 0], pos[:, :, 1], pos[:, :, 2]
    NX, NY, NZ = wn[:, :, 0], wn[:, :, 1], wn[:, :, 2]

    # Reference image
    ref_im = bpy.data.images.load(REF_IMG)
    rw, rh = ref_im.size
    ref_im.colorspace_settings.name = "Non-Color"
    rbuf = np.empty(rw * rh * 4, dtype=np.float32)
    ref_im.pixels.foreach_get(rbuf)
    ref_srgb = rbuf.reshape(rh, rw, 4)[:, :, :3].copy()
    bpy.data.images.remove(ref_im)

    top_corners = np.concatenate([
        ref_srgb[-30:, :30, :].reshape(-1, 3),
        ref_srgb[-30:, -30:, :].reshape(-1, 3),
    ], axis=0)
    bg_srgb = np.median(top_corners, axis=0)
    fg_mask = np.linalg.norm(ref_srgb - bg_srgb[None, None, :], axis=-1) > 0.055
    fg_mask[:int(0.068 * rh), :] = False
    ref_clean, fg_eroded = dilate_foreground_colors(ref_srgb, fg_mask, iters=26)

    def sample_patch(u0, u1, v0, v1):
        return np.median(ref_srgb[int(v0 * rh):int(v1 * rh), int(u0 * rw):int(u1 * rw), :].reshape(-1, 3), axis=0).astype(np.float32)

    COL_HAT_PINK   = sample_patch(0.45, 0.55, 0.86, 0.89)
    # Match bright creamy honey-peach caramel bangs <-> pigtails seamlessly!
    COL_HAIR       = hex_srgb("#E3A783")
    COL_SKIN       = sample_patch(0.47, 0.53, 0.62, 0.65)
    COL_BLOUSE     = np.clip(sample_patch(0.35, 0.39, 0.50, 0.54) * 1.04, 0.0, 1.0)
    COL_DRESS_PINK = sample_patch(0.43, 0.50, 0.34, 0.41)
    COL_RUFFLE     = COL_BLOUSE.copy()
    COL_LEATHER    = sample_patch(0.61, 0.65, 0.37, 0.41)
    COL_BOOT       = np.clip(sample_patch(0.42, 0.46, 0.11, 0.14) * 1.08, 0.0, 1.0)
    COL_SOLE       = sample_patch(0.42, 0.46, 0.072, 0.082)
    COL_SOCK_PINK  = hex_srgb("#F4B5C2")
    COL_SOCK_CREAM = hex_srgb("#FDF7EE")
    COL_RIBBON     = hex_srgb("#F5A6B7")
    COL_GOLD       = hex_srgb("#F4C858")

    base_col = np.zeros((RES, RES, 3), dtype=np.float32)
    rough = np.full((RES, RES), 0.66, dtype=np.float32)
    metal = np.zeros((RES, RES), dtype=np.float32)

    base_col[:, :] = COL_SKIN
    rough[:, :] = 0.54

    # --- A. BOOTS & SOLES ---
    is_boot = Z < 0.138
    is_sole = Z < 0.024
    is_boot_strap = (Z >= 0.068) & (Z <= 0.095) & is_boot
    is_buckle = (
        (np.abs(X) > 0.097) & (np.abs(X) < 0.118)
        & (Y > -0.056) & (Y < -0.012)
        & (Z >= 0.070) & (Z <= 0.095)
    )
    base_col[is_boot] = COL_BOOT
    rough[is_boot] = 0.44
    base_col[is_boot_strap] = COL_BOOT * 0.90
    rough[is_boot_strap] = 0.42
    base_col[is_sole] = COL_SOLE
    rough[is_sole] = 0.74
    base_col[is_buckle] = COL_GOLD
    rough[is_buckle] = 0.24
    metal[is_buckle] = 0.90

    # --- B. SEAMLESS 360-DEGREE STRIPED SOCKS (Z in [0.138, 0.194]) ---
    # Exact 02_Pippa_Solo.jpg pattern from top to bottom: pink cuff, cream stripe, pink stripe, cream base
    is_sock = (Z >= 0.138) & (Z < 0.194)
    # Soft anti-aliased horizontal stripes!
    is_pink_top = smoothstep(0.178, 0.181, Z)
    is_pink_mid = smoothstep(0.151, 0.154, Z) * (1.0 - smoothstep(0.164, 0.167, Z))
    pink_w = np.clip(is_pink_top + is_pink_mid, 0.0, 1.0)
    sock_col = COL_SOCK_CREAM[None, None, :] * (1.0 - pink_w[:, :, None]) + COL_SOCK_PINK[None, None, :] * pink_w[:, :, None]
    base_col = np.where(is_sock[:, :, None], sock_col, base_col)
    rough = np.where(is_sock, 0.80, rough)

    # --- C. BARE LEGS ---
    is_leg = (Z >= 0.194) & (Z < 0.285) & (np.abs(X) < 0.102) & (Y > -0.095) & (Y < 0.045)
    base_col[is_leg] = COL_SKIN
    rough[is_leg] = 0.54

    # --- D. SKIRT & FULL 360-DEGREE CREAM RUFFLED UNDERSKIRT HEM ---
    r_body = np.sqrt(X * X + (Y + 0.025) ** 2)
    skirt_max_r = 0.118 + np.clip(0.525 - Z, 0.0, 0.30) * 0.40
    in_skirt_body = (Z >= 0.255) & (Z < 0.526) & (r_body <= skirt_max_r + 0.020) & (~is_leg)

    # Sculpted underskirt ruffle sits cleanly below Z=0.305 on front and Z=0.318 on sides/back!
    ruffle_z = 0.304 + 0.014 * smoothstep(-0.08, 0.06, Y)
    is_ruffle = in_skirt_body & (Z < ruffle_z)
    is_pink_skirt = in_skirt_body & (Z >= ruffle_z)

    base_col[is_pink_skirt] = COL_DRESS_PINK
    rough[is_pink_skirt] = 0.74
    base_col[is_ruffle] = COL_RUFFLE
    rough[is_ruffle] = 0.72

    # --- E. UPPER TORSO: CREAM BLOUSE, PUFF SLEEVES, COLLAR & FRONT PINK BIB ---
    z_cuff = 0.540 + (np.abs(X) - 0.122) * 0.68
    is_upper_torso = (Z >= 0.526) & (Z < 0.706) & (np.abs(X) < 0.215) & (Z >= z_cuff)
    base_col[is_upper_torso] = COL_BLOUSE
    rough[is_upper_torso] = 0.72

    is_front_bib = (Y < 0.01) & (Z >= 0.526) & (Z < 0.635) & (np.abs(X) < 0.088)
    is_front_strap = (Y < 0.01) & (Z >= 0.630) & (Z < 0.692) & (np.abs(X) > 0.052) & (np.abs(X) < 0.086)
    base_col[is_front_bib | is_front_strap] = COL_DRESS_PINK
    rough[is_front_bib | is_front_strap] = 0.74

    # Tight gold bell (strictly the sphere itself!)
    d_bell = np.sqrt((X - 0.0) ** 2 + (Y + 0.098) ** 2 + (Z - 0.653) ** 2)
    is_bell = (d_bell < 0.022) & (Y < -0.078) & (Z < 0.672)
    base_col[is_bell] = COL_GOLD
    rough[is_bell] = 0.22
    metal[is_bell] = 0.92

    # Tight gold buttons on bib straps
    d_btn_l = np.sqrt((X - 0.070) ** 2 + (Z - 0.625) ** 2)
    d_btn_r = np.sqrt((X + 0.070) ** 2 + (Z - 0.625) ** 2)
    is_btn = (Y < -0.068) & ((d_btn_l < 0.011) | (d_btn_r < 0.011))
    base_col[is_btn] = COL_GOLD
    rough[is_btn] = 0.24
    metal[is_btn] = 0.90

    # --- F. CROSSBODY LEATHER SATCHEL BAG & DIAGONAL STRAP ---
    arm_inner_x = 0.185 + np.clip(0.53 - Z, 0.0, 0.20) * 0.85
    bag_dx = (X - 0.142) / 0.064
    bag_dy = (Y + 0.068) / 0.088
    bag_dz = (Z - 0.446) / 0.064
    in_bag_ellip = (bag_dx ** 2 + bag_dy ** 2 + bag_dz ** 2) < 1.05
    skirt_r_at_z = 0.100 + np.clip(0.51 - Z, 0.0, 0.20) * 0.36
    is_satchel = in_bag_ellip & (X > 0.088) & (X < arm_inner_x - 0.012) & (r_body > skirt_r_at_z - 0.008)
    base_col[is_satchel] = COL_LEATHER
    rough[is_satchel] = 0.45

    def dist_to_seg(px, pz, x0, z0, x1, z1):
        dx, dz = x1 - x0, z1 - z0
        t = np.clip(((px - x0) * dx + (pz - z0) * dz) / (dx * dx + dz * dz), 0.0, 1.0)
        return np.sqrt((px - (x0 + t * dx)) ** 2 + (pz - (z0 + t * dz)) ** 2)

    dist_fstrap = dist_to_seg(X, Z, -0.078, 0.692, 0.118, 0.468)
    dist_bstrap = dist_to_seg(X, Z, -0.072, 0.692, 0.132, 0.465)

    is_front_strap_bag = (Y < -0.04) & (dist_fstrap < 0.013) & (Z >= 0.455) & (Z <= 0.695)
    is_back_strap_bag = (Y > 0.02) & (dist_bstrap < 0.014) & (Z >= 0.455) & (Z <= 0.695)
    is_shoulder_strap = (X > -0.092) & (X < -0.058) & (Z > 0.678) & (Z < 0.706) & (np.abs(Y) < 0.055)

    is_bag_strap = is_front_strap_bag | is_back_strap_bag | is_shoulder_strap
    base_col[is_bag_strap] = COL_LEATHER
    rough[is_bag_strap] = 0.46

    # --- G. ARMS & HANDS ---
    is_arm = (Z >= 0.345) & (Z < 0.610) & (np.abs(X) > 0.125) & (Z < z_cuff) & (~in_skirt_body) & (~is_satchel)
    base_col[is_arm] = COL_SKIN
    rough[is_arm] = 0.54

    # --- H. NECK, HEAD, HAIR, PIGTAILS, RIBBONS & KNITTED PIGGY BEANIE HAT ---
    is_neck = (Z >= 0.704) & (Z < 0.735) & (r_body < 0.055)
    base_col[is_neck] = COL_SKIN
    rough[is_neck] = 0.54

    # POLISHED hat brim curve: stays strictly above side temples & ears (Z=0.885 at Y=0, 0.838 at back Y=+0.22, 0.958 at front Y=-0.20)
    z_hat_brim = (
        0.898
        - 0.26 * Y
        + 0.012 * np.clip(-Y / 0.20, 0.0, 1.0) * np.clip(1.0 - (X / 0.19) ** 2, 0.0, 1.0)
        - 0.010 * np.clip((X / 0.20) ** 2, 0.0, 1.0)
    )
    is_hat = Z >= z_hat_brim

    is_human_ear = (np.abs(X) > 0.152) & (Y > -0.044) & (Y < 0.038) & (Z >= 0.780) & (Z <= 0.858) & (~is_hat)
    is_pigtail_area = (np.abs(X) > 0.125) & (Y > 0.032) & (Z >= 0.665) & (Z < 0.835) & (~is_hat)
    is_back_hair = (Z >= 0.720) & (~is_hat) & (Y > -0.015) & (~is_human_ear) & (~is_neck)
    is_side_hair = (Z >= 0.720) & (~is_hat) & (np.abs(X) > 0.130) & (Y > -0.135) & (~is_human_ear) & (~is_neck)
    is_bangs = (Z >= 0.885) & (~is_hat) & (Y < -0.05)

    is_hair = is_pigtail_area | is_back_hair | is_side_hair | is_bangs
    base_col[is_hair] = COL_HAIR
    rough[is_hair] = 0.48
    hair_grad = 0.94 + 0.09 * smoothstep(0.70, 0.87, Z)
    base_col[is_hair] = np.clip(base_col[is_hair] * hair_grad[is_hair, None], 0.0, 1.0)

    is_pigtail_bow = (
        (np.abs(X) >= 0.145) & (np.abs(X) <= 0.218)
        & (Y >= 0.048) & (Y <= 0.150)
        & (Z >= 0.758) & (Z <= 0.812)
        & (~is_hat)
    )
    base_col[is_pigtail_bow] = COL_RIBBON
    rough[is_pigtail_bow] = 0.62

    base_col[is_hat] = COL_HAT_PINK
    rough[is_hat] = 0.84
    is_inner_ear = is_hat & (Z > 1.06) & (np.abs(X) > 0.11) & (NZ < -0.20)
    base_col[is_inner_ear] = COL_HAT_PINK * np.array([0.97, 0.89, 0.91], dtype=np.float32)

    # Soft warm pastel AO on 360-degree semantic base
    ao_factor = 0.86 + 0.14 * ao
    warm_tint = np.stack([
        0.99 + 0.01 * ao,
        0.95 + 0.05 * ao,
        0.95 + 0.05 * ao,
    ], axis=-1)
    base_col_shaded = np.clip(base_col * ao_factor[:, :, None] * warm_tint, 0.0, 1.0)

    # Landmark-Calibrated Front Projection
    z_knots = np.array([0.000, 0.138, 0.190, 0.265, 0.308, 0.508, 0.652, 0.722, 0.840, 0.950, 1.036, 1.148, 1.163], dtype=np.float32)
    v_knots = np.array([0.070, 0.175, 0.215, 0.258, 0.295, 0.440, 0.548, 0.600, 0.688, 0.768, 0.832, 0.900, 0.908], dtype=np.float32)
    sx_knots = np.array([0.932, 0.935, 0.940, 0.932, 0.932, 0.945, 0.950, 0.965, 0.972, 0.945, 0.935, 0.925, 0.924], dtype=np.float32)

    ref_v = np.interp(Z, z_knots, v_knots)
    ref_u = 0.500 + X * np.interp(Z, z_knots, sx_knots)
    proj_rgb = bilinear_sample(ref_clean, ref_u, ref_v)

    depth_buf, (dx0, dx1, dz0, dz1) = build_front_depth_buffer(lo, width=640, height=854)
    du = np.clip((X - dx0) / (dx1 - dx0), 0.0, 1.0)
    dv = np.clip((Z - dz0) / (dz1 - dz0), 0.0, 1.0)
    y_front = bilinear_sample(depth_buf[:, :, None], du, dv)[:, :, 0]

    is_unoccluded = (Y <= y_front + 0.014)
    facing_w = smoothstep(-0.20, -0.52, NY)
    in_fg = bilinear_sample(fg_eroded.astype(np.float32)[:, :, None], ref_u, ref_v)[:, :, 0]
    in_fg_w = smoothstep(0.30, 0.85, in_fg)

    proj_weight = facing_w * in_fg_w * is_unoccluded.astype(np.float32)
    # Keep arms, 360-degree striped socks, and neck collar seam pure crisp 3D semantic!
    proj_weight = np.where(is_arm | is_sock | is_neck, 0.0, proj_weight)

    # Glossy anime eyes
    d_eye_l = np.sqrt(((X - 0.077) / 0.042) ** 2 + ((Z - 0.840) / 0.045) ** 2)
    d_eye_r = np.sqrt(((X + 0.077) / 0.042) ** 2 + ((Z - 0.840) / 0.045) ** 2)
    is_eye_gloss = (Y < -0.13) & (NY < -0.55) & ((d_eye_l < 1.0) | (d_eye_r < 1.0))
    rough = np.where(is_eye_gloss, 0.14, rough)

    final_bc = base_col_shaded * (1.0 - proj_weight[:, :, None]) + proj_rgb * proj_weight[:, :, None]

    micro = 0.025 * np.sin(X * 190.0) * np.cos(Z * 190.0) + 0.035 * (1.0 - ao)
    rough = np.clip(rough + micro, 0.12, 0.94)

    bc_path = os.path.join(TEX_DIR, "T_Pippa_BC.png")
    r_path = os.path.join(TEX_DIR, "T_Pippa_R.png")
    m_path = os.path.join(TEX_DIR, "T_Pippa_M.png")
    orm_path = os.path.join(TEX_DIR, "T_Pippa_ORM.png")

    save_png(final_bc, bc_path, colorspace="sRGB")
    save_png(rough, r_path, colorspace="Non-Color")
    save_png(metal, m_path, colorspace="Non-Color")
    save_png(np.stack([ao, rough, metal], axis=-1), orm_path, colorspace="Non-Color")

    mat_rep = build_pbr_material.run(
        name="M_Pippa",
        textures=[bc_path, os.path.join(TEX_DIR, "T_Pippa_N.png"), r_path, m_path, os.path.join(TEX_DIR, "T_Pippa_AO.png")],
        objects=["Pippa"],
    )
    print("@@PBR_MAT@@", json.dumps(mat_rep))

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    mat = bpy.data.materials["M_Pippa"]
    for n in mat.node_tree.nodes:
        if n.type == "NORMAL_MAP":
            n.inputs["Strength"].default_value = 0.78
        elif n.type == "BSDF_PRINCIPLED":
            if "Specular IOR Level" in n.inputs:
                n.inputs["Specular IOR Level"].default_value = 0.40

    qa_rep = qa_check.run(objects=["Pippa"], profile="roblox")
    print("@@QA_STEP3_V3@@", json.dumps(qa_rep))

    out_blend = os.path.join(OUT_DIR, "Pippa_step3.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    # Render quick 4-view verification
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.08
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.96, 0.93, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.82

    for lname, loc, energy, color, sz in [
        ("KeyLight", (1.4, -2.2, 2.0), 145.0, (1.0, 0.97, 0.92), 1.4),
        ("FillLight", (-1.8, -1.5, 1.1), 85.0, (0.96, 0.96, 1.0), 1.6),
        ("RimLight", (0.2, 2.2, 1.9), 100.0, (1.0, 0.95, 0.90), 1.2),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = sz
        lo_l = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo_l)
        lo_l.location = loc
        lo_l.rotation_euler = (Vector((0.0, 0.0, 0.6)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("PreviewCam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("PreviewCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for tag, pos_c, tgt_c in [
        ("color_3q_v3", Vector((1.25, -1.75, 0.68)), Vector((0.0, 0.0, 0.58))),
        ("color_side_v3", Vector((2.15, 0.0, 0.62)), Vector((0.0, 0.0, 0.58))),
        ("color_back_v3", Vector((0.0, 2.15, 0.62)), Vector((0.0, 0.0, 0.58))),
    ]:
        cam.location = pos_c
        cam.rotation_euler = (tgt_c - pos_c).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(SCRATCH, f"{tag}.png")
        bpy.ops.render.render(write_still=True)

    print("@@STEP3_V3_DONE@@")


if __name__ == "__main__":
    main()
