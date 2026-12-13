"""Build E005 BakerBriochePig (หมูเชฟขนมปัง — Epic Tier) from NormalPig.blend (read-only).

Design spec:
  - Body: Warm golden-brown baked brioche bread coat with soft toasted crown/back shading,
    buttery cream belly, toasted peach blush cheeks, warm snout, cocoa hooves.
  - Head prop (`Head` bone, |X| <= 0.090 between ears): Pleated puffy chef toque hat
    (หมวกเชฟจีบพอง), base embedded 3-5 mm into crown.
  - Torso props (`pc.TORSO_BONES`, 0 Root weights):
    * Crisp white baker's apron draped over belly/sides with back waistband
    * Red bow tied at the back on top of waistband
    * Apron side pocket + tucked wooden spoon
    * Metallic gold croissant brooch/pin (Metallic = 0.92, Roughness = 0.19)
  - Leg props (`pc.LEG_BONE_GROUPS["FL"|"FR"|"BL"|"BR"]`):
    * White chef sock cuffs around all 4 legs, embedded 3-5 mm.

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 -P build_baker_brioche_pig.py -- --check-poke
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

SPECIES = "BakerBriochePig"
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, f"{SPECIES}.blend")


# ---------------------------------------------------------------------------
# Color Attribute Painting on Base Pig Body (Warm Golden Brioche Coat)
# ---------------------------------------------------------------------------
def paint_body_attributes(ob, parts):
    """Paint Face-Corner Color Attributes on base pig mesh:
      - PartBase   : RGB = linear base albedo, A = base roughness
      - PartMask   : R = brioche coat, G = snout face, B = inner ear, A = hooves
      - IslandMask : R = body, G = ear_l, B = ear_r, A = tail
      - PropData   : R = Metallic, G = noise variation gate, B = prop ID, A = micro-bump gate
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

    c_brioche = pc.srgb_to_linear("#E4A454")[:3]   # Warm golden-brown baked brioche
    c_snout = pc.srgb_to_linear("#ECA988")[:3]     # Soft warm toasted-peach snout
    c_nostril = pc.srgb_to_linear("#8C4B2B")[:3]   # Toasted cinnamon nostrils
    c_eye = pc.srgb_to_linear("#120A07")[:3]       # Glossy espresso button eyes
    c_hoof = pc.srgb_to_linear("#5B341E")[:3]      # Baked cocoa hooves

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
            b, m, isl, pr = (*c_hoof, 0.34), (0, 0, 0, 1), (0, 0, 0, 0), (0.0, 0.25, 0.0, 0.15)
        elif v0 in snout_v:
            if om[1] > 0.5:
                b, m, pr = (*c_snout, 0.30), (0, 1, 0, 0), (0.0, 0.15, 0.0, 0.0)
            else:
                b, m, pr = (*c_nostril, 0.48), (0, 0, 0, 0), (0.0, 0.10, 0.0, 0.0)
            isl = (0, 0, 0, 0)
        elif v0 in ear_l_v or v0 in ear_r_v:
            inner = 1.0 if om[2] > 0.5 else 0.0
            b = (*c_brioche, 0.54 if inner else 0.48)
            m = (1.0, 0.0, inner, 0.0)
            isl = (0.0, 1.0 if v0 in ear_l_v else 0.0, 1.0 if v0 in ear_r_v else 0.0, 0.0)
            pr = (0.0, 0.65, 0.0, 0.20)
        elif v0 in tail_v:
            b, m, isl, pr = (*c_brioche, 0.48), (1, 0, 0, 0), (0, 0, 0, 1), (0.0, 0.60, 0.0, 0.20)
        else:
            b, m, isl, pr = (*c_brioche, 0.49), (1, 0, 0, 0), (1, 0, 0, 0), (0.0, 0.85, 0.0, 0.25)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            ab.data[li].color = b
            am.data[li].color = m
            ai.data[li].color = isl
            ap.data[li].color = pr
    me.update()


# ---------------------------------------------------------------------------
# Shared Geometry Helpers (Watertight Manifold + Non-Overlapping Local UVs)
# ---------------------------------------------------------------------------
def _quad_bez(p0, p1, p2, t):
    u = 1.0 - t
    return (u * u) * p0 + (2.0 * u * t) * p1 + (t * t) * p2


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
        rx, ry = rad if isinstance(rad, tuple) else (rad, rad)
        ring = []
        for s in range(n_sides):
            a = 2.0 * math.pi * (s / n_sides)
            v = bm.verts.new(p + fn * (rx * math.cos(a)) + fb * (ry * math.sin(a)))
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
        r0 = rads[0][0] if isinstance(rads[0], tuple) else rads[0]
        r1 = rads[-1][0] if isinstance(rads[-1], tuple) else rads[-1]
        vs = bm.verts.new(pts[0] - tans[0] * (r0 * 0.45))
        ve = bm.verts.new(pts[-1] + tans[-1] * (r1 * 0.45))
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


def _add_ellipsoid(bm, uv_l, center, ax_u, ax_v, ax_n, rx, ry, rz, uv_box, vert_meta, meta_val, n_u=12, n_v=6):
    (u0, u1), (v0, v1) = uv_box
    rings = []
    for iv in range(1, n_v):
        phi = math.pi * (iv / n_v)
        ring = []
        for iu in range(n_u):
            th = 2.0 * math.pi * (iu / n_u)
            pos = (center + ax_u * (rx * math.sin(phi) * math.cos(th))
                   + ax_v * (ry * math.sin(phi) * math.sin(th)) + ax_n * (rz * math.cos(phi)))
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


def _finalize_prop_mesh(name, bm, col, vert_meta, color_fn):
    """Recalculate normals, convert bmesh to mesh, paint unified 4 color attributes, link object."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    meta_by_v = [vert_meta.get(v) for v in bm.verts]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    ab = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    am = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    ai = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    ap = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            b, pr = color_fn(meta_by_v[me.loops[li].vertex_index])
            ab.data[li].color = b
            am.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ai.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ap.data[li].color = pr

    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def _body_z_center(y):
    t = max(0.0, min(1.0, (-0.02 - y) / 0.38))
    return 0.52 + 0.155 * (t * t * (3.0 - 2.0 * t))


def _raycast_body(bvh, alpha_rad, y):
    zc = _body_z_center(y)
    center = Vector((0.0, y, zc))
    direction = Vector((math.sin(alpha_rad), 0.0, math.cos(alpha_rad)))
    loc, nrm, _, _ = bvh.ray_cast(center + direction * 1.1, -direction)
    if loc is not None:
        return loc.copy(), nrm.normalized()
    loc, nrm, _, _ = bvh.find_nearest(center + direction * 0.34)
    return loc.copy(), nrm.normalized()


# ---------------------------------------------------------------------------
# 3D Prop 1: Pleated Puffy Chef Toque Hat (Head Bone, |X| <= 0.090 at Band)
# ---------------------------------------------------------------------------
def create_chef_toque_object(col):
    """Pleated puffy chef toque seated 4-6 mm inside crown, band |X| <= 0.082 for ear clearance."""
    n_seg = 40
    n_pleats = 10
    # (radius, z_local, pleat_amp, band_shade)
    profile = [
        (0.025, 0.000, 0.000, 0.25),  # 0: inner bottom inside skull
        (0.076, 0.000, 0.000, 0.30),  # 1: outer base embedded in head crown
        (0.079, 0.018, 0.000, 0.18),  # 2: band base emerging cleanly from crown
        (0.081, 0.042, 0.000, 0.02),  # 3: crisp cylindrical chef headband
        (0.082, 0.060, 0.001, 0.08),  # 4: upper band stitched rim
        (0.079, 0.068, 0.003, 0.65),  # 5: crisp gather crease into pleated crown
        (0.092, 0.082, 0.008, 0.25),  # 6: lower pleated flare (above ear tips!)
        (0.110, 0.106, 0.012, 0.06),  # 7: mid-lower puffy pleated billow
        (0.118, 0.132, 0.013, 0.00),  # 8: widest puffy chef toque billow
        (0.114, 0.156, 0.011, 0.00),  # 9: upper pleated shoulder
        (0.098, 0.174, 0.008, 0.00),  # 10: dome shoulder curving inward
        (0.072, 0.185, 0.004, 0.00),  # 11: top cloud puff
        (0.040, 0.190, 0.001, 0.00),  # 12: top inner ring
        (0.014, 0.192, 0.000, 0.00),  # 13: top pole ring
    ]
    origin = Vector((0.0, -0.280, 0.954))
    tilt = Euler((math.radians(-4.0), 0.0, 0.0), "XYZ").to_matrix()

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}
    rings = []
    for r_i, (rad, zl, p_amp, shade) in enumerate(profile):
        ring = []
        for s_i in range(n_seg):
            ang = 2.0 * math.pi * (s_i / n_seg)
            pleat = math.cos(n_pleats * ang)
            # Soft rounded pleats + subtle cloud puff modulation on top
            r_eff = rad + p_amp * pleat
            z_puff = 0.0035 * pleat if 9 <= r_i <= 11 else 0.0
            pt = origin + tilt @ Vector((r_eff * math.sin(ang), r_eff * 1.04 * math.cos(ang), zl + z_puff))
            v = bm.verts.new(pt)
            pleat_valley = max(0.0, -pleat) * (1.0 if p_amp > 0.002 else 0.0)
            is_trim = 1.0 if r_i == 4 else 0.0
            v_meta[v] = (shade, pleat_valley, is_trim)
            ring.append(v)
        rings.append(ring)

    # Side wall UVs in V [0.24, 0.98], polar discs in V [0.02, 0.20]
    wall_r0, wall_r1 = 1, 11
    for r_i in range(len(rings) - 1):
        for s_i in range(n_seg):
            sn = (s_i + 1) % n_seg
            f = bm.faces.new((rings[r_i][s_i], rings[r_i][sn], rings[r_i + 1][sn], rings[r_i + 1][s_i]))
            f.smooth = True
            if wall_r0 <= r_i < wall_r1:
                v0 = 0.24 + 0.74 * ((r_i - wall_r0) / (wall_r1 - wall_r0))
                v1 = 0.24 + 0.74 * ((r_i + 1 - wall_r0) / (wall_r1 - wall_r0))
                u0 = 0.02 + 0.96 * (s_i / n_seg)
                u1 = 0.02 + 0.96 * ((s_i + 1) / n_seg)
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_l].uv = uv
            else:
                cx = 0.26 if r_i >= wall_r1 else 0.74
                cy, dr = 0.11, 0.085
                max_r = profile[wall_r1][0] if r_i >= wall_r1 else profile[wall_r0][0]
                for lp, (ri, si) in zip(f.loops, [(r_i, s_i), (r_i, sn), (r_i + 1, sn), (r_i + 1, s_i)]):
                    ang = 2.0 * math.pi * (si / n_seg)
                    frac = min(1.0, profile[ri][0] / max(max_r, 1e-4))
                    lp[uv_l].uv = (cx + dr * frac * math.cos(ang), cy + dr * frac * math.sin(ang))

    v_bot = bm.verts.new(origin + tilt @ Vector((0.0, 0.0, -0.002)))
    v_top = bm.verts.new(origin + tilt @ Vector((0.0, 0.0, profile[-1][1] + 0.002)))
    v_meta[v_bot] = (0.30, 0.0, 0.0)
    v_meta[v_top] = (0.0, 0.0, 0.0)
    for s_i in range(n_seg):
        sn = (s_i + 1) % n_seg
        a0, a1 = 2.0 * math.pi * (s_i / n_seg), 2.0 * math.pi * (sn / n_seg)
        fb = bm.faces.new((v_bot, rings[0][sn], rings[0][s_i]))
        fb.smooth = True
        rb = min(1.0, profile[0][0] / profile[wall_r0][0]) * 0.085
        for lp, uv in zip(fb.loops, [(0.74, 0.11), (0.74 + rb * math.cos(a1), 0.11 + rb * math.sin(a1)),
                                     (0.74 + rb * math.cos(a0), 0.11 + rb * math.sin(a0))]):
            lp[uv_l].uv = uv
        ft = bm.faces.new((v_top, rings[-1][s_i], rings[-1][sn]))
        ft.smooth = True
        rt = min(1.0, profile[-1][0] / profile[wall_r1][0]) * 0.085
        for lp, uv in zip(ft.loops, [(0.26, 0.11), (0.26 + rt * math.cos(a0), 0.11 + rt * math.sin(a0)),
                                     (0.26 + rt * math.cos(a1), 0.11 + rt * math.sin(a1))]):
            lp[uv_l].uv = uv

    c_wht = pc.srgb_to_linear("#FCFBF7")[:3]
    c_shd = pc.srgb_to_linear("#DDD7CA")[:3]
    c_red = pc.srgb_to_linear("#C8282E")[:3]

    def _col(m):
        shade, valley, trim = m
        if trim > 0.5:
            return (*c_red, 0.50), (0.0, 0.25, 0.15, 0.35)
        f = min(1.0, shade * 0.65 + valley * 0.42)
        rgb = tuple(c_wht[k] * (1.0 - f) + c_shd[k] * f for k in range(3))
        return (*rgb, 0.62), (0.0, 0.30, 0.15, 0.45)

    ob = _finalize_prop_mesh("ChefToque_Temp", bm, col, v_meta, _col)
    pc.assign_rigid_bone_weights(ob, "Head")
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 2: Crisp White Baker's Apron Draped Snugly Over Sides & Back Band
# ---------------------------------------------------------------------------
def create_baker_apron_object(col, body_bvh, base_ob, body_verts):
    """Tailored manifold white baker's apron hugging flanks & back waistband snugly (0 Root weights).

    Drapes from right lower flank (-112 deg, Z ~ 0.34) over back waistband (0 deg) to left lower
    flank (+112 deg, Z ~ 0.34) with a crisp curved lower apron hem and zero hula-hoop belly gap.
    """
    n_u = 36   # Arc from -alpha_max (right flank) -> 0 (back spine) -> +alpha_max (left flank)
    v_steps = [0.00, 0.18, 0.38, 0.58, 0.78, 0.92, 1.00]
    n_v = len(v_steps)
    alpha_max = math.radians(107.0)

    base_pts = [[None] * n_v for _ in range(n_u)]
    base_nrms = [[None] * n_v for _ in range(n_u)]

    for i in range(n_u):
        u_t = i / (n_u - 1)  # 0..1 from right lower hem to left lower hem
        alpha = -alpha_max + 2.0 * alpha_max * u_t
        a_sym = abs(alpha)
        # Narrow back waistband (Y 0.045..0.135) flaring into wide plump apron panels on both sides
        # and rounding softly at the lower side hems (Z ~ 0.34, cleanly above leg-weighted belly!)
        flank_f = math.sin(math.pi * (a_sym / alpha_max)) ** 0.75 if a_sym > 1e-4 else 0.0
        # Slight upward curve at very tips (u_t near 0 or 1) for a rounded baker's apron corner
        y_front = 0.046 - 0.088 * flank_f   # 0.046 spine -> -0.042 mid-flank
        y_back = 0.134 + 0.096 * flank_f    # 0.134 spine -> +0.230 mid-flank
        for j, v in enumerate(v_steps):
            y = y_front + (y_back - y_front) * v
            pt, nrm = _raycast_body(body_bvh, alpha, y)
            base_pts[i][j] = pt
            base_nrms[i][j] = nrm

    # Tangential smoothing on body surface (keeping endpoints crisp)
    for _ in range(3):
        npts = [[base_pts[i][j].copy() for j in range(n_v)] for i in range(n_u)]
        for i in range(1, n_u - 1):
            for j in range(n_v):
                if j in (0, n_v - 1):
                    avg = 0.60 * base_pts[i][j] + 0.20 * (base_pts[i - 1][j] + base_pts[i + 1][j])
                else:
                    avg = (0.44 * base_pts[i][j] + 0.14 * (base_pts[i - 1][j] + base_pts[i + 1][j])
                           + 0.14 * (base_pts[i][j - 1] + base_pts[i][j + 1]))
                loc, nrm, _, _ = body_bvh.find_nearest(avg)
                if loc is not None:
                    npts[i][j] = loc.copy()
                    base_nrms[i][j] = nrm.normalized()
        base_pts = npts

    # Smooth outward normals
    s_nrms = [[base_nrms[i][j].copy() for j in range(n_v)] for i in range(n_u)]
    for _ in range(2):
        nn = [[s_nrms[i][j].copy() for j in range(n_v)] for i in range(n_u)]
        for i in range(n_u):
            acc_i = [i] + ([i - 1] if i > 0 else []) + ([i + 1] if i < n_u - 1 else [])
            for j in range(n_v):
                acc = s_nrms[i][j] * 2.0
                for ii in acc_i:
                    acc += s_nrms[ii][j]
                if j > 0:
                    acc += s_nrms[i][j - 1]
                if j < n_v - 1:
                    acc += s_nrms[i][j + 1]
                nn[i][j] = acc.normalized()
        s_nrms = nn

    # Build closed watertight manifold slab (open U ends capped cleanly at i=0 and i=n_u-1!)
    m_prof = 2 * n_v + 2
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    grid_v = [[None] * m_prof for _ in range(n_u)]
    v_meta = {}

    for i in range(n_u):
        u_t = i / (n_u - 1)
        a_sym = abs(-alpha_max + 2.0 * alpha_max * u_t)
        top_p, bot_p = [], []
        for j in range(n_v):
            # Embed j=0 front edge -5mm along upper back/spine (a_sym < 55 deg) for solid QA contact;
            # keep flanks snugly fitted (+9..+21mm) with zero floating gap and zero pose poke!
            tuck = (j == 0 and a_sym < math.radians(55.0))
            off_top = 0.017 if tuck else 0.023
            off_bot = -0.005 if tuck else 0.011
            top_p.append(base_pts[i][j] + s_nrms[i][j] * off_top)
            bot_p.append(base_pts[i][j] + s_nrms[i][j] * off_bot)

        tv_b = (top_p[-1] - top_p[-2]).normalized()
        tv_f = (top_p[0] - top_p[1]).normalized()
        rim_back = 0.5 * (top_p[-1] + bot_p[-1]) + tv_b * 0.004
        rim_front = 0.5 * (top_p[0] + bot_p[0]) + tv_f * 0.003

        is_end = 1.0 if (i <= 1 or i >= n_u - 2) else 0.0
        seq = ([(top_p[j], v_steps[j], 1.0, is_end) for j in range(n_v)]
               + [(rim_back, 1.0, 0.5, is_end)]
               + [(bot_p[j], v_steps[j], 0.0, is_end) for j in range(n_v - 1, -1, -1)]
               + [(rim_front, 0.0, 0.5, is_end)])
        for p_i, (co, vf, top_f, end_f) in enumerate(seq):
            v = bm.verts.new(co)
            grid_v[i][p_i] = v
            v_meta[v] = (vf, top_f, end_f)

    # Quad strips along U (i = 0 .. n_u - 2)
    for i in range(n_u - 1):
        tu0, tu1 = 0.02 + 0.90 * (i / (n_u - 1)), 0.02 + 0.90 * ((i + 1) / (n_u - 1))
        for p0 in range(m_prof):
            p1 = (p0 + 1) % m_prof
            f = bm.faces.new((grid_v[i][p0], grid_v[i + 1][p0], grid_v[i + 1][p1], grid_v[i][p1]))
            f.smooth = True
            if p0 < n_v - 1:
                fv0 = 0.32 + 0.66 * v_steps[p0]
                fv1 = 0.32 + 0.66 * v_steps[p1]
            else:
                n_rest = m_prof - (n_v - 1)
                fv0 = 0.02 + 0.26 * ((p0 - (n_v - 1)) / n_rest)
                fv1 = 0.02 + 0.26 * ((p0 - (n_v - 1) + 1) / n_rest)
            for lp, uv in zip(f.loops, [(tu0, fv0), (tu1, fv0), (tu1, fv1), (tu0, fv1)]):
                lp[uv_l].uv = uv

    # Watertight rounded end-caps at right hem (i=0) and left hem (i=n_u-1) using clean quad/tri strip (0 n-gons!)
    for cap_idx, (i_end, rev, u_c0, u_c1) in enumerate([(0, True, 0.93, 0.955), (n_u - 1, False, 0.96, 0.985)]):
        # Connect top_p[j] to bot_p[j] across the hem end (profile indices: top=j, bot=2*n_v - j)
        # Front triangle: (rim_front=m_prof-1, top=0, bot=2*n_v)
        # Middle quads: (top=j, top=j+1, bot=2*n_v-(j+1), bot=2*n_v-j)
        # Back triangle: (top=n_v-1, rim_back=n_v, bot=n_v+1)
        t_front = (grid_v[i_end][m_prof - 1], grid_v[i_end][0], grid_v[i_end][2 * n_v])
        f0 = bm.faces.new(tuple(reversed(t_front)) if rev else t_front)
        f0.smooth = True
        for lp, uv in zip(f0.loops, [(u_c0, 0.04), (u_c1, 0.08), (u_c0, 0.12)]):
            lp[uv_l].uv = uv
        for j in range(n_v - 1):
            q = (grid_v[i_end][j], grid_v[i_end][j + 1], grid_v[i_end][2 * n_v - (j + 1)], grid_v[i_end][2 * n_v - j])
            fq = bm.faces.new(tuple(reversed(q)) if rev else q)
            fq.smooth = True
            fv0 = 0.14 + 0.72 * (j / (n_v - 1))
            fv1 = 0.14 + 0.72 * ((j + 1) / (n_v - 1))
            for lp, uv in zip(fq.loops, [(u_c0, fv0), (u_c0, fv1), (u_c1, fv1), (u_c1, fv0)]):
                lp[uv_l].uv = uv
        t_back = (grid_v[i_end][n_v - 1], grid_v[i_end][n_v], grid_v[i_end][n_v + 1])
        f1 = bm.faces.new(tuple(reversed(t_back)) if rev else t_back)
        f1.smooth = True
        for lp, uv in zip(f1.loops, [(u_c0, 0.88), (u_c1, 0.92), (u_c0, 0.96)]):
            lp[uv_l].uv = uv

    c_wht = pc.srgb_to_linear("#FAF8F3")[:3]
    c_hem = pc.srgb_to_linear("#E4DAC8")[:3]

    def _col(m):
        vf, top_f, end_f = m
        hem = 1.0 if (top_f > 0.7 and (vf > 0.88 or vf < 0.08 or end_f > 0.5)) else 0.0
        rgb = tuple(c_wht[k] * (1.0 - hem * 0.45) + c_hem[k] * (hem * 0.45) for k in range(3))
        return (*rgb, 0.58), (0.0, 0.30, 0.30, 0.55)

    ob = _finalize_prop_mesh("BakerApron_Temp", bm, col, v_meta, _col)
    pc.transfer_knn_weights(ob, base_ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 3: Red Bow Tied at Back Waistband (`pc.TORSO_BONES`)
# ---------------------------------------------------------------------------
def create_back_bow_object(col, body_bvh, base_ob, body_verts):
    """Plump red satin bow with center knot, 2 loops, and 2 draped tails on back waistband."""
    hit_loc, hit_nrm, _, _ = body_bvh.find_nearest(Vector((0.0, 0.090, 0.85)))
    N = hit_nrm.normalized()
    # Seat knot right onto the apron waistband (+19mm outside body, embedded into apron at +21mm)
    cen = hit_loc + N * 0.020
    X = Vector((1.0, 0.0, 0.0))
    Y = N.cross(X).normalized()
    if Y.y < 0:
        Y = -Y

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}

    # 1. Center knot (embedded cleanly into apron waistband)
    _add_ellipsoid(bm, uv_l, cen + N * 0.008, X, Y, N, 0.034, 0.028, 0.026,
                   ((0.02, 0.32), (0.02, 0.32)), v_meta, 0.25, n_u=12, n_v=6)

    # 2. Left & Right puffy bow loops
    for idx, sx in enumerate((+1.0, -1.0)):
        u_box = ((0.02 + idx * 0.48, 0.48 + idx * 0.48), (0.36, 0.68))
        pts, rads = [], []
        n_s = 12
        for k in range(n_s):
            t = k / (n_s - 1)
            ang = math.pi * t
            lx = sx * (0.018 + 0.112 * math.sin(ang))
            ly = -0.026 * math.cos(ang) + 0.016 * math.sin(ang)
            ln = 0.010 + 0.034 * math.sin(ang) + 0.012 * math.sin(2.0 * ang)
            pts.append(cen + X * lx + Y * ly + N * ln)
            r_w = 0.015 + 0.018 * math.sin(ang)
            r_h = 0.011 + 0.009 * math.sin(ang)
            rads.append((r_w, r_h))
        _add_tube(bm, uv_l, pts, rads, u_box, v_meta, lambda t, s: 0.5 + 0.5 * math.sin(math.pi * t), n_sides=8)

    # 3. Two gracefully draped ribbon tails curving backward along the back (well clear of tail!)
    for idx, sx in enumerate((+1.0, -1.0)):
        u_box = ((0.02 + idx * 0.48, 0.48 + idx * 0.48), (0.72, 0.98))
        pts, rads = [], []
        for k in range(7):
            t = k / 6.0
            probe = Vector((sx * (0.018 + 0.048 * t), 0.095 + 0.135 * t, 0.85))
            loc, nrm, _, _ = body_bvh.find_nearest(probe)
            pts.append(loc + nrm.normalized() * (0.024 - 0.005 * t))
            rads.append((0.014 + 0.005 * t, 0.0055))
        _add_tube(bm, uv_l, pts, rads, u_box, v_meta, lambda t, s: 0.35 + 0.45 * t, n_sides=8)

    c_lo = pc.srgb_to_linear("#A81D22")[:3]
    c_hi = pc.srgb_to_linear("#DE3238")[:3]

    def _col(tf):
        rgb = tuple(c_lo[k] * (1.0 - tf) + c_hi[k] * tf for k in range(3))
        return (*rgb, 0.46), (0.0, 0.25, 0.45, 0.30)

    ob = _finalize_prop_mesh("BackBow_Temp", bm, col, v_meta, _col)
    pc.transfer_knn_weights(ob, base_ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 4: Apron Side Pocket + Tucked Wooden Spoon (`pc.TORSO_BONES`)
# ---------------------------------------------------------------------------
def create_wooden_spoon_object(col, body_bvh, base_ob, body_verts):
    """Cute white apron side pocket on left flank (+X) with a wooden spoon tucked inside."""
    hit_loc, hit_nrm, _, _ = body_bvh.find_nearest(Vector((0.36, 0.105, 0.50)))
    N = hit_nrm.normalized()
    # Tangents along flank: U = backward (+Y), V = upward (+Z)
    U = Vector((0.0, 1.0, 0.0))
    U = (U - N * U.dot(N)).normalized()
    V = N.cross(U).normalized()
    if V.z < 0:
        V = -V

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}

    # 1. Plump Apron Pocket pouch embedded cleanly into apron outer surface (+15..+31mm)
    p_cen = hit_loc + N * 0.021
    _add_ellipsoid(bm, uv_l, p_cen, U, V, N, 0.044, 0.046, 0.013,
                   ((0.02, 0.46), (0.02, 0.46)), v_meta, (0, 0.5), n_u=14, n_v=8)

    # 2. Tucked Wooden Spoon: handle rooted inside pocket, angling up & slightly back
    sp_dir = (V * 0.90 + U * 0.44 + N * 0.16).normalized()
    s0 = p_cen - sp_dir * 0.020 + N * 0.002  # Buried inside pocket
    s1 = p_cen + sp_dir * 0.055 + N * 0.008
    s2 = p_cen + sp_dir * 0.118 + N * 0.012
    pts = [_quad_bez(s0, s1, s2, i / 7.0) for i in range(8)]
    rads = [0.0075 - 0.0012 * (i / 7.0) for i in range(8)]
    _add_tube(bm, uv_l, pts, rads, ((0.52, 0.98), (0.02, 0.48)), v_meta,
              lambda t, _: (1, 0.3 + 0.5 * t), n_sides=8)

    # 3. Plump Oval Wooden Spoon Bowl at top of handle
    bowl_cen = s2 + sp_dir * 0.024
    bowl_w = sp_dir.cross(N).normalized()
    bowl_n = bowl_w.cross(sp_dir).normalized()
    _add_ellipsoid(bm, uv_l, bowl_cen, sp_dir, bowl_w, bowl_n, 0.032, 0.021, 0.010,
                   ((0.02, 0.98), (0.54, 0.98)), v_meta, (1, 0.85), n_u=14, n_v=8)

    c_pkt = pc.srgb_to_linear("#F5F2EA")[:3]
    c_wd0 = pc.srgb_to_linear("#9C602B")[:3]
    c_wd1 = pc.srgb_to_linear("#D29352")[:3]

    def _col(m):
        kind, tf = m
        if kind == 0:
            return (*c_pkt, 0.58), (0.0, 0.25, 0.55, 0.45)
        rgb = tuple(c_wd0[k] * (1.0 - tf) + c_wd1[k] * tf for k in range(3))
        return (*rgb, 0.42), (0.0, 0.40, 0.60, 0.50)

    ob = _finalize_prop_mesh("WoodenSpoon_Temp", bm, col, v_meta, _col)
    pc.transfer_knn_weights(ob, base_ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 5: Metallic Gold Croissant Brooch/Pin (`pc.TORSO_BONES`)
# ---------------------------------------------------------------------------
def create_croissant_brooch_object(col, body_bvh, base_ob, body_verts):
    """Sculpted 3D metallic gold croissant pin (Metallic=0.92, Roughness=0.19) on upper-left apron."""
    hit_loc, hit_nrm, _, _ = body_bvh.find_nearest(Vector((0.32, 0.015, 0.61)))
    N = hit_nrm.normalized()
    # Tangents: U along torso length, V upward
    U = Vector((0.0, 1.0, 0.0))
    U = (U - N * U.dot(N)).normalized()
    V = N.cross(U).normalized()
    if V.z < 0:
        V = -V

    # Center seated cleanly onto outer apron surface (+21mm): bezel bridges +11..+29mm non-coplanarly!
    cen = hit_loc + N * 0.025
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}

    # 1. Backing pin bezel embedded cleanly into apron (guarantees solid contact, 0 floating, 0 coplanar!)
    _add_ellipsoid(bm, uv_l, cen - N * 0.005, U, V, N, 0.028, 0.022, 0.011,
                   ((0.02, 0.46), (0.02, 0.24)), v_meta, 0.35, n_u=12, n_v=6)

    # 2. Curved crescent croissant body with 5 distinct plump pastry-roll segments
    n_pts = 25
    pts, rads = [], []
    for i in range(n_pts):
        t = i / (n_pts - 1)  # 0..1 from one crescent horn to the other
        ang = math.radians(-105.0 + 210.0 * t)
        # Crescent arc curving gently upward/smile-like
        u_c = 0.044 * math.sin(ang)
        v_c = -0.024 * math.cos(ang) + 0.016
        n_c = 0.011 + 0.007 * math.sin(math.pi * t)
        pts.append(cen + U * u_c + V * v_c + N * n_c)
        # 5 plump croissant roll segments separated by crisp creases
        env = math.sin(math.pi * (0.08 + 0.84 * t))
        seg_wave = 0.78 + 0.22 * abs(math.sin(5.0 * math.pi * t))
        r = max(0.0065, 0.0225 * env * seg_wave)
        rads.append((r, r * 0.88))

    _add_tube(bm, uv_l, pts, rads, ((0.02, 0.98), (0.28, 0.98)), v_meta,
              lambda t, s: 0.45 + 0.55 * abs(math.sin(5.0 * math.pi * t)), n_sides=10)

    c_lo = pc.srgb_to_linear("#D89B28")[:3]   # Rich recessed gold crease
    c_hi = pc.srgb_to_linear("#FFE27A")[:3]   # Bright 24k polished gold highlight

    def _col(tf):
        rgb = tuple(c_lo[k] * (1.0 - tf) + c_hi[k] * tf for k in range(3))
        return (*rgb, 0.19 - 0.02 * tf), (0.92, 0.12, 0.75, 0.0)  # Metallic = 0.92!

    ob = _finalize_prop_mesh("CroissantBrooch_Temp", bm, col, v_meta, _col)
    pc.transfer_knn_weights(ob, base_ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    return ob


# ---------------------------------------------------------------------------
# 3D Props 6-9: 4 White Chef Sock Cuffs (`pc.LEG_BONE_GROUPS["FL"|"FR"|"BL"|"BR"]`)
# ---------------------------------------------------------------------------
def create_leg_sock_cuff_object(col, leg_key, leg_cx, leg_cy, body_bvh, base_ob, body_verts):
    """Rolled white chef sock cuff around one leg, embedded 4mm inside leg, isolated per-leg kNN."""
    n_seg = 18
    # (z_world, off_out, off_in, is_stripe)
    z_prof = [
        (0.092, 0.011, -0.004, 0.0),  # Bottom rim right above hoof (minZ=0.092 > 0.0)
        (0.112, 0.012, -0.004, 0.0),  # Mid cuff body
        (0.132, 0.013, -0.004, 1.0),  # Crisp bakery-red accent stripe
        (0.148, 0.015, -0.004, 0.0),  # Rolled top cuff swell
        (0.162, 0.013, -0.004, 0.0),  # Top rounded cuff lip
    ]
    n_z = len(z_prof)

    # Sample exact leg surface radially around (leg_cx, leg_cy)
    surf_pts = [[None] * n_z for _ in range(n_seg)]
    surf_nrms = [[None] * n_z for _ in range(n_seg)]
    for j, (zw, _, _, _) in enumerate(z_prof):
        center = Vector((leg_cx, leg_cy, zw))
        for i in range(n_seg):
            ang = 2.0 * math.pi * (i / n_seg)
            d = Vector((math.cos(ang), math.sin(ang), 0.0))
            loc, nrm, _, _ = body_bvh.ray_cast(center + d * 0.105, -d, 0.105)
            if loc is not None and (loc - center).length <= 0.095:
                surf_pts[i][j] = loc.copy()
                surf_nrms[i][j] = Vector((d.x, d.y, 0.0)).normalized()
            else:
                surf_pts[i][j] = center + d * 0.068
                surf_nrms[i][j] = d

    m_prof = 2 * n_z
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    grid_v = [[None] * m_prof for _ in range(n_seg)]
    v_meta = {}

    for i in range(n_seg):
        seq = []
        for j, (_, off_o, _, stripe) in enumerate(z_prof):
            seq.append((surf_pts[i][j] + surf_nrms[i][j] * off_o, 1.0, stripe))
        for j in range(n_z - 1, -1, -1):
            _, _, off_i, _ = z_prof[j]
            # Slight Z bevel on inner top/bottom rim so caps are cleanly sloped (never flat coplanar)
            dz = -0.003 if j == n_z - 1 else (0.003 if j == 0 else 0.0)
            seq.append((surf_pts[i][j] + surf_nrms[i][j] * off_i + Vector((0.0, 0.0, dz)), 0.0, 0.0))
        for p_i, (co, is_out, stripe) in enumerate(seq):
            v = bm.verts.new(co)
            grid_v[i][p_i] = v
            v_meta[v] = (is_out, stripe)

    for i in range(n_seg):
        in_ = (i + 1) % n_seg
        u0, u1 = 0.02 + 0.96 * (i / n_seg), 0.02 + 0.96 * ((i + 1) / n_seg)
        for p0 in range(m_prof):
            p1 = (p0 + 1) % m_prof
            f = bm.faces.new((grid_v[i][p0], grid_v[in_][p0], grid_v[in_][p1], grid_v[i][p1]))
            f.smooth = True
            v0 = 0.02 + 0.96 * (p0 / m_prof)
            v1 = 0.02 + 0.96 * ((p0 + 1) / m_prof)
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_l].uv = uv

    c_wht = pc.srgb_to_linear("#FAF8F4")[:3]
    c_red = pc.srgb_to_linear("#C8282E")[:3]

    def _col(m):
        is_out, stripe = m
        if is_out > 0.5 and stripe > 0.5:
            return (*c_red, 0.52), (0.0, 0.25, 0.90, 0.40)
        return (*c_wht, 0.60), (0.0, 0.25, 0.90, 0.45)

    ob = _finalize_prop_mesh(f"SockCuff_{leg_key}_Temp", bm, col, v_meta, _col)
    pc.transfer_knn_weights(
        ob, base_ob, body_verts,
        allowed_bones=pc.LEG_BONE_GROUPS[leg_key],
        fallback_bone=f"Leg_{leg_key}_Lower",
    )
    return ob


# ---------------------------------------------------------------------------
# Procedural 3D Lookdev Shader (Baked Brioche + White Linen + 24k Gold Brooch)
# ---------------------------------------------------------------------------
def build_lookdev_material():
    """Create 3D Object-coordinate + Color-Attribute Principled BSDF for BakerBriochePig."""
    mat = bpy.data.materials.new(name=f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    out = pc.find_node(nt, "OUTPUT_MATERIAL")
    bsdf.location, out.location = (1900, 100), (2220, 100)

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

    # 1. Oven-Toasted Brioche Top Crust Gradient (rich amber-brown along crown/back Z=0.58..0.95)
    mr_top = nodes.new("ShaderNodeMapRange"); mr_top.interpolation_type = "SMOOTHSTEP"; mr_top.clamp = True
    mr_top.inputs["From Min"].default_value, mr_top.inputs["From Max"].default_value = 0.56, 0.94
    mr_top.inputs["To Min"].default_value, mr_top.inputs["To Max"].default_value = 0.0, 0.72
    links.new(s_xyz.outputs["Z"], mr_top.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_top.outputs["Result"], s_mask.outputs["Red"]),
                      a_base.outputs["Color"], pc.srgb_to_linear("#B36120"))

    # 2. Soft Buttery Brioche Crumb Underside / Lower Belly (Z=0.42..0.12)
    mr_low = nodes.new("ShaderNodeMapRange"); mr_low.interpolation_type = "SMOOTHSTEP"; mr_low.clamp = True
    mr_low.inputs["From Min"].default_value, mr_low.inputs["From Max"].default_value = 0.44, 0.14
    mr_low.inputs["To Min"].default_value, mr_low.inputs["To Max"].default_value = 0.0, 0.65
    links.new(s_xyz.outputs["Z"], mr_low.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_low.outputs["Result"], s_isl.outputs["Red"]),
                      col, pc.srgb_to_linear("#F6DBA8"))

    # 3. Warm Toasted Peach Blush Cheeks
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
    mr_chk.inputs["To Min"].default_value, mr_chk.inputs["To Max"].default_value = 0.48, 0.0
    links.new(ln_chk.outputs["Value"], mr_chk.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_chk.outputs["Result"], s_isl.outputs["Red"]),
                      col, pc.srgb_to_linear("#E48264"))

    # 4. Soft Warm Cream-Peach Inner Ear Hollow
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, 0.65, s_mask.outputs["Blue"]),
                      col, pc.srgb_to_linear("#F3C89C"))

    # 5. Subtle Snout Rim Depth
    mr_sn = nodes.new("ShaderNodeMapRange"); mr_sn.interpolation_type = "SMOOTHSTEP"; mr_sn.clamp = True
    mr_sn.inputs["From Min"].default_value, mr_sn.inputs["From Max"].default_value = -0.625, -0.530
    mr_sn.inputs["To Min"].default_value, mr_sn.inputs["To Max"].default_value = 0.0, 0.35
    links.new(s_xyz.outputs["Y"], mr_sn.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_sn.outputs["Result"], s_mask.outputs["Green"]),
                      col, pc.srgb_to_linear("#C97E5C"))

    # 6. Gentle Brioche Crumb / Baked Crust Organic Color & Roughness Variation
    ns = nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 22.0, 4.0
    links.new(tc.outputs["Object"], ns.inputs["Vector"])
    mr_cn = nodes.new("ShaderNodeMapRange"); mr_cn.clamp = True
    mr_cn.inputs["From Min"].default_value, mr_cn.inputs["From Max"].default_value = 0.25, 0.75
    mr_cn.inputs["To Min"].default_value, mr_cn.inputs["To Max"].default_value = 0.0, 0.16
    links.new(ns.outputs["Fac"], mr_cn.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_cn.outputs["Result"], s_mask.outputs["Red"]),
                      col, pc.srgb_to_linear("#D28436"))
    links.new(col, bsdf.inputs["Base Color"])

    # 7. Metallic Channel (PropData.Red -> 0.92 on gold croissant brooch, 0.0 elsewhere)
    links.new(s_prop.outputs["Red"], bsdf.inputs["Metallic"])

    # 8. Roughness Channel (PartBase.Alpha + gentle organic variation +-0.04)
    mr_rgh = nodes.new("ShaderNodeMapRange"); mr_rgh.clamp = True
    mr_rgh.inputs["From Min"].default_value, mr_rgh.inputs["From Max"].default_value = 0.25, 0.75
    mr_rgh.inputs["To Min"].default_value, mr_rgh.inputs["To Max"].default_value = -0.04, 0.04
    links.new(ns.outputs["Fac"], mr_rgh.inputs["Value"])
    add_r = nodes.new("ShaderNodeMath"); add_r.operation = "ADD"; add_r.use_clamp = True
    links.new(a_base.outputs["Alpha"], add_r.inputs[0])
    links.new(pc.mul_math(nodes, links, mr_rgh.outputs["Result"], s_prop.outputs["Green"], clamp=False), add_r.inputs[1])
    links.new(add_r.outputs["Value"], bsdf.inputs["Roughness"])

    # 9. Soft Linen / Brioche Micro-Bump (bakes into 2K Normal map)
    ns_b = nodes.new("ShaderNodeTexNoise")
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value = 85.0, 4.0
    links.new(tc.outputs["Object"], ns_b.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.04, 0.0010
    links.new(pc.mul_math(nodes, links, ns_b.outputs["Fac"], a_prop.outputs["Alpha"]), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.50
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    return mat


# ---------------------------------------------------------------------------
# Pairwise Ear vs Toque Clearance Check Across Clips
# ---------------------------------------------------------------------------
def check_toque_ear_clearance(ob, arm, toque_polys, ear_polys):
    sc, ad = bpy.context.scene, arm.animation_data
    prev_pose, prev_act = arm.data.pose_position, ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    prev_frame = sc.frame_current
    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    overlaps = 0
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
                    for gname, pset in (("toque", toque_polys), ("ears", ear_polys)):
                        bm = bmesh.new()
                        bm.from_mesh(eme)
                        bm.faces.ensure_lookup_table()
                        drop = [fa for fa in bm.faces if fa.index not in pset]
                        if drop:
                            bmesh.ops.delete(bm, geom=drop, context="FACES")
                        bvhs[gname] = BVHTree.FromBMesh(bm)
                        bm.free()
                    overlaps += len(bvhs["toque"].overlap(bvhs["ears"]))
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
    return {"pass": overlaps == 0, "overlaps": overlaps}


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--check-poke", action="store_true", help="Verify 0 clipping/poke-through across clips")
    p.add_argument("--preview-render", default=None, help="Optional fast 6-view Cycles preview path")
    args = p.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    ob, arm, col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_verts = set(parts["body"]["verts"])
    body_bvh = pc.build_body_only_bvh(ob, body_verts)

    paint_body_attributes(ob, parts)

    toque_ob = create_chef_toque_object(col)
    apron_ob = create_baker_apron_object(col, body_bvh, ob, body_verts)
    bow_ob = create_back_bow_object(col, body_bvh, ob, body_verts)
    spoon_ob = create_wooden_spoon_object(col, body_bvh, ob, body_verts)
    brooch_ob = create_croissant_brooch_object(col, body_bvh, ob, body_verts)
    cuff_specs = [
        ("FL", +0.145, -0.132),
        ("FR", -0.145, -0.132),
        ("BL", +0.145, +0.303),
        ("BR", -0.145, +0.303),
    ]
    cuff_obs = [create_leg_sock_cuff_object(col, k, cx, cy, body_bvh, ob, body_verts) for k, cx, cy in cuff_specs]
    props = [toque_ob, apron_ob, bow_ob, spoon_ob, brooch_ob] + cuff_obs

    # Record pre-join polygon ranges for pose clearance checks
    n_base = len(ob.data.polygons)
    n_toque = len(toque_ob.data.polygons)
    n_apron = len(apron_ob.data.polygons)
    ear_verts = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    ear_polys = {pl.index for pl in ob.data.polygons if all(v in ear_verts for v in pl.vertices)}

    uv_boxes = pc.pack_props_uv_atlas(
        ob, props, base_u=(0.01, 0.77), base_v=(0.01, 0.99),
        prop_u=(0.79, 0.99), prop_v=(0.01, 0.99), pad=0.004, normalize_props=True,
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

    if tris > 20000:
        raise RuntimeError(f"Triangle count {tris} exceeds Roblox 20,000 limit!")

    if args.check_poke:
        toque_polys = set(range(n_base, n_base + n_toque))
        apron_polys = set(range(n_base + n_toque, n_base + n_toque + n_apron))
        res["toque_ear_clearance"] = check_toque_ear_clearance(ob, arm, toque_polys, ear_polys)
        res["apron_body_poke"] = pc.check_pose_clearance(
            ob, arm, body_verts, apron_polys, bbox_filter=((-0.40, 0.40), (-0.08, 0.28), (0.18, 0.92))
        )
        if not res["toque_ear_clearance"]["pass"]:
            raise RuntimeError(f"Toque/ear overlap detected: {res['toque_ear_clearance']}")
        if not res["apron_body_poke"]["pass"]:
            raise RuntimeError(f"Apron poke-through detected: {res['apron_body_poke']}")

    if args.preview_render:
        os.makedirs(os.path.dirname(os.path.abspath(args.preview_render)), exist_ok=True)
        res["preview_render"] = pc.render_fast_preview(ob, arm, args.preview_render, samples=48, tile_res=512)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    res["blend"] = OUT_BLEND
    print("@@JSON@@" + json.dumps(res))


if __name__ == "__main__":
    main()
