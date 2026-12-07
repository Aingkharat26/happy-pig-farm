"""Step 3B (Sculpted Target-Matched Edition):
Curved aerodynamic feline/pig leg armor (`M_Armor_TigerStriped`), dual telescopic chrome
hydraulic pistons, circular brushed-silver rotary drums, beveled black split pig hooves
unfolding into wide armored tiger paws with curved chrome claws, and smooth banded
capsule tail (`Tail_01..10`) matching Image 1 & Image 2!
"""
import math
import bpy
import bmesh
from mathutils import Vector

from step03a_model_body_head import (
    finalize_part,
    add_rounded_box,
    add_ellipsoid,
    add_cylinder,
)


def build_leg_components(arm_obj):
    objs = []
    leg_specs = [
        ("FL", "L",  1.0, "Front_Leg_Left",  ( 0.24, -0.24, 0.42), ( 0.25, -0.17, 0.23), ( 0.24, -0.26, 0.055)),
        ("FR", "R", -1.0, "Front_Leg_Right", (-0.24, -0.24, 0.42), (-0.25, -0.17, 0.23), (-0.24, -0.26, 0.055)),
        ("BL", "L",  1.0, "Rear_Leg_Left",   ( 0.23,  0.31, 0.42), ( 0.24,  0.39, 0.23), ( 0.23,  0.30, 0.055)),
        ("BR", "R", -1.0, "Rear_Leg_Right",  (-0.23,  0.31, 0.42), (-0.24,  0.39, 0.23), (-0.23,  0.30, 0.055)),
    ]

    for tag, side, sx, leg_ctrl_name, sh_t, kn_t, an_t in leg_specs:
        sh, kn, an = Vector(sh_t), Vector(kn_t), Vector(an_t)
        is_front = tag.startswith("F")
        u_dir = (kn - sh).normalized()
        l_dir = (an - kn).normalized()

        # 1. Sculpted Upper Leg Muscular Armor Fairing & Hydraulic Barrel (`Front_Leg_*`, `Rear_Leg_*`)
        bm_u = bmesh.new()
        u_mid = sh + (kn - sh) * 0.46
        add_cylinder(bm_u, sh, sh + u_dir * 0.158, 0.068, 0.056, 16, mat_idx=1)
        add_cylinder(bm_u, sh + u_dir * 0.132, sh + u_dir * 0.164, 0.064, 0.064, 16, mat_idx=2)
        # Smooth aerodynamic teardrop bicep / thigh armor shell (M_Armor_TigerStriped!)
        add_ellipsoid(
            bm_u, u_mid + Vector((sx * 0.022, -0.015 if is_front else 0.018, 0.024)),
            (0.082, 0.102 if not is_front else 0.095, 0.122),
            rot=(math.radians(-16 if is_front else 20), 0, 0),
            u_segs=18, v_segs=12, mat_idx=0,
        )
        objs.append(finalize_part(
            f"Leg_Upper_{tag}", bm_u, "04_Leg_Components",
            ["M_Armor_TigerStriped", "M_Mech_Titanium", "M_Mech_Silver"],
            arm_obj, leg_ctrl_name, bevel_width=0.002,
        ))

        # 2. Telescopic Upper Chrome Piston Rod, Rotary Elbow/Knee Drum & Sliding Striped Bicep/Thigh Sleeve (`Piston_Upper_<tag>`)
        bm_pu = bmesh.new()
        add_cylinder(bm_pu, kn, kn - u_dir * 0.188, 0.036, 0.036, 14, mat_idx=0)
        add_cylinder(
            bm_pu, kn + Vector((sx * 0.032, 0.026, 0.0)),
            kn + Vector((sx * 0.032, 0.026, 0.0)) - u_dir * 0.172, 0.015, 0.015, 10, mat_idx=0,
        )
        add_cylinder(bm_pu, kn - Vector((0.060, 0, 0)), kn + Vector((0.060, 0, 0)), 0.066, 0.066, 20, mat_idx=1)
        add_cylinder(bm_pu, kn + Vector((sx * 0.054, 0, 0)), kn + Vector((sx * 0.070, 0, 0)), 0.048, 0.048, 20, mat_idx=2)
        add_cylinder(bm_pu, kn + Vector((sx * 0.066, 0, 0)), kn + Vector((sx * 0.076, 0, 0)), 0.018, 0.018, 12, mat_idx=3)
        # Telescoping muscular white-and-black striped armor sleeve (nests inside upper fairing in Pig, expands in Tiger!)
        add_ellipsoid(
            bm_pu, kn - u_dir * 0.115 + Vector((sx * 0.018, -0.024 if is_front else 0.022, 0.004)),
            (0.066, 0.074 if not is_front else 0.070, 0.098),
            rot=(math.radians(-16 if is_front else 20), 0, 0),
            u_segs=16, v_segs=10, mat_idx=4,
        )
        objs.append(finalize_part(
            f"Leg_PistonUpper_{tag}", bm_pu, "04_Leg_Components",
            ["M_Mech_Chrome", "M_Mech_Titanium", "M_Mech_Silver", "M_Energy_Core", "M_Armor_TigerStriped"],
            arm_obj, f"Piston_Upper_{tag}", bevel_width=0.002,
        ))

        # 3. Sculpted Curved Lower Leg Forearm/Shin Fairing (`Shin_<tag>`)
        # Matches Image 1's swept curved forearm & Image 2's chunky glossy white lower pig leg cuff!
        bm_l = bmesh.new()
        l_mid = kn + (an - kn) * 0.44
        add_cylinder(bm_l, kn, kn + l_dir * 0.145, 0.056, 0.046, 16, mat_idx=1)
        add_cylinder(bm_l, kn + l_dir * 0.118, kn + l_dir * 0.150, 0.056, 0.056, 16, mat_idx=2)
        add_ellipsoid(
            bm_l, l_mid + Vector((sx * 0.012, -0.018, 0.014)),
            (0.072, 0.084, 0.114),
            rot=(math.radians(16 if is_front else -14), 0, 0),
            u_segs=18, v_segs=12, mat_idx=0,
        )
        objs.append(finalize_part(
            f"Leg_Lower_{tag}", bm_l, "04_Leg_Components",
            ["M_Armor_TigerStriped", "M_Mech_Titanium", "M_Mech_Silver"],
            arm_obj, f"Shin_{tag}", bevel_width=0.002,
        ))

        # 4. Telescopic Lower Chrome Piston Rod, Ankle Drum & Sliding Forearm/Shin Gauntlet (`Piston_Lower_<tag>`)
        bm_pl = bmesh.new()
        add_cylinder(bm_pl, an, an - l_dir * 0.23, 0.030, 0.030, 14, mat_idx=0)
        add_cylinder(
            bm_pl, an + Vector((sx * 0.024, 0.022, 0.0)),
            an + Vector((sx * 0.024, 0.022, 0.0)) - l_dir * 0.20, 0.013, 0.013, 10, mat_idx=0,
        )
        add_cylinder(bm_pl, an - Vector((0.044, 0, 0)), an + Vector((0.044, 0, 0)), 0.042, 0.042, 18, mat_idx=1)
        add_cylinder(bm_pl, an + Vector((sx * 0.040, 0, 0)), an + Vector((sx * 0.052, 0, 0)), 0.030, 0.030, 18, mat_idx=2)
        # Swept white-and-black striped forearm/shin gauntlet (matches Image 1 muscular armored lower tiger limbs!)
        add_ellipsoid(
            bm_pl, an - l_dir * 0.110 + Vector((sx * 0.010, -0.026, 0.012)),
            (0.058, 0.066, 0.098),
            rot=(math.radians(16 if is_front else -14), 0, 0),
            u_segs=16, v_segs=10, mat_idx=3,
        )
        objs.append(finalize_part(
            f"Leg_PistonLower_{tag}", bm_pl, "04_Leg_Components",
            ["M_Mech_Chrome", "M_Mech_Titanium", "M_Mech_Silver", "M_Armor_TigerStriped"],
            arm_obj, f"Piston_Lower_{tag}", bevel_width=0.0,
        ))

        # 5. Ankle Hub (`Paw_<tag>`)
        bm_paw = bmesh.new()
        add_rounded_box(bm_paw, (an.x, an.y - 0.01, 0.044), (0.095, 0.105, 0.064), bevel=0.016, mat_idx=0)
        add_cylinder(bm_paw, (an.x, an.y - 0.01, 0.072), (an.x, an.y - 0.01, 0.090), 0.054, 0.050, 16, mat_idx=1)
        objs.append(finalize_part(
            f"Leg_AnkleHub_{tag}", bm_paw, "04_Leg_Components",
            ["M_Mech_Titanium", "M_Mech_Silver"], arm_obj, f"Paw_{tag}", bevel_width=0.002,
        ))

        # 6. Beveled Satin-Black Split Pig Hooves (`MECH_Hoof_L/R_<tag>`, resting cleanly at Z=0.000 in Pig!)
        for hside, hsx in [("L", 1.0), ("R", -1.0)]:
            bm_h = bmesh.new()
            add_rounded_box(
                bm_h, (an.x + hsx * 0.029, an.y - 0.025, 0.043),
                (0.054, 0.112, 0.070), rot=(math.radians(10), 0, math.radians(hsx * -4)),
                bevel=0.014, segs=2, mat_idx=0,
            )
            add_rounded_box(
                bm_h, (an.x + hsx * 0.030, an.y - 0.018, 0.082),
                (0.058, 0.102, 0.026), bevel=0.008, segs=2, mat_idx=1,
            )
            objs.append(finalize_part(
                f"Leg_Hoof_{hside}_{tag}", bm_h, "04_Leg_Components",
                ["M_Armor_Black", "M_Armor_White"], arm_obj, f"MECH_Hoof_{hside}_{tag}", bevel_width=0.002,
            ))

        # 7. Expanding Robotic Tiger Paw Toes (`MECH_Paw_Toes_<tag>`) — sculpted rounded feline digits!
        bm_t = bmesh.new()
        toe_offsets = [(-0.062, 0.014, 18), (-0.021, -0.010, 6), (0.021, -0.010, -6), (0.062, 0.014, -18)]
        for tx_off, ty_off, yaw_deg in toe_offsets:
            add_ellipsoid(
                bm_t, (an.x + tx_off, an.y - 0.058 + ty_off, 0.044),
                (0.024, 0.056, 0.028), rot=(math.radians(12), 0, math.radians(yaw_deg)),
                u_segs=14, v_segs=10, mat_idx=0,
            )
            add_rounded_box(
                bm_t, (an.x + tx_off, an.y - 0.054 + ty_off, 0.018),
                (0.034, 0.082, 0.028), rot=(0, 0, math.radians(yaw_deg)),
                bevel=0.007, segs=2, mat_idx=1,
            )
        add_ellipsoid(bm_t, (an.x, an.y - 0.020, 0.048), (0.082, 0.062, 0.038), u_segs=16, v_segs=10, mat_idx=0)
        objs.append(finalize_part(
            f"Leg_PawToes_{tag}", bm_t, "04_Leg_Components",
            ["M_Armor_White", "M_Mech_Titanium"], arm_obj, f"MECH_Paw_Toes_{tag}", bevel_width=0.002,
        ))

        # 8. Retractable Curved Chrome Claws (`Claw_CTRL_<tag>`) with concealed dark-titanium actuator bar!
        bm_cl = bmesh.new()
        add_rounded_box(bm_cl, (an.x, an.y - 0.016, 0.030), (0.128, 0.024, 0.016), bevel=0.004, segs=2, mat_idx=1)
        for tx_off, ty_off, yaw_deg in toe_offsets:
            base_pt = Vector((an.x + tx_off, an.y - 0.022 + ty_off, 0.034))
            mid_pt = base_pt + Vector((math.sin(math.radians(-yaw_deg)) * 0.044, -0.074, 0.002))
            tip_pt = mid_pt + Vector((math.sin(math.radians(-yaw_deg)) * 0.032, -0.038, -0.022))
            add_cylinder(bm_cl, base_pt, mid_pt, 0.012, 0.009, 10, mat_idx=0)
            add_cylinder(bm_cl, mid_pt, tip_pt, 0.009, 0.0042, 10, mat_idx=0)
        objs.append(finalize_part(
            f"Leg_Claws_{tag}", bm_cl, "04_Leg_Components",
            ["M_Mech_Chrome", "M_Mech_Titanium"], arm_obj, f"Claw_CTRL_{tag}", bevel_width=0.0,
        ))

    return objs


def build_tail_components(arm_obj):
    """Build 10 smooth cylindrical/capsule banded mechanical tail segments (`Tail_01..10`)
    curling into a cute black spiral pig tail (Image 2) and sweeping into a thick banded tiger tail (Image 1)!
    """
    objs = []
    tail_base = Vector((0.0, 0.50, 0.62))
    seg_len = 0.128

    for i in range(1, 11):
        p0 = tail_base + Vector((0.0, (i - 1) * seg_len, 0.0))
        p1 = tail_base + Vector((0.0, i * seg_len, 0.0))
        mid = (p0 + p1) * 0.5
        taper = 1.0 - (i - 1) * 0.036
        r_arm = 0.068 * taper

        bm = bmesh.new()
        is_black = (i % 2 == 0) or (i == 10)
        armor_mat = "M_Armor_Black" if is_black else "M_Armor_White"

        # Smooth mechanical knuckle sphere & silver rotary ring
        add_ellipsoid(bm, p0, (r_arm * 0.78, r_arm * 0.78, r_arm * 0.78), u_segs=16, v_segs=10, mat_idx=1)
        add_cylinder(bm, p0 - Vector((r_arm * 0.86, 0, 0)), p0 + Vector((r_arm * 0.86, 0, 0)), r_arm * 0.32, r_arm * 0.32, 12, mat_idx=2)

        if i < 10:
            # Sleek rounded cylindrical armor ring (clean clearance from knuckle spheres = ZERO coplanar end caps!)
            add_cylinder(bm, p0 + Vector((0, 0.020, 0)), p1 - Vector((0, 0.020, 0)), r_arm * 1.02, r_arm * 0.94, 18, mat_idx=0)
        else:
            add_ellipsoid(bm, mid + Vector((0, 0.018, 0)), (r_arm * 0.96, seg_len * 0.76, r_arm * 0.94), u_segs=18, v_segs=12, mat_idx=0)

        objs.append(finalize_part(
            f"Tail_Segment_{i:02d}", bm, "05_Tail_Components",
            [armor_mat, "M_Mech_Titanium", "M_Mech_Silver"],
            arm_obj, f"Tail_{i:02d}", bevel_width=0.0,
        ))

    return objs


def run():
    arm_obj = bpy.data.objects["ARM_MechaPigTiger"]
    arm_obj.pose.bones["Root_CTRL"]["TransformAmount"] = 0.0
    arm_obj.update_tag()
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    o_legs = build_leg_components(arm_obj)
    o_tail = build_tail_components(arm_obj)
    bpy.context.view_layer.update()

    robot_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Studio_Floor"]
    dp = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for o in robot_meshes:
        ev = o.evaluated_get(dp)
        me = ev.to_mesh()
        total_tris += sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()

    return {
        "ok": True,
        "leg_parts": len(o_legs),
        "tail_parts": len(o_tail),
        "total_robot_meshes": len(robot_meshes),
        "total_evaluated_tris": total_tris,
    }


if __name__ == "__main__":
    print(run())
