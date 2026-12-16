"""Step 2: Build IronPigMK85_Rig & CTRL_Nanotech_Master inside 10_Animation_Controls,
skin BasePig_LowPoly cleanly (0 unweighted, <=4 weights/vert), attach all armor & blade meshes
to appropriate bones, build true Blender 5.3 Geometry Nodes progressive nanotech surface growth
(GN_NanotechGrowth — armor visibly grows polygon-by-polygon outward from the Arc Reactor and
upward along the neck with zero flying pieces!), animate sequential cyan strips & base-to-tip
blade illumination, and author:
  - IronPig_MK85_Transformation (1-600f, 10.00s @ 60 FPS, Phases 1-7)
  - IronPig_MK85_Idle           (1-180f,  3.00s @ 60 FPS, confident armored idle loop)
  + game-ready Roblox clips (Walk, Run, Eat, Sleep, HappyJump, RepulsorHover, ArcOverdrive).
"""
import os
import math
import bpy
from mathutils import Vector, Matrix, Euler

OUT_DIR = r"D:\ModelPigHappyPigFarm\IronPigMK85_Special"
V2_ARMOR_BLEND = os.path.join(OUT_DIR, "IronPigMK85_V2_Armored.blend")
V2_ANIM_BLEND = os.path.join(OUT_DIR, "IronPigMK85_V2_Animated.blend")

FPS = 60
TAU = 2.0 * math.pi


def smoothstep(e0, e1, x):
    if e1 == e0:
        return 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(e0, e1, x, overshoot=1.05):
    if x <= e0:
        return 0.0
    if x >= e1:
        return 1.0
    t = (x - e0) / (e1 - e0)
    c1 = overshoot
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def bump(t, t0, t1):
    if t <= t0 or t >= t1:
        return 0.0
    u = (t - t0) / (t1 - t0)
    return 0.5 - 0.5 * math.cos(TAU * u)


def plateau(t, t0, t1, t2, t3):
    if t <= t0 or t >= t3:
        return 0.0
    if t < t1:
        return smoothstep(t0, t1, t)
    if t <= t2:
        return 1.0
    return 1.0 - smoothstep(t2, t3, t)


def wing_tip(root, rot_deg, length):
    return Vector(root) + Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix() @ Vector((0.0, length, 0.0))


def set_world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    q_rest = pb.bone.matrix_local.to_quaternion()
    q_w = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
    pb.rotation_quaternion = q_rest.inverted() @ q_w @ q_rest


def set_world_loc(pb, dx=0.0, dy=0.0, dz=0.0):
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, dy, dz))


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def apply_ears(pb, lift_l, lift_r, sweep_l=0.0, sweep_r=0.0):
    set_world_rot(pb["Ear_L"], rx=0.0, ry=lift_l, rz=-sweep_l)
    set_world_rot(pb["Ear_R"], rx=0.0, ry=-lift_r, rz=sweep_r)


def apply_tail(pb, wag_z=0.0, lift_x=0.0):
    set_world_rot(pb["Tail_1"], rx=lift_x, ry=0.0, rz=wag_z)
    set_world_rot(pb["Tail_2"], rx=lift_x * 0.6, ry=0.0, rz=wag_z * 1.2)


def apply_wings(pb, f1=0.0, f2=0.0, f3=0.0, pitch=0.0, roll=0.0):
    for idx, fl in ((1, f1), (2, f2), (3, f3)):
        set_world_rot(pb[f"Wing_L{idx}"], rx=pitch + fl * 0.22, ry=roll + fl * 0.16, rz=fl)
        set_world_rot(pb[f"Wing_R{idx}"], rx=pitch + fl * 0.22, ry=-roll - fl * 0.16, rz=-fl)


# ==============================================================================
# 1. RIGGING & BONE ATTACHMENT (IN 10_Animation_Controls)
# ==============================================================================

def build_rig_and_controls(col_ctrl):
    base_obj = bpy.data.objects["BasePig_LowPoly"]

    arm_data = bpy.data.armatures.new("IronPigMK85_Rig_Data")
    arm_data.display_type = "OCTAHEDRAL"
    arm_obj = bpy.data.objects.new("IronPigMK85_Rig", arm_data)
    col_ctrl.objects.link(arm_obj)
    arm_obj.show_in_front = False  # Clean viewport for playback (easily toggled on!)

    bpy.context.view_layer.update()
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
    region = next((r for r in area.regions if r.type == "WINDOW"), area.regions[0])
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    with bpy.context.temp_override(window=win, area=area, region=region,
                                   object=arm_obj, active_object=arm_obj,
                                   selected_objects=[arm_obj], selected_editable_objects=[arm_obj]):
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
            return b

        add_bone("Root",  (0.0, 0.0, 0.0),    (0.0, -0.18, 0.0),   None,    False, deform=False)
        add_bone("Body",  (0.0, 0.16, 0.30),  (0.0, 0.00, 0.32),   "Root",  False, deform=True)
        add_bone("Spine", (0.0, 0.08, 0.33),  (0.0, -0.10, 0.38),  "Body",  False, deform=True)
        add_bone("Head",  (0.0, -0.11, 0.45), (0.0, -0.35, 0.51),  "Spine", False, deform=True)

        add_bone("Ear_L", (-0.195, -0.175, 0.625), (-0.340, -0.195, 0.525), "Head", False, deform=True)
        add_bone("Ear_R", ( 0.195, -0.175, 0.625), ( 0.340, -0.195, 0.525), "Head", False, deform=True)

        add_bone("Tail_1", (0.0, 0.495, 0.432), (0.0, 0.545, 0.440), "Body",   False, deform=True)
        add_bone("Tail_2", (0.0, 0.545, 0.440), (0.0, 0.595, 0.452), "Tail_1", True,  deform=True)

        add_bone("Leg_FL",  (-0.127, -0.092, 0.235), (-0.127, -0.092, 0.085), "Spine",  False, deform=True)
        add_bone("Hoof_FL", (-0.127, -0.092, 0.085), (-0.127, -0.092, 0.005), "Leg_FL", True,  deform=True)
        add_bone("Leg_FR",  ( 0.127, -0.092, 0.235), ( 0.127, -0.092, 0.085), "Spine",  False, deform=True)
        add_bone("Hoof_FR", ( 0.127, -0.092, 0.085), ( 0.127, -0.092, 0.005), "Leg_FR", True,  deform=True)

        add_bone("Leg_BL",  (-0.143,  0.316, 0.245), (-0.143,  0.316, 0.085), "Body",   False, deform=True)
        add_bone("Hoof_BL", (-0.143,  0.316, 0.085), (-0.143,  0.316, 0.005), "Leg_BL", True,  deform=True)
        add_bone("Leg_BR",  ( 0.143,  0.316, 0.245), ( 0.143,  0.316, 0.085), "Body",   False, deform=True)
        add_bone("Hoof_BR", ( 0.143,  0.316, 0.085), ( 0.143,  0.316, 0.005), "Leg_BR", True,  deform=True)

        add_bone("WingMount", (0.0, 0.18, 0.55), (0.0, 0.34, 0.58), "Spine", False, deform=True)
        for wname, rp, rd, wl in [
            ("Wing_L1", (-0.095, 0.21, 0.575), (40.0,  22.0,  38.0), 0.48),
            ("Wing_L2", (-0.110, 0.23, 0.545), (20.0,  32.0,  52.0), 0.42),
            ("Wing_L3", (-0.115, 0.25, 0.512), ( 2.0,  42.0,  64.0), 0.34),
            ("Wing_R1", ( 0.095, 0.21, 0.575), (40.0, -22.0, -38.0), 0.48),
            ("Wing_R2", ( 0.110, 0.23, 0.545), (20.0, -32.0, -52.0), 0.42),
            ("Wing_R3", ( 0.115, 0.25, 0.512), ( 2.0, -42.0, -64.0), 0.34),
        ]:
            add_bone(wname, rp, wing_tip(rp, rd, wl), "WingMount", False, deform=True)

        bpy.ops.armature.select_all(action="SELECT")
        bpy.ops.armature.calculate_roll(type="GLOBAL_POS_Z")
        bpy.ops.object.mode_set(mode="OBJECT")

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"

    # Smooth anatomical skin weights on BasePig_LowPoly
    base_obj.parent = arm_obj
    base_obj.matrix_parent_inverse = Matrix.Identity(4)
    mod = base_obj.modifiers.new("Armature", type="ARMATURE")
    mod.object = arm_obj

    deform_bones = [
        "Body", "Spine", "Head", "Ear_L", "Ear_R", "Tail_1", "Tail_2",
        "Leg_FL", "Hoof_FL", "Leg_FR", "Hoof_FR", "Leg_BL", "Hoof_BL", "Leg_BR", "Hoof_BR",
    ]
    vgroups = {bn: base_obj.vertex_groups.new(name=bn) for bn in deform_bones}

    for v in base_obj.data.vertices:
        p = v.co
        w = {}
        if p.y > 0.485 and p.z > 0.36:
            wt = smoothstep(0.485, 0.515, p.y)
            wt2 = smoothstep(0.535, 0.565, p.y)
            w["Tail_1"] = wt * (1.0 - wt2)
            w["Tail_2"] = wt * wt2
            if wt < 1.0:
                w["Body"] = 1.0 - wt
        else:
            head_t = smoothstep(-0.02, -0.14, p.y) * smoothstep(0.285, 0.365, p.z)
            if p.z < 0.318 and p.y < -0.12:
                head_t = 0.0
            if head_t > 0.001:
                if p.x < -0.195 and p.z > 0.43 and -0.33 < p.y < -0.02:
                    we = smoothstep(0.195, 0.245, -p.x)
                    w["Ear_L"] = head_t * we; w["Head"] = head_t * (1.0 - we)
                elif p.x > 0.195 and p.z > 0.43 and -0.33 < p.y < -0.02:
                    we = smoothstep(0.195, 0.245, p.x)
                    w["Ear_R"] = head_t * we; w["Head"] = head_t * (1.0 - we)
                else:
                    w["Head"] = head_t

            rem = 1.0 - head_t
            if rem > 0.001:
                leg_w = 0.0
                if p.z < 0.245:
                    for lname, hname, lx, ly, ok in [
                        ("Leg_FL", "Hoof_FL", -0.127, -0.092, p.x < 0.0 and p.y < 0.08),
                        ("Leg_FR", "Hoof_FR",  0.127, -0.092, p.x >= 0.0 and p.y < 0.08),
                        ("Leg_BL", "Hoof_BL", -0.143,  0.316, p.x < 0.0 and p.y >= 0.08),
                        ("Leg_BR", "Hoof_BR",  0.143,  0.316, p.x >= 0.0 and p.y >= 0.08),
                    ]:
                        if not ok: continue
                        d_xy = math.hypot(p.x - lx, p.y - ly)
                        if d_xy < 0.155:
                            lw = (1.0 - smoothstep(0.155, 0.235, p.z)) * (1.0 - smoothstep(0.095, 0.150, d_xy))
                            if lw > 0.001:
                                ht = 1.0 - smoothstep(0.055, 0.105, p.z)
                                w[lname] = rem * lw * (1.0 - ht)
                                w[hname] = rem * lw * ht
                                leg_w = lw
                            break
                torso_rem = rem * (1.0 - leg_w)
                if torso_rem > 0.001:
                    sp_t = smoothstep(0.22, -0.04, p.y)
                    w["Spine"] = w.get("Spine", 0.0) + torso_rem * sp_t
                    w["Body"] = w.get("Body", 0.0) + torso_rem * (1.0 - sp_t)

        items = sorted([(k, val) for k, val in w.items() if val >= 0.01], key=lambda kv: -kv[1])[:4]
        if not items: items = [("Body", 1.0)]
        tot = sum(val for _, val in items)
        for bn, val in items:
            vgroups[bn].add([v.index], val / tot, "REPLACE")

    # Create helper Empty origins & master Nanotech controller inside 10_Animation_Controls
    def attach_to_bone(ob, bname):
        mw = ob.matrix_world.copy()
        bone = arm_obj.data.bones[bname]
        bt_mat = arm_obj.matrix_world @ bone.matrix_local @ Matrix.Translation((0.0, bone.length, 0.0))
        ob.parent = arm_obj
        ob.parent_type = "BONE"
        ob.parent_bone = bname
        ob.matrix_parent_inverse = bt_mat.inverted() @ mw
        ob.location = (0.0, 0.0, 0.0)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, 1.0)

    # Origin marker on Neck Collar (for Phase 5 Helmet growth climbing upward from chest/neck!)
    neck_origin = bpy.data.objects.new("CTRL_Origin_NeckCollar", None)
    neck_origin.empty_display_type = "SPHERE"
    neck_origin.empty_display_size = 0.03
    neck_origin.location = Vector((0.0, -0.15, 0.34))
    col_ctrl.objects.link(neck_origin)
    attach_to_bone(neck_origin, "Head")

    # Master animation control Empty
    master_ctrl = bpy.data.objects.new("CTRL_Nanotech_Master", None)
    master_ctrl.empty_display_type = "CIRCLE"
    master_ctrl.empty_display_size = 0.55
    master_ctrl.location = Vector((0.0, 0.10, 0.01))
    col_ctrl.objects.link(master_ctrl)

    bone_map = {
        "ArcReactor_Rim":           "Spine",
        "ArcReactor_Bezel":         "Spine",
        "ArcReactor_GlowCore":      "Spine",
        "ArcReactor_InnerTri":      "Spine",
        "Armor_ChestPlate":         "Spine",
        "Armor_Undersuit":          "Body",
        "Armor_Shoulder_L":         "Spine",
        "Armor_Shoulder_R":         "Spine",
        "Armor_TorsoCarapace":      "Body",
        "Armor_RumpPlate":          "Body",
        "Armor_BackPack":           "WingMount",
        "Armor_Leg_FL":             "Leg_FL",
        "Armor_Leg_FR":             "Leg_FR",
        "Armor_Leg_BL":             "Leg_BL",
        "Armor_Leg_BR":             "Leg_BR",
        "Armor_Helmet_Dome":        "Head",
        "Armor_Helmet_Faceplate":   "Head",
        "Armor_Helmet_VisorLights": "Head",
        "Armor_Helmet_Cheek_L":     "Head",
        "Armor_Helmet_Cheek_R":     "Head",
        "Blade_L1":                 "Wing_L1",
        "Blade_L2":                 "Wing_L2",
        "Blade_L3":                 "Wing_L3",
        "Blade_R1":                 "Wing_R1",
        "Blade_R2":                 "Wing_R2",
        "Blade_R3":                 "Wing_R3",
    }
    bpy.context.view_layer.update()
    for oname, bname in bone_map.items():
        ob = bpy.data.objects.get(oname)
        if ob:
            attach_to_bone(ob, bname)

    bad_z = sum(1 for v in base_obj.data.vertices if len(v.groups) == 0)
    bad_4 = sum(1 for v in base_obj.data.vertices if len(v.groups) > 4)
    print(f"Rigged BasePig_LowPoly (bad_zero={bad_z}, bad_over4={bad_4}) + attached {len(bone_map)} armor/blade parts to 23 bones!")
    return arm_obj, neck_origin, master_ctrl


# ==============================================================================
# 2. BLENDER 5.3 GEOMETRY NODES — PROGRESSIVE SURFACE-CRAWLING NANOTECH GROWTH!
# ==============================================================================

def create_gn_nanotech_growth_tree():
    """Create reusable Blender 5.3 Geometry Nodes tree `GN_NanotechGrowth`!
    For every armor piece:
      - Splits individual low-poly polygon armor facets (SplitEdges)
      - Computes radial distance from OriginObj (ArcReactor_GlowCore or NeckCollar) in relative space
      - Progressively reveals faces as WaveRadius crosses each polygon (DeleteGeometry)
      - Smoothly grows each polygon facet from 0% -> 100% right on the pig's surface (ScaleElements)
      - Slides each emerging polygon gently inward along its surface normal to lock seamlessly (SetPosition)
    ZERO flying pieces from outside! 100% authentic Tony Stark MK 85 surface nanotech growth!
    """
    ng = bpy.data.node_groups.get("GN_NanotechGrowth")
    if ng:
        bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("GN_NanotechGrowth", "GeometryNodeTree")

    iface = ng.interface
    iface.new_socket("Geometry",        in_out="INPUT",  socket_type="NodeSocketGeometry")
    s_ori = iface.new_socket("OriginObject",    in_out="INPUT",  socket_type="NodeSocketObject")
    s_rad = iface.new_socket("WaveRadius",      in_out="INPUT",  socket_type="NodeSocketFloat")
    s_rad.default_value = 2.0
    s_wid = iface.new_socket("TransitionWidth", in_out="INPUT",  socket_type="NodeSocketFloat")
    s_wid.default_value = 0.13
    s_sld = iface.new_socket("LockSlide",       in_out="INPUT",  socket_type="NodeSocketFloat")
    s_sld.default_value = 0.016
    iface.new_socket("Geometry",        in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes
    links = ng.links

    gin = nodes.new("NodeGroupInput");  gin.location = (-950, 0)
    gout = nodes.new("NodeGroupOutput"); gout.location = (950, 0)

    # 1. Split edges into clean individual low-poly armor polygon facets!
    split = nodes.new("GeometryNodeSplitEdges"); split.location = (-680, 120)
    links.new(gin.outputs["Geometry"], split.inputs["Mesh"])

    # 2. Compute distance from OriginObject (relative to armor piece's local frame!)
    obj_info = nodes.new("GeometryNodeObjectInfo"); obj_info.location = (-680, -180)
    obj_info.transform_space = "RELATIVE"
    links.new(gin.outputs["OriginObject"], obj_info.inputs["Object"])

    pos = nodes.new("GeometryNodeInputPosition"); pos.location = (-680, -340)
    dist = nodes.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"; dist.location = (-440, -240)
    links.new(pos.outputs["Position"], dist.inputs[0])
    links.new(obj_info.outputs["Location"], dist.inputs[1])

    # 3. delta = WaveRadius - dist
    sub = nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.location = (-220, -200)
    links.new(gin.outputs["WaveRadius"], sub.inputs[0])
    links.new(dist.outputs["Value"], sub.inputs[1])

    # 4. reveal = MapRange(delta, 0 .. TransitionWidth -> 0 .. 1, clamp=True)
    mr = nodes.new("ShaderNodeMapRange"); mr.location = (0, -200)
    mr.clamp = True
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    links.new(sub.outputs["Value"], mr.inputs["Value"])
    links.new(gin.outputs["TransitionWidth"], mr.inputs["From Max"])

    # 5. Delete unrevealed faces (reveal <= 0.002)
    le = nodes.new("ShaderNodeMath"); le.operation = "LESS_THAN"; le.location = (220, -60)
    le.inputs[1].default_value = 0.002
    links.new(mr.outputs["Result"], le.inputs[0])

    del_g = nodes.new("GeometryNodeDeleteGeometry"); del_g.location = (400, 120)
    del_g.domain = "FACE"
    links.new(split.outputs["Mesh"], del_g.inputs["Geometry"])
    links.new(le.outputs["Value"], del_g.inputs["Selection"])

    # 6. Scale each revealed polygon facet smoothly from 0 -> 1 right on the surface!
    sc_el = nodes.new("GeometryNodeScaleElements"); sc_el.location = (600, 120)
    sc_el.domain = "FACE"
    links.new(del_g.outputs["Geometry"], sc_el.inputs["Geometry"])
    links.new(mr.outputs["Result"], sc_el.inputs["Scale"])

    # 7. Subtle mechanical normal slide-in lock: offset = Normal * ((1 - reveal) * LockSlide)
    inv_r = nodes.new("ShaderNodeMath"); inv_r.operation = "SUBTRACT"; inv_r.location = (220, -280)
    inv_r.inputs[0].default_value = 1.0
    links.new(mr.outputs["Result"], inv_r.inputs[1])

    sl_amt = nodes.new("ShaderNodeMath"); sl_amt.operation = "MULTIPLY"; sl_amt.location = (400, -280)
    links.new(inv_r.outputs["Value"], sl_amt.inputs[0])
    links.new(gin.outputs["LockSlide"], sl_amt.inputs[1])

    nrm = nodes.new("GeometryNodeInputNormal"); nrm.location = (220, -440)
    v_sc = nodes.new("ShaderNodeVectorMath"); v_sc.operation = "SCALE"; v_sc.location = (580, -340)
    links.new(nrm.outputs["Normal"], v_sc.inputs[0])
    links.new(sl_amt.outputs["Value"], v_sc.inputs["Scale"])

    set_p = nodes.new("GeometryNodeSetPosition"); set_p.location = (780, 120)
    links.new(sc_el.outputs["Geometry"], set_p.inputs["Geometry"])
    links.new(v_sc.outputs["Vector"], set_p.inputs["Offset"])

    links.new(set_p.outputs["Geometry"], gout.inputs["Geometry"])
    return ng


def apply_nanotech_growth_modifiers(neck_origin):
    """Attach GN_NanotechGrowth to every armor piece and animate its WaveRadius cleanly
    across Phases 3, 4, and 5 (Frames 121-480), plus Phase 6 sequential blade deployment
    (Frames 481-540) and sequential cyan energy strip activation!
    """
    ng = create_gn_nanotech_growth_tree()
    arc_obj = bpy.data.objects["ArcReactor_GlowCore"]

    # Map socket identifiers cleanly from ng.interface
    sock_ids = {}
    for item in ng.interface.items_tree:
        if item.in_out == "INPUT" and item.name != "Geometry":
            sock_ids[item.name] = item.identifier

    # Schedule: (obj_name, origin_obj, f_start, f_end, trans_w, slide)
    # Exact [min_dist, max_dist] is auto-measured per mesh so EVERY piece starts growing
    # cleanly on f_start and reaches 100.0% solid locked geometry by f_end!
    bpy.context.view_layer.update()
    growth_schedule = [
        # PHASE 3 (Frames 121-240): Nanotech spreads progressively outward from Arc Reactor!
        ("Armor_ChestPlate",         arc_obj,     121, 200, 0.10, 0.014),
        ("Armor_Undersuit",          arc_obj,     130, 310, 0.12, 0.008),
        ("Armor_Shoulder_L",         arc_obj,     162, 236, 0.11, 0.016),
        ("Armor_Shoulder_R",         arc_obj,     162, 236, 0.11, 0.016),

        # PHASE 4 (Frames 241-360): Continues across torso, back, rump, backpack & all 4 legs!
        ("Armor_TorsoCarapace",      arc_obj,     185, 310, 0.13, 0.016),
        ("Armor_RumpPlate",          arc_obj,     255, 330, 0.13, 0.016),
        ("Armor_BackPack",           arc_obj,     275, 345, 0.12, 0.014),
        ("Armor_Leg_FL",             arc_obj,     242, 322, 0.10, 0.014),
        ("Armor_Leg_FR",             arc_obj,     250, 330, 0.10, 0.014),
        ("Armor_Leg_BL",             arc_obj,     278, 354, 0.11, 0.014),
        ("Armor_Leg_BR",             arc_obj,     286, 360, 0.11, 0.014),

        # PHASE 5 (Frames 361-480): Climbs upward from chest along neck -> Cheek Guards -> Dome -> Gold Faceplate!
        ("Armor_Helmet_Cheek_L",     neck_origin, 361, 418, 0.09, 0.014),
        ("Armor_Helmet_Cheek_R",     neck_origin, 361, 418, 0.09, 0.014),
        ("Armor_Helmet_Dome",        neck_origin, 376, 444, 0.11, 0.014),
        ("Armor_Helmet_Faceplate",   neck_origin, 405, 460, 0.10, 0.015),
        # Helmet cyan brow lights activate RIGHT AFTER helmet finishes forming!
        ("Armor_Helmet_VisorLights", neck_origin, 456, 476, 0.05, 0.005),
    ]

    rad_id = sock_ids["WaveRadius"]
    ori_id = sock_ids["OriginObject"]
    wid_id = sock_ids["TransitionWidth"]
    sld_id = sock_ids["LockSlide"]

    for oname, origin_ob, f0, f1, tw, sl in growth_schedule:
        ob = bpy.data.objects.get(oname)
        if not ob:
            continue
        # Measure exact vertex distance range from origin_ob in ob's local space!
        ori_in_ob = ob.matrix_world.inverted() @ origin_ob.matrix_world.translation
        dists = [(v.co - ori_in_ob).length for v in ob.data.vertices]
        d_min = min(dists) if dists else 0.0
        d_max = max(dists) if dists else 0.5
        r0 = max(0.0, d_min - 0.025)
        r1 = d_max + tw + 0.08

        mod = ob.modifiers.new("NanotechGrowth", type="NODES")
        mod.node_group = ng
        inputs = mod.properties.inputs
        getattr(inputs, ori_id).value = origin_ob
        getattr(inputs, wid_id).value = tw
        getattr(inputs, sld_id).value = sl

        rad_inp = getattr(inputs, rad_id)
        # Completely invisible during Phase 1 & 2 (WaveRadius = 0.0)
        rad_inp.value = 0.0
        rad_inp.keyframe_insert("value", frame=1)
        if f0 > 2:
            rad_inp.keyframe_insert("value", frame=f0 - 1)
        # Smooth organic-metallic surface growth across [f0..f1]
        for f in range(f0, f1 + 1, 4):
            u = smoothstep(f0, f1, f)
            rad_inp.value = r0 + (r1 - r0) * u
            rad_inp.keyframe_insert("value", frame=f)
        rad_inp.value = r1 + 0.25  # 100% locked solid
        rad_inp.keyframe_insert("value", frame=f1)
        rad_inp.keyframe_insert("value", frame=600)

    # PHASE 6 (Frames 481-540): Sequential deployment of 6 Mechanical Nanotech Blades from dorsal back!
    # Deploy Pair 1 (481-505), Pair 2 (494-520), Pair 3 (508-536)!
    blade_sched = [
        ("Blade_L1", 481, 506), ("Blade_R1", 481, 506),
        ("Blade_L2", 494, 520), ("Blade_R2", 494, 520),
        ("Blade_L3", 508, 536), ("Blade_R3", 508, 536),
    ]
    for bname, f0, f1 in blade_sched:
        ob = bpy.data.objects.get(bname)
        if not ob:
            continue
        ob.scale = (0.0001, 0.0001, 0.0001)
        ob.keyframe_insert("scale", frame=1)
        ob.keyframe_insert("scale", frame=f0 - 1)
        for f in range(f0, f1 + 1, 2):
            u = ease_out_back(f0, f1, f, overshoot=0.65)
            # Smoothly grows & extends outward from hinge root!
            sc = max(0.0001, u)
            ob.scale = (sc, sc, sc)
            ob.keyframe_insert("scale", frame=f)
        ob.scale = (1.0, 1.0, 1.0)
        ob.keyframe_insert("scale", frame=f1 + 1)
        ob.keyframe_insert("scale", frame=600)

    # SEQUENTIAL EMISSIVE MATERIAL ACTIVATION (Arc Reactor, Chest, Body, Legs, Helmet, Base-to-Tip Blades!)
    def key_bsdf_emission(mat_name, fn_val):
        mat = bpy.data.materials.get(mat_name)
        if not mat or not mat.use_nodes: return
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf: return
        inp = bsdf.inputs["Emission Strength"]
        for f in sorted(set([1, 600] + list(range(1, 601, 5)))):
            inp.default_value = max(0.0, fn_val(f))
            inp.keyframe_insert("default_value", frame=f)

    # Phase 1: calm cyan (1.8) -> Phase 2 (61-120): gradually ramps up -> Phase 7 (541-600): controlled pulse!
    key_bsdf_emission("M_MK85_ArcCore",   lambda f: 1.8 + 3.2 * smoothstep(61, 120, f) - 1.2 * smoothstep(130, 220, f) + 3.2 * bump(f, 540, 582))
    key_bsdf_emission("M_MK85_ArcBright", lambda f: 2.5 + 4.4 * smoothstep(61, 120, f) - 1.4 * smoothstep(130, 220, f) + 4.2 * bump(f, 540, 582))

    # Sequential cyan armor energy strip ignition!
    key_bsdf_emission("M_MK85_Cyan_Chest",  lambda f: 0.0 if f < 195 else (2.8 * smoothstep(195, 230, f) + 1.8 * bump(f, 540, 580)))
    key_bsdf_emission("M_MK85_Cyan_Body",   lambda f: 0.0 if f < 295 else (2.8 * smoothstep(295, 335, f) + 1.8 * bump(f, 540, 580)))
    key_bsdf_emission("M_MK85_Cyan_Legs",   lambda f: 0.0 if f < 325 else (2.8 * smoothstep(325, 360, f) + 1.8 * bump(f, 540, 580)))
    key_bsdf_emission("M_MK85_Cyan_Helmet", lambda f: 0.0 if f < 454 else (3.2 * smoothstep(454, 478, f) + 2.5 * bump(f, 460, 488) + 1.8 * bump(f, 540, 580)))

    # PHASE 6 BASE-TO-TIP CYAN BLADE ILLUMINATION (Pairs 1 -> 2 -> 3 sequentially!)
    for mat_name, f_lit0, f_lit1 in [
        ("M_MK85_BladePlasma_1", 490, 514),
        ("M_MK85_BladePlasma_2", 504, 528),
        ("M_MK85_BladePlasma_3", 516, 540),
    ]:
        mat = bpy.data.materials.get(mat_name)
        if not mat or not mat.use_nodes: continue
        prog = mat.node_tree.nodes.get("ChargeProgress")
        peak = mat.node_tree.nodes.get("PeakStrength")
        if prog:
            out_v = prog.outputs[0]
            out_v.default_value = 0.0
            out_v.keyframe_insert("default_value", frame=1)
            out_v.keyframe_insert("default_value", frame=f_lit0 - 1)
            for f in range(f_lit0, f_lit1 + 1, 2):
                out_v.default_value = 1.18 * smoothstep(f_lit0, f_lit1, f)
                out_v.keyframe_insert("default_value", frame=f)
            out_v.default_value = 1.18
            out_v.keyframe_insert("default_value", frame=600)
        if peak:
            pv = peak.outputs[0]
            for f in sorted(set([1, 600] + list(range(480, 601, 5)))):
                pv.default_value = 3.2 + 2.4 * bump(f, 540, 582)
                pv.keyframe_insert("default_value", frame=f)

    print("Attached GN_NanotechGrowth (surface growth from Arc Reactor & Neck) + Phase 6 base-to-tip blade illumination!")


# ==============================================================================
# 3. CHARACTER POSES & ACTIONS: IronPig_MK85_Transformation + IronPig_MK85_Idle
# ==============================================================================

def pose_transformation_7phase(pb, f):
    """IronPig_MK85_Transformation (Frames 1-600 @ 60 FPS):
      Phase 1 (  1- 60): Calm natural normal pig idle (breathing, ear twitch, gentle tail wag)
      Phase 2 ( 61-120): Reactor activation (chest puffs proudly, alert perked ears)
      Phase 3 (121-240): Nanotech spread across chest & shoulders (braced hero stance)
      Phase 4 (241-360): Body & leg armor formation (confident armored leg plants)
      Phase 5 (361-480): Helmet formation (slight heroic chin-tuck & crisp lock nod at f462)
      Phase 6 (481-540): Back blades deployment (3 pairs unfold sequentially L1/R1 -> L2/R2 -> L3/R3!)
      Phase 7 (541-600): Confident final armored hero idle pose + controlled energy pulse settle!
    """
    sec = (f - 1) / FPS
    br = math.sin(TAU * sec * 0.65)
    dz = 0.005 * br
    body_rx = body_ry = body_rz = 0.0
    spine_rx = spine_ry = spine_rz = 0.0
    head_rx = head_ry = head_rz = 0.0
    ear_l = 2.0 * br
    ear_r = 2.0 * br
    tail_wag = 12.0 * math.sin(TAU * sec * 1.3)
    fl_rx = fr_rx = bl_rx = br_rx = 0.0

    # Phase 1 (1-60): Gentle cute idle breathing, small ear twitch, gentle tail wag
    p1 = plateau(f, 1, 10, 52, 68)
    head_rz += 7.0 * math.sin(TAU * (f / 60.0)) * p1
    ear_l += 8.0 * bump(f, 12, 34)
    ear_r += 7.0 * bump(f, 28, 52)
    tail_wag += 14.0 * math.sin(TAU * (f / 30.0)) * p1

    # Phase 2 (61-120): Reactor Activation — chest lifts & puffs slightly, alert perked ears!
    p2 = bump(f, 58, 128)
    dz += 0.012 * p2
    body_rx -= 5.0 * p2
    spine_rx -= 5.0 * p2
    head_rx -= 7.0 * p2
    ear_l += 14.0 * p2
    ear_r += 14.0 * p2

    # Phase 3 (121-240): Nanotech Spread — braced heroic posture as chest/shoulders form
    p3 = bump(f, 118, 246)
    dz -= 0.012 * bump(f, 125, 200)
    body_rx += 3.5 * p3
    spine_rx -= 4.0 * p3
    head_rx -= 4.0 * p3
    head_rz -= 6.0 * bump(f, 150, 228)
    ear_l += 8.0 * p3
    ear_r += 8.0 * p3

    # Phase 4 (241-360): Body & Leg Formation — subtle rhythmic armored hoof settles
    st_fl = bump(f, 245, 285)
    st_fr = bump(f, 270, 310)
    st_bl = bump(f, 300, 336)
    st_br = bump(f, 318, 355)
    fl_rx -= 14.0 * st_fl
    fr_rx -= 14.0 * st_fr
    bl_rx += 10.0 * st_bl
    br_rx += 10.0 * st_br
    body_ry += 2.5 * st_fl - 2.5 * st_fr
    dz += 0.008 * (st_fl + st_fr) * 0.5

    # Phase 5 (361-480): Helmet Formation — determined chin-tuck + crisp mechanical lock-in nod!
    p5 = plateau(f, 360, 390, 462, 490)
    nod = bump(f, 452, 478)
    head_rx += 7.5 * p5 + 5.0 * nod
    spine_rx += 2.5 * p5
    ear_l += 6.0 * p5 + 10.0 * nod
    ear_r += 6.0 * p5 + 10.0 * nod

    # Phase 6 (481-540): Back Blades Deployment — chest rises proudly as 3 pairs unfold sequentially!
    p6_lift = smoothstep(480, 538, f)
    p6_pulse = bump(f, 480, 545)
    dz += 0.014 * p6_pulse
    body_rx -= 4.5 * p6_lift
    spine_rx -= 3.0 * p6_lift
    head_rx += 2.5 * p6_lift
    head_rz -= 5.0 * p6_lift  # subtle confident gaze toward 3/4 camera!

    # Sequential unfolding of the 3 MK 85 wing pairs from folded (-26°) to hero flared (+10°)!
    u_w1 = ease_out_back(481, 510, f, overshoot=0.95)
    u_w2 = ease_out_back(494, 524, f, overshoot=0.95)
    u_w3 = ease_out_back(508, 538, f, overshoot=0.95)

    # Phase 7 (541-600): Confident armored hero idle + controlled Arc Reactor pulse!
    p7 = smoothstep(538, 560, f)
    p7_pulse = bump(f, 540, 578)
    dz += 0.012 * p7_pulse + 0.006 * p7 * math.sin(TAU * ((f - 540) / 60.0))
    body_rx -= 3.5 * p7_pulse
    ear_l += 10.0 * p7 + 6.0 * p7_pulse
    ear_r += 10.0 * p7 + 6.0 * p7_pulse

    hum = p7 * 3.0 * math.sin(TAU * ((f - 540) / 50.0))
    w1 = -26.0 + 36.0 * u_w1 + 5.0 * p7_pulse + hum
    w2 = -28.0 + 36.0 * u_w2 + 4.5 * p7_pulse + hum * 0.85
    w3 = -30.0 + 36.0 * u_w3 + 4.0 * p7_pulse + hum * 0.70
    wp = -14.0 + 18.0 * u_w1 + 3.0 * p7_pulse

    set_world_loc(pb["Body"], dx=0.0, dy=0.0, dz=dz)
    set_world_rot(pb["Body"], rx=body_rx, ry=body_ry, rz=body_rz)
    set_world_rot(pb["Spine"], rx=spine_rx, ry=spine_ry, rz=spine_rz)
    set_world_rot(pb["Head"], rx=head_rx, ry=head_ry, rz=head_rz)
    apply_ears(pb, ear_l, ear_r)
    apply_tail(pb, wag_z=tail_wag, lift_x=4.0 * p7)
    set_world_rot(pb["Leg_FL"], rx=fl_rx); set_world_rot(pb["Hoof_FL"], rx=max(0.0, -fl_rx) * 0.45)
    set_world_rot(pb["Leg_FR"], rx=fr_rx); set_world_rot(pb["Hoof_FR"], rx=max(0.0, -fr_rx) * 0.45)
    set_world_rot(pb["Leg_BL"], rx=bl_rx); set_world_rot(pb["Hoof_BL"], rx=max(0.0, bl_rx) * 0.40)
    set_world_rot(pb["Leg_BR"], rx=br_rx); set_world_rot(pb["Hoof_BR"], rx=max(0.0, br_rx) * 0.40)
    apply_wings(pb, w1, w2, w3, pitch=wp)


def pose_armored_idle(pb, u):
    """IronPig_MK85_Idle (180f, 3.00s @ 60 FPS): Confident armored MK 85 hero idle loop!"""
    s1 = math.sin(TAU * u)
    c1 = math.cos(TAU * u)
    s2 = math.sin(2.0 * TAU * u)
    shimmer = bump(u, 0.45, 0.85) * math.sin(4.0 * TAU * u)

    set_world_loc(pb["Body"], dx=0.003 * s1, dy=0.0, dz=0.009 * (0.5 - 0.5 * c1) + 0.003 * s2)
    set_world_rot(pb["Body"], rx=-3.0 + 1.4 * s2, ry=1.2 * s1, rz=1.0 * s1)
    set_world_rot(pb["Spine"], rx=-2.0 - 1.6 * s2, ry=1.0 * s1, rz=1.0 * s1)
    set_world_rot(pb["Head"],
                  rx=1.5 - 2.2 * math.sin(2.0 * TAU * u - 0.3),
                  ry=3.5 * math.sin(TAU * u - 0.2),
                  rz=-4.0 + 5.5 * math.sin(TAU * u - 0.15))
    apply_ears(pb, 8.0 + 4.0 * s2 + 7.0 * bump(u, 0.18, 0.34), 8.0 + 4.0 * s2 + 6.0 * bump(u, 0.58, 0.74))
    apply_tail(pb, wag_z=10.0 * math.sin(3.0 * TAU * u), lift_x=4.0 + 2.5 * s2)

    w1 = 9.0 + 4.0 * math.sin(2.0 * TAU * u) + 5.0 * shimmer
    w2 = 7.5 + 3.5 * math.sin(2.0 * TAU * u - 0.45) + 4.2 * shimmer
    w3 = 6.0 + 3.0 * math.sin(2.0 * TAU * u - 0.90) + 3.5 * shimmer
    apply_wings(pb, w1, w2, w3, pitch=4.0 + 2.0 * s2)


def pose_walk(pb, u):
    s, c, s2, c2 = math.sin(TAU*u), math.cos(TAU*u), math.sin(2*TAU*u), math.cos(2*TAU*u)
    set_world_loc(pb["Body"], dx=0.008*s, dy=0.0, dz=0.016*(0.5-0.5*c2))
    set_world_rot(pb["Body"], rx=2.6*s2, ry=3.5*s, rz=-3.0*s)
    set_world_rot(pb["Spine"], rx=-2.2*s2, ry=-2.0*s, rz=4.0*s)
    set_world_rot(pb["Head"], rx=-3.0+3.0*s2, ry=-2.5*s, rz=-2.5*s)
    apply_ears(pb, 5.0*s2+3.0*s, 5.0*s2-3.0*s)
    apply_tail(pb, wag_z=16.0*s, lift_x=4.0*c2)
    sa, sb = 24.0*s, -24.0*s
    set_world_rot(pb["Leg_FL"], rx=-sa); set_world_rot(pb["Hoof_FL"], rx=max(0, c)*16.0)
    set_world_rot(pb["Leg_BR"], rx=-sa*0.92); set_world_rot(pb["Hoof_BR"], rx=max(0, c)*14.0)
    set_world_rot(pb["Leg_FR"], rx=-sb); set_world_rot(pb["Hoof_FR"], rx=max(0, -c)*16.0)
    set_world_rot(pb["Leg_BL"], rx=-sb*0.92); set_world_rot(pb["Hoof_BL"], rx=max(0, -c)*14.0)
    apply_wings(pb, -4.0+4.5*s2, -5.0+4.0*s2, -6.0+3.5*s2, pitch=-3.0)


def pose_run(pb, u):
    s, c = math.sin(TAU*u), math.cos(TAU*u)
    set_world_loc(pb["Body"], dx=0.0, dy=0.014*c, dz=0.042*(0.5-0.5*c)+0.012)
    set_world_rot(pb["Body"], rx=9.0*s, ry=2.5*s, rz=0.0)
    set_world_rot(pb["Spine"], rx=-7.0*s+4.0, ry=0.0, rz=0.0)
    set_world_rot(pb["Head"], rx=-8.0-4.0*s, ry=0.0, rz=0.0)
    apply_ears(pb, -12.0+8.0*s, -12.0+8.0*s, sweep_l=14.0, sweep_r=14.0)
    apply_tail(pb, wag_z=12.0*math.sin(2*TAU*u), lift_x=-10.0+6.0*s)
    set_world_rot(pb["Leg_FL"], rx=-36.0*math.sin(TAU*u)); set_world_rot(pb["Hoof_FL"], rx=max(0, math.cos(TAU*u))*26.0)
    set_world_rot(pb["Leg_FR"], rx=-36.0*math.sin(TAU*u+0.45)); set_world_rot(pb["Hoof_FR"], rx=max(0, math.cos(TAU*u+0.45))*26.0)
    set_world_rot(pb["Leg_BL"], rx=-38.0*math.sin(TAU*u+math.pi)); set_world_rot(pb["Hoof_BL"], rx=max(0, math.cos(TAU*u+math.pi))*24.0)
    set_world_rot(pb["Leg_BR"], rx=-38.0*math.sin(TAU*u+math.pi+0.45)); set_world_rot(pb["Hoof_BR"], rx=max(0, math.cos(TAU*u+math.pi+0.45))*24.0)
    apply_wings(pb, -14.0+4.0*c, -16.0+4.0*c, -18.0+4.0*c, pitch=-12.0-4.0*s)


def pose_eat(pb, u):
    dip = plateau(u, 0.05, 0.22, 0.78, 0.95)
    ch = bump(u, 0.18, 0.84) * math.sin(6.0*TAU*u)
    set_world_loc(pb["Body"], dx=0.0, dy=-0.015*dip, dz=-0.022*dip)
    set_world_rot(pb["Body"], rx=8.0*dip); set_world_rot(pb["Spine"], rx=12.0*dip+2.0*ch)
    set_world_rot(pb["Head"], rx=28.0*dip+7.5*ch, ry=2.5*ch)
    apply_ears(pb, -8.0*dip+9.0*ch, -8.0*dip-7.0*ch)
    apply_tail(pb, wag_z=24.0*math.sin(4*TAU*u)*dip, lift_x=8.0*dip)
    set_world_rot(pb["Leg_FL"], rx=-7.0*dip); set_world_rot(pb["Leg_FR"], rx=-7.0*dip)
    apply_wings(pb, 6.0*ch, 5.0*ch, 4.0*ch, pitch=-4.0*dip)


def pose_sleep(pb, u):
    br = 0.5 - 0.5*math.cos(TAU*u)
    set_world_loc(pb["Body"], dz=-0.105+0.008*br)
    set_world_rot(pb["Body"], rx=2.5+1.5*br, ry=4.0)
    set_world_rot(pb["Spine"], rx=5.0-1.8*br, ry=-2.0, rz=4.0)
    set_world_rot(pb["Head"], rx=18.0-2.5*br, ry=8.0, rz=12.0)
    apply_ears(pb, -18.0+2.0*br, -16.0+2.0*br)
    apply_tail(pb, wag_z=4.0*math.sin(TAU*u), lift_x=-6.0)
    set_world_rot(pb["Leg_FL"], rx=-52.0); set_world_rot(pb["Hoof_FL"], rx=42.0)
    set_world_rot(pb["Leg_FR"], rx=-52.0); set_world_rot(pb["Hoof_FR"], rx=42.0)
    set_world_rot(pb["Leg_BL"], rx=48.0);  set_world_rot(pb["Hoof_BL"], rx=-36.0)
    set_world_rot(pb["Leg_BR"], rx=48.0);  set_world_rot(pb["Hoof_BR"], rx=-36.0)
    apply_wings(pb, -22.0+2.0*br, -26.0+2.0*br, -28.0+2.0*br, pitch=-14.0)


def pose_happy_jump(pb, u):
    cr, air, ld = bump(u, 0.0, 0.24), bump(u, 0.20, 0.78), bump(u, 0.74, 0.96)
    set_world_loc(pb["Body"], dz=-0.048*cr + 0.24*(air**0.85) - 0.032*ld)
    set_world_rot(pb["Body"], rx=10.0*cr - 14.0*air + 7.0*ld)
    set_world_rot(pb["Spine"], rx=6.0*cr - 10.0*air + 4.0*ld)
    set_world_rot(pb["Head"], rx=8.0*cr - 16.0*air + 6.0*ld, ry=6.0*math.sin(2*TAU*u)*air)
    apply_ears(pb, -10.0*cr+24.0*air, -10.0*cr+24.0*air)
    apply_tail(pb, wag_z=26.0*math.sin(4*TAU*u), lift_x=16.0*air)
    set_world_rot(pb["Leg_FL"], rx=12.0*cr-34.0*air); set_world_rot(pb["Leg_FR"], rx=12.0*cr-34.0*air)
    set_world_rot(pb["Leg_BL"], rx=-12.0*cr+32.0*air); set_world_rot(pb["Leg_BR"], rx=-12.0*cr+32.0*air)
    w = -10.0*cr + 24.0*air
    apply_wings(pb, w, w*0.92, w*0.85, pitch=10.0*air)


def pose_repulsor_hover(pb, u):
    s1, c1, s2 = math.sin(TAU*u), math.cos(TAU*u), math.sin(2*TAU*u)
    set_world_loc(pb["Body"], dx=0.010*s1, dy=0.008*c1, dz=0.225+0.032*s1)
    set_world_rot(pb["Body"], rx=-7.5+3.0*c1, ry=3.5*s1, rz=2.5*s1)
    set_world_rot(pb["Spine"], rx=-4.5+2.5*s2, ry=-2.0*s1)
    set_world_rot(pb["Head"], rx=8.0-3.0*c1, ry=-3.0*s1, rz=5.0*s1)
    apply_ears(pb, 10.0+6.0*s2, 10.0-5.0*s2)
    apply_tail(pb, wag_z=14.0*s2, lift_x=6.0*s1)
    set_world_rot(pb["Leg_FL"], rx=-14.0+4.0*s1); set_world_rot(pb["Hoof_FL"], rx=16.0)
    set_world_rot(pb["Leg_FR"], rx=-14.0-4.0*s1); set_world_rot(pb["Hoof_FR"], rx=16.0)
    set_world_rot(pb["Leg_BL"], rx=18.0-4.0*s1);  set_world_rot(pb["Hoof_BL"], rx=10.0)
    set_world_rot(pb["Leg_BR"], rx=18.0+4.0*s1);  set_world_rot(pb["Hoof_BR"], rx=10.0)
    apply_wings(pb, 14.0+5.0*s2, 12.0+4.5*math.sin(2*TAU*u-0.4), 10.0+4.0*math.sin(2*TAU*u-0.8), pitch=6.0+3.0*c1)


def pose_arc_overdrive(pb, u):
    ch, bl = bump(u, 0.05, 0.36), plateau(u, 0.28, 0.42, 0.72, 0.90)
    tr = bl * math.sin(14.0*TAU*u)
    set_world_loc(pb["Body"], dx=0.004*tr, dz=-0.045*ch+0.16*bl)
    set_world_rot(pb["Body"], rx=10.0*ch-18.0*bl, ry=1.5*tr)
    set_world_rot(pb["Spine"], rx=6.0*ch-12.0*bl)
    set_world_rot(pb["Head"], rx=8.0*ch+14.0*bl)
    apply_ears(pb, -8.0*ch+20.0*bl, -8.0*ch+20.0*bl)
    apply_tail(pb, wag_z=20.0*tr, lift_x=12.0*bl)
    set_world_rot(pb["Leg_FL"], rx=-26.0*bl+8.0*ch); set_world_rot(pb["Leg_FR"], rx=-26.0*bl+8.0*ch)
    set_world_rot(pb["Leg_BL"], rx=20.0*bl); set_world_rot(pb["Leg_BR"], rx=20.0*bl)
    w = -16.0*ch + 24.0*bl + 3.0*tr
    apply_wings(pb, w, w*0.95, w*0.90, pitch=12.0*bl-8.0*ch)


def author_actions(arm):
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    arm.animation_data_clear()
    arm.animation_data_create()

    clips = [
        ("IronPig_MK85_Transformation", 600, False, lambda pb, f, n: pose_transformation_7phase(pb, f)),
        ("IronPig_MK85_Idle",           180, True,  lambda pb, f, n: pose_armored_idle(pb, (f - 1) / (n - 1))),
        ("02_Walk",                      60, True,  lambda pb, f, n: pose_walk(pb, (f - 1) / (n - 1))),
        ("03_Run",                       48, True,  lambda pb, f, n: pose_run(pb, (f - 1) / (n - 1))),
        ("04_Eat",                      120, True,  lambda pb, f, n: pose_eat(pb, (f - 1) / (n - 1))),
        ("05_Sleep",                    180, True,  lambda pb, f, n: pose_sleep(pb, (f - 1) / (n - 1))),
        ("06_HappyJump",                 80, True,  lambda pb, f, n: pose_happy_jump(pb, (f - 1) / (n - 1))),
        ("08_Special_RepulsorHover",    120, True,  lambda pb, f, n: pose_repulsor_hover(pb, (f - 1) / (n - 1))),
        ("09_Special_ArcOverdrive",     180, True,  lambda pb, f, n: pose_arc_overdrive(pb, (f - 1) / (n - 1))),
    ]

    acts = {}
    for cname, nf, is_loop, fn in clips:
        act = bpy.data.actions.new(name=cname)
        act.use_fake_user = True
        arm.animation_data.action = act
        if act.slots:
            arm.animation_data.action_slot = act.slots[0]

        step = 3 if nf > 200 else 2
        frames = sorted(set([1, nf] + list(range(1, nf + 1, step))))
        for f in frames:
            reset_pose(arm)
            fn(arm.pose.bones, f, nf)
            for pb in arm.pose.bones:
                if pb.name == "Root": continue
                if pb.name == "Body":
                    pb.keyframe_insert("location", frame=f)
                pb.keyframe_insert("rotation_quaternion", frame=f)

        if is_loop:
            reset_pose(arm)
            fn(arm.pose.bones, 1, nf)
            for pb in arm.pose.bones:
                if pb.name == "Root": continue
                if pb.name == "Body":
                    pb.keyframe_insert("location", frame=nf)
                pb.keyframe_insert("rotation_quaternion", frame=nf)

        trk = arm.animation_data.nla_tracks.new()
        trk.name = f"CLIP_{cname}"
        trk.mute = True
        st = trk.strips.new(cname, 1, act)
        st.action_frame_start = 1
        st.action_frame_end = nf
        acts[cname] = act
        print(f"Authored Action {cname:28s}: {nf:3d}f ({nf/FPS:5.2f}s @ {FPS}fps) {'[LOOP]' if is_loop else '[7-PHASE]'}")

    # Set IronPig_MK85_Transformation as the active action across frames 1..600!
    arm.animation_data.action = acts["IronPig_MK85_Transformation"]
    if acts["IronPig_MK85_Transformation"].slots:
        arm.animation_data.action_slot = acts["IronPig_MK85_Transformation"].slots[0]
    scene.frame_start = 1
    scene.frame_end = 600


def run_step2():
    bpy.ops.wm.open_mainfile(filepath=V2_ARMOR_BLEND)
    col_ctrl = bpy.data.collections["10_Animation_Controls"]
    arm, neck_origin, master_ctrl = build_rig_and_controls(col_ctrl)
    apply_nanotech_growth_modifiers(neck_origin)
    author_actions(arm)

    bpy.context.scene.frame_set(570)
    bpy.ops.wm.save_as_mainfile(filepath=V2_ANIM_BLEND)
    print("Saved Step 2 animated + GN surface growth blend:", V2_ANIM_BLEND)


if __name__ == "__main__":
    run_step2()
