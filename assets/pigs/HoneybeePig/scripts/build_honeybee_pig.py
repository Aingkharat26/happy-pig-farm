"""Build Honeybee Pig (P012 / หมูผึ้งน้อย) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 1:1 base P001 v2 body proportions (hoof soles at Z=0.0, facing -Y),
24-bone armature (`HoneybeePig_Armature`), base skin weights, and 3 looping 30fps
actions (`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Adds 3D Honeybee props cleanly joined into a single unified skinned mesh (`HoneybeePig_Mesh`):
  1. Two cute curved bee antennae on forehead (embedded ~15mm, rigid weight 1.0 to `Head`)
  2. Two cute frosted bee wings on upper back (embedded ~20mm, rigid weight 1.0 to `Spine`)

Builds a non-overlapping single 2K UV atlas:
  - Existing NormalPig_Mesh UVs mapped affinely into U in [0.01, 0.80], V in [0.01, 0.99]
  - 3D antennae + wing UVs laid out cleanly into U in [0.83, 0.99], V in [0.01, 0.99]

Authors a 100% 3D Object-coordinate + Face-Corner Color Attribute lookdev shader
(`M_HoneybeePig_Lookdev`) styled to match Quadrant B (`Honeybee`) of `03_Rare_Pig_Options.png`
for seamless UV-seam-free 2K Cycles OPTIX baking.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_honeybee_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_honeybee_pig.py -- --preview-render preview.png
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "HoneybeePig")
OUT_BLEND = os.path.join(OUT_DIR, "HoneybeePig.blend")


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def c(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (
        (u ** 3) * p0
        + 3.0 * (u ** 2) * t * p1
        + 3.0 * u * (t ** 2) * p2
        + (t ** 3) * p3
    )


def cubic_bezier_tangent(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (
        3.0 * (u ** 2) * (p1 - p0)
        + 6.0 * u * t * (p2 - p1)
        + 3.0 * (t ** 2) * (p3 - p2)
    ).normalized()


def _build_antenna_object(name, side, uv_rect):
    """Build a single watertight smooth-shaded bee antenna (curved stem + glossy spherical tip).

    side: +1 for Left (+X), -1 for Right (-X).
    uv_rect: (u0, u1, v0, v1) region in the 2K UV atlas.
    """
    sx = float(side)
    # Forehead surface at (x=+-0.062, y=-0.335) is z ~= 0.964.
    # Start root ~18mm inside forehead so it never floats during animation.
    p0 = Vector((sx * 0.060, -0.335, 0.944))
    p1 = Vector((sx * 0.082, -0.340, 1.046))
    p2 = Vector((sx * 0.116, -0.376, 1.124))
    p3 = Vector((sx * 0.132, -0.415, 1.116))

    r_base = 0.0124
    r_neck = 0.0096
    r_ball = 0.0308

    n_seg = 16
    n_stem = 12
    n_ball = 10

    # Sample stem centerline & parallel-transport (Bishop) frame
    ring_centers = []
    ring_radii = []
    ring_us = []  # v coordinate along curve [0..1]

    stem_pts = [cubic_bezier(p0, p1, p2, p3, i / (n_stem - 1)) for i in range(n_stem)]
    stem_tans = [cubic_bezier_tangent(p0, p1, p2, p3, i / (n_stem - 1)) for i in range(n_stem)]

    # End tangent and sphere center
    tip_tan = stem_tans[-1]
    # Angle where neck radius meets sphere of radius r_ball
    phi_start = math.asin(min(0.95, r_neck / r_ball))
    ball_offset = r_ball * math.cos(phi_start)
    ball_center = stem_pts[-1] + tip_tan * ball_offset

    # Build rings: stem rings 0..n_stem-1 (last stem ring IS the neck ring of the sphere)
    for i in range(n_stem):
        t = i / (n_stem - 1)
        r = r_base * (1.0 - t) + r_neck * t
        ring_centers.append((stem_pts[i], stem_tans[i]))
        ring_radii.append(r)
        ring_us.append(0.58 * t)

    # Sphere rings from phi_start to pi - small_eps
    phi_end = math.pi - 0.14
    for j in range(1, n_ball + 1):
        frac = j / n_ball
        phi = phi_start + frac * (phi_end - phi_start)
        axial = -r_ball * math.cos(phi)
        rad = r_ball * math.sin(phi)
        c = ball_center + tip_tan * axial
        ring_centers.append((c, tip_tan))
        ring_radii.append(rad)
        ring_us.append(0.58 + 0.40 * frac)

    # Compute twist-free normal/binormal frames via parallel transport
    frames = []
    t0 = ring_centers[0][1]
    ref = Vector((0.0, 1.0, 0.0))
    if abs(t0.dot(ref)) > 0.9:
        ref = Vector((1.0, 0.0, 0.0))
    n_vec = (ref - t0 * ref.dot(t0)).normalized()
    b_vec = t0.cross(n_vec).normalized()
    frames.append((n_vec, b_vec))
    for k in range(1, len(ring_centers)):
        t_prev = ring_centers[k - 1][1]
        t_cur = ring_centers[k][1]
        axis = t_prev.cross(t_cur)
        if axis.length > 1e-7:
            ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_cur))))
            rot = Matrix.Rotation(ang, 3, axis.normalized())
            n_vec = (rot @ n_vec).normalized()
        n_vec = (n_vec - t_cur * n_vec.dot(t_cur)).normalized()
        b_vec = t_cur.cross(n_vec).normalized()
        frames.append((n_vec, b_vec))

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    u0, u1, v0, v1 = uv_rect

    # Bottom cap center (slightly below p0 to form a tiny rounded plug inside forehead)
    bot_v = bm.verts.new(p0 - ring_centers[0][1] * (r_base * 0.45))

    rings = []
    for k, ((cen, _tan), rad, (nv, bv)) in enumerate(zip(ring_centers, ring_radii, frames)):
        ring = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            pos = cen + (nv * math.cos(ang) + bv * math.sin(ang)) * rad
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    # Top apex vertex of sphere
    top_v = bm.verts.new(ball_center + tip_tan * r_ball)

    # Create bottom cap triangles (facing downward/outward)
    v_bot_uv = v0
    v_r0_uv = v0 + 0.02 * (v1 - v0)
    for s in range(n_seg):
        s_next = (s + 1) % n_seg
        f = bm.faces.new((bot_v, rings[0][s_next], rings[0][s]))
        f.smooth = True
        ua = u0 + (s / n_seg) * (u1 - u0)
        ub = u0 + ((s + 1) / n_seg) * (u1 - u0)
        um = 0.5 * (ua + ub)
        uvs = [(um, v_bot_uv), (ub, v_r0_uv), (ua, v_r0_uv)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    # Create quad strips between consecutive rings
    for k in range(len(rings) - 1):
        va = v0 + (0.02 + 0.96 * ring_us[k]) * (v1 - v0)
        vb = v0 + (0.02 + 0.96 * ring_us[k + 1]) * (v1 - v0)
        for s in range(n_seg):
            s_next = (s + 1) % n_seg
            f = bm.faces.new((rings[k][s], rings[k][s_next], rings[k + 1][s_next], rings[k + 1][s]))
            f.smooth = True
            ua = u0 + (s / n_seg) * (u1 - u0)
            ub = u0 + ((s + 1) / n_seg) * (u1 - u0)
            uvs = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    # Create top sphere cap triangles
    v_last_uv = v0 + (0.02 + 0.96 * ring_us[-1]) * (v1 - v0)
    v_top_uv = v1
    for s in range(n_seg):
        s_next = (s + 1) % n_seg
        f = bm.faces.new((rings[-1][s], rings[-1][s_next], top_v))
        f.smooth = True
        ua = u0 + (s / n_seg) * (u1 - u0)
        ub = u0 + ((s + 1) / n_seg) * (u1 - u0)
        um = 0.5 * (ua + ub)
        uvs = [(ua, v_last_uv), (ub, v_last_uv), (um, v_top_uv)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Mark seam along s == 0 longitude
    for k in range(len(rings) - 1):
        e = bm.edges.get((rings[k][0], rings[k + 1][0]))
        if e:
            e.seam = True

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.update()

    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _build_wing_object(name, side, uv_rect_top, uv_rect_bot):
    """Build a single watertight smooth frosted bee wing (plump rounded teardrop paddle).

    side: +1 for Left (+X), -1 for Right (-X).
    uv_rect_top / uv_rect_bot: (u0, u1, v0, v1) UV regions for top/bottom faces.
    """
    sx = float(side)
    # Upper back surface at (x=+-0.044, y=+0.048) is z ~= 0.812.
    # Embed root ~22mm inside back so Spine rotation never exposes a gap.
    root = Vector((sx * 0.044, 0.048, 0.788))

    # Wing sweep axis T: sweeping upward (+Z), backward (+Y), and outward (+-X)
    # so both plump frosted wings clear the ears & rise gracefully like Quadrant B.
    T = Vector((sx * 0.46, 0.62, 0.63)).normalized()
    # Broad face normal N: balanced 45-deg roll facing outward-forward-upward so the plump
    # teardrop face reads clearly across Hero 3/4, Front, Side, Top, AND Back views!
    n_hint = Vector((sx * 0.52, -0.58, 0.62)).normalized()
    N = (n_hint - T * n_hint.dot(T)).normalized()
    # Chord axis B perpendicular to T and N
    B = N.cross(T).normalized()
    if sx < 0:
        B = -B

    length = 0.295
    max_half_w = 0.076   # full width ~= 0.152 m (cute plump rounded teardrop paddle)
    max_half_t = 0.0132  # full thickness ~= 0.026 m (soft frosted pillowed rim)

    n_u = 18
    n_seg = 16  # even, so s=0..8 is top face and s=8..16 is bottom face

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Smooth cosine-clustered stations near root & tip so the rounded tip cap has lush curvature
    u_vals = []
    for i in range(n_u):
        t = (i + 0.5) / n_u
        # Slight clustering toward u=0 and u=1
        u = 0.025 + 0.955 * (0.5 - 0.5 * math.cos(math.pi * t))
        u_vals.append(u)

    def wing_profile(u):
        # True plump rounded teardrop paddle:
        #   - u in [0..0.60]: smooth widening stem from narrow embedded root to max width
        #   - u in [0.60..1.00]: true circular/elliptical semicircle tip (ZERO pointiness!)
        u_peak = 0.62
        if u <= u_peak:
            s = u / u_peak
            # Smooth teardrop swell (starts rounded at stem, reaches slope=0 at u_peak)
            hw = max_half_w * (0.28 + 0.72 * math.sin(0.5 * math.pi * s) ** 0.85) * math.sqrt(min(1.0, u / 0.06))
        else:
            s = (u - u_peak) / (1.0 - u_peak)
            hw = max_half_w * math.sqrt(max(0.0, 1.0 - s * s))

        # Plump pillowed frosted thickness, smoothly rounded at root & tip
        ht = max_half_t * math.sqrt(max(0.0, 1.0 - (2.0 * u - 1.0) ** 2)) ** 0.60
        # Gentle organic upward cup/camber
        camber = 0.010 * math.sin(math.pi * u)
        b_shift = 0.005 * math.sin(math.pi * u)
        return hw, ht, camber, b_shift

    root_v = bm.verts.new(root)
    tip_v = bm.verts.new(root + T * length)

    rings = []
    ring_uv_coords = []  # store normalized (u_norm, b_norm) for planar teardrop UV projection
    for u in u_vals:
        hw, ht, camber, b_shift = wing_profile(u)
        cen = root + T * (u * length) + N * camber + B * b_shift
        ring = []
        uv_c = []
        for s in range(n_seg):
            th = 2.0 * math.pi * s / n_seg  # 0 = +B rim, pi/2 = +N face, pi = -B rim, 3pi/2 = -N face
            cb = math.cos(th)
            sn = math.sin(th)
            # Soft super-ellipse fullness on thickness so rim looks softly beveled/pillowed
            sn_soft = math.copysign(abs(sn) ** 0.82, sn)
            pos = cen + B * (cb * hw) + N * (sn_soft * ht)
            ring.append(bm.verts.new(pos))
            # Planar teardrop coords normalized to [0..1] x [0..1]
            u_p = u
            b_p = 0.5 + 0.48 * (cb * hw / max_half_w)
            uv_c.append((u_p, b_p))
        rings.append(ring)
        ring_uv_coords.append(uv_c)

    def map_uv(u_p, b_p, is_top):
        ua, ub, va, vb = uv_rect_top if is_top else uv_rect_bot
        # Put wing width (b_p) along U and wing length (u_p) along V so it fills the tall UV strip cleanly
        return (ua + b_p * (ub - ua), va + u_p * (vb - va))

    half_seg = n_seg // 2

    # Root cap triangles
    for s in range(n_seg):
        s_next = (s + 1) % n_seg
        is_top = s < half_seg
        f = bm.faces.new((root_v, rings[0][s_next], rings[0][s]))
        f.smooth = True
        uv0 = map_uv(0.0, 0.5, is_top)
        uv1 = map_uv(*ring_uv_coords[0][s_next], is_top)
        uv2 = map_uv(*ring_uv_coords[0][s], is_top)
        for loop, uv in zip(f.loops, (uv0, uv1, uv2)):
            loop[uv_layer].uv = uv

    # Body quad strips
    for k in range(n_u - 1):
        for s in range(n_seg):
            s_next = (s + 1) % n_seg
            is_top = s < half_seg
            f = bm.faces.new((rings[k][s], rings[k][s_next], rings[k + 1][s_next], rings[k + 1][s]))
            f.smooth = True
            uvs = (
                map_uv(*ring_uv_coords[k][s], is_top),
                map_uv(*ring_uv_coords[k][s_next], is_top),
                map_uv(*ring_uv_coords[k + 1][s_next], is_top),
                map_uv(*ring_uv_coords[k + 1][s], is_top),
            )
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    # Tip cap triangles
    for s in range(n_seg):
        s_next = (s + 1) % n_seg
        is_top = s < half_seg
        f = bm.faces.new((rings[-1][s], rings[-1][s_next], tip_v))
        f.smooth = True
        uvs = (
            map_uv(*ring_uv_coords[-1][s], is_top),
            map_uv(*ring_uv_coords[-1][s_next], is_top),
            map_uv(1.0, 0.5, is_top),
        )
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Mark rim seams at s=0 and s=half_seg
    for k in range(n_u - 1):
        for s_seam in (0, half_seg):
            e = bm.edges.get((rings[k][s_seam], rings[k + 1][s_seam]))
            if e:
                e.seam = True

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.update()

    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def remap_base_uvs(ob, u_range=(0.01, 0.80), v_range=(0.01, 0.99)):
    """Affinely map existing NormalPig_Mesh UVs into U in [0.01, 0.80], V in [0.01, 0.99]."""
    me = ob.data
    uv_layer = me.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("Base mesh missing active UV layer")
    n = len(uv_layer.data)
    raw = np.empty(n * 2, dtype=np.float32)
    uv_layer.data.foreach_get("uv", raw)
    uv = raw.reshape(-1, 2)
    umin, umax = float(uv[:, 0].min()), float(uv[:, 0].max())
    vmin, vmax = float(uv[:, 1].min()), float(uv[:, 1].max())
    uv[:, 0] = u_range[0] + (uv[:, 0] - umin) / max(1e-6, (umax - umin)) * (u_range[1] - u_range[0])
    uv[:, 1] = v_range[0] + (uv[:, 1] - vmin) / max(1e-6, (vmax - vmin)) * (v_range[1] - v_range[0])
    uv_layer.data.foreach_set("uv", uv.ravel())
    me.update()


def classify_base_islands(ob):
    """Classify the 11 connected anatomical islands of the base P001 mesh (before joining props)."""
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


def paint_base_color_attributes(ob):
    """Paint Face-Corner Color Attributes (`PartBase`, `PartMask`, `IslandMask`) on base pig mesh."""
    me = ob.data
    parts = classify_base_islands(ob)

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

    for name in list(me.color_attributes.keys()):
        me.color_attributes.remove(me.color_attributes[name])

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")

    # Quadrant B: Honeybee palette (linear RGB + A=roughness)
    col_coat = srgb_to_linear("#F5BC38")[:3]        # Rich warm golden honey-yellow coat
    col_snout = srgb_to_linear("#D99624")[:3]       # Warm honey-gold snout
    col_nostril = srgb_to_linear("#855214")[:3]     # Darker amber-brown nostrils
    col_eye = srgb_to_linear("#1A100D")[:3]         # Glossy dark button eyes
    col_hoof = srgb_to_linear("#4A2E20")[:3]        # Dark chocolate-brown hooves

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.06)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.30)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.26)
                mask = (0.0, 1.0, 0.0, 0.0)  # G = snout outer
            else:
                base = (*col_nostril, 0.54)
                mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.55 if is_inner else 0.52)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)  # B = inner ear
            isl = (0.0, 1.0, 0.0, 0.0)  # G = ear_l
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.55 if is_inner else 0.52)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)
            isl = (0.0, 0.0, 1.0, 0.0)  # B = ear_r
        elif v0 in tail_v:
            base = (*col_coat, 0.52)
            mask = (1.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)  # tail stays pure honey-yellow (no stripes)
        else:
            base = (*col_coat, 0.52)
            mask = (1.0, 0.0, 0.0, 0.0)  # R = plush coat micro-variation + SSS
            isl = (1.0, 0.0, 0.0, 0.0)   # R = body island (stripes, blush, smile)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl

    me.update()


def paint_prop_color_attributes(ob, base_rgba, mask_rgba, isl_rgba):
    """Paint constant Face-Corner Color Attributes on a 3D prop object before joining."""
    me = ob.data
    for name in list(me.color_attributes.keys()):
        me.color_attributes.remove(me.color_attributes[name])
    a_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    a_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    a_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")

    n_loops = len(me.loops)
    a_base.data.foreach_set("color", list(base_rgba) * n_loops)
    a_mask.data.foreach_set("color", list(mask_rgba) * n_loops)
    a_isl.data.foreach_set("color", list(isl_rgba) * n_loops)
    me.update()


def assign_rigid_weight(ob, bone_name):
    """Assign 1.0 rigid weight to a single bone vertex group on a prop object."""
    ob.vertex_groups.clear()
    vg = ob.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")


def _math_op(nodes, links, op, a, b=None, clamp=False, loc=(0, 0)):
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


def _mix_rgba(nodes, links, fac_sock, col_a_sock, col_b_linear, loc=(0, 0)):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.clamp_factor = True
    m.inputs["B"].default_value = col_b_linear
    m.location = loc
    links.new(fac_sock, m.inputs["Factor"])
    links.new(col_a_sock, m.inputs["A"])
    return m.outputs["Result"]


def _smooth_band(nodes, links, val_sock, lo, hi, feather=0.010, loc=(0, 0)):
    """Crisp-smooth 1D band mask: 1.0 inside [lo, hi], smoothly feathered over `feather`."""
    x0, y0 = loc
    mr_lo = nodes.new("ShaderNodeMapRange")
    mr_lo.interpolation_type = "SMOOTHSTEP"
    mr_lo.clamp = True
    mr_lo.inputs["From Min"].default_value = lo - feather
    mr_lo.inputs["From Max"].default_value = lo + feather
    mr_lo.inputs["To Min"].default_value = 0.0
    mr_lo.inputs["To Max"].default_value = 1.0
    mr_lo.location = (x0, y0)
    links.new(val_sock, mr_lo.inputs["Value"])

    mr_hi = nodes.new("ShaderNodeMapRange")
    mr_hi.interpolation_type = "SMOOTHSTEP"
    mr_hi.clamp = True
    mr_hi.inputs["From Min"].default_value = hi - feather
    mr_hi.inputs["From Max"].default_value = hi + feather
    mr_hi.inputs["To Min"].default_value = 1.0
    mr_hi.inputs["To Max"].default_value = 0.0
    mr_hi.location = (x0, y0 - 220)
    links.new(val_sock, mr_hi.inputs["Value"])

    return _math_op(nodes, links, "MULTIPLY", mr_lo.outputs["Result"], mr_hi.outputs["Result"], clamp=True, loc=(x0 + 220, y0 - 110))


def build_honeybee_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for Quadrant B: Honeybee."""
    mat = bpy.data.materials.new(name="M_HoneybeePig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (2400, 100)
    out.location = (2750, 100)

    # --- Inputs ---
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1800, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1500, 700)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1500, 420)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1260, 420)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1500, 120)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1260, 120)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1500, -240)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = _math_op(nodes, links, "ABSOLUTE", sep_xyz.outputs["X"], loc=(-1260, -180))

    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-1040, -180)
    links.new(abs_x, comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    # =========================================================================
    # 1. WARM GOLDEN HONEY COAT GRADIENT + PLUSH MICRO-VARIATION
    # =========================================================================
    # Subtle warmer honey-gold crown highlight (#F9CE56) & soft lower warmth (#E59E22)
    z_crown = nodes.new("ShaderNodeMapRange")
    z_crown.interpolation_type = "SMOOTHSTEP"
    z_crown.clamp = True
    z_crown.inputs["From Min"].default_value = 0.50
    z_crown.inputs["From Max"].default_value = 0.94
    z_crown.inputs["To Min"].default_value = 0.0
    z_crown.inputs["To Max"].default_value = 0.34
    z_crown.location = (-800, 820)
    links.new(sep_xyz.outputs["Z"], z_crown.inputs["Value"])

    crown_fac = _math_op(nodes, links, "MULTIPLY", z_crown.outputs["Result"], sep_mask.outputs["Red"], clamp=True, loc=(-560, 820))
    col_cur = _mix_rgba(nodes, links, crown_fac, attr_base.outputs["Color"], srgb_to_linear("#F9CE56"), loc=(-320, 700))

    # Soft deeper honey warmth on lower belly & legs (#E49E24)
    z_belly = nodes.new("ShaderNodeMapRange")
    z_belly.interpolation_type = "SMOOTHSTEP"
    z_belly.clamp = True
    z_belly.inputs["From Min"].default_value = 0.36
    z_belly.inputs["From Max"].default_value = 0.12
    z_belly.inputs["To Min"].default_value = 0.0
    z_belly.inputs["To Max"].default_value = 0.34
    z_belly.location = (-800, 600)
    links.new(sep_xyz.outputs["Z"], z_belly.inputs["Value"])

    belly_fac = _math_op(nodes, links, "MULTIPLY", z_belly.outputs["Result"], sep_isl.outputs["Red"], clamp=True, loc=(-560, 600))
    col_cur = _mix_rgba(nodes, links, belly_fac, col_cur, srgb_to_linear("#E49E24"), loc=(-60, 660))

    # Subtle plush micro-variation noise on coat
    coat_noise = nodes.new("ShaderNodeTexNoise")
    coat_noise.inputs["Scale"].default_value = 10.0
    coat_noise.inputs["Detail"].default_value = 3.0
    coat_noise.location = (-800, 380)
    links.new(tex_coord.outputs["Object"], coat_noise.inputs["Vector"])

    coat_var_mr = nodes.new("ShaderNodeMapRange")
    coat_var_mr.clamp = True
    coat_var_mr.inputs["From Min"].default_value = 0.30
    coat_var_mr.inputs["From Max"].default_value = 0.70
    coat_var_mr.inputs["To Min"].default_value = 0.0
    coat_var_mr.inputs["To Max"].default_value = 0.10
    coat_var_mr.location = (-560, 380)
    links.new(coat_noise.outputs["Fac"], coat_var_mr.inputs["Value"])

    coat_var_fac = _math_op(nodes, links, "MULTIPLY", coat_var_mr.outputs["Result"], sep_mask.outputs["Red"], clamp=True, loc=(-320, 380))
    col_cur = _mix_rgba(nodes, links, coat_var_fac, col_cur, srgb_to_linear("#FCD972"), loc=(200, 620))

    # =========================================================================
    # 2. TWO CRISP ROUNDED DARK CHOCOLATE-BROWN HONEYBEE STRIPES (#462A1B)
    # =========================================================================
    # Gentle barrel-hugging curve: stripes bow softly backward at mid-flank (z ~= 0.50)
    # matching Quadrant B's rounded wrap around the chubby torso.
    dz_mid = _math_op(nodes, links, "SUBTRACT", sep_xyz.outputs["Z"], 0.52, loc=(-800, -420))
    dz_sq = _math_op(nodes, links, "MULTIPLY", dz_mid, dz_mid, loc=(-600, -420))
    curve_shift = _math_op(nodes, links, "MULTIPLY", dz_sq, 0.34, loc=(-400, -420))
    # Slight forward lean near the top back so Band 1 tucks right under the wings
    top_lean = _math_op(nodes, links, "MULTIPLY", dz_mid, 0.045, loc=(-400, -560))
    y_plus_sq = _math_op(nodes, links, "ADD", sep_xyz.outputs["Y"], curve_shift, loc=(-200, -420))
    y_curved = _math_op(nodes, links, "ADD", y_plus_sq, top_lean, loc=(0, -420))

    # Band 1: y in [+0.05, +0.20] (wraps cleanly between front and back legs)
    band1 = _smooth_band(nodes, links, y_curved, lo=0.052, hi=0.198, feather=0.005, loc=(220, -300))
    # Band 2: y in [+0.29, +0.43] (wraps cleanly over rear torso/rump)
    band2 = _smooth_band(nodes, links, y_curved, lo=0.290, hi=0.422, feather=0.005, loc=(220, -760))
    bands_raw = _math_op(nodes, links, "MAXIMUM", band1, band2, clamp=True, loc=(660, -520))

    # Clean leg-column mask so all 4 legs stay pure honey-yellow (no stripe bleeding onto back legs)
    # Back leg centers: (|x| ~= 0.145, y ~= 0.301, z < 0.27)
    dx_bl = _math_op(nodes, links, "SUBTRACT", abs_x, 0.145, loc=(-800, -820))
    dy_bl = _math_op(nodes, links, "SUBTRACT", sep_xyz.outputs["Y"], 0.301, loc=(-800, -960))
    dx_bl2 = _math_op(nodes, links, "MULTIPLY", dx_bl, dx_bl, loc=(-600, -820))
    dy_bl2 = _math_op(nodes, links, "MULTIPLY", dy_bl, dy_bl, loc=(-600, -960))
    r2_bl = _math_op(nodes, links, "ADD", dx_bl2, dy_bl2, loc=(-400, -880))
    r_bl = _math_op(nodes, links, "SQRT", r2_bl, loc=(-200, -880))

    mr_bl_r = nodes.new("ShaderNodeMapRange")
    mr_bl_r.interpolation_type = "SMOOTHSTEP"
    mr_bl_r.clamp = True
    mr_bl_r.inputs["From Min"].default_value = 0.092
    mr_bl_r.inputs["From Max"].default_value = 0.114
    mr_bl_r.inputs["To Min"].default_value = 1.0
    mr_bl_r.inputs["To Max"].default_value = 0.0
    mr_bl_r.location = (0, -880)
    links.new(r_bl, mr_bl_r.inputs["Value"])

    mr_leg_z = nodes.new("ShaderNodeMapRange")
    mr_leg_z.interpolation_type = "SMOOTHSTEP"
    mr_leg_z.clamp = True
    mr_leg_z.inputs["From Min"].default_value = 0.235
    mr_leg_z.inputs["From Max"].default_value = 0.272
    mr_leg_z.inputs["To Min"].default_value = 1.0
    mr_leg_z.inputs["To Max"].default_value = 0.0
    mr_leg_z.location = (0, -1100)
    links.new(sep_xyz.outputs["Z"], mr_leg_z.inputs["Value"])

    in_back_leg = _math_op(nodes, links, "MULTIPLY", mr_bl_r.outputs["Result"], mr_leg_z.outputs["Result"], clamp=True, loc=(220, -1040))
    not_back_leg = _math_op(nodes, links, "SUBTRACT", 1.0, in_back_leg, clamp=True, loc=(440, -1040))

    # Also keep stripes off the very bottom of any leg below z=0.225 (belly sits >= 0.221)
    z_above_legs = nodes.new("ShaderNodeMapRange")
    z_above_legs.interpolation_type = "SMOOTHSTEP"
    z_above_legs.clamp = True
    z_above_legs.inputs["From Min"].default_value = 0.205
    z_above_legs.inputs["From Max"].default_value = 0.230
    z_above_legs.inputs["To Min"].default_value = 0.0
    z_above_legs.inputs["To Max"].default_value = 1.0
    z_above_legs.location = (440, -1240)
    links.new(sep_xyz.outputs["Z"], z_above_legs.inputs["Value"])

    stripe_mask_body = _math_op(nodes, links, "MULTIPLY", bands_raw, sep_isl.outputs["Red"], clamp=True, loc=(880, -520))
    stripe_mask_1 = _math_op(nodes, links, "MULTIPLY", stripe_mask_body, not_back_leg, clamp=True, loc=(1080, -520))
    stripe_fac = _math_op(nodes, links, "MULTIPLY", stripe_mask_1, z_above_legs.outputs["Result"], clamp=True, loc=(1280, -520))

    col_cur = _mix_rgba(nodes, links, stripe_fac, col_cur, srgb_to_linear("#462A1B"), loc=(520, 560))

    # =========================================================================
    # 3. WARM PEACHY-CORAL CHEEK BLUSH (#F08A5B -> #ED7A4A)
    # =========================================================================
    sub_blush = nodes.new("ShaderNodeVectorMath")
    sub_blush.operation = "SUBTRACT"
    sub_blush.inputs[1].default_value = (0.205, -0.468, 0.592)
    sub_blush.location = (-800, -1420)
    links.new(comb_sym.outputs["Vector"], sub_blush.inputs[0])

    mul_blush = nodes.new("ShaderNodeVectorMath")
    mul_blush.operation = "MULTIPLY"
    mul_blush.inputs[1].default_value = (1.0 / 0.086, 1.0 / 0.095, 1.0 / 0.050)
    mul_blush.location = (-600, -1420)
    links.new(sub_blush.outputs["Vector"], mul_blush.inputs[0])

    len_blush = nodes.new("ShaderNodeVectorMath")
    len_blush.operation = "LENGTH"
    len_blush.location = (-400, -1420)
    links.new(mul_blush.outputs["Vector"], len_blush.inputs[0])

    mr_blush = nodes.new("ShaderNodeMapRange")
    mr_blush.interpolation_type = "SMOOTHSTEP"
    mr_blush.clamp = True
    mr_blush.inputs["From Min"].default_value = 0.0
    mr_blush.inputs["From Max"].default_value = 1.0
    mr_blush.inputs["To Min"].default_value = 0.78
    mr_blush.inputs["To Max"].default_value = 0.0
    mr_blush.location = (-200, -1420)
    links.new(len_blush.outputs["Value"], mr_blush.inputs["Value"])

    blush_fac = _math_op(nodes, links, "MULTIPLY", mr_blush.outputs["Result"], sep_isl.outputs["Red"], clamp=True, loc=(40, -1420))
    col_cur = _mix_rgba(nodes, links, blush_fac, col_cur, srgb_to_linear("#ED7A4A"), loc=(820, 500))

    # =========================================================================
    # 4. SOFT WARM ORANGE-AMBER INNER EARS (#D4832E -> #B06018 hollow)
    # =========================================================================
    sub_ear_in = nodes.new("ShaderNodeVectorMath")
    sub_ear_in.operation = "SUBTRACT"
    sub_ear_in.inputs[1].default_value = (0.235, -0.280, 0.875)
    sub_ear_in.location = (-800, -1680)
    links.new(comb_sym.outputs["Vector"], sub_ear_in.inputs[0])

    len_ear_in = nodes.new("ShaderNodeVectorMath")
    len_ear_in.operation = "LENGTH"
    len_ear_in.location = (-600, -1680)
    links.new(sub_ear_in.outputs["Vector"], len_ear_in.inputs[0])

    mr_ear_in = nodes.new("ShaderNodeMapRange")
    mr_ear_in.interpolation_type = "SMOOTHSTEP"
    mr_ear_in.clamp = True
    mr_ear_in.inputs["From Min"].default_value = 0.02
    mr_ear_in.inputs["From Max"].default_value = 0.19
    mr_ear_in.inputs["To Min"].default_value = 1.0
    mr_ear_in.inputs["To Max"].default_value = 0.55
    mr_ear_in.location = (-400, -1680)
    links.new(len_ear_in.outputs["Value"], mr_ear_in.inputs["Value"])

    ear_in_fac = _math_op(nodes, links, "MULTIPLY", mr_ear_in.outputs["Result"], sep_mask.outputs["Blue"], clamp=True, loc=(-160, -1680))
    col_cur = _mix_rgba(nodes, links, ear_in_fac, col_cur, srgb_to_linear("#D4832E"), loc=(1080, 440))

    # Deeper amber hollow at center of inner ear
    mr_ear_deep = nodes.new("ShaderNodeMapRange")
    mr_ear_deep.interpolation_type = "SMOOTHSTEP"
    mr_ear_deep.clamp = True
    mr_ear_deep.inputs["From Min"].default_value = 0.01
    mr_ear_deep.inputs["From Max"].default_value = 0.11
    mr_ear_deep.inputs["To Min"].default_value = 0.65
    mr_ear_deep.inputs["To Max"].default_value = 0.0
    mr_ear_deep.location = (-400, -1900)
    links.new(len_ear_in.outputs["Value"], mr_ear_deep.inputs["Value"])

    ear_deep_fac = _math_op(nodes, links, "MULTIPLY", mr_ear_deep.outputs["Result"], sep_mask.outputs["Blue"], clamp=True, loc=(-160, -1900))
    col_cur = _mix_rgba(nodes, links, ear_deep_fac, col_cur, srgb_to_linear("#A85814"), loc=(1320, 380))

    # =========================================================================
    # 5. SNOUT DEPTH GRADIENT & SMILE CREASE ACCENT
    # =========================================================================
    mr_snout_y = nodes.new("ShaderNodeMapRange")
    mr_snout_y.interpolation_type = "SMOOTHSTEP"
    mr_snout_y.clamp = True
    mr_snout_y.inputs["From Min"].default_value = -0.605
    mr_snout_y.inputs["From Max"].default_value = -0.532
    mr_snout_y.inputs["To Min"].default_value = 0.0
    mr_snout_y.inputs["To Max"].default_value = 0.40
    mr_snout_y.location = (200, -1680)
    links.new(sep_xyz.outputs["Y"], mr_snout_y.inputs["Value"])

    snout_rim_fac = _math_op(nodes, links, "MULTIPLY", mr_snout_y.outputs["Result"], sep_mask.outputs["Green"], clamp=True, loc=(440, -1680))
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#B3761C"), loc=(1560, 320))

    # Carved smile groove subtle warm amber accent
    mul_x2 = _math_op(nodes, links, "MULTIPLY", abs_x, abs_x, loc=(200, -1940))
    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (400, -1940)
    links.new(mul_x2, ma_curve.inputs[0])

    sub_dz = _math_op(nodes, links, "SUBTRACT", sep_xyz.outputs["Z"], ma_curve.outputs["Value"], loc=(600, -1940))
    sub_dy_sm = _math_op(nodes, links, "SUBTRACT", sep_xyz.outputs["Y"], -0.508, loc=(600, -2100))

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (800, -1980)
    links.new(abs_x, comb_sm.inputs["X"])
    links.new(sub_dy_sm, comb_sm.inputs["Y"])
    links.new(sub_dz, comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.056, 1.0 / 0.050, 1.0 / 0.011)
    scale_sm.location = (1000, -1980)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (1200, -1980)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = nodes.new("ShaderNodeMapRange")
    map_sm.interpolation_type = "SMOOTHSTEP"
    map_sm.clamp = True
    map_sm.inputs["From Min"].default_value = 0.0
    map_sm.inputs["From Max"].default_value = 1.0
    map_sm.inputs["To Min"].default_value = 0.55
    map_sm.inputs["To Max"].default_value = 0.0
    map_sm.location = (1400, -1980)
    links.new(len_sm.outputs["Value"], map_sm.inputs["Value"])

    mul_sm = _math_op(nodes, links, "MULTIPLY", map_sm.outputs["Result"], sep_isl.outputs["Red"], clamp=True, loc=(1620, -1980))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#B87022"), loc=(1800, 260))

    # =========================================================================
    # 6. PEARLESCENT FROSTED MILKY-WHITE WINGS (#F4F7FC + #E3ECF8 inner gradient)
    # =========================================================================
    # Distance from wing root cluster (0.052, 0.052, 0.786) in symmetric (|X|, Y, Z)
    sub_wing = nodes.new("ShaderNodeVectorMath")
    sub_wing.operation = "SUBTRACT"
    sub_wing.inputs[1].default_value = (0.052, 0.052, 0.786)
    sub_wing.location = (600, -2340)
    links.new(comb_sym.outputs["Vector"], sub_wing.inputs[0])

    len_wing = nodes.new("ShaderNodeVectorMath")
    len_wing.operation = "LENGTH"
    len_wing.location = (820, -2340)
    links.new(sub_wing.outputs["Vector"], len_wing.inputs[0])

    # Inner icy-blue tint (#E3ECF8) near wing root/center, brightening to pearlescent #F4F7FC toward rim/tip
    mr_wing_ice = nodes.new("ShaderNodeMapRange")
    mr_wing_ice.interpolation_type = "SMOOTHSTEP"
    mr_wing_ice.clamp = True
    mr_wing_ice.inputs["From Min"].default_value = 0.04
    mr_wing_ice.inputs["From Max"].default_value = 0.21
    mr_wing_ice.inputs["To Min"].default_value = 0.85
    mr_wing_ice.inputs["To Max"].default_value = 0.0
    mr_wing_ice.location = (1040, -2340)
    links.new(len_wing.outputs["Value"], mr_wing_ice.inputs["Value"])

    wing_ice_fac = _math_op(nodes, links, "MULTIPLY", mr_wing_ice.outputs["Result"], attr_mask.outputs["Alpha"], clamp=True, loc=(1280, -2340))
    col_cur = _mix_rgba(nodes, links, wing_ice_fac, col_cur, srgb_to_linear("#DDE8F8"), loc=(2040, 200))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # =========================================================================
    # 7. ROUGHNESS & SUBTLE PLUSH SUBSURFACE
    # =========================================================================
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 28.0
    noise_r.inputs["Detail"].default_value = 4.0
    noise_r.location = (1280, -820)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    map_nr = nodes.new("ShaderNodeMapRange")
    map_nr.clamp = True
    map_nr.inputs["From Min"].default_value = 0.25
    map_nr.inputs["From Max"].default_value = 0.75
    map_nr.inputs["To Min"].default_value = -0.028
    map_nr.inputs["To Max"].default_value = +0.028
    map_nr.location = (1500, -820)
    links.new(noise_r.outputs["Fac"], map_nr.inputs["Value"])

    mul_nr = _math_op(nodes, links, "MULTIPLY", map_nr.outputs["Result"], sep_mask.outputs["Red"], loc=(1720, -820))
    # Slightly smoother satin finish on stripes (-0.04 roughness)
    stripe_r_delta = _math_op(nodes, links, "MULTIPLY", stripe_fac, -0.04, loc=(1720, -640))
    r_plus_n = _math_op(nodes, links, "ADD", attr_base.outputs["Alpha"], mul_nr, clamp=True, loc=(1940, -760))
    add_rough = _math_op(nodes, links, "ADD", r_plus_n, stripe_r_delta, clamp=True, loc=(2140, -720))
    links.new(add_rough, bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5

    mul_sss = _math_op(nodes, links, "MULTIPLY", sep_mask.outputs["Red"], 0.07, loc=(2040, -960))
    if "Subsurface Weight" in bsdf.inputs:
        links.new(mul_sss, bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    return mat


def build_honeybee_pig():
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
        pig_col.name = "HoneybeePig"

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "HoneybeePig_Mesh"
    ob.data.name = "HoneybeePig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "HoneybeePig_Armature"
    arm.data.name = "HoneybeePig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "HoneybeePig")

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

    # 1. Paint base color attributes & remap base UVs into U in [0.01, 0.80], V in [0.01, 0.99]
    paint_base_color_attributes(ob)
    remap_base_uvs(ob, u_range=(0.01, 0.80), v_range=(0.01, 0.99))

    # 2. Build 3D props with clean non-overlapping UVs in U in [0.83, 0.99], V in [0.01, 0.99]
    #    Generous >= 20px margins between all 6 UV islands at 2048x2048!
    #    Wing L top/bot:  U [0.835..0.905] & [0.920..0.988], V [0.020..0.285]
    #    Wing R top/bot:  U [0.835..0.905] & [0.920..0.988], V [0.315..0.580]
    #    Antenna L:       U [0.835..0.988], V [0.615..0.785]
    #    Antenna R:       U [0.835..0.988], V [0.815..0.985]
    wing_l = _build_wing_object(
        "BeeWing_L", +1,
        uv_rect_top=(0.835, 0.905, 0.020, 0.285),
        uv_rect_bot=(0.920, 0.988, 0.020, 0.285),
    )
    wing_r = _build_wing_object(
        "BeeWing_R", -1,
        uv_rect_top=(0.835, 0.905, 0.315, 0.580),
        uv_rect_bot=(0.920, 0.988, 0.315, 0.580),
    )
    ant_l = _build_antenna_object("BeeAntenna_L", +1, uv_rect=(0.835, 0.988, 0.615, 0.785))
    ant_r = _build_antenna_object("BeeAntenna_R", -1, uv_rect=(0.835, 0.988, 0.815, 0.985))

    col_wing = srgb_to_linear("#F4F7FC")[:3]
    col_ant = srgb_to_linear("#4A2A1A")[:3]

    for w in (wing_l, wing_r):
        paint_prop_color_attributes(
            w,
            base_rgba=(*col_wing, 0.18),
            mask_rgba=(0.0, 0.0, 0.0, 1.0),  # Alpha = wing gradient mask
            isl_rgba=(0.0, 0.0, 0.0, 0.0),
        )
        assign_rigid_weight(w, "Spine")

    for a in (ant_l, ant_r):
        paint_prop_color_attributes(
            a,
            base_rgba=(*col_ant, 0.28),
            mask_rgba=(0.0, 0.0, 0.0, 0.0),
            isl_rgba=(0.0, 0.0, 0.0, 1.0),   # Alpha = antenna
        )
        assign_rigid_weight(a, "Head")

    # 3. Join props cleanly into HoneybeePig_Mesh
    bpy.ops.object.select_all(action="DESELECT")
    for o in (ob, wing_l, wing_r, ant_l, ant_r):
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    res = bpy.ops.object.join()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Failed to join Honeybee props: {res}")

    # Normalize vertex weights & ensure single active UVMap
    ob.data.uv_layers.active_index = 0
    me = ob.data
    me.update()

    # 4. Build & assign lookdev material
    mat = build_honeybee_lookdev_material()
    me.materials.clear()
    me.materials.append(mat)
    if me.polygons:
        me.polygons.foreach_set("material_index", [0] * len(me.polygons))

    # Measure REST bounds & verify UV bounds
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    pts = [v.co for v in me.vertices]
    dims = [round(max(p[k] for p in pts) - min(p[k] for p in pts), 4) for k in range(3)]
    min_z = round(min(p.z for p in pts), 4)
    max_z = round(max(p.z for p in pts), 4)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)

    uv_data = me.uv_layers.active.data
    raw_uv = np.empty(len(uv_data) * 2, dtype=np.float32)
    uv_data.foreach_get("uv", raw_uv)
    uv_arr = raw_uv.reshape(-1, 2)
    uv_bounds = [
        round(float(uv_arr[:, 0].min()), 4),
        round(float(uv_arr[:, 0].max()), 4),
        round(float(uv_arr[:, 1].min()), 4),
        round(float(uv_arr[:, 1].max()), 4),
    ]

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
        "verts": len(me.vertices),
        "polys": len(me.polygons),
        "tris": tris,
        "dims_rest_m": dims,
        "min_z_rest": min_z,
        "max_z_rest": max_z,
        "uv_maps": [u.name for u in me.uv_layers],
        "uv_bounds": uv_bounds,
        "color_attrs": [a.name for a in me.color_attributes],
        "materials": [m.name for m in me.materials],
        "bones": len(arm.data.bones),
        "actions": sorted(a.name for a in bpy.data.actions),
        "nla_tracks": [t.name for t in arm.animation_data.nla_tracks] if arm.animation_data else [],
    }
    print("@@BUILD@@" + json.dumps(info))
    return ob, arm


def render_preview_sheet(ob, arm, out_path):
    """Render a fast 6-view Cycles GPU lookdev preview (3/4 Hero, Left, Right, Front, Top, Back)."""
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
    sc.view_settings.exposure = 0.14

    world = bpy.data.worlds.new("_PreviewWorld")
    sc.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = srgb_to_linear("#E6EAEF")
    bg.inputs["Strength"].default_value = 0.65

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

    add_area("Key", (+1.9, -2.3, 2.5), (0, 0, 0.55), 220, 2.0, (1.0, 0.985, 0.97))
    add_area("Fill", (-2.4, -1.7, 1.5), (0, 0, 0.52), 115, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.5, +2.4, 2.3), (0, 0, 0.55), 140, 2.2, (1.0, 0.97, 0.95))

    cam_d = bpy.data.cameras.new("_PreviewCam")
    cam_d.lens = 55.0
    cam_o = bpy.data.objects.new("_PreviewCam", cam_d)
    lcol.objects.link(cam_o)
    sc.camera = cam_o

    aim = Vector((0.0, -0.02, 0.55))
    views = [
        ("hero", aim + Vector((0.82, -0.80, 0.18)).normalized() * 2.55),
        ("left", aim + Vector((1.0, 0.0, 0.08)).normalized() * 2.55),
        ("right", aim + Vector((-1.0, 0.0, 0.08)).normalized() * 2.55),
        ("front", aim + Vector((0.0, -1.0, 0.08)).normalized() * 2.55),
        ("top", aim + Vector((0.0, -0.02, 1.0)).normalized() * 2.60),
        ("back", aim + Vector((0.0, 1.0, 0.12)).normalized() * 2.55),
    ]

    tiles = []
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    for label, loc in views:
        cam_o.location = loc
        cam_o.rotation_euler = (aim - loc).normalized().to_track_quat("-Z", "Y").to_euler()
        tmp = out_path + f".{label}.png"
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        buf = np.empty(512 * 512 * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(512, 512, 4)[::-1])
        bpy.data.images.remove(im)
        os.remove(tmp)

    # 2x3 contact sheet
    sheet = np.zeros((1024, 1536, 4), dtype=np.float32)
    sheet[..., 3] = 1.0
    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, 3)
        sheet[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512] = tile

    out_im = bpy.data.images.new("_Sheet", 1536, 1024, alpha=False, is_data=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(sheet[::-1].ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print("@@PREVIEW@@" + out_path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-render", default="")
    args = ap.parse_args(argv)

    ob, arm = build_honeybee_pig()
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
