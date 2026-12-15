"""Build 8 Secret-tier animations for SC001 Astral Thunder Pig (Blender 5.3).
Run inside Blender live session or headless.
"""
import math
import bpy
import bmesh
from mathutils import Euler, Vector

RIG_NAME = "AstralThunderPig_Rig"
MESH_NAME = "AstralThunderPig_Mesh"


def fix_ngons(mesh_obj):
    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
    bm.free()
    return len(ngons)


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
            w_loc = Vector(loc_map[pb.name])
            pb.location = rest_rot3.inverted() @ w_loc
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

    # Dense 1-frame sampling + quaternion hemisphere continuity guarantees silky 360-deg spins & zero hitches!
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

    # Push muted NLA strip for FBX/glTF multi-action export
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


def anim_idle(u):
    # Imperious dragon-lord breathing, wing mantle flex, electric ear flick, sinuous dragon tail
    br = s(u, 1.0)
    w_flex = s(u, 2.0, 0.4)
    t1 = s(u, 1.0, 0.2)
    t2 = s(u, 1.0, -0.5)
    t3 = s(u, 1.0, -1.2)
    head_turn = s(u, 1.0, 0.3) * 6.5
    ear_flick = bell(u, 0.38, 0.42, 0.44, 0.50) * 14.0
    return (
        {"Body": (0.0, 0.0, 0.008 * br)},
        {
            "Body": (1.5 * br, 0.0, 1.2 * s(u, 1.0, 0.5)),
            "Spine": (2.2 * br, 0.0, 0.0),
            "Head": (-2.5 * br, head_turn * 0.4, head_turn),
            "Ear_L": (0.0, 0.0, 4.0 * br + ear_flick),
            "Ear_R": (0.0, 0.0, -4.0 * br - ear_flick * 0.6),
            "Wing_L_1": (4.0 * w_flex, -7.0 * br - 5.0 * w_flex, -4.0 * br),
            "Wing_L_2": (3.0 * s(u, 2.0, -0.3), -9.0 * s(u, 2.0, -0.2), 0.0),
            "Wing_R_1": (4.0 * w_flex, 7.0 * br + 5.0 * w_flex, 4.0 * br),
            "Wing_R_2": (3.0 * s(u, 2.0, -0.3), 9.0 * s(u, 2.0, -0.2), 0.0),
            "Tail_1": (5.0 * br, 0.0, 12.0 * t1),
            "Tail_2": (4.0 * s(u, 1.0, -0.6), 0.0, 16.0 * t2),
            "Tail_3": (6.0 * s(u, 1.0, -1.1), 0.0, 18.0 * t3),
        },
    )


def srelu(x, eps=0.08):
    return 0.5 * (x + math.sqrt(x * x + eps)) - 0.5 * math.sqrt(eps)


def anim_walk(u):
    # Commanding armored royal stride (diagonal gait: FL+BR vs FR+BL), zero-cusp smooth periodic loop
    a = s(u, 1.0)
    b = s(u, 1.0, math.pi)
    abs_a = 0.5 * (1.0 - c(u, 2.0))
    bob = abs_a * 0.016
    roll = s(u, 1.0) * 3.5
    return (
        {"Body": (0.0, 0.0, bob - 0.006)},
        {
            "Body": (2.0 * c(u, 2.0), roll, -2.5 * a),
            "Spine": (-1.5 * c(u, 2.0), -roll * 0.6, 2.5 * a),
            "Head": (3.5 * c(u, 2.0), -roll * 0.4, -2.0 * a),
            "Ear_L": (4.0 * c(u, 2.0), 0.0, 5.0 * a),
            "Ear_R": (4.0 * c(u, 2.0), 0.0, -5.0 * a),
            "Wing_L_1": (5.0 * c(u, 2.0), -10.0 * abs_a - 4.0, -3.0 * a),
            "Wing_L_2": (4.0 * s(u, 2.0), -8.0 * abs_a, 0.0),
            "Wing_R_1": (5.0 * c(u, 2.0), 10.0 * abs_a + 4.0, 3.0 * a),
            "Wing_R_2": (4.0 * s(u, 2.0), 8.0 * abs_a, 0.0),
            "Leg_FL": (24.0 * a, 0.0, 0.0),
            "Hoof_FL": (srelu(a) * 22.0, 0.0, 0.0),
            "Leg_BR": (22.0 * a, 0.0, 0.0),
            "Hoof_BR": (srelu(a) * 18.0, 0.0, 0.0),
            "Leg_FR": (24.0 * b, 0.0, 0.0),
            "Hoof_FR": (srelu(b) * 22.0, 0.0, 0.0),
            "Leg_BL": (22.0 * b, 0.0, 0.0),
            "Hoof_BL": (srelu(b) * 18.0, 0.0, 0.0),
            "Tail_1": (5.0 * c(u, 2.0), 0.0, 14.0 * a),
            "Tail_2": (6.0 * s(u, 2.0), 0.0, 18.0 * s(u, 1.0, -0.6)),
            "Tail_3": (8.0 * s(u, 2.0, -0.5), 0.0, 22.0 * s(u, 1.0, -1.2)),
        },
    )


def anim_run(u):
    # Wing-assisted thunder-dragon charge gallop!
    g = s(u, 1.0)
    g2 = c(u, 1.0)
    lift = srelu(g) * 0.065
    wing_beat = s(u, 1.0, -0.3)
    wing_tip = s(u, 1.0, -0.8)
    g_off = s(u, 1.0, 0.35)
    return (
        {"Body": (0.0, -0.015 * g2, lift - 0.010)},
        {
            "Body": (-9.0 * g2 - 3.0, 0.0, 0.0),
            "Spine": (-8.0 * g2, 0.0, 0.0),
            "Head": (10.0 * g2 - 6.0, 0.0, 0.0),
            "Ear_L": (-10.0, 0.0, 8.0 * g),
            "Ear_R": (-10.0, 0.0, -8.0 * g),
            "Wing_L_1": (10.0 * wing_beat, -34.0 * wing_beat - 6.0, -8.0),
            "Wing_L_2": (8.0 * wing_tip, -24.0 * wing_tip, 0.0),
            "Wing_R_1": (10.0 * wing_beat, 34.0 * wing_beat + 6.0, 8.0),
            "Wing_R_2": (8.0 * wing_tip, 24.0 * wing_tip, 0.0),
            "Leg_FL": (34.0 * g + 8.0, 0.0, 0.0),
            "Hoof_FL": (26.0 * srelu(-g), 0.0, 0.0),
            "Leg_FR": (34.0 * g_off + 8.0, 0.0, 0.0),
            "Hoof_FR": (26.0 * srelu(-g_off), 0.0, 0.0),
            "Leg_BL": (-32.0 * g - 6.0, 0.0, 0.0),
            "Hoof_BL": (24.0 * srelu(g), 0.0, 0.0),
            "Leg_BR": (-32.0 * g_off - 6.0, 0.0, 0.0),
            "Hoof_BR": (24.0 * srelu(g_off), 0.0, 0.0),
            "Tail_1": (-12.0 + 10.0 * g2, 0.0, 8.0 * g),
            "Tail_2": (12.0 * s(u, 1.0, -0.5), 0.0, 12.0 * s(u, 1.0, -0.5)),
            "Tail_3": (15.0 * s(u, 1.0, -1.0), 0.0, 16.0 * s(u, 1.0, -1.0)),
        },
    )


def anim_eat(u):
    # Proud dragon-pig nibble with 4 lively chomps (facing -Y -> +rx pitches snout DOWN into trough!)
    dip = bell(u, 0.06, 0.16, 0.84, 0.94)
    chomp = s(u, 4.0) * dip
    wag = s(u, 4.0, 0.4) * dip
    return (
        {"Body": (0.0, -0.025 * dip, -0.022 * dip)},
        {
            "Body": (10.0 * dip, 0.0, 0.0),
            "Spine": (14.0 * dip + 3.0 * chomp, 0.0, 0.0),
            "Head": (20.0 * dip - 9.0 * chomp, 0.0, 4.0 * wag),
            "Ear_L": (6.0 * chomp, 0.0, 10.0 * dip),
            "Ear_R": (6.0 * chomp, 0.0, -10.0 * dip),
            "Wing_L_1": (4.0 * dip, -14.0 * abs(chomp) - 5.0 * dip, -4.0 * dip),
            "Wing_L_2": (0.0, -10.0 * abs(chomp), 0.0),
            "Wing_R_1": (4.0 * dip, 14.0 * abs(chomp) + 5.0 * dip, 4.0 * dip),
            "Wing_R_2": (0.0, 10.0 * abs(chomp), 0.0),
            "Leg_FL": (10.0 * dip, 0.0, 0.0),
            "Leg_FR": (10.0 * dip, 0.0, 0.0),
            "Tail_1": (-12.0 * dip, 0.0, 18.0 * wag),
            "Tail_2": (-8.0 * dip, 0.0, 24.0 * s(u, 4.0, -0.2) * dip),
            "Tail_3": (-6.0 * dip, 0.0, 28.0 * s(u, 4.0, -0.8) * dip),
        },
    )


def anim_sleep(u):
    # Armored dragon curled slumber — tucked hooves, wings draped down, curled dragon tail
    br = s(u, 1.0)
    twitch = bell(u, 0.58, 0.62, 0.65, 0.70) * 10.0
    return (
        {"Body": (0.0, 0.0, -0.072 + 0.006 * br)},
        {
            "Body": (3.0 - 1.5 * br, 0.0, 0.0),
            "Spine": (5.0 - 2.0 * br, 0.0, 0.0),
            "Head": (14.0 - 2.5 * br, 6.0, 8.0),
            "Ear_L": (12.0, 0.0, -10.0 + twitch),
            "Ear_R": (12.0, 0.0, 10.0),
            "Wing_L_1": (-16.0, 26.0 + 2.5 * br, 10.0),
            "Wing_L_2": (-10.0, 18.0 + 2.0 * br, 6.0),
            "Wing_R_1": (-16.0, -26.0 - 2.5 * br, -10.0),
            "Wing_R_2": (-10.0, -18.0 - 2.0 * br, -6.0),
            "Leg_FL": (68.0, 0.0, 0.0),
            "Hoof_FL": (-55.0, 0.0, 0.0),
            "Leg_FR": (68.0, 0.0, 0.0),
            "Hoof_FR": (-55.0, 0.0, 0.0),
            "Leg_BL": (-64.0, 0.0, 0.0),
            "Hoof_BL": (48.0, 0.0, 0.0),
            "Leg_BR": (-64.0, 0.0, 0.0),
            "Hoof_BR": (48.0, 0.0, 0.0),
            "Tail_1": (14.0, 0.0, 26.0 + 2.0 * br),
            "Tail_2": (6.0, 0.0, 34.0),
            "Tail_3": (-4.0, 0.0, 38.0),
        },
    )


def anim_happy_jump(u):
    # Anticipation crouch -> explosive winged thunder vault -> double flap -> clean heroic landing
    crouch = bell(u, 0.02, 0.12, 0.16, 0.24)
    air = bell(u, 0.20, 0.38, 0.62, 0.80)
    land = bell(u, 0.78, 0.84, 0.87, 0.96)
    z = -0.042 * crouch + 0.255 * air - 0.032 * land
    flap = s(u, 2.0, 0.2) * air
    kick = s(u, 2.0) * air
    return (
        {"Body": (0.0, 0.0, z)},
        {
            "Body": (12.0 * crouch - 10.0 * air + 8.0 * land, 0.0, 0.0),
            "Spine": (8.0 * crouch - 12.0 * air + 6.0 * land, 0.0, 0.0),
            "Head": (10.0 * crouch - 16.0 * air, 0.0, 6.0 * kick),
            "Ear_L": (0.0, 0.0, 14.0 * air),
            "Ear_R": (0.0, 0.0, -14.0 * air),
            "Wing_L_1": (12.0 * crouch - 10.0 * air, 18.0 * crouch - 42.0 * flap - 14.0 * air, -8.0 * air),
            "Wing_L_2": (0.0, -28.0 * s(u, 2.0, -0.3) * air, 0.0),
            "Wing_R_1": (12.0 * crouch - 10.0 * air, -18.0 * crouch + 42.0 * flap + 14.0 * air, 8.0 * air),
            "Wing_R_2": (0.0, 28.0 * s(u, 2.0, -0.3) * air, 0.0),
            "Leg_FL": (32.0 * crouch + 24.0 * air + 16.0 * kick + 24.0 * land, 0.0, 0.0),
            "Hoof_FL": (25.0 * air, 0.0, 0.0),
            "Leg_FR": (32.0 * crouch + 24.0 * air - 16.0 * kick + 24.0 * land, 0.0, 0.0),
            "Hoof_FR": (25.0 * air, 0.0, 0.0),
            "Leg_BL": (-26.0 * crouch - 30.0 * air - 14.0 * kick - 20.0 * land, 0.0, 0.0),
            "Hoof_BL": (20.0 * air, 0.0, 0.0),
            "Leg_BR": (-26.0 * crouch - 30.0 * air + 14.0 * kick - 20.0 * land, 0.0, 0.0),
            "Hoof_BR": (20.0 * air, 0.0, 0.0),
            "Tail_1": (10.0 * crouch - 16.0 * air, 0.0, 16.0 * kick),
            "Tail_2": (-12.0 * air, 0.0, 22.0 * kick),
            "Tail_3": (-18.0 * air, 0.0, 28.0 * kick),
        },
    )


def anim_secret_divine_thunderstrike(u):
    """SIGNATURE SECRET SKILL (121f = 4.0s):
    1..24  : Storm Charge Crouch (+rx bows horned head DOWN gathering storm power)
    25..54 : Thunder Ascension (massive dragon wingbeats lifting to +0.28m)
    55..84 : DIVINE THUNDERSTRIKE CLIMAX (-rx rears horned head SKYWARD roaring!)
    85..121: Regal hover descent & heroic landing back to seamless rest
    """
    charge = bell(u, 0.02, 0.12, 0.18, 0.26)
    ascend = bell(u, 0.20, 0.36, 0.72, 0.88)
    climax = bell(u, 0.44, 0.54, 0.66, 0.78)
    land = bell(u, 0.85, 0.90, 0.92, 0.98)

    hover_bob = s(u, 4.0) * 0.022 * ascend
    z = -0.048 * charge + (0.265 * ascend + 0.032 * climax + hover_bob) - 0.032 * land

    beat_env = ascend * (1.0 - 0.55 * climax)
    flap = s(u, 5.0) * beat_env
    flap_tip = s(u, 5.0, -0.55) * beat_env
    climax_pulse = s(u, 6.0) * climax

    tw1 = s(u, 3.0) * ascend
    tw2 = s(u, 3.0, -0.6) * ascend
    tw3 = s(u, 3.0, -1.2) * ascend

    return (
        {"Body": (0.0, -0.02 * charge + 0.02 * climax, z)},
        {
            "Body": (12.0 * charge - 10.0 * ascend - 8.0 * climax + 8.0 * land, 0.0, 4.0 * climax_pulse),
            "Spine": (10.0 * charge - 8.0 * ascend - 10.0 * climax + 6.0 * land, 0.0, -3.0 * climax_pulse),
            "Head": (18.0 * charge - 8.0 * ascend - 22.0 * climax - 4.0 * climax_pulse, 0.0, 5.0 * s(u, 4.0) * climax),
            "Ear_L": (8.0 * charge - 10.0 * climax, 0.0, 16.0 * ascend + 8.0 * climax),
            "Ear_R": (8.0 * charge - 10.0 * climax, 0.0, -16.0 * ascend - 8.0 * climax),
            "Wing_L_1": (
                12.0 * charge - 12.0 * climax + 12.0 * flap,
                32.0 * charge - 46.0 * flap - 24.0 * climax - 10.0 * climax_pulse,
                -14.0 * climax - 8.0 * ascend,
            ),
            "Wing_L_2": (
                10.0 * charge - 8.0 * climax + 10.0 * flap_tip,
                26.0 * charge - 34.0 * flap_tip - 18.0 * climax - 8.0 * climax_pulse,
                -10.0 * climax,
            ),
            "Wing_R_1": (
                12.0 * charge - 12.0 * climax + 12.0 * flap,
                -32.0 * charge + 46.0 * flap + 24.0 * climax + 10.0 * climax_pulse,
                14.0 * climax + 8.0 * ascend,
            ),
            "Wing_R_2": (
                10.0 * charge - 8.0 * climax + 10.0 * flap_tip,
                -26.0 * charge + 34.0 * flap_tip + 18.0 * climax + 8.0 * climax_pulse,
                10.0 * climax,
            ),
            "Leg_FL": (34.0 * charge + 32.0 * ascend + 10.0 * climax + 26.0 * land, 0.0, 0.0),
            "Hoof_FL": (28.0 * ascend, 0.0, 0.0),
            "Leg_FR": (34.0 * charge + 32.0 * ascend + 10.0 * climax + 26.0 * land, 0.0, 0.0),
            "Hoof_FR": (28.0 * ascend, 0.0, 0.0),
            "Leg_BL": (-26.0 * charge - 30.0 * ascend - 10.0 * climax - 22.0 * land, 0.0, 0.0),
            "Hoof_BL": (22.0 * ascend, 0.0, 0.0),
            "Leg_BR": (-26.0 * charge - 30.0 * ascend - 10.0 * climax - 22.0 * land, 0.0, 0.0),
            "Hoof_BR": (22.0 * ascend, 0.0, 0.0),
            "Tail_1": (14.0 * charge + 14.0 * climax - 10.0 * ascend, 0.0, 18.0 * tw1),
            "Tail_2": (8.0 * climax - 12.0 * ascend, 0.0, 26.0 * tw2),
            "Tail_3": (-18.0 * climax - 14.0 * ascend, 0.0, 34.0 * tw3),
        },
    )


def anim_secret_storm_hover(u):
    # Effortless majestic storm-lord levitation (+0.19m) with deep rhythmic dragon wingbeats
    w = s(u, 2.0)
    wt = s(u, 2.0, -0.55)
    bob = s(u, 2.0, 0.5) * 0.032
    sway = s(u, 1.0)
    return (
        {"Body": (0.0, 0.0, 0.190 + bob)},
        {
            "Body": (-6.0 - 3.0 * c(u, 2.0), 3.0 * sway, 2.5 * sway),
            "Spine": (-4.0 - 2.0 * c(u, 2.0), -2.0 * sway, 0.0),
            "Head": (4.0 - 3.0 * s(u, 2.0), -3.0 * sway, 6.0 * sway),
            "Ear_L": (0.0, 0.0, 8.0 + 5.0 * w),
            "Ear_R": (0.0, 0.0, -8.0 - 5.0 * w),
            "Wing_L_1": (10.0 * w, -38.0 * w - 10.0, -8.0),
            "Wing_L_2": (8.0 * wt, -28.0 * wt - 6.0, 0.0),
            "Wing_R_1": (10.0 * w, 38.0 * w + 10.0, 8.0),
            "Wing_R_2": (8.0 * wt, 28.0 * wt + 6.0, 0.0),
            "Leg_FL": (34.0 + 6.0 * w, 0.0, 0.0),
            "Hoof_FL": (28.0, 0.0, 0.0),
            "Leg_FR": (34.0 + 6.0 * w, 0.0, 0.0),
            "Hoof_FR": (28.0, 0.0, 0.0),
            "Leg_BL": (-28.0 - 5.0 * w, 0.0, 0.0),
            "Hoof_BL": (22.0, 0.0, 0.0),
            "Leg_BR": (-28.0 - 5.0 * w, 0.0, 0.0),
            "Hoof_BR": (22.0, 0.0, 0.0),
            "Tail_1": (-10.0 + 8.0 * w, 0.0, 14.0 * sway),
            "Tail_2": (10.0 * wt, 0.0, 20.0 * s(u, 1.0, -0.5)),
            "Tail_3": (14.0 * wt, 0.0, 26.0 * s(u, 1.0, -1.1)),
        },
    )


def anim_secret_thunder_cast(u):
    """DEDICATED SECRET SKILL CAST ANIMATION (151f = 5.0s @ 30fps):
    0.00..0.18 (f1..28)  : Thunder Coil Crouch (gathers storm power, wings tucked tight, horns lowered)
    0.18..0.42 (f28..64) : Explosive Aerial Ascension + 360-deg Heroic Tornado Spin (wings snap wide!)
    0.42..0.64 (f64..97) : Skyward Summon Climax (apex hover +0.36m, horned head roars to the sky, shockwave wingbeats!)
    0.64..0.82 (f97..124): Thunder Command Slam Thrust (snaps head & wings forward-down, commanding the bolt, heroic stomp!)
    0.82..1.00 (f124..151): Regal Touchdown & Proud Wing-Fold Return
    """
    charge = bell(u, 0.01, 0.10, 0.16, 0.22)
    air = bell(u, 0.17, 0.30, 0.66, 0.78)
    climax = bell(u, 0.42, 0.50, 0.61, 0.69)
    slam = bell(u, 0.64, 0.70, 0.76, 0.84)
    stomp = bell(u, 0.75, 0.80, 0.83, 0.94)

    # Smooth 360-deg aerial spin during ascension (u: 0.18 -> 0.42)
    if u <= 0.18:
        spin_deg = 0.0
    elif u >= 0.42:
        spin_deg = 360.0
    else:
        spin_deg = 360.0 * smooth((u - 0.18) / 0.24)
    spin_env = bell(u, 0.18, 0.24, 0.36, 0.42)

    # Subtle electric tremble during charge & summon climax
    tremble = math.sin(2.0 * math.pi * u * 18.0) * (0.65 * charge + 1.0 * climax)
    hover_bob = math.sin(2.0 * math.pi * u * 5.0) * 0.022 * air

    z = -0.018 * charge + (0.330 * air + 0.038 * climax + hover_bob) - 0.016 * stomp
    y_shift = -0.02 * charge + 0.025 * climax - 0.035 * slam

    # Wing shockwave flaps during ascension & summon climax
    flap = math.sin(2.0 * math.pi * u * 6.0) * air * (1.0 - 0.5 * slam)
    flap_tip = math.sin(2.0 * math.pi * u * 6.0 - 0.55) * air * (1.0 - 0.5 * slam)

    tw1 = math.sin(2.0 * math.pi * u * 5.0) * (air + charge * 0.6)
    tw2 = math.sin(2.0 * math.pi * u * 5.0 - 0.65) * (air + charge * 0.6)
    tw3 = math.sin(2.0 * math.pi * u * 5.0 - 1.30) * (air + charge * 0.6)

    body_rx = 7.0 * charge - 12.0 * air - 10.0 * climax + 20.0 * slam + 5.0 * stomp
    body_ry = 8.0 * spin_env + 2.5 * tremble
    body_rz = spin_deg + 3.0 * tremble

    return (
        {"Body": (0.0, y_shift, z)},
        {
            "Body": (body_rx, body_ry, body_rz),
            "Spine": (6.0 * charge - 10.0 * air - 14.0 * climax + 16.0 * slam + 4.0 * stomp, 0.0, -3.5 * tremble),
            "Head": (10.0 * charge - 6.0 * air - 28.0 * climax + 22.0 * slam - 4.0 * stomp, 0.0, 4.0 * tremble),
            "Ear_L": (10.0 * charge - 14.0 * climax + 12.0 * slam, 0.0, 18.0 * air + 10.0 * climax),
            "Ear_R": (10.0 * charge - 14.0 * climax + 12.0 * slam, 0.0, -18.0 * air - 10.0 * climax),
            "Wing_L_1": (
                16.0 * charge - 16.0 * climax + 28.0 * slam + 14.0 * flap,
                38.0 * charge - 52.0 * flap - 28.0 * climax + 24.0 * slam - 18.0 * spin_env,
                -18.0 * climax - 14.0 * spin_env + 22.0 * slam,
            ),
            "Wing_L_2": (
                12.0 * charge - 12.0 * climax + 20.0 * slam + 10.0 * flap_tip,
                30.0 * charge - 38.0 * flap_tip - 22.0 * climax + 18.0 * slam,
                -12.0 * climax + 16.0 * slam,
            ),
            "Wing_R_1": (
                16.0 * charge - 16.0 * climax + 28.0 * slam + 14.0 * flap,
                -38.0 * charge + 52.0 * flap + 28.0 * climax - 24.0 * slam + 18.0 * spin_env,
                18.0 * climax + 14.0 * spin_env - 22.0 * slam,
            ),
            "Wing_R_2": (
                12.0 * charge - 12.0 * climax + 20.0 * slam + 10.0 * flap_tip,
                -30.0 * charge + 38.0 * flap_tip + 22.0 * climax - 18.0 * slam,
                12.0 * climax - 16.0 * slam,
            ),
            "Leg_FL": (18.0 * charge + 36.0 * air + 12.0 * climax - 16.0 * slam + 16.0 * stomp, 0.0, 0.0),
            "Hoof_FL": (32.0 * air - 14.0 * slam, 0.0, 0.0),
            "Leg_FR": (18.0 * charge + 36.0 * air + 12.0 * climax - 16.0 * slam + 16.0 * stomp, 0.0, 0.0),
            "Hoof_FR": (32.0 * air - 14.0 * slam, 0.0, 0.0),
            "Leg_BL": (-16.0 * charge - 34.0 * air - 12.0 * climax + 14.0 * slam - 14.0 * stomp, 0.0, 0.0),
            "Hoof_BL": (24.0 * air, 0.0, 0.0),
            "Leg_BR": (-16.0 * charge - 34.0 * air - 12.0 * climax + 14.0 * slam - 14.0 * stomp, 0.0, 0.0),
            "Hoof_BR": (24.0 * air, 0.0, 0.0),
            "Tail_1": (16.0 * charge + 16.0 * climax - 12.0 * air - 16.0 * slam, 0.0, 22.0 * tw1),
            "Tail_2": (10.0 * climax - 14.0 * air, 0.0, 30.0 * tw2),
            "Tail_3": (-20.0 * climax - 16.0 * air, 0.0, 38.0 * tw3),
        },
    )


def run():
    scene = bpy.context.scene
    scene.render.fps = 30
    rig = bpy.data.objects[RIG_NAME]
    mesh_obj = bpy.data.objects[MESH_NAME]

    fixed = fix_ngons(mesh_obj)
    print(f"Triangulated {fixed} n-gon(s) on {MESH_NAME}")

    if rig.animation_data:
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)

    specs = [
        ("01_Idle", 91, anim_idle),
        ("02_Walk", 31, anim_walk),
        ("03_Run", 25, anim_run),
        ("04_Eat", 61, anim_eat),
        ("05_Sleep", 91, anim_sleep),
        ("06_HappyJump", 41, anim_happy_jump),
        ("07_Secret_DivineThunderstrike", 121, anim_secret_divine_thunderstrike),
        ("08_Secret_StormHover", 61, anim_secret_storm_hover),
        ("09_Secret_ThunderCast", 151, anim_secret_thunder_cast),
    ]
    built = []
    for name, frames, fn in specs:
        act = build_action(rig, name, frames, fn)
        built.append((act.name, frames))

    # Leave 09_Secret_ThunderCast active for live Blender preview (1..150)
    hero = bpy.data.actions["09_Secret_ThunderCast"]
    rig.animation_data.action = hero
    rig.animation_data.action_slot = hero.slots[0]
    scene.frame_start = 1
    scene.frame_end = 150
    scene.frame_set(80)  # Skyward Summon Climax!
    bpy.context.view_layer.update()
    print("Built 9 Secret actions:", built)
    return built


if __name__ == "__main__":
    run()
