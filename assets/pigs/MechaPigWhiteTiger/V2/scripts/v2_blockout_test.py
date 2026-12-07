"""Quick proportion test: rig + driven transform + clay tubes, compared with the reference ortho views."""
import sys, importlib, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector, Matrix
import v2_lib as L
import v2_rig as R
importlib.reload(L)
importlib.reload(R)

S = R.build_skeleton()
armc = bpy.data.collections['10_Armature']
L.clear_coll(armc)
wg = L.get_coll('WGT_Control_Shapes', armc)
W = R.ensure_widgets(wg)
arm = R.build_armature(S, armc, W)
R.add_prop(arm, 'Root_CTRL', 'TransformAmount', 0.0, 0.0, 1.0, 'Pig (0) -> White Tiger (1)')
n = R.wire_transform_drivers(arm, S)
print('drivers', n)

val = L.get_coll('19_Validation')
L.clear_coll(val)
M = L.build_materials()
clay = M['white']
radii = {'Upper': 0.055, 'Lower': 0.045, 'Wrist': 0.04, 'Hock': 0.04, 'Paw': 0.05, 'Shoulder': 0.06, 'Hip': 0.05}
for name in S.order:
    b = S.bones[name]
    if not name.startswith('Leg_') or 'Stage' in name:
        continue
    seg = name.split('_')[-1]
    # tube in bone local space with tiger length (visualises the extended length)
    lt = (b.T.translation - S.bones[name].T.translation).length
    child = [c for c in S.order if S.bones[c].parent and S.bones[c].parent.startswith(name) and not 'Stage' in c]
    lenT = None
    for c in S.order:
        cb = S.bones[c]
        if cb.parent == name or (cb.parent and cb.parent.startswith(name + '_Stage')):
            if 'Stage' not in c:
                lenT = (cb.T.translation - b.T.translation).length
    lenT = lenT or 0.08
    g = L.Geo()
    v, f = L.tube((0, 0, 0), (0, lenT, 0), radii.get(seg, 0.05), n=16, cap0='round', cap1='round')
    g.add(v, f)
    ob = L.make_obj('BLK_' + name, g, val, [clay], mods={'bevel': 0, 'wn': False})
    L.parent_to_bone(ob, arm, name, b.T @ Matrix() if False else b.P)
    # the mesh is authored at tiger length: fine for proportion check in tiger form


def blob(name, bone, center_T, r):
    b = S.bones[bone]
    g = L.Geo()
    v, f = L.superellipsoid(r[0], r[1], r[2], 2.2, 2.2, 32, 16)
    g.add(v, f)
    local = b.T.inverted() @ Matrix.Translation(center_T)
    g.transform(local)
    ob = L.make_obj(name, g, val, [clay], mods={'bevel': 0, 'wn': False})
    L.parent_to_bone(ob, arm, bone, b.P)


blob('BLK_Chest', 'Chest_CTRL', (0, -0.36, 0.66), (0.22, 0.20, 0.23))
blob('BLK_Waist', 'Spine_03', (0, 0.02, 0.69), (0.19, 0.24, 0.17))
blob('BLK_Hips', 'Pelvis_CTRL', (0, 0.42, 0.66), (0.21, 0.18, 0.18))
blob('BLK_Head', 'Head_CTRL', (0, -0.78, 0.58), (0.17, 0.17, 0.15))
blob('BLK_Muzzle', 'Head_CTRL', (0, -0.93, 0.52), (0.09, 0.07, 0.07))
bpy.context.view_layer.update()
print('ok')
