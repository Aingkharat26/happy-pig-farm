"""Build CinnamonToastPig (Uncommon U009, หมูขนมปังอบเชย) from NormalPig.blend (read-only).

Cinnamon-toast brown body (#B87A4B), toasted caramel dorsal shading & cinnamon-sugar
crumb speckles, warm cream belly (#F7E8D0), toasted-peach snout & inner ears, rosy cheeks,
cocoa hooves, and a 3D rustic hemp/twine collar & bow tied under the neck (TORSO_BONES kNN,
0 Root weights, 4.5 mm embedded collar/knot, 0 floating islands, 0 pose poke-through).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_cinnamon_toast_pig.py -- --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "CinnamonToastPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear
# Palette (spec: #B87A4B cinnamon-toast body, #F7E8D0 warm cream belly, rustic hemp/twine bow)
COL_COAT = "#B87A4B"        # cinnamon-toast brown
COL_TOAST_DARK = "#8E5228"  # toasted crust shading on back/crown/ear tips
COL_CINN_SPECK = "#663315"  # dark cinnamon spice speckle
COL_SUGAR_SPECK = "#EED2AC" # warm golden sugar crystal speckle
COL_BELLY = "#F7E8D0"       # warm cream belly (Front/Bottom)
COL_SNOUT = "#DFA480"       # warm toasted peach snout
COL_NOSTRIL = "#874D30"     # cocoa nostrils
COL_EYE = "#1C120D"         # glossy dark espresso eyes
COL_HOOF = "#683F25"        # toasted dark-brown hooves
COL_TAIL = "#A4673B"        # cinnamon curly tail
COL_CHEEK = "#E2876C"       # warm rosy-peach cheeks
COL_INNER_EAR = "#E8B796"   # soft toasted-peach inner ears
COL_TWINE_BASE = "#C4A478"  # rustic hemp/twine midtone
COL_TWINE_DARK = "#84643E"  # braided twine fiber crevices
COL_TWINE_LIGHT = "#DCC298" # natural hemp highlight fibers


# ---------------------------------------------------------------------------
# Procedural 3D Rustic Hemp/Twine Collar + Bow
# ---------------------------------------------------------------------------
def _smooth_points(pts, closed=True, iters=2, lam=0.35):
    pts = [p.copy() for p in pts]
    n = len(pts)
    for _ in range(iters):
        nxt = []
        for i in range(n):
            if not closed and (i == 0 or i == n - 1):
                nxt.append(pts[i].copy())
                continue
            p_prev = pts[(i - 1) % n]
            p_next = pts[(i + 1) % n]
            nxt.append(pts[i].lerp(0.5 * (p_prev + p_next), lam))
        pts = nxt
    return pts


def _add_tube_to_bmesh(
    bm,
    uv_layer,
    prop_layer,
    pts,
    radii_xy,
    closed=False,
    segs=10,
    twist_cycles=0.0,
    twist_amp=0.0,
    uv_box=(0.02, 0.98, 0.02, 0.30),
    strand_scale=10.0,
    part_id=0.2,
    ref_up=Vector((0.0, 0.0, 1.0)),
):
    """Sweep a smooth tube along `pts` with parallel-transport frames, UVs, and PropData."""
    n = len(pts)
    tangents = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tangents.append(t.normalized() if t.length > 1e-6 else Vector((1.0, 0.0, 0.0)))

    # Parallel-transport frames so tubes never flip.
    normals, binormals = [], []
    t0 = tangents[0]
    n0 = ref_up - t0 * ref_up.dot(t0)
    if n0.length < 1e-4:
        alt = Vector((1.0, 0.0, 0.0))
        n0 = alt - t0 * alt.dot(t0)
    n0.normalize()
    b0 = t0.cross(n0).normalized()
    normals.append(n0)
    binormals.append(b0)
    for i in range(1, n):
        ti = tangents[i]
        ni = normals[-1] - ti * normals[-1].dot(ti)
        if ni.length < 1e-4:
            ni = binormals[-1] - ti * binormals[-1].dot(ti)
        ni.normalize()
        bi = ti.cross(ni).normalized()
        normals.append(ni)
        binormals.append(bi)

    if closed:
        # Remove seam twist mismatch on closed loops.
        ang_err = math.atan2(normals[-1].dot(binormals[0]), normals[-1].dot(normals[0]))
        for i in range(n):
            a = -ang_err * (i / float(n))
            ca, sa = math.cos(a), math.sin(a)
            ni = normals[i] * ca + binormals[i] * sa
            bi = -normals[i] * sa + binormals[i] * ca
            normals[i], binormals[i] = ni, bi

    rings = []
    for i in range(n):
        u_frac = i / float(n if closed else max(n - 1, 1))
        rx, ry = radii_xy[i]
        ring = []
        for j in range(segs):
            phi = 2.0 * math.pi * j / segs
            mod = 1.0 + twist_amp * math.cos(2.0 * phi + 2.0 * math.pi * twist_cycles * u_frac)
            offset = normals[i] * (rx * mod * math.cos(phi)) + binormals[i] * (ry * mod * math.sin(phi))
            ring.append(bm.verts.new(pts[i] + offset))
        rings.append(ring)

    u0, u1, v0, v1 = uv_box
    ring_count = n if closed else n - 1
    for i in range(ring_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        uf0 = i / float(ring_count)
        uf1 = (i + 1) / float(ring_count)
        su0 = u0 + uf0 * (u1 - u0)
        su1 = u0 + uf1 * (u1 - u0)
        for j in range(segs):
            jn = (j + 1) % segs
            vf0 = j / float(segs)
            vf1 = (j + 1) / float(segs)
            sv0 = v0 + vf0 * (v1 - v0)
            sv1 = v0 + vf1 * (v1 - v0)
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.smooth = True
            uvs = [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)]
            pds = [
                (uf0 * strand_scale, vf0, part_id, 1.0),
                (uf1 * strand_scale, vf0, part_id, 1.0),
                (uf1 * strand_scale, vf1, part_id, 1.0),
                (uf0 * strand_scale, vf1, part_id, 1.0),
            ]
            for loop, uv, pd in zip(f.loops, uvs, pds):
                loop[uv_layer].uv = uv
                loop[prop_layer] = pd

    if not closed:
        # Close both ends cleanly with center fan verts (manifold solid) and disk UVs.
        v_mid = 0.5 * (v0 + v1)
        ru = 0.025 * (u1 - u0)
        rv = 0.28 * (v1 - v0)
        for end_idx, flip, u_center in ((0, True, u0 + ru), (n - 1, False, u1 - ru)):
            c_vert = bm.verts.new(pts[end_idx])
            ring = rings[end_idx]
            pd_u = 0.0 if flip else strand_scale
            for j in range(segs):
                jn = (j + 1) % segs
                a0 = 2.0 * math.pi * j / segs
                a1 = 2.0 * math.pi * jn / segs
                uv_c = (u_center, v_mid)
                uv_0 = (u_center + ru * math.cos(a0), v_mid + rv * math.sin(a0))
                uv_1 = (u_center + ru * math.cos(a1), v_mid + rv * math.sin(a1))
                if flip:
                    verts, cap_uvs = (c_vert, ring[jn], ring[j]), (uv_c, uv_1, uv_0)
                else:
                    verts, cap_uvs = (c_vert, ring[j], ring[jn]), (uv_c, uv_0, uv_1)
                f = bm.faces.new(verts)
                f.smooth = True
                for loop, uv in zip(f.loops, cap_uvs):
                    loop[uv_layer].uv = uv
                    loop[prop_layer] = (pd_u, 0.5, part_id, 1.0)


def build_twine_bow_prop(body_bvh):
    """Build rustic hemp/twine collar cord + under-neck bow as a single mesh object."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    prop_layer = bm.loops.layers.float_color.new("PropData")

    # 1. Snug neck collar cord wrapping around the oblique neck crease.
    #    Plane center (0, -0.15, 0.56), normal (0, -0.82, 0.57) keeps clear of ears & legs.
    c_plane = Vector((0.0, -0.15, 0.56))
    n_plane = Vector((0.0, -0.82, 0.57)).normalized()
    u_ax = Vector((1.0, 0.0, 0.0))
    v_ax = u_ax.cross(n_plane).normalized()

    n_collar = 56
    r_cord = 0.0130
    embed_cord = 0.0038  # 3.8 mm embedded into body -> 0 floating islands & 0 poke-through
    raw_surf = []
    for i in range(n_collar):
        ang = 2.0 * math.pi * i / n_collar
        d = (u_ax * math.cos(ang) + v_ax * math.sin(ang)).normalized()
        hit = body_bvh.ray_cast(c_plane + d * 1.2, -d, 1.6)
        if hit[0] is not None:
            raw_surf.append(hit[0].copy())
        else:
            raw_surf.append(c_plane + d * 0.25)

    smooth_surf = _smooth_points(raw_surf, closed=True, iters=3, lam=0.4)
    collar_pts = []
    for p in smooth_surf:
        loc, nrm, _idx, _dist = body_bvh.find_nearest(p)
        collar_pts.append(loc + nrm.normalized() * (r_cord - embed_cord))
    collar_pts = _smooth_points(collar_pts, closed=True, iters=1, lam=0.25)

    _add_tube_to_bmesh(
        bm, uv_layer, prop_layer, collar_pts,
        [(r_cord, r_cord)] * n_collar,
        closed=True, segs=10, twist_cycles=18.0, twist_amp=0.13,
        uv_box=(0.02, 0.98, 0.02, 0.28), strand_scale=18.0, part_id=0.20,
        ref_up=n_plane,
    )

    # 2. Front under-neck knot (sits right on the front crease deg=90, embedded ~4.5 mm).
    front_hit = body_bvh.ray_cast(c_plane + v_ax * 1.2, -v_ax, 1.6)
    knot_surf = front_hit[0]
    knot_nrm = front_hit[1].normalized()
    # Slightly forward-down so bow is super readable in Front, 3/4, and Bottom views.
    knot_center = knot_surf + knot_nrm * 0.012 + Vector((0.0, -0.006, -0.004))

    knot_pts = []
    knot_radii = []
    n_k = 14
    for i in range(n_k):
        t = i / float(n_k - 1)
        x = (t - 0.5) * 0.036
        bulge = math.sin(t * math.pi)
        p = knot_center + Vector((x, -0.003 * bulge, 0.0))
        knot_pts.append(p)
        r = 0.0145 + 0.0055 * bulge
        knot_radii.append((r * 0.95, r * 1.08))
    _add_tube_to_bmesh(
        bm, uv_layer, prop_layer, knot_pts, knot_radii,
        closed=False, segs=12, twist_cycles=3.5, twist_amp=0.10,
        uv_box=(0.02, 0.98, 0.31, 0.47), strand_scale=4.0, part_id=0.50,
        ref_up=Vector((0.0, 0.0, 1.0)),
    )

    # 3. Two symmetrical rustic hemp bow loops (L & R) anchored deep inside knot.
    for side, uv_box in ((1.0, (0.02, 0.48, 0.50, 0.73)), (-1.0, (0.52, 0.98, 0.50, 0.73))):
        n_lp = 26
        lp_pts, lp_rad = [], []
        for i in range(n_lp):
            t = i / float(n_lp - 1)
            th = t * math.pi  # 0 -> pi teardrop loop
            s = math.sin(th)
            # Sweeps outward +/-X, gently curves back along neck/chest, slight cute droop
            x = side * (0.006 + 0.092 * (s ** 0.85))
            y_off = -0.018 * s + 0.032 * (s ** 2)
            z_off = 0.030 * math.sin(2.0 * th) - 0.014 * (s ** 1.3)
            raw_p = knot_center + Vector((x, y_off, z_off))
            # Enforce clearance from body outside the knot core so 0 poke-through in animation
            if s > 0.25:
                loc, nrm, _idx, dist = body_bvh.find_nearest(raw_p)
                signed = (raw_p - loc).dot(nrm)
                min_clear = 0.019
                if signed < min_clear:
                    raw_p = raw_p + nrm.normalized() * (min_clear - signed)
            lp_pts.append(raw_p)
            r_base = 0.0105 + 0.0040 * s
            lp_rad.append((r_base * 0.92, r_base * 1.18))
        lp_pts = _smooth_points(lp_pts, closed=False, iters=1, lam=0.25)
        _add_tube_to_bmesh(
            bm, uv_layer, prop_layer, lp_pts, lp_rad,
            closed=False, segs=10, twist_cycles=6.5, twist_amp=0.12,
            uv_box=uv_box, strand_scale=7.0, part_id=0.75,
            ref_up=Vector((0.0, 0.0, 1.0)),
        )

    # 4. Two dangling rustic twine tails draping over the warm cream upper chest.
    tail_specs = [
        (1.0, 0.098, 0.048, (0.02, 0.48, 0.76, 0.98)),   # Left tail (slightly longer)
        (-1.0, 0.088, 0.042, (0.52, 0.98, 0.76, 0.98)),  # Right tail (subtle handmade asymmetry)
    ]
    for side, length, spread, uv_box in tail_specs:
        n_tl = 16
        tl_pts, tl_rad = [], []
        for i in range(n_tl):
            t = i / float(n_tl - 1)
            x = side * (0.008 + spread * (t ** 1.15) + 0.006 * math.sin(t * math.pi))
            z = knot_center.z - 0.004 - length * t
            # Follow chest contour cleanly
            y_guess = knot_center.y + 0.060 * (t ** 1.2) - 0.008 * math.sin(t * math.pi)
            raw_p = Vector((x, y_guess, z))
            if t > 0.12:
                loc, nrm, _idx, _dist = body_bvh.find_nearest(raw_p)
                signed = (raw_p - loc).dot(nrm)
                target_clear = 0.017 + 0.005 * t
                raw_p = loc + nrm.normalized() * max(signed, target_clear)
            tl_pts.append(raw_p)
            # Slightly flared rustic tip at the very end
            r = 0.0095 * (1.0 - 0.18 * t) + 0.0018 * (t ** 4)
            tl_rad.append((r, r * 1.05))
        tl_pts = _smooth_points(tl_pts, closed=False, iters=1, lam=0.25)
        _add_tube_to_bmesh(
            bm, uv_layer, prop_layer, tl_pts, tl_rad,
            closed=False, segs=10, twist_cycles=5.0, twist_amp=0.14,
            uv_box=uv_box, strand_scale=5.5, part_id=0.95,
            ref_up=Vector((0.0, -1.0, 0.0)),
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{SPECIES}_TwineBow_Mesh")
    bm.to_mesh(me)
    bm.free()
    me.update()

    bow_ob = bpy.data.objects.new(f"{SPECIES}_TwineBow", me)
    bpy.context.collection.objects.link(bow_ob)
    return bow_ob


# ---------------------------------------------------------------------------
# Color Attributes (Base Pig + Prop)
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts, base_poly_count):
    me = ob.data
    old = me.color_attributes.get("PartMask")
    if old is None:
        raise RuntimeError("NormalPig mesh missing PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))]

    def fresh(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    a_base, a_mask, a_isl = fresh("PartBase"), fresh("PartMask"), fresh("IslandMask")

    snout_v = parts["snout"]["verts"]
    ear_l, ear_r = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]
    coat, tail_c, twine_c = L(COL_COAT)[:3], L(COL_TAIL)[:3], L(COL_TWINE_BASE)[:3]

    for pi, poly in enumerate(me.polygons):
        if pi >= base_poly_count:
            # Rustic hemp/twine bow prop: PartMask.A = 0.0 signals prop in lookdev shader
            base = (*twine_c, 0.88)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        else:
            v0, l0 = poly.vertices[0], poly.loop_start
            om = orig_mask[l0]
            if v0 in eye_v:
                base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
            elif v0 in hoof_v:
                base, mask, isl = (*L(COL_HOOF)[:3], 0.36), (0, 0, 0, 1), (0, 0, 0, 0)
            elif v0 in snout_v:
                if om[1] > 0.5:
                    base, mask = (*L(COL_SNOUT)[:3], 0.48), (0, 1, 0, 1)
                else:
                    base, mask = (*L(COL_NOSTRIL)[:3], 0.64), (0, 0, 0, 1)
                isl = (0, 0, 0, 0)
            elif v0 in ear_l or v0 in ear_r:
                inner = om[2] > 0.5
                base = (*coat, 0.62)
                mask = (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
                isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
            elif v0 in tail_v:
                base, mask, isl = (*tail_c, 0.60), (1, 0, 0, 1), (0, 0, 0, 1)
            else:
                base, mask, isl = (*coat, 0.62), (1, 0, 0, 1), (1, 0, 0, 0)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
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


def _math(nodes, links, op, a, b=None, loc=(0, 0), clamp=False):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    if hasattr(a, "bl_idname"):
        links.new(a, n.inputs[0])
    else:
        n.inputs[0].default_value = a
    if b is not None:
        if hasattr(b, "bl_idname"):
            links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
    return n.outputs["Value"]


def ellipsoid(nodes, links, pos, center, radii, edge_in=0.65, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def build_material():
    mat = bpy.data.materials.new(f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (2800, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (3150, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1900, 0)
    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1600, 740)
    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1600, 480)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1380, 480)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])
    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1600, 220)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1380, 220)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])
    body = sep_isl.outputs["Red"]
    is_pig = attr_mask.outputs["Alpha"]  # 1.0 on pig, 0.0 on twine prop

    attr_prop = nodes.new("ShaderNodeAttribute")
    attr_prop.attribute_name = "PropData"
    attr_prop.location = (-1600, -560)
    sep_prop = nodes.new("ShaderNodeSeparateColor")
    sep_prop.location = (-1380, -560)
    links.new(attr_prop.outputs["Color"], sep_prop.inputs["Color"])

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1600, -140)
    links.new(tc.outputs["Object"], sep_xyz.inputs["Vector"])
    abs_x = _math(nodes, links, "ABSOLUTE", sep_xyz.outputs["X"], None, (-1380, -80))
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1160, -80)
    links.new(abs_x, sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    # --- Coat: warm cinnamon-toast base with subtle baked-crust dorsal gradient ---
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 7.5
    nz.inputs["Detail"].default_value = 4.0
    nz.location = (-920, 860)
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    toast_z = _smooth(nodes, links, sep_xyz.outputs["Z"], 0.56, 0.90, 0.0, 0.52, (-920, 620))
    toast_n = _smooth(nodes, links, nz.outputs["Fac"], 0.28, 0.72, 0.65, 1.0, (-700, 820))
    toast_fac = pc.mul_math(nodes, links, toast_z, toast_n, (-480, 740))
    toast_fac = pc.mul_math(nodes, links, toast_fac, sep_mask.outputs["Red"], (-280, 740))
    col = pc.mix_rgba(nodes, links, toast_fac, attr_base.outputs["Color"], L(COL_TOAST_DARK), (-60, 700))

    # --- Cinnamon-sugar fine speckles on upper back/head ---
    vor_c = nodes.new("ShaderNodeTexVoronoi")
    vor_c.inputs["Scale"].default_value = 52.0
    vor_c.location = (-920, 360)
    links.new(tc.outputs["Object"], vor_c.inputs["Vector"])
    cinn_dots = _smooth(nodes, links, vor_c.outputs["Distance"], 0.08, 0.22, 0.55, 0.0, (-680, 360))
    upper_mask = _smooth(nodes, links, sep_xyz.outputs["Z"], 0.52, 0.74, 0.0, 1.0, (-680, 180))
    cinn_dots = pc.mul_math(nodes, links, cinn_dots, upper_mask, (-460, 340))
    cinn_dots = pc.mul_math(nodes, links, cinn_dots, body, (-260, 340))
    col = pc.mix_rgba(nodes, links, cinn_dots, col, L(COL_CINN_SPECK), (180, 660))

    vor_s = nodes.new("ShaderNodeTexVoronoi")
    vor_s.inputs["Scale"].default_value = 64.0
    vor_s.location = (-920, 40)
    links.new(tc.outputs["Object"], vor_s.inputs["Vector"])
    sug_dots = _smooth(nodes, links, vor_s.outputs["Distance"], 0.06, 0.16, 0.35, 0.0, (-680, 40))
    sug_dots = pc.mul_math(nodes, links, sug_dots, upper_mask, (-460, 40))
    sug_dots = pc.mul_math(nodes, links, sug_dots, body, (-260, 40))
    col = pc.mix_rgba(nodes, links, sug_dots, col, L(COL_SUGAR_SPECK), (420, 640))

    # --- Warm cream belly (#F7E8D0) across underside + front chest (Front/Bottom views) ---
    belly_under = ellipsoid(nodes, links, sym_v, (0.0, 0.12, 0.22), (0.24, 0.44, 0.19), 0.52, 1.0, 1.0, (-700, -280))
    belly_chest = ellipsoid(nodes, links, sym_v, (0.0, -0.22, 0.31), (0.20, 0.19, 0.16), 0.50, 1.0, 1.0, (-700, -480))
    belly = pc.max_math(nodes, links, belly_under, belly_chest, (-120, -340))
    belly = pc.mul_math(nodes, links, belly, body, (100, -340))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (680, 600))

    # --- Rosy cheeks & soft toasted-peach inner ears ---
    cheek = ellipsoid(nodes, links, sym_v, (0.208, -0.445, 0.565), (0.085, 0.085, 0.070), 0.12, 1.0, 0.78, (-120, -680))
    cheek = pc.mul_math(nodes, links, cheek, body, (560, -680))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (940, 560))
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (1200, 520))

    # --- Rustic braided hemp/twine shader for bow prop ---
    # Diagonal 2-ply twist wave from PropData (R = strand U, G = wrap V)
    u_ply = _math(nodes, links, "MULTIPLY", sep_prop.outputs["Red"], 6.28318, (-1100, -780))
    v_ply = _math(nodes, links, "MULTIPLY", sep_prop.outputs["Green"], 12.56637, (-1100, -920))
    phase = _math(nodes, links, "ADD", u_ply, v_ply, (-880, -840))
    wave = _math(nodes, links, "SINE", phase, None, (-660, -840))
    ply_fac = _smooth(nodes, links, wave, -0.9, 0.9, 0.0, 1.0, (-440, -840))

    # Fine hemp fiber streaks
    fib_vec = nodes.new("ShaderNodeCombineXYZ")
    fib_vec.location = (-1100, -1080)
    links.new(sep_prop.outputs["Red"], fib_vec.inputs["X"])
    v_str = _math(nodes, links, "MULTIPLY", sep_prop.outputs["Green"], 6.0, (-1300, -1080))
    links.new(v_str, fib_vec.inputs["Y"])
    fib_n = nodes.new("ShaderNodeTexNoise")
    fib_n.inputs["Scale"].default_value = 9.0
    fib_n.inputs["Detail"].default_value = 6.0
    fib_n.inputs["Roughness"].default_value = 0.65
    fib_n.location = (-880, -1080)
    links.new(fib_vec.outputs["Vector"], fib_n.inputs["Vector"])

    twine_col = pc.mix_rgba(nodes, links, ply_fac, L(COL_TWINE_DARK), L(COL_TWINE_BASE), (-200, -880))
    hi_fac = _smooth(nodes, links, fib_n.outputs["Fac"], 0.45, 0.78, 0.0, 0.65, (-200, -1080))
    twine_col = pc.mix_rgba(nodes, links, hi_fac, twine_col, L(COL_TWINE_LIGHT), (80, -920))

    # Combine pig coat and twine bow via is_pig (PartMask.A)
    final_col = pc.mix_rgba(nodes, links, is_pig, twine_col, col, (1650, 440))
    links.new(final_col, bsdf.inputs["Base Color"])

    # --- Roughness (soft baked plush on coat, matte fibrous hemp on twine) ---
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 28.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1500, -560)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.03
    rmap.inputs["To Max"].default_value = 0.03
    rmap.location = (1720, -560)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (1940, -560), clamp=False)
    pig_r = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], rmul, (2160, -520), clamp=True)
    twine_r = _smooth(nodes, links, ply_fac, 0.0, 1.0, 0.94, 0.84, (1940, -780))
    final_r = nodes.new("ShaderNodeMix")
    final_r.data_type = "FLOAT"
    final_r.location = (2420, -520)
    links.new(is_pig, final_r.inputs["Factor"])
    links.new(twine_r, final_r.inputs["A"])
    links.new(pig_r, final_r.inputs["B"])
    links.new(final_r.outputs["Result"], bsdf.inputs["Roughness"])

    # --- Subtle fibrous bump on twine bow (0 on pig coat) ---
    is_prop = _math(nodes, links, "SUBTRACT", 1.0, is_pig, (1650, -920), clamp=True)
    bump_h = _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", ply_fac, 0.7, (1420, -1040)),
                   _math(nodes, links, "MULTIPLY", fib_n.outputs["Fac"], 0.3, (1420, -1180)), (1650, -1080))
    bump_str = pc.mul_math(nodes, links, is_prop, 0.35, (1900, -960))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0025
    bump.location = (2240, -960)
    links.new(bump_str, bump.inputs["Strength"])
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        sub_w = pc.mul_math(nodes, links, is_pig, 0.05, (2420, -240))
        links.new(sub_w, bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.014
    return mat


# ---------------------------------------------------------------------------
# Main Build
# ---------------------------------------------------------------------------
def build():
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])

    # Ensure base pig has PropData attribute (0,0,0,0) before joining so attributes align cleanly.
    if "PropData" in ob.data.color_attributes:
        ob.data.color_attributes.remove(ob.data.color_attributes["PropData"])
    base_pd = ob.data.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")
    base_pd.data.foreach_set("color", [0.0] * (4 * len(base_pd.data)))

    base_poly_count = len(ob.data.polygons)
    body_verts = set(parts["body"]["verts"])

    # Build, weight (TORSO_BONES kNN, 0 Root weights), UV-pack, and join twine bow prop.
    bow_ob = build_twine_bow_prop(body_bvh)
    pc.transfer_knn_weights(
        bow_ob, ob, body_verts,
        allowed_bones=pc.TORSO_BONES, k=10, power=2.0, max_inf=4, fallback_bone="Chest",
    )
    uv_boxes = pc.pack_props_uv_atlas(ob, [bow_ob])
    pc.join_props_and_normalize_weights(ob, [bow_ob], limit=4)

    paint_color_attributes(ob, parts, base_poly_count)
    mat = build_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    prop_poly_indices = list(range(base_poly_count, len(ob.data.polygons)))
    info = {
        "ok": True,
        "saved": OUT_BLEND,
        "mesh": ob.name,
        "armature": arm.name,
        "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "prop_polys": len(prop_poly_indices),
        "uv_boxes": uv_boxes,
        "materials": [m.name for m in ob.data.materials],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "actions": sorted(a.name for a in bpy.data.actions),
    }
    print("@@BUILD@@" + json.dumps(info))
    return ob, arm, body_verts, prop_poly_indices


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-poke", action="store_true")
    ap.add_argument("--preview", default=None)
    args = ap.parse_args(argv)
    ob, arm, body_verts, prop_poly_indices = build()
    if args.check_poke:
        res = pc.check_pose_clearance(
            ob, arm, body_verts, prop_poly_indices,
            bbox_filter=((-0.36, 0.36), (-0.42, 0.14), (0.16, 0.90)),
        )
        print("@@POKE@@" + json.dumps(res))
        if not res["pass"]:
            raise RuntimeError(f"Pose poke check failed: {res}")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
