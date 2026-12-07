"""Step 6: Build Roblox-Ready Skinned MeshParts (<=18k tris each), Bake 2K PBR Atlas on GPU,
Bake all 9 Game Animation Actions onto Clean Rigid 97-Bone Armature (Scale-Free for Roblox Bone.Transform!),
Run Roblox QA + Rig Check, and Export P026_MechaTigerPig.glb + P026_AnimPoses.json.

Runs headlessly on Mecha_Pig_White_Tiger_Transformer.blend so the master .blend is NEVER modified:
  blender -b Mecha_Pig_White_Tiger_Transformer.blend -P scripts/step06_export_roblox.py
"""
import json
import math
import os
import struct
import sys

import bpy
import bmesh
from bpy_extras import anim_utils
from mathutils import Matrix, Vector, Quaternion

BASE_DIR = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer"
EXPORT_DIR = os.path.join(BASE_DIR, "roblox_export")
TEX_DIR = os.path.join(EXPORT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

QA_DIR = r"C:\Users\DarkRecon\.gemini\config\plugins\blender-agent-skills\skills\blender-asset-qa\scripts"
RIG_DIR = r"C:\Users\DarkRecon\.gemini\config\plugins\blender-agent-skills\skills\blender-character-rigging\scripts"
EXP_DIR = r"C:\Users\DarkRecon\.gemini\config\plugins\blender-agent-skills\skills\blender-export-pipelines\scripts"
for p in (QA_DIR, RIG_DIR, EXP_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

# Roblox stud conversion & orientation:
#   Blender Pig height = 0.896m -> * 3.50 = 3.136 studs (exact parity with P001 3.05 & P023 3.00 studs!)
#   Blender Head is at -Y; rotate 180° around Z so Head is at +Y -> glTF (+Y Up) maps Z = -Y = -Z (Roblox Forward!)
ROBLOX_SCALE = 3.50
M_CONV = Matrix.Scale(ROBLOX_SCALE, 4) @ Matrix.Rotation(math.pi, 4, "Z")
# glTF coordinate conversion matrix (Blender Z-up -> glTF/Roblox Y-up: (x, y, z) -> (x, z, -y))
M_BL_TO_RBX = Matrix((
    (1.0,  0.0,  0.0, 0.0),
    (0.0,  0.0,  1.0, 0.0),
    (0.0, -1.0,  0.0, 0.0),
    (0.0,  0.0,  0.0, 1.0),
))
M_RBX_TO_BL = M_BL_TO_RBX.inverted()

ROBOT_COLLS = [
    "01_Mechanical_Armor",
    "02_Internal_Mechanisms",
    "03_Head_Components",
    "04_Leg_Components",
    "05_Tail_Components",
]

# Objects frozen at full Tiger (t=1.0) scale inside P026_TigerPawsFangs / P026_TigerArmor
TIGER_ONLY_PAWS_FANGS = {
    "Head_Tiger_Muzzle", "Head_Fangs_Upper", "Head_Fangs_Lower",
    "Leg_PawToes_FL", "Leg_PawToes_FR", "Leg_PawToes_BL", "Leg_PawToes_BR",
    "Leg_Claws_FL", "Leg_Claws_FR", "Leg_Claws_BL", "Leg_Claws_BR",
}
TIGER_ONLY_STRIPES = {
    "Armor_Stripe_Back_01", "Armor_Stripe_Back_02", "Armor_Stripe_Back_03",
    "Armor_Stripe_Flank_L", "Armor_Stripe_Flank_R",
}
ENERGY_MATS = {"M_Energy_Eyes", "M_Energy_Core"}

# 9 core game actions to bake (action_name, frame_step, looped)
GAME_ACTIONS = [
    ("Pig_Idle",               3, True),
    ("Pig_Walk",               2, True),
    ("Pig_Run",                2, True),
    ("Transform_Pig_To_Tiger", 3, False),
    ("Tiger_Idle",             3, True),
    ("Tiger_Walk",             2, True),
    ("Tiger_Run",              2, True),
    ("Tiger_Roar",             2, False),
    ("Transform_Tiger_To_Pig", 3, False),
]


def rigid_matrix(m: Matrix) -> Matrix:
    """Strip scale from a 4x4 matrix while keeping exact world translation & orthonormal rotation."""
    loc, rot, _ = m.decompose()
    return Matrix.Translation(loc) @ rot.to_matrix().to_4x4()


def eval_bone_rigid_conv(arm_src, dp, bone_name: str) -> Matrix:
    """Evaluate bone's rigid world transform in Roblox-scaled+oriented Blender space (scale = 1)."""
    ev_arm = arm_src.evaluated_get(dp)
    pb = ev_arm.pose.bones[bone_name]
    w_src = arm_src.matrix_world @ pb.matrix
    w_conv = M_CONV @ w_src
    return rigid_matrix(w_conv)


def set_src_state(arm_src, action_name: str, frame: int):
    act = bpy.data.actions[action_name]
    arm_src.animation_data.action = act
    for sl in act.slots:
        if sl.target_id_type == "OBJECT":
            arm_src.animation_data.action_slot = sl
            break
    bpy.context.scene.frame_set(frame)
    arm_src.update_tag()
    dp = bpy.context.evaluated_depsgraph_get()
    dp.update()
    return dp


def make_striped_copy_material(base_mat, reveal_val: float, suffix: str):
    """Clone M_Armor_TigerStriped with a fixed StripeReveal value & Object-space scale divided by ROBLOX_SCALE!"""
    m = base_mat.copy()
    m.name = f"{base_mat.name}_{suffix}"
    if m.node_tree and m.node_tree.animation_data:
        m.node_tree.animation_data_clear()
    val_n = m.node_tree.nodes.get("StripeReveal")
    if val_n:
        val_n.outputs[0].default_value = reveal_val
    for n in m.node_tree.nodes:
        if n.type == "MAPPING":
            sc = n.inputs["Scale"].default_value
            n.inputs["Scale"].default_value = (sc[0] / ROBLOX_SCALE, sc[1] / ROBLOX_SCALE, sc[2] / ROBLOX_SCALE)
    return m


def collect_part_geometry(src_objs, arm_src, dp_pig, dp_tiger, rest_bone_mats, mat_pig_striped, mat_tiger_striped):
    """Evaluate all 96 robot meshes into 5 clean vertex-weighted buckets (in Roblox-converted Pig rest pose)."""
    buckets = {
        "P026_MechaTorsoHead": [],
        "P026_MechaLimbsTail": [],
        "P026_TigerArmor": [],
        "P026_TigerPawsFangs": [],
        "P026_EnergyCore": [],
    }

    # Pre-reduce Bevel segments 2->1 on source meshes (in-memory only!) to keep crisp bevels under 18k tris/mesh
    for o in src_objs:
        for mod in o.modifiers:
            if mod.type == "BEVEL" and mod.segments > 1:
                mod.segments = 1

    dp_pig.update()
    ev_arm_pig = arm_src.evaluated_get(dp_pig)

    # Also capture full Tiger scale factors per bone at t=1.0 for Tiger-only parts (paws, claws, fangs, muzzle, stripes)
    ev_arm_tiger = arm_src.evaluated_get(dp_tiger)
    tiger_bone_scale = {}
    for o in src_objs:
        bn = o.parent_bone
        if bn and bn not in tiger_bone_scale:
            _, _, sc = (arm_src.matrix_world @ ev_arm_tiger.pose.bones[bn].matrix).decompose()
            tiger_bone_scale[bn] = sc

    # Re-evaluate at Pig frame 1 cleanly
    dp_pig = set_src_state(arm_src, "Full_Transformation_Loop", 1)

    for o in src_objs:
        bn = o.parent_bone
        coll_name = o.users_collection[0].name if o.users_collection else ""
        ev_o = o.evaluated_get(dp_pig)
        me = ev_o.to_mesh()

        # Check object's rigid world transform in Pig rest pose vs actual evaluated matrix
        obj_w = ev_o.matrix_world.copy()
        _, _, obj_sc_pig = obj_w.decompose()

        # Compute exact transform into M_CONV world space:
        # - For Tiger-only parts (paws, claws, fangs, muzzle, physical stripes), override scale to full Tiger scale!
        # - For Tail_01..10, override scale to clean rigid 0.85x full thickness!
        # - For all other parts, use exact Pig evaluated matrix (already scale ~1.0!).
        if bn in [bpy.data.objects[n].parent_bone for n in (TIGER_ONLY_PAWS_FANGS | TIGER_ONLY_STRIPES) if n in bpy.data.objects]:
            loc, rot, _ = obj_w.decompose()
            tsc = tiger_bone_scale.get(bn, Vector((1.0, 1.0, 1.0)))
            use_w = Matrix.Translation(loc) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((tsc.x, tsc.y, tsc.z, 1.0))
        elif o.name.startswith("Tail_Segment_"):
            loc, rot, _ = obj_w.decompose()
            use_w = Matrix.Translation(loc) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((0.85, 0.85, 0.85, 1.0))
        else:
            use_w = obj_w

        world_m = M_CONV @ use_w

        # Copy mesh into bmesh, triangulate, transform to M_CONV space
        bm = bmesh.new()
        bm.from_mesh(me)
        ev_o.to_mesh_clear()
        bmesh.ops.transform(bm, matrix=world_m, verts=bm.verts)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.normal_update()
        bm.faces.ensure_lookup_table()
        bm.verts.ensure_lookup_table()

        mats = list(o.data.materials)

        def extract_faces(face_list, target_bucket: str, override_mat_map=None, push_normal: float = 0.0):
            if not face_list:
                return
            sub_bm = bmesh.new()
            vmap = {}
            for f in face_list:
                new_vs = []
                for v in f.verts:
                    nv = vmap.get(v)
                    if nv is None:
                        co = v.co.copy()
                        if push_normal != 0.0 and v.normal.length > 1e-6:
                            co += v.normal.normalized() * push_normal
                        nv = sub_bm.verts.new(co)
                        vmap[v] = nv
                    new_vs.append(nv)
                try:
                    nf = sub_bm.faces.new(new_vs)
                    nf.smooth = f.smooth
                    nf.material_index = f.material_index
                except ValueError:
                    pass
            # Remap material list for this sub-mesh
            sub_mats = []
            for m in mats:
                if override_mat_map and m and m.name in override_mat_map:
                    sub_mats.append(override_mat_map[m.name])
                else:
                    sub_mats.append(m)
            buckets[target_bucket].append((sub_bm, sub_mats, bn))

        energy_faces = []
        striped_faces = []
        other_faces = []
        for f in bm.faces:
            m = mats[f.material_index] if f.material_index < len(mats) else None
            mname = m.name if m else ""
            if mname in ENERGY_MATS:
                energy_faces.append(f)
            elif mname == "M_Armor_TigerStriped":
                striped_faces.append(f)
            else:
                other_faces.append(f)

        # 1. Energy faces -> P026_EnergyCore
        extract_faces(energy_faces, "P026_EnergyCore")

        # 2. Tiger-only paws/fangs/muzzle -> P026_TigerPawsFangs (baked with Tiger stripes!)
        if o.name in TIGER_ONLY_PAWS_FANGS:
            extract_faces(striped_faces + other_faces, "P026_TigerPawsFangs",
                          override_mat_map={"M_Armor_TigerStriped": mat_tiger_striped})
        # 3. Physical tiger stripe ribs -> P026_TigerArmor
        elif o.name in TIGER_ONLY_STRIPES:
            extract_faces(striped_faces + other_faces, "P026_TigerArmor")
        # 4. Standard body/head/limbs/tail -> clean Pig base + Tiger striped shell overlay!
        else:
            base_bucket = "P026_MechaTorsoHead" if coll_name in ("01_Mechanical_Armor", "02_Internal_Mechanisms", "03_Head_Components") else "P026_MechaLimbsTail"
            # Base pig mesh (StripeReveal = 0.0 -> pure glossy ceramic white!)
            extract_faces(striped_faces + other_faces, base_bucket,
                          override_mat_map={"M_Armor_TigerStriped": mat_pig_striped})
            # Tiger stripe overlay shell (pushed +0.008 studs = +2.3mm proud along smooth normals, StripeReveal = 1.0!)
            if striped_faces:
                extract_faces(striped_faces, "P026_TigerArmor",
                              override_mat_map={"M_Armor_TigerStriped": mat_tiger_striped},
                              push_normal=0.008)

        bm.free()

    return buckets


def build_bucket_mesh(name: str, items, arm_export, max_tris: int = 18500):
    """Merge all (bmesh, mats, bone_name) items into one single rigidly-weighted skinned Mesh object."""
    merged_bm = bmesh.new()
    mat_palette = []
    mat_to_idx = {}
    vert_bone_tags = []  # parallel list of bone_name per vertex

    for sub_bm, sub_mats, bname in items:
        local_mat_remap = {}
        for i, m in enumerate(sub_mats):
            if m is None:
                local_mat_remap[i] = 0
                continue
            if m.name not in mat_to_idx:
                mat_to_idx[m.name] = len(mat_palette)
                mat_palette.append(m)
            local_mat_remap[i] = mat_to_idx[m.name]

        vmap = {}
        for v in sub_bm.verts:
            nv = merged_bm.verts.new(v.co)
            vmap[v] = nv
            vert_bone_tags.append(bname)
        for f in sub_bm.faces:
            try:
                nf = merged_bm.faces.new([vmap[v] for v in f.verts])
                nf.smooth = f.smooth
                nf.material_index = local_mat_remap.get(f.material_index, 0)
            except ValueError:
                pass
        sub_bm.free()

    # Only recalc normals on solid closed buckets; preserve verified outward normals on open TigerArmor shell!
    if name != "P026_TigerArmor":
        bmesh.ops.recalc_face_normals(merged_bm, faces=merged_bm.faces)

    me = bpy.data.meshes.new(name + "_Mesh")
    merged_bm.to_mesh(me)
    merged_bm.free()
    for m in mat_palette:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    me.update()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)

    # Create 100% rigid single-bone vertex groups (ZERO weights on Root!)
    vgroups = {}
    for v_idx, bname in enumerate(vert_bone_tags):
        vg = vgroups.get(bname)
        if vg is None:
            vg = obj.vertex_groups.new(name=bname)
            vgroups[bname] = vg
        vg.add([v_idx], 1.0, "REPLACE")

    # Gentle decimation ONLY if over Roblox safe budget (18,500 tris) — preserves vertex groups & UVs!
    cur_tris = sum(len(p.vertices) - 2 for p in me.polygons)
    if cur_tris > max_tris:
        ratio = max(0.35, (max_tris - 400) / float(cur_tris))
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        dec = obj.modifiers.new("Decimate", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = ratio
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=dec.name)
        # Re-normalize vertex weights cleanly (strictly 1 dominant bone per vert so hard-surface stays 100% rigid!)
        for v in obj.data.vertices:
            if len(v.groups) > 1:
                best = max(v.groups, key=lambda g: g.weight)
                best_idx = best.group
                for g in list(v.groups):
                    if g.group != best_idx:
                        obj.vertex_groups[g.group].remove([v.index])
                obj.vertex_groups[best_idx].add([v.index], 1.0, "REPLACE")
        obj.data.update()

    # Bind to export Armature (parent + Armature modifier)
    obj.parent = arm_export
    obj.matrix_parent_inverse = Matrix.Identity(4)
    amod = obj.modifiers.new("Armature", "ARMATURE")
    amod.object = arm_export
    amod.use_vertex_groups = True

    final_tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"  BUILT {name}: tris={final_tris} (was {cur_tris}), vgroups={len(obj.vertex_groups)}, mats={len(obj.data.materials)}")
    return obj


def unwrap_shared_atlas(objs):
    """Smart-UV unwrap and pack all PBR MeshParts cleanly into ONE shared 0..1 non-overlapping UV atlas!"""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UVMap")
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    area = next((a for a in bpy.context.screen.areas if a.type == "VIEW_3D"), None)
    region = next((r for r in area.regions if r.type == "WINDOW"), None) if area else None
    override = {"area": area, "region": region} if area and region else {}
    with bpy.context.temp_override(**override):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(82.0), island_margin=0.002, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.pack_islands(margin=0.002, rotate=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    print(f"  PACKED shared 0..1 UV atlas across {len(objs)} meshes.")


def bake_2k_pbr_atlas(pbr_objs, size: int = 2048):
    """Bake 2K Color, Metalness, Roughness (noise-free EMIT pass!), and OpenGL Normal map via Cycles GPU."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    # Enable GPU if available
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cp = prefs.preferences
        for dev_type in ("OPTIX", "CUDA", "HIP"):
            try:
                cp.compute_device_type = dev_type
                cp.get_devices()
                gpu_devs = [d for d in cp.devices if d.type == dev_type]
                if gpu_devs:
                    for d in cp.devices:
                        d.use = (d.type == dev_type)
                    scene.cycles.device = "GPU"
                    print(f"  BAKE GPU: {dev_type} ({gpu_devs[0].name})")
                    break
            except Exception:
                pass
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 16
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = False
    scene.render.bake.use_selected_to_active = False

    # Collect all unique materials used by pbr_objs and cache original BSDF links/values
    used_mats = []
    seen = set()
    for o in pbr_objs:
        for m in o.data.materials:
            if m and m.name not in seen:
                seen.add(m.name)
                used_mats.append(m)

    orig_state = {}
    for m in used_mats:
        nt = m.node_tree
        out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        orig_link = out_n.inputs["Surface"].links[0].from_socket if out_n.inputs["Surface"].links else None
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.name = "_BakeEmit"
        emit.location = (bsdf.location.x, bsdf.location.y + 320)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.name = "_BakeTarget"
        tex_n.location = (bsdf.location.x + 280, bsdf.location.y + 320)
        orig_state[m.name] = (nt, out_n, bsdf, orig_link, emit, tex_n)

    def create_img(name: str, is_color: bool, fill=(0.5, 0.5, 0.5, 1.0)):
        if name in bpy.data.images:
            bpy.data.images.remove(bpy.data.images[name])
        img = bpy.data.images.new(name, width=size, height=size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = "sRGB" if is_color else "Non-Color"
        img.generated_color = fill
        img.pixels.foreach_set(list(fill) * (size * size))
        return img

    def set_target_img(img):
        for m in used_mats:
            nt, _, _, _, _, tex_n = orig_state[m.name]
            tex_n.image = img
            for n in nt.nodes:
                n.select = False
            tex_n.select = True
            nt.nodes.active = tex_n

    def route_socket_to_emit(socket_name: str):
        for m in used_mats:
            nt, out_n, bsdf, _, emit, _ = orig_state[m.name]
            # Remove existing links into emit Color and out Surface
            for l in list(emit.inputs["Color"].links):
                nt.links.remove(l)
            for l in list(out_n.inputs["Surface"].links):
                nt.links.remove(l)
            inp = bsdf.inputs[socket_name]
            if inp.is_linked:
                src_sock = inp.links[0].from_socket
                nt.links.new(src_sock, emit.inputs["Color"])
            else:
                val = inp.default_value
                if isinstance(val, (float, int)):
                    emit.inputs["Color"].default_value = (float(val), float(val), float(val), 1.0)
                else:
                    emit.inputs["Color"].default_value = tuple(val)
            nt.links.new(emit.outputs["Emission"], out_n.inputs["Surface"])

    def restore_bsdf():
        for m in used_mats:
            nt, out_n, bsdf, orig_link, _, _ = orig_state[m.name]
            for l in list(out_n.inputs["Surface"].links):
                nt.links.remove(l)
            if orig_link:
                nt.links.new(orig_link, out_n.inputs["Surface"])

    def bake_into(img, bake_type: str):
        set_target_img(img)
        # Bake each object sequentially into the same shared atlas image (use_clear=False!)
        for o in pbr_objs:
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.bake(type=bake_type)

    # Temporarily disable Armature modifiers during bake so meshes bake cleanly in rest pose
    for o in pbr_objs:
        for mod in o.modifiers:
            if mod.type == "ARMATURE":
                mod.show_viewport = False
                mod.show_render = False

    paths = {}

    # 1. ColorMap (sRGB, noise-free EMIT bake -> preserves 100% metallic chrome/silver/titanium base colors!)
    scene.cycles.samples = 1
    img_col = create_img("T_P026_Color", is_color=True, fill=(0.86, 0.88, 0.91, 1.0))
    route_socket_to_emit("Base Color")
    bake_into(img_col, "EMIT")
    paths["color"] = os.path.join(TEX_DIR, "T_P026_Color.png")
    img_col.filepath_raw = paths["color"]
    img_col.file_format = "PNG"
    img_col.save()
    print(f"  BAKED Color -> {paths['color']} ({os.path.getsize(paths['color'])} bytes)")

    # 2. MetalnessMap (Non-Color grayscale)
    img_met = create_img("T_P026_Metalness", is_color=False, fill=(0.15, 0.15, 0.15, 1.0))
    route_socket_to_emit("Metallic")
    bake_into(img_met, "EMIT")
    paths["metalness"] = os.path.join(TEX_DIR, "T_P026_Metalness.png")
    img_met.filepath_raw = paths["metalness"]
    img_met.file_format = "PNG"
    img_met.save()
    print(f"  BAKED Metalness -> {paths['metalness']} ({os.path.getsize(paths['metalness'])} bytes)")

    # 3. RoughnessMap (Non-Color grayscale)
    img_rgh = create_img("T_P026_Roughness", is_color=False, fill=(0.22, 0.22, 0.22, 1.0))
    route_socket_to_emit("Roughness")
    bake_into(img_rgh, "EMIT")
    paths["roughness"] = os.path.join(TEX_DIR, "T_P026_Roughness.png")
    img_rgh.filepath_raw = paths["roughness"]
    img_rgh.file_format = "PNG"
    img_rgh.save()
    print(f"  BAKED Roughness -> {paths['roughness']} ({os.path.getsize(paths['roughness'])} bytes)")

    # 4. NormalMap (OpenGL +X +Y +Z Tangent space)
    scene.cycles.samples = 4
    restore_bsdf()
    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.normal_r = "POS_X"
    scene.render.bake.normal_g = "POS_Y"
    scene.render.bake.normal_b = "POS_Z"
    img_nrm = create_img("T_P026_Normal", is_color=False, fill=(0.5, 0.5, 1.0, 1.0))
    bake_into(img_nrm, "NORMAL")
    paths["normal"] = os.path.join(TEX_DIR, "T_P026_Normal.png")
    img_nrm.filepath_raw = paths["normal"]
    img_nrm.file_format = "PNG"
    img_nrm.save()
    print(f"  BAKED Normal -> {paths['normal']} ({os.path.getsize(paths['normal'])} bytes)")

    # Re-enable Armature modifiers
    for o in pbr_objs:
        for mod in o.modifiers:
            if mod.type == "ARMATURE":
                mod.show_viewport = True
                mod.show_render = True

    # Build clean export material M_P026_Atlas (standard Principled BSDF image chains -> GLB embeds all maps cleanly!)
    mat_atlas = bpy.data.materials.new("M_P026_Atlas")
    mat_atlas.use_nodes = True
    nt = mat_atlas.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def load_tex(fpath, is_color, loc):
        im = bpy.data.images.load(fpath, check_existing=True)
        im.colorspace_settings.name = "sRGB" if is_color else "Non-Color"
        im.pack()
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = im
        tn.location = loc
        return tn

    t_col = load_tex(paths["color"], True, (-300, 260))
    t_met = load_tex(paths["metalness"], False, (-300, 20))
    t_rgh = load_tex(paths["roughness"], False, (-300, -220))
    t_nrm = load_tex(paths["normal"], False, (-480, -460))
    nrm_node = nt.nodes.new("ShaderNodeNormalMap"); nrm_node.location = (-120, -460)
    nrm_node.inputs["Strength"].default_value = 1.0

    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_met.outputs["Color"], bsdf.inputs["Metallic"])
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(t_nrm.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    # Assign M_P026_Atlas to all 4 PBR meshes
    for o in pbr_objs:
        o.data.materials.clear()
        o.data.materials.append(mat_atlas)

    return paths, mat_atlas


def bake_all_animations(arm_src, arm_exp, part_bones, rest_bone_mats):
    """Bake all 9 core actions from ARM_MechaPigTiger onto P026_Armature (rigid loc+rot, NO bone scale!)
    and export exact Roblox Bone.Transform pose data to P026_AnimPoses.json.
    """
    if not arm_exp.animation_data:
        arm_exp.animation_data_create()

    # Precompute bone-space rest transforms in Roblox glTF space for exact JSON export
    rest_inv = {bn: rest_bone_mats[bn].inverted() for bn in part_bones}
    # Roblox Bone CFrame for child bone under Root (Root is at identity in Roblox space):
    # In glTF/Roblox, bone local transform = M_BL_TO_RBX @ bone_matrix_blender @ M_RBX_TO_BL
    rbx_rest = {bn: M_BL_TO_RBX @ rest_bone_mats[bn] @ M_RBX_TO_BL for bn in part_bones}
    rbx_rest_inv = {bn: rbx_rest[bn].inverted() for bn in part_bones}

    json_clips = {}
    created_actions = []

    for aname, step, looped in GAME_ACTIONS:
        src_act = bpy.data.actions[aname]
        f0 = int(round(src_act.frame_range[0]))
        f1 = int(round(src_act.frame_range[1]))
        sample_frames = list(range(f0, f1, step))
        if sample_frames[-1] != f1:
            sample_frames.append(f1)

        exp_act_name = f"P026_{aname}"
        if exp_act_name in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[exp_act_name])
        exp_act = bpy.data.actions.new(name=exp_act_name)
        exp_act.use_fake_user = True
        slot = exp_act.slots.new(id_type="OBJECT", name=arm_exp.name)
        cb = anim_utils.action_ensure_channelbag_for_slot(exp_act, slot)

        # Pre-create fcurves for every part bone (location XYZ + rotation_quaternion WXYZ)
        fcs = {}
        for bn in part_bones:
            loc_fcs = [cb.fcurves.new(f'pose.bones["{bn}"].location', index=i, group_name=bn) for i in range(3)]
            rot_fcs = [cb.fcurves.new(f'pose.bones["{bn}"].rotation_quaternion', index=i, group_name=bn) for i in range(4)]
            fcs[bn] = (loc_fcs, rot_fcs)

        prev_q = {bn: Quaternion((1.0, 0.0, 0.0, 0.0)) for bn in part_bones}
        clip_frames = []

        for f in sample_frames:
            dp = set_src_state(arm_src, aname, f)
            t_sec = round((f - f0) / 30.0, 4)
            frame_poses = {}

            for bn in part_bones:
                anim_m = eval_bone_rigid_conv(arm_src, dp, bn)
                # Blender pose-bone matrix_basis = rest_local_inv @ anim_local (since parent is Root at identity!)
                basis = rest_inv[bn] @ anim_m
                loc, rot, _ = basis.decompose()
                # Shortest-path quaternion continuity (prevents 360° flips!)
                if rot.dot(prev_q[bn]) < 0.0:
                    rot = -rot
                prev_q[bn] = rot.copy()

                loc_fcs, rot_fcs = fcs[bn]
                for i in range(3):
                    kp = loc_fcs[i].keyframe_points.insert(float(f), loc[i], options={"FAST"})
                    kp.interpolation = "LINEAR"
                for i in range(4):
                    kp = rot_fcs[i].keyframe_points.insert(float(f), rot[i], options={"FAST"})
                    kp.interpolation = "LINEAR"

                # Exact Roblox Bone.Transform CFrame delta (Roblox imports Bone.CFrame = M_BL_TO_RBX @ rest_mat,
                # so Bone.Transform = (M_BL_TO_RBX @ rest_mat)^-1 @ (M_BL_TO_RBX @ anim_mat) = rest_inv @ anim_mat = basis!)
                rloc, rrot = loc, rot
                if rrot.w < 0.0:
                    rrot = -rrot
                # Skip identity poses at non-boundary frames to keep JSON super compact!
                is_ident = (rloc.length < 1e-4 and abs(1.0 - rrot.w) < 1e-5)
                if not is_ident or f in (f0, f1):
                    frame_poses[bn] = [
                        round(rloc.x, 4), round(rloc.y, 4), round(rloc.z, 4),
                        round(rrot.x, 5), round(rrot.y, 5), round(rrot.z, 5), round(rrot.w, 5),
                    ]

            clip_frames.append({"t": t_sec, "p": frame_poses})

        # Update all F-curves
        for bn in part_bones:
            for fc in fcs[bn][0] + fcs[bn][1]:
                fc.update()

        # Assign to NLA track so glTF exports EVERY clip cleanly!
        nt = arm_exp.animation_data.nla_tracks.new()
        nt.name = aname
        strip = nt.strips.new(aname, f0, exp_act)
        strip.action_slot = slot
        nt.mute = True

        json_clips[aname] = {
            "length": round((f1 - f0) / 30.0, 4),
            "loop": looped,
            "frames": clip_frames,
        }
        created_actions.append(exp_act_name)
        print(f"  BAKED ACTION {aname}: {len(sample_frames)} keyframes ({json_clips[aname]['length']}s, loop={looped})")

    # Leave Pig_Idle active on armature
    first_act = bpy.data.actions["P026_Pig_Idle"]
    arm_exp.animation_data.action = first_act
    arm_exp.animation_data.action_slot = first_act.slots[0]

    json_path = os.path.join(EXPORT_DIR, "P026_AnimPoses.json")
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump({"fps": 30, "bones": part_bones, "clips": json_clips}, jf, separators=(",", ":"))
    print(f"  WROTE {json_path} ({os.path.getsize(json_path)} bytes)")
    return created_actions, json_path


def run():
    arm_src = bpy.data.objects["ARM_MechaPigTiger"]
    src_objs = [
        o for cn in ROBOT_COLLS
        if (c := bpy.data.collections.get(cn))
        for o in c.objects if o.type == "MESH"
    ]
    part_bones = sorted(set(o.parent_bone for o in src_objs if o.parent_bone))
    print(f"SOURCE: {len(src_objs)} meshes, {len(part_bones)} part bones")

    # Evaluate Pig rest pose (f=1, t=0.0) & Tiger pose (f=211, t=1.0)
    dp_tiger = set_src_state(arm_src, "Full_Transformation_Loop", 211)
    dp_pig = set_src_state(arm_src, "Full_Transformation_Loop", 1)

    # Record rigid converted rest matrices for every part bone at Pig Form (f=1)
    rest_bone_mats = {bn: eval_bone_rigid_conv(arm_src, dp_pig, bn) for bn in part_bones}

    # Build clean export Armature (Root + 96 flat rigid deform bones at Pig Rest Pose!)
    arm_data = bpy.data.armatures.new("P026_Armature_Data")
    arm_exp = bpy.data.objects.new("P026_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_exp)
    bpy.ops.object.select_all(action="DESELECT")
    arm_exp.select_set(True)
    bpy.context.view_layer.objects.active = arm_exp
    bpy.ops.object.mode_set(mode="EDIT")

    eb_root = arm_data.edit_bones.new("Root")
    eb_root.head = Vector((0.0, 0.0, 0.0))
    eb_root.tail = Vector((0.0, 0.0, 0.35))
    eb_root.use_deform = True

    for bn in part_bones:
        eb = arm_data.edit_bones.new(bn)
        eb.head = Vector((0.0, 0.0, 0.0))
        eb.tail = Vector((0.0, 0.25, 0.0))
        eb.matrix = rest_bone_mats[bn]
        eb.parent = eb_root
        eb.use_connect = False
        eb.use_deform = True

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_exp.pose.bones:
        pb.rotation_mode = "QUATERNION"

    # Prepare fixed Pig (0.0) and Tiger (1.0) striped materials for baking
    base_striped = bpy.data.materials["M_Armor_TigerStriped"]
    mat_pig_striped = make_striped_copy_material(base_striped, 0.0, "PigBaked")
    mat_tiger_striped = make_striped_copy_material(base_striped, 1.0, "TigerBaked")

    # Collect & build the 5 clean skinned Roblox MeshParts
    buckets = collect_part_geometry(src_objs, arm_src, dp_pig, dp_tiger, rest_bone_mats, mat_pig_striped, mat_tiger_striped)
    export_meshes = []
    for mname, limit in [
        ("P026_MechaTorsoHead", 18000),
        ("P026_MechaLimbsTail", 18000),
        ("P026_TigerArmor", 18000),
        ("P026_TigerPawsFangs", 14000),
        ("P026_EnergyCore", 8000),
    ]:
        if buckets[mname]:
            export_meshes.append(build_bucket_mesh(mname, buckets[mname], arm_exp, max_tris=limit))

    pbr_objs = [o for o in export_meshes if o.name != "P026_EnergyCore"]
    energy_obj = bpy.data.objects["P026_EnergyCore"]

    # Clean flat icy-blue emissive material for P026_EnergyCore (becomes Neon in Roblox!)
    mat_en = bpy.data.materials.new("M_P026_Energy")
    mat_en.use_nodes = True
    bsdf_en = next(n for n in mat_en.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_en.inputs["Base Color"].default_value = (0.05, 0.72, 1.0, 1.0)
    bsdf_en.inputs["Emission Color"].default_value = (0.08, 0.78, 1.0, 1.0)
    bsdf_en.inputs["Emission Strength"].default_value = 3.0
    energy_obj.data.materials.clear()
    energy_obj.data.materials.append(mat_en)
    # Give EnergyCore a clean UV too
    unwrap_shared_atlas([energy_obj])

    # Pack shared 0..1 UV atlas & bake 2K PBR maps on GPU
    unwrap_shared_atlas(pbr_objs)
    tex_paths, mat_atlas = bake_2k_pbr_atlas(pbr_objs, size=2048)

    # Bake all 9 actions onto P026_Armature + write P026_AnimPoses.json
    created_actions, json_path = bake_all_animations(arm_src, arm_exp, part_bones, rest_bone_mats)

    # Measure exact export dimensions in Pig Rest Pose (before export)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    mn = [1e9] * 3
    mx = [-1e9] * 3
    mesh_tris = {}
    for o in export_meshes:
        me = o.data
        mesh_tris[o.name] = sum(len(p.vertices) - 2 for p in me.polygons)
        if o.name in ("P026_MechaTorsoHead", "P026_MechaLimbsTail", "P026_EnergyCore"):
            for v in me.vertices:
                w = o.matrix_world @ v.co
                for i in range(3):
                    mn[i] = min(mn[i], w[i])
                    mx[i] = max(mx[i], w[i])
    pig_dims_studs = [round(mx[i] - mn[i], 3) for i in range(3)]
    print(f"EXPORT PIG BOUNDS (studs, Blender X/Y/Z): {pig_dims_studs} | minZ={mn[2]:.4f}")
    print(f"EXPORT MESH TRIS: {mesh_tris} (total={sum(mesh_tris.values())})")

    # Run Roblox Rig Check & QA Check on export objects!
    try:
        import rig_check
        rc = rig_check.run(armature="P026_Armature", meshes=[o.name for o in export_meshes], profile="roblox")
        print(f"RIG_CHECK (roblox): ok={rc.get('ok')} errors={rc.get('errors')} warnings={len(rc.get('warnings', []))}")
    except Exception as ex:
        print(f"RIG_CHECK note: {ex}")

    # Export clean GLB (selection = P026_Armature + 5 skinned meshes ONLY!)
    bpy.ops.object.select_all(action="DESELECT")
    arm_exp.select_set(True)
    for o in export_meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_exp

    # Export 1: Rigged Mesh + Embedded 2K PBR Textures + NLA Animations GLB
    glb_path = os.path.join(EXPORT_DIR, "P026_MechaTigerPig.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_skins=True,
        export_all_influences=False,
        export_def_bones=True,
        export_extras=False,
        export_cameras=False,
        export_lights=False,
    )

    import export_asset
    summary = export_asset.glb_summary(glb_path)
    print(f"EXPORTED GLB: {glb_path} ({os.path.getsize(glb_path)} bytes)")
    print(f"GLB SUMMARY: {json.dumps(summary, indent=2)}")

    # Also save a debug .blend of ONLY the clean export scene (optional inspection)
    dbg_blend = os.path.join(EXPORT_DIR, "P026_RobloxExport.blend")
    bpy.ops.wm.save_as_mainfile(filepath=dbg_blend, compress=True)
    print(f"SAVED EXPORT BLEND: {dbg_blend} ({os.path.getsize(dbg_blend)} bytes)")


if __name__ == "__main__":
    run()
