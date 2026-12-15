"""Write clean uncompressed Roblox Binary Model (`SC001_AnimSaves.rbxm`)
containing all 8 Secret-tier Astral Thunder Pig KeyframeSequences from `SC001_RobloxClips.json`.
"""
import json
import math
import os
import struct

IN_JSON = r"D:\ModelPigHappyPigFarm\AstralThunderPig_Secret\exports\SC001_RobloxClips.json"
RBXM_PATH = r"D:\ModelPigHappyPigFarm\AstralThunderPig_Secret\exports\SC001_AnimSaves.rbxm"
SCALE = 5.28  # 0.615m Blender height * 5.28 = 3.25 studs at 1x (BodyScale=1.45 -> ~4.7 studs Secret presence)


def str32(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<I", len(b)) + b


def zigzag32(n: int) -> int:
    return ((n << 1) ^ (n >> 31)) & 0xFFFFFFFF


def interleave_u32(vals) -> bytes:
    n = len(vals)
    b0, b1, b2, b3 = bytearray(n), bytearray(n), bytearray(n), bytearray(n)
    for i, v in enumerate(vals):
        b0[i] = (v >> 24) & 0xFF
        b1[i] = (v >> 16) & 0xFF
        b2[i] = (v >> 8) & 0xFF
        b3[i] = v & 0xFF
    return bytes(b0) + bytes(b1) + bytes(b2) + bytes(b3)


def encode_referents(refs) -> bytes:
    deltas, prev = [], 0
    for r in refs:
        deltas.append(zigzag32(r - prev))
        prev = r
    return interleave_u32(deltas)


def encode_rbx_floats(vals) -> bytes:
    uvals = []
    for f in vals:
        u = struct.unpack("<I", struct.pack("<f", float(f)))[0]
        uvals.append(((u << 1) | (u >> 31)) & 0xFFFFFFFF)
    return interleave_u32(uvals)


def make_chunk(name: bytes, payload: bytes) -> bytes:
    assert len(name) == 4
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


def main():
    data = json.load(open(IN_JSON, "r", encoding="utf-8"))
    bones = [b for b in data["order"] if b != "Root"]

    next_ref = 0
    folders, sequences, keyframes, poses = [], [], [], []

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
        pose_cnt = 0
        for t, bmap in c["frames"]:
            kf_ref = alloc()
            keyframes.append((kf_ref, f"KF_{int(round(t * 1000))}", float(t), seq_ref))
            rp_ref = alloc()
            poses.append((rp_ref, "RootPart", 1.0, 0, 0, (0.0, 0.0, 0.0), IDENT_MAT, kf_ref))
            for bn in bones:
                v = bmap.get(bn)
                if not v:
                    continue
                p_ref = alloc()
                poses.append((
                    p_ref, bn, 1.0, 0, 0,
                    (v[0] * SCALE, v[1] * SCALE, v[2] * SCALE),
                    quat_to_mat3(v[3], v[4], v[5], v[6]),
                    rp_ref,
                ))
                pose_cnt += 1
        print(f"  PACKED {cname:30s}: {len(c['frames']):2d} keyframes, {pose_cnt:4d} bone poses (loop={c['loop']})")

    total_insts = next_ref
    chunks = []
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
        rot_bytes = bytearray()
        for m in mat_list:
            rot_bytes.append(0)
            rot_bytes += struct.pack("<9f", *m)
        xs = [p[0] for p in pos_list]
        ys = [p[1] for p in pos_list]
        zs = [p[2] for p in pos_list]
        payload = struct.pack("<I", tid) + str32(name) + b"\x10" + bytes(rot_bytes) + encode_rbx_floats(xs) + encode_rbx_floats(ys) + encode_rbx_floats(zs)
        chunks.append(make_chunk(b"PROP", payload))

    prop_str(0, "Name", [x[1] for x in folders])
    prop_str(1, "Name", [x[1] for x in sequences])
    prop_bool(1, "Loop", [x[2] for x in sequences])
    prop_enum(1, "Priority", [x[3] for x in sequences])
    prop_str(2, "Name", [x[1] for x in keyframes])
    prop_float(2, "Time", [x[2] for x in keyframes])
    prop_str(3, "Name", [x[1] for x in poses])
    prop_float(3, "Weight", [x[2] for x in poses])
    prop_enum(3, "EasingStyle", [x[3] for x in poses])
    prop_enum(3, "EasingDirection", [x[4] for x in poses])
    prop_cframe(3, "CFrame", [x[5] for x in poses], [x[6] for x in poses])

    links = (
        [(x[0], x[7]) for x in poses]
        + [(x[0], x[3]) for x in keyframes]
        + [(x[0], x[4]) for x in sequences]
        + [(x[0], x[2]) for x in folders]
    )
    prnt_payload = b"\x00" + struct.pack("<I", len(links)) + encode_referents([c for c, _ in links]) + encode_referents([p for _, p in links])
    chunks.append(make_chunk(b"PRNT", prnt_payload))
    chunks.append(make_chunk(b"END\x00", b"</roblox>"))

    header = b"<roblox!\x89\xff\x0d\x0a\x1a\x0a" + struct.pack("<HIIQ", 0, len(type_specs), total_insts, 0)
    blob = header + b"".join(chunks)
    with open(RBXM_PATH, "wb") as f:
        f.write(blob)
    print(f"WROTE {RBXM_PATH} -> {len(blob):,} bytes ({total_insts:,} instances, {len(sequences)} SC001 clips)")


if __name__ == "__main__":
    main()
