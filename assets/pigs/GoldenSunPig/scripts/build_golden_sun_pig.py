"""Build Golden Sun Pig (P019 / หมูสุริยันทองคำ) from P001 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 base body proportions, 24-bone armature (`GoldenSunPig_Armature`),
skin weights, hoof soles at exact minZ = 0.0000, and 3 looping 30fps actions
(`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Matches Concept Sheet `05_Legendary_Pig_Options.png` Panel A (Golden Sun):
  1. Body, Hooves, Snout & Eyes:
     - Body & Ears: 24K brushed gold (Metallic ~0.94, Roughness ~0.22-0.30, warm luminous
       golden F0 reflectance with subtle fine directional brushed sheen + micro-bump).
     - Hooves: Bright polished 24K gold (Metallic ~0.98, Roughness ~0.12-0.16) with crisp
       burnished rim separation at the upper hoof collar.
     - Snout: Glossy ruby crimson red (Metallic 0.0, Roughness ~0.08-0.12) with deeper
       ruby-crimson nostrils.
     - Eyes: Glossy jet-black (Metallic 0.0, Roughness ~0.07).
  2. 3D Sunburst Halo / Crest (`Head` bone, 100% rigid weight):
     - Upright arched golden halo ring resting solidly behind/between the ears on the upper
       crown, adorned with 9 sharp radiating sun rays/spikes (tallest central top ray +
       graceful symmetric radiating rays around the arch per Panel A).
     - Sculpted raised beveled 24K metallic gold outer/inner borders cradling luminous warm
       cream-white / pale-gold inner core faces on both front and back.
  3. 3D Golden-White Feathered Angel Wings Left & Right (`Spine` bone, 100% rigid weight):
     - Symmetric pair of swept-up multi-layered feathered angel wings attached solidly to
       the upper back/flanks (zero floating gap, zero ear/halo/tail collision).
     - Ornate embossed metallic gold spiral scroll ornament at each wing root
       (`ลายขดทองโคนปีก`) flowing seamlessly into the S-curved golden leading-edge spar.
     - Multi-tiered sculpted ivory/pearl-white feather vanes (6 sweeping primaries + 4
       layered secondary coverts per wing), each framed with 3D raised metallic gold
       perimeter borders (`ขอบลายเส้นทองเมทัลลิก`) faithfully matching Panel A.

Single unified skinned mesh (`GoldenSunPig_Mesh`, < 20,000 tris, 1 material, single
non-overlapping 2K UV atlas: base pig in U in [0.01, 0.72], halo & wings in U in [0.74, 0.99]).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_golden_sun_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_golden_sun_pig.py -- --preview-render preview.png --check-clearance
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

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "GoldenSunPig")
OUT_BLEND = os.path.join(OUT_DIR, "GoldenSunPig.blend")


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


def remap_body_uvs(ob, u_min=0.010, u_max=0.720, v_min=0.010, v_max=0.990):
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
    """Paint Face-Corner Color Attributes on base pig body before joining 3D props.

    Unified Color Attribute Schema across base body + all 3D props:
      - PartBase   : RGB = linear base albedo, A = base roughness
      - PartMask   : R = 24K brushed gold body/ears/tail (drives fine directional brushed grain),
                     G = glossy ruby snout outer face,
                     B = inner ear warm burnished gold hollow,
                     A = 1.0 on polished gold hooves (drives upper hoof rim accent)
      - IslandMask : R = body, G = ear_l, B = ear_r, A = tail
      - PropData   : R = Metallic (0.0 dielectric; 0.94 brushed gold body; 0.96 halo/wing gold; 0.98 polished hooves),
                     G = brushed/micro roughness variation gate,
                     B = prop ID (0.0 = base pig, 0.35 = halo, 0.70 = left wing, 1.0 = right wing),
                     A = special prop shading flag (0.0 = standard, 0.5 = ivory feather/halo core, 1.0 = wing spiral groove)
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

    # Panel A: Golden Sun Pig palette (rich warm 24K gold F0 reflectance + deep ruby crimson snout!)
    col_gold_body = srgb_to_linear("#F1C446")[:3]   # Rich warm 24K brushed gold
    col_hoof_gold = srgb_to_linear("#FFE27A")[:3]   # Bright mirror-polished 24K gold hooves
    col_snout_ruby = srgb_to_linear("#EC7488")[:3]  # Glossy soft rosy coral-pink / rose-ruby snout (Panel A!)
    col_nostril = srgb_to_linear("#8F344A")[:3]     # Warm deep berry-rose inner nostrils (soft, never harsh dark red)
    col_eye = srgb_to_linear("#0B0709")[:3]         # Glossy obsidian-black eyes

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.07)
            mask = (0.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
            prop = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof_gold, 0.13)
            mask = (0.0, 0.0, 0.0, 1.0)  # A = 1.0 hoof collar shading
            isl = (0.0, 0.0, 0.0, 0.0)
            prop = (0.98, 0.14, 0.0, 0.0)  # Metallic = 0.98, Roughness ~0.12-0.16
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout_ruby, 0.115) # Glossy rosy-ruby snout (~0.10-0.14)
                mask = (0.0, 1.0, 0.0, 0.0)
                prop = (0.0, 0.10, 0.0, 0.0)
            else:
                base = (*col_nostril, 0.22)     # Soft berry-rose nostrils
                mask = (0.0, 0.0, 0.0, 0.0)
                prop = (0.0, 0.12, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*col_gold_body, 0.28 if is_inner else 0.25)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)
            isl = (0.0, 1.0, 0.0, 0.0)
            prop = (0.94, 0.85, 0.0, 0.0)
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_gold_body, 0.28 if is_inner else 0.25)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 0.0)
            isl = (0.0, 0.0, 1.0, 0.0)
            prop = (0.94, 0.85, 0.0, 0.0)
        elif v0 in tail_v:
            base = (*col_gold_body, 0.24)
            mask = (1.0, 0.0, 0.0, 0.0)
            isl = (0.0, 0.0, 0.0, 1.0)
            prop = (0.94, 0.70, 0.0, 0.0)
        else:
            base = (*col_gold_body, 0.255)
            mask = (1.0, 0.0, 0.0, 0.0)  # R = brushed 24K gold body!
            isl = (1.0, 0.0, 0.0, 0.0)
            prop = (0.94, 1.00, 0.0, 0.0)  # Metallic = 0.94, full brushed micro-grain!

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            attr_prop.data[li].color = prop

    me.update()


# =============================================================================
# 3D PROP 1: SUNBURST HALO / CREST (Head bone, 100% rigid weight)
# =============================================================================
def _add_sunburst_ray(bm, uv_layer, origin, rot_mat, theta_deg, r_base, ray_len, half_w,
                      uv_front_box, uv_back_box, face_tags):
    """Build a watertight 3D sculpted radiating sun ray with raised beveled gold edges
    and luminous cream-white recessed/faceted front & back inner core triangles.

    Each ray embeds ~14mm into the outer halo arch so attachment is solid (0 floating).
    """
    th = math.radians(theta_deg)
    # Local halo plane: X = sin(th), Z = cos(th), Y = normal (front = -Y, back = +Y)
    rad_dir = Vector((math.sin(th), 0.0, math.cos(th)))
    tan_dir = Vector((math.cos(th), 0.0, -math.sin(th)))
    nrm_dir = Vector((0.0, -1.0, 0.0))  # Front facing toward pig face (-Y)

    def to_world(r_off, w_off, n_off):
        loc = rad_dir * (r_base + r_off) + tan_dir * w_off + nrm_dir * n_off
        return origin + rot_mat @ loc

    # 3 lengthwise rings from embedded root (r_off = 0) to near tip (r_off = 0.95*ray_len)
    # plus a crisp sharp-beveled apex pair (tiny non-degenerate tip bevel)
    # Cross-section at each station (8 verts around closed blade loop):
    #   0: left outer sharp gold edge       (-w, 0)
    #   1: front-left raised gold rim crest (-w*0.66, +t_rim)
    #   2: front-right raised gold rim      (+w*0.66, +t_rim)
    #   3: right outer sharp gold edge      (+w, 0)
    #   4: back-right raised gold rim       (+w*0.66, -t_rim)
    #   5: back-left raised gold rim        (-w*0.66, -t_rim)
    # Wait: to get a distinct recessed cream-white core framed by raised gold borders on BOTH
    # front & back, use 10 verts around the loop:
    #   0: left outer gold edge             (-w, 0)
    #   1: front-left raised gold crest     (-w*0.76, +t_rim)
    #   2: front-left core edge             (-w*0.56, +t_core)
    #   3: front-right core edge            (+w*0.56, +t_core)
    #   4: front-right raised gold crest    (+w*0.76, +t_rim)
    #   5: right outer gold edge            (+w, 0)
    #   6: back-right raised gold crest     (+w*0.76, -t_rim)
    #   7: back-right core edge             (+w*0.56, -t_core)
    #   8: back-left core edge              (-w*0.56, -t_core)
    #   9: back-left raised gold crest      (-w*0.76, -t_rim)
    # Faces 2->3 (front) and 7->8 (back) on the lower 78% of the ray are LUMINOUS CREAM-WHITE!
    # All outer beveled borders + tip section are 24K METALLIC GOLD!
    stations = [
        # (u_frac, w_scale, t_rim, t_core, core_w_frac)
        (0.00, 1.02, 0.0115, 0.0085, 0.62),   # 0: deeply embedded inside halo ring
        (0.14, 0.95, 0.0124, 0.0090, 0.64),   # 1: emerging proudly from halo outer rim
        (0.48, 0.58, 0.0098, 0.0072, 0.58),   # 2: mid blade
        (0.78, 0.25, 0.0066, 0.0048, 0.42),   # 3: upper blade (end of white core inlay)
        (0.96, 0.07, 0.0036, 0.0028, 0.28),   # 4: sharp tapered golden tip collar
    ]

    rings = []
    ring_uv_f = []  # front planar uvs (u_w in [0..1], v_r in [0..1])
    for u_f, ws, tr, tc, cwf in stations:
        w = half_w * ws
        r_off = u_f * ray_len
        pts_spec = [
            (-w,          0.0),
            (-w * 0.82,   +tr),
            (-w * cwf,    +tc),
            (+w * cwf,    +tc),
            (+w * 0.82,   +tr),
            (+w,          0.0),
            (+w * 0.82,   -tr),
            (+w * cwf,    -tc),
            (-w * cwf,    -tc),
            (-w * 0.82,   -tr),
        ]
        ring = [bm.verts.new(to_world(r_off, wx, nx)) for wx, nx in pts_spec]
        rings.append(ring)
        # Normalized planar coordinates for clean non-overlapping front & back UV triangles
        uvs_p = [(0.5 + 0.46 * (wx / max(half_w, 1e-5)), 0.04 + 0.90 * u_f) for wx, _ in pts_spec]
        ring_uv_f.append(uvs_p)

    v_root = bm.verts.new(to_world(-0.005, 0.0, 0.0))
    v_tip = bm.verts.new(to_world(ray_len, 0.0, 0.0))

    def map_uv(up, vp, is_front):
        (u0, u1), (v0, v1) = uv_front_box if is_front else uv_back_box
        return (u0 + up * (u1 - u0), v0 + vp * (v1 - v0))

    n_p = 10
    # Root cap (embedded inside halo ring -> gold)
    for pi in range(n_p):
        pn = (pi + 1) % n_p
        is_f = pi < 5
        f = bm.faces.new((v_root, rings[0][pn], rings[0][pi]))
        f.smooth = False
        face_tags[f] = "halo_gold"
        for lp, uv_val in zip(f.loops, [
            map_uv(0.5, 0.01, is_f),
            map_uv(*ring_uv_f[0][pn], is_f),
            map_uv(*ring_uv_f[0][pi], is_f),
        ]):
            lp[uv_layer].uv = uv_val

    # Body quad strips
    for si in range(len(rings) - 1):
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            is_f = pi < 5
            f = bm.faces.new((rings[si][pi], rings[si][pn], rings[si + 1][pn], rings[si + 1][pi]))
            # Crisp faceted bevels on gold edges, smooth luminous cream-white core!
            is_core = (si < 3) and (pi in (2, 7))
            f.smooth = is_core
            face_tags[f] = "halo_cream" if is_core else "halo_gold"
            for lp, uv_val in zip(f.loops, [
                map_uv(*ring_uv_f[si][pi], is_f),
                map_uv(*ring_uv_f[si][pn], is_f),
                map_uv(*ring_uv_f[si + 1][pn], is_f),
                map_uv(*ring_uv_f[si + 1][pi], is_f),
            ]):
                lp[uv_layer].uv = uv_val

    # Tip apex cap (sharp golden solar tip)
    for pi in range(n_p):
        pn = (pi + 1) % n_p
        is_f = pi < 5
        f = bm.faces.new((rings[-1][pi], rings[-1][pn], v_tip))
        f.smooth = False
        face_tags[f] = "halo_gold"
        for lp, uv_val in zip(f.loops, [
            map_uv(*ring_uv_f[-1][pi], is_f),
            map_uv(*ring_uv_f[-1][pn], is_f),
            map_uv(0.5, 0.98, is_f),
        ]):
            lp[uv_layer].uv = uv_val


def create_sunburst_halo_object(col):
    """Build manifold 3D Sunburst Halo / Crest (arched ring + 9 sharp radiating sun rays).

    Anchored rigidly (100%) to bone `Head`, positioned neatly behind/between the ears
    with deep non-floating embedding into the upper-rear skull dome and zero ear clipping.

    Non-overlapping UV region: U in [0.742, 0.988], V in [0.010, 0.248]:
      - Halo arch ring front strip : U in [0.744, 0.986], V in [0.012, 0.064]
      - Halo arch ring back strip  : U in [0.744, 0.986], V in [0.074, 0.126]
      - 9 Sun rays (front row)     : U in [0.744, 0.986], V in [0.138, 0.186]
      - 9 Sun rays (back row)      : U in [0.744, 0.986], V in [0.196, 0.244]
    """
    # Center placed neatly behind ears with generous HappyHop ear-flap clearance (0 clipping!)
    # Head crown at y=-0.148 is z=0.928 (x=0), z=0.908 (x=0.10), z=0.880 (x=0.15).
    origin = Vector((0.0, -0.146, 0.918))
    # Regal slight -5.5 deg tilt frames the head crown proudly & clears ears even at peak HappyHop flap!
    rot_mat = Euler((math.radians(-5.5), 0.0, 0.0), "XYZ").to_matrix()

    r_in_base = 0.120
    r_out_base = 0.160   # 40 mm bold luminous arch ring!
    n_seg = 40           # Silky smooth circular halo arch!

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    face_tags = {}

    # Continuous closed torus-like ring where the hidden bottom arc (|theta| > 110 deg)
    # gently shrinks in radius and tucks forward inside the upper-rear skull dome
    # (zero poke-out on neck/back, 100% watertight manifold, solid non-floating contact!).
    rings = []
    for s in range(n_seg):
        # theta = 0 at top (+Z), +-pi/2 at left/right (+-X), pi at bottom (-Z, inside skull)
        theta = (2.0 * math.pi * s / n_seg) - math.pi  # [-pi .. +pi)
        abs_th = abs(theta)
        # Smooth inward tuck strictly below the visible arch (|theta| > 110 deg -> hidden inside head)
        if abs_th <= math.radians(110.0):
            tuck = 0.0
        else:
            q = (abs_th - math.radians(110.0)) / (math.pi - math.radians(110.0))
            tuck = 0.5 - 0.5 * math.cos(math.pi * q)

        # Tuck bottom arc smoothly inward into the skull center (stays strictly inside head volume!)
        r_in = r_in_base * (1.0 - 0.56 * tuck)
        r_out = r_out_base * (1.0 - 0.48 * tuck)
        t_rim = 0.0150 * (1.0 - 0.25 * tuck)
        t_core = 0.0110 * (1.0 - 0.25 * tuck)
        border_w = 0.0082 * (1.0 - 0.25 * tuck)

        rad_dir = Vector((math.sin(theta), 0.0, math.cos(theta)))
        nrm_dir = Vector((0.0, -1.0, 0.0))

        # 10-vertex sculpted cross-section with raised beveled metallic gold inner & outer rims
        # framing a recessed luminous warm cream-white center channel on BOTH front & back!
        prof = [
            (r_in,                  0.0),       # 0: inner rim crest (gold)
            (r_in + border_w * 0.55, +t_rim),   # 1: front inner raised gold border crest
            (r_in + border_w,       +t_core),   # 2: front inner gold->cream bevel
            (r_out - border_w,      +t_core),   # 3: front outer cream->gold bevel
            (r_out - border_w * 0.55, +t_rim),  # 4: front outer raised gold border crest
            (r_out,                 0.0),       # 5: outer rim crest (gold)
            (r_out - border_w * 0.55, -t_rim),  # 6: back outer raised gold border crest
            (r_out - border_w,      -t_core),   # 7: back outer cream->gold bevel
            (r_in + border_w,       -t_core),   # 8: back inner gold->cream bevel
            (r_in + border_w * 0.55, -t_rim),   # 9: back inner raised gold border crest
        ]
        ring = []
        for rv, nv in prof:
            loc = rad_dir * rv + nrm_dir * nv
            # Pull hidden bottom arc forward (-Y) so it anchors deep inside skull center (never exits neck!)
            loc.y -= 0.056 * tuck
            ring.append(bm.verts.new(origin + rot_mat @ loc))
        rings.append(ring)

    # Quad strips for halo arch ring -> split cleanly into front strip & back strip UVs
    u0, u1 = 0.744, 0.986
    vf0, vf1 = 0.012, 0.064
    vb0, vb1 = 0.074, 0.126
    n_p = 10
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        tu0 = u0 + (u1 - u0) * (s / n_seg)
        tu1 = u0 + (u1 - u0) * ((s + 1) / n_seg)
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            f = bm.faces.new((rings[s][pi], rings[sn][pi], rings[sn][pn], rings[s][pn]))
            f.smooth = True
            is_core = pi in (2, 7)
            face_tags[f] = "halo_cream" if is_core else "halo_gold"
            if pi < 5:
                q0, q1 = pi / 5.0, (pi + 1) / 5.0
                fv0 = vf0 + (vf1 - vf0) * q0
                fv1 = vf0 + (vf1 - vf0) * q1
            else:
                k = pi - 5
                q0, q1 = k / 5.0, (k + 1) / 5.0
                fv0 = vb0 + (vb1 - vb0) * q0
                fv1 = vb0 + (vb1 - vb0) * q1
            for lp, uv_val in zip(f.loops, [(tu0, fv0), (tu1, fv0), (tu1, fv1), (tu0, fv1)]):
                lp[uv_layer].uv = uv_val

    # 9 Bold Radiating Sun Rays matching Panel A's iconic continuous sunburst crown!
    # Center spire tallest (0 deg), bold wider ray bases hugging the arch rim across +-90 deg!
    ray_specs = [
        # (theta_deg, ray_len, half_w)
        (-90.0, 0.118, 0.0305),
        (-67.5, 0.100, 0.0280),
        (-45.0, 0.128, 0.0315),
        (-22.5, 0.104, 0.0285),
        (  0.0, 0.164, 0.0360),  # Tallest hero central solar spire!
        (+22.5, 0.104, 0.0285),
        (+45.0, 0.128, 0.0315),
        (+67.5, 0.100, 0.0280),
        (+90.0, 0.118, 0.0305),
    ]
    n_rays = len(ray_specs)
    slot_w = (0.986 - 0.744) / n_rays
    pad_u = 0.0045  # >= 9px padding at 2K -> 0 overlap & 0 margin bleed
    for idx, (th_deg, rlen, hw) in enumerate(ray_specs):
        ru0 = 0.744 + idx * slot_w + pad_u * 0.5
        ru1 = 0.744 + (idx + 1) * slot_w - pad_u * 0.5
        _add_sunburst_ray(
            bm, uv_layer,
            origin=origin,
            rot_mat=rot_mat,
            theta_deg=th_deg,
            r_base=r_out_base - 0.016,  # Embedded 16mm into outer halo ring!
            ray_len=rlen + 0.016,
            half_w=hw,
            uv_front_box=((ru0, ru1), (0.138, 0.186)),
            uv_back_box=((ru0, ru1), (0.196, 0.244)),
            face_tags=face_tags,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.faces.ensure_lookup_table()
    f_tag_by_idx = [face_tags.get(f, "halo_gold") for f in bm.faces]

    me = bpy.data.meshes.new("SunburstHalo_Temp")
    bm.to_mesh(me)
    bm.free()

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_halo_gold = srgb_to_linear("#F6CF58")[:3]   # Rich radiant 24K solar gold border
    col_halo_cream = srgb_to_linear("#FFFBEC")[:3]  # Bright luminous warm cream-white inner core!

    for poly in me.polygons:
        tag = f_tag_by_idx[poly.index]
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            if tag == "halo_cream":
                attr_base.data[li].color = (*col_halo_cream, 0.22)
                attr_prop.data[li].color = (0.0, 0.12, 0.35, 0.5)   # Dielectric luminous cream core
            else:
                attr_base.data[li].color = (*col_halo_gold, 0.16)
                attr_prop.data[li].color = (0.96, 0.16, 0.35, 0.0)  # Gleaming 24K metallic gold border
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 0.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)

    ob = bpy.data.objects.new("SunburstHalo_Temp", me)
    col.objects.link(ob)

    # Rigid 1.0 weight to bone `Head`
    vg = ob.vertex_groups.new(name="Head")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    return ob


# =============================================================================
# 3D PROP 2: GOLDEN-WHITE FEATHERED ANGEL WINGS L & R (Spine bone, 100% weight)
# =============================================================================
def _quad_bezier(p0, p1, p2, t):
    u = 1.0 - t
    return (u * u) * p0 + (2.0 * u * t) * p1 + (t * t) * p2


def _quad_bezier_tan(p0, p1, p2, t):
    v = 2.0 * (1.0 - t) * (p1 - p0) + 2.0 * t * (p2 - p1)
    return v.normalized() if v.length > 1e-8 else Vector((0.0, 1.0, 0.0))


def _add_sculpted_feather(
    bm, uv_layer, p0, p1, p2, wing_nrm, max_half_w, max_thick,
    uv_outer_box, uv_inner_box, face_tags, n_len=7, side_sign=1.0,
):
    """Add a closed watertight 3D curved angel feather with raised beveled metallic gold
    perimeter border and plump pearl-white inner vane on BOTH outer and inner faces.

    Cross-section has 10 vertices per station:
      0: trailing outer gold edge
      1: outer-face raised gold trailing border crest
      2: outer-face trailing vane seam (gold -> pearl-white)
      3: outer-face leading vane seam  (pearl-white -> gold)
      4: outer-face raised gold leading border crest
      5: leading outer gold edge
      6: inner-face raised gold leading border crest
      7: inner-face leading vane seam  (gold -> pearl-white)
      8: inner-face trailing vane seam (pearl-white -> gold)
      9: inner-face raised gold trailing border crest
    """
    nrm_base = wing_nrm.normalized()
    # Cosine-clustered stations for crisp smooth tip curvature
    us = [0.0] + [0.05 + 0.89 * (0.5 - 0.5 * math.cos(math.pi * (i + 0.5) / n_len)) for i in range(n_len)]
    # Stations cover u=0 (root inside spar/shoulder) up to u~0.935, then closes to tip apex at u=1.0

    rings = []
    ring_uv_p = []
    for u in us:
        cen = _quad_bezier(p0, p1, p2, u)
        tan = _quad_bezier_tan(p0, p1, p2, u)
        # Orthonormal frame along curved feather spine: N = outer wing normal, W = chord width axis
        N = (nrm_base - tan * nrm_base.dot(tan))
        N = N.normalized() if N.length > 1e-6 else nrm_base
        W = N.cross(tan).normalized()
        if side_sign < 0:
            W = -W

        # Feather silhouette width profile: broad lush feather blade expanding quickly,
        # holding fullness cleanly to overlap neighbors, then tapering to a crisp curved tip!
        if u < 0.18:
            wf = 0.66 + 0.34 * math.sin(0.5 * math.pi * (u / 0.18))
        elif u < 0.72:
            wf = 1.0 - 0.10 * ((u - 0.18) / 0.54) ** 1.3
        else:
            q = (u - 0.72) / 0.28
            wf = 0.90 * (max(0.0, 1.0 - q * q) ** 0.68)
        hw = max(0.0024, max_half_w * wf)

        # Graceful organic outward camber along the feather blade
        camber = 0.0065 * math.sin(math.pi * u)
        cen = cen + N * camber

        # Raised metallic gold rim thickness vs softly recessed/pillowed pearl-white vane
        t_rim = max(0.0022, max_thick * (0.90 - 0.45 * (u ** 1.25)))
        t_vane = t_rim * 0.72
        # Crisp sleek metallic gold outline around plump ivory feather vane (matching Panel A!)
        vane_frac = 0.78 if u < 0.78 else max(0.36, 0.78 * (1.0 - (u - 0.78) / 0.22))

        pts_spec = [
            (-hw,               0.0),      # 0: trailing edge (gold)
            (-hw * 0.89,       +t_rim),    # 1: outer raised gold trail crest
            (-hw * vane_frac,  +t_vane),   # 2: outer vane trail boundary
            (+hw * vane_frac,  +t_vane),   # 3: outer vane lead boundary
            (+hw * 0.89,       +t_rim),    # 4: outer raised gold lead crest
            (+hw,               0.0),      # 5: leading edge (gold)
            (+hw * 0.89,       -t_rim),    # 6: inner raised gold lead crest
            (+hw * vane_frac,  -t_vane),   # 7: inner vane lead boundary
            (-hw * vane_frac,  -t_vane),   # 8: inner vane trail boundary
            (-hw * 0.89,       -t_rim),    # 9: inner raised gold trail crest
        ]
        ring = [bm.verts.new(cen + W * wx + N * nx) for wx, nx in pts_spec]
        rings.append(ring)
        uvs_p = [(0.5 + 0.45 * (wx / max(max_half_w, 1e-5)), 0.03 + 0.92 * u) for wx, _ in pts_spec]
        ring_uv_p.append(uvs_p)

    # Root & tip caps
    tan0 = _quad_bezier_tan(p0, p1, p2, 0.0)
    v_root = bm.verts.new(p0 - tan0 * 0.006)
    v_tip = bm.verts.new(p2)

    def map_uv(up, vp, is_outer):
        (u0, u1), (v0, v1) = uv_outer_box if is_outer else uv_inner_box
        return (u0 + up * (u1 - u0), v0 + vp * (v1 - v0))

    n_p = 10
    n_st = len(rings)

    # Root cap (embedded inside wing shoulder -> gold)
    for pi in range(n_p):
        pn = (pi + 1) % n_p
        is_out = pi < 5
        f = bm.faces.new((v_root, rings[0][pn], rings[0][pi]))
        f.smooth = True
        face_tags[f] = "wing_gold"
        for lp, uv_val in zip(f.loops, [
            map_uv(0.5, 0.01, is_out),
            map_uv(*ring_uv_p[0][pn], is_out),
            map_uv(*ring_uv_p[0][pi], is_out),
        ]):
            lp[uv_layer].uv = uv_val

    # Feather quad strips
    for si in range(n_st - 1):
        # Last strip near the pointed tip turns purely gold so the gold border wraps around the tip!
        is_tip_strip = si >= n_st - 2
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            is_out = pi < 5
            f = bm.faces.new((rings[si][pi], rings[si][pn], rings[si + 1][pn], rings[si + 1][pi]))
            f.smooth = True
            is_vane = (not is_tip_strip) and (pi in (2, 7))
            face_tags[f] = "wing_ivory" if is_vane else "wing_gold"
            for lp, uv_val in zip(f.loops, [
                map_uv(*ring_uv_p[si][pi], is_out),
                map_uv(*ring_uv_p[si][pn], is_out),
                map_uv(*ring_uv_p[si + 1][pn], is_out),
                map_uv(*ring_uv_p[si + 1][pi], is_out),
            ]):
                lp[uv_layer].uv = uv_val

    # Tip cap (golden pointed feather tip!)
    for pi in range(n_p):
        pn = (pi + 1) % n_p
        is_out = pi < 5
        f = bm.faces.new((rings[-1][pi], rings[-1][pn], v_tip))
        f.smooth = True
        face_tags[f] = "wing_gold"
        for lp, uv_val in zip(f.loops, [
            map_uv(*ring_uv_p[-1][pi], is_out),
            map_uv(*ring_uv_p[-1][pn], is_out),
            map_uv(0.5, 0.99, is_out),
        ]):
            lp[uv_layer].uv = uv_val


def _add_swept_tube(bm, uv_layer, pts, radii, uv_box, face_tags, tag="wing_gold", n_sides=8):
    """Build a closed watertight smooth tube along 3D polyline `pts` with per-point radii."""
    m = len(pts)
    tans = []
    for i in range(m):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == m - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tans.append(t.normalized() if t.length > 1e-8 else Vector((0.0, 0.0, 1.0)))

    # Parallel transport frame (twist-free!)
    t0 = tans[0]
    ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.85 else Vector((0.0, 1.0, 0.0))
    nv = (ref - t0 * ref.dot(t0)).normalized()
    bv = t0.cross(nv).normalized()
    frames = [(nv, bv)]
    for i in range(1, m):
        tp, tc = tans[i - 1], tans[i]
        ax = tp.cross(tc)
        if ax.length > 1e-7:
            ang = math.acos(max(-1.0, min(1.0, tp.dot(tc))))
            nv = (Matrix.Rotation(ang, 3, ax.normalized()) @ nv).normalized()
        nv = (nv - tc * nv.dot(tc)).normalized()
        bv = tc.cross(nv).normalized()
        frames.append((nv, bv))

    rings = []
    for i, (p, rad, (fn, fb)) in enumerate(zip(pts, radii, frames)):
        ring = []
        for s in range(n_sides):
            ang = 2.0 * math.pi * (s / n_sides)
            ring.append(bm.verts.new(p + (fn * math.cos(ang) + fb * math.sin(ang)) * rad))
        rings.append(ring)

    v_start = bm.verts.new(pts[0] - tans[0] * (radii[0] * 0.55))
    v_end = bm.verts.new(pts[-1] + tans[-1] * (radii[-1] * 0.60))

    (u0, u1), (v0, v1) = uv_box
    for s in range(n_sides):
        sn = (s + 1) % n_sides
        tu0 = u0 + (u1 - u0) * (s / n_sides)
        tu1 = u0 + (u1 - u0) * ((s + 1) / n_sides)
        tum = 0.5 * (tu0 + tu1)
        f = bm.faces.new((v_start, rings[0][sn], rings[0][s]))
        f.smooth = True
        face_tags[f] = tag
        for lp, uv_val in zip(f.loops, [(tum, v0), (tu1, v0 + 0.03 * (v1 - v0)), (tu0, v0 + 0.03 * (v1 - v0))]):
            lp[uv_layer].uv = uv_val

    for i in range(m - 1):
        fv0 = v0 + (v1 - v0) * (0.03 + 0.94 * (i / (m - 1)))
        fv1 = v0 + (v1 - v0) * (0.03 + 0.94 * ((i + 1) / (m - 1)))
        for s in range(n_sides):
            sn = (s + 1) % n_sides
            tu0 = u0 + (u1 - u0) * (s / n_sides)
            tu1 = u0 + (u1 - u0) * ((s + 1) / n_sides)
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.smooth = True
            face_tags[f] = tag
            for lp, uv_val in zip(f.loops, [(tu0, fv0), (tu1, fv0), (tu1, fv1), (tu0, fv1)]):
                lp[uv_layer].uv = uv_val

    for s in range(n_sides):
        sn = (s + 1) % n_sides
        tu0 = u0 + (u1 - u0) * (s / n_sides)
        tu1 = u0 + (u1 - u0) * ((s + 1) / n_sides)
        tum = 0.5 * (tu0 + tu1)
        f = bm.faces.new((rings[-1][s], rings[-1][sn], v_end))
        f.smooth = True
        face_tags[f] = tag
        for lp, uv_val in zip(f.loops, [(tu0, v0 + 0.97 * (v1 - v0)), (tu1, v0 + 0.97 * (v1 - v0)), (tum, v1)]):
            lp[uv_layer].uv = uv_val


def _add_ellipsoid_pad(bm, uv_layer, center, ax_u, ax_v, ax_n, rx, ry, rz, uv_box, face_tags, tag="wing_ivory", n_u=12, n_v=7):
    """Build a smooth closed watertight ellipsoid cushion oriented along (ax_u, ax_v, ax_n)."""
    (u0, u1), (v0, v1) = uv_box
    rings = []
    for iv in range(1, n_v):
        phi = math.pi * (iv / n_v)
        ring = []
        for iu in range(n_u):
            th = 2.0 * math.pi * (iu / n_u)
            pos = (
                center
                + ax_u * (rx * math.sin(phi) * math.cos(th))
                + ax_v * (ry * math.sin(phi) * math.sin(th))
                + ax_n * (rz * math.cos(phi))
            )
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    vn = bm.verts.new(center + ax_n * rz)
    vs = bm.verts.new(center - ax_n * rz)

    for r_idx in range(len(rings) - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        fv0 = v0 + (v1 - v0) * ((r_idx + 1) / n_v)
        fv1 = v0 + (v1 - v0) * ((r_idx + 2) / n_v)
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            fu0 = u0 + (u1 - u0) * (iu / n_u)
            fu1 = u0 + (u1 - u0) * ((iu + 1) / n_u)
            f = bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
            f.smooth = True
            face_tags[f] = tag
            for lp, uv_val in zip(f.loops, [(fu0, fv0), (fu0, fv1), (fu1, fv1), (fu1, fv0)]):
                lp[uv_layer].uv = uv_val

    fvn = v0 + (v1 - v0) * (1.0 / n_v)
    fvs = v0 + (v1 - v0) * ((n_v - 1) / n_v)
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        fu0 = u0 + (u1 - u0) * (iu / n_u)
        fu1 = u0 + (u1 - u0) * ((iu + 1) / n_u)
        fum = 0.5 * (fu0 + fu1)
        fn = bm.faces.new((vn, rings[0][iu], rings[0][iun]))
        fn.smooth = True
        face_tags[fn] = tag
        for lp, uv_val in zip(fn.loops, [(fum, v0), (fu0, fvn), (fu1, fvn)]):
            lp[uv_layer].uv = uv_val
        fs = bm.faces.new((vs, rings[-1][iun], rings[-1][iu]))
        fs.smooth = True
        face_tags[fs] = tag
        for lp, uv_val in zip(fs.loops, [(fum, v1), (fu1, fvs), (fu0, fvs)]):
            lp[uv_layer].uv = uv_val


def create_angel_wing_object(col, side, v_span):
    """Build one symmetric 3D Golden-White Feathered Angel Wing (Left: side=+1, Right: side=-1).

    Anchored rigidly (100%) to bone `Spine`.
    Includes:
      - Solid embedded ivory/pearl-white wing shoulder medallion pad (embeds ~28mm into flank)
      - Ornate embossed 24K metallic gold spiral scroll ornament (`ลายขดทองโคนปีก`) curling
        proudly on the outer face of the wing root, flowing seamlessly up into the leading edge!
      - Graceful S-curved metallic gold leading-edge arch spar
      - 6 sweeping Primary flight feathers + 4 layered Secondary covert feathers, each sculpted
        with raised metallic gold perimeter borders and plump pearl-white inner vanes!

    Non-overlapping UV region: U in [0.742, 0.988], V in [v_span[0], v_span[1]]:
      - Bottom band (24% height): Scroll tube + Leading-edge spar + Shoulder pad (3 separate columns)
      - Middle band (44% height): 6 Primary feathers (outer row + inner row, 6 columns)
      - Top band    (32% height): 4 Secondary covert feathers (outer row + inner row, 4 columns)
    """
    sx = float(side)
    side_name = "L" if side > 0 else "R"

    # Wing root sits firmly on the upper-mid flank/back (surface at y=0.105, z=0.715 is x=+-0.238)
    # Root origin at x = +-0.192 embeds ~36mm inside the upper-side flank -> ZERO gap!
    root = Vector((sx * 0.192, 0.108, 0.715))

    # Local wing coordinate basis:
    #   S (span): sweeps strongly upward (+Z), backward (+Y), and gracefully outward (+-X)
    #   C (chord): points downward-backward along the trailing edge fan
    #   N (outer face normal): faces outward (+-X), slightly forward (-Y), and slightly upward (+Z)
    S = Vector((sx * 0.38, 0.60, 0.70)).normalized()
    n_hint = Vector((sx * 0.86, -0.42, 0.28)).normalized()
    N = (n_hint - S * n_hint.dot(S)).normalized()
    C_raw = S.cross(N).normalized()
    if C_raw.z > 0:
        C_raw = -C_raw
    C = C_raw

    def wpt(s_val, c_val, n_val):
        # Graceful 3D angel-wing organic curvature: bows subtly outward at mid-wing then sweeps
        # gently inward/upward toward the pointed tip so Top/Front/Back/3/4 silhouettes flow organically!
        s_norm = max(0.0, min(1.0, s_val / 0.48))
        arch_out = 0.030 * math.sin(math.pi * (s_norm ** 0.85))
        return root + S * s_val + C * c_val + N * (n_val + arch_out)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    face_tags = {}

    v0_all, v1_all = v_span
    dv_all = v1_all - v0_all
    # Clean non-overlapping horizontal bands inside v_span (generous >=0.009 UV gutters!)
    band_hw = (v0_all + 0.004, v0_all + dv_all * 0.215)   # Hardware: scroll, spar, shoulder pad
    band_p_out = (v0_all + dv_all * 0.245, v0_all + dv_all * 0.425)  # 6 Primaries outer faces
    band_p_in  = (v0_all + dv_all * 0.455, v0_all + dv_all * 0.635)  # 6 Primaries inner faces
    band_s_out = (v0_all + dv_all * 0.665, v0_all + dv_all * 0.815)  # 4 Secondaries outer faces
    band_s_in  = (v0_all + dv_all * 0.845, v1_all - 0.004)           # 4 Secondaries inner faces

    # --- 1. Embedded Ivory/Pearl-White Shoulder Medallion Cushion (anchors solidly into flank) ---
    # Centered neatly behind the golden spiral scroll (tucked snugly into flank -> zero awkward rear bulge!)
    pad_cen = wpt(0.044, 0.022, 0.012)
    _add_ellipsoid_pad(
        bm, uv_layer,
        center=pad_cen,
        ax_u=S, ax_v=C, ax_n=N,
        rx=0.068, ry=0.056, rz=0.024,
        uv_box=((0.744, 0.818), band_hw),
        face_tags=face_tags,
        tag="wing_ivory",
        n_u=12, n_v=7,
    )

    # --- 2. Ornate Embossed Metallic Gold Spiral Scroll Ornament (`ลายขดทองโคนปีก`) ---
    # Bold gilded spiral curling ~1.6 turns proudly over the outer face of the wing shoulder,
    # flowing seamlessly up into the S-curved metallic gold leading-edge arch!
    scroll_pts = []
    scroll_rads = []
    n_scroll = 28
    sc_s, sc_c = 0.046, 0.024
    for i in range(n_scroll):
        t = i / (n_scroll - 1)  # 0 = outer connection flowing up into leading edge, 1 = tight inner curl
        ang = -0.35 * math.pi + t * (3.20 * math.pi)
        rad_sp = 0.068 * ((1.0 - 0.87 * t) ** 0.90)
        ds = rad_sp * math.cos(ang)
        dc = rad_sp * math.sin(ang) * 0.90
        dn = 0.036 + 0.006 * math.sin(math.pi * t) + 0.003 * t
        scroll_pts.append(wpt(sc_s + ds, sc_c + dc, dn))
        scroll_rads.append(0.0132 * (1.0 - 0.42 * t) + 0.0022 * (t ** 3))

    _add_swept_tube(
        bm, uv_layer, scroll_pts, scroll_rads,
        uv_box=((0.830, 0.904), band_hw),
        face_tags=face_tags,
        tag="wing_gold",
        n_sides=8,
    )

    # --- 3. Sculpted S-Curved Metallic Gold Leading-Edge Arch Spar ---
    # Flows seamlessly from the spiral scroll up along the entire front/upper crest of the wing
    # into a proud upward-swept angel wingtip matching Panel A!
    spar_pts = []
    spar_rads = []
    n_spar = 14
    sp0 = wpt(0.018, -0.028, 0.026)
    sp1 = wpt(0.220, -0.052, 0.024)
    sp2 = wpt(0.455, -0.004, 0.012)
    for i in range(n_spar):
        t = i / (n_spar - 1)
        p = _quad_bezier(sp0, sp1, sp2, t)
        p = p + Vector((sx * 0.008 * (t ** 2), -0.014 * math.sin(math.pi * t), 0.018 * (t ** 2)))
        spar_pts.append(p)
        spar_rads.append(0.0138 * (1.0 - 0.64 * (t ** 0.88)))

    _add_swept_tube(
        bm, uv_layer, spar_pts, spar_rads,
        uv_box=((0.916, 0.986), band_hw),
        face_tags=face_tags,
        tag="wing_gold",
        n_sides=8,
    )

    # --- 4. Tier 1: 6 Lush, Tightly-Shingled Primary Flight Feathers (Cohesive Panel A Silhouette!) ---
    # Wide overlapping feathers curved gently UPWARD toward the wingtip so NO fork-like air gaps
    # appear between feathers, while staggered >= 5.5mm along N for ZERO z-fighting or back-to-back faces!
    primary_specs = [
        # (s0, c0, n0,   s1, c1, n1,   s2, c2, n2,   half_w, thick)
        # P0: Hero topmost pointed angel wingtip feather!
        (0.082, -0.020, +0.016,  0.290, -0.032, +0.014,  0.492, -0.004, +0.006,  0.0370, 0.0096),
        # P1: Second long sweeping primary (tightly shingled under P0!)
        (0.072, +0.000, +0.008,  0.262, +0.010, +0.006,  0.435, +0.044, -0.002,  0.0360, 0.0094),
        # P2: Third sweeping primary
        (0.062, +0.018,  0.000,  0.228, +0.046, -0.002,  0.372, +0.092, -0.010,  0.0350, 0.0090),
        # P3: Fourth mid-wing primary
        (0.050, +0.034, -0.008,  0.190, +0.078, -0.010,  0.304, +0.132, -0.018,  0.0335, 0.0086),
        # P4: Fifth lower primary
        (0.038, +0.048, -0.016,  0.148, +0.104, -0.018,  0.236, +0.162, -0.026,  0.0315, 0.0082),
        # P5: Sixth trailing primary (tucks neatly toward rear flank)
        (0.024, +0.060, -0.024,  0.102, +0.120, -0.026,  0.168, +0.176, -0.034,  0.0290, 0.0078),
    ]
    n_prim = len(primary_specs)
    slot_p = (0.986 - 0.744) / n_prim
    pad_u = 0.0055
    for idx, (s0, c0, n0, s1, c1, n1, s2, c2, n2, hw, thk) in enumerate(primary_specs):
        u0 = 0.744 + idx * slot_p + pad_u * 0.5
        u1 = 0.744 + (idx + 1) * slot_p - pad_u * 0.5
        _add_sculpted_feather(
            bm, uv_layer,
            p0=wpt(s0, c0, n0),
            p1=wpt(s1, c1, n1),
            p2=wpt(s2, c2, n2),
            wing_nrm=N,
            max_half_w=hw,
            max_thick=thk,
            uv_outer_box=((u0, u1), band_p_out),
            uv_inner_box=((u0, u1), band_p_in),
            face_tags=face_tags,
            n_len=6,
            side_sign=sx,
        )

    # --- 5. Tier 2: 4 Lush Layered Secondary / Covert Feathers (Outer Shingled Tier behind Scroll!) ---
    # Proudly offset along +N cleanly over Tier 1 primaries -> crisp 3D depth & ZERO z-fighting!
    secondary_specs = [
        # (s0, c0, n0,   s1, c1, n1,   s2, c2, n2,   half_w, thick)
        (0.068, +0.002, +0.030,  0.175, +0.008, +0.029,  0.268, +0.028, +0.022,  0.0300, 0.0082),
        (0.058, +0.020, +0.023,  0.148, +0.040, +0.022,  0.224, +0.072, +0.015,  0.0290, 0.0080),
        (0.044, +0.036, +0.016,  0.118, +0.070, +0.015,  0.178, +0.110, +0.008,  0.0275, 0.0078),
        (0.030, +0.050, +0.009,  0.082, +0.094, +0.008,  0.128, +0.138, +0.001,  0.0255, 0.0076),
    ]
    n_sec = len(secondary_specs)
    slot_s = (0.986 - 0.744) / n_sec
    for idx, (s0, c0, n0, s1, c1, n1, s2, c2, n2, hw, thk) in enumerate(secondary_specs):
        u0 = 0.744 + idx * slot_s + pad_u * 0.5
        u1 = 0.744 + (idx + 1) * slot_s - pad_u * 0.5
        _add_sculpted_feather(
            bm, uv_layer,
            p0=wpt(s0, c0, n0),
            p1=wpt(s1, c1, n1),
            p2=wpt(s2, c2, n2),
            wing_nrm=N,
            max_half_w=hw,
            max_thick=thk,
            uv_outer_box=((u0, u1), band_s_out),
            uv_inner_box=((u0, u1), band_s_in),
            face_tags=face_tags,
            n_len=5,
            side_sign=sx,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.faces.ensure_lookup_table()
    f_tag_by_idx = [face_tags.get(f, "wing_gold") for f in bm.faces]

    me = bpy.data.meshes.new(f"AngelWing_{side_name}_Temp")
    bm.to_mesh(me)
    bm.free()

    attr_base = me.color_attributes.new(name="PartBase", type="FLOAT_COLOR", domain="CORNER")
    attr_mask = me.color_attributes.new(name="PartMask", type="FLOAT_COLOR", domain="CORNER")
    attr_isl = me.color_attributes.new(name="IslandMask", type="FLOAT_COLOR", domain="CORNER")
    attr_prop = me.color_attributes.new(name="PropData", type="FLOAT_COLOR", domain="CORNER")

    col_wing_gold = srgb_to_linear("#F4CC52")[:3]   # Rich 24K metallic gold feather outlines & scroll
    col_wing_ivory = srgb_to_linear("#FFFDF7")[:3]  # Bright pearlescent ivory-white feather vanes
    prop_id = 0.70 if side > 0 else 1.00

    for poly in me.polygons:
        tag = f_tag_by_idx[poly.index]
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            if tag == "wing_ivory":
                attr_base.data[li].color = (*col_wing_ivory, 0.25)
                attr_prop.data[li].color = (0.0, 0.16, prop_id, 0.5)   # Satin pearlescent ivory-white!
            else:
                attr_base.data[li].color = (*col_wing_gold, 0.17)
                attr_prop.data[li].color = (0.96, 0.18, prop_id, 0.0)  # Gleaming 24K gold trim/scroll!
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 0.0)
            attr_isl.data[li].color = (0.0, 0.0, 0.0, 0.0)

    ob = bpy.data.objects.new(f"AngelWing_{side_name}_Temp", me)
    col.objects.link(ob)

    # Rigid 1.0 anchor weight to bone `Spine` (zero wing distortion across Idle/Walk/HappyHop!)
    vg = ob.vertex_groups.new(name="Spine")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    return ob


# =============================================================================
# LOOKDEV MATERIAL (Panel A: Golden Sun Pig — 24K Brushed Gold, Ruby Snout, Pearl Wings)
# =============================================================================
def _mul_math(nodes, links, sock_a, sock_b, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY"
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


def build_golden_sun_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for P019 Golden Sun Pig."""
    mat = bpy.data.materials.new(name="M_GoldenSunPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (2400, 100)
    out.location = (2750, 100)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1800, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1500, 680)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1500, 400)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1260, 400)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1500, 120)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1260, 120)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    attr_prop = nodes.new("ShaderNodeAttribute")
    attr_prop.attribute_name = "PropData"
    attr_prop.location = (-1500, -160)
    sep_prop = nodes.new("ShaderNodeSeparateColor")
    sep_prop.location = (-1260, -160)
    links.new(attr_prop.outputs["Color"], sep_prop.inputs["Color"])

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1500, -480)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1260, -420)
    links.new(sep_xyz.outputs["X"], abs_x.inputs[0])

    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-1040, -420)
    links.new(abs_x.outputs["Value"], comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    # --- 1. Fine Directional Brushed 24K Gold Micro-Streaks (Body, Ears, Tail) ---
    # Stretched 3D coordinates (high Z frequency -> fine horizontal brushed satin gold grain
    # wrapping smoothly around forehead, cheeks, torso, and legs per Panel A!)
    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.inputs["Scale"].default_value = (16.0, 22.0, 175.0)
    brush_map.location = (-1100, 880)
    links.new(tex_coord.outputs["Object"], brush_map.inputs["Vector"])

    brush_noise = nodes.new("ShaderNodeTexNoise")
    brush_noise.inputs["Scale"].default_value = 1.6
    brush_noise.inputs["Detail"].default_value = 6.0
    brush_noise.inputs["Roughness"].default_value = 0.62
    brush_noise.location = (-860, 880)
    links.new(brush_map.outputs["Vector"], brush_noise.inputs["Vector"])

    # Subtle warm champagne-gold brushed glint in Base Color (never dark!)
    brush_col_mr = nodes.new("ShaderNodeMapRange")
    brush_col_mr.clamp = True
    brush_col_mr.inputs["From Min"].default_value = 0.30
    brush_col_mr.inputs["From Max"].default_value = 0.72
    brush_col_mr.inputs["To Min"].default_value = 0.0
    brush_col_mr.inputs["To Max"].default_value = 0.22
    brush_col_mr.location = (-620, 880)
    links.new(brush_noise.outputs["Fac"], brush_col_mr.inputs["Value"])

    brush_col_fac = _mul_math(nodes, links, brush_col_mr.outputs["Result"], sep_mask.outputs["Red"], (-380, 880))
    col_cur = _mix_rgba(nodes, links, brush_col_fac, attr_base.outputs["Color"], srgb_to_linear("#FFE074"), (-140, 700))

    # --- 2. Warm Sunlit Crown & Soft Cheek Gold Warmth (Panel A warm golden glow) ---
    mr_z_gold = nodes.new("ShaderNodeMapRange")
    mr_z_gold.interpolation_type = "SMOOTHSTEP"
    mr_z_gold.clamp = True
    mr_z_gold.inputs["From Min"].default_value = 0.56
    mr_z_gold.inputs["From Max"].default_value = 0.96
    mr_z_gold.inputs["To Min"].default_value = 0.0
    mr_z_gold.inputs["To Max"].default_value = 0.22
    mr_z_gold.location = (-620, 620)
    links.new(sep_xyz.outputs["Z"], mr_z_gold.inputs["Value"])

    z_gold_fac = _mul_math(nodes, links, mr_z_gold.outputs["Result"], sep_isl.outputs["Red"], (-380, 620))
    col_cur = _mix_rgba(nodes, links, z_gold_fac, col_cur, srgb_to_linear("#FDE076"), (120, 660))

    # Subtle warmer honey-gold depth on lower legs/belly so hooves pop crisply!
    mr_low_gold = nodes.new("ShaderNodeMapRange")
    mr_low_gold.interpolation_type = "SMOOTHSTEP"
    mr_low_gold.clamp = True
    mr_low_gold.inputs["From Min"].default_value = 0.30
    mr_low_gold.inputs["From Max"].default_value = 0.09
    mr_low_gold.inputs["To Min"].default_value = 0.0
    mr_low_gold.inputs["To Max"].default_value = 0.30
    mr_low_gold.location = (-620, 380)
    links.new(sep_xyz.outputs["Z"], mr_low_gold.inputs["Value"])

    low_gold_fac = _mul_math(nodes, links, mr_low_gold.outputs["Result"], sep_isl.outputs["Red"], (-380, 380))
    col_cur = _mix_rgba(nodes, links, low_gold_fac, col_cur, srgb_to_linear("#D89E26"), (380, 620))

    # --- 3. Warm Burnished Amber-Gold Inner Ear Hollow ---
    sub_ear = nodes.new("ShaderNodeVectorMath")
    sub_ear.operation = "SUBTRACT"
    sub_ear.inputs[1].default_value = (0.255, -0.295, 0.875)
    sub_ear.location = (-680, -480)
    links.new(comb_sym.outputs["Vector"], sub_ear.inputs[0])

    len_ear = nodes.new("ShaderNodeVectorMath")
    len_ear.operation = "LENGTH"
    len_ear.location = (-460, -480)
    links.new(sub_ear.outputs["Vector"], len_ear.inputs[0])

    mr_ear = nodes.new("ShaderNodeMapRange")
    mr_ear.interpolation_type = "SMOOTHSTEP"
    mr_ear.clamp = True
    mr_ear.inputs["From Min"].default_value = 0.02
    mr_ear.inputs["From Max"].default_value = 0.16
    mr_ear.inputs["To Min"].default_value = 0.82
    mr_ear.inputs["To Max"].default_value = 0.38
    mr_ear.location = (-240, -480)
    links.new(len_ear.outputs["Value"], mr_ear.inputs["Value"])

    ear_fac = _mul_math(nodes, links, mr_ear.outputs["Result"], sep_mask.outputs["Blue"], (-20, -480))
    col_cur = _mix_rgba(nodes, links, ear_fac, col_cur, srgb_to_linear("#C68618"), (640, 560))

    # --- 4. Crisp Hoof Upper Rim Collar Separation (Panel A bright polished gold hooves!) ---
    # Subtle warm burnished gold groove near top of hoof island (z = 0.074..0.092)
    mr_hoof_rim = nodes.new("ShaderNodeMapRange")
    mr_hoof_rim.interpolation_type = "SMOOTHSTEP"
    mr_hoof_rim.clamp = True
    mr_hoof_rim.inputs["From Min"].default_value = 0.072
    mr_hoof_rim.inputs["From Max"].default_value = 0.090
    mr_hoof_rim.inputs["To Min"].default_value = 0.0
    mr_hoof_rim.inputs["To Max"].default_value = 0.65
    mr_hoof_rim.location = (-240, -720)
    links.new(sep_xyz.outputs["Z"], mr_hoof_rim.inputs["Value"])

    hoof_rim_fac = _mul_math(nodes, links, mr_hoof_rim.outputs["Result"], attr_mask.outputs["Alpha"], (-20, -720))
    col_cur = _mix_rgba(nodes, links, hoof_rim_fac, col_cur, srgb_to_linear("#BA7E16"), (900, 500))

    # --- 5. Glossy Soft Rosy-Ruby Snout Depth & Highlight Gradient ---
    # Soft warm rose-berry depth around the snout base/sides, bright cute glossy rose-pink on front!
    mr_snout_y = nodes.new("ShaderNodeMapRange")
    mr_snout_y.interpolation_type = "SMOOTHSTEP"
    mr_snout_y.clamp = True
    mr_snout_y.inputs["From Min"].default_value = -0.620
    mr_snout_y.inputs["From Max"].default_value = -0.530
    mr_snout_y.inputs["To Min"].default_value = 0.0
    mr_snout_y.inputs["To Max"].default_value = 0.52
    mr_snout_y.location = (220, -720)
    links.new(sep_xyz.outputs["Y"], mr_snout_y.inputs["Value"])

    snout_rim_fac = _mul_math(nodes, links, mr_snout_y.outputs["Result"], sep_mask.outputs["Green"], (440, -720))
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#C94E66"), (1160, 440))

    # --- 6. Subtle Cute Smile Crease Warm Gold Accent ---
    mul_x2 = nodes.new("ShaderNodeMath")
    mul_x2.operation = "MULTIPLY"
    mul_x2.location = (220, -980)
    links.new(abs_x.outputs["Value"], mul_x2.inputs[0])
    links.new(abs_x.outputs["Value"], mul_x2.inputs[1])

    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (400, -980)
    links.new(mul_x2.outputs["Value"], ma_curve.inputs[0])

    sub_dz = nodes.new("ShaderNodeMath")
    sub_dz.operation = "SUBTRACT"
    sub_dz.location = (580, -980)
    links.new(sep_xyz.outputs["Z"], sub_dz.inputs[0])
    links.new(ma_curve.outputs["Value"], sub_dz.inputs[1])

    sub_dy_sm = nodes.new("ShaderNodeMath")
    sub_dy_sm.operation = "SUBTRACT"
    sub_dy_sm.inputs[1].default_value = -0.508
    sub_dy_sm.location = (580, -1120)
    links.new(sep_xyz.outputs["Y"], sub_dy_sm.inputs[0])

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (760, -1020)
    links.new(abs_x.outputs["Value"], comb_sm.inputs["X"])
    links.new(sub_dy_sm.outputs["Value"], comb_sm.inputs["Y"])
    links.new(sub_dz.outputs["Value"], comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.052, 1.0 / 0.048, 1.0 / 0.010)
    scale_sm.location = (940, -1020)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (1120, -1020)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = nodes.new("ShaderNodeMapRange")
    map_sm.interpolation_type = "SMOOTHSTEP"
    map_sm.clamp = True
    map_sm.inputs["From Min"].default_value = 0.0
    map_sm.inputs["From Max"].default_value = 1.0
    map_sm.inputs["To Min"].default_value = 0.34
    map_sm.inputs["To Max"].default_value = 0.0
    map_sm.location = (1300, -1020)
    links.new(len_sm.outputs["Value"], map_sm.inputs["Value"])

    mul_sm = _mul_math(nodes, links, map_sm.outputs["Result"], sep_isl.outputs["Red"], (1500, -1020))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#C48D20"), (1440, 380))

    # --- 7. Subtle Warm Ivory Pearl Sheen Gradient on Wings & Halo Core ---
    pearl_noise = nodes.new("ShaderNodeTexNoise")
    pearl_noise.inputs["Scale"].default_value = 26.0
    pearl_noise.inputs["Detail"].default_value = 3.0
    pearl_noise.location = (1040, -340)
    links.new(tex_coord.outputs["Object"], pearl_noise.inputs["Vector"])

    pearl_mr = nodes.new("ShaderNodeMapRange")
    pearl_mr.clamp = True
    pearl_mr.inputs["From Min"].default_value = 0.25
    pearl_mr.inputs["From Max"].default_value = 0.75
    pearl_mr.inputs["To Min"].default_value = 0.0
    pearl_mr.inputs["To Max"].default_value = 0.16
    pearl_mr.location = (1260, -340)
    links.new(pearl_noise.outputs["Fac"], pearl_mr.inputs["Value"])

    # PropData.Alpha == 0.5 on ivory feathers & halo cream core!
    pearl_fac = _mul_math(nodes, links, pearl_mr.outputs["Result"], attr_prop.outputs["Alpha"], (1480, -340))
    col_cur = _mix_rgba(nodes, links, pearl_fac, col_cur, srgb_to_linear("#F6E9C8"), (1740, 320))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # --- 8. Metallic Channel (PropData.Red -> bsdf.inputs["Metallic"]) ---
    # 0.94 brushed gold body, 0.98 polished hooves, 0.96 halo/wing gold borders & scroll,
    # 0.0 glossy ruby snout, glossy black eyes, luminous halo cream core & pearl-white feathers!
    links.new(sep_prop.outputs["Red"], bsdf.inputs["Metallic"])

    # --- 9. Roughness Channel (PartBase.Alpha + directional brushed variation!) ---
    # Directional brushed grain modulates body roughness +-0.036 around 0.255 -> [0.22, 0.295]!
    mr_br_rgh = nodes.new("ShaderNodeMapRange")
    mr_br_rgh.clamp = True
    mr_br_rgh.inputs["From Min"].default_value = 0.24
    mr_br_rgh.inputs["From Max"].default_value = 0.76
    mr_br_rgh.inputs["To Min"].default_value = -0.036
    mr_br_rgh.inputs["To Max"].default_value = +0.036
    mr_br_rgh.location = (1320, -640)
    links.new(brush_noise.outputs["Fac"], mr_br_rgh.inputs["Value"])

    mul_br_rgh = _mul_math(nodes, links, mr_br_rgh.outputs["Result"], sep_prop.outputs["Green"], (1560, -640))

    # Slight roughness boost right on the burnished hoof rim crease
    hoof_rim_rgh = nodes.new("ShaderNodeMath")
    hoof_rim_rgh.operation = "MULTIPLY"
    hoof_rim_rgh.inputs[1].default_value = 0.08
    hoof_rim_rgh.location = (1560, -820)
    links.new(hoof_rim_fac, hoof_rim_rgh.inputs[0])

    add_r1 = nodes.new("ShaderNodeMath")
    add_r1.operation = "ADD"
    add_r1.location = (1800, -640)
    links.new(attr_base.outputs["Alpha"], add_r1.inputs[0])
    links.new(mul_br_rgh, add_r1.inputs[1])

    add_r2 = nodes.new("ShaderNodeMath")
    add_r2.operation = "ADD"
    add_r2.use_clamp = True
    add_r2.location = (2020, -640)
    links.new(add_r1.outputs["Value"], add_r2.inputs[0])
    links.new(hoof_rim_rgh.outputs["Value"], add_r2.inputs[1])
    links.new(add_r2.outputs["Value"], bsdf.inputs["Roughness"])

    # --- 10. Subtle Directional Brushed-Gold Micro-Bump Normal (Bakes cleanly into 2K Normal Map!) ---
    bump_mask = _mul_math(nodes, links, brush_noise.outputs["Fac"], sep_mask.outputs["Red"], (1660, -1040))
    bump_node = nodes.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = 0.036
    bump_node.inputs["Distance"].default_value = 0.0010
    bump_node.location = (2020, -960)
    links.new(bump_mask, bump_node.inputs["Height"])
    links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0

    return mat


# =============================================================================
# ANIMATED POSE CLEARANCE VERIFIER (Idle, Walk, HappyHop)
# =============================================================================
def check_animated_pose_clearance(ob, arm, part_sets):
    """Evaluate Idle, Walk, and HappyHop frames and verify ZERO collisions/clipping between:
      - Sunburst Halo <-> Ear_L / Ear_R
      - Sunburst Halo <-> Angel Wing L / Angel Wing R
      - Angel Wing L/R <-> Ear_L / Ear_R / Tail
    """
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

    pairs = [
        ("halo_vs_ears", "halo", "ears"),
        ("halo_vs_wings", "halo", "wings"),
        ("wings_vs_ears", "wings", "ears"),
        ("wings_vs_tail", "wings", "tail"),
    ]

    def build_subset_bvh(eme, poly_set):
        bm = bmesh.new()
        bm.from_mesh(eme)
        bm.faces.ensure_lookup_table()
        drop = [f for f in bm.faces if f.index not in poly_set]
        if drop:
            bmesh.ops.delete(bm, geom=drop, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.normal_update()
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        return bvh

    report = {}
    total_overlaps = 0

    try:
        for act_name, frames in clips:
            act = bpy.data.actions.get(act_name)
            if act is None:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]

            clip_res = {pname: {"overlap_pairs": 0, "min_dist_m": 999.0} for pname, _, _ in pairs}
            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    bvhs = {k: build_subset_bvh(eme, pset) for k, pset in part_sets.items()}
                    for pname, ka, kb in pairs:
                        ov = bvhs[ka].overlap(bvhs[kb])
                        n_ov = len(ov)
                        if n_ov > clip_res[pname]["overlap_pairs"]:
                            clip_res[pname]["overlap_pairs"] = n_ov
                        # Also estimate min vertex-to-surface clearance
                        verts_a = {vi for pi in part_sets[ka] for vi in eme.polygons[pi].vertices}
                        for vi in verts_a:
                            loc, _nrm, _idx, dist = bvhs[kb].find_nearest(eme.vertices[vi].co)
                            if loc is not None and dist < clip_res[pname]["min_dist_m"]:
                                clip_res[pname]["min_dist_m"] = dist
                finally:
                    eo.to_mesh_clear()

            for pname in clip_res:
                clip_res[pname]["min_dist_m"] = round(clip_res[pname]["min_dist_m"], 4)
                total_overlaps += clip_res[pname]["overlap_pairs"]
            report[act_name] = clip_res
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

    return {"total_overlap_pairs": total_overlaps, "clips": report}


# =============================================================================
# MAIN BUILD PIPELINE
# =============================================================================
def build_golden_sun_pig(check_clearance=False):
    if not os.path.exists(SRC_BLEND):
        raise FileNotFoundError(f"Read-only P001 base blend not found: {SRC_BLEND}")

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

    # Remove reference collections from working copy
    for col in list(bpy.data.collections):
        if "ref" in col.name.lower():
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)

    pig_col = bpy.data.collections.get("NormalPig")
    if pig_col:
        pig_col.name = "GoldenSunPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "GoldenSunPig_Mesh"
    ob.data.name = "GoldenSunPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "GoldenSunPig_Armature"
    arm.data.name = "GoldenSunPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "GoldenSunPig")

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

    # 1. Classify base body islands, remap body UVs to [0.010, 0.720] x [0.010, 0.990], paint color attributes
    parts = classify_islands(ob)
    ear_verts = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    tail_verts = parts["tail"]["verts"]
    base_poly_count = len(ob.data.polygons)
    ear_polys_base = {p.index for p in ob.data.polygons if p.vertices[0] in ear_verts}
    tail_polys_base = {p.index for p in ob.data.polygons if p.vertices[0] in tail_verts}

    remap_body_uvs(ob, u_min=0.010, u_max=0.720, v_min=0.010, v_max=0.990)
    paint_body_color_attributes(ob, parts)

    # 2. Build 3D Props (Sunburst Halo + Left & Right Feathered Angel Wings)
    halo_ob = create_sunburst_halo_object(pig_col)
    wing_l_ob = create_angel_wing_object(pig_col, side=+1, v_span=(0.262, 0.618))
    wing_r_ob = create_angel_wing_object(pig_col, side=-1, v_span=(0.632, 0.990))

    prop_tris = {
        "base": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "halo": sum(len(p.vertices) - 2 for p in halo_ob.data.polygons),
        "wing_l": sum(len(p.vertices) - 2 for p in wing_l_ob.data.polygons),
        "wing_r": sum(len(p.vertices) - 2 for p in wing_r_ob.data.polygons),
    }

    # 3. Join Sunburst Halo & Angel Wings cleanly into single unified GoldenSunPig_Mesh
    base_uv_name = ob.data.uv_layers.active.name
    for p_ob in (halo_ob, wing_l_ob, wing_r_ob):
        p_ob.data.uv_layers.active.name = base_uv_name
        p_ob.matrix_world.identity()

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    halo_ob.select_set(True)
    wing_l_ob.select_set(True)
    wing_r_ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(
        object=ob,
        active_object=ob,
        selected_objects=[ob, halo_ob, wing_l_ob, wing_r_ob],
        selected_editable_objects=[ob, halo_ob, wing_l_ob, wing_r_ob],
    ):
        r = bpy.ops.object.join()
        if r != {"FINISHED"}:
            raise RuntimeError(f"Failed to join GoldenSunPig props: {r}")

    # Enforce <= 4 influences & normalize across entire unified mesh
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=0.0005)

    # 4. Build & assign Lookdev Material
    mat = build_golden_sun_lookdev_material()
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
        prop_attr = ob.data.color_attributes["PropData"]
        halo_polys = {p.index for p in ob.data.polygons if 0.20 < prop_attr.data[p.loop_start].color[2] < 0.50}
        wing_polys = {p.index for p in ob.data.polygons if prop_attr.data[p.loop_start].color[2] > 0.55}
        part_sets = {
            "halo": halo_polys,
            "wings": wing_polys,
            "ears": ear_polys_base,
            "tail": tail_polys_base,
        }
        clearance_res = check_animated_pose_clearance(ob, arm, part_sets)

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
    sc.view_settings.exposure = 0.14

    # Bright warm studio dome so 24K brushed gold reflects bright warm light (never dark!)
    world = bpy.data.worlds.new("_PreviewWorld")
    sc.world = world
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.70, 0.66, 0.60, 1.0)  # Warm bright studio bounce floor
    e_mid = ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.94, 0.93, 0.91, 1.0)
    ramp.color_ramp.elements[-1].position = 0.85
    ramp.color_ramp.elements[-1].color = (1.0, 0.99, 0.97, 1.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.35
    mr.inputs["From Max"].default_value = 0.65
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72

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

    add_area("Key", (+1.9, -2.3, 2.5), (0, 0, 0.58), 210, 2.2, (1.0, 0.985, 0.955))
    add_area("Fill", (-2.4, -1.7, 1.5), (0, 0, 0.55), 115, 2.6, (0.98, 0.985, 1.0))
    add_area("Rim", (-0.4, +2.6, 2.3), (0, 0, 0.60), 145, 2.2, (1.0, 0.98, 0.95))

    cam_data = bpy.data.cameras.new("_PreviewCam")
    cam_data.lens = 58.0
    cam = bpy.data.objects.new("_PreviewCam", cam_data)
    lcol.objects.link(cam)
    sc.camera = cam

    target = Vector((0.0, 0.0, 0.60))
    views = [
        ("hero34", Vector((+1.70, -1.75, 0.96))),
        ("front",  Vector((0.0, -2.45, 0.66))),
        ("left",   Vector((+2.45, 0.0, 0.64))),
        ("right",  Vector((-2.45, 0.0, 0.64))),
        ("top",    Vector((0.0, -0.02, 2.85))),
        ("back",   Vector((0.0, +2.45, 0.70))),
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
    p = argparse.ArgumentParser(description="Build Golden Sun Pig (P019)")
    p.add_argument("--preview-render", default=None, help="Optional 6-view Cycles preview PNG path")
    p.add_argument("--check-clearance", action="store_true", help="Check animated pose clearance across Idle/Walk/HappyHop")
    args = p.parse_args(argv)

    ob, arm = build_golden_sun_pig(check_clearance=args.check_clearance)
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
