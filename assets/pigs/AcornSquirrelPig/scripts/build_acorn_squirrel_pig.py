"""Build AcornSquirrelPig (R007, Rare, หมูลูกโอ๊ค) from NormalPig.blend (read-only).

Warm oak-brown / chestnut coat with deeper oak saddle shading, soft tan belly/snout/inner ears,
warm rosy cheeks, dark chocolate hooves, plus TWO 3D props:
  1. AcornCapHat  — knitted/textured acorn cap hat with cute curved stem nub (rigid `Head`, |X| <= 0.088).
  2. ForestWoolScarf — cozy forest-green knitted wool scarf wrapped around the neck with a short
     trailing end (`pc.TORSO_BONES`, 0 Root weights).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_acorn_squirrel_pig.py -- --check-poke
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

SPECIES = "AcornSquirrelPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear
# Warm oak-brown / chestnut body palette
COL_COAT = "#A66A3E"         # warm oak-brown / chestnut
COL_SADDLE = "#7D4826"       # deeper chestnut dorsal/crown/tail
COL_BELLY = "#E8CCA0"        # soft warm tan belly
COL_SNOUT = "#E4BC8F"        # soft warm tan snout
COL_NOSTRIL = "#9C6942"      # warm cocoa nostrils
COL_CHEEK = "#D88966"        # cozy warm peach-chestnut cheeks
COL_INNER_EAR = "#E5C096"    # soft tan inner ears
COL_EYE = "#22150D"          # glossy dark espresso eyes
COL_HOOF = "#3A2215"         # dark chocolate hooves
COL_TAIL = "#7E4A28"         # oak-chestnut tail

# Prop palettes
COL_CAP_MAIN = "#6E4224"     # knitted acorn cap brown
COL_CAP_DARK = "#4A2914"     # acorn cap knitted scale shadow
COL_CAP_CUFF = "#5B341B"     # rolled knitted rim cuff
COL_CAP_STEM = "#4B2B16"     # wooden/knitted stem nub
COL_SCARF_MAIN = "#2E6D43"   # cozy forest-green wool
COL_SCARF_DARK = "#1E4E2E"   # deep pine knit rib shadow
COL_SCARF_STRIPE = "#D9B670" # warm golden-tan accent stripe near tail tip

HAT_MAX_X = 0.088
HAT_EMBED = 0.005
SCARF_EMBED = 0.005


def _finalize_prop_mesh(name, bm, ob_ref):
    """Create object from bmesh, smooth shade, make normals outward, and Smart UV Project."""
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
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    prop.select_set(False)
    return prop


def _cap_ring_fan(bm, ring, center_co, flip=False):
    """Close an open loop of bmesh verts with a triangle fan to center_co."""
    cv = bm.verts.new(center_co)
    n = len(ring)
    for i in range(n):
        v1 = ring[i]
        v2 = ring[(i + 1) % n]
        try:
            bm.faces.new((cv, v2, v1) if flip else (cv, v1, v2))
        except ValueError:
            pass
    return cv


def _bridge_rings(bm, ring_a, ring_b):
    """Connect two equal-length bmesh vertex loops with quads."""
    n = len(ring_a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))


# ---------------------------------------------------------------------------
# Prop 1: Knitted Acorn Cap Hat + Stem Nub (rigid on Head, |X| <= 0.088)
# ---------------------------------------------------------------------------
def build_acorn_hat(ob, body_bvh):
    cx, cy = 0.0, -0.282
    hit_c = body_bvh.ray_cast(Vector((cx, cy, 1.35)), Vector((0, 0, -1)), 1.0)
    if hit_c[0] is None:
        raise RuntimeError("Acorn hat crown raycast missed")
    crown_z = hit_c[0].z

    n_seg = 28
    rx_base, ry_base = 0.078, 0.088
    # Sample body crown surface around the rim so the cuff hugs the head cleanly
    rim_zs = []
    for i in range(n_seg):
        phi = 2.0 * math.pi * i / n_seg
        px = cx + rx_base * math.cos(phi)
        py = cy + ry_base * math.sin(phi)
        h = body_bvh.ray_cast(Vector((px, py, 1.35)), Vector((0, 0, -1)), 1.0)
        z_s = h[0].z if h[0] is not None else (crown_z - 0.022)
        rim_zs.append(z_s - HAT_EMBED)

    # Smooth rim heights cyclically
    for _ in range(2):
        rim_zs = [0.25 * rim_zs[(i - 1) % n_seg] + 0.5 * rim_zs[i] + 0.25 * rim_zs[(i + 1) % n_seg]
                  for i in range(n_seg)]

    # Profile stations: (scale_xy, z_offset_above_rim, is_dome, dome_t)
    # First 4 rings form a plump rolled knitted cuff; remaining 6 form the domed acorn cupola
    stations = [
        (0.95, 0.000, False, 0.00),   # embedded underside rim
        (1.07, 0.006, False, 0.00),   # outer lower cuff bulge
        (1.09, 0.017, False, 0.00),   # outer upper cuff bulge
        (1.01, 0.026, False, 0.00),   # cuff-to-cupola crease
        (0.97, 0.036, True,  0.18),
        (0.89, 0.049, True,  0.38),
        (0.75, 0.063, True,  0.58),
        (0.54, 0.075, True,  0.76),
        (0.28, 0.083, True,  0.90),
    ]

    bm = bmesh.new()
    rings = []
    apex_z = crown_z + 0.072
    for sc, dz, is_dome, dt in stations:
        ring = []
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / n_seg
            # Subtle knitted diamond/scale relief on the cupola
            bump = 0.0
            if is_dome:
                bump = 0.0018 * math.sin(14.0 * phi + dt * 5.5) * math.sin(math.pi * dt)
            else:
                # Subtle vertical rib on the rolled cuff
                bump = 0.0010 * math.cos(28.0 * phi)
            r_x = rx_base * sc + bump
            r_y = ry_base * sc + bump
            px = cx + r_x * math.cos(phi)
            py = cy + r_y * math.sin(phi)
            # Blend from rim-conforming height to level crown apex
            z_rim = rim_zs[i] + dz
            z_level = (crown_z - 0.014) + dz * 1.02
            pz = z_rim * (1.0 - dt) + z_level * dt
            ring.append(bm.verts.new(Vector((px, py, pz))))
        rings.append(ring)

    for k in range(len(rings) - 1):
        _bridge_rings(bm, rings[k], rings[k + 1])

    # Close bottom (embedded inside head) and top apex
    avg_bot_z = sum(rim_zs) / len(rim_zs)
    _cap_ring_fan(bm, rings[0], Vector((cx, cy, avg_bot_z)), flip=True)
    top_z = max(v.co.z for v in rings[-1]) + 0.004
    _cap_ring_fan(bm, rings[-1], Vector((cx, cy, top_z)), flip=False)

    n_cap_verts = len(bm.verts)

    # Cute slightly curved wooden/knitted acorn stem nub embedded into cupola apex
    stem_seg = 12
    stem_pts = [
        (Vector((cx, cy, top_z - 0.012)), 0.0135),
        (Vector((cx + 0.001, cy + 0.001, top_z - 0.001)), 0.0120),
        (Vector((cx + 0.002, cy + 0.003, top_z + 0.010)), 0.0100),
        (Vector((cx + 0.004, cy + 0.007, top_z + 0.022)), 0.0092),
        (Vector((cx + 0.007, cy + 0.012, top_z + 0.033)), 0.0096),
        (Vector((cx + 0.010, cy + 0.017, top_z + 0.041)), 0.0110),
        (Vector((cx + 0.011, cy + 0.019, top_z + 0.045)), 0.0085),
    ]
    s_rings = []
    for idx, (pt, rad) in enumerate(stem_pts):
        if idx == 0:
            tang = (stem_pts[1][0] - pt).normalized()
        elif idx == len(stem_pts) - 1:
            tang = (pt - stem_pts[-2][0]).normalized()
        else:
            tang = (stem_pts[idx + 1][0] - stem_pts[idx - 1][0]).normalized()
        side = Vector((1.0, 0.0, 0.0)).cross(tang)
        if side.length < 1e-4:
            side = Vector((0.0, 1.0, 0.0)).cross(tang)
        side.normalize()
        binorm = tang.cross(side).normalized()
        s_ring = []
        for j in range(stem_seg):
            a = 2.0 * math.pi * j / stem_seg
            co = pt + (side * math.cos(a) + binorm * math.sin(a)) * rad
            s_ring.append(bm.verts.new(co))
        s_rings.append(s_ring)

    for k in range(len(s_rings) - 1):
        _bridge_rings(bm, s_rings[k], s_rings[k + 1])
    _cap_ring_fan(bm, s_rings[0], stem_pts[0][0], flip=True)
    _cap_ring_fan(bm, s_rings[-1], stem_pts[-1][0] + Vector((0.001, 0.002, 0.002)), flip=False)

    max_x = max(abs(v.co.x) for v in bm.verts)
    if max_x > HAT_MAX_X:
        raise RuntimeError(f"AcornCapHat too wide for ear clearance: |X|max={max_x:.4f} > {HAT_MAX_X}")

    cuff_z_cut = avg_bot_z + 0.027
    prop = _finalize_prop_mesh("AcornCapHat", bm, ob)
    pc.assign_rigid_bone_weights(prop, "Head")
    print(f"@@HAT@@ crown_z={crown_z:.4f} top_z={top_z:.4f} max|X|={max_x:.4f} "
          f"verts={len(prop.data.vertices)} tris={sum(len(p.vertices)-2 for p in prop.data.polygons)}")
    return prop, n_cap_verts, cuff_z_cut


# ---------------------------------------------------------------------------
# Prop 2: Cozy Forest-Green Knitted Wool Scarf + Short Trailing End (TORSO_BONES)
# ---------------------------------------------------------------------------
def build_wool_scarf(ob, body_bvh, body_verts):
    # Anatomical neck plane: nape behind ears (Y~-0.08, Z~0.84), throat below chin (Y~-0.33, Z~0.35)
    neck_c = Vector((0.0, -0.200, 0.590))
    u_axis = Vector((0.0, 0.42, 0.908)).normalized()  # toward nape (+Y, +Z)
    r_axis = Vector((1.0, 0.0, 0.0))                  # pig's left (+X)
    n_axis = r_axis.cross(u_axis).normalized()        # neck axial direction

    n_loop = 44
    n_sec = 14
    surf_pts = []
    dirs = []
    for i in range(n_loop):
        th = 2.0 * math.pi * i / n_loop
        d = (r_axis * math.cos(th) + u_axis * math.sin(th)).normalized()
        dirs.append(d)
        hit = body_bvh.ray_cast(neck_c + d * 0.85, -d, 1.2)
        if hit[0] is None:
            raise RuntimeError(f"Scarf neck raycast missed at theta={math.degrees(th):.1f}")
        surf_pts.append(hit[0].copy())

    # Smooth sampled neck contour cyclically so the knitted wrap flows softly
    for _ in range(3):
        surf_pts = [
            surf_pts[(i - 1) % n_loop] * 0.25 + surf_pts[i] * 0.50 + surf_pts[(i + 1) % n_loop] * 0.25
            for i in range(n_loop)
        ]

    # Build plump knitted collar ring: inner edge embedded 5 mm, outer edge ~38 mm outside body
    rad_out = 0.0220      # half-thickness radially -> total thickness 44 mm (5 mm in, 39 mm out)
    rad_ax = 0.036        # half-width along neck -> total scarf collar width ~72 mm
    bm = bmesh.new()
    collar_rings = []
    for i in range(n_loop):
        th = 2.0 * math.pi * i / n_loop
        d = dirs[i]
        # Slightly fuller in front/sides, slightly sleeker behind ears at top nape
        top_taper = 0.88 if math.sin(th) > 0.4 else 1.0
        r_r = rad_out * top_taper
        r_a = rad_ax * (0.90 if math.sin(th) > 0.4 else 1.05)
        # Gentle organic wrap wave
        wave = 0.0025 * math.sin(3.0 * th + 0.6)
        # Center of tube cross-section: inner edge sits at (surf - SCARF_EMBED)
        center = surf_pts[i] + d * (r_r - SCARF_EMBED + wave)
        ring = []
        for j in range(n_sec):
            psi = 2.0 * math.pi * j / n_sec
            # Softly flattened oval cross-section (cozy folded wool)
            rib = 1.0 + 0.04 * math.cos(6.0 * psi)
            off_d = math.cos(psi) * r_r * rib
            off_n = math.sin(psi) * r_a
            ring.append(bm.verts.new(center + d * off_d + n_axis * off_n))
        collar_rings.append(ring)

    for i in range(n_loop):
        _bridge_rings(bm, collar_rings[i], collar_rings[(i + 1) % n_loop])

    n_collar_verts = len(bm.verts)

    # Short trailing scarf end draping down the pig's front-right chest (-X, -Y)
    # Anchor inside the collar around theta = -125 deg (pig's right-front, visible in Hero_34 & Front)
    th_anchor = math.radians(-125.0)
    idx_a = int(round((th_anchor % (2.0 * math.pi)) / (2.0 * math.pi) * n_loop)) % n_loop
    anchor_d = dirs[idx_a]
    anchor_pt = surf_pts[idx_a] + anchor_d * (rad_out - SCARF_EMBED)

    # Build a gently curving downward ribbon (10 stations) staying >= 14 mm outside chest
    tail_stations = []
    n_tail = 10
    for s in range(n_tail):
        t = s / (n_tail - 1)
        # Start embedded inside collar, step slightly forward-outward, drape downward
        p_guess = anchor_pt + Vector((
            -0.016 * t - 0.008 * (t ** 2),
            -0.026 * t - 0.018 * math.sin(math.pi * t * 0.8),
            -0.130 * t,
        ))
        # Ensure outer drape stays comfortably outside body surface (no poke-through)
        if s >= 2:
            loc, nrm, _fi, dist = body_bvh.find_nearest(p_guess)
            if loc is not None:
                v_out = p_guess - loc
                # Check if p_guess is too close or inside body
                if v_out.dot(nrm) < 0.022:
                    p_guess = loc + nrm * 0.024
        # Width tapers gently from knot then flares slightly toward ribbed tip
        w_half = 0.024 + 0.011 * math.sin(math.pi * (0.25 + 0.75 * t))
        th_half = 0.0105 * (1.0 - 0.18 * t)
        tail_stations.append((p_guess, w_half, th_half, t))

    t_sec = 12
    tail_rings = []
    for s, (pt, w_h, th_h, t) in enumerate(tail_stations):
        if s == 0:
            tang = (tail_stations[1][0] - pt).normalized()
        elif s == n_tail - 1:
            tang = (pt - tail_stations[-2][0]).normalized()
        else:
            tang = (tail_stations[s + 1][0] - tail_stations[s - 1][0]).normalized()
        # Face outward toward front-right (-X, -Y)
        out_hint = Vector((-0.55, -0.83, 0.0)).normalized()
        side = tang.cross(out_hint).normalized()
        out_n = side.cross(tang).normalized()
        ring = []
        for j in range(t_sec):
            psi = 2.0 * math.pi * j / t_sec
            # Soft rectangular wool strap cross-section
            cx_s = math.cos(psi)
            sy_s = math.sin(psi)
            # Superellipse-like softening
            sx = math.copysign(abs(cx_s) ** 0.78, cx_s) * w_h
            sy = math.copysign(abs(sy_s) ** 0.78, sy_s) * th_h
            ring.append(bm.verts.new(pt + side * sx + out_n * sy))
        tail_rings.append(ring)

    for s in range(n_tail - 1):
        _bridge_rings(bm, tail_rings[s], tail_rings[s + 1])
    _cap_ring_fan(bm, tail_rings[0], tail_stations[0][0], flip=True)
    _cap_ring_fan(bm, tail_rings[-1], tail_stations[-1][0] + Vector((0, 0, -0.002)), flip=False)

    # 3 cute chunky knitted wool fringe nubs embedded 4 mm into the trailing tip
    tip_pt, tip_w, _tip_th, _ = tail_stations[-1]
    tip_tang = (tip_pt - tail_stations[-2][0]).normalized()
    tip_side = tip_tang.cross(Vector((-0.55, -0.83, 0.0)).normalized()).normalized()
    for k in (-1, 0, 1):
        f_base = tip_pt + tip_side * (k * tip_w * 0.58) - tip_tang * 0.004
        f_len = 0.022
        m = Matrix.Translation(f_base + tip_tang * (f_len * 0.5))
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=True, segments=8,
            radius1=0.0068, radius2=0.0048, depth=f_len, matrix=m,
        )
        # Rotate fringe cone slightly along tip_tang
        rot_q = Vector((0, 0, -1)).rotation_difference(tip_tang).to_matrix().to_4x4()
        piv = f_base + tip_tang * (f_len * 0.5)
        bmesh.ops.rotate(bm, cent=piv, matrix=rot_q, verts=ret["verts"])

    prop = _finalize_prop_mesh("ForestWoolScarf", bm, ob)
    # Torso + Head kNN weights (strictly 0 Root weights, no ear/leg pull; follows nape & throat cleanly)
    pc.transfer_knn_weights(
        prop, ob, body_verts, allowed_bones=pc.TORSO_BONES | {"Head"},
        k=12, power=2.0, max_inf=4, fallback_bone="Chest",
    )
    z_min = min(v.co.z for v in prop.data.vertices)
    print(f"@@SCARF@@ verts={len(prop.data.vertices)} tris={sum(len(p.vertices)-2 for p in prop.data.polygons)} "
          f"min_z={z_min:.4f} collar_verts={n_collar_verts}")
    return prop, n_collar_verts, tip_pt.z


# ---------------------------------------------------------------------------
# Color Attributes (PartBase, PartMask, IslandMask, PropData)
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts, n_base_verts, hat_start, hat_stem_start, scarf_start, cuff_z_cut, scarf_tip_z):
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
    a_prop = fresh("PropData")  # R=is_hat, G=is_scarf, B=sub_part, A=stripe_mask

    snout_v = parts["snout"]["verts"]
    ear_v = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    ear_l = parts["ear_l"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]
    coat = L(COL_COAT)[:3]

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0] if orig_mask else (1, 1, 0, 1)
        pdata = (0.0, 0.0, 0.0, 0.0)
        if v0 >= scarf_start:
            # Forest-green wool scarf (stripe band near trailing tip)
            avg_z = sum(me.vertices[vi].co.z for vi in poly.vertices) / len(poly.vertices)
            avg_x = sum(me.vertices[vi].co.x for vi in poly.vertices) / len(poly.vertices)
            is_stripe = (avg_x < -0.05 and (scarf_tip_z + 0.014) <= avg_z <= (scarf_tip_z + 0.036))
            col_s = L(COL_SCARF_STRIPE)[:3] if is_stripe else L(COL_SCARF_MAIN)[:3]
            base = (*col_s, 0.84)
            mask, isl = (0, 0, 0, 1), (0, 0, 0, 0)
            pdata = (0.0, 1.0, 1.0 if is_stripe else 0.0, 1.0)
        elif v0 >= hat_start:
            if v0 >= hat_stem_start:
                base = (*L(COL_CAP_STEM)[:3], 0.72)
                pdata = (1.0, 0.0, 1.0, 1.0)  # B=1.0 -> stem
            else:
                avg_z = sum(me.vertices[vi].co.z for vi in poly.vertices) / len(poly.vertices)
                if avg_z <= cuff_z_cut:
                    base = (*L(COL_CAP_CUFF)[:3], 0.82)
                    pdata = (1.0, 0.0, 0.5, 1.0)  # B=0.5 -> rolled cuff
                else:
                    base = (*L(COL_CAP_MAIN)[:3], 0.78)
                    pdata = (1.0, 0.0, 0.0, 1.0)  # B=0.0 -> knitted acorn cupola
            mask, isl = (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in eye_v:
            base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*L(COL_HOOF)[:3], 0.38), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.46), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.60), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*coat, 0.60), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*L(COL_TAIL)[:3], 0.58), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*coat, 0.60), (1, 0, 0, 1), (1, 0, 0, 0)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
            a_prop.data[li].color = pdata
    me.update()


# ---------------------------------------------------------------------------
# Procedural Lookdev Material (Warm Oak/Chestnut + Knitted Acorn Cap + Wool Scarf)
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


def ellipsoid(nodes, links, pos, center, radii, edge_in=0.55, edge_out=1.0, strength=1.0, loc=(0, 0)):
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
    is_hat = sep_prop.outputs["Red"]
    is_scarf = sep_prop.outputs["Green"]
    sub_part = sep_prop.outputs["Blue"]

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

    # 1. Deeper warm chestnut dorsal/saddle shading (back + rump + crown)
    saddle = ellipsoid(nodes, links, sym_v, (0.0, 0.08, 0.80), (0.28, 0.50, 0.24), 0.35, 1.0, 0.72, (-740, 820))
    saddle = pc.mul_math(nodes, links, saddle, body, (-100, 820))
    col = pc.mix_rgba(nodes, links, saddle, col, L(COL_SADDLE), (220, 760))

    # 2. Soft warm tan belly + lower chest
    belly = ellipsoid(nodes, links, sym_v, (0.0, 0.05, 0.21), (0.22, 0.48, 0.19), 0.45, 1.0, 0.95, (-740, 520))
    belly = pc.mul_math(nodes, links, belly, body, (-100, 520))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (520, 700))

    # 3. Cozy warm rosy cheeks
    cheek = ellipsoid(nodes, links, sym_v, (0.205, -0.445, 0.565), (0.085, 0.085, 0.070), 0.10, 1.0, 0.65, (-740, 220))
    cheek = pc.mul_math(nodes, links, cheek, body, (-100, 220))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (820, 640))

    # 4. Soft tan inner ears
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (1120, 580))

    # 5. Knitted acorn cap diamond/scale pattern (voronoi + wave on cupola only: sub_part < 0.25)
    cupola_only = _smooth(nodes, links, sub_part, 0.15, 0.35, 1.0, 0.0, (-800, -520))
    cupola_mask = pc.mul_math(nodes, links, is_hat, cupola_only, (-560, -520))
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 68.0
    vor.inputs["Randomness"].default_value = 0.22
    vor.location = (-800, -760)
    links.new(tc.outputs["Object"], vor.inputs["Vector"])
    cap_edge = _smooth(nodes, links, vor.outputs["Distance"], 0.02, 0.20, 1.0, 0.0, (-560, -760))
    cap_pat = pc.mul_math(nodes, links, cap_edge, cupola_mask, (-320, -640))
    col = pc.mix_rgba(nodes, links, cap_pat, col, L(COL_CAP_DARK), (1440, 520))

    # 6. Cozy forest-green knitted wool rib texture on scarf (not overriding golden stripe)
    no_stripe = _smooth(nodes, links, sub_part, 0.3, 0.7, 1.0, 0.0, (-800, -1020))
    scarf_green = pc.mul_math(nodes, links, is_scarf, no_stripe, (-560, -1020))
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 38.0
    wave.inputs["Distortion"].default_value = 1.6
    wave.inputs["Detail"].default_value = 2.0
    wave.location = (-800, -1240)
    links.new(tc.outputs["Object"], wave.inputs["Vector"])
    knit_dark = _smooth(nodes, links, wave.outputs["Fac"], 0.20, 0.75, 0.55, 0.0, (-560, -1240))
    knit_fac = pc.mul_math(nodes, links, knit_dark, scarf_green, (-320, -1120))
    col = pc.mix_rgba(nodes, links, knit_fac, col, L(COL_SCARF_DARK), (1760, 460))
    links.new(col, bsdf.inputs["Base Color"])

    # Roughness micro-variation on fur & knit
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 34.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1300, -560)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.035
    rmap.inputs["To Max"].default_value = 0.035
    rmap.location = (1540, -560)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (1780, -560), clamp=False)
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (2020, -520)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmul, radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])

    # Tactile normal bump for knitted acorn cap + wool scarf
    hat_h = pc.mul_math(nodes, links, cap_edge, is_hat, (1300, -960))
    scarf_h = pc.mul_math(nodes, links, wave.outputs["Fac"], is_scarf, (1300, -1160))
    bump_h = pc.max_math(nodes, links, hat_h, scarf_h, (1580, -1060))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.004
    bump.location = (2020, -960)
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.04
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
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

    hat_ob, n_cap_verts, cuff_z_cut = build_acorn_hat(ob, body_bvh)
    scarf_ob, _n_collar_verts, scarf_tip_z = build_wool_scarf(ob, body_bvh, body_verts)

    hat_start = n_base_verts
    hat_stem_start = hat_start + n_cap_verts
    scarf_start = hat_start + len(hat_ob.data.vertices)

    pc.pack_props_uv_atlas(ob, [hat_ob, scarf_ob])
    pc.join_props_and_normalize_weights(ob, [hat_ob, scarf_ob], limit=4)

    paint_color_attributes(
        ob, parts, n_base_verts, hat_start, hat_stem_start, scarf_start, cuff_z_cut, scarf_tip_z
    )
    ob.data.materials.clear()
    ob.data.materials.append(build_material())
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    info = {
        "ok": True, "saved": OUT_BLEND, "mesh": ob.name, "armature": arm.name,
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
            bbox_filter=((-0.38, 0.38), (-0.55, 0.05), (0.15, 1.25)),
        )
        print("@@POKE@@" + json.dumps(rep))
        if not rep["pass"]:
            raise SystemExit("pose poke-through detected")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
