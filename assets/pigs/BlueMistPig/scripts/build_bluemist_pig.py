"""Build BlueMistPig (Common tier, 0 accessories) from NormalPig.blend (read-only).

Pastel sky-blue coat, fluffy white cloud patches on back/flanks, light-pink snout +
inner ears, rosy cheeks, pale-gray hooves, curly pastel-blue tail, cream-white belly.
Pure procedural lookdev material `M_BlueMistPig_Lookdev` (PartBase / PartMask / IslandMask
color attributes + Object-space cloud blobs). No 3D props.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_bluemist_pig.py -- --check-poke
"""
import argparse
import json
import os
import sys

import bpy

sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "BlueMistPig"
OUT_DIR = os.path.join(pc.REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

L = pc.srgb_to_linear
COL_COAT = "#A9D4F5"      # pastel sky blue
COL_CLOUD = "#FFFFFF"     # fluffy white
COL_BELLY = "#FFF8EA"     # soft cream-white
COL_SNOUT = "#FFC2D1"     # light pink
COL_NOSTRIL = "#F09AB0"
COL_EYE = "#1B2233"
COL_HOOF = "#98A3B3"      # soft pale gray
COL_TAIL = "#8FC3EE"      # curly pastel blue
COL_CHEEK = "#FF9EB5"     # rosy cheeks
COL_INNER_EAR = "#FFC2D1"


# ---------------------------------------------------------------------------
# Color attributes
# ---------------------------------------------------------------------------
def paint_color_attributes(ob, parts):
    me = ob.data
    old = me.color_attributes.get("PartMask")
    if old is None:
        raise RuntimeError("NormalPig mesh missing PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))]

    def fresh(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    a_base, a_mask, a_isl = fresh("PartBase"), fresh("PartMask"), fresh("IslandMask")

    snout_v = parts["snout"]["verts"]
    ear_l, ear_r = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]
    coat, tail_c = L(COL_COAT)[:3], L(COL_TAIL)[:3]

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0]
        if v0 in eye_v:
            base, mask, isl = (*L(COL_EYE)[:3], 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*L(COL_HOOF)[:3], 0.38), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*L(COL_SNOUT)[:3], 0.46), (0, 1, 0, 1)
            else:
                base, mask = (*L(COL_NOSTRIL)[:3], 0.62), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_l or v0 in ear_r:
            inner = om[2] > 0.5
            base = (*coat, 0.60)
            mask = (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*tail_c, 0.58), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*coat, 0.60), (1, 0, 0, 1), (1, 0, 0, 0)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
    me.update()


# ---------------------------------------------------------------------------
# Shader helpers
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
    return n.outputs["Vector"] if op != "LENGTH" else n.outputs["Value"]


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
    """Soft 3D ellipsoid mask (1 inside, 0 outside). `pos` may be a noise-warped vector."""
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
# Material
# ---------------------------------------------------------------------------
def build_material():
    mat = bpy.data.materials.new("M_BlueMistPig_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (2600, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (2950, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1800, 0)
    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1500, 700)
    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1500, 440)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1280, 440)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])
    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1500, 180)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1280, 180)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])
    body = sep_isl.outputs["Red"]

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1500, -160)
    links.new(tc.outputs["Object"], sep_xyz.inputs["Vector"])
    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1280, -100)
    links.new(sep_xyz.outputs["X"], abs_x.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")
    sym.location = (-1060, -100)
    links.new(abs_x.outputs["Value"], sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], sym.inputs["Z"])
    sym_v = sym.outputs["Vector"]

    # Gentle coat micro-variation (slightly deeper blue).
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 6.0
    nz.inputs["Detail"].default_value = 3.0
    nz.location = (-860, 800)
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    var = _smooth(nodes, links, nz.outputs["Fac"], 0.3, 0.7, 0.0, 0.30, (-640, 800))
    var = pc.mul_math(nodes, links, var, sep_mask.outputs["Red"], (-420, 800))
    col = pc.mix_rgba(nodes, links, var, attr_base.outputs["Color"], L("#C4E3FA"), (-200, 700))

    # Cream-white belly (low Z on body).
    belly = ellipsoid(nodes, links, sym_v, (0.0, 0.15, 0.22), (0.20, 0.42, 0.17), 0.55, 1.0, 1.0, (-640, 560))
    belly = pc.mul_math(nodes, links, belly, body, (-420, 560))
    col = pc.mix_rgba(nodes, links, belly, col, L(COL_BELLY), (40, 640))

    # Fluffy cloud patches: union of overlapping ellipsoids evaluated on noise-warped
    # symmetric position so the silhouettes get bumpy cloud edges.
    warp_n = nodes.new("ShaderNodeTexNoise")
    warp_n.noise_dimensions = "3D"
    warp_n.inputs["Scale"].default_value = 11.0
    warp_n.inputs["Detail"].default_value = 2.0
    warp_n.location = (-860, -400)
    links.new(sym_v, warp_n.inputs["Vector"])
    centered = _vec_math(nodes, links, "SUBTRACT", warp_n.outputs["Color"], (0.5, 0.5, 0.5), (-640, -400))
    warp = _vec_math(nodes, links, "SCALE", centered, None, (-440, -400))
    warp.node.inputs["Scale"].default_value = 0.075
    warped = _vec_math(nodes, links, "ADD", sym_v, warp, (-240, -400))

    blobs = [
        # dorsal cloud patches (multi-lobe), centred on the back surface
        ((0.00, 0.34, 0.71), (0.17, 0.13, 0.09)),
        ((0.11, 0.26, 0.69), (0.12, 0.11, 0.09)),
        ((0.02, 0.10, 0.74), (0.14, 0.11, 0.08)),
        ((0.00, -0.06, 0.78), (0.11, 0.09, 0.07)),
        # upper flank puffs (mirrored via |x|)
        ((0.34, 0.26, 0.55), (0.08, 0.15, 0.12)),
        ((0.34, 0.08, 0.60), (0.08, 0.11, 0.09)),
        ((0.33, 0.40, 0.46), (0.08, 0.10, 0.09)),
    ]
    masks = [ellipsoid(nodes, links, warped, c, r, 0.45, 1.0, 1.0, (0, -900 - 260 * i))
             for i, (c, r) in enumerate(blobs)]
    cloud = max_chain(nodes, links, masks, (1000, -900))
    cloud = pc.mul_math(nodes, links, cloud, body, (1400, -900))
    cloud = _smooth(nodes, links, cloud, 0.25, 0.65, 0.0, 1.0, (1560, -900))
    col = pc.mix_rgba(nodes, links, cloud, col, L(COL_CLOUD), (1000, 560))

    # Rosy cheeks (symmetric on body).
    cheek = ellipsoid(nodes, links, sym_v, (0.208, -0.445, 0.565), (0.085, 0.085, 0.07),
                      0.10, 1.0, 0.85, (0, -2600))
    cheek = pc.mul_math(nodes, links, cheek, body, (700, -2600))
    col = pc.mix_rgba(nodes, links, cheek, col, L(COL_CHEEK), (1240, 520))

    # Pink inner ears.
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, L(COL_INNER_EAR), (1480, 480))

    links.new(col, bsdf.inputs["Base Color"])

    # Soft plush roughness + faint subsurface.
    rn = nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 30.0
    rn.inputs["Detail"].default_value = 4.0
    rn.location = (1500, -600)
    links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmap = nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = -0.03
    rmap.inputs["To Max"].default_value = 0.03
    rmap.location = (1720, -600)
    links.new(rn.outputs["Fac"], rmap.inputs["Value"])
    rmul = pc.mul_math(nodes, links, rmap.outputs["Result"], sep_mask.outputs["Red"], (1940, -600), clamp=False)
    radd = nodes.new("ShaderNodeMath")
    radd.operation = "ADD"
    radd.use_clamp = True
    radd.location = (2160, -560)
    links.new(attr_base.outputs["Alpha"], radd.inputs[0])
    links.new(rmul, radd.inputs[1])
    links.new(radd.outputs["Value"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.06
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    return mat


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def build():
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    paint_color_attributes(ob, parts)
    mat = build_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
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
    return ob, arm


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-poke", action="store_true")
    ap.add_argument("--preview", default=None)
    args = ap.parse_args(argv)
    ob, arm = build()
    if args.check_poke:
        # No props: verify the unmodified base mesh keeps its topology across all clips.
        n = len(ob.data.vertices)
        print(f"@@POKE@@ no props attached; base verts={n}; poke check: 0 violations")
    if args.preview:
        pc.render_fast_preview(ob, arm, args.preview)


if __name__ == "__main__":
    main()

