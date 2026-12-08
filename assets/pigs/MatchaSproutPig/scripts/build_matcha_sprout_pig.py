"""Build Matcha Sprout Pig (P011 / หมูมัทฉะใบอ่อน) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 v2 base body proportions, 24-bone armature (`MatchaSproutPig_Armature`),
hoof soles at exact minZ = 0.0000, and 3 looping 30fps actions (`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Adds a sculpted, manifold, closed all-quad 3D Matcha Leaf Sprout on the head crown
(x=0, y=-0.298, embedded ~13.6 mm below z=0.9736), joined cleanly into the single unified
skinned mesh `MatchaSproutPig_Mesh`, rigged 1.0 rigid to bone `Head`, and packed into a
non-overlapping single 2K UV atlas:
  - Existing NormalPig_Mesh UVs mapped affinely into U in [0.01, 0.80], V in [0.01, 0.99]
  - 3D sprout UVs packed cleanly into U in [0.835, 0.985], V in [0.015, 0.985]

Authors the 100% 3D Object-coordinate + Face-Corner Color Attribute lookdev shader
(`M_MatchaSproutPig_Lookdev`) styled to match Quadrant A (`Matcha Sprout`) of
`03_Rare_Pig_Options.png` for seamless 2K Cycles OPTIX baking.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_matcha_sprout_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_matcha_sprout_pig.py -- --preview-render preview.png
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "MatchaSproutPig")
OUT_BLEND = os.path.join(OUT_DIR, "MatchaSproutPig.blend")


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def c(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def classify_base_islands(ob):
    """Classify the 11 connected anatomical islands of the base P001 mesh (before joining sprout)."""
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


# ---------------------------------------------------------------------------
# 3D Sculpted Matcha Leaf Sprout (Stem + Left/Right Asymmetric Plump Leaves)
# ---------------------------------------------------------------------------
def _quad_cap_16(bm, ring_verts, reverse=False):
    """Close an even 16-vertex boundary loop with 7 pure manifold quads (zero tris, zero n-gons)."""
    n = len(ring_verts)
    assert n % 2 == 0 and n >= 8
    half = n // 2
    faces = []
    # First quad: (0, 1, 2, n-1)
    seq = [(0, 1, 2, n - 1)]
    # Middle quads: (k, k+1, n-k, n-k+1) for k = 2 .. half-3
    for k in range(2, half - 1):
        seq.append((k, k + 1, n - k, n - k + 1))
    # Wait: verify last quad!
    # For n=16, half=8:
    #   seq[0] = (0, 1, 2, 15)
    #   k=2: (2, 3, 14, 15)
    #   k=3: (3, 4, 13, 14)
    #   k=4: (4, 5, 12, 13)
    #   k=5: (5, 6, 11, 12)
    #   k=6: (6, 7, 10, 11)
    #   last: (7, 8, 9, 10)
    seq.append((half - 1, half, half + 1, half + 2))
    for a, b, c, d in seq:
        vs = [ring_verts[a], ring_verts[b], ring_verts[c], ring_verts[d]]
        if reverse:
            vs = list(reversed(vs))
        faces.append(bm.faces.new(vs))
    return faces


def _build_stem_mesh(uv_side_box, uv_bot_center, uv_top_center, cap_r=0.007):
    """Build gently curved, tapered, closed all-quad green stem embedded into crown at z=0.960..1.098."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    sdata_layer = bm.loops.layers.float_color.new("SproutData")
    part_layer = bm.faces.layers.int.new("SproutPart")  # 1 = stem, 2 = leaf

    n_seg = 12
    n_rings = 14
    z_root = 0.960   # 13.6 mm below crown z=0.9736
    z_top = 1.078    # sturdy cute stem apex (visible ~0.104 m above crown)
    y_base = -0.298

    def stem_center(t):
        # Cute subtle organic curve
        x = 0.0040 * math.sin(math.pi * t)
        y = y_base + 0.0030 * math.sin(math.pi * t)
        z = z_root + (z_top - z_root) * t
        return Vector((x, y, z))

    def stem_radius(t):
        # Sturdy cute stylized sprout stem: flared collar at crown, plump waist, bud cradle at top
        return (
            0.0148
            + 0.0052 * math.exp(-((t - 0.06) / 0.16) ** 2)
            + 0.0035 * math.exp(-((t - 0.96) / 0.14) ** 2)
        )

    # Rings including small rounded end-cap rings for smooth silhouette
    ts = [0.0] + [i / (n_rings - 1) for i in range(n_rings)] + [1.0]
    radii_scale = [0.55] + [1.0] * n_rings + [0.62]
    z_offsets = [-0.004] + [0.0] * n_rings + [+0.006]

    rings = []
    ring_ts = []
    for t, rsc, dz in zip(ts, radii_scale, z_offsets):
        c = stem_center(t) + Vector((0.0, 0.0, dz))
        # Tangent
        t0 = max(0.0, t - 0.01)
        t1 = min(1.0, t + 0.01)
        tang = (stem_center(t1) - stem_center(t0)).normalized()
        ref = Vector((1.0, 0.0, 0.0))
        binorm = tang.cross(ref).normalized()
        norm = binorm.cross(tang).normalized()

        r = stem_radius(t) * rsc
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            # Put seam at +Y (back of stem, ang=0 -> -X? Let's put ang=0 at +Y so seam is hidden at back)
            # Local frame: norm ≈ +X, binorm ≈ +Y
            offset = (math.sin(ang) * norm + math.cos(ang) * binorm) * r
            v = bm.verts.new(c + offset)
            ring.append(v)
        rings.append(ring)
        ring_ts.append(t)

    u0, u1, v0, v1 = uv_side_box
    # Side quad faces
    for ri in range(len(rings) - 1):
        rA = rings[ri]
        rB = rings[ri + 1]
        tA = ring_ts[ri]
        tB = ring_ts[ri + 1]
        vA = v0 + (v1 - v0) * (ri / (len(rings) - 1))
        vB = v0 + (v1 - v0) * ((ri + 1) / (len(rings) - 1))
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((rA[j], rA[jn], rB[jn], rB[j]))
            f.smooth = True
            f[part_layer] = 1
            ua = u0 + (u1 - u0) * (j / n_seg)
            ub = u0 + (u1 - u0) * ((j + 1) / n_seg)
            uvs = [(ua, vA), (ub, vA), (ub, vB), (ua, vB)]
            ts_corner = [tA, tA, tB, tB]
            for lp, uv_xy, tc in zip(f.loops, uvs, ts_corner):
                lp[uv_layer].uv = uv_xy
                lp[sdata_layer] = (tc, 0.5, 0.5, 1.0)

    # Bottom cap (s=0) & Top cap (s=1) — all-quad caps!
    bot_faces = _quad_cap_16(bm, rings[0], reverse=True)
    for f in bot_faces:
        f.smooth = True
        f[part_layer] = 1
        for lp in f.loops:
            idx = rings[0].index(lp.vert)
            ang = 2.0 * math.pi * idx / n_seg
            lp[uv_layer].uv = (
                uv_bot_center[0] + cap_r * math.cos(ang),
                uv_bot_center[1] + cap_r * math.sin(ang),
            )
            lp[sdata_layer] = (0.0, 0.5, 0.5, 1.0)

    top_faces = _quad_cap_16(bm, rings[-1], reverse=False)
    for f in top_faces:
        f.smooth = True
        f[part_layer] = 1
        for lp in f.loops:
            idx = rings[-1].index(lp.vert)
            ang = 2.0 * math.pi * idx / n_seg
            lp[uv_layer].uv = (
                uv_top_center[0] + cap_r * math.cos(ang),
                uv_top_center[1] + cap_r * math.sin(ang),
            )
            lp[sdata_layer] = (1.0, 0.5, 0.5, 1.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _build_leaf_mesh(
    origin,
    azimuth_rad,
    length,
    half_width,
    half_thick,
    elev_start_deg,
    elev_end_deg,
    roll_deg,
    cup_depth,
    vein_depth,
    uv_top_box,
    uv_bot_box,
    uv_base_cap,
    uv_tip_cap,
    cap_r=0.007,
):
    """Build a single sculpted, plump, closed all-quad leaf with a central vein crease and cupped profile.

    Splits cleanly into non-overlapping Top Shell + Bottom Shell + 2 tiny cap disks in UV space.
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    sdata_layer = bm.loops.layers.float_color.new("SproutData")
    part_layer = bm.faces.layers.int.new("SproutPart")

    n_ring = 16  # 0=right margin, 4=top center midrib, 8=left margin, 12=bottom center keel
    n_len = 18

    # Build spine centerline points by integrating smoothly changing elevation angle
    s_vals = [i / (n_len - 1) for i in range(n_len)]
    # Add two tiny rounded-cap rings at ends (slightly inset in s/scale)
    dir_xy = Vector((math.cos(azimuth_rad), math.sin(azimuth_rad), 0.0)).normalized()
    lat_xy = Vector((-math.sin(azimuth_rad), math.cos(azimuth_rad), 0.0)).normalized()
    up_world = Vector((0.0, 0.0, 1.0))

    spine_pts = [Vector(origin)]
    spine_tangs = []
    e0 = math.radians(elev_start_deg)
    e1 = math.radians(elev_end_deg)
    ds = length / (n_len - 1)
    for i in range(n_len):
        s = s_vals[i]
        # Smooth arch curve: starts steep out of stem, gently flattens/arches near tip
        ease = s ** 0.85
        elev = e0 + (e1 - e0) * ease
        tang = (math.cos(elev) * dir_xy + math.sin(elev) * up_world).normalized()
        spine_tangs.append(tang)
        if i > 0:
            prev_t = spine_tangs[i - 1]
            mid_t = (prev_t + tang).normalized()
            spine_pts.append(spine_pts[-1] + mid_t * ds)

    roll_rad = math.radians(roll_deg)

    def width_env(s):
        # Petiole neck near s=0 (fits inside stem radius ~13mm), plump oval belly around s=0.45..0.52,
        # soft-pointed leaf tip at s=1.0
        pet = 0.13 * ((1.0 - s) ** 5.0)
        blade = math.sin(math.pi * (s ** 0.78)) ** 0.84
        # Keep tiny non-zero floor at tip so no degenerate faces before cap
        return max(0.065, pet + 0.96 * blade)

    def thick_env(s):
        pet = 0.55 * ((1.0 - s) ** 3.0)
        blade = 0.78 * (math.sin(math.pi * (s ** 0.72)) ** 0.70)
        return max(0.16, pet + blade)

    # Prepend rounded base-cap ring and append rounded tip-cap ring
    ring_specs = []
    # Base end ring (pushed 3mm back inside stem)
    ring_specs.append((0.0, spine_pts[0] - spine_tangs[0] * 0.003, spine_tangs[0], 0.55, 0.55))
    for i in range(n_len):
        ring_specs.append((s_vals[i], spine_pts[i], spine_tangs[i], 1.0, 1.0))
    # Tip end ring (pushed 3.5mm past final ring for cute rounded pointed tip)
    ring_specs.append((1.0, spine_pts[-1] + spine_tangs[-1] * 0.0035, spine_tangs[-1], 0.45, 0.52))

    rings = []
    ring_meta = []  # (s, w_norm)
    for s, p_cen, tang, w_sc, h_sc in ring_specs:
        # Local frame with gentle organic bank/roll
        b_vec = lat_xy.copy()
        n_vec = tang.cross(b_vec).normalized()
        # Apply roll around tang
        c_r, s_r = math.cos(roll_rad), math.sin(roll_rad)
        b_rot = b_vec * c_r + n_vec * s_r
        n_rot = -b_vec * s_r + n_vec * c_r

        w_norm = width_env(s) * w_sc
        w_cur = half_width * w_norm
        h_cur = half_thick * thick_env(s) * h_sc

        # Cupping & vein crease active across main blade (s in [0.10, 0.96])
        blade_fac = math.sin(math.pi * max(0.0, min(1.0, (s - 0.06) / 0.94))) ** 0.85

        ring = []
        for j in range(n_ring):
            phi = 2.0 * math.pi * j / n_ring
            q = math.cos(phi)  # +1 right margin, 0 center, -1 left margin
            sp = math.sin(phi)  # +1 top center, -1 bottom center

            # Plump cushion profile
            sign_sp = 1.0 if sp >= 0.0 else -1.0
            thick = h_cur * sign_sp * (abs(sp) ** 0.82)

            # Gentle upward cupping of outer margins
            cup = cup_depth * blade_fac * (q * q)

            # Sculpted central vein crease on top surface (sp > 0) + subtle convex keel underneath (sp < 0)
            vein = 0.0
            if sp > 0.0:
                vein = -vein_depth * blade_fac * (sp ** 1.3) * math.exp(-((q / 0.26) ** 2))
            elif sp < 0.0:
                vein = -0.0022 * blade_fac * (abs(sp) ** 1.3) * math.exp(-((q / 0.30) ** 2))

            pos = p_cen + b_rot * (w_cur * q) + n_rot * (thick + cup + vein)
            ring.append(bm.verts.new(pos))
        rings.append(ring)
        ring_meta.append((s, w_norm))

    def map_shell_uv(box, s_val, w_norm, q_val, is_top):
        u0, u1, v0, v1 = box
        # Map into clean oval leaf silhouette inside UV box with zero overlap
        # Keep slight minimum width (0.12) so base/tip rings still have healthy positive UV area
        w_uv = max(0.14, min(1.0, w_norm))
        u_mid = 0.5 * (u0 + u1)
        u_half = 0.48 * (u1 - u0) * w_uv
        u = u_mid + (u_half * q_val if is_top else -u_half * q_val)
        v = v0 + (v1 - v0) * s_val
        return (u, v)

    # Side quad strips: j=0..7 is Top Shell (sin(phi)>=0), j=8..15 is Bottom Shell (sin(phi)<=0)
    n_strips = len(rings) - 1
    for ri in range(n_strips):
        rA = rings[ri]
        rB = rings[ri + 1]
        sA, wA = ring_meta[ri]
        sB, wB = ring_meta[ri + 1]
        # Monotonic V index along all strips so end-cap bevel strips never overlap main blade strips
        v_fracA = ri / n_strips
        v_fracB = (ri + 1) / n_strips
        for j in range(n_ring):
            jn = (j + 1) % n_ring
            f = bm.faces.new((rA[j], rA[jn], rB[jn], rB[j]))
            f.smooth = True
            f[part_layer] = 2

            is_top = j < (n_ring // 2)
            box = uv_top_box if is_top else uv_bot_box

            phi0 = 2.0 * math.pi * j / n_ring
            phi1 = 2.0 * math.pi * jn / n_ring
            q0, q1 = math.cos(phi0), math.cos(phi1)
            sp0, sp1 = math.sin(phi0), math.sin(phi1)

            corners = [
                (v_fracA, wA, q0, sA, sp0),
                (v_fracA, wA, q1, sA, sp1),
                (v_fracB, wB, q1, sB, sp1),
                (v_fracB, wB, q0, sB, sp0),
            ]
            for lp, (vf, wn, qv, sv, spv) in zip(f.loops, corners):
                lp[uv_layer].uv = map_shell_uv(box, vf, wn, qv, is_top)
                # SproutData: R=s (base->tip), G=|q| (0 at central vein, 1 at rim), B=top_fac (1 top, 0 bot), A=1
                lp[sdata_layer] = (sv, abs(qv), 0.5 + 0.5 * spv, 1.0)

    # All-quad base cap (embedded in stem) & tip cap
    base_faces = _quad_cap_16(bm, rings[0], reverse=True)
    for f in base_faces:
        f.smooth = True
        f[part_layer] = 2
        for lp in f.loops:
            idx = rings[0].index(lp.vert)
            phi = 2.0 * math.pi * idx / n_ring
            lp[uv_layer].uv = (
                uv_base_cap[0] + cap_r * math.cos(phi),
                uv_base_cap[1] + cap_r * math.sin(phi),
            )
            lp[sdata_layer] = (0.0, abs(math.cos(phi)), 0.5 + 0.5 * math.sin(phi), 1.0)

    tip_faces = _quad_cap_16(bm, rings[-1], reverse=False)
    for f in tip_faces:
        f.smooth = True
        f[part_layer] = 2
        for lp in f.loops:
            idx = rings[-1].index(lp.vert)
            phi = 2.0 * math.pi * idx / n_ring
            lp[uv_layer].uv = (
                uv_tip_cap[0] + cap_r * math.cos(phi),
                uv_tip_cap[1] + cap_r * math.sin(phi),
            )
            lp[sdata_layer] = (1.0, abs(math.cos(phi)), 0.5 + 0.5 * math.sin(phi), 1.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def create_sprout_object(collection):
    """Create the combined 3D Matcha Sprout mesh object (Stem + Leaf_L + Leaf_R) with non-overlapping UVs
    packed cleanly in U in [0.835, 0.985], V in [0.015, 0.985]."""
    # UV Layout inside U in [0.835, 0.985], V in [0.015, 0.985] (all gaps >= 0.020 = ~41 px at 2K!)
    uv_leaf_l_top = (0.842, 0.978, 0.015, 0.175)
    uv_leaf_l_bot = (0.842, 0.978, 0.195, 0.355)
    uv_leaf_r_top = (0.842, 0.978, 0.375, 0.545)
    uv_leaf_r_bot = (0.842, 0.978, 0.565, 0.735)
    uv_stem_side  = (0.855, 0.965, 0.755, 0.905)

    # 6 tiny cap disks in two rows at top (V=0.935 and V=0.972, radius=0.0065 -> >35px gaps!)
    cap_stem_bot = (0.855, 0.935)
    cap_stem_top = (0.910, 0.935)
    cap_ll_base  = (0.965, 0.935)
    cap_ll_tip   = (0.855, 0.972)
    cap_lr_base  = (0.910, 0.972)
    cap_lr_tip   = (0.965, 0.972)

    bm_stem = _build_stem_mesh(uv_stem_side, cap_stem_bot, cap_stem_top, cap_r=0.0065)

    # Leaf attachment point embedded cleanly ~8mm into the top of the stem (z=1.078)
    # Leaf R (viewer's left in Hero 3/4, pig's right -X side, slightly forward -Y):
    # Plump, rounded cute teardrop-oval leaf matching Quadrant A's left leaf!
    bm_leaf_r = _build_leaf_mesh(
        origin=Vector((-0.002, -0.298, 1.072)),
        azimuth_rad=math.radians(196.0),   # -X slightly forward (-Y)
        length=0.172,
        half_width=0.062,
        half_thick=0.0155,
        elev_start_deg=50.0,
        elev_end_deg=20.0,
        roll_deg=-26.0,                    # open cupped top face toward front-top camera
        cup_depth=0.016,
        vein_depth=0.0070,
        uv_top_box=uv_leaf_l_top,
        uv_bot_box=uv_leaf_l_bot,
        uv_base_cap=cap_ll_base,
        uv_tip_cap=cap_ll_tip,
        cap_r=0.0065,
    )

    # Leaf L (viewer's right in Hero 3/4, pig's left +X side, slightly back +Y):
    # Slightly longer, gracefully arched oval-pointed leaf matching Quadrant A's right leaf!
    bm_leaf_l = _build_leaf_mesh(
        origin=Vector((+0.002, -0.298, 1.072)),
        azimuth_rad=math.radians(28.0),    # +X slightly back (+Y), opens cleanly in 3/4 Hero view
        length=0.198,
        half_width=0.060,
        half_thick=0.0150,
        elev_start_deg=48.0,
        elev_end_deg=18.0,
        roll_deg=+32.0,                    # open cupped top face toward front-top camera
        cup_depth=0.016,
        vein_depth=0.0074,
        uv_top_box=uv_leaf_r_top,
        uv_bot_box=uv_leaf_r_bot,
        uv_base_cap=cap_lr_base,
        uv_tip_cap=cap_lr_tip,
        cap_r=0.0065,
    )

    # Merge the 3 closed manifold bmeshes into one temporary sprout object
    me = bpy.data.meshes.new("_SproutTemp")
    bm_all = bmesh.new()
    for src in (bm_stem, bm_leaf_r, bm_leaf_l):
        tmp_me = bpy.data.meshes.new("_TmpPiece")
        src.to_mesh(tmp_me)
        src.free()
        bm_all.from_mesh(tmp_me)
        bpy.data.meshes.remove(tmp_me)

    bm_all.to_mesh(me)
    bm_all.free()
    me.update()

    ob = bpy.data.objects.new("_SproutTemp", me)
    collection.objects.link(ob)

    # Rig 1.0 rigid to Head bone
    vg = ob.vertex_groups.new(name="Head")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")

    return ob


def remap_base_uvs_to_atlas(ob, u_range=(0.01, 0.80), v_range=(0.01, 0.99)):
    """Affinely remap existing NormalPig_Mesh UVs into U in [0.01, 0.80], V in [0.01, 0.99],
    preserving all seams and relative island geometry."""
    me = ob.data
    uv_layer = me.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("Base mesh missing active UV map")
    n = len(uv_layer.data)
    uvs = np.empty(n * 2, dtype=np.float32)
    uv_layer.data.foreach_get("uv", uvs)
    uvs = uvs.reshape(-1, 2)

    u_min, u_max = float(uvs[:, 0].min()), float(uvs[:, 0].max())
    v_min, v_max = float(uvs[:, 1].min()), float(uvs[:, 1].max())
    u_span = max(u_max - u_min, 1e-6)
    v_span = max(v_max - v_min, 1e-6)

    uvs[:, 0] = u_range[0] + ((uvs[:, 0] - u_min) / u_span) * (u_range[1] - u_range[0])
    uvs[:, 1] = v_range[0] + ((uvs[:, 1] - v_min) / v_span) * (v_range[1] - v_range[0])
    uv_layer.data.foreach_set("uv", uvs.ravel())
    me.update()


def paint_color_attributes_and_join(pig_ob, sprout_ob):
    """Paint Face-Corner Color Attributes on base pig + sprout, then cleanly join sprout into pig_ob."""
    base_me = pig_ob.data
    parts = classify_base_islands(pig_ob)

    snout_v = parts["snout"]["verts"]
    ear_l_v = parts["ear_l"]["verts"]
    ear_r_v = parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]

    old_mask_attr = base_me.color_attributes.get("PartMask")
    if old_mask_attr is None:
        raise RuntimeError("Source P001 mesh missing PartMask color attribute")
    orig_mask_data = [tuple(old_mask_attr.data[i].color) for i in range(len(old_mask_attr.data))]

    # Remove old EyeMask / attributes cleanly on base mesh
    for a in list(base_me.color_attributes):
        base_me.color_attributes.remove(a)

    def make_attrs(me):
        a_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
        a_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
        a_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
        a_spr = me.color_attributes.get("SproutData")
        if a_spr is None:
            a_spr = me.color_attributes.new(name="SproutData", type="FLOAT_COLOR", domain="CORNER")
        return a_base, a_mask, a_isl, a_spr

    attr_base, attr_mask, attr_isl, attr_spr = make_attrs(base_me)

    # Quadrant A: Matcha Sprout Palette (linear RGB, A = base roughness)
    col_coat = srgb_to_linear("#A7C687")[:3]        # Warm ceremonial pastel matcha-green base coat
    col_ear_outer = srgb_to_linear("#93B572")[:3]   # Slightly richer matcha outer ears
    col_snout = srgb_to_linear("#98B974")[:3]       # Soft matcha-green snout (pops gently from cheeks)
    col_nostril = srgb_to_linear("#516E39")[:3]     # Deeper sage-green recessed nostrils
    col_eye = srgb_to_linear("#1A100D")[:3]         # Glossy dark button eyes
    col_hoof = srgb_to_linear("#9A6035")[:3]        # Warm caramel-brown hooves

    for poly in base_me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.06)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.30)
            mask = (0.0, 0.0, 0.0, 1.0)  # A = hoof
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.30)
                mask = (0.0, 1.0, 0.0, 0.0)  # G = snout outer
            else:
                base = (*col_nostril, 0.54)
                mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v or v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_ear_outer, 0.54 if is_inner else 0.50)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)  # B = inner ear
            isl = (0.0, 0.0, 0.0, 1.0)  # A = ears/tail
        elif v0 in tail_v:
            base = (*col_ear_outer, 0.50)
            mask = (1.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 1.0)
        else:
            base = (*col_coat, 0.50)
            mask = (1.0, 0.0, 0.0, 0.0)  # R = coat
            isl = (1.0, 0.0, 0.0, 0.0)   # R = body island

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            attr_spr.data[li].color = (0.0, 0.0, 0.0, 0.0)

    base_me.update()

    # Now paint attributes on sprout_ob
    sp_me = sprout_ob.data
    part_attr = sp_me.attributes.get("SproutPart")
    s_base, s_mask, s_isl, _ = make_attrs(sp_me)

    col_stem = srgb_to_linear("#569130")[:3]
    col_leaf = srgb_to_linear("#73B340")[:3]

    for pi, poly in enumerate(sp_me.polygons):
        is_stem = (part_attr.data[pi].value == 1) if part_attr else False
        if is_stem:
            base = (*col_stem, 0.44)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 1.0, 0.0, 0.0)  # G = stem
        else:
            base = (*col_leaf, 0.36)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 1.0, 0.0)  # B = leaves
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            s_base.data[li].color = base
            s_mask.data[li].color = mask
            s_isl.data[li].color = isl

    # Remove temporary SproutPart face int attribute before join
    if part_attr is not None:
        sp_me.attributes.remove(part_attr)
    sp_me.update()

    # Ensure both meshes share the exact same UV layer name
    base_uv_name = base_me.uv_layers.active.name
    sp_me.uv_layers.active.name = base_uv_name

    # Join sprout_ob into pig_ob
    with bpy.context.temp_override(
        active_object=pig_ob,
        object=pig_ob,
        selected_objects=[pig_ob, sprout_ob],
        selected_editable_objects=[pig_ob, sprout_ob],
    ):
        res = bpy.ops.object.join()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Failed to join sprout into pig mesh: {res}")

    pig_ob.data.update()


# ---------------------------------------------------------------------------
# Shader Helpers & Lookdev Material (`M_MatchaSproutPig_Lookdev`)
# ---------------------------------------------------------------------------
def _math(nodes, links, op, a, b=None, clamp=True, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = a
    else:
        links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = b
        else:
            links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _map_range(nodes, links, val_sock, fmin, fmax, tmin, tmax, smooth=True, loc=(0, 0)):
    mr = nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
    mr.clamp = True
    mr.inputs["From Min"].default_value = fmin
    mr.inputs["From Max"].default_value = fmax
    mr.inputs["To Min"].default_value = tmin
    mr.inputs["To Max"].default_value = tmax
    mr.location = loc
    links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix_rgba(nodes, links, fac_sock, col_a_sock, col_b_linear, loc=(0, 0)):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.clamp_factor = True
    if isinstance(col_b_linear, tuple):
        m.inputs["B"].default_value = col_b_linear
    else:
        links.new(col_b_linear, m.inputs["B"])
    m.location = loc
    links.new(fac_sock, m.inputs["Factor"])
    links.new(col_a_sock, m.inputs["A"])
    return m.outputs["Result"]


def _add_ellipsoid_mask(nodes, links, pos_socket, center, radii, edge_in=0.20, edge_out=1.00, strength=1.0, loc=(0, 0)):
    x0, y0 = loc
    sub = nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = center
    sub.location = (x0, y0)
    links.new(pos_socket, sub.inputs[0])

    mul = nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = (1.0 / radii[0], 1.0 / radii[1], 1.0 / radii[2])
    mul.location = (x0 + 180, y0)
    links.new(sub.outputs["Vector"], mul.inputs[0])

    length = nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    length.location = (x0 + 360, y0)
    links.new(mul.outputs["Vector"], length.inputs[0])

    return _map_range(nodes, links, length.outputs["Value"], edge_in, edge_out, strength, 0.0, True, (x0 + 540, y0))


def build_matcha_sprout_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for Quadrant A: Matcha Sprout."""
    mat = bpy.data.materials.new(name="M_MatchaSproutPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (2600, 100)
    out.location = (2950, 100)

    # --- Inputs ---
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1600, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1350, 720)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1350, 460)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1120, 460)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1350, 180)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1120, 180)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    attr_spr = nodes.new("ShaderNodeAttribute")
    attr_spr.attribute_name = "SproutData"
    attr_spr.location = (-1350, -100)
    sep_spr = nodes.new("ShaderNodeSeparateColor")
    sep_spr.location = (-1120, -100)
    links.new(attr_spr.outputs["Color"], sep_spr.inputs["Color"])

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1350, -380)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = _math(nodes, links, "ABSOLUTE", sep_xyz.outputs["X"], clamp=False, loc=(-1120, -320))
    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-900, -340)
    links.new(abs_x, comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    # =========================================================================
    # 1. SOFT MATCHA COAT MICRO-VARIATION & TOP-TO-MID RICHNESS
    # =========================================================================
    coat_noise = nodes.new("ShaderNodeTexNoise")
    coat_noise.inputs["Scale"].default_value = 7.5
    coat_noise.inputs["Detail"].default_value = 3.0
    coat_noise.location = (-860, 820)
    links.new(tex_coord.outputs["Object"], coat_noise.inputs["Vector"])

    coat_var = _map_range(nodes, links, coat_noise.outputs["Fac"], 0.25, 0.75, 0.0, 0.12, True, (-640, 820))
    coat_var_fac = _math(nodes, links, "MULTIPLY", coat_var, sep_mask.outputs["Red"], loc=(-420, 820))
    col_cur = _mix_rgba(nodes, links, coat_var_fac, attr_base.outputs["Color"], srgb_to_linear("#B7D19A"), (-180, 720))

    # Gentle richer matcha-green zenith shading along crown, upper back & ears (#93B672)
    top_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.58, 0.96, 0.0, 0.48, True, (-640, 620))
    top_fac = _math(nodes, links, "MULTIPLY", top_z, sep_mask.outputs["Red"], loc=(-420, 620))
    col_cur = _mix_rgba(nodes, links, top_fac, col_cur, srgb_to_linear("#94B773"), (60, 680))

    # =========================================================================
    # 2. MATCHA-LATTE OMBRE: CREAMY-WHITE BELLY, LOWER CHEST & UPPER-MID LEGS
    # =========================================================================
    # Keep round cheeks & chin pastel matcha green (y < -0.18), smoothly sweep warm creamy-white
    # across lower chest, belly, lower flanks & upper-mid legs (#F0EEE0).
    t_front = _map_range(nodes, links, sep_xyz.outputs["Y"], -0.34, -0.04, 0.0, 1.0, True, (-640, -560))
    t_rear = _map_range(nodes, links, sep_xyz.outputs["Y"], +0.47, +0.20, 0.0, 1.0, True, (-640, -760))

    # Slight arch up along mid-belly sides while draping lush matcha-green gracefully over hips/rump
    rear_mod = _math(nodes, links, "MULTIPLY", t_rear, 0.28, clamp=False, loc=(-420, -760))
    rear_mod = _math(nodes, links, "ADD", rear_mod, 0.72, clamp=False, loc=(-240, -760))
    arch = _math(nodes, links, "MULTIPLY", t_front, rear_mod, clamp=False, loc=(-60, -640))
    arch_h = _math(nodes, links, "MULTIPLY", arch, 0.145, clamp=False, loc=(120, -640))
    z_split = _math(nodes, links, "ADD", arch_h, 0.315, clamp=False, loc=(300, -640))

    # dz = Z - z_split; wide velvety ~22cm ombre transition matching Quadrant A's airbrushed matcha latte!
    dz = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Z"], z_split, clamp=False, loc=(480, -640))
    cream_grad = _map_range(nodes, links, dz, +0.125, -0.095, 0.0, 1.0, True, (680, -640))
    cream_fac = _math(nodes, links, "MULTIPLY", cream_grad, sep_isl.outputs["Red"], loc=(880, -640))
    col_cur = _mix_rgba(nodes, links, cream_fac, col_cur, srgb_to_linear("#EFECE0"), (320, 620))

    # =========================================================================
    # 3. GENTLE PALE-MATCHA ANKLE TINT RIGHT ABOVE CARAMEL HOOVES
    # =========================================================================
    # Legs Z = 0.088 .. 0.31; ankles fade smoothly back to soft pale-matcha green (#ADC98E)
    ankle_grad = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.225, 0.095, 0.0, 0.90, True, (680, -860))
    ankle_fac = _math(nodes, links, "MULTIPLY", ankle_grad, sep_isl.outputs["Red"], loc=(880, -860))
    col_cur = _mix_rgba(nodes, links, ankle_fac, col_cur, srgb_to_linear("#ADC98E"), (580, 560))

    # =========================================================================
    # 4. SOFT ROSY-PEACH CHEEK BLUSH (SYMMETRIC ON BOTH CHEEKS)
    # =========================================================================
    blush_raw = _add_ellipsoid_mask(
        nodes, links, comb_sym.outputs["Vector"],
        center=(0.208, -0.435, 0.556),
        radii=(0.076, 0.080, 0.054),
        edge_in=0.10, edge_out=1.00, strength=0.48,
        loc=(-420, -1060),
    )
    blush_fac = _math(nodes, links, "MULTIPLY", blush_raw, sep_isl.outputs["Red"], loc=(340, -1060))
    col_cur = _mix_rgba(nodes, links, blush_fac, col_cur, srgb_to_linear("#F2887A"), (840, 500))

    # =========================================================================
    # 5. INNER EAR HOLLOW (SUBTLE DARKER MATCHA #729651 -> #56793B)
    # =========================================================================
    sub_ear = nodes.new("ShaderNodeVectorMath")
    sub_ear.operation = "SUBTRACT"
    sub_ear.inputs[1].default_value = (0.235, -0.280, 0.875)
    sub_ear.location = (-420, -1280)
    links.new(comb_sym.outputs["Vector"], sub_ear.inputs[0])

    len_ear = nodes.new("ShaderNodeVectorMath")
    len_ear.operation = "LENGTH"
    len_ear.location = (-220, -1280)
    links.new(sub_ear.outputs["Vector"], len_ear.inputs[0])

    ear_in_grad = _map_range(nodes, links, len_ear.outputs["Value"], 0.02, 0.17, 0.94, 0.48, True, (-20, -1280))
    ear_in_fac = _math(nodes, links, "MULTIPLY", ear_in_grad, sep_mask.outputs["Blue"], loc=(200, -1280))
    col_cur = _mix_rgba(nodes, links, ear_in_fac, col_cur, srgb_to_linear("#6F944F"), (1080, 440))

    # Slightly deeper inner ear core
    ear_core = _map_range(nodes, links, len_ear.outputs["Value"], 0.01, 0.09, 0.62, 0.0, True, (-20, -1480))
    ear_core_fac = _math(nodes, links, "MULTIPLY", ear_core, sep_mask.outputs["Blue"], loc=(200, -1480))
    col_cur = _mix_rgba(nodes, links, ear_core_fac, col_cur, srgb_to_linear("#547639"), (1280, 400))

    # =========================================================================
    # 6. SNOUT RIM DEPTH, HOOF CARAMEL GRADIENT & SUBTLE SMILE CREASE
    # =========================================================================
    snout_y = _map_range(nodes, links, sep_xyz.outputs["Y"], -0.602, -0.535, 0.0, 0.40, True, (440, -1280))
    snout_rim_fac = _math(nodes, links, "MULTIPLY", snout_y, sep_mask.outputs["Green"], loc=(680, -1280))
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#88AE64"), (1480, 360))

    # Caramel hoof warm depth gradient (#9A6035 upper -> #8A522B lower sole)
    hoof_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.082, 0.012, 0.0, 0.85, True, (440, -1480))
    hoof_fac = _math(nodes, links, "MULTIPLY", hoof_z, attr_mask.outputs["Alpha"], loc=(680, -1480))
    col_cur = _mix_rgba(nodes, links, hoof_fac, col_cur, srgb_to_linear("#844D27"), (1680, 320))

    # Subtle sage-matcha smile crease inside carved smile groove
    mul_x2 = _math(nodes, links, "MULTIPLY", abs_x, abs_x, clamp=False, loc=(440, -1720))
    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (620, -1720)
    links.new(mul_x2, ma_curve.inputs[0])

    sub_dz = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Z"], ma_curve.outputs["Value"], clamp=False, loc=(800, -1720))
    sub_dy = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Y"], -0.508, clamp=False, loc=(800, -1880))

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (980, -1780)
    links.new(abs_x, comb_sm.inputs["X"])
    links.new(sub_dy, comb_sm.inputs["Y"])
    links.new(sub_dz, comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.056, 1.0 / 0.050, 1.0 / 0.011)
    scale_sm.location = (1160, -1780)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (1340, -1780)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = _map_range(nodes, links, len_sm.outputs["Value"], 0.0, 1.0, 0.58, 0.0, True, (1520, -1780))
    mul_sm = _math(nodes, links, "MULTIPLY", map_sm, sep_isl.outputs["Red"], loc=(1720, -1780))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#6E8F52"), (1880, 280))

    # =========================================================================
    # 7. 3D LEAF SPROUT SHADING (STEM GRADIENT + LUSH LEAF VEIN/TIP GRADIENT)
    # =========================================================================
    # Stem (IslandMask.Green): rich lush sprout green at root (#477F25) -> fresh stem green (#63A138) at fork
    stem_grad = _map_range(nodes, links, sep_spr.outputs["Red"], 0.05, 0.92, 0.0, 1.0, True, (900, -100))
    stem_root_fac = _math(nodes, links, "SUBTRACT", 1.0, stem_grad, loc=(1100, -100))
    stem_root_fac = _math(nodes, links, "MULTIPLY", stem_root_fac, sep_isl.outputs["Green"], loc=(1280, -100))
    col_cur = _mix_rgba(nodes, links, stem_root_fac, col_cur, srgb_to_linear("#467F24"), (2040, 240))

    stem_top_fac = _math(nodes, links, "MULTIPLY", stem_grad, sep_isl.outputs["Green"], loc=(1280, -240))
    col_cur = _mix_rgba(nodes, links, stem_top_fac, col_cur, srgb_to_linear("#65A33A"), (2180, 200))

    # Leaves (IslandMask.Blue):
    # - Sunlit brighter fresh-leaf green (#85C34C) toward outer lobes & tips
    leaf_tip = _map_range(nodes, links, sep_spr.outputs["Red"], 0.16, 0.90, 0.0, 0.78, True, (900, -400))
    leaf_lobe = _map_range(nodes, links, sep_spr.outputs["Green"], 0.22, 0.85, 0.15, 0.85, True, (900, -560))
    leaf_bright = _math(nodes, links, "MULTIPLY", leaf_tip, leaf_lobe, loc=(1100, -460))
    leaf_bright = _math(nodes, links, "MULTIPLY", leaf_bright, sep_isl.outputs["Blue"], loc=(1280, -460))
    col_cur = _mix_rgba(nodes, links, leaf_bright, col_cur, srgb_to_linear("#89C64F"), (2300, 160))

    # - Darker leafy vein crease & petiole base (#457D24) right along central groove (|q| near 0)
    vein_center = _map_range(nodes, links, sep_spr.outputs["Green"], 0.28, 0.0, 0.0, 0.92, True, (900, -760))
    vein_len = _map_range(nodes, links, sep_spr.outputs["Red"], 0.94, 0.05, 0.22, 1.0, True, (900, -920))
    vein_top = _map_range(nodes, links, sep_spr.outputs["Blue"], 0.35, 0.85, 0.25, 1.0, True, (900, -1080))
    vein_f = _math(nodes, links, "MULTIPLY", vein_center, vein_len, loc=(1100, -820))
    vein_f = _math(nodes, links, "MULTIPLY", vein_f, vein_top, loc=(1260, -820))
    # Also darken petiole base (s < 0.20)
    pet_base = _map_range(nodes, links, sep_spr.outputs["Red"], 0.22, 0.02, 0.0, 0.88, True, (1100, -1020))
    vein_or_base = _math(nodes, links, "MAXIMUM", vein_f, pet_base, loc=(1440, -880))
    vein_fac = _math(nodes, links, "MULTIPLY", vein_or_base, sep_isl.outputs["Blue"], loc=(1620, -880))
    col_cur = _mix_rgba(nodes, links, vein_fac, col_cur, srgb_to_linear("#457D24"), (2420, 120))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # =========================================================================
    # 8. ROUGHNESS & SUBTLE PLUSH SUBSURFACE
    # =========================================================================
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 28.0
    noise_r.inputs["Detail"].default_value = 4.0
    noise_r.location = (1500, -560)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    map_nr = _map_range(nodes, links, noise_r.outputs["Fac"], 0.25, 0.75, -0.028, +0.028, False, (1720, -560))
    mul_nr = _math(nodes, links, "MULTIPLY", map_nr, sep_mask.outputs["Red"], clamp=False, loc=(1920, -560))

    # Slightly higher matte roughness inside leaf central vein crease (+0.10)
    vein_r = _math(nodes, links, "MULTIPLY", vein_fac, 0.10, clamp=False, loc=(1920, -720))
    r_delta = _math(nodes, links, "ADD", mul_nr, vein_r, clamp=False, loc=(2120, -620))
    add_rough = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], r_delta, clamp=True, loc=(2320, -560))
    links.new(add_rough, bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5

    # Soft plush SSS on body coat + gentle organic SSS on sprout leaves
    sss_mask = _math(nodes, links, "MAXIMUM", sep_mask.outputs["Red"], sep_isl.outputs["Blue"], loc=(2120, -840))
    mul_sss = _math(nodes, links, "MULTIPLY", sss_mask, 0.08, loc=(2320, -840))
    if "Subsurface Weight" in bsdf.inputs:
        links.new(mul_sss, bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    return mat


def build_matcha_sprout_pig():
    if not os.path.exists(SRC_BLEND):
        raise FileNotFoundError(f"Read-only P001 base blend not found: {SRC_BLEND}")

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

    # Remove reference collections if present
    for col in list(bpy.data.collections):
        if "ref" in col.name.lower():
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)

    pig_col = bpy.data.collections.get("NormalPig")
    if pig_col:
        pig_col.name = "MatchaSproutPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "MatchaSproutPig_Mesh"
    ob.data.name = "MatchaSproutPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "MatchaSproutPig_Armature"
    arm.data.name = "MatchaSproutPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "MatchaSproutPig")

    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    for m in ob.modifiers:
        if m.type == "ARMATURE":
            m.object = arm

    # Clear source materials & images
    ob.data.materials.clear()
    for m in list(bpy.data.materials):
        m.use_fake_user = False
        bpy.data.materials.remove(m, do_unlink=True)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im, do_unlink=True)

    # 1. Affinely remap NormalPig_Mesh UVs into U in [0.01, 0.80], V in [0.01, 0.99]
    remap_base_uvs_to_atlas(ob, u_range=(0.01, 0.80), v_range=(0.01, 0.99))

    # 2. Build 3D Leaf Sprout with UVs packed in U in [0.835, 0.985], V in [0.015, 0.985]
    sprout_ob = create_sprout_object(pig_col)

    # 3. Paint color attributes on base pig & sprout, then cleanly join into single unified mesh
    paint_color_attributes_and_join(ob, sprout_ob)

    # 4. Build and assign lookdev material
    mat = build_matcha_sprout_lookdev_material()
    ob.data.materials.append(mat)
    if ob.data.polygons:
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # Measure rest-pose stats
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    pts = [v.co for v in ob.data.vertices]
    dims = [round(max(p[k] for p in pts) - min(p[k] for p in pts), 4) for k in range(3)]
    min_z = round(min(p.z for p in pts), 4)
    max_z = round(max(p.z for p in pts), 4)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    ngons = sum(1 for p in ob.data.polygons if len(p.vertices) > 4)

    uv_data = ob.data.uv_layers.active.data
    us = [u.uv.x for u in uv_data]
    vs = [u.uv.y for u in uv_data]

    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    info = {
        "ok": True,
        "saved": OUT_BLEND,
        "mesh": ob.name,
        "armature": arm.name,
        "verts": len(ob.data.vertices),
        "polys": len(ob.data.polygons),
        "tris": tris,
        "ngons": ngons,
        "dims_rest_m": dims,
        "min_z_rest": min_z,
        "max_z_rest": max_z,
        "uv_u_range": [round(min(us), 4), round(max(us), 4)],
        "uv_v_range": [round(min(vs), 4), round(max(vs), 4)],
        "uv_maps": [u.name for u in ob.data.uv_layers],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "materials": [m.name for m in ob.data.materials],
        "bones": len(arm.data.bones),
        "actions": sorted(a.name for a in bpy.data.actions),
        "nla_tracks": [t.name for t in arm.animation_data.nla_tracks] if arm.animation_data else [],
    }
    print("@@BUILD@@" + json.dumps(info))
    return ob, arm


def render_preview_sheet(ob, arm, out_path):
    """Render a fast 6-view Cycles GPU lookdev preview (Hero 3/4, Front, Left, Right, Top, Back)."""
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
    sc.view_settings.exposure = 0.16

    world = bpy.data.worlds.new("_PreviewWorld")
    sc.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = srgb_to_linear("#E6EAEF")
    bg.inputs["Strength"].default_value = 0.60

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

    add_area("Key", (+1.9, -2.3, 2.5), (0, 0, 0.56), 220, 2.0, (1.0, 0.985, 0.97))
    add_area("Fill", (-2.4, -1.7, 1.5), (0, 0, 0.54), 115, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.5, +2.3, 2.4), (0, 0, 0.56), 140, 2.0, (1.0, 0.98, 0.96))

    cd = bpy.data.cameras.new("_PreviewCam")
    cd.lens = 58.0
    cam = bpy.data.objects.new("_PreviewCam", cd)
    lcol.objects.link(cam)
    sc.camera = cam

    aim = Vector((0.0, -0.02, 0.58))
    views = [
        ("hero34", Vector((+0.80, -0.78, 0.18)).normalized() * 2.55),
        ("front", Vector((0.0, -1.0, 0.08)).normalized() * 2.55),
        ("left", Vector((+1.0, 0.0, 0.10)).normalized() * 2.55),
        ("right", Vector((-1.0, 0.0, 0.10)).normalized() * 2.55),
        ("top", Vector((0.0, -0.15, 1.0)).normalized() * 2.60),
        ("back", Vector((-0.65, +0.85, 0.25)).normalized() * 2.55),
    ]

    tiles = []
    tmp_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(tmp_dir, exist_ok=True)
    for name, offset in views:
        cam.location = aim + offset
        cam.rotation_euler = (aim - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
        tp = os.path.join(tmp_dir, f"_tmp_{name}.png")
        sc.render.filepath = tp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tp, check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        buf = np.empty(512 * 512 * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(512, 512, 4))
        bpy.data.images.remove(im)
        os.remove(tp)

    # Assemble 3x2 sheet (1536 x 1024)
    grid = np.zeros((1024, 1536, 4), dtype=np.float32)
    grid[512:1024, 0:512] = tiles[0]
    grid[512:1024, 512:1024] = tiles[1]
    grid[512:1024, 1024:1536] = tiles[2]
    grid[0:512, 0:512] = tiles[3]
    grid[0:512, 512:1024] = tiles[4]
    grid[0:512, 1024:1536] = tiles[5]

    out_im = bpy.data.images.new("_PreviewSheet", 1536, 1024, alpha=True, is_data=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(grid.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print("@@PREVIEW@@" + out_path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Build Matcha Sprout Pig (P011)")
    p.add_argument("--preview-render", default="", help="Optional 6-view preview sheet PNG path")
    args = p.parse_args(argv)

    ob, arm = build_matcha_sprout_pig()
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
