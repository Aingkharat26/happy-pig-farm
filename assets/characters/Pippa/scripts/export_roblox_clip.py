"""Export Pippa_Idle from Pippa.blend to Roblox ImportedNPCMotion JSON format:
[[timeSec, { "BoneName": [x,y,z, r00,r01,r02, r10,r11,r12, r20,r21,r22], ... }], ...]
"""
import json
import os
import bpy

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
OUT_DIR = os.path.join(REPO, "assets", "characters", "Pippa")
BLEND = os.path.join(OUT_DIR, "Pippa.blend")
OUT_JSON = os.path.join(OUT_DIR, "export", "Pippa_Idle_RobloxClip.json")

# Scale factor applied in Roblox Studio so LowerTorso translation matches Pippa's 5.75-stud target height!
ROBLOX_SCALE = 5.75 / 1.1625938

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
rig = bpy.data.objects["Pippa_Rig"]
act = bpy.data.actions["Pippa_Idle"]

rig.animation_data_create()
rig.animation_data.action = act
if act.slots:
    rig.animation_data.action_slot = act.slots[0]
rig.data.pose_position = "POSE"

deform_bones = [b.name for b in rig.data.bones if b.use_deform]
fps = 30.0
# Sample every 3 frames across 1..91 (31 seamless frames, 0.000s .. 3.000s)
frames = list(range(1, 92, 3))
assert frames[-1] == 91

rows = []
for f in frames:
    scene.frame_set(f)
    bpy.context.view_layer.update()
    t = round((f - 1) / fps, 4)
    pose = {}
    for bname in deform_bones:
        pb = rig.pose.bones[bname]
        m = pb.matrix_basis
        # Position scaled to Roblox studs for LowerTorso (other bones are pure rotation)
        tx = round(m[0][3] * ROBLOX_SCALE, 5)
        ty = round(m[1][3] * ROBLOX_SCALE, 5)
        tz = round(m[2][3] * ROBLOX_SCALE, 5)
        r = [
            round(m[0][0], 4), round(m[0][1], 4), round(m[0][2], 4),
            round(m[1][0], 4), round(m[1][1], 4), round(m[1][2], 4),
            round(m[2][0], 4), round(m[2][1], 4), round(m[2][2], 4),
        ]
        # Only include bones that move
        is_id = (abs(tx) < 1e-4 and abs(ty) < 1e-4 and abs(tz) < 1e-4
                 and abs(r[0] - 1) < 1e-3 and abs(r[4] - 1) < 1e-3 and abs(r[8] - 1) < 1e-3)
        if not is_id or f in (1, 91):
            pose[bname] = [tx, ty, tz] + r
    rows.append([t, pose])

os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
with open(OUT_JSON, "w", encoding="utf-8") as fp:
    json.dump(rows, fp, separators=(",", ":"))

print("@@CLIP_JSON@@", OUT_JSON, "bytes=", os.path.getsize(OUT_JSON), "frames=", len(rows), "bones=", len(deform_bones))
