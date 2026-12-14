import os
import numpy as np
import cv2

REF_PATH = r"C:/Users/DarkRecon/.gemini/antigravity/brain/b7ae62cb-4b46-4c7c-8f6c-4376fd1072e3/.user_uploaded/media_1797266749200_cc9bae11.png"
WORK_DIR = r"D:\ModelPigHappyPigFarm\farmer_ben_guide\work"

ref_rgba = cv2.imread(REF_PATH, cv2.IMREAD_UNCHANGED)
clay_rgba = cv2.imread(os.path.join(WORK_DIR, "mesh_clay_front.png"), cv2.IMREAD_UNCHANGED)
fg_ref = (cv2.imread(os.path.join(WORK_DIR, "ref_fg_mask.png"), 0) > 128).astype(np.uint8)
fg_clay = (clay_rgba[:, :, 3] > 128).astype(np.uint8)

H, W = ref_rgba.shape[:2]
iou_before = (fg_ref & fg_clay).sum() / (fg_ref | fg_clay).sum()
print(f"IoU BEFORE warp: {iou_before:.5f}")

ref_bgr = np.where(fg_ref[:, :, None] > 0, ref_rgba[:, :, :3], 255).astype(np.uint8)
clay_bgr = np.where(fg_clay[:, :, None] > 0, clay_rgba[:, :, :3], 255).astype(np.uint8)

# 1. Build a CLEAN foreground-dilated reference image FIRST (so warping/sampling NEVER pulls white background!)
# Erode fg_ref by 2px to strip any anti-aliased white border halo pixels!
fg_eroded = cv2.erode(fg_ref, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
# Nearest-neighbor fill from fg_eroded into entire image using distanceTransformWithLabels!
dist, labels = cv2.distanceTransformWithLabels(1 - fg_eroded, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
# Map labels -> pixel coords of fg_eroded
fg_ys, fg_xs = np.where(fg_eroded > 0)
# Wait: cv2 labels are 1-indexed over zero-pixels in row-major order!
idx = np.clip(labels - 1, 0, len(fg_ys) - 1)
ref_dilated = ref_rgba[:, :, :3][fg_ys[idx], fg_xs[idx]]
# Restore exact interior pixels
ref_dilated = np.where(fg_eroded[:, :, None] > 0, ref_rgba[:, :, :3], ref_dilated)

# 2. Compute feature maps that match BETWEEN clay render and colored reference!
# Best cross-modal features:
#   (a) Signed distance field of silhouette (aligns outer boundaries!)
#   (b) Blurred Sobel edge magnitude inside foreground (aligns eyes, mouth, nose, hat band, pig pin, badge, clipboard, piglet, boots!)
def make_feature_img(bgr, fg_mask):
    # Signed distance field normalized to 0..127
    d_in = cv2.distanceTransform(fg_mask, cv2.DIST_L2, 5)
    d_out = cv2.distanceTransform(1 - fg_mask, cv2.DIST_L2, 5)
    sdf = np.clip((d_in - d_out) * 2.0 + 128.0, 0, 255).astype(np.float32)

    # Edge magnitude on luminance + color channels (captures internal contours!)
    blur = cv2.GaussianBlur(bgr.astype(np.float32), (5, 5), 1.2)
    gx = cv2.Sobel(blur, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(blur, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt((gx**2 + gy**2).sum(axis=2))
    # Suppress outer silhouette edge so internal edges have high contrast
    inner = cv2.erode(fg_mask, np.ones((7, 7), np.uint8)).astype(np.float32)
    mag_inner = mag * inner
    p95 = np.percentile(mag_inner[inner > 0], 95) if (inner > 0).any() else 1.0
    mag_norm = np.clip(mag_inner / max(p95, 1e-3), 0, 1.5)
    mag_blur = cv2.GaussianBlur(mag_norm, (9, 9), 2.5)
    # Combine SDF + internal edges
    feat = np.clip(sdf * 0.65 + mag_blur * 90.0, 0, 255).astype(np.uint8)
    return feat, mag_blur

feat_clay, edge_clay = make_feature_img(clay_bgr, fg_clay)
feat_ref, edge_ref = make_feature_img(ref_bgr, fg_ref)

# Compute multi-scale optical flow from clay -> ref (so flow(x_clay, y_clay) = (dx, dy) to sample from ref!)
# Stage 1: Coarse silhouette + structure flow (large window, strongly smoothed)
flow = cv2.calcOpticalFlowFarneback(
    feat_clay, feat_ref, None,
    pyr_scale=0.5, levels=5, winsize=45, iterations=8, poly_n=7, poly_sigma=1.5, flags=0
)
# Smooth flow to keep warp diffeomorphic (no folding, no text distortion!)
flow[:, :, 0] = cv2.GaussianBlur(flow[:, :, 0], (0, 0), 14.0)
flow[:, :, 1] = cv2.GaussianBlur(flow[:, :, 1], (0, 0), 14.0)

# Clamp max shift to +/- 22px
flow = np.clip(flow, -22.0, 22.0)

# Stage 2: Fine residual refinement using warped features!
grid_x, grid_y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
map_x1 = grid_x + flow[:, :, 0]
map_y1 = grid_y + flow[:, :, 1]
feat_ref_w1 = cv2.remap(feat_ref, map_x1, map_y1, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
fg_ref_w1 = cv2.remap(fg_ref, map_x1, map_y1, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

flow2 = cv2.calcOpticalFlowFarneback(
    feat_clay, feat_ref_w1, None,
    pyr_scale=0.5, levels=4, winsize=25, iterations=6, poly_n=5, poly_sigma=1.2, flags=0
)
flow2[:, :, 0] = cv2.GaussianBlur(flow2[:, :, 0], (0, 0), 9.0)
flow2[:, :, 1] = cv2.GaussianBlur(flow2[:, :, 1], (0, 0), 9.0)
flow2 = np.clip(flow2, -10.0, 10.0)

total_flow = flow + flow2
# Final mild smoothing for C-infinity smoothness
total_flow[:, :, 0] = cv2.GaussianBlur(total_flow[:, :, 0], (0, 0), 5.0)
total_flow[:, :, 1] = cv2.GaussianBlur(total_flow[:, :, 1], (0, 0), 5.0)

map_x = grid_x + total_flow[:, :, 0]
map_y = grid_y + total_flow[:, :, 1]

# Warp both the dilated clean reference and the fg mask
ref_warped_dilated = cv2.remap(ref_dilated, map_x, map_y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
fg_ref_warped = cv2.remap(fg_ref, map_x, map_y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

iou_after = (fg_ref_warped & fg_clay).sum() / (fg_ref_warped | fg_clay).sum()
print(f"IoU AFTER warp:  {iou_after:.5f}")
print(f"Flow stats inside clay: max|dx|={np.abs(total_flow[:,:,0][fg_clay>0]).max():.1f}px, max|dy|={np.abs(total_flow[:,:,1][fg_clay>0]).max():.1f}px, median mag={np.median(np.hypot(total_flow[:,:,0][fg_clay>0], total_flow[:,:,1][fg_clay>0])):.2f}px")

# Save warped clean texture (both 1x and 2x Lanczos upscaled with edge-clean dilation!)
cv2.imwrite(os.path.join(WORK_DIR, "ref_warped_dilated.png"), ref_warped_dilated)
np.save(os.path.join(WORK_DIR, "warp_flow.npy"), total_flow)

# Build diagnostic image: Left = 50/50 blend of warped ref + clay; Middle = clay green edges on warped ref; Right = warped ref masked by clay
warped_masked = np.where(fg_clay[:, :, None] > 0, ref_warped_dilated, 255).astype(np.uint8)
blend = cv2.addWeighted(warped_masked, 0.55, clay_bgr, 0.45, 0)
edges_clay = cv2.Canny(cv2.cvtColor(clay_bgr, cv2.COLOR_BGR2GRAY), 40, 110)
edge_vis = warped_masked.copy()
edge_vis[edges_clay > 0] = [0, 255, 0]
diag = np.hstack([blend, edge_vis, warped_masked])
cv2.imwrite(os.path.join(WORK_DIR, "warp_check.png"), diag)
print("Saved warp_check.png and ref_warped_dilated.png")
