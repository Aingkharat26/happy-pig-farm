"""Build Ninja Shadow Pig (P018 / หมูนินจาเงา) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 base body proportions, 24-bone armature (`NinjaShadowPig_Armature`),
skin weights, hoof soles at exact minZ = 0.0000, and 3 looping 30fps actions
(`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Matches Concept Sheet `04_Epic_Pig_Options.png` Panel D (Ninja Shadow):
  - Matte ninja stealth dark navy-black coat (#1E273B, Roughness ~0.70-0.76),
    glossy dark navy-black hooves (Roughness ~0.14), glossy dark eyes (Roughness ~0.06).
  - 3D Crimson Ninja Headband + Back Knot + Twin Undulating Swallowtail Ribbons
    (100% weighted to `Head` bone, zero clipping with forehead/ears/back across all clips).
  - 3D 4-Point Metallic Gold Shuriken with beveled diamond blades & recessed center hole
    mounted flush on BOTH flanks (+X and -X; rigid torso flank weights).
  - 3D Cream Layered Cloth Ankle Wraps / Bandages on ALL 4 legs (`FL`, `FR`, `BL`, `BR`)
    with sculpted overlapping bandage strips & isolated per-leg kNN weight transfer
    (zero cross-leg contamination, zero poke-through across all clips).

Single unified skinned mesh (`NinjaShadowPig_Mesh`, < 19,500 tris, 1 material,
single non-overlapping 2K UV atlas: base pig in U in [0.01, 0.78], props in U in [0.80, 0.99]).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_ninja_shadow_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_ninja_shadow_pig.py -- --preview-render preview.png --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "NinjaShadowPig")
OUT_BLEND = os.path.join(OUT_DIR, "NinjaShadowPig.blend")


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def c(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def classify_islands(ob):
    """Classify the 11 connected anatomical islands of the unified P001 mesh."""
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
    parts["hooves"] = set().union(*(d["verts"] for d in hoof_isls))
    parts["hoof_islands"] = hoof_isls
    others = [d for d in others if d not in hoof_isls]

    tail_isl = max([d for d in others if d["center"].y > all_max.y - 0.18 * D and abs(d["center"].x) < 0.15 * W], key=lambda d: d["max"].y)
    parts["tail"] = tail_isl
    others.remove(tail_isl)

    snout_isl = min([d for d in others if d["min"].y < all_min.y + 0.08 * D and abs(d["center"].x) < 0.12 * W], key=lambda d: d["min"].y)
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


def build_subset_bvh(ob, keep_verts, face_filter=None):
    """Build a BVHTree containing only faces whose vertices belong to keep_verts (and optional face_filter)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    drop_faces = []
    for f in bm.faces:
        if not all(v.index in keep_verts for v in f.verts):
            drop_faces.append(f)
        elif face_filter is not None and not face_filter(f):
            drop_faces.append(f)
    if drop_faces:
        bmesh.ops.delete(bm, geom=drop_faces, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def build_filtered_weight_kdtree(ob, vert_indices, allowed_bones, fallback_bone):
    """Build a KDTree over specified mesh vertices with bone weights strictly clamped to allowed_bones."""
    me = ob.data
    vg_names = {g.index: g.name for g in ob.vertex_groups}
    v_list = sorted(vert_indices)
    kd = KDTree(len(v_list))
    weights_table = []
    for i, vi in enumerate(v_list):
        v = me.vertices[vi]
        kd.insert(v.co, i)
        wmap = {}
        for g in v.groups:
            bname = vg_names[g.group]
            if bname in allowed_bones and g.weight > 1e-4:
                wmap[bname] = g.weight
        tot = sum(wmap.values())
        if tot > 1e-6:
            wmap = {k: val / tot for k, val in wmap.items()}
        else:
            wmap = {fallback_bone: 1.0}
        weights_table.append(wmap)
    kd.balance()
    return kd, weights_table


def sample_knn_weights(kd, weights_table, pt, k=8, power=2.0, max_inf=4, fallback_bone="Spine"):
    """Inverse-distance weighted kNN bone weight interpolation."""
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


def remap_body_uvs(ob, u_min=0.01, u_max=0.78, v_min=0.01, v_max=0.99):
    """Affinely remap existing NormalPig_Mesh UVs into [u_min, u_max] x [v_min, v_max]."""
    me = ob.data
    uv_layer = me.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("Source mesh missing active UV layer")
    du = u_max - u_min
    dv = v_max - v_min
    for loop_uv in uv_layer.data:
        u, v = loop_uv.uv.x, loop_uv.uv.y
        loop_uv.uv.x = u_min + u * du
        loop_uv.uv.y = v_min + v * dv
    me.update()


def paint_body_color_attributes(ob, parts):
    """Paint Face-Corner Color Attributes on base body (Ninja Shadow matte stealth navy-black palette)."""
    me = ob.data
    snout_v = parts["snout"]["verts"]
    ear_l_v = parts["ear_l"]["verts"]
    ear_r_v = parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]

    old_mask_attr = me.color_attributes.get("PartMask")
    if old_mask_attr is None:
        raise RuntimeError("Source P001 mesh missing PartMask color attribute")
    orig_mask_data = [tuple(old_mask_attr.data[i].color) for i in range(len(old_mask_attr.data))]

    for attr in list(me.color_attributes):
        me.color_attributes.remove(attr)

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    # Panel D: Ninja Shadow palette (linear RGBA where A = base roughness)
    col_coat = srgb_to_linear("#1A2336")[:3]        # Deep matte obsidian-navy stealth coat (readable form!)
    col_ear_in = srgb_to_linear("#111726")[:3]      # Darker navy inner ear hollow
    col_snout = srgb_to_linear("#1D283E")[:3]       # Slightly satin dark navy snout
    col_nostril = srgb_to_linear("#0B101B")[:3]     # Deep obsidian nostrils
    col_eye = srgb_to_linear("#0F0C0D")[:3]         # Glossy dark button eyes
    col_hoof = srgb_to_linear("#12192A")[:3]        # Glossy dark navy-black hooves

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.07)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.14)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.58)
                mask = (0.0, 1.0, 0.0, 1.0)
            else:
                base = (*col_nostril, 0.78)
                mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*(col_ear_in if is_inner else col_coat), 0.76 if is_inner else 0.72)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 1.0, 0.0, 0.0)
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*(col_ear_in if is_inner else col_coat), 0.76 if is_inner else 0.72)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 0.0, 1.0, 0.0)
        elif v0 in tail_v:
            base = (*col_coat, 0.72)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 1.0)
        else:
            base = (*col_coat, 0.72)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (1.0, 0.0, 0.0, 0.0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            # PropData: R = prop_id/flags (0=body), G = crease/shade, B = metallic, A = fabric_micro
            attr_prop.data[li].color = (0.0, 0.0, 0.0, 0.0)

    me.update()


# =============================================================================
# 3D PROP 1: CRIMSON NINJA HEADBAND + KNOT + TWIN FLUTTERING SWALLOWTAIL RIBBONS
# =============================================================================
def _headband_z_center(deg):
    """Smooth symmetric Z centerline of the crimson headband around the head.

    deg = 0    -> center forehead (-Y): right above eyes (eyes top = 0.749) -> zc = 0.802
    deg = +-85 -> sides tucked cleanly below ear root -> zc = 0.766
    deg = 180  -> center-back of cranium (+Y): high above neck saddle (0.796) & torso back (0.817) -> zc = 0.874
    """
    a = abs(((deg + 180.0) % 360.0) - 180.0)
    if a <= 85.0:
        t = a / 85.0
        s = 0.5 * (1.0 - math.cos(math.pi * t))
        return 0.802 - 0.036 * s
    else:
        t = (a - 85.0) / 95.0
        s = 0.5 * (1.0 - math.cos(math.pi * t))
        return 0.766 + 0.108 * s


def _headband_half_height(deg):
    """Band half-height: bold 35mm (70mm tall) on forehead, sleek 21mm under ears & 22mm at back knot."""
    a = abs(((deg + 180.0) % 360.0) - 180.0)
    if a <= 85.0:
        t = a / 85.0
        s = 0.5 * (1.0 - math.cos(math.pi * t))
        return 0.035 - 0.014 * s
    else:
        t = (a - 85.0) / 95.0
        s = 0.5 * (1.0 - math.cos(math.pi * t))
        return 0.021 + 0.002 * s


def create_ninja_headband_object(col, head_bvh, ear_bvh):
    """Build manifold 3D Crimson Ninja Headband + Sculpted Back Knot + Twin Fluttering Ribbons.

    100% weighted to bone `Head`.
    UV atlas zones (all non-overlapping, >= 20px margin):
      - Headband Outer Wall:  U in [0.808, 0.896], V in [0.680, 0.988]
      - Headband Inner/Rims:  U in [0.908, 0.988], V in [0.680, 0.988]
      - Back Knot:            U in [0.808, 0.858], V in [0.580, 0.664]
      - Upper Ribbon Tail:    U in [0.868, 0.924], V in [0.500, 0.664]
      - Lower Ribbon Tail:    U in [0.934, 0.988], V in [0.500, 0.664]
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vert_meta = {}  # bm_vert -> (crease_shade, fabric_flag)

    # -------------------------------------------------------------------------
    # A. Headband Ring wrapped snugly around skull (head_bvh only, clear of ears!)
    # -------------------------------------------------------------------------
    n_u = 56
    # Cross-section profile around band height v in [-1..+1] (outer face + rolled edges + inner wall)
    # 7 outer profile samples for subtle cloth folds + 2 rolled rims + 3 inner wall samples = 12 ring verts
    # (v_frac, radial_offset_m, crease_shade, is_outer)
    prof_spec = [
        (-1.00, 0.0125, 0.42, True),   # 0: bottom outer rolled edge (generous animation ease!)
        (-0.68, 0.0180, 0.08, True),   # 1: lower cloth ridge
        (-0.32, 0.0162, 0.52, True),   # 2: lower fabric fold crease
        (0.00,  0.0188, 0.00, True),   # 3: center cloth crest
        (+0.34, 0.0165, 0.48, True),   # 4: upper fabric fold crease
        (+0.68, 0.0180, 0.08, True),   # 5: upper cloth ridge
        (+1.00, 0.0125, 0.42, True),   # 6: top outer rolled edge
        (+0.94, -0.0040, 0.70, False), # 7: top inner tuck (solid QA contact into skull!)
        (+0.45, -0.0050, 0.75, False), # 8: inner upper wall
        (-0.45, -0.0050, 0.75, False), # 9: inner lower wall
        (-0.94, -0.0040, 0.70, False), # 10: bottom inner tuck (solid QA contact into skull!)
    ]
    m_prof = len(prof_spec)

    # Project centerline & surface rings onto head_bvh (head vertices only: y < -0.02 or z > 0.815)
    head_origin_y = -0.295
    band_pts = [[None] * m_prof for _ in range(n_u)]

    for i in range(n_u):
        # Start seam at center-back (deg = 180) so it hides cleanly behind the knot!
        deg = 180.0 + (360.0 * i / n_u)
        rad = math.radians(deg)
        # Direction: deg=0 -> front (0, -1, 0), deg=90 -> left (+1, 0, 0), deg=180 -> back (0, +1, 0)
        d_horiz = Vector((math.sin(rad), -math.cos(rad), 0.0)).normalized()

        zc = _headband_z_center(deg)
        hh = _headband_half_height(deg)

        # Gentle organic cloth fold wave along circumference
        wave = 0.0012 * math.sin(rad * 3.0)

        # Extra animation clearance on the back-of-head & side-ear zones where skull has slight Neck/Ear weights
        a_sym = abs(((deg + 180.0) % 360.0) - 180.0)
        back_ease = 0.0105 * (max(0.0, (a_sym - 55.0) / 125.0) ** 1.05)
        # Near ear sockets (a_sym in [70..120]), keep inner wall flush (+0.001m) so hidden ear-root verts inside skull never intersect!
        ear_zone = math.exp(-(((a_sym - 95.0) / 22.0) ** 2))

        for p_idx, (vf, r_off, _cr, _is_out) in enumerate(prof_spec):
            z_sample = zc + vf * hh
            ray_center = Vector((0.0, head_origin_y, z_sample))
            ray_start = ray_center + d_horiz * 0.65
            loc, nrm, _, _ = head_bvh.ray_cast(ray_start, -d_horiz, 0.65)
            if loc is None:
                loc, nrm, _, _ = head_bvh.find_nearest(ray_center + d_horiz * 0.25)
            # Use smooth horizontal-blended outward normal so the band never pinches at high curvature
            n_out = (nrm.normalized() * 0.55 + d_horiz * 0.45).normalized()

            if _is_out:
                eff_off = r_off + back_ease + (wave if abs(vf) < 0.8 else 0.0)
            else:
                eff_off = r_off + 0.0065 * ear_zone
            pt = loc + n_out * eff_off

            # Slide cleanly below ear root if any vertex comes within 10 mm of the ear island (both inner & outer!)
            eloc, enrm, _, edist = ear_bvh.find_nearest(pt)
            if eloc is not None and edist < 0.014:
                to_pt = pt - eloc
                signed_e = to_pt.dot(enrm)
                if signed_e < 0.010:
                    drop = min(0.026, (0.010 - signed_e) * 1.35)
                    pt = pt - Vector((0.0, 0.0, drop))
                    hloc, hnrm, _, _ = head_bvh.find_nearest(pt)
                    if hloc is not None:
                        hn = (hnrm.normalized() * 0.55 + d_horiz * 0.45).normalized()
                        pt = hloc + hn * eff_off

            band_pts[i][p_idx] = pt

    # Light circumferential smoothing (2 passes) so band silhouette is silky smooth!
    for _ in range(2):
        new_pts = [[band_pts[i][p].copy() for p in range(m_prof)] for i in range(n_u)]
        for i in range(n_u):
            im = (i - 1) % n_u
            ip = (i + 1) % n_u
            for p in range(m_prof):
                new_pts[i][p] = 0.52 * band_pts[i][p] + 0.24 * (band_pts[im][p] + band_pts[ip][p])
        band_pts = new_pts

    # Create headband bmesh verts & quad strip faces
    band_v = [[None] * m_prof for _ in range(n_u)]
    for i in range(n_u):
        for p in range(m_prof):
            v = bm.verts.new(band_pts[i][p])
            band_v[i][p] = v
            vert_meta[v] = (prof_spec[p][2], 0.65)

    # Outer UV: p in [0..5] (6 quad bands), Inner/Rim UV: p in [6..10] (5 quad bands)
    out_u0, out_u1 = 0.808, 0.896
    in_u0, in_u1 = 0.908, 0.988
    hb_v0, hb_v1 = 0.680, 0.988

    for i in range(n_u):
        inext = (i + 1) % n_u
        tv0 = hb_v0 + (hb_v1 - hb_v0) * (i / n_u)
        tv1 = hb_v0 + (hb_v1 - hb_v0) * ((i + 1) / n_u)
        for p in range(m_prof):
            pnext = (p + 1) % m_prof
            f = bm.faces.new((band_v[i][p], band_v[inext][p], band_v[inext][pnext], band_v[i][pnext]))
            f.smooth = True
            if p < 6:
                tu0 = out_u0 + (out_u1 - out_u0) * (p / 6.0)
                tu1 = out_u0 + (out_u1 - out_u0) * ((p + 1) / 6.0)
            else:
                q = p - 6
                tu0 = in_u0 + (in_u1 - in_u0) * (q / 5.0)
                tu1 = in_u0 + (in_u1 - in_u0) * ((q + 1) / 5.0)
            for lp, uv_val in zip(f.loops, [(tu0, tv0), (tu0, tv1), (tu1, tv1), (tu1, tv0)]):
                lp[uv_layer].uv = uv_val

    # Anchor point at center-back of headband (i = 0, p = 3)
    knot_anchor = band_pts[0][3].copy()

    # -------------------------------------------------------------------------
    # B. Sculpted Back Cloth Knot (embedded snugly at center-back of headband)
    # -------------------------------------------------------------------------
    knot_center = knot_anchor + Vector((0.0, 0.014, 0.002))

    def add_uv_sphere_part(u_box, v_box, deform_fn, n_s=14, n_r=8, base_crease=0.12):
        u0, u1 = u_box
        v0, v1 = v_box
        rings = []
        for iv in range(1, n_r):
            phi = math.pi * (iv / n_r)
            ring = []
            for iu in range(n_s):
                theta = 2.0 * math.pi * (iu / n_s)
                x = math.sin(phi) * math.cos(theta)
                y = math.sin(phi) * math.sin(theta)
                z = math.cos(phi)
                co, cr = deform_fn(x, y, z, theta, phi)
                v = bm.verts.new(co)
                vert_meta[v] = (cr, 0.65)
                ring.append(v)
            rings.append(ring)
        co_n, cr_n = deform_fn(0.0, 0.0, 1.0, 0.0, 0.0)
        co_s, cr_s = deform_fn(0.0, 0.0, -1.0, 0.0, math.pi)
        vn = bm.verts.new(co_n)
        vs = bm.verts.new(co_s)
        vert_meta[vn] = (cr_n, 0.65)
        vert_meta[vs] = (cr_s, 0.65)

        for r_idx in range(len(rings) - 1):
            r0, r1 = rings[r_idx], rings[r_idx + 1]
            tv0 = v0 + (v1 - v0) * ((r_idx + 1) / n_r)
            tv1 = v0 + (v1 - v0) * ((r_idx + 2) / n_r)
            for iu in range(n_s):
                iun = (iu + 1) % n_s
                tu0 = u0 + (u1 - u0) * (iu / n_s)
                tu1 = u0 + (u1 - u0) * ((iu + 1) / n_s)
                f = bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
                f.smooth = True
                for lp, uv_val in zip(f.loops, [(tu0, tv0), (tu0, tv1), (tu1, tv1), (tu1, tv0)]):
                    lp[uv_layer].uv = uv_val

        tv_n = v0 + (v1 - v0) * (1.0 / n_r)
        tv_s = v0 + (v1 - v0) * ((n_r - 1) / n_r)
        for iu in range(n_s):
            iun = (iu + 1) % n_s
            tu0 = u0 + (u1 - u0) * (iu / n_s)
            tu1 = u0 + (u1 - u0) * ((iu + 1) / n_s)
            tu_m = 0.5 * (tu0 + tu1)
            fn = bm.faces.new((vn, rings[0][iu], rings[0][iun]))
            fn.smooth = True
            for lp, uv_val in zip(fn.loops, [(tu_m, v0), (tu0, tv_n), (tu1, tv_n)]):
                lp[uv_layer].uv = uv_val
            fs = bm.faces.new((vs, rings[-1][iun], rings[-1][iu]))
            fs.smooth = True
            for lp, uv_val in zip(fs.loops, [(tu_m, v1), (tu1, tv_s), (tu0, tv_s)]):
                lp[uv_layer].uv = uv_val

    def deform_knot(x, y, z, _th, _ph):
        cinch = 1.0 - 0.14 * math.exp(-((z / 0.45) ** 2))
        px = x * 0.032 * cinch
        py = y * 0.025
        pz = z * 0.029
        cr = 0.45 * math.exp(-((z / 0.35) ** 2))
        return knot_center + Vector((px, py, pz)), cr

    add_uv_sphere_part((0.808, 0.858), (0.580, 0.664), deform_knot, n_s=14, n_r=8)

    # -------------------------------------------------------------------------
    # C. Twin Undulating / Fluttering Crimson Ribbons with Swallowtail V-Notches
    # -------------------------------------------------------------------------
    def add_fluttering_ribbon(u_box, v_box, spine_fn, width_fn, thick_fn, twist_fn, n_len=20):
        """Build a closed manifold thickened cloth ribbon along a 3D spine with swallowtail V-notch tip."""
        u0, u1 = u_box
        v0, v1 = v_box
        # Cross-section loop around ribbon width/thickness (8 verts, closed rounded flat strip):
        # 0: left edge (-1, 0)
        # 1: top-left (-0.55, +0.92)
        # 2: top-center (0, +1.0)
        # 3: top-right (+0.55, +0.92)
        # 4: right edge (+1, 0)
        # 5: bot-right (+0.55, -0.92)
        # 6: bot-center (0, -1.0)
        # 7: bot-left (-0.55, -0.92)
        cs_spec = [
            (-1.00,  0.00, 0.35),
            (-0.55, +0.92, 0.06),
            ( 0.00, +1.00, 0.00),
            (+0.55, +0.92, 0.06),
            (+1.00,  0.00, 0.35),
            (+0.55, -0.92, 0.22),
            ( 0.00, -1.00, 0.28),
            (-0.55, -0.92, 0.22),
        ]
        m_cs = len(cs_spec)

        # Sample centerline points + tangents
        s_vals = [k / n_len for k in range(n_len + 1)]
        centers = [spine_fn(s) for s in s_vals]
        tangents = []
        for k in range(n_len + 1):
            if k == 0:
                t = (centers[1] - centers[0]).normalized()
            elif k == n_len:
                t = (centers[k] - centers[k - 1]).normalized()
            else:
                t = (centers[k + 1] - centers[k - 1]).normalized()
            tangents.append(t)

        # Build rings along spine; at the last 2 rings (s > 0.88), indent center verts backward for swallowtail V-notch!
        rings = []
        for k, s in enumerate(s_vals):
            c = centers[k]
            t = tangents[k]
            # Ribbon wide axis is primarily vertical/tilted so it reads wide from BOTH 3/4 and Side views!
            # Wait: let's check Panel D! In Panel D (3/4 view), the ribbons are broad horizontally/diagonally
            # twisting gracefully as they flutter! So base binormal = global +Z tilted by twist_fn(s).
            ref_up = Vector((0.0, 0.0, 1.0))
            side_x = ref_up.cross(t)
            if side_x.length < 1e-4:
                side_x = Vector((1.0, 0.0, 0.0))
            else:
                side_x.normalize()
            up_z = t.cross(side_x).normalized()

            tw = twist_fn(s)
            # Width axis & thickness normal rotated by twist angle tw
            w_axis = (up_z * math.cos(tw) + side_x * math.sin(tw)).normalized()
            n_axis = (-up_z * math.sin(tw) + side_x * math.cos(tw)).normalized()

            hw = width_fn(s) * 0.5
            ht = thick_fn(s) * 0.5
            # Swallowtail V-notch recession at the tip (s near 1.0)
            notch_fac = max(0.0, (s - 0.85) / 0.15) ** 1.35

            ring = []
            for wx, ny, cr in cs_spec:
                # Center of ribbon (wx=0) pulls back by up to 4.8 cm at tip; edges (|wx|=1) stay full length!
                v_cut = (1.0 - abs(wx)) * notch_fac * 0.048
                pt = c - t * v_cut + w_axis * (wx * hw) + n_axis * (ny * ht)
                v = bm.verts.new(pt)
                vert_meta[v] = (cr + 0.15 * (1.0 - s), 0.65)
                ring.append(v)
            rings.append(ring)

        # Side quad strips (reserve bottom/top 0.008 V-strips for non-zero-area root & tip cap UVs!)
        v_body0 = v0 + 0.010
        v_body1 = v1 - 0.010
        for k in range(n_len):
            r0, r1 = rings[k], rings[k + 1]
            tv0 = v_body0 + (v_body1 - v_body0) * (k / n_len)
            tv1 = v_body0 + (v_body1 - v_body0) * ((k + 1) / n_len)
            for p in range(m_cs):
                pn = (p + 1) % m_cs
                tu0 = u0 + (u1 - u0) * (p / m_cs)
                tu1 = u0 + (u1 - u0) * ((p + 1) / m_cs)
                f = bm.faces.new((r0[p], r0[pn], r1[pn], r1[p]))
                f.smooth = True
                for lp, uv_val in zip(f.loops, [(tu0, tv0), (tu1, tv0), (tu1, tv1), (tu0, tv1)]):
                    lp[uv_layer].uv = uv_val

        # Close root cap (k=0) and swallowtail tip cap (k=n_len) cleanly with quads + proper non-zero 2D cross-section UVs!
        r_start = rings[0]
        r_end = rings[-1]
        cap_defs = [
            (0, 7, 1),
            (1, 7, 6, 2),
            (2, 6, 5, 3),
            (3, 5, 4),
        ]
        for idxs in cap_defs:
            f0 = bm.faces.new([r_start[j] for j in idxs])
            f0.smooth = True
            for lp, j in zip(f0.loops, idxs):
                wx, ny, _ = cs_spec[j]
                lp[uv_layer].uv = (
                    u0 + (u1 - u0) * (0.5 + 0.45 * wx),
                    v0 + 0.004 + 0.003 * ny,
                )
            rev_idxs = list(reversed(idxs))
            f1 = bm.faces.new([r_end[j] for j in rev_idxs])
            f1.smooth = True
            for lp, j in zip(f1.loops, rev_idxs):
                wx, ny, _ = cs_spec[j]
                lp[uv_layer].uv = (
                    u0 + (u1 - u0) * (0.5 + 0.45 * wx),
                    v1 - 0.004 + 0.003 * ny,
                )

    # Upper Ribbon: launches crisply upward-backward (+Y, +Z) with bold billowing S-wave & clear air gap above lower ribbon!
    def upper_spine(s):
        p0 = knot_center + Vector((-0.006, 0.004, 0.014))
        dy = 0.47 * s
        dz = 0.278 * (s ** 0.72) + 0.032 * math.sin(2.0 * math.pi * s)
        dx = -0.026 * math.sin(1.25 * math.pi * s) - 0.028 * s
        return p0 + Vector((dx, dy, dz))

    add_fluttering_ribbon(
        u_box=(0.868, 0.924),
        v_box=(0.500, 0.664),
        spine_fn=upper_spine,
        width_fn=lambda s: 0.035 + 0.039 * (s ** 0.68),
        thick_fn=lambda s: 0.0085 - 0.0020 * s,
        twist_fn=lambda s: math.radians(12.0 + 18.0 * math.sin(1.5 * math.pi * s)),
        n_len=20,
    )

    # Lower Ribbon: launches cleanly above torso back peak with crisp vertical separation from upper ribbon!
    # Clears torso back by > +0.010m even at peak HappyHop ~28-deg head-up pitch!
    def lower_spine(s):
        p0 = knot_center + Vector((+0.006, 0.004, 0.000))
        dy = 0.50 * s
        dz = 0.205 * (s ** 0.62) + 0.024 * math.sin(2.0 * math.pi * s) - 0.048 * (s ** 2.3)
        dx = +0.034 * math.sin(1.15 * math.pi * s) + 0.030 * s
        return p0 + Vector((dx, dy, dz))

    add_fluttering_ribbon(
        u_box=(0.934, 0.988),
        v_box=(0.500, 0.664),
        spine_fn=lower_spine,
        width_fn=lambda s: 0.035 + 0.041 * (s ** 0.70),
        thick_fn=lambda s: 0.0085 - 0.0020 * s,
        twist_fn=lambda s: math.radians(-14.0 + 20.0 * math.sin(1.6 * math.pi * s + 0.3)),
        n_len=20,
    )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    idx_meta = [vert_meta[v] for v in bm.verts]
    me = bpy.data.meshes.new("NinjaHeadband_Temp")
    bm.to_mesh(me)
    bm.free()

    # Color attributes (deep rich martial-arts crimson cloth with dark red fold creases matching Panel D!)
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_red = srgb_to_linear("#A81F31")[:3]
    col_crease = srgb_to_linear("#640D19")[:3]

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vi = me.loops[li].vertex_index
            cr, fab = idx_meta[vi]
            c = tuple(col_red[k] * (1.0 - cr * 0.65) + col_crease[k] * (cr * 0.65) for k in range(3))
            attr_base.data[li].color = (*c, 0.76)
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            # PropData: R = 0.25 (headband), G = crease, B = 0.0 (non-metallic), A = fabric micro-var
            attr_prop.data[li].color = (0.25, cr, 0.0, fab)

    ob = bpy.data.objects.new("NinjaHeadband_Temp", me)
    col.objects.link(ob)

    vg = ob.vertex_groups.new(name="Head")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    return ob


# =============================================================================
# 3D PROP 2: 4-POINT METALLIC GOLD SHURIKEN ON BOTH FLANKS (+X and -X)
# =============================================================================
def create_flank_shuriken_object(col, body_bvh, flank_kd, flank_weights, side_sign, u_box, v_box):
    """Build crisp beveled 4-point Golden Shuriken with recessed dark center hole mounted flush on flank.

    side_sign: +1.0 for left flank (+X), -1.0 for right flank (-X).
    Rigidly assigned the exact kNN-sampled torso bone weights at the flank anchor point so it never warps.
    """
    # Anchor on mid-flank matching Panel D (y = 0.145, z = 0.490)
    probe = Vector((side_sign * 0.42, 0.145, 0.490))
    anchor_pos, anchor_nrm, _, _ = body_bvh.find_nearest(probe)
    anchor_pos = anchor_pos.copy()
    anchor_nrm = anchor_nrm.normalized()

    # Local orthonormal basis on flank:
    #   n_ax: outward flank normal
    #   u_ax: forward/back tangent along flank
    #   v_ax: vertical up tangent along flank
    world_up = Vector((0.0, 0.0, 1.0))
    u_ax = world_up.cross(anchor_nrm).normalized()
    v_ax = anchor_nrm.cross(u_ax).normalized()

    # Slight stylish tilt (10 deg) or upright cross? Look at Panel D: upright 4-point star (tips up/down/front/back)!
    # Project local (lx, ly, lz) onto curved flank surface using body_bvh so the shuriken hugs the pig's round flank!
    def to_flank_world(lx, ly, lz):
        guess = anchor_pos + u_ax * lx + v_ax * ly + anchor_nrm * 0.04
        loc, nrm, _, _ = body_bvh.find_nearest(guess)
        # Blend surface normal with anchor normal so blades stay crisp & planar while hugging curve
        n_eff = (anchor_nrm * 0.72 + nrm.normalized() * 0.28).normalized()
        return loc + n_eff * lz

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    u0, u1 = u_box
    v0, v1 = v_box
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    u_rad, v_rad = 0.46 * (u1 - u0), 0.46 * (v1 - v0)

    # Shuriken dimensions (m):
    r_tip = 0.092       # tip-to-tip span = 18.4 cm (bold, iconic match to Panel D!)
    r_waist = 0.0310    # crisp concave inner star valley
    r_hub_out = 0.0215  # raised metallic ring around central hole
    r_hole = 0.0145     # prominent central dark recessed hole radius

    z_ridge = 0.0185    # proud crisp central blade ridge height
    z_hub = 0.0170      # hub ring height
    z_edge = 0.0060     # outer blade edge height
    z_hole = 0.0025     # recessed dark hole bottom
    z_back = -0.0055    # embedded cleanly into flank for solid QA contact (0 floating!)

    # 8 radial spokes (0=top, 1=top-right waist, 2=right, 3=bot-right waist, ...):
    # Even k (0,2,4,6): blade tip spokes at angles 0, 90, 180, 270 deg (starting at +v_ax = top)
    # Odd  k (1,3,5,7): inner waist spokes at angles 45, 135, 225, 315 deg
    n_spokes = 8
    ring_hole_bot = []
    ring_hole_top = []
    ring_hub = []
    ring_outer_top = []
    ring_outer_bot = []

    # Tag faces as 'gold' or 'hole' for color/metallic assignment!
    face_kind = {}  # bm_face -> 'gold' | 'hole' | 'edge'

    for k in range(n_spokes):
        ang = math.radians(k * 45.0)
        sx = math.sin(ang)
        sy = math.cos(ang)
        is_tip = (k % 2 == 0)
        r_out = r_tip if is_tip else r_waist
        z_out_top = (z_edge + 0.0025) if is_tip else (z_edge + 0.0045)

        ring_hole_bot.append(bm.verts.new(to_flank_world(sx * r_hole * 0.88, sy * r_hole * 0.88, z_hole)))
        ring_hole_top.append(bm.verts.new(to_flank_world(sx * r_hole, sy * r_hole, z_hub - 0.001)))
        ring_hub.append(bm.verts.new(to_flank_world(sx * r_hub_out, sy * r_hub_out, z_ridge if is_tip else z_hub - 0.0015)))
        ring_outer_top.append(bm.verts.new(to_flank_world(sx * r_out, sy * r_out, z_out_top)))
        ring_outer_bot.append(bm.verts.new(to_flank_world(sx * (r_out * 0.94), sy * (r_out * 0.94), z_back)))

    # Mid-blade raised ridge vertices on the 4 tip spokes so each diamond blade has razor-crisp metallic bevel facets!
    blade_mid_ridge = {}
    for k in (0, 2, 4, 6):
        ang = math.radians(k * 45.0)
        sx, sy = math.sin(ang), math.cos(ang)
        r_mid = r_hub_out + 0.48 * (r_tip - r_hub_out)
        blade_mid_ridge[k] = bm.verts.new(to_flank_world(sx * r_mid, sy * r_mid, z_ridge - 0.0025))

    v_center_hole = bm.verts.new(to_flank_world(0.0, 0.0, z_hole - 0.0005))
    v_center_back = bm.verts.new(to_flank_world(0.0, 0.0, z_back - 0.001))

    # Helper to assign planar radial UVs into u_box x v_box
    v_local_xy = {}
    for k in range(n_spokes):
        ang = math.radians(k * 45.0)
        sx, sy = math.sin(ang), math.cos(ang)
        is_tip = (k % 2 == 0)
        r_out = r_tip if is_tip else r_waist
        v_local_xy[ring_hole_bot[k]] = (sx * r_hole * 0.88, sy * r_hole * 0.88)
        v_local_xy[ring_hole_top[k]] = (sx * r_hole, sy * r_hole)
        v_local_xy[ring_hub[k]] = (sx * r_hub_out, sy * r_hub_out)
        v_local_xy[ring_outer_top[k]] = (sx * r_out, sy * r_out)
        v_local_xy[ring_outer_bot[k]] = (sx * r_out * 0.86, sy * r_out * 0.86)
    for k, vm in blade_mid_ridge.items():
        ang = math.radians(k * 45.0)
        r_mid = r_hub_out + 0.48 * (r_tip - r_hub_out)
        v_local_xy[vm] = (math.sin(ang) * r_mid, math.cos(ang) * r_mid)
    v_local_xy[v_center_hole] = (0.0, 0.0)
    v_local_xy[v_center_back] = (0.0, 0.0)

    def add_face(verts, kind, smooth=False):
        f = bm.faces.new(verts)
        f.smooth = smooth
        face_kind[f] = kind
        # Keep front UVs in main circle (scale 0.92); keep hidden back faces slightly shrunk (scale 0.35) inside hub
        scale = 0.94 if kind != "back" else 0.18
        for lp in f.loops:
            lx, ly = v_local_xy[lp.vert]
            lp[uv_layer].uv = (
                uc + (lx / r_tip) * u_rad * scale,
                vc + (ly / r_tip) * v_rad * scale,
            )
        return f

    # 1. Center recessed dark hole bottom fan + hole inner wall
    for k in range(n_spokes):
        kn = (k + 1) % n_spokes
        add_face((v_center_hole, ring_hole_bot[kn], ring_hole_bot[k]), "hole", smooth=True)
        add_face((ring_hole_bot[k], ring_hole_bot[kn], ring_hole_top[kn], ring_hole_top[k]), "hole", smooth=False)
        # Beveled metallic rim from hole top to hub ridge
        add_face((ring_hole_top[k], ring_hole_top[kn], ring_hub[kn], ring_hub[k]), "gold", smooth=False)

    # 2. 4 Diamond-Beveled Blades (flat-shaded facets catch razor-sharp metallic gold specular contrast!)
    for k in (0, 2, 4, 6):
        km = (k - 1) % n_spokes
        kp = (k + 1) % n_spokes
        vm = blade_mid_ridge[k]
        # Left facet of blade k (between km waist and k tip ridge)
        add_face((ring_hub[km], ring_hub[k], vm, ring_outer_top[km]), "gold", smooth=False)
        add_face((ring_outer_top[km], vm, ring_outer_top[k]), "gold", smooth=False)
        # Right facet of blade k (between k tip ridge and kp waist)
        add_face((ring_hub[k], ring_hub[kp], ring_outer_top[kp], vm), "gold", smooth=False)
        add_face((vm, ring_outer_top[kp], ring_outer_top[k]), "gold", smooth=False)

    # 3. Outer edge thickness wall + closed back cap (watertight!)
    for k in range(n_spokes):
        kn = (k + 1) % n_spokes
        add_face((ring_outer_top[k], ring_outer_top[kn], ring_outer_bot[kn], ring_outer_bot[k]), "gold", smooth=False)
        add_face((v_center_back, ring_outer_bot[k], ring_outer_bot[kn]), "back", smooth=False)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.faces.ensure_lookup_table()
    poly_kinds = [face_kind[f] for f in bm.faces]

    me = bpy.data.meshes.new(f"NinjaShuriken_{'L' if side_sign > 0 else 'R'}_Temp")
    bm.to_mesh(me)
    bm.free()

    # Color attributes (brushed metallic gold blades + dark recessed hole)
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_gold = srgb_to_linear("#EDBF52")[:3]
    col_hole = srgb_to_linear("#141B2B")[:3]

    for poly in me.polygons:
        kind = poly_kinds[poly.index]
        if kind == "hole":
            base = (*col_hole, 0.72)
            prop = (0.50, 0.85, 0.08, 0.0)  # Low metallic inside dark recessed center hole
        else:
            base = (*col_gold, 0.21)        # Crisp brushed gold Roughness 0.21
            prop = (0.50, 0.00, 0.96, 0.15) # B = 0.96 Metallic!
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            attr_prop.data[li].color = prop

    ob = bpy.data.objects.new(me.name, me)
    col.objects.link(ob)

    # Rigid torso flank weights sampled from anchor_pos so shuriken moves cleanly with flank and NEVER warps!
    rigid_w = sample_knn_weights(flank_kd, flank_weights, anchor_pos, k=8, power=2.0, max_inf=4, fallback_bone="Pelvis")
    all_v = list(range(len(me.vertices)))
    for bname, wval in rigid_w.items():
        vg = ob.vertex_groups.new(name=bname)
        vg.add(all_v, wval, "REPLACE")

    return ob


# =============================================================================
# 3D PROP 3: CREAM LAYERED CLOTH ANKLE WRAPS / BANDAGES ON ALL 4 LEGS
# =============================================================================
def create_ankle_wrap_object(col, body_bvh, leg_kd, leg_weights, tag, cx, cy, z_bot, z_top, v_box):
    """Build sculpted, overlapping 3-layer cream cloth bandage wrap around one lower leg.

    Uses isolated per-leg kNN weight transfer (clamped strictly to Leg_<tag>_Upper, Leg_<tag>_Lower, Hoof_<tag>)
    sampled from the exact projected leg-skin surface point `bpt` so inner & outer walls move in 100%
    thickness lockstep with zero poke-through across all animation frames!
    """
    n_seg = 24
    # 3 distinct sculpted overlapping bandage cloth strips stacked vertically from z_bot to z_top!
    # Profile ring spec: (z_frac in [0..1], radial_clear_m, crease_shade, is_outer)
    # Bottom inner tuck (-0.0025m) & top inner tuck (-0.0025m) give solid QA contact (0 floating!);
    # Inner wall stays +0.0035m clear of leg skin (0 z-fighting!);
    # Outer bandage strips bulge plumply at +0.0115m .. +0.0160m with crisp recessed wrap grooves (+0.0075m)!
    prof_spec = [
        # Outer sculpted 3-band bandage profile (0..10):
        (0.00, 0.0070, 0.55, True),   # 0: bottom rolled cuff edge (just above hoof)
        (0.14, 0.0150, 0.06, True),   # 1: Band 1 lower bulge
        (0.28, 0.0145, 0.12, True),   # 2: Band 1 upper lip (overlaps Band 2 slightly)
        (0.34, 0.0082, 0.88, True),   # 3: Crease groove 1->2
        (0.48, 0.0158, 0.02, True),   # 4: Band 2 lower-mid bulge
        (0.62, 0.0148, 0.10, True),   # 5: Band 2 upper lip
        (0.68, 0.0085, 0.88, True),   # 6: Crease groove 2->3
        (0.82, 0.0155, 0.04, True),   # 7: Band 3 upper-mid bulge
        (0.95, 0.0132, 0.18, True),   # 8: Band 3 top rounded lip
        (1.00, 0.0068, 0.55, True),   # 9: top rolled cuff edge
        # Inner wall (10..12) closed watertight loop:
        (0.96, -0.0028, 0.65, False), # 10: top inner tuck (solid contact into leg!)
        (0.50,  0.0035, 0.70, False), # 11: inner sleeve clear of leg skin (no z-fighting)
        (0.04, -0.0028, 0.65, False), # 12: bottom inner tuck (solid contact into leg!)
    ]
    m_prof = len(prof_spec)

    # First measure exact leg skin radius at each (seg, z) by raycasting inward from r = 0.115m onto body_bvh!
    # Clamp radius smoothly to [0.055, 0.088] so belly overhang never pulls the upper edge outward weirdly.
    skin_pts = [[None] * m_prof for _ in range(n_seg)]
    wrap_pts = [[None] * m_prof for _ in range(n_seg)]

    # Slight diagonal bandage wrap tilt (+-3.5 mm sinusoidal helix per band) matching Panel D!
    sign_x = 1.0 if cx > 0 else -1.0
    dz_span = z_top - z_bot

    for i in range(n_seg):
        ang = 2.0 * math.pi * (i / n_seg)
        rad_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        # Subtle organic diagonal wrap tilt so bands look authentically wrapped around the ankle
        tilt_z = 0.0042 * math.sin(ang - sign_x * 0.6)

        for p_idx, (zf, r_off, _cr, is_out) in enumerate(prof_spec):
            # Apply gentle helical tilt on middle creases, fading cleanly at top & bottom rims
            tilt_w = math.sin(math.pi * zf)
            z_cur = z_bot + zf * dz_span + tilt_z * tilt_w
            axis_pt = Vector((cx, cy, z_cur))
            ray_start = axis_pt + rad_dir * 0.115
            loc, nrm, _, _ = body_bvh.ray_cast(ray_start, -rad_dir, 0.115)
            if loc is not None:
                r_hit = math.hypot(loc.x - cx, loc.y - cy)
                # Guard against stray belly hits near top inner corner (cap max radius smoothly by Z)
                r_cap = 0.072 + 0.017 * zf
                if r_hit > r_cap:
                    r_hit = r_cap
                    loc = axis_pt + rad_dir * r_hit
            else:
                r_hit = 0.064 + 0.016 * zf
                loc = axis_pt + rad_dir * r_hit

            skin_pts[i][p_idx] = loc.copy()
            # Subtle cloth overlap step where bandage end tucks on outer side (ang near +-pi/2)
            overlap_bump = 0.0014 * math.exp(-(((ang - math.pi * 0.5) / 0.55) ** 2)) if is_out else 0.0
            wrap_pts[i][p_idx] = loc + rad_dir * (r_off + overlap_bump)

    # Light circumferential smoothing (2 passes) for silky wrap silhouette
    for _ in range(2):
        npts = [[wrap_pts[i][p].copy() for p in range(m_prof)] for i in range(n_seg)]
        for i in range(n_seg):
            im = (i - 1) % n_seg
            ip = (i + 1) % n_seg
            for p in range(m_prof):
                npts[i][p] = 0.56 * wrap_pts[i][p] + 0.22 * (wrap_pts[im][p] + wrap_pts[ip][p])
        wrap_pts = npts

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    grid_v = [[None] * m_prof for _ in range(n_seg)]
    vert_meta = {}  # bm_vert -> (crease_shade, skin_bpt)

    for i in range(n_seg):
        for p in range(m_prof):
            v = bm.verts.new(wrap_pts[i][p])
            grid_v[i][p] = v
            vert_meta[v] = (prof_spec[p][2], skin_pts[i][p])

    # UV layout inside v_box:
    #   Outer bandage faces (p in 0..8): U in [0.808, 0.916]
    #   Inner/rim faces     (p in 9..12): U in [0.926, 0.988]
    v0, v1 = v_box
    out_u0, out_u1 = 0.808, 0.916
    in_u0, in_u1 = 0.926, 0.988

    # Put UV seam on inner-facing side of leg so outer camera views are 100% seamless
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        tv0 = v0 + (v1 - v0) * (i / n_seg)
        tv1 = v0 + (v1 - v0) * ((i + 1) / n_seg)
        for p in range(m_prof):
            pnext = (p + 1) % m_prof
            f = bm.faces.new((grid_v[i][p], grid_v[inext][p], grid_v[inext][pnext], grid_v[i][pnext]))
            f.smooth = True
            if p < 9:
                tu0 = out_u0 + (out_u1 - out_u0) * (p / 9.0)
                tu1 = out_u0 + (out_u1 - out_u0) * ((p + 1) / 9.0)
            else:
                q = p - 9
                tu0 = in_u0 + (in_u1 - in_u0) * (q / 4.0)
                tu1 = in_u0 + (in_u1 - in_u0) * ((q + 1) / 4.0)
            for lp, uv_val in zip(f.loops, [(tu0, tv0), (tu0, tv1), (tu1, tv1), (tu1, tv0)]):
                lp[uv_layer].uv = uv_val

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    idx_meta = [vert_meta[v] for v in bm.verts]

    me = bpy.data.meshes.new(f"NinjaAnkleWrap_{tag}_Temp")
    bm.to_mesh(me)
    bm.free()

    # Color attributes (warm cream/off-white bandage cloth with crisp taupe wrap creases!)
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_cream = srgb_to_linear("#DFD4BE")[:3]
    col_groove = srgb_to_linear("#9C907A")[:3]

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vi = me.loops[li].vertex_index
            cr, _bpt = idx_meta[vi]
            c = tuple(col_cream[k] * (1.0 - cr * 0.72) + col_groove[k] * (cr * 0.72) for k in range(3))
            attr_base.data[li].color = (*c, 0.82)  # Matte woven cotton bandage Roughness ~0.82
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            # PropData: R = 0.75 (ankle wrap), G = crease, B = 0.0 (non-metallic), A = 0.85 (linen/bandage weave)
            attr_prop.data[li].color = (0.75, cr, 0.0, 0.85)

    ob = bpy.data.objects.new(me.name, me)
    col.objects.link(ob)

    # Isolated per-leg kNN weight transfer from exact underlying leg skin point `bpt`!
    vg_cache = {}
    fallback = f"Leg_{tag}_Lower"
    for vi in range(len(me.vertices)):
        _cr, bpt = idx_meta[vi]
        wmap = sample_knn_weights(leg_kd, leg_weights, bpt, k=8, power=2.0, max_inf=3, fallback_bone=fallback)
        for bname, wval in wmap.items():
            if bname not in vg_cache:
                vg_cache[bname] = ob.vertex_groups.new(name=bname)
            vg_cache[bname].add([vi], wval, "REPLACE")

    return ob


# =============================================================================
# LOOKDEV MATERIAL (Panel D: Ninja Shadow — with Metallic output for Shuriken!)
# =============================================================================
def _mul_math(nodes, links, sock_a, sock_b, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY"
    n.use_clamp = True
    n.location = loc
    links.new(sock_a, n.inputs[0])
    links.new(sock_b, n.inputs[1])
    return n.outputs["Value"]


def _combine_max(nodes, links, sock_a, sock_b, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = "MAXIMUM"
    n.use_clamp = True
    n.location = loc
    links.new(sock_a, n.inputs[0])
    links.new(sock_b, n.inputs[1])
    return n.outputs["Value"]


def _mix_rgba(nodes, links, fac_sock, col_a_sock, col_b_linear, loc=(0, 0)):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.clamp_factor = True
    m.inputs["B"].default_value = col_b_linear
    m.location = loc
    links.new(fac_sock, m.inputs["Factor"])
    links.new(col_a_sock, m.inputs["A"])
    return m.outputs["Result"]


def build_ninja_shadow_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for P018 Ninja Shadow."""
    mat = bpy.data.materials.new(name="M_NinjaShadowPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (1800, 100)
    out.location = (2150, 100)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1300, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1000, 520)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1000, 260)

    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-780, 260)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1000, 0)

    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-780, 0)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    attr_prop = nodes.new("ShaderNodeAttribute")
    attr_prop.attribute_name = "PropData"
    attr_prop.location = (-1000, -260)

    sep_prop = nodes.new("ShaderNodeSeparateColor")
    sep_prop.location = (-780, -260)
    links.new(attr_prop.outputs["Color"], sep_prop.inputs["Color"])

    # --- 1. Subtle stealth coat micro-tonal variation (keeps dark navy plush & readable) ---
    coat_noise = nodes.new("ShaderNodeTexNoise")
    coat_noise.inputs["Scale"].default_value = 11.0
    coat_noise.inputs["Detail"].default_value = 3.5
    coat_noise.location = (-500, 680)
    links.new(tex_coord.outputs["Object"], coat_noise.inputs["Vector"])

    coat_mr = nodes.new("ShaderNodeMapRange")
    coat_mr.clamp = True
    coat_mr.inputs["From Min"].default_value = 0.30
    coat_mr.inputs["From Max"].default_value = 0.72
    coat_mr.inputs["To Min"].default_value = 0.0
    coat_mr.inputs["To Max"].default_value = 0.18
    coat_mr.location = (-260, 680)
    links.new(coat_noise.outputs["Fac"], coat_mr.inputs["Value"])

    coat_fac = _mul_math(nodes, links, coat_mr.outputs["Result"], sep_mask.outputs["Red"], (-40, 680))
    col_cur = _mix_rgba(nodes, links, coat_fac, attr_base.outputs["Color"], srgb_to_linear("#232F47"), (200, 540))

    # --- 2. Subtle cloth weave texture on headband, ribbons, and ankle bandages (PropData.Alpha > 0) ---
    weave_noise = nodes.new("ShaderNodeTexNoise")
    weave_noise.inputs["Scale"].default_value = 68.0
    weave_noise.inputs["Detail"].default_value = 4.0
    weave_noise.inputs["Roughness"].default_value = 0.65
    weave_noise.location = (-500, -540)
    links.new(tex_coord.outputs["Object"], weave_noise.inputs["Vector"])

    weave_mr = nodes.new("ShaderNodeMapRange")
    weave_mr.clamp = True
    weave_mr.inputs["From Min"].default_value = 0.25
    weave_mr.inputs["From Max"].default_value = 0.75
    weave_mr.inputs["To Min"].default_value = 0.0
    weave_mr.inputs["To Max"].default_value = 0.10
    weave_mr.location = (-260, -540)
    links.new(weave_noise.outputs["Fac"], weave_mr.inputs["Value"])

    # Darken slightly in weave micro-valleys on fabric props (PropData.Alpha)
    weave_fac = _mul_math(nodes, links, weave_mr.outputs["Result"], attr_prop.outputs["Alpha"], (-40, -540))
    mix_weave = nodes.new("ShaderNodeMix")
    mix_weave.data_type = "RGBA"
    mix_weave.blend_type = "MULTIPLY"
    mix_weave.clamp_factor = True
    mix_weave.inputs["B"].default_value = (0.76, 0.76, 0.76, 1.0)
    mix_weave.location = (500, 480)
    links.new(weave_fac, mix_weave.inputs["Factor"])
    links.new(col_cur, mix_weave.inputs["A"])
    col_cur = mix_weave.outputs["Result"]

    # --- 3. Subtle brushed-gold micro-sheen variation on shuriken (PropData.Blue > 0.5) ---
    gold_noise = nodes.new("ShaderNodeTexNoise")
    gold_noise.inputs["Scale"].default_value = 55.0
    gold_noise.inputs["Detail"].default_value = 3.0
    gold_noise.location = (-500, -820)
    links.new(tex_coord.outputs["Object"], gold_noise.inputs["Vector"])

    gold_mr = nodes.new("ShaderNodeMapRange")
    gold_mr.clamp = True
    gold_mr.inputs["From Min"].default_value = 0.25
    gold_mr.inputs["From Max"].default_value = 0.75
    gold_mr.inputs["To Min"].default_value = 0.0
    gold_mr.inputs["To Max"].default_value = 0.16
    gold_mr.location = (-260, -820)
    links.new(gold_noise.outputs["Fac"], gold_mr.inputs["Value"])

    gold_fac = _mul_math(nodes, links, gold_mr.outputs["Result"], sep_prop.outputs["Blue"], (-40, -820))
    col_cur = _mix_rgba(nodes, links, gold_fac, col_cur, srgb_to_linear("#F7D472"), (820, 440))

    # --- 4. Subtle cute smile line accent (subtle darker obsidian crease under snout) ---
    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1000, -540)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-780, -540)
    links.new(sep_xyz.outputs["X"], abs_x.inputs[0])

    mul_x2 = nodes.new("ShaderNodeMath")
    mul_x2.operation = "MULTIPLY"
    mul_x2.location = (-580, -1080)
    links.new(abs_x.outputs["Value"], mul_x2.inputs[0])
    links.new(abs_x.outputs["Value"], mul_x2.inputs[1])

    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (-400, -1080)
    links.new(mul_x2.outputs["Value"], ma_curve.inputs[0])

    sub_dz = nodes.new("ShaderNodeMath")
    sub_dz.operation = "SUBTRACT"
    sub_dz.location = (-220, -1080)
    links.new(sep_xyz.outputs["Z"], sub_dz.inputs[0])
    links.new(ma_curve.outputs["Value"], sub_dz.inputs[1])

    sub_dy = nodes.new("ShaderNodeMath")
    sub_dy.operation = "SUBTRACT"
    sub_dy.inputs[1].default_value = -0.508
    sub_dy.location = (-220, -1240)
    links.new(sep_xyz.outputs["Y"], sub_dy.inputs[0])

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (-20, -1140)
    links.new(abs_x.outputs["Value"], comb_sm.inputs["X"])
    links.new(sub_dy.outputs["Value"], comb_sm.inputs["Y"])
    links.new(sub_dz.outputs["Value"], comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.052, 1.0 / 0.048, 1.0 / 0.010)
    scale_sm.location = (180, -1140)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (380, -1140)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = nodes.new("ShaderNodeMapRange")
    map_sm.interpolation_type = "SMOOTHSTEP"
    map_sm.clamp = True
    map_sm.inputs["From Min"].default_value = 0.0
    map_sm.inputs["From Max"].default_value = 1.0
    map_sm.inputs["To Min"].default_value = 0.42
    map_sm.inputs["To Max"].default_value = 0.0
    map_sm.location = (580, -1140)
    links.new(len_sm.outputs["Value"], map_sm.inputs["Value"])

    mul_sm = _mul_math(nodes, links, map_sm.outputs["Result"], sep_isl.outputs["Red"], (780, -1140))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#0B0F1A"), (1160, 380))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # --- 5. Metallic Channel (driven directly by PropData.Blue -> baked via emission override!) ---
    links.new(sep_prop.outputs["Blue"], bsdf.inputs["Metallic"])

    # --- 6. Roughness Channel (base roughness + subtle micro-variation on coat, fabric, and brushed gold) ---
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 34.0
    noise_r.inputs["Detail"].default_value = 4.0
    noise_r.location = (540, -540)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    map_nr = nodes.new("ShaderNodeMapRange")
    map_nr.clamp = True
    map_nr.inputs["From Min"].default_value = 0.25
    map_nr.inputs["From Max"].default_value = 0.75
    map_nr.inputs["To Min"].default_value = -0.032
    map_nr.inputs["To Max"].default_value = +0.032
    map_nr.location = (760, -540)
    links.new(noise_r.outputs["Fac"], map_nr.inputs["Value"])

    r_gate_1 = _combine_max(nodes, links, sep_mask.outputs["Red"], attr_prop.outputs["Alpha"], (760, -760))
    r_gate = _combine_max(nodes, links, r_gate_1, sep_prop.outputs["Blue"], (960, -760))
    mul_nr = _mul_math(nodes, links, map_nr.outputs["Result"], r_gate, (1160, -540))

    add_rough = nodes.new("ShaderNodeMath")
    add_rough.operation = "ADD"
    add_rough.use_clamp = True
    add_rough.location = (1380, -480)
    links.new(attr_base.outputs["Alpha"], add_rough.inputs[0])
    links.new(mul_nr, add_rough.inputs[1])
    links.new(add_rough.outputs["Value"], bsdf.inputs["Roughness"])

    # --- 7. Subtle cloth weave bump on fabric props (bakes cleanly into Normal map!) ---
    bump_fac = _mul_math(nodes, links, weave_noise.outputs["Fac"], attr_prop.outputs["Alpha"], (1080, -960))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0025
    bump.location = (1380, -820)
    links.new(bump_fac, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0

    return mat


# =============================================================================
# POSE CLEARANCE / POKE-THROUGH VERIFIER ACROSS Idle, Walk, HappyHop
# =============================================================================
def check_animated_clearance(ob, arm, parts_indices):
    """Verify ZERO poke-through/clipping across Idle, Walk, and HappyHop for:
      1. Ankle wraps on all 4 legs vs leg skin (body vertices in leg zones)
      2. Headband + ribbons vs forehead/ears/torso back
      3. Flank shuriken vs torso flank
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

    clips = [
        ("Idle", [1, 15, 30, 45, 60]),
        ("Walk", [1, 4, 8, 12, 16, 20, 24, 28, 32]),
        ("HappyHop", [1, 8, 15, 20, 28, 34, 40]),
    ]

    body_verts = parts_indices["body_verts"]
    ear_verts = parts_indices["ear_verts"]
    wrap_polys = parts_indices["wrap_polys"]
    hb_polys = parts_indices["headband_polys"]
    ribbon_verts = parts_indices["ribbon_verts"]
    shuriken_polys = parts_indices["shuriken_polys"]

    report = {}
    total_issues = 0

    def bvh_from_polys(eme, keep_poly_set):
        bm = bmesh.new()
        bm.from_mesh(eme)
        bm.faces.ensure_lookup_table()
        drop = [fa for fa in bm.faces if fa.index not in keep_poly_set]
        if drop:
            bmesh.ops.delete(bm, geom=drop, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.normal_update()
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        return bvh

    def bvh_from_verts(eme, keep_vert_set):
        bm = bmesh.new()
        bm.from_mesh(eme)
        bm.verts.ensure_lookup_table()
        drop = [fa for fa in bm.faces if not all(v.index in keep_vert_set for v in fa.verts)]
        if drop:
            bmesh.ops.delete(bm, geom=drop, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.normal_update()
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        return bvh

    try:
        for act_name, frames in clips:
            act = bpy.data.actions.get(act_name)
            if act is None:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]

            wrap_pokes_max = 0
            hb_pokes_max = 0
            ear_clip_max = 0
            ribbon_min_clear = 999.0
            shuriken_pokes_max = 0

            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    wrap_bvh = bvh_from_polys(eme, wrap_polys)
                    hb_bvh = bvh_from_polys(eme, hb_polys)
                    shur_bvh = bvh_from_polys(eme, shuriken_polys)
                    body_bvh_eval = bvh_from_verts(eme, body_verts)

                    # 1. Check leg skin vertices poking outside ankle wraps (z in [0.092, 0.168] in pose -> check radial band)
                    wpokes = 0
                    hpokes = 0
                    spokes = 0
                    for vi in body_verts:
                        v = eme.vertices[vi]
                        co = v.co
                        nrm = v.normal.normalized()

                        # Ankle wrap poke check: body vert covered by wrap should hit wrap outward; if outward misses and inward hits outer face > 1.5mm -> poke!
                        hw_out = wrap_bvh.ray_cast(co + nrm * 1e-4, nrm, 0.035)
                        if hw_out[0] is None:
                            hw_in = wrap_bvh.ray_cast(co - nrm * 1e-4, -nrm, 0.030)
                            if hw_in[0] is not None and hw_in[1].dot(nrm) > 0.35 and hw_in[3] > 0.0015:
                                wpokes += 1

                        # Headband poke check (exclude top/bottom inner tuck zone by checking > 2.0mm)
                        hh_out = hb_bvh.ray_cast(co + nrm * 1e-4, nrm, 0.035)
                        if hh_out[0] is None:
                            hh_in = hb_bvh.ray_cast(co - nrm * 1e-4, -nrm, 0.030)
                            if hh_in[0] is not None and hh_in[1].dot(nrm) > 0.35 and hh_in[3] > 0.0020:
                                hpokes += 1

                        # Shuriken poke check (torso flank poking outside shuriken blade face)
                        hs_out = shur_bvh.ray_cast(co + nrm * 1e-4, nrm, 0.030)
                        if hs_out[0] is None:
                            hs_in = shur_bvh.ray_cast(co - nrm * 1e-4, -nrm, 0.025)
                            if hs_in[0] is not None and hs_in[1].dot(nrm) > 0.45 and hs_in[3] > 0.0020:
                                spokes += 1

                    # 2. Check visible ear vertices (outside skull) vs headband outer surface
                    eclips = 0
                    for vi in ear_verts:
                        v = eme.vertices[vi]
                        co = v.co
                        bl, bn, _, _ = body_bvh_eval.find_nearest(co)
                        if bl is not None and (co - bl).dot(bn) <= 0.0:
                            continue  # Ear-socket vert embedded inside skull
                        loc, nrm, _, dist = hb_bvh.find_nearest(co)
                        if loc is not None and dist < 0.008:
                            if (co - loc).dot(nrm) < -0.0025:
                                eclips += 1

                    # 3. Check fluttering ribbon vertices clearance to torso/body (exclude root vertices embedded in knot: y > 0.04)
                    for vi in ribbon_verts:
                        co = eme.vertices[vi].co
                        if co.y < 0.04:
                            continue
                        loc, nrm, _, dist = body_bvh_eval.find_nearest(co)
                        if loc is not None:
                            signed = dist if (co - loc).dot(nrm) >= 0 else -dist
                            if signed < ribbon_min_clear:
                                ribbon_min_clear = signed

                    wrap_pokes_max = max(wrap_pokes_max, wpokes)
                    hb_pokes_max = max(hb_pokes_max, hpokes)
                    ear_clip_max = max(ear_clip_max, eclips)
                    shuriken_pokes_max = max(shuriken_pokes_max, spokes)
                finally:
                    eo.to_mesh_clear()

            total_issues += wrap_pokes_max + hb_pokes_max + ear_clip_max + shuriken_pokes_max + (1 if ribbon_min_clear < 0.008 else 0)
            report[act_name] = {
                "ankle_wrap_poke_verts": wrap_pokes_max,
                "headband_poke_verts": hb_pokes_max,
                "ear_clip_verts": ear_clip_max,
                "shuriken_poke_verts": shuriken_pokes_max,
                "ribbon_min_body_clearance_m": round(ribbon_min_clear, 4),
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

    return {"total_issues": total_issues, "clips": report}


# =============================================================================
# MAIN BUILD PIPELINE
# =============================================================================
def build_ninja_shadow_pig(check_poke=False):
    if not os.path.exists(SRC_BLEND):
        raise FileNotFoundError(f"Read-only P001 base blend not found: {SRC_BLEND}")

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

    # Remove reference collections
    for col in list(bpy.data.collections):
        if "ref" in col.name.lower():
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)

    pig_col = bpy.data.collections.get("NormalPig")
    if pig_col:
        pig_col.name = "NinjaShadowPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "NinjaShadowPig_Mesh"
    ob.data.name = "NinjaShadowPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "NinjaShadowPig_Armature"
    arm.data.name = "NinjaShadowPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "NinjaShadowPig")

    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    for m in ob.modifiers:
        if m.type == "ARMATURE":
            m.object = arm

    ob.data.materials.clear()
    for m in list(bpy.data.materials):
        m.use_fake_user = False
        bpy.data.materials.remove(m, do_unlink=True)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im, do_unlink=True)

    # 1. Classify base body islands & build specialized BVHs / KDTrees
    parts = classify_islands(ob)
    body_verts = parts["body"]["verts"]
    ear_verts = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]

    body_bvh = build_subset_bvh(ob, body_verts)
    # Head-only BVH (strictly excludes torso back y >= -0.02 below z = 0.818 so back-of-head rays NEVER hit the back!)
    head_bvh = build_subset_bvh(
        ob,
        body_verts,
        face_filter=lambda f: f.calc_center_median().y < -0.025 and f.calc_center_median().z > 0.60,
    )
    ear_bvh = build_subset_bvh(ob, ear_verts)

    # Torso flank weight KDTree (clamped to torso bones only)
    flank_kd, flank_weights = build_filtered_weight_kdtree(
        ob, body_verts, allowed_bones={"Pelvis", "Spine", "Chest"}, fallback_bone="Pelvis"
    )

    # Remap base body UVs to [0.01, 0.78] x [0.01, 0.99] & paint Ninja Shadow stealth palette
    remap_body_uvs(ob, u_min=0.01, u_max=0.78, v_min=0.01, v_max=0.99)
    paint_body_color_attributes(ob, parts)

    # 2. Build 3D Props
    hb_ob = create_ninja_headband_object(pig_col, head_bvh, ear_bvh)
    shur_l_ob = create_flank_shuriken_object(
        pig_col, body_bvh, flank_kd, flank_weights, +1.0, u_box=(0.808, 0.892), v_box=(0.390, 0.484)
    )
    shur_r_ob = create_flank_shuriken_object(
        pig_col, body_bvh, flank_kd, flank_weights, -1.0, u_box=(0.904, 0.988), v_box=(0.390, 0.484)
    )

    # 4 Ankle Wraps with strictly isolated per-leg weight KDTrees!
    me = ob.data
    leg_configs = [
        ("FL", +0.1448, -0.1333, 0.084, 0.178, (0.292, 0.372)),
        ("FR", -0.1448, -0.1333, 0.084, 0.178, (0.198, 0.278)),
        ("BL", +0.1448, +0.3011, 0.084, 0.172, (0.104, 0.184)),
        ("BR", -0.1448, +0.3011, 0.084, 0.172, (0.012, 0.090)),
    ]
    wrap_obs = []
    for tag, cx, cy, z_bot, z_top, v_box in leg_configs:
        leg_vids = [
            vi for vi in body_verts
            if 0.04 <= me.vertices[vi].co.z <= 0.24
            and math.hypot(me.vertices[vi].co.x - cx, me.vertices[vi].co.y - cy) < 0.12
        ]
        allowed_leg = {f"Leg_{tag}_Upper", f"Leg_{tag}_Lower", f"Hoof_{tag}"}
        leg_kd, leg_w = build_filtered_weight_kdtree(ob, leg_vids, allowed_leg, fallback_bone=f"Leg_{tag}_Lower")
        w_ob = create_ankle_wrap_object(pig_col, body_bvh, leg_kd, leg_w, tag, cx, cy, z_bot, z_top, v_box)
        wrap_obs.append(w_ob)

    # Track exact poly/vert ranges before join for precise pose clearance verification
    prop_list = [hb_ob, shur_l_ob, shur_r_ob] + wrap_obs
    prop_tris = {
        "base": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "headband_ribbons": sum(len(p.vertices) - 2 for p in hb_ob.data.polygons),
        "shuriken_both": sum(len(p.vertices) - 2 for p in shur_l_ob.data.polygons)
        + sum(len(p.vertices) - 2 for p in shur_r_ob.data.polygons),
        "ankle_wraps_4": sum(sum(len(p.vertices) - 2 for p in wo.data.polygons) for wo in wrap_obs),
    }

    # 3. Join all props cleanly into NinjaShadowPig_Mesh
    base_uv_name = ob.data.uv_layers.active.name
    for p_ob in prop_list:
        p_ob.data.uv_layers.active.name = base_uv_name
        p_ob.matrix_world.identity()

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for p_ob in prop_list:
        p_ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    all_sel = [ob] + prop_list
    with bpy.context.temp_override(
        object=ob,
        active_object=ob,
        selected_objects=all_sel,
        selected_editable_objects=all_sel,
    ):
        r = bpy.ops.object.join()
        if r != {"FINISHED"}:
            raise RuntimeError(f"Failed to join NinjaShadowPig props: {r}")

    # Enforce <= 4 influences & normalize across entire unified mesh
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=0.0005)

    # 4. Build & assign Lookdev Material
    mat = build_ninja_shadow_lookdev_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    if ob.data.polygons:
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    # Verify stats in REST pose
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    pts = [v.co for v in ob.data.vertices]
    dims = [round(max(p[k] for p in pts) - min(p[k] for p in pts), 4) for k in range(3)]
    min_z = round(min(p.z for p in pts), 4)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)

    # Optional animated clearance / poke-through verification
    poke_res = None
    if check_poke:
        prop_attr = ob.data.color_attributes["PropData"]
        hb_polys = set()
        shur_polys = set()
        wrap_polys = set()
        ribbon_verts = set()
        for p in ob.data.polygons:
            r_id = prop_attr.data[p.loop_start].color[0]
            if 0.20 < r_id < 0.35:
                hb_polys.add(p.index)
                for vi in p.vertices:
                    if ob.data.vertices[vi].co.y > 0.02:
                        ribbon_verts.add(vi)
            elif 0.45 < r_id < 0.60:
                shur_polys.add(p.index)
            elif r_id > 0.70:
                wrap_polys.add(p.index)
        poke_res = check_animated_clearance(
            ob,
            arm,
            {
                "body_verts": sorted(body_verts),
                "ear_verts": sorted(ear_verts),
                "headband_polys": hb_polys,
                "ribbon_verts": sorted(ribbon_verts),
                "shuriken_polys": shur_polys,
                "wrap_polys": wrap_polys,
            },
        )

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    info = {
        "ok": True,
        "saved": OUT_BLEND,
        "mesh": ob.name,
        "armature": arm.name,
        "verts": len(ob.data.vertices),
        "tris": tris,
        "prop_tris": prop_tris,
        "dims_rest_m": dims,
        "min_z_rest": min_z,
        "uv_maps": [u.name for u in ob.data.uv_layers],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "materials": [m.name for m in ob.data.materials],
        "bones": len(arm.data.bones),
        "actions": sorted(a.name for a in bpy.data.actions),
        "nla_tracks": [t.name for t in arm.animation_data.nla_tracks] if arm.animation_data else [],
        "poke_check": poke_res,
    }
    print("@@BUILD@@" + json.dumps(info))
    return ob, arm


def render_preview_sheet(ob, arm, out_path):
    """Render a fast 6-view Cycles GPU lookdev preview (3/4 Hero, Front, Left, Right, Top, Back)."""
    sc = bpy.context.scene
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                sc.cycles.device = "GPU"
                break
        except Exception:
            pass

    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 512
    sc.render.resolution_y = 512
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.22

    world = bpy.data.worlds.new("_PreviewWorld")
    sc.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = srgb_to_linear("#E6EAEF")
    bg.inputs["Strength"].default_value = 0.70

    lcol = bpy.data.collections.new("_PreviewStudio")
    sc.collection.children.link(lcol)

    def add_area(name, loc, target, energy, size, color=(1.0, 0.99, 0.97)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "DISK"
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lcol.objects.link(lo)

    add_area("Key", (+1.9, -2.3, 2.4), (0, 0, 0.55), 240, 2.0, (1.0, 0.985, 0.97))
    add_area("Fill", (-2.4, -1.7, 1.4), (0, 0, 0.52), 130, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.5, +2.6, 2.2), (0, 0, 0.55), 170, 2.0, (1.0, 0.98, 0.96))

    cam_data = bpy.data.cameras.new("_PreviewCam")
    cam_data.lens = 58.0
    cam = bpy.data.objects.new("_PreviewCam", cam_data)
    lcol.objects.link(cam)
    sc.camera = cam

    target = Vector((0.0, 0.0, 0.52))
    views = [
        ("hero34", Vector((+1.65, -1.65, 0.85))),
        ("front",  Vector((0.0, -2.35, 0.60))),
        ("left",   Vector((+2.35, 0.0, 0.55))),
        ("right",  Vector((-2.35, 0.0, 0.55))),
        ("top",    Vector((0.0, -0.02, 2.75))),
        ("back",   Vector((0.0, +2.35, 0.65))),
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
        buf = np.empty(512 * 512 * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(512, 512, 4)[::-1])
        bpy.data.images.remove(im)
        os.remove(p)

    grid = np.zeros((1024, 1536, 4), dtype=np.float32)
    grid[0:512, 0:512] = tiles[0]
    grid[0:512, 512:1024] = tiles[1]
    grid[0:512, 1024:1536] = tiles[2]
    grid[512:1024, 0:512] = tiles[3]
    grid[512:1024, 512:1024] = tiles[4]
    grid[512:1024, 1024:1536] = tiles[5]

    out_im = bpy.data.images.new("_OutPrev", 1536, 1024, alpha=True, is_data=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(grid[::-1].ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print("@@PREVIEW@@" + out_path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Build Ninja Shadow Pig (P018)")
    p.add_argument("--preview-render", default=None, help="Optional 6-view Cycles preview PNG path")
    p.add_argument("--check-poke", action="store_true", help="Check pose clearance across Idle/Walk/HappyHop")
    args = p.parse_args(argv)

    ob, arm = build_ninja_shadow_pig(check_poke=args.check_poke)
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
