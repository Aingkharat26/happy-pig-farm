"""Unified Blender 5.3 pipeline for the 3 Plaza NPC FBX models:
  1. FarmerBen     (20261216131828_19d75e60.fbx)
  2. MayorHogwood  (20261216154506_bfe2977f.fbx)
  3. MrCelebration (20261216154544_fe809110.fbx)

Pipeline per character:
  - Import raw FBX, apply rotation/scale, center X=0, ground Z=0.
  - Non-destructive mesh QA cleanup (dissolve degenerate tris, fix winding, seat
    tiny detached detail islands into head/hat without breaking UVs, strip COLOR_0).
  - Extract & resize 4K packed PBR maps -> crisp 2K PNGs (T_<Name>_BC/N/R/M.png)
    wired cleanly to M_<Name>.
  - Build exact Roblox R15 armature (<Name>_Rig: 17 bones, 15 deform + Root/HumanoidRootNode).
  - Skin in clean A-pose via blender-character-rigging/scripts/bind_mesh.py + chibi
    weight refinement (rigid head/hat/face, zero arm bleed on waist pouch/tailcoats/legs,
    soft epaulette blend, <= 4 normalized influences).
  - Lower arms symmetrically into a natural relaxed standing pose (no A-pose!) and
    bake that relaxed pose into Rest Pose so the character stands naturally even
    before any animation plays.
  - Author a seamless 90-frame (30 FPS, 3.0s) looping upper-body IDLE animation
    (<Name>_Idle) where LEGS & LOWER TORSO ARE 100% STATIONARY (zero leg movement).
  - Run full QA gate (qa_check roblox + game, rig_check roblox, loop_check, binary
    GLB COLOR_0: ABSENT, FBX round-trip).
  - Export <Name>.blend, export/<Name>_Idle.fbx, export/<Name>.glb,
    export/<Name>_Idle_RobloxClip.json, and renders (Turnaround, Idle Sheet, QA Wire).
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
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\69f50e9f-0e52-4e87-bd5e-ddbae19dda6d\scratch\build_3npcs"
os.makedirs(SCRATCH, exist_ok=True)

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


CONFIGS = [
    {
        "name": "FarmerBen",
        "dir_name": "FarmerBen_v4",
        "src_fbx": os.path.join(REPO, "20261216131828_19d75e60.fbx"),
        "x_shift": 0.004,
        "target_studs": 5.75,
        # Exact measured A-pose joint coordinates (in meters, after X-shift & Z=0)
        "joints": {
            "lower_torso": (0.0, -0.004, 0.415),
            "waist":       (0.0, -0.004, 0.495),
            "neck":        (0.0, -0.006, 0.690),
            "head_top":    (0.0, -0.006, 1.120),
            "shoulder":    (0.115,  0.002, 0.618),
            "elbow":       (0.205,  0.008, 0.522),
            "wrist":       (0.275, -0.012, 0.435),
            "hand_tip":    (0.332, -0.006, 0.398),
            "hip":         (0.075, -0.004, 0.395),
            "knee":        (0.075, -0.014, 0.220),
            "ankle":       (0.074, -0.005, 0.085),
            "foot_tip":    (0.074, -0.095, 0.030),
        },
        # Detail islands to nudge slightly inward so they seat solidly into head/hat
        "island_nudges": [
            # Straw feather tucked into hat band (~152 verts around [0.18, -0.09, 1.09])
            {"center": (0.18, -0.09, 1.09), "radius": 0.06, "delta": (-0.012, 0.006, -0.012)},
        ],
        "head_rigid_z": 0.715,
        "neck_blend_lo": 0.678,
        "has_pouch_left": True,
        "has_epaulettes": False,
        "has_tailcoat": False,
        # Relaxed natural standing arm angles baked into Rest Pose (symmetric L/R!)
        # Clears left waist pouch cleanly while dropping out of A-pose!
        "relax_pose": {
            "ua_rx": -2.5, "ua_ry": 20.5, "ua_rz": -5.5,
            "la_rx": -3.0, "la_ry": 4.0,  "la_rz": -8.0,
            "ha_rx": -1.5, "ha_ry": -3.0, "ha_rz": -2.0,
        },
        # Upper-body IDLE motion amplitudes (on top of relaxed Rest Pose; LEGS = 0!)
        "idle": {
            "ut_rx": -2.0, "ut_ry": 1.1, "ut_rz": 1.6,
            "hd_rx": -1.8, "hd_ry": 3.4, "hd_rz": 5.2,
            "ua_breath_ry": -2.4, "ua_sway_rx": 1.4,
            "la_breath_ry": -1.8, "la_sway_rz": 1.8,
            "ha_breath_ry": 2.2,
        },
    },
    {
        "name": "MayorHogwood",
        "dir_name": "MayorHogwood",
        "src_fbx": os.path.join(REPO, "20261216154506_bfe2977f.fbx"),
        "x_shift": 0.0015,
        "target_studs": 5.75,
        "joints": {
            "lower_torso": (0.0, -0.004, 0.415),
            "waist":       (0.0, -0.004, 0.495),
            "neck":        (0.0, -0.006, 0.690),
            "head_top":    (0.0, -0.006, 1.120),
            "shoulder":    (0.105,  0.002, 0.618),
            "elbow":       (0.195,  0.008, 0.515),
            "wrist":       (0.268, -0.008, 0.436),
            "hand_tip":    (0.322, -0.002, 0.388),
            "hip":         (0.068, -0.004, 0.395),
            "knee":        (0.068, -0.014, 0.220),
            "ankle":       (0.068, -0.005, 0.082),
            "foot_tip":    (0.068, -0.095, 0.028),
        },
        "island_nudges": [
            # Left & Right eyebrows (~38 verts each around [±0.081, -0.12, 0.849])
            {"center": (-0.083, -0.12, 0.849), "radius": 0.03, "delta": (0.0, 0.007, 0.0)},
            {"center": ( 0.080, -0.12, 0.849), "radius": 0.03, "delta": (0.0, 0.007, 0.0)},
        ],
        "head_rigid_z": 0.715,
        "neck_blend_lo": 0.678,
        "has_pouch_left": False,
        "has_epaulettes": False,
        "has_tailcoat": True,
        "relax_pose": {
            "ua_rx": -2.0, "ua_ry": 23.0, "ua_rz": -5.0,
            "la_rx": -2.5, "la_ry": 4.5,  "la_rz": -8.0,
            "ha_rx": -1.0, "ha_ry": -3.5, "ha_rz": -2.0,
        },
        "idle": {
            "ut_rx": -1.7, "ut_ry": 0.8, "ut_rz": 1.3,
            "hd_rx": -1.4, "hd_ry": 2.2, "hd_rz": 4.4,
            "ua_breath_ry": -2.0, "ua_sway_rx": 1.1,
            "la_breath_ry": -1.5, "la_sway_rz": 1.4,
            "ha_breath_ry": 1.8,
        },
    },
    {
        "name": "MrCelebration",
        "dir_name": "MrCelebration",
        "src_fbx": os.path.join(REPO, "20261216154544_fe809110.fbx"),
        "x_shift": 0.003,
        "target_studs": 5.75,
        "joints": {
            "lower_torso": (0.0,  0.000, 0.415),
            "waist":       (0.0,  0.000, 0.495),
            "neck":        (0.0, -0.004, 0.685),
            "head_top":    (0.0, -0.004, 1.110),
            "shoulder":    (0.102,  0.010, 0.608),
            "elbow":       (0.185,  0.014, 0.505),
            "wrist":       (0.248, -0.012, 0.433),
            "hand_tip":    (0.302, -0.006, 0.393),
            "hip":         (0.066, -0.002, 0.395),
            "knee":        (0.067, -0.012, 0.220),
            "ankle":       (0.067, -0.002, 0.082),
            "foot_tip":    (0.067, -0.092, 0.028),
        },
        "island_nudges": [],
        "head_rigid_z": 0.710,
        "neck_blend_lo": 0.672,
        "has_pouch_left": False,
        "has_epaulettes": True,
        "has_tailcoat": True,
        "relax_pose": {
            "ua_rx": -2.0, "ua_ry": 22.0, "ua_rz": -5.0,
            "la_rx": -2.5, "la_ry": 4.5,  "la_rz": -8.0,
            "ha_rx": -1.0, "ha_ry": -3.5, "ha_rz": -2.0,
        },
        "idle": {
            "ut_rx": -2.2, "ut_ry": 1.3, "ut_rz": 1.9,
            "hd_rx": -2.1, "hd_ry": 3.8, "hd_rz": 5.8,
            "ua_breath_ry": -2.6, "ua_sway_rx": 1.6,
            "la_breath_ry": -2.0, "la_sway_rz": 2.0,
            "ha_breath_ry": 2.4,
        },
    },
]


def clean_mesh_geometry(ob, cfg):
    """Apply transforms, center X, ground Z=0, seat tiny detail islands, fix
    degenerate faces & inconsistent winding while preserving 100% of UVs."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Shift X to center legs symmetrically and ground min_z strictly to 0.0
    xs = [v.co.x for v in ob.data.vertices]
    zs = [v.co.z for v in ob.data.vertices]
    min_z = min(zs)
    dx = cfg["x_shift"]
    for v in ob.data.vertices:
        v.co.x += dx
        v.co.z -= min_z
    ob.data.update()

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # 1. Nudge tiny detached detail islands (hat feather / eyebrows) slightly inward
    if cfg["island_nudges"]:
        visited = set()
        for v in bm.verts:
            if v.index in visited:
                continue
            stack = [v]
            comp = []
            visited.add(v.index)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.link_edges:
                    ov = e.other_vert(cur)
                    if ov.index not in visited:
                        visited.add(ov.index)
                        stack.append(ov)
            if len(comp) > 300:
                continue
            cx = sum(c.co.x for c in comp) / len(comp)
            cy = sum(c.co.y for c in comp) / len(comp)
            cz = sum(c.co.z for c in comp) / len(comp)
            cvec = Vector((cx, cy, cz))
            for nudge in cfg["island_nudges"]:
                tgt = Vector(nudge["center"])
                if (cvec - tgt).length <= nudge["radius"]:
                    dvec = Vector(nudge["delta"])
                    for c in comp:
                        c.co += dvec
                    break

    # 2. Dissolve degenerate edges/faces & remove micro-sliver zero-area faces
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bm.faces.ensure_lookup_table()
    tiny_faces = [f for f in bm.faces if f.calc_area() < 1e-8]
    if tiny_faces:
        bmesh.ops.delete(bm, geom=tiny_faces, context="FACES")

    # 3. Clean duplicate/back-to-back & non-manifold (>2 face) septum/pinch edges cleanly
    # WITHOUT calling recalc_face_normals globally on open meshes (preserves outward shell normals!)
    bm.normal_update()
    for _ in range(5):
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        # 3a. Delete exact duplicate faces (same vertex set)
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

        # 3b. Resolve edges with >= 3 linked faces by keeping the best 2 smoothly-wound surface faces
        # and removing internal septum/fin faces (or splitting if all 3 are real outer surfaces)
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        to_delete = set()
        for e in bm.edges:
            if len(e.link_faces) >= 3:
                fs = list(e.link_faces)
                # Find the pair of faces with opposite edge traversal (contiguous winding) & smoothest angle
                best_pair = None
                best_score = -1e9
                for i in range(len(fs)):
                    for j in range(i + 1, len(fs)):
                        fa, fb = fs[i], fs[j]
                        # Check edge loop directions on e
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

    # 3c. Fix any remaining 2-face edges with opposite/inconsistent winding (isolated flipped triangles)
    for _ in range(5):
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bad_edges = [e for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous]
        if not bad_edges:
            break
        flipped = set()
        for e in bad_edges:
            fa, fb = e.link_faces[0], e.link_faces[1]
            # Count how many bad edges each face touches; flip the one with MORE bad edges (or smaller area)
            ba = sum(1 for ee in fa.edges if len(ee.link_faces) == 2 and not ee.is_contiguous)
            bb = sum(1 for ee in fb.edges if len(ee.link_faces) == 2 and not ee.is_contiguous)
            if ba > bb:
                flipped.add(fa)
            elif bb > ba:
                flipped.add(fb)
            else:
                # Pick smaller face (or split edge if tied after 3 passes)
                flipped.add(fa if fa.calc_area() <= fb.calc_area() else fb)
        if flipped:
            bmesh.ops.reverse_faces(bm, faces=list(flipped))
            bm.normal_update()

    # If any stubborn non-contiguous edge still exists (e.g. Mobius-like AI pinch), split that single edge cleanly
    bm.edges.ensure_lookup_table()
    still_bad = [e for e in bm.edges if (len(e.link_faces) == 2 and not e.is_contiguous) or len(e.link_faces) > 2]
    if still_bad:
        bmesh.ops.split_edges(bm, edges=still_bad)

    # 4. Fix any zero-area UV faces by nudging collapsed UV loops slightly inside [0..1]
    uv_layer = bm.loops.layers.uv.active
    if uv_layer:
        for f in bm.faces:
            uvs = [l[uv_layer].uv.copy() for l in f.loops]
            if len(uvs) == 3:
                a = uvs[1] - uvs[0]
                b = uvs[2] - uvs[0]
                area2 = abs(a.x * b.y - a.y * b.x)
                if area2 < 1e-10:
                    c = (uvs[0] + uvs[1] + uvs[2]) / 3.0
                    f.loops[0][uv_layer].uv = Vector((max(0.001, min(0.999, c.x)), max(0.001, min(0.999, c.y))))
                    f.loops[1][uv_layer].uv = Vector((max(0.001, min(0.999, c.x + 1e-4)), max(0.001, min(0.999, c.y))))
                    f.loops[2][uv_layer].uv = Vector((max(0.001, min(0.999, c.x)), max(0.001, min(0.999, c.y + 1e-4))))

    # 5. Remove any loose verts/edges
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    bm.normal_update()

    bm.to_mesh(ob.data)
    bm.free()

    # Smooth shading & strip all color attributes (COLOR_0: ABSENT!)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    while ob.data.color_attributes:
        ob.data.color_attributes.remove(ob.data.color_attributes[0])
    ob.data.update()


def normalize_2k_pbr_textures(ob, name, tex_dir):
    """Extract packed 4K PBR maps, resize cleanly to 2048x2048 PNGs named
    T_<Name>_BC/N/R/M.png, re-wire material M_<Name>, and reload."""
    os.makedirs(tex_dir, exist_ok=True)
    mat = ob.data.materials[0]
    mat.name = f"M_{name}"
    nt = mat.node_tree

    role_map = {}
    for n in nt.nodes:
        if n.type != "TEX_IMAGE" or not n.image:
            continue
        outs = [l.to_socket.name for l in n.outputs["Color"].links]
        outs_node_types = [l.to_node.type for l in n.outputs["Color"].links]
        if "Base Color" in outs:
            role_map["BC"] = (n, n.image, "sRGB")
        elif "NORMAL_MAP" in outs_node_types or "normal" in n.image.name.lower():
            role_map["N"] = (n, n.image, "Non-Color")
        elif "Roughness" in outs or "roughness" in n.image.name.lower():
            role_map["R"] = (n, n.image, "Non-Color")
        elif "Metallic" in outs or "metallic" in n.image.name.lower():
            role_map["M"] = (n, n.image, "Non-Color")

    saved_paths = {}
    for suffix, (node, img, cs) in role_map.items():
        # Save packed 4K FBX image to scratch, load fresh unpacked ImBuf, scale cleanly to 2048x2048, save!
        tmp_path = os.path.join(SCRATCH, f"raw_{name}_{suffix}.png")
        img.filepath_raw = tmp_path
        img.file_format = "PNG"
        img.save()

        loaded = bpy.data.images.load(tmp_path, check_existing=False)
        if loaded.size[0] > 2048 or loaded.size[1] > 2048:
            loaded.scale(2048, 2048)
        out_path = os.path.join(tex_dir, f"T_{name}_{suffix}.png")
        loaded.name = f"T_{name}_{suffix}.png"
        loaded.filepath_raw = out_path
        loaded.file_format = "PNG"
        loaded.colorspace_settings.name = cs
        loaded.save()

        # Reload final 2K image from disk cleanly
        bpy.data.images.remove(loaded)
        new_img = bpy.data.images.load(out_path, check_existing=False)
        new_img.name = f"T_{name}_{suffix}.png"
        new_img.colorspace_settings.name = cs
        node.image = new_img
        saved_paths[suffix] = out_path

    # Remove stale original images
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)

    return saved_paths


def build_r15_armature(name, cfg):
    """Build clean Roblox R15 armature (<Name>_Rig) with 17 bones (15 deform + Root/HumanoidRootNode)."""
    j = cfg["joints"]
    arm_name = f"{name}_Rig"
    arm_data = bpy.data.armatures.new(arm_name)
    arm_data.display_type = "OCTAHEDRAL"
    arm_ob = bpy.data.objects.new(arm_name, arm_data)
    bpy.context.scene.collection.objects.link(arm_ob)
    arm_ob.location = (0.0, 0.0, 0.0)
    arm_ob.rotation_euler = (0.0, 0.0, 0.0)
    arm_ob.scale = (1.0, 1.0, 1.0)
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

    # 1. Non-deforming Root & HumanoidRootNode (Root strictly at 0,0,0)
    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.12), parent=None, connect=False, deform=False)
    lt_h = j["lower_torso"]
    add_bone("HumanoidRootNode", lt_h, (lt_h[0], lt_h[1], lt_h[2] + 0.06), parent="Root", connect=False, deform=False)

    # 2. Spine & Head chain
    add_bone("LowerTorso", j["lower_torso"], j["waist"], parent="HumanoidRootNode", connect=False, deform=True)
    add_bone("UpperTorso", j["waist"], j["neck"], parent="LowerTorso", connect=True, deform=True)
    add_bone("Head", j["neck"], j["head_top"], parent="UpperTorso", connect=True, deform=True)

    # 3. Mirrored Left/Right Arms
    for side, sx in (("Left", +1.0), ("Right", -1.0)):
        sh = (sx * j["shoulder"][0], j["shoulder"][1], j["shoulder"][2])
        el = (sx * j["elbow"][0],    j["elbow"][1],    j["elbow"][2])
        wr = (sx * j["wrist"][0],    j["wrist"][1],    j["wrist"][2])
        hd = (sx * j["hand_tip"][0], j["hand_tip"][1], j["hand_tip"][2])
        add_bone(f"{side}UpperArm", sh, el, parent="UpperTorso", connect=False, deform=True)
        add_bone(f"{side}LowerArm", el, wr, parent=f"{side}UpperArm", connect=True, deform=True)
        add_bone(f"{side}Hand",     wr, hd, parent=f"{side}LowerArm", connect=True, deform=True)

    # 4. Mirrored Left/Right Legs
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
        if b.name in ("Root", "HumanoidRootNode"):
            c_root.assign(b)
        else:
            c_main.assign(b)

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


def refine_chibi_weights(ob, arm_ob, cfg):
    """Ensure spotless chibi deformations:
    - 100% rigid Head above chin/neck (face, eyes, hat, feather, eyebrows, crown never distort!)
    - Zero arm-weight bleed onto torso, belt, waist pouch, tailcoat, or legs!
    - Clean waist blend so UpperTorso breathes softly while LowerTorso + Legs stay 100% still!
    - Smooth arm isolation along arm centerline (and soft epaulette blend for MrCelebration).
    """
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    j = cfg["joints"]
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

    arm_l_a = Vector(( j["shoulder"][0] + 0.012, j["shoulder"][1], j["shoulder"][2] - 0.010))
    arm_l_b = Vector(( j["hand_tip"][0],         j["hand_tip"][1], j["hand_tip"][2]))
    arm_r_a = Vector((-j["shoulder"][0] - 0.012, j["shoulder"][1], j["shoulder"][2] - 0.010))
    arm_r_b = Vector((-j["hand_tip"][0],         j["hand_tip"][1], j["hand_tip"][2]))

    all_arm_bones = {
        "LeftUpperArm", "LeftLowerArm", "LeftHand",
        "RightUpperArm", "RightLowerArm", "RightHand",
    }
    leg_bones = {
        "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
        "RightUpperLeg", "RightLowerLeg", "RightFoot",
    }

    head_rigid_z = cfg["head_rigid_z"]
    neck_lo = cfg["neck_blend_lo"]
    sh_x = j["shoulder"][0]
    el_x = j["elbow"][0]
    wr_x = j["wrist"][0]

    for v in me.vertices:
        p = v.co
        x, y, z = p.x, p.y, p.z
        cur = {gi_to_name[g.group]: g.weight for g in v.groups if g.group in gi_to_name and g.weight > 1e-4}

        # 1. Rigid Head zone (face, hair, hats, feather, eyebrows, crown)
        if z >= head_rigid_z:
            set_w(v.index, {"Head": 1.0})
            continue

        # 2. Smooth Neck blend (narrow cylinder between UpperTorso & Head)
        r_neck = math.hypot(x, y + 0.006)
        if neck_lo <= z < head_rigid_z and r_neck < 0.088:
            t = (z - neck_lo) / (head_rigid_z - neck_lo)
            set_w(v.index, {"Head": t, "UpperTorso": 1.0 - t})
            continue

        # Distance to left/right arm centerline
        dl, tl = dist_point_to_segment(p, arm_l_a, arm_l_b)
        dr, tr = dist_point_to_segment(p, arm_r_a, arm_r_b)
        d_arm = min(dl, dr)

        # FarmerBen's waist pouch on Left hip (+X, x in [0.08, 0.195], z in [0.35, 0.495], y in [-0.11, 0.07])
        is_pouch = (
            cfg["has_pouch_left"]
            and (0.080 <= x <= 0.195)
            and (0.350 <= z <= 0.495)
            and (-0.115 <= y <= 0.075)
            and dl > 0.056
        )

        # Tailcoat flare below waist (MayorHogwood & MrCelebration: z in [0.16, 0.48], |x| <= 0.174, well below arm)
        is_tailcoat = (
            cfg["has_tailcoat"]
            and (0.160 <= z <= 0.480)
            and (abs(x) <= 0.174)
            and (d_arm > 0.052)
        )

        # Identify true arm & hand vertices!
        # CRITICAL: Anything outside |x| > 0.198 (for z in [0.30, 0.70]) is 100% UNCONDITIONALLY arm/hand/fingers/thumb!
        on_arm = (not is_pouch) and (not is_tailcoat) and (0.300 <= z <= 0.690) and (
            (abs(x) > 0.198)
            or ((abs(x) > sh_x + 0.016) and (d_arm < 0.068))
        )

        # 3. Left waist pouch -> 100% LowerTorso (never stretches when arm lowers!)
        if is_pouch:
            set_w(v.index, {"LowerTorso": 1.0})
            continue

        # 4. Tailcoat & lower body (z < 0.485 and not on_arm) -> strictly strip arm & Head bleed!
        if not on_arm and z < 0.485:
            cleaned = {k: w for k, w in cur.items() if k not in all_arm_bones and k != "Head"}
            if is_tailcoat:
                # Keep tailcoat cleanly anchored to LowerTorso (since legs don't move, zero split!)
                set_w(v.index, {"LowerTorso": 1.0})
            elif z < 0.445:
                # Strictly legs + LowerTorso (zero UpperTorso pull below belt!)
                cleaned.pop("UpperTorso", None)
                if not cleaned:
                    set_w(v.index, {"LowerTorso": 1.0})
                else:
                    set_w(v.index, cleaned)
            else:
                # Smooth waist transition zone [0.445 .. 0.485]
                t_up = (z - 0.445) / (0.485 - 0.445) * 0.35
                set_w(v.index, {"LowerTorso": 1.0 - t_up, "UpperTorso": t_up})
            continue

        # 5. MrCelebration Gold Epaulettes on shoulder caps (stay regal & crisp when arms lower!)
        if cfg["has_epaulettes"] and (0.618 <= z <= 0.672) and (0.088 <= abs(x) <= 0.165):
            side = "Left" if x > 0 else "Right"
            t_arm = max(0.0, min(0.45, (abs(x) - 0.095) / 0.070 * 0.45))
            set_w(v.index, {"UpperTorso": 1.0 - t_arm, f"{side}UpperArm": t_arm})
            continue

        # 6. Arm & Hand vertices -> isolate strictly to that side's arm chain + smooth shoulder blend
        if on_arm:
            side = "Left" if x > 0 else "Right"
            allowed = {f"{side}UpperArm", f"{side}LowerArm", f"{side}Hand", "UpperTorso"}
            cleaned = {k: w for k, w in cur.items() if k in allowed}
            # Beyond shoulder cap (|x| > sh_x + 0.050), strip UpperTorso so elbow/hand never stretch back
            if abs(x) > sh_x + 0.050:
                cleaned.pop("UpperTorso", None)
            # Beyond wrist (|x| > wr_x + 0.008), force solid Hand weight so fingers & thumb NEVER spike!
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

        # 7. Core UpperTorso (z in [0.485, head_rigid_z], |x| <= sh_x + 0.016)
        if 0.485 <= z < head_rigid_z and not on_arm:
            # Strip Head & leg bleed from chest; keep small natural shoulder blend only near |x| > sh_x - 0.02
            cleaned = {k: w for k, w in cur.items() if k not in leg_bones and k != "Head"}
            if abs(x) < sh_x - 0.025:
                for ak in all_arm_bones:
                    cleaned.pop(ak, None)
            if z < 0.520:
                # Smooth blend from waist into chest
                t_up = 0.35 + (z - 0.485) / (0.520 - 0.485) * 0.65
                set_w(v.index, {"LowerTorso": 1.0 - t_up, "UpperTorso": t_up})
            elif not cleaned:
                set_w(v.index, {"UpperTorso": 1.0})
            else:
                set_w(v.index, cleaned)

    # Final Roblox cleanup: <= 4 influences, clean < 0.01, normalize all!
    bind_mesh.cleanup(ob, limit=4, clean=0.01)


def world_euler_to_bone_local_quat(arm_ob, bone_name, rx_deg, ry_deg, rz_deg):
    b = arm_ob.data.bones[bone_name]
    R_rest = b.matrix_local.to_3x3()
    R_delta = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    R_local = R_rest.inverted() @ R_delta @ R_rest
    q = R_local.to_quaternion()
    q.normalize()
    return q


def bake_relaxed_standing_rest_pose(ob, arm_ob, cfg):
    """Lower ONLY the arms symmetrically from A-pose into a relaxed standing pose
    and bake that pose into the mesh & armature Rest Pose!
    Because weights were computed cleanly in A-pose beforehand, zero arm-torso
    bleed occurs, and the model stands naturally (no A-pose!) even statically."""
    rp = cfg["relax_pose"]

    # Reset all pose bones first
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)

    # Pose Left & Right arms symmetrically into relaxed standing position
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

    # 1. Bake deformed mesh vertex positions from the Armature modifier (keeps all vertex groups!)
    dg = bpy.context.evaluated_depsgraph_get()
    ob_eval = ob.evaluated_get(dg)
    me_eval = ob_eval.to_mesh()
    coords = np.empty(len(me_eval.vertices) * 3, dtype=np.float32)
    me_eval.vertices.foreach_get("co", coords)
    ob_eval.to_mesh_clear()

    # Apply new relaxed vertex coordinates directly to base mesh
    ob.data.vertices.foreach_set("co", coords)
    ob.data.update()

    # 2. Apply current arm pose as the new Armature Rest Pose
    bpy.ops.object.select_all(action="DESELECT")
    arm_ob.select_set(True)
    bpy.context.view_layer.objects.active = arm_ob
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)

    # 3. Re-align mirrored bone rolls cleanly toward -Y (character forward)
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm_ob.data.edit_bones:
        b.align_roll(Vector((0.0, -1.0, 0.0)))
    bpy.ops.object.mode_set(mode="OBJECT")

    # Reset pose to identity (now identity IS the relaxed standing pose!)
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


def author_upper_body_idle(arm_ob, name, cfg):
    """Author seamless 90-frame (30 FPS, 3.0s) upper-body IDLE animation (<Name>_Idle).
    STRICT USER RULE: Legs & LowerTorso DO NOT MOVE AT ALL (zero rotation, zero translation)!
    Only UpperTorso, Head, and relaxed Arms/Hands breathe & sway softly."""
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

    act_name = f"{name}_Idle"
    act = bpy.data.actions.new(act_name)
    act.use_fake_user = True
    act.use_cyclic = True

    arm_ob.animation_data_create()
    arm_ob.animation_data.action = act
    slot = act.slots.new(id_type="OBJECT", name=arm_ob.name)
    arm_ob.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    N_PERIOD = 90
    frames = list(range(1, N_PERIOD + 2))  # 1..91 (frame 91 == frame 1)
    ip = cfg["idle"]

    def th(f):
        return 2.0 * math.pi * ((f - 1) / float(N_PERIOD))

    # NOTE: Root, HumanoidRootNode, LowerTorso, and ALL 6 Leg bones stay 100% STILL (identity)!

    # 1. UpperTorso: gentle breathing rise/fall + tiny living sway
    ut_q = []
    for f in frames:
        t = th(f)
        ut_q.append(world_euler_to_bone_local_quat(
            arm_ob, "UpperTorso",
            rx_deg=ip["ut_rx"] * math.sin(2.0 * t - 0.30),
            ry_deg=ip["ut_ry"] * math.sin(t - 0.20),
            rz_deg=ip["ut_rz"] * math.sin(t - 0.15),
        ))
    key_bone_channel(cb, "UpperTorso", frames, ut_q)

    # 2. Head: friendly breathing nod + warm curious tilt + gentle look-around
    hd_q = []
    for f in frames:
        t = th(f)
        hd_q.append(world_euler_to_bone_local_quat(
            arm_ob, "Head",
            rx_deg=ip["hd_rx"] * math.sin(2.0 * t - 0.65) - 0.8,
            ry_deg=ip["hd_ry"] * math.sin(t - 0.45),
            rz_deg=ip["hd_rz"] * math.sin(t - 0.35),
        ))
    key_bone_channel(cb, "Head", frames, hd_q)

    # 3. Arms & Hands: subtle breathing float & gentle follow-through around relaxed standing Rest Pose!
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

    # Push onto muted NLA track for FBX/glTF multi-clip export compatibility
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


def export_roblox_clip_json(arm_ob, act, out_json, height_m, target_studs):
    """Export <Name>_Idle_RobloxClip.json (31 seamless frames 0.0s..3.0s) for Roblox ImportedNPCMotion."""
    scene = bpy.context.scene
    arm_ob.animation_data.action = act
    if act.slots:
        arm_ob.animation_data.action_slot = act.slots[0]
    arm_ob.data.pose_position = "POSE"

    roblox_scale = target_studs / max(0.1, height_m)
    deform_bones = [b.name for b in arm_ob.data.bones if b.use_deform]
    fps = 30.0
    frames = list(range(1, 92, 3))
    assert frames[-1] == 91

    rows = []
    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        t = round((f - 1) / fps, 4)
        pose = {}
        for bname in deform_bones:
            pb = arm_ob.pose.bones[bname]
            m = pb.matrix_basis
            tx = round(m[0][3] * roblox_scale, 5)
            ty = round(m[1][3] * roblox_scale, 5)
            tz = round(m[2][3] * roblox_scale, 5)
            r = [
                round(m[0][0], 4), round(m[0][1], 4), round(m[0][2], 4),
                round(m[1][0], 4), round(m[1][1], 4), round(m[1][2], 4),
                round(m[2][0], 4), round(m[2][1], 4), round(m[2][2], 4),
            ]
            is_id = (
                abs(tx) < 1e-4 and abs(ty) < 1e-4 and abs(tz) < 1e-4
                and abs(r[0] - 1) < 1e-3 and abs(r[4] - 1) < 1e-3 and abs(r[8] - 1) < 1e-3
            )
            if not is_id or f in (1, 91):
                pose[bname] = [tx, ty, tz] + r
        rows.append([t, pose])

    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as fp:
        json.dump(rows, fp, separators=(",", ":"))
    return {"path": out_json, "bytes": os.path.getsize(out_json), "frames": len(rows)}


def verify_glb_binary(glb_path):
    with open(glb_path, "rb") as f:
        magic, ver, length = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF", "Not a valid GLB file"
        clen, ctype = struct.unpack("<II", f.read(8))
        doc = json.loads(f.read(clen))
    has_color0 = False
    for m in doc.get("meshes", []):
        for p in m.get("primitives", []):
            attrs = p.get("attributes", {})
            if any(k.startswith("COLOR_") for k in attrs):
                has_color0 = True
    return {
        "file_bytes": os.path.getsize(glb_path),
        "color_0": "PRESENT" if has_color0 else "ABSENT",
        "meshes": len(doc.get("meshes", [])),
        "materials": len(doc.get("materials", [])),
        "images": len(doc.get("images", [])),
        "skins": len(doc.get("skins", [])),
        "animations": [a.get("name") for a in doc.get("animations", [])],
    }


def setup_studio_lighting(scene):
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

    studio_col = bpy.data.collections.new("Studio_Lookdev")
    scene.collection.children.link(studio_col)

    for lname, loc, energy, color, sz in [
        ("KeyLight",  ( 1.4, -2.2, 2.0), 145.0, (1.00, 0.97, 0.92), 1.4),
        ("FillLight", (-1.8, -1.5, 1.1),  85.0, (0.96, 0.96, 1.00), 1.6),
        ("RimLight",  ( 0.2,  2.2, 1.9), 100.0, (1.00, 0.95, 0.90), 1.2),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = sz
        lo_l = bpy.data.objects.new(lname, ld)
        studio_col.objects.link(lo_l)
        lo_l.location = loc
        lo_l.rotation_euler = (Vector((0.0, 0.0, 0.58)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("StudioCam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("StudioCam", cam_d)
    studio_col.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((0.85, -1.95, 0.68))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.57)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    return cam


def render_sheets(scene, cam, name, render_dir):
    # 1. 3x2 IDLE Contact Sheet (frames 1, 16, 31, 46, 61, 76)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"

    cam.location = Vector((0.35, -2.15, 0.63))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.57)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    tiles = []
    for f in (1, 16, 31, 46, 61, 76):
        scene.frame_set(f)
        p = os.path.join(SCRATCH, f"{name}_idle_f{f:02d}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    top_row = np.concatenate(tiles[:3], axis=1)
    bot_row = np.concatenate(tiles[3:], axis=1)
    sheet = np.concatenate([bot_row, top_row], axis=0)
    sh_im = bpy.data.images.new(f"{name}_Idle_Sheet", width=sheet.shape[1], height=sheet.shape[0], alpha=False)
    sh_im.pixels.foreach_set(sheet.ravel())
    idle_sheet_path = os.path.join(render_dir, f"{name}_Idle_Sheet.png")
    sh_im.filepath_raw = idle_sheet_path
    sh_im.file_format = "PNG"
    sh_im.save()
    bpy.data.images.remove(sh_im)

    # 2. 2x2 High-Res Studio Turnaround (Front, 3/4, Side, Back) in relaxed IDLE Frame 1
    scene.frame_set(1)
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    shots = [
        ("front", Vector((0.0,  -2.15, 0.62)), Vector((0.0, 0.0, 0.57))),
        ("3q",    Vector((1.20, -1.78, 0.68)), Vector((0.0, 0.0, 0.57))),
        ("side",  Vector((2.15,  0.00, 0.62)), Vector((0.0, 0.0, 0.57))),
        ("back",  Vector((0.0,   2.15, 0.62)), Vector((0.0, 0.0, 0.57))),
    ]
    t_tiles = []
    for tag, pos_c, tgt_c in shots:
        cam.location = pos_c
        cam.rotation_euler = (tgt_c - pos_c).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(SCRATCH, f"{name}_turn_{tag}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        t_tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    t_top = np.concatenate([t_tiles[0], t_tiles[1]], axis=1)
    t_bot = np.concatenate([t_tiles[2], t_tiles[3]], axis=1)
    t_sheet = np.concatenate([t_bot, t_top], axis=0)
    ts_im = bpy.data.images.new(f"{name}_Turnaround", width=t_sheet.shape[1], height=t_sheet.shape[0], alpha=False)
    ts_im.pixels.foreach_set(t_sheet.ravel())
    turn_path = os.path.join(render_dir, f"{name}_Turnaround.png")
    ts_im.filepath_raw = turn_path
    ts_im.file_format = "PNG"
    ts_im.save()
    bpy.data.images.remove(ts_im)

    # Restore hero camera
    cam.location = Vector((0.85, -1.95, 0.68))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.57)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # 3. 2x2 QA Wireframe Contact Sheet
    wire_path = os.path.join(render_dir, f"{name}_QA_Wire.png")
    review_shots.run(
        objects=[name],
        out=wire_path,
        views=["front", "right", "back", "three_quarter"],
        mode="wire",
        res=512,
    )
    # Remove individual wire tiles left beside contact sheet
    for vtag in ("front", "right", "back", "three_quarter"):
        tp = os.path.join(render_dir, f"{name}_QA_Wire_{vtag}.png")
        if os.path.exists(tp):
            os.remove(tp)
    return {"idle_sheet": idle_sheet_path, "turnaround": turn_path, "qa_wire": wire_path}


def process_character(cfg):
    name = cfg["name"]
    out_dir = os.path.join(REPO, "assets", "characters", cfg["dir_name"])
    tex_dir = os.path.join(out_dir, "textures")
    exp_dir = os.path.join(out_dir, "export")
    rnd_dir = os.path.join(out_dir, "renders")
    for d in (out_dir, tex_dir, exp_dir, rnd_dir):
        os.makedirs(d, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=cfg["src_fbx"])

    ob = [o for o in bpy.data.objects if o.type == "MESH"][0]
    ob.name = name
    ob.data.name = name

    # 1. Clean mesh geometry & normalize 2K PBR textures
    clean_mesh_geometry(ob, cfg)
    tex_paths = normalize_2k_pbr_textures(ob, name, tex_dir)

    # 2. Build Roblox R15 armature in exact A-pose & bind cleanly
    arm_ob = build_r15_armature(name, cfg)
    bind_rep = bind_mesh.run(armature=arm_ob.name, meshes=[name], method="auto", limit=4, clean=0.01)
    refine_chibi_weights(ob, arm_ob, cfg)

    # 3. Bake relaxed natural standing pose (arms down!) into Rest Pose
    bake_relaxed_standing_rest_pose(ob, arm_ob, cfg)

    # 4. Author seamless 90-frame upper-body IDLE (LEGS 100% STATIONARY!)
    act = author_upper_body_idle(arm_ob, name, cfg)

    # 5. Full QA Gate
    scene = bpy.context.scene
    arm_ob.data.pose_position = "REST"
    bpy.context.view_layer.update()
    qa_roblox = qa_check.run(objects=[name], profile="roblox")
    qa_game = qa_check.run(objects=[name], profile="game")

    arm_ob.data.pose_position = "POSE"
    scene.frame_set(1)
    bpy.context.view_layer.update()
    rc_roblox = rig_check.run(armature=arm_ob.name, meshes=[name], profile="roblox", limit=4)
    lc_idle = loop_check.run(object=arm_ob.name, action=act.name, frames=[1, 91], tol_deg=0.5, tol_m=0.001)

    # Verify legs & LowerTorso truly have 0.000 movement across all 91 frames!
    leg_lock_bones = [
        "Root", "HumanoidRootNode", "LowerTorso",
        "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
        "RightUpperLeg", "RightLowerLeg", "RightFoot",
    ]
    max_leg_deg = 0.0
    max_leg_m = 0.0
    for f in (1, 16, 31, 46, 61, 76, 91):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for bname in leg_lock_bones:
            pb = arm_ob.pose.bones[bname]
            ang = math.degrees(pb.rotation_quaternion.angle)
            loc = pb.location.length
            max_leg_deg = max(max_leg_deg, ang)
            max_leg_m = max(max_leg_m, loc)

    # 6. Export GLB (roblox_gltf), FBX (roblox), and RobloxClip JSON
    glb_path = os.path.join(exp_dir, f"{name}.glb")
    fbx_path = os.path.join(exp_dir, f"{name}_Idle.fbx")
    json_path = os.path.join(exp_dir, f"{name}_Idle_RobloxClip.json")

    scene.frame_start = 1
    scene.frame_end = 91
    glb_rep = export_asset.run(preset="roblox_gltf", objects=[arm_ob.name, name], out=glb_path)
    fbx_rep = export_asset.run(preset="roblox", objects=[arm_ob.name, name], out=fbx_path)
    scene.frame_end = 90
    scene.frame_set(1)

    glb_bin = verify_glb_binary(glb_path)
    height_m = max(v.co.z for v in ob.data.vertices) - min(v.co.z for v in ob.data.vertices)
    clip_rep = export_roblox_clip_json(arm_ob, act, json_path, height_m, cfg["target_studs"])

    # 7. Studio lookdev lighting, pack 2K textures, save final .blend, and render QA sheets
    cam = setup_studio_lighting(scene)
    bpy.ops.file.pack_all()
    blend_path = os.path.join(out_dir, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    b1 = blend_path + "1"
    if os.path.exists(b1):
        os.remove(b1)

    renders = render_sheets(scene, cam, name, rnd_dir)

    # 8. Round-trip verify FBX in an empty scene!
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

    return {
        "name": name,
        "out_dir": out_dir,
        "blend": {"path": blend_path, "bytes": os.path.getsize(blend_path)},
        "glb": glb_bin,
        "fbx": {"path": fbx_path, "bytes": os.path.getsize(fbx_path), "roundtrip": fbx_rt},
        "clip_json": clip_rep,
        "textures": tex_paths,
        "renders": renders,
        "bind": bind_rep,
        "qa_roblox": {"pass": qa_roblox["pass"], "errors": qa_roblox["errors"], "warnings": qa_roblox["warnings"], "metrics": qa_roblox["objects"][name]},
        "qa_game": {"pass": qa_game["pass"], "errors": qa_game["errors"], "warnings": qa_game["warnings"]},
        "rig_check": {"pass": rc_roblox["pass"], "errors": rc_roblox["errors"], "warnings": rc_roblox["warnings"]},
        "loop_check": lc_idle,
        "leg_lock_check": {"max_leg_deg": round(max_leg_deg, 6), "max_leg_m": round(max_leg_m, 6)},
    }


def main():
    summary = {}
    for cfg in CONFIGS:
        print(f"=== PROCESSING {cfg['name']} ===", flush=True)
        summary[cfg["name"]] = process_character(cfg)
    out_summary = os.path.join(SCRATCH, "build_summary.json")
    with open(out_summary, "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)
    print("@@ALL_DONE@@", out_summary, flush=True)


if __name__ == "__main__":
    main()
