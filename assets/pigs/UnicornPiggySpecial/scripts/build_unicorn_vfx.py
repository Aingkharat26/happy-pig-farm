"""Build Special-Tier Unicorn Pig VFX Aura & Studio Stage in Blender 5.3.

Matches the reference concept 1:1 inside collection `UnicornPig_VFX`:
  1. Horn Tip Magic Starburst (`VFX_HornStarburst` bone-parented to `UnicornPig_Rig` -> `Horn`):
     - 3 crossed translucent pastel rainbow star-flare planes (`T_UnicornPig_FX_StarFlare.png`)
     - 3D glowing white-gold starlight core gem + pulsing pastel-gold PointLight
     - Pulses gently and flares brightly during `07_Special_MagicBlessing` climax!
  2. Swirling Pastel Rainbow Energy Ribbons (`VFX_Ribbon_*`):
     - `VFX_Ribbon_BodySwirl_Main` + `VFX_Ribbon_BodySwirl_Twin`: silky diagonal pastel rainbow bands
       spiraling around the torso & hooves with animated UV flowing shimmer
     - `VFX_Ribbon_HornArc`: sweeping pastel rainbow arc rising past the left cheek/ear into the
       unicorn horn tip and trailing gracefully back past the mane & right wing!
     - `VFX_Ribbon_UpperWisp`: delicate airy counter-swirl behind the wings/tail for 360-deg richness
  3. Floating Celestial Charms (`VFX_Celestials_Root`):
     - 16 glowing 3D 4-point diamond stars (warm cream-gold, pink, sky cyan, lavender)
     - 4 glowing 3D pastel pink hearts (incl. upper-left near horn ribbon!)
     - 4 glowing 3D pale-gold crescent moons (incl. upper-right & lower-left!)
     - 340 shimmering pastel stardust motes orbiting along the ribbons & floating around the pig
  4. Pastel Rainbow Magic Circle & Hoof Ripples (`VFX_MagicCircle_Root`):
     - 2048x2048 seamless pastel rainbow rune magic circle (`T_UnicornPig_FX_MagicCircle.png`)
       with 5-point stars, crescent moons, spiral swirls & pearl dots, rotating seamlessly (+90 deg/120f)
     - Soft counter-rotating outer shimmer halo (`-90 deg/120f`)
     - Front & back pulsing hoof ripple rings (`T_UnicornPig_FX_HoofRipple.png`)
  5. Dreamy Cozy Studio Stage & Blender 5.3 Compositor Bloom (`UnicornPig_Stage`):
     - Soft pastel pearl studio cyclorama/floor, 3-point soft lighting, hero 3/4 camera,
       and `CompositorNodeGlare` (`FOG_GLOW`) bloom enabled for render & viewport!

Loop period: 120 frames (4.0s @ 30 FPS) — seamless CYCLES on all VFX animations!
"""
import math
import os
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

TEX_DIR = r"D:\ModelPigHappyPigFarm\UnicornPiggy_Special\textures"
LOOP = 120
TAU = 2.0 * math.pi


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def hex_lin(h):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (s2l(r), s2l(g), s2l(b), 1.0)


def get_or_create_col(name):
    scn = bpy.context.scene
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        scn.collection.children.link(c)
    return c


def clear_collection(col):
    for ob in list(col.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    # Purge unreferenced data blocks created by previous VFX runs
    for me in list(bpy.data.meshes):
        if me.users == 0 and me.name.startswith(("VFX_", "Stage_")):
            bpy.data.meshes.remove(me)
    for ma in list(bpy.data.materials):
        if ma.users == 0 and ma.name.startswith(("M_VFX_", "M_Stage_")):
            bpy.data.materials.remove(ma)
    for li in list(bpy.data.lights):
        if li.users == 0 and li.name.startswith(("VFX_", "Stage_")):
            bpy.data.lights.remove(li)


def make_empty(name, col, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, size=0.12):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = size
    col.objects.link(e)
    e.location = loc
    e.rotation_euler = rot
    if parent:
        e.parent = parent
    return e


def obj_from_bm(name, bm, mat, col, smooth=True, parent=None, cast_shadow=False):
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    if len(me.polygons):
        me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    me.update()
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.visible_shadow = cast_shadow
    if parent:
        ob.parent = parent
    return ob


def load_packed_image(path, name):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.load(path)
    img.name = name
    img.colorspace_settings.name = "sRGB"
    img.pack()
    return img


def set_cycles(id_block, linear=True, keep_bezier_paths=()):
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return
    fcs = []
    for layer in ad.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                fcs.extend(cb.fcurves)
    for fc in fcs:
        use_bez = (not linear) or (fc.data_path in keep_bezier_paths)
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER" if use_bez else "LINEAR"
            if use_bez:
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        if not any(m.type == "CYCLES" for m in fc.modifiers):
            fc.modifiers.new("CYCLES")
        fc.update()


def anim_spin(ob, axis, radians_delta, frames=LOOP):
    ob.rotation_mode = "XYZ"
    base = ob.rotation_euler[axis]
    ob.keyframe_insert("rotation_euler", index=axis, frame=1)
    ob.rotation_euler[axis] = base + radians_delta
    ob.keyframe_insert("rotation_euler", index=axis, frame=1 + frames)
    ob.rotation_euler[axis] = base
    set_cycles(ob, linear=True)


def anim_bob_twinkle(ob, amp_z=0.025, phase=0.0, s_min=0.72, s_max=1.18, periods=2):
    z0 = ob.location.z
    s0 = ob.scale.copy()
    steps = periods * 4
    for k in range(steps + 1):
        u = k / float(steps)
        f = 1 + int(round(u * LOOP))
        ob.location.z = z0 + amp_z * math.sin(TAU * u + phase)
        ob.keyframe_insert("location", index=2, frame=f)
        tw = 0.5 + 0.5 * math.sin(periods * TAU * u + phase * 1.7)
        sc = s_min + (s_max - s_min) * tw
        ob.scale = (s0.x * sc, s0.y * sc, s0.z * sc)
        ob.keyframe_insert("scale", frame=f)
    ob.location.z = z0
    ob.scale = s0
    set_cycles(ob, linear=False)


# ---------------------------------------------------------------------------
# Shaders (Blender 5.3 EEVEE & Cycles compatible)
# ---------------------------------------------------------------------------
def mat_emissive_solid(name, hex_col, strength=4.5):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hex_lin(hex_col)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def mat_tex_glow_card(name, img, strength=2.6, opacity=0.92, animate_surge=False, sat=1.0):
    """Translucent glowing card using Mix(Transparent, Emission) so pastel colors stay vivid on light studio backgrounds!"""
    m = bpy.data.materials.new(name)
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"

    op_mul = nt.nodes.new("ShaderNodeMath")
    op_mul.operation = "MULTIPLY"
    op_mul.use_clamp = True
    op_mul.inputs[1].default_value = opacity

    em.inputs["Strength"].default_value = strength
    if abs(sat - 1.0) > 0.01:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], em.inputs["Color"])
    else:
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], op_mul.inputs[0])
    nt.links.new(op_mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if animate_surge:
        for f, mult in [(1, 1.0), (24, 1.1), (50, 1.55), (72, 1.75), (96, 1.25), (121, 1.0)]:
            em.inputs["Strength"].default_value = strength * mult
            em.inputs["Strength"].keyframe_insert("default_value", frame=f)
        set_cycles(nt, linear=False)
    return m


def mat_pastel_rainbow_ribbon(name, strength=2.3, opacity=0.68, scroll_turns=-2.0, hue_shift=0.0):
    """Silky translucent flowing pastel rainbow energy ribbon shader!
    - UV.y (across width): 5-band pastel rainbow + luminous pearl center streak + feathered edges
    - UV.x (along length): animated shimmering light wave + tapered head/tail alpha falloff
    """
    m = bpy.data.materials.new(name)
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_raw = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_raw.inputs["Vector"])

    # Animated scrolling UV for shimmer streaks
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    # Animate Mapping Location.X linearly for seamless continuous flow!
    mp.inputs["Location"].default_value[0] = 0.0
    mp.inputs["Location"].keyframe_insert("default_value", index=0, frame=1)
    mp.inputs["Location"].default_value[0] = scroll_turns
    mp.inputs["Location"].keyframe_insert("default_value", index=0, frame=1 + LOOP)
    mp.inputs["Location"].default_value[0] = 0.0

    # Combine V (across ribbon) + gentle wave of scrolled U for shimmering iridescent rainbow color
    sep_scr = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(mp.outputs["Vector"], sep_scr.inputs["Vector"])

    # ColorRamp across V (pastel pink -> peach gold -> mint -> sky cyan -> lavender)
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.interpolation = "B_SPLINE"
    elts = ramp_col.color_ramp.elements
    stops = [
        (0.05, "#FF7EC4"),  # Vibrant Pastel Pink
        (0.28, "#FFCF68"),  # Radiant Peach Gold
        (0.50, "#6CF0C4"),  # Luminous Pastel Mint
        (0.72, "#6ACBFF"),  # Vivid Sky Cyan
        (0.95, "#BA88FF"),  # Dreamy Pastel Lavender
    ]
    elts[0].position, elts[0].color = stops[0][0], hex_lin(stops[0][1])
    elts[1].position, elts[1].color = stops[-1][0], hex_lin(stops[-1][1])
    for pos, hx in stops[1:-1]:
        e = elts.new(pos)
        e.color = hex_lin(hx)

    # Slight V shift + soft flow modulation
    v_mod = nt.nodes.new("ShaderNodeMath")
    v_mod.operation = "WRAP"
    v_mod.inputs[1].default_value = 0.0
    v_mod.inputs[2].default_value = 1.0
    v_add = nt.nodes.new("ShaderNodeMath")
    v_add.operation = "ADD"
    v_add.inputs[1].default_value = hue_shift
    nt.links.new(sep_raw.outputs["Y"], v_add.inputs[0])
    nt.links.new(v_add.outputs["Value"], v_mod.inputs[0])
    nt.links.new(v_mod.outputs["Value"], ramp_col.inputs["Fac"])

    # Soft pearl-white inner core streak (peaks near V = 0.5)
    v_dist = nt.nodes.new("ShaderNodeMath")
    v_dist.operation = "SUBTRACT"
    v_dist.inputs[1].default_value = 0.5
    nt.links.new(sep_raw.outputs["Y"], v_dist.inputs[0])
    v_abs = nt.nodes.new("ShaderNodeMath")
    v_abs.operation = "ABSOLUTE"
    nt.links.new(v_dist.outputs["Value"], v_abs.inputs[0])

    # Cross-section alpha: 1 at center V=0.5, smooth feathered 0 at V=0 and V=1
    v_edge = nt.nodes.new("ShaderNodeMapRange")
    v_edge.interpolation_type = "SMOOTHSTEP"
    v_edge.inputs["From Min"].default_value = 0.0
    v_edge.inputs["From Max"].default_value = 0.5
    v_edge.inputs["To Min"].default_value = 1.0
    v_edge.inputs["To Max"].default_value = 0.0
    nt.links.new(v_abs.outputs["Value"], v_edge.inputs["Value"])

    # Thin luminous white shimmer core along center of ribbon
    core_streak = nt.nodes.new("ShaderNodeMapRange")
    core_streak.interpolation_type = "SMOOTHSTEP"
    core_streak.inputs["From Min"].default_value = 0.0
    core_streak.inputs["From Max"].default_value = 0.14
    core_streak.inputs["To Min"].default_value = 0.58
    core_streak.inputs["To Max"].default_value = 0.0
    nt.links.new(v_abs.outputs["Value"], core_streak.inputs["Value"])

    # Mix rainbow color with white pearl core streak
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[7].default_value = (1.0, 0.99, 0.97, 1.0)
    nt.links.new(core_streak.outputs["Result"], col_mix.inputs["Factor"])
    nt.links.new(ramp_col.outputs["Color"], col_mix.inputs[6])

    # Lengthwise fade-in / fade-out at U=0 and U=1
    u_dist = nt.nodes.new("ShaderNodeMath")
    u_dist.operation = "SUBTRACT"
    u_dist.inputs[1].default_value = 0.5
    nt.links.new(sep_raw.outputs["X"], u_dist.inputs[0])
    u_abs = nt.nodes.new("ShaderNodeMath")
    u_abs.operation = "ABSOLUTE"
    nt.links.new(u_dist.outputs["Value"], u_abs.inputs[0])
    u_fade = nt.nodes.new("ShaderNodeMapRange")
    u_fade.interpolation_type = "SMOOTHSTEP"
    u_fade.inputs["From Min"].default_value = 0.34
    u_fade.inputs["From Max"].default_value = 0.50
    u_fade.inputs["To Min"].default_value = 1.0
    u_fade.inputs["To Max"].default_value = 0.0
    nt.links.new(u_abs.outputs["Value"], u_fade.inputs["Value"])

    # Flowing shimmering noise streaks along scrolled U
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 3.0
    # Stretch noise along U so it looks like silky magic threads!
    n_mp = nt.nodes.new("ShaderNodeMapping")
    n_mp.inputs["Scale"].default_value = (1.2, 6.0, 1.0)
    nt.links.new(mp.outputs["Vector"], n_mp.inputs["Vector"])
    nt.links.new(n_mp.outputs["Vector"], noise.inputs["Vector"])

    shimmer = nt.nodes.new("ShaderNodeMapRange")
    shimmer.inputs["From Min"].default_value = 0.25
    shimmer.inputs["From Max"].default_value = 0.78
    shimmer.inputs["To Min"].default_value = 0.45
    shimmer.inputs["To Max"].default_value = 1.15
    nt.links.new(noise.outputs["Fac"], shimmer.inputs["Value"])

    # Combine alpha = v_edge * u_fade * shimmer * opacity
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    nt.links.new(v_edge.outputs["Result"], m1.inputs[0])
    nt.links.new(u_fade.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(shimmer.outputs["Result"], m2.inputs[1])

    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.use_clamp = True
    m3.inputs[1].default_value = opacity
    nt.links.new(m2.outputs["Value"], m3.inputs[0])

    # Emission strength modulated gently by core streak + shimmer
    s_mul = nt.nodes.new("ShaderNodeMath"); s_mul.operation = "MULTIPLY"
    s_mul.inputs[1].default_value = strength
    nt.links.new(shimmer.outputs["Result"], s_mul.inputs[0])

    nt.links.new(col_mix.outputs[2], em.inputs["Color"])
    nt.links.new(s_mul.outputs["Value"], em.inputs["Strength"])
    nt.links.new(m3.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    set_cycles(nt, linear=True)
    return m


# ---------------------------------------------------------------------------
# Procedural VFX Mesh Builders
# ---------------------------------------------------------------------------
def bm_ribbon(pts, widths, up_vecs=None):
    """Build a smooth UV-mapped curved ribbon mesh along `pts` with per-point half-width & orientation."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    n = len(pts)
    rows = []
    segs_v = 4  # 4 cross-segments for silky smooth curvature across ribbon width

    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()

        ref_up = up_vecs[i] if up_vecs is not None else Vector((0, 0, 1))
        if abs(tang.dot(ref_up)) > 0.95:
            ref_up = Vector((1, 0, 0))
        side = tang.cross(ref_up).normalized()
        # Ribbon width vector runs roughly vertically/radially perpendicular to curve
        binorm = side.cross(tang).normalized()
        w = widths[i]
        row = []
        for j in range(segs_v + 1):
            v_frac = j / float(segs_v)
            off = (v_frac - 0.5) * 2.0 * w
            # Gentle pillow camber along side vector so ribbon catches 3D depth
            camber = (1.0 - ((v_frac - 0.5) * 2.0) ** 2) * w * 0.14
            row.append(bm.verts.new(p + binorm * off + side * camber))
        rows.append(row)

    bm.verts.ensure_lookup_table()
    for i in range(n - 1):
        u0 = i / float(n - 1)
        u1 = (i + 1) / float(n - 1)
        for j in range(segs_v):
            v0 = j / float(segs_v)
            v1 = (j + 1) / float(segs_v)
            f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_uv_quad(size_x, size_y, plane="XY"):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hx, hy = size_x * 0.5, size_y * 0.5
    if plane == "XY":
        coords = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)]
    elif plane == "XZ":
        coords = [(-hx, 0, -hy), (hx, 0, -hy), (hx, 0, hy), (-hx, 0, hy)]
    else:  # YZ
        coords = [(0, -hx, -hy), (0, hx, -hy), (0, hx, hy), (0, -hx, hy)]
    vs = [bm.verts.new(c) for c in coords]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_layer].uv = uv
    return bm


def bm_star4_3d(r_out, r_in=None, thick=None):
    """Plump sparkling 3D 4-point diamond star facing -Y (front/back puff)."""
    if r_in is None:
        r_in = r_out * 0.30
    if thick is None:
        thick = r_out * 0.24
    bm = bmesh.new()
    ring = []
    for k in range(8):
        a = k * math.pi / 4.0
        r = r_out if k % 2 == 0 else r_in
        ring.append(bm.verts.new((r * math.cos(a), 0.0, r * math.sin(a))))
    vf = bm.verts.new((0.0, -thick, 0.0))
    vb = bm.verts.new((0.0, thick, 0.0))
    for k in range(8):
        k2 = (k + 1) % 8
        bm.faces.new((vf, ring[k], ring[k2]))
        bm.faces.new((vb, ring[k2], ring[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_star6_core(r_out):
    """Radiant 3D 6-axis sparkle core for exact horn tip."""
    bm = bmesh.new()
    r_in = r_out * 0.24
    # Three orthogonal 4-point star diamonds merged
    for rot_mat in [
        Matrix.Identity(4),
        Matrix.Rotation(math.pi / 2, 4, "Z"),
        Matrix.Rotation(math.pi / 2, 4, "X"),
    ]:
        sub = bm_star4_3d(r_out, r_in, r_in * 0.7)
        bmesh.ops.transform(sub, matrix=rot_mat, verts=sub.verts[:])
        # Copy into main bm
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        sub.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_heart_3d(size):
    """Cute plump 3D pastel heart charm facing -Y."""
    bm = bmesh.new()
    n = 28
    ring = []
    for k in range(n):
        t = TAU * k / n
        # Classic parametric heart
        x = 16.0 * (math.sin(t) ** 3)
        z = 13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t)
        ring.append(bm.verts.new((x / 18.0 * size, 0.0, z / 18.0 * size)))
    vf = bm.verts.new((0.0, -size * 0.36, size * 0.05))
    vb = bm.verts.new((0.0, size * 0.36, size * 0.05))
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((vf, ring[k], ring[k2]))
        bm.faces.new((vb, ring[k2], ring[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_crescent_3d(size):
    """Crisp symmetrical storybook 3D crescent moon charm facing -Y."""
    bm = bmesh.new()
    # Two intersecting circles: outer centered at (0,0) radius R, inner centered at (d, 0) radius r
    # Intersections at x_int = (R^2 - r^2 + d^2) / (2d)
    R = size
    r = size * 0.80
    d = size * 0.44
    x_int = (R * R - r * r + d * d) / (2.0 * d)
    z_int = math.sqrt(max(1e-6, R * R - x_int * x_int))
    a_out = math.atan2(z_int, x_int)      # ~ +70 deg
    a_in = math.atan2(z_int, x_int - d)   # ~ +105 deg

    pts = []
    steps = 20
    # Outer arc from +a_out counterclockwise through pi to 2*pi - a_out (the plump C back!)
    for k in range(steps + 1):
        a = a_out + (TAU - 2.0 * a_out) * (k / float(steps))
        pts.append((R * math.cos(a), R * math.sin(a)))
    # Inner arc back from (2*pi - a_in) clockwise through pi to +a_in
    for k in range(1, steps):
        a = (TAU - a_in) - (TAU - 2.0 * a_in) * (k / float(steps))
        pts.append((d + r * math.cos(a), r * math.sin(a)))

    thick = size * 0.20
    front = [bm.verts.new((px, -thick * 0.5, pz)) for px, pz in pts]
    back = [bm.verts.new((px, thick * 0.5, pz)) for px, pz in pts]
    m = len(pts)
    for k in range(m):
        k2 = (k + 1) % m
        bm.faces.new((front[k], front[k2], back[k2], back[k]))
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# ---------------------------------------------------------------------------
# Main Builder
# ---------------------------------------------------------------------------
def build_vfx_and_stage():
    random.seed(777)
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.fps = 30
    scn.frame_start = 1
    scn.frame_end = LOOP

    col_vfx = get_or_create_col("UnicornPig_VFX")
    col_stage = get_or_create_col("UnicornPig_Stage")
    clear_collection(col_vfx)

    arm = bpy.data.objects["UnicornPig_Rig"]
    vfx_root = make_empty("VFX_UnicornSpecial_Root", col_vfx, loc=(0, 0, 0), size=0.18)

    # Load & pack generated VFX PNG textures
    img_circle = load_packed_image(os.path.join(TEX_DIR, "T_UnicornPig_FX_MagicCircle.png"), "T_UnicornPig_FX_MagicCircle")
    img_ripple = load_packed_image(os.path.join(TEX_DIR, "T_UnicornPig_FX_HoofRipple.png"), "T_UnicornPig_FX_HoofRipple")
    img_flare = load_packed_image(os.path.join(TEX_DIR, "T_UnicornPig_FX_StarFlare.png"), "T_UnicornPig_FX_StarFlare")

    # Materials
    m_circle = mat_tex_glow_card("M_VFX_MagicCircle", img_circle, strength=2.95, opacity=0.98, animate_surge=True, sat=1.35)
    m_circle_outer = mat_tex_glow_card("M_VFX_MagicCircleOuter", img_circle, strength=1.75, opacity=0.36, animate_surge=False, sat=1.25)
    m_ripple = mat_tex_glow_card("M_VFX_HoofRipple", img_ripple, strength=2.45, opacity=0.80, animate_surge=True, sat=1.25)
    m_flare = mat_tex_glow_card("M_VFX_HornStarFlare", img_flare, strength=4.2, opacity=0.96, animate_surge=True, sat=1.15)
    m_horn_core = mat_emissive_solid("M_VFX_HornCore", "#FFFDF0", strength=8.5)

    m_rib_body = mat_pastel_rainbow_ribbon("M_VFX_RainbowRibbon_Body", strength=2.55, opacity=0.78, scroll_turns=-2.0, hue_shift=0.0)
    m_rib_twin = mat_pastel_rainbow_ribbon("M_VFX_RainbowRibbon_Twin", strength=2.25, opacity=0.52, scroll_turns=-3.0, hue_shift=0.35)
    m_rib_horn = mat_pastel_rainbow_ribbon("M_VFX_RainbowRibbon_HornArc", strength=2.65, opacity=0.74, scroll_turns=-2.0, hue_shift=0.18)

    m_star_gold = mat_emissive_solid("M_VFX_StarGold", "#FFF1B0", strength=4.8)
    m_star_pink = mat_emissive_solid("M_VFX_StarPink", "#FFB2DC", strength=4.4)
    m_star_cyan = mat_emissive_solid("M_VFX_StarCyan", "#9AE6FF", strength=4.4)
    m_star_lav = mat_emissive_solid("M_VFX_StarLavender", "#D4B0FF", strength=4.4)
    m_heart = mat_emissive_solid("M_VFX_PastelHeart", "#FF9FD0", strength=3.6)
    m_moon = mat_emissive_solid("M_VFX_CrescentMoon", "#FFEFAD", strength=4.0)
    m_dust_gold = mat_emissive_solid("M_VFX_DustGold", "#FFF5C8", strength=5.5)
    m_dust_pink = mat_emissive_solid("M_VFX_DustPink", "#FFBCE2", strength=5.0)
    m_dust_cyan = mat_emissive_solid("M_VFX_DustCyan", "#AEECFF", strength=5.0)

    # =========================================================================
    # 1. HORN TIP MAGIC STARBURST (Bone-parented to UnicornPig_Rig -> Horn!)
    # =========================================================================
    horn_tip_anchor = make_empty("VFX_HornTip_Anchor", col_vfx, size=0.06)
    horn_tip_anchor.parent = arm
    horn_tip_anchor.parent_type = "BONE"
    horn_tip_anchor.parent_bone = "Horn"
    # In Blender BONE parenting, local (0,0,0) with identity matrix_parent_inverse sits at Horn's TAIL (exact horn tip!)
    horn_tip_anchor.matrix_parent_inverse = Matrix.Identity(4)
    horn_tip_anchor.location = (0.0, 0.012, 0.0)  # tiny +0.012m forward past tip along horn axis!
    horn_tip_anchor.rotation_euler = (0.0, 0.0, 0.0)

    # 3 crossed StarFlare cards (visible as a dazzling starburst from EVERY angle!)
    for pname, rot_e in [
        ("VFX_HornFlare_Front", (math.radians(90), 0.0, 0.0)),
        ("VFX_HornFlare_Side", (math.radians(90), 0.0, math.radians(60))),
        ("VFX_HornFlare_Diag", (math.radians(90), 0.0, math.radians(-60))),
    ]:
        card = obj_from_bm(pname, bm_uv_quad(0.46, 0.46, "XY"), m_flare, col_vfx, smooth=False, parent=horn_tip_anchor)
        card.rotation_euler = rot_e
        # Subtle sparkle spin + climax pulse on Horn Flare!
        for f, sc in [(1, 0.88), (22, 0.78), (44, 1.38), (64, 1.55), (84, 1.32), (105, 0.94), (121, 0.88)]:
            card.scale = (sc, sc, sc)
            card.keyframe_insert("scale", frame=f)
        set_cycles(card, linear=False)

    # 3D Sparkle Core Gem at exact horn tip
    horn_core = obj_from_bm("VFX_HornStarCore_3D", bm_star6_core(0.052), m_horn_core, col_vfx, smooth=False, parent=horn_tip_anchor)
    anim_spin(horn_core, 1, TAU, LOOP)

    # Magic PointLight radiating from Horn Tip (shadowless clean magical glow)
    hl_data = bpy.data.lights.new("VFX_Horn_MagicLight", "POINT")
    hl_data.color = (1.0, 0.92, 0.96)
    hl_data.energy = 14.0
    hl_data.shadow_soft_size = 0.22
    hl_data.use_shadow = False
    hl_obj = bpy.data.objects.new("VFX_Horn_MagicLight", hl_data)
    col_vfx.objects.link(hl_obj)
    hl_obj.parent = horn_tip_anchor
    hl_obj.location = (0.0, 0.03, 0.0)
    for f, en in [(1, 14.0), (22, 10.0), (48, 30.0), (70, 36.0), (96, 18.0), (121, 14.0)]:
        hl_data.energy = en
        hl_data.keyframe_insert("energy", frame=f)
    set_cycles(hl_data, linear=False)

    # =========================================================================
    # 2. SWIRLING PASTEL RAINBOW ENERGY RIBBONS (Matching Reference Image!)
    # =========================================================================
    ribbon_pivot = make_empty("VFX_Ribbons_Root", col_vfx, loc=(0.0, 0.0, 0.0), parent=vfx_root)
    # Gentle breathing & magical expansion during Blessing Climax
    for f, sc, dz in [(1, 1.0, 0.0), (24, 0.97, -0.01), (52, 1.12, 0.14), (72, 1.15, 0.17), (96, 1.04, 0.05), (121, 1.0, 0.0)]:
        ribbon_pivot.scale = (sc, sc, sc)
        ribbon_pivot.location.z = dz
        ribbon_pivot.keyframe_insert("scale", frame=f)
        ribbon_pivot.keyframe_insert("location", index=2, frame=f)
    set_cycles(ribbon_pivot, linear=False)

    # 2A. Main Lower Sweeping Body Spiral Ribbon (wraps diagonally around belly/hooves & up past tail!)
    body_pts, body_w, body_up = [], [], []
    N_BODY = 120
    for k in range(N_BODY):
        t = k / float(N_BODY - 1)
        # Spiral 1.35 turns starting low front-left, sweeping across front belly, up right flank & behind wings!
        ang = math.radians(-155.0) + t * math.radians(475.0)
        rx = 0.43 + 0.06 * math.sin(math.pi * t)
        ry = 0.54 + 0.05 * math.sin(math.pi * t)
        # Diagonal tilt: lower in front (-Y), higher in back (+Y), rising gently over spiral
        x = rx * math.cos(ang)
        y = ry * math.sin(ang) + 0.01
        z = 0.14 + 0.25 * t + 0.085 * math.sin(ang) + 0.025 * math.sin(2.0 * TAU * t)
        body_pts.append(Vector((x, y, z)))
        # Tapered elegant width: wider through the middle sweep, silky tips at ends
        w = 0.058 * (math.sin(math.pi * t) ** 0.55) + 0.008
        body_w.append(w)
        body_up.append(Vector((0.0, -0.18, 1.0)).normalized())
    obj_from_bm("VFX_Ribbon_BodySwirl_Main", bm_ribbon(body_pts, body_w, body_up), m_rib_body, col_vfx, smooth=True, parent=ribbon_pivot)

    # 2B. Twin Companion Body Shimmer Ribbon (layered delicate double-trail around lower body!)
    twin_pts, twin_w, twin_up = [], [], []
    for k in range(N_BODY):
        t = k / float(N_BODY - 1)
        ang = math.radians(-135.0) + t * math.radians(450.0)
        rx = 0.46 + 0.05 * math.sin(math.pi * t)
        ry = 0.57 + 0.04 * math.sin(math.pi * t)
        x = rx * math.cos(ang)
        y = ry * math.sin(ang) + 0.02
        z = 0.10 + 0.27 * t + 0.095 * math.sin(ang + 0.35)
        twin_pts.append(Vector((x, y, z)))
        twin_w.append(0.036 * (math.sin(math.pi * t) ** 0.55) + 0.005)
        twin_up.append(Vector((0.0, -0.15, 1.0)).normalized())
    obj_from_bm("VFX_Ribbon_BodySwirl_Twin", bm_ribbon(twin_pts, twin_w, twin_up), m_rib_twin, col_vfx, smooth=True, parent=ribbon_pivot)

    # 2C. Upper Sweeping Horn-to-Wing Magic Arc Ribbon (EXACT match to top-left curve into horn tip in reference!)
    # Smooth Catmull-Rom / cubic spline control points:
    # Starts near left cheek/shoulder -> arcs wide & upward past left ear -> kisses the horn tip -> trails gracefully back & right behind mane/wings!
    ctrl = [
        Vector((-0.34, -0.14, 0.38)),
        Vector((-0.44, -0.26, 0.54)),
        Vector((-0.30, -0.40, 0.72)),
        Vector((-0.02, -0.46, 0.77)),  # Right through the Horn Tip starburst!
        Vector(( 0.22, -0.32, 0.76)),
        Vector(( 0.38, -0.05, 0.66)),
        Vector(( 0.44,  0.26, 0.52)),
        Vector(( 0.34,  0.48, 0.36)),
    ]

    def catmull_rom_chain(pts_c, samples_per_seg=14):
        out_p = []
        ext = [pts_c[0] + (pts_c[0] - pts_c[1])] + pts_c + [pts_c[-1] + (pts_c[-1] - pts_c[-2])]
        for i in range(1, len(ext) - 2):
            p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
            for s in range(samples_per_seg):
                t = s / float(samples_per_seg)
                t2, t3 = t * t, t * t * t
                q = 0.5 * (
                    (2 * p1)
                    + (-p0 + p2) * t
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
                )
                out_p.append(q)
        out_p.append(pts_c[-1])
        return out_p

    arc_pts = catmull_rom_chain(ctrl, 14)
    n_arc = len(arc_pts)
    arc_w = [0.044 * (math.sin(math.pi * i / (n_arc - 1)) ** 0.55) + 0.006 for i in range(n_arc)]
    # Orient ribbon face nicely toward camera/outward radial
    arc_up = [Vector((0.15, -0.35, 0.92)).normalized() for _ in range(n_arc)]
    obj_from_bm("VFX_Ribbon_HornArc", bm_ribbon(arc_pts, arc_w, arc_up), m_rib_horn, col_vfx, smooth=True, parent=ribbon_pivot)

    # 2D. Delicate High Halo Wisp behind wings & tail
    ctrl_wisp = [
        Vector((-0.40,  0.18, 0.30)),
        Vector((-0.44,  0.34, 0.48)),
        Vector((-0.20,  0.54, 0.62)),
        Vector(( 0.14,  0.58, 0.60)),
        Vector(( 0.42,  0.40, 0.44)),
        Vector(( 0.46,  0.10, 0.28)),
    ]
    wisp_pts = catmull_rom_chain(ctrl_wisp, 12)
    n_w = len(wisp_pts)
    wisp_w = [0.028 * (math.sin(math.pi * i / (n_w - 1)) ** 0.6) + 0.004 for i in range(n_w)]
    obj_from_bm("VFX_Ribbon_BackWisp", bm_ribbon(wisp_pts, wisp_w), m_rib_twin, col_vfx, smooth=True, parent=ribbon_pivot)

    # =========================================================================
    # 3. FLOATING CELESTIAL CHARMS (Stars, Pastel Hearts, Crescent Moons, Stardust!)
    # =========================================================================
    cel_root = make_empty("VFX_Celestials_Root", col_vfx, loc=(0, 0, 0), parent=vfx_root)

    # 16 Glowing 4-Point Diamond Stars (hand-placed around pig matching reference silhouette!)
    star_specs = [
        # (pos, radius, material, phase)
        ((-0.42, -0.26, 0.42), 0.036, m_star_gold, 0.0),
        ((-0.46, -0.14, 0.22), 0.024, m_star_pink, 0.7),
        ((-0.36, -0.34, 0.62), 0.022, m_star_cyan, 1.4),
        ((-0.20, -0.46, 0.84), 0.026, m_star_gold, 2.1),
        (( 0.24, -0.34, 0.76), 0.038, m_star_gold, 0.5),
        (( 0.36, -0.18, 0.64), 0.024, m_star_pink, 1.8),
        (( 0.46,  0.08, 0.46), 0.032, m_star_cyan, 2.7),
        (( 0.48,  0.26, 0.66), 0.028, m_star_gold, 3.4),
        (( 0.38,  0.42, 0.30), 0.034, m_star_lav,  4.1),
        (( 0.16, -0.44, 0.16), 0.028, m_star_gold, 1.1),
        ((-0.28, -0.40, 0.14), 0.030, m_star_cyan, 2.4),
        ((-0.44,  0.24, 0.58), 0.030, m_star_lav,  3.8),
        ((-0.32,  0.46, 0.40), 0.026, m_star_gold, 4.9),
        (( 0.02,  0.56, 0.56), 0.032, m_star_pink, 5.4),
        (( 0.34, -0.36, 0.26), 0.022, m_star_lav,  0.9),
        ((-0.18,  0.48, 0.72), 0.024, m_star_gold, 3.1),
    ]
    for i, (pos, rad, mat, ph) in enumerate(star_specs):
        st = obj_from_bm(f"VFX_Star4_{i:02d}", bm_star4_3d(rad), mat, col_vfx, smooth=False, parent=cel_root)
        st.location = pos
        # Face slightly outward from center so stars read nicely from all 360 views
        yaw = math.atan2(pos[1], pos[0]) + math.pi / 2.0
        st.rotation_euler = (0.0, 0.0, yaw)
        anim_bob_twinkle(st, amp_z=0.026, phase=ph, s_min=0.62, s_max=1.22, periods=2)

    # 4 Glowing 3D Pastel Pink Hearts (matching reference: upper-left near horn arc + flanks!)
    heart_specs = [
        ((-0.46, -0.22, 0.64), 0.024, 0.4),
        (( 0.42, -0.10, 0.34), 0.022, 2.0),
        ((-0.38,  0.32, 0.50), 0.020, 3.7),
        (( 0.28,  0.48, 0.66), 0.022, 5.1),
    ]
    for i, (pos, sz, ph) in enumerate(heart_specs):
        ht = obj_from_bm(f"VFX_Heart_{i:02d}", bm_heart_3d(sz), m_heart, col_vfx, smooth=True, parent=cel_root)
        ht.location = pos
        yaw = math.atan2(pos[1], pos[0]) + math.pi / 2.0
        ht.rotation_euler = (0.0, math.radians(10 * (1 if i % 2 == 0 else -1)), yaw)
        anim_bob_twinkle(ht, amp_z=0.030, phase=ph, s_min=0.78, s_max=1.18, periods=2)

    # 4 Glowing 3D Pale-Gold Crescent Moons (matching reference: upper-right + lower-left!)
    moon_specs = [
        (( 0.32, -0.22, 0.80), 0.030, 0.6),   # Upper-right iconic moon!
        ((-0.46, -0.24, 0.24), 0.028, 2.3),   # Lower-left iconic moon!
        ((-0.34,  0.38, 0.68), 0.026, 3.9),
        (( 0.44,  0.30, 0.48), 0.026, 5.2),
    ]
    for i, (pos, sz, ph) in enumerate(moon_specs):
        mn = obj_from_bm(f"VFX_Moon_{i:02d}", bm_crescent_3d(sz), m_moon, col_vfx, smooth=True, parent=cel_root)
        mn.location = pos
        yaw = math.atan2(pos[1], pos[0]) + math.pi / 2.0
        mn.rotation_euler = (0.0, math.radians(-22), yaw)
        anim_bob_twinkle(mn, amp_z=0.028, phase=ph, s_min=0.80, s_max=1.16, periods=2)

    # Shimmering Pastel Stardust Motes (delicate fine sparkles hugging ribbons & ambient shell, clear of pig face!)
    dust_groups = [
        ("VFX_Stardust_Gold", m_dust_gold, 110, 1),
        ("VFX_Stardust_Pink", m_dust_pink, 95, -1),
        ("VFX_Stardust_Cyan", m_dust_cyan, 90, 1),
    ]
    all_ribbon_pts = body_pts + twin_pts + arc_pts
    for dname, dmat, count, spin_dir in dust_groups:
        bm = bmesh.new()
        placed = 0
        tries = 0
        while placed < count and tries < count * 6:
            tries += 1
            if placed < int(count * 0.62):
                base_p = random.choice(all_ribbon_pts)
                jitter = Vector((random.gauss(0, 0.036), random.gauss(0, 0.036), random.gauss(0, 0.032)))
                p = base_p + jitter
            else:
                a = random.uniform(0, TAU)
                r = random.uniform(0.42, 0.66)
                z = random.uniform(0.08, 0.86)
                p = Vector((r * math.cos(a), r * math.sin(a), z))
            # Keep clear sightline around adorable eyes & snout!
            if p.y < -0.22 and abs(p.x) < 0.24 and 0.20 < p.z < 0.54:
                continue
            rad = random.uniform(0.0018, 0.0046)
            sub = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
            for v in sub["verts"]:
                v.co += p
            placed += 1
        d_obj = obj_from_bm(dname, bm, dmat, col_vfx, smooth=True, parent=cel_root)
        anim_spin(d_obj, 2, spin_dir * TAU, LOOP)

    # =========================================================================
    # 4. PASTEL RAINBOW MAGIC CIRCLE & HOOF RIPPLES ON GROUND
    # =========================================================================
    mc_root = make_empty("VFX_MagicCircle_Root", col_vfx, loc=(0.0, 0.0, 0.0), parent=vfx_root)

    # Main 2048x2048 Pastel Rainbow Rune Magic Circle (rotates +90 deg / 120f -> exact 4-fold seamless loop!)
    mc_main = obj_from_bm("VFX_MagicCircle_Main", bm_uv_quad(1.42, 1.42, "XY"), m_circle, col_vfx, smooth=False, parent=mc_root)
    mc_main.location = (0.0, 0.0, 0.004)
    anim_spin(mc_main, 2, math.radians(90.0), LOOP)

    # Soft Counter-Rotating Outer Pastel Glow Shimmer
    mc_halo = obj_from_bm("VFX_MagicCircle_OuterHalo", bm_uv_quad(1.66, 1.66, "XY"), m_circle_outer, col_vfx, smooth=False, parent=mc_root)
    mc_halo.location = (0.0, 0.0, 0.002)
    anim_spin(mc_halo, 2, math.radians(-90.0), LOOP)

    # Glowing Hoof Ripple Rings right under the hooves (stronger on front hooves like reference!)
    hoof_ripples = [
        ("VFX_HoofRipple_FL", (-0.111, -0.164, 0.006), 0.25, 0.0),
        ("VFX_HoofRipple_FR", ( 0.111, -0.164, 0.006), 0.25, 1.6),
        ("VFX_HoofRipple_BL", (-0.137,  0.165, 0.006), 0.21, 3.1),
        ("VFX_HoofRipple_BR", ( 0.137,  0.165, 0.006), 0.21, 4.7),
    ]
    for rname, rpos, rsz, ph in hoof_ripples:
        rp = obj_from_bm(rname, bm_uv_quad(rsz, rsz, "XY"), m_ripple, col_vfx, smooth=False, parent=mc_root)
        rp.location = rpos
        # Gentle ripple breath + pulse on launch/land of 07_Special_MagicBlessing
        for f, sc in [(1, 0.92), (18, 1.15), (38, 1.32), (60, 0.96), (92, 1.28), (108, 1.05), (121, 0.92)]:
            rp.scale = (sc, sc, 1.0)
            rp.keyframe_insert("scale", frame=f)
        set_cycles(rp, linear=False)

    # Soft Pastel Floor Uplight from the Magic Circle (shadowless for silky-clean belly glow)
    ul_data = bpy.data.lights.new("VFX_MagicCircle_Uplight", "AREA")
    ul_data.shape = "DISK"
    ul_data.size = 1.05
    ul_data.color = (1.0, 0.88, 0.98)
    ul_data.energy = 8.0
    ul_data.use_shadow = False
    ul_obj = bpy.data.objects.new("VFX_MagicCircle_Uplight", ul_data)
    col_vfx.objects.link(ul_obj)
    ul_obj.parent = mc_root
    ul_obj.location = (0.0, 0.0, 0.02)
    ul_obj.rotation_euler = (math.radians(180), 0.0, 0.0)  # Pointing UP toward pig belly!

    # =========================================================================
    # 5. DREAMY STUDIO STAGE, LIGHTING, CAMERA & BLENDER 5.3 BLOOM COMPOSITOR
    # =========================================================================
    clear_collection(col_stage)

    # Bright cozy pastel-pearl studio world (balanced so pink coat, dark eyes & pastel VFX all POP!)
    if not scn.world:
        scn.world = bpy.data.worlds.new("World")
    wnt = scn.world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = hex_lin("#DEDCE4")
    wbg.inputs["Strength"].default_value = 0.52
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    # Seamless studio floor (large radius + radial edge fade to world color -> zero horizon line!)
    bm_fl = bmesh.new()
    bmesh.ops.create_circle(bm_fl, cap_ends=True, radius=18.0, segments=64)
    m_floor = bpy.data.materials.new("M_Stage_StudioFloor")
    m_floor.surface_render_method = "BLENDED"
    fnt = m_floor.node_tree
    f_out = next(n for n in fnt.nodes if n.type == "OUTPUT_MATERIAL")
    f_bsdf = next(n for n in fnt.nodes if n.type == "BSDF_PRINCIPLED")
    f_bsdf.inputs["Base Color"].default_value = hex_lin("#E4E2EA")
    f_bsdf.inputs["Roughness"].default_value = 0.70
    if "Specular IOR Level" in f_bsdf.inputs:
        f_bsdf.inputs["Specular IOR Level"].default_value = 0.18
    # Smooth radial alpha fade into the seamless studio background
    ftc = fnt.nodes.new("ShaderNodeTexCoord")
    flen = fnt.nodes.new("ShaderNodeVectorMath"); flen.operation = "LENGTH"
    fnt.links.new(ftc.outputs["Object"], flen.inputs[0])
    fmap = fnt.nodes.new("ShaderNodeMapRange"); fmap.interpolation_type = "SMOOTHSTEP"
    fmap.inputs["From Min"].default_value = 1.6
    fmap.inputs["From Max"].default_value = 5.2
    fmap.inputs["To Min"].default_value = 1.0
    fmap.inputs["To Max"].default_value = 0.0
    fnt.links.new(flen.outputs["Value"], fmap.inputs["Value"])
    ftrans = fnt.nodes.new("ShaderNodeBsdfTransparent")
    fmix = fnt.nodes.new("ShaderNodeMixShader")
    fnt.links.new(fmap.outputs["Result"], fmix.inputs["Fac"])
    fnt.links.new(ftrans.outputs["BSDF"], fmix.inputs[1])
    fnt.links.new(f_bsdf.outputs["BSDF"], fmix.inputs[2])
    fnt.links.new(fmix.outputs["Shader"], f_out.inputs["Surface"])

    fl_obj = obj_from_bm("Stage_StudioFloor", bm_fl, m_floor, col_stage, smooth=True, cast_shadow=False)
    fl_obj.location = (0.0, 0.0, -0.001)

    # Higher quality EEVEE sampling for silky-clean translucent ribbons
    if hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = 64
    if hasattr(scn.eevee, "taa_samples"):
        scn.eevee.taa_samples = 32

    # 3-Point Soft Cozy Studio Lights (tuned for rich peach-pink skin & crisp dark glossy eyes!)
    def add_area_light(name, loc, target, energy, color_hex, size=1.4):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "DISK"
        ld.size = size
        ld.energy = energy
        ld.color = hex_lin(color_hex)[:3]
        lo = bpy.data.objects.new(name, ld)
        col_stage.objects.link(lo)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area_light("Stage_KeyLight", (1.6, -1.9, 2.0), (0.0, 0.0, 0.36), 62.0, "#FFF8F0", size=1.8)
    add_area_light("Stage_FillLight", (-1.9, -1.3, 1.2), (0.0, 0.0, 0.36), 26.0, "#ECF3FF", size=2.2)
    add_area_light("Stage_RimLight", (-0.7, 1.9, 1.5), (0.0, 0.0, 0.44), 48.0, "#FFE0F4", size=1.6)

    # Hero 3/4 Camera matching the EXACT reference image framing (front-left/right 3/4 showing full Magic Circle + Horn + Wings + Tail!)
    cam_data = bpy.data.cameras.new("Stage_HeroCamera")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("Stage_HeroCamera", cam_data)
    col_stage.objects.link(cam_obj)
    cam_loc = Vector((1.72, -2.28, 1.12))
    cam_tgt = Vector((0.0, 0.02, 0.36))
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam_obj

    # Color management: AgX Medium High Contrast with slightly lowered exposure for lush pastel colors!
    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        try:
            scn.view_settings.look = "AgX - Base Contrast"
        except TypeError:
            pass
    scn.view_settings.exposure = -0.22

    # Blender 5.3 Compositor Glare (FOG_GLOW Bloom!)
    old_cg = bpy.data.node_groups.get("UnicornPig_BloomComp")
    if old_cg:
        bpy.data.node_groups.remove(old_cg)
    cg = bpy.data.node_groups.new("UnicornPig_BloomComp", "CompositorNodeTree")
    cg.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cg.nodes.new("CompositorNodeRLayers")
    glare = cg.nodes.new("CompositorNodeGlare")
    out_n = cg.nodes.new("NodeGroupOutput")

    rl.location = (-300, 0)
    glare.location = (0, 0)
    out_n.location = (300, 0)

    # Configure Blender 5.3 Glare inputs safely
    def set_inp(node, name, val):
        if name in node.inputs:
            try:
                node.inputs[name].default_value = val
            except Exception as e:
                print(f"Glare input {name} note: {e}")

    set_inp(glare, "Type", "Bloom")
    set_inp(glare, "Quality", "High")
    set_inp(glare, "Threshold", 1.05)
    set_inp(glare, "Smoothness", 0.35)
    set_inp(glare, "Strength", 0.45)
    set_inp(glare, "Size", 0.72)

    cg.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cg.links.new(glare.outputs["Image"], out_n.inputs["Image"])
    scn.compositing_node_group = cg
    scn.render.use_compositing = True

    # Enable viewport compositor bloom in live 3D viewports too!
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.shading.use_compositor = "ALWAYS"
                        sp.shading.type = "RENDERED"

    # Hide armature overlay only if desired? Keep rig visible in viewport or subtly neat:
    arm.show_in_front = False

    # Confirm active animation is 07_Special_MagicBlessing
    act = bpy.data.actions.get("07_Special_MagicBlessing")
    if act:
        arm.animation_data.action = act
        if act.slots:
            arm.animation_data.action_slot = act.slots[0]
    scn.frame_set(1)
    bpy.context.view_layer.update()

    # Verify exact Horn Tip Anchor world position
    print("Horn Tip Anchor world pos at f1:", tuple(round(v, 4) for v in horn_tip_anchor.matrix_world.translation))
    print(f"UnicornPig_VFX built cleanly! Objects in UnicornPig_VFX: {len(col_vfx.objects)}")


if __name__ == "__main__":
    build_vfx_and_stage()
