"""Export P024 rest-pose rig + meshes to Roblox FBX and GLB, then re-import each to verify."""
import os
import sys
import json
import bpy

sys.path.insert(0, os.path.expandvars(r"%USERPROFILE%\.claude\skills\blender-export-pipelines\scripts"))
import export_asset  # noqa: E402

PROJ = r"D:\ModelPigHappyPigFarm\P024_FrostKnightPig"
EXP = os.path.join(PROJ, "exports")
os.makedirs(EXP, exist_ok=True)
OBJS = ["P024_Rig", "P024_HeadAssembly", "P024_Body"]


def run():
    fbx = os.path.join(EXP, "P024_FrostKnightPig_BaseMesh.fbx")
    glb = os.path.join(EXP, "P024_FrostKnightPig.glb")
    r_fbx = export_asset.run(preset="roblox", objects=OBJS, out=fbx, no_anim=True, set=["use_armature_deform_only=False"])
    r_glb = export_asset.run(preset="roblox_gltf", objects=OBJS, out=glb, no_anim=True, set=["export_def_bones=False"])
    verify = {}
    for path, op in ((fbx, "fbx"), (glb, "gltf")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if op == "fbx":
            bpy.ops.import_scene.fbx(filepath=path)
        else:
            bpy.ops.import_scene.gltf(filepath=path)
        arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]
        verify[os.path.basename(path)] = {
            "size_kb": round(os.path.getsize(path) / 1024, 1),
            "bones": len(arms[0].data.bones) if arms else 0,
            "meshes": {m.name: len(m.data.polygons) for m in meshes},
            "materials": len(bpy.data.materials),
        }
    return {"ok": True, "fbx_ok": r_fbx.get("ok"), "glb_ok": r_glb.get("ok"), "verify": verify}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))

