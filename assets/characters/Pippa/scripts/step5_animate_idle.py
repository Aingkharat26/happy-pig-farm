"""Step 5: Author a charming, seamless 90-frame (30 FPS, 3.0s) looping IDLE animation (Pippa_Idle)
for Pippa_Rig using Blender 5.3 slotted actions + NLA, verify with blender-animation/scripts/loop_check.py
(zero pops, zero hitches), and render a 6-frame IDLE preview sheet.
"""
import json
import math
import os
import sys

import bpy
from bpy_extras import anim_utils
from mathutils import Euler, Matrix, Quaternion, Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Pippa")
RENDER_DIR = os.path.join(OUT_DIR, "renders")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\e15cb809-3639-4f30-8ad0-9cad1e13a3d4\scratch"
os.makedirs(RENDER_DIR, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-animation", "scripts"),
    os.path.join(SKILLS, "blender-character-rigging", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import loop_check  # noqa: E402
import rig_check  # noqa: E402
import qa_check  # noqa: E402


def world_euler_to_bone_local_quat(arm_ob, bone_name, rx_deg, ry_deg, rz_deg):
    """Convert a desired world/armature-space XYZ Euler delta (degrees) around a bone's head
    into that bone's local pose rotation_quaternion (independent of bone rest orientation/roll)."""
    b = arm_ob.data.bones[bone_name]
    R_rest = b.matrix_local.to_3x3()
    R_delta = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    R_local = R_rest.inverted() @ R_delta @ R_rest
    q = R_local.to_quaternion()
    q.normalize()
    return q


def world_vec_to_bone_local_loc(arm_ob, bone_name, dx, dy, dz):
    """Convert a desired world/armature-space translation delta into bone-local pose location."""
    b = arm_ob.data.bones[bone_name]
    R_rest = b.matrix_local.to_3x3()
    return R_rest.inverted() @ Vector((dx, dy, dz))


def key_bone_channel(cb, bone_name, frames, quats=None, locs=None):
    """Write smooth quaternion & optional location keyframes directly into Blender 5.3 channelbag."""
    if quats is not None:
        # Ensure quaternion hemisphere continuity across all frames (no 360-deg sign flip!)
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
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "Pippa_step4.blend"))
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1.0

    arm_ob = bpy.data.objects["Pippa_Rig"]
    lo = bpy.data.objects["Pippa"]

    # Clean any old actions
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)

    # Reset pose
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)

    # Create Blender 5.3 Slotted Action: Pippa_Idle (frames 1..91, 90-frame seamless 3.0s loop @ 30 FPS)
    act = bpy.data.actions.new("Pippa_Idle")
    act.use_fake_user = True
    act.use_cyclic = True

    arm_ob.animation_data_create()
    arm_ob.animation_data.action = act
    slot = act.slots.new(id_type="OBJECT", name=arm_ob.name)
    arm_ob.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    N_PERIOD = 90
    # Dense exact trigonometric keyframes on every frame 1..91 -> C-infinity periodic, 0.000 deg seam pop & 0 hitches!
    frames = list(range(1, N_PERIOD + 2))
    assert frames[-1] == 91

    def th(f):
        return 2.0 * math.pi * ((f - 1) / float(N_PERIOD))

    # --- 1. LowerTorso (gentle breathing bob + soft cozy weight shift sway) ---
    # Note: Facing -Y, +X = Left, +Z = Up.
    # Pitch (+X rot): tilts top backward (+Y); Roll (+Y rot): tilts top right (-X); Yaw (+Z rot): turns toward left (+X).
    lt_locs = []
    lt_quats = []
    for f in frames:
        t = th(f)
        bob = 0.0055 * (math.sin(2.0 * t) - 1.0) * 0.5  # gentle downward settle [-0.0055..0.0] so boots never float!
        sway_x = 0.007 * math.sin(t)
        lt_locs.append(world_vec_to_bone_local_loc(arm_ob, "LowerTorso", sway_x, 0.0, bob))
        lt_quats.append(world_euler_to_bone_local_quat(
            arm_ob, "LowerTorso",
            rx_deg=1.1 * math.sin(2.0 * t),
            ry_deg=-2.0 * math.sin(t),
            rz_deg=2.2 * math.sin(t),
        ))
    key_bone_channel(cb, "LowerTorso", frames, quats=lt_quats, locs=lt_locs)

    # --- 2. Legs (subtle counter-flex synced to LowerTorso bob & sway so boots stay firmly planted!) ---
    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        ul_q, ll_q, ft_q = [], [], []
        for f in frames:
            t = th(f)
            # Downward bob factor in [0..1]
            dip = 0.5 * (1.0 - math.sin(2.0 * t))
            sway = math.sin(t)
            # Counter-roll hip slightly against LowerTorso sway, gentle soft knee bend on dip
            hip_bend = -3.8 * dip
            knee_bend = +7.4 * dip
            ankle_bend = -3.6 * dip
            hip_roll = +1.8 * sway
            ul_q.append(world_euler_to_bone_local_quat(arm_ob, f"{side}UpperLeg", hip_bend, hip_roll, -1.2 * sway))
            ll_q.append(world_euler_to_bone_local_quat(arm_ob, f"{side}LowerLeg", knee_bend, 0.0, 0.0))
            ft_q.append(world_euler_to_bone_local_quat(arm_ob, f"{side}Foot", ankle_bend, -0.8 * sway, 0.0))
        key_bone_channel(cb, f"{side}UpperLeg", frames, quats=ul_q)
        key_bone_channel(cb, f"{side}LowerLeg", frames, quats=ll_q)
        key_bone_channel(cb, f"{side}Foot", frames, quats=ft_q)

    # --- 3. UpperTorso (soft breathing chest expansion + friendly counter-sway) ---
    ut_q = []
    for f in frames:
        t = th(f)
        ut_q.append(world_euler_to_bone_local_quat(
            arm_ob, "UpperTorso",
            rx_deg=-2.4 * math.sin(2.0 * t - 0.35),   # chest lifts gently on inhale
            ry_deg=+1.8 * math.sin(t - 0.25),         # soft S-curve counter-tilt
            rz_deg=+2.8 * math.sin(t - 0.20),
        ))
    key_bone_channel(cb, "UpperTorso", frames, quats=ut_q)

    # --- 4. Head (adorable curious tilt + gentle look-around + breathing nod) ---
    hd_q = []
    for f in frames:
        t = th(f)
        hd_q.append(world_euler_to_bone_local_quat(
            arm_ob, "Head",
            rx_deg=-2.2 * math.sin(2.0 * t - 0.65) - 1.5,   # slight cheerful chin-up + soft breathing nod
            ry_deg=+4.6 * math.sin(t - 0.45),                # sweet chibi head tilt side-to-side!
            rz_deg=+5.8 * math.sin(t - 0.35),                # friendly glance left & right
        ))
    key_bone_channel(cb, "Head", frames, quats=hd_q)

    # --- 5. Arms & Hands (sweet relaxed natural idle stance + breathing rise/fall + gentle follow-through!) ---
    # Note: In world axes (facing -Y, Left = +X):
    # To lower Left (+X) arm closer to body: rotate about +Y by +deg (takes (+X, 0, -Z) downward toward -Z!).
    # Wait: verify right-hand rule around +Y: thumb along +Y -> +Z rotates to +X, +X rotates to -Z!
    # YES!! +Y rotation moves +X toward -Z (lowering Left arm!).
    # And -Y rotation moves -X toward -Z (lowering Right arm!).
    # For elbow forward bend (bringing hand slightly toward -Y): rotate Left forearm about +Z by -deg (moves +X -> -Y!).
    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        ua_q, la_q, ha_q = [], [], []
        # Give Left arm slightly more clearance around the crossbody satchel bag (+18 deg vs +22 deg on Right)
        base_drop = 17.5 if sx > 0 else 21.0
        for f in frames:
            t = th(f)
            # Gentle breathing float on arms (arms float slightly outward on inhale, settle on exhale)
            breath = math.sin(2.0 * t - 0.55)
            sway = math.sin(t - 0.40)
            ua_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}UpperArm",
                rx_deg=-3.5 + 2.8 * sway * sx,               # subtle natural forward-back sway
                ry_deg=sx * (base_drop - 3.6 * breath),      # relaxed downward angle + breathing lift
                rz_deg=-sx * (6.0 + 2.5 * breath),           # slight cozy forward angle
            ))
            la_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}LowerArm",
                rx_deg=-4.0 - 2.2 * math.sin(2.0 * t - 0.90),
                ry_deg=sx * (4.0 - 2.8 * math.sin(2.0 * t - 0.90)),
                rz_deg=-sx * (12.5 + 3.2 * math.sin(t - 0.70)),  # soft elbow curve forward
            ))
            ha_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}Hand",
                rx_deg=-3.0 * math.sin(2.0 * t - 1.20),
                ry_deg=sx * (-5.0 + 4.0 * math.sin(2.0 * t - 1.20)),
                rz_deg=-sx * (4.0 * math.sin(t - 1.00)),
            ))
        key_bone_channel(cb, f"{side}UpperArm", frames, quats=ua_q)
        key_bone_channel(cb, f"{side}LowerArm", frames, quats=la_q)
        key_bone_channel(cb, f"{side}Hand", frames, quats=ha_q)

    # --- 6. Bouncy Overlapping Secondary Motion: Pigtails & Floppy Pig Ears! ---
    for suf, sx in (("L", +1.0), ("R", -1.0)):
        pt_q, pe_q = [], []
        for f in frames:
            t = th(f)
            # Pigtails lag behind head tilt & breathing bob by ~0.8 rad (soft bouncy follow-through!)
            pt_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"Pigtail.{suf}",
                rx_deg=3.5 * math.sin(2.0 * t - 1.05),
                ry_deg=sx * (-4.5 * math.sin(2.0 * t - 1.05)) + 5.5 * math.sin(t - 0.95),
                rz_deg=3.0 * math.sin(t - 0.85),
            ))
            # Floppy pig ears wiggle happily on each breath & head tilt!
            pe_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"PigEar.{suf}",
                rx_deg=2.8 * math.sin(2.0 * t - 0.95),
                ry_deg=sx * (-6.8 * math.sin(2.0 * t - 0.95)) + 4.0 * math.sin(t - 0.80),
                rz_deg=sx * (2.5 * math.sin(t - 0.85)),
            ))
        key_bone_channel(cb, f"Pigtail.{suf}", frames, quats=pt_q)
        key_bone_channel(cb, f"PigEar.{suf}", frames, quats=pe_q)

    # Ensure Root & HumanoidRootNode remain strictly clean at origin (no animation)
    # Push Pippa_Idle onto a clean NLA track for FBX/glTF multi-clip export compatibility
    ad = arm_ob.animation_data
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    tr = ad.nla_tracks.new()
    tr.name = "CLIP_Idle"
    strip = tr.strips.new(name="Pippa_Idle", start=1, action=act)
    strip.action_frame_start = 1
    strip.action_frame_end = 91
    strip.frame_end = 91
    if hasattr(strip, "action_slot"):
        strip.action_slot = slot
    tr.mute = True

    # Set active action & playback loop range (1..90 so Blender playback loops seamlessly without duplicate frame pause!)
    ad.action = act
    ad.action_slot = slot
    scene.frame_start = 1
    scene.frame_end = 90
    scene.frame_set(1)

    # Verify loop continuity across [1, 91] via blender-animation/scripts/loop_check.py!
    lc_rep = loop_check.run(object="Pippa_Rig", action="Pippa_Idle", frames=[1, 91], tol_deg=0.5, tol_m=0.001)
    print("@@LOOP_CHECK@@", json.dumps(lc_rep))

    # Also verify rig_check & qa_check at posed frame 1
    rc_rep = rig_check.run(armature="Pippa_Rig", meshes=["Pippa"], profile="roblox", limit=4)
    print("@@RIG_CHECK_ANIM@@", json.dumps(rc_rep))

    # Save Step 5 blend (with clean lighting & camera setup in Step 6!)
    out_blend = os.path.join(OUT_DIR, "Pippa_step5.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("@@SAVED@@", out_blend)

    # Render 6-frame IDLE preview strip (frames 1, 16, 31, 46, 61, 76) to visually verify pose & clearance!
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.08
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

    import numpy as np
    sample_frames = [1, 16, 31, 46, 61, 76]
    tiles = []
    for f in sample_frames:
        scene.frame_set(f)
        p = os.path.join(SCRATCH, f"idle_f{f:02d}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    # Compose 3x2 contact sheet (top row: f1, f16, f31; bottom row: f46, f61, f76; note Blender images are bottom-to-top!)
    top_row = np.concatenate(tiles[:3], axis=1)
    bot_row = np.concatenate(tiles[3:], axis=1)
    sheet = np.concatenate([bot_row, top_row], axis=0)
    sh_h, sh_w = sheet.shape[:2]
    sh_im = bpy.data.images.new("Pippa_Idle_Sheet", width=sh_w, height=sh_h, alpha=False)
    sh_im.pixels.foreach_set(sheet.ravel())
    sheet_path = os.path.join(RENDER_DIR, "Pippa_Idle_Sheet.png")
    sh_im.filepath_raw = sheet_path
    sh_im.file_format = "PNG"
    sh_im.save()
    bpy.data.images.remove(sh_im)
    print("@@IDLE_SHEET@@", sheet_path)


if __name__ == "__main__":
    main()
