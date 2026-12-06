"""Generate painted PBR PNG textures for chibi FarmerBoy using numpy + bpy.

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
    """Painted chibi face texture mapped cylindrically/frontally:
    UV center (u=0.5, v=0.5) corresponds to front center of the head (X=0, Y=-R, Z=head_center_z).
    v=0.0 is chin bottom, v=1.0 is crown top. u=0.5 is front nose, u=0.0/1.0 is back of head.
    """
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    img = np.ones((h, w, 4), dtype=np.float32)
    # Rich warm chibi peach skin base (tuned for AgX Punchy so skin glows warmly!)
    base_skin = np.array([0.965, 0.745, 0.600], dtype=np.float32)
    warm_shade = np.array([0.895, 0.625, 0.495], dtype=np.float32)
    # Subtle soft shading at chin, top forehead, and sides
    side_shade = _smoothstep(0.18, 0.45, np.abs(u - 0.5))
    skin = base_skin * (1.0 - 0.22 * side_shade[..., None]) + warm_shade * (0.22 * side_shade[..., None])
    # Slight forehead soft shadow under hair bangs
    forehead_shadow = _smoothstep(0.60, 0.78, v) * (1.0 - _smoothstep(0.18, 0.30, np.abs(u - 0.5)))
    skin = skin * (1.0 - 0.16 * forehead_shadow[..., None]) + warm_shade * (0.16 * forehead_shadow[..., None])
    # Subtle skin micro-grain
    grain = (_hash_noise(h, w, scale=16, seed=7) - 0.5) * 0.015
    img[..., :3] = np.clip(skin + grain[..., None], 0.0, 1.0)

    # Warm rosy pink oval cheek blushes (left and right of face)
    for sign in (-1.0, 1.0):
        cu = 0.5 + sign * 0.098
        cv = 0.375
        du = (u - cu) / 0.048
        dv = (v - cv) / 0.030
        r = np.sqrt(du * du + dv * dv)
        blush = np.exp(-1.9 * r * r) * 0.56
        _blend_over(img, [0.96, 0.40, 0.42], blush)
        # Cute subtle glossy cheek highlight dot
        hdu = (u - (cu + sign * 0.010)) / 0.011
        hdv = (v - (cv + 0.009)) / 0.008
        hr = np.sqrt(hdu * hdu + hdv * hdv)
        _blend_over(img, [1.0, 0.86, 0.82], np.exp(-3.2 * hr * hr) * 0.28)

    # Subtle cute nose blush tip at (0.5, 0.410)
    ndu = (u - 0.5) / 0.018
    ndv = (v - 0.410) / 0.012
    nr = np.sqrt(ndu * ndu + ndv * ndv)
    _blend_over(img, [0.92, 0.58, 0.48], np.exp(-2.4 * nr * nr) * 0.30)

    # Soft eye-socket warm tint right behind 3D eyes for seamless integration
    for sign in (-1.0, 1.0):
        eu = 0.5 + sign * 0.068
        ev = 0.482
        edu = (u - eu) / 0.046
        edv = (v - ev) / 0.056
        er = np.sqrt(edu * edu + edv * edv)
        _blend_over(img, [0.80, 0.55, 0.45], np.exp(-2.8 * er * er) * 0.25)

    # Cheerful open smiling D-shaped mouth centered at (0.5, 0.320)
    mu = (u - 0.5) / 0.046
    mv = (v - 0.315) / 0.036
    # Top lip curve: slight upward smile arc
    top_y = 0.22 + 0.24 * (mu * mu)
    # Bottom lip curve: deep cute rounded U-smile
    bot_y = -0.95 + 1.18 * (mu * mu)
    # Signed masks with smooth anti-aliasing
    inside_top = _smoothstep(0.06, -0.06, mv - top_y)
    inside_bot = _smoothstep(-0.06, 0.06, mv - bot_y)
    inside_x = _smoothstep(1.06, 0.94, np.abs(mu))
    mouth_mask = inside_top * inside_bot * inside_x

    # Dark maroon-berry outline around the smile
    out_top = _smoothstep(0.18, -0.02, mv - (top_y + 0.09))
    out_bot = _smoothstep(-0.18, 0.02, mv - (bot_y - 0.11))
    out_x = _smoothstep(1.16, 0.96, np.abs(mu))
    outline_mask = np.clip(out_top * out_bot * out_x - mouth_mask, 0.0, 1.0)

    # Mouth interior (warm deep berry-maroon)
    _blend_over(img, [0.46, 0.12, 0.14], mouth_mask)
    # Cute bright coral-pink tongue dome in lower half of open mouth
    tdu = mu / 0.72
    tdv = (mv + 0.68) / 0.58
    tongue_r = np.sqrt(tdu * tdu + tdv * tdv)
    tongue_mask = mouth_mask * _smoothstep(1.05, 0.85, tongue_r)
    _blend_over(img, [0.96, 0.44, 0.46], tongue_mask)
    # Subtle soft highlight on tongue
    th_r = np.sqrt((mu / 0.35) ** 2 + ((mv + 0.42) / 0.20) ** 2)
    _blend_over(img, [0.99, 0.65, 0.66], tongue_mask * np.exp(-2.2 * th_r * th_r) * 0.45)
    # Cute clean upper white teeth strip near top lip
    teeth_mask = mouth_mask * _smoothstep(0.02, 0.12, mv - (top_y - 0.26))
    _blend_over(img, [0.99, 0.97, 0.95], teeth_mask * 0.92)
    # Crisp warm dark mouth outline
    _blend_over(img, [0.32, 0.11, 0.10], outline_mask * 0.85)

    # Subtle cute smile corner dimples
    for sign in (-1.0, 1.0):
        du = (u - (0.5 + sign * 0.044)) / 0.008
        dv = (v - 0.338) / 0.006
        _blend_over(img, [0.68, 0.36, 0.30], np.exp(-3.0 * (du * du + dv * dv)) * 0.35)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_Face_BaseColor.png"), is_data=False)


def gen_eye_texture(tex_dir: str):
    """Big expressive glossy chibi brown eye with warm amber lower iris and crisp white highlights."""
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (u / (w - 1)) * 2.0 - 1.0  # -1..1
    v = (v / (h - 1)) * 2.0 - 1.0  # -1..1

    img = np.ones((h, w, 4), dtype=np.float32)
    # Clean warm white sclera background with soft upper shadow
    sclera = np.array([0.98, 0.97, 0.96], dtype=np.float32)
    sclera_top = np.array([0.85, 0.84, 0.88], dtype=np.float32)
    top_sh = _smoothstep(0.25, 0.85, v)
    img[..., :3] = sclera * (1.0 - top_sh[..., None]) + sclera_top * top_sh[..., None]

    # Big cute oval iris
    r_iris = np.sqrt((u / 0.78) ** 2 + ((v + 0.02) / 0.86) ** 2)
    iris_mask = _smoothstep(1.03, 0.95, r_iris)

    # Dark chocolate-brown outer ring & upper iris
    dark_brown = np.array([0.14, 0.06, 0.03], dtype=np.float32)
    mid_brown = np.array([0.36, 0.16, 0.07], dtype=np.float32)
    amber_glow = np.array([0.78, 0.42, 0.14], dtype=np.float32)

    # Vertical gradient inside iris (darker on top, warm glowing caramel-amber at bottom!)
    vg = np.clip((v + 0.85) / 1.70, 0.0, 1.0)
    iris_col = mid_brown * (1.0 - vg[..., None]) + dark_brown * vg[..., None]
    # Add warm golden lower crescent glow
    cres_r = np.sqrt((u / 0.56) ** 2 + ((v + 0.36) / 0.40) ** 2)
    cres = np.exp(-2.4 * cres_r * cres_r) * iris_mask * _smoothstep(0.10, -0.35, v)
    iris_col = iris_col * (1.0 - 0.85 * cres[..., None]) + amber_glow * (0.85 * cres[..., None])
    # Dark outer limbal ring
    limbal = _smoothstep(0.78, 0.98, r_iris) * iris_mask
    iris_col = iris_col * (1.0 - 0.75 * limbal[..., None]) + dark_brown * (0.75 * limbal[..., None])

    img[..., :3] = img[..., :3] * (1.0 - iris_mask[..., None]) + iris_col * iris_mask[..., None]

    # Deep dark pupil in center
    r_pupil = np.sqrt((u / 0.36) ** 2 + ((v - 0.02) / 0.42) ** 2)
    _blend_over(img, [0.05, 0.025, 0.015], _smoothstep(1.05, 0.88, r_pupil))

    # Thick cute dark upper eyelash rim curving over top of iris
    lash_arc = np.sqrt((u / 0.92) ** 2 + ((v + 0.12) / 0.98) ** 2)
    lash_mask = _smoothstep(0.84, 0.92, lash_arc) * _smoothstep(1.12, 1.04, lash_arc) * _smoothstep(0.05, 0.35, v)
    _blend_over(img, [0.10, 0.04, 0.02], lash_mask)

    # Crisp big anime/chibi white highlight (upper-left)
    hl1 = np.sqrt(((u + 0.30) / 0.24) ** 2 + ((v - 0.34) / 0.27) ** 2)
    _blend_over(img, [1.0, 1.0, 1.0], _smoothstep(1.06, 0.82, hl1))

    # Cute secondary smaller sparkle dot (lower-right)
    hl2 = np.sqrt(((u - 0.30) / 0.11) ** 2 + ((v + 0.26) / 0.11) ** 2)
    _blend_over(img, [1.0, 0.99, 0.96], _smoothstep(1.08, 0.78, hl2) * 0.92)

    # Tiny pinpoint twinkle near upper-right
    hl3 = np.sqrt(((u - 0.20) / 0.055) ** 2 + ((v - 0.44) / 0.055) ** 2)
    _blend_over(img, [1.0, 1.0, 1.0], _smoothstep(1.1, 0.75, hl3) * 0.75)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_Eye_BaseColor.png"), is_data=False)


def gen_hair_textures(tex_dir: str):
    """Rich chocolate-brown stylized fluffy hair with warm chestnut strand streaks."""
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    # Anisotropic strand stripes along v (vertical hair flow)
    strands_hi = np.sin(u * 2.0 * math.pi * 64.0 + _hash_noise(h, w, 32, 11) * 3.0) * 0.5 + 0.5
    strands_lo = np.sin(u * 2.0 * math.pi * 22.0 + _hash_noise(h, w, 64, 12) * 2.0) * 0.5 + 0.5
    n = _hash_noise(h, w, 16, 13)
    strand = 0.55 * strands_lo + 0.35 * strands_hi + 0.10 * n

    dark_choc = np.array([0.16, 0.08, 0.045], dtype=np.float32)
    warm_chestnut = np.array([0.34, 0.17, 0.095], dtype=np.float32)
    shine_gold = np.array([0.52, 0.29, 0.16], dtype=np.float32)

    col = dark_choc * (1.0 - strand[..., None]) + warm_chestnut * strand[..., None]
    # Stylized anime/chibi warm highlight band around v ~ 0.65
    halo = np.exp(-((v - 0.64) / 0.13) ** 2) * (0.35 + 0.65 * strands_lo)
    col = col * (1.0 - 0.42 * halo[..., None]) + shine_gold * (0.42 * halo[..., None])
    # Slightly darker roots/tips
    tip_dark = _smoothstep(0.22, 0.0, v) * 0.25
    col = col * (1.0 - tip_dark[..., None])

    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(col, 0.0, 1.0)
    _save_rgba_png(rgba, os.path.join(tex_dir, "T_FarmerBoy_Hair_BaseColor.png"), is_data=False)

    rough = np.ones((h, w, 4), dtype=np.float32)
    rval = np.clip(0.46 - 0.16 * halo + (0.5 - strand) * 0.10, 0.22, 0.72)
    rough[..., 0] = rval
    rough[..., 1] = rval
    rough[..., 2] = rval
    _save_rgba_png(rough, os.path.join(tex_dir, "T_FarmerBoy_Hair_Roughness.png"), is_data=True)


def gen_straw_hat_textures(tex_dir: str):
    """Golden woven straw texture (BaseColor, Roughness, Normal) with braided concentric rings."""
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    # Concentric straw rings along v, braided stitches along u
    ring_phase = v * 2.0 * math.pi * 38.0
    ring_wave = np.sin(ring_phase) * 0.5 + 0.5
    # Alternating weave offset per ring
    ring_idx = np.floor(v * 38.0)
    stitch_phase = u * 2.0 * math.pi * 72.0 + (ring_idx % 2) * math.pi
    stitch_wave = np.sin(stitch_phase) * 0.5 + 0.5
    fiber = _hash_noise(h, w, 8, 21)

    weave_h = 0.52 * ring_wave + 0.36 * stitch_wave + 0.12 * fiber

    straw_light = np.array([0.96, 0.79, 0.34], dtype=np.float32)
    straw_mid = np.array([0.86, 0.64, 0.22], dtype=np.float32)
    straw_dark = np.array([0.62, 0.41, 0.12], dtype=np.float32)

    col = straw_dark * (1.0 - weave_h[..., None]) + straw_light * weave_h[..., None]
    # Warm golden color variation between braids
    var = _hash_noise(h, w, 32, 22)
    col = col * (0.88 + 0.22 * var[..., None]) * 0.65 + straw_mid * 0.35

    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(col, 0.0, 1.0)
    _save_rgba_png(rgba, os.path.join(tex_dir, "T_FarmerBoy_StrawHat_BaseColor.png"), is_data=False)

    rough = np.ones((h, w, 4), dtype=np.float32)
    rval = np.clip(0.72 - 0.18 * weave_h, 0.48, 0.88)
    rough[..., 0] = rval
    rough[..., 1] = rval
    rough[..., 2] = rval
    _save_rgba_png(rough, os.path.join(tex_dir, "T_FarmerBoy_StrawHat_Roughness.png"), is_data=True)

    normal = _height_to_normal(weave_h, strength=3.2)
    _save_rgba_png(normal, os.path.join(tex_dir, "T_FarmerBoy_StrawHat_Normal.png"), is_data=True)


def gen_hat_band_texture(tex_dir: str):
    """Festive red & yellow decorative ribbon band for the straw hat (matching Row 1)."""
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    img = np.ones((h, w, 4), dtype=np.float32)
    # Vibrant crimson red base ribbon
    weave = (np.sin(u * 2 * math.pi * 80) * np.sin(v * 2 * math.pi * 40)) * 0.03
    img[..., :3] = np.clip(np.array([0.78, 0.14, 0.12]) + weave[..., None], 0.0, 1.0)

    # Golden yellow trim stripes near top and bottom of the ribbon
    top_trim = _smoothstep(0.14, 0.18, v) * _smoothstep(0.28, 0.24, v)
    bot_trim = _smoothstep(0.72, 0.76, v) * _smoothstep(0.86, 0.82, v)
    _blend_over(img, [0.96, 0.78, 0.18], np.clip(top_trim + bot_trim, 0.0, 1.0))

    # Decorative folk dashed golden-yellow & navy blocks along the center band (like Row 1 side/back!)
    center_band = _smoothstep(0.36, 0.40, v) * _smoothstep(0.64, 0.60, v)
    dash_y = (np.sin(u * 2 * math.pi * 12.0) > 0.35).astype(np.float32) * center_band
    dash_n = (np.sin(u * 2 * math.pi * 12.0 + math.pi) > 0.55).astype(np.float32) * center_band
    _blend_over(img, [0.97, 0.76, 0.22], dash_y * 0.85)
    _blend_over(img, [0.16, 0.24, 0.44], dash_n * 0.75)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_HatBand_BaseColor.png"), is_data=False)


def gen_denim_textures(tex_dir: str):
    """Deep navy-blue woven denim overalls texture (BaseColor, Roughness, Normal)."""
    h, w = 1024, 1024
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    # Diagonal denim twill weave
    twill = np.sin((u * 110.0 + v * 110.0) * 2.0 * math.pi) * 0.5 + 0.5
    cross = np.sin((u * 55.0 - v * 55.0) * 2.0 * math.pi) * 0.5 + 0.5
    n_lo = _hash_noise(h, w, 32, 31)
    n_hi = _hash_noise(h, w, 8, 32)
    weave = 0.50 * twill + 0.20 * cross + 0.20 * n_lo + 0.10 * n_hi

    navy_deep = np.array([0.095, 0.165, 0.325], dtype=np.float32)
    navy_mid = np.array([0.145, 0.245, 0.445], dtype=np.float32)
    navy_hi = np.array([0.215, 0.335, 0.545], dtype=np.float32)

    col = navy_deep * (1.0 - weave[..., None]) + navy_hi * weave[..., None]
    col = col * 0.65 + navy_mid * 0.35

    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(col, 0.0, 1.0)
    _save_rgba_png(rgba, os.path.join(tex_dir, "T_FarmerBoy_Denim_BaseColor.png"), is_data=False)

    rough = np.ones((h, w, 4), dtype=np.float32)
    rval = np.clip(0.82 - 0.14 * weave, 0.62, 0.94)
    rough[..., 0] = rval
    rough[..., 1] = rval
    rough[..., 2] = rval
    _save_rgba_png(rough, os.path.join(tex_dir, "T_FarmerBoy_Denim_Roughness.png"), is_data=True)

    normal = _height_to_normal(weave, strength=1.8)
    _save_rgba_png(normal, os.path.join(tex_dir, "T_FarmerBoy_Denim_Normal.png"), is_data=True)


def gen_pig_patch_texture(tex_dir: str):
    """Cute pink piggy-face emblem patch centered on the denim overalls bib."""
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (u / (w - 1)) * 2.0 - 1.0
    v = (v / (h - 1)) * 2.0 - 1.0

    img = np.ones((h, w, 4), dtype=np.float32)
    # Soft pastel pink pig face background
    r_center = np.sqrt((u / 0.95) ** 2 + (v / 0.90) ** 2)
    pink_hi = np.array([1.00, 0.78, 0.84], dtype=np.float32)
    pink_edge = np.array([0.94, 0.56, 0.66], dtype=np.float32)
    t = np.clip(r_center, 0.0, 1.0)
    img[..., :3] = pink_hi * (1.0 - 0.45 * t[..., None]) + pink_edge * (0.45 * t[..., None])

    # Subtle embroidered dashed stitch border near outer rim
    ang = np.arctan2(v, u)
    stitch = (np.sin(ang * 24.0) > 0.1).astype(np.float32)
    rim = _smoothstep(0.82, 0.86, r_center) * _smoothstep(0.95, 0.91, r_center) * stitch
    _blend_over(img, [0.85, 0.42, 0.52], rim * 0.85)

    # Rosy cheeks
    for sign in (-1.0, 1.0):
        rc = np.sqrt(((u - sign * 0.54) / 0.18) ** 2 + ((v + 0.14) / 0.12) ** 2)
        _blend_over(img, [0.98, 0.44, 0.55], np.exp(-2.5 * rc * rc) * 0.65)

    # Cute dark piggy eyes with white catchlights
    for sign in (-1.0, 1.0):
        re = np.sqrt(((u - sign * 0.36) / 0.115) ** 2 + ((v - 0.18) / 0.135) ** 2)
        _blend_over(img, [0.14, 0.07, 0.08], _smoothstep(1.06, 0.86, re))
        rh = np.sqrt(((u - (sign * 0.36 - 0.035)) / 0.042) ** 2 + ((v - 0.22) / 0.042) ** 2)
        _blend_over(img, [1.0, 1.0, 1.0], _smoothstep(1.1, 0.75, rh))

    # Oval coral-pink piggy snout in the center
    rs = np.sqrt((u / 0.34) ** 2 + ((v + 0.10) / 0.23) ** 2)
    _blend_over(img, [0.86, 0.44, 0.54], _smoothstep(1.09, 0.97, rs))
    _blend_over(img, [0.98, 0.62, 0.71], _smoothstep(0.97, 0.87, rs))
    # Two dark nostrils
    for sign in (-1.0, 1.0):
        rn = np.sqrt(((u - sign * 0.12) / 0.058) ** 2 + ((v + 0.10) / 0.095) ** 2)
        _blend_over(img, [0.36, 0.12, 0.18], _smoothstep(1.08, 0.84, rn))

    # Cute tiny smile below snout
    sm_r = np.sqrt((u / 0.18) ** 2 + ((v + 0.38) / 0.12) ** 2)
    smile = _smoothstep(0.84, 0.95, sm_r) * _smoothstep(1.12, 1.02, sm_r) * _smoothstep(-0.34, -0.42, v)
    _blend_over(img, [0.42, 0.14, 0.20], smile)

    _save_rgba_png(img, os.path.join(tex_dir, "T_FarmerBoy_PigPatch_BaseColor.png"), is_data=False)


def gen_fabric_and_leather_textures(tex_dir: str):
    """Red cotton shirt, yellow neckerchief, and warm brown leather (gloves & boots)."""
    h, w = 512, 512
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    # 1. Cherry Red Shirt
    cotton = (np.sin(u * 2 * math.pi * 90) * 0.5 + np.sin(v * 2 * math.pi * 90) * 0.5) * 0.025
    n1 = (_hash_noise(h, w, 24, 41) - 0.5) * 0.05
    shirt = np.ones((h, w, 4), dtype=np.float32)
    shirt[..., :3] = np.clip(np.array([0.82, 0.13, 0.11]) + (cotton + n1)[..., None], 0.0, 1.0)
    _save_rgba_png(shirt, os.path.join(tex_dir, "T_FarmerBoy_Shirt_BaseColor.png"), is_data=False)

    # 2. Sunny Yellow Neckerchief
    n2 = (_hash_noise(h, w, 24, 42) - 0.5) * 0.05
    neck = np.ones((h, w, 4), dtype=np.float32)
    neck[..., :3] = np.clip(np.array([0.97, 0.78, 0.16]) + (cotton + n2)[..., None], 0.0, 1.0)
    # Subtle warm orange stitched border accent near edges
    edge = _smoothstep(0.06, 0.02, np.minimum(v, 1.0 - v))
    _blend_over(neck, [0.88, 0.54, 0.10], edge * 0.55)
    _save_rgba_png(neck, os.path.join(tex_dir, "T_FarmerBoy_Neckerchief_BaseColor.png"), is_data=False)

    # 3. Warm Brown Leather (Gloves & Boots)
    pebble = _hash_noise(h, w, 8, 51) * 0.5 + _hash_noise(h, w, 24, 52) * 0.5
    leather = np.ones((h, w, 4), dtype=np.float32)
    l_dark = np.array([0.28, 0.14, 0.075], dtype=np.float32)
    l_hi = np.array([0.48, 0.26, 0.145], dtype=np.float32)
    leather[..., :3] = np.clip(l_dark * (1.0 - pebble[..., None]) + l_hi * pebble[..., None], 0.0, 1.0)
    _save_rgba_png(leather, os.path.join(tex_dir, "T_FarmerBoy_Leather_BaseColor.png"), is_data=False)

    l_rough = np.ones((h, w, 4), dtype=np.float32)
    rv = np.clip(0.56 - 0.16 * pebble, 0.34, 0.72)
    l_rough[..., 0] = rv
    l_rough[..., 1] = rv
    l_rough[..., 2] = rv
    _save_rgba_png(l_rough, os.path.join(tex_dir, "T_FarmerBoy_Leather_Roughness.png"), is_data=True)

    l_norm = _height_to_normal(pebble, strength=1.2)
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
    print(f"[generate_textures] Generated all PBR textures in {tex_dir}")


if __name__ == "__main__":
    default_dir = r"D:\ModelPigHappyPigFarm\chibi_characters\FarmerBoy\textures"
    generate_all_textures(default_dir)
