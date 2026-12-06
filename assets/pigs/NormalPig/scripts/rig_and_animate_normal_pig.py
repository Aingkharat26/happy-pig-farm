"""Rig and animate the stylized 3D Normal Pig in Blender 5.3.

Dynamically inspects the mesh and connected anatomical islands from
`NormalPig_Mesh.blend`, builds a clean 24-bone game-ready quadruped Armature
(`NormalPig_Armature`), applies anatomy-aware smooth skinning weights
(normalized, <=4 influences, 0 unweighted, 100% rigid eyes, detachment-proof
ears/snout/hooves/tail, symmetric L/R weights, 0 weights on Root), authors
3 seamless 30 fps looping animations (`Idle`, `Walk`, `HappyHop`) using the
Blender 5.3 layered Action / slot / channelbag API, pushes all 3 clips to NLA
tracks, verifies with `rig_check.py` and `loop_check.py`, saves `NormalPig.blend`,
and optionally renders a 3-pose visual QA contact sheet.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P rig_and_animate_normal_pig.py -- \
      --in NormalPig_Mesh.blend --out NormalPig.blend [--poses-render poses.png]
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from bpy_extras import anim_utils
from mathutils import Quaternion, Vector
from mathutils.kdtree import KDTree

SKILLS_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills"
RIG_SCRIPTS = os.path.join(SKILLS_DIR, "blender-character-rigging", "scripts")
ANIM_SCRIPTS = os.path.join(SKILLS_DIR, "blender-animation", "scripts")

DEFAULT_IN = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\pigs\NormalPig\NormalPig_Mesh.blend"
DEFAULT_OUT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\pigs\NormalPig\NormalPig.blend"

ARMATURE_NAME = "NormalPig_Armature"

MIRROR_BONE_MAP = {
    "Ear_L": "Ear_R",
    "Ear_R": "Ear_L",
    "Leg_FL_Upper": "Leg_FR_Upper",
    "Leg_FR_Upper": "Leg_FL_Upper",
    "Leg_FL_Lower": "Leg_FR_Lower",
    "Leg_FR_Lower": "Leg_FL_Lower",
    "Hoof_FL": "Hoof_FR",
    "Hoof_FR": "Hoof_FL",
    "Leg_BL_Upper": "Leg_BR_Upper",
    "Leg_BR_Upper": "Leg_BL_Upper",
    "Leg_BL_Lower": "Leg_BR_Lower",
    "Leg_BR_Lower": "Leg_BL_Lower",
    "Hoof_BL": "Hoof_BR",
    "Hoof_BR": "Hoof_BL",
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Rig and animate NormalPig in Blender 5.3")
    p.add_argument("--in", dest="in_path", default=DEFAULT_IN)
    p.add_argument("--out", dest="out_path", default=DEFAULT_OUT)
    p.add_argument("--poses-render", dest="poses_render", default=None)
    p.add_argument("--inspect-only", action="store_true")
    return p.parse_args(argv)


def ensure_object_mode():
    if bpy.context.mode != "OBJECT":
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            pass


def get_pig_meshes():
    """Return all pig MESH objects, excluding anything inside a References collection."""
    ref_objs = set()
    for col in bpy.data.collections:
        if "ref" in col.name.lower():
            for o in col.all_objects:
                ref_objs.add(o.name)
    meshes = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        if o.name in ref_objs:
            continue
        if "ref" in o.name.lower() or "backdrop" in o.name.lower() or "floor" in o.name.lower():
            continue
        meshes.append(o)
    return meshes


def _get_connected_islands(ob):
    """Return list of dicts with vertex indices, world center, and world bbox for each island."""
    me = ob.data
    mw = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    visited = [False] * len(bm.verts)
    islands = []
    for v in bm.verts:
        if visited[v.index]:
            continue
        stack = [v]
        visited[v.index] = True
        comp = []
        while stack:
            cur = stack.pop()
            comp.append(cur.index)
            for e in cur.link_edges:
                other = e.other_vert(cur)
                if not visited[other.index]:
                    visited[other.index] = True
                    stack.append(other)
        pts = [mw @ me.vertices[i].co for i in comp]
        bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        cen = sum(pts, Vector((0.0, 0.0, 0.0))) / len(pts)
        islands.append({
            "verts": set(comp),
            "count": len(comp),
            "center": cen,
            "min": bmin,
            "max": bmax,
            "dims": bmax - bmin,
        })
    bm.free()
    islands.sort(key=lambda d: -d["count"])
    return islands


def classify_islands(ob):
    """Dynamically classify anatomical connected islands of NormalPig_Mesh."""
    islands = _get_connected_islands(ob)
    if not islands:
        raise RuntimeError(f"No vertices in {ob.name}")

    # Overall mesh bounds
    all_min = Vector((
        min(d["min"].x for d in islands),
        min(d["min"].y for d in islands),
        min(d["min"].z for d in islands),
    ))
    all_max = Vector((
        max(d["max"].x for d in islands),
        max(d["max"].y for d in islands),
        max(d["max"].z for d in islands),
    ))
    W, D, H = all_max.x - all_min.x, all_max.y - all_min.y, all_max.z - all_min.z

    # Largest spatial-extent island is always the main body+head+legs
    body_isl = max(islands, key=lambda d: d["dims"].x * d["dims"].y * d["dims"].z)
    parts = {"body": body_isl}
    others = [d for d in islands if d is not body_isl]

    # Hooves: islands touching the ground (min.z < 0.02 * H and max.z < 0.20 * H)
    hoof_isls = [d for d in others if d["min"].z < all_min.z + 0.02 * H and d["max"].z < all_min.z + 0.22 * H]
    if len(hoof_isls) == 4:
        mid_hoof_y = sum(d["center"].y for d in hoof_isls) / 4.0
        for d in hoof_isls:
            tag = ("F" if d["center"].y < mid_hoof_y else "B") + ("L" if d["center"].x >= 0 else "R")
            parts[f"hoof_{tag.lower()}"] = d
        others = [d for d in others if d not in hoof_isls]

    # Tail: island furthest in +Y (center.y > body max.y - 0.08 * D)
    tail_cands = [d for d in others if d["center"].y > all_max.y - 0.18 * D and abs(d["center"].x) < 0.15 * W]
    if tail_cands:
        tail_isl = max(tail_cands, key=lambda d: d["max"].y)
        parts["tail"] = tail_isl
        others.remove(tail_isl)

    # Snout: island furthest in -Y centered on X=0
    snout_cands = [d for d in others if d["min"].y < all_min.y + 0.08 * D and abs(d["center"].x) < 0.12 * W]
    if snout_cands:
        snout_isl = min(snout_cands, key=lambda d: d["min"].y)
        parts["snout"] = snout_isl
        others.remove(snout_isl)

    # Ears: high-Z symmetric pair (center.z > all_min.z + 0.78 * H)
    ear_cands = [d for d in others if d["center"].z > all_min.z + 0.78 * H and abs(d["center"].x) > 0.12 * W]
    for d in ear_cands:
        if d["center"].x > 0:
            parts["ear_l"] = d
        else:
            parts["ear_r"] = d
        others.remove(d)

    # Eyes: remaining small compact symmetric pair in upper-front head
    eye_cands = [
        d for d in others
        if abs(d["center"].x) > 0.06 * W
        and d["center"].y < body_isl["center"].y
        and d["center"].z > all_min.z + 0.50 * H
    ]
    for d in eye_cands:
        if d["center"].x > 0:
            parts["eye_l"] = d
        else:
            parts["eye_r"] = d

    return parts, all_min, all_max


def analyze_pig_geometry(meshes):
    """Compute exact anatomical landmarks from the classified islands and main body profile."""
    main_ob = max(meshes, key=lambda o: len(o.data.vertices))
    parts, all_min, all_max = classify_islands(main_ob)
    W, D, H = all_max.x - all_min.x, all_max.y - all_min.y, all_max.z - all_min.z

    # Exact symmetrized leg coordinates from hoof islands
    h_fl = parts["hoof_fl"]
    h_fr = parts["hoof_fr"]
    h_bl = parts["hoof_bl"]
    h_br = parts["hoof_br"]

    front_leg_x = 0.5 * (abs(h_fl["center"].x) + abs(h_fr["center"].x))
    front_leg_y = 0.5 * (h_fl["center"].y + h_fr["center"].y)
    back_leg_x = 0.5 * (abs(h_bl["center"].x) + abs(h_br["center"].x))
    back_leg_y = 0.5 * (h_bl["center"].y + h_br["center"].y)
    z_hoof_top = 0.25 * (h_fl["max"].z + h_fr["max"].z + h_bl["max"].z + h_br["max"].z)

    # True belly bottom & back top along the narrow centerline |x| < 0.035 between front & back legs
    me = main_ob.data
    mw = main_ob.matrix_world
    body_verts = parts["body"]["verts"]
    center_pts = [
        mw @ me.vertices[i].co
        for i in body_verts
        if abs((mw @ me.vertices[i].co).x) < 0.04
        and (front_leg_y + 0.06) < (mw @ me.vertices[i].co).y < (back_leg_y - 0.06)
    ]
    z_belly = min((p.z for p in center_pts if p.z < 0.5 * H), default=0.15 * H)
    z_back_top = max((p.z for p in center_pts if p.z >= 0.5 * H), default=0.82 * H)
    z_torso_mid = 0.46 * H if abs(z_back_top - z_belly) < 0.2 else (z_belly + 0.48 * (z_back_top - z_belly))

    # Leg joint Z positions
    z_leg_upper_head = z_belly + 0.135 * H     # ~0.285 m (cleanly inside shoulder/hip volume)
    z_leg_knee = 0.5 * (z_leg_upper_head + z_hoof_top)  # ~0.188 m
    z_leg_ankle = z_hoof_top - 0.004           # ~0.088 m (right at top collar of hoof)
    z_hoof_tip = all_min.z + 0.008             # ~0.008 m

    # Snout
    snout = parts["snout"]
    snout_base_y = snout["max"].y
    snout_tip_y = snout["min"].y + 0.008
    snout_z = snout["center"].z

    # Eyes
    eye_l = parts["eye_l"]
    eye_r = parts["eye_r"]
    eye_z = 0.5 * (eye_l["center"].z + eye_r["center"].z)
    eye_y = 0.5 * (eye_l["center"].y + eye_r["center"].y)

    # Ears (symmetrized from Ear_L and Ear_R islands)
    ear_l = parts["ear_l"]
    ear_r = parts["ear_r"]
    # Ear root sits right where ear joins the upper skull (~30% from inner min_x to max_x, lower-mid Z)
    ear_min_x = 0.5 * (ear_l["min"].x + abs(ear_r["max"].x))
    ear_max_x = 0.5 * (ear_l["max"].x + abs(ear_r["min"].x))
    ear_root_x = ear_min_x + 0.28 * (ear_max_x - ear_min_x)   # ~0.184 m
    ear_tip_x = ear_max_x - 0.14 * (ear_max_x - ear_min_x)    # ~0.339 m
    ear_root_y = ear_l["center"].y + 0.032                     # ~-0.265 m
    ear_tip_y = ear_l["center"].y - 0.025                      # ~-0.322 m
    ear_root_z = ear_l["min"].z + 0.30 * (ear_l["max"].z - ear_l["min"].z)  # ~0.816 m
    ear_tip_z = ear_l["max"].z - 0.20 * (ear_l["max"].z - ear_l["min"].z)   # ~0.948 m

    # Tail (from Tail island)
    tail = parts["tail"]
    tail_base_y = tail["min"].y + 0.014
    tail_tip_y = tail["max"].y - 0.004
    # Sort tail vertices by Y to follow its rising curl centerline
    tail_pts = sorted((mw @ me.vertices[i].co for i in tail["verts"]), key=lambda p: p.y)
    n_t = max(1, len(tail_pts) // 5)
    t_z1 = sum(p.z for p in tail_pts[:n_t]) / n_t
    t_z2 = tail["center"].z
    t_z3 = sum(p.z for p in tail_pts[-n_t:]) / n_t

    # Spine & Head chain along X=0
    pelvis_head = Vector((0.0, back_leg_y, z_torso_mid - 0.01))
    spine_head = Vector((0.0, 0.5 * (back_leg_y + front_leg_y), z_torso_mid))
    chest_head = Vector((0.0, front_leg_y + 0.015, z_torso_mid + 0.015))
    neck_head = Vector((0.0, front_leg_y - 0.090, z_torso_mid + 0.075))
    head_head = Vector((0.0, front_leg_y - 0.165, snout_z + 0.030))
    head_tail = Vector((0.0, front_leg_y - 0.205, eye_z + 0.155))

    landmarks = {
        "main_ob_name": main_ob.name,
        "parts": parts,
        "bbox": {
            "min": [round(all_min.x, 4), round(all_min.y, 4), round(all_min.z, 4)],
            "max": [round(all_max.x, 4), round(all_max.y, 4), round(all_max.z, 4)],
            "dims": [round(W, 4), round(D, 4), round(H, 4)],
        },
        "z_belly": z_belly,
        "z_back_top": z_back_top,
        "z_hoof_top": z_hoof_top,
        "front_leg": (front_leg_x, front_leg_y),
        "back_leg": (back_leg_x, back_leg_y),
        "leg_z": (z_leg_upper_head, z_leg_knee, z_leg_ankle, z_hoof_tip),
        "pelvis_head": pelvis_head,
        "spine_head": spine_head,
        "chest_head": chest_head,
        "neck_head": neck_head,
        "head_head": head_head,
        "head_tail": head_tail,
        "snout_head": Vector((0.0, snout_base_y, snout_z)),
        "snout_tail": Vector((0.0, snout_tip_y, snout_z)),
        "ear_l_head": Vector((ear_root_x, ear_root_y, ear_root_z)),
        "ear_l_tail": Vector((ear_tip_x, ear_tip_y, ear_tip_z)),
        "tail_1_head": Vector((0.0, tail_base_y, t_z1)),
        "tail_2_head": Vector((0.0, tail_base_y + 0.35 * (tail_tip_y - tail_base_y), 0.5 * (t_z1 + t_z2))),
        "tail_3_head": Vector((0.0, tail_base_y + 0.70 * (tail_tip_y - tail_base_y), 0.5 * (t_z2 + t_z3))),
        "tail_3_tail": Vector((0.0, tail_tip_y, t_z3)),
        "tail_base_y": tail_base_y,
        "snout_base_y": snout_base_y,
        "eye_z": eye_z,
        "eye_y": eye_y,
    }
    return landmarks


def build_armature(lm, meshes):
    """Create the clean 24-bone quadruped game armature `NormalPig_Armature`."""
    ensure_object_mode()

    old = bpy.data.objects.get(ARMATURE_NAME)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_data = bpy.data.armatures.get(ARMATURE_NAME)
    if old_data:
        bpy.data.armatures.remove(old_data)

    arm_data = bpy.data.armatures.new(ARMATURE_NAME)
    arm_data.display_type = "OCTAHEDRAL"
    arm_data.show_names = True
    arm_obj = bpy.data.objects.new(ARMATURE_NAME, arm_data)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)
    arm_obj.scale = (1.0, 1.0, 1.0)
    arm_obj.show_in_front = True

    # Link into the same collection as the pig mesh (e.g. `NormalPig`) for clean scene organization
    target_col = meshes[0].users_collection[0] if meshes and meshes[0].users_collection else bpy.context.scene.collection
    target_col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)

    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False, deform=True, roll_target=Vector((0, 0, 1))):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if (b.tail - b.head).length < 1e-3:
            b.tail = b.head + Vector((0.0, -0.05, 0.0))
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connect
        b.use_deform = deform
        b.align_roll(roll_target)
        return b

    # 1. Root (at world origin 0,0,0, Y-forward, non-deforming)
    add_bone("Root", (0.0, 0.0, 0.0), (0.0, -0.18, 0.0), parent=None, connect=False, deform=False,
             roll_target=Vector((0, 0, 1)))

    # 2. Spine & Head chain
    add_bone("Pelvis", lm["pelvis_head"], lm["spine_head"], parent="Root", connect=False, deform=True)
    add_bone("Spine", lm["spine_head"], lm["chest_head"], parent="Pelvis", connect=True, deform=True)
    add_bone("Chest", lm["chest_head"], lm["neck_head"], parent="Spine", connect=True, deform=True)
    add_bone("Neck", lm["neck_head"], lm["head_head"], parent="Chest", connect=True, deform=True)
    add_bone("Head", lm["head_head"], lm["head_tail"], parent="Neck", connect=True, deform=True)

    # 3. Snout & Ears (children of Head)
    add_bone("Snout", lm["snout_head"], lm["snout_tail"], parent="Head", connect=False, deform=True)

    el_h = lm["ear_l_head"]
    el_t = lm["ear_l_tail"]
    add_bone("Ear_L", el_h, el_t, parent="Head", connect=False, deform=True, roll_target=Vector((0, 0, 1)))
    add_bone(
        "Ear_R",
        Vector((-el_h.x, el_h.y, el_h.z)),
        Vector((-el_t.x, el_t.y, el_t.z)),
        parent="Head",
        connect=False,
        deform=True,
        roll_target=Vector((0, 0, 1)),
    )

    # 4. Tail chain (children of Pelvis)
    add_bone("Tail_1", lm["tail_1_head"], lm["tail_2_head"], parent="Pelvis", connect=False, deform=True)
    add_bone("Tail_2", lm["tail_2_head"], lm["tail_3_head"], parent="Tail_1", connect=True, deform=True)
    add_bone("Tail_3", lm["tail_3_head"], lm["tail_3_tail"], parent="Tail_2", connect=True, deform=True)

    # 5. Legs & Hooves (FL/FR children of Chest, BL/BR children of Pelvis)
    z_up, z_knee, z_ankle, z_tip = lm["leg_z"]
    fl_x, fl_y = lm["front_leg"]
    bl_x, bl_y = lm["back_leg"]

    leg_specs = [
        ("FL", +fl_x, fl_y, "Chest", +0.008),
        ("FR", -fl_x, fl_y, "Chest", +0.008),
        ("BL", +bl_x, bl_y, "Pelvis", -0.008),
        ("BR", -bl_x, bl_y, "Pelvis", -0.008),
    ]
    leg_roll = Vector((0, -1, 0))
    for tag, lx, ly, parent_name, knee_y_off in leg_specs:
        p_hip = Vector((lx, ly, z_up))
        p_knee = Vector((lx, ly + knee_y_off, z_knee))
        p_ankle = Vector((lx, ly, z_ankle))
        p_hoof = Vector((lx, ly - 0.022, z_tip))
        add_bone(f"Leg_{tag}_Upper", p_hip, p_knee, parent=parent_name, connect=False, deform=True, roll_target=leg_roll)
        add_bone(f"Leg_{tag}_Lower", p_knee, p_ankle, parent=f"Leg_{tag}_Upper", connect=True, deform=True, roll_target=leg_roll)
        add_bone(f"Hoof_{tag}", p_ankle, p_hoof, parent=f"Leg_{tag}_Lower", connect=True, deform=True, roll_target=leg_roll)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Organize into Blender 5.x Bone Collections
    coll_deform = arm_data.collections.new("Deform")
    coll_root = arm_data.collections.new("Root")
    for b in arm_data.bones:
        if b.use_deform:
            coll_deform.assign(b)
        else:
            coll_root.assign(b)

    # Set all pose bones to QUATERNION rotation mode
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"

    # Verify mirrored roll on L/R pairs
    for a_name, b_name in MIRROR_BONE_MAP.items():
        if a_name < b_name:
            za = arm_data.bones[a_name].z_axis
            zb = arm_data.bones[b_name].z_axis
            if abs(za.x + zb.x) > 0.05 or abs(za.y - zb.y) > 0.05 or abs(za.z - zb.z) > 0.05:
                print(f"[WARN] Mirrored roll mismatch {a_name}/{b_name}: {za} vs {zb}")

    return arm_obj


def _point_to_segment_dist(p, a, b):
    ab = b - a
    len_sq = ab.length_squared
    if len_sq < 1e-10:
        return (p - a).length, 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / len_sq))
    proj = a + t * ab
    return (p - proj).length, t


def _smoothstep(edge0, edge1, x):
    if abs(edge1 - edge0) < 1e-8:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _set_vert_weights(ob, vi, weights_dict):
    """Replace all vertex group weights on vertex `vi` with normalized `weights_dict` (<=4, >=0.01)."""
    existing_groups = [g.group for g in ob.data.vertices[vi].groups]
    for gi in existing_groups:
        ob.vertex_groups[gi].remove([vi])

    items = [(k, float(w)) for k, w in weights_dict.items() if w >= 0.01]
    if not items:
        return
    items.sort(key=lambda kv: -kv[1])
    items = items[:4]
    total = sum(w for _, w in items)
    if total <= 1e-8:
        return
    for name, w in items:
        vg = ob.vertex_groups.get(name)
        if vg is None:
            vg = ob.vertex_groups.new(name=name)
        vg.add([vi], w / total, "REPLACE")


def skin_pig_meshes(arm_obj, meshes, lm):
    """Skin pig meshes cleanly with island-aware anatomy weighting + exact X-symmetry."""
    if RIG_SCRIPTS not in sys.path:
        sys.path.insert(0, RIG_SCRIPTS)
    import bind_mesh

    ensure_object_mode()
    mesh_names = [ob.name for ob in meshes]
    # Run bind_mesh (auto heat + proxy fallback) to get smooth organic body/leg/spine weights
    bind_res = bind_mesh.run(
        armature=arm_obj.name,
        meshes=mesh_names,
        method="auto",
        limit=4,
        clean=0.01,
    )
    print("BIND_MESH_RESULT:", json.dumps(bind_res))

    deform_bones = [b.name for b in arm_obj.data.bones if b.use_deform]
    arm_mw_inv = arm_obj.matrix_world.inverted()
    bone_segs = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm_obj.data.bones if b.use_deform}

    parts = lm["parts"]
    fl_x, fl_y = lm["front_leg"]
    bl_x, bl_y = lm["back_leg"]
    mid_leg_y = 0.5 * (fl_y + bl_y)
    z_up, z_knee, z_ankle, z_tip = lm["leg_z"]
    z_belly = lm["z_belly"]

    ear_l_h, ear_l_t = bone_segs["Ear_L"]
    ear_r_h, ear_r_t = bone_segs["Ear_R"]
    snout_h, snout_t = bone_segs["Snout"]
    t1_h, t1_t = bone_segs["Tail_1"]
    t2_h, t2_t = bone_segs["Tail_2"]
    t3_h, t3_t = bone_segs["Tail_3"]

    # Bones allowed on the main torso/head/legs island
    body_allowed_bones = {
        "Pelvis", "Spine", "Chest", "Neck", "Head",
        "Leg_FL_Upper", "Leg_FL_Lower", "Hoof_FL",
        "Leg_FR_Upper", "Leg_FR_Lower", "Hoof_FR",
        "Leg_BL_Upper", "Leg_BL_Lower", "Hoof_BL",
        "Leg_BR_Upper", "Leg_BR_Lower", "Hoof_BR",
    }

    for ob in meshes:
        # Remove Root vertex group (0 weights on Root!), ensure all 23 deform groups exist
        root_vg = ob.vertex_groups.get("Root")
        if root_vg is not None:
            ob.vertex_groups.remove(root_vg)
        for bname in deform_bones:
            if bname not in ob.vertex_groups:
                ob.vertex_groups.new(name=bname)

        # Ensure Armature modifier uses engine-matching linear blend skinning
        for m in ob.modifiers:
            if m.type == "ARMATURE":
                m.object = arm_obj
                m.use_vertex_groups = True
                m.use_bone_envelopes = False
                m.use_deform_preserve_volume = False

        me = ob.data
        mw = ob.matrix_world
        gi_to_name = {g.index: g.name for g in ob.vertex_groups}

        # Read heat weights from bind_mesh
        vert_w = []
        for v in me.vertices:
            wdict = {}
            for g in v.groups:
                nm = gi_to_name.get(g.group)
                if nm in bone_segs and g.weight > 1e-4:
                    wdict[nm] = g.weight
            vert_w.append(wdict)

        eye_verts = parts.get("eye_l", {}).get("verts", set()) | parts.get("eye_r", {}).get("verts", set())
        ear_l_verts = parts.get("ear_l", {}).get("verts", set())
        ear_r_verts = parts.get("ear_r", {}).get("verts", set())
        snout_verts = parts.get("snout", {}).get("verts", set())
        tail_verts = parts.get("tail", {}).get("verts", set())
        hoof_map = {
            "FL": parts.get("hoof_fl", {}).get("verts", set()),
            "FR": parts.get("hoof_fr", {}).get("verts", set()),
            "BL": parts.get("hoof_bl", {}).get("verts", set()),
            "BR": parts.get("hoof_br", {}).get("verts", set()),
        }
        all_hoof_verts = set().union(*hoof_map.values())

        for v in me.vertices:
            vi = v.index
            wp = arm_mw_inv @ (mw @ v.co)

            # 1. Eyes -> 100% rigid Head (zero stretching/deforming!)
            if vi in eye_verts:
                vert_w[vi] = {"Head": 1.0}
                continue

            # 2. Ears -> smooth Head-to-Ear blend so inner skull socket NEVER detaches while outer fold flops!
            if vi in ear_l_verts:
                _, t_el = _point_to_segment_dist(wp, ear_l_h, ear_l_t)
                # Inner embedded root (wp.x near 0.11..0.17) stays anchored to Head; outer blade 100% Ear_L
                fac = _smoothstep(0.145, 0.240, wp.x) * 0.65 + _smoothstep(0.05, 0.45, t_el) * 0.35
                fac = max(0.0, min(1.0, fac))
                vert_w[vi] = {"Ear_L": fac, "Head": 1.0 - fac}
                continue

            if vi in ear_r_verts:
                _, t_er = _point_to_segment_dist(wp, ear_r_h, ear_r_t)
                fac = _smoothstep(0.145, 0.240, -wp.x) * 0.65 + _smoothstep(0.05, 0.45, t_er) * 0.35
                fac = max(0.0, min(1.0, fac))
                vert_w[vi] = {"Ear_R": fac, "Head": 1.0 - fac}
                continue

            # 3. Snout -> embedded rear rim blends into Head so it never pops off face; front tip follows Snout!
            if vi in snout_verts:
                # snout min_y ~ -0.642 (front tip), max_y ~ -0.518 (embedded in face)
                sn_fac = _smoothstep(-0.535, -0.605, wp.y)
                # Note: smoothstep(a, b, x) with a > b works if we flip sign!
                sn_fac = _smoothstep(0.535, 0.605, -wp.y) * 0.85
                vert_w[vi] = {"Snout": sn_fac, "Head": 1.0 - sn_fac}
                continue

            # 4. Curly Tail -> embedded rump root blends into Pelvis, curling smoothly through Tail_1 -> Tail_2 -> Tail_3!
            if vi in tail_verts:
                u_tail = _smoothstep(lm["tail_base_y"] - 0.015, parts["tail"]["max"].y, wp.y)
                # Pelvis anchor right at rump socket so tail never detaches
                pelvis_w = (1.0 - _smoothstep(0.0, 0.22, u_tail)) * 0.55
                # Smooth Gaussian-like bell weights along Tail_1 (0.20), Tail_2 (0.55), Tail_3 (0.90)
                w1 = math.exp(-((u_tail - 0.18) / 0.28) ** 2)
                w2 = math.exp(-((u_tail - 0.54) / 0.28) ** 2)
                w3 = math.exp(-((u_tail - 0.90) / 0.30) ** 2)
                s = w1 + w2 + w3
                rem = 1.0 - pelvis_w
                w = {
                    "Tail_1": rem * (w1 / s),
                    "Tail_2": rem * (w2 / s),
                    "Tail_3": rem * (w3 / s),
                }
                if pelvis_w > 0.015:
                    w["Pelvis"] = pelvis_w
                vert_w[vi] = w
                continue

            # 5. Hooves -> lower hoof rigid on Hoof_*, upper collar smoothly blended with Leg_*_Lower
            if vi in all_hoof_verts:
                for tag, vset in hoof_map.items():
                    if vi in vset:
                        # Hoof z: 0.0 (sole) .. 0.092 (top rim inside leg)
                        lower_fac = _smoothstep(0.060, 0.094, wp.z) * 0.45
                        vert_w[vi] = {f"Hoof_{tag}": 1.0 - lower_fac, f"Leg_{tag}_Lower": lower_fac}
                        break
                continue

            # 6. Main Body + Head + Legs island
            # Start from heat weights restricted strictly to body/head/leg bones (zero ear/tail/snout bleed!)
            w = {k: val for k, val in vert_w[vi].items() if k in body_allowed_bones}

            # Rigidify the face/head sphere region (around eyes, cheeks, forehead, snout & ear sockets)
            # so eyes, cheeks, ears, and snout sit on a plump, non-pinching cute head!
            # Head sits forward of neck (y < -0.22) and above chin/chest junction (z > 0.44)
            head_lock = _smoothstep(-0.18, -0.34, wp.y) * _smoothstep(0.36, 0.54, wp.z)
            # flip sign for -Y forward:
            head_lock = _smoothstep(0.18, 0.34, -wp.y) * _smoothstep(0.36, 0.54, wp.z)
            if head_lock > 0.01:
                # Blend existing weights cleanly toward 100% Head
                rem = 1.0 - head_lock
                new_w = {k: val * rem for k, val in w.items() if val * rem >= 0.005}
                new_w["Head"] = new_w.get("Head", 0.0) + head_lock
                w = new_w

            # Ensure the pink leg bottoms tucked inside the brown hooves (z < 0.13) match the hoof/lower-leg
            # weighting cleanly so legs NEVER separate from hooves during Walk/HappyHop!
            if wp.z < 0.145:
                tag = ("F" if wp.y < mid_leg_y else "B") + ("L" if wp.x >= 0 else "R")
                # Below z=0.095 -> blend smoothly into Hoof_* + Leg_*_Lower; 0.095..0.145 -> Leg_*_Lower
                leg_blend = 1.0 - _smoothstep(0.095, 0.145, wp.z)
                if leg_blend > 0.01:
                    hoof_share = 1.0 - _smoothstep(0.058, 0.098, wp.z) * 0.55
                    hoof_share = max(0.0, min(0.85, hoof_share)) if wp.z < 0.095 else 0.0
                    target_w = {f"Leg_{tag}_Lower": 1.0 - hoof_share}
                    if hoof_share > 0.01:
                        target_w[f"Hoof_{tag}"] = hoof_share
                    rem = 1.0 - leg_blend
                    new_w = {k: val * rem for k, val in w.items()}
                    for tk, tv in target_w.items():
                        new_w[tk] = new_w.get(tk, 0.0) + leg_blend * tv
                    w = new_w

            # Prevent front legs from bleeding onto back legs and vice versa, and L legs from bleeding onto R legs
            if wp.z < z_belly + 0.12:
                if wp.y < mid_leg_y - 0.04:
                    for bk in ("Leg_BL_Upper", "Leg_BL_Lower", "Hoof_BL", "Leg_BR_Upper", "Leg_BR_Lower", "Hoof_BR"):
                        w.pop(bk, None)
                elif wp.y > mid_leg_y + 0.04:
                    for fk in ("Leg_FL_Upper", "Leg_FL_Lower", "Hoof_FL", "Leg_FR_Upper", "Leg_FR_Lower", "Hoof_FR"):
                        w.pop(fk, None)
                if wp.x > 0.03:
                    for rk in ("Leg_FR_Upper", "Leg_FR_Lower", "Hoof_FR", "Leg_BR_Upper", "Leg_BR_Lower", "Hoof_BR"):
                        w.pop(rk, None)
                elif wp.x < -0.03:
                    for lk in ("Leg_FL_Upper", "Leg_FL_Lower", "Hoof_FL", "Leg_BL_Upper", "Leg_BL_Lower", "Hoof_BL"):
                        w.pop(lk, None)

            # Smooth upper-shoulder & upper-hip falloff so Leg_*_Upper never drags the upper chest/neck/jaw
            # during Walk/HappyHop! Transfers upper shoulder weight smoothly into Chest/Spine (front) or Pelvis (back).
            if wp.z > 0.245:
                f_keep = 1.0 - _smoothstep(0.245, 0.385, wp.z)
                for fk in ("Leg_FL_Upper", "Leg_FR_Upper", "Leg_FL_Lower", "Leg_FR_Lower", "Hoof_FL", "Hoof_FR"):
                    val = w.get(fk, 0.0)
                    if val > 0.0:
                        dropped = val * (1.0 - f_keep)
                        w[fk] = val * f_keep
                        if w[fk] < 1e-4:
                            w.pop(fk, None)
                        spine_share = _smoothstep(fl_y + 0.02, mid_leg_y, wp.y) * 0.35
                        w["Chest"] = w.get("Chest", 0.0) + dropped * (1.0 - spine_share)
                        if spine_share > 0.01:
                            w["Spine"] = w.get("Spine", 0.0) + dropped * spine_share

                b_keep = 1.0 - _smoothstep(0.245, 0.405, wp.z)
                for bk in ("Leg_BL_Upper", "Leg_BR_Upper", "Leg_BL_Lower", "Leg_BR_Lower", "Hoof_BL", "Hoof_BR"):
                    val = w.get(bk, 0.0)
                    if val > 0.0:
                        dropped = val * (1.0 - b_keep)
                        w[bk] = val * b_keep
                        if w[bk] < 1e-4:
                            w.pop(bk, None)
                        w["Pelvis"] = w.get("Pelvis", 0.0) + dropped

            if not w or sum(w.values()) < 1e-6:
                best_b = min(body_allowed_bones, key=lambda bn: _point_to_segment_dist(wp, *bone_segs[bn])[0])
                w = {best_b: 1.0}
            else:
                tot = sum(w.values())
                w = {k: val / tot for k, val in w.items() if val > 1e-4}

            vert_w[vi] = w

        # 6b. Topological Laplacian weight-smoothing pass on the main body+legs island
        # Eliminates abrupt shoulder/armpit/neck weight transitions for wrinkle-free Roblox skinning!
        body_vset = parts["body"]["verts"]
        bm_adj = bmesh.new()
        bm_adj.from_mesh(me)
        bm_adj.verts.ensure_lookup_table()
        neighbors = {}
        for vi in body_vset:
            v_bm = bm_adj.verts[vi]
            neighbors[vi] = [e.other_vert(v_bm).index for e in v_bm.link_edges if e.other_vert(v_bm).index in body_vset]
        bm_adj.free()

        for _it in range(4):
            next_w = [dict(wd) for wd in vert_w]
            for vi in body_vset:
                nbs = neighbors.get(vi)
                if not nbs:
                    continue
                wp = arm_mw_inv @ (mw @ me.vertices[vi].co)
                # Keep ankle cuff glued to hoof and rigid front face locked to Head
                if wp.z < 0.095:
                    continue
                head_lock_v = _smoothstep(0.18, 0.34, -wp.y) * _smoothstep(0.36, 0.54, wp.z)
                if head_lock_v > 0.85:
                    continue
                # Slightly stronger smoothing around shoulders, neck & legs (z < 0.52)
                alpha = 0.45 if wp.z < 0.52 else 0.25
                avg = {}
                inv_n = 1.0 / len(nbs)
                for ni in nbs:
                    for bk, bv in vert_w[ni].items():
                        avg[bk] = avg.get(bk, 0.0) + bv * inv_n
                keys = set(vert_w[vi].keys()) | set(avg.keys())
                blended = {k: (1.0 - alpha) * vert_w[vi].get(k, 0.0) + alpha * avg.get(k, 0.0) for k in keys}
                tot = sum(blended.values())
                if tot > 1e-8:
                    next_w[vi] = {k: val / tot for k, val in blended.items() if val / tot >= 0.004}
            vert_w = next_w

        # 7. Exact X-symmetry mirroring pass across X=0 (guarantees 0 asymmetric verts in rig_check!)
        kd = KDTree(len(me.vertices))
        for v in me.vertices:
            kd.insert(v.co, v.index)
        kd.balance()

        sym_w = [dict(wd) for wd in vert_w]
        processed = set()
        for v in me.vertices:
            vi = v.index
            if vi in processed:
                continue
            co = v.co.copy()
            co.x = -co.x
            _, vj, dist = kd.find(co)
            if vj is not None and dist < 1.5e-2 and vj != vi:
                wa = vert_w[vi]
                wb = vert_w[vj]
                wb_mir = {MIRROR_BONE_MAP.get(k, k): val for k, val in wb.items()}
                all_keys = set(wa.keys()) | set(wb_mir.keys())
                avg_a = {k: 0.5 * (wa.get(k, 0.0) + wb_mir.get(k, 0.0)) for k in all_keys}
                avg_b = {MIRROR_BONE_MAP.get(k, k): val for k, val in avg_a.items()}
                sym_w[vi] = avg_a
                sym_w[vj] = avg_b
                processed.add(vi)
                processed.add(vj)
            elif abs(v.co.x) < 2e-3:
                wa = vert_w[vi]
                wb_mir = {MIRROR_BONE_MAP.get(k, k): val for k, val in wa.items()}
                all_keys = set(wa.keys()) | set(wb_mir.keys())
                sym_w[vi] = {k: 0.5 * (wa.get(k, 0.0) + wb_mir.get(k, 0.0)) for k in all_keys}
                processed.add(vi)

        # Write final normalized weights (<=4 influences, >=0.01)
        for vi, wdict in enumerate(sym_w):
            _set_vert_weights(ob, vi, wdict)


def _world_rot_to_local_quat(pb, euler_world_rad):
    """Convert an XYZ world-space rotation delta (rx, ry, rz) into bone-local quaternion."""
    rx, ry, rz = euler_world_rad
    R_rest = pb.bone.matrix_local.to_3x3()
    R_inv = R_rest.inverted()
    q_arm = (
        Quaternion(Vector((1.0, 0.0, 0.0)), rx)
        @ Quaternion(Vector((0.0, 1.0, 0.0)), ry)
        @ Quaternion(Vector((0.0, 0.0, 1.0)), rz)
    )
    axis_arm, angle = q_arm.to_axis_angle()
    if abs(angle) < 1e-8 or axis_arm.length < 1e-8:
        return Quaternion((1.0, 0.0, 0.0, 0.0))
    axis_local = (R_inv @ axis_arm).normalized()
    q_loc = Quaternion(axis_local, angle)
    if q_loc.w < 0.0:
        q_loc.negate()
    return q_loc


def _world_loc_to_local_vec(pb, delta_world):
    """Convert an armature/world-space translation delta into bone-local location."""
    R_inv = pb.bone.matrix_local.to_3x3().inverted()
    return R_inv @ Vector(delta_world)


def _create_action_clip(arm_obj, clip_name, f0, f1, pose_fn):
    """Author a seamless looping clip using Blender 5.3 Action/slot/channelbag API."""
    old = bpy.data.actions.get(clip_name)
    if old:
        bpy.data.actions.remove(old)

    act = bpy.data.actions.new(name=clip_name)
    act.use_fake_user = True
    act.use_cyclic = True
    if hasattr(act, "use_frame_range"):
        act.use_frame_range = True
        act.frame_start = f0
        act.frame_end = f1

    slot = act.slots.new(id_type="OBJECT", name=arm_obj.name)
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    num_frames = f1 - f0
    bone_names = [pb.name for pb in arm_obj.pose.bones if pb.name != "Root"]

    loc_samples = {bn: [] for bn in bone_names}
    rot_samples = {bn: [] for bn in bone_names}

    for f in range(f0, f1 + 1):
        u = (f - f0) / float(num_frames)
        t = 2.0 * math.pi * u
        pose_map = pose_fn(u, t)

        for bn in bone_names:
            pb = arm_obj.pose.bones[bn]
            entry = pose_map.get(bn, {})
            d_loc = entry.get("loc", None)
            d_rot = entry.get("rot", (0.0, 0.0, 0.0))

            if d_loc is not None:
                loc_samples[bn].append((f, _world_loc_to_local_vec(pb, d_loc)))
            q = _world_rot_to_local_quat(pb, d_rot)
            if rot_samples[bn] and q.dot(rot_samples[bn][-1][1]) < 0.0:
                q.negate()
            rot_samples[bn].append((f, q))

    for bn in bone_names:
        if loc_samples[bn]:
            path = f'pose.bones["{bn}"].location'
            for idx in range(3):
                fc = cb.fcurves.ensure(path, index=idx, group_name=bn)
                for f, v in loc_samples[bn]:
                    kp = fc.keyframe_points.insert(f, v[idx], options={"FAST"})
                    kp.interpolation = "LINEAR"
                fc.update()

        path = f'pose.bones["{bn}"].rotation_quaternion'
        for idx in range(4):
            fc = cb.fcurves.ensure(path, index=idx, group_name=bn)
            for f, q in rot_samples[bn]:
                kp = fc.keyframe_points.insert(f, q[idx], options={"FAST"})
                kp.interpolation = "LINEAR"
            fc.update()

    return act, slot


def _measure_min_mesh_z(arm_obj, meshes, act, slot, f0, f1):
    """Evaluate deformed mesh lowest vertex Z on every frame of an action."""
    ad = arm_obj.animation_data_create()
    ad.action = act
    ad.action_slot = slot
    sc = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    min_zs = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        depsgraph.update()
        z_low = 1e9
        for ob in meshes:
            ob_eval = ob.evaluated_get(depsgraph)
            me_eval = ob_eval.to_mesh()
            mw = ob_eval.matrix_world
            for v in me_eval.vertices:
                wz = (mw @ v.co).z
                if wz < z_low:
                    z_low = wz
            ob_eval.to_mesh_clear()
        min_zs[f] = z_low
    return min_zs


def _deg(d):
    return math.radians(d)


def _idle_pose(u, t):
    """Idle (frames 1-60, 2.0s): gentle breathing, happy ear wiggle, playful curly tail wag, tiny head bob."""
    breath = 0.5 * (1.0 - math.cos(t))        # smooth 0..1..0 over 2.0s
    breath_s = math.sin(t)
    wag = math.sin(2.0 * t)                   # 2 wags per 2.0s = 1 wag/sec
    wag2 = math.sin(2.0 * t - 0.55)
    wag3 = math.sin(2.0 * t - 1.10)
    ear_l = math.sin(t + 0.35) + 0.45 * math.sin(2.0 * t + 0.85)
    ear_r = math.sin(t - 0.25) + 0.45 * math.sin(2.0 * t - 0.45)
    sniff = 0.5 * (1.0 - math.cos(2.0 * t))

    return {
        # Positive-only breathing float on Pelvis so hooves stay planted at Z >= 0
        "Pelvis": {"loc": (0.0, 0.0, 0.004 * breath), "rot": (_deg(0.8 * breath), 0.0, _deg(0.8 * breath_s))},
        "Spine": {"rot": (_deg(-2.2 * breath), 0.0, _deg(0.6 * breath_s))},
        "Chest": {"rot": (_deg(-2.6 * breath), 0.0, _deg(-0.8 * breath_s))},
        "Neck": {"rot": (_deg(1.8 * breath), 0.0, _deg(1.2 * breath_s))},
        "Head": {"rot": (_deg(2.5 * breath + 1.5 * math.sin(t - 0.4)), _deg(2.4 * math.sin(t)), _deg(3.2 * breath_s))},
        "Snout": {"rot": (_deg(2.8 * sniff), 0.0, _deg(1.4 * math.sin(2.0 * t)))},
        "Ear_L": {"rot": (_deg(-5.5 * ear_l), _deg(-4.0 * ear_l), _deg(2.2 * ear_l))},
        "Ear_R": {"rot": (_deg(-5.5 * ear_r), _deg(4.0 * ear_r), _deg(-2.2 * ear_r))},
        "Tail_1": {"rot": (_deg(4.0 * math.sin(2.0 * t + 0.4)), _deg(3.0 * wag), _deg(14.0 * wag))},
        "Tail_2": {"rot": (_deg(5.0 * math.sin(2.0 * t - 0.2)), _deg(4.0 * wag2), _deg(18.0 * wag2))},
        "Tail_3": {"rot": (_deg(6.0 * math.sin(2.0 * t - 0.8)), _deg(5.0 * wag3), _deg(20.0 * wag3))},
        "Leg_FL_Upper": {"rot": (_deg(1.0 * breath), 0.0, 0.0)},
        "Leg_FR_Upper": {"rot": (_deg(1.0 * breath), 0.0, 0.0)},
        "Leg_BL_Upper": {"rot": (_deg(-1.0 * breath), 0.0, 0.0)},
        "Leg_BR_Upper": {"rot": (_deg(-1.0 * breath), 0.0, 0.0)},
    }


def _walk_leg_angles(phase, is_front=True):
    """Smooth periodic trotting leg angles (upper_pitch, lower_pitch, hoof_pitch).

    Right-hand rule around +X (left):
      -NEGATIVE X swings leg FORWARD (-Y)
      -POSITIVE X swings leg BACKWARD (+Y)
    """
    c = math.cos(phase)
    lift = 0.5 * (1.0 + math.sin(phase - 0.35))
    lift = lift * lift

    amp_upper = 24.0 if is_front else 25.0
    upper_x = -amp_upper * c
    lower_x = (28.0 if is_front else 26.0) * lift
    hoof_x = -12.0 * lift - 0.25 * upper_x
    return _deg(upper_x), _deg(lower_x), _deg(hoof_x)


def _make_walk_pose_fn(pelvis_z_bias=0.005):
    def _walk_pose(u, t):
        # Start loop seam at passing phase (+pi/2) so leg velocity across frame 32->1 is smooth & peak (zero dip)
        tw = t + 0.5 * math.pi
        bounce = 0.5 * (1.0 - math.cos(2.0 * tw))
        bounce_lag = 0.5 * (1.0 - math.cos(2.0 * tw - 0.65))
        ear_lag = 0.5 * (1.0 - math.cos(2.0 * tw - 1.15))

        fl_u, fl_l, fl_h = _walk_leg_angles(tw, is_front=True)
        br_u, br_l, br_h = _walk_leg_angles(tw + 0.12, is_front=False)
        fr_u, fr_l, fr_h = _walk_leg_angles(tw + math.pi, is_front=True)
        bl_u, bl_l, bl_h = _walk_leg_angles(tw + math.pi + 0.12, is_front=False)

        sway = math.sin(tw)
        return {
            "Pelvis": {
                "loc": (0.012 * sway, 0.0, pelvis_z_bias + 0.026 * bounce),
                "rot": (_deg(-1.8 + 2.8 * bounce), _deg(3.2 * sway), _deg(3.5 * math.cos(tw))),
            },
            "Spine": {"rot": (_deg(2.0 * math.cos(2.0 * tw)), _deg(-1.8 * sway), _deg(-3.0 * math.cos(tw)))},
            "Chest": {"rot": (_deg(2.2 * math.cos(2.0 * tw - 0.3)), _deg(-2.0 * sway), _deg(-3.4 * math.cos(tw)))},
            "Neck": {"rot": (_deg(-3.2 * bounce_lag), 0.0, _deg(2.2 * math.cos(tw)))},
            "Head": {"rot": (_deg(-5.0 * bounce_lag + 2.2), _deg(-2.6 * sway), _deg(2.6 * math.cos(tw)))},
            "Snout": {"rot": (_deg(3.0 * math.sin(2.0 * tw - 0.8)), 0.0, 0.0)},
            "Ear_L": {"rot": (_deg(-10.0 * ear_lag + 3.0), _deg(-6.5 * ear_lag), _deg(2.2 * sway))},
            "Ear_R": {"rot": (_deg(-10.0 * ear_lag + 3.0), _deg(6.5 * ear_lag), _deg(2.2 * sway))},
            "Tail_1": {"rot": (_deg(9.0 * bounce_lag), 0.0, _deg(14.0 * sway))},
            "Tail_2": {"rot": (_deg(11.0 * ear_lag), 0.0, _deg(18.0 * math.sin(tw - 0.45)))},
            "Tail_3": {"rot": (_deg(13.0 * ear_lag), 0.0, _deg(20.0 * math.sin(tw - 0.90)))},
            "Leg_FL_Upper": {"rot": (fl_u, 0.0, 0.0)},
            "Leg_FL_Lower": {"rot": (fl_l, 0.0, 0.0)},
            "Hoof_FL": {"rot": (fl_h, 0.0, 0.0)},
            "Leg_FR_Upper": {"rot": (fr_u, 0.0, 0.0)},
            "Leg_FR_Lower": {"rot": (fr_l, 0.0, 0.0)},
            "Hoof_FR": {"rot": (fr_h, 0.0, 0.0)},
            "Leg_BL_Upper": {"rot": (bl_u, 0.0, 0.0)},
            "Leg_BL_Lower": {"rot": (bl_l, 0.0, 0.0)},
            "Hoof_BL": {"rot": (bl_h, 0.0, 0.0)},
            "Leg_BR_Upper": {"rot": (br_u, 0.0, 0.0)},
            "Leg_BR_Lower": {"rot": (br_l, 0.0, 0.0)},
            "Hoof_BR": {"rot": (br_h, 0.0, 0.0)},
        }
    return _walk_pose


def _periodic_bump(t, center, width):
    """C-infinity smooth periodic bump on circle t in [0, 2*pi]."""
    d = math.sin(0.5 * (t - center))
    return math.exp(-(d * d) / (width * width))


def _fit_periodic_lift(min_zs, f0, f1, max_k=4):
    """Compute a smooth C-infinity periodic nonnegative Z-lift curve so min_z >= 0.0005 everywhere."""
    N = f1 - f0
    needs = [max(0.0, -min_zs[f0 + i] + 0.001) for i in range(N)]
    if max(needs) <= 0.001:
        return None
    # Smooth low-order Fourier projection
    a0 = sum(needs) / N
    ak = []
    bk = []
    for k in range(1, max_k + 1):
        ac = (2.0 / N) * sum(needs[i] * math.cos(2.0 * math.pi * k * i / N) for i in range(N))
        bs = (2.0 / N) * sum(needs[i] * math.sin(2.0 * math.pi * k * i / N) for i in range(N))
        ak.append(ac)
        bk.append(bs)

    def _eval(t):
        val = a0
        for k in range(1, max_k + 1):
            val += ak[k - 1] * math.cos(k * t) + bk[k - 1] * math.sin(k * t)
        return val

    # Ensure strictly >= need at every frame by bumping a0 slightly if any overshoot deficit exists
    extra = 0.0
    for i in range(N):
        t = 2.0 * math.pi * i / N
        diff = needs[i] - _eval(t)
        if diff > extra:
            extra = diff
    a0 += extra + 0.0005

    def _lift_fn(t):
        val = a0
        for k in range(1, max_k + 1):
            val += ak[k - 1] * math.cos(k * t) + bk[k - 1] * math.sin(k * t)
        return max(0.0, val)

    return _lift_fn


def _make_happy_hop_pose_fn(extra_lift_fn=None):
    def _happy_hop_pose(u, t):
        """HappyHop (frames 1-40, 1.33s): anticipation crouch -> joyful leap -> floppy ears -> soft landing!"""
        antic = _periodic_bump(t, 0.20 * 2.0 * math.pi, 0.20)
        air = _periodic_bump(t, 0.50 * 2.0 * math.pi, 0.32)
        land = _periodic_bump(t, 0.80 * 2.0 * math.pi, 0.20)
        launch = _periodic_bump(t, 0.39 * 2.0 * math.pi, 0.17)
        descend = _periodic_bump(t, 0.61 * 2.0 * math.pi, 0.17)

        crouch = antic + 0.85 * land
        dz = 0.21 * air - 0.016 * crouch
        if extra_lift_fn is not None:
            dz += extra_lift_fn(t)

        ear_up = 16.0 * launch + 13.0 * air - 14.0 * descend - 9.0 * land
        ear_out = 12.0 * air + 6.0 * launch - 5.0 * crouch

        tw1 = math.sin(3.0 * t)
        tw2 = math.sin(3.0 * t - 0.5)
        tw3 = math.sin(3.0 * t - 1.0)

        # Crisp crouch knee bend keeps hooves grounded; midair joyful leg tuck!
        fl_upper_x = -24.0 * air - 15.0 * crouch
        fl_lower_x = 36.0 * air + 28.0 * crouch
        fl_hoof_x = -12.0 * air - 13.0 * crouch

        bl_upper_x = 26.0 * air + 15.0 * crouch
        bl_lower_x = 28.0 * air + 26.0 * crouch
        bl_hoof_x = -16.0 * air - 13.0 * crouch

        splay = 5.5 * crouch

        return {
            "Pelvis": {
                "loc": (0.0, -0.015 * launch + 0.010 * descend, dz),
                "rot": (_deg(6.5 * launch - 6.0 * descend + 2.5 * antic - 2.2 * land), 0.0, 0.0),
            },
            "Spine": {"rot": (_deg(-5.5 * air + 5.0 * crouch), 0.0, 0.0)},
            "Chest": {"rot": (_deg(-6.5 * air + 6.0 * crouch), 0.0, 0.0)},
            "Neck": {"rot": (_deg(-5.0 * launch - 4.0 * air + 5.5 * crouch), 0.0, 0.0)},
            "Head": {
                "rot": (
                    _deg(-11.0 * air - 4.0 * launch + 7.5 * crouch),
                    _deg(5.5 * math.sin(t)),
                    _deg(4.0 * math.sin(t)),
                )
            },
            "Snout": {"rot": (_deg(-4.5 * air + 3.5 * crouch), 0.0, 0.0)},
            "Ear_L": {"rot": (_deg(-ear_up), _deg(-ear_out), _deg(4.5 * air))},
            "Ear_R": {"rot": (_deg(-ear_up), _deg(ear_out), _deg(-4.5 * air))},
            "Tail_1": {"rot": (_deg(15.0 * air - 6.0 * crouch), 0.0, _deg(18.0 * tw1))},
            "Tail_2": {"rot": (_deg(17.0 * air), 0.0, _deg(24.0 * tw2))},
            "Tail_3": {"rot": (_deg(19.0 * air), 0.0, _deg(28.0 * tw3))},
            "Leg_FL_Upper": {"rot": (_deg(fl_upper_x), _deg(-splay), 0.0)},
            "Leg_FL_Lower": {"rot": (_deg(fl_lower_x), 0.0, 0.0)},
            "Hoof_FL": {"rot": (_deg(fl_hoof_x), 0.0, 0.0)},
            "Leg_FR_Upper": {"rot": (_deg(fl_upper_x), _deg(splay), 0.0)},
            "Leg_FR_Lower": {"rot": (_deg(fl_lower_x), 0.0, 0.0)},
            "Hoof_FR": {"rot": (_deg(fl_hoof_x), 0.0, 0.0)},
            "Leg_BL_Upper": {"rot": (_deg(bl_upper_x), _deg(-splay), 0.0)},
            "Leg_BL_Lower": {"rot": (_deg(bl_lower_x), 0.0, 0.0)},
            "Hoof_BL": {"rot": (_deg(bl_hoof_x), 0.0, 0.0)},
            "Leg_BR_Upper": {"rot": (_deg(bl_upper_x), _deg(splay), 0.0)},
            "Leg_BR_Lower": {"rot": (_deg(bl_lower_x), 0.0, 0.0)},
            "Hoof_BR": {"rot": (_deg(bl_hoof_x), 0.0, 0.0)},
        }
    return _happy_hop_pose


def build_animations(arm_obj, meshes):
    """Author Idle, Walk, HappyHop with ground-clearance calibration and NLA tracks."""
    ensure_object_mode()
    sc = bpy.context.scene
    sc.render.fps = 30
    sc.render.fps_base = 1.0

    ad = arm_obj.animation_data_create()
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)

    # 1. Idle (frames 1-60)
    act_idle, slot_idle = _create_action_clip(arm_obj, "Idle", 1, 60, _idle_pose)
    idle_zs = _measure_min_mesh_z(arm_obj, meshes, act_idle, slot_idle, 1, 60)

    # 2. Walk (frames 1-32) with exact ground-contact calibration (kisses Z=0 cleanly, never sinks!)
    act_walk, slot_walk = _create_action_clip(arm_obj, "Walk", 1, 32, _make_walk_pose_fn(pelvis_z_bias=0.005))
    walk_zs = _measure_min_mesh_z(arm_obj, meshes, act_walk, slot_walk, 1, 32)
    min_walk_z = min(walk_zs.values())
    bias = 0.005 - min_walk_z + 0.0005
    act_walk, slot_walk = _create_action_clip(arm_obj, "Walk", 1, 32, _make_walk_pose_fn(pelvis_z_bias=bias))
    walk_zs = _measure_min_mesh_z(arm_obj, meshes, act_walk, slot_walk, 1, 32)

    # 3. HappyHop (frames 1-40) with smooth C-infinity periodic ground-contact calibration
    act_hop, slot_hop = _create_action_clip(arm_obj, "HappyHop", 1, 40, _make_happy_hop_pose_fn(extra_lift_fn=None))
    hop_zs = _measure_min_mesh_z(arm_obj, meshes, act_hop, slot_hop, 1, 40)
    lift_fn = _fit_periodic_lift(hop_zs, 1, 40, max_k=4)
    if lift_fn is not None:
        act_hop, slot_hop = _create_action_clip(arm_obj, "HappyHop", 1, 40, _make_happy_hop_pose_fn(extra_lift_fn=lift_fn))
        hop_zs = _measure_min_mesh_z(arm_obj, meshes, act_hop, slot_hop, 1, 40)

    clips = [
        ("Idle", act_idle, slot_idle, 1, 60, idle_zs),
        ("Walk", act_walk, slot_walk, 1, 32, walk_zs),
        ("HappyHop", act_hop, slot_hop, 1, 40, hop_zs),
    ]

    # Push all 3 clips to NLA tracks so both glTF (ACTIONS/NLA_TRACKS) and FBX export ALL 3 clips cleanly
    for clip_name, act, slot, f0, f1, _ in clips:
        tr = ad.nla_tracks.new()
        tr.name = clip_name
        st = tr.strips.new(clip_name, f0, act)
        st.name = clip_name
        if hasattr(st, "action_slot"):
            st.action_slot = slot
        st.frame_start = f0
        st.frame_end = f1
        tr.mute = True

    ad.action = act_idle
    ad.action_slot = slot_idle
    sc.frame_start = 1
    sc.frame_end = 60
    sc.frame_set(1)

    ground_report = {
        name: {"frames": [f0, f1], "min_z": round(min(zs.values()), 5), "max_min_z": round(max(zs.values()), 5)}
        for name, _, _, f0, f1, zs in clips
    }
    return ground_report


def render_pose_contact_sheet(arm_obj, meshes, out_png):
    """Render a 3-panel pose contact sheet (Idle / Walk mid-stride / HappyHop peak) via Cycles."""
    ensure_object_mode()
    sc = bpy.context.scene
    prev_engine = sc.render.engine
    prev_res_x, prev_res_y = sc.render.resolution_x, sc.render.resolution_y
    prev_cam = sc.camera
    prev_act = arm_obj.animation_data.action
    prev_slot = arm_obj.animation_data.action_slot

    hidden_cols = []
    for col in bpy.data.collections:
        if "ref" in col.name.lower() and not col.hide_render:
            col.hide_render = True
            hidden_cols.append(col)

    sc.render.engine = "CYCLES"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        if any(d.type == "OPTIX" for d in prefs.devices):
            for d in prefs.devices:
                d.use = (d.type == "OPTIX")
            sc.cycles.device = "GPU"
        else:
            sc.cycles.device = "CPU"
    except Exception:
        sc.cycles.device = "CPU"

    pts = [ob.matrix_world @ v.co for ob in meshes for v in ob.data.vertices]
    cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    cz = 0.5 * (min(p.z for p in pts) + max(p.z for p in pts)) + 0.06
    H = max(p.z for p in pts) - min(p.z for p in pts)

    cam_data = bpy.data.cameras.new("_RigCheckCam")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("_RigCheckCam", cam_data)
    sc.collection.objects.link(cam_obj)
    cam_pos = Vector((cx + 2.05 * H, cy - 1.80 * H, cz + 0.48 * H))
    target = Vector((cx, cy, cz))
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_obj

    temp_lights = []
    if not any(o.type == "LIGHT" for o in sc.objects):
        for name, energy, size, loc in [
            ("_RigKey", 140.0, 2.2, (2.2, -2.6, 2.8)),
            ("_RigFill", 70.0, 2.8, (-2.4, -2.0, 1.8)),
            ("_RigRim", 60.0, 2.0, (-0.5, 2.4, 2.2)),
        ]:
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy
            ld.size = size
            lo = bpy.data.objects.new(name, ld)
            lo.location = loc
            lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()
            sc.collection.objects.link(lo)
            temp_lights.append(lo)

    # Add a subtle ground plane so Walk ground contact and HappyHop jump height are visually unmistakable!
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0.0, 0.0, -0.001))
    floor_obj = bpy.context.active_object
    floor_obj.name = "_RigFloor"
    floor_mat = bpy.data.materials.new("_RigFloorMat")
    for n in floor_mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Base Color"].default_value = (0.82, 0.85, 0.89, 1.0)
            n.inputs["Roughness"].default_value = 0.85
    floor_obj.data.materials.append(floor_mat)

    prev_world_bg = None
    if sc.world is None:
        sc.world = bpy.data.worlds.new("_RigWorld")
    if sc.world.node_tree:
        for n in sc.world.node_tree.nodes:
            if n.type == "BACKGROUND":
                prev_world_bg = (tuple(n.inputs["Color"].default_value), n.inputs["Strength"].default_value)
                n.inputs["Color"].default_value = (0.88, 0.90, 0.94, 1.0)
                n.inputs["Strength"].default_value = 0.9

    sc.render.resolution_x = 512
    sc.render.resolution_y = 512
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    poses = [
        ("Idle", 16),       # breathing inhale + tail wag + ear perk
        ("Walk", 26),       # lively mid-stride trot (FL/BR reaching forward, FR/BL pushing back!)
        ("HappyHop", 20),   # joyful airborne hop apex!
    ]

    out_png = os.path.abspath(out_png)
    tmp_dir = os.path.dirname(out_png)
    os.makedirs(tmp_dir, exist_ok=True)
    panel_paths = []
    for clip_name, frame in poses:
        act = bpy.data.actions[clip_name]
        arm_obj.animation_data.action = act
        arm_obj.animation_data.action_slot = act.slots[0]
        sc.frame_set(frame)
        bpy.context.view_layer.update()
        ppath = os.path.join(tmp_dir, f"_panel_{clip_name}.png")
        sc.render.filepath = ppath
        bpy.ops.render.render(write_still=True)
        panel_paths.append(ppath)

    import numpy as np

    imgs = [bpy.data.images.load(p) for p in panel_paths]
    w, h = imgs[0].size[0], imgs[0].size[1]
    strip = np.zeros((h, w * len(imgs), 4), dtype=np.float32)
    for idx, im in enumerate(imgs):
        arr = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(arr)
        strip[:, idx * w:(idx + 1) * w, :] = arr.reshape((h, w, 4))
        bpy.data.images.remove(im)

    out_im = bpy.data.images.new("_RigPoseSheet", width=w * len(imgs), height=h, alpha=True)
    out_im.pixels.foreach_set(strip.ravel())
    out_im.filepath_raw = out_png
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)

    for p in panel_paths:
        if os.path.exists(p):
            os.remove(p)
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    bpy.data.objects.remove(floor_obj, do_unlink=True)
    bpy.data.materials.remove(floor_mat)
    for lo in temp_lights:
        ld = lo.data
        bpy.data.objects.remove(lo, do_unlink=True)
        bpy.data.lights.remove(ld)

    sc.camera = prev_cam
    sc.render.engine = prev_engine
    sc.render.resolution_x, sc.render.resolution_y = prev_res_x, prev_res_y
    arm_obj.animation_data.action = prev_act
    arm_obj.animation_data.action_slot = prev_slot
    sc.frame_set(1)
    for col in hidden_cols:
        col.hide_render = False
    if prev_world_bg is not None and sc.world and sc.world.node_tree:
        for n in sc.world.node_tree.nodes:
            if n.type == "BACKGROUND":
                n.inputs["Color"].default_value = prev_world_bg[0]
                n.inputs["Strength"].default_value = prev_world_bg[1]


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=args.in_path)
    ensure_object_mode()

    meshes = get_pig_meshes()
    if not meshes:
        raise RuntimeError(f"No pig meshes found in {args.in_path}")

    lm = analyze_pig_geometry(meshes)
    summary_lm = {
        "bbox": lm["bbox"],
        "islands_classified": {k: v["count"] for k, v in lm["parts"].items()},
        "z_belly": round(lm["z_belly"], 4),
        "z_back_top": round(lm["z_back_top"], 4),
        "z_hoof_top": round(lm["z_hoof_top"], 4),
        "front_leg": [round(x, 4) for x in lm["front_leg"]],
        "back_leg": [round(x, 4) for x in lm["back_leg"]],
        "leg_z": [round(x, 4) for x in lm["leg_z"]],
    }
    print("LANDMARKS:", json.dumps(summary_lm, indent=2))
    if args.inspect_only:
        return

    arm_obj = build_armature(lm, meshes)
    skin_pig_meshes(arm_obj, meshes, lm)
    ground_report = build_animations(arm_obj, meshes)

    # Save rigged + animated NormalPig.blend
    os.makedirs(os.path.dirname(args.out_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=args.out_path)
    print(f"SAVED: {args.out_path}")

    # Run official rig_check & loop_check verification
    if RIG_SCRIPTS not in sys.path:
        sys.path.insert(0, RIG_SCRIPTS)
    if ANIM_SCRIPTS not in sys.path:
        sys.path.insert(0, ANIM_SCRIPTS)
    import rig_check
    import loop_check

    rc = rig_check.run(armature=arm_obj.name, profile="game", limit=4)
    print("RIG_CHECK:", json.dumps(rc, indent=2))

    loop_results = {}
    for clip_name, (f0, f1) in [("Idle", (1, 60)), ("Walk", (1, 32)), ("HappyHop", (1, 40))]:
        lr = loop_check.run(object=arm_obj.name, action=clip_name, frames=[f0, f1])
        loop_results[clip_name] = lr
    print("LOOP_CHECK:", json.dumps(loop_results, indent=2))
    print("GROUND_REPORT:", json.dumps(ground_report, indent=2))

    # Reset active action to Idle frame 1 and re-save clean
    arm_obj.animation_data.action = bpy.data.actions["Idle"]
    arm_obj.animation_data.action_slot = bpy.data.actions["Idle"].slots[0]
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 60
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=args.out_path)

    if args.poses_render:
        render_pose_contact_sheet(arm_obj, meshes, args.poses_render)
        print(f"POSES_RENDERED: {args.poses_render}")


if __name__ == "__main__":
    main()
