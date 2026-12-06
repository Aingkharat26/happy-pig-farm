"""Asset QA, 2K PBR Texture Baking, Game Export (.glb / .fbx), Re-Import Verification,
and Final Cycles Showcase Renders for Cute 3D Normal Pig (Blender 5.3).

Stages:
  --stage qa_mesh       : Pre-rig QA check on NormalPig_Mesh.blend
  --stage bake          : Bake 2K PBR maps (Color, Roughness, Normal, AO) & wire M_NormalPig_Baked
  --stage qa_final      : Final QA check on rigged + baked NormalPig.blend
  --stage export        : Export NormalPig.glb & NormalPig.fbx via blender-export-pipelines
  --stage verify_export : Re-import .glb and .fbx into fresh Blender scenes and verify stats
  --stage render        : Render Hero 3/4, 4-View Orthographic sheet, and QA Contact Sheet
  --stage all           : Run bake -> qa_final -> export -> render (run verify_export separately in fresh Blender)
"""
import argparse
import json
import math
import os
import shutil
import sys
import tempfile
import time

import bpy
import numpy as np
from mathutils import Vector

# ---------------------------------------------------------------------------
# Paths & Blender Skills imports
# ---------------------------------------------------------------------------
REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS_DIR = os.path.join(REPO_ROOT, "tools", "blender-skills", "skills")
PIG_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig")
TEXTURES_DIR = os.path.join(PIG_DIR, "textures")
EXPORTS_DIR = os.path.join(PIG_DIR, "exports")
RENDERS_DIR = os.path.join(PIG_DIR, "renders")

for sub in (
    "blender-asset-qa/scripts",
    "blender-texture-baking/scripts",
    "blender-export-pipelines/scripts",
    "blender-rendering/scripts",
):
    p = os.path.join(SKILLS_DIR, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import _bpyx as bx  # noqa: E402
import export_asset  # noqa: E402
import qa_check  # noqa: E402
import review_shots  # noqa: E402

# Studio background color #E6EAEF in sRGB [0..1]
BG_SRGB = (0xE6 / 255.0, 0xEA / 255.0, 0xEF / 255.0)
DIVIDER_SRGB = (0xC5 / 255.0, 0xCC / 255.0, 0xD4 / 255.0)
LABEL_SRGB = (0x66 / 255.0, 0x6F / 255.0, 0x7A / 255.0)


# ---------------------------------------------------------------------------
# Helpers: scene discovery & GPU selection
# ---------------------------------------------------------------------------
def _in_excluded_collection(ob):
    excl = {"references", "reference", "studio", "lighting", "cameras", "backdrop"}
    for col in ob.users_collection:
        if col.name.strip().lower() in excl:
            return True
    return False


def find_pig_meshes():
    """Return pig MESH objects (excluding reference/studio/backdrop helpers)."""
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
    # Prefer NormalPig_Mesh first if present
    meshes.sort(key=lambda o: (0 if "normalpig" in o.name.lower() else 1, o.name))
    return meshes


def find_armature():
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE" and not _in_excluded_collection(o)]
    arms.sort(key=lambda o: (0 if "normalpig" in o.name.lower() else 1, o.name))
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


# ---------------------------------------------------------------------------
# Stage 1 & Stage 2 QA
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

        arm_info = None
        if arm:
            actions = []
            for a in bpy.data.actions:
                actions.append({
                    "name": a.name,
                    "frame_range": [round(a.frame_range[0], 2), round(a.frame_range[1], 2)],
                    "slots": [s.name_display for s in a.slots] if hasattr(a, "slots") else [],
                })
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
        }
    finally:
        if arm and prev_pose is not None:
            arm.data.pose_position = prev_pose
            bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Stage 2A: 2K PBR Baking + Wiring M_NormalPig_Baked
# ---------------------------------------------------------------------------
def _signal_override_basecolor(mats):
    """Route each material's Principled BSDF Base Color directly into an Emission shader for pure albedo bake."""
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
                v = s.default_value
                col.default_value = tuple(v)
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
    """Create or retrieve standard 'glTF Material Output' node group with Occlusion input."""
    name = "glTF Material Output"
    ng = bpy.data.node_groups.get(name)
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def _build_baked_material(tex_paths):
    mat_name = "M_NormalPig_Baked"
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
        # Remove existing stale datablock with same name if present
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

    # 1. Color (sRGB)
    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.location = (-360, 320)
    tex_col.label = "Base Color"
    tex_col.image = load_img(tex_paths["color"], "sRGB", "T_NormalPig_Color")
    nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])

    # 2. Roughness (Non-Color)
    tex_rgh = nt.nodes.new("ShaderNodeTexImage")
    tex_rgh.location = (-360, 40)
    tex_rgh.label = "Roughness"
    tex_rgh.image = load_img(tex_paths["roughness"], "Non-Color", "T_NormalPig_Roughness")
    nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    # 3. Normal (Non-Color -> Tangent Normal Map)
    tex_nrm = nt.nodes.new("ShaderNodeTexImage")
    tex_nrm.location = (-520, -260)
    tex_nrm.label = "Normal"
    tex_nrm.image = load_img(tex_paths["normal"], "Non-Color", "T_NormalPig_Normal")
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.location = (-160, -260)
    nrm_map.space = "TANGENT"
    nrm_map.inputs["Strength"].default_value = 1.0
    nt.links.new(tex_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    # 4. AO (Non-Color -> glTF Material Output Occlusion)
    tex_ao = nt.nodes.new("ShaderNodeTexImage")
    tex_ao.location = (-360, -560)
    tex_ao.label = "Ambient Occlusion"
    tex_ao.image = load_img(tex_paths["ao"], "Non-Color", "T_NormalPig_AO")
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

    # Snapshot state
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

    # Ensure active UV map exists on every pig mesh
    for o in meshes:
        if not o.data.uv_layers:
            raise RuntimeError(f"{o.name} has no UV map!")

    src_mats = {s.material for o in meshes for s in o.material_slots if s.material}
    bx.select_only(meshes, active=meshes[0])

    tex_specs = [
        ("color", "T_NormalPig_Color", "sRGB", False, "EMIT", 16),
        ("roughness", "T_NormalPig_Roughness", "Non-Color", True, "ROUGHNESS", 16),
        ("normal", "T_NormalPig_Normal", "Non-Color", True, "NORMAL", 16),
        ("ao", "T_NormalPig_AO", "Non-Color", True, "AO", ao_samples),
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

            # Basic pixel sanity stats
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

        # Preserve original procedural lookdev material(s) as fake-user backup
        for sm in src_mats:
            if sm and sm.name != "M_NormalPig_Baked":
                sm.use_fake_user = True

        # Build clean single game-ready baked material and assign to all faces of pig mesh(es)
        baked_mat = _build_baked_material(tex_paths)
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(baked_mat)
            if o.data.polygons:
                o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))

        # Keep backup of procedural materials? Remove unused orphan bake images, keep file clean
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
        "material": "M_NormalPig_Baked",
        "meshes_updated": [o.name for o in meshes],
        "textures": tex_stats,
        "saved": bpy.data.filepath if save_blend else None,
    }


# ---------------------------------------------------------------------------
# Stage 2C: Game Export (.glb & .fbx)
# ---------------------------------------------------------------------------
def stage_export():
    bx.object_mode()
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    meshes = find_pig_meshes()
    arm = find_armature()
    if not meshes:
        raise RuntimeError("No pig meshes found to export")

    targets = [arm.name] + [o.name for o in meshes] if arm else [o.name for o in meshes]

    # Ensure armature is in POSE mode for animation export and verify NLA tracks exist
    has_nla = bool(arm and arm.animation_data and any(len(tr.strips) > 0 for tr in arm.animation_data.nla_tracks))
    gltf_anim_mode = "NLA_TRACKS" if has_nla else "ACTIONS"

    glb_path = os.path.join(EXPORTS_DIR, "NormalPig.glb")
    fbx_path = os.path.join(EXPORTS_DIR, "NormalPig.fbx")

    # Export GLB (Roblox/Godot/Web/Universal PBR + Armature with Root + 23 deform bones + 3 NLA animations)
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

    # Export FBX (Roblox/Unity/Unreal compatible + embedded textures + all 3 actions as takes)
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
        "gltf_anim_mode": gltf_anim_mode,
        "glb": glb_res,
        "fbx": fbx_res,
    }


# ---------------------------------------------------------------------------
# Stage 2D: Re-Import Verification in Fresh Empty Scene
# ---------------------------------------------------------------------------
def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def stage_verify_export():
    glb_path = os.path.join(EXPORTS_DIR, "NormalPig.glb")
    fbx_path = os.path.join(EXPORTS_DIR, "NormalPig.fbx")
    report = {"ok": True, "glb": None, "fbx": None}

    # 1. Verify GLB
    _clear_scene()
    if not os.path.exists(glb_path) or os.path.getsize(glb_path) == 0:
        raise RuntimeError(f"Missing or empty GLB: {glb_path}")
    glb_meta = export_asset.glb_summary(glb_path)
    r = bpy.ops.import_scene.gltf(filepath=glb_path)
    if r != {"FINISHED"}:
        raise RuntimeError(f"GLB re-import failed: {r}")
    bpy.context.view_layer.update()

    # Exclude Blender glTF importer's helper bone-shape mesh (e.g. "Icosphere" in glTF_not_exported)
    bone_shapes = {
        pb.custom_shape for a in bpy.data.objects if a.type == "ARMATURE"
        for pb in a.pose.bones if pb.custom_shape is not None
    }
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in bone_shapes]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo, hi, _ = world_bounds(meshes)
    glb_actions = [
        {"name": a.name, "frames": [round(a.frame_range[0], 1), round(a.frame_range[1], 1)]}
        for a in bpy.data.actions
    ]
    report["glb"] = {
        "path": glb_path,
        "kb": round(os.path.getsize(glb_path) / 1024.0, 1),
        "glb_summary": glb_meta,
        "reimport_meshes": [o.name for o in meshes],
        "reimport_tris": tris,
        "reimport_dimensions_m": [round(x, 4) for x in (hi - lo)],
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

    # 2. Verify FBX
    _clear_scene()
    if not os.path.exists(fbx_path) or os.path.getsize(fbx_path) == 0:
        raise RuntimeError(f"Missing or empty FBX: {fbx_path}")
    r = bpy.ops.import_scene.fbx(filepath=fbx_path)
    if r != {"FINISHED"}:
        raise RuntimeError(f"FBX re-import failed: {r}")
    bpy.context.view_layer.update()

    # Exclude Blender glTF importer's helper bone-shape mesh (e.g. "Icosphere" in glTF_not_exported)
    bone_shapes = {
        pb.custom_shape for a in bpy.data.objects if a.type == "ARMATURE"
        for pb in a.pose.bones if pb.custom_shape is not None
    }
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in bone_shapes]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo, hi, _ = world_bounds(meshes)
    fbx_actions = [
        {"name": a.name, "frames": [round(a.frame_range[0], 1), round(a.frame_range[1], 1)]}
        for a in bpy.data.actions
    ]
    report["fbx"] = {
        "path": fbx_path,
        "kb": round(os.path.getsize(fbx_path) / 1024.0, 1),
        "reimport_meshes": [o.name for o in meshes],
        "reimport_tris": tris,
        "reimport_dimensions_m": [round(x, 4) for x in (hi - lo)],
        "reimport_armatures": [
            {"name": a.name, "bones": len(a.data.bones), "scale": [round(x, 4) for x in a.scale]}
            for a in arms
        ],
        "reimport_materials": [m.name for m in bpy.data.materials],
        "reimport_actions": fbx_actions,
    }
    return report


# ---------------------------------------------------------------------------
# Stage 2E: Final Cycles Showcase Renders + 4-View Ortho Composite + QA Sheet
# ---------------------------------------------------------------------------
# Clean minimal 5x7 bitmap font for crisp FRONT / SIDE / TOP / BOTTOM labels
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
    """Draw clean crisp uppercase text onto top-down RGB float32 canvas [H, W, 3]."""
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
    """Load PNG via Blender image API as sRGB float32 [H, W, 4] (bottom-up)."""
    im = bpy.data.images.load(path, check_existing=False)
    try:
        im.colorspace_settings.name = "Non-Color"  # read exact encoded PNG sRGB pixel values without double decode
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        return buf.reshape(h, w, 4)
    finally:
        bpy.data.images.remove(im)


def _save_rgb_srgb(arr_bottomup, out_path):
    """Save exact sRGB [0..1] float32 [H, W, 3] bottom-up image as PNG without re-applying gamma."""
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
    """Alpha-composite rendered transparent RGBA (sRGB encoded) over exact #E6EAEF background."""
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
    """Build clean bright cozy studio lighting in a temporary collection."""
    sc = bpy.context.scene
    col = bpy.data.collections.new("__RENDER_STUDIO")
    sc.collection.children.link(col)

    span = max(dims.x, dims.y, dims.z, 0.8)
    cx, cy, cz = center.x, center.y, center.z

    # Soft bright world ambient (keeps recesses soft pastel, never harsh dark gray)
    world = bpy.data.worlds.new("__STUDIO_WORLD")
    sc.world = world
    nt = world.node_tree
    bg = bx.node(nt, "BACKGROUND")
    if bg:
        bg.inputs["Color"].default_value = (0.92, 0.94, 0.97, 1.0)
        bg.inputs["Strength"].default_value = 0.42

    # Key light: upper front-left (creates cute glossy eye catchlight matching reference!)
    _add_area_light(
        col,
        "Studio_Key",
        location=(cx + span * 1.45, cy - span * 1.75, cz + span * 1.85),
        target=(cx, cy, cz),
        energy=135.0 * (span ** 2),
        size=span * 1.6,
        color=(1.0, 0.985, 0.97),
    )
    # Soft front-right fill (keeps shadows rosy & clean, no stray floor shadow)
    fill = _add_area_light(
        col,
        "Studio_Fill",
        location=(cx - span * 1.9, cy - span * 1.35, cz + span * 0.95),
        target=(cx, cy, cz),
        energy=68.0 * (span ** 2),
        size=span * 2.2,
        color=(0.96, 0.98, 1.0),
    )
    fill.data.use_shadow = False
    # Soft overhead + back rim light (gentle peach halo on ears, back & curly tail; no streak on floor)
    rim = _add_area_light(
        col,
        "Studio_Rim",
        location=(cx - span * 0.4, cy + span * 2.0, cz + span * 1.85),
        target=(cx, cy, cz),
        energy=90.0 * (span ** 2),
        size=span * 2.0,
        color=(1.0, 0.97, 0.96),
    )
    rim.data.use_shadow = False
    # Subtle off-axis bounce from below (off for Hero, enabled for Bottom ortho view)
    under = _add_area_light(
        col,
        "Studio_UnderFill",
        location=(cx + span * 0.9, cy - span * 1.1, cz - span * 2.0),
        target=(cx, cy, cz),
        energy=65.0 * (span ** 2),
        size=span * 2.4,
        color=(0.99, 0.98, 1.0),
    )
    under.data.use_shadow = False
    under.hide_render = True

    # Subtle shadow catcher floor at Z = 0 for Hero 3/4 grounding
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

    # Put armature in clean REST pose for beauty & orthographic turnaround sheets
    if arm:
        arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    lo, hi, center = world_bounds(meshes)
    dims = hi - lo

    # Hide everything except pig meshes before creating studio
    for o in bpy.data.objects:
        o.hide_render = o not in meshes

    # 1. QA Contact Sheet first via official blender-asset-qa/scripts/review_shots.py
    qa_sheet_path = os.path.join(RENDERS_DIR, "NormalPig_QA_ContactSheet.png")
    qa_sheet_res = review_shots.run(
        objects=[o.name for o in meshes],
        out=qa_sheet_path,
        views=["front", "right", "back", "left", "top", "three_quarter"],
        mode="solid",
        res=512,
    )
    # Clean up individual temporary review_shots view PNGs so renders/ stays tidy
    for p in qa_sheet_res.get("views", []):
        if os.path.exists(p) and os.path.abspath(p) != os.path.abspath(qa_sheet_path):
            os.remove(p)

    # 2. Setup Cycles GPU studio for Hero 3/4 + 4-View Ortho renders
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

    # Khronos PBR Neutral keeps pastel pink #FFB7C5 faithful to reference!
    try:
        sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.12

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

    tmp_dir = tempfile.mkdtemp(prefix="pig_renders_")
    try:
        # ---- A. Hero 3/4 Beauty Render (1280x1280) ----
        # Camera at (+X, -Y, +Z) puts snout to LEFT and curly tail to RIGHT matching reference 3/4 VIEW!
        cam_data.type = "PERSP"
        cam_data.lens = 58.0
        radius = dims.length * 0.5
        fov = 2.0 * math.atan(cam_data.sensor_width / (2.0 * cam_data.lens))
        dist = (radius / math.sin(fov * 0.5)) * 1.00
        view_dir = Vector((0.80, -0.78, 0.16)).normalized()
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
        hero_path = os.path.join(RENDERS_DIR, "NormalPig_Hero_34.png")
        _save_rgb_srgb(hero_comp, hero_path)

        # ---- B. 4-View Orthographic Render (2x2: FRONT / SIDE / TOP / BOTTOM) ----
        cam_data.type = "ORTHO"
        max_dim = max(dims.x, dims.y, dims.z)
        cam_data.ortho_scale = max_dim * 1.28
        ortho_dist = max_dim * 4.0
        cam_data.clip_start = 0.05
        cam_data.clip_end = ortho_dist * 4.0
        shadow_floor.hide_render = True

        r.resolution_x = ortho_quad_res
        r.resolution_y = ortho_quad_res

        # Exact reference orientations:
        # FRONT : looking from -Y toward +Y (upright)
        # SIDE  : looking from +X toward -X (snout left, tail right)
        # TOP   : looking from +Z toward -Z (tail top, snout bottom)
        # BOTTOM: looking from -Z toward +Z (snout top, tail bottom)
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

        # Tile into 2x2 top-down image, draw subtle crosshair dividers & crisp labels
        q = ortho_quad_res
        sheet_td = np.empty((q * 2, q * 2, 3), dtype=np.float32)
        # Convert each bottom-up quad to top-down for intuitive layout
        sheet_td[0:q, 0:q] = quads["FRONT"][::-1]
        sheet_td[0:q, q:2 * q] = quads["SIDE"][::-1]
        sheet_td[q:2 * q, 0:q] = quads["TOP"][::-1]
        sheet_td[q:2 * q, q:2 * q] = quads["BOTTOM"][::-1]

        # Subtle 3px center divider lines (#C5CCD4)
        div = np.array(DIVIDER_SRGB, dtype=np.float32)
        sheet_td[q - 1:q + 2, :, :] = div
        sheet_td[:, q - 1:q + 2, :] = div

        # Crisp top-left labels in each quadrant
        pad_x, pad_y = 28, 26
        _draw_label(sheet_td, "FRONT", pad_x, pad_y, scale=4)
        _draw_label(sheet_td, "SIDE", q + pad_x, pad_y, scale=4)
        _draw_label(sheet_td, "TOP", pad_x, q + pad_y, scale=4)
        _draw_label(sheet_td, "BOTTOM", q + pad_x, q + pad_y, scale=4)

        ortho_path = os.path.join(RENDERS_DIR, "NormalPig_Ortho_4View_Render.png")
        _save_rgb_srgb(sheet_td[::-1], ortho_path)  # flip back to bottom-up for Blender save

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


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Normal Pig QA, Bake, Export, Verify & Render Pipeline")
    p.add_argument(
        "--stage",
        required=True,
        choices=["qa_mesh", "bake", "qa_final", "export", "verify_export", "render", "all"],
    )
    p.add_argument("--res", type=int, default=2048, help="Bake texture resolution")
    p.add_argument("--samples", type=int, default=128, help="Render Cycles samples")
    p.add_argument("--ao-samples", type=int, default=64, help="AO bake samples")
    args = p.parse_args(argv)

    out = {"stage": args.stage}
    if args.stage == "qa_mesh":
        out["result"] = stage_qa(("game", "roblox"))
    elif args.stage == "bake":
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
        if not out["qa_final"]["qa"]["game"]["pass"]:
            raise RuntimeError(f"Final QA failed: {out['qa_final']['qa']['game']['errors']}")
        out["export"] = stage_export()
        out["render"] = stage_render(samples=args.samples)
        out["ok"] = True

    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main()
