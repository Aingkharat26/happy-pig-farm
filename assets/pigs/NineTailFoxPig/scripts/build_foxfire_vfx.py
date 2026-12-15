"""Build Secret-Tier VFX & Hero Stage for SC002 Nine-Tail Fox Pig (`หมูจิ้งจอกเก้าหาง`) in Blender 5.3,
faithfully matching the VFX Aura Breakdown sheet:
  1. 2 Golden Translucent Spirit Wolves (`VFX_SpiritWolf_1`, `VFX_SpiritWolf_2`) leaping gracefully
     along the celestial halo orbit (faceted geometric low-poly translucent gold + blazing eyes)
  2. 3 Faceted Ruby-Gold Fireball Orbs (`VFX_FoxOrb_1..3`) with fiery crystal core, golden cage ring,
     and swirling golden ember vortex comet tails orbiting clockwise around the pig
  3. Glowing Runic Halo Ring (`VFX_RunicHalo`) behind the imperial crown
  4. 6 Floating Ruby Crystal Shards (`VFX_CrystalShard_1..6`) hovering around the perimeter
  5. Nine-Tail Flame Aura wisps & crimson-gold starburst sparks (`VFX_TailFlames`, `VFX_FoxSparks`)
  6. Clean Glowing Crimson-Gold Runic Ground Circle (`VFX_GroundRuneCircle`)
Exports standalone low-poly Roblox GLB assets:
  - SC002_SpiritWolf.glb
  - SC002_FoxFireOrb.glb
  - SC002_CrystalShard.glb
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

WORK_DIR = r"D:\ModelPigHappyPigFarm\NineTailFoxPig_Secret"
TEX_DIR = os.path.join(WORK_DIR, "textures")
EXP_DIR = os.path.join(WORK_DIR, "exports")


def ensure_col(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def clear_col(col):
    for ob in list(col.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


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
            pw.inputs[1].default_value = 1.4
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


def make_spirit_wolf_mat(name="M_VFX_SpiritWolfGold"):
    """Translucent faceted golden spirit wolf shader (matches Breakdown inset!)."""
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.48
    lw.location = (-360, 120)

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.location = (-120, 200)
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (1.0, 0.52, 0.06, 1.0)
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = (1.0, 0.86, 0.32, 1.0)
    nt.links.new(lw.outputs["Facing"], cr.inputs["Fac"])

    a_calc = nt.nodes.new("ShaderNodeMath")
    a_calc.operation = "MULTIPLY_ADD"
    a_calc.inputs[1].default_value = 0.52
    a_calc.inputs[2].default_value = 0.22
    a_calc.use_clamp = True
    a_calc.location = (120, -40)
    nt.links.new(lw.outputs["Facing"], a_calc.inputs[0])

    s_calc = nt.nodes.new("ShaderNodeMath")
    s_calc.operation = "MULTIPLY_ADD"
    s_calc.inputs[1].default_value = 1.6
    s_calc.inputs[2].default_value = 1.15
    s_calc.location = (120, 140)
    nt.links.new(lw.outputs["Facing"], s_calc.inputs[0])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (180, -220)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (320, 120)
    nt.links.new(cr.outputs["Color"], emit.inputs["Color"])
    nt.links.new(s_calc.outputs["Value"], emit.inputs["Strength"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (480, 0)
    nt.links.new(a_calc.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_tex_emissive_mat(name, png_path, strength=3.2, tint=(1.0, 0.94, 0.72), alpha_scale=1.0):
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


def add_tube(bm, pts, radii, sides=6, cap_ends=True, mat_index=0):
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
        sx = tang.cross(up).normalized()
        sy = sx.cross(tang).normalized()
        ring = []
        for k in range(sides):
            ang = 2.0 * math.pi * k / sides
            ring.append(bm.verts.new(p + (sx * math.cos(ang) + sy * math.sin(ang)) * rad))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(sides):
            kn = (k + 1) % sides
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_index
    if cap_ends and len(rings) >= 2:
        f0 = bm.faces.new(list(reversed(rings[0]))); f0.material_index = mat_index
        f1 = bm.faces.new(rings[-1]); f1.material_index = mat_index


def add_spike(bm, base, tip, r_base=0.015, sides=4, mat_index=0):
    b, t = Vector(base), Vector(tip)
    tang = (t - b).normalized()
    up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
    sx = tang.cross(up).normalized()
    sy = sx.cross(tang).normalized()
    ring = [bm.verts.new(b + (sx * math.cos(2 * math.pi * i / sides) + sy * math.sin(2 * math.pi * i / sides)) * r_base) for i in range(sides)]
    vt = bm.verts.new(t)
    for i in range(sides):
        f = bm.faces.new((ring[i], ring[(i + 1) % sides], vt))
        f.material_index = mat_index
    fb = bm.faces.new(list(reversed(ring)))
    fb.material_index = mat_index


def build_spirit_wolf_parts():
    """Sculpted low-poly geometric Spirit Wolf facing FORWARD (-Y), split into 3 articulated parts
    with exact shoulder/hip origins so BOTH Blender & Roblox gallop the front/hind legs at 60fps!
      - Wolf_Body      : origin (0, 0, 0) — noble wolf head, ears, blazing eyes, arched spine, fluffy tail
      - Wolf_FrontLegs : origin (0, -0.070, 0.012) — shoulder-pivoted outstretched front running legs
      - Wolf_HindLegs  : origin (0,  0.105, -0.012) — hip-pivoted strong hind bounding legs
    """
    # 1. Wolf_Body (facing -Y: tail at +Y, snout at -Y!)
    bm_b = bmesh.new()
    spine_pts = [
        (0.0,  0.135, -0.020),
        (0.0,  0.065,  0.022),
        (0.0, -0.015,  0.032),
        (0.0, -0.080,  0.024),
        (0.0, -0.128,  0.062),
        (0.0, -0.172,  0.072),
        (0.0, -0.222,  0.052),
        (0.0, -0.256,  0.042),
    ]
    spine_r = [0.025, 0.031, 0.035, 0.046, 0.037, 0.035, 0.019, 0.006]
    add_tube(bm_b, spine_pts, spine_r, sides=6, mat_index=0)

    for sx in (-1.0, 1.0):
        # Sharp swept-back sprint fox/wolf ears
        add_spike(bm_b, (sx * 0.022, -0.145, 0.082), (sx * 0.032, -0.120, 0.148), r_base=0.016, sides=4, mat_index=0)
        # Blazing white-gold eyes (slot 1)
        ec = Vector((sx * 0.022, -0.184, 0.070))
        bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=0.008, matrix=Matrix.Translation(ec))
        for f in bm_b.faces[-20:]:
            if (f.calc_center_median() - ec).length < 0.013:
                f.material_index = 1
        # Cheek & neck spirit mane ruffs
        add_spike(bm_b, (sx * 0.030, -0.145, 0.052), (sx * 0.052, -0.095, 0.044), r_base=0.012, sides=4, mat_index=0)
        add_spike(bm_b, (sx * 0.034, -0.085, 0.034), (sx * 0.055, -0.025, 0.028), r_base=0.013, sides=4, mat_index=0)

    # Flowing swept-back spirit tail
    tail_pts = [
        (0.0, 0.135, -0.014),
        (0.0, 0.195,  0.008),
        (0.0, 0.270,  0.034),
        (0.0, 0.335,  0.048),
        (0.0, 0.382,  0.040),
    ]
    tail_r = [0.018, 0.035, 0.040, 0.023, 0.005]
    add_tube(bm_b, tail_pts, tail_r, sides=6, mat_index=0)
    add_spike(bm_b, (0.0, 0.325, 0.046), (0.0, 0.415, 0.056), r_base=0.016, sides=4, mat_index=1)

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces[:])
    bmesh.ops.triangulate(bm_b, faces=bm_b.faces[:])
    me_b = bpy.data.meshes.new("Wolf_Body_Mesh")
    bm_b.to_mesh(me_b); bm_b.free()
    me_b.polygons.foreach_set("use_smooth", [False] * len(me_b.polygons))
    me_b.update()

    # 2. Wolf_FrontLegs (local origin at shoulder (0,0,0), slightly asymmetric left/right stride!)
    bm_fl = bmesh.new()
    for sx, dy in [(-1.0, -0.015), (1.0, 0.015)]:
        add_tube(
            bm_fl,
            [(sx * 0.028, 0.0, 0.0), (sx * 0.032, -0.055 + dy, -0.052), (sx * 0.028, -0.105 + dy, -0.082)],
            [0.017, 0.012, 0.006],
            sides=5,
            mat_index=0,
        )
    bmesh.ops.recalc_face_normals(bm_fl, faces=bm_fl.faces[:])
    bmesh.ops.triangulate(bm_fl, faces=bm_fl.faces[:])
    me_fl = bpy.data.meshes.new("Wolf_FrontLegs_Mesh")
    bm_fl.to_mesh(me_fl); bm_fl.free()
    me_fl.polygons.foreach_set("use_smooth", [False] * len(me_fl.polygons))
    me_fl.update()

    # 3. Wolf_HindLegs (local origin at hip (0,0,0))
    bm_hl = bmesh.new()
    for sx, dy in [(-1.0, 0.015), (1.0, -0.015)]:
        add_tube(
            bm_hl,
            [(sx * 0.028, 0.0, 0.0), (sx * 0.032, 0.058 + dy, -0.048), (sx * 0.026, 0.112 + dy, -0.078)],
            [0.019, 0.012, 0.006],
            sides=5,
            mat_index=0,
        )
    bmesh.ops.recalc_face_normals(bm_hl, faces=bm_hl.faces[:])
    bmesh.ops.triangulate(bm_hl, faces=bm_hl.faces[:])
    me_hl = bpy.data.meshes.new("Wolf_HindLegs_Mesh")
    bm_hl.to_mesh(me_hl); bm_hl.free()
    me_hl.polygons.foreach_set("use_smooth", [False] * len(me_hl.polygons))
    me_hl.update()

    return me_b, me_fl, me_hl


def build_foxfire_orb_mesh(name="SC002_FoxFireOrb_Mesh"):
    """Faceted ruby-crimson crystal fireball core + golden filigree rings (centered at 0,0,0)."""
    bm = bmesh.new()
    # 1. Faceted blazing ruby icosphere core (slot 0)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.068)
    for f in bm.faces:
        f.material_index = 0

    # 2. Twin crossed golden arcane halo rings caging the ruby fireball (slot 1)
    for tilt in [Euler((0, 0, 0)), Euler((math.radians(65), math.radians(35), 0))]:
        rot_m = tilt.to_matrix().to_4x4()
        segs = 18
        r_ring = 0.082
        pts = [rot_m @ Vector((r_ring * math.cos(2 * math.pi * i / segs), r_ring * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs + 1)]
        add_tube(bm, pts, [0.0055] * len(pts), sides=4, cap_ends=False, mat_index=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    me.update()
    return me


def build_crystal_shard_mesh(name="SC002_CrystalShard_Mesh"):
    """Faceted hovering ruby crystal shard (elongated double-ended hexagonal prism)."""
    bm = bmesh.new()
    sides = 6
    r_mid = 0.032
    v_top = bm.verts.new((0, 0, 0.088))
    v_bot = bm.verts.new((0, 0, -0.072))
    ring_u = [bm.verts.new((r_mid * 0.9 * math.cos(2 * math.pi * i / sides), r_mid * 0.9 * math.sin(2 * math.pi * i / sides), 0.025)) for i in range(sides)]
    ring_l = [bm.verts.new((r_mid * math.cos(2 * math.pi * i / sides), r_mid * math.sin(2 * math.pi * i / sides), -0.020)) for i in range(sides)]
    for i in range(sides):
        ni = (i + 1) % sides
        bm.faces.new((ring_u[i], ring_u[ni], v_top))
        bm.faces.new((ring_l[i], ring_l[ni], ring_u[ni], ring_u[i]))
        bm.faces.new((ring_l[ni], ring_l[i], v_bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    me.update()
    return me


def export_glb(ob, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    old_loc, old_rot, old_par = ob.location.copy(), ob.rotation_euler.copy(), ob.parent
    ob.parent = None
    ob.location = (0, 0, 0)
    ob.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_animations=False,
        export_materials="EXPORT",
    )
    ob.parent = old_par
    ob.location = old_loc
    ob.rotation_euler = old_rot
    print(f"Exported {filepath} ({os.path.getsize(filepath):,} bytes)")


def add_soft_flame_cluster(col_vfx, name, center_pos, scale_f, mat_flame_tex, parent_ob, count=4):
    """Beautiful soft glowing crimson-gold spirit flame plumes around an orb or spirit wolf (NO stiff sticks!)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    rng = random.Random(hash(name) & 0xFFFF)
    for i in range(count):
        ang = (2.0 * math.pi * i / count) + rng.uniform(-0.3, 0.3)
        r_off = rng.uniform(0.0, 0.045) * scale_f
        pos = Vector(center_pos) + Vector((r_off * math.cos(ang), r_off * math.sin(ang), rng.uniform(-0.02, 0.05) * scale_f))
        w = rng.uniform(0.085, 0.135) * scale_f
        h = rng.uniform(0.115, 0.185) * scale_f
        for p_ang in (ang, ang + math.pi * 0.5):
            rv = Vector((math.cos(p_ang), math.sin(p_ang), 0.0)) * w
            uv_v = Vector((0.0, 0.0, 1.0)) * h
            f = bm.faces.new((
                bm.verts.new(pos - rv - uv_v * 0.45),
                bm.verts.new(pos + rv - uv_v * 0.45),
                bm.verts.new(pos + rv + uv_v * 0.95),
                bm.verts.new(pos - rv + uv_v * 0.95),
            ))
            for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                lp[uv_l].uv = uv
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat_flame_tex)
    ob.parent = parent_ob
    col_vfx.objects.link(ob)
    return ob


def setup_stage_and_bloom(col_stage):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - High Contrast"
    except Exception:
        pass

    world = scene.world or bpy.data.worlds.new("KitsuneCrimsonWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    w_bg = nt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (0.055, 0.032, 0.030, 1.0)
    w_bg.inputs["Strength"].default_value = 0.85
    nt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=4.8, segments=48)
    me = bpy.data.meshes.new("Stage_Floor_Mesh")
    bm.to_mesh(me); bm.free()
    floor = bpy.data.objects.new("Stage_Floor", me)
    floor.location = (0, 0, -0.002)
    fmat = bpy.data.materials.new("M_Stage_ObsidianKitsune")
    bsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.042, 0.032, 0.036, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.50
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

    add_light("Key_ImperialGold", "AREA", (1.6, -2.2, 2.2), (55, 0, 36), 125.0, (1.0, 0.92, 0.80), size=1.5)
    add_light("Fill_CrimsonFire", "AREA", (-1.8, -1.5, 1.4), (66, 0, -50), 58.0, (1.0, 0.52, 0.38), size=1.8)
    add_light("Rim_GoldenHalo", "AREA", (-0.3, 2.3, 2.2), (125, 0, 8), 155.0, (1.0, 0.78, 0.36), size=1.6)
    add_light("Aura_GroundEmber", "POINT", (0.0, 0.0, 0.35), (0, 0, 0), 26.0, (1.0, 0.45, 0.16), size=0.35)

    cam_d = bpy.data.cameras.new("Stage_HeroCamera")
    cam_d.lens = 42
    cam = bpy.data.objects.new("Stage_HeroCamera", cam_d)
    cam.location = (1.35, -2.55, 1.12)
    cam.rotation_euler = (Vector((0.0, 0.02, 0.62)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    col_stage.objects.link(cam)
    scene.camera = cam

    try:
        scene.use_nodes = True
    except Exception:
        pass
    cg = getattr(scene, "compositing_node_group", None)
    if cg is None:
        cg = bpy.data.node_groups.new("FoxFireBloomComp", "CompositorNodeTree")
        scene.compositing_node_group = cg
    cg.nodes.clear()
    rl = cg.nodes.new("CompositorNodeRLayers")
    rl.location = (-300, 0)
    glare = cg.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    for k, v in [("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.35), ("Strength", 0.35), ("Size", 6)]:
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


def make_silky_ribbon_mat(name="M_VFX_SilkyFlameRibbon"):
    """Silky, feathered, softly fading rising spirit-flame ribbon shader (zero hard polygon edges!)."""
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)

    uv = nt.nodes.new("ShaderNodeTexCoord")
    uv.location = (-860, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-660, 0)
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # Horizontal soft feather: sin(pi * u) approximated cleanly by 1 - |2u - 1|, powered by 1.7
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY_ADD"; m2.inputs[1].default_value = 2.0; m2.inputs[2].default_value = -1.0; m2.location = (-440, 220)
    nt.links.new(sep.outputs["X"], m2.inputs[0])
    mabs = nt.nodes.new("ShaderNodeMath"); mabs.operation = "ABSOLUTE"; mabs.location = (-260, 220)
    nt.links.new(m2.outputs["Value"], mabs.inputs[0])
    minv = nt.nodes.new("ShaderNodeMath"); minv.operation = "SUBTRACT"; minv.inputs[0].default_value = 1.0; minv.use_clamp = True; minv.location = (-80, 220)
    nt.links.new(mabs.outputs["Value"], minv.inputs[1])
    mpow_u = nt.nodes.new("ShaderNodeMath"); mpow_u.operation = "POWER"; mpow_u.inputs[1].default_value = 1.65; mpow_u.location = (100, 220)
    nt.links.new(minv.outputs["Value"], mpow_u.inputs[0])

    # Vertical silky fade along V (0 at ground -> bright mid -> silky wispy 0 at tip!)
    cr_v = nt.nodes.new("ShaderNodeValToRGB")
    cr_v.location = (-260, -60)
    cr_v.color_ramp.interpolation = "B_SPLINE"
    e0 = cr_v.color_ramp.elements[0]; e0.position = 0.00; e0.color = (0.0, 0.0, 0.0, 1.0)
    e1 = cr_v.color_ramp.elements[1]; e1.position = 0.22; e1.color = (0.85, 0.85, 0.85, 1.0)
    e2 = cr_v.color_ramp.elements.new(0.62); e2.color = (0.58, 0.58, 0.58, 1.0)
    e3 = cr_v.color_ramp.elements.new(1.00); e3.color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Y"], cr_v.inputs["Fac"])

    # Scrolling flame turbulence along V
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-660, -280)
    mapping.inputs["Scale"].default_value = (2.8, 3.6, 1.0)
    nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])
    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert("default_value", frame=1)
    mapping.inputs["Location"].default_value = (0.0, -3.2, 0.0)
    mapping.inputs["Location"].keyframe_insert("default_value", frame=151)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, -280)
    noise.inputs["Scale"].default_value = 2.6
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    n_map = nt.nodes.new("ShaderNodeMath"); n_map.operation = "MULTIPLY_ADD"; n_map.inputs[1].default_value = 0.65; n_map.inputs[2].default_value = 0.45; n_map.use_clamp = True; n_map.location = (-200, -280)
    nt.links.new(noise.outputs["Fac"], n_map.inputs[0])

    # Combine alpha = u_feather * v_fade * noise_flicker * 0.72
    m_uv = nt.nodes.new("ShaderNodeMath"); m_uv.operation = "MULTIPLY"; m_uv.location = (280, 100)
    nt.links.new(mpow_u.outputs["Value"], m_uv.inputs[0])
    nt.links.new(cr_v.outputs["Color"], m_uv.inputs[1])
    m_all = nt.nodes.new("ShaderNodeMath"); m_all.operation = "MULTIPLY"; m_all.use_clamp = True; m_all.location = (450, 100)
    nt.links.new(m_uv.outputs["Value"], m_all.inputs[0])
    nt.links.new(n_map.outputs["Value"], m_all.inputs[1])

    # Color ramp: molten gold-amber base -> blazing crimson-orange -> ghostly ruby tip
    cr_col = nt.nodes.new("ShaderNodeValToRGB")
    cr_col.location = (100, -180)
    c0 = cr_col.color_ramp.elements[0]; c0.position = 0.05; c0.color = (1.0, 0.76, 0.18, 1.0)
    c1 = cr_col.color_ramp.elements[1]; c1.position = 0.48; c1.color = (1.0, 0.28, 0.04, 1.0)
    c2 = cr_col.color_ramp.elements.new(0.88); c2.color = (0.92, 0.04, 0.02, 1.0)
    nt.links.new(sep.outputs["Y"], cr_col.inputs["Fac"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent"); trans.location = (450, -140)
    emit = nt.nodes.new("ShaderNodeEmission"); emit.location = (450, -280)
    emit.inputs["Strength"].default_value = 3.4
    nt.links.new(cr_col.outputs["Color"], emit.inputs["Color"])

    mix = nt.nodes.new("ShaderNodeMixShader"); mix.location = (710, 0)
    nt.links.new(m_all.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_orb_aura_shell_mat(name="M_VFX_FoxOrbAuraShell"):
    """Translucent glowing fiery aura haze wrapping each floating Fox-Fire Orb."""
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (620, 0)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.52; lw.location = (-340, 120)
    # Bright glowing rim + soft misty core
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; inv.location = (-160, 200)
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.8; pw.location = (20, 200)
    nt.links.new(inv.outputs["Value"], pw.inputs[0])
    sc = nt.nodes.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = 0.58; sc.use_clamp = True; sc.location = (200, 200)
    nt.links.new(pw.outputs["Value"], sc.inputs[0])

    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.location = (-80, -40)
    cr.color_ramp.elements[0].position = 0.15; cr.color_ramp.elements[0].color = (1.0, 0.58, 0.12, 1.0)
    cr.color_ramp.elements[1].position = 0.85; cr.color_ramp.elements[1].color = (1.0, 0.14, 0.02, 1.0)
    nt.links.new(lw.outputs["Facing"], cr.inputs["Fac"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent"); trans.location = (220, -180)
    emit = nt.nodes.new("ShaderNodeEmission"); emit.location = (220, -20); emit.inputs["Strength"].default_value = 3.2
    nt.links.new(cr.outputs["Color"], emit.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader"); mix.location = (430, 0)
    nt.links.new(sc.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def run():
    col_vfx = ensure_col("NineTailFoxPig_VFX")
    col_stage = ensure_col("NineTailFoxPig_Stage")
    clear_col(col_vfx)
    clear_col(col_stage)

    # Deep molten ruby-crimson materials (stays saturated fiery ruby under AgX instead of washing out to pink!)
    mat_wolf_body = make_spirit_wolf_mat("M_VFX_SpiritWolfGold")
    mat_wolf_core = make_emissive_mat("M_VFX_SpiritWolfCore", (1.0, 0.92, 0.56), strength=4.2, alpha=0.92)
    mat_orb_ruby = make_emissive_mat("M_VFX_FoxFireRubyCore", (0.98, 0.04, 0.01), strength=2.9, alpha=0.96)
    mat_orb_gold = make_emissive_mat("M_VFX_FoxFireGoldRim", (1.0, 0.72, 0.14), strength=3.4, alpha=1.0)
    mat_trail = make_emissive_mat("M_VFX_FoxFireTrail", (1.0, 0.36, 0.04), strength=2.6, alpha=0.30, fresnel_boost=0.35)
    mat_shard = make_emissive_mat("M_VFX_RubyCrystalShard", (0.92, 0.02, 0.04), strength=1.8, alpha=0.76, fresnel_boost=0.24)

    mat_ground_tex = make_tex_emissive_mat("M_VFX_FoxGroundRune", os.path.join(TEX_DIR, "T_SC002_FX_GroundRune.png"), strength=2.6)
    mat_halo_tex = make_tex_emissive_mat("M_VFX_FoxRunicHalo", os.path.join(TEX_DIR, "T_SC002_FX_RunicHalo.png"), strength=3.0)
    mat_spark_tex = make_tex_emissive_mat("M_VFX_FoxSpark", os.path.join(TEX_DIR, "T_SC002_FX_FoxFireSpark.png"), strength=4.2, tint=(1.0, 0.72, 0.28))
    mat_flame_soft = make_tex_emissive_mat("M_VFX_FoxFlameSoft", os.path.join(TEX_DIR, "T_SC002_FX_FlameWisp.png"), strength=3.6, tint=(1.0, 0.46, 0.14), alpha_scale=0.82)
    mat_flame_tex = make_emissive_mat("M_VFX_FoxFlame", (1.0, 0.18, 0.02), strength=3.0, alpha=0.26, fresnel_boost=0.45)
    mat_silky_ribbon = make_silky_ribbon_mat("M_VFX_SilkyFlameRibbon")
    mat_orb_aura = make_orb_aura_shell_mat("M_VFX_FoxOrbAuraShell")
    rig = bpy.data.objects.get("NineTailFoxPig_Rig")

    # 1. Clean Glowing Crimson-Gold Runic Ground Circle
    bm_g = bmesh.new()
    s = 0.84
    fg = bm_g.faces.new((bm_g.verts.new((-s, -s, 0.004)), bm_g.verts.new((s, -s, 0.004)), bm_g.verts.new((s, s, 0.004)), bm_g.verts.new((-s, s, 0.004))))
    uv_g = bm_g.loops.layers.uv.new("UVMap")
    for lp, uv in zip(fg.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_g].uv = uv
    me_g = bpy.data.meshes.new("VFX_GroundRuneCircle_Mesh")
    bm_g.to_mesh(me_g); bm_g.free()
    gc = bpy.data.objects.new("VFX_GroundRuneCircle", me_g)
    gc.data.materials.append(mat_ground_tex)
    col_vfx.objects.link(gc)
    gc.rotation_mode = "XYZ"
    gc.rotation_euler = (0, 0, 0); gc.keyframe_insert("rotation_euler", frame=1)
    gc.rotation_euler = (0, 0, math.radians(-120.0)); gc.keyframe_insert("rotation_euler", frame=151)
    set_linear_fcurves(gc)

    # 2. Glowing Runic Halo Ring CONCENTRICALLY locked right behind the sculpted Golden Halo Crown!
    # Measured exact crown circle in Rest pose: center = (0.0, -0.1145, 0.6463), outer radius = 0.260.
    # Place flush behind crown at (0.0, -0.092, 0.6463) with sh = 0.345 so the golden rune ring frames the crown cleanly!
    bm_h = bmesh.new()
    sh = 0.345
    fh = bm_h.faces.new((bm_h.verts.new((-sh, 0, -sh)), bm_h.verts.new((sh, 0, -sh)), bm_h.verts.new((sh, 0, sh)), bm_h.verts.new((-sh, 0, sh))))
    uv_h = bm_h.loops.layers.uv.new("UVMap")
    for lp, uv in zip(fh.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_h].uv = uv
    me_h = bpy.data.meshes.new("VFX_RunicHalo_Mesh")
    bm_h.to_mesh(me_h); bm_h.free()
    halo_pivot = bpy.data.objects.new("VFX_RunicHalo_CrownPivot", None)
    col_vfx.objects.link(halo_pivot)
    if rig is not None and rig.data.bones.get("Head"):
        old_pose_h = rig.data.pose_position
        rig.data.pose_position = "REST"
        bpy.context.view_layer.update()
        halo_pivot.parent = rig
        halo_pivot.parent_type = "BONE"
        halo_pivot.parent_bone = "Head"
        bpy.context.view_layer.update()
        halo_pivot.matrix_world = Matrix.Translation((0.0, -0.092, 0.6463))
        bpy.context.view_layer.update()
        rig.data.pose_position = old_pose_h
    else:
        halo_pivot.location = (0.0, -0.092, 0.6463)

    halo = bpy.data.objects.new("VFX_RunicHalo", me_h)
    halo.parent = halo_pivot
    halo.location = (0.0, 0.0, 0.0)
    halo.data.materials.append(mat_halo_tex)
    col_vfx.objects.link(halo)
    halo.rotation_mode = "XYZ"
    halo.rotation_euler = (0, 0, 0); halo.keyframe_insert("rotation_euler", frame=1)
    halo.rotation_euler = (0, math.radians(360.0), 0); halo.keyframe_insert("rotation_euler", frame=151)
    set_linear_fcurves(halo)

    # 3. 2 Golden Translucent Spirit Wolves RUNNING FORWARD (-Y) ALTERNATING LEFT & RIGHT with animated galloping legs!
    me_wb, me_wfl, me_whl = build_spirit_wolf_parts()
    for m_pair in [me_wb, me_wfl, me_whl]:
        m_pair.materials.clear()
        m_pair.materials.append(mat_wolf_body)
        if m_pair is me_wb:
            m_pair.materials.append(mat_wolf_core)

    # Export clean 3-part articulated Spirit Wolf GLB (Wolf_Body + Wolf_FrontLegs + Wolf_HindLegs at exact rest offsets!)
    tmp_b = bpy.data.objects.new("Wolf_Body", me_wb)
    tmp_fl = bpy.data.objects.new("Wolf_FrontLegs", me_wfl)
    tmp_hl = bpy.data.objects.new("Wolf_HindLegs", me_whl)
    tmp_b.location = (0.0, 0.0, 0.0)
    tmp_fl.location = (0.0, -0.070, 0.012)
    tmp_hl.location = (0.0,  0.105, -0.012)
    for t_ob in (tmp_b, tmp_fl, tmp_hl):
        col_vfx.objects.link(t_ob)
    bpy.ops.object.select_all(action="DESELECT")
    for t_ob in (tmp_b, tmp_fl, tmp_hl):
        t_ob.select_set(True)
    bpy.context.view_layer.objects.active = tmp_b
    wolf_glb = os.path.join(EXP_DIR, "SC002_SpiritWolf.glb")
    bpy.ops.export_scene.gltf(
        filepath=wolf_glb,
        export_format="GLB",
        use_selection=True,
        export_animations=False,
        export_materials="EXPORT",
    )
    print(f"Exported articulated 3-part Spirit Wolf GLB -> {wolf_glb} ({os.path.getsize(wolf_glb):,} bytes)")
    for t_ob in (tmp_b, tmp_fl, tmp_hl):
        bpy.data.objects.remove(t_ob, do_unlink=True)

    # 3. 2 Golden Translucent Spirit Wolves GALLOPING IN A 360-DEG CIRCLE AROUND THE PIG (facing tangentially!)
    wolf_orbit = bpy.data.objects.new("VFX_SpiritWolves_OrbitPivot", None)
    wolf_orbit.location = (0.0, 0.0, 0.0)
    wolf_orbit.rotation_mode = "XYZ"
    col_vfx.objects.link(wolf_orbit)
    # Phase so at frame 60 (u=59/150 -> ~141.6 deg), Wolf 1 is sweeping upper-left and Wolf 2 mid-right!
    phase_wo = -141.6
    for f in range(1, 152, 5):
        u = 0.0 if f == 151 else (f - 1) / 150.0
        wolf_orbit.rotation_euler = (0.0, 0.0, math.radians(phase_wo + (360.0 * u if f < 151 else 360.0)))
        wolf_orbit.keyframe_insert("rotation_euler", frame=f)
    set_linear_fcurves(wolf_orbit)

    # Wolf faces -Y locally! On a CCW (+Z) circular orbit:
    # At X = -R, Y = 0: tangent direction is -Y (rotZ = 0 deg -> nose faces straight along circle!)
    # At X = +R, Y = 0: tangent direction is +Y (rotZ = 180 deg -> nose faces straight along circle!)
    wolf_circle_specs = [
        ("VFX_SpiritWolf_1", -0.74, 0.0, 0.90,   0.0, 0.0),
        ("VFX_SpiritWolf_2",  0.74, 0.0, 0.62, 180.0, math.pi),
    ]
    for wname, wx, wy, wz, yaw_deg, ph in wolf_circle_specs:
        wb = bpy.data.objects.new(wname + "_Body", me_wb)
        wfl = bpy.data.objects.new(wname + "_FrontLegs", me_wfl)
        whl = bpy.data.objects.new(wname + "_HindLegs", me_whl)
        wb.parent = wolf_orbit
        wfl.parent = wb
        whl.parent = wb
        wfl.location = (0.0, -0.070, 0.012)
        whl.location = (0.0,  0.105, -0.012)
        for o in (wb, wfl, whl):
            o.rotation_mode = "XYZ"
            col_vfx.objects.link(o)

        # Clean golden translucent Spirit Wolf (no flame billboards attached to wolf)

        # Vigorous bounding gallop cycle (5 strides per 360-deg circle, alternating 180 deg!)
        for f in range(1, 152, 5):
            u = 0.0 if f == 151 else (f - 1) / 150.0
            cy = 2.0 * math.pi * u * 5.0 + ph
            bound_z = wz + 0.095 * math.cos(cy)
            pitch_x = math.radians(-16.0 * math.sin(cy))
            bank_y = math.radians(14.0)  # lean gracefully inward into the turn!
            wb.location = (wx, wy, bound_z)
            wb.rotation_euler = (pitch_x, bank_y, math.radians(yaw_deg))
            wb.keyframe_insert("location", frame=f)
            wb.keyframe_insert("rotation_euler", frame=f)

            wfl.rotation_euler = (math.radians(40.0 * math.sin(cy + 0.5)), 0.0, 0.0)
            whl.rotation_euler = (math.radians(-44.0 * math.sin(cy - 0.3)), 0.0, 0.0)
            wfl.keyframe_insert("rotation_euler", frame=f)
            whl.keyframe_insert("rotation_euler", frame=f)
        for o in (wb, wfl, whl):
            set_linear_fcurves(o)

    # 4. 3 Faceted Ruby-Gold Fireball Orbs (3 Fox-Fires!) with ORGANIC INDEPENDENT LIVING AURA FLOATING MOTION!
    # Each orb glides along its own graceful, undulating, tilted 3D mystical orbit with breathing aura shell,
    # velocity-leaning swaying fire wisps, and orbiting mini embers (ZERO stiff merry-go-round feel!).
    orb_me = build_foxfire_orb_mesh("SC002_FoxFireOrb_Mesh")
    orb_me.materials.clear()
    orb_me.materials.append(mat_orb_ruby)
    orb_me.materials.append(mat_orb_gold)

    # Shared soft translucent aura shell sphere mesh for living glow around each orb
    bm_sh = bmesh.new()
    bmesh.ops.create_icosphere(bm_sh, subdivisions=2, radius=0.118)
    me_aura_shell = bpy.data.meshes.new("VFX_FoxOrb_AuraShell_Mesh")
    bm_sh.to_mesh(me_aura_shell); bm_sh.free()
    me_aura_shell.polygons.foreach_set("use_smooth", [True] * len(me_aura_shell.polygons))
    me_aura_shell.materials.append(mat_orb_aura)

    # Calibrated so at frame 60 (u = 59/150 = 0.3933) the 3 orbs frame the hero gracefully:
    # Orb 1: upper-right, Orb 2: lower-right, Orb 3: mid-left — while weaving independently across frames 1..151!
    u60 = 59.0 / 150.0
    # Spec: (name, rx, ry, base_z, target_ang_at_f60_deg, orbit_turns, z_amp1, z_freq1, z_amp2, rad_breath, tilt_x_deg, tilt_y_deg, phase_off)
    orb_flow_specs = [
        ("VFX_FoxOrb_1", 0.62, 0.50, 0.86,   -10.0, -1.0, 0.14, 2.0, 0.05, 0.13,  16.0, -10.0, 0.0),
        ("VFX_FoxOrb_2", 0.64, 0.54, 0.42,   -28.0, -1.0, 0.13, 3.0, 0.04, 0.11, -18.0,  14.0, 2.1),
        ("VFX_FoxOrb_3", 0.66, 0.52, 0.66,  -168.0, -1.0, 0.15, 2.0, 0.05, 0.12,  12.0,  16.0, 4.2),
    ]

    def eval_orb_pos(spec, u):
        _, rx, ry, bz, ang60_deg, turns, za1, zf1, za2, rb, tx, ty, ph = spec
        ang0 = math.radians(ang60_deg) - (2.0 * math.pi * turns * u60)
        ang = ang0 + 2.0 * math.pi * turns * u
        # Gentle tangential speed undulation + smooth radial breathing
        ang_w = ang + 0.18 * math.sin(2.0 * math.pi * 2.0 * u + ph)
        breath = 1.0 + rb * math.sin(2.0 * math.pi * 3.0 * u + ph)
        lx = rx * breath * math.cos(ang_w)
        ly = ry * breath * math.sin(ang_w)
        lz = za1 * math.sin(2.0 * math.pi * zf1 * u + ph) + za2 * math.cos(2.0 * math.pi * 4.0 * u - ph)
        rot_tilt = Euler((math.radians(tx), math.radians(ty), 0.0), "XYZ").to_matrix()
        p = rot_tilt @ Vector((lx, ly, lz))
        p.z += bz
        return p

    exported_orb = False
    for idx_o, spec in enumerate(orb_flow_specs):
        oname = spec[0]
        ph = spec[12]
        mover = bpy.data.objects.new(oname + "_Mover", None)
        mover.rotation_mode = "XYZ"
        col_vfx.objects.link(mover)

        # Core faceted ruby-gold orb (spinning & gently breathing!)
        oob = bpy.data.objects.new(oname, orb_me)
        oob.parent = mover
        oob.location = (0, 0, 0)
        oob.rotation_mode = "XYZ"
        col_vfx.objects.link(oob)

        # Translucent living fire-aura shell pulsing smoothly around the orb
        shell = bpy.data.objects.new(oname + "_AuraShell", me_aura_shell)
        shell.parent = mover
        shell.location = (0, 0, 0)
        col_vfx.objects.link(shell)

        # Swaying layered spirit flames leaning gently opposite the orb's drift velocity!
        fl_ob = add_soft_flame_cluster(col_vfx, oname + "_Flames", (0.0, 0.0, 0.015), 1.18, mat_flame_soft, mover, count=4)
        fl_ob.rotation_mode = "XYZ"

        # 5 mini sparkling aura embers dancing around this orb
        bm_me = bmesh.new()
        uv_me = bm_me.loops.layers.uv.new("UVMap")
        rng_o = random.Random(900 + idx_o * 37)
        for k_e in range(5):
            ea = 2.0 * math.pi * k_e / 5.0 + rng_o.uniform(-0.2, 0.2)
            er = rng_o.uniform(0.11, 0.18)
            ez = rng_o.uniform(-0.07, 0.10)
            ep = Vector((er * math.cos(ea), er * math.sin(ea), ez))
            es = rng_o.uniform(0.014, 0.028)
            for p_a in (0.0, math.pi * 0.5):
                rv = Vector((math.cos(p_a), math.sin(p_a), 0.0)) * es
                uv_v = Vector((0.0, 0.0, 1.0)) * es
                f = bm_me.faces.new((
                    bm_me.verts.new(ep - rv - uv_v), bm_me.verts.new(ep + rv - uv_v),
                    bm_me.verts.new(ep + rv + uv_v), bm_me.verts.new(ep - rv + uv_v),
                ))
                for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                    lp[uv_me].uv = uv
        me_oe = bpy.data.meshes.new(oname + "_Embers_Mesh")
        bm_me.to_mesh(me_oe); bm_me.free()
        oe_ob = bpy.data.objects.new(oname + "_Embers", me_oe)
        oe_ob.data.materials.append(mat_spark_tex)
        oe_ob.parent = mover
        oe_ob.rotation_mode = "XYZ"
        col_vfx.objects.link(oe_ob)

        # Keyframe smooth independent 3D floating orbit + velocity-lagging swaying fire aura (frames 1..151 seamless!)
        for f in range(1, 152, 5):
            u = 0.0 if f == 151 else (f - 1) / 150.0
            p_now = eval_orb_pos(spec, u)
            p_prev = eval_orb_pos(spec, (u - 0.01) % 1.0)
            vel = p_now - p_prev
            mover.location = p_now
            mover.keyframe_insert("location", frame=f)

            # Orb spins smoothly & pulses gently with spirit energy
            pulse = 1.0 + 0.08 * math.sin(2.0 * math.pi * 4.0 * u + ph)
            oob.scale = (pulse, pulse, pulse)
            oob.rotation_euler = (math.radians(360.0 * u), math.radians(720.0 * u), math.radians(180.0 * u))
            oob.keyframe_insert("scale", frame=f)
            oob.keyframe_insert("rotation_euler", frame=f)

            # Aura shell breathes softly out of phase
            sh_s = 1.06 + 0.16 * math.sin(2.0 * math.pi * 3.0 * u + ph + 1.1)
            shell.scale = (sh_s, sh_s, sh_s)
            shell.keyframe_insert("scale", frame=f)

            # Flame crown leans softly behind velocity vector + flickers vertically!
            lean_x = max(-0.42, min(0.42, -vel.y * 8.5)) + 0.09 * math.sin(2.0 * math.pi * 6.0 * u + ph)
            lean_y = max(-0.42, min(0.42,  vel.x * 8.5)) + 0.09 * math.cos(2.0 * math.pi * 5.0 * u + ph)
            fl_ob.rotation_euler = (lean_x, lean_y, math.radians(360.0 * u * (1 if idx_o % 2 == 0 else -1)))
            fl_w = 0.94 + 0.14 * math.sin(2.0 * math.pi * 5.0 * u + ph)
            fl_h = 0.96 + 0.22 * math.cos(2.0 * math.pi * 6.0 * u + ph)
            fl_ob.scale = (fl_w, fl_w, fl_h)
            fl_ob.keyframe_insert("rotation_euler", frame=f)
            fl_ob.keyframe_insert("scale", frame=f)

            # Mini aura embers swirl gently around the orb
            oe_ob.rotation_euler = (math.radians(25.0 * math.sin(2.0 * math.pi * 2.0 * u + ph)), 0.0, math.radians(-360.0 * 2.0 * u))
            oe_ob.keyframe_insert("rotation_euler", frame=f)

        for anim_o in (mover, oob, shell, fl_ob, oe_ob):
            set_linear_fcurves(anim_o)

        if not exported_orb:
            export_glb(oob, os.path.join(EXP_DIR, "SC002_FoxFireOrb.glb"))
            exported_orb = True

    # 5. 6 Floating Ruby Crystal Shards hovering gracefully around the lower perimeter!
    shard_me = build_crystal_shard_mesh("SC002_CrystalShard_Mesh")
    exported_shard = False
    for i in range(6):
        ang = math.radians(i * 60.0 + 25.0)
        rad = 0.72 + 0.08 * (i % 2)
        z0 = 0.18 + 0.14 * (i % 3)
        sob = bpy.data.objects.new(f"VFX_CrystalShard_{i+1}", shard_me)
        sob.data.materials.clear()
        sob.data.materials.append(mat_shard)
        sob.scale = (1.1, 1.1, 1.2) if i % 2 == 0 else (0.78, 0.78, 0.9)
        sob.location = (rad * math.cos(ang), rad * math.sin(ang), z0)
        sob.rotation_euler = (math.radians(12 * (1 if i % 2 == 0 else -1)), math.radians(10), ang)
        col_vfx.objects.link(sob)
        for f in range(1, 152, 15):
            u = 0.0 if f == 151 else (f - 1) / 150.0
            sob.location = (rad * math.cos(ang), rad * math.sin(ang), z0 + math.sin(2.0 * math.pi * u * 2.0 + i) * 0.045)
            sob.keyframe_insert("location", frame=f)
        set_linear_fcurves(sob)
        if not exported_shard:
            export_glb(sob, os.path.join(EXP_DIR, "SC002_CrystalShard.glb"))
            exported_shard = True

    # 6. RICH BLAZING FIRE AURA: 74 Swirling Crimson-Gold Fire Sparks + 12 Spiraling Ground-to-Air Flame Vortex Tongues!
    rng = random.Random(202602)
    bm_sp = bmesh.new()
    uv_sp = bm_sp.loops.layers.uv.new("UVMap")
    for i in range(74):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.42, 0.98)
        z = rng.uniform(0.06, 1.24)
        pos = Vector((rad * math.cos(ang), rad * math.sin(ang), z))
        if pos.y < -0.15 and abs(pos.x) < 0.28 and 0.32 < pos.z < 0.94:
            pos.x += (0.38 if pos.x >= 0 else -0.38)
        sz = rng.uniform(0.018, 0.048)
        for p_ang in (0.0, math.pi * 0.5):
            rv = Vector((math.cos(p_ang), math.sin(p_ang), 0.0)) * sz
            uv_v = Vector((0.0, 0.0, 1.0)) * sz
            f = bm_sp.faces.new((
                bm_sp.verts.new(pos - rv - uv_v), bm_sp.verts.new(pos + rv - uv_v),
                bm_sp.verts.new(pos + rv + uv_v), bm_sp.verts.new(pos - rv + uv_v),
            ))
            for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                lp[uv_sp].uv = uv
    me_sp = bpy.data.meshes.new("VFX_FoxSparks_Mesh")
    bm_sp.to_mesh(me_sp); bm_sp.free()
    sp_ob = bpy.data.objects.new("VFX_FoxSparks", me_sp)
    sp_ob.data.materials.append(mat_spark_tex)
    col_vfx.objects.link(sp_ob)

    # 12 SILKY FLOWING RISING SPIRIT-FLAME RIBBONS undulating smoothly upward from the Runic Ground Circle!
    # Uses exact travelling-wave Shape Keys: sin(k*v - w*t) = sin(k*v)*cos(w*t) - cos(k*v)*sin(w*t)
    # for buttery-smooth, fluttering, curling silk-flame motion with soft feathered shader fade!
    fire_vortex = bpy.data.objects.new("VFX_FireVortex_Pivot", None)
    col_vfx.objects.link(fire_vortex)
    fire_vortex.rotation_mode = "XYZ"
    fire_vortex.rotation_euler = (0, 0, 0); fire_vortex.keyframe_insert("rotation_euler", frame=1)
    fire_vortex.rotation_euler = (0, 0, math.radians(-120.0)); fire_vortex.keyframe_insert("rotation_euler", frame=151)
    set_linear_fcurves(fire_vortex)

    n_seg_r = 24
    for i in range(12):
        base_ang = math.radians(i * 30.0 + 12.0)
        r0 = 0.62 + 0.15 * (i % 3)
        h_max = 0.56 + 0.28 * ((i + 1) % 3)
        w_max = 0.088 + 0.022 * (i % 2)
        swirl_arc = 0.72 + 0.16 * (i % 2)

        bm_r = bmesh.new()
        uv_r = bm_r.loops.layers.uv.new("UVMap")
        rows_v = []
        basis_meta = []
        for j in range(n_seg_r + 1):
            v_t = j / float(n_seg_r)
            a = base_ang + v_t * swirl_arc + 0.14 * math.sin(v_t * math.pi * 2.0 + i)
            rad = r0 + 0.085 * math.sin(v_t * math.pi * 1.4) + 0.05 * (v_t ** 1.6)
            center = Vector((rad * math.cos(a), rad * math.sin(a), 0.015 + h_max * v_t))
            # Soft flame-width envelope: tapers cleanly at base and curls into delicate wisp tip
            half_w = w_max * (0.28 + 0.85 * math.sin(v_t * math.pi) ** 0.75) * (1.0 - 0.55 * (v_t ** 1.8))
            # Ribbon normal tilts smoothly as it spirals upward (twisted silk ribbon look!)
            tang_dir = Vector((-math.sin(a), math.cos(a), 0.0)).normalized()
            rad_dir = Vector((math.cos(a), math.sin(a), 0.0)).normalized()
            twist = v_t * 1.25 + i * 0.5
            side_vec = (tang_dir * math.cos(twist) + rad_dir * math.sin(twist)) * half_w
            v_l = bm_r.verts.new(center - side_vec)
            v_m = bm_r.verts.new(center)
            v_r = bm_r.verts.new(center + side_vec)
            rows_v.append((v_l, v_m, v_r))
            basis_meta.append((v_t, rad_dir, tang_dir))

        for j in range(n_seg_r):
            v0 = j / float(n_seg_r)
            v1 = (j + 1) / float(n_seg_r)
            l0, m0, r0v = rows_v[j]
            l1, m1, r1v = rows_v[j + 1]
            for quad, us in [((l0, m0, m1, l1), (0.0, 0.5)), ((m0, r0v, r1v, m1), (0.5, 1.0))]:
                f = bm_r.faces.new(quad)
                for lp, uvc in zip(f.loops, [(us[0], v0), (us[1], v0), (us[1], v1), (us[0], v1)]):
                    lp[uv_r].uv = uvc

        me_r = bpy.data.meshes.new(f"VFX_FireRibbon_{i:02d}_Mesh")
        bm_r.to_mesh(me_r); bm_r.free()
        me_r.polygons.foreach_set("use_smooth", [True] * len(me_r.polygons))
        fob = bpy.data.objects.new(f"VFX_FireRibbon_{i:02d}", me_r)
        fob.data.materials.append(mat_silky_ribbon)
        fob.parent = fire_vortex
        col_vfx.objects.link(fob)

        # Travelling-wave Shape Keys (FlowSin & FlowCos) for silky upward billowing flame flutter!
        sk_base = fob.shape_key_add(name="Basis", from_mix=False)
        sk_sin = fob.shape_key_add(name="FlowSin", from_mix=False)
        sk_cos = fob.shape_key_add(name="FlowCos", from_mix=False)
        sk_sin.slider_min = -1.5; sk_sin.slider_max = 1.5
        sk_cos.slider_min = -1.5; sk_cos.slider_max = 1.5
        k_wave = 2.0 * math.pi * 1.45
        for j, (v_t, rad_dir, tang_dir) in enumerate(basis_meta):
            amp = (0.095 + 0.025 * (i % 2)) * (v_t ** 1.15)  # anchored at ground, free & silky fluttering toward tip!
            s_val = math.sin(k_wave * v_t)
            c_val = math.cos(k_wave * v_t)
            # Combine radial billow + tangential whip for rich 3D silk flow!
            d_sin = rad_dir * (amp * s_val) + tang_dir * (amp * 0.72 * c_val)
            d_cos = rad_dir * (amp * c_val) - tang_dir * (amp * 0.72 * s_val)
            for k_col in range(3):
                vi = j * 3 + k_col
                p0 = sk_base.data[vi].co
                sk_sin.data[vi].co = p0 + d_sin
                sk_cos.data[vi].co = p0 + d_cos

        ph_r = i * 0.65
        cycles_r = 3.0  # 3 full silky upward wave cycles per 5s loop!
        for f in range(1, 152, 5):
            u = 0.0 if f == 151 else (f - 1) / 150.0
            wt = 2.0 * math.pi * cycles_r * u + ph_r
            sk_sin.value = math.cos(wt)
            sk_cos.value = -math.sin(wt)
            sk_sin.keyframe_insert("value", frame=f)
            sk_cos.keyframe_insert("value", frame=f)
        set_linear_fcurves(fob.data.shape_keys)

    # Attach 10 lush soft glowing flame wraps DIRECTLY over the crimson-red tip region of ALL 10 tails (Tail_01_2..Tail_10_2)!
    if rig is not None:
        old_pose = rig.data.pose_position
        rig.data.pose_position = "REST"
        bpy.context.view_layer.update()
        for idx_t in range(1, 11):
            bname = f"Tail_{idx_t:02d}_2"
            bone = rig.data.bones.get(bname)
            if not bone:
                continue
            # Build 3 layered crossed soft flame plumes wrapping cleanly along the red tip portion (-0.11..+0.08 along bone Y!)
            bm_tf = bmesh.new()
            uv_tf = bm_tf.loops.layers.uv.new("UVMap")
            for k_plume, (y_off, rad_w, len_h) in enumerate([(-0.08, 0.085, 0.145), (-0.02, 0.075, 0.155), (0.04, 0.055, 0.130)]):
                for ang_deg in (0.0, 60.0, 120.0):
                    a = math.radians(ang_deg + idx_t * 17.0 + k_plume * 25.0)
                    rv = Vector((math.cos(a), 0.0, math.sin(a))) * rad_w
                    yv = Vector((0.0, 1.0, 0.0)) * len_h
                    c_pt = Vector((0.0, y_off, 0.0))
                    f = bm_tf.faces.new((
                        bm_tf.verts.new(c_pt - rv - yv * 0.35),
                        bm_tf.verts.new(c_pt + rv - yv * 0.35),
                        bm_tf.verts.new(c_pt + rv + yv * 0.85),
                        bm_tf.verts.new(c_pt - rv + yv * 0.85),
                    ))
                    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                        lp[uv_tf].uv = uv
            me_tf = bpy.data.meshes.new(f"VFX_TailFlame_{idx_t:02d}_Mesh")
            bm_tf.to_mesh(me_tf); bm_tf.free()
            fob = bpy.data.objects.new(f"VFX_TailFlame_{idx_t:02d}", me_tf)
            fob.data.materials.append(mat_flame_soft)
            fob.parent = rig
            fob.parent_type = "BONE"
            fob.parent_bone = bname
            fob.location = (0.0, 0.0, 0.0)
            col_vfx.objects.link(fob)
        rig.data.pose_position = old_pose

    # 7. Stage, Lighting, Camera & Bloom
    setup_stage_and_bloom(col_stage)

    bpy.context.scene.frame_set(60)
    bpy.context.view_layer.update()
    print(f"Built SC002 Secret VFX ({len(col_vfx.objects)} VFX objs) with 10 bone-attached tail flames!")


if __name__ == "__main__":
    run()
