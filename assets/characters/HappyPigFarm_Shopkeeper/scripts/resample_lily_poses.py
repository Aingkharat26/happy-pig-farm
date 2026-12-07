"""
Re-sample lily_sampled_poses.json from HappyPigFarm_Shopkeeper.blend
preserving each pose bone's authored rotation_mode ('XYZ' Euler!) and matching OBJECT action slot!
"""
import json, math, os, bpy
from mathutils import Euler, Matrix

EXPORT_DIR = r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\roblox_export"
ROBLOX_SCALE = 4.42
A_B2R = Matrix(((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)))

def mat_to_rbx(m4):
    r3 = A_B2R @ m4.to_3x3() @ A_B2R.transposed()
    r3.normalize()
    t = (A_B2R @ m4.translation) * ROBLOX_SCALE
    return [
        round(t.x, 6), round(t.y, 6), round(t.z, 6),
        round(r3[0][0], 6), round(r3[0][1], 6), round(r3[0][2], 6),
        round(r3[1][0], 6), round(r3[1][1], 6), round(r3[1][2], 6),
        round(r3[2][0], 6), round(r3[2][1], 6), round(r3[2][2], 6),
    ]

rig = bpy.data.objects["Shopkeeper_Rig"]
orig_rot_modes = {pb.name: pb.rotation_mode for pb in rig.pose.bones}
deform_bones = [b.name for b in rig.data.bones if b.use_deform]

def reset_pose():
    if rig.animation_data:
        rig.animation_data.use_nla = False
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.rotation_mode = orig_rot_modes[pb.name]
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

def bind_action(act):
    if not rig.animation_data:
        rig.animation_data_create()
    rig.animation_data.use_nla = False
    rig.animation_data.action = act
    for s in act.slots:
        if getattr(s, "target_id_type", "OBJECT") == "OBJECT":
            rig.animation_data.action_slot = s
            break

def sample_action(name, f_start, f_end, step=2, extra=()):
    reset_pose()
    act = bpy.data.actions[name]
    bind_action(act)
    frames = sorted(set(list(range(f_start, f_end + 1, step)) + [f_end] + list(extra)))
    rows = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        t_sec = round((f - f_start) / 30.0, 4)
        rows.append([t_sec, {b: mat_to_rbx(rig.matrix_world @ rig.pose.bones[b].matrix) for b in deform_bones}])
    return rows

# Import procedural pose functions from export_roblox_lily
import sys
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\scripts")
from export_roblox_lily import talking_pose_fn, present_products_pose_fn, look_around_pose_fn

def sample_proc(dur, fps, fn):
    n = int(round(dur * fps))
    rows = []
    for i in range(n + 1):
        t = i / fps
        u = t / dur
        reset_pose()
        fn(rig, u, t)
        bpy.context.view_layer.update()
        rows.append([round(t, 4), {b: mat_to_rbx(rig.matrix_world @ rig.pose.bones[b].matrix) for b in deform_bones}])
    return rows

reset_pose()
rest_roblox = {b.name: mat_to_rbx(rig.matrix_world @ b.matrix_local) for b in rig.data.bones if b.use_deform or b.name == "Root"}
bone_parents = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones if b.use_deform or b.name == "Root"}

clips = {
    "Idle": sample_action("Idle", 1, 121, step=2),
    "Greeting": sample_action("Greet", 1, 73, step=2, extra=(18, 22, 27, 35, 43, 52)),
}
clips["Wave"] = clips["Greeting"]
clips["Talking"] = sample_proc(2.4, 15, talking_pose_fn)
clips["PresentProducts"] = sample_proc(2.8, 15, present_products_pose_fn)
clips["LookAround"] = sample_proc(2.8, 15, look_around_pose_fn)

# Print peak wave Hand.R height in Greeting to verify full double-wave!
hand_y = [r[1]["Hand.R"][1] for r in clips["Greeting"]]
print(f"Greeting Hand.R Y range: [{min(hand_y):.3f}, {max(hand_y):.3f}] studs (rest={rest_roblox['Hand.R'][1]:.3f})")

out_p = os.path.join(EXPORT_DIR, "lily_sampled_poses.json")
with open(out_p, "w", encoding="utf-8") as f:
    json.dump({"scale": ROBLOX_SCALE, "bone_parents": bone_parents, "rest_world": rest_roblox, "clips": clips}, f, separators=(",", ":"))
print("RESAMPLED_OK")
