"""Build Secret-Tier VFX v4.2 & Hero Stage for SC001 Astral Thunder Pig in Blender 5.3.
User-directed v4.2 Secret VFX refinements:
  1. LIVING, EXPRESSIVE Golden Aura Dragon:
     - Sculpted celestial eastern dragon with roaring open jaws, blazing white-gold eyes,
       flowing multi-layered mane/crest spikes, long whiskers, dorsal fin ridge, ethereal claws,
       and procedural shimmering golden-scale energy shader (airy translucent core + glowing rim
       + animated electric scale veins).
     - Animated undulating slither (`WAVE` modifier) + 360-deg wide orbit around the pig
       WITHOUT blocking the pig's face, chest, or armor!
  2. 2 Opposite-Side Magic Circles that BOTH:
     - Spin rapidly around their own local axis (±720 deg), AND
     - Orbit 360 deg around the pig (counter-orbiting the Aura Dragon via VFX_MagicCircles_OrbitPivot)!
  3. Progressive downward-striking organic fractal lightning ("ไล่ค่อยผ่าลงมา") with dual-layer
     white-gold core + amber plasma halo and branching forks radiating from both orbiting portals.
  4. Rich dense lightning aura (ground arcs, horn/wing wisps, 3D crossed golden sparks, flat ground rune).
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

TEX_DIR = r"D:\ModelPigHappyPigFarm\AstralThunderPig_Secret\textures"
OUT_DIR = r"D:\ModelPigHappyPigFarm\AstralThunderPig_Secret"


def ensure_col(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def clear_col(col):
    for ob in list(col.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def make_emissive_mat(name, color, strength=3.5, alpha=1.0, fresnel_boost=0.0, fresnel_blend=0.45):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)

    if alpha < 0.99 or fresnel_boost > 0.0:
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        trans.location = (60, -140)
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.location = (60, 90)
        emit.inputs["Color"].default_value = (*color, 1.0)
        emit.inputs["Strength"].default_value = strength
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.location = (330, 0)
        if fresnel_boost > 0.0:
            lw = nt.nodes.new("ShaderNodeLayerWeight")
            lw.location = (-320, 150)
            lw.inputs["Blend"].default_value = fresnel_blend
            pw = nt.nodes.new("ShaderNodeMath")
            pw.operation = "POWER"
            pw.location = (-160, 150)
            pw.inputs[1].default_value = 1.5
            nt.links.new(lw.outputs["Facing"], pw.inputs[0])

            m_mul = nt.nodes.new("ShaderNodeMath")
            m_mul.operation = "MULTIPLY_ADD"
            m_mul.location = (20, 210)
            m_mul.inputs[1].default_value = fresnel_boost
            m_mul.inputs[2].default_value = alpha
            m_mul.use_clamp = True
            nt.links.new(pw.outputs["Value"], m_mul.inputs[0])
            nt.links.new(m_mul.outputs["Value"], mix.inputs["Fac"])
        else:
            mix.inputs["Fac"].default_value = alpha
        nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
        nt.links.new(emit.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.location = (220, 0)
        emit.inputs["Color"].default_value = (*color, 1.0)
        emit.inputs["Strength"].default_value = strength
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_living_dragon_mat(name="M_VFX_LivingGoldenDragon"):
    """Living ethereal celestial dragon shader:
    Translucent amber-gold interior + blazing white-gold Fresnel rim + shimmering Voronoi scale veins!"""
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 100)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 22.0
    vor.location = (-440, 200)
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    # Sharp glowing scale lattice lines where Voronoi distance to edge is tiny
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = (-220, 220)
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (1.0, 0.96, 0.70, 1.0)  # bright white-gold veins
    cr.color_ramp.elements[1].position = 0.18
    cr.color_ramp.elements[1].color = (0.95, 0.56, 0.08, 1.0)  # rich amber-gold spirit body
    nt.links.new(vor.outputs["Distance"], cr.inputs["Fac"])

    # Scale edge mask for boosted emission & alpha along scale edges
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-220, -20)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.14
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    mr.clamp = True
    nt.links.new(vor.outputs["Distance"], mr.inputs["Value"])

    # Fresnel rim glow so dragon silhouette reads razor-sharp while staying airy/translucent
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-440, -220)
    lw.inputs["Blend"].default_value = 0.44

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.35
    pw.location = (-220, -220)
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])

    # Combine rim + scale veins + base alpha
    add_vein = nt.nodes.new("ShaderNodeMath")
    add_vein.operation = "MULTIPLY_ADD"
    add_vein.inputs[1].default_value = 0.42
    add_vein.location = (20, -40)
    nt.links.new(mr.outputs["Result"], add_vein.inputs[0])
    nt.links.new(pw.outputs["Value"], add_vein.inputs[2])

    alpha_calc = nt.nodes.new("ShaderNodeMath")
    alpha_calc.operation = "MULTIPLY_ADD"
    alpha_calc.inputs[1].default_value = 0.58
    alpha_calc.inputs[2].default_value = 0.14
    alpha_calc.use_clamp = True
    alpha_calc.location = (240, -60)
    nt.links.new(add_vein.outputs["Value"], alpha_calc.inputs[0])

    # Dynamic emission strength (brighter on scale edges & silhouette rim)
    str_calc = nt.nodes.new("ShaderNodeMath")
    str_calc.operation = "MULTIPLY_ADD"
    str_calc.inputs[1].default_value = 3.2
    str_calc.inputs[2].default_value = 1.8
    str_calc.location = (240, 140)
    nt.links.new(add_vein.outputs["Value"], str_calc.inputs[0])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (260, -240)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (440, 120)
    nt.links.new(cr.outputs["Color"], emit.inputs["Color"])
    nt.links.new(str_calc.outputs["Value"], emit.inputs["Strength"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (600, 0)
    nt.links.new(alpha_calc.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_tex_emissive_mat(name, png_path, strength=3.2, tint=(1.0, 0.92, 0.62), alpha_scale=1.0):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-280, 0)
    img = bpy.data.images.load(png_path, check_existing=True)
    img.pack()
    tex.image = img

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (60, -140)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (60, 80)
    emit.inputs["Strength"].default_value = strength

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 1.0
    mix_col.inputs["B"].default_value = (*tint, 1.0)
    mix_col.location = (-40, 120)

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (340, 0)

    nt.links.new(tex.outputs["Color"], mix_col.inputs["A"])
    nt.links.new(mix_col.outputs["Result"], emit.inputs["Color"])

    if alpha_scale < 0.99:
        a_mul = nt.nodes.new("ShaderNodeMath")
        a_mul.operation = "MULTIPLY"
        a_mul.location = (60, 220)
        a_mul.inputs[1].default_value = alpha_scale
        a_mul.use_clamp = True
        nt.links.new(tex.outputs["Alpha"], a_mul.inputs[0])
        nt.links.new(a_mul.outputs["Value"], mix_s.inputs["Fac"])
    else:
        nt.links.new(tex.outputs["Alpha"], mix_s.inputs["Fac"])

    nt.links.new(trans.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def add_tube_along_points(bm, pts, radii, sides=8, cap_ends=True, mat_index=0):
    rings = []
    for i, (pt, rad) in enumerate(zip(pts, radii)):
        p = Vector(pt)
        if i == 0:
            tang = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            tang = (p - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        side_x = tang.cross(up).normalized()
        side_y = side_x.cross(tang).normalized()
        ring = []
        for s_idx in range(sides):
            ang = 2.0 * math.pi * s_idx / sides
            v_pos = p + (side_x * math.cos(ang) + side_y * math.sin(ang)) * rad
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s_idx in range(sides):
            sn = (s_idx + 1) % sides
            f = bm.faces.new((r0[s_idx], r0[sn], r1[sn], r1[s_idx]))
            f.material_index = mat_index

    if cap_ends and len(rings) >= 2:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_index
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_index
    return rings


def add_spike(bm, base, tip, r_base=0.015, sides=4, mat_index=0):
    b = Vector(base)
    t = Vector(tip)
    tang = (t - b).normalized()
    up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
    sx = tang.cross(up).normalized()
    sy = sx.cross(tang).normalized()
    ring = []
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        ring.append(bm.verts.new(b + (sx * math.cos(ang) + sy * math.sin(ang)) * r_base))
    vt = bm.verts.new(t)
    for i in range(sides):
        f = bm.faces.new((ring[i], ring[(i + 1) % sides], vt))
        f.material_index = mat_index
    fb = bm.faces.new(list(reversed(ring)))
    fb.material_index = mat_index


def set_linear_fcurves(id_block):
    from bpy_extras import anim_utils
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return
    cb = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.update()


def build_living_aura_dragon(col_vfx, mat_dragon, mat_dragon_bright):
    """Expressive, ALIVE celestial Eastern Thunder Dragon coiling gracefully around the pig!
    - Shimmering translucent energy scale body + blazing white-gold eyes, mane flames, horns & whiskers
    - Expressive S-curve sinusoidal body swim + animated WAVE slither modifier
    - Head soars proudly behind & above the pig's upper-back sky (NEVER blocking the pig or magic circles!)"""
    bm = bmesh.new()
    N = 44
    spine_pts, spine_r = [], []
    # At frame 70 (rotZ ~ 207 deg):
    # Setting head local angle to -92 deg puts world head angle at ~115 deg (upper back-center/right sky,
    # rising clearly ABOVE the pig's back & between the two magic circles!)
    for i in range(N):
        t = i / float(N - 1)
        ang = math.radians(-388.0 + 296.0 * t)
        # Graceful fluid serpentine S-curve swimming widely around the pig
        rad = 0.68 + 0.075 * math.sin(t * math.pi * 4.0) - 0.11 * (t ** 2.2)
        # Silky-smooth C2-continuous serpentine rise & cresting neck arch (ZERO corner kink!):
        # Stays low in front (t < 0.50 -> NEVER blocks pig!), sweeps smoothly up behind right wing,
        # crests gracefully near t=0.85, and glides forward-level into the roaring dragon head!
        arch_rise = 1.12 * (t ** 2.15) - 0.30 * (t ** 5.5)
        z = 0.14 + arch_rise + 0.042 * math.sin(t * math.pi * 3.0)
        spine_pts.append(Vector((rad * math.cos(ang), rad * math.sin(ang) + 0.08, z)))

        # Sculpted tapered celestial dragon silhouette: whip tail -> graceful muscular mid -> lithe neck
        if t < 0.22:
            r = 0.004 + 0.026 * (t / 0.22)
        elif t < 0.78:
            r = 0.030 + 0.009 * math.sin((t - 0.22) * math.pi / 0.56)
        else:
            r = 0.030 + 0.006 * math.sin((t - 0.78) * math.pi / 0.22)
        spine_r.append(r)

    add_tube_along_points(bm, spine_pts, spine_r, sides=10, cap_ends=True, mat_index=0)

    # Flowing layered dorsal lightning-flame ridge fins along the entire spine!
    for i in range(3, N - 1):
        p = spine_pts[i]
        t = i / float(N - 1)
        tang = (spine_pts[min(N - 1, i + 1)] - spine_pts[max(0, i - 1)]).normalized()
        out_dir = Vector((p.x, p.y - 0.08, 0.55)).normalized()
        fin_dir = (out_dir * 0.75 - tang * 0.55).normalized()
        scale_f = 0.45 + 0.75 * math.sin(t * math.pi * 0.95)
        fin_len = (0.062 if i % 2 == 0 else 0.042) * scale_f
        mat_idx = 1 if i % 3 == 0 else 0
        add_spike(bm, p + out_dir * (spine_r[i] * 0.65), p + fin_dir * (spine_r[i] + fin_len), r_base=0.011 * scale_f, sides=4, mat_index=mat_idx)

    # Swept multi-frond glowing tail plume
    t0 = spine_pts[0]
    t_back = (spine_pts[0] - spine_pts[1]).normalized()
    for oy, oz, ln in [(-0.04, 0.02, 0.11), (0.0, 0.05, 0.13), (0.04, 0.01, 0.10), (0.0, -0.04, 0.09)]:
        add_spike(bm, t0, t0 + (t_back + Vector((oy, oy * 0.5, oz))).normalized() * ln, r_base=0.009, sides=4, mat_index=1)

    # Subtle ethereal front & hind dragon limbs + clawed lightning wisps (adds huge life!)
    for idx_limb, reach in [(int(N * 0.72), 0.11), (int(N * 0.34), 0.095)]:
        lp_base = spine_pts[idx_limb]
        tang = (spine_pts[idx_limb + 1] - spine_pts[idx_limb - 1]).normalized()
        out_v = Vector((lp_base.x, lp_base.y - 0.08, 0.0)).normalized()
        side_v = tang.cross(Vector((0, 0, 1))).normalized()
        for sx in (-1.0, 1.0):
            knee = lp_base + side_v * (sx * reach * 0.55) + out_v * (reach * 0.35) + Vector((0, 0, -reach * 0.45))
            paw = knee + tang * (reach * 0.55) + out_v * (reach * 0.25) + Vector((0, 0, -reach * 0.25))
            add_tube_along_points(bm, [lp_base, knee, paw], [0.014, 0.010, 0.008], sides=5, mat_index=0)
            # 3 slender dragon claws
            for c_ang in (-0.45, 0.0, 0.45):
                c_dir = (tang + side_v * (sx * 0.35 + c_ang * 0.4) + Vector((0, 0, -0.35))).normalized()
                add_spike(bm, paw, paw + c_dir * 0.038, r_base=0.0045, sides=4, mat_index=1)

    # Majestic celestial dragon head — leveled & slightly pitched forward-down along its swimming arc!
    hc = spine_pts[-1]
    fwd_raw = (spine_pts[-1] - spine_pts[-2]).normalized()
    # Keep head sleek, horizontal & fiercely gazing slightly downward along the orbit (NEVER tilted up!)
    fwd_horiz = Vector((fwd_raw.x, fwd_raw.y, 0.0)).normalized()
    fwd = (fwd_horiz * 0.96 + Vector((0.0, 0.0, -0.18))).normalized()
    up = Vector((0, 0, 1))
    right = fwd.cross(up).normalized()
    up = right.cross(fwd).normalized()

    def lp(rx, fy, uz):
        return hc + right * rx + fwd * fy + up * uz

    # Sleek noble eastern dragon upper snout (strong brow, gently curved nose bridge — no awkward upturned beak!)
    add_tube_along_points(
        bm,
        [lp(0, -0.02, 0.014), lp(0, 0.055, 0.022), lp(0, 0.135, 0.008), lp(0, 0.195, 0.004)],
        [0.044, 0.042, 0.026, 0.013],
        sides=8,
        mat_index=0,
    )
    # Natural fierce roaring lower jaw
    add_tube_along_points(
        bm,
        [lp(0, 0.00, -0.014), lp(0, 0.070, -0.046), lp(0, 0.145, -0.050)],
        [0.026, 0.019, 0.010],
        sides=6,
        mat_index=0,
    )
    # Blazing Thunder Core Orb inside the roaring jaws!
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.018, matrix=Matrix.Translation(lp(0, 0.105, -0.016)))
    for f in bm.faces[-80:]:
        if (f.calc_center_median() - lp(0, 0.105, -0.016)).length < 0.024:
            f.material_index = 1

    # Symmetrical facial features: blazing eyes, branching antler-horns, flowing mane crest, fangs & long whiskers!
    for sx in (-1.0, 1.0):
        # Blazing white-gold dragon eye (bright material slot 1!)
        eye_c = lp(sx * 0.036, 0.062, 0.036)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.012, matrix=Matrix.Translation(eye_c))
        for f in bm.faces[-20:]:
            if (f.calc_center_median() - eye_c).length < 0.018:
                f.material_index = 1
        # Fierce glowing brow ridge spike
        add_spike(bm, lp(sx * 0.030, 0.072, 0.050), lp(sx * 0.052, 0.015, 0.072), r_base=0.008, sides=4, mat_index=1)

        # Majestic swept celestial antler horns (bright glowing tips!)
        h_pts = [
            lp(sx * 0.028, -0.01, 0.040),
            lp(sx * 0.068, -0.075, 0.105),
            lp(sx * 0.098, -0.155, 0.155),
            lp(sx * 0.112, -0.225, 0.185),
        ]
        add_tube_along_points(bm, h_pts, [0.015, 0.011, 0.007, 0.002], sides=5, mat_index=1)
        add_spike(bm, h_pts[1], h_pts[1] + right * (sx * 0.035) + up * 0.058, r_base=0.007, sides=4, mat_index=1)
        add_spike(bm, h_pts[2], h_pts[2] + right * (sx * 0.028) - fwd * 0.025 + up * 0.045, r_base=0.005, sides=4, mat_index=1)

        # Rich flowing mane flames around cheek & neck
        for dy, dz, ln in [(-0.01, 0.032, 0.10), (-0.035, 0.005, 0.115), (-0.045, -0.024, 0.10), (-0.025, -0.050, 0.08)]:
            b = lp(sx * 0.038, dy, dz)
            add_spike(bm, b, b + (right * (sx * 0.07) - fwd * 0.095 + up * (dz * 0.8)).normalized() * ln, r_base=0.012, sides=4, mat_index=1)

        # Upper & lower fangs
        add_spike(bm, lp(sx * 0.020, 0.145, 0.008), lp(sx * 0.020, 0.148, -0.026), r_base=0.005, sides=4, mat_index=1)
        add_spike(bm, lp(sx * 0.016, 0.125, -0.048), lp(sx * 0.016, 0.128, -0.022), r_base=0.004, sides=4, mat_index=1)

        # Long flowing celestial dragon whiskers streaming gracefully back in the wind!
        w_pts = [
            lp(sx * 0.024, 0.140, 0.008),
            lp(sx * 0.090, 0.095, -0.022),
            lp(sx * 0.155, -0.015, 0.006),
            lp(sx * 0.195, -0.145, 0.042),
            lp(sx * 0.175, -0.255, 0.015),
        ]
        add_tube_along_points(bm, w_pts, [0.0055, 0.0040, 0.0030, 0.0020, 0.0008], sides=4, mat_index=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("VFX_AuraDragon_Mesh")
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    ob = bpy.data.objects.new("VFX_AuraDragon", me)
    ob.data.materials.append(mat_dragon)
    ob.data.materials.append(mat_dragon_bright)
    col_vfx.objects.link(ob)

    # Living slithering WAVE deformation modifier (undulates gracefully as it orbits!)
    wv = ob.modifiers.new("DragonSlither", type="WAVE")
    wv.use_x = True
    wv.use_y = True
    wv.use_normal = False
    wv.height = 0.042
    wv.width = 0.55
    wv.narrowness = 1.4
    wv.speed = 0.12

    # Smooth 360-deg orbit + gentle rhythmic breathing/swimming pitch & bob
    ob.rotation_mode = "XYZ"
    for f in range(1, 122, 6):
        u = 0.0 if f == 121 else (f - 1) / 120.0
        ob.location = (0.0, 0.0, math.sin(2.0 * math.pi * u * 2.0) * 0.042)
        ob.rotation_euler = (
            math.radians(math.sin(2.0 * math.pi * u * 2.0) * 4.5),
            math.radians(math.cos(2.0 * math.pi * u * 2.0) * 4.0),
            math.radians(360.0 * u if f < 121 else 360.0),
        )
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_euler", frame=f)
    set_linear_fcurves(ob)
    return ob


def fractal_lightning_points(p0, p1, levels=5, jitter=0.085, seed=1, curve_bias=None):
    rng = random.Random(seed)
    pts = [Vector(p0), Vector(p1)]
    tang = (pts[1] - pts[0]).normalized()
    up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
    sx = tang.cross(up).normalized()
    sy = sx.cross(tang).normalized()

    amp = jitter
    for lv in range(levels):
        new_pts = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            mid = (a + b) * 0.5
            offset = sx * rng.gauss(0.0, amp * 0.55) + sy * rng.gauss(0.0, amp * 0.55)
            if lv == 0 and curve_bias is not None:
                offset += Vector(curve_bias)
            offset += Vector((0.0, 0.0, rng.uniform(-amp * 0.16, amp * 0.10)))
            new_pts.append(mid + offset)
            new_pts.append(b)
        pts = new_pts
        amp *= 0.56
    return pts


def create_animated_bolt_curve(
    col_vfx, name, pts, r_start, r_end, mat_core, mat_halo,
    strike_start_f, strike_dur=7, hold_dur=8, fade_dur=6, cycle_len=36,
    parent_ob=None
):
    created = []
    layers = [
        (name + "_Core", 1.0, mat_core),
        (name + "_Halo", 2.8, mat_halo),
    ]
    n = len(pts)
    for lname, r_mult, mat in layers:
        cd = bpy.data.curves.new(lname + "_Curve", type="CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = r_start * r_mult
        cd.bevel_resolution = 2
        cd.use_fill_caps = True
        cd.bevel_factor_mapping_start = "SPLINE"
        cd.bevel_factor_mapping_end = "SPLINE"

        sp = cd.splines.new("POLY")
        sp.points.add(n - 1)
        for i, p in enumerate(pts):
            t = i / float(max(1, n - 1))
            rad_factor = (r_end / max(1e-5, r_start)) * t + (1.0 - t)
            rad_factor *= (0.85 + 0.25 * math.sin(i * 1.9))
            sp.points[i].co = (p.x, p.y, p.z, 1.0)
            sp.points[i].radius = max(0.08, rad_factor)

        ob = bpy.data.objects.new(lname, cd)
        ob.data.materials.append(mat)
        if parent_ob is not None:
            ob.parent = parent_ob
        col_vfx.objects.link(ob)

        t0 = strike_start_f
        while t0 <= 121:
            f_pre = max(1, t0 - 1)
            f_hit = t0 + strike_dur
            f_fade_start = f_hit + hold_dur
            f_done = f_fade_start + fade_dur

            cd.bevel_factor_start = 0.0
            cd.bevel_factor_end = 0.0
            cd.keyframe_insert("bevel_factor_start", frame=f_pre)
            cd.keyframe_insert("bevel_factor_end", frame=f_pre)

            cd.bevel_factor_start = 0.0
            cd.bevel_factor_end = 1.0
            cd.keyframe_insert("bevel_factor_start", frame=f_hit)
            cd.keyframe_insert("bevel_factor_end", frame=f_hit)

            cd.bevel_factor_start = 0.0
            cd.bevel_factor_end = 1.0
            cd.keyframe_insert("bevel_factor_start", frame=f_fade_start)
            cd.keyframe_insert("bevel_factor_end", frame=f_fade_start)

            cd.bevel_factor_start = 1.0
            cd.bevel_factor_end = 1.0
            cd.keyframe_insert("bevel_factor_start", frame=f_done)
            cd.keyframe_insert("bevel_factor_end", frame=f_done)

            t0 += cycle_len

        set_linear_fcurves(cd)
        created.append(ob)
    return created


def build_orbiting_dual_spin_magic_circles(col_vfx, mat_ring_tex, mat_core, mat_halo, mat_spark_tex):
    """2 Opposite-Side Magic Circles that:
    1) Spin rapidly on their own local Z-axis (±720 deg / loop), AND
    2) Orbit 360 deg around the pig (counter-orbiting the Aura Dragon via VFX_MagicCircles_OrbitPivot),
    while firing progressive downward-striking fractal lightning bolts!"""
    # Orbit pivot centered on the pig; offset start angle by +207 deg so at hero frame 70
    # (-207 deg rotation over 69/120 loop -> world rotZ = 0 deg!), both circles frame symmetrically
    # on Left & Right flanks in the Hero Beauty render while orbiting 360 deg during playback!
    orbit_pivot = bpy.data.objects.new("VFX_MagicCircles_OrbitPivot", None)
    orbit_pivot.location = (0.0, 0.0, 0.0)
    orbit_pivot.rotation_mode = "XYZ"
    col_vfx.objects.link(orbit_pivot)

    phase_offset_deg = 207.0
    for f in range(1, 122, 6):
        u = 0.0 if f == 121 else (f - 1) / 120.0
        rot_deg = phase_offset_deg - (360.0 * u if f < 121 else 360.0)
        orbit_pivot.location = (0.0, 0.0, math.sin(2.0 * math.pi * u * 2.0) * 0.025)
        orbit_pivot.rotation_euler = (0.0, 0.0, math.radians(rot_deg))
        orbit_pivot.keyframe_insert("location", frame=f)
        orbit_pivot.keyframe_insert("rotation_euler", frame=f)
    set_linear_fcurves(orbit_pivot)

    side_specs = [
        ("VFX_SideCircle_L", Vector(( 0.64, 0.02, 0.88)), (18.0, -34.0, 0.0),  720.0, 501),
        ("VFX_SideCircle_R", Vector((-0.64, 0.02, 0.88)), (18.0,  34.0, 0.0), -720.0, 709),
    ]

    for s_idx, (name, loc, tilt_deg, spin_deg, seed) in enumerate(side_specs):
        sx_sign = 1.0 if loc.x > 0 else -1.0
        root = bpy.data.objects.new(name + "_Root", None)
        root.location = loc
        root.rotation_euler = Euler([math.radians(a) for a in tilt_deg], "XYZ")
        root.parent = orbit_pivot
        col_vfx.objects.link(root)

        # Glowing arcane magic circle disc spinning fast around its own center!
        bm = bmesh.new()
        s = 0.27
        v0 = bm.verts.new((-s, -s, 0))
        v1 = bm.verts.new((s, -s, 0))
        v2 = bm.verts.new((s, s, 0))
        v3 = bm.verts.new((-s, s, 0))
        f = bm.faces.new((v0, v1, v2, v3))
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop[uv_layer].uv = uv
        me = bpy.data.meshes.new(name + "_DiscMesh")
        bm.to_mesh(me); bm.free()
        disc = bpy.data.objects.new(name, me)
        disc.data.materials.append(mat_ring_tex)
        disc.parent = root
        col_vfx.objects.link(disc)

        disc.rotation_mode = "XYZ"
        disc.rotation_euler = (0.0, 0.0, 0.0)
        disc.keyframe_insert("rotation_euler", frame=1)
        disc.rotation_euler = (0.0, 0.0, math.radians(spin_deg))
        disc.keyframe_insert("rotation_euler", frame=121)
        set_linear_fcurves(disc)

        # 3 staggered cascading downward bolts per orbiting magic circle (parented to orbit_pivot!)
        bolt_configs = [
            ("MainA",    Vector((0, 0, 0)), Vector((sx_sign * 0.56, -0.18, 0.015)), 5, 0.095, 0.0052, 0.0010, 63 if s_idx == 0 else 61, 7, 10, 6, (sx_sign * 0.06, -0.06, 0.0), 4),
            ("CascadeB", Vector((0, 0, 0)), Vector((sx_sign * 0.36,  0.22, 0.020)), 5, 0.082, 0.0040, 0.0008, 66 if s_idx == 0 else 65, 8,  8, 6, (sx_sign * -0.07, 0.08, 0.0), 3),
            ("OuterC",   Vector((0, 0, 0)), Vector((sx_sign * 0.86, -0.02, 0.020)), 4, 0.088, 0.0036, 0.0007, 62 if s_idx == 0 else 64, 7,  9, 6, (sx_sign * 0.10, -0.02, 0.0), 2),
        ]

        rng = random.Random(seed)
        for b_idx, (suf, s_off, tgt, lv, jit, r0, r1, f_start, s_dur, h_dur, fd_dur, cbias, n_forks) in enumerate(bolt_configs):
            p_start = loc + s_off
            cycle = 36
            first_f = ((f_start - 1) % cycle) + 1
            pts = fractal_lightning_points(p_start, tgt, levels=lv, jitter=jit, seed=seed + b_idx * 41, curve_bias=cbias)
            create_animated_bolt_curve(
                col_vfx, f"{name}_{suf}", pts, r0, r1, mat_core, mat_halo,
                strike_start_f=first_f, strike_dur=s_dur, hold_dur=h_dur, fade_dur=fd_dur,
                cycle_len=cycle, parent_ob=orbit_pivot
            )

            for fk in range(n_forks):
                frac = rng.uniform(0.18, 0.74)
                idx = int(frac * (len(pts) - 1))
                fp0 = pts[idx]
                f_len = (tgt - p_start).length * rng.uniform(0.22, 0.42)
                f_dir = Vector((
                    sx_sign * rng.uniform(-0.35, 0.75),
                    rng.uniform(-0.55, 0.55),
                    rng.uniform(-1.0, -0.45),
                )).normalized()
                fp1 = fp0 + f_dir * f_len
                if fp1.z < 0.015:
                    fp1.z = 0.015
                f_pts = fractal_lightning_points(fp0, fp1, levels=4, jitter=jit * 0.52, seed=seed + b_idx * 100 + fk * 17)
                fk_start = first_f + max(1, int(round(s_dur * frac)))
                fk_dur = max(3, int(round(s_dur * (1.0 - frac) * 0.85)))
                create_animated_bolt_curve(
                    col_vfx, f"{name}_{suf}_Fork{fk}", f_pts, r0 * 0.52, r1 * 0.55, mat_core, mat_halo,
                    strike_start_f=fk_start, strike_dur=fk_dur, hold_dur=h_dur, fade_dur=fd_dur,
                    cycle_len=cycle, parent_ob=orbit_pivot
                )

        # Portal center discharge flash + Orbiting ground impact flash discs!
        for fl_name, fl_pos, fl_rad, fl_parent in [
            (name + "_PortalFlash", Vector((0, 0, -0.006)), 0.14, root),
            (name + "_GroundImpact", Vector((sx_sign * 0.56, -0.18, 0.008)), 0.17, orbit_pivot),
        ]:
            bm_imp = bmesh.new()
            v0 = bm_imp.verts.new((-fl_rad, -fl_rad, 0))
            v1 = bm_imp.verts.new((fl_rad, -fl_rad, 0))
            v2 = bm_imp.verts.new((fl_rad, fl_rad, 0))
            v3 = bm_imp.verts.new((-fl_rad, fl_rad, 0))
            fi = bm_imp.faces.new((v0, v1, v2, v3))
            uv_i = bm_imp.loops.layers.uv.new("UVMap")
            for loop, uv in zip(fi.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                loop[uv_i].uv = uv
            me_imp = bpy.data.meshes.new(fl_name + "_Mesh")
            bm_imp.to_mesh(me_imp); bm_imp.free()
            imp = bpy.data.objects.new(fl_name, me_imp)
            imp.location = fl_pos
            imp.parent = fl_parent
            imp.data.materials.append(mat_spark_tex)
            col_vfx.objects.link(imp)


def build_rich_lightning_aura_wisps_and_sparks(col_vfx, mat_core, mat_halo, mat_spark_tex):
    rng = random.Random(2026)

    for i in range(10):
        ang = (2.0 * math.pi * i / 10.0) + rng.uniform(-0.18, 0.18)
        r_base = rng.uniform(0.42, 0.68)
        p0 = Vector((r_base * math.cos(ang), r_base * math.sin(ang), 0.012))
        ang2 = ang + rng.uniform(-0.35, 0.35)
        r_top = r_base + rng.uniform(-0.12, 0.10)
        z_top = rng.uniform(0.24, 0.56)
        p1 = Vector((r_top * math.cos(ang2), r_top * math.sin(ang2), z_top))
        pts = fractal_lightning_points(p0, p1, levels=4, jitter=0.048, seed=900 + i * 19)
        f_start = ((62 + (i % 5) - 1) % 30) + 1
        create_animated_bolt_curve(
            col_vfx, f"VFX_GroundArc_{i:02d}", pts, 0.0026, 0.0006, mat_core, mat_halo,
            strike_start_f=f_start, strike_dur=5, hold_dur=10, fade_dur=5, cycle_len=30
        )

    wisp_pairs = [
        (Vector(( 0.34,  0.14, 0.72)), Vector(( 0.54,  0.06, 0.52))),
        (Vector((-0.34,  0.14, 0.72)), Vector((-0.54,  0.06, 0.52))),
        (Vector(( 0.28,  0.22, 0.64)), Vector(( 0.46,  0.28, 0.38))),
        (Vector((-0.28,  0.22, 0.64)), Vector((-0.46,  0.28, 0.38))),
        (Vector(( 0.16, -0.06, 0.90)), Vector(( 0.38,  0.02, 0.84))),
        (Vector((-0.16, -0.06, 0.90)), Vector((-0.38,  0.02, 0.84))),
        (Vector(( 0.38, -0.10, 0.34)), Vector(( 0.56, -0.22, 0.14))),
        (Vector((-0.38, -0.10, 0.34)), Vector((-0.56, -0.22, 0.14))),
    ]
    for i, (pa, pb) in enumerate(wisp_pairs):
        pts = fractal_lightning_points(pa, pb, levels=4, jitter=0.042, seed=1200 + i * 29)
        f_start = ((63 + (i % 4) - 1) % 24) + 1
        create_animated_bolt_curve(
            col_vfx, f"VFX_AuraWisp_{i:02d}", pts, 0.0024, 0.0005, mat_core, mat_halo,
            strike_start_f=f_start, strike_dur=4, hold_dur=9, fade_dur=4, cycle_len=24
        )

    bm_sp = bmesh.new()
    uv_layer = bm_sp.loops.layers.uv.new("UVMap")
    for i in range(46):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.38, 0.86)
        z = rng.uniform(0.06, 1.08)
        pos = Vector((rad * math.cos(ang), rad * math.sin(ang), z))
        if pos.y < -0.15 and abs(pos.x) < 0.26 and 0.38 < pos.z < 0.88:
            pos.x += (0.34 if pos.x >= 0 else -0.34)
        sz = rng.uniform(0.018, 0.044)
        for plane_ang in (0.0, math.pi * 0.5):
            r_vec = Vector((math.cos(plane_ang), math.sin(plane_ang), 0.0)) * sz
            u_vec = Vector((0.0, 0.0, 1.0)) * sz
            v0 = bm_sp.verts.new(pos - r_vec - u_vec)
            v1 = bm_sp.verts.new(pos + r_vec - u_vec)
            v2 = bm_sp.verts.new(pos + r_vec + u_vec)
            v3 = bm_sp.verts.new(pos - r_vec + u_vec)
            f = bm_sp.faces.new((v0, v1, v2, v3))
            for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                loop[uv_layer].uv = uv
    me_sp = bpy.data.meshes.new("VFX_ElectricSparks_Mesh")
    bm_sp.to_mesh(me_sp); bm_sp.free()
    sp_ob = bpy.data.objects.new("VFX_ElectricSparks", me_sp)
    sp_ob.data.materials.append(mat_spark_tex)
    col_vfx.objects.link(sp_ob)
    sp_ob.rotation_mode = "XYZ"
    sp_ob.rotation_euler = (0, 0, 0)
    sp_ob.keyframe_insert("rotation_euler", frame=1)
    sp_ob.rotation_euler = (0, 0, math.radians(180.0))
    sp_ob.keyframe_insert("rotation_euler", frame=121)
    set_linear_fcurves(sp_ob)


def build_clean_ground_rune(col_vfx, mat_ground_tex):
    bm = bmesh.new()
    s = 0.80
    v0 = bm.verts.new((-s, -s, 0.003))
    v1 = bm.verts.new((s, -s, 0.003))
    v2 = bm.verts.new((s, s, 0.003))
    v3 = bm.verts.new((-s, s, 0.003))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv
    me = bpy.data.meshes.new("VFX_GroundRuneCircle_Mesh")
    bm.to_mesh(me); bm.free()
    gc = bpy.data.objects.new("VFX_GroundRuneCircle", me)
    gc.data.materials.append(mat_ground_tex)
    col_vfx.objects.link(gc)
    gc.rotation_mode = "XYZ"
    gc.rotation_euler = (0, 0, 0)
    gc.keyframe_insert("rotation_euler", frame=1)
    gc.rotation_euler = (0, 0, math.radians(-90.0))
    gc.keyframe_insert("rotation_euler", frame=121)
    set_linear_fcurves(gc)
    return gc


def setup_stage_and_bloom(col_stage):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - High Contrast"
    except Exception:
        pass

    world = scene.world or bpy.data.worlds.new("StormGoldWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    w_bg = nt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (0.062, 0.050, 0.036, 1.0)
    w_bg.inputs["Strength"].default_value = 0.85
    nt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=4.5, segments=48)
    me = bpy.data.meshes.new("Stage_Floor_Mesh")
    bm.to_mesh(me); bm.free()
    floor = bpy.data.objects.new("Stage_Floor", me)
    floor.location = (0, 0, -0.002)
    fmat = bpy.data.materials.new("M_Stage_ObsidianFloor")
    bsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.038, 0.045, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    floor.data.materials.append(fmat)
    col_stage.objects.link(floor)

    def add_light(name, ltype, loc, rot_deg, energy, color, size=1.2):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = color
        if ltype == "AREA":
            ld.size = size
        elif ltype == "POINT":
            ld.shadow_soft_size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        col_stage.objects.link(lo)
        return lo

    add_light("Key_StormGold", "AREA", (1.6, -2.0, 2.2), (55, 0, 38), 118.0, (1.0, 0.90, 0.72), size=1.4)
    add_light("Fill_AstralBlue", "AREA", (-1.8, -1.4, 1.3), (68, 0, -52), 52.0, (0.62, 0.76, 1.0), size=1.8)
    add_light("Rim_DragonGold", "AREA", (-0.5, 2.2, 2.0), (125, 0, 12), 145.0, (1.0, 0.78, 0.35), size=1.5)
    add_light("Aura_GroundUp", "POINT", (0.0, 0.0, 0.35), (0, 0, 0), 24.0, (1.0, 0.80, 0.28), size=0.35)

    cam_d = bpy.data.cameras.new("Stage_HeroCamera")
    cam_d.lens = 42
    cam = bpy.data.objects.new("Stage_HeroCamera", cam_d)
    cam.location = (1.74, -2.50, 1.08)
    cam.rotation_euler = (Vector((0.0, 0.02, 0.55)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    col_stage.objects.link(cam)
    scene.camera = cam

    try:
        scene.use_nodes = True
    except Exception:
        pass
    cg = getattr(scene, "compositing_node_group", None)
    if cg is None:
        cg = bpy.data.node_groups.new("AstralBloomComp", "CompositorNodeTree")
        scene.compositing_node_group = cg
    cg.nodes.clear()
    rl = cg.nodes.new("CompositorNodeRLayers")
    rl.location = (-300, 0)
    glare = cg.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    for k, v in [("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.35), ("Strength", 0.36), ("Size", 6)]:
        inp = glare.inputs.get(k)
        if inp is not None:
            try:
                inp.default_value = v
            except Exception:
                pass
    try:
        glare.glare_type = "BLOOM"
    except Exception:
        pass
    comp_out = cg.nodes.new("NodeGroupOutput")
    comp_out.location = (300, 0)
    if not any(it.in_out == "OUTPUT" for it in cg.interface.items_tree):
        cg.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    cg.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cg.links.new(glare.outputs["Image"], comp_out.inputs["Image"])


def run():
    col_vfx = ensure_col("AstralThunderPig_VFX")
    col_stage = ensure_col("AstralThunderPig_Stage")
    clear_col(col_vfx)
    clear_col(col_stage)

    mat_dragon = make_living_dragon_mat("M_VFX_LivingGoldenDragon")
    mat_dragon_bright = make_emissive_mat("M_VFX_DragonBrightCore", (1.0, 0.94, 0.62), strength=5.8, alpha=0.82, fresnel_boost=0.18)
    mat_bolt_core = make_emissive_mat("M_VFX_GoldenLightningCore", (1.0, 0.96, 0.72), strength=7.5, alpha=1.0)
    mat_bolt_halo = make_emissive_mat("M_VFX_GoldenLightningHalo", (1.0, 0.72, 0.14), strength=3.4, alpha=0.22, fresnel_boost=0.0)
    mat_ground_tex = make_tex_emissive_mat("M_VFX_GroundRune", os.path.join(TEX_DIR, "T_SC001_FX_GroundCircle.png"), strength=2.8)
    mat_ring_tex = make_tex_emissive_mat("M_VFX_RuneRing", os.path.join(TEX_DIR, "T_SC001_FX_RuneRing.png"), strength=3.8)
    mat_spark_tex = make_tex_emissive_mat("M_VFX_LightningSpark", os.path.join(TEX_DIR, "T_SC001_FX_LightningSpark.png"), strength=5.0, tint=(1.0, 0.88, 0.45))

    # 1. Living, expressive, undulating Golden Aura Dragon
    dragon_ob = build_living_aura_dragon(col_vfx, mat_dragon, mat_dragon_bright)

    # 2. 2 Opposite-Side Magic Circles that BOTH spin on their own axis AND orbit 360 deg around the pig!
    build_orbiting_dual_spin_magic_circles(col_vfx, mat_ring_tex, mat_bolt_core, mat_bolt_halo, mat_spark_tex)

    # 3. Rich electric aura tendrils, wing/horn crackles, and 3D crossed golden sparks!
    build_rich_lightning_aura_wisps_and_sparks(col_vfx, mat_bolt_core, mat_bolt_halo, mat_spark_tex)

    # 4. Clean flat rotating Ground Rune Circle
    build_clean_ground_rune(col_vfx, mat_ground_tex)

    # 5. Stage lighting, camera, and balanced Bloom
    setup_stage_and_bloom(col_stage)

    # Export updated living AuraDragon GLB for Roblox Studio (without wave modifier baked crooked; static rest mesh)!
    bpy.ops.object.select_all(action="DESELECT")
    dragon_ob.select_set(True)
    bpy.context.view_layer.objects.active = dragon_ob
    old_loc, old_rot = dragon_ob.location.copy(), dragon_ob.rotation_euler.copy()
    wv = dragon_ob.modifiers.get("DragonSlither")
    if wv:
        wv.show_viewport = False
    dragon_ob.location = (0, 0, 0)
    dragon_ob.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    glb_path = os.path.join(OUT_DIR, "SC001_AuraDragon_v4.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_animations=False,
        export_materials="EXPORT",
    )
    if wv:
        wv.show_viewport = True
    dragon_ob.location = old_loc
    dragon_ob.rotation_euler = old_rot

    bpy.context.scene.frame_set(70)
    bpy.context.view_layer.update()
    print(f"Built v4.2 Living Dragon + Dual-Orbit Magic Circles ({len(col_vfx.objects)} VFX objs) + exported {glb_path}")


if __name__ == "__main__":
    run()
