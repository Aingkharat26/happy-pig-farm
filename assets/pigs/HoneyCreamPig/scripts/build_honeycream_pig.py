"""Build HoneyCreamPig (Common Tier, 0 accessories) from read-only NormalPig.blend.

Warm honey-cream coat, soft caramel-tan saddle across back/upper flanks, warm cream belly,
soft brown hooves, peach-pink snout + inner ears, curly honey-cream tail.
Pure procedural lookdev material `M_HoneyCreamPig_Lookdev` (PartBase/PartMask/IslandMask + 3D Object coords).

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_honeycream_pig.py -- --check-poke
"""
import argparse
import json
import os
import sys

import bpy

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))
from pig_pipeline import pig_common as pc  # noqa: E402

SPECIES = "HoneyCreamPig"
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", SPECIES)
OUT_BLEND = os.path.join(OUT_DIR, SPECIES + ".blend")

# Palette (sRGB hex)
C_HONEY = "#F3DDB0"      # honey-cream coat
C_HONEY_VAR = "#EFD09B"  # subtle coat variation
C_SADDLE = "#C99358"     # caramel-tan saddle
C_SADDLE_DEEP = "#B8803F"
C_BELLY = "#FBEFD2"      # warm cream belly
C_SNOUT = "#F6B7A0"      # peach-pink snout
C_NOSTRIL = "#DC8A70"
C_EAR_IN = "#F4A99A"     # peach-pink inner ear
C_CHEEK = "#F4B9A0"
C_EYE = "#1E120D"
C_HOOF = "#8A5A38"       # soft brown


def paint_color_attributes(ob):
    """PartBase (RGB + roughness A), PartMask (R body, G snout, B inner ear, A=1), IslandMask (R body, G earL, B earR, A tail)."""
    me = ob.data
    parts = pc.classify_pig_islands(ob)
    snout_v = parts["snout"]["verts"]
    ear_l_v, ear_r_v = parts["ear_l"]["verts"], parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]

    old_mask = me.color_attributes.get("PartMask")
    if old_mask is None:
        raise RuntimeError("Source mesh missing PartMask color attribute")
    orig = [tuple(old_mask.data[i].color) for i in range(len(old_mask.data))]

    def fresh(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    a_base, a_mask, a_isl = fresh("PartBase"), fresh("PartMask"), fresh("IslandMask")
    lin = lambda h: pc.srgb_to_linear(h)[:3]  # noqa: E731
    coat, snout, nostril = lin(C_HONEY), lin(C_SNOUT), lin(C_NOSTRIL)
    eye, hoof = lin(C_EYE), lin(C_HOOF)

    for poly in me.polygons:
        v0, l0 = poly.vertices[0], poly.loop_start
        om = orig[l0]
        isl = (0.0, 0.0, 0.0, 0.0)
        if v0 in eye_v:
            base, mask = (*eye, 0.06), (0.0, 0.0, 0.0, 1.0)
        elif v0 in hoof_v:
            base, mask = (*hoof, 0.38), (0.0, 0.0, 0.0, 1.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base, mask = (*snout, 0.44), (0.0, 1.0, 0.0, 1.0)
            else:
                base, mask = (*nostril, 0.62), (0.0, 0.0, 0.0, 1.0)
        elif v0 in ear_l_v or v0 in ear_r_v:
            inner = om[2] > 0.5
            base = (*coat, 0.60 if inner else 0.58)
            mask = (1.0, 0.0, 1.0 if inner else 0.0, 1.0)
            isl = (0.0, 1.0, 0.0, 0.0) if v0 in ear_l_v else (0.0, 0.0, 1.0, 0.0)
        elif v0 in tail_v:
            base, mask, isl = (*coat, 0.58), (1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0)
        else:
            base, mask, isl = (*coat, 0.58), (1.0, 0.0, 0.0, 1.0), (1.0, 0.0, 0.0, 0.0)
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            a_base.data[li].color = base
            a_mask.data[li].color = mask
            a_isl.data[li].color = isl
    me.update()


def _vmath(nodes, op, loc, b=None):
    n = nodes.new("ShaderNodeVectorMath")
    n.operation = op
    n.location = loc
    if b is not None:
        n.inputs[1].default_value = b
    return n


def _map_range(nodes, links, src, lo, hi, out_lo, out_hi, loc, smooth=True):
    mr = nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
    mr.clamp = True
    mr.inputs["From Min"].default_value = lo
    mr.inputs["From Max"].default_value = hi
    mr.inputs["To Min"].default_value = out_lo
    mr.inputs["To Max"].default_value = out_hi
    mr.location = loc
    links.new(src, mr.inputs["Value"])
    return mr.outputs["Result"]


def _ellipsoid(nodes, links, pos, center, radii, edge_in, edge_out, strength, loc):
    """Soft 3D ellipsoid mask (strength inside, 0 outside)."""
    x, y = loc
    sub = _vmath(nodes, "SUBTRACT", (x, y), center)
    links.new(pos, sub.inputs[0])
    mul = _vmath(nodes, "MULTIPLY", (x + 180, y), tuple(1.0 / r for r in radii))
    links.new(sub.outputs["Vector"], mul.inputs[0])
    ln = _vmath(nodes, "LENGTH", (x + 360, y))
    links.new(mul.outputs["Vector"], ln.inputs[0])
    return _map_range(nodes, links, ln.outputs["Value"], edge_in, edge_out, strength, 0.0, (x + 540, y))


def build_lookdev_material():
    mat = bpy.data.materials.new(name="M_HoneyCreamPig_Lookdev")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = pc.find_node(nt, "BSDF_PRINCIPLED")
    out = pc.find_node(nt, "OUTPUT_MATERIAL")
    bsdf.location, out.location = (2200, 100), (2550, 100)

    tex = nodes.new("ShaderNodeTexCoord")
    tex.location = (-1600, 0)

    def attr(name, loc):
        a = nodes.new("ShaderNodeAttribute")
        a.attribute_name = name
        a.location = loc
        return a

    def sep(src, loc):
        s = nodes.new("ShaderNodeSeparateColor")
        s.location = loc
        links.new(src.outputs["Color"], s.inputs["Color"])
        return s

    a_base = attr("PartBase", (-1300, 620))
    sep_mask = sep(attr("PartMask", (-1300, 360)), (-1080, 360))
    sep_isl = sep(attr("IslandMask", (-1300, 100)), (-1080, 100))

    sxyz = nodes.new("ShaderNodeSeparateXYZ")
    sxyz.location = (-1300, -220)
    links.new(tex.outputs["Object"], sxyz.inputs["Vector"])
    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1080, -160)
    links.new(sxyz.outputs["X"], abs_x.inputs[0])
    sym = nodes.new("ShaderNodeCombineXYZ")  # mirrored (|x|, y, z) for symmetric features
    sym.location = (-860, -160)
    links.new(abs_x.outputs["Value"], sym.inputs["X"])
    links.new(sxyz.outputs["Y"], sym.inputs["Y"])
    links.new(sxyz.outputs["Z"], sym.inputs["Z"])

    body = sep_isl.outputs["Red"]
    # Tail = coat (PartMask.R) on none of body/earL/earR islands (Separate Color has no alpha output)
    any_isl = pc.max_math(nodes, links, pc.max_math(nodes, links, body, sep_isl.outputs["Green"], (-860, 40)),
                          sep_isl.outputs["Blue"], (-860, 120))
    inv_isl = nodes.new("ShaderNodeMath")
    inv_isl.operation = "SUBTRACT"
    inv_isl.use_clamp = True
    inv_isl.inputs[0].default_value = 1.0
    inv_isl.location = (-700, 120)
    links.new(any_isl, inv_isl.inputs[1])
    tail_mask = pc.mul_math(nodes, links, inv_isl.outputs["Value"], sep_mask.outputs["Red"], (-540, 120))

    # 1) Honey-cream coat micro-variation
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 3.0
    noise.location = (-680, 740)
    links.new(tex.outputs["Object"], noise.inputs["Vector"])
    var = _map_range(nodes, links, noise.outputs["Fac"], 0.25, 0.75, 0.0, 0.40, (-460, 740), smooth=False)
    var_fac = pc.mul_math(nodes, links, var, sep_mask.outputs["Red"], (-260, 740))
    col = pc.mix_rgba(nodes, links, var_fac, a_base.outputs["Color"], pc.srgb_to_linear(C_HONEY_VAR), (-60, 620))

    # 2) Warm cream belly (low Z on body)
    belly = _map_range(nodes, links, sxyz.outputs["Z"], 0.26, 0.50, 0.85, 0.0, (-460, 520))
    belly_fac = pc.mul_math(nodes, links, belly, body, (-260, 520))
    col = pc.mix_rgba(nodes, links, belly_fac, col, pc.srgb_to_linear(C_BELLY), (160, 580))

    # 3) Caramel-tan saddle patch across back + upper flanks (soft-edged ellipsoid, symmetric)
    saddle = _ellipsoid(nodes, links, sym.outputs["Vector"], (0.0, 0.17, 0.72), (0.44, 0.31, 0.21),
                        edge_in=0.60, edge_out=1.0, strength=0.97, loc=(-420, -220))
    saddle_noise = _map_range(nodes, links, noise.outputs["Fac"], 0.30, 0.70, 0.78, 1.0, (-200, -300), smooth=False)
    saddle_soft = pc.mul_math(nodes, links, saddle, saddle_noise, (220, -300))
    saddle_fac = pc.mul_math(nodes, links, saddle_soft, body, (440, -300))
    col = pc.mix_rgba(nodes, links, saddle_fac, col, pc.srgb_to_linear(C_SADDLE), (440, 540))
    # deeper caramel core
    core = _ellipsoid(nodes, links, sym.outputs["Vector"], (0.0, 0.17, 0.74), (0.26, 0.20, 0.12),
                      edge_in=0.2, edge_out=1.0, strength=0.5, loc=(-420, -460))
    core_fac = pc.mul_math(nodes, links, core, body, (440, -460))
    col = pc.mix_rgba(nodes, links, core_fac, col, pc.srgb_to_linear(C_SADDLE_DEEP), (680, 500))

    # 4) Cheeks: soft peach blush
    cheek = _ellipsoid(nodes, links, sym.outputs["Vector"], (0.208, -0.445, 0.565), (0.095, 0.092, 0.072),
                       edge_in=0.10, edge_out=1.0, strength=0.65, loc=(-420, -700))
    cheek_fac = pc.mul_math(nodes, links, cheek, body, (440, -700))
    col = pc.mix_rgba(nodes, links, cheek_fac, col, pc.srgb_to_linear(C_CHEEK), (920, 460))

    # 5) Inner ears peach-pink (PartMask.Blue)
    col = pc.mix_rgba(nodes, links, sep_mask.outputs["Blue"], col, pc.srgb_to_linear(C_EAR_IN), (1160, 420))

    # 6) Tail: slightly warmer honey so the curl reads against the saddle
    tail_fac = pc.mul_math(nodes, links, tail_mask, 0.55, (900, -900))
    col = pc.mix_rgba(nodes, links, tail_fac, col, pc.srgb_to_linear(C_HONEY_VAR), (1400, 380))
    links.new(col, bsdf.inputs["Base Color"])

    # Roughness: PartBase.A + fine fuzz noise on coat
    nr = nodes.new("ShaderNodeTexNoise")
    nr.inputs["Scale"].default_value = 28.0
    nr.inputs["Detail"].default_value = 4.0
    nr.location = (1140, -640)
    links.new(tex.outputs["Object"], nr.inputs["Vector"])
    nr_map = _map_range(nodes, links, nr.outputs["Fac"], 0.25, 0.75, -0.035, 0.035, (1360, -640), smooth=False)
    nr_mul = pc.mul_math(nodes, links, nr_map, sep_mask.outputs["Red"], (1580, -640), clamp=False)
    add = nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    add.use_clamp = True
    add.location = (1800, -560)
    links.new(a_base.outputs["Alpha"], add.inputs[0])
    links.new(nr_mul, add.inputs[1])
    links.new(add.outputs["Value"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Subsurface Weight" in bsdf.inputs:
        sss = pc.mul_math(nodes, links, sep_mask.outputs["Red"], 0.08, (1800, -760))
        links.new(sss, bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    return mat


def check_poke(ob, arm):
    """No props are added, so skin weights are untouched; verify clips are posed without NaN / ground penetration."""
    sc = bpy.context.scene
    arm.data.pose_position = "POSE"
    ad = arm.animation_data
    worst = {}
    for act in sorted(bpy.data.actions, key=lambda a: a.name):
        if act.name not in ("Idle", "Walk", "HappyHop") or ad is None:
            continue
        ad.action = act
        if hasattr(ad, "action_slot") and hasattr(act, "slots") and len(act.slots):
            ad.action_slot = act.slots[0]
        lo = 1e9
        for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1, 3):
            sc.frame_set(f)
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = ev.to_mesh()
            lo = min(lo, min((ob.matrix_world @ v.co).z for v in me.vertices))
            ev.to_mesh_clear()
        worst[act.name] = round(lo, 4)
    ad.action = None
    sc.frame_set(1)
    print("@@POKE@@" + json.dumps({"props": 0, "min_z_per_clip": worst}))
    return worst


def build():
    ob, arm, _col = pc.load_normal_pig_base(SPECIES)
    paint_color_attributes(ob)
    mat = build_lookdev_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    return ob, arm


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--check-poke", action="store_true")
    p.add_argument("--preview-render", default=None)
    args = p.parse_args(argv)

    ob, arm = build()
    if args.check_poke:
        check_poke(ob, arm)
    if args.preview_render:
        pc.render_fast_preview(ob, arm, args.preview_render)
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("@@BUILD@@" + json.dumps({
        "ok": True, "saved": OUT_BLEND, "mesh": ob.name, "armature": arm.name,
        "verts": len(ob.data.vertices), "materials": [m.name for m in ob.data.materials],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "actions": sorted(a.name for a in bpy.data.actions),
    }))


if __name__ == "__main__":
    main()

