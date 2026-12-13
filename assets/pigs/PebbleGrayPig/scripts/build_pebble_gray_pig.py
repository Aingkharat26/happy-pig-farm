"""Build PebbleGrayPig (U008, Uncommon Tier) from read-only NormalPig.blend.

Warm pebble gray body (#9E9A93) with soft white pebble-like spots around the body,
and 1 small dried autumn leaf (warm orange-brown) tucked behind the left ear
(Head-rigid weight, stem embedded 4 mm into head behind ear, clear of animated ear sweep).

Run:
  blender -b --factory-startup --python-exit-code 1 -P assets/pigs/PebbleGrayPig/scripts/build_pebble_gray_pig.py -- --check-poke
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "PebbleGrayPig"
OUT_DIR = os.path.join(ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, f"{SPECIES}.blend")

L = pc.srgb_to_linear
# Pig palette (slightly deeper base so warm pebble gray reads cleanly under studio & Roblox lighting)
COL_COAT = L("#8B867E")        # warm pebble gray body (reads as #9E9A93 under neutral lighting)
COL_SPOT = L("#FAF8F4")        # soft white pebble-like spots
COL_BELLY = L("#A39E96")       # subtle lighter warm gray grain variation
COL_SNOUT = L("#D5B0AA")       # warm dusty-pink snout
COL_NOSTRIL = L("#A77C76")     # deeper dusty-pink nostrils
COL_CHEEK = L("#DDAEA6")       # subtle warm cheek blush
COL_EYE = L("#1D1714")         # glossy dark espresso eyes
COL_HOOF = L("#4B4742")        # dark pebble-slate hooves
COL_TAIL_TIP = L("#F2EFE9")    # soft white tail tip accent

# Dried autumn leaf palette
COL_LEAF_MID = L("#C96228")    # warm autumn orange-brown
COL_LEAF_GOLD = L("#E28F3A")   # golden-amber midrib glow
COL_LEAF_EDGE = L("#753517")   # dried russet-brown edges
COL_LEAF_STEM = L("#552813")   # dark brown dried stem

# Soft white pebble-like spots around the body: (center, radii) in Object space
# (+X = pig's left, facing -Y, +Z = up). Rounded smooth river-pebble silhouettes.
PEBBLE_SPOTS = [
    ((0.02, -0.02, 0.90), (0.125, 0.145, 0.095)),   # upper back pebble
    ((-0.14, 0.14, 0.84), (0.095, 0.115, 0.085)),   # right mid-back pebble
    ((0.15, 0.21, 0.80), (0.080, 0.095, 0.075)),    # left rump pebble
    ((-0.09, 0.34, 0.72), (0.090, 0.095, 0.080)),   # right rump pebble
    ((0.32, 0.05, 0.56), (0.095, 0.135, 0.110)),    # left flank large pebble
    ((0.30, -0.22, 0.62), (0.068, 0.082, 0.070)),   # left shoulder pebble
    ((0.28, 0.25, 0.50), (0.068, 0.080, 0.072)),    # left haunch pebble
    ((-0.32, -0.10, 0.56), (0.092, 0.130, 0.105)),  # right flank large pebble
    ((-0.30, 0.18, 0.52), (0.072, 0.090, 0.078)),   # right haunch pebble
    ((-0.29, -0.34, 0.60), (0.062, 0.072, 0.064)),  # right shoulder pebble
    ((0.04, -0.34, 0.95), (0.065, 0.075, 0.058)),   # small crown pebble
]
CHEEKS = [
    ((0.205, -0.50, 0.625), (0.055, 0.075, 0.055)),
    ((-0.205, -0.50, 0.625), (0.055, 0.075, 0.055)),
]


def _ensure_attr(me, name):
    if name in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[name])
    return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")


def paint_base_color_attributes(ob, parts):
    """Paint PartBase (RGB=albedo, A=roughness), PartMask (R=coat, G=snout, B=inner_ear), PropData (A=0 for pig)."""
    me = ob.data
    old = me.color_attributes.get("PartMask")
    if old is None:
        raise RuntimeError("NormalPig mesh missing PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))]

    attr_base = _ensure_attr(me, "PartBase")
    attr_mask = _ensure_attr(me, "PartMask")
    attr_prop = _ensure_attr(me, "PropData")

    snout_v = parts["snout"]["verts"]
    ear_v = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]

    for poly in me.polygons:
        v0 = poly.vertices[0]
        om = orig_mask[poly.loop_start]
        if v0 in eye_v:
            base, mask = (*COL_EYE[:3], 0.06), (0.0, 0.0, 0.0, 1.0)
        elif v0 in hoof_v:
            base, mask = (*COL_HOOF[:3], 0.38), (0.0, 0.0, 0.0, 1.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*COL_SNOUT[:3], 0.45), (0.0, 1.0, 0.0, 1.0)
            else:
                base, mask = (*COL_NOSTRIL[:3], 0.62), (0.0, 0.0, 0.0, 1.0)
        elif v0 in tail_v:
            ymean = sum(me.vertices[i].co.y for i in poly.vertices) / len(poly.vertices)
            col = COL_TAIL_TIP if ymean > 0.60 else COL_COAT
            base, mask = (*col[:3], 0.58), (0.0, 0.0, 0.0, 1.0)
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*COL_COAT[:3], 0.60 if inner else 0.58), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
        else:
            base, mask = (*COL_COAT[:3], 0.58), (1.0, 0.0, 0.0, 1.0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_prop.data[li].color = (0.0, 0.0, 0.0, 0.0)
    me.update()


# ---------------------------------------------------------------------------
# 3D Prop: Small Dried Autumn Leaf Tucked Behind Left Ear
# ---------------------------------------------------------------------------
def _leaf_half_width(t):
    """Organic oak/maple-inspired autumn leaf silhouette half-width for t in [0, 1]."""
    if t <= 0.0 or t >= 1.0:
        return 0.003
    # Broad teardrop base tapering to a pointed tip with 3 gentle autumn lobes
    env = math.sin(math.pi * (t ** 0.72)) * (1.0 - 0.16 * t)
    lobe = 1.0 + 0.20 * math.sin(3.0 * math.pi * t - 0.35) * math.sin(math.pi * t)
    return max(0.0035, 0.068 * env * lobe)


def build_autumn_leaf_prop(body_bvh, col):
    """Build 1 watertight dried autumn leaf + stem tucked behind Ear_L, embedded 4 mm into head."""
    # Anchor point on head surface behind Ear_L (Ear_L rest Y in [-0.405, -0.199], X in [+0.109, +0.377])
    probe = Vector((0.140, -0.148, 0.878))
    hit_loc, hit_nrm, _, _ = body_bvh.find_nearest(probe)
    if hit_loc is None:
        raise RuntimeError("Failed to find head surface behind Ear_L for leaf anchor")
    hit_nrm = hit_nrm.normalized()

    # Embed stem root 4 mm inside the head mesh so qa_check reports 0 floating islands
    anchor = hit_loc - hit_nrm * 0.004

    # Local leaf frame:
    # +Y_loc = along stem/midrib (angled up, slightly back +Y, and gently outward +X, clear of Ear_L)
    # +Z_loc = leaf face normal (facing forward-outward-up so leaf reads clearly from 3/4, Front, Side, Top)
    axis_y = Vector((0.46, 0.38, 0.80)).normalized()
    ref_z = Vector((0.62, -0.60, 0.50)).normalized()
    axis_x = axis_y.cross(ref_z).normalized()
    axis_z = axis_x.cross(axis_y).normalized()

    xform = Matrix((
        (axis_x.x, axis_y.x, axis_z.x, anchor.x),
        (axis_x.y, axis_y.y, axis_z.y, anchor.y),
        (axis_x.z, axis_y.z, axis_z.z, anchor.z),
        (0.0, 0.0, 0.0, 1.0),
    ))

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Part A: Tapered dried stem (petiole) from y_loc = -0.004 (embedded) to +0.036
    stem_rings = 7
    stem_segs = 8
    stem_ring_verts = []
    for i in range(stem_rings):
        s = i / (stem_rings - 1)
        yl = -0.004 + s * 0.040
        # Slight organic S-curve along stem
        xl = 0.002 * math.sin(s * math.pi)
        zl = 0.003 * (s ** 1.5)
        rad = 0.0042 * (1.0 - 0.35 * s)
        ring = []
        for j in range(stem_segs):
            ang = 2.0 * math.pi * j / stem_segs
            pt = Vector((xl + rad * math.cos(ang), yl, zl + rad * math.sin(ang)))
            v = bm.verts.new(xform @ pt)
            ring.append(v)
        stem_ring_verts.append((s, ring))

    stem_faces = []
    for i in range(stem_rings - 1):
        s0, r0 = stem_ring_verts[i]
        s1, r1 = stem_ring_verts[i + 1]
        for j in range(stem_segs):
            jn = (j + 1) % stem_segs
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            u0, u1 = j / stem_segs, (j + 1) / stem_segs
            for lp, uv in zip(f.loops, ((0.02 + 0.14 * u0, 0.05 + 0.35 * s0),
                                        (0.02 + 0.14 * u1, 0.05 + 0.35 * s0),
                                        (0.02 + 0.14 * u1, 0.05 + 0.35 * s1),
                                        (0.02 + 0.14 * u0, 0.05 + 0.35 * s1))):
                lp[uv_layer].uv = uv
            stem_faces.append(f)
    # Cap both ends of stem with clean triangle fans (watertight, 0 n-gons, non-zero UV disks)
    for is_top, ring, (cu, cv) in (
        (False, stem_ring_verts[0][1], (0.09, 0.55)),
        (True, stem_ring_verts[-1][1], (0.09, 0.75)),
    ):
        center_co = sum((v.co for v in ring), Vector((0.0, 0.0, 0.0))) / len(ring)
        vc = bm.verts.new(center_co)
        for j in range(stem_segs):
            jn = (j + 1) % stem_segs
            a0 = 2.0 * math.pi * j / stem_segs
            a1 = 2.0 * math.pi * jn / stem_segs
            uv0 = (cu + 0.055 * math.cos(a0), cv + 0.055 * math.sin(a0))
            uv1 = (cu + 0.055 * math.cos(a1), cv + 0.055 * math.sin(a1))
            if is_top:
                f = bm.faces.new((vc, ring[j], ring[jn]))
                uvs = ((cu, cv), uv0, uv1)
            else:
                f = bm.faces.new((vc, ring[jn], ring[j]))
                uvs = ((cu, cv), uv1, uv0)
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
            stem_faces.append(f)

    # Part B: Sculpted dried autumn leaf blade (solid closed shell, overlapping stem top by 6 mm)
    # Grid of (nu x nv) on top and bottom surfaces, stitched cleanly around the perimeter.
    ny = 14
    nx = 9  # odd so center midrib is an exact edge column
    leaf_len = 0.155
    y_start = 0.030

    top_grid = []
    bot_grid = []
    uv_meta = {}  # vert -> (t_along, s_across)

    for iy in range(ny):
        t = iy / (ny - 1)
        yl = y_start + t * leaf_len
        hw = _leaf_half_width(t)
        # Gentle dried-leaf arch along length + tip curl
        arch_z = 0.003 + 0.011 * math.sin(t * math.pi) - 0.014 * (t ** 2.6)
        side_drift = 0.005 * math.sin(t * math.pi * 1.2)
        row_top = []
        row_bot = []
        for ix in range(nx):
            s = (ix / (nx - 1)) * 2.0 - 1.0  # -1..+1 across leaf width
            xl = side_drift + s * hw
            # Dried cup curl (edges curl slightly up in +Z, midrib dips slightly, subtle wavy margin)
            cup = 0.0085 * (s * s) * math.sin(math.pi * min(1.0, t * 0.92 + 0.06))
            wave = 0.0025 * (s * s) * math.sin(5.0 * math.pi * t + 0.6 * s)
            # Midrib ridge on underside/topside
            midrib = 0.0018 * math.exp(-((s * 4.5) ** 2)) * (1.0 - 0.6 * t)
            # Solid thickness: thicker near midrib & base, tapered at margins (still >= 2.2 mm to avoid z-fighting)
            half_th = 0.0013 + 0.0016 * (1.0 - abs(s)) * (1.0 - 0.55 * t)

            z_mid = arch_z + cup + wave
            pt_t = Vector((xl, yl, z_mid + half_th + midrib * 0.6))
            pt_b = Vector((xl, yl, z_mid - half_th - midrib * 0.8))
            vt = bm.verts.new(xform @ pt_t)
            vb = bm.verts.new(xform @ pt_b)
            row_top.append(vt)
            row_bot.append(vb)
            uv_meta[vt] = (t, s)
            uv_meta[vb] = (t, s)
        top_grid.append(row_top)
        bot_grid.append(row_bot)

    blade_faces = []
    # Top surface (+Z)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm.faces.new((
                top_grid[iy][ix],
                top_grid[iy][ix + 1],
                top_grid[iy + 1][ix + 1],
                top_grid[iy + 1][ix],
            ))
            for lp in f.loops:
                t, s = uv_meta[lp.vert]
                lp[uv_layer].uv = (0.22 + 0.36 * (0.5 + 0.5 * s), 0.05 + 0.90 * t)
            blade_faces.append(f)

    # Bottom surface (-Z, reversed winding)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm.faces.new((
                bot_grid[iy][ix],
                bot_grid[iy + 1][ix],
                bot_grid[iy + 1][ix + 1],
                bot_grid[iy][ix + 1],
            ))
            for lp in f.loops:
                t, s = uv_meta[lp.vert]
                lp[uv_layer].uv = (0.62 + 0.36 * (0.5 + 0.5 * s), 0.05 + 0.90 * t)
            blade_faces.append(f)

    # Stitch perimeter rim so the leaf blade is a clean closed manifold with non-zero UV strips
    for iy in range(ny - 1):
        t0 = iy / (ny - 1)
        t1 = (iy + 1) / (ny - 1)
        v0, v1 = 0.05 + 0.90 * t0, 0.05 + 0.90 * t1
        # Left edge (ix = 0)
        f_l = bm.faces.new((bot_grid[iy][0], top_grid[iy][0], top_grid[iy + 1][0], bot_grid[iy + 1][0]))
        for lp, uv in zip(f_l.loops, ((0.584, v0), (0.598, v0), (0.598, v1), (0.584, v1))):
            lp[uv_layer].uv = uv
        # Right edge (ix = nx - 1)
        f_r = bm.faces.new((top_grid[iy][nx - 1], bot_grid[iy][nx - 1], bot_grid[iy + 1][nx - 1], top_grid[iy + 1][nx - 1]))
        for lp, uv in zip(f_r.loops, ((0.602, v0), (0.616, v0), (0.616, v1), (0.602, v1))):
            lp[uv_layer].uv = uv
        blade_faces.extend((f_l, f_r))

    for ix in range(nx - 1):
        s0 = (ix / (nx - 1))
        s1 = ((ix + 1) / (nx - 1))
        u0, u1 = 0.22 + 0.36 * s0, 0.22 + 0.36 * s1
        # Base edge (iy = 0)
        f_b = bm.faces.new((top_grid[0][ix], bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1]))
        for lp, uv in zip(f_b.loops, ((u0, 0.038), (u0, 0.014), (u1, 0.014), (u1, 0.038))):
            lp[uv_layer].uv = uv
        # Tip edge (iy = ny - 1)
        f_t = bm.faces.new((bot_grid[ny - 1][ix], top_grid[ny - 1][ix], top_grid[ny - 1][ix + 1], bot_grid[ny - 1][ix + 1]))
        for lp, uv in zip(f_t.loops, ((u0, 0.962), (u0, 0.986), (u1, 0.986), (u1, 0.962))):
            lp[uv_layer].uv = uv
        blade_faces.extend((f_b, f_t))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Tag face indices before converting to mesh so we can paint PropData accurately
    stem_face_set = set(stem_faces)
    bm.faces.ensure_lookup_table()
    face_is_stem = [f in stem_face_set for f in bm.faces]

    me = bpy.data.meshes.new(f"{SPECIES}_AutumnLeaf_Mesh")
    bm.to_mesh(me)
    bm.free()

    # Smooth shading on leaf & stem
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))

    # Paint PartBase, PartMask (all 0 so pig coat patterns don't touch leaf), and PropData:
    # PropData = (t_along, abs_across, is_stem, 1.0)
    attr_base = _ensure_attr(me, "PartBase")
    attr_mask = _ensure_attr(me, "PartMask")
    attr_prop = _ensure_attr(me, "PropData")

    inv_xform = xform.inverted()
    for pi, poly in enumerate(me.polygons):
        is_stem = 1.0 if face_is_stem[pi] else 0.0
        base_col = (*COL_LEAF_STEM[:3], 0.78) if is_stem > 0.5 else (*COL_LEAF_MID[:3], 0.72)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            vco = inv_xform @ me.vertices[me.loops[li].vertex_index].co
            t_along = max(0.0, min(1.0, (vco.y - y_start) / leaf_len))
            hw = _leaf_half_width(t_along)
            abs_s = max(0.0, min(1.0, abs(vco.x) / max(hw, 0.003)))
            attr_base.data[li].color = base_col
            attr_mask.data[li].color = (0.0, 0.0, 0.0, 1.0)
            attr_prop.data[li].color = (t_along, abs_s, is_stem, 1.0)
    me.update()

    leaf_ob = bpy.data.objects.new(f"{SPECIES}_AutumnLeaf", me)
    col.objects.link(leaf_ob)
    pc.assign_rigid_bone_weights(leaf_ob, "Head")
    return leaf_ob, anchor


# ---------------------------------------------------------------------------
# Procedural Lookdev Material
# ---------------------------------------------------------------------------
def _ellipsoid_mask(nodes, links, pos, center, radii, soft=0.30, loc=(0, 0)):
    x0, y0 = loc
    sub = nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = center
    sub.location = (x0, y0)
    links.new(pos, sub.inputs[0])

    div = nodes.new("ShaderNodeVectorMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = radii
    div.location = (x0 + 180, y0)
    links.new(sub.outputs["Vector"], div.inputs[0])

    ln = nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    ln.location = (x0 + 360, y0)
    links.new(div.outputs["Vector"], ln.inputs[0])

    mr = nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.inputs["From Min"].default_value = 1.0 - soft
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    mr.location = (x0 + 540, y0)
    links.new(ln.outputs["Value"], mr.inputs["Value"])
    return mr.outputs["Result"]


def _math(nodes, links, op, a, b=None, loc=(0, 0), clamp=False):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = a
    else:
        links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = b
        else:
            links.new(b, n.inputs[1])
    return n.outputs["Value"]


def build_lookdev_material():
    mat = bpy.data.materials.new(name=f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    out = pc.find_node(nt, "OUTPUT_MATERIAL")
    bsdf.location, out.location = (2700, 100), (3050, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1600, 0)
    pos = tc.outputs["Object"]

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1600, 620)
    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1600, 400)
    attr_prop = nodes.new("ShaderNodeAttribute")
    attr_prop.attribute_name = "PropData"
    attr_prop.location = (-1600, 180)

    sep_m = nodes.new("ShaderNodeSeparateColor")
    sep_m.location = (-1380, 400)
    links.new(attr_mask.outputs["Color"], sep_m.inputs["Color"])
    coat, inner_ear = sep_m.outputs["Red"], sep_m.outputs["Blue"]

    sep_p = nodes.new("ShaderNodeSeparateColor")
    sep_p.location = (-1380, 180)
    links.new(attr_prop.outputs["Color"], sep_p.inputs["Color"])
    leaf_t, leaf_s, leaf_is_stem = sep_p.outputs["Red"], sep_p.outputs["Green"], sep_p.outputs["Blue"]
    is_leaf = attr_prop.outputs["Alpha"]

    # Subtle gentle organic warp for smooth river-pebble spots
    warp = nodes.new("ShaderNodeTexNoise")
    warp.noise_dimensions = "3D"
    warp.inputs["Scale"].default_value = 7.5
    warp.inputs["Detail"].default_value = 1.5
    warp.inputs["Roughness"].default_value = 0.45
    warp.location = (-1380, -200)
    links.new(pos, warp.inputs["Vector"])

    warp_scale = nodes.new("ShaderNodeVectorMath")
    warp_scale.operation = "SCALE"
    warp_scale.inputs["Scale"].default_value = 0.022
    warp_scale.location = (-1160, -340)
    links.new(warp.outputs["Color"], warp_scale.inputs[0])

    warp_add = nodes.new("ShaderNodeVectorMath")
    warp_add.operation = "ADD"
    warp_add.location = (-960, -200)
    links.new(pos, warp_add.inputs[0])
    links.new(warp_scale.outputs["Vector"], warp_add.inputs[1])
    wpos = warp_add.outputs["Vector"]

    # Soft white pebble-like spots around body (coat only)
    spot = None
    for i, (c, r) in enumerate(PEBBLE_SPOTS):
        m = _ellipsoid_mask(nodes, links, wpos, c, r, soft=0.24, loc=(-720, -450 - i * 190))
        spot = m if spot is None else pc.max_math(nodes, links, spot, m, (0 + 35 * i, -450 - i * 190))
    spot = pc.mul_math(nodes, links, spot, coat, loc=(900, -300))

    # Subtle pebble coat grain (very gentle natural stone-soft variation)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.noise_dimensions = "3D"
    grain.inputs["Scale"].default_value = 28.0
    grain.inputs["Detail"].default_value = 3.0
    grain.inputs["Roughness"].default_value = 0.55
    grain.location = (600, 620)
    links.new(pos, grain.inputs["Vector"])
    grain_fac = pc.mul_math(nodes, links, grain.outputs["Fac"], coat, loc=(820, 620))
    grain_fac = pc.mul_math(nodes, links, grain_fac, 0.08, loc=(980, 620))

    col = pc.mix_rgba(nodes, links, grain_fac, attr_base.outputs["Color"], COL_BELLY, loc=(1150, 520))
    col = pc.mix_rgba(nodes, links, spot, col, COL_SPOT, loc=(1360, 420))

    # Subtle warm cheek blush
    cheek = None
    for i, (c, r) in enumerate(CHEEKS):
        m = _ellipsoid_mask(nodes, links, pos, c, r, soft=0.72, loc=(-720, -2700 - i * 190))
        cheek = m if cheek is None else pc.max_math(nodes, links, cheek, m, (0, -2700 - i * 190))
    cheek = pc.mul_math(nodes, links, cheek, coat, loc=(900, -2700))
    cheek = pc.mul_math(nodes, links, cheek, 0.36, loc=(1080, -2700))
    no_spot = _math(nodes, links, "SUBTRACT", 1.0, spot, loc=(1080, -2520), clamp=True)
    cheek = pc.mul_math(nodes, links, cheek, no_spot, loc=(1260, -2700))
    col = pc.mix_rgba(nodes, links, cheek, col, COL_CHEEK, loc=(1560, 420))

    # Soft dusty-pink inner ear
    ie = pc.mul_math(nodes, links, inner_ear, 0.55, loc=(1560, 220))
    col = pc.mix_rgba(nodes, links, ie, col, COL_CHEEK, loc=(1760, 420))

    # Dried autumn leaf shading (warm orange-brown center, golden midrib, darker dried edges & mottle)
    leaf_noise = nodes.new("ShaderNodeTexNoise")
    leaf_noise.noise_dimensions = "3D"
    leaf_noise.inputs["Scale"].default_value = 38.0
    leaf_noise.inputs["Detail"].default_value = 4.0
    leaf_noise.inputs["Roughness"].default_value = 0.65
    leaf_noise.location = (900, 120)
    links.new(pos, leaf_noise.inputs["Vector"])

    # Midrib highlight near leaf_s == 0
    midrib_w = nodes.new("ShaderNodeMapRange")
    midrib_w.interpolation_type = "SMOOTHSTEP"
    midrib_w.clamp = True
    midrib_w.inputs["From Min"].default_value = 0.0
    midrib_w.inputs["From Max"].default_value = 0.28
    midrib_w.inputs["To Min"].default_value = 0.72
    midrib_w.inputs["To Max"].default_value = 0.0
    midrib_w.location = (1120, 40)
    links.new(leaf_s, midrib_w.inputs["Value"])

    # Dried darkened edge rim near leaf_s -> 1 or tip leaf_t -> 1
    edge_w = nodes.new("ShaderNodeMapRange")
    edge_w.interpolation_type = "SMOOTHSTEP"
    edge_w.clamp = True
    edge_w.inputs["From Min"].default_value = 0.55
    edge_w.inputs["From Max"].default_value = 1.0
    edge_w.inputs["To Min"].default_value = 0.0
    edge_w.inputs["To Max"].default_value = 0.85
    edge_w.location = (1120, -140)
    links.new(leaf_s, edge_w.inputs["Value"])

    tip_w = nodes.new("ShaderNodeMapRange")
    tip_w.interpolation_type = "SMOOTHSTEP"
    tip_w.clamp = True
    tip_w.inputs["From Min"].default_value = 0.72
    tip_w.inputs["From Max"].default_value = 1.0
    tip_w.inputs["To Min"].default_value = 0.0
    tip_w.inputs["To Max"].default_value = 0.55
    tip_w.location = (1120, -320)
    links.new(leaf_t, tip_w.inputs["Value"])

    edge_tot = pc.max_math(nodes, links, edge_w.outputs["Result"], tip_w.outputs["Result"], loc=(1340, -180))
    mottle = pc.mul_math(nodes, links, leaf_noise.outputs["Fac"], 0.35, loc=(1340, 120))
    edge_tot = pc.max_math(nodes, links, edge_tot, mottle, loc=(1520, -80))

    leaf_col = pc.mix_rgba(nodes, links, midrib_w.outputs["Result"], COL_LEAF_MID, COL_LEAF_GOLD, loc=(1520, 60))
    leaf_col = pc.mix_rgba(nodes, links, edge_tot, leaf_col, COL_LEAF_EDGE, loc=(1740, 20))
    leaf_col = pc.mix_rgba(nodes, links, leaf_is_stem, leaf_col, COL_LEAF_STEM, loc=(1960, 20))

    # Blend leaf shading onto leaf polygons only (is_leaf == 1.0)
    col = pc.mix_rgba(nodes, links, is_leaf, col, leaf_col, loc=(2220, 320))
    links.new(col, bsdf.inputs["Base Color"])

    # Roughness from PartBase.A, slight matte boost on dried leaf edges
    leaf_r_add = pc.mul_math(nodes, links, is_leaf, pc.mul_math(nodes, links, edge_tot, 0.12, loc=(1960, -300)), loc=(2160, -300))
    rough = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], leaf_r_add, loc=(2360, -240), clamp=True)
    links.new(rough, bsdf.inputs["Roughness"])

    # Subtle bump on dried leaf for organic crinkle
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.004
    bump.location = (2360, -480)
    leaf_bump_h = pc.mul_math(nodes, links, leaf_noise.outputs["Fac"], is_leaf, loc=(2160, -480))
    links.new(leaf_bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.04
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.012
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def check_ear_clearance(ob, arm, ear_vert_indices, prop_poly_indices, clips=None):
    """Verify minimum distance between animated Ear_L verts and the leaf prop across all clips."""
    sc = bpy.context.scene
    ad = arm.animation_data
    prev_act = ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_frame = sc.frame_current
    prev_pose = arm.data.pose_position
    prev_mutes = [(tr, tr.mute) for tr in ad.nla_tracks] if ad else []
    arm.data.pose_position = "POSE"
    for tr, _ in prev_mutes:
        tr.mute = True

    clip_list = clips if clips is not None else pc.DEFAULT_CLEARANCE_CLIPS
    prop_poly_set = set(prop_poly_indices)
    report = {}
    overall_min = 999.0
    try:
        for act_name, frames in clip_list:
            act = bpy.data.actions.get(act_name)
            if act is None:
                continue
            ad.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                ad.action_slot = act.slots[0]
            min_d = 999.0
            for f in frames:
                sc.frame_set(f)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                eo = ob.evaluated_get(dg)
                eme = eo.to_mesh()
                try:
                    bm_p = bmesh.new()
                    bm_p.from_mesh(eme)
                    bm_p.faces.ensure_lookup_table()
                    drop = [fa for fa in bm_p.faces if fa.index not in prop_poly_set]
                    if drop:
                        bmesh.ops.delete(bm_p, geom=drop, context="FACES")
                    loose = [v for v in bm_p.verts if not v.link_faces]
                    if loose:
                        bmesh.ops.delete(bm_p, geom=loose, context="VERTS")
                    bm_p.normal_update()
                    p_bvh = BVHTree.FromBMesh(bm_p)
                    bm_p.free()
                    for vi in ear_vert_indices:
                        loc, _, _, dist = p_bvh.find_nearest(eme.vertices[vi].co)
                        if loc is not None and dist < min_d:
                            min_d = dist
                finally:
                    eo.to_mesh_clear()
            overall_min = min(overall_min, min_d)
            report[act_name] = {"min_ear_clearance_m": round(min_d, 5)}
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

    return {"pass": overall_min >= 0.005, "min_ear_clearance_m": round(overall_min, 5), "clips": report}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--check-poke", action="store_true")
    args = p.parse_args(argv)

    ob, arm, col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])
    paint_base_color_attributes(ob, parts)

    base_poly_count = len(ob.data.polygons)
    leaf_ob, anchor = build_autumn_leaf_prop(body_bvh, col)

    # Pack single non-overlapping 2K UV atlas: base pig in [0.01, 0.78], leaf in [0.80, 0.99]
    uv_boxes = pc.pack_props_uv_atlas(ob, [leaf_ob])

    # Join leaf into base mesh and enforce <= 4 normalized weights
    pc.join_props_and_normalize_weights(ob, [leaf_ob], limit=4)

    mat = build_lookdev_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    prop_poly_indices = list(range(base_poly_count, len(ob.data.polygons)))
    poke_res = {"checked": False}
    ear_res = {"checked": False}
    if args.check_poke:
        poke_res = pc.check_pose_clearance(
            ob,
            arm,
            parts["body"]["verts"],
            prop_poly_indices,
            bbox_filter=((-0.05, 0.38), (-0.30, 0.05), (0.72, 1.15)),
        )
        ear_res = check_ear_clearance(ob, arm, parts["ear_l"]["verts"], prop_poly_indices)

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    me = ob.data
    pts = [v.co for v in me.vertices]
    info = {
        "ok": True,
        "mesh": ob.name,
        "armature": arm.name,
        "verts": len(me.vertices),
        "tris": sum(len(poly.vertices) - 2 for poly in me.polygons),
        "leaf_polys": len(prop_poly_indices),
        "leaf_anchor": [round(anchor.x, 4), round(anchor.y, 4), round(anchor.z, 4)],
        "uv_boxes": uv_boxes,
        "bones": len(arm.data.bones),
        "materials": [m.name for m in me.materials],
        "color_attrs": [a.name for a in me.color_attributes],
        "uv_maps": [u.name for u in me.uv_layers],
        "bounds": [round(max(pt[k] for pt in pts) - min(pt[k] for pt in pts), 4) for k in range(3)],
        "poke": poke_res,
        "ear_clearance": ear_res,
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("@@BUILD@@" + json.dumps(info))

    if args.check_poke:
        if not poke_res.get("pass", False):
            raise RuntimeError(f"Pose poke-through failed: {poke_res}")
        if not ear_res.get("pass", False):
            raise RuntimeError(f"Ear clearance failed: {ear_res}")


if __name__ == "__main__":
    main()
