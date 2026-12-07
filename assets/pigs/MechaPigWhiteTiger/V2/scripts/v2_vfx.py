"""Native Blender VFX for the V2 transformer, all driven by Root_CTRL props (no baked particles):
12_VFX_Energy      seam light lines, joint glow rings, spine energy flow, holographic rings, floor shockwave
13_VFX_Electricity short branching arcs at the joints (two path variants per site, flickering)
14_VFX_Sparks      Geometry Nodes sparks at the joints (blue-white + a few warm), re-seeded every frame
15_VFX_Trails      energy ribbons behind the paws and the tail tip (RunTrail)
Props: EnergyPulse, Shockwave (0..1 progress), RunTrail, TransformAmount."""
import sys, importlib, math, random
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector, Matrix
import v2_lib as L
import v2_rig as R
import v2_parts_core as PC
import v2_torso as TO
import v2_legs as LG
import v2_head as HD
import v2_tail as TL
for m in (L, R, PC, TO, LG, HD, TL):
    importlib.reload(m)

arm = bpy.data.objects[R.ARM_NAME]
PROP = 'pose.bones["Root_CTRL"]["%s"]'
if 'Shockwave' not in arm.pose.bones['Root_CTRL']:
    R.add_prop(arm, 'Root_CTRL', 'Shockwave', 0.0, 0.0, 1.0, 'Floor shockwave progress (0 -> 1), keyed in actions')

S = R.build_skeleton()
TO.bones(S)
LG.bones(S)
HD.bones(S)
TL.bones(S)
S.resolve()
C = {k: bpy.data.collections[k] for k in ('12_VFX_Energy', '13_VFX_Electricity', '14_VFX_Sparks', '15_VFX_Trails')}
for c in C.values():
    L.clear_coll(c)
TAU = math.tau
ICE = L.hexcol('#65D9FF')
WHITE_E = L.hexcol('#DFFAFF')
WARM = (1.0, 0.55, 0.22, 1.0)


# ------------------------------------------------------------------ drivers
def drive(owner, path, expr, props, index=-1):
    fc = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
    d = fc.driver
    d.type = 'SCRIPTED'
    for v in list(d.variables):
        d.variables.remove(v)
    for name, prop in props:
        v = d.variables.new()
        v.name = name
        v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'OBJECT'
        v.targets[0].id = arm
        v.targets[0].data_path = PROP % prop
    d.expression = expr
    return fc


def vfx_mat(name, color, strength, alpha_expr, props, flow=False):
    """Emission mixed with transparency; mix factor driven. flow=True adds a travelling wave along local Y."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = color
    em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    fac = nt.nodes.new('ShaderNodeValue')
    fac.label = 'VFX_Alpha'
    drive(fac.outputs[0], 'default_value', alpha_expr, props)
    if flow:
        # travelling energy: 0.25 + 0.75 * wave(objectY * 30 - frame * 0.35)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])
        tm = nt.nodes.new('ShaderNodeValue')
        tm.label = 'Time'
        fc = tm.outputs[0].driver_add('default_value')
        fc.driver.type = 'SCRIPTED'
        fc.driver.expression = 'frame * 0.35'
        m1 = nt.nodes.new('ShaderNodeMath')
        m1.operation = 'MULTIPLY_ADD'
        m1.inputs[1].default_value = 30.0
        nt.links.new(sep.outputs['Y'], m1.inputs[0])
        nt.links.new(tm.outputs[0], m1.inputs[2])
        sn = nt.nodes.new('ShaderNodeMath')
        sn.operation = 'SINE'
        nt.links.new(m1.outputs[0], sn.inputs[0])
        rng = nt.nodes.new('ShaderNodeMapRange')
        rng.inputs['From Min'].default_value = -1.0
        rng.inputs['To Min'].default_value = 0.25
        nt.links.new(sn.outputs[0], rng.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        nt.links.new(rng.outputs[0], mul.inputs[0])
        nt.links.new(fac.outputs[0], mul.inputs[1])
        nt.links.new(mul.outputs[0], mix.inputs[0])
    else:
        nt.links.new(fac.outputs[0], mix.inputs[0])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    m.use_backface_culling = False
    return m


E, T_, SW, RT = ('e', 'EnergyPulse'), ('t', 'TransformAmount'), ('s', 'Shockwave'), ('r', 'RunTrail')
WIN = 'min(1, 6*t*(1-t))'          # 0 in pig and tiger rest forms, 1 through the middle of the transformation
M_SEAM = vfx_mat('M_VFX_Seam_Energy', ICE, 9.0, 'min(1, e*1.6) * (0.35 + 0.65*%s)' % WIN, [E, T_])
M_FLOW = vfx_mat('M_VFX_Energy_Flow', WHITE_E, 8.0, 'min(1, e*1.2) * %s' % WIN, [E, T_], flow=True)
M_RING = vfx_mat('M_VFX_Holo_Ring', ICE, 9.0, 'min(1, e*1.4) * %s * 0.85' % WIN, [E, T_])
M_SHOCK = vfx_mat('M_VFX_Shockwave', ICE, 10.0, 'sin(3.14159*s) * 0.9', [SW])
M_ARC = vfx_mat('M_VFX_Arc', WHITE_E, 16.0, 'min(1, e*1.5) * (%s + 0.6*sin(3.14159*s))' % WIN, [E, T_, SW])
M_SPARK = vfx_mat('M_VFX_Spark_Blue', WHITE_E, 14.0, '1', [])
M_WARM = vfx_mat('M_VFX_Spark_Warm', WARM, 10.0, '1', [])
M_TRAIL = vfx_mat('M_VFX_Run_Trail', ICE, 7.0, 'r * 0.8', [RT])

# existing light materials pulse with the energy
for mn, base, k in (('M_Ice_Blue_Glow', 3.0, 5.0), ('M_White_Energy', 5.0, 10.0), ('M_Eye_Ice_Blue', 3.0, 4.0)):
    m = bpy.data.materials[mn]
    em = [n for n in m.node_tree.nodes if n.type == 'EMISSION'][0]
    extra = ' + 6*sin(3.14159*s)' if 'Eye' in mn or 'Energy' in mn else ''
    drive(em.inputs['Strength'], 'default_value', '%g + %g*e%s' % (base, k, extra), [E, SW])


def obj(name, geo, coll, mat, bone=None, space='T'):
    if bone and space in ('T', 'P'):
        b = S.bones[bone]
        geo.transform((b.T if space == 'T' else b.P).inverted())
    ob = L.make_obj(name, geo, C[coll], [mat], smooth=True)
    ob.visible_shadow = False
    if bone:
        L.parent_to_bone(ob, arm, bone, S.bones[bone].P)
    else:
        ob.parent = arm
    return ob


def polyline_tube(pts, r, g=None, mat=0):
    g = g or L.Geo()
    for a, b in zip(pts, pts[1:]):
        v, f = L.tube(tuple(a), tuple(b), r, n=6, cap0='flat', cap1='flat')
        g.add(v, f, mat)
    return g


# ------------------------------------------------------------------ 12 energy: band seams (tiger space), joint rings, spine flow
bands = [('Spine_05', -0.255, 0.205, 0.215), ('Spine_04', -0.115, 0.192, 0.200), ('Spine_03', 0.025, 0.179, 0.186),
         ('Spine_02', 0.165, 0.166, 0.172)]
for k, (bn, y0, rx, rz) in enumerate(bands):
    zc = TO.tiger_axis(y0 + 0.09) - 0.035 - 0.012 * (3 - k) / 3
    pts = []
    for i in range(41):
        v = -2.25 + 4.5 * i / 40
        s, c = math.sin(v), math.cos(v)
        pts.append(Vector((rx * 1.004 * math.copysign(abs(s) ** (2 / 2.3), s), y0 + 0.004,
                           zc + rz * 1.004 * math.copysign(abs(c) ** (2 / 2.3), c))))
    obj('VFX_Seam_Band_%d' % (k + 1), polyline_tube(pts, 0.0045), '12_VFX_Energy', M_SEAM, bn, 'T')
for lg in ('FL', 'FR', 'RL', 'RR'):
    for seg, rr in (('Upper', 0.075 if lg[0] == 'F' else 0.088), ('Lower', 0.064)):
        sx = 1 if lg[1] == 'L' else -1
        ring = [Vector((0.058 * sx, math.cos(TAU * i / 32) * rr * 0.62, math.sin(TAU * i / 32) * rr * 0.62)) for i in range(33)]
        obj('VFX_Joint_Glow_%s_%s' % (lg, seg), polyline_tube(ring, 0.0048), '12_VFX_Energy', M_SEAM,
            'Leg_%s_%s' % (lg, seg), 'L')
for i in range(1, 6):
    n = 'Spine_%02d' % i
    b = S.bones[n]
    nxt = S.bones['Chest_CTRL' if i == 5 else 'Spine_%02d' % (i + 1)]
    lt = (nxt.T.translation - b.T.translation).length
    g = L.Geo()
    for sx in (1, -1):
        v, f = L.tube((0.032 * sx, 0.0, -0.06), (0.032 * sx, lt, -0.06), 0.0045, n=8)
        g.add(v, f)
    obj('VFX_Spine_Energy_Flow_%02d' % i, g, '12_VFX_Energy', M_FLOW, n, 'L')

# holographic rings: thin segmented circles that rise, rotate and fade during the transformation
for k in range(3):
    g = L.Geo()
    r0 = 0.52 - 0.05 * k
    nseg = 48
    for i in range(nseg):
        if i % 6 == 5:
            continue                                     # segment gaps
        a0, a1 = TAU * i / nseg, TAU * (i + 0.82) / nseg
        pts = [Vector((math.cos(a0 + (a1 - a0) * j / 4) * r0, math.sin(a0 + (a1 - a0) * j / 4) * r0, 0)) for j in range(5)]
        polyline_tube(pts, 0.0042, g)
        if i % 12 == 0:                                  # small tick marks
            polyline_tube([Vector((math.cos(a0) * (r0 - 0.018), math.sin(a0) * (r0 - 0.018), 0)),
                           Vector((math.cos(a0) * (r0 + 0.018), math.sin(a0) * (r0 + 0.018), 0))], 0.003, g)
    ob = obj('VFX_Holo_Ring_%d' % (k + 1), g, '12_VFX_Energy', M_RING)
    ob.location = (0, 0.05, 0.2)
    drive(ob, 'location', '(0.12 + 0.2*%d) * (0.65 + 0.75*t) + 0.03*sin(frame*0.06 + %d)' % (k, k * 2), [T_], 2)
    drive(ob, 'rotation_euler', 'frame * %g' % (0.025 * (1 if k % 2 == 0 else -1) * (1 + 0.3 * k)), [], 2)
    for ax in range(2):
        drive(ob, 'scale', '0.8 + 0.45*t', [T_], ax)

# floor shockwave: two expanding rings
for k, (w, delay) in enumerate(((0.035, 0.0), (0.018, 0.18))):
    g = L.Geo()
    n = 96
    verts, faces = [], []
    for i in range(n):
        a = TAU * i / n
        verts += [(math.cos(a) * (1 - w), math.sin(a) * (1 - w), 0), (math.cos(a), math.sin(a), 0)]
    for i in range(n):
        j = (i + 1) % n
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    g.add(verts, faces)
    ob = obj('VFX_Floor_Shockwave_%d' % (k + 1), g, '12_VFX_Energy', M_SHOCK)
    ob.location = (0, 0.05, 0.004 + 0.001 * k)
    for ax in range(2):
        drive(ob, 'scale', '0.2 + 2.0*max(0, min(1, (s - %g)/(1 - %g)))' % (delay, delay), [SW], ax)

# ------------------------------------------------------------------ 13 electricity: short branching arcs at joints
rnd = random.Random(7)


def arc_geo(a, b, seed, branches=2, jag=0.012):
    rr = random.Random(seed)
    a, b = Vector(a), Vector(b)
    pts = [a]
    n = 7
    d = (b - a)
    side = d.cross(Vector((0.3, 0.2, 1))).normalized()
    up = d.cross(side).normalized()
    for i in range(1, n):
        t = i / n
        p = a + d * t + side * rr.uniform(-jag, jag) + up * rr.uniform(-jag, jag)
        pts.append(p)
    pts.append(b)
    g = polyline_tube(pts, 0.0026)
    for _ in range(branches):
        i = rr.randint(2, n - 2)
        q = pts[i]
        br = [q]
        dirv = (d.normalized() * 0.5 + side * rr.uniform(-1, 1) + up * rr.uniform(-1, 1)).normalized()
        for j in range(3):
            q = q + dirv * d.length * 0.12 + side * rr.uniform(-jag, jag) * 0.6
            br.append(q)
        polyline_tube(br, 0.0018, g)
    return g


sites = [('Chest_CTRL', (0.17, 0.02, -0.06), (0.21, -0.06, 0.04)), ('Chest_CTRL', (-0.17, 0.02, -0.06), (-0.21, -0.06, 0.04)),
         ('Pelvis_CTRL', (0.16, -0.02, -0.05), (0.2, 0.06, 0.05)), ('Pelvis_CTRL', (-0.16, -0.02, -0.05), (-0.2, 0.06, 0.05)),
         ('Neck_CTRL', (0.09, 0.0, -0.06), (0.12, 0.08, 0.0)), ('Neck_CTRL', (-0.09, 0.0, -0.06), (-0.12, 0.08, 0.0)),
         ('Leg_FL_Lower', (0.07, 0.0, 0.03), (0.075, 0.09, -0.02)), ('Leg_FR_Lower', (-0.07, 0.0, 0.03), (-0.075, 0.09, -0.02)),
         ('Leg_RL_Lower', (0.07, 0.0, -0.03), (0.075, 0.09, 0.02)), ('Leg_RR_Lower', (-0.07, 0.0, -0.03), (-0.075, 0.09, 0.02)),
         ('Spine_03', (0.0, -0.02, -0.17), (0.08, 0.1, -0.14)), ('Spine_03', (0.0, -0.02, -0.17), (-0.08, 0.1, -0.14))]
for i, (bn, a, b) in enumerate(sites):
    for var in range(2):
        g = arc_geo(a, b, seed=i * 13 + var * 101, branches=2 if var == 0 else 1)
        ob = obj('VFX_Arc_%02d_%s' % (i + 1, 'ab'[var]), g, '13_VFX_Electricity', M_ARC, bn, 'L')
        # rapidly changing paths: the two variants flicker out of phase (see object colour driver below)
        ob['flicker'] = (2.3 + 0.37 * i, i, var)
# visibility flicker without Python: per-object alpha through the object colour (Object Info in the arc material)
mn = M_ARC.node_tree
oi = mn.nodes.new('ShaderNodeObjectInfo')
fac_node = [n for n in mn.nodes if n.type == 'VALUE' and n.label == 'VFX_Alpha'][0]
mx = [n for n in mn.nodes if n.type == 'MIX_SHADER'][0]
mul = mn.nodes.new('ShaderNodeMath')
mul.operation = 'MULTIPLY'
mn.links.new(fac_node.outputs[0], mul.inputs[0])
sepc = mn.nodes.new('ShaderNodeSeparateColor')
mn.links.new(oi.outputs['Color'], sepc.inputs[0])
mn.links.new(sepc.outputs[0], mul.inputs[1])
mn.links.new(mul.outputs[0], mx.inputs[0])
for ob in C['13_VFX_Electricity'].objects:
    fr, ph, var = ob['flicker']
    ob.color = (1, 1, 1, 1)
    drive(ob, 'color', 'max(0, min(1, (%ssin(frame*%.2f + %d) - 0.1) * 4))' % ('' if var == 0 else '-', fr, ph), [], 0)

# ------------------------------------------------------------------ 14 sparks (Geometry Nodes, re-seeded each frame)
def spark_tree():
    name = 'GN_VFX_Sparks'
    ng = bpy.data.node_groups.get(name)
    if ng:
        bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    dens = N.new('ShaderNodeValue')
    dens.label = 'Spark_Density'
    drive(dens.outputs[0], 'default_value', '(min(1, e*1.3)*min(1, 6*t*(1-t)) + 0.5*sin(3.14159*s) + 0.35*r) * 4000',
          [E, T_, SW, RT])
    tm = N.new('GeometryNodeInputSceneTime')
    dist = N.new('GeometryNodeDistributePointsOnFaces')
    ng.links.new(gi.outputs[0], dist.inputs['Mesh'])
    ng.links.new(dens.outputs[0], dist.inputs['Density'])
    f2i = N.new('FunctionNodeFloatToInt')
    ng.links.new(tm.outputs['Frame'], f2i.inputs[0])
    ng.links.new(f2i.outputs[0], dist.inputs['Seed'])
    rv = N.new('FunctionNodeRandomValue')
    rv.data_type = 'FLOAT'
    rv.inputs['Min'].default_value = 0.0
    rv.inputs['Max'].default_value = 0.09
    ng.links.new(f2i.outputs[0], rv.inputs['Seed'])
    sc_ = N.new('ShaderNodeVectorMath')
    sc_.operation = 'SCALE'
    ng.links.new(dist.outputs['Normal'], sc_.inputs[0])
    ng.links.new(rv.outputs[0], sc_.inputs['Scale'])
    sp = N.new('GeometryNodeSetPosition')
    ng.links.new(dist.outputs['Points'], sp.inputs['Geometry'])
    ng.links.new(sc_.outputs[0], sp.inputs['Offset'])
    cube = N.new('GeometryNodeMeshCube')
    cube.inputs['Size'].default_value = (0.0035, 0.0035, 0.016)
    rot = N.new('FunctionNodeAlignRotationToVector')
    rot.axis = 'Z'
    ng.links.new(dist.outputs['Normal'], rot.inputs['Vector'])
    pick = N.new('FunctionNodeRandomValue')
    pick.data_type = 'BOOLEAN'
    pick.inputs['Probability'].default_value = 0.78
    ng.links.new(f2i.outputs[0], pick.inputs['Seed'])
    outs = []
    for invert, mat in ((False, M_SPARK), (True, M_WARM)):
        sel = pick.outputs[0]
        if invert:
            nb = N.new('FunctionNodeBooleanMath')
            nb.operation = 'NOT'
            ng.links.new(pick.outputs[0], nb.inputs[0])
            sel = nb.outputs[0]
        iop = N.new('GeometryNodeInstanceOnPoints')
        ng.links.new(sp.outputs[0], iop.inputs['Points'])
        ng.links.new(sel, iop.inputs['Selection'])
        ng.links.new(cube.outputs[0], iop.inputs['Instance'])
        ng.links.new(rot.outputs[0], iop.inputs['Rotation'])
        sm = N.new('GeometryNodeSetMaterial')
        sm.inputs['Material'].default_value = mat
        ng.links.new(iop.outputs[0], sm.inputs['Geometry'])
        outs.append(sm)
    j = N.new('GeometryNodeJoinGeometry')
    for sm in outs:
        ng.links.new(sm.outputs[0], j.inputs[0])
    ng.links.new(j.outputs[0], go.inputs[0])
    return ng


NG = spark_tree()
# small emitter beads only at the locks, pistons and joints (not a body-wide aura)
emit_sites = [('Chest_CTRL', [(0.17, 0.02, -0.06), (-0.17, 0.02, -0.06)], 0.03),
              ('Pelvis_CTRL', [(0.16, -0.02, -0.05), (-0.16, -0.02, -0.05)], 0.03),
              ('Neck_CTRL', [(0.09, 0.0, -0.06), (-0.09, 0.0, -0.06)], 0.025),
              ('Leg_FL_Lower', [(0.065, 0.0, 0.02)], 0.022), ('Leg_FR_Lower', [(-0.065, 0.0, 0.02)], 0.022),
              ('Leg_RL_Lower', [(0.065, 0.0, -0.02)], 0.022), ('Leg_RR_Lower', [(-0.065, 0.0, -0.02)], 0.022)]
for i, (bn, cs, r) in enumerate(emit_sites):
    g = L.Geo()
    for c in cs:
        v, f = L.superellipsoid(r, r, r, 2.0, 2.0, 10, 5)
        v = [(x + c[0], y + c[1], z + c[2]) for x, y, z in v]
        g.add(v, f)
    ob = obj('VFX_Spark_Emitter_%s' % bn, g, '14_VFX_Sparks', M_SPARK, bn, 'L')
    md = ob.modifiers.new('Sparks', 'NODES')
    md.node_group = NG
    ob.visible_shadow = False

# ------------------------------------------------------------------ 15 trails: ribbons behind the paws + tail tip
def ribbon(length, width, back_axis=Vector((0, -1, 0)), up=Vector((0, 0, 1)), n=10):
    g = L.Geo()
    side = back_axis.cross(up).normalized()
    verts, faces = [], []
    for i in range(n + 1):
        t = i / n
        w = width * (1 - t) ** 0.8
        c = back_axis * length * t
        verts += [tuple(c + side * w), tuple(c - side * w)]
    for i in range(n):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    g.add(verts, faces)
    return g


for lg in ('FL', 'FR', 'RL', 'RR'):
    g = ribbon(0.28, 0.016, Vector((0, -1, 0)), Vector((0, 0, -1)))
    g.transform(Matrix.Translation((0, 0.0, -0.03)))
    obj('VFX_Run_Trail_%s' % lg, g, '15_VFX_Trails', M_TRAIL, 'Leg_%s_Paw' % lg, 'L')
g = ribbon(0.35, 0.014, Vector((0, -1, 0)), Vector((0, 0, 1)))
obj('VFX_Run_Trail_Tail', g, '15_VFX_Trails', M_TRAIL, 'Tail_14', 'L')

# mechanism tidy: the pig back light strip slides down into the spine channel as the saddle halves open
strip = bpy.data.objects['FX_Pig_Back_Light_Strip']
drive(strip, 'delta_location', '-0.095 * min(1, max(0, (t - 0.15) / 0.5))', [T_], 2)

# drivers created before a referenced property existed keep a stale 'invalid' flag: re-set the expression to refresh
for idb in [m.node_tree for m in bpy.data.materials if m.node_tree] + list(bpy.data.objects) + list(bpy.data.node_groups):
    ad = getattr(idb, 'animation_data', None)
    if ad:
        for d in ad.drivers:
            if not d.driver.is_valid:
                d.driver.expression = d.driver.expression
bpy.context.view_layer.update()
print('vfx', {k: len(c.objects) for k, c in C.items()})
