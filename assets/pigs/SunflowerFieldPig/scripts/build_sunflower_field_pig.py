"""Build SunflowerFieldPig (R006, Rare, หมูทุ่งทานตะวัน) from NormalPig.blend (read-only).

Warm golden-yellow body with soft sunlit cream snout/belly, warm apricot cheeks,
and roasted sunflower-seed brown hooves, plus TWO 3D props:
  1. SunflowerMane (TORSO_BONES kNN, 0 Root weights): layered golden-yellow sunflower
     petal mane/ruffle with a warm brown seeded inner ring embedded 4.5 mm into the
     neck/collar for 0 floating islands and clean Idle/Walk/HappyHop clearance.
  2. HeadLeaves (Head rigid, |X| <= 0.090): two fresh green sunflower leaves
     sprouting cleanly from the center-top of the crown (stem embedded 4.5 mm).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_sunflower_field_pig.py -- --check-poke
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

SPECIES = "SunflowerFieldPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear

# Palette (warm sunlit sunflower theme, dielectric / --no-metallic)
COL_COAT = "#F8D568"          # soft warm sunlit golden-yellow body
COL_COAT_WARM = "#EEB438"     # sun-kissed amber warmth on back/rump
COL_BELLY = "#FFF7DC"         # soft sunlit cream belly
COL_SNOUT = "#FFF0C8"         # soft sunlit cream snout
COL_NOSTRIL = "#B87A3A"       # warm caramel-brown nostrils
COL_CHEEK = "#F49D5B"         # warm apricot-peach cheeks
COL_INNER_EAR = "#FDE5A2"     # warm pale cream-gold inner ears
COL_EYE = "#24160D"           # glossy dark espresso eyes
COL_HOOF = "#5C381E"          # roasted sunflower-seed brown hooves
COL_TAIL = "#F2C344"          # warm golden tail

COL_SEED_DARK = "#462610"     # seeded inner ring base
COL_SEED_LIGHT = "#7A4B20"    # seeded inner ring highlights
COL_PETAL_BASE = "#EE8A0A"    # warm marigold petal base
COL_PETAL_TIP = "#FFD819"     # vivid sunlit sunflower yellow tip
COL_PETAL_BACK_BASE = "#D66E08"
COL_PETAL_BACK_TIP = "#F5B810"
COL_LEAF_BASE = "#3D7E28"     # deep sunflower leaf/stem green
COL_LEAF_TIP = "#62B838"      # fresh sunlit sunflower leaf green
COL_LEAF_VEIN = "#88D452"     # soft lime vein highlight

EMBED = 0.0045
HEAD_LEAF_MAX_X = 0.088       # strict <= 0.090 ear clearance


# ---------------------------------------------------------------------------
# Mesh finalization helper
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


# ---------------------------------------------------------------------------
# Prop 1: Sunflower Petal Mane & Seeded Inner Ring (TORSO_BONES)
# ---------------------------------------------------------------------------
def _add_petal(bm, origin, out_dir, side_dir, fwd_dir, length, width, thick,
               tilt_fwd, cup, layer_tag, meta_layer):
    """Build a closed, smooth quad-based teardrop sunflower petal."""
    # 6 rings along length (t=0 embedded in ring, t=1 rounded tip), 6 around perimeter
    t_vals = [0.0, 0.16, 0.42, 0.68, 0.88, 1.0]
    w_prof = [0.42, 0.88, 1.00, 0.92, 0.56, 0.14]
    h_prof = [0.80, 1.00, 0.95, 0.78, 0.48, 0.20]
    # Perimeter angles around petal cross-section (6 segments)
    n_seg = 6
    rings = []
    # Slight forward/backward tilt and gentle natural arch
    for i, (t, wf, hf) in enumerate(zip(t_vals, w_prof, h_prof)):
        hw = width * 0.5 * wf
        hh = thick * 0.5 * hf
        arch = math.sin(t * math.pi) * (0.008 * cup)
        fwd_shift = t * length * math.tan(math.radians(tilt_fwd)) + arch
        center = origin + out_dir * (t * length) + fwd_dir * fwd_shift
        ring = []
        for s in range(n_seg):
            ang = (2.0 * math.pi * s) / n_seg
            cx = math.cos(ang)
            cz = math.sin(ang)
            # Subtle cupping (edges curl slightly forward) + slight central ridge
            edge_cup = (cx * cx) * 0.004 * cup * math.sin(t * math.pi)
            pt = center + side_dir * (cx * hw) + fwd_dir * (cz * hh + edge_cup)
            v = bm.verts.new(pt)
            v[meta_layer] = Vector((layer_tag, t, 1.0 - abs(cx)))
            ring.append(v)
        rings.append(ring)

    # Side quads
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    # Cap base and tip with center vertex for clean watertight manifold
    base_c = bm.verts.new(origin - out_dir * 0.003)
    base_c[meta_layer] = Vector((layer_tag, 0.0, 1.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        bm.faces.new((base_c, rings[0][sn], rings[0][s]))

    tip_pos = origin + out_dir * (length * 1.03) + fwd_dir * (length * math.tan(math.radians(tilt_fwd)))
    tip_c = bm.verts.new(tip_pos)
    tip_c[meta_layer] = Vector((layer_tag, 1.0, 1.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        bm.faces.new((rings[-1][s], rings[-1][sn], tip_c))


def build_sunflower_mane(ob, body_bvh, body_verts):
    """Build layered sunflower petal mane + warm brown seeded collar ring."""
    # Collar plane: top sits on torso shoulders behind Head-weighted occiput, bottom on chest
    collar_c = Vector((0.0, -0.110, 0.560))
    up_dir = Vector((0.0, 0.42, 0.9075)).normalized()
    right_dir = Vector((1.0, 0.0, 0.0))
    fwd_dir = right_dir.cross(up_dir).normalized()  # points toward -Y, slightly +Z
    if fwd_dir.y > 0:
        fwd_dir = -fwd_dir

    # Sample exact body surface radius around the collar plane
    n_ring = 36
    raw_radii = []
    for i in range(n_ring):
        ang = (2.0 * math.pi * i) / n_ring  # 0 = top (+up_dir), pi/2 = +X, pi = bottom
        rad_dir = (up_dir * math.cos(ang) + right_dir * math.sin(ang)).normalized()
        start = collar_c + rad_dir * 0.55
        hit = body_bvh.ray_cast(start, -rad_dir, 0.65)
        if hit[0] is not None:
            r = (hit[0] - collar_c).dot(rad_dir)
        else:
            r = 0.25
        raw_radii.append(r)

    # Smooth radii slightly so collar flows organically without sharp kinks
    radii = []
    for i in range(n_ring):
        r_avg = (
            0.2 * raw_radii[(i - 2) % n_ring]
            + 0.2 * raw_radii[(i - 1) % n_ring]
            + 0.2 * raw_radii[i]
            + 0.2 * raw_radii[(i + 1) % n_ring]
            + 0.2 * raw_radii[(i + 2) % n_ring]
        )
        # Never push inward below raw surface + small safety, keep snug to body
        radii.append(min(max(r_avg, raw_radii[i] - 0.002), raw_radii[i] + 0.008))

    bm = bmesh.new()
    meta_layer = bm.verts.layers.float_vector.new("prop_meta")

    # 1) Warm brown seeded inner ring (embedded 4.5 mm into neck/chest, bulging 22 mm out)
    # Cross-section tapers slightly narrower on the embedded side to prevent body poke-through
    n_sec = 10
    ring_loops = []
    for i in range(n_ring):
        ang = (2.0 * math.pi * i) / n_ring
        rad_dir = (up_dir * math.cos(ang) + right_dir * math.sin(ang)).normalized()
        r_surf = radii[i]
        # Slightly slimmer at very bottom chest to keep front leg clearance generous
        bot_w = 0.5 * (1.0 - math.cos(ang))  # 0 at top, 1 at bottom
        rad_out = 0.025 - 0.004 * bot_w
        rad_in = -EMBED
        half_fwd = 0.018 - 0.003 * bot_w

        loop = []
        for s in range(n_sec):
            sa = (2.0 * math.pi * s) / n_sec
            # sa=0 -> outer crest (+rad_out), sa=pi -> embedded inner root (rad_in)
            ca = math.cos(sa)
            sa_sin = math.sin(sa)
            r_off = rad_out * ca if ca >= 0 else (-rad_in) * ca  # maps [-1,1] -> [rad_in, rad_out]
            # Taper width along fwd_dir on embedded side (ca < 0)
            taper = 1.0 if ca >= 0 else (1.0 + 0.42 * ca)  # 1.0 at surface, 0.58 at embedded root
            f_off = sa_sin * half_fwd * taper
            pt = collar_c + rad_dir * (r_surf + r_off) + fwd_dir * f_off
            v = bm.verts.new(pt)
            v[meta_layer] = Vector((0.25, max(0.0, ca), 0.5 + 0.5 * sa_sin))
            loop.append(v)
        ring_loops.append(loop)

    for i in range(n_ring):
        l0 = ring_loops[i]
        l1 = ring_loops[(i + 1) % n_ring]
        for s in range(n_sec):
            sn = (s + 1) % n_sec
            bm.faces.new((l0[s], l1[s], l1[sn], l0[sn]))

    # 2) Two staggered layers of sculpted sunflower petals (16 front + 16 back = 32 petals)
    def _sample_r(ang):
        f_idx = (ang % (2.0 * math.pi)) / (2.0 * math.pi) * n_ring
        i0 = int(math.floor(f_idx)) % n_ring
        i1 = (i0 + 1) % n_ring
        frac = f_idx - math.floor(f_idx)
        return radii[i0] * (1.0 - frac) + radii[i1] * frac

    n_petals = 16
    for layer_idx, (phase, tag, len_base, wid_base, tilt, fwd_off, cup) in enumerate([
        (0.0, 0.50, 0.118, 0.072, 13.0, 0.006, 1.0),          # front layer
        (math.pi / n_petals, 0.75, 0.132, 0.078, 3.0, -0.004, -0.5),  # back layer
    ]):
        for k in range(n_petals):
            ang = (2.0 * math.pi * k) / n_petals + phase
            rad_dir = (up_dir * math.cos(ang) + right_dir * math.sin(ang)).normalized()
            tang_dir = (-up_dir * math.sin(ang) + right_dir * math.cos(ang)).normalized()
            r_surf = _sample_r(ang)
            bot_w = 0.5 * (1.0 - math.cos(ang))  # 0 at top, 1 at bottom chest
            # Keep chest petals slightly shorter for clean front-leg clearance
            scale_l = 1.0 - 0.34 * (bot_w ** 1.3)
            # Embed petal base 7 mm inside the outer crest of the seeded inner ring
            origin = collar_c + rad_dir * (r_surf + 0.011 - 0.003 * bot_w) + fwd_dir * fwd_off
            _add_petal(
                bm,
                origin=origin,
                out_dir=rad_dir,
                side_dir=tang_dir,
                fwd_dir=fwd_dir,
                length=len_base * scale_l,
                width=wid_base * (1.0 - 0.14 * bot_w),
                thick=0.016,
                tilt_fwd=tilt,
                cup=cup,
                layer_tag=tag,
                meta_layer=meta_layer,
            )

    # Extract per-vertex prop_meta before converting bmesh to mesh
    vert_meta = [tuple(v[meta_layer]) for v in bm.verts]
    prop = _finalize_prop_object("SunflowerMane", bm, ob)
    pc.transfer_knn_weights(
        prop, ob, body_verts,
        allowed_bones=pc.TORSO_BONES,
        k=12, power=2.0, max_inf=4, fallback_bone="Chest",
    )
    print(f"@@MANE@@ verts={len(prop.data.vertices)} polys={len(prop.data.polygons)} "
          f"r_min={min(radii):.4f} r_max={max(radii):.4f}")
    return prop, vert_meta


# ---------------------------------------------------------------------------
# Prop 2: Two Fresh Green Sunflower Head Leaves (Head rigid, |X| <= 0.090)
# ---------------------------------------------------------------------------
def _add_leaf(bm, base_pt, axis_dir, side_dir, up_dir, length, width, thick, meta_layer):
    """Build a sculpted ovate/heart-shaped sunflower leaf with gentle midrib crease."""
    t_vals = [0.0, 0.18, 0.42, 0.68, 0.88, 1.0]
    w_prof = [0.22, 0.82, 1.00, 0.80, 0.40, 0.08]
    h_prof = [0.80, 1.00, 0.90, 0.70, 0.45, 0.20]
    n_seg = 6
    rings = []
    for t, wf, hf in zip(t_vals, w_prof, h_prof):
        hw = width * 0.5 * wf
        hh = thick * 0.5 * hf
        # Gentle upward arch then soft droop toward tip
        arch_z = math.sin(t * math.pi) * 0.014 - (t ** 2.2) * 0.008
        center = base_pt + axis_dir * (t * length) + up_dir * arch_z
        ring = []
        for s in range(n_seg):
            ang = (2.0 * math.pi * s) / n_seg
            cx = math.cos(ang)
            cz = math.sin(ang)
            # V-trough midrib crease: edges lift slightly relative to center vein
            crease = (abs(cx) ** 1.3) * 0.0055 * math.sin(t * math.pi)
            pt = center + side_dir * (cx * hw) + up_dir * (cz * hh + crease)
            v = bm.verts.new(pt)
            v[meta_layer] = Vector((1.0, 0.20 + 0.80 * t, 1.0 - abs(cx)))
            ring.append(v)
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    base_c = bm.verts.new(base_pt - axis_dir * 0.003)
    base_c[meta_layer] = Vector((1.0, 0.15, 1.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        bm.faces.new((base_c, rings[0][sn], rings[0][s]))

    tip_c = bm.verts.new(base_pt + axis_dir * (length * 1.04) + up_dir * (-0.009))
    tip_c[meta_layer] = Vector((1.0, 1.0, 1.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        bm.faces.new((rings[-1][s], rings[-1][sn], tip_c))


def build_head_leaves(ob, body_bvh):
    """Build two fresh green sunflower leaves sprouting from crown center."""
    hit = body_bvh.ray_cast(Vector((0.0, -0.285, 1.35)), Vector((0.0, 0.0, -1.0)), 1.0)
    if hit[0] is None:
        raise RuntimeError("crown raycast missed")
    crown_z = hit[0].z
    base_z = crown_z - EMBED
    stem_h = 0.044
    top_z = base_z + stem_h

    bm = bmesh.new()
    meta_layer = bm.verts.layers.float_vector.new("prop_meta")

    # Sturdy tapered stem embedded 4.5 mm into crown
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=True, segments=12,
        radius1=0.0105, radius2=0.0075, depth=stem_h,
        matrix=Matrix.Translation((0.0, -0.285, base_z + stem_h * 0.5)),
    )
    for v in ret["verts"]:
        tz = max(0.0, min(1.0, (v.co.z - base_z) / stem_h))
        v[meta_layer] = Vector((1.0, 0.05 + 0.15 * tz, 0.2))

    # Two opposing fresh sunflower leaves with slight charming asymmetry, staying |X| <= 0.088
    top_pt = Vector((0.0, -0.285, top_z - 0.004))
    leaf_specs = [
        # (yaw_deg, pitch_deg, length, width)
        (18.0, 27.0, 0.084, 0.056),    # +X leaf (slightly forward)
        (196.0, 33.0, 0.080, 0.052),   # -X leaf (slightly back & perkier)
    ]
    for yaw_deg, pitch_deg, length, width in leaf_specs:
        yaw = math.radians(yaw_deg)
        pitch = math.radians(pitch_deg)
        axis_dir = Vector((
            math.cos(yaw) * math.cos(pitch),
            math.sin(yaw) * math.cos(pitch),
            math.sin(pitch),
        )).normalized()
        side_dir = Vector((-math.sin(yaw), math.cos(yaw), 0.0)).normalized()
        up_dir = side_dir.cross(axis_dir).normalized()
        if up_dir.z < 0:
            up_dir = -up_dir
        _add_leaf(bm, top_pt, axis_dir, side_dir, up_dir, length, width, 0.014, meta_layer)

    max_x = max(abs(v.co.x) for v in bm.verts)
    if max_x > HEAD_LEAF_MAX_X:
        raise RuntimeError(f"HeadLeaves too wide for ear clearance: |X|max={max_x:.4f} > {HEAD_LEAF_MAX_X}")

    vert_meta = [tuple(v[meta_layer]) for v in bm.verts]
    prop = _finalize_prop_object("HeadLeaves", bm, ob)
    pc.assign_rigid_bone_weights(prop, "Head")
    print(f"@@LEAVES@@ crown_z={crown_z:.4f} base_z={base_z:.4f} top_z={top_z:.4f} "
          f"max|X|={max_x:.4f} verts={len(prop.data.vertices)}")
    return prop, vert_meta


# ---------------------------------------------------------------------------
# Color attributes (PartBase, PartMask, IslandMask, PropData)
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
            # Base color & roughness refined in shader via PropData
            tag = prop_meta_all[v0 - n_base_verts][0]
            if tag < 0.35:       # seeded inner ring
                base = (*L(COL_SEED_DARK)[:3], 0.68)
            elif tag < 0.65:     # front petals
                base = (*L(COL_PETAL_TIP)[:3], 0.50)
            elif tag < 0.88:     # back petals
                base = (*L(COL_PETAL_BACK_TIP)[:3], 0.52)
            else:                # head leaves & stem
                base = (*L(COL_LEAF_TIP)[:3], 0.48)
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


# ---------------------------------------------------------------------------
# Shader helpers & Lookdev Material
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


def _ellipsoid(nodes, links, pos, center, radii, edge_in=0.55, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def _band(nodes, links, sock, lo, hi, loc=(0, 0)):
    """Soft indicator mask ≈ 1 when sock in [lo, hi]."""
    up = _smooth(nodes, links, sock, lo - 0.04, lo + 0.04, 0.0, 1.0, loc)
    dn = _smooth(nodes, links, sock, hi - 0.04, hi + 0.04, 1.0, 0.0, (loc[0], loc[1] - 180))
    return pc.mul_math(nodes, links, up, dn, (loc[0] + 200, loc[1] - 80))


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
    sep_prop = sep(attr("PropData", (-1600, -40)), (-1380, -40))
    body = sep_isl.outputs["Red"]
    prop_tag = sep_prop.outputs["Red"]
    prop_t = sep_prop.outputs["Green"]
    prop_rib = sep_prop.outputs["Blue"]

    # Symmetrized object coordinates
    sxyz = nodes.new("ShaderNodeSeparateXYZ")
    sxyz.location = (-1600, -320)
    links.new(tc.outputs["Object"], sxyz.inputs["Vector"])
    ax = nodes.new("ShaderNodeMath")
    ax.operation = "ABSOLUTE"
    ax.location = (-1380, -280)
    links.new(sxyz.outputs["X"], ax.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1160, -280)
    links.new(ax.outputs["Value"], sym.inputs["X"])
    links.new(sxyz.outputs["Y"], sym.inputs["Y"])
    links.new(sxyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    col = attr_base.outputs["Color"]

    # 1) Body: sun-kissed warm golden-amber back/rump glow + soft sunlit cream belly
    back_warm = _ellipsoid(nodes, links, sym_v, (0.0, 0.16, 0.78), (0.34, 0.36, 0.24), 0.20, 1.0, 0.65, (-760, 760))
    back_warm = pc.mul_math(nodes, links, back_warm, body, (-120, 760))
    col = pc.mix_rgba(nodes, links, back_warm, col, L(COL_COAT_WARM), (120, 760))

    belly = _ellipsoid(nodes, links, sym_v, (0.0, 0.14, 0.22), (0.21, 0.44, 0.18), 0.45, 1.0, 1.0, (-760, 480))
    belly = pc.mul_math(nodes, links, belly, body, (-120, 480))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (360, 660))

    # Warm apricot-peach cheeks & pale cream-gold inner ears
    cheek = _ellipsoid(nodes, links, sym_v, (0.208, -0.445, 0.565), (0.088, 0.088, 0.072), 0.10, 1.0, 0.85, (-760, 200))
    cheek = pc.mul_math(nodes, links, cheek, body, (-120, 200))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (600, 620))
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (840, 580))

    # 2) Seeded inner ring (tag ~ 0.25): Voronoi roasted sunflower-seed pattern + bump
    seed_mask = _band(nodes, links, prop_tag, 0.18, 0.34, (-760, -160))
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 95.0
    vor.location = (-760, -520)
    links.new(tc.outputs["Object"], vor.inputs["Vector"])
    seed_hi = _smooth(nodes, links, vor.outputs["Distance"], 0.18, 0.62, 1.0, 0.0, (-520, -520))
    seed_col = pc.mix_rgba(nodes, links, seed_hi, L(COL_SEED_DARK), L(COL_SEED_LIGHT), (-260, -520))
    col = pc.mix_rgba(nodes, links, seed_mask, col, seed_col, (1120, 520))

    # 3) Front sunflower petals (tag ~ 0.50): warm marigold base -> bright sunlit yellow tip
    fp_mask = _band(nodes, links, prop_tag, 0.42, 0.60, (-760, -820))
    fp_grad = _smooth(nodes, links, prop_t, 0.05, 0.68, 0.0, 1.0, (-520, -820))
    fp_col = pc.mix_rgba(nodes, links, fp_grad, L(COL_PETAL_BASE), L(COL_PETAL_TIP), (-260, -820))
    col = pc.mix_rgba(nodes, links, fp_mask, col, fp_col, (1380, 480))

    # 4) Back sunflower petals (tag ~ 0.75): slightly deeper golden marigold for layered depth
    bp_mask = _band(nodes, links, prop_tag, 0.66, 0.84, (-760, -1120))
    bp_grad = _smooth(nodes, links, prop_t, 0.05, 0.72, 0.0, 1.0, (-520, -1120))
    bp_col = pc.mix_rgba(nodes, links, bp_grad, L(COL_PETAL_BACK_BASE), L(COL_PETAL_BACK_TIP), (-260, -1120))
    col = pc.mix_rgba(nodes, links, bp_mask, col, bp_col, (1640, 440))

    # 5) Head leaves & stem (tag ~ 1.0): fresh green base -> sunlit leaf green + midrib vein
    lf_mask = _smooth(nodes, links, prop_tag, 0.88, 0.96, 0.0, 1.0, (-760, -1420))
    lf_grad = _smooth(nodes, links, prop_t, 0.18, 0.85, 0.0, 1.0, (-520, -1420))
    lf_col = pc.mix_rgba(nodes, links, lf_grad, L(COL_LEAF_BASE), L(COL_LEAF_TIP), (-260, -1420))
    vein = _smooth(nodes, links, prop_rib, 0.72, 0.98, 0.0, 0.45, (-520, -1640))
    vein = pc.mul_math(nodes, links, vein, lf_grad, (-260, -1640))
    lf_col = pc.mix_rgba(nodes, links, vein, lf_col, L(COL_LEAF_VEIN), (0, -1420))
    col = pc.mix_rgba(nodes, links, lf_mask, col, lf_col, (1920, 400))

    links.new(col, bsdf.inputs["Base Color"])

    # Subtle micro-roughness variation on coat & seeded ring
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 32.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1500, -480)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.03
    rmap.inputs["To Max"].default_value = 0.03
    rmap.location = (1720, -480)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (1940, -480), clamp=False)
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (2180, -440)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmul, radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])

    # Subtle Voronoi bump on seeded inner ring only
    bump_h = pc.mul_math(nodes, links, seed_hi, seed_mask, (1940, -760))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.004
    bump.location = (2260, -760)
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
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

    mane_ob, mane_meta = build_sunflower_mane(ob, body_bvh, body_verts)
    leaves_ob, leaves_meta = build_head_leaves(ob, body_bvh)
    prop_objects = [mane_ob, leaves_ob]

    pc.pack_props_uv_atlas(ob, prop_objects)
    pc.join_props_and_normalize_weights(ob, prop_objects, limit=4)

    # Confirm joined vertex order matches [base, mane, leaves]
    prop_meta_all = mane_meta + leaves_meta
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
            bbox_filter=((-0.45, 0.45), (-0.55, 0.20), (0.15, 1.25)),
        )
        print("@@POKE@@" + json.dumps(rep))
        if not rep["pass"]:
            raise SystemExit("pose poke-through detected")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
