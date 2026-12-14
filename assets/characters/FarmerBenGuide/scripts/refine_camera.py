import json, os, math
import numpy as np
import cv2
from scipy.optimize import minimize

REF_PATH = r"C:/Users/DarkRecon/.gemini/antigravity/brain/b7ae62cb-4b46-4c7c-8f6c-4376fd1072e3/.user_uploaded/media_1797266749200_cc9bae11.png"
WORK_DIR = r"D:\ModelPigHappyPigFarm\farmer_ben_guide\work"

with open(os.path.join(WORK_DIR, "cam_params.json")) as f:
    cp = json.load(f)

W, H = cp["width"], cp["height"]
vcenter = np.array(cp["vcenter"], dtype=np.float64)
fg = (cv2.imread(os.path.join(WORK_DIR, "ref_fg_mask.png"), 0) > 128).astype(np.uint8)
dist_out = cv2.distanceTransform(1 - fg, cv2.DIST_L2, 5)
dist_in = cv2.distanceTransform(fg, cv2.DIST_L2, 5)

# Load 200k evenly strided vertices (dense enough for 0-dilation exact pixel coverage!)
verts_all = np.load(os.path.join(WORK_DIR, "verts_all.npy"))
verts = verts_all[::3].astype(np.float64)
print("Using verts:", verts.shape)

def rot_matrix(yaw, pitch, roll):
    cy, sy = np.cos(yaw), np.sin(yaw)
    cp_, sp = np.cos(pitch), np.sin(pitch)
    cr, sr = np.cos(roll), np.sin(roll)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cp_, -sp], [0, sp, cp_]])
    Ry = np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
    return Ry @ Rx @ Rz

def project_pts(pts, params):
    yaw, pitch, roll, cam_dist, focal_px, cx, cy = params
    R = rot_matrix(yaw, pitch, roll)
    p = (pts - vcenter) @ R.T
    depth = np.maximum(0.2, p[:, 1] + cam_dist)
    u = focal_px * (p[:, 0] / depth) + cx
    v = -focal_px * (p[:, 2] / depth) + cy
    return u, v, depth

def render_exact_mask(u, v, w, h):
    ui = np.round(u).astype(np.int32)
    vi = np.round(v).astype(np.int32)
    valid = (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
    m = np.zeros((h, w), dtype=np.uint8)
    m[vi[valid], ui[valid]] = 1
    # Close tiny 1px pinholes without expanding outer silhouette:
    k = np.ones((3, 3), np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    return m

def loss_full(params):
    u, v, _ = project_pts(verts, params)
    pred = render_exact_mask(u, v, W, H)
    inter = np.logical_and(pred > 0, fg > 0).sum()
    union = np.logical_or(pred > 0, fg > 0).sum()
    iou = inter / max(1, union)
    fp = (pred > 0) & (fg == 0)
    fn = (pred == 0) & (fg > 0)
    chamfer = (dist_out[fp].sum() + dist_in[fn].sum()) / (W * H)
    return (1.0 - iou) + 0.05 * chamfer

p0 = np.array(cp["params"], dtype=np.float64)
# Slightly boost initial focal_px to undo previous radius=3 bias
p0[4] *= 1.025
steps = [0.03, 0.03, 0.02, 0.25, 60.0, 8.0, 8.0]
sim = [p0.copy()]
for i, st in enumerate(steps):
    q = p0.copy(); q[i] += st; sim.append(q)

res = minimize(loss_full, p0, method="Nelder-Mead",
               options={"initial_simplex": np.array(sim), "maxiter": 400, "xatol": 1e-4, "fatol": 1e-5})

# Verify with ALL 749,410 vertices
u, v, depth = project_pts(verts_all.astype(np.float64), res.x)
pred = render_exact_mask(u, v, W, H)
final_iou = float(np.logical_and(pred > 0, fg > 0).sum() / np.logical_or(pred > 0, fg > 0).sum())
print(f"Refined EXACT rigid IoU: {final_iou:.5f}")
print("  angles deg:", np.rad2deg(res.x[:3]).round(3).tolist())
print("  dist:", round(res.x[3], 4), "focal_px:", round(res.x[4], 2), "cx,cy:", (round(res.x[5], 2), round(res.x[6], 2)))

cp["params"] = res.x.tolist()
cp["iou"] = final_iou
with open(os.path.join(WORK_DIR, "cam_params.json"), "w") as f:
    json.dump(cp, f, indent=2)
print("Updated cam_params.json")
