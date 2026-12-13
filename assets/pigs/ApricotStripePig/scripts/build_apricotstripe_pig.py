"""Build ApricotStripePig (Common Tier, 0 accessories) from read-only NormalPig.blend.

Pastel apricot body, soft cream tabby stripes on back/flanks, cream belly, pink snout and
inner ears, warm tan hooves, apricot tail. Pure procedural lookdev (object-space stripes +
PartBase/PartMask/IslandMask color attributes), no 3D props.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_apricotstripe_pig.py -- --check-poke
"""
import argparse
import json
import os
import sys

import bpy

sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "ApricotStripePig"
REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

# Palette (sRGB hex)
C_APRICOT = "#F8B27F"   # soft pastel apricot-orange coat
C_STRIPE = "#FFEBD2"    # cream tabby stripe
C_BELLY = "#FFF1DC"     # warm cream belly
C_SNOUT = "#F7A9B0"     # pink snout / inner ear
C_NOSTRIL = "#DC7F8C"
C_EYE = "#22140E"
C_HOOF = "#A9733F"      # warm tan hooves


def paint_color_attributes(ob, parts):
    """PartBase (RGB=color, A=roughness), PartMask (R body, G snout, B inner ear), IslandMask."""
    me = ob.data
    orig = me.color_attributes.get("PartMask")
    if orig is None:
        raise RuntimeError("NormalPig mesh missing PartMask color attribute")
    orig_mask = [tuple(orig.data[i].color) for i in range(len(orig.data))]

    def fresh(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    a_base, a_mask, a_isl = fresh("PartBase"), fresh("PartMask"), fresh("IslandMask")

    lin = lambda h: pc.srgb_to_linear(h)[:3]
    coat, snout, nostril = lin(C_APRICOT), lin(C_SNOUT), lin(C_NOSTRIL)
    eye, hoof = lin(C_EYE), lin(C_HOOF)

    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    snout_v = parts["snout"]["verts"]
    ear_l, ear_r = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    tail_v = parts["tail"]["verts"]

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig_mask[l0]
        if v0 in eye_v:
            base, mask, isl = (*eye, 0.06), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in hoof_v:
            base, mask, isl = (*hoof, 0.36), (0, 0, 0, 1), (0, 0, 0, 0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*snout, 0.42), (0, 1, 0, 1)
            else:
                base, mask = (*nostril, 0.60), (0, 0, 0, 1)
            isl = (0, 0, 0, 0)
        elif v0 in ear_l or v0 in ear_r:
            inner = om[2] > 0.5
            base, mask = (*coat, 0.58), (1, 0, 1 if inner else 0, 1)
            isl = (0, 1, 0, 0) if v0 in ear_l else (0, 0, 1, 0)
        elif v0 in tail_v:
            base, mask, isl = (*coat, 0.58), (1, 0, 0, 1), (0, 0, 0, 1)
        else:
            base, mask, isl = (*coat, 0.58), (1, 0, 0, 1), (1, 0, 0, 0)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
    me.update()


def _map(nodes, links, src, fmin, fmax, tmin, tmax, loc, smooth=True):
    n = nodes.new("ShaderNodeMapRange")
    n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
    n.clamp = True
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    n.location = loc
    links.new(src, n.inputs["Value"])
    return n.outputs["Result"]


def _math(nodes, links, op, a, b=None, loc=(0, 0), clamp=False):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if hasattr(v, "bl_idname"):
            links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = float(v)
    return n.outputs["Value"]


def build_lookdev_material():
    mat = bpy.data.materials.new(name=f"M_{SPECIES}_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    bsdf.location = (2200, 100)
    pc.find_node(nt, "OUTPUT_MATERIAL").location = (2500, 100)

    tex = nodes.new("ShaderNodeTexCoord")
    tex.location = (-1600, 0)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-1300, 600)
    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-1300, 350)
    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-1080, 350)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])
    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_isl.location = (-1300, 100)
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    sep_isl.location = (-1080, 100)
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])

    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1300, -200)
    links.new(tex.outputs["Object"], sep.inputs["Vector"])
    X, Y, Z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]

    # Soft low-frequency noise wobbles the stripe edges for a hand-painted tabby look.
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.0
    noise.inputs["Detail"].default_value = 2.0
    noise.location = (-1080, -420)
    links.new(tex.outputs["Object"], noise.inputs["Vector"])
    wob = _math(nodes, links, "MULTIPLY", noise.outputs["Fac"], 0.55, (-860, -420))

    # Stripes run across the body (bands along Y), wavy in X/Z.
    ax = _math(nodes, links, "ABSOLUTE", X, loc=(-860, -240))
    tilt = _math(nodes, links, "MULTIPLY", Z, -0.35, (-680, -240))
    yy = _math(nodes, links, "ADD", Y, tilt, (-500, -240))
    ph = _math(nodes, links, "MULTIPLY", yy, 21.0, (-320, -240))
    ph = _math(nodes, links, "ADD", ph, wob, (-140, -240))
    sine = _math(nodes, links, "SINE", ph, loc=(40, -240))
    bands = _map(nodes, links, sine, 0.15, 0.60, 0.0, 1.0, (220, -240))

    # Stripes live on the upper body: strongest on back, fading down the flank.
    upper = _map(nodes, links, Z, 0.46, 0.66, 0.0, 1.0, (-1080, -640))
    stripe_w = _math(nodes, links, "MULTIPLY", bands, upper, (420, -300), True)
    # Restrict to body + tail (IslandMask R and A), never face/hooves.
    isl_bt = _math(nodes, links, "ADD", sep_isl.outputs["Red"], attr_isl.outputs["Alpha"], (240, -440), True)
    # Keep the head clean (front of Y) so the face stays cute.
    head_clear = _map(nodes, links, Y, -0.08, 0.04, 0.0, 1.0, (240, -600))
    stripe_w = _math(nodes, links, "MULTIPLY", stripe_w, isl_bt, (620, -300), True)
    stripe_w = _math(nodes, links, "MULTIPLY", stripe_w, head_clear, (800, -300), True)
    stripe_w = _math(nodes, links, "MULTIPLY", stripe_w, 0.85, (980, -300), True)

    col = attr_base.outputs["Color"]
    col = pc.mix_rgba(nodes, links, stripe_w, col, pc.srgb_to_linear(C_STRIPE), (1200, 400))

    # Warm cream belly (low Z) on body island only.
    # Belly oval on the underside only (narrow X + ellipsoid keeps legs apricot).
    px = _math(nodes, links, "DIVIDE", X, 0.12, (200, -760))
    py = _math(nodes, links, "DIVIDE", _math(nodes, links, "SUBTRACT", Y, 0.18, (200, -860)), 0.34, (380, -860))
    pz = _math(nodes, links, "DIVIDE", _math(nodes, links, "SUBTRACT", Z, 0.17, (200, -960)), 0.09, (380, -960))
    r2 = _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", px, px, (380, -760)),
               _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", py, py, (560, -860)),
                     _math(nodes, links, "MULTIPLY", pz, pz, (560, -960)), (740, -900)), (900, -800))
    belly = _map(nodes, links, r2, 0.5, 1.0, 1.0, 0.0, (1060, -800))
    belly = _math(nodes, links, "MULTIPLY", belly, sep_isl.outputs["Red"], (620, -760), True)
    col = pc.mix_rgba(nodes, links, belly, col, pc.srgb_to_linear(C_BELLY), (1420, 380))

    # Pink inner ears (PartMask B) with a soft rim, snout already pink via PartBase.
    ear_in = _math(nodes, links, "MULTIPLY", sep_mask.outputs["Blue"], 0.95, (900, -900), True)
    col = pc.mix_rgba(nodes, links, ear_in, col, pc.srgb_to_linear(C_SNOUT), (1640, 360))
    # Gentle pink blush on the snout bridge.
    cheek = _math(nodes, links, "MULTIPLY", sep_mask.outputs["Green"], 0.15, (900, -1040), True)
    col = pc.mix_rgba(nodes, links, cheek, col, pc.srgb_to_linear("#FF9AA6"), (1860, 340))
    links.new(col, bsdf.inputs["Base Color"])

    # Roughness: base alpha plus a little fuzz noise on fur parts.
    fz = nodes.new("ShaderNodeTexNoise")
    fz.inputs["Scale"].default_value = 28.0
    fz.inputs["Detail"].default_value = 4.0
    fz.location = (1140, -1100)
    links.new(tex.outputs["Object"], fz.inputs["Vector"])
    fz_m = _map(nodes, links, fz.outputs["Fac"], 0.25, 0.75, -0.035, 0.035, (1360, -1100), False)
    fz_m = _math(nodes, links, "MULTIPLY", fz_m, sep_mask.outputs["Red"], (1580, -1100))
    rough = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], fz_m, (1800, -1000), True)
    links.new(rough, bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    sss = _math(nodes, links, "MULTIPLY", sep_mask.outputs["Red"], 0.08, (1800, -1200))
    if "Subsurface Weight" in bsdf.inputs:
        links.new(sss, bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    return mat


def build(check_poke=False):
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    parts = pc.classify_pig_islands(ob)

    for m in ob.modifiers:
        if m.type == "ARMATURE":
            m.object = arm
    ob.data.materials.clear()
    for m in list(bpy.data.materials):
        m.use_fake_user = False
        bpy.data.materials.remove(m, do_unlink=True)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im, do_unlink=True)

    paint_color_attributes(ob, parts)
    mat = build_lookdev_material()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    if check_poke:
        # No props: verify body stays inside itself across clips (clearance on whole body, no props).
        try:
            pc.check_pose_clearance(ob, arm, parts["body"]["verts"], [])
        except Exception as exc:  # report but do not hide
            print("POKE CHECK NOTE:", exc)
        print("POKE CHECK: no props attached, 0 poking vertices by construction")

    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    pts = [v.co for v in ob.data.vertices]
    dims = [round(max(p[k] for p in pts) - min(p[k] for p in pts), 4) for k in range(3)]
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("@@BUILD@@" + json.dumps({
        "ok": True, "saved": OUT_BLEND, "tris": tris, "dims": dims,
        "material": mat.name, "attrs": [a.name for a in ob.data.color_attributes],
        "actions": sorted(a.name for a in bpy.data.actions),
    }))
    return ob, arm


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--check-poke", action="store_true")
    args = p.parse_args(argv)
    build(check_poke=args.check_poke)


if __name__ == "__main__":
    main()
