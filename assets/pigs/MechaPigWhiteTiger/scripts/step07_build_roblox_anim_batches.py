"""Step 7: Pack all 9 baked P026 animations from P026_AnimPoses.json into ultra-compact
base64 binary blobs embedded in small Luau builder scripts (~20-35 KB each) that create
genuine Roblox KeyframeSequence instances inside P026_MechaTigerPig.AnimSaves.
"""
import base64
import json
import math
import os
import struct

EXPORT_DIR = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\roblox_export"
JSON_PATH = os.path.join(EXPORT_DIR, "P026_AnimPoses.json")
OUT_DIR = os.path.join(EXPORT_DIR, "lua_anims")
os.makedirs(OUT_DIR, exist_ok=True)


def simplify_bone_track(samples, pos_tol=0.012, rot_tol=0.012):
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


def clamp_i16(v: float) -> int:
    return max(-32767, min(32767, int(round(v))))


def pack_clip_binary(clip_name, clip_data, bones, bone_idx):
    """Pack a clip into compact little-endian binary:
      uint16 num_keyframes
      For each keyframe:
        uint16 time_ms (time * 1000)
        uint16 num_poses
        For each pose (13 bytes):
          uint8 bone_id (1..96)
          int16 px*1000, py*1000, pz*1000  (range +/-32.7 studs, 0.001 stud precision!)
          int16 qx*32000, qy*32000, qz*32000  (qw >= 0 enforced, reconstructed via sqrt(1 - x^2 - y^2 - z^2)!)
    """
    frames = clip_data["frames"]
    per_bone = {bn: [] for bn in bones}
    for fr in frames:
        t = fr["t"]
        pdict = fr["p"]
        for bn in bones:
            per_bone[bn].append((t, pdict.get(bn, [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])))

    tol = 0.022 if "Transform" in clip_name else 0.016
    by_time = {}
    pose_total = 0
    for bn in bones:
        simp = simplify_bone_track(per_bone[bn], pos_tol=tol, rot_tol=tol)
        bi = bone_idx[bn]
        for t, vals in simp:
            by_time.setdefault(t, []).append((bi, vals))
            pose_total += 1
    by_time.setdefault(0.0, [])
    by_time.setdefault(clip_data["length"], [])

    times = sorted(by_time.keys())
    buf = bytearray()
    buf += struct.pack("<H", len(times))
    for t in times:
        poses = by_time[t]
        buf += struct.pack("<HH", int(round(t * 1000.0)), len(poses))
        for bi, v in poses:
            qx, qy, qz, qw = v[3], v[4], v[5], v[6]
            qn = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw) or 1.0
            qx, qy, qz, qw = qx / qn, qy / qn, qz / qn, qw / qn
            if qw < 0.0:
                qx, qy, qz, qw = -qx, -qy, -qz, -qw
            buf += struct.pack(
                "<Bhhhhhh",
                bi,
                clamp_i16(v[0] * 1000.0),
                clamp_i16(v[1] * 1000.0),
                clamp_i16(v[2] * 1000.0),
                clamp_i16(qx * 32000.0),
                clamp_i16(qy * 32000.0),
                clamp_i16(qz * 32000.0),
            )
    b64 = base64.b64encode(bytes(buf)).decode("ascii")
    return b64, len(times), pose_total


LUA_DECODER_HEADER = r'''local m = game.Workspace:FindFirstChild("P026_MechaTigerPig_Import") or game:GetService("ServerStorage").AssetTemplates.Pigs.Limited:FindFirstChild("P026_MechaTigerPig")
assert(m, "P026 model not found")
local animSaves = m:FindFirstChild("AnimSaves")
if not animSaves then animSaves = Instance.new("Folder"); animSaves.Name = "AnimSaves"; animSaves.Parent = m end
local b64map = {}
local alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
for i = 1, 64 do b64map[string.byte(alpha, i)] = i - 1 end
local function b64decode(s)
  local n = #s
  local pad = if s:sub(-2) == "==" then 2 elseif s:sub(-1) == "=" then 1 else 0
  local out = buffer.create((n // 4) * 3 - pad)
  local oi = 0
  for i = 1, n, 4 do
    local a = b64map[string.byte(s, i)] or 0
    local b = b64map[string.byte(s, i+1)] or 0
    local c = b64map[string.byte(s, i+2)] or 0
    local d = b64map[string.byte(s, i+3)] or 0
    local v = bit32.bor(bit32.lshift(a, 18), bit32.lshift(b, 12), bit32.lshift(c, 6), d)
    if oi < buffer.len(out) then buffer.writeu8(out, oi, bit32.rshift(v, 16) % 256); oi += 1 end
    if oi < buffer.len(out) then buffer.writeu8(out, oi, bit32.rshift(v, 8) % 256); oi += 1 end
    if oi < buffer.len(out) then buffer.writeu8(out, oi, v % 256); oi += 1 end
  end
  return out
end
local function buildClip(name, loopFlag, b64)
  local old = animSaves:FindFirstChild(name); if old then old:Destroy() end
  local buf = b64decode(b64)
  local off = 0
  local nkf = buffer.readu16(buf, off); off += 2
  local kfs = Instance.new("KeyframeSequence")
  kfs.Name = name; kfs.Loop = loopFlag; kfs.Priority = Enum.AnimationPriority.Action
  for _ = 1, nkf do
    local tms = buffer.readu16(buf, off); off += 2
    local np = buffer.readu16(buf, off); off += 2
    local kf = Instance.new("Keyframe"); kf.Name = "KF_" .. tostring(tms); kf.Time = tms / 1000
    local rp = Instance.new("Pose"); rp.Name = "Root"; rp.Weight = 1; rp.CFrame = CFrame.identity; rp.Parent = kf
    for _ = 1, np do
      local bi = buffer.readu8(buf, off); off += 1
      local px = buffer.readi16(buf, off) / 1000; off += 2
      local py = buffer.readi16(buf, off) / 1000; off += 2
      local pz = buffer.readi16(buf, off) / 1000; off += 2
      local qx = buffer.readi16(buf, off) / 32000; off += 2
      local qy = buffer.readi16(buf, off) / 32000; off += 2
      local qz = buffer.readi16(buf, off) / 32000; off += 2
      local qw = math.sqrt(math.max(0, 1 - qx*qx - qy*qy - qz*qz))
      local p = Instance.new("Pose")
      p.Name = B[bi]; p.Weight = 1
      p.CFrame = CFrame.new(px, py, pz, qx, qy, qz, qw)
      p.EasingStyle = Enum.PoseEasingStyle.Linear
      p.Parent = rp
    end
    kf.Parent = kfs
  end
  kfs.Parent = animSaves
  return nkf
end
'''


def main():
    data = json.load(open(JSON_PATH, "r", encoding="utf-8"))
    bones = data["bones"]
    bone_idx = {b: i + 1 for i, b in enumerate(bones)}
    bone_tbl = "local B = {" + ",".join(f'"{b}"' for b in bones) + "}\n"

    batches = [
        ("p1_pig_walk_run", ["Pig_Walk", "Pig_Run"]),
        ("p2_to_tiger", ["Transform_Pig_To_Tiger"]),
        ("p3_tiger_idle_roar", ["Tiger_Idle", "Tiger_Roar"]),
        ("p4a_tiger_walk", ["Tiger_Walk"]),
        ("p4b_tiger_run", ["Tiger_Run"]),
        ("p5_to_pig", ["Transform_Tiger_To_Pig"]),
    ]

    tot = 0
    for bname, cnames in batches:
        parts = [bone_tbl, LUA_DECODER_HEADER, "local res = {}\n"]
        for cname in cnames:
            c = data["clips"][cname]
            b64, nkf, np = pack_clip_binary(cname, c, bones, bone_idx)
            loop_s = "true" if c["loop"] else "false"
            parts.append(f'table.insert(res, "{cname}=" .. buildClip("{cname}", {loop_s}, "{b64}"))\n')
            print(f"  {bname} -> {cname:24s}: kf={nkf:2d} poses={np:4d} b64={len(b64):,d} B")
        parts.append('game:GetService("ChangeHistoryService"):SetWaypoint("Build P026 anims ' + bname + '")\n')
        parts.append('return table.concat(res, ", ")\n')
        code = "".join(parts)
        p = os.path.join(OUT_DIR, f"{bname}.lua")
        with open(p, "w", encoding="utf-8") as f:
            f.write(code)
        sz = os.path.getsize(p)
        tot += sz
        print(f"WROTE {bname}.lua -> {sz:,} bytes")
    print(f"TOTAL across 4 compact binary-b64 batches: {tot:,} bytes")


if __name__ == "__main__":
    main()
