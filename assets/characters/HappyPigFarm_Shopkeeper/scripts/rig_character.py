"""
Production Character Rigging for HappyPigFarm_Shopkeeper in Blender 5.3.
Creates `Shopkeeper_Rig` with:
- Complete humanoid hierarchy: Root -> Hips -> Spine -> Chest -> Neck -> Head,
  Shoulders -> UpperArms -> Forearms -> Hands -> Fingers, Thighs -> Shins -> Feet -> Toes
- Reverse-Toe Foot IK (`IK_Foot.L/R` -> `IK_HeelRoll.L/R` -> `IK_AnkleTarget.L/R` + `Pole_Knee.L/R`)
  so feet stay firmly planted at Z=0 and right heel lifts cleanly while toes stay grounded!
- 4-segment independent braid chains (`Braid_01/02/03/Tip.L/R`), with lower braid bow bound
  strictly to `Braid_03.L/R` at the tie point, and Beret/Roses/Head-Hair bound 100% to `Head`
- Face Control Bone (`CTRL_Face`) with custom properties `Blink` & `Smile_Wide` driving
  `Mesh_Head_Face` Shape Keys so single-Armature Actions & NLA blend body + face in unison!
- Strict localized, normalized weights (<=4 influences/vert, 0 weights on Root/IK/MCH)
"""
import math
import bpy
from mathutils import Vector

RIG_NAME = "Shopkeeper_Rig"


def get_or_create_col(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def build_armature():
    col_rig = get_or_create_col("02_Rig_And_Proxies")
    old = bpy.data.objects.get(RIG_NAME)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    for arm in list(bpy.data.armatures):
        if arm.name == RIG_NAME or arm.users == 0:
            bpy.data.armatures.remove(arm, do_unlink=True)

    arm_data = bpy.data.armatures.new(RIG_NAME)
    arm_data.display_type = 'OCTAHEDRAL'
    arm_obj = bpy.data.objects.new(RIG_NAME, arm_data)
    arm_obj.show_in_front = True
    col_rig.objects.link(arm_obj)

    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False, deform=True, roll=0.0):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        b.roll = roll
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    # --- CORE SPINE & HEAD ---
    add_bone("Root",  (0, 0, 0.0),   (0, 0.22, 0.0),  deform=False)
    add_bone("Hips",  (0, 0, 0.455), (0, 0, 0.530),   parent="Root", connect=False, deform=True)
    add_bone("Spine", (0, 0, 0.530), (0, 0, 0.610),   parent="Hips", connect=True,  deform=True)
    add_bone("Chest", (0, 0, 0.610), (0, 0, 0.695),   parent="Spine", connect=True, deform=True)
    add_bone("Neck",  (0, 0, 0.695), (0, 0, 0.745),   parent="Chest", connect=True, deform=True)
    add_bone("Head",  (0, 0, 0.745), (0, 0, 1.060),   parent="Neck", connect=True,  deform=True)

    # Face control bone (holds Blink, Smile_Wide, lips_closed custom properties for Action/NLA sync)
    add_bone("CTRL_Face", (0.0, -0.24, 0.87), (0.0, -0.32, 0.87), parent="Head", connect=False, deform=False)

    # FACE.md § Eyes: Eye.L / Eye.R centered on face-curvature pivot so gaze slides tangentially without clipping!
    for side, sfx in [(1, ".L"), (-1, ".R")]:
        add_bone(f"Eye{sfx}", (side * 0.072, -0.035, 0.854), (side * 0.082, -0.175, 0.854),
                 parent="Head", connect=False, deform=True)

    # --- TWIN BRAIDS (3+ independent segments per side: root, mid, tie-bow, curled tip!) ---
    for side, sfx in [(1, ".L"), (-1, ".R")]:
        p0 = (side * 0.162, 0.052, 0.848)
        p1 = (side * 0.194, 0.057, 0.745)
        p2 = (side * 0.224, 0.052, 0.642)
        p3 = (side * 0.250, 0.042, 0.540)
        p4 = (side * 0.264, 0.042, 0.470)
        add_bone(f"Braid_01{sfx}",  p0, p1, parent="Head",          connect=False, deform=True)
        add_bone(f"Braid_02{sfx}",  p1, p2, parent=f"Braid_01{sfx}", connect=True,  deform=True)
        add_bone(f"Braid_03{sfx}",  p2, p3, parent=f"Braid_02{sfx}", connect=True,  deform=True)
        add_bone(f"Braid_Tip{sfx}", p3, p4, parent=f"Braid_03{sfx}", connect=True,  deform=True)

    # --- ARMS & HANDS (natural chibi A-pose; .L = +X her left, .R = -X her right) ---
    for side, sfx in [(1, ".L"), (-1, ".R")]:
        cl = (side * 0.036,  0.002, 0.665)
        sh = (side * 0.120,  0.002, 0.655)
        el = (side * 0.188,  0.008, 0.545)  # slight +Y elbow bend for natural kinematics
        wr = (side * 0.236, -0.006, 0.452)
        hd = (side * 0.262, -0.014, 0.402)
        fg = (side * 0.278, -0.018, 0.362)
        th0 = (side * 0.244, -0.028, 0.422)
        th1 = (side * 0.242, -0.052, 0.398)
        add_bone(f"Shoulder{sfx}", cl, sh, parent="Chest",          connect=False, deform=True)
        add_bone(f"UpperArm{sfx}", sh, el, parent=f"Shoulder{sfx}", connect=True,  deform=True)
        add_bone(f"Forearm{sfx}",  el, wr, parent=f"UpperArm{sfx}", connect=True,  deform=True)
        add_bone(f"Hand{sfx}",     wr, hd, parent=f"Forearm{sfx}",  connect=True,  deform=True)
        add_bone(f"Fingers{sfx}",  hd, fg, parent=f"Hand{sfx}",     connect=True,  deform=True)
        add_bone(f"Thumb{sfx}",   th0, th1, parent=f"Hand{sfx}",    connect=False, deform=True)

    # --- LEGS + REVERSE-TOE FOOT IK (firm floor contact at Z=0 + smooth heel lift!) ---
    for side, sfx in [(1, ".L"), (-1, ".R")]:
        cx = side * 0.072
        hip   = (cx,  0.002, 0.440)
        knee  = (cx, -0.012, 0.255)  # slight forward knee bend so IK solves strictly forward!
        ankle = (cx,  0.006, 0.088)
        ball  = (cx, -0.058, 0.018)
        toe   = (cx, -0.102, 0.018)
        add_bone(f"Thigh{sfx}", hip,   knee,  parent="Hips",        connect=False, deform=True)
        add_bone(f"Shin{sfx}",  knee,  ankle, parent=f"Thigh{sfx}", connect=True,  deform=True)
        add_bone(f"Foot{sfx}",  ankle, ball,  parent=f"Shin{sfx}",  connect=True,  deform=True)
        add_bone(f"Toe{sfx}",   ball,  toe,   parent=f"Foot{sfx}",  connect=True,  deform=True)

        # Reverse-Toe Foot IK setup (parented to Root so Hips moves freely while feet stay planted!)
        # 1. IK_Foot sits at Toe Ball on ground (Z=0.000) — moves/places whole foot on floor
        add_bone(f"IK_Foot{sfx}", (cx, -0.058, 0.000), (cx, -0.130, 0.000),
                 parent="Root", connect=False, deform=False)
        # 2. IK_HeelRoll pivots around Toe Ball! Rotating +X lifts the heel cleanly while toes stay at Z=0!
        add_bone(f"IK_HeelRoll{sfx}", (cx, -0.058, 0.018), (cx, 0.006, 0.088),
                 parent=f"IK_Foot{sfx}", connect=False, deform=False)
        # 3. IK_AnkleTarget rides the tail of IK_HeelRoll -> drives Shin IK!
        add_bone(f"IK_AnkleTarget{sfx}", (cx, 0.006, 0.088), (cx, 0.006, 0.145),
                 parent=f"IK_HeelRoll{sfx}", connect=False, deform=False)
        # 4. Exact orientation-matched MCH helpers for zero-roll COPY_ROTATION on Foot & Toe!
        add_bone(f"MCH_FootRot{sfx}", ankle, ball,
                 parent=f"IK_HeelRoll{sfx}", connect=False, deform=False)
        add_bone(f"MCH_ToeRot{sfx}", ball, toe,
                 parent=f"IK_Foot{sfx}", connect=False, deform=False)
        # 5. Knee Pole Target in front of knee (-Y)
        add_bone(f"Pole_Knee{sfx}", (cx, -0.420, 0.255), (cx, -0.480, 0.255),
                 parent="Root", connect=False, deform=False)

    # --- SECONDARY SKIRT & BACK BOW RIBBON BONES ---
    add_bone("Skirt_F", (0, -0.115, 0.50), (0, -0.185, 0.31), parent="Hips", connect=False, deform=True)
    add_bone("Skirt_B", (0,  0.115, 0.50), (0,  0.185, 0.31), parent="Hips", connect=False, deform=True)
    add_bone("Skirt_L", ( 0.130, 0, 0.50), ( 0.200, 0, 0.31), parent="Hips", connect=False, deform=True)
    add_bone("Skirt_R", (-0.130, 0, 0.50), (-0.200, 0, 0.31), parent="Hips", connect=False, deform=True)
    add_bone("BackBow.L", ( 0.025, 0.135, 0.51), ( 0.075, 0.215, 0.35), parent="Hips", connect=False, deform=True)
    add_bone("BackBow.R", (-0.025, 0.135, 0.51), (-0.075, 0.215, 0.35), parent="Hips", connect=False, deform=True)

    # Consistent clean bone rolls
    for b in eb:
        if any(b.name.startswith(p) for p in ("Thigh", "Shin", "Foot", "Toe", "IK_", "MCH_", "Pole_")):
            b.roll = 0.0

    # Organize into Blender 5.3 Bone Collections (DEF, IK_Controls, Braids, Face)
    c_def   = arm_data.collections.new("DEF_Body")
    c_ik    = arm_data.collections.new("CTRL_Foot_IK")
    c_braid = arm_data.collections.new("DEF_Braids")
    c_face  = arm_data.collections.new("CTRL_Face")
    for b in eb:
        if b.name.startswith("Braid_"):
            c_braid.assign(b)
        elif b.name.startswith("IK_") or b.name.startswith("MCH_") or b.name.startswith("Pole_") or b.name == "Root":
            c_ik.assign(b)
        elif b.name == "CTRL_Face" or b.name.startswith("Eye."):
            c_face.assign(b)
        else:
            c_def.assign(b)

    # FACE.md § Eyes: Create world-space Eye_LookTarget Empty (~1.7x camera distance in front of eyes!)
    old_et = bpy.data.objects.get("Eye_LookTarget")
    if old_et:
        bpy.data.objects.remove(old_et, do_unlink=True)
    eye_tgt = bpy.data.objects.new("Eye_LookTarget", None)
    eye_tgt.empty_display_type = 'CIRCLE'
    eye_tgt.empty_display_size = 0.14
    eye_tgt.location = (0.0, -3.20, 0.86)
    eye_tgt.show_name = True
    col_rig.objects.link(eye_tgt)

    # --- POSE MODE: CONSTRAINTS (FOOT IK + HEEL ROLL + FACE DRIVERS) ---
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = 'XYZ'

    for sfx in (".L", ".R"):
        # Shin 2-bone IK to IK_AnkleTarget with Knee Pole!
        shin = pb[f"Shin{sfx}"]
        ik = shin.constraints.new('IK')
        ik.name = "Foot_IK"
        ik.target = arm_obj
        ik.subtarget = f"IK_AnkleTarget{sfx}"
        ik.pole_target = arm_obj
        ik.pole_subtarget = f"Pole_Knee{sfx}"
        ik.pole_angle = math.radians(-90.0)
        ik.chain_count = 2
        ik.use_tail = True

        # Foot copies exact rest-matched MCH_FootRot orientation (zero twist, flat floor contact!)
        foot = pb[f"Foot{sfx}"]
        cf = foot.constraints.new('COPY_ROTATION')
        cf.name = "Foot_FollowIK"
        cf.target = arm_obj
        cf.subtarget = f"MCH_FootRot{sfx}"
        cf.target_space = 'WORLD'
        cf.owner_space = 'WORLD'

        # Toe stays planted 100% flat on floor via exact rest-matched MCH_ToeRot!
        toe = pb[f"Toe{sfx}"]
        crot = toe.constraints.new('COPY_ROTATION')
        crot.name = "Toe_GroundFlat"
        crot.target = arm_obj
        crot.subtarget = f"MCH_ToeRot{sfx}"
        crot.target_space = 'WORLD'
        crot.owner_space = 'WORLD'

    # FACE.md § Eyes: Eye.L / Eye.R Damped Track to world-space Eye_LookTarget (subtle VOR + gaze tracking!)
    for sfx in (".L", ".R"):
        eb_pose = pb[f"Eye{sfx}"]
        dt = eb_pose.constraints.new('DAMPED_TRACK')
        dt.name = "Eye_LookTrack"
        dt.target = eye_tgt
        dt.track_axis = 'TRACK_Y'
        dt.influence = 0.25  # subtle flush anime gaze tracking (keeps curved iris seamlessly inside socket!)

    # Setup Face Control custom properties on CTRL_Face (per /blender-facial-shapekeys & FACE.md)
    cf = pb["CTRL_Face"]
    for prop_name, desc in [
        ("Blink", "0 = open sparkling eyes, 1 = closed blink"),
        ("Smile_Wide", "0 = standard smile, 1 = wider welcoming shopkeeper smile"),
        ("lips_closed", "0 = happy open smile (Basis), 1 = closed smiling lip line (FACE.md)"),
    ]:
        cf[prop_name] = 0.0
        ui = cf.id_properties_ui(prop_name)
        ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description=desc)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Wire Shape Key drivers from CTRL_Face -> Mesh_Head_Face!
    head_obj = bpy.data.objects.get("Mesh_Head_Face")
    if head_obj and head_obj.data.shape_keys:
        sk = head_obj.data.shape_keys
        for prop_name in ("Blink", "Smile_Wide", "lips_closed"):
            kb = sk.key_blocks.get(prop_name)
            if kb:
                kb.driver_remove("value")
                fc = kb.driver_add("value")
                drv = fc.driver
                drv.type = 'AVERAGE'
                var = drv.variables.new()
                var.name = "v"
                var.type = 'SINGLE_PROP'
                var.targets[0].id = arm_obj
                var.targets[0].data_path = f'pose.bones["CTRL_Face"]["{prop_name}"]'
                kb.value = 0.0

    return arm_obj


# ---------------------------------------------------------------------------
# CLEAN LOCALIZED SKIN WEIGHTING (0 unweighted, <=4 influences, zero cross-pull)
# ---------------------------------------------------------------------------
def pt_seg_dist(p, a, b):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-10:
        return (p - a).length, 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length, t


def bind_rigid(obj, arm_obj, bone_name):
    obj.vertex_groups.clear()
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    attach_armature(obj, arm_obj)


def bind_weighted(obj, arm_obj, bone_names, power=2.8, sharp_falloff=0.045, max_inf=4):
    obj.vertex_groups.clear()
    # Precompute bone segments in armature world space
    segs = {}
    for bn in bone_names:
        b = arm_obj.data.bones[bn]
        segs[bn] = (arm_obj.matrix_world @ b.head_local, arm_obj.matrix_world @ b.tail_local)

    vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
    mw = obj.matrix_world
    for v in obj.data.vertices:
        wp = mw @ v.co
        scores = []
        for bn, (h, t) in segs.items():
            d, _ = pt_seg_dist(wp, h, t)
            w = 1.0 / ((d + sharp_falloff) ** power)
            scores.append((w, bn))
        scores.sort(reverse=True)
        top = scores[:max_inf]
        total = sum(s for s, _ in top)
        for s, bn in top:
            wn = s / total
            if wn >= 0.01:
                vgs[bn].add([v.index], wn, 'REPLACE')
        # Re-normalize strictly
        # (guaranteed >= 1 bone since top[0] always has >= 1/max_inf)
    attach_armature(obj, arm_obj)
    # Run Blender's normalize_all to guarantee exact 1.0 sum and <= 4 influences
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)


def attach_armature(obj, arm_obj):
    for mod in list(obj.modifiers):
        if mod.type == 'ARMATURE':
            obj.modifiers.remove(mod)
    obj.parent = arm_obj
    obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj


def skin_all_meshes(arm_obj):
    # 1) Rigid 100% Head-weighted meshes (BERET, ROSES, HEAD, HEAD HAIR -> ZERO hair clipping on tilt!)
    for mname in (
        "Mesh_Head_Face",
        "Mesh_Beret_Dome",
        "Mesh_Beret_Roses",
        "Mesh_Beret_InnerRuffle",
        "Mesh_Hair_Head",
    ):
        obj = bpy.data.objects.get(mname)
        if obj:
            bind_rigid(obj, arm_obj, "Head")

    # 1b) Mesh_Eyes weighted cleanly to Eye.L (+X) & Eye.R (-X) for FACE.md Eye_LookTarget gaze tracking!
    eyes_obj = bpy.data.objects.get("Mesh_Eyes")
    if eyes_obj:
        eyes_obj.vertex_groups.clear()
        vg_el = eyes_obj.vertex_groups.new(name="Eye.L")
        vg_er = eyes_obj.vertex_groups.new(name="Eye.R")
        for v in eyes_obj.data.vertices:
            wp = eyes_obj.matrix_world @ v.co
            (vg_el if wp.x >= 0 else vg_er).add([v.index], 1.0, 'REPLACE')
        attach_armature(eyes_obj, arm_obj)

    # 2) Twin Braids: smoothly weighted along Head -> Braid_01 -> Braid_02 -> Braid_03 -> Braid_Tip per side!
    braids_obj = bpy.data.objects.get("Mesh_Hair_Braids")
    if braids_obj:
        braids_obj.vertex_groups.clear()
        all_bn = ["Head"] + [f"Braid_{seg}{sfx}" for sfx in (".L", ".R") for seg in ("01", "02", "03", "Tip")]
        vgs = {bn: braids_obj.vertex_groups.new(name=bn) for bn in all_bn}
        segs = {bn: (arm_obj.data.bones[bn].head_local.copy(), arm_obj.data.bones[bn].tail_local.copy()) for bn in all_bn}
        for v in braids_obj.data.vertices:
            wp = braids_obj.matrix_world @ v.co
            sfx = ".L" if wp.x >= 0 else ".R"
            cands = [f"Braid_01{sfx}", f"Braid_02{sfx}", f"Braid_03{sfx}", f"Braid_Tip{sfx}"]
            # Top braid root smoothly blends softly into Head for clean under-beret attachment
            if wp.z > 0.815:
                cands.append("Head")
            scores = []
            for bn in cands:
                d, _ = pt_seg_dist(wp, *segs[bn])
                scores.append((1.0 / ((d + 0.028) ** 3.2), bn))
            scores.sort(reverse=True)
            top = scores[:3]
            tot = sum(s for s, _ in top)
            for s, bn in top:
                if s / tot >= 0.01:
                    vgs[bn].add([v.index], s / tot, 'REPLACE')
        attach_armature(braids_obj, arm_obj)
        bpy.ops.object.select_all(action='DESELECT')
        braids_obj.select_set(True)
        bpy.context.view_layer.objects.active = braids_obj
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)

    # 3) Hair Bows: Upper bows (Z > 0.72) rigid to Head/Braid_01, LOWER BRAID BOWS (Z < 0.72) bound 100% to Braid_03.L/R!
    bows_obj = bpy.data.objects.get("Mesh_Hair_Bows")
    if bows_obj:
        bows_obj.vertex_groups.clear()
        vgs = {bn: bows_obj.vertex_groups.new(name=bn) for bn in ("Head", "Braid_03.L", "Braid_03.R")}
        for v in bows_obj.data.vertices:
            wp = bows_obj.matrix_world @ v.co
            if wp.z > 0.72:
                vgs["Head"].add([v.index], 1.0, 'REPLACE')
            else:
                vgs["Braid_03.L" if wp.x >= 0 else "Braid_03.R"].add([v.index], 1.0, 'REPLACE')
        attach_armature(bows_obj, arm_obj)

    # 4) Arms & 5-Finger Hands: strictly partitioned per side (NO torso/skirt cross-pull!)
    arms_obj = bpy.data.objects.get("Mesh_Arms_Hands")
    if arms_obj:
        arms_obj.vertex_groups.clear()
        arm_bones = [f"{p}{sfx}" for sfx in (".L", ".R") for p in ("Shoulder", "UpperArm", "Forearm", "Hand", "Fingers", "Thumb")]
        vgs = {bn: arms_obj.vertex_groups.new(name=bn) for bn in arm_bones}
        segs = {bn: (arm_obj.data.bones[bn].head_local.copy(), arm_obj.data.bones[bn].tail_local.copy()) for bn in arm_bones}
        for v in arms_obj.data.vertices:
            wp = arms_obj.matrix_world @ v.co
            sfx = ".L" if wp.x >= 0 else ".R"
            cands = [f"Shoulder{sfx}", f"UpperArm{sfx}", f"Forearm{sfx}", f"Hand{sfx}", f"Fingers{sfx}", f"Thumb{sfx}"]
            scores = []
            for bn in cands:
                d, _ = pt_seg_dist(wp, *segs[bn])
                scores.append((1.0 / ((d + 0.022) ** 3.6), bn))
            scores.sort(reverse=True)
            top = scores[:3]
            tot = sum(s for s, _ in top)
            for s, bn in top:
                if s / tot >= 0.01:
                    vgs[bn].add([v.index], s / tot, 'REPLACE')
        attach_armature(arms_obj, arm_obj)
        bpy.ops.object.select_all(action='DESELECT')
        arms_obj.select_set(True)
        bpy.context.view_layer.objects.active = arms_obj
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)

    # 5) Body Skin (Neck/Chest + Legs): split strictly by Z > 0.46 (torso/neck) vs Z <= 0.46 (legs per side)
    body_obj = bpy.data.objects.get("Mesh_Body_Skin")
    if body_obj:
        body_obj.vertex_groups.clear()
        b_names = ["Hips", "Spine", "Chest", "Neck", "Head", "Thigh.L", "Shin.L", "Thigh.R", "Shin.R"]
        vgs = {bn: body_obj.vertex_groups.new(name=bn) for bn in b_names}
        segs = {bn: (arm_obj.data.bones[bn].head_local.copy(), arm_obj.data.bones[bn].tail_local.copy()) for bn in b_names}
        for v in body_obj.data.vertices:
            wp = body_obj.matrix_world @ v.co
            if wp.z > 0.455:
                cands = ["Hips", "Spine", "Chest", "Neck", "Head"]
            else:
                sfx = ".L" if wp.x >= 0 else ".R"
                cands = [f"Thigh{sfx}", f"Shin{sfx}"]
            scores = [(1.0 / ((pt_seg_dist(wp, *segs[bn])[0] + 0.032) ** 3.0), bn) for bn in cands]
            scores.sort(reverse=True)
            top = scores[:3]
            tot = sum(s for s, _ in top)
            for s, bn in top:
                if s / tot >= 0.01:
                    vgs[bn].add([v.index], s / tot, 'REPLACE')
        attach_armature(body_obj, arm_obj)
        bpy.ops.object.select_all(action='DESELECT')
        body_obj.select_set(True)
        bpy.context.view_layer.objects.active = body_obj
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)

    # 6) White Blouse (bodice -> Spine/Chest, puff sleeves -> Shoulder/UpperArm, wrist cuffs -> Forearm/Hand!)
    blouse_obj = bpy.data.objects.get("Mesh_Blouse")
    if blouse_obj:
        blouse_obj.vertex_groups.clear()
        b_names = ["Hips", "Spine", "Chest", "Neck",
                   "Shoulder.L", "UpperArm.L", "Forearm.L", "Hand.L",
                   "Shoulder.R", "UpperArm.R", "Forearm.R", "Hand.R"]
        vgs = {bn: blouse_obj.vertex_groups.new(name=bn) for bn in b_names}
        segs = {bn: (arm_obj.data.bones[bn].head_local.copy(), arm_obj.data.bones[bn].tail_local.copy()) for bn in b_names}
        for v in blouse_obj.data.vertices:
            wp = blouse_obj.matrix_world @ v.co
            if abs(wp.x) < 0.105 and wp.z > 0.51:
                cands = ["Hips", "Spine", "Chest", "Neck"]
            else:
                sfx = ".L" if wp.x >= 0 else ".R"
                if wp.z < 0.505:
                    # Wrist cuffs ride strictly Forearm/Hand!
                    cands = [f"Forearm{sfx}", f"Hand{sfx}"]
                else:
                    cands = ["Chest", f"Shoulder{sfx}", f"UpperArm{sfx}", f"Forearm{sfx}"]
            scores = [(1.0 / ((pt_seg_dist(wp, *segs[bn])[0] + 0.028) ** 3.2), bn) for bn in cands]
            scores.sort(reverse=True)
            top = scores[:3]
            tot = sum(s for s, _ in top)
            for s, bn in top:
                if s / tot >= 0.01:
                    vgs[bn].add([v.index], s / tot, 'REPLACE')
        attach_armature(blouse_obj, arm_obj)
        bpy.ops.object.select_all(action='DESELECT')
        blouse_obj.select_set(True)
        bpy.context.view_layer.objects.active = blouse_obj
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)

    # 7) Red Neck Bow -> Chest, Pinafore Straps -> Spine/Chest, Belt & Pouches -> Hips/Spine
    if bpy.data.objects.get("Mesh_Neck_Bow"):
        bind_rigid(bpy.data.objects["Mesh_Neck_Bow"], arm_obj, "Chest")
    if bpy.data.objects.get("Mesh_Pinafore_Straps"):
        bind_weighted(bpy.data.objects["Mesh_Pinafore_Straps"], arm_obj, ["Hips", "Spine", "Chest"], power=2.6, sharp_falloff=0.05)
    if bpy.data.objects.get("Mesh_Belt_Pouches"):
        bind_weighted(bpy.data.objects["Mesh_Belt_Pouches"], arm_obj, ["Hips", "Spine"], power=3.0, sharp_falloff=0.04)

    # 8) Plaid Skirt, Petticoat, Apron -> Hips + Skirt_F/B/L/R (ZERO arm pull!)
    for mname in ("Mesh_Skirt_Plaid", "Mesh_Skirt_Petticoat", "Mesh_Apron"):
        obj = bpy.data.objects.get(mname)
        if obj:
            bind_weighted(obj, arm_obj, ["Hips", "Skirt_F", "Skirt_B", "Skirt_L", "Skirt_R"], power=3.0, sharp_falloff=0.045)

    # 9) Back Waist Bow & Flowing Ribbon Tails -> Hips + BackBow.L/R
    if bpy.data.objects.get("Mesh_Back_Bow"):
        bind_weighted(bpy.data.objects["Mesh_Back_Bow"], arm_obj, ["Hips", "BackBow.L", "BackBow.R"], power=3.2, sharp_falloff=0.035)

    # 10) Boots -> strictly partitioned Left/Right: Shin -> Foot -> Toe (so toes stay flat while heel lifts!)
    boots_obj = bpy.data.objects.get("Mesh_Boots")
    if boots_obj:
        boots_obj.vertex_groups.clear()
        b_names = ["Shin.L", "Foot.L", "Toe.L", "Shin.R", "Foot.R", "Toe.R"]
        vgs = {bn: boots_obj.vertex_groups.new(name=bn) for bn in b_names}
        for v in boots_obj.data.vertices:
            wp = boots_obj.matrix_world @ v.co
            sfx = ".L" if wp.x >= 0 else ".R"
            # Smooth anatomical boot-flex zones:
            # - Front toe box (y < -0.052, z < 0.060) bends smoothly onto Toe (keeps sole planted when heel lifts!)
            # - Heel / ankle / midfoot (z < 0.105) -> Foot
            # - Upper boot shaft & fur cuff (z >= 0.105) -> Shin
            if wp.z >= 0.115:
                vgs[f"Shin{sfx}"].add([v.index], 1.0, 'REPLACE')
            elif wp.z >= 0.075:
                t = (wp.z - 0.075) / 0.040
                vgs[f"Shin{sfx}"].add([v.index], t, 'REPLACE')
                vgs[f"Foot{sfx}"].add([v.index], 1.0 - t, 'REPLACE')
            else:
                if wp.y < -0.058:
                    t = min(1.0, (-0.058 - wp.y) / 0.028)
                    vgs[f"Toe{sfx}"].add([v.index], t, 'REPLACE')
                    vgs[f"Foot{sfx}"].add([v.index], 1.0 - t, 'REPLACE')
                else:
                    vgs[f"Foot{sfx}"].add([v.index], 1.0, 'REPLACE')
        attach_armature(boots_obj, arm_obj)
        bpy.ops.object.select_all(action='DESELECT')
        boots_obj.select_set(True)
        bpy.context.view_layer.objects.active = boots_obj
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)


def run_rigging():
    arm_obj = build_armature()
    skin_all_meshes(arm_obj)
    # Audit weights across all character meshes
    col_char = bpy.data.collections.get("01_Shopkeeper_Character")
    unweighted = 0
    over4 = 0
    for obj in col_char.objects:
        if obj.type != 'MESH':
            continue
        for v in obj.data.vertices:
            if len(v.groups) == 0:
                unweighted += 1
            elif len(v.groups) > 4:
                over4 += 1
    print(f"RIGGED '{arm_obj.name}': {len(arm_obj.data.bones)} bones | unweighted verts={unweighted} | >4 inf verts={over4}")
    return arm_obj


if __name__ == "__main__":
    run_rigging()
