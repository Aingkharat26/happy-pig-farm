"""Build RainbowNebulaPig (Legendary 4/4, Panel D) from read-only NormalPig.blend.

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/pigs/RainbowNebulaPig/scripts/build_rainbow_nebula_pig.py -- --check-poke [--preview]
"""
import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "RainbowNebulaPig"
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, f"{SPECIES}.blend")


# ---------------------------------------------------------------------------
# Surface Query & Smooth Sculpted Geometry Helpers
# ---------------------------------------------------------------------------
def _surface_z(body_bvh, x, y, default_z=0.85):
    """Ray-cast straight down onto body-only BVH to measure exact pig back/crown Z."""
    hit, _nrm, _idx, _dist = body_bvh.ray_cast(Vector((x, y, 1.35)), Vector((0.0, 0.0, -1.0)), 1.40)
    if hit is not None:
        return hit.z
    loc, _nrm, _idx, _dist = body_bvh.find_nearest(Vector((x, y, default_z)))
    return loc.z if loc is not None else default_z


def _cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u ** 3) * p0 + 3.0 * (u ** 2) * t * p1 + 3.0 * u * (t ** 2) * p2 + (t ** 3) * p3


def _eval_frames(pts):
    """Compute smooth right/up cross-section frames along a 3D polyline."""
    n = len(pts)
    frames = []
    up_hint = Vector((0.0, 0.0, 1.0))
    for i in range(n):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        right = tan.cross(up_hint)
        if right.length < 1e-4:
            right = Vector((1.0, 0.0, 0.0))
        else:
            right.normalize()
        up = right.cross(tan).normalized()
        frames.append((tan, right, up))
    return frames


def _build_wave_lock_object(
    name,
    stations,
    segs=14,
    crest_pinch=0.26,
    pig_col=None,
    prop_channel="mane",
):
    """Build a closed, manifold, smoothly sculpted wave lock mesh with clean UV and PropData.

    `stations`: list of `(Vector(x,y,z), rx, rz, roll_rad, grad_t)`.
    """
    pts = [s[0] for s in stations]
    frames = _eval_frames(pts)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rings = []
    n_st = len(stations)
    for i, ((pos, rx, rz, roll, _gt), (_tan, right, up)) in enumerate(zip(stations, frames)):
        cr, sr = math.cos(roll), math.sin(roll)
        r_vec = right * cr + up * sr
        u_vec = -right * sr + up * cr
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            ca, sa = math.cos(ang), math.sin(ang)
            # Stylized sculpted wave-crest pinch on upper lobe, plump rounded root below
            pinch = 1.0 - crest_pinch * (max(sa, 0.0) ** 1.55)
            wave_rib = 1.0 + 0.045 * math.sin(3.0 * ang) * max(sa, 0.0)
            lx = ca * rx * pinch * wave_rib
            lz = sa * rz * (1.08 if sa > 0.0 else 0.94)
            v = bm.verts.new(pos + r_vec * lx + u_vec * lz)
            ring.append(v)
        rings.append(ring)

    # Rounded non-degenerate start & end dome tip vertices
    tan0 = frames[0][0]
    tan1 = frames[-1][0]
    tip_start = bm.verts.new(pts[0] - tan0 * max(stations[0][1] * 0.75, 0.0045))
    tip_end = bm.verts.new(pts[-1] + tan1 * max(stations[-1][1] * 0.85, 0.0055))

    # Build side quads with non-overlapping UVs in [0.02, 0.98] x [0.05, 0.95]
    v_min, v_max = 0.06, 0.94
    for i in range(n_st - 1):
        v0 = v_min + (v_max - v_min) * (i / (n_st - 1))
        v1 = v_min + (v_max - v_min) * ((i + 1) / (n_st - 1))
        for j in range(segs):
            jn = (j + 1) % segs
            u0 = 0.02 + 0.96 * (j / segs)
            u1 = 0.02 + 0.96 * ((j + 1) / segs)
            f = bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
            f.smooth = True
            uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    # End caps (clean triangles with non-zero UV area)
    for j in range(segs):
        jn = (j + 1) % segs
        u0 = 0.02 + 0.96 * (j / segs)
        u1 = 0.02 + 0.96 * ((j + 1) / segs)
        um = 0.5 * (u0 + u1)

        f0 = bm.faces.new((tip_start, rings[0][jn], rings[0][j]))
        f0.smooth = True
        for loop, uv in zip(f0.loops, ((um, 0.015), (u1, v_min), (u0, v_min))):
            loop[uv_layer].uv = uv

        f1 = bm.faces.new((tip_end, rings[-1][j], rings[-1][jn]))
        f1.smooth = True
        for loop, uv in zip(f1.loops, ((um, 0.985), (u0, v_max), (u1, v_max))):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    vert_grad = {tip_start.index: stations[0][4], tip_end.index: stations[-1][4]}
    for i, ring in enumerate(rings):
        gt = stations[i][4]
        for v in ring:
            vert_grad[v.index] = gt

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.update()

    ob = bpy.data.objects.new(name, me)
    if pig_col is not None:
        pig_col.objects.link(ob)

    # Store gradient metadata on mesh custom property for post-join attribute painting
    ob["_grad_list"] = [float(vert_grad.get(i, 0.5)) for i in range(len(me.vertices))]
    ob["_prop_kind"] = prop_channel
    return ob


# ---------------------------------------------------------------------------
# Sculpt 3D Nebula Mane (Layered Wavy Cosmic Mane — Panel D)
# ---------------------------------------------------------------------------
def build_nebula_mane(body_bvh, pig_col):
    """Sculpt 6 layered wavy 3D Nebula Mane locks embedded 4-6mm into forehead/neck/back.

    Sculpted with lush billowing cyan forehead wave, smooth crest flowing continuously over
    the neck dip, and gracefully upturned cosmic flame-wave magenta tips matching Panel D.
    Strictly respects |X| <= 0.085 in ear clearance zone Y in [-0.46, -0.17] so animated
    ears (|X| >= 0.0864 across Idle/Walk/HappyHop) never clip.
    Returns `(mane_objects, crown_crest_top_z_at_anchor)`.
    """
    mane_obs = []
    anchor_y = -0.220
    anchor_crest_top_z = 1.045

    # --- Lock 1: Main Central Nebula Wave (billowy cyan crown -> high flowing neck crest -> upturned magenta curl) ---
    # Notice `rz` expands gracefully over the neck dip (Y=-0.12..+0.08) so the top silhouette flows in one silky S-curve!
    main_spec = [
        # (y, x_sway, rx, rz, embed_or_lift, grad_t)  embed > 0 below surface; < 0 lifted above
        (-0.468,  0.000, 0.022, 0.018,  0.005, 0.00),
        (-0.442,  0.000, 0.052, 0.040,  0.006, 0.04),
        (-0.405,  0.000, 0.068, 0.056,  0.006, 0.09),
        (-0.358,  0.000, 0.072, 0.060,  0.006, 0.16),
        (-0.305,  0.000, 0.068, 0.056,  0.006, 0.25),
        (-0.250,  0.000, 0.062, 0.053,  0.006, 0.34),
        (-0.220,  0.000, 0.060, 0.052,  0.006, 0.39),
        (-0.170,  0.000, 0.058, 0.056,  0.006, 0.47),
        (-0.110,  0.000, 0.056, 0.064,  0.006, 0.56),
        (-0.045,  0.002, 0.052, 0.068,  0.006, 0.65),
        ( 0.020,  0.005, 0.046, 0.062,  0.005, 0.73),
        ( 0.085,  0.008, 0.038, 0.050, -0.006, 0.81),
        ( 0.145,  0.006, 0.030, 0.038, -0.030, 0.88),
        ( 0.200,  0.000, 0.021, 0.027, -0.068, 0.93),
        ( 0.242, -0.006, 0.013, 0.016, -0.114, 0.97),
        ( 0.268, -0.010, 0.006, 0.008, -0.155, 1.00),
    ]
    main_stations = []
    for y, x_sway, rx, rz, emb, gt in main_spec:
        zs = _surface_z(body_bvh, x_sway, y, default_z=0.84)
        z_cen = zs + rz * 0.94 - emb
        if abs(y - anchor_y) < 0.005:
            anchor_crest_top_z = z_cen + rz * 1.06
        main_stations.append((Vector((x_sway, y, z_cen)), rx, rz, 0.0, gt))
    mane_obs.append(_build_wave_lock_object("Mane_Main", main_stations, segs=16, crest_pinch=0.18, pig_col=pig_col))

    # --- Locks 2 & 3: Flanking Billowy Crown-to-Upper-Back Sweeping Wave Curls (Left & Right) ---
    # Strictly |x| + rx <= 0.082 inside ear zone Y in [-0.44, -0.17], then curves gracefully up & out!
    flank_spec = [
        # (y, x_mag, rx, rz, emb, roll_deg, grad_t)
        (-0.420, 0.038, 0.016, 0.015,  0.005,  14.0, 0.06),
        (-0.375, 0.046, 0.030, 0.032,  0.006,  18.0, 0.14),
        (-0.315, 0.050, 0.032, 0.038,  0.006,  20.0, 0.24),
        (-0.245, 0.050, 0.032, 0.038,  0.006,  20.0, 0.35),
        (-0.175, 0.052, 0.033, 0.042,  0.006,  22.0, 0.45),
        (-0.105, 0.062, 0.035, 0.048,  0.006,  24.0, 0.56),
        (-0.035, 0.072, 0.033, 0.046,  0.005,  26.0, 0.67),
        ( 0.035, 0.078, 0.028, 0.038,  0.001,  28.0, 0.77),
        ( 0.098, 0.080, 0.022, 0.030, -0.020,  26.0, 0.86),
        ( 0.148, 0.076, 0.014, 0.020, -0.058,  22.0, 0.94),
        ( 0.180, 0.068, 0.006, 0.009, -0.102,  16.0, 1.00),
    ]
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        st = []
        for y, xm, rx, rz, emb, rdeg, gt in flank_spec:
            x = sgn * xm
            zs = _surface_z(body_bvh, x, y, default_z=0.83)
            z_cen = zs + rz * 0.90 - emb
            st.append((Vector((x, y, z_cen)), rx, rz, sgn * math.radians(rdeg), gt))
        mane_obs.append(_build_wave_lock_object(f"Mane_Flank_{side}", st, segs=12, crest_pinch=0.20, pig_col=pig_col))

    # --- Locks 4 & 5: Rear Upturned Swirling Magenta Flame-Wave Locks (behind ears, upper back) ---
    rear_spec = [
        # (y, x_mag, rx, rz, emb, roll_deg, grad_t)
        (-0.125, 0.076, 0.015, 0.015,  0.005,  30.0, 0.50),
        (-0.075, 0.092, 0.026, 0.028,  0.006,  32.0, 0.60),
        (-0.010, 0.106, 0.028, 0.032,  0.005,  34.0, 0.71),
        ( 0.055, 0.114, 0.024, 0.028, -0.002,  34.0, 0.81),
        ( 0.112, 0.116, 0.018, 0.022, -0.024,  30.0, 0.90),
        ( 0.155, 0.108, 0.012, 0.014, -0.058,  26.0, 0.96),
        ( 0.184, 0.098, 0.006, 0.007, -0.092,  22.0, 1.00),
    ]
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        st = []
        for y, xm, rx, rz, emb, rdeg, gt in rear_spec:
            x = sgn * xm
            zs = _surface_z(body_bvh, x, y, default_z=0.79)
            z_cen = zs + rz * 0.88 - emb
            st.append((Vector((x, y, z_cen)), rx, rz, sgn * math.radians(rdeg), gt))
        mane_obs.append(_build_wave_lock_object(f"Mane_Rear_{side}", st, segs=12, crest_pinch=0.22, pig_col=pig_col))

    # --- Lock 6: Plush Billowy Aqua Forelock Cushion Wave (gives Panel D's wide dreamy cyan forehead mane!) ---
    fore_spec = [
        (-0.482, 0.024, 0.018, 0.005, 0.00),
        (-0.448, 0.058, 0.040, 0.006, 0.02),
        (-0.398, 0.074, 0.052, 0.006, 0.06),
        (-0.340, 0.072, 0.052, 0.005, 0.12),
        (-0.282, 0.056, 0.044, 0.005, 0.20),
        (-0.232, 0.026, 0.026, 0.005, 0.28),
    ]
    fore_st = []
    for y, rx, rz, emb, gt in fore_spec:
        zs = _surface_z(body_bvh, 0.0, y, default_z=0.92)
        lift = 0.010 * math.sin(max(0.0, min(1.0, (y + 0.482) / 0.250)) * math.pi)
        z_cen = zs + rz * 0.92 - emb + lift
        fore_st.append((Vector((0.0, y, z_cen)), rx, rz, 0.0, gt))
    mane_obs.append(_build_wave_lock_object("Mane_Forelock", fore_st, segs=14, crest_pinch=0.10, pig_col=pig_col))

    return mane_obs, anchor_crest_top_z


# ---------------------------------------------------------------------------
# Sculpt 3D Nebula Halo Ring + Thin Anchoring Stalk (0 Floating Islands)
# ---------------------------------------------------------------------------
def build_nebula_halo(anchor_crest_top_z, pig_col):
    """Build smooth 3D Nebula Halo Torus + slender curved stalk embedded 4-5mm into mane crest.

    Both torus and stalk live in one clean manifold mesh object with disjoint UV regions
    and Head = 1.0 rigid rigging. Torus overlaps stalk AND stalk embeds 5mm into the crown
    mane crest (Head = 1.0) -> 0 floating islands and 0 animated separation/clipping.
    """
    halo_center = Vector((0.0, -0.305, 1.124))
    rx_maj, ry_maj = 0.172, 0.158
    r_hor, r_ver = 0.0225, 0.0185
    tilt_x = math.radians(-4.5)  # Subtle graceful Panel D floating tilt
    rot_m = Matrix.Rotation(tilt_x, 3, "X")

    n_maj, n_min = 44, 14
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Smooth Halo Torus Ring (UV V in [0.02, 0.74])
    torus_rings = []
    torus_grads = {}
    for i in range(n_maj):
        theta = 2.0 * math.pi * i / n_maj
        ct, st = math.cos(theta), math.sin(theta)
        # Centerline point in local ring frame (theta=0 is +X, pi/2 is +Y rear, -pi/2 is -Y front)
        p_loc = Vector((rx_maj * ct, ry_maj * st, 0.0))
        rad_dir = Vector((ct, st, 0.0)).normalized()
        up_dir = Vector((0.0, 0.0, 1.0))

        # Smooth lavender <-> aqua gradient around the halo ring
        grad_t = 0.5 + 0.5 * math.sin(theta - 0.6)
        ring = []
        for j in range(n_min):
            phi = 2.0 * math.pi * j / n_min
            cp, sp = math.cos(phi), math.sin(phi)
            off = rad_dir * (r_hor * cp) + up_dir * (r_ver * sp)
            w_pt = halo_center + rot_m @ (p_loc + off)
            v = bm.verts.new(w_pt)
            ring.append(v)
            torus_grads[v] = grad_t
        torus_rings.append(ring)

    for i in range(n_maj):
        inext = (i + 1) % n_maj
        u0 = 0.02 + 0.96 * (i / n_maj)
        u1 = 0.02 + 0.96 * ((i + 1) / n_maj)
        for j in range(n_min):
            jnext = (j + 1) % n_min
            v0 = 0.02 + 0.72 * (j / n_min)
            v1 = 0.02 + 0.72 * ((j + 1) / n_min)
            f = bm.faces.new((
                torus_rings[i][j],
                torus_rings[inext][j],
                torus_rings[inext][jnext],
                torus_rings[i][jnext],
            ))
            f.smooth = True
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_layer].uv = uv

    # 2. Thin Curved Anchor Stalk (UV V in [0.78, 0.98], disjoint from torus!)
    # Connects rear halo centerline (embedded inside torus tube) down 5mm inside mane crest
    rear_halo_center = halo_center + rot_m @ Vector((0.0, ry_maj, 0.0))
    p_bot = Vector((0.0, -0.220, anchor_crest_top_z - 0.005))  # 5mm inside crown mane crest
    p_top = Vector((0.0, rear_halo_center.y, rear_halo_center.z - 0.001))  # centered inside rear halo tube
    p_c1 = Vector((0.0, -0.212, p_bot.z + 0.030))
    p_c2 = Vector((0.0, rear_halo_center.y - 0.008, p_top.z - 0.026))

    n_srings = 10
    s_segs = 10
    stalk_pts = [_cubic_bezier(p_bot, p_c1, p_c2, p_top, k / (n_srings - 1)) for k in range(n_srings)]
    s_frames = _eval_frames(stalk_pts)
    s_rings = []
    for k, (pt, (_tan, right, up)) in enumerate(zip(stalk_pts, s_frames)):
        tk = k / (n_srings - 1)
        # Delicate slender nebula tether (5.5mm waist, 7.2mm root/top)
        rad = 0.0072 - 0.0017 * math.sin(tk * math.pi)
        ring = []
        for j in range(s_segs):
            ang = 2.0 * math.pi * j / s_segs
            v = bm.verts.new(pt + (right * math.cos(ang) + up * math.sin(ang)) * rad)
            ring.append(v)
            torus_grads[v] = 0.12 + 0.38 * tk  # aqua-cyan at mane crest -> pastel lavender at halo
        s_rings.append(ring)

    cap_bot = bm.verts.new(p_bot - Vector((0.0, 0.0, 0.003)))
    cap_top = bm.verts.new(p_top + Vector((0.0, 0.0, 0.003)))
    torus_grads[cap_bot] = 0.15
    torus_grads[cap_top] = 0.50

    sv0, sv1 = 0.80, 0.96
    for k in range(n_srings - 1):
        va = sv0 + (sv1 - sv0) * (k / (n_srings - 1))
        vb = sv0 + (sv1 - sv0) * ((k + 1) / (n_srings - 1))
        for j in range(s_segs):
            jn = (j + 1) % s_segs
            u0 = 0.02 + 0.96 * (j / s_segs)
            u1 = 0.02 + 0.96 * ((j + 1) / s_segs)
            f = bm.faces.new((s_rings[k][j], s_rings[k][jn], s_rings[k + 1][jn], s_rings[k + 1][j]))
            f.smooth = True
            for loop, uv in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))):
                loop[uv_layer].uv = uv

    for j in range(s_segs):
        jn = (j + 1) % s_segs
        u0 = 0.02 + 0.96 * (j / s_segs)
        u1 = 0.02 + 0.96 * ((j + 1) / s_segs)
        um = 0.5 * (u0 + u1)
        fb = bm.faces.new((cap_bot, s_rings[0][jn], s_rings[0][j]))
        fb.smooth = True
        for loop, uv in zip(fb.loops, ((um, 0.775), (u1, sv0), (u0, sv0))):
            loop[uv_layer].uv = uv
        ft = bm.faces.new((cap_top, s_rings[-1][j], s_rings[-1][jn]))
        ft.smooth = True
        for loop, uv in zip(ft.loops, ((um, 0.985), (u0, sv1), (u1, sv1))):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    grad_list = [float(torus_grads.get(v, 0.5)) for v in bm.verts]

    me = bpy.data.meshes.new("NebulaHalo")
    bm.to_mesh(me)
    bm.free()
    me.update()

    ob = bpy.data.objects.new("NebulaHalo", me)
    if pig_col is not None:
        pig_col.objects.link(ob)
    ob["_grad_list"] = grad_list
    ob["_prop_kind"] = "halo"
    return ob


# ---------------------------------------------------------------------------
# Write Clean Per-Loop Vertex Color Masks (Preserved in .blend, Stripped on Export)
# ---------------------------------------------------------------------------
def _ensure_color_attrs(me):
    for name in ("IslandMask", "PropData"):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        me.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    return me.color_attributes["IslandMask"].data, me.color_attributes["PropData"].data


def paint_base_mask_attributes(ob, parts):
    """Paint `IslandMask` and `PropData` on the base pig mesh BEFORE joining props."""
    me = ob.data
    im_data, pd_data = _ensure_color_attrs(me)

    body_ear_vs = parts["body"]["verts"] | parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    snout_vs = parts["snout"]["verts"]
    hoof_vs = parts["hooves"]
    tail_vs = parts["tail"]["verts"]
    eye_vs = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]

    tail_y0 = parts["tail"]["min"].y
    tail_dy = max(parts["tail"]["max"].y - tail_y0, 1e-4)
    hoof_zmax = max((me.vertices[i].co.z for i in hoof_vs), default=0.092)

    for loop in me.loops:
        vi = loop.vertex_index
        li = loop.index
        if vi in eye_vs:
            im_data[li].color = (0.0, 0.0, 0.0, 0.0)
            pd_data[li].color = (1.0, 0.0, 0.0, 0.0)
        elif vi in snout_vs:
            im_data[li].color = (0.0, 1.0, 0.0, 0.0)
            pd_data[li].color = (0.0, 0.0, 0.0, 0.0)
        elif vi in hoof_vs:
            ht = max(0.0, min(1.0, 1.0 - me.vertices[vi].co.z / max(hoof_zmax, 1e-4)))
            im_data[li].color = (0.0, 0.0, 1.0, 0.0)
            pd_data[li].color = (0.0, 0.0, 0.0, ht)
        elif vi in tail_vs:
            tt = max(0.0, min(1.0, (me.vertices[vi].co.y - tail_y0) / tail_dy))
            im_data[li].color = (0.0, 0.0, 0.0, 1.0)
            pd_data[li].color = (0.0, 0.0, 0.0, tt)
        elif vi in body_ear_vs:
            im_data[li].color = (1.0, 0.0, 0.0, 0.0)
            pd_data[li].color = (0.0, 0.0, 0.0, 0.0)
        else:
            im_data[li].color = (1.0, 0.0, 0.0, 0.0)
            pd_data[li].color = (0.0, 0.0, 0.0, 0.0)
    me.update()


def paint_prop_mask_attributes(prop_ob):
    """Paint `IslandMask` and `PropData` directly on each prop BEFORE joining (order-safe!)."""
    me = prop_ob.data
    im_data, pd_data = _ensure_color_attrs(me)
    kind = str(prop_ob["_prop_kind"])
    grads = list(prop_ob["_grad_list"])
    del prop_ob["_prop_kind"]
    del prop_ob["_grad_list"]

    for loop in me.loops:
        vi = loop.vertex_index
        li = loop.index
        gt = max(0.0, min(1.0, float(grads[vi]) if vi < len(grads) else 0.5))
        im_data[li].color = (0.0, 0.0, 0.0, 0.0)
        if kind == "mane":
            pd_data[li].color = (0.0, 1.0, 0.0, gt)
        else:
            pd_data[li].color = (0.0, 0.0, 1.0, gt)
    me.update()


# ---------------------------------------------------------------------------
# Procedural Lookdev Shader: M_RainbowNebulaPig_Lookdev (Bake-Deterministic!)
# ---------------------------------------------------------------------------
def _make_ramp(nodes, stops, loc=(0, 0), interp="LINEAR"):
    r = nodes.new("ShaderNodeValToRGB")
    r.location = loc
    cr = r.color_ramp
    cr.interpolation = interp
    while len(cr.elements) > 2:
        cr.elements.remove(cr.elements[-1])
    for idx, (pos, col) in enumerate(stops):
        el = cr.elements[idx] if idx < 2 else cr.elements.new(pos)
        el.position = pos
        el.color = pc.srgb_to_linear(col) if isinstance(col, str) else tuple(col)
    return r


def _mix_float(nodes, links, fac, a, b, loc=(0, 0)):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    m.clamp_factor = True
    m.location = loc
    if hasattr(fac, "bl_idname"):
        links.new(fac, m.inputs["Factor"])
    else:
        m.inputs["Factor"].default_value = float(fac)
    if hasattr(a, "bl_idname"):
        links.new(a, m.inputs["A"])
    else:
        m.inputs["A"].default_value = float(a)
    if hasattr(b, "bl_idname"):
        links.new(b, m.inputs["B"])
    else:
        m.inputs["B"].default_value = float(b)
    return m.outputs["Result"]


def _math_op(nodes, links, op, a, b=None, loc=(0, 0), clamp=False):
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


def build_lookdev_material(ob):
    """Build M_RainbowNebulaPig_Lookdev matching Panel D iridescent pastel nebula look."""
    mat = bpy.data.materials.new(f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1800, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1450, 0)
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # --- Coordinates & Vertex Color Attributes (NO view-dependent nodes!) ---
    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1600, 200)

    sep_obj = nodes.new("ShaderNodeSeparateXYZ")
    sep_obj.location = (-1350, 420)
    links.new(tc.outputs["Object"], sep_obj.inputs["Vector"])

    sep_nrm = nodes.new("ShaderNodeSeparateXYZ")
    sep_nrm.location = (-1350, 200)
    links.new(tc.outputs["Normal"], sep_nrm.inputs["Vector"])

    sep_uv = nodes.new("ShaderNodeSeparateXYZ")
    sep_uv.location = (-1350, 0)
    links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    att_pm = nodes.new("ShaderNodeAttribute")
    att_pm.attribute_name = "PartMask"
    att_pm.location = (-1600, -240)
    sep_pm = nodes.new("ShaderNodeSeparateColor")
    sep_pm.location = (-1350, -240)
    links.new(att_pm.outputs["Color"], sep_pm.inputs["Color"])

    att_im = nodes.new("ShaderNodeAttribute")
    att_im.attribute_name = "IslandMask"
    att_im.location = (-1600, -460)
    sep_im = nodes.new("ShaderNodeSeparateColor")
    sep_im.location = (-1350, -460)
    links.new(att_im.outputs["Color"], sep_im.inputs["Color"])

    att_pd = nodes.new("ShaderNodeAttribute")
    att_pd.attribute_name = "PropData"
    att_pd.location = (-1600, -680)
    sep_pd = nodes.new("ShaderNodeSeparateColor")
    sep_pd.location = (-1350, -680)
    links.new(att_pd.outputs["Color"], sep_pd.inputs["Color"])

    # -----------------------------------------------------------------------
    # 1. Iridescent Pastel Rainbow Nebula Body Coat (Pink/Lavender/Cyan/Mint)
    # -----------------------------------------------------------------------
    neb_warp = nodes.new("ShaderNodeTexNoise")
    neb_warp.location = (-1100, 620)
    neb_warp.inputs["Scale"].default_value = 2.15
    neb_warp.inputs["Detail"].default_value = 4.0
    neb_warp.inputs["Roughness"].default_value = 0.54
    neb_warp.inputs["Distortion"].default_value = 1.15
    links.new(tc.outputs["Object"], neb_warp.inputs["Vector"])

    # Rich multi-hue swirling rainbow iridescence across cheeks, flanks, rump & legs
    abs_x = _math_op(nodes, links, "ABSOLUTE", sep_obj.outputs["X"], loc=(-1100, 440))
    p_y = _math_op(nodes, links, "MULTIPLY", sep_obj.outputs["Y"], 0.95, loc=(-920, 480))
    p_z = _math_op(nodes, links, "MULTIPLY", sep_obj.outputs["Z"], -0.78, loc=(-920, 380))
    p_x = _math_op(nodes, links, "MULTIPLY", abs_x, 0.72, loc=(-920, 280))
    p_n = _math_op(nodes, links, "MULTIPLY", neb_warp.outputs["Fac"], 1.05, loc=(-920, 580))
    ph1 = _math_op(nodes, links, "ADD", p_y, p_z, loc=(-760, 460))
    ph2 = _math_op(nodes, links, "ADD", ph1, p_x, loc=(-620, 440))
    ph3 = _math_op(nodes, links, "ADD", ph2, p_n, loc=(-480, 480))
    neb_phase = _math_op(nodes, links, "PINGPONG", _math_op(nodes, links, "ADD", ph3, 0.36, loc=(-360, 480)), 1.0, loc=(-240, 480))

    # Richer pastel rainbow nebula palette (leaves bright headroom so crisp white stars POP!)
    ramp_body = _make_ramp(nodes, [
        (0.00, "#7CF4E8"),  # Luminous pastel mint-aqua (forehead/rim highlights)
        (0.18, "#94E2FF"),  # Dreamy baby sky-cyan
        (0.36, "#F8A6DD"),  # Cotton-candy pastel pink (cheeks & flanks)
        (0.54, "#B486FA"),  # Cosmic pastel lavender-violet (nebula body clouds)
        (0.72, "#F28BD4"),  # Vibrant pastel orchid-rose nebula
        (0.88, "#98F0DF"),  # Iridescent seafoam-mint sheen
        (1.00, "#FFE2C8"),  # Subtle opalescent warm pearl-peach glint
    ], loc=(-60, 520), interp="B_SPLINE")
    links.new(neb_phase, ramp_body.inputs["Fac"])

    # Secondary swirling cosmic nebula clouds (gives dreamy painted galaxy bands!)
    neb_cloud = nodes.new("ShaderNodeTexNoise")
    neb_cloud.location = (-1100, 820)
    neb_cloud.inputs["Scale"].default_value = 3.4
    neb_cloud.inputs["Detail"].default_value = 5.0
    neb_cloud.inputs["Roughness"].default_value = 0.58
    neb_cloud.inputs["Distortion"].default_value = 1.40
    links.new(tc.outputs["Object"], neb_cloud.inputs["Vector"])

    ramp_cloud = _make_ramp(nodes, [
        (0.30, "#000000"),
        (0.70, "#FFFFFF"),
    ], loc=(-760, 820))
    links.new(neb_cloud.outputs["Fac"], ramp_cloud.inputs["Fac"])

    cloud_tint = _make_ramp(nodes, [
        (0.18, "#7FF6F0"),  # Electric pastel aqua nebula wisp
        (0.50, "#F8B2E6"),  # Cotton-candy rose nebula cloud
        (0.82, "#A882FA"),  # Deep pastel cosmic lavender
    ], loc=(-460, 820))
    links.new(neb_warp.outputs["Fac"], cloud_tint.inputs["Fac"])

    cloud_fac = pc.mul_math(nodes, links, ramp_cloud.outputs["Color"], 0.42, loc=(-240, 740))
    body_col_1 = pc.mix_rgba(nodes, links, cloud_fac, ramp_body.outputs["Color"], cloud_tint.outputs["Color"], loc=(180, 580))

    # Pearlescent normal-direction iridescence (bake-safe opal highlight on top/side curves)
    nrm_up = _math_op(nodes, links, "SMOOTH_MIN", _math_op(nodes, links, "MAXIMUM", sep_nrm.outputs["Z"], 0.0, loc=(-760, 200)), 1.0, loc=(-600, 200))
    pearl_fac = pc.mul_math(nodes, links, nrm_up, 0.22, loc=(-360, 200))
    body_col_2 = pc.mix_rgba(nodes, links, pearl_fac, body_col_1, pc.srgb_to_linear("#C8FAF8"), loc=(360, 580))

    # Inner Ear tint (PartMask.B > 0.5 -> dreamy pastel orchid-pink)
    inner_ear_mask = _math_op(nodes, links, "GREATER_THAN", sep_pm.outputs["Blue"], 0.5, loc=(-760, -140))
    body_col_3 = pc.mix_rgba(nodes, links, inner_ear_mask, body_col_2, pc.srgb_to_linear("#F29CD8"), loc=(520, 580))

    # --- 3-Layer Crisp Sparkling Star Dots (Bolder Minkowski 4-pt Sparkles + Crisp Stardust!) ---
    # Layer A: Hero 4-point sparkle glints (Minkowski p=0.45 Voronoi!)
    v_spark = nodes.new("ShaderNodeTexVoronoi")
    v_spark.location = (-1100, 1120)
    v_spark.feature = "F1"
    v_spark.distance = "MINKOWSKI"
    v_spark.inputs["Scale"].default_value = 9.0
    v_spark.inputs["Exponent"].default_value = 0.45
    v_spark.inputs["Randomness"].default_value = 0.92
    links.new(tc.outputs["Object"], v_spark.inputs["Vector"])
    r_spark = _make_ramp(nodes, [(0.00, "#FFFFFF"), (0.088, "#FFFFFF"), (0.145, "#000000")], loc=(-820, 1120))
    links.new(v_spark.outputs["Distance"], r_spark.inputs["Fac"])

    # Layer B: Medium crisp round nebula stars
    v_med = nodes.new("ShaderNodeTexVoronoi")
    v_med.location = (-1100, 1340)
    v_med.feature = "F1"
    v_med.distance = "EUCLIDEAN"
    v_med.inputs["Scale"].default_value = 18.5
    v_med.inputs["Randomness"].default_value = 0.95
    links.new(tc.outputs["Object"], v_med.inputs["Vector"])
    r_med = _make_ramp(nodes, [(0.00, "#FFFFFF"), (0.072, "#FFFFFF"), (0.115, "#000000")], loc=(-820, 1340))
    links.new(v_med.outputs["Distance"], r_med.inputs["Fac"])

    # Layer C: Fine cosmic stardust specks
    v_fine = nodes.new("ShaderNodeTexVoronoi")
    v_fine.location = (-1100, 1560)
    v_fine.feature = "F1"
    v_fine.distance = "EUCLIDEAN"
    v_fine.inputs["Scale"].default_value = 36.0
    v_fine.inputs["Randomness"].default_value = 0.96
    links.new(tc.outputs["Object"], v_fine.inputs["Vector"])
    r_fine = _make_ramp(nodes, [(0.00, "#FFFFFF"), (0.056, "#E6FFFF"), (0.095, "#000000")], loc=(-820, 1560))
    links.new(v_fine.outputs["Distance"], r_fine.inputs["Fac"])

    # Keep stars off inner ears so ears stay clean
    not_inner_ear = _math_op(nodes, links, "SUBTRACT", 1.0, inner_ear_mask, loc=(-560, 1020), clamp=True)
    stars_12 = pc.max_math(nodes, links, r_spark.outputs["Color"], r_med.outputs["Color"], loc=(-540, 1260))
    stars_all = pc.max_math(nodes, links, stars_12, pc.mul_math(nodes, links, r_fine.outputs["Color"], 0.88, loc=(-540, 1480)), loc=(-360, 1320))
    body_stars = pc.mul_math(nodes, links, stars_all, not_inner_ear, loc=(-160, 1260))

    body_col_final = pc.mix_rgba(nodes, links, body_stars, body_col_3, pc.srgb_to_linear("#FFFFFF"), loc=(700, 620))

    # Body Roughness (0.22 - 0.34, sparkling stars crisp 0.14) & Pearlescent Metallic (0.13 - 0.25)
    body_rgh_base = _mix_float(nodes, links, neb_phase, 0.23, 0.33, loc=(360, 320))
    body_rgh_ear = _mix_float(nodes, links, inner_ear_mask, body_rgh_base, 0.36, loc=(520, 320))
    body_rgh_final = _mix_float(nodes, links, body_stars, body_rgh_ear, 0.14, loc=(700, 320))

    body_met_base = _mix_float(nodes, links, neb_warp.outputs["Fac"], 0.13, 0.24, loc=(360, 180))
    body_met_ear = _mix_float(nodes, links, inner_ear_mask, body_met_base, 0.08, loc=(520, 180))
    body_met_final = _mix_float(nodes, links, body_stars, body_met_ear, 0.28, loc=(700, 180))

    # -----------------------------------------------------------------------
    # 2. Pastel Pink-Lavender Snout (with soft aqua-pearl rim & mauve nostrils)
    # -----------------------------------------------------------------------
    snout_skin_mask = _math_op(nodes, links, "GREATER_THAN", sep_pm.outputs["Green"], 0.5, loc=(-760, -280))
    # Subtle aqua-pearl edge glow around outer bevel of snout (|X| > 0.055)
    sn_sub = _math_op(nodes, links, "SUBTRACT", abs_x, 0.055, loc=(-760, -360), clamp=True)
    sn_rim = _math_op(nodes, links, "MULTIPLY", sn_sub, 7.5, loc=(-580, -360), clamp=True)
    snout_skin_col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, sn_rim, 0.38, loc=(-400, -360)),
                                 pc.srgb_to_linear("#F6C2E6"), pc.srgb_to_linear("#C4F6F6"), loc=(-200, -320))
    snout_col = pc.mix_rgba(nodes, links, snout_skin_mask, pc.srgb_to_linear("#9C6994"), snout_skin_col, loc=(40, -320))
    snout_rgh = _mix_float(nodes, links, snout_skin_mask, 0.42, 0.25, loc=(40, -440))
    snout_met = _mix_float(nodes, links, snout_skin_mask, 0.02, 0.12, loc=(40, -520))

    # -----------------------------------------------------------------------
    # 3. Iridescent Rainbow Pearl Hooves (Smooth Liquid Opal Blend)
    # -----------------------------------------------------------------------
    hoof_ph_1 = _math_op(nodes, links, "MULTIPLY", sep_obj.outputs["X"], 2.4, loc=(-760, -580))
    hoof_ph_2 = _math_op(nodes, links, "MULTIPLY", sep_obj.outputs["Y"], 1.8, loc=(-760, -660))
    hoof_ph_3 = _math_op(nodes, links, "ADD", _math_op(nodes, links, "MULTIPLY", att_pd.outputs["Alpha"], 0.45, loc=(-620, -520)),
                         _math_op(nodes, links, "ADD", hoof_ph_1, hoof_ph_2, loc=(-580, -620)), loc=(-440, -580))
    hoof_ph = _math_op(nodes, links, "PINGPONG", _math_op(nodes, links, "ADD", hoof_ph_3, 0.35, loc=(-320, -580)), 1.0, loc=(-200, -580))
    ramp_hoof = _make_ramp(nodes, [
        (0.00, "#8EF7EA"),  # Mint-aqua pearl
        (0.28, "#F8B4E4"),  # Pastel rose pearl
        (0.56, "#FFECC0"),  # Soft opalescent cream-gold
        (0.82, "#BE98FF"),  # Iridescent lavender pearl
        (1.00, "#9CF2FF"),  # Ice-aqua pearl
    ], loc=(-40, -600), interp="B_SPLINE")
    links.new(hoof_ph, ramp_hoof.inputs["Fac"])

    # -----------------------------------------------------------------------
    # 4. Curled Tail with Glowing Cyan-Purple Tip
    # -----------------------------------------------------------------------
    ramp_tail = _make_ramp(nodes, [
        (0.00, "#DDB6FF"),  # Pastel lavender-pink root matching rump
        (0.32, "#B78CFF"),  # Cosmic violet
        (0.62, "#7AE6FF"),  # Bright sky-aqua
        (0.85, "#5CF8FF"),  # Glowing electric cyan curl
        (1.00, "#A0FCFF"),  # Luminous ice-cyan tip
    ], loc=(-60, -820), interp="B_SPLINE")
    links.new(att_pd.outputs["Alpha"], ramp_tail.inputs["Fac"])
    tail_col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, r_fine.outputs["Color"], 0.6, loc=(140, -780)),
                           ramp_tail.outputs["Color"], pc.srgb_to_linear("#FFFFFF"), loc=(320, -820))

    # -----------------------------------------------------------------------
    # 5. Crisp Dark Glossy Eyes with Baked Specular Catchlight Highlights
    # -----------------------------------------------------------------------
    # Symmetric |X| distance to primary catchlight (0.165, -0.556, 0.724) & secondary (0.138, -0.558, 0.684)
    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-920, -1040)
    links.new(abs_x, comb_sym.inputs["X"])
    links.new(sep_obj.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_obj.outputs["Z"], comb_sym.inputs["Z"])

    vdist1 = nodes.new("ShaderNodeVectorMath")
    vdist1.operation = "DISTANCE"
    vdist1.location = (-720, -1020)
    links.new(comb_sym.outputs["Vector"], vdist1.inputs[0])
    vdist1.inputs[1].default_value = (0.164, -0.555, 0.724)
    r_eye1 = _make_ramp(nodes, [(0.00, "#FFFFFF"), (0.011, "#FFFFFF"), (0.0155, "#000000")], loc=(-520, -1020))
    links.new(vdist1.outputs["Value"], r_eye1.inputs["Fac"])

    vdist2 = nodes.new("ShaderNodeVectorMath")
    vdist2.operation = "DISTANCE"
    vdist2.location = (-720, -1180)
    links.new(comb_sym.outputs["Vector"], vdist2.inputs[0])
    vdist2.inputs[1].default_value = (0.139, -0.558, 0.684)
    r_eye2 = _make_ramp(nodes, [(0.00, "#FFFFFF"), (0.0045, "#FFFFFF"), (0.0075, "#000000")], loc=(-520, -1180))
    links.new(vdist2.outputs["Value"], r_eye2.inputs["Fac"])

    eye_hi = pc.max_math(nodes, links, r_eye1.outputs["Color"], pc.mul_math(nodes, links, r_eye2.outputs["Color"], 0.75, loc=(-320, -1180)), loc=(-160, -1080))
    eye_col = pc.mix_rgba(nodes, links, eye_hi, pc.srgb_to_linear("#090814"), pc.srgb_to_linear("#FFFFFF"), loc=(40, -1080))

    # -----------------------------------------------------------------------
    # 6. 3D Nebula Mane (Cyan Forehead Crest -> Aqua/Lavender -> Glowing Magenta Tips)
    # -----------------------------------------------------------------------
    # Add flowing strand shimmer along UV + fine starlight sparkle
    mane_wave_n = nodes.new("ShaderNodeTexNoise")
    mane_wave_n.location = (-920, -1420)
    mane_wave_n.inputs["Scale"].default_value = 9.0
    mane_wave_n.inputs["Detail"].default_value = 4.0
    mane_wave_n.inputs["Roughness"].default_value = 0.45
    comb_m_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_m_uv.location = (-1120, -1420)
    links.new(_math_op(nodes, links, "MULTIPLY", sep_uv.outputs["X"], 4.5, loc=(-1260, -1380)), comb_m_uv.inputs["X"])
    links.new(_math_op(nodes, links, "MULTIPLY", sep_uv.outputs["Y"], 1.2, loc=(-1260, -1460)), comb_m_uv.inputs["Y"])
    links.new(comb_m_uv.outputs["Vector"], mane_wave_n.inputs["Vector"])

    mane_t_shift = _math_op(nodes, links, "ADD", att_pd.outputs["Alpha"],
                            _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", mane_wave_n.outputs["Fac"], 0.5, loc=(-720, -1420)), 0.14, loc=(-560, -1420)),
                            loc=(-400, -1420), clamp=True)
    ramp_mane = _make_ramp(nodes, [
        (0.00, "#4FFBFF"),  # Radiant cyan-mint forehead wave crest (Panel D!)
        (0.22, "#63F3FF"),  # Bright aqua-turquoise crown
        (0.45, "#8AD4FF"),  # Ethereal sky-periwinkle
        (0.68, "#BF8CFF"),  # Cosmic nebula violet
        (0.86, "#EC6CEB"),  # Luminous orchid-magenta
        (1.00, "#FF6CD6"),  # Glowing hot pastel magenta tips
    ], loc=(-180, -1420), interp="B_SPLINE")
    links.new(mane_t_shift, ramp_mane.inputs["Fac"])

    # Soft luminous pearlescent highlight along sculpted crest + micro star shimmer
    mane_sheen = _math_op(nodes, links, "MAXIMUM", sep_nrm.outputs["Z"], 0.0, loc=(-180, -1620))
    mane_col_1 = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mane_sheen, 0.24, loc=(20, -1580)),
                             ramp_mane.outputs["Color"], pc.srgb_to_linear("#E4FFFF"), loc=(200, -1440))
    mane_col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, r_fine.outputs["Color"], 0.55, loc=(200, -1620)),
                           mane_col_1, pc.srgb_to_linear("#FFFFFF"), loc=(400, -1440))

    # -----------------------------------------------------------------------
    # 7. 3D Nebula Halo Ring & Anchor Stalk (Iridescent Lavender-Aqua Pearl)
    # -----------------------------------------------------------------------
    ramp_halo = _make_ramp(nodes, [
        (0.00, "#94F5FF"),  # Soft glowing aqua-cyan
        (0.30, "#C7A6FF"),  # Luminous pastel lavender
        (0.62, "#EBC4FF"),  # Pearlescent lilac-pink
        (0.85, "#B6B8FF"),  # Periwinkle-lavender
        (1.00, "#A6F4FF"),  # Pastel aqua shimmer
    ], loc=(-180, -1820), interp="B_SPLINE")
    links.new(att_pd.outputs["Alpha"], ramp_halo.inputs["Fac"])
    halo_col = pc.mix_rgba(nodes, links, pc.mul_math(nodes, links, mane_sheen, 0.30, loc=(60, -1820)),
                           ramp_halo.outputs["Color"], pc.srgb_to_linear("#F6F0FF"), loc=(260, -1820))

    # -----------------------------------------------------------------------
    # Composite All Regions Cleanly via Disjoint Mask Chain
    # -----------------------------------------------------------------------
    col = body_col_final
    col = pc.mix_rgba(nodes, links, sep_im.outputs["Green"], col, snout_col, loc=(920, 420))
    col = pc.mix_rgba(nodes, links, sep_im.outputs["Blue"], col, ramp_hoof.outputs["Color"], loc=(1040, 320))
    col = pc.mix_rgba(nodes, links, att_im.outputs["Alpha"], col, tail_col, loc=(1140, 220))
    col = pc.mix_rgba(nodes, links, sep_pd.outputs["Red"], col, eye_col, loc=(1220, 120))
    col = pc.mix_rgba(nodes, links, sep_pd.outputs["Green"], col, mane_col, loc=(1300, 40))
    col = pc.mix_rgba(nodes, links, sep_pd.outputs["Blue"], col, halo_col, loc=(1360, -40))
    links.new(col, bsdf.inputs["Base Color"])

    rgh = body_rgh_final
    rgh = _mix_float(nodes, links, sep_im.outputs["Green"], rgh, snout_rgh, loc=(920, -240))
    rgh = _mix_float(nodes, links, sep_im.outputs["Blue"], rgh, 0.18, loc=(1020, -240))
    rgh = _mix_float(nodes, links, att_im.outputs["Alpha"], rgh, 0.19, loc=(1100, -240))
    rgh = _mix_float(nodes, links, sep_pd.outputs["Red"], rgh, 0.04, loc=(1180, -240))
    rgh = _mix_float(nodes, links, sep_pd.outputs["Green"], rgh, 0.21, loc=(1260, -240))
    rgh = _mix_float(nodes, links, sep_pd.outputs["Blue"], rgh, 0.15, loc=(1340, -240))
    links.new(rgh, bsdf.inputs["Roughness"])

    met = body_met_final
    met = _mix_float(nodes, links, sep_im.outputs["Green"], met, snout_met, loc=(920, -420))
    met = _mix_float(nodes, links, sep_im.outputs["Blue"], met, 0.40, loc=(1020, -420))
    met = _mix_float(nodes, links, att_im.outputs["Alpha"], met, 0.22, loc=(1100, -420))
    met = _mix_float(nodes, links, sep_pd.outputs["Red"], met, 0.02, loc=(1180, -420))
    met = _mix_float(nodes, links, sep_pd.outputs["Green"], met, 0.24, loc=(1260, -420))
    met = _mix_float(nodes, links, sep_pd.outputs["Blue"], met, 0.34, loc=(1340, -420))
    links.new(met, bsdf.inputs["Metallic"])

    # Subtle Normal / Bump (silky wave-flow on mane + micro pearl polish on body)
    micro_n = nodes.new("ShaderNodeTexNoise")
    micro_n.location = (760, -680)
    micro_n.inputs["Scale"].default_value = 26.0
    micro_n.inputs["Detail"].default_value = 3.0
    links.new(tc.outputs["Object"], micro_n.inputs["Vector"])

    bump_h = _mix_float(nodes, links, sep_pd.outputs["Green"],
                        pc.mul_math(nodes, links, micro_n.outputs["Fac"], 0.15, loc=(960, -680)),
                        mane_wave_n.outputs["Fac"], loc=(1120, -660))
    bump_str = _mix_float(nodes, links, sep_pd.outputs["Green"], 0.015, 0.075, loc=(1120, -760))
    # Keep eyes and halo mirror-smooth (0 bump)
    bump_str = _mix_float(nodes, links, pc.max_math(nodes, links, sep_pd.outputs["Red"], sep_pd.outputs["Blue"], loc=(1120, -840)),
                          bump_str, 0.0, loc=(1260, -760))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (1320, -640)
    bump.inputs["Distance"].default_value = 0.008
    links.new(bump_str, bump.inputs["Strength"])
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    ob.data.materials.clear()
    ob.data.materials.append(mat)
    if ob.data.polygons:
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    return mat


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build RainbowNebulaPig from NormalPig.blend")
    ap.add_argument("--check-poke", action="store_true", help="Verify animated pose clearance across Idle/Walk/HappyHop")
    ap.add_argument("--preview", action="store_true", help="Render fast 6-view Cycles lookdev preview PNG")
    args = ap.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. Load NormalPig.blend strictly read-only
    ob, arm, pig_col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])
    base_vert_count = len(ob.data.vertices)
    base_poly_count = len(ob.data.polygons)

    # 2. Sculpt 3D Nebula Mane + 3D Nebula Halo Ring (with thin crown-mane anchor stalk)
    mane_obs, anchor_crest_top_z = build_nebula_mane(body_bvh, pig_col)
    halo_ob = build_nebula_halo(anchor_crest_top_z, pig_col)
    prop_obs = mane_obs + [halo_ob]

    # 3. Rig Props cleanly (0 Root weight!)
    mane_bones = pc.TORSO_BONES | {"Head"}
    for m_ob in mane_obs:
        pc.transfer_knn_weights(
            m_ob,
            ob,
            parts["body"]["verts"],
            allowed_bones=mane_bones,
            k=12,
            power=2.0,
            max_inf=4,
            fallback_bone="Head",
        )
    pc.assign_rigid_bone_weights(halo_ob, "Head")

    # Paint per-part IslandMask & PropData BEFORE joining so Blender preserves exact mapping
    paint_base_mask_attributes(ob, parts)
    for p_ob in prop_obs:
        paint_prop_mask_attributes(p_ob)

    # 4. Pack single non-overlapping 2K UV atlas (base [0.01..0.78], props [0.80..0.99])
    uv_boxes = pc.pack_props_uv_atlas(ob, prop_obs)

    # 5. Join into unified RainbowNebulaPig_Mesh & normalize weights (limit=4, 0 Root weight)
    pc.join_props_and_normalize_weights(ob, prop_obs, limit=4)

    # Guard: assert 0 Root weights
    root_vg = ob.vertex_groups.get("Root")
    root_w_verts = 0
    if root_vg is not None:
        ridx = root_vg.index
        for v in ob.data.vertices:
            for g in v.groups:
                if g.group == ridx and g.weight > 1e-4:
                    root_w_verts += 1
    if root_w_verts > 0:
        raise RuntimeError(f"Found {root_w_verts} vertices weighted to Root!")

    # 6. Build procedural M_RainbowNebulaPig_Lookdev
    build_lookdev_material(ob)

    # Verify tri budget <= 20,000
    ob.data.calc_loop_triangles()
    n_verts = len(ob.data.vertices)
    n_polys = len(ob.data.polygons)
    n_tris = len(ob.data.loop_triangles)
    print(f"[BUILD] {SPECIES}_Mesh: verts={n_verts}, polys={n_polys}, tris={n_tris} (limit 20000)")
    print(f"[BUILD] UV atlas boxes: {uv_boxes}")
    if n_tris > 20000:
        raise RuntimeError(f"Tri count {n_tris} exceeds Roblox 20,000 limit!")

    # 7. Verify animated pose clearance across Idle / Walk / HappyHop (body AND ears!)
    if args.check_poke:
        prop_polys = list(range(base_poly_count, len(ob.data.polygons)))
        body_chk = pc.check_pose_clearance(
            ob,
            arm,
            parts["body"]["verts"],
            prop_polys,
            bbox_filter=((-0.24, 0.24), (-0.52, 0.36), (0.62, 1.35)),
        )
        ear_verts = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
        ear_chk = pc.check_pose_clearance(
            ob,
            arm,
            ear_verts,
            prop_polys,
            bbox_filter=((-0.42, 0.42), (-0.55, 0.05), (0.65, 1.40)),
        )
        print(f"[CLEARANCE] Body vs Props: {body_chk}")
        print(f"[CLEARANCE] Ears vs Props: {ear_chk}")
        if not body_chk["pass"] or not ear_chk["pass"]:
            raise RuntimeError(f"Pose clipping detected! body={body_chk}, ears={ear_chk}")

    # 8. Optional fast lookdev preview
    if args.preview:
        prev_path = os.path.join(OUT_DIR, "renders", f"{SPECIES}_Lookdev_Preview.png")
        pc.render_fast_preview(ob, arm, prev_path, samples=48, tile_res=512, exposure=0.14)
        # Clean temporary preview studio & world before saving .blend
        for cname in ("_PreviewStudio",):
            c = bpy.data.collections.get(cname)
            if c:
                for o in list(c.objects):
                    bpy.data.objects.remove(o, do_unlink=True)
                bpy.data.collections.remove(c)
        w = bpy.data.worlds.get("_PreviewWorld")
        if w:
            bpy.context.scene.world = None
            bpy.data.worlds.remove(w)
        print(f"[PREVIEW] Saved {prev_path}")

    # 9. Save editable .blend (REST pose, full color_attributes intact)
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"[SAVED] {OUT_BLEND}")


if __name__ == "__main__":
    main()
