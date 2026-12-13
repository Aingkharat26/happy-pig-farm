"""Build ButtercupPig (U007, Uncommon tier, หมูเนยสด) from NormalPig.blend (read-only).

Creamy butter-yellow body (#F8E28C), soft creamy belly, soft pink inner ears & snout,
rosy cheeks, warm butterscotch hooves, curled butter-yellow tail, and a 3D sculpted
blue polka-dot kerchief/bandana tied around the neck with a front V-bib and nape knot
+ fluttering tails.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_buttercup_pig.py -- --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "ButtercupPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear
COL_BODY = "#F8E28C"       # creamy butter yellow
COL_BODY_WARM = "#F2D16B"  # gentle warm butter variation
COL_BELLY = "#FFF5CC"      # soft whipped-butter cream belly
COL_SNOUT = "#FFB8C9"      # soft pink snout
COL_NOSTRIL = "#DC8198"    # muted rose nostrils
COL_INNER_EAR = "#FFB8C9"  # soft pink inner ears
COL_CHEEK = "#FFA2B8"      # rosy cheeks
COL_EYE = "#1C1820"        # glossy dark eye
COL_HOOF = "#C29568"       # warm butterscotch hooves
COL_TAIL = "#F5D770"       # curled butter-yellow tail
COL_KERCHIEF = "#3B7BC4"   # cheerful cottage blue kerchief
COL_KERCHIEF_TRIM = "#2A5E9E"  # darker blue stitched hem / fold shade
COL_DOT = "#FFFDF4"        # crisp cream-white polka dots


# ---------------------------------------------------------------------------
# 3D Prop Sculpting: Blue Polka-Dot Kerchief / Bandana
# ---------------------------------------------------------------------------
def build_torso_only_bvh(ob, body_verts):
    """Build BVHTree of body surface excluding front/back lower legs so collar rays hug chest/neck."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    keep = set()
    for vi in body_verts:
        co = bm.verts[vi].co
        # Exclude lower legs (|X| > 0.055 and Z < 0.33) so neck/chest raycasts never snap onto legs
        if co.z < 0.33 and abs(co.x) > 0.055:
            continue
        keep.add(vi)
    drop_f = [f for f in bm.faces if any(v.index not in keep for v in f.verts)]
    if drop_f:
        bmesh.ops.delete(bm, geom=drop_f, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def _ray_body(body_bvh, origin, direction, fallback_dist=0.32):
    d = direction.normalized()
    # Cast from outside inward so we always hit the outer torso surface
    start = origin + d * 0.9
    hit, nrm, _idx, _dist = body_bvh.ray_cast(start, -d, 1.6)
    if hit is not None:
        return hit, nrm.normalized()
    return origin + d * fallback_dist, d


def build_kerchief_collar(torso_bvh, pig_col):
    """Build closed manifold neck kerchief collar + front triangular bandana bib.

    Wraps around the neck/chest behind the ears (nape Y ~ -0.025) and sweeps forward
    under the chin into a cute triangular V-bib between the front legs.
    Inner shell is recessed 4.5 mm inside the torso (0 floating islands); outer shell
    sits 18-26 mm proud of the torso (0 poke-through across Idle/Walk/HappyHop).
    """
    n_u = 56  # around neck (0 = top nape, pi = front chest)
    n_v = 7   # across collar width (0 = rear/upper edge, n_v-1 = front/lower bib edge)

    bm = bmesh.new()
    outer_grid = []
    inner_grid = []

    for iu in range(n_u):
        theta = 2.0 * math.pi * iu / n_u  # 0 = +Z nape, pi/2 = +X left, pi = -Z front chest
        front_cos = max(0.0, -math.cos(theta))
        front_bib = front_cos ** 3.0  # crisp triangular V-bib in front, staying between front legs
        side_w = abs(math.sin(theta))

        # Centerline Y: sits at nape Y=-0.020 (well behind ears!), sweeps forward to chest Y=-0.20
        y_center = -0.020 - 0.145 * (0.5 - 0.5 * math.cos(theta)) - 0.055 * (front_cos ** 1.6)
        w_back = 0.028 + 0.010 * side_w + 0.012 * front_cos
        w_front = 0.030 + 0.016 * side_w + 0.024 * front_cos

        row_out = []
        row_in = []
        for iv in range(n_v):
            t = iv / (n_v - 1)  # 0 = rear/upper edge, 1 = forward/lower bib tip

            # Monotonic progression along Y (sides/nape) and smoothly downward along Z (front bib)
            y_val = y_center + (1.0 - t) * w_back - t * w_front * (1.0 - 0.85 * front_bib)
            z_pivot = 0.57 - 0.06 * front_cos - 0.16 * front_bib * t

            rx = math.sin(theta)
            rz = math.cos(theta)
            if rz < -0.15:
                rz = -0.15 + (rz + 0.15) * (0.20 + 0.45 * front_bib)
            ry = -0.75 * front_cos - 0.08 * (t - 0.5)

            origin = Vector((0.0, y_val, z_pivot))
            dir_v = Vector((rx, ry, rz))
            if dir_v.length < 1e-4:
                dir_v = Vector((0.0, -1.0, -0.25))

            hit, nrm = _ray_body(torso_bvh, origin, dir_v)

            # Soft rolled-cloth thickness profile
            edge_profile = math.sin(math.pi * t) ** 0.45
            fold = 0.003 * math.sin(theta * 6.0) * (0.25 + 0.75 * front_bib) * edge_profile
            thick_out = 0.019 + 0.011 * edge_profile + 0.007 * front_bib * (0.4 + 0.6 * t) + fold
            embed_in = 0.0045 + 0.0015 * (1.0 - edge_profile)

            p_out = hit + nrm * thick_out
            p_in = hit - nrm * embed_in

            row_out.append(bm.verts.new(p_out))
            row_in.append(bm.verts.new(p_in))

        outer_grid.append(row_out)
        inner_grid.append(row_in)

    uv_layer = bm.loops.layers.uv.new("UVMap")

    def _add_quad(v0, v1, v2, v3, uv0, uv1, uv2, uv3):
        f = bm.faces.new((v0, v1, v2, v3))
        for lp, uv in zip(f.loops, (uv0, uv1, uv2, uv3)):
            lp[uv_layer].uv = uv
        return f

    for iu in range(n_u):
        iu_next = (iu + 1) % n_u
        u0 = iu / n_u
        u1 = (iu + 1) / n_u
        for iv in range(n_v - 1):
            v0 = 0.12 + 0.76 * (iv / (n_v - 1))
            v1 = 0.12 + 0.76 * ((iv + 1) / (n_v - 1))
            _add_quad(
                outer_grid[iu][iv], outer_grid[iu][iv + 1],
                outer_grid[iu_next][iv + 1], outer_grid[iu_next][iv],
                (u0, v0), (u0, v1), (u1, v1), (u1, v0),
            )
            _add_quad(
                inner_grid[iu][iv], inner_grid[iu_next][iv],
                inner_grid[iu_next][iv + 1], inner_grid[iu][iv + 1],
                (u0, v0 * 0.1), (u1, v0 * 0.1), (u1, v1 * 0.1), (u0, v1 * 0.1),
            )

        _add_quad(
            inner_grid[iu][0], outer_grid[iu][0],
            outer_grid[iu_next][0], inner_grid[iu_next][0],
            (u0, 0.08), (u0, 0.12), (u1, 0.12), (u1, 0.08),
        )
        _add_quad(
            outer_grid[iu][n_v - 1], inner_grid[iu][n_v - 1],
            inner_grid[iu_next][n_v - 1], outer_grid[iu_next][n_v - 1],
            (u0, 0.88), (u0, 0.94), (u1, 0.94), (u1, 0.88),
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Buttercup_KerchiefCollar")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    ob = bpy.data.objects.new("Buttercup_KerchiefCollar", me)
    pig_col.objects.link(ob)
    return ob


def build_kerchief_knot_and_tails(torso_bvh, pig_col):
    """Build tied nape knot + two fluttering kerchief ribbon tails behind the ears."""
    # Anchor at top nape (Y = -0.018, well behind ears Y <= -0.199)
    hit, nrm = _ray_body(torso_bvh, Vector((0.0, -0.018, 0.60)), Vector((0.0, 0.0, 1.0)))
    knot_center = hit + nrm * 0.018

    obs = []

    # 1. Plump tied knot (embedded into collar & nape for 0 floating gap)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x = v.co.x * 0.042
        y = v.co.y * 0.032
        z = v.co.z * 0.028
        pinch = 1.0 - 0.12 * math.exp(-((x / 0.015) ** 2))
        v.co = knot_center + Vector((x, y * pinch, z * pinch))
    for f in bm.faces:
        for lp in f.loops:
            d = (lp.vert.co - knot_center)
            u = 0.5 + math.atan2(d.y, d.x) / (2.0 * math.pi)
            vv = 0.5 + d.z / 0.06
            lp[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, vv)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_k = bpy.data.meshes.new("Buttercup_KerchiefKnot")
    bm.to_mesh(me_k)
    bm.free()
    me_k.polygons.foreach_set("use_smooth", [True] * len(me_k.polygons))
    me_k.update()
    ob_k = bpy.data.objects.new("Buttercup_KerchiefKnot", me_k)
    pig_col.objects.link(ob_k)
    obs.append(ob_k)

    # 2. Left & Right fluttering kerchief ribbon tails fanning back over upper back
    for side, sname in ((-1.0, "L"), (1.0, "R")):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        n_len = 8
        n_ring = 8
        rings = []
        for i in range(n_len):
            t = i / (n_len - 1)
            x_c = side * (0.010 + 0.090 * (t ** 0.92))
            y_c = -0.014 + 0.145 * t
            bhit, bnrm = _ray_body(torso_bvh, Vector((x_c, y_c, 0.55)), Vector((x_c * 0.4, 0.05, 1.0)))
            lift = 0.021 + 0.010 * math.sin(math.pi * t) + 0.008 * (t ** 2)
            if i == 0:
                center = knot_center + Vector((side * 0.018, 0.004 + side * 0.002, -0.004))
            else:
                center = bhit + bnrm * lift

            width = 0.013 + 0.032 * math.sin(math.pi * (t ** 0.72))
            thick = 0.0085 * (1.0 - 0.45 * t)
            if i == n_len - 1:
                width = 0.005
                thick = 0.0035

            tangent = Vector((side * 0.55, 0.85, -0.18 * t)).normalized()
            up_v = bnrm
            side_v = tangent.cross(up_v).normalized()
            up_v = side_v.cross(tangent).normalized()

            ring = []
            for j in range(n_ring):
                ang = 2.0 * math.pi * j / n_ring
                p = center + side_v * (math.cos(ang) * width) + up_v * (math.sin(ang) * thick)
                ring.append(bm.verts.new(p))
            rings.append(ring)

        for i in range(n_len - 1):
            v0 = 0.08 + 0.84 * (i / (n_len - 1))
            v1 = 0.08 + 0.84 * ((i + 1) / (n_len - 1))
            for j in range(n_ring):
                jn = (j + 1) % n_ring
                u0, u1 = j / n_ring, (j + 1) / n_ring
                f = bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv

        for r_idx, rev in ((0, True), (n_len - 1, False)):
            r = rings[r_idx]
            c_pos = sum((v.co for v in r), Vector()) / len(r)
            # Slightly dome the cap center so cap quads are never coplanar with each other
            c_offset = (-0.002 if r_idx == 0 else 0.002)
            vc = bm.verts.new(c_pos + Vector((0.0, c_offset, 0.0)))
            cy = 0.04 if r_idx == 0 else 0.96
            for j in range(0, n_ring, 2):
                j1, j2 = (j + 1) % n_ring, (j + 2) % n_ring
                v_a, v_b, v_c = r[j], r[j1], r[j2]
                verts = (vc, v_c, v_b, v_a) if rev else (vc, v_a, v_b, v_c)
                a0 = 2.0 * math.pi * j / n_ring
                a1 = 2.0 * math.pi * j1 / n_ring
                a2 = 2.0 * math.pi * j2 / n_ring
                uv_c = (0.5, cy)
                uv_a = (0.5 + 0.035 * math.cos(a0), cy + 0.035 * math.sin(a0))
                uv_b = (0.5 + 0.035 * math.cos(a1), cy + 0.035 * math.sin(a1))
                uv_d = (0.5 + 0.035 * math.cos(a2), cy + 0.035 * math.sin(a2))
                uvs = (uv_c, uv_d, uv_b, uv_a) if rev else (uv_c, uv_a, uv_b, uv_d)
                f = bm.faces.new(verts)
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me_t = bpy.data.meshes.new(f"Buttercup_KerchiefTail_{sname}")
        bm.to_mesh(me_t)
        bm.free()
        me_t.polygons.foreach_set("use_smooth", [True] * len(me_t.polygons))
        me_t.update()
        ob_t = bpy.data.objects.new(f"Buttercup_KerchiefTail_{sname}", me_t)
        pig_col.objects.link(ob_t)
        obs.append(ob_t)

    return obs


# ---------------------------------------------------------------------------
# Color Attributes (Base Pig + Props)
# ---------------------------------------------------------------------------
def _fresh_attr(me, name):
    if name in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[name])
    return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")


def paint_base_attributes(ob, parts):
    me = ob.data
    old = me.color_attributes.get("PartMask")
    if old is None:
        raise RuntimeError("NormalPig mesh missing PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))]

    a_base = _fresh_attr(me, "PartBase")
    a_mask = _fresh_attr(me, "PartMask")
    a_isl = _fresh_attr(me, "IslandMask")
    a_prop = _fresh_attr(me, "PropData")

    snout_v = parts["snout"]["verts"]
    ear_l, ear_r = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]
    body_c, tail_c = L(COL_BODY)[:3], L(COL_TAIL)[:3]

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0]
        if v0 in eye_v:
            base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*L(COL_HOOF)[:3], 0.36), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.44), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.62), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_l or v0 in ear_r:
            inner = om[2] > 0.5
            base = (*body_c, 0.58)
            mask = (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*tail_c, 0.55), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*body_c, 0.58), (1, 0, 0, 1), (1, 0, 0, 0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
            a_prop.data[li].color = (0.0, 0.0, 0.0, 1.0)
    me.update()


def paint_prop_attributes(prop_ob, is_knot=False):
    me = prop_ob.data
    a_base = _fresh_attr(me, "PartBase")
    a_mask = _fresh_attr(me, "PartMask")
    a_isl = _fresh_attr(me, "IslandMask")
    a_prop = _fresh_attr(me, "PropData")

    uv_layer = me.uv_layers.active
    base_col = (*L(COL_KERCHIEF)[:3], 0.78)
    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            v_coord = uv_layer.data[li].uv[1] if uv_layer else 0.5
            # Highlight hem trim near front/bottom border of the collar & bib
            hem = 1.0 if (not is_knot and (v_coord > 0.84 or v_coord < 0.14)) else 0.0
            a_base.data[li].color = base_col
            a_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            a_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            a_prop.data[li].color = (1.0, hem, 1.0 if is_knot else 0.0, 1.0)
    me.update()


# ---------------------------------------------------------------------------
# Shader Helpers & Lookdev Material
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
    return n.outputs["Vector"] if op != "LENGTH" else n.outputs["Value"]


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


def ellipsoid(nodes, links, pos, center, radii, edge_in=0.55, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def build_lookdev_material(ob):
    mat = bpy.data.materials.new(f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (2400, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (2750, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1600, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1350, 720)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1350, 460)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1140, 460)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1350, 220)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1140, 220)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])
    body_mask = sep_isl.outputs["Red"]

    attr_prop = nodes.new("ShaderNodeAttribute")
    attr_prop.attribute_name = "PropData"
    attr_prop.location = (-1350, -40)
    sep_prop = nodes.new("ShaderNodeSeparateColor")
    sep_prop.location = (-1140, -40)
    links.new(attr_prop.outputs["Color"], sep_prop.inputs["Color"])
    is_kerchief = sep_prop.outputs["Red"]
    is_hem = sep_prop.outputs["Green"]

    # Symmetric Object-space vector (|X|, Y, Z)
    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1350, -300)
    links.new(tc.outputs["Object"], sep_xyz.inputs["Vector"])
    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1140, -260)
    links.new(sep_xyz.outputs["X"], abs_x.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-940, -260)
    links.new(abs_x.outputs["Value"], sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    # --- Base Pig Creamy Butter Coat ---
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 5.5
    nz.inputs["Detail"].default_value = 3.0
    nz.location = (-740, 820)
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    coat_var = _smooth(nodes, links, nz.outputs["Fac"], 0.30, 0.72, 0.0, 0.28, (-520, 820))
    coat_var = pc.mul_math(nodes, links, coat_var, sep_mask.outputs["Red"], (-300, 820))
    pig_col = pc.mix_rgba(nodes, links, coat_var, attr_base.outputs["Color"], L(COL_BODY_WARM), (-60, 720))

    # Soft creamy-butter belly
    belly = ellipsoid(nodes, links, sym_v, (0.0, 0.14, 0.22), (0.21, 0.42, 0.17), 0.50, 1.0, 0.92, (-700, 520))
    belly = pc.mul_math(nodes, links, belly, body_mask, (-40, 520))
    pig_col = pc.mix_rgba(nodes, links, belly, pig_col, L(COL_BELLY), (220, 660))

    # Rosy cheeks
    cheek = ellipsoid(nodes, links, sym_v, (0.208, -0.445, 0.565), (0.085, 0.085, 0.070), 0.12, 1.0, 0.80, (-700, 260))
    cheek = pc.mul_math(nodes, links, cheek, body_mask, (-40, 260))
    pig_col = pc.mix_rgba(nodes, links, cheek, pig_col, L(COL_CHEEK), (480, 620))

    # Soft pink inner ears
    pig_col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], pig_col, L(COL_INNER_EAR), (740, 580))

    # --- Blue Polka-Dot Kerchief Material ---
    # Regular 3D Voronoi grid (randomness=0.12) in Object space -> crisp evenly spaced polka dots
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 26.0
    vor.inputs["Randomness"].default_value = 0.15
    vor.location = (-740, -560)
    links.new(tc.outputs["Object"], vor.inputs["Vector"])
    # Crisp circular cream-white polka dots (radius ~0.24 of cell)
    dot_mask = _smooth(nodes, links, vor.outputs["Distance"], 0.21, 0.26, 1.0, 0.0, (-480, -560))

    # Subtle woven cotton sheen variation
    weave = nodes.new("ShaderNodeTexNoise")
    weave.inputs["Scale"].default_value = 140.0
    weave.inputs["Detail"].default_value = 4.0
    weave.location = (-740, -800)
    links.new(tc.outputs["Object"], weave.inputs["Vector"])
    w_var = _smooth(nodes, links, weave.outputs["Fac"], 0.25, 0.75, 0.0, 0.22, (-480, -800))

    kerchief_col = pc.mix_rgba(nodes, links, w_var, L(COL_KERCHIEF), L("#4D8FD6"), (-180, -520))
    kerchief_col = pc.mix_rgba(nodes, links, is_hem, kerchief_col, L(COL_KERCHIEF_TRIM), (80, -520))
    # Suppress dots slightly right on the stitched hem border for crisp craftsmanship
    hem_inv = _smooth(nodes, links, is_hem, 0.0, 1.0, 1.0, 0.25, (-180, -700))
    dot_final = pc.mul_math(nodes, links, dot_mask, hem_inv, (80, -700))
    kerchief_col = pc.mix_rgba(nodes, links, dot_final, kerchief_col, L(COL_DOT), (360, -520))

    # Combine base pig vs kerchief
    final_col = pc.mix_rgba(nodes, links, is_kerchief, pig_col, kerchief_col, (1120, 480))
    links.new(final_col, bsdf.inputs["Base Color"])

    # Roughness: soft creamy satin on pig, matte woven cotton on kerchief
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 32.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1120, -240)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = _smooth(nodes, links, rn.outputs["Fac"], 0.0, 1.0, -0.025, 0.025, (1340, -240))
    rmul = pc.mul_math(nodes, links, rmap, sep_mask.outputs["Red"], (1560, -240), clamp=False)
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (1780, -200)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmul, radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])

    # Subtle cotton weave bump on kerchief only
    bump = nodes.new("ShaderNodeBump")
    bump.location = (1960, -520)
    bump.inputs["Distance"].default_value = 0.0025
    b_str = pc.mul_math(nodes, links, is_kerchief, 0.14, (1720, -520))
    links.new(b_str, bump.inputs["Strength"])
    links.new(weave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.014

    ob.data.materials.clear()
    ob.data.materials.append(mat)
    if ob.data.polygons:
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    return mat


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build ButtercupPig (U007) from NormalPig.blend")
    ap.add_argument("--check-poke", action="store_true")
    ap.add_argument("--preview", default=None)
    args = ap.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. Load read-only NormalPig.blend
    ob, arm, pig_col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    torso_bvh = build_torso_only_bvh(ob, parts["body"]["verts"])
    base_poly_count = len(ob.data.polygons)

    # 2. Sculpt 3D Blue Polka-Dot Kerchief (collar + V-bib + nape knot + 2 tails)
    collar_ob = build_kerchief_collar(torso_bvh, pig_col)
    knot_tail_obs = build_kerchief_knot_and_tails(torso_bvh, pig_col)
    prop_obs = [collar_ob] + knot_tail_obs

    # 3. Rig props via TORSO_BONES kNN weights (strictly 0 Root weights!)
    for p_ob in prop_obs:
        pc.transfer_knn_weights(
            p_ob,
            ob,
            parts["body"]["verts"],
            allowed_bones=pc.TORSO_BONES,
            k=12,
            power=2.0,
            max_inf=4,
            fallback_bone="Neck",
        )

    # Paint per-part color attributes BEFORE joining
    paint_base_attributes(ob, parts)
    paint_prop_attributes(collar_ob, is_knot=False)
    for idx, kt_ob in enumerate(knot_tail_obs):
        paint_prop_attributes(kt_ob, is_knot=(idx == 0))

    # 4. Pack single non-overlapping 2K UV atlas (base [0.01..0.78], props [0.80..0.99])
    uv_boxes = pc.pack_props_uv_atlas(ob, prop_obs)

    # 5. Join into unified ButtercupPig_Mesh & normalize weights (limit=4)
    pc.join_props_and_normalize_weights(ob, prop_obs, limit=4)

    # Guard: assert 0 Root weights
    root_vg = ob.vertex_groups.get("Root")
    if root_vg is not None:
        ridx = root_vg.index
        root_w = sum(1 for v in ob.data.vertices for g in v.groups if g.group == ridx and g.weight > 1e-4)
        if root_w > 0:
            raise RuntimeError(f"Found {root_w} vertices weighted to Root!")

    # 6. Build lookdev material
    build_lookdev_material(ob)

    ob.data.calc_loop_triangles()
    n_tris = len(ob.data.loop_triangles)
    print(f"[BUILD] {SPECIES}_Mesh: verts={len(ob.data.vertices)}, polys={len(ob.data.polygons)}, tris={n_tris} (limit 20000)")
    print(f"[BUILD] UV atlas boxes: {uv_boxes}")
    if n_tris > 20000:
        raise RuntimeError(f"Tri count {n_tris} exceeds Roblox 20,000 limit!")

    # 7. Check animated pose clearance across Idle / Walk / HappyHop
    if args.check_poke:
        prop_polys = list(range(base_poly_count, len(ob.data.polygons)))
        body_chk = pc.check_pose_clearance(
            ob, arm, parts["body"]["verts"], prop_polys,
            bbox_filter=((-0.38, 0.38), (-0.42, 0.16), (0.14, 1.05)),
        )
        ear_verts = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
        ear_chk = pc.check_pose_clearance(
            ob, arm, ear_verts, prop_polys,
            bbox_filter=((-0.42, 0.42), (-0.48, 0.08), (0.65, 1.30)),
        )
        print(f"[CLEARANCE] Body vs Kerchief: {body_chk}")
        print(f"[CLEARANCE] Ears vs Kerchief: {ear_chk}")
        if not body_chk["pass"] or not ear_chk["pass"]:
            raise RuntimeError(f"Pose clipping detected! body={body_chk}, ears={ear_chk}")

    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)

    # 8. Save editable .blend in REST pose
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    info = {
        "ok": True, "saved": OUT_BLEND, "mesh": ob.name, "armature": arm.name,
        "tris": n_tris, "materials": [m.name for m in ob.data.materials],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "actions": sorted(a.name for a in bpy.data.actions),
    }
    print("@@BUILD@@" + json.dumps(info))


if __name__ == "__main__":
    main()
