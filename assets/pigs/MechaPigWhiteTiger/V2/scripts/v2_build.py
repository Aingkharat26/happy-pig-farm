"""Master build: skeleton + rig + drivers + all parts + ground lock + studio lighting (live Blender)."""
import sys, importlib, math, time
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
import numpy as np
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

t0 = time.time()
V2_BLEND = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\Mecha_Pig_White_Tiger_Transformer_V2.blend"

# ---------------------------------------------------------------- skeleton
S = R.build_skeleton()
TO.bones(S)
LG.bones(S)
HD.bones(S)
TL.bones(S)
S.resolve()

# ---------------------------------------------------------------- clean previous build
PART_COLLS = {'core': '02_Shared_Mechanical_Core', 'head': '03_Head_Mechanisms', 'torso': '04_Torso_Armor',
              'shoulder': '05_Shoulder_Armor', 'front': '06_Front_Leg_Mechanisms', 'rear': '07_Rear_Leg_Mechanisms',
              'paw': '08_Paw_And_Claw_Mechanisms', 'tail': '09_Tail_Mechanisms'}
for cn in list(PART_COLLS.values()) + ['19_Validation']:
    L.clear_coll(bpy.data.collections[cn])
armc = bpy.data.collections['10_Armature']
for o in list(armc.all_objects):
    if o.type == 'ARMATURE':
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

# ---------------------------------------------------------------- armature + properties + drivers
wg = L.get_coll('WGT_Control_Shapes', armc)
W = R.ensure_widgets(wg)
arm = R.build_armature(S, armc, W)
R.add_prop(arm, 'Root_CTRL', 'TransformAmount', 0.0, 0.0, 1.0, 'Pig (0) -> White Tiger (1). Drives every MCH_TF bone')
R.add_prop(arm, 'Root_CTRL', 'EnergyPulse', 0.0, 0.0, 1.0, 'VFX intensity: seam energy, arcs, sparks, rings')
R.add_prop(arm, 'Root_CTRL', 'RunTrail', 0.0, 0.0, 1.0, 'Run / sprint energy trails')
R.add_prop(arm, 'Root_CTRL', 'Shockwave', 0.0, 0.0, 1.0, 'Floor shockwave progress (0 -> 1), keyed in actions')
for lg in ('FL', 'FR', 'RL', 'RR'):
    R.add_prop(arm, 'Root_CTRL', 'IK_FK_Leg_' + lg, 0.0, 0.0, 1.0, '0 = FK (actions), 1 = IK target/pole')
ndrv = R.wire_transform_drivers(arm, S)

# pistons: damped track pairs
for lg in ('FL', 'FR', 'RL', 'RR'):
    for a, b in (('Cyl', 'Rod'), ('Rod', 'Cyl')):
        pb = arm.pose.bones['Piston_%s_%s' % (lg, a)]
        c = pb.constraints.new('DAMPED_TRACK')
        c.target = arm
        c.subtarget = 'Piston_%s_%s' % (lg, b)
        c.head_tail = 0.0
# IK (wrist/hock head as end effector), influence driven by the IK_FK property
for lg in ('FL', 'FR', 'RL', 'RR'):
    tip = 'Leg_%s_%s' % (lg, 'Wrist' if lg[0] == 'F' else 'Hock')
    pb = arm.pose.bones[tip]
    chain, cur = [], pb.parent
    while cur and cur.name != 'Leg_%s_Upper' % lg:
        chain.append(cur)
        cur = cur.parent
    chain.append(cur)
    for c in chain:
        if c.name.startswith('MCH_') or 'Stage' in c.name:
            c.lock_ik_x = c.lock_ik_y = c.lock_ik_z = True
        else:
            c.lock_ik_y = True
            c.lock_ik_z = True
    ik = pb.constraints.new('IK')
    ik.name = 'IK_Leg'
    ik.target = arm
    ik.subtarget = 'IK_Leg_' + lg
    ik.pole_target = arm
    ik.pole_subtarget = 'Pole_Leg_' + lg
    ik.pole_angle = math.radians(-90)
    ik.use_tail = False
    ik.chain_count = len(chain) + 1
    fc = ik.driver_add('influence')
    v = fc.driver.variables.new()
    v.type = 'SINGLE_PROP'
    v.targets[0].id = arm
    v.targets[0].data_path = 'pose.bones["Root_CTRL"]["IK_FK_Leg_%s"]' % lg
    fc.driver.expression = v.name
# IK targets/poles move with the transformation but the IK constraint is off by default (FK actions)

# ---------------------------------------------------------------- geometry
M = L.build_materials()
colls = {k: bpy.data.collections[v] for k, v in PART_COLLS.items()}
cx = PC.Ctx(S, arm, M, colls)
TO.geometry(cx)
LG.geometry(cx)
HD.geometry(cx)
TL.geometry(cx)
# tiger stripes appear with the transformation (the pig is plain black/white); pig crest markings stay
for o in cx.parts:
    o['stripe_always'] = 1.0 if ('_Pig_' in o.name and 'Cheek' not in o.name) else 0.0
    # Ref03 pig: graphite haunches and forehead (they turn white / striped in the tiger)
    o['pig_dark'] = 1.0 if any(k in o.name for k in ('Armor_Haunch_', 'Head_Pig_Forehead_Dome')) else 0.0
sm = bpy.data.materials['M_Ceramic_White_Tiger_Stripes']
sm.node_tree.animation_data_clear()
fc = sm.node_tree.nodes['StripeReveal'].outputs[0].driver_add('default_value')
v = fc.driver.variables.new()
v.name = 'ta'
v.type = 'SINGLE_PROP'
v.targets[0].id = arm
v.targets[0].data_path = 'pose.bones["Root_CTRL"]["TransformAmount"]'
fc.driver.expression = 'min(1.0, max(0.0, (ta - 0.30) / 0.35))'
bpy.context.view_layer.update()

# ---------------------------------------------------------------- ground lock
GROUND_PARTS = [o for o in cx.parts if any(k in o.name for k in ('Paw_Palm', 'Toe_', 'Claw_', 'Hoof_'))]


def min_z():
    dg = bpy.context.evaluated_depsgraph_get()
    mz = 1e9
    for o in GROUND_PARTS:
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        n = len(me.vertices)
        if n:
            co = np.empty(n * 3)
            me.vertices.foreach_get('co', co)
            co = co.reshape(-1, 3)
            mw = np.array(oe.matrix_world)
            z = co @ mw[2, :3] + mw[2, 3]
            mz = min(mz, float(z.min()))
        oe.to_mesh_clear()
    return mz


pbr = arm.pose.bones['Root_CTRL']
samples = []
for i in range(41):
    ta = i / 40
    pbr['TransformAmount'] = ta
    arm.update_tag()
    bpy.context.view_layer.update()
    samples.append((ta, min_z()))
gl = arm.pose.bones['MCH_GroundLock']
fc = gl.driver_add('location', 2)
dr = fc.driver
dr.type = 'AVERAGE'
var = dr.variables.new()
var.name = 'ta'
var.type = 'SINGLE_PROP'
var.targets[0].id = arm
var.targets[0].data_path = 'pose.bones["Root_CTRL"]["TransformAmount"]'
for m in list(fc.modifiers):
    fc.modifiers.remove(m)
for ta, mz in samples:
    k = fc.keyframe_points.insert(ta, -mz, options={'FAST'})
    k.interpolation = 'LINEAR'
fc.extrapolation = 'CONSTANT'
pbr['TransformAmount'] = 0.0
arm.update_tag()
bpy.context.view_layer.update()
print('ground samples', [(round(a, 3), round(b, 4)) for a, b in samples[::5]])
print('after lock minz pig', round(min_z(), 4))
pbr['TransformAmount'] = 1.0
arm.update_tag()
bpy.context.view_layer.update()
print('after lock minz tiger', round(min_z(), 4))
pbr['TransformAmount'] = 0.0
arm.update_tag()
bpy.context.view_layer.update()

# ---------------------------------------------------------------- stats
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in cx.parts)
print('bones', len(arm.data.bones), 'drivers', ndrv, 'parts', len(cx.parts), 'base tris', tris,
      'time', round(time.time() - t0, 1))
bpy.ops.wm.save_as_mainfile(filepath=V2_BLEND)
