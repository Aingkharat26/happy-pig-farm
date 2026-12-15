"""Step 3: Build clean Roblox R15 + secondary Pigtail/PigEar armature (Poppy_Rig),
bind Poppy mesh via blender-character-rigging/scripts/bind_mesh.py, apply chibi-safe
head/skirt/arm/satchel weight refinement, validate via rig_check.py --profile roblox,
and render deformation stress-test frames via stress_poses.py.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Poppy")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\61a4d1e1-e932-4522-b39b-74c41422fcb5\scratch"
os.makedirs(SCRATCH, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-character-rigging", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import bind_mesh  # noqa: E402
import rig_check  # noqa: E402
import stress_poses  # noqa: E402


def build_poppy_armature():
    arm_data = bpy.data.armatures.new("Poppy_Rig")
    arm_data.display_type = "OCTAHEDRAL"
    arm_ob = bpy.data.objects.new("Poppy_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_ob)
    arm_ob.location = (0.0, 0.0, 0.0)
    arm_ob.rotation_euler = (0.0, 0.0, 0.0)
    arm_ob.scale = (1.0, 1.0, 1.0)
    arm_ob.show_in_front = True

    bpy.ops.object.select_all(action="DESELECT")
    arm_ob.select_set(True)
    bpy.context.view_layer.objects.active = arm_ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False, deform=True):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        # Align local Z toward -Y (character forward) so L/R pairs have mirrored roll
        b.align_roll(Vector((0.0, -1.0, 0.0)))
        return b

    # 1. Root & HumanoidRootNode (non-deforming, Root strictly at world origin)
    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.12), parent=None, connect=False, deform=False)
    add_bone("HumanoidRootNode", (0.0, -0.020, 0.440), (0.0, -0.020, 0.500), parent="Root", connect=False, deform=False)

    # 2. Spine & Head chain (exact Roblox R15 names)
    add_bone("LowerTorso", (0.0, -0.020, 0.440), (0.0, -0.020, 0.515), parent="HumanoidRootNode", connect=False, deform=True)
    add_bone("UpperTorso", (0.0, -0.020, 0.515), (0.0, -0.020, 0.695), parent="LowerTorso", connect=True, deform=True)
    add_bone("Head", (0.0, -0.015, 0.695), (0.0, -0.015, 1.120), parent="UpperTorso", connect=True, deform=True)

    # 3. Symmetric secondary bounce bones (children of Head)
    add_bone("Pigtail.L", (+0.176, +0.090, 0.785), (+0.205, +0.102, 0.678), parent="Head", connect=False, deform=True)
    add_bone("Pigtail.R", (-0.176, +0.090, 0.785), (-0.205, +0.102, 0.678), parent="Head", connect=False, deform=True)
    add_bone("PigEar.L", (+0.118, -0.015, 1.128), (+0.205, -0.045, 1.072), parent="Head", connect=False, deform=True)
    add_bone("PigEar.R", (-0.118, -0.015, 1.128), (-0.205, -0.045, 1.072), parent="Head", connect=False, deform=True)

    # 4. Left & Right Arms (exact R15 names & mirrored pivots)
    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        sh = (sx * 0.116, -0.022, 0.638)
        el = (sx * 0.208, -0.012, 0.525)  # slight +Y elbow bend for natural hinge
        wr = (sx * 0.285, -0.020, 0.435)
        hd = (sx * 0.336, -0.025, 0.376)
        add_bone(f"{side}UpperArm", sh, el, parent="UpperTorso", connect=False, deform=True)
        add_bone(f"{side}LowerArm", el, wr, parent=f"{side}UpperArm", connect=True, deform=True)
        add_bone(f"{side}Hand", wr, hd, parent=f"{side}LowerArm", connect=True, deform=True)

    # 5. Left & Right Legs (exact R15 names & mirrored pivots)
    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        hp = (sx * 0.056, -0.022, 0.415)
        kn = (sx * 0.058, -0.030, 0.238)  # slight -Y knee bend for natural hinge
        an = (sx * 0.058, -0.022, 0.088)
        ft = (sx * 0.058, -0.118, 0.032)
        add_bone(f"{side}UpperLeg", hp, kn, parent="LowerTorso", connect=False, deform=True)
        add_bone(f"{side}LowerLeg", kn, an, parent=f"{side}UpperLeg", connect=True, deform=True)
        add_bone(f"{side}Foot", an, ft, parent=f"{side}LowerLeg", connect=True, deform=True)

    # Organize into Blender 5.x Bone Collections
    c_main = arm_data.collections.new("R15_Body")
    c_sec = arm_data.collections.new("Secondary_Bounce")
    c_root = arm_data.collections.new("Root")
    for b in eb:
        if b.name in ("Root", "HumanoidRootNode"):
            c_root.assign(b)
        elif b.name.startswith(("Pigtail.", "PigEar.")):
            c_sec.assign(b)
        else:
            c_main.assign(b)

    bpy.ops.object.mode_set(mode="OBJECT")

    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"

    return arm_ob


def refine_chibi_weights(ob, arm_ob):
    """Ensure crisp chibi deformations:
    - Rigid Head above chin/neck so eyes/face/beanie never stretch
    - Smooth isolated Pigtail.L/R & PigEar.L/R bounce zones
    - Isolated Arms vs Skirt/Satchel so idle arm poses never pull skirt or bag
    - Cohesive LowerTorso-driven skirt hem
    """
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    vgs = {g.name: g for g in ob.vertex_groups}
    for b in arm_ob.data.bones:
        if b.use_deform and b.name not in vgs:
            vgs[b.name] = ob.vertex_groups.new(name=b.name)

    def set_weights(v_idx, weights_dict):
        for g in ob.vertex_groups:
            g.remove([v_idx])
        total = sum(w for w in weights_dict.values() if w > 1e-4)
        if total <= 1e-6:
            return
        for name, w in weights_dict.items():
            if w > 1e-4 and name in vgs:
                vgs[name].add([v_idx], w / total, "REPLACE")

    arm_bones_l = {"LeftUpperArm", "LeftLowerArm", "LeftHand"}
    arm_bones_r = {"RightUpperArm", "RightLowerArm", "RightHand"}
    all_arm_bones = arm_bones_l | arm_bones_r
    leg_bones = {"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"}
    gi_to_name = {g.index: g.name for g in ob.vertex_groups}

    def dist_to_arm(px, py, pz, sx):
        a = Vector((sx * 0.135, -0.020, 0.615))
        b = Vector((sx * 0.336, -0.025, 0.376))
        ab = b - a
        p = Vector((px, py, pz))
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        return (p - (a + ab * t)).length

    for v in me.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        r_body = math.hypot(x, y + 0.025)
        cur = {gi_to_name[g.group]: g.weight for g in v.groups if g.group in gi_to_name and g.weight > 1e-4}

        # 1. Head zone (z >= 0.728)
        if z >= 0.728:
            if y > 0.045 and abs(x) > 0.142 and z < 0.805:
                suf = "L" if x > 0 else "R"
                t = max(0.0, min(1.0, (0.798 - z) / 0.075))
                set_weights(v.index, {f"Pigtail.{suf}": t, "Head": 1.0 - t})
            elif z > 1.045 and abs(x) > 0.135:
                suf = "L" if x > 0 else "R"
                t = max(0.0, min(1.0, (abs(x) - 0.135) / 0.065))
                set_weights(v.index, {f"PigEar.{suf}": t * 0.85, "Head": 1.0 - t * 0.85})
            else:
                set_weights(v.index, {"Head": 1.0})
            continue

        # 2. Pigtail tips below z=0.728 (behind shoulders at y > 0.040)
        if z >= 0.642 and y > 0.040 and abs(x) > 0.128:
            suf = "L" if x > 0 else "R"
            set_weights(v.index, {f"Pigtail.{suf}": 0.92, "Head": 0.08})
            continue

        # 3. Neck smooth blend
        if 0.692 <= z < 0.728 and r_body < 0.065:
            t = (z - 0.692) / (0.728 - 0.692)
            set_weights(v.index, {"Head": t, "UpperTorso": 1.0 - t})
            continue

        d_larm = dist_to_arm(x, y, z, +1.0)
        d_rarm = dist_to_arm(x, y, z, -1.0)
        on_arm = (abs(x) > 0.155 and min(d_larm, d_rarm) < 0.048)

        # 4. Skirt & Satchel isolation
        skirt_max_r = 0.120 + max(0.0, 0.525 - z) * 0.42
        is_bag = (not on_arm and x > 0.085 and x < 0.205 and y > -0.155 and y < 0.032 and 0.380 <= z <= 0.502)
        is_inner_leg = (z < 0.285 and abs(x) < 0.105 and -0.095 < y < 0.045)
        if not on_arm and 0.255 <= z <= 0.525 and (r_body <= skirt_max_r + 0.016 or is_bag) and not is_inner_leg:
            cleaned = {k: w for k, w in cur.items() if k not in all_arm_bones}
            if is_bag:
                t_up = max(0.0, min(1.0, (z - 0.43) / 0.12))
                set_weights(v.index, {"LowerTorso": 1.0 - t_up * 0.35, "UpperTorso": t_up * 0.35})
            else:
                if z >= 0.470:
                    t_up = (z - 0.470) / 0.055 * 0.45
                    set_weights(v.index, {"LowerTorso": 1.0 - t_up, "UpperTorso": t_up})
                else:
                    leg_sum = sum(w for k, w in cleaned.items() if k in leg_bones)
                    if leg_sum > 0.22:
                        scale_leg = 0.22 / leg_sum
                        new_w = {k: (w * scale_leg if k in leg_bones else w) for k, w in cleaned.items()}
                        new_w["LowerTorso"] = new_w.get("LowerTorso", 0.0) + (1.0 - sum(new_w.values()))
                        set_weights(v.index, new_w)
                    elif not cleaned:
                        set_weights(v.index, {"LowerTorso": 1.0})
                    else:
                        set_weights(v.index, cleaned)
            continue

        # 5. Arms & Hands isolation
        if on_arm or (0.340 <= z <= 0.665 and abs(x) > 0.155 and not is_bag):
            side = "Left" if x > 0 else "Right"
            allowed = {f"{side}UpperArm", f"{side}LowerArm", f"{side}Hand", "UpperTorso"}
            cleaned = {k: w for k, w in cur.items() if k in allowed}
            if abs(x) > 0.205:
                cleaned.pop("UpperTorso", None)
            if cleaned:
                set_weights(v.index, cleaned)
            else:
                if abs(x) < 0.208:
                    set_weights(v.index, {f"{side}UpperArm": 1.0})
                elif abs(x) < 0.285:
                    set_weights(v.index, {f"{side}LowerArm": 1.0})
                else:
                    set_weights(v.index, {f"{side}Hand": 1.0})

    # Final Roblox cleanup via Data API (strictly <= 4 influences, drop < 0.01, exact sum == 1.0, 0 unweighted!)
    bind_mesh.cleanup(ob, limit=4, clean=0.01)
    deform_names = {b.name for b in arm_ob.data.bones if b.use_deform}
    gi_to_name = {g.index: g.name for g in ob.vertex_groups}
    for v in me.vertices:
        pairs = [(gi_to_name[g.group], g.weight) for g in v.groups
                 if g.group in gi_to_name and gi_to_name[g.group] in deform_names and g.weight >= 0.01]
        if not pairs:
            # Fallback to nearest deform bone head/tail midpoint
            best_b = min(
                (b for b in arm_ob.data.bones if b.use_deform),
                key=lambda b: (v.co - 0.5 * (b.head_local + b.tail_local)).length,
            )
            pairs = [(best_b.name, 1.0)]
        else:
            pairs.sort(key=lambda kv: kv[1], reverse=True)
            pairs = pairs[:4]
        total = sum(w for _, w in pairs)
        # Clear all groups for this vert and write exact top-<=4 normalized weights
        for g in ob.vertex_groups:
            g.remove([v.index])
        for bname, w in pairs:
            vgs[bname].add([v.index], w / total, "REPLACE")


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "Poppy_step2.blend"))
    lo = bpy.data.objects["Poppy"]

    # Remove Poppy_High & unused high-poly material/images so final rigged .blend stays compact
    if "Poppy_High" in bpy.data.objects:
        hi = bpy.data.objects["Poppy_High"]
        hi_me = hi.data
        bpy.data.objects.remove(hi, do_unlink=True)
        if hi_me.users == 0:
            bpy.data.meshes.remove(hi_me)

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)

    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)

    # 1. Build Poppy_Rig
    arm_ob = build_poppy_armature()

    # 2. Skin via blender-character-rigging/scripts/bind_mesh.py
    bind_rep = bind_mesh.run(armature="Poppy_Rig", meshes=["Poppy"], method="auto", limit=4, clean=0.01)
    print("@@BIND@@", json.dumps(bind_rep))

    # 3. Refine chibi weights
    refine_chibi_weights(lo, arm_ob)

    # 4. Validate via rig_check.py --profile roblox
    rc_rep = rig_check.run(armature="Poppy_Rig", meshes=["Poppy"], profile="roblox", limit=4)
    print("@@RIG_CHECK@@", json.dumps(rc_rep))
    assert rc_rep["pass"], f"Rig check failed: {rc_rep['errors']}"

    out_blend = os.path.join(OUT_DIR, "Poppy_step3.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("@@SAVED@@", out_blend)

    # 5. Deformation stress test via stress_poses.py
    sp_rep = stress_poses.run(armature="Poppy_Rig")
    print("@@STRESS_POSES@@", json.dumps(sp_rep))

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StressWorld")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.94, 0.91, 0.86, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    ld = bpy.data.lights.new("StressKey", type="AREA")
    ld.energy = 150.0
    ld.size = 1.5
    lo_l = bpy.data.objects.new("StressKey", ld)
    scene.collection.objects.link(lo_l)
    lo_l.location = (1.3, -2.0, 1.9)
    lo_l.rotation_euler = (Vector((0, 0, 0.58)) - lo_l.location).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("StressCam")
    cam_d.lens = 50
    cam = bpy.data.objects.new("StressCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((0.65, -2.1, 0.68))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    import numpy as np
    tiles = []
    for f in (1, 10, 20, 50):
        scene.frame_set(f)
        p = os.path.join(SCRATCH, f"poppy_stress_f{f:02d}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    sheet = np.concatenate([np.concatenate(tiles[2:], axis=1), np.concatenate(tiles[:2], axis=1)], axis=0)
    sh_im = bpy.data.images.new("Poppy_Stress_Sheet", width=sheet.shape[1], height=sheet.shape[0], alpha=False)
    sh_im.pixels.foreach_set(sheet.ravel())
    sp_path = os.path.join(SCRATCH, "poppy_stress_sheet.png")
    sh_im.filepath_raw = sp_path
    sh_im.file_format = "PNG"
    sh_im.save()
    bpy.data.images.remove(sh_im)
    print("@@STRESS_SHEET@@", sp_path)


if __name__ == "__main__":
    main()
