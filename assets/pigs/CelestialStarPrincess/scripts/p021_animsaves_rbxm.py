# P021 Celestial Star Princess Pig: AnimSaves rbxm writer (copied from the P030 V2 pipeline, paths changed)
"""Step 8: Write a clean, uncompressed Roblox Binary Model (`P021_AnimSaves.rbxm`)
containing the P021 farm KeyframeSequences directly from `P021_AnimPoses.json`!
Zero external dependencies, 100% deterministic, uploads directly via Open Cloud `POST /assets/v1/assets`.
"""
import json
import math
import os
import struct

EXPORT_DIR = r"D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess\roblox"
JSON_PATH = os.path.join(EXPORT_DIR, "P021_AnimPoses.json")
RBXM_PATH = os.path.join(EXPORT_DIR, "P021_AnimSaves.rbxm")


def str32(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<I", len(b)) + b


def zigzag32(n: int) -> int:
    return ((n << 1) ^ (n >> 31)) & 0xFFFFFFFF


def interleave_u32(vals) -> bytes:
    """Roblox binary format interleaves big-endian 32-bit values into 4 byte planes."""
    n = len(vals)
    b0, b1, b2, b3 = bytearray(n), bytearray(n), bytearray(n), bytearray(n)
    for i, v in enumerate(vals):
        b0[i] = (v >> 24) & 0xFF
        b1[i] = (v >> 16) & 0xFF
        b2[i] = (v >> 8) & 0xFF
        b3[i] = v & 0xFF
    return bytes(b0) + bytes(b1) + bytes(b2) + bytes(b3)


def encode_referents(refs) -> bytes:
    deltas = []
    prev = 0
    for r in refs:
        deltas.append(zigzag32(r - prev))
        prev = r
    return interleave_u32(deltas)


def encode_rbx_floats(vals) -> bytes:
    """Roblox float32 rotates IEEE754 bits left by 1 (sign bit moves to LSB), then interleaves."""
    uvals = []
    for f in vals:
        u = struct.unpack("<I", struct.pack("<f", float(f)))[0]
        rot = ((u << 1) | (u >> 31)) & 0xFFFFFFFF
        uvals.append(rot)
    return interleave_u32(uvals)


def make_chunk(name: bytes, payload: bytes) -> bytes:
    assert len(name) == 4
    # comp_len = 0 signals uncompressed payload to Roblox's binary deserializer
    return name + struct.pack("<III", 0, len(payload), 0) + payload


def quat_to_mat3(qx, qy, qz, qw):
    n = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw) or 1.0
    x, y, z, w = qx / n, qy / n, qz / n, qw / n
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return (
        1.0 - 2.0 * (yy + zz), 2.0 * (xy - wz),       2.0 * (xz + wy),
        2.0 * (xy + wz),       1.0 - 2.0 * (xx + zz), 2.0 * (yz - wx),
        2.0 * (xz - wy),       2.0 * (yz + wx),       1.0 - 2.0 * (xx + yy),
    )


def simplify_bone_track(samples, pos_tol=0.005, rot_tol=0.005):
    if len(samples) <= 2:
        return samples
    if all(
        abs(v[0]) < 1e-3 and abs(v[1]) < 1e-3 and abs(v[2]) < 1e-3 and abs(1.0 - abs(v[6])) < 5e-4
        for _, v in samples
    ):
        return []

    def interp_err(a_t, a_v, b_t, b_v, m_t, m_v):
        alpha = (m_t - a_t) / max(1e-6, b_t - a_t)
        pe = max(abs((a_v[i] + (b_v[i] - a_v[i]) * alpha) - m_v[i]) for i in range(3))
        dot = sum(a_v[i] * b_v[i] for i in range(3, 7))
        sgn = -1.0 if dot < 0 else 1.0
        q_lerp = [a_v[i] + (sgn * b_v[i] - a_v[i]) * alpha for i in range(3, 7)]
        q_len = math.sqrt(sum(x * x for x in q_lerp)) or 1.0
        q_lerp = [x / q_len for x in q_lerp]
        q_dot = abs(sum(q_lerp[i] * m_v[i + 3] for i in range(4)))
        re = math.sqrt(max(0.0, 1.0 - min(1.0, q_dot))) * 2.0
        return pe, re

    keep = {0, len(samples) - 1}

    def recurse(i0, i1):
        if i1 <= i0 + 1:
            return
        a_t, a_v = samples[i0]
        b_t, b_v = samples[i1]
        worst_i, worst_score = -1, 0.0
        for i in range(i0 + 1, i1):
            pe, re = interp_err(a_t, a_v, b_t, b_v, samples[i][0], samples[i][1])
            sc = max(pe / pos_tol, re / rot_tol)
            if sc > worst_score:
                worst_score = sc
                worst_i = i
        if worst_score > 1.0 and worst_i != -1:
            keep.add(worst_i)
            recurse(i0, worst_i)
            recurse(worst_i, i1)

    recurse(0, len(samples) - 1)
    return [samples[i] for i in sorted(keep)]


def main():
    data = json.load(open(JSON_PATH, "r", encoding="utf-8"))
    bones = data["bones"]

    # Collect instances by type:
    # 0: Folder, 1: KeyframeSequence, 2: Keyframe, 3: Pose
    next_ref = 0
    folders = []      # (ref, name, parent)
    sequences = []    # (ref, name, loop, priority, parent)
    keyframes = []    # (ref, name, time, parent)
    poses = []        # (ref, name, weight, style, dir, pos3, mat9, parent)

    def alloc():
        nonlocal next_ref
        r = next_ref
        next_ref += 1
        return r

    root_folder_ref = alloc()
    folders.append((root_folder_ref, "AnimSaves", -1))

    IDENT_MAT = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)

    for cname, c in data["clips"].items():
        seq_ref = alloc()
        sequences.append((seq_ref, cname, bool(c["loop"]), 2, root_folder_ref))

        frames = c["frames"]
        per_bone = {bn: [] for bn in bones}
        for fr in frames:
            t = fr["t"]
            pdict = fr["p"]
            for bn in bones:
                per_bone[bn].append((t, pdict.get(bn, [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])))

        tol = 0.005 if "Transform" in cname else 0.004
        by_time = {}
        pose_cnt = 0
        for bn in bones:
            simp = simplify_bone_track(per_bone[bn], pos_tol=tol, rot_tol=tol)
            for t, vals in simp:
                by_time.setdefault(t, []).append((bn, vals))
                pose_cnt += 1
        by_time.setdefault(0.0, [])
        by_time.setdefault(c["length"], [])

        for t in sorted(by_time.keys()):
            kf_ref = alloc()
            keyframes.append((kf_ref, f"KF_{int(round(t * 1000))}", float(t), seq_ref))
            rp_ref = alloc()
            poses.append((rp_ref, "Root", 1.0, 0, 0, (0.0, 0.0, 0.0), IDENT_MAT, kf_ref))
            for bn, v in by_time[t]:
                p_ref = alloc()
                poses.append((p_ref, bn, 1.0, 0, 0, (v[0], v[1], v[2]), quat_to_mat3(v[3], v[4], v[5], v[6]), rp_ref))

        print(f"  PACKED {cname:24s}: {len(by_time):2d} keyframes, {pose_cnt:4d} bone poses (loop={c['loop']})")

    total_insts = next_ref
    chunks = []

    # --- INST chunks (types 0..3) ---
    type_specs = [
        (0, "Folder",           [x[0] for x in folders]),
        (1, "KeyframeSequence", [x[0] for x in sequences]),
        (2, "Keyframe",         [x[0] for x in keyframes]),
        (3, "Pose",             [x[0] for x in poses]),
    ]
    for tid, cls_name, refs in type_specs:
        payload = struct.pack("<I", tid) + str32(cls_name) + b"\x00" + struct.pack("<I", len(refs)) + encode_referents(refs)
        chunks.append(make_chunk(b"INST", payload))

    def prop_str(tid, name, vals):
        chunks.append(make_chunk(b"PROP", struct.pack("<I", tid) + str32(name) + b"\x01" + b"".join(str32(v) for v in vals)))

    def prop_bool(tid, name, vals):
        chunks.append(make_chunk(b"PROP", struct.pack("<I", tid) + str32(name) + b"\x02" + bytes(1 if v else 0 for v in vals)))

    def prop_float(tid, name, vals):
        chunks.append(make_chunk(b"PROP", struct.pack("<I", tid) + str32(name) + b"\x04" + encode_rbx_floats(vals)))

    def prop_enum(tid, name, vals):
        chunks.append(make_chunk(b"PROP", struct.pack("<I", tid) + str32(name) + b"\x12" + interleave_u32(vals)))

    def prop_cframe(tid, name, pos_list, mat_list):
        # CFrame (0x10): per instance (0x00 + 9 little-endian float32), then interleaved X[], Y[], Z[]!
        rot_bytes = bytearray()
        for m in mat_list:
            rot_bytes.append(0)
            rot_bytes += struct.pack("<9f", *m)
        xs = [p[0] for p in pos_list]
        ys = [p[1] for p in pos_list]
        zs = [p[2] for p in pos_list]
        payload = struct.pack("<I", tid) + str32(name) + b"\x10" + bytes(rot_bytes) + encode_rbx_floats(xs) + encode_rbx_floats(ys) + encode_rbx_floats(zs)
        chunks.append(make_chunk(b"PROP", payload))

    # --- PROP chunks ---
    # 0: Folder
    prop_str(0, "Name", [x[1] for x in folders])
    # 1: KeyframeSequence
    prop_str(1, "Name", [x[1] for x in sequences])
    prop_bool(1, "Loop", [x[2] for x in sequences])
    prop_enum(1, "Priority", [x[3] for x in sequences])
    # 2: Keyframe
    prop_str(2, "Name", [x[1] for x in keyframes])
    prop_float(2, "Time", [x[2] for x in keyframes])
    # 3: Pose
    prop_str(3, "Name", [x[1] for x in poses])
    prop_float(3, "Weight", [x[2] for x in poses])
    prop_enum(3, "EasingStyle", [x[3] for x in poses])
    prop_enum(3, "EasingDirection", [x[4] for x in poses])
    prop_cframe(3, "CFrame", [x[5] for x in poses], [x[6] for x in poses])

    # --- PRNT chunk (children before parents, or any valid referent order) ---
    # Collect all (child_ref, parent_ref) in bottom-up order: poses -> keyframes -> sequences -> folders
    links = (
        [(x[0], x[7]) for x in poses]
        + [(x[0], x[3]) for x in keyframes]
        + [(x[0], x[4]) for x in sequences]
        + [(x[0], x[2]) for x in folders]
    )
    child_refs = [c for c, _ in links]
    parent_refs = [p for _, p in links]
    prnt_payload = b"\x00" + struct.pack("<I", len(links)) + encode_referents(child_refs) + encode_referents(parent_refs)
    chunks.append(make_chunk(b"PRNT", prnt_payload))

    # --- END chunk ---
    chunks.append(make_chunk(b"END\x00", b"</roblox>"))

    header = b"<roblox!\x89\xff\x0d\x0a\x1a\x0a" + struct.pack("<HIIQ", 0, len(type_specs), total_insts, 0)
    assert len(header) == 32

    blob = header + b"".join(chunks)
    with open(RBXM_PATH, "wb") as f:
        f.write(blob)
    print(f"WROTE {RBXM_PATH} -> {len(blob):,} bytes ({total_insts:,} instances, P021 farm clips)")


if __name__ == "__main__":
    main()
