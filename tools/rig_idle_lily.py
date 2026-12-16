"""Blender 5.3 pipeline for Lily (Lily.fbx):
  - Clean mesh geometry (center X=0, ground Z=0, resolve non-manifold/winding/z-fighting,
    strip COLOR_0, smooth shading, preserve 100% UVs).
  - Save crisp 2K PBR PNGs (T_Lily_{BC,N,R,M}.png) & wire M_Lily.
  - Build exact Roblox R15 armature (Lily_Rig: 17 bones, 15 deform + Root/HumanoidRootNode).
  - Skin in clean A-pose + chibi weight refinement (rigid Head + left side hair bun,
    isolated pleated skirt / right waist pouch / left potion bottles, clean arms & hands).
  - Bake natural relaxed standing pose (arms down by sides, clearing pouch/potions/skirt)
    into Rest Pose so Lily stands naturally even without animation playing.
  - Author seamless 90-frame (30 FPS, 3.0s) looping upper-body IDLE (Lily_Idle) with
    LEGS & LOWER TORSO 100% STATIONARY (0.0 deg / 0.0 m).
  - Run full QA gate (qa_check roblox + game, rig_check roblox, loop_check, leg-lock check,
    binary GLB COLOR_0: ABSENT, FBX round-trip).
  - Export Lily.blend, Lily_Idle.fbx, Lily.glb, Lily_Upload.glb (<20 MB, 1K PBR for Open Cloud),
    Lily_Idle_RobloxClip.json (full smooth upper-body 31 frames), and QA renders.
"""
import json
import math
import os
import struct
import sys

import bmesh
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Euler, Quaternion, Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Lily_v4")
TEX_DIR = os.path.join(OUT_DIR, "textures")
EXP_DIR = os.path.join(OUT_DIR, "export")
RND_DIR = os.path.join(OUT_DIR, "renders")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\69f50e9f-0e52-4e87-bd5e-ddbae19dda6d\scratch\build_lily"
for d in (OUT_DIR, TEX_DIR, EXP_DIR, RND_DIR, SCRATCH):
    os.makedirs(d, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-character-rigging", "scripts"),
    os.path.join(SKILLS, "blender-animation", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
    os.path.join(SKILLS, "blender-export-pipelines", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import bind_mesh  # noqa: E402
import export_asset  # noqa: E402
import loop_check  # noqa: E402
import qa_check  # noqa: E402
import review_shots  # noqa: E402
import rig_check  # noqa: E402

NAME = "Lily"
SRC_FBX = os.path.join(REPO, "Lily.fbx")
X_SHIFT = 0.0074
TARGET_STUDS = 5.75

JOINTS = {
    "lower_torso": (0.0, -0.012, 0.410),
    "waist":       (0.0, -0.012, 0.492),
    "neck":        (0.0, -0.010, 0.680),
    "head_top":    (0.0, -0.005, 1.110),
    "shoulder":    (0.105, -0.004, 0.615),
    "elbow":       (0.192,  0.006, 0.518),
    "wrist":       (0.265, -0.014, 0.432),
    "hand_tip":    (0.326, -0.010, 0.388),
    "hip":         (0.065, -0.012, 0.390),
    "knee":        (0.065, -0.018, 0.215),
    "ankle":       (0.065, -0.012, 0.082),
    "foot_tip":    (0.065, -0.095, 0.028),
}

RELAX_POSE = {
    "ua_rx": -2.0, "ua_ry": 19.5, "ua_rz": -5.5,
    "la_rx": -2.5, "la_ry": 3.5,  "la_rz": -7.5,
    "ha_rx": -1.5, "ha_ry": -3.0, "ha_rz": -2.0,
}

IDLE = {
    "ut_rx": -2.1, "ut_ry": 1.2, "ut_rz": 1.8,
    "hd_rx": -2.0, "hd_ry": 4.0, "hd_rz": 5.5,
    "ua_breath_ry": -2.5, "ua_sway_rx": 1.5,
    "la_breath_ry": -1.9, "la_sway_rz": 2.0,
    "ha_breath_ry": 2.3,
}


def clean_mesh_geometry(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    zs = [v.co.z for v in ob.data.vertices]
    min_z = min(zs)
    for v in ob.data.vertices:
        v.co.x += X_SHIFT
        v.co.z -= min_z
    ob.data.update()

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bm.faces.ensure_lookup_table()
    tiny = [f for f in bm.faces if f.calc_area() < 1e-8]
    if tiny:
        bmesh.ops.delete(bm, geom=tiny, context="FACES")

    bm.normal_update()
    for _ in range(5):
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        seen_f = {}
        dup_f = []
        for f in bm.faces:
            key = tuple(sorted(v.index for v in f.verts))
            if key in seen_f:
                dup_f.append(f)
            else:
                seen_f[key] = f
        if dup_f:
            bmesh.ops.delete(bm, geom=dup_f, context="FACES")
            bm.normal_update()

        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        to_delete = set()
        for e in bm.edges:
            if len(e.link_faces) >= 3:
                fs = list(e.link_faces)
                best_pair = None
                best_score = -1e9
                for i in range(len(fs)):
                    for j in range(i + 1, len(fs)):
                        fa, fb = fs[i], fs[j]
                        da = next((1 if l.vert == e.verts[0] else -1) for l in fa.loops if l.edge == e)
                        db = next((1 if l.vert == e.verts[0] else -1) for l in fb.loops if l.edge == e)
                        opp_bonus = 2.0 if da != db else 0.0
                        dot_n = fa.normal.dot(fb.normal)
                        area_bonus = 0.2 * math.log10(max(1e-9, fa.calc_area() * fb.calc_area()))
                        score = opp_bonus + dot_n + area_bonus
                        if score > best_score:
                            best_score = score
                            best_pair = (fa, fb)
                for f in fs:
                    if f not in best_pair:
                        to_delete.add(f)
        if to_delete:
            bmesh.ops.delete(bm, geom=list(to_delete), context="FACES")
            bm.normal_update()
        else:
            break

    # Fix isolated flipped 2-face edges
    for _ in range(5):
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bad_edges = [e for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous]
        if not bad_edges:
            break
        flipped = set()
        for e in bad_edges:
            fa, fb = e.link_faces[0], e.link_faces[1]
            ba = sum(1 for ee in fa.edges if len(ee.link_faces) == 2 and not ee.is_contiguous)
            bb = sum(1 for ee in fb.edges if len(ee.link_faces) == 2 and not ee.is_contiguous)
            if ba > bb:
                flipped.add(fa)
            elif bb > ba:
                flipped.add(fb)
            else:
                flipped.add(fa if fa.calc_area() <= fb.calc_area() else fb)
        if flipped:
            bmesh.ops.reverse_faces(bm, faces=list(flipped))
            bm.normal_update()

    bm.edges.ensure_lookup_table()
    still_bad = [e for e in bm.edges if (len(e.link_faces) == 2 and not e.is_contiguous) or len(e.link_faces) > 2]
    if still_bad:
        bmesh.ops.split_edges(bm, edges=still_bad)

    # Remove exact overlapping coplanar z-fighting tri pairs via BVHTree (including folded shared-vert pairs!)
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromBMesh(bm, epsilon=0.001)
    zf_del = set()
    for i, j in bvh.overlap(bvh):
        if j <= i or i in zf_del or j in zf_del:
            continue
        fi, fj = bm.faces[i], bm.faces[j]
        if fi.normal.dot(fj.normal) > 0.98:
            ci, cj = fi.calc_center_median(), fj.calc_center_median()
            if abs((cj - ci).dot(fi.normal)) < 0.001:
                # Confirm actual 2D overlap (not just adjacent edge touching)
                shared = set(fi.verts) & set(fj.verts)
                if len(shared) == 0:
                    zf_del.add(i if fi.calc_area() <= fj.calc_area() else j)
                else:
                    # Check if a non-shared vertex of one lies inside or very close to the other
                    other_j = [v.co for v in fj.verts if v not in shared]
                    other_i = [v.co for v in fi.verts if v not in shared]
                    if (other_j and min((p - ci).length for p in other_j) < (max((v.co - ci).length for v in fi.verts) * 0.95)) or \
                       (other_i and min((p - cj).length for p in other_i) < (max((v.co - cj).length for v in fj.verts) * 0.95)):
                        zf_del.add(i if fi.calc_area() <= fj.calc_area() else j)
    if zf_del:
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in zf_del], context="FACES")

    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    bm.normal_update()
    bm.to_mesh(ob.data)
    bm.free()

    # Clear faceted FBX custom split normals & sharp_edge/sharp_face attributes so smooth shading is silky-smooth!
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if ob.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for aname in ("sharp_edge", "sharp_face"):
        if aname in ob.data.attributes:
            ob.data.attributes.remove(ob.data.attributes[aname])
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    while ob.data.color_attributes:
        ob.data.color_attributes.remove(ob.data.color_attributes[0])
    ob.data.update()


def extract_pbr_textures(ob):
    mat = ob.data.materials[0]
    mat.name = f"M_{NAME}"
    nt = mat.node_tree
    role_map = {}
    for n in nt.nodes:
        if n.type != "TEX_IMAGE" or not n.image:
            continue
        outs = [l.to_socket.name for l in n.outputs["Color"].links]
        outs_t = [l.to_node.type for l in n.outputs["Color"].links]
        if "Base Color" in outs:
            role_map["BC"] = (n, n.image, "sRGB")
        elif "NORMAL_MAP" in outs_t or "normal" in n.image.name.lower():
            role_map["N"] = (n, n.image, "Non-Color")
        elif "Roughness" in outs or "roughness" in n.image.name.lower():
            role_map["R"] = (n, n.image, "Non-Color")
        elif "Metallic" in outs or "metallic" in n.image.name.lower():
            role_map["M"] = (n, n.image, "Non-Color")

    saved = {}
    for suffix, (node, img, cs) in role_map.items():
        # Save packed image to disk cleanly
        out_path = os.path.join(TEX_DIR, f"T_{NAME}_{suffix}.png")
        img.filepath_raw = out_path
        img.file_format = "PNG"
        img.save()
        new_img = bpy.data.images.load(out_path, check_existing=False)
        new_img.name = f"T_{NAME}_{suffix}.png"
        new_img.colorspace_settings.name = cs
        node.image = new_img
        saved[suffix] = out_path

    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)
    return saved


def build_r15_armature():
    j = JOINTS
    arm_data = bpy.data.armatures.new(f"{NAME}_Rig")
    arm_data.display_type = "OCTAHEDRAL"
    arm_ob = bpy.data.objects.new(f"{NAME}_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_ob)
    arm_ob.show_in_front = True

    bpy.ops.object.select_all(action="DESELECT")
    arm_ob.select_set(True)
    bpy.context.view_layer.objects.active = arm_ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None, connect=False, deform=True):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        b.align_roll(Vector((0.0, -1.0, 0.0)))
        return b

    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.12), parent=None, connect=False, deform=False)
    lt_h = j["lower_torso"]
    add_bone("HumanoidRootNode", lt_h, (lt_h[0], lt_h[1], lt_h[2] + 0.06), parent="Root", connect=False, deform=False)
    add_bone("LowerTorso", j["lower_torso"], j["waist"], parent="HumanoidRootNode", connect=False, deform=True)
    add_bone("UpperTorso", j["waist"], j["neck"], parent="LowerTorso", connect=True, deform=True)
    add_bone("Head", j["neck"], j["head_top"], parent="UpperTorso", connect=True, deform=True)

    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        sh = (sx * j["shoulder"][0], j["shoulder"][1], j["shoulder"][2])
        el = (sx * j["elbow"][0],    j["elbow"][1],    j["elbow"][2])
        wr = (sx * j["wrist"][0],    j["wrist"][1],    j["wrist"][2])
        hd = (sx * j["hand_tip"][0], j["hand_tip"][1], j["hand_tip"][2])
        add_bone(f"{side}UpperArm", sh, el, parent="UpperTorso", connect=False, deform=True)
        add_bone(f"{side}LowerArm", el, wr, parent=f"{side}UpperArm", connect=True, deform=True)
        add_bone(f"{side}Hand",     wr, hd, parent=f"{side}LowerArm", connect=True, deform=True)

    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        hp = (sx * j["hip"][0],      j["hip"][1],      j["hip"][2])
        kn = (sx * j["knee"][0],     j["knee"][1],     j["knee"][2])
        an = (sx * j["ankle"][0],    j["ankle"][1],    j["ankle"][2])
        ft = (sx * j["foot_tip"][0], j["foot_tip"][1], j["foot_tip"][2])
        add_bone(f"{side}UpperLeg", hp, kn, parent="LowerTorso", connect=False, deform=True)
        add_bone(f"{side}LowerLeg", kn, an, parent=f"{side}UpperLeg", connect=True, deform=True)
        add_bone(f"{side}Foot",     an, ft, parent=f"{side}LowerLeg", connect=True, deform=True)

    c_main = arm_data.collections.new("R15_Body")
    c_root = arm_data.collections.new("Root")
    for b in eb:
        (c_root if b.name in ("Root", "HumanoidRootNode") else c_main).assign(b)

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm_ob


def dist_point_to_segment(p, a, b):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-12:
        return (p - a).length, 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length, t


def refine_lily_weights(ob, arm_ob):
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    j = JOINTS
    vgs = {g.name: g for g in ob.vertex_groups}
    for b in arm_ob.data.bones:
        if b.use_deform and b.name not in vgs:
            vgs[b.name] = ob.vertex_groups.new(name=b.name)
    gi_to_name = {g.index: g.name for g in ob.vertex_groups}

    def set_w(v_idx, wdict):
        for g in ob.vertex_groups:
            g.remove([v_idx])
        tot = sum(w for w in wdict.values() if w > 1e-4)
        if tot <= 1e-6:
            return
        for k, w in wdict.items():
            if w > 1e-4 and k in vgs:
                vgs[k].add([v_idx], w / tot, "REPLACE")

    arm_l_a = Vector(( j["shoulder"][0] + 0.010, j["shoulder"][1], j["shoulder"][2] - 0.008))
    arm_l_b = Vector(( j["hand_tip"][0],         j["hand_tip"][1], j["hand_tip"][2]))
    arm_r_a = Vector((-j["shoulder"][0] - 0.010, j["shoulder"][1], j["shoulder"][2] - 0.008))
    arm_r_b = Vector((-j["hand_tip"][0],         j["hand_tip"][1], j["hand_tip"][2]))

    all_arm_bones = {"LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand"}
    leg_bones = {"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"}

    sh_x = j["shoulder"][0]
    el_x = j["elbow"][0]
    wr_x = j["wrist"][0]

    for v in me.vertices:
        p = v.co
        x, y, z = p.x, p.y, p.z
        cur = {gi_to_name[g.group]: g.weight for g in v.groups if g.group in gi_to_name and g.weight > 1e-4}

        # 1. Rigid Head + Left side hair bun (extends down to z=0.665 behind left shoulder y > 0.025)
        is_side_bun = (x > 0.055 and y > 0.025 and z >= 0.660)
        if z >= 0.705 or is_side_bun:
            set_w(v.index, {"Head": 1.0})
            continue

        # 2. Smooth Neck blend
        r_neck = math.hypot(x, y + 0.010)
        if 0.665 <= z < 0.705 and r_neck < 0.085:
            t = (z - 0.665) / (0.705 - 0.665)
            set_w(v.index, {"Head": t, "UpperTorso": 1.0 - t})
            continue

        dl, _ = dist_point_to_segment(p, arm_l_a, arm_l_b)
        dr, _ = dist_point_to_segment(p, arm_r_a, arm_r_b)
        d_arm = min(dl, dr)

        # Skirt + Right leather pouch + Left potion bottles (z in [0.24, 0.495], |x| <= 0.195, far from arm)
        is_skirt_or_belt_props = (0.240 <= z <= 0.495) and (abs(x) <= 0.198) and (d_arm > 0.055)

        # True arm & hand vertices (unconditional past |x| > 0.200 for z in [0.32, 0.68] -> zero fingertip spikes!)
        on_arm = (not is_skirt_or_belt_props) and (0.310 <= z <= 0.680) and (
            (abs(x) > 0.200)
            or ((abs(x) > sh_x + 0.015) and (d_arm < 0.068))
        )

        # 3. Skirt, Belt Pouch, Potion Bottles & Lower Body -> ZERO arm/Head bleed!
        if not on_arm and z < 0.485:
            cleaned = {k: w for k, w in cur.items() if k not in all_arm_bones and k != "Head"}
            if is_skirt_or_belt_props:
                set_w(v.index, {"LowerTorso": 1.0})
            elif z < 0.445:
                cleaned.pop("UpperTorso", None)
                set_w(v.index, cleaned if cleaned else {"LowerTorso": 1.0})
            else:
                t_up = (z - 0.445) / (0.485 - 0.445) * 0.35
                set_w(v.index, {"LowerTorso": 1.0 - t_up, "UpperTorso": t_up})
            continue

        # 4. Arm & Hand isolation
        if on_arm:
            side = "Left" if x > 0 else "Right"
            allowed = {f"{side}UpperArm", f"{side}LowerArm", f"{side}Hand", "UpperTorso"}
            cleaned = {k: w for k, w in cur.items() if k in allowed}
            if abs(x) > sh_x + 0.052:
                cleaned.pop("UpperTorso", None)
            if abs(x) > wr_x + 0.008:
                set_w(v.index, {f"{side}Hand": 1.0})
            elif cleaned:
                set_w(v.index, cleaned)
            else:
                if abs(x) < el_x:
                    set_w(v.index, {f"{side}UpperArm": 1.0})
                elif abs(x) < wr_x:
                    set_w(v.index, {f"{side}LowerArm": 1.0})
                else:
                    set_w(v.index, {f"{side}Hand": 1.0})
            continue

        # 5. Core UpperTorso
        if 0.485 <= z < 0.705 and not on_arm:
            cleaned = {k: w for k, w in cur.items() if k not in leg_bones and k != "Head"}
            if abs(x) < sh_x - 0.025:
                for ak in all_arm_bones:
                    cleaned.pop(ak, None)
            if z < 0.520:
                t_up = 0.35 + (z - 0.485) / (0.520 - 0.485) * 0.65
                set_w(v.index, {"LowerTorso": 1.0 - t_up, "UpperTorso": t_up})
            else:
                set_w(v.index, cleaned if cleaned else {"UpperTorso": 1.0})

    bind_mesh.cleanup(ob, limit=4, clean=0.01)


def world_euler_to_bone_local_quat(arm_ob, bone_name, rx_deg, ry_deg, rz_deg):
    b = arm_ob.data.bones[bone_name]
    R_rest = b.matrix_local.to_3x3()
    R_delta = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    R_local = R_rest.inverted() @ R_delta @ R_rest
    q = R_local.to_quaternion()
    q.normalize()
    return q


def bake_relaxed_standing_rest_pose(ob, arm_ob):
    rp = RELAX_POSE
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)

    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        arm_ob.pose.bones[f"{side}UpperArm"].rotation_quaternion = world_euler_to_bone_local_quat(
            arm_ob, f"{side}UpperArm", rp["ua_rx"], sx * rp["ua_ry"], sx * rp["ua_rz"]
        )
        arm_ob.pose.bones[f"{side}LowerArm"].rotation_quaternion = world_euler_to_bone_local_quat(
            arm_ob, f"{side}LowerArm", rp["la_rx"], sx * rp["la_ry"], sx * rp["la_rz"]
        )
        arm_ob.pose.bones[f"{side}Hand"].rotation_quaternion = world_euler_to_bone_local_quat(
            arm_ob, f"{side}Hand", rp["ha_rx"], sx * rp["ha_ry"], sx * rp["ha_rz"]
        )
    bpy.context.view_layer.update()

    dg = bpy.context.evaluated_depsgraph_get()
    ob_eval = ob.evaluated_get(dg)
    me_eval = ob_eval.to_mesh()
    coords = np.empty(len(me_eval.vertices) * 3, dtype=np.float32)
    me_eval.vertices.foreach_get("co", coords)
    ob_eval.to_mesh_clear()
    ob.data.vertices.foreach_set("co", coords)
    ob.data.update()

    bpy.ops.object.select_all(action="DESELECT")
    arm_ob.select_set(True)
    bpy.context.view_layer.objects.active = arm_ob
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm_ob.data.edit_bones:
        b.align_roll(Vector((0.0, -1.0, 0.0)))
    bpy.ops.object.mode_set(mode="OBJECT")

    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def key_bone_channel(cb, bone_name, frames, quats):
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


def author_upper_body_idle(arm_ob):
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1.0

    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)

    act_name = f"{NAME}_Idle"
    act = bpy.data.actions.new(act_name)
    act.use_fake_user = True
    act.use_cyclic = True

    arm_ob.animation_data_create()
    arm_ob.animation_data.action = act
    slot = act.slots.new(id_type="OBJECT", name=arm_ob.name)
    arm_ob.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    N_PERIOD = 90
    frames = list(range(1, N_PERIOD + 2))
    ip = IDLE

    def th(f):
        return 2.0 * math.pi * ((f - 1) / float(N_PERIOD))

    ut_q = [world_euler_to_bone_local_quat(
        arm_ob, "UpperTorso",
        rx_deg=ip["ut_rx"] * math.sin(2.0 * th(f) - 0.30),
        ry_deg=ip["ut_ry"] * math.sin(th(f) - 0.20),
        rz_deg=ip["ut_rz"] * math.sin(th(f) - 0.15),
    ) for f in frames]
    key_bone_channel(cb, "UpperTorso", frames, ut_q)

    hd_q = [world_euler_to_bone_local_quat(
        arm_ob, "Head",
        rx_deg=ip["hd_rx"] * math.sin(2.0 * th(f) - 0.65) - 0.8,
        ry_deg=ip["hd_ry"] * math.sin(th(f) - 0.45),
        rz_deg=ip["hd_rz"] * math.sin(th(f) - 0.35),
    ) for f in frames]
    key_bone_channel(cb, "Head", frames, hd_q)

    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        ua_q, la_q, ha_q = [], [], []
        for f in frames:
            t = th(f)
            breath = math.sin(2.0 * t - 0.55)
            sway = math.sin(t - 0.40)
            ua_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}UpperArm",
                rx_deg=ip["ua_sway_rx"] * sway * sx,
                ry_deg=sx * (ip["ua_breath_ry"] * breath),
                rz_deg=-sx * (1.2 * breath),
            ))
            la_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}LowerArm",
                rx_deg=-1.2 * math.sin(2.0 * t - 0.90),
                ry_deg=sx * (ip["la_breath_ry"] * math.sin(2.0 * t - 0.90)),
                rz_deg=-sx * (ip["la_sway_rz"] * math.sin(t - 0.70)),
            ))
            ha_q.append(world_euler_to_bone_local_quat(
                arm_ob, f"{side}Hand",
                rx_deg=-1.4 * math.sin(2.0 * t - 1.20),
                ry_deg=sx * (ip["ha_breath_ry"] * math.sin(2.0 * t - 1.20)),
                rz_deg=-sx * (1.6 * math.sin(t - 1.00)),
            ))
        key_bone_channel(cb, f"{side}UpperArm", frames, ua_q)
        key_bone_channel(cb, f"{side}LowerArm", frames, la_q)
        key_bone_channel(cb, f"{side}Hand",     frames, ha_q)

    ad = arm_ob.animation_data
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    tr = ad.nla_tracks.new()
    tr.name = "CLIP_Idle"
    strip = tr.strips.new(name=act_name, start=1, action=act)
    strip.action_frame_start = 1
    strip.action_frame_end = 91
    strip.frame_end = 91
    if hasattr(strip, "action_slot"):
        strip.action_slot = slot
    tr.mute = True

    ad.action = act
    ad.action_slot = slot
    scene.frame_start = 1
    scene.frame_end = 90
    scene.frame_set(1)
    return act


def export_roblox_clip_json(arm_ob, act, out_json, height_m):
    """Export ALL 8 moving upper-body bones on EVERY frame (1..91 step 3 = 31 frames)
    so ImportedNPCMotion lerps smoothly without ever snapping to identity; legs & LowerTorso stay 0 deg!"""
    scene = bpy.context.scene
    arm_ob.animation_data.action = act
    if act.slots:
        arm_ob.animation_data.action_slot = act.slots[0]
    arm_ob.data.pose_position = "POSE"

    moving_bones = [
        "UpperTorso", "Head",
        "LeftUpperArm", "LeftLowerArm", "LeftHand",
        "RightUpperArm", "RightLowerArm", "RightHand",
    ]
    all_deform = [b.name for b in arm_ob.data.bones if b.use_deform]
    roblox_scale = TARGET_STUDS / max(0.1, height_m)
    frames = list(range(1, 92, 3))
    assert frames[-1] == 91

    rows = []
    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        t = round((f - 1) / 30.0, 4)
        pose = {}
        bones_this_frame = all_deform if f in (1, 91) else moving_bones
        for bname in bones_this_frame:
            pb = arm_ob.pose.bones[bname]
            m = pb.matrix_basis
            pose[bname] = [
                round(m[0][3] * roblox_scale, 5),
                round(m[1][3] * roblox_scale, 5),
                round(m[2][3] * roblox_scale, 5),
                round(m[0][0], 4), round(m[0][1], 4), round(m[0][2], 4),
                round(m[1][0], 4), round(m[1][1], 4), round(m[1][2], 4),
                round(m[2][0], 4), round(m[2][1], 4), round(m[2][2], 4),
            ]
        rows.append([t, pose])

    with open(out_json, "w", encoding="utf-8") as fp:
        json.dump(rows, fp, separators=(",", ":"))
    return {"path": out_json, "bytes": os.path.getsize(out_json), "frames": len(rows)}


def verify_glb_binary(glb_path):
    with open(glb_path, "rb") as f:
        magic, ver, length = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF"
        clen, _ = struct.unpack("<II", f.read(8))
        doc = json.loads(f.read(clen))
    has_c0 = any(k.startswith("COLOR_") for m in doc.get("meshes", []) for p in m.get("primitives", []) for k in p.get("attributes", {}))
    return {
        "file_bytes": os.path.getsize(glb_path),
        "color_0": "PRESENT" if has_c0 else "ABSENT",
        "meshes": len(doc.get("meshes", [])),
        "materials": len(doc.get("materials", [])),
        "images": len(doc.get("images", [])),
        "skins": len(doc.get("skins", [])),
        "animations": [a.get("name") for a in doc.get("animations", [])],
    }


def setup_studio_and_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.06

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.95, 0.92, 0.87, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    col = bpy.data.collections.new("Studio_Lookdev")
    scene.collection.children.link(col)
    for lname, loc, energy, color, sz in [
        ("KeyLight",  ( 1.4, -2.2, 2.0), 145.0, (1.00, 0.97, 0.92), 1.4),
        ("FillLight", (-1.8, -1.5, 1.1),  85.0, (0.96, 0.96, 1.00), 1.6),
        ("RimLight",  ( 0.2,  2.2, 1.9), 100.0, (1.00, 0.95, 0.90), 1.2),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy; ld.color = color; ld.size = sz
        lo = bpy.data.objects.new(lname, ld)
        col.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0.0, 0.0, 0.58)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("StudioCam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("StudioCam", cam_d)
    col.objects.link(cam)
    scene.camera = cam

    # 3x2 IDLE Sheet
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"
    cam.location = Vector((0.35, -2.15, 0.63))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.57)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    tiles = []
    for f in (1, 16, 31, 46, 61, 76):
        scene.frame_set(f)
        p = os.path.join(SCRATCH, f"{NAME}_idle_f{f:02d}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    sheet = np.concatenate([np.concatenate(tiles[3:], axis=1), np.concatenate(tiles[:3], axis=1)], axis=0)
    sh = bpy.data.images.new(f"{NAME}_Idle_Sheet", width=sheet.shape[1], height=sheet.shape[0], alpha=False)
    sh.pixels.foreach_set(sheet.ravel())
    idle_path = os.path.join(RND_DIR, f"{NAME}_Idle_Sheet.png")
    sh.filepath_raw = idle_path; sh.file_format = "PNG"; sh.save()
    bpy.data.images.remove(sh)

    # 2x2 Turnaround
    scene.frame_set(1)
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    t_tiles = []
    for tag, pos_c, tgt_c in [
        ("front", Vector((0.0,  -2.15, 0.62)), Vector((0.0, 0.0, 0.56))),
        ("3q",    Vector((1.20, -1.78, 0.68)), Vector((0.0, 0.0, 0.56))),
        ("side",  Vector((2.15,  0.00, 0.62)), Vector((0.0, 0.0, 0.56))),
        ("back",  Vector((0.0,   2.15, 0.62)), Vector((0.0, 0.0, 0.56))),
    ]:
        cam.location = pos_c
        cam.rotation_euler = (tgt_c - pos_c).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(SCRATCH, f"{NAME}_turn_{tag}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        t_tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    t_sheet = np.concatenate([np.concatenate([t_tiles[2], t_tiles[3]], axis=1), np.concatenate([t_tiles[0], t_tiles[1]], axis=1)], axis=0)
    ts = bpy.data.images.new(f"{NAME}_Turnaround", width=t_sheet.shape[1], height=t_sheet.shape[0], alpha=False)
    ts.pixels.foreach_set(t_sheet.ravel())
    turn_path = os.path.join(RND_DIR, f"{NAME}_Turnaround.png")
    ts.filepath_raw = turn_path; ts.file_format = "PNG"; ts.save()
    bpy.data.images.remove(ts)

    cam.location = Vector((0.85, -1.95, 0.68))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    wire_path = os.path.join(RND_DIR, f"{NAME}_QA_Wire.png")
    review_shots.run(objects=[NAME], out=wire_path, views=["front", "right", "back", "three_quarter"], mode="wire", res=512)
    for vtag in ("front", "right", "back", "three_quarter"):
        tp = os.path.join(RND_DIR, f"{NAME}_QA_Wire_{vtag}.png")
        if os.path.exists(tp):
            os.remove(tp)
    return {"idle_sheet": idle_path, "turnaround": turn_path, "qa_wire": wire_path}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=SRC_FBX)

    ob = [o for o in bpy.data.objects if o.type == "MESH"][0]
    ob.name = NAME
    ob.data.name = NAME

    clean_mesh_geometry(ob)
    tex_paths = extract_pbr_textures(ob)
    arm_ob = build_r15_armature()
    bind_rep = bind_mesh.run(armature=arm_ob.name, meshes=[NAME], method="auto", limit=4, clean=0.01)
    refine_lily_weights(ob, arm_ob)
    bake_relaxed_standing_rest_pose(ob, arm_ob)
    act = author_upper_body_idle(arm_ob)

    scene = bpy.context.scene
    arm_ob.data.pose_position = "REST"
    bpy.context.view_layer.update()
    qa_roblox = qa_check.run(objects=[NAME], profile="roblox")
    qa_game = qa_check.run(objects=[NAME], profile="game")

    arm_ob.data.pose_position = "POSE"
    scene.frame_set(1)
    bpy.context.view_layer.update()
    rc_roblox = rig_check.run(armature=arm_ob.name, meshes=[NAME], profile="roblox", limit=4)
    lc_idle = loop_check.run(object=arm_ob.name, action=act.name, frames=[1, 91], tol_deg=0.5, tol_m=0.001)

    leg_lock_bones = ["Root", "HumanoidRootNode", "LowerTorso",
                      "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
                      "RightUpperLeg", "RightLowerLeg", "RightFoot"]
    max_leg_deg = 0.0
    max_leg_m = 0.0
    for f in (1, 16, 31, 46, 61, 76, 91):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for bname in leg_lock_bones:
            pb = arm_ob.pose.bones[bname]
            max_leg_deg = max(max_leg_deg, math.degrees(pb.rotation_quaternion.angle))
            max_leg_m = max(max_leg_m, pb.location.length)

    glb_path = os.path.join(EXP_DIR, f"{NAME}.glb")
    fbx_path = os.path.join(EXP_DIR, f"{NAME}_Idle.fbx")
    json_path = os.path.join(EXP_DIR, f"{NAME}_Idle_RobloxClip.json")
    upload_glb_path = os.path.join(EXP_DIR, f"{NAME}_Upload.glb")

    scene.frame_start = 1
    scene.frame_end = 91
    export_asset.run(preset="roblox_gltf", objects=[arm_ob.name, NAME], out=glb_path)
    export_asset.run(preset="roblox", objects=[arm_ob.name, NAME], out=fbx_path)
    scene.frame_end = 90
    scene.frame_set(1)

    glb_bin = verify_glb_binary(glb_path)
    height_m = max(v.co.z for v in ob.data.vertices) - min(v.co.z for v in ob.data.vertices)
    clip_rep = export_roblox_clip_json(arm_ob, act, json_path, height_m)

    renders = setup_studio_and_render(scene)
    bpy.ops.file.pack_all()
    blend_path = os.path.join(OUT_DIR, f"{NAME}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    if os.path.exists(blend_path + "1"):
        os.remove(blend_path + "1")

    # Export compact <20MB Upload GLB (1024x1024 PBR maps for Open Cloud)
    for img in bpy.data.images:
        if img.source == "FILE" and (img.size[0] > 1024 or img.size[1] > 1024):
            img.scale(1024, 1024)
    scene.frame_start = 1
    scene.frame_end = 91
    export_asset.run(preset="roblox_gltf", objects=[arm_ob.name, NAME], out=upload_glb_path)
    upload_bin = verify_glb_binary(upload_glb_path)

    # Round-trip verify FBX
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    bpy.context.view_layer.update()
    rt_arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    rt_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    fbx_rt = {
        "armatures": [{"name": a.name, "scale": [round(v, 4) for v in a.scale], "bones": len(a.data.bones)} for a in rt_arms],
        "meshes": [{"name": m.name, "dims": [round(v, 4) for v in m.dimensions], "verts": len(m.data.vertices)} for m in rt_meshes],
        "actions": [a.name for a in bpy.data.actions],
    }

    summary = {
        "name": NAME,
        "blend": {"path": blend_path, "bytes": os.path.getsize(blend_path)},
        "glb": glb_bin,
        "upload_glb": upload_bin,
        "fbx": {"path": fbx_path, "bytes": os.path.getsize(fbx_path), "roundtrip": fbx_rt},
        "clip_json": clip_rep,
        "textures": tex_paths,
        "renders": renders,
        "bind": bind_rep,
        "qa_roblox": {"pass": qa_roblox["pass"], "errors": qa_roblox["errors"], "warnings": qa_roblox["warnings"], "metrics": qa_roblox["objects"][NAME]},
        "qa_game": {"pass": qa_game["pass"], "errors": qa_game["errors"], "warnings": qa_game["warnings"]},
        "rig_check": {"pass": rc_roblox["pass"], "errors": rc_roblox["errors"], "warnings": rc_roblox["warnings"]},
        "loop_check": lc_idle,
        "leg_lock_check": {"max_leg_deg": round(max_leg_deg, 6), "max_leg_m": round(max_leg_m, 6)},
    }
    out_sum = os.path.join(SCRATCH, "lily_summary.json")
    with open(out_sum, "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)
    print("@@LILY_DONE@@", out_sum, flush=True)


if __name__ == "__main__":
    main()
