"""Turnaround check renders matching Ref03 (front / side / back / top / 3-4) for pig (TA 0) and tiger (TA 1).
Globals: TAG (file prefix), FORMS (default both). Writes renders/checks/ta_<TAG>_<form>_<view>.png"""
import sys, importlib, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
import numpy as np
from mathutils import Vector
import v2_render as RD
importlib.reload(RD)

G = globals()
TAG = G.get('TAG', 't0')
FORMS = G.get('FORMS', ('pig', 'tiger'))
OUT = RD.V2 + r"\renders\checks"
PC = ['02_Shared_Mechanical_Core', '03_Head_Mechanisms', '04_Torso_Armor', '05_Shoulder_Armor',
      '06_Front_Leg_Mechanisms', '07_Rear_Leg_Mechanisms', '08_Paw_And_Claw_Mechanisms', '09_Tail_Mechanisms']
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
cam = bpy.data.objects.get('CAM_Check')
if cam is None:                      # v2_build clears 19_Validation, where the check camera may have lived
    cam = bpy.data.objects.new('CAM_Check', bpy.data.cameras.new('CAM_Check'))
    bpy.data.collections['18_Preview_Cameras'].objects.link(cam)
RD.look('light')
# the cyclorama / floor are meshes: hide them so the transparent film keeps only the model (and VFX off)
HID = [o for o in bpy.data.collections['17_Studio_Lighting'].all_objects if o.type == 'MESH' and not o.hide_render]
for cn in ('12_VFX_Energy', '13_VFX_Electricity', '14_VFX_Sparks', '15_VFX_Trails'):
    HID += [o for o in bpy.data.collections[cn].all_objects if not o.hide_render]
for o in HID:
    o.hide_render = True


def bbox():
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for c in PC:
        for o in bpy.data.collections[c].all_objects:
            if o.type != 'MESH':
                continue
            oe = o.evaluated_get(dg)
            me = oe.to_mesh()
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', co)
            co = co.reshape(-1, 3)
            mw = np.array(oe.matrix_world)
            pts.append(co @ mw[:3, :3].T + mw[:3, 3])
            oe.to_mesh_clear()
    P = np.concatenate(pts)
    return Vector(P.min(0)), Vector(P.max(0))


# view: (direction from the subject to the camera, up hint, ortho?)
VIEWS = [('front', Vector((0, -1, 0)), True), ('side', Vector((1, 0, 0)), True), ('back', Vector((0, 1, 0)), True),
         ('top', Vector((0, 0, 1)), True), ('34', Vector((0.62, -0.78, 0.30)), False)]
for form in FORMS:
    RD.set_ta(0.0 if form == 'pig' else 1.0)
    bpy.context.view_layer.update()
    mn, mx = bbox()
    c = (mn + mx) / 2
    ext = mx - mn
    for nm, d, ortho in VIEWS:
        d = d.normalized()
        cam.data.type = 'ORTHO' if ortho else 'PERSP'
        cam.data.clip_start = 0.1
        cam.data.clip_end = 100
        # ortho_scale is the frame width; the frame is 4:3, so the height needs 4/3 of its extent
        if nm == 'front' or nm == 'back':
            span = max(ext.x, ext.z * 4 / 3)
        elif nm == 'side':
            span = max(ext.y, ext.z * 4 / 3)
        elif nm == 'top':
            span = max(ext.y, ext.x * 4 / 3)
        else:
            span = ext.length
        cam.data.ortho_scale = span * 1.12
        dist = 4.0 if ortho else span * 2.2      # the cyclorama wall is at y -5.4
        cam.data.lens = 50
        cam.location = c + d * dist
        if nm == 'top':
            # head (-Y) to the left of the frame, like the reference top view
            cam.rotation_euler = (0, 0, math.radians(90))
        else:
            cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        RD.render_cam('CAM_Check', OUT + r"\ta_%s_%s_%s.png" % (TAG, form, nm), res=(720, 540), transparent=True)
RD.set_ta(0.0)
for o in HID:
    o.hide_render = False
RD.look('dark')
print('ok')
