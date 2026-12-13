"""Build CloverMeadowPig (U006, Uncommon, หมูทุ่งโคลเวอร์) from NormalPig.blend (read-only).

Soft cream coat, leaf-green patches (back + 1 per flank), peach cheeks/snout/inner ears,
light-brown hooves, bright cream belly, plus ONE 3D prop: a 3-leaf clover sprout rigidly
weighted to `Head`, stem embedded 4 mm into the crown.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_clover_meadow_pig.py -- --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "CloverMeadowPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear
COL_COAT = "#F7EFE0"      # soft cream
COL_BELLY = "#FFFAEE"     # bright cream
COL_LEAF_PATCH = "#7BB661"
COL_SNOUT = "#FFBFA3"     # peach pink
COL_NOSTRIL = "#EE9478"
COL_CHEEK = "#FFA98C"
COL_INNER_EAR = "#FFC3A8"
COL_EYE = "#2A1D14"
COL_HOOF = "#B08A62"      # light brown
COL_TAIL = "#F3E8D2"
COL_CLOVER = "#63B349"    # sprout leaves
COL_STEM = "#478538"

EMBED = 0.004             # stem embedded into crown (m)
LEAF_MAX_X = 0.040


# ---------------------------------------------------------------------------
# Clover sprout prop (stem + 3 leaflets), rigid on Head
# ---------------------------------------------------------------------------
def build_clover(ob, body_bvh):
    hit = body_bvh.ray_cast(Vector((0.0, -0.28, 1.3)), Vector((0, 0, -1)), 1.0)
    if hit[0] is None:
        raise RuntimeError("crown raycast missed")
    crown_z = hit[0].z
    base_z = crown_z - EMBED
    stem_h = 0.066
    top_z = base_z + stem_h
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=True, segments=14, radius1=0.0095, radius2=0.0072,
        depth=stem_h, matrix=Matrix.Translation((0.0, -0.28, base_z + stem_h / 2)),
    )
    n_stem = len(bm.verts)
    centre = Vector((0.0, -0.28, top_z))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        rot = Matrix.Rotation(a, 4, "Z")
        dist = 0.0195
        loc = centre + rot @ Vector((dist, 0.0, 0.0))
        loc.z += 0.0025
        tilt = Matrix.Rotation(math.radians(-24), 4, "Y")      # leaflet tips lift gently
        scale = Matrix.Diagonal((0.0245, 0.0200, 0.0088, 1.0))
        m = Matrix.Translation(loc) @ rot @ tilt @ scale
        ret = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0, matrix=m)
        # Subtle heart-notch on outer tip & slight taper toward stem
        inv_m = m.inverted()
        for v in ret["verts"]:
            p = inv_m @ v.co
            if p.x > 0.35:
                notch = max(0.0, 1.0 - abs(p.y) / 0.48)
                p.x -= 0.24 * notch * ((p.x - 0.35) / 0.65)
            elif p.x < -0.2:
                taper = 1.0 - 0.35 * ((-p.x - 0.2) / 0.8)
                p.y *= max(0.45, taper)
            v.co = m @ p
    me = bpy.data.meshes.new("CloverSprout_Mesh")
    bm.to_mesh(me)
    xs = [abs(v.co.x) for v in bm.verts]
    bm.free()
    if max(xs) > LEAF_MAX_X:
        raise RuntimeError(f"clover too wide: |X|max={max(xs):.4f}")
    prop = bpy.data.objects.new("CloverSprout", me)
    for c in ob.users_collection:
        c.objects.link(prop)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    bpy.context.view_layer.objects.active = prop
    prop.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    prop.select_set(False)
    pc.assign_rigid_bone_weights(prop, "Head")
    print(f"@@CLOVER@@ crown_z={crown_z:.4f} base_z={base_z:.4f} top_z={top_z:.4f} "
          f"max|X|={max(xs):.4f} stem_verts={n_stem}")
    return prop, crown_z


# ---------------------------------------------------------------------------
# Color attributes
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts, n_base_verts):
    me = ob.data
    old = me.color_attributes.get("PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))] if old else None

    def fresh(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    a_base, a_mask, a_isl = fresh("PartBase"), fresh("PartMask"), fresh("IslandMask")
    snout_v = parts["snout"]["verts"]
    ear_v = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    ear_l = parts["ear_l"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]
    coat = L(COL_COAT)[:3]
    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0] if orig_mask else (1, 1, 0, 1)
        if v0 >= n_base_verts:  # clover prop: stem darkened in darken_stem()
            base, mask, isl = (*L(COL_CLOVER)[:3], 0.50), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in eye_v:
            base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*L(COL_HOOF)[:3], 0.40), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.46), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.62), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*coat, 0.60), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*L(COL_TAIL)[:3], 0.58), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*coat, 0.60), (1, 0, 0, 1), (1, 0, 0, 0)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
    me.update()


def darken_stem(ob, n_base_verts, stem_top_z):
    """Stem polys (below leaflet plane) get the darker stem green."""
    me = ob.data
    base_attr = me.color_attributes["PartBase"]
    stem = (*L(COL_STEM)[:3], 0.55)
    for poly in me.polygons:
        if poly.vertices[0] < n_base_verts:
            continue
        if all(me.vertices[v].co.z < stem_top_z - 0.002 and
               math.hypot(me.vertices[v].co.x, me.vertices[v].co.y + 0.28) < 0.0105
               for v in poly.vertices):
            for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
                base_attr.data[li].color = stem


# ---------------------------------------------------------------------------
# Shader helpers
# ---------------------------------------------------------------------------
def _vec_math(nodes, links, op, a, b=None, loc=(0, 0)):
    n = nodes.new("ShaderNodeVectorMath")
    n.operation = op
    n.location = loc
    links.new(a, n.inputs[0])
    if b is not None:
        if hasattr(b, "bl_idname"):
            links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
    return n.outputs["Value"] if op == "LENGTH" else n.outputs["Vector"]


def _smooth(nodes, links, sock, lo, hi, out_lo=0.0, out_hi=1.0, loc=(0, 0)):
    mr = nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.inputs["From Min"].default_value = lo
    mr.inputs["From Max"].default_value = hi
    mr.inputs["To Min"].default_value = out_lo
    mr.inputs["To Max"].default_value = out_hi
    mr.location = loc
    links.new(sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def ellipsoid(nodes, links, pos, center, radii, edge_in=0.7, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def max_chain(nodes, links, socks, loc):
    cur = socks[0]
    for i, s in enumerate(socks[1:]):
        cur = pc.max_math(nodes, links, cur, s, (loc[0] + 180 * i, loc[1]))
    return cur


# ---------------------------------------------------------------------------
# Material
# ---------------------------------------------------------------------------
def build_material():
    mat = bpy.data.materials.new("M_CloverMeadowPig_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (2600, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (2950, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1800, 0)

    def attr(name, loc):
        n = nodes.new("ShaderNodeAttribute")
        n.attribute_name = name
        n.location = loc
        return n

    def sep(src, loc):
        n = nodes.new("ShaderNodeSeparateColor")
        n.location = loc
        links.new(src.outputs["Color"], n.inputs["Color"])
        return n

    attr_base = attr("PartBase", (-1500, 700))
    sep_mask = sep(attr("PartMask", (-1500, 440)), (-1280, 440))
    sep_isl = sep(attr("IslandMask", (-1500, 180)), (-1280, 180))
    body = sep_isl.outputs["Red"]

    sxyz = nodes.new("ShaderNodeSeparateXYZ")
    sxyz.location = (-1500, -160)
    links.new(tc.outputs["Object"], sxyz.inputs["Vector"])
    ax = nodes.new("ShaderNodeMath")
    ax.operation = "ABSOLUTE"
    ax.location = (-1280, -100)
    links.new(sxyz.outputs["X"], ax.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1060, -100)
    links.new(ax.outputs["Value"], sym.inputs["X"])
    links.new(sxyz.outputs["Y"], sym.inputs["Y"])
    links.new(sxyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    col = attr_base.outputs["Color"]

    # Bright cream belly.
    belly = ellipsoid(nodes, links, sym_v, (0.0, 0.15, 0.22), (0.20, 0.42, 0.17), 0.55, 1.0, 1.0, (-640, 560))
    belly = pc.mul_math(nodes, links, belly, body, (-420, 560))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (40, 640))

    # Leaf-green patches: noise-warped soft ellipsoids (back + one per flank).
    wn = nodes.new("ShaderNodeTexNoise")
    wn.noise_dimensions = "3D"
    wn.inputs["Scale"].default_value = 9.0
    wn.inputs["Detail"].default_value = 2.0
    wn.location = (-860, -400)
    links.new(sym_v, wn.inputs["Vector"])
    cen = _vec_math(nodes, links, "SUBTRACT", wn.outputs["Color"], (0.5, 0.5, 0.5), (-640, -400))
    wp = nodes.new("ShaderNodeVectorMath")
    wp.operation = "SCALE"
    wp.location = (-440, -400)
    wp.inputs["Scale"].default_value = 0.06
    links.new(cen, wp.inputs[0])
    warped = _vec_math(nodes, links, "ADD", sym_v, wp.outputs["Vector"], (-240, -400))
    blobs = [
        ((0.00, 0.26, 0.78), (0.16, 0.14, 0.09)),    # back patch (rump)
        ((0.00, 0.02, 0.82), (0.11, 0.10, 0.07)),    # back patch (mid-shoulder)
        ((0.34, 0.16, 0.50), (0.09, 0.13, 0.11)),    # flank patch 1 (rear-mid, mirrored)
        ((0.32, -0.06, 0.43), (0.08, 0.09, 0.08)),   # flank patch 2 (front-lower, mirrored)
    ]
    masks = [ellipsoid(nodes, links, warped, c, r, 0.35, 1.0, 1.0, (0, -900 - 260 * i))
             for i, (c, r) in enumerate(blobs)]
    patch = max_chain(nodes, links, masks, (1000, -900))
    patch = pc.mul_math(nodes, links, patch, body, (1400, -900))
    patch = _smooth(nodes, links, patch, 0.25, 0.70, 0.0, 1.0, (1560, -900))
    col = pc.mix_rgba(nodes, links, patch, col, L(COL_LEAF_PATCH), (1000, 560))

    # Peach cheeks.
    cheek = ellipsoid(nodes, links, sym_v, (0.208, -0.445, 0.565), (0.085, 0.085, 0.07), 0.10, 1.0, 0.85, (0, -2600))
    cheek = pc.mul_math(nodes, links, cheek, body, (700, -2600))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (1240, 520))
    # Peach inner ears.
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (1480, 480))
    links.new(col, bsdf.inputs["Base Color"])

    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 30.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1500, -600)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.03
    rmap.inputs["To Max"].default_value = 0.03
    rmap.location = (1720, -600)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (1940, -600), clamp=False)
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (2160, -560)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmul, radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    return mat


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def build():
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_verts = sorted(parts["body"]["verts"])
    body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])
    n_base_verts = len(ob.data.vertices)
    n_base_polys = len(ob.data.polygons)

    prop, crown_z = build_clover(ob, body_bvh)
    stem_top_z = crown_z - EMBED + 0.066
    pc.pack_props_uv_atlas(ob, [prop])
    pc.join_props_and_normalize_weights(ob, [prop], limit=4)

    paint_color_attributes(ob, parts, n_base_verts)
    darken_stem(ob, n_base_verts, stem_top_z)
    ob.data.materials.clear()
    ob.data.materials.append(build_material())
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    info = {
        "ok": True, "saved": OUT_BLEND, "mesh": ob.name, "armature": arm.name,
        "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "materials": [m.name for m in ob.data.materials],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "actions": sorted(a.name for a in bpy.data.actions),
    }
    print("@@BUILD@@" + json.dumps(info))
    return ob, arm, body_verts, list(range(n_base_polys, len(ob.data.polygons)))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-poke", action="store_true")
    ap.add_argument("--preview", default=None)
    args = ap.parse_args(argv)
    ob, arm, body_verts, prop_polys = build()
    if args.check_poke:
        rep = pc.check_pose_clearance(
            ob, arm, body_verts, prop_polys,
            bbox_filter=((-0.12, 0.12), (-0.5, -0.05), (0.80, 1.2)))
        print("@@POKE@@" + json.dumps(rep))
        if not rep["pass"]:
            raise SystemExit("pose poke-through detected")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
