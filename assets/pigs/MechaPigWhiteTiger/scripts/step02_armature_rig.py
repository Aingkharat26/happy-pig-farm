"""Step 2: Unified Mechanical Armature (`ARM_MechaPigTiger`) tuned to exact target
side-profile proportions:
- TransformAmount = 0.0: Low, chubby, compact Robotic Pig (belly Z~0.24, back Z~0.76, short chunky legs, coiled upward spiral tail).
- TransformAmount = 0.5: Dynamic mid-transformation with hinged dorsal/flank shells lifting on struts, spine extending, telescopic chrome leg pistons extending, snout splitting.
- TransformAmount = 1.0: Low, crouched, athletic predatory Robotic White Tiger (arched shoulders Z~0.88, lowered head Z~0.74, forward-angled front legs with backward elbow, Z-bent rear haunches, bold C-hook looping tail Z~1.08).
"""
import math
import bpy
from mathutils import Vector

from step01_scene_materials import link_exclusively


def smooth_phase_expr(var: str, t0: float, t1: float) -> str:
    span = max(t1 - t0, 1e-4)
    return f"(0.5-0.5*cos(pi*max(0,min(1,({var}-{t0:.2f})/{span:.2f}))))"


def bell_phase_expr(var: str, t0: float, t_peak: float, t1: float) -> str:
    span = max(t1 - t0, 1e-4)
    return f"(sin(pi*max(0,min(1,({var}-{t0:.2f})/{span:.2f})))**1.2)"


def add_driver(
    id_block,
    data_path: str,
    index: int,
    expr: str,
    arm_obj,
    var_name: str = "t",
    prop_path: str = 'pose.bones["Root_CTRL"]["TransformAmount"]',
):
    fcurve = id_block.driver_add(data_path, index) if index >= 0 else id_block.driver_add(data_path)
    drv = fcurve.driver
    drv.type = "SCRIPTED"
    for v in list(drv.variables):
        drv.variables.remove(v)
    var = drv.variables.new()
    var.name = var_name
    var.type = "SINGLE_PROP"
    tgt = var.targets[0]
    tgt.id_type = "OBJECT"
    tgt.id = arm_obj
    tgt.data_path = prop_path
    drv.expression = expr
    return fcurve


def add_bone(eb, name, head, tail, parent=None, connect=False, roll=0.0, deform=False):
    b = eb.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.roll = roll
    if parent is not None:
        b.parent = eb[parent] if isinstance(parent, str) else parent
        b.use_connect = connect
    b.use_deform = deform
    return b


def build_armature():
    old = bpy.data.objects.get("ARM_MechaPigTiger")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_d = bpy.data.armatures.get("ARM_MechaPigTiger_Data")
    if old_d:
        bpy.data.armatures.remove(old_d)

    arm_data = bpy.data.armatures.new("ARM_MechaPigTiger_Data")
    arm_data.display_type = "OCTAHEDRAL"
    arm_data.show_names = False
    arm_obj = bpy.data.objects.new("ARM_MechaPigTiger", arm_data)
    arm_obj.show_in_front = True
    link_exclusively(arm_obj, "06_Armature")

    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    # ------------------------------------------------------------------
    # 1. MASTER ROOT & TRANSFORM CONTROL
    # ------------------------------------------------------------------
    add_bone(eb, "Root_CTRL", (0, 0.0, 0.0), (0, -0.35, 0.0))
    add_bone(eb, "Transform_CTRL", (0, 0.0, 1.32), (0, -0.22, 1.32), parent="Root_CTRL")

    # Body center sits LOW and compact in Pig form (Z = 0.48), rises smoothly into athletic Tiger crouch (Z = 0.68)!
    add_bone(eb, "MECH_Body", (0, 0.0, 0.48), (0, -0.22, 0.48), parent="Root_CTRL")
    add_bone(eb, "Body_CTRL", (0, 0.0, 0.48), (0, -0.26, 0.48), parent="MECH_Body")

    # ------------------------------------------------------------------
    # 2. EXTENDABLE 5-SEGMENT MECHANICAL SPINE (Spine_01 .. Spine_05)
    # ------------------------------------------------------------------
    add_bone(eb, "Spine_03", (0, 0.00, 0.49), (0, -0.14, 0.49), parent="Body_CTRL", deform=True)
    add_bone(eb, "Core_Housing", (0, 0.00, 0.49), (0, -0.12, 0.49), parent="Spine_03", deform=True)

    add_bone(eb, "MECH_Spine_02", (0, -0.15, 0.50), (0, -0.29, 0.50), parent="Spine_03")
    add_bone(eb, "Spine_02", (0, -0.15, 0.50), (0, -0.29, 0.50), parent="MECH_Spine_02", deform=True)
    add_bone(eb, "MECH_Spine_01", (0, -0.30, 0.51), (0, -0.44, 0.51), parent="Spine_02")
    add_bone(eb, "Spine_01", (0, -0.30, 0.51), (0, -0.44, 0.51), parent="MECH_Spine_01", deform=True)

    add_bone(eb, "MECH_Spine_04", (0, 0.15, 0.49), (0, 0.29, 0.49), parent="Spine_03")
    add_bone(eb, "Spine_04", (0, 0.15, 0.49), (0, 0.29, 0.49), parent="MECH_Spine_04", deform=True)
    add_bone(eb, "MECH_Spine_05", (0, 0.31, 0.48), (0, 0.45, 0.48), parent="Spine_04")
    add_bone(eb, "Spine_05", (0, 0.31, 0.48), (0, 0.45, 0.48), parent="MECH_Spine_05", deform=True)

    # Spine Hydraulic Pistons & Spinning Core Gears
    for side, sx in [("L", 0.14), ("R", -0.14)]:
        add_bone(eb, f"Piston_Spine_{side}_Base", (sx, 0.24, 0.47), (sx, 0.04, 0.47), parent="Spine_05", deform=True)
        add_bone(eb, f"Piston_Spine_{side}_Rod", (sx, -0.24, 0.47), (sx, -0.04, 0.47), parent="Spine_01", deform=True)
        add_bone(eb, f"Gear_Core_{side}", (sx * 1.15, 0.0, 0.49), (sx * 1.15 + (0.10 if sx > 0 else -0.10), 0.0, 0.49), parent="Spine_03", deform=True)

    # ------------------------------------------------------------------
    # 3. HEAD & FACIAL TRANSFORMATION MECHANISMS
    #    Pig head sits compactly merged into front shoulders; Tiger head stretches forward-low!
    # ------------------------------------------------------------------
    add_bone(eb, "MECH_Head", (0, -0.43, 0.54), (0, -0.68, 0.54), parent="Spine_01")
    add_bone(eb, "Head_CTRL", (0, -0.43, 0.54), (0, -0.70, 0.54), parent="MECH_Head", deform=True)

    add_bone(eb, "MECH_Snout_Left", (0.052, -0.69, 0.495), (0.052, -0.79, 0.495), parent="Head_CTRL")
    add_bone(eb, "Snout_Left", (0.052, -0.69, 0.495), (0.052, -0.79, 0.495), parent="MECH_Snout_Left", deform=True)
    add_bone(eb, "MECH_Snout_Right", (-0.052, -0.69, 0.495), (-0.052, -0.79, 0.495), parent="Head_CTRL")
    add_bone(eb, "Snout_Right", (-0.052, -0.69, 0.495), (-0.052, -0.79, 0.495), parent="MECH_Snout_Right", deform=True)

    add_bone(eb, "MECH_Tiger_Muzzle", (0.0, -0.56, 0.525), (0.0, -0.69, 0.525), parent="Head_CTRL", deform=True)
    add_bone(eb, "MECH_Head_Crown", (0.0, -0.50, 0.69), (0.0, -0.64, 0.69), parent="Head_CTRL", deform=True)

    add_bone(eb, "MECH_Jaw", (0.0, -0.53, 0.415), (0.0, -0.68, 0.405), parent="Head_CTRL")
    add_bone(eb, "Jaw_CTRL", (0.0, -0.53, 0.415), (0.0, -0.70, 0.405), parent="MECH_Jaw", deform=True)
    add_bone(eb, "MECH_Fangs_Upper", (0.0, -0.67, 0.505), (0.0, -0.67, 0.445), parent="MECH_Tiger_Muzzle", deform=True)
    add_bone(eb, "MECH_Fangs_Lower", (0.0, -0.66, 0.415), (0.0, -0.66, 0.475), parent="Jaw_CTRL", deform=True)

    for side, sx, ename in [("L", 1.0, "Left"), ("R", -1.0, "Right")]:
        add_bone(eb, f"MECH_Cheek_{side}", (sx * 0.155, -0.53, 0.495), (sx * 0.23, -0.59, 0.48), parent="Head_CTRL")
        add_bone(eb, f"Cheek_{side}", (sx * 0.155, -0.53, 0.495), (sx * 0.23, -0.59, 0.48), parent=f"MECH_Cheek_{side}", deform=True)

        add_bone(eb, f"MECH_Eye_Brow_{side}", (sx * 0.112, -0.63, 0.615), (sx * 0.135, -0.70, 0.605), parent="Head_CTRL", deform=True)
        add_bone(eb, f"Eye_Glow_{side}", (sx * 0.112, -0.63, 0.578), (sx * 0.112, -0.70, 0.578), parent="Head_CTRL", deform=True)

        add_bone(eb, f"MECH_Ear_{ename}", (sx * 0.165, -0.47, 0.69), (sx * 0.235, -0.49, 0.87), parent="Head_CTRL")
        add_bone(eb, f"Ear_{ename}", (sx * 0.165, -0.47, 0.69), (sx * 0.235, -0.49, 0.87), parent=f"MECH_Ear_{ename}", deform=True)

    # ------------------------------------------------------------------
    # 4. BODY ARMOR PANELS & CONCEALED TIGER STRIPE PLATES
    # ------------------------------------------------------------------
    add_bone(eb, "MECH_Armor_Back_Front", (0, -0.21, 0.72), (0, -0.37, 0.70), parent="Spine_02")
    add_bone(eb, "Armor_Back_Front", (0, -0.21, 0.72), (0, -0.37, 0.70), parent="MECH_Armor_Back_Front", deform=True)

    add_bone(eb, "MECH_Armor_Back_Mid", (0, 0.01, 0.74), (0, -0.13, 0.74), parent="Spine_03")
    add_bone(eb, "Armor_Back_Mid", (0, 0.01, 0.74), (0, -0.13, 0.74), parent="MECH_Armor_Back_Mid", deform=True)

    add_bone(eb, "MECH_Armor_Back_Rear", (0, 0.25, 0.72), (0, 0.41, 0.68), parent="Spine_04")
    add_bone(eb, "Armor_Back_Rear", (0, 0.25, 0.72), (0, 0.41, 0.68), parent="MECH_Armor_Back_Rear", deform=True)

    for side, sx in [("L", 1.0), ("R", -1.0)]:
        add_bone(eb, f"MECH_Armor_Flank_{side}", (sx * 0.24, 0.01, 0.49), (sx * 0.34, 0.01, 0.49), parent="Spine_03")
        add_bone(eb, f"Armor_Flank_{side}", (sx * 0.24, 0.01, 0.49), (sx * 0.34, 0.01, 0.49), parent=f"MECH_Armor_Flank_{side}", deform=True)
        add_bone(eb, f"MECH_Stripe_Flank_{side}", (sx * 0.20, 0.01, 0.54), (sx * 0.30, 0.01, 0.54), parent="Spine_03", deform=True)

    for idx, (sp, y_pos) in enumerate([("Spine_02", -0.17), ("Spine_03", 0.01), ("Spine_04", 0.20)], start=1):
        add_bone(eb, f"MECH_Stripe_Back_0{idx}", (0, y_pos, 0.66), (0, y_pos - 0.10, 0.66), parent=sp, deform=True)

    # ------------------------------------------------------------------
    # 5. FOUR ATHLETIC TELESCOPIC LEGS (TRUE 2-BONE IK + FELINE ANGLES!)
    #    - Front elbow bends BACKWARD (+Y pole) so forearm sweeps FORWARD at 40° in Tiger crouch!
    #    - Rear knee/hock bends cleanly with muscular forward-sweeping thigh and angled lower shin!
    # ------------------------------------------------------------------
    leg_specs = [
        # (tag, side, sx, parent_spine, sh_pos, knee_pos, ankle_pos, pole_pos, armor_prefix, leg_ctrl_name)
        ("FL", "L",  1.0, "Spine_01", ( 0.24, -0.24, 0.42), ( 0.25, -0.17, 0.23), ( 0.24, -0.26, 0.055), ( 0.26,  0.35, 0.28), "Shoulder", "Front_Leg_Left"),
        ("FR", "R", -1.0, "Spine_01", (-0.24, -0.24, 0.42), (-0.25, -0.17, 0.23), (-0.24, -0.26, 0.055), (-0.26,  0.35, 0.28), "Shoulder", "Front_Leg_Right"),
        ("BL", "L",  1.0, "Spine_05", ( 0.23,  0.31, 0.42), ( 0.24,  0.39, 0.23), ( 0.23,  0.30, 0.055), ( 0.25,  0.92, 0.28), "Hip",      "Rear_Leg_Left"),
        ("BR", "R", -1.0, "Spine_05", (-0.23,  0.31, 0.42), (-0.24,  0.39, 0.23), (-0.23,  0.30, 0.055), (-0.25,  0.92, 0.28), "Hip",      "Rear_Leg_Right"),
    ]

    for tag, side, sx, sp, sh, kn, an, pl, apref, leg_ctrl_name in leg_specs:
        sh_mech = f"MECH_{apref}_{tag}"
        sh_ctrl = f"{apref}_{tag}"
        add_bone(eb, sh_mech, sh, (sh[0] + sx * 0.10, sh[1], sh[2]), parent=sp)
        add_bone(eb, sh_ctrl, sh, (sh[0] + sx * 0.10, sh[1], sh[2]), parent=sh_mech, deform=True)

        add_bone(eb, f"Gear_{apref}_{tag}", sh, (sh[0] + sx * 0.12, sh[1], sh[2]), parent=sh_ctrl, deform=True)
        add_bone(eb, f"MECH_Armor_{apref}_{tag}", (sh[0] + sx * 0.04, sh[1], sh[2] + 0.04), (sh[0] + sx * 0.14, sh[1], sh[2] + 0.04), parent=sh_ctrl)
        add_bone(eb, f"Armor_{apref}_{tag}", (sh[0] + sx * 0.04, sh[1], sh[2] + 0.04), (sh[0] + sx * 0.14, sh[1], sh[2] + 0.04), parent=f"MECH_Armor_{apref}_{tag}", deform=True)

        # 2-Bone Stretchy IK Solver Chain
        add_bone(eb, f"IK_Upper_{tag}", sh, kn, parent=sh_ctrl, connect=False)
        add_bone(eb, f"IK_Lower_{tag}", kn, an, parent=f"IK_Upper_{tag}", connect=True)

        # Rigid Non-Scaling Upper/Lower Leg Cylinders & Same-Direction Sliding Chrome Piston Rods
        upper_dir = (Vector(kn) - Vector(sh))
        add_bone(eb, leg_ctrl_name, sh, kn, parent=sh_ctrl, deform=True)
        add_bone(eb, f"Piston_Upper_{tag}", kn, Vector(kn) + upper_dir * 0.55, parent=sh_ctrl, deform=True)

        lower_dir = (Vector(an) - Vector(kn))
        add_bone(eb, f"Shin_{tag}", kn, an, parent=sh_ctrl, deform=True)
        add_bone(eb, f"Piston_Lower_{tag}", an, Vector(an) + lower_dir * 0.55, parent=sh_ctrl, deform=True)

        add_bone(eb, f"MECH_IK_Foot_{tag}", an, (an[0], an[1] - 0.16, an[2]), parent="Root_CTRL")
        add_bone(eb, f"IK_Foot_{tag}", an, (an[0], an[1] - 0.16, an[2]), parent=f"MECH_IK_Foot_{tag}")
        add_bone(eb, f"Pole_{tag}", pl, (pl[0], pl[1] + 0.12, pl[2]), parent="Body_CTRL")

        add_bone(eb, f"Paw_{tag}", an, (an[0], an[1] - 0.14, an[2]), parent=f"IK_Foot_{tag}", deform=True)

        add_bone(eb, f"MECH_Hoof_L_{tag}", (an[0] + 0.026, an[1] - 0.02, 0.03), (an[0] + 0.026, an[1] - 0.10, 0.03), parent=f"Paw_{tag}", deform=True)
        add_bone(eb, f"MECH_Hoof_R_{tag}", (an[0] - 0.026, an[1] - 0.02, 0.03), (an[0] - 0.026, an[1] - 0.10, 0.03), parent=f"Paw_{tag}", deform=True)

        add_bone(eb, f"MECH_Paw_Toes_{tag}", (an[0], an[1] - 0.01, 0.05), (an[0], an[1] - 0.15, 0.05), parent=f"Paw_{tag}", deform=True)
        add_bone(eb, f"MECH_Claw_{tag}", (an[0], an[1] - 0.06, 0.045), (an[0], an[1] - 0.16, 0.035), parent=f"MECH_Paw_Toes_{tag}")
        add_bone(eb, f"Claw_CTRL_{tag}", (an[0], an[1] - 0.06, 0.045), (an[0], an[1] - 0.16, 0.035), parent=f"MECH_Claw_{tag}", deform=True)

    # ------------------------------------------------------------------
    # 6. 10-SEGMENT UNCOILING & TELESCOPING TAIL (Tail_01 .. Tail_10)
    #    Perched cleanly on upper rump at Pig t=0 -> bold looping C-hook at Tiger t=1!
    # ------------------------------------------------------------------
    tail_base = Vector((0.0, 0.50, 0.62))
    seg_len = 0.128
    prev_tail = "Spine_05"
    for i in range(1, 11):
        p0 = tail_base + Vector((0.0, (i - 1) * seg_len, 0.0))
        p1 = tail_base + Vector((0.0, i * seg_len, 0.0))
        m_name = f"MECH_Tail_{i:02d}"
        c_name = f"Tail_{i:02d}"
        add_bone(eb, m_name, p0, p1, parent=prev_tail, connect=False)
        add_bone(eb, c_name, p0, p1, parent=m_name, connect=False, deform=True)
        prev_tail = c_name

    # POSE MODE setup
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"

    # Bone Collections (Blender 5.3)
    col_defs = {
        "Controls": ("THEME04", lambda n: n.endswith("_CTRL") or n.startswith(("IK_Foot_", "Pole_", "Paw_", "Claw_CTRL_", "Shoulder_", "Hip_", "Front_Leg_", "Rear_Leg_", "Spine_", "Snout_", "Ear_", "Cheek_", "Tail_", "Armor_"))),
        "Mechanisms": ("THEME01", lambda n: n.startswith(("MECH_", "Piston_", "Gear_", "Core_", "Eye_", "Shin_"))),
        "IK_Solvers": ("THEME09", lambda n: n.startswith(("IK_Upper_", "IK_Lower_"))),
    }
    for cname, (palette, pred) in col_defs.items():
        bcol = arm_data.collections.new(cname)
        for bone in arm_data.bones:
            if pred(bone.name):
                bcol.assign(bone)
                bone.color.palette = palette
        if cname == "IK_Solvers":
            bcol.is_visible = False

    # Custom Properties on Root_CTRL
    root_pb = pb["Root_CTRL"]
    root_pb["TransformAmount"] = 0.0
    root_pb.id_properties_ui("TransformAmount").update(
        min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, step=0.05,
        description="0.0 = Robotic Pig Form, 0.5 = Mid-Transform, 1.0 = Robotic White Tiger Form",
    )
    root_pb.property_overridable_library_set('["TransformAmount"]', True)

    for pname, desc in [
        ("EnergyPulse", "0..1 emissive core/eye/shockwave pulse intensity"),
        ("RunTrailAlpha", "0..1 tiger running blue energy trail intensity"),
    ]:
        root_pb[pname] = 0.0
        root_pb.id_properties_ui(pname).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description=desc)

    # Constraints
    for tag, side, sx, sp, sh, kn, an, pl, apref, leg_ctrl_name in leg_specs:
        ik_u = pb[f"IK_Upper_{tag}"]
        ik_l = pb[f"IK_Lower_{tag}"]
        ik_u.ik_stretch = 0.72
        ik_l.ik_stretch = 0.72
        ik = ik_l.constraints.new("IK", name=f"IK_{tag}")
        ik.target = arm_obj
        ik.subtarget = f"IK_Foot_{tag}"
        ik.pole_target = arm_obj
        ik.pole_subtarget = f"Pole_{tag}"
        ik.pole_angle = math.radians(-90.0) if tag.startswith("F") else math.radians(90.0)
        ik.chain_count = 2
        ik.use_stretch = True

        for bone_name, target_ik, ht in [
            (leg_ctrl_name, f"IK_Upper_{tag}", 0.0),
            (f"Piston_Upper_{tag}", f"IK_Upper_{tag}", 1.0),
            (f"Shin_{tag}", f"IK_Lower_{tag}", 0.0),
            (f"Piston_Lower_{tag}", f"IK_Lower_{tag}", 1.0),
        ]:
            p = pb[bone_name]
            cl = p.constraints.new("COPY_LOCATION", name="Rigid_Loc")
            cl.target = arm_obj
            cl.subtarget = target_ik
            cl.head_tail = ht
            cr = p.constraints.new("COPY_ROTATION", name="Rigid_Rot")
            cr.target = arm_obj
            cr.subtarget = target_ik

        lr = pb[f"Paw_{tag}"].constraints.new("LIMIT_ROTATION", name="Limit_Paw")
        lr.use_limit_x = True
        lr.min_x, lr.max_x = math.radians(-45), math.radians(45)
        lr.owner_space = "LOCAL"

    for side in ["L", "R"]:
        c1 = pb[f"Piston_Spine_{side}_Base"].constraints.new("DAMPED_TRACK", name="Track_Rod")
        c1.target = arm_obj; c1.subtarget = f"Piston_Spine_{side}_Rod"; c1.track_axis = "TRACK_Y"
        c2 = pb[f"Piston_Spine_{side}_Rod"].constraints.new("DAMPED_TRACK", name="Track_Base")
        c2.target = arm_obj; c2.subtarget = f"Piston_Spine_{side}_Base"; c2.track_axis = "TRACK_Y"

    jlim = pb["Jaw_CTRL"].constraints.new("LIMIT_ROTATION", name="Limit_Jaw")
    jlim.use_limit_x = True; jlim.min_x, jlim.max_x = math.radians(-5.0), math.radians(52.0); jlim.owner_space = "LOCAL"

    # Phased Transformation Drivers
    p_head = smooth_phase_expr("t", 0.10, 0.30)
    p_torso = smooth_phase_expr("t", 0.22, 0.50)
    p_armor_open = bell_phase_expr("t", 0.18, 0.48, 0.84)
    p_legs = smooth_phase_expr("t", 0.38, 0.66)
    p_paws = smooth_phase_expr("t", 0.44, 0.70)
    p_tail = smooth_phase_expr("t", 0.58, 0.82)
    p_stripes = smooth_phase_expr("t", 0.48, 0.76)
    p_stance = smooth_phase_expr("t", 0.82, 1.00)
    p_charge_dip = bell_phase_expr("t", 0.00, 0.09, 0.22)

    bone_axes = {b.name: b.matrix_local.to_3x3().inverted() for b in arm_data.bones}

    def drv_loc(bname, idx, expr):
        add_driver(arm_obj, f'pose.bones["{bname}"].location', idx, expr, arm_obj)

    def drv_rot(bname, idx, expr):
        add_driver(arm_obj, f'pose.bones["{bname}"].rotation_euler', idx, expr, arm_obj)

    def drv_scl(bname, idx, expr):
        add_driver(arm_obj, f'pose.bones["{bname}"].scale', idx, expr, arm_obj)

    def drv_world_delta_loc(bname, wx_expr, wy_expr, wz_expr):
        inv = bone_axes[bname]
        parts = [wx_expr, wy_expr, wz_expr]
        for row in range(3):
            terms = []
            for col in range(3):
                c = inv[row][col]
                if abs(c) > 1e-4 and parts[col] != "0":
                    terms.append(f"({c:.4f}*({parts[col]}))")
            if terms:
                drv_loc(bname, row, "+".join(terms))

    # 1. Body elevation: low chubby Pig (Z=0.48) -> mid-transform lift (+0.24) -> low crouched Tiger stance (Z=0.65)!
    drv_world_delta_loc(
        "MECH_Body",
        "0",
        "0",
        f"(-0.035*{p_charge_dip})+(0.23*{p_legs})-(0.055*{p_stance})",
    )
    drv_rot("MECH_Body", 0, f"({math.radians(4.0):.4f}*{p_stance})")

    # 2. Spine extension (+0.44 m with arched muscular feline shoulders & sleek tucked waist!)
    drv_world_delta_loc("MECH_Spine_02", "0", f"(-0.11*{p_torso})", f"(0.045*{p_torso})")
    drv_world_delta_loc("MECH_Spine_01", "0", f"(-0.12*{p_torso})", f"(0.045*{p_torso})")
    drv_world_delta_loc("MECH_Spine_04", "0", f"(0.10*{p_torso})", f"(0.015*{p_torso})")
    drv_world_delta_loc("MECH_Spine_05", "0", f"(0.11*{p_torso})", f"(0.020*{p_torso})")

    drv_rot("Gear_Core_L", 1, f"(t*{math.radians(720):.4f})")
    drv_rot("Gear_Core_R", 1, f"(-t*{math.radians(720):.4f})")
    for tag, _, sx, _, _, _, _, _, apref, _ in leg_specs:
        drv_rot(f"Gear_{apref}_{tag}", 1, f"({sx:.1f}*{p_legs}*{math.radians(540):.4f})")

    # 3. Head Transformation: extends forward & crouches LOW below arched feline shoulders (exact Image 1 posture!)
    drv_world_delta_loc("MECH_Head", "0", f"(-0.14*{p_head})", f"(0.02*{p_head})-(0.08*{p_stance})")
    drv_rot("MECH_Head", 0, f"({math.radians(-6.0):.4f}*{p_stance})")

    # Snout splits & retracts cleanly into white feline muzzle whisker pads
    drv_world_delta_loc("MECH_Snout_Left", f"(0.042*{p_head})", f"(0.070*{p_head})", f"(-0.022*{p_head})")
    drv_rot("MECH_Snout_Left", 2, f"({math.radians(-38):.4f}*{p_head})")
    drv_rot("MECH_Snout_Left", 0, f"({math.radians(-12):.4f}*{p_head})")

    drv_world_delta_loc("MECH_Snout_Right", f"(-0.042*{p_head})", f"(0.070*{p_head})", f"(-0.022*{p_head})")
    drv_rot("MECH_Snout_Right", 2, f"({math.radians(38):.4f}*{p_head})")
    drv_rot("MECH_Snout_Right", 0, f"({math.radians(-12):.4f}*{p_head})")

    # Sculpted Tiger Muzzle & Feline Nose slides forward
    drv_world_delta_loc("MECH_Tiger_Muzzle", "0", f"(-0.185*{p_head})", f"(-0.015*{p_head})")
    for ax in range(3):
        drv_scl("MECH_Tiger_Muzzle", ax, f"(0.30+0.72*{p_head})")

    drv_world_delta_loc("MECH_Head_Crown", "0", f"(-0.015*{p_head})", f"(0.004*{p_head})+(0.045*{p_armor_open})")
    drv_world_delta_loc("MECH_Jaw", "0", f"(-0.115*{p_head})", f"(-0.038*{p_head})")
    drv_rot("MECH_Jaw", 0, f"({math.radians(16):.4f}*{p_stance})")  # fierce subtle tiger snarl open at t=1!

    drv_world_delta_loc("MECH_Fangs_Upper", "0", f"(0.042*{p_head})", f"(-0.022*{p_head})")
    drv_world_delta_loc("MECH_Fangs_Lower", "0", f"(-0.005*{p_head})", f"(0.014*{p_head})")
    for ax in range(3):
        drv_scl("MECH_Fangs_Upper", ax, f"(0.48+0.54*{p_head})")
        drv_scl("MECH_Fangs_Lower", ax, f"(0.48+0.54*{p_head})")

    drv_world_delta_loc("MECH_Cheek_L", f"(0.058*{p_head})", f"(-0.020*{p_head})", f"(-0.015*{p_head})")
    drv_rot("MECH_Cheek_L", 2, f"({math.radians(-24):.4f}*{p_head})")
    drv_world_delta_loc("MECH_Cheek_R", f"(-0.058*{p_head})", f"(-0.020*{p_head})", f"(-0.015*{p_head})")
    drv_rot("MECH_Cheek_R", 2, f"({math.radians(24):.4f}*{p_head})")

    drv_world_delta_loc("MECH_Eye_Brow_L", f"(-0.010*{p_head})", f"(-0.018*{p_head})", f"(-0.022*{p_head})")
    drv_rot("MECH_Eye_Brow_L", 1, f"({math.radians(-22):.4f}*{p_head})")
    drv_world_delta_loc("MECH_Eye_Brow_R", f"(0.010*{p_head})", f"(-0.018*{p_head})", f"(-0.022*{p_head})")
    drv_rot("MECH_Eye_Brow_R", 1, f"({math.radians(22):.4f}*{p_head})")

    # Wide rounded pig ears fold back & narrow into sleek tucked-back tiger ears!
    drv_world_delta_loc("MECH_Ear_Left", f"(-0.028*{p_head})", f"(0.055*{p_head})", f"(-0.015*{p_head})")
    drv_rot("MECH_Ear_Left", 0, f"({math.radians(-30):.4f}*{p_head})")
    drv_rot("MECH_Ear_Left", 2, f"({math.radians(-26):.4f}*{p_head})")
    drv_scl("MECH_Ear_Left", 0, f"(1.0-0.30*{p_head})")
    drv_scl("MECH_Ear_Left", 2, f"(1.0-0.22*{p_head})")

    drv_world_delta_loc("MECH_Ear_Right", f"(0.028*{p_head})", f"(0.055*{p_head})", f"(-0.015*{p_head})")
    drv_rot("MECH_Ear_Right", 0, f"({math.radians(-30):.4f}*{p_head})")
    drv_rot("MECH_Ear_Right", 2, f"({math.radians(26):.4f}*{p_head})")
    drv_scl("MECH_Ear_Right", 0, f"(1.0-0.30*{p_head})")
    drv_scl("MECH_Ear_Right", 2, f"(1.0-0.22*{p_head})")

    # 4. Dorsal & Side Armor Panels: smooth continuous dome in Pig -> lift on hinged arms -> sleek tiger back!
    drv_world_delta_loc("MECH_Armor_Back_Front", "0", f"(-0.02*{p_torso})", f"(0.14*{p_armor_open})+(0.02*{p_torso})")
    drv_rot("MECH_Armor_Back_Front", 0, f"({math.radians(-26):.4f}*{p_armor_open})+({math.radians(-8):.4f}*{p_torso})")

    drv_world_delta_loc("MECH_Armor_Back_Mid", "0", "0", f"(0.16*{p_armor_open})-(0.01*{p_torso})")
    drv_rot("MECH_Armor_Back_Mid", 0, f"({math.radians(18):.4f}*{p_armor_open})")

    drv_world_delta_loc("MECH_Armor_Back_Rear", "0", f"(0.03*{p_torso})", f"(0.14*{p_armor_open})+(0.01*{p_torso})")
    drv_rot("MECH_Armor_Back_Rear", 0, f"({math.radians(26):.4f}*{p_armor_open})+({math.radians(8):.4f}*{p_torso})")

    drv_world_delta_loc("MECH_Armor_Flank_L", f"(0.09*{p_armor_open})-(0.04*{p_torso})", "0", f"(0.04*{p_armor_open})+(0.06*{p_torso})")
    drv_rot("MECH_Armor_Flank_L", 2, f"({math.radians(24):.4f}*{p_armor_open})+({math.radians(-10):.4f}*{p_torso})")

    drv_world_delta_loc("MECH_Armor_Flank_R", f"(-0.09*{p_armor_open})+(0.04*{p_torso})", "0", f"(0.04*{p_armor_open})+(0.06*{p_torso})")
    drv_rot("MECH_Armor_Flank_R", 2, f"({math.radians(-24):.4f}*{p_armor_open})+({math.radians(10):.4f}*{p_torso})")

    # Concealed physical black stripe panels (tucked cleanly inside torso at t=0, emerge flush at t=1!)
    for idx in range(1, 4):
        drv_world_delta_loc(f"MECH_Stripe_Back_0{idx}", "0", "0", f"(-0.15*(1.0-{p_stripes}))+(0.025*{p_stripes})")
        for ax in range(3):
            drv_scl(f"MECH_Stripe_Back_0{idx}", ax, f"(0.50+0.52*{p_stripes})")
    drv_world_delta_loc("MECH_Stripe_Flank_L", f"(-0.10*(1.0-{p_stripes}))-(0.036*{p_stripes})", "0", f"(0.055*{p_stripes})")
    drv_rot("MECH_Stripe_Flank_L", 2, f"({math.radians(-10):.4f}*{p_stripes})")
    drv_world_delta_loc("MECH_Stripe_Flank_R", f"(0.10*(1.0-{p_stripes}))+(0.036*{p_stripes})", "0", f"(0.055*{p_stripes})")
    drv_rot("MECH_Stripe_Flank_R", 2, f"({math.radians(10):.4f}*{p_stripes})")
    for side in ("L", "R"):
        for ax in range(3):
            drv_scl(f"MECH_Stripe_Flank_{side}", ax, f"(0.50+0.50*{p_stripes})")

    # 5. Shoulders, Hips, Athletic Feline IK Foot Stance (braced FORWARD for front paws, BACK for rear paws!)
    for tag, side, sx, sp, sh, kn, an, pl, apref, _ in leg_specs:
        is_front = tag.startswith("F")
        drv_world_delta_loc(
            f"MECH_{apref}_{tag}",
            f"({sx * (0.045 if is_front else 0.035):.4f}*{p_torso})",
            f"({-0.02 if is_front else 0.04:.4f}*{p_torso})",
            f"({0.02 if is_front else 0.01:.4f}*{p_torso})",
        )
        drv_world_delta_loc(
            f"MECH_Armor_{apref}_{tag}",
            f"({sx * 0.055:.4f}*{p_armor_open})+({sx * 0.018:.4f}*{p_torso})",
            f"({-0.02 if is_front else 0.02:.4f}*{p_torso})",
            f"(0.055*{p_armor_open})+(0.015*{p_torso})",
        )
        drv_rot(f"MECH_Armor_{apref}_{tag}", 0, f"({sx * math.radians(18):.4f}*{p_armor_open})")

        # KEY FELINE POSE FROM IMAGE 1:
        # Front feet slide FAR FORWARD (-0.52 Y) while shoulders are back (-0.49 Y), creating the exact 40° prowling forearm slant!
        # Rear feet brace back (+0.44 Y) creating muscular feline Z-haunches!
        fx = sx * (0.065 if is_front else 0.045)
        fy = -0.50 if is_front else 0.42
        drv_world_delta_loc(f"MECH_IK_Foot_{tag}", f"({fx:.4f}*{p_legs})", f"({fy:.4f}*{p_legs})", "0")

        # Pig Split Hooves unfold outward & flip up into sleek ankle guards!
        drv_world_delta_loc(f"MECH_Hoof_L_{tag}", f"(0.040*{p_paws})", f"(0.050*{p_paws})", f"(0.065*{p_paws})")
        drv_rot(f"MECH_Hoof_L_{tag}", 0, f"({math.radians(95):.4f}*{p_paws})")
        drv_rot(f"MECH_Hoof_L_{tag}", 2, f"({math.radians(24):.4f}*{p_paws})")

        drv_world_delta_loc(f"MECH_Hoof_R_{tag}", f"(-0.040*{p_paws})", f"(0.050*{p_paws})", f"(0.065*{p_paws})")
        drv_rot(f"MECH_Hoof_R_{tag}", 0, f"({math.radians(95):.4f}*{p_paws})")
        drv_rot(f"MECH_Hoof_R_{tag}", 2, f"({math.radians(-24):.4f}*{p_paws})")

        # Expanding Feline Paw Toes & Chrome Claws (seated squarely at Z=0.000..0.002 & anchored in sockets!)
        drv_world_delta_loc(f"MECH_Paw_Toes_{tag}", "0", f"(-0.046*{p_paws})", f"(0.002*{p_paws})")
        drv_scl(f"MECH_Paw_Toes_{tag}", 0, f"(0.46+0.78*{p_paws})")
        drv_scl(f"MECH_Paw_Toes_{tag}", 1, f"(0.42+0.82*{p_paws})")
        drv_scl(f"MECH_Paw_Toes_{tag}", 2, f"(0.55+0.55*{p_paws})")

        drv_world_delta_loc(f"MECH_Claw_{tag}", "0", f"(-0.054*{p_paws})", f"(0.004*{p_paws})")
        for ax in range(3):
            drv_scl(f"MECH_Claw_{tag}", ax, f"(0.44+0.68*{p_paws})")

    # 6. Tail Uncoiling: Cute curly spiral perched right behind Pig rump (Image 2) -> Bold high C-hook loop in Tiger (Image 1)!
    # NOTE: Tail_01..10 form a parent chain, so scale ONLY Tail_01 (0.64) + gentle tip taper on Tail_07..10 (0.92)
    # to avoid exponential scale-squashing along the chain (zero self-z-fighting in Pig form)!
    pig_pitch_deg = [34.0, 56.0, 68.0, 74.0, 72.0, 66.0, 52.0, 44.0, 36.0, 28.0]
    tiger_pitch_deg = [-26.0, -14.0, 6.0, 22.0, 34.0, 42.0, 46.0, 42.0, 34.0, 24.0]
    for i in range(1, 11):
        m_name = f"MECH_Tail_{i:02d}"
        p0 = math.radians(pig_pitch_deg[i - 1])
        p1 = math.radians(tiger_pitch_deg[i - 1])
        drv_rot(m_name, 0, f"({p0:.4f}*(1.0-{p_tail})+{p1:.4f}*{p_tail})")
        if i > 1:
            retract = -0.020 if i <= 6 else -0.016
            drv_loc(m_name, 1, f"({retract:.4f}*(1.0-{p_tail}))")
        if i == 1:
            s_expr = f"(0.64+0.36*{p_tail})"
            for ax in range(3):
                drv_scl(m_name, ax, s_expr)
        elif i >= 7:
            s_expr = f"(0.92+0.08*{p_tail})"
            for ax in range(3):
                drv_scl(m_name, ax, s_expr)

    # Wire the Shader Node Tiger Stripe Reveal driver (`M_Armor_TigerStriped.StripeReveal` driven by `p_stripes`)!
    mat_st = bpy.data.materials.get("M_Armor_TigerStriped")
    if mat_st and mat_st.node_tree:
        val_n = mat_st.node_tree.nodes.get("StripeReveal")
        if val_n:
            add_driver(mat_st.node_tree, 'nodes["StripeReveal"].outputs[0].default_value', -1, p_stripes, arm_obj)

    # Viewport Transform Control Handle
    ctrl_empty = bpy.data.objects.new("CTRL_TransformAmount_Handle", None)
    ctrl_empty.empty_display_type = "CIRCLE"
    ctrl_empty.empty_display_size = 0.24
    ctrl_empty.location = (0.0, 0.0, 1.35)
    ctrl_empty.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    link_exclusively(ctrl_empty, "07_Transformation_Controls")
    add_driver(ctrl_empty, "location", 2, "1.18 + 0.34 * t", arm_obj)

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    check = {}
    for val in (0.0, 0.5, 1.0):
        arm_obj.pose.bones["Root_CTRL"]["TransformAmount"] = val
        arm_obj.update_tag()
        bpy.context.scene.frame_set(bpy.context.scene.frame_current)
        dp = bpy.context.evaluated_depsgraph_get()
        dp.update()
        ev = arm_obj.evaluated_get(dp)
        head_p = ev.pose.bones["Head_CTRL"].head
        body_p = ev.pose.bones["Body_CTRL"].head
        tail_tip = ev.pose.bones["Tail_10"].tail
        fl_foot = ev.pose.bones["Paw_FL"].head
        br_foot = ev.pose.bones["Paw_BR"].head
        check[f"t={val}"] = {
            "body_z": round(body_p.z, 3),
            "head_y_z": [round(head_p.y, 3), round(head_p.z, 3)],
            "tail_tip_y_z": [round(tail_tip.y, 3), round(tail_tip.z, 3)],
            "paw_fl_y_z": [round(fl_foot.y, 3), round(fl_foot.z, 3)],
            "paw_br_y_z": [round(br_foot.y, 3), round(br_foot.z, 3)],
        }
    invalid_drivers = [
        (d.data_path, d.array_index, len(d.driver.expression))
        for d in (arm_obj.animation_data.drivers if arm_obj.animation_data else [])
        if not d.driver.is_valid
    ]
    arm_obj.pose.bones["Root_CTRL"]["TransformAmount"] = 0.0
    arm_obj.update_tag()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)

    return {
        "ok": len(invalid_drivers) == 0,
        "bone_count": len(arm_data.bones),
        "driver_count": len(arm_obj.animation_data.drivers) if arm_obj.animation_data else 0,
        "invalid_drivers": invalid_drivers,
        "kinematics": check,
    }


if __name__ == "__main__":
    print(build_armature())
