"""Author and bake all 15 standardized Blender Actions on P023_Rig (30 FPS, zero bone scale, FBX & Roblox ready).

Actions authored:
  01_Idle            (f1..61,  2.0s loop)
  02_Walk            (f1..31,  1.0s loop)
  03_Run             (f1..25,  0.8s loop)
  04_Eat             (f1..75,  2.5s loop)
  05_Drink           (f1..75,  2.5s loop)
  06_Bathing         (f1..61,  2.0s loop)
  07_BodyShake       (f1..61,  2.0s non-loop)
  08_Sleep           (f1..75,  2.5s loop)
  09_HappyJump       (f1..61,  2.0s non-loop)
  10_TransformToJet  (f1..121, 4.0s non-loop — exact 5-stage Pig -> Jet choreography)
  11_JetIdle         (f1..61,  2.0s loop)
  12_JetFly          (f1..61,  2.0s loop — visual banking/flight attitude only, Root static)
  13_JetBoost        (f1..61,  2.0s loop)
  14_TransformToPig  (f1..121, 4.0s non-loop — exact 5-stage Jet -> Pig choreography)
  15_JetLanding      (f1..61,  2.0s non-loop)
"""
import os
import json
import math
import bpy
from mathutils import Vector, Quaternion, Euler

PROJ_DIR = r"D:\ModelPigHappyPigFarm\P023_AeroMechaPig"


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def seg01(f, f0, f1):
    if f <= f0:
        return 0.0
    if f >= f1:
        return 1.0
    return smooth01((f - f0) / float(f1 - f0))


def eul_q(rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    return Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ').to_quaternion()


def axis_spin_q(axis_vec, turns, u):
    """Continuous multi-turn quaternion around axis_vec where turns is an EVEN integer (e.g. 2 -> 720 deg)
    so q(u=0) == +q(u=1) with identical sign (+1,0,0,0) for zero loop pop!
    """
    ang = turns * 2.0 * math.pi * u
    ax = axis_vec.normalized()
    s = math.sin(ang * 0.5)
    c = math.cos(ang * 0.5)
    return Quaternion((c, ax.x * s, ax.y * s, ax.z * s))


def run():
    blend_path = os.path.join(PROJ_DIR, "P023_AeroMechaPig.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    with open(os.path.join(PROJ_DIR, "P023_SolvedJetPose.json"), "r", encoding="utf-8") as fp:
        jet_data = json.load(fp)

    rig = bpy.data.objects["P023_Rig"]
    scene = bpy.context.scene
    scene.render.fps = 30

    # Clear temporary preview actions & existing NLA tracks
    if rig.animation_data:
        rig.animation_data.action = None
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)

    if not rig.animation_data:
        rig.animation_data_create()

    bone_names = [pb.name for pb in rig.pose.bones]
    jet_loc = {b: Vector(jet_data[b]["loc"]) for b in bone_names}
    jet_quat = {}
    for b in bone_names:
        q = Quaternion(jet_data[b]["quat"]).normalized()
        if q.w < 0.0:
            q.negate()
        jet_quat[b] = q

    # Pre-check bone local axes vs world axes so additive offsets in bone-local basis behave intuitively!
    # Wait: computing poses via world/rest-aligned delta R_world around bone rest head is 100% immune to bone roll/orientation!
    rest_mats = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    rest_inv  = {b.name: b.matrix_local.inverted() for b in rig.data.bones}
    # Linear 3x3 conversion: world delta rotation/translation -> bone local basis!
    rest_rot3 = {b.name: b.matrix_local.to_3x3() for b in rig.data.bones}
    rest_rot3_inv = {b.name: b.matrix_local.to_3x3().inverted() for b in rig.data.bones}

    def world_delta_to_basis(bname, d_loc_world, d_eul_world_deg):
        """Convert a world-space translation (dx, dy, dz) and Euler rotation (rx, ry, rz deg around world X,Y,Z at bone head)
        into exact bone-local (location, rotation_quaternion) relative to rest!
        """
        R3_inv = rest_rot3_inv[bname]
        R3 = rest_rot3[bname]
        loc_b = R3_inv @ Vector(d_loc_world)
        Rw = Euler([math.radians(a) for a in d_eul_world_deg], 'XYZ').to_matrix()
        Rb = (R3_inv @ Rw @ R3).to_quaternion().normalized()
        return loc_b, Rb

    def compose_on_base(bname, base_loc, base_q, d_loc_world=(0, 0, 0), d_eul_world_deg=(0, 0, 0)):
        dl, dq = world_delta_to_basis(bname, d_loc_world, d_eul_world_deg)
        return base_loc + dl, (dq @ base_q).normalized()

    ZERO_V = Vector((0.0, 0.0, 0.0))
    IDENT_Q = Quaternion((1.0, 0.0, 0.0, 0.0))

    def new_pose_dict(mode="pig"):
        if mode == "jet":
            return {b: [jet_loc[b].copy(), jet_quat[b].copy()] for b in bone_names}
        return {b: [ZERO_V.copy(), IDENT_Q.copy()] for b in bone_names}

    def add_world_offset(pose_d, bname, d_loc=(0.0, 0.0, 0.0), d_rot=(0.0, 0.0, 0.0)):
        bl, bq = pose_d[bname]
        nl, nq = compose_on_base(bname, bl, bq, d_loc, d_rot)
        pose_d[bname][0] = nl
        pose_d[bname][1] = nq

    def lerp_from_pig_to_jet(pose_d, bname, alpha):
        a = max(0.0, min(1.0, alpha))
        pose_d[bname][0] = ZERO_V.lerp(jet_loc[bname], a)
        pose_d[bname][1] = IDENT_Q.slerp(jet_quat[bname], a)

    def spin_turbine_local(pose_d, turns, u):
        # Bone local Y is along bone head->tail (aligned with Engine intake axis!)
        q_spin = axis_spin_q(Vector((0.0, 1.0, 0.0)), turns, u)
        for side in ("L", "R"):
            b = f"Turbine_{side}"
            pose_d[b][1] = pose_d[b][1] @ q_spin

    # Helper: compensate grounded legs when BodyCore shifts by dz (dz <= 0) so hooves stay cleanly on Z = 0!
    def apply_grounded_stance_bob(pose_d, dz):
        add_world_offset(pose_d, "BodyCore", d_loc=(0.0, 0.0, dz))
        # Subtle knee flex when dz < 0 while translating LegUpper up by -dz so hooves remain exact Z=0.000!
        knee_deg = max(0.0, -dz * 55.0)
        for tag, is_f in (("FL", True), ("FR", True), ("BL", False), ("BR", False)):
            s_dir = 1.0 if is_f else -1.0
            add_world_offset(pose_d, f"LegUpper_{tag}", d_loc=(0.0, 0.0, -dz), d_rot=(s_dir * knee_deg * 0.5, 0.0, 0.0))
            add_world_offset(pose_d, f"LegLower_{tag}", d_rot=(-s_dir * knee_deg, 0.0, 0.0))
            add_world_offset(pose_d, f"Hoof_{tag}",     d_rot=(s_dir * knee_deg * 0.5, 0.0, 0.0))

    # Helper: quadruped gait leg cycle for phase p in [0, 1)
    def apply_quad_leg_gait(pose_d, tag, phase, swing_deg, lift_z):
        ang = 2.0 * math.pi * phase
        # Forward (-Y) swing corresponds to negative X rotation (since limb hangs in -Z: Rx(-a) moves -Z toward -Y!)
        hip_rx = -swing_deg * math.sin(ang)
        lift = max(0.0, math.sin(ang + math.pi * 0.5))  # >0 during forward swing!
        knee_rx = lift_z * 95.0 * lift
        hoof_rx = -(hip_rx * 0.65 + knee_rx * 0.55)
        add_world_offset(pose_d, f"LegUpper_{tag}", d_loc=(0.0, 0.0, lift * lift_z * 0.35), d_rot=(hip_rx, 0.0, 0.0))
        add_world_offset(pose_d, f"LegLower_{tag}", d_rot=(knee_rx, 0.0, 0.0))
        add_world_offset(pose_d, f"Hoof_{tag}",     d_rot=(hoof_rx, 0.0, 0.0))

    # ==========================================================================
    # DEFINE ALL 15 PROCEDURAL / CHOREOGRAPHED ACTION EVALUATORS
    # ==========================================================================
    def eval_01_Idle(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("pig")
        dz = -0.022 * (0.5 - 0.5 * math.cos(w))
        apply_grounded_stance_bob(p, dz)
        add_world_offset(p, "Head",  d_rot=(3.2 * math.sin(w), 2.5 * math.sin(w), 4.0 * math.sin(w)))
        add_world_offset(p, "Snout", d_loc=(0.0, -0.012 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "Ear_L", d_rot=(6.0 * math.sin(w), -5.0 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "Ear_R", d_rot=(-6.0 * math.sin(w), 5.0 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "Wing_L", d_rot=(0.0, -2.5 * (0.5 - 0.5 * math.cos(w)), 0.0))
        add_world_offset(p, "Wing_R", d_rot=(0.0,  2.5 * (0.5 - 0.5 * math.cos(w)), 0.0))
        add_world_offset(p, "TailAssembly", d_rot=(3.5 * math.sin(w), 0.0, 5.0 * math.sin(w)))
        spin_turbine_local(p, 2, u)
        return p

    def eval_02_Walk(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("pig")
        bob = 0.032 * (0.5 - 0.5 * math.cos(2.0 * w))
        add_world_offset(p, "BodyCore", d_loc=(0.020 * math.sin(w), 0.0, bob), d_rot=(1.8 * math.sin(2.0 * w), 2.8 * math.sin(w), 2.2 * math.cos(w)))
        add_world_offset(p, "Head",     d_rot=(-3.0 * math.sin(2.0 * w), -2.0 * math.sin(w), -2.0 * math.cos(w)))
        add_world_offset(p, "Ear_L",    d_rot=(7.0 * math.sin(2.0 * w), -4.0 * math.sin(w), 0.0))
        add_world_offset(p, "Ear_R",    d_rot=(7.0 * math.sin(2.0 * w),  4.0 * math.sin(w), 0.0))
        add_world_offset(p, "Wing_L",   d_rot=(2.5 * math.sin(2.0 * w), -2.5 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "Wing_R",   d_rot=(2.5 * math.sin(2.0 * w),  2.5 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "TailAssembly", d_rot=(4.0 * math.sin(2.0 * w), 0.0, 8.0 * math.sin(w)))
        apply_quad_leg_gait(p, "FL", (u + 0.00) % 1.0, 24.0, 0.14)
        apply_quad_leg_gait(p, "BR", (u + 0.08) % 1.0, 24.0, 0.14)
        apply_quad_leg_gait(p, "FR", (u + 0.50) % 1.0, 24.0, 0.14)
        apply_quad_leg_gait(p, "BL", (u + 0.58) % 1.0, 24.0, 0.14)
        spin_turbine_local(p, 2, u)
        return p

    def eval_03_Run(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("pig")
        heave = 0.075 * (0.5 - 0.5 * math.cos(w))
        pitch = 6.5 * math.sin(w)
        add_world_offset(p, "BodyCore", d_loc=(0.0, 0.0, heave), d_rot=(pitch, 1.5 * math.sin(w), 0.0))
        add_world_offset(p, "Head",     d_rot=(-pitch * 0.7 - 3.5, 0.0, 0.0))
        add_world_offset(p, "Ear_L",    d_rot=(-10.0 - 6.0 * math.sin(w), 0.0, 0.0))
        add_world_offset(p, "Ear_R",    d_rot=(-10.0 - 6.0 * math.sin(w), 0.0, 0.0))
        add_world_offset(p, "Wing_L",   d_rot=(4.0 * math.sin(w), -6.0, 0.0))
        add_world_offset(p, "Wing_R",   d_rot=(4.0 * math.sin(w),  6.0, 0.0))
        add_world_offset(p, "Engine_L", d_rot=(-3.0, 0.0, 0.0))
        add_world_offset(p, "Engine_R", d_rot=(-3.0, 0.0, 0.0))
        add_world_offset(p, "TailAssembly", d_rot=(-8.0 * math.sin(w), 0.0, 0.0))
        # Rotary gallop phase
        apply_quad_leg_gait(p, "FL", (u + 0.00) % 1.0, 36.0, 0.22)
        apply_quad_leg_gait(p, "FR", (u + 0.14) % 1.0, 36.0, 0.22)
        apply_quad_leg_gait(p, "BL", (u + 0.52) % 1.0, 38.0, 0.22)
        apply_quad_leg_gait(p, "BR", (u + 0.66) % 1.0, 38.0, 0.22)
        spin_turbine_local(p, 2, u)
        return p

    def eval_04_Eat(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        p = new_pose_dict("pig")
        env = seg01(f, 1, 16) * (1.0 - seg01(f, 60, f_end))
        chomp = math.sin(2.0 * math.pi * 4.0 * u) * env
        add_world_offset(p, "BodyCore", d_loc=(0.0, -0.04 * env, -0.09 * env), d_rot=(-10.0 * env, 0.0, 0.0))
        for tag in ("FL", "FR"):
            add_world_offset(p, f"LegUpper_{tag}", d_loc=(0.0, 0.0, 0.09 * env), d_rot=(18.0 * env, 0.0, 0.0))
            add_world_offset(p, f"LegLower_{tag}", d_rot=(-28.0 * env, 0.0, 0.0))
            add_world_offset(p, f"Hoof_{tag}",     d_rot=(20.0 * env, 0.0, 0.0))
        for tag in ("BL", "BR"):
            add_world_offset(p, f"LegUpper_{tag}", d_loc=(0.0, 0.0, 0.06 * env), d_rot=(10.0 * env, 0.0, 0.0))
        add_world_offset(p, "Head",  d_rot=(-22.0 * env + 5.5 * chomp, 0.0, 3.0 * math.sin(2.0 * math.pi * 2.0 * u) * env))
        add_world_offset(p, "Snout", d_loc=(0.0, -0.025 * abs(chomp), 0.015 * chomp))
        add_world_offset(p, "Ear_L", d_rot=(10.0 * env + 6.0 * chomp, 0.0, 0.0))
        add_world_offset(p, "Ear_R", d_rot=(10.0 * env - 6.0 * chomp, 0.0, 0.0))
        add_world_offset(p, "TailAssembly", d_rot=(6.0 * env, 0.0, 12.0 * math.sin(2.0 * math.pi * 3.0 * u) * env))
        spin_turbine_local(p, 2, u)
        return p

    def eval_05_Drink(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        p = new_pose_dict("pig")
        dip = seg01(f, 4, 17) * (1.0 - seg01(f, 50, 62))
        swallow = seg01(f, 52, 60) * (1.0 - seg01(f, 62, 71))
        lap = math.sin(2.0 * math.pi * 5.0 * u) * dip
        add_world_offset(p, "BodyCore", d_loc=(0.0, -0.03 * dip, -0.08 * dip), d_rot=(-9.0 * dip + 5.0 * swallow, 0.0, 0.0))
        for tag in ("FL", "FR"):
            add_world_offset(p, f"LegUpper_{tag}", d_loc=(0.0, 0.0, 0.08 * dip), d_rot=(16.0 * dip, 0.0, 0.0))
            add_world_offset(p, f"LegLower_{tag}", d_rot=(-24.0 * dip, 0.0, 0.0))
            add_world_offset(p, f"Hoof_{tag}",     d_rot=(17.0 * dip, 0.0, 0.0))
        add_world_offset(p, "Head",  d_rot=(-24.0 * dip + 12.0 * swallow + 3.0 * lap, 0.0, 0.0))
        add_world_offset(p, "Snout", d_loc=(0.0, -0.022 * (0.5 + 0.5 * lap) * dip, -0.015 * lap))
        add_world_offset(p, "Ear_L", d_rot=(8.0 * dip, -4.0 * swallow, 0.0))
        add_world_offset(p, "Ear_R", d_rot=(8.0 * dip,  4.0 * swallow, 0.0))
        spin_turbine_local(p, 2, u)
        return p

    def eval_06_Bathing(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("pig")
        apply_grounded_stance_bob(p, -0.04 * (0.5 - 0.5 * math.cos(2.0 * w)))
        add_world_offset(p, "BodyCore", d_loc=(0.04 * math.sin(w), 0.0, 0.0), d_rot=(0.0, 8.5 * math.sin(2.0 * w), 5.0 * math.sin(w)))
        add_world_offset(p, "Head",     d_rot=(6.0 * math.sin(2.0 * w), -10.0 * math.sin(2.0 * w), 6.0 * math.cos(w)))
        add_world_offset(p, "Ear_L",    d_rot=(8.0 * math.sin(2.0 * w), -14.0 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "Ear_R",    d_rot=(-8.0 * math.sin(2.0 * w), 14.0 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        # Wings flutter slightly open to splash happily!
        add_world_offset(p, "Wing_L",   d_rot=(0.0, -14.0 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "Wing_R",   d_rot=(0.0,  14.0 * (0.5 - 0.5 * math.cos(2.0 * w)), 0.0))
        add_world_offset(p, "TailAssembly", d_rot=(0.0, 0.0, 14.0 * math.sin(2.0 * w)))
        spin_turbine_local(p, 2, u)
        return p

    def eval_07_BodyShake(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        p = new_pose_dict("pig")
        env = seg01(f, 6, 15) * (1.0 - seg01(f, 46, 58))
        freq = 2.0 * math.pi * 6.0 * u
        apply_grounded_stance_bob(p, -0.05 * env)
        add_world_offset(p, "Head",     d_rot=(0.0, 22.0 * math.sin(freq) * env, 8.0 * math.cos(freq) * env))
        add_world_offset(p, "Ear_L",    d_rot=(0.0, 28.0 * math.sin(freq - 0.4) * env, 0.0))
        add_world_offset(p, "Ear_R",    d_rot=(0.0, 28.0 * math.sin(freq - 0.4) * env, 0.0))
        add_world_offset(p, "BodyCore", d_rot=(0.0, 14.0 * math.sin(freq - 0.8) * env, 4.0 * math.sin(freq - 0.8) * env))
        add_world_offset(p, "Wing_L",   d_rot=(0.0, -18.0 * abs(math.sin(freq - 1.1)) * env, 0.0))
        add_world_offset(p, "Wing_R",   d_rot=(0.0,  18.0 * abs(math.sin(freq - 1.1)) * env, 0.0))
        add_world_offset(p, "Engine_L", d_rot=(0.0,  8.0 * math.sin(freq - 1.0) * env, 0.0))
        add_world_offset(p, "Engine_R", d_rot=(0.0,  8.0 * math.sin(freq - 1.0) * env, 0.0))
        add_world_offset(p, "TailAssembly", d_rot=(0.0, 18.0 * math.sin(freq - 1.5) * env, 14.0 * math.cos(freq - 1.5) * env))
        spin_turbine_local(p, 2, u)
        return p

    def eval_08_Sleep(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("pig")
        breath = 0.018 * math.sin(w)
        # Resting loaf posture: BodyCore rests low (-0.34m) while legs fold neatly horizontal along the ground (Z >= 0.00!)
        add_world_offset(p, "BodyCore", d_loc=(0.0, 0.0, -0.34 + breath), d_rot=(2.0 * math.sin(w), 2.5, 0.0))
        for tag, is_f in (("FL", True), ("FR", True), ("BL", False), ("BR", False)):
            sd = -1.0 if is_f else 1.0
            add_world_offset(p, f"LegUpper_{tag}", d_loc=(0.0, 0.0, 0.14 - breath), d_rot=(sd * 68.0, 0.0, 0.0))
            add_world_offset(p, f"LegLower_{tag}", d_rot=(-sd * 110.0, 0.0, 0.0))
            add_world_offset(p, f"Hoof_{tag}",     d_rot=(sd * 42.0, 0.0, 0.0))
        add_world_offset(p, "Head",   d_rot=(-14.0 + 2.5 * math.sin(w), 5.0, 0.0))
        add_world_offset(p, "Ear_L",  d_rot=(-18.0, 12.0, 0.0))
        add_world_offset(p, "Ear_R",  d_rot=(-18.0, -12.0, 0.0))
        add_world_offset(p, "Wing_L", d_rot=(-4.0, 6.0, 0.0))
        add_world_offset(p, "Wing_R", d_rot=(-4.0, -6.0, 0.0))
        return p

    def eval_09_HappyJump(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        p = new_pose_dict("pig")
        if f <= 14:
            # Anticipation crouch
            c = seg01(f, 1, 14)
            apply_grounded_stance_bob(p, -0.15 * c)
            add_world_offset(p, "Head", d_rot=(-8.0 * c, 0.0, 0.0))
        elif f <= 42:
            # Joyful airborne arc!
            t = (f - 14.0) / 28.0
            arc = math.sin(math.pi * t)
            crouch_blend = (1.0 - seg01(f, 14, 19)) * (-0.15) + seg01(f, 37, 42) * (-0.12)
            add_world_offset(p, "BodyCore", d_loc=(0.0, 0.0, 0.56 * arc + crouch_blend), d_rot=(14.0 * math.sin(math.pi * t * 2.0) * 0.6, 0.0, 0.0))
            add_world_offset(p, "Head",   d_rot=(14.0 * arc, 0.0, 6.0 * math.sin(2.0 * math.pi * t)))
            add_world_offset(p, "Ear_L",  d_rot=(16.0 * arc, -14.0 * arc, 0.0))
            add_world_offset(p, "Ear_R",  d_rot=(16.0 * arc,  14.0 * arc, 0.0))
            add_world_offset(p, "Wing_L", d_rot=(8.0 * arc, -26.0 * arc, -10.0 * arc))
            add_world_offset(p, "Wing_R", d_rot=(8.0 * arc,  26.0 * arc,  10.0 * arc))
            for tag, is_f in (("FL", True), ("FR", True), ("BL", False), ("BR", False)):
                sd = -1.0 if is_f else 1.0
                add_world_offset(p, f"LegUpper_{tag}", d_rot=(sd * 32.0 * arc, 0.0, 0.0))
                add_world_offset(p, f"LegLower_{tag}", d_rot=(-sd * 48.0 * arc, 0.0, 0.0))
        else:
            # Cushioned landing & proud settle!
            rec = 1.0 - seg01(f, 42, f_end)
            apply_grounded_stance_bob(p, -0.12 * rec)
            add_world_offset(p, "Head", d_rot=(-5.0 * rec, 0.0, 0.0))
        spin_turbine_local(p, 2, u)
        return p

    def eval_10_TransformToJet(f, f_end):
        """Exact 4.0s (f1..121) 5-stage Pig -> Jet mechanical transformation (Section 8)."""
        u = (f - 1.0) / (f_end - 1.0)
        p = new_pose_dict("pig")

        # Stage 1 (0.0-0.5s, f1..15): Brace stance & activate core
        brace = seg01(f, 1, 10) * (1.0 - seg01(f, 15, 36))
        if brace > 0.0:
            apply_grounded_stance_bob(p, -0.09 * brace)

        # Stage 2 (0.5-1.2s, f15..36): Armor plates unlock outward & wings begin unfolding
        ap_lock = seg01(f, 18, 96)
        ap_open = math.sin(math.pi * seg01(f, 15, 96))  # outward clearance arc while legs retract!

        # Stage 3 (1.2-2.0s, f36..60): Pig head compresses into fuselage, NoseAssembly & Cockpit lock into jet nose!
        a_head = seg01(f, 34, 58)
        a_nose = seg01(f, 32, 62)
        a_cock = seg01(f, 34, 62)
        a_ears = seg01(f, 38, 66)

        # Stage 4 (2.0-3.0s, f60..90): Body lifts to hover, all 4 legs fold into fuselage, engines & tail rotate to flight config!
        a_body = seg01(f, 52, 88)
        a_legs = seg01(f, 58, 90)
        a_eng  = seg01(f, 58, 92)
        a_tail = seg01(f, 56, 90)

        # Stage 5 (3.0-4.0s, f90..121): Wings & WingFolds extend 100%, panels lock flush, thrusters & flaps finalize!
        a_wing = 0.45 * seg01(f, 16, 38) + 0.55 * seg01(f, 84, 114)
        a_fold = seg01(f, 86, 116)

        # Apply exact slerp/lerp for every transforming bone!
        if a_body > 0.0:
            lerp_from_pig_to_jet(p, "BodyCore", a_body)
        for b in ("Head", "Snout"):
            lerp_from_pig_to_jet(p, b, a_head)
        for b in ("Ear_L", "Ear_R"):
            lerp_from_pig_to_jet(p, b, a_ears)

        lerp_from_pig_to_jet(p, "NoseAssembly", a_nose)
        # Subtle downward clearance arc during mid-swing so NoseAssembly clears chest smoothly
        nose_arc = math.sin(math.pi * a_nose)
        if nose_arc > 1e-4:
            add_world_offset(p, "NoseAssembly", d_loc=(0.0, -0.18 * nose_arc, -0.10 * nose_arc))

        lerp_from_pig_to_jet(p, "Cockpit", a_cock)
        cock_arc = math.sin(math.pi * a_cock)
        if cock_arc > 1e-4:
            add_world_offset(p, "Cockpit", d_loc=(0.0, 0.0, 0.14 * cock_arc))

        for side, s in (("L", -1.0), ("R", 1.0)):
            lerp_from_pig_to_jet(p, f"ArmorPanel_{side}", ap_lock)
            if ap_open > 1e-4:
                add_world_offset(p, f"ArmorPanel_{side}", d_loc=(s * 0.14 * ap_open, 0.0, 0.0), d_rot=(0.0, -s * 12.0 * ap_open, 0.0))

            lerp_from_pig_to_jet(p, f"Engine_{side}", a_eng)
            lerp_from_pig_to_jet(p, f"Wing_{side}", a_wing)
            lerp_from_pig_to_jet(p, f"WingFold_{side}", a_fold)

            # Crisp pre-flight flap check in Stage 5 (f104..118), returning to 0 at f121!
            flap_chk = math.sin(2.0 * math.pi * seg01(f, 104, 118)) * (1.0 if 104 < f < 118 else 0.0)
            if abs(flap_chk) > 1e-4:
                add_world_offset(p, f"WingFlap_{side}", d_rot=(14.0 * flap_chk, 0.0, 0.0))

        lerp_from_pig_to_jet(p, "TailAssembly", a_tail)
        lerp_from_pig_to_jet(p, "TailFin_L", a_tail)
        lerp_from_pig_to_jet(p, "TailFin_R", a_tail)

        for tag in ("FL", "FR", "BL", "BR"):
            for part in ("LegUpper", "LegLower", "Hoof"):
                b = f"{part}_{tag}"
                if a_legs > 0.0:
                    lerp_from_pig_to_jet(p, b, a_legs)

        # Accelerating turbine spin (4 full turns across 4s, exact +1 quat at f121!)
        spin_turbine_local(p, 4, u * u)
        return p

    def eval_11_JetIdle(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("jet")
        add_world_offset(p, "BodyCore", d_loc=(0.0, 0.0, 0.045 * math.sin(w)), d_rot=(1.4 * math.sin(w), 2.4 * math.sin(w), 0.0))
        add_world_offset(p, "WingFlap_L", d_rot=(6.0 * math.sin(w), 0.0, 0.0))
        add_world_offset(p, "WingFlap_R", d_rot=(-6.0 * math.sin(w), 0.0, 0.0))
        add_world_offset(p, "TailFin_L",  d_rot=(0.0, 0.0, 2.5 * math.sin(w)))
        add_world_offset(p, "TailFin_R",  d_rot=(0.0, 0.0, 2.5 * math.sin(w)))
        spin_turbine_local(p, 2, u)
        return p

    def eval_12_JetFly(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("jet")
        bank = 11.0 * math.sin(w)
        bob = 0.055 * math.sin(2.0 * w)
        pitch = -2.2 * (0.5 - 0.5 * math.cos(w))
        add_world_offset(p, "BodyCore", d_loc=(0.08 * math.sin(w), 0.0, bob), d_rot=(pitch, bank, -3.5 * math.sin(w)))
        # Coordinated aileron & rudder deflections!
        add_world_offset(p, "WingFlap_L", d_rot=(11.0 * math.cos(w), 0.0, 0.0))
        add_world_offset(p, "WingFlap_R", d_rot=(-11.0 * math.cos(w), 0.0, 0.0))
        add_world_offset(p, "TailFin_L",  d_rot=(0.0, 0.0, -5.0 * math.cos(w)))
        add_world_offset(p, "TailFin_R",  d_rot=(0.0, 0.0, -5.0 * math.cos(w)))
        spin_turbine_local(p, 2, u)
        return p

    def eval_13_JetBoost(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        w = 2.0 * math.pi * u
        p = new_pose_dict("jet")
        # High-speed swept-wing boost configuration (smoothly ramped on/off if blended, or constant periodic loop around swept boost!)
        pulse = 0.5 - 0.5 * math.cos(w)
        vib = 0.015 * math.sin(4.0 * w)
        add_world_offset(p, "BodyCore",   d_loc=(0.0, -0.06 * pulse, vib), d_rot=(-3.8 * pulse, 2.5 * math.sin(2.0 * w), 0.0))
        add_world_offset(p, "WingFold_L", d_rot=(0.0, 0.0, -14.0 * pulse))
        add_world_offset(p, "WingFold_R", d_rot=(0.0, 0.0,  14.0 * pulse))
        add_world_offset(p, "WingFlap_L", d_rot=(-5.0 * pulse, 0.0, 0.0))
        add_world_offset(p, "WingFlap_R", d_rot=(-5.0 * pulse, 0.0, 0.0))
        add_world_offset(p, "Engine_L",   d_loc=(0.0, -0.02 * pulse, 0.0))
        add_world_offset(p, "Engine_R",   d_loc=(0.0, -0.02 * pulse, 0.0))
        spin_turbine_local(p, 4, u)
        return p

    def eval_14_TransformToPig(f, f_end):
        """Exact 4.0s (f1..121) 5-stage Jet -> Pig mechanical transformation (Section 8)."""
        u = (f - 1.0) / (f_end - 1.0)
        p = new_pose_dict("pig")

        # Alpha = 1.0 means JetMode, Alpha = 0.0 means PigMode!
        # Stage 1 (0.0-0.5s, f1..15): Reduce engine thrust & pitch up slightly to prep
        flare = math.sin(math.pi * seg01(f, 1, 32))

        # Stage 2 (0.5-1.5s, f15..45): Wings split, rotate and fold into armored back structures
        a_fold = 1.0 - seg01(f, 15, 42)
        a_wing = 1.0 - (0.70 * seg01(f, 18, 45) + 0.30 * seg01(f, 75, 102))
        a_tail = 1.0 - seg01(f, 20, 50)

        # Stage 3 (1.5-2.5s, f45..75): Fuselage unfolds, 4 mechanical legs deploy, pig head emerges!
        a_cock = 1.0 - seg01(f, 44, 74)
        a_nose = 1.0 - seg01(f, 44, 76)
        a_head = 1.0 - seg01(f, 48, 76)
        a_ears = 1.0 - seg01(f, 48, 78)
        a_legs = 1.0 - seg01(f, 46, 86)

        # Stage 4 (2.5-3.5s, f75..105): Engines & armor panels rotate into pig config; Body descends to ground!
        a_eng  = 1.0 - seg01(f, 72, 104)
        a_ap   = 1.0 - seg01(f, 74, 106)
        a_body = 1.0 - seg01(f, 55, 98)
        ap_open = math.sin(math.pi * seg01(f, 42, 106))

        # Stage 5 (3.5-4.0s, f105..121): Grounded impact cushion & crisp mechanical armor lock into PigMode!
        land_cush = math.sin(math.pi * seg01(f, 94, 118)) * (1.0 if 94 < f < 118 else 0.0)

        lerp_from_pig_to_jet(p, "BodyCore", a_body)
        if flare > 1e-4:
            add_world_offset(p, "BodyCore", d_rot=(6.5 * flare, 0.0, 0.0))
        if land_cush > 1e-4 and a_legs <= 1e-4:
            apply_grounded_stance_bob(p, -0.09 * land_cush)

        for b in ("Head", "Snout"):
            lerp_from_pig_to_jet(p, b, a_head)
        for b in ("Ear_L", "Ear_R"):
            lerp_from_pig_to_jet(p, b, a_ears)

        lerp_from_pig_to_jet(p, "NoseAssembly", a_nose)
        nose_arc = math.sin(math.pi * a_nose)
        if nose_arc > 1e-4:
            add_world_offset(p, "NoseAssembly", d_loc=(0.0, -0.18 * nose_arc, -0.10 * nose_arc))

        lerp_from_pig_to_jet(p, "Cockpit", a_cock)
        cock_arc = math.sin(math.pi * a_cock)
        if cock_arc > 1e-4:
            add_world_offset(p, "Cockpit", d_loc=(0.0, 0.0, 0.14 * cock_arc))

        for side, s in (("L", -1.0), ("R", 1.0)):
            lerp_from_pig_to_jet(p, f"ArmorPanel_{side}", a_ap)
            if ap_open > 1e-4:
                add_world_offset(p, f"ArmorPanel_{side}", d_loc=(s * 0.14 * ap_open, 0.0, 0.0), d_rot=(0.0, -s * 12.0 * ap_open, 0.0))

            lerp_from_pig_to_jet(p, f"Engine_{side}", a_eng)
            lerp_from_pig_to_jet(p, f"Wing_{side}", a_wing)
            lerp_from_pig_to_jet(p, f"WingFold_{side}", a_fold)
            if flare > 1e-4:
                add_world_offset(p, f"WingFlap_{side}", d_rot=(18.0 * flare, 0.0, 0.0))

        lerp_from_pig_to_jet(p, "TailAssembly", a_tail)
        lerp_from_pig_to_jet(p, "TailFin_L", a_tail)
        lerp_from_pig_to_jet(p, "TailFin_R", a_tail)

        for tag in ("FL", "FR", "BL", "BR"):
            for part in ("LegUpper", "LegLower", "Hoof"):
                b = f"{part}_{tag}"
                if a_legs > 0.0:
                    lerp_from_pig_to_jet(p, b, a_legs)

        # Decelerating turbine spin (2 turns easing cleanly to stop at f121!)
        ease_out = 1.0 - (1.0 - u) * (1.0 - u)
        spin_turbine_local(p, 2, ease_out)
        return p

    def eval_15_JetLanding(f, f_end):
        u = (f - 1.0) / (f_end - 1.0)
        p = new_pose_dict("jet")
        flare = math.sin(math.pi * seg01(f, 1, 45))
        gear  = seg01(f, 12, 46)
        desc  = seg01(f, 18, 56)
        add_world_offset(p, "BodyCore",    d_loc=(0.0, 0.0, -0.18 * desc), d_rot=(7.5 * flare, 0.0, 0.0))
        add_world_offset(p, "LandingGear", d_loc=(0.0, 0.0, -0.34 * gear))
        add_world_offset(p, "WingFlap_L",  d_rot=(22.0 * gear, 0.0, 0.0))
        add_world_offset(p, "WingFlap_R",  d_rot=(22.0 * gear, 0.0, 0.0))
        spin_turbine_local(p, 2, 1.0 - (1.0 - u) * (1.0 - u))
        return p

    ACTION_SPECS = [
        ("01_Idle",           61,  True,  eval_01_Idle),
        ("02_Walk",           31,  True,  eval_02_Walk),
        ("03_Run",            25,  True,  eval_03_Run),
        ("04_Eat",            75,  True,  eval_04_Eat),
        ("05_Drink",          75,  True,  eval_05_Drink),
        ("06_Bathing",        61,  True,  eval_06_Bathing),
        ("07_BodyShake",      61,  False, eval_07_BodyShake),
        ("08_Sleep",          75,  True,  eval_08_Sleep),
        ("09_HappyJump",      61,  False, eval_09_HappyJump),
        ("10_TransformToJet", 121, False, eval_10_TransformToJet),
        ("11_JetIdle",        61,  True,  eval_11_JetIdle),
        ("12_JetFly",         61,  True,  eval_12_JetFly),
        ("13_JetBoost",       61,  True,  eval_13_JetBoost),
        ("14_TransformToPig", 121, False, eval_14_TransformToPig),
        ("15_JetLanding",     61,  False, eval_15_JetLanding),
    ]

    summary = []
    # Also export compact baked keyframe table JSON so Roblox Studio AnimSaves KeyframeSequences get 100% exact frames!
    roblox_clip_export = {}

    for act_name, f_end, is_loop, eval_fn in ACTION_SPECS:
        act = bpy.data.actions.new(name=act_name)
        act.use_fake_user = True
        act.frame_range = (1.0, float(f_end))
        act.use_frame_range = True
        act.use_cyclic = is_loop

        rig.animation_data.action = act
        slot = act.slots.new(id_type='OBJECT', name=rig.name)
        rig.animation_data.action_slot = slot

        prev_q = {}
        # Bake every single integer frame 1..f_end into Blender Action F-Curves,
        # and store sampled frames (step=2 + exact endpoints & milestone frames) for compact Roblox KeyframeSequence!
        rb_frames = {}
        sample_set = set(range(1, f_end + 1, 2)) | {1, f_end, 15, 36, 45, 60, 75, 90, 105}
        sample_set = sorted(f for f in sample_set if 1 <= f <= f_end)

        for f in range(1, f_end + 1):
            pose_d = eval_fn(f, f_end)
            # Enforce exact mathematical loop closure on f == f_end for looped clips!
            if is_loop and f == f_end:
                pose_d = eval_fn(1, f_end)

            for bname in bone_names:
                loc, q = pose_d[bname]
                # Shortest-path quaternion hemisphere continuity (except on f_end of loop if f1 had +q, ensure smooth!)
                if bname in prev_q and not (is_loop and f == f_end):
                    if prev_q[bname].dot(q) < 0.0:
                        q = -q
                prev_q[bname] = q.copy()

                pb = rig.pose.bones[bname]
                pb.location = loc
                pb.rotation_quaternion = q
                pb.scale = (1.0, 1.0, 1.0)
                pb.keyframe_insert(data_path="location", frame=f)
                pb.keyframe_insert(data_path="rotation_quaternion", frame=f)

            if f in sample_set:
                t_sec = round((f - 1.0) / 30.0, 4)
                frame_bones = {}
                for bname in bone_names:
                    pb = rig.pose.bones[bname]
                    l = pb.location
                    q = pb.rotation_quaternion
                    # Only emit bones that differ from identity (or always emit on f=1 and f=f_end for clean pose lock!)
                    if f in (1, f_end) or l.length > 1e-5 or abs(1.0 - abs(q.w)) > 1e-5:
                        frame_bones[bname] = [
                            round(l.x, 5), round(l.y, 5), round(l.z, 5),
                            round(q.w, 5), round(q.x, 5), round(q.y, 5), round(q.z, 5),
                        ]
                rb_frames[str(t_sec)] = frame_bones

        roblox_clip_export[act_name] = {
            "duration": round((f_end - 1.0) / 30.0, 4),
            "loop": is_loop,
            "frames": rb_frames,
        }

        # Stash into a clean muted NLA track so GLB & multi-action tools see every single clip!
        tr = rig.animation_data.nla_tracks.new()
        tr.name = act_name
        st = tr.strips.new(name=act_name, start=1, action=act)
        st.action_slot = slot
        tr.mute = True

        summary.append({"action": act_name, "frames": [1, f_end], "duration_s": round((f_end - 1) / 30.0, 2), "loop": is_loop})

    # Leave 01_Idle active at frame 1 (clean grounded PigMode rest pose!) so QA & BaseMesh FBX export at exact rest!
    idle_act = bpy.data.actions["01_Idle"]
    rig.animation_data.action = None
    scene.frame_set(1)
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    # Save Roblox baked KeyframeSequence JSON
    rb_json_path = os.path.join(PROJ_DIR, "P023_RobloxBakedClips.json")
    with open(rb_json_path, "w", encoding="utf-8") as fp:
        json.dump(roblox_clip_export, fp, separators=(",", ":"))

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    return {"ok": True, "actions_count": len(summary), "actions": summary, "roblox_json": rb_json_path}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
