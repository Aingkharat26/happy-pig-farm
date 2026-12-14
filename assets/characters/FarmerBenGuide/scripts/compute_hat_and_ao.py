import os, json, time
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
nv = len(verts)

# -------------------------------------------------------------------------
# 1. Compute exact Hat Frame from FLAT CROWN TOP!
# -------------------------------------------------------------------------
# Looking at ortho_grid_sheet: the flat top of the hat crown sits at z > 1.04,
# tilted back ~24 deg so normal is approx (0, +0.40, +0.91).
# Let's select crown-top vertices: z > 1.02, r from (-0.02, 0.04) < 0.13, normal_z > 0.75, normal_y > 0.15
r_crown = np.hypot(verts[:, 0] + 0.02, verts[:, 1] - 0.03)
crown_top = (verts[:, 2] > 1.03) & (r_crown < 0.14) & (normals[:, 2] > 0.78) & (normals[:, 1] > 0.15)
# Actually crown top center is slightly shifted back because tilt is backward!
# Let's iteratively fit plane to top-most vertices along axis!
hat_axis = np.array([0.0, np.sin(np.deg2rad(24.0)), np.cos(np.deg2rad(24.0))], dtype=np.float64)
for it in range(5):
    proj_h = verts @ hat_axis
    h_max = proj_h.max()
    # Flat crown top is within 1.8cm of h_max and normal aligned with hat_axis (> 0.94)
    ndot = normals @ hat_axis
    top_pts = verts[(proj_h > h_max - 0.022) & (ndot > 0.93)]
    if len(top_pts) < 100:
        top_pts = verts[(proj_h > h_max - 0.035) & (ndot > 0.88)]
    mean_p = top_pts.mean(axis=0)
    _, _, Vt = np.linalg.svd(top_pts - mean_p, full_matrices=False)
    ax = Vt[2]
    if ax[2] < 0:
        ax = -ax
    hat_axis = ax / np.linalg.norm(ax)

print(f"Fitted exact hat_axis from crown top: {hat_axis.round(4)}, tilt={np.rad2deg(np.arccos(hat_axis[2])):.2f} deg (n_top={len(top_pts)})")

# Orthonormal hat basis: u_hat ~ +X, v_hat ~ +Y_tilted, hat_axis ~ +Z_tilted
u_hat = np.cross(np.array([0.0, 1.0, 0.0]), hat_axis)
u_hat /= np.linalg.norm(u_hat)
v_hat = np.cross(hat_axis, u_hat)
v_hat /= np.linalg.norm(v_hat)

# Center hat origin at the centroid of the flat crown top projected down onto crown axis!
# Refine center using the cylindrical crown wall 3..12cm below crown top!
h_all = verts @ hat_axis
h_top = h_all.max()
wall_mask = (h_all > h_top - 0.13) & (h_all < h_top - 0.04) & (np.abs(normals @ hat_axis) < 0.35)
wall_pts = verts[wall_mask]
# Fit circle center in (u_hat, v_hat)
wu = wall_pts @ u_hat
wv = wall_pts @ v_hat
# Algebraic circle fit: 2*cx*u + 2*cy*v + c = u^2 + v^2
A = np.column_stack([2 * wu, 2 * wv, np.ones_like(wu)])
b = wu**2 + wv**2
sol, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
hat_cx, hat_cy = sol[0], sol[1]
hat_origin = hat_cx * u_hat + hat_cy * v_hat + h_top * hat_axis

rel = verts - hat_origin
hx = rel @ u_hat
hy = rel @ v_hat
hz = rel @ hat_axis  # 0 at crown top, negative going down!
hr = np.hypot(hx, hy)
htheta = np.arctan2(hy, hx)  # -pi/2 is front!

# Print exact crown radius profile below crown top (hz from 0 down to -0.26 in 4mm bins)
print("\nHat crown profile (hz from crown top):")
for z0 in np.arange(-0.24, 0.00, 0.005):
    # Exclude pig pin at front-right (hx > 0.04, hy < -0.10)
    m = (hz >= z0) & (hz < z0 + 0.005) & (hr > 0.12) & (hr < 0.24) & ~((hx > 0.03) & (hy < -0.10))
    if m.sum() > 80:
        print(f"  hz={z0:+.3f}..{z0+0.005:+.3f}: r_med={np.median(hr[m]):.4f} r_p90={np.percentile(hr[m],90):.4f} (n={m.sum()})")

hat_frame = {
    "origin": hat_origin.tolist(),
    "u": u_hat.tolist(),
    "v": v_hat.tolist(),
    "axis": hat_axis.tolist(),
    "h_top": float(h_top),
}
with open(os.path.join(WORK_DIR, "hat_frame.json"), "w") as f:
    json.dump(hat_frame, f, indent=2)

# -------------------------------------------------------------------------
# 2. Compute Fast Per-Vertex Mean Curvature (Concave Creases) + Local Cavity AO!
# -------------------------------------------------------------------------
t1 = time.time()
# Build sparse adjacency matrix & compute Laplacian displacement (v - avg_neighbor_v)
e0 = tris[:, [0, 1]]
e1 = tris[:, [1, 2]]
e2 = tris[:, [2, 0]]
edges = np.vstack([e0, e1, e2])
# Undirected symmetric edges
u_e = np.concatenate([edges[:, 0], edges[:, 1]])
v_e = np.concatenate([edges[:, 1], edges[:, 0]])

# Edge lengths
diff = verts[u_e] - verts[v_e]
elen = np.linalg.norm(diff, axis=1).astype(np.float32)

# Compute multi-scale Laplacian curvature (1-ring and 3-ring smoothed)
# Degree & neighbor average via sparse matmul
W_adj = sparse.csr_matrix((np.ones(len(u_e), dtype=np.float32), (u_e, v_e)), shape=(nv, nv))
W_adj.sum_duplicates()
W_adj.data[:] = 1.0  # binary adjacency
deg = np.array(W_adj.sum(axis=1)).ravel()
inv_deg = 1.0 / np.maximum(deg, 1.0)
P = sparse.diags(inv_deg) @ W_adj  # row-normalized averaging operator

# Smooth positions at 2 scales: fine (2 steps) & medium (8 steps)
v_s2 = P @ (P @ verts)
v_s8 = v_s2.copy()
for _ in range(6):
    v_s8 = P @ v_s8

# Positive = convex ridge, Negative = concave valley/crease!
curv_fine = ((verts - v_s2) * normals).sum(axis=1)
curv_med  = ((verts - v_s8) * normals).sum(axis=1)

# Concave crease strength (0 on flat/convex, positive in concave valleys!)
concave = np.clip(-curv_med * 320.0, 0.0, 3.0) + np.clip(-curv_fine * 650.0, 0.0, 2.0)

# Also compute a clean stylized Crevice AO factor (0.55 in deep crevices, 1.0 on open/convex surfaces)
# Use multi-scale smoothed cavity (15 steps for broad AO + 3 steps for crisp stitch/weave lines!)
v_s20 = v_s8.copy()
for _ in range(14):
    v_s20 = P @ v_s20
curv_broad = ((verts - v_s20) * normals).sum(axis=1)

ao_fine = np.clip(1.0 + curv_fine * 180.0, 0.65, 1.08)
ao_med  = np.clip(1.0 + curv_med  * 95.0,  0.58, 1.06)
ao_broad = np.clip(1.0 + curv_broad * 38.0, 0.68, 1.05)
crevice_ao = np.clip(ao_fine * 0.35 + ao_med * 0.40 + ao_broad * 0.25, 0.52, 1.06).astype(np.float32)

np.save(os.path.join(WORK_DIR, "concave.npy"), concave.astype(np.float32))
np.save(os.path.join(WORK_DIR, "crevice_ao.npy"), crevice_ao)
print(f"Computed curvature & crevice_ao in {time.time()-t1:.2f}s (ao p5={np.percentile(crevice_ao,5):.3f}, p50={np.percentile(crevice_ao,50):.3f}, p95={np.percentile(crevice_ao,95):.3f})")

# Save quick back/side preview of crevice_ao to see how crisp the stitches/weave/creases look!
def render_attr_ortho(vals, x_idx, y_idx, depth_idx, x_sign, depth_sign, W=420, H=620):
    xmin, xmax, zmin, zmax = -0.40, 0.40, -0.02, 1.18
    px = ((verts[:, x_idx] * x_sign - xmin) / (xmax - xmin) * (W - 1)).astype(np.int32)
    pz = ((zmax - verts[:, y_idx]) / (zmax - zmin) * (H - 1)).astype(np.int32)
    depth = verts[:, depth_idx] * depth_sign
    valid = (px >= 0) & (px < W) & (pz >= 0) & (pz < H)
    px, pz, depth, v = px[valid], pz[valid], depth[valid], vals[valid]
    order = np.argsort(-depth)
    img = np.full((H, W), 40, dtype=np.uint8)
    img[pz[order], px[order]] = np.clip(v[order] * 230, 0, 255).astype(np.uint8)
    return img

ao_vis = np.hstack([
    render_attr_ortho(crevice_ao, 0, 2, 1, +1, +1),
    render_attr_ortho(crevice_ao, 0, 2, 1, -1, -1),
    render_attr_ortho(crevice_ao, 1, 2, 0, +1, +1),
    render_attr_ortho(crevice_ao, 1, 2, 0, -1, -1),
])
cv2.imwrite(os.path.join(WORK_DIR, "crevice_ao_check.png"), ao_vis)
print(f"Saved crevice_ao_check.png. Total time: {time.time()-t0:.2f}s")
