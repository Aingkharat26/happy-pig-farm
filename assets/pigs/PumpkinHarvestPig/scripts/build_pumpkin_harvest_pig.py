"""Build PumpkinHarvestPig (R005, Rare, หมูฟักทองเก็บเกี่ยว) from NormalPig.blend (read-only).

Warm pumpkin-orange coat with subtle vertical pumpkin-ribbed grooves/striping,
soft cream belly & snout accents, vine-green curly tail, chestnut hooves, plus:
  1. Head Prop (Head rigid, |X| <= 0.090): Curved woody-green pumpkin stem hat
     with 5-lobed calyx + 2 sculpted pumpkin leaves resting snugly on the crown.
  2. Torso Prop (TORSO_BONES kNN, 0 Root weights): Cozy autumn plaid/tartan
     harvest scarf wrapped around the neck with a draped front-left tail.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_pumpkin_harvest_pig.py -- --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "PumpkinHarvestPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear

# Palette (warm autumn harvest, purely dielectric)
COL_PUMPKIN = "#E87822"       # warm pumpkin orange base
COL_PUMPKIN_HI = "#F69838"    # sunlit rib crest highlight
COL_PUMPKIN_RIB = "#B34610"   # subtle darker rib groove
COL_BELLY = "#FFF0D4"         # soft cream belly
COL_SNOUT = "#FFE0BC"         # soft cream-peach snout
COL_NOSTRIL = "#C67446"       # warm terracotta nostrils
COL_CHEEK = "#F2985E"         # cozy warm apricot cheek blush
COL_INNER_EAR = "#F9D0A6"     # warm cream-peach inner ear
COL_EYE = "#24160E"           # glossy espresso eye
COL_HOOF = "#6B4024"          # harvest chestnut hoof
COL_VINE_TAIL = "#4B8636"     # green vine curly tail
COL_VINE_HI = "#6AA84A"       # vine highlight

# Prop palette
COL_STEM = "#546F2D"          # woody green pumpkin stem
COL_STEM_DARK = "#394D1E"     # stem groove shadow
COL_LEAF = "#4D8E35"          # sculpted pumpkin leaf
COL_LEAF_VEIN = "#79BA50"     # leaf vein highlight
COL_SCARF_BASE = "#B32B22"    # harvest cranberry red tartan base
COL_SCARF_GOLD = "#E9AA32"    # autumn harvest gold stripe
COL_SCARF_GREEN = "#2C5E2E"   # deep pine green tartan band
COL_SCARF_CREAM = "#F8E9C8"   # cozy cream accent line

HEAD_MAX_X = 0.088            # strict ear clearance (<= 0.090)
EMBED = 0.0045                # 4.5 mm base embed into host mesh


# ---------------------------------------------------------------------------
# Mesh / UV utility
# ---------------------------------------------------------------------------
def finalize_prop_object(name, bm, ob_host):
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    prop = bpy.data.objects.new(name, me)
    for c in ob_host.users_collection:
        c.objects.link(prop)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    bpy.context.view_layer.objects.active = prop
    prop.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    prop.select_set(False)
    return prop


def _add_tube(bm, centers, radii, n_seg=12, fluted_amp=0.0, fluted_k=5, cap_start=True, cap_end=True):
    """Add a smooth closed tube along `centers` with per-ring `radii` and optional fluting."""
    rings = []
    n_rings = len(centers)
    prev_up = Vector((0.0, 1.0, 0.0))
    for i, (c, r) in enumerate(zip(centers, radii)):
        if i == 0:
            t = (centers[1] - centers[0]).normalized()
        elif i == n_rings - 1:
            t = (centers[-1] - centers[-2]).normalized()
        else:
            t = (centers[i + 1] - centers[i - 1]).normalized()
        side = t.cross(prev_up)
        if side.length < 1e-5:
            side = t.cross(Vector((1.0, 0.0, 0.0)))
        side.normalize()
        up = side.cross(t).normalized()
        prev_up = up
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            rr = r * (1.0 + fluted_amp * math.cos(fluted_k * ang))
            pt = c + (side * math.cos(ang) + up * math.sin(ang)) * rr
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(n_rings - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if cap_start:
        c0 = bm.verts.new(centers[0])
        r0 = rings[0]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((c0, r0[jn], r0[j]))
    if cap_end:
        c1 = bm.verts.new(centers[-1])
        r1 = rings[-1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((c1, r1[j], r1[jn]))
    return rings


# ---------------------------------------------------------------------------
# Head Prop: Curved Pumpkin Stem Hat + 2 Sculpted Pumpkin Leaves
# ---------------------------------------------------------------------------
def _surface_z(body_bvh, x, y, default_z=0.97):
    hit = body_bvh.ray_cast(Vector((x, y, 1.35)), Vector((0.0, 0.0, -1.0)), 1.0)
    return hit[0].z if hit[0] is not None else default_z


def _build_pumpkin_leaf(bm, origin, yaw_rad, body_bvh, length=0.068, width=0.044, thickness=0.0075):
    """Build a thick, gently cupped 3-lobed pumpkin leaf anchored into the crown/calyx."""
    nu, nv = 8, 6  # u along length [0..1], v across width [-1..1]
    dir_f = Vector((math.cos(yaw_rad), math.sin(yaw_rad), 0.0))
    dir_s = Vector((-math.sin(yaw_rad), math.cos(yaw_rad), 0.0))

    top_grid = []
    bot_grid = []
    for iu in range(nu + 1):
        u = iu / nu
        # Pumpkin leaf silhouette: narrow petiole at u=0, wide 3-lobed blade, pointed tip at u=1
        if u < 0.14:
            half_w = width * (0.14 + 0.50 * (u / 0.14))
        else:
            t = (u - 0.14) / 0.86
            base_env = math.sin(math.pi * (t ** 0.72))
            lobe_mod = 1.0 + 0.18 * math.sin(3.0 * math.pi * t)
            half_w = width * 0.5 * max(0.06, base_env * lobe_mod)
        if iu == nu:
            half_w = 0.0018

        top_row = []
        bot_row = []
        for iv in range(nv + 1):
            v = -1.0 + 2.0 * iv / nv
            xy = Vector((origin.x, origin.y, 0.0)) + dir_f * (u * length) + dir_s * (v * half_w)
            # Clamp X strictly inside ear clearance
            xy.x = max(-HEAD_MAX_X, min(HEAD_MAX_X, xy.x))
            sz = _surface_z(body_bvh, xy.x, xy.y, origin.z)
            # Petiole embedded 4.5 mm into head; blade arches up cleanly so leaves pop in Hero 3/4 & Front
            arch = -0.0045 * (1.0 - min(u / 0.22, 1.0)) + 0.024 * math.sin(math.pi * (u ** 0.85)) + 0.005 * (1.0 - abs(v))
            cup = 0.0045 * (v * v) * math.sin(math.pi * u)
            thick_here = thickness * (0.70 + 0.30 * (1.0 - abs(v))) * (0.45 if iu == nu else 1.0)
            z_bot = sz + arch + cup - thick_here * 0.35
            z_top = z_bot + thick_here
            top_row.append(bm.verts.new((xy.x, xy.y, z_top)))
            bot_row.append(bm.verts.new((xy.x, xy.y, z_bot)))
        top_grid.append(top_row)
        bot_grid.append(bot_row)

    # Top and bottom faces
    for iu in range(nu):
        for iv in range(nv):
            bm.faces.new((top_grid[iu][iv], top_grid[iu + 1][iv],
                          top_grid[iu + 1][iv + 1], top_grid[iu][iv + 1]))
            bm.faces.new((bot_grid[iu][iv], bot_grid[iu][iv + 1],
                          bot_grid[iu + 1][iv + 1], bot_grid[iu + 1][iv]))

    # Side walls (manifold closed leaf)
    for iu in range(nu):
        bm.faces.new((bot_grid[iu][0], bot_grid[iu + 1][0],
                      top_grid[iu + 1][0], top_grid[iu][0]))
        bm.faces.new((top_grid[iu][nv], top_grid[iu + 1][nv],
                      bot_grid[iu + 1][nv], bot_grid[iu][nv]))
    for iv in range(nv):
        bm.faces.new((top_grid[0][iv], top_grid[0][iv + 1],
                      bot_grid[0][iv + 1], bot_grid[0][iv]))
        bm.faces.new((bot_grid[nu][iv], bot_grid[nu][iv + 1],
                      top_grid[nu][iv + 1], top_grid[nu][iv]))


def build_head_stem_and_leaves(ob, body_bvh):
    """Build curved pumpkin stem + 5-lobed calyx + 2 sculpted leaves on crown."""
    cx, cy = 0.0, -0.275
    crown_z = _surface_z(body_bvh, cx, cy, 0.973)
    bm = bmesh.new()

    # 1) 5-lobed flared calyx cap conforming to crown, embedded 4.5 mm
    n_seg = 15
    calyx_rings_r = [0.008, 0.026, 0.048]
    calyx_top = []
    calyx_bot = []
    for ir, r_base in enumerate(calyx_rings_r):
        t_row, b_row = [], []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            lobe = 1.0 + (0.20 * math.cos(5.0 * ang) if ir == 2 else 0.10 * math.cos(5.0 * ang))
            rr = r_base * lobe
            x = max(-HEAD_MAX_X, min(HEAD_MAX_X, cx + rr * math.cos(ang)))
            y = cy + rr * math.sin(ang)
            sz = _surface_z(body_bvh, x, y, crown_z)
            h_top = 0.015 * (1.0 - 0.55 * (ir / 2.0))
            t_row.append(bm.verts.new((x, y, sz + h_top)))
            b_row.append(bm.verts.new((x, y, sz - EMBED)))
        calyx_top.append(t_row)
        calyx_bot.append(b_row)

    c_top = bm.verts.new((cx, cy, crown_z + 0.017))
    c_bot = bm.verts.new((cx, cy, crown_z - EMBED))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((c_top, calyx_top[0][j], calyx_top[0][jn]))
        bm.faces.new((c_bot, calyx_bot[0][jn], calyx_bot[0][j]))
    for ir in range(len(calyx_rings_r) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((calyx_top[ir][j], calyx_top[ir + 1][j],
                          calyx_top[ir + 1][jn], calyx_top[ir][jn]))
            bm.faces.new((calyx_bot[ir][j], calyx_bot[ir][jn],
                          calyx_bot[ir + 1][jn], calyx_bot[ir + 1][j]))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((calyx_top[-1][j], calyx_bot[-1][j],
                      calyx_bot[-1][jn], calyx_top[-1][jn]))

    # 2) Curved fluted woody pumpkin stem rising from inside calyx (offset +2.5 mm from calyx_bot -> 0 coplanar z-fighting)
    stem_pts = []
    stem_rads = []
    n_steps = 10
    for i in range(n_steps + 1):
        t = i / n_steps
        z = (crown_z - EMBED + 0.0025) + 0.096 * t - 0.012 * (t ** 2.6)
        y = cy + 0.044 * (t ** 1.75)
        x = cx + 0.022 * (t ** 1.8)
        r = 0.024 * (1.0 - 0.50 * t) + 0.005 * ((1.0 - t) ** 3)
        stem_pts.append(Vector((x, y, z)))
        stem_rads.append(r)
    _add_tube(bm, stem_pts, stem_rads, n_seg=15, fluted_amp=0.14, fluted_k=5)
    n_stem_verts = len(bm.verts)

    # 3) Two sculpted pumpkin leaves flanking the stem, angled forward-left and back-right
    #    Keep |X| strictly <= 0.088 for ear clearance!
    origin = Vector((cx, cy, crown_z))
    _build_pumpkin_leaf(bm, origin + Vector((-0.008, -0.010, 0.0)), math.radians(-140),
                        body_bvh, length=0.082, width=0.056, thickness=0.0095)
    _build_pumpkin_leaf(bm, origin + Vector((0.008, 0.008, 0.0)), math.radians(35),
                        body_bvh, length=0.084, width=0.058, thickness=0.0095)

    xs = [abs(v.co.x) for v in bm.verts]
    if max(xs) > 0.090:
        raise RuntimeError(f"Head prop exceeds ear clearance: max|X|={max(xs):.4f}")

    prop = finalize_prop_object("PumpkinStemHat", bm, ob)
    pc.assign_rigid_bone_weights(prop, "Head")
    print(f"@@HEAD_PROP@@ crown_z={crown_z:.4f} max|X|={max(xs):.4f} "
          f"stem_verts={n_stem_verts} total_verts={len(prop.data.vertices)}")
    return prop, n_stem_verts


# ---------------------------------------------------------------------------
# Torso Prop: Cozy Autumn Plaid Harvest Scarf (TORSO_BONES, 0 Root weights)
# ---------------------------------------------------------------------------
def build_harvest_scarf(ob, body_bvh, body_verts):
    """Build a snug wrapped neck scarf + draped front-left tail, kNN weighted to TORSO_BONES."""
    bm = bmesh.new()

    # Tilted shoulder-neck plane: drapes over the shoulders (Spine/Chest) & across the chest
    ring_center = Vector((0.0, -0.135, 0.555))
    plane_n = Vector((0.0, -0.76, 0.65)).normalized()  # normal pointing forward-up toward head
    u_axis = Vector((1.0, 0.0, 0.0))                   # pig left (+X)
    v_axis = plane_n.cross(u_axis).normalized()        # points toward upper shoulders (+Y, +Z)

    n_loop = 48
    n_prof = 12
    # Cross-section profile (along_n along neck axis, rad_off outward from local body surface)
    # Inner face at -0.0045 m (embedded 4.5 mm into body -> 0 floating islands),
    # outer face at +0.037 m (plump knitted scarf -> 0 pose poke-through).
    half_width = 0.038
    inner_off = -0.0040
    outer_off = 0.038

    prof_pts = []
    for k in range(n_prof):
        phi = 2.0 * math.pi * k / n_prof
        cp, sp = math.cos(phi), math.sin(phi)
        sx = math.copysign(abs(cp) ** 0.75, cp)
        if sp >= -0.05:
            # Plump outer cushion strictly outside the body surface
            along_n = sx * half_width
            rad_off = 0.014 + (max(0.0, sp) ** 0.72) * (outer_off - 0.014)
        else:
            # Narrow recessed anchor keel strictly inside body beneath outer cushion (gently curved -> 0 coplanar)
            along_n = sx * half_width * 0.35
            rad_off = inner_off + 0.0020 * (1.0 + sp)
        prof_pts.append((along_n, rad_off, k / n_prof))

    # Raycast body surface & surface normal per (loop angle, profile width offset)
    out_dirs = [
        (u_axis * math.cos(2.0 * math.pi * i / n_loop)
         + v_axis * math.sin(2.0 * math.pi * i / n_loop)).normalized()
        for i in range(n_loop)
    ]

    raw_grid = []
    nrm_grid = []
    for i in range(n_loop):
        d = out_dirs[i]
        row, nrow = [], []
        for along_n, _rad_off, _v_acr in prof_pts:
            c_k = ring_center + plane_n * along_n
            far_pt = c_k + d * 0.65
            hit = body_bvh.ray_cast(far_pt, -d, 0.80)
            if hit[0] is not None:
                row.append(hit[0])
                nrow.append(hit[1].normalized())
            else:
                row.append(c_k + d * 0.30)
                nrow.append(d)
        raw_grid.append(row)
        nrm_grid.append(nrow)

    # Gentle 3-tap smoothing along loop direction per profile index
    collar_rings = []
    uv_data = {}
    for i in range(n_loop):
        u_along = i / n_loop
        ring = []
        for k, (_along_n, rad_off, _v_acr) in enumerate(prof_pts):
            p_s = (raw_grid[(i - 1) % n_loop][k] * 0.2
                   + raw_grid[i][k] * 0.6
                   + raw_grid[(i + 1) % n_loop][k] * 0.2)
            n_s = (nrm_grid[(i - 1) % n_loop][k] * 0.2
                   + nrm_grid[i][k] * 0.6
                   + nrm_grid[(i + 1) % n_loop][k] * 0.2).normalized()
            fold = 0.0020 * math.sin(6.0 * math.pi * u_along + k * 0.5)
            pt = p_s + n_s * (rad_off + fold)
            ring.append(bm.verts.new(pt))
        collar_rings.append(ring)

    for i in range(n_loop):
        r0 = collar_rings[i]
        r1 = collar_rings[(i + 1) % n_loop]
        for k in range(n_prof):
            kn = (k + 1) % n_prof
            bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))

    # Draped scarf tail on the front-left chest (starts deeply inside collar at i_anchor)
    # Anchor around angle ~ -70 deg (front-left lower chest, clear of front leg and snout)
    tail_nu = 9
    tail_nv = 5
    tail_top = []
    tail_bot = []
    # Path descending over the front-left chest from collar down to Z ~ 0.25
    tail_spine = [
        (0.125, -0.315, 0.430, 0.040),
        (0.132, -0.345, 0.392, 0.042),
        (0.138, -0.368, 0.354, 0.044),
        (0.144, -0.382, 0.318, 0.046),
        (0.150, -0.390, 0.285, 0.049),
        (0.156, -0.394, 0.254, 0.052),
    ]
    # Interpolate smoothly to tail_nu+1 rows
    def _sample_spine(t):
        ft = t * (len(tail_spine) - 1)
        idx = min(int(ft), len(tail_spine) - 2)
        f = ft - idx
        a, b = tail_spine[idx], tail_spine[idx + 1]
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f,
                a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f)

    thick_tail = 0.014
    for iu in range(tail_nu + 1):
        u = iu / tail_nu
        cx_t, cy_t, cz_t, hw = _sample_spine(u)
        # Tangent across chest (angled slightly outward on left)
        side_dir = Vector((0.88, 0.47, 0.0)).normalized()
        out_dir = Vector((0.45, -0.88, -0.10)).normalized()
        t_row, b_row = [], []
        for iv in range(tail_nv + 1):
            v = -1.0 + 2.0 * iv / tail_nv
            base_pt = Vector((cx_t, cy_t, cz_t)) + side_dir * (v * hw)
            # Push outside body surface by at least 16 mm (except u=0 which anchors into collar)
            if u > 0.05:
                hit = body_bvh.find_nearest(base_pt)
                if hit[0] is not None:
                    delta = base_pt - hit[0]
                    if delta.length < 0.022 or delta.dot(hit[1]) < 0.016:
                        base_pt = hit[0] + hit[1].normalized() * 0.020
            # Slight flutter curl at bottom
            curl = 0.004 * math.sin(math.pi * u) * (1.0 - v * v)
            p_in = base_pt + out_dir * curl
            p_out = p_in + out_dir * thick_tail
            t_row.append(bm.verts.new(p_out))
            b_row.append(bm.verts.new(p_in))
        tail_top.append(t_row)
        tail_bot.append(b_row)

    for iu in range(tail_nu):
        for iv in range(tail_nv):
            bm.faces.new((tail_top[iu][iv], tail_top[iu][iv + 1],
                          tail_top[iu + 1][iv + 1], tail_top[iu + 1][iv]))
            bm.faces.new((tail_bot[iu][iv], tail_bot[iu + 1][iv],
                          tail_bot[iu + 1][iv + 1], tail_bot[iu][iv + 1]))
    for iu in range(tail_nu):
        bm.faces.new((tail_bot[iu][0], tail_top[iu][0],
                      tail_top[iu + 1][0], tail_bot[iu + 1][0]))
        bm.faces.new((tail_top[iu][tail_nv], tail_bot[iu][tail_nv],
                      tail_bot[iu + 1][tail_nv], tail_top[iu + 1][tail_nv]))
    for iv in range(tail_nv):
        bm.faces.new((tail_bot[0][iv], tail_bot[0][iv + 1],
                      tail_top[0][iv + 1], tail_top[0][iv]))
        bm.faces.new((tail_top[tail_nu][iv], tail_top[tail_nu][iv + 1],
                      tail_bot[tail_nu][iv + 1], tail_bot[tail_nu][iv]))

    # Record per-vertex tartan (u_along, v_across) before freeing bmesh
    bm.verts.ensure_lookup_table()
    for i, ring in enumerate(collar_rings):
        for k, v in enumerate(ring):
            uv_data[v.index] = (i / n_loop, k / n_prof)
    for iu in range(tail_nu + 1):
        for iv in range(tail_nv + 1):
            uv_data[tail_top[iu][iv].index] = (iu / tail_nu * 0.35, iv / tail_nv)
            uv_data[tail_bot[iu][iv].index] = (iu / tail_nu * 0.35, iv / tail_nv)

    prop = finalize_prop_object("HarvestScarf", bm, ob)
    # Transfer smooth kNN weights restricted strictly to TORSO_BONES (0 Root weights!)
    pc.transfer_knn_weights(
        prop, ob, body_verts, allowed_bones=pc.TORSO_BONES,
        k=12, power=2.0, max_inf=4, fallback_bone="Chest",
    )
    print(f"@@SCARF@@ verts={len(prop.data.vertices)} polys={len(prop.data.polygons)}")
    return prop, uv_data


# ---------------------------------------------------------------------------
# Color Attributes (PartBase, PartMask, IslandMask, PropData)
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts, n_base_verts, n_head_verts, n_stem_verts, scarf_uv_data):
    me = ob.data
    old = me.color_attributes.get("PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))] if old else None

    def fresh(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    a_base = fresh("PartBase")
    a_mask = fresh("PartMask")
    a_isl = fresh("IslandMask")
    a_prop = fresh("PropData")

    snout_v = parts["snout"]["verts"]
    ear_v = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    ear_l = parts["ear_l"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]

    coat = L(COL_PUMPKIN)[:3]
    scarf_start = n_base_verts + n_head_verts
    stem_end = n_base_verts + n_stem_verts

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0] if orig_mask else (1, 1, 0, 1)

        if v0 >= scarf_start:
            # Harvest plaid scarf (prop_id = 0.75)
            base, mask, isl = (*L(COL_SCARF_BASE)[:3], 0.86), (0, 0, 0, 1), (0, 0, 0, 0)
            for li, vi in zip(range(poly.loop_start, poly.loop_start + poly.loop_total), poly.vertices):
                u_s, v_s = scarf_uv_data.get(vi - scarf_start, (0.0, 0.0))
                a_base.data[li].color = base
                a_mask.data[li].color = mask
                a_isl.data[li].color = isl
                a_prop.data[li].color = (u_s, v_s, 0.75, 1.0)
            continue

        if v0 >= n_base_verts:
            if v0 < stem_end:
                # Woody pumpkin stem + calyx (prop_id = 0.25)
                base, mask, isl, pd = (*L(COL_STEM)[:3], 0.68), (0, 0, 0, 1), (0, 0, 0, 0), (0.0, 0.0, 0.25, 1.0)
            else:
                # Sculpted pumpkin leaves (prop_id = 0.50)
                base, mask, isl, pd = (*L(COL_LEAF)[:3], 0.50), (0, 0, 0, 1), (0, 0, 0, 0), (0.0, 0.0, 0.50, 1.0)
        elif v0 in eye_v:
            base, mask, isl, pd = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0), (0, 0, 0, 1)
        elif v0 in hoof_v:
            base, mask, isl, pd = (*L(COL_HOOF)[:3], 0.42), (0, 0, 0, 1), (0, 0, 0, 0), (0, 0, 0, 1)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.46), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.62), (0, 0, 0, 1)
            isl, pd = (0, 0, 0, 0), (0, 0, 0, 1)
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*coat, 0.56), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl, pd = ((0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)), (0, 0, 0, 1)
        elif v0 in tail_v:
            base, mask, isl, pd = (*L(COL_VINE_TAIL)[:3], 0.52), (1, 0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl, pd = (*coat, 0.54), (1, 0, 0, 1), (1, 0, 0, 0), (0, 0, 0, 1)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
            a_prop.data[li].color = pd
    me.update()


# ---------------------------------------------------------------------------
# Shader Helpers & Material (M_PumpkinHarvestPig_Lookdev)
# ---------------------------------------------------------------------------
def _math(nodes, links, op, a, b=None, loc=(0, 0), clamp=False):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    if hasattr(a, "bl_idname"):
        links.new(a, n.inputs[0])
    else:
        n.inputs[0].default_value = float(a)
    if b is not None:
        if hasattr(b, "bl_idname"):
            links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = float(b)
    return n.outputs["Value"]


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
    return n.outputs["Value"] if op == "LENGTH" else n.outputs["Vector"]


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


def ellipsoid(nodes, links, pos, center, radii, edge_in=0.7, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def _stripe_wave(nodes, links, coord, freq, thresh_lo, thresh_hi, loc):
    """Symmetric periodic stripe mask in [0, 1] using abs(sin(pi * freq * coord))."""
    sc = _math(nodes, links, "MULTIPLY", coord, math.pi * freq, loc)
    sn = _math(nodes, links, "SINE", sc, None, (loc[0] + 160, loc[1]))
    ab = _math(nodes, links, "ABSOLUTE", sn, None, (loc[0] + 320, loc[1]))
    return _smooth(nodes, links, ab, thresh_lo, thresh_hi, 1.0, 0.0, (loc[0] + 480, loc[1]))


def build_material():
    mat = bpy.data.materials.new(f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (3200, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (3550, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-2000, 0)

    def attr(name, loc):
        n = nodes.new("ShaderNodeAttribute")
        n.attribute_name = name
        n.location = loc
        return n

    def sep(src, loc):
        n = nodes.new("ShaderNodeSeparateColor")
        n.location = loc
        links.new(src.outputs["Color"], n.inputs["Color"])
        return n

    attr_base = attr("PartBase", (-1700, 800))
    sep_mask = sep(attr("PartMask", (-1700, 540)), (-1480, 540))
    attr_isl = attr("IslandMask", (-1700, 280))
    sep_isl = sep(attr_isl, (-1480, 280))
    sep_prop = sep(attr("PropData", (-1700, -560)), (-1480, -560))

    body = sep_isl.outputs["Red"]
    tail = attr_isl.outputs["Alpha"]
    prop_u = sep_prop.outputs["Red"]
    prop_v = sep_prop.outputs["Green"]
    prop_id = sep_prop.outputs["Blue"]

    # Object-space symmetric coordinates
    sxyz = nodes.new("ShaderNodeSeparateXYZ")
    sxyz.location = (-1700, -140)
    links.new(tc.outputs["Object"], sxyz.inputs["Vector"])
    ax = _math(nodes, links, "ABSOLUTE", sxyz.outputs["X"], None, (-1480, -80))
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1260, -80)
    links.new(ax, sym.inputs["X"])
    links.new(sxyz.outputs["Y"], sym.inputs["Y"])
    links.new(sxyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    col = attr_base.outputs["Color"]

    # 1) Vertical pumpkin-ribbed grooves & warm lobe highlights on body
    #    Meridians around the torso center (X, Y - 0.10) with soft pole fade on top of back
    y_shift = _math(nodes, links, "SUBTRACT", sxyz.outputs["Y"], 0.12, (-1260, -320))
    ang = _math(nodes, links, "ARCTAN2", sxyz.outputs["X"], y_shift, (-1080, -320))
    ang10 = _math(nodes, links, "MULTIPLY", ang, 10.0, (-900, -320))
    rib_cos = _math(nodes, links, "COSINE", ang10, None, (-720, -320))
    # Pole radius sqrt(X^2 + (Y-0.12)^2) so top pole fades smoothly with zero pinch!
    x2 = _math(nodes, links, "MULTIPLY", sxyz.outputs["X"], sxyz.outputs["X"], (-1080, -480))
    y2 = _math(nodes, links, "MULTIPLY", y_shift, y_shift, (-1080, -560))
    pole_r = _math(nodes, links, "SQRT", _math(nodes, links, "ADD", x2, y2, (-920, -520)), None, (-760, -520))
    pole_fade = _smooth(nodes, links, pole_r, 0.06, 0.18, 0.0, 1.0, (-580, -520))
    # Groove mask: subtle warm-orange rib trough; Highlight mask: soft sunlit crest
    groove_raw = _smooth(nodes, links, rib_cos, -1.0, -0.30, 0.72, 0.0, (-520, -260))
    crest_raw = _smooth(nodes, links, rib_cos, 0.25, 1.0, 0.0, 0.45, (-520, -400))

    # Fade ribs cleanly away from face (Y < -0.36), lower legs/belly (Z < 0.26), and top pole
    face_fade = _smooth(nodes, links, sxyz.outputs["Y"], -0.44, -0.20, 0.0, 1.0, (-720, -640))
    z_fade = _smooth(nodes, links, sxyz.outputs["Z"], 0.24, 0.44, 0.0, 1.0, (-720, -780))
    rib_region = pc.mul_math(
        nodes, links, body,
        pc.mul_math(nodes, links, pole_fade, pc.mul_math(nodes, links, face_fade, z_fade, (-500, -700)), (-360, -660)),
        (-200, -660),
    )

    groove_m = pc.mul_math(nodes, links, groove_raw, rib_region, (-100, -260))
    crest_m = pc.mul_math(nodes, links, crest_raw, rib_region, (-100, -440))
    col = pc.mix_rgba(nodes, links, crest_m, col, L(COL_PUMPKIN_HI), (200, 740))
    col = pc.mix_rgba(nodes, links, groove_m, col, L(COL_PUMPKIN_RIB), (440, 740))

    # 2) Soft cream belly
    belly = ellipsoid(nodes, links, sym_v, (0.0, 0.12, 0.22), (0.21, 0.42, 0.17), 0.52, 1.0, 1.0, (-640, 560))
    belly = pc.mul_math(nodes, links, belly, body, (-100, 560))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (680, 700))

    # 3) Warm apricot cheeks & cream-peach inner ears
    cheek = ellipsoid(nodes, links, sym_v, (0.205, -0.445, 0.565), (0.085, 0.085, 0.072), 0.10, 1.0, 0.72, (-640, 320))
    cheek = pc.mul_math(nodes, links, cheek, body, (-100, 320))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (920, 660))
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (1160, 620))

    # 4) Green vine tail subtle highlight along upper curve
    tail_hi = _smooth(nodes, links, sxyz.outputs["Z"], 0.60, 0.68, 0.0, 0.65, (-300, 100))
    tail_hi = pc.mul_math(nodes, links, tail_hi, tail, (-100, 100))
    col = pc.mix_rgba(nodes, links, tail_hi, col, L(COL_VINE_HI), (1400, 580))

    # 5) Stem woody streaks (prop_id ~ 0.25) & Leaf vein highlights (prop_id ~ 0.50)
    stem_mask = pc.mul_math(
        nodes, links,
        _smooth(nodes, links, prop_id, 0.15, 0.22, 0.0, 1.0, (-1200, -860)),
        _smooth(nodes, links, prop_id, 0.30, 0.38, 1.0, 0.0, (-1200, -1000)),
        (-960, -920),
    )
    stem_n = nodes.new("ShaderNodeTexNoise")
    stem_n.inputs["Scale"].default_value = 32.0
    stem_n.inputs["Detail"].default_value = 4.0
    stem_n.location = (-960, -1120)
    links.new(tc.outputs["Object"], stem_n.inputs["Vector"])
    stem_dark = pc.mul_math(nodes, links, stem_mask,
                            _smooth(nodes, links, stem_n.outputs["Fac"], 0.38, 0.65, 0.0, 0.75, (-740, -1120)),
                            (-520, -1020))
    col = pc.mix_rgba(nodes, links, stem_dark, col, L(COL_STEM_DARK), (1640, 540))

    leaf_mask = pc.mul_math(
        nodes, links,
        _smooth(nodes, links, prop_id, 0.40, 0.47, 0.0, 1.0, (-1200, -1240)),
        _smooth(nodes, links, prop_id, 0.55, 0.63, 1.0, 0.0, (-1200, -1380)),
        (-960, -1300),
    )
    leaf_hi = pc.mul_math(nodes, links, leaf_mask,
                          _smooth(nodes, links, stem_n.outputs["Fac"], 0.45, 0.75, 0.0, 0.55, (-740, -1320)),
                          (-520, -1300))
    col = pc.mix_rgba(nodes, links, leaf_hi, col, L(COL_LEAF_VEIN), (1880, 500))

    # 6) Cozy autumn plaid/tartan scarf (prop_id ~ 0.75) using 3D object coordinates
    #    (100% independent of join vertex order -> crisp cranberry, pine-green, gold & cream tartan!)
    scarf_mask = _smooth(nodes, links, prop_id, 0.65, 0.72, 0.0, 1.0, (-1200, -1540))
    # Orthogonal tartan coordinates in 3D space aligned with the scarf wrap:
    # u_tartan: around the neck ring (X + Z) ; v_tartan: across the scarf width (Y - Z*0.85)
    u_tartan = _math(nodes, links, "ADD", sxyz.outputs["X"], _math(nodes, links, "MULTIPLY", sxyz.outputs["Z"], 0.75, (-1360, -1500)), (-1200, -1480))
    v_tartan = _math(nodes, links, "SUBTRACT", sxyz.outputs["Y"], _math(nodes, links, "MULTIPLY", sxyz.outputs["Z"], 0.85, (-1360, -1660)), (-1200, -1640))
    # Forest green tartan bands
    g_u = _stripe_wave(nodes, links, u_tartan, 11.0, 0.22, 0.30, (-960, -1540))
    g_v = _stripe_wave(nodes, links, v_tartan, 11.0, 0.22, 0.30, (-960, -1700))
    green_plaid = pc.max_math(nodes, links, g_u, g_v, (-360, -1620))
    # Harvest gold medium stripes (offset half-period from green)
    y_u = _stripe_wave(nodes, links, _math(nodes, links, "ADD", u_tartan, 0.045, (-1120, -1860)), 11.0, 0.09, 0.14, (-960, -1860))
    y_v = _stripe_wave(nodes, links, _math(nodes, links, "ADD", v_tartan, 0.045, (-1120, -2020)), 11.0, 0.09, 0.14, (-960, -2020))
    gold_plaid = pc.max_math(nodes, links, y_u, y_v, (-360, -1940))
    # Crisp cream pin-stripes
    c_u = _stripe_wave(nodes, links, _math(nodes, links, "ADD", u_tartan, 0.022, (-1120, -2180)), 22.0, 0.045, 0.075, (-960, -2180))
    c_v = _stripe_wave(nodes, links, _math(nodes, links, "ADD", v_tartan, 0.022, (-1120, -2340)), 22.0, 0.045, 0.075, (-960, -2340))
    cream_plaid = pc.max_math(nodes, links, c_u, c_v, (-360, -2260))

    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, green_plaid, scarf_mask, (1800, -1620)), col, L(COL_SCARF_GREEN), (2120, 460))
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, gold_plaid, scarf_mask, (2000, -1940)), col, L(COL_SCARF_GOLD), (2360, 420))
    col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, cream_plaid, scarf_mask, (2200, -2260)), col, L(COL_SCARF_CREAM), (2600, 380))
    links.new(col, bsdf.inputs["Base Color"])

    # Roughness variation + subtle organic/rib/fabric bump
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 34.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1800, -560)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.03
    rmap.inputs["To Max"].default_value = 0.03
    rmap.location = (2020, -560)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (2240, -560), clamp=False)
    radd = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], rmul, (2460, -560), clamp=True)
    links.new(radd, bsdf.inputs["Roughness"])

    # Subtle normal bump for pumpkin ribs & wool weave
    rib_bump_h = pc.mul_math(nodes, links, groove_m, -0.35, (2240, -760), clamp=False)
    weave_h = pc.mul_math(nodes, links, rn.outputs["Fac"], pc.mul_math(nodes, links, scarf_mask, 0.25, (2020, -880)), (2240, -880), clamp=False)
    bump_h = _math(nodes, links, "ADD", rib_bump_h, weave_h, (2460, -820), clamp=False)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.008
    bump.location = (2720, -760)
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.04
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.014
    return mat


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def build():
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_verts = sorted(parts["body"]["verts"])
    body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])
    n_base_verts = len(ob.data.vertices)
    n_base_polys = len(ob.data.polygons)

    head_prop, n_stem_verts = build_head_stem_and_leaves(ob, body_bvh)
    n_head_verts = len(head_prop.data.vertices)
    scarf_prop, scarf_uv_data = build_harvest_scarf(ob, body_bvh, body_verts)

    props = [head_prop, scarf_prop]
    pc.pack_props_uv_atlas(ob, props)
    pc.join_props_and_normalize_weights(ob, props, limit=4)

    paint_color_attributes(ob, parts, n_base_verts, n_head_verts, n_stem_verts, scarf_uv_data)
    ob.data.materials.clear()
    ob.data.materials.append(build_material())
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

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
        "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "materials": [m.name for m in ob.data.materials],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "actions": sorted(a.name for a in bpy.data.actions),
    }
    print("@@BUILD@@" + json.dumps(info))
    return ob, arm, body_verts, list(range(n_base_polys, len(ob.data.polygons)))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-poke", action="store_true")
    ap.add_argument("--preview", default=None)
    args = ap.parse_args(argv)
    ob, arm, body_verts, prop_polys = build()
    if args.check_poke:
        rep = pc.check_pose_clearance(
            ob, arm, body_verts, prop_polys,
            bbox_filter=((-0.42, 0.42), (-0.52, 0.05), (0.20, 1.25)),
        )
        print("@@POKE@@" + json.dumps(rep))
        if not rep["pass"]:
            raise SystemExit("pose poke-through detected")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
