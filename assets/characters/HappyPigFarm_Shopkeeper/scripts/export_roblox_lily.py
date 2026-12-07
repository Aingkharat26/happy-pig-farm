"""
Build game-optimized Roblox Studio export for Happy Pig Farm Shopkeeper (NPC Lily)
from Master v2 HappyPigFarm_Shopkeeper.blend WITHOUT modifying the master .blend file.

Outputs in D:/ModelPigHappyPigFarm/HappyPigFarm_Shopkeeper/roblox_export/:
  - Lily_Shopkeeper_Roblox.glb (5 skinned MeshParts, <= 19,500 tris each, 42 bones, 4.42x stud scale, -Z forward)
  - T_Lily_<Part>_Color.png, T_Lily_<Part>_Roughness.png, T_Lily_<Part>_Metallic.png (1024x1024 baked PBR maps)
  - lily_sampled_poses.json (rest & posed bone transforms in Roblox character space for Idle, Greeting, Wave, Talking, PresentProducts, LookAround)
  - export_manifest.json (triangle counts, bounds, bone list, texture paths)
"""

import json
import math
import os
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

EXPORT_DIR = r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\roblox_export"
os.makedirs(EXPORT_DIR, exist_ok=True)

ROBLOX_SCALE = 4.42  # 1.1781 m * 4.42 = 5.207 studs (matches VillageNPCs scale)
BAKE_RES = 1024

# Mapping from original 1.0-scale Blender (X right-left, -Y forward, +Z up)
# AFTER R_z(180 deg) + glTF Y-up:
#   x_r = -x_b,  y_r = +z_b,  z_r = +y_b   (det = +1 proper orthogonal rotation!)
A_B2R = Matrix((
    (-1.0, 0.0, 0.0),
    ( 0.0, 0.0, 1.0),
    ( 0.0, 1.0, 0.0),
))


def mat_blender_to_roblox_cframe_components(m4: Matrix, scale: float = ROBLOX_SCALE):
    """Convert 4x4 Blender world matrix to Roblox CFrame 12 components [x,y,z, R00..R22]."""
    r3 = A_B2R @ m4.to_3x3() @ A_B2R.transposed()
    # Orthonormalize to eliminate any 1e-7 float drift
    r3.normalize()
    t = (A_B2R @ m4.translation) * scale
    return [
        round(t.x, 6), round(t.y, 6), round(t.z, 6),
        round(r3[0][0], 6), round(r3[0][1], 6), round(r3[0][2], 6),
        round(r3[1][0], 6), round(r3[1][1], 6), round(r3[1][2], 6),
        round(r3[2][0], 6), round(r3[2][1], 6), round(r3[2][2], 6),
    ]


def disable_nla_and_reset_pose(rig):
    if rig.animation_data:
        rig.animation_data.use_nla = False
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def set_action_clean(rig, action):
    if not rig.animation_data:
        rig.animation_data_create()
    rig.animation_data.use_nla = False
    rig.animation_data.action = action
    if hasattr(rig.animation_data, "action_slot") and action and len(action.slots) > 0:
        for s in action.slots:
            if getattr(s, "target_id_type", "OBJECT") == "OBJECT":
                rig.animation_data.action_slot = s
                break


def sample_existing_action(rig, deform_names, action_name, f_start, f_end, step=2, extra_frames=()):
    act = bpy.data.actions[action_name]
    disable_nla_and_reset_pose(rig)
    set_action_clean(rig, act)
    frames = sorted(set(list(range(f_start, f_end + 1, step)) + [f_end] + list(extra_frames)))
    rows = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        t_sec = round((f - f_start) / 30.0, 4)
        pose_map = {}
        for bname in deform_names:
            pb = rig.pose.bones[bname]
            mw = rig.matrix_world @ pb.matrix
            pose_map[bname] = mat_blender_to_roblox_cframe_components(mw)
        rows.append([t_sec, pose_map])
    return rows


def build_procedural_clip(rig, deform_names, duration_sec, fps_sample, pose_fn):
    """Evaluate procedural merchant clips through the full IK + constraint rig."""
    disable_nla_and_reset_pose(rig)
    n_steps = int(round(duration_sec * fps_sample))
    rows = []
    for i in range(n_steps + 1):
        t = i / fps_sample
        u = t / duration_sec  # 0..1 seamless cycle
        disable_nla_and_reset_pose(rig)
        pose_fn(rig, u, t)
        bpy.context.view_layer.update()
        pose_map = {}
        for bname in deform_names:
            pb = rig.pose.bones[bname]
            mw = rig.matrix_world @ pb.matrix
            pose_map[bname] = mat_blender_to_roblox_cframe_components(mw)
        rows.append([round(t, 4), pose_map])
    return rows


def pose_rot(pb, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ')


def talking_pose_fn(rig, u, t):
    tau = 2.0 * math.pi * u
    s1 = math.sin(tau)
    s2 = math.sin(2.0 * tau)
    c1 = math.cos(tau)
    # Warm merchant conversation: gentle rhythmic nod, friendly open hands, soft braid lag
    rig.pose.bones["Hips"].location = (0.004 * s1, 0.0, 0.003 * (1.0 - c1))
    pose_rot(rig.pose.bones["Spine"], rx_deg=2.2 * s1, rz_deg=-1.8 * s1)
    pose_rot(rig.pose.bones["Chest"], rx_deg=2.5 * s2, rz_deg=1.5 * s1)
    pose_rot(rig.pose.bones["Neck"], rx_deg=3.0 * s2, ry_deg=2.5 * s1, rz_deg=3.5 * s1)
    pose_rot(rig.pose.bones["Head"], rx_deg=4.8 * s2, ry_deg=3.0 * s1, rz_deg=5.0 * s1)
    # Expressive speaking hands in front of apron
    env = 0.5 - 0.5 * math.cos(tau)  # 0 at u=0 and u=1 for seamless loop, 1 in middle!
    pose_rot(rig.pose.bones["UpperArm.R"], rx_deg=26.0 * env + 4.0 * s2, ry_deg=-10.0 * env, rz_deg=-14.0 * env)
    pose_rot(rig.pose.bones["Forearm.R"], rx_deg=42.0 * env + 8.0 * s2, ry_deg=-22.0 * env, rz_deg=-8.0 * env)
    pose_rot(rig.pose.bones["Hand.R"], rx_deg=10.0 * s2, ry_deg=-18.0 * env, rz_deg=8.0 * s1)
    pose_rot(rig.pose.bones["UpperArm.L"], rx_deg=22.0 * env - 4.0 * s2, ry_deg=10.0 * env, rz_deg=12.0 * env)
    pose_rot(rig.pose.bones["Forearm.L"], rx_deg=36.0 * env - 7.0 * s2, ry_deg=20.0 * env, rz_deg=8.0 * env)
    pose_rot(rig.pose.bones["Hand.L"], rx_deg=-8.0 * s2, ry_deg=16.0 * env, rz_deg=-6.0 * s1)
    pose_rot(rig.pose.bones["Fingers.R"], rx_deg=10.0 + 6.0 * s2)
    pose_rot(rig.pose.bones["Fingers.L"], rx_deg=10.0 - 6.0 * s2)
    for side_sgn, sfx in ((-1.0, "L"), (1.0, "R")):
        lag = math.sin(tau - 0.55)
        pose_rot(rig.pose.bones[f"Braid_01.{sfx}"], rx_deg=3.0 * s2, rz_deg=3.5 * lag)
        pose_rot(rig.pose.bones[f"Braid_02.{sfx}"], rx_deg=4.0 * s2, rz_deg=5.0 * lag)
        pose_rot(rig.pose.bones[f"Braid_03.{sfx}"], rx_deg=4.5 * s2, rz_deg=6.0 * lag)


def present_products_pose_fn(rig, u, t):
    tau = 2.0 * math.pi * u
    env = math.sin(math.pi * u) ** 2  # Smooth 0 -> 1 -> 0 showcase gesture
    wob = math.sin(2.0 * tau) * env
    rig.pose.bones["Hips"].location = (-0.008 * env, 0.0, 0.004 * env)
    pose_rot(rig.pose.bones["Spine"], rx_deg=2.0 * env, rz_deg=4.5 * env)
    pose_rot(rig.pose.bones["Chest"], rx_deg=-2.5 * env, rz_deg=7.5 * env)
    pose_rot(rig.pose.bones["Head"], rx_deg=4.0 * env + 2.5 * wob, ry_deg=-6.0 * env, rz_deg=8.0 * env)
    # Left arm presents toward the market stall goods, right hand rests warmly near apron
    pose_rot(rig.pose.bones["UpperArm.L"], rx_deg=38.0 * env, ry_deg=18.0 * env, rz_deg=26.0 * env)
    pose_rot(rig.pose.bones["Forearm.L"], rx_deg=44.0 * env + 6.0 * wob, ry_deg=34.0 * env, rz_deg=10.0 * env)
    pose_rot(rig.pose.bones["Hand.L"], rx_deg=-12.0 * env + 8.0 * wob, ry_deg=24.0 * env, rz_deg=-10.0 * env)
    pose_rot(rig.pose.bones["Fingers.L"], rx_deg=6.0 * env)
    pose_rot(rig.pose.bones["UpperArm.R"], rx_deg=14.0 * env, ry_deg=-8.0 * env, rz_deg=-8.0 * env)
    pose_rot(rig.pose.bones["Forearm.R"], rx_deg=26.0 * env, ry_deg=-14.0 * env, rz_deg=-6.0 * env)
    for sfx in ("L", "R"):
        lag = math.sin(math.pi * max(0.0, min(1.0, u - 0.06))) ** 2
        pose_rot(rig.pose.bones[f"Braid_01.{sfx}"], rx_deg=3.0 * lag, rz_deg=5.0 * lag)
        pose_rot(rig.pose.bones[f"Braid_02.{sfx}"], rx_deg=4.0 * lag, rz_deg=7.0 * lag)
        pose_rot(rig.pose.bones[f"Braid_03.{sfx}"], rx_deg=4.0 * lag, rz_deg=8.0 * lag)


def look_around_pose_fn(rig, u, t):
    tau = 2.0 * math.pi * u
    env = math.sin(math.pi * u)  # Smooth 0 at ends
    yaw = math.sin(tau) * env
    rig.pose.bones["Hips"].location = (0.006 * yaw, 0.0, 0.002 * env)
    pose_rot(rig.pose.bones["Chest"], rz_deg=4.0 * yaw)
    pose_rot(rig.pose.bones["Neck"], rx_deg=2.0 * env, ry_deg=3.0 * yaw, rz_deg=6.0 * yaw)
    pose_rot(rig.pose.bones["Head"], rx_deg=3.0 * env, ry_deg=5.0 * yaw, rz_deg=14.0 * yaw)
    pose_rot(rig.pose.bones["Eye.L"], rz_deg=7.0 * yaw)
    pose_rot(rig.pose.bones["Eye.R"], rz_deg=7.0 * yaw)
    lag = math.sin(tau - 0.45) * env
    for sfx in ("L", "R"):
        pose_rot(rig.pose.bones[f"Braid_01.{sfx}"], rz_deg=4.5 * lag)
        pose_rot(rig.pose.bones[f"Braid_02.{sfx}"], rz_deg=6.5 * lag)
        pose_rot(rig.pose.bones[f"Braid_03.{sfx}"], rz_deg=8.0 * lag)


def ensure_source_uv_on_all_meshes_and_materials(meshes):
    """Rename every mesh's existing UV map to UVSource and wire explicit UVMap('UVSource') nodes."""
    for m in meshes:
        if len(m.data.uv_layers) == 0:
            m.data.uv_layers.new(name="UVSource")
        else:
            m.data.uv_layers[0].name = "UVSource"
            while len(m.data.uv_layers) > 1:
                m.data.uv_layers.remove(m.data.uv_layers[-1])

    visited_mats = set()
    for m in meshes:
        for slot in m.material_slots:
            mat = slot.material
            if not mat or not mat.node_tree or mat.name in visited_mats:
                continue
            visited_mats.add(mat.name)
            nt = mat.node_tree
            uv_node = nt.nodes.new("ShaderNodeUVMap")
            uv_node.uv_map = "UVSource"
            for node in list(nt.nodes):
                if node.type == "TEX_IMAGE" and not node.inputs["Vector"].is_linked:
                    nt.links.new(uv_node.outputs["UV"], node.inputs["Vector"])


def clear_shape_keys_keep_basis(obj):
    """Remove shape keys leaving pure Basis (open cheerful smile)."""
    if not obj.data.shape_keys:
        return
    if obj.data.shape_keys.animation_data:
        obj.data.shape_keys.animation_data_clear()
    for kb in obj.data.shape_keys.key_blocks:
        kb.value = 0.0
    bpy.context.view_layer.objects.active = obj
    for kb in reversed(list(obj.data.shape_keys.key_blocks)):
        obj.active_shape_key_index = obj.data.shape_keys.key_blocks.find(kb.name)
        bpy.ops.object.shape_key_remove(all=False)


def decimate_object(obj, ratio, vg_name=None):
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name="RobloxDecimate", type='DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    if vg_name:
        mod.vertex_group = vg_name
    bpy.ops.object.modifier_apply(modifier=mod.name)


def triangulate_object(obj):
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name="RobloxTri", type='TRIANGULATE')
    mod.quad_method = 'BEAUTY'
    mod.ngon_method = 'BEAUTY'
    bpy.ops.object.modifier_apply(modifier=mod.name)


def prepare_head_for_roblox():
    """Decimate ONLY the sculpted skin surface (slot 0 = M_Skin_Face) so lashes/brows/mouth/teeth stay razor-sharp!"""
    head = bpy.data.objects["Mesh_Head_Face"]
    clear_shape_keys_keep_basis(head)
    # Create temporary vertex group containing ONLY vertices exclusively on slot 0 (M_Skin_Face)
    non_skin_verts = set()
    for poly in head.data.polygons:
        if poly.material_index != 0:
            for vi in poly.vertices:
                non_skin_verts.add(vi)
    # Also protect vertices adjacent to mouth/lash boundary by 1 ring
    skin_vg = head.vertex_groups.new(name="_DecimateSkinOnly")
    skin_indices = [v.index for v in head.data.vertices if v.index not in non_skin_verts]
    skin_vg.add(skin_indices, 1.0, 'REPLACE')
    decimate_object(head, ratio=0.058, vg_name="_DecimateSkinOnly")
    if "_DecimateSkinOnly" in head.vertex_groups:
        head.vertex_groups.remove(head.vertex_groups["_DecimateSkinOnly"])


def join_group(group_name, member_names, rig):
    bpy.ops.object.select_all(action='DESELECT')
    objs = [bpy.data.objects[n] for n in member_names]
    for o in objs:
        clear_shape_keys_keep_basis(o)
        # Temporarily remove Armature modifier before joining so we add a single clean one
        for mod in list(o.modifiers):
            if mod.type == 'ARMATURE':
                o.modifiers.remove(mod)
            else:
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = group_name
    joined.data.name = group_name + "_Mesh"
    triangulate_object(joined)

    # Re-add clean Armature modifier
    arm_mod = joined.modifiers.new(name="Armature", type='ARMATURE')
    arm_mod.object = rig
    arm_mod.use_vertex_groups = True
    return joined


def clean_skin_weights(obj, deform_bone_set, fallback_bone):
    """Strip non-deform vertex groups, ensure every vertex has >0 weight, limit <=4 influences, normalize."""
    for vg in list(obj.vertex_groups):
        if vg.name not in deform_bone_set:
            obj.vertex_groups.remove(vg)

    if fallback_bone not in obj.vertex_groups:
        obj.vertex_groups.new(name=fallback_bone)
    fb_idx = obj.vertex_groups[fallback_bone].index

    valid_indices = {vg.index for vg in obj.vertex_groups}
    unweighted = []
    for v in obj.data.vertices:
        total = sum(g.weight for g in v.groups if g.group in valid_indices)
        if total < 1e-4:
            unweighted.append(v.index)
    if unweighted:
        obj.vertex_groups[fallback_bone].add(unweighted, 1.0, 'REPLACE')

    # Strictly clamp <= 4 bone weights per vertex and normalize in pure Python (reliable in headless mode)
    for v in obj.data.vertices:
        pairs = [(g.group, g.weight) for g in v.groups if g.group in valid_indices and g.weight > 1e-5]
        if not pairs:
            obj.vertex_groups[fallback_bone].add([v.index], 1.0, 'REPLACE')
            continue
        pairs.sort(key=lambda x: x[1], reverse=True)
        keep = pairs[:4]
        s = sum(w for _, w in keep)
        # Remove dropped groups
        keep_ids = {gid for gid, _ in keep}
        for g in list(v.groups):
            if g.group not in keep_ids:
                obj.vertex_groups[g.group].remove([v.index])
        for gid, w in keep:
            obj.vertex_groups[gid].add([v.index], w / s, 'REPLACE')


def create_bake_uv_with_hero_boost(obj, hero_mat_names):
    """Create UVBake layer via Smart UV Project, boosting hero emblem/eye/face UVs for crisp 1024x1024 detail."""
    uv_bake = obj.data.uv_layers.new(name="UVBake")
    obj.data.uv_layers.active = uv_bake
    obj.data.uv_layers["UVSource"].active_render = True

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.005, scale_to_bounds=True)

    # Boost hero material faces (eyes, piggy emblems, front face) in UV space before re-packing!
    bm = bmesh.from_edit_mesh(obj.data)
    uv_layer = bm.loops.layers.uv["UVBake"]
    hero_indices = {
        i for i, sl in enumerate(obj.material_slots)
        if sl.material and sl.material.name in hero_mat_names
    }
    if hero_indices:
        # Scale each hero face UV around UV center? Wait: scaling disconnected faces individually breaks island seams!
        # Instead, find connected UV islands whose faces belong to hero_indices and scale each island around its UV centroid!
        hero_faces = [f for f in bm.faces if f.material_index in hero_indices]
        if hero_faces:
            # Compute centroid per material_index if hero_mat is separate piece (like Mesh_Eyes, M_Beret_Front, M_Apron_Piggy)
            # Better: connected components in mesh topology among hero_faces!
            unvisited = set(hero_faces)
            while unvisited:
                seed = unvisited.pop()
                comp = [seed]
                queue = [seed]
                while queue:
                    cur = queue.pop()
                    for e in cur.edges:
                        for nf in e.link_faces:
                            if nf in unvisited:
                                unvisited.remove(nf)
                                comp.append(nf)
                                queue.append(nf)
                # Check that NO edge of comp borders a non-hero face with shared UVs before scaling
                borders_non_hero = any(
                    nf.material_index not in hero_indices
                    for f in comp for e in f.edges for nf in e.link_faces
                )
                if not borders_non_hero:
                    pts = [l[uv_layer].uv for f in comp for l in f.loops]
                    cx = sum(p.x for p in pts) / len(pts)
                    cy = sum(p.y for p in pts) / len(pts)
                    center = Vector((cx, cy))
                    for f in comp:
                        for l in f.loops:
                            l[uv_layer].uv = center + (l[uv_layer].uv - center) * 2.35
            bmesh.update_edit_mesh(obj.data)
            bpy.ops.uv.select_all(action='SELECT')
            bpy.ops.uv.pack_islands(rotate=False, scale=True, margin=0.006)

    bpy.ops.object.mode_set(mode='OBJECT')


def setup_cycles_gpu():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type != 'CPU']
            if devs:
                for d in prefs.devices:
                    d.use = (d.type != 'CPU')
                scene.cycles.device = 'GPU'
                print(f"[Bake] Using Cycles GPU backend: {backend} ({[d.name for d in devs]})")
                break
        except Exception:
            pass
    scene.render.bake.use_selected_to_active = False
    scene.render.bake.margin = 8
    scene.render.bake.margin_type = 'EXTEND'


def bake_channel_via_emit(obj, channel, out_path, samples=1, is_data=False):
    """
    Temporarily route Principled BSDF channel ('Base Color', 'Roughness', 'Metallic')
    to an Emission shader on every material of `obj`, bake EMIT into a BAKE_RES image,
    save PNG, and restore original material links cleanly.
    """
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False

    img = bpy.data.images.new(
        name=f"_Bake_{obj.name}_{channel}",
        width=BAKE_RES,
        height=BAKE_RES,
        alpha=False,
        is_data=is_data,
    )
    img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'

    saved_state = []
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree:
            continue
        nt = mat.node_tree
        out_node = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        if not out_node:
            out_node = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not out_node or not bsdf:
            continue

        orig_links = [lk.from_socket for lk in out_node.inputs['Surface'].links]
        emit_node = nt.nodes.new('ShaderNodeEmission')
        emit_node.inputs['Strength'].default_value = 1.0

        inp = bsdf.inputs[channel]
        if inp.is_linked:
            nt.links.new(inp.links[0].from_socket, emit_node.inputs['Color'])
        else:
            val = inp.default_value
            if isinstance(val, float):
                emit_node.inputs['Color'].default_value = (val, val, val, 1.0)
            else:
                emit_node.inputs['Color'].default_value = (val[0], val[1], val[2], 1.0)

        nt.links.new(emit_node.outputs['Emission'], out_node.inputs['Surface'])

        tex_target = nt.nodes.new('ShaderNodeTexImage')
        tex_target.image = img
        for n in nt.nodes:
            n.select = False
        tex_target.select = True
        nt.nodes.active = tex_target

        saved_state.append((nt, out_node, orig_links, emit_node, tex_target))

    # Ensure UVBake is active (bake target) and UVSource is active_render (texture read)
    obj.data.uv_layers.active = obj.data.uv_layers["UVBake"]
    obj.data.uv_layers["UVSource"].active_render = True

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='EMIT')

    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save_render(filepath=out_path) if False else img.save()

    # Restore material node trees
    for nt, out_node, orig_links, emit_node, tex_target in saved_state:
        nt.nodes.remove(emit_node)
        nt.nodes.remove(tex_target)
        for sock in orig_links:
            nt.links.new(sock, out_node.inputs['Surface'])

    return img


def finalize_baked_material(obj, part_key, col_img, rgh_img, met_img=None):
    """Replace multi-slot procedural materials with 1 clean Roblox-ready PBR material on UVMap."""
    # Remove UVSource and rename UVBake -> UVMap
    if "UVSource" in obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers["UVSource"])
    obj.data.uv_layers["UVBake"].name = "UVMap"
    obj.data.uv_layers["UVMap"].active = True
    obj.data.uv_layers["UVMap"].active_render = True

    mat = bpy.data.materials.new(name=f"M_{part_key}_Roblox")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    tex_c = nt.nodes.new("ShaderNodeTexImage")
    tex_c.image = col_img
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])

    tex_r = nt.nodes.new("ShaderNodeTexImage")
    tex_r.image = rgh_img
    nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if met_img is not None:
        tex_m = nt.nodes.new("ShaderNodeTexImage")
        tex_m.image = met_img
        nt.links.new(tex_m.outputs["Color"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = 0.0

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0


def main():
    rig = bpy.data.objects["Shopkeeper_Rig"]
    deform_bones = [b.name for b in rig.data.bones if b.use_deform]
    deform_set = set(deform_bones)
    print(f"[1/6] Sampling clips on {len(deform_bones)} deform bones...")

    # Record rest matrices at frame 1 rest pose
    disable_nla_and_reset_pose(rig)
    rest_roblox = {}
    bone_parents = {}
    for b in rig.data.bones:
        if b.use_deform or b.name == "Root":
            mw = rig.matrix_world @ b.matrix_local
            rest_roblox[b.name] = mat_blender_to_roblox_cframe_components(mw)
            bone_parents[b.name] = b.parent.name if b.parent else None

    clips_sampled = {
        "Idle": sample_existing_action(rig, deform_bones, "Idle", 1, 121, step=2),
        "Greeting": sample_existing_action(rig, deform_bones, "Greet", 1, 73, step=2, extra_frames=(18, 22, 27, 35, 43, 52)),
    }
    clips_sampled["Wave"] = clips_sampled["Greeting"]
    clips_sampled["Talking"] = build_procedural_clip(rig, deform_bones, 2.4, 15, talking_pose_fn)
    clips_sampled["PresentProducts"] = build_procedural_clip(rig, deform_bones, 2.8, 15, present_products_pose_fn)
    clips_sampled["LookAround"] = build_procedural_clip(rig, deform_bones, 2.8, 15, look_around_pose_fn)

    poses_json_path = os.path.join(EXPORT_DIR, "lily_sampled_poses.json")
    with open(poses_json_path, "w", encoding="utf-8") as f:
        json.dump({
            "scale": ROBLOX_SCALE,
            "bone_parents": bone_parents,
            "rest_world": rest_roblox,
            "clips": clips_sampled,
        }, f, separators=(",", ":"))
    print(f"      Saved sampled poses -> {poses_json_path}")

    # Return rig strictly to Rest Pose and clear all animation/NLA/drivers/constraints
    disable_nla_and_reset_pose(rig)
    if rig.animation_data:
        rig.animation_data_clear()
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()

    # Delete helper / camera / light / proxy objects that are not character meshes or rig
    keep_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("Mesh_")]
    for o in list(bpy.data.objects):
        if o != rig and o not in keep_meshes:
            bpy.data.objects.remove(o, do_unlink=True)

    print("[2/6] Normalizing source UVs & decimating high-poly sculpt parts...")
    for o in keep_meshes:
        for mod in list(o.modifiers):
            if mod.type == 'ARMATURE':
                o.modifiers.remove(mod)
    ensure_source_uv_on_all_meshes_and_materials(keep_meshes)

    prepare_head_for_roblox()
    decimate_object(bpy.data.objects["Mesh_Arms_Hands"], ratio=0.044)
    decimate_object(bpy.data.objects["Mesh_Blouse"], ratio=0.68)
    decimate_object(bpy.data.objects["Mesh_Hair_Head"], ratio=0.55)
    decimate_object(bpy.data.objects["Mesh_Hair_Braids"], ratio=0.52)
    decimate_object(bpy.data.objects["Mesh_Hair_Bows"], ratio=0.48)
    decimate_object(bpy.data.objects["Mesh_Beret_Roses"], ratio=0.52)
    decimate_object(bpy.data.objects["Mesh_Boots"], ratio=0.68)
    decimate_object(bpy.data.objects["Mesh_Back_Bow"], ratio=0.72)

    print("[3/6] Joining into 5 Roblox MeshParts & cleaning skin weights (<=4 bones/vert)...")
    groups_spec = [
        ("Lily_Head", ["Mesh_Head_Face", "Mesh_Eyes"], "Head", {"M_Eye_Amber"}, False),
        ("Lily_Hair", ["Mesh_Hair_Head", "Mesh_Hair_Braids", "Mesh_Hair_Bows"], "Head", set(), False),
        ("Lily_Beret", ["Mesh_Beret_Dome", "Mesh_Beret_InnerRuffle", "Mesh_Beret_Roses"], "Head", {"M_Beret_Front"}, False),
        ("Lily_UpperOutfit", ["Mesh_Body_Skin", "Mesh_Arms_Hands", "Mesh_Blouse", "Mesh_Neck_Bow", "Mesh_Pinafore_Straps"], "Chest", set(), True),
        ("Lily_LowerOutfit", ["Mesh_Skirt_Plaid", "Mesh_Skirt_Petticoat", "Mesh_Apron", "Mesh_Back_Bow", "Mesh_Belt_Pouches", "Mesh_Boots"], "Hips", {"M_Apron_Piggy"}, True),
    ]

    setup_cycles_gpu()
    final_objs = []
    manifest_parts = {}

    for part_name, members, fb_bone, hero_mats, has_metal in groups_spec:
        obj = join_group(part_name, members, rig)
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        if tris > 19500:
            decimate_object(obj, ratio=19000.0 / tris)
            triangulate_object(obj)
            tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        clean_skin_weights(obj, deform_set, fb_bone)
        create_bake_uv_with_hero_boost(obj, hero_mats)

        col_path = os.path.join(EXPORT_DIR, f"T_{part_name}_Color.png")
        rgh_path = os.path.join(EXPORT_DIR, f"T_{part_name}_Roughness.png")
        met_path = os.path.join(EXPORT_DIR, f"T_{part_name}_Metallic.png") if has_metal else None
        if os.path.exists(col_path) and os.path.exists(rgh_path) and (not has_metal or os.path.exists(met_path)):
            print(f"[4/6] Reusing existing 1024x1024 PBR textures for {part_name} ({tris} tris)...")
            col_img = bpy.data.images.load(col_path, check_existing=True)
            col_img.colorspace_settings.name = 'sRGB'
            rgh_img = bpy.data.images.load(rgh_path, check_existing=True)
            rgh_img.colorspace_settings.name = 'Non-Color'
            met_img = None
            if has_metal:
                met_img = bpy.data.images.load(met_path, check_existing=True)
                met_img.colorspace_settings.name = 'Non-Color'
        else:
            print(f"[4/6] Baking 1024x1024 PBR textures for {part_name} ({tris} tris)...")
            col_img = bake_channel_via_emit(obj, "Base Color", col_path, samples=8, is_data=False)
            rgh_img = bake_channel_via_emit(obj, "Roughness", rgh_path, samples=1, is_data=True)
            met_img = None
            if has_metal:
                met_img = bake_channel_via_emit(obj, "Metallic", met_path, samples=1, is_data=True)

        finalize_baked_material(obj, part_name, col_img, rgh_img, met_img)
        final_objs.append(obj)
        manifest_parts[part_name] = {
            "tris": tris,
            "verts": len(obj.data.vertices),
            "color_map": col_path,
            "roughness_map": rgh_path,
            "metalness_map": met_path,
        }

    print("[5/6] Stripping IK/control bones & applying 4.42x stud scale + -Z forward orientation...")
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = rig
    for pb in rig.pose.bones:
        for c in list(pb.constraints):
            pb.constraints.remove(c)

    bpy.ops.object.mode_set(mode='EDIT')
    for eb in list(rig.data.edit_bones):
        if eb.name != "Root" and not eb.use_deform:
            rig.data.edit_bones.remove(eb)
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.data.pose_position = 'POSE'

    # Apply uniform ROBLOX_SCALE and 180 deg Z rotation WITHOUT Armature modifier active so Blender 5.3 never double-scales!
    pre_z = [(obj.matrix_world @ v.co).z for obj in final_objs for v in obj.data.vertices]
    print(f"      Pre-scale height: [{min(pre_z):.4f}, {max(pre_z):.4f}]")
    xform = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Diagonal((ROBLOX_SCALE, ROBLOX_SCALE, ROBLOX_SCALE, 1.0))
    for obj in final_objs:
        for mod in list(obj.modifiers):
            if mod.type == 'ARMATURE':
                obj.modifiers.remove(mod)
        mw = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world.identity()
        obj.data.transform(xform @ mw)
        obj.data.update()

    rig_mw = rig.matrix_world.copy()
    rig.matrix_world.identity()
    rig.data.transform(xform @ rig_mw)

    # Link rig into scene master collection if its collection was hidden so glTFuse_selection sees it cleanly
    if rig.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(rig)
    rig.hide_viewport = False
    rig.hide_set(False)

    for obj in final_objs:
        obj.parent = rig
        obj.matrix_parent_inverse.identity()
        arm_mod = obj.modifiers.new(name="Armature", type='ARMATURE')
        arm_mod.object = rig
        arm_mod.use_vertex_groups = True
    bpy.context.view_layer.update()

    # Compute stud bounds
    all_z = [ (obj.matrix_world @ v.co).z for obj in final_objs for v in obj.data.vertices ]
    all_y = [ (obj.matrix_world @ v.co).y for obj in final_objs for v in obj.data.vertices ]
    min_z, max_z = min(all_z), max(all_z)
    print(f"      Final stud height: [{min_z:.4f}, {max_z:.4f}] (height={max_z - min_z:.4f} studs)")

    glb_path = os.path.join(EXPORT_DIR, "Lily_Shopkeeper_Roblox.glb")
    print(f"[6/6] Exporting GLB -> {glb_path}")
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    for obj in final_objs:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format='GLB',
        export_yup=True,
        export_apply=False,
        export_skins=True,
        export_all_influences=False,
        export_def_bones=False,  # Root has use_deform=False so keep all remaining 42 bones!
        export_animations=False,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
    )

    manifest_path = os.path.join(EXPORT_DIR, "export_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({
            "glb_path": glb_path,
            "glb_bytes": os.path.getsize(glb_path),
            "stud_min_z": round(min_z, 5),
            "stud_max_z": round(max_z, 5),
            "stud_height": round(max_z - min_z, 5),
            "bone_count": len(rig.data.bones),
            "parts": manifest_parts,
        }, f, indent=2)
    print("EXPORT_SUCCESS:", json.dumps(manifest_parts))


if __name__ == "__main__":
    main()
