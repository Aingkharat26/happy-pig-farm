"""Export P023 BaseMesh FBX, All-Clips GLB, all 15 individual FBX animation clips, verify FBX re-import,
and render Cycles OptiX GPU Hero shots for Form A (PigMode) and Form B (JetMode).
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SYS_EXPORT = r"C:\Users\DarkRecon\.gemini\antigravity\brain\73acdb72-74e6-4b92-8024-6b04c4ed24d0\scratch\bs\blender-skills-main\skills\blender-export-pipelines\scripts"
SYS_LIGHT  = r"C:\Users\DarkRecon\.gemini\antigravity\brain\73acdb72-74e6-4b92-8024-6b04c4ed24d0\scratch\bs\blender-skills-main\skills\blender-lighting-lookdev\scripts"
sys.path.insert(0, SYS_EXPORT)
sys.path.insert(0, SYS_LIGHT)
import export_asset  # noqa: E402

PROJ_DIR = r"D:\ModelPigHappyPigFarm\P023_AeroMechaPig"
EXP_DIR  = os.path.join(PROJ_DIR, "exports")
CLIP_DIR = os.path.join(EXP_DIR, "fbx_clips")
GLB_DIR  = os.path.join(EXP_DIR, "glb")
REN_DIR  = os.path.join(PROJ_DIR, "renders")
for d in (EXP_DIR, CLIP_DIR, GLB_DIR, REN_DIR):
    os.makedirs(d, exist_ok=True)


def setup_studio_camera_and_lights(target_center, dist=4.6, elev_deg=22.0, azim_deg=-38.0):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons.get('cycles')
    if prefs:
        cp = prefs.preferences
        for dt in ('OPTIX', 'CUDA'):
            try:
                cp.compute_device_type = dt
                cp.get_devices()
                for dev in cp.devices:
                    dev.use = True
                scene.cycles.device = 'GPU'
                break
            except Exception:
                pass
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.film_transparent = False

    # Clean dark hangar studio backdrop world
    if not scene.world:
        scene.world = bpy.data.worlds.new("P023_World")
    scene.world.use_nodes = True
    bg = next((n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs['Color'].default_value = (0.025, 0.030, 0.042, 1.0)
        bg.inputs['Strength'].default_value = 0.9

    # Remove old temp lights/cameras
    for o in list(bpy.data.objects):
        if o.name.startswith("_Studio_"):
            bpy.data.objects.remove(o, do_unlink=True)

    def add_area(name, loc, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        direction = Vector(target_center) - lo.location
        lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        return lo

    add_area("_Studio_Key",  (target_center[0] - 3.6, target_center[1] - 3.8, target_center[2] + 3.6), 420.0, 3.2, (1.0, 0.96, 0.92))
    add_area("_Studio_Fill", (target_center[0] + 4.0, target_center[1] - 2.6, target_center[2] + 2.0), 180.0, 3.8, (0.78, 0.90, 1.00))
    add_area("_Studio_Rim",  (target_center[0] + 0.5, target_center[1] + 4.2, target_center[2] + 2.8), 320.0, 2.6, (0.55, 0.92, 1.00))

    cam_d = bpy.data.cameras.new("_Studio_Cam")
    cam_d.lens = 52.0
    cam_o = bpy.data.objects.new("_Studio_Cam", cam_d)
    scene.collection.objects.link(cam_o)
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    eye = Vector(target_center) + Vector((
        dist * math.cos(el) * math.sin(az),
        -dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cam_o.location = eye
    cam_o.rotation_euler = (Vector(target_center) - eye).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_o


def run():
    blend_path = os.path.join(PROJ_DIR, "P023_AeroMechaPig.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    rig = bpy.data.objects["P023_Rig"]
    objs = ["P023_Rig", "P023_HeadAssembly", "P023_AeroBodyArmor"]

    # 1. Reset to pure grounded PigMode rest pose and export BaseMesh FBX + AllClips GLB!
    rig.animation_data.action = None
    scene.frame_set(1)
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

    base_fbx = os.path.join(EXP_DIR, "P023_AeroMechaPig_BaseMesh.fbx")
    r_base = export_asset.run(
        preset="roblox",
        objects=objs,
        out=base_fbx,
        no_anim=True,
        set=["use_armature_deform_only=False"],
    )

    all_glb = os.path.join(GLB_DIR, "P023_AeroMechaPig_AllClips.glb")
    r_glb = export_asset.run(
        preset="roblox_gltf",
        objects=objs,
        out=all_glb,
        no_anim=False,
        set=["export_def_bones=False", "export_animation_mode=ACTIONS"],
    )

    # 2. Export each of the 15 named Actions to its own verified FBX clip!
    clip_exports = []
    action_names = sorted(a.name for a in bpy.data.actions)
    for aname in action_names:
        act = bpy.data.actions[aname]
        f0, f1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
        scene.frame_start = f0
        scene.frame_end = f1
        rig.animation_data.action = act
        rig.animation_data.action_slot = act.slots[0]
        scene.frame_set(f0)

        out_clip = os.path.join(CLIP_DIR, f"P023_{aname}.fbx")
        bpy.ops.object.select_all(action='DESELECT')
        for nm in objs:
            bpy.data.objects[nm].select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.fbx(
            filepath=out_clip,
            use_selection=True,
            object_types={'ARMATURE', 'MESH'},
            apply_scale_options='FBX_SCALE_UNITS',
            use_mesh_modifiers=True,
            mesh_smooth_type='FACE',
            add_leaf_bones=False,
            use_armature_deform_only=False,
            armature_nodetype='NULL',
            bake_anim=True,
            bake_anim_use_all_actions=False,
            bake_anim_use_nla_strips=False,
            bake_anim_force_startend_keying=True,
            bake_anim_simplify_factor=0.0,
            path_mode='COPY',
            embed_textures=False,
        )
        clip_exports.append({"clip": aname, "fbx": out_clip, "size_kb": round(os.path.getsize(out_clip) / 1024.0, 1), "frames": [f0, f1]})

    # 3. Render Cycles OptiX Hero Shots of Form A (PigMode) and Form B (JetMode)!
    act_tf = bpy.data.actions["10_TransformToJet"]
    rig.animation_data.action = act_tf
    rig.animation_data.action_slot = act_tf.slots[0]

    scene.frame_set(1)
    setup_studio_camera_and_lights(target_center=(0.0, -0.10, 0.96), dist=4.6, elev_deg=20.0, azim_deg=-36.0)
    ren_pig = os.path.join(REN_DIR, "P023_FormA_PigMode_Hero.png")
    scene.render.filepath = ren_pig
    bpy.ops.render.render(write_still=True)

    scene.frame_set(121)
    setup_studio_camera_and_lights(target_center=(0.0, -0.25, 1.15), dist=5.4, elev_deg=22.0, azim_deg=-38.0)
    ren_jet = os.path.join(REN_DIR, "P023_FormB_JetMode_Hero.png")
    scene.render.filepath = ren_jet
    bpy.ops.render.render(write_still=True)

    # 4. Re-import verification in a fresh empty scene (Section 11 requirement!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=base_fbx)
    imp_rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    imp_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    base_verify = {
        "armatures": len(imp_rigs),
        "bones": len(imp_rigs[0].data.bones) if imp_rigs else 0,
        "scale": [round(s, 4) for s in imp_rigs[0].scale] if imp_rigs else [],
        "meshes": [m.name for m in imp_meshes],
    }

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(CLIP_DIR, "P023_10_TransformToJet.fbx"))
    tf_acts = list(bpy.data.actions)
    tf_verify = {
        "actions_imported": len(tf_acts),
        "frame_range": [round(x, 1) for x in tf_acts[0].frame_range] if tf_acts else [],
    }

    return {
        "ok": True,
        "base_fbx": base_fbx,
        "base_size_kb": round(os.path.getsize(base_fbx) / 1024.0, 1),
        "glb_summary": r_glb.get("files", [{}])[0].get("summary"),
        "clips_exported": len(clip_exports),
        "base_reimport": base_verify,
        "transform_reimport": tf_verify,
        "renders": [ren_pig, ren_jet],
    }


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
