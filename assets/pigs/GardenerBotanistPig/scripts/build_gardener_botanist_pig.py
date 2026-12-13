"""Build GardenerBotanistPig (E006, Epic, หมูนักจัดสวน) from NormalPig.blend (read-only).

Soft light olive-green botanical coat with gentle earthy shading, warm cream snout,
rosy terracotta cheeks, and earthy brown hooves, plus 3D gardener props:
  1. StrawSunHat (Head rigid, |X| <= 0.090): woven straw sun hat with ribbon band
     and small bow, crown base embedded 4.5 mm into head.
  2. TorsoGear (TORSO_BONES kNN, 0 Root weights): snug canvas/leather gardener belt,
     canvas seed pouch/satchel with buckle & botanical sprig on +X flank, and
     miniature metallic brass watering can (Metallic=0.92, warm brass, low roughness)
     with arched handle, angled spout, and sprinkler rose on -X flank.
  3. GardenBoots (4 legs, isolated LEG_BONE_GROUPS["FL"|"FR"|"BL"|"BR"]):
     brown rubber garden boots with rolled top cuffs and rugged sole trim,
     embedded 4.5 mm into each lower leg.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_gardener_botanist_pig.py -- --check-poke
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

SPECIES = "GardenerBotanistPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear

# Palette (botanical olive-green coat + straw hat + canvas pouch + metallic brass can + rubber boots)
COL_COAT = "#B6C98C"          # soft light olive-green botanical coat
COL_COAT_EARTH = "#8FA463"    # gentle earthy moss-olive dorsal shading
COL_BELLY = "#E8EED4"         # soft botanical sage-cream belly
COL_SNOUT = "#F0DAC2"         # warm cream-peach snout
COL_NOSTRIL = "#9C6B49"       # warm earthy brown nostrils
COL_CHEEK = "#E49B82"         # gentle rosy terracotta cheeks
COL_INNER_EAR = "#DCE5BC"     # pale sage-cream inner ears
COL_EYE = "#22160F"           # glossy dark espresso eyes
COL_HOOF = "#4E3422"          # dark earthy soil-brown hooves
COL_TAIL = "#A4B876"          # soft olive tail

COL_STRAW_LIGHT = "#E6C77A"   # warm sunlit woven straw
COL_STRAW_DARK = "#B99144"    # woven straw crease tone
COL_RIBBON = "#4E7D44"        # botanical forest-green hat ribbon
COL_RIBBON_DARK = "#355C2E"   # deeper ribbon accent

COL_BELT = "#6E492C"          # warm leather gardener strap
COL_CANVAS = "#D9C7A3"        # woven tan canvas seed pouch
COL_CANVAS_DARK = "#B29B72"   # canvas flap/stitch shading
COL_SPRIG = "#5AA342"         # fresh green botanical leaf sprig

COL_BRASS = "#E4B852"         # warm polished brass watering can (metallic > 0.85)
COL_BRASS_DARK = "#B8882C"    # shaded brass accent
COL_BOOT = "#6B4226"          # brown rubber garden boots
COL_BOOT_SOLE = "#3E2514"     # darker rubber boot sole & cuff trim

EMBED = 0.0045
HAT_MAX_X = 0.089             # strict <= 0.090 ear clearance


# ---------------------------------------------------------------------------
# Mesh & Geometry Helpers
# ---------------------------------------------------------------------------
def _finalize_prop_object(name, bm, parent_ob):
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    prop = bpy.data.objects.new(name, me)
    for c in parent_ob.users_collection:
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


def _add_lathe(bm, center, profile, n_seg, meta_layer, tag, rx_scale=1.0, ry_scale=1.0,
               wave_amp=0.0, rot_mat=None, cap_bot=True, cap_top=True):
    """Build a closed smooth revolution mesh around local +Z from profile [(r, z, t_param), ...]."""
    R = rot_mat if rot_mat is not None else Matrix.Identity(3)
    rings = []
    for r, z, t_p in profile:
        ring = []
        for s in range(n_seg):
            ang = (2.0 * math.pi * s) / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            wz = wave_amp * math.cos(2.0 * ang) * max(0.0, (r - 0.052) / 0.04) if wave_amp else 0.0
            local = Vector((r * rx_scale * ca, r * ry_scale * sa, z + wz))
            v = bm.verts.new(center + R @ local)
            v[meta_layer] = Vector((tag, t_p, 0.5 + 0.5 * math.sin(ang * 6.0)))
            ring.append(v)
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    if cap_bot:
        bc = bm.verts.new(center + R @ Vector((0.0, 0.0, profile[0][1])))
        bc[meta_layer] = Vector((tag, profile[0][2], 0.5))
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((bc, rings[0][sn], rings[0][s]))

    if cap_top:
        tc = bm.verts.new(center + R @ Vector((0.0, 0.0, profile[-1][1])))
        tc[meta_layer] = Vector((tag, profile[-1][2], 0.5))
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((rings[-1][s], rings[-1][sn], tc))
    return rings


def _add_tube(bm, points, radii, n_seg, meta_layer, tag, cap_ends=True):
    """Sweep a circular tube along 3D polyline `points` with matching `radii`."""
    rings = []
    for i, (pt, rad) in enumerate(zip(points, radii)):
        if i == 0:
            tang = (points[1] - points[0]).normalized()
        elif i == len(points) - 1:
            tang = (points[-1] - points[-2]).normalized()
        else:
            tang = (points[i + 1] - points[i - 1]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        b1 = tang.cross(ref).normalized()
        b2 = tang.cross(b1).normalized()
        t_p = i / max(len(points) - 1, 1)
        ring = []
        for s in range(n_seg):
            ang = (2.0 * math.pi * s) / n_seg
            v = bm.verts.new(pt + (b1 * math.cos(ang) + b2 * math.sin(ang)) * rad)
            v[meta_layer] = Vector((tag, t_p, 0.5 + 0.5 * math.cos(ang)))
            ring.append(v)
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    if cap_ends:
        c0 = bm.verts.new(points[0])
        c0[meta_layer] = Vector((tag, 0.0, 0.5))
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((c0, rings[0][sn], rings[0][s]))
        c1 = bm.verts.new(points[-1])
        c1[meta_layer] = Vector((tag, 1.0, 0.5))
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((rings[-1][s], rings[-1][sn], c1))


# ---------------------------------------------------------------------------
# Prop 1: Woven Straw Sun Hat with Ribbon Band (Head rigid, |X| <= 0.090)
# ---------------------------------------------------------------------------
def build_straw_sun_hat(ob, body_bvh):
    """Build woven straw sun hat + forest-green ribbon band & bow on crown."""
    hat_y = -0.285
    hit = body_bvh.ray_cast(Vector((0.0, hat_y, 1.35)), Vector((0.0, 0.0, -1.0)), 1.0)
    if hit[0] is None:
        raise RuntimeError("crown raycast missed")
    crown_z = hit[0].z
    base_z = crown_z - EMBED
    center = Vector((0.0, hat_y, base_z))

    bm = bmesh.new()
    meta_layer = bm.verts.layers.float_vector.new("prop_meta")

    # 1) Straw hat body (tag=0.12): embedded base plug -> flared waved brim -> fuller taller crown
    hat_profile = [
        (0.042, 0.000, 0.00),   # embedded base plug (4.5 mm inside head)
        (0.052, 0.009, 0.10),   # underside transition clear of head
        (0.074, 0.011, 0.25),   # underside mid-brim
        (0.087, 0.015, 0.42),   # brim outer underside
        (0.088, 0.021, 0.50),   # brim outer lip (|X| <= 0.088)
        (0.075, 0.023, 0.58),   # upper mid-brim
        (0.062, 0.025, 0.64),   # crown base crease
        (0.061, 0.054, 0.76),   # crown lower wall
        (0.056, 0.082, 0.88),   # crown upper wall
        (0.045, 0.096, 0.95),   # crown shoulder
        (0.022, 0.102, 1.00),   # crown top
    ]
    _add_lathe(bm, center, hat_profile, n_seg=24, meta_layer=meta_layer,
               tag=0.12, rx_scale=1.0, ry_scale=1.08, wave_amp=0.0055)

    # 2) Ribbon band wrapping snugly around crown base (tag=0.25, embedded 2 mm into crown)
    rib_profile = [
        (0.055, 0.023, 0.0),
        (0.0645, 0.025, 0.25),
        (0.0635, 0.048, 0.75),
        (0.055, 0.050, 1.0),
    ]
    _add_lathe(bm, center, rib_profile, n_seg=24, meta_layer=meta_layer,
               tag=0.25, rx_scale=1.0, ry_scale=1.08, cap_bot=True, cap_top=True)

    # 3) Small ribbon knot + two bow loops at back of hat (+Y side, well within |X| <= 0.088)
    knot_c = center + Vector((0.0, 0.068, 0.0365))
    ret = bmesh.ops.create_uvsphere(
        bm, u_segments=10, v_segments=6, radius=0.0085,
        matrix=Matrix.Translation(knot_c) @ Matrix.Diagonal((1.1, 0.85, 1.0, 1.0)),
    )
    for v in ret["verts"]:
        v[meta_layer] = Vector((0.25, 0.5, 0.8))

    for sx in (-1.0, 1.0):
        # Bow loop (closed pinched ellipsoid embedded into knot)
        loop_c = knot_c + Vector((sx * 0.016, 0.004, 0.002))
        rot = Matrix.Rotation(math.radians(sx * -18.0), 4, "Z") @ Matrix.Rotation(math.radians(sx * 10.0), 4, "Y")
        ret = bmesh.ops.create_uvsphere(
            bm, u_segments=10, v_segments=6, radius=0.012,
            matrix=Matrix.Translation(loop_c) @ rot @ Matrix.Diagonal((1.35, 0.65, 0.80, 1.0)),
        )
        for v in ret["verts"]:
            v[meta_layer] = Vector((0.25, 0.7, 0.5))

    max_x = max(abs(v.co.x) for v in bm.verts)
    if max_x > HAT_MAX_X:
        raise RuntimeError(f"StrawSunHat exceeds ear clearance: |X|max={max_x:.4f} > {HAT_MAX_X}")

    vert_meta = [tuple(v[meta_layer]) for v in bm.verts]
    prop = _finalize_prop_object("StrawSunHat", bm, ob)
    pc.assign_rigid_bone_weights(prop, "Head")
    print(f"@@HAT@@ crown_z={crown_z:.4f} max|X|={max_x:.4f} verts={len(prop.data.vertices)}")
    return prop, vert_meta


# ---------------------------------------------------------------------------
# Prop 2: Torso Gardener Belt + Canvas Seed Pouch + Brass Watering Can
# ---------------------------------------------------------------------------
def build_torso_belt_and_pouch(ob, body_bvh, body_verts):
    """Build snug leather belt + canvas seed pouch (+X flank) with botanical sprig."""
    belt_c = Vector((0.0, 0.085, 0.495))
    up_dir = Vector((0.0, 0.0, 1.0))
    right_dir = Vector((1.0, 0.0, 0.0))
    fwd_dir = Vector((0.0, -1.0, 0.0))

    n_ring = 32
    radii = []
    for i in range(n_ring):
        ang = (2.0 * math.pi * i) / n_ring
        rdir = (up_dir * math.cos(ang) + right_dir * math.sin(ang)).normalized()
        hit = body_bvh.ray_cast(belt_c + rdir * 0.55, -rdir, 0.65)
        radii.append((hit[0] - belt_c).dot(rdir) if hit[0] is not None else 0.30)

    bm = bmesh.new()
    meta_layer = bm.verts.layers.float_vector.new("prop_meta")

    # 1) Snug over-the-back leather gardener saddle strap (tag=0.38):
    # Drapes from -118 deg to +118 deg over spine & flanks, ending cleanly above belly/legs
    n_arc = 25
    ang_min, ang_max = math.radians(-118.0), math.radians(118.0)
    arc_radii = []
    arc_angles = [ang_min + (ang_max - ang_min) * (i / (n_arc - 1)) for i in range(n_arc)]
    for ang in arc_angles:
        rdir = (up_dir * math.cos(ang) + right_dir * math.sin(ang)).normalized()
        hit = body_bvh.ray_cast(belt_c + rdir * 0.55, -rdir, 0.65)
        arc_radii.append((hit[0] - belt_c).dot(rdir) if hit[0] is not None else 0.30)

    n_sec = 8
    loops = []
    for i, (ang, r_surf) in enumerate(zip(arc_angles, arc_radii)):
        rdir = (up_dir * math.cos(ang) + right_dir * math.sin(ang)).normalized()
        # Gently taper strap thickness at the two ends so they tuck cleanly into the lower flanks
        end_t = min(i, n_arc - 1 - i) / 3.0
        end_scale = min(1.0, 0.35 + 0.65 * end_t)
        loop = []
        for s in range(n_sec):
            sa = (2.0 * math.pi * s) / n_sec
            ca, ss = math.cos(sa), math.sin(sa)
            pad_out = 0.008 * end_scale
            r_off = (0.011 * end_scale * ca + pad_out) if ca >= 0 else (pad_out * (1.0 + ca) + EMBED * ca)
            taper = 1.0 if ca >= 0 else (1.0 + 0.55 * ca)
            y_off = ss * 0.022 * taper * (0.7 + 0.3 * end_scale)
            v = bm.verts.new(belt_c + rdir * (r_surf + r_off) + fwd_dir * y_off)
            v[meta_layer] = Vector((0.38, max(0.0, ca), 0.5 + 0.5 * ss))
            loop.append(v)
        loops.append(loop)

    for i in range(n_arc - 1):
        l0, l1 = loops[i], loops[i + 1]
        for s in range(n_sec):
            sn = (s + 1) % n_sec
            bm.faces.new((l0[s], l1[s], l1[sn], l0[sn]))

    # Cap both embedded strap ends cleanly at ring centroid (0 duplicate verts / 0 degenerate faces)
    for end_idx, flip in ((0, True), (n_arc - 1, False)):
        ring = loops[end_idx]
        ring_cen = sum((v.co for v in ring), Vector((0.0, 0.0, 0.0))) / len(ring)
        cap_c = bm.verts.new(ring_cen)
        cap_c[meta_layer] = Vector((0.38, 0.0, 0.5))
        for s in range(n_sec):
            sn = (s + 1) % n_sec
            if flip:
                bm.faces.new((cap_c, ring[sn], ring[s]))
            else:
                bm.faces.new((ring[s], ring[sn], cap_c))

    # 2) Canvas seed pouch/satchel on -X flank (tag=0.52 canvas, 0.80 brass clasp, 0.65 sprig)
    hit_r = body_bvh.ray_cast(Vector((-0.65, 0.09, 0.50)), Vector((1.0, 0.0, 0.0)), 0.7)
    flank_x = hit_r[0].x if hit_r[0] is not None else -0.325
    pouch_c = Vector((flank_x - 0.018, 0.09, 0.490))

    # Rounded boxy pouch body (superellipsoid from UV sphere -> plump satchel, 0 coplanar faces)
    ret = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
    for v in ret["verts"]:
        p = v.co
        sx = math.copysign(abs(p.x) ** 0.65, p.x)
        sy = math.copysign(abs(p.y) ** 0.65, p.y)
        sz = math.copysign(abs(p.z) ** 0.65, p.z)
        v.co = pouch_c + Vector((sx * 0.030, sy * 0.068, sz * 0.062))
        tz = max(0.0, min(1.0, (v.co.z - (pouch_c.z - 0.062)) / 0.124))
        v[meta_layer] = Vector((0.52, tz, 0.5))

    # Folded canvas top flap (superellipsoid cap cleanly proud on -X & +Z)
    flap_c = pouch_c + Vector((-0.010, 0.0, 0.040))
    flap_rot = Matrix.Rotation(math.radians(6.0), 3, "Y")
    ret = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1.0)
    for v in ret["verts"]:
        p = v.co
        sx = math.copysign(abs(p.x) ** 0.65, p.x)
        sy = math.copysign(abs(p.y) ** 0.65, p.y)
        sz = math.copysign(abs(p.z) ** 0.65, p.z)
        local = Vector((sx * 0.022, sy * 0.072, sz * 0.026))
        v.co = flap_c + flap_rot @ local
        v[meta_layer] = Vector((0.52, 0.25, 0.85))

    # Small brass clasp button on pouch flap (tag=0.80 metallic brass!)
    clasp_c = flap_c + Vector((-0.022, 0.0, -0.010))
    ret = bmesh.ops.create_uvsphere(
        bm, u_segments=10, v_segments=6, radius=0.011,
        matrix=Matrix.Translation(clasp_c) @ Matrix.Diagonal((0.55, 1.0, 1.0, 1.0)),
    )
    for v in ret["verts"]:
        v[meta_layer] = Vector((0.80, 0.5, 0.5))

    # Cute botanical green sprig peeking out top of pouch (tag=0.65)
    for dy, dz, yaw in ((-0.022, 0.068, 25.0), (0.018, 0.072, -20.0)):
        lc = pouch_c + Vector((-0.004, dy, dz))
        rot = Matrix.Rotation(math.radians(yaw), 4, "X") @ Matrix.Rotation(math.radians(18.0), 4, "Y")
        ret = bmesh.ops.create_uvsphere(
            bm, u_segments=8, v_segments=6, radius=0.016,
            matrix=Matrix.Translation(lc) @ rot @ Matrix.Diagonal((0.45, 0.95, 1.55, 1.0)),
        )
        for v in ret["verts"]:
            v[meta_layer] = Vector((0.65, 0.6, 0.5))

    vert_meta = [tuple(v[meta_layer]) for v in bm.verts]
    prop = _finalize_prop_object("TorsoBeltPouch", bm, ob)
    pc.transfer_knn_weights(
        prop, ob, body_verts,
        allowed_bones=pc.TORSO_BONES,
        k=12, power=2.0, max_inf=4, fallback_bone="Spine",
    )
    print(f"@@POUCH@@ flank_x={flank_x:.4f} verts={len(prop.data.vertices)}")
    return prop, vert_meta


def build_brass_watering_can(ob, body_bvh, body_verts):
    """Build miniature metallic brass watering can snugly attached to +X flank (visible in Hero_34)."""
    hit_l = body_bvh.ray_cast(Vector((0.65, 0.08, 0.50)), Vector((-1.0, 0.0, 0.0)), 0.7)
    flank_x = hit_l[0].x if hit_l[0] is not None else 0.325
    # Center can so inner wall embeds ~10 mm into flank/strap (zero floating islands!)
    can_c = Vector((flank_x + 0.044, 0.085, 0.495))
    # Slight charming outward tilt so it nestles naturally against the curved +X flank
    tilt_m = Matrix.Rotation(math.radians(8.0), 3, "Y")

    bm = bmesh.new()
    meta_layer = bm.verts.layers.float_vector.new("prop_meta")

    # 1) Main tapered cylindrical brass tank with rolled rim (tag=0.80)
    tank_profile = [
        (0.052, -0.058, 0.00),  # bottom bevel
        (0.056, -0.050, 0.10),  # lower tank
        (0.054,  0.000, 0.50),  # mid tank
        (0.050,  0.048, 0.85),  # upper tank
        (0.053,  0.054, 0.92),  # rolled top rim lip
        (0.046,  0.056, 0.96),  # inner rim
        (0.042,  0.044, 1.00),  # recessed lid/top
    ]
    _add_lathe(bm, can_c, tank_profile, n_seg=20, meta_layer=meta_layer,
               tag=0.80, rot_mat=tilt_m)

    # Decorative brass belly bands around tank (embedded)
    for zb in (-0.025, 0.025):
        band_p = [
            (0.050, zb - 0.005, 0.3),
            (0.057, zb - 0.004, 0.5),
            (0.057, zb + 0.004, 0.5),
            (0.050, zb + 0.005, 0.7),
        ]
        _add_lathe(bm, can_c, band_p, n_seg=20, meta_layer=meta_layer,
                   tag=0.80, rot_mat=tilt_m, cap_bot=True, cap_top=True)

    # 2) Tapered angled spout pointing forward-upward (-Y, +Z) + flared rose sprinkler head
    spout_pts = [
        can_c + tilt_m @ Vector((0.0, -0.042, -0.022)),  # embedded inside tank
        can_c + tilt_m @ Vector((0.008, -0.072, -0.004)),
        can_c + tilt_m @ Vector((0.015, -0.106,  0.024)),
        can_c + tilt_m @ Vector((0.020, -0.132,  0.048)),
    ]
    spout_r = [0.016, 0.013, 0.010, 0.0085]
    _add_tube(bm, spout_pts, spout_r, n_seg=12, meta_layer=meta_layer, tag=0.80)

    # Flared rose sprinkler nozzle at tip of spout
    spout_dir = (spout_pts[-1] - spout_pts[-2]).normalized()
    rose_q = Vector((0.0, 0.0, 1.0)).rotation_difference(spout_dir).to_matrix()
    rose_profile = [
        (0.007, -0.005, 0.2),   # embedded in spout tip
        (0.013,  0.005, 0.5),
        (0.023,  0.018, 0.85),  # flared rose cone
        (0.024,  0.023, 0.95),  # rim
        (0.018,  0.025, 1.00),  # domed sprinkler face
    ]
    _add_lathe(bm, spout_pts[-1], rose_profile, n_seg=14, meta_layer=meta_layer,
               tag=0.80, rot_mat=rose_q)

    # 3) Curved arched brass handle (top-front to lower-back of tank, both ends embedded)
    handle_pts = [
        can_c + tilt_m @ Vector((0.0, -0.012,  0.044)),  # embedded in top
        can_c + tilt_m @ Vector((0.0,  0.010,  0.088)),  # top arch
        can_c + tilt_m @ Vector((0.0,  0.056,  0.086)),  # upper-back curve
        can_c + tilt_m @ Vector((0.0,  0.086,  0.048)),  # back curve
        can_c + tilt_m @ Vector((0.0,  0.082, -0.008)),  # lower-back curve
        can_c + tilt_m @ Vector((0.0,  0.044, -0.024)),  # embedded in lower tank
    ]
    handle_r = [0.0075] * len(handle_pts)
    _add_tube(bm, handle_pts, handle_r, n_seg=10, meta_layer=meta_layer, tag=0.80)

    vert_meta = [tuple(v[meta_layer]) for v in bm.verts]
    prop = _finalize_prop_object("BrassWateringCan", bm, ob)

    # Sample rigid TORSO_BONES weights at the flank anchor point so brass can never shears/warps!
    kd, wtable = pc.build_weight_kdtree(ob, body_verts, allowed_bones=pc.TORSO_BONES, fallback_bone="Spine")
    anchor = Vector((flank_x, 0.085, 0.495))
    wmap = pc.sample_knn_weights(kd, wtable, anchor, k=16, power=2.0, max_inf=4, fallback_bone="Spine")
    prop.vertex_groups.clear()
    all_v = list(range(len(prop.data.vertices)))
    for bname, bw in wmap.items():
        vg = prop.vertex_groups.new(name=bname)
        vg.add(all_v, bw, "REPLACE")

    print(f"@@WATERING_CAN@@ flank_x={flank_x:.4f} weights={wmap} verts={len(prop.data.vertices)}")
    return prop, vert_meta


# ---------------------------------------------------------------------------
# Prop 3: Four Brown Rubber Garden Boots (isolated LEG_BONE_GROUPS)
# ---------------------------------------------------------------------------
def _build_leg_bvh(ob, leg_verts):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    drop = [f for f in bm.faces if not all(v.index in leg_verts for v in f.verts)]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def build_garden_boots(ob, parts):
    """Build 4 brown rubber garden boots, each weighted strictly to its LEG_BONE_GROUPS."""
    me = ob.data
    vg_names = {g.index: g.name for g in ob.vertex_groups}
    leg_verts_map = {k: set() for k in ("FL", "FR", "BL", "BR")}

    for v in me.vertices:
        if v.co.z > 0.30:
            continue
        # Partition lower-body + hoof vertices into the 4 leg quadrants by (X, Y)
        qx = "L" if v.co.x >= 0.0 else "R"
        qy = "F" if v.co.y < 0.05 else "B"
        key = qy + qx
        # Include any vertex in that leg quadrant (hoof or body leg)
        leg_verts_map[key].add(v.index)

    boot_props = []
    boot_metas = []

    # Height profile: (z, radial_offset, tag)
    # Cute chunky wellington boots covering hoof (0..0.092) + lower calf up to 0.165,
    # staying cleanly below the inner-thigh/belly flare while embedding 4.5 mm at top cuff & sole.
    z_rings = [
        (0.014, -EMBED, 0.96),   # inner bottom anchor inside hoof (sole)
        (0.002,  0.015, 0.96),   # outer rubber sole bottom edge (stays >= 0.002 > 0.000)
        (0.024,  0.016, 0.96),   # rugged rubber sole top rim
        (0.038,  0.014, 0.90),   # boot vamp/ankle
        (0.075,  0.016, 0.90),   # boot lower shaft
        (0.115,  0.018, 0.90),   # boot mid shaft
        (0.145,  0.020, 0.90),   # boot upper shaft
        (0.160,  0.023, 0.96),   # rolled rubber top cuff outer
        (0.168,  0.012, 0.96),   # rolled cuff lip
        (0.156, -EMBED, 0.96),   # inner cuff anchor embedded 4.5 mm into leg!
    ]
    n_seg = 18

    for key in ("FL", "FR", "BL", "BR"):
        lverts = leg_verts_map[key]
        if not lverts:
            raise RuntimeError(f"No leg vertices found for {key}")
        # Filter to vertices that actually have leg bone weights for weight transfer
        w_verts = []
        bset = pc.LEG_BONE_GROUPS[key]
        for vi in lverts:
            if any(vg_names.get(g.group) in bset and g.weight > 0.05 for g in me.vertices[vi].groups):
                w_verts.append(vi)

        pts_low = [me.vertices[vi].co for vi in w_verts if me.vertices[vi].co.z <= 0.14]
        cx = sum(p.x for p in pts_low) / len(pts_low)
        cy = sum(p.y for p in pts_low) / len(pts_low)
        # Build leg BVH strictly from leg-weighted vertices so upper cuff raycasts never hit belly
        leg_bvh = _build_leg_bvh(ob, set(w_verts))

        bm = bmesh.new()
        meta_layer = bm.verts.layers.float_vector.new("prop_meta")
        rings = []
        for z_val, r_off, tag in z_rings:
            ring = []
            for s in range(n_seg):
                ang = (2.0 * math.pi * s) / n_seg
                rdir = Vector((math.cos(ang), math.sin(ang), 0.0))
                # Ray start 0.125 m from leg center stays strictly around the leg cylinder
                origin = Vector((cx, cy, z_val)) + rdir * 0.125
                hit = leg_bvh.ray_cast(origin, -rdir, 0.135)
                r_surf = (hit[0] - Vector((cx, cy, z_val))).dot(rdir) if hit[0] is not None else 0.072
                # Clamp r_surf <= 0.082 so upper cuff never spikes inward toward belly
                r_surf = min(max(r_surf, 0.055), 0.082)
                # Slight forward toe bump on front of boot (-Y) near vamp/sole
                toe_extra = 0.008 * max(0.0, -math.sin(ang)) if z_val < 0.055 and r_off > 0 else 0.0
                r_final = max(0.020, r_surf + r_off + toe_extra)
                pt = Vector((cx + rdir.x * r_final, cy + rdir.y * r_final, z_val))
                v = bm.verts.new(pt)
                v[meta_layer] = Vector((tag, z_val / 0.17, 0.5))
                ring.append(v)
            rings.append(ring)

        # Connect closed toroidal tube (rings[0]..rings[-1] and close inner wall rings[-1] -> rings[0])
        for i in range(len(rings)):
            r0 = rings[i]
            r1 = rings[(i + 1) % len(rings)]
            for s in range(n_seg):
                sn = (s + 1) % n_seg
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

        vert_meta = [tuple(v[meta_layer]) for v in bm.verts]
        prop = _finalize_prop_object(f"GardenBoot_{key}", bm, ob)
        fallback = f"Leg_{key}_Lower"
        pc.transfer_knn_weights(
            prop, ob, sorted(w_verts),
            allowed_bones=pc.LEG_BONE_GROUPS[key],
            k=10, power=2.0, max_inf=3, fallback_bone=fallback,
        )
        boot_props.append(prop)
        boot_metas.append(vert_meta)
        print(f"@@BOOT_{key}@@ center=({cx:.4f},{cy:.4f}) verts={len(prop.data.vertices)}")

    return boot_props, boot_metas


# ---------------------------------------------------------------------------
# Color Attributes & Lookdev Material (with Metallic > 0.85 for Brass Can!)
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts, n_base_verts, prop_meta_all):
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
    coat = L(COL_COAT)[:3]

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0] if orig_mask else (1, 1, 0, 1)
        is_prop = v0 >= n_base_verts

        if is_prop:
            tag = prop_meta_all[v0 - n_base_verts][0]
            if tag < 0.19:       # straw sun hat
                base = (*L(COL_STRAW_LIGHT)[:3], 0.72)
            elif tag < 0.32:     # hat ribbon
                base = (*L(COL_RIBBON)[:3], 0.55)
            elif tag < 0.45:     # leather belt
                base = (*L(COL_BELT)[:3], 0.54)
            elif tag < 0.59:     # canvas seed pouch
                base = (*L(COL_CANVAS)[:3], 0.76)
            elif tag < 0.72:     # botanical sprig
                base = (*L(COL_SPRIG)[:3], 0.48)
            elif tag < 0.86:     # metallic brass watering can & clasp
                base = (*L(COL_BRASS)[:3], 0.22)
            elif tag < 0.93:     # brown rubber garden boots
                base = (*L(COL_BOOT)[:3], 0.34)
            else:                # dark rubber boot sole & cuff
                base = (*L(COL_BOOT_SOLE)[:3], 0.46)
            mask, isl = (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in eye_v:
            base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*L(COL_HOOF)[:3], 0.40), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.46), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.60), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*coat, 0.58), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*L(COL_TAIL)[:3], 0.56), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*coat, 0.58), (1, 0, 0, 1), (1, 0, 0, 0)

        for k in range(poly.loop_total):
            li = poly.loop_start + k
            vi = poly.vertices[k]
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
            if vi >= n_base_verts:
                pm = prop_meta_all[vi - n_base_verts]
                a_prop.data[li].color = (pm[0], pm[1], pm[2], 1.0)
            else:
                a_prop.data[li].color = (0.0, 0.0, 0.0, 0.0)
    me.update()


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


def _ellipsoid(nodes, links, pos, center, radii, edge_in=0.55, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def _band(nodes, links, sock, lo, hi, loc=(0, 0)):
    up = _smooth(nodes, links, sock, lo - 0.03, lo + 0.03, 0.0, 1.0, loc)
    dn = _smooth(nodes, links, sock, hi - 0.03, hi + 0.03, 1.0, 0.0, (loc[0], loc[1] - 180))
    return pc.mul_math(nodes, links, up, dn, (loc[0] + 200, loc[1] - 80))


def build_material():
    mat = bpy.data.materials.new(f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (2600, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (2950, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1800, 0)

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

    attr_base = attr("PartBase", (-1550, 760))
    sep_mask = sep(attr("PartMask", (-1550, 500)), (-1320, 500))
    sep_isl = sep(attr("IslandMask", (-1550, 240)), (-1320, 240))
    sep_prop = sep(attr("PropData", (-1550, -40)), (-1320, -40))
    body = sep_isl.outputs["Red"]
    prop_tag = sep_prop.outputs["Red"]

    sxyz = nodes.new("ShaderNodeSeparateXYZ")
    sxyz.location = (-1550, -320)
    links.new(tc.outputs["Object"], sxyz.inputs["Vector"])
    ax = nodes.new("ShaderNodeMath")
    ax.operation = "ABSOLUTE"
    ax.location = (-1320, -280)
    links.new(sxyz.outputs["X"], ax.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1100, -280)
    links.new(ax.outputs["Value"], sym.inputs["X"])
    links.new(sxyz.outputs["Y"], sym.inputs["Y"])
    links.new(sxyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    col = attr_base.outputs["Color"]

    # 1) Soft olive-green coat: gentle earthy moss dorsal shading + soft sage-cream belly + rosy cheeks
    back_earth = _ellipsoid(nodes, links, sym_v, (0.0, 0.14, 0.78), (0.35, 0.38, 0.25), 0.20, 1.0, 0.62, (-760, 760))
    back_earth = pc.mul_math(nodes, links, back_earth, body, (-120, 760))
    col = pc.mix_rgba(nodes, links, back_earth, col, L(COL_COAT_EARTH), (120, 760))

    belly = _ellipsoid(nodes, links, sym_v, (0.0, 0.12, 0.22), (0.21, 0.44, 0.18), 0.45, 1.0, 1.0, (-760, 480))
    belly = pc.mul_math(nodes, links, belly, body, (-120, 480))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (360, 660))

    cheek = _ellipsoid(nodes, links, sym_v, (0.208, -0.445, 0.565), (0.088, 0.088, 0.072), 0.10, 1.0, 0.78, (-760, 200))
    cheek = pc.mul_math(nodes, links, cheek, body, (-120, 200))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (600, 620))
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (840, 580))

    # 2) Woven straw texture on sun hat (tag ~ 0.12)
    straw_mask = _band(nodes, links, prop_tag, 0.06, 0.18, (-760, -160))
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "Z"
    wave.inputs["Scale"].default_value = 38.0
    wave.inputs["Distortion"].default_value = 1.6
    wave.inputs["Detail"].default_value = 3.0
    wave.location = (-760, -480)
    links.new(tc.outputs["Object"], wave.inputs["Vector"])
    straw_col = pc.mix_rgba(nodes, links, wave.outputs["Fac"], L(COL_STRAW_DARK), L(COL_STRAW_LIGHT), (-420, -480))
    col = pc.mix_rgba(nodes, links, straw_mask, col, straw_col, (1120, 520))

    # 3) Woven canvas shading on seed pouch (tag ~ 0.52)
    canvas_mask = _band(nodes, links, prop_tag, 0.46, 0.58, (-760, -760))
    cn = nodes.new("ShaderNodeTexNoise")
    cn.inputs["Scale"].default_value = 110.0
    cn.inputs["Detail"].default_value = 5.0
    cn.location = (-760, -1040)
    links.new(tc.outputs["Object"], cn.inputs["Vector"])
    canvas_col = pc.mix_rgba(nodes, links, cn.outputs["Fac"], L(COL_CANVAS_DARK), L(COL_CANVAS), (-420, -1040))
    col = pc.mix_rgba(nodes, links, canvas_mask, col, canvas_col, (1380, 480))

    # 4) Brass watering can subtle warm patina modulation (tag ~ 0.80)
    brass_mask = _band(nodes, links, prop_tag, 0.74, 0.86, (-760, -1320))
    bn = nodes.new("ShaderNodeTexNoise")
    bn.inputs["Scale"].default_value = 45.0
    bn.inputs["Detail"].default_value = 3.0
    bn.location = (-760, -1600)
    links.new(tc.outputs["Object"], bn.inputs["Vector"])
    brass_col = pc.mix_rgba(nodes, links, bn.outputs["Fac"], L(COL_BRASS_DARK), L(COL_BRASS), (-420, -1600))
    col = pc.mix_rgba(nodes, links, brass_mask, col, brass_col, (1640, 440))

    links.new(col, bsdf.inputs["Base Color"])

    # Metallic: 0.92 on brass watering can & pouch clasp (tag ~ 0.80), 0.0 elsewhere
    metal_val = pc.mul_math(nodes, links, brass_mask, 0.92, (2050, 220))
    links.new(metal_val, bsdf.inputs["Metallic"])

    # Micro-roughness variation on coat
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 30.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1400, -320)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.03
    rmap.inputs["To Max"].default_value = 0.03
    rmap.location = (1640, -320)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (1880, -320), clamp=False)
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (2120, -280)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmul, radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])

    # Subtle woven straw + canvas bump
    straw_bump = pc.mul_math(nodes, links, wave.outputs["Fac"], straw_mask, (1760, -640))
    canvas_bump = pc.mul_math(nodes, links, cn.outputs["Fac"], canvas_mask, (1760, -820))
    bump_h = pc.max_math(nodes, links, straw_bump, canvas_bump, (2020, -720))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.003
    bump.location = (2260, -720)
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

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

    hat_ob, hat_meta = build_straw_sun_hat(ob, body_bvh)
    pouch_ob, pouch_meta = build_torso_belt_and_pouch(ob, body_bvh, body_verts)
    can_ob, can_meta = build_brass_watering_can(ob, body_bvh, body_verts)
    boot_obs, boot_metas = build_garden_boots(ob, parts)

    prop_objects = [hat_ob, pouch_ob, can_ob] + boot_obs
    pc.pack_props_uv_atlas(ob, prop_objects)
    pc.join_props_and_normalize_weights(ob, prop_objects, limit=4)

    prop_meta_all = hat_meta + pouch_meta + can_meta
    for bm_list in boot_metas:
        prop_meta_all += bm_list
    if len(ob.data.vertices) - n_base_verts != len(prop_meta_all):
        raise RuntimeError("Unexpected vertex count after prop join")

    paint_color_attributes(ob, parts, n_base_verts, prop_meta_all)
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
            bbox_filter=((-0.45, 0.45), (-0.50, 0.45), (0.00, 1.25)),
        )
        print("@@POKE@@" + json.dumps(rep))
        if not rep["pass"]:
            raise SystemExit("pose poke-through detected")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
