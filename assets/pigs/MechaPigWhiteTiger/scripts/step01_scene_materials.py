"""Step 1: Scene setup, 10 named Collections, PBR Shader Node materials,
3-point studio lighting + reflective studio cyclorama floor, and Preview Camera.
Blender 5.3 native API (no deprecated 4.x calls).
"""
import math
import bpy
from mathutils import Vector

COLLECTIONS = [
    "01_Mechanical_Armor",
    "02_Internal_Mechanisms",
    "03_Head_Components",
    "04_Leg_Components",
    "05_Tail_Components",
    "06_Armature",
    "07_Transformation_Controls",
    "08_VFX",
    "09_Lighting",
    "10_Preview_Camera",
]


def ensure_collection(name: str):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    elif col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    return col


def link_exclusively(obj, col_name: str):
    target = ensure_collection(col_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target.objects.link(obj)


def clear_default_scene():
    """Remove only default Light/Camera/Cube if present and clean prior build objects."""
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for arm in list(bpy.data.armatures):
        if arm.users == 0:
            bpy.data.armatures.remove(arm)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    for ng in list(bpy.data.node_groups):
        if ng.users == 0:
            bpy.data.node_groups.remove(ng)


def _find_node(nt, ntype: str):
    for n in nt.nodes:
        if n.type == ntype:
            return n
    return None


def make_pbr_material(
    name: str,
    base_color=(0.8, 0.8, 0.8, 1.0),
    metallic=0.0,
    roughness=0.25,
    coat_weight=0.0,
    coat_roughness=0.1,
    specular=0.5,
    noise_scale=18.0,
    rough_var=0.03,
    bump_strength=0.015,
    emission_color=None,
    emission_strength=0.0,
    alpha=1.0,
    blended=False,
):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if emission_color is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    if blended:
        mat.surface_render_method = "BLENDED"
    else:
        mat.surface_render_method = "DITHERED"

    # Subtle micro-roughness & brushed variation (clean premium finish, no scratches/dirt)
    if rough_var > 0.0 or bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-680, -120)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-500, -120)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-280, -120)
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 4.0
        noise.inputs["Roughness"].default_value = 0.45
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

        if rough_var > 0.0:
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.location = (-40, -60)
            mr.inputs["From Min"].default_value = 0.25
            mr.inputs["From Max"].default_value = 0.75
            mr.inputs["To Min"].default_value = max(0.02, roughness - rough_var)
            mr.inputs["To Max"].default_value = min(0.95, roughness + rough_var)
            nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

        if bump_strength > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (-40, -260)
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.002
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Viewport display color matches material aesthetic in Solid mode
    mat.diffuse_color = (base_color[0], base_color[1], base_color[2], 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_vfx_material(
    name: str,
    color=(0.35, 0.85, 1.0, 1.0),
    strength=12.0,
    alpha=0.85,
    fresnel_edge=False,
):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    mat.surface_render_method = "BLENDED"

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (60, 120)
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (60, -80)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (320, 40)

    val = nt.nodes.new("ShaderNodeValue")
    val.name = "VFX_Alpha"
    val.label = "VFX_Alpha"
    val.outputs[0].default_value = alpha
    val.location = (-340, 220)

    if fresnel_edge:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.location = (-340, 40)
        lw.inputs["Blend"].default_value = 0.45
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.location = (-100, 160)
        nt.links.new(val.outputs[0], mul.inputs[0])
        nt.links.new(lw.outputs["Facing"], mul.inputs[1])
        nt.links.new(mul.outputs[0], mix.inputs["Fac"])
    else:
        nt.links.new(val.outputs[0], mix.inputs["Fac"])

    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (color[0], color[1], color[2], 1.0)
    return mat


def create_all_materials():
    mats = {}
    # 1. White ceramic-coated metallic armor (glossy futuristic white)
    mats["white"] = make_pbr_material(
        "M_Armor_White",
        base_color=(0.86, 0.88, 0.91, 1.0),
        metallic=0.14,
        roughness=0.16,
        coat_weight=0.85,
        coat_roughness=0.06,
        specular=0.58,
        noise_scale=24.0,
        rough_var=0.02,
        bump_strength=0.008,
    )
    # 1b. Dynamic Pig-to-Tiger Ceramic Armor with flowing Tiger Stripes (Shader Nodes, driven by TransformAmount)
    # At t=0: crisp clean glossy white ceramic (Pig panels); at t=1: bold high-contrast black tiger stripes!
    mat_st = bpy.data.materials.get("M_Armor_TigerStriped")
    if mat_st is None:
        mat_st = bpy.data.materials.new("M_Armor_TigerStriped")
    nt = mat_st.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (420, 0)
    bsdf.inputs["Specular IOR Level"].default_value = 0.58
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.80
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-920, 120)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-720, 120)
    mp.inputs["Scale"].default_value = (0.65, 1.15, 0.75)
    mp.inputs["Rotation"].default_value = (math.radians(14), 0.0, 0.0)

    wave = nt.nodes.new("ShaderNodeTexWave"); wave.location = (-480, 180)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 1.15
    wave.inputs["Distortion"].default_value = 1.8
    wave.inputs["Detail"].default_value = 1.5
    wave.inputs["Detail Scale"].default_value = 1.2

    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-220, 180)
    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = 0.62
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.70
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    # StripeAmount value node (driven by TransformAmount: 0 in Pig, 1 in Tiger!)
    val_t = nt.nodes.new("ShaderNodeValue"); val_t.name = "StripeReveal"; val_t.label = "StripeReveal"
    val_t.outputs[0].default_value = 0.0
    val_t.location = (-220, -40)

    mul_s = nt.nodes.new("ShaderNodeMath"); mul_s.operation = "MULTIPLY"; mul_s.location = (20, 120)

    mix_col = nt.nodes.new("ShaderNodeMix"); mix_col.data_type = "RGBA"; mix_col.location = (200, 200)
    mix_col.inputs["A"].default_value = (0.87, 0.89, 0.92, 1.0)  # Glossy ceramic white
    mix_col.inputs["B"].default_value = (0.025, 0.028, 0.035, 1.0)  # Bold satin black tiger stripe

    mix_met = nt.nodes.new("ShaderNodeMix"); mix_met.data_type = "FLOAT"; mix_met.location = (200, 0)
    mix_met.inputs["A"].default_value = 0.14
    mix_met.inputs["B"].default_value = 0.28

    mix_rgh = nt.nodes.new("ShaderNodeMix"); mix_rgh.data_type = "FLOAT"; mix_rgh.location = (200, -160)
    mix_rgh.inputs["A"].default_value = 0.15
    mix_rgh.inputs["B"].default_value = 0.28

    L = nt.links
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], wave.inputs["Vector"])
    L.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], mul_s.inputs[0])
    L.new(val_t.outputs[0], mul_s.inputs[1])
    L.new(mul_s.outputs["Value"], mix_col.inputs["Factor"])
    L.new(mul_s.outputs["Value"], mix_met.inputs["Factor"])
    L.new(mul_s.outputs["Value"], mix_rgh.inputs["Factor"])
    L.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    L.new(mix_met.outputs["Result"], bsdf.inputs["Metallic"])
    L.new(mix_rgh.outputs["Result"], bsdf.inputs["Roughness"])
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat_st.diffuse_color = (0.87, 0.89, 0.92, 1.0)
    mats["white_striped"] = mat_st

    # 2. Satin black graphite armor & bold tiger stripes
    mats["black"] = make_pbr_material(
        "M_Armor_Black",
        base_color=(0.028, 0.032, 0.040, 1.0),
        metallic=0.28,
        roughness=0.28,
        coat_weight=0.40,
        coat_roughness=0.14,
        specular=0.55,
        noise_scale=30.0,
        rough_var=0.03,
        bump_strength=0.012,
    )
    # 3. Dark titanium chassis / frame / housings
    mats["titanium"] = make_pbr_material(
        "M_Mech_Titanium",
        base_color=(0.13, 0.145, 0.17, 1.0),
        metallic=0.92,
        roughness=0.34,
        coat_weight=0.10,
        noise_scale=42.0,
        rough_var=0.04,
        bump_strength=0.02,
    )
    # 4. Brushed steel / chrome silver (pistons, joints, gears, fangs, claws)
    mats["silver"] = make_pbr_material(
        "M_Mech_Silver",
        base_color=(0.78, 0.81, 0.85, 1.0),
        metallic=1.0,
        roughness=0.20,
        coat_weight=0.15,
        noise_scale=55.0,
        rough_var=0.03,
        bump_strength=0.015,
    )
    # 5. Polished chrome (claws, fangs, hydraulic piston shafts)
    mats["chrome"] = make_pbr_material(
        "M_Mech_Chrome",
        base_color=(0.88, 0.91, 0.95, 1.0),
        metallic=1.0,
        roughness=0.10,
        noise_scale=60.0,
        rough_var=0.015,
        bump_strength=0.005,
    )
    # 6. Glossy dark visor / snout nostrils / mouth recess
    mats["visor"] = make_pbr_material(
        "M_Mech_VisorDark",
        base_color=(0.012, 0.016, 0.024, 1.0),
        metallic=0.15,
        roughness=0.08,
        coat_weight=0.95,
        coat_roughness=0.03,
        noise_scale=20.0,
        rough_var=0.0,
        bump_strength=0.0,
    )
    # 7. Glowing icy-blue robotic eyes (rich cyan-blue under AgX, never clipped white)
    mats["eye_blue"] = make_pbr_material(
        "M_Energy_Eyes",
        base_color=(0.05, 0.62, 1.0, 1.0),
        metallic=0.0,
        roughness=0.06,
        coat_weight=0.9,
        emission_color=(0.06, 0.72, 1.0, 1.0),
        emission_strength=4.8,
        rough_var=0.0,
        bump_strength=0.0,
    )
    # 8. Illuminated icy-blue armor seams & energy core
    mats["core_blue"] = make_pbr_material(
        "M_Energy_Core",
        base_color=(0.04, 0.56, 1.0, 1.0),
        metallic=0.0,
        roughness=0.10,
        emission_color=(0.05, 0.68, 1.0, 1.0),
        emission_strength=4.2,
        rough_var=0.0,
        bump_strength=0.0,
    )
    # 9. VFX Materials (vibrant saturated icy-blue under AgX, never washed out white!)
    mats["vfx_arc"] = make_emissive_vfx_material(
        "M_VFX_ElecArc", color=(0.04, 0.72, 1.0, 1.0), strength=6.5, alpha=0.92
    )
    mats["vfx_ring"] = make_emissive_vfx_material(
        "M_VFX_HoloRing", color=(0.04, 0.68, 1.0, 1.0), strength=5.0, alpha=0.65
    )
    mats["vfx_spark"] = make_emissive_vfx_material(
        "M_VFX_Sparks", color=(0.12, 0.80, 1.0, 1.0), strength=8.0, alpha=0.95
    )
    mats["vfx_steam"] = make_emissive_vfx_material(
        "M_VFX_Steam", color=(0.70, 0.88, 0.98, 1.0), strength=1.0, alpha=0.16, fresnel_edge=True
    )
    mats["vfx_shock"] = make_emissive_vfx_material(
        "M_VFX_Shockwave", color=(0.05, 0.70, 1.0, 1.0), strength=5.5, alpha=0.72
    )
    mats["vfx_trail"] = make_emissive_vfx_material(
        "M_VFX_RunTrail", color=(0.05, 0.72, 1.0, 1.0), strength=6.0, alpha=0.62
    )
    # 10. Clean reflective studio floor material
    mats["floor"] = make_pbr_material(
        "M_Studio_Floor",
        base_color=(0.78, 0.80, 0.84, 1.0),
        metallic=0.0,
        roughness=0.22,
        coat_weight=0.35,
        coat_roughness=0.12,
        noise_scale=6.0,
        rough_var=0.02,
        bump_strength=0.0,
    )
    return mats


def setup_scene_lighting_and_camera(mats):
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = 151
    scene.frame_set(1)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    # Render engine: EEVEE with raytracing / smooth shadows (also Cycles GPU ready)
    scene.render.engine = "BLENDER_EEVEE"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15

    # Clean light studio world (cool neutral gradient matching reference sheet)
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("Studio_World")
        scene.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wout.location = (400, 0)
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.location = (160, 0)
    bg.inputs["Color"].default_value = (0.72, 0.76, 0.82, 1.0)
    bg.inputs["Strength"].default_value = 0.75
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    # Reflective studio backdrop floor (in 09_Lighting so QA can isolate robot easily)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    floor.data.materials.append(mats["floor"])
    floor.hide_select = True
    link_exclusively(floor, "09_Lighting")

    # 3-Point + Overhead Studio Softbox Lighting
    def add_area(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        link_exclusively(lobj, "09_Lighting")
        return lobj

    add_area("Light_Key_Softbox", (-3.8, -3.6, 3.8), (0.0, 0.0, 0.65), 420.0, 2.8, (1.0, 0.98, 0.96))
    add_area("Light_Fill_Cool", (4.2, -2.5, 2.4), (0.0, 0.0, 0.65), 180.0, 3.4, (0.85, 0.93, 1.0))
    add_area("Light_Rim_Cyan", (0.5, 4.2, 2.8), (0.0, 0.0, 0.65), 260.0, 2.2, (0.76, 0.90, 1.0))
    add_area("Light_Top_Strip", (0.0, -0.4, 5.2), (0.0, 0.0, 0.65), 150.0, 3.6, (0.98, 0.99, 1.0))

    # Preview Camera (hero 3/4 view framing both Pig and Tiger sizes cleanly)
    cdata = bpy.data.cameras.new(name="Preview_Camera")
    cdata.lens = 50.0
    cdata.sensor_width = 36.0
    cam = bpy.data.objects.new("Preview_Camera", cdata)
    cam.location = Vector((-2.95, -3.35, 1.68))
    cam_dir = Vector((0.0, 0.08, 0.68)) - cam.location
    cam.rotation_euler = cam_dir.to_track_quat("-Z", "Y").to_euler()
    link_exclusively(cam, "10_Preview_Camera")
    scene.camera = cam


def run():
    clear_default_scene()
    for c in COLLECTIONS:
        ensure_collection(c)
    mats = create_all_materials()
    setup_scene_lighting_and_camera(mats)
    return {
        "ok": True,
        "collections": [c.name for c in bpy.data.collections],
        "materials": sorted(m.name for m in bpy.data.materials),
        "fps": bpy.context.scene.render.fps,
    }


if __name__ == "__main__":
    print(run())
