"""Generate high-craft painted PBR PNG textures for chibi FarmerBoy (v2) using numpy + bpy.

Saves all textures to D:/ModelPigHappyPigFarm/chibi_characters/FarmerBoy/textures/.
All BaseColor maps are sRGB; Roughness and Normal maps are saved as linear/data PNGs.
"""
import math
import os
import numpy as np
import bpy


def _save_rgba_png(arr_rgba: np.ndarray, filepath: str, is_data: bool = False):
    """Save an (H, W, 4) float32 array in [0, 1] (origin = bottom-left) as PNG."""
    h, w, _ = arr_rgba.shape
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    name = os.path.basename(filepath)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=True, float_buffer=False)
    if is_data:
        img.colorspace_settings.name = "Non-Color"
    else:
        img.colorspace_settings.name = "sRGB"
    clipped = np.clip(arr_rgba, 0.0, 1.0).astype(np.float32)
    img.pixels.foreach_set(clipped.ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _blend_over(base, color_rgb, alpha):
    a = np.clip(alpha, 0.0, 1.0)[..., None]
    col = np.asarray(color_rgb, dtype=np.float32).reshape(1, 1, 3)
    base[..., :3] = base[..., :3] * (1.0 - a) + col * a
    return base


def _hash_noise(h, w, scale=32, seed=42):
    """Smooth bilinear value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    gh = max(2, h // scale)
    gw = max(2, w // scale)
    grid = rng.random((gh, gw), dtype=np.float32)
    ys = np.linspace(0, gh, h, endpoint=False)
    xs = np.linspace(0, gw, w, endpoint=False)
    y0 = np.floor(ys).astype(np.int32) % gh
    x0 = np.floor(xs).astype(np.int32) % gw
    y1 = (y0 + 1) % gh
    x1 = (x0 + 1) % gw
    fy = (ys - np.floor(ys))[:, None]
    fx = (xs - np.floor(xs))[None, :]
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    v00 = grid[y0[:, None], x0[None, :]]
    v10 = grid[y0[:, None], x1[None, :]]
    v01 = grid[y1[:, None], x0[None, :]]
    v11 = grid[y1[:, None], x1[None, :]]
    return (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy


def _height_to_normal(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert 2D height field [0, 1] into OpenGL tangent-space normal map RGBA [0, 1]."""
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dh_dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dh_dx
    ny = -dh_dy
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgba = np.ones((height.shape[0], height.shape[1], 4), dtype=np.float32)
    rgba[..., 0] = nx * inv_len * 0.5 + 0.5
    rgba[..., 1] = ny * inv_len * 0.5 + 0.5
    rgba[..., 2] = nz * inv_len * 0.5 + 0.5
    return rgba


def gen_face_texture(tex_dir: str):
    """Painted adorable anime-chibi face texture mapped cylindrically/frontally:
    UV center (u=0.5, v=0.5) corresponds to front center of the head (X=0, Y=-R, Z=head_center_z).
    v=0.0 is chin bottom, v=1.0 is crown top. u=0.5 is front nose, u=0.0/1.0 is back of head.
    Features:
      - Warm healthy peachy chibi skin tone
      - Soft warm peach-pink radial cheek blush under outer-lower eyes
      - Compact cheerful open D-shaped smiling mouth (dark cherry-red interior + pink tongue)
      - Subtle warm button-nose tint and soft eyelid shadow for seamless 3D eye integration
    """
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    img = np.ones((h, w, 4), dtype=np.float32)
    # Warm healthy sunny-peach chibi skin base (tuned so AgX studio renders rich warm chibi complexion!)
    base_skin = np.array([0.955, 0.695, 0.545], dtype=np.float32)
    warm_shade = np.array([0.845, 0.530, 0.400], dtype=np.float32)

    # Gentle warm shading around sides/back and under chin
    side_shade = _smoothstep(0.16, 0.44, np.abs(u - 0.5))
    chin_shade = _smoothstep(0.22, 0.04, v) * 0.35
    shade_fac = np.clip(0.22 * side_shade + chin_shade, 0.0, 0.45)
    skin = base_skin * (1.0 - shade_fac[..., None]) + warm_shade * shade_fac[..., None]

    # Soft forehead blush/shadow under bangs
    forehead_shadow = _smoothstep(0.62, 0.80, v) * (1.0 - _smoothstep(0.18, 0.32, np.abs(u - 0.5)))
    skin = skin * (1.0 - 0.14 * forehead_shadow[..., None]) + warm_shade * (0.14 * forehead_shadow[..., None])

    # Very subtle painterly skin warmth variation
    grain = (_hash_noise(h, w, scale=24, seed=7) - 0.5) * 0.012
    img[..., :3] = np.clip(skin + grain[..., None], 0.0, 1.0)

    # Soft warm peach-pink radial cheek blush (adorable visible glow matching Ref Row 1!)
    for sign in (-1.0, 1.0):
        cu = 0.5 + sign * 0.092
        cv = 0.342
        # Broad soft peach-coral outer halo
        du_w = (u - cu) / 0.058
        dv_w = (v - cv) / 0.038
        rw = np.sqrt(du_w * du_w + dv_w * dv_w)
        _blend_over(img, [0.94, 0.40, 0.38], np.exp(-1.6 * rw * rw) * 0.58)
        # Warmer rosy core
        du_c = (u - cu) / 0.034
        dv_c = (v - cv) / 0.022
        rc = np.sqrt(du_c * du_c + dv_c * dv_c)
        _blend_over(img, [0.95, 0.32, 0.36], np.exp(-2.1 * rc * rc) * 0.46)
        # Subtle cute tiny soft sheen dot on upper-outer cheek
        hdu = (u - (cu + sign * 0.012)) / 0.008
        hdv = (v - (cv + 0.010)) / 0.006
        hr = np.sqrt(hdu * hdu + hdv * hdv)
        _blend_over(img, [1.0, 0.86, 0.82], np.exp(-3.0 * hr * hr) * 0.24)

    # Cute subtle warm button-nose blush tint right at (0.5, 0.394)
    ndu = (u - 0.5) / 0.017
    ndv = (v - 0.394) / 0.012
    nr = np.sqrt(ndu * ndu + ndv * ndv)
    _blend_over(img, [0.90, 0.50, 0.40], np.exp(-2.2 * nr * nr) * 0.38)

    # Soft warm eye-socket framing right behind the big 3D eyes for seamless integration
    for sign in (-1.0, 1.0):
        eu = 0.5 + sign * 0.064
        ev = 0.456
        edu = (u - eu) / 0.052
        edv = (v - ev) / 0.056
        er = np.sqrt(edu * edu + edv * edv)
        _blend_over(img, [0.74, 0.46, 0.36], np.exp(-2.5 * er * er) * 0.28)

    # ------------------------------------------------------------------
    # Cheerful COMPACT Open D-Shaped Smiling Mouth matching Ref Row 1!
    # Centered at (0.5, 0.286), compact width & generous cheerful open D-depth
    # ------------------------------------------------------------------
    mu = (u - 0.5) / 0.031   # compact cute chibi width!
    mv = (v - 0.286) / 0.044 # generous cheerful open D-height!
    # Top lip: gentle clean slightly smiling arc
    top_y = 0.34 + 0.14 * (mu * mu)
    # Bottom lip: deep cute rounded U-smile
    bot_y = -0.94 + 1.28 * (mu * mu)

    inside_top = _smoothstep(0.06, -0.06, mv - top_y)
    inside_bot = _smoothstep(-0.06, 0.06, mv - bot_y)
    inside_x = _smoothstep(1.06, 0.94, np.abs(mu))
    mouth_mask = inside_top * inside_bot * inside_x

    # Crisp soft dark-maroon outline around the open D-smile
    out_top = _smoothstep(0.18, -0.02, mv - (top_y + 0.10))
    out_bot = _smoothstep(-0.18, 0.02, mv - (bot_y - 0.11))
    out_x = _smoothstep(1.18, 0.96, np.abs(mu))
    outline_mask = np.clip(out_top * out_bot * out_x - mouth_mask, 0.0, 1.0)

    # Deep warm dark cherry-red mouth interior
    _blend_over(img, [0.38, 0.065, 0.095], mouth_mask)

    # Cute bright coral-pink tongue dome filling the lower ~58% of the open D-mouth!
    tdu = mu / 0.78
    tdv = (mv + 0.62) / 0.62
    tongue_r = np.sqrt(tdu * tdu + tdv * tdv)
    tongue_mask = mouth_mask * _smoothstep(1.05, 0.84, tongue_r)
    _blend_over(img, [0.96, 0.38, 0.44], tongue_mask)
    # Soft lighter pink highlight on upper tongue curve
    th_r = np.sqrt((mu / 0.42) ** 2 + ((mv + 0.30) / 0.22) ** 2)
    _blend_over(img, [1.0, 0.64, 0.68], tongue_mask * np.exp(-2.0 * th_r * th_r) * 0.45)

    # Crisp warm dark mouth outline
    _blend_over(img, [0.28, 0.08, 0.08], outline_mask * 0.90)

    # Tiny cute upturned smile corner accents
    for sign in (-1.0, 1.0):
        du = (u - (0.5 + sign * 0.032)) / 0.006
        dv = (v - 0.305) / 0.005
        _blend_over(img, [0.48, 0.18, 0.16], np.exp(-2.8 * (du * du + dv * dv)) * 0.45)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_Face_BaseColor.png"), is_data=False)


def gen_eye_texture(tex_dir: str):
    """HUGE, round, glossy anime-chibi brown eye matching Ref Row 1:
    - Large nearly-circular chocolate-brown iris filling ~82% of eye dome
    - Rich warm golden-amber lower crescent glow
    - Deep dark pupil + limbal ring
    - Soft thick curved dark-brown upper lash line
    - Large crisp upper-left white catchlight + smaller crisp lower-right sparkle
    """
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (u / (w - 1)) * 2.0 - 1.0  # -1..1
    v = (v / (h - 1)) * 2.0 - 1.0  # -1..1

    img = np.ones((h, w, 4), dtype=np.float32)
    # Bright clean warm-white sclera with gentle soft cool upper shadow
    sclera = np.array([0.99, 0.985, 0.98], dtype=np.float32)
    sclera_top = np.array([0.84, 0.84, 0.90], dtype=np.float32)
    top_sh = _smoothstep(0.18, 0.85, v)
    img[..., :3] = sclera * (1.0 - top_sh[..., None]) + sclera_top * top_sh[..., None]

    # HUGE round anime iris filling ~86% of eye dome for rich dark expressive chibi eyes!
    r_iris = np.sqrt((u / 0.85) ** 2 + ((v + 0.04) / 0.86) ** 2)
    iris_mask = _smoothstep(1.03, 0.93, r_iris)

    # Deep lush espresso-chocolate to glowing golden-amber palette (rich high contrast under AgX!)
    dark_espresso = np.array([0.045, 0.016, 0.008], dtype=np.float32)
    rich_choc = np.array([0.22, 0.080, 0.028], dtype=np.float32)
    warm_amber = np.array([0.84, 0.44, 0.11], dtype=np.float32)
    honey_gold = np.array([0.98, 0.68, 0.22], dtype=np.float32)

    # Vertical depth gradient: deep espresso upper half, rich chocolate mid-lower
    vg = np.clip((v + 0.68) / 1.42, 0.0, 1.0)
    iris_col = rich_choc * (1.0 - vg[..., None]) + dark_espresso * vg[..., None]

    # Subtle radial anime iris depth streaks
    ang = np.arctan2(v + 0.04, u)
    rays = (np.sin(ang * 28.0) * 0.5 + 0.5) * 0.10
    iris_col = np.clip(iris_col + rays[..., None] * np.array([0.18, 0.08, 0.02]), 0.0, 1.0)

    # Luminous warm golden-amber lower crescent glow!
    cres_r = np.sqrt((u / 0.62) ** 2 + ((v + 0.40) / 0.34) ** 2)
    cres = np.exp(-2.2 * cres_r * cres_r) * iris_mask * _smoothstep(0.04, -0.36, v)
    iris_col = iris_col * (1.0 - 0.90 * cres[..., None]) + warm_amber * (0.90 * cres[..., None])
    cres2_r = np.sqrt((u / 0.44) ** 2 + ((v + 0.50) / 0.18) ** 2)
    cres2 = np.exp(-2.7 * cres2_r * cres2_r) * iris_mask * _smoothstep(-0.18, -0.48, v)
    iris_col = iris_col * (1.0 - 0.70 * cres2[..., None]) + honey_gold * (0.70 * cres2[..., None])

    # Crisp dark espresso outer limbal ring around the iris
    limbal = _smoothstep(0.74, 0.96, r_iris) * iris_mask
    iris_col = iris_col * (1.0 - 0.88 * limbal[..., None]) + dark_espresso * (0.88 * limbal[..., None])

    img[..., :3] = img[..., :3] * (1.0 - iris_mask[..., None]) + iris_col * iris_mask[..., None]

    # Deep velvety dark pupil in center
    r_pupil = np.sqrt((u / 0.42) ** 2 + ((v - 0.02) / 0.44) ** 2)
    _blend_over(img, [0.025, 0.010, 0.006], _smoothstep(1.06, 0.84, r_pupil))

    # Crisp thick dark-brown curved upper eyelash arch curving across top of eye!
    lash_r = np.sqrt((u / 0.96) ** 2 + ((v + 0.16) / 1.00) ** 2)
    lash_band = _smoothstep(0.76, 0.88, lash_r) * _smoothstep(1.18, 1.04, lash_r) * _smoothstep(0.00, 0.32, v)
    top_rim = _smoothstep(0.62, 0.84, v)
    _blend_over(img, [0.06, 0.022, 0.012], np.clip(lash_band + top_rim * 0.95, 0.0, 1.0))

    # Subtle soft lower lash tint along very bottom rim
    bot_rim = _smoothstep(-0.78, -0.94, v) * _smoothstep(0.90, 0.45, np.abs(u))
    _blend_over(img, [0.26, 0.12, 0.08], bot_rim * 0.55)

    # CRISP sparkling pure-white primary catchlight (upper-left) — iconic chibi gleam!
    hl1 = np.sqrt(((u + 0.30) / 0.20) ** 2 + ((v - 0.30) / 0.21) ** 2)
    _blend_over(img, [1.0, 1.0, 1.0], _smoothstep(1.04, 0.82, hl1))

    # Crisp secondary smaller white sparkle dot (lower-right)
    hl2 = np.sqrt(((u - 0.30) / 0.105) ** 2 + ((v + 0.26) / 0.105) ** 2)
    _blend_over(img, [1.0, 0.995, 0.97], _smoothstep(1.05, 0.78, hl2) * 0.96)

    # Tiny pinpoint twinkle near upper-right
    hl3 = np.sqrt(((u - 0.28) / 0.052) ** 2 + ((v - 0.36) / 0.052) ** 2)
    _blend_over(img, [1.0, 1.0, 1.0], _smoothstep(1.06, 0.76, hl3) * 0.85)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_Eye_BaseColor.png"), is_data=False)


def gen_hair_textures(tex_dir: str):
    """Rich warm chestnut-chocolate stylized fluffy hair with soft anime highlight sheen."""
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    # Soft painterly anisotropic strand flow along v
    strands_hi = np.sin(u * 2.0 * math.pi * 48.0 + _hash_noise(h, w, 32, 11) * 2.4) * 0.5 + 0.5
    strands_lo = np.sin(u * 2.0 * math.pi * 16.0 + _hash_noise(h, w, 64, 12) * 1.8) * 0.5 + 0.5
    n = _hash_noise(h, w, 24, 13)
    strand = 0.55 * strands_lo + 0.30 * strands_hi + 0.15 * n

    # Warmer, richer chestnut-brown matching Ref Row 1 (no muddy cold grey-brown!)
    dark_choc = np.array([0.15, 0.068, 0.035], dtype=np.float32)
    warm_chestnut = np.array([0.36, 0.175, 0.088], dtype=np.float32)
    shine_auburn = np.array([0.56, 0.31, 0.165], dtype=np.float32)

    col = dark_choc * (1.0 - strand[..., None]) + warm_chestnut * strand[..., None]
    # Soft anime highlight halo across mid-upper hair
    halo = np.exp(-((v - 0.58) / 0.16) ** 2) * (0.40 + 0.60 * strands_lo)
    col = col * (1.0 - 0.44 * halo[..., None]) + shine_auburn * (0.44 * halo[..., None])
    # Gentle darkening near tips/nape for volume depth
    tip_dark = _smoothstep(0.18, 0.0, v) * 0.22
    col = col * (1.0 - tip_dark[..., None])

    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(col, 0.0, 1.0)
    _save_rgba_png(rgba, os.path.join(tex_dir, "T_FarmerBoy_Hair_BaseColor.png"), is_data=False)

    rough = np.ones((h, w, 4), dtype=np.float32)
    rval = np.clip(0.54 - 0.14 * halo + (0.5 - strand) * 0.08, 0.34, 0.74)
    rough[..., 0] = rval
    rough[..., 1] = rval
    rough[..., 2] = rval
    _save_rgba_png(rough, os.path.join(tex_dir, "T_FarmerBoy_Hair_Roughness.png"), is_data=True)


def gen_straw_hat_textures(tex_dir: str):
    """Rich sunny golden-honey woven straw texture (BaseColor, Roughness, Normal) matching Ref Row 1."""
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    # Smooth concentric woven straw braids along v, fine interwoven stitches along u
    ring_phase = v * 2.0 * math.pi * 42.0
    ring_wave = np.sin(ring_phase) * 0.5 + 0.5
    ring_idx = np.floor(v * 42.0)
    stitch_phase = u * 2.0 * math.pi * 80.0 + (ring_idx % 2) * math.pi
    stitch_wave = np.sin(stitch_phase) * 0.5 + 0.5
    fiber = _hash_noise(h, w, 12, 21)

    weave_h = 0.50 * ring_wave + 0.36 * stitch_wave + 0.14 * fiber

    # Richer, warmer sunny honey-gold straw matching Ref Row 1!
    straw_light = np.array([0.99, 0.80, 0.30], dtype=np.float32)
    straw_mid = np.array([0.92, 0.66, 0.19], dtype=np.float32)
    straw_dark = np.array([0.68, 0.42, 0.10], dtype=np.float32)

    col = straw_dark * (1.0 - weave_h[..., None]) + straw_light * weave_h[..., None]
    var = _hash_noise(h, w, 32, 22)
    col = col * (0.90 + 0.18 * var[..., None]) * 0.58 + straw_mid * 0.42

    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(col, 0.0, 1.0)
    _save_rgba_png(rgba, os.path.join(tex_dir, "T_FarmerBoy_StrawHat_BaseColor.png"), is_data=False)

    rough = np.ones((h, w, 4), dtype=np.float32)
    rval = np.clip(0.76 - 0.14 * weave_h, 0.56, 0.88)
    rough[..., 0] = rval
    rough[..., 1] = rval
    rough[..., 2] = rval
    _save_rgba_png(rough, os.path.join(tex_dir, "T_FarmerBoy_StrawHat_Roughness.png"), is_data=True)

    normal = _height_to_normal(weave_h, strength=2.2)
    _save_rgba_png(normal, os.path.join(tex_dir, "T_FarmerBoy_StrawHat_Normal.png"), is_data=True)


def gen_hat_band_texture(tex_dir: str):
    """Crisp red hat band with warm yellow/orange accent band & side ribbon detail (matching Ref Row 1)."""
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    img = np.ones((h, w, 4), dtype=np.float32)
    weave = (np.sin(u * 2 * math.pi * 80) * np.sin(v * 2 * math.pi * 40)) * 0.025
    # Crisp rich crimson-red base ribbon
    img[..., :3] = np.clip(np.array([0.82, 0.12, 0.10]) + weave[..., None], 0.0, 1.0)

    # Clean warm golden-yellow upper & lower accent edge stripes
    top_trim = _smoothstep(0.10, 0.15, v) * _smoothstep(0.24, 0.19, v)
    bot_trim = _smoothstep(0.76, 0.81, v) * _smoothstep(0.90, 0.85, v)
    _blend_over(img, [0.98, 0.78, 0.16], np.clip(top_trim + bot_trim, 0.0, 1.0) * 0.92)

    # Warm orange-gold center accent stripe with subtle dark-crimson stitch rhythm
    mid_band = _smoothstep(0.42, 0.46, v) * _smoothstep(0.58, 0.54, v)
    _blend_over(img, [0.95, 0.52, 0.14], mid_band * 0.78)
    # Subtle spaced golden folk accent wraps along center
    wraps = (np.sin(u * 2.0 * math.pi * 8.0) > 0.65).astype(np.float32) * _smoothstep(0.26, 0.32, v) * _smoothstep(0.74, 0.68, v)
    _blend_over(img, [0.99, 0.82, 0.24], wraps * 0.75)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_HatBand_BaseColor.png"), is_data=False)


def gen_denim_textures(tex_dir: str):
    """Deep stylized indigo-blue woven denim overalls texture (BaseColor, Roughness, Normal)."""
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    twill = np.sin((u * 105.0 + v * 105.0) * 2.0 * math.pi) * 0.5 + 0.5
    cross = np.sin((u * 52.0 - v * 52.0) * 2.0 * math.pi) * 0.5 + 0.5
    n_lo = _hash_noise(h, w, 32, 31)
    n_hi = _hash_noise(h, w, 8, 32)
    weave = 0.48 * twill + 0.20 * cross + 0.22 * n_lo + 0.10 * n_hi

    # Rich stylized farm denim indigo matching Ref Row 1
    navy_deep = np.array([0.085, 0.155, 0.335], dtype=np.float32)
    navy_mid = np.array([0.135, 0.245, 0.465], dtype=np.float32)
    navy_hi = np.array([0.215, 0.355, 0.585], dtype=np.float32)

    col = navy_deep * (1.0 - weave[..., None]) + navy_hi * weave[..., None]
    col = col * 0.62 + navy_mid * 0.38

    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(col, 0.0, 1.0)
    _save_rgba_png(rgba, os.path.join(tex_dir, "T_FarmerBoy_Denim_BaseColor.png"), is_data=False)

    # Deeper cuffed indigo denim texture for rolled ankle cuffs (with subtle warm tan topstitch band!)
    cuff_col = np.clip(col * 0.76 + np.array([0.02, 0.03, 0.06], dtype=np.float32), 0.0, 1.0)
    cuff_rgba = np.ones((h, w, 4), dtype=np.float32)
    cuff_rgba[..., :3] = cuff_col
    _save_rgba_png(cuff_rgba, os.path.join(tex_dir, "T_FarmerBoy_DenimCuff_BaseColor.png"), is_data=False)

    rough = np.ones((h, w, 4), dtype=np.float32)
    rval = np.clip(0.84 - 0.12 * weave, 0.68, 0.94)
    rough[..., 0] = rval
    rough[..., 1] = rval
    rough[..., 2] = rval
    _save_rgba_png(rough, os.path.join(tex_dir, "T_FarmerBoy_Denim_Roughness.png"), is_data=True)

    normal = _height_to_normal(weave, strength=1.5)
    _save_rgba_png(normal, os.path.join(tex_dir, "T_FarmerBoy_Denim_Normal.png"), is_data=True)


def gen_pig_patch_texture(tex_dir: str):
    """Super cute pink piggy-face emblem patch centered cleanly on the front denim bib pocket."""
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (u / (w - 1)) * 2.0 - 1.0
    v = (v / (h - 1)) * 2.0 - 1.0

    img = np.ones((h, w, 4), dtype=np.float32)
    r_center = np.sqrt((u / 0.94) ** 2 + (v / 0.90) ** 2)
    pink_hi = np.array([1.00, 0.80, 0.86], dtype=np.float32)
    pink_edge = np.array([0.95, 0.56, 0.67], dtype=np.float32)
    t = np.clip(r_center, 0.0, 1.0)
    img[..., :3] = pink_hi * (1.0 - 0.42 * t[..., None]) + pink_edge * (0.42 * t[..., None])

    # Crisp embroidered dashed stitch border near outer rim
    ang = np.arctan2(v, u)
    stitch = (np.sin(ang * 24.0) > 0.05).astype(np.float32)
    rim = _smoothstep(0.81, 0.85, r_center) * _smoothstep(0.95, 0.91, r_center) * stitch
    _blend_over(img, [0.84, 0.38, 0.50], rim * 0.88)

    # Rosy pig cheeks
    for sign in (-1.0, 1.0):
        rc = np.sqrt(((u - sign * 0.54) / 0.19) ** 2 + ((v + 0.14) / 0.13) ** 2)
        _blend_over(img, [0.99, 0.44, 0.56], np.exp(-2.3 * rc * rc) * 0.68)

    # Cute bright dark piggy eyes with crisp white catchlights
    for sign in (-1.0, 1.0):
        re = np.sqrt(((u - sign * 0.36) / 0.125) ** 2 + ((v - 0.19) / 0.145) ** 2)
        _blend_over(img, [0.12, 0.05, 0.06], _smoothstep(1.06, 0.85, re))
        rh = np.sqrt(((u - (sign * 0.36 - 0.04)) / 0.048) ** 2 + ((v - 0.24) / 0.048) ** 2)
        _blend_over(img, [1.0, 1.0, 1.0], _smoothstep(1.1, 0.72, rh))

    # Oval coral-pink piggy snout in the center
    rs = np.sqrt((u / 0.36) ** 2 + ((v + 0.10) / 0.25) ** 2)
    _blend_over(img, [0.85, 0.42, 0.52], _smoothstep(1.09, 0.97, rs))
    _blend_over(img, [0.99, 0.62, 0.72], _smoothstep(0.97, 0.87, rs))
    for sign in (-1.0, 1.0):
        rn = np.sqrt(((u - sign * 0.13) / 0.062) ** 2 + ((v + 0.10) / 0.100) ** 2)
        _blend_over(img, [0.34, 0.10, 0.16], _smoothstep(1.08, 0.84, rn))

    # Cute happy smile below snout
    sm_r = np.sqrt((u / 0.20) ** 2 + ((v + 0.40) / 0.13) ** 2)
    smile = _smoothstep(0.82, 0.94, sm_r) * _smoothstep(1.14, 1.02, sm_r) * _smoothstep(-0.36, -0.44, v)
    _blend_over(img, [0.40, 0.12, 0.18], smile)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_PigPatch_BaseColor.png"), is_data=False)


def gen_fabric_and_leather_textures(tex_dir: str):
    """Vibrant red cotton shirt, sunny yellow neckerchief, and soft matte-satin warm brown leather."""
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    # 1. Vibrant Farm Red Shirt
    cotton = (np.sin(u * 2 * math.pi * 88) * 0.5 + np.sin(v * 2 * math.pi * 88) * 0.5) * 0.022
    n1 = (_hash_noise(h, w, 24, 41) - 0.5) * 0.045
    shirt = np.ones((h, w, 4), dtype=np.float32)
    shirt[..., :3] = np.clip(np.array([0.84, 0.115, 0.105]) + (cotton + n1)[..., None], 0.0, 1.0)
    _save_rgba_png(shirt, os.path.join(tex_dir, "T_FarmerBoy_Shirt_BaseColor.png"), is_data=False)

    # 2. Sunny Golden-Yellow Neckerchief
    n2 = (_hash_noise(h, w, 24, 42) - 0.5) * 0.045
    neck = np.ones((h, w, 4), dtype=np.float32)
    neck[..., :3] = np.clip(np.array([0.99, 0.80, 0.15]) + (cotton + n2)[..., None], 0.0, 1.0)
    edge = _smoothstep(0.07, 0.02, np.minimum(v, 1.0 - v))
    _blend_over(neck, [0.90, 0.54, 0.10], edge * 0.55)
    _save_rgba_png(neck, os.path.join(tex_dir, "T_FarmerBoy_Neckerchief_BaseColor.png"), is_data=False)

    # 3. Soft Matte-Satin Warm Brown Leather (Gloves & Boots — cozy farm leather, NO plastic glare!)
    pebble = _hash_noise(h, w, 10, 51) * 0.5 + _hash_noise(h, w, 28, 52) * 0.5
    leather = np.ones((h, w, 4), dtype=np.float32)
    l_dark = np.array([0.30, 0.145, 0.072], dtype=np.float32)
    l_hi = np.array([0.50, 0.270, 0.140], dtype=np.float32)
    leather[..., :3] = np.clip(l_dark * (1.0 - pebble[..., None]) + l_hi * pebble[..., None], 0.0, 1.0)
    _save_rgba_png(leather, os.path.join(tex_dir, "T_FarmerBoy_Leather_BaseColor.png"), is_data=False)

    l_rough = np.ones((h, w, 4), dtype=np.float32)
    rv = np.clip(0.64 - 0.14 * pebble, 0.48, 0.78)
    l_rough[..., 0] = rv
    l_rough[..., 1] = rv
    l_rough[..., 2] = rv
    _save_rgba_png(l_rough, os.path.join(tex_dir, "T_FarmerBoy_Leather_Roughness.png"), is_data=True)

    l_norm = _height_to_normal(pebble, strength=0.95)
    _save_rgba_png(l_norm, os.path.join(tex_dir, "T_FarmerBoy_Leather_Normal.png"), is_data=True)


def generate_all_textures(tex_dir: str):
    os.makedirs(tex_dir, exist_ok=True)
    gen_face_texture(tex_dir)
    gen_eye_texture(tex_dir)
    gen_hair_textures(tex_dir)
    gen_straw_hat_textures(tex_dir)
    gen_hat_band_texture(tex_dir)
    gen_denim_textures(tex_dir)
    gen_pig_patch_texture(tex_dir)
    gen_fabric_and_leather_textures(tex_dir)
    print(f"[generate_textures] Generated all v2 PBR textures in {tex_dir}")


if __name__ == "__main__":
    default_dir = r"D:\ModelPigHappyPigFarm\chibi_characters\FarmerBoy\textures"
    generate_all_textures(default_dir)
