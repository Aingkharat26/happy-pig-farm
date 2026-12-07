"""Close-up check renders with a temporary camera. Globals: SHOTS = [(ta, name, target, dir, dist, lens)], TAG."""
import sys, importlib, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector
import v2_render as RD
importlib.reload(RD)
out = RD.V2 + r"\renders\checks"
tag = globals().get('TAG', 'cu')
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
cam = bpy.data.objects.get('CAM_Check')
if cam is None:
    cd = bpy.data.cameras.new('CAM_Check')
    cam = bpy.data.objects.new('CAM_Check', cd)
    bpy.data.collections['19_Validation'].objects.link(cam)
cam.data.clip_start = 0.01
shots = globals().get('SHOTS', [])
for ta, name, target, d, dist, lens in shots:
    RD.set_ta(ta)
    d = Vector(d).normalized()
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'PERSP'
    cam.data.lens = lens
    RD.render_cam('CAM_Check', out + r"\%s_%s.png" % (tag, name), res=(640, 560))
RD.set_ta(0.0)
print('done', len(shots))
