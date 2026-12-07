"""Export P025: rigged base FBX (rest pose), one FBX per clip, all-clips GLB; re-import to verify.
Usage: run_in_blender.py --blend P025_SleighPig.blend export_p025.py
"""
import os
import sys
import json
import bpy

sys.path.insert(0, os.path.expandvars(r"%USERPROFILE%\.claude\skills\blender-export-pipelines\scripts"))
import export_asset  # noqa: E402

PROJ = r"D:\ModelPigHappyPigFarm\P025_SleighPig"
EXP = os.path.join(PROJ, "exports")
CLIPDIR = os.path.join(EXP, "fbx_clips")
os.makedirs(CLIPDIR, exist_ok=True)
OBJS = ["P025_Rig", "P025_PigForm", "P025_SleighForm", "P025_FX_Rings"]
CLIPS = ["Pig_Idle", "Pig_Run", "Pig_AirRun", "Transform_ToSleigh", "Sleigh_Fly", "Transform_ToPig", "Full_Transform_Loop"]


def run():
    sc = bpy.context.scene
    rig = bpy.data.objects["P025_Rig"]
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    res = {}
    base = os.path.join(EXP, "P025_SleighPig_Rigged.fbx")
    res["base"] = export_asset.run(preset="roblox", objects=OBJS, out=base, no_anim=True,
                                   set=["use_armature_deform_only=False", "add_leaf_bones=False"]).get("ok")
    for i, name in enumerate(CLIPS, 1):
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        rig.animation_data.action_slot = act.slots[0]
        sc.frame_start, sc.frame_end = int(act.frame_range[0]), int(act.frame_range[1])
        out = os.path.join(CLIPDIR, f"P025_{i:02d}_{name}.fbx")
        r = export_asset.run(preset="roblox", objects=OBJS, out=out,
                             set=["use_armature_deform_only=False", "add_leaf_bones=False", "bake_anim_step=1.0"])
        res[name] = r.get("ok")
    rig.animation_data.action = None
    for tr in rig.animation_data.nla_tracks:
        tr.mute = False
    glb = os.path.join(EXP, "P025_SleighPig_AllClips.glb")
    res["glb"] = export_asset.run(preset="roblox_gltf", objects=OBJS, out=glb, set=["export_def_bones=False"]).get("ok")

    verify = {}
    for path in [base, glb, os.path.join(CLIPDIR, "P025_07_Full_Transform_Loop.fbx")]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if path.endswith(".fbx"):
            bpy.ops.import_scene.fbx(filepath=path)
        else:
            bpy.ops.import_scene.gltf(filepath=path)
        arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
        verify[os.path.basename(path)] = {
            "kb": round(os.path.getsize(path) / 1024, 1),
            "bones": len(arms[0].data.bones) if arms else 0,
            "meshes": {m.name: len(m.data.polygons) for m in bpy.data.objects if m.type == "MESH"},
            "actions": [(a.name, tuple(round(x) for x in a.frame_range)) for a in bpy.data.actions][:10],
        }
    return {"ok": all(v for v in res.values()), "results": res, "verify": verify}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
