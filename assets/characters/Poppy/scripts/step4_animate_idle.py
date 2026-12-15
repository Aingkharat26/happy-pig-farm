"""Step 4: Author a charming, seamless 90-frame (30 FPS, 3.0s) looping IDLE animation (Poppy_Idle)
for Poppy_Rig using Blender 5.3 slotted actions + NLA, verify with blender-animation/scripts/loop_check.py
(zero pops, zero hitches), export Roblox ImportedNPCMotion JSON clip, and render a 6-frame IDLE sheet.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Euler, Quaternion, Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Poppy")
EXPORT_DIR = os.path.join(OUT_DIR, "export")
RENDER_DIR = os.path.join(OUT_DIR, "renders")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\61a4d1e1-e932-4522-b39b-74c41422fcb5\scratch"
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(SCRATCH, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-animation", "scripts"),
    os.path.join(SKILLS, "blender-character-rigging", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import loop_check  # noqa: E402
import rig_check  # noqa: E402


def world_euler_to_bone_local_quat(arm_ob, bone_name, rx_deg, ry_deg, rz_deg):
    b = arm_ob.data.bones[bone_name]
    R_rest = b.matrix_local.to_3x3()
    R_delta = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    R_local = R_rest.inverted() @ R_delta @ R_rest
    q = R_local.to_quaternion()
    q.normalize()
    return q


def world_vec_to_bone_local_loc(arm_ob, bone_name, dx, dy, dz):
    b = arm_ob.data.bones[bone_name]
    R_rest = b.matrix_local.to_3x3()
    return R_rest.inverted() @ Vector((dx, dy, dz))


def key_bone_channel(cb, bone_name, frames, quats=None, locs=None):
    if quats is not None:
        fixed_q = []
        prev = None
        for q in quats:
            qq = q.copy()
            if prev is not None and qq.dot(prev) < 0.0:
                qq.negate()
            fixed_q.append(qq)
            prev = qq
        path = f'pose.bones["{bone_name}"].rotation_quaternion'
        for comp in range(4):
            fc = cb.fcurves.ensure(path, index=comp, group_name=bone_name)
            fc.keyframe_points.clear()
            fc.keyframe_points.add(len(frames))
            for idx, (f, qq) in enumerate(zip(frames, fixed_q)):
                kp = fc.keyframe_points[idx]
                kp.co = (float(f), float(qq[comp]))
                kp.interpolation = "LINEAR"
            fc.update()

    if locs is not None:
        path = f'pose.bones["{bone_name}"].location'
        for comp in range(3):
            fc = cb.fcurves.ensure(path, index=comp, group_name=bone_name)
            fc.keyframe_points.clear()
            fc.keyframe_points.add(len(frames))
            for idx, (f, v) in enumerate(zip(frames, locs)):
                kp = fc.keyframe_points[idx]
                kp.co = (float(f), float(v[comp]))
                kp.interpolation = "LINEAR"
            fc.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "Poppy_step3.blend"))
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1.0

    arm_ob = bpy.data.objects["Poppy_Rig"]

    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)

    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)

    # Create Blender 5.3 Slotted Action: Poppy_Idle (frames 1..91, 90-frame seamless 3.0s loop @ 30 FPS)
    act = bpy.data.actions.new("Poppy_Idle")
    act.use_fake_user = True
    act.use_cyclic = True

    arm_ob.animation_data_create()
    arm_ob.animation_data.action = act
    slot = act.slots.new(id_type="OBJECT", name=arm_ob.name)
    arm_ob.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    N_PERIOD = 90
    frames = list(range(1, N_PERIOD + 2))
    assert frames[-1] == 91

    def th(f):
        return 2.0 * math.pi * ((f - 1) / float(N_PERIOD))

    # 1. LowerTorso: cozy breathing bob + soft weight shift sway (strictly <= 0 Z so boots stay grounded)
    lt_locs, lt_quats = [], []
    for f in frames:
        t = th(f)
        bob = 0.0055 * (math.sin(2.0 * t) - 1.0) * 0.5
        sway_x = 0.0075 * math.sin(t)
        lt_locs.append(world_vec_to_bone_local_loc(arm_ob, "LowerTorso", sway_x, 0.0, bob))
        lt_quats.append(world_euler_to_bone_local_quat(
            arm_ob, "LowerTorso",
            rx_deg=1.1 * math.sin(2.0 * t),
            ry_deg=-2.1 * math.sin(t),
            rz_deg=2.4 * math.sin(t),
        ))
    key_bone_channel(cb, "LowerTorso", frames, quats=lt_quats, locs=lt_locs)

    # 2. Legs: counter-flexing softly to keep boots planted during bob & sway
    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        ul_q, ll_q, ft_q = [], [], []
        for f in frames:
            t = th(f)
            dip = 0.5 * (1.0 - math.sin(2.0 * t))
            sway = math.sin(t)
            ul_q.append(world_euler_to_bone_local_quat(arm_ob, f"{side}UpperLeg", -3.8 * dip, +1.8 * sway, -1.2 * sway))
            ll_q.append(world_euler_to_bone_local_quat(arm_ob, f"{side}LowerLeg", +7.4 * dip, 0.0, 0.0))
            ft_q.append(world_euler_to_bone_local_quat(arm_ob, f"{side}Foot", -3.6 * dip, -0.8 * sway, 0.0))
        key_bone_channel(cb, f"{side}UpperLeg", frames, quats=ul_q)
        key_bone_channel(cb, f"{side}LowerLeg", frames, quats=ll_q)
        key_bone_channel(cb, f"{side}Foot", frames, quats=ft_q)

    # 3. UpperTorso: warm breathing expansion + gentle S-curve counter-sway
    ut_q = []
    for f in frames:
        t = th(f)
        ut_q.append(world_euler_to_bone_local_quat(
            arm_ob, "UpperTorso",
            rx_deg=-2.6 * math.sin(2.0 * t - 0.35),
            ry_deg=+1.9 * math.sin(t - 0.25),
            rz_deg=+3.0 * math.sin(t - 0.20),
        ))
    key_bone_channel(cb, "UpperTorso", frames, quats=ut_q)

    # 4. Head: charming curious tilt + welcoming glance left & right + gentle breathing nod
    hd_q = []
    for f in frames:
        t = th(f)
        hd_q.append(world_euler_to_bone_local_quat(
            arm_ob, "Head",
            rx_deg=-2.4 * math.sin(2.0 * t - 0.65) - 1.5,
            ry_deg=+5.0 * math.sin(t - 0.45),
            rz_deg=+6.2 * math.sin(t - 0.35),
        ))
    key_bone_channel(cb, "Head", frames, quats=hd_q)

    # 5. Arms & Hands: relaxed natural shopkeeper idle stance (clears left-hip satchel!) + soft breathing float
    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        ua_q, la_q, ha_q = [], [], []
        base_drop = 17.5 if sx > 0 else 21.0
        for f in frames:
            t = th(f)
            breath = math.sin(2.0 * t - 0.55)
            sway = math.sin(t - 0.40)
            ua_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}UpperArm",
                rx_deg=-3.5 + 2.8 * sway * sx,
                ry_deg=sx * (base_drop - 3.8 * breath),
                rz_deg=-sx * (6.2 + 2.6 * breath),
            ))
            la_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}LowerArm",
                rx_deg=-4.2 - 2.2 * math.sin(2.0 * t - 0.90),
                ry_deg=sx * (4.0 - 2.8 * math.sin(2.0 * t - 0.90)),
                rz_deg=-sx * (12.8 + 3.4 * math.sin(t - 0.70)),
            ))
            ha_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}Hand",
                rx_deg=-3.2 * math.sin(2.0 * t - 1.20),
                ry_deg=sx * (-5.0 + 4.2 * math.sin(2.0 * t - 1.20)),
                rz_deg=-sx * (4.2 * math.sin(t - 1.00)),
            ))
        key_bone_channel(cb, f"{side}UpperArm", frames, quats=ua_q)
        key_bone_channel(cb, f"{side}LowerArm", frames, quats=la_q)
        key_bone_channel(cb, f"{side}Hand", frames, quats=ha_q)

    # 6. Overlapping secondary bounce on Pigtails & Floppy Pig Ears
    for suf, sx in (("L", +1.0), ("R", -1.0)):
        pt_q, pe_q = [], []
        for f in frames:
            t = th(f)
            pt_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"Pigtail.{suf}",
                rx_deg=3.8 * math.sin(2.0 * t - 1.05),
                ry_deg=sx * (-4.8 * math.sin(2.0 * t - 1.05)) + 5.8 * math.sin(t - 0.95),
                rz_deg=3.2 * math.sin(t - 0.85),
            ))
            pe_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"PigEar.{suf}",
                rx_deg=3.0 * math.sin(2.0 * t - 0.95),
                ry_deg=sx * (-7.2 * math.sin(2.0 * t - 0.95)) + 4.2 * math.sin(t - 0.80),
                rz_deg=sx * (2.6 * math.sin(t - 0.85)),
            ))
        key_bone_channel(cb, f"Pigtail.{suf}", frames, quats=pt_q)
        key_bone_channel(cb, f"PigEar.{suf}", frames, quats=pe_q)

    # Push Poppy_Idle onto a muted NLA track for FBX/glTF export compatibility
    ad = arm_ob.animation_data
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    tr = ad.nla_tracks.new()
    tr.name = "CLIP_Idle"
    strip = tr.strips.new(name="Poppy_Idle", start=1, action=act)
    strip.action_frame_start = 1
    strip.action_frame_end = 91
    strip.frame_end = 91
    if hasattr(strip, "action_slot"):
        strip.action_slot = slot
    tr.mute = True

    ad.action = act
    ad.action_slot = slot
    scene.frame_start = 1
    scene.frame_end = 90
    scene.frame_set(1)

    lc_rep = loop_check.run(object="Poppy_Rig", action="Poppy_Idle", frames=[1, 91], tol_deg=0.5, tol_m=0.001)
    print("@@LOOP_CHECK@@", json.dumps(lc_rep))
    assert lc_rep["loops"] and not lc_rep["pops"] and not lc_rep["hitches"], f"Loop check failed: {lc_rep}"

    rc_rep = rig_check.run(armature="Poppy_Rig", meshes=["Poppy"], profile="roblox", limit=4)
    print("@@RIG_CHECK_ANIM@@", json.dumps(rc_rep))
    assert rc_rep["pass"], f"Rig check failed: {rc_rep['errors']}"

    out_blend = os.path.join(OUT_DIR, "Poppy_step4.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("@@SAVED@@", out_blend)

    # Render 6-frame IDLE preview sheet (frames 1, 16, 31, 46, 61, 76)
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.05
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("IdleWorld")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.96, 0.93, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.82

    for lname, loc, energy, color, sz in [
        ("KeyLight", (1.4, -2.2, 2.0), 145.0, (1.0, 0.97, 0.92), 1.4),
        ("FillLight", (-1.8, -1.5, 1.1), 85.0, (0.96, 0.96, 1.0), 1.6),
        ("RimLight", (0.2, 2.2, 1.9), 100.0, (1.0, 0.95, 0.90), 1.2),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = sz
        lo_l = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo_l)
        lo_l.location = loc
        lo_l.rotation_euler = (Vector((0.0, 0.0, 0.58)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("IdleCam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("IdleCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((0.42, -2.15, 0.64))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.57)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    sample_frames = [1, 16, 31, 46, 61, 76]
    tiles = []
    for f in sample_frames:
        scene.frame_set(f)
        p = os.path.join(SCRATCH, f"poppy_idle_f{f:02d}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    top_row = np.concatenate(tiles[:3], axis=1)
    bot_row = np.concatenate(tiles[3:], axis=1)
    sheet = np.concatenate([bot_row, top_row], axis=0)
    sh_im = bpy.data.images.new("Poppy_Idle_Sheet", width=sheet.shape[1], height=sheet.shape[0], alpha=False)
    sh_im.pixels.foreach_set(sheet.ravel())
    sheet_path = os.path.join(RENDER_DIR, "Poppy_Idle_Sheet.png")
    sh_im.filepath_raw = sheet_path
    sh_im.file_format = "PNG"
    sh_im.save()
    bpy.data.images.remove(sh_im)
    print("@@IDLE_SHEET@@", sheet_path)


if __name__ == "__main__":
    main()
