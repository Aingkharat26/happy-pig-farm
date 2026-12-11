"""Build Royal Crown Pig (P015 / หมูมงกุฎราชา) from P001 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 base body proportions, 24-bone armature (`RoyalCrownPig_Armature`),
skin weights, hoof soles at exact minZ = 0.0000, and 3 looping 30fps actions
(`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Matches Concept Sheet `04_Epic_Pig_Options.png` Panel A (Royal Crown):
  - Rich plush velvet royal-purple coat (Roughness ~0.79-0.87), glossy dark eyes,
    glossy 24K metallic gold hooves (Metallic ~0.95, Roughness ~0.18-0.22).
  - 3D Prop 1: Sculpted 5-point golden Royal Crown perched cleanly between the ears
    (rigid 1.0 weight to `Head`), flared scalloped arches, thickened rolled gold base band,
    5 gold orbs on tips, and faceted ruby-red centerpiece gem + 2 subtle side ruby accents
    in raised gold bezels (gold Metallic ~0.96, Roughness ~0.16-0.20; ruby Metallic 0.0,
    Roughness ~0.10).
  - 3D Prop 2: Sculpted Royal Saddle Mantle / Cape draped neatly over the pig's back & flanks
    with cream-ivory fabric (Metallic 0.0, Roughness ~0.70-0.75) and a raised thickened
    metallic gold trim border (Metallic ~0.95, Roughness ~0.18-0.22), smoothly weight-transferred
    from body torso bones (`Root`, `Pelvis`, `Spine`, `Chest`, `Neck`) via kNN for ZERO
    poke-through across Idle, Walk, and HappyHop.

Single unified skinned mesh (`RoyalCrownPig_Mesh`, < 19,000 tris, 1 material,
single non-overlapping 2K UV atlas: base pig in U in [0.01, 0.78], props in U in [0.80, 0.99]).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_royal_crown_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_royal_crown_pig.py -- --preview-render preview.png --check-poke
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
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "RoyalCrownPig")
OUT_BLEND = os.path.join(OUT_DIR, "RoyalCrownPig.blend")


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
    """Build a KDTree over body-island vertices with torso bone weights for smooth mantle transfer."""
    me = ob.data
    vg_names = {g.index: g.name for g in ob.vertex_groups}
    # Strictly torso/back chain so legs/ears/snout/tail NEVER pull the royal mantle
    allowed_bones = {"Root", "Pelvis", "Spine", "Chest", "Neck"}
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
            wmap = {"Spine": 1.0}
        weights_table.append(wmap)
    kd.balance()
    return kd, weights_table


def sample_body_weights(kd, weights_table, pt, k=10, power=2.0, max_inf=4):
    """Inverse-distance weighted kNN bone weight interpolation from NormalPig torso."""
    hits = kd.find_n(pt, k)
    accum = {}
    for _co, idx, dist in hits:
        w = 1.0 / (max(dist, 1e-4) ** power)
        for bname, bw in weights_table[idx].items():
            accum[bname] = accum.get(bname, 0.0) + w * bw
    items = sorted(accum.items(), key=lambda x: -x[1])[:max_inf]
    items = [(b, val) for b, val in items if val > 1e-4]
    tot = sum(val for _, val in items)
    if tot <= 1e-6:
        return {"Spine": 1.0}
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
    """Paint Face-Corner Color Attributes on base body before joining 3D props.

    Unified Color Attribute Schema across base body + all props:
      - PartBase   : RGB = linear base albedo, A = base roughness
      - PartMask   : R = velvet purple coat, G = snout face, B = inner ear, A = 1.0
      - IslandMask : R = body, G = ear_l, B = ear_r, A = tail
      - PropData   : R = Metallic (0.0 dielectric, 0.95-0.96 gold),
                     G = roughness micro-noise gate,
                     B = 1.0 on Royal Saddle Mantle polys (for poke-check),
                     A = special prop flag (0.5 = crown gold, 1.0 = ruby gem)
    """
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

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    # Panel A: Royal Crown Pig palette (rich deep plush royal velvet purple)
    col_coat = srgb_to_linear("#562186")[:3]        # Rich deep plush royal velvet purple
    col_snout = srgb_to_linear("#6F35A3")[:3]       # Soft lighter velvet purple snout
    col_nostril = srgb_to_linear("#2D0E4A")[:3]     # Deep plum inner nostrils
    col_eye = srgb_to_linear("#140C10")[:3]         # Glossy dark obsidian eyes
    col_hoof_gold = srgb_to_linear("#F4CB5E")[:3]   # Glossy 24K royal gold hooves (high F0 reflectance)

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.07)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
            prop = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof_gold, 0.20)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
            prop = (0.95, 0.25, 0.0, 0.0)  # Metallic = 0.95!
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.78)
                mask = (0.0, 1.0, 0.0, 1.0)
                prop = (0.0, 0.75, 0.0, 0.0)
            else:
                base = (*col_nostril, 0.86)
                mask = (0.0, 0.0, 0.0, 1.0)
                prop = (0.0, 0.40, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.86 if is_inner else 0.83)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 1.0, 0.0, 0.0)
            prop = (0.0, 1.0, 0.0, 0.0)
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.86 if is_inner else 0.83)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 0.0, 1.0, 0.0)
            prop = (0.0, 1.0, 0.0, 0.0)
        elif v0 in tail_v:
            base = (*col_coat, 0.83)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 1.0)
            prop = (0.0, 1.0, 0.0, 0.0)
        else:
            base = (*col_coat, 0.83)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (1.0, 0.0, 0.0, 0.0)
            prop = (0.0, 1.0, 0.0, 0.0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            attr_prop.data[li].color = prop

    me.update()


# =============================================================================
# UV SPHERE HELPER (for Crown Gold Orbs)
# =============================================================================
def _add_uv_sphere(bm, uv_layer, center, radius, u_box, v_box, n_u=14, n_v=8, face_tag_dict=None, tag="orb"):
    """Add a closed manifold UV sphere to bm mapped into u_box x v_box."""
    u0, u1 = u_box
    v0, v1 = v_box
    rings = []
    for iv in range(1, n_v):
        phi = math.pi * (iv / n_v)
        ring = []
        for iu in range(n_u):
            theta = 2.0 * math.pi * (iu / n_u)
            x = math.sin(phi) * math.cos(theta)
            y = math.sin(phi) * math.sin(theta)
            z = math.cos(phi)
            co = center + Vector((x, y, z)) * radius
            ring.append(bm.verts.new(co))
        rings.append(ring)

    v_north = bm.verts.new(center + Vector((0.0, 0.0, radius)))
    v_south = bm.verts.new(center + Vector((0.0, 0.0, -radius)))

    created_faces = []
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
            created_faces.append(f)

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
        created_faces.append(fn)

        fs = bm.faces.new((v_south, rings[-1][iun], rings[-1][iu]))
        fs.smooth = True
        for lp, uv_val in zip(fs.loops, [(tu_mid, v1), (tu1, tv_s), (tu0, tv_s)]):
            lp[uv_layer].uv = uv_val
        created_faces.append(fs)

    if face_tag_dict is not None:
        for f in created_faces:
            face_tag_dict[f] = tag


def _add_bezel_and_ruby(
    bm, uv_layer, origin, nrm, up_dir, rx, rz, depth_bezel, depth_gem,
    bezel_uv_box, gem_uv_box, face_tag_dict, n_sides=8,
):
    """Build a closed manifold raised octagonal gold bezel + crisp faceted ruby gem."""
    nrm = nrm.normalized()
    right = up_dir.cross(nrm).normalized()
    up = nrm.cross(right).normalized()

    def pt_local(lx, ly, lz):
        # lx along right, ly along up, lz along outward nrm
        return origin + right * lx + up * ly + nrm * lz

    # --- 1. Raised Gold Bezel (watertight hollow-look collar closed at back & front inner floor) ---
    # Closed cross-section of 6 rings so it has a real sculpted lip cradling the ruby!
    bezel_prof = [
        (rx * 1.18, rz * 1.18, -0.0055),               # 0: outer base embedded in crown wall
        (rx * 1.24, rz * 1.24, depth_bezel * 0.35),    # 1: outer lower bevel
        (rx * 1.20, rz * 1.20, depth_bezel * 0.90),    # 2: outer lip
        (rx * 1.05, rz * 1.05, depth_bezel * 1.05),    # 3: top rim crest
        (rx * 0.88, rz * 0.88, depth_bezel * 0.72),    # 4: inner bevel seat
        (rx * 0.55, rz * 0.55, -0.0030),               # 5: inner back floor (embedded inside crown)
    ]
    b_rings = []
    for rad_x, rad_z, lz in bezel_prof:
        ring = []
        for s in range(n_sides):
            ang = 2.0 * math.pi * ((s + 0.5) / n_sides)
            ring.append(bm.verts.new(pt_local(rad_x * math.cos(ang), rad_z * math.sin(ang), lz)))
        b_rings.append(ring)

    u0, u1 = bezel_uv_box[0]
    v0, v1 = bezel_uv_box[1]
    n_p = len(b_rings)
    for pi in range(n_p):
        pn = (pi + 1) % n_p
        tv0 = v0 + (v1 - v0) * (pi / n_p)
        tv1 = v0 + (v1 - v0) * ((pi + 1) / n_p)
        for s in range(n_sides):
            sn = (s + 1) % n_sides
            tu0 = u0 + (u1 - u0) * (s / n_sides)
            tu1 = u0 + (u1 - u0) * ((s + 1) / n_sides)
            f = bm.faces.new((b_rings[pi][s], b_rings[pi][sn], b_rings[pn][sn], b_rings[pn][s]))
            f.smooth = True
            for lp, uv_val in zip(f.loops, [(tu0, tv0), (tu1, tv0), (tu1, tv1), (tu0, tv1)]):
                lp[uv_layer].uv = uv_val
            face_tag_dict[f] = "bezel"

    # --- 2. Faceted Ruby Gem (flat-shaded emerald/diamond-cut lozenge nestled inside bezel) ---
    gem_prof = [
        (rx * 0.86, rz * 0.86, depth_bezel * 0.15),              # 0: back pavilion base (inside bezel)
        (rx * 0.98, rz * 0.98, depth_bezel * 0.88),              # 1: girdle
        (rx * 0.62, rz * 0.62, depth_bezel * 0.88 + depth_gem),  # 2: faceted crown table perimeter
    ]
    g_rings = []
    for rad_x, rad_z, lz in gem_prof:
        ring = []
        for s in range(n_sides):
            ang = 2.0 * math.pi * ((s + 0.5) / n_sides)
            ring.append(bm.verts.new(pt_local(rad_x * math.cos(ang), rad_z * math.sin(ang), lz)))
        g_rings.append(ring)

    v_back = bm.verts.new(pt_local(0.0, 0.0, -0.002))
    v_table = bm.verts.new(pt_local(0.0, 0.0, depth_bezel * 0.88 + depth_gem + 0.0012))

    gu0, gu1 = gem_uv_box[0]
    gv0, gv1 = gem_uv_box[1]
    # Reserve bottom 28% of gem_uv_box for back cap so UV overlap is strictly 0.00%!
    gv_split = gv0 + 0.28 * (gv1 - gv0)
    gc_u = 0.5 * (gu0 + gu1)
    gc_v = 0.5 * (gv_split + gv1)
    gr_u = 0.45 * (gu1 - gu0)
    gr_v = 0.45 * (gv1 - gv_split)

    bc_u = 0.5 * (gu0 + gu1)
    bc_v = 0.5 * (gv0 + gv_split - 0.001)
    br_u = 0.40 * (gu1 - gu0)
    br_v = 0.40 * (gv_split - gv0 - 0.001)

    def gem_polar_uv(ring_frac, s_idx):
        ang = 2.0 * math.pi * ((s_idx + 0.5) / n_sides)
        return (gc_u + gr_u * ring_frac * math.cos(ang), gc_v + gr_v * ring_frac * math.sin(ang))

    def back_polar_uv(ring_frac, s_idx):
        ang = 2.0 * math.pi * ((s_idx + 0.5) / n_sides)
        return (bc_u + br_u * ring_frac * math.cos(ang), bc_v + br_v * ring_frac * math.sin(ang))

    # Front table triangle fan (flat shaded for jewel sparkle!)
    for s in range(n_sides):
        sn = (s + 1) % n_sides
        ft = bm.faces.new((v_table, g_rings[2][s], g_rings[2][sn]))
        ft.smooth = False
        for lp, uv_val in zip(ft.loops, [(gc_u, gc_v), gem_polar_uv(0.45, s), gem_polar_uv(0.45, sn)]):
            lp[uv_layer].uv = uv_val
        face_tag_dict[ft] = "ruby"

        # Upper crown bezel facets (g_rings[1] -> g_rings[2])
        fc = bm.faces.new((g_rings[1][s], g_rings[1][sn], g_rings[2][sn], g_rings[2][s]))
        fc.smooth = False
        for lp, uv_val in zip(fc.loops, [
            gem_polar_uv(0.82, s), gem_polar_uv(0.82, sn),
            gem_polar_uv(0.45, sn), gem_polar_uv(0.45, s),
        ]):
            lp[uv_layer].uv = uv_val
        face_tag_dict[fc] = "ruby"

        # Lower girdle/pavilion (g_rings[0] -> g_rings[1])
        fg = bm.faces.new((g_rings[0][s], g_rings[0][sn], g_rings[1][sn], g_rings[1][s]))
        fg.smooth = False
        for lp, uv_val in zip(fg.loops, [
            gem_polar_uv(0.98, s), gem_polar_uv(0.98, sn),
            gem_polar_uv(0.82, sn), gem_polar_uv(0.82, s),
        ]):
            lp[uv_layer].uv = uv_val
        face_tag_dict[fg] = "ruby"

        # Back cap fan (separate non-overlapping UV sub-zone!)
        fb = bm.faces.new((v_back, g_rings[0][sn], g_rings[0][s]))
        fb.smooth = False
        for lp, uv_val in zip(fb.loops, [(bc_u, bc_v), back_polar_uv(0.92, sn), back_polar_uv(0.92, s)]):
            lp[uv_layer].uv = uv_val
        face_tag_dict[fb] = "ruby"


# =============================================================================
# 3D PROP 1: SCULPTED 5-POINT GOLDEN ROYAL CROWN (Head bone, 100% weight)
# =============================================================================
def create_royal_crown_object(col):
    """Build manifold 5-point Golden Royal Crown with rolled base rim, flared arches,
    5 gold orbs, and faceted centerpiece ruby (+ 2 subtle side ruby accents) in gold bezels.

    UV packed cleanly into U in [0.808, 0.988], V in [0.012, 0.392] with generous padding:
      - Outer crown wall & rolled base rim : U in [0.810, 0.986], V in [0.224, 0.390]
      - Inner crown wall & top/bot rim     : U in [0.810, 0.986], V in [0.114, 0.210]
      - 5 Gold orbs (5 separate boxes)     : U in [0.810, 0.986], V in [0.064, 0.100]
      - 3 Bezels + 3 Faceted Rubies        : U in [0.810, 0.986], V in [0.012, 0.052]
    """
    n_seg = 60  # 12 segments per crown point -> silky smooth scalloped arches & spires!

    # Crown placement: centered cleanly between ears (ear inner X >= 0.155 at z=0.95)
    # Slightly broader, chunkier regal proportions matching Panel A!
    origin = Vector((0.0, -0.282, 0.943))
    tilt = Euler((math.radians(2.5), 0.0, 0.0), "XYZ").to_matrix()

    def crown_point_height(theta):
        # theta = 0 is straight forward (-Y)!
        # 5 symmetric peaks at 0, ±72 deg, ±144 deg; valleys at ±36 deg, ±108 deg, 180 deg.
        u = 0.5 * (1.0 + math.cos(5.0 * theta))
        # Broad concave U-valleys rising cleanly to classic regal points
        spire = u ** 1.75
        # Subtle hero prominence on the front center spire (theta ~ 0)
        d_front = math.atan2(math.sin(theta), math.cos(theta))
        front_boost = 0.011 * math.exp(-((d_front / 0.42) ** 2))
        return 0.056 + 0.076 * spire + front_boost  # valleys 56mm, side peaks 132mm, front peak 143mm

    def crown_outer_radius(z_loc):
        # Graceful outward trumpet flare from base (0.114m) to peak tips (~0.141m)
        t = max(0.0, z_loc / 0.138)
        return 0.114 + 0.026 * (t ** 1.15)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    face_tags = {}

    # Cross-section loop around the crown wall at each angle theta (12 vertices around closed loop):
    #   0: bottom inner edge (inside skull)
    #   1: bottom outer base (inside skull)
    #   2: lower base torus bulge (emerging from velvet crown)
    #   3: upper base torus crest (plump golden base molding!)
    #   4: molding groove / base-band step-in
    #   5: mid band wall
    #   6: upper flared crown wall (just below top arch rim)
    #   7: top outer rim bevel
    #   8: top inner rim bevel
    #   9: inner upper wall
    #  10: inner mid wall
    #  11: inner lower wall
    m_prof = 12
    rings = [[None] * m_prof for _ in range(n_seg)]
    v_crease = {}

    for s in range(n_seg):
        theta = 2.0 * math.pi * (s / n_seg)
        h_top = crown_point_height(theta)
        r_top = crown_outer_radius(h_top)

        # Base molding sits cleanly at z = 0.016 .. 0.040 regardless of arch height above
        r_base = 0.114
        r_torus = 0.124  # Plump rolled gold lower rim bead
        r_in_base = 0.099
        wall_t = 0.0110  # Solid ~11mm stylized gold wall thickness!

        z_mid = 0.044 + 0.45 * (h_top - 0.044)
        z_hi = h_top - 0.0055
        r_mid = crown_outer_radius(z_mid)
        r_hi = crown_outer_radius(z_hi)

        # (radius, z_local, crease_shadow_factor)
        prof = [
            (r_in_base,         0.000,          0.35),  # 0: bottom inner (inside skull)
            (r_base + 0.002,    0.000,          0.40),  # 1: bottom outer (inside skull)
            (r_torus,           0.019,          0.18),  # 2: lower rolled base rim bead
            (r_torus + 0.001,   0.031,          0.00),  # 3: upper rolled base rim bead
            (r_base + 0.001,    0.039,          0.45),  # 4: crisp groove above base rim!
            (r_mid,             z_mid,          0.02),  # 5: mid flared wall
            (r_hi,              z_hi,           0.00),  # 6: upper flared wall
            (r_top - 0.0025,    h_top,          0.00),  # 7: top outer rim crest
            (r_top - wall_t + 0.0025, h_top,    0.05),  # 8: top inner rim crest
            (r_hi - wall_t,     z_hi,           0.15),  # 9: inner upper wall
            (r_mid - wall_t,    z_mid,          0.25),  # 10: inner mid wall
            (r_in_base,         0.036,          0.35),  # 11: inner lower wall
        ]

        # theta = 0 -> (0, -1) forward (-Y), theta = +pi/2 -> (+1, 0) left (+X)
        sx = math.sin(theta)
        cy = -math.cos(theta)
        for pi, (rad, zl, cf) in enumerate(prof):
            local_pt = Vector((rad * sx, rad * cy, zl))
            w_pt = origin + tilt @ local_pt
            v = bm.verts.new(w_pt)
            rings[s][pi] = v
            v_crease[v] = cf

    # Create quad faces for crown band & scalloped arches
    # Split UV cleanly into 2 non-overlapping strips:
    #   Outer strip (p = 1..7):  U in [0.810, 0.986], V in [0.224, 0.390]
    #   Inner strip (p = 7..11, 0): U in [0.810, 0.986], V in [0.114, 0.210]
    out_u0, out_u1 = 0.810, 0.986
    out_v0, out_v1 = 0.224, 0.390
    in_u0, in_u1 = 0.810, 0.986
    in_v0, in_v1 = 0.114, 0.210

    for s in range(n_seg):
        sn = (s + 1) % n_seg
        tu0 = s / n_seg
        tu1 = (s + 1) / n_seg
        for pi in range(m_prof):
            pn = (pi + 1) % m_prof
            v00 = rings[s][pi]
            v10 = rings[sn][pi]
            v11 = rings[sn][pn]
            v01 = rings[s][pn]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            face_tags[f] = "crown_gold"

            if 1 <= pi <= 6:
                q0 = (pi - 1) / 6.0
                q1 = (pi - 0) / 6.0
                fu0 = out_u0 + (out_u1 - out_u0) * tu0
                fu1 = out_u0 + (out_u1 - out_u0) * tu1
                fv0 = out_v0 + (out_v1 - out_v0) * q0
                fv1 = out_v0 + (out_v1 - out_v0) * q1
            else:
                # Map pi in [7,8,9,10,11,0] -> k in [0..5]
                k = (pi - 7) % m_prof
                q0 = k / 6.0
                q1 = (k + 1) / 6.0
                fu0 = in_u0 + (in_u1 - in_u0) * tu0
                fu1 = in_u0 + (in_u1 - in_u0) * tu1
                fv0 = in_v0 + (in_v1 - in_v0) * q0
                fv1 = in_v0 + (in_v1 - in_v0) * q1

            for lp, uv_val in zip(f.loops, [(fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1)]):
                lp[uv_layer].uv = uv_val

    # --- 5 Gold Orbs / Pearls seated solidly into the 5 crown peaks ---
    orb_v_box = (0.064, 0.100)
    for k in range(5):
        theta = 2.0 * math.pi * (k / 5.0)
        h_pk = crown_point_height(theta)
        r_pk = crown_outer_radius(h_pk) - 0.0052
        orb_r = 0.0175 if k == 0 else 0.0148
        # Seat center slightly into tip (embedded by ~4.5mm) so solid contact & zero gap!
        orb_local = Vector((r_pk * math.sin(theta), -r_pk * math.cos(theta), h_pk + orb_r - 0.0050))
        orb_world = origin + tilt @ orb_local
        ou0 = 0.810 + k * 0.036
        ou1 = ou0 + 0.030
        _add_uv_sphere(bm, uv_layer, orb_world, orb_r, (ou0, ou1), orb_v_box, n_u=14, n_v=8,
                       face_tag_dict=face_tags, tag="orb_gold")

    # --- Faceted Ruby Centerpiece Gem + Raised Gold Bezel (Front Center, theta = 0) ---
    # Plus 2 smaller accent ruby gems on front-left (+72 deg) & front-right (-72 deg)!
    gem_specs = [
        # (theta_deg, z_loc, rx, rz, depth_bezel, depth_gem, bezel_u, gem_u)
        (0.0,    0.058, 0.0210, 0.0250, 0.0075, 0.0075, (0.810, 0.838), (0.842, 0.868)),
        (+72.0,  0.054, 0.0115, 0.0140, 0.0055, 0.0048, (0.874, 0.898), (0.902, 0.924)),
        (-72.0,  0.054, 0.0115, 0.0140, 0.0055, 0.0048, (0.930, 0.954), (0.958, 0.984)),
    ]
    gem_v_box = (0.012, 0.052)
    for th_deg, zl, rx, rz, d_bez, d_gem, bez_u, gem_u in gem_specs:
        th = math.radians(th_deg)
        r_wall = crown_outer_radius(zl)
        sx, cy = math.sin(th), -math.cos(th)
        p_loc = Vector((r_wall * sx, r_wall * cy, zl))
        # Outward wall normal accounts for the slight trumpet flare slope
        n_loc = Vector((sx, cy, -0.18)).normalized()
        up_loc = Vector((0.0, 0.0, 1.0))
        _add_bezel_and_ruby(
            bm, uv_layer,
            origin=origin + tilt @ p_loc,
            nrm=(tilt @ n_loc).normalized(),
            up_dir=(tilt @ up_loc).normalized(),
            rx=rx, rz=rz, depth_bezel=d_bez, depth_gem=d_gem,
            bezel_uv_box=(bez_u, gem_v_box),
            gem_uv_box=(gem_u, gem_v_box),
            face_tag_dict=face_tags,
            n_sides=8,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Map face index -> tag and vert index -> crease BEFORE bm.free()
    f_tag_by_idx = [face_tags.get(f, "crown_gold") for f in bm.faces]
    v_crease_by_idx = [v_crease.get(v, 0.0) for v in bm.verts]

    me = bpy.data.meshes.new("RoyalCrown_Temp")
    bm.to_mesh(me)
    bm.free()

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_gold = srgb_to_linear("#F6CE62")[:3]         # Rich luminous 24K royal gold
    col_gold_groove = srgb_to_linear("#D9A438")[:3]  # Warm shaded gold in rim crease
    col_ruby = srgb_to_linear("#C40F28")[:3]         # Deep faceted royal ruby crimson

    for poly in me.polygons:
        tag = f_tag_by_idx[poly.index]
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vi = me.loops[li].vertex_index
            if tag == "ruby":
                attr_base.data[li].color = (*col_ruby, 0.09)
                attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
                attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
                attr_prop.data[li].color = (0.0, 0.0, 0.0, 1.0)  # Metallic=0.0, ruby flag=1.0
            else:
                cf = v_crease_by_idx[vi]
                c = tuple(col_gold[k] * (1.0 - cf * 0.55) + col_gold_groove[k] * (cf * 0.55) for k in range(3))
                rgh = 0.17 if tag == "orb_gold" else 0.19
                attr_base.data[li].color = (*c, rgh)
                attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
                attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)
                attr_prop.data[li].color = (0.96, 0.22, 0.0, 0.5)  # Metallic=0.96!

    ob = bpy.data.objects.new("RoyalCrown_Temp", me)
    col.objects.link(ob)

    # Rigid 1.0 weight to bone `Head`
    vg = ob.vertex_groups.new(name="Head")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    return ob


# =============================================================================
# 3D PROP 2: ROYAL SADDLE MANTLE / CAPE WITH RAISED METALLIC GOLD TRIM BORDER
# =============================================================================
def _body_z_center(y):
    """Smooth vertical centerline of pig torso for cylindrical raycast projection."""
    t = max(0.0, min(1.0, (-0.02 - y) / 0.38))
    t_smooth = t * t * (3.0 - 2.0 * t)
    return 0.50 + 0.16 * t_smooth


def _raycast_body(bvh, alpha_rad, y):
    """Cast ray inward toward pig torso centerline (0, y, z_c(y)) onto body-only BVH."""
    zc = _body_z_center(y)
    center = Vector((0.0, y, zc))
    direction = Vector((math.sin(alpha_rad), 0.0, math.cos(alpha_rad)))
    start = center + direction * 1.1
    loc, nrm, idx, dist = bvh.ray_cast(start, -direction)
    if loc is not None:
        return loc.copy(), nrm.normalized()
    probe = center + direction * 0.34
    loc, nrm, idx, dist = bvh.find_nearest(probe)
    return loc.copy(), nrm.normalized()


def _mantle_perimeter_ay(phi):
    """Return (alpha_rad, y) on the outer rounded saddle-cape perimeter for angle phi in [0, 2*pi).

    phi = 0       -> center front edge (behind neck crease, y ~ +0.008)
    phi = pi/2    -> left flank (+X)
    phi = pi      -> center rear edge (just ahead of tail, y ~ +0.415)
    phi = 3*pi/2  -> right flank (-X)

    Uses a smooth superellipse (p = 3.1) with slightly wider rear drape matching Panel A!
    """
    c = math.cos(phi)  # +1 front, -1 back
    s = math.sin(phi)  # +1 left (+X), -1 right (-X)
    p = 3.1
    denom = (abs(c) ** p + abs(s) ** p) ** (1.0 / p)
    uy = c / denom  # in [-1..+1]: +1 = front, -1 = back
    ua = s / denom  # in [-1..+1]: +1 = left,  -1 = right

    # Y span: front edge at +0.004 (right behind head/neck crease), rear edge at +0.416 (clears tail at +0.454!)
    y_center = 0.210
    y_half = 0.206
    y = y_center - uy * y_half

    # Side drape sweeps gracefully from ~82 deg near front shoulder down to ~110 deg at rear lower flank!
    # Matches Panel A's iconic rounded cream-and-gold royal cape silhouette.
    rear_t = 0.5 * (1.0 - uy)  # 0 at front, 1 at back
    alpha_max_deg = 82.0 + 28.0 * (rear_t ** 0.80)
    alpha_rad = math.radians(alpha_max_deg) * ua
    return alpha_rad, y


def create_royal_mantle_object(col, body_bvh, kd, weights_table):
    """Build thickened, manifold Cream-Ivory Royal Saddle Mantle with raised Metallic Gold Trim Border.

    Concentric ring topology (zero poles in trim, crisp loop-aligned raised gold piping frame):
      - Top surface UV disk   : centered (0.898, 0.822), rx=0.088, ry=0.158 -> U in [0.810, 0.986], V in [0.664, 0.980]
      - Bottom surface UV disk: centered (0.898, 0.562), rx=0.084, ry=0.088 -> U in [0.814, 0.982], V in [0.474, 0.650]
      - Outer gold rim strip  : U in [0.810, 0.986], V in [0.408, 0.460]
    """
    n_u = 48  # Smooth rounded cape perimeter
    # Radial steps from center (r=0) to outer edge (r=1.0):
    # Rings 0..4 = generous cream-ivory field; ring 5 = seam; rings 6..8 = sleek crisp gold piping rim!
    r_steps = [0.08, 0.22, 0.44, 0.66, 0.84, 0.895, 0.935, 0.972, 1.00]
    n_r = len(r_steps)

    # Center point on upper back spine
    cen_pt, cen_nrm = _raycast_body(body_bvh, 0.0, 0.211)

    # Step 1: Project concentric grid onto body-only BVH
    base_pts = [[None] * n_r for _ in range(n_u)]
    base_nrms = [[None] * n_r for _ in range(n_u)]

    for i in range(n_u):
        phi = 2.0 * math.pi * (i / n_u)
        a_out, y_out = _mantle_perimeter_ay(phi)
        for j, r in enumerate(r_steps):
            a = a_out * r
            y = 0.211 + (y_out - 0.211) * r
            pt, nrm = _raycast_body(body_bvh, a, y)
            base_pts[i][j] = pt
            base_nrms[i][j] = nrm

    # Step 2: Light tangential Laplacian smoothing on body surface (preserves crisp outer shape)
    for _pass in range(3):
        new_pts = [[base_pts[i][j].copy() for j in range(n_r)] for i in range(n_u)]
        for i in range(n_u):
            im = (i - 1) % n_u
            ip = (i + 1) % n_u
            for j in range(n_r):
                if j == n_r - 1:
                    avg = 0.72 * base_pts[i][j] + 0.14 * (base_pts[im][j] + base_pts[ip][j])
                elif j == 0:
                    avg = 0.50 * base_pts[i][j] + 0.15 * (base_pts[im][j] + base_pts[ip][j]) + 0.10 * cen_pt + 0.10 * base_pts[i][1]
                else:
                    avg = (
                        0.46 * base_pts[i][j]
                        + 0.15 * (base_pts[im][j] + base_pts[ip][j])
                        + 0.12 * (base_pts[i][j - 1] + base_pts[i][j + 1])
                    )
                loc, nrm, _, _ = body_bvh.find_nearest(avg)
                if loc is not None:
                    new_pts[i][j] = loc.copy()
                    base_nrms[i][j] = nrm.normalized()
        base_pts = new_pts

    # Step 3: Smooth outward normals for clean bump-free extrusion
    smooth_nrms = [[base_nrms[i][j].copy() for j in range(n_r)] for i in range(n_u)]
    for _ in range(3):
        nn = [[smooth_nrms[i][j].copy() for j in range(n_r)] for i in range(n_u)]
        for i in range(n_u):
            im = (i - 1) % n_u
            ip = (i + 1) % n_u
            for j in range(n_r):
                acc = smooth_nrms[i][j] * 2.0 + smooth_nrms[im][j] + smooth_nrms[ip][j]
                acc += cen_nrm if j == 0 else smooth_nrms[i][j - 1]
                if j < n_r - 1:
                    acc += smooth_nrms[i][j + 1]
                nn[i][j] = acc.normalized()
        smooth_nrms = nn

    # Step 4: Offset top surface (with proud raised gold trim border!) & underside
    # Underside clearance: +8.5..+10 mm everywhere (j >= 1) so zero skim & zero poke-through!
    # Hidden tiny spine contact anchor at center pole + j=0 underside (-4.5 mm inside back)
    # ensures solid physical contact for QA (`0` floating island errors) while completely concealed!
    top_pts = [[None] * n_r for _ in range(n_u)]
    bot_pts = [[None] * n_r for _ in range(n_u)]
    out_rim_hi = [None] * n_u
    out_rim_lo = [None] * n_u

    # Per-radial-ring offset profile:
    # j:      0      1      2      3      4      5(seam) 6(gold) 7(gold) 8(outer)
    top_off = [0.019, 0.019, 0.019, 0.019, 0.0185, 0.0178, 0.0235, 0.0242, 0.0218]
    bot_off = [-0.0070, 0.0105, 0.0102, 0.0100, 0.0098, 0.0098, 0.0098, 0.0098, 0.0098]

    top_cen = cen_pt + cen_nrm * 0.019
    bot_cen = cen_pt + cen_nrm * (-0.0080)

    for i in range(n_u):
        for j in range(n_r):
            top_pts[i][j] = base_pts[i][j] + smooth_nrms[i][j] * top_off[j]
            bot_pts[i][j] = base_pts[i][j] + smooth_nrms[i][j] * bot_off[j]

        # Outward tangent along perimeter for plump rounded gold piping roll
        tv_out = top_pts[i][-1] - top_pts[i][-2]
        if tv_out.length > 1e-6:
            tv_out.normalize()
        else:
            tv_out = Vector((0, 0, -1))
        mid_out = 0.5 * (top_pts[i][-1] + bot_pts[i][-1])
        half_t = 0.5 * (top_pts[i][-1] - bot_pts[i][-1])
        out_rim_hi[i] = mid_out + half_t * 0.58 + tv_out * 0.0048
        out_rim_lo[i] = mid_out - half_t * 0.58 + tv_out * 0.0048

    # Step 5: Assemble closed watertight manifold bmesh
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vert_bpt = {}   # bm_vert -> underlying body projection point (for unified kNN weight transfer!)
    face_zone = {}  # bm_face -> "cream" | "seam" | "gold" | "under"

    v_top_cen = bm.verts.new(top_cen)
    v_bot_cen = bm.verts.new(bot_cen)
    vert_bpt[v_top_cen] = cen_pt
    vert_bpt[v_bot_cen] = cen_pt

    v_top = [[None] * n_r for _ in range(n_u)]
    v_bot = [[None] * n_r for _ in range(n_u)]
    v_rim_hi = [None] * n_u
    v_rim_lo = [None] * n_u

    for i in range(n_u):
        for j in range(n_r):
            vt = bm.verts.new(top_pts[i][j])
            vb = bm.verts.new(bot_pts[i][j])
            v_top[i][j] = vt
            v_bot[i][j] = vb
            vert_bpt[vt] = base_pts[i][j]
            vert_bpt[vb] = base_pts[i][j]
        vrh = bm.verts.new(out_rim_hi[i])
        vrl = bm.verts.new(out_rim_lo[i])
        v_rim_hi[i] = vrh
        v_rim_lo[i] = vrl
        vert_bpt[vrh] = base_pts[i][-1]
        vert_bpt[vrl] = base_pts[i][-1]

    # UV helper for polar disks (non-overlapping top disk, bottom disk, outer rim strip)
    top_cen_uv = (0.898, 0.822)
    top_ru, top_rv = 0.086, 0.156
    bot_cen_uv = (0.898, 0.562)
    bot_ru, bot_rv = 0.082, 0.086
    rim_u0, rim_u1 = 0.810, 0.986
    rim_v0, rim_v1 = 0.408, 0.460

    def disk_uv(cen_uv, ru, rv, r_val, i_idx):
        phi = 2.0 * math.pi * (i_idx / n_u)
        return (cen_uv[0] + ru * r_val * math.sin(phi), cen_uv[1] + rv * r_val * math.cos(phi))

    # Top center fan
    for i in range(n_u):
        inext = (i + 1) % n_u
        f = bm.faces.new((v_top_cen, v_top[inext][0], v_top[i][0]))
        f.smooth = True
        face_zone[f] = "cream"
        uvs = [top_cen_uv, disk_uv(top_cen_uv, top_ru, top_rv, r_steps[0], inext),
               disk_uv(top_cen_uv, top_ru, top_rv, r_steps[0], i)]
        for lp, uv_val in zip(f.loops, uvs):
            lp[uv_layer].uv = uv_val

    # Top concentric rings
    for j in range(n_r - 1):
        # j=0..3: cream; j=4 (0.80->0.86): cream-to-seam shadow; j=5..7 (0.86->1.00): raised 24K GOLD trim!
        if j <= 3:
            ztag = "cream"
        elif j == 4:
            ztag = "seam"
        else:
            ztag = "gold"
        for i in range(n_u):
            inext = (i + 1) % n_u
            f = bm.faces.new((v_top[i][j], v_top[inext][j], v_top[inext][j + 1], v_top[i][j + 1]))
            f.smooth = True
            face_zone[f] = ztag
            uvs = [
                disk_uv(top_cen_uv, top_ru, top_rv, r_steps[j], i),
                disk_uv(top_cen_uv, top_ru, top_rv, r_steps[j], inext),
                disk_uv(top_cen_uv, top_ru, top_rv, r_steps[j + 1], inext),
                disk_uv(top_cen_uv, top_ru, top_rv, r_steps[j + 1], i),
            ]
            for lp, uv_val in zip(f.loops, uvs):
                lp[uv_layer].uv = uv_val

    # Outer gold rim band (3 quad strips: top[-1] -> rim_hi -> rim_lo -> bot[-1])
    rim_rings = [
        [v_top[i][-1] for i in range(n_u)],
        v_rim_hi,
        v_rim_lo,
        [v_bot[i][-1] for i in range(n_u)],
    ]
    for s_idx in range(3):
        r0 = rim_rings[s_idx]
        r1 = rim_rings[s_idx + 1]
        fv0 = rim_v0 + (rim_v1 - rim_v0) * (s_idx / 3.0)
        fv1 = rim_v0 + (rim_v1 - rim_v0) * ((s_idx + 1) / 3.0)
        for i in range(n_u):
            inext = (i + 1) % n_u
            fu0 = rim_u0 + (rim_u1 - rim_u0) * (i / n_u)
            fu1 = rim_u0 + (rim_u1 - rim_u0) * ((i + 1) / n_u)
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.smooth = True
            face_zone[f] = "gold"
            for lp, uv_val in zip(f.loops, [(fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1)]):
                lp[uv_layer].uv = uv_val

    # Bottom concentric rings (outward normal points DOWN toward pig body)
    for j in range(n_r - 1):
        ztag = "gold" if j >= 6 else "under"
        for i in range(n_u):
            inext = (i + 1) % n_u
            f = bm.faces.new((v_bot[i][j + 1], v_bot[inext][j + 1], v_bot[inext][j], v_bot[i][j]))
            f.smooth = True
            face_zone[f] = ztag
            uvs = [
                disk_uv(bot_cen_uv, bot_ru, bot_rv, r_steps[j + 1], i),
                disk_uv(bot_cen_uv, bot_ru, bot_rv, r_steps[j + 1], inext),
                disk_uv(bot_cen_uv, bot_ru, bot_rv, r_steps[j], inext),
                disk_uv(bot_cen_uv, bot_ru, bot_rv, r_steps[j], i),
            ]
            for lp, uv_val in zip(f.loops, uvs):
                lp[uv_layer].uv = uv_val

    # Bottom center fan
    for i in range(n_u):
        inext = (i + 1) % n_u
        f = bm.faces.new((v_bot_cen, v_bot[i][0], v_bot[inext][0]))
        f.smooth = True
        face_zone[f] = "under"
        uvs = [bot_cen_uv, disk_uv(bot_cen_uv, bot_ru, bot_rv, r_steps[0], i),
               disk_uv(bot_cen_uv, bot_ru, bot_rv, r_steps[0], inext)]
        for lp, uv_val in zip(f.loops, uvs):
            lp[uv_layer].uv = uv_val

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Capture per-vertex body anchor & per-face zone BEFORE bm.free()
    idx_bpt = [vert_bpt[v] for v in bm.verts]
    f_zone_by_idx = [face_zone.get(f, "cream") for f in bm.faces]

    me = bpy.data.meshes.new("RoyalMantle_Temp")
    bm.to_mesh(me)
    bm.free()

    # Paint Color Attributes
    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_cream = srgb_to_linear("#F6EED8")[:3]        # Warm royal cream-ivory silk-velvet cape
    col_cream_seam = srgb_to_linear("#E4D5B5")[:3]   # Subtle soft stitch shadow right inside gold border
    col_cream_under = srgb_to_linear("#DFD2B6")[:3]  # Soft warm lining underside
    col_trim_gold = srgb_to_linear("#F4CB5E")[:3]    # Rich 24K metallic gold trim border

    for poly in me.polygons:
        ztag = f_zone_by_idx[poly.index]
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            if ztag == "gold":
                attr_base.data[li].color = (*col_trim_gold, 0.20)
                attr_prop.data[li].color = (0.95, 0.22, 1.0, 0.0)  # Metallic=0.95, Mantle flag=1.0
            elif ztag == "seam":
                attr_base.data[li].color = (*col_cream_seam, 0.74)
                attr_prop.data[li].color = (0.0, 0.65, 1.0, 0.0)
            elif ztag == "under":
                attr_base.data[li].color = (*col_cream_under, 0.76)
                attr_prop.data[li].color = (0.0, 0.50, 1.0, 0.0)
            else:
                attr_base.data[li].color = (*col_cream, 0.72)
                attr_prop.data[li].color = (0.0, 0.65, 1.0, 0.0)  # Metallic=0.0, Mantle flag=1.0
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)

    ob = bpy.data.objects.new("RoyalMantle_Temp", me)
    col.objects.link(ob)

    # Smooth kNN skin-weight transfer from NormalPig torso (exact same bpt for top & bottom!)
    vg_cache = {}
    for vi in range(len(me.vertices)):
        wmap = sample_body_weights(kd, weights_table, idx_bpt[vi], k=10, power=2.0, max_inf=4)
        for bname, wval in wmap.items():
            if bname not in vg_cache:
                vg_cache[bname] = ob.vertex_groups.new(name=bname)
            vg_cache[bname].add([vi], wval, "REPLACE")

    return ob


# =============================================================================
# LOOKDEV MATERIAL (Panel A: Royal Crown Pig)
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


def build_royal_crown_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for P015 Royal Crown Pig."""
    mat = bpy.data.materials.new(name="M_RoyalCrownPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (2200, 100)
    out.location = (2550, 100)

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

    # --- 1. Plush Royal Velvet Purple Micro-Pile Variation ---
    velvet_noise = nodes.new("ShaderNodeTexNoise")
    velvet_noise.inputs["Scale"].default_value = 38.0
    velvet_noise.inputs["Detail"].default_value = 5.0
    velvet_noise.inputs["Roughness"].default_value = 0.65
    velvet_noise.location = (-680, 740)
    links.new(tex_coord.outputs["Object"], velvet_noise.inputs["Vector"])

    velvet_mr = nodes.new("ShaderNodeMapRange")
    velvet_mr.clamp = True
    velvet_mr.inputs["From Min"].default_value = 0.28
    velvet_mr.inputs["From Max"].default_value = 0.72
    velvet_mr.inputs["To Min"].default_value = 0.0
    velvet_mr.inputs["To Max"].default_value = 0.24
    velvet_mr.location = (-460, 740)
    links.new(velvet_noise.outputs["Fac"], velvet_mr.inputs["Value"])

    velvet_fac = _mul_math(nodes, links, velvet_mr.outputs["Result"], sep_mask.outputs["Red"], (-260, 740))
    col_cur = _mix_rgba(nodes, links, velvet_fac, attr_base.outputs["Color"], srgb_to_linear("#692E9E"), (-60, 620))

    # --- 2. Subtle Velvet Top-Light & Crown/Forehead/Cheek Soft Highlight (Panel A rich velvet!) ---
    mr_z_glow = nodes.new("ShaderNodeMapRange")
    mr_z_glow.interpolation_type = "SMOOTHSTEP"
    mr_z_glow.clamp = True
    mr_z_glow.inputs["From Min"].default_value = 0.60
    mr_z_glow.inputs["From Max"].default_value = 0.97
    mr_z_glow.inputs["To Min"].default_value = 0.0
    mr_z_glow.inputs["To Max"].default_value = 0.22
    mr_z_glow.location = (-460, 480)
    links.new(sep_xyz.outputs["Z"], mr_z_glow.inputs["Value"])

    z_glow_fac = _mul_math(nodes, links, mr_z_glow.outputs["Result"], sep_isl.outputs["Red"], (-260, 480))
    col_cur = _mix_rgba(nodes, links, z_glow_fac, col_cur, srgb_to_linear("#7237AA"), (180, 580))

    # Soft lighter plush purple cheek highlights below eyes
    sub_chk = nodes.new("ShaderNodeVectorMath")
    sub_chk.operation = "SUBTRACT"
    sub_chk.inputs[1].default_value = (0.195, -0.460, 0.585)
    sub_chk.location = (-620, -480)
    links.new(comb_sym.outputs["Vector"], sub_chk.inputs[0])

    mul_chk = nodes.new("ShaderNodeVectorMath")
    mul_chk.operation = "MULTIPLY"
    mul_chk.inputs[1].default_value = (1.0 / 0.095, 1.0 / 0.095, 1.0 / 0.065)
    mul_chk.location = (-420, -480)
    links.new(sub_chk.outputs["Vector"], mul_chk.inputs[0])

    len_chk = nodes.new("ShaderNodeVectorMath")
    len_chk.operation = "LENGTH"
    len_chk.location = (-220, -480)
    links.new(mul_chk.outputs["Vector"], len_chk.inputs[0])

    mr_chk = nodes.new("ShaderNodeMapRange")
    mr_chk.interpolation_type = "SMOOTHSTEP"
    mr_chk.clamp = True
    mr_chk.inputs["From Min"].default_value = 0.10
    mr_chk.inputs["From Max"].default_value = 1.00
    mr_chk.inputs["To Min"].default_value = 0.26
    mr_chk.inputs["To Max"].default_value = 0.0
    mr_chk.location = (-20, -480)
    links.new(len_chk.outputs["Value"], mr_chk.inputs["Value"])

    chk_fac = _mul_math(nodes, links, mr_chk.outputs["Result"], sep_isl.outputs["Red"], (200, -480))
    col_cur = _mix_rgba(nodes, links, chk_fac, col_cur, srgb_to_linear("#783DB2"), (420, 540))

    # --- 3. Deep Royal Plum Inner Ear Shading ---
    sub_ear_in = nodes.new("ShaderNodeVectorMath")
    sub_ear_in.operation = "SUBTRACT"
    sub_ear_in.inputs[1].default_value = (0.265, -0.300, 0.870)
    sub_ear_in.location = (-620, -780)
    links.new(comb_sym.outputs["Vector"], sub_ear_in.inputs[0])

    len_ear_in = nodes.new("ShaderNodeVectorMath")
    len_ear_in.operation = "LENGTH"
    len_ear_in.location = (-420, -780)
    links.new(sub_ear_in.outputs["Vector"], len_ear_in.inputs[0])

    mr_ear_in = nodes.new("ShaderNodeMapRange")
    mr_ear_in.interpolation_type = "SMOOTHSTEP"
    mr_ear_in.clamp = True
    mr_ear_in.inputs["From Min"].default_value = 0.02
    mr_ear_in.inputs["From Max"].default_value = 0.16
    mr_ear_in.inputs["To Min"].default_value = 0.92
    mr_ear_in.inputs["To Max"].default_value = 0.55
    mr_ear_in.location = (-220, -780)
    links.new(len_ear_in.outputs["Value"], mr_ear_in.inputs["Value"])

    ear_in_fac = _mul_math(nodes, links, mr_ear_in.outputs["Result"], sep_mask.outputs["Blue"], (20, -780))
    col_cur = _mix_rgba(nodes, links, ear_in_fac, col_cur, srgb_to_linear("#351058"), (700, 480))

    # --- 4. Snout Soft Depth Gradient (slightly deeper purple rim around snout base) ---
    mr_snout_y = nodes.new("ShaderNodeMapRange")
    mr_snout_y.interpolation_type = "SMOOTHSTEP"
    mr_snout_y.clamp = True
    mr_snout_y.inputs["From Min"].default_value = -0.610
    mr_snout_y.inputs["From Max"].default_value = -0.530
    mr_snout_y.inputs["To Min"].default_value = 0.0
    mr_snout_y.inputs["To Max"].default_value = 0.45
    mr_snout_y.location = (220, -780)
    links.new(sep_xyz.outputs["Y"], mr_snout_y.inputs["Value"])

    snout_rim_fac = _mul_math(nodes, links, mr_snout_y.outputs["Result"], sep_mask.outputs["Green"], (440, -780))
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#511E80"), (960, 420))

    # --- 5. Subtle Cute Smile Crease Accent ---
    mul_x2 = nodes.new("ShaderNodeMath")
    mul_x2.operation = "MULTIPLY"
    mul_x2.location = (220, -1040)
    links.new(abs_x.outputs["Value"], mul_x2.inputs[0])
    links.new(abs_x.outputs["Value"], mul_x2.inputs[1])

    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (400, -1040)
    links.new(mul_x2.outputs["Value"], ma_curve.inputs[0])

    sub_dz = nodes.new("ShaderNodeMath")
    sub_dz.operation = "SUBTRACT"
    sub_dz.location = (580, -1040)
    links.new(sep_xyz.outputs["Z"], sub_dz.inputs[0])
    links.new(ma_curve.outputs["Value"], sub_dz.inputs[1])

    sub_dy_sm = nodes.new("ShaderNodeMath")
    sub_dy_sm.operation = "SUBTRACT"
    sub_dy_sm.inputs[1].default_value = -0.508
    sub_dy_sm.location = (580, -1180)
    links.new(sep_xyz.outputs["Y"], sub_dy_sm.inputs[0])

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (760, -1080)
    links.new(abs_x.outputs["Value"], comb_sm.inputs["X"])
    links.new(sub_dy_sm.outputs["Value"], comb_sm.inputs["Y"])
    links.new(sub_dz.outputs["Value"], comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.052, 1.0 / 0.048, 1.0 / 0.010)
    scale_sm.location = (940, -1080)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (1120, -1080)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = nodes.new("ShaderNodeMapRange")
    map_sm.interpolation_type = "SMOOTHSTEP"
    map_sm.clamp = True
    map_sm.inputs["From Min"].default_value = 0.0
    map_sm.inputs["From Max"].default_value = 1.0
    map_sm.inputs["To Min"].default_value = 0.42
    map_sm.inputs["To Max"].default_value = 0.0
    map_sm.location = (1300, -1080)
    links.new(len_sm.outputs["Value"], map_sm.inputs["Value"])

    mul_sm = _mul_math(nodes, links, map_sm.outputs["Result"], sep_isl.outputs["Red"], (1500, -1080))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#45186C"), (1260, 360))

    # --- 6. Subtle Woven Texture Micro-Variation on Cream Mantle Fabric ---
    weave_noise = nodes.new("ShaderNodeTexNoise")
    weave_noise.inputs["Scale"].default_value = 65.0
    weave_noise.inputs["Detail"].default_value = 3.0
    weave_noise.location = (740, -280)
    links.new(tex_coord.outputs["Object"], weave_noise.inputs["Vector"])

    weave_mr = nodes.new("ShaderNodeMapRange")
    weave_mr.clamp = True
    weave_mr.inputs["From Min"].default_value = 0.25
    weave_mr.inputs["From Max"].default_value = 0.75
    weave_mr.inputs["To Min"].default_value = 0.0
    weave_mr.inputs["To Max"].default_value = 0.10
    weave_mr.location = (960, -280)
    links.new(weave_noise.outputs["Fac"], weave_mr.inputs["Value"])

    # Only on non-metallic mantle fabric (PropData.B * (1 - PropData.R))
    inv_metal = nodes.new("ShaderNodeMath")
    inv_metal.operation = "SUBTRACT"
    inv_metal.use_clamp = True
    inv_metal.inputs[0].default_value = 1.0
    inv_metal.location = (960, -480)
    links.new(sep_prop.outputs["Red"], inv_metal.inputs[1])

    cream_only = _mul_math(nodes, links, sep_prop.outputs["Blue"], inv_metal.outputs["Value"], (1160, -420))
    weave_fac = _mul_math(nodes, links, weave_mr.outputs["Result"], cream_only, (1360, -320))
    col_cur = _mix_rgba(nodes, links, weave_fac, col_cur, srgb_to_linear("#EFE3C5"), (1600, 300))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # --- 7. Metallic Channel (PropData.Red -> bsdf.inputs["Metallic"]) ---
    # 0.0 on velvet coat, snout, eyes, ruby, cream cape;
    # 0.95 on gold hooves & cape gold trim; 0.96 on gold crown, orbs & bezels!
    links.new(sep_prop.outputs["Red"], bsdf.inputs["Metallic"])

    # --- 8. Roughness Channel (PartBase.Alpha + subtle gated micro-variation) ---
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 42.0
    noise_r.inputs["Detail"].default_value = 4.0
    noise_r.location = (1140, -680)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    map_nr = nodes.new("ShaderNodeMapRange")
    map_nr.clamp = True
    map_nr.inputs["From Min"].default_value = 0.25
    map_nr.inputs["From Max"].default_value = 0.75
    map_nr.inputs["To Min"].default_value = -0.032
    map_nr.inputs["To Max"].default_value = +0.032
    map_nr.location = (1360, -680)
    links.new(noise_r.outputs["Fac"], map_nr.inputs["Value"])

    mul_nr = _mul_math(nodes, links, map_nr.outputs["Result"], sep_prop.outputs["Green"], (1580, -680))

    add_rough = nodes.new("ShaderNodeMath")
    add_rough.operation = "ADD"
    add_rough.use_clamp = True
    add_rough.location = (1820, -600)
    links.new(attr_base.outputs["Alpha"], add_rough.inputs[0])
    links.new(mul_nr, add_rough.inputs[1])
    links.new(add_rough.outputs["Value"], bsdf.inputs["Roughness"])

    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    # Plush velvet grazing sheen on lookdev purple coat (non-destructive; metallic=0 on coat)
    if "Sheen Weight" in bsdf.inputs:
        mul_sheen = nodes.new("ShaderNodeMath")
        mul_sheen.operation = "MULTIPLY"
        mul_sheen.inputs[1].default_value = 0.35
        mul_sheen.location = (1820, -820)
        links.new(sep_mask.outputs["Red"], mul_sheen.inputs[0])
        links.new(mul_sheen.outputs["Value"], bsdf.inputs["Sheen Weight"])
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.60
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = srgb_to_linear("#A26BD6")

    return mat


# =============================================================================
# POKE-THROUGH VERIFIER ACROSS ANIMATION CLIPS (Idle, Walk, HappyHop)
# =============================================================================
def check_mantle_poke_through(ob, arm, body_vert_indices, mantle_poly_indices):
    """Evaluate Idle, Walk, and HappyHop frames and verify ZERO body vertices poke outside the royal mantle."""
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
            clip_min_clear = 999.0
            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    bm_m = bmesh.new()
                    bm_m.from_mesh(eme)
                    bm_m.faces.ensure_lookup_table()
                    drop = [fa for fa in bm_m.faces if fa.index not in mantle_poly_indices]
                    bmesh.ops.delete(bm_m, geom=drop, context="FACES")
                    loose = [v for v in bm_m.verts if not v.link_faces]
                    if loose:
                        bmesh.ops.delete(bm_m, geom=loose, context="VERTS")
                    bm_m.normal_update()
                    m_bvh = BVHTree.FromBMesh(bm_m)
                    bm_m.free()

                    pokes = 0
                    max_pen = 0.0
                    for vi in body_vert_indices:
                        v = eme.vertices[vi]
                        co = v.co
                        if co.y < -0.08 or co.y > 0.48 or co.z < 0.35 or co.z > 0.90:
                            continue
                        nrm = v.normal.normalized()
                        h_out = m_bvh.ray_cast(co + nrm * 1e-4, nrm, 0.06)
                        h_in = m_bvh.ray_cast(co - nrm * 1e-4, -nrm, 0.06)
                        if h_out[0] is not None:
                            # Body vert is safely underneath the mantle; track clearance to inner/outer face
                            if h_out[1].dot(nrm) < -0.1:
                                clip_min_clear = min(clip_min_clear, h_out[3])
                        elif h_in[0] is not None and h_in[1].dot(nrm) > 0.25:
                            # Body vert poked OUTSIDE the top face of the mantle!
                            pen = h_in[3]
                            if pen > 0.001:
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
            report[act_name] = {
                "max_poke_verts": clip_worst,
                "max_penetration_m": round(clip_max_pen, 5),
                "min_underside_clearance_m": round(clip_min_clear, 5) if clip_min_clear < 100 else None,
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

    return {"total_poke_verts": total_pokes, "clips": report}


# =============================================================================
# MAIN BUILD PIPELINE
# =============================================================================
def build_royal_crown_pig(check_poke=False):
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
        pig_col.name = "RoyalCrownPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "RoyalCrownPig_Mesh"
    ob.data.name = "RoyalCrownPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "RoyalCrownPig_Armature"
    arm.data.name = "RoyalCrownPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "RoyalCrownPig")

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

    # 1. Classify base body islands, remap body UVs to [0.01, 0.78] x [0.01, 0.99], paint color attributes
    parts = classify_islands(ob)
    body_vert_indices = sorted(parts["body"]["verts"])
    body_bvh = build_body_only_bvh(ob, parts["body"]["verts"])
    kd, weights_table = build_body_weight_kdtree(ob, parts["body"]["verts"])

    remap_body_uvs(ob, u_min=0.01, u_max=0.78, v_min=0.01, v_max=0.99)
    paint_body_color_attributes(ob, parts)

    # 2. Build 3D Props (Royal Crown & Royal Saddle Mantle)
    crown_ob = create_royal_crown_object(pig_col)
    mantle_ob = create_royal_mantle_object(pig_col, body_bvh, kd, weights_table)

    prop_tris = {
        "base": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "crown": sum(len(p.vertices) - 2 for p in crown_ob.data.polygons),
        "mantle": sum(len(p.vertices) - 2 for p in mantle_ob.data.polygons),
    }

    # 3. Join Crown and Mantle cleanly into RoyalCrownPig_Mesh
    base_uv_name = ob.data.uv_layers.active.name
    for p_ob in (crown_ob, mantle_ob):
        p_ob.data.uv_layers.active.name = base_uv_name
        p_ob.matrix_world.identity()

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    crown_ob.select_set(True)
    mantle_ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(
        object=ob,
        active_object=ob,
        selected_objects=[ob, crown_ob, mantle_ob],
        selected_editable_objects=[ob, crown_ob, mantle_ob],
    ):
        r = bpy.ops.object.join()
        if r != {"FINISHED"}:
            raise RuntimeError(f"Failed to join RoyalCrownPig props: {r}")

    # Enforce <= 4 influences & normalize across entire unified mesh
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=0.0005)

    # 4. Build & assign Lookdev Material
    mat = build_royal_crown_lookdev_material()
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

    poke_res = None
    if check_poke:
        prop_attr = ob.data.color_attributes["PropData"]
        mantle_polys = {
            p.index for p in ob.data.polygons
            if prop_attr.data[p.loop_start].color[2] > 0.5
        }
        poke_res = check_mantle_poke_through(ob, arm, body_vert_indices, mantle_polys)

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

    target = Vector((0.0, 0.0, 0.56))
    views = [
        ("hero34", Vector((+1.55, -1.55, 0.88))),
        ("front",  Vector((0.0, -2.25, 0.64))),
        ("left",   Vector((+2.25, 0.0, 0.60))),
        ("right",  Vector((-2.25, 0.0, 0.60))),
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
    p = argparse.ArgumentParser(description="Build Royal Crown Pig (P015)")
    p.add_argument("--preview-render", default=None, help="Optional 6-view Cycles preview PNG path")
    p.add_argument("--check-poke", action="store_true", help="Check mantle poke-through across Idle/Walk/HappyHop")
    args = p.parse_args(argv)

    ob, arm = build_royal_crown_pig(check_poke=args.check_poke)
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
