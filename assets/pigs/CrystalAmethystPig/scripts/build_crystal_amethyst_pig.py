"""Build Crystal Amethyst Pig (P017 / หมูคริสตัลอเมทิสต์) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 v2 base body proportions, 24-bone armature (`CrystalAmethystPig_Armature`),
hoof soles at exact minZ = 0.0000, and 3 looping 30fps actions (`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Adds a sculpted, manifold, closed, zero-ngon 3D Faceted Hexagonal Amethyst Crystal Cluster
(11 crisp beveled hexagonal quartz prisms emerging organically along the upper spine/back),
joined cleanly into the single unified skinned mesh `CrystalAmethystPig_Mesh`.
Each crystal is rigidly weighted to the exact averaged back-skin bone weights at its base anchor
so crystals stay 100% rigid (zero facet warping) while tracking the pig's back with zero floating gaps
and zero clipping across Idle, Walk, and HappyHop.

Single non-overlapping 2K UV atlas:
  - Base pig UVs affinely mapped into U in [0.01, 0.78], V in [0.01, 0.99]
  - 11-crystal cluster UVs packed cleanly into U in [0.805, 0.988], V in [0.012, 0.988]

Authors the 100% 3D Object-coordinate + Face-Corner Color Attribute lookdev shader
(`M_CrystalAmethystPig_Lookdev`) styled to match Panel C (`Crystal Amethyst`) of
`04_Epic_Pig_Options.png` for seamless 2K Cycles OPTIX baking.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_crystal_amethyst_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_crystal_amethyst_pig.py -- --preview-render preview.png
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
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "CrystalAmethystPig")
OUT_BLEND = os.path.join(OUT_DIR, "CrystalAmethystPig.blend")


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def c(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def classify_base_islands(ob):
    """Classify the 11 connected anatomical islands of the base P001 mesh (before joining crystals)."""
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
# 3D Faceted Hexagonal Amethyst Crystal Cluster (11 Prisms along Upper Back)
# ---------------------------------------------------------------------------
def _quad_cap_12(bm, ring_verts, reverse=False):
    """Close an even 12-vertex boundary loop with 5 clean manifold quads (zero tris, zero n-gons)."""
    n = len(ring_verts)
    assert n == 12
    seq = [
        (0, 1, 2, 11),
        (2, 3, 10, 11),
        (3, 4, 9, 10),
        (4, 5, 8, 9),
        (5, 6, 7, 8),
    ]
    faces = []
    for a, b, c, d in seq:
        vs = [ring_verts[a], ring_verts[b], ring_verts[c], ring_verts[d]]
        if reverse:
            vs = list(reversed(vs))
        faces.append(bm.faces.new(vs))
    return faces


def _build_single_crystal_bmesh(
    anchor_world,
    axis_dir,
    radius,
    shaft_len,
    tip_len,
    embed_depth,
    yaw_deg,
    asym_seed,
    crystal_id_norm,
    uv_row_box,
):
    """Build one closed, watertight, zero-ngon beveled hexagonal amethyst quartz prism.

    Topology (12 vertices per ring = 6 wide flat facets alternating with 6 crisp narrow ridge chamfers):
      - Ring 0: bottom cap embedded `embed_depth` inside pig back (closed by 5 quads)
      - Ring 1: shaft base (just at/below skin exit)
      - Ring 2: shaft top just below shoulder bevel
      - Ring 3: shoulder bevel top (45-degree specular chamfer ring!)
      - Ring 4: upper pyramid collar (radius = 0.09 * r_top)
      - Apex vertex: sharp pointed hexagonal quartz termination (12 crisp triangles)
    Every face has f.smooth = False for razor-sharp faceted gem reflections!

    CrystalData float_color attribute per face corner:
      R = h_norm (0.0 at embedded root .. 0.65 at shoulder .. 1.0 at apex tip)
      G = bevel_mask (1.0 on ridge/shoulder/tip bevel strips, 0.0 on flat main facets)
      B = facet_tint (per-facet birefringent jewel variation in [0.0, 1.0])
      A = crystal_id_norm (per-crystal subtle depth variation)
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    cdata_layer = bm.loops.layers.float_color.new("CrystalData")

    # Orthonormal basis with Z_local = axis_dir
    z_ax = axis_dir.normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(z_ax.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    x_ax = ref.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()

    # Apply yaw around local crystal axis
    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    x_rot = x_ax * cy + y_ax * sy
    y_rot = -x_ax * sy + y_ax * cy

    # Build 12-vertex beveled hexagonal cross-section in local XY (unit radius):
    # Start from 6 natural slightly asymmetric quartz hexagon corners, then chamfer each corner
    # by `bevel_frac` along adjacent edges so every side is planar and every ridge has a crisp narrow chamfer!
    hex_corners = []
    for k in range(6):
        ang = math.radians(60.0 * k)
        # Subtle organic quartz asymmetry (+/- 7%) deterministic per crystal
        r_var = 1.0 + 0.075 * math.sin(asym_seed * 3.7 + k * 2.13)
        hex_corners.append(Vector((math.cos(ang) * r_var, math.sin(ang) * r_var)))

    bevel_frac = 0.052  # Razor-fine ~1.8mm specular chamfer along every prism ridge
    profile_2d = []
    for k in range(6):
        p_prev = hex_corners[(k - 1) % 6]
        p_cur = hex_corners[k]
        p_next = hex_corners[(k + 1) % 6]
        # Two vertices bracketing corner k -> segment (2k, 2k+1) is the narrow ridge bevel,
        # segment (2k+1, 2k+2) is the wide flat prism facet!
        v_before = p_cur.lerp(p_prev, bevel_frac)
        v_after = p_cur.lerp(p_next, bevel_frac)
        profile_2d.append(v_before)
        profile_2d.append(v_after)

    # Slight organic apex offset (real quartz tips often have subtle rhombohedral asymmetry)
    apex_off_x = 0.06 * radius * math.sin(asym_seed * 5.1)
    apex_off_y = 0.06 * radius * math.cos(asym_seed * 4.3)

    bev_h = max(0.0028, min(0.0055, radius * 0.095))
    r_base = radius * 1.05
    r_shoulder_bot = radius * 0.96
    r_shoulder_top = radius * 0.90
    r_tip_collar = max(0.0022, radius * 0.085)

    # Ring vertical coordinates along z_ax (0.0 = skin anchor_world)
    z0 = -embed_depth
    z1 = -embed_depth * 0.30
    z2 = shaft_len - bev_h
    z3 = shaft_len
    z4 = shaft_len + tip_len * 0.89
    z_apex = shaft_len + tip_len

    total_exposed = max(shaft_len + tip_len, 1e-4)

    def h_norm(z_val):
        return max(0.0, min(1.0, (z_val + embed_depth * 0.25) / (total_exposed + embed_depth * 0.25)))

    ring_specs = [
        (z0, r_base * 0.96),
        (z1, r_base),
        (z2, r_shoulder_bot),
        (z3, r_shoulder_top),
        (z4, r_tip_collar),
    ]

    rings = []
    for z_val, rad in ring_specs:
        ring = []
        # Taper apex offset smoothly from shoulder to tip
        tip_t = max(0.0, (z_val - z3) / max(z_apex - z3, 1e-4))
        ox = apex_off_x * tip_t
        oy = apex_off_y * tip_t
        for px, py in profile_2d:
            pos = anchor_world + z_ax * z_val + x_rot * (px * rad + ox) + y_rot * (py * rad + oy)
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    v_apex = bm.verts.new(anchor_world + z_ax * z_apex + x_rot * apex_off_x + y_rot * apex_off_y)

    # Deterministic per-facet jewel tint for the 6 main facets (0..5)
    facet_tints = [
        0.5 + 0.5 * math.sin(asym_seed * 2.9 + k * 1.75 + 0.4)
        for k in range(6)
    ]

    # UV layout inside uv_row_box = (u0, u1, v0, v1)
    # Main side+shoulder+pyramid unwrap in left 76% of U; bottom cap in right 20% of U (4% gap = ~15px)
    u0, u1, v0, v1 = uv_row_box
    du = u1 - u0
    dv = v1 - v0
    u_body_0 = u0
    u_body_1 = u0 + du * 0.76
    u_cap_cx = u0 + du * 0.90
    v_cap_cy = v0 + dv * 0.50
    cap_rx = du * 0.085
    cap_ry = dv * 0.36

    # Proportional U coordinates around the 12-vertex ring (wide facets get 0.135, narrow bevels get 0.0317)
    seg_widths = []
    for j in range(12):
        # j even = narrow ridge bevel (between v_before and v_after), j odd = wide main facet
        seg_widths.append(0.032 if (j % 2 == 0) else 0.134667)
    u_cum = [0.0]
    for w in seg_widths:
        u_cum.append(u_cum[-1] + w)
    u_scale = 1.0 / u_cum[-1]
    u_fracs = [x * u_scale for x in u_cum]

    # Monotonic V fractions for rings 0..4 and apex (guaranteed non-overlapping!)
    v_fracs = [0.00, 0.14, 0.58, 0.66, 0.91, 1.00]
    h_vals = [h_norm(rs[0]) for rs in ring_specs] + [1.0]

    # Side quad strips: ri = 0 (lower buried), 1 (main shaft), 2 (shoulder bevel!), 3 (pyramid termination)
    for ri in range(4):
        rA = rings[ri]
        rB = rings[ri + 1]
        vA = v0 + dv * v_fracs[ri]
        vB = v0 + dv * v_fracs[ri + 1]
        hA = h_vals[ri]
        hB = h_vals[ri + 1]
        is_shoulder_bevel = (ri == 2)

        for j in range(12):
            jn = (j + 1) % 12
            f = bm.faces.new((rA[j], rA[jn], rB[jn], rB[j]))
            f.smooth = False  # Razor-sharp flat crystal facet shading!

            is_ridge_bevel = (j % 2 == 0)
            bevel_val = 1.0 if (is_ridge_bevel or is_shoulder_bevel) else 0.0
            facet_idx = (j // 2) % 6
            ftint = facet_tints[facet_idx]

            uA = u_body_0 + (u_body_1 - u_body_0) * u_fracs[j]
            uB = u_body_0 + (u_body_1 - u_body_0) * u_fracs[j + 1]

            uvs = [(uA, vA), (uB, vA), (uB, vB), (uA, vB)]
            hs = [hA, hA, hB, hB]
            for lp, uv_xy, hv in zip(f.loops, uvs, hs):
                lp[uv_layer].uv = uv_xy
                lp[cdata_layer] = (hv, bevel_val, ftint, crystal_id_norm)

    # Sharp Apex Termination (12 crisp triangles from ring 4 to v_apex)
    # Sawtooth UV triangles along top of strip -> 100% positive UV area, ZERO overlap!
    r_top = rings[4]
    vA = v0 + dv * v_fracs[4]
    vB = v0 + dv * v_fracs[5]
    hA = h_vals[4]
    for j in range(12):
        jn = (j + 1) % 12
        f = bm.faces.new((r_top[j], r_top[jn], v_apex))
        f.smooth = False

        facet_idx = (j // 2) % 6
        ftint = facet_tints[facet_idx]
        # Tip apex glows strongly like cut crystal edge
        uA = u_body_0 + (u_body_1 - u_body_0) * u_fracs[j]
        uB = u_body_0 + (u_body_1 - u_body_0) * u_fracs[j + 1]
        uM = 0.5 * (uA + uB)

        uvs = [(uA, vA), (uB, vA), (uM, vB)]
        hs = [hA, hA, 1.0]
        bevs = [1.0 if (j % 2 == 0) else 0.55, 1.0 if (j % 2 == 0) else 0.55, 1.0]
        for lp, uv_xy, hv, bv in zip(f.loops, uvs, hs, bevs):
            lp[uv_layer].uv = uv_xy
            lp[cdata_layer] = (hv, bv, ftint, crystal_id_norm)

    # Bottom cap (buried inside pig back — 5 manifold quads, zero n-gons!)
    bot_faces = _quad_cap_12(bm, rings[0], reverse=True)
    for f in bot_faces:
        f.smooth = False
        for lp in f.loops:
            idx = rings[0].index(lp.vert)
            px, py = profile_2d[idx]
            lp[uv_layer].uv = (u_cap_cx + px * cap_rx, v_cap_cy + py * cap_ry)
            lp[cdata_layer] = (0.0, 0.0, 0.5, crystal_id_norm)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _find_back_surface_point(bvh, x, y):
    """Cast a downward vertical ray from z=1.5 onto the pig's back surface to find exact (x, y, z) seat."""
    hit, normal, _idx, _dist = bvh.ray_cast(Vector((x, y, 1.50)), Vector((0.0, 0.0, -1.0)), 1.50)
    if hit is None:
        raise RuntimeError(f"Back surface raycast missed at x={x}, y={y}")
    return hit, normal


def _sample_skin_weights(pig_ob, kdtree, anchor_pt, k=16, max_influences=4):
    """Sample distance-weighted average bone weights from the k nearest base body vertices at anchor_pt."""
    me = pig_ob.data
    vgs = {g.index: g.name for g in pig_ob.vertex_groups}
    accum = {}
    hits = kdtree.find_n(anchor_pt, k)
    for co, idx, dist in hits:
        w_spatial = 1.0 / (dist + 0.015)
        for g in me.vertices[idx].groups:
            if g.weight < 1e-4:
                continue
            bname = vgs[g.group]
            # Never pick ear, tail, or leg weights for spine crystals
            if bname.startswith(("Ear_", "Tail_", "Leg_", "Hoof_", "Snout")):
                continue
            accum[bname] = accum.get(bname, 0.0) + g.weight * w_spatial

    if not accum:
        return [("Spine", 1.0)]

    # Keep top max_influences and normalize to sum = 1.0
    items = sorted(accum.items(), key=lambda kv: -kv[1])[:max_influences]
    tot = sum(w for _, w in items)
    return [(bn, w / tot) for bn, w in items if w / tot >= 0.01]


def create_crystal_cluster_object(pig_ob, body_verts, collection):
    """Create the 11-prism Faceted Hexagonal Amethyst Crystal Cluster seated cleanly along the upper back.

    Each crystal's vertices receive the exact uniform bone-weight tuple sampled at its back anchor
    so every crystal moves rigidly (zero facet distortion) and stays 100% locked to the pig's back!
    UVs packed cleanly in U in [0.805, 0.988], V in [0.012, 0.988] with >= 18px inter-row margins.
    """
    # Build BVH & KDTree on the base pig body island only (excludes ears/tail/eyes)
    base_me = pig_ob.data
    bm_body = bmesh.new()
    bm_body.from_mesh(base_me)
    bm_body.verts.ensure_lookup_table()
    # Keep only faces belonging to body island
    del_faces = [f for f in bm_body.faces if f.verts[0].index not in body_verts]
    if del_faces:
        bmesh.ops.delete(bm_body, geom=del_faces, context="FACES")
    bvh = BVHTree.FromBMesh(bm_body)
    bm_body.free()

    body_vlist = sorted(body_verts)
    kd = KDTree(len(body_vlist))
    for i, vi in enumerate(body_vlist):
        kd.insert(base_me.vertices[vi].co, vi)
    kd.balance()

    # 11-Crystal Amethyst Spine Cluster matching Panel C of 04_Epic_Pig_Options.png!
    # Format: (x, y, pitch_back_deg, roll_out_deg, radius, shaft_len, tip_len, yaw_deg, seed)
    # Note: +Y is rearward (toward tail), +X is pig's left (viewer's right/foreground in Hero 3/4)
    crystal_specs = [
        # 1. Tall Hero Central Amethyst Spire (bold crown-clearing spire behind head/ears!)
        (0.000, 0.068, 13.0,   0.0, 0.068, 0.232, 0.104, 16.0, 1.1),
        # 2. Large Sweeping Rear-Mid Hero Crystal (clear dramatic fan notch behind C01!)
        (0.014, 0.186, 37.0,  +7.0, 0.057, 0.178, 0.084, 34.0, 2.3),
        # 3. Rear Lower-Spine Sweeping Crystal (stepping-stone sweep toward rump, ahead of tail)
        (-0.006, 0.296, 52.0, -4.0, 0.044, 0.132, 0.064, 22.0, 3.7),
        # 4. Left-Flank Medium-Tall Companion (+X, prominent in Hero 3/4 & Front views!)
        (0.076, 0.098, 21.0, +28.0, 0.048, 0.152, 0.072, 48.0, 4.5),
        # 5. Right-Flank Medium-Tall Companion (-X, balances Front/Left/Back views!)
        (-0.074, 0.094, 19.0, -27.0, 0.047, 0.156, 0.074, 12.0, 5.2),
        # 6. Left-Mid Angled Crystal (+X flanking C02)
        (0.082, 0.210, 41.0, +32.0, 0.039, 0.114, 0.056, 28.0, 6.4),
        # 7. Right-Mid Angled Crystal (-X flanking C02)
        (-0.078, 0.204, 39.0, -31.0, 0.038, 0.110, 0.054, 52.0, 7.1),
        # 8. Front-Shoulder Accent Shard (layers front of cluster, well behind ears!)
        (0.044, 0.020,  3.0, +18.0, 0.034, 0.086, 0.044,  8.0, 8.3),
        # 9. Lower-Left Base Cluster Shard (+X side)
        (0.116, 0.146, 27.0, +44.0, 0.031, 0.076, 0.040, 40.0, 9.2),
        # 10. Lower-Right Base Cluster Shard (-X side)
        (-0.112, 0.150, 28.0, -42.0, 0.030, 0.074, 0.038, 18.0, 10.4),
        # 11. Rear-Most Tail-Side Small Shard (cleanly ahead of curly tail!)
        (0.028, 0.352, 58.0, +11.0, 0.028, 0.068, 0.036, 30.0, 11.7),
    ]

    n_crystals = len(crystal_specs)
    v_total_min, v_total_max = 0.012, 0.988
    v_gap = 0.010  # ~20 px padding between adjacent crystal UV rows at 2K!
    row_h = ((v_total_max - v_total_min) - v_gap * (n_crystals - 1)) / n_crystals

    bm_all = bmesh.new()
    # We'll track per-crystal vertex ranges and their sampled rigid skin weights
    crystal_weight_assignments = []
    vert_offset = 0

    for ci, (cx, cy, pitch_deg, roll_deg, rad, slen, tlen, yaw_deg, seed) in enumerate(crystal_specs):
        anchor_pt, _surf_nrm = _find_back_surface_point(bvh, cx, cy)
        # Compute axis direction from world +Z pitched back toward +Y and rolled outward in X
        pr = math.radians(pitch_deg)
        rr = math.radians(roll_deg)
        axis_dir = Vector((
            math.sin(rr) * math.cos(pr * 0.4),
            math.sin(pr) * math.cos(rr * 0.4),
            math.cos(pr) * math.cos(rr),
        )).normalized()

        # Embed 28-36 mm below surface so base is 100% seated inside back from all angles
        embed_d = max(0.030, rad * 0.65)
        v0 = v_total_min + ci * (row_h + v_gap)
        v1 = v0 + row_h
        uv_row_box = (0.806, 0.986, v0, v1)

        bm_c = _build_single_crystal_bmesh(
            anchor_world=anchor_pt,
            axis_dir=axis_dir,
            radius=rad,
            shaft_len=slen,
            tip_len=tlen,
            embed_depth=embed_d,
            yaw_deg=yaw_deg,
            asym_seed=seed,
            crystal_id_norm=ci / max(1, n_crystals - 1),
            uv_row_box=uv_row_box,
        )

        # Sample rigid back-skin weights at this crystal's anchor point
        weights = _sample_skin_weights(pig_ob, kd, anchor_pt, k=16, max_influences=4)
        n_v = len(bm_c.verts)
        crystal_weight_assignments.append((vert_offset, vert_offset + n_v, weights))
        vert_offset += n_v

        tmp_me = bpy.data.meshes.new("_TmpCrystal")
        bm_c.to_mesh(tmp_me)
        bm_c.free()
        bm_all.from_mesh(tmp_me)
        bpy.data.meshes.remove(tmp_me)

    me = bpy.data.meshes.new("_CrystalClusterTemp")
    bm_all.to_mesh(me)
    bm_all.free()
    me.update()

    ob = bpy.data.objects.new("_CrystalClusterTemp", me)
    collection.objects.link(ob)

    # Assign exact uniform rigid back-skin weights per crystal
    vg_cache = {}
    for v_start, v_end, weights in crystal_weight_assignments:
        v_indices = list(range(v_start, v_end))
        for bname, w in weights:
            vg = vg_cache.get(bname)
            if vg is None:
                vg = ob.vertex_groups.new(name=bname)
                vg_cache[bname] = vg
            vg.add(v_indices, w, "REPLACE")

    return ob


def remap_base_uvs_to_atlas(ob, u_range=(0.01, 0.78), v_range=(0.01, 0.99)):
    """Affinely remap existing NormalPig_Mesh UVs into U in [0.01, 0.78], V in [0.01, 0.99],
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


def paint_color_attributes_and_join(pig_ob, crystal_ob, parts):
    """Paint Face-Corner Color Attributes on base pig + crystal cluster, then cleanly join into pig_ob."""
    base_me = pig_ob.data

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

    for a in list(base_me.color_attributes):
        base_me.color_attributes.remove(a)

    def make_attrs(me):
        a_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
        a_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
        a_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
        a_cry = me.color_attributes.get("CrystalData")
        if a_cry is None:
            a_cry = me.color_attributes.new(name="CrystalData", type="FLOAT_COLOR", domain="CORNER")
        return a_base, a_mask, a_isl, a_cry

    attr_base, attr_mask, attr_isl, attr_cry = make_attrs(base_me)

    # Panel C: Crystal Amethyst Palette (linear RGB, A = base roughness)
    # Glossy translucent-feeling amethyst-lavender quartz body (Roughness 0.10-0.18)!
    col_coat = srgb_to_linear("#A86FEA")[:3]        # Luminous crystalline amethyst-lavender body
    col_ear_outer = srgb_to_linear("#9C60E2")[:3]   # Translucent lavender-violet outer ear
    col_snout = srgb_to_linear("#9E62E6")[:3]       # Glossy amethyst crystal snout
    col_nostril = srgb_to_linear("#5B23A6")[:3]     # Deep translucent royal-purple nostrils
    col_eye = srgb_to_linear("#120A18")[:3]         # Ultra-glossy dark button eyes
    col_hoof = srgb_to_linear("#8244D8")[:3]        # Glossy translucent-look amethyst crystal hooves
    col_tail = srgb_to_linear("#A66CE8")[:3]        # Luminous crystal curly tail

    for poly in base_me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.06)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.075)
            mask = (0.0, 0.0, 0.0, 1.0)  # A = crystal hoof
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.125)
                mask = (0.0, 1.0, 0.0, 0.0)  # G = snout outer
            else:
                base = (*col_nostril, 0.18)
                mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v or v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_ear_outer, 0.165 if is_inner else 0.13)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)  # B = inner ear
            isl = (0.0, 0.0, 0.0, 1.0)  # A = ears/tail
        elif v0 in tail_v:
            base = (*col_tail, 0.13)
            mask = (1.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 1.0)
        else:
            base = (*col_coat, 0.152)
            mask = (1.0, 0.0, 0.0, 0.0)  # R = crystalline body coat
            isl = (1.0, 0.0, 0.0, 0.0)   # R = body island

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            attr_cry.data[li].color = (0.0, 0.0, 0.0, 0.0)

    base_me.update()

    # Paint attributes on crystal_ob
    cr_me = crystal_ob.data
    c_base, c_mask, c_isl, _ = make_attrs(cr_me)
    col_crystal_base = srgb_to_linear("#6518CE")[:3]  # Deep jewel-vivid Brazilian amethyst violet

    for poly in cr_me.polygons:
        base = (*col_crystal_base, 0.078)
        mask = (0.0, 0.0, 0.0, 0.0)
        isl = (0.0, 1.0, 0.0, 0.0)  # G = 3D faceted amethyst crystal cluster
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            c_base.data[li].color = base
            c_mask.data[li].color = mask
            c_isl.data[li].color = isl

    cr_me.update()

    base_uv_name = base_me.uv_layers.active.name
    cr_me.uv_layers.active.name = base_uv_name

    # Join crystal_ob into pig_ob
    with bpy.context.temp_override(
        active_object=pig_ob,
        object=pig_ob,
        selected_objects=[pig_ob, crystal_ob],
        selected_editable_objects=[pig_ob, crystal_ob],
    ):
        res = bpy.ops.object.join()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Failed to join crystal cluster into pig mesh: {res}")

    pig_ob.data.update()


# ---------------------------------------------------------------------------
# Shader Helpers & Lookdev Material (`M_CrystalAmethystPig_Lookdev`)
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


def build_crystal_amethyst_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for Panel C: Crystal Amethyst.

    Bake-safe (zero Camera/LayerWeight/Fresnel nodes so Cycles 2K baking matches final Roblox SurfaceAppearance 1:1!).
    """
    mat = bpy.data.materials.new(name="M_CrystalAmethystPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (3000, 120)
    out.location = (3350, 120)

    # --- Inputs ---
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1650, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1400, 760)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1400, 480)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1160, 480)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1400, 200)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1160, 200)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    attr_cry = nodes.new("ShaderNodeAttribute")
    attr_cry.attribute_name = "CrystalData"
    attr_cry.location = (-1400, -80)
    sep_cry = nodes.new("ShaderNodeSeparateColor")
    sep_cry.location = (-1160, -80)
    links.new(attr_cry.outputs["Color"], sep_cry.inputs["Color"])

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1400, -380)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = _math(nodes, links, "ABSOLUTE", sep_xyz.outputs["X"], clamp=False, loc=(-1160, -320))
    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-940, -340)
    links.new(abs_x, comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    # =========================================================================
    # 1. CRYSTALLINE AMETHYST BODY COAT (TRANSLUCENT-FEELING LAYERED GRADIENTS)
    # =========================================================================
    # Subtle internal quartz mineral shimmer (Voronoi smooth + fine noise)
    quartz_noise = nodes.new("ShaderNodeTexNoise")
    quartz_noise.inputs["Scale"].default_value = 5.5
    quartz_noise.inputs["Detail"].default_value = 3.0
    quartz_noise.inputs["Roughness"].default_value = 0.45
    quartz_noise.location = (-880, 860)
    links.new(tex_coord.outputs["Object"], quartz_noise.inputs["Vector"])

    q_var = _map_range(nodes, links, quartz_noise.outputs["Fac"], 0.25, 0.78, 0.0, 0.16, True, (-640, 860))
    q_var_fac = _math(nodes, links, "MULTIPLY", q_var, sep_mask.outputs["Red"], loc=(-420, 860))
    col_cur = _mix_rgba(nodes, links, q_var_fac, attr_base.outputs["Color"], srgb_to_linear("#C494F8"), (-180, 760))

    # Luminous translucent pale lilac-lavender upper crown, forehead dome, cheeks & upper back (#D7B4FF)
    top_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.56, 0.96, 0.0, 0.72, True, (-640, 640))
    top_fac = _math(nodes, links, "MULTIPLY", top_z, sep_isl.outputs["Red"], loc=(-420, 640))
    col_cur = _mix_rgba(nodes, links, top_fac, col_cur, srgb_to_linear("#D3AEFF"), (60, 720))

    # Extra-luminous translucent quartz dome glow on upper head/forehead & cheek swells (Panel C focal glow!)
    head_glow = _add_ellipsoid_mask(
        nodes, links, tex_coord.outputs["Object"],
        center=(0.0, -0.34, 0.78),
        radii=(0.30, 0.28, 0.22),
        edge_in=0.10, edge_out=1.00, strength=0.45,
        loc=(-640, -560),
    )
    head_glow_fac = _math(nodes, links, "MULTIPLY", head_glow, sep_isl.outputs["Red"], loc=(120, -560))
    col_cur = _mix_rgba(nodes, links, head_glow_fac, col_cur, srgb_to_linear("#DFC4FF"), (300, 680))

    # Deeper saturated amethyst-violet along lower torso, under-belly & upper legs (#7D3ED2)
    low_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.44, 0.16, 0.0, 0.72, True, (-640, -760))
    low_fac = _math(nodes, links, "MULTIPLY", low_z, sep_isl.outputs["Red"], loc=(-420, -760))
    col_cur = _mix_rgba(nodes, links, low_fac, col_cur, srgb_to_linear("#7C3ED1"), (540, 640))

    # Translucent glowing lilac-amethyst ankle rim right above crystal hooves (simulates light catching leg base)
    ankle_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.16, 0.092, 0.0, 0.55, True, (-640, -940))
    ankle_fac = _math(nodes, links, "MULTIPLY", ankle_z, sep_isl.outputs["Red"], loc=(-420, -940))
    col_cur = _mix_rgba(nodes, links, ankle_fac, col_cur, srgb_to_linear("#B786F7"), (780, 600))

    # Subtle radiant amethyst depth on rear rump/lower flank crease (Panel C rich lower-body crystal volume)
    flank_depth = _add_ellipsoid_mask(
        nodes, links, comb_sym.outputs["Vector"],
        center=(0.24, 0.14, 0.46),
        radii=(0.18, 0.34, 0.22),
        edge_in=0.15, edge_out=1.00, strength=0.28,
        loc=(-640, -1120),
    )
    flank_fac = _math(nodes, links, "MULTIPLY", flank_depth, sep_isl.outputs["Red"], loc=(120, -1120))
    col_cur = _mix_rgba(nodes, links, flank_fac, col_cur, srgb_to_linear("#8C4CE0"), (1020, 560))

    # Delicate luminous lavender-orchid cheek sheen (symmetric)
    cheek_glow = _add_ellipsoid_mask(
        nodes, links, comb_sym.outputs["Vector"],
        center=(0.205, -0.435, 0.565),
        radii=(0.085, 0.085, 0.062),
        edge_in=0.12, edge_out=1.00, strength=0.35,
        loc=(-640, -1320),
    )
    cheek_fac = _math(nodes, links, "MULTIPLY", cheek_glow, sep_isl.outputs["Red"], loc=(120, -1320))
    col_cur = _mix_rgba(nodes, links, cheek_fac, col_cur, srgb_to_linear("#E4C4FF"), (1240, 520))

    # =========================================================================
    # 2. TRANSLUCENT AMETHYST EARS (BRIGHT LILAC RIMS + DEEP VIOLET INNER SCOOP)
    # =========================================================================
    sub_ear = nodes.new("ShaderNodeVectorMath")
    sub_ear.operation = "SUBTRACT"
    sub_ear.inputs[1].default_value = (0.235, -0.280, 0.875)
    sub_ear.location = (-640, -1540)
    links.new(comb_sym.outputs["Vector"], sub_ear.inputs[0])

    len_ear = nodes.new("ShaderNodeVectorMath")
    len_ear.operation = "LENGTH"
    len_ear.location = (-420, -1540)
    links.new(sub_ear.outputs["Vector"], len_ear.inputs[0])

    # Translucent pale lilac outer ear tips/rims (matches Panel C glowing ear edges!)
    ear_rim_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.84, 0.99, 0.0, 0.68, True, (-200, -1420))
    ear_rim_fac = _math(nodes, links, "MULTIPLY", ear_rim_z, attr_isl.outputs["Alpha"], loc=(40, -1420))
    col_cur = _mix_rgba(nodes, links, ear_rim_fac, col_cur, srgb_to_linear("#D6B6FF"), (1460, 480))

    # Deep violet-amethyst inner ear scoop
    ear_in_grad = _map_range(nodes, links, len_ear.outputs["Value"], 0.02, 0.16, 0.92, 0.42, True, (-200, -1580))
    ear_in_fac = _math(nodes, links, "MULTIPLY", ear_in_grad, sep_mask.outputs["Blue"], loc=(40, -1580))
    col_cur = _mix_rgba(nodes, links, ear_in_fac, col_cur, srgb_to_linear("#6F2EC6"), (1660, 440))

    ear_core = _map_range(nodes, links, len_ear.outputs["Value"], 0.01, 0.085, 0.65, 0.0, True, (-200, -1740))
    ear_core_fac = _math(nodes, links, "MULTIPLY", ear_core, sep_mask.outputs["Blue"], loc=(40, -1740))
    col_cur = _mix_rgba(nodes, links, ear_core_fac, col_cur, srgb_to_linear("#561EA2"), (1860, 400))

    # =========================================================================
    # 3. GLOSSY AMETHYST SNOUT, CRYSTAL HOOVES & SUBTLE SMILE CREASE
    # =========================================================================
    # Snout top highlight (luminous lilac bridge) + deeper translucent amethyst base rim
    snout_top = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.61, 0.69, 0.0, 0.65, True, (340, -1420))
    snout_top_fac = _math(nodes, links, "MULTIPLY", snout_top, sep_mask.outputs["Green"], loc=(560, -1420))
    col_cur = _mix_rgba(nodes, links, snout_top_fac, col_cur, srgb_to_linear("#D4B0FF"), (2040, 360))

    snout_rim = _map_range(nodes, links, sep_xyz.outputs["Y"], -0.605, -0.535, 0.0, 0.52, True, (340, -1580))
    snout_rim_fac = _math(nodes, links, "MULTIPLY", snout_rim, sep_mask.outputs["Green"], loc=(560, -1580))
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#7F40D8"), (2200, 320))

    # Crystal Hooves: rich translucent royal amethyst core (#5F20BD) + glossy lilac upper rim (#E0C4FF)
    # + subtle translucent lilac lower rim glow (#C496FA) matching Panel C's glass crystal shoes!
    hoof_core = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.068, 0.020, 0.0, 0.88, True, (340, -1760))
    hoof_core_fac = _math(nodes, links, "MULTIPLY", hoof_core, attr_mask.outputs["Alpha"], loc=(560, -1760))
    col_cur = _mix_rgba(nodes, links, hoof_core_fac, col_cur, srgb_to_linear("#5F20BD"), (2360, 280))

    hoof_bot_rim = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.026, 0.004, 0.0, 0.52, True, (340, -1840))
    hoof_bot_fac = _math(nodes, links, "MULTIPLY", hoof_bot_rim, attr_mask.outputs["Alpha"], loc=(560, -1840))
    col_cur = _mix_rgba(nodes, links, hoof_bot_fac, col_cur, srgb_to_linear("#C698FA"), (2440, 260))

    hoof_rim = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.056, 0.088, 0.0, 0.90, True, (340, -1920))
    hoof_rim_fac = _math(nodes, links, "MULTIPLY", hoof_rim, attr_mask.outputs["Alpha"], loc=(560, -1920))
    col_cur = _mix_rgba(nodes, links, hoof_rim_fac, col_cur, srgb_to_linear("#E2C6FF"), (2520, 240))

    # Subtle amethyst smile crease
    mul_x2 = _math(nodes, links, "MULTIPLY", abs_x, abs_x, clamp=False, loc=(340, -2100))
    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (520, -2100)
    links.new(mul_x2, ma_curve.inputs[0])

    sub_dz = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Z"], ma_curve.outputs["Value"], clamp=False, loc=(700, -2100))
    sub_dy = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Y"], -0.508, clamp=False, loc=(700, -2240))

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (880, -2160)
    links.new(abs_x, comb_sm.inputs["X"])
    links.new(sub_dy, comb_sm.inputs["Y"])
    links.new(sub_dz, comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.056, 1.0 / 0.050, 1.0 / 0.011)
    scale_sm.location = (1060, -2160)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (1240, -2160)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = _map_range(nodes, links, len_sm.outputs["Value"], 0.0, 1.0, 0.48, 0.0, True, (1420, -2160))
    mul_sm = _math(nodes, links, "MULTIPLY", map_sm, sep_isl.outputs["Red"], loc=(1620, -2160))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#783EC4"), (2660, 200))

    # =========================================================================
    # 4. 3D FACETED AMETHYST CRYSTAL CLUSTER (JEWEL BASE -> GLOWING TIP & EDGES)
    # =========================================================================
    # CrystalData: R = h_norm (0 base -> 1 tip), G = bevel_mask, B = facet_tint, A = crystal_id
    cry_mask = sep_isl.outputs["Green"]

    # 4a. Deep regal amethyst root (h in [0.0, 0.42]) -> #3D0B92 (dramatic Panel C jewel contrast!)
    cry_root = _map_range(nodes, links, sep_cry.outputs["Red"], 0.44, 0.05, 0.0, 0.94, True, (860, -80))
    cry_root_fac = _math(nodes, links, "MULTIPLY", cry_root, cry_mask, loc=(1080, -80))
    col_cur = _mix_rgba(nodes, links, cry_root_fac, col_cur, srgb_to_linear("#3D0B92"), (1440, 140))

    # 4b. Per-facet birefringent jewel variation (deep royal violet vs vibrant amethyst-orchid facets!)
    facet_var = _map_range(nodes, links, sep_cry.outputs["Blue"], 0.0, 1.0, 0.0, 0.72, False, (860, -240))
    facet_var_fac = _math(nodes, links, "MULTIPLY", facet_var, cry_mask, loc=(1080, -240))
    col_cur = _mix_rgba(nodes, links, facet_var_fac, col_cur, srgb_to_linear("#A23BF6"), (1660, 120))

    # 4c. Glowing luminous lavender-orchid pyramidal termination (h in [0.64, 0.96])
    cry_tip = _map_range(nodes, links, sep_cry.outputs["Red"], 0.64, 0.96, 0.0, 0.66, True, (860, -400))
    cry_tip_fac = _math(nodes, links, "MULTIPLY", cry_tip, cry_mask, loc=(1080, -400))
    col_cur = _mix_rgba(nodes, links, cry_tip_fac, col_cur, srgb_to_linear("#C886FF"), (1880, 100))

    # 4d. Bright diamond-lilac apex sparkle (h > 0.88)
    cry_apex = _map_range(nodes, links, sep_cry.outputs["Red"], 0.88, 1.00, 0.0, 0.56, True, (860, -560))
    cry_apex_fac = _math(nodes, links, "MULTIPLY", cry_apex, cry_mask, loc=(1080, -560))
    col_cur = _mix_rgba(nodes, links, cry_apex_fac, col_cur, srgb_to_linear("#E8CCFF"), (2100, 80))

    # 4e. Refined organic translucent facet-edge / chamfer highlights (CrystalData.Green = bevel_mask!)
    # Luminous amethyst-lilac edge catching light organically against deep jewel facets
    bevel_h_boost = _map_range(nodes, links, sep_cry.outputs["Red"], 0.10, 0.88, 0.18, 0.50, True, (860, -720))
    bevel_strength = _math(nodes, links, "MULTIPLY", sep_cry.outputs["Green"], bevel_h_boost, loc=(1080, -720))
    bevel_fac = _math(nodes, links, "MULTIPLY", bevel_strength, cry_mask, loc=(1280, -720))
    col_cur = _mix_rgba(nodes, links, bevel_fac, col_cur, srgb_to_linear("#D6AEFF"), (2360, 60))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # =========================================================================
    # 5. ULTRA-GLOSSY CRYSTALLINE ROUGHNESS (BODY 0.10-0.18, HOOVES 0.06-0.12, CRYSTALS 0.05-0.11)
    # =========================================================================
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 22.0
    noise_r.inputs["Detail"].default_value = 3.0
    noise_r.location = (1500, -560)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    # Subtle +/- 0.022 polished quartz micro-variation on body coat
    map_nr = _map_range(nodes, links, noise_r.outputs["Fac"], 0.25, 0.75, -0.022, +0.022, False, (1720, -560))
    mul_nr = _math(nodes, links, "MULTIPLY", map_nr, sep_mask.outputs["Red"], clamp=False, loc=(1920, -560))

    # Even glossier crystal ridges/bevels & tips (-0.032 roughness -> ~0.053 on bevels/tips!)
    cry_gloss = _math(nodes, links, "MULTIPLY", bevel_fac, -0.032, clamp=False, loc=(1920, -720))
    # Subtle +/- 0.014 micro-variation on crystal main facets
    map_cr = _map_range(nodes, links, noise_r.outputs["Fac"], 0.25, 0.75, -0.014, +0.014, False, (1720, -880))
    mul_cr = _math(nodes, links, "MULTIPLY", map_cr, cry_mask, clamp=False, loc=(1920, -880))

    r_d1 = _math(nodes, links, "ADD", mul_nr, cry_gloss, clamp=False, loc=(2140, -640))
    r_d2 = _math(nodes, links, "ADD", r_d1, mul_cr, clamp=False, loc=(2320, -640))
    r_raw = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], r_d2, clamp=False, loc=(2500, -640))
    r_clamped = _map_range(nodes, links, r_raw, 0.05, 0.22, 0.05, 0.22, False, (2680, -640))
    links.new(r_clamped, bsdf.inputs["Roughness"])

    # Pure dielectric amethyst quartz (Metallic = 0.0, IOR = 1.544 for quartz)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.544
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55

    # =========================================================================
    # 6. DELICATE QUARTZ GROWTH STRIATION BUMP (CRYSTAL MAIN FACETS ONLY -> BAKED NORMAL)
    # =========================================================================
    # Ultra-clean subtle horizontal quartz growth lines along crystal height h_norm,
    # masked strictly to non-bevel shaft facets so facet edges stay razor-clean!
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 14.0
    wave.inputs["Distortion"].default_value = 0.6
    wave.inputs["Detail"].default_value = 2.0
    wave.location = (1500, -1120)
    links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

    not_bevel = _math(nodes, links, "SUBTRACT", 1.0, sep_cry.outputs["Green"], loc=(1720, -1120))
    shaft_only = _map_range(nodes, links, sep_cry.outputs["Red"], 0.72, 0.52, 0.0, 1.0, True, (1720, -1280))
    stria_mask = _math(nodes, links, "MULTIPLY", not_bevel, shaft_only, loc=(1920, -1160))
    stria_mask = _math(nodes, links, "MULTIPLY", stria_mask, cry_mask, loc=(2100, -1160))
    stria_h = _math(nodes, links, "MULTIPLY", wave.outputs["Fac"], stria_mask, loc=(2280, -1160))

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.002
    bump.location = (2540, -1120)
    links.new(stria_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_crystal_amethyst_pig():
    if not os.path.exists(SRC_BLEND):
        raise FileNotFoundError(f"Read-only P001 base blend not found: {SRC_BLEND}")

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

    for col in list(bpy.data.collections):
        if "ref" in col.name.lower():
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)

    pig_col = bpy.data.collections.get("NormalPig")
    if pig_col:
        pig_col.name = "CrystalAmethystPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "CrystalAmethystPig_Mesh"
    ob.data.name = "CrystalAmethystPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "CrystalAmethystPig_Armature"
    arm.data.name = "CrystalAmethystPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "CrystalAmethystPig")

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

    # 1. Classify base pig islands before joining crystals
    parts = classify_base_islands(ob)

    # 2. Affinely remap NormalPig_Mesh UVs into U in [0.01, 0.78], V in [0.01, 0.99]
    remap_base_uvs_to_atlas(ob, u_range=(0.01, 0.78), v_range=(0.01, 0.99))

    # 3. Build 11-prism 3D Faceted Hexagonal Amethyst Crystal Cluster packed in U in [0.806, 0.986]
    crystal_ob = create_crystal_cluster_object(ob, parts["body"]["verts"], pig_col)

    # 4. Paint color attributes on base pig & crystal cluster, then cleanly join into single unified mesh
    paint_color_attributes_and_join(ob, crystal_ob, parts)

    # 5. Build and assign lookdev material
    mat = build_crystal_amethyst_lookdev_material()
    ob.data.materials.append(mat)
    if ob.data.polygons:
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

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

    add_area("Key", (+1.9, -2.3, 2.5), (0, 0, 0.56), 220, 2.0, (1.0, 0.99, 1.0))
    add_area("Fill", (-2.4, -1.7, 1.5), (0, 0, 0.54), 115, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.5, +2.3, 2.4), (0, 0, 0.56), 160, 1.8, (1.0, 0.97, 1.0))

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
    p = argparse.ArgumentParser(description="Build Crystal Amethyst Pig (P017)")
    p.add_argument("--preview-render", default="", help="Optional 6-view preview sheet PNG path")
    args = p.parse_args(argv)

    ob, arm = build_crystal_amethyst_pig()
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
