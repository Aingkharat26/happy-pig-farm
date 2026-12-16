"""
Surgical 4K PBR Texture Repaint for IronPig_MK85 (Wings + Central Dorsal Back Spine)
Matches the 4 reference views (Top, Side Left, Back, Side Right):
  - All 6 wing blades:
      * Base/root arm (t ~ 0.00..0.45): Rich Metallic Stark Gold (matching helmet/shoulders)
      * Upper/outer blade housing & sharp tip (t ~ 0.44..1.00): Deep Metallic Crimson Red (matching flanks)
      * Lower/underside plasma bevel (t ~ 0.46..0.955): Vivid Glowing Electric Cyan core + border
  - Central dorsal back spine (between wing roots):
      * Neck collar notch: Metallic Silver Titanium
      * Upper dorsal shield (between L1/R1): Rich Metallic Stark Gold
      * Mid dorsal armor spine (between L2/R2 & L3/R3): Deep Metallic Crimson Red
      * Rear hexagonal thruster cowl above tail: Rich Metallic Stark Gold framing Vivid Electric Cyan thruster vent
  - Preserves 100% of untouched pixels (face, ears, helmet, chest, shoulders, flanks, legs, hooves, tail)
    and preserves original 4K dark panel seams / ambient occlusion detail!
"""

import bpy
import os
import math
import time
import numpy as np
from collections import deque

t0_start = time.time()

BACKUP_DIR = r"D:\ModelPigHappyPigFarm\IronPigMK85_TextureRepair\backup_mk85_tex"
OUT_DIR = r"D:\ModelPigHappyPigFarm\IronPigMK85_TextureRepair"

obj = bpy.data.objects.get(" IronPig_MK85") or bpy.data.objects.get("IronPig_MK85")
assert obj is not None, "IronPig_MK85 not found in scene!"
me = obj.data
n_v = len(me.vertices)
print(f"[MK85 Repaint] Target: {obj.name!r} ({n_v} verts, {len(me.polygons)} polys)")

# ---------------------------------------------------------------------------
# 1. Load untouched 4K backup textures into NumPy
# ---------------------------------------------------------------------------
def load_png_np(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))

orig_bc = load_png_np(os.path.join(BACKUP_DIR, "TEX_IronPig_MK85_BaseColor.png"))
orig_met = load_png_np(os.path.join(BACKUP_DIR, "TEX_IronPig_MK85_Metallic.png"))
orig_rgh = load_png_np(os.path.join(BACKUP_DIR, "TEX_IronPig_MK85_Roughness.png"))
H, W = orig_bc.shape[:2]
print(f"[MK85 Repaint] Loaded untouched 4K backups ({W}x{H}) in {time.time()-t0_start:.2f}s")

# ---------------------------------------------------------------------------
# 2. Extract world-space centered coordinates, normals, and vertex colors
# ---------------------------------------------------------------------------
co_local = np.empty(n_v * 3, dtype=np.float32)
me.vertices.foreach_get("co", co_local)
co_local = co_local.reshape((n_v, 3))

no_local = np.empty(n_v * 3, dtype=np.float32)
me.vertices.foreach_get("normal", no_local)
no_local = no_local.reshape((n_v, 3))

mw = np.array(obj.matrix_world, dtype=np.float64)
R = mw[:3, :3]
co_c = (co_local @ R.T) + mw[:3, 3]
co_c[:, 0] -= float(obj.location.x)
no_w = no_local @ R.T
no_w /= (np.linalg.norm(no_w, axis=1, keepdims=True) + 1e-8)

uv_layer = me.uv_layers.active.data
n_loops = len(me.loops)
loop_v = np.empty(n_loops, dtype=np.int32)
me.loops.foreach_get("vertex_index", loop_v)
loop_uv = np.empty(n_loops * 2, dtype=np.float32)
uv_layer.foreach_get("uv", loop_uv)
loop_uv = loop_uv.reshape((n_loops, 2))

v_uv = np.zeros((n_v, 2), dtype=np.float32)
v_uv[loop_v] = loop_uv
px = np.clip((v_uv[:, 0] * W).astype(np.int32), 0, W - 1)
py = np.clip((v_uv[:, 1] * H).astype(np.int32), 0, H - 1)
v_rgb = orig_bc[py, px, :3]

# ---------------------------------------------------------------------------
# 3. Isolate the 6 Wing Blades cleanly (including exact root sockets)
# ---------------------------------------------------------------------------
upper_mask = (co_c[:, 1] > -0.02) & (co_c[:, 2] > 0.34)
n_e = len(me.edges)
e_verts = np.empty(n_e * 2, dtype=np.int32)
me.edges.foreach_get("vertices", e_verts)
e_verts = e_verts.reshape((n_e, 2))
em = upper_mask[e_verts[:, 0]] & upper_mask[e_verts[:, 1]]
ev = e_verts[em]

adj = {}
for a, b in ev:
    a, b = int(a), int(b)
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)

back_cut_z = 0.54 - 0.25 * np.clip(co_c[:, 1], 0.0, 0.4)
seed_mask = (co_c[:, 1] > -0.01) & (co_c[:, 2] > back_cut_z) & (np.abs(co_c[:, 0]) > 0.055)

vis = set()
raw_blades = []
for v in np.where(seed_mask)[0]:
    v = int(v)
    if v in vis:
        continue
    q = deque([v])
    vis.add(v)
    c = []
    while q:
        u = q.popleft()
        c.append(u)
        for w in adj.get(u, ()):
            if seed_mask[w] and w not in vis:
                vis.add(w)
                q.append(w)
    if len(c) > 500:
        raw_blades.append(np.array(c, dtype=np.int32))

assert len(raw_blades) == 6, f"Expected 6 blades, got {len(raw_blades)}"

labeled = []
for c in raw_blades:
    pts = co_c[c]
    side = "R" if pts[:, 0].mean() > 0 else "L"
    labeled.append((side, pts[:, 2].max(), c))
labeled.sort(key=lambda x: (x[0], -x[1]))

# Expand blade roots cleanly down to the red torso seam (bounded hops so it never leaks into spine!)
is_torso_red = (v_rgb[:, 0] > 0.38) & (v_rgb[:, 1] < 0.14) & ((v_rgb[:, 0] - v_rgb[:, 2]) > 0.20)
is_torso_gold = (v_rgb[:, 0] > 0.58) & (v_rgb[:, 1] > 0.34) & (v_rgb[:, 2] < 0.22)

blade_owner = np.full(n_v, -1, dtype=np.int32)
blade_names = []
q_multi = deque()

for side in ["L", "R"]:
    sb = [x for x in labeled if x[0] == side]
    for tier, (_, zmax, c) in enumerate(sb, start=1):
        bid = len(blade_names)
        blade_names.append(f"{side}{tier}")
        for v in c:
            blade_owner[v] = bid
            q_multi.append((int(v), bid, 0))

while q_multi:
    u, bid, depth = q_multi.popleft()
    bname = blade_names[bid]
    tier = int(bname[1])
    max_hops = 22 if tier < 3 else 16
    if depth >= max_hops:
        continue
    min_abs_x = 0.060 if tier == 1 else (0.066 if tier == 2 else 0.090)
    min_z = (back_cut_z[u] - 0.055) if tier < 3 else 0.428
    for w in adj.get(u, ()):
        if blade_owner[w] != -1:
            continue
        if is_torso_red[w] or is_torso_gold[w]:
            continue
        # Stop cleanly at dark socket groove if already deep in root
        if depth > 8 and v_rgb[w, 0] > 0.25 and (v_rgb[w, 0] - v_rgb[w, 2]) > 0.12:
            continue
        if abs(co_c[w, 0]) < min_abs_x or co_c[w, 2] < min_z or co_c[w, 1] < -0.012:
            continue
        if (bname[0] == "R" and co_c[w, 0] <= 0.055) or (bname[0] == "L" and co_c[w, 0] >= -0.055):
            continue
        blade_owner[w] = bid
        q_multi.append((w, bid, depth + 1))

# ---------------------------------------------------------------------------
# 4. Compute per-vertex zone weights:
#    w_gold, w_red, w_cyan, w_silver, cyan_core, w_edit
# ---------------------------------------------------------------------------
def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

w_gold = np.zeros(n_v, dtype=np.float32)
w_red = np.zeros(n_v, dtype=np.float32)
w_cyan = np.zeros(n_v, dtype=np.float32)
w_silver = np.zeros(n_v, dtype=np.float32)
cyan_core = np.zeros(n_v, dtype=np.float32)
w_edit = np.zeros(n_v, dtype=np.float32)

# --- 4A. Paint the 6 Wing Blades ---
for bid, bname in enumerate(blade_names):
    tier = int(bname[1])
    side = bname[0]
    idx = np.where(blade_owner == bid)[0]
    pts = co_c[idx]
    ns = no_w[idx]

    mean = pts.mean(axis=0)
    _, _, vt = np.linalg.svd(pts - mean, full_matrices=False)
    axis = vt[0]
    if axis[1] < 0:
        axis = -axis

    # Canonical blade up vector: world +Z projected perpendicular to axis
    # (+up0 = upper/front crimson spine, -up0 = lower/back cyan plasma bevel)
    up0 = np.array([0.0, 0.0, 1.0]) - axis[2] * axis
    up0 /= np.linalg.norm(up0)
    out0 = np.cross(axis, up0)
    if (side == "R" and out0[0] < 0) or (side == "L" and out0[0] > 0):
        out0 = -out0

    proj = (pts - mean) @ axis
    p_min, p_max = proj.min(), proj.max()
    t = (proj - p_min) / (p_max - p_min + 1e-8)

    pu = (pts - mean) @ up0
    po = (pts - mean) @ out0
    nu = ns @ up0
    no = ns @ out0

    # Per-slice normalized vertical coordinate h_rel in [-1, +1]
    n_bins = 24
    bin_edges = np.linspace(0.0, 1.0001, n_bins + 1)
    centers_u = np.zeros(n_bins)
    radii_u = np.full(n_bins, 0.03)
    for b in range(n_bins):
        mb = (t >= bin_edges[b]) & (t < bin_edges[b + 1])
        if mb.sum() >= 10:
            p_lo, p_hi = np.percentile(pu[mb], [5, 95])
            centers_u[b] = 0.5 * (p_lo + p_hi)
            radii_u[b] = max(0.5 * (p_hi - p_lo), 0.012)
        elif b > 0:
            centers_u[b] = centers_u[b - 1]
            radii_u[b] = radii_u[b - 1]
    # Smooth linear fit of slice center & radius along outer blade so the red/cyan bevel is RAZOR-STRAIGHT!
    bin_centers_t = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    # Smooth centers_u & radii_u with 2 passes of 3-tap box filter (eliminates facet-bulge wobble!)
    for _ in range(3):
        centers_u = np.convolve(np.pad(centers_u, 1, mode='edge'), [0.25, 0.5, 0.25], mode='valid')
        radii_u = np.convolve(np.pad(radii_u, 1, mode='edge'), [0.25, 0.5, 0.25], mode='valid')
    c_u = np.interp(t, bin_centers_t, centers_u)
    r_u = np.interp(t, bin_centers_t, radii_u)
    h_rel = np.clip((pu - c_u) / (r_u + 1e-6), -1.2, 1.2)

    # Diagonal Gold -> Red boundary along blade!
    # Look at Ref Side Left/Right & Top:
    # - Entire base arm from root (t=0) up to ~0.46 is Rich Metallic Stark Gold!
    t_gold_base = 0.47 if tier == 1 else (0.46 if tier == 2 else 0.44)
    t_gold_cut = t_gold_base + 0.045 * h_rel  # crisp forward-slanted gold cuff!

    # Gold vs Outer Blade mask (razor-crisp armor plate seam)
    is_outer = smoothstep(t_gold_cut - 0.008, t_gold_cut + 0.008, t)
    gold_m = 1.0 - is_outer
    silver_m = np.zeros_like(gold_m)

    # Lower/underside plasma cyan bevel on outer blade:
    # Starts cleanly just past the gold cuff, tapers smoothly inside the sharp crimson blade tip!
    t_cyan_start = t_gold_base + 0.032
    t_cyan_end = 0.955
    tip_taper = smoothstep(0.84, 0.96, t) * 0.42
    start_taper = (1.0 - smoothstep(t_cyan_start, t_cyan_start + 0.075, t)) * 0.35

    # Clean architectural blade-plane score (pure smooth geometry -> RAZOR-STRAIGHT Iron Man plasma bevel!)
    lower_score = -0.96 * h_rel - 0.04 * nu
    # Calibrated so upper ~60-65% is bold crimson housing & lower ~35-40% is sleek glowing plasma bevel!
    base_thresh = 0.22 if tier == 1 else (0.20 if tier == 2 else 0.14)
    cyan_thresh = base_thresh + tip_taper + start_taper

    in_t_cyan = smoothstep(t_cyan_start - 0.010, t_cyan_start + 0.010, t) * (1.0 - smoothstep(t_cyan_end - 0.018, t_cyan_end + 0.008, t))
    cyan_raw = smoothstep(cyan_thresh - 0.045, cyan_thresh + 0.045, lower_score) * in_t_cyan * is_outer
    red_m = is_outer * (1.0 - cyan_raw)

    # Luminous inner plasma core intensity (tight glowing center inside rich electric cyan border!)
    core_m = smoothstep(cyan_thresh + 0.14, cyan_thresh + 0.68, lower_score) * in_t_cyan

    w_gold[idx] = gold_m
    w_red[idx] = red_m
    w_cyan[idx] = cyan_raw
    w_silver[idx] = silver_m
    cyan_core[idx] = core_m
    w_edit[idx] = 1.0
    print(f"  Blade {bname}: n={len(idx):5d} | gold={(gold_m>0.5).sum():5d} red={(red_m>0.5).sum():5d} cyan={(cyan_raw>0.5).sum():5d}")

# --- 4B. Paint the Central Dorsal Back Spine ---
# Strictly non-blade, upward-facing dorsal back between wings & behind helmet, ONLY non-red original pixels!
is_orig_red_body = (v_rgb[:, 0] > 0.38) & (v_rgb[:, 1] < 0.14) & ((v_rgb[:, 0] - v_rgb[:, 2]) > 0.18)
is_orig_cyan_pad = (v_rgb[:, 2] > 0.62) & (v_rgb[:, 1] > 0.52) & ((v_rgb[:, 2] - v_rgb[:, 0]) > 0.18)

back_roof = 0.530 - 0.23 * np.clip(co_c[:, 1], 0.0, 0.45)
dorsal_zone = (
    (blade_owner == -1)
    & (co_c[:, 1] >= 0.044)
    & (co_c[:, 1] <= 0.378)
    & (np.abs(co_c[:, 0]) <= 0.118)
    & (co_c[:, 2] >= 0.330)
    & (co_c[:, 2] <= back_roof)
    & (no_w[:, 2] > 0.05)
    & (~is_orig_red_body)
)

d_idx = np.where(dorsal_zone)[0]
dy = co_c[d_idx, 1]
dx = np.abs(co_c[d_idx, 0])

# Split cleanly along Y matching the sculpted dorsal armor segments:
#   Y in [0.044, 0.082]: Silver metallic neck collar notch
#   Y in [0.082, 0.150]: Stark Gold upper dorsal shield (between front wings L1/R1)
#   Y in [0.150, 0.226]: Deep Crimson Red mid dorsal spine (between L2/R2 & L3/R3)
#   Y in [0.226, 0.378]: Stark Gold hexagonal thruster cowl + Vivid Cyan thruster vent pad!
d_silver = 1.0 - smoothstep(0.076, 0.088, dy)
d_gold_top = smoothstep(0.076, 0.088, dy) * (1.0 - smoothstep(0.144, 0.156, dy))
d_red_mid = smoothstep(0.144, 0.156, dy) * (1.0 - smoothstep(0.220, 0.232, dy))
d_rear = smoothstep(0.220, 0.232, dy)

# Clean symmetric geometric rounded-trapezoid thruster vent at Y in [0.264, 0.340], |X| < 0.056
# (replaces noisy pixel threshold -> razor-clean symmetric edges inside the Gold hexagonal cowl!)
# Taper slightly narrower toward bottom (Y=0.340) matching the hexagonal thruster recess!
half_w_vent = 0.056 - 0.008 * np.clip((dy - 0.264) / 0.076, 0.0, 1.0)
vent_x = 1.0 - smoothstep(half_w_vent - 0.005, half_w_vent + 0.005, dx)
vent_y = smoothstep(0.260, 0.269, dy) * (1.0 - smoothstep(0.335, 0.344, dy))
d_cyan = (vent_x * vent_y * d_rear).astype(np.float32)
d_gold_rear = d_rear * (1.0 - d_cyan)

# Thruster core brightest in exact center of horizontal vent (X=0, Y=0.302)
t_dist = np.sqrt((dx / 0.048) ** 2 + ((dy - 0.302) / 0.032) ** 2)
d_core = np.clip(1.0 - 1.10 * t_dist, 0.0, 1.0) * d_cyan

w_silver[d_idx] = d_silver
w_gold[d_idx] = d_gold_top + d_gold_rear
w_red[d_idx] = d_red_mid
w_cyan[d_idx] = d_cyan
cyan_core[d_idx] = d_core
w_edit[d_idx] = 1.0

# --- 4C. Catch any tiny leftover pale-blue crevice vertices tucked between blade roots ---
stray_wing_blue = (
    (w_edit < 0.5)
    & (co_c[:, 1] >= 0.00)
    & (co_c[:, 1] <= 0.36)
    & (np.abs(co_c[:, 0]) >= 0.055)
    & (np.abs(co_c[:, 0]) <= 0.22)
    & (co_c[:, 2] >= 0.435)
    & (v_rgb[:, 2] > 0.35)
    & ((v_rgb[:, 2] - v_rgb[:, 0]) > 0.10)
)
s_idx = np.where(stray_wing_blue)[0]
if len(s_idx) > 0:
    w_gold[s_idx] = 1.0
    w_edit[s_idx] = 1.0
print(f"  Dorsal Spine: n={len(d_idx):5d} | silver={(d_silver>0.5).sum()} gold_top={(d_gold_top>0.5).sum()} red_mid={(d_red_mid>0.5).sum()} gold_rear={(d_gold_rear>0.5).sum()} cyan_vent={(d_cyan>0.5).sum()} | stray_crevice_gold={len(s_idx)}")

# ---------------------------------------------------------------------------
# 5. Bake the vertex zone weights cleanly to 4K UV space via Cycles EMIT bake (16px margin!)
# ---------------------------------------------------------------------------
t_bake = time.time()

# Create temporary vertex color attributes (deleted cleanly right after bake!)
for aname in ["_TMP_Zone1", "_TMP_Zone2"]:
    if aname in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[aname])

attr1 = me.color_attributes.new("_TMP_Zone1", 'FLOAT_COLOR', 'POINT')
attr2 = me.color_attributes.new("_TMP_Zone2", 'FLOAT_COLOR', 'POINT')

buf1 = np.empty((n_v, 4), dtype=np.float32)
buf1[:, 0] = w_gold
buf1[:, 1] = w_red
buf1[:, 2] = w_cyan
buf1[:, 3] = 1.0
attr1.data.foreach_set("color", buf1.ravel())

buf2 = np.empty((n_v, 4), dtype=np.float32)
buf2[:, 0] = w_silver
buf2[:, 1] = cyan_core
buf2[:, 2] = w_edit
buf2[:, 3] = 1.0
attr2.data.foreach_set("color", buf2.ravel())

# Save current render & material state
scene = bpy.context.scene
orig_engine = scene.render.engine
orig_samples = scene.cycles.samples
orig_adaptive = scene.cycles.use_adaptive_sampling
orig_denoise = scene.cycles.use_denoising
orig_device = scene.cycles.device
orig_slot_link = obj.material_slots[0].link
orig_mat = obj.material_slots[0].material
orig_sel = [o for o in bpy.context.selected_objects]
orig_act = bpy.context.view_layer.objects.active

def bake_attr_4k(attr_name, img_name):
    if img_name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[img_name])
    b_img = bpy.data.images.new(img_name, width=W, height=H, alpha=False, float_buffer=True)
    b_img.colorspace_settings.name = 'Non-Color'

    t_mat = bpy.data.materials.new("_TMP_BakeMat")
    t_mat.use_nodes = True
    nt = t_mat.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_emi = nt.nodes.new("ShaderNodeEmission")
    n_att = nt.nodes.new("ShaderNodeVertexColor")
    n_att.layer_name = attr_name
    n_img = nt.nodes.new("ShaderNodeTexImage")
    n_img.image = b_img
    nt.links.new(n_att.outputs["Color"], n_emi.inputs["Color"])
    nt.links.new(n_emi.outputs["Emission"], n_out.inputs["Surface"])
    nt.nodes.active = n_img

    obj.material_slots[0].material = t_mat
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 1
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.render.bake.use_selected_to_active = False
    scene.render.bake.margin = 16
    scene.render.bake.margin_type = 'EXTEND'
    scene.render.bake.use_clear = True

    bpy.ops.object.bake(type='EMIT')

    arr = np.empty(W * H * 4, dtype=np.float32)
    b_img.pixels.foreach_get(arr)
    arr = arr.reshape((H, W, 4)).copy()

    bpy.data.materials.remove(t_mat)
    bpy.data.images.remove(b_img)
    return arr[:, :, :3]

try:
    z1 = bake_attr_4k("_TMP_Zone1", "_TMP_BakeZ1")
    z2 = bake_attr_4k("_TMP_Zone2", "_TMP_BakeZ2")
finally:
    # Always restore original material, selection, render settings, and remove temp attributes
    obj.material_slots[0].link = orig_slot_link
    obj.material_slots[0].material = orig_mat
    for aname in ["_TMP_Zone1", "_TMP_Zone2"]:
        if aname in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[aname])
    scene.render.engine = orig_engine
    scene.cycles.samples = orig_samples
    scene.cycles.use_adaptive_sampling = orig_adaptive
    scene.cycles.use_denoising = orig_denoise
    scene.cycles.device = orig_device
    bpy.ops.object.select_all(action='DESELECT')
    for o in orig_sel:
        if o.name in bpy.data.objects:
            o.select_set(True)
    if orig_act and orig_act.name in bpy.data.objects:
        bpy.context.view_layer.objects.active = orig_act

print(f"[MK85 Repaint] Cycles 4K EMIT bake completed in {time.time()-t_bake:.2f}s! z1 max={z1.max(axis=(0,1)).round(3)}, z2 max={z2.max(axis=(0,1)).round(3)}, edit_px={(z2[:,:,2]>0.05).sum()}")

# ---------------------------------------------------------------------------
# 6. Composite 4K BaseColor, Metallic, Roughness in NumPy (preserving original 4K panel seams!)
# ---------------------------------------------------------------------------
t_comp = time.time()

bw_gold = np.clip(z1[:, :, 0], 0.0, 1.0)
bw_red = np.clip(z1[:, :, 1], 0.0, 1.0)
bw_cyan = np.clip(z1[:, :, 2], 0.0, 1.0)
bw_silver = np.clip(z2[:, :, 0], 0.0, 1.0)
b_core = np.clip(z2[:, :, 1], 0.0, 1.0)
bw_edit = np.clip(z2[:, :, 2], 0.0, 1.0)

# Normalize zone weights inside edited area so they sum cleanly to 1.0
w_sum = bw_gold + bw_red + bw_cyan + bw_silver
valid = w_sum > 1e-4
bw_gold = np.where(valid, bw_gold / np.maximum(w_sum, 1e-6), 0.0)
bw_red = np.where(valid, bw_red / np.maximum(w_sum, 1e-6), 0.0)
bw_cyan = np.where(valid, bw_cyan / np.maximum(w_sum, 1e-6), 0.0)
bw_silver = np.where(valid, bw_silver / np.maximum(w_sum, 1e-6), 0.0)

# Compute 4K dark panel-seam AO preservation factor from untouched original BaseColor!
# Local smoothed brightness via fast 256->4096 box-average approximation so gray/red/blue all normalize to 1.0 on flat plates
# while crisp dark carved seams (sharp local drops) remain crisp dark grooves!
orig_rgb = orig_bc[:, :, :3]
v_orig = np.max(orig_rgb, axis=2)

# Fast local neighborhood mean via 32x32 block average (4096 / 32 = 128) + bilinear-like smoothing
blk = 32
v_small = v_orig.reshape(H // blk, blk, W // blk, blk).mean(axis=(1, 3))
# Smooth the 128x128 grid slightly with 3x3 average
v_pad = np.pad(v_small, 1, mode='edge')
v_sm = (
    v_pad[:-2, :-2] + v_pad[:-2, 1:-1] + v_pad[:-2, 2:]
    + v_pad[1:-1, :-2] + v_pad[1:-1, 1:-1] + v_pad[1:-1, 2:]
    + v_pad[2:, :-2] + v_pad[2:, 1:-1] + v_pad[2:, 2:]
) / 9.0
# Upsample smoothly back to 4096x4096 via linear interpolation along Y then X
y_coords = np.linspace(0, H // blk - 1, H, dtype=np.float32)
x_coords = np.linspace(0, W // blk - 1, W, dtype=np.float32)
y0 = np.floor(y_coords).astype(np.int32)
y1 = np.minimum(y0 + 1, H // blk - 1)
yf = (y_coords - y0)[:, None]
v_tmp = v_sm[y0, :] * (1.0 - yf) + v_sm[y1, :] * yf
x0 = np.floor(x_coords).astype(np.int32)
x1 = np.minimum(x0 + 1, W // blk - 1)
xf = (x_coords - x0)[None, :]
v_local_ref = v_tmp[:, x0] * (1.0 - xf) + v_tmp[:, x1] * xf

# Ratio highlights crisp dark panel seams while normalizing flat plates cleanly to ~1.0!
ratio = v_orig / np.maximum(v_local_ref, 0.28)
# Also preserve absolute deep black crevices (v_orig < 0.22)
abs_crease = np.clip((v_orig - 0.04) / 0.26, 0.14, 1.0)
ao_plate = np.clip(np.minimum(ratio ** 0.90, 1.05) * np.where(v_orig < 0.28, abs_crease, 1.0), 0.14, 1.05)
# Sharpen zone transitions at 4K texel level so seams are RAZOR-CRISP with ZERO muddy red/cyan purple fringe!
# Compute crisp hard-beveled armor transitions + subtle dark recessed seam between adjacent zones
def ss4k(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

# Dark metallic bezel groove right on the boundaries (gold/red and red/cyan)
seam_gr = 1.0 - 0.62 * (4.0 * bw_gold * bw_red) - 0.72 * (4.0 * bw_red * bw_cyan) - 0.55 * (4.0 * bw_gold * bw_cyan)
seam_gr = np.clip(seam_gr, 0.18, 1.0)

# Crisp sharpening of zone weights so colors never muddy across boundaries
bw_cyan_s = ss4k(0.42, 0.58, bw_cyan)
bw_gold_s = ss4k(0.42, 0.58, bw_gold) * (1.0 - bw_cyan_s)
bw_silver_s = ss4k(0.42, 0.58, bw_silver) * (1.0 - bw_cyan_s) * (1.0 - bw_gold_s)
bw_red_s = np.clip(1.0 - bw_cyan_s - bw_gold_s - bw_silver_s, 0.0, 1.0) * valid.astype(np.float32)

# Slightly subtle AO on red & gold so flat armor gleams cleanly like the healthy helmet/flanks!
ao_gold = np.clip(0.18 + 0.82 * ao_plate, 0.16, 1.02)
ao_red = np.clip(0.16 + 0.84 * ao_plate, 0.14, 1.00)
ao_silver = np.clip(0.20 + 0.80 * ao_plate, 0.18, 1.02)

# Exact MK85 healthy palette (calibrated directly to match Helmet Gold & Flank Crimson Red!)
COL_GOLD = np.array([0.960, 0.645, 0.098], dtype=np.float32)
COL_RED = np.array([0.655, 0.006, 0.078], dtype=np.float32)
COL_SILVER = np.array([0.520, 0.550, 0.610], dtype=np.float32)
# Vivid electric neon sky-cyan rim -> tight luminous bright ice-cyan plasma core!
COL_CYAN_RIM = np.array([0.000, 0.600, 1.000], dtype=np.float32)
COL_CYAN_CORE = np.array([0.450, 0.945, 1.000], dtype=np.float32)

core_curve = np.power(np.clip(b_core, 0.0, 1.0), 1.55)
col_cyan = COL_CYAN_RIM[None, None, :] * (1.0 - core_curve[:, :, None]) + COL_CYAN_CORE[None, None, :] * core_curve[:, :, None]

target_rgb = (
    bw_gold_s[:, :, None] * COL_GOLD[None, None, :] * ao_gold[:, :, None]
    + bw_red_s[:, :, None] * COL_RED[None, None, :] * ao_red[:, :, None]
    + bw_silver_s[:, :, None] * COL_SILVER[None, None, :] * ao_silver[:, :, None]
    + bw_cyan_s[:, :, None] * col_cyan
) * seam_gr[:, :, None]
target_rgb = np.clip(target_rgb, 0.0, 1.0)

# Target PBR Metallic & Roughness matching IronPig_MK85's own healthy Helmet Gold & Flank Red!
target_met = bw_gold_s * 0.52 + bw_red_s * 0.50 + bw_silver_s * 0.56 + bw_cyan_s * 0.00
target_rgh = bw_gold_s * 0.33 + bw_red_s * 0.36 + bw_silver_s * 0.32 + bw_cyan_s * 0.12

# Blend ONLY where bw_edit > 0 (leaving 100% of untouched pig bit-for-bit identical!)
new_bc = orig_bc.copy()
new_bc[:, :, :3] = orig_rgb * (1.0 - bw_edit[:, :, None]) + target_rgb * bw_edit[:, :, None]

new_met = orig_met.copy()
m_val = orig_met[:, :, 0] * (1.0 - bw_edit) + target_met * bw_edit
new_met[:, :, 0] = m_val
new_met[:, :, 1] = m_val
new_met[:, :, 2] = m_val

new_rgh = orig_rgh.copy()
r_val = orig_rgh[:, :, 0] * (1.0 - bw_edit) + target_rgh * bw_edit
new_rgh[:, :, 0] = r_val
new_rgh[:, :, 1] = r_val
new_rgh[:, :, 2] = r_val

# Push updated pixels cleanly into disk PNG + live packed Blender images!
REPAIRED_DIR = os.path.join(OUT_DIR, "repaired_tex")
os.makedirs(REPAIRED_DIR, exist_ok=True)

def write_np_to_img(img_name, arr, colorspace):
    out_png = os.path.join(REPAIRED_DIR, img_name + ".png")
    # 1. Save fresh 4K PNG via clean temporary image datablock
    tmp = bpy.data.images.new("_TMP_WritePNG", width=W, height=H, alpha=True)
    tmp.colorspace_settings.name = colorspace
    tmp.pixels.foreach_set(arr.ravel())
    tmp.filepath_raw = out_png
    tmp.file_format = 'PNG'
    tmp.save()
    bpy.data.images.remove(tmp)

    # 2. Reload into the existing named image datablock and pack cleanly!
    im = bpy.data.images[img_name]
    if im.packed_file is not None:
        im.unpack(method='REMOVE')
    im.filepath = out_png
    im.filepath_raw = out_png
    im.colorspace_settings.name = colorspace
    im.reload()
    im.pack()
    im.update()

write_np_to_img("TEX_IronPig_MK85_BaseColor", new_bc, 'sRGB')
write_np_to_img("TEX_IronPig_MK85_Metallic", new_met, 'Non-Color')
write_np_to_img("TEX_IronPig_MK85_Roughness", new_rgh, 'Non-Color')
diff_px = int((np.abs(new_bc[:, :, :3] - orig_bc[:, :, :3]).max(axis=2) > 0.01).sum())
print(f"[MK85 Repaint] Composited, saved & packed 4K textures in {time.time()-t_comp:.2f}s! Changed pixels: {diff_px:,}")

# ---------------------------------------------------------------------------
# 7. Wire clean procedural Cyan Energy Emission into MAT_IronPig_MK85
#    (glows strictly on saturated cyan energy pixels: Arc Reactor, Eyes, Wings, Thruster, Vents!)
# ---------------------------------------------------------------------------
mat = bpy.data.materials.get("MAT_IronPig_MK85")
if mat and mat.use_nodes:
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    bc_node = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name == "TEX_IronPig_MK85_BaseColor"), None)
    if bsdf and bc_node:
        # Remove any old auto-emission helper nodes before rewiring cleanly
        for n in list(nt.nodes):
            if n.name.startswith("_MK85_CyanEmi_"):
                nt.nodes.remove(n)

        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.name = "_MK85_CyanEmi_Sep"
        sep.location = (bc_node.location.x + 300, bc_node.location.y - 320)

        # b_minus_r = B - R
        sub_br = nt.nodes.new("ShaderNodeMath")
        sub_br.name = "_MK85_CyanEmi_SubBR"
        sub_br.operation = 'SUBTRACT'
        sub_br.location = (sep.location.x + 180, sep.location.y + 40)

        # Note: BaseColor is sRGB->Linear inside shader!
        # In linear space: vivid cyan [0.02..0.66, 0.72..0.97, 1.0] has:
        #   B_lin ~ 0.90..1.00, G_lin ~ 0.45..0.93, R_lin ~ 0.002..0.40
        #   So B_lin - R_lin > 0.35 AND G_lin > 0.30 AND B_lin > 0.45!
        mr_br = nt.nodes.new("ShaderNodeMapRange")
        mr_br.name = "_MK85_CyanEmi_MR_BR"
        mr_br.inputs["From Min"].default_value = 0.25
        mr_br.inputs["From Max"].default_value = 0.55
        mr_br.location = (sub_br.location.x + 180, sub_br.location.y + 40)

        mr_g = nt.nodes.new("ShaderNodeMapRange")
        mr_g.name = "_MK85_CyanEmi_MR_G"
        mr_g.inputs["From Min"].default_value = 0.22
        mr_g.inputs["From Max"].default_value = 0.48
        mr_g.location = (sub_br.location.x + 180, sub_br.location.y - 160)

        mul_mask = nt.nodes.new("ShaderNodeMath")
        mul_mask.name = "_MK85_CyanEmi_MulMask"
        mul_mask.operation = 'MULTIPLY'
        mul_mask.location = (mr_br.location.x + 180, mr_br.location.y - 40)

        mul_str = nt.nodes.new("ShaderNodeMath")
        mul_str.name = "_MK85_CyanEmi_Strength"
        mul_str.operation = 'MULTIPLY'
        mul_str.inputs[1].default_value = 1.65
        mul_str.location = (mul_mask.location.x + 180, mul_mask.location.y)

        tint_emi = nt.nodes.new("ShaderNodeMix")
        tint_emi.name = "_MK85_CyanEmi_Tint"
        tint_emi.data_type = 'RGBA'
        tint_emi.blend_type = 'MULTIPLY'
        tint_emi.inputs["Factor"].default_value = 0.80
        tint_emi.inputs["B"].default_value = (0.01, 0.72, 1.0, 1.0)
        tint_emi.location = (mul_mask.location.x + 180, mul_mask.location.y + 180)

        nt.links.new(bc_node.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Blue"], sub_br.inputs[0])
        nt.links.new(sep.outputs["Red"], sub_br.inputs[1])
        nt.links.new(sub_br.outputs["Value"], mr_br.inputs["Value"])
        nt.links.new(sep.outputs["Green"], mr_g.inputs["Value"])
        nt.links.new(mr_br.outputs["Result"], mul_mask.inputs[0])
        nt.links.new(mr_g.outputs["Result"], mul_mask.inputs[1])
        nt.links.new(mul_mask.outputs["Value"], mul_str.inputs[0])
        nt.links.new(bc_node.outputs["Color"], tint_emi.inputs["A"])
        nt.links.new(tint_emi.outputs["Result"], bsdf.inputs["Emission Color"])
        nt.links.new(mul_str.outputs["Value"], bsdf.inputs["Emission Strength"])
        print("[MK85 Repaint] Wired clean procedural Cyan Energy Emission into MAT_IronPig_MK85!")

print(f"[MK85 Repaint] ALL DONE in {time.time()-t0_start:.2f}s!")
