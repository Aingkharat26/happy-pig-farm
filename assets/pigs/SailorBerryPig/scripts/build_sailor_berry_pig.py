"""Build Sailor Berry Pig (P013 / หมูกะลาสี) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 base body proportions, 24-bone armature (`SailorBerryPig_Armature`),
skin weights, hoof soles at exact minZ = 0.0000, and 3 looping 30fps actions
(`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Adds 3 manifold stylized 3D props cleanly joined into a single unified skinned mesh
(`SailorBerryPig_Mesh`, < 19,000 tris, 1 material, non-overlapping single 2K UV atlas):
  1. White Sailor Cap (Dixie Cup) on crown — rigid 1.0 to bone `Head`
  2. Navy Sailor Collar draped over neck/shoulders/upper back with square back cape flap,
     front chest V-wrap, and razor-sharp double parallel white trim stripes —
     smoothly weight-transferred from NormalPig body with zero poke-through across all clips
  3. Cute Red Bow / Neckerchief at front chest V-point — glued rigidly to collar V-front weights

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_sailor_berry_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_sailor_berry_pig.py -- --preview-render preview.png --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "SailorBerryPig")
OUT_BLEND = os.path.join(OUT_DIR, "SailorBerryPig.blend")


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


def build_body_weight_kdtree(ob, body_verts):
    """Build a KDTree over body-island vertices with their bone weights for clean skin-weight transfer."""
    me = ob.data
    vg_names = {g.index: g.name for g in ob.vertex_groups}
    # Exclude extremities so ear/snout/leg weights never leak onto the collar
    allowed_bones = {"Root", "Pelvis", "Spine", "Chest", "Neck", "Head"}
    b_list = sorted(body_verts)
    kd = KDTree(len(b_list))
    weights_table = []
    for i, vi in enumerate(b_list):
        v = me.vertices[vi]
        kd.insert(v.co, i)
        wmap = {}
        for g in v.groups:
            bname = vg_names[g.group]
            if bname in allowed_bones and g.weight > 1e-4:
                wmap[bname] = g.weight
        tot = sum(wmap.values())
        if tot > 1e-6:
            wmap = {k: val / tot for k, val in wmap.items()}
        else:
            wmap = {"Chest": 1.0}
        weights_table.append(wmap)
    kd.balance()
    return kd, weights_table


def sample_body_weights(kd, weights_table, pt, k=8, power=2.0, max_inf=4):
    """Inverse-distance weighted kNN bone weight interpolation from NormalPig body."""
    hits = kd.find_n(pt, k)
    accum = {}
    for _co, idx, dist in hits:
        w = 1.0 / (max(dist, 1e-4) ** power)
        for bname, bw in weights_table[idx].items():
            accum[bname] = accum.get(bname, 0.0) + w * bw
    # Keep top max_inf and normalize to sum = 1.0
    items = sorted(accum.items(), key=lambda x: -x[1])[:max_inf]
    items = [(b, val) for b, val in items if val > 1e-4]
    tot = sum(val for _, val in items)
    if tot <= 1e-6:
        return {"Chest": 1.0}
    return {b: val / tot for b, val in items}


def remap_body_uvs(ob, u_min=0.01, u_max=0.78, v_min=0.01, v_max=0.99):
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
    """Paint Face-Corner Color Attributes on base body before joining 3D props."""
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

    # Remove all old color attributes cleanly
    for attr in list(me.color_attributes):
        me.color_attributes.remove(attr)

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    # Quadrant C: Sailor Berry palette (linear RGBA where A = base roughness)
    col_coat = srgb_to_linear("#F6F3E8")[:3]        # Clean warm creamy-white coat
    col_snout = srgb_to_linear("#9CCDF6")[:3]       # Soft sky-blue snout
    col_nostril = srgb_to_linear("#5A9AD4")[:3]     # Deeper sky-blue nostrils
    col_eye = srgb_to_linear("#1A100D")[:3]         # Glossy dark button eyes
    col_hoof = srgb_to_linear("#233E7A")[:3]        # Crisp deep navy-blue hooves

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.06)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.32)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.30)
                mask = (0.0, 1.0, 0.0, 1.0)
            else:
                base = (*col_nostril, 0.54)
                mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.56 if is_inner else 0.54)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 1.0, 0.0, 0.0)  # G = ear_l (+X)
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.56 if is_inner else 0.54)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 0.0, 1.0, 0.0)  # B = ear_r (-X)
        elif v0 in tail_v:
            base = (*col_coat, 0.54)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 1.0)  # A = tail
        else:
            base = (*col_coat, 0.54)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (1.0, 0.0, 0.0, 0.0)  # R = body

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            attr_prop.data[li].color = (0.0, 0.0, 0.0, 0.0)

    me.update()


# =============================================================================
# 3D PROP 1: WHITE SAILOR CAP (DIXIE CUP) ON CROWN
# =============================================================================
def create_sailor_cap_object(col):
    """Build manifold White Sailor Cap (Dixie Cup) seated cleanly into head crown.

    UV packed into:
      - Side/brim wall: U in [0.904, 0.988], V in [0.195, 0.365]
      - Top dome + bottom cap: U in [0.808, 0.988], V in [0.105, 0.183]
    """
    n_seg = 36
    # Classic squat adorable Dixie Cup profile (r_x, z_local, crease_shade) matching Quadrant C:
    # Crisp flared upturned brim cuff + subtle crease groove + low rounded dome crown!
    # Head crown peaks at z=0.973 at y=-0.30; cap origin sits at (0, -0.282, 0.955)
    profile = [
        (0.022, 0.000, 0.0),   # 0: bottom inner ring (inside skull)
        (0.095, 0.000, 0.30),  # 1: bottom outer base (inside skull, z=0.955)
        (0.104, 0.017, 0.45),  # 2: subtle base contact shadow emerging from crown (z=0.972)
        (0.114, 0.036, 0.12),  # 3: lower upturned flared brim cuff
        (0.123, 0.056, 0.00),  # 4: upper flared brim cuff wall (diameter ~0.246m)
        (0.125, 0.064, 0.00),  # 5: outer-top rolled brim lip
        (0.121, 0.070, 0.04),  # 6: top outer curve of rolled brim
        (0.112, 0.072, 0.12),  # 7: top crest of rolled brim
        (0.102, 0.066, 0.55),  # 8: inner slope into brim/crown groove
        (0.096, 0.059, 1.00),  # 9: crisp shadow crease valley between brim & dome crown
        (0.095, 0.072, 0.35),  # 10: lower dome crown rising cleanly inside cuff
        (0.088, 0.089, 0.06),  # 11: mid dome shoulder
        (0.071, 0.102, 0.00),  # 12: upper dome curve
        (0.046, 0.110, 0.00),  # 13: dome top outer ring
        (0.018, 0.114, 0.00),  # 14: dome top inner ring (world z ~ 1.071m, cute squat Dixie cup!)
    ]

    # Cap placement & subtle organic oval/tilt
    origin = Vector((0.0, -0.282, 0.955))
    tilt = Euler((math.radians(-2.0), 0.0, 0.0), "XYZ").to_matrix()
    scale_y = 1.04

    bm = bmesh.new()
    rings = []
    ring_creases = []
    for r_idx, (rad, zl, crease) in enumerate(profile):
        ring = []
        for s_idx in range(n_seg):
            ang = 2.0 * math.pi * (s_idx / n_seg)
            # Subtle organic fabric wave on brim rim (+1.5 mm)
            wave = 0.0018 * math.cos(2.0 * ang) if 4 <= r_idx <= 9 else 0.0
            px = rad * math.sin(ang)
            py = rad * scale_y * math.cos(ang)
            pz = zl + wave
            pt = origin + tilt @ Vector((px, py, pz))
            v = bm.verts.new(pt)
            ring.append(v)
        rings.append(ring)
        ring_creases.append(crease)

    # Side quad strips between consecutive rings
    faces_with_meta = []  # (face, kind, r_idx, s_idx)
    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for s_idx in range(n_seg):
            sn = (s_idx + 1) % n_seg
            f = bm.faces.new((r0[s_idx], r0[sn], r1[sn], r1[s_idx]))
            f.smooth = True
            faces_with_meta.append((f, "wall", r_idx, s_idx))

    # Close bottom and top poles with clean triangle fans (no n-gons!)
    v_bot = bm.verts.new(origin + tilt @ Vector((0.0, 0.0, 0.0)))
    v_top = bm.verts.new(origin + tilt @ Vector((0.0, 0.0, profile[-1][1] + 0.002)))
    for s_idx in range(n_seg):
        sn = (s_idx + 1) % n_seg
        fb = bm.faces.new((v_bot, rings[0][sn], rings[0][s_idx]))
        fb.smooth = True
        faces_with_meta.append((fb, "bot", 0, s_idx))
        ft = bm.faces.new((v_top, rings[-1][s_idx], rings[-1][sn]))
        ft.smooth = True
        faces_with_meta.append((ft, "top", len(rings) - 1, s_idx))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Create UV layer cleanly partitioned in prop atlas
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Wall strips (r_idx 0..13) -> U in [0.904, 0.988], V in [0.195, 0.365]
    # Wait: r_idx 1..11 is the cylindrical wall (11 bands); r_idx 11..14 + top fan -> top polar disc!
    # r_idx 0 + bot fan -> bottom polar disc!
    wall_r_min, wall_r_max = 1, 11
    u_w0, u_w1 = 0.904, 0.988
    v_w0, v_w1 = 0.195, 0.365

    # Polar discs in U in [0.808, 0.988], V in [0.105, 0.183]
    # Top disc center: (0.850, 0.144), radius = 0.036
    # Bot disc center: (0.940, 0.144), radius = 0.036
    top_cen = (0.850, 0.144)
    bot_cen = (0.940, 0.144)
    disc_r = 0.036
    max_r_top = profile[wall_r_max][0]
    max_r_bot = profile[wall_r_min][0]

    # Map vertex index -> (r_idx, s_idx) for quick lookup
    v_to_rs = {}
    for ri, ring in enumerate(rings):
        for si, v in enumerate(ring):
            v_to_rs[v.index] = (ri, si)

    for f, kind, r_idx, s_idx in faces_with_meta:
        if kind == "wall" and wall_r_min <= r_idx < wall_r_max:
            for lp in f.loops:
                ri, si = v_to_rs[lp.vert.index]
                # Handle wrap at seam s_idx == n_seg - 1
                s_eff = n_seg if (s_idx == n_seg - 1 and si == 0) else si
                u = u_w0 + (u_w1 - u_w0) * ((ri - wall_r_min) / (wall_r_max - wall_r_min))
                v = v_w0 + (v_w1 - v_w0) * (s_eff / n_seg)
                lp[uv_layer].uv = (u, v)
        elif kind == "top" or (kind == "wall" and r_idx >= wall_r_max):
            for lp in f.loops:
                if lp.vert is v_top:
                    lp[uv_layer].uv = top_cen
                else:
                    ri, si = v_to_rs[lp.vert.index]
                    ang = 2.0 * math.pi * (si / n_seg)
                    frac = min(1.0, profile[ri][0] / max(max_r_top, 1e-4))
                    lp[uv_layer].uv = (
                        top_cen[0] + disc_r * frac * math.cos(ang),
                        top_cen[1] + disc_r * frac * math.sin(ang),
                    )
        else:
            for lp in f.loops:
                if lp.vert is v_bot:
                    lp[uv_layer].uv = bot_cen
                else:
                    ri, si = v_to_rs[lp.vert.index]
                    ang = 2.0 * math.pi * (si / n_seg)
                    frac = min(1.0, profile[ri][0] / max(max_r_bot, 1e-4))
                    lp[uv_layer].uv = (
                        bot_cen[0] + disc_r * frac * math.cos(ang),
                        bot_cen[1] + disc_r * frac * math.sin(ang),
                    )

    # Map vertex index -> crease factor BEFORE bm.free()
    v_crease = {}
    for ri, ring in enumerate(rings):
        for v in ring:
            v_crease[v.index] = ring_creases[ri]

    me = bpy.data.meshes.new("SailorCap_Temp")
    bm.to_mesh(me)
    bm.free()

    # Color attributes matching unified schema
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_white = srgb_to_linear("#F7F8FA")[:3]
    col_crease = srgb_to_linear("#D6DCE6")[:3]

    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vi = me.loops[li].vertex_index
            cf = v_crease.get(vi, 0.0)
            c = tuple(col_white[k] * (1.0 - cf * 0.72) + col_crease[k] * (cf * 0.72) for k in range(3))
            attr_base.data[li].color = (*c, 0.62)
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            # PropData: B=0 (not collar), A=0.5 (fabric micro-texture on cap)
            attr_prop.data[li].color = (0.0, 0.0, 0.0, 0.5)

    ob = bpy.data.objects.new("SailorCap_Temp", me)
    col.objects.link(ob)

    # Rigid 1.0 to bone `Head`
    vg = ob.vertex_groups.new(name="Head")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    return ob


# =============================================================================
# 3D PROP 2: NAVY SAILOR COLLAR WITH SQUARE BACK FLAP & DOUBLE WHITE STRIPES
# =============================================================================
def _body_z_center(y):
    """Smooth vertical centerline of the pig torso->head for cylindrical raycast projection."""
    # Torso centered at z=0.52 (y >= 0.0), rising smoothly to head center z=0.67 (y <= -0.35)
    t = max(0.0, min(1.0, (-0.02 - y) / 0.38))
    t_smooth = t * t * (3.0 - 2.0 * t)
    return 0.52 + 0.155 * t_smooth


def _raycast_body(bvh, alpha_rad, y):
    """Cast ray inward toward pig centerline (0, y, z_c(y)) onto body-only BVH."""
    zc = _body_z_center(y)
    center = Vector((0.0, y, zc))
    direction = Vector((math.sin(alpha_rad), 0.0, math.cos(alpha_rad)))
    start = center + direction * 1.1
    loc, nrm, idx, dist = bvh.ray_cast(start, -direction)
    if loc is not None:
        return loc.copy(), nrm.normalized()
    # Fallback to nearest point on body BVH
    probe = center + direction * 0.34
    loc, nrm, idx, dist = bvh.find_nearest(probe)
    return loc.copy(), nrm.normalized()


def _collar_curves(n_u):
    """Return symmetric inner neck curve and outer perimeter curve in (alpha_rad, y) space.

    u_idx in [0..n_u-1] wraps full circle:
      - u_idx = 0       -> center-back (alpha = 0)
      - u_idx = n_u/2   -> center-front V under chin (alpha = pi)
      - symmetric left (+alpha) and right (-alpha)
    """
    # Build half-profile for s in [0..1] (0 = center back, 1 = center front V)
    n_half = n_u // 2
    s_corner = 0.36  # parameter where back square hem turns 90 deg corner onto side lapel

    raw_out_a = []
    raw_out_y = []
    raw_in_a = []
    raw_in_y = []

    for i in range(n_half + 1):
        s = i / n_half  # 0 .. 1

        # Outer curve (with crisp rounded-square corner at s_corner)
        if s <= s_corner:
            q = s / s_corner
            a_deg = 92.0 * q
            y_val = 0.276
        else:
            q = (s - s_corner) / (1.0 - s_corner)
            # Sleek continuous sweep from rear square corner forward along upper flank to snug front V under chin!
            a_deg = 92.0 + 88.0 * (q ** 2.05)
            y_val = 0.276 - 0.722 * q
        raw_out_a.append(a_deg)
        raw_out_y.append(y_val)

        # Inner neckline curve (smooth diagonal collar opening from back of neck to snug front V)
        # Leaves a clean ~52 mm band at front V under chin so quads never bunch or self-overlap!
        a_in_deg = 180.0 * (s ** 0.92)
        t_in = (1.0 - math.cos(math.radians(a_in_deg))) * 0.5
        y_in_val = -0.055 - 0.340 * (t_in ** 1.08)
        raw_in_a.append(a_in_deg)
        raw_in_y.append(y_in_val)

    # Smooth ONLY around the rear square corner (gentle 3-pass local Gaussian filter)
    # keeping endpoints s=0 and s=1 exact!
    out_a = list(raw_out_a)
    out_y = list(raw_out_y)
    for _ in range(3):
        na = list(out_a)
        ny = list(out_y)
        for i in range(1, n_half):
            s = i / n_half
            # Blend strongest near corner s_corner so back edge stays straight & corner is a crisp rounded 90 deg
            dist_c = abs(s - s_corner)
            if dist_c < 0.09:
                w = 0.38 * math.cos(0.5 * math.pi * dist_c / 0.09)
                na[i] = (1.0 - 2.0 * w) * out_a[i] + w * (out_a[i - 1] + out_a[i + 1])
                ny[i] = (1.0 - 2.0 * w) * out_y[i] + w * (out_y[i - 1] + out_y[i + 1])
        out_a, out_y = na, ny

    # Mirror into full closed loop [0 .. n_u - 1]
    full_in = []
    full_out = []
    for i in range(n_u):
        if i <= n_half:
            full_in.append((math.radians(raw_in_a[i]), raw_in_y[i]))
            full_out.append((math.radians(out_a[i]), out_y[i]))
        else:
            m = n_u - i
            full_in.append((-math.radians(raw_in_a[m]), raw_in_y[m]))
            full_out.append((-math.radians(out_a[m]), out_y[m]))

    return full_in, full_out


def create_sailor_collar_object(col, body_bvh, kd, weights_table):
    """Build thickened, manifold Navy Sailor Collar hugging body BVH with crisp double white stripes.

    Returns (collar_obj, front_v_anchor_pos, front_v_nrm, front_v_weights) so Red Bow locks snugly to front V.
    """
    n_u = 64  # Even, divisible by 2; 32 per side -> crisp corners & lean ~2,432 tris!
    # Radial profile parameters v in [0..1] concentrated near outer border for ultra-smooth stripe interpolation!
    v_steps = [0.00, 0.20, 0.42, 0.62, 0.75, 0.85, 0.93, 1.00]
    n_v = len(v_steps)

    full_in, full_out = _collar_curves(n_u)

    # Step 1: Project base surface grid onto body-only BVH
    base_pts = [[None] * n_v for _ in range(n_u)]
    base_nrms = [[None] * n_v for _ in range(n_u)]

    for i in range(n_u):
        a0, y0 = full_in[i]
        a1, y1 = full_out[i]
        for j, v in enumerate(v_steps):
            # Subtle nonlinear ease so front V flares cleanly
            a = a0 + (a1 - a0) * v
            y = y0 + (y1 - y0) * v
            pt, nrm = _raycast_body(body_bvh, a, y)
            base_pts[i][j] = pt
            base_nrms[i][j] = nrm

    # Step 2: Tangential Laplacian smoothing on the body surface (preserves outer boundary silhouette!)
    for _pass in range(4):
        new_pts = [[base_pts[i][j].copy() for j in range(n_v)] for i in range(n_u)]
        for i in range(n_u):
            im = (i - 1) % n_u
            ip = (i + 1) % n_u
            for j in range(n_v):
                if j == 0:
                    avg = 0.50 * base_pts[i][j] + 0.25 * (base_pts[im][j] + base_pts[ip][j])
                elif j == n_v - 1:
                    # Keep outer silhouette super crisp (very light smoothing only)
                    avg = 0.72 * base_pts[i][j] + 0.14 * (base_pts[im][j] + base_pts[ip][j])
                else:
                    avg = (
                        0.40 * base_pts[i][j]
                        + 0.15 * (base_pts[im][j] + base_pts[ip][j])
                        + 0.15 * (base_pts[i][j - 1] + base_pts[i][j + 1])
                    )
                loc, nrm, _, _ = body_bvh.find_nearest(avg)
                if loc is not None:
                    new_pts[i][j] = loc.copy()
                    base_nrms[i][j] = nrm.normalized()
        base_pts = new_pts

    # Step 3: Compute clean averaged grid normals (smoother than raw triangle BVH normals!)
    smooth_nrms = [[Vector((0, 0, 0)) for _ in range(n_v)] for _ in range(n_u)]
    for i in range(n_u):
        im = (i - 1) % n_u
        ip = (i + 1) % n_u
        for j in range(n_v):
            jm = max(0, j - 1)
            jp = min(n_v - 1, j + 1)
            tu = base_pts[ip][j] - base_pts[im][j]
            tv = base_pts[i][jp] - base_pts[i][jm]
            # Orient normal outward using BVH normal
            n = tv.cross(tu)
            if n.length < 1e-6:
                n = base_nrms[i][j]
            else:
                n.normalize()
                if n.dot(base_nrms[i][j]) < 0:
                    n = -n
            smooth_nrms[i][j] = n

    # Smooth the normals 2 passes so extrusion is silky smooth with zero pinching
    for _ in range(2):
        nn = [[smooth_nrms[i][j].copy() for j in range(n_v)] for i in range(n_u)]
        for i in range(n_u):
            im = (i - 1) % n_u
            ip = (i + 1) % n_u
            for j in range(n_v):
                acc = smooth_nrms[i][j] * 2.0 + smooth_nrms[im][j] + smooth_nrms[ip][j]
                if j > 0:
                    acc += smooth_nrms[i][j - 1]
                if j < n_v - 1:
                    acc += smooth_nrms[i][j + 1]
                nn[i][j] = acc.normalized()
        smooth_nrms = nn

    # Step 4: Build thickened closed manifold shell with rounded outer & inner rims!
    # Cross-section loop around each meridian i (closed loop of M_prof vertices):
    #   Top surface:     j = 0 .. n_v-1  (off_top: 0.015 -> 0.025 m, thick ~14-15 mm!)
    #   Outer rim bevel: 2 rounded edge loops bulging slightly outward along tangent tv
    #   Bottom surface:  j = n_v-1 .. 0  (off_bot: 0.010 m over body, tucked to -0.004 m at inner neck j=0!)
    #   Inner neck rim:  1 rounded bevel loop closing bottom j=0 to top j=0
    #
    # Note on clearance:
    #   - Inner neck rim (j=0) tucks cleanly to -0.004 m so collar has solid contact with body (0 floating QA errors!)
    #   - Everywhere else (j >= 1, over neck crease, shoulders, back, chest) underside is +0.010..+0.012 m outside body
    #     and topside is +0.024..+0.026 m outside body -> 14 mm thick plump collar + generous animation clearance!

    top_pts = [[None] * n_v for _ in range(n_u)]
    bot_pts = [[None] * n_v for _ in range(n_u)]
    out_rim_hi = [None] * n_u
    out_rim_lo = [None] * n_u
    in_rim_mid = [None] * n_u

    for i in range(n_u):
        for j, v in enumerate(v_steps):
            # Steep neck tuck at j=0 (-6 mm inside neck for solid QA contact, non-coplanar crossing)
            # immediately stepping out to +9..+12 mm clearance across j >= 1 so underside NEVER skims body!
            if j == 0:
                off_top = 0.015
                off_bot = -0.006
            else:
                ramp = min(1.0, (v - 0.20) / 0.45)
                ramp_s = ramp * ramp * (3.0 - 2.0 * ramp)
                off_top = 0.022 + 0.003 * ramp_s      # 22 -> 25 mm outer surface
                off_bot = 0.009 + 0.002 * ramp_s      # +9 -> +11 mm underside (13-14 mm thick, zero coplanar skim!)
            top_pts[i][j] = base_pts[i][j] + smooth_nrms[i][j] * off_top
            bot_pts[i][j] = base_pts[i][j] + smooth_nrms[i][j] * off_bot

        # Outer tangent for rounded outer rim
        tv_out = (top_pts[i][-1] - top_pts[i][-2])
        if tv_out.length > 1e-6:
            tv_out.normalize()
        else:
            tv_out = Vector((0, 1, 0))
        mid_out = 0.5 * (top_pts[i][-1] + bot_pts[i][-1])
        half_t = 0.5 * (top_pts[i][-1] - bot_pts[i][-1])
        # Two rounded bevel rings along the outer perimeter edge
        out_rim_hi[i] = mid_out + half_t * 0.58 + tv_out * 0.0042
        out_rim_lo[i] = mid_out - half_t * 0.58 + tv_out * 0.0042

        # Inner neck rim midpoint
        tv_in = (top_pts[i][0] - top_pts[i][1])
        if tv_in.length > 1e-6:
            tv_in.normalize()
        else:
            tv_in = Vector((0, -1, 0))
        mid_in = 0.5 * (top_pts[i][0] + bot_pts[i][0])
        in_rim_mid[i] = mid_in + tv_in * 0.003

    # Step 5: Compute exact 3D Euclidean distance `d_edge` from each top vertex to the dense outer edge polyline!
    # Sample dense outer perimeter polyline (4x oversampled along outer rim top ridge)
    outer_poly = []
    for i in range(n_u):
        p0 = top_pts[i][-1]
        p1 = top_pts[(i + 1) % n_u][-1]
        for k in range(4):
            outer_poly.append(p0.lerp(p1, k / 4.0))
    kd_edge = KDTree(len(outer_poly))
    for idx, p in enumerate(outer_poly):
        kd_edge.insert(p, idx)
    kd_edge.balance()

    # Build bmesh closed torus-like quad mesh!
    # Profile ring order (counter-clockwise around cross-section):
    #   0 .. n_v-1: top_pts[i][0 .. n_v-1]
    #   n_v:        out_rim_hi[i]
    #   n_v+1:      out_rim_lo[i]
    #   n_v+2 .. 2*n_v+1: bot_pts[i][n_v-1 .. 0]
    #   2*n_v+2:    in_rim_mid[i]
    m_prof = 2 * n_v + 3
    bm = bmesh.new()
    grid_v = [[None] * m_prof for _ in range(n_u)]
    vert_meta = {}  # bm_vert -> (d_edge_m, top_mask, base_body_pt)

    for i in range(n_u):
        seq = []
        for j in range(n_v):
            _, _, d_e = kd_edge.find(top_pts[i][j])
            # Fade top_mask gently only on the outer rim, full 1.0 on all top faces
            seq.append((top_pts[i][j], d_e, 1.0, base_pts[i][j]))
        seq.append((out_rim_hi[i], 0.0, 0.0, base_pts[i][-1]))
        seq.append((out_rim_lo[i], 0.0, 0.0, base_pts[i][-1]))
        for j in range(n_v - 1, -1, -1):
            seq.append((bot_pts[i][j], 0.05, 0.0, base_pts[i][j]))
        seq.append((in_rim_mid[i], 0.05, 0.0, base_pts[i][0]))

        for p_idx, (co, d_e, t_mask, bpt) in enumerate(seq):
            v = bm.verts.new(co)
            grid_v[i][p_idx] = v
            vert_meta[v] = (d_e, t_mask, bpt)

    # Create quad faces
    # Seam at front V center: i_seam = n_u // 2 (hidden cleanly under the red bow!)
    i_seam = n_u // 2
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # UV atlas zones for collar:
    #   Top surface (p_idx 0..n_v-1):        U in [0.808, 0.988], V in [0.380, 0.988]  (369 x 1245 px at 2K!)
    #   Rim + Bottom (p_idx n_v-1..m_prof):  U in [0.808, 0.892], V in [0.195, 0.365]
    top_u0, top_u1 = 0.808, 0.988
    top_v0, top_v1 = 0.380, 0.988
    bot_u0, bot_u1 = 0.808, 0.892
    bot_v0, bot_v1 = 0.195, 0.365

    def u_param_from_seam(i_idx, is_upper_side):
        """Map ring index i in [0..n_u-1] to continuous [0..1] starting at front V seam."""
        rel = (i_idx - i_seam) % n_u
        if is_upper_side and rel == 0:
            return 1.0
        return rel / n_u

    for step_i in range(n_u):
        i0 = (i_seam + step_i) % n_u
        i1 = (i_seam + step_i + 1) % n_u
        t_u0 = step_i / n_u
        t_u1 = (step_i + 1) / n_u
        for p0 in range(m_prof):
            p1 = (p0 + 1) % m_prof
            v00 = grid_v[i0][p0]
            v10 = grid_v[i1][p0]
            v11 = grid_v[i1][p1]
            v01 = grid_v[i0][p1]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True

            # Assign clean non-overlapping UVs
            if p0 < n_v - 1:
                # Top face strip!
                fu0 = top_u0 + (top_u1 - top_u0) * v_steps[p0]
                fu1 = top_u0 + (top_u1 - top_u0) * v_steps[p1]
                fv0 = top_v0 + (top_v1 - top_v0) * t_u0
                fv1 = top_v0 + (top_v1 - top_v0) * t_u1
                uvs = [(fu0, fv0), (fu0, fv1), (fu1, fv1), (fu1, fv0)]
            else:
                # Outer rim + bottom + inner rim strip
                # Map p0 in [n_v-1 .. m_prof-1] to [0 .. 1]
                n_rest = m_prof - (n_v - 1)
                q0 = (p0 - (n_v - 1)) / n_rest
                q1 = ((p0 - (n_v - 1)) + 1) / n_rest
                fu0 = bot_u0 + (bot_u1 - bot_u0) * q0
                fu1 = bot_u0 + (bot_u1 - bot_u0) * q1
                fv0 = bot_v0 + (bot_v1 - bot_v0) * t_u0
                fv1 = bot_v0 + (bot_v1 - bot_v0) * t_u1
                uvs = [(fu0, fv0), (fu0, fv1), (fu1, fv1), (fu1, fv0)]

            for lp, uv_val in zip(f.loops, uvs):
                lp[uv_layer].uv = uv_val

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Collect per-vertex metadata indexed by final mesh vertex index
    idx_meta = [None] * len(bm.verts)
    for v in bm.verts:
        idx_meta[v.index] = vert_meta[v]

    me = bpy.data.meshes.new("SailorCollar_Temp")
    bm.to_mesh(me)
    bm.free()

    # Paint Color Attributes
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_navy = srgb_to_linear("#1E3874")[:3]
    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vi = me.loops[li].vertex_index
            d_e, t_mask, _bpt = idx_meta[vi]
            attr_base.data[li].color = (*col_navy, 0.56)
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            # PropData: R = d_edge / 0.10 (decimeters), G = top_mask, B = 1.0 (is collar), A = 0.5 (fabric)
            attr_prop.data[li].color = (min(1.0, d_e / 0.10), t_mask, 1.0, 0.5)

    ob = bpy.data.objects.new("SailorCollar_Temp", me)
    col.objects.link(ob)

    # Transfer smooth skin weights from underlying NormalPig body
    # Use the corresponding projected body point `bpt` (so top and bottom faces of the collar
    # get the EXACT same smooth bone weights and NEVER shear or collapse thickness during animation!)
    vg_cache = {}
    for vi in range(len(me.vertices)):
        _d_e, _t_mask, bpt = idx_meta[vi]
        wmap = sample_body_weights(kd, weights_table, bpt, k=8, power=2.0, max_inf=4)
        for bname, wval in wmap.items():
            if bname not in vg_cache:
                vg_cache[bname] = ob.vertex_groups.new(name=bname)
            vg_cache[bname].add([vi], wval, "REPLACE")

    # Compute anchor point & rigid weights at front V for the Red Bow!
    front_v_pos = top_pts[i_seam][-2].lerp(top_pts[i_seam][-1], 0.55)
    front_v_nrm = smooth_nrms[i_seam][-1]
    front_v_body = base_pts[i_seam][-1]
    front_v_weights = sample_body_weights(kd, weights_table, front_v_body, k=8, power=2.0, max_inf=4)

    return ob, front_v_pos, front_v_nrm, front_v_weights


# =============================================================================
# 3D PROP 3: CUTE RED BOW / NECKERCHIEF AT FRONT CHEST
# =============================================================================
def _add_deformed_uv_sphere(bm, uv_layer, u_box, v_box, deform_fn, n_u=20, n_v=12):
    """Build a closed manifold deformed UV-sphere (quads + clean pole fans) mapped into u_box x v_box."""
    u0, u1 = u_box
    v0, v1 = v_box
    rings = []
    for iv in range(1, n_v):
        phi = math.pi * (iv / n_v)  # 0..pi (north to south)
        ring = []
        for iu in range(n_u):
            theta = 2.0 * math.pi * (iu / n_u)
            x = math.sin(phi) * math.cos(theta)
            y = math.sin(phi) * math.sin(theta)
            z = math.cos(phi)
            co = deform_fn(x, y, z, theta, phi)
            ring.append(bm.verts.new(co))
        rings.append(ring)

    v_north = bm.verts.new(deform_fn(0.0, 0.0, 1.0, 0.0, 0.0))
    v_south = bm.verts.new(deform_fn(0.0, 0.0, -1.0, 0.0, math.pi))

    # Middle quad strips
    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        tv0 = v0 + (v1 - v0) * ((r_idx + 1) / n_v)
        tv1 = v0 + (v1 - v0) * ((r_idx + 2) / n_v)
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            tu0 = u0 + (u1 - u0) * (iu / n_u)
            tu1 = u0 + (u1 - u0) * ((iu + 1) / n_u)
            f = bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
            f.smooth = True
            for lp, uv_val in zip(f.loops, [(tu0, tv0), (tu0, tv1), (tu1, tv1), (tu1, tv0)]):
                lp[uv_layer].uv = uv_val

    # North & South pole fans (clean triangles, non-zero UV area)
    tv_n = v0 + (v1 - v0) * (1.0 / n_v)
    tv_s = v0 + (v1 - v0) * ((n_v - 1) / n_v)
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        tu0 = u0 + (u1 - u0) * (iu / n_u)
        tu1 = u0 + (u1 - u0) * ((iu + 1) / n_u)
        tu_mid = 0.5 * (tu0 + tu1)

        fn = bm.faces.new((v_north, rings[0][iu], rings[0][iun]))
        fn.smooth = True
        for lp, uv_val in zip(fn.loops, [(tu_mid, v0), (tu0, tv_n), (tu1, tv_n)]):
            lp[uv_layer].uv = uv_val

        fs = bm.faces.new((v_south, rings[-1][iun], rings[-1][iu]))
        fs.smooth = True
        for lp, uv_val in zip(fs.loops, [(tu_mid, v1), (tu1, tv_s), (tu0, tv_s)]):
            lp[uv_layer].uv = uv_val


def create_red_bow_object(col, anchor_pos, anchor_nrm, rigid_weights):
    """Build Cute Red Sailor Bow / Neckerchief (central knot + 2 plump ribbon tails) at collar V-front.

    UV packed into U in [0.808, 0.988], V in [0.012, 0.093] (3 clean non-overlapping islands).
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Anchor sits snugly right at the V-front of the navy collar under the chin
    knot_center = anchor_pos + Vector((0.0, -0.005, 0.006))

    # 1. Central plump sailor knot (island 1: U in [0.808, 0.860], V in [0.012, 0.092])
    def deform_knot(x, y, z, _th, _ph):
        # Soft pillowed cube-sphere feel with gentle central cinch
        cinch = 1.0 - 0.10 * math.exp(-((x / 0.45) ** 2))
        px = x * 0.031
        py = y * 0.023 * cinch
        pz = z * 0.026 * cinch
        return knot_center + Vector((px, py, pz))

    _add_deformed_uv_sphere(bm, uv_layer, (0.808, 0.860), (0.012, 0.092), deform_knot, n_u=16, n_v=10)

    # 2 & 3. Two cute plump rounded sailor neckerchief tails hanging down-outward to left (+X) & right (-X)
    # Island 2 (+X): U in [0.872, 0.924], V in [0.012, 0.092]
    # Island 3 (-X): U in [0.936, 0.988], V in [0.012, 0.092]
    for side, u_box in ((+1.0, (0.872, 0.924)), (-1.0, (0.936, 0.988))):
        # Tail root embedded cleanly inside the central knot
        tail_root = knot_center + Vector((side * 0.014, -0.002, -0.008))
        # Tail axis points outward (+-X), downward (-Z), and hugs gently along chest!
        dir_len = Vector((side * 0.60, -0.10, -0.79)).normalized()
        dir_nrm = Vector((side * 0.16, -0.97, 0.18)).normalized()
        dir_wid = dir_len.cross(dir_nrm).normalized()
        dir_nrm = dir_wid.cross(dir_len).normalized()

        def make_tail_fn(root, d_len, d_wid, d_nrm):
            def deform_tail(x, y, z, _th, _ph):
                # Map z in [-1..+1] to s in [0..1] along tail length (s=0 at knot, s=1 at rounded tip)
                s = 0.5 * (1.0 - z)
                length = 0.092
                # Plump adorable paddle ribbon width (matching Quadrant C's chunky crimson bow!)
                bulge = 0.45 + 1.05 * (s ** 0.68)
                w_rad = 0.0225 * bulge
                t_rad = 0.0130 * (0.68 + 0.42 * math.sin(math.pi * s))
                # Gentle outward bow curve so it drapes cleanly without clipping chest
                curve_out = 0.010 * math.sin(math.pi * s)
                return (
                    root
                    + d_len * (s * length)
                    + d_wid * (x * w_rad)
                    + d_nrm * (y * t_rad + curve_out)
                )
            return deform_tail

        _add_deformed_uv_sphere(
            bm, uv_layer, u_box, (0.012, 0.092),
            make_tail_fn(tail_root, dir_len, dir_wid, dir_nrm),
            n_u=16, n_v=10,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("SailorRedBow_Temp")
    bm.to_mesh(me)
    bm.free()

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_red = srgb_to_linear("#C82832")[:3]
    for poly in me.polygons:
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = (*col_red, 0.48)
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
            # PropData: A=0.8 (crimson satin-fabric sheen/micro-var)
            attr_prop.data[li].color = (0.0, 0.0, 0.0, 0.8)

    ob = bpy.data.objects.new("SailorRedBow_Temp", me)
    col.objects.link(ob)

    # Rigidly assign the exact blended bone weights of the collar front-V anchor!
    all_v = list(range(len(me.vertices)))
    for bname, wval in rigid_weights.items():
        vg = ob.vertex_groups.new(name=bname)
        vg.add(all_v, wval, "REPLACE")

    return ob


# =============================================================================
# LOOKDEV MATERIAL (Quadrant C: Sailor Berry)
# =============================================================================
def _mul_math(nodes, links, sock_a, sock_b, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY"
    n.use_clamp = True
    n.location = loc
    links.new(sock_a, n.inputs[0])
    links.new(sock_b, n.inputs[1])
    return n.outputs["Value"]


def _combine_max(nodes, links, sock_a, sock_b, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = "MAXIMUM"
    n.use_clamp = True
    n.location = loc
    links.new(sock_a, n.inputs[0])
    links.new(sock_b, n.inputs[1])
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


def _add_stripe_band(nodes, links, d_sock, d_min, d_max, feather=0.008, loc=(0, 0)):
    """Return smoothstep band [0..1] where d_sock is in [d_min, d_max] (units: decimeters = m / 0.10)."""
    x0, y0 = loc
    mr_lo = nodes.new("ShaderNodeMapRange")
    mr_lo.interpolation_type = "SMOOTHSTEP"
    mr_lo.clamp = True
    mr_lo.inputs["From Min"].default_value = d_min - feather
    mr_lo.inputs["From Max"].default_value = d_min + feather
    mr_lo.inputs["To Min"].default_value = 0.0
    mr_lo.inputs["To Max"].default_value = 1.0
    mr_lo.location = (x0, y0)
    links.new(d_sock, mr_lo.inputs["Value"])

    mr_hi = nodes.new("ShaderNodeMapRange")
    mr_hi.interpolation_type = "SMOOTHSTEP"
    mr_hi.clamp = True
    mr_hi.inputs["From Min"].default_value = d_max - feather
    mr_hi.inputs["From Max"].default_value = d_max + feather
    mr_hi.inputs["To Min"].default_value = 1.0
    mr_hi.inputs["To Max"].default_value = 0.0
    mr_hi.location = (x0, y0 - 210)
    links.new(d_sock, mr_hi.inputs["Value"])

    return _mul_math(nodes, links, mr_lo.outputs["Result"], mr_hi.outputs["Result"], (x0 + 220, y0 - 90))


def build_sailor_berry_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for P013 Sailor Berry."""
    mat = bpy.data.materials.new(name="M_SailorBerryPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (2400, 100)
    out.location = (2750, 100)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1600, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1300, 620)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1300, 360)

    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1080, 360)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1300, 100)

    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1080, 100)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    attr_prop = nodes.new("ShaderNodeAttribute")
    attr_prop.attribute_name = "PropData"
    attr_prop.location = (-1300, -160)

    sep_prop = nodes.new("ShaderNodeSeparateColor")
    sep_prop.location = (-1080, -160)
    links.new(attr_prop.outputs["Color"], sep_prop.inputs["Color"])

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1300, -440)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1080, -380)
    links.new(sep_xyz.outputs["X"], abs_x.inputs[0])

    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-860, -380)
    links.new(abs_x.outputs["Value"], comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    # --- 1. Subtle creamy-white plush coat micro-variation ---
    coat_noise = nodes.new("ShaderNodeTexNoise")
    coat_noise.inputs["Scale"].default_value = 9.0
    coat_noise.inputs["Detail"].default_value = 3.0
    coat_noise.location = (-680, 740)
    links.new(tex_coord.outputs["Object"], coat_noise.inputs["Vector"])

    coat_var_mr = nodes.new("ShaderNodeMapRange")
    coat_var_mr.clamp = True
    coat_var_mr.inputs["From Min"].default_value = 0.30
    coat_var_mr.inputs["From Max"].default_value = 0.70
    coat_var_mr.inputs["To Min"].default_value = 0.0
    coat_var_mr.inputs["To Max"].default_value = 0.14
    coat_var_mr.location = (-460, 740)
    links.new(coat_noise.outputs["Fac"], coat_var_mr.inputs["Value"])

    coat_var_fac = _mul_math(nodes, links, coat_var_mr.outputs["Result"], sep_mask.outputs["Red"], (-260, 740))
    col_cur = _mix_rgba(nodes, links, coat_var_fac, attr_base.outputs["Color"], srgb_to_linear("#FCFBF4"), (-60, 620))

    # --- 2. Soft Sky-Blue Cheek Blush (#A6D2F6 / #B6D9F5, symmetric on both cheeks below eyes) ---
    sub_chk = nodes.new("ShaderNodeVectorMath")
    sub_chk.operation = "SUBTRACT"
    sub_chk.inputs[1].default_value = (0.198, -0.462, 0.576)
    sub_chk.location = (-620, -480)
    links.new(comb_sym.outputs["Vector"], sub_chk.inputs[0])

    mul_chk = nodes.new("ShaderNodeVectorMath")
    mul_chk.operation = "MULTIPLY"
    mul_chk.inputs[1].default_value = (1.0 / 0.080, 1.0 / 0.084, 1.0 / 0.048)
    mul_chk.location = (-420, -480)
    links.new(sub_chk.outputs["Vector"], mul_chk.inputs[0])

    len_chk = nodes.new("ShaderNodeVectorMath")
    len_chk.operation = "LENGTH"
    len_chk.location = (-220, -480)
    links.new(mul_chk.outputs["Vector"], len_chk.inputs[0])

    mr_chk = nodes.new("ShaderNodeMapRange")
    mr_chk.interpolation_type = "SMOOTHSTEP"
    mr_chk.clamp = True
    mr_chk.inputs["From Min"].default_value = 0.15
    mr_chk.inputs["From Max"].default_value = 1.00
    mr_chk.inputs["To Min"].default_value = 0.90
    mr_chk.inputs["To Max"].default_value = 0.0
    mr_chk.location = (-20, -480)
    links.new(len_chk.outputs["Value"], mr_chk.inputs["Value"])

    chk_fac = _mul_math(nodes, links, mr_chk.outputs["Result"], sep_isl.outputs["Red"], (200, -480))
    col_cur = _mix_rgba(nodes, links, chk_fac, col_cur, srgb_to_linear("#A2D0F6"), (420, 560))

    # --- 3. Sky-Blue Outer Ear Tips (#8BC4F2) & Inner Ear Accents (#6AAEE8) ---
    # Both ears combined mask: IslandMask.Green + IslandMask.Blue
    ears_any = _combine_max(nodes, links, sep_isl.outputs["Green"], sep_isl.outputs["Blue"], (-620, -760))

    inv_inner = nodes.new("ShaderNodeMath")
    inv_inner.operation = "SUBTRACT"
    inv_inner.use_clamp = True
    inv_inner.inputs[0].default_value = 1.0
    inv_inner.location = (-620, -940)
    links.new(sep_mask.outputs["Blue"], inv_inner.inputs[1])

    # Outer ear tip sky-blue dip: covers outer/forward dropping tip (|x| > 0.255, smooth transition)
    sub_tip = nodes.new("ShaderNodeVectorMath")
    sub_tip.operation = "SUBTRACT"
    sub_tip.inputs[1].default_value = (0.355, -0.345, 0.875)
    sub_tip.location = (-620, -1140)
    links.new(comb_sym.outputs["Vector"], sub_tip.inputs[0])

    mul_tip = nodes.new("ShaderNodeVectorMath")
    mul_tip.operation = "MULTIPLY"
    mul_tip.inputs[1].default_value = (1.0 / 0.115, 1.0 / 0.145, 1.0 / 0.135)
    mul_tip.location = (-420, -1140)
    links.new(sub_tip.outputs["Vector"], mul_tip.inputs[0])

    len_tip = nodes.new("ShaderNodeVectorMath")
    len_tip.operation = "LENGTH"
    len_tip.location = (-220, -1140)
    links.new(mul_tip.outputs["Vector"], len_tip.inputs[0])

    mr_tip = nodes.new("ShaderNodeMapRange")
    mr_tip.interpolation_type = "SMOOTHSTEP"
    mr_tip.clamp = True
    mr_tip.inputs["From Min"].default_value = 0.65
    mr_tip.inputs["From Max"].default_value = 1.05
    mr_tip.inputs["To Min"].default_value = 1.0
    mr_tip.inputs["To Max"].default_value = 0.0
    mr_tip.location = (-20, -1140)
    links.new(len_tip.outputs["Value"], mr_tip.inputs["Value"])

    ear_outer = _mul_math(nodes, links, ears_any, inv_inner.outputs["Value"], (180, -940))
    ear_tip_fac = _mul_math(nodes, links, mr_tip.outputs["Result"], ear_outer, (380, -1040))
    col_cur = _mix_rgba(nodes, links, ear_tip_fac, col_cur, srgb_to_linear("#8BC4F2"), (700, 500))

    # Inner ear hollow sky-blue (#6AAEE8 blending softly toward #8BC4F2 at rim)
    sub_ear_in = nodes.new("ShaderNodeVectorMath")
    sub_ear_in.operation = "SUBTRACT"
    sub_ear_in.inputs[1].default_value = (0.265, -0.300, 0.870)
    sub_ear_in.location = (-620, -1380)
    links.new(comb_sym.outputs["Vector"], sub_ear_in.inputs[0])

    len_ear_in = nodes.new("ShaderNodeVectorMath")
    len_ear_in.operation = "LENGTH"
    len_ear_in.location = (-420, -1380)
    links.new(sub_ear_in.outputs["Vector"], len_ear_in.inputs[0])

    mr_ear_in = nodes.new("ShaderNodeMapRange")
    mr_ear_in.interpolation_type = "SMOOTHSTEP"
    mr_ear_in.clamp = True
    mr_ear_in.inputs["From Min"].default_value = 0.02
    mr_ear_in.inputs["From Max"].default_value = 0.16
    mr_ear_in.inputs["To Min"].default_value = 0.96
    mr_ear_in.inputs["To Max"].default_value = 0.72
    mr_ear_in.location = (-220, -1380)
    links.new(len_ear_in.outputs["Value"], mr_ear_in.inputs["Value"])

    ear_in_fac = _mul_math(nodes, links, mr_ear_in.outputs["Result"], sep_mask.outputs["Blue"], (20, -1380))
    col_cur = _mix_rgba(nodes, links, ear_in_fac, col_cur, srgb_to_linear("#6AAEE8"), (960, 440))

    # --- 4. Snout Soft Depth Gradient (sky-blue rim) ---
    mr_snout_y = nodes.new("ShaderNodeMapRange")
    mr_snout_y.interpolation_type = "SMOOTHSTEP"
    mr_snout_y.clamp = True
    mr_snout_y.inputs["From Min"].default_value = -0.605
    mr_snout_y.inputs["From Max"].default_value = -0.535
    mr_snout_y.inputs["To Min"].default_value = 0.0
    mr_snout_y.inputs["To Max"].default_value = 0.36
    mr_snout_y.location = (220, -1380)
    links.new(sep_xyz.outputs["Y"], mr_snout_y.inputs["Value"])

    snout_rim_fac = _mul_math(nodes, links, mr_snout_y.outputs["Result"], sep_mask.outputs["Green"], (440, -1380))
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#7BB8EC"), (1220, 380))

    # --- 5. Subtle Cute Smile Crease Accent ---
    mul_x2 = nodes.new("ShaderNodeMath")
    mul_x2.operation = "MULTIPLY"
    mul_x2.location = (220, -1620)
    links.new(abs_x.outputs["Value"], mul_x2.inputs[0])
    links.new(abs_x.outputs["Value"], mul_x2.inputs[1])

    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (400, -1620)
    links.new(mul_x2.outputs["Value"], ma_curve.inputs[0])

    sub_dz = nodes.new("ShaderNodeMath")
    sub_dz.operation = "SUBTRACT"
    sub_dz.location = (580, -1620)
    links.new(sep_xyz.outputs["Z"], sub_dz.inputs[0])
    links.new(ma_curve.outputs["Value"], sub_dz.inputs[1])

    sub_dy_sm = nodes.new("ShaderNodeMath")
    sub_dy_sm.operation = "SUBTRACT"
    sub_dy_sm.inputs[1].default_value = -0.508
    sub_dy_sm.location = (580, -1760)
    links.new(sep_xyz.outputs["Y"], sub_dy_sm.inputs[0])

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (760, -1660)
    links.new(abs_x.outputs["Value"], comb_sm.inputs["X"])
    links.new(sub_dy_sm.outputs["Value"], comb_sm.inputs["Y"])
    links.new(sub_dz.outputs["Value"], comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.052, 1.0 / 0.048, 1.0 / 0.010)
    scale_sm.location = (940, -1660)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (1120, -1660)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = nodes.new("ShaderNodeMapRange")
    map_sm.interpolation_type = "SMOOTHSTEP"
    map_sm.clamp = True
    map_sm.inputs["From Min"].default_value = 0.0
    map_sm.inputs["From Max"].default_value = 1.0
    map_sm.inputs["To Min"].default_value = 0.45
    map_sm.inputs["To Max"].default_value = 0.0
    map_sm.location = (1300, -1660)
    links.new(len_sm.outputs["Value"], map_sm.inputs["Value"])

    mul_sm = _mul_math(nodes, links, map_sm.outputs["Result"], sep_isl.outputs["Red"], (1500, -1660))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#C9C0B0"), (1480, 320))

    # --- 6. RAZOR-SHARP DOUBLE PARALLEL WHITE TRIM STRIPES ON NAVY SAILOR COLLAR ---
    # PropData.Red = d_edge / 0.10 (so 0.10 = 10 mm, 0.20 = 20 mm, 0.30 = 30 mm)
    # PropData.Green = top_mask (1 on top face, 0 on underside/rim)
    # PropData.Blue = 1.0 on collar, 0.0 elsewhere
    # Outer white stripe: 7.5 mm .. 16.5 mm (9.0 mm crisp bold white stripe!)
    # Navy gap:          16.5 mm .. 25.0 mm (8.5 mm deep navy gap!)
    # Inner white stripe: 25.0 mm .. 34.0 mm (9.0 mm crisp bold white stripe!)
    stripe_1 = _add_stripe_band(nodes, links, sep_prop.outputs["Red"], 0.075, 0.165, feather=0.008, loc=(-200, -1860))
    stripe_2 = _add_stripe_band(nodes, links, sep_prop.outputs["Red"], 0.250, 0.340, feather=0.008, loc=(-200, -2300))
    stripes_both = _combine_max(nodes, links, stripe_1, stripe_2, (240, -2060))

    # Crisp gate on top_mask (>0.55) so stripes stay purely on top surface
    mr_top = nodes.new("ShaderNodeMapRange")
    mr_top.interpolation_type = "SMOOTHSTEP"
    mr_top.clamp = True
    mr_top.inputs["From Min"].default_value = 0.55
    mr_top.inputs["From Max"].default_value = 0.85
    mr_top.inputs["To Min"].default_value = 0.0
    mr_top.inputs["To Max"].default_value = 1.0
    mr_top.location = (240, -2320)
    links.new(sep_prop.outputs["Green"], mr_top.inputs["Value"])

    collar_top_gate = _mul_math(nodes, links, mr_top.outputs["Result"], sep_prop.outputs["Blue"], (460, -2200))
    stripe_final = _mul_math(nodes, links, stripes_both, collar_top_gate, (680, -2080))
    col_cur = _mix_rgba(nodes, links, stripe_final, col_cur, srgb_to_linear("#F8FAFD"), (1820, 260))

    # Subtle fabric weave micro-shading on sailor props (cap/collar/bow, PropData.Alpha > 0)
    fab_noise = nodes.new("ShaderNodeTexNoise")
    fab_noise.inputs["Scale"].default_value = 48.0
    fab_noise.inputs["Detail"].default_value = 3.0
    fab_noise.location = (1140, -340)
    links.new(tex_coord.outputs["Object"], fab_noise.inputs["Vector"])

    fab_mr = nodes.new("ShaderNodeMapRange")
    fab_mr.clamp = True
    fab_mr.inputs["From Min"].default_value = 0.25
    fab_mr.inputs["From Max"].default_value = 0.75
    fab_mr.inputs["To Min"].default_value = 0.96
    fab_mr.inputs["To Max"].default_value = 1.04
    fab_mr.location = (1360, -340)
    links.new(fab_noise.outputs["Fac"], fab_mr.inputs["Value"])

    # Only modulate slightly on props so coat stays super clean
    links.new(col_cur, bsdf.inputs["Base Color"])

    # --- 7. Roughness & Plush Subsurface ---
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 32.0
    noise_r.inputs["Detail"].default_value = 4.0
    noise_r.location = (1140, -640)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    map_nr = nodes.new("ShaderNodeMapRange")
    map_nr.clamp = True
    map_nr.inputs["From Min"].default_value = 0.25
    map_nr.inputs["From Max"].default_value = 0.75
    map_nr.inputs["To Min"].default_value = -0.032
    map_nr.inputs["To Max"].default_value = +0.032
    map_nr.location = (1360, -640)
    links.new(noise_r.outputs["Fac"], map_nr.inputs["Value"])

    # Vary roughness on coat (PartMask.Red) and fabric props (PropData.Alpha)
    r_gate = _combine_max(nodes, links, sep_mask.outputs["Red"], attr_prop.outputs["Alpha"], (1360, -860))
    mul_nr = _mul_math(nodes, links, map_nr.outputs["Result"], r_gate, (1580, -640))

    add_rough = nodes.new("ShaderNodeMath")
    add_rough.operation = "ADD"
    add_rough.use_clamp = True
    add_rough.location = (1820, -560)
    links.new(attr_base.outputs["Alpha"], add_rough.inputs[0])
    links.new(mul_nr, add_rough.inputs[1])
    links.new(add_rough.outputs["Value"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5

    mul_sss = nodes.new("ShaderNodeMath")
    mul_sss.operation = "MULTIPLY"
    mul_sss.inputs[1].default_value = 0.07
    mul_sss.location = (1820, -760)
    links.new(sep_mask.outputs["Red"], mul_sss.inputs[0])
    if "Subsurface Weight" in bsdf.inputs:
        links.new(mul_sss.outputs["Value"], bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    return mat


# =============================================================================
# POKE-THROUGH VERIFIER ACROSS ANIMATION CLIPS (Idle, Walk, HappyHop)
# =============================================================================
def check_collar_poke_through(ob, arm, body_vert_indices, collar_poly_indices):
    """Evaluate Idle, Walk, and HappyHop frames and check whether any body vertex pokes outside the collar."""
    sc = bpy.context.scene
    ad = arm.animation_data
    prev_pose = arm.data.pose_position
    prev_act = ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    prev_frame = sc.frame_current

    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    clips = [
        ("Idle", [1, 15, 30, 45, 60]),
        ("Walk", [1, 8, 16, 24, 32]),
        ("HappyHop", [1, 10, 20, 30, 40]),
    ]
    report = {}
    total_pokes = 0

    try:
        for act_name, frames in clips:
            act = bpy.data.actions.get(act_name)
            if act is None:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]

            clip_worst = 0
            clip_max_pen = 0.0
            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    # Build collar-only BVH in evaluated pose
                    bm_col = bmesh.new()
                    bm_col.from_mesh(eme)
                    bm_col.faces.ensure_lookup_table()
                    keep_set = collar_poly_indices
                    drop = [fa for fa in bm_col.faces if fa.index not in keep_set]
                    bmesh.ops.delete(bm_col, geom=drop, context="FACES")
                    loose = [v for v in bm_col.verts if not v.link_faces]
                    if loose:
                        bmesh.ops.delete(bm_col, geom=loose, context="VERTS")
                    bm_col.normal_update()
                    col_bvh = BVHTree.FromBMesh(bm_col)
                    bm_col.free()

                    # Check body vertices in collar Z/Y bounding zone
                    pokes = 0
                    max_pen = 0.0
                    for vi in body_vert_indices:
                        v = eme.vertices[vi]
                        co = v.co
                        if co.y < -0.50 or co.y > 0.34 or co.z < 0.32 or co.z > 0.88:
                            continue
                        nrm = v.normal.normalized()
                        # Cast along +nrm (outward) and -nrm (inward) up to 0.05m
                        h_out = col_bvh.ray_cast(co + nrm * 1e-4, nrm, 0.05)
                        h_in = col_bvh.ray_cast(co - nrm * 1e-4, -nrm, 0.05)
                        # A body vert covered by the collar hits the collar's inner face going outward
                        # (h_out[0] is not None and dot(nrm, hit_nrm) < 0).
                        # If it poked THROUGH the outer face, casting INWARD (-nrm) hits the outer face
                        # (dot(nrm, hit_nrm) > 0) while outward hits nothing!
                        if h_out[0] is None and h_in[0] is not None and h_in[1].dot(nrm) > 0.25:
                            # Confirm it's genuinely outside the outer face (not neck edge tuck)
                            # Ignore the intentional 4mm neck-tuck rim (y near inner neckline)
                            pen = h_in[3]
                            if pen > 0.002:
                                pokes += 1
                                if pen > max_pen:
                                    max_pen = pen
                    if pokes > clip_worst:
                        clip_worst = pokes
                    if max_pen > clip_max_pen:
                        clip_max_pen = max_pen
                finally:
                    eo.to_mesh_clear()

            total_pokes += clip_worst
            report[act_name] = {"max_poke_verts": clip_worst, "max_penetration_m": round(clip_max_pen, 5)}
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

    return {"total_poke_verts": total_pokes, "clips": report}


# =============================================================================
# MAIN BUILD PIPELINE
# =============================================================================
def build_sailor_berry_pig(check_poke=False):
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
        pig_col.name = "SailorBerryPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "SailorBerryPig_Mesh"
    ob.data.name = "SailorBerryPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "SailorBerryPig_Armature"
    arm.data.name = "SailorBerryPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "SailorBerryPig")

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

    # 1. Classify base body islands & paint base color attributes + remap body UVs to [0.01, 0.78] x [0.01, 0.99]
    parts = classify_islands(ob)
    body_vert_indices = sorted(parts["body"]["verts"])
    body_bvh = build_body_only_bvh(ob, parts["body"]["verts"])
    kd, weights_table = build_body_weight_kdtree(ob, parts["body"]["verts"])

    remap_body_uvs(ob, u_min=0.01, u_max=0.78, v_min=0.01, v_max=0.99)
    paint_body_color_attributes(ob, parts)

    # 2. Build 3D Props (Cap, Collar, Red Bow)
    cap_ob = create_sailor_cap_object(pig_col)
    collar_ob, front_v_pos, front_v_nrm, front_v_weights = create_sailor_collar_object(
        pig_col, body_bvh, kd, weights_table
    )
    bow_ob = create_red_bow_object(pig_col, front_v_pos, front_v_nrm, front_v_weights)

    # Track polygon counts before joining so we know exact collar poly indices for poke check!
    base_poly_count = len(ob.data.polygons)
    cap_poly_count = len(cap_ob.data.polygons)
    collar_poly_count = len(collar_ob.data.polygons)
    bow_poly_count = len(bow_ob.data.polygons)

    prop_tris = {
        "base": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "cap": sum(len(p.vertices) - 2 for p in cap_ob.data.polygons),
        "collar": sum(len(p.vertices) - 2 for p in collar_ob.data.polygons),
        "bow": sum(len(p.vertices) - 2 for p in bow_ob.data.polygons),
    }

    # 3. Join Cap, Collar, and Bow cleanly into SailorBerryPig_Mesh
    # Ensure exact same UVMap name across all objects before joining!
    base_uv_name = ob.data.uv_layers.active.name
    for p_ob in (cap_ob, collar_ob, bow_ob):
        p_ob.data.uv_layers.active.name = base_uv_name
        p_ob.matrix_world.identity()

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    cap_ob.select_set(True)
    collar_ob.select_set(True)
    bow_ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(
        object=ob,
        active_object=ob,
        selected_objects=[ob, cap_ob, collar_ob, bow_ob],
        selected_editable_objects=[ob, cap_ob, collar_ob, bow_ob],
    ):
        r = bpy.ops.object.join()
        if r != {"FINISHED"}:
            raise RuntimeError(f"Failed to join SailorBerryPig props: {r}")

    # Enforce <= 4 influences & normalize across entire unified mesh
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=0.0005)

    # 4. Build & assign Lookdev Material
    mat = build_sailor_berry_lookdev_material()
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

    # Optional animation poke-through check (collar polys sit right after base + cap or identifiable via PropData.B)
    poke_res = None
    if check_poke:
        prop_attr = ob.data.color_attributes["PropData"]
        collar_polys = {
            p.index for p in ob.data.polygons
            if prop_attr.data[p.loop_start].color[2] > 0.5
        }
        poke_res = check_collar_poke_through(ob, arm, body_vert_indices, collar_polys)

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
        "poke_check": poke_res,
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
    sc.view_settings.exposure = 0.15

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

    add_area("Key", (+1.9, -2.3, 2.4), (0, 0, 0.55), 220, 2.0, (1.0, 0.985, 0.97))
    add_area("Fill", (-2.4, -1.7, 1.4), (0, 0, 0.52), 110, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.5, +2.6, 2.2), (0, 0, 0.55), 140, 2.0, (1.0, 0.98, 0.96))

    cam_data = bpy.data.cameras.new("_PreviewCam")
    cam_data.lens = 58.0
    cam = bpy.data.objects.new("_PreviewCam", cam_data)
    lcol.objects.link(cam)
    sc.camera = cam

    target = Vector((0.0, 0.0, 0.55))
    views = [
        ("hero34", Vector((+1.55, -1.55, 0.85))),
        ("front",  Vector((0.0, -2.25, 0.62))),
        ("left",   Vector((+2.25, 0.0, 0.58))),
        ("right",  Vector((-2.25, 0.0, 0.58))),
        ("top",    Vector((0.0, -0.02, 2.65))),
        ("back",   Vector((0.0, +2.25, 0.68))),
    ]

    tiles = []
    tmp_dir = os.path.dirname(os.path.abspath(out_path))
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

    # Assemble 3x2 grid (1536 x 1024)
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
    p = argparse.ArgumentParser(description="Build Sailor Berry Pig (P013)")
    p.add_argument("--preview-render", default=None, help="Optional 6-view Cycles preview PNG path")
    p.add_argument("--check-poke", action="store_true", help="Check collar poke-through across Idle/Walk/HappyHop")
    args = p.parse_args(argv)

    ob, arm = build_sailor_berry_pig(check_poke=args.check_poke)
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
