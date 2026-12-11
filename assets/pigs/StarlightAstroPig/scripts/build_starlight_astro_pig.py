"""Build Starlight Astro Pig (P016 / หมูดวงดาวจักรวาล) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 base body proportions, 24-bone armature (`StarlightAstroPig_Armature`),
skin weights, hoof soles at exact minZ = 0.0000, and 3 looping 30fps actions
(`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Matches Concept Panel B (`assets/pigs/references/concepts/04_Epic_Pig_Options.png`):
  - Deep midnight-indigo satin coat with slightly lighter cosmic slate-blue shading on
    snout/cheeks/belly so silhouette reads crisply in Roblox lighting, glossy midnight-navy
    hooves, and glossy obsidian-navy eyes.
  - Metallic gold ear tips: inner ear scoops and outer ear tips dipped/plated in warm shiny
    metallic gold (Metallic ~0.95, Roughness ~0.18-0.24) with crisp clean transition.
  - 3D Sculpted Golden Crescent Moon emblem conforming smoothly to the forehead between
    eyes and ears, watertight manifold beveled relief (100% weight to `Head` bone,
    Metallic ~0.92, Roughness ~0.16-0.22, UVs in U in [0.82, 0.99]).
  - Glowing golden constellation pattern on BOTH left and right flanks: crisp 5-point stars
    of varying sizes connected by fine luminous golden constellation lines + tiny starlight
    sparkles (bright warm gold Base Color + soft glow halo, Metallic ~0.72, Roughness ~0.18).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_starlight_astro_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_starlight_astro_pig.py -- --preview-render preview.png --check-clearance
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
from mathutils.bvhtree import BVHTree

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "StarlightAstroPig")
OUT_BLEND = os.path.join(OUT_DIR, "StarlightAstroPig.blend")

# Object-space (Y, Z) bounds for the procedural flank constellation projection map
FLANK_Y_MIN, FLANK_Y_MAX = -0.08, 0.44
FLANK_Z_MIN, FLANK_Z_MAX = 0.28, 0.76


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
    others = [d for d in others if d not in hoof_isls]

    tail_isl = max(
        [d for d in others if d["center"].y > all_max.y - 0.18 * D and abs(d["center"].x) < 0.15 * W],
        key=lambda d: d["max"].y,
    )
    parts["tail"] = tail_isl
    others.remove(tail_isl)

    snout_isl = min(
        [d for d in others if d["min"].y < all_min.y + 0.08 * D and abs(d["center"].x) < 0.12 * W],
        key=lambda d: d["min"].y,
    )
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


def build_body_only_bvh(ob, body_verts):
    """Build a BVHTree containing ONLY the main body island (no ears/eyes/snout/hooves/tail)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    drop_faces = [f for f in bm.faces if not all(v.index in body_verts for v in f.verts)]
    bmesh.ops.delete(bm, geom=drop_faces, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def remap_body_uvs(ob, u_min=0.01, u_max=0.80, v_min=0.01, v_max=0.99):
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
    """Paint Face-Corner Color Attributes on base body before joining 3D Crescent Moon prop."""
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

    # Color attributes schema (kept editable in .blend, stripped in-memory before export):
    #   PartBase:   (R, G, B, base_roughness)
    #   PartMask:   (is_coat, is_snout, is_inner_ear, is_crescent)
    #   IslandMask: (is_body, is_ear_l, is_ear_r, is_tail)
    #   EyeMask:    (is_eye, is_hoof, crescent_ridge_factor, 1.0)
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_eye = me.color_attributes.new(name="EyeMask", type="FLOAT_COLOR", domain="CORNER")

    # Panel B: Starlight Astro deep midnight-indigo cosmic satin palette (NOT pitch black!)
    col_coat = srgb_to_linear("#1E254D")[:3]        # Rich deep midnight-indigo satin coat
    col_snout = srgb_to_linear("#293263")[:3]       # Slightly lighter cosmic slate-indigo snout
    col_nostril = srgb_to_linear("#0E122B")[:3]     # Deep indigo nostrils
    col_eye = srgb_to_linear("#0B0D18")[:3]         # Glossy dark obsidian-navy eyes
    col_hoof = srgb_to_linear("#0E1433")[:3]        # Glossy dark midnight-navy hooves
    col_ear_in = srgb_to_linear("#151B3E")[:3]      # Deep midnight inner ear base (gold dips over top/tip)

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.07)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
            eyem = (1.0, 0.0, 0.0, 1.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.14)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
            eyem = (0.0, 1.0, 0.0, 1.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.50)
                mask = (0.0, 1.0, 0.0, 0.0)
            else:
                base = (*col_nostril, 0.58)
                mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
            eyem = (0.0, 0.0, 0.0, 1.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*(col_ear_in if is_inner else col_coat), 0.56 if is_inner else 0.54)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)
            isl = (0.0, 1.0, 0.0, 0.0)
            eyem = (0.0, 0.0, 0.0, 1.0)
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*(col_ear_in if is_inner else col_coat), 0.56 if is_inner else 0.54)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)
            isl = (0.0, 0.0, 1.0, 0.0)
            eyem = (0.0, 0.0, 0.0, 1.0)
        elif v0 in tail_v:
            base = (*col_coat, 0.54)
            mask = (1.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 1.0)
            eyem = (0.0, 0.0, 0.0, 1.0)
        else:
            base = (*col_coat, 0.54)
            mask = (1.0, 0.0, 0.0, 0.0)
            isl = (1.0, 0.0, 0.0, 0.0)
            eyem = (0.0, 0.0, 0.0, 1.0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            attr_eye.data[li].color = eyem

    me.update()


# =============================================================================
# 3D SCULPTED GOLDEN CRESCENT MOON (Conforming to Forehead, 100% Head bone)
# =============================================================================
def _project_onto_forehead(body_bvh, p0, n0, t_right, t_up, u_local, v_local):
    """Project local forehead tangent coords (u, v) cleanly onto body_bvh surface."""
    probe = p0 + t_right * u_local + t_up * v_local
    ray_start = probe + n0 * 0.25
    loc, nrm, _idx, _dist = body_bvh.ray_cast(ray_start, -n0, 0.60)
    if loc is not None:
        return loc.copy(), nrm.normalized()
    loc, nrm, _idx, _dist = body_bvh.find_nearest(probe)
    return loc.copy(), nrm.normalized()


def create_crescent_moon_object(col, body_bvh):
    """Build watertight, manifold, smoothly beveled 3D sculpted golden crescent moon
    conforming to the forehead between eyes and ears.

    UVs packed cleanly into U in [0.82, 0.99], V in [0.01, 0.99] with zero overlap:
      - Front sculpted relief + bevels: U in [0.830, 0.935], V in [0.100, 0.900]
      - Side tuck + back faces:         U in [0.950, 0.988], V in [0.100, 0.900]
      - Bottom horn tip cap:            polar disc at (0.905, 0.048), r = 0.030
      - Top horn tip cap:               polar disc at (0.905, 0.952), r = 0.030
    """
    # Anchor on forehead center between eyes (z=0.703) and crown (z=0.973)
    loc0, nrm0, _, _ = body_bvh.ray_cast(Vector((0.0, -1.2, 0.836)), Vector((0.0, 1.0, 0.0)))
    if loc0 is None:
        raise RuntimeError("Failed to raycast forehead center on NormalPig body")
    p0 = loc0.copy()
    # Symmetrize normal X=0 cleanly so crescent is centered & balanced
    n0 = Vector((0.0, nrm0.y, nrm0.z)).normalized()
    t_right = Vector((1.0, 0.0, 0.0))  # +X = viewer's right when facing pig front
    t_up = n0.cross(t_right).normalized()  # points upward along forehead tangent

    # Crescent moon 2D geometry (matching Panel B: C-shape opening slightly to viewer's right/+X)
    r_out = 0.052
    r_in = 0.0425
    d_off = 0.0185  # inner circle center at (+d_off, 0) in unrotated crescent coords
    tilt_rad = math.radians(16.0)  # gentle upward tilt of the crescent opening (+X, +Z)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)

    # Exact circle-circle intersection angle on outer circle
    x_int = (r_out ** 2 - r_in ** 2 + d_off ** 2) / (2.0 * d_off)
    y_int = math.sqrt(max(1e-8, r_out ** 2 - x_int ** 2))
    ang_int = math.atan2(y_int, x_int)

    # Trim 3.5 deg from the exact pinch so horn tips have a clean 2.2mm rounded bevel (zero degenerate faces!)
    trim = math.radians(3.5)
    ang_start = ang_int + trim
    ang_end = 2.0 * math.pi - (ang_int + trim)

    n_arc = 36  # 37 stations along the crescent arc -> ~740 tris total

    # Precompute outer and inner 2D boundary points along the crescent spine
    pts_out_2d = []
    pts_in_2d = []
    for i in range(n_arc + 1):
        t = i / n_arc
        # Slight cosine clustering near the tips for crisp horn curvature
        t_ease = 0.5 - 0.5 * math.cos(math.pi * t)
        t_blend = 0.65 * t + 0.35 * t_ease
        ang = ang_start + (ang_end - ang_start) * t_blend

        ox = r_out * math.cos(ang)
        oy = r_out * math.sin(ang)

        # Corresponding point on inner cutout circle along the ray from (0, 0) through (ox, oy)?
        # Better: intersect line from (d_off, 0) or match angular progress smoothly along inner arc!
        # Inner arc intersection angle relative to inner center (d_off, 0):
        ang_in_int = math.atan2(y_int, x_int - d_off)
        # Inner arc runs from ang_in_int around pi to (2*pi - ang_in_int)
        # Match trim proportionally so inner and outer tips stay aligned!
        in_trim = trim * (r_out / r_in) * 0.92
        ang_in_s = ang_in_int + in_trim
        ang_in_e = 2.0 * math.pi - (ang_in_int + in_trim)
        ang_in = ang_in_s + (ang_in_e - ang_in_s) * t_blend

        ix = d_off + r_in * math.cos(ang_in)
        iy = r_in * math.sin(ang_in)

        # Rotate by tilt_rad in forehead tangent plane
        ro_u = ox * ct - oy * st
        ro_v = ox * st + oy * ct
        ri_u = ix * ct - iy * st
        ri_v = ix * st + iy * ct

        pts_out_2d.append((ro_u, ro_v))
        pts_in_2d.append((ri_u, ri_v))

    # Cross-section profile across ribbon width s in [-1..+1]:
    # (s_coord, base_height_m, is_tucked_back, ridge_factor)
    # Smooth pillowed beveled gold relief: proud +11.2mm at center spine, +2.4mm at crisp side bevel,
    # tucked -4.5mm cleanly inside forehead for 0 floating / 0 gap / 0 z-fighting!
    profile = [
        (-1.00, -0.0045, True,  0.00),  # 0: back outer (inside forehead)
        (-1.00, +0.0024, False, 0.20),  # 1: outer rim lip
        (-0.82, +0.0068, False, 0.55),  # 2: outer bevel shoulder
        (-0.44, +0.0100, False, 0.86),  # 3: outer dome
        ( 0.00, +0.0114, False, 1.00),  # 4: center spine crest
        (+0.44, +0.0100, False, 0.86),  # 5: inner dome
        (+0.82, +0.0068, False, 0.55),  # 6: inner bevel shoulder
        (+1.00, +0.0024, False, 0.20),  # 7: inner rim lip
        (+1.00, -0.0045, True,  0.00),  # 8: back inner (inside forehead)
        ( 0.00, -0.0045, True,  0.00),  # 9: back center (inside forehead)
    ]
    n_prof = len(profile)

    bm = bmesh.new()
    rings = []
    vert_ridge = {}

    for i in range(n_arc + 1):
        t = i / n_arc
        # Plump relief at belly, graceful taper toward delicate crescent horns
        taper = 0.56 + 0.44 * (math.sin(math.pi * t) ** 0.55)
        ou, ov = pts_out_2d[i]
        iu, iv = pts_in_2d[i]
        mu, mv = 0.5 * (ou + iu), 0.5 * (ov + iv)
        hu, hv = 0.5 * (iu - ou), 0.5 * (iv - ov)

        ring = []
        for p_idx, (s_val, h_base, is_back, r_fac) in enumerate(profile):
            u_pt = mu + s_val * hu
            v_pt = mv + s_val * hv
            surf_pt, surf_nrm = _project_onto_forehead(body_bvh, p0, n0, t_right, t_up, u_pt, v_pt)
            # Blend local surface normal slightly toward forehead center normal n0 for silky bevel shading
            n_eff = (surf_nrm * 0.80 + n0 * 0.20).normalized()
            h_eff = h_base if is_back else (h_base * taper)
            v = bm.verts.new(surf_pt + n_eff * h_eff)
            ring.append(v)
            vert_ridge[v] = r_fac * taper
        rings.append(ring)

    # Rounded horn tip poles (projected ~3.5 mm beyond each trimmed horn end)
    def make_tip_pole(idx_end, idx_prev):
        ou, ov = pts_out_2d[idx_end]
        iu, iv = pts_in_2d[idx_end]
        mu0, mv0 = 0.5 * (ou + iu), 0.5 * (ov + iv)
        pou, pov = pts_out_2d[idx_prev]
        piu, piv = pts_in_2d[idx_prev]
        mu1, mv1 = 0.5 * (pou + piu), 0.5 * (pov + piv)
        du, dv = mu0 - mu1, mv0 - mv1
        dlen = max(1e-6, math.hypot(du, dv))
        u_tip = mu0 + (du / dlen) * 0.0038
        v_tip = mv0 + (dv / dlen) * 0.0038
        surf_pt, surf_nrm = _project_onto_forehead(body_bvh, p0, n0, t_right, t_up, u_tip, v_tip)
        n_eff = (surf_nrm * 0.80 + n0 * 0.20).normalized()
        vt = bm.verts.new(surf_pt + n_eff * 0.0018)
        vert_ridge[vt] = 0.25
        return vt

    v_tip_start = make_tip_pole(0, 1)
    v_tip_end = make_tip_pole(n_arc, n_arc - 1)

    uv_layer = bm.loops.layers.uv.new("UVMap")

    # UV atlas zones inside U in [0.82, 0.99]:
    front_u0, front_u1 = 0.830, 0.935
    back_u0, back_u1 = 0.950, 0.988
    strip_v0, strip_v1 = 0.100, 0.900
    tip0_cen = (0.905, 0.048)
    tip1_cen = (0.905, 0.952)
    tip_r = 0.030

    # Quad strips along crescent arc
    for i in range(n_arc):
        tv0 = strip_v0 + (strip_v1 - strip_v0) * (i / n_arc)
        tv1 = strip_v0 + (strip_v1 - strip_v0) * ((i + 1) / n_arc)
        for p0_idx in range(n_prof):
            p1_idx = (p0_idx + 1) % n_prof
            v00 = rings[i][p0_idx]
            v01 = rings[i][p1_idx]
            v11 = rings[i + 1][p1_idx]
            v10 = rings[i + 1][p0_idx]
            f = bm.faces.new((v00, v01, v11, v10))
            f.smooth = True

            # Front sculpted strips: p0_idx in [1..6] (6 strips)
            if 1 <= p0_idx <= 6:
                q0 = (p0_idx - 1) / 6.0
                q1 = (p0_idx) / 6.0
                fu0 = front_u0 + (front_u1 - front_u0) * q0
                fu1 = front_u0 + (front_u1 - front_u0) * q1
            else:
                # Back & tucked side strips: p0_idx in [7, 8, 9, 0] (4 strips)
                b_order = {7: 0, 8: 1, 9: 2, 0: 3}[p0_idx]
                q0 = b_order / 4.0
                q1 = (b_order + 1) / 4.0
                fu0 = back_u0 + (back_u1 - back_u0) * q0
                fu1 = back_u0 + (back_u1 - back_u0) * q1

            uvs = [(fu0, tv0), (fu1, tv0), (fu1, tv1), (fu0, tv1)]
            for lp, uv_val in zip(f.loops, uvs):
                lp[uv_layer].uv = uv_val

    # Close both horn tips with clean triangle fans (10 tris each, zero n-gons!)
    for p0_idx in range(n_prof):
        p1_idx = (p0_idx + 1) % n_prof
        ang0 = 2.0 * math.pi * (p0_idx / n_prof)
        ang1 = 2.0 * math.pi * (p1_idx / n_prof)

        # Start tip cap
        f0 = bm.faces.new((v_tip_start, rings[0][p1_idx], rings[0][p0_idx]))
        f0.smooth = True
        uv0 = [
            tip0_cen,
            (tip0_cen[0] + tip_r * math.cos(ang1), tip0_cen[1] + tip_r * math.sin(ang1)),
            (tip0_cen[0] + tip_r * math.cos(ang0), tip0_cen[1] + tip_r * math.sin(ang0)),
        ]
        for lp, uv_val in zip(f0.loops, uv0):
            lp[uv_layer].uv = uv_val

        # End tip cap
        f1 = bm.faces.new((v_tip_end, rings[n_arc][p0_idx], rings[n_arc][p1_idx]))
        f1.smooth = True
        uv1 = [
            tip1_cen,
            (tip1_cen[0] + tip_r * math.cos(ang0), tip1_cen[1] + tip_r * math.sin(ang0)),
            (tip1_cen[0] + tip_r * math.cos(ang1), tip1_cen[1] + tip_r * math.sin(ang1)),
        ]
        for lp, uv_val in zip(f1.loops, uv1):
            lp[uv_layer].uv = uv_val

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Record per-vertex ridge factor before freeing bmesh
    idx_ridge = [0.0] * len(bm.verts)
    for v in bm.verts:
        idx_ridge[v.index] = vert_ridge.get(v, 0.5)

    me = bpy.data.meshes.new("CrescentMoon_Temp")
    bm.to_mesh(me)
    bm.free()

    # Color attributes matching unified schema
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_eye = me.color_attributes.new(name="EyeMask", type="FLOAT_COLOR", domain="CORNER")

    # Warm radiant metallic gold F0 (sRGB ~252, 212, 92)
    col_gold_base = srgb_to_linear("#F6C64A")[:3]
    col_gold_crest = srgb_to_linear("#FFE07A")[:3]

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vi = me.loops[li].vertex_index
            rf = idx_ridge[vi]
            c = tuple(col_gold_base[k] * (1.0 - 0.35 * rf) + col_gold_crest[k] * (0.35 * rf) for k in range(3))
            attr_base.data[li].color = (*c, 0.18)
            # PartMask.Alpha = 1.0 flags Crescent Moon prop
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            attr_eye.data[li].color = (0.0, 0.0, rf, 1.0)

    ob = bpy.data.objects.new("CrescentMoon_Temp", me)
    col.objects.link(ob)

    # 100% rigid weight to bone `Head`
    vg = ob.vertex_groups.new(name="Head")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    return ob


# =============================================================================
# PROCEDURAL HIGH-RES FLANK CONSTELLATION PATTERN MAP (Packed into Lookdev)
# =============================================================================
def _sdf_star5(px, py, cx, cy, r_outer, r_inner_ratio=0.43, rot_rad=0.0):
    """Vectorized exact signed distance field of a 5-point star centered at (cx, cy).
    Negative inside, positive outside.
    """
    dx = px - cx
    dy = py - cy
    c0, s0 = math.cos(-rot_rad), math.sin(-rot_rad)
    qx = dx * c0 - dy * s0
    qy = dx * s0 + dy * c0

    # Fold into one of 5 symmetric sectors (angle 2*pi/5 = 72 deg), then mirror across half-sector (36 deg)
    ang = np.arctan2(qx, qy)  # 0 points straight up (+Z)
    sec = 2.0 * math.pi / 5.0
    ang_mod = np.abs(((ang + 0.5 * sec) % sec) - 0.5 * sec)  # in [0, pi/5]
    rad = np.hypot(qx, qy)

    # Local point in the canonical half-sector: tip at (0, r_outer), valley at (r_in*sin(36), r_in*cos(36))
    lx = rad * np.sin(ang_mod)
    ly = rad * np.cos(ang_mod)

    r_in = r_outer * r_inner_ratio
    a_val = math.pi / 5.0  # 36 deg
    vx = r_in * math.sin(a_val)
    vy = r_in * math.cos(a_val)

    # Edge from tip P0=(0, r_outer) to valley P1=(vx, vy)
    ex = vx - 0.0
    ey = vy - r_outer
    elen2 = ex * ex + ey * ey
    t = np.clip(((lx - 0.0) * ex + (ly - r_outer) * ey) / elen2, 0.0, 1.0)
    cx_p = t * ex
    cy_p = r_outer + t * ey
    dist = np.hypot(lx - cx_p, ly - cy_p)

    # Sign via 2D cross product: outward normal points to (+(-ey), +ex) -> right of P0->P1?
    # P0=(0, R), P1=(vx, vy) with vx>0, vy<R => ex>0, ey<0.
    # Point (0,0) has (0 - 0)*ey - (0 - R)*ex = +R*ex > 0 -> INSIDE is cross > 0 -> sign = -1 when inside!
    cross = (lx - 0.0) * ey - (ly - r_outer) * ex
    return np.where(cross >= 0.0, -dist, dist)


def _sdf_segment(px, py, ax, ay, bx, by):
    """Vectorized unsigned distance to line segment AB."""
    abx = bx - ax
    aby = by - ay
    ab2 = abx * abx + aby * aby
    t = np.clip(((px - ax) * abx + (py - ay) * aby) / max(ab2, 1e-12), 0.0, 1.0)
    return np.hypot(px - (ax + t * abx), py - (ay + t * aby))


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def create_flank_constellation_image(res=2048):
    """Generate crisp 2048x2048 procedural constellation pattern in Object (Y, Z) flank space.

    Channels (Linear / Non-Color):
      R: Crisp core mask of 5-point stars + constellation lines (0..1)
      G: Soft luminous golden glow halo around stars & lines (0..1)
      B: Bright star centers / sparkle highlights (0..1)
      A: 1.0
    """
    # Grid of (Y, Z) coordinates matching Blender UV bottom-to-top image pixel layout
    ys = np.linspace(FLANK_Y_MIN, FLANK_Y_MAX, res, dtype=np.float32)
    zs = np.linspace(FLANK_Z_MIN, FLANK_Z_MAX, res, dtype=np.float32)
    Y, Z = np.meshgrid(ys, zs)  # shape (res, res): row=Z, col=Y

    core = np.zeros((res, res), dtype=np.float32)
    halo = np.zeros((res, res), dtype=np.float32)
    sparkle = np.zeros((res, res), dtype=np.float32)

    # Panel B Flank Constellation Composition (measured directly on NormalPig flank Y in [-0.02..0.38], Z in [0.35..0.68]):
    # Nudged slightly forward so the full dipper & hero stars shine vividly in BOTH Hero 3/4 and Side views!
    const_nodes = [
        (0.088, 0.542, 0.026, 0.10),   # N0: medium hero node (front-mid)
        (0.178, 0.566, 0.015, -0.18),  # N1: upper-mid vertex
        (0.240, 0.476, 0.014, 0.22),   # N2: lower-mid dip vertex
        (0.310, 0.486, 0.014, -0.12),  # N3: rear-lower vertex
        (0.328, 0.586, 0.013, 0.16),   # N4: rear-upper hook tip
    ]

    # Standalone accent 5-point stars framing the constellation (matching Panel B!)
    accent_stars = [
        (0.032, 0.432, 0.038, 0.08),   # Big hero 5-point star (lower-front flank)
        (0.120, 0.650, 0.018, -0.15),  # Upper-front star
        (0.262, 0.640, 0.025, 0.14),   # Upper-rear bright star
        (0.202, 0.380, 0.018, -0.08),  # Lower-mid star
    ]

    # 1. Constellation connecting lines (crisp thin luminous golden lines + soft aura)
    line_half_w = 0.0025
    aa = 0.0012
    for i in range(len(const_nodes) - 1):
        ay, az, _, _ = const_nodes[i]
        by, bz, _, _ = const_nodes[i + 1]
        d_seg = _sdf_segment(Y, Z, ay, az, by, bz)
        m_line = 1.0 - _smoothstep(line_half_w - aa, line_half_w + aa, d_seg)
        h_line = np.exp(-((d_seg / 0.0105) ** 2)) * 0.52
        core = np.maximum(core, m_line * 0.94)
        halo = np.maximum(halo, h_line)

    # 2. All 5-point stars (both constellation nodes and standalone framing stars)
    for sy, sz, rad, rot in const_nodes + accent_stars:
        sd = _sdf_star5(Y, Z, sy, sz, rad, r_inner_ratio=0.43, rot_rad=rot)
        m_star = 1.0 - _smoothstep(-0.0010, +0.0012, sd)
        # Radiant inner core for bright starlight center
        m_center = 1.0 - _smoothstep(-rad * 0.45, +0.0005, sd)
        # Soft luminous radial glow halo around each star
        d_rad = np.hypot(Y - sy, Z - sz)
        h_star = np.exp(-((d_rad / (rad * 1.40)) ** 2)) * 0.78
        core = np.maximum(core, m_star)
        sparkle = np.maximum(sparkle, m_center * 0.92)
        halo = np.maximum(halo, h_star)

    # 3. Tiny scattered starlight dots / 4-point sparkles around the constellation
    tiny_dots = [
        (0.010, 0.528, 0.0062),
        (0.062, 0.365, 0.0058),
        (0.140, 0.448, 0.0068),
        (0.170, 0.625, 0.0054),
        (0.224, 0.546, 0.0052),
        (0.295, 0.396, 0.0064),
        (0.064, 0.606, 0.0058),
        (0.354, 0.528, 0.0056),
        (0.112, 0.394, 0.0050),
        (0.318, 0.648, 0.0054),
    ]
    for dy, dz, dr in tiny_dots:
        d = np.hypot(Y - dy, Z - dz)
        m_dot = 1.0 - _smoothstep(dr * 0.55, dr * 1.15, d)
        h_dot = np.exp(-((d / (dr * 2.4)) ** 2)) * 0.45
        core = np.maximum(core, m_dot * 0.95)
        sparkle = np.maximum(sparkle, m_dot)
        halo = np.maximum(halo, h_dot)

    rgba = np.ones((res, res, 4), dtype=np.float32)
    rgba[..., 0] = np.clip(core, 0.0, 1.0)
    rgba[..., 1] = np.clip(halo, 0.0, 1.0)
    rgba[..., 2] = np.clip(sparkle, 0.0, 1.0)
    rgba[..., 3] = 1.0

    img_name = "T_StarlightAstroPig_FlankConstellationMask"
    old = bpy.data.images.get(img_name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(img_name, res, res, alpha=False, is_data=True)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    img.use_fake_user = True
    return img


# =============================================================================
# LOOKDEV MATERIAL: M_StarlightAstroPig_Lookdev
# =============================================================================
def _mix_rgba(nodes, links, fac_sock, col_a, col_b, loc):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.clamp_factor = True
    m.location = loc
    if isinstance(fac_sock, (int, float)):
        m.inputs["Factor"].default_value = float(fac_sock)
    else:
        links.new(fac_sock, m.inputs["Factor"])
    if isinstance(col_a, tuple):
        m.inputs["A"].default_value = col_a
    else:
        links.new(col_a, m.inputs["A"])
    if isinstance(col_b, tuple):
        m.inputs["B"].default_value = col_b
    else:
        links.new(col_b, m.inputs["B"])
    return m.outputs["Result"]


def _mix_float(nodes, links, fac_sock, a_val, b_val, loc):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    m.clamp_factor = True
    m.location = loc
    if isinstance(fac_sock, (int, float)):
        m.inputs["Factor"].default_value = float(fac_sock)
    else:
        links.new(fac_sock, m.inputs["Factor"])
    if isinstance(a_val, (int, float)):
        m.inputs["A"].default_value = float(a_val)
    else:
        links.new(a_val, m.inputs["A"])
    if isinstance(b_val, (int, float)):
        m.inputs["B"].default_value = float(b_val)
    else:
        links.new(b_val, m.inputs["B"])
    return m.outputs["Result"]


def _math(nodes, links, op, a, b, loc, clamp=True):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            links.new(b, n.inputs[1])
    return n.outputs["Value"]


def build_starlight_astro_lookdev_material(constellation_img):
    """Build procedural PBR Lookdev material for Starlight Astro Pig (P016).

    Drives Base Color, Metallic, and Roughness cleanly so Cycles bake captures all 5 maps:
      - Base Color: Midnight-indigo satin coat + soft cosmic slate highlights + metallic gold
        ear tips + 3D golden crescent moon + luminous starlight-gold flank constellations
      - Metallic:   0.95 on gold ear tips, 0.92 on 3D crescent moon, 0.72 on flank stars/lines,
        0.00 on coat/snout/hooves/eyes
      - Roughness:  0.50-0.56 coat, 0.14 hooves, 0.07 eyes, 0.20 gold ear tips, 0.18 crescent & stars
    """
    mat_name = "M_StarlightAstroPig_Lookdev"
    old = bpy.data.materials.get(mat_name)
    if old is not None:
        bpy.data.materials.remove(old)

    mat = bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (2600, 100)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (2240, 100)
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Color Attributes & Object Coords
    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1600, 600)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1600, 320)

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1600, 40)

    attr_eye = nodes.new("ShaderNodeAttribute")
    attr_eye.attribute_name = "EyeMask"
    attr_eye.location = (-1600, -240)

    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1360, 320)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1360, 40)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1600, -560)

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1360, -560)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = _math(nodes, links, "ABSOLUTE", sep_xyz.outputs["X"], None, (-1140, -480), clamp=False)

    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-940, -560)
    links.new(abs_x, comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    col_cur = attr_base.outputs["Color"]

    # --- 1. Subtle Cosmic Slate-Blue Shading on Cheeks, Upper Head & Belly (so dark coat pops in Roblox!) ---
    # Soft lighter indigo-slate on cheeks (|x| ~ 0.16, y ~ -0.45, z ~ 0.56)
    sub_chk = nodes.new("ShaderNodeVectorMath")
    sub_chk.operation = "SUBTRACT"
    sub_chk.inputs[1].default_value = (0.165, -0.460, 0.565)
    sub_chk.location = (-720, 260)
    links.new(comb_sym.outputs["Vector"], sub_chk.inputs[0])

    mul_chk = nodes.new("ShaderNodeVectorMath")
    mul_chk.operation = "MULTIPLY"
    mul_chk.inputs[1].default_value = (1.0 / 0.125, 1.0 / 0.110, 1.0 / 0.095)
    mul_chk.location = (-520, 260)
    links.new(sub_chk.outputs["Vector"], mul_chk.inputs[0])

    len_chk = nodes.new("ShaderNodeVectorMath")
    len_chk.operation = "LENGTH"
    len_chk.location = (-320, 260)
    links.new(mul_chk.outputs["Vector"], len_chk.inputs[0])

    mr_chk = nodes.new("ShaderNodeMapRange")
    mr_chk.interpolation_type = "SMOOTHSTEP"
    mr_chk.clamp = True
    mr_chk.inputs["From Min"].default_value = 0.0
    mr_chk.inputs["From Max"].default_value = 1.0
    mr_chk.inputs["To Min"].default_value = 0.55
    mr_chk.inputs["To Max"].default_value = 0.0
    mr_chk.location = (-120, 260)
    links.new(len_chk.outputs["Value"], mr_chk.inputs["Value"])

    chk_fac = _math(nodes, links, "MULTIPLY", mr_chk.outputs["Result"], sep_isl.outputs["Red"], (100, 260))
    col_cur = _mix_rgba(nodes, links, chk_fac, col_cur, srgb_to_linear("#2A346A"), (340, 560))

    # Subtle lighter cosmic slate-indigo gradient on upper face/forehead & soft belly
    mr_belly_z = nodes.new("ShaderNodeMapRange")
    mr_belly_z.interpolation_type = "SMOOTHSTEP"
    mr_belly_z.clamp = True
    mr_belly_z.inputs["From Min"].default_value = 0.24
    mr_belly_z.inputs["From Max"].default_value = 0.44
    mr_belly_z.inputs["To Min"].default_value = 0.32
    mr_belly_z.inputs["To Max"].default_value = 0.0
    mr_belly_z.location = (-120, 60)
    links.new(sep_xyz.outputs["Z"], mr_belly_z.inputs["Value"])

    belly_fac = _math(nodes, links, "MULTIPLY", mr_belly_z.outputs["Result"], sep_isl.outputs["Red"], (100, 60))
    col_cur = _mix_rgba(nodes, links, belly_fac, col_cur, srgb_to_linear("#263063"), (560, 540))

    # Soft lighter crown/brow sheen so the golden crescent pops against rich midnight-indigo
    sub_brow = nodes.new("ShaderNodeVectorMath")
    sub_brow.operation = "SUBTRACT"
    sub_brow.inputs[1].default_value = (0.0, -0.46, 0.80)
    sub_brow.location = (-720, -140)
    links.new(comb_sym.outputs["Vector"], sub_brow.inputs[0])

    mul_brow = nodes.new("ShaderNodeVectorMath")
    mul_brow.operation = "MULTIPLY"
    mul_brow.inputs[1].default_value = (1.0 / 0.24, 1.0 / 0.24, 1.0 / 0.20)
    mul_brow.location = (-520, -140)
    links.new(sub_brow.outputs["Vector"], mul_brow.inputs[0])

    len_brow = nodes.new("ShaderNodeVectorMath")
    len_brow.operation = "LENGTH"
    len_brow.location = (-320, -140)
    links.new(mul_brow.outputs["Vector"], len_brow.inputs[0])

    mr_brow = nodes.new("ShaderNodeMapRange")
    mr_brow.interpolation_type = "SMOOTHSTEP"
    mr_brow.clamp = True
    mr_brow.inputs["From Min"].default_value = 0.0
    mr_brow.inputs["From Max"].default_value = 1.0
    mr_brow.inputs["To Min"].default_value = 0.36
    mr_brow.inputs["To Max"].default_value = 0.0
    mr_brow.location = (-120, -140)
    links.new(len_brow.outputs["Value"], mr_brow.inputs["Value"])

    brow_fac = _math(nodes, links, "MULTIPLY", mr_brow.outputs["Result"], sep_isl.outputs["Red"], (100, -140))
    col_cur = _mix_rgba(nodes, links, brow_fac, col_cur, srgb_to_linear("#293368"), (780, 520))

    # Snout subtle front highlight & deeper rim
    mr_snout_y = nodes.new("ShaderNodeMapRange")
    mr_snout_y.interpolation_type = "SMOOTHSTEP"
    mr_snout_y.clamp = True
    mr_snout_y.inputs["From Min"].default_value = -0.642
    mr_snout_y.inputs["From Max"].default_value = -0.535
    mr_snout_y.inputs["To Min"].default_value = 0.0
    mr_snout_y.inputs["To Max"].default_value = 0.45
    mr_snout_y.location = (-120, -340)
    links.new(sep_xyz.outputs["Y"], mr_snout_y.inputs["Value"])

    snout_rim = _math(nodes, links, "MULTIPLY", mr_snout_y.outputs["Result"], sep_mask.outputs["Green"], (100, -340))
    col_cur = _mix_rgba(nodes, links, snout_rim, col_cur, srgb_to_linear("#1A2146"), (1000, 500))

    # --- 2. METALLIC GOLD EAR TIPS (Inner ear scoops + outer ear tips, crisp clean dip!) ---
    # Ears mask = IslandMask.Green (+X ear) + IslandMask.Blue (-X ear)
    ears_any = _math(nodes, links, "MAXIMUM", sep_isl.outputs["Green"], sep_isl.outputs["Blue"], (-720, -680))

    # Dip scalar along the ear tip direction (outward +|X|, forward -Y, upward +Z):
    # Sleek forward-biased dip so back of ear retains rich midnight-navy while outer tip & inner scoop gleam gold!
    dx_ear = _math(nodes, links, "SUBTRACT", abs_x, 0.258, (-720, -860), clamp=False)
    tx_ear = _math(nodes, links, "MULTIPLY", dx_ear, 0.95, (-540, -860), clamp=False)

    dy_ear = _math(nodes, links, "SUBTRACT", -0.295, sep_xyz.outputs["Y"], (-720, -1000), clamp=False)
    ty_ear = _math(nodes, links, "MULTIPLY", dy_ear, 1.25, (-540, -1000), clamp=False)

    dz_ear = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Z"], 0.896, (-720, -1140), clamp=False)
    tz_ear = _math(nodes, links, "MULTIPLY", dz_ear, 1.15, (-540, -1140), clamp=False)

    sum_xy = _math(nodes, links, "ADD", tx_ear, ty_ear, (-360, -920), clamp=False)
    s_tip = _math(nodes, links, "ADD", sum_xy, tz_ear, (-180, -980), clamp=False)

    # Outer ear tip crisp transition (sleek gold-dipped edge matching Panel B)
    mr_ear_outer = nodes.new("ShaderNodeMapRange")
    mr_ear_outer.interpolation_type = "SMOOTHSTEP"
    mr_ear_outer.clamp = True
    mr_ear_outer.inputs["From Min"].default_value = 0.048
    mr_ear_outer.inputs["From Max"].default_value = 0.082
    mr_ear_outer.inputs["To Min"].default_value = 0.0
    mr_ear_outer.inputs["To Max"].default_value = 1.0
    mr_ear_outer.location = (20, -920)
    links.new(s_tip, mr_ear_outer.inputs["Value"])

    # Inner ear scoop gold plating: gleams across upper/outer inner hollow while deep base stays dark navy!
    mr_ear_inner = nodes.new("ShaderNodeMapRange")
    mr_ear_inner.interpolation_type = "SMOOTHSTEP"
    mr_ear_inner.clamp = True
    mr_ear_inner.inputs["From Min"].default_value = -0.020
    mr_ear_inner.inputs["From Max"].default_value = 0.018
    mr_ear_inner.inputs["To Min"].default_value = 0.0
    mr_ear_inner.inputs["To Max"].default_value = 1.0
    mr_ear_inner.location = (20, -1160)
    links.new(s_tip, mr_ear_inner.inputs["Value"])

    ear_inner_gold = _math(nodes, links, "MULTIPLY", mr_ear_inner.outputs["Result"], sep_mask.outputs["Blue"], (240, -1120))
    ear_gold_raw = _math(nodes, links, "MAXIMUM", mr_ear_outer.outputs["Result"], ear_inner_gold, (440, -1000))
    ear_gold_mask = _math(nodes, links, "MULTIPLY", ear_gold_raw, ears_any, (640, -960))

    col_gold_ear = srgb_to_linear("#FAD05A")
    col_cur = _mix_rgba(nodes, links, ear_gold_mask, col_cur, col_gold_ear, (1240, 480))

    # --- 3. GLOWING GOLDEN CONSTELLATION PATTERN ON BOTH FLANKS (Left +X & Right -X) ---
    # Map Object (Y, Z) into [0, 1]^2 for sampling T_StarlightAstroPig_FlankConstellationMask
    mr_u = nodes.new("ShaderNodeMapRange")
    mr_u.clamp = False
    mr_u.inputs["From Min"].default_value = FLANK_Y_MIN
    mr_u.inputs["From Max"].default_value = FLANK_Y_MAX
    mr_u.inputs["To Min"].default_value = 0.0
    mr_u.inputs["To Max"].default_value = 1.0
    mr_u.location = (-720, -1420)
    links.new(sep_xyz.outputs["Y"], mr_u.inputs["Value"])

    mr_v = nodes.new("ShaderNodeMapRange")
    mr_v.clamp = False
    mr_v.inputs["From Min"].default_value = FLANK_Z_MIN
    mr_v.inputs["From Max"].default_value = FLANK_Z_MAX
    mr_v.inputs["To Min"].default_value = 0.0
    mr_v.inputs["To Max"].default_value = 1.0
    mr_v.location = (-720, -1660)
    links.new(sep_xyz.outputs["Z"], mr_v.inputs["Value"])

    comb_flank_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_flank_uv.location = (-500, -1520)
    links.new(mr_u.outputs["Result"], comb_flank_uv.inputs["X"])
    links.new(mr_v.outputs["Result"], comb_flank_uv.inputs["Y"])

    tex_const = nodes.new("ShaderNodeTexImage")
    tex_const.image = constellation_img
    tex_const.extension = "CLIP"
    tex_const.interpolation = "Linear"
    tex_const.location = (-280, -1520)
    links.new(comb_flank_uv.outputs["Vector"], tex_const.inputs["Vector"])

    sep_const = nodes.new("ShaderNodeSeparateColor")
    sep_const.location = (0, -1520)
    links.new(tex_const.outputs["Color"], sep_const.inputs["Color"])

    # Side flank gate: strictly body (IslandMask.Red) AND side flank (|X| > 0.175 -> 0.235)
    mr_flank_x = nodes.new("ShaderNodeMapRange")
    mr_flank_x.interpolation_type = "SMOOTHSTEP"
    mr_flank_x.clamp = True
    mr_flank_x.inputs["From Min"].default_value = 0.175
    mr_flank_x.inputs["From Max"].default_value = 0.235
    mr_flank_x.inputs["To Min"].default_value = 0.0
    mr_flank_x.inputs["To Max"].default_value = 1.0
    mr_flank_x.location = (0, -1760)
    links.new(abs_x, mr_flank_x.inputs["Value"])

    flank_gate = _math(nodes, links, "MULTIPLY", mr_flank_x.outputs["Result"], sep_isl.outputs["Red"], (220, -1700))

    const_core = _math(nodes, links, "MULTIPLY", sep_const.outputs["Red"], flank_gate, (440, -1440))
    const_halo = _math(nodes, links, "MULTIPLY", sep_const.outputs["Green"], flank_gate, (440, -1620))
    const_spark = _math(nodes, links, "MULTIPLY", sep_const.outputs["Blue"], flank_gate, (440, -1800))

    # First apply soft warm golden glow halo onto the surrounding midnight-indigo coat
    halo_strength = _math(nodes, links, "MULTIPLY", const_halo, 0.44, (660, -1620))
    col_cur = _mix_rgba(nodes, links, halo_strength, col_cur, srgb_to_linear("#D6A038"), (1480, 440))

    # Next apply crisp luminous bright starlight-gold stars & constellation lines
    col_cur = _mix_rgba(nodes, links, const_core, col_cur, srgb_to_linear("#FFDA5E"), (1720, 400))

    # Brightest warm starlight-yellow star centers so stars pop vividly in Cycles AND Roblox ViewportFrame!
    spark_fac = _math(nodes, links, "MULTIPLY", const_spark, 0.88, (660, -1800))
    col_cur = _mix_rgba(nodes, links, spark_fac, col_cur, srgb_to_linear("#FFF6C4"), (1960, 360))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # --- 4. METALLIC CHANNEL (Baked via Cycles Emission Signal Override!) ---
    #   - Gold Ear Tips:            0.95
    #   - 3D Golden Crescent Moon:  0.92 (PartMask.Alpha)
    #   - Flank Stars & Lines:      0.72 (const_core)
    #   - Coat / Snout / Hooves / Eyes: 0.00
    met_ear = _math(nodes, links, "MULTIPLY", ear_gold_mask, 0.95, (1120, -860))
    met_cres = _math(nodes, links, "MULTIPLY", attr_mask.outputs["Alpha"], 0.92, (1120, -1040))
    met_const = _math(nodes, links, "MULTIPLY", const_core, 0.72, (1120, -1220))

    met_01 = _math(nodes, links, "MAXIMUM", met_ear, met_cres, (1360, -940))
    met_final = _math(nodes, links, "MAXIMUM", met_01, met_const, (1580, -1020))
    links.new(met_final, bsdf.inputs["Metallic"])

    # --- 5. ROUGHNESS CHANNEL (with subtle organic micro-variation on satin coat) ---
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 34.0
    noise_r.inputs["Detail"].default_value = 4.0
    noise_r.location = (1020, -340)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    map_nr = nodes.new("ShaderNodeMapRange")
    map_nr.clamp = True
    map_nr.inputs["From Min"].default_value = 0.25
    map_nr.inputs["From Max"].default_value = 0.75
    map_nr.inputs["To Min"].default_value = -0.028
    map_nr.inputs["To Max"].default_value = +0.028
    map_nr.location = (1220, -340)
    links.new(noise_r.outputs["Fac"], map_nr.inputs["Value"])

    mul_nr = _math(nodes, links, "MULTIPLY", map_nr.outputs["Result"], sep_mask.outputs["Red"], (1420, -340))
    r_base_var = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], mul_nr, (1620, -340))

    # Override roughness on gold ear tips -> 0.20, flank stars/lines -> 0.18, crescent moon -> 0.18
    r_with_ear = _mix_float(nodes, links, ear_gold_mask, r_base_var, 0.20, (1820, -340))
    r_with_const = _mix_float(nodes, links, const_core, r_with_ear, 0.18, (1980, -340))
    r_final = _mix_float(nodes, links, attr_mask.outputs["Alpha"], r_with_const, 0.18, (2120, -340))
    links.new(r_final, bsdf.inputs["Roughness"])

    return mat


# =============================================================================
# ANIMATED POSE CLEARANCE CHECK (Idle, Walk, HappyHop)
# =============================================================================
def check_crescent_clearance(ob, arm, body_vert_indices, crescent_vert_indices, crescent_front_indices):
    """Verify across Idle, Walk, HappyHop that:
      1. 0 body vertices poke through the front of the crescent moon (0 clipping).
      2. Crescent moon moves in exact rigid lockstep with forehead (zero gap / zero drift).
    """
    sc = bpy.context.scene
    ad = arm.animation_data
    prev_pose = arm.data.pose_position
    prev_act = ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    prev_frame = sc.frame_current

    # Measure REST pose reference distances from crescent front verts to body surface
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    def build_body_bvh_from_mesh(mesh_data):
        bm = bmesh.new()
        bm.from_mesh(mesh_data)
        bm.verts.ensure_lookup_table()
        bset = set(body_vert_indices)
        drop = [f for f in bm.faces if not all(v.index in bset for v in f.verts)]
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.normal_update()
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        return bvh

    rest_bvh = build_body_bvh_from_mesh(ob.data)
    rest_signed = {}
    for vi in crescent_front_indices:
        p = ob.data.vertices[vi].co
        loc, nrm, _, _ = rest_bvh.find_nearest(p)
        rest_signed[vi] = (p - loc).dot(nrm)

    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    clips = [
        ("Idle", [1, 15, 30, 45, 60]),
        ("Walk", [1, 8, 16, 24, 32]),
        ("HappyHop", [1, 10, 20, 30, 40]),
    ]
    report = {}
    total_clipping = 0
    max_global_drift = 0.0

    try:
        for act_name, frames in clips:
            act = bpy.data.actions.get(act_name)
            if act is None:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]

            clip_worst_clip = 0
            clip_min_proud = 999.0
            clip_max_drift = 0.0

            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    ebvh = build_body_bvh_from_mesh(eme)
                    frame_clips = 0
                    for vi in crescent_front_indices:
                        p = eme.vertices[vi].co
                        loc, nrm, _, _ = ebvh.find_nearest(p)
                        sd = (p - loc).dot(nrm)
                        if sd < clip_min_proud:
                            clip_min_proud = sd
                        if sd <= 0.0:
                            frame_clips += 1
                        drift = abs(sd - rest_signed[vi])
                        if drift > clip_max_drift:
                            clip_max_drift = drift
                    if frame_clips > clip_worst_clip:
                        clip_worst_clip = frame_clips
                finally:
                    eo.to_mesh_clear()

            total_clipping += clip_worst_clip
            if clip_max_drift > max_global_drift:
                max_global_drift = clip_max_drift
            report[act_name] = {
                "clipping_verts": clip_worst_clip,
                "min_front_clearance_mm": round(clip_min_proud * 1000.0, 3),
                "max_drift_from_rest_mm": round(clip_max_drift * 1000.0, 4),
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

    return {
        "total_clipping_verts": total_clipping,
        "max_drift_mm": round(max_global_drift * 1000.0, 4),
        "clips": report,
    }


# =============================================================================
# MAIN BUILD PIPELINE
# =============================================================================
def build_starlight_astro_pig(check_clearance=False):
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
        pig_col.name = "StarlightAstroPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "StarlightAstroPig_Mesh"
    ob.data.name = "StarlightAstroPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "StarlightAstroPig_Armature"
    arm.data.name = "StarlightAstroPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "StarlightAstroPig")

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

    # 1. Classify base body islands, remap base pig UVs to [0.01, 0.80] x [0.01, 0.99], paint color attributes
    parts = classify_islands(ob)
    body_vert_indices = sorted(parts["body"]["verts"])
    body_bvh = build_body_only_bvh(ob, parts["body"]["verts"])

    remap_body_uvs(ob, u_min=0.01, u_max=0.80, v_min=0.01, v_max=0.99)
    paint_body_color_attributes(ob, parts)

    # 2. Build 3D Sculpted Golden Crescent Moon prop (UVs in [0.82, 0.99], 100% Head weight)
    crescent_ob = create_crescent_moon_object(pig_col, body_bvh)

    prop_tris = {
        "base": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "crescent_moon": sum(len(p.vertices) - 2 for p in crescent_ob.data.polygons),
    }

    # Track vertex offset before join so we can identify crescent front verts for pose clearance check
    base_vert_count = len(ob.data.vertices)
    # Identify crescent front-relief vertices (those with EyeMask.Blue > 0.15 -> proud front faces)
    cres_eye_attr = crescent_ob.data.color_attributes["EyeMask"]
    cres_front_local = set()
    for poly in crescent_ob.data.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            if cres_eye_attr.data[li].color[2] > 0.15:
                cres_front_local.add(crescent_ob.data.loops[li].vertex_index)

    # 3. Join Crescent Moon cleanly into StarlightAstroPig_Mesh
    base_uv_name = ob.data.uv_layers.active.name
    crescent_ob.data.uv_layers.active.name = base_uv_name
    crescent_ob.matrix_world.identity()

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    crescent_ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(
        object=ob,
        active_object=ob,
        selected_objects=[ob, crescent_ob],
        selected_editable_objects=[ob, crescent_ob],
    ):
        r = bpy.ops.object.join()
        if r != {"FINISHED"}:
            raise RuntimeError(f"Failed to join StarlightAstroPig crescent moon prop: {r}")

    # Enforce <= 4 influences & normalize across unified mesh
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=0.0005)

    # 4. Generate procedural 2K flank constellation mask & build Lookdev Material
    const_img = create_flank_constellation_image(res=2048)
    mat = build_starlight_astro_lookdev_material(const_img)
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

    clearance_res = None
    if check_clearance:
        crescent_verts = list(range(base_vert_count, len(ob.data.vertices)))
        crescent_front = sorted(base_vert_count + vi for vi in cres_front_local)
        clearance_res = check_crescent_clearance(ob, arm, body_vert_indices, crescent_verts, crescent_front)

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
        "clearance_check": clearance_res,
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

    sc.cycles.samples = 48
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
    sc.view_settings.exposure = 0.20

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

    add_area("Key", (+1.9, -2.3, 2.4), (0, 0, 0.55), 240, 2.0, (1.0, 0.985, 0.97))
    add_area("Fill", (-2.4, -1.7, 1.4), (0, 0, 0.52), 120, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.5, +2.6, 2.2), (0, 0, 0.55), 160, 2.0, (1.0, 0.98, 0.96))

    cam_data = bpy.data.cameras.new("_PreviewCam")
    cam_data.lens = 58.0
    cam = bpy.data.objects.new("_PreviewCam", cam_data)
    lcol.objects.link(cam)
    sc.camera = cam

    target = Vector((0.0, 0.0, 0.54))
    views = [
        ("hero34", Vector((+1.55, -1.55, 0.85))),
        ("front",  Vector((0.0, -2.25, 0.62))),
        ("left",   Vector((+2.25, 0.0, 0.56))),
        ("right",  Vector((-2.25, 0.0, 0.56))),
        ("top",    Vector((0.0, -0.02, 2.65))),
        ("back",   Vector((0.0, +2.25, 0.68))),
    ]

    tiles = []
    out_path = os.path.abspath(out_path)
    tmp_dir = os.path.dirname(out_path)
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
    p = argparse.ArgumentParser(description="Build Starlight Astro Pig (P016)")
    p.add_argument("--preview-render", default=None, help="Optional 6-view Cycles preview PNG path")
    p.add_argument("--check-clearance", action="store_true", help="Check crescent moon clearance across Idle/Walk/HappyHop")
    args = p.parse_args(argv)

    ob, arm = build_starlight_astro_pig(check_clearance=args.check_clearance)
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
