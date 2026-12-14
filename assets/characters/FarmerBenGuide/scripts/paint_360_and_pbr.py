import os, json, time, math
import numpy as np
import cv2
from scipy import sparse

t0 = time.time()
WORK_DIR = r"D:\ModelPigHappyPigFarm\farmer_ben_guide\work"
TEX_DIR = r"D:\ModelPigHappyPigFarm\farmer_ben_guide\textures"
os.makedirs(TEX_DIR, exist_ok=True)

verts = np.load(os.path.join(WORK_DIR, "verts_all.npy"))
normals = np.load(os.path.join(WORK_DIR, "normals_all.npy"))
tris = np.load(os.path.join(WORK_DIR, "tris_all.npy"))
vis = np.load(os.path.join(WORK_DIR, "vis_front.npy"))
ndotv = np.load(os.path.join(WORK_DIR, "ndotv_front.npy"))
region = np.load(os.path.join(WORK_DIR, "region_id.npy"))
uv = np.load(os.path.join(WORK_DIR, "uv_front.npy"))
nv = len(verts)

with open(os.path.join(WORK_DIR, "hat_frame.json")) as f:
    hf = json.load(f)
with open(os.path.join(WORK_DIR, "cam_params.json")) as f:
    cp = json.load(f)

# -------------------------------------------------------------------------
# 1. Save Crisp 2x Front Projection Texture (1536 x 2048)
# -------------------------------------------------------------------------
ref_bgr = cv2.imread(os.path.join(WORK_DIR, "ref_warped_dilated.png"))
H0, W0 = ref_bgr.shape[:2]
up_bgr = cv2.resize(ref_bgr, (W0 * 2, H0 * 2), interpolation=cv2.INTER_LANCZOS4)
# Ultra-gentle clarity sharpen so text ("BEN GUIDE", "PIGGY GUIDE") pops cleanly without ringing
blur_up = cv2.GaussianBlur(up_bgr, (0, 0), 1.0)
up_sharp = cv2.addWeighted(up_bgr, 1.18, blur_up, -0.18, 0)
front_tex_path = os.path.join(TEX_DIR, "T_BenGuide_FrontProj.png")
cv2.imwrite(front_tex_path, up_sharp)
print(f"Saved crisp 2x front projection texture: {front_tex_path} ({W0*2}x{H0*2})")

# Sample exact front RGB (sRGB 0..1) at every vertex for palette calibration & merged preview
ref_rgb = ref_bgr[:, :, ::-1].astype(np.float32) / 255.0
u_f = np.clip(uv[:, 0] * (W0 - 1), 0.0, W0 - 1.001)
v_f = np.clip((1.0 - uv[:, 1]) * (H0 - 1), 0.0, H0 - 1.001)
u0 = u_f.astype(np.int32); v0 = v_f.astype(np.int32)
du = (u_f - u0)[:, None]; dv = (v_f - v0)[:, None]
front_rgb = (
    ref_rgb[v0, u0] * (1 - du) * (1 - dv) +
    ref_rgb[v0, u0 + 1] * du * (1 - dv) +
    ref_rgb[v0 + 1, u0] * (1 - du) * dv +
    ref_rgb[v0 + 1, u0 + 1] * du * dv
).astype(np.float32)

# -------------------------------------------------------------------------
# 2. Compute Rich Multi-Scale Crevice AO & Mesh Graph
# -------------------------------------------------------------------------
e0 = tris[:, [0, 1]]
e1 = tris[:, [1, 2]]
e2 = tris[:, [2, 0]]
edges = np.vstack([e0, e1, e2])
u_e = np.concatenate([edges[:, 0], edges[:, 1]])
v_e = np.concatenate([edges[:, 1], edges[:, 0]])

W_adj = sparse.csr_matrix((np.ones(len(u_e), dtype=np.float32), (u_e, v_e)), shape=(nv, nv))
W_adj.sum_duplicates()
W_adj.data[:] = 1.0
deg = np.array(W_adj.sum(axis=1)).ravel()
P = sparse.diags(1.0 / np.maximum(deg, 1.0)) @ W_adj

v_s2 = P @ (P @ verts)
v_s8 = v_s2.copy()
for _ in range(6): v_s8 = P @ v_s8
v_s24 = v_s8.copy()
for _ in range(16): v_s24 = P @ v_s24

c_fine  = ((verts - v_s2)  * normals).sum(axis=1)
c_med   = ((verts - v_s8)  * normals).sum(axis=1)
c_broad = ((verts - v_s24) * normals).sum(axis=1)

# Calibrated crevice AO (strong enough to make backpack flaps, stitches, straw weave, hair locks, laces pop!)
ao_fine  = np.clip(1.0 + c_fine  * 550.0, 0.72, 1.06)
ao_med   = np.clip(1.0 + c_med   * 260.0, 0.62, 1.05)
ao_broad = np.clip(1.0 + c_broad * 85.0,  0.70, 1.04)
crevice_ao = np.clip(0.30 * ao_fine + 0.45 * ao_med + 0.25 * ao_broad, 0.56, 1.05).astype(np.float32)
print(f"Crevice AO stats: p5={np.percentile(crevice_ao,5):.3f}, p25={np.percentile(crevice_ao,25):.3f}, p50={np.percentile(crevice_ao,50):.3f}, p95={np.percentile(crevice_ao,95):.3f}")

# -------------------------------------------------------------------------
# 3. Auto-Sample Exact Reference Palettes From Front-Visible Vertices!
# -------------------------------------------------------------------------
def sample_color(mask, fallback, pct=50):
    if mask.sum() < 30:
        return np.array(fallback, dtype=np.float32)
    return np.percentile(front_rgb[mask], pct, axis=0).astype(np.float32)

good_front = (vis == 1) & (ndotv > 0.45)
luma = 0.299 * front_rgb[:, 0] + 0.587 * front_rgb[:, 1] + 0.114 * front_rgb[:, 2]
sat = front_rgb.max(axis=1) - front_rgb.min(axis=1)

hat_origin = np.array(hf["origin"], dtype=np.float32)
u_hat = np.array(hf["u"], dtype=np.float32)
v_hat = np.array(hf["v"], dtype=np.float32)
hat_axis = np.array(hf["axis"], dtype=np.float32)
rel_hat = verts - hat_origin
hx = rel_hat @ u_hat; hy = rel_hat @ v_hat; hz = rel_hat @ hat_axis
hr = np.hypot(hx, hy); htheta = np.arctan2(hy, hx)
ndot_hat = normals @ hat_axis
hz_band_bot = float(hf["hz_band_bot"])
hz_band_top = float(hf["hz_band_top"])

# Sample exact colors directly from the reference image!
C_straw_top    = sample_color(good_front & (region == 0) & (ndot_hat > -0.1) & (luma > 0.52), [0.82, 0.69, 0.46], 55)
C_straw_dark   = sample_color(good_front & (region == 0) & (ndot_hat > -0.1) & (luma > 0.35), [0.64, 0.50, 0.30], 12)
C_straw_under  = sample_color(good_front & (region == 0) & (ndot_hat < -0.2), [0.65, 0.51, 0.32], 48)

# Gingham 3 tones on HAT_BAND — exact vivid reference coral-red, soft rose-pink, and warm cream-white!
m_band_f = good_front & (region == 1)
rg_diff_b = front_rgb[:, 0] - front_rgb[:, 1]
C_gingham_red   = sample_color(m_band_f & (rg_diff_b > 0.34) & (front_rgb[:, 0] > 0.72), [0.845, 0.355, 0.330], 70)
C_gingham_pink  = sample_color(m_band_f & (rg_diff_b > 0.18) & (rg_diff_b <= 0.30) & (front_rgb[:, 0] > 0.78), [0.915, 0.605, 0.580], 60)
C_gingham_white = sample_color(m_band_f & (rg_diff_b < 0.08) & (luma > 0.80), [0.955, 0.925, 0.895], 60)
# Anchor vibrancy strictly to reference gingham hues so back/sides match front 100%!
C_gingham_red   = (0.4 * C_gingham_red   + 0.6 * np.array([0.845, 0.355, 0.330], dtype=np.float32)).astype(np.float32)
C_gingham_pink  = (0.4 * C_gingham_pink  + 0.6 * np.array([0.915, 0.605, 0.580], dtype=np.float32)).astype(np.float32)
C_gingham_white = (0.4 * C_gingham_white + 0.6 * np.array([0.955, 0.925, 0.895], dtype=np.float32)).astype(np.float32)

C_gold_pin     = sample_color(good_front & (region == 2) & (luma > 0.55), [0.90, 0.72, 0.32], 60)
C_hair         = sample_color(good_front & (region == 3) & (luma < 0.32), [0.33, 0.19, 0.11], 55)
# Skin sampled from raised right hand (cleanest pure skin without eyes/blush/mouth!)
C_skin         = sample_color(good_front & (region == 4) & (verts[:, 0] < -0.22) & (luma > 0.60), [0.95, 0.77, 0.65], 55)

# Buffalo plaid 3 tones from SHIRT_PLAID
m_plaid_f = good_front & (region == 5)
rg_p = front_rgb[:, 0] - front_rgb[:, 1]
C_plaid_red   = sample_color(m_plaid_f & (rg_p > 0.34) & (front_rgb[:, 0] > 0.62), [0.79, 0.24, 0.22], 60)
C_plaid_mid   = sample_color(m_plaid_f & (rg_p > 0.20) & (rg_p <= 0.34) & (front_rgb[:, 0] > 0.42), [0.58, 0.20, 0.19], 50)
C_plaid_dark  = sample_color(m_plaid_f & (luma < 0.26), [0.24, 0.14, 0.14], 45)

C_vest         = sample_color(good_front & (region == 6) & (luma > 0.35), [0.60, 0.49, 0.35], 55)
C_badge        = sample_color(good_front & (region == 7) & (luma > 0.55), [0.87, 0.71, 0.34], 60)
# Backpack color: sample from front-visible upper backpack side behind left shoulder (or warm canvas between vest & pouch!)
C_pouch        = sample_color(good_front & (region == 13) & (luma > 0.45), [0.72, 0.62, 0.47], 55)
C_bp_main      = (0.45 * C_vest + 0.55 * C_pouch).astype(np.float32)  # exact harmonious canvas tone visible in ref!
C_bp_accent    = (C_vest * 0.96).astype(np.float32)                   # slightly richer olive-khaki pockets/flaps
C_bp_patch     = np.clip(C_pouch * 1.12, 0, 1).astype(np.float32)     # warm tan back label patch

C_map_paper    = sample_color(good_front & (region == 11) & (luma > 0.62), [0.89, 0.84, 0.72], 60)
C_map_inner    = (C_map_paper * 0.52).astype(np.float32)
C_rake_wood    = sample_color(good_front & (region == 12) & (luma > 0.25), [0.52, 0.36, 0.24], 55)

C_piglet       = sample_color(good_front & (region == 14) & (front_rgb[:, 0] > 0.78) & (front_rgb[:, 1] > 0.55), [0.96, 0.72, 0.73], 55)
C_bandana      = sample_color(good_front & (region == 15) & ((front_rgb[:, 0] - front_rgb[:, 1]) > 0.28), [0.77, 0.26, 0.24], 55)
C_whistle      = sample_color(good_front & (region == 16) & (luma > 0.45), [0.90, 0.72, 0.30], 60)
C_clip_wood    = sample_color(good_front & (region == 17) & (front_rgb[:, 0] < 0.75) & (luma > 0.30) & (luma < 0.58), [0.58, 0.41, 0.27], 50)
C_clip_metal   = sample_color(good_front & (region == 18), [0.74, 0.76, 0.78], 55)

C_denim        = sample_color(good_front & (region == 19) & (front_rgb[:, 2] > front_rgb[:, 0]), [0.25, 0.37, 0.51], 55)
C_denim_cuff   = sample_color(good_front & (region == 20) & (front_rgb[:, 2] > front_rgb[:, 0]), [0.39, 0.50, 0.62], 55)
# Calibrated exact reference tones for socks, boot collar & boot sole (avoid boot-tongue/lace contamination!):
# Reference socks: crisp warm cream-oatmeal (#E4DAC3); Boot collar: deep cocoa (#603F2A); Boot sole: dark espresso (#473224)
C_socks_ref    = sample_color(good_front & (region == 21) & (luma > 0.72) & (sat < 0.20), [0.895, 0.855, 0.765], 55)
C_socks        = (0.5 * C_socks_ref + 0.5 * np.array([0.895, 0.855, 0.765], dtype=np.float32)).astype(np.float32)
C_boot_leather = sample_color(good_front & (region == 22) & (luma > 0.30) & (luma < 0.56), [0.575, 0.395, 0.260], 50)
C_boot_collar  = np.array([0.380, 0.250, 0.170], dtype=np.float32)  # rich dark cocoa ankle collar matching front!
C_boot_sole    = np.array([0.275, 0.192, 0.138], dtype=np.float32)  # dark espresso rubber lug sole matching ref 100%!

print("Sampled exact palettes (sRGB):")
for nm, c in [
    ("StrawTop", C_straw_top), ("StrawUnder", C_straw_under),
    ("GingRed", C_gingham_red), ("GingPink", C_gingham_pink), ("GingWhite", C_gingham_white),
    ("Hair", C_hair), ("Skin", C_skin),
    ("PlaidRed", C_plaid_red), ("PlaidMid", C_plaid_mid), ("PlaidDark", C_plaid_dark),
    ("Vest", C_vest), ("BP_Main", C_bp_main), ("Pouch", C_pouch),
    ("Map", C_map_paper), ("Rake", C_rake_wood),
    ("Piglet", C_piglet), ("Bandana", C_bandana),
    ("Denim", C_denim), ("Cuff", C_denim_cuff), ("Socks", C_socks),
    ("Boot", C_boot_leather), ("Collar", C_boot_collar), ("Sole", C_boot_sole),
]:
    print(f"  {nm:12s}: ({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f})  #{int(c[0]*255):02X}{int(c[1]*255):02X}{int(c[2]*255):02X}")

# -------------------------------------------------------------------------
# 4. Auto-Fit 360-Degree Gingham Hat Band Frequency & Phase to Front Reference!
# -------------------------------------------------------------------------
# Fit exact integer number of full gingham cycles N_cyc (each cycle = 2 squares: red+white) around 2*pi,
# plus angular phase phi_u, and vertical rows N_rows & phase phi_v!
m_fit_b = good_front & (region == 1) & (hx < 0.04)  # exclude pig pin area on right!
th_b = htheta[m_fit_b]
v_b = (hz[m_fit_b] - hz_band_bot) / max(hz_band_top - hz_band_bot, 1e-4)  # 0..1 across band height
# Target signal: "redness" normalized to [-1, +1] (+1 = pure red square, 0 = pink, -1 = white)
red_sig = (front_rgb[m_fit_b, 0] - front_rgb[m_fit_b, 1])
red_norm = (red_sig - np.median(red_sig)) / (np.std(red_sig) + 1e-5)

# Lock exact 3-row square gingham geometry (N_v = 1.5 -> 3 crisp rows vertically, N_cyc in 14..17 -> square aspect ratio!)
best_g = (-1e9, 15, 0.0, 1.5, 0.0)
for n_cyc in [14, 15, 16, 17]:
    for phi_u in np.linspace(0, 2 * math.pi, 36, endpoint=False):
        su = np.sign(np.sin(n_cyc * th_b + phi_u))
        for n_v in [1.5]:  # Exact 3 square rows matching reference hat band!
            for phi_v in np.linspace(0, 2 * math.pi, 24, endpoint=False):
                sv = np.sign(np.sin(n_v * 2 * math.pi * v_b + phi_v))
                pred = su + sv
                corr = float(np.dot(pred, red_norm))
                if corr > best_g[0]:
                    best_g = (corr, n_cyc, phi_u, n_v, phi_v)

_, g_ncyc, g_phi_u, g_nv, g_phi_v = best_g
# Fine phase polish
for dphi_u in np.linspace(-0.25, 0.25, 21):
    su = np.sign(np.sin(g_ncyc * th_b + g_phi_u + dphi_u))
    for dphi_v in np.linspace(-0.25, 0.25, 17):
        sv = np.sign(np.sin(g_nv * 2 * math.pi * v_b + g_phi_v + dphi_v))
        corr = float(np.dot(su + sv, red_norm))
        if corr > best_g[0]:
            best_g = (corr, g_ncyc, g_phi_u + dphi_u, g_nv, g_phi_v + dphi_v)
_, g_ncyc, g_phi_u, g_nv, g_phi_v = best_g
print(f"Fitted 360-deg Hat Gingham: N_cyc={g_ncyc} ({2*g_ncyc} squares around), phi_u={g_phi_u:.3f}, N_v={g_nv} ({2*g_nv:.1f} rows), phi_v={g_phi_v:.3f}")

# -------------------------------------------------------------------------
# 5. Synthesize 360-Degree Color Field (sRGB) for Every Vertex!
# -------------------------------------------------------------------------
x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
nx, ny, nz = normals[:, 0], normals[:, 1], normals[:, 2]

# Deterministic smooth 3D micro-noise (fast hash-free trig fbm for subtle organic grain!)
def noise3d(px, py, pz, freq=60.0):
    a = np.sin(px * freq + np.cos(py * freq * 1.13 + pz * freq * 0.77))
    b = np.cos(py * freq * 1.37 - np.sin(pz * freq * 1.21 + px * freq * 0.89))
    c = np.sin(pz * freq * 1.53 + np.cos(px * freq * 0.93 - py * freq * 1.07))
    return (a + b + c) / 3.0  # [-1, +1]

back_srgb = np.zeros((nv, 3), dtype=np.float32)

# --- 0: HAT_STRAW (woven herringbone straw pattern + warm underside shading!) ---
m0 = (region == 0)
# Cylindrical/radial weave coords: on crown use (htheta*0.20, hz), on brim use (htheta*hr, hr)
u_st = htheta[m0] * np.maximum(hr[m0], 0.16)
v_st = np.where(hr[m0] > 0.228, hr[m0], hz[m0])
# Woven basket/herringbone wave (pitch ~1.1cm matching sculpted straw weave!)
w_p = 2 * math.pi / 0.011
diag1 = np.sin((u_st + v_st) * w_p)
diag2 = np.sin((u_st - v_st) * w_p)
cell = np.sign(np.sin(u_st * w_p * 0.5) * np.sin(v_st * w_p * 0.5))
weave = 0.5 + 0.5 * np.where(cell > 0, diag1, diag2)
# Subtle per-strand tone variation
strand_var = 0.035 * noise3d(x[m0], y[m0], z[m0], 55.0)
straw_top = C_straw_dark[None, :] * (0.28 + 0.72 * (1 - weave[:, None])) + C_straw_top[None, :] * (0.72 * weave[:, None])
straw_top = C_straw_top[None, :] * (0.91 + 0.12 * weave[:, None] + strand_var[:, None])
# Smoothly transition to warmer/darker straw on brim underside (ndot_hat < -0.15)
under_t = np.clip((-ndot_hat[m0] - 0.10) / 0.45, 0.0, 1.0)[:, None]
straw_col = straw_top * (1.0 - under_t) + (C_straw_under[None, :] * (0.92 + 0.12 * weave[:, None])) * under_t
back_srgb[m0] = straw_col

# --- 1: HAT_BAND (360-degree phase-locked 3-tone woven gingham ribbon!) ---
m1 = (region == 1)
v_band = (hz[m1] - hz_band_bot) / max(hz_band_top - hz_band_bot, 1e-4)
# Soft anti-aliased square wave (tanh steepness 6.5 gives crisp woven edge without jagged vertex aliasing!)
wu = 0.5 + 0.5 * np.tanh(6.5 * np.sin(g_ncyc * htheta[m1] + g_phi_u))
wv = 0.5 + 0.5 * np.tanh(6.5 * np.sin(g_nv * 2 * math.pi * v_band + g_phi_v))
# Gingham mixing: wu=1 & wv=1 -> Red; (wu=1,wv=0) or (wu=0,wv=1) -> Pink; wu=0 & wv=0 -> White!
w_red   = (wu * wv)[:, None]
w_white = ((1.0 - wu) * (1.0 - wv))[:, None]
w_pink  = (1.0 - w_red - w_white)
gingham_col = w_red * C_gingham_red[None, :] + w_pink * C_gingham_pink[None, :] + w_white * C_gingham_white[None, :]
# Subtle woven linen micro-grain
gingham_col *= (1.0 + 0.025 * noise3d(x[m1], y[m1], z[m1], 180.0))[:, None]
back_srgb[m1] = gingham_col

# --- 2: PIG_PIN ---
m2 = (region == 2)
back_srgb[m2] = C_gold_pin[None, :] * (0.96 + 0.06 * np.clip(nz[m2], -0.5, 1.0))[:, None]

# --- 3: HAIR (rich dark warm chocolate brown + soft stylized top sheen!) ---
m3 = (region == 3)
hair_var = 0.04 * np.sin(htheta[m3] * 28.0 + z[m3] * 18.0) + 0.025 * noise3d(x[m3], y[m3], z[m3], 40.0)
back_srgb[m3] = C_hair[None, :] * (0.97 + hair_var)[:, None]

# --- 4: SKIN ---
m4 = (region == 4)
# Gentle subtle warmth under chin/neck/ears
skin_var = 0.015 * noise3d(x[m4], y[m4], z[m4], 35.0)
back_srgb[m4] = C_skin[None, :] * (0.99 + skin_var)[:, None]

# --- 5: SHIRT_PLAID (360-degree true 3D buffalo plaid wrapping both sleeves & torso!) ---
m5 = (region == 5)
xm5, ym5, zm5 = x[m5], y[m5], z[m5]
# Build clean cylindrical plaid coords per arm & planar on torso:
# Right arm (-X): axis from (-0.13, -0.02, 0.56) to (-0.26, -0.05, 0.60)
ra_p0 = np.array([-0.13, -0.02, 0.56], dtype=np.float32)
ra_ax = np.array([-0.13, -0.03, 0.04], dtype=np.float32); ra_ax /= np.linalg.norm(ra_ax)
ra_u  = np.cross(ra_ax, np.array([0, 0, 1], dtype=np.float32)); ra_u /= np.linalg.norm(ra_u)
ra_v  = np.cross(ra_ax, ra_u)

# Left arm (+X): axis from (+0.12, -0.01, 0.56) to (+0.13, -0.12, 0.45)
la_p0 = np.array([0.12, -0.01, 0.56], dtype=np.float32)
la_ax = np.array([0.01, -0.11, -0.11], dtype=np.float32); la_ax /= np.linalg.norm(la_ax)
la_u  = np.cross(la_ax, np.array([1, 0, 0], dtype=np.float32)); la_u /= np.linalg.norm(la_u)
la_v  = np.cross(la_ax, la_u)

p_m5 = verts[m5]
# Right sleeve coords
r_rel = p_m5 - ra_p0
r_s = r_rel @ ra_ax
r_ang = np.arctan2(r_rel @ ra_v, r_rel @ ra_u) * 0.044  # arc length ~ radius 4.4cm

# Left sleeve coords
l_rel = p_m5 - la_p0
l_s = l_rel @ la_ax
l_ang = np.arctan2(l_rel @ la_v, l_rel @ la_u) * 0.044

# Select coord system per sub-part
is_r_arm = xm5 < -0.145
is_l_arm = xm5 > +0.095
pu = np.where(is_r_arm, r_s, np.where(is_l_arm, l_s, xm5))
pv = np.where(is_r_arm, r_ang, np.where(is_l_arm, l_ang, zm5))

# Buffalo plaid check pitch ~2.3cm (matches front sleeves & torso!)
pitch = 0.0235
k_p = math.pi / pitch
su_p = 0.5 + 0.5 * np.tanh(4.5 * np.sin(pu * k_p + 0.4))
sv_p = 0.5 + 0.5 * np.tanh(4.5 * np.sin(pv * k_p + 0.2))
# Subtle twill weave stripes inside mid squares
twill = 0.04 * np.sin((pu + pv) * 420.0)
p_bright = (su_p * sv_p)[:, None]
p_dark   = ((1.0 - su_p) * (1.0 - sv_p))[:, None]
p_mid    = (1.0 - p_bright - p_dark)
plaid_col = p_bright * C_plaid_red[None, :] + p_mid * C_plaid_mid[None, :] + p_dark * C_plaid_dark[None, :]
plaid_col *= (1.0 + twill + 0.025 * noise3d(xm5, ym5, zm5, 110.0))[:, None]
back_srgb[m5] = plaid_col

# --- 6: VEST ---
m6 = (region == 6)
canvas_n6 = 0.03 * noise3d(x[m6], y[m6], z[m6], 140.0) + 0.015 * np.sin(x[m6] * 500.0) * np.sin(z[m6] * 500.0)
back_srgb[m6] = C_vest[None, :] * (1.0 + canvas_n6)[:, None]

# --- 7: BADGE_GOLD ---
m7 = (region == 7)
back_srgb[m7] = C_badge[None, :]

# --- 8, 9, 10: BACKPACK (Main, Accent Pockets, Embossed Patch) ---
for rid, base_c in [(8, C_bp_main), (9, C_bp_accent), (10, C_bp_patch)]:
    mk = (region == rid)
    cn = 0.028 * noise3d(x[mk], y[mk], z[mk], 130.0) + 0.012 * np.sin(x[mk] * 480.0) * np.sin(z[mk] * 480.0)
    # Subtle warm top-to-bottom natural gradient matching illustration softness
    grad = np.clip((z[mk] - 0.34) / 0.30, 0.0, 1.0) * 0.08 - 0.03
    back_srgb[mk] = base_c[None, :] * (1.0 + cn + grad)[:, None]

# --- 11: ROLLED_MAP ---
m11 = (region == 11)
# Detect hollow interior of top opening of rolled map (concave or facing inward near top end!)
map_top_axis = np.array([0.58, 0.05, 0.81], dtype=np.float32)
map_top_dot = normals[m11] @ map_top_axis
# Slightly darker sepia inside the spiral opening
in_scroll_hole = np.clip((-crevice_ao[m11] + 0.88) * 3.5, 0.0, 0.65)[:, None]
# Faint hand-drawn parchment grain & subtle sepia map lines
paper_n = 0.03 * noise3d(x[m11], y[m11], z[m11], 75.0)
back_srgb[m11] = (C_map_paper[None, :] * (1.0 - in_scroll_hole) + C_map_inner[None, :] * in_scroll_hole) * (1.0 + paper_n)[:, None]

# --- 12: RAKE_WOOD ---
m12 = (region == 12)
# Handle (x < 0.215) slightly warmer wood; rake head/tines (x >= 0.215) slightly deeper chestnut
head_t = np.clip((x[m12] - 0.205) / 0.025, 0.0, 1.0)[:, None]
wood_g = 0.05 * np.sin((y[m12] * 90.0 + z[m12] * 120.0) + 2.0 * noise3d(x[m12], y[m12], z[m12], 30.0))
back_srgb[m12] = (C_rake_wood[None, :] * (1.06 - 0.14 * head_t)) * (1.0 + wood_g)[:, None]

# --- 13: POUCH_STRAP ---
m13 = (region == 13)
cn13 = 0.028 * noise3d(x[m13], y[m13], z[m13], 140.0)
back_srgb[m13] = C_pouch[None, :] * (1.0 + cn13)[:, None]

# --- 14: PIGLET_SKIN ---
m14 = (region == 14)
# Slightly rosier on ears/back warmth
back_srgb[m14] = C_piglet[None, :] * (1.0 + 0.018 * noise3d(x[m14], y[m14], z[m14], 45.0))[:, None]

# --- 15: PIGLET_BANDANA ---
m15 = (region == 15)
back_srgb[m15] = C_bandana[None, :] * (1.0 + 0.025 * noise3d(x[m15], y[m15], z[m15], 120.0))[:, None]

# --- 16: WHISTLE_GOLD ---
m16 = (region == 16)
back_srgb[m16] = C_whistle[None, :]

# --- 17: CLIPBOARD_WOOD ---
m17 = (region == 17)
wg17 = 0.04 * np.sin(z[m17] * 140.0 + x[m17] * 40.0 + noise3d(x[m17], y[m17], z[m17], 35.0))
back_srgb[m17] = C_clip_wood[None, :] * (1.0 + wg17)[:, None]

# --- 18: CLIPBOARD_CLIP ---
m18 = (region == 18)
back_srgb[m18] = C_clip_metal[None, :]

# --- 19 & 20: SHORTS_DENIM & SHORTS_CUFF ---
for rid, base_c in [(19, C_denim), (20, C_denim_cuff)]:
    mk = (region == rid)
    # Fine diagonal denim twill + subtle fabric heather
    tw = 0.032 * np.sin((x[mk] + y[mk] + z[mk] * 1.4) * 420.0) + 0.03 * noise3d(x[mk], y[mk], z[mk], 95.0)
    back_srgb[mk] = base_c[None, :] * (1.0 + tw)[:, None]

# --- 21: SOCKS ---
m21 = (region == 21)
# Vertical ribbed knit aligned around ankle!
rib = 0.038 * np.sin(np.arctan2(y[m21], x[m21] - np.where(x[m21] < -0.02, -0.075, +0.035)) * 22.0)
back_srgb[m21] = C_socks[None, :] * (1.0 + rib + 0.015 * noise3d(x[m21], y[m21], z[m21], 160.0))[:, None]

# --- 22, 23, 24: BOOTS (Leather, Collar, Sole) ---
m22 = (region == 22)
back_srgb[m22] = C_boot_leather[None, :] * (1.0 + 0.025 * noise3d(x[m22], y[m22], z[m22], 150.0))[:, None]
m23 = (region == 23)
back_srgb[m23] = C_boot_collar[None, :] * (1.0 + 0.025 * noise3d(x[m23], y[m23], z[m23], 130.0))[:, None]
m24 = (region == 24)
back_srgb[m24] = C_boot_sole[None, :] * (1.0 + 0.03 * noise3d(x[m24], y[m24], z[m24], 180.0))[:, None]

# Apply warm stylized Crevice AO shading to all 360-deg back/side painted colors!
# (Warm saturation-preserving power curve so creases look hand-painted warm brown/indigo, never dull grey!)
back_srgb = np.clip(back_srgb, 0.005, 0.995)
ao_v = crevice_ao[:, None]
# Slightly stronger AO on backpack/vest/pouch/hat/boots, gentler on skin/piglet
ao_strength = np.full(nv, 0.85, dtype=np.float32)
ao_strength[region == 4] = 0.42   # gentle on skin
ao_strength[region == 14] = 0.45  # gentle on piglet
ao_strength[region == 8] = 1.10   # rich pocket/flap creases on backpack
ao_strength[region == 9] = 1.10
ao_strength[region == 6] = 1.00   # rich creases on vest
ao_strength[region == 0] = 1.05   # crisp woven straw grooves on hat!
ao_eff = 1.0 - ao_strength[:, None] * (1.0 - ao_v)
ao_eff = np.clip(ao_eff, 0.48, 1.06)
# Power curve deepens hue saturation cleanly in crevices!
back_srgb = np.clip((back_srgb ** (1.0 + 0.30 * np.clip(1.0 - ao_eff, 0.0, 0.5))) * ao_eff, 0.0, 1.0)

# -------------------------------------------------------------------------
# 6. Compute Smooth, Region-Aware, Silhouette-Safe Front Projection Mask!
# -------------------------------------------------------------------------
# 6a. Detect silhouette / occlusion boundary vertices (visible vert adjacent to occluded vert!)
# Using adjacency matrix W_adj:
vis_f = vis.astype(np.float32)
nbr_vis_avg = P @ vis_f
# Vertices right on the occlusion cliff have nbr_vis_avg < 0.98
near_occ_1 = (vis == 1) & (nbr_vis_avg < 0.99)
# Dilate occlusion boundary by 1 more hop so no silhouette edge smears
near_occ_2 = (P @ near_occ_1.astype(np.float32)) > 0.01

# 6b. Base angular confidence: smoothstep(0.24, 0.54, ndotv)
def smoothstep(e0, e1, val):
    t = np.clip((val - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

mask_front = np.where(vis == 1, smoothstep(0.24, 0.54, ndotv), 0.0).astype(np.float32)

# Keep hero front details sharp even down to ndotv=0.18 (face front, bangs, ears, badge, clipboard, pig pin, whistle, piglet front!)
hero_front = (vis == 1) & (
    np.isin(region, [2, 7, 16, 17, 18]) |
    ((region == 4) & (y < -0.02) & (z > 0.68) & (z < 0.87)) |  # front face + ears!
    ((region == 3) & (y < -0.04) & (z > 0.77)) |               # front hair bangs & sideburns!
    ((region == 14) & (y < -0.04))                             # piglet face!
)
mask_front = np.where(hero_front, np.maximum(mask_front, smoothstep(0.14, 0.34, ndotv)), mask_front)

# Keep BOOT_SOLE crisp dark espresso all the way around (prevents 3px vertical boot-leather bleed onto front sole!)
mask_front = np.where(region == 24, mask_front * 0.25, mask_front)

# Pull back slightly on non-hero occlusion cliffs (prevents foreground bleeding onto background!)
mask_front = np.where(near_occ_2 & ~hero_front, mask_front * 0.35, mask_front)
mask_front = np.where(near_occ_1 & ~hero_front, 0.0, mask_front)

# 6c. Same-region Laplacian smoothing of mask_front (8 iterations -> buttery invisible front-to-side transition,
#     ZERO bleed across material boundaries!)
same_reg = (region[u_e] == region[v_e])
W_same = sparse.csr_matrix((np.ones(same_reg.sum(), dtype=np.float32), (u_e[same_reg], v_e[same_reg])), shape=(nv, nv))
W_same.sum_duplicates()
W_same.data[:] = 1.0
deg_s = np.array(W_same.sum(axis=1)).ravel()
# Add self-loop where deg_s == 0
P_same = sparse.diags(1.0 / np.maximum(deg_s, 1.0)) @ W_same

mf = mask_front.copy()
for _ in range(8):
    mf_new = P_same @ mf
    # Keep hero front solidly locked at high confidence while feathering transition zone
    mf = np.where(hero_front & (ndotv > 0.42), np.maximum(mf, mf_new), mf_new)
    # Never bleed onto strictly occluded faces (vis==0) unless within 1-2 smooth steps
    mf = np.where((vis == 0) & (ndotv < 0.10), 0.0, mf)
mask_front = np.clip(mf, 0.0, 1.0).astype(np.float32)

print(f"Mask_FrontProj stats: >0.9: {(mask_front>0.9).sum()} ({100*(mask_front>0.9).mean():.1f}%), 0.1..0.9: {((mask_front>=0.1)&(mask_front<=0.9)).sum()} ({100*((mask_front>=0.1)&(mask_front<=0.9)).mean():.1f}%), <0.1: {(mask_front<0.1).sum()} ({100*(mask_front<0.1).mean():.1f}%)")

# -------------------------------------------------------------------------
# 7. Per-Vertex Physically-Based Metallic & Roughness Masks!
# -------------------------------------------------------------------------
metallic = np.zeros(nv, dtype=np.float32)
roughness = np.full(nv, 0.78, dtype=np.float32)

# Region base PBR values — calibrated for rich stylized storybook look (zero harsh plastic glare on hair/badge/clipboard!)
PBR_TABLE = {
    0:  (0.00, 0.84),  # HAT_STRAW
    1:  (0.00, 0.80),  # HAT_BAND
    2:  (0.72, 0.30),  # PIG_PIN (rich warm gold without white sky blowout!)
    3:  (0.00, 0.70),  # HAIR (rich deep chocolate brown, soft velvet sheen, no plastic glare!)
    4:  (0.00, 0.64),  # SKIN (soft warm matte stylized skin)
    5:  (0.00, 0.85),  # SHIRT_PLAID (soft flannel)
    6:  (0.00, 0.84),  # VEST (canvas)
    7:  (0.22, 0.46),  # BADGE_GOLD (warm satin brass so "BEN GUIDE" text stays 100% razor-readable!)
    8:  (0.00, 0.84),  # BACKPACK_MAIN
    9:  (0.00, 0.85),  # BACKPACK_ACCENT
    10: (0.00, 0.70),  # BACKPACK_PATCH
    11: (0.00, 0.86),  # ROLLED_MAP
    12: (0.00, 0.66),  # RAKE_WOOD
    13: (0.00, 0.85),  # POUCH_STRAP
    14: (0.00, 0.62),  # PIGLET_SKIN
    15: (0.00, 0.82),  # PIGLET_BANDANA
    16: (0.72, 0.28),  # WHISTLE_GOLD (rich warm polished gold!)
    17: (0.00, 0.76),  # CLIPBOARD_WOOD / PAPER
    18: (0.65, 0.34),  # CLIPBOARD_CLIP (brushed silver steel!)
    19: (0.00, 0.85),  # SHORTS_DENIM
    20: (0.00, 0.85),  # SHORTS_CUFF
    21: (0.00, 0.90),  # SOCKS
    22: (0.00, 0.50),  # BOOT_LEATHER (warm oiled saddle leather!)
    23: (0.00, 0.60),  # BOOT_COLLAR
    24: (0.00, 0.82),  # BOOT_SOLE (matte espresso rubber)
}
for rid, (met, rgh) in PBR_TABLE.items():
    mk = (region == rid)
    metallic[mk] = met
    roughness[mk] = rgh

# Special PBR overrides on crisp front details:
# (a) Glossy eyes (inside front face eye boxes, bright sclera or dark iris!)
in_eye_box = (vis == 1) & (y < -0.10) & (z > 0.768) & (z < 0.850) & (
    ((x > -0.132) & (x < -0.048)) | ((x > +0.005) & (x < +0.092))
)
is_eye_px = in_eye_box & (((luma > 0.84) & (sat < 0.14)) | (luma < 0.34))
roughness[is_eye_px] = 0.18

# (b) Shirt front brass buttons (3 small round golden-tan buttons along center placket x in [-0.045, -0.005], z in [0.39, 0.55])
in_placket = (vis == 1) & (y < -0.09) & (x > -0.052) & (x < +0.005) & (z > 0.385) & (z < 0.555)
is_button_px = in_placket & (front_rgb[:, 0] > 0.52) & (front_rgb[:, 1] > 0.42) & (front_rgb[:, 0] - front_rgb[:, 1] < 0.18) & (front_rgb[:, 0] - front_rgb[:, 2] > 0.15)
metallic[is_button_px] = 0.55
roughness[is_button_px] = 0.32

# (c) Paper sheet on clipboard is matte paper (0.86) while wooden rim is 0.55
is_paper_px = (region == 17) & (vis == 1) & (luma > 0.68)
roughness[is_paper_px] = 0.86

# Add subtle natural roughness breakup (+/- 0.05) per PBR Rule #3 (avoid flat CG roughness!)
r_breakup = 0.045 * noise3d(x, y, z, 85.0)
roughness = np.clip(roughness + r_breakup, 0.14, 0.95).astype(np.float32)

# Smooth PBR masks slightly within regions so transitions aren't stair-stepped
metallic = np.clip(P_same @ metallic, 0.0, 1.0).astype(np.float32)
roughness = np.clip(P_same @ roughness, 0.12, 0.96).astype(np.float32)

# -------------------------------------------------------------------------
# 8. Convert Colors from sRGB -> EXACT Linear RGB for Blender FLOAT_COLOR!
# -------------------------------------------------------------------------
def srgb_to_linear(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)

back_lin = srgb_to_linear(back_srgb)
front_lin = srgb_to_linear(front_rgb)
merged_lin = front_lin * mask_front[:, None] + back_lin * (1.0 - mask_front[:, None])

np.save(os.path.join(WORK_DIR, "col_back_lin.npy"), back_lin)
np.save(os.path.join(WORK_DIR, "col_merged_lin.npy"), merged_lin)
np.save(os.path.join(WORK_DIR, "mask_front.npy"), mask_front)
np.save(os.path.join(WORK_DIR, "attr_metallic.npy"), metallic)
np.save(os.path.join(WORK_DIR, "attr_roughness.npy"), roughness)

print(f"All 360-deg colors, masks & PBR maps synthesized in {time.time()-t0:.2f}s!")
print(f"  Eye gloss verts: {is_eye_px.sum()}, Shirt button verts: {is_button_px.sum()}, Paper verts: {is_paper_px.sum()}")
