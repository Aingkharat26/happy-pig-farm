"""Build E007 PostmanParcelPig (หมูบุรุษไปรษณีย์, Epic Tier) from NormalPig.blend.

Design spec:
  1. Body: Indigo-blue (#233C73) and warm cream (#F7EAD4) two-tone postal uniform coat
     with crisp cream hem/collar trim, rosy blush cheeks, pastel pink snout, glossy
     black eyes, and dark saddle-leather hooves.
  2. Head prop (Head bone, |X| <= 0.090): Peaked postal cap (indigo crown, navy band,
     glossy visor, gold braid cord) with metallic gold front emblem/badge (Metallic 0.94),
     base embedded 4-5 mm into head crown.
  3. Torso props (pc.TORSO_BONES, 0 Root weights):
     - Leather collar & cross-body satchel strap with metallic brass collar tag/medallion
       and brass shoulder buckle (Metallic 0.93).
     - Leather mailbag/satchel slung on +X (left, hero-facing) flank with brass clasp
       and peeking cream envelopes bearing glossy red wax seals.

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 -P build_postman_parcel_pig.py -- --check-poke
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

SPECIES = "PostmanParcelPig"
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, f"{SPECIES}.blend")


# ---------------------------------------------------------------------------
# Color Attribute Painting on Base Pig Body
# ---------------------------------------------------------------------------
def paint_body_attributes(ob, parts):
    """Paint Face-Corner Color Attributes on base pig mesh:
      - PartBase   : RGB = linear base albedo, A = base roughness
      - PartMask   : R = body/ears/tail coat, G = snout face, B = inner ear hollow, A = hooves
      - IslandMask : R = body, G = ear_l, B = ear_r, A = tail
      - PropData   : R = Metallic, G = roughness noise gate, B = leather bump, A = fabric bump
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

    c_cream = pc.srgb_to_linear("#F7EAD4")[:3]
    c_hoof = pc.srgb_to_linear("#4B3120")[:3]
    c_snout = pc.srgb_to_linear("#F4AAB6")[:3]
    c_nostril = pc.srgb_to_linear("#BC697A")[:3]
    c_eye = pc.srgb_to_linear("#0B080A")[:3]

    snout_v = parts["snout"]["verts"]
    ear_l_v, ear_r_v = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]

    for poly in me.polygons:
        v0 = poly.vertices[0]
        om = orig_mask[poly.loop_start]
        if v0 in eye_v:
            b, m, isl, pr = (*c_eye, 0.06), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)
        elif v0 in hoof_v:
            b, m, isl, pr = (*c_hoof, 0.44), (0, 0, 0, 1), (0, 0, 0, 0), (0, 0.35, 0.4, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                b, m, pr = (*c_snout, 0.28), (0, 1, 0, 0), (0, 0.15, 0, 0)
            else:
                b, m, pr = (*c_nostril, 0.36), (0, 0, 0, 0), (0, 0.15, 0, 0)
            isl = (0, 0, 0, 0)
        elif v0 in ear_l_v or v0 in ear_r_v:
            inner = 1.0 if om[2] > 0.5 else 0.0
            b = (*c_cream, 0.45 if inner else 0.42)
            m = (1.0, 0.0, inner, 0.0)
            isl = (0.0, 1.0 if v0 in ear_l_v else 0.0, 1.0 if v0 in ear_r_v else 0.0, 0.0)
            pr = (0.0, 0.6, 0.0, 0.0)
        elif v0 in tail_v:
            b, m, isl, pr = (*c_cream, 0.42), (1, 0, 0, 0), (0, 0, 0, 1), (0, 0.6, 0, 0)
        else:
            b, m, isl, pr = (*c_cream, 0.44), (1, 0, 0, 0), (1, 0, 0, 0), (0, 0.75, 0, 0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            ab.data[li].color = b
            am.data[li].color = m
            ai.data[li].color = isl
            ap.data[li].color = pr
    me.update()


# ---------------------------------------------------------------------------
# Watertight Manifold Primitives with Local Non-Overlapping UVs
# ---------------------------------------------------------------------------
def _apply_uv_box(faces, uv_l, uv_box):
    """Map faces cleanly into uv_box = ((u0, u1), (v0, v1)) using planar/box projection."""
    (u0, u1), (v0, v1) = uv_box
    pts = [v.co for f in faces for v in f.verts]
    if not pts:
        return
    # Simple per-face dominant-axis projection normalized to the faces' combined bounds
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    bx0, dx = min(xs), max(max(xs) - min(xs), 1e-5)
    by0, dy = min(ys), max(max(ys) - min(ys), 1e-5)
    bz0, dz = min(zs), max(max(zs) - min(zs), 1e-5)
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            p = lp.vert.co
            if az >= ax and az >= ay:
                nu, nv = (p.x - bx0) / dx, (p.y - by0) / dy
            elif ay >= ax:
                nu, nv = (p.x - bx0) / dx, (p.z - bz0) / dz
            else:
                nu, nv = (p.y - by0) / dy, (p.z - bz0) / dz
            lp[uv_l].uv = (u0 + nu * (u1 - u0), v0 + nv * (v1 - v0))


def _add_rounded_box(bm, uv_l, xform, sx, sy, sz, uv_box, face_meta, meta_val, bevel_w=0.006, segs=2):
    """Add a beveled watertight box transformed by xform with clean non-overlapping UVs."""
    prev_faces = set(bm.faces)
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    for v in verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    edges = list({e for v in verts for e in v.link_edges})
    if bevel_w > 1e-5:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=segs, affect="EDGES", clamp_overlap=True)
    new_faces = [f for f in bm.faces if f not in prev_faces]
    ngons = [f for f in new_faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    faces = [f for f in bm.faces if f not in prev_faces]
    all_v = {v for f in faces for v in f.verts}
    for v in all_v:
        v.co = xform @ v.co
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.smooth = True
        face_meta[f] = meta_val
    # Pack 6-side box UVs into 3x2 grid inside uv_box so opposite faces NEVER overlap
    (u0, u1), (v0, v1) = uv_box
    du, dv = (u1 - u0) / 3.0, (v1 - v0) / 2.0
    inv = xform.inverted()
    for f in faces:
        ln = (inv.to_3x3() @ f.normal).normalized()
        ax, ay, az = abs(ln.x), abs(ln.y), abs(ln.z)
        if ax >= ay and ax >= az:
            col_i, row_i = (0 if ln.x >= 0 else 1), 0
        elif ay >= az:
            col_i, row_i = (2 if ln.y >= 0 else 0), (0 if ln.y >= 0 else 1)
        else:
            col_i, row_i = (1 if ln.z >= 0 else 2), 1
        cu0, cu1 = u0 + col_i * du + 0.003, u0 + (col_i + 1) * du - 0.003
        cv0, cv1 = v0 + row_i * dv + 0.003, v0 + (row_i + 1) * dv - 0.003
        for lp in f.loops:
            lp_loc = inv @ lp.vert.co
            if ax >= ay and ax >= az:
                nu, nv = (lp_loc.y / max(sy, 1e-5)) + 0.5, (lp_loc.z / max(sz, 1e-5)) + 0.5
            elif ay >= az:
                nu, nv = (lp_loc.x / max(sx, 1e-5)) + 0.5, (lp_loc.z / max(sz, 1e-5)) + 0.5
            else:
                nu, nv = (lp_loc.x / max(sx, 1e-5)) + 0.5, (lp_loc.y / max(sy, 1e-5)) + 0.5
            nu = max(0.0, min(1.0, nu))
            nv = max(0.0, min(1.0, nv))
            lp[uv_l].uv = (cu0 + nu * (cu1 - cu0), cv0 + nv * (cv1 - cv0))
    return faces


def _add_cylinder_disc(bm, uv_l, xform, r_bot, r_top, height, n_seg, uv_box, face_meta, meta_val):
    """Watertight capped cylinder/frustum with non-overlapping side + top + bottom UVs."""
    rings = []
    for iz, (rad, z) in enumerate([(r_bot, -0.5 * height), (r_top, 0.5 * height)]):
        ring = []
        for s in range(n_seg):
            a = 2.0 * math.pi * (s / n_seg)
            ring.append(bm.verts.new(xform @ Vector((rad * math.cos(a), rad * math.sin(a), z))))
        rings.append(ring)
    vb = bm.verts.new(xform @ Vector((0.0, 0.0, -0.5 * height)))
    vt = bm.verts.new(xform @ Vector((0.0, 0.0, 0.5 * height)))

    (u0, u1), (v0, v1) = uv_box
    v_mid = v0 + 0.55 * (v1 - v0)
    u_mid = 0.5 * (u0 + u1)
    faces = []
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        fu0, fu1 = u0 + (u1 - u0) * (s / n_seg), u0 + (u1 - u0) * ((s + 1) / n_seg)
        f = bm.faces.new((rings[0][s], rings[0][sn], rings[1][sn], rings[1][s]))
        f.smooth = True
        for lp, uv in zip(f.loops, [(fu0, v0), (fu1, v0), (fu1, v_mid - 0.01), (fu0, v_mid - 0.01)]):
            lp[uv_l].uv = uv
        faces.append(f)

        a0, a1 = 2.0 * math.pi * (s / n_seg), 2.0 * math.pi * (sn / n_seg)
        rc_u, rc_v = 0.22 * (u1 - u0), 0.20 * (v1 - v0)
        # Top cap
        ct_u, ct_v = u0 + 0.25 * (u1 - u0), v_mid + 0.22 * (v1 - v0)
        ft = bm.faces.new((rings[1][s], rings[1][sn], vt))
        ft.smooth = True
        for lp, uv in zip(ft.loops, [
            (ct_u + rc_u * math.cos(a0), ct_v + rc_v * math.sin(a0)),
            (ct_u + rc_u * math.cos(a1), ct_v + rc_v * math.sin(a1)),
            (ct_u, ct_v),
        ]):
            lp[uv_l].uv = uv
        faces.append(ft)
        # Bottom cap
        cb_u, cb_v = u_mid + 0.25 * (u1 - u0), v_mid + 0.22 * (v1 - v0)
        fb = bm.faces.new((vb, rings[0][sn], rings[0][s]))
        fb.smooth = True
        for lp, uv in zip(fb.loops, [
            (cb_u, cb_v),
            (cb_u + rc_u * math.cos(a1), cb_v + rc_v * math.sin(a1)),
            (cb_u + rc_u * math.cos(a0), cb_v + rc_v * math.sin(a0)),
        ]):
            lp[uv_l].uv = uv
        faces.append(fb)

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        face_meta[f] = meta_val
    return faces


def _add_surface_strap(bm, uv_l, sample_pts, body_bvh, half_w, in_embed, out_thick, uv_box, face_meta, meta_val, closed_loop=True):
    """Build a watertight leather strap hugging body_bvh with inner face embedded `in_embed` inside body."""
    m = len(sample_pts)
    snapped, norms = [], []
    for p in sample_pts:
        loc, nrm, _, _ = body_bvh.find_nearest(p)
        snapped.append(loc)
        norms.append(nrm.normalized())

    rings = []
    for i in range(m):
        p_prev = snapped[(i - 1) % m] if closed_loop else snapped[max(0, i - 1)]
        p_next = snapped[(i + 1) % m] if closed_loop else snapped[min(m - 1, i + 1)]
        tan = (p_next - p_prev)
        tan = tan.normalized() if tan.length > 1e-6 else Vector((1, 0, 0))
        nrm = norms[i]
        side = tan.cross(nrm)
        side = side.normalized() if side.length > 1e-6 else Vector((0, 0, 1))
        # 6-point rounded cross-section: 2 inner embedded verts, 2 side edges, 2 outer bevel verts
        prof = [
            (-half_w * 0.85, -in_embed),
            (+half_w * 0.85, -in_embed),
            (+half_w, out_thick * 0.68),
            (+half_w * 0.78, out_thick),
            (-half_w * 0.78, out_thick),
            (-half_w, out_thick * 0.68),
        ]
        ring = [bm.verts.new(snapped[i] + side * sw + nrm * sn) for sw, sn in prof]
        rings.append(ring)

    (u0, u1), (v0, v1) = uv_box
    n_p = 6
    n_seg = m if closed_loop else (m - 1)
    faces = []
    for i in range(n_seg):
        in_ = (i + 1) % m
        fv0 = v0 + (v1 - v0) * (0.04 + 0.92 * (i / n_seg))
        fv1 = v0 + (v1 - v0) * (0.04 + 0.92 * ((i + 1) / n_seg))
        for s in range(n_p):
            sn = (s + 1) % n_p
            fu0 = u0 + (u1 - u0) * (s / n_p)
            fu1 = u0 + (u1 - u0) * ((s + 1) / n_p)
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[in_][sn], rings[in_][s]))
            f.smooth = True
            for lp, uv in zip(f.loops, [(fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1)]):
                lp[uv_l].uv = uv
            faces.append(f)

    if not closed_loop:
        # Cap ends with fan triangles (non-zero UV area, embedded inside body/satchel)
        for end_idx, flip, v_cen, v_rim in [
            (0, True, v0, v0 + 0.035 * (v1 - v0)),
            (-1, False, v1, v1 - 0.035 * (v1 - v0)),
        ]:
            r = rings[end_idx]
            cen = sum((v.co for v in r), Vector()) / n_p
            vc = bm.verts.new(cen)
            for s in range(n_p):
                sn = (s + 1) % n_p
                fu0, fu1 = u0 + (u1 - u0) * (s / n_p), u0 + (u1 - u0) * ((s + 1) / n_p)
                verts = (vc, r[sn], r[s]) if flip else (r[s], r[sn], vc)
                uvs = [(0.5 * (fu0 + fu1), v_cen), (fu1, v_rim), (fu0, v_rim)] if flip else [(fu0, v_rim), (fu1, v_rim), (0.5 * (fu0 + fu1), v_cen)]
                f = bm.faces.new(verts)
                f.smooth = True
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_l].uv = uv
                faces.append(f)

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        face_meta[f] = meta_val
    return faces


def _ensure_outward_normals(bm):
    """Guarantee every connected closed island in `bm` has strictly outward normals (positive volume)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    visited = set()
    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        visited.add(v.index)
        comp = []
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in visited:
                    visited.add(o.index)
                    stack.append(o)
        faces = list({f for x in comp for f in x.link_faces})
        vol = 0.0
        for f in faces:
            vs = f.verts
            v0 = vs[0].co
            for i in range(1, len(vs) - 1):
                vol += v0.dot(vs[i].co.cross(vs[i + 1].co)) / 6.0
        if vol < 0.0:
            bmesh.ops.reverse_faces(bm, faces=faces)


def _finalize_prop_mesh(name, bm, face_meta, col):
    """Convert bmesh to Blender mesh object with unified 4 Color Attributes."""
    _ensure_outward_normals(bm)
    bm.faces.ensure_lookup_table()
    meta_by_poly = [face_meta.get(f, ((0.5, 0.5, 0.5), 0.5, 0.0, 0.2, 0.0, 0.0)) for f in bm.faces]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    ab = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    am = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    ai = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    ap = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    for pi, poly in enumerate(me.polygons):
        rgb, rgh, met, rnoise, lbump, fbump = meta_by_poly[pi]
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            ab.data[li].color = (*rgb, rgh)
            am.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ai.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ap.data[li].color = (met, rnoise, lbump, fbump)

    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 1: Peaked Postal Cap with Metallic Gold Emblem (Head bone, |X|<=0.085)
# ---------------------------------------------------------------------------
def create_postal_cap_object(col, body_bvh):
    """Peaked postal officer cap perched on crown apex, |X| <= 0.085, base embedded 5mm."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    face_meta = {}

    m_indigo = (pc.srgb_to_linear("#253E78")[:3], 0.56, 0.0, 0.35, 0.0, 1.0)
    m_navy = (pc.srgb_to_linear("#18274B")[:3], 0.50, 0.0, 0.30, 0.0, 0.8)
    m_visor = (pc.srgb_to_linear("#141C2E")[:3], 0.16, 0.0, 0.10, 0.0, 0.0)
    m_gold = (pc.srgb_to_linear("#F7D358")[:3], 0.17, 0.94, 0.12, 0.0, 0.0)
    m_cream = (pc.srgb_to_linear("#F7ECD6")[:3], 0.52, 0.0, 0.25, 0.0, 0.7)

    # Cap frame centered on crown apex (0, -0.295, 0.962), pitched slightly forward (-7 deg around X)
    cap_origin = Vector((0.0, -0.295, 0.962))
    cap_rot = Euler((math.radians(-7.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    cap_xf = Matrix.Translation(cap_origin) @ cap_rot

    # 1. Lofted Cap Band + Flared Officer Crown (strictly |X| <= 0.084!)
    # Stations: (z_local, rx, ry, y_shift, meta)
    stations = [
        (-0.014, 0.068, 0.076,  0.000, m_navy),    # Deeply embedded base (5-12mm inside crown)
        ( 0.006, 0.070, 0.079,  0.000, m_navy),    # Lower band
        ( 0.022, 0.071, 0.080,  0.000, m_navy),    # Upper band
        ( 0.028, 0.074, 0.083, -0.002, m_indigo),  # Crown flare start
        ( 0.056, 0.083, 0.094, -0.006, m_indigo),  # Flared officer crown rim (max |X| = 0.083!)
        ( 0.072, 0.080, 0.090, -0.005, m_cream),   # Piping rim edge
        ( 0.080, 0.064, 0.072, -0.003, m_indigo),  # Crown top taper
        ( 0.084, 0.032, 0.036, -0.002, m_indigo),  # Crown top dome
    ]
    n_seg = 24
    rings = []
    for iz, (zl, rx, ry, ys, _mt) in enumerate(stations):
        ring = []
        for s in range(n_seg):
            a = 2.0 * math.pi * (s / n_seg)
            # Subtle officer cap front peak lift at -Y (sin(a) < 0)
            front_lift = 0.009 * max(0.0, -math.sin(a)) * (iz / (len(stations) - 1))
            pt = Vector((rx * math.cos(a), ry * math.sin(a) + ys, zl + front_lift))
            wpt = cap_xf @ pt
            # For bottom ring, guarantee 5mm embedding into crown surface
            if iz == 0:
                loc, nrm, _, _ = body_bvh.find_nearest(wpt)
                if (wpt - loc).dot(nrm) > -0.005:
                    wpt = loc - nrm.normalized() * 0.006
            ring.append(bm.verts.new(wpt))
        rings.append(ring)

    v_top = bm.verts.new(cap_xf @ Vector((0.0, -0.002, 0.086)))
    v_bot = bm.verts.new(cap_xf @ Vector((0.0, 0.0, -0.018)))

    cap_faces = []
    for iz in range(len(rings) - 1):
        mt = stations[iz][4] if iz < 2 else (m_cream if iz == 4 else m_indigo)
        fv0 = 0.02 + 0.48 * (iz / (len(rings) - 1))
        fv1 = 0.02 + 0.48 * ((iz + 1) / (len(rings) - 1))
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            fu0, fu1 = 0.02 + 0.96 * (s / n_seg), 0.02 + 0.96 * ((s + 1) / n_seg)
            f = bm.faces.new((rings[iz][s], rings[iz][sn], rings[iz + 1][sn], rings[iz + 1][s]))
            f.smooth = True
            for lp, uv in zip(f.loops, [(fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1)]):
                lp[uv_l].uv = uv
            face_meta[f] = mt
            cap_faces.append(f)

    for s in range(n_seg):
        sn = (s + 1) % n_seg
        a0, a1 = 2.0 * math.pi * (s / n_seg), 2.0 * math.pi * (sn / n_seg)
        ft = bm.faces.new((rings[-1][s], rings[-1][sn], v_top))
        ft.smooth = True
        for lp, uv in zip(ft.loops, [
            (0.25 + 0.18 * math.cos(a0), 0.62 + 0.08 * math.sin(a0)),
            (0.25 + 0.18 * math.cos(a1), 0.62 + 0.08 * math.sin(a1)),
            (0.25, 0.62),
        ]):
            lp[uv_l].uv = uv
        face_meta[ft] = m_indigo
        cap_faces.append(ft)

        fb = bm.faces.new((v_bot, rings[0][sn], rings[0][s]))
        fb.smooth = True
        for lp, uv in zip(fb.loops, [
            (0.75, 0.62),
            (0.75 + 0.18 * math.cos(a1), 0.62 + 0.08 * math.sin(a1)),
            (0.75 + 0.18 * math.cos(a0), 0.62 + 0.08 * math.sin(a0)),
        ]):
            lp[uv_l].uv = uv
        face_meta[fb] = m_navy
        cap_faces.append(fb)
    bmesh.ops.recalc_face_normals(bm, faces=cap_faces)

    # 2. Metallic Gold Braid Cord wrapping cap band at z_local = 0.024 (clear of band wall)
    cord_rings = []
    n_c, n_cs = 24, 8
    for i in range(n_c):
        th = 2.0 * math.pi * (i / n_c)
        cx, cy = 0.0750 * math.cos(th), 0.0840 * math.sin(th)
        out_v = Vector((math.cos(th), math.sin(th), 0.0)).normalized()
        ring = []
        for j in range(n_cs):
            ph = 2.0 * math.pi * (j / n_cs)
            p = Vector((cx, cy, 0.024)) + out_v * (0.0046 * math.cos(ph)) + Vector((0, 0, 0.0046 * math.sin(ph)))
            ring.append(bm.verts.new(cap_xf @ p))
        cord_rings.append(ring)
    cord_faces = []
    for i in range(n_c):
        in_ = (i + 1) % n_c
        u0, u1 = 0.02 + 0.96 * (i / n_c), 0.02 + 0.96 * ((i + 1) / n_c)
        for j in range(n_cs):
            jn = (j + 1) % n_cs
            v0, v1 = 0.72 + 0.07 * (j / n_cs), 0.72 + 0.07 * ((j + 1) / n_cs)
            f = bm.faces.new((cord_rings[i][j], cord_rings[in_][j], cord_rings[in_][jn], cord_rings[i][jn]))
            f.smooth = True
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_l].uv = uv
            face_meta[f] = m_gold
            cord_faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=cord_faces)

    # 3. Glossy Peaked Visor / Bill curving forward over forehead (|X| <= 0.070)
    visor_xf = cap_xf @ Matrix.Translation((0.0, -0.098, 0.004)) @ Euler((math.radians(15.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    _add_cylinder_disc(bm, uv_l, visor_xf @ Matrix.Diagonal((1.0, 0.78, 1.0, 1.0)),
                       0.068, 0.064, 0.011, 20, ((0.02, 0.48), (0.81, 0.98)), face_meta, m_visor)

    # 4. Metallic Gold Postal Emblem / Badge on front of cap crown (Metallic 0.94!)
    badge_xf = cap_xf @ Matrix.Translation((0.0, -0.089, 0.049)) @ Euler((math.radians(76.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    _add_cylinder_disc(bm, uv_l, badge_xf, 0.022, 0.018, 0.011, 16, ((0.52, 0.76), (0.81, 0.98)), face_meta, m_gold)
    # Embossed winged-envelope bar across badge center
    bar_xf = cap_xf @ Matrix.Translation((0.0, -0.094, 0.050)) @ Euler((math.radians(-14.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    _add_rounded_box(bm, uv_l, bar_xf, 0.034, 0.010, 0.012, ((0.78, 0.98), (0.81, 0.98)), face_meta, m_gold, bevel_w=0.0025, segs=2)

    ob = _finalize_prop_mesh("PostalCap_Temp", bm, face_meta, col)
    pc.assign_rigid_bone_weights(ob, "Head")
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 2: Leather Collar, Cross-Body Strap & Metallic Brass Collar Tag/Buckle
# ---------------------------------------------------------------------------
def create_collar_and_strap_object(col, base_ob, body_verts, body_bvh):
    """Leather postal collar + metallic brass front collar tag + cross-body satchel strap & buckle."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    face_meta = {}

    m_leather = (pc.srgb_to_linear("#784020")[:3], 0.48, 0.0, 0.35, 1.0, 0.0)
    m_brass = (pc.srgb_to_linear("#F2C750")[:3], 0.18, 0.93, 0.12, 0.0, 0.0)

    # 1. Leather Collar hugging neck/chest perimeter (safely clear of Head bend & front leg armpits)
    n_col = 32
    collar_pts = []
    for i in range(n_col):
        th = 2.0 * math.pi * (i / n_col)
        x = 0.34 * math.sin(th)
        z_c = 0.67 + 0.22 * math.cos(th)
        y_c = -0.12 - 0.14 * (0.5 - 0.5 * math.cos(th))
        collar_pts.append(Vector((x, y_c, z_c)))
    _add_surface_strap(bm, uv_l, collar_pts, body_bvh, half_w=0.017, in_embed=0.005, out_thick=0.028,
                       uv_box=((0.02, 0.30), (0.02, 0.98)), face_meta=face_meta, meta_val=m_leather, closed_loop=True)

    # 2. Over-the-Back Leather Satchel Strap (open arch from +X mailbag over upper back into -X flank,
    #    Y >= 0.00 and Z >= 0.48 -> 0 collar overlap, 0 leg poke in Walk/HappyHop, 0 floating!)
    strap_raw = [
        Vector(( 0.32,  0.04, 0.61)),  # Embedded into +X mailbag top rim
        Vector(( 0.31,  0.04, 0.69)),
        Vector(( 0.23,  0.04, 0.78)),
        Vector(( 0.08,  0.04, 0.82)),
        Vector((-0.08,  0.04, 0.82)),
        Vector((-0.23,  0.04, 0.78)),
        Vector((-0.32,  0.04, 0.66)),
        Vector((-0.32,  0.04, 0.54)),  # Anchored into -X flank (above leg socket)
    ]
    strap_pts = []
    for i in range(len(strap_raw) - 1):
        for k in range(3):
            t = k / 3.0
            strap_pts.append(strap_raw[i].lerp(strap_raw[i + 1], t))
    strap_pts.append(strap_raw[-1])
    _add_surface_strap(bm, uv_l, strap_pts, body_bvh, half_w=0.017, in_embed=0.006, out_thick=0.022,
                       uv_box=((0.34, 0.62), (0.02, 0.98)), face_meta=face_meta, meta_val=m_leather, closed_loop=False)

    # 3. Metallic Brass Collar Tag / Medallion anchored directly on front-bottom of leather collar
    loc_tag, nrm_tag, _, _ = body_bvh.find_nearest(collar_pts[n_col // 2])
    nrm_tag = nrm_tag.normalized()
    up_t = (Vector((0, 0, 1)) - nrm_tag * nrm_tag.z).normalized()
    rt_t = up_t.cross(nrm_tag).normalized()
    tag_rot = Matrix((rt_t, up_t, nrm_tag)).transposed().to_4x4()
    # Brass collar loop/clasp embedded cleanly into collar & chest
    clasp_pos = loc_tag + nrm_tag * 0.022 + up_t * 0.026
    _add_rounded_box(bm, uv_l, Matrix.Translation(clasp_pos) @ tag_rot,
                     0.024, 0.020, 0.022, ((0.66, 0.98), (0.02, 0.32)), face_meta, m_brass, bevel_w=0.003, segs=2)
    # Main Brass Collar Tag Medallion (Metallic 0.93)
    tag_pos = loc_tag + nrm_tag * 0.032 - up_t * 0.006
    _add_cylinder_disc(bm, uv_l, Matrix.Translation(tag_pos) @ tag_rot,
                       0.033, 0.029, 0.014, 20, ((0.66, 0.98), (0.35, 0.66)), face_meta, m_brass)
    # Raised inner brass crest boss
    boss_pos = tag_pos + nrm_tag * 0.006
    _add_cylinder_disc(bm, uv_l, Matrix.Translation(boss_pos) @ tag_rot,
                       0.016, 0.012, 0.008, 12, ((0.66, 0.82), (0.69, 0.98)), face_meta, m_brass)

    # 4. Metallic Brass Shoulder Buckle on +X upper satchel strap (visible in Hero_34!)
    loc_bk, nrm_bk, _, _ = body_bvh.find_nearest(Vector((0.28, 0.03, 0.72)))
    nrm_bk = nrm_bk.normalized()
    up_b = (Vector((0, 0, 1)) - nrm_bk * nrm_bk.z).normalized()
    rt_b = up_b.cross(nrm_bk).normalized()
    bk_rot = Matrix((rt_b, up_b, nrm_bk)).transposed().to_4x4()
    _add_rounded_box(bm, uv_l, Matrix.Translation(loc_bk + nrm_bk * 0.022) @ bk_rot,
                     0.038, 0.030, 0.018, ((0.83, 0.98), (0.69, 0.98)), face_meta, m_brass, bevel_w=0.003, segs=2)

    ob = _finalize_prop_mesh("CollarStrap_Temp", bm, face_meta, col)
    pc.transfer_knn_weights(ob, base_ob, body_verts, allowed_bones=pc.TORSO_BONES, k=10, power=2.0, max_inf=4)
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 3: Leather Mailbag/Satchel + Peeking Envelopes with Red Wax Seals
# ---------------------------------------------------------------------------
def create_mailbag_satchel_object(col, base_ob, body_verts, body_bvh):
    """Leather mailbag on +X flank (hero-facing) with brass clasp & peeking wax-sealed envelopes."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    face_meta = {}

    m_bag = (pc.srgb_to_linear("#8D4C26")[:3], 0.50, 0.0, 0.40, 1.0, 0.0)
    m_trim = (pc.srgb_to_linear("#5E2F15")[:3], 0.46, 0.0, 0.35, 1.0, 0.0)
    m_brass = (pc.srgb_to_linear("#F2C750")[:3], 0.18, 0.92, 0.12, 0.0, 0.0)
    m_paper = (pc.srgb_to_linear("#FAF2DF")[:3], 0.68, 0.0, 0.20, 0.0, 0.3)
    m_paper2 = (pc.srgb_to_linear("#F4E7CC")[:3], 0.70, 0.0, 0.20, 0.0, 0.3)
    m_wax = (pc.srgb_to_linear("#CC222B")[:3], 0.22, 0.0, 0.10, 0.0, 0.0)

    # Anchor on +X flank at Y=+0.04, Z=0.53 (safely above legs Z<=0.28 and clear of ears/tail)
    hit_loc, hit_nrm, _, _ = body_bvh.find_nearest(Vector((0.48, 0.04, 0.53)))
    hit_nrm = hit_nrm.normalized()
    # Local satchel frame: +Z = outward normal, +X = along pig's Y (length), +Y = up
    up_s = (Vector((0, 0, 1)) - hit_nrm * hit_nrm.z).normalized()
    fwd_s = up_s.cross(hit_nrm).normalized()
    sat_rot = Matrix((fwd_s, up_s, hit_nrm)).transposed().to_4x4()
    # Embed inner face ~14mm inside flank so satchel is 100% solid (0 floating islands)
    sat_origin = hit_loc + hit_nrm * 0.028
    sat_xf = Matrix.Translation(sat_origin) @ sat_rot

    # 1. Main Rounded Leather Satchel Body (22cm wide x 17cm tall x 9cm deep)
    _add_rounded_box(bm, uv_l, sat_xf, 0.22, 0.17, 0.090,
                     ((0.02, 0.48), (0.02, 0.46)), face_meta, m_bag, bevel_w=0.016, segs=3)

    # 2. Overlapping Curved Leather Top Flap (z in [-0.002, +0.058], +7mm proud of bag top)
    flap_xf = sat_xf @ Matrix.Translation((0.0, 0.035, 0.028)) @ Euler((math.radians(-6.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    _add_rounded_box(bm, uv_l, flap_xf, 0.232, 0.115, 0.060,
                     ((0.52, 0.98), (0.02, 0.46)), face_meta, m_trim, bevel_w=0.012, segs=2)

    # 3. Two Vertical Dark Leather Buckle Straps (z in [+0.036, +0.064]) + Metallic Brass Clasp Buckle
    for sx_off, uv_u in [(-0.062, (0.02, 0.16)), (0.062, (0.18, 0.32))]:
        st_xf = sat_xf @ Matrix.Translation((sx_off, -0.008, 0.050))
        _add_rounded_box(bm, uv_l, st_xf, 0.022, 0.135, 0.028,
                         (uv_u, (0.50, 0.72)), face_meta, m_trim, bevel_w=0.003, segs=2)
    # Center Metallic Brass Satchel Clasp / Buckle (z in [+0.048, +0.072], Metallic 0.92!)
    clasp_xf = sat_xf @ Matrix.Translation((0.0, -0.020, 0.060))
    _add_rounded_box(bm, uv_l, clasp_xf, 0.042, 0.036, 0.024,
                     ((0.35, 0.56), (0.50, 0.72)), face_meta, m_brass, bevel_w=0.003, segs=2)
    # Two small brass buckle pins on side straps (z in [+0.051, +0.071], sx=0.034 -> 6mm clear of strap walls)
    for sx_off, uv_u in [(-0.062, (0.58, 0.68)), (0.062, (0.70, 0.80))]:
        bp_xf = sat_xf @ Matrix.Translation((sx_off, -0.028, 0.061))
        _add_rounded_box(bm, uv_l, bp_xf, 0.034, 0.024, 0.020,
                         (uv_u, (0.50, 0.64)), face_meta, m_brass, bevel_w=0.0025, segs=2)

    # 4. Three Peeking Envelopes rising playfully from top of satchel + Glossy Red Wax Seals!
    env_specs = [
        # (x_off, y_off, z_off, roll_deg, tilt_deg, w, h, mat, uv_env, uv_wax)
        (-0.044, 0.104,  0.010,  11.0,  6.0, 0.115, 0.088, m_paper,  ((0.02, 0.32), (0.75, 0.98)), ((0.82, 0.98), (0.50, 0.64))),
        ( 0.048, 0.110,  0.030, -12.0, 10.0, 0.112, 0.084, m_paper2, ((0.34, 0.64), (0.75, 0.98)), ((0.82, 0.98), (0.66, 0.80))),
        ( 0.002, 0.120, -0.015,   2.0,  3.0, 0.108, 0.082, m_paper,  ((0.66, 0.98), (0.75, 0.98)), ((0.82, 0.98), (0.82, 0.98))),
    ]
    for ex, ey, ez, roll_d, tilt_d, ew, eh, emat, uv_e, uv_w in env_specs:
        erot = Euler((math.radians(tilt_d), 0.0, math.radians(roll_d)), "XYZ").to_matrix().to_4x4()
        exf = sat_xf @ Matrix.Translation((ex, ey, ez)) @ erot
        _add_rounded_box(bm, uv_l, exf, ew, eh, 0.014, uv_e, face_meta, emat, bevel_w=0.002, segs=1)
        # Red Wax Seal medallion seated cleanly on outer (+Z) face of envelope
        wxf = exf @ Matrix.Translation((0.0, 0.008, 0.009))
        _add_cylinder_disc(bm, uv_l, wxf, 0.015, 0.012, 0.008, 14, uv_w, face_meta, m_wax)

    ob = _finalize_prop_mesh("MailbagSatchel_Temp", bm, face_meta, col)
    # Sample cohesive torso bone weights at flank attachment so satchel & rigid envelopes never warp!
    kd, wtable = pc.build_weight_kdtree(base_ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    root_wmap = pc.sample_knn_weights(kd, wtable, hit_loc, k=14, power=2.0, max_inf=4, fallback_bone="Spine")
    for bname, bw in root_wmap.items():
        vg = ob.vertex_groups.new(name=bname)
        vg.add(list(range(len(ob.data.vertices))), bw, "REPLACE")
    return ob


# ---------------------------------------------------------------------------
# Procedural 3D Lookdev Material (Bakes to 2K 5-Map PBR)
# ---------------------------------------------------------------------------
def build_lookdev_material():
    """Create 3D Object-coordinate + Color-Attribute Principled BSDF for PostmanParcelPig."""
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

    # 1. Indigo-Blue Postal Uniform Coat on Torso (Y in [-0.17, +0.34], Z >= 0.34)
    mr_yf = nodes.new("ShaderNodeMapRange"); mr_yf.interpolation_type = "SMOOTHSTEP"; mr_yf.clamp = True
    mr_yf.inputs["From Min"].default_value, mr_yf.inputs["From Max"].default_value = -0.18, -0.14
    links.new(s_xyz.outputs["Y"], mr_yf.inputs["Value"])

    mr_yb = nodes.new("ShaderNodeMapRange"); mr_yb.interpolation_type = "SMOOTHSTEP"; mr_yb.clamp = True
    mr_yb.inputs["From Min"].default_value, mr_yb.inputs["From Max"].default_value = 0.36, 0.31
    links.new(s_xyz.outputs["Y"], mr_yb.inputs["Value"])

    mr_zb = nodes.new("ShaderNodeMapRange"); mr_zb.interpolation_type = "SMOOTHSTEP"; mr_zb.clamp = True
    mr_zb.inputs["From Min"].default_value, mr_zb.inputs["From Max"].default_value = 0.32, 0.36
    links.new(s_xyz.outputs["Z"], mr_zb.inputs["Value"])

    coat_y = pc.mul_math(nodes, links, mr_yf.outputs["Result"], mr_yb.outputs["Result"])
    coat_mask = pc.mul_math(nodes, links, pc.mul_math(nodes, links, coat_y, mr_zb.outputs["Result"]), s_isl.outputs["Red"])

    # Crisp warm cream piping stripe along lower hem (Z in 0.34..0.385)
    mr_hem = nodes.new("ShaderNodeMapRange"); mr_hem.interpolation_type = "SMOOTHSTEP"; mr_hem.clamp = True
    mr_hem.inputs["From Min"].default_value, mr_hem.inputs["From Max"].default_value = 0.385, 0.355
    links.new(s_xyz.outputs["Z"], mr_hem.inputs["Value"])
    hem_trim = pc.mul_math(nodes, links, coat_mask, mr_hem.outputs["Result"])

    # Apply indigo-blue postal uniform + subtle cream piping
    col = pc.mix_rgba(nodes, links, coat_mask, a_base.outputs["Color"], pc.srgb_to_linear("#233C73"))
    col = pc.mix_rgba(nodes, links, hem_trim, col, pc.srgb_to_linear("#FBF3E0"))

    # 2. Soft Rosy-Pink Blush Cheeks (below eyes at sym (0.162, -0.525, 0.602))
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
    mr_chk.inputs["To Min"].default_value, mr_chk.inputs["To Max"].default_value = 0.52, 0.0
    links.new(ln_chk.outputs["Value"], mr_chk.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_chk.outputs["Result"], s_isl.outputs["Red"]),
                      col, pc.srgb_to_linear("#F4A2B2"))

    # 3. Soft Pastel Pink Inner Ear Hollow
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, 0.65, s_mask.outputs["Blue"]),
                      col, pc.srgb_to_linear("#F3C2C8"))

    # 4. Snout Rim Shading
    mr_sn = nodes.new("ShaderNodeMapRange"); mr_sn.interpolation_type = "SMOOTHSTEP"; mr_sn.clamp = True
    mr_sn.inputs["From Min"].default_value, mr_sn.inputs["From Max"].default_value = -0.625, -0.530
    mr_sn.inputs["To Min"].default_value, mr_sn.inputs["To Max"].default_value = 0.0, 0.32
    links.new(s_xyz.outputs["Y"], mr_sn.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_sn.outputs["Result"], s_mask.outputs["Green"]),
                      col, pc.srgb_to_linear("#E28EA4"))

    # 5. Subtle Organic Fabric/Leather Grain Noise
    ns = nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 28.0, 5.0
    links.new(tc.outputs["Object"], ns.inputs["Vector"])
    mr_cn = nodes.new("ShaderNodeMapRange"); mr_cn.clamp = True
    mr_cn.inputs["From Min"].default_value, mr_cn.inputs["From Max"].default_value = 0.25, 0.75
    mr_cn.inputs["To Min"].default_value, mr_cn.inputs["To Max"].default_value = 0.0, 0.10
    links.new(ns.outputs["Fac"], mr_cn.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_cn.outputs["Result"], s_prop.outputs["Blue"]),
                      col, pc.srgb_to_linear("#5A2C14"))
    links.new(col, bsdf.inputs["Base Color"])

    # 6. Metallic Channel (PropData.Red -> gold cap badge/braid 0.94, brass collar tag/buckles 0.92-0.93)
    links.new(s_prop.outputs["Red"], bsdf.inputs["Metallic"])

    # 7. Roughness Channel (higher roughness on indigo fabric coat + subtle variation)
    mr_rgh = nodes.new("ShaderNodeMapRange"); mr_rgh.clamp = True
    mr_rgh.inputs["From Min"].default_value, mr_rgh.inputs["From Max"].default_value = 0.25, 0.75
    mr_rgh.inputs["To Min"].default_value, mr_rgh.inputs["To Max"].default_value = -0.04, 0.04
    links.new(ns.outputs["Fac"], mr_rgh.inputs["Value"])
    base_r = pc.mul_math(nodes, links, coat_mask, 0.14)
    add_r1 = nodes.new("ShaderNodeMath"); add_r1.operation = "ADD"; add_r1.use_clamp = True
    links.new(a_base.outputs["Alpha"], add_r1.inputs[0])
    links.new(base_r, add_r1.inputs[1])
    add_r2 = nodes.new("ShaderNodeMath"); add_r2.operation = "ADD"; add_r2.use_clamp = True
    links.new(add_r1.outputs["Value"], add_r2.inputs[0])
    links.new(pc.mul_math(nodes, links, mr_rgh.outputs["Result"], s_prop.outputs["Green"], clamp=False), add_r2.inputs[1])
    links.new(add_r2.outputs["Value"], bsdf.inputs["Roughness"])

    # 8. Micro-Bump for Leather & Postal Uniform Weave
    ns_b = nodes.new("ShaderNodeTexNoise")
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value = 65.0, 5.0
    links.new(tc.outputs["Object"], ns_b.inputs["Vector"])
    bump_mask = pc.max_math(nodes, links, s_prop.outputs["Blue"], pc.max_math(nodes, links, a_prop.outputs["Alpha"], coat_mask))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.055, 0.0014
    links.new(pc.mul_math(nodes, links, ns_b.outputs["Fac"], bump_mask), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.50
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    return mat


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--check-poke", action="store_true", help="Run animated pose poke & ear clearance checks")
    p.add_argument("--preview-render", default=None, help="Optional fast 6-view Cycles preview path")
    args = p.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    ob, arm, col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_verts = set(parts["body"]["verts"])
    body_bvh = pc.build_body_only_bvh(ob, body_verts)

    paint_body_attributes(ob, parts)

    cap_ob = create_postal_cap_object(col, body_bvh)
    collar_ob = create_collar_and_strap_object(col, ob, body_verts, body_bvh)
    bag_ob = create_mailbag_satchel_object(col, ob, body_verts, body_bvh)
    props = [cap_ob, collar_ob, bag_ob]

    # Assert |X| <= 0.090 on Head cap prop for ear clearance
    cap_max_x = max(abs(v.co.x) for v in cap_ob.data.vertices)
    if cap_max_x > 0.090:
        raise RuntimeError(f"PostalCap exceeds ear clearance |X| <= 0.090: got {cap_max_x:.4f}")

    n_base = len(ob.data.polygons)
    n_cap = len(cap_ob.data.polygons)
    n_col = len(collar_ob.data.polygons)
    n_bag = len(bag_ob.data.polygons)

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
        "cap_max_abs_x": round(cap_max_x, 4),
        "min_z": round(lo.z, 5),
        "dimensions_m": [round(x, 4) for x in (hi - lo)],
        "uv_boxes": uv_boxes,
    }

    if args.check_poke:
        cap_polys = set(range(n_base, n_base + n_cap))
        col_polys = set(range(n_base + n_cap, n_base + n_cap + n_col))
        bag_polys = set(range(n_base + n_cap + n_col, n_base + n_cap + n_col + n_bag))
        res["cap_poke"] = pc.check_pose_clearance(
            ob, arm, body_verts, cap_polys, bbox_filter=((-0.15, 0.15), (-0.48, -0.15), (0.94, 1.15))
        )
        res["collar_poke"] = pc.check_pose_clearance(
            ob, arm, body_verts, col_polys, bbox_filter=((-0.40, 0.40), (-0.45, 0.15), (0.24, 0.92))
        )
        res["bag_poke"] = pc.check_pose_clearance(
            ob, arm, body_verts, bag_polys, bbox_filter=((0.22, 0.55), (-0.18, 0.24), (0.35, 0.78))
        )
        if not (res["cap_poke"]["pass"] and res["collar_poke"]["pass"] and res["bag_poke"]["pass"]):
            raise RuntimeError(f"Pose poke check failed: {json.dumps(res)}")

    if args.preview_render:
        os.makedirs(os.path.dirname(os.path.abspath(args.preview_render)), exist_ok=True)
        res["preview_render"] = pc.render_fast_preview(ob, arm, args.preview_render, samples=48, tile_res=512)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    res["blend"] = OUT_BLEND
    print("@@JSON@@" + json.dumps(res))


if __name__ == "__main__":
    main()
