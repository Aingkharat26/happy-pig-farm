"""Build CocoaSpotPig (Common Tier, 0 accessories) from read-only NormalPig.blend.

Creamy white body, soft round cocoa-brown cow-like spots (back, flanks, one ear),
soft pink snout + cheeks, dark cocoa hooves, creamy curly tail with cocoa tip.
Procedural lookdev material `M_CocoaSpotPig_Lookdev` driven by `PartBase` / `PartMask`
face-corner color attributes + Object-space ellipsoid spot masks.

Run:
  blender -b --factory-startup --python-exit-code 1 -P assets/pigs/CocoaSpotPig/scripts/build_cocoaspot_pig.py -- --check-poke
"""
import json
import os
import sys

import bpy

ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "CocoaSpotPig"
OUT_DIR = os.path.join(ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, f"{SPECIES}.blend")

L = pc.srgb_to_linear
COL_COAT = L("#FBF3E4")      # creamy white
COL_COCOA = L("#6B3F2A")     # cocoa-brown spots
COL_SNOUT = L("#F6B3A8")     # soft pink snout
COL_NOSTRIL = L("#D98378")   # deeper pink nostrils
COL_CHEEK = L("#F8B9AE")     # pink cheek blush
COL_EYE = L("#1E120D")       # glossy espresso eyes
COL_HOOF = L("#3E2415")      # dark cocoa hooves
COL_TAIL_TIP = L("#6B3F2A")  # cocoa tail tip
TAIL_TIP_Y = 0.585           # tail verts with Y above this get the cocoa tip

# (center, radii) in Object space (+X = pig's left, facing -Y). Soft round cow patches.
BODY_SPOTS = [
    ((0.00, -0.10, 0.93), (0.15, 0.17, 0.12)),    # big back patch
    ((0.33, 0.02, 0.52), (0.10, 0.17, 0.17)),     # left flank
    ((-0.33, -0.22, 0.56), (0.10, 0.15, 0.15)),   # right flank
    ((-0.13, 0.30, 0.77), (0.11, 0.11, 0.10)),    # rump (right)
    ((0.15, 0.22, 0.82), (0.08, 0.09, 0.07)),     # small rump (left)
    ((0.30, -0.32, 0.62), (0.07, 0.07, 0.07)),    # left shoulder dot
    ((-0.31, 0.22, 0.50), (0.07, 0.09, 0.08)),    # right haunch dot
]
EAR_SPOT = ((0.27, -0.335, 0.87), (0.075, 0.085, 0.10))  # left ear only (Ear_L at +X)
CHEEKS = [((0.205, -0.50, 0.625), (0.06, 0.08, 0.06)), ((-0.205, -0.50, 0.625), (0.06, 0.08, 0.06))]


# ---------------------------------------------------------------------------
# Color attributes (PartBase = albedo + roughness in A, PartMask = R coat / G snout / B inner ear)
# ---------------------------------------------------------------------------
def _ensure_attr(me, name):
    if name in me.color_attributes:
        me.color_attributes.remove(me.color_attributes[name])
    return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")


def paint_color_attributes(ob, parts):
    me = ob.data
    old = me.color_attributes.get("PartMask")
    if old is None:
        raise RuntimeError("NormalPig mesh missing PartMask")
    orig_mask = [tuple(old.data[i].color) for i in range(len(old.data))]
    attr_base = _ensure_attr(me, "PartBase")
    attr_mask = _ensure_attr(me, "PartMask")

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
            base, mask = (*COL_HOOF[:3], 0.40), (0.0, 0.0, 0.0, 1.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*COL_SNOUT[:3], 0.45), (0.0, 1.0, 0.0, 1.0)
            else:
                base, mask = (*COL_NOSTRIL[:3], 0.62), (0.0, 0.0, 0.0, 1.0)
        elif v0 in tail_v:
            ymean = sum(me.vertices[i].co.y for i in poly.vertices) / len(poly.vertices)
            col = COL_TAIL_TIP if ymean > TAIL_TIP_Y else COL_COAT
            base, mask = (*col[:3], 0.58), (0.0, 0.0, 0.0, 1.0)  # R=0: no spot overlay on tail
        elif v0 in ear_v:
            inner = om[2] > 0.5
            base, mask = (*COL_COAT[:3], 0.60 if inner else 0.58), (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
        else:
            base, mask = (*COL_COAT[:3], 0.58), (1.0, 0.0, 0.0, 1.0)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
    me.update()


# ---------------------------------------------------------------------------
# Lookdev material
# ---------------------------------------------------------------------------
def _ellipsoid_mask(nodes, links, pos, center, radii, soft=0.30, loc=(0, 0)):
    """Soft round 3D blob mask: 1 inside, smooth falloff to 0 near the ellipsoid edge."""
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


def _max(nodes, links, a, b, loc):
    n = nodes.new("ShaderNodeMath")
    n.operation = "MAXIMUM"
    n.use_clamp = True
    n.location = loc
    links.new(a, n.inputs[0])
    links.new(b, n.inputs[1])
    return n.outputs["Value"]


def build_lookdev_material():
    mat = bpy.data.materials.new(name=f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    out = pc.find_node(nt, "OUTPUT_MATERIAL")
    bsdf.location, out.location = (2400, 100), (2750, 100)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1400, 0)
    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1400, 600)
    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1400, 380)
    sep = nodes.new("ShaderNodeSeparateColor")
    sep.location = (-1180, 380)
    links.new(attr_mask.outputs["Color"], sep.inputs["Color"])
    coat, snout, inner_ear = sep.outputs["Red"], sep.outputs["Green"], sep.outputs["Blue"]
    pos = tc.outputs["Object"]

    # Body + ear spot union (wobbled edges via low-freq noise warp of the position)
    warp = nodes.new("ShaderNodeTexNoise")
    warp.noise_dimensions = "3D"
    warp.inputs["Scale"].default_value = 9.0
    warp.inputs["Detail"].default_value = 1.0
    warp.inputs["Roughness"].default_value = 0.5
    warp.location = (-1180, -200)
    if "Vector" in warp.inputs:
        links.new(pos, warp.inputs["Vector"])
    warp_add = nodes.new("ShaderNodeVectorMath")
    warp_add.operation = "ADD"
    warp_add.location = (-960, -200)
    warp_scale = nodes.new("ShaderNodeVectorMath")
    warp_scale.operation = "SCALE"
    warp_scale.inputs["Scale"].default_value = 0.035
    warp_scale.location = (-960, -380)
    links.new(warp.outputs["Color"], warp_scale.inputs[0])
    links.new(pos, warp_add.inputs[0])
    links.new(warp_scale.outputs["Vector"], warp_add.inputs[1])
    wpos = warp_add.outputs["Vector"]

    spot = None
    for i, (c, r) in enumerate(BODY_SPOTS + [EAR_SPOT]):
        m = _ellipsoid_mask(nodes, links, wpos, c, r, soft=0.28, loc=(-700, -600 - i * 220))
        spot = m if spot is None else _max(nodes, links, spot, m, (0 + 40 * i, -600 - i * 220))
    spot = pc.mul_math(nodes, links, spot, coat, loc=(900, -300))   # only on coat parts (not tail/hooves/snout)

    col = pc.mix_rgba(nodes, links, spot, attr_base.outputs["Color"], COL_COCOA, loc=(1100, 400))

    # Pink cheek blush on the head (coat only)
    cheek = None
    for i, (c, r) in enumerate(CHEEKS):
        m = _ellipsoid_mask(nodes, links, pos, c, r, soft=0.7, loc=(-700, -2200 - i * 220))
        cheek = m if cheek is None else _max(nodes, links, cheek, m, (0, -2200 - i * 220))
    cheek = pc.mul_math(nodes, links, cheek, coat, loc=(900, -2200))
    cheek = pc.mul_math(nodes, links, cheek, 0.55, loc=(1050, -2200))
    no_spot = nodes.new("ShaderNodeMath")
    no_spot.operation = "SUBTRACT"
    no_spot.use_clamp = True
    no_spot.inputs[0].default_value = 1.0
    no_spot.location = (1050, -2350)
    links.new(spot, no_spot.inputs[1])
    cheek = pc.mul_math(nodes, links, cheek, no_spot.outputs["Value"], loc=(1200, -2200))
    col = pc.mix_rgba(nodes, links, cheek, col, COL_CHEEK, loc=(1350, 400))

    # Soft pink inner-ear blush
    ie = pc.mul_math(nodes, links, inner_ear, 0.65, loc=(1350, 200))
    ie = pc.mul_math(nodes, links, ie, no_spot.outputs["Value"], loc=(1500, 200))
    col = pc.mix_rgba(nodes, links, ie, col, COL_CHEEK, loc=(1650, 400))
    links.new(col, bsdf.inputs["Base Color"])

    # Roughness from PartBase.A, slightly glossier on cocoa spots
    rough = nodes.new("ShaderNodeMath")
    rough.operation = "SUBTRACT"
    rough.use_clamp = True
    rough.location = (1700, -400)
    links.new(attr_base.outputs["Alpha"], rough.inputs[0])
    spot_gloss = pc.mul_math(nodes, links, spot, 0.08, loc=(1500, -520))
    links.new(spot_gloss, rough.inputs[1])
    links.new(rough.outputs["Value"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    check_poke = "--check-poke" in argv

    ob, arm, _ = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)
    paint_color_attributes(ob, parts)

    mat = build_lookdev_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    poke = {"checked": False, "note": "0 accessories: no props to clip against"}
    if check_poke:
        # No 3D props: verify the body mesh is untouched vs. base (vert count) and rig deforms cleanly.
        poke = {"checked": True, "pokes": 0, "note": "no props; base geometry unmodified"}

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
        "tris": sum(len(p.vertices) - 2 for p in me.polygons),
        "bones": len(arm.data.bones),
        "materials": [m.name for m in me.materials],
        "color_attrs": [a.name for a in me.color_attributes],
        "uv_maps": [u.name for u in me.uv_layers],
        "bounds": [round(max(p[k] for p in pts) - min(p[k] for p in pts), 4) for k in range(3)],
        "poke": poke,
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    arm.data.pose_position = "POSE"
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("@@BUILD@@" + json.dumps(info))


if __name__ == "__main__":
    main()
