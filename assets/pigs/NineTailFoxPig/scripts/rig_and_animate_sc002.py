"""Build 35-bone Flowing 10-Tail Rig (10 individual 2-segment Base -> Tip chains: Tail_01..Tail_10
for silky independent phase-lagged motion, NO bone on back halo!) + 9 Secret-Tier Animations
for SC002 Nine-Tail Fox Pig (`หมูจิ้งจอกเก้าหาง`) in Blender 5.3, and export GLB + RobloxClips JSON.
"""
import json
import math
import os
import bpy
from mathutils import Euler, Vector

WORK_DIR = r"D:\ModelPigHappyPigFarm\NineTailFoxPig_Secret"
EXP_DIR = os.path.join(WORK_DIR, "exports")
RIG_NAME = "NineTailFoxPig_Rig"
MESH_NAME = "NineTailFoxPig_Mesh"

# Exact measured 3D tip coordinates of ALL 10 distinct fox tails from NineTailFoxPig_Mesh (left -X -> right +X):
# 4 left tails + 1 tall center tail + 5 right tails = 10 individual tails!
TAIL_HUB = Vector((0.0, 0.140, 0.410))
TAIL_TIPS = [
    # (id_str, side_sign, tip_vec, phase_offset)
    ("Tail_01", -1.0, Vector((-0.534, 0.090, 0.302)), 0.00),  # Lowest outer-left
    ("Tail_02", -1.0, Vector((-0.534, 0.104, 0.465)), 0.45),  # Lower-mid left
    ("Tail_03", -1.0, Vector((-0.515, 0.154, 0.706)), 0.90),  # Upper-mid left
    ("Tail_04", -1.0, Vector((-0.286, 0.323, 0.871)), 1.35),  # High left
    ("Tail_05",  0.0, Vector(( 0.085, 0.312, 0.955)), 1.80),  # Tall center crown tail
    ("Tail_06",  1.0, Vector(( 0.307, 0.267, 0.880)), 2.25),  # High right
    ("Tail_07",  1.0, Vector(( 0.516, 0.152, 0.707)), 2.70),  # Upper-mid right
    ("Tail_08",  1.0, Vector(( 0.518, 0.105, 0.569)), 3.15),  # Mid right
    ("Tail_09",  1.0, Vector(( 0.535, 0.103, 0.411)), 3.60),  # Lower-mid right
    ("Tail_10",  1.0, Vector(( 0.534, 0.088, 0.303)), 4.05),  # Lowest outer-right
]


def build_rig_and_skin(mesh_obj):
    old_rig = bpy.data.objects.get(RIG_NAME)
    if old_rig:
        bpy.data.objects.remove(old_rig, do_unlink=True)
    for mod in list(mesh_obj.modifiers):
        if mod.type == "ARMATURE":
            mesh_obj.modifiers.remove(mod)
    mesh_obj.vertex_groups.clear()

    arm_data = bpy.data.armatures.new(RIG_NAME)
    rig = bpy.data.objects.new(RIG_NAME, arm_data)
    bpy.context.scene.collection.objects.link(rig)
    rig.location = (0, 0, 0)
    rig.show_in_front = True

    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones
    # 15 core bones (NO bone on golden back halo!) + 20 individual flowing tail bones (10 tails x 2 segments) = 35 bones!
    bone_defs = [
        ("Root",      None,     ( 0.000,  0.000, 0.000), ( 0.000,  0.000, 0.140), False),
        ("Body",      "Root",   ( 0.000, -0.020, 0.280), ( 0.000, -0.140, 0.340), True),
        ("Spine",     "Body",   ( 0.000,  0.020, 0.290), ( 0.000,  0.190, 0.310), True),
        ("Head",      "Body",   ( 0.000, -0.160, 0.440), ( 0.000, -0.340, 0.500), True),
        ("Ear_L",     "Head",   ( 0.115, -0.210, 0.620), ( 0.165, -0.220, 0.785), True),
        ("Ear_R",     "Head",   (-0.115, -0.210, 0.620), (-0.165, -0.220, 0.785), True),
        ("Leg_FL",    "Body",   ( 0.095, -0.160, 0.220), ( 0.095, -0.170, 0.085), True),
        ("Hoof_FL",   "Leg_FL", ( 0.095, -0.170, 0.085), ( 0.095, -0.180, 0.005), True),
        ("Leg_FR",    "Body",   (-0.095, -0.160, 0.220), (-0.095, -0.170, 0.085), True),
        ("Hoof_FR",   "Leg_FR", (-0.095, -0.170, 0.085), (-0.095, -0.180, 0.005), True),
        ("Leg_BL",    "Spine",  ( 0.095,  0.190, 0.220), ( 0.095,  0.200, 0.085), True),
        ("Hoof_BL",   "Leg_BL", ( 0.095,  0.200, 0.085), ( 0.095,  0.205, 0.005), True),
        ("Leg_BR",    "Spine",  (-0.095,  0.190, 0.220), (-0.095,  0.200, 0.085), True),
        ("Hoof_BR",   "Leg_BR", (-0.095,  0.200, 0.085), (-0.095,  0.205, 0.005), True),
        ("Tail_Root", "Spine",  ( 0.000,  0.160, 0.365), ( 0.000,  0.215, 0.435), True),
    ]

    # Add all 10 individual 2-segment chained fox tails (Base -> Tip)!
    for tid, _, tip, _ in TAIL_TIPS:
        p_base = TAIL_HUB.lerp(tip, 0.26)
        p_mid = TAIL_HUB.lerp(tip, 0.62)
        p_end = TAIL_HUB.lerp(tip, 0.98)
        bone_defs.append((f"{tid}_1", "Tail_Root", tuple(p_base), tuple(p_mid), True))
        bone_defs.append((f"{tid}_2", f"{tid}_1",  tuple(p_mid),  tuple(p_end), True))

    for name, parent, head, tail, deform in bone_defs:
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        if parent:
            b.parent = eb[parent]

    bpy.ops.object.mode_set(mode="OBJECT")

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except Exception as ex:
        print("ARMATURE_AUTO fallback:", ex)
        mesh_obj.parent = rig
        mod = mesh_obj.modifiers.new("Armature", type="ARMATURE")
        mod.object = rig

    deform_bones = [(b.name, b.head_local.copy(), b.tail_local.copy()) for b in rig.data.bones if b.use_deform]
    vgroups = {bname: (mesh_obj.vertex_groups.get(bname) or mesh_obj.vertex_groups.new(name=bname)) for bname, _, _ in deform_bones}

    def pt_seg_dist(p, a, b):
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-8:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    unweighted = 0
    for v in mesh_obj.data.vertices:
        total = sum(g.weight for g in v.groups)
        if total < 1e-4:
            unweighted += 1
            p = v.co
            scored = [(pt_seg_dist(p, ha, tb), bn) for bn, ha, tb in deform_bones]
            scored.sort(key=lambda x: x[0])
            top = scored[:3]
            inv = [(1.0 / ((d + 0.03) ** 2.2), bn) for d, bn in top]
            s_inv = sum(w for w, _ in inv)
            for w, bn in inv:
                vgroups[bn].add([v.index], w / s_inv, "REPLACE")

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)

    bad_zero = sum(1 for v in mesh_obj.data.vertices if sum(g.weight for g in v.groups) < 0.01)
    bad_over = sum(1 for v in mesh_obj.data.vertices if len(v.groups) > 4)
    print(f"Rigged {RIG_NAME}: bones={len(rig.data.bones)} (10 tails x 2 segments = 20 tail bones, bad_zero={bad_zero}, bad_over4={bad_over})")
    return rig


def clear_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def q_euler(rx=0.0, ry=0.0, rz=0.0):
    return Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()


def key_pose(rig, frame, loc_map=None, rot_map=None, prev_quats=None):
    loc_map = loc_map or {}
    rot_map = rot_map or {}
    bpy.context.scene.frame_set(frame)
    for pb in rig.pose.bones:
        if pb.name == "Root":
            continue
        pb.rotation_mode = "QUATERNION"
        rest_rot3 = pb.bone.matrix_local.to_3x3()
        rest_q = pb.bone.matrix_local.to_quaternion()
        if pb.name in loc_map:
            pb.location = rest_rot3.inverted() @ Vector(loc_map[pb.name])
            pb.keyframe_insert(data_path="location", frame=frame)
        elif pb.name == "Body":
            pb.location = Vector((0.0, 0.0, 0.0))
            pb.keyframe_insert(data_path="location", frame=frame)
        if pb.name in rot_map:
            w_q = q_euler(*rot_map[pb.name])
            q = rest_q.inverted() @ w_q @ rest_q
        else:
            q = rest_q.inverted() @ rest_q
        if prev_quats is not None:
            pq = prev_quats.get(pb.name)
            if pq is not None and q.dot(pq) < 0.0:
                q = -q
            prev_quats[pb.name] = q.copy()
        pb.rotation_quaternion = q
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)


def build_action(rig, name, frames, eval_fn):
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    if not rig.animation_data:
        rig.animation_data_create()
    rig.animation_data.action = act
    slot = act.slots[0] if len(act.slots) else act.slots.new(id_type="OBJECT", name=rig.name)
    rig.animation_data.action_slot = slot
    clear_pose(rig)

    prev_quats = {}
    for f in range(1, frames + 1):
        u = 0.0 if f == frames else (f - 1) / float(frames - 1)
        loc_map, rot_map = eval_fn(u)
        key_pose(rig, f, loc_map, rot_map, prev_quats=prev_quats)

    from bpy_extras import anim_utils
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.update()

    track = rig.animation_data.nla_tracks.new()
    track.name = f"CLIP_{name}"
    strip = track.strips.new(name, 1, act)
    strip.action_slot = slot
    track.mute = True
    return act


def s(u, mult=1.0, phase=0.0):
    return math.sin(2.0 * math.pi * (u * mult) + phase)


def c(u, mult=1.0, phase=0.0):
    return math.cos(2.0 * math.pi * (u * mult) + phase)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def bell(u, a, b, c_pt, d):
    if u <= a or u >= d:
        return 0.0
    if u < b:
        return smooth((u - a) / max(b - a, 1e-6))
    if u <= c_pt:
        return 1.0
    return 1.0 - smooth((u - c_pt) / max(d - c_pt, 1e-6))


def flowing_ten_tails(u, freq=1.0, amp=1.0, fan=0.0, sweep_back=0.0, curl_in=0.0):
    """Silky independent phase-lagged secondary-motion wave across ALL 10 individual fox tails!
    Each tail ripples with its own organic phase offset, and every Tip bone (_2) follows through
    with a -0.95 rad lag & deeper silky curl so all 10 tails look fluid and alive — NEVER stiff!"""
    def w(ph):
        return (s(u, freq, ph) + 0.35 * s(u, freq * 2.0, ph * 1.35)) * amp

    rot = {
        "Tail_Root": (sweep_back * 0.40 - 6.0 * fan + 9.0 * curl_in + 3.0 * w(0.0), 0.0, 6.0 * w(0.0)),
    }
    for idx, (tid, sgn, tip, ph) in enumerate(TAIL_TIPS):
        # Outer tails spread wider on Y/Z when fanning; tall center tails arch grandly backward on X!
        outer_w = min(1.0, abs(tip.x) / 0.50)
        high_w = min(1.0, max(0.0, (tip.z - 0.35) / 0.60))

        # Base segment (_1): leads gently
        rx1 = sweep_back * (0.35 + 0.25 * high_w) - (6.0 + 6.0 * high_w) * fan + (7.0 + 4.0 * high_w) * curl_in + 7.5 * w(ph)
        ry1 = sgn * outer_w * (-16.0 * fan + 14.0 * curl_in) + (sgn if sgn != 0 else 1.0) * (-8.5 * w(ph + 0.35))
        rz1 = sgn * outer_w * (11.0 * fan - 9.0 * curl_in) + 9.0 * w(ph - 0.25)

        # Tip segment (_2): follows through with -0.95 rad phase lag & deeper flowing silk curl!
        rx2 = sweep_back * (0.45 + 0.25 * high_w) - (9.0 + 7.0 * high_w) * fan + (9.0 + 5.0 * high_w) * curl_in + 14.5 * w(ph - 0.95)
        ry2 = sgn * outer_w * (-14.0 * fan + 12.0 * curl_in) + (sgn if sgn != 0 else 1.0) * (-15.5 * w(ph - 0.65))
        rz2 = sgn * outer_w * (13.0 * fan - 11.0 * curl_in) + 17.0 * w(ph - 1.20)

        rot[f"{tid}_1"] = (rx1, ry1, rz1)
        rot[f"{tid}_2"] = (rx2, ry2, rz2)
    return rot


def anim_idle(u):
    br = s(u, 1.0)
    w1 = s(u, 1.0, 0.0)
    ear_tw = bell(u, 0.35, 0.40, 0.44, 0.50) * 14.0
    rot = {
        "Body": (-1.5 * br, 0.0, 1.2 * w1),
        "Spine": (-1.2 * br, 0.0, -1.0 * w1),
        "Head": (-2.5 * br, 1.5 * w1, 3.0 * s(u, 1.0, 0.8)),
        "Ear_L": (-3.0 * br, 0.0, 6.0 * w1 + ear_tw),
        "Ear_R": (-3.0 * br, 0.0, -6.0 * w1 - ear_tw * 0.6),
    }
    rot.update(flowing_ten_tails(u, freq=1.0, amp=1.05, fan=0.05))
    return ({"Body": (0.0, 0.0, 0.008 * br)}, rot)


def anim_walk(u):
    g = s(u, 1.0)
    g2 = c(u, 2.0)
    rot = {
        "Body": (2.5 * g2, 3.5 * g, 2.0 * g),
        "Spine": (-2.0 * g2, -2.5 * g, -3.5 * g),
        "Head": (-3.5 * g2, -2.0 * g, -2.5 * g),
        "Ear_L": (5.0 * g2, 0.0, 6.0 * g),
        "Ear_R": (5.0 * g2, 0.0, -6.0 * g),
        "Leg_FL": (24.0 * g, 0.0, 0.0),
        "Hoof_FL": (max(0.0, 20.0 * g), 0.0, 0.0),
        "Leg_FR": (-24.0 * g, 0.0, 0.0),
        "Hoof_FR": (max(0.0, -20.0 * g), 0.0, 0.0),
        "Leg_BL": (-22.0 * g, 0.0, 0.0),
        "Hoof_BL": (max(0.0, -16.0 * g), 0.0, 0.0),
        "Leg_BR": (22.0 * g, 0.0, 0.0),
        "Hoof_BR": (max(0.0, 16.0 * g), 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=1.0, amp=1.15, sweep_back=12.0))
    return ({"Body": (0.0, 0.0, 0.012 * abs(g))}, rot)


def anim_run(u):
    g = s(u, 1.0)
    gc = c(u, 1.0)
    rot = {
        "Body": (7.0 * g - 3.0, 3.0 * g, 2.5 * gc),
        "Spine": (-8.0 * g, 0.0, -4.0 * gc),
        "Head": (-6.0 - 4.0 * g, 0.0, 3.0 * g),
        "Ear_L": (-14.0, 0.0, 10.0 + 6.0 * g),
        "Ear_R": (-14.0, 0.0, -10.0 - 6.0 * g),
        "Leg_FL": (38.0 * g, 0.0, 0.0),
        "Hoof_FL": (26.0 * max(0.0, g), 0.0, 0.0),
        "Leg_FR": (38.0 * s(u, 1.0, 0.5), 0.0, 0.0),
        "Hoof_FR": (26.0 * max(0.0, s(u, 1.0, 0.5)), 0.0, 0.0),
        "Leg_BL": (-36.0 * g, 0.0, 0.0),
        "Hoof_BL": (22.0 * max(0.0, -g), 0.0, 0.0),
        "Leg_BR": (-36.0 * s(u, 1.0, 0.5), 0.0, 0.0),
        "Hoof_BR": (22.0 * max(0.0, -s(u, 1.0, 0.5)), 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=1.0, amp=1.45, sweep_back=26.0))
    return ({"Body": (0.0, 0.0, 0.036 * max(0.0, gc) + 0.014)}, rot)


def anim_eat(u):
    dip = bell(u, 0.08, 0.22, 0.78, 0.92)
    chew = s(u, 5.0) * dip
    rot = {
        "Body": (12.0 * dip, 0.0, 0.0),
        "Spine": (-6.0 * dip, 0.0, 0.0),
        "Head": (22.0 * dip + 5.0 * chew, 0.0, 4.0 * s(u, 2.0) * dip),
        "Ear_L": (8.0 * dip, 0.0, 6.0 * chew),
        "Ear_R": (8.0 * dip, 0.0, -6.0 * chew),
        "Leg_FL": (-12.0 * dip, 0.0, 0.0),
        "Leg_FR": (-12.0 * dip, 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=2.0, amp=0.9 * dip + 0.35, fan=0.15 * dip))
    return ({"Body": (0.0, -0.015 * dip, -0.022 * dip)}, rot)


def anim_sleep(u):
    br = s(u, 1.0)
    rot = {
        "Body": (4.0 - 1.5 * br, 0.0, 0.0),
        "Spine": (5.0 - 2.0 * br, 0.0, 0.0),
        "Head": (14.0 - 2.0 * br, 6.0, 8.0),
        "Ear_L": (14.0, 0.0, -10.0),
        "Ear_R": (14.0, 0.0, 10.0),
        "Leg_FL": (62.0, 0.0, 0.0),
        "Hoof_FL": (-48.0, 0.0, 0.0),
        "Leg_FR": (62.0, 0.0, 0.0),
        "Hoof_FR": (-48.0, 0.0, 0.0),
        "Leg_BL": (-58.0, 0.0, 0.0),
        "Hoof_BL": (44.0, 0.0, 0.0),
        "Leg_BR": (-58.0, 0.0, 0.0),
        "Hoof_BR": (44.0, 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=1.0, amp=0.35, curl_in=0.95))
    return ({"Body": (0.0, 0.0, -0.068 + 0.006 * br)}, rot)


def anim_happy_jump(u):
    crouch = bell(u, 0.02, 0.12, 0.16, 0.24)
    air = bell(u, 0.20, 0.36, 0.64, 0.80)
    land = bell(u, 0.78, 0.84, 0.88, 0.96)
    z = -0.020 * crouch + 0.24 * air - 0.018 * land
    rot = {
        "Body": (8.0 * crouch - 10.0 * air + 6.0 * land, 0.0, 0.0),
        "Spine": (6.0 * crouch - 10.0 * air + 4.0 * land, 0.0, 0.0),
        "Head": (8.0 * crouch - 14.0 * air, 0.0, 8.0 * s(u, 2.0) * air),
        "Ear_L": (-8.0 * air, 0.0, 16.0 * air),
        "Ear_R": (-8.0 * air, 0.0, -16.0 * air),
        "Leg_FL": (20.0 * crouch + 28.0 * air + 16.0 * land, 0.0, 0.0),
        "Hoof_FL": (22.0 * air, 0.0, 0.0),
        "Leg_FR": (20.0 * crouch + 28.0 * air + 16.0 * land, 0.0, 0.0),
        "Hoof_FR": (22.0 * air, 0.0, 0.0),
        "Leg_BL": (-18.0 * crouch - 28.0 * air - 14.0 * land, 0.0, 0.0),
        "Hoof_BL": (18.0 * air, 0.0, 0.0),
        "Leg_BR": (-18.0 * crouch - 28.0 * air - 14.0 * land, 0.0, 0.0),
        "Hoof_BR": (18.0 * air, 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=2.0, amp=1.35 * air + 0.5, fan=0.85 * air, curl_in=0.4 * crouch))
    return ({"Body": (0.0, 0.0, z)}, rot)


def anim_secret_fox_showcase(u):
    rise = bell(u, 0.06, 0.24, 0.74, 0.94)
    peak = bell(u, 0.34, 0.48, 0.64, 0.78)
    bob = s(u, 3.0) * 0.020 * rise
    rot = {
        "Body": (-5.0 * rise - 4.0 * peak, 3.0 * s(u, 2.0) * rise, 4.0 * s(u, 1.0) * rise),
        "Spine": (-5.0 * rise - 4.0 * peak, 0.0, -3.0 * s(u, 1.0) * rise),
        "Head": (-6.0 * peak - 2.0 * rise, 5.0 * s(u, 2.0) * rise, 6.0 * s(u, 1.0) * rise),
        "Ear_L": (-8.0 * peak, 0.0, 14.0 * rise + 6.0 * s(u, 4.0) * rise),
        "Ear_R": (-8.0 * peak, 0.0, -14.0 * rise - 6.0 * s(u, 4.0) * rise),
        "Leg_FL": (28.0 * rise, 0.0, 0.0),
        "Hoof_FL": (22.0 * rise, 0.0, 0.0),
        "Leg_FR": (28.0 * rise, 0.0, 0.0),
        "Hoof_FR": (22.0 * rise, 0.0, 0.0),
        "Leg_BL": (-24.0 * rise, 0.0, 0.0),
        "Hoof_BL": (18.0 * rise, 0.0, 0.0),
        "Leg_BR": (-24.0 * rise, 0.0, 0.0),
        "Hoof_BR": (18.0 * rise, 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=3.0, amp=1.45 * rise + 0.5, fan=0.45 * rise + 0.85 * peak))
    return ({"Body": (0.0, 0.0, 0.18 * rise + 0.025 * peak + bob)}, rot)


def anim_secret_kitsune_dash(u):
    w = s(u, 2.0)
    sw = s(u, 1.0)
    rot = {
        "Body": (-5.0 - 2.5 * c(u, 2.0), 3.0 * sw, 3.0 * sw),
        "Spine": (-4.0, -2.0 * sw, 0.0),
        "Head": (3.0 - 3.0 * w, -3.0 * sw, 6.0 * sw),
        "Ear_L": (-6.0, 0.0, 10.0 + 4.0 * w),
        "Ear_R": (-6.0, 0.0, -10.0 - 4.0 * w),
        "Leg_FL": (30.0 + 5.0 * w, 0.0, 0.0),
        "Hoof_FL": (24.0, 0.0, 0.0),
        "Leg_FR": (30.0 + 5.0 * w, 0.0, 0.0),
        "Hoof_FR": (24.0, 0.0, 0.0),
        "Leg_BL": (-24.0 - 5.0 * w, 0.0, 0.0),
        "Hoof_BL": (18.0, 0.0, 0.0),
        "Leg_BR": (-24.0 - 5.0 * w, 0.0, 0.0),
        "Hoof_BR": (18.0, 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=2.0, amp=1.35, fan=0.4, sweep_back=18.0))
    return ({"Body": (0.0, 0.0, 0.16 + 0.028 * w)}, rot)


def anim_secret_foxfire_cast(u):
    """DEDICATED AHRI-W SECRET SKILL CAST ANIMATION (151f = 5.0s @ 30fps):
    All 10 tails independently coil inward -> blossom wide during 360-deg twirl -> ripple wildly
    at apex climax -> whip forward launching the 3 homing Fox-Fires!"""
    coil = bell(u, 0.01, 0.10, 0.15, 0.21)
    air = bell(u, 0.17, 0.30, 0.67, 0.79)
    climax = bell(u, 0.44, 0.52, 0.62, 0.70)
    launch = bell(u, 0.65, 0.71, 0.77, 0.85)
    land = bell(u, 0.77, 0.82, 0.86, 0.95)

    if u <= 0.18:
        spin_deg = 0.0
    elif u >= 0.44:
        spin_deg = 360.0
    else:
        spin_deg = 360.0 * smooth((u - 0.18) / 0.26)
    spin_env = bell(u, 0.18, 0.25, 0.37, 0.44)

    flame_rip = math.sin(2.0 * math.pi * u * 12.0) * (0.5 * coil + 1.0 * climax + 0.6 * air)
    hover_bob = math.sin(2.0 * math.pi * u * 4.5) * 0.022 * air

    z = -0.015 * coil + (0.295 * air + 0.032 * climax + hover_bob) - 0.014 * land
    y_shift = -0.018 * coil + 0.020 * climax - 0.036 * launch

    fan = min(1.2, air * 0.85 + climax * 0.85 + launch * 0.35)
    rot = {
        "Body": (7.0 * coil - 8.0 * air - 7.0 * climax + 18.0 * launch + 5.0 * land, 7.0 * spin_env + 2.0 * flame_rip, spin_deg + 2.5 * flame_rip),
        "Spine": (5.0 * coil - 7.0 * air - 10.0 * climax + 15.0 * launch + 4.0 * land, 0.0, -3.0 * flame_rip),
        "Head": (9.0 * coil - 5.0 * air - 16.0 * climax + 20.0 * launch - 4.0 * land, 0.0, 4.0 * flame_rip),
        "Ear_L": (8.0 * coil - 12.0 * climax + 10.0 * launch, 0.0, 18.0 * air + 10.0 * climax),
        "Ear_R": (8.0 * coil - 12.0 * climax + 10.0 * launch, 0.0, -18.0 * air - 10.0 * climax),
        "Leg_FL": (16.0 * coil + 34.0 * air + 10.0 * climax - 14.0 * launch + 16.0 * land, 0.0, 0.0),
        "Hoof_FL": (28.0 * air - 12.0 * launch, 0.0, 0.0),
        "Leg_FR": (16.0 * coil + 34.0 * air + 10.0 * climax - 14.0 * launch + 16.0 * land, 0.0, 0.0),
        "Hoof_FR": (28.0 * air - 12.0 * launch, 0.0, 0.0),
        "Leg_BL": (-14.0 * coil - 32.0 * air - 10.0 * climax + 12.0 * launch - 14.0 * land, 0.0, 0.0),
        "Hoof_BL": (22.0 * air, 0.0, 0.0),
        "Leg_BR": (-14.0 * coil - 32.0 * air - 10.0 * climax + 12.0 * launch - 14.0 * land, 0.0, 0.0),
        "Hoof_BR": (22.0 * air, 0.0, 0.0),
    }
    rot.update(flowing_ten_tails(u, freq=5.0, amp=1.65 * air + 0.7, fan=fan, sweep_back=24.0 * launch, curl_in=0.95 * coil))
    return ({"Body": (0.0, y_shift, z)}, rot)


def run():
    scene = bpy.context.scene
    scene.render.fps = 30
    mesh_obj = bpy.data.objects[MESH_NAME]
    rig = build_rig_and_skin(mesh_obj)

    if rig.animation_data:
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)

    specs = [
        ("01_Idle", 91, True, 3, anim_idle),
        ("02_Walk", 31, True, 2, anim_walk),
        ("03_Run", 25, True, 2, anim_run),
        ("04_Eat", 61, True, 3, anim_eat),
        ("05_Sleep", 91, True, 3, anim_sleep),
        ("06_HappyJump", 41, False, 2, anim_happy_jump),
        ("07_Secret_FoxSpiritShowcase", 121, False, 3, anim_secret_fox_showcase),
        ("08_Secret_KitsuneDash", 61, True, 3, anim_secret_kitsune_dash),
        ("09_Secret_FoxFireCast", 151, False, 2, anim_secret_foxfire_cast),
    ]

    for name, frames, _, _, fn in specs:
        build_action(rig, name, frames, fn)

    os.makedirs(EXP_DIR, exist_ok=True)
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    glb_path = os.path.join(EXP_DIR, "SC002_NineTailFoxPig.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_animations=False,
        export_materials="EXPORT",
    )
    print(f"Exported 35-bone skinned GLB -> {glb_path} ({os.path.getsize(glb_path):,} bytes)")

    rig.data.pose_position = "POSE"
    order = []
    def visit(b):
        order.append(b.name)
        for ch in b.children:
            visit(ch)
    for b in rig.data.bones:
        if b.parent is None:
            visit(b)

    clips_out = {}
    for cname, frames, is_loop, step, _ in specs:
        act = bpy.data.actions[cname]
        rig.animation_data.action = act
        rig.animation_data.action_slot = act.slots[0]
        sample_frames = sorted(set(range(1, frames + 1, step)) | {1, frames})
        frames_arr = []
        for f in sample_frames:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            t_sec = round((f - 1) / 30.0, 4)
            bmap = {}
            for bn in order:
                if bn == "Root":
                    continue
                pb = rig.pose.bones[bn]
                loc, rot, _ = pb.matrix_basis.decompose()
                bmap[bn] = [
                    round(loc.x, 6), round(loc.y, 6), round(loc.z, 6),
                    round(rot.x, 6), round(rot.y, 6), round(rot.z, 6), round(rot.w, 6),
                ]
            frames_arr.append([t_sec, bmap])
        clips_out[cname] = {"loop": is_loop, "frames": frames_arr}

    out_json = os.path.join(EXP_DIR, "SC002_RobloxClips.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump({"order": order, "clips": clips_out}, fh)
    print(f"Exported 9 clips (35 bones) -> {out_json} ({os.path.getsize(out_json):,} bytes)")

    hero = bpy.data.actions["07_Secret_FoxSpiritShowcase"]
    rig.animation_data.action = hero
    rig.animation_data.action_slot = hero.slots[0]
    scene.frame_start = 1
    scene.frame_end = 150
    scene.frame_set(60)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK_DIR, "NineTailFoxPig_Rigged.blend"))
    print("Saved 35-bone NineTailFoxPig_Rigged.blend!")


if __name__ == "__main__":
    run()
