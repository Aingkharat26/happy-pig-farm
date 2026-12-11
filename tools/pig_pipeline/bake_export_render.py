"""Parameterized 2K Cycles OPTIX PBR Bake, QA, Export (.glb/.fbx), Verification & Render Pipeline.

Replaces per-breed copy-pasted 1,100-line `qa_bake_export_render.py` scripts for Happy Pig Farm.

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 -P tools/pig_pipeline/bake_export_render.py -- \\
      --blend assets/pigs/GoldenSunPig/GoldenSunPig.blend --species GoldenSunPig --stage all

Stages:
  bake          : Bake 2K PBR maps (Color, [Metallic], Roughness, Normal, AO) & wire M_<Species>_Baked
  qa_final      : Run qa_check (game & roblox) + rig_check (game, 0 root weights) + loop_check
  export        : Strip color_attributes in-memory (never overwrite .blend) & export .glb / .fbx
  verify_export : Check binary GLB JSON (COLOR_0 ABSENT + ORM) & fresh-scene GLB/FBX re-import
  render        : Render Hero 3/4 (1280x1280), 4-View Ortho Reference (1600x1600), QA Contact Sheet
  all           : Run bake -> qa_final -> render -> reload .blend -> export -> verify_export
"""
import argparse
import json
import math
import os
import shutil
import sys
import tempfile
import time

# Allow direct execution via `blender -b -P tools/pig_pipeline/bake_export_render.py`
_TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

from pig_pipeline import pig_common as pc  # noqa: E402

try:
    import bpy
    import numpy as np
    from mathutils import Vector
except ImportError:
    bpy = None
    np = None
    Vector = None


BG_SRGB = (0xE6 / 255.0, 0xEA / 255.0, 0xEF / 255.0)
DIVIDER_SRGB = (0xC5 / 255.0, 0xCC / 255.0, 0xD4 / 255.0)
LABEL_SRGB = (0x66 / 255.0, 0x6F / 255.0, 0x7A / 255.0)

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


def _import_skill_modules():
    pc.add_blender_skills_to_path()
    import _bpyx as bx
    import export_asset
    import loop_check
    import qa_check
    import review_shots
    import rig_check
    return bx, export_asset, loop_check, qa_check, review_shots, rig_check


def _resolve_dirs(species, out_dir=None):
    base = os.path.abspath(out_dir) if out_dir else os.path.join(pc.REPO_ROOT, "assets", "pigs", species)
    return {
        "root": base,
        "textures": os.path.join(base, "textures"),
        "exports": os.path.join(base, "exports"),
        "renders": os.path.join(base, "renders"),
    }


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
            mats.append({
                "name": m.name,
                "has_principled": "BSDF_PRINCIPLED" in node_types,
                "node_types": sorted(set(node_types)),
                "has_view_or_geom_nodes": any(
                    t in ("LAYER_WEIGHT", "FRESNEL", "CAMERA", "NEW_GEOMETRY") for t in node_types
                ),
            })
        info[o.name] = mats
    return info


# ---------------------------------------------------------------------------
# Stage QA: qa_check (game & roblox) + rig_check + loop_check
# ---------------------------------------------------------------------------
def stage_qa(species, profile_list=("game", "roblox")):
    bx, _export_asset, loop_check, qa_check, _review_shots, rig_check = _import_skill_modules()
    bx.object_mode()
    arm = pc.find_armature(species)
    prev_pose = None
    if arm:
        prev_pose = arm.data.pose_position
        arm.data.pose_position = "REST"
        bpy.context.view_layer.update()

    try:
        meshes = pc.find_pig_meshes(species)
        if not meshes:
            raise RuntimeError(f"No pig mesh objects found for species={species}")
        names = [o.name for o in meshes]
        lo, hi, center = pc.world_bounds(meshes)
        dims = hi - lo

        results = {}
        for prof in profile_list:
            results[prof] = qa_check.run(objects=names, profile=prof)

        rig_res = None
        loop_res = {}
        arm_info = None
        root_weight_errors = []

        if arm:
            rig_res = rig_check.run(armature=arm.name, meshes=names, profile="game")
            for mname, sdata in rig_res.get("skin", {}).items():
                if sdata.get("weights_on_root", 0) > 0:
                    root_weight_errors.append(f"{mname}: {sdata['weights_on_root']} verts weighted to Root")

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

            arm_info = {
                "name": arm.name,
                "bones": len(arm.data.bones),
                "deform_bones": sum(1 for b in arm.data.bones if b.use_deform),
                "scale": [round(x, 4) for x in arm.scale],
                "actions": [
                    {
                        "name": a.name,
                        "frame_range": [round(a.frame_range[0], 2), round(a.frame_range[1], 2)],
                        "slots": [s.name_display for s in a.slots] if hasattr(a, "slots") else [],
                    }
                    for a in bpy.data.actions
                ],
            }

        qa_ok = all(r.get("pass") for r in results.values())
        rig_ok = (rig_res is None or rig_res.get("pass")) and not root_weight_errors
        loop_ok = all(r.get("loops") for r in loop_res.values())

        return {
            "ok": bool(qa_ok and rig_ok and loop_ok),
            "mesh_objects": names,
            "bounds_min": [round(x, 4) for x in lo],
            "bounds_max": [round(x, 4) for x in hi],
            "dimensions_m": [round(x, 4) for x in dims],
            "center_m": [round(x, 4) for x in center],
            "materials": inspect_materials(meshes),
            "armature": arm_info,
            "qa": results,
            "rig_check": rig_res,
            "root_weight_errors": root_weight_errors,
            "loop_check": loop_res,
        }
    finally:
        if arm and prev_pose is not None:
            arm.data.pose_position = prev_pose
            bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Stage Bake: 2K Cycles OPTIX PBR Maps -> M_<Species>_Baked
# ---------------------------------------------------------------------------
def _signal_override_input(mats, input_name):
    """Route `bsdf.inputs[input_name]` into Emission(Strength=1.0) for clean Cycles EMIT bake."""
    undo = []
    for mat in mats:
        nt = mat.node_tree
        if not nt:
            continue
        out = pc.find_node(nt, "OUTPUT_MATERIAL", active_output=True)
        if out is None:
            continue
        prev = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        col = em.inputs["Color"]
        extra_nodes = []
        if bsdf is not None and input_name in bsdf.inputs:
            s = bsdf.inputs[input_name]
            if s.is_linked:
                src_sock = s.links[0].from_socket
                if s.type == "VALUE":
                    comb = nt.nodes.new("ShaderNodeCombineColor")
                    nt.links.new(src_sock, comb.inputs["Red"])
                    nt.links.new(src_sock, comb.inputs["Green"])
                    nt.links.new(src_sock, comb.inputs["Blue"])
                    nt.links.new(comb.outputs["Color"], col)
                    extra_nodes.append(comb)
                else:
                    nt.links.new(src_sock, col)
            else:
                if s.type == "VALUE":
                    v = float(s.default_value)
                    col.default_value = (v, v, v, 1.0)
                else:
                    col.default_value = tuple(s.default_value)
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        undo.append((nt, [em] + extra_nodes, out, prev))
    return undo


def _restore_override(undo):
    for nt, nodes_list, out, prev in reversed(undo):
        for n in nodes_list:
            nt.nodes.remove(n)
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


def _build_baked_material(species, tex_paths, baked_mat_name=None, metallic=True):
    mat_name = baked_mat_name or f"M_{species}_Baked"
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _load_img(path, colorspace, img_name):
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
    tex_col.location = (-360, 420)
    tex_col.label = "Base Color"
    tex_col.image = _load_img(tex_paths["color"], "sRGB", f"T_{species}_Color")
    nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])

    if metallic and "metallic" in tex_paths:
        tex_met = nt.nodes.new("ShaderNodeTexImage")
        tex_met.location = (-360, 140)
        tex_met.label = "Metallic"
        tex_met.image = _load_img(tex_paths["metallic"], "Non-Color", f"T_{species}_Metallic")
        nt.links.new(tex_met.outputs["Color"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = 0.0

    tex_rgh = nt.nodes.new("ShaderNodeTexImage")
    tex_rgh.location = (-360, -140)
    tex_rgh.label = "Roughness"
    tex_rgh.image = _load_img(tex_paths["roughness"], "Non-Color", f"T_{species}_Roughness")
    nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    tex_nrm = nt.nodes.new("ShaderNodeTexImage")
    tex_nrm.location = (-520, -420)
    tex_nrm.label = "Normal"
    tex_nrm.image = _load_img(tex_paths["normal"], "Non-Color", f"T_{species}_Normal")
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.location = (-160, -420)
    nrm_map.space = "TANGENT"
    nrm_map.inputs["Strength"].default_value = 1.0
    nt.links.new(tex_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    tex_ao = nt.nodes.new("ShaderNodeTexImage")
    tex_ao.location = (-360, -700)
    tex_ao.label = "Ambient Occlusion"
    tex_ao.image = _load_img(tex_paths["ao"], "Non-Color", f"T_{species}_AO")
    gltf_out = nt.nodes.new("ShaderNodeGroup")
    gltf_out.node_tree = _ensure_gltf_output_group()
    gltf_out.location = (200, -660)
    gltf_out.label = "glTF Material Output"
    nt.links.new(tex_ao.outputs["Color"], gltf_out.inputs["Occlusion"])

    return mat


def stage_bake(
    species,
    out_dir=None,
    res=2048,
    margin_px=16,
    ao_samples=64,
    metallic=True,
    lookdev_mat_name=None,
    baked_mat_name=None,
    save_blend=True,
):
    bx, *_ = _import_skill_modules()
    bx.object_mode()
    dirs = _resolve_dirs(species, out_dir)
    os.makedirs(dirs["textures"], exist_ok=True)

    meshes = pc.find_pig_meshes(species)
    if not meshes:
        raise RuntimeError(f"No pig mesh objects found for baking (species={species})")
    arm = pc.find_armature(species)
    sc = bpy.context.scene

    lk_name = lookdev_mat_name or f"M_{species}_Lookdev"
    bk_name = baked_mat_name or f"M_{species}_Baked"

    lookdev_mat = bpy.data.materials.get(lk_name)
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

    backend = pc.setup_cycles_gpu(sc, prefer_gpu=True)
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
            raise RuntimeError(f"{o.name} has no UV map")

    src_mats = {s.material for o in meshes for s in o.material_slots if s.material}
    bx.select_only(meshes, active=meshes[0])

    tex_specs = [
        ("color", f"T_{species}_Color", "sRGB", False, "EMIT", 16, "Base Color"),
    ]
    if metallic:
        tex_specs.append(("metallic", f"T_{species}_Metallic", "Non-Color", True, "EMIT", 16, "Metallic"))
    tex_specs.extend([
        ("roughness", f"T_{species}_Roughness", "Non-Color", True, "ROUGHNESS", 16, None),
        ("normal", f"T_{species}_Normal", "Non-Color", True, "NORMAL", 16, None),
        ("ao", f"T_{species}_AO", "Non-Color", True, "AO", ao_samples, None),
    ])

    tex_paths = {}
    tex_stats = {}

    try:
        for key, img_name, cspace, is_data, btype, samples, override_sock in tex_specs:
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
            elif key == "metallic":
                img.generated_color = (0.0, 0.0, 0.0, 1.0)

            targets = _attach_bake_targets(meshes, img)
            undo = []
            try:
                if override_sock is not None:
                    undo = _signal_override_input(src_mats, override_sock)
                r = bpy.ops.object.bake(type=btype)
                if r != {"FINISHED"}:
                    raise RuntimeError(f"Cycles bake failed for {key}: {r}")
            finally:
                _restore_override(undo)
                for nt, n in targets:
                    nt.nodes.remove(n)

            out_path = os.path.join(dirs["textures"], f"{img_name}.png")
            img.filepath_raw = out_path
            img.file_format = "PNG"
            img.save()

            px = np.empty(res * res * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            rgb = px.reshape(-1, 4)[:, :3]
            tex_paths[key] = out_path
            stat = {
                "path": out_path,
                "res": [res, res],
                "colorspace": cspace,
                "kb": round(os.path.getsize(out_path) / 1024.0, 1),
                "min_rgb": [round(float(x), 3) for x in rgb.min(axis=0)],
                "max_rgb": [round(float(x), 3) for x in rgb.max(axis=0)],
                "mean_rgb": [round(float(x), 3) for x in rgb.mean(axis=0)],
                "sec": round(time.time() - t0, 2),
            }
            if key == "metallic":
                r_ch = rgb[:, 0]
                stat["pct_metallic_gt_0_5"] = round(float((r_ch > 0.5).mean() * 100.0), 2)
                stat["pct_metallic_gt_0_85"] = round(float((r_ch > 0.85).mean() * 100.0), 2)
            tex_stats[key] = stat
            bpy.data.images.remove(img)

        for sm in src_mats:
            if sm and sm.name != bk_name:
                sm.use_fake_user = True

        baked_mat = _build_baked_material(species, tex_paths, baked_mat_name=bk_name, metallic=metallic)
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
        "material": bk_name,
        "metallic_baked": metallic,
        "meshes_updated": [o.name for o in meshes],
        "textures": tex_stats,
        "saved": bpy.data.filepath if save_blend else None,
    }


# ---------------------------------------------------------------------------
# Stage Export (.glb & .fbx) — In-Memory color_attributes Strip!
# ---------------------------------------------------------------------------
def stage_export(species, out_dir=None):
    bx, export_asset, *_ = _import_skill_modules()
    bx.object_mode()
    dirs = _resolve_dirs(species, out_dir)
    os.makedirs(dirs["exports"], exist_ok=True)

    meshes = pc.find_pig_meshes(species)
    arm = pc.find_armature(species)
    if not meshes:
        raise RuntimeError(f"No pig meshes found to export (species={species})")

    # CRITICAL: Strip ALL color_attributes in-memory right before export (never overwrite .blend)
    stripped = pc.strip_color_attributes_in_memory(meshes)

    targets = [arm.name] + [o.name for o in meshes] if arm else [o.name for o in meshes]
    has_nla = bool(arm and arm.animation_data and any(len(tr.strips) > 0 for tr in arm.animation_data.nla_tracks))
    gltf_anim_mode = "NLA_TRACKS" if has_nla else "ACTIONS"

    glb_path = os.path.join(dirs["exports"], f"{species}.glb")
    fbx_path = os.path.join(dirs["exports"], f"{species}.fbx")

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
# Stage Verify Export (Binary GLB JSON COLOR_0 + ORM + Fresh Re-Import)
# ---------------------------------------------------------------------------
def stage_verify_export(species, out_dir=None, require_orm=True):
    _bx, export_asset, *_ = _import_skill_modules()
    dirs = _resolve_dirs(species, out_dir)
    glb_path = os.path.join(dirs["exports"], f"{species}.glb")
    fbx_path = os.path.join(dirs["exports"], f"{species}.fbx")
    report = {"ok": True, "glb": None, "fbx": None}

    # 1. Verify GLB JSON + fresh scene re-import
    bpy.ops.wm.read_factory_settings(use_empty=True)
    glb_check = pc.inspect_glb_json(glb_path, require_metallic_roughness=require_orm)
    if glb_check["color_0_present"]:
        raise RuntimeError(f"GLB contains COLOR_0 attribute! attrs={glb_check['primitive_attributes']}")
    if require_orm and not glb_check["has_metallic_roughness_texture"]:
        raise RuntimeError(f"GLB missing metallicRoughnessTexture! pbr={glb_check['materials_pbr']}")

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
                f"Re-imported GLB mesh {o.name} has color_attributes: {[a.name for a in o.data.color_attributes]}"
            )

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo, hi, _ = pc.world_bounds(meshes)
    report["glb"] = {
        "path": glb_path,
        "kb": round(os.path.getsize(glb_path) / 1024.0, 1),
        "color_0_present": glb_check["color_0_present"],
        "glb_primitive_attributes": glb_check["primitive_attributes"],
        "glb_materials_pbr": glb_check["materials_pbr"],
        "reimport_color_attributes_count": 0,
        "glb_summary": glb_meta,
        "reimport_meshes": [o.name for o in meshes],
        "reimport_tris": tris,
        "reimport_dimensions_m": [round(x, 4) for x in (hi - lo)],
        "reimport_min_z": round(lo.z, 4),
        "reimport_armatures": [
            {"name": a.name, "bones": len(a.data.bones), "scale": [round(x, 4) for x in a.scale]}
            for a in arms
        ],
        "reimport_materials": [m.name for m in bpy.data.materials],
        "reimport_images": [
            {"name": im.name, "size": list(im.size), "colorspace": im.colorspace_settings.name}
            for im in bpy.data.images
        ],
        "reimport_actions": [
            {"name": a.name, "frames": [round(a.frame_range[0], 1), round(a.frame_range[1], 1)]}
            for a in bpy.data.actions
        ],
    }

    # 2. Verify FBX fresh scene re-import
    bpy.ops.wm.read_factory_settings(use_empty=True)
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
                f"Re-imported FBX mesh {o.name} has color_attributes: {[a.name for a in o.data.color_attributes]}"
            )
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo, hi, _ = pc.world_bounds(meshes)
    report["fbx"] = {
        "path": fbx_path,
        "kb": round(os.path.getsize(fbx_path) / 1024.0, 1),
        "reimport_color_attributes_count": 0,
        "reimport_meshes": [o.name for o in meshes],
        "reimport_tris": tris,
        "reimport_dimensions_m": [round(x, 4) for x in (hi - lo)],
        "reimport_min_z": round(lo.z, 4),
        "reimport_armatures": [
            {"name": a.name, "bones": len(a.data.bones), "scale": [round(x, 4) for x in a.scale]}
            for a in arms
        ],
        "reimport_materials": [m.name for m in bpy.data.materials],
        "reimport_actions": [
            {"name": a.name, "frames": [round(a.frame_range[0], 1), round(a.frame_range[1], 1)]}
            for a in bpy.data.actions
        ],
    }
    return report


# ---------------------------------------------------------------------------
# Stage Render: Hero 3/4, 4-View Ortho Reference, QA Contact Sheet
# ---------------------------------------------------------------------------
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
    bg = pc.find_node(nt, "BACKGROUND")
    if bg:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.35, 0.34, 0.38, 1.0)
        e_mid = ramp.color_ramp.elements.new(0.45)
        e_mid.color = (0.85, 0.87, 0.92, 1.0)
        ramp.color_ramp.elements[-1].position = 0.85
        ramp.color_ramp.elements[-1].color = (1.0, 0.99, 0.97, 1.0)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = -0.35
        mr.inputs["From Max"].default_value = 0.65
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.52

    _add_area_light(
        col, "Studio_Key",
        location=(cx + span * 1.45, cy - span * 1.75, cz + span * 1.85),
        target=(cx, cy, cz),
        energy=165.0 * (span ** 2),
        size=span * 1.5,
        color=(1.0, 0.985, 0.965),
    )
    fill = _add_area_light(
        col, "Studio_Fill",
        location=(cx - span * 1.9, cy - span * 1.35, cz + span * 0.95),
        target=(cx, cy, cz),
        energy=82.0 * (span ** 2),
        size=span * 2.2,
        color=(0.96, 0.98, 1.0),
    )
    fill.data.use_shadow = False
    rim = _add_area_light(
        col, "Studio_Rim",
        location=(cx - span * 0.4, cy + span * 2.0, cz + span * 1.85),
        target=(cx, cy, cz),
        energy=115.0 * (span ** 2),
        size=span * 1.9,
        color=(1.0, 0.975, 0.95),
    )
    rim.data.use_shadow = False
    under = _add_area_light(
        col, "Studio_UnderFill",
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


def stage_render(species, out_dir=None, hero_res=1280, ortho_quad_res=800, samples=128):
    bx, _export_asset, _loop_check, _qa_check, review_shots, _rig_check = _import_skill_modules()
    bx.object_mode()
    dirs = _resolve_dirs(species, out_dir)
    os.makedirs(dirs["renders"], exist_ok=True)

    meshes = pc.find_pig_meshes(species)
    if not meshes:
        raise RuntimeError(f"No pig mesh objects found for rendering (species={species})")
    arm = pc.find_armature(species)
    sc = bpy.context.scene

    if arm:
        arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    lo, hi, center = pc.world_bounds(meshes)
    dims = hi - lo

    for o in bpy.data.objects:
        o.hide_render = o not in meshes

    # 1. QA Contact Sheet
    qa_sheet_path = os.path.join(dirs["renders"], f"{species}_QA_ContactSheet.png")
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

    # 2. Cycles GPU Studio for Hero 3/4 + 4-View Ortho Reference
    backend = pc.setup_cycles_gpu(sc, prefer_gpu=True)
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
    sc.view_settings.exposure = 0.16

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

    tmp_dir = tempfile.mkdtemp(prefix=f"{species.lower()}_renders_")
    try:
        # A. Hero 3/4 Beauty Render
        cam_data.type = "PERSP"
        cam_data.lens = 58.0
        radius = dims.length * 0.5
        fov = 2.0 * math.atan(cam_data.sensor_width / (2.0 * cam_data.lens))
        dist = (radius / math.sin(fov * 0.5)) * 1.02
        view_dir = Vector((0.80, -0.78, 0.20)).normalized()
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

        hero_path = os.path.join(dirs["renders"], f"{species}_Hero_34.png")
        _save_rgb_srgb(_composite_over_bg(_load_rgba_srgb(hero_tmp), BG_SRGB), hero_path)

        # B. 4-View Orthographic Reference Render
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

        ortho_path = os.path.join(dirs["renders"], f"{species}_Ortho_4View_Reference.png")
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


def run_pipeline(
    species,
    blend=None,
    out_dir=None,
    stage="all",
    res=2048,
    margin_px=16,
    ao_samples=64,
    samples=128,
    hero_res=1280,
    ortho_quad_res=800,
    metallic=True,
    lookdev_mat_name=None,
    baked_mat_name=None,
    save_blend=True,
):
    """Programmatic entry point for running any stage or full `all` pipeline."""
    if blend and stage != "verify_export":
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))

    out = {"species": species, "stage": stage}
    if stage == "bake":
        out["result"] = stage_bake(
            species, out_dir=out_dir, res=res, margin_px=margin_px,
            ao_samples=ao_samples, metallic=metallic,
            lookdev_mat_name=lookdev_mat_name, baked_mat_name=baked_mat_name,
            save_blend=save_blend,
        )
    elif stage == "qa_final":
        out["result"] = stage_qa(species, ("game", "roblox"))
    elif stage == "export":
        out["result"] = stage_export(species, out_dir=out_dir)
    elif stage == "verify_export":
        out["result"] = stage_verify_export(species, out_dir=out_dir, require_orm=True)
    elif stage == "render":
        out["result"] = stage_render(
            species, out_dir=out_dir, hero_res=hero_res,
            ortho_quad_res=ortho_quad_res, samples=samples,
        )
    elif stage == "all":
        blend_path = bpy.data.filepath or (os.path.abspath(blend) if blend else "")
        out["bake"] = stage_bake(
            species, out_dir=out_dir, res=res, margin_px=margin_px,
            ao_samples=ao_samples, metallic=metallic,
            lookdev_mat_name=lookdev_mat_name, baked_mat_name=baked_mat_name,
            save_blend=save_blend,
        )
        out["qa_final"] = stage_qa(species, ("game", "roblox"))
        for prof in ("game", "roblox"):
            if not out["qa_final"]["qa"][prof]["pass"]:
                raise RuntimeError(f"Final QA ({prof}) failed: {out['qa_final']['qa'][prof]['errors']}")
        if out["qa_final"]["rig_check"] and not out["qa_final"]["rig_check"]["pass"]:
            raise RuntimeError(f"Rig QA failed: {out['qa_final']['rig_check']['errors']}")
        if out["qa_final"]["root_weight_errors"]:
            raise RuntimeError(f"Root bone weight errors: {out['qa_final']['root_weight_errors']}")
        bad_loops = [k for k, v in out["qa_final"]["loop_check"].items() if not v.get("loops")]
        if bad_loops:
            raise RuntimeError(f"Loop QA failed on actions: {bad_loops}")

        out["render"] = stage_render(
            species, out_dir=out_dir, hero_res=hero_res,
            ortho_quad_res=ortho_quad_res, samples=samples,
        )
        if blend_path:
            bpy.ops.wm.open_mainfile(filepath=blend_path)
        out["export"] = stage_export(species, out_dir=out_dir)
        out["verify_export"] = stage_verify_export(species, out_dir=out_dir, require_orm=True)
        out["ok"] = True
    return out


def build_parser():
    p = argparse.ArgumentParser(
        description="Happy Pig Farm parameterized 2K PBR Bake, QA, Export, Verify & Render Pipeline"
    )
    p.add_argument("--blend", default=None, help="Path to <Species>.blend (optional if opened via blender -b <file>)")
    p.add_argument("--species", required=True, help="Pig species name, e.g. GoldenSunPig")
    p.add_argument("--out-dir", default=None, help="Output pig directory (default: assets/pigs/<species>)")
    p.add_argument(
        "--stage",
        default="all",
        choices=["bake", "qa_final", "export", "verify_export", "render", "all"],
        help="Pipeline stage to execute (default: all)",
    )
    p.add_argument("--res", type=int, default=2048, help="Bake texture resolution (default: 2048)")
    p.add_argument("--margin", type=int, default=16, help="Bake UV bleed margin in px (default: 16)")
    p.add_argument("--ao-samples", type=int, default=64, help="Cycles AO bake samples (default: 64)")
    p.add_argument("--samples", type=int, default=128, help="Cycles render samples (default: 128)")
    p.add_argument("--hero-res", type=int, default=1280, help="Hero 3/4 square render resolution (default: 1280)")
    p.add_argument("--ortho-quad-res", type=int, default=800, help="Per-quadrant ortho resolution (default: 800)")
    p.add_argument("--metallic", dest="metallic", action="store_true", default=True, help="Bake 2K Metallic map (default)")
    p.add_argument("--no-metallic", dest="metallic", action="store_false", help="Skip Metallic bake (purely dielectric pig)")
    p.add_argument("--lookdev-mat", default=None, help="Lookdev material name (default: M_<species>_Lookdev)")
    p.add_argument("--baked-mat", default=None, help="Baked material name (default: M_<species>_Baked)")
    p.add_argument("--no-save-blend", dest="save_blend", action="store_false", default=True, help="Do not save .blend after bake")
    return p


def main(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = build_parser().parse_args(argv)
    if bpy is None:
        raise RuntimeError("This script must be run inside headless Blender (bpy not available).")
    out = run_pipeline(
        species=args.species,
        blend=args.blend,
        out_dir=args.out_dir,
        stage=args.stage,
        res=args.res,
        margin_px=args.margin,
        ao_samples=args.ao_samples,
        samples=args.samples,
        hero_res=args.hero_res,
        ortho_quad_res=args.ortho_quad_res,
        metallic=args.metallic,
        lookdev_mat_name=args.lookdev_mat,
        baked_mat_name=args.baked_mat,
        save_blend=args.save_blend,
    )
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main()
