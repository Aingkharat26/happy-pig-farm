"""Build BlueberryMuffinPig (R008, Rare, หมูมัฟฟินบลูเบอร์รี) from NormalPig.blend (read-only).

Soft bakery-cream and lavender-purple body with cute blueberry spot speckles painted in the
lookdev shader, pastel cream snout/belly, deep berry hooves, plus a Head-mounted fluted paper
cupcake/muffin liner hat topped with a creamy frosting swirl, 3 plump 3D blueberries, and a
tiny mint leaf (all rigidly weighted to `Head`, `|X| <= 0.090` for ear clearance).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_blueberry_muffin_pig.py -- --check-poke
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

SPECIES = "BlueberryMuffinPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear
# Body palette — Cozy Bakery Cream, Soft Lavender & Deep Berry
COL_COAT = "#FAF0DF"          # soft bakery-cream
COL_LAVENDER = "#BBA4DF"      # soft lavender-purple coat patches
COL_LAVENDER_SOFT = "#D3C2EC" # lighter lavender ear/blend accent
COL_BELLY = "#FFF9EE"         # pastel cream belly
COL_SNOUT = "#FCEAD2"         # pastel cream snout
COL_NOSTRIL = "#B5839A"       # soft berry-mauve nostrils
COL_CHEEK = "#E8B0CF"         # soft berry-blush cheeks
COL_INNER_EAR = "#EAD7F6"     # pastel lilac inner ear
COL_EYE = "#1E182B"           # glossy dark berry-black eyes
COL_HOOF = "#3D295B"          # deep berry hooves
COL_TAIL = "#C6B2E6"          # soft lavender tail
COL_SPECKLE = "#3B478E"       # cute blueberry spot speckles
COL_SPECKLE_HALO = "#8A7AC4"  # baked-blueberry batter halo

# Prop palette — Fluted Muffin Liner, Creamy Frosting, 3 Blueberries, Tiny Mint Leaf
COL_LINER = "#E6C496"         # cozy golden-tan fluted bakery paper liner
COL_LINER_STRIPE = "#B392DC"  # pastel lavender liner pinstripe
COL_FROSTING = "#FFFBF2"      # creamy vanilla frosting swirl
COL_BERRY = "#2B377E"         # plump blueberry indigo
COL_BERRY_BLOOM = "#5568B8"   # waxy dusty-blue berry highlight
COL_MINT = "#49A960"          # fresh tiny mint leaf

HAT_CENTER_Y = -0.28
HAT_MAX_X = 0.088             # strict ear clearance <= 0.090
EMBED = 0.005                 # 5 mm embed into head crown for 0 floating islands


# ---------------------------------------------------------------------------
# Mesh / UV / Rigging prop helper
# ---------------------------------------------------------------------------
def _finish_prop(bm, name, ob, bone="Head"):
    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    max_x = max((abs(v.co.x) for v in bm.verts), default=0.0)
    bm.free()
    if max_x > HAT_MAX_X:
        raise RuntimeError(f"{name} exceeds ear clearance: max|X|={max_x:.4f} > {HAT_MAX_X}")

    prop = bpy.data.objects.new(name, me)
    for c in ob.users_collection:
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

    pc.assign_rigid_bone_weights(prop, bone)
    return prop, max_x


def _crown_profile(body_bvh, r_check=0.056):
    """Raycast crown apex and perimeter ring so the liner base embeds cleanly everywhere."""
    hit_c = body_bvh.ray_cast(Vector((0.0, HAT_CENTER_Y, 1.3)), Vector((0, 0, -1)), 1.0)
    if hit_c[0] is None:
        raise RuntimeError("crown center raycast missed")
    crown_z = hit_c[0].z
    ring_zs = [crown_z]
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        h = body_bvh.ray_cast(
            Vector((r_check * math.cos(a), HAT_CENTER_Y + r_check * math.sin(a), 1.3)),
            Vector((0, 0, -1)),
            1.0,
        )
        if h[0] is not None:
            ring_zs.append(h[0].z)
    return crown_z, min(ring_zs)


# ---------------------------------------------------------------------------
# 1. Fluted Paper Cupcake/Muffin Liner Hat
# ---------------------------------------------------------------------------
def build_muffin_liner(ob, crown_z, min_ring_z):
    bm = bmesh.new()
    n_flutes = 24
    segs = n_flutes * 2  # 48 circumferential segments (ridge + valley per flute)
    r_bot = 0.058
    r_top = 0.078
    flute_amp_bot = 0.0024
    flute_amp_top = 0.0050

    base_z = min_ring_z - EMBED
    rim_z = crown_z + 0.048

    # Vertical rings: bottom -> outer flared fluted wall -> rolled rim -> recessed top cap
    ring_specs = [
        (0.00, r_bot, flute_amp_bot, 0.0),
        (0.32, r_bot + 0.32 * (r_top - r_bot), 0.0030, 0.0),
        (0.68, r_bot + 0.68 * (r_top - r_bot), 0.0039, 0.0),
        (0.96, r_top, flute_amp_top, 0.0014),
        (1.00, r_top - 0.0035, flute_amp_top * 0.65, 0.0016),
        (0.92, r_top - 0.0110, flute_amp_top * 0.25, 0.0),
    ]

    rings = []
    for t, r_base, amp, z_scallop in ring_specs:
        z = base_z + t * (rim_z - base_z)
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            pleat = math.cos(n_flutes * a)
            r = r_base + amp * pleat
            zi = z + z_scallop * pleat
            ring.append(bm.verts.new((r * math.cos(a), HAT_CENTER_Y + r * math.sin(a), zi)))
        rings.append(ring)

    # Connect rings with clean quads
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    # Closed bottom cap (pointing -Z) & recessed top cap (pointing +Z)
    v_bot_c = bm.verts.new((0.0, HAT_CENTER_Y, base_z))
    v_top_c = bm.verts.new((0.0, HAT_CENTER_Y, base_z + 0.88 * (rim_z - base_z)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((v_bot_c, rings[0][j], rings[0][i]))
        bm.faces.new((v_top_c, rings[-1][i], rings[-1][j]))

    prop, max_x = _finish_prop(bm, "MuffinLiner", ob, "Head")
    return prop, base_z, rim_z, max_x


# ---------------------------------------------------------------------------
# 2. Creamy Frosting Swirl (Muffin-cream cushion + piped star-tip spiral)
# ---------------------------------------------------------------------------
def build_frosting_swirl(ob, rim_z):
    bm = bmesh.new()

    # Base creamy dome nestled inside liner rim (embedded 6 mm below rim_z)
    dome_z = rim_z + 0.005
    m_dome = Matrix.Translation((0.0, HAT_CENTER_Y, dome_z)) @ Matrix.Diagonal((0.070, 0.070, 0.024, 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=10, radius=1.0, matrix=m_dome)

    # Piped whipped-cream spiral (2.15 turns, star-fluted tube tapering to soft-serve peak)
    n_steps = 44
    prof_segs = 12
    turns = 2.15
    spiral_h = 0.056
    start_z = rim_z + 0.009

    def spiral_center(t):
        ang = turns * 2.0 * math.pi * t + math.radians(20)
        # Smooth radius taper with cute slight curl at tip
        rad = 0.052 * ((1.0 - t) ** 1.08)
        if t > 0.88:
            # Tiny playful tip curl
            curl = (t - 0.88) / 0.12
            rad += 0.004 * math.sin(curl * math.pi)
        z = start_z + spiral_h * (t ** 0.92)
        return Vector((rad * math.cos(ang), HAT_CENTER_Y + rad * math.sin(ang), z))

    centers = [spiral_center(k / (n_steps - 1)) for k in range(n_steps)]
    tube_rings = []
    for k, c in enumerate(centers):
        t = k / (n_steps - 1)
        if k == 0:
            tang = (centers[1] - centers[0]).normalized()
        elif k == n_steps - 1:
            tang = (centers[-1] - centers[-2]).normalized()
        else:
            tang = (centers[k + 1] - centers[k - 1]).normalized()

        up_ref = Vector((0.0, 0.0, 1.0))
        if abs(tang.dot(up_ref)) > 0.95:
            up_ref = Vector((1.0, 0.0, 0.0))
        side = tang.cross(up_ref).normalized()
        binorm = side.cross(tang).normalized()

        r_tube = 0.0215 * (1.0 - 0.82 * (t ** 1.15))
        ring = []
        for j in range(prof_segs):
            phi = 2.0 * math.pi * j / prof_segs + 0.25 * t * 2.0 * math.pi
            # 6-lobe star-tip piping flutes
            flute = 1.0 + 0.11 * math.cos(6.0 * phi)
            rj = r_tube * flute
            pt = c + (side * math.cos(phi) + binorm * math.sin(phi)) * rj
            ring.append(bm.verts.new(pt))
        tube_rings.append(ring)

    for r0, r1 in zip(tube_rings[:-1], tube_rings[1:]):
        for j in range(prof_segs):
            jn = (j + 1) % prof_segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    # Cap both ends of spiral cleanly
    v_start = bm.verts.new(centers[0] - (centers[1] - centers[0]).normalized() * 0.008)
    v_tip = bm.verts.new(centers[-1] + Vector((0.0, 0.0, 0.005)))
    for j in range(prof_segs):
        jn = (j + 1) % prof_segs
        bm.faces.new((v_start, tube_rings[0][jn], tube_rings[0][j]))
        bm.faces.new((v_tip, tube_rings[-1][j], tube_rings[-1][jn]))

    prop, max_x = _finish_prop(bm, "MuffinFrosting", ob, "Head")
    return prop, max_x


# ---------------------------------------------------------------------------
# 3. Three Plump 3D Blueberries (with subtle 5-point calyx dimple)
# ---------------------------------------------------------------------------
def build_blueberries(ob, rim_z):
    bm = bmesh.new()
    # (offset_x, offset_y, offset_z_from_rim, radius, tilt_x_deg, tilt_y_deg)
    # Nestled firmly into the frosting swirl so every berry embeds >= 4 mm
    specs = [
        (-0.031, -0.035, 0.031, 0.0165, -28.0, -24.0),  # front-left plump berry
        (+0.032, -0.024, 0.029, 0.0156, -22.0, +28.0),  # front-right berry
        (-0.005, +0.030, 0.039, 0.0150, +24.0, -6.0),   # rear-top berry
    ]
    for ox, oy, oz, rad, rx, ry in specs:
        loc = Vector((ox, HAT_CENTER_Y + oy, rim_z + oz))
        rot = Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(ry), 4, "Y")
        # Slightly oblate plump blueberry shape
        scale = Matrix.Diagonal((rad, rad, rad * 0.88, 1.0))
        m = Matrix.Translation(loc) @ rot @ scale
        ret = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0, matrix=m)
        inv_m = m.inverted()
        for v in ret["verts"]:
            p = inv_m @ v.co
            if p.z > 0.72:
                # Subtle 5-point blueberry crown & central dimple
                r_xy = math.hypot(p.x, p.y)
                ang = math.atan2(p.y, p.x)
                if r_xy < 0.25:
                    p.z -= 0.16 * (1.0 - r_xy / 0.25)
                elif r_xy < 0.58:
                    crown = 0.075 * max(0.0, math.cos(5.0 * ang))
                    p.z += crown
            v.co = m @ p

    prop, max_x = _finish_prop(bm, "MuffinBlueberries", ob, "Head")
    return prop, max_x


# ---------------------------------------------------------------------------
# 4. Tiny Mint Leaf tucked beside frosting peak
# ---------------------------------------------------------------------------
def build_mint_leaf(ob, rim_z):
    bm = bmesh.new()
    # Positioned on upper right-rear of swirl, stem base embedded firmly in frosting
    loc = Vector((+0.024, HAT_CENTER_Y + 0.013, rim_z + 0.047))
    rot = (
        Matrix.Rotation(math.radians(38.0), 4, "Z")
        @ Matrix.Rotation(math.radians(-26.0), 4, "Y")
        @ Matrix.Rotation(math.radians(14.0), 4, "X")
    )
    scale = Matrix.Diagonal((0.023, 0.0122, 0.0032, 1.0))
    m = Matrix.Translation(loc) @ rot @ scale
    ret = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1.0, matrix=m)
    inv_m = m.inverted()
    for v in ret["verts"]:
        p = inv_m @ v.co
        # Pointed leaf tip (+X), tapered stem (-X), gentle arch + center vein crease
        if p.x > 0.0:
            p.y *= max(0.18, 1.0 - 0.65 * (p.x ** 1.4))
        else:
            p.y *= max(0.32, 1.0 - 0.50 * ((-p.x) ** 1.3))
        p.z += 0.35 * (1.0 - p.x * p.x) - 0.22 * abs(p.y)
        v.co = m @ p

    prop, max_x = _finish_prop(bm, "MuffinMintLeaf", ob, "Head")
    return prop, max_x


# ---------------------------------------------------------------------------
# Color Attributes (PartBase, PartMask, IslandMask, PropData)
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts, n_base_verts, prop_ranges):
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
    a_prop = fresh("PropData")  # R=liner, G=frosting, B=blueberry, A=mint

    snout_v = parts["snout"]["verts"]
    ear_v = parts["ear_l"]["verts"] | parts["ear_r"]["verts"]
    ear_l = parts["ear_l"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v, tail_v = parts["hooves"], parts["tail"]["verts"]
    coat = L(COL_COAT)[:3]

    r_liner, r_frost, r_berry, r_mint = prop_ranges
    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0] if orig_mask else (1, 1, 0, 1)
        pdata = (0.0, 0.0, 0.0, 0.0)
        if v0 >= n_base_verts:
            if r_liner[0] <= v0 < r_liner[1]:
                base, pdata = (*L(COL_LINER)[:3], 0.72), (1.0, 0.0, 0.0, 0.0)
            elif r_frost[0] <= v0 < r_frost[1]:
                base, pdata = (*L(COL_FROSTING)[:3], 0.38), (0.0, 1.0, 0.0, 0.0)
            elif r_berry[0] <= v0 < r_berry[1]:
                base, pdata = (*L(COL_BERRY)[:3], 0.30), (0.0, 0.0, 1.0, 0.0)
            else:
                base, pdata = (*L(COL_MINT)[:3], 0.46), (0.0, 0.0, 0.0, 1.0)
            mask, isl = (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in eye_v:
            base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*L(COL_HOOF)[:3], 0.36), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.45), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.62), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*coat, 0.58), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*L(COL_TAIL)[:3], 0.56), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*coat, 0.58), (1, 0, 0, 1), (1, 0, 0, 0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
            a_prop.data[li].color = pdata
    me.update()


# ---------------------------------------------------------------------------
# Shader Helpers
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


def ellipsoid(nodes, links, pos, center, radii, edge_in=0.7, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x, y = loc
    d = _vec_math(nodes, links, "SUBTRACT", pos, tuple(center), (x, y))
    s = _vec_math(nodes, links, "MULTIPLY", d, tuple(1.0 / r for r in radii), (x + 160, y))
    ln = _vec_math(nodes, links, "LENGTH", s, None, (x + 320, y))
    return _smooth(nodes, links, ln, edge_in, edge_out, strength, 0.0, (x + 480, y))


def max_chain(nodes, links, socks, loc):
    cur = socks[0]
    for i, s in enumerate(socks[1:]):
        cur = pc.max_math(nodes, links, cur, s, (loc[0] + 180 * i, loc[1]))
    return cur


# ---------------------------------------------------------------------------
# Lookdev Material (Dielectric — --no-metallic)
# ---------------------------------------------------------------------------
def build_material():
    mat = bpy.data.materials.new(f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (3200, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (3550, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-2000, 0)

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

    attr_base = attr("PartBase", (-1700, 800))
    sep_mask = sep(attr("PartMask", (-1700, 520)), (-1480, 520))
    sep_isl = sep(attr("IslandMask", (-1700, 260)), (-1480, 260))
    attr_prop = attr("PropData", (-1700, 0))
    sep_prop = sep(attr_prop, (-1480, 0))
    body = sep_isl.outputs["Red"]
    ear_any = pc.max_math(nodes, links, sep_isl.outputs["Green"], sep_isl.outputs["Blue"], (-1240, 260))

    sxyz = nodes.new("ShaderNodeSeparateXYZ")
    sxyz.location = (-1700, -280)
    links.new(tc.outputs["Object"], sxyz.inputs["Vector"])
    ax = nodes.new("ShaderNodeMath")
    ax.operation = "ABSOLUTE"
    ax.location = (-1480, -220)
    links.new(sxyz.outputs["X"], ax.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1260, -220)
    links.new(ax.outputs["Value"], sym.inputs["X"])
    links.new(sxyz.outputs["Y"], sym.inputs["Y"])
    links.new(sxyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    col = attr_base.outputs["Color"]

    # 1. Soft lavender-purple body patches (organic muffin-glaze back, rump & flanks)
    wn = nodes.new("ShaderNodeTexNoise")
    wn.noise_dimensions = "3D"
    wn.inputs["Scale"].default_value = 7.5
    wn.inputs["Detail"].default_value = 2.0
    wn.location = (-1000, -520)
    links.new(sym_v, wn.inputs["Vector"])
    cen = _vec_math(nodes, links, "SUBTRACT", wn.outputs["Color"], (0.5, 0.5, 0.5), (-780, -520))
    wp = nodes.new("ShaderNodeVectorMath")
    wp.operation = "SCALE"
    wp.location = (-580, -520)
    wp.inputs["Scale"].default_value = 0.055
    links.new(cen, wp.inputs[0])
    warped = _vec_math(nodes, links, "ADD", sym_v, wp.outputs["Vector"], (-380, -520))

    lav_blobs = [
        ((0.00, 0.25, 0.76), (0.24, 0.22, 0.14)),   # soft lavender rump saddle
        ((0.00, -0.02, 0.80), (0.18, 0.18, 0.12)),  # mid-back lavender blend
        ((0.33, 0.14, 0.52), (0.12, 0.18, 0.15)),   # flank lavender patch (mirrored)
        ((0.28, -0.16, 0.54), (0.10, 0.12, 0.11)),  # shoulder lavender touch
    ]
    lav_masks = [
        ellipsoid(nodes, links, warped, c, r, 0.30, 1.0, 1.0, (0, -680 - 240 * i))
        for i, (c, r) in enumerate(lav_blobs)
    ]
    lav_patch = max_chain(nodes, links, lav_masks, (900, -800))
    lav_patch = pc.mul_math(nodes, links, lav_patch, body, (1480, -800))
    lav_patch = _smooth(nodes, links, lav_patch, 0.20, 0.72, 0.0, 0.92, (1660, -800))
    col = pc.mix_rgba(nodes, links, lav_patch, col, L(COL_LAVENDER), (200, 740))

    # Soft lavender outer ear tint (tips & outer backs)
    ear_lav = _smooth(nodes, links, ax.outputs["Value"], 0.18, 0.33, 0.25, 0.95, (0, -1660))
    ear_lav = pc.mul_math(nodes, links, ear_lav, ear_any, (220, -1660))
    col = pc.mix_rgba(nodes, links, ear_lav, col, L(COL_LAVENDER_SOFT), (440, 720))

    # 2. Cute blueberry spot speckles (non-mirrored 3D Voronoi on body, masked off belly & face)
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 11.5
    vor.inputs["Randomness"].default_value = 0.88
    vor.location = (-860, -1980)
    links.new(tc.outputs["Object"], vor.inputs["Vector"])

    vor_col = sep(vor, (-640, -2140))
    # Keep ~48% of Voronoi cells as scattered blueberry speckles
    cell_keep = _smooth(nodes, links, vor_col.outputs["Red"], 0.48, 0.56, 0.0, 1.0, (-420, -2140))
    # Restrict speckles to upper/flank/rump body (keep face & belly clean)
    y_allow = _smooth(nodes, links, sxyz.outputs["Y"], -0.34, -0.20, 0.0, 1.0, (-640, -2360))
    z_allow = _smooth(nodes, links, sxyz.outputs["Z"], 0.27, 0.38, 0.0, 1.0, (-640, -2540))
    spec_zone = pc.mul_math(nodes, links, y_allow, z_allow, (-420, -2420))
    spec_zone = pc.mul_math(nodes, links, spec_zone, body, (-220, -2420))
    spec_zone = pc.mul_math(nodes, links, spec_zone, cell_keep, (-20, -2300))

    # Soft baked-blueberry batter halo + crisp blueberry dot core
    halo_d = _smooth(nodes, links, vor.outputs["Distance"], 0.14, 0.30, 0.52, 0.0, (-220, -1920))
    halo_f = pc.mul_math(nodes, links, halo_d, spec_zone, (180, -1960))
    dot_d = _smooth(nodes, links, vor.outputs["Distance"], 0.13, 0.19, 1.0, 0.0, (-220, -2100))
    dot_f = pc.mul_math(nodes, links, dot_d, spec_zone, (180, -2140))

    col = pc.mix_rgba(nodes, links, halo_f, col, L(COL_SPECKLE_HALO), (720, 680))
    col = pc.mix_rgba(nodes, links, dot_f, col, L(COL_SPECKLE), (980, 660))

    # 3. Pastel cream belly
    belly = ellipsoid(nodes, links, sym_v, (0.0, 0.14, 0.22), (0.21, 0.42, 0.17), 0.52, 1.0, 1.0, (-640, 560))
    belly = pc.mul_math(nodes, links, belly, body, (-400, 560))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (1240, 640))

    # 4. Soft berry-blush cheeks & pastel lilac inner ears
    cheek = ellipsoid(nodes, links, sym_v, (0.208, -0.445, 0.565), (0.085, 0.085, 0.07), 0.10, 1.0, 0.80, (0, -2740))
    cheek = pc.mul_math(nodes, links, cheek, body, (700, -2740))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (1500, 600))
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (1740, 560))

    # 5. Prop lookdev accents:
    #    - Liner: subtle pastel lavender vertical flute stripes
    liner_w = nodes.new("ShaderNodeTexWave")
    liner_w.wave_type = "BANDS"
    liner_w.bands_direction = "X"
    liner_w.inputs["Scale"].default_value = 26.0
    liner_w.inputs["Distortion"].default_value = 0.2
    liner_w.location = (1100, -1400)
    links.new(tc.outputs["Object"], liner_w.inputs["Vector"])
    liner_stripe = _smooth(nodes, links, liner_w.outputs["Fac"], 0.35, 0.65, 0.0, 0.55, (1320, -1400))
    liner_stripe = pc.mul_math(nodes, links, liner_stripe, sep_prop.outputs["Red"], (1560, -1400))
    col = pc.mix_rgba(nodes, links, liner_stripe, col, L(COL_LINER_STRIPE), (1980, 520))

    #    - Blueberries: waxy dusty-blue top bloom highlight
    berry_bloom = _smooth(nodes, links, sxyz.outputs["Z"], 1.035, 1.072, 0.0, 0.55, (1320, -1660))
    berry_bloom = pc.mul_math(nodes, links, berry_bloom, sep_prop.outputs["Blue"], (1560, -1660))
    col = pc.mix_rgba(nodes, links, berry_bloom, col, L(COL_BERRY_BLOOM), (2240, 480))

    links.new(col, bsdf.inputs["Base Color"])

    # Subtle micro-roughness variation on coat
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 32.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1900, -560)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.03
    rmap.inputs["To Max"].default_value = 0.03
    rmap.location = (2120, -560)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (2340, -560), clamp=False)
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (2560, -520)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmul, radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    return mat


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def build():
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    body_verts = sorted(parts["body"]["verts"])
    body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])
    n_base_verts = len(ob.data.vertices)
    n_base_polys = len(ob.data.polygons)

    crown_z, min_ring_z = _crown_profile(body_bvh)
    liner, base_z, rim_z, lx = build_muffin_liner(ob, crown_z, min_ring_z)
    frosting, fx = build_frosting_swirl(ob, rim_z)
    berries, bx = build_blueberries(ob, rim_z)
    mint, mx = build_mint_leaf(ob, rim_z)
    props = [liner, frosting, berries, mint]

    # Record vertex index ranges after join order: [ob, liner, frosting, berries, mint]
    cur = n_base_verts
    prop_ranges = []
    for p in props:
        nv = len(p.data.vertices)
        prop_ranges.append((cur, cur + nv))
        cur += nv

    print(
        f"@@MUFFIN@@ crown_z={crown_z:.4f} min_ring_z={min_ring_z:.4f} base_z={base_z:.4f} "
        f"rim_z={rim_z:.4f} max|X|={max(lx, fx, bx, mx):.4f}"
    )

    pc.pack_props_uv_atlas(ob, props)
    pc.join_props_and_normalize_weights(ob, props, limit=4)

    paint_color_attributes(ob, parts, n_base_verts, prop_ranges)
    ob.data.materials.clear()
    ob.data.materials.append(build_material())
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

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
            bbox_filter=((-0.12, 0.12), (-0.50, -0.05), (0.80, 1.25)),
        )
        print("@@POKE@@" + json.dumps(rep))
        if not rep["pass"]:
            raise SystemExit("pose poke-through detected")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()
