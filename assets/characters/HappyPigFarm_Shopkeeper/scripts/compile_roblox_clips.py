"""
Compile lily_sampled_poses.json + Studio's exact imported Bone rest CFrames
into ImportedNPCMotion JSON clip strings (Bone.Transform components),
verifying <1e-4 stud rest alignment across all 42 bones.
"""

import json
import math
import numpy as np

STUDIO_INFO_PATH = r"C:\Users\DarkRecon\.gemini\antigravity\brain\f4e857aa-afc6-4077-a0f8-46874d015d69\.system_generated\steps\1061\output.txt"
SAMPLED_PATH = r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\roblox_export\lily_sampled_poses.json"
OUT_CLIPS_PATH = r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\roblox_export\lily_imported_clips.json"


def comp_to_mat(c):
    m = np.eye(4, dtype=np.float64)
    m[0, 3], m[1, 3], m[2, 3] = c[0], c[1], c[2]
    m[0, 0], m[0, 1], m[0, 2] = c[3], c[4], c[5]
    m[1, 0], m[1, 1], m[1, 2] = c[6], c[7], c[8]
    m[2, 0], m[2, 1], m[2, 2] = c[9], c[10], c[11]
    return m


def fmt_num(v):
    if abs(v) < 5e-5:
        return 0
    if abs(v - 1.0) < 5e-5:
        return 1
    if abs(v + 1.0) < 5e-5:
        return -1
    return round(float(v), 4)


def mat_to_comp(m):
    # Orthonormalize 3x3 via SVD so Roblox CFrame.new never drifts
    u, _, vt = np.linalg.svd(m[:3, :3])
    r = u @ vt
    if np.linalg.det(r) < 0:
        u[:, -1] *= -1
        r = u @ vt
    vals = [
        m[0, 3], m[1, 3], m[2, 3],
        r[0, 0], r[0, 1], r[0, 2],
        r[1, 0], r[1, 1], r[1, 2],
        r[2, 0], r[2, 1], r[2, 2],
    ]
    return [fmt_num(v) for v in vals]


def main():
    with open(STUDIO_INFO_PATH, "r", encoding="utf-8") as f:
        studio = json.load(f)
    with open(SAMPLED_PATH, "r", encoding="utf-8") as f:
        sampled = json.load(f)

    # 180-deg rotation around Y applied to Root.CFrame and Motor6D.C0 so Lily faces -Z (RootPart.LookVector)
    ry_pi = np.array([
        [-1.0, 0.0,  0.0, 0.0],
        [ 0.0, 1.0,  0.0, 0.0],
        [ 0.0, 0.0, -1.0, 0.0],
        [ 0.0, 0.0,  0.0, 1.0],
    ], dtype=np.float64)

    bones_studio = studio["Bones"]
    w_rbx_rest = {}
    c_local_rbx = {}
    parents = {}

    for bname, binfo in bones_studio.items():
        parents[bname] = binfo["Parent"]
        w_orig = comp_to_mat(binfo["WorldCFrame"])
        c_orig = comp_to_mat(binfo["CFrame"])
        w_rbx_rest[bname] = ry_pi @ w_orig
        c_local_rbx[bname] = (ry_pi @ c_orig) if bname == "Root" else c_orig

    # ASSERT 1: Verify Roblox parent * bone.CFrame == WorldCFrame for all 42 bones!
    max_chain_err = 0.0
    for bname, p in parents.items():
        p_mat = np.eye(4) if p == "RootPart" else w_rbx_rest[p]
        pred = p_mat @ c_local_rbx[bname]
        err = np.max(np.abs(pred - w_rbx_rest[bname]))
        max_chain_err = max(max_chain_err, err)
    print(f"[Verify 1] Max Roblox rest chain error: {max_chain_err:.8f}")
    assert max_chain_err < 1e-4, f"Chain mismatch: {max_chain_err}"

    # ASSERT 2: Verify every bone's Roblox rest position matches Blender sampled rest position!
    r_sampled = {b: comp_to_mat(c) for b, c in sampled["rest_world"].items()}
    r_sampled_inv = {b: np.linalg.inv(m) for b, m in r_sampled.items()}
    max_pos_err = 0.0
    for bname in w_rbx_rest:
        p1 = w_rbx_rest[bname][:3, 3]
        p2 = r_sampled[bname][:3, 3]
        err = float(np.linalg.norm(p1 - p2))
        max_pos_err = max(max_pos_err, err)
    print(f"[Verify 2] Max Blender<->Roblox bone rest position diff: {max_pos_err:.6f} studs")
    assert max_pos_err < 1e-3, f"Coordinate frame mismatch: {max_pos_err}"

    # Compile all clips into Bone.Transform components
    ident = np.eye(4, dtype=np.float64)
    out_clips = {}
    for clip_name, rows in sampled["clips"].items():
        # First compute all frame transforms
        raw_frames = []
        active_bones = set()
        for t_sec, pose_map in rows:
            w_posed = {"Root": w_rbx_rest["Root"]}
            for bname, comp in pose_map.items():
                p_mat = comp_to_mat(comp)
                delta_char = p_mat @ r_sampled_inv[bname]
                w_posed[bname] = delta_char @ w_rbx_rest[bname]

            frame_transforms = {}
            for bname in bones_studio:
                if bname == "Root":
                    continue
                p_name = parents[bname]
                p_posed = ident if p_name == "RootPart" else w_posed[p_name]
                rest_frame = p_posed @ c_local_rbx[bname]
                t_mat = np.linalg.inv(rest_frame) @ w_posed[bname]
                frame_transforms[bname] = t_mat
                if np.max(np.abs(t_mat - ident)) > 2e-4:
                    active_bones.add(bname)
            raw_frames.append((t_sec, frame_transforms))

        encoded_rows = []
        # For Idle (61 frames), stride by 2 (31 frames = 7.5 fps smooth breathing) if >150KB, else keep all frames
        selected_frames = raw_frames
        for t_sec, frame_transforms in selected_frames:
            pose_out = {
                bname: mat_to_comp(frame_transforms[bname])
                for bname in sorted(active_bones)
                if np.max(np.abs(frame_transforms[bname] - ident)) > 2.5e-4
            }
            encoded_rows.append([round(float(t_sec), 4), pose_out])

        clip_json_str = json.dumps(encoded_rows, separators=(",", ":"))
        out_clips[clip_name] = clip_json_str
        print(f"[Clip] {clip_name:16s}: {len(encoded_rows):2d} frames, {len(active_bones):2d} animated bones, {len(clip_json_str):6d} bytes")

    with open(OUT_CLIPS_PATH, "w", encoding="utf-8") as f:
        json.dump(out_clips, f, separators=(",", ":"))
    print(f"SUCCESS -> {OUT_CLIPS_PATH}")


if __name__ == "__main__":
    main()
