"""Build MinerLanternPig (E008, Epic, หมูนักขุดเหมือง) from NormalPig.blend (read-only).

Design spec:
  - Body: Charcoal-grey miner coat with warm copper-accented cheek/ear/shoulder highlights,
    warm ash belly, dark taupe snout, glossy dark eyes, dark iron hooves.
  - Head prop (`Head` bone, |X| <= 0.090): Miner's hard hat (amber-ochre shell + metallic
    copper ridge & rim) with a front-mounted glowing lantern/headlamp (metallic copper
    housing + bright warm glowing lens), embedded 5 mm into head crown.
  - Torso props (`pc.TORSO_BONES`, 0 Root weights):
      1. Leather utility belt around the midsection with a metallic brass/copper buckle
         on the right flank and a riveted leather-and-copper tool pouch on the left flank.
      2. Miniature pickaxe strapped diagonally across the upper back (forged metallic
         iron/steel head + hickory wood handle + twin embedded leather straps).
  - Leg props (`pc.LEG_BONE_GROUPS["FL"|"FR"|"BL"|"BR"]`): Metallic copper hoof guards/caps
    (metallic > 0.85) on all 4 legs, embedded 4-5 mm into each hoof/lower leg.

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 -P build_miner_lantern_pig.py -- --check-poke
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

sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "MinerLanternPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear

# Body palette — charcoal-grey miner coat + warm copper accents
COL_COAT = "#43454C"         # charcoal-grey miner coat
COL_SADDLE = "#2E3036"       # deeper slate-charcoal dorsal/crown
COL_BELLY = "#6A686E"        # soft warm ash-grey belly
COL_COPPER_ACC = "#B96E42"   # warm copper-bronze cheek/shoulder accent
COL_SNOUT = "#625854"        # warm charcoal-taupe snout
COL_NOSTRIL = "#231F1E"      # deep soot nostrils
COL_INNER_EAR = "#B07652"    # warm copper-tan inner ears
COL_EYE = "#1A1412"          # glossy dark obsidian eyes
COL_HOOF = "#29292E"         # dark iron-grey hooves
COL_TAIL = "#32333A"         # deep charcoal tail

# Prop palettes
COL_HAT_SHELL = "#D8962C"    # classic miner amber-ochre hard hat shell
COL_HAT_TRIM = "#C46D38"     # metallic copper-bronze hat ridge & rim
COL_COPPER = "#D47A42"       # metallic copper (hoof guards, lantern housing, rivets)
COL_BRASS = "#E0A442"        # metallic brass/copper belt buckle & clasp
COL_LENS_GLOW = "#FFF6B8"    # bright warm glowing lantern lens
COL_LEATHER = "#5A361E"      # rich worn saddle leather (belt, pouch, straps)
COL_LEATHER_DARK = "#3A2111" # stitched leather trim / shadow
COL_WOOD = "#84552E"         # hickory wood pickaxe handle
COL_STEEL = "#868F9B"        # forged metallic iron/steel pickaxe head

HAT_MAX_X = 0.088
HAT_EMBED = 0.005
BELT_EMBED = 0.010
HOOF_EMBED = 0.0045


# ---------------------------------------------------------------------------
# Geometry Helpers (Watertight Manifold + Outward Normals + Smart UV)
# ---------------------------------------------------------------------------
def _ensure_outward_normals_per_island(bm):
    """Guarantee positive signed volume (outward normals) on every closed connected island."""
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    vis = set()
    for v in bm.verts:
        if v.index in vis:
            continue
        st = [v]
        vis.add(v.index)
        comp = set()
        while st:
            c = st.pop()
            comp.add(c.index)
            for e in c.link_edges:
                o = e.other_vert(c)
                if o.index not in vis:
                    vis.add(o.index)
                    st.append(o)
        fs = [f for f in bm.faces if f.verts[0].index in comp]
        if not fs:
            continue
        bmesh.ops.recalc_face_normals(bm, faces=fs)
        vol = 0.0
        for f in fs:
            v0 = f.verts[0].co
            for k in range(1, len(f.verts) - 1):
                vol += v0.dot(f.verts[k].co.cross(f.verts[k + 1].co)) / 6.0
        if vol < 0.0:
            bmesh.ops.reverse_faces(bm, faces=fs)
    bm.normal_update()


def _finalize_prop_mesh(name, bm, ob_ref):
    _ensure_outward_normals_per_island(bm)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    prop = bpy.data.objects.new(name, me)
    for c in ob_ref.users_collection:
        c.objects.link(prop)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = prop
    prop.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    prop.select_set(False)
    return prop


def _cap_ring_fan(bm, ring, center_co, flip=False):
    cv = bm.verts.new(center_co)
    n = len(ring)
    for i in range(n):
        v1, v2 = ring[i], ring[(i + 1) % n]
        try:
            bm.faces.new((cv, v2, v1) if flip else (cv, v1, v2))
        except ValueError:
            pass
    return cv


def _bridge_rings(bm, ring_a, ring_b):
    n = len(ring_a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))


def _add_tube(bm, pts, rads, n_seg=10, oval=(1.0, 1.0), close_ends=True):
    """Build a twist-free watertight tube along `pts` with radii `rads`."""
    m = len(pts)
    tans = []
    for i in range(m):
        t = pts[1] - pts[0] if i == 0 else (pts[-1] - pts[-2] if i == m - 1 else pts[i + 1] - pts[i - 1])
        tans.append(t.normalized() if t.length > 1e-8 else Vector((0, 0, 1)))
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.85 else Vector((1, 0, 0))
    nv = (ref - tans[0] * ref.dot(tans[0])).normalized()
    frames = [(nv, tans[0].cross(nv).normalized())]
    for i in range(1, m):
        ax = tans[i - 1].cross(tans[i])
        if ax.length > 1e-7:
            ang = math.acos(max(-1.0, min(1.0, tans[i - 1].dot(tans[i]))))
            nv = (Matrix.Rotation(ang, 3, ax.normalized()) @ nv).normalized()
        nv = (nv - tans[i] * nv.dot(tans[i])).normalized()
        frames.append((nv, tans[i].cross(nv).normalized()))

    ox, oy = oval
    rings = []
    for p, r, (fn, fb) in zip(pts, rads, frames):
        ring = []
        for j in range(n_seg):
            a = 2.0 * math.pi * j / n_seg
            ring.append(bm.verts.new(p + (fn * (ox * math.cos(a)) + fb * (oy * math.sin(a))) * r))
        rings.append(ring)
    for k in range(m - 1):
        _bridge_rings(bm, rings[k], rings[k + 1])
    if close_ends:
        _cap_ring_fan(bm, rings[0], pts[0] - tans[0] * min(rads[0] * 0.25, 0.003), flip=True)
        _cap_ring_fan(bm, rings[-1], pts[-1] + tans[-1] * min(rads[-1] * 0.25, 0.003), flip=False)
    return rings


def _add_rounded_box(bm, center, ax_x, ax_y, ax_z, hx, hy, hz, bevel_w=0.003):
    """Create a clean right-handed beveled watertight box oriented along (ax_x, ax_y, ax_z)."""
    ax_x = ax_x.normalized()
    ax_y = ax_y.normalized()
    ax_z = ax_z.normalized()
    if ax_x.cross(ax_y).dot(ax_z) < 0.0:
        ax_y = -ax_y
    rot = Matrix((
        (ax_x.x, ax_y.x, ax_z.x, center.x),
        (ax_x.y, ax_y.y, ax_z.y, center.y),
        (ax_x.z, ax_y.z, ax_z.z, center.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co.x *= 2.0 * hx
        v.co.y *= 2.0 * hy
        v.co.z *= 2.0 * hz
        v.co = rot @ v.co
    edges = list({e for v in verts for e in v.link_edges})
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=1, affect="EDGES", clamp_overlap=True)
    return verts


# ---------------------------------------------------------------------------
# Prop 1: Miner's Hard Hat + Front Glowing Headlamp (Head, |X| <= 0.088)
# ---------------------------------------------------------------------------
def build_miner_hardhat(ob, body_bvh):
    cx, cy = 0.0, -0.285
    hit_c = body_bvh.ray_cast(Vector((cx, cy, 1.35)), Vector((0, 0, -1)), 1.0)
    if hit_c[0] is None:
        raise RuntimeError("Hard hat crown raycast missed")
    crown_z = hit_c[0].z

    n_seg = 28
    rx_base, ry_base = 0.075, 0.085
    rim_zs = []
    for i in range(n_seg):
        phi = 2.0 * math.pi * i / n_seg
        px = cx + rx_base * math.cos(phi)
        py = cy + ry_base * math.sin(phi)
        h = body_bvh.ray_cast(Vector((px, py, 1.35)), Vector((0, 0, -1)), 1.0)
        rim_zs.append((h[0].z if h[0] is not None else crown_z - 0.020) - HAT_EMBED)
    for _ in range(2):
        rim_zs = [0.25 * rim_zs[(i - 1) % n_seg] + 0.5 * rim_zs[i] + 0.25 * rim_zs[(i + 1) % n_seg]
                  for i in range(n_seg)]

    # Stations: (scale_x, scale_y, dz, dome_t, visor_ext)
    stations = [
        (0.94, 0.94, 0.000, 0.00, 0.000),  # embedded inner base
        (1.10, 1.10, 0.005, 0.00, 0.032),  # lower brim + front visor bill
        (1.11, 1.11, 0.015, 0.00, 0.034),  # upper brim edge
        (0.99, 1.00, 0.022, 0.08, 0.004),  # shell base above brim
        (0.96, 0.97, 0.038, 0.26, 0.000),  # lower helmet wall
        (0.87, 0.89, 0.056, 0.48, 0.000),  # mid dome
        (0.71, 0.74, 0.072, 0.68, 0.000),  # upper dome
        (0.46, 0.49, 0.083, 0.85, 0.000),  # crown top
        (0.18, 0.20, 0.089, 0.95, 0.000),  # apex ring
    ]

    bm = bmesh.new()
    rings = []
    for sx, sy, dz, dt, vext in stations:
        ring = []
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / n_seg
            cp, sp = math.cos(phi), math.sin(phi)
            # Front visor extension toward -Y (sp < 0)
            front_fac = max(0.0, -sp) ** 1.6
            # Center reinforcement ridge running front-to-back along X=0 on the dome
            ridge = 0.0075 * math.exp(-((cp / 0.17) ** 2)) * math.sin(math.pi * dt) if dt > 0.05 else 0.0
            px = cx + (rx_base * sx) * cp
            py = cy + (ry_base * sy) * sp - vext * front_fac
            z_rim = rim_zs[i] + dz
            z_lvl = (crown_z - 0.012) + dz * 1.02
            pz = z_rim * (1.0 - dt) + z_lvl * dt + ridge
            ring.append(bm.verts.new(Vector((px, py, pz))))
        rings.append(ring)

    for k in range(len(rings) - 1):
        _bridge_rings(bm, rings[k], rings[k + 1])

    avg_bot_z = sum(rim_zs) / len(rim_zs)
    _cap_ring_fan(bm, rings[0], Vector((cx, cy, avg_bot_z)), flip=True)
    top_z = max(v.co.z for v in rings[-1]) + 0.003
    _cap_ring_fan(bm, rings[-1], Vector((cx, cy, top_z)), flip=False)

    shell_end = len(bm.verts)

    # Front-mounted glowing headlamp: metallic copper cylindrical housing embedded into hat front
    lamp_y0 = cy - ry_base * 0.78
    lamp_z0 = crown_z + 0.025
    lamp_dir = Vector((0.0, -0.99, -0.14)).normalized()
    lamp_orig = Vector((0.0, lamp_y0, lamp_z0))
    housing_pts = [
        lamp_orig - lamp_dir * 0.006,  # embedded inside hard hat
        lamp_orig + lamp_dir * 0.006,
        lamp_orig + lamp_dir * 0.020,
        lamp_orig + lamp_dir * 0.026,
        lamp_orig + lamp_dir * 0.032,  # flared copper bezel lip
    ]
    housing_rads = [0.022, 0.024, 0.025, 0.029, 0.027]
    _add_tube(bm, housing_pts, housing_rads, n_seg=16, close_ends=True)
    housing_end = len(bm.verts)

    # Bright warm glowing lantern lens dome seated inside front bezel
    lens_pts = [
        lamp_orig + lamp_dir * 0.023,  # embedded 5 mm inside copper housing
        lamp_orig + lamp_dir * 0.031,
        lamp_orig + lamp_dir * 0.036,
        lamp_orig + lamp_dir * 0.039,
    ]
    lens_rads = [0.021, 0.022, 0.017, 0.008]
    _add_tube(bm, lens_pts, lens_rads, n_seg=16, close_ends=True)

    max_x = max(abs(v.co.x) for v in bm.verts)
    if max_x > HAT_MAX_X:
        raise RuntimeError(f"MinerHardHat exceeds ear clearance: |X|max={max_x:.4f} > {HAT_MAX_X}")

    brim_z_cut = avg_bot_z + 0.020
    prop = _finalize_prop_mesh("MinerHardHat", bm, ob)
    pc.assign_rigid_bone_weights(prop, "Head")
    tris = sum(len(p.vertices) - 2 for p in prop.data.polygons)
    print(f"@@HAT@@ crown_z={crown_z:.4f} top_z={top_z:.4f} max|X|={max_x:.4f} tris={tris}")
    return prop, shell_end, housing_end, brim_z_cut


# ---------------------------------------------------------------------------
# Prop 2: Leather Utility Belt + Front Brass Buckle + Flank Pouches (TORSO_BONES)
# ---------------------------------------------------------------------------
def build_utility_belt(ob, body_bvh, body_verts):
    # Horizontal barrel utility belt wrapping cleanly around chest, flanks, and rump:
    # Z ~ 0.41 at front chest (below snout Z>=0.52), Z ~ 0.47 on flanks, Z ~ 0.45 at rump (below tail Z>=0.55).
    # Stays well above Z=0.28 leg-weighted zone -> 0 leg clipping across Idle/Walk/HappyHop!
    belt_c = Vector((0.0, 0.02, 0.45))
    n_loop = 48
    n_sec = 10
    rad_out = 0.0185  # 37 mm total radial thickness: 10 mm embedded, 27 mm proud (0 body coplanar)
    half_h = 0.028    # 56 mm leather belt height
    up_v = Vector((0.0, 0.0, 1.0))

    surf_pts, surf_nrms, dirs = [], [], []
    for i in range(n_loop):
        th = 2.0 * math.pi * i / n_loop  # 0 = +X (left), pi/2 = +Y (rump), pi = -X (right), 3pi/2 = -Y (chest)
        dx, dy = math.cos(th), math.sin(th)
        z_target = 0.465 + 0.015 * (dx * dx) - 0.040 * max(0.0, -dy) - 0.015 * max(0.0, dy)
        d = Vector((dx, dy, 0.0)).normalized()
        dirs.append(d)
        # Sample across top, mid, and bottom of belt height and keep outermost contour so edges never dip inside chest
        best_hit, best_nrm, best_r = None, None, -1.0
        for dz in (-half_h, 0.0, half_h):
            orig = Vector((belt_c.x + dx * 0.90, belt_c.y + dy * 0.90, z_target + dz))
            h = body_bvh.ray_cast(orig, -d, 1.2)
            if h[0] is not None:
                r = (h[0].x - belt_c.x) * dx + (h[0].y - belt_c.y) * dy
                if r > best_r:
                    best_r = r
                    best_hit = Vector((h[0].x, h[0].y, z_target))
                    best_nrm = h[1].normalized()
        if best_hit is None:
            raise RuntimeError(f"Utility belt raycast missed at theta={math.degrees(th):.1f}")
        surf_pts.append(best_hit)
        # Blend horizontal radial direction with local body normal for smooth, non-clipping drape
        surf_nrms.append((d * 0.55 + best_nrm * 0.45).normalized())
    for _ in range(3):
        surf_pts = [
            surf_pts[(i - 1) % n_loop] * 0.25 + surf_pts[i] * 0.50 + surf_pts[(i + 1) % n_loop] * 0.25
            for i in range(n_loop)
        ]
        surf_nrms = [
            (surf_nrms[(i - 1) % n_loop] * 0.25 + surf_nrms[i] * 0.50 + surf_nrms[(i + 1) % n_loop] * 0.25).normalized()
            for i in range(n_loop)
        ]

    bm = bmesh.new()
    belt_rings = []
    for i in range(n_loop):
        n_out = surf_nrms[i]
        t_loop = (surf_pts[(i + 1) % n_loop] - surf_pts[(i - 1) % n_loop]).normalized()
        u_loc = n_out.cross(t_loop).normalized()
        if u_loc.z < 0.0:
            u_loc = -u_loc
        center = surf_pts[i] + n_out * (rad_out - BELT_EMBED)
        ring = []
        for j in range(n_sec):
            psi = 2.0 * math.pi * j / n_sec
            cp, sp = math.cos(psi), math.sin(psi)
            off_d = math.copysign(abs(cp) ** 0.72, cp) * rad_out
            off_z = math.copysign(abs(sp) ** 0.65, sp) * half_h
            ring.append(bm.verts.new(center + n_out * off_d + u_loc * off_z))
        belt_rings.append(ring)
    for i in range(n_loop):
        _bridge_rings(bm, belt_rings[i], belt_rings[(i + 1) % n_loop])

    # Twin leather miner utility pouches on left (+X, th=0) and right (-X, th=pi) flanks
    pouch_frames = []
    for idx_p in (0, n_loop // 2):
        d_p = dirs[idx_p]
        t_p = (surf_pts[(idx_p + 1) % n_loop] - surf_pts[(idx_p - 1) % n_loop]).normalized()
        pouch_c = surf_pts[idx_p] + d_p * 0.036 - up_v * 0.008
        _add_rounded_box(bm, pouch_c, d_p, t_p, up_v, 0.018, 0.042, 0.038, bevel_w=0.005)
        flap_c = pouch_c + d_p * 0.010 + up_v * 0.020
        _add_rounded_box(bm, flap_c, d_p, t_p, up_v, 0.015, 0.046, 0.020, bevel_w=0.004)
        pouch_frames.append((d_p, t_p, flap_c))
    leather_end = len(bm.verts)

    # Metallic brass/copper parts:
    # 1. Prominent ornate square brass buckle on the front chest (-Y, th=3*pi/2)
    #    Clear >= 2 mm on every axis from belt edges (±0.028) and between bars -> 0 z-fighting!
    idx_f = (3 * n_loop) // 4
    d_f = dirs[idx_f]
    t_f = (surf_pts[(idx_f + 1) % n_loop] - surf_pts[(idx_f - 1) % n_loop]).normalized()
    bk_c = surf_pts[idx_f] + d_f * 0.033
    _add_rounded_box(bm, bk_c + t_f * 0.038, d_f, t_f, up_v, 0.010, 0.009, 0.041, bevel_w=0.0025)
    _add_rounded_box(bm, bk_c - t_f * 0.038, d_f, t_f, up_v, 0.010, 0.009, 0.041, bevel_w=0.0025)
    _add_rounded_box(bm, bk_c + up_v * 0.035, d_f, t_f, up_v, 0.007, 0.033, 0.0055, bevel_w=0.0018)
    _add_rounded_box(bm, bk_c - up_v * 0.035, d_f, t_f, up_v, 0.007, 0.033, 0.0055, bevel_w=0.0018)
    _add_rounded_box(bm, bk_c + d_f * 0.005, d_f, t_f, up_v, 0.0038, 0.031, 0.0040, bevel_w=0.0012)

    # 2. Brass clasps on both flank tool pouches
    for d_p, t_p, flap_c in pouch_frames:
        clasp_c = flap_c + d_p * 0.015 - up_v * 0.015
        _add_rounded_box(bm, clasp_c, d_p, t_p, up_v, 0.007, 0.011, 0.013, bevel_w=0.0025)

    # 3. Brass rivets spaced around the belt
    for ang_deg in (45, 90, 135, 225, 315):
        idx = int(round((ang_deg / 360.0) * n_loop)) % n_loop
        d = dirs[idx]
        rv_c = surf_pts[idx] + d * (2.0 * rad_out - BELT_EMBED + 0.001)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0085, matrix=Matrix.Translation(rv_c))

    prop = _finalize_prop_mesh("UtilityBelt", bm, ob)
    pc.transfer_knn_weights(
        prop, ob, body_verts, allowed_bones=pc.TORSO_BONES,
        k=12, power=2.0, max_inf=4, fallback_bone="Spine",
    )
    tris = sum(len(p.vertices) - 2 for p in prop.data.polygons)
    print(f"@@BELT@@ verts={len(prop.data.vertices)} tris={tris} leather_end={leather_end}")
    return prop, leather_end


# ---------------------------------------------------------------------------
# Prop 3: Miniature Pickaxe Strapped to Back (TORSO_BONES, 0 Root weights)
# ---------------------------------------------------------------------------
def build_back_pickaxe(ob, body_bvh, body_verts):
    def _back_pt(x, y, lift):
        h = body_bvh.ray_cast(Vector((x, y, 1.35)), Vector((0, 0, -1)), 1.0)
        if h[0] is None:
            raise RuntimeError(f"Pickaxe back raycast missed at ({x}, {y})")
        return h[0] + h[1].normalized() * lift, h[0], h[1].normalized()

    # Diagonal handle across upper back (well clear of neck pitch at Y<0.04 and tail at Y>=0.45)
    p_butt, _, n_butt = _back_pt(0.112, 0.310, 0.038)
    p_head, _, n_head = _back_pt(-0.088, 0.060, 0.046)
    h_dir = (p_head - p_butt).normalized()
    h_up = (n_butt + n_head).normalized()
    h_side = h_dir.cross(h_up).normalized()
    h_up = h_side.cross(h_dir).normalized()

    bm = bmesh.new()

    # 1. Hickory wood handle (straight rigid shaft with subtle flared pommel & neck)
    n_h = 9
    h_pts, h_rads = [], []
    for i in range(n_h):
        t = i / (n_h - 1)
        pt = p_butt.lerp(p_head, t)
        # Ensure handle stays >= 30 mm above back surface everywhere
        loc, nrm, _, _ = body_bvh.find_nearest(pt)
        if loc is not None and (pt - loc).dot(nrm) < 0.030:
            pt = loc + nrm * 0.032
        r = 0.0155 if t < 0.08 else (0.0150 if t > 0.85 else 0.0130)
        h_pts.append(pt)
        h_rads.append(r)
    _add_tube(bm, h_pts, h_rads, n_seg=10, close_ends=True)
    wood_end = len(bm.verts)

    # 2. Twin leather mounting straps wrapping over the handle and embedding 6 mm into back
    for t_s in (0.28, 0.64):
        idx_f = t_s * (n_h - 1)
        i0 = min(int(idx_f), n_h - 2)
        frac = idx_f - i0
        hc = h_pts[i0].lerp(h_pts[i0 + 1], frac)
        strap_pts, strap_rads = [], []
        for s_k in range(9):
            u = -1.0 + 2.0 * (s_k / 8.0)  # -1..+1 across handle
            lat = u * 0.058
            p_raw = hc + h_side * lat + h_up * (0.016 * math.cos(math.pi * 0.5 * u))
            if abs(u) > 0.55:
                # Curve down and embed 6 mm inside body surface
                h_ray = body_bvh.ray_cast(p_raw + Vector((0, 0, 0.30)), Vector((0, 0, -1)), 0.7)
                if h_ray[0] is not None:
                    embed = -0.006 if abs(u) > 0.80 else 0.005
                    p_raw = h_ray[0] + h_ray[1].normalized() * embed
            strap_pts.append(p_raw)
            strap_rads.append(0.0115)
        _add_tube(bm, strap_pts, strap_rads, n_seg=8, oval=(1.45, 0.55), close_ends=True)
    strap_end = len(bm.verts)

    # 3. Forged metallic iron/steel pickaxe head (central collar + curved pick point & adze blade)
    head_c = h_pts[-2].lerp(h_pts[-1], 0.45)
    # Collar eye around handle
    _add_rounded_box(bm, head_c, h_side, h_dir, h_up, 0.024, 0.022, 0.020, bevel_w=0.003)

    # Curved pickaxe head arms extending along +h_side (pointed pick) and -h_side (chisel adze)
    for sign in (+1.0, -1.0):
        arm_pts, arm_rads = [], []
        n_a = 8
        for k in range(n_a):
            t = k / (n_a - 1)
            span = sign * (0.014 + 0.118 * t)
            # Arch gently downward & backward along back contour
            arch_dn = -0.028 * (t ** 1.7)
            sweep_bk = -0.016 * (t ** 1.5)
            pt = head_c + h_side * span + h_up * arch_dn + h_dir * sweep_bk
            # Keep blade comfortably outside body (>= 26 mm)
            loc, nrm, _, _ = body_bvh.find_nearest(pt)
            if loc is not None and (pt - loc).dot(nrm) < 0.026:
                pt = loc + nrm * 0.028
            arm_pts.append(pt)
            if sign > 0:
                # Pointed miner pick tine
                arm_rads.append(0.0185 * (1.0 - 0.82 * (t ** 1.15)))
            else:
                # Chisel/adze blade
                arm_rads.append(0.0185 * (1.0 - 0.48 * (t ** 1.1)))
        oval = (1.0, 0.85) if sign > 0 else (1.35, 0.42)
        _add_tube(bm, arm_pts, arm_rads, n_seg=8, oval=oval, close_ends=True)

    prop = _finalize_prop_mesh("BackPickaxe", bm, ob)
    pc.transfer_knn_weights(
        prop, ob, body_verts, allowed_bones=pc.TORSO_BONES,
        k=14, power=1.8, max_inf=4, fallback_bone="Spine",
    )
    tris = sum(len(p.vertices) - 2 for p in prop.data.polygons)
    print(f"@@PICKAXE@@ verts={len(prop.data.vertices)} tris={tris} wood_end={wood_end} strap_end={strap_end}")
    return prop, wood_end, strap_end


# ---------------------------------------------------------------------------
# Prop 4: Metallic Copper Hoof Guards on All 4 Legs (LEG_BONE_GROUPS)
# ---------------------------------------------------------------------------
def build_hoof_guards(ob, parts):
    # Build full-mesh BVH (body + hooves) to sample lower leg + hoof surface cleanly
    bm_all = bmesh.new()
    bm_all.from_mesh(ob.data)
    bm_all.normal_update()
    full_bvh = BVHTree.FromBMesh(bm_all)
    bm_all.free()

    # Map each hoof island to its leg key ("FL", "FR", "BL", "BR")
    hoof_map = {}
    for isl in parts["hoof_islands"]:
        c = isl["center"]
        key = ("F" if c.y < 0.0 else "B") + ("L" if c.x > 0.0 else "R")
        hoof_map[key] = isl

    if set(hoof_map.keys()) != {"FL", "FR", "BL", "BR"}:
        raise RuntimeError(f"Expected 4 hoof islands, found {sorted(hoof_map.keys())}")

    # Collect body + hoof verts per leg quadrant for isolated kNN weight transfer
    all_verts = list(range(len(ob.data.vertices)))
    guards = []
    n_seg = 16
    # Outer profile stations: (z, radial_offset_outside_surface)
    # Inner wall embedded 4.5 mm inside leg/hoof; bottom at Z=0.022 (safely above Z=0.000 ground)
    outer_prof = [
        (0.022, -HOOF_EMBED),     # 0: bottom inner embedded
        (0.024,  0.0110),         # 1: bottom outer bevel
        (0.036,  0.0135),         # 2: lower copper rim flare
        (0.058,  0.0115),         # 3: lower cuff waist
        (0.072,  0.0145),         # 4: central armored rib ridge
        (0.088,  0.0115),         # 5: upper cuff waist
        (0.108,  0.0140),         # 6: upper flared copper collar rim
        (0.118,  0.0080),         # 7: top bevel lip
        (0.114, -HOOF_EMBED),     # 8: top inner embedded
        (0.068, -HOOF_EMBED),     # 9: mid inner embedded (closes watertight loop)
    ]

    for leg_key in ("FL", "FR", "BL", "BR"):
        isl = hoof_map[leg_key]
        cx, cy = isl["center"].x, isl["center"].y

        # Sample surface radius at each (z, theta)
        bm = bmesh.new()
        rings = []
        for z_val, r_off in outer_prof:
            ring = []
            for j in range(n_seg):
                th = 2.0 * math.pi * j / n_seg
                dx, dy = math.cos(th), math.sin(th)
                ray_orig = Vector((cx + dx * 0.22, cy + dy * 0.22, z_val))
                ray_dir = Vector((-dx, -dy, 0.0))
                hit = full_bvh.ray_cast(ray_orig, ray_dir, 0.30)
                if hit[0] is not None:
                    r_surf = math.hypot(hit[0].x - cx, hit[0].y - cy)
                    r_surf = max(0.045, min(0.095, r_surf))
                else:
                    r_surf = 0.068
                rad = max(0.025, r_surf + r_off)
                ring.append(bm.verts.new(Vector((cx + dx * rad, cy + dy * rad, z_val))))
            rings.append(ring)

        # Bridge cyclically to form a closed watertight copper cuff torus
        for k in range(len(rings)):
            _bridge_rings(bm, rings[k], rings[(k + 1) % len(rings)])

        # Add 4 small decorative copper studs on the central rib band (Z=0.072)
        for j_stud in (0, 4, 8, 12):
            th = 2.0 * math.pi * j_stud / n_seg
            dx, dy = math.cos(th), math.sin(th)
            p_rib = rings[4][j_stud].co + Vector((dx * 0.002, dy * 0.002, 0.0))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0065, matrix=Matrix.Translation(p_rib))

        prop = _finalize_prop_mesh(f"HoofGuard_{leg_key}", bm, ob)
        # Filter source verts to this leg's quadrant & Z <= 0.28 for crisp isolated per-leg kNN
        sx = 1.0 if leg_key[1] == "L" else -1.0
        sy = -1.0 if leg_key[0] == "F" else 1.0
        leg_src = [
            vi for vi in all_verts
            if ob.data.vertices[vi].co.z <= 0.28
            and ob.data.vertices[vi].co.x * sx > 0.02
            and ob.data.vertices[vi].co.y * sy > 0.02
        ]
        pc.transfer_knn_weights(
            prop, ob, leg_src, allowed_bones=pc.LEG_BONE_GROUPS[leg_key],
            k=10, power=2.0, max_inf=4, fallback_bone=f"Hoof_{leg_key}",
        )
        tris = sum(len(p.vertices) - 2 for p in prop.data.polygons)
        print(f"@@HOOF_{leg_key}@@ center=({cx:.3f},{cy:.3f}) tris={tris}")
        guards.append(prop)

    return guards


# ---------------------------------------------------------------------------
# Color Attributes (PartBase, PartMask, IslandMask, PropData)
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts, ranges):
    """Paint unified Face-Corner Color Attributes:
      - PartBase   : RGB = linear base albedo, A = base roughness
      - PartMask   : R = fur/coat noise gate, G = snout, B = inner ear, A = 1
      - IslandMask : R = body, G = ear_l, B = ear_r, A = tail
      - PropData   : R = Metallic (0.0 dielectric .. 0.94 metal),
                     G = Emissive/glow lamp lens mask,
                     B = Leather/wood/hat micro-bump gate (0.5=leather/wood, 1.0=metal/hat),
                     A = Prop flag (1.0=prop, 0.0=base pig)
    """
    me = ob.data
    old = me.color_attributes.get("PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))] if old else None

    for a in list(me.color_attributes):
        me.color_attributes.remove(a)

    a_base = me.color_attributes.new("PartBase", "FLOAT_COLOR", "CORNER")
    a_mask = me.color_attributes.new("PartMask", "FLOAT_COLOR", "CORNER")
    a_isl = me.color_attributes.new("IslandMask", "FLOAT_COLOR", "CORNER")
    a_prop = me.color_attributes.new("PropData", "FLOAT_COLOR", "CORNER")

    snout_v = parts["snout"]["verts"]
    ear_v = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    ear_l = parts["ear_l"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]
    coat = L(COL_COAT)[:3]

    hat_s, hat_shell_e, hat_house_e, hat_e, brim_z_cut = ranges["hat"]
    belt_s, belt_leath_e, belt_e = ranges["belt"]
    pick_s, pick_wood_e, pick_strap_e, pick_e = ranges["pick"]
    hoof_s = ranges["hoof_start"]

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0] if orig_mask else (1, 1, 0, 1)
        pdata = (0.0, 0.0, 0.0, 0.0)
        if v0 >= hoof_s:
            # Metallic copper hoof guards (metallic > 0.85)
            base = (*L(COL_COPPER)[:3], 0.26)
            mask, isl, pdata = (0, 0, 0, 1), (0, 0, 0, 0), (0.92, 0.0, 1.0, 1.0)
        elif pick_s <= v0 < pick_e:
            if v0 < pick_wood_e:
                base = (*L(COL_WOOD)[:3], 0.68)
                pdata = (0.0, 0.0, 0.5, 1.0)
            elif v0 < pick_strap_e:
                base = (*L(COL_LEATHER)[:3], 0.64)
                pdata = (0.0, 0.0, 0.5, 1.0)
            else:
                # Metallic forged steel pickaxe head
                base = (*L(COL_STEEL)[:3], 0.28)
                pdata = (0.92, 0.0, 1.0, 1.0)
            mask, isl = (0, 0, 0, 1), (0, 0, 0, 0)
        elif belt_s <= v0 < belt_e:
            if v0 < belt_leath_e:
                base = (*L(COL_LEATHER)[:3], 0.62)
                pdata = (0.0, 0.0, 0.5, 1.0)
            else:
                # Metallic brass/copper buckle, pouch clasp, rivets
                base = (*L(COL_BRASS)[:3], 0.24)
                pdata = (0.92, 0.0, 1.0, 1.0)
            mask, isl = (0, 0, 0, 1), (0, 0, 0, 0)
        elif hat_s <= v0 < hat_e:
            if v0 >= hat_house_e:
                # Bright warm glowing lantern lens
                base = (*L(COL_LENS_GLOW)[:3], 0.10)
                pdata = (0.0, 1.0, 0.0, 1.0)
            elif v0 >= hat_shell_e:
                # Metallic copper headlamp housing
                base = (*L(COL_COPPER)[:3], 0.25)
                pdata = (0.90, 0.0, 1.0, 1.0)
            else:
                avg_z = sum(me.vertices[vi].co.z for vi in poly.vertices) / len(poly.vertices)
                avg_x = abs(sum(me.vertices[vi].co.x for vi in poly.vertices) / len(poly.vertices))
                if avg_z <= brim_z_cut or avg_x <= 0.014:
                    # Metallic copper brim trim & center reinforcement ridge
                    base = (*L(COL_HAT_TRIM)[:3], 0.30)
                    pdata = (0.88, 0.0, 1.0, 1.0)
                else:
                    # Classic miner amber-ochre hard hat shell
                    base = (*L(COL_HAT_SHELL)[:3], 0.36)
                    pdata = (0.12, 0.0, 0.2, 1.0)
            mask, isl = (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in eye_v:
            base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*L(COL_HOOF)[:3], 0.38), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.48), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.62), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*coat, 0.60), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*L(COL_TAIL)[:3], 0.58), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*coat, 0.62), (1, 0, 0, 1), (1, 0, 0, 0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
            a_prop.data[li].color = pdata
    me.update()


# ---------------------------------------------------------------------------
# Procedural Lookdev Material (Charcoal + Copper Accents + Full Metallic PBR)
# ---------------------------------------------------------------------------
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


def ellipsoid(nodes, links, pos, center, radii, edge_in=0.50, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def build_material():
    mat = bpy.data.materials.new(f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (2800, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (3150, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1900, 0)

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

    attr_base = attr("PartBase", (-1600, 760))
    sep_mask = sep(attr("PartMask", (-1600, 500)), (-1380, 500))
    sep_isl = sep(attr("IslandMask", (-1600, 240)), (-1380, 240))
    sep_prop = sep(attr("PropData", (-1600, -20)), (-1380, -20))
    body = sep_isl.outputs["Red"]
    metallic_attr = sep_prop.outputs["Red"]
    glow_mask = sep_prop.outputs["Green"]
    bump_gate = sep_prop.outputs["Blue"]

    # Symmetrical object coords for bilateral body markings
    sxyz = nodes.new("ShaderNodeSeparateXYZ")
    sxyz.location = (-1600, -300)
    links.new(tc.outputs["Object"], sxyz.inputs["Vector"])
    ax = nodes.new("ShaderNodeMath")
    ax.operation = "ABSOLUTE"
    ax.location = (-1380, -240)
    links.new(sxyz.outputs["X"], ax.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1160, -240)
    links.new(ax.outputs["Value"], sym.inputs["X"])
    links.new(sxyz.outputs["Y"], sym.inputs["Y"])
    links.new(sxyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    col = attr_base.outputs["Color"]

    # 1. Deeper slate-charcoal dorsal/crown shading
    saddle = ellipsoid(nodes, links, sym_v, (0.0, 0.08, 0.80), (0.30, 0.52, 0.24), 0.35, 1.0, 0.78, (-740, 820))
    saddle = pc.mul_math(nodes, links, saddle, body, (-100, 820))
    col = pc.mix_rgba(nodes, links, saddle, col, L(COL_SADDLE), (220, 760))

    # 2. Warm ash-grey belly
    belly = ellipsoid(nodes, links, sym_v, (0.0, 0.05, 0.22), (0.22, 0.48, 0.18), 0.42, 1.0, 0.90, (-740, 520))
    belly = pc.mul_math(nodes, links, belly, body, (-100, 520))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (520, 700))

    # 3. Warm copper-accented cheeks & subtle shoulder/flank glow
    cheek = ellipsoid(nodes, links, sym_v, (0.205, -0.445, 0.565), (0.085, 0.085, 0.070), 0.12, 1.0, 0.68, (-740, 220))
    cheek = pc.mul_math(nodes, links, cheek, body, (-100, 220))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_COPPER_ACC), (820, 640))

    shoulder = ellipsoid(nodes, links, sym_v, (0.26, -0.14, 0.58), (0.14, 0.16, 0.14), 0.25, 1.0, 0.28, (-740, -60))
    shoulder = pc.mul_math(nodes, links, shoulder, body, (-100, -60))
    col = pc.mix_rgba(nodes, links, shoulder, col, L(COL_COPPER_ACC), (1120, 580))

    # 4. Warm copper-tan inner ears
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (1420, 520))

    # 5. Subtle leather grain / wood grain darkening on leather & wood props (bump_gate ~ 0.5)
    n_grain = nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = 42.0
    n_grain.inputs["Detail"].default_value = 6.0
    n_grain.inputs["Roughness"].default_value = 0.62
    n_grain.location = (-800, -560)
    links.new(tc.outputs["Object"], n_grain.inputs["Vector"])
    is_org = _smooth(nodes, links, bump_gate, 0.35, 0.65, 1.0, 0.0, (-800, -760))
    is_org2 = _smooth(nodes, links, bump_gate, 0.30, 0.45, 0.0, 1.0, (-800, -920))
    org_mask = pc.mul_math(nodes, links, is_org, is_org2, (-560, -820))
    grain_dark = pc.mul_math(nodes, links, _smooth(nodes, links, n_grain.outputs["Fac"], 0.35, 0.72, 0.0, 0.38, (-560, -560)), org_mask, (-320, -680))
    col = pc.mix_rgba(nodes, links, grain_dark, col, L(COL_LEATHER_DARK), (1720, 460))

    links.new(col, bsdf.inputs["Base Color"])
    links.new(metallic_attr, bsdf.inputs["Metallic"])

    # Roughness micro-variation (coat & metal brushed patina)
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 38.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1300, -560)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.04
    rmap.inputs["To Max"].default_value = 0.04
    rmap.location = (1540, -560)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (1900, -520)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmap.outputs["Result"], radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])

    # Tactile normal bump for leather/wood & hammered copper/steel
    bump_h = pc.mul_math(nodes, links, n_grain.outputs["Fac"], bump_gate, (1580, -960))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.003
    bump.location = (2020, -960)
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Subtle warm emission on headlamp lens in Lookdev
    if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = L(COL_LENS_GLOW)
        em_str = pc.mul_math(nodes, links, glow_mask, 2.2, (2300, -200), clamp=False)
        links.new(em_str, bsdf.inputs["Emission Strength"])

    return mat


# ---------------------------------------------------------------------------
# Main Build & Animated Pose Clearance Verification
# ---------------------------------------------------------------------------
def build():
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_verts = sorted(parts["body"]["verts"])
    body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])
    n_base_verts = len(ob.data.vertices)
    n_base_polys = len(ob.data.polygons)

    hat_ob, hat_shell_rel, hat_house_rel, brim_z_cut = build_miner_hardhat(ob, body_bvh)
    belt_ob, belt_leath_rel = build_utility_belt(ob, body_bvh, body_verts)
    pick_ob, pick_wood_rel, pick_strap_rel = build_back_pickaxe(ob, body_bvh, body_verts)
    hoof_obs = build_hoof_guards(ob, parts)

    all_props = [hat_ob, belt_ob, pick_ob] + hoof_obs

    # Track vertex index ranges after join (Blender preserves object order in join)
    cur = n_base_verts
    hat_s = cur
    hat_shell_e = hat_s + hat_shell_rel
    hat_house_e = hat_s + hat_house_rel
    cur += len(hat_ob.data.vertices)
    hat_e = cur

    belt_s = cur
    belt_leath_e = belt_s + belt_leath_rel
    cur += len(belt_ob.data.vertices)
    belt_e = cur

    pick_s = cur
    pick_wood_e = pick_s + pick_wood_rel
    pick_strap_e = pick_s + pick_strap_rel
    cur += len(pick_ob.data.vertices)
    pick_e = cur

    hoof_start = cur
    ranges = {
        "hat": (hat_s, hat_shell_e, hat_house_e, hat_e, brim_z_cut),
        "belt": (belt_s, belt_leath_e, belt_e),
        "pick": (pick_s, pick_wood_e, pick_strap_e, pick_e),
        "hoof_start": hoof_start,
    }

    pc.pack_props_uv_atlas(ob, all_props)
    pc.join_props_and_normalize_weights(ob, all_props, limit=4)

    paint_color_attributes(ob, parts, ranges)
    ob.data.materials.clear()
    ob.data.materials.append(build_material())
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    info = {
        "ok": True, "saved": OUT_BLEND, "mesh": ob.name, "armature": arm.name,
        "tris": tris,
        "materials": [m.name for m in ob.data.materials],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "actions": sorted(a.name for a in bpy.data.actions),
    }
    print("@@BUILD@@" + json.dumps(info))
    if tris > 20000:
        raise RuntimeError(f"Tri budget exceeded: {tris} > 20000")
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
            bbox_filter=((-0.42, 0.42), (-0.50, 0.45), (0.00, 1.30)),
        )
        print("@@POKE@@" + json.dumps(rep))
        if not rep["pass"]:
            raise SystemExit("pose poke-through detected")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
