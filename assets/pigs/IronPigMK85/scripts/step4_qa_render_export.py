"""Step 4: Run complete QA audit, render 1920x1080 Hero Beauty + 7-Phase Transformation
Contact Sheet from the Fixed Three-Quarter Camera, and export clean Roblox-ready GLB
(strictly game collections 01..07 + IronPigMK85_Rig, zero Blender-only VFX!).
"""
import os
import json
import math
import shutil
import numpy as np
import bpy
from mathutils import Vector, Matrix

OUT_DIR = r"D:\ModelPigHappyPigFarm\IronPigMK85_Special"
MASTER_BLEND = os.path.join(OUT_DIR, "IronPigMK85_Spacial_Master.blend")
RENDER_DIR = os.path.join(OUT_DIR, "renders")
EXPORT_DIR = os.path.join(OUT_DIR, "exports")
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)

GAME_COLLECTIONS = [
    "01_Base_Pig",
    "02_Arc_Reactor",
    "03_Chest_Armor",
    "04_Body_Armor",
    "05_Leg_Armor",
    "06_Helmet",
    "07_Nanotech_Blades",
]


def stitch_grid(paths, cols, rows, out_path):
    tiles = []
    tw = th = 0
    for p in paths:
        im = bpy.data.images.load(p, check_existing=False)
        tw, th = im.size[0], im.size[1]
        arr = np.empty(tw * th * 4, dtype=np.float32)
        im.pixels.foreach_get(arr)
        tiles.append(arr.reshape((th, tw, 4)))
        bpy.data.images.remove(im)

    pad = 8
    ow = cols * tw + (cols + 1) * pad
    oh = rows * th + (rows + 1) * pad
    canvas = np.zeros((oh, ow, 4), dtype=np.float32)
    canvas[..., 0] = 0.03; canvas[..., 1] = 0.035; canvas[..., 2] = 0.042; canvas[..., 3] = 1.0

    for idx, tile in enumerate(tiles):
        r, c = idx // cols, idx % cols
        y0 = (rows - 1 - r) * (th + pad) + pad
        x0 = c * (tw + pad) + pad
        canvas[y0:y0 + th, x0:x0 + tw, :] = tile

    out_im = bpy.data.images.new("_GridTmp", width=ow, height=oh, alpha=True)
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print("Saved stitched sheet:", out_path)


def run_qa_audit():
    scene = bpy.context.scene
    arm = bpy.data.objects["IronPigMK85_Rig"]
    pig = bpy.data.objects["BasePig_LowPoly"]

    # Check all 10 required collections exist
    expected_cols = [
        "01_Base_Pig", "02_Arc_Reactor", "03_Chest_Armor", "04_Body_Armor", "05_Leg_Armor",
        "06_Helmet", "07_Nanotech_Blades", "08_Nanotech_Particles", "09_Energy_VFX", "10_Animation_Controls",
    ]
    missing_cols = [c for c in expected_cols if c not in bpy.data.collections]

    # Count game-ready tris strictly in 01..07
    game_tris = 0
    for cname in GAME_COLLECTIONS:
        for ob in bpy.data.collections[cname].objects:
            if ob.type == "MESH" and not ob.hide_render:
                game_tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)

    bad_zero = sum(1 for v in pig.data.vertices if len(v.groups) == 0)
    bad_over4 = sum(1 for v in pig.data.vertices if len(v.groups) > 4)
    min_z = min(v.co.z for v in pig.data.vertices)

    # Check required actions + loop seam on IronPig_MK85_Idle
    req_acts = ["IronPig_MK85_Transformation", "IronPig_MK85_Idle"]
    missing_acts = [a for a in req_acts if a not in bpy.data.actions]

    orig_act, orig_slot, orig_f = arm.animation_data.action, arm.animation_data.action_slot, scene.frame_current
    idle_act = bpy.data.actions["IronPig_MK85_Idle"]
    arm.animation_data.action = idle_act
    if idle_act.slots: arm.animation_data.action_slot = idle_act.slots[0]
    scene.frame_set(1)
    q0 = {pb.name: pb.rotation_quaternion.copy() for pb in arm.pose.bones}
    l0 = {pb.name: pb.location.copy() for pb in arm.pose.bones}
    scene.frame_set(180)
    max_ang = max(math.degrees(q0[pb.name].rotation_difference(pb.rotation_quaternion).angle) for pb in arm.pose.bones)
    max_loc = max((l0[pb.name] - pb.location).length for pb in arm.pose.bones)
    arm.animation_data.action = orig_act
    arm.animation_data.action_slot = orig_slot
    scene.frame_set(orig_f)

    report = {
        "missing_collections": missing_cols,
        "missing_actions": missing_acts,
        "game_ready_tris_01_to_07": game_tris,
        "bones": len(arm.data.bones),
        "bad_zero_weights": bad_zero,
        "bad_over4_weights": bad_over4,
        "ground_z": round(min_z, 5),
        "idle_loop_pop_deg": round(max_ang, 4),
        "idle_loop_pop_m": round(max_loc, 6),
        "fps": scene.render.fps,
        "resolution": f"{scene.render.resolution_x}x{scene.render.resolution_y}",
        "pass": (len(missing_cols) == 0 and len(missing_acts) == 0 and bad_zero == 0 and bad_over4 == 0 and game_tris < 20000),
    }
    print("QA AUDIT:", json.dumps(report, indent=2))
    return report


def export_roblox_glb():
    """Export strictly Roblox game-ready geometry (collections 01..07 + IronPigMK85_Rig,
    ZERO Blender-only VFX, ZERO GN reveal modifiers -> solid fully armored MK 85 pig + all NLA clips!).
    """
    scene = bpy.context.scene
    arm = bpy.data.objects["IronPigMK85_Rig"]
    orig_f, orig_act, orig_slot = scene.frame_current, arm.animation_data.action, arm.animation_data.action_slot

    # Snapshot at frame 600 (fully deployed armored Iron Pig MK 85) with rig in clean rest pose!
    scene.frame_set(600)
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

    tmp_col = bpy.data.collections.new("_RobloxExportTmp")
    scene.collection.children.link(tmp_col)
    export_objs = [arm]

    for cname in GAME_COLLECTIONS:
        for ob in list(bpy.data.collections[cname].objects):
            if ob.type != "MESH" or ob.hide_render:
                continue
            dup = ob.copy()
            dup.data = ob.data.copy()
            dup.animation_data_clear()
            # Remove Blender-only NanotechGrowth GN modifier so Roblox receives 100% solid editable armor!
            for m in list(dup.modifiers):
                if m.type == "NODES":
                    dup.modifiers.remove(m)
            tmp_col.objects.link(dup)

            if ob.name == "BasePig_LowPoly":
                dup.name = "IronPigMK85_BaseBody"
                dup.parent = arm; dup.parent_type = "OBJECT"
                dup.matrix_parent_inverse = Matrix.Identity(4)
            else:
                bname = ob.parent_bone if ob.parent_type == "BONE" else "Body"
                # Restore exact full-size rest world matrix (scale=1)
                dup.scale = (1.0, 1.0, 1.0)
                bpy.context.view_layer.update()
                mw = dup.matrix_world.copy()
                dup.parent = arm; dup.parent_type = "OBJECT"
                dup.matrix_parent_inverse = Matrix.Identity(4)
                dup.matrix_world = Matrix.Identity(4)
                dup.data.transform(mw)
                dup.data.update()
                dup.vertex_groups.clear()
                vg = dup.vertex_groups.new(name=bname)
                vg.add(list(range(len(dup.data.vertices))), 1.0, "REPLACE")
                dup.modifiers.clear()
                am = dup.modifiers.new("Armature", type="ARMATURE")
                am.object = arm
            export_objs.append(dup)

    arm.animation_data.action = orig_act
    if orig_slot: arm.animation_data.action_slot = orig_slot
    for trk in arm.animation_data.nla_tracks:
        trk.mute = False

    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in export_objs: o.select_set(True)
    bpy.context.view_layer.objects.active = arm

    glb_path = os.path.join(EXPORT_DIR, "IronPigMK85_Roblox.glb")
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
    region = next((r for r in area.regions if r.type == "WINDOW"), area.regions[0])
    with bpy.context.temp_override(window=win, area=area, region=region,
                                   object=arm, active_object=arm,
                                   selected_objects=export_objs, selected_editable_objects=export_objs):
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format="GLB",
            use_selection=True,
            export_apply=False,
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_nla_strips=True,
            export_force_sampling=True,
            export_def_bones=False,
            export_materials="EXPORT",
            export_texcoords=True,
            export_normals=True,
            export_skins=True,
        )
    print(f"Exported clean Roblox-ready GLB ({os.path.getsize(glb_path)/1024:.1f} KB):", glb_path)

    meta = {
        "asset": "IronPigMK85",
        "tier": "Special",
        "fps": 60,
        "bones": len(arm.data.bones),
        "collections_exported": GAME_COLLECTIONS,
        "clips": [
            {"name": trk.name.replace("CLIP_", ""), "frames": int(trk.strips[0].action_frame_end),
             "duration_s": round(trk.strips[0].action_frame_end / 60.0, 2)}
            for trk in arm.animation_data.nla_tracks if trk.strips
        ],
    }
    jpath = os.path.join(EXPORT_DIR, "IronPigMK85_RobloxClips.json")
    with open(jpath, "w", encoding="utf-8") as fp:
        json.dump(meta, fp, indent=2)
    print("Saved clips JSON:", jpath)

    for trk in arm.animation_data.nla_tracks: trk.mute = True
    for o in list(tmp_col.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tmp_col)
    scene.frame_set(orig_f)


def run_step4():
    bpy.ops.wm.open_mainfile(filepath=MASTER_BLEND)
    scene = bpy.context.scene

    run_qa_audit()

    # 1. Full 1920x1080 16:9 Hero Beauty Shot from Fixed Three-Quarter Camera (Phase 7 Frame 565!)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.frame_set(565)
    hero_path = os.path.join(RENDER_DIR, "IronPigMK85_Special_HeroBeauty.png")
    scene.render.filepath = hero_path
    bpy.ops.render.render(write_still=True)
    print("Rendered 1920x1080 Hero Beauty:", hero_path)

    # 2. All 7 Transformation Phases (+ Settled Final Frame) Contact Sheet (4x2 grid @ 640x360!)
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    phase_frames = [
        ("p1_f030.png",  30),  # Phase 1: Normal Pink Pig Idle + Arc Reactor ONLY
        ("p2_f095.png",  95),  # Phase 2: Reactor Activation (Cyan pulse rings from reactor!)
        ("p3_f185.png", 185),  # Phase 3: Nanotech Spread (Red/Gold nanoparticles + chest/shoulder growth!)
        ("p4_f305.png", 305),  # Phase 4: Body & Leg Armor Formation (Torso + legs locking progressively!)
        ("p5_f425.png", 425),  # Phase 5: Helmet Formation (Climbing neck -> dome, cheeks, gold brow!)
        ("p5_f472.png", 472),  # Phase 5 Complete: Cyan helmet visor lights ignite!
        ("p6_f518.png", 518),  # Phase 6: Back Blades Deployment (Sequential + base-to-tip cyan glow!)
        ("p7_f565.png", 565),  # Phase 7: Final Power Activation (Hero idle + HUD rings + arcs + burst!)
    ]
    tpaths = []
    for fn, fr in phase_frames:
        scene.frame_set(fr)
        p = os.path.join(RENDER_DIR, fn)
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        tpaths.append(p)
    strip_path = os.path.join(RENDER_DIR, "IronPigMK85_7Phase_ContactSheet.png")
    stitch_grid(tpaths, cols=4, rows=2, out_path=strip_path)
    for p in tpaths:
        if os.path.exists(p): os.remove(p)

    # Copy crisp 4-view turnaround check into renders/
    src_turn = os.path.join(OUT_DIR, "v3_turnaround_4view.png")
    if os.path.exists(src_turn):
        shutil.copy2(src_turn, os.path.join(RENDER_DIR, "IronPigMK85_Turnaround_4View.png"))

    # Restore 1920x1080 60fps & export clean Roblox-ready GLB
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.frame_set(565)
    export_roblox_glb()

    # Park live Blender cleanly on Frame 565 (or 1 -> Frame 565 shows full armored MK85 + VFX immediately, press Shift+Left / Spacebar to watch 1..600!)
    scene.frame_set(565)
    bpy.ops.wm.save_as_mainfile(filepath=MASTER_BLEND)
    print("STEP 4 QA, RENDERS, AND ROBLOX GLB EXPORT COMPLETE!")


if __name__ == "__main__":
    run_step4()
