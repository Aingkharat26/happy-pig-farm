"""Build Spotted Mocha Pig (P002) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 1:1 unified P001 v2 topology (13,410 tris, 6,727 verts, single UVMap,
0.7535 x 1.3064 x 1.0000 m, facing -Y, hoof soles at Z=0.0), 24-bone armature
(`SpottedMochaPig_Armature`), skin weights, and 3 looping 30fps actions
(`Idle`, `Walk`, `HappyHop`) + NLA tracks.

Authors the 100% 3D Object-coordinate + Face-Corner Color Attribute lookdev
shader (`M_SpottedMochaPig_Lookdev`) styled to match Option C (`Spotted Mocha`)
for seamless UV-seam-free 2K Cycles OPTIX baking.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_spotted_mocha_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_spotted_mocha_pig.py -- --preview-render preview.png
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "SpottedMochaPig")
OUT_BLEND = os.path.join(OUT_DIR, "SpottedMochaPig.blend")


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


def paint_color_attributes(ob):
    """Update Face-Corner Color Attributes (`PartBase`, `PartMask`, `IslandMask`) for Spotted Mocha (P002)."""
    me = ob.data
    parts = classify_islands(ob)

    body_v = parts["body"]["verts"]
    snout_v = parts["snout"]["verts"]
    ear_l_v = parts["ear_l"]["verts"]
    ear_r_v = parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]

    # Read original PartMask to preserve exact nostril & inner-ear face boundaries
    old_mask_attr = me.color_attributes.get("PartMask")
    if old_mask_attr is None:
        raise RuntimeError("Source P001 mesh missing PartMask color attribute")

    orig_mask_data = [tuple(old_mask_attr.data[i].color) for i in range(len(old_mask_attr.data))]

    # Ensure target attributes exist cleanly as BYTE/FLOAT CORNER color attributes
    def ensure_attr(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    attr_base = ensure_attr("PartBase")
    attr_mask = ensure_attr("PartMask")
    attr_isl = ensure_attr("IslandMask")

    # Palette (linear RGBA where A = base roughness)
    col_coat = srgb_to_linear("#36251F")[:3]        # Rich dark espresso-brown coat
    col_snout = srgb_to_linear("#B37167")[:3]       # Dusty-rose mocha snout
    col_nostril = srgb_to_linear("#63302D")[:3]     # Deeper cocoa-berry recessed nostrils
    col_eye = srgb_to_linear("#1E120D")[:3]         # Glossy espresso-black button eyes
    col_hoof = srgb_to_linear("#241814")[:3]        # Dark chocolate-obsidian hooves

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.06)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.34)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in snout_v:
            # Original PartMask.G > 0.5 => outer snout; else recessed nostrils
            if om[1] > 0.5:
                base = (*col_snout, 0.44)
                mask = (0.0, 1.0, 0.0, 1.0)
            else:
                base = (*col_nostril, 0.62)
                mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.60 if is_inner else 0.58)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 1.0, 0.0, 0.0)  # G = ear_l (+X, viewer's right in 3/4)
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.60 if is_inner else 0.58)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 0.0, 1.0, 0.0)  # B = ear_r (-X, viewer's left in 3/4)
        elif v0 in tail_v:
            base = (*col_coat, 0.58)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 1.0)  # A = tail
        else:
            # Main body + head + legs
            base = (*col_coat, 0.58)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (1.0, 0.0, 0.0, 0.0)  # R = body

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl

    me.update()


def _add_ellipsoid_spot(nodes, links, pos_socket, center, radii, edge_in=0.82, edge_out=1.00, strength=1.0, loc=(0, 0)):
    """Build a crisp-soft stylized 3D ellipsoid mask node chain from a (warped) 3D position socket."""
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

    mr = nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.inputs["From Min"].default_value = edge_in
    mr.inputs["From Max"].default_value = edge_out
    mr.inputs["To Min"].default_value = strength
    mr.inputs["To Max"].default_value = 0.0
    mr.location = (x0 + 540, y0)
    links.new(length.outputs["Value"], mr.inputs["Value"])
    return mr.outputs["Result"]


def _combine_max(nodes, links, sock_a, sock_b, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = "MAXIMUM"
    n.use_clamp = True
    n.location = loc
    links.new(sock_a, n.inputs[0])
    links.new(sock_b, n.inputs[1])
    return n.outputs["Value"]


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


def build_spotted_mocha_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for Option C: Spotted Mocha.

    Zero view-dependent nodes => 2K Cycles OPTIX baking reproduces every spot, ear patch,
    snout gradient, and glossy eye 1:1 seamlessly across UV seams!
    """
    mat = bpy.data.materials.new(name="M_SpottedMochaPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (2200, 100)
    out.location = (2550, 100)

    # --- Inputs: Object coordinates + Face-Corner Color Attributes ---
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

    # Separate raw XYZ + symmetric |X|
    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1300, -220)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1080, -160)
    links.new(sep_xyz.outputs["X"], abs_x.inputs[0])

    # --- Gentle Organic 3D Noise Warp for Stylized Hand-Painted Spot Contours ---
    # Two warp scales: fine organic edge wobble (eye/forehead) and broad painterly wave (back saddle)
    warp_noise_body = nodes.new("ShaderNodeTexNoise")
    warp_noise_body.inputs["Scale"].default_value = 3.8
    warp_noise_body.inputs["Detail"].default_value = 2.0
    warp_noise_body.inputs["Roughness"].default_value = 0.45
    warp_noise_body.location = (-1300, -520)
    links.new(tex_coord.outputs["Object"], warp_noise_body.inputs["Vector"])

    warp_center = nodes.new("ShaderNodeVectorMath")
    warp_center.operation = "SUBTRACT"
    warp_center.inputs[1].default_value = (0.5, 0.5, 0.5)
    warp_center.location = (-1080, -520)
    links.new(warp_noise_body.outputs["Color"], warp_center.inputs[0])

    # Mild warp (0.052m) for face/flank chestnut spots (organic hand-painted feel)
    warp_small = nodes.new("ShaderNodeVectorMath")
    warp_small.operation = "SCALE"
    warp_small.inputs["Scale"].default_value = 0.052
    warp_small.location = (-880, -450)
    links.new(warp_center.outputs["Vector"], warp_small.inputs[0])

    pos_warp_small = nodes.new("ShaderNodeVectorMath")
    pos_warp_small.operation = "ADD"
    pos_warp_small.location = (-680, -420)
    links.new(tex_coord.outputs["Object"], pos_warp_small.inputs[0])
    links.new(warp_small.outputs["Vector"], pos_warp_small.inputs[1])

    # Broader organic wave (0.095m) for the creamy-tan back saddle
    warp_large = nodes.new("ShaderNodeVectorMath")
    warp_large.operation = "SCALE"
    warp_large.inputs["Scale"].default_value = 0.095
    warp_large.location = (-880, -640)
    links.new(warp_center.outputs["Vector"], warp_large.inputs[0])

    pos_warp_large = nodes.new("ShaderNodeVectorMath")
    pos_warp_large.operation = "ADD"
    pos_warp_large.location = (-680, -620)
    links.new(tex_coord.outputs["Object"], pos_warp_large.inputs[0])
    links.new(warp_large.outputs["Vector"], pos_warp_large.inputs[1])

    # Subtle overall plush coat micro-variation (keeps dark espresso rich & organic, not flat)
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
    coat_var_mr.inputs["To Max"].default_value = 0.18
    coat_var_mr.location = (-460, 740)
    links.new(coat_noise.outputs["Fac"], coat_var_mr.inputs["Value"])

    coat_var_fac = _mul_math(nodes, links, coat_var_mr.outputs["Result"], sep_mask.outputs["Red"], (-260, 740))
    col_cur = _mix_rgba(nodes, links, coat_var_fac, attr_base.outputs["Color"], srgb_to_linear("#3D2A23"), (-60, 620))

    # =========================================================================
    # SPOTS ON BODY (masked strictly by IslandMask.Red = Body)
    # =========================================================================
    col_chestnut = srgb_to_linear("#7F5138")      # Rich warm roasted-chestnut stylized spots (clearly distinct from cream-tan)
    col_chestnut_soft = srgb_to_linear("#784C35") # Slightly deeper chestnut ear accent
    col_cream_tan = srgb_to_linear("#CBA078")     # Warm creamy-tan saddle & left ear patch

    # 1. Left-Eye Chestnut Patch (viewer's foreground eye at +X: +0.151, -0.523, 0.703)
    # Rounded organic kidney patch framing the left eye snugly & curving onto upper-mid cheek!
    eye_patch_main = _add_ellipsoid_spot(
        nodes, links, pos_warp_small.outputs["Vector"],
        center=(+0.182, -0.488, 0.696),
        radii=(0.126, 0.124, 0.118),
        edge_in=0.82, edge_out=1.00,
        loc=(-420, -180),
    )
    eye_patch_lobe = _add_ellipsoid_spot(
        nodes, links, pos_warp_small.outputs["Vector"],
        center=(+0.228, -0.438, 0.666),
        radii=(0.088, 0.088, 0.084),
        edge_in=0.80, edge_out=1.00,
        loc=(-420, -390),
    )
    eye_patch = _combine_max(nodes, links, eye_patch_main, eye_patch_lobe, (340, -240))

    # 2. Forehead / Crown Chestnut Patch (visible peeking on upper-right forehead in 3/4 view)
    forehead_spot = _add_ellipsoid_spot(
        nodes, links, pos_warp_small.outputs["Vector"],
        center=(-0.085, -0.395, 0.908),
        radii=(0.128, 0.126, 0.098),
        edge_in=0.78, edge_out=1.00,
        loc=(-420, -600),
    )

    # 3. Left Hind-Flank Chestnut Teardrop Spot (clearly visible below rear saddle lobe in 3/4 Hero!)
    rump_l_spot = _add_ellipsoid_spot(
        nodes, links, pos_warp_small.outputs["Vector"],
        center=(+0.295, +0.238, 0.422),
        radii=(0.106, 0.086, 0.114),
        edge_in=0.80, edge_out=1.00,
        loc=(-420, -810),
    )

    # 4. Balancing Right-Side (-X) Chestnut Spots (organically shaped for 360° Roblox gameplay)
    flank_r_spot = _add_ellipsoid_spot(
        nodes, links, pos_warp_small.outputs["Vector"],
        center=(-0.295, +0.215, 0.465),
        radii=(0.108, 0.126, 0.096),
        edge_in=0.80, edge_out=1.00,
        loc=(-420, -1020),
    )
    shoulder_r_spot = _add_ellipsoid_spot(
        nodes, links, pos_warp_small.outputs["Vector"],
        center=(-0.258, -0.025, 0.565),
        radii=(0.084, 0.096, 0.072),
        edge_in=0.80, edge_out=1.00,
        loc=(-420, -1230),
    )

    # Combine all body chestnut spots
    ch_12 = _combine_max(nodes, links, eye_patch, forehead_spot, (540, -340))
    ch_34 = _combine_max(nodes, links, rump_l_spot, flank_r_spot, (540, -760))
    ch_345 = _combine_max(nodes, links, ch_34, shoulder_r_spot, (720, -880))
    ch_all = _combine_max(nodes, links, ch_12, ch_345, (900, -520))
    ch_body_fac = _mul_math(nodes, links, ch_all, sep_isl.outputs["Red"], (1080, -420))

    col_cur = _mix_rgba(nodes, links, ch_body_fac, col_cur, col_chestnut, (520, 580))

    # 5. Large Creamy-Tan Saddle / Back Patch (sweeps across upper back & drapes onto left +X flank)
    saddle_front = _add_ellipsoid_spot(
        nodes, links, pos_warp_large.outputs["Vector"],
        center=(+0.135, +0.155, 0.720),
        radii=(0.255, 0.175, 0.205),
        edge_in=0.82, edge_out=1.00,
        loc=(-420, -1480),
    )
    saddle_rear = _add_ellipsoid_spot(
        nodes, links, pos_warp_large.outputs["Vector"],
        center=(+0.215, +0.342, 0.608),
        radii=(0.185, 0.152, 0.165),
        edge_in=0.82, edge_out=1.00,
        loc=(-420, -1690),
    )
    saddle_raw = _combine_max(nodes, links, saddle_front, saddle_rear, (540, -1580))
    saddle_body_fac = _mul_math(nodes, links, saddle_raw, sep_isl.outputs["Red"], (760, -1520))

    col_cur = _mix_rgba(nodes, links, saddle_body_fac, col_cur, col_cream_tan, (820, 520))

    # =========================================================================
    # EAR STYLING (Option C: Creamy-Tan Left Ear + Warm Chestnut Right Ear Accent)
    # =========================================================================
    # Left Ear (+X, viewer's right in 3/4): creamy-tan upper crest & outer fold!
    # Use warped Z height on IslandMask.Green (outer ear only: 1 - PartMask.Blue)
    sep_warp_s = nodes.new("ShaderNodeSeparateXYZ")
    sep_warp_s.location = (-420, -1920)
    links.new(pos_warp_small.outputs["Vector"], sep_warp_s.inputs["Vector"])

    ear_l_z = nodes.new("ShaderNodeMapRange")
    ear_l_z.interpolation_type = "SMOOTHSTEP"
    ear_l_z.clamp = True
    ear_l_z.inputs["From Min"].default_value = 0.848
    ear_l_z.inputs["From Max"].default_value = 0.892
    ear_l_z.inputs["To Min"].default_value = 0.0
    ear_l_z.inputs["To Max"].default_value = 1.0
    ear_l_z.location = (-200, -1920)
    links.new(sep_warp_s.outputs["Z"], ear_l_z.inputs["Value"])

    # Outer ear mask = 1.0 - inner_ear(Blue)
    inv_inner = nodes.new("ShaderNodeMath")
    inv_inner.operation = "SUBTRACT"
    inv_inner.use_clamp = True
    inv_inner.inputs[0].default_value = 1.0
    inv_inner.location = (-200, -2140)
    links.new(sep_mask.outputs["Blue"], inv_inner.inputs[1])

    ear_l_outer = _mul_math(nodes, links, sep_isl.outputs["Green"], inv_inner.outputs["Value"], (20, -1980))
    ear_l_cream_fac = _mul_math(nodes, links, ear_l_z.outputs["Result"], ear_l_outer, (220, -1940))

    col_cur = _mix_rgba(nodes, links, ear_l_cream_fac, col_cur, col_cream_tan, (1080, 460))

    # Right Ear (-X, viewer's left in 3/4): warm chestnut base/edge blending up from forehead spot!
    ear_r_spot = _add_ellipsoid_spot(
        nodes, links, pos_warp_small.outputs["Vector"],
        center=(-0.215, -0.310, 0.875),
        radii=(0.115, 0.115, 0.115),
        edge_in=0.65, edge_out=1.00,
        loc=(-420, -2340),
    )
    ear_r_outer = _mul_math(nodes, links, sep_isl.outputs["Blue"], inv_inner.outputs["Value"], (20, -2340))
    ear_r_ch_fac = _mul_math(nodes, links, ear_r_spot, ear_r_outer, (220, -2340))

    col_cur = _mix_rgba(nodes, links, ear_r_ch_fac, col_cur, col_chestnut_soft, (1280, 400))

    # Inner Ear Pocket Gradient (both ears, PartMask.Blue): warm cocoa-mocha hollow, deeper near skull
    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-860, -160)
    links.new(abs_x.outputs["Value"], comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    sub_ear_in = nodes.new("ShaderNodeVectorMath")
    sub_ear_in.operation = "SUBTRACT"
    sub_ear_in.inputs[1].default_value = (0.235, -0.280, 0.875)
    sub_ear_in.location = (-420, -2580)
    links.new(comb_sym.outputs["Vector"], sub_ear_in.inputs[0])

    len_ear_in = nodes.new("ShaderNodeVectorMath")
    len_ear_in.operation = "LENGTH"
    len_ear_in.location = (-220, -2580)
    links.new(sub_ear_in.outputs["Vector"], len_ear_in.inputs[0])

    mr_ear_in = nodes.new("ShaderNodeMapRange")
    mr_ear_in.interpolation_type = "SMOOTHSTEP"
    mr_ear_in.clamp = True
    mr_ear_in.inputs["From Min"].default_value = 0.02
    mr_ear_in.inputs["From Max"].default_value = 0.18
    mr_ear_in.inputs["To Min"].default_value = 0.88
    mr_ear_in.inputs["To Max"].default_value = 0.35
    mr_ear_in.location = (-20, -2580)
    links.new(len_ear_in.outputs["Value"], mr_ear_in.inputs["Value"])

    ear_in_fac = _mul_math(nodes, links, mr_ear_in.outputs["Result"], sep_mask.outputs["Blue"], (200, -2580))
    col_cur = _mix_rgba(nodes, links, ear_in_fac, col_cur, srgb_to_linear("#6E4635"), (1480, 340))

    # =========================================================================
    # SNOUT SOFT DEPTH GRADIENT & SMILE CREASE ACCENT
    # =========================================================================
    # Subtle soft shading along snout sides/rear rim so dusty-rose mocha snout blends plushly
    mr_snout_y = nodes.new("ShaderNodeMapRange")
    mr_snout_y.interpolation_type = "SMOOTHSTEP"
    mr_snout_y.clamp = True
    mr_snout_y.inputs["From Min"].default_value = -0.600
    mr_snout_y.inputs["From Max"].default_value = -0.535
    mr_snout_y.inputs["To Min"].default_value = 0.0
    mr_snout_y.inputs["To Max"].default_value = 0.45
    mr_snout_y.location = (600, -2580)
    links.new(sep_xyz.outputs["Y"], mr_snout_y.inputs["Value"])

    snout_rim_fac = _mul_math(nodes, links, mr_snout_y.outputs["Result"], sep_mask.outputs["Green"], (820, -2580))
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#965C54"), (1680, 280))

    # Cute subtle warm-espresso smile crease accent directly inside the carved smile groove
    mul_x2 = nodes.new("ShaderNodeMath")
    mul_x2.operation = "MULTIPLY"
    mul_x2.location = (420, -2820)
    links.new(abs_x.outputs["Value"], mul_x2.inputs[0])
    links.new(abs_x.outputs["Value"], mul_x2.inputs[1])

    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (600, -2820)
    links.new(mul_x2.outputs["Value"], ma_curve.inputs[0])

    sub_dz = nodes.new("ShaderNodeMath")
    sub_dz.operation = "SUBTRACT"
    sub_dz.location = (780, -2820)
    links.new(sep_xyz.outputs["Z"], sub_dz.inputs[0])
    links.new(ma_curve.outputs["Value"], sub_dz.inputs[1])

    sub_dy_sm = nodes.new("ShaderNodeMath")
    sub_dy_sm.operation = "SUBTRACT"
    sub_dy_sm.inputs[1].default_value = -0.508
    sub_dy_sm.location = (780, -2960)
    links.new(sep_xyz.outputs["Y"], sub_dy_sm.inputs[0])

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (960, -2860)
    links.new(abs_x.outputs["Value"], comb_sm.inputs["X"])
    links.new(sub_dy_sm.outputs["Value"], comb_sm.inputs["Y"])
    links.new(sub_dz.outputs["Value"], comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.056, 1.0 / 0.050, 1.0 / 0.011)
    scale_sm.location = (1140, -2860)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (1320, -2860)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = nodes.new("ShaderNodeMapRange")
    map_sm.interpolation_type = "SMOOTHSTEP"
    map_sm.clamp = True
    map_sm.inputs["From Min"].default_value = 0.0
    map_sm.inputs["From Max"].default_value = 1.0
    map_sm.inputs["To Min"].default_value = 0.78
    map_sm.inputs["To Max"].default_value = 0.0
    map_sm.location = (1500, -2860)
    links.new(len_sm.outputs["Value"], map_sm.inputs["Value"])

    mul_sm = _mul_math(nodes, links, map_sm.outputs["Result"], sep_isl.outputs["Red"], (1700, -2860))
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#251612"), (1880, 220))

    links.new(col_cur, bsdf.inputs["Base Color"])

    # =========================================================================
    # ROUGHNESS & PLUSH SUBSURFACE
    # =========================================================================
    # Subtle organic roughness breakup (~0.53-0.60) on coat ONLY; keeps eyes pure 0.06 & hooves 0.34!
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 28.0
    noise_r.inputs["Detail"].default_value = 4.0
    noise_r.location = (1140, -640)
    links.new(tex_coord.outputs["Object"], noise_r.inputs["Vector"])

    map_nr = nodes.new("ShaderNodeMapRange")
    map_nr.clamp = True
    map_nr.inputs["From Min"].default_value = 0.25
    map_nr.inputs["From Max"].default_value = 0.75
    map_nr.inputs["To Min"].default_value = -0.035
    map_nr.inputs["To Max"].default_value = +0.035
    map_nr.location = (1360, -640)
    links.new(noise_r.outputs["Fac"], map_nr.inputs["Value"])

    mul_nr = nodes.new("ShaderNodeMath")
    mul_nr.operation = "MULTIPLY"
    mul_nr.location = (1580, -640)
    links.new(map_nr.outputs["Result"], mul_nr.inputs[0])
    links.new(sep_mask.outputs["Red"], mul_nr.inputs[1])

    add_rough = nodes.new("ShaderNodeMath")
    add_rough.operation = "ADD"
    add_rough.use_clamp = True
    add_rough.location = (1800, -560)
    links.new(attr_base.outputs["Alpha"], add_rough.inputs[0])
    links.new(mul_nr.outputs["Value"], add_rough.inputs[1])
    links.new(add_rough.outputs["Value"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5

    # Subtle warm subsurface (0.08) on skin only for plush-vinyl lookdev
    mul_sss = nodes.new("ShaderNodeMath")
    mul_sss.operation = "MULTIPLY"
    mul_sss.inputs[1].default_value = 0.08
    mul_sss.location = (1800, -760)
    links.new(sep_mask.outputs["Red"], mul_sss.inputs[0])
    if "Subsurface Weight" in bsdf.inputs:
        links.new(mul_sss.outputs["Value"], bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    return mat


def build_spotted_mocha_pig():
    if not os.path.exists(SRC_BLEND):
        raise FileNotFoundError(f"Read-only P001 base blend not found: {SRC_BLEND}")

    # Load P001 base blend cleanly (read-only; we NEVER save back to SRC_BLEND)
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

    # Remove References collection & objects
    for col in list(bpy.data.collections):
        if "ref" in col.name.lower():
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)

    # Rename Collection, Mesh, Armature cleanly to SpottedMochaPig_*
    pig_col = bpy.data.collections.get("NormalPig")
    if pig_col:
        pig_col.name = "SpottedMochaPig"

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "SpottedMochaPig_Mesh"
    ob.data.name = "SpottedMochaPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "SpottedMochaPig_Armature"
    arm.data.name = "SpottedMochaPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "SpottedMochaPig")

    # Put armature in REST pose while editing attributes/checking dimensions
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Verify Armature modifier points to SpottedMochaPig_Armature
    for m in ob.modifiers:
        if m.type == "ARMATURE":
            m.object = arm

    # Clean out old NormalPig materials and images
    ob.data.materials.clear()
    for m in list(bpy.data.materials):
        m.use_fake_user = False
        bpy.data.materials.remove(m, do_unlink=True)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im, do_unlink=True)

    # Paint Spotted Mocha face-corner color attributes & assign new lookdev material
    paint_color_attributes(ob)
    mat = build_spotted_mocha_lookdev_material()
    ob.data.materials.append(mat)
    if ob.data.polygons:
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    # Restore POSE mode (frame 1) so animations/NLA are ready
    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # Measure REST dimensions for reporting
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    pts = [v.co for v in ob.data.vertices]
    dims = [round(max(p[k] for p in pts) - min(p[k] for p in pts), 4) for k in range(3)]
    min_z = round(min(p.z for p in pts), 4)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    arm.data.pose_position = "POSE"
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
        "dims_rest_m": dims,
        "min_z_rest": min_z,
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
    """Render a fast 6-view Cycles GPU lookdev preview (3/4 Hero, Left, Right, Front, Top, Back) to check spots."""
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

    add_area("Key", (+1.9, -2.3, 2.4), (0, 0, 0.50), 220, 2.0, (1.0, 0.985, 0.97))
    add_area("Fill", (-2.4, -1.7, 1.4), (0, 0, 0.48), 110, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.4, +2.6, 2.3), (0, 0, 0.50), 140, 2.2, (1.0, 0.97, 0.96))

    cam_d = bpy.data.cameras.new("_PrevCam")
    cam_o = bpy.data.objects.new("_PrevCam", cam_d)
    lcol.objects.link(cam_o)
    sc.camera = cam_o

    center = Vector((0.0, 0.01, 0.50))
    views = [
        ("HERO34", "PERSP", 58.0, center + Vector((0.80, -0.78, 0.16)).normalized() * 2.55, center + Vector((0, -0.02, 0.01))),
        ("LEFT",   "ORTHO", 1.55, Vector((+3.0, 0.0, 0.50)), center),
        ("RIGHT",  "ORTHO", 1.55, Vector((-3.0, 0.0, 0.50)), center),
        ("FRONT",  "ORTHO", 1.45, Vector((0.0, -3.0, 0.50)), center),
        ("TOP",    "ORTHO", 1.55, Vector((0.0, 0.01, 3.0)),  center),
        ("BACK",   "ORTHO", 1.45, Vector((0.0, +3.0, 0.50)), center),
    ]

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tiles = []
    for label, ctype, val, loc, tgt in views:
        cam_d.type = ctype
        if ctype == "ORTHO":
            cam_d.ortho_scale = val
        else:
            cam_d.lens = val
        cam_o.location = loc
        if label == "TOP":
            cam_o.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        else:
            cam_o.rotation_euler = (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler()
        tp = os.path.join(os.path.dirname(out_path), f"_prev_{label}.png")
        sc.render.filepath = tp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tp, check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(h, w, 4))
        bpy.data.images.remove(im)
        os.remove(tp)

    top_row = np.concatenate([tiles[0], tiles[1], tiles[2]], axis=1)
    bot_row = np.concatenate([tiles[3], tiles[4], tiles[5]], axis=1)
    grid = np.concatenate([bot_row, top_row], axis=0)
    oh, ow, _ = grid.shape
    out_im = bpy.data.images.new("_PrevGrid", width=ow, height=oh, alpha=False, is_data=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(grid.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"RENDERED PREVIEW: {out_path} ({ow}x{oh})")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--preview-render", default=None)
    args = p.parse_args(argv)
    ob, arm = build_spotted_mocha_pig()
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
