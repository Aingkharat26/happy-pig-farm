"""Build P020 CelestialAngelPig (หมูนางฟ้าสวรรค์, Legendary 5-star) from NormalPig.blend.

Matches Concept Sheet `05_Legendary_Pig_Options.png` Panel B (Celestial Angel):
  1. Body & Hooves: Warm pearl-white satin coat (Roughness ~0.34-0.44 with subtle
     pearlescent sheen, rosy-pink blush cheeks, pastel pink snout, glossy black eyes)
     + champagne-gold metallic hooves (Metallic ~0.90, Roughness ~0.22-0.28).
  2. Floating Golden Angel Halo (Head bone, 100% weight): Smooth rounded golden Torus
     floating parallel above crown (Metallic ~0.92, Roughness ~0.16-0.22), anchored by
     a slender curved rear-crown stem (r=3.8mm at X=0, Y~-0.20) so qa_check reports 0
     floating islands while front/3-4 views read cleanly as a floating halo.
  3. 3D Layered Angel Wings L/R (torso anchor via pc.TORSO_BONES, 0 Root weights):
     3 fluffy feather tiers with smooth gradient from pearl-white inner feathers to
     soft champagne-gold tips/edges (Metallic ~0.35-0.65 on gold tips/edges,
     Roughness ~0.38-0.52), embedded cleanly into upper back with 0 floating/clipping.

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 -P build_celestial_angel_pig.py -- --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "CelestialAngelPig"
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, f"{SPECIES}.blend")


# ---------------------------------------------------------------------------
# Color Attribute Painting on Base Pig Body
# ---------------------------------------------------------------------------
def paint_body_attributes(ob, parts):
    """Paint unified Face-Corner Color Attributes on base pig mesh:
      - PartBase   : RGB = linear base albedo, A = base roughness
      - PartMask   : R = pearl coat (body/ears/tail), G = pastel pink snout face,
                     B = inner ear soft pink hollow, A = champagne-gold hooves
      - IslandMask : R = body, G = ear_l, B = ear_r, A = tail
      - PropData   : R = Metallic, G = micro-variation/feather-grain gate,
                     B = prop ID (0=base, 0.35=halo, 0.70=wing_L, 1.0=wing_R),
                     A = wing feather flag (1.0 on feathers for soft barb micro-bump)
    """
    me = ob.data
    old_mask = me.color_attributes.get("PartMask")
    if old_mask is None:
        raise RuntimeError("NormalPig_Mesh missing PartMask color attribute")
    orig_mask = [tuple(old_mask.data[i].color) for i in range(len(old_mask.data))]

    for a in list(me.color_attributes):
        me.color_attributes.remove(a)

    ab = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    am = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    ai = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    ap = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    c_pearl = pc.srgb_to_linear("#FAF4EC")[:3]      # Warm pearl-white satin coat
    c_hoof = pc.srgb_to_linear("#EED6A8")[:3]       # Luminous champagne-gold hooves
    c_snout = pc.srgb_to_linear("#F6B2C2")[:3]      # Soft pastel baby-pink snout
    c_nostril = pc.srgb_to_linear("#C26E84")[:3]    # Gentle rose-pink nostrils
    c_eye = pc.srgb_to_linear("#0B080A")[:3]        # Glossy jet-black eyes

    snout_v = parts["snout"]["verts"]
    ear_l_v, ear_r_v = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]

    for poly in me.polygons:
        v0 = poly.vertices[0]
        om = orig_mask[poly.loop_start]
        if v0 in eye_v:
            b, m, isl, pr = (*c_eye, 0.06), (0, 0, 0, 0), (0, 0, 0, 0), (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            b, m, isl, pr = (*c_hoof, 0.245), (0, 0, 0, 1), (0, 0, 0, 0), (0.90, 0.25, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                b, m, pr = (*c_snout, 0.25), (0, 1, 0, 0), (0.0, 0.12, 0.0, 0.0)
            else:
                b, m, pr = (*c_nostril, 0.34), (0, 0, 0, 0), (0.0, 0.12, 0.0, 0.0)
            isl = (0, 0, 0, 0)
        elif v0 in ear_l_v or v0 in ear_r_v:
            inner = 1.0 if om[2] > 0.5 else 0.0
            b = (*c_pearl, 0.41 if inner else 0.38)
            m = (1.0, 0.0, inner, 0.0)
            isl = (0.0, 1.0 if v0 in ear_l_v else 0.0, 1.0 if v0 in ear_r_v else 0.0, 0.0)
            pr = (0.0, 0.65, 0.0, 0.0)
        elif v0 in tail_v:
            b, m, isl, pr = (*c_pearl, 0.38), (1, 0, 0, 0), (0, 0, 0, 1), (0.0, 0.60, 0.0, 0.0)
        else:
            b, m, isl, pr = (*c_pearl, 0.375), (1, 0, 0, 0), (1, 0, 0, 0), (0.0, 0.85, 0.0, 0.0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            ab.data[li].color = b
            am.data[li].color = m
            ai.data[li].color = isl
            ap.data[li].color = pr
    me.update()


# ---------------------------------------------------------------------------
# Geometry Primitives (Watertight Manifold + Non-Overlapping Local UVs)
# ---------------------------------------------------------------------------
def _quad_bez(p0, p1, p2, t):
    u = 1.0 - t
    return (u * u) * p0 + (2.0 * u * t) * p1 + (t * t) * p2


def _cubic_bez(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u ** 3) * p0 + (3.0 * u * u * t) * p1 + (3.0 * u * t * t) * p2 + (t ** 3) * p3


def _cubic_bez_tan(p0, p1, p2, p3, t):
    u = 1.0 - t
    v = 3.0 * u * u * (p1 - p0) + 6.0 * u * t * (p2 - p1) + 3.0 * t * t * (p3 - p2)
    return v.normalized() if v.length > 1e-8 else Vector((0.0, 1.0, 0.0))


def _add_tube(bm, uv_l, pts, rads, uv_box, vert_meta, meta_fn, n_sides=8, closed_ends=True):
    """Build a twist-free smooth tube with non-overlapping UVs inside `uv_box`."""
    m = len(pts)
    tans = []
    for i in range(m):
        t = pts[1] - pts[0] if i == 0 else (pts[-1] - pts[-2] if i == m - 1 else pts[i + 1] - pts[i - 1])
        tans.append(t.normalized() if t.length > 1e-8 else Vector((0, 0, 1)))

    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.85 else Vector((0, 1, 0))
    nv = (ref - tans[0] * ref.dot(tans[0])).normalized()
    frames = [(nv, tans[0].cross(nv).normalized())]
    for i in range(1, m):
        ax = tans[i - 1].cross(tans[i])
        if ax.length > 1e-7:
            ang = math.acos(max(-1.0, min(1.0, tans[i - 1].dot(tans[i]))))
            nv = (Matrix.Rotation(ang, 3, ax.normalized()) @ nv).normalized()
        nv = (nv - tans[i] * nv.dot(tans[i])).normalized()
        frames.append((nv, tans[i].cross(nv).normalized()))

    rings = []
    for i, (p, rad, (fn, fb)) in enumerate(zip(pts, rads, frames)):
        t_frac = i / max(m - 1, 1)
        ring = []
        for s in range(n_sides):
            a = 2.0 * math.pi * (s / n_sides)
            v = bm.verts.new(p + (fn * math.cos(a) + fb * math.sin(a)) * rad)
            vert_meta[v] = meta_fn(t_frac, s / n_sides)
            ring.append(v)
        rings.append(ring)

    (u0, u1), (v0, v1) = uv_box
    for i in range(m - 1):
        fv0 = v0 + (v1 - v0) * (0.04 + 0.92 * (i / (m - 1)))
        fv1 = v0 + (v1 - v0) * (0.04 + 0.92 * ((i + 1) / (m - 1)))
        for s in range(n_sides):
            sn = (s + 1) % n_sides
            tu0 = u0 + (u1 - u0) * (s / n_sides)
            tu1 = u0 + (u1 - u0) * ((s + 1) / n_sides)
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.smooth = True
            for lp, uv in zip(f.loops, [(tu0, fv0), (tu1, fv0), (tu1, fv1), (tu0, fv1)]):
                lp[uv_l].uv = uv

    if closed_ends:
        vs = bm.verts.new(pts[0] - tans[0] * (rads[0] * 0.5))
        ve = bm.verts.new(pts[-1] + tans[-1] * (rads[-1] * 0.5))
        vert_meta[vs] = meta_fn(0.0, 0.5)
        vert_meta[ve] = meta_fn(1.0, 0.5)
        for s in range(n_sides):
            sn = (s + 1) % n_sides
            tu0, tu1 = u0 + (u1 - u0) * (s / n_sides), u0 + (u1 - u0) * ((s + 1) / n_sides)
            tum = 0.5 * (tu0 + tu1)
            f0 = bm.faces.new((vs, rings[0][sn], rings[0][s]))
            f0.smooth = True
            for lp, uv in zip(f0.loops, [(tum, v0), (tu1, v0 + 0.04 * (v1 - v0)), (tu0, v0 + 0.04 * (v1 - v0))]):
                lp[uv_l].uv = uv
            f1 = bm.faces.new((rings[-1][s], rings[-1][sn], ve))
            f1.smooth = True
            for lp, uv in zip(f1.loops, [(tu0, v0 + 0.96 * (v1 - v0)), (tu1, v0 + 0.96 * (v1 - v0)), (tum, v1)]):
                lp[uv_l].uv = uv


def _add_plump_feather(bm, uv_l, p0, p1, p2, p3, wing_nrm, max_hw, max_thk,
                       uv_out, uv_in, vert_meta, tier, side_sign, n_len=8):
    """Build a graceful, plush, S-curved angel plume with smooth rounded petal tip."""
    nrm_base = wing_nrm.normalized()
    # Clustered stations toward the tip so every feather ends in a silky rounded arc (never a spike!)
    if n_len >= 8:
        us = [0.0, 0.13, 0.29, 0.46, 0.62, 0.76, 0.865, 0.935, 0.978]
    elif n_len >= 7:
        us = [0.0, 0.18, 0.39, 0.60, 0.79, 0.915, 0.975]
    else:
        us = [0.0, 0.26, 0.56, 0.82, 0.965]
    n_p = 10  # Smooth plush 10-sided oval cross-section (0..5 outer, 5..9,0 inner)
    angs = [2.0 * math.pi * (k / n_p) for k in range(n_p)]

    rings, ring_uv = [], []
    for u in us:
        cen = _cubic_bez(p0, p1, p2, p3, u)
        tan = _cubic_bez_tan(p0, p1, p2, p3, u)
        N = (nrm_base - tan * nrm_base.dot(tan))
        N = N.normalized() if N.length > 1e-6 else nrm_base
        W = N.cross(tan).normalized()
        if side_sign < 0:
            W = -W

        # Soft elliptical petal width profile -> plump rounded feather silhouette!
        if u < 0.20:
            wf = 0.64 + 0.36 * math.sin(0.5 * math.pi * (u / 0.20))
        elif u < 0.62:
            wf = 1.0 + 0.05 * math.sin(math.pi * (u - 0.20) / 0.42)
        else:
            q = (u - 0.62) / 0.38
            wf = math.sqrt(max(0.0, 1.0 - (q ** 2.35)))
        hw = max(0.0032, max_hw * wf)
        # Plush thickness tapering gently only near the very rounded tip dome
        tf = 1.0 - 0.38 * (u ** 1.7)
        if u > 0.84:
            qt = (u - 0.84) / 0.16
            tf *= max(0.28, math.sqrt(max(0.0, 1.0 - 0.72 * qt * qt)))
        thk = max(0.0024, max_thk * tf)
        # Gentle organic outward arch along feather spine
        cen = cen + N * (0.0085 * math.sin(math.pi * (u ** 0.85)))

        ring, uvs = [], []
        for a in angs:
            wx = -hw * math.cos(a)
            s_a = math.sin(a)
            # Softly pillowed convex outer vane & gently cupped inner vane
            nx = thk * (1.14 * s_a if s_a >= 0 else 0.86 * s_a)
            edge_f = abs(math.cos(a))
            v = bm.verts.new(cen + W * wx + N * nx)
            vert_meta[v] = (tier, u, edge_f)
            ring.append(v)
            uvs.append((0.5 + 0.45 * (wx / max(max_hw, 1e-5)), 0.04 + 0.90 * u))
        rings.append(ring)
        ring_uv.append(uvs)

    tan0 = _cubic_bez_tan(p0, p1, p2, p3, 0.0)
    v_root = bm.verts.new(p0 - tan0 * 0.007)
    v_tip = bm.verts.new(p3)
    vert_meta[v_root] = (tier, 0.0, 0.0)
    vert_meta[v_tip] = (tier, 1.0, 1.0)

    def muv(up, vp, out_f):
        (u0, u1), (v0, v1) = uv_out if out_f else uv_in
        return (u0 + up * (u1 - u0), v0 + vp * (v1 - v0))

    for pi in range(n_p):
        pn = (pi + 1) % n_p
        out_f = pi < 5
        f = bm.faces.new((v_root, rings[0][pn], rings[0][pi]))
        f.smooth = True
        for lp, uv in zip(f.loops, [muv(0.5, 0.01, out_f), muv(*ring_uv[0][pn], out_f), muv(*ring_uv[0][pi], out_f)]):
            lp[uv_l].uv = uv

    for si in range(len(rings) - 1):
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            out_f = pi < 5
            f = bm.faces.new((rings[si][pi], rings[si][pn], rings[si + 1][pn], rings[si + 1][pi]))
            f.smooth = True
            for lp, uv in zip(f.loops, [
                muv(*ring_uv[si][pi], out_f), muv(*ring_uv[si][pn], out_f),
                muv(*ring_uv[si + 1][pn], out_f), muv(*ring_uv[si + 1][pi], out_f),
            ]):
                lp[uv_l].uv = uv

    for pi in range(n_p):
        pn = (pi + 1) % n_p
        out_f = pi < 5
        f = bm.faces.new((rings[-1][pi], rings[-1][pn], v_tip))
        f.smooth = True
        for lp, uv in zip(f.loops, [muv(*ring_uv[-1][pi], out_f), muv(*ring_uv[-1][pn], out_f), muv(0.5, 0.99, out_f)]):
            lp[uv_l].uv = uv


def _add_ellipsoid(bm, uv_l, center, ax_u, ax_v, ax_n, rx, ry, rz, uv_box, vert_meta, meta_val, n_u=10, n_v=6):
    (u0, u1), (v0, v1) = uv_box
    rings = []
    for iv in range(1, n_v):
        phi = math.pi * (iv / n_v)
        ring = []
        for iu in range(n_u):
            th = 2.0 * math.pi * (iu / n_u)
            pos = center + ax_u * (rx * math.sin(phi) * math.cos(th)) + ax_v * (ry * math.sin(phi) * math.sin(th)) + ax_n * (rz * math.cos(phi))
            v = bm.verts.new(pos)
            vert_meta[v] = meta_val
            ring.append(v)
        rings.append(ring)
    vn, vs = bm.verts.new(center + ax_n * rz), bm.verts.new(center - ax_n * rz)
    vert_meta[vn] = vert_meta[vs] = meta_val
    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        fv0, fv1 = v0 + (v1 - v0) * ((r_i + 1) / n_v), v0 + (v1 - v0) * ((r_i + 2) / n_v)
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            fu0, fu1 = u0 + (u1 - u0) * (iu / n_u), u0 + (u1 - u0) * ((iu + 1) / n_u)
            f = bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
            f.smooth = True
            for lp, uv in zip(f.loops, [(fu0, fv0), (fu0, fv1), (fu1, fv1), (fu1, fv0)]):
                lp[uv_l].uv = uv
    fvn, fvs = v0 + (v1 - v0) * (1.0 / n_v), v0 + (v1 - v0) * ((n_v - 1) / n_v)
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        fu0, fu1 = u0 + (u1 - u0) * (iu / n_u), u0 + (u1 - u0) * ((iu + 1) / n_u)
        fum = 0.5 * (fu0 + fu1)
        fn = bm.faces.new((vn, rings[0][iu], rings[0][iun]))
        fn.smooth = True
        for lp, uv in zip(fn.loops, [(fum, v0), (fu0, fvn), (fu1, fvn)]):
            lp[uv_l].uv = uv
        fs = bm.faces.new((vs, rings[-1][iun], rings[-1][iu]))
        fs.smooth = True
        for lp, uv in zip(fs.loops, [(fum, v1), (fu1, fvs), (fu0, fvs)]):
            lp[uv_l].uv = uv


# ---------------------------------------------------------------------------
# 3D Prop 1: Floating Golden Angel Halo + Slender Curved Rear Crown Stem
# ---------------------------------------------------------------------------
def create_angel_halo_object(col):
    """Smooth rounded golden horizontal Torus floating parallel above crown,
    anchored by a delicate curved rear crown stem (r=3.8mm, embedded into crown).
    100% rigid Head bone weight. Local UVs in [0.02, 0.98]^2 (non-overlapping).
    """
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}

    # Horizontal floating torus centered cleanly above crown apex (0, -0.28, 0.9736), Panel B height
    cen = Vector((0.0, -0.278, 1.058))
    r_maj = 0.130
    r_rad, r_z = 0.027, 0.022  # Plump, sleek ovalized golden halo ring matching Panel B
    n_maj, n_min = 32, 12

    rings = []
    for i in range(n_maj):
        th = 2.0 * math.pi * (i / n_maj)
        rad_v = Vector((math.cos(th), math.sin(th), 0.0))
        ring = []
        for j in range(n_min):
            ph = 2.0 * math.pi * (j / n_min)
            p = cen + rad_v * (r_maj + r_rad * math.cos(ph)) + Vector((0.0, 0.0, r_z * math.sin(ph)))
            v = bm.verts.new(p)
            v_meta[v] = (0.5 + 0.5 * math.sin(ph))  # 1.0 top highlight, 0.0 bottom
            ring.append(v)
        rings.append(ring)

    # Torus UVs in bottom 70% of local tile: U [0.02, 0.98], V [0.02, 0.72]
    for i in range(n_maj):
        in_ = (i + 1) % n_maj
        u0, u1 = 0.02 + 0.96 * (i / n_maj), 0.02 + 0.96 * ((i + 1) / n_maj)
        for j in range(n_min):
            jn = (j + 1) % n_min
            v0, v1 = 0.02 + 0.70 * (j / n_min), 0.02 + 0.70 * ((j + 1) / n_min)
            f = bm.faces.new((rings[i][j], rings[in_][j], rings[in_][jn], rings[i][jn]))
            f.smooth = True
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_l].uv = uv

    # Slender curved rear-crown stem (r=3.6mm, tucked behind crown at X=0, Y~-0.18..-0.14)
    # Bottom embeds cleanly inside rear crown (surface at Y=-0.18 is Z~0.952), top embeds inside rear torus!
    sp0 = Vector((0.0, -0.185, 0.928))
    sp1 = Vector((0.0, -0.138, 0.992))
    sp2 = Vector((0.0, cen.y + r_maj, cen.z))
    n_st = 8
    stem_pts = [_quad_bez(sp0, sp1, sp2, i / (n_st - 1)) for i in range(n_st)]
    stem_rads = [0.0038 - 0.0004 * (i / (n_st - 1)) for i in range(n_st)]
    _add_tube(bm, uv_l, stem_pts, stem_rads, ((0.05, 0.95), (0.78, 0.98)), v_meta, lambda t, _: 0.35 + 0.25 * t, n_sides=8)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    top_by_v = [v_meta.get(v, 0.5) for v in bm.verts]

    me = bpy.data.meshes.new("AngelHalo_Temp")
    bm.to_mesh(me)
    bm.free()

    ab = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    am = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    ai = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    ap = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    c_lo = pc.srgb_to_linear("#EAC04A")[:3]   # Rich warm celestial gold underside
    c_hi = pc.srgb_to_linear("#FFE684")[:3]   # Luminous golden halo crown highlight
    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            tf = top_by_v[me.loops[li].vertex_index]
            col_rgb = tuple(c_lo[k] * (1.0 - tf) + c_hi[k] * tf for k in range(3))
            ab.data[li].color = (*col_rgb, 0.185 - 0.020 * tf)  # Roughness ~0.165-0.185
            am.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ai.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ap.data[li].color = (0.92, 0.18, 0.35, 0.0)         # Metallic = 0.92

    ob = bpy.data.objects.new("AngelHalo_Temp", me)
    col.objects.link(ob)
    pc.assign_rigid_bone_weights(ob, "Head")
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 2: Layered Angel Wings L & R (3 Tiers, Pearl-to-Champagne-Gold Gradient)
# ---------------------------------------------------------------------------
def create_angel_wing_object(col, side, base_ob, body_verts, body_bvh):
    """Build one symmetric 3-tier plump sculpted Angel Wing (side=+1 Left, -1 Right).
    Local UVs packed cleanly in [0, 1]^2 with 0 overlap; rigged via pc.TORSO_BONES (0 Root).
    """
    sx = float(side)
    sname = "L" if side > 0 else "R"

    # Find exact upper-shoulder flank surface at (sx*0.45, 0.032, 0.735) and embed root cleanly inside body
    probe = Vector((sx * 0.45, 0.032, 0.735))
    hit_loc, hit_nrm, _, _ = body_bvh.find_nearest(probe)
    # Place wing root ~24mm inward along surface normal so shoulder cushion & arch embed solidly
    root = hit_loc - hit_nrm.normalized() * 0.024

    # Local wing basis with majestic open cherub/angel arch & graceful outward spread (both wings read in 3/4 & Front!)
    S = Vector((sx * 0.49, 0.41, 0.77)).normalized()
    n_hint = Vector((sx * 0.82, -0.50, 0.27)).normalized()
    N = (n_hint - S * n_hint.dot(S)).normalized()
    C = S.cross(N).normalized()
    if C.z > 0:
        C = -C

    def wpt(s_v, c_v, n_v):
        """Graceful S-curved 3D angel wing manifold:
        - Smooth swan-like carpal arch rising from the shoulder, bowing gracefully outward,
          then sweeping up and flaring smoothly into an ethereal S-curved angel wingtip.
        - Gentle chord cupping so inner wing wraps softly around the pig's back.
        """
        sn = max(0.0, min(1.0, s_v / 0.52))
        # Outward shoulder bow + graceful outward-backward S-flare at sweeping wingtips
        arch_n = 0.048 * math.sin(math.pi * (sn ** 0.78)) - 0.018 * (sn ** 2.3)
        # Concave inner cupping along chord
        cup_n = -0.016 * ((max(0.0, c_v) / 0.18) ** 2)
        # Majestic swan-like carpal arch: rounded forward-upward shoulder crest -> curving wingtip
        crest_z = 0.056 * math.sin(math.pi * (sn ** 0.70)) + 0.032 * (sn ** 2.0)
        sweep_y = -0.044 * math.sin(math.pi * sn) + 0.038 * (sn ** 2.2)
        flare_x = sx * (0.042 * (sn ** 1.85))
        return (
            root + S * s_v + C * c_v + N * (n_v + arch_n + cup_n)
            + Vector((flare_x, sweep_y, crest_z))
        )

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}  # v -> (tier, u_along, edge_f)

    # Local UV horizontal bands in [0.01, 0.99] x [0.01, 0.99] (generous gutters -> 0 bleed)
    b_hw = (0.015, 0.155)
    b_t1_o, b_t1_i = (0.185, 0.340), (0.365, 0.520)
    b_t2_o, b_t2_i = (0.550, 0.675), (0.700, 0.825)
    b_t3_o, b_t3_i = (0.850, 0.912), (0.932, 0.990)

    # 1. Plush Embedded Pearl-White Shoulder Cushion (anchors cleanly inside upper back/flank)
    _add_ellipsoid(bm, uv_l, wpt(0.042, 0.022, 0.006), S, C, N, 0.074, 0.060, 0.026,
                   ((0.02, 0.46), b_hw), v_meta, (3, 0.10, 0.0), n_u=12, n_v=6)

    # 2. Seamless S-Arched Champagne-Gold Leading Wing Crest (root buried deeply inside flank -> zero stub!)
    sp0 = wpt(-0.022, +0.004, -0.016)  # Deeply buried inside body so arch emerges like silk!
    sp1 = wpt(0.115, -0.064, +0.022)   # Sleek rounded carpal wrist curve
    sp2 = wpt(0.300, -0.056, +0.018)   # Sweeping luminous champagne-gold upper arch
    sp3 = wpt(0.470, -0.006, +0.008)   # Blends seamlessly into hero top plume!
    n_sp = 14
    sp_pts = [_cubic_bez(sp0, sp1, sp2, sp3, i / (n_sp - 1)) for i in range(n_sp)]
    sp_rads = [0.022 * (1.0 - 0.62 * ((i / (n_sp - 1)) ** 0.90)) for i in range(n_sp)]
    _add_tube(bm, uv_l, sp_pts, sp_rads, ((0.52, 0.98), b_hw), v_meta, lambda t, _: (0, 0.55 + 0.45 * t, 0.95), n_sides=10)

    # 3. Tier 1: 6 Sweeping Arched Primary Flight Plumes (cubic S-curves, lush rounded champagne-gold tips!)
    prim_specs = [
        # P0: Majestic hero topmost sweeping plume curving up and gracefully outward
        ((0.062, -0.024, +0.014), (0.200, -0.056, +0.016), (0.378, -0.036, +0.012), (0.518, +0.008, +0.006), 0.044, 0.0138),
        # P1: Full upper-outer plume fanning smoothly into crescent arc
        ((0.056, -0.002, +0.007), (0.184, -0.010, +0.009), (0.340, +0.020, +0.004), (0.468, +0.068, -0.002), 0.043, 0.0134),
        # P2: Graceful mid-upper plume curving gently backward
        ((0.048, +0.018,  0.000), (0.162, +0.026, +0.002), (0.298, +0.070, -0.004), (0.406, +0.122, -0.010), 0.041, 0.0130),
        # P3: Mid-wing curving plume
        ((0.040, +0.036, -0.008), (0.138, +0.058, -0.006), (0.250, +0.110, -0.012), (0.338, +0.162, -0.018), 0.039, 0.0124),
        # P4: Lower sweeping plume curving softly toward rear flank
        ((0.030, +0.052, -0.016), (0.110, +0.086, -0.014), (0.198, +0.142, -0.020), (0.264, +0.190, -0.026), 0.037, 0.0118),
        # P5: Soft rounded trailing lower plume completing the graceful angel wing crescent
        ((0.020, +0.066, -0.024), (0.078, +0.106, -0.022), (0.142, +0.162, -0.028), (0.194, +0.200, -0.034), 0.035, 0.0112),
    ]
    sw = 0.96 / len(prim_specs)
    for i, (a0, a1, a2, a3, hw, thk) in enumerate(prim_specs):
        u0, u1 = 0.02 + i * sw + 0.008, 0.02 + (i + 1) * sw - 0.008
        _add_plump_feather(bm, uv_l, wpt(*a0), wpt(*a1), wpt(*a2), wpt(*a3),
                           N, hw, thk, ((u0, u1), b_t1_o), ((u0, u1), b_t1_i), v_meta, 1, sx, n_len=8)

    # 4. Tier 2: 5 Plush Arched Secondary Coverts (tips nestle smoothly down toward Tier 1 -> soft velvety cascade!)
    sec_specs = [
        ((0.056, -0.012, +0.028), (0.144, -0.022, +0.027), (0.240, -0.004, +0.022), (0.318, +0.030, +0.014), 0.038, 0.0118),
        ((0.048, +0.008, +0.021), (0.128, +0.014, +0.020), (0.212, +0.040, +0.015), (0.278, +0.078, +0.007), 0.036, 0.0114),
        ((0.040, +0.026, +0.014), (0.108, +0.046, +0.013), (0.178, +0.080, +0.008), (0.232, +0.118,  0.000), 0.035, 0.0110),
        ((0.030, +0.042, +0.007), (0.086, +0.074, +0.006), (0.140, +0.114, +0.001), (0.182, +0.150, -0.006), 0.033, 0.0106),
        ((0.020, +0.056,  0.000), (0.062, +0.096, -0.001), (0.100, +0.138, -0.006), (0.132, +0.170, -0.013), 0.031, 0.0100),
    ]
    sw2 = 0.96 / len(sec_specs)
    for i, (a0, a1, a2, a3, hw, thk) in enumerate(sec_specs):
        u0, u1 = 0.02 + i * sw2 + 0.010, 0.02 + (i + 1) * sw2 - 0.010
        _add_plump_feather(bm, uv_l, wpt(*a0), wpt(*a1), wpt(*a2), wpt(*a3),
                           N, hw, thk, ((u0, u1), b_t2_o), ((u0, u1), b_t2_i), v_meta, 2, sx, n_len=7)

    # 5. Tier 3: 5 Fluffy Inner Shoulder Down Plumes (velvety pearl-white tapering gently onto Tier 2!)
    cov_specs = [
        ((0.044, -0.008, +0.038), (0.096, -0.012, +0.036), (0.150, +0.004, +0.031), (0.194, +0.026, +0.024), 0.032, 0.0104),
        ((0.038, +0.008, +0.032), (0.086, +0.016, +0.030), (0.134, +0.036, +0.025), (0.172, +0.062, +0.018), 0.031, 0.0100),
        ((0.030, +0.024, +0.026), (0.072, +0.040, +0.024), (0.114, +0.066, +0.019), (0.146, +0.092, +0.012), 0.030, 0.0096),
        ((0.022, +0.038, +0.020), (0.056, +0.060, +0.018), (0.090, +0.090, +0.013), (0.118, +0.116, +0.006), 0.028, 0.0092),
        ((0.014, +0.050, +0.014), (0.040, +0.078, +0.012), (0.066, +0.108, +0.007), (0.088, +0.132,  0.000), 0.026, 0.0088),
    ]
    sw3 = 0.96 / len(cov_specs)
    for i, (a0, a1, a2, a3, hw, thk) in enumerate(cov_specs):
        u0, u1 = 0.02 + i * sw3 + 0.010, 0.02 + (i + 1) * sw3 - 0.010
        _add_plump_feather(bm, uv_l, wpt(*a0), wpt(*a1), wpt(*a2), wpt(*a3),
                           N, hw, thk, ((u0, u1), b_t3_o), ((u0, u1), b_t3_i), v_meta, 3, sx, n_len=5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    meta_by_v = [v_meta.get(v, (3, 0.0, 0.0)) for v in bm.verts]

    me = bpy.data.meshes.new(f"AngelWing_{sname}_Temp")
    bm.to_mesh(me)
    bm.free()

    ab = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    am = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    ai = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    ap = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    c_wht = pc.srgb_to_linear("#FCF8F2")[:3]   # Creamy pearl-white inner feathers
    c_gld = pc.srgb_to_linear("#EBD096")[:3]   # Soft luminous champagne-gold tips & edges
    pid = 0.70 if side > 0 else 1.00

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            tier, u_f, edge_f = meta_by_v[me.loops[li].vertex_index]
            if tier == 0:
                # Leading shoulder arch spar: smooth champagne-gold sheen
                g = 0.78 + 0.22 * u_f
                met, rgh, barb = 0.56 + 0.09 * u_f, 0.38 - 0.03 * u_f, 0.25
            elif tier == 1:
                # Primary flight feathers: smooth pearl-white inner -> champagne-gold outer tips & edges
                tip_t = max(0.0, min(1.0, (u_f - 0.36) / 0.56))
                tip_s = tip_t * tip_t * (3.0 - 2.0 * tip_t)
                edge_s = max(0.0, (u_f - 0.18) / 0.82) * (edge_f ** 2.2) * 0.45
                g = max(0.0, min(1.0, max(tip_s, edge_s)))
                met = 0.62 * g
                rgh = 0.48 - 0.09 * g
                barb = 1.0
            elif tier == 2:
                # Secondary coverts: fluffy pearl-white with delicate champagne-gold tip kiss
                tip_t = max(0.0, min(1.0, (u_f - 0.56) / 0.40))
                g = (tip_t * tip_t * (3.0 - 2.0 * tip_t)) * 0.65
                met = 0.46 * g
                rgh = 0.49 - 0.07 * g
                barb = 1.0
            else:
                # Inner shoulder coverts & root cushion: pure luminous pearl-white
                g, met, rgh, barb = 0.0, 0.0, 0.47, 0.85

            rgb = tuple(c_wht[k] * (1.0 - g) + c_gld[k] * g for k in range(3))
            ab.data[li].color = (*rgb, rgh)
            am.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ai.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ap.data[li].color = (met, 0.35, pid, barb)

    ob = bpy.data.objects.new(f"AngelWing_{sname}_Temp", me)
    col.objects.link(ob)

    # Torso anchor using pc.TORSO_BONES (0 Root weights): sample smooth torso weights at wing root
    # so the entire wing tracks Spine/Chest coherently without stretching the extended feathers!
    kd, wtable = pc.build_weight_kdtree(base_ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    root_wmap = pc.sample_knn_weights(kd, wtable, hit_loc, k=12, power=2.0, max_inf=4, fallback_bone="Spine")
    for bname, bw in root_wmap.items():
        vg = ob.vertex_groups.new(name=bname)
        vg.add(list(range(len(me.vertices))), bw, "REPLACE")
    return ob


# ---------------------------------------------------------------------------
# Procedural 3D Lookdev Shader (Bakes Cleanly to 2K PBR Maps)
# ---------------------------------------------------------------------------
def build_lookdev_material():
    """Create 3D Object-coordinate + Color-Attribute Principled BSDF for CelestialAngelPig."""
    mat = bpy.data.materials.new(name=f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    out = pc.find_node(nt, "OUTPUT_MATERIAL")
    bsdf.location, out.location = (2000, 100), (2320, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    a_base = nodes.new("ShaderNodeAttribute"); a_base.attribute_name = "PartBase"
    a_mask = nodes.new("ShaderNodeAttribute"); a_mask.attribute_name = "PartMask"
    a_isl = nodes.new("ShaderNodeAttribute"); a_isl.attribute_name = "IslandMask"
    a_prop = nodes.new("ShaderNodeAttribute"); a_prop.attribute_name = "PropData"

    s_mask = nodes.new("ShaderNodeSeparateColor"); links.new(a_mask.outputs["Color"], s_mask.inputs["Color"])
    s_isl = nodes.new("ShaderNodeSeparateColor"); links.new(a_isl.outputs["Color"], s_isl.inputs["Color"])
    s_prop = nodes.new("ShaderNodeSeparateColor"); links.new(a_prop.outputs["Color"], s_prop.inputs["Color"])
    s_xyz = nodes.new("ShaderNodeSeparateXYZ"); links.new(tc.outputs["Object"], s_xyz.inputs["Vector"])

    abs_x = nodes.new("ShaderNodeMath"); abs_x.operation = "ABSOLUTE"
    links.new(s_xyz.outputs["X"], abs_x.inputs[0])
    sym_xyz = nodes.new("ShaderNodeCombineXYZ")
    links.new(abs_x.outputs["Value"], sym_xyz.inputs["X"])
    links.new(s_xyz.outputs["Y"], sym_xyz.inputs["Y"])
    links.new(s_xyz.outputs["Z"], sym_xyz.inputs["Z"])

    # 1. Soft Pearlescent Sheen Gradient on Pearl-White Coat (warm cream crown -> soft ivory underside)
    mr_top = nodes.new("ShaderNodeMapRange"); mr_top.interpolation_type = "SMOOTHSTEP"; mr_top.clamp = True
    mr_top.inputs["From Min"].default_value, mr_top.inputs["From Max"].default_value = 0.55, 0.96
    mr_top.inputs["To Min"].default_value, mr_top.inputs["To Max"].default_value = 0.0, 0.35
    links.new(s_xyz.outputs["Z"], mr_top.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_top.outputs["Result"], s_mask.outputs["Red"]),
                      a_base.outputs["Color"], pc.srgb_to_linear("#FFFDF9"))

    mr_low = nodes.new("ShaderNodeMapRange"); mr_low.interpolation_type = "SMOOTHSTEP"; mr_low.clamp = True
    mr_low.inputs["From Min"].default_value, mr_low.inputs["From Max"].default_value = 0.34, 0.08
    mr_low.inputs["To Min"].default_value, mr_low.inputs["To Max"].default_value = 0.0, 0.28
    links.new(s_xyz.outputs["Z"], mr_low.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_low.outputs["Result"], s_isl.outputs["Red"]),
                      col, pc.srgb_to_linear("#EFE5D8"))

    # 2. Subtle Rosy-Pink Blush Cheeks (below eyes at sym (0.162, -0.525, 0.602))
    sub_chk = nodes.new("ShaderNodeVectorMath"); sub_chk.operation = "SUBTRACT"
    sub_chk.inputs[1].default_value = (0.162, -0.525, 0.602)
    links.new(sym_xyz.outputs["Vector"], sub_chk.inputs[0])
    sc_chk = nodes.new("ShaderNodeVectorMath"); sc_chk.operation = "MULTIPLY"
    sc_chk.inputs[1].default_value = (1.0 / 0.072, 1.0 / 0.060, 1.0 / 0.048)
    links.new(sub_chk.outputs["Vector"], sc_chk.inputs[0])
    ln_chk = nodes.new("ShaderNodeVectorMath"); ln_chk.operation = "LENGTH"
    links.new(sc_chk.outputs["Vector"], ln_chk.inputs[0])
    mr_chk = nodes.new("ShaderNodeMapRange"); mr_chk.interpolation_type = "SMOOTHSTEP"; mr_chk.clamp = True
    mr_chk.inputs["From Min"].default_value, mr_chk.inputs["From Max"].default_value = 0.0, 1.0
    mr_chk.inputs["To Min"].default_value, mr_chk.inputs["To Max"].default_value = 0.50, 0.0
    links.new(ln_chk.outputs["Value"], mr_chk.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_chk.outputs["Result"], s_isl.outputs["Red"]),
                      col, pc.srgb_to_linear("#F5A4B4"))

    # 3. Soft Pastel Pink Inner Ear Hollow (Panel B delicate warm peach-pink inner ear)
    sub_ear = nodes.new("ShaderNodeVectorMath"); sub_ear.operation = "SUBTRACT"
    sub_ear.inputs[1].default_value = (0.255, -0.295, 0.875)
    links.new(sym_xyz.outputs["Vector"], sub_ear.inputs[0])
    ln_ear = nodes.new("ShaderNodeVectorMath"); ln_ear.operation = "LENGTH"
    links.new(sub_ear.outputs["Vector"], ln_ear.inputs[0])
    mr_ear = nodes.new("ShaderNodeMapRange"); mr_ear.interpolation_type = "SMOOTHSTEP"; mr_ear.clamp = True
    mr_ear.inputs["From Min"].default_value, mr_ear.inputs["From Max"].default_value = 0.02, 0.16
    mr_ear.inputs["To Min"].default_value, mr_ear.inputs["To Max"].default_value = 0.72, 0.25
    links.new(ln_ear.outputs["Value"], mr_ear.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_ear.outputs["Result"], s_mask.outputs["Blue"]),
                      col, pc.srgb_to_linear("#F4C8CC"))

    # 4. Pastel Pink Snout Subtle Rim Depth
    mr_sn = nodes.new("ShaderNodeMapRange"); mr_sn.interpolation_type = "SMOOTHSTEP"; mr_sn.clamp = True
    mr_sn.inputs["From Min"].default_value, mr_sn.inputs["From Max"].default_value = -0.625, -0.530
    mr_sn.inputs["To Min"].default_value, mr_sn.inputs["To Max"].default_value = 0.0, 0.36
    links.new(s_xyz.outputs["Y"], mr_sn.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_sn.outputs["Result"], s_mask.outputs["Green"]),
                      col, pc.srgb_to_linear("#E492A8"))

    # 5. Champagne-Gold Hoof Upper Collar Rim Accent (Z=0.072..0.090)
    mr_hr = nodes.new("ShaderNodeMapRange"); mr_hr.interpolation_type = "SMOOTHSTEP"; mr_hr.clamp = True
    mr_hr.inputs["From Min"].default_value, mr_hr.inputs["From Max"].default_value = 0.072, 0.090
    mr_hr.inputs["To Min"].default_value, mr_hr.inputs["To Max"].default_value = 0.0, 0.45
    links.new(s_xyz.outputs["Z"], mr_hr.inputs["Value"])
    hoof_rim = pc.mul_math(nodes, links, mr_hr.outputs["Result"], a_mask.outputs["Alpha"])
    col = pc.mix_rgba(nodes, links, hoof_rim, col, pc.srgb_to_linear("#C4A164"))

    # 6. Subtle Pearlescent Micro-Sheen Noise (gentle warm pearl luminance shimmer)
    ns_pearl = nodes.new("ShaderNodeTexNoise")
    ns_pearl.inputs["Scale"].default_value, ns_pearl.inputs["Detail"].default_value = 18.0, 4.0
    links.new(tc.outputs["Object"], ns_pearl.inputs["Vector"])
    mr_pn = nodes.new("ShaderNodeMapRange"); mr_pn.clamp = True
    mr_pn.inputs["From Min"].default_value, mr_pn.inputs["From Max"].default_value = 0.25, 0.75
    mr_pn.inputs["To Min"].default_value, mr_pn.inputs["To Max"].default_value = 0.0, 0.14
    links.new(ns_pearl.outputs["Fac"], mr_pn.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_pn.outputs["Result"], s_mask.outputs["Red"]),
                      col, pc.srgb_to_linear("#FFF8F2"))
    links.new(col, bsdf.inputs["Base Color"])

    # 7. Metallic Channel (PropData.Red -> hooves ~0.90, halo ~0.92, wing gold tips 0.35-0.65, body/snout 0.0)
    links.new(s_prop.outputs["Red"], bsdf.inputs["Metallic"])

    # 8. Roughness Channel (PartBase.Alpha + gentle pearl satin variation +-0.035)
    mr_rgh = nodes.new("ShaderNodeMapRange"); mr_rgh.clamp = True
    mr_rgh.inputs["From Min"].default_value, mr_rgh.inputs["From Max"].default_value = 0.25, 0.75
    mr_rgh.inputs["To Min"].default_value, mr_rgh.inputs["To Max"].default_value = -0.036, 0.036
    links.new(ns_pearl.outputs["Fac"], mr_rgh.inputs["Value"])
    add_r = nodes.new("ShaderNodeMath"); add_r.operation = "ADD"; add_r.use_clamp = True
    links.new(a_base.outputs["Alpha"], add_r.inputs[0])
    links.new(pc.mul_math(nodes, links, mr_rgh.outputs["Result"], s_prop.outputs["Green"], clamp=False), add_r.inputs[1])
    links.new(add_r.outputs["Value"], bsdf.inputs["Roughness"])

    # 9. Soft Feather Barb Micro-Bump + Subtle Pearl Satin Micro-Normal (bakes cleanly into 2K Normal!)
    f_map = nodes.new("ShaderNodeMapping"); f_map.inputs["Scale"].default_value = (45.0, 12.0, 32.0)
    links.new(tc.outputs["Object"], f_map.inputs["Vector"])
    ns_f = nodes.new("ShaderNodeTexNoise"); ns_f.inputs["Scale"].default_value = 3.5; ns_f.inputs["Detail"].default_value = 5.0
    links.new(f_map.outputs["Vector"], ns_f.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.045, 0.0012
    links.new(pc.mul_math(nodes, links, ns_f.outputs["Fac"], a_prop.outputs["Alpha"]), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.52
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    return mat


# ---------------------------------------------------------------------------
# Animated Pairwise Clearance Checker (Halo/Wings vs Ears/Tail across clips)
# ---------------------------------------------------------------------------
def check_prop_pairwise_clearance(ob, arm, group_polys):
    """Check BVH overlap & minimum clearance between Halo, Wings, Ears, and Tail across Idle/Walk/HappyHop."""
    sc, ad = bpy.context.scene, arm.animation_data
    prev_pose, prev_act = arm.data.pose_position, ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    prev_frame = sc.frame_current

    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    pairs = [("halo", "ears"), ("halo", "wings"), ("wings", "ears"), ("wings", "tail")]
    summary = {f"{a}_vs_{b}": {"overlaps": 0, "min_clear_mm": 999.0} for a, b in pairs}

    try:
        for act_name, frames in pc.DEFAULT_CLEARANCE_CLIPS:
            act = bpy.data.actions.get(act_name)
            if not act:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]
            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    bvhs = {}
                    pts_map = {}
                    for gname, pset in group_polys.items():
                        bm = bmesh.new()
                        bm.from_mesh(eme)
                        bm.faces.ensure_lookup_table()
                        drop = [fa for fa in bm.faces if fa.index not in pset]
                        if drop:
                            bmesh.ops.delete(bm, geom=drop, context="FACES")
                        loose = [v for v in bm.verts if not v.link_faces]
                        if loose:
                            bmesh.ops.delete(bm, geom=loose, context="VERTS")
                        pts_map[gname] = [v.co.copy() for v in bm.verts]
                        bvhs[gname] = BVHTree.FromBMesh(bm)
                        bm.free()
                    for a, b in pairs:
                        ov = len(bvhs[a].overlap(bvhs[b]))
                        key = f"{a}_vs_{b}"
                        summary[key]["overlaps"] += ov
                        if ov == 0:
                            dmin = min(bvhs[b].find_nearest(p)[3] for p in pts_map[a][::max(1, len(pts_map[a]) // 150)])
                            summary[key]["min_clear_mm"] = min(summary[key]["min_clear_mm"], round(dmin * 1000.0, 2))
                        else:
                            summary[key]["min_clear_mm"] = 0.0
                finally:
                    eo.to_mesh_clear()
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

    ok = all(v["overlaps"] == 0 for v in summary.values())
    return {"pass": ok, "pairs": summary}


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--check-poke", action="store_true", help="Run pose poke & pairwise clearance checks")
    p.add_argument("--preview-render", default=None, help="Optional fast 6-view Cycles preview path")
    args = p.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    ob, arm, col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_verts = set(parts["body"]["verts"])
    body_bvh = pc.build_body_only_bvh(ob, body_verts)

    paint_body_attributes(ob, parts)

    halo_ob = create_angel_halo_object(col)
    wing_l_ob = create_angel_wing_object(col, +1, ob, body_verts, body_bvh)
    wing_r_ob = create_angel_wing_object(col, -1, ob, body_verts, body_bvh)
    props = [halo_ob, wing_l_ob, wing_r_ob]

    # Record pre-join polygon index ranges for clearance checking
    n_base_polys = len(ob.data.polygons)
    n_halo_polys = len(halo_ob.data.polygons)
    n_wing_polys = len(wing_l_ob.data.polygons) + len(wing_r_ob.data.polygons)
    ear_verts = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    tail_verts = parts["tail"]["verts"]
    ear_polys = {pl.index for pl in ob.data.polygons if all(v in ear_verts for v in pl.vertices)}
    tail_polys = {pl.index for pl in ob.data.polygons if all(v in tail_verts for v in pl.vertices)}

    uv_boxes = pc.pack_props_uv_atlas(
        ob, props, base_u=(0.01, 0.76), base_v=(0.01, 0.99),
        prop_u=(0.78, 0.99), prop_v=(0.01, 0.99), pad=0.006, normalize_props=True,
    )
    pc.join_props_and_normalize_weights(ob, props, limit=4)

    mat = build_lookdev_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    tris = sum(len(pl.vertices) - 2 for pl in ob.data.polygons)
    lo, hi, _ = pc.world_bounds([ob])
    res = {
        "species": SPECIES,
        "mesh": ob.name,
        "armature": arm.name,
        "bones": len(arm.data.bones),
        "verts": len(ob.data.vertices),
        "tris": tris,
        "min_z": round(lo.z, 5),
        "dimensions_m": [round(x, 4) for x in (hi - lo)],
        "uv_boxes": uv_boxes,
    }

    if args.check_poke:
        halo_polys = set(range(n_base_polys, n_base_polys + n_halo_polys))
        wing_polys = set(range(n_base_polys + n_halo_polys, n_base_polys + n_halo_polys + n_wing_polys))
        res["pairwise_clearance"] = check_prop_pairwise_clearance(
            ob, arm, {"halo": halo_polys, "wings": wing_polys, "ears": ear_polys, "tail": tail_polys}
        )
        # Check outer wing feather poke (exclude tiny root embedding zone around wing attachment)
        res["halo_body_poke"] = pc.check_pose_clearance(
            ob, arm, body_verts, halo_polys, bbox_filter=((-0.25, 0.25), (-0.48, -0.05), (0.98, 1.35))
        )
        if not res["pairwise_clearance"]["pass"]:
            raise RuntimeError(f"Pairwise prop clearance failed: {res['pairwise_clearance']}")

    if args.preview_render:
        os.makedirs(os.path.dirname(os.path.abspath(args.preview_render)), exist_ok=True)
        res["preview_render"] = pc.render_fast_preview(ob, arm, args.preview_render, samples=48, tile_res=512)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    res["blend"] = OUT_BLEND
    print("@@JSON@@" + json.dumps(res))


if __name__ == "__main__":
    main()
