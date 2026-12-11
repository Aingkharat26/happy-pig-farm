"""Shared Blender 5.3 pipeline helpers for Happy Pig Farm breed scripts.

Provides locale-safe node lookup, read-only NormalPig.blend loading, anatomical
island classification, single-atlas 2K UV packing, rigid and kNN bone weight
transfer, animated pose clearance verification across Idle/Walk/HappyHop,
in-memory color_attributes stripping, binary GLB JSON COLOR_0/ORM verification,
and fast 6-view Cycles lookdev preview rendering.
"""
import json
import math
import os
import struct
import sys

try:
    import bmesh
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
except ImportError:  # Allows syntax/CLI --help checks outside Blender
    bmesh = None
    bpy = None
    np = None
    Vector = None
    BVHTree = None
    KDTree = None


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SKILLS_DIR = os.path.join(REPO_ROOT, "tools", "blender-skills", "skills")
NORMAL_PIG_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")

# Default animation clips matching P001 NormalPig.blend -> Roblox AnimSaves names
DEFAULT_CLIPS = [
    ("Idle", "01_Idle", 1, 60, True),
    ("Walk", "02_Walk", 1, 32, True),
    ("HappyHop", "06_HappyJump", 1, 40, True),
]

DEFAULT_CLEARANCE_CLIPS = [
    ("Idle", [1, 15, 30, 45, 60]),
    ("Walk", [1, 8, 16, 24, 32]),
    ("HappyHop", [1, 10, 20, 30, 40]),
]

# Bone group presets for isolated kNN weight transfer (prevents cross-limb/ear pull)
TORSO_BONES = {"Pelvis", "Spine", "Chest", "Neck"}
TORSO_WITH_ROOT_BONES = {"Root", "Pelvis", "Spine", "Chest", "Neck"}
HEAD_BONES = {"Neck", "Head"}
LEG_BONE_GROUPS = {
    "FL": {"Leg_FL_Upper", "Leg_FL_Lower", "Hoof_FL"},
    "FR": {"Leg_FR_Upper", "Leg_FR_Lower", "Hoof_FR"},
    "BL": {"Leg_BL_Upper", "Leg_BL_Lower", "Hoof_BL"},
    "BR": {"Leg_BR_Upper", "Leg_BR_Lower", "Hoof_BR"},
}

EXCLUDED_COLLECTIONS = {"references", "reference", "studio", "lighting", "cameras", "backdrop"}
EXCLUDED_NAME_TOKENS = ("studio", "backdrop", "floor", "ground", "shadow", "ref_", "camera", "light")


# ---------------------------------------------------------------------------
# Path & Blender 5.3 Utility Helpers
# ---------------------------------------------------------------------------
def add_blender_skills_to_path(skills_dir=SKILLS_DIR):
    """Add all required tools/blender-skills script folders to sys.path."""
    subdirs = (
        "blender-asset-qa/scripts",
        "blender-texture-baking/scripts",
        "blender-export-pipelines/scripts",
        "blender-rendering/scripts",
        "blender-character-rigging/scripts",
        "blender-animation/scripts",
    )
    for sub in subdirs:
        p = os.path.join(skills_dir, sub)
        if os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)


def find_node(node_tree, node_type, active_output=False):
    """Locale-safe shader node lookup by `n.type` (never localized `n.name`)."""
    if node_tree is None:
        return None
    if active_output and node_type == "OUTPUT_MATERIAL":
        act = next((n for n in node_tree.nodes if n.type == node_type and n.is_active_output), None)
        if act is not None:
            return act
    return next((n for n in node_tree.nodes if n.type == node_type), None)


def find_nodes(node_tree, node_type):
    """Return all nodes of `node_type` in `node_tree`."""
    if node_tree is None:
        return []
    return [n for n in node_tree.nodes if n.type == node_type]


def srgb_to_linear(hex_str, alpha=1.0):
    """Convert `#RRGGBB` sRGB hex string to linear RGBA tuple for Blender shaders."""
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def _c(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (_c(r), _c(g), _c(b), float(alpha))


def mul_math(nodes, links, sock_a, sock_b, loc=(0, 0), clamp=True):
    """Create a ShaderNodeMath(MULTIPLY) linking two float sockets or values."""
    n = nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY"
    n.use_clamp = clamp
    n.location = loc
    if hasattr(sock_a, "bl_idname"):
        links.new(sock_a, n.inputs[0])
    else:
        n.inputs[0].default_value = float(sock_a)
    if hasattr(sock_b, "bl_idname"):
        links.new(sock_b, n.inputs[1])
    else:
        n.inputs[1].default_value = float(sock_b)
    return n.outputs["Value"]


def max_math(nodes, links, sock_a, sock_b, loc=(0, 0), clamp=True):
    """Create a ShaderNodeMath(MAXIMUM) linking two float sockets."""
    n = nodes.new("ShaderNodeMath")
    n.operation = "MAXIMUM"
    n.use_clamp = clamp
    n.location = loc
    links.new(sock_a, n.inputs[0])
    links.new(sock_b, n.inputs[1])
    return n.outputs["Value"]


def mix_rgba(nodes, links, fac_sock, col_a, col_b, loc=(0, 0), clamp_factor=True):
    """Blender 5.3 ShaderNodeMix(RGBA) helper (replaces removed MixRGB)."""
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.clamp_factor = clamp_factor
    m.location = loc
    if hasattr(fac_sock, "bl_idname"):
        links.new(fac_sock, m.inputs["Factor"])
    else:
        m.inputs["Factor"].default_value = float(fac_sock)
    if hasattr(col_a, "bl_idname"):
        links.new(col_a, m.inputs["A"])
    else:
        m.inputs["A"].default_value = tuple(col_a)
    if hasattr(col_b, "bl_idname"):
        links.new(col_b, m.inputs["B"])
    else:
        m.inputs["B"].default_value = tuple(col_b)
    return m.outputs["Result"]


def setup_cycles_gpu(scene=None, prefer_gpu=True):
    """Configure Cycles on best available GPU backend (OPTIX -> CUDA -> HIP -> METAL -> ONEAPI -> CPU)."""
    sc = scene or bpy.context.scene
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


# ---------------------------------------------------------------------------
# Scene / Object Discovery & Read-Only NormalPig.blend Loader
# ---------------------------------------------------------------------------
def _in_excluded_collection(ob):
    for col in ob.users_collection:
        if col.name.strip().lower() in EXCLUDED_COLLECTIONS:
            return True
    return False


def find_pig_meshes(species=None):
    """Return active pig mesh object(s), excluding studio/reference helper objects."""
    meshes = []
    for o in bpy.data.objects:
        if o.type != "MESH" or _in_excluded_collection(o):
            continue
        lname = o.name.lower()
        if any(k in lname for k in EXCLUDED_NAME_TOKENS):
            continue
        meshes.append(o)
    sp_l = species.lower() if species else ""
    meshes.sort(key=lambda o: (0 if (sp_l and sp_l in o.name.lower()) else 1, o.name))
    return meshes


def find_armature(species=None, name=None):
    """Return the pig armature object (by exact name, species prefix, or first scene armature)."""
    if name and name in bpy.data.objects and bpy.data.objects[name].type == "ARMATURE":
        return bpy.data.objects[name]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE" and not _in_excluded_collection(o)]
    sp_l = species.lower() if species else ""
    arms.sort(key=lambda o: (0 if (sp_l and sp_l in o.name.lower()) else 1, o.name))
    return arms[0] if arms else None


def world_bounds(obs):
    """Compute evaluated world-space `(lo, hi, center)` Vector tuple for mesh object(s)."""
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


def load_normal_pig_base(species, src_blend=NORMAL_PIG_BLEND, clear_materials=True):
    """Open read-only NormalPig.blend in memory and rename to `<species>` cleanly.

    Never writes back to `src_blend`. Returns `(mesh_ob, arm_ob, pig_collection)`.
    """
    if not os.path.exists(src_blend):
        raise FileNotFoundError(f"Read-only base blend not found: {src_blend}")

    bpy.ops.wm.open_mainfile(filepath=src_blend)

    # Strip any reference collections from template
    for col in list(bpy.data.collections):
        if "ref" in col.name.lower():
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)

    pig_col = bpy.data.collections.get("NormalPig")
    if pig_col:
        pig_col.name = species
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = f"{species}_Mesh"
    ob.data.name = f"{species}_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = f"{species}_Armature"
    arm.data.name = f"{species}_Armature"

    # Update Blender 5.3 Action Slot display names
    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", species)

    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    for m in ob.modifiers:
        if m.type == "ARMATURE":
            m.object = arm

    if clear_materials:
        ob.data.materials.clear()
        for m in list(bpy.data.materials):
            m.use_fake_user = False
            bpy.data.materials.remove(m, do_unlink=True)
        for im in list(bpy.data.images):
            bpy.data.images.remove(im, do_unlink=True)

    return ob, arm, pig_col


# ---------------------------------------------------------------------------
# Anatomical Island Classification & Body BVH
# ---------------------------------------------------------------------------
def classify_pig_islands(ob):
    """Classify the 11 connected anatomical islands of the unified P001 pig mesh.

    Returns dict with keys: `body`, `hooves` (set of verts), `hoof_islands` (list),
    `tail`, `snout`, `ear_l`, `ear_r`, `eye_l`, `eye_r`.
    """
    me = ob.data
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
        pts = [me.vertices[i].co for i in comp]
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

    all_min = Vector((min(d["min"].x for d in islands), min(d["min"].y for d in islands), min(d["min"].z for d in islands)))
    all_max = Vector((max(d["max"].x for d in islands), max(d["max"].y for d in islands), max(d["max"].z for d in islands)))
    W, D, H = all_max.x - all_min.x, all_max.y - all_min.y, all_max.z - all_min.z

    body_isl = max(islands, key=lambda d: d["dims"].x * d["dims"].y * d["dims"].z)
    parts = {"body": body_isl}
    others = [d for d in islands if d is not body_isl]

    hoof_isls = [d for d in others if d["min"].z < all_min.z + 0.02 * H and d["max"].z < all_min.z + 0.22 * H]
    parts["hooves"] = set().union(*(d["verts"] for d in hoof_isls)) if hoof_isls else set()
    parts["hoof_islands"] = hoof_isls
    others = [d for d in others if d not in hoof_isls]

    tail_isl = max(
        [d for d in others if d["center"].y > all_max.y - 0.18 * D and abs(d["center"].x) < 0.15 * W],
        key=lambda d: d["max"].y,
    )
    parts["tail"] = tail_isl
    others.remove(tail_isl)

    snout_isl = min(
        [d for d in others if d["min"].y < all_min.y + 0.08 * D and abs(d["center"].x) < 0.12 * W],
        key=lambda d: d["min"].y,
    )
    parts["snout"] = snout_isl
    others.remove(snout_isl)

    ear_cands = [d for d in others if d["center"].z > all_min.z + 0.78 * H and abs(d["center"].x) > 0.12 * W]
    for d in ear_cands:
        parts["ear_l" if d["center"].x > 0 else "ear_r"] = d
        others.remove(d)

    eye_cands = [d for d in others if abs(d["center"].x) > 0.06 * W and d["center"].z > all_min.z + 0.50 * H]
    for d in eye_cands:
        parts["eye_l" if d["center"].x > 0 else "eye_r"] = d

    return parts


def build_body_only_bvh(ob, body_verts):
    """Build a BVHTree containing ONLY the main body island (excludes ears/eyes/snout/hooves/tail)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    drop_faces = [f for f in bm.faces if not all(v.index in body_verts for v in f.verts)]
    if drop_faces:
        bmesh.ops.delete(bm, geom=drop_faces, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


# ---------------------------------------------------------------------------
# Single-Atlas 2K UV Packing Helpers
# ---------------------------------------------------------------------------
def remap_uv_region(ob, u_min=0.01, u_max=0.78, v_min=0.01, v_max=0.99, normalize_input=False):
    """Affinely remap active UV map into `[u_min, u_max] x [v_min, v_max]`.

    When `normalize_input=True`, normalizes the object's current UV bounding box to
    `[0, 1] x [0, 1]` before mapping into the target rectangle.
    """
    me = ob.data
    uv_layer = me.uv_layers.active
    if uv_layer is None:
        raise RuntimeError(f"{ob.name}: missing active UV layer")
    if not uv_layer.data:
        return

    src_u0, src_v0, src_du, src_dv = 0.0, 0.0, 1.0, 1.0
    if normalize_input:
        us = [l.uv.x for l in uv_layer.data]
        vs = [l.uv.y for l in uv_layer.data]
        src_u0, src_u1 = min(us), max(us)
        src_v0, src_v1 = min(vs), max(vs)
        src_du = max(src_u1 - src_u0, 1e-6)
        src_dv = max(src_v1 - src_v0, 1e-6)

    du = u_max - u_min
    dv = v_max - v_min
    for loop_uv in uv_layer.data:
        nu = (loop_uv.uv.x - src_u0) / src_du
        nv = (loop_uv.uv.y - src_v0) / src_dv
        loop_uv.uv.x = u_min + nu * du
        loop_uv.uv.y = v_min + nv * dv
    me.update()


def pack_props_uv_atlas(
    base_ob,
    prop_objects,
    base_u=(0.01, 0.78),
    base_v=(0.01, 0.99),
    prop_u=(0.80, 0.99),
    prop_v=(0.01, 0.99),
    pad=0.004,
    remap_base=True,
    normalize_props=True,
):
    """Pack base pig UVs into `base_u x base_v` and prop objects into non-overlapping tiles in `prop_u x prop_v`.

    Each prop object receives a vertical slice proportional to its polygon count
    (weighted floor so small detailed props still get crisp texels). Returns a
    dict `{obj.name: ((u0, u1), (v0, v1))}` of assigned UV boxes.
    """
    boxes = {}
    if remap_base and base_ob is not None:
        remap_uv_region(base_ob, base_u[0], base_u[1], base_v[0], base_v[1], normalize_input=False)
        boxes[base_ob.name] = (tuple(base_u), tuple(base_v))

    props = [p for p in prop_objects if p is not None and p.type == "MESH"]
    if not props:
        return boxes

    weights = [max(len(p.data.polygons), 64) for p in props]
    total_w = float(sum(weights))
    v_span = (prop_v[1] - prop_v[0]) - pad * max(len(props) - 1, 0)
    if v_span <= 0.05:
        raise ValueError("Prop UV V-range too small for number of props and padding")

    cur_v = prop_v[0]
    for p, w in zip(props, weights):
        h = v_span * (w / total_w)
        v0 = cur_v
        v1 = cur_v + h
        remap_uv_region(p, prop_u[0], prop_u[1], v0, v1, normalize_input=normalize_props)
        boxes[p.name] = (tuple(prop_u), (round(v0, 5), round(v1, 5)))
        cur_v = v1 + pad

    return boxes


# ---------------------------------------------------------------------------
# Rigid & kNN Bone Weight Transfer + Prop Join
# ---------------------------------------------------------------------------
def assign_rigid_bone_weights(ob, bone_name, vert_indices=None, clear_existing=True):
    """Assign rigid 1.0 bone weight on `bone_name` to all or selected vertices of `ob`."""
    if clear_existing:
        ob.vertex_groups.clear()
    vg = ob.vertex_groups.get(bone_name) or ob.vertex_groups.new(name=bone_name)
    idxs = list(range(len(ob.data.vertices))) if vert_indices is None else list(vert_indices)
    if idxs:
        vg.add(idxs, 1.0, "REPLACE")
    return vg


def build_weight_kdtree(ob, vert_indices, allowed_bones=None, fallback_bone="Spine"):
    """Build a KDTree over `vert_indices` of `ob` storing filtered, normalized bone weight dicts."""
    me = ob.data
    vg_names = {g.index: g.name for g in ob.vertex_groups}
    allow = set(allowed_bones) if allowed_bones is not None else None
    v_list = sorted(vert_indices)
    kd = KDTree(len(v_list))
    weights_table = []
    for i, vi in enumerate(v_list):
        v = me.vertices[vi]
        kd.insert(v.co, i)
        wmap = {}
        for g in v.groups:
            bname = vg_names.get(g.group)
            if not bname or g.weight <= 1e-4:
                continue
            if allow is not None and bname not in allow:
                continue
            wmap[bname] = g.weight
        tot = sum(wmap.values())
        if tot > 1e-6:
            wmap = {k: val / tot for k, val in wmap.items()}
        else:
            wmap = {fallback_bone: 1.0}
        weights_table.append(wmap)
    kd.balance()
    return kd, weights_table


def sample_knn_weights(kd, weights_table, pt, k=10, power=2.0, max_inf=4, fallback_bone="Spine"):
    """Inverse-distance weighted kNN bone weight interpolation (normalized, <= `max_inf`)."""
    hits = kd.find_n(pt, k)
    accum = {}
    for _co, idx, dist in hits:
        w = 1.0 / (max(dist, 1e-4) ** power)
        for bname, bw in weights_table[idx].items():
            accum[bname] = accum.get(bname, 0.0) + w * bw
    items = sorted(accum.items(), key=lambda x: -x[1])[:max_inf]
    items = [(b, val) for b, val in items if val > 1e-4]
    tot = sum(val for _, val in items)
    if tot <= 1e-6:
        return {fallback_bone: 1.0}
    return {b: val / tot for b, val in items}


def transfer_knn_weights(
    target_ob,
    source_ob,
    source_verts,
    allowed_bones=None,
    k=10,
    power=2.0,
    max_inf=4,
    fallback_bone="Spine",
    clear_existing=True,
):
    """Transfer smooth kNN bone weights from `source_ob` vertices to all vertices of `target_ob`."""
    kd, weights_table = build_weight_kdtree(
        source_ob, source_verts, allowed_bones=allowed_bones, fallback_bone=fallback_bone
    )
    if clear_existing:
        target_ob.vertex_groups.clear()

    vgroups = {}
    for v in target_ob.data.vertices:
        wmap = sample_knn_weights(
            kd, weights_table, v.co, k=k, power=power, max_inf=max_inf, fallback_bone=fallback_bone
        )
        for bname, bw in wmap.items():
            vg = vgroups.get(bname)
            if vg is None:
                vg = target_ob.vertex_groups.get(bname) or target_ob.vertex_groups.new(name=bname)
                vgroups[bname] = vg
            vg.add([v.index], bw, "REPLACE")
    return target_ob


def join_props_and_normalize_weights(base_ob, prop_objects, limit=4, clean_threshold=0.0005):
    """Unify UV map names, join `prop_objects` into `base_ob`, and enforce <= `limit` normalized weights."""
    props = [p for p in prop_objects if p is not None and p.type == "MESH"]
    if not props:
        return base_ob

    base_uv = base_ob.data.uv_layers.active
    if base_uv is None:
        raise RuntimeError(f"{base_ob.name}: missing active UV layer before join")
    base_uv_name = base_uv.name

    for p_ob in props:
        if p_ob.data.uv_layers.active is None:
            raise RuntimeError(f"{p_ob.name}: missing active UV layer before join")
        p_ob.data.uv_layers.active.name = base_uv_name

    all_obs = [base_ob] + props
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = base_ob

    with bpy.context.temp_override(
        object=base_ob,
        active_object=base_ob,
        selected_objects=all_obs,
        selected_editable_objects=all_obs,
    ):
        r = bpy.ops.object.join()
        if r != {"FINISHED"}:
            raise RuntimeError(f"Failed to join props into {base_ob.name}: {r}")

    with bpy.context.temp_override(object=base_ob, active_object=base_ob, selected_objects=[base_ob]):
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=limit)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=clean_threshold)

    base_ob.data.update()
    return base_ob


# ---------------------------------------------------------------------------
# Animated Pose Clearance Checker (Idle / Walk / HappyHop)
# ---------------------------------------------------------------------------
def check_pose_clearance(
    ob,
    arm,
    body_vert_indices,
    prop_poly_indices,
    bbox_filter=None,
    clips=None,
    ray_dist=0.06,
    pen_threshold=0.001,
):
    """Verify ZERO body vertices poke outside prop geometry across Idle, Walk, and HappyHop.

    `bbox_filter`: optional `((xmin, xmax), (ymin, ymax), (zmin, zmax))` tuple in rest/eval
    space to restrict body ray tests near the prop region for speed.
    """
    sc = bpy.context.scene
    ad = arm.animation_data
    prev_pose = arm.data.pose_position
    prev_act = ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    prev_frame = sc.frame_current

    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    clip_list = clips if clips is not None else DEFAULT_CLEARANCE_CLIPS
    prop_poly_set = set(prop_poly_indices)
    report = {}
    total_pokes = 0

    try:
        for act_name, frames in clip_list:
            act = bpy.data.actions.get(act_name)
            if act is None:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]

            clip_worst = 0
            clip_max_pen = 0.0
            clip_min_clear = 999.0

            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    bm_p = bmesh.new()
                    bm_p.from_mesh(eme)
                    bm_p.faces.ensure_lookup_table()
                    drop = [fa for fa in bm_p.faces if fa.index not in prop_poly_set]
                    if drop:
                        bmesh.ops.delete(bm_p, geom=drop, context="FACES")
                    loose = [v for v in bm_p.verts if not v.link_faces]
                    if loose:
                        bmesh.ops.delete(bm_p, geom=loose, context="VERTS")
                    bm_p.normal_update()
                    p_bvh = BVHTree.FromBMesh(bm_p)
                    bm_p.free()

                    pokes = 0
                    max_pen = 0.0
                    for vi in body_vert_indices:
                        v = eme.vertices[vi]
                        co = v.co
                        if bbox_filter is not None:
                            (x0, x1), (y0, y1), (z0, z1) = bbox_filter
                            if not (x0 <= co.x <= x1 and y0 <= co.y <= y1 and z0 <= co.z <= z1):
                                continue
                        nrm = v.normal.normalized()
                        h_out = p_bvh.ray_cast(co + nrm * 1e-4, nrm, ray_dist)
                        h_in = p_bvh.ray_cast(co - nrm * 1e-4, -nrm, ray_dist)
                        if h_out[0] is not None:
                            if h_out[1].dot(nrm) < -0.1:
                                clip_min_clear = min(clip_min_clear, h_out[3])
                        elif h_in[0] is not None and h_in[1].dot(nrm) > 0.25:
                            pen = h_in[3]
                            if pen > pen_threshold:
                                pokes += 1
                                if pen > max_pen:
                                    max_pen = pen
                    clip_worst = max(clip_worst, pokes)
                    clip_max_pen = max(clip_max_pen, max_pen)
                finally:
                    eo.to_mesh_clear()

            total_pokes += clip_worst
            report[act_name] = {
                "max_poke_verts": clip_worst,
                "max_penetration_m": round(clip_max_pen, 5),
                "min_underside_clearance_m": round(clip_min_clear, 5) if clip_min_clear < 100 else None,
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
        arm.data.pose_position = prev_pose
        sc.frame_set(prev_frame)
        bpy.context.view_layer.update()

    return {"pass": total_pokes == 0, "total_poke_verts": total_pokes, "clips": report}


# ---------------------------------------------------------------------------
# Export Safety: In-Memory color_attributes Strip & Binary GLB JSON Verifier
# ---------------------------------------------------------------------------
def strip_color_attributes_in_memory(meshes):
    """Strip ALL `color_attributes` from in-memory mesh(es) right before .glb/.fbx export.

    IMPORTANT: Never call `bpy.ops.wm.save_mainfile()` after stripping so the editable
    `.blend` retains its procedural lookdev attributes.
    """
    stripped = {}
    for o in meshes:
        me = o.data
        names = [a.name for a in me.color_attributes]
        while len(me.color_attributes) > 0:
            me.color_attributes.remove(me.color_attributes[0])
        me.update()
        if len(me.color_attributes) != 0:
            raise RuntimeError(f"Failed to strip color_attributes on {o.name}")
        stripped[o.name] = names
    return stripped


def inspect_glb_json(glb_path, require_metallic_roughness=True):
    """Parse raw GLB binary JSON chunk to verify `COLOR_0: ABSENT` and PBR ORM textures.

    Returns dict with keys: `ok`, `color_0_present`, `has_metallic_roughness_texture`,
    `primitive_attributes`, `materials_pbr`.
    """
    if not os.path.exists(glb_path) or os.path.getsize(glb_path) < 20:
        raise RuntimeError(f"Missing or invalid GLB file: {glb_path}")

    with open(glb_path, "rb") as fp:
        magic, _version, _length = struct.unpack("<4sII", fp.read(12))
        if magic != b"glTF":
            raise RuntimeError(f"Not a valid GLB file (bad magic): {glb_path}")
        chunk_len, chunk_type = struct.unpack("<I4s", fp.read(8))
        if chunk_type != b"JSON":
            raise RuntimeError(f"First GLB chunk is not JSON: {glb_path}")
        gltf = json.loads(fp.read(chunk_len).decode("utf-8"))

    prim_attrs = []
    has_color_0 = False
    for m in gltf.get("meshes", []):
        for prim in m.get("primitives", []):
            attrs = sorted(prim.get("attributes", {}).keys())
            prim_attrs.append({"mesh": m.get("name"), "attributes": attrs})
            if any(k.startswith("COLOR_") for k in attrs):
                has_color_0 = True

    mat_pbr = []
    for mat in gltf.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness", {})
        mat_pbr.append({
            "name": mat.get("name"),
            "has_baseColorTexture": "baseColorTexture" in pbr,
            "has_metallicRoughnessTexture": "metallicRoughnessTexture" in pbr,
            "metallicFactor": pbr.get("metallicFactor", 1.0),
            "roughnessFactor": pbr.get("roughnessFactor", 1.0),
            "has_normalTexture": "normalTexture" in mat,
            "has_occlusionTexture": "occlusionTexture" in mat,
        })

    has_orm = any(m["has_metallicRoughnessTexture"] for m in mat_pbr)
    ok = (not has_color_0) and (has_orm or not require_metallic_roughness)
    return {
        "ok": ok,
        "color_0_present": has_color_0,
        "has_metallic_roughness_texture": has_orm,
        "primitive_attributes": prim_attrs,
        "materials_pbr": mat_pbr,
    }


# ---------------------------------------------------------------------------
# Fast 6-View Lookdev Preview Helper (for rapid build_<species>_pig.py iteration)
# ---------------------------------------------------------------------------
def render_fast_preview(ob, arm, out_path, samples=48, tile_res=512, exposure=0.16):
    """Render a fast 6-view Cycles GPU lookdev preview (3/4 Hero, Front, Left, Right, Top, Back)."""
    sc = bpy.context.scene
    if arm:
        arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    setup_cycles_gpu(sc, prefer_gpu=True)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = tile_res
    sc.render.resolution_y = tile_res
    sc.render.resolution_percentage = 100
    if hasattr(sc.render.image_settings, "media_type"):
        sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = exposure

    world = bpy.data.worlds.new("_PreviewWorld")
    sc.world = world
    bg = find_node(world.node_tree, "BACKGROUND")
    if bg:
        bg.inputs["Color"].default_value = srgb_to_linear("#E6EAEF")
        bg.inputs["Strength"].default_value = 0.65

    lcol = bpy.data.collections.new("_PreviewStudio")
    sc.collection.children.link(lcol)

    def _add_area(name, loc, target, energy, size, color=(1.0, 0.99, 0.97)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "DISK"
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lcol.objects.link(lo)

    lo_b, hi_b, cen = world_bounds([ob])
    dims = hi_b - lo_b
    span = max(dims.x, dims.y, dims.z, 1.0)
    target = Vector((cen.x, cen.y, cen.z))

    _add_area("Key", (cen.x + 1.45 * span, cen.y - 1.75 * span, cen.z + 1.55 * span), target, 200 * span, 2.0, (1.0, 0.985, 0.97))
    _add_area("Fill", (cen.x - 1.85 * span, cen.y - 1.30 * span, cen.z + 0.85 * span), target, 100 * span, 2.5, (0.96, 0.98, 1.0))
    _add_area("Rim", (cen.x - 0.40 * span, cen.y + 2.00 * span, cen.z + 1.45 * span), target, 130 * span, 2.0, (1.0, 0.98, 0.96))

    cam_data = bpy.data.cameras.new("_PreviewCam")
    cam_data.lens = 58.0
    cam = bpy.data.objects.new("_PreviewCam", cam_data)
    lcol.objects.link(cam)
    sc.camera = cam

    d_main = 1.75 * span
    views = [
        ("hero34", target + Vector((+0.78, -0.78, +0.18)).normalized() * (d_main * 0.96)),
        ("front",  target + Vector((0.0, -d_main, +0.06 * span))),
        ("left",   target + Vector((+d_main, 0.0, +0.03 * span))),
        ("right",  target + Vector((-d_main, 0.0, +0.03 * span))),
        ("top",    target + Vector((0.0, -0.02, +d_main * 1.15))),
        ("back",   target + Vector((0.0, +d_main, +0.08 * span))),
    ]

    tiles = []
    tmp_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(tmp_dir, exist_ok=True)
    for name, loc in views:
        cam.location = loc
        cam.rotation_euler = (target - loc).normalized().to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(tmp_dir, f"_tmp_prev_{name}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p, check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        buf = np.empty(tile_res * tile_res * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(tile_res, tile_res, 4)[::-1])
        bpy.data.images.remove(im)
        os.remove(p)

    grid = np.zeros((tile_res * 2, tile_res * 3, 4), dtype=np.float32)
    grid[0:tile_res, 0:tile_res] = tiles[0]
    grid[0:tile_res, tile_res:2 * tile_res] = tiles[1]
    grid[0:tile_res, 2 * tile_res:3 * tile_res] = tiles[2]
    grid[tile_res:2 * tile_res, 0:tile_res] = tiles[3]
    grid[tile_res:2 * tile_res, tile_res:2 * tile_res] = tiles[4]
    grid[tile_res:2 * tile_res, 2 * tile_res:3 * tile_res] = tiles[5]

    out_im = bpy.data.images.new("_OutPrev", tile_res * 3, tile_res * 2, alpha=True, is_data=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(grid[::-1].ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    return out_path
