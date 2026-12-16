"""Step 3: Build Blender-only VFX cleanly separated into:
  - 08_Nanotech_Particles : Geometry Nodes surface-crawling Red & Gold metallic nanoparticles
                            emerging directly from the Arc Reactor along the live growth wave
                            front (Phases 3-5) + subtle floating nanotech motes (Phase 7)
  - 09_Energy_VFX         : Phase 2 Arc Reactor cyan pulse & holographic rings emerging directly
                            from the reactor, blue electrical arcs, rotating holographic ground &
                            backdrop tech rings, Phase 7 controlled final energy pulse & trails
  - 10_Animation_Controls : Strictly FIXED three-quarter camera (1920x1080, 60 FPS, full-body
                            framing, no cuts), Neutral Dark Gray Studio Environment, cinematic
                            lighting, and Blender 5.3 Bloom Glare!
"""
import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

OUT_DIR = r"D:\ModelPigHappyPigFarm\IronPigMK85_Special"
V2_ANIM_BLEND = os.path.join(OUT_DIR, "IronPigMK85_V2_Animated.blend")
MASTER_BLEND = os.path.join(OUT_DIR, "IronPigMK85_Spacial_Master.blend")
VFX_TEX_DIR = os.path.join(OUT_DIR, "textures_vfx")

FPS = 60
TAU = 2.0 * math.pi


def smoothstep(e0, e1, x):
    if e1 == e0: return 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def bump(t, t0, t1):
    if t <= t0 or t >= t1: return 0.0
    u = (t - t0) / (t1 - t0)
    return 0.5 - 0.5 * math.cos(TAU * u)


def make_alpha_tex_mat(name, tex_path, tint=(0.06, 0.80, 1.0), strength=3.6, alpha_mult=0.90):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (620, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader"); mix_sh.location = (400, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent"); transp.location = (160, 120)
    emit = nt.nodes.new("ShaderNodeEmission"); emit.location = (160, -80)
    emit.inputs["Strength"].default_value = strength

    tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-380, 0)
    im = bpy.data.images.load(tex_path, check_existing=True)
    im.colorspace_settings.name = "sRGB"
    im.pack()
    tex.image = im

    cm = nt.nodes.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.blend_type = "MULTIPLY"
    cm.location = (-100, -80); cm.inputs[0].default_value = 1.0; cm.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(tex.outputs["Color"], cm.inputs[6])
    nt.links.new(cm.outputs[2], emit.inputs["Color"])

    am = nt.nodes.new("ShaderNodeMath"); am.operation = "MULTIPLY"; am.name = "AlphaGain"
    am.location = (100, 240); am.inputs[1].default_value = alpha_mult
    nt.links.new(tex.outputs["Alpha"], am.inputs[0])

    nt.links.new(am.outputs[0], mix_sh.inputs[0])
    nt.links.new(transp.outputs[0], mix_sh.inputs[1])
    nt.links.new(emit.outputs[0], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs[0], out.inputs["Surface"])
    return mat


def make_glow_mat(name, color=(0.04, 0.78, 1.0), strength=4.2, alpha_mult=0.75, vertical_fade=False):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (620, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader"); mix_sh.location = (400, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent"); transp.location = (160, 120)
    emit = nt.nodes.new("ShaderNodeEmission"); emit.location = (160, -80)
    emit.inputs["Color"].default_value = (*color, 1.0)
    emit.inputs["Strength"].default_value = strength

    am = nt.nodes.new("ShaderNodeMath"); am.operation = "MULTIPLY"; am.name = "AlphaGain"
    am.location = (140, 240); am.inputs[1].default_value = alpha_mult

    if vertical_fade:
        uv = nt.nodes.new("ShaderNodeTexCoord"); uv.location = (-480, 220)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-300, 220)
        ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-100, 220)
        ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
        e1 = ramp.color_ramp.elements.new(0.28); e1.color = (0.45, 0.45, 0.45, 1)
        ramp.color_ramp.elements[-1].position = 1.0; ramp.color_ramp.elements[-1].color = (0, 0, 0, 1)
        nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], am.inputs[0])
    else:
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.location = (-180, 220)
        lw.inputs["Blend"].default_value = 0.35
        nt.links.new(lw.outputs["Facing"], am.inputs[0])

    nt.links.new(am.outputs[0], mix_sh.inputs[0])
    nt.links.new(transp.outputs[0], mix_sh.inputs[1])
    nt.links.new(emit.outputs[0], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs[0], out.inputs["Surface"])
    return mat


def key_alpha(mat, fn_f, step=4):
    node = mat.node_tree.nodes.get("AlphaGain")
    if not node: return
    inp = node.inputs[1]
    for f in sorted(set([1, 600] + list(range(1, 601, step)))):
        inp.default_value = max(0.0, min(1.0, fn_f(f)))
        inp.keyframe_insert("default_value", frame=f)


def make_quad(name, radius, mat, col, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    bm = bmesh.new()
    v0 = bm.verts.new((-radius, -radius, 0)); v1 = bm.verts.new((radius, -radius, 0))
    v2 = bm.verts.new((radius, radius, 0));   v3 = bm.verts.new((-radius, radius, 0))
    f = bm.faces.new([v0, v1, v2, v3])
    uv = bm.loops.layers.uv.new("UVMap")
    for lp, uvc in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv].uv = uvc
    me = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.location = Vector(loc); ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    ob.data.materials.append(mat); ob.visible_shadow = False
    return ob


def make_torus(name, major_r, minor_r, segs, mat, col, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    bm = bmesh.new()
    rs = 10; rings = []
    for i in range(segs):
        a = (i / segs) * TAU; ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((ca*(major_r + math.cos(j*TAU/rs)*minor_r),
                                    sa*(major_r + math.cos(j*TAU/rs)*minor_r),
                                    math.sin(j*TAU/rs)*minor_r)) for j in range(rs)])
    for i in range(segs):
        i2 = (i + 1) % segs
        for j in range(rs):
            j2 = (j + 1) % rs
            bm.faces.new([rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]])
    me = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.location = Vector(loc); ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    ob.data.materials.append(mat); ob.visible_shadow = False
    return ob


def make_cylinder(name, radius, height, segs, mat, col, loc=(0, 0, 0)):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    bot, top = [], []
    for i in range(segs):
        a = (i / segs) * TAU
        bot.append(bm.verts.new((math.cos(a)*radius, math.sin(a)*radius, 0.0)))
        top.append(bm.verts.new((math.cos(a)*radius*1.05, math.sin(a)*radius*1.05, height)))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new([bot[i], bot[j], top[j], top[i]])
        u0, u1 = i / segs, (i + 1) / segs
        for lp, uvc in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
            lp[uv].uv = uvc
    me = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.location = Vector(loc); ob.data.materials.append(mat); ob.visible_shadow = False
    return ob


def make_arc_ribbon(name, radius, arc_deg, width, z_twist, mat, col, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    steps = 28; vb, vt = [], []
    for i in range(steps + 1):
        u = i / steps
        ang = math.radians(-arc_deg * 0.5 + arc_deg * u)
        hw = width * 0.5 * (math.sin(u * math.pi) ** 0.75)
        z = (u - 0.5) * z_twist
        r = radius * (0.95 + 0.07 * math.sin(u * math.pi))
        cx, cy = math.cos(ang)*r, math.sin(ang)*r
        vb.append(bm.verts.new((cx, cy, z - hw))); vt.append(bm.verts.new((cx, cy, z + hw)))
    for i in range(steps):
        f = bm.faces.new([vb[i], vb[i+1], vt[i+1], vt[i]])
        for lp, uvc in zip(f.loops, [(i/steps, 0.5), ((i+1)/steps, 0.5), ((i+1)/steps, 0), (i/steps, 0)]):
            lp[uv].uv = uvc
    me = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.location = Vector(loc); ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    ob.data.materials.append(mat); ob.visible_shadow = False
    return ob


def make_electric_arc_bolt(name, pts_3d, radius, mat, col):
    """Crisp jagged 3D glowing blue electrical arc mesh tube."""
    bm = bmesh.new()
    segs = 5; rings = []
    n = len(pts_3d)
    for i, p in enumerate(pts_3d):
        t = (pts_3d[min(n-1, i+1)] - pts_3d[max(0, i-1)]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))
        b1 = t.cross(up).normalized(); b2 = b1.cross(t).normalized()
        r = radius * (0.35 + 0.65 * math.sin((i / (n - 1)) * math.pi))
        rings.append([bm.verts.new(p + (b1*math.cos(k*TAU/segs) + b2*math.sin(k*TAU/segs))*r) for k in range(segs)])
    for i in range(n - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new([rings[i][k], rings[i][k2], rings[i+1][k2], rings[i+1][k]])
    me = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.data.materials.append(mat); ob.visible_shadow = False
    return ob


def make_hex_chip_proto(name, radius, thick, mat, col):
    bm = bmesh.new()
    top = [bm.verts.new((math.cos(i*TAU/6)*radius, math.sin(i*TAU/6)*radius,  thick*0.5)) for i in range(6)]
    bot = [bm.verts.new((math.cos(i*TAU/6)*radius, math.sin(i*TAU/6)*radius, -thick*0.5)) for i in range(6)]
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    me = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.data.materials.append(mat); ob.visible_shadow = False
    # Hide prototype cleanly off-render (Geometry Nodes still instances it!)
    ob.hide_viewport = True; ob.hide_render = True
    return ob


# ==============================================================================
# 1. 08_Nanotech_Particles — TRUE SURFACE-CRAWLING RED & GOLD METALLIC NANOPARTICLES!
# ==============================================================================

def build_nanotech_particles(col_part):
    """Build Geometry Nodes surface-crawling Red & Gold metallic nanoparticles that emerge
    directly from the Arc Reactor and swarm across the pig's skin right along the live moving
    nanotech armor growth front (Phases 3, 4, and 5) — PLUS floating motes for Phase 7!
    """
    base_pig = bpy.data.objects["BasePig_LowPoly"]
    arm = bpy.data.objects["IronPigMK85_Rig"]
    arc_obj = bpy.data.objects["ArcReactor_GlowCore"]
    neck_obj = bpy.data.objects["CTRL_Origin_NeckCollar"]

    m_red = bpy.data.materials["M_MK85_Red"]
    m_gold = bpy.data.materials["M_MK85_Gold"]
    m_cyan = bpy.data.materials["M_MK85_Cyan_Chest"]

    proto_red = make_hex_chip_proto("_Proto_NanoHex_Red",  0.011, 0.005, m_red,  col_part)
    proto_gld = make_hex_chip_proto("_Proto_NanoHex_Gold", 0.010, 0.005, m_gold, col_part)

    # Create Geometry Nodes tree: GN_NanoFrontParticles
    # Selects narrow moving wave band `abs(dist(P, Origin) - WaveRadius) < BandWidth`,
    # distributes points right along the pig's skin, lifts by +0.022m along normal,
    # and instances metallic hexagonal nanotech chips!
    ng = bpy.data.node_groups.get("GN_NanoFrontParticles")
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("GN_NanoFrontParticles", "GeometryNodeTree")
    iface = ng.interface
    iface.new_socket("Geometry",    in_out="INPUT",  socket_type="NodeSocketGeometry")
    iface.new_socket("OriginObject",in_out="INPUT",  socket_type="NodeSocketObject")
    iface.new_socket("ChipObject",  in_out="INPUT",  socket_type="NodeSocketObject")
    s_r = iface.new_socket("WaveRadius", in_out="INPUT", socket_type="NodeSocketFloat"); s_r.default_value = 0.0
    s_b = iface.new_socket("BandWidth",  in_out="INPUT", socket_type="NodeSocketFloat"); s_b.default_value = 0.085
    s_d = iface.new_socket("Density",    in_out="INPUT", socket_type="NodeSocketFloat"); s_d.default_value = 950.0
    s_s = iface.new_socket("ChipScale",  in_out="INPUT", socket_type="NodeSocketFloat"); s_s.default_value = 1.0
    iface.new_socket("Geometry",    in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes, links = ng.nodes, ng.links
    gin = nodes.new("NodeGroupInput");  gin.location = (-1050, 0)
    gout = nodes.new("NodeGroupOutput"); gout.location = (950, 0)

    # Push emitter surface outward +0.020m along normal so nanoparticles sit cleanly ABOVE the growing armor!
    nrm = nodes.new("GeometryNodeInputNormal"); nrm.location = (-820, 240)
    n_sc = nodes.new("ShaderNodeVectorMath"); n_sc.operation = "SCALE"; n_sc.location = (-620, 240)
    n_sc.inputs["Scale"].default_value = 0.021
    links.new(nrm.outputs["Normal"], n_sc.inputs[0])
    setp = nodes.new("GeometryNodeSetPosition"); setp.location = (-400, 140)
    links.new(gin.outputs["Geometry"], setp.inputs["Geometry"])
    links.new(n_sc.outputs["Vector"], setp.inputs["Offset"])

    # Compute distance from OriginObject (ArcReactor or NeckCollar)
    oinfo = nodes.new("GeometryNodeObjectInfo"); oinfo.location = (-820, -160)
    oinfo.transform_space = "RELATIVE"
    links.new(gin.outputs["OriginObject"], oinfo.inputs["Object"])

    pos = nodes.new("GeometryNodeInputPosition"); pos.location = (-820, -320)
    dist = nodes.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"; dist.location = (-580, -220)
    links.new(pos.outputs["Position"], dist.inputs[0])
    links.new(oinfo.outputs["Location"], dist.inputs[1])

    # band_dist = abs(dist - WaveRadius)
    sub = nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.location = (-360, -220)
    links.new(dist.outputs["Value"], sub.inputs[0])
    links.new(gin.outputs["WaveRadius"], sub.inputs[1])

    absv = nodes.new("ShaderNodeMath"); absv.operation = "ABSOLUTE"; absv.location = (-180, -220)
    links.new(sub.outputs["Value"], absv.inputs[0])

    # Selection: band_dist < BandWidth AND WaveRadius > 0.02
    in_band = nodes.new("ShaderNodeMath"); in_band.operation = "LESS_THAN"; in_band.location = (20, -180)
    links.new(absv.outputs["Value"], in_band.inputs[0])
    links.new(gin.outputs["BandWidth"], in_band.inputs[1])

    # Distribute points strictly along the moving wave band!
    dist_pts = nodes.new("GeometryNodeDistributePointsOnFaces"); dist_pts.location = (240, 120)
    dist_pts.distribute_method = "POISSON"
    dist_pts.inputs["Distance Min"].default_value = 0.020
    links.new(setp.outputs["Geometry"], dist_pts.inputs["Mesh"])
    links.new(in_band.outputs["Value"], dist_pts.inputs["Selection"])
    links.new(gin.outputs["Density"], dist_pts.inputs["Density Max"])

    # Instance metallic hex chip aligned to surface normal!
    cinfo = nodes.new("GeometryNodeObjectInfo"); cinfo.location = (240, -180)
    links.new(gin.outputs["ChipObject"], cinfo.inputs["Object"])

    inst = nodes.new("GeometryNodeInstanceOnPoints"); inst.location = (540, 100)
    links.new(dist_pts.outputs["Points"], inst.inputs["Points"])
    links.new(cinfo.outputs["Geometry"], inst.inputs["Instance"])
    links.new(dist_pts.outputs["Rotation"], inst.inputs["Rotation"])

    comb = nodes.new("ShaderNodeCombineXYZ"); comb.location = (260, -340)
    links.new(gin.outputs["ChipScale"], comb.inputs["X"])
    links.new(gin.outputs["ChipScale"], comb.inputs["Y"])
    links.new(gin.outputs["ChipScale"], comb.inputs["Z"])
    links.new(comb.outputs["Vector"], inst.inputs["Scale"])

    # Keep cheap instances directly (fast 60fps playback!)
    links.new(inst.outputs["Instances"], gout.inputs["Geometry"])

    sock_ids = {it.name: it.identifier for it in ng.interface.items_tree if it.in_out == "INPUT" and it.name != "Geometry"}

    # Build 2 live surface-crawling emitters (Red metallic nanoparticles + Gold metallic nanoparticles)
    # following the exact BasePig_LowPoly rigged mesh!
    for ename, proto, seed_off, dens_val in [
        ("NanoParticles_SurfaceFront_Red",  proto_red, 0.00, 1200.0),
        ("NanoParticles_SurfaceFront_Gold", proto_gld, 0.03,  850.0),
    ]:
        em = base_pig.copy()
        em.data = base_pig.data.copy()
        em.name = ename
        for c in list(em.users_collection): c.objects.unlink(em)
        col_part.objects.link(em)
        em.parent = arm
        em.visible_shadow = False

        # Body Wave Modifier (Phases 3 & 4: Frames 121-360 spreading directly from Arc Reactor!)
        m1 = em.modifiers.new("NanoFront_Body", type="NODES")
        m1.node_group = ng
        inps = m1.properties.inputs
        getattr(inps, sock_ids["OriginObject"]).value = arc_obj
        getattr(inps, sock_ids["ChipObject"]).value = proto
        getattr(inps, sock_ids["BandWidth"]).value = 0.095
        getattr(inps, sock_ids["Density"]).value = dens_val

        r_inp = getattr(inps, sock_ids["WaveRadius"])
        s_inp = getattr(inps, sock_ids["ChipScale"])

        for f in sorted(set([1, 118, 121, 360, 370, 600] + list(range(121, 365, 6)))):
            if f < 121 or f > 362:
                r_inp.value = 0.0
                s_inp.value = 0.0
            else:
                u = smoothstep(121, 358, f)
                r_inp.value = 0.03 + seed_off + 0.88 * u
                s_inp.value = 1.15 * (bump(f, 118, 365) ** 0.25)
            r_inp.keyframe_insert("value", frame=f)
            s_inp.keyframe_insert("value", frame=f)

    # Helmet Wave Emitter (Phase 5: Frames 361-468 climbing upward from Neck Collar!)
    em_h = base_pig.copy()
    em_h.data = base_pig.data.copy()
    em_h.name = "NanoParticles_HelmetClimb"
    for c in list(em_h.users_collection): c.objects.unlink(em_h)
    col_part.objects.link(em_h)
    em_h.parent = arm
    em_h.visible_shadow = False

    mh = em_h.modifiers.new("NanoFront_Helmet", type="NODES")
    mh.node_group = ng
    hinps = mh.properties.inputs
    getattr(hinps, sock_ids["OriginObject"]).value = neck_obj
    getattr(hinps, sock_ids["ChipObject"]).value = proto_gld
    getattr(hinps, sock_ids["BandWidth"]).value = 0.085
    getattr(hinps, sock_ids["Density"]).value = 1100.0
    hr_inp = getattr(hinps, sock_ids["WaveRadius"])
    hs_inp = getattr(hinps, sock_ids["ChipScale"])
    # Auto-measure distance from neck_obj across head/helmet so Phase 5 gold particles crawl cleanly up cheeks -> brow!
    bpy.context.view_layer.update()
    neck_in_em = em_h.matrix_world.inverted() @ neck_obj.matrix_world.translation
    head_dists = [(v.co - neck_in_em).length for v in em_h.data.vertices if v.co.z > 0.34 and v.co.y < 0.05]
    hd_min = min(head_dists) if head_dists else 0.35
    hd_max = max(head_dists) if head_dists else 0.85
    for f in sorted(set([1, 358, 361, 468, 474, 600] + list(range(361, 470, 5)))):
        if f < 361 or f > 468:
            hr_inp.value = 0.0; hs_inp.value = 0.0
        else:
            u = smoothstep(361, 464, f)
            hr_inp.value = hd_min + (hd_max - hd_min) * u
            hs_inp.value = 1.10 * (bump(f, 358, 470) ** 0.25)
        hr_inp.keyframe_insert("value", frame=f)
        hs_inp.keyframe_insert("value", frame=f)

    # Phase 7 Floating Metallic & Glowing Nanotech Particles (22 drifting sparks around armored pig!)
    rng = random.Random(85)
    tex_spark = os.path.join(VFX_TEX_DIR, "T_SP003_FX_NanoSpark.png")
    mat_sp_c = make_alpha_tex_mat("M_FX_SparkCyan", tex_spark, tint=(0.12, 0.88, 1.0), strength=5.0, alpha_mult=0.90)
    mat_sp_g = make_alpha_tex_mat("M_FX_SparkGold", tex_spark, tint=(1.00, 0.74, 0.20), strength=4.8, alpha_mult=0.88)

    for i in range(1, 23):
        is_gold = (i % 2 == 0)
        sp = make_quad(f"NanoParticles_Float_{i:02d}", radius=rng.uniform(0.022, 0.046),
                       mat=(mat_sp_g if is_gold else mat_sp_c), col=col_part, rot_deg=(78.0, 0.0, 32.0))
        a0 = rng.uniform(0, TAU); r0 = rng.uniform(0.45, 0.98); z0 = rng.uniform(0.06, 0.78)
        sa = rng.uniform(0.35, 0.90) * (1 if i % 3 else -1); sz = rng.uniform(0.04, 0.12); ph = rng.uniform(0, TAU)
        for f in sorted(set([1, 600] + list(range(1, 601, 10)))):
            sec = (f - 1) / FPS
            vis = smoothstep(110, 180, f) * 0.40 + smoothstep(535, 565, f) * 0.60
            sc = max(0.0001, vis * (0.55 + 0.45 * math.sin(sec * 5.0 + ph)))
            a = a0 + sec * sa
            z = ((z0 + sec * sz) % 0.98) + 0.05
            sp.location = Vector((math.cos(a) * r0, 0.08 + math.sin(a) * r0, z))
            sp.scale = (sc, sc, sc)
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("scale", frame=f)

    print("Built 08_Nanotech_Particles (GN surface-crawling Red & Gold nanoparticles + Phase 7 floating motes)!")


# ==============================================================================
# 2. 09_Energy_VFX — REACTOR PULSES, BLUE ELECTRICAL ARCS, HOLOGRAPHIC RINGS, BURST!
# ==============================================================================

def build_energy_vfx(col_vfx):
    tex_ground = os.path.join(VFX_TEX_DIR, "T_SP003_FX_HoloGroundRing.png")
    tex_backdrop = os.path.join(VFX_TEX_DIR, "T_SP003_FX_HoloBackdropHUD.png")
    tex_spark = os.path.join(VFX_TEX_DIR, "T_SP003_FX_NanoSpark.png")
    arm = bpy.data.objects["IronPigMK85_Rig"]

    # --- A. PHASE 2 REACTOR ACTIVATION PULSES & HOLOGRAPHIC RINGS EMERGING DIRECTLY FROM REACTOR (Frames 61-120)! ---
    reactor_pos = Vector((0.0, -0.265, 0.228))
    for idx, (f0, f1, max_sc) in enumerate([(62, 108, 1.85), (78, 124, 2.20), (94, 140, 2.45)], start=1):
        mp = make_glow_mat(f"M_FX_ReactorPulse_{idx}", color=(0.06, 0.84, 1.0), strength=4.8, alpha_mult=0.88)
        # Tilted parallel to chest Arc Reactor plane so pulse emerges DIRECTLY out of the reactor!
        rg = make_torus(f"FX_ReactorPulseRing_{idx}", major_r=0.14, minor_r=0.007, segs=44, mat=mp, col=col_vfx,
                        loc=reactor_pos, rot_deg=(73.0, 0.0, 0.0))
        for f in sorted(set([1, 600] + list(range(58, 146, 3)))):
            if f < f0 or f > f1:
                rg.scale = (0.0001, 0.0001, 0.0001)
                rg.location = reactor_pos
            else:
                u = (f - f0) / (f1 - f0)
                sc = 0.45 + max_sc * (u ** 0.72)
                rg.scale = (sc, sc, sc)
                rg.location = reactor_pos + Vector((0.0, -0.14 * u, -0.04 * u))
            rg.keyframe_insert("scale", frame=f)
            rg.keyframe_insert("location", frame=f)
        key_alpha(mp, lambda f, a=f0, b=f1: 0.90 * bump(f, a, b), step=3)

    # Small Reactor Holographic Ring expanding directly around the chest in Phase 2!
    m_rh = make_alpha_tex_mat("M_FX_ReactorHolo", tex_ground, tint=(0.08, 0.84, 1.0), strength=3.8, alpha_mult=0.85)
    rh = make_quad("FX_ReactorHoloRing", radius=0.42, mat=m_rh, col=col_vfx, loc=(0.0, -0.02, 0.24), rot_deg=(0.0, 0.0, 0.0))
    for f in sorted(set([1, 600] + list(range(60, 160, 4)))):
        u = smoothstep(66, 130, f)
        sc = 0.001 + 1.25 * u
        rh.scale = (sc, sc, 1.0)
        rh.rotation_euler = (0.0, 0.0, (f / FPS) * 1.4)
        rh.keyframe_insert("scale", frame=f)
        rh.keyframe_insert("rotation_euler", frame=f)
    key_alpha(m_rh, lambda f: 0.85 * bump(f, 64, 152), step=4)

    # --- B. SUBTLE BLUE ELECTRICAL ARCS CRACKLING AROUND PIG (Phases 2, 3-4, and 7!) ---
    rng = random.Random(108)
    m_elec = make_glow_mat("M_FX_ElectricArc", color=(0.14, 0.86, 1.0), strength=5.4, alpha_mult=0.92)
    arc_defs = [
        # (name, p_start, p_end, active_windows)
        ("FX_ElecArc_Chest_L", Vector((-0.07, -0.27, 0.24)), Vector((-0.24, -0.08, 0.34)), [(75, 118), (130, 210), (542, 595)]),
        ("FX_ElecArc_Chest_R", Vector(( 0.07, -0.27, 0.24)), Vector(( 0.24, -0.08, 0.34)), [(82, 122), (140, 220), (545, 598)]),
        ("FX_ElecArc_Body_L",  Vector((-0.25,  0.02, 0.38)), Vector((-0.24,  0.34, 0.42)), [(220, 310), (544, 592)]),
        ("FX_ElecArc_Body_R",  Vector(( 0.25,  0.02, 0.38)), Vector(( 0.24,  0.34, 0.42)), [(235, 325), (548, 596)]),
        ("FX_ElecArc_Wing_L",  Vector((-0.14,  0.26, 0.58)), Vector((-0.38,  0.48, 0.82)), [(495, 538), (545, 598)]),
        ("FX_ElecArc_Wing_R",  Vector(( 0.14,  0.26, 0.58)), Vector(( 0.38,  0.48, 0.82)), [(500, 540), (548, 600)]),
    ]
    for aname, p0, p1, wins in arc_defs:
        pts = []
        steps = 9
        for i in range(steps):
            u = i / (steps - 1)
            p = p0.lerp(p1, u)
            if 0 < i < steps - 1:
                jit = 0.036 * math.sin(u * math.pi)
                p += Vector((rng.uniform(-jit, jit), rng.uniform(-jit, jit), rng.uniform(-jit, jit)))
            pts.append(p)
        bolt = make_electric_arc_bolt(aname, pts, radius=0.0045, mat=m_elec, col=col_vfx)
        for f in sorted(set([1, 600] + list(range(1, 601, 4)))):
            on = any(a <= f <= b for a, b in wins)
            # Crisp electric crackle flicker!
            flicker = 1.0 if (on and ((f // 4 + hash(aname)) % 3 != 0)) else 0.0
            sc = 1.0 if flicker > 0.5 else 0.0001
            bolt.scale = (sc, sc, sc)
            bolt.keyframe_insert("scale", frame=f)

    # --- C. ROTATING HOLOGRAPHIC TECHNOLOGY RINGS (Ground Platform + Vertical Stark HUD Backdrop!) ---
    m_go = make_alpha_tex_mat("M_FX_HoloGroundOuter", tex_ground, tint=(0.06, 0.82, 1.0), strength=3.6, alpha_mult=0.90)
    m_gi = make_alpha_tex_mat("M_FX_HoloGroundInner", tex_ground, tint=(0.24, 0.92, 1.0), strength=4.2, alpha_mult=0.78)
    m_ct = make_glow_mat("M_FX_HoloCurtain", color=(0.04, 0.74, 1.0), strength=2.6, alpha_mult=0.32, vertical_fade=True)

    g_out = make_quad("FX_HoloGround_Outer", radius=0.88, mat=m_go, col=col_vfx, loc=(0.0, 0.10, 0.004))
    g_in  = make_quad("FX_HoloGround_Inner", radius=0.54, mat=m_gi, col=col_vfx, loc=(0.0, 0.10, 0.007))
    curt  = make_cylinder("FX_HoloGround_LightCurtain", radius=0.72, height=0.46, segs=48, mat=m_ct, col=col_vfx, loc=(0.0, 0.10, 0.003))

    for f in sorted(set([1, 600] + list(range(1, 601, 8)))):
        sec = (f - 1) / FPS
        s_boot = smoothstep(72, 130, f)
        s_p7 = smoothstep(538, 568, f)
        sc_o = 0.001 + 0.68 * s_boot + 0.32 * s_p7
        sc_i = 0.001 + 0.74 * s_boot + 0.26 * s_p7
        g_out.scale = (sc_o, sc_o, 1.0); g_out.rotation_euler = (0, 0, sec * 0.40)
        g_in.scale = (sc_i, sc_i, 1.0);  g_in.rotation_euler = (0, 0, -sec * 0.65)
        curt.scale = (sc_o * 0.95, sc_o * 0.95, 0.35 * s_boot + 0.65 * s_p7)
        curt.rotation_euler = (0, 0, sec * 0.22)
        for o in (g_out, g_in, curt):
            o.keyframe_insert("scale", frame=f); o.keyframe_insert("rotation_euler", frame=f)

    key_alpha(m_go, lambda f: 0.0 + 0.45 * smoothstep(70, 128, f) + 0.45 * smoothstep(538, 566, f), step=6)
    key_alpha(m_gi, lambda f: 0.0 + 0.38 * smoothstep(74, 132, f) + 0.40 * smoothstep(538, 566, f), step=6)
    key_alpha(m_ct, lambda f: 0.0 + 0.08 * smoothstep(90, 145, f) + 0.11 * smoothstep(538, 568, f), step=6)

    # Vertical Rotating Stark HUD Backdrop Ring (oriented squarely facing our Fixed 3/4 Camera at (+1.45, -1.65, 0.66)!)
    m_ho = make_alpha_tex_mat("M_FX_HoloBackdropOuter", tex_backdrop, tint=(0.04, 0.76, 1.0), strength=2.6, alpha_mult=0.52)
    m_hi = make_alpha_tex_mat("M_FX_HoloBackdropInner", tex_backdrop, tint=(0.18, 0.88, 1.0), strength=3.2, alpha_mult=0.40)
    hud_piv = bpy.data.objects.new("FX_HoloBackdrop_Pivot", None)
    col_vfx.objects.link(hud_piv)
    hud_piv.location = Vector((-0.38, 0.88, 0.56))
    hud_piv.rotation_euler = (math.radians(90.0), 0.0, math.radians(38.0))  # faces camera cleanly!

    ho = make_quad("FX_HoloBackdrop_Outer", radius=1.12, mat=m_ho, col=col_vfx)
    hi = make_quad("FX_HoloBackdrop_Inner", radius=0.74, mat=m_hi, col=col_vfx)
    for hob, dz in ((ho, 0.0), (hi, -0.04)):
        hob.parent = hud_piv; hob.location = Vector((0, 0, dz)); hob.rotation_euler = (0, 0, 0)

    for f in sorted(set([1, 600] + list(range(1, 601, 8)))):
        sec = (f - 1) / FPS
        sc = 0.001 + 0.35 * smoothstep(480, 535, f) + 0.65 * smoothstep(538, 568, f)
        ho.scale = (sc, sc, 1.0); ho.rotation_euler = (0, 0, sec * 0.28)
        hi.scale = (sc, sc, 1.0); hi.rotation_euler = (0, 0, -sec * 0.52)
        for o in (ho, hi):
            o.keyframe_insert("scale", frame=f); o.keyframe_insert("rotation_euler", frame=f)

    key_alpha(m_ho, lambda f: 0.0 + 0.16 * smoothstep(485, 535, f) + 0.40 * smoothstep(538, 570, f), step=6)
    key_alpha(m_hi, lambda f: 0.0 + 0.12 * smoothstep(490, 538, f) + 0.32 * smoothstep(538, 570, f), step=6)

    # --- D. PHASE 7 CONTROLLED FINAL ENERGY BURST & SWEEPING GOLD/CYAN LIGHT TRAILS (Frames 541-600!) ---
    m_burst = make_glow_mat("M_FX_FinalBurst", color=(0.08, 0.86, 1.0), strength=5.6, alpha_mult=0.88)
    b_ring = make_torus("FX_FinalEnergyBurst_Ring", major_r=0.35, minor_r=0.015, segs=64, mat=m_burst, col=col_vfx,
                        loc=(0.0, 0.06, 0.28))
    for f in sorted(set([1, 600] + list(range(536, 594, 3)))):
        if f < 541 or f > 588:
            b_ring.scale = (0.0001, 0.0001, 0.0001)
        else:
            u = (f - 541) / 47.0
            sc = 0.30 + 3.6 * (u ** 0.68)
            b_ring.scale = (sc, sc, max(0.08, 1.0 - 0.8 * u))
        b_ring.keyframe_insert("scale", frame=f)
    key_alpha(m_burst, lambda f: 0.88 * bump(f, 540, 588), step=3)

    # Subtle glowing Cyan & Gold orbital energy trails wrapping the armored pig in Phase 7!
    m_tc = make_glow_mat("M_FX_HeroTrailCyan", color=(0.06, 0.84, 1.0), strength=4.2, alpha_mult=0.68)
    m_tg = make_glow_mat("M_FX_HeroTrailGold", color=(1.00, 0.68, 0.16), strength=3.8, alpha_mult=0.64)
    for nm, rad, arcd, wid, ztw, mt, loc, rdeg, spd in [
        ("FX_HeroTrail_Cyan_1", 0.62, 155, 0.020,  0.18, m_tc, (0.0, 0.08, 0.34), ( 15,  10,   0),  2.1),
        ("FX_HeroTrail_Cyan_2", 0.72, 140, 0.018, -0.22, m_tc, (0.0, 0.08, 0.46), (-14, -12, 130), -1.8),
        ("FX_HeroTrail_Gold_1", 0.66, 145, 0.018,  0.20, m_tg, (0.0, 0.08, 0.30), ( 20, -14,  65),  2.3),
        ("FX_HeroTrail_Gold_2", 0.76, 135, 0.016, -0.18, m_tg, (0.0, 0.08, 0.52), (-16,  14, 215), -1.6),
    ]:
        rb = make_arc_ribbon(nm, rad, arcd, wid, ztw, mt, col_vfx, loc=loc, rot_deg=rdeg)
        for f in sorted(set([1, 600] + list(range(1, 601, 6)))):
            sec = (f - 1) / FPS
            u = smoothstep(538, 566, f)
            sc = 0.001 + u
            rb.scale = (sc, sc, sc)
            rb.rotation_euler = (math.radians(rdeg[0]), math.radians(rdeg[1]), math.radians(rdeg[2]) + sec * spd)
            rb.keyframe_insert("scale", frame=f); rb.keyframe_insert("rotation_euler", frame=f)

    key_alpha(m_tc, lambda f: 0.68 * smoothstep(538, 566, f), step=4)
    key_alpha(m_tg, lambda f: 0.62 * smoothstep(538, 568, f), step=4)

    # Helmet Visor Ignition Star Glints (Frames 458-490 right as cyan helmet lights turn on!)
    m_vg = make_alpha_tex_mat("M_FX_VisorGlint", tex_spark, tint=(0.18, 0.90, 1.0), strength=6.5, alpha_mult=0.95)
    hb = arm.data.bones["Head"]
    hb_mat = arm.matrix_world @ hb.matrix_local @ Matrix.Translation((0.0, hb.length, 0.0))
    for sn, sx in (("L", -0.092), ("R", 0.092)):
        gl = make_quad(f"FX_VisorGlint_{sn}", radius=0.11, mat=m_vg, col=col_vfx,
                       loc=(sx, -0.375, 0.642), rot_deg=(82.0, 0.0, 0.0))
        mw = gl.matrix_world.copy()
        gl.parent = arm; gl.parent_type = "BONE"; gl.parent_bone = "Head"
        gl.matrix_parent_inverse = hb_mat.inverted() @ mw
        gl.location = (0, 0, 0); gl.rotation_euler = (0, 0, 0)
        for f in sorted(set([1, 600] + list(range(452, 498, 3)))):
            sc = max(0.0001, bump(f, 456, 492))
            gl.scale = (sc, sc, sc); gl.keyframe_insert("scale", frame=f)
    key_alpha(m_vg, lambda f: bump(f, 455, 494), step=3)

    print("Built 09_Energy_VFX (Reactor pulses, Blue electrical arcs, Rotating HUD rings, Final burst)!")


# ==============================================================================
# 3. 10_Animation_Controls — FIXED 3/4 CAMERA (1920x1080, 60 FPS) & NEUTRAL DARK GRAY STUDIO!
# ==============================================================================

def build_studio_and_fixed_camera(col_ctrl):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.12

    # Neutral Dark Gray Studio World (no distracting blue cast, no logos/text!)
    if not scene.world:
        scene.world = bpy.data.worlds.new("Studio_NeutralDarkGray_World")
    scene.world.use_nodes = True
    nt = scene.world.node_tree; nt.nodes.clear()
    wo = nt.nodes.new("ShaderNodeOutputWorld"); wo.location = (420, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (200, 0)
    bg.inputs["Strength"].default_value = 0.80
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-500, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-320, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-100, 0)
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.025, 0.027, 0.031, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45); e1.color = (0.048, 0.052, 0.060, 1.0)
    ramp.color_ramp.elements[-1].position = 1.0; ramp.color_ramp.elements[-1].color = (0.022, 0.024, 0.028, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], wo.inputs["Surface"])

    # Matte-Satin Neutral Dark Gray Studio Floor (subtle soft reflection, zero white floor streak!)
    mat_fl = bpy.data.materials.new("M_Studio_DarkGrayFloor")
    mat_fl.use_nodes = True
    bsdf = next(n for n in mat_fl.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.036, 0.038, 0.044, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.25

    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=18.0)
    me = bpy.data.meshes.new("Studio_DarkGrayFloor_Mesh"); bm.to_mesh(me); bm.free()
    fl = bpy.data.objects.new("Studio_DarkGrayFloor", me)
    col_ctrl.objects.link(fl); fl.location = (0.0, 0.0, -0.002); fl.data.materials.append(mat_fl)

    # Cinematic 4-Point Studio Lighting (high softboxes so floor stays silky clean!)
    for lname, loc, rot, en, col_rgb, sz in [
        ("Studio_KeyLight",    ( 2.2, -2.4, 2.8), (46, 0,  42), 340, (1.00, 0.97, 0.93), 2.4),
        ("Studio_FillLight",   (-2.4, -1.8, 2.0), (54, 0, -52), 165, (0.78, 0.88, 1.00), 2.6),
        ("Studio_RimCyan",     (-0.8,  2.6, 2.4), (126, 0, -18), 260, (0.35, 0.82, 1.00), 2.2),
        ("Studio_RimWarmGold", ( 2.0,  2.2, 2.2), (122, 0, 140), 150, (1.00, 0.78, 0.42), 1.8),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA"); ld.energy = en; ld.color = col_rgb; ld.size = sz
        lo = bpy.data.objects.new(lname, ld); lo.location = Vector(loc)
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        col_ctrl.objects.link(lo)

    # Dynamic Cyan Reactor Energy Point Light in front of chest!
    pl_d = bpy.data.lights.new("Studio_ReactorLight", type="POINT")
    pl_d.color = (0.08, 0.84, 1.0); pl_d.shadow_soft_size = 0.24
    pl_o = bpy.data.objects.new("Studio_ReactorLight", pl_d)
    pl_o.location = Vector((0.0, -0.50, 0.28))
    col_ctrl.objects.link(pl_o)
    for f in sorted(set([1, 600] + list(range(1, 601, 10)))):
        pl_d.energy = 8.0 + 38.0 * smoothstep(61, 120, f) - 14.0 * smoothstep(130, 240, f) + 55.0 * bump(f, 540, 585)
        pl_d.keyframe_insert("energy", frame=f)

    # STRICTLY FIXED THREE-QUARTER CAMERA (1920x1080, 60 FPS, Full-Body Framing, ZERO cuts, ZERO motion!)
    # Placed at front-right-3/4 (+X, -Y) so the pig looks heroically toward bottom-left-front —
    # EXACTLY matching the 3/4 hero angle in BOTH reference sheets!
    cam_d = bpy.data.cameras.new("Cam_Fixed_34_16x9")
    cam_d.lens = 48.0
    cam_o = bpy.data.objects.new("Cam_Fixed_34_16x9", cam_d)
    col_ctrl.objects.link(cam_o)
    target = Vector((0.02, 0.12, 0.44))
    cam_pos = Vector((1.88, -2.12, 0.78))
    cam_o.location = cam_pos
    cam_o.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o

    # Blender 5.3 Compositor Bloom (crisp threshold 1.65 so ONLY cyan lights glow!)
    ng = bpy.data.node_groups.get("IronPigMK85_Comp")
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("IronPigMK85_Comp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    scene.render.use_compositing = True
    if hasattr(ng, "interface"):
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers"); rl.location = (-300, 0)
    gl = ng.nodes.new("CompositorNodeGlare"); gl.location = (0, 0)
    out_n = ng.nodes.new("NodeGroupOutput"); out_n.location = (300, 0)
    for inp in gl.inputs:
        nm = inp.name.lower()
        if nm == "type": inp.default_value = "Bloom"
        elif nm == "quality": inp.default_value = "High"
        elif nm == "threshold": inp.default_value = 1.60
        elif nm == "strength": inp.default_value = 0.50
        elif nm == "size": inp.default_value = 0.56
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out_n.inputs["Image"])
    print("Built Neutral Dark Gray Studio + Fixed 3/4 1920x1080 60fps Camera + Blender 5.3 Bloom!")


def run_step3():
    bpy.ops.wm.open_mainfile(filepath=V2_ANIM_BLEND)
    col_part = bpy.data.collections["08_Nanotech_Particles"]
    col_vfx  = bpy.data.collections["09_Energy_VFX"]
    col_ctrl = bpy.data.collections["10_Animation_Controls"]

    build_nanotech_particles(col_part)
    build_energy_vfx(col_vfx)
    build_studio_and_fixed_camera(col_ctrl)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 600
    scene.frame_set(565)

    bpy.ops.wm.save_as_mainfile(filepath=MASTER_BLEND)
    print("Saved complete master scene:", MASTER_BLEND)


if __name__ == "__main__":
    run_step3()
