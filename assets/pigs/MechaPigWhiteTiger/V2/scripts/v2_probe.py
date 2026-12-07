"""Probe: world bounding boxes of parts at a given TransformAmount; flags outliers."""
import sys, importlib
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
import numpy as np
import v2_render as RD
importlib.reload(RD)
ta = globals().get('TA', 1.0)
names = globals().get('NAMES', None)
RD.set_ta(ta)
dg = bpy.context.evaluated_depsgraph_get()
cols = ['02_Shared_Mechanical_Core', '03_Head_Mechanisms', '04_Torso_Armor', '05_Shoulder_Armor',
        '06_Front_Leg_Mechanisms', '07_Rear_Leg_Mechanisms', '08_Paw_And_Claw_Mechanisms', '09_Tail_Mechanisms']
out = []
for cn in cols:
    for o in bpy.data.collections[cn].all_objects:
        if o.type != 'MESH':
            continue
        if names and not any(n in o.name for n in names):
            continue
        mw = np.array(o.matrix_world)
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        lo, hi = co.min(0), co.max(0)
        out.append((o.name, lo.round(3).tolist(), hi.round(3).tolist()))
flag = globals().get('FLAG', None)
for n, lo, hi in out:
    if flag is None or flag(lo, hi):
        print(n, lo, hi)
RD.set_ta(0.0)
