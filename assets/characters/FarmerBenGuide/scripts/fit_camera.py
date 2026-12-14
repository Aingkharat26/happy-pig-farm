import json, os
import numpy as np
import cv2
from scipy.optimize import minimize

REF_PATH = r"C:/Users/DarkRecon/.gemini/antigravity/brain/b7ae62cb-4b46-4c7c-8f6c-4376fd1072e3/.user_uploaded/media_1797266749200_cc9bae11.png"
WORK_DIR = r"D:\ModelPigHappyPigFarm\farmer_ben_guide\work"

img_rgba = cv2.imread(REF_PATH, cv2.IMREAD_UNCHANGED)
H, W = img_rgba.shape[:2]
bgr = img_rgba[:, :, :3]
alpha = img_rgba[:, :, 3] if img_rgba.shape[2] == 4 else np.full((H, W), 255, np.uint8)
print(f"Alpha min={alpha.min()} max={alpha.max()} <128 count={(alpha<128).sum()}")

# Clean foreground mask: combine alpha & white background flood-fill
is_bg = (alpha < 128) | ((bgr[:, :, 0] > 246) & (bgr[:, :, 1] > 246) & (bgr[:, :, 2] > 246))
ff = is_bg.astype(np.uint8)
mask = np.zeros((H + 2, W + 2), np.uint8)
for sx, sy in [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1), (W // 2, 0), (W // 2, H - 1)]:
    if ff[sy, sx] == 1:
        cv2.floodFill(ff, mask, (sx, sy), 2)
fg = (ff != 2).astype(np.uint8)
# Keep only largest connected component (the character!)
num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
largest = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
fg = (labels == largest).astype(np.uint8)
print(f"Clean FG pixels: {fg.sum()} ({100.0*fg.sum()/(H*W):.1f}%)")

S = 4
W_s, H_s = W // S, H // S
fg_s = (cv2.resize(fg, (W_s, H_s), interpolation=cv2.INTER_AREA) > 0.5).astype(np.uint8)
dist_out = cv2.distanceTransform(1 - fg_s, cv2.DIST_L2, 5)
dist_in = cv2.distanceTransform(fg_s, cv2.DIST_L2, 5)

verts = np.load(os.path.join(WORK_DIR, "verts_sample.npy")).astype(np.float64)
vmin, vmax = verts.min(axis=0), verts.max(axis=0)
vcenter = (vmin + vmax) / 2.0

def rot_matrix(yaw, pitch, roll):
    cy, sy = np.cos(yaw), np.sin(yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)
    cr, sr = np.cos(roll), np.sin(roll)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Ry = np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
    return Ry @ Rx @ Rz

def project_pts(pts, params, mode="persp", sf=1.0):
    yaw, pitch, roll, cam_dist, f_or_s, cx, cy = params
    R = rot_matrix(yaw, pitch, roll)
    p = (pts - vcenter) @ R.T
    if mode == "persp":
        depth = np.maximum(0.2, p[:, 1] + cam_dist)
        u = f_or_s * (p[:, 0] / depth) + cx
        v = -f_or_s * (p[:, 2] / depth) + cy
    else:
        u = f_or_s * p[:, 0] + cx
        v = -f_or_s * p[:, 2] + cy
    return u * sf, v * sf

def render_mask(u, v, w, h, radius=1):
    ui = np.round(u).astype(np.int32)
    vi = np.round(v).astype(np.int32)
    valid = (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
    m = np.zeros((h, w), dtype=np.uint8)
    m[vi[valid], ui[valid]] = 1
    if radius > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*radius+1, 2*radius+1))
        m = cv2.dilate(m, k)
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(m)
    cv2.drawContours(filled, contours, -1, 1, thickness=-1)
    return filled

def eval_loss(params, mode="persp", sf=1.0/S, w=W_s, h=H_s, target=fg_s, r=1):
    u, v = project_pts(verts, params, mode=mode, sf=sf)
    pred = render_mask(u, v, w, h, radius=r)
    inter = np.logical_and(pred > 0, target > 0).sum()
    union = np.logical_or(pred > 0, target > 0).sum()
    iou = inter / max(1, union)
    if target is fg_s:
        fp = (pred > 0) & (target == 0)
        fn = (pred == 0) & (target > 0)
        chamfer = (dist_out[fp].sum() + dist_in[fn].sum()) / (w * h)
        return (1.0 - iou) + 0.08 * chamfer
    return 1.0 - iou

ys, xs = np.where(fg > 0)
fg_cx = (xs.min() + xs.max()) / 2.0
fg_cy = (ys.min() + ys.max()) / 2.0
init_scale = (ys.max() - ys.min()) / (vmax[2] - vmin[2])

# Coarse grid search over yaw, pitch, roll first!
best_grid = (1e9, None)
for yaw in np.deg2rad([-12, -6, 0, 6, 12]):
    for pitch in np.deg2rad([-12, -6, 0, 6, 12]):
        for roll in np.deg2rad([-8, -4, 0, 4, 8]):
            p = [yaw, pitch, roll, 3.0, init_scale * 3.0, fg_cx, fg_cy]
            l = eval_loss(p, "persp")
            if l < best_grid[0]:
                best_grid = (l, p)
print("Best grid persp:", best_grid[0], "angles deg:", np.rad2deg(best_grid[1][:3]).round(1).tolist())

def make_simplex(p0, steps):
    sim = [list(p0)]
    for i, st in enumerate(steps):
        q = list(p0)
        q[i] += st
        sim.append(q)
    return np.array(sim)

# Refine ORTHO
p0_o = [best_grid[1][0], best_grid[1][1], best_grid[1][2], 3.0, init_scale, fg_cx, fg_cy]
sim_o = make_simplex(p0_o, [0.08, 0.08, 0.06, 0.5, 40.0, 20.0, 20.0])
res_o = minimize(eval_loss, p0_o, args=("ortho",), method="Nelder-Mead",
                 options={"initial_simplex": sim_o, "maxiter": 1000, "xatol": 1e-4, "fatol": 1e-5})

# Refine PERSP across distances
best_p = None
for dist in [1.6, 2.2, 3.0, 4.5, 7.0]:
    p0 = [best_grid[1][0], best_grid[1][1], best_grid[1][2], dist, init_scale * dist, fg_cx, fg_cy]
    sim = make_simplex(p0, [0.08, 0.08, 0.06, dist*0.25, init_scale*dist*0.08, 20.0, 20.0])
    r = minimize(eval_loss, p0, args=("persp",), method="Nelder-Mead",
                 options={"initial_simplex": sim, "maxiter": 1000, "xatol": 1e-4, "fatol": 1e-5})
    if best_p is None or r.fun < best_p.fun:
        best_p = r

# Full-res refinement on winner (2x downscale then 1x)
for name, mode, res in [("ORTHO", "ortho", res_o), ("PERSP", "persp", best_p)]:
    u, v = project_pts(verts, res.x, mode=mode, sf=1.0)
    pred = render_mask(u, v, W, H, radius=3)
    iou = np.logical_and(pred > 0, fg > 0).sum() / np.logical_or(pred > 0, fg > 0).sum()
    print(f"{name}: IoU={iou:.5f}, angles deg={np.rad2deg(res.x[:3]).round(2).tolist()}, dist={res.x[3]:.3f}, f/s={res.x[4]:.1f}, c=({res.x[5]:.1f},{res.x[6]:.1f})")

# Fine-tune best at 1/2 resolution (384x512)
W2, H2 = W // 2, H // 2
fg2 = (cv2.resize(fg, (W2, H2), interpolation=cv2.INTER_AREA) > 0.5).astype(np.uint8)
do2 = cv2.distanceTransform(1 - fg2, cv2.DIST_L2, 5)
di2 = cv2.distanceTransform(fg2, cv2.DIST_L2, 5)

def loss_half(params, mode):
    u, v = project_pts(verts, params, mode=mode, sf=0.5)
    pred = render_mask(u, v, W2, H2, radius=2)
    inter = np.logical_and(pred > 0, fg2 > 0).sum()
    union = np.logical_or(pred > 0, fg2 > 0).sum()
    iou = inter / max(1, union)
    fp = (pred > 0) & (fg2 == 0)
    fn = (pred == 0) & (fg2 > 0)
    return (1.0 - iou) + 0.05 * (do2[fp].sum() + di2[fn].sum()) / (W2 * H2)

u_o, v_o = project_pts(verts, res_o.x, mode="ortho", sf=1.0)
iou_o = np.logical_and(render_mask(u_o, v_o, W, H, 3) > 0, fg > 0).sum() / np.logical_or(render_mask(u_o, v_o, W, H, 3) > 0, fg > 0).sum()
u_p, v_p = project_pts(verts, best_p.x, mode="persp", sf=1.0)
iou_p = np.logical_and(render_mask(u_p, v_p, W, H, 3) > 0, fg > 0).sum() / np.logical_or(render_mask(u_p, v_p, W, H, 3) > 0, fg > 0).sum()

win_mode = "persp" if iou_p >= iou_o else "ortho"
win_p0 = best_p.x if win_mode == "persp" else res_o.x
sim2 = make_simplex(win_p0, [0.02, 0.02, 0.02, 0.2, win_p0[4]*0.03, 5.0, 5.0])
res_fine = minimize(loss_half, win_p0, args=(win_mode,), method="Nelder-Mead",
                    options={"initial_simplex": sim2, "maxiter": 600, "xatol": 1e-4, "fatol": 1e-5})

u, v = project_pts(verts, res_fine.x, mode=win_mode, sf=1.0)
pred = render_mask(u, v, W, H, radius=3)
final_iou = float(np.logical_and(pred > 0, fg > 0).sum() / np.logical_or(pred > 0, fg > 0).sum())
print(f"\nFINAL WINNER: {win_mode} IoU={final_iou:.5f}")
print("  angles deg:", np.rad2deg(res_fine.x[:3]).round(3).tolist())
print("  dist:", round(res_fine.x[3], 4), "f/s:", round(res_fine.x[4], 2), "cx,cy:", (round(res_fine.x[5], 2), round(res_fine.x[6], 2)))

out_json = {
    "mode": win_mode,
    "params": res_fine.x.tolist(),
    "vcenter": vcenter.tolist(),
    "width": W,
    "height": H,
    "iou": final_iou,
}
with open(os.path.join(WORK_DIR, "cam_params.json"), "w") as f:
    json.dump(out_json, f, indent=2)

# Save clean white-background visualization
vis = np.where(fg[:, :, None] > 0, bgr, 255).astype(np.uint8)
mesh_only = (pred > 0) & (fg == 0)
ref_only = (pred == 0) & (fg > 0)
vis[mesh_only] = [0, 0, 255]     # Red = mesh extends outside ref
vis[ref_only] = [255, 80, 0]     # Blue = ref extends outside mesh
edges = cv2.Canny(pred * 255, 50, 150) > 0
vis[edges] = [0, 220, 0]         # Green = mesh silhouette outline
cv2.imwrite(os.path.join(WORK_DIR, "silhouette_fit.png"), vis)
cv2.imwrite(os.path.join(WORK_DIR, "ref_fg_mask.png"), fg * 255)
print("Saved clean silhouette_fit.png and ref_fg_mask.png")
