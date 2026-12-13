"""Build MagmaDragonPig (Legendary 3/4, Panel C of 05_Legendary_Pig_Options.png) from NormalPig.blend.

Matches Concept Sheet `05_Legendary_Pig_Options.png` Panel C (Magma Dragon):
  1. Body, Snout, Ears, Eyes & Hooves:
     - Matte Charcoal Volcanic Rock (Roughness ~0.70-0.82) with crisp, sharp glowing
       orange-yellow-red magma cracks (dual-scale Voronoi DISTANCE_TO_EDGE + sharp
       region-modulated width threshold, NOT blurry) across torso, chest, forehead/crown,
       and upper legs, keeping the cute face/cheeks/eyes clean.
     - Glowing lava hooves (charcoal ankle -> crimson -> blazing orange -> radiant yellow
       at hoof bottom) + matte charcoal snout + demonic glowing red dragon eyes (glossy
       Roughness ~0.08 with fiery crimson-red iris, molten ember inner ring, and crisp
       vertical obsidian slit pupil) + glowing fiery orange-red inner ear hollows.
  2. 3D Segmented Curved Dragon Horns (L/R, rigid Head bone 1.0 weight):
     - Positioned between the ears strictly within |X| <= 0.090 clearance, embedded
       deeply into the skull (0 floating islands, 0 ear clipping across Idle/Walk/HappyHop).
     - Sculpted annular keratin/obsidian ridges, dark semi-metallic obsidian base
       transitioning smoothly to glowing fiery orange-red-yellow tips.
  3. 3D Bat/Dragon Wings (L/R, torso-anchored via pc.TORSO_BONES, 0 Root weights):
     - Articulated dark charcoal-obsidian wing bones, knuckles, thumb claw spur, and
       3-bay watertight thickened scalloped fiery orange-red-yellow magma membranes,
       embedded solidly into the upper back/shoulders with 0 floating islands & 0 clipping.
  4. Single unified skinned mesh `MagmaDragonPig_Mesh` (<= 20,000 tris, 24 bones,
     0 Root weights, single non-overlapping 2K UV atlas: base pig U in [0.01, 0.78],
     props U in [0.80, 0.99]), 5-map PBR ready (Color, Metallic, Roughness, Normal, AO).

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 -P build_magma_dragon_pig.py -- --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "MagmaDragonPig"
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, f"{SPECIES}.blend")


# ---------------------------------------------------------------------------
# Color Attribute Painting on Base Pig Mesh
# ---------------------------------------------------------------------------
def paint_body_attributes(ob, parts):
    """Paint unified Face-Corner Color Attributes on base pig mesh:
      - PartBase   : RGB = linear base albedo, A = base roughness
      - PartMask   : R = volcanic rock crack-eligible body/legs/forehead,
                     G = matte charcoal snout face,
                     B = fiery glowing inner ear hollow,
                     A = glowing lava hoof island
      - IslandMask : R = body, G = ear_l, B = ear_r, A = tail
      - PropData   : R = base Metallic, G = rock/basalt micro-bump gate,
                     B = prop ID (0.0=base, 0.35=horn, 0.70=wing bone, 1.0=wing membrane),
                     A = secondary prop scalar (horn ridge / membrane glow factor)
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

    c_rock = pc.srgb_to_linear("#2E2D33")[:3]      # Matte charcoal volcanic basalt
    c_ear = pc.srgb_to_linear("#29282E")[:3]       # Slightly deeper charcoal outer ear
    c_tail = pc.srgb_to_linear("#27262C")[:3]      # Dark charcoal curly tail
    c_snout = pc.srgb_to_linear("#2C2B31")[:3]     # Matte charcoal snout
    c_nostril = pc.srgb_to_linear("#100F13")[:3]   # Deep volcanic obsidian nostrils
    c_eye = pc.srgb_to_linear("#FF2408")[:3]       # Glowing demonic crimson-red dragon eyes (shaded in lookdev)
    c_hoof = pc.srgb_to_linear("#FF6A0A")[:3]      # Base lava hoof orange (shaded by Z)

    snout_v = parts["snout"]["verts"]
    ear_l_v, ear_r_v = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]

    for poly in me.polygons:
        v0 = poly.vertices[0]
        om = orig_mask[poly.loop_start]
        if v0 in eye_v:
            # PropData.B = 0.15 tags demonic glowing red eyes; Roughness = 0.08 glossy cornea
            b, m, isl, pr = (*c_eye, 0.08), (0, 0, 0, 0), (0, 0, 0, 0), (0.0, 0.0, 0.15, 1.0)
        elif v0 in hoof_v:
            b, m, isl, pr = (*c_hoof, 0.30), (0, 0, 0, 1), (0, 0, 0, 0), (0.04, 0.20, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                b, m, pr = (*c_snout, 0.64), (0, 1, 0, 0), (0.04, 0.45, 0.0, 0.0)
            else:
                b, m, pr = (*c_nostril, 0.40), (0, 0, 0, 0), (0.08, 0.20, 0.0, 0.0)
            isl = (0, 0, 0, 0)
        elif v0 in ear_l_v or v0 in ear_r_v:
            inner = 1.0 if om[2] > 0.5 else 0.0
            b = (*c_ear, 0.42 if inner else 0.74)
            m = (0.0, 0.0, inner, 0.0)
            isl = (0.0, 1.0 if v0 in ear_l_v else 0.0, 1.0 if v0 in ear_r_v else 0.0, 0.0)
            pr = (0.06 if not inner else 0.02, 0.65 if not inner else 0.25, 0.0, 0.0)
        elif v0 in tail_v:
            b, m, isl, pr = (*c_tail, 0.75), (0, 0, 0, 0), (0, 0, 0, 1), (0.08, 0.75, 0.0, 0.0)
        else:
            b, m, isl, pr = (*c_rock, 0.76), (1, 0, 0, 0), (1, 0, 0, 0), (0.03, 1.0, 0.0, 0.0)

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


def _add_tube(bm, uv_l, pts, rads, uv_box, vert_meta, meta_fn, n_sides=8,
              oval_scale=(1.0, 1.0), closed_ends=True, tip_cap_scale=0.55):
    """Build a twist-free watertight tube with non-overlapping UVs inside `uv_box`."""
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

    ox, oy = oval_scale
    rings = []
    for i, (p, rad, (fn, fb)) in enumerate(zip(pts, rads, frames)):
        t_frac = i / max(m - 1, 1)
        ring = []
        for s in range(n_sides):
            a = 2.0 * math.pi * (s / n_sides)
            v = bm.verts.new(p + (fn * (ox * math.cos(a)) + fb * (oy * math.sin(a))) * rad)
            vert_meta[v] = meta_fn(t_frac, s / n_sides, i)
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
        vs = bm.verts.new(pts[0] - tans[0] * max(rads[0] * 0.45, 0.002))
        ve = bm.verts.new(pts[-1] + tans[-1] * max(rads[-1] * tip_cap_scale, 0.002))
        vert_meta[vs] = meta_fn(0.0, 0.5, 0)
        vert_meta[ve] = meta_fn(1.0, 0.5, m - 1)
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


def _add_ellipsoid(bm, uv_l, center, ax_u, ax_v, ax_n, rx, ry, rz, uv_box, vert_meta, meta_val, n_u=10, n_v=6):
    (u0, u1), (v0, v1) = uv_box
    rings = []
    for iv in range(1, n_v):
        phi = math.pi * (iv / n_v)
        ring = []
        for iu in range(n_u):
            th = 2.0 * math.pi * (iu / n_u)
            pos = (
                center
                + ax_u * (rx * math.sin(phi) * math.cos(th))
                + ax_v * (ry * math.sin(phi) * math.sin(th))
                + ax_n * (rz * math.cos(phi))
            )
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


def _add_scalloped_membrane(bm, uv_l, curve_a, curve_b, wing_nrm, scallop_depth,
                            billow, half_thk_root, half_thk_edge,
                            uv_front, uv_back, vert_meta, n_u=7, n_v=6, u_min=0.06):
    """Build a watertight, thickened, double-sided scalloped dragon-wing membrane bay.

    - `curve_a(u)` and `curve_b(u)` are callables for u in [0, 1] along the two bounding bones.
    - Front surface + beveled perimeter rim pack cleanly into `uv_front` (0 overlap);
      back surface packs cleanly into `uv_back` (0 overlap).
    - Minimum shell thickness >= 6.0mm (> 1mm z-fighting threshold); side edges sit inset
      2.5mm inside the bounding finger bone tubes so adjacent bays stay 5mm apart (0 z-fighting!)
      while staying completely embedded inside the bones (0 gaps & 0 floating islands).
    """
    nrm_hint = wing_nrm.normalized()
    grid_mid = [[None] * n_v for _ in range(n_u)]
    grid_uv_param = [[None] * n_v for _ in range(n_u)]

    for iu in range(n_u):
        us = iu / (n_u - 1)
        for iv in range(n_v):
            vs = iv / (n_v - 1)
            # Concave scalloped bat/dragon wing trailing arch
            u_lim = 1.0 - scallop_depth * (math.sin(math.pi * vs) ** 1.15)
            u_eff = u_min + us * max(0.05, u_lim - u_min)
            pa_raw = curve_a(u_eff)
            pb_raw = curve_b(u_eff)
            span_vec = pb_raw - pa_raw
            span_len = span_vec.length
            # Separate adjacent bay rims by 5mm inside the finger bones so 0 coplanar z-fighting!
            inset = min(0.0025, 0.18 * span_len) if span_len > 1e-5 else 0.0
            span_dir = span_vec.normalized() if span_len > 1e-5 else Vector((0, 1, 0))
            pa = pa_raw + span_dir * inset
            pb = pb_raw - span_dir * inset
            p = pa * (1.0 - vs) + pb * vs
            # Gentle taut aerodynamic dome billow outward along wing normal
            dom = billow * math.sin(math.pi * vs) * math.sin(math.pi * (us ** 0.85))
            grid_mid[iu][iv] = p + nrm_hint * dom
            grid_uv_param[iu][iv] = (us, vs, u_eff)

    # Compute local surface normals at every grid vertex
    grid_nrm = [[nrm_hint] * n_v for _ in range(n_u)]
    for iu in range(n_u):
        for iv in range(n_v):
            du = grid_mid[min(iu + 1, n_u - 1)][iv] - grid_mid[max(iu - 1, 0)][iv]
            dv = grid_mid[iu][min(iv + 1, n_v - 1)] - grid_mid[iu][max(iv - 1, 0)]
            n = du.cross(dv)
            if n.length < 1e-7:
                n = nrm_hint
            else:
                n.normalize()
                if n.dot(nrm_hint) < 0:
                    n = -n
            grid_nrm[iu][iv] = n

    vf = [[None] * n_v for _ in range(n_u)]
    vb = [[None] * n_v for _ in range(n_u)]
    for iu in range(n_u):
        for iv in range(n_v):
            us, vs, u_eff = grid_uv_param[iu][iv]
            # Thickness tapers gently from root/bones to taut scalloped trailing edge (>= 3.2mm half -> 6.4mm total)
            edge_dist = math.sin(math.pi * vs)
            hth = half_thk_root * (1.0 - 0.35 * us) * (1.0 - 0.25 * edge_dist) + half_thk_edge * (0.35 * us + 0.25 * edge_dist)
            hth = max(hth, 0.0030)
            p = grid_mid[iu][iv]
            n = grid_nrm[iu][iv]
            # Meta: ("mem", u_radial, dist_from_bones)
            meta_v = ("mem", us, edge_dist)
            vf[iu][iv] = bm.verts.new(p + n * hth)
            vb[iu][iv] = bm.verts.new(p - n * hth)
            vert_meta[vf[iu][iv]] = meta_v
            vert_meta[vb[iu][iv]] = meta_v

    # Front UV maps inside [0.06, 0.94] of uv_front; perimeter rim maps in [0.00..0.06] border -> 0 overlap!
    (fu0, fu1), (fv0, fv1) = uv_front
    (bu0, bu1), (bv0, bv1) = uv_back

    def f_uv(us, vs, border=False):
        if not border:
            lu = 0.06 + 0.88 * vs
            lv = 0.06 + 0.88 * us
        else:
            # Push perimeter rim edge cleanly outward into [0.01..0.06] / [0.94..0.99] gutter
            lu = 0.06 + 0.88 * vs
            lv = 0.06 + 0.88 * us
            if us <= 0.001:
                lv = 0.01
            elif us >= 0.999:
                lv = 0.99
            if vs <= 0.001:
                lu = 0.01
            elif vs >= 0.999:
                lu = 0.99
        return (fu0 + lu * (fu1 - fu0), fv0 + lv * (fv1 - fv0))

    def b_uv(us, vs):
        lu = 0.03 + 0.94 * vs
        lv = 0.03 + 0.94 * us
        return (bu0 + lu * (bu1 - bu0), bv0 + lv * (bv1 - bv0))

    # Front faces
    for iu in range(n_u - 1):
        for iv in range(n_v - 1):
            u0, u1 = iu / (n_u - 1), (iu + 1) / (n_u - 1)
            v0, v1 = iv / (n_v - 1), (iv + 1) / (n_v - 1)
            f = bm.faces.new((vf[iu][iv], vf[iu + 1][iv], vf[iu + 1][iv + 1], vf[iu][iv + 1]))
            f.smooth = True
            for lp, uv in zip(f.loops, [f_uv(u0, v0), f_uv(u1, v0), f_uv(u1, v1), f_uv(u0, v1)]):
                lp[uv_l].uv = uv

    # Back faces (reversed winding)
    for iu in range(n_u - 1):
        for iv in range(n_v - 1):
            u0, u1 = iu / (n_u - 1), (iu + 1) / (n_u - 1)
            v0, v1 = iv / (n_v - 1), (iv + 1) / (n_v - 1)
            f = bm.faces.new((vb[iu][iv], vb[iu][iv + 1], vb[iu + 1][iv + 1], vb[iu + 1][iv]))
            f.smooth = True
            for lp, uv in zip(f.loops, [b_uv(u0, v0), b_uv(u0, v1), b_uv(u1, v1), b_uv(u1, v0)]):
                lp[uv_l].uv = uv

    # Watertight Perimeter Rim connecting front & back along all 4 boundaries (maps to front border skirt!)
    # Helper to add rim quad between front (a0, a1) and back (b0, b1)
    def add_rim(iu0, iv0, iu1, iv1):
        us0, vs0 = iu0 / (n_u - 1), iv0 / (n_v - 1)
        us1, vs1 = iu1 / (n_u - 1), iv1 / (n_v - 1)
        f = bm.faces.new((vf[iu0][iv0], vb[iu0][iv0], vb[iu1][iv1], vf[iu1][iv1]))
        f.smooth = True
        for lp, uv in zip(f.loops, [
            f_uv(us0, vs0, False), f_uv(us0, vs0, True),
            f_uv(us1, vs1, True), f_uv(us1, vs1, False),
        ]):
            lp[uv_l].uv = uv

    # Boundary 1: iv = 0 (along Finger A, iu = 0..n_u-1)
    for iu in range(n_u - 1):
        add_rim(iu + 1, 0, iu, 0)
    # Boundary 2: iu = n_u - 1 (scalloped trailing edge, iv = 0..n_v-1)
    for iv in range(n_v - 1):
        add_rim(n_u - 1, iv + 1, n_u - 1, iv)
    # Boundary 3: iv = n_v - 1 (along Finger B, iu = n_u-1..0)
    for iu in range(n_u - 1, 0, -1):
        add_rim(iu - 1, n_v - 1, iu, n_v - 1)
    # Boundary 4: iu = 0 (wrist/root inner edge, iv = n_v-1..0)
    for iv in range(n_v - 1, 0, -1):
        add_rim(0, iv - 1, 0, iv)


# ---------------------------------------------------------------------------
# 3D Prop 1: Segmented Curved Dragon Horns L & R (Head Bone, |X| <= 0.090)
# ---------------------------------------------------------------------------
def create_dragon_horn_object(col, side, body_bvh):
    """Build one sculpted segmented curved dragon horn (side=+1 Left, -1 Right).

    - Rigid Head bone weight (1.0).
    - Strictly satisfies |X| <= 0.090 ear clearance across entire horn & base.
    - Embedded deeply (~14mm) into skull crown so 0 floating islands & 0 gaps.
    - Charcoal-obsidian segmented base transitioning smoothly to glowing fiery orange-red tip.
    """
    sx = float(side)
    sname = "L" if side > 0 else "R"

    # Anchor cleanly on upper forehead/crown between the ears (|X| <= 0.090!)
    probe = Vector((sx * 0.050, -0.368, 1.08))
    hit_loc, hit_nrm, _, _ = body_bvh.find_nearest(probe)
    # Embed base ~16mm into head crown
    p0 = hit_loc - hit_nrm.normalized() * 0.016
    # Bold chunky dragon S-curve matching Panel C:
    # sweeps strongly BACKWARD from crown, then curls UPWARD & forward-hooked at tip!
    # Every vertex strictly satisfies |X| <= 0.090m ear clearance!
    p1 = Vector((sx * 0.056, -0.320, 1.036))
    p2 = Vector((sx * 0.072, -0.200, 1.046))
    p3 = Vector((sx * 0.078, -0.214, 1.156))

    n_st = 28
    ts = [i / (n_st - 1) for i in range(n_st)]
    pts = [_cubic_bez(p0, p1, p2, p3, t) for t in ts]

    # Sculpted annular dragon-horn ridges (6 distinct chunky raised rings & crisp grooves)
    rads = []
    ridge_vals = []
    for t in ts:
        # Chunky tapered dragon horn silhouette (base r=0.036 -> sharp rounded tip r=0.0032)
        base_r = 0.036 * ((1.0 - t) ** 0.74) + 0.0030
        env = math.sin(math.pi * max(0.0, min(1.0, (t - 0.06) / 0.84))) ** 0.55 if 0.06 < t < 0.90 else 0.0
        wave = 0.5 + 0.5 * math.cos(2.0 * math.pi * 6.0 * t)
        ridge = wave ** 1.50
        r_mod = base_r * (1.0 + 0.155 * env * (ridge - 0.35))
        # Clamp X safety strictly inside |X| <= 0.089m
        idx_x = abs(pts[len(rads)].x)
        max_allow_r = max(0.0030, 0.0888 - idx_x)
        rads.append(min(r_mod, max_allow_r))
        ridge_vals.append(ridge * env)

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}

    _add_tube(
        bm, uv_l, pts, rads, ((0.03, 0.97), (0.03, 0.97)), v_meta,
        lambda t_f, _ang, idx: (t_f, ridge_vals[idx]),
        n_sides=14, oval_scale=(1.04, 0.94), closed_ends=True, tip_cap_scale=0.85,
    )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    meta_by_v = [v_meta.get(v, (0.0, 0.0)) for v in bm.verts]

    me = bpy.data.meshes.new(f"DragonHorn_{sname}_Temp")
    bm.to_mesh(me)
    bm.free()

    ab = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    am = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    ai = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    ap = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    c_obs = pc.srgb_to_linear("#26242B")[:3]      # Dark charcoal-obsidian horn base
    c_emb = pc.srgb_to_linear("#9E1E06")[:3]      # Smoldering crimson-red mid horn
    c_org = pc.srgb_to_linear("#F05208")[:3]      # Fiery glowing magma orange upper horn
    c_tip = pc.srgb_to_linear("#FFB828")[:3]      # Radiant amber-orange glowing horn tip

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            t_f, ridge = meta_by_v[me.loops[li].vertex_index]
            # Keep lower ~48% bold dark volcanic charcoal-obsidian, transitioning to fiery orange-red tips (Panel C!)
            groove = max(0.0, 1.0 - ridge) * max(0.0, min(1.0, (t_f - 0.25) / 0.50)) * 0.22
            heat = max(0.0, min(1.0, (t_f - 0.18) / 0.82 + groove * 0.35))

            if heat < 0.42:
                f = heat / 0.42
                f_s = f * f * (3.0 - 2.0 * f)
                rgb = tuple(c_obs[k] * (1.0 - 0.38 * f_s) + c_emb[k] * (0.38 * f_s) for k in range(3))
            elif heat < 0.76:
                f = (heat - 0.42) / 0.34
                f_s = f * f * (3.0 - 2.0 * f)
                c_start = tuple(c_obs[k] * 0.62 + c_emb[k] * 0.38 for k in range(3))
                rgb = tuple(c_start[k] * (1.0 - f_s) + c_org[k] * f_s for k in range(3))
            else:
                f = (heat - 0.76) / 0.24
                f_s = f * f * (3.0 - 2.0 * f)
                rgb = tuple(c_org[k] * (1.0 - f_s) + c_tip[k] * f_s for k in range(3))

            # Semi-metallic obsidian mineral sheen on raised ridges & dark obsidian base (tapers at molten tip)
            cool_f = max(0.0, min(1.0, 1.0 - (t_f - 0.38) / 0.58))
            met = 0.38 * cool_f + 0.34 * ridge * cool_f + 0.08 * (1.0 - cool_f)
            rgh = 0.46 - 0.12 * ridge * cool_f - 0.16 * (1.0 - cool_f)

            ab.data[li].color = (*rgb, max(0.22, min(0.55, rgh)))
            am.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ai.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ap.data[li].color = (max(0.0, min(0.85, met)), 0.55, 0.35, ridge)

    ob = bpy.data.objects.new(f"DragonHorn_{sname}_Temp", me)
    col.objects.link(ob)
    pc.assign_rigid_bone_weights(ob, "Head")
    return ob


# ---------------------------------------------------------------------------
# 3D Prop 2: Bat/Dragon Wings L & R (Obsidian Bones + Scalloped Magma Membranes)
# ---------------------------------------------------------------------------
def create_dragon_wing_object(col, side, base_ob, body_verts, body_bvh):
    """Build one symmetric 3D Bat/Dragon Wing (side=+1 Left, -1 Right).

    - Dark charcoal-obsidian articulated arm, elbow, wrist knuckle, thumb claw spur,
      and 4 radiating finger struts (semi-metallic obsidian sheen).
    - 3 watertight thickened scalloped concave fiery orange-red-yellow magma membranes.
    - Embedded cleanly into upper back/shoulder blade; torso-anchored via pc.TORSO_BONES
      (0 Root weights), 0 floating islands, 0 ear/tail clipping.
    """
    sx = float(side)
    sname = "L" if side > 0 else "R"

    # Find exact upper-back shoulder blade surface behind ears (Y ~ +0.05, |X| ~ 0.19)
    probe_sh = Vector((sx * 0.28, 0.055, 0.87))
    hit_sh, nrm_sh, _, _ = body_bvh.find_nearest(probe_sh)
    p_sh_embed = hit_sh - nrm_sh.normalized() * 0.024

    # Inner rear flank anchor for trailing membrane strut (well clear of tail at Y >= 0.45)
    probe_rear = Vector((sx * 0.30, 0.215, 0.78))
    hit_rear, nrm_rear, _, _ = body_bvh.find_nearest(probe_rear)
    p_rear_embed = hit_rear - nrm_rear.normalized() * 0.022

    # Wing anatomical skeleton landmarks (compact, bold, muscular dragon silhouette matching Panel C!)
    # Both near and far wings frame the silhouette cleanly in Hero 3/4 and Front views
    p_elb = hit_sh + Vector((sx * 0.050, 0.042, 0.050))
    p_wr = hit_sh + Vector((sx * 0.135, 0.032, 0.185))

    # Thumb claw spur pointing forward-upward from wrist peak
    p_claw_mid = p_wr + Vector((sx * 0.018, -0.024, 0.036))
    p_claw_tip = p_wr + Vector((sx * 0.022, -0.050, 0.064))

    # 3 main fanning wing finger tips + inner trailing anchor
    t1 = hit_sh + Vector((sx * 0.390, 0.230, 0.330))  # Hero upper-outer leading dragon wingtip!
    t2 = hit_sh + Vector((sx * 0.330, 0.305, 0.145))  # Mid-outer finger tip
    t3 = hit_sh + Vector((sx * 0.225, 0.295, -0.010)) # Mid-inner finger tip
    t4 = p_rear_embed                                  # Embedded trailing flank anchor

    # Cubic Bezier curves for the 4 radiating wing bones (gentle aerodynamic sail curvature)
    def f1_curve(u):
        c1 = p_wr.lerp(t1, 0.33) + Vector((sx * 0.022, -0.018, 0.040))
        c2 = p_wr.lerp(t1, 0.68) + Vector((sx * 0.018, -0.005, 0.028))
        return _cubic_bez(p_wr, c1, c2, t1, u)

    def f2_curve(u):
        c1 = p_wr.lerp(t2, 0.34) + Vector((sx * 0.026, 0.010, 0.022))
        c2 = p_wr.lerp(t2, 0.68) + Vector((sx * 0.020, 0.018, 0.010))
        return _cubic_bez(p_wr, c1, c2, t2, u)

    def f3_curve(u):
        c1 = p_wr.lerp(t3, 0.35) + Vector((sx * 0.022, 0.018, 0.008))
        c2 = p_wr.lerp(t3, 0.70) + Vector((sx * 0.014, 0.020, 0.002))
        return _cubic_bez(p_wr, c1, c2, t3, u)

    def f4_curve(u):
        # Inner wing strut arches cleanly clear of upper back before diving steeply into rear flank embed!
        mid_arch = hit_sh.lerp(hit_rear, 0.48) + Vector((sx * 0.032, 0.0, 0.038))
        return _cubic_bez(p_wr, p_elb + Vector((sx * 0.015, 0.010, 0.015)), mid_arch, t4, u)

    # Approximate outward normal of the wing blade (pointing forward-outward from the wing face)
    wing_span = (t1 - p_wr).normalized()
    wing_chord = (t3 - p_wr).normalized()
    wing_nrm = wing_span.cross(wing_chord).normalized()
    if wing_nrm.x * sx < 0:
        wing_nrm = -wing_nrm

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    v_meta = {}  # v -> ("bone"|"claw"|"mem", u_val, extra)

    # Non-overlapping local UV layout inside [0.01, 0.99]^2:
    # Bottom strip V [0.01, 0.30]: Wing Bones, Joints & Thumb Claw (8 tidy columns)
    # Middle strip V [0.33, 0.64]: 3 Membrane Bays — Front (outer) surfaces
    # Top strip    V [0.67, 0.98]: 3 Membrane Bays — Back (inner) surfaces
    uv_bones_v = (0.015, 0.295)
    uv_mem_f_v = (0.330, 0.640)
    uv_mem_b_v = (0.675, 0.985)

    def bone_col(idx, total=8):
        w = 0.96 / total
        return ((0.02 + idx * w + 0.005, 0.02 + (idx + 1) * w - 0.005), uv_bones_v)

    # 1. Embedded Shoulder Boss & Upper Wing Arm (Shoulder -> Elbow -> Wrist)
    # Orient boss steeply into body normal so shell crosses back skin cleanly (0 tangent z-fighting!)
    ax_u = (p_wr - p_sh_embed).normalized()
    ax_n = wing_nrm
    ax_v = ax_n.cross(ax_u).normalized()
    sh_nrm = nrm_sh.normalized()
    sh_t1 = (ax_u - sh_nrm * ax_u.dot(sh_nrm)).normalized()
    sh_t2 = sh_nrm.cross(sh_t1).normalized()
    _add_ellipsoid(bm, uv_l, hit_sh - sh_nrm * 0.012, sh_t1, sh_t2, sh_nrm,
                   0.034, 0.028, 0.036, bone_col(0), v_meta, ("bone", 0.05, 0.2), n_u=10, n_v=6)

    n_arm = 10
    arm_pts = [_quad_bez(p_sh_embed, p_elb, p_wr, i / (n_arm - 1)) for i in range(n_arm)]
    arm_rads = [0.023 - 0.006 * (i / (n_arm - 1)) + 0.003 * math.sin(math.pi * (i / (n_arm - 1))) for i in range(n_arm)]
    _add_tube(bm, uv_l, arm_pts, arm_rads, bone_col(1), v_meta,
              lambda tf, _a, _i: ("bone", tf * 0.45, 0.65), n_sides=8)

    # Prominent Wrist Knuckle Joint
    _add_ellipsoid(bm, uv_l, p_wr, ax_u, ax_v, ax_n,
                   0.025, 0.023, 0.022, bone_col(2), v_meta, ("bone", 0.55, 0.85), n_u=10, n_v=6)

    # Sharp Curved Thumb Claw Spur at Wrist Peak
    n_cl = 7
    claw_pts = [_quad_bez(p_wr - Vector((0, 0, 0.006)), p_claw_mid, p_claw_tip, i / (n_cl - 1)) for i in range(n_cl)]
    claw_rads = [0.0135 * ((1.0 - (i / (n_cl - 1))) ** 0.78) + 0.0022 for i in range(n_cl)]
    _add_tube(bm, uv_l, claw_pts, claw_rads, bone_col(3), v_meta,
              lambda tf, _a, _i: ("claw", tf, 0.90), n_sides=8, tip_cap_scale=0.90)

    # 2. Four Articulated Finger Bones (Leading F1, Mid F2, Mid-Inner F3, Inner Trailing F4)
    # Stagger u_start slightly inside the 25mm wrist knuckle so base caps never sit coplanar!
    finger_specs = [
        (f1_curve, 11, 0.0175, 0.0032, 4, 1.00, 0.015),
        (f2_curve, 9,  0.0145, 0.0030, 5, 0.85, 0.032),
        (f3_curve, 8,  0.0130, 0.0028, 6, 0.75, 0.048),
        (f4_curve, 8,  0.0125, 0.0110, 7, 0.50, 0.060),
    ]
    for fn, n_seg, r0, r1, col_i, glow_tip, u0_st in finger_specs:
        f_pts = [fn(u0_st + (1.0 - u0_st) * (i / (n_seg - 1))) for i in range(n_seg)]
        f_rads = []
        for i in range(n_seg):
            u = i / (n_seg - 1)
            # Subtle knuckle bump near u=0.45 for organic dragon-wing bone silhouette
            knuckle = 0.0020 * math.exp(-((u - 0.45) / 0.12) ** 2)
            r_val = r0 * ((1.0 - u) ** 0.75) + r1 * (u ** 0.75) + knuckle
            f_rads.append(r_val)
        _add_tube(bm, uv_l, f_pts, f_rads, bone_col(col_i), v_meta,
                  lambda tf, _a, _i, gt=glow_tip: ("bone", tf, gt), n_sides=8, tip_cap_scale=0.80)

    # 3. Three Watertight Thickened Scalloped Fiery Magma Membrane Bays (staggered u_min inside wrist -> 0 z-fighting!)
    bay_specs = [
        (f1_curve, f2_curve, 0.24, 0.016, 0.0052, 0.0034, 0.055),
        (f2_curve, f3_curve, 0.26, 0.014, 0.0050, 0.0033, 0.085),
        (f3_curve, f4_curve, 0.28, 0.012, 0.0050, 0.0033, 0.115),
    ]
    bw = 0.96 / 3.0
    for bi, (ca, cb, sc_d, bill, hr, he, u_m) in enumerate(bay_specs):
        u0 = 0.02 + bi * bw + 0.008
        u1 = 0.02 + (bi + 1) * bw - 0.008
        _add_scalloped_membrane(
            bm, uv_l, ca, cb, wing_nrm,
            scallop_depth=sc_d, billow=bill, half_thk_root=hr, half_thk_edge=he,
            uv_front=((u0, u1), uv_mem_f_v), uv_back=((u0, u1), uv_mem_b_v),
            vert_meta=v_meta, n_u=7, n_v=6, u_min=u_m,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    meta_by_v = [v_meta.get(v, ("bone", 0.0, 0.5)) for v in bm.verts]

    me = bpy.data.meshes.new(f"DragonWing_{sname}_Temp")
    bm.to_mesh(me)
    bm.free()

    ab = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    am = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    ai = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    ap = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    c_bone = pc.srgb_to_linear("#212026")[:3]      # Dark charcoal-obsidian wing bone
    c_bone_hi = pc.srgb_to_linear("#35323C")[:3]   # Subtle metallic obsidian mineral highlight
    c_claw_tip = pc.srgb_to_linear("#E84A06")[:3]  # Heated molten tip on wrist thumb claw
    c_mem_dark = pc.srgb_to_linear("#260C08")[:3]  # Deep smoldering volcanic charcoal-crimson near bones
    c_mem_red = pc.srgb_to_linear("#A81A04")[:3]   # Deep fiery magma red
    c_mem_org = pc.srgb_to_linear("#F55206")[:3]   # Blazing fiery magma orange wing core (Panel C!)
    c_mem_yel = pc.srgb_to_linear("#FFB21E")[:3]   # Warm glowing amber-gold scalloped heart

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            kind, u_v, extra = meta_by_v[me.loops[li].vertex_index]
            if kind == "bone":
                # Dark charcoal-obsidian bones with semi-metallic obsidian sheen & subtle warm glow at outer tips
                tip_heat = max(0.0, (u_v - 0.82) / 0.18) * (extra * 0.42)
                base_c = tuple(c_bone[k] * (1.0 - 0.32 * u_v) + c_bone_hi[k] * (0.32 * u_v) for k in range(3))
                rgb = tuple(base_c[k] * (1.0 - tip_heat) + c_mem_red[k] * tip_heat for k in range(3))
                met = 0.64 + 0.14 * extra * (1.0 - tip_heat)
                rgh = 0.36 - 0.05 * extra
                pid, psec = 0.70, u_v
            elif kind == "claw":
                # Obsidian wrist claw igniting into glowing magma ember at the very tip
                tip_f = max(0.0, (u_v - 0.58) / 0.42)
                tip_s = tip_f * tip_f * (3.0 - 2.0 * tip_f)
                rgb = tuple(c_bone[k] * (1.0 - tip_s) + c_claw_tip[k] * tip_s for k in range(3))
                met = 0.72 * (1.0 - 0.75 * tip_s)
                rgh = 0.30 - 0.06 * tip_s
                pid, psec = 0.70, u_v
            else:
                # Scalloped magma wing membrane matching Panel C:
                # deep dark charcoal-crimson hugging the wrist & finger bones -> rich fiery red-orange
                # mid-wing -> warm luminous molten amber-orange across scalloped trailing arches!
                edge_d = extra  # 0 at bones, 1 at bay midline
                bone_shadow = max(0.0, min(1.0, (edge_d - 0.08) / 0.48))
                bone_s = bone_shadow * bone_shadow * (3.0 - 2.0 * bone_shadow)
                rad_s = max(0.0, min(1.0, (u_v - 0.12) / 0.88)) ** 0.85
                heat = max(0.0, min(1.0, (0.12 + 0.88 * rad_s) * (0.18 + 0.82 * bone_s)))
                if heat < 0.36:
                    f = heat / 0.36
                    rgb = tuple(c_mem_dark[k] * (1.0 - f) + c_mem_red[k] * f for k in range(3))
                elif heat < 0.72:
                    f = (heat - 0.36) / 0.36
                    rgb = tuple(c_mem_red[k] * (1.0 - f) + c_mem_org[k] * f for k in range(3))
                else:
                    f = (heat - 0.72) / 0.28
                    rgb = tuple(c_mem_org[k] * (1.0 - f) + c_mem_yel[k] * f for k in range(3))
                met = 0.04
                rgh = 0.50 - 0.18 * heat
                pid, psec = 1.00, heat

            ab.data[li].color = (*rgb, rgh)
            am.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ai.data[li].color = (0.0, 0.0, 0.0, 0.0)
            ap.data[li].color = (met, 0.40 if pid < 0.9 else 0.18, pid, psec)

    ob = bpy.data.objects.new(f"DragonWing_{sname}_Temp", me)
    col.objects.link(ob)

    # Torso anchor via pc.TORSO_BONES (0 Root weights!): sample coherent torso weights
    # midway between shoulder and rear flank anchors so the wing tracks Spine/Chest smoothly
    # with ZERO stretching and ZERO root weights!
    anchor_pt = hit_sh.lerp(hit_rear, 0.35)
    kd, wtable = pc.build_weight_kdtree(base_ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    root_wmap = pc.sample_knn_weights(kd, wtable, anchor_pt, k=12, power=2.0, max_inf=4, fallback_bone="Spine")
    for bname, bw in root_wmap.items():
        vg = ob.vertex_groups.new(name=bname)
        vg.add(list(range(len(me.vertices))), bw, "REPLACE")
    return ob


# ---------------------------------------------------------------------------
# Procedural 3D Lookdev Shader (Crisp Voronoi Magma Cracks + Volcanic Basalt)
# ---------------------------------------------------------------------------
def build_lookdev_material():
    """Create 3D Object-coordinate + Color-Attribute Principled BSDF for MagmaDragonPig.

    Key visual targets matching Panel C:
      - Matte charcoal volcanic basalt rock (Roughness ~0.72-0.82) with porous stone bump.
      - Crisp, sharp, angular glowing orange-yellow-red magma cracks (dual-scale 3D Voronoi
        DISTANCE_TO_EDGE with jagged fracture warp & width-modulated sharp cutoff, NOT blurry!)
        across torso, chest, forehead/crown, and legs; clean cute charcoal face/cheeks/eyes.
      - Glowing lava hooves + smooth ankle ember gradient (charcoal ankle -> molten yellow bottom).
      - Fiery glowing inner ear hollows framed by dark charcoal outer ears.
      - Semi-metallic obsidian mineral sheen on dragon horn ridges, wing bones/claws, and
        crisp volcanic crack rim edges (bakes rich 5-map 2K PBR including Metallic).
    """
    mat = bpy.data.materials.new(name=f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    out = pc.find_node(nt, "OUTPUT_MATERIAL")
    bsdf.location, out.location = (2400, 100), (2720, 100)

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

    # --- 1. Volcanic Basalt Subtle Shading & Porous Stone Micro-Variation ---
    ns_rock = nodes.new("ShaderNodeTexNoise")
    ns_rock.inputs["Scale"].default_value = 34.0
    ns_rock.inputs["Detail"].default_value = 8.0
    ns_rock.inputs["Roughness"].default_value = 0.65
    links.new(tc.outputs["Object"], ns_rock.inputs["Vector"])

    # Subtle top charcoal volcanic highlight (crown/back catches soft ash-charcoal tone)
    mr_top = nodes.new("ShaderNodeMapRange"); mr_top.interpolation_type = "SMOOTHSTEP"; mr_top.clamp = True
    mr_top.inputs["From Min"].default_value, mr_top.inputs["From Max"].default_value = 0.45, 0.96
    mr_top.inputs["To Min"].default_value, mr_top.inputs["To Max"].default_value = 0.0, 0.36
    links.new(s_xyz.outputs["Z"], mr_top.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_top.outputs["Result"], s_mask.outputs["Red"]),
                      a_base.outputs["Color"], pc.srgb_to_linear("#3E3D45"))

    # Subtle porous basalt dark speckle variation on rock surfaces
    mr_sp = nodes.new("ShaderNodeMapRange"); mr_sp.clamp = True
    mr_sp.inputs["From Min"].default_value, mr_sp.inputs["From Max"].default_value = 0.30, 0.72
    mr_sp.inputs["To Min"].default_value, mr_sp.inputs["To Max"].default_value = 0.0, 0.24
    links.new(ns_rock.outputs["Fac"], mr_sp.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_sp.outputs["Result"], s_mask.outputs["Red"]),
                      col, pc.srgb_to_linear("#1E1D22"))

    # --- 2. Matte Charcoal Snout Depth Rim ---
    mr_sn = nodes.new("ShaderNodeMapRange"); mr_sn.interpolation_type = "SMOOTHSTEP"; mr_sn.clamp = True
    mr_sn.inputs["From Min"].default_value, mr_sn.inputs["From Max"].default_value = -0.635, -0.525
    mr_sn.inputs["To Min"].default_value, mr_sn.inputs["To Max"].default_value = 0.0, 0.42
    links.new(s_xyz.outputs["Y"], mr_sn.inputs["Value"])
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mr_sn.outputs["Result"], s_mask.outputs["Green"]),
                      col, pc.srgb_to_linear("#1D1C21"))

    # --- 3. Glowing Fiery Orange-Red Inner Ear Hollow (Panel C Detail!) ---
    sub_ear = nodes.new("ShaderNodeVectorMath"); sub_ear.operation = "SUBTRACT"
    sub_ear.inputs[1].default_value = (0.235, -0.285, 0.855)
    links.new(sym_xyz.outputs["Vector"], sub_ear.inputs[0])
    ln_ear = nodes.new("ShaderNodeVectorMath"); ln_ear.operation = "LENGTH"
    links.new(sub_ear.outputs["Vector"], ln_ear.inputs[0])
    mr_ear = nodes.new("ShaderNodeMapRange"); mr_ear.interpolation_type = "SMOOTHSTEP"; mr_ear.clamp = True
    mr_ear.inputs["From Min"].default_value, mr_ear.inputs["From Max"].default_value = 0.015, 0.130
    mr_ear.inputs["To Min"].default_value, mr_ear.inputs["To Max"].default_value = 1.0, 0.0
    links.new(ln_ear.outputs["Value"], mr_ear.inputs["Value"])
    ear_ramp = nodes.new("ShaderNodeValToRGB")
    ear_ramp.color_ramp.elements[0].position, ear_ramp.color_ramp.elements[0].color = 0.0, pc.srgb_to_linear("#26242A")
    e_em = ear_ramp.color_ramp.elements.new(0.42); e_em.color = pc.srgb_to_linear("#9C1B05")
    ear_ramp.color_ramp.elements[-1].position, ear_ramp.color_ramp.elements[-1].color = 0.90, pc.srgb_to_linear("#EE5808")
    links.new(mr_ear.outputs["Result"], ear_ramp.inputs["Fac"])
    col = pc.mix_rgba(nodes, links, s_mask.outputs["Blue"], col, ear_ramp.outputs["Color"])

    # --- 4. Glowing Lava Hooves + Crisp Charcoal-to-Lava Ankle Collar ---
    # 4a. Hoof Island (Z = 0.000..0.092): blazing yellow-orange bottom -> fiery orange -> crimson collar
    mr_hf = nodes.new("ShaderNodeMapRange"); mr_hf.clamp = True
    mr_hf.inputs["From Min"].default_value, mr_hf.inputs["From Max"].default_value = 0.004, 0.092
    mr_hf.inputs["To Min"].default_value, mr_hf.inputs["To Max"].default_value = 0.0, 1.0
    links.new(s_xyz.outputs["Z"], mr_hf.inputs["Value"])
    hoof_ramp = nodes.new("ShaderNodeValToRGB")
    hoof_ramp.color_ramp.elements[0].position, hoof_ramp.color_ramp.elements[0].color = 0.0, pc.srgb_to_linear("#FFD942")
    h1 = hoof_ramp.color_ramp.elements.new(0.30); h1.color = pc.srgb_to_linear("#FF8E12")
    h2 = hoof_ramp.color_ramp.elements.new(0.64); h2.color = pc.srgb_to_linear("#EE3E06")
    hoof_ramp.color_ramp.elements[-1].position, hoof_ramp.color_ramp.elements[-1].color = 0.96, pc.srgb_to_linear("#7A1404")
    links.new(mr_hf.outputs["Result"], hoof_ramp.inputs["Fac"])
    col = pc.mix_rgba(nodes, links, a_mask.outputs["Alpha"], col, hoof_ramp.outputs["Color"])

    # 4b. Tight Lower-Ankle Glow on Body Island (Z = 0.082..0.114) bridging charcoal leg -> lava hoof cleanly
    mr_ank = nodes.new("ShaderNodeMapRange"); mr_ank.interpolation_type = "SMOOTHSTEP"; mr_ank.clamp = True
    mr_ank.inputs["From Min"].default_value, mr_ank.inputs["From Max"].default_value = 0.114, 0.082
    mr_ank.inputs["To Min"].default_value, mr_ank.inputs["To Max"].default_value = 0.0, 1.0
    links.new(s_xyz.outputs["Z"], mr_ank.inputs["Value"])
    ank_mask = pc.mul_math(nodes, links, mr_ank.outputs["Result"], s_isl.outputs["Red"])
    ank_ramp = nodes.new("ShaderNodeValToRGB")
    ank_ramp.color_ramp.elements[0].position, ank_ramp.color_ramp.elements[0].color = 0.0, pc.srgb_to_linear("#2E2D33")
    ak1 = ank_ramp.color_ramp.elements.new(0.55); ak1.color = pc.srgb_to_linear("#5C1205")
    ank_ramp.color_ramp.elements[-1].position, ank_ramp.color_ramp.elements[-1].color = 0.96, pc.srgb_to_linear("#B82405")
    links.new(ank_mask, ank_ramp.inputs["Fac"])
    col = pc.mix_rgba(nodes, links, ank_mask, col, ank_ramp.outputs["Color"])

    # --- 5. CRISP, SHARP GLOWING MAGMA CRACKS (Dual-Scale Voronoi DISTANCE_TO_EDGE) ---
    # 5a. Anatomical region mask matching Panel C:
    #     Clean matte charcoal cute face, eyes, cheeks & temples; crisp branching crown/forehead
    #     fissures around horn bases; bold fiery magma web across neck, chest, flanks, back & upper legs!
    sub_face = nodes.new("ShaderNodeVectorMath"); sub_face.operation = "SUBTRACT"
    sub_face.inputs[1].default_value = (0.0, -0.435, 0.625)
    links.new(sym_xyz.outputs["Vector"], sub_face.inputs[0])
    sc_face = nodes.new("ShaderNodeVectorMath"); sc_face.operation = "MULTIPLY"
    sc_face.inputs[1].default_value = (1.0 / 0.39, 1.0 / 0.295, 1.0 / 0.225)
    links.new(sub_face.outputs["Vector"], sc_face.inputs[0])
    ln_face = nodes.new("ShaderNodeVectorMath"); ln_face.operation = "LENGTH"
    links.new(sc_face.outputs["Vector"], ln_face.inputs[0])
    mr_face_clear = nodes.new("ShaderNodeMapRange"); mr_face_clear.interpolation_type = "SMOOTHSTEP"; mr_face_clear.clamp = True
    mr_face_clear.inputs["From Min"].default_value, mr_face_clear.inputs["From Max"].default_value = 0.82, 1.15
    mr_face_clear.inputs["To Min"].default_value, mr_face_clear.inputs["To Max"].default_value = 0.0, 1.0
    links.new(ln_face.outputs["Value"], mr_face_clear.inputs["Value"])

    # Forehead/crown magma fissure zone (around horn bases & descending smoothly onto upper brow)
    sub_fh = nodes.new("ShaderNodeVectorMath"); sub_fh.operation = "SUBTRACT"
    sub_fh.inputs[1].default_value = (0.0, -0.375, 0.945)
    links.new(sym_xyz.outputs["Vector"], sub_fh.inputs[0])
    sc_fh = nodes.new("ShaderNodeVectorMath"); sc_fh.operation = "MULTIPLY"
    sc_fh.inputs[1].default_value = (1.0 / 0.165, 1.0 / 0.175, 1.0 / 0.155)
    links.new(sub_fh.outputs["Vector"], sc_fh.inputs[0])
    ln_fh = nodes.new("ShaderNodeVectorMath"); ln_fh.operation = "LENGTH"
    links.new(sc_fh.outputs["Vector"], ln_fh.inputs[0])
    mr_fh = nodes.new("ShaderNodeMapRange"); mr_fh.interpolation_type = "SMOOTHSTEP"; mr_fh.clamp = True
    mr_fh.inputs["From Min"].default_value, mr_fh.inputs["From Max"].default_value = 0.96, 0.42
    mr_fh.inputs["To Min"].default_value, mr_fh.inputs["To Max"].default_value = 0.0, 0.90
    links.new(ln_fh.outputs["Value"], mr_fh.inputs["Value"])

    # Taper cracks cleanly above lower ankle so dark charcoal frames the glowing lava hooves
    mr_z_ank = nodes.new("ShaderNodeMapRange"); mr_z_ank.interpolation_type = "SMOOTHSTEP"; mr_z_ank.clamp = True
    mr_z_ank.inputs["From Min"].default_value, mr_z_ank.inputs["From Max"].default_value = 0.120, 0.215
    mr_z_ank.inputs["To Min"].default_value, mr_z_ank.inputs["To Max"].default_value = 0.0, 1.0
    links.new(s_xyz.outputs["Z"], mr_z_ank.inputs["Value"])

    reg_raw = pc.max_math(nodes, links, mr_face_clear.outputs["Result"], mr_fh.outputs["Result"])
    reg_mask = pc.mul_math(nodes, links, pc.mul_math(nodes, links, reg_raw, mr_z_ank.outputs["Result"]), s_mask.outputs["Red"])

    # 5b. Capsule-Normal Projection + Controlled Jagged Fracture Warp:
    # Project Object coords radially onto a seamless shell around the pig's spine capsule
    # (0, clamp(Y, -0.32, 0.28), 0.52) so 3D Voronoi cell walls slice PERPENDICULAR to the skin
    # everywhere (ZERO UV seams AND ZERO tangent grazing-plane blobs/puddles!).
    cl_y = nodes.new("ShaderNodeClamp")
    cl_y.inputs["Min"].default_value = -0.32
    cl_y.inputs["Max"].default_value = 0.28
    links.new(s_xyz.outputs["Y"], cl_y.inputs["Value"])

    p_axis = nodes.new("ShaderNodeCombineXYZ")
    p_axis.inputs["X"].default_value = 0.0
    links.new(cl_y.outputs["Result"], p_axis.inputs["Y"])
    p_axis.inputs["Z"].default_value = 0.52

    v_rad = nodes.new("ShaderNodeVectorMath"); v_rad.operation = "SUBTRACT"
    links.new(tc.outputs["Object"], v_rad.inputs[0])
    links.new(p_axis.outputs["Vector"], v_rad.inputs[1])

    v_nrm = nodes.new("ShaderNodeVectorMath"); v_nrm.operation = "NORMALIZE"
    links.new(v_rad.outputs["Vector"], v_nrm.inputs[0])
    v_shell = nodes.new("ShaderNodeVectorMath"); v_shell.operation = "SCALE"
    v_shell.inputs["Scale"].default_value = 0.36
    links.new(v_nrm.outputs["Vector"], v_shell.inputs[0])

    # Seamless projected surface point blended softly with Object coords (clean on legs & flanks)
    p_surf = nodes.new("ShaderNodeVectorMath"); p_surf.operation = "ADD"
    links.new(p_axis.outputs["Vector"], p_surf.inputs[0])
    links.new(v_shell.outputs["Vector"], p_surf.inputs[1])

    p_mix = nodes.new("ShaderNodeMix"); p_mix.data_type = "VECTOR"
    p_mix.inputs["Factor"].default_value = 0.22
    links.new(p_surf.outputs["Vector"], p_mix.inputs["A"])
    links.new(tc.outputs["Object"], p_mix.inputs["B"])

    p_seed = nodes.new("ShaderNodeVectorMath"); p_seed.operation = "ADD"
    p_seed.inputs[1].default_value = (1.18, 0.43, -0.71)
    links.new(p_mix.outputs["Result"], p_seed.inputs[0])

    ns_warp = nodes.new("ShaderNodeTexNoise")
    ns_warp.inputs["Scale"].default_value = 6.5
    ns_warp.inputs["Detail"].default_value = 3.0
    ns_warp.inputs["Roughness"].default_value = 0.52
    links.new(p_seed.outputs["Vector"], ns_warp.inputs["Vector"])

    sub_w = nodes.new("ShaderNodeVectorMath"); sub_w.operation = "SUBTRACT"
    sub_w.inputs[1].default_value = (0.5, 0.5, 0.5)
    links.new(ns_warp.outputs["Color"], sub_w.inputs[0])
    sc_w = nodes.new("ShaderNodeVectorMath"); sc_w.operation = "SCALE"
    sc_w.inputs["Scale"].default_value = 0.022
    links.new(sub_w.outputs["Vector"], sc_w.inputs[0])
    p_warp = nodes.new("ShaderNodeVectorMath"); p_warp.operation = "ADD"
    links.new(p_seed.outputs["Vector"], p_warp.inputs[0])
    links.new(sc_w.outputs["Vector"], p_warp.inputs[1])

    # 5c. Primary Tectonic Voronoi DISTANCE_TO_EDGE Fissures (sharp width modulation, NO blotches!)
    vor1 = nodes.new("ShaderNodeTexVoronoi")
    vor1.voronoi_dimensions = "3D"
    vor1.feature = "DISTANCE_TO_EDGE"
    vor1.inputs["Scale"].default_value = 5.6
    vor1.inputs["Randomness"].default_value = 0.86
    links.new(p_warp.outputs["Vector"], vor1.inputs["Vector"])

    # Crisp tectonic crack width w1 = 0.036 * reg_mask -> tapers cleanly to pointed tips (ZERO blur!)
    w1 = pc.mul_math(nodes, links, reg_mask, 0.036, clamp=False)
    diff1 = nodes.new("ShaderNodeMath"); diff1.operation = "SUBTRACT"; diff1.use_clamp = False
    links.new(w1, diff1.inputs[0])
    links.new(vor1.outputs["Distance"], diff1.inputs[1])
    mr_c1 = nodes.new("ShaderNodeMapRange"); mr_c1.clamp = True
    mr_c1.inputs["From Min"].default_value, mr_c1.inputs["From Max"].default_value = 0.0, 0.028
    mr_c1.inputs["To Min"].default_value, mr_c1.inputs["To Max"].default_value = 0.0, 1.0
    links.new(diff1.outputs["Value"], mr_c1.inputs["Value"])

    # 5d. Secondary Fine Branching Voronoi Cracks (delicate volcanic fissures across torso flanks)
    p_warp2 = nodes.new("ShaderNodeVectorMath"); p_warp2.operation = "ADD"
    p_warp2.inputs[1].default_value = (1.73, -1.89, 1.11)
    links.new(p_warp.outputs["Vector"], p_warp2.inputs[0])
    vor2 = nodes.new("ShaderNodeTexVoronoi")
    vor2.voronoi_dimensions = "3D"
    vor2.feature = "DISTANCE_TO_EDGE"
    vor2.inputs["Scale"].default_value = 11.0
    vor2.inputs["Randomness"].default_value = 0.90
    links.new(p_warp2.outputs["Vector"], vor2.inputs["Vector"])

    mr_reg2 = nodes.new("ShaderNodeMapRange"); mr_reg2.clamp = True
    mr_reg2.inputs["From Min"].default_value, mr_reg2.inputs["From Max"].default_value = 0.65, 0.95
    mr_reg2.inputs["To Min"].default_value, mr_reg2.inputs["To Max"].default_value = 0.0, 1.0
    links.new(reg_mask, mr_reg2.inputs["Value"])
    w2 = pc.mul_math(nodes, links, mr_reg2.outputs["Result"], 0.017, clamp=False)
    diff2 = nodes.new("ShaderNodeMath"); diff2.operation = "SUBTRACT"; diff2.use_clamp = False
    links.new(w2, diff2.inputs[0])
    links.new(vor2.outputs["Distance"], diff2.inputs[1])
    mr_c2 = nodes.new("ShaderNodeMapRange"); mr_c2.clamp = True
    mr_c2.inputs["From Min"].default_value, mr_c2.inputs["From Max"].default_value = 0.0, 0.018
    mr_c2.inputs["To Min"].default_value, mr_c2.inputs["To Max"].default_value = 0.0, 0.65
    links.new(diff2.outputs["Value"], mr_c2.inputs["Value"])

    crack_val = pc.max_math(nodes, links, mr_c1.outputs["Result"], mr_c2.outputs["Result"])

    # Ultra-crisp binary-like alpha gate so volcanic basalt edges are RAZOR SHARP!
    mr_crack_alpha = nodes.new("ShaderNodeMapRange"); mr_crack_alpha.clamp = True
    mr_crack_alpha.inputs["From Min"].default_value, mr_crack_alpha.inputs["From Max"].default_value = 0.02, 0.14
    mr_crack_alpha.inputs["To Min"].default_value, mr_crack_alpha.inputs["To Max"].default_value = 0.0, 1.0
    links.new(crack_val, mr_crack_alpha.inputs["Value"])

    # Rich Fiery Magma Temperature Gradient (Panel C): Crimson Rim -> Deep Fiery Orange -> Molten Amber-Gold Core!
    mag_ramp = nodes.new("ShaderNodeValToRGB")
    mag_ramp.color_ramp.elements[0].position, mag_ramp.color_ramp.elements[0].color = 0.04, pc.srgb_to_linear("#B81C04")
    m1 = mag_ramp.color_ramp.elements.new(0.32); m1.color = pc.srgb_to_linear("#F24A06")
    m2 = mag_ramp.color_ramp.elements.new(0.68); m2.color = pc.srgb_to_linear("#FF8C10")
    mag_ramp.color_ramp.elements[-1].position, mag_ramp.color_ramp.elements[-1].color = 0.94, pc.srgb_to_linear("#FFE258")
    links.new(crack_val, mag_ramp.inputs["Fac"])

    col = pc.mix_rgba(nodes, links, mr_crack_alpha.outputs["Result"], col, mag_ramp.outputs["Color"])

    # --- 6. Subtle Molten Magma Currents on Wing Membranes (PropData.Blue > 0.9) ---
    mr_is_mem = nodes.new("ShaderNodeMapRange"); mr_is_mem.clamp = True
    mr_is_mem.inputs["From Min"].default_value, mr_is_mem.inputs["From Max"].default_value = 0.88, 0.96
    mr_is_mem.inputs["To Min"].default_value, mr_is_mem.inputs["To Max"].default_value = 0.0, 1.0
    links.new(s_prop.outputs["Blue"], mr_is_mem.inputs["Value"])

    ns_mem = nodes.new("ShaderNodeTexNoise")
    ns_mem.inputs["Scale"].default_value = 14.0
    ns_mem.inputs["Detail"].default_value = 4.0
    ns_mem.inputs["Distortion"].default_value = 0.85
    links.new(tc.outputs["Object"], ns_mem.inputs["Vector"])
    mr_mv = nodes.new("ShaderNodeMapRange"); mr_mv.clamp = True
    mr_mv.inputs["From Min"].default_value, mr_mv.inputs["From Max"].default_value = 0.48, 0.78
    mr_mv.inputs["To Min"].default_value, mr_mv.inputs["To Max"].default_value = 0.0, 0.24
    links.new(ns_mem.outputs["Fac"], mr_mv.inputs["Value"])
    mem_vein = pc.mul_math(nodes, links, pc.mul_math(nodes, links, mr_mv.outputs["Result"], mr_is_mem.outputs["Result"]), a_prop.outputs["Alpha"])
    col = pc.mix_rgba(nodes, links, mem_vein, col, pc.srgb_to_linear("#FFCF44"))

    # --- 6b. Demonic Glowing Red Dragon Eyes (PropData.Blue == 0.15) ---
    # Crisp vertical obsidian dragon slit pupil framed by blazing fiery red-orange inner ring
    # and intense crimson-red iris tapering to deep volcanic crimson at the outer socket rim.
    mr_eye_lo = nodes.new("ShaderNodeMapRange"); mr_eye_lo.clamp = True
    mr_eye_lo.inputs["From Min"].default_value, mr_eye_lo.inputs["From Max"].default_value = 0.08, 0.13
    mr_eye_lo.inputs["To Min"].default_value, mr_eye_lo.inputs["To Max"].default_value = 0.0, 1.0
    links.new(s_prop.outputs["Blue"], mr_eye_lo.inputs["Value"])
    mr_eye_hi = nodes.new("ShaderNodeMapRange"); mr_eye_hi.clamp = True
    mr_eye_hi.inputs["From Min"].default_value, mr_eye_hi.inputs["From Max"].default_value = 0.17, 0.22
    mr_eye_hi.inputs["To Min"].default_value, mr_eye_hi.inputs["To Max"].default_value = 1.0, 0.0
    links.new(s_prop.outputs["Blue"], mr_eye_hi.inputs["Value"])
    eye_mask = pc.mul_math(nodes, links, mr_eye_lo.outputs["Result"], mr_eye_hi.outputs["Result"])

    # Local eye-front vector relative to symmetric eye front center (0.158, -0.552, 0.7025)
    # Slightly angled outward (+X) to align cleanly with the pig's cute cheek curvature
    sub_ey = nodes.new("ShaderNodeVectorMath"); sub_ey.operation = "SUBTRACT"
    sub_ey.inputs[1].default_value = (0.158, -0.552, 0.7025)
    links.new(sym_xyz.outputs["Vector"], sub_ey.inputs[0])

    # Radial iris distance r_iris (0 at eye center -> 1.0 at outer eye socket)
    sc_iris = nodes.new("ShaderNodeVectorMath"); sc_iris.operation = "MULTIPLY"
    sc_iris.inputs[1].default_value = (1.0 / 0.043, 1.0 / 0.048, 1.0 / 0.043)
    links.new(sub_ey.outputs["Vector"], sc_iris.inputs[0])
    ln_iris = nodes.new("ShaderNodeVectorMath"); ln_iris.operation = "LENGTH"
    links.new(sc_iris.outputs["Vector"], ln_iris.inputs[0])

    # Subtle radial fiery ember striations inside the crimson iris
    ns_iris = nodes.new("ShaderNodeTexNoise")
    ns_iris.inputs["Scale"].default_value = 48.0
    ns_iris.inputs["Detail"].default_value = 4.0
    links.new(sym_xyz.outputs["Vector"], ns_iris.inputs["Vector"])
    mr_in = nodes.new("ShaderNodeMapRange"); mr_in.clamp = True
    mr_in.inputs["From Min"].default_value, mr_in.inputs["From Max"].default_value = 0.25, 0.75
    mr_in.inputs["To Min"].default_value, mr_in.inputs["To Max"].default_value = -0.07, 0.07
    links.new(ns_iris.outputs["Fac"], mr_in.inputs["Value"])
    iris_fac = nodes.new("ShaderNodeMath"); iris_fac.operation = "ADD"; iris_fac.use_clamp = True
    links.new(ln_iris.outputs["Value"], iris_fac.inputs[0])
    links.new(mr_in.outputs["Result"], iris_fac.inputs[1])

    # Blazing demonic red iris gradient: vivid high-contrast glowing crimson-red across visible iris
    # so eyes pop sharply against dark charcoal face from close-up & game-camera distances!
    eye_ramp = nodes.new("ShaderNodeValToRGB")
    eye_ramp.color_ramp.elements[0].position, eye_ramp.color_ramp.elements[0].color = 0.00, pc.srgb_to_linear("#FFA81E")
    er1 = eye_ramp.color_ramp.elements.new(0.28); er1.color = pc.srgb_to_linear("#FF3A08")
    er2 = eye_ramp.color_ramp.elements.new(0.62); er2.color = pc.srgb_to_linear("#F21406")
    er3 = eye_ramp.color_ramp.elements.new(0.84); er3.color = pc.srgb_to_linear("#B00904")
    eye_ramp.color_ramp.elements[-1].position, eye_ramp.color_ramp.elements[-1].color = 0.99, pc.srgb_to_linear("#4A0404")
    links.new(iris_fac.outputs["Value"], eye_ramp.inputs["Fac"])

    # Fierce vertical dragon slit pupil centered on the front of the eyeball
    sc_slit = nodes.new("ShaderNodeVectorMath"); sc_slit.operation = "MULTIPLY"
    sc_slit.inputs[1].default_value = (1.0 / 0.0072, 1.0 / 0.055, 1.0 / 0.026)
    links.new(sub_ey.outputs["Vector"], sc_slit.inputs[0])
    ln_slit = nodes.new("ShaderNodeVectorMath"); ln_slit.operation = "LENGTH"
    links.new(sc_slit.outputs["Vector"], ln_slit.inputs[0])
    mr_slit = nodes.new("ShaderNodeMapRange"); mr_slit.clamp = True
    mr_slit.inputs["From Min"].default_value, mr_slit.inputs["From Max"].default_value = 0.78, 0.98
    mr_slit.inputs["To Min"].default_value, mr_slit.inputs["To Max"].default_value = 1.0, 0.0
    links.new(ln_slit.outputs["Value"], mr_slit.inputs["Value"])

    # Glowing molten orange-gold rim halo hugging the black vertical dragon slit!
    mr_slit_glow = nodes.new("ShaderNodeMapRange"); mr_slit_glow.clamp = True
    mr_slit_glow.inputs["From Min"].default_value, mr_slit_glow.inputs["From Max"].default_value = 0.95, 1.55
    mr_slit_glow.inputs["To Min"].default_value, mr_slit_glow.inputs["To Max"].default_value = 0.80, 0.0
    links.new(ln_slit.outputs["Value"], mr_slit_glow.inputs["Value"])

    eye_col = pc.mix_rgba(nodes, links, mr_slit_glow.outputs["Result"], eye_ramp.outputs["Color"], pc.srgb_to_linear("#FFD438"))
    eye_col = pc.mix_rgba(nodes, links, mr_slit.outputs["Result"], eye_col, pc.srgb_to_linear("#090202"))
    col = pc.mix_rgba(nodes, links, eye_mask, col, eye_col)

    links.new(col, bsdf.inputs["Base Color"])

    # --- 7. Metallic Channel (Obsidian Mineral Sheen on Horn Ridges, Wing Bones & Crack Bevel Edges!) ---
    # Cooled glassy obsidian rim right next to primary volcanic cracks (diff1 in [-0.022, 0.0])
    mr_rim_lo = nodes.new("ShaderNodeMapRange"); mr_rim_lo.clamp = True
    mr_rim_lo.inputs["From Min"].default_value, mr_rim_lo.inputs["From Max"].default_value = -0.026, -0.004
    mr_rim_lo.inputs["To Min"].default_value, mr_rim_lo.inputs["To Max"].default_value = 0.0, 1.0
    links.new(diff1.outputs["Value"], mr_rim_lo.inputs["Value"])
    mr_rim_hi = nodes.new("ShaderNodeMapRange"); mr_rim_hi.clamp = True
    mr_rim_hi.inputs["From Min"].default_value, mr_rim_hi.inputs["From Max"].default_value = -0.002, 0.010
    mr_rim_hi.inputs["To Min"].default_value, mr_rim_hi.inputs["To Max"].default_value = 1.0, 0.0
    links.new(diff1.outputs["Value"], mr_rim_hi.inputs["Value"])
    obsidian_rim = pc.mul_math(nodes, links, pc.mul_math(nodes, links, mr_rim_lo.outputs["Result"], mr_rim_hi.outputs["Result"]), reg_mask)

    met_rim = pc.mul_math(nodes, links, obsidian_rim, 0.28)
    met_out = pc.max_math(nodes, links, s_prop.outputs["Red"], met_rim)
    # Zero metallic inside molten magma core so liquid lava stays bright & glowing!
    inv_crack = nodes.new("ShaderNodeMath"); inv_crack.operation = "SUBTRACT"; inv_crack.use_clamp = True
    inv_crack.inputs[0].default_value = 1.0
    links.new(mr_crack_alpha.outputs["Result"], inv_crack.inputs[1])
    met_final = pc.mul_math(nodes, links, met_out, inv_crack.outputs["Value"])
    links.new(met_final, bsdf.inputs["Metallic"])

    # --- 8. Roughness Channel (Matte Basalt ~0.72-0.82 vs Smooth Molten Magma ~0.24 vs Obsidian ~0.34) ---
    mr_rvar = nodes.new("ShaderNodeMapRange"); mr_rvar.clamp = True
    mr_rvar.inputs["From Min"].default_value, mr_rvar.inputs["From Max"].default_value = 0.25, 0.78
    mr_rvar.inputs["To Min"].default_value, mr_rvar.inputs["To Max"].default_value = -0.055, 0.055
    links.new(ns_rock.outputs["Fac"], mr_rvar.inputs["Value"])
    add_r = nodes.new("ShaderNodeMath"); add_r.operation = "ADD"; add_r.use_clamp = True
    links.new(a_base.outputs["Alpha"], add_r.inputs[0])
    links.new(pc.mul_math(nodes, links, mr_rvar.outputs["Result"], s_prop.outputs["Green"], clamp=False), add_r.inputs[1])

    # Lower roughness inside glowing magma cracks (0.24) and lower ankles (0.36)
    mix_r_ank = nodes.new("ShaderNodeMix"); mix_r_ank.data_type = "FLOAT"; mix_r_ank.clamp_factor = True
    links.new(ank_mask, mix_r_ank.inputs["Factor"])
    links.new(add_r.outputs["Value"], mix_r_ank.inputs["A"])
    mix_r_ank.inputs["B"].default_value = 0.34

    mix_r_mag = nodes.new("ShaderNodeMix"); mix_r_mag.data_type = "FLOAT"; mix_r_mag.clamp_factor = True
    links.new(mr_crack_alpha.outputs["Result"], mix_r_mag.inputs["Factor"])
    links.new(mix_r_ank.outputs["Result"], mix_r_mag.inputs["A"])
    mix_r_mag.inputs["B"].default_value = 0.24
    links.new(mix_r_mag.outputs["Result"], bsdf.inputs["Roughness"])

    # --- 9. Multi-Layer Normal Bump (Deep Crisp Recessed Magma Fissures + Volcanic Basalt Stone Grain) ---
    # 9a. Recessed crack bevel height (1.0 on basalt plate -> sharp drop to 0.0 inside magma fissure!)
    crack_depth = nodes.new("ShaderNodeMath"); crack_depth.operation = "SUBTRACT"; crack_depth.use_clamp = True
    crack_depth.inputs[0].default_value = 1.0
    links.new(mr_crack_alpha.outputs["Result"], crack_depth.inputs[1])

    # 9b. Fine porous volcanic rock micro-grain (only on basalt/obsidian surfaces, zero on glossy eyes/molten core)
    rock_grain = pc.mul_math(
        nodes, links,
        pc.mul_math(nodes, links, ns_rock.outputs["Fac"], s_prop.outputs["Green"]),
        inv_crack.outputs["Value"],
    )

    bump_rock = nodes.new("ShaderNodeBump")
    bump_rock.inputs["Strength"].default_value = 0.16
    bump_rock.inputs["Distance"].default_value = 0.0022
    links.new(rock_grain, bump_rock.inputs["Height"])

    bump_crack = nodes.new("ShaderNodeBump")
    bump_crack.inputs["Strength"].default_value = 0.58
    bump_crack.inputs["Distance"].default_value = 0.0065
    links.new(crack_depth.outputs["Value"], bump_crack.inputs["Height"])
    links.new(bump_rock.outputs["Normal"], bump_crack.inputs["Normal"])
    links.new(bump_crack.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.50
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    return mat


# ---------------------------------------------------------------------------
# Animated Pairwise Clearance Checker (Horns/Wings vs Ears/Tail across clips)
# ---------------------------------------------------------------------------
def check_prop_pairwise_clearance(ob, arm, group_polys, pairs=None):
    """Check BVH overlap & minimum clearance between prop/anatomical groups across Idle/Walk/HappyHop."""
    sc, ad = bpy.context.scene, arm.animation_data
    prev_pose, prev_act = arm.data.pose_position, ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    prev_frame = sc.frame_current

    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    if pairs is None:
        pairs = [("horns", "ears"), ("horns", "wings"), ("wings", "ears"), ("wings", "tail")]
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
                            dmin = min(bvhs[b].find_nearest(p)[3] for p in pts_map[a][::max(1, len(pts_map[a]) // 180)])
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

    horn_l_ob = create_dragon_horn_object(col, +1, body_bvh)
    horn_r_ob = create_dragon_horn_object(col, -1, body_bvh)
    wing_l_ob = create_dragon_wing_object(col, +1, ob, body_verts, body_bvh)
    wing_r_ob = create_dragon_wing_object(col, -1, ob, body_verts, body_bvh)
    props = [horn_l_ob, horn_r_ob, wing_l_ob, wing_r_ob]

    # Verify strict |X| <= 0.090 clearance on both dragon horns in REST pose
    max_horn_x = max(abs(v.co.x) for h in (horn_l_ob, horn_r_ob) for v in h.data.vertices)
    if max_horn_x > 0.090:
        raise RuntimeError(f"Dragon horn |X|={max_horn_x:.4f} exceeds 0.090m ear clearance limit!")

    # Record pre-join polygon index ranges for clearance checking
    n_base_polys = len(ob.data.polygons)
    n_horn_polys = len(horn_l_ob.data.polygons) + len(horn_r_ob.data.polygons)
    n_wing_polys = len(wing_l_ob.data.polygons) + len(wing_r_ob.data.polygons)
    ear_verts = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    tail_verts = parts["tail"]["verts"]
    ear_polys = {pl.index for pl in ob.data.polygons if all(v in ear_verts for v in pl.vertices)}
    tail_polys = {pl.index for pl in ob.data.polygons if all(v in tail_verts for v in pl.vertices)}

    uv_boxes = pc.pack_props_uv_atlas(
        ob, props, base_u=(0.01, 0.78), base_v=(0.01, 0.99),
        prop_u=(0.80, 0.99), prop_v=(0.01, 0.99), pad=0.006, normalize_props=True,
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
        "max_horn_abs_x_m": round(max_horn_x, 5),
        "min_z": round(lo.z, 5),
        "dimensions_m": [round(x, 4) for x in (hi - lo)],
        "uv_boxes": uv_boxes,
    }

    if args.check_poke:
        horn_polys = set(range(n_base_polys, n_base_polys + n_horn_polys))
        wing_polys = set(range(n_base_polys + n_horn_polys, n_base_polys + n_horn_polys + n_wing_polys))
        # Also verify upper horn shafts & outer wing bays never clip the main body across all animation clips!
        body_polys = {pl.index for pl in ob.data.polygons if pl.index < n_base_polys and all(v in body_verts for v in pl.vertices)}
        horn_upper_polys = {
            pi for pi in horn_polys
            if min(ob.data.vertices[vi].co.z for vi in ob.data.polygons[pi].vertices) > 0.995
        }
        wing_outer_polys = {
            pi for pi in wing_polys
            if min(abs(ob.data.vertices[vi].co.x) for vi in ob.data.polygons[pi].vertices) > 0.315
        }
        res["pairwise_clearance"] = check_prop_pairwise_clearance(
            ob, arm, {"horns": horn_polys, "wings": wing_polys, "ears": ear_polys, "tail": tail_polys}
        )
        # Check outer wings & upper horns vs main body across all frames of Idle / Walk / HappyHop
        res["body_clip_check"] = check_prop_pairwise_clearance(
            ob, arm,
            {"horns_upper": horn_upper_polys, "wings_outer": wing_outer_polys, "body": body_polys},
            pairs=[("horns_upper", "body"), ("wings_outer", "body")],
        )
        if not res["pairwise_clearance"]["pass"] or not res["body_clip_check"]["pass"]:
            raise RuntimeError(f"Prop clearance failed: {res['pairwise_clearance']} | {res['body_clip_check']}")

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    res["blend"] = OUT_BLEND

    if args.preview_render:
        abs_prev = os.path.abspath(args.preview_render)
        os.makedirs(os.path.dirname(abs_prev), exist_ok=True)
        res["preview_render"] = pc.render_fast_preview(ob, arm, abs_prev, samples=48, tile_res=512)

    print("@@JSON@@" + json.dumps(res))


if __name__ == "__main__":
    main()
