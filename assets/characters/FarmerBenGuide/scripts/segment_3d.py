import os, json, time, math
import numpy as np
import cv2
from scipy import sparse
from scipy.sparse.csgraph import dijkstra

t0 = time.time()
WORK_DIR = r"D:\ModelPigHappyPigFarm\farmer_ben_guide\work"

verts = np.load(os.path.join(WORK_DIR, "verts_all.npy"))
normals = np.load(os.path.join(WORK_DIR, "normals_all.npy"))
tris = np.load(os.path.join(WORK_DIR, "tris_all.npy"))
vis = np.load(os.path.join(WORK_DIR, "vis_front.npy"))
ndotv = np.load(os.path.join(WORK_DIR, "ndotv_front.npy"))
concave = np.load(os.path.join(WORK_DIR, "concave.npy"))
nv = len(verts)

with open(os.path.join(WORK_DIR, "cam_params.json")) as f:
    cp = json.load(f)
with open(os.path.join(WORK_DIR, "hat_frame.json")) as f:
    hf = json.load(f)

ref_bgr = cv2.imread(os.path.join(WORK_DIR, "ref_warped_dilated.png"))
ref_rgb = ref_bgr[:, :, ::-1].astype(np.float32) / 255.0
H, W = ref_rgb.shape[:2]

# Project vertices to camera pixels
yaw, pitch, roll, cam_dist, focal_px, cx, cy = cp["params"]
vcenter = np.array(cp["vcenter"], dtype=np.float64)
cy_a, sy_a = math.cos(yaw), math.sin(yaw)
cp_a, sp_a = math.cos(pitch), math.sin(pitch)
cr_a, sr_a = math.cos(roll), math.sin(roll)
Rz = np.array([[cy_a, -sy_a, 0], [sy_a, cy_a, 0], [0, 0, 1]])
Rx = np.array([[1, 0, 0], [0, cp_a, -sp_a], [0, sp_a, cp_a]])
Ry = np.array([[cr_a, 0, sr_a], [0, 1, 0], [-sr_a, 0, cr_a]])
R = Ry @ Rx @ Rz

p_cam = (verts.astype(np.float64) - vcenter) @ R.T
depth = np.maximum(0.2, p_cam[:, 1] + cam_dist)
u_px = (focal_px * (p_cam[:, 0] / depth) + cx).astype(np.float32)
v_px = (-focal_px * (p_cam[:, 2] / depth) + cy).astype(np.float32)

uv_u = np.clip(u_px / W, 0.0, 1.0)
uv_v = np.clip(1.0 - v_px / H, 0.0, 1.0)
np.save(os.path.join(WORK_DIR, "uv_front.npy"), np.stack([uv_u, uv_v], axis=1).astype(np.float32))

ui = np.clip(np.round(u_px).astype(np.int32), 0, W - 1)
vi = np.clip(np.round(v_px).astype(np.int32), 0, H - 1)
front_rgb = ref_rgb[vi, ui]
luma = 0.299 * front_rgb[:, 0] + 0.587 * front_rgb[:, 1] + 0.114 * front_rgb[:, 2]
sat = front_rgb.max(axis=1) - front_rgb.min(axis=1)

# Hat-local coordinates
hat_origin = np.array(hf["origin"], dtype=np.float32)
u_hat = np.array(hf["u"], dtype=np.float32)
v_hat = np.array(hf["v"], dtype=np.float32)
hat_axis = np.array(hf["axis"], dtype=np.float32)

rel_hat = verts - hat_origin
hx = rel_hat @ u_hat
hy = rel_hat @ v_hat
hz = rel_hat @ hat_axis
hr = np.hypot(hx, hy)
ndot_hat = normals @ hat_axis

# Exact sculpted hat band from measured concave grooves:
# Top groove peak at hz = -0.153, bottom groove peak at hz = -0.200!
hz_band_bot = -0.199
hz_band_top = -0.153
band_clean = (hz >= hz_band_bot + 0.004) & (hz <= hz_band_top - 0.004) & (hr > 0.19) & (hr < 0.245) & ~((hx > 0.03) & (hy < -0.10))
r_band_med = float(np.median(hr[band_clean]))

# Pig pin: protruding bump on front-right of hat band
pin_protrude = (hz > hz_band_bot - 0.015) & (hz < hz_band_top + 0.025) & (hx > 0.04) & (hx < 0.16) & (hy < -0.12) & (hr > r_band_med + 0.006)
pin_center = verts[pin_protrude].mean(axis=0)
print(f"Hat Band exact sculpted hz=[{hz_band_bot:.3f}, {hz_band_top:.3f}], r_band_med={r_band_med:.4f}, pin_center={pin_center.round(4)}")

hf["hz_band_bot"] = hz_band_bot
hf["hz_band_top"] = hz_band_top
hf["r_band_med"] = r_band_med
hf["pin_center"] = pin_center.tolist()
with open(os.path.join(WORK_DIR, "hat_frame.json"), "w") as f:
    json.dump(hf, f, indent=2)

x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
nx, ny, nz = normals[:, 0], normals[:, 1], normals[:, 2]
seed = np.full(nv, -1, dtype=np.int16)

# -------------------------------------------------------------------------
# A. HAT (Crown, Brim Top & Underside, Band, Pig Pin)
# -------------------------------------------------------------------------
# Distance from head skull center [-0.020, -0.012, 0.785]:
# Measured: ENTIRE skull (bangs, temples, back hair) has r_head < 0.232;
# ENTIRE hat brim has r_head > 0.242! Using r_head > 0.242 prevents ANY brim bleed onto hair!
r_head = np.linalg.norm(verts - np.array([-0.020, -0.012, 0.785], dtype=np.float32), axis=1)

# Crown above band:
hat_above_band = (hz > hz_band_top + 0.005)
# Brim top & outer edge (strictly outside skull r_head > 0.248!):
hat_outer_brim = (r_head > 0.248) & (hr > 0.232) & (hz > -0.285) & (z > 0.70)
hat_brim_top   = (hz < hz_band_bot - 0.005) & (hz > -0.265) & (r_head > 0.245) & (ndot_hat > 0.22)
# Brim underside (strictly outside skull r_head > 0.248 AND downward-facing ndot_hat < -0.45):
hat_brim_under = (hz < -0.200) & (hz > -0.285) & (r_head > 0.248) & (z > 0.70) & (ndot_hat < -0.45)
seed[hat_above_band | hat_outer_brim | hat_brim_top | hat_brim_under] = 0

# Hat band strictly inside smooth band face between grooves:
in_band_core = (hz >= hz_band_bot + 0.006) & (hz <= hz_band_top - 0.006) & (hr > 0.205) & (hr < r_band_med + 0.008)
seed[in_band_core] = 1

# Pig pin strictly on protruding pin geometry:
pin_dist = np.linalg.norm(verts - pin_center[None, :], axis=1)
in_pin = (pin_dist < 0.044) & (hr > r_band_med + 0.005) & (hy < -0.13)
seed[in_pin] = 2

# -------------------------------------------------------------------------
# B. HEAD: HAIR vs SKIN (Face, Ears, Neck)
# -------------------------------------------------------------------------
head_cx = -0.022
# Entire skull cleanly inside r_head < 0.238 & below hat band (hz < -0.215)!
in_skull = (z > 0.642) & (r_head < 0.238) & (hz < -0.215)

# Ears: ALL front-visible warm skin on left/right ears + clean ear dome (never bleeding behind back of right ear lobe!)
front_ear_skin = (vis == 1) & (z > 0.720) & (z < 0.835) & (np.abs(x - head_cx) > 0.140) & (r_head < 0.244) & (luma > 0.42)
r_ear = ((x < -0.178) & (x > -0.252) & (y > -0.048) & (y < 0.022) & (z > 0.735) & (z < 0.822) & (r_head < 0.242)) | (front_ear_skin & (x < head_cx))
l_ear = ((x > +0.135) & (x < +0.210) & (y > -0.048) & (y < 0.026) & (z > 0.732) & (z < 0.822) & (r_head < 0.242)) | (front_ear_skin & (x > head_cx))

# Front-visible hair (exact dark warm brown pixels on bangs & sideburns!):
front_hair = in_skull & (vis == 1) & (z > 0.760) & (front_rgb[:, 0] < 0.50) & (front_rgb[:, 1] < 0.34) & (front_rgb[:, 2] < 0.25) & (
    (z > 0.842) | (np.abs(x - head_cx) > 0.132)
)
# Upper hair cap on occluded/top skull under brim (front visible bangs are classified exactly by front_hair!):
upper_hair_cap = in_skull & (r_head < 0.236) & (ndot_hat > -0.40) & (z > 0.855) & (vis == 0)
# Side hair above & around top of ears (z > 0.822, |x - head_cx| > 0.11, y > -0.085, below brim, not front skin!):
side_temple_hair = in_skull & (z > 0.822) & (np.abs(x - head_cx) > 0.110) & (y > -0.085) & (r_head < 0.236) & ~((vis == 1) & (luma > 0.48))
# Back of head hair BEHIND ears (y > +0.020, z > 0.674, below hat brim):
back_hair = in_skull & (y > 0.020) & (z > 0.674) & (hz < -0.228) & ~r_ear & ~l_ear
# Lower sideburn lock just behind cheek/front of ear:
sideburn_hair = in_skull & (z > 0.805) & (np.abs(x - head_cx) > 0.145) & (y > -0.080) & (y < 0.015) & ~r_ear & ~l_ear & ~((vis == 1) & (luma > 0.48))

# Front face skin (lower face / forehead below bangs, visible from front, not dark hair):
front_face = in_skull & (vis == 1) & (y < -0.04) & (z < 0.870) & ~front_hair
# Cheeks/jaw side skin (in front of ears y < -0.032, z in [0.675, 0.798]):
cheek_side_skin = in_skull & (y < -0.032) & (z > 0.675) & (z < 0.798) & ~front_hair
# Chin underside & neck:
chin_neck = (z > 0.625) & (z < 0.700) & (y < 0.015) & (np.hypot(x - head_cx, y + 0.04) < 0.135)
back_neck = (z > 0.625) & (z < 0.660) & (np.hypot(x - head_cx, y + 0.01) < 0.095)

seed[front_face | cheek_side_skin | chin_neck | back_neck] = 4
# Apply hair after face/cheek so upper hair & sideburns stay crisp, then apply ears last!
seed[front_hair | upper_hair_cap | side_temple_hair | back_hair | sideburn_hair] = 3
seed[r_ear | l_ear] = 4

# -------------------------------------------------------------------------
# C. RAISED RIGHT ARM (-X): HAND (SKIN) vs SLEEVE (SHIRT_PLAID)
# -------------------------------------------------------------------------
r_arm_region = (x < -0.145) & (z > 0.49) & (z < 0.72) & (y < 0.08)
hand_plane = -(x + 0.240) * 0.62 + (z - 0.610) * 0.78
seed[r_arm_region & (hand_plane > 0.010)] = 4
seed[r_arm_region & (hand_plane < -0.012) & (x < -0.155) & (y < 0.055)] = 5

# -------------------------------------------------------------------------
# D. LEFT ARM (+X): SLEEVE (SHIRT_PLAID) & LEFT HAND (SKIN - applied AFTER clipboard!)
# -------------------------------------------------------------------------
l_sleeve_core = (x > 0.108) & (x < 0.205) & (y > -0.130) & (y < 0.045) & (z > 0.445) & (z < 0.578)
seed[l_sleeve_core] = 5

# -------------------------------------------------------------------------
# E. BACKPACK, ROLLED MAP, WOODEN RAKE
# -------------------------------------------------------------------------
# Rolled Map cylinder protruding up-left out of top of backpack:
# Measure: z in [0.592, 0.680], x in [0.090, 0.215], y in [0.035, 0.175]
in_map = (z > 0.596) & (z < 0.685) & (x > 0.088) & (x < 0.215) & (y > 0.035) & (y < 0.185)
# Also front-visible parchment map extending slightly down to z=0.565 where cream colored:
in_map_front = (vis == 1) & (z > 0.560) & (z < 0.685) & (x > 0.080) & (x < 0.215) & (y > 0.025) & (luma > 0.58) & (sat < 0.30)
in_map = in_map | in_map_front

# Wooden Rake strictly protruding past backpack (x > 0.202, z in [0.485, 0.578], y in [0.055, 0.235])
# PLUS the visible brown handle stem (x in [0.160, 0.208], z in [0.495, 0.555], y in [0.065, 0.160]) excluding backpack pocket below z=0.49!
in_rake_head = (x > 0.202) & (z > 0.488) & (z < 0.582) & (y > 0.050) & (y < 0.240) & ~in_map
in_rake_front_stem = (vis == 1) & (x > 0.155) & (x <= 0.208) & (z > 0.492) & (z < 0.565) & (y > 0.040) & (front_rgb[:, 0] < 0.62) & (front_rgb[:, 1] < 0.46) & ~in_map
in_rake = in_rake_head | in_rake_front_stem

# Backpack body (strictly excluding map & rake! Goes down to z=0.312 behind y>0.068 so full underside + straps stay khaki!):
bp_all = (y > 0.068) & (z > 0.312) & (z < 0.628) & (x > -0.200) & (x < 0.195) & ~in_map & ~in_rake
bp_lower = bp_all & (z < 0.460)
bp_side_pockets = bp_all & (np.abs(x + 0.015) > 0.125) & (z < 0.488)
bp_patch = bp_all & (x > -0.052) & (x < 0.018) & (z > 0.518) & (z < 0.545) & (y > 0.215)

seed[bp_all] = 8
seed[bp_lower | bp_side_pockets] = 9
seed[bp_patch] = 10
seed[in_map] = 11
seed[in_rake] = 12

# -------------------------------------------------------------------------
# F. SIDE POUCH, BABY PIGLET & RED BANDANA, GOLD WHISTLE
# -------------------------------------------------------------------------
in_pouch_zone = (x > 0.102) & (y > -0.165) & (y < 0.130) & (z > 0.195) & (z < 0.435)
is_pink_px = (vis == 1) & (front_rgb[:, 0] > 0.72) & (front_rgb[:, 1] > 0.46) & (front_rgb[:, 1] < 0.80) & (front_rgb[:, 2] > 0.46) & (front_rgb[:, 0] > front_rgb[:, 1] + 0.08)
is_red_bandana_px = (vis == 1) & (front_rgb[:, 0] > 0.52) & (front_rgb[:, 1] < 0.32) & (front_rgb[:, 2] < 0.30)

# Tighten piglet strictly to head/ears/upper body (y < +0.032 so it doesn't bleed onto pouch back wall!)
piglet_core = in_pouch_zone & (
    ((z > 0.358) & (y < 0.032) & (x > 0.118)) |
    (is_pink_px & (z > 0.310) & (z < 0.435) & (x > 0.108))
)
bandana_core = in_pouch_zone & (
    (is_red_bandana_px & (z > 0.305) & (z < 0.362) & (x > 0.108) & (y < 0.025)) |
    ((z > 0.322) & (z < 0.346) & (y > -0.02) & (y < 0.032) & (x > 0.128) & (x < 0.200))
)
# Pouch canvas (lower pouch + back wall y > 0.042!):
pouch_core = in_pouch_zone & (
    (z < 0.298) |
    ((y > 0.044) & (z < 0.368))
) & ~piglet_core & ~bandana_core

seed[pouch_core] = 13
seed[piglet_core] = 14
seed[bandana_core] = 15

# Gold Whistle: strictly the protruding body in front of left thigh (y < -0.122, x in [0.052, 0.092], z in [0.222, 0.308])
in_whistle = (x > 0.052) & (x < 0.092) & (y < -0.122) & (z > 0.222) & (z < 0.308)
seed[in_whistle] = 16

# -------------------------------------------------------------------------
# G. TORSO FRONT/SIDES: VEST, SHIRT, BADGE, CLIPBOARD, METAL CLIP, LEFT HAND
# -------------------------------------------------------------------------
in_torso = (z > 0.345) & (z < 0.630) & (y < 0.062) & (x > -0.165) & (x < 0.130)

r_vest_side = (x > -0.165) & (x < -0.085) & (y > -0.08) & (y < 0.055) & (z > 0.355) & (z < 0.530)
r_vest_front = (x > -0.155) & (x < -0.065) & (y < -0.04) & (z > 0.365) & (z < 0.595) & (vis == 1) & (front_rgb[:, 0] - front_rgb[:, 1] < 0.16)
# Left side vest shoulder/underarm between shirt/clipboard and backpack
l_vest_side = (x > 0.055) & (x < 0.115) & (y > -0.06) & (y < 0.058) & (z > 0.355) & (z < 0.455)

shirt_front = in_torso & (vis == 1) & (x > -0.075) & (x < 0.065) & (z > 0.355) & (z < 0.630) & (
    ((front_rgb[:, 0] - front_rgb[:, 1]) > 0.18) | (luma < 0.27)
)
collar_shirt = (z > 0.600) & (z < 0.632) & (np.hypot(x + 0.02, y + 0.01) < 0.105) & (y < 0.055)

in_badge = (x > -0.006) & (x < 0.056) & (y < -0.088) & (z > 0.518) & (z < 0.575) & (vis == 1)

# Left round hand center MEASURED at [0.036, -0.205, 0.435], plus wrist capsule to [0.102, -0.140, 0.452]!
l_hand_p0 = np.array([0.036, -0.205, 0.435], dtype=np.float32)
l_hand_p1 = np.array([0.098, -0.145, 0.452], dtype=np.float32)
l_seg = l_hand_p1 - l_hand_p0
l_seg_len2 = float(np.dot(l_seg, l_seg))
l_t = np.clip(((verts - l_hand_p0) @ l_seg) / l_seg_len2, 0.0, 1.0)
l_closest = l_hand_p0[None, :] + l_t[:, None] * l_seg[None, :]
l_arm_dist = np.linalg.norm(verts - l_closest, axis=1)
l_hand_dist = np.linalg.norm(verts - l_hand_p0[None, :], axis=1)
in_l_hand = ((l_hand_dist < 0.056) & (y < -0.150)) | ((l_arm_dist < 0.044) & (y < -0.110))

# Clipboard (wood edges/back + paper front) EXCLUDING left hand & wrist!
in_clipboard = (x > -0.022) & (x < 0.105) & (y < -0.108) & (z > 0.320) & (z < 0.535) & ~in_l_hand & (l_arm_dist > 0.048)
# Silver metal clip at top of clipboard: neutral/silver bright pixels at top of clipboard!
in_clip_metal = (x > 0.012) & (x < 0.072) & (y < -0.115) & (z > 0.460) & (z < 0.542) & (vis == 1) & (sat < 0.14) & (luma > 0.42) & (luma < 0.86)

seed[r_vest_side | r_vest_front | l_vest_side] = 6
seed[shirt_front | collar_shirt] = 5
seed[in_clipboard] = 17
seed[in_clip_metal] = 18
seed[in_badge] = 7
# Apply Left Hand & Wrist LAST so clipboard NEVER overwrites the hand/wrist!
seed[in_l_hand] = 4

# -------------------------------------------------------------------------
# H. LOWER BODY: SHORTS, CUFFS, SOCKS, BOOTS (SOLE / LEATHER / COLLAR)
# -------------------------------------------------------------------------
# Denim shorts stay strictly inside y < 0.066 (measured shorts back max y = 0.0631) so blue NEVER bleeds onto backpack underside!
not_pouch_whistle = ~in_pouch_zone & ~in_whistle & ~((x > 0.045) & (x < 0.098) & (y < -0.115) & (z > 0.215) & (z < 0.315))
seed[not_pouch_whistle & (y < 0.066) & (z > 0.175) & (z < 0.332)] = 19
seed[(z > 0.134) & (z < 0.162)] = 20
seed[(z > 0.106) & (z < 0.124)] = 21
seed[(z > 0.082) & (z < 0.097)] = 23
seed[(z > 0.032) & (z < 0.072)] = 22
seed[(z < 0.022)] = 24

print(f"Seeded {(seed>=0).sum()}/{nv} ({100.0*(seed>=0).sum()/nv:.1f}%). Running Crease-Weighted Dijkstra...")

# Crease-weighted graph
e0 = tris[:, [0, 1]]
e1 = tris[:, [1, 2]]
e2 = tris[:, [2, 0]]
edges = np.vstack([e0, e1, e2])
u_e = np.concatenate([edges[:, 0], edges[:, 1]])
v_e = np.concatenate([edges[:, 1], edges[:, 0]])
elen = np.linalg.norm(verts[u_e] - verts[v_e], axis=1).astype(np.float32)
n_dot_edge = np.clip((normals[u_e] * normals[v_e]).sum(axis=1), -1.0, 1.0)
crease_e = 0.5 * (concave[u_e] + concave[v_e])
sharp_e = np.clip(1.0 - n_dot_edge, 0.0, 2.0)
weights = elen * (1.0 + 22.0 * crease_e + 14.0 * sharp_e)

G = sparse.csr_matrix((weights, (u_e, v_e)), shape=(nv, nv))
seed_indices = np.where(seed >= 0)[0]
_, _, sources = dijkstra(G, directed=False, indices=seed_indices, return_predecessors=True, min_only=True)
region = np.where(sources >= 0, seed[np.maximum(sources, 0)], 0).astype(np.int16)

NAMES = {
    0:"HAT_STRAW", 1:"HAT_BAND", 2:"PIG_PIN", 3:"HAIR", 4:"SKIN",
    5:"SHIRT_PLAID", 6:"VEST", 7:"BADGE_GOLD", 8:"BACKPACK_MAIN",
    9:"BACKPACK_ACCENT", 10:"BACKPACK_PATCH", 11:"ROLLED_MAP",
    12:"RAKE_WOOD", 13:"POUCH_STRAP", 14:"PIGLET_SKIN", 15:"PIGLET_BANDANA",
    16:"WHISTLE_GOLD", 17:"CLIPBOARD_WOOD", 18:"CLIPBOARD_CLIP",
    19:"SHORTS_DENIM", 20:"SHORTS_CUFF", 21:"SOCKS",
    22:"BOOT_LEATHER", 23:"BOOT_COLLAR", 24:"BOOT_SOLE"
}
for k, name in NAMES.items():
    cnt = int((region == k).sum())
    print(f"  {k:2d} {name:16s}: {cnt:7d} ({100.0*cnt/nv:5.2f}%)")

np.save(os.path.join(WORK_DIR, "region_id.npy"), region)

DEBUG_PALETTE = np.array([
    [0.95, 0.80, 0.35], [0.95, 0.15, 0.15], [1.00, 0.95, 0.00], [0.25, 0.12, 0.05], [1.00, 0.78, 0.65],
    [0.85, 0.05, 0.35], [0.45, 0.55, 0.25], [1.00, 0.85, 0.10], [0.70, 0.55, 0.32], [0.45, 0.35, 0.18],
    [0.95, 0.90, 0.70], [0.98, 0.96, 0.85], [0.55, 0.25, 0.05], [0.82, 0.72, 0.45], [1.00, 0.50, 0.70],
    [1.00, 0.05, 0.05], [0.95, 1.00, 0.20], [0.05, 0.85, 0.85], [0.80, 0.85, 0.90], [0.12, 0.32, 0.72],
    [0.35, 0.68, 0.98], [0.95, 0.95, 0.95], [0.78, 0.42, 0.12], [0.42, 0.20, 0.08], [0.12, 0.10, 0.10],
], dtype=np.float32)

np.save(os.path.join(WORK_DIR, "debug_seg_rgb.npy"), DEBUG_PALETTE[region])
print(f"Done in {time.time()-t0:.2f}s")
