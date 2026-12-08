"""Asset QA, 2K PBR Texture Baking, Game Export (.glb / .fbx), Re-Import + COLOR_0 Verification,
Pose Clearance Verification, and Final Cycles Showcase Renders for Honeybee Pig (P012, Blender 5.3).

Stages:
  --stage bake          : Bake 2K PBR maps (Color, Roughness, Normal, AO) & wire M_HoneybeePig_Baked
  --stage qa_final      : Final QA check (`game` & `roblox`) + `rig_check` + `loop_check` + pose check
  --stage export        : Strip color_attributes in-memory (NO blend overwrite) & export .glb + .fbx
  --stage verify_export : Verify .glb JSON has ZERO COLOR_0 + re-import .glb & .fbx into fresh scenes
  --stage render        : Render Hero 3/4 (1280x1280), 4-View Ortho Reference (1600x1600), QA Contact Sheet
  --stage all           : Run bake -> qa_final -> export -> render
"""
import argparse
import json
import math
import os
import shutil
import struct
import sys
import tempfile
import time

import bpy
import numpy as np
from mathutils import Vector

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS_DIR = os.path.join(REPO_ROOT, "tools", "blender-skills", "skills")
PIG_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "HoneybeePig")
TEXTURES_DIR = os.path.join(PIG_DIR, "textures")
EXPORTS_DIR = os.path.join(PIG_DIR, "exports")
RENDERS_DIR = os.path.join(PIG_DIR, "renders")

for sub in (
    "blender-asset-qa/scripts",
    "blender-texture-baking/scripts",
    "blender-export-pipelines/scripts",
    "blender-rendering/scripts",
    "blender-character-rigging/scripts",
    "blender-animation/scripts",
):
    p = os.path.join(SKILLS_DIR, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import _bpyx as bx  # noqa: E402
import export_asset  # noqa: E402
import loop_check  # noqa: E402
import qa_check  # noqa: E402
import review_shots  # noqa: E402
import rig_check  # noqa: E402

# Studio background color #E6EAEF in sRGB [0..1]
BG_SRGB = (0xE6 / 255.0, 0xEA / 255.0, 0xEF / 255.0)
DIVIDER_SRGB = (0xC5 / 255.0, 0xCC / 255.0, 0xD4 / 255.0)
LABEL_SRGB = (0x66 / 255.0, 0x6F / 255.0, 0x7A / 255.0)


def _in_excluded_collection(ob):
    excl = {"references", "reference", "studio", "lighting", "cameras", "backdrop"}
    for col in ob.users_collection:
        if col.name.strip().lower() in excl:
            return True
    return False


def find_pig_meshes():
    meshes = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        if _in_excluded_collection(o):
            continue
        lname = o.name.lower()
        if any(k in lname for k in ("studio", "backdrop", "floor", "ground", "shadow", "ref_", "camera", "light")):
            continue
        meshes.append(o)
    meshes.sort(key=lambda o: (0 if "honeybeepig" in o.name.lower() else 1, o.name))
    return meshes


def find_armature():
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE" and not _in_excluded_collection(o)]
    arms.sort(key=lambda o: (0 if "honeybeepig" in o.name.lower() else 1, o.name))
    return arms[0] if arms else None


def setup_cycles_gpu(sc, prefer_gpu=True):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    if not prefer_gpu:
        return "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = backend
            except TypeError:
                continue
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                sc.cycles.device = "GPU"
                return backend
    except Exception:
        pass
    return "CPU"


def world_bounds(obs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in obs:
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        try:
            for v in me.vertices:
                pts.append(o.matrix_world @ v.co)
        finally:
            eo.to_mesh_clear()
    if not pts:
        return Vector(), Vector(), Vector()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi, (lo + hi) * 0.5


def inspect_materials(meshes):
    info = {}
    for o in meshes:
        mats = []
        for slot in o.material_slots:
            m = slot.material
            if m is None:
                mats.append({"name": None})
                continue
            nt = m.node_tree
            node_types = [n.type for n in nt.nodes] if nt else []
            has_bsdf = "BSDF_PRINCIPLED" in node_types
            view_dep = any(t in ("LAYER_WEIGHT", "FRESNEL", "CAMERA", "NEW_GEOMETRY") for t in node_types)
            mats.append({
                "name": m.name,
                "has_principled": has_bsdf,
                "node_types": sorted(set(node_types)),
                "has_view_or_geom_nodes": view_dep,
            })
        info[o.name] = mats
    return info


def check_prop_poses(ob, arm):
    """Verify across Idle, Walk, HappyHop that wings clear ears and stay seated in the back."""
    me = ob.data
    # Identify wing verts (UV U > 0.82, V < 0.60) and ear verts (Z > 0.73, |X| > 0.11, Y < -0.18, UV U < 0.81)
    uv_data = me.uv_layers.active.data
    vert_uv = {}
    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vi = me.loops[li].vertex_index
            if vi not in vert_uv:
                vert_uv[vi] = tuple(uv_data[li].uv)

    wing_verts = [vi for vi, (u, v) in vert_uv.items() if u > 0.82 and v < 0.60]
    ant_verts = [vi for vi, (u, v) in vert_uv.items() if u > 0.82 and v >= 0.60]
    ear_verts = [
        v.index for v in me.vertices
        if vert_uv.get(v.index, (0, 0))[0] < 0.81
        and v.co.z > 0.73 and abs(v.co.x) > 0.11 and v.co.y < -0.18
    ]
    back_verts = [
        v.index for v in me.vertices
        if vert_uv.get(v.index, (0, 0))[0] < 0.81
        and abs(v.co.x) < 0.10 and -0.02 <= v.co.y <= 0.14 and v.co.z > 0.74
    ]

    sc = bpy.context.scene
    ad = arm.animation_data
    prev_act = ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    report = {}
    try:
        for act_name in ("Idle", "Walk", "HappyHop"):
            act = bpy.data.actions.get(act_name)
            if not act:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]
            f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
            frames = sorted(set(range(f0, f1 + 1, 4)) | {f0, f1})
            min_wing_ear_gap = 999.0
            max_wing_root_above_back = -999.0
            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                em = eo.to_mesh()
                try:
                    w_pts = np.array([tuple(ob.matrix_world @ em.vertices[i].co) for i in wing_verts], dtype=np.float32)
                    e_pts = np.array([tuple(ob.matrix_world @ em.vertices[i].co) for i in ear_verts], dtype=np.float32)
                    b_pts = np.array([tuple(ob.matrix_world @ em.vertices[i].co) for i in back_verts], dtype=np.float32)
                    # Minimum Euclidean distance between any wing vertex and any ear vertex
                    # Fast vectorized: shape (Nw, 1, 3) - (1, Ne, 3)
                    dists = np.linalg.norm(w_pts[:, None, :] - e_pts[None, :, :], axis=2)
                    gap = float(dists.min())
                    if gap < min_wing_ear_gap:
                        min_wing_ear_gap = gap
                    # Check lowest wing root Z relative to highest local back Z (should stay embedded <= 0)
                    w_min_z = float(w_pts[:, 2].min())
                    b_max_z = float(b_pts[:, 2].max())
                    rel = w_min_z - b_max_z
                    if rel > max_wing_root_above_back:
                        max_wing_root_above_back = rel
                finally:
                    eo.to_mesh_clear()

            report[act_name] = {
                "frames_checked": len(frames),
                "wing_verts": len(wing_verts),
                "ant_verts": len(ant_verts),
                "min_wing_ear_clearance_m": round(min_wing_ear_gap, 4),
                "max_wing_root_minus_back_z_m": round(max_wing_root_above_back, 4),
                "pass": (min_wing_ear_gap > 0.05) and (max_wing_root_above_back < 0.0),
            }
    finally:
        if ad:
            ad.action = prev_act
            if hasattr(ad, "action_slot"):
                try:
                    ad.action_slot = prev_slot
                except Exception:
                    pass
            for tr, m in prev_mutes:
                tr.mute = m
        arm.data.pose_position = "REST"
        bpy.context.view_layer.update()

    return report


# ---------------------------------------------------------------------------
# Stage QA: qa_check (game & roblox) + rig_check + loop_check + prop poses
# ---------------------------------------------------------------------------
def stage_qa(profile_list=("game", "roblox")):
    bx.object_mode()
    arm = find_armature()
    prev_pose = None
    if arm:
        prev_pose = arm.data.pose_position
        arm.data.pose_position = "REST"
        bpy.context.view_layer.update()

    try:
        meshes = find_pig_meshes()
        if not meshes:
            raise RuntimeError("No pig mesh objects found in blend file")
        names = [o.name for o in meshes]
        lo, hi, center = world_bounds(meshes)
        dims = hi - lo

        results = {}
        for prof in profile_list:
            results[prof] = qa_check.run(objects=names, profile=prof)

        rig_res = None
        loop_res = {}
        pose_res = None
        arm_info = None
        if arm:
            rig_res = rig_check.run(armature=arm.name, meshes=names)
            pose_res = check_prop_poses(meshes[0], arm)
            arm.data.pose_position = "POSE"
            ad = arm.animation_data
            prev_act = ad.action if ad else None
            prev_slot = getattr(ad, "action_slot", None) if ad else None
            prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
            for tr, _ in prev_mutes:
                tr.mute = True
            try:
                for a in bpy.data.actions:
                    loop_res[a.name] = loop_check.run(object=arm.name, action=a.name)
            finally:
                if ad:
                    ad.action = prev_act
                    if hasattr(ad, "action_slot"):
                        try:
                            ad.action_slot = prev_slot
                        except Exception:
                            pass
                    for tr, m in prev_mutes:
                        tr.mute = m
                arm.data.pose_position = "REST"
                bpy.context.view_layer.update()

            actions = [
                {
                    "name": a.name,
                    "frame_range": [round(a.frame_range[0], 2), round(a.frame_range[1], 2)],
                    "slots": [s.name_display for s in a.slots] if hasattr(a, "slots") else [],
                }
                for a in bpy.data.actions
            ]
            nla = []
            if arm.animation_data and arm.animation_data.nla_tracks:
                for tr in arm.animation_data.nla_tracks:
                    nla.append({
                        "track": tr.name,
                        "mute": tr.mute,
                        "strips": [
                            {
                                "name": st.name,
                                "action": st.action.name if st.action else None,
                                "start": round(st.frame_start, 2),
                                "end": round(st.frame_end, 2),
                            }
                            for st in tr.strips
                        ],
                    })
            arm_info = {
                "name": arm.name,
                "bones": len(arm.data.bones),
                "deform_bones": sum(1 for b in arm.data.bones if b.use_deform),
                "scale": [round(x, 4) for x in arm.scale],
                "actions": actions,
                "nla_tracks": nla,
            }

        return {
            "ok": True,
            "mesh_objects": names,
            "bounds_min": [round(x, 4) for x in lo],
            "bounds_max": [round(x, 4) for x in hi],
            "dimensions_m": [round(x, 4) for x in dims],
            "center_m": [round(x, 4) for x in center],
            "materials": inspect_materials(meshes),
            "armature": arm_info,
            "qa": results,
            "rig_check": rig_res,
            "loop_check": loop_res,
            "prop_pose_check": pose_res,
        }
    finally:
        if arm and prev_pose is not None:
            arm.data.pose_position = prev_pose
            bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Stage Bake: 2K Cycles OPTIX PBR Maps & M_HoneybeePig_Baked
# ---------------------------------------------------------------------------
def _signal_override_basecolor(mats):
    undo = []
    for mat in mats:
        nt = mat.node_tree
        if not nt:
            continue
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) \
            or bx.node(nt, "OUTPUT_MATERIAL")
        if out is None:
            continue
        prev = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        bsdf = bx.node(nt, "BSDF_PRINCIPLED")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        col = em.inputs["Color"]
        if bsdf is not None:
            s = bsdf.inputs["Base Color"]
            if s.is_linked:
                nt.links.new(s.links[0].from_socket, col)
            else:
                col.default_value = tuple(s.default_value)
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        undo.append((nt, em, out, prev))
    return undo


def _restore_override(undo):
    for nt, node, out, prev in reversed(undo):
        nt.nodes.remove(node)
        if out is not None and prev is not None:
            nt.links.new(prev, out.inputs["Surface"])


def _attach_bake_targets(meshes, img):
    nodes = []
    for ob in meshes:
        if not ob.data.materials:
            ob.data.materials.append(bpy.data.materials.new(f"M_{ob.name}"))
        for slot in ob.material_slots:
            if slot.material is None:
                slot.material = bpy.data.materials.new(f"M_{ob.name}")
            nt = slot.material.node_tree
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = img
            n.label = "BAKE_TARGET"
            for other in nt.nodes:
                other.select = False
            n.select = True
            nt.nodes.active = n
            nodes.append((nt, n))
    return nodes


def _ensure_gltf_output_group():
    name = "glTF Material Output"
    ng = bpy.data.node_groups.get(name)
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def _build_baked_material(tex_paths):
    mat_name = "M_HoneybeePig_Baked"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def load_img(path, colorspace, img_name):
        old = bpy.data.images.get(img_name)
        if old is not None:
            bpy.data.images.remove(old)
        img = bpy.data.images.load(path, check_existing=False)
        img.name = img_name
        img.colorspace_settings.name = colorspace
        if bpy.data.filepath:
            try:
                img.filepath = bpy.path.relpath(path)
            except ValueError:
                img.filepath = path
        return img

    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.location = (-360, 320)
    tex_col.label = "Base Color"
    tex_col.image = load_img(tex_paths["color"], "sRGB", "T_HoneybeePig_Color")
    nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])

    tex_rgh = nt.nodes.new("ShaderNodeTexImage")
    tex_rgh.location = (-360, 40)
    tex_rgh.label = "Roughness"
    tex_rgh.image = load_img(tex_paths["roughness"], "Non-Color", "T_HoneybeePig_Roughness")
    nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    tex_nrm = nt.nodes.new("ShaderNodeTexImage")
    tex_nrm.location = (-520, -260)
    tex_nrm.label = "Normal"
    tex_nrm.image = load_img(tex_paths["normal"], "Non-Color", "T_HoneybeePig_Normal")
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.location = (-160, -260)
    nrm_map.space = "TANGENT"
    nrm_map.inputs["Strength"].default_value = 1.0
    nt.links.new(tex_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    tex_ao = nt.nodes.new("ShaderNodeTexImage")
    tex_ao.location = (-360, -560)
    tex_ao.label = "Ambient Occlusion"
    tex_ao.image = load_img(tex_paths["ao"], "Non-Color", "T_HoneybeePig_AO")
    gltf_out = nt.nodes.new("ShaderNodeGroup")
    gltf_out.node_tree = _ensure_gltf_output_group()
    gltf_out.location = (180, -520)
    gltf_out.label = "glTF Material Output"
    nt.links.new(tex_ao.outputs["Color"], gltf_out.inputs["Occlusion"])

    return mat


def stage_bake(res=2048, margin_px=16, ao_samples=64, save_blend=True):
    bx.object_mode()
    os.makedirs(TEXTURES_DIR, exist_ok=True)
    meshes = find_pig_meshes()
    if not meshes:
        raise RuntimeError("No pig mesh objects found for baking")
    arm = find_armature()
    sc = bpy.context.scene

    lookdev_mat = bpy.data.materials.get("M_HoneybeePig_Lookdev")
    if lookdev_mat is not None:
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(lookdev_mat)
            if o.data.polygons:
                o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))

    prev_engine = sc.render.engine
    prev_samples = sc.cycles.samples
    prev_denoise = sc.cycles.use_denoising
    prev_pose = arm.data.pose_position if arm else None
    hidden_render = {o: o.hide_render for o in bpy.data.objects}

    if arm:
        arm.data.pose_position = "REST"
    for o in bpy.data.objects:
        o.hide_render = o not in meshes
    bpy.context.view_layer.update()

    backend = setup_cycles_gpu(sc, prefer_gpu=True)
    sc.cycles.use_denoising = False
    bake = sc.render.bake
    bake.margin = margin_px
    bake.margin_type = "EXTEND"
    bake.use_selected_to_active = False
    bake.normal_space = "TANGENT"
    bake.normal_r, bake.normal_g, bake.normal_b = "POS_X", "POS_Y", "POS_Z"
    bake.target = "IMAGE_TEXTURES"
    bake.use_clear = True

    for o in meshes:
        if not o.data.uv_layers:
            raise RuntimeError(f"{o.name} has no UV map!")

    src_mats = {s.material for o in meshes for s in o.material_slots if s.material}
    bx.select_only(meshes, active=meshes[0])

    tex_specs = [
        ("color", "T_HoneybeePig_Color", "sRGB", False, "EMIT", 16),
        ("roughness", "T_HoneybeePig_Roughness", "Non-Color", True, "ROUGHNESS", 16),
        ("normal", "T_HoneybeePig_Normal", "Non-Color", True, "NORMAL", 16),
        ("ao", "T_HoneybeePig_AO", "Non-Color", True, "AO", ao_samples),
    ]
    tex_paths = {}
    tex_stats = {}

    try:
        for key, img_name, cspace, is_data, btype, samples in tex_specs:
            t0 = time.time()
            sc.cycles.samples = samples
            tmp_name = f"__BAKE_{img_name}"
            old = bpy.data.images.get(tmp_name)
            if old:
                bpy.data.images.remove(old)
            img = bpy.data.images.new(tmp_name, res, res, alpha=False, is_data=is_data)
            img.colorspace_settings.name = cspace
            if key == "normal":
                img.generated_color = (0.5, 0.5, 1.0, 1.0)
            elif key == "ao":
                img.generated_color = (1.0, 1.0, 1.0, 1.0)

            targets = _attach_bake_targets(meshes, img)
            undo = []
            try:
                if key == "color":
                    undo = _signal_override_basecolor(src_mats)
                r = bpy.ops.object.bake(type=btype)
                if r != {"FINISHED"}:
                    raise RuntimeError(f"Cycles bake failed for {key}: {r}")
            finally:
                _restore_override(undo)
                for nt, n in targets:
                    nt.nodes.remove(n)

            out_path = os.path.join(TEXTURES_DIR, f"{img_name}.png")
            img.filepath_raw = out_path
            img.file_format = "PNG"
            img.save()

            px = np.empty(res * res * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            rgb = px.reshape(-1, 4)[:, :3]
            tex_paths[key] = out_path
            tex_stats[key] = {
                "path": out_path,
                "res": [res, res],
                "colorspace": cspace,
                "kb": round(os.path.getsize(out_path) / 1024.0, 1),
                "min_rgb": [round(float(x), 3) for x in rgb.min(axis=0)],
                "max_rgb": [round(float(x), 3) for x in rgb.max(axis=0)],
                "mean_rgb": [round(float(x), 3) for x in rgb.mean(axis=0)],
                "sec": round(time.time() - t0, 2),
            }
            bpy.data.images.remove(img)

        for sm in src_mats:
            if sm and sm.name != "M_HoneybeePig_Baked":
                sm.use_fake_user = True

        baked_mat = _build_baked_material(tex_paths)
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(baked_mat)
            if o.data.polygons:
                o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))

        for img in list(bpy.data.images):
            if img.name.startswith("__BAKE_"):
                bpy.data.images.remove(img)

    finally:
        for o, h in hidden_render.items():
            if o.name in bpy.data.objects:
                o.hide_render = h
        if arm and prev_pose is not None:
            arm.data.pose_position = prev_pose
        sc.render.engine = prev_engine
        sc.cycles.samples = prev_samples
        sc.cycles.use_denoising = prev_denoise
        bpy.context.view_layer.update()

    if save_blend and bpy.data.filepath:
        bpy.ops.wm.save_mainfile()

    return {
        "ok": True,
        "device": backend,
        "material": "M_HoneybeePig_Baked",
        "meshes_updated": [o.name for o in meshes],
        "textures": tex_stats,
        "saved": bpy.data.filepath if save_blend else None,
    }


# ---------------------------------------------------------------------------
# Stage Export (.glb & .fbx) — CRITICAL: strip ALL color_attributes in-memory
# ---------------------------------------------------------------------------
def stage_export():
    bx.object_mode()
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    meshes = find_pig_meshes()
    arm = find_armature()
    if not meshes:
        raise RuntimeError("No pig meshes found to export")

    # CRITICAL: Strip ALL color_attributes (PartBase, PartMask, IslandMask, etc.)
    # from the in-memory mesh BEFORE exporting .glb / .fbx so ZERO COLOR_0 leaks
    # into Roblox (do NOT overwrite .blend after stripping!).
    stripped = {}
    for o in meshes:
        me = o.data
        names = [a.name for a in me.color_attributes]
        while len(me.color_attributes) > 0:
            me.color_attributes.remove(me.color_attributes[0])
        me.update()
        stripped[o.name] = names
        assert len(me.color_attributes) == 0, f"Failed to strip color_attributes on {o.name}"

    targets = [arm.name] + [o.name for o in meshes] if arm else [o.name for o in meshes]
    has_nla = bool(arm and arm.animation_data and any(len(tr.strips) > 0 for tr in arm.animation_data.nla_tracks))
    gltf_anim_mode = "NLA_TRACKS" if has_nla else "ACTIONS"

    glb_path = os.path.join(EXPORTS_DIR, "HoneybeePig.glb")
    fbx_path = os.path.join(EXPORTS_DIR, "HoneybeePig.fbx")

    glb_res = export_asset.run(
        preset="roblox_gltf",
        objects=targets,
        out=glb_path,
        set=[
            f"export_animation_mode={gltf_anim_mode}",
            "export_nla_strips=true",
            "export_nla_strips_merged_animation_name=Animation",
            "export_image_format=AUTO",
            "export_def_bones=false",
        ],
    )

    fbx_res = export_asset.run(
        preset="roblox",
        objects=targets,
        out=fbx_path,
        set=[
            "bake_anim=true",
            "bake_anim_use_nla_strips=false",
            "bake_anim_use_all_actions=true",
            "use_armature_deform_only=false",
        ],
    )

    return {
        "ok": bool(glb_res.get("ok") and fbx_res.get("ok")),
        "stripped_color_attributes": stripped,
        "gltf_anim_mode": gltf_anim_mode,
        "glb": glb_res,
        "fbx": fbx_res,
    }


# ---------------------------------------------------------------------------
# Stage Verify Export (parse .glb JSON for ZERO COLOR_0 + fresh re-import)
# ---------------------------------------------------------------------------
def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _inspect_glb_json_color_attrs(glb_path):
    """Parse GLB JSON chunk directly and verify ZERO COLOR_0 / COLOR_* attributes exist."""
    with open(glb_path, "rb") as fp:
        magic, version, length = struct.unpack("<III", fp.read(12))
        if magic != 0x46546C67:
            raise RuntimeError(f"Invalid GLB magic: {hex(magic)}")
        chunk_len, chunk_type = struct.unpack("<II", fp.read(8))
        if chunk_type != 0x4E4F534A:  # JSON
            raise RuntimeError(f"First GLB chunk is not JSON: {hex(chunk_type)}")
        gltf = json.loads(fp.read(chunk_len).decode("utf-8"))

    found_color_attrs = []
    prim_attrs = []
    for m in gltf.get("meshes", []):
        for pi, prim in enumerate(m.get("primitives", [])):
            attrs = sorted(prim.get("attributes", {}).keys())
            prim_attrs.append({"mesh": m.get("name"), "prim": pi, "attributes": attrs})
            for a in attrs:
                if a.startswith("COLOR_"):
                    found_color_attrs.append(f"{m.get('name')}[{pi}].{a}")
    return {
        "color_attrs_found": found_color_attrs,
        "color_0_absent": len(found_color_attrs) == 0,
        "primitive_attributes": prim_attrs,
    }


def stage_verify_export():
    glb_path = os.path.join(EXPORTS_DIR, "HoneybeePig.glb")
    fbx_path = os.path.join(EXPORTS_DIR, "HoneybeePig.fbx")
    report = {"ok": True, "glb": None, "fbx": None}

    _clear_scene()
    if not os.path.exists(glb_path) or os.path.getsize(glb_path) == 0:
        raise RuntimeError(f"Missing or empty GLB: {glb_path}")

    glb_color_check = _inspect_glb_json_color_attrs(glb_path)
    if not glb_color_check["color_0_absent"]:
        raise RuntimeError(f"GLB contains forbidden COLOR_* attributes: {glb_color_check['color_attrs_found']}")

    glb_meta = export_asset.glb_summary(glb_path)
    r = bpy.ops.import_scene.gltf(filepath=glb_path)
    if r != {"FINISHED"}:
        raise RuntimeError(f"GLB re-import failed: {r}")
    bpy.context.view_layer.update()

    bone_shapes = {
        pb.custom_shape for a in bpy.data.objects if a.type == "ARMATURE"
        for pb in a.pose.bones if pb.custom_shape is not None
    }
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in bone_shapes]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    for o in meshes:
        if len(o.data.color_attributes) != 0:
            raise RuntimeError(
                f"GLB re-imported mesh {o.name} still has color_attributes: "
                f"{[a.name for a in o.data.color_attributes]}"
            )

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo, hi, _ = world_bounds(meshes)
    glb_actions = [
        {"name": a.name, "frames": [round(a.frame_range[0], 1), round(a.frame_range[1], 1)]}
        for a in bpy.data.actions
    ]
    report["glb"] = {
        "path": glb_path,
        "kb": round(os.path.getsize(glb_path) / 1024.0, 1),
        "color_check": glb_color_check,
        "reimport_color_attrs": {o.name: [a.name for a in o.data.color_attributes] for o in meshes},
        "glb_summary": glb_meta,
        "reimport_meshes": [o.name for o in meshes],
        "reimport_tris": tris,
        "reimport_dimensions_m": [round(x, 4) for x in (hi - lo)],
        "reimport_min_z": round(float(lo.z), 4),
        "reimport_armatures": [
            {"name": a.name, "bones": len(a.data.bones), "scale": [round(x, 4) for x in a.scale]}
            for a in arms
        ],
        "reimport_materials": [m.name for m in bpy.data.materials],
        "reimport_images": [
            {"name": im.name, "size": list(im.size), "colorspace": im.colorspace_settings.name}
            for im in bpy.data.images
        ],
        "reimport_actions": glb_actions,
    }

    _clear_scene()
    if not os.path.exists(fbx_path) or os.path.getsize(fbx_path) == 0:
        raise RuntimeError(f"Missing or empty FBX: {fbx_path}")
    r = bpy.ops.import_scene.fbx(filepath=fbx_path)
    if r != {"FINISHED"}:
        raise RuntimeError(f"FBX re-import failed: {r}")
    bpy.context.view_layer.update()

    bone_shapes = {
        pb.custom_shape for a in bpy.data.objects if a.type == "ARMATURE"
        for pb in a.pose.bones if pb.custom_shape is not None
    }
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in bone_shapes]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    for o in meshes:
        if len(o.data.color_attributes) != 0:
            raise RuntimeError(
                f"FBX re-imported mesh {o.name} still has color_attributes: "
                f"{[a.name for a in o.data.color_attributes]}"
            )

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo, hi, _ = world_bounds(meshes)
    fbx_actions = [
        {"name": a.name, "frames": [round(a.frame_range[0], 1), round(a.frame_range[1], 1)]}
        for a in bpy.data.actions
    ]
    report["fbx"] = {
        "path": fbx_path,
        "kb": round(os.path.getsize(fbx_path) / 1024.0, 1),
        "reimport_color_attrs": {o.name: [a.name for a in o.data.color_attributes] for o in meshes},
        "reimport_meshes": [o.name for o in meshes],
        "reimport_tris": tris,
        "reimport_dimensions_m": [round(x, 4) for x in (hi - lo)],
        "reimport_min_z": round(float(lo.z), 4),
        "reimport_armatures": [
            {"name": a.name, "bones": len(a.data.bones), "scale": [round(x, 4) for x in a.scale]}
            for a in arms
        ],
        "reimport_materials": [m.name for m in bpy.data.materials],
        "reimport_actions": fbx_actions,
    }
    return report


# ---------------------------------------------------------------------------
# Stage Render: Hero 3/4 (1280x1280), 4-View Ortho Reference (1600x1600), QA Contact Sheet
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
}


def _draw_label(canvas_topdown, text, x0, y0, scale=4, color_rgb=LABEL_SRGB):
    h, w, _ = canvas_topdown.shape
    cx = x0
    for ch in text:
        glyph = FONT_5X7.get(ch)
        if glyph is None:
            cx += 4 * scale
            continue
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    yy0 = y0 + r * scale
                    yy1 = min(h, yy0 + scale)
                    xx0 = cx + c * scale
                    xx1 = min(w, xx0 + scale)
                    if 0 <= yy0 < h and 0 <= xx0 < w:
                        canvas_topdown[yy0:yy1, xx0:xx1, 0] = color_rgb[0]
                        canvas_topdown[yy0:yy1, xx0:xx1, 1] = color_rgb[1]
                        canvas_topdown[yy0:yy1, xx0:xx1, 2] = color_rgb[2]
        cx += 6 * scale


def _load_rgba_srgb(path):
    im = bpy.data.images.load(path, check_existing=False)
    try:
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        return buf.reshape(h, w, 4)
    finally:
        bpy.data.images.remove(im)


def _save_rgb_srgb(arr_bottomup, out_path):
    h, w, _ = arr_bottomup.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(arr_bottomup, 0.0, 1.0)
    im = bpy.data.images.new("__OUT_COMP", w, h, alpha=False, is_data=True)
    try:
        im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(rgba.ravel())
        im.filepath_raw = out_path
        im.file_format = "PNG"
        im.save()
    finally:
        bpy.data.images.remove(im)


def _composite_over_bg(rgba_bottomup, bg_srgb=BG_SRGB):
    a = np.clip(rgba_bottomup[..., 3:4], 0.0, 1.0)
    fg = rgba_bottomup[..., :3]
    bg = np.array(bg_srgb, dtype=np.float32).reshape(1, 1, 3)
    return fg * a + bg * (1.0 - a)


def _add_area_light(col, name, location, target, energy, size, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "DISK"
    ld.size = size
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    col.objects.link(ob)
    ob.location = Vector(location)
    direction = (Vector(target) - ob.location).normalized()
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob


def _setup_studio_scene(center, dims):
    sc = bpy.context.scene
    col = bpy.data.collections.new("__RENDER_STUDIO")
    sc.collection.children.link(col)

    span = max(dims.x, dims.y, dims.z, 0.8)
    cx, cy, cz = center.x, center.y, center.z

    world = bpy.data.worlds.new("__STUDIO_WORLD")
    sc.world = world
    nt = world.node_tree
    bg = bx.node(nt, "BACKGROUND")
    if bg:
        bg.inputs["Color"].default_value = (0.92, 0.94, 0.97, 1.0)
        bg.inputs["Strength"].default_value = 0.50

    _add_area_light(
        col,
        "Studio_Key",
        location=(cx + span * 1.45, cy - span * 1.75, cz + span * 1.85),
        target=(cx, cy, cz),
        energy=150.0 * (span ** 2),
        size=span * 1.6,
        color=(1.0, 0.985, 0.97),
    )
    fill = _add_area_light(
        col,
        "Studio_Fill",
        location=(cx - span * 1.9, cy - span * 1.35, cz + span * 0.95),
        target=(cx, cy, cz),
        energy=78.0 * (span ** 2),
        size=span * 2.2,
        color=(0.96, 0.98, 1.0),
    )
    fill.data.use_shadow = False
    rim = _add_area_light(
        col,
        "Studio_Rim",
        location=(cx - span * 0.4, cy + span * 2.0, cz + span * 1.85),
        target=(cx, cy, cz),
        energy=105.0 * (span ** 2),
        size=span * 2.0,
        color=(1.0, 0.97, 0.96),
    )
    rim.data.use_shadow = False
    under = _add_area_light(
        col,
        "Studio_UnderFill",
        location=(cx + span * 0.9, cy - span * 1.1, cz - span * 2.0),
        target=(cx, cy, cz),
        energy=75.0 * (span ** 2),
        size=span * 2.4,
        color=(0.99, 0.98, 1.0),
    )
    under.data.use_shadow = False
    under.hide_render = True

    bpy.ops.mesh.primitive_plane_add(size=span * 10.0, location=(cx, cy, 0.0))
    floor = bpy.context.active_object
    floor.name = "Studio_ShadowCatcher"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col.objects.link(floor)
    floor.is_shadow_catcher = True

    return col, world, under, floor


def stage_render(hero_res=1280, ortho_quad_res=800, samples=128):
    bx.object_mode()
    os.makedirs(RENDERS_DIR, exist_ok=True)
    meshes = find_pig_meshes()
    if not meshes:
        raise RuntimeError("No pig mesh objects found for rendering")
    arm = find_armature()
    sc = bpy.context.scene

    if arm:
        arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    lo, hi, center = world_bounds(meshes)
    dims = hi - lo

    for o in bpy.data.objects:
        o.hide_render = o not in meshes

    # 1. QA Contact Sheet via blender-asset-qa/scripts/review_shots.py
    qa_sheet_path = os.path.join(RENDERS_DIR, "HoneybeePig_QA_ContactSheet.png")
    qa_sheet_res = review_shots.run(
        objects=[o.name for o in meshes],
        out=qa_sheet_path,
        views=["front", "right", "back", "left", "top", "three_quarter"],
        mode="solid",
        res=512,
    )
    for p in qa_sheet_res.get("views", []):
        if os.path.exists(p) and os.path.abspath(p) != os.path.abspath(qa_sheet_path):
            os.remove(p)

    # 2. Cycles GPU Studio for Hero 3/4 + 4-View Ortho Reference renders
    backend = setup_cycles_gpu(sc, prefer_gpu=True)
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPTIX" if backend == "OPTIX" else "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.sample_clamp_indirect = 8.0

    try:
        sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.14

    r = sc.render
    r.film_transparent = True
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    r.resolution_percentage = 100

    col, _world, under_light, shadow_floor = _setup_studio_scene(center, dims)
    cam_data = bpy.data.cameras.new("Studio_Cam")
    cam = bpy.data.objects.new("Studio_Cam", cam_data)
    col.objects.link(cam)
    sc.camera = cam

    tmp_dir = tempfile.mkdtemp(prefix="honeybee_pig_renders_")
    try:
        # ---- A. Hero 3/4 Beauty Render (1280x1280) ----
        cam_data.type = "PERSP"
        cam_data.lens = 58.0
        radius = dims.length * 0.5
        fov = 2.0 * math.atan(cam_data.sensor_width / (2.0 * cam_data.lens))
        dist = (radius / math.sin(fov * 0.5)) * 1.02
        view_dir = Vector((0.80, -0.78, 0.17)).normalized()
        aim = Vector((center.x, center.y - dims.y * 0.02, center.z + dims.z * 0.01))
        cam.location = aim + view_dir * dist
        cam.rotation_euler = (aim - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
        cam_data.clip_start = 0.05
        cam_data.clip_end = dist * 10.0

        shadow_floor.hide_render = False
        under_light.hide_render = True
        r.resolution_x = hero_res
        r.resolution_y = hero_res
        hero_tmp = os.path.join(tmp_dir, "hero_rgba.png")
        r.filepath = hero_tmp
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        hero_sec = round(time.time() - t0, 2)

        hero_rgba = _load_rgba_srgb(hero_tmp)
        hero_comp = _composite_over_bg(hero_rgba, BG_SRGB)
        hero_path = os.path.join(RENDERS_DIR, "HoneybeePig_Hero_34.png")
        _save_rgb_srgb(hero_comp, hero_path)

        # ---- B. 4-View Orthographic Reference Render (1600x1600: FRONT / SIDE / TOP / BOTTOM) ----
        cam_data.type = "ORTHO"
        max_dim = max(dims.x, dims.y, dims.z)
        cam_data.ortho_scale = max_dim * 1.28
        ortho_dist = max_dim * 4.0
        cam_data.clip_start = 0.05
        cam_data.clip_end = ortho_dist * 4.0
        shadow_floor.hide_render = True

        r.resolution_x = ortho_quad_res
        r.resolution_y = ortho_quad_res

        ortho_specs = [
            ("FRONT", Vector((center.x, center.y - ortho_dist, center.z)),
             Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler(), False),
            ("SIDE", Vector((center.x + ortho_dist, center.y, center.z)),
             Vector((-1, 0, 0)).to_track_quat("-Z", "Y").to_euler(), False),
            ("TOP", Vector((center.x, center.y, center.z + ortho_dist)),
             (0.0, 0.0, 0.0), False),
            ("BOTTOM", Vector((center.x, center.y, center.z - ortho_dist)),
             (math.pi, 0.0, 0.0), True),
        ]

        quads = {}
        t_ortho = time.time()
        for label, loc, rot, use_under in ortho_specs:
            cam.location = loc
            cam.rotation_euler = rot
            under_light.hide_render = not use_under
            qp = os.path.join(tmp_dir, f"ortho_{label}.png")
            r.filepath = qp
            bpy.ops.render.render(write_still=True)
            quads[label] = _composite_over_bg(_load_rgba_srgb(qp), BG_SRGB)
        ortho_sec = round(time.time() - t_ortho, 2)

        q = ortho_quad_res
        sheet_td = np.empty((q * 2, q * 2, 3), dtype=np.float32)
        sheet_td[0:q, 0:q] = quads["FRONT"][::-1]
        sheet_td[0:q, q:2 * q] = quads["SIDE"][::-1]
        sheet_td[q:2 * q, 0:q] = quads["TOP"][::-1]
        sheet_td[q:2 * q, q:2 * q] = quads["BOTTOM"][::-1]

        div = np.array(DIVIDER_SRGB, dtype=np.float32)
        sheet_td[q - 1:q + 2, :, :] = div
        sheet_td[:, q - 1:q + 2, :] = div

        pad_x, pad_y = 28, 26
        _draw_label(sheet_td, "FRONT", pad_x, pad_y, scale=4)
        _draw_label(sheet_td, "SIDE", q + pad_x, pad_y, scale=4)
        _draw_label(sheet_td, "TOP", pad_x, q + pad_y, scale=4)
        _draw_label(sheet_td, "BOTTOM", q + pad_x, q + pad_y, scale=4)

        ortho_path = os.path.join(RENDERS_DIR, "HoneybeePig_Ortho_4View_Reference.png")
        _save_rgb_srgb(sheet_td[::-1], ortho_path)

    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    return {
        "ok": True,
        "device": backend,
        "samples": samples,
        "view_transform": sc.view_settings.view_transform,
        "renders": {
            "hero_34": {
                "path": hero_path,
                "res": [hero_res, hero_res],
                "kb": round(os.path.getsize(hero_path) / 1024.0, 1),
                "sec": hero_sec,
            },
            "ortho_4view": {
                "path": ortho_path,
                "res": [ortho_quad_res * 2, ortho_quad_res * 2],
                "kb": round(os.path.getsize(ortho_path) / 1024.0, 1),
                "sec": ortho_sec,
            },
            "qa_contact_sheet": {
                "path": qa_sheet_path,
                "kb": round(os.path.getsize(qa_sheet_path) / 1024.0, 1),
                "layout": qa_sheet_res.get("layout"),
            },
        },
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Honeybee Pig QA, Bake, Export, Verify & Render Pipeline")
    p.add_argument(
        "--stage",
        required=True,
        choices=["bake", "qa_final", "export", "verify_export", "render", "all"],
    )
    p.add_argument("--res", type=int, default=2048)
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--ao-samples", type=int, default=64)
    args = p.parse_args(argv)

    out = {"stage": args.stage}
    if args.stage == "bake":
        out["result"] = stage_bake(res=args.res, ao_samples=args.ao_samples, save_blend=True)
    elif args.stage == "qa_final":
        out["result"] = stage_qa(("game", "roblox"))
    elif args.stage == "export":
        out["result"] = stage_export()
    elif args.stage == "verify_export":
        out["result"] = stage_verify_export()
    elif args.stage == "render":
        out["result"] = stage_render(samples=args.samples)
    elif args.stage == "all":
        out["bake"] = stage_bake(res=args.res, ao_samples=args.ao_samples, save_blend=True)
        out["qa_final"] = stage_qa(("game", "roblox"))
        for prof in ("game", "roblox"):
            if not out["qa_final"]["qa"][prof]["pass"]:
                raise RuntimeError(f"Final QA ({prof}) failed: {out['qa_final']['qa'][prof]['errors']}")
        out["export"] = stage_export()
        out["render"] = stage_render(samples=args.samples)
        out["ok"] = True

    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main()
