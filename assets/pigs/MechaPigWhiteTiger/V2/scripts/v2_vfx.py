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

# ------------------------------------------------------------------ round 3 extra VFX (user: "add cool effects")
# light pillar, hex shield lattice, rotating floor sigil, rising energy motes, energy burst, roar sonic rings, eye flares
def vfx_mat_fx(name, color, strength, alpha_expr, props, wave=None, objcolor=False):
    """Emission over transparency. alpha = driven factor * vertex attribute 'fade' (soft edges)
    [* (0.3 + 0.7 * wave)] [* object colour R]. wave = (axis 'X'/'Y'/'Z', frequency, speed)."""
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
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_type = 'GEOMETRY'
    at.attribute_name = 'fade'
    cur = nt.nodes.new('ShaderNodeMath')
    cur.operation = 'MULTIPLY'
    nt.links.new(fac.outputs[0], cur.inputs[0])
    nt.links.new(at.outputs['Fac'], cur.inputs[1])
    if wave:
        axis, freq, speed = wave
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])
        tm = nt.nodes.new('ShaderNodeValue')
        fc = tm.outputs[0].driver_add('default_value')
        fc.driver.type = 'SCRIPTED'
        fc.driver.expression = 'frame * %g' % speed
        m1 = nt.nodes.new('ShaderNodeMath')
        m1.operation = 'MULTIPLY_ADD'
        m1.inputs[1].default_value = freq
        nt.links.new(sep.outputs[axis], m1.inputs[0])
        nt.links.new(tm.outputs[0], m1.inputs[2])
        sn = nt.nodes.new('ShaderNodeMath')
        sn.operation = 'SINE'
        nt.links.new(m1.outputs[0], sn.inputs[0])
        rng = nt.nodes.new('ShaderNodeMapRange')
        rng.inputs['From Min'].default_value = -1.0
        rng.inputs['To Min'].default_value = 0.3
        nt.links.new(sn.outputs[0], rng.inputs['Value'])
        m2 = nt.nodes.new('ShaderNodeMath')
        m2.operation = 'MULTIPLY'
        nt.links.new(cur.outputs[0], m2.inputs[0])
        nt.links.new(rng.outputs[0], m2.inputs[1])
        cur = m2
    if objcolor:
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        sc_ = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(oi.outputs['Color'], sc_.inputs[0])
        m3 = nt.nodes.new('ShaderNodeMath')
        m3.operation = 'MULTIPLY'
        nt.links.new(cur.outputs[0], m3.inputs[0])
        nt.links.new(sc_.outputs[0], m3.inputs[1])
        cur = m3
    cl = nt.nodes.new('ShaderNodeClamp')
    nt.links.new(cur.outputs[0], cl.inputs[0])
    nt.links.new(cl.outputs[0], mix.inputs[0])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    m.use_backface_culling = False
    return m


def fx_obj(name, geo, fade, coll, mat, bone=None, space='T'):
    ob = obj(name, geo, coll, mat, bone, space)
    a = ob.data.attributes.new('fade', 'FLOAT', 'POINT')
    a.data.foreach_set('value', fade)
    ob.data.update()
    return ob


SURGE = 'min(1, e*1.3) * %s' % WIN                       # mid-transformation energy
BURST = 'sin(3.14159*s)'                                  # shockwave pulse (end of transform, roar)
M_PILLAR = vfx_mat_fx('M_VFX_Light_Pillar', ICE, 4.0, '0.22 * ' + SURGE, [E, T_], wave=('Z', 14.0, -0.30))
M_SHIELD = vfx_mat_fx('M_VFX_Hex_Shield', ICE, 7.0, '(0.5 * %s + 0.15 * %s)' % (SURGE, BURST), [E, T_, SW],
                      wave=('Z', 9.0, 0.22))
M_SIGIL = vfx_mat_fx('M_VFX_Floor_Sigil', ICE, 8.0, 'max(0.9 * %s, 0.8 * %s)' % (SURGE, BURST), [E, T_, SW])
M_MOTE = vfx_mat('M_VFX_Energy_Mote', WHITE_E, 12.0, '1', [])
M_BURST = vfx_mat_fx('M_VFX_Energy_Burst', ICE, 9.0, '0.7 * (1 - s) ** 3 * min(1, s * 12) * (s > 0.01)', [SW])
M_ROAR = vfx_mat_fx('M_VFX_Roar_Ring', ICE, 12.0, '1', [], objcolor=True)
M_FLARE = vfx_mat_fx('M_VFX_Eye_Flare', WHITE_E, 22.0,
                     'min(1, max(0, (t - 0.85) * 6.7)) * (0.45 + 0.25*sin(frame*0.21) + 0.6*e) + 0.9*%s' % BURST,
                     [T_, E, SW])

# light pillar: open cylinder of light rising from the floor, soft at the top, energy bands travel upward
g, fade = L.Geo(), []
n, rows, R0, H = 64, 12, 0.78, 2.1
verts, faces = [], []
for j in range(rows + 1):
    z = H * j / rows
    for i in range(n):
        a = TAU * i / n
        verts.append((math.cos(a) * R0 * 0.9, math.sin(a) * R0 * 1.25, z))
        fade.append((1 - j / rows) ** 1.6)
for j in range(rows):
    for i in range(n):
        k0, k1 = j * n + i, j * n + (i + 1) % n
        faces.append((k0, k1, k1 + n, k0 + n))
g.add(verts, faces)
ob = fx_obj('VFX_Light_Pillar', g, fade, '12_VFX_Energy', M_PILLAR)
ob.location = (0, 0.05, 0.0)

# hex shield lattice: geodesic dome of thin glowing struts around the body, scanning band, flares with the shockwave
import bmesh
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges]
bm.free()
g, fade = L.Geo(), []
for a, b in edges:
    if a.z < -0.05 and b.z < -0.05:
        continue
    pa = Vector((a.x * 0.92, a.y * 1.38, a.z * 1.0))
    pb = Vector((b.x * 0.92, b.y * 1.38, b.z * 1.0))
    v, f = L.tube(tuple(pa), tuple(pb), 0.0022, n=5, cap0='flat', cap1='flat')
    g.add(v, f)
    fade += [min(1.0, 0.25 + max(0.0, p[2]) * 1.2) for p in v]
ob = fx_obj('VFX_Hex_Shield', g, fade, '12_VFX_Energy', M_SHIELD)
ob.location = (0, 0.05, 0.02)
for ax in range(3):
    drive(ob, 'scale', '0.85 + 0.25*t + 0.08*sin(3.14159*s)', [T_, SW], ax)
drive(ob, 'rotation_euler', 'frame * 0.004', [], 2)

# floor sigil: rotating tech rune circle (rings, spokes, circuit ticks, inner hexagon)
g, fade = L.Geo(), []


def flat_ring(r, w, n=128, a0=0.0, a1=TAU, gaps=0, f=1.0):
    vv, ff = [], []
    segs = n
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * i / segs
        vv += [(math.cos(a) * (r - w), math.sin(a) * (r - w), 0), (math.cos(a) * r, math.sin(a) * r, 0)]
    for i in range(segs):
        if gaps and (i * gaps // segs) % 2 == 1:
            continue
        ff.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    o = len(g.v)
    g.add(vv, ff)
    fade.extend([f] * len(vv))


flat_ring(1.05, 0.012)
flat_ring(0.98, 0.030, gaps=24, f=0.8)
flat_ring(0.80, 0.008)
flat_ring(0.62, 0.018, gaps=12, f=0.9)
flat_ring(0.42, 0.010)
for k in range(24):                                       # radial circuit ticks
    a = TAU * k / 24
    r0, r1 = (0.82, 0.96) if k % 2 == 0 else (0.82, 0.90)
    d, s_ = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    w = 0.006
    p = [d * r0 + s_ * w, d * r0 - s_ * w, d * r1 - s_ * w, d * r1 + s_ * w]
    g.add([tuple(q) for q in p], [(0, 1, 2, 3)])
    fade.extend([0.9] * 4)
for k in range(6):                                        # inner hexagon
    a0, a1 = TAU * k / 6, TAU * (k + 1) / 6
    pa, pb = Vector((math.cos(a0), math.sin(a0), 0)) * 0.58, Vector((math.cos(a1), math.sin(a1), 0)) * 0.58
    dn = (pb - pa).normalized()
    nn = Vector((-dn.y, dn.x, 0)) * 0.006
    g.add([tuple(pa + nn), tuple(pa - nn), tuple(pb - nn), tuple(pb + nn)], [(0, 1, 2, 3)])
    fade.extend([1.0] * 4)
ob = fx_obj('VFX_Floor_Sigil', g, fade, '12_VFX_Energy', M_SIGIL)
ob.location = (0, 0.05, 0.006)
drive(ob, 'rotation_euler', 'frame * 0.012', [], 2)
for ax in range(2):
    drive(ob, 'scale', '0.75 + 0.45*t + 0.25*sin(3.14159*s)', [T_, SW], ax)


# rising energy motes (Geometry Nodes): points on a floor disc drift upward and shrink, density follows the surge
def mote_tree():
    name = 'GN_VFX_Motes'
    ng = bpy.data.node_groups.get(name)
    if ng:
        bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    dens = N.new('ShaderNodeValue')
    drive(dens.outputs[0], 'default_value', '(%s + 0.6*%s) * 260' % (SURGE, BURST), [E, T_, SW])
    dist = N.new('GeometryNodeDistributePointsOnFaces')
    dist.inputs['Seed'].default_value = 11
    ng.links.new(gi.outputs[0], dist.inputs['Mesh'])
    ng.links.new(dens.outputs[0], dist.inputs['Density'])
    rv = N.new('FunctionNodeRandomValue')
    rv.data_type = 'FLOAT'
    rv.inputs['Seed'].default_value = 3
    tm = N.new('GeometryNodeInputSceneTime')
    sp_ = N.new('ShaderNodeMath')
    sp_.operation = 'MULTIPLY_ADD'                          # frame * 0.011 + random
    sp_.inputs[1].default_value = 0.011
    ng.links.new(tm.outputs['Frame'], sp_.inputs[0])
    ng.links.new(rv.outputs[0], sp_.inputs[2])
    fr = N.new('ShaderNodeMath')
    fr.operation = 'FRACT'
    ng.links.new(sp_.outputs[0], fr.inputs[0])
    hz = N.new('ShaderNodeMath')
    hz.operation = 'MULTIPLY'
    hz.inputs[1].default_value = 1.7
    ng.links.new(fr.outputs[0], hz.inputs[0])
    sw_ = N.new('ShaderNodeMath')                           # sideways sway
    sw_.operation = 'SINE'
    m6 = N.new('ShaderNodeMath')
    m6.operation = 'MULTIPLY'
    m6.inputs[1].default_value = 9.0
    ng.links.new(sp_.outputs[0], m6.inputs[0])
    ng.links.new(m6.outputs[0], sw_.inputs[0])
    m7 = N.new('ShaderNodeMath')
    m7.operation = 'MULTIPLY'
    m7.inputs[1].default_value = 0.03
    ng.links.new(sw_.outputs[0], m7.inputs[0])
    cmb = N.new('ShaderNodeCombineXYZ')
    ng.links.new(m7.outputs[0], cmb.inputs['X'])
    ng.links.new(hz.outputs[0], cmb.inputs['Z'])
    setp = N.new('GeometryNodeSetPosition')
    ng.links.new(dist.outputs['Points'], setp.inputs['Geometry'])
    ng.links.new(cmb.outputs[0], setp.inputs['Offset'])
    ico = N.new('GeometryNodeMeshIcoSphere')
    ico.inputs['Radius'].default_value = 0.008
    ico.inputs['Subdivisions'].default_value = 1
    shrink = N.new('ShaderNodeMath')
    shrink.operation = 'SUBTRACT'
    shrink.inputs[0].default_value = 1.0
    ng.links.new(fr.outputs[0], shrink.inputs[1])
    iop = N.new('GeometryNodeInstanceOnPoints')
    ng.links.new(setp.outputs[0], iop.inputs['Points'])
    ng.links.new(ico.outputs['Mesh'], iop.inputs['Instance'])
    ng.links.new(shrink.outputs[0], iop.inputs['Scale'])
    sm = N.new('GeometryNodeSetMaterial')
    sm.inputs['Material'].default_value = M_MOTE
    ng.links.new(iop.outputs[0], sm.inputs['Geometry'])
    ng.links.new(sm.outputs[0], go.inputs[0])
    return ng


g = L.Geo()
vv, ff = [(0, 0, 0)], []
for i in range(48):
    a = TAU * i / 48
    vv.append((math.cos(a) * 0.85, math.sin(a) * 1.15, 0))
for i in range(48):
    ff.append((0, 1 + i, 1 + (i + 1) % 48))
g.add(vv, ff)
ob = obj('VFX_Energy_Motes', g, '14_VFX_Sparks', M_MOTE)
ob.location = (0, 0.05, 0.0)
md = ob.modifiers.new('Motes', 'NODES')
md.node_group = mote_tree()

# energy burst: wire sphere that blasts outward with the shockwave (end of transformation, roar)
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=10, radius=1.0)
edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges]
bm.free()
g, fade = L.Geo(), []
for a, b in edges:
    v, f = L.tube(tuple(a), tuple(b), 0.0022, n=4, cap0='flat', cap1='flat')
    g.add(v, f)
    fade += [0.35 + 0.65 * abs(p[2]) ** 0.5 for p in v]
ob = fx_obj('VFX_Energy_Burst', g, fade, '12_VFX_Energy', M_BURST)
ob.location = (0, 0.0, 0.5)
for ax in range(3):
    drive(ob, 'scale', '0.3 + 2.6 * s ** 0.5', [SW], ax)

# roar sonic rings: three rings fired out of the mouth (Head_CTRL), growing and fading as they travel
hb = S.bones['Head_CTRL']
for k in range(3):
    g, fade = L.Geo(), []
    n = 64
    vv, ff = [], []
    for i in range(n):
        a = TAU * i / n
        for rr, fz in ((0.86, 0.0), (1.0, 1.0), (1.14, 0.0)):
            vv.append((math.cos(a) * rr, 0.0, math.sin(a) * rr * 0.8))
            fade.append(fz)
    for i in range(n):
        j = (i + 1) % n
        for q in range(2):
            ff.append((3 * i + q, 3 * i + q + 1, 3 * j + q + 1, 3 * j + q))
    g.add(vv, ff)
    # authored in Head_CTRL bone space (Y = forward out of the mouth); the pig rest frame maps to the tiger head
    ob = fx_obj('VFX_Roar_Ring_%d' % (k + 1), g, fade, '12_VFX_Energy', M_ROAR, 'Head_CTRL', 'L')
    p = 'max(0, min(1, (s - %g) * 1.8))' % (0.12 * k)
    # delta offsets are in the rest (pig) frame: head forward = world -Y there
    drive(ob, 'delta_location', '-(0.20 + 1.30 * %s)' % p, [SW], 1)
    drive(ob, 'delta_location', '-0.11', [], 2)
    for ax in range(3):
        drive(ob, 'delta_scale', '0.12 + 0.75 * %s' % p, [SW], ax)
    ob.color = (1, 1, 1, 1)
    drive(ob, 'color', 'sin(3.14159 * %s) * (t > 0.95)' % p, [SW, T_], 0)

# eye flares: anamorphic star streaks on the tiger eyes (crossed soft quads, visible from any angle)
sk = bpy.data.objects['Head_Skull_Core']
eye_slot = [i for i, s_ in enumerate(sk.material_slots) if s_.material and 'Eye' in s_.material.name]
for side in (1, -1):
    pts = [sk.matrix_basis @ sk.data.vertices[vi].co for pl in sk.data.polygons if pl.material_index in eye_slot
           for vi in pl.vertices]
    pts = [p_ for p_ in pts if p_.x * side > 0]
    if not pts:
        continue
    c = sum(pts, Vector()) / len(pts)
    c = c + Vector((0, -0.012, 0))
    g, fade = L.Geo(), []
    for (ax1, l1), (ax2, l2) in (((0, 0.20), (2, 0.010)), ((0, 0.20), (1, 0.010)), ((2, 0.07), (0, 0.008)),
                                 ((2, 0.07), (1, 0.008))):
        e1, e2 = Vector((0, 0, 0)), Vector((0, 0, 0))
        e1[ax1], e2[ax2] = l1, l2
        vv = [c - e1 + e2 * 0, c - e2, c + e2, c + e1, c]
        # fan: tip-, centre-low, centre-high, tip+ ; soft at the tips
        g.add([tuple(c - e1), tuple(c - e2), tuple(c + e1), tuple(c + e2)], [(0, 1, 2, 3)])
        fade += [0.0, 1.0, 0.0, 1.0]
    v, f = L.superellipsoid(0.016, 0.016, 0.016, 2.0, 2.0, 10, 6)
    g.add([tuple(Vector(q) + c) for q in v], f)
    fade += [1.0] * len(v)
    fx_obj('VFX_Eye_Flare_%s' % ('L' if side > 0 else 'R'), g, fade, '12_VFX_Energy', M_FLARE, 'Head_CTRL', 'P')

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
