"""Mechanism test: render every 0.1 of TransformAmount (3/4 view) + measure per-step part travel and ground contact."""
import sys, importlib, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
import numpy as np
from mathutils import Vector
import v2_render as RD
importlib.reload(RD)
out = RD.V2 + r"\renders\checks"
tag = globals().get('TAG', 'steps')
render = globals().get('RENDER', True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 12
cam = bpy.data.objects.get('CAM_Check')
cam.data.type = 'PERSP'
cam.data.lens = 50
target = Vector((0, 0.0, 0.42))
d = Vector((0.75, -0.62, 0.22)).normalized()
cam.location = target + d * 3.3
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cols = ['02_Shared_Mechanical_Core', '03_Head_Mechanisms', '04_Torso_Armor', '05_Shoulder_Armor',
        '06_Front_Leg_Mechanisms', '07_Rear_Leg_Mechanisms', '08_Paw_And_Claw_Mechanisms', '09_Tail_Mechanisms']
parts = [o for cn in cols for o in bpy.data.collections[cn].all_objects if o.type == 'MESH']


def centers():
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world.translation) for o in parts}


prev = None
report = []
arm = bpy.data.objects['ARM_Mecha_Pig_WhiteTiger']
for i in range(0, 21):
    ta = i / 20
    RD.set_ta(ta)
    c = centers()
    if prev is not None:
        mv = sorted(((float(np.linalg.norm(c[n] - prev[n])), n) for n in c), reverse=True)[:3]
        report.append((ta, [(n, round(m, 3)) for m, n in mv]))
    prev = c
    if render and i % 2 == 0:
        RD.render_cam('CAM_Check', out + r"\%s_%02d.png" % (tag, i // 2), res=(520, 420))
for ta, mv in report:
    print('TA %.2f max moves %s' % (ta, mv))
RD.set_ta(0.0)
