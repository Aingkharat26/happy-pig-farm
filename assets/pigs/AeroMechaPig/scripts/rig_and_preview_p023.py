"""Rig P023_AeroMechaPig and solve exact dual-form poses (f1 = PigMode, f50 = JetMode)."""
import os
import json
import math
import bpy
from mathutils import Vector, Matrix, Euler

PROJ_DIR = r"D:\ModelPigHappyPigFarm\P023_AeroMechaPig"


def run():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJ_DIR, "P023_AeroMechaPig_ModularSource.blend"))
    with open(os.path.join(PROJ_DIR, "P023_DualStateMeta.json"), "r", encoding="utf-8") as fp:
        meta = json.load(fp)

    col_root = bpy.data.collections["P023_AeroMechaPig"]
    col_mesh = bpy.data.collections["P023_Meshes"]

    # 1. Create Unified Transformation Armature P023_Rig (Section 7 required bones!)
    arm = bpy.data.armatures.new("P023_Rig")
    rig = bpy.data.objects.new("P023_Rig", arm)
    col_root.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)

    with bpy.context.temp_override(object=rig, active_object=rig, selected_objects=[rig]):
        bpy.ops.object.mode_set(mode='EDIT')
        eb = arm.edit_bones

        def add_b(name, head, tail, parent=None, deform=True):
            b = eb.new(name)
            b.head = Vector(head)
            b.tail = Vector(tail)
            b.use_deform = deform
            b.use_connect = False
            b.roll = 0.0
            if parent:
                b.parent = eb[parent]
            return b

        add_b("Root",         (0.0,  0.00, 0.00), (0.0, -0.50, 0.00), None, deform=False)
        add_b("BodyCore",     (0.0,  0.20, 1.04), (0.0, -0.45, 1.06), "Root")
        add_b("Head",         (0.0, -0.95, 1.24), (0.0, -1.32, 1.30), "BodyCore")
        add_b("Snout",        (0.0, -1.36, 1.19), (0.0, -1.63, 1.19), "Head")
        add_b("NoseAssembly", meta["NoseAssembly"]["piv_pig"], Vector(meta["NoseAssembly"]["piv_pig"]) + Vector((0, 0.35, 0)), "BodyCore")
        add_b("Cockpit",      meta["Cockpit"]["piv_pig"],      Vector(meta["Cockpit"]["piv_pig"])      + Vector((0, 0.35, 0)), "BodyCore")
        add_b("TailAssembly", meta["TailAssembly"]["piv_pig"], Vector(meta["TailAssembly"]["piv_pig"]) + Vector((0, 0.35, 0.05)), "BodyCore")
        add_b("ArmorPanels",  (0.0,  0.05, 1.04), (0.0, -0.25, 1.04), "BodyCore")
        add_b("LandingGear",  (0.0,  0.05, 0.62), (0.0, -0.25, 0.62), "BodyCore")

        for side, s in (("L", -1.0), ("R", 1.0)):
            add_b(f"Ear_{side}",        (s * 0.44, -0.96, 1.48), (s * 0.58, -0.96, 1.92), "Head")
            p_ap = Vector(meta[f"ArmorPanel_{side}"]["piv_pig"])
            add_b(f"ArmorPanel_{side}", p_ap, p_ap + Vector((0, -0.30, 0)), "ArmorPanels")

            p_en = Vector(meta[f"Engine_{side}"]["piv_pig"])
            p_tb = Vector(meta[f"Turbine_{side}"]["piv_pig"])
            add_b(f"Engine_{side}",     p_en, p_en + Vector((0, 0.40, 0)), "BodyCore")
            # Align Turbine bone along Engine axis (-Y in Jet -> transformed axis in PigMode) so local Y spin spins cleanly around the fan hub!
            M_eng_j2p = Matrix(meta[f"Engine_{side}"]["M_p2j"]).inverted()
            tb_tail = M_eng_j2p @ (M_eng_j2p.inverted() @ p_tb + Vector((0, -0.22, 0)))
            add_b(f"Turbine_{side}",    p_tb, tb_tail, f"Engine_{side}")

            p_w  = Vector(meta[f"Wing_{side}"]["piv_pig"])
            p_wf = Vector(meta[f"WingFold_{side}"]["piv_pig"])
            p_fl = Vector(meta[f"WingFlap_{side}"]["piv_pig"])
            add_b(f"Wing_{side}",       p_w,  p_wf, "BodyCore")
            add_b(f"WingFold_{side}",   p_wf, p_wf + Vector((s * 0.45, 0.25, 0.10)), f"Wing_{side}")
            add_b(f"WingFlap_{side}",   p_fl, p_fl + Vector((0, 0.20, 0)), f"WingFold_{side}")

            p_tf = Vector(meta[f"TailFin_{side}"]["piv_pig"])
            add_b(f"TailFin_{side}",    p_tf, p_tf + Vector((s * 0.12, 0.20, 0.35)), "TailAssembly")

        for tag, lx, ly in (("FL", -0.54, -0.46), ("FR", 0.54, -0.46), ("BL", -0.56, 0.52), ("BR", 0.56, 0.52)):
            add_b(f"LegUpper_{tag}", (lx, ly, 0.88), (lx, ly, 0.45), "BodyCore")
            add_b(f"LegLower_{tag}", (lx, ly, 0.45), (lx, ly, 0.12), f"LegUpper_{tag}")
            add_b(f"Hoof_{tag}",     (lx, ly, 0.12), (lx, ly - 0.18, 0.02), f"LegLower_{tag}")

        for b in eb:
            if b.name.endswith("_R"):
                b.align_roll(Vector((0, 0, 1)))
                l_name = b.name[:-2] + "_L"
                if l_name in eb:
                    eb[l_name].roll = -b.roll
            elif b.name.endswith("FR") or b.name.endswith("BR"):
                b.align_roll(Vector((0, 0, 1)))
                l_name = b.name[:-2] + ("FL" if b.name.endswith("FR") else "BL")
                if l_name in eb:
                    eb[l_name].roll = -b.roll

        bpy.ops.object.mode_set(mode='OBJECT')

    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'

    # 2. Assign rigid mechanical vertex groups and join into clean <20k-tri Roblox meshes
    head_parts, body_parts = [], []
    for ob in list(col_mesh.objects):
        if ob.type != 'MESH':
            continue
        bb = ob.get("bind_bone", "BodyCore")
        ob.vertex_groups.clear()
        vg = ob.vertex_groups.new(name=bb)
        vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
        if bb in ("Head", "Snout", "Ear_L", "Ear_R"):
            head_parts.append(ob)
        else:
            body_parts.append(ob)

    def join_objs(objs, new_name):
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        targ = objs[0]
        bpy.context.view_layer.objects.active = targ
        with bpy.context.temp_override(object=targ, active_object=targ, selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
        targ.name = new_name
        targ.data.name = new_name
        bpy.context.scene.cursor.location = (0, 0, 0)
        with bpy.context.temp_override(object=targ, active_object=targ, selected_objects=[targ], selected_editable_objects=[targ]):
            bpy.ops.object.origin_set(type='ORIGIN_CURSOR', center='MEDIAN')
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        targ.parent = rig
        mod = targ.modifiers.new("Armature", 'ARMATURE')
        mod.object = rig
        return targ

    m_head = join_objs(head_parts, "P023_HeadAssembly")
    m_body = join_objs(body_parts, "P023_AeroBodyArmor")

    # 3. Solve Exact JetMode Pose (Frame 50) vs PigMode Rest Pose (Frame 1)
    if not rig.animation_data:
        rig.animation_data_create()
    act = bpy.data.actions.new("Preview_Transform")
    rig.animation_data.action = act
    slot = act.slots.new(id_type='OBJECT', name=rig.name)
    rig.animation_data.action_slot = slot

    scene = bpy.context.scene
    scene.frame_set(1)
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
        pb.keyframe_insert("location", frame=1)
        pb.keyframe_insert("rotation_quaternion", frame=1)

    scene.frame_set(50)
    HOVER_Z = 0.24
    M_hover = Matrix.Translation((0.0, 0.0, HOVER_Z))

    rig.pose.bones["BodyCore"].matrix = M_hover @ rig.data.bones["BodyCore"].matrix_local
    bpy.context.view_layer.update()

    def set_pose_from_world_xform(bname, M_world):
        pb = rig.pose.bones[bname]
        pb.matrix = M_hover @ M_world @ rig.data.bones[bname].matrix_local

    # Depth-2/3 Head, Snout, Ear_L/R
    for bname in ("Head", "Snout", "Ear_L", "Ear_R"):
        d = meta[bname]
        piv = Vector(d["piv"])
        R = Euler([math.radians(a) for a in d["rot_p2j"]], 'XYZ').to_matrix().to_4x4()
        T = Vector(d["trans_p2j"])
        M_w = Matrix.Translation(piv + T) @ R @ Matrix.Translation(-piv)
        set_pose_from_world_xform(bname, M_w)
        bpy.context.view_layer.update()

    for bname in ("NoseAssembly", "Cockpit", "TailAssembly", "Engine_L", "Engine_R", "Wing_L", "Wing_R", "ArmorPanel_L", "ArmorPanel_R"):
        M_w = Matrix(meta[bname]["M_p2j"])
        set_pose_from_world_xform(bname, M_w)
    bpy.context.view_layer.update()

    for bname in ("WingFold_L", "WingFold_R", "TailFin_L", "TailFin_R"):
        M_w = Matrix(meta[bname]["M_total_p2j"])
        set_pose_from_world_xform(bname, M_w)
    bpy.context.view_layer.update()

    # Fold all 4 mechanical legs cleanly inside BodyCore + SideFairings!
    def fold_leg_into_fuselage(tag, is_front, side_s):
        pb_u = rig.pose.bones[f"LegUpper_{tag}"]
        bu = rig.data.bones[f"LegUpper_{tag}"]
        hu = bu.matrix_local.translation.copy()
        pitch_u = 90.0 if is_front else -90.0
        roll_u  = side_s * 30.0
        Ru = Euler((math.radians(pitch_u), math.radians(roll_u), 0.0), 'XYZ').to_matrix().to_4x4()
        Tu = Vector((-side_s * 0.24, 0.14 if is_front else -0.14, 0.16))
        pb_u.matrix = M_hover @ Matrix.Translation(hu + Tu) @ Ru @ Matrix.Translation(-hu) @ bu.matrix_local
        bpy.context.view_layer.update()

        pb_l = rig.pose.bones[f"LegLower_{tag}"]
        bl = rig.data.bones[f"LegLower_{tag}"]
        M_u_cur = pb_u.matrix @ bu.matrix_local.inverted()
        hl = (M_u_cur @ bl.matrix_local).translation
        pitch_l = -158.0 if is_front else 158.0
        Rl = Euler((math.radians(pitch_l), 0.0, 0.0), 'XYZ').to_matrix().to_4x4()
        pb_l.matrix = Matrix.Translation(hl) @ Rl @ Matrix.Translation(-hl) @ (M_u_cur @ bl.matrix_local)
        bpy.context.view_layer.update()

        pb_h = rig.pose.bones[f"Hoof_{tag}"]
        bh = rig.data.bones[f"Hoof_{tag}"]
        M_l_cur = pb_l.matrix @ bl.matrix_local.inverted()
        hh = (M_l_cur @ bh.matrix_local).translation
        Rh = Euler((math.radians(68.0 if is_front else -68.0), 0.0, 0.0), 'XYZ').to_matrix().to_4x4()
        pb_h.matrix = Matrix.Translation(hh) @ Rh @ Matrix.Translation(-hh) @ (M_l_cur @ bh.matrix_local)
        bpy.context.view_layer.update()

    fold_leg_into_fuselage("FL", True,  -1.0)
    fold_leg_into_fuselage("FR", True,   1.0)
    fold_leg_into_fuselage("BL", False, -1.0)
    fold_leg_into_fuselage("BR", False,  1.0)

    jet_pose_basis = {}
    for pb in rig.pose.bones:
        pb.keyframe_insert("location", frame=50)
        pb.keyframe_insert("rotation_quaternion", frame=50)
        jet_pose_basis[pb.name] = {
            "loc": [round(x, 6) for x in pb.location],
            "quat": [round(x, 6) for x in pb.rotation_quaternion],
        }

    with open(os.path.join(PROJ_DIR, "P023_SolvedJetPose.json"), "w", encoding="utf-8") as fp:
        json.dump(jet_pose_basis, fp, indent=2)

    # Check deformed Z bounds at f1 (PigMode) and f50 (JetMode)
    deps = bpy.context.evaluated_depsgraph_get()
    def z_bounds_at(fr):
        scene.frame_set(fr)
        deps = bpy.context.evaluated_depsgraph_get()
        zs = []
        for ob in (m_head, m_body):
            eo = ob.evaluated_get(deps)
            me = eo.to_mesh()
            zs.extend((eo.matrix_world @ v.co).z for v in me.vertices)
            eo.to_mesh_clear()
        return round(min(zs), 4), round(max(zs), 4)

    z1 = z_bounds_at(1)
    z50 = z_bounds_at(50)

    scene.frame_set(1)
    bpy.ops.file.pack_all()
    out_blend = os.path.join(PROJ_DIR, "P023_AeroMechaPig.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    return {
        "ok": True,
        "blend": out_blend,
        "bones": len(rig.data.bones),
        "head_tris": len(m_head.data.polygons),
        "body_tris": len(m_body.data.polygons),
        "pig_z_bounds": z1,
        "jet_z_bounds": z50,
    }


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
